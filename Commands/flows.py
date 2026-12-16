"""Commands/flows.py — logic flows management cog + live executor.

Phase-1 surface (FLOW-IMPL-1): ``f.flow`` group to create/list/delete
rules, dry-run them, and enable them; the live dispatcher executes
allowlisted actions only (send a sanitized message as the bot, grant/
revoke a bounded role, capped timeout). All security decisions live
in ``core/flows.py``; this cog resolves Discord objects, builds the
ceiling context, executes allowed decisions, and writes audit rows.

Emission: host listeners (leveling, voice, members) call
``emit_flow_event`` next to their existing handling. Emission never
raises into the host and never changes host behavior.
"""
from __future__ import annotations

import asyncio
import collections
import difflib
import inspect
import logging
import contextvars
import re
import time
import uuid
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands

from core import flows as flow_core
from core.i18n import t

log = logging.getLogger(__name__)


def _bot_owner_ids() -> set:
    """Bot-owner snowflakes from env ``OWNER_ID`` (comma-separated)."""
    import os

    return {part.strip() for part in str(os.getenv("OWNER_ID") or "").split(",")
            if part.strip()}

_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Otomasyon ve Akışlar"

# Every working spelling of the akis group subcommands (canonical names
# plus their registered aliases). The unknown-subcommand reply lists
# these and feeds near-miss tokens (eneble -> enable) to the
# did-you-mean suggestion, so keep this in sync with the decorators.
_FLOW_SUBCOMMAND_WORDS = (
    "ekle", "add", "create", "kur",
    "liste", "list",
    "templates", "template", "preset", "presets", "hazir", "sablon", "şablon",
    "sil", "delete", "remove",
    "test", "dryrun", "deneme",
    "enable", "ac", "etkinlestir",
    "disable", "kapat", "pasif",
    "istatistik", "stats", "counters", "sayac",
    "son", "recent", "executions", "gecmis",
)


def _suggest_flow_subcommand(word) -> str:
    """Closest working subcommand spelling for a near-miss token, or ""."""
    token = str(word or "").strip().lower()
    if not token or token in _FLOW_SUBCOMMAND_WORDS:
        return ""
    matches = difflib.get_close_matches(
        token, _FLOW_SUBCOMMAND_WORDS, n=1, cutoff=0.6)
    return matches[0] if matches else ""

_MENTION_RE = re.compile(r"<(?:@!?&|[@#])([0-9]+)>")
# User mentions only (<@id> / <@!id>): a role mention (<@&id>) or a
# channel mention (<#id>) must never resolve as an actor_is target.
_USER_MENTION_RE = re.compile(r"<@!?([0-9]+)>")
# Typed mentions for the channel/role extractors below (anchored via
# fullmatch at the call sites, so junk<@id>junk rejects).
_CHANNEL_MENTION_RE = re.compile(r"<#([0-9]+)>")
_ROLE_MENTION_RE = re.compile(r"<@&([0-9]+)>")
_ID_RE = re.compile(r"[0-9]{5,32}")
# Comma-separated multi-action guess inside a text= template
# (``text=hi, action=grant_xp ...``): the second action would be
# silently swallowed into the message text (FLOW3 S10), so the parser
# rejects it and names the ``|`` pipe form instead.
_COMMA_ACTION_RE = re.compile(r",\s*action\s*=", re.IGNORECASE)

# In-flight guard (Phase 2): while one event is being dispatched and
# executed, a nested emission caused by an action (grant_xp levelling
# the target up inside leveling.add_xp, which emits level_up) must
# never re-enter the dispatcher recursively — the per-guild lock is
# not reentrant. FLOW-P3 §5.1/§5.4 replaces the blanket drop with an
# origin-aware one: with chaining enabled, a nested emission is
# captured into the pending list below and the worklist (inside the
# already-held lock, no recursion) turns a *declared* emission into
# an internal hop after the producing action succeeds; every other
# nested emission is dropped/counted exactly as before. With
# chaining off (the default) the Phase-2 drop is unchanged. A
# ContextVar scopes the guard to the current task, so independent
# concurrent events still dispatch.
_FLOW_IN_FLIGHT = contextvars.ContextVar("flow_in_flight", default=False)

# FLOW-P3 §5.4 capture list for nested emissions during execution:
# handle_event appends (event, guild, member, channel, message)
# tuples while _handle_event_inner holds the lock; the worklist
# consumes them per successful action. None outside a dispatch.
_FLOW_PENDING_HOPS = contextvars.ContextVar("flow_pending_hops", default=None)

# M-11: bot-origin suppressions are counted per guild (loop
# diagnosability) and audited on a sample — first hit, then every
# Nth — so a suppression storm cannot flood the audit table.
_SUPPRESSED_AUDIT_SAMPLE = 100

# M-10: 429 backoff bounds (seconds). A Discord-provided Retry-After
# is honored up to the cap; without one, consecutive 429s back off
# exponentially from the base.
_RATE_LIMIT_BACKOFF_BASE = 1.0
_RATE_LIMIT_BACKOFF_CAP = 300.0


# sec-int6 F-2: bounds mirroring BURST_TRACKER_MAX_ACTORS (4096-way
# LRU in MessageBurstTracker below). At most this many (guild, user)
# pairs are retained per dict; the least-recently-used pair is evicted
# on insert, so completed totals / open segments can never grow
# monotonically until restart.
VOICE_TRACKER_MAX_PAIRS = 4096
VOICE_TIME_TRACKER_MAX_PAIRS = VOICE_TRACKER_MAX_PAIRS


