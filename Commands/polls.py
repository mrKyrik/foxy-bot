from __future__ import annotations
"""
Commands/polls.py
-----------------
Button-voting polls: create a question with 2-5 options, members vote
with buttons (one vote per member), the embed re-renders live percentages
on every counted vote, and a background loop finalizes the poll when its
duration ends (result announcement in the channel). The poll creator (or
a moderator) can end/cancel a poll early via the Cancel button on the
poll message or the `poll end` subcommand.

Storage: Data/polls.json (active/history records, same shape as the
giveaway store). No setup is required; access follows the central
`kumiho_check("public")` pattern, so per-guild command_permissions rows
can restrict or disable `poll` like any other command.

Commands run both as slash (`/poll ...`) and prefix (`f.poll ...`).
"""

import inspect
import json
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.checks import kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
from core.i18n import normalize_locale, t
from core.utils import json_load, json_save, parse_duration, poll_web_end_enabled

log = logging.getLogger(__name__)

DB_FILE = Path("Data/polls.json")
# Bot-mediated web end queue (FLOW_POLL_WEB_END_ENABLED, default
# OFF): the web API writes one req-*.json per request into this
# directory (atomic temp+replace) and this cog's 10s tick drains
# them through _finalize_poll(cancelled=False) -- the same call the
# expiry path and `poll end` make. Per-request files (vs the
# giveaway single-file queue) mean the tick only unlinks the exact
# paths it read, so a request arriving mid-tick survives untouched.
REQUESTS_DIR = Path("Data/poll_requests")

MIN_OPTIONS = 2
MAX_OPTIONS = 5  # one Discord button row
MAX_QUESTION_LEN = 256
MAX_OPTION_LEN = 80  # Discord button label limit
DEFAULT_DURATION_SECS = 24 * 3600
MIN_DURATION_SECS = 60
MAX_DURATION_SECS = 7 * 24 * 3600

_DURATION_TOKEN_RE = re.compile(r"(?:\d+[smhd])+", re.IGNORECASE)


