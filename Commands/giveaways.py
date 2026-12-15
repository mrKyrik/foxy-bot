from __future__ import annotations
"""
Commands/giveaways.py
---------------------
Server-scoped, background automated giveaway system.

Storage: Data/giveaways.json
(giveaway data stays in JSON - it is instant, ephemeral data)

Commands run both as slash (`/giveaway ...`) and prefix (`f.giveaway ...`);
the prefix form is kept for backward compatibility.
"""

from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.i18n import normalize_locale, plural, t
from discord.app_commands import locale_str
from core.embed import (
    bot_thumbnail,
    error_embed,
    panel_denial_text,
    standard_embed,
    success_embed,
    usage_embed,
)
import json
import logging
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.utils import giveaway_web_cancel_enabled, giveaway_web_reroll_enabled, giveaway_web_start_enabled, json_load, json_save, parse_duration

log = logging.getLogger(__name__)

DB_FILE = Path("Data/giveaways.json")
# Bot-mediated web cancel queue (FLOW_GIVEAWAY_WEB_CANCEL_ENABLED,
# default OFF): the web API writes one immutable file per cancel
# request under REQUESTS_DIR (req-<ts_ms>-<rand>.json, via same-dir
# temp write + os.replace) and this cog's loop drains them through
# _end_giveaway. The API never touches giveaways.json itself, so it
# cannot race this loop's whole-file load/save. Per-request files
# (rather than the old whole-file queue) remove the cross-process
# load->modify->save race: writers never overwrite each other and
# the drainer unlinks only the exact files it read. Record shape is
# unchanged: {guild_id, message_id, action, requested_by,
# requested_at} -- no new DB schema.
REQUESTS_DIR = Path("Data/giveaway_requests")
# Legacy whole-file queue from before the per-request hardening.
# The API no longer writes it; the drainer still reads whatever a
# pre-upgrade API queued there, processes it ahead of the
# per-request files, and removes the file once drained.
REQUESTS_FILE = Path("Data/giveaway_requests.json")

# Web start bounds, mirroring the Discord paths: the panel modal caps
# prize at 100 chars and slash winners_count is Range[1, 20]; the web
# duration is minutes (1..10080 = up to one week).
WEB_PRIZE_MAX_LEN = 100
WEB_WINNERS_MIN = 1
WEB_WINNERS_MAX = 20
WEB_DURATION_MINUTES_MIN = 1
WEB_DURATION_MINUTES_MAX = 10080