class VoiceTimeTracker:
    """In-memory cumulative voice/stream presence totals (FLOW6 v1).

    Fed by the Flows cog itself: ``voice_join``/``voice_leave`` flow
    events open/close a voice segment, and Events/voice.py reports
    ``self_stream`` transitions via ``note_voice_stream_transition``
    (stream segments also close on voice_leave). Totals accumulate
    per (guild, user) as float seconds internally and are exposed as
    whole minutes (floor of the total, so two 30s segments make 1m).

    RESTART LOSS (documented v1 limit): every dict lives only in this
    process; a bot restart resets all counters to zero. Durable
    persistence is layered on by the cog (``FLOW_VOICE_PERSISTENCE_ENABLED``,
    default OFF): flushed baseline dicts below record how many
    whole seconds the cog has already credited to
    ``flow_voice_day_totals``, so ``completed - flushed`` is the
    unflushed remainder (sub-second tails, plus any delta whose DB
    flush failed and awaits retry at the pair's next close). After a
    restart only that unflushed tail — normally <1s per segment —
    and any still-open segment are lost; there is no backfill. The
    pre-existing durable
    ``levels.voice_time`` is lifetime voice XP minutes owned by the
    leveling cog (eligibility-filtered, flushed on session end /
    hourly sync); it is intentionally NOT read here because there is
    no stream counterpart and its flush timing races voice_leave
    emission.

    The clock is injectable (default ``time.monotonic``) so tests
    drive sessions with a fake clock. Duplicate opens keep the
    earliest start; closes without an open segment are no-ops;
    backwards clock reads clamp to zero — never negative totals.
    """

    def __init__(self, clock=None, *, max_pairs=VOICE_TRACKER_MAX_PAIRS):
        self._clock = clock or time.monotonic
        self.max_pairs = max(1, int(max_pairs))
        self._voice_start = collections.OrderedDict()
        self._stream_start = collections.OrderedDict()
        self._voice_seconds = collections.OrderedDict()
        self._stream_seconds = collections.OrderedDict()
        # Flushed baselines (persistence layer): whole seconds the
        # cog has credited to flow_voice_day_totals for this pair in
        # this process. Unflushed = completed - flushed (see
        # unflushed_seconds); capped/evicted like the totals dicts.
        self._voice_flushed = collections.OrderedDict()
        self._stream_flushed = collections.OrderedDict()

    def _evict_for_insert(self, mapping, key):
        """Evict oldest entries until ``key`` fits within the cap."""
        if key in mapping:
            return
        cap = max(1, int(getattr(self, "max_pairs",
                                 VOICE_TRACKER_MAX_PAIRS) or 1))
        while len(mapping) >= cap:
            try:
                mapping.popitem(last=False)
            except TypeError:  # plain dict fallback (test-built trackers)
                mapping.pop(next(iter(mapping)))

    @staticmethod
    def _touch(mapping, key):
        move = getattr(mapping, "move_to_end", None)
        if move is not None and key in mapping:
            move(key)

    @staticmethod
    def _key(guild_id, user_id):
        return (str(guild_id), str(user_id))

    def _now(self, now):
        return float(self._clock() if now is None else now)

    def _open(self, starts, guild_id, user_id, now=None):
        key = self._key(guild_id, user_id)
        if key in starts:
            self._touch(starts, key)
            return
        self._evict_for_insert(starts, key)
        starts[key] = self._now(now)

    def _close(self, starts, totals, guild_id, user_id, now=None):
        """Close one segment; return its delta seconds (0.0 if none).

        Callers today ignore the return (additive); the persistence
        layer uses completed/flushed accounting instead, but the
        exact per-segment delta is available here for flush callers.
        """
        key = self._key(guild_id, user_id)
        start = starts.pop(key, None)
        if start is None:
            return 0.0
        delta = self._now(now) - float(start)
        if delta > 0:
            self._evict_for_insert(totals, key)
            totals[key] = totals.get(key, 0.0) + delta
            self._touch(totals, key)
            return float(delta)
        return 0.0

    def voice_join(self, guild_id, user_id, now=None):
        self._open(self._voice_start, guild_id, user_id, now)

    def voice_leave(self, guild_id, user_id, now=None):
        """Close voice + stream segments; return completed totals."""
        self._close(self._voice_start, self._voice_seconds,
                    guild_id, user_id, now)
        self._close(self._stream_start, self._stream_seconds,
                    guild_id, user_id, now)
        return self.snapshot(guild_id, user_id, include_live=False)

    def stream_start(self, guild_id, user_id, now=None):
        self._open(self._stream_start, guild_id, user_id, now)

    def stream_stop(self, guild_id, user_id, now=None):
        self._close(self._stream_start, self._stream_seconds,
                    guild_id, user_id, now)
        return self.snapshot(guild_id, user_id, include_live=False)

    def snapshot(self, guild_id, user_id, *, include_live=True, now=None):
        """``{"voice_minutes": int, "stream_minutes": int}`` for one pair.

        Completed seconds plus, when ``include_live``, the elapsed
        part of any still-open segment — so a voice_leave event reads
        the just-ended session correctly whether or not its segment
        has been closed yet. Unknown pairs read as zeros.
        """
        key = self._key(guild_id, user_id)
        # LRU recency: an actively-read pair must not be evicted first.
        for mapping in (self._voice_start, self._voice_seconds,
                        self._stream_start, self._stream_seconds):
            self._touch(mapping, key)
        moment = self._now(now) if include_live else None

        def total_seconds(starts, totals):
            seconds = float(totals.get(key, 0.0))
            if include_live:
                start = starts.get(key)
                if start is not None:
                    seconds += max(0.0, moment - float(start))
            return max(0.0, seconds)

        return {
            "voice_minutes": int(total_seconds(
                self._voice_start, self._voice_seconds) // 60),
            "stream_minutes": int(total_seconds(
                self._stream_start, self._stream_seconds) // 60),
        }

    # -- persistence accounting (cog flush/read layer) -------------------
    # completed_seconds are this process's closed-segment totals;
    # flushed baselines are the whole seconds already credited to
    # flow_voice_day_totals. unflushed = completed - flushed, so a
    # failed flush needs no retry queue: the seconds simply stay
    # unflushed and are retried at the pair's next close. After a
    # restart both maps are empty, so anything flushed is read back
    # from the DB sum alone and only the unflushed tail is lost.

    def _flushed_maps(self, create=True):
        voice = getattr(self, "_voice_flushed", None)
        stream = getattr(self, "_stream_flushed", None)
        if create:
            if voice is None:
                voice = self._voice_flushed = collections.OrderedDict()
            if stream is None:
                stream = self._stream_flushed = collections.OrderedDict()
        return voice, stream

    def completed_seconds(self, guild_id, user_id):
        """Closed-segment (voice, stream) float seconds for one pair."""
        key = self._key(guild_id, user_id)
        return (max(0.0, float(self._voice_seconds.get(key, 0.0) or 0.0)),
                max(0.0, float(self._stream_seconds.get(key, 0.0) or 0.0)))

    def live_seconds(self, guild_id, user_id, now=None):
        """Elapsed (voice, stream) seconds of still-open segments."""
        key = self._key(guild_id, user_id)
        moment = self._now(now)

        def live(starts):
            start = starts.get(key)
            if start is None:
                return 0.0
            return max(0.0, moment - float(start))

        return (live(self._voice_start), live(self._stream_start))

    def unflushed_seconds(self, guild_id, user_id):
        """Completed-but-not-yet-flushed (voice, stream) seconds."""
        key = self._key(guild_id, user_id)
        voice_flushed, stream_flushed = self._flushed_maps(create=False)
        completed_voice, completed_stream = self.completed_seconds(
            guild_id, user_id)
        flushed_voice = float(voice_flushed.get(key, 0.0) or 0.0) \
            if voice_flushed is not None else 0.0
        flushed_stream = float(stream_flushed.get(key, 0.0) or 0.0) \
            if stream_flushed is not None else 0.0
        return (max(0.0, completed_voice - flushed_voice),
                max(0.0, completed_stream - flushed_stream))

    def pending_flush_seconds(self, guild_id, user_id):
        """Whole (voice, stream) seconds a flush should credit now."""
        voice, stream = self.unflushed_seconds(guild_id, user_id)
        return (int(voice), int(stream))

    def mark_flushed(self, guild_id, user_id, voice_seconds, stream_seconds):
        """Advance flushed baselines after a successful DB credit."""
        key = self._key(guild_id, user_id)
        voice_flushed, stream_flushed = self._flushed_maps()
        for mapping, amount in ((voice_flushed, voice_seconds),
                                (stream_flushed, stream_seconds)):
            amount = max(0, int(amount or 0))
            if amount <= 0:
                continue
            self._evict_for_insert(mapping, key)
            mapping[key] = float(mapping.get(key, 0.0) or 0.0) + amount
            self._touch(mapping, key)

    def persisted_minutes(self, guild_id, user_id, db_voice_seconds,
                          db_stream_seconds, *, now=None):
        """Minutes from DB sum + unflushed remainder + live segment.

        The persistence read formula: each flushed second lives in
        exactly one place (DB sum once ``mark_flushed`` advanced the
        baseline, remainder before), so this never double-counts.
        """
        unflushed_voice, unflushed_stream = self.unflushed_seconds(
            guild_id, user_id)
        live_voice, live_stream = self.live_seconds(guild_id, user_id, now)
        voice_total = max(0.0, float(db_voice_seconds or 0)) \
            + unflushed_voice + live_voice
        stream_total = max(0.0, float(db_stream_seconds or 0)) \
            + unflushed_stream + live_stream
        return {
            "voice_minutes": int(voice_total // 60),
            "stream_minutes": int(stream_total // 60),
        }


def _voice_persistence_on() -> bool:
    """``FLOW_VOICE_PERSISTENCE_ENABLED`` gate (default OFF).

    OFF means the in-memory tracker is the whole story — the cog
    performs no DB reads or writes for voice time at all.
    """
    return flow_core.voice_persistence_enabled()


def _voice_persist_day(moment=None) -> str:
    """UTC ``YYYY-MM-DD`` bucket for a flushed segment (v1 boundary).

    A segment spanning UTC midnight is credited whole to its close
    day; the lifetime read sum is unaffected by the bucket.
    """
    if moment is None:
        moment = datetime.now(timezone.utc)
    elif getattr(moment, "tzinfo", None) is None:
        moment = moment.replace(tzinfo=timezone.utc)
    else:
        moment = moment.astimezone(timezone.utc)
    return moment.date().isoformat()


_FLOW_VOICE_UPSERT_SQL = (
    "INSERT INTO flow_voice_day_totals "
    "(guild_id, user_id, day, voice_seconds, stream_seconds) "
    "VALUES (?, ?, ?, ?, ?) "
    "ON CONFLICT (guild_id, user_id, day) DO UPDATE SET "
    "voice_seconds = flow_voice_day_totals.voice_seconds "
    "+ excluded.voice_seconds, "
    "stream_seconds = flow_voice_day_totals.stream_seconds "
    "+ excluded.stream_seconds"
)
_FLOW_VOICE_SUM_SQL = (
    "SELECT COALESCE(SUM(voice_seconds), 0) AS voice_seconds, "
    "COALESCE(SUM(stream_seconds), 0) AS stream_seconds "
    "FROM flow_voice_day_totals WHERE guild_id = ? AND user_id = ?"
)


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fallback matches ozelkomut.py."""
    db = getattr(bot, "db", None) if bot is not None else None
    getter = getattr(db, "get_user_locale", None) or getattr(db, "get_guild_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return _LEGACY_DEFAULT_LOCALE
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("flows: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


def _extract_id(token, guild=None) -> str:
    """Snowflake from a mention (``<@&id>``/``<#id>``), a bare id, or a guild name.

    Name resolution (exact or case-insensitive, optional leading ``@``/``#``)
    runs against the guild's roles/channels when one is supplied, so admins
    can write ``role=Member`` / ``channel=announcements`` instead of only mentions.
    Bare digit ids that resolve to a guild role/channel are also accepted
    (the emulator's 4-digit fake ids); otherwise bare ids must look like
    snowflakes (5-32 digits), matching the previous guard.
    """
    if token is None:
        return ""
    text = str(token).strip()
    match = _MENTION_RE.fullmatch(text)
    if match:
        return match.group(1)
    if _ID_RE.fullmatch(text):
        return text
    if guild is None or not text:
        return ""
    name = text.lstrip("@#").strip()
    if not name:
        return ""
    lowered = name.lower()
    for role in getattr(guild, "roles", None) or ():
        role_name = str(getattr(role, "name", "") or "")
        if role_name == name or role_name.lower() == lowered:
            return str(role.id)
    for channel in getattr(guild, "channels", None) or ():
        channel_name = str(getattr(channel, "name", "") or "")
        if channel_name == name or channel_name.lower() == lowered:
            return str(channel.id)
    if text.isascii() and text.isdigit():
        for role in getattr(guild, "roles", None) or ():
            if str(getattr(role, "id", "")) == text:
                return text
        get_channel = getattr(guild, "get_channel", None)
        if get_channel is not None:
            try:
                if get_channel(int(text)) is not None:
                    return text
            except Exception:
                pass
    return ""


def _extract_typed_id(token, guild, mention_re, objects_attr) -> str:
    """Snowflake for a typed slot (channel or role): only that kind's
    mention, a bare ASCII id, or a name from that kind's guild objects.

    A wrong-kind mention (``channel=<@&role>``, ``grant_role=<#chan>``),
    a wrong-kind name (``channel=<role-name>``), or an embedded mention
    (``junk<@id>junk`` — fullmatch, not search) rejects with ``""`` so
    callers return their ``bad_channel``/``bad_role`` reason instead of
    laundering one object type into another's snowflake slot. Bare
    5-32 digit ids are type-agnostic by form and pass through (core's
    typed preset regexes accept them the same way); short bare ids
    (emulator fakes) only pass when they resolve to an object of the
    requested kind.
    """
    if token is None:
        return ""
    text = str(token).strip()
    if not text:
        return ""
    match = mention_re.fullmatch(text)
    if match:
        candidate = match.group(1)
        return candidate if len(candidate) <= 32 else ""
    if text.startswith("<@") or text.startswith("<#"):
        return ""
    if _ID_RE.fullmatch(text):
        return text
    if guild is None:
        return ""
    name = text.lstrip("@#").strip()
    if not name:
        return ""
    lowered = name.lower()
    for obj in getattr(guild, objects_attr, None) or ():
        obj_name = str(getattr(obj, "name", "") or "")
        if obj_name == name or obj_name.lower() == lowered:
            candidate = str(getattr(obj, "id", "") or "")
            return candidate if candidate.isascii() and candidate.isdigit() else ""
    if text.isascii() and text.isdigit():
        for obj in getattr(guild, objects_attr, None) or ():
            if str(getattr(obj, "id", "")) == text:
                return text
        if objects_attr == "channels":
            get_channel = getattr(guild, "get_channel", None)
            if get_channel is not None:
                try:
                    if get_channel(int(text)) is not None:
                        return text
                except Exception:
                    pass
    return ""


def _extract_channel_id(token, guild=None) -> str:
    """Channel-typed snowflake: ``<#id>``, bare id, or channel name only."""
    return _extract_typed_id(token, guild, _CHANNEL_MENTION_RE, "channels")


def _extract_role_id(token, guild=None) -> str:
    """Role-typed snowflake: ``<@&id>``, bare id, or role name only."""
    return _extract_typed_id(token, guild, _ROLE_MENTION_RE, "roles")


def _extract_actor_id(token, guild=None) -> str:
    """Snowflake for an ``actor_is=`` value: a user mention
    (``<@id>``/``<@!id>``), a bare ASCII snowflake, or a guild member
    name (exact or case-insensitive, optional leading ``@``).

    Deliberately NOT ``_extract_id``: that helper resolves role and
    channel names/mentions, so reusing it would let ``actor_is=@Role``
    or ``actor_is=<@&role>`` silently target the role's/channel's id
    as if it were a user. Non-ASCII digit strings reject here too
    (``\\d`` matches Unicode digits); core validation re-checks.
    """
    if token is None:
        return ""
    text = str(token).strip()
    if not text:
        return ""
    match = _USER_MENTION_RE.fullmatch(text)
    if match:
        candidate = match.group(1)
        return candidate if candidate.isascii() and len(candidate) <= 32 else ""
    if _ID_RE.fullmatch(text):
        return text if text.isascii() else ""
    if guild is None:
        return ""
    name = text[1:].strip() if text.startswith("@") else text
    if not name:
        return ""
    lowered = name.lower()
    members = getattr(guild, "members", None) or ()
    for attr in ("name", "display_name"):
        for member in members:
            value = str(getattr(member, attr, "") or "")
            if value and value == name:
                candidate = str(getattr(member, "id", "") or "")
                return candidate if candidate.isascii() and candidate.isdigit() else ""
    for attr in ("name", "display_name"):
        for member in members:
            value = str(getattr(member, attr, "") or "")
            if value and value.lower() == lowered:
                candidate = str(getattr(member, "id", "") or "")
                return candidate if candidate.isascii() and candidate.isdigit() else ""
    return ""
def _split_negation(segment):
    """Strip a boolean-negation prefix; return ``(negated, token_text)``.

    Accepted forms (FLOW6, readable next to the existing ``key=value``
    tokens): ``!has_role=@Role``, ``!(has_role=@Role)`` and the long
    forms ``not_has_role=@Role`` / ``not_actor_has_role=@Role``.
    """
    text = str(segment or "").strip()
    negated = False
    if text.startswith("!"):
        negated, text = True, text[1:].strip()
    elif text.lower().startswith("not_"):
        rest = text[4:]
        if rest.lower().startswith("actor_") \
                and not rest.lower().startswith("actor_is="):
            rest = rest[6:]
        negated, text = True, rest.strip()
    if negated and text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    return negated, text


def _parse_condition_token(segment, *, guild_id=None, guild=None):
    """Parse one leaf condition token (no negation/group handling).

    Returns ``(condition, reason, matched)``: ``matched`` is False when
    the segment is not a condition token at all (caller decides whether
    it is another segment kind or an unknown option); when a token
    matched but its value is bad, ``condition`` is None and ``reason``
    names the argument (existing reason keys, unchanged).
    """
    lowered = segment.lower()
    if lowered.startswith("min_level="):
        level = _safe_int(segment.split("=", 1)[1])
        if level is None:
            return None, "bad_level", True
        return {"kind": "level_at_least", "level": level}, "", True
    if lowered.startswith("has_role="):
        role_id = _extract_role_id(segment.split("=", 1)[1], guild)
        if not role_id or str(role_id) == str(guild_id or ""):
            return None, "bad_role", True
        return {"kind": "actor_has_role", "role_id": role_id}, "", True
    if lowered.startswith("lacks_role="):
        role_id = _extract_role_id(segment.split("=", 1)[1], guild)
        if not role_id or str(role_id) == str(guild_id or ""):
            return None, "bad_role", True
        return {"kind": "actor_lacks_role", "role_id": role_id}, "", True
    if lowered.startswith("channel_is=") or lowered.startswith("kanal="):
        channel_id = _extract_channel_id(segment.split("=", 1)[1], guild)
        if not channel_id:
            return None, "bad_channel", True
        return {"kind": "channel_is", "channel_id": channel_id}, "", True
    if lowered.startswith("actor_is="):
        actor_id = _extract_actor_id(segment.split("=", 1)[1], guild)
        if (not actor_id or not str(actor_id).isascii()
                or str(actor_id) == str(guild_id or "")):
            return None, "bad_actor", True
        return {"kind": "actor_is", "actor_id": actor_id}, "", True
    if lowered.startswith("msg_burst=") \
            or lowered.startswith("message_velocity_at_least="):
        parsed = _parse_msg_burst(segment.split("=", 1)[1])
        if parsed is None:
            return None, "bad_burst", True
        count, window = parsed
        return {"kind": "msg_burst", "count": count,
                "window_seconds": window}, "", True
    if lowered.startswith("voice_minutes_at_least=") \
            or lowered.startswith("stream_minutes_at_least="):
        ckind = segment.split("=", 1)[0].strip().lower()
        minutes = _safe_int(segment.split("=", 1)[1])
        cap = (flow_core.VOICE_MINUTES_MAX if ckind == "voice_minutes_at_least"
               else flow_core.STREAM_MINUTES_MAX)
        if minutes is None or minutes < 1 or minutes > cap:
            return None, ("bad_voice_minutes" if ckind == "voice_minutes_at_least"
                          else "bad_stream_minutes"), True
        return {"kind": ckind, "minutes": minutes}, "", True
    # FLOW22 core kinds (parser mirror of core validation bounds).
    if lowered == "content_has_attachment" \
            or lowered.startswith("content_has_attachment="):
        value = segment.split("=", 1)[1].strip().lower() \
            if "=" in segment else ""
        if value not in ("", "true", "1", "yes"):
            return None, "bad_condition", True
        return {"kind": "content_has_attachment"}, "", True
    if lowered.startswith("content_length_at_least="):
        min_chars = _safe_int(segment.split("=", 1)[1])
        if min_chars is None or not (1 <= min_chars <= 2000):
            return None, "bad_condition", True
        return {"kind": "content_length_at_least",
                "min_chars": min_chars}, "", True
    if lowered.startswith("hour_in_window="):
        _raw = segment.split("=", 1)[1].strip()
        _parts = [p for p in re.split(r"[-,]", _raw) if p.strip() != ""]
        if len(_parts) != 2:
            return None, "bad_condition", True
        start_hour = _safe_int(_parts[0])
        end_hour = _safe_int(_parts[1])
        if (start_hour is None or end_hour is None
                or not (0 <= start_hour <= 23)
                or not (0 <= end_hour <= 23)
                or start_hour == end_hour):
            return None, "bad_condition", True
        return {"kind": "hour_in_window", "start_hour": start_hour,
                "end_hour": end_hour}, "", True
    if lowered.startswith("member_count_at_least="):
        min_count = _safe_int(segment.split("=", 1)[1])
        if min_count is None or min_count < 1:
            return None, "bad_condition", True
        return {"kind": "member_count_at_least",
                "min_count": min_count}, "", True
    if lowered.startswith("account_age_days_at_least="):
        min_days = _safe_int(segment.split("=", 1)[1])
        if min_days is None or min_days < 0:
            return None, "bad_condition", True
        return {"kind": "account_age_days_at_least",
                "min_days": min_days}, "", True
    if (lowered.startswith("content_exact=")
            or lowered.startswith("content_prefix=")
            or lowered.startswith("content_contains=")
            or lowered.startswith("content_word=")):
        # FLOW-P3A: literal consumes the rest of the segment
        # (spaces allowed); core validation owns the bounds.
        ckind = segment.split("=", 1)[0].strip().lower()
        literal = segment.split("=", 1)[1].strip()
        if not literal:
            return None, "bad_literal", True
        return {"kind": ckind, "literal": literal}, "", True
    return None, "", False


def _parse_bool_leaf(segment, *, guild_id=None, guild=None):
    """Parse one leaf token with optional negation (group member).

    Returns ``(entry, reason)`` in canonical stored shape: a plain
    leaf dict, or ``{"op": "not", "children": [<leaf>]}`` when negated
    (design §2.2 ``not_<key>=``; the ``!`` prefix is a kept alias).
    A nested group token rejects (``bad_group`` for ``group=``,
    ``bad_any_of`` for the alias forms) so parser depth stays bounded.
    """
    negated, text = _split_negation(segment)
    lowered = text.lower()
    if lowered.startswith("group="):
        return None, "bad_group"
    if lowered.startswith("any_of=") or lowered.startswith("or="):
        return None, "bad_any_of"
    condition, reason, matched = _parse_condition_token(
        text, guild_id=guild_id, guild=guild)
    if not matched:
        return None, "unknown_option"
    if condition is None:
        return None, reason
    if negated:
        return {"op": "not", "children": [condition]}, ""
    return condition, ""

# PRESET templates (parser sugar only): ``f.akıs ekle <name>
# from=<preset> [params...]`` delegates to the single preset
# registry in core.flows (``PRESET_REGISTRY`` / ``expand_preset``).
# This layer only tokenises the ``from=`` rest and resolves guild
# names/mentions to snowflake ids; expansion, bounds and reason
# keys are core's, so the result is indistinguishable from a
# hand-written rule (no new stored shape, no preset marker).
_FLOW_PRESET_NAMES = tuple(flow_core.PRESET_REGISTRY)

_FLOW_PRESET_LOCALE_KEYS = {
    name: f"flows.preset_{name.replace('-', '_')}"
    for name in _FLOW_PRESET_NAMES
}

# A ``from=`` token anywhere after the rule name selects the preset
# grammar instead of the pipe grammar — unless it sits inside a
# ``text=``/``content_*=`` literal, which consumes the rest of its
# segment (so ``text=hi from=there`` stays template text).
_PRESET_FROM_RE = re.compile(r"(?i)(?:^|\s)from\s*=")
_PRESET_TEXT_RE = re.compile(r"(?i)(?:^|\s)text=")
_PRESET_LITERAL_RE = re.compile(
    r"(?i)(?:^|\s)(?:text|content_exact|content_prefix|content_contains|content_word)\s*=")


def _segment_selects_preset(segment) -> bool:
    """True when a segment carries a selecting ``from=`` outside any
    literal (``text=``/``content_*=`` consumes the rest of the segment)."""
    literal = _PRESET_LITERAL_RE.search(segment)
    head = segment[:literal.start()] if literal else segment
    return bool(_PRESET_FROM_RE.search(head))


# Known preset param tokens that terminate an unquoted ``text=``
# value (mirrored in core.flows for direct ``expand_preset`` calls).
# The templates listing used to show ``[text=...] [channel=...]``;
# copying that verbatim let ``text=`` swallow ``channel=...`` whole
# (polluted template, ``channel_id`` null, still validates). An
# unquoted ``text=`` now ends at the next token below, and the
# templates examples show ``channel=`` before ``text=`` as defense.
_PRESET_PARAM_TOKENS = (
    "channel", "emoji", "user", "content", "min_level",
    "grant_role", "revoke_role", "cooldown",
    "min_count", "start_hour", "end_hour")
_PRESET_TEXT_TERMINATOR_RE = re.compile(
    r"(?i)\s+(?:" + "|".join(_PRESET_PARAM_TOKENS) + r")=")


def _split_preset_text(value):
    """Split an unquoted ``text=`` value at the next known param token.

    Returns ``(clean_text, tail_params)``; ``tail_params`` is ``{}``
    when no terminator is present and ``None`` when the tail holds a
    bare (no ``=``) token. Kept in sync with core's twin helper.
    """
    if not isinstance(value, str):
        return value, {}
    match = _PRESET_TEXT_TERMINATOR_RE.search(value)
    if not match:
        return value, {}
    clean = value[:match.start()].strip()
    tail = {}
    for token in value[match.start():].split():
        if "=" not in token:
            return clean, None
        key, val = token.split("=", 1)
        key = key.strip().lower()
        if not key or key in tail:
            return clean, None
        tail[key] = val.strip()
    return clean, tail


def expand_flow_preset(name, preset, params=None, *, guild_id=None, guild=None):
    """Expand one preset template into a normal rule dict.

    ``params`` maps preset parameter names to raw string values
    (``text=`` may be multi-word; callers tokenise it). Guild names
    for channel/role/user params are resolved here; everything else
    is core's ``expand_preset``. Returns ``(data, "")`` or
    ``(None, reason_key)`` with the same reason keys
    ``parse_add_rest`` uses, so the ekle reply stays localized. The
    returned dict always carries ``cooldown_seconds`` (0 when the
    preset was given none), matching the full grammar's shape.
    """
    normalised = {}
    for k, v in dict(params or {}).items():
        lowered_key = str(k).strip().lower()
        if lowered_key in normalised:
            return None, "unknown_option"
        normalised[lowered_key] = str(v)
    params = normalised
    preset_name = str(preset or "").strip().lower().replace("_", "-")
    if flow_core.preset_registry_entry(preset_name) is None:
        return None, "unknown_preset"
    resolved = dict(params)
    # An unquoted ``text=`` terminates at the next known param token
    # even when params arrive as a dict (verbatim templates copy):
    # split here so a swallowed ``channel=<name>`` still resolves
    # against the guild below instead of polluting the template.
    for text_key in ("text", "template"):
        if isinstance(resolved.get(text_key), str):
            clean, tail = _split_preset_text(resolved[text_key])
            if tail is None:
                return None, "unknown_option"
            for tail_key, tail_value in tail.items():
                if tail_key in resolved:
                    return None, "unknown_option"
                resolved[tail_key] = tail_value
            resolved[text_key] = clean
    for key in ("channel", "channel_id"):
        if resolved.get(key):
            channel_id = _extract_channel_id(resolved[key], guild)
            if not channel_id:
                return None, "bad_channel"
            resolved[key] = channel_id
    for key in ("revoke_role", "grant_role", "revoke_role_id",
                "grant_role_id", "revoke", "grant", "old_role", "new_role",
                "role", "role_id"):
        if resolved.get(key):
            role_id = _extract_role_id(resolved[key], guild)
            if not role_id or str(role_id) == str(guild_id or ""):
                return None, "bad_role"
            resolved[key] = role_id
    for key in ("user", "user_id", "actor_id"):
        if resolved.get(key):
            user_id = _extract_actor_id(resolved[key], guild)
            if not user_id:
                return None, "bad_actor"
            resolved[key] = user_id
    rule, reason = flow_core.expand_preset(
        preset_name, resolved, rule_name=name)
    if rule is None:
        return None, reason
    rule["cooldown_seconds"] = int(rule.get("cooldown_seconds") or 0)
    return rule, ""


def _expand_preset_rest(name, segments, *, guild_id=None, guild=None):
    """Tokenise ``from=`` rest segments into preset params and expand.

    Params are ``key=value`` tokens (``|`` separators optional);
    ``text=`` consumes the rest of its segment, mirroring the full
    grammar's multi-word templates — except that an unquoted
    ``text=`` terminates at the next known preset param token
    (``channel=``, ``emoji=``, ...; see ``_PRESET_PARAM_TOKENS``),
    so a verbatim templates-list copy in ``text=... channel=...``
    order keeps its channel. A bare token (no ``=``) is an
    unknown option, same as the pipe grammar.
    """
    preset = ""
    params = {}
    for segment in segments:
        if not segment:
            continue
        head = segment
        text_match = _PRESET_TEXT_RE.search(segment)
        if text_match:
            if "text" in params:
                return None, "unknown_option"
            rest = segment[text_match.end():]
            terminator = _PRESET_TEXT_TERMINATOR_RE.search(rest)
            if terminator:
                params["text"] = rest[:terminator.start()].strip()
                head = (segment[:text_match.start()] + " "
                        + rest[terminator.start():].strip())
            else:
                params["text"] = rest.strip()
                head = segment[:text_match.start()]
        for token in head.split():
            if "=" not in token:
                return None, "unknown_option"
            key, value = token.split("=", 1)
            key = key.strip().lower()
            if not key:
                return None, "unknown_option"
            if key == "from":
                if preset:
                    return None, "unknown_option"
                preset = value.strip()
            else:
                if key in params:
                    return None, "unknown_option"
                params[key] = value.strip()
    return expand_flow_preset(
        name, preset, params, guild_id=guild_id, guild=guild)


def parse_add_rest(rest, *, guild_id=None, guild=None):
    """Parse ``f.flow add`` arguments into a rule dict for validation.

    Grammar (``|`` separates segments, options are ``key=value``)::

        <name> from=selam-reaction channel=#general emoji=👋 (preset sugar)
        <name> | on=level_up | min_level=15 | action=grant_role role=@Role
        <name> | on=voice_join | action=send_message channel=#general text=hello {user}
        <name> | on=voice_leave | action=timeout minutes=30
        <name> | on=member_join | has_role=@Role | action=send_message text=welcome {user}
        <name> | on=voice_join | actor_is=<@user> | action=send_message text=they are here
        <name> | on=message_created | msg_burst=20/3m | action=send_message text=slow down {user}

    ``msg_burst=<count>/<window>`` (FLOW6-BURST) is the velocity
    grammar: ``count`` is 1-100 messages, ``window`` is seconds or
    carries an ``s``/``m`` suffix (``90``, ``90s``, ``3m``), max 600s.
    ``msg_burst=<count>`` alone uses the default 180s window. The
    condition needs the ``FLOW_BURST_CONDITIONS_ENABLED`` feature
    gate (default off) at fire time. ``burst_count=``/``burst_window=``
    are deliberately NOT accepted — one segment, one grammar.

    ``text=`` consumes the rest of its segment (templates may contain
    spaces). Multiple ``action=`` segments build the action list.
    ``kanal=`` is accepted as a legacy alias of ``channel_is=``. The
    ``timeout`` action needs the rule owner to hold Moderate Members
    at fire time and is floored to once per hour per (rule, user) by
    the dispatcher regardless of ``cooldown=``.

    FLOW6 boolean combinators (FLOW-PHASE4-DESIGN §2.2; top-level
    entries are AND-ed, <=3 leaves total, group depth <=2):
    ``group=any`` opens an OR group and ``group=end`` closes it, with
    ordinary condition segments between them; ``not_<key>=<value>``
    negates one condition::

        <name> | on=level_up | not_has_role=@Muted | group=any | has_role=@A | min_level=10 | group=end | action=...

    Kept aliases from the first FLOW6 draft: ``!`` negation prefix and
    one-segment ``any_of=<cond>;<cond>`` (alias ``or=``). Grammar
    errors are hard errors (``bad_group``): nested ``group=any``,
    ``group=end`` without an open group, an unclosed group at end of
    input, or a non-condition segment inside a group. Warning:
    ``not_min_level=`` on a ``level_up`` rule is true on every level-up
    that does not cross the threshold, so it can fire repeatedly
    unless a cooldown is set (design §2.2).
    Returns ``(data, "")`` or ``(None, reason_key)``.
    """
    if not rest or not str(rest).strip():
        return None, "missing_name"
    segments = [s.strip() for s in str(rest).split("|")]
    # PRESET templates v1: a ``from=`` token selects the preset
    # grammar (``<name> from=<preset> [params...]``, pipes optional);
    # expansion yields an ordinary rule dict for the same validation
    # and storage path below. The name is the first token (the preset
    # form carries no pipe after it), unless a ``from=`` token rides
    # in a later segment after a pipe-delimited name.
    first_tokens = segments[0].split()
    if len(first_tokens) > 1 and any(
            token.lower().startswith("from=")
            for token in first_tokens[1:]):
        name = first_tokens[0]
        if not name or len(name) > 64:
            return None, "bad_name"
        return _expand_preset_rest(
            name, [" ".join(first_tokens[1:])] + segments[1:],
            guild_id=guild_id, guild=guild)
    name = segments[0].strip()
    if not name or len(name) > 64:
        return None, "bad_name"
    if any(_segment_selects_preset(segment) for segment in segments[1:]):
        return _expand_preset_rest(
            name, segments[1:], guild_id=guild_id, guild=guild)
    event_type = ""
    conditions = []
    in_group = None  # FLOW6: list of member entries while group=any is open
    actions = []
    cooldown = 0
    for segment in segments[1:]:
        if not segment:
            continue
        lowered = segment.lower()
        if lowered.startswith("group="):
            # FLOW6 design §2.2: group=any ... group=end OR group.
            group_value = segment.split("=", 1)[1].strip().lower()
            if group_value == "any":
                if in_group is not None:
                    return None, "bad_group"
                in_group = []
            elif group_value == "end":
                if in_group is None or len(in_group) < 2:
                    return None, "bad_group"
                conditions.append({"op": "or", "children": in_group})
                in_group = None
            else:
                return None, "bad_group"
        elif lowered.startswith("on="):
            if in_group is not None:
                return None, "bad_group"
            # Only the first token is the event. Extra tokens mean the
            # admin omitted the ``|`` separator before a condition or
            # action (FLOW3 S25) — that is an unknown-option segment,
            # not a bad event, even when the event itself is valid.
            parts = segment[3:].strip().split()
            if parts and (len(parts) != 1 or "," in parts[0]):
                return None, "unknown_option"
            event_type = parts[0].lower() if parts else ""
        elif lowered.startswith("any_of=") or lowered.startswith("or="):
            if in_group is not None:
                return None, "bad_group"
            # FLOW6 alias OR group: `any_of=<token>;<token>[;...]` in ONE
            # segment (canonical form is group=any...group=end above).
            # Members reuse the leaf grammar (incl. negation); a nested
            # group member rejects.
            body = segment.split("=", 1)[1]
            parts = [p.strip() for p in body.split(";") if p.strip()]
            if len(parts) < 2:
                return None, "bad_any_of"
            leaves = []
            for part in parts:
                leaf, reason = _parse_bool_leaf(
                    part, guild_id=guild_id, guild=guild)
                if leaf is None:
                    # An unrecognised group member is a malformed
                    # group, not an unknown top-level option.
                    return None, "bad_any_of" if reason == "unknown_option" else reason
                leaves.append(leaf)
            conditions.append({"op": "or", "children": leaves})
        elif lowered.startswith("!any_of=") or lowered.startswith("!or=") \
                or lowered.startswith("!group=") \
                or lowered.startswith("not_any_of=") \
                or lowered.startswith("not_or="):
            # The pipe grammar has no NOT-of-a-group segment.
            return None, "bad_group"
        elif _parse_condition_token(segment, guild_id=guild_id, guild=guild)[2] \
                or segment.startswith("!") or lowered.startswith("not_"):
            # Leaf condition token, optionally negated (`not_`/`!`).
            # Inside a group the entry routes to the group member list.
            condition, reason = _parse_bool_leaf(
                segment, guild_id=guild_id, guild=guild)
            if condition is None:
                return None, reason
            (in_group if in_group is not None else conditions).append(condition)
        elif lowered.startswith("cooldown="):
            if in_group is not None:
                return None, "bad_group"
            value = _safe_int(segment.split("=", 1)[1])
            if value is None or value < 0 or value > 86400:
                return None, "bad_cooldown"
            cooldown = value
        elif lowered.startswith("action="):
            if in_group is not None:
                return None, "bad_group"
            action, reason = _parse_action_segment(segment, guild_id=guild_id, guild=guild)
            if action is None:
                return None, reason
            actions.append(action)
        else:
            return None, "bad_group" if in_group is not None else "unknown_option"
    if in_group is not None:
        return None, "bad_group"
    if not event_type:
        return None, "missing_event"
    if not actions:
        return None, "missing_action"
    return {
        "name": name,
        "event_type": event_type,
        "conditions": conditions,
        "actions": actions,
        "cooldown_seconds": cooldown,
    }, ""


def _safe_int(text):
    try:
        return int(str(text).strip())
    except (TypeError, ValueError):
        return None


def _parse_msg_burst(text):
    """Parse ``<count>[/<window>]`` -> ``(count, window_seconds)`` or None.

    Strict decimal only (no signs/floats/spaces inside a token):
    count 1..BURST_MAX_COUNT, window bare seconds or ``s``/``m``
    suffixed, 1..BURST_MAX_WINDOW_SECONDS. Bare count uses the
    default window. Caps/defaults come from core so parser, graph
    and matcher can never drift apart.
    """
    value = str(text or "").strip()
    if not value or any(ch.isspace() for ch in value):
        return None
    parts = value.split("/")
    if len(parts) > 2 or not parts[0].isascii() or not parts[0].isdigit():
        return None
    count = _safe_int(parts[0])
    if count is None or not (1 <= count <= flow_core.BURST_MAX_COUNT):
        return None
    if len(parts) == 1:
        return count, flow_core.BURST_DEFAULT_WINDOW_SECONDS
    raw_window = parts[1].strip().lower()
    multiplier = 1
    if raw_window.endswith("m"):
        multiplier, raw_window = 60, raw_window[:-1]
    elif raw_window.endswith("s"):
        raw_window = raw_window[:-1]
    if not raw_window or not raw_window.isascii() or not raw_window.isdigit():
        return None
    window = _safe_int(raw_window)
    if window is None:
        return None
    window *= multiplier
    if not (1 <= window <= flow_core.BURST_MAX_WINDOW_SECONDS):
        return None
    return count, window


def _parse_action_segment(segment, *, guild_id=None, guild=None):
    tokens = segment.split()
    body = tokens[1:] if tokens and tokens[0].lower().startswith("action=") else []
    kind = tokens[0].split("=", 1)[1].strip().lower() if tokens else ""
    options = {}
    text_value = None
    for index, token in enumerate(body):
        if token.lower().startswith("text="):
            # text= consumes the remainder of the segment verbatim.
            start = segment.lower().index("text=")
            text_value = segment[start + 5:]
            break
        if "=" in token:
            key, value = token.split("=", 1)
            options[key.strip().lower()] = value.strip()
    # FLOW3 S10: ``text=hi, action=grant_xp ...`` would swallow the
    # second action into the template verbatim. Reject it here so the
    # localized comma_action sentence can name the ``|`` pipe form.
    if text_value is not None and _COMMA_ACTION_RE.search(text_value):
        return None, "comma_action"
    if kind == "send_message":
        template = text_value if text_value is not None else options.get("text", "")
        if not template.strip():
            return None, "bad_template"
        channel_id = _extract_channel_id(options.get("channel"), guild) if options.get("channel") else None
        action = {"kind": kind, "template": template.strip()}
        if channel_id:
            action["channel_id"] = channel_id
        return action, ""
    if kind == "send_embed":
        # FLOW6: title=/text=/footer= are multi-word fields; scan for
        # the closed key markers in any order (each value runs to the
        # next marker). color=/channel= are single tokens among them.
        markers = list(re.finditer(
            r"(?i)(?:^|\s)(title|text|footer|color|channel)=", segment))
        fields = {}
        for idx, match in enumerate(markers):
            start = match.end()
            end = markers[idx + 1].start() if idx + 1 < len(markers) else len(segment)
            fields[match.group(1).lower()] = segment[start:end].strip()
        title = fields.get("title", "")
        template = fields.get("text", "")
        footer = fields.get("footer", "")
        if not title and not template:
            return None, "bad_template"
        for _field in (title, template, footer):
            if _field and _COMMA_ACTION_RE.search(_field):
                return None, "comma_action"
        action = {"kind": kind}
        if title:
            action["title"] = title
        if template:
            action["template"] = template
        if fields.get("footer"):
            action["footer"] = fields["footer"]
        if fields.get("color"):
            colour = flow_core.parse_embed_color(fields["color"].strip())
            if colour is None:
                return None, "bad_color"
            action["color"] = colour
        if fields.get("channel"):
            channel_id = _extract_id(fields["channel"].strip(), guild)
            if channel_id:
                action["channel_id"] = channel_id
        return action, ""
    if kind in ("grant_role", "revoke_role"):
        role_id = _extract_role_id(options.get("role"), guild)
        if not role_id or str(role_id) == str(guild_id or ""):
            return None, "bad_role"
        return {"kind": kind, "role_id": role_id}, ""
    if kind in ("timeout", "timeout_member"):
        minutes = _safe_int(options.get("minutes", ""))
        # Range checked here (not only in validate_rule) so the admin
        # gets the arg-specific bad_minutes sentence instead of the
        # generic bad_action_params rejection (blind audit round 2).
        if minutes is None or minutes < 1 \
                or minutes > flow_core.TIMEOUT_MAX_MINUTES:
            return None, "bad_minutes"
        return {"kind": "timeout_member", "minutes": minutes}, ""
    if kind in ("untimeout", "untimeout_member"):
        # Undo path for a flow timeout (mod-panel untimeout parity).
        return {"kind": "untimeout_member"}, ""
    if kind in ("add_reaction", "reaction", "react"):
        emoji = (options.get("emoji") or "").strip()
        # Same validity rule as core validation, checked at parse time
        # so the rejection names the emoji argument (bad_emoji).
        if not emoji or not flow_core._valid_emoji(emoji):
            return None, "bad_emoji"
        action = {"kind": "add_reaction", "emoji": emoji}
        channel_id = _extract_channel_id(options.get("channel"), guild) if options.get("channel") else None
        if channel_id:
            action["channel_id"] = channel_id
        return action, ""
    if kind in ("set_nickname", "nickname"):
        template = text_value if text_value is not None else options.get("text", "")
        if template is None or not str(template).strip():
            return None, "bad_template"
        return {"kind": "set_nickname", "template": str(template).strip()}, ""
    if kind in ("grant_xp", "xp"):
        amount = _safe_int(options.get("amount", ""))
        # Range mirrors the core per-fire cap so the rejection names
        # the amount argument (bad_amount) instead of the generic
        # bad_action_params code.
        if amount is None or amount < 1 or amount > flow_core.XP_MAX_PER_FIRE:
            return None, "bad_amount"
        return {"kind": "grant_xp", "amount": amount}, ""
    if kind in ("grant_coins", "coins"):
        amount = _safe_int(options.get("amount", ""))
        if amount is None or amount < 1 \
                or amount > flow_core.COINS_MAX_PER_FIRE:
            return None, "bad_amount"
        return {"kind": "grant_coins", "amount": amount}, ""
    if kind in ("invoke_command", "invoke"):
        # FLOW-P3 3C: structured argv only — key=<registry key>,
        # target=actor|<@member|id>, channel=event|<#channel|id>.
        # FLOW11 slowmode: seconds=<0..3600> is REQUIRED (flow cap,
        # stricter than the manual 21600) and target= is meaningless
        # (the schema has no member ref) — both reject as bad_invoke
        # here; core validation re-checks the full closed schema.
        # Free text / command strings are not parseable here at all;
        # core validation re-checks the registry key + argv schema.
        flow_command_key = (options.get("key") or "").strip()
        if not flow_command_key:
            return None, "bad_invoke"
        flow_args = {}
        _entry = flow_core.invoke_registry_entry(flow_command_key)
        _schema = (_entry or {}).get("arg_schema") or {}
        target_opt = (options.get("target") or "").strip()
        if "seconds" in _schema:
            if target_opt:
                return None, "bad_invoke"
            raw_seconds = (options.get("seconds") or "").strip()
            if (not raw_seconds or not raw_seconds.isascii()
                    or not raw_seconds.isdigit()):
                return None, "bad_invoke"
            seconds = _safe_int(raw_seconds)
            _spec = _schema["seconds"]
            if (seconds is None or seconds < _spec.get("min", 0)
                    or seconds > _spec.get(
                        "max", flow_core.SLOWMODE_MAX_SECONDS)):
                return None, "bad_invoke"
            flow_args["seconds"] = seconds
        elif target_opt:
            if target_opt.lower() == "actor":
                flow_args["target_member_ref"] = "actor"
            else:
                target_id = _extract_actor_id(target_opt, guild)
                if not target_id:
                    return None, "bad_invoke"
                flow_args["target_member_ref"] = target_id
        channel_opt = (options.get("channel") or "").strip()
        if channel_opt:
            if channel_opt.lower() == "event":
                flow_args["target_channel_ref"] = "event"
            else:
                channel_id = _extract_channel_id(channel_opt, guild)
                if not channel_id:
                    return None, "bad_invoke"
                flow_args["target_channel_ref"] = channel_id
        return {
            "kind": "invoke_command",
            "flow_command_key": flow_command_key,
            "flow_args": flow_args,
        }, ""
    return None, "action_not_allowlisted"


def _perm_flags(permissions) -> set:
    """Flag-name set for a discord.Permissions object, best effort."""
    flags = set()
    if permissions is None:
        return flags
    for name in (
        "administrator", "manage_guild", "manage_roles", "kick_members",
        "ban_members", "mention_everyone", "moderate_members",
        "send_messages", "view_channel", "manage_nicknames", "add_reactions",
        "embed_links", "manage_channels",
    ):
        if getattr(permissions, name, False):
            flags.add(name)
    return flags


# ---------------------------------------------------------------------------
# FLOW-P3 slice 3C leaf adapters. The executor selects a leaf ONLY by
# registry key from this dict (mirroring core.INVOKE_REGISTRY), never
# by dispatching a discord.py command and never with a synthesized
# ctx/interaction (design §3.1). Leaf signature:
# ``(db, guild, target_member, channel, loc) -> bool`` (sent?).
# Adapters receive no audit accessor and write no audit rows (§3.8/R20);
# only the cog audits, via _audit. ``args`` is the validated
# structured argv (FLOW11: slowmode's bounded ``seconds``).
# ---------------------------------------------------------------------------

async def _leaf_rep_count(db, guild, target_member, channel, loc, args=None) -> bool:
    """Leaf behind ``rep count [@member]`` (read-only).

    Reuses the exact leaf reads of the manual command's count display
    (total + next threshold reward) without its ctx/reply plumbing;
    the send carries mentions-off discipline like every flow send.
    """
    from Commands.reputation import _fmt_num
    from core.rep import next_reward

    total = await db.get_rep_total(guild.id, target_member.id)
    rewards = await db.get_rep_rewards(guild.id)
    upcoming = next_reward(total, rewards)
    if upcoming is None:
        next_text = t("rep.count.no_next", loc)
    else:
        threshold, role_id = upcoming
        role = guild.get_role(int(role_id)) if hasattr(guild, "get_role") else None
        role_text = role.mention if role is not None else t(
            "rep.count.role_id_text", loc, role_id=role_id
        )
        next_text = t(
            "rep.count.next_reward", loc,
            remaining=_fmt_num(threshold - total, loc), role=role_text,
        )
    name = str(getattr(target_member, "display_name", "") or "")[:flow_core.MAX_NAME_CHARS]
    embed = discord.Embed(
        title=t("rep.count.title", loc),
        description=t(
            "rep.count.body", loc,
            name=name, total=_fmt_num(total, loc),
            next=next_text,
        ),
        color=discord.Color.gold(),
    )
    await channel.send(
        embed=embed,
        allowed_mentions=discord.AllowedMentions(
            everyone=False, users=False, roles=False
        ),
    )
    return True


async def _leaf_slowmode(db, guild, target_member, channel, loc, args=None) -> bool:
    """Leaf behind ``kanal slowmode <seconds> [#channel]`` (FLOW11).

    The only mutating invoke adapter: sets the target channel's
    slowmode delay via ``channel.edit`` with the stable flow audit
    reason ``flow:slowmode`` (the manual path uses the localized
    ``mod.slowmode_audit_reason`` — the flow reason is deliberately
    distinct so audit-log readers can tell flow edits apart).
    Seconds are re-range-checked here as the last line of defense
    (0..3600 flow cap; the manual command allows 21600). Emits no
    flow event and sends nothing to chat.
    """
    if channel is None or not isinstance(args, dict):
        return False
    seconds = args.get("seconds")
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        return False
    if seconds < 0 or seconds > flow_core.SLOWMODE_MAX_SECONDS:
        return False
    edit = getattr(channel, "edit", None)
    if edit is None:
        return False
    await edit(slowmode_delay=seconds, reason="flow:slowmode")
    return True


# FLOW11: rep_count (read-only) plus slowmode (the single mutating
# leaf, panic-blocked in core). Both keys mirror INVOKE_REGISTRY.
INVOKE_LEAF_ADAPTERS = {
    "rep_count": _leaf_rep_count,
    "slowmode": _leaf_slowmode,
}


def _resolve_invoke_target(guild, member, args):
    """(target_member, missing) for a validated invoke argv target ref."""
    ref = str((args or {}).get("target_member_ref") or "actor")
    if ref == "actor":
        return member, member is None
    try:
        target = guild.get_member(int(ref)) if guild is not None else None
    except Exception:
        target = None
    return target, target is None


def _resolve_invoke_channel(guild, channel, args):
    """(output_channel, missing) for a validated invoke argv channel ref."""
    ref = str((args or {}).get("target_channel_ref") or "event")
    if ref == "event":
        return channel, channel is None
    try:
        resolved = guild.get_channel(int(ref)) if guild is not None else None
    except Exception:
        resolved = None
    return resolved, resolved is None


def _synthetic_member(ctx, exclude_id=None):
    """Actor shape for a dry-run: the author, or another ordinary member
    when the author is the guild owner (grant/timeout rules deny the
    guild-owner target, so an owner-authored rule could never record a
    successful dry-run against themselves and could never enable).
    The permission ceiling still evaluates the rule owner separately.

    ``exclude_id`` (FLOW-UX-PERSONA2): when the author is the rule
    owner, substitute another member as well — set_nickname/timeout
    deny the rule-owner target, so a non-owner manager's own rule
    could never record a successful dry-run against themselves
    either. The substitute is a preview actor only; no Discord
    mutation happens in a dry-run.
    """
    guild = getattr(ctx, "guild", None)
    member = getattr(ctx, "author", None)
    if member is None or guild is None:
        return member
    member_id = str(getattr(member, "id", ""))
    if member_id != str(getattr(guild, "owner_id", "")) \
            and not (exclude_id and member_id == str(exclude_id)):
        return member
    for candidate in getattr(guild, "members", None) or ():
        if getattr(candidate, "bot", False):
            continue
        if str(getattr(candidate, "id", "")) == str(guild.owner_id):
            continue
        if exclude_id and str(getattr(candidate, "id", "")) == str(exclude_id):
            continue
        return candidate
    return member


def _dry_run_member(ctx, record):
    """Preview actor for a dry-run of ``record`` (blind audit round 2).

    Rule-owner substitution applies only to actions that deny the
    rule-owner target (set_nickname/timeout family); other dry-runs
    keep previewing as the author exactly as before. Used for both
    the synthetic event actor and the handle_event target member so
    the preview verdicts agree. An ``actor_is`` condition instead
    previews as that configured user when they are a guild member,
    so the synthetic event satisfies the rule's own condition (the
    same resolvability rule channel_is dry-runs follow); an
    unresolvable actor_is keeps the author preview and no-matches.
    """
    record = record or {}
    # Positive-leaf walk (AND positions + OR first child; NOT-wrapped
    # leaves never target an actor): a nested actor_is still previews
    # as its configured user, a negated one never does.
    _targeted = []

    def _collect_actor(_entry, _negated=False):
        if not isinstance(_entry, dict):
            return
        if "op" in _entry or "any_of" in _entry:
            _op = _entry.get("op") or "or"
            _children = (_entry.get("children") if "op" in _entry
                         else _entry.get("any_of")) or ()
            if _op == "not":
                return
            if _op == "or" and _children:
                _collect_actor(_children[0], _negated)
            return
        if _negated or _entry.get("not") is True:
            return
        _targeted.append(_entry)

    for _entry in record.get("conditions") or ():
        _collect_actor(_entry)
    for condition in _targeted:
        if (condition or {}).get("kind") == "actor_is" \
                and (condition or {}).get("actor_id"):
            guild = getattr(ctx, "guild", None)
            # ASCII snowflake only (web/live parity): a tampered
            # non-ASCII digit string must fail closed here too —
            # int() would parse it and resolve the real member,
            # previewing a condition live matching never satisfies.
            target = flow_core._ascii_snowflake(condition["actor_id"])
            if not target:
                # Keep the author preview (web mirror parity): never
                # resolve the tampered id, and do not fall through to
                # _synthetic_member's owner substitution, which would
                # pick another member as the preview actor.
                return getattr(ctx, "author", None)
            for candidate in getattr(guild, "members", None) or ():
                if str(getattr(candidate, "id", "")) == target:
                    return candidate
            get_member = getattr(guild, "get_member", None)
            if get_member is not None:
                try:
                    found = get_member(int(target))
                except Exception:
                    found = None
                if found is not None:
                    return found
            break
    needs_substitute = any(
        (a or {}).get("kind") in ("set_nickname", "timeout_member",
                                  "untimeout_member")
        for a in record.get("actions") or ())
    return _synthetic_member(
        ctx,
        exclude_id=record.get("created_by") if needs_substitute else None)


def _notice_safe_name(name) -> str:
    """Sanitize a rule name for a notice line (no pings, no new lines)."""
    text = str(name or "?").replace("\r", " ").replace("\n", " ")
    text = text.replace("@everyone", "@\u200beveryone").replace("@here", "@\u200bhere")
    return text[:64]


def _fmt_ts(value, loc) -> str:
    if not value:
        return t("flows.stats_never", loc)
    return str(value)[:19]


def _cycle_label(cycle, rules, loc) -> str:
    """Human, localized cycle label for the save/enable rejection.

    Renders rule *names* (never raw hex ids — persona-p3 D1); a rule
    with no usable name, or an id absent from ``rules``, renders as
    the localized unnamed-flow label.
    """
    names = {}
    for rule in rules or ():
        if isinstance(rule, dict):
            names[str(rule.get("id"))] = _notice_safe_name(rule.get("name"))
    unnamed = t("flows.cycle_unnamed_rule", loc)
    parts = []
    for rid in cycle or ():
        name = names.get(str(rid), "")
        parts.append(name if name and name != "?" else unnamed)
    return " -> ".join(parts) if parts else unnamed


def _rule_actions_label(record) -> str:
    """Stored action kinds for a ``liste`` line (FLOW3 S10).

    Losses must be visible: a rule created with fewer actions than
    intended shows exactly the kinds that were stored. ``?`` when a
    malformed/legacy row carries no readable kind.
    """
    kinds = []
    for action in (record or {}).get("actions") or ():
        if isinstance(action, dict):
            kind = str(action.get("kind") or "").strip()
        else:
            kind = str(action or "").strip()
        if kind:
            kinds.append(_notice_safe_name(kind))
    return ", ".join(kinds) if kinds else "?"


# FLOW6-BURST: in-memory rolling message-velocity window. Only
# (guild, actor) ids and monotonic timestamps are stored — never
# message text. Bounds are code constants: at most
# BURST_TRACKER_MAX_ACTORS actors (LRU-evicted) each keeping at most
# BURST_MAX_COUNT timestamps (the largest valid threshold, so a
# longer deque could never change a crossing decision), pruned
# lazily to BURST_MAX_WINDOW_SECONDS on every access. The clock is
# injectable so tests can drive expiry deterministically.
BURST_TRACKER_MAX_ACTORS = 4096


class MessageBurstTracker:
    """Rolling per-(guild, actor) message timestamps, bounded."""

    def __init__(self, clock=None, *, max_actors=BURST_TRACKER_MAX_ACTORS,
                 max_per_actor=flow_core.BURST_MAX_COUNT):
        self.clock = clock or time.monotonic
        self.max_actors = max(1, int(max_actors))
        self.max_per_actor = max(1, int(max_per_actor))
        self._windows = collections.OrderedDict()

    def _prune(self, deque, now):
        cutoff = now - flow_core.BURST_MAX_WINDOW_SECONDS
        while deque and deque[0] <= cutoff:
            deque.popleft()

    def record(self, guild_id, actor_id, windows=()):
        """Record one message; return ``(prev_counts, curr_counts)``.

        Counts are per requested window (seconds), computed before
        and after appending ``now`` so the pure core matcher can
        apply crossing semantics.
        """
        now = float(self.clock())
        key = (str(guild_id), str(actor_id))
        deque = self._windows.get(key)
        if deque is None:
            while len(self._windows) >= self.max_actors:
                self._windows.popitem(last=False)
            deque = collections.deque(maxlen=self.max_per_actor)
            self._windows[key] = deque
        else:
            self._windows.move_to_end(key)
        self._prune(deque, now)
        wanted = []
        for window in windows or ():
            window = flow_core._strict_int(window)
            if window is not None and window not in wanted:
                wanted.append(window)
        previous = {w: sum(1 for ts in deque if ts > now - w) for w in wanted}
        deque.append(now)
        current = {w: sum(1 for ts in deque if ts > now - w) for w in wanted}
        return previous, current

    def count(self, guild_id, actor_id, window):
        """Live count in ``window`` seconds; prunes lazily."""
        key = (str(guild_id), str(actor_id))
        deque = self._windows.get(key)
        if deque is None:
            return 0
        now = float(self.clock())
        self._prune(deque, now)
        if not deque:
            del self._windows[key]
            return 0
        self._windows.move_to_end(key)
        return sum(1 for ts in deque if ts > now - window)

    def timestamps(self, guild_id, actor_id):
        """Stored timestamps for one actor (test/diagnostic aid)."""
        deque = self._windows.get((str(guild_id), str(actor_id)))
        return tuple(deque) if deque is not None else ()

    def __len__(self):
        return len(self._windows)


class Flows(commands.Cog):
    """Logic flows: rule management commands and the live executor."""

    def __init__(self, bot):
        self.bot = bot
        self.category = _CATEGORY
        self.category_emoji = "🔀"
        self.bot_ref = bot
        self.limiter = flow_core.FlowLimiter()
        self.burst_tracker = MessageBurstTracker()
        self.breakers = flow_core.BreakerTracker()
        self.notices = flow_core.NoticeRateLimiter()
        # FLOW-NIGHT-6: per-guild execution serialization (item 3) —
        # one event's dispatch+execution completes before the next
        # event in the same guild reads counters or fires, so the
        # daily cap and actor stamps can never be raced stale.
        self._guild_locks = {}
        # FLOW-LOAD: last breaker snapshot actually persisted (or known
        # absent = all-zero) per (guild, rule) composite key, so healthy
        # fires whose snapshot did not change cost no DB write.
        self._breaker_persisted = {}
        # (guild, actor) pairs whose persisted stamps were already
        # seeded into the limiter, and (guild, rule) pairs whose
        # breaker state was already restored, this process.
        self._actor_seeded = set()
        self._breaker_loaded = set()
        # M-11: per-guild suppressed bot-origin counters (and the last
        # suppression reason seen) so loop-shaped traffic is visible
        # without an audit row per dropped event.
        self.suppressed_bot_origin_counts = {}
        self.suppressed_bot_origin_last = {}
        # M-11: sub-count of decision-less drops (in-flight), which
        # drives sampled auditing independently of dispatch-path
        # suppressions (those already get one decision audit row).
        self._suppressed_sampled_counts = {}
        # M-9: (guild, rule) pairs whose suspension could not be
        # persisted yet. Consulted by the dispatcher (and the
        # execution recheck) until the suspend write succeeds, so a
        # persist failure can never silently re-enable a rule.
        self._memory_suspended = set()
        # M-10: per-(guild, rule) 429 backoff state — monotonic
        # deadline, consecutive-429 streak, last computed delay.
        self._rate_limit_backoff_until = {}
        self._rate_limit_streak = {}
        self._rate_limit_backoff_delay = {}
        # FLOW6 v1: in-memory voice/stream minute totals (restart-lossy,
        # see VoiceTimeTracker). Lazily recreated by
        # _get_voice_tracker for cogs built without __init__ in tests.
        self._voice_tracker = VoiceTimeTracker()

    def _get_voice_tracker(self):
        tracker = getattr(self, "_voice_tracker", None)
        if tracker is None:
            tracker = self._voice_tracker = VoiceTimeTracker()
        return tracker

    def _track_voice_time(self, event, guild, member, *, dry_run=False,
                          persisted_totals=None):
        """Open/close tracker segments for this event and enrich its ctx.

        Live events mutate the tracker (voice_join opens, voice_leave
        closes voice + stream); dry-runs only snapshot (live-inclusive,
        non-mutating) so a preview never steals a real session. The
        enriched ``voice_minutes``/``stream_minutes`` keys are what
        core ``condition_matches`` consumes — core stays pure. Every
        gateway event gets the keys (completed totals + live elapsed);
        in v1 only ``voice_leave`` rules may carry the duration
        conditions (core ``validate_rule``), so other events simply
        read the same snapshot harmlessly.
        ``persisted_totals=(db_voice_seconds, db_stream_seconds)``
        switches the snapshot to the persistence formula (DB day-sum
        + unflushed remainder + live segment); the async read path
        supplies it only when persistence is ON and a loaded rule
        carries a voice-time condition. Never raises into the host
        listener.
        """
        try:
            if not isinstance(event, dict) or guild is None or member is None:
                return
            actor_id = event.get("actor_id") or getattr(member, "id", None)
            if not actor_id:
                return
            tracker = self._get_voice_tracker()
            event_type = event.get("type")
            if not dry_run:
                if event_type == "voice_join":
                    tracker.voice_join(guild.id, actor_id)
                elif event_type == "voice_leave":
                    tracker.voice_leave(guild.id, actor_id)
            if persisted_totals is not None:
                totals = tracker.persisted_minutes(
                    guild.id, actor_id,
                    persisted_totals[0], persisted_totals[1])
            else:
                totals = tracker.snapshot(guild.id, actor_id, include_live=True)
            # Dry-run parity (persona-p4): a synthetic event built by
            # ``_synthetic_event`` already carries the rule's own
            # voice/stream threshold in ``voice_minutes`` /
            # ``stream_minutes``. Overwriting it with the (usually
            # zero) tracker snapshot would make every voice-time
            # dry-run fail its own condition, blocking the prescribed
            # create -> test -> enable order. On dry-run, preserve
            # that synthetic value (max with the live snapshot);
            # the tracker itself is never mutated by a dry-run.
            # Fail-closed semantics are unchanged for live events:
            # they always take the tracker totals, and a synthetic
            # value only appears when ``_synthetic_event`` set it.
            if dry_run:
                event["voice_minutes"] = int(max(
                    float(event.get("voice_minutes") or 0),
                    totals["voice_minutes"]))
                event["stream_minutes"] = int(max(
                    float(event.get("stream_minutes") or 0),
                    totals["stream_minutes"]))
            else:
                event["voice_minutes"] = totals["voice_minutes"]
                event["stream_minutes"] = totals["stream_minutes"]
            values = event.get("values")
            if isinstance(values, dict):
                values.setdefault("voice_minutes", event["voice_minutes"])
                values.setdefault("stream_minutes", event["stream_minutes"])
        except Exception:
            log.exception("flows: voice-time tracking failed; event continues")

    def note_voice_stream_transition(self, guild_id, user_id, streaming):
        """Open/close a stream segment from Events/voice.py transitions.

        ``streaming`` truthy opens (duplicate opens keep the earliest
        start), falsy closes. With voice persistence ON a stop (also
        the switch-close path's reopen/close pair) schedules the
        flush of the just-closed stream seconds as a tracked task —
        the hook itself stays synchronous and never raises into the
        host listener. Switch-close proper flushes via the switch's
        ``voice_leave`` in ``handle_event``.
        """
        try:
            tracker = self._get_voice_tracker()
            if streaming:
                tracker.stream_start(guild_id, user_id)
            else:
                tracker.stream_stop(guild_id, user_id)
                if _voice_persistence_on():
                    self._schedule_voice_flush(guild_id, user_id)
        except Exception:
            log.exception("flows: voice-stream transition tracking failed")

    # -- voice-time persistence (FLOW_VOICE_PERSISTENCE_ENABLED) ----------
    # All methods here are inert when the flag is OFF (callers gate),
    # never raise into voice handling, and fall back to the in-memory
    # totals on any DB failure. A failed flush leaves the flushed
    # baseline untouched, so the seconds stay unflushed and retry at
    # the pair's next close.

    def _voice_persist_db(self):
        bot = getattr(self, "bot", None)
        return getattr(bot, "db", None) if bot is not None else None

    @staticmethod
    async def _maybe_await(result):
        if inspect.isawaitable(result):
            return await result
        return result

    def _schedule_voice_flush(self, guild_id, user_id):
        """Schedule a stream-stop flush task; never raises."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        try:
            task = loop.create_task(
                self._flush_voice_persistence(guild_id, user_id))
            tasks = getattr(self, "_voice_flush_tasks", None)
            if tasks is None:
                tasks = self._voice_flush_tasks = set()
            tasks.add(task)
            task.add_done_callback(tasks.discard)
        except Exception:
            log.warning(
                "flows: voice-time flush scheduling failed for %s/%s",
                guild_id, user_id, exc_info=True)

    async def _flush_voice_persistence(self, guild_id, user_id):
        """Credit this pair's pending whole seconds to the DB.

        One additive MERGE upsert (translator ``ON CONFLICT`` path)
        for the pair's unflushed voice+stream seconds, bucketed to
        the UTC close day; 0/0 writes nothing. Flag OFF or no DB =>
        no-op. Returns True when flushed (or nothing to flush).
        """
        if not _voice_persistence_on():
            return False
        db = self._voice_persist_db()
        if db is None:
            return False
        # In-flight guard per pair: two closes racing the same await
        # must not credit the same pending seconds twice. The flush
        # already running re-checks pending after crediting (loop
        # below), so a close landed mid-flush is picked up by it;
        # a concurrent caller simply defers to that flush.
        key = (str(guild_id), str(user_id))
        inflight = getattr(self, "_voice_flush_inflight", None)
        if inflight is None:
            inflight = self._voice_flush_inflight = set()
        if key in inflight:
            return False
        inflight.add(key)
        try:
            tracker = self._get_voice_tracker()
            # Bounded re-check passes (normally exactly one): credit,
            # advance the baseline only on success, then re-read
            # pending so seconds closed during the await are not
            # stranded until the pair's next close.
            for _pass in range(3):
                voice_seconds, stream_seconds = \
                    tracker.pending_flush_seconds(guild_id, user_id)
                if not voice_seconds and not stream_seconds:
                    return True
                day = _voice_persist_day()
                try:
                    adder = getattr(db, "add_flow_voice_seconds", None)
                    if callable(adder):
                        await self._maybe_await(adder(
                            str(guild_id), str(user_id), day,
                            voice_seconds, stream_seconds))
                    else:
                        await self._maybe_await(db.execute(
                            _FLOW_VOICE_UPSERT_SQL,
                            str(guild_id), str(user_id), day,
                            voice_seconds, stream_seconds))
                except Exception as exc:
                    log.warning(
                        "flows: voice-time persistence flush failed for "
                        "%s/%s (%s); seconds stay unflushed and retry at "
                        "next close", guild_id, user_id, exc)
                    return False
                tracker.mark_flushed(guild_id, user_id,
                                     voice_seconds, stream_seconds)
            return True
        finally:
            inflight.discard(key)

    async def _sum_voice_persistence(self, guild_id, user_id):
        """DB all-days (voice, stream) seconds, or None on failure."""
        db = self._voice_persist_db()
        if db is None:
            return None
        summer = getattr(db, "sum_flow_voice_seconds", None)
        if callable(summer):
            result = await self._maybe_await(
                summer(str(guild_id), str(user_id)))
        else:
            row = await self._maybe_await(db.fetchone(
                _FLOW_VOICE_SUM_SQL, str(guild_id), str(user_id)))
            if not row:
                return (0, 0)

            def _pick(name, index):
                try:
                    value = row[name]
                except (KeyError, IndexError, TypeError):
                    try:
                        value = row[index]
                    except (IndexError, TypeError):
                        return 0
                try:
                    return max(0, int(value or 0))
                except (TypeError, ValueError):
                    return 0

            result = (_pick("voice_seconds", 0), _pick("stream_seconds", 1))
        try:
            return (max(0, int(result[0] or 0)), max(0, int(result[1] or 0)))
        except (TypeError, IndexError, ValueError):
            return (0, 0)

    async def _enrich_voice_time_persistence(self, event, guild, member,
                                            rules, *, dry_run=False):
        """Rewrite ctx voice/stream minutes from DB + remainder + live.

        Read gate: persistence ON, a loaded rule carries a
        voice/stream-minutes condition, and a DB is present — one
        PK-prefix SUM for this pair, nothing otherwise. Dry-runs
        read the same way, write nothing, and keep the synthetic
        threshold via ``max`` (parity with ``_track_voice_time``).
        Any DB failure logs a warning and leaves the in-memory
        totals ``_track_voice_time`` already set (fallback).
        """
        if not _voice_persistence_on():
            return
        if not isinstance(event, dict) or guild is None or member is None:
            return
        if not any(flow_core._rule_has_voice_time_condition(rule)
                   for rule in (rules or ())):
            return
        actor_id = event.get("actor_id") or getattr(member, "id", None)
        if not actor_id:
            return
        try:
            db_totals = await self._sum_voice_persistence(
                guild.id, actor_id)
        except Exception as exc:
            log.warning(
                "flows: voice-time persistence read failed for %s/%s "
                "(%s); falling back to in-memory totals",
                guild.id, actor_id, exc)
            return
        if db_totals is None:
            return
        tracker = self._get_voice_tracker()
        totals = tracker.persisted_minutes(
            guild.id, actor_id, db_totals[0], db_totals[1])
        if dry_run:
            event["voice_minutes"] = int(max(
                float(event.get("voice_minutes") or 0),
                totals["voice_minutes"]))
            event["stream_minutes"] = int(max(
                float(event.get("stream_minutes") or 0),
                totals["stream_minutes"]))
        else:
            event["voice_minutes"] = totals["voice_minutes"]
            event["stream_minutes"] = totals["stream_minutes"]
        values = event.get("values")
        if isinstance(values, dict):
            # _track_voice_time already set these from the memory
            # snapshot; overwrite so values match the persisted read.
            values["voice_minutes"] = event["voice_minutes"]
            values["stream_minutes"] = event["stream_minutes"]

    # -- locale / gate ------------------------------------------------------

    async def _loc(self, ctx) -> str:
        return await _resolve_loc(
            getattr(ctx, "bot", None) or self.bot,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        )

    @staticmethod
    def _is_flow_manager(ctx) -> bool:
        """Silent Manage Server check shared by every flows surface."""
        if getattr(ctx, "guild", None) is None:
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        return perms is not None and bool(getattr(perms, "manage_guild", False))

    async def _require_manager(self, ctx) -> bool:
        """Gate the management group: guild-only plus Manage Server."""
        loc = await self._loc(ctx)
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("flows.guild_only", loc))
            return False
        if not self._is_flow_manager(ctx):
            await ctx.send(t("flows.no_permission", loc))
            return False
        return True

    # -- ceiling context ------------------------------------------------------

    def _ceiling_ctx(self, guild, rule, action, member):
        """Build the plain-dict ceiling context from live objects."""
        owner_id = rule.get("created_by")
        owner = guild.get_member(int(owner_id)) if owner_id and str(owner_id).isdigit() else None
        bot_member = guild.me
        role = None
        if action.get("role_id"):
            role = guild.get_role(int(action["role_id"]))
        # Dangling-reference flags (FLOW-NIGHT-6 items 1/5): resolved
        # fresh on every context build, so both the dispatch decision
        # and the execution-time re-check see current reality.
        get_guild = getattr(self.bot, "get_guild", None)
        guild_unavailable = False
        if callable(get_guild):
            try:
                guild_unavailable = get_guild(guild.id) is None
            except Exception:
                guild_unavailable = False
        member_not_in_guild = False
        # Only probe when the guild object actually carries a member
        # registry: at dispatch the actor is gateway-resolved by
        # definition, so a registry-less guild (test fakes) must not
        # turn every present actor into a dangling-target denial and
        # mask the hierarchy ceiling verdict.
        if member is not None and hasattr(guild, "members"):
            try:
                member_not_in_guild = guild.get_member(member.id) is None
            except Exception:
                member_not_in_guild = True
        # RT3-09 (bot enable path): the core ceiling refuses a
        # send_message whose target_channel_missing flag is set, but
        # the bot enable loop only builds _ceiling_ctx (fire time goes
        # through _send_ctx, which sets the flag itself). Resolve the
        # send target here too, fresh, so a dangling channel denies
        # enable instead of storing a dead rule. Mirrors the web
        # _flow_ceiling_ctx: only send_message carries a channel_id
        # target, so other kinds stay unaffected (False).
        target_channel_missing = False
        if action.get("kind") in ("send_message", "send_embed") and action.get("channel_id"):
            try:
                target_channel_missing = (
                    guild.get_channel(int(action["channel_id"])) is None)
            except Exception:
                target_channel_missing = True
        return {
            "guild_unavailable": guild_unavailable,
            "member_not_in_guild": member_not_in_guild,
            "target_role_missing": bool(action.get("role_id")) and role is None,
            "target_channel_missing": target_channel_missing,
            "owner_is_member": owner is not None,
            "owner_is_guild_owner": bool(owner_id and str(owner_id) == str(guild.owner_id)),
            # Phase 2 target-side facts (core.flows ceiling layer):
            # concrete member resolved at fire time, its top role and
            # bot flag drive the hierarchy/self gates. Absent at
            # enable time (member=None) -> hierarchy layer skipped.
            "target_member_present": member is not None,
            "target_member_id": str(member.id) if member is not None else None,
            "target_is_bot": bool(getattr(member, "bot", False)) if member is not None else False,
            "target_top_position": (
                member.top_role.position
                if member is not None and getattr(member, "top_role", None) is not None
                else None
            ),
            "owner_top_position": owner.top_role.position if owner else None,
            "owner_role_ids": {str(r.id) for r in (owner.roles if owner else ())},
            "snapshot_owner_role_ids": set(rule.get("owner_role_ids_snapshot") or ()),
            "owner_permissions": _perm_flags(owner.guild_permissions) if owner else set(),
            "bot_top_position": bot_member.top_role.position if bot_member else None,
            "bot_permissions": _perm_flags(bot_member.guild_permissions) if bot_member else set(),
            "target_role_position": getattr(role, "position", None) if role else None,
            "target_role_permissions": _perm_flags(getattr(role, "permissions", None)) if role else set(),
            "target_is_guild_owner": bool(member is not None and str(member.id) == str(guild.owner_id)),
            # Red-team F2: timeout ceiling needs the target's live
            # hierarchy position and bot-owner status (env OWNER_ID,
            # parsed per call like Commands/fun.py does).
            "target_member_top_position": (
                member.top_role.position
                if member is not None and getattr(member, "top_role", None) is not None
                else None),
            "target_is_bot_owner": bool(
                member is not None and str(member.id) in _bot_owner_ids()),
        }

    def _send_ctx(self, guild, rule, action, event_channel):
        """Send-message permission context for the concrete channel."""
        ctx = self._ceiling_ctx(guild, rule, action, None)
        channel_id = action.get("channel_id") or (event_channel.id if event_channel else None)
        channel = guild.get_channel(int(channel_id)) if channel_id else None
        perms = bot_member_perms = None
        if channel is not None and guild.me is not None:
            try:
                perms = channel.permissions_for(guild.me)
            except Exception:
                perms = None
        flags = _perm_flags(perms)
        ctx["bot_permissions"] = flags if channel is not None else set()
        ctx["target_channel_missing"] = channel is None
        return ctx, channel

    def _build_invoke_ctx(self, guild, rule, action, member, channel, extra=None):
        """Ceiling context for one invoke_command action (FLOW-P3 3C).

        Target-member facts resolve from the argv ref (actor or a
        configured snowflake), bot permissions come from the OUTPUT
        channel (registry bot gate), and the async-prefetched facts
        (guild grant + owner-as-invoker gate) merge last.
        """
        args, _reason = flow_core.validate_invoke_args(
            action.get("flow_command_key"), action.get("flow_args"))
        if args is None:
            args = {}
        # FLOW11: adapters whose closed schema carries no member ref
        # (slowmode) have no member target at all — resolution is
        # skipped so a missing/guild-owner event actor can neither
        # dangling-deny nor guild-owner-deny a channel mutation.
        _entry = flow_core.invoke_registry_entry(
            action.get("flow_command_key")) or {}
        _schema = _entry.get("arg_schema") or {}
        if "target_member_ref" in _schema:
            target, target_missing = _resolve_invoke_target(guild, member, args)
        else:
            target, target_missing = None, False
        ctx = self._ceiling_ctx(guild, rule, action, target)
        out_channel, channel_missing = _resolve_invoke_channel(guild, channel, args)
        perms = None
        if out_channel is not None and getattr(guild, "me", None) is not None:
            try:
                perms = out_channel.permissions_for(guild.me)
            except Exception:
                perms = None
        ctx["bot_permissions"] = _perm_flags(perms) if out_channel is not None else set()
        ctx["invoke_target_missing"] = bool(target_missing)
        ctx["invoke_channel_missing"] = bool(channel_missing or out_channel is None)
        ctx["invoke_target_member_id"] = str(target.id) if target is not None else None
        if extra:
            ctx.update(extra)
        return ctx

    async def _invoke_context(self, db, guild, rules, event, member, channel):
        """Prefetch invoke gate facts keyed by (rule_id, flow_command_key).

        Read-only (dispatch and dry-run safe). Two facts core cannot
        compute synchronously: the per-guild grant
        (``invoke_guild_granted``) and the owner-as-invoker gate
        (``invoke_owner_gate`` — the manual command's kumiho gate via
        the principal-facts entry point, evaluated for the RULE OWNER
        with plain facts, never a synthesized ctx). Any failure —
        missing accessor, DB error, owner not a member — leaves the
        fact False/absent so core fails closed.
        """
        wanted = set()
        for rule in rules or ():
            for action in rule.get("actions") or ():
                if (action or {}).get("kind") == "invoke_command":
                    wanted.add((str(rule.get("id")), action.get("flow_command_key")))
        if not wanted:
            return {}
        from core.checks import evaluate_kumiho_permissions_for_principal

        out = {}
        for rule in rules or ():
            for action in rule.get("actions") or ():
                if (action or {}).get("kind") != "invoke_command":
                    continue
                key = action.get("flow_command_key")
                entry = flow_core.invoke_registry_entry(key)
                extra = {"invoke_guild_granted": False, "invoke_owner_gate": False}
                if entry is not None and db is not None:
                    grantor = getattr(db, "flow_command_granted", None)
                    if grantor is not None:
                        try:
                            extra["invoke_guild_granted"] = bool(
                                await grantor(str(guild.id), str(key)))
                        except Exception:
                            extra["invoke_guild_granted"] = False
                    owner = None
                    owner_id = rule.get("created_by")
                    if owner_id and str(owner_id).isdigit():
                        try:
                            owner = guild.get_member(int(owner_id))
                        except Exception:
                            owner = None
                    if owner is not None:
                        try:
                            await evaluate_kumiho_permissions_for_principal(
                                db,
                                user_id=owner.id,
                                guild_id=guild.id,
                                guild_owner_id=getattr(guild, "owner_id", None),
                                is_administrator=bool(
                                    getattr(getattr(owner, "guild_permissions", None),
                                            "administrator", False)),
                                user_role_ids=[
                                    str(getattr(r, "id", "")) for r in
                                    (getattr(owner, "roles", ()) or ())],
                                cmd_name=entry["permission_key"],
                                default_access=entry["default_access"],
                            )
                            extra["invoke_owner_gate"] = True
                        except Exception:
                            extra["invoke_owner_gate"] = False
                out[(str(rule.get("id")), key)] = extra
        return out

    # -- burst velocity (FLOW6-BURST) -----------------------------------------

    def _apply_burst_counts(self, event, guild, member, rules, *, dry_run=False):
        """Feed message-velocity counts onto a message_created event.

        Live events: record this message in the tracker (timestamps
        and ids only, never text) and attach prev/current counts for
        every window a loaded burst rule needs. Dry-runs record
        nothing and synthesize a crossing, mirroring the content
        synthetic view. Bot/flow-origin and hop events never record.
        """
        if not isinstance(event, dict) or event.get("type") != "message_created":
            return
        windows = []
        synthesized = {}
        for rule in rules or ():
            for condition in rule.get("conditions") or ():
                # Leaf-aware (FLOW6 bool groups may nest burst leaves).
                for leaf in flow_core._condition_leaves(condition):
                    if leaf.get("kind") not in flow_core.BURST_CONDITION_KINDS:
                        continue
                    params = flow_core._burst_params(leaf)
                    if params is None:
                        continue
                    threshold, window = params
                    if window not in windows:
                        windows.append(window)
                    synthesized[window] = (threshold - 1, threshold)
        if dry_run:
            event["_burst_prev_counts"] = {w: p for w, (p, _c) in synthesized.items()}
            event["_burst_counts"] = {w: c for w, (_p, c) in synthesized.items()}
            return
        if not flow_core.burst_conditions_enabled():
            return
        if event.get("actor_is_bot") or event.get("origin") in ("bot", "flow"):
            return
        if event.get("internal_hop"):
            return
        guild_id = event.get("guild_id") or (str(guild.id) if guild is not None else None)
        actor_id = event.get("actor_id") or (str(member.id) if member is not None else None)
        if not guild_id or not actor_id:
            return
        tracker = getattr(self, "burst_tracker", None)
        if tracker is None:
            tracker = self.burst_tracker = MessageBurstTracker()
        previous, current = tracker.record(guild_id, actor_id, windows)
        event["_burst_prev_counts"] = previous
        event["_burst_counts"] = current

    # -- dispatch + audit -------------------------------------------------------

    async def handle_event(self, event, guild, member, channel=None, *, dry_run=False, rules=None, message=None):
        """Evaluate rules for one event, execute allowed actions, audit all.

        Returns the decision list (dry-run previews included). Never
        raises into the host listener. Events for the same guild are
        serialized (FLOW-NIGHT-6 item 3): dispatch reads the daily
        counter and stamps the limiter, execution follows — holding
        one lock across both means a concurrent event can neither
        race a stale daily count nor double-fire past the caps.
        Different guilds never block each other. Flow-caused nested
        emissions (same task, while an event is in flight) never
        re-enter recursively: with chaining disabled they are
        dropped/counted as before; with it enabled they are
        captured for the worklist (FLOW-P3 §5.4), which runs inside
        the already-held guild lock after the producing action
        succeeds. External events never carry ``internal_hop`` —
        the flag is stripped here so only cog-generated hops (built
        by the worklist after this entry point) can chain.
        """
        if guild is None:
            return []
        if _FLOW_IN_FLIGHT.get():
            pending = _FLOW_PENDING_HOPS.get()
            if pending is not None and flow_core.chaining_enabled():
                # Declared or not is decided by the worklist after
                # the producing action succeeds; capture verbatim.
                pending.append(
                    (dict(event or {}), guild, member, channel, message))
                return []
            # M-11: an in-flight drop used to vanish silently. Count
            # it and leave a sampled audit row so nested-emission
            # loops are diagnosable; suppression itself is unchanged.
            await self._record_suppressed(guild, event, member,
                                          "flow_in_flight", sampled_audit=True)
            return []
        if isinstance(event, dict) and event.get("internal_hop"):
            event = dict(event)
            event.pop("internal_hop", None)
        # FLOW6 v1: open/close voice/stream segments and enrich the
        # event ctx with cumulative minutes before dispatch (never
        # for internal hops — those are cog-built after this point).
        # FLOW22: fill any missing snapshot fields from the live
        # objects (synthetic dry-run values already present win).
        _enrich_corekind_context(event, guild, member, message)
        self._track_voice_time(event, guild, member, dry_run=dry_run)
        # Voice persistence (default OFF): a live voice_leave closed
        # the pair's voice+stream segments above (a channel switch's
        # synthetic leave closes the stream segment the same way);
        # flush their pending seconds before dispatch so the DB-sum
        # read in _handle_event_inner counts them exactly once.
        # OFF (or dry-run) is a strict no-op — no DB reads/writes.
        if not dry_run and _voice_persistence_on() \
                and isinstance(event, dict) \
                and event.get("type") == "voice_leave":
            try:
                _actor_id = (event.get("actor_id")
                             if isinstance(event, dict) else None) \
                    or getattr(member, "id", None)
                if _actor_id:
                    await self._flush_voice_persistence(guild.id, _actor_id)
            except Exception as exc:
                log.warning(
                    "flows: voice-time persistence flush failed (%s); "
                    "event continues with in-memory totals", exc)
        token = _FLOW_IN_FLIGHT.set(True)
        try:
            async with self._guild_lock(guild.id):
                return await self._handle_event_inner(
                    event, guild, member, channel,
                    dry_run=dry_run, rules=rules, message=message)
        finally:
            _FLOW_IN_FLIGHT.reset(token)
            # §4.4: the ephemeral match view dies with this call stack —
            # never retained on the caller's event dict, never audited.
            if isinstance(event, dict):
                event.pop("_content_match_view", None)
                event.pop("_burst_counts", None)
                event.pop("_burst_prev_counts", None)

    async def _handle_event_inner(self, event, guild, member, channel=None, *, dry_run=False, rules=None, message=None):
        db = getattr(self.bot, "db", None)
        if db is None or guild is None:
            return []
        if rules is None:
            getter = getattr(db, "get_flow_rules", None)
            if getter is None:
                return []
            states = flow_core.DRY_RUN_STATES if dry_run else (flow_core.LIVE_STATE,)
            try:
                rules = await getter(str(guild.id), states=states)
            except Exception:
                log.exception("flows: rule load failed; event dropped")
                return []
        # FLOW6-BURST: record/feed velocity counts before the no-rules
        # return so history accumulates even with no burst rule loaded
        # yet; a later rule's crossing is computed from stored stamps.
        self._apply_burst_counts(event, guild, member, rules, dry_run=dry_run)
        if not rules:
            # M-11: bot-origin events dropped here (no loaded rules)
            # still count, without an audit row per drop.
            if event and (event.get("actor_is_bot")
                          or event.get("origin") in ("bot", "flow")):
                await self._record_suppressed(guild, event, member,
                                              "bot_origin", sampled_audit=False)
            return []

        panic_locked = await self._panic_locked(guild)
        daily_count = 0
        counter = getattr(db, "count_flow_executions_today", None)
        if counter is not None and not dry_run:
            try:
                daily_count = await counter(str(guild.id))
            except Exception:
                daily_count = flow_core.DAILY_GUILD_CAP  # fail closed

        if not dry_run:
            await self._seed_guard_state(guild, event, rules)
            # M-9: rules under an unpersisted suspension stay out of
            # dispatch (with a persist retry) until the write lands.
            rules = await self._apply_memory_suspensions(guild, rules)
            if not rules:
                return []

        # Phase 2 reward caps are decided in core.flows from ledger
        # totals; prefetch them here (the dispatcher context builder
        # is synchronous). A missing/unreadable total stays absent so
        # the core layer fails closed (reward_cap_unknown).
        reward_ctx = await self._reward_context(db, guild, rules, event, member)
        # FLOW-P3 3C: invoke gate facts (guild grant + owner-as-invoker)
        # are async DB reads; prefetch read-only like reward totals.
        invoke_ctx = await self._invoke_context(db, guild, rules, event, member, channel)
        # Voice persistence read (default OFF; one PK-prefix SUM only
        # when a loaded rule carries a voice-time condition): rewrites
        # the ctx totals _track_voice_time set from memory to
        # DB day-sum + unflushed remainder + live segment. Failure
        # keeps the in-memory totals (see the helper).
        await self._enrich_voice_time_persistence(
            event, guild, member, rules, dry_run=dry_run)

        # FLOW-P3 §5.4 worklist dispatch (no recursion: the guild
        # lock is not reentrant). The origin event is dispatched and
        # executed; every successful action with a declared edge
        # enqueues its internal hop (depth+1, same trace) onto the
        # worklist, drained here under the same lock. Visited set,
        # per-trace fired count and the daily counter thread across
        # hops, so MAX_RULES_PER_EVENT and DAILY_GUILD_CAP bind the
        # whole trace, not each hop. With chaining off, hops are
        # never enqueued and the loop runs exactly the origin event.
        rule_cache = {(str(guild.id), str(r.get("id"))): r
                      for r in rules if r.get("id") is not None}
        pending_hops = []
        pending_token = _FLOW_PENDING_HOPS.set(pending_hops)
        worklist = collections.deque([(event, member, channel, message)])
        visited = set()
        trace_fired = 0
        all_decisions = []
        breaker_dirty = set()
        try:
            while worklist:
                hop_event, hop_member, hop_channel, hop_message = \
                    worklist.popleft()
                ctx_cache = {}

                def ctx_for(rule, action, ev, _member=hop_member,
                            _channel=hop_channel, _message=hop_message,
                            _cache=ctx_cache):
                    # Key must include the concrete target: two grant_role
                    # actions on different roles need different contexts.
                    _raw_fargs = action.get("flow_args")
                    _fargs = _raw_fargs if isinstance(_raw_fargs, dict) else {}
                    key = (str(rule.get("id")), action.get("kind"),
                           str(action.get("role_id") or ""), str(action.get("channel_id") or ""),
                           str(action.get("amount") or ""), str(action.get("emoji") or ""),
                           str(action.get("flow_command_key") or ""),
                           str(_fargs.get("target_member_ref") or ""),
                           str(_fargs.get("target_channel_ref") or ""))
                    if key not in _cache:
                        if action.get("kind") == "invoke_command":
                            ctx = self._build_invoke_ctx(
                                guild, rule, action, _member, _channel,
                                extra=invoke_ctx.get(
                                    (str(rule.get("id")), action.get("flow_command_key"))))
                            ctx["panic_locked"] = panic_locked
                        elif action.get("kind") in ("send_message", "send_embed", "add_reaction"):
                            ctx, _ch = self._send_ctx(guild, rule, action, _channel)
                            ctx["panic_locked"] = panic_locked
                        else:
                            ctx = self._ceiling_ctx(guild, rule, action, _member)
                            ctx["panic_locked"] = panic_locked
                        if action.get("kind") == "add_reaction" and _message is not None:
                            ctx["message_present"] = True
                        extra = reward_ctx.get((str(rule.get("id")), action.get("kind")))
                        if extra:
                            ctx.update(extra)
                        _cache[key] = ctx
                    return _cache[key]

                decisions, visited = flow_core.dispatch_decisions(
                    hop_event, rules, ctx_for=ctx_for, limiter=self.limiter,
                    dry_run=dry_run,
                    global_off=flow_core.global_kill_switch_active(),
                    content_feature_off=not flow_core.content_triggers_enabled(),
                    burst_feature_off=not flow_core.burst_conditions_enabled(),
                    voice_time_feature_off=not flow_core.voice_time_conditions_enabled(),
                    guild_suspended=_guild_suspended(guild.id),
                    panic_locked=panic_locked,
                    daily_count=daily_count,
                    visited=visited,
                    fired_so_far=trace_fired,
                    invoke_feature_off=flow_core.invoke_kill_switch_active(),
                )
                trace_fired += len({
                    str(d.get("rule_id")) for d in decisions
                    if d.get("rule_id")
                    and d.get("outcome") in ("executed", "dry_run")})
                if not dry_run:
                    # The limiter spent budget synchronously during dispatch;
                    # persist those stamps now (before execution) so a crash
                    # mid-action cannot refund a cooldown (item 4).
                    await self._persist_fired_stamps(guild, hop_event, decisions)
                    daily_count += sum(
                        1 for d in decisions if d.get("outcome") == "executed")
                # M-2/RT3 §19: each queued decision is bound against a
                # rule copy re-read from the DB immediately before it
                # runs (per action — ``_bind_executed_rule`` never
                # trusts ``fresh_cache`` as a hit), so a mid-fire
                # disable/edit refuses the remaining actions.
                fresh_cache = {}
                for decision in decisions:
                    capture_before = len(pending_hops)
                    result = await self._apply_decision(
                        decision, guild, hop_member, hop_channel, hop_event,
                        message=hop_message,
                        _rule_cache=rule_cache,
                        _breaker_dirty=breaker_dirty,
                        _fresh_cache=fresh_cache)
                    final_outcome, _final_reason = result or (
                        decision.get("outcome"), decision.get("reason"))
                    captured = pending_hops[capture_before:]
                    del pending_hops[capture_before:]
                    hops, consumed = await self._success_hops(
                        guild, decision, final_outcome, hop_event,
                        hop_member, hop_channel, captured, dry_run,
                        rule_cache=rule_cache, all_decisions=all_decisions)
                    # Captures no declared edge consumed are gateway
                    # re-entry (§5.1): dropped/counted as before.
                    for _cap_event, _cap_guild, _cap_member, _cap_ch, _cap_msg \
                            in captured[consumed:]:
                        await self._record_suppressed(
                            _cap_guild, _cap_event, _cap_member,
                            "flow_in_flight", sampled_audit=True)
                    worklist.extend(hops)
                    all_decisions.append(decision)
        finally:
            _FLOW_PENDING_HOPS.reset(pending_token)
        # FLOW-LOAD: breaker snapshots flush once per dirtied rule at
        # trace end, still under the guild lock. A crash mid-trace
        # loses at most this trace's breaker stamps — the same window
        # in which its audit rows are not yet written; suspensions
        # persist immediately via update_flow_rule and never depend
        # on this flush.
        for dirty_guild, dirty_rule in breaker_dirty:
            await self._flush_breaker_persist(dirty_guild, dirty_rule)
        return all_decisions

    async def _success_hops(self, guild, decision, final_outcome, event,
                            member, channel, captured, dry_run, *,
                            rule_cache=None, all_decisions=None):
        """Enqueue-able hops for one applied decision (FLOW-P3 §5.4).

        Returns ``(hops, consumed)``: worklist tuples
        ``(hop_event, member, channel, message)`` and how many of
        ``captured`` nested emissions a declared edge consumed. A
        hop is produced only after the action *succeeded* (live
        ``executed``, or ``dry_run`` in a preview), only when
        chaining is enabled at this hop, and only for edges declared
        in ``ACTION_EMITTED_EVENTS``. Beyond ``DEPTH_CAP`` the
        would-be hop is audited ``denied_depth`` instead of enqueued.
        """
        action = decision.get("action") or {}
        emitted = flow_core.ACTION_EMITTED_EVENTS.get(action.get("kind") or "", ())
        if not emitted:
            return [], 0
        succeeded = final_outcome == "executed" or (
            dry_run and decision.get("outcome") == "dry_run")
        if not succeeded or not flow_core.chaining_enabled():
            return [], 0
        hops = []
        consumed = 0
        for emitted_type in emitted:
            candidates = []
            if emitted_type == "level_up" and action.get("kind") == "grant_xp":
                if dry_run:
                    # No leveling emission happens in a preview; show
                    # the hop the live crossing would produce from
                    # this event's own level pair.
                    candidates.append((
                        flow_core.build_hop_event(
                            event, "level_up",
                            level=event.get("level"),
                            old_level=event.get("old_level")),
                        member, channel, None))
                else:
                    # The crossing is leveling's to decide: only a
                    # level_up emission captured during add_xp (with
                    # its real level/old_level pair) becomes a hop.
                    for cap_event, _cap_guild, cap_member, cap_channel, \
                            cap_message in captured:
                        if cap_event.get("type") == "level_up":
                            # The captured emission carries leveling's
                            # own fresh trace/depth; the hop belongs to
                            # the producing trace at producing depth+1.
                            candidates.append((
                                flow_core.build_hop_event(
                                    cap_event, "level_up",
                                    trace_id=event.get("trace_id"),
                                    depth=flow_core._coerce_int(
                                        event.get("depth"), 0) + 1),
                                cap_member, cap_channel, cap_message))
                            consumed += 1
            elif emitted_type == "message_created" and action.get("kind") in ("send_message", "send_embed"):
                # Ids only (§5.2/§5.5): the sent channel's id rides
                # the hop; no message ref and no content view.
                target_channel = channel
                if action.get("channel_id"):
                    try:
                        target_channel = guild.get_channel(
                            int(action["channel_id"])) or channel
                    except Exception:
                        target_channel = channel
                candidates.append((
                    flow_core.build_hop_event(
                        event, "message_created",
                        channel_id=(str(target_channel.id)
                                    if target_channel is not None else None),
                        drop_message_ref=True),
                    member, target_channel, None))
            for hop in candidates:
                hop_event = hop[0]
                if hop_event.get("depth", 0) > flow_core.DEPTH_CAP:
                    rule = (rule_cache or {}).get(
                        (str(guild.id), str(decision.get("rule_id"))))
                    denial = {
                        "rule_id": decision.get("rule_id"),
                        "action": action,
                        "outcome": "denied_depth",
                        "reason": "depth_exceeded",
                        "dry_run": bool(dry_run),
                        "rendered": None,
                        "suspend_rule": False,
                    }
                    await self._audit(guild, rule, action, "denied_depth",
                                      "depth_exceeded", denial, hop_event,
                                      hop[1])
                    if all_decisions is not None:
                        all_decisions.append(denial)
                else:
                    hops.append(hop)
        return hops, consumed

    async def _reward_context(self, db, guild, rules, event, member):
        """Prefetch reward-cap facts keyed by (rule_id, kind).

        Read-only: safe for dry-runs (a preview shows the same cap
        decision a live fire would hit). Any failure leaves the key
        absent, which core.flows treats as reward_cap_unknown.
        """
        wanted = set()
        for rule in rules or ():
            for action in rule.get("actions") or ():
                if action.get("kind") in ("grant_xp", "grant_coins"):
                    wanted.add((str(rule.get("id")), action.get("kind")))
        if not wanted:
            return {}
        target_id = str(member.id) if member is not None else None
        trace_id = event.get("trace_id") if event else None
        out = {}
        summer = getattr(db, "sum_flow_rewards", None)
        exists = getattr(db, "flow_reward_exists", None)
        if summer is None or not target_id:
            return out
        for rule_id, kind in wanted:
            try:
                entry = {
                    "reward_daily_total": await summer(str(guild.id), kind, target_id, 1),
                    "reward_weekly_total": await summer(str(guild.id), kind, target_id, 7),
                }
                if kind == "grant_coins":
                    entry["reward_guild_daily_total"] = await summer(
                        str(guild.id), kind, None, 1)
                if exists is not None and trace_id:
                    entry["reward_already_paid"] = bool(await exists(
                        str(guild.id), rule_id, str(trace_id), kind, target_id))
                out[(rule_id, kind)] = entry
            except Exception:
                log.exception("flows: reward totals load failed; caps fail closed")
        return out

    async def _record_suppressed(self, guild, event, member, reason,
                                 *, sampled_audit=False):
        """Count one suppressed bot-origin event (M-11).

        Always increments the per-guild counter; writes an audit row
        only on the sample (first hit, then every
        ``_SUPPRESSED_AUDIT_SAMPLE``-th) when ``sampled_audit`` is set.
        Dispatch-path suppressions pass ``sampled_audit=False``
        because their decision already produces exactly one audit
        row via ``_apply_decision`` — this counter is the
        lightweight always-on signal, the row stays sampled.
        """
        try:
            counts = getattr(self, "suppressed_bot_origin_counts", None)
            if counts is None:
                counts = self.suppressed_bot_origin_counts = {}
            last = getattr(self, "suppressed_bot_origin_last", None)
            if last is None:
                last = self.suppressed_bot_origin_last = {}
            key = str(guild.id) if guild is not None else ""
            counts[key] = counts.get(key, 0) + 1
            last[key] = reason
            if sampled_audit:
                sampled = getattr(self, "_suppressed_sampled_counts", None)
                if sampled is None:
                    sampled = self._suppressed_sampled_counts = {}
                sampled[key] = sampled.get(key, 0) + 1
                if sampled[key] == 1 or sampled[key] % _SUPPRESSED_AUDIT_SAMPLE == 0:
                    await self._audit(
                        guild, None, {}, "suppressed_bot_origin", reason,
                        {"rule_id": None, "rendered": None}, event or {}, member)
        except Exception:
            log.exception("flows: suppressed-origin record failed")

    async def _panic_locked(self, guild) -> bool:
        try:
            from core.anti_nuke import is_guild_locked

            return bool(await is_guild_locked(self.bot.db, str(guild.id)))
        except Exception:
            # Fail closed for punitive actions: unknown lock = locked.
            return True

    async def _bind_executed_rule(self, guild, dispatch_rule, action, rule_id, fresh_cache):
        """Bind one queued decision to the rule's current state (M-2).

        Returns ``(fresh_rule, None)`` when execution may proceed, or
        ``(None, (outcome, reason, suspend_rule))`` when the queued
        decision must not apply. The fresh copy is re-read from the
        DB on EVERY call (per action, RT3 §19): a cross-process
        (web) disable/edit landing between action 1 and action 2 of
        the same fire must refuse action 2, so no per-event cache may
        serve a stale copy here. ``fresh_cache`` is accepted for
        signature compatibility with existing callers and updated with
        the latest read, but is never trusted as a hit. The fresh copy
        must still be ``enabled``, still hash to the dispatched
        ``rule_version``, and still contain the dispatched action; any
        drift refuses the stale decision (audited by the caller)
        instead of executing it. Backends without a ``get_flow_rule``
        getter cannot supply a fresher copy and keep the dispatch
        copy (legacy fakes only).
        """
        if not rule_id or dispatch_rule is None:
            return None, ("denied_ceiling", "rule_unavailable", False)
        db = getattr(self.bot, "db", None) if self.bot is not None else None
        getter = getattr(db, "get_flow_rule", None) if db is not None else None
        key = (str(guild.id), str(rule_id))
        if getter is None:
            fresh = dispatch_rule
        else:
            fresh = await self._load_rule(guild.id, rule_id)
            if fresh_cache is not None:
                fresh_cache[key] = fresh
        if fresh is None:
            return None, ("denied_ceiling", "rule_unavailable", False)
        if fresh.get("state") != flow_core.LIVE_STATE:
            return None, ("denied_ceiling", "rule_not_enabled", False)
        if flow_core.rule_version(fresh) != flow_core.rule_version(dispatch_rule):
            return None, ("denied_ceiling", "stale_decision", False)
        if action not in (fresh.get("actions") or ()):
            return None, ("denied_ceiling", "stale_decision", False)
        return fresh, None

    async def _apply_decision(self, decision, guild, member, channel, event, message=None, *, _rule_cache=None, _breaker_dirty=None, _fresh_cache=None):
        rule_id = decision.get("rule_id")
        rule = None
        action = decision.get("action") or {}
        outcome = decision.get("outcome")
        reason = decision.get("reason") or ""
        if rule_id:
            # FLOW-LOAD: reuse this event's loaded rules when the caller
            # supplied a cache (the execution recheck re-validates
            # against fresh Discord objects, never rule state, so a
            # per-event copy cannot stale-date a safety verdict).
            if _rule_cache is not None:
                rule = _rule_cache.get((str(guild.id), str(rule_id)))
            if rule is None:
                rule = await self._load_rule(guild.id, rule_id)
                if rule is not None and _rule_cache is not None:
                    _rule_cache[(str(guild.id), str(rule_id))] = rule
        # FLOW-LOAD: breaker state is keyed (guild, rule), never rule
        # alone — a duplicated rule id in another guild must not share
        # denial/error/target streaks across the guild boundary.
        breaker_key = _breaker_key(guild.id, rule_id) if rule_id else None
        suspend_after = False
        if outcome == "suppressed_bot_origin" and not decision.get("dry_run"):
            # M-11: dispatcher-layer suppression — count it here (the
            # audit row below already records this decision once).
            await self._record_suppressed(guild, event, member, reason or "bot_origin")
        if outcome == "executed" and not decision.get("dry_run"):
            # M-2: bind execution to the CURRENT rule, not the queued
            # dispatch copy. A rule disabled/edited between dispatch
            # and execution (web panel, another admin, a breaker
            # suspend) must not let the stale decision apply: the
            # fresh copy is loaded under the guild lock and execution
            # proceeds only when state, computed version and the
            # action itself all still match what was dispatched.
            bound_rule, binding_denial = await self._bind_executed_rule(
                guild, rule, action, rule_id, _fresh_cache)
            if binding_denial is not None:
                outcome, reason, suspend_after = binding_denial
            elif self._rate_limit_backoff_remaining(guild.id, rule_id) > 0:
                # M-10: this rule recently hit Discord 429. Do not
                # retry its next action in a tight loop — audited as
                # a backoff hold (not a breaker denial/error, so the
                # storm itself does not double-count), execution
                # resumes when the backoff window passes.
                outcome, reason = "discord_error", "discord_429_backoff"
            else:
                if bound_rule is not None:
                    rule = bound_rule
                # Execution-time re-check (FLOW-NIGHT-6 item 2): the
                # dispatch-time ceiling/kill-switch/target verdicts are
                # minutes stale by the time a queued action runs, so every
                # action path — timeout included — re-validates against
                # fresh Discord objects right before executing.
                recheck = await self._execution_recheck(
                    guild, rule, action, member, channel, rule_id)
                if recheck is not None:
                    outcome, reason, suspend_after = recheck
                else:
                    ok = await self._execute(action, guild, member, channel, decision, rule_id,
                                         event=event, message=message)
                    if not ok:
                        outcome = "discord_error"
                        reason = "discord_error"
                        if rule_id and self.breakers.record_error(breaker_key):
                            await self._suspend_rule(guild, rule, "breaker_discord_errors")
                        if rule_id:
                            await self._persist_breaker(guild.id, rule_id, dirty=_breaker_dirty)
                    elif rule_id:
                        self.breakers.record_error(breaker_key, success=True)
                        self.breakers.record_target_ok(breaker_key)
                        self._clear_rate_limit_backoff(guild.id, rule_id)
                        await self._persist_breaker(guild.id, rule_id, dirty=_breaker_dirty)
        if outcome in ("denied_rate", "denied_ceiling", "denied_depth", "denied_loop",
                       "denied_target") \
                and not decision.get("dry_run"):
            if rule_id:
                denial_tripped = self.breakers.record_denial(breaker_key)
                # Dangling targets are owner-visible audit denials and
                # auto-flag the rule after consecutive repeats (item 1).
                target_tripped = outcome == "denied_target" \
                    and self.breakers.record_target_missing(breaker_key)
                await self._persist_breaker(guild.id, rule_id, dirty=_breaker_dirty)
                if target_tripped:
                    await self._suspend_rule(guild, rule, "target_missing")
                    outcome = "breaker_trip"
                    reason = "target_missing"
                elif denial_tripped:
                    await self._suspend_rule(guild, rule, "breaker_denials")
                    outcome = "breaker_trip"
        if suspend_after and rule_id and outcome != "breaker_trip":
            await self._suspend_rule(guild, rule, "ceiling")
        # Red-team F5: a dry-run must never mutate rule state. The
        # suspend signal only takes effect on live fires; dry-run
        # previews are written to audit with their outcome/reason.
        if decision.get("suspend_rule") and rule_id and not decision.get("dry_run") \
                and outcome != "breaker_trip":
            await self._suspend_rule(guild, rule, "ceiling")
        # Kill-switch denials (§4.8 layers 1-2) are notice-worthy, but a
        # global kill switch denies EVERY fire in EVERY guild: the
        # notice limiter coalesces repeats per guild/reason so a flood
        # yields one notice per window, never a storm. Dry-runs never
        # notify. Denials stay silent to members (§4.3) — this notice
        # goes to the mod-log / rule owner only, never to chat.
        if (not decision.get("dry_run") and rule_id
                and reason in flow_core.KILL_SWITCH_REASONS):
            await self._notify_safeguard(
                guild, rule, "kill_switch", f"kill_switch:{reason}")
        await self._audit(guild, rule, action, outcome, reason, decision, event, member)
        # FLOW-P3 §5.4: the worklist enqueues a hop only after the
        # action actually succeeded — report the final outcome
        # (binding/recheck/execution may have rewritten it).
        return outcome, reason

    async def _load_rule(self, guild_id, rule_id):
        getter = getattr(self.bot.db, "get_flow_rule", None)
        if getter is None:
            return None
        try:
            return await getter(str(guild_id), str(rule_id))
        except Exception:
            return None

    def _memory_suspended_set(self):
        """The unpersisted-suspension set, created lazily (M-9)."""
        mem = getattr(self, "_memory_suspended", None)
        if mem is None:
            mem = self._memory_suspended = set()
        return mem

    async def _write_suspended(self, guild, rule) -> bool:
        """Persist ``state=suspended`` onto the freshest rule copy.

        Reloads the rule first and merges only the state change, so
        a concurrent admin disable/edit is never overwritten by a
        stale whole-record write (M-2 companion lost-update). When a
        ``get_flow_rule`` getter exists but the row is gone or
        unreadable, returns False instead of resurrecting the stale
        copy. Getter-less backends fall back to the supplied record.
        """
        db = getattr(self.bot, "db", None) if self.bot is not None else None
        updater = getattr(db, "update_flow_rule", None) if db is not None else None
        if updater is None or not rule or not rule.get("id"):
            return False
        getter = getattr(db, "get_flow_rule", None)
        if getter is not None:
            fresh = await self._load_rule(guild.id, rule["id"])
            if fresh is None:
                return False
            record = dict(fresh)
        else:
            record = dict(rule)
        record["state"] = "suspended"
        try:
            await updater(str(guild.id), str(record["id"]), record)
        except Exception:
            log.exception("flows: suspend persist failed for rule %s",
                          record.get("id"))
            return False
        return True

    async def _apply_memory_suspensions(self, guild, rules):
        """Exclude unpersisted-suspended rules from dispatch (M-9).

        Retries the suspend write against each freshly loaded copy;
        the rule is held out of this event either way, and drops out
        of the in-memory set once the write lands.
        """
        mem = self._memory_suspended_set()
        if not mem:
            return rules
        kept = []
        for rule in rules or ():
            key = (str(guild.id), str(rule.get("id")))
            if key not in mem:
                kept.append(rule)
                continue
            if await self._write_suspended(guild, rule):
                mem.discard(key)
            else:
                log.warning(
                    "flows: rule %s still held by unpersisted suspension "
                    "in guild %s", rule.get("id"), guild.id)
        return kept

    async def _suspend_rule(self, guild, rule, why):
        if not rule:
            return False
        log.warning("flows: rule %s suspended (%s) in guild %s", rule.get("id"), why, guild.id)
        # M-9: hold the suspension in memory first; it is released
        # only when the DB write succeeds. A persist failure is
        # surfaced (error log + rate-limited mod-log notice), never
        # silent, and the dispatcher keeps withholding the rule.
        key = (str(guild.id), str(rule.get("id")))
        self._memory_suspended_set().add(key)
        persisted = await self._write_suspended(guild, rule)
        if persisted:
            self._memory_suspended_set().discard(key)
        else:
            log.error(
                "flows: SUSPEND PERSIST FAILED for rule %s in guild %s "
                "(why=%s); rule held by in-memory suspension until a "
                "retry succeeds", rule.get("id"), guild.id, why)
        # Breaker trips must never suspend silently (§4.3): post the
        # rate-limited notice. Ceiling-loss suspensions post the
        # §4.1.2 log+owner notice too (M-9) — they stop a rule whose
        # owner lost authority, which must be visible.
        if why in flow_core.BREAKER_SUSPEND_REASONS or why == "ceiling":
            await self._notify_safeguard(guild, rule, "breaker", why)
        if not persisted:
            await self._notify_safeguard(
                guild, rule, "breaker", f"suspend_persist_failed:{why}")
        return persisted

    async def _audit(self, guild, rule, action, outcome, reason, decision, event, member):
        recorder = getattr(self.bot.db, "record_flow_execution", None)
        if recorder is None:
            return
        rendered = decision.get("rendered")
        target_name = None
        if member is not None:
            target_name = str(getattr(member, "display_name", "") or "")
        # FLOW-P3 3C: audit carries the registry key (NULL-equivalent
        # None for non-invoke rows) and the resolved invoke target id
        # (configured snowflake ref, else the event actor).
        invoke_key = None
        invoke_target_id = str(member.id) if member is not None else None
        if (action or {}).get("kind") == "invoke_command":
            invoke_key = action.get("flow_command_key")
            _raw = action.get("flow_args")
            _ref = (_raw or {}).get("target_member_ref") if isinstance(_raw, dict) else None
            if isinstance(_ref, str) and _ref.isdigit():
                invoke_target_id = _ref
            elif "target_member_ref" not in (
                    (flow_core.invoke_registry_entry(invoke_key) or {}).get(
                        "arg_schema") or {}):
                # FLOW11 slowmode: no member target exists; the
                # channel is the audit target, not the event actor.
                invoke_target_id = None
        try:
            await recorder(str(guild.id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": rule.get("id") if rule else decision.get("rule_id"),
                "rule_version": rule.get("version") if rule else None,
                "trace_id": event.get("trace_id"),
                "depth": event.get("depth", 0),
                "trigger_type": event.get("type"),
                "trigger_actor_id": str(event["actor_id"]) if event.get("actor_id") else None,
                "rule_owner_id": rule.get("created_by") if rule else None,
                "action_kind": action.get("kind"),
                "action_tier": flow_core.action_tier(action),
                "flow_command_key": invoke_key,
                "target_member_id": invoke_target_id,
                "target_channel_id": _target_channel_id(action, event),
                "target_role_id": action.get("role_id"),
                "outcome": outcome,
                "reason_code": reason,
                "rendered_preview_hash": flow_core.preview_hash(rendered) if rendered else None,
                "rendered_preview_len": len(rendered) if rendered else None,
                "target_name": target_name,
            })
        except Exception:
            log.exception("flows: audit write failed (rule=%s)", decision.get("rule_id"))

    def _rate_limit_key(self, guild_id, rule_id):
        return (str(guild_id), str(rule_id))

    def _note_rate_limited(self, guild_id, rule_id, retry_after=None) -> float:
        """Start/extend one rule's 429 backoff; returns the delay (M-10).

        Honors Discord's Retry-After (bounded by the cap); without
        one, consecutive 429s grow exponentially from the base.
        """
        key = self._rate_limit_key(guild_id, rule_id)
        streak = getattr(self, "_rate_limit_streak", None)
        if streak is None:
            streak = self._rate_limit_streak = {}
        until = getattr(self, "_rate_limit_backoff_until", None)
        if until is None:
            until = self._rate_limit_backoff_until = {}
        delays = getattr(self, "_rate_limit_backoff_delay", None)
        if delays is None:
            delays = self._rate_limit_backoff_delay = {}
        streak[key] = streak.get(key, 0) + 1
        try:
            retry_value = float(retry_after) if retry_after is not None else None
        except (TypeError, ValueError):
            retry_value = None
        if retry_value is not None and retry_value >= 0:
            delay = min(retry_value, _RATE_LIMIT_BACKOFF_CAP)
        else:
            exponent = min(streak[key] - 1, 16)
            delay = min(_RATE_LIMIT_BACKOFF_CAP,
                        _RATE_LIMIT_BACKOFF_BASE * (2 ** exponent))
        until[key] = time.monotonic() + delay
        delays[key] = delay
        return delay

    def _rate_limit_backoff_remaining(self, guild_id, rule_id) -> float:
        """Seconds of 429 backoff left for a rule (0 when clear, M-10)."""
        if not rule_id:
            return 0.0
        until = getattr(self, "_rate_limit_backoff_until", None)
        if not until:
            return 0.0
        key = self._rate_limit_key(guild_id, rule_id)
        deadline = until.get(key)
        if deadline is None:
            return 0.0
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            self._clear_rate_limit_backoff(guild_id, rule_id)
            return 0.0
        return remaining

    def _clear_rate_limit_backoff(self, guild_id, rule_id):
        """Reset a rule's 429 streak/deadline after a success (M-10)."""
        key = self._rate_limit_key(guild_id, rule_id)
        for attr in ("_rate_limit_backoff_until", "_rate_limit_streak",
                     "_rate_limit_backoff_delay"):
            store = getattr(self, attr, None)
            if isinstance(store, dict):
                store.pop(key, None)

    async def _execute(self, action, guild, member, channel, decision, rule_id, event=None, message=None) -> bool:
        """Execute one allowed action; False on any Discord failure."""
        kind = action.get("kind")
        reason = f"flow:{rule_id}"[:512]
        try:
            if kind == "send_message":
                rendered = decision.get("rendered")
                if rendered is None:
                    return False
                target = None
                if action.get("channel_id"):
                    target = guild.get_channel(int(action["channel_id"]))
                target = target or channel
                if target is None:
                    return False
                await target.send(
                    content=rendered,
                    allowed_mentions=discord.AllowedMentions(
                        everyone=False, users=False, roles=False
                    ),
                )
                return True
            if kind == "send_embed":
                payload = decision.get("embed")
                if not isinstance(payload, dict):
                    return False
                title = payload.get("title")
                description = payload.get("description")
                footer = payload.get("footer")
                if not (title or description or footer):
                    return False
                colour = payload.get("color")
                if colour is not None:
                    colour = flow_core.parse_embed_color(colour)
                    if colour is None:
                        return False
                embed = discord.Embed(
                    title=title, description=description,
                    color=discord.Color(colour) if colour is not None else None,
                )
                if footer:
                    embed.set_footer(text=footer)
                target = None
                if action.get("channel_id"):
                    target = guild.get_channel(int(action["channel_id"]))
                target = target or channel
                if target is None:
                    return False
                # Mentions stay off exactly like send_message: the
                # sanitised {user}/{channel} markup stays inert text.
                await target.send(
                    embed=embed,
                    allowed_mentions=discord.AllowedMentions(
                        everyone=False, users=False, roles=False
                    ),
                )
                return True
            if kind == "add_reaction":
                return await self._execute_reaction(
                    action, guild, channel, event or {}, message)
            if kind == "invoke_command":
                return await self._execute_invoke(
                    action, guild, member, channel, rule_id, event or {})
            # L-2: member-targeting kinds share core's one constant.
            if kind in flow_core.MEMBER_TARGET_ACTIONS and member is None:
                return False
            if kind not in flow_core.MEMBER_TARGET_ACTIONS:
                return False
            if kind in ("grant_role", "revoke_role"):
                role = guild.get_role(int(action["role_id"]))
                if role is None:
                    return False
                # Red-team F6: already-held / not-held role ops are
                # no-ops — skip the Discord call so they cannot burn
                # quota or trip the error breaker pointlessly.
                held = str(role.id) in {
                    str(getattr(r, "id", "")) for r in (getattr(member, "roles", ()) or ())}
                if kind == "grant_role":
                    if held:
                        return True
                    await member.add_roles(role, reason=reason)
                else:
                    if not held:
                        return True
                    await member.remove_roles(role, reason=reason)
                return True
            if kind == "timeout_member":
                minutes = int(action.get("minutes") or 0)
                if minutes < 1 or minutes > flow_core.TIMEOUT_MAX_MINUTES:
                    return False
                await member.timeout(
                    discord.utils.utcnow() + timedelta(minutes=minutes), reason=reason
                )
                return True
            if kind == "untimeout_member":
                # Undo path (mod-panel untimeout parity): same method,
                # same reason prefix so the pair is greppable in logs.
                await member.timeout(None, reason=reason)
                return True
            if kind == "set_nickname":
                rendered = decision.get("rendered")
                if not rendered or len(rendered) > flow_core.NICKNAME_MAX_CHARS:
                    return False
                await member.edit(nick=rendered, reason=reason)
                return True
            if kind in ("grant_xp", "grant_coins"):
                return await self._execute_reward(
                    kind, action, guild, member, event or {}, rule_id)
        except discord.HTTPException as exc:
            # M-10: a 429 starts a bounded per-rule backoff (honoring
            # Retry-After) so the next event does not hammer the same
            # action in a tight loop; other HTTP errors keep the
            # existing count-and-fail behavior.
            if getattr(exc, "status", None) == 429:
                delay = self._note_rate_limited(
                    guild.id, rule_id, getattr(exc, "retry_after", None))
                log.warning(
                    "flows: action %s rate-limited (429) rule=%s; "
                    "backing off %.3fs",
                    kind, rule_id, delay)
            else:
                log.exception("flows: action %s failed (rule=%s)", kind, rule_id)
            return False
        except Exception:
            log.exception("flows: action %s failed (rule=%s)", kind, rule_id)
            return False
        return False

    async def _execute_reaction(self, action, guild, channel, event, message) -> bool:
        """Add the configured emoji to the triggering message.

        The message object wins when the host passed one; otherwise
        the payload reference (channel + message_id) is fetched.
        """
        target_message = message
        if target_message is None:
            message_id = event.get("message_id")
            if not str(message_id or "").isdigit():
                return False
            target_channel = channel
            if action.get("channel_id"):
                target_channel = guild.get_channel(int(action["channel_id"])) or channel
            if target_channel is None:
                return False
            target_message = await target_channel.fetch_message(int(message_id))
        emoji = str(action.get("emoji") or "")
        if emoji.startswith("<"):
            emoji = discord.PartialEmoji.from_str(emoji)
        await target_message.add_reaction(emoji)
        return True

    async def _execute_invoke(self, action, guild, member, channel, rule_id, event) -> bool:
        """Run one registered leaf adapter (FLOW-P3 3C, design §3.1).

        The leaf is selected ONLY from ``INVOKE_LEAF_ADAPTERS`` by the
        validated registry key — generic command dispatch and fake
        ctx/interaction construction do not exist on this path. Argv
        is re-validated here as the last line of defense; targets are
        re-resolved from live guild objects at execution time.
        """
        key = action.get("flow_command_key")
        leaf = INVOKE_LEAF_ADAPTERS.get(key) if isinstance(key, str) else None
        if leaf is None:
            return False
        args, _reason = flow_core.validate_invoke_args(key, action.get("flow_args"))
        if args is None:
            return False
        db = getattr(self.bot, "db", None)
        if db is None:
            return False
        # FLOW11: slowmode's schema has no member ref — no member
        # resolution (and no missing-member failure) on that path.
        _schema = (flow_core.invoke_registry_entry(key) or {}).get(
            "arg_schema") or {}
        if "target_member_ref" in _schema:
            target, target_missing = _resolve_invoke_target(guild, member, args)
            if target_missing or target is None:
                return False
        else:
            target = None
        out_channel, channel_missing = _resolve_invoke_channel(guild, channel, args)
        if channel_missing or out_channel is None:
            return False
        loc = await _resolve_loc(self.bot, guild_id=guild.id)
        return await leaf(db, guild, target, out_channel, loc, args)

    async def _execute_reward(self, kind, action, guild, member, event, rule_id) -> bool:
        """Claim-then-pay one capped reward (idempotent single payment).

        The ledger claim lands first: a re-fired trace is denied in
        the dispatcher (already_paid) and, racing that check, refused
        here. A payout failure after a successful claim over-counts
        the caps (conservative) instead of under-counting.
        """
        amount = int(action.get("amount") or 0)
        cap = flow_core.XP_MAX_PER_FIRE if kind == "grant_xp" else flow_core.COINS_MAX_PER_FIRE
        if amount < 1 or amount > cap:
            return False
        db = getattr(self.bot, "db", None)
        claim = getattr(db, "claim_flow_reward", None) if db is not None else None
        if claim is None:
            return False
        claimed = await claim(str(guild.id), {
            "ledger_id": uuid.uuid4().hex,
            "rule_id": str(rule_id) if rule_id else None,
            "trace_id": str(event.get("trace_id") or uuid.uuid4().hex),
            "reward_kind": kind,
            "target_member_id": str(member.id),
            "amount_value": amount,
        })
        if not claimed:
            return False
        get_cog = getattr(self.bot, "get_cog", None)
        if kind == "grant_xp":
            cog = get_cog("Leveling") if get_cog is not None else None
            if cog is None:
                return False
            await cog.add_xp(member, amount)
            return True
        cog = get_cog("Economy") if get_cog is not None else None
        if cog is not None:
            await cog.add_wallet(guild.id, member.id, amount)
            return True
        # Fallback mirrors Economy.add_wallet SQL when the cog is not
        # loaded; production always loads it, this path is defensive.
        execute = getattr(db, "execute", None)
        if execute is None:
            return False
        await execute(
            "INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)",
            str(member.id), str(guild.id))
        await execute(
            "UPDATE economy SET wallet = wallet + ? WHERE user_id=? AND guild_id=?",
            amount, str(member.id), str(guild.id))
        return True

    # -- commands ---------------------------------------------------------------

    @commands.group(
        name="akıs", aliases=("akis", "akış", "flow", "flows"), invoke_without_command=True
    )
    async def akis(self, ctx, *, rest=""):
        """Logic flows: event -> condition -> action automations.

        Template variables for send_message text: {user} {user.id}
        send_embed takes the same variables in title=/text=/footer=.
        {user.name} {server.name} (every event); {channel} (level_up,
        voice_join, voice_leave); {role} (only this rule's configured
        grant/revoke role); {level} (level_up only); {duration}
        (voice_leave only, minutes). Unprovided variables render empty;
        message sends never ping @everyone/@here or any role/user.
        """
        loc = await self._loc(ctx)
        # Bare usage is gated exactly like every subcommand: non-managers
        # and DMs get a short notice instead of the full admin grammar.
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("flows.guild_only", loc))
            return
        if not self._is_flow_manager(ctx):
            await ctx.send(t("flows.bare_no_permission", loc))
            return
        words = str(rest or "").split()
        if words:
            # Unknown subcommand typed at the group: name it instead of
            # silently reprinting the bare usage (blind-audit friction F5).
            message = t("flows.unknown_subcommand", loc, name=words[0])
            suggestion = _suggest_flow_subcommand(words[0])
            if suggestion:
                message += "\n" + t(
                    "flows.did_you_mean", loc, suggestion=suggestion)
            await ctx.send(message + "\n" + t("flows.help", loc))
            return
        await ctx.send(t("flows.help", loc))

    async def _db_or_none(self, ctx):
        if getattr(self.bot, "db", None) is None:
            loc = await self._loc(ctx)
            await ctx.send(t("flows.db_unavailable", loc))
            return None
        return self.bot.db

    @akis.command(name="ekle", aliases=("add", "create", "kur"))
    async def akis_ekle(self, ctx, *, rest=""):
        """Create a draft rule: f.flow add <name> | on=... | action=..."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        data, reason_key = parse_add_rest(rest, guild_id=ctx.guild.id, guild=ctx.guild)
        if data is None:
            # Parser reason keys live at flows.<reason> (blind audit
            # F2: the old flows.invalid_<reason> lookup missed every
            # locale key); fall back to the generic rejection line
            # instead of echoing the raw key when one is missing.
            extra = {}
            if reason_key == "unknown_preset":
                match = re.search(r"(?i)\bfrom=\s*([^\s|]+)", rest or "")
                extra["preset"] = match.group(1) if match else ""
            message = t(f"flows.{reason_key}", loc, **extra)
            if message.startswith("flows."):
                message = t("flows.invalid_rule", loc, reason=reason_key)
            await ctx.send(message)
            return
        ok, reason, normalised = flow_core.validate_rule(data)
        if not ok:
            # Same localized-reason lookup as the parser path above:
            # sentences shipped at flows.<reason> (e.g. bad_event,
            # comma_action) render instead of the bare code inside
            # invalid_rule (FLOW3 S25).
            message = t(f"flows.{reason}", loc)
            if message.startswith("flows."):
                message = t("flows.invalid_rule", loc, reason=reason)
            await ctx.send(message)
            return
        try:
            existing_count = await db.count_flow_rules(str(ctx.guild.id))
        except Exception:
            existing_count = flow_core.MAX_RULES_PER_GUILD
        if existing_count is None:
            # Some DB backends (e.g. the emulator FakeDB) return None for
            # an empty count instead of 0; never crash the create path on
            # it (blind audit F1). Exceptions above stay fail-closed.
            existing_count = 0
        if existing_count >= flow_core.MAX_RULES_PER_GUILD:
            await ctx.send(t("flows.rule_cap", loc))
            return
        # MOD-DEADLOCK (persona-p4): stamp the creator's live roles
        # at CREATE, from the same guild.get_member facts the enable
        # path restamps from (author == creator here, so ctx.author
        # is the fallback member object when the guild cache misses).
        # The dry-run ceiling fail-closes RT3-01 kinds (send/reaction/
        # xp/coins) on an empty snapshot for non-guild-owner creators,
        # so an unstamped create could never reach testing/enable.
        # This is author-side facts only: enable restamps fresh and
        # the ceiling re-evaluates live roles/perms at enable + fire.
        _creator_member = None
        _get_member = getattr(ctx.guild, "get_member", None)
        if callable(_get_member):
            try:
                _creator_member = _get_member(int(ctx.author.id))
            except Exception:
                _creator_member = None
        if _creator_member is None:
            _creator_member = ctx.author
        owner_role_ids_snapshot = [
            str(getattr(r, "id", r))
            for r in (getattr(_creator_member, "roles", None) or ())]
        record = {
            "id": uuid.uuid4().hex[:32],
            # M-8: guild_id is part of rule_version; stamp it at
            # create so the stored hash matches DB-reloaded records.
            "guild_id": str(ctx.guild.id),
            "name": normalised["name"],
            "event_type": normalised["event_type"],
            "conditions": normalised["conditions"],
            "actions": normalised["actions"],
            "state": "draft",
            "created_by": str(ctx.author.id),
            "owner_role_ids_snapshot": owner_role_ids_snapshot,
            "tier": "",
            "version": "",
            "cooldown_seconds": int(data.get("cooldown_seconds") or 0),
        }
        record["tier"] = flow_core.rule_tier(record)
        record["version"] = flow_core.rule_version(record)
        # Static cycle check at save time (RES-1 §4.2 Layer 2).
        try:
            siblings = await db.get_flow_rules(str(ctx.guild.id))
        except Exception:
            siblings = []
        siblings = siblings or []  # a None-returning backend must not crash the + below
        cycle = flow_core.find_cycle(siblings + [record])
        if cycle:
            await ctx.send(t("flows.cycle_rejected", loc, cycle=_cycle_label(cycle, siblings + [record], loc)))
            return
        # Duplicate names make test/enable/sil ambiguous (blind audit:
        # a second LV1 was silently created); reject with guidance.
        try:
            existing_named = await db.get_flow_rule_by_name(
                str(ctx.guild.id), normalised["name"])
        except Exception:
            existing_named = None
        if existing_named is not None:
            await ctx.send(t("flows.duplicate_name", loc, name=normalised["name"]))
            return
        try:
            await db.create_flow_rule(str(ctx.guild.id), record)
        except Exception:
            log.exception("flows: create failed")
            await ctx.send(t("flows.db_unavailable", loc))
            return
        message = t("flows.added_ok", loc, name=record["name"], tier=record["tier"])
        switch = flow_core.disabled_feature_switch_for_rule(record)
        if switch:
            message += "\n" + t("flows.feature_off", loc, switch=switch)
        await ctx.send(message)

    @akis.command(name="liste", aliases=("list",))
    async def akis_liste(self, ctx):
        """List this guild's flow rules."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        try:
            records = await db.get_flow_rules(str(ctx.guild.id))
        except Exception:
            records = []
        if not records:
            await ctx.send(t("flows.list_empty", loc))
            return
        lines = [
            t(
                "flows.list_line", loc,
                name=r.get("name") or r.get("id"),
                event=r.get("event_type"),
                actions=_rule_actions_label(r),
                state=r.get("state"),
                tier=r.get("tier"),
            )
            for r in records
        ]
        embed = discord.Embed(title=t("flows.list_title", loc), description="\n".join(lines)[:4000])
        await ctx.send(embed=embed)

    @akis.command(
        name="templates",
        aliases=("template", "preset", "presets", "hazir", "sablon", "şablon"))
    async def akis_templates(self, ctx):
        """List the preset templates usable via ``ekle ... from=...``."""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        lines = [t("flows.templates_usage", loc), ""]
        lines.extend(
            # The welcome-voice line shows the literal {user}
            # template variable; pass it through so t() neither
            # warns nor mangles it.
            t(_FLOW_PRESET_LOCALE_KEYS[name], loc, user="{user}")
            for name in _FLOW_PRESET_NAMES)
        embed = discord.Embed(
            title=t("flows.templates_title", loc),
            description="\n".join(lines)[:4000])
        await ctx.send(embed=embed)

    @akis.command(name="sil", aliases=("delete", "remove"))
    async def akis_sil(self, ctx, *, name=""):
        """Delete a flow rule by name."""
        # M-2: rule mutations take the guild lock so a bot-path
        # disable/edit/delete cannot interleave with dispatch +
        # execution of a queued decision for the same guild.
        async with self._guild_lock(getattr(ctx.guild, "id", 0)):
            await self._akis_sil_locked(ctx, name=name)

    async def _akis_sil_locked(self, ctx, *, name=""):
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        if not str(name or "").strip():
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        try:
            deleted = await db.delete_flow_rule(str(ctx.guild.id), str(record["id"]))
        except Exception:
            deleted = False
        if deleted:
            # M-9: a deleted rule carries no pending suspension.
            self._memory_suspended_set().discard(
                (str(ctx.guild.id), str(record["id"])))
        await ctx.send(t("flows.deleted_ok" if deleted else "flows.not_found", loc, name=name))

    @akis.command(name="test", aliases=("dryrun", "deneme"))
    async def akis_test(self, ctx, *, name=""):
        """Dry-run a rule with a synthetic event (no Discord mutation)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        if not str(name or "").strip():
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        event = _synthetic_event(record, ctx)
        eval_record = dict(record)
        if eval_record.get("state") == "draft":
            eval_record["state"] = "testing"
        decisions = await self.handle_event(
            event, ctx.guild, _dry_run_member(ctx, record), _event_channel(ctx), dry_run=True, rules=[eval_record]
        )
        # A successful dry-run moves a draft into testing (RES-1 §4.5);
        # enablement still requires the recorded dry-run count.
        if record.get("state") == "draft" and any(
            d.get("outcome") == "dry_run" for d in decisions
        ):
            promoted = dict(record)
            promoted["state"] = "testing"
            try:
                await db.update_flow_rule(str(ctx.guild.id), str(record["id"]), promoted)
            except Exception:
                log.exception("flows: dry-run state promotion failed")
        previews = []
        for decision in decisions:
            action = decision.get("action") or {}
            line = t("flows.test_line", loc, kind=action.get("kind") or "?",
                     outcome=decision.get("outcome"), reason=decision.get("reason"))
            if decision.get("rendered"):
                line += f"\n> {decision['rendered'][:500]}"
            previews.append(line)
        if not previews:
            previews.append(t("flows.test_no_match", loc))
        # Blind-audit round 2: two outcomes need a next step spelled
        # out, or the admin loops (test says denied, enable says
        # not_tested). A kill-switch denial is a bot-owner env switch,
        # not a rule defect; an add_reaction preview borrows the test
        # command's message while live fires need a real one.
        if any(d.get("reason") in flow_core.KILL_SWITCH_REASONS
               for d in decisions):
            previews.append(t("flows.kill_switch_hint", loc))
        # feature_off denials name the bot-owner switch to flip, or the
        # raw denied_ceiling (feature_off) line dead-ends the admin
        # (enable keeps answering not_tested with no exit).
        for switch in flow_core.feature_off_switches_for_decisions(
                decisions, rule=eval_record):
            previews.append(t("flows.feature_off", loc, switch=switch))
        if any((d.get("action") or {}).get("kind") == "add_reaction"
               for d in decisions):
            previews.append(t("flows.reaction_hint", loc))
        await ctx.send(
            "\n".join(previews)[:4000],
            allowed_mentions=discord.AllowedMentions(
                everyone=False, users=False, roles=False
            ),
        )

    @akis.command(name="enable", aliases=("ac", "etkinlestir"))
    async def akis_enable(self, ctx, *, rest=""):
        """Enable a tested rule (snapshot ceiling + graph re-check)."""
        # M-2: see akis_sil — serialize enable against dispatch.
        async with self._guild_lock(getattr(ctx.guild, "id", 0)):
            await self._akis_enable_locked(ctx, rest=rest)

    async def _akis_enable_locked(self, ctx, *, rest=""):
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        parts = str(rest or "").split()
        name = parts[0] if parts else ""
        bypass = len(parts) > 1 and parts[1].lower() == "bypass"
        if not name:
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        try:
            siblings = await db.get_flow_rules(str(ctx.guild.id))
            dry_runs = await db.count_flow_dry_runs(
                str(ctx.guild.id), str(record["id"]), str(record.get("version") or "")
            )
        except Exception:
            siblings, dry_runs = [], 0
        siblings = siblings or []
        dry_runs = dry_runs or 0
        cycle = flow_core.find_cycle(siblings)
        if cycle:
            await ctx.send(t("flows.cycle_rejected", loc, cycle=_cycle_label(cycle, siblings, loc)))
            return
        record = dict(record)
        # RT3-04: the bypass is an explicit caller argument, never a
        # flag inside the (tamperable) rule dict.
        record.pop("_l0_bypass", None)
        bypass_ok = bool(bypass and flow_core.rule_tier(record) == "L0")
        # M-12: L2 enable needs a second-admin approval — the enabler
        # (this command's author, already manager-gated above) must
        # differ from the rule author and the approval is bound to
        # the current content hash. Minted here for this single
        # enable attempt; audited on success.
        enabler_id = str(getattr(ctx.author, "id", "") or "")
        approval = flow_core.make_l2_approval(record, enabler_id)
        allowed, reason = flow_core.can_enable(
            record, dry_runs_for_version=dry_runs,
            enabler_id=enabler_id, approval=approval,
            allow_l0_bypass=bypass_ok)
        if not allowed:
            message = t("flows.enable_denied", loc, reason=reason)
            switch = flow_core.disabled_feature_switch_for_rule(record)
            if switch:
                message += "\n" + t("flows.feature_off", loc, switch=switch)
            await ctx.send(message)
            return
        # Stamp the fresh owner snapshot BEFORE the ceiling loop so
        # the loop subset-checks the snapshot that will be persisted
        # (RT3-01: an unstamped/empty snapshot must not pass vacuously
        # at enable, then be stamped after the loop).
        owner = ctx.guild.get_member(int(record["created_by"])) if str(record.get("created_by") or "").isdigit() else None
        record["owner_role_ids_snapshot"] = [str(r.id) for r in (owner.roles if owner else ())]
        # Enable-time ceiling pre-check (RES-1 R4): a rule whose owner
        # currently lacks authority for any action must not go live;
        # the same ceiling is re-checked at every fire. Panic state
        # is a fire-time gate, so it is neutral here.
        for action in record.get("actions") or ():
            ctx_ceiling = self._ceiling_ctx(ctx.guild, record, action, None)
            if action.get("kind") in ("send_message", "send_embed", "add_reaction") and ctx.guild.me is not None:
                ctx_ceiling["bot_permissions"] = ctx_ceiling.get("bot_permissions", set()) | _perm_flags(
                    ctx.guild.me.guild_permissions
                )
            if action.get("kind") == "invoke_command":
                # FLOW-P3 3C: enable-time pre-check must see the same
                # gates as fire time (guild grant + owner-as-invoker);
                # output-channel bot perms are re-proven per fire.
                _extra_map = await self._invoke_context(
                    db, ctx.guild, [record], {}, None, None)
                _extra = _extra_map.get(
                    (str(record.get("id")), action.get("flow_command_key"))) or {}
                ctx_ceiling.update(_extra)
                if ctx.guild.me is not None:
                    ctx_ceiling["bot_permissions"] = _perm_flags(
                        ctx.guild.me.guild_permissions)
            ctx_ceiling["panic_locked"] = False
            denial = flow_core.ceiling_denial(record, action, ctx_ceiling)
            if denial:
                message = t("flows.enable_denied", loc, reason=denial)
                switch = flow_core.feature_off_switch_name(
                    action=action, reason=denial)
                if switch and flow_core.feature_switch_enabled(switch) is False:
                    message += "\n" + t(
                        "flows.feature_off", loc, switch=switch)
                await ctx.send(message)
                return
        _prev_state = record.get("state")
        record["state"] = "enabled"
        record.pop("_l0_bypass", None)
        # RT3-16 + sec-delta F-1: audits BEFORE the enabled commit,
        # fail-closed. The L0-bypass and L2 second-admin approval
        # audits must refuse the enable outright (state restored,
        # nothing persisted) rather than leave the rule live with
        # no audit row exactly when the bypass/approval matters.
        # A failure of the update below propagates after the audit
        # rows, which is fail-closed (rule never live).
        if bypass:
            if not await self._audit_enable_bypass(ctx.guild, record):
                record["state"] = _prev_state
                await ctx.send(t("flows.db_unavailable", loc))
                return
        if flow_core.rule_tier(record) == "L2":
            if not await self._audit_l2_approval(ctx.guild, record, approval):
                record["state"] = _prev_state
                await ctx.send(t("flows.db_unavailable", loc))
                return
        try:
            await db.update_flow_rule(str(ctx.guild.id), str(record["id"]), record)
        except Exception:
            log.exception("flows: enable persist failed")
            record["state"] = _prev_state
            await ctx.send(t("flows.db_unavailable", loc))
            return
        # M-9: a successful enable supersedes any memory-held suspension.
        self._memory_suspended_set().discard(
            (str(ctx.guild.id), str(record["id"])))
        await ctx.send(t("flows.enabled_ok", loc, name=record.get("name") or name))

    @akis.command(name="disable", aliases=("kapat", "pasif"))
    async def akis_disable(self, ctx, *, name=""):
        """Disable a flow rule (preserved, never fires)."""
        # M-2: see akis_sil — serialize disable against dispatch.
        async with self._guild_lock(getattr(ctx.guild, "id", 0)):
            await self._akis_disable_locked(ctx, name=name)

    async def _akis_disable_locked(self, ctx, *, name=""):
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        if not str(name or "").strip():
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        record = dict(record)
        record["state"] = "disabled"
        try:
            await db.update_flow_rule(str(ctx.guild.id), str(record["id"]), record)
        except Exception:
            await ctx.send(t("flows.db_unavailable", loc))
            return
        # M-9: persisted disable supersedes a memory-held suspension.
        self._memory_suspended_set().discard(
            (str(ctx.guild.id), str(record["id"])))
        await ctx.send(t("flows.disabled_ok", loc, name=record.get("name") or name))

    async def _find_rule(self, db, guild_id, name):
        if not name:
            return None
        getter = getattr(db, "get_flow_rule_by_name", None)
        if getter is None:
            return None
        try:
            record = await getter(str(guild_id), str(name))
        except Exception:
            return None
        if record is not None:
            return record
        # Allow lookup by id prefix.
        id_getter = getattr(db, "get_flow_rules", None)
        if id_getter is None:
            return None
        try:
            for candidate in await id_getter(str(guild_id)):
                if str(candidate.get("id") or "").startswith(str(name)):
                    return candidate
        except Exception:
            return None
        return None

    async def _audit_enable_bypass(self, guild, record):
        """Return True only when the bypass audit row was written."""
        recorder = getattr(self.bot.db, "record_flow_execution", None)
        if recorder is None:
            log.error("flows: enable-bypass audit recorder unavailable")
            return False
        try:
            await recorder(str(guild.id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": record.get("id"),
                "rule_version": record.get("version"),
                "rule_owner_id": record.get("created_by"),
                "outcome": "executed",
                "reason_code": "enabled_l0_bypass",
            })
        except Exception:
            log.exception("flows: enable-bypass audit failed")
            return False
        return True

    async def _audit_l2_approval(self, guild, record, approval):
        """Audit the single-use M-12 approval consumed by an L2 enable.

        Return True only when the audit row was written (fail-closed:
        a missing recorder or a failed write must refuse the enable).
        """
        recorder = getattr(self.bot.db, "record_flow_execution", None)
        if recorder is None:
            log.error("flows: L2 approval audit recorder unavailable")
            return False
        try:
            await recorder(str(guild.id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": record.get("id"),
                "rule_version": (approval or {}).get("rule_version"),
                "trigger_actor_id": (approval or {}).get("approver_id"),
                "rule_owner_id": record.get("created_by"),
                "action_tier": "L2",
                "outcome": "executed",
                "reason_code": "l2_second_admin_approval",
            })
        except Exception:
            log.exception("flows: L2 approval audit failed")
            return False
        return True

    async def _execution_recheck(self, guild, rule, action, member, channel, rule_id):
        """Re-validate one action immediately before executing it.

        Returns ``None`` when execution may proceed, else
        ``(outcome, reason, suspend_rule)``. Fresh objects are
        resolved here — never the dispatch-time cache — so permission
        loss, kill-switch flips, panic locks, departed members and
        deleted targets that happened after dispatch are all caught
        (FLOW-NIGHT-6 items 1/2/5). Every action kind passes through
        this gate, timeout included.
        """
        if flow_core.global_kill_switch_active():
            return "denied_ceiling", "kill_switch_global", False
        if _guild_suspended(guild.id):
            return "denied_ceiling", "kill_switch_guild", False
        if rule is None:
            # Cannot rebuild the ceiling without the rule (owner,
            # snapshot): fail closed instead of executing blind.
            return "denied_ceiling", "rule_unavailable", False
        # FLOW-P3 3C: the per-feature kill-switch is re-read live at
        # execution time, exactly like the global/guild switches.
        if action.get("kind") == "invoke_command" \
                and flow_core.invoke_kill_switch_active():
            return "denied_ceiling", "invoke_feature_off", False
        if (str(guild.id), str(rule_id)) in self._memory_suspended_set():
            # M-9: suspension held in memory (persist pending/failed)
            # blocks execution exactly like a persisted suspension.
            return "denied_ceiling", "suspend_unpersisted", False
        if action.get("kind") in ("send_message", "send_embed"):
            ctx, _ch = self._send_ctx(guild, rule, action, channel)
        elif action.get("kind") == "invoke_command":
            # FLOW-P3 3C: re-evaluate gates 1-3 against fresh objects
            # (registry/guild grant/owner gate/bot perms in the output
            # channel). The owner cooldown was spent at dispatch under
            # the guild lock and is not re-spent here.
            _db = getattr(self.bot, "db", None)
            _extra_map = await self._invoke_context(
                _db, guild, [rule], {}, member, channel)
            ctx = self._build_invoke_ctx(
                guild, rule, action, member, channel,
                extra=_extra_map.get(
                    (str(rule.get("id")), action.get("flow_command_key"))))
        else:
            ctx = self._ceiling_ctx(guild, rule, action, member)
        ctx["panic_locked"] = await self._panic_locked(guild)
        dangling = flow_core.target_denial(action, ctx)
        if dangling:
            return "denied_target", dangling, False
        if flow_core.guild_owner_target_denied(action, ctx):
            # Same helper as core dispatch/dry-run (persona-p4 S09):
            # add_reaction/send_message/send_embed do not mutate the
            # target member, so an owner-authored message/channel never
            # trips this recheck; member-mutating kinds still do.
            return "denied_target", "target_guild_owner", False
        denial = flow_core.ceiling_denial(rule, action, ctx)
        if denial:
            suspend = denial in ("ceiling_owner_lost", "ceiling_owner_perm_lost",
                                 "ceiling_role_elevated", "invoke_owner_lost")
            return "denied_ceiling", denial, suspend
        return None

    def _guild_lock(self, guild_id):
        """Per-guild execution lock (created synchronously, no await)."""
        key = str(guild_id)
        lock = self._guild_locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            self._guild_locks[key] = lock
        return lock

    async def _persist_breaker(self, guild_id, rule_id, dirty=None):
        """Snapshot one rule's breaker state to the DB (best effort).

        FLOW-LOAD: with a ``dirty`` set the caller coalesces writes to
        one flush per (guild, rule) per event; without one (legacy
        direct callers) the snapshot flushes immediately. Either way
        ``_flush_breaker_persist`` skips the write when the snapshot is
        unchanged since the last persist — notably healthy successes
        with all-zero streaks cost no DB write at all.
        """
        if not rule_id:
            return
        if dirty is not None:
            dirty.add((str(guild_id), str(rule_id)))
            return
        await self._flush_breaker_persist(str(guild_id), str(rule_id))

    async def _flush_breaker_persist(self, guild_id, rule_id):
        """Write one breaker snapshot unless it matches the last persist."""
        db = getattr(self.bot, "db", None)
        upsert = getattr(db, "upsert_flow_breaker_state", None) if db else None
        if upsert is None or not rule_id:
            return
        key = _breaker_key(guild_id, rule_id)
        snap = self.breakers.snapshot(key)
        sig = (tuple(snap["denial_stamps"]), snap["error_streak"],
               snap["target_streak"])
        known = self._breaker_persisted.get(key)
        if known == sig:
            return
        all_zero = not sig[0] and sig[1] == 0 and sig[2] == 0
        if all_zero and known is None:
            # Absence in the DB restores as all-zero, so recording the
            # signature is enough; no row needs to exist.
            self._breaker_persisted[key] = sig
            return
        try:
            await upsert(str(guild_id), str(rule_id),
                         snap["denial_stamps"], snap["error_streak"],
                         snap["target_streak"])
            self._breaker_persisted[key] = sig
        except Exception:
            self._breaker_persisted.pop(key, None)
            log.exception("flows: breaker persist failed (rule=%s)", rule_id)

    async def _persist_fired_stamps(self, guild, event, decisions):
        """Write limiter stamps for rules that passed dispatch."""
        db = getattr(self.bot, "db", None)
        upsert = getattr(db, "upsert_flow_actor_stamp", None) if db else None
        actor_id = event.get("actor_id") if event else None
        upsert_actor = actor_id
        if upsert is None:
            return
        # M-4: no-actor fires stamp under core's synthetic system key
        # so the timeout floor survives restarts like any real actor.
        if not upsert_actor:
            upsert_actor = flow_core.NONE_ACTOR_ID
        fired = []
        for decision in decisions or ():
            rule_id = decision.get("rule_id")
            if decision.get("outcome") == "executed" and rule_id \
                    and rule_id not in fired:
                fired.append(rule_id)
        for rule_id in fired:
            stamp = self.limiter.actor_stamp(guild.id, rule_id, actor_id)
            if stamp is None:
                continue
            try:
                await upsert(str(guild.id), str(rule_id), str(upsert_actor), stamp)
            except Exception:
                log.exception("flows: actor stamp persist failed (rule=%s)",
                              rule_id)

    async def _seed_guard_state(self, guild, event, rules):
        """Restore persisted cooldowns/breakers once per process (item 4).

        Must-persist set: per-(rule,actor) stamps (incl. the >=1h
        timeout floor) and breaker denial/error/target state.
        Token buckets deliberately stay memory-only: a restart grants
        at most one bounded burst refill, while stamps and the daily
        DB cap still bind. Any DB failure degrades to memory-only
        (pre-hardening behavior) and never blocks the host.
        """
        db = getattr(self.bot, "db", None)
        if db is None:
            return
        actor_id = event.get("actor_id") if event else None
        # M-4: seed the synthetic system key on no-actor events too.
        seed_actor = actor_id or flow_core.NONE_ACTOR_ID
        if seed_actor:
            key = (str(guild.id), str(seed_actor))
            if key not in self._actor_seeded:
                # M-13: mark seeded only after a successful read. A
                # transient DB failure must retry on the next event
                # instead of permanently zeroing this actor's stamps
                # for the process lifetime (fail-open).
                getter = getattr(db, "get_flow_actor_stamps", None)
                if getter is not None:
                    read_ok = False
                    try:
                        stamps = await getter(str(guild.id), str(seed_actor))
                        read_ok = True
                    except Exception:
                        log.exception("flows: actor stamp seed failed; "
                                      "retrying on next event")
                    if read_ok:
                        self._actor_seeded.add(key)
                        for rule_id, stamp_ts in (stamps or {}).items():
                            self.limiter.seed_actor_stamp(
                                guild.id, rule_id, seed_actor, stamp_ts)
                else:
                    self._actor_seeded.add(key)
        pending = [r for r in (rules or ())
                   if r.get("id") and (str(guild.id), str(r["id"]))
                   not in self._breaker_loaded]
        if pending:
            getter = getattr(db, "get_flow_breaker_states", None)
            if getter is not None:
                read_ok = False
                try:
                    states = await getter(str(guild.id))
                    read_ok = True
                except Exception:
                    log.exception("flows: breaker state seed failed; "
                                  "retrying on next event")
                if not read_ok:
                    # M-13: leave every pending key unloaded so the
                    # next event re-reads; marking now would silently
                    # zero breaker state for the process lifetime.
                    return
                for rule_id, snapshot in (states or {}).items():
                    key = _breaker_key(guild.id, rule_id)
                    self.breakers.restore(key, snapshot)
                    # FLOW-LOAD: the restored snapshot is by definition
                    # already persisted; healthy fires must not rewrite it.
                    restored = self.breakers.snapshot(key)
                    self._breaker_persisted[key] = (
                        tuple(restored["denial_stamps"]),
                        restored["error_streak"], restored["target_streak"])
            # Successful read (or no getter to read from): only now
            # may the pending keys count as loaded.
            for record in pending:
                self._breaker_loaded.add((str(guild.id), str(record["id"])))

    async def _modlog_channel(self, guild):
        """Resolved mod-log channel, or None when not configured/found."""
        db = getattr(self.bot, "db", None)
        fetchone = getattr(db, "fetchone", None) if db is not None else None
        if fetchone is None:
            return None
        try:
            row = await fetchone(
                "SELECT mod_channel FROM log_settings WHERE guild_id=?",
                str(guild.id),
            )
        except Exception:
            return None
        channel_id = None
        if row:
            try:
                channel_id = row["mod_channel"]
            except Exception:
                channel_id = None
        if not channel_id or not str(channel_id).isdigit():
            return None
        try:
            return guild.get_channel(int(channel_id))
        except Exception:
            return None

    async def _notify_safeguard(self, guild, rule, kind, detail):
        """Post a rate-limited breaker/kill-switch notice (best effort).

        Destination: the guild mod-log channel (``log_settings
        .mod_channel``, the same setting anti-nuke/members use), else
        the rule owner's DM. Loop-safe by construction: the notice is
        a direct ``send`` that emits no flow event, and flow actions
        are bot-origin suppressed anyway (§4.2); mentions are off and
        the rule name is sanitized so it cannot ping or inject lines.
        Never raises into the dispatcher.
        """
        try:
            if rule is None or guild is None:
                return
            key = (str(guild.id), kind, str(detail or ""),
                   str(rule.get("id") or "") if kind == "breaker" else "")
            if not self.notices.allow(key):
                return
            loc = await _resolve_loc(self.bot, guild_id=str(guild.id))
            key_name = "flows.notice_breaker" if kind == "breaker" else "flows.notice_kill_switch"
            text = t(key_name, loc,
                     name=_notice_safe_name(rule.get("name") or rule.get("id")),
                     reason=str(detail or ""))
            mentions = discord.AllowedMentions(
                everyone=False, users=False, roles=False)
            channel = await self._modlog_channel(guild)
            if channel is not None:
                await channel.send(content=text[:2000], allowed_mentions=mentions)
                return
            owner_id = str(rule.get("created_by") or "")
            owner = None
            if owner_id.isdigit():
                owner = guild.get_member(int(owner_id))
                if owner is None and self.bot is not None:
                    getter = getattr(self.bot, "get_user", None)
                    owner = getter(int(owner_id)) if getter else None
            if owner is not None and getattr(owner, "send", None) is not None:
                await owner.send(content=text[:2000], allowed_mentions=mentions)
        except Exception:
            log.exception("flows: safeguard notice failed (kind=%s detail=%s)",
                          kind, detail)

    @akis.command(name="istatistik", aliases=("stats", "counters", "sayac"))
    async def akis_istatistik(self, ctx, *, name=""):
        """Per-rule counters derived from the audit table (no silent state)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        counter_getter = getattr(db, "get_flow_rule_counters", None)
        if counter_getter is None:
            await ctx.send(t("flows.db_unavailable", loc))
            return
        try:
            rules = await db.get_flow_rules(str(ctx.guild.id))
        except Exception:
            rules = []
        record = None
        grouped = []
        if name:
            record = await self._find_rule(db, ctx.guild.id, name)
            if record is None:
                await ctx.send(t("flows.not_found", loc, name=name))
                return
            try:
                grouped = await counter_getter(
                    str(ctx.guild.id), rule_id=str(record["id"]))
            except TypeError:
                try:
                    grouped = await counter_getter(str(ctx.guild.id))
                except Exception:
                    grouped = []
            except Exception:
                grouped = []
        else:
            try:
                grouped = await counter_getter(str(ctx.guild.id))
            except Exception:
                grouped = []
        counters = flow_core.summarize_execution_rows(grouped)
        if record is not None:
            entry = counters.get(str(record["id"]), flow_core.empty_counters())
            lines = [t(
                "flows.stats_line", loc,
                name=record.get("name") or record.get("id"),
                fires=entry["fires"], dry_runs=entry["dry_runs"],
                denials=entry["denials"], trips=entry["breaker_trips"],
                errors=entry["discord_errors"],
                last=_fmt_ts(entry.get("last_fire_at"), loc),
            )]
            by_reason = entry.get("denials_by_reason") or {}
            if by_reason:
                for reason, count in sorted(by_reason.items(), key=lambda kv: -kv[1]):
                    lines.append(t("flows.stats_denial_line", loc,
                                   reason=reason, count=count))
            else:
                lines.append(t("flows.stats_no_denials", loc))
            await ctx.send("\n".join(lines)[:4000])
            return
        if not rules and not counters:
            await ctx.send(t("flows.list_empty", loc))
            return
        names = {str(r.get("id")): (r.get("name") or r.get("id")) for r in rules}
        lines = []
        seen = set()
        for rule in rules:
            rid = str(rule.get("id"))
            seen.add(rid)
            entry = counters.get(rid, flow_core.empty_counters())
            lines.append(t(
                "flows.stats_list_line", loc,
                name=names.get(rid, rid), fires=entry["fires"],
                denials=entry["denials"], trips=entry["breaker_trips"],
                last=_fmt_ts(entry.get("last_fire_at"), loc),
            ))
        for rid, entry in counters.items():
            if rid in seen:
                continue
            lines.append(t(
                "flows.stats_list_line", loc,
                name=names.get(rid, rid), fires=entry["fires"],
                denials=entry["denials"], trips=entry["breaker_trips"],
                last=_fmt_ts(entry.get("last_fire_at"), loc),
            ))
        embed = discord.Embed(
            title=t("flows.stats_title", loc), description="\n".join(lines)[:4000])
        await ctx.send(embed=embed)

    @akis.command(name="son", aliases=("recent", "executions", "gecmis"))
    async def akis_son(self, ctx, *, rest=""):
        """Show recent flow runs (rule, event, action, outcome, reason)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        fetcher = getattr(db, "get_recent_flow_executions", None)
        if fetcher is None:
            await ctx.send(t("flows.db_unavailable", loc))
            return
        tokens = str(rest or "").split()
        limit = flow_core.DEFAULT_RECENT_LIMIT
        if tokens and tokens[0].isdigit():
            limit = flow_core.clamp_recent_limit(tokens[0])
            tokens = tokens[1:]
        rule_filter = None
        query = " ".join(tokens).strip()
        if query:
            record = await self._find_rule(db, ctx.guild.id, query)
            if record is None:
                await ctx.send(t("flows.not_found", loc, name=query))
                return
            rule_filter = str(record["id"])
        try:
            if rule_filter:
                rows = await fetcher(str(ctx.guild.id), limit, rule_id=rule_filter)
            else:
                rows = await fetcher(str(ctx.guild.id), limit)
        except TypeError:
            try:
                rows = await fetcher(str(ctx.guild.id), limit)
            except Exception:
                rows = []
        except Exception:
            rows = []
        if not rows:
            await ctx.send(t("flows.recent_empty", loc))
            return
        try:
            rules = await db.get_flow_rules(str(ctx.guild.id))
        except Exception:
            rules = []
        names = {str(r.get("id")): (r.get("name") or r.get("id")) for r in rules}
        lines = []
        for row in rows:
            reason = str(row.get("reason_code") or "")
            outcome = str(row.get("outcome") or "")
            if not reason:
                reason = "-"
            lines.append(t(
                "flows.recent_line", loc,
                rule=names.get(str(row.get("rule_id") or ""), row.get("rule_id") or "?"),
                event=row.get("trigger_type") or "?",
                action=row.get("action_kind") or "-",
                outcome=outcome,
                reason=reason,
                when=_fmt_ts(row.get("created_at"), loc),
            ))
        embed = discord.Embed(
            title=t("flows.recent_title", loc), description="\n".join(lines)[:4000])
        await ctx.send(embed=embed)











    # -- invoke_command grant management (FLOW-P3 3C surface) ----------
    #
    # invoke_command tiers per registry key (core.action_tier:
    # rep_count L2 kind default, FLOW11 slowmode L1 per D6).
    # This surface only grants/revokes per-guild allowlist rows; it
    # never enables a rule and never bypasses the dry-run/enable
    # lifecycle or the M-12 L2 second-admin approval machinery (still
    # absent on this base — see core/flows.py tier comment). Granting
    # widens what may fire, so it is guild-owner only on top of the
    # manager gate; revoking only narrows access, so managers may do
    # it. Every grant/revoke outcome writes an audit row.

    def _invoke_registry_keys_text(self) -> str:
        return ", ".join(sorted(flow_core.INVOKE_REGISTRY))

    @staticmethod
    def _invoke_key_from_rest(rest) -> str:
        tokens = str(rest or "").strip().split()
        if not tokens:
            return ""
        return tokens[0].strip("`").lower()

    def _is_guild_owner(self, ctx) -> bool:
        guild = getattr(ctx, "guild", None)
        author = getattr(ctx, "author", None)
        if guild is None or author is None:
            return False
        owner_id = getattr(guild, "owner_id", None)
        author_id = getattr(author, "id", None)
        return bool(owner_id is not None and author_id is not None
                    and str(author_id) == str(owner_id))

    @staticmethod
    def _invoke_grant_row_parts(row):
        """(key, granted_by, granted_at) from a list-grants row, or None."""
        if row is None:
            return None
        if isinstance(row, str):
            return (row, None, None) if row else None
        if isinstance(row, dict):
            key = row.get("flow_command_key") or row.get("key") or row.get("name")
            by = row.get("flow_granted_by") or row.get("granted_by") or row.get("by")
            at = row.get("flow_granted_at") or row.get("granted_at") or row.get("at")
            return (str(key), by, at) if key else None
        key = getattr(row, "flow_command_key", None) or getattr(row, "key", None)
        if key:
            return (str(key), getattr(row, "flow_granted_by", None),
                    getattr(row, "flow_granted_at", None))
        try:
            return (str(row[0]), row[1], row[2]) if row[0] else None
        except Exception:
            return None

    async def _audit_invoke_grant(self, ctx, action_kind, key, outcome, reason):
        """Audit one grant-management outcome (never raises)."""
        db = getattr(self.bot, "db", None) if self.bot is not None else None
        recorder = getattr(db, "record_flow_execution", None) if db is not None else None
        guild = getattr(ctx, "guild", None)
        if recorder is None or guild is None:
            return
        actor_id = str(getattr(getattr(ctx, "author", None), "id", "") or "")
        try:
            await recorder(str(guild.id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": None,
                "rule_version": None,
                "trigger_type": "flow_management",
                "trigger_actor_id": actor_id or None,
                "rule_owner_id": actor_id or None,
                "action_kind": action_kind,
                # Per-key tier (FLOW11: slowmode L1, rep_count L2 via
                # the kind default), recorded, never bypassed here.
                "action_tier": flow_core.action_tier(
                    {"kind": "invoke_command", "flow_command_key": key}),
                "flow_command_key": str(key) if key else None,
                "outcome": outcome,
                "reason_code": reason,
            })
        except Exception:
            log.exception("flows: invoke grant audit failed (%s)", reason)

    @akis.group(name="invoke", invoke_without_command=True)
    async def akis_invoke(self, ctx):
        """Per-guild invoke_command grants: grant / list / revoke."""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        await ctx.send(t("flows.invoke_help", loc,
                         keys=self._invoke_registry_keys_text()))

    @akis_invoke.command(name="grant", aliases=("allow", "ver"))
    async def akis_invoke_grant(self, ctx, *, rest=""):
        """Grant one registered invoke key for this guild (owner only)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        key = self._invoke_key_from_rest(rest)
        if not self._is_guild_owner(ctx):
            await ctx.send(t("flows.invoke_owner_only", loc, cmd=key))
            await self._audit_invoke_grant(
                ctx, "invoke_grant", key, "denied_ceiling",
                "invoke_grant_owner_only")
            return
        if not key:
            await ctx.send(t("flows.invoke_missing_key", loc))
            return
        if flow_core.invoke_registry_entry(key) is None:
            await ctx.send(t("flows.invoke_unknown_key", loc, cmd=key,
                             keys=self._invoke_registry_keys_text()))
            await self._audit_invoke_grant(
                ctx, "invoke_grant", key, "denied_ceiling",
                "invoke_unknown_key")
            return
        granter = getattr(db, "grant_flow_command", None)
        if granter is None:
            await ctx.send(t("flows.db_unavailable", loc))
            return
        granted_checker = getattr(db, "flow_command_granted", None)
        already = False
        if granted_checker is not None:
            try:
                already = bool(await granted_checker(str(ctx.guild.id), key))
            except Exception:
                already = False
        try:
            granted = await granter(str(ctx.guild.id), key, str(ctx.author.id))
        except Exception:
            log.exception("flows: invoke grant failed")
            await ctx.send(t("flows.db_unavailable", loc))
            return
        if not granted:
            await ctx.send(t("flows.db_unavailable", loc))
            return
        await self._audit_invoke_grant(
            ctx, "invoke_grant", key, "executed",
            "invoke_grant_already" if already else "invoke_grant_granted")
        await ctx.send(t(
            "flows.invoke_already_granted" if already else "flows.invoke_granted_ok",
            loc, cmd=key))

    @akis_invoke.command(name="list", aliases=("liste", "ls"))
    async def akis_invoke_list(self, ctx):
        """List this guild's invoke_command grants."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        records = []
        lister = getattr(db, "list_flow_command_grants", None)
        if lister is not None:
            try:
                raw_rows = await lister(str(ctx.guild.id))
            except Exception:
                raw_rows = []
            for row in raw_rows or ():
                parts = self._invoke_grant_row_parts(row)
                if parts is not None:
                    records.append(parts)
        else:
            # Backends predating list_flow_command_grants: probe the
            # closed registry through the existing granted-check.
            checker = getattr(db, "flow_command_granted", None)
            if checker is not None:
                for key in sorted(flow_core.INVOKE_REGISTRY):
                    try:
                        if await checker(str(ctx.guild.id), key):
                            records.append((key, None, None))
                    except Exception:
                        continue
        if not records:
            await ctx.send(t("flows.invoke_list_empty", loc))
            return
        lines = [
            t("flows.invoke_list_line", loc, cmd=key,
              by=str(by) if by else "-",
              at=str(at)[:19] if at else "-")
            for key, by, at in records
        ]
        embed = discord.Embed(
            title=t("flows.invoke_list_title", loc),
            description="\n".join(lines)[:4000])
        await ctx.send(embed=embed)

    @akis_invoke.command(name="revoke", aliases=("remove", "iptal"))
    async def akis_invoke_revoke(self, ctx, *, rest=""):
        """Revoke one guild invoke grant (managers; narrows access only)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        key = self._invoke_key_from_rest(rest)
        if not key:
            await ctx.send(t("flows.invoke_missing_key", loc))
            return
        revoker = getattr(db, "revoke_flow_command", None)
        revoked = False
        try:
            if revoker is not None:
                revoked = bool(await revoker(str(ctx.guild.id), key))
            else:
                # Older backends: same DELETE the real DB accessor runs,
                # guarded by the existing granted-check first.
                checker = getattr(db, "flow_command_granted", None)
                execute = getattr(db, "execute", None)
                if checker is not None and execute is not None \
                        and await checker(str(ctx.guild.id), key):
                    await execute(
                        "DELETE FROM flow_command_allowlist "
                        "WHERE guild_id = ? AND flow_command_key = ?",
                        str(ctx.guild.id), key)
                    revoked = True
        except Exception:
            log.exception("flows: invoke revoke failed")
            await ctx.send(t("flows.db_unavailable", loc))
            return
        if revoker is None and not revoked:
            if getattr(db, "flow_command_granted", None) is None:
                await ctx.send(t("flows.db_unavailable", loc))
                return
        if not revoked:
            await ctx.send(t("flows.invoke_not_granted", loc, cmd=key))
            await self._audit_invoke_grant(
                ctx, "invoke_revoke", key, "denied_target",
                "invoke_grant_not_found")
            return
        await self._audit_invoke_grant(
            ctx, "invoke_revoke", key, "executed", "invoke_grant_revoked")
        await ctx.send(t("flows.invoke_revoked_ok", loc, cmd=key))


def _target_channel_id(action, event):
    if action.get("channel_id"):
        return str(action["channel_id"])
    # FLOW-P3 3C: a configured output-channel snowflake is the typed
    # audit target; the "event" ref falls through to the event channel.
    if action.get("kind") == "invoke_command":
        _raw = action.get("flow_args")
        _ref = (_raw or {}).get("target_channel_ref") if isinstance(_raw, dict) else None
        if isinstance(_ref, str) and _ref.isdigit():
            return _ref
    if event.get("channel_id"):
        return str(event["channel_id"])
    return None


def _breaker_key(guild_id, rule_id) -> str:
    """Composite breaker-tracker key (FLOW-LOAD isolation).

    BreakerTracker itself keys by the string it is given; the cog always
    passes this (guild, rule) composite so denial/error/target streaks
    can never cross guilds, even if two guilds carry the same rule id.
    The persisted snapshot format (flow_guard_state rows keyed by
    guild+rule in the DB layer) is unchanged.
    """
    return f"{guild_id}:{rule_id}"


def _guild_suspended(guild_id) -> bool:
    """Guild kill switch (layer 2, RES-1 §4.8): bot-owner env list."""
    raw = ""
    try:
        import os

        raw = os.getenv("FLOW_SUSPENDED_GUILDS", "")
    except Exception:
        raw = ""
    suspended = {part.strip() for part in str(raw).split(",") if part.strip()}
    return str(guild_id) in suspended


def _event_channel(ctx):
    author = getattr(ctx, "author", None)
    voice = getattr(author, "voice", None)
    if voice is not None and getattr(voice, "channel", None) is not None:
        return voice.channel
    return getattr(ctx, "channel", None)


def _guild_member_count(guild):
    """Guild member-count snapshot: ``member_count`` else len(members)."""
    if guild is None:
        return None
    count = flow_core._context_int(getattr(guild, "member_count", None))
    if count is not None:
        return count
    members = getattr(guild, "members", None)
    if isinstance(members, (list, tuple, set, frozenset)):
        return len(members)
    return None


def _member_created_at(member):
    created = flow_core._coerce_datetime(getattr(member, "created_at", None))
    if created is not None:
        return created
    user = getattr(member, "user", None)
    return flow_core._coerce_datetime(getattr(user, "created_at", None))


def _account_age_days(member, moment):
    created = _member_created_at(member)
    if created is None or moment is None:
        return None
    return int((moment - created).total_seconds() // 86400)


def _message_attachment_count(message):
    if message is None:
        return None
    attachments = getattr(message, "attachments", None)
    if attachments is None:
        return None
    try:
        return len(attachments)
    except Exception:
        return None


def _enrich_corekind_context(event, guild=None, member=None, message=None,
                             *, event_time=None, overwrite=False):
    """Fill FLOW22 snapshot fields from live objects (never raises).

    Canonical fields: ``attachment_count``/``content_length`` (only
    on message_created with a message), ``event_hour_utc`` +
    ``event_timestamp`` (message.created_at, else ``event_time``,
    else now UTC), ``guild_member_count`` and
    ``actor_account_age_days`` (member.created_at vs the event
    moment). With ``overwrite=False`` existing non-None values win
    (dry-run synthetic parity); missing ones fail closed in core.
    """
    try:
        if not isinstance(event, dict):
            return event
        moment = flow_core._coerce_datetime(event_time)
        if moment is None and message is not None:
            moment = flow_core._coerce_datetime(
                getattr(message, "created_at", None))
        if moment is None:
            moment = flow_core._coerce_datetime(
                event.get("event_timestamp"))
        if moment is None:
            moment = datetime.now(timezone.utc)
        created = _member_created_at(member)
        if created is None and message is not None:
            created = _member_created_at(getattr(message, "author", None))
        derived = {
            "event_timestamp": moment.isoformat(),
            "event_hour_utc": moment.hour,
            "guild_member_count": _guild_member_count(guild),
            "actor_account_age_days": (
                int((moment - created).total_seconds() // 86400)
                if created is not None else None),
            "actor_created_at": created.isoformat() if created else None,
        }
        if event.get("type") == "message_created" and message is not None:
            derived["attachment_count"] = _message_attachment_count(message)
            view = event.get("_content_match_view")
            if isinstance(view, str):
                derived["content_length"] = len(
                    view[:flow_core.CONTENT_EXAMINE_MAX_CHARS])
            else:
                derived["content_length"] = len(str(
                    getattr(message, "content", "") or ""
                )[:flow_core.CONTENT_EXAMINE_MAX_CHARS])
        else:
            derived.setdefault("attachment_count", None)
            derived.setdefault("content_length", None)
        for key, value in derived.items():
            if overwrite or event.get(key) is None:
                event[key] = value
    except Exception:
        log.exception("flows: corekind context enrichment failed")
    return event


def _synthetic_event(record, ctx):
    """Build a synthetic event that satisfies the rule's own conditions.

    Template values mirror the live emission contract
    (``TEMPLATE_VAR_EVENTS``): level only on level_up rules, channel
    only when a channel is known, role from the rule's configured role
    actions, and no duration (a dry run has no real session length, so
    ``{duration}`` renders empty exactly as it would for a switch).
    """
    guild = ctx.guild
    member = _dry_run_member(ctx, record)
    level_value = 15
    old_level = 14
    channel = _event_channel(ctx)
    # FLOW6 (design §2.3): a synthetic event must satisfy the rule as
    # evaluated — negated leaves are NOT targeted (adding their
    # role/level/channel would flip them false), and an OR group is
    # satisfied through its first member only. Walk entries as a tree:
    # AND positions target their child, NOT positions target nothing
    # (but record the negated leaf so a held role can be removed),
    # OR positions target only the first child.
    targeted = []
    negated_leaves = []

    def _collect(_entry, _negated=False):
        if not isinstance(_entry, dict):
            return
        if "op" in _entry or "any_of" in _entry:
            _op = _entry.get("op") or "or"
            _children = (_entry.get("children") if "op" in _entry
                         else _entry.get("any_of")) or ()
            if _op == "not":
                for _child in _children:
                    if isinstance(_child, dict) and "kind" in _child:
                        negated_leaves.append(_child)
                    _collect(_child, True)
            elif _op == "or" and _children:
                _collect(_children[0], _negated)
            return
        if _negated or _entry.get("not") is True:
            negated_leaves.append(_entry)
            return
        targeted.append(_entry)

    for _entry in record.get("conditions") or ():
        _collect(_entry)
    positive = targeted
    for condition in positive:
        if condition.get("kind") == "level_at_least":
            level_value = int(condition.get("level") or 15)
            old_level = level_value - 1
        elif condition.get("kind") == "channel_is" and condition.get("channel_id"):
            found = guild.get_channel(int(condition["channel_id"]))
            if found is not None:
                channel = found
    role_id = None
    for action in record.get("actions") or ():
        if action.get("role_id"):
            role_id = str(action["role_id"])
            break
    actor_role_ids = {str(r.id) for r in getattr(member, "roles", ()) or ()}
    for condition in positive:
        if condition.get("kind") == "actor_has_role":
            actor_role_ids.add(str(condition["role_id"]))
    for condition in negated_leaves:
        # A negated has_role must stay false in the synthetic event
        # even if the dry-run invoker happens to hold that role.
        if condition.get("kind") == "actor_has_role":
            actor_role_ids.discard(str(condition.get("role_id")))
    values = {
        "user_id": str(member.id),
        "user_name": str(getattr(member, "display_name", "") or ""),
        "server_name": str(guild.name or ""),
        "role_id": role_id,
    }
    if channel is not None:
        values["channel_id"] = str(channel.id)
        values["channel_name"] = str(getattr(channel, "name", "") or "")
    if record.get("event_type") == "level_up":
        values["level"] = level_value
    # §4.4 dry-run parity: a synthetic ephemeral view built from the
    # rule's OWN literals (admin-authored), satisfying prefix/contains/
    # word/exact shapes where jointly possible; never persisted.
    _content_view = None
    _lits = [str(c.get("literal") or "") for c in positive
             if c.get("kind") in flow_core.CONTENT_CONDITION_KINDS
             and c.get("literal")]
    if _lits:
        _content_view = _lits[0] if len(_lits) == 1 else " ".join(_lits)
    # FLOW6-BURST dry-run parity: synthesize a threshold crossing
    # (prev = count-1, current = count) per burst condition; the
    # dispatcher still applies the feature gate/cooldown layers.
    _burst_counts = {}
    _burst_prev_counts = {}
    for _cond in positive:
        if (_cond or {}).get("kind") in flow_core.BURST_CONDITION_KINDS:
            _params = flow_core._burst_params(_cond)
            if _params is not None:
                _threshold, _window = _params
                _burst_prev_counts[_window] = _threshold - 1
                _burst_counts[_window] = _threshold
    # FLOW6 voice-time dry-run parity: synthesize cumulative totals
    # meeting each targeted threshold (max wins when several leaves
    # target the same total); the dispatcher still applies gates.
    _voice_minutes = None
    _stream_minutes = None
    for _cond in positive:
        if (_cond or {}).get("kind") == "voice_minutes_at_least":
            _mins = flow_core._coerce_int((_cond or {}).get("minutes"), 0)
            if _mins > 0:
                _voice_minutes = max(_voice_minutes or 0, _mins)
        elif (_cond or {}).get("kind") == "stream_minutes_at_least":
            _mins = flow_core._coerce_int((_cond or {}).get("minutes"), 0)
            if _mins > 0:
                _stream_minutes = max(_stream_minutes or 0, _mins)
    # FLOW22 dry-run parity: synthesize the snapshot fields meeting
    # each targeted core-kind threshold (max wins), falsify negated
    # leaves of the same kinds, and otherwise mirror live values
    # from ctx/guild/member when available (missing stays missing).
    _ctx_message = getattr(ctx, "message", None)
    _moment = flow_core._coerce_datetime(
        getattr(_ctx_message, "created_at", None)) or datetime.now(
            timezone.utc)
    _created = _member_created_at(member)
    _attachment_count = _message_attachment_count(_ctx_message)
    if _attachment_count is None:
        _attachment_count = 0 if record.get(
            "event_type") == "message_created" else None
    _content_length = (
        len(_content_view[:flow_core.CONTENT_EXAMINE_MAX_CHARS])
        if isinstance(_content_view, str) else (
            len(str(getattr(_ctx_message, "content", "") or "")
                [:flow_core.CONTENT_EXAMINE_MAX_CHARS])
            if _ctx_message is not None
            and record.get("event_type") == "message_created" else 0
            if record.get("event_type") == "message_created" else None))
    _event_hour_utc = _moment.hour
    _member_count_snap = _guild_member_count(guild)
    _actor_account_age_days = (
        int((_moment - _created).total_seconds() // 86400)
        if _created is not None else None)
    _positive_kinds = {c.get("kind") for c in positive}
    for _cond in positive:
        _kind = (_cond or {}).get("kind")
        if _kind == "content_has_attachment":
            _attachment_count = max(_attachment_count or 0, 1)
        elif _kind == "content_length_at_least":
            _need = flow_core._strict_int((_cond or {}).get("min_chars"))
            if _need is not None:
                _content_length = max(_content_length or 0, _need)
        elif _kind == "hour_in_window":
            _start = flow_core._strict_int((_cond or {}).get("start_hour"))
            if _start is not None:
                _event_hour_utc = _start
                _moment = _moment.replace(hour=_start, minute=0, second=0,
                                          microsecond=0)
        elif _kind == "member_count_at_least":
            _need = flow_core._strict_int((_cond or {}).get("min_count"))
            if _need is not None:
                _member_count_snap = max(_member_count_snap or 0, _need)
        elif _kind == "account_age_days_at_least":
            _need = flow_core._strict_int((_cond or {}).get("min_days"))
            if _need is not None:
                _actor_account_age_days = max(
                    _actor_account_age_days or 0, _need)
    for _cond in negated_leaves:
        _kind = (_cond or {}).get("kind")
        if _kind in _positive_kinds:
            continue
        if _kind == "content_has_attachment":
            _attachment_count = 0
        elif _kind == "content_length_at_least":
            _content_length = 0
        elif _kind == "hour_in_window":
            _end = flow_core._strict_int((_cond or {}).get("end_hour"))
            if _end is not None:
                _event_hour_utc = _end
                _moment = _moment.replace(hour=_end, minute=0, second=0,
                                          microsecond=0)
        elif _kind == "member_count_at_least":
            _member_count_snap = 0
        elif _kind == "account_age_days_at_least":
            _need = flow_core._strict_int((_cond or {}).get("min_days"))
            _actor_account_age_days = 0 if (_need or 0) > 0 else None
    return {
        "type": record.get("event_type"),
        "guild_id": str(guild.id),
        "actor_id": str(member.id),
        "actor_is_bot": bool(getattr(member, "bot", False)),
        "actor_role_ids": actor_role_ids,
        "channel_id": str(channel.id) if channel else None,
        "message_id": str(ctx.message.id) if getattr(ctx, "message", None) is not None else None,
        "level": level_value if record.get("event_type") == "level_up" else 0,
        "old_level": old_level if record.get("event_type") == "level_up" else 0,
        "trace_id": f"test:{record.get('id')}",
        "depth": 0,
        "origin": "user",
        "_content_match_view": _content_view,
        "_burst_counts": _burst_counts or None,
        "_burst_prev_counts": _burst_prev_counts or None,
        "voice_minutes": _voice_minutes,
        "stream_minutes": _stream_minutes,
        "attachment_count": _attachment_count,
        "content_length": _content_length,
        "event_hour_utc": _event_hour_utc,
        "event_timestamp": _moment.isoformat(),
        "guild_member_count": _member_count_snap,
        "actor_account_age_days": _actor_account_age_days,
        "actor_created_at": _created.isoformat() if _created else None,
        "values": values,
    }


def build_event(event_type, guild, member, channel=None, *, level=None, old_level=0,
                bot_initiated=False, duration_minutes=None, role_id=None,
                role_name=None, message=None, message_id=None,
                is_command_invocation=False, burst_counts=None,
                burst_prev_counts=None, event_time=None):
    """Build a core event dict from live objects for host listeners.

    Payload completeness contract (mirrors ``TEMPLATE_VAR_EVENTS``):
    ``{user}``/``{user.id}``/``{user.name}``/``{server.name}`` are
    populated for every Phase-1 event; ``{channel}`` only when a
    channel is passed (member_join passes none); ``{level}`` only when
    ``level`` is given (level_up emission); ``{duration}`` only when
    ``duration_minutes`` is given (voice_leave, catalog E3). ``role_id``
    /``role_name`` are accepted for completeness but the dispatcher
    never renders a payload-supplied role — ``{role}`` comes only from
    the rule's own configured role actions (allowlist policy).
    Absent keys render empty, never a fabricated ``0``.
    ``message``/``message_id`` populate ``message_id`` for add_reaction
    rules (Phase 2) and resolve the channel from the message when none
    is passed. FLOW22 snapshot fields are enriched from the live
    objects (see ``_enrich_corekind_context``); ``event_time`` pins
    the event moment when a host already has one.
    """
    resolved_message_id = None
    if message_id is not None:
        resolved_message_id = str(message_id)
    elif message is not None:
        resolved_message_id = str(getattr(message, "id", "") or "") or None
        if channel is None:
            channel = getattr(message, "channel", None)
    values = {
        "user_id": str(member.id) if member else None,
        "user_name": str(getattr(member, "display_name", "") or ""),
        "server_name": str(getattr(guild, "name", "") or ""),
    }
    if channel is not None:
        values["channel_id"] = str(channel.id)
        values["channel_name"] = str(getattr(channel, "name", "") or "")
    if level is not None:
        values["level"] = int(level or 0)
    if duration_minutes is not None:
        values["duration_minutes"] = max(0, int(duration_minutes or 0))
    if role_id:
        values["role_id"] = str(role_id)
    if role_name:
        values["role_name"] = str(role_name)
    # §4.4: ephemeral match view lives ONLY on the event dict (outside
    # ``values``), capped, and is dropped by handle_event. It is never a
    # template variable (§4.5: no {content} in TEMPLATE_VARS).
    content_view = None
    if event_type == "message_created" and message is not None:
        content_view = str(getattr(message, "content", "") or "")[
            :flow_core.CONTENT_EXAMINE_MAX_CHARS]
    event = {
        "type": event_type,
        "guild_id": str(guild.id),
        "actor_id": str(member.id) if member else None,
        "message_id": resolved_message_id,
        "actor_is_bot": bool(getattr(member, "bot", False)),
        "actor_role_ids": {str(r.id) for r in getattr(member, "roles", ()) or ()},
        "channel_id": str(channel.id) if channel else None,
        "level": int(level or 0),
        "old_level": int(old_level or 0),
        "trace_id": uuid.uuid4().hex,
        "depth": 0,
        # M-11: a flow-caused event on a *user* member (bot granted a
        # role to a user, bot timed a user out, ...) is flow-origin,
        # never "user" — the member's own bot flag must not mask it.
        "origin": ("flow" if bot_initiated
                   else "bot" if getattr(member, "bot", False) else "user"),
        "bot_initiated": bool(bot_initiated),
        "is_command_invocation": bool(is_command_invocation),
        "_content_match_view": content_view,
        "_burst_counts": burst_counts,
        "_burst_prev_counts": burst_prev_counts,
        "values": values,
    }
    return _enrich_corekind_context(
        event, guild, member, message, event_time=event_time,
        overwrite=True)


async def emit_flow_event(bot, event_type, guild, member, channel=None, **kwargs):
    """Emission entry point for host listeners. Never raises."""
    try:
        cog = bot.get_cog("Flows") if bot is not None else None
        if cog is None:
            return
        if event_type == "message_created":
            # §4.1 guards: guild-only, no bot authors, features
            # default-off (either content or burst may admit the event;
            # the dispatcher applies each feature gate per rule).
            if guild is None or member is None or getattr(member, "bot", False):
                return
            if not (flow_core.content_triggers_enabled()
                    or flow_core.burst_conditions_enabled()):
                return
        event = build_event(event_type, guild, member, channel, **kwargs)
        # Template role placeholder: the rule's configured role is
        # filled per action at render time by the dispatcher values;
        # hosts only know the actor, so enrich from the first grant.
        await cog.handle_event(event, guild, member, channel,
                               message=kwargs.get("message"))
    except Exception:
        log.exception("flows: emission failed for %s (host unaffected)", event_type)


def note_voice_stream_transition(bot, guild, member, streaming) -> None:
    """Stream on/off hook for Events/voice.py (FLOW6 v1). Never raises."""
    try:
        cog = bot.get_cog("Flows") if bot is not None else None
        guild_id = getattr(guild, "id", None)
        user_id = getattr(member, "id", None)
        if cog is None or guild_id is None or user_id is None:
            return
        note = getattr(cog, "note_voice_stream_transition", None)
        if note is not None:
            note(guild_id, user_id, bool(streaming))
    except Exception:
        log.exception("flows: voice-stream transition note failed (host unaffected)")


async def setup(bot):
    await bot.add_cog(Flows(bot))