class PollSpecError(ValueError):
    """Poll text parsing failure carrying a machine-readable reason."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class PollSpec:
    """A parsed poll: question, options and total duration in seconds."""

    question: str
    options: tuple
    duration_secs: int


def parse_poll_text(text: str | None) -> PollSpec:
    """Parse `poll` command text into a PollSpec.

    Format: `[duration] <question> | <option1> | <option2> ...` where the
    optional leading duration token (e.g. `1h`, `30m`, `2d`) is only
    consumed when the remainder contains the `|` option separator, so a
    question that merely starts with a number is never eaten. Raises
    PollSpecError with a stable reason: empty, too_few_options,
    too_many_options, empty_segment, duplicate_option, too_long,
    duration_range.
    """
    if text is None or not text.strip():
        raise PollSpecError("empty")
    raw = text.strip()

    duration_secs = DEFAULT_DURATION_SECS
    parts = raw.split(None, 1)
    if len(parts) == 2 and _DURATION_TOKEN_RE.fullmatch(parts[0]) and "|" in parts[1]:
        secs = parse_duration(parts[0])
        if not MIN_DURATION_SECS <= secs <= MAX_DURATION_SECS:
            raise PollSpecError("duration_range")
        duration_secs = secs
        raw = parts[1].strip()

    if "|" not in raw:
        raise PollSpecError("too_few_options")
    segments = [segment.strip() for segment in raw.split("|")]
    if any(not segment for segment in segments):
        raise PollSpecError("empty_segment")
    question, options = segments[0], segments[1:]
    if len(options) < MIN_OPTIONS:
        raise PollSpecError("too_few_options")
    if len(options) > MAX_OPTIONS:
        raise PollSpecError("too_many_options")
    if len(question) > MAX_QUESTION_LEN or any(len(o) > MAX_OPTION_LEN for o in options):
        raise PollSpecError("too_long")
    folded = [o.casefold() for o in options]
    if len(set(folded)) != len(folded):
        raise PollSpecError("duplicate_option")
    return PollSpec(question=question, options=tuple(options), duration_secs=int(duration_secs))


# ── Pure vote/result helpers (unit-tested without Discord objects) ──────────


def compute_counts(options, votes: dict) -> list:
    """Count votes per option index; out-of-range values are ignored."""
    counts = [0] * len(options)
    for value in (votes or {}).values():
        if isinstance(value, int) and 0 <= value < len(options):
            counts[value] += 1
    return counts


def compute_results(options, votes: dict) -> list:
    """Return [{option, count, pct}] per option; pct is an int 0-100."""
    counts = compute_counts(options, votes)
    total = sum(counts)
    results = []
    for option, count in zip(options, counts):
        pct = round(count * 100 / total) if total else 0
        results.append({"option": option, "count": count, "pct": pct})
    return results


def format_bar(pct: int) -> str:
    """Render a 10-block percentage bar."""
    filled = max(0, min(10, int(round(pct / 10))))
    return "█" * filled + "░" * (10 - filled)


def format_result_lines(options, votes: dict, loc: str) -> str:
    """Localized per-option result lines (option, bar, pct, count)."""
    lines = []
    for result in compute_results(options, votes):
        lines.append(
            t(
                "poll.result_line",
                loc,
                option=result["option"],
                bar=format_bar(result["pct"]),
                pct=result["pct"],
                count=result["count"],
            )
        )
    return "\n".join(lines)


def winners_of(options, votes: dict) -> list:
    """Winning option texts (several on a tie, empty when no votes)."""
    counts = compute_counts(options, votes)
    if not counts or sum(counts) == 0:
        return []
    top = max(counts)
    return [option for option, count in zip(options, counts) if count == top]


def cast_vote(record: dict, user_id: int, option_index: int, now: float | None = None) -> str:
    """Record one member's vote on a poll record.

    Returns "counted", "already_voted" (one vote per member; the second
    vote is rejected and the stored choice is kept), "closed" (poll no
    longer active or its end time passed), or "invalid_option".
    Mutates `record["votes"]` only when the vote is counted.
    """
    if record.get("status", "active") != "active":
        return "closed"
    if now is None:
        now = time.time()
    end_time = record.get("end_time")
    if isinstance(end_time, (int, float)) and now >= end_time:
        return "closed"
    options = record.get("options") or []
    if not isinstance(option_index, int) or not 0 <= option_index < len(options):
        return "invalid_option"
    votes = record.setdefault("votes", {})
    if str(user_id) in votes:
        return "already_voted"
    votes[str(user_id)] = option_index
    return "counted"


def can_manage_poll(user_id: int, author_id, can_moderate: bool) -> bool:
    """Only the poll creator or a moderator may end/cancel a poll."""
    if user_id == author_id:
        return True
    return bool(can_moderate)


def parse_error_body_key(reason: str) -> str:
    """Map a PollSpecError reason to its localized body key."""
    if reason == "empty":
        return "poll.error_empty_body"
    if reason == "duplicate_option":
        return "poll.error_duplicate_body"
    if reason == "too_long":
        return "poll.error_too_long_body"
    if reason == "duration_range":
        return "poll.error_duration_body"
    return "poll.error_format_body"


# ── Locale resolution (same convention as giveaways/suggestions) ────────────


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fake DBs keep 'tr'."""
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("polls: locale resolution failed; falling back to 'tr'")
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


# ── Store ────────────────────────────────────────────────────────────────────


def _load() -> dict:
    data = json_load(DB_FILE)
    data.setdefault("active", [])
    data.setdefault("history", [])
    return data


def _format_relative_ts(ts) -> str:
    """Turn an epoch into `discord.utils.format_dt(..., style="R")` output."""
    return discord.utils.format_dt(
        datetime.fromtimestamp(ts, tz=timezone.utc), style="R"
    )


def _find_active(data: dict, message_id: int, guild_id=None):
    """Find an active poll record by message id (optionally guild-scoped).

    Ids are compared string-normalized: records round-trip through
    JSON stores that may stringify ids, and a vote interaction can
    carry either form — a strict ``!=`` then falsely reports a live
    poll as closed (GAPFIX-1).
    """
    for record in data.get("active", []):
        if str(record.get("message_id")) != str(message_id):
            continue
        if guild_id is not None and str(record.get("guild_id")) != str(guild_id):
            continue
        return record
    return None


def is_poll_live(record: dict, now: float | None = None) -> bool:
    """True when the poll still accepts votes at ``now``.

    Mirrors the ``cast_vote`` expiry rule exactly, so ``poll list``
    never advertises a poll that voting already rejects as closed.
    """
    if record.get("status", "active") != "active":
        return False
    if now is None:
        now = time.time()
    end_time = record.get("end_time")
    return not (isinstance(end_time, (int, float)) and now >= end_time)