FOOTER = "Kumiho • Giveaway System"  # legacy default; localized via giveaway.footer


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fake DBs keep 'tr' (main rule)."""
    import inspect as _inspect

    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not _inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


async def _ctx_loc(ctx) -> str:
    interaction = getattr(ctx, "interaction", None)
    bot = getattr(ctx, "bot", None)
    if bot is None and interaction is not None:
        bot = getattr(interaction, "client", None)
    return await _resolve_loc(
        bot,
        user_id=getattr(getattr(ctx, "author", None), "id", None),
        guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        interaction=interaction,
    )


def _load() -> dict:
    data = json_load(DB_FILE)
    data.setdefault("active", [])
    data.setdefault("history", [])
    return data


def _load_web_cancel_request_items() -> list:
    """Snapshot the queue as ``(path, record)`` pairs, legacy first.

    Per-request files are immutable once the API's atomic rename
    lands them, so reading one can never observe a torn write;
    files that fail to parse (or parse to a non-dict) are returned
    as ``(path, None)``-style entries so the drainer unlinks them
    instead of letting one corrupt file poison every later tick.
    Temp files from in-flight API writes (``.tmp-*``) never match
    the ``req-*.json`` glob, so a half-written request is simply
    picked up by a later tick once renamed into place. Legacy
    whole-file entries carry ``path=None``.
    """
    items = []
    legacy = json_load(REQUESTS_FILE)
    legacy_requests = legacy.get("requests") if isinstance(legacy, dict) else None
    if isinstance(legacy_requests, list):
        items.extend((None, req) for req in legacy_requests)
    try:
        paths = sorted(REQUESTS_DIR.glob("req-*.json"))
    except OSError:
        paths = []
    for path in paths:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            log.warning("dropping unreadable giveaway request file %s: %s", path, e)
            items.append((path, None))
            continue
        items.append((path, record if isinstance(record, dict) else None))
    return items


def _load_web_cancel_requests() -> list:
    return [req for _path, req in _load_web_cancel_request_items()]


def _clear_drained_web_cancel_requests(paths, *, clear_legacy: bool, legacy_remaining=None) -> None:
    """Unlink exactly the per-request files this tick read.

    A request the API queues while this tick is ending giveaways
    lands as a *new* filename that was not in the snapshot, so it
    is never unlinked here and is drained by a later tick -- the
    whole-file overwrite that used to lose it is gone. The legacy
    file is removed only when this tick actually read entries
    from it; the API no longer writes it, so removing it cannot
    race a new append (a still-running pre-upgrade API process is
    the only writer that could, for one deploy window).
    """
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError as e:
            log.warning("could not unlink drained giveaway request %s: %s", path, e)
    if clear_legacy and legacy_remaining:
        # Entries for the other drainer (start vs cancel) survive:
        # rewrite the legacy file without the ones this tick handled.
        json_save(REQUESTS_FILE, {"requests": legacy_remaining})
    elif clear_legacy:
        try:
            REQUESTS_FILE.unlink(missing_ok=True)
        except OSError as e:
            log.warning("could not remove legacy giveaway request file %s: %s",
                        REQUESTS_FILE, e)


# ── Prize types (G6) ───────────────────────────────────────────────────────
# A giveaway prize is a text label; optionally it also pays each winner a
# coin or XP amount through the existing Economy/Leveling cog helpers.
# Legacy records have neither field and read back as ("text", 0).

PRIZE_TYPES = ("text", "coins", "xp")
PRIZE_AMOUNT_MAX = 10_000_000

_PRIZE_BONUS_RE = re.compile(
    r"^\s*(?:(coins?|xp)\s*[:=#]?\s*(\d+)|(\d+)\s*(coins?|xp))\s*$", re.IGNORECASE
)


def normalize_prize_type(value) -> str | None:
    """Return the canonical prize type, or None when the value is invalid."""
    if value is None:
        return "text"
    text = str(value).strip().lower()
    if text in ("", "text"):
        return "text"
    if text in ("coin", "coins"):
        return "coins"
    if text == "xp":
        return "xp"
    return None


def prize_spec(gw: dict) -> tuple[str, int]:
    """(prize_type, prize_amount) of a record; legacy records are text/0."""
    prize_type = normalize_prize_type(gw.get("prize_type")) or "text"
    try:
        amount = int(gw.get("prize_amount") or 0)
    except (TypeError, ValueError):
        amount = 0
    if prize_type == "text":
        amount = 0
    return prize_type, max(0, amount)


def past_winner_ids(gw: dict) -> set[int]:
    """Every user id that has already won this giveaway (draws + rerolls)."""
    ids = set()
    for key in ("winners", "paid_winners"):
        for uid in gw.get(key) or []:
            try:
                ids.add(int(uid))
            except (TypeError, ValueError):
                continue
    return ids


def reroll_pool(users, gw: dict) -> list:
    """Entrants eligible for a reroll: everyone except past winners.

    Order is the reaction order; a user who appears twice counts once.
    """
    excluded = past_winner_ids(gw)
    seen = set()
    pool = []
    for user in users:
        uid = getattr(user, "id", None)
        if uid is None or uid in excluded or uid in seen:
            continue
        seen.add(uid)
        pool.append(user)
    return pool


def parse_prize_bonus(text: str | None) -> tuple[str, int] | None:
    """Parse the panel bonus field: '', 'coins:500', 'xp:250', '500 coins'.

    Returns ("text", 0) for an empty field and None for invalid input
    (the caller re-opens the form with a polite error, like the
    duration field).
    """
    if not text or not text.strip():
        return ("text", 0)
    match = _PRIZE_BONUS_RE.match(text)
    if not match:
        return None
    kind = (match.group(1) or match.group(4) or "").lower()
    amount = int(match.group(2) or match.group(3))
    if amount <= 0 or amount > PRIZE_AMOUNT_MAX:
        return None
    return ("coins" if kind.startswith("coin") else "xp"), amount


def _prize_display(prize, prize_type: str, amount: int, loc: str) -> str:
    """User-facing prize label; legacy/text records render exactly as before."""
    if prize_type == "coins" and amount > 0:
        return f"{prize} ({t('giveaway.prize_bonus_coins', loc, amount=amount)})"
    if prize_type == "xp" and amount > 0:
        return f"{prize} ({t('giveaway.prize_bonus_xp', loc, amount=amount)})"
    return str(prize)


def _record_prize_display(gw: dict, loc: str) -> str:
    prize_type, amount = prize_spec(gw)
    return _prize_display(gw.get("prize", ""), prize_type, amount, loc)


async def _pay_one(bot, guild_id, prize_type: str, user_id: int, amount: int) -> bool:
    """Pay one winner through the owning cog, with a direct-SQL fallback.

    The cog path is the established one (Fun.trivia pays coins the same
    way); the fallback mirrors the cog SQL so a missing cog never
    silently drops a prize. Returns True only when the write landed.
    """
    try:
        get_cog = getattr(bot, "get_cog", None)
        if prize_type == "coins":
            cog = get_cog("Economy") if get_cog else None
            if cog is not None and hasattr(cog, "add_wallet"):
                await cog.add_wallet(guild_id, user_id, amount)
                return True
            db = getattr(bot, "db", None)
            if db is not None and hasattr(db, "execute"):
                await db.execute(
                    "INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)",
                    str(user_id), str(guild_id),
                )
                await db.execute(
                    "UPDATE economy SET wallet = wallet + ? WHERE user_id=? AND guild_id=?",
                    amount, str(user_id), str(guild_id),
                )
                return True
        elif prize_type == "xp":
            cog = get_cog("Leveling") if get_cog else None
            if cog is not None and hasattr(cog, "_apply_xp_delta"):
                await cog._apply_xp_delta(str(guild_id), str(user_id), amount)
                return True
            db = getattr(bot, "db", None)
            if db is not None and hasattr(db, "execute") and hasattr(db, "fetchone"):
                from Commands.leveling import compute_xp_after

                await db.execute(
                    "INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)",
                    str(user_id), str(guild_id),
                )
                profile = await db.fetchone(
                    "SELECT xp, level FROM levels WHERE user_id = ? AND guild_id = ?",
                    str(user_id), str(guild_id),
                )
                if profile:
                    new_xp, new_level = compute_xp_after(
                        profile["xp"], profile["level"], amount
                    )
                    await db.execute(
                        "UPDATE levels SET xp = ?, level = ? WHERE user_id = ? AND guild_id = ?",
                        new_xp, new_level, str(user_id), str(guild_id),
                    )
                    return True
    except Exception:
        log.exception(
            "giveaway prize payment failed (prize_type=%s, user_id=%s, amount=%s)",
            prize_type, user_id, amount,
        )
    return False


async def _pay_prize_once(bot, gw: dict, winner_ids) -> list[int]:
    """Pay the coin/XP prize to each winner at most once.

    Winners already present in the record's `paid_winners` list are
    skipped, so a repeated end/reroll attempt can never double-pay; a
    winner whose payment failed stays unpaid (and thus retryable by a
    later `_pay_prize_once` call naming them). The caller persists the
    record (`json_save`) after this returns. Returns the ids paid now.
    """
    prize_type, amount = prize_spec(gw)
    if prize_type == "text" or amount <= 0:
        return []
    paid = gw.setdefault("paid_winners", [])
    newly_paid = []
    for uid in winner_ids:
        uid = int(uid)
        if uid in paid:
            continue
        if await _pay_one(bot, gw.get("guild_id"), prize_type, uid, amount):
            paid.append(uid)
            newly_paid.append(uid)
        else:
            log.warning(
                "giveaway prize not paid (prize_type=%s, user_id=%s, amount=%s, message_id=%s)",
                prize_type, uid, amount, gw.get("message_id"),
            )
    return newly_paid


def _format_relative_ts(ts) -> str:
    """Turn an epoch into `discord.utils.format_dt(..., style="R")` output.

    (The installed discord.py version has no `utils.utcfromtimestamp`.)
    """
    return discord.utils.format_dt(
        datetime.fromtimestamp(ts, tz=timezone.utc), style="R"
    )


# ── Panel (UX-L) helpers ──────────────────────────────────────────────────
# Panel flow: button -> single modal (duration + prize) -> confirm -> run.
# The typed (`f.giveaway start <duration> <prize>`) path is kept; both use
# the same `_create_giveaway` helper.

_PANEL_DURATION_RE = re.compile(r"(?:\d+\s*[smhd]?\s*)+", re.IGNORECASE)
_PANEL_DURATION_TOKEN_RE = re.compile(r"(?P<value>\d+)\s*(?P<unit>[smhd]?)", re.IGNORECASE)


def parse_panel_duration(text: str | None) -> int | None:
    """Convert modal duration text to seconds; None when invalid.

    Unlike the typed path, the whole text must be consumed: "abc", "10x",
    "0m", "" are politely rejected (the user gets the modal again).
    No unit means minutes (same as `parse_duration`).
    """
    if not text or not text.strip():
        return None
    stripped = text.strip().lower()
    if not _PANEL_DURATION_RE.fullmatch(stripped):
        return None
    secs = sum(
        int(m.group("value")) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group("unit") or "m"]
        for m in _PANEL_DURATION_TOKEN_RE.finditer(stripped)
    )
    return secs if secs > 0 else None


def format_panel_duration(secs: int, locale: str = "tr") -> str:
    """Format seconds readably for the confirm embed (e.g. "1d 2h 30m")."""
    loc = normalize_locale(locale)
    units = (
        ("d", "h", "m", "s") if loc == "en" else ("g", "sa", "dk", "sn")
    )
    parts = []
    days, rem = divmod(int(secs), 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    if days:
        parts.append(f"{days}{units[0]}")
    if hours:
        parts.append(f"{hours}{units[1]}")
    if minutes:
        parts.append(f"{minutes}{units[2]}")
    if seconds:
        parts.append(f"{seconds}{units[3]}")
    return " ".join(parts) or f"0{units[3]}"


async def _panel_can_start(interaction: discord.Interaction) -> bool:
    """Re-check permission at every panel step (the `owner` gate of the typed path).

    Permission denial/DB error silently returns False - the caller shows a
    polite error; the panel flow never runs without permission.
    """
    if interaction.guild is None:
        return False
    try:
        return bool(
            await evaluate_kumiho_permissions(interaction, "giveaway", "owner")
        )
    except Exception:
        return False


def _created_at_of(gw: dict, now: float | None = None) -> float:
    """Best-effort creation timestamp (epoch) of a giveaway record.

    The `duration` edit value is a new TOTAL duration, so the new end is
    `created_at + new_secs`. Resolution order: the `created_at` stored at
    creation, then `end_time - duration_secs`, then the message snowflake
    time (legacy records written before `created_at` existed), and finally
    `now` when none of those is plausible.
    """
    if now is None:
        now = time.time()
    created = gw.get("created_at")
    if isinstance(created, (int, float)) and created > 0:
        return float(created)
    end_time = gw.get("end_time")
    duration_secs = gw.get("duration_secs")
    if (
        isinstance(end_time, (int, float))
        and isinstance(duration_secs, (int, float))
        and duration_secs > 0
    ):
        return float(end_time - duration_secs)
    message_id = gw.get("message_id")
    if isinstance(message_id, int) and message_id > 0:
        try:
            snowflake_ts = discord.utils.snowflake_time(message_id).timestamp()
        except Exception:
            snowflake_ts = None
        # A snowflake in the far past (tiny fake ids) or after the end time
        # cannot be this giveaway's creation moment; fall back to now.
        if (
            snowflake_ts
            and 0 < snowflake_ts <= now
            and isinstance(end_time, (int, float))
            and snowflake_ts <= end_time
            and now - snowflake_ts <= 366 * 86400
        ):
            return float(snowflake_ts)
    return float(now)


def _build_active_embed(bot, *, prize, winners_count, end_time, duration_secs, loc, host_mention=None, footer_text=None, prize_type="text", prize_amount=0):
    """Build the live giveaway announcement embed (create and edit paths).

    `duration_secs` is the giveaway's total duration; it is shown with the
    same whole-minutes rendering the create path has always used.
    For a coin/XP prize the amount rides on the prize label; text prizes
    render exactly as before.
    """
    prize_label = _prize_display(prize, prize_type, int(prize_amount or 0), loc)
    return standard_embed(
        title=t("giveaway.create_title", loc),
        description=t("giveaway.create_body", loc, prize=prize_label, ends=_format_relative_ts(end_time), count=int(winners_count)),
        color=discord.Color.green(),
        thumbnail_url=bot_thumbnail(bot),
        footer=footer_text if footer_text is not None else t("giveaway.footer", loc),
        fields=[
            (t("giveaway.field_duration", loc), t("giveaway.duration_mins", loc, mins=int(duration_secs) // 60), True),
            (t("giveaway.field_host", loc), host_mention if host_mention is not None else "—", True),
            (t("giveaway.field_prize", loc), prize_label, True),
        ],
    )


async def _create_giveaway(bot, channel, guild_id, author, secs, prize, winners_count=1, loc=None, prize_type="text", prize_amount=0):
    """Send the giveaway announcement, add the 🎉 reaction and write the record.

    Shared by the typed and panel paths; the record schema
    (`Data/giveaways.json` active entry) is identical on both paths.
    `created_at`/`duration_secs` anchor the total-duration semantics of
    `giveaway edit`. Returns: (message, end_time)
    """
    if loc is None:
        loc = await _resolve_loc(bot, guild_id=guild_id)
    created_at = time.time()
    end_time = created_at + secs
    embed = _build_active_embed(
        bot,
        prize=prize,
        winners_count=winners_count,
        end_time=end_time,
        duration_secs=secs,
        loc=loc,
        host_mention=author.mention,
        footer_text=t("giveaway.create_footer_host", loc, footer=t("giveaway.footer", loc), author=author),
        prize_type=normalize_prize_type(prize_type) or "text",
        prize_amount=int(prize_amount or 0),
    )
    msg = await channel.send(embed=embed)
    await msg.add_reaction("🎉")

    data = _load()
    data["active"].append(
        {
            "guild_id": guild_id,
            "channel_id": channel.id,
            "message_id": msg.id,
            "end_time": end_time,
            "prize": prize,
            "prize_type": normalize_prize_type(prize_type) or "text",
            "prize_amount": int(prize_amount or 0) if normalize_prize_type(prize_type) not in (None, "text") else 0,
            "winners_count": int(winners_count),
            "created_at": created_at,
            "duration_secs": int(secs),
        }
    )
    json_save(DB_FILE, data)
    return msg, end_time


class _WebRequestAuthor:
    """Stand-in host for a web-queued start (no Discord interaction here).

    ``_create_giveaway`` only reads ``author.mention`` (host field) and
    formats ``author`` into the footer text, so rendering that same
    mention for both keeps the announcement identical in shape to a
    Discord-started giveaway.
    """

    def __init__(self, user_id):
        self.id = user_id
        self.mention = f"<@{user_id}>" if user_id else "—"

    def __str__(self) -> str:
        return self.mention


class Giveaways(commands.Cog):
    category = "Genel Araçlar"
    category_emoji = "🎉"
    """
    State-of-the-art server-scoped background task-loop automated giveaways system.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Genel Araçlar"
        self.category_emoji = "🎉"
        self.bot = bot
        self.check_active_giveaways.start()


    def cog_unload(self) -> None:
        self.check_active_giveaways.cancel()

    @tasks.loop(seconds=10.0)
    async def check_active_giveaways(self) -> None:
        await self.bot.wait_until_ready()
        # Drain web START requests before _load(): _create_giveaway does
        # its own _load()/json_save of giveaways.json, so it must run
        # ahead of this tick's snapshot -- otherwise a later save of the
        # stale `data` below (expiry/cancel in the same tick) would
        # clobber the just-created record. Gate OFF = no-op.
        await self._drain_giveaway_web_start_requests()
        data = _load()
        # Drain web cancel requests first (gate OFF = no-op, queue
        # untouched). _end_giveaway is safe to call from this tick:
        # it is exactly what the expiry path below calls with the
        # same (gw, data), it appends the record to history in every
        # branch, and this loop persists data afterwards.
        web_ended = await self._drain_giveaway_web_cancel_requests(data)
        web_ended_ids = {id(gw) for gw in web_ended}
        active_list = data.get("active", [])
        if not active_list:
            # No active giveaways: a web reroll targets a HISTORY
            # record, so it must still drain (and persist) here.
            # Gate OFF = no-op returning [].
            web_rerolled = await self._drain_giveaway_web_reroll_requests(data)
            if web_rerolled:
                json_save(DB_FILE, data)
            return

        now = time.time()
        updated_active = []
        changed = bool(web_ended_ids)

        for gw in active_list:
            if id(gw) in web_ended_ids:
                continue
            if now >= gw["end_time"]:
                changed = True
                await self._end_giveaway(gw, data)
            else:
                updated_active.append(gw)

        # Drain web rerolls after expiry so a request queued for a
        # giveaway that ended this very tick still finds its record
        # in history below. Reroll mutates history winners /
        # paid_winners in this same snapshot; persist with the tick.
        web_rerolled = await self._drain_giveaway_web_reroll_requests(data)
        if web_rerolled:
            changed = True

        if changed:
            data["active"] = updated_active
            json_save(DB_FILE, data)

    async def _drain_giveaway_web_cancel_requests(self, data: dict) -> list:
        """End giveaways queued for cancel via the web panel.

        Returns the records ended this tick (already moved to
        ``data["history"]`` by ``_end_giveaway``); the caller removes
        them from ``active`` and persists, like the expiry path.
        Requests for unknown guild/message pairs are ignored and
        dropped, as are malformed entries, so one stale request
        cannot poison every later tick.
        """
        if not giveaway_web_cancel_enabled():
            return []
        items = _load_web_cancel_request_items()
        if not items:
            return []
        requests = [req for _path, req in items]
        ended = []
        seen_ids = set()
        for req in requests:
            if not isinstance(req, dict):
                continue
            if str(req.get("action") or "cancel") != "cancel":
                continue
            target = next(
                (
                    gw for gw in data.get("active", [])
                    if str(gw.get("guild_id")) == str(req.get("guild_id"))
                    and str(gw.get("message_id")) == str(req.get("message_id"))
                ),
                None,
            )
            if target is None or id(target) in seen_ids:
                continue
            seen_ids.add(id(target))
            await self._end_giveaway(target, data)
            ended.append(target)
        _clear_drained_web_cancel_requests(
            [
                path for path, req in items
                if path is not None
                and (not isinstance(req, dict)
                     or str(req.get("action") or "cancel") == "cancel")
            ],
            clear_legacy=any(path is None for path, _req in items),
            legacy_remaining=[
                req for path, req in items
                if path is None and isinstance(req, dict)
                and str(req.get("action") or "") in ("start", "reroll")
            ],
        )
        return ended

    async def _drain_giveaway_web_reroll_requests(self, data: dict) -> list:
        """Reroll giveaways queued for reroll via the web panel.

        Mirrors the cancel drain: same per-request snapshot family
        (``_load_web_cancel_request_items``), gate
        ``FLOW_GIVEAWAY_WEB_REROLL_ENABLED`` default OFF = no-op
        leaving the queue untouched. A reroll operates on an ENDED
        giveaway, so the target is matched in ``data["history"]``
        only -- and with a cross-guild guard: both ``guild_id`` and
        ``message_id`` must match the same record (the Discord
        command matches message_id alone). Requests for unknown,
        cross-guild, or still-active giveaways are ignored and
        dropped, as are malformed entries, so one stale request
        cannot poison every later tick. Duplicate requests for the
        same record in one tick drain once (a second queued file
        for the same target is a double-submit, not a second
        winner); a request queued again on a later tick rerolls
        again. Returns the history records rerolled this tick; the
        caller persists ``data``.
        """
        if not giveaway_web_reroll_enabled():
            return []
        items = _load_web_cancel_request_items()
        rerolls = [
            (path, req) for path, req in items
            if isinstance(req, dict) and str(req.get("action") or "") == "reroll"
        ]
        if not rerolls:
            return []
        rerolled = []
        seen_ids = set()
        for _path, req in rerolls:
            if not req.get("guild_id") or not req.get("message_id"):
                continue
            # Still-active giveaways are not rerollable (the Discord
            # command rejects them the same way).
            if any(
                str(gw.get("guild_id")) == str(req.get("guild_id"))
                and str(gw.get("message_id")) == str(req.get("message_id"))
                for gw in data.get("active", [])
            ):
                continue
            target = next(
                (
                    gw for gw in data.get("history", [])
                    if str(gw.get("guild_id")) == str(req.get("guild_id"))
                    and str(gw.get("message_id")) == str(req.get("message_id"))
                ),
                None,
            )
            if target is None or id(target) in seen_ids:
                continue
            seen_ids.add(id(target))
            try:
                done = await self._reroll_history_giveaway(target, data)
            except Exception:
                log.exception(
                    "web giveaway reroll failed (guild_id=%s, message_id=%s)",
                    req.get("guild_id"), req.get("message_id"),
                )
                continue
            if done:
                rerolled.append(target)
        _clear_drained_web_cancel_requests(
            [path for path, _req in rerolls if path is not None],
            clear_legacy=any(path is None for path, _req in rerolls),
            legacy_remaining=[
                req for path, req in items
                if path is None and isinstance(req, dict)
                and str(req.get("action") or "") != "reroll"
                and str(req.get("action") or "") in ("cancel", "start")
            ],
        )
        return rerolled

    async def _reroll_history_giveaway(self, target: dict, data: dict) -> bool:
        """Draw a new winner for one ENDED giveaway (web tick path).

        Tick-safe extraction of the core of ``giveaway_reroll``: it
        needs no command context -- the guild is resolved from the
        record (never from a request-supplied channel), the
        announcement message and its 🎉 reaction are fetched like
        ``_end_giveaway`` does, the winner is drawn from
        ``reroll_pool`` (past winners excluded, so a repeat can
        never re-pay the same user; ``_pay_prize_once`` additionally
        guards coin/XP payment via ``paid_winners``), appended to
        ``winners``, paid once, and announced with ``reroll_msg``.
        The caller persists ``data``. Returns False (no mutation)
        when the guild/channel/message/reaction is unreachable or
        the entrant pool is exhausted.
        """
        guild_id = target.get("guild_id")
        get_guild = getattr(self.bot, "get_guild", None)
        guild = get_guild(guild_id) if get_guild else None
        if guild is None:
            log.warning(
                "dropping web giveaway reroll for unknown guild_id=%s "
                "(message_id=%s)", guild_id, target.get("message_id"))
            return False
        get_channel = getattr(guild, "get_channel", None)
        channel = get_channel(target.get("channel_id")) if get_channel else None
        if channel is None:
            log.warning(
                "dropping web giveaway reroll for unknown channel_id=%s "
                "(message_id=%s)", target.get("channel_id"),
                target.get("message_id"))
            return False
        try:
            msg = await channel.fetch_message(target["message_id"])
        except Exception:
            log.warning(
                "dropping web giveaway reroll: message could not be "
                "fetched (message_id=%s)", target.get("message_id"))
            return False
        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        if not reaction:
            return False
        users = [u async for u in reaction.users() if not u.bot]
        pool = reroll_pool(users, target)
        if not pool:
            return False
        loc = await _resolve_loc(self.bot, guild_id=guild_id)
        new_winner = random.choice(pool)
        prize_display = _record_prize_display(target, loc)
        target.setdefault("winners", []).append(new_winner.id)
        # A coin/XP prize pays the reroll winner once, like the draw.
        await _pay_prize_once(self.bot, target, [new_winner.id])
        try:
            await channel.send(
                t("giveaway.reroll_msg", loc, prize=prize_display,
                  winner=new_winner.mention)
            )
        except Exception:
            # The winner was drawn (and paid once); the caller still
            # persists the record -- a failed announcement must not
            # lose or double-pay the new winner.
            log.exception(
                "web giveaway reroll announcement failed (message_id=%s)",
                target.get("message_id"))
        return True

    async def _drain_giveaway_web_start_requests(self) -> list:
        """Create giveaways queued for start via the web panel.

        Runs at the very top of the tick, before the tick's ``_load()``:
        ``_create_giveaway`` sends the announcement, seeds the 🎉
        reaction and persists its own record (own ``_load``/``json_save``),
        so draining first means the tick snapshot below already includes
        the new entry and a same-tick expiry/cancel save cannot clobber
        it. Only ``author.mention`` is needed from a host, resolved here
        from the requester id (guild member/user when cached, else a
        mention stand-in). Malformed requests and unresolvable
        guild/channel targets are logged and dropped so one stale
        request cannot poison every later tick; cancel requests in the
        same queue are left for the cancel drain.
        """
        if not giveaway_web_start_enabled():
            return []
        items = _load_web_cancel_request_items()
        starts = [
            (path, req) for path, req in items
            if isinstance(req, dict) and str(req.get("action") or "") == "start"
        ]
        if not starts:
            return []
        created = []
        for _path, req in starts:
            try:
                created_req = await self._start_one_web_giveaway(req)
            except Exception:
                log.exception(
                    "web giveaway start failed (guild_id=%s, channel_id=%s)",
                    req.get("guild_id"), req.get("channel_id"),
                )
                created_req = None
            if created_req is not None:
                created.append(created_req)
        _clear_drained_web_cancel_requests(
            [path for path, _req in starts if path is not None],
            clear_legacy=any(path is None for path, _req in starts),
            legacy_remaining=[
                req for path, req in items
                if path is None and isinstance(req, dict)
                and str(req.get("action") or "") != "start"
            ],
        )
        return created

    async def _start_one_web_giveaway(self, req: dict):
        """Validate one web start request and call ``_create_giveaway``.

        Returns the sent message on success, ``None`` when the request
        is malformed or its guild/channel cannot be resolved (the
        caller still drops it from the queue).
        """

        def _int_or_none(value):
            if isinstance(value, bool):
                return None
            if isinstance(value, int):
                return value
            if isinstance(value, str):
                try:
                    return int(value.strip())
                except ValueError:
                    return None
            return None

        guild_id = _int_or_none(req.get("guild_id"))
        channel_id = _int_or_none(req.get("channel_id"))
        prize = str(req.get("prize") or "").strip()
        winners_count = _int_or_none(
            req.get("winners_count", req.get("winners", 1)))
        duration_minutes = _int_or_none(req.get("duration_minutes"))
        if (
            not guild_id or guild_id <= 0
            or not channel_id or channel_id <= 0
            or not (1 <= len(prize) <= WEB_PRIZE_MAX_LEN)
            or winners_count is None
            or not (WEB_WINNERS_MIN <= winners_count <= WEB_WINNERS_MAX)
            or duration_minutes is None
            or not (WEB_DURATION_MINUTES_MIN <= duration_minutes <= WEB_DURATION_MINUTES_MAX)
        ):
            log.warning("dropping malformed web giveaway start request: %r", req)
            return None

        get_guild = getattr(self.bot, "get_guild", None)
        guild = get_guild(guild_id) if get_guild else None
        if guild is None:
            log.warning(
                "dropping web giveaway start for unknown guild_id=%s", guild_id)
            return None

        channel = None
        get_channel = getattr(guild, "get_channel", None)
        if get_channel is not None:
            channel = get_channel(channel_id)
        if channel is None:
            fetch_channel = getattr(self.bot, "fetch_channel", None)
            if fetch_channel is not None:
                try:
                    channel = await fetch_channel(channel_id)
                except Exception:
                    channel = None
            # A fetched channel from another guild must never be posted to.
            chan_guild = getattr(channel, "guild", None) if channel else None
            if chan_guild is not None and getattr(chan_guild, "id", None) != guild_id:
                channel = None
        if channel is None or not hasattr(channel, "send"):
            log.warning(
                "dropping web giveaway start for unknown channel_id=%s in guild_id=%s",
                channel_id, guild_id,
            )
            return None

        author = _WebRequestAuthor(_int_or_none(req.get("requested_by")))
        get_member = getattr(guild, "get_member", None)
        if get_member is not None and author.id:
            member = get_member(author.id)
            if member is not None and hasattr(member, "mention"):
                author = member
        if author.id and isinstance(author, _WebRequestAuthor):
            get_user = getattr(self.bot, "get_user", None)
            user = get_user(author.id) if get_user else None
            if user is not None and hasattr(user, "mention"):
                author = user

        msg, _end_time = await _create_giveaway(
            self.bot,
            channel,
            guild_id,
            author,
            duration_minutes * 60,
            prize,
            winners_count,
        )
        return msg


    async def _end_giveaway(self, gw: dict, data: dict):
        """End one giveaway and move its record to history.

        Returns ``"announcement_missing"`` when the announcement message
        could not be reached (guild/channel gone, message deleted, or the
        fetch failed) so callers do not claim a winner was announced; the
        record still moves to history either way. Returns ``None`` when
        the announcement was reached and handled (winner or no-entry).
        """
        loc = await _resolve_loc(self.bot, guild_id=gw.get("guild_id"))
        footer = t("giveaway.footer", loc)
        guild = self.bot.get_guild(gw["guild_id"])
        if not guild:
            data["history"].append(gw)
            return "announcement_missing"
        channel = guild.get_channel(gw["channel_id"])
        if not channel:
            data["history"].append(gw)
            return "announcement_missing"
        try:
            msg = await channel.fetch_message(gw["message_id"])
        except discord.NotFound:
            data["history"].append(gw)
            return "announcement_missing"
        except Exception:
            log.exception(
                "_end_giveaway: giveaway message could not be fetched, "
                "moving record to history (message_id=%s, prize=%r)",
                gw.get("message_id"),
                gw.get("prize"),
            )
            data["history"].append(gw)
            return "announcement_missing"

        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        prize_display = _record_prize_display(gw, loc)
        no_entry_embed = standard_embed(
            title=t("giveaway.ended_title", loc),
            description=t("giveaway.ended_no_entry_body", loc, prize=prize_display),
            color=discord.Color.red(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=footer,
        )

        if not reaction:
            await msg.edit(embed=no_entry_embed)
            await channel.send(t("giveaway.ended_no_entry_msg", loc, prize=prize_display))
            data["history"].append(gw)
            return

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            await msg.edit(embed=no_entry_embed)
            await channel.send(t("giveaway.ended_no_entry_msg", loc, prize=prize_display))
            data["history"].append(gw)
            return

        winners_count = gw.get("winners_count", 1)
        winners = random.sample(users, min(len(users), winners_count))
        mentions = ", ".join(w.mention for w in winners)

        embed_ended = standard_embed(
            title=t("giveaway.ended_title", loc),
            description=t("giveaway.ended_body", loc, prize=prize_display, winners=mentions),
            color=discord.Color.green(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=footer,
            fields=[(t("giveaway.field_entrants", loc), str(len(users)), True)],
        )
        await msg.edit(embed=embed_ended)
        await channel.send(
            t("giveaway.ended_win_msg", loc, winners=mentions, prize=prize_display)
        )
        gw["winners"] = [w.id for w in winners]
        # Coin/XP prizes are paid once per winner (idempotent via
        # paid_winners); the caller persists the record afterwards.
        await _pay_prize_once(self.bot, gw, gw["winners"])
        data["history"].append(gw)

    # ── Commands ─────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="giveaway",
        aliases=["gway", "cekilis"],
        invoke_without_command=True,
        description="Starts and manages giveaways",
    )
    async def giveaway_group(self, ctx: commands.Context) -> None:
        """Opens the giveaway system setup menu.

Viewing is open to everyone; starting, editing, ending or rerolling a
giveaway requires administrator permission or a role granted with
`{prefix}permission add giveaway <role>`. That command permission is
separate from the web-panel `panel-permission` grant, which only
controls dashboard access.

**Usage:** `{prefix}giveaway` • `/giveaway`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        # Read-only group view (P-R7-4): the bare group is visible to
        # everyone, but only managers get the action panel. Mutating
        # leaves keep their own owner gates and every panel button
        # re-checks permission, so non-managers cannot act from here.
        try:
            can_manage = bool(
                await evaluate_kumiho_permissions(ctx, "giveaway", "owner")
            )
        except Exception:
            can_manage = False
        embed = standard_embed(
            title=t("giveaway.group_title", loc),
            description=t("giveaway.group_body", loc)
            if can_manage
            else t("giveaway.group_readonly_body", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("giveaway.footer", loc),
            fields=[
                (t("giveaway.field_start_cmd", loc), "`/giveaway start` • `f.giveaway start`", True),
                (t("giveaway.field_edit_cmd", loc), "`/giveaway edit`", True),
                (t("giveaway.field_early_end", loc), "`/giveaway end`", True),
                (t("giveaway.field_reroll", loc), "`/giveaway reroll`", True),
                (t("giveaway.field_active_list", loc), "`/giveaway list`", True),
            ],
        )
        if not can_manage:
            return await ctx.send(embed=embed)
        from Commands.administration.setup import GiveawaySetupView
        # Panel button + the existing setup view's items (channel setup kept).
        view = GiveawayStartPanelView(
            self.bot, owner_id=ctx.author.id, channel=ctx.channel, locale=loc
        )
        for item in GiveawaySetupView(self.bot, loc=loc).children:
            view.add_item(item)
        await ctx.send(embed=embed, view=view)

    @giveaway_group.command(
        name="start",
        description="Starts a new giveaway in the current channel",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        duration=locale_str("giveaway.param_duration"),
        prize=locale_str("giveaway.param_prize"),
        winners_count=locale_str("giveaway.param_winners"),
        prize_type=locale_str("giveaway.param_prize_type"),
        prize_amount=locale_str("giveaway.param_prize_amount"),
    )
    @app_commands.choices(
        prize_type=[
            app_commands.Choice(name=locale_str("giveaway.prize_type_text"), value="text"),
            app_commands.Choice(name=locale_str("giveaway.prize_type_coins"), value="coins"),
            app_commands.Choice(name=locale_str("giveaway.prize_type_xp"), value="xp"),
        ]
    )
    async def giveaway_start(
        self,
        ctx: commands.Context,
        duration: str = None,
        *,
        prize: str = None,
        winners_count: app_commands.Range[int, 1, 20] = 1,
        prize_type: str = "text",
        prize_amount: app_commands.Range[int, 0, 10000000] = 0,
    ) -> None:
        """Starts a giveaway in the current channel.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


**Usage:** `{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>` • `/giveaway start duration:<1h> prize:<Prize> prize_type:<coins> prize_amount:<500>`

With `prize_type` set to `coins` or `xp` (and a positive
`prize_amount`), every winner is also paid that amount once when the
draw ends (and a reroll winner is paid once too); the default is a
text-only prize. The panel form accepts the same bonus as optional
`coins:500` / `xp:250` text.
"""
        thumb = bot_thumbnail(ctx.bot)
        if not duration or not prize:
            # No-arg usage: no-typing panel (button -> modal -> confirm).
            # The typed alternative stays in the embed text.
            await ctx.defer(ephemeral=True)
            loc = await _ctx_loc(ctx)
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.start_usage_line", loc, prefix=ctx.prefix),
                    description=t("giveaway.start_noargs_body", loc),
                    thumbnail_url=thumb,
                    locale=loc,
                ),
                view=GiveawayStartPanelView(
                    self.bot, owner_id=ctx.author.id, channel=ctx.channel, locale=loc
                ),
            )

        secs = parse_duration(duration)
        if secs <= 0:
            await ctx.defer(ephemeral=True)
            loc = await _ctx_loc(ctx)
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.invalid_duration_title", loc),
                    t("giveaway.invalid_duration_body", loc),
                    thumbnail_url=thumb,
                )
            )

        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        norm_prize_type = normalize_prize_type(prize_type)
        if norm_prize_type is None:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.prize_type_invalid_title", loc),
                    t("giveaway.prize_type_invalid_body", loc),
                    thumbnail_url=thumb,
                )
            )
        if norm_prize_type != "text" and not (0 < int(prize_amount or 0) <= PRIZE_AMOUNT_MAX):
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.prize_amount_invalid_title", loc),
                    t("giveaway.prize_amount_invalid_body", loc),
                    thumbnail_url=thumb,
                )
            )
        if norm_prize_type == "text":
            prize_amount = 0
        msg, end_time = await _create_giveaway(
            ctx.bot, ctx.channel, ctx.guild.id, ctx.author, secs, prize, winners_count, loc=loc,
            prize_type=norm_prize_type, prize_amount=prize_amount,
        )
        end_time_dt = _format_relative_ts(end_time)
        prize_display = _prize_display(prize, norm_prize_type, int(prize_amount or 0), loc)

        # Clean up the command message on the prefix path (no-op on slash).
        if ctx.interaction is None:
            try:
                await ctx.message.delete()
            except Exception:
                pass

        await ctx.send(
            embed=success_embed(
                t("giveaway.started_title", loc),
                t("giveaway.started_body", loc, prize=prize_display, ends=end_time_dt),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[
                    (t("giveaway.field_channel", loc), ctx.channel.mention, True),
                    (t("giveaway.field_message_id", loc), f"`{msg.id}`", True),
                    (t("giveaway.field_winner_singular", loc), str(int(winners_count)), True),
                ],
            )
        )

    @giveaway_group.command(
        name="end",
        description="Ends an active giveaway early",
    )
    @kumiho_check("owner")
    @app_commands.describe(message_id=locale_str("giveaway.param_message_id_end"))
    async def giveaway_end(
        self, ctx: commands.Context, message_id: int
    ) -> None:
        """Ends an active giveaway early.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.end_usage_line", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        data = _load()
        target = next(
            (gw for gw in data["active"] if gw["message_id"] == message_id), None
        )

        if not target:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.end_not_found_title", loc),
                    t("giveaway.end_not_found_body", loc, message_id=message_id),
                    thumbnail_url=thumb,
                )
            )

        target["end_time"] = time.time()
        outcome = await self._end_giveaway(target, data)
        data["active"].remove(target)
        json_save(DB_FILE, data)
        if outcome == "announcement_missing":
            # Honest confirmation: the announcement could not be reached
            # (deleted?), so no winner was announced; the record is in
            # history either way.
            return await ctx.send(
                embed=standard_embed(
                    t("giveaway.end_announcement_missing_title", loc),
                    t("giveaway.end_announcement_missing_body", loc, message_id=message_id),
                    discord.Color.orange(),
                    thumbnail_url=thumb,
                    footer=t("giveaway.footer", loc),
                    fields=[(t("giveaway.field_prize", loc), target.get("prize", "—"), True)],
                )
            )
        await ctx.send(
            embed=success_embed(
                t("giveaway.end_done_title", loc),
                t("giveaway.end_done_body", loc, message_id=message_id),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[(t("giveaway.field_prize", loc), target.get("prize", "—"), True)],
            )
        )

    @giveaway_group.command(
        name="edit",
        description="Edits an active giveaway's prize, duration or winner count",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        message_id=locale_str("giveaway.param_message_id_edit"),
        duration=locale_str("giveaway.param_duration"),
        winners_count=locale_str("giveaway.param_winners"),
        prize=locale_str("giveaway.param_prize"),
        prize_type=locale_str("giveaway.param_prize_type"),
        prize_amount=locale_str("giveaway.param_prize_amount"),
    )
    @app_commands.choices(
        prize_type=[
            app_commands.Choice(name=locale_str("giveaway.prize_type_text"), value="text"),
            app_commands.Choice(name=locale_str("giveaway.prize_type_coins"), value="coins"),
            app_commands.Choice(name=locale_str("giveaway.prize_type_xp"), value="xp"),
        ]
    )
    async def giveaway_edit(
        self,
        ctx: commands.Context,
        message_id: int,
        duration: str | None = None,
        winners_count: int | None = None,
        prize_type: str | None = None,
        prize_amount: int | None = None,
        *,
        prize: str | None = None,
    ) -> None:
        """Edits an active giveaway before it ends.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`. At least one of duration,
winners_count or prize must be given. `duration` is the new TOTAL
duration measured from when the giveaway was created, not from now;
if that total has already elapsed the edit is rejected and nothing
changes. A finished giveaway cannot be edited.

**Usage:** `{prefix}giveaway edit <message_id> [duration] [winners_count] [prize]` • `/giveaway edit message_id:<id> duration:<1h> prize:<Prize>`
"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)

        def _error(title_key, body_key, **fmt):
            return ctx.send(
                embed=error_embed(
                    t(title_key, loc),
                    t(body_key, loc, **fmt),
                    thumbnail_url=thumb,
                )
            )

        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.edit_usage_line", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )
        if duration is None and winners_count is None and prize is None and prize_type is None and prize_amount is None:
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.edit_usage_line", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        # Validate every provided field before touching anything else, so a
        # rejected edit is atomic (record and announcement stay unchanged).
        new_prize = None
        if prize is not None:
            new_prize = prize.strip()
            if not new_prize:
                return await _error("giveaway.edit_empty_prize_title", "giveaway.edit_empty_prize_body")
        new_prize_type = None
        if prize_type is not None:
            new_prize_type = normalize_prize_type(prize_type)
            if new_prize_type is None:
                return await _error("giveaway.prize_type_invalid_title", "giveaway.prize_type_invalid_body")
        new_prize_amount = None
        if prize_amount is not None:
            new_prize_amount = int(prize_amount)
            if not (0 <= new_prize_amount <= PRIZE_AMOUNT_MAX):
                return await _error("giveaway.prize_amount_invalid_title", "giveaway.prize_amount_invalid_body")
        if winners_count is not None and not (1 <= int(winners_count) <= 20):
            return await _error("giveaway.edit_invalid_winners_title", "giveaway.edit_invalid_winners_body")
        new_total_secs = None
        if duration is not None:
            new_total_secs = parse_duration(duration)
            if new_total_secs <= 0:
                return await ctx.send(
                    embed=error_embed(
                        t("giveaway.invalid_duration_title", loc),
                        t("giveaway.invalid_duration_body", loc),
                        thumbnail_url=thumb,
                    )
                )

        data = _load()
        now = time.time()
        guild_id = ctx.guild.id if ctx.guild is not None else None
        target = next(
            (
                gw
                for gw in data["active"]
                if gw["message_id"] == message_id and gw.get("guild_id") == guild_id
            ),
            None,
        )
        if target is None:
            in_history = any(
                gw["message_id"] == message_id and gw.get("guild_id") == guild_id
                for gw in data["history"]
            )
            if in_history:
                return await _error("giveaway.edit_finished_title", "giveaway.edit_finished_body")
            return await _error(
                "giveaway.edit_not_found_title",
                "giveaway.edit_not_found_body",
                message_id=message_id,
            )
        # An active record whose end time has passed is finished in effect,
        # even if the 10-second loop has not swept it into history yet.
        if now >= target["end_time"]:
            return await _error("giveaway.edit_finished_title", "giveaway.edit_finished_body")

        created_at = _created_at_of(target, now)
        if new_total_secs is not None:
            new_end_time = created_at + new_total_secs
            if new_end_time <= now:
                # Pinned behaviour: reject instead of ending immediately.
                return await _error(
                    "giveaway.edit_past_duration_title", "giveaway.edit_past_duration_body"
                )
            total_secs = new_total_secs
        else:
            new_end_time = target["end_time"]
            total_secs = new_end_time - created_at
        final_prize = new_prize if new_prize is not None else target["prize"]
        final_winners = (
            int(winners_count) if winners_count is not None else int(target.get("winners_count", 1))
        )
        current_type, current_amount = prize_spec(target)
        final_prize_type = new_prize_type if new_prize_type is not None else current_type
        final_prize_amount = new_prize_amount if new_prize_amount is not None else current_amount
        if final_prize_type == "text":
            final_prize_amount = 0
        elif final_prize_amount <= 0:
            return await _error("giveaway.prize_amount_invalid_title", "giveaway.prize_amount_invalid_body")
        final_prize_display = _prize_display(final_prize, final_prize_type, final_prize_amount, loc)

        channel = ctx.guild.get_channel(target["channel_id"]) if ctx.guild is not None else None
        if not channel:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.channel_not_found_title", loc),
                    t("giveaway.channel_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )
        try:
            msg = await channel.fetch_message(target["message_id"])
        except Exception:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.message_not_found_title", loc),
                    t("giveaway.message_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        # Re-render the announcement with the new values, preserving the
        # host footer (and the host mention inside it) from the old embed.
        existing = msg.embeds[0] if getattr(msg, "embeds", None) else None
        footer_text = None
        host_mention = None
        if existing is not None:
            if getattr(existing, "footer", None) is not None and existing.footer.text:
                footer_text = existing.footer.text
            haystacks = [footer_text or ""]
            for field in getattr(existing, "fields", []) or []:
                haystacks.append(str(getattr(field, "value", "") or ""))
            match = re.search(r"<@\d+>", " ".join(haystacks))
            if match:
                host_mention = match.group(0)
        embed = _build_active_embed(
            self.bot,
            prize=final_prize,
            winners_count=final_winners,
            end_time=new_end_time,
            duration_secs=int(total_secs),
            loc=loc,
            host_mention=host_mention,
            footer_text=footer_text,
            prize_type=final_prize_type,
            prize_amount=final_prize_amount,
        )
        # There is no per-giveaway timer task to rebuild: the 10-second loop
        # re-reads `end_time` from the record, so persisting the new end
        # time below is what reschedules the finish.
        try:
            await msg.edit(embed=embed)
        except Exception:
            log.exception(
                "giveaway edit: announcement could not be updated (message_id=%s)",
                message_id,
            )
            return await _error("giveaway.edit_failed_title", "giveaway.edit_failed_body")

        target["prize"] = final_prize
        target["prize_type"] = final_prize_type
        target["prize_amount"] = final_prize_amount
        target["winners_count"] = final_winners
        target["end_time"] = new_end_time
        target["created_at"] = created_at
        if new_total_secs is not None:
            target["duration_secs"] = int(new_total_secs)
        json_save(DB_FILE, data)

        await ctx.send(
            embed=success_embed(
                t("giveaway.edit_done_title", loc),
                t(
                    "giveaway.edit_done_body",
                    loc,
                    message_id=message_id,
                    prize=final_prize_display,
                    ends=_format_relative_ts(new_end_time),
                    count=final_winners,
                ),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[
                    (t("giveaway.field_prize", loc), final_prize_display, True),
                    (t("giveaway.field_winner_singular", loc), str(final_winners), True),
                    (t("giveaway.field_channel", loc), channel.mention, True),
                ],
            )
        )

    @giveaway_group.command(
        name="reroll",
        description="Picks a new winner for a finished giveaway",
    )
    @kumiho_check("owner")
    @app_commands.describe(message_id=locale_str("giveaway.param_message_id_reroll"))
    async def giveaway_reroll(
        self, ctx: commands.Context, message_id: int = None
    ) -> None:
        """Picks a new winner for a finished giveaway.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