def _user_can_moderate(user, guild=None) -> bool:
    """True for guild owner / administrators / manage-messages holders."""
    if user is None:
        return False
    if guild is not None and getattr(user, "id", None) == getattr(guild, "owner_id", None):
        return True
    perms = getattr(user, "guild_permissions", None)
    if perms is None:
        return False
    try:
        return bool(perms.administrator or perms.manage_messages)
    except Exception:
        return False


# ── Embed builder ────────────────────────────────────────────────────────────


def build_poll_embed(bot, record: dict, loc: str, state: str = "live") -> discord.Embed:
    """Build the poll message embed for the live/ended/cancelled state."""
    loc = normalize_locale(loc)
    options = list(record.get("options") or [])
    votes = record.get("votes") or {}
    total = sum(compute_counts(options, votes))

    if state == "ended":
        title = t("poll.ended_title", loc)
        color = discord.Color.green()
    elif state == "cancelled":
        title = t("poll.cancelled_title", loc)
        color = discord.Color.red()
    else:
        title = t("poll.embed_title", loc)
        color = discord.Color.blurple()

    lines = [f"**{record.get('question', '')}**", "", format_result_lines(options, votes, loc)]
    if state == "live":
        lines.append("")
        lines.append(t("poll.live_hint", loc))
        end_time = record.get("end_time")
        if isinstance(end_time, (int, float)):
            lines.append(t("poll.ends_line", loc, ends=_format_relative_ts(end_time)))
    else:
        winners = winners_of(options, votes)
        if winners:
            lines.append("")
            lines.append(t("poll.winner_line", loc, options=", ".join(winners)))
        else:
            lines.append("")
            lines.append(t("poll.no_votes_line", loc))
    lines.append("")
    lines.append(t("poll.total_votes_line", loc, count=total))

    return standard_embed(
        title=title,
        description="\n".join(lines),
        color=color,
        thumbnail_url=bot_thumbnail(bot),
        footer=t("poll.footer", loc),
    )


def _announcement_text(record: dict, loc: str, cancelled: bool) -> str:
    """Channel message sent when a poll finalizes (results announced)."""
    options = list(record.get("options") or [])
    votes = record.get("votes") or {}
    winners = winners_of(options, votes)
    if winners:
        outcome = t("poll.winner_line", loc, options=", ".join(winners))
    else:
        outcome = t("poll.no_votes_line", loc)
    key = "poll.announce_cancelled" if cancelled else "poll.announce_ended"
    return t(
        key,
        loc,
        question=record.get("question", ""),
        outcome=outcome,
        results=format_result_lines(options, votes, loc),
    )


async def _finalize_poll(bot, data: dict, record: dict, cancelled: bool = False) -> str:
    """Finalize one poll: edit its message, announce results, move to history.

    Returns "announced" when the poll message was reached and updated,
    or "missing" when the guild/channel/message could not be reached
    (the record still moves to history either way).
    """
    loc = await _resolve_loc(bot, guild_id=record.get("guild_id"))
    state = "cancelled" if cancelled else "ended"
    record["status"] = state
    record["finished_at"] = time.time()

    guild = bot.get_guild(record["guild_id"]) if bot is not None else None
    channel = guild.get_channel(record["channel_id"]) if guild is not None else None
    if guild is None or channel is None:
        data["history"].append(record)
        return "missing"
    try:
        msg = await channel.fetch_message(record["message_id"])
    except discord.NotFound:
        data["history"].append(record)
        return "missing"
    except Exception:
        log.exception(
            "polls: poll message could not be fetched, moving record to history "
            "(message_id=%s, question=%r)",
            record.get("message_id"),
            record.get("question"),
        )
        data["history"].append(record)
        return "missing"

    embed = build_poll_embed(bot, record, loc, state=state)
    view = PollView(bot, options=list(record.get("options") or []), locale=loc, disabled=True)
    try:
        await msg.edit(embed=embed, view=view)
    except Exception:
        log.exception(
            "polls: poll message could not be updated (message_id=%s)",
            record.get("message_id"),
        )
    try:
        await channel.send(_announcement_text(record, loc, cancelled))
    except Exception:
        log.exception(
            "polls: poll result announcement could not be sent (message_id=%s)",
            record.get("message_id"),
        )
    data["history"].append(record)
    return "announced"