**Usage:** `{prefix}giveaway reroll <message_id>` • `/giveaway reroll message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.reroll_usage_line", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        data = _load()
        # Check still active
        if any(gw["message_id"] == message_id for gw in data["active"]):
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reroll_still_active_title", loc),
                    t("giveaway.reroll_still_active_body", loc),
                    thumbnail_url=thumb,
                )
            )

        target = next(
            (gw for gw in data["history"] if gw["message_id"] == message_id), None
        )
        if not target:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reroll_not_found_title", loc),
                    t("giveaway.reroll_not_found_body", loc, message_id=message_id),
                    thumbnail_url=thumb,
                )
            )

        channel = ctx.guild.get_channel(target["channel_id"])
        if not channel:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.channel_not_found_title", loc),
                    t("giveaway.channel_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        try:
            msg = await channel.fetch_message(target["message_id"])
        except Exception:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.message_not_found_title", loc),
                    t("giveaway.message_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        if not reaction:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reaction_not_found_title", loc),
                    t("giveaway.reaction_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.no_entrants_title", loc),
                    t("giveaway.no_entrants_body", loc),
                    thumbnail_url=thumb,
                )
            )

        # Reroll never re-picks a past winner: the pool is every entrant
        # except the ids already recorded as winners (draw + earlier
        # rerolls). When nobody is left, say so instead of repeating one.
        pool = reroll_pool(users, target)
        if not pool:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reroll_pool_empty_title", loc),
                    t("giveaway.reroll_pool_empty_body", loc, message_id=message_id),
                    thumbnail_url=thumb,
                )
            )

        new_winner = random.choice(pool)
        prize_display = _record_prize_display(target, loc)
        target.setdefault("winners", []).append(new_winner.id)
        # A coin/XP prize pays the reroll winner once, like the draw.
        await _pay_prize_once(self.bot, target, [new_winner.id])
        json_save(DB_FILE, data)
        await channel.send(
            t("giveaway.reroll_msg", loc, prize=prize_display, winner=new_winner.mention)
        )
        await ctx.send(
            embed=success_embed(
                t("giveaway.reroll_done_title", loc),
                t("giveaway.reroll_done_body", loc, prize=prize_display, winner=new_winner.mention),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[
                    (t("giveaway.field_prize", loc), prize_display, True),
                    (t("giveaway.field_winner_singular", loc), new_winner.mention, True),
                    (t("giveaway.field_channel", loc), channel.mention, True),
                ],
            )
        )

    @giveaway_group.command(
        name="list",
        description="Lists the active giveaways on this server",
    )
    async def giveaway_list(self, ctx: commands.Context) -> None:
        """Lists the active giveaways on this server.

**Usage:** `{prefix}giveaway list` • `/giveaway list`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)
        data = _load()
        guild_active = [
            gw for gw in data["active"] if gw["guild_id"] == ctx.guild.id
        ]

        if not guild_active:
            return await ctx.send(
                embed=standard_embed(
                    t("giveaway.list_none_title", loc),
                    t("giveaway.list_none_body", loc),
                    discord.Color.orange(),
                    thumbnail_url=thumb,
                    footer=t("giveaway.footer", loc),
                    fields=[(t("giveaway.field_new_giveaway", loc), "`/giveaway start`", False)],
                )
            )

        fields = []
        for idx, gw in enumerate(guild_active, 1):
            chan = ctx.guild.get_channel(gw["channel_id"])
            chan_mention = chan.mention if chan else f"ID: {gw['channel_id']}"
            time_dt = _format_relative_ts(gw["end_time"])
            fields.append((
                f"#{idx} • {gw['prize']}",
                t("giveaway.list_entry_body", loc, channel=chan_mention, ends=time_dt, message_id=gw['message_id'], count=gw.get('winners_count', 1)),
                False,
            ))

        await ctx.send(
            embed=standard_embed(
                t("giveaway.list_title", loc),
                plural("giveaway.list_count", len(guild_active), loc),
                discord.Color.green(),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=fields[:25],
            )
        )

    @commands.command(name="giveawaypanel", aliases=["cekilispanel"])
    @kumiho_check("owner")
    async def giveaway_panel(self, ctx: commands.Context) -> None:
        """Opens the giveaway start panel (button -> form -> confirm).

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


**Usage:** `{prefix}giveawaypanel`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        embed = standard_embed(
            title=t("giveaway.panel_title_cmd", loc),
            description=t("giveaway.panel_body_cmd", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("giveaway.footer", loc),
            fields=[(t("giveaway.field_channel", loc), ctx.channel.mention, True)],
        )
        await ctx.send(
            embed=embed,
            view=GiveawayStartPanelView(
                self.bot, owner_id=ctx.author.id, channel=ctx.channel, locale=loc
            ),
        )


# ---------------------------------------------------------------------------
# Panel flow (UX-L): button -> modal (duration + prize in one form) -> confirm
# ---------------------------------------------------------------------------
# Permission is checked in two layers at every step: (1) non-owners are
# rejected by `interaction_check`, (2) every handler re-evaluates the
# command's `owner` gate via `_panel_can_start` (role/command-disabled
# settings may have changed). On modal-opening buttons the first response
# must be `send_modal` (Discord rule); in all other handlers the first
# line is `defer(ephemeral=True)`.


async def _open_start_modal(interaction: discord.Interaction, bot, owner_id: int, channel, locale="tr") -> None:
    """Re-check permission and open the duration+prize modal."""
    loc = normalize_locale(locale)
    if interaction.user.id != owner_id:
        return await interaction.response.send_message(
            embed=error_embed(
                t("giveaway.unauthorized_title", loc),
                t("giveaway.unauthorized_open_body", loc),
                thumbnail_url=bot_thumbnail(bot),
            ),
            ephemeral=True,
        )
    if not await _panel_can_start(interaction):
        return await interaction.response.send_message(
            embed=error_embed(
                t("giveaway.unauthorized_title", loc),
                panel_denial_text("giveaway.unauthorized_start_body", loc, required_key="errors.panel_required_admin_role"),
                thumbnail_url=bot_thumbnail(bot),
            ),
            ephemeral=True,
        )
    await interaction.response.send_modal(
        GiveawayStartModal(bot, owner_id=owner_id, channel=channel or interaction.channel, locale=loc)
    )


class GiveawayStartModal(discord.ui.Modal, title="🎉 Start Giveaway"):
    duration_input = discord.ui.TextInput(
        label="Duration",
        placeholder="E.g.: 10m, 2h, 30s, 1d (a bare number means minutes)",
        required=True,
        max_length=20,
    )
    prize_input = discord.ui.TextInput(
        label="Prize",
        placeholder="E.g.: Nitro, 1000 points...",
        required=True,
        max_length=100,
    )
    prize_bonus_input = discord.ui.TextInput(
        label="Coin/XP prize (optional)",
        placeholder="Optional: coins:500 or xp:250",
        required=False,
        max_length=20,
    )

    def __init__(self, bot, owner_id: int, channel=None, locale="tr"):
        self.locale = normalize_locale(locale)
        super().__init__(title=t("giveaway.modal_title", self.locale))
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.duration_input.label = t("giveaway.modal_duration_label", self.locale)
        self.duration_input.placeholder = t("giveaway.modal_duration_placeholder", self.locale)
        self.prize_input.label = t("giveaway.modal_prize_label", self.locale)
        self.prize_input.placeholder = t("giveaway.modal_prize_placeholder", self.locale)
        self.prize_bonus_input.label = t("giveaway.modal_prize_bonus_label", self.locale)
        self.prize_bonus_input.placeholder = t("giveaway.modal_prize_bonus_placeholder", self.locale)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if interaction.user.id != self.owner_id or not await _panel_can_start(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    t("giveaway.unauthorized_title", self.locale),
                    panel_denial_text("giveaway.unauthorized_start_body", self.locale, required_key="errors.panel_required_admin_role"),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        prize = self.prize_input.value.strip()
        secs = parse_panel_duration(self.duration_input.value)
        bonus = parse_prize_bonus(self.prize_bonus_input.value)
        if secs is None or not prize or bonus is None:
            # Polite error + reopen the modal (the same form opens again).
            return await interaction.followup.send(
                embed=error_embed(
                    t("giveaway.invalid_duration_title", self.locale),
                    t("giveaway.modal_invalid_body", self.locale),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
                view=GiveawayRetryView(self.bot, owner_id=self.owner_id, channel=self.channel or interaction.channel, locale=self.locale),
            )
        end_time_dt = _format_relative_ts(time.time() + secs)
        channel = self.channel or interaction.channel
        prize_type, prize_amount = bonus
        confirm_desc = t("giveaway.confirm_body", self.locale, prize=_prize_display(prize, prize_type, prize_amount, self.locale), duration=format_panel_duration(secs, self.locale), ends=end_time_dt, channel=channel.mention)
        embed = standard_embed(
            title=t("giveaway.confirm_title", self.locale),
            description=confirm_desc,
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer=t("giveaway.footer", self.locale),
        )
        await interaction.followup.send(
            embed=embed,
            ephemeral=True,
            view=GiveawayConfirmView(
                self.bot,
                owner_id=self.owner_id,
                channel=channel,
                secs=secs,
                prize=prize,
                winners_count=1,
                locale=self.locale,
                prize_type=prize_type,
                prize_amount=prize_amount,
            ),
        )


class GiveawayStartPanelView(discord.ui.View):
    """Single-button start panel: button -> modal."""

    def __init__(self, bot, owner_id: int, channel=None, locale="tr"):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.locale = normalize_locale(locale)
        self.btn_start.label = t("giveaway.btn_start", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🎉 Start Giveaway", style=discord.ButtonStyle.success, emoji="🎉")
    async def btn_start(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await _open_start_modal(interaction, self.bot, self.owner_id, self.channel, locale=self.locale)


class GiveawayRetryView(discord.ui.View):
    """Single button after an invalid duration: reopens the form."""

    def __init__(self, bot, owner_id: int, channel=None, locale="tr"):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.locale = normalize_locale(locale)
        self.btn_retry.label = t("giveaway.btn_retry", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🔁 Try Again", style=discord.ButtonStyle.primary, emoji="🔁")
    async def btn_retry(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await _open_start_modal(interaction, self.bot, self.owner_id, self.channel, locale=self.locale)


class GiveawayConfirmView(discord.ui.View):
    """Post-modal confirm: Confirm -> real giveaway, Cancel -> nothing is written."""

    def __init__(self, bot, owner_id: int, channel, secs: int, prize: str, winners_count: int = 1, locale="tr", prize_type="text", prize_amount=0):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.secs = secs
        self.prize = prize
        self.winners_count = winners_count
        self.prize_type = normalize_prize_type(prize_type) or "text"
        self.prize_amount = int(prize_amount or 0) if self.prize_type != "text" else 0
        self._finished = False
        self.locale = normalize_locale(locale)
        self.btn_confirm.label = t("giveaway.btn_confirm", self.locale)
        self.btn_cancel.label = t("giveaway.btn_cancel", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def _deny(self, interaction: discord.Interaction) -> None:
        await interaction.followup.send(
            embed=error_embed(
                t("giveaway.unauthorized_title", self.locale),
                panel_denial_text("giveaway.unauthorized_start_body", self.locale, required_key="errors.panel_required_admin_role"),
                thumbnail_url=bot_thumbnail(self.bot),
            ),
            ephemeral=True,
        )

    @discord.ui.button(label="✅ Confirm & Start", style=discord.ButtonStyle.success, emoji="✅")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if self._finished:
            return await interaction.followup.send(
                embed=error_embed(
                    t("giveaway.already_done_title", self.locale),
                    t("giveaway.already_done_body", self.locale),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        if interaction.user.id != self.owner_id or not await _panel_can_start(interaction):
            return await self._deny(interaction)
        self._finished = True
        for child in self.children:
            child.disabled = True
        msg, end_time = await _create_giveaway(
            self.bot,
            self.channel,
            interaction.guild.id,
            interaction.user,
            self.secs,
            self.prize,
            self.winners_count,
            loc=self.locale,
            prize_type=self.prize_type,
            prize_amount=self.prize_amount,
        )
        end_time_dt = _format_relative_ts(end_time)
        await interaction.edit_original_response(
            embed=success_embed(
                t("giveaway.started_title", self.locale),
                t("giveaway.started_body", self.locale, prize=_prize_display(self.prize, self.prize_type, self.prize_amount, self.locale), ends=end_time_dt),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", self.locale),
                fields=[
                    (t("giveaway.field_channel", self.locale), self.channel.mention, True),
                    (t("giveaway.field_message_id", self.locale), f"`{msg.id}`", True),
                    (t("giveaway.field_winner_singular", self.locale), str(int(self.winners_count)), True),
                ],
            ),
            view=self,
        )

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.danger, emoji="❌")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await self._deny(interaction)
        self._finished = True
        for child in self.children:
            child.disabled = True
        await interaction.edit_original_response(
            embed=standard_embed(
                t("giveaway.cancelled_title", self.locale),
                t("giveaway.cancelled_body", self.locale),
                color=discord.Color.orange(),
                thumbnail_url=bot_thumbnail(self.bot),
                footer=t("giveaway.footer", self.locale),
            ),
            view=self,
        )


# ---------------------------------------------------------------------------
# Autocompletes (bound to hybrid commands after the class definition)
# ---------------------------------------------------------------------------

async def _active_giveaway_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Suggest active giveaway message IDs."""
    data = _load()
    choices: list[app_commands.Choice[int]] = []
    for gw in data.get("active", []):
        if gw.get("guild_id") != interaction.guild_id:
            continue
        prize = str(gw.get('prize', '?')).replace("\n", " ").replace("\r", " ")
        label = f"{prize} • {gw['message_id']}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=int(gw["message_id"])))
    return choices[:25]


async def _history_giveaway_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Suggest past (finished) giveaway message IDs."""
    data = _load()
    choices: list[app_commands.Choice[int]] = []
    for gw in reversed(data.get("history", [])):
        if gw.get("guild_id") != interaction.guild_id:
            continue
        prize = str(gw.get('prize', '?')).replace("\n", " ").replace("\r", " ")
        label = f"{prize} • {gw['message_id']}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=int(gw["message_id"])))
    return choices[:25]


Giveaways.giveaway_end.autocomplete("message_id")(_active_giveaway_autocomplete)
Giveaways.giveaway_edit.autocomplete("message_id")(_active_giveaway_autocomplete)
Giveaways.giveaway_reroll.autocomplete("message_id")(_history_giveaway_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Giveaways(bot))