# ── Persistent vote view ─────────────────────────────────────────────────────
# Buttons carry stable custom_ids (`poll:vote:<idx>`, `poll:cancel`) and the
# view has no timeout, so votes keep working after a bot restart when the
# template view is re-registered in the cog constructor. The poll record is
# looked up by the interaction's message id, which works for both the live
# per-poll view (real option labels) and the registered template.


async def _handle_vote(bot, interaction: discord.Interaction, option_index: int) -> None:
    """Count one button vote (or reject it ephemerally) and re-render."""
    loc = await _resolve_loc(
        bot,
        user_id=getattr(getattr(interaction, "user", None), "id", None),
        guild_id=getattr(getattr(interaction, "guild", None), "id", None),
        interaction=interaction,
    )
    thumb = bot_thumbnail(bot)
    user = interaction.user
    if getattr(user, "bot", False):
        return await interaction.response.send_message(
            embed=error_embed(
                t("poll.invalid_title", loc),
                t("poll.bot_cannot_vote_body", loc),
                thumbnail_url=thumb,
            ),
            ephemeral=True,
        )

    message = getattr(interaction, "message", None)
    message_id = getattr(message, "id", None)
    data = _load()
    record = _find_active(data, message_id) if message_id is not None else None
    if record is None:
        return await interaction.response.send_message(
            embed=error_embed(
                t("poll.invalid_title", loc),
                t("poll.closed_body", loc),
                thumbnail_url=thumb,
            ),
            ephemeral=True,
        )

    status = cast_vote(record, user.id, option_index, now=time.time())
    if status == "already_voted":
        own = (record.get("options") or [])[record["votes"][str(user.id)]]
        return await interaction.response.send_message(
            embed=error_embed(
                t("poll.invalid_title", loc),
                t("poll.already_voted_body", loc, option=own),
                thumbnail_url=thumb,
            ),
            ephemeral=True,
        )
    if status != "counted":
        # closed / invalid_option
        body_key = "poll.closed_body" if status == "closed" else "poll.invalid_option_body"
        return await interaction.response.send_message(
            embed=error_embed(
                t("poll.invalid_title", loc),
                t(body_key, loc),
                thumbnail_url=thumb,
            ),
            ephemeral=True,
        )

    json_save(DB_FILE, data)
    await interaction.response.defer(ephemeral=True)
    if message is not None:
        try:
            await message.edit(embed=build_poll_embed(bot, record, loc, state="live"))
        except Exception:
            log.exception(
                "polls: poll embed could not be re-rendered after a vote (message_id=%s)",
                record.get("message_id"),
            )
    option_text = (record.get("options") or [])[option_index]
    await interaction.followup.send(
        embed=success_embed(
            t("poll.vote_recorded_title", loc),
            t("poll.vote_recorded_body", loc, option=option_text),
            thumbnail_url=thumb,
            footer=t("poll.footer", loc),
        ),
        ephemeral=True,
    )


async def _handle_cancel(bot, interaction: discord.Interaction) -> None:
    """Cancel a poll from its Cancel button (creator/moderators only)."""
    loc = await _resolve_loc(
        bot,
        user_id=getattr(getattr(interaction, "user", None), "id", None),
        guild_id=getattr(getattr(interaction, "guild", None), "id", None),
        interaction=interaction,
    )
    thumb = bot_thumbnail(bot)
    message = getattr(interaction, "message", None)
    message_id = getattr(message, "id", None)
    data = _load()
    record = _find_active(data, message_id) if message_id is not None else None
    if record is None:
        return await interaction.response.send_message(
            embed=error_embed(
                t("poll.invalid_title", loc),
                t("poll.closed_body", loc),
                thumbnail_url=thumb,
            ),
            ephemeral=True,
        )
    user = interaction.user
    if not can_manage_poll(
        user.id, record.get("author_id"), _user_can_moderate(user, getattr(interaction, "guild", None))
    ):
        return await interaction.response.send_message(
            embed=error_embed(
                t("poll.error_title", loc),
                t("poll.cancel_not_allowed_body", loc),
                thumbnail_url=thumb,
            ),
            ephemeral=True,
        )
    await interaction.response.defer(ephemeral=True)
    await _finalize_poll(bot, data, record, cancelled=True)
    data["active"].remove(record)
    json_save(DB_FILE, data)
    await interaction.followup.send(
        embed=standard_embed(
            t("poll.cancelled_title", loc),
            t("poll.cancel_confirm_body", loc),
            discord.Color.red(),
            thumbnail_url=thumb,
            footer=t("poll.footer", loc),
        ),
        ephemeral=True,
    )


class PollView(discord.ui.View):
    """Option vote buttons plus a cancel button; persistent (no timeout)."""

    def __init__(self, bot, options=None, locale="tr", disabled: bool = False):
        super().__init__(timeout=None)
        self.bot = bot
        self.locale = normalize_locale(locale)
        labels = list(options) if options else []
        for idx in range(len(labels) if labels else MAX_OPTIONS):
            label = labels[idx] if labels else t("poll.option_fallback", self.locale, n=idx + 1)
            button = discord.ui.Button(
                label=label[:MAX_OPTION_LEN],
                style=discord.ButtonStyle.primary,
                custom_id=f"poll:vote:{idx}",
                disabled=disabled,
            )
            button.callback = self._make_vote_callback(idx)
            self.add_item(button)
        self.btn_cancel = discord.ui.Button(
            label=t("poll.btn_cancel", self.locale),
            style=discord.ButtonStyle.danger,
            custom_id="poll:cancel",
            row=1,
            disabled=disabled,
        )
        self.btn_cancel.callback = self._cancel_callback
        self.add_item(self.btn_cancel)

    def _make_vote_callback(self, option_index: int):
        async def _vote_callback(interaction: discord.Interaction) -> None:
            await _handle_vote(self.bot, interaction, option_index)

        return _vote_callback

    async def _cancel_callback(self, interaction: discord.Interaction) -> None:
        await _handle_cancel(self.bot, interaction)


# ── Cog ──────────────────────────────────────────────────────────────────────


class Polls(commands.Cog):
    category = "Genel Araçlar"
    category_emoji = "📊"
    """
    Button-voting polls with live results, timers and early cancel.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Genel Araçlar"
        self.category_emoji = "📊"
        self.bot = bot
        # Persistent template so poll buttons keep working after a restart.
        try:
            bot.add_view(PollView(bot))
        except Exception:
            log.exception("polls: persistent vote view could not be registered")
        self.check_polls.start()

    def cog_unload(self) -> None:
        self.check_polls.cancel()

    @tasks.loop(seconds=10.0)
    async def check_polls(self) -> None:
        await self.bot.wait_until_ready()
        data = _load()
        # Drain web end requests first (gate OFF = no-op, queue
        # untouched). _finalize_poll is tick-safe: it is exactly
        # what the expiry path below calls with the same
        # (bot, data, record), it takes no ctx/interaction, and it
        # moves the record to history in every branch; this loop
        # persists data afterwards.
        web_ended = await self._drain_poll_web_end_requests(data)
        web_ended_ids = {id(record) for record in web_ended}
        active_list = data.get("active", [])
        if not active_list:
            return
        now = time.time()
        updated_active = []
        changed = bool(web_ended_ids)
        for record in active_list:
            if id(record) in web_ended_ids:
                continue
            end_time = record.get("end_time")
            if isinstance(end_time, (int, float)) and now >= end_time:
                changed = True
                await _finalize_poll(self.bot, data, record, cancelled=False)
            else:
                updated_active.append(record)
        if changed:
            data["active"] = updated_active
            json_save(DB_FILE, data)

    async def _drain_poll_web_end_requests(self, data: dict) -> list:
        """End polls queued for end via the web panel.

        Returns the records ended this tick (already moved to
        ``data["history"]`` by ``_finalize_poll``); the caller
        removes them from ``active`` and persists, like the expiry
        path. Each ``req-*.json`` read this tick is unlinked by its
        exact path: unknown/other-guild/wrong-action requests are
        dropped, and corrupt files are unlinked too, so one stale
        or poisoned request cannot block every later tick. Gate
        OFF leaves every file untouched.
        """
        if not poll_web_end_enabled():
            return []
        try:
            paths = sorted(REQUESTS_DIR.glob("req-*.json"))
        except OSError:
            log.exception("polls: web end request dir could not be listed")
            return []
        ended = []
        seen_ids = set()
        for path in paths:
            try:
                try:
                    req = json.loads(path.read_text(encoding="utf-8"))
                except Exception:
                    log.warning("polls: dropping corrupt web end request %s", path)
                    continue
                if not isinstance(req, dict):
                    continue
                if str(req.get("action") or "") != "end":
                    continue
                target = _find_active(
                    data, req.get("message_id"), guild_id=req.get("guild_id")
                )
                if target is None or id(target) in seen_ids:
                    continue
                seen_ids.add(id(target))
                try:
                    await _finalize_poll(self.bot, data, target, cancelled=False)
                except Exception:
                    log.exception(
                        "polls: web end request failed for message_id=%s",
                        req.get("message_id"),
                    )
                    # _finalize_poll moves the record to history in
                    # every branch it completes; if it got that far
                    # before raising, treat it as ended so the
                    # caller still removes it from active.
                    if any(h is target for h in data.get("history", [])):
                        ended.append(target)
                    continue
                ended.append(target)
            finally:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
                except OSError:
                    log.exception("polls: web end request could not be unlinked: %s", path)
        return ended

    @commands.hybrid_group(
        name="poll",
        aliases=["anket"],
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.poll.help"),
    )
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @kumiho_check("public")
    @app_commands.describe(text=app_commands.locale_str("poll.param_text"))
    async def poll_group(self, ctx: commands.Context, *, text: str = None) -> None:
        """Creates a button-voting poll in the current channel.

        Format: `{prefix}poll [duration] <question> | <option1> | <option2> ...`
        The optional leading duration token (e.g. `1h`, `30m`, `2d`) sets
        how long voting stays open; without it the poll lasts 24 hours.
        Members vote with the option buttons (one vote per member) and
        the embed updates the percentages live.

**Usage:** `{prefix}poll <question> | <option1> | <option2>` • `/poll text:<question | option1 | option2>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)

        if ctx.guild is None or ctx.channel is None:
            return await ctx.send(
                embed=error_embed(
                    t("poll.error_title", loc),
                    t("poll.guild_only_body", loc),
                    thumbnail_url=thumb,
                )
            )
        if not text:
            return await ctx.send(
                embed=usage_embed(
                    t("poll.usage_line", loc, prefix=ctx.prefix),
                    description=t("poll.usage_body", loc, prefix=ctx.prefix),
                    thumbnail_url=thumb,
                    locale=loc,
                )
            )
        try:
            spec = parse_poll_text(text)
        except PollSpecError as exc:
            return await ctx.send(
                embed=error_embed(
                    t("poll.invalid_title", loc),
                    t(parse_error_body_key(exc.reason), loc, prefix=ctx.prefix),
                    thumbnail_url=thumb,
                )
            )

        created_at = time.time()
        end_time = created_at + spec.duration_secs
        record = {
            "guild_id": ctx.guild.id,
            "channel_id": ctx.channel.id,
            "message_id": None,
            "author_id": ctx.author.id,
            "question": spec.question,
            "options": list(spec.options),
            "votes": {},
            "created_at": created_at,
            "end_time": end_time,
            "duration_secs": int(spec.duration_secs),
            "locale": loc,
            "status": "active",
        }
        embed = build_poll_embed(ctx.bot, record, loc, state="live")
        view = PollView(ctx.bot, options=list(spec.options), locale=loc)
        msg = await ctx.channel.send(embed=embed, view=view)
        record["message_id"] = msg.id

        data = _load()
        data["active"].append(record)
        json_save(DB_FILE, data)

        # Clean up the command message on the prefix path (no-op on slash).
        if ctx.interaction is None:
            try:
                await ctx.message.delete()
            except Exception:
                pass

        await ctx.send(
            embed=success_embed(
                t("poll.started_title", loc),
                t(
                    "poll.started_body",
                    loc,
                    message_id=msg.id,
                    ends=_format_relative_ts(end_time),
                ),
                thumbnail_url=thumb,
                footer=t("poll.footer", loc),
                fields=[(t("poll.field_channel", loc), ctx.channel.mention, True)],
            )
        )

    @poll_group.command(
        name="end",
        description="Ends or cancels an active poll early",
    )
    @kumiho_check("public")
    @app_commands.describe(message_id=app_commands.locale_str("poll.param_message_id"))
    async def poll_end(self, ctx: commands.Context, message_id: int = None) -> None:
        """Ends an active poll early and announces the current results.

        Only the poll creator or a moderator (administrator /
        manage-messages) can end a poll. The Cancel button on the poll
        message does the same with cancelled wording.

**Usage:** `{prefix}poll end <message_id>` • `/poll end message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)

        if ctx.guild is None:
            return await ctx.send(
                embed=error_embed(
                    t("poll.error_title", loc),
                    t("poll.guild_only_body", loc),
                    thumbnail_url=thumb,
                )
            )
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    t("poll.end_usage_line", loc, prefix=ctx.prefix),
                    thumbnail_url=thumb,
                    locale=loc,
                )
            )

        data = _load()
        target = _find_active(data, message_id, guild_id=ctx.guild.id)
        if target is None:
            in_history = any(
                record.get("message_id") == message_id
                and record.get("guild_id") == ctx.guild.id
                for record in data.get("history", [])
            )
            body_key = "poll.not_active_body" if in_history else "poll.not_found_body"
            return await ctx.send(
                embed=error_embed(
                    t("poll.error_title", loc),
                    t(body_key, loc, message_id=message_id),
                    thumbnail_url=thumb,
                )
            )
        if not can_manage_poll(
            ctx.author.id, target.get("author_id"), _user_can_moderate(ctx.author, ctx.guild)
        ):
            return await ctx.send(
                embed=error_embed(
                    t("poll.error_title", loc),
                    t("poll.cancel_not_allowed_body", loc),
                    thumbnail_url=thumb,
                )
            )

        outcome = await _finalize_poll(ctx.bot, data, target, cancelled=False)
        data["active"].remove(target)
        json_save(DB_FILE, data)
        if outcome == "missing":
            return await ctx.send(
                embed=standard_embed(
                    t("poll.error_title", loc),
                    t("poll.end_missing_body", loc, message_id=message_id),
                    discord.Color.orange(),
                    thumbnail_url=thumb,
                    footer=t("poll.footer", loc),
                )
            )
        await ctx.send(
            embed=success_embed(
                t("poll.end_done_title", loc),
                t("poll.end_done_body", loc, message_id=message_id),
                thumbnail_url=thumb,
                footer=t("poll.footer", loc),
            )
        )

    @poll_group.command(
        name="list",
        description="Lists the active polls on this server",
    )
    @kumiho_check("public")
    async def poll_list(self, ctx: commands.Context) -> None:
        """Lists the active polls on this server.

**Usage:** `{prefix}poll list` • `/poll list`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)

        if ctx.guild is None:
            return await ctx.send(
                embed=error_embed(
                    t("poll.error_title", loc),
                    t("poll.guild_only_body", loc),
                    thumbnail_url=thumb,
                )
            )

        data = _load()
        now = time.time()
        guild_active = [
            record for record in data.get("active", [])
            if str(record.get("guild_id")) == str(ctx.guild.id) and is_poll_live(record, now)
        ]
        if not guild_active:
            return await ctx.send(
                embed=standard_embed(
                    t("poll.list_none_title", loc),
                    t("poll.list_none_body", loc),
                    discord.Color.orange(),
                    thumbnail_url=thumb,
                    footer=t("poll.footer", loc),
                )
            )

        fields = []
        for record in guild_active[:25]:
            channel = ctx.guild.get_channel(record.get("channel_id"))
            channel_mention = channel.mention if channel else f"ID: {record.get('channel_id')}"
            total = sum(compute_counts(record.get("options") or [], record.get("votes") or {}))
            fields.append(
                (
                    str(record.get("question", ""))[:256],
                    t(
                        "poll.list_entry_body",
                        loc,
                        channel=channel_mention,
                        ends=_format_relative_ts(record["end_time"]),
                        message_id=record["message_id"],
                        count=total,
                    ),
                    False,
                )
            )

        await ctx.send(
            embed=standard_embed(
                t("poll.list_title", loc),
                t("poll.list_body", loc, count=len(guild_active)),
                discord.Color.green(),
                thumbnail_url=thumb,
                footer=t("poll.footer", loc),
                fields=fields,
            )
        )


# ---------------------------------------------------------------------------
# Autocomplete (bound to the hybrid subcommand after the class definition)
# ---------------------------------------------------------------------------


async def _active_poll_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Suggest active poll message IDs in this guild."""
    data = _load()
    choices: list[app_commands.Choice[int]] = []
    for record in data.get("active", []):
        if str(record.get("guild_id")) != str(interaction.guild_id):
            continue
        question = str(record.get("question", "?")).replace("\n", " ").replace("\r", " ")
        label = f"{question} • {record['message_id']}"
        if current.lower() in label.lower():
            choices.append(
                app_commands.Choice(name=label[:100], value=int(record["message_id"]))
            )
    return choices[:25]


Polls.poll_end.autocomplete("message_id")(_active_poll_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Polls(bot))
