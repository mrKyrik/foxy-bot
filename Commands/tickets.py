from __future__ import annotations
"""
Commands/tickets.py
--------------------
Server-scoped, database-backed, modal-based modern support ticket system.
"""

from core.checks import kumiho_check
from core.i18n import normalize_locale, t
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
import asyncio
import inspect
import io
import json
import logging
import base64
import time

import discord
from discord import app_commands
from discord.app_commands.translator import locale_str
from discord.ext import commands, tasks

log = logging.getLogger(__name__)


def _loc(locale=None) -> str:
    """Normalize an explicit locale; unset preserves the legacy Turkish default."""
    return normalize_locale(locale) if locale else "tr"


async def _resolve_loc(db, interaction=None, user_id=None, guild_id=None, fallback="tr") -> str:
    """Resolve the effective locale once per handler; fall back on failure.

    DBs without the async locale API (legacy/mocked surfaces) skip
    resolution entirely so pre-i18n behavior is preserved.
    """
    if db is None or not inspect.iscoroutinefunction(getattr(db, "get_user_locale", None)):
        return fallback
    try:
        from core.i18n_store import resolve_locale

        uid = user_id if user_id is not None else getattr(getattr(interaction, "user", None), "id", None)
        gid = guild_id
        if gid is None and interaction is not None:
            gid = getattr(getattr(interaction, "guild", None), "id", None) or getattr(interaction, "guild_id", None)
        return await resolve_locale(db, user_id=uid, guild_id=gid, interaction=interaction)
    except Exception as exc:
        log.warning("ticket locale resolution failed; continuing in %s: %s", fallback, exc)
        return fallback


def _set_button_labels(view, labels: dict) -> None:
    """Apply localized button labels by custom_id (labels are fixed at build time)."""
    for child in view.children:
        label = labels.get(getattr(child, "custom_id", None))
        if label is not None:
            child.label = label


def _col(row, name, default=None):
    """Safely read a column from a row-like object (default when missing)."""
    if row is None:
        return default
    try:
        return row[name]
    except (KeyError, IndexError, TypeError):
        return default


def _parse_id_list(raw) -> list[str]:
    """Convert a field stored as a JSON list or a single ID into an ID list."""
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        parsed = raw
    if isinstance(parsed, list):
        return [str(item) for item in parsed]
    return [str(parsed)]


# ── GAP-B2 ticket depth (G9 first slice): archive, rating, stale reminder ────
# Storage lives in core/database.py (ticket_archive / ticket_reminders /
# ticket_depth_settings). Every helper here is best-effort: it only calls
# real coroutine accessors on the DB object (plain test doubles without
# them are skipped silently at debug level) and never raises into the
# close/cleanup flows it supports.

DEFAULT_TICKET_DEPTH_SETTINGS = {
    "rating_enabled": True,
    "reminder_hours": 0,
    "autoclose_hours": 0,
    "autoclose_grace_hours": 24,
}


def _coroutine_accessor(db, name):
    """Return ``db.<name>`` only when it is a real async accessor.

    ``inspect.getattr_static`` does not trigger ``__getattr__``, so a
    DB double answering every attribute with a generic no-op
    coroutine is not mistaken for hosting real accessors (the same
    GAPFIX-1 stale-write trap fixed in the join-gate helpers).
    """
    if db is None:
        return None
    try:
        inspect.getattr_static(db, name)
    except AttributeError:
        return None
    fn = getattr(db, name, None)
    return fn if fn is not None and inspect.iscoroutinefunction(fn) else None


# Ticket rating toggle spellings (pinned by GAPFIX-1): anything outside
# these two sets is rejected instead of silently reading as OFF.
_RATING_ON_VALUES = frozenset({
    "on", "ac", "aç", "acik", "açık", "true", "enable", "enabled", "1",
})
_RATING_OFF_VALUES = frozenset({
    "off", "kapat", "kapali", "kapalı", "false", "disable", "disabled", "0",
})


def parse_ticket_rating_toggle(value):
    """Parse a rating toggle token to True/False, or None when invalid.

    Accepts the pinned ON spellings ``{on, ac, true, enable, 1}`` (plus
    the pre-existing ``açık/acik`` forms) and OFF spellings
    ``{off, kapat, false, disable, 0}`` (plus ``kapalı/kapali``),
    case-insensitively. Unknown values return None so the caller can
    reject them instead of silently turning the rating DM off.
    """
    if value is None:
        return None
    token = str(value).strip().lower()
    if token in _RATING_ON_VALUES:
        return True
    if token in _RATING_OFF_VALUES:
        return False
    return None


def _channel_opened_epoch(channel):
    """Epoch seconds when the channel was created, or None when unknown."""
    created_at = getattr(channel, "created_at", None)
    timestamp = getattr(created_at, "timestamp", None)
    if not callable(timestamp):
        return None
    try:
        return float(timestamp())
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def format_duration(seconds, locale) -> str:
    """Humanize a duration in seconds with localized d/h/m templates."""
    try:
        total = max(0, int(seconds or 0))
    except (TypeError, ValueError):
        total = 0
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    if days:
        return t("ticket.duration_days", locale, days=days, hours=hours)
    if hours:
        return t("ticket.duration_hours", locale, hours=hours, minutes=minutes)
    return t("ticket.duration_minutes", locale, minutes=minutes)


def is_stale_ticket(opened_epoch, now_epoch, reminder_hours) -> bool:
    """True when a ticket older than ``reminder_hours`` (0 = disabled)."""
    try:
        hours = int(reminder_hours or 0)
        if hours <= 0 or opened_epoch is None:
            return False
        return float(now_epoch) - float(opened_epoch) >= hours * 3600
    except (TypeError, ValueError):
        return False


async def _ticket_depth_settings(db, guild_id) -> dict:
    """Depth settings with defaults; never raises (test doubles included)."""
    getter = _coroutine_accessor(db, "get_ticket_depth_settings")
    if getter is None:
        return dict(DEFAULT_TICKET_DEPTH_SETTINGS)
    try:
        settings = await getter(str(guild_id))
    except Exception:
        log.debug("ticket depth settings unavailable (guild=%s)", guild_id, exc_info=True)
        return dict(DEFAULT_TICKET_DEPTH_SETTINGS)
    if not isinstance(settings, dict):
        return dict(DEFAULT_TICKET_DEPTH_SETTINGS)
    return {
        "rating_enabled": bool(settings.get("rating_enabled", True)),
        "reminder_hours": int(settings.get("reminder_hours") or 0),
        "autoclose_hours": int(settings.get("autoclose_hours") or 0),
        "autoclose_grace_hours": (
            24 if settings.get("autoclose_grace_hours") is None
            else int(settings.get("autoclose_grace_hours"))),
    }


async def _archive_closed_ticket(db, guild, channel, ticket_id, owner_id,
                                 closer_id, reason) -> bool:
    """Write the closed ticket into the archive; False when skipped."""
    archiver = _coroutine_accessor(db, "archive_ticket")
    if archiver is None:
        return False
    category = getattr(channel, "category", None)
    try:
        await archiver(
            str(guild.id), str(ticket_id), str(channel.id),
            str(owner_id) if owner_id else None,
            str(closer_id) if closer_id else None,
            getattr(category, "name", None),
            reason,
            _channel_opened_epoch(channel),
            time.time(),
        )
        return True
    except Exception:
        log.debug("ticket archive write failed (ticket=%s)", ticket_id, exc_info=True)
        return False


async def _record_reminder_once(db, guild_id, ticket_id, channel_id,
                                now_epoch) -> bool:
    """Claim the one reminder slot for a ticket; True only when new."""
    recorder = _coroutine_accessor(db, "record_ticket_reminder")
    if recorder is None:
        return False
    try:
        return bool(await recorder(str(guild_id), str(ticket_id),
                                   str(channel_id), float(now_epoch)))
    except Exception:
        log.debug("ticket reminder record failed (ticket=%s)", ticket_id, exc_info=True)
        return False


# ── GAP-G9R: pre-ticket question form + inactivity auto-close ─────────────────
# The pre-form reads the existing forms-engine storage (custom_forms /
# form_questions, the same queries Commands/forms.py uses) but posts its
# answers into the new ticket, so the forms engine's own submission flow
# (its channel, cooldown and form_type branches) is never invoked here.

MAX_PRE_FORM_QUESTIONS = 5  # Discord modals accept at most 5 text inputs


def is_inactive_ticket(last_activity_epoch, now_epoch, inactive_hours) -> bool:
    """True when a ticket saw no activity for ``inactive_hours`` (0 = off)."""
    try:
        hours = int(inactive_hours or 0)
        if hours <= 0 or last_activity_epoch is None:
            return False
        return float(now_epoch) - float(last_activity_epoch) >= hours * 3600
    except (TypeError, ValueError):
        return False


def _is_digit_id(value) -> bool:
    """True for real int/str ids (never for Mock auto-attributes)."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, str) and value.isdigit()


def _message_is_bot_author(message, bot_id=None) -> bool:
    """True when a message was authored by a bot (for activity scans).

    Follows the existing ``message.author.bot`` pattern used across
    the codebase, plus an explicit bot-id check (the bot's own
    warning/pin messages). The flag must be the literal ``True``:
    plain test doubles leave ``author.bot`` as a Mock attribute,
    which must not be mistaken for a bot author.
    """
    author = getattr(message, "author", None)
    if author is None:
        return False
    if getattr(author, "bot", False) is True:
        return True
    if bot_id is not None and _is_digit_id(bot_id):
        author_id = getattr(author, "id", None)
        if _is_digit_id(author_id) and str(author_id) == str(bot_id):
            return True
    return False


async def _channel_last_activity_epoch(channel, bot_id=None):
    """Epoch of the newest *human* channel message, or None when unknown.

    Bot-authored messages (the bot's own auto-close warning, pins,
    opening embeds) are skipped: they must not reset the inactivity
    clock. Fails closed: any history error returns None, and
    callers must never auto-close a ticket whose activity time is
    unknown. An empty (or bot-only) history falls back to the
    channel creation time.
    """
    if bot_id is None:
        guild = getattr(channel, "guild", None)
        me_id = getattr(getattr(guild, "me", None), "id", None)
        if _is_digit_id(me_id):
            bot_id = me_id
    history = getattr(channel, "history", None)
    if not callable(history):
        return _channel_opened_epoch(channel)
    try:
        iterator = history(limit=100, oldest_first=False)
        while True:
            try:
                message = await iterator.__anext__()
            except StopAsyncIteration:
                return _channel_opened_epoch(channel)
            if _message_is_bot_author(message, bot_id):
                continue
            timestamp = getattr(getattr(message, "created_at", None), "timestamp", None)
            if not callable(timestamp):
                return None
            try:
                return float(timestamp())
            except (TypeError, ValueError, OSError, OverflowError):
                return None
    except Exception:
        log.debug("ticket last-activity lookup failed (channel=%s)",
                  getattr(channel, "id", "?"), exc_info=True)
        return None


async def _record_autoclose_reminder_once(db, guild_id, ticket_id, channel_id,
                                          now_epoch) -> bool:
    """Claim the one auto-close warning slot for a ticket; True only when new."""
    recorder = _coroutine_accessor(db, "record_ticket_autoclose_reminder")
    if recorder is None:
        return False
    try:
        return bool(await recorder(str(guild_id), str(ticket_id),
                                   str(channel_id), float(now_epoch)))
    except Exception:
        log.debug("ticket autoclose reminder record failed (ticket=%s)",
                  ticket_id, exc_info=True)
        return False


def _coerce_epoch(value):
    """Float epoch from a number/numeric string, else None (never a Mock)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


async def _get_autoclose_warned_at(db, guild_id, ticket_id):
    """Warning timestamp (``reminded_at_epoch``) for a ticket, or None.

    Prefers a dedicated accessor when the DB provides one; otherwise
    reads the existing ``ticket_autoclose_reminders`` row directly
    (storage unchanged). Unknown/unavailable reads return None and
    the caller must not close on grace grounds it cannot prove.
    """
    getter = _coroutine_accessor(db, "get_ticket_autoclose_reminder")
    if getter is not None:
        try:
            result = await getter(str(guild_id), str(ticket_id))
        except Exception:
            log.debug("ticket autoclose warning lookup failed (ticket=%s)",
                      ticket_id, exc_info=True)
            return None
        epoch = _coerce_epoch(result)
        if epoch is not None:
            return epoch
        epoch = _coerce_epoch(_col(result, "reminded_at_epoch"))
        if epoch is not None:
            return epoch
        if result is not None:
            return None
    fetcher = getattr(db, "fetchone", None)
    if not inspect.iscoroutinefunction(fetcher):
        return None
    try:
        row = await fetcher(
            "SELECT reminded_at_epoch FROM ticket_autoclose_reminders "
            "WHERE guild_id=? AND ticket_id=?",
            str(guild_id), str(ticket_id),
        )
    except Exception:
        log.debug("ticket autoclose warning lookup failed (ticket=%s)",
                  ticket_id, exc_info=True)
        return None
    return _coerce_epoch(_col(row, "reminded_at_epoch"))


async def _clear_autoclose_warning(db, guild_id, ticket_id) -> bool:
    """Drop a ticket's auto-close warning claim; True when cleared.

    Called when a human replies after the warning, so a later
    silence episode earns a fresh warning instead of closing on
    the strength of the superseded one. Best-effort, never raises.
    """
    for name in ("clear_ticket_autoclose_reminder",
                 "reset_ticket_autoclose_reminder",
                 "delete_ticket_autoclose_reminder"):
        clearer = _coroutine_accessor(db, name)
        if clearer is not None:
            try:
                await clearer(str(guild_id), str(ticket_id))
                return True
            except Exception:
                log.debug("ticket autoclose warning clear failed (ticket=%s)",
                          ticket_id, exc_info=True)
                return False
    executor = getattr(db, "execute", None)
    if not inspect.iscoroutinefunction(executor):
        return False
    try:
        await executor(
            "DELETE FROM ticket_autoclose_reminders "
            "WHERE guild_id=? AND ticket_id=?",
            str(guild_id), str(ticket_id),
        )
        return True
    except Exception:
        log.debug("ticket autoclose warning clear failed (ticket=%s)",
                  ticket_id, exc_info=True)
        return False


async def _load_ticket_pre_form(db, guild_id, category_id):
    """Return ``{"form_id", "title", "questions"}`` for a category, or None.

    None (the historical plain opening flow) when the DB has no
    pre-form accessor, no form is bound to the category, the bound
    form no longer exists, or it has no usable questions. At most
    ``MAX_PRE_FORM_QUESTIONS`` questions are returned.
    """
    getter = _coroutine_accessor(db, "get_ticket_pre_form")
    if getter is None or category_id in (None, ""):
        return None
    try:
        form_id = await getter(str(guild_id), str(category_id))
    except Exception:
        log.debug("ticket pre-form lookup failed (guild=%s)", guild_id, exc_info=True)
        return None
    if not form_id:
        return None
    try:
        form_row = await db.fetchone(
            "SELECT form_id, title FROM custom_forms WHERE form_id=? AND guild_id=?",
            str(form_id), str(guild_id),
        )
        if form_row is None:
            return None
        rows = await db.fetchall(
            "SELECT question_text FROM form_questions WHERE form_id=? AND guild_id=?",
            str(form_id), str(guild_id),
        )
    except Exception:
        log.debug("ticket pre-form questions lookup failed (form=%s)", form_id, exc_info=True)
        return None
    questions = []
    for row in rows or []:
        text = str(_col(row, "question_text") or "").strip()
        if text:
            questions.append(text)
    questions = questions[:MAX_PRE_FORM_QUESTIONS]
    if not questions:
        return None
    return {
        "form_id": str(form_id),
        "title": str(_col(form_row, "title") or form_id),
        "questions": questions,
    }


async def ticket_close_authorized(interaction, db) -> bool:
    """Ticket close authorization: ticket owner, claiming staff, support
    role/users, or administrators. Fail-closed (False) on DB errors."""
    user = getattr(interaction, "user", None)
    guild = getattr(interaction, "guild", None)
    channel = getattr(interaction, "channel", None)
    if user is None or guild is None or channel is None or db is None:
        return False
    if getattr(user.guild_permissions, "administrator", False):
        return True
    try:
        active = await db.fetchone(
            "SELECT * FROM active_tickets WHERE channel_id=?", str(channel.id)
        )
        owner_id = _col(active, "owner_id")
        claimed_by = _col(active, "claimed_by")
        if owner_id is None and getattr(channel, "topic", None) and str(channel.topic).isdigit():
            owner_id = channel.topic
        if str(user.id) in {str(v) for v in (owner_id, claimed_by) if v is not None}:
            return True
        settings = await db.fetchone(
            "SELECT * FROM ticket_settings WHERE guild_id=?", str(guild.id)
        )
        if settings:
            if str(user.id) in _parse_id_list(_col(settings, "support_user_ids")):
                return True
            support_roles = set(_parse_id_list(_col(settings, "support_role_id")))
            user_roles = {str(r.id) for r in (getattr(user, "roles", None) or [])}
            return bool(support_roles & user_roles)
    except Exception:
        log.warning("ticket_close_authorized query failed; access denied", exc_info=True)
        return False
    return False


def _ticket_view_db(view, interaction):
    cog = getattr(view, "cog", None)
    bot = getattr(cog, "bot", None) if cog is not None else None
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        db = getattr(getattr(interaction, "client", None), "db", None)
    return db


async def generate_html_transcript(channel, bot, locale=None):
    loc = _loc(locale)
    # A simple but clean HTML template
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>{t("ticket.transcript_doc_title", loc, channel=channel.name)}</title>
        <style>
            body {{ background-color: #36393f; color: #dcddde; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 20px; }}
            .message {{ display: flex; margin-bottom: 20px; }}
            .avatar {{ width: 40px; height: 40px; border-radius: 50%; margin-right: 15px; object-fit: cover; }}
            .content {{ display: flex; flex-direction: column; }}
            .header {{ display: flex; align-items: baseline; }}
            .username {{ font-weight: 600; color: #fff; margin-right: 10px; font-size: 1.1em; }}
            .timestamp {{ font-size: 0.8em; color: #72767d; }}
            .text {{ margin-top: 5px; line-height: 1.4; word-wrap: break-word; }}
            .attachment {{ margin-top: 5px; max-width: 400px; border-radius: 5px; }}
        </style>
    </head>
    <body>
        <h2>{t("ticket.transcript_heading", loc, channel=channel.name)}</h2>
        <hr style="border: 1px solid #42464D; margin-bottom: 20px;">
    """
    
    try:
        async for m in channel.history(limit=1000, oldest_first=True):
            msg_time = m.created_at.strftime("%Y-%m-%d %H:%M:%S")
            content = m.clean_content.replace('\n', '<br>')
            avatar_url = m.author.display_avatar.url if m.author.display_avatar else "https://cdn.discordapp.com/embed/avatars/0.png"
            
            attachments_html = ""
            for a in m.attachments:
                if a.content_type and a.content_type.startswith("image/"):
                    try:
                        img_bytes = await a.read()
                        b64 = base64.b64encode(img_bytes).decode('utf-8')
                        attachments_html += f'<br><img src="data:{a.content_type};base64,{b64}" class="attachment">'
                    except Exception:
                        attachments_html += f'<br><a href="{a.url}" style="color: #00aff4;">[{t("ticket.transcript_image_failed", loc)}]</a>'
                else:
                    attachments_html += f'<br><a href="{a.url}" style="color: #00aff4;">{t("ticket.transcript_attachment", loc, filename=a.filename)}</a>'
            
            html += f"""
            <div class="message">
                <img src="{avatar_url}" class="avatar">
                <div class="content">
                    <div class="header">
                        <span class="username">{m.author.display_name}</span>
                        <span class="timestamp">{msg_time}</span>
                    </div>
                    <div class="text">{content}{attachments_html}</div>
                </div>
            </div>
            """
    except Exception:
        log.exception("Could not read transcript channel history (channel=%s)", getattr(channel, "id", "?"))

    html += "</body></html>"
    return html


class TicketReasonModal(discord.ui.Modal):
    reason = discord.ui.TextInput(
        label=t("ticket.modal_reason_label", "tr"),
        style=discord.TextStyle.paragraph,
        placeholder=t("ticket.modal_reason_placeholder", "tr"),
        required=True,
        max_length=1000
    )

    def __init__(self, cog, guild, category, support_roles, support_users, admin_roles, ticket_counter, locale=None, pre_form_answers=None, pre_form_title=None):
        loc = _loc(locale)
        super().__init__(title=t("ticket.modal_title", loc))
        self.locale = loc
        self.reason.label = t("ticket.modal_reason_label", loc)
        self.reason.placeholder = t("ticket.modal_reason_placeholder", loc)
        self.cog = cog
        self.guild = guild
        self.category = category
        self.support_roles = support_roles
        self.support_users = support_users
        self.admin_roles = admin_roles
        self.ticket_counter = ticket_counter
        # GAP-G9R: answers collected by the pre-ticket form modal that
        # ran before this reason modal; posted into the new channel.
        self.pre_form_answers = list(pre_form_answers or [])
        self.pre_form_title = pre_form_title

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        db = getattr(getattr(self.cog, "bot", None), "db", None)
        loc = await _resolve_loc(db, interaction, fallback=self.locale)
        user = interaction.user
        g_id = str(self.guild.id)
        
        # Check active tickets
        active = await self.cog.bot.db.fetchall("SELECT ticket_id FROM active_tickets WHERE guild_id=? AND owner_id=? AND status='open'", g_id, str(user.id))
        if len(active) >= 3:
            return await interaction.followup.send(t("ticket.modal_max_active", loc, limit=3), ephemeral=True)
            
        ticket_num = self.ticket_counter + 1
        ticket_id = f"{ticket_num:03d}-{user.name}"
        
        # Update counter
        await self.cog.bot.db.execute("UPDATE ticket_settings SET ticket_counter=? WHERE guild_id=?", ticket_num, g_id)
        
        overwrites = {
            self.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            self.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }

        for role in self.support_roles:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            
        for member in self.support_users:
            overwrites[member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            
        for role in self.admin_roles:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        try:
            ticket_channel = await self.guild.create_text_channel(
                name=ticket_id,
                category=self.category,
                overwrites=overwrites,
                topic=str(user.id), # keeping user ID in topic as fallback
                reason=f"Ticket opened by {user.name}"
            )
        except Exception as e:
            log.exception("Ticket channel could not be created (guild=%s, user=%s)", g_id, user.id)
            return await interaction.followup.send(t("ticket.modal_channel_error", loc), ephemeral=True)

        await self.cog.bot.db.execute(
            "INSERT INTO active_tickets (ticket_id, guild_id, channel_id, owner_id, reason, status) VALUES (?, ?, ?, ?, ?, ?)",
            ticket_id, g_id, str(ticket_channel.id), str(user.id), self.reason.value, 'open'
        )

        if hasattr(self.cog.bot, "db"):
            await self.cog.bot.db.log_db_event(
                guild_id=g_id,
                event_type="ticket_create",
                setting_key="ticket_create_on",
                user_id=str(user.id),
                details={
                    "username": str(user.id),
                    "text": t("ticket.log_created", loc, category=(self.category.name if self.category else t("ticket.log_none", loc)), reason=self.reason.value)
                },
                channel_id=str(ticket_channel.id)
            )

        await interaction.followup.send(t("ticket.modal_created", loc, channel=ticket_channel.mention), ephemeral=True)

        mentions = " ".join([r.mention for r in self.support_roles] + [m.mention for m in self.support_users])
        if not mentions:
            mentions = t("ticket.mentions_fallback", loc)
            
        embed = standard_embed(
            title=t("ticket.opened_title", loc, ticket_id=ticket_id),
            description=t("ticket.opened_description", loc, user=user.mention, mentions=mentions, reason=self.reason.value),
            color=discord.Color.blue(),
            thumbnail_url=user.display_avatar.url if user.display_avatar else None,
            footer=t("ticket.opened_footer", loc),
        )
        close_view = TicketCloseView(self.cog, ticket_id, locale=loc)
        await ticket_channel.send(content=f"{user.mention}", embed=embed, view=close_view)

        if self.pre_form_answers:
            answers_embed = standard_embed(
                title=t("ticket.preform_answers_title", loc, title=self.pre_form_title or ""),
                color=discord.Color.blue(),
                footer=t("ticket.opened_footer", loc),
                fields=[
                    (str(question)[:256], str(answer)[:1024] or "—", False)
                    for question, answer in self.pre_form_answers
                ],
            )
            await ticket_channel.send(embed=answers_embed)


# ── UX-D ticket member management: button -> UserSelect -> confirmation ──────

class TicketMemberConfirmView(discord.ui.View):
    """Add/remove member confirmation; permission is re-verified at confirm time."""

    def __init__(self, cog, owner_id: int, action: str, member_id: int, locale=None) -> None:
        super().__init__(timeout=120)
        self.locale = _loc(locale)
        _set_button_labels(self, {
            "ticket_member_confirm_btn": t("ticket.member_confirm_button", self.locale),
            "ticket_member_cancel_btn": t("ticket.member_cancel_button", self.locale),
        })
        self.cog = cog
        self.owner_id = owner_id
        self.action = action  # "add" | "remove"
        self.member_id = member_id
        self._done = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(t("ticket.member_only_initiator", self.locale), ephemeral=True)
            return False
        return True

    async def _finish(self, interaction, text: str) -> None:
        self._done = True
        for child in self.children:
            child.disabled = True
        try:
            await interaction.message.edit(view=self)
        except discord.HTTPException:
            pass
        await interaction.followup.send(text, ephemeral=True)

    @discord.ui.button(label=t("ticket.member_confirm_button", "tr"), emoji="✅", style=discord.ButtonStyle.success, custom_id="ticket_member_confirm_btn")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        if self._done:
            return await interaction.followup.send(t("ticket.confirm_already_used", loc), ephemeral=True)
        cog = self.cog or interaction.client.get_cog("Tickets")
        if cog is None or interaction.guild is None or interaction.channel is None:
            return await interaction.followup.send(t("ticket.panel_not_found", loc), ephemeral=True)
        if not await cog._can_manage_ticket(interaction.guild, interaction.channel, interaction.user):
            return await interaction.followup.send(t("ticket.no_permission_manage", loc), ephemeral=True)
        member = interaction.guild.get_member(self.member_id)
        if member is None:
            return await interaction.followup.send(t("ticket.member_not_found", loc), ephemeral=True)
        # UX-I: claim the confirmation after re-verification, BEFORE executing;
        # a second concurrent click (or a Cancel race) cannot replay it.
        if self._done:
            return await interaction.followup.send(t("ticket.confirm_already_used", loc), ephemeral=True)
        self._done = True
        if self.action == "add":
            await interaction.channel.set_permissions(member, view_channel=True, send_messages=True, read_message_history=True)
            text = t("ticket.member_added", loc, member=member.mention)
        else:
            await interaction.channel.set_permissions(member, overwrite=None)
            text = t("ticket.member_removed", loc, member=member.mention)
        await self._finish(interaction, text)

    @discord.ui.button(label=t("ticket.member_cancel_button", "tr"), emoji="❌", style=discord.ButtonStyle.danger, custom_id="ticket_member_cancel_btn")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        if self._done:
            return await interaction.followup.send(t("ticket.confirm_already_used", loc), ephemeral=True)
        await self._finish(interaction, t("ticket.member_cancelled", loc))


class TicketMemberSelectView(discord.ui.View):
    """Picks the member to add/remove via a UserSelect."""

    def __init__(self, cog, owner_id: int, action: str, locale=None) -> None:
        super().__init__(timeout=120)
        self.locale = _loc(locale)
        self.cog = cog
        self.owner_id = owner_id
        self.action = action
        self.user_select = discord.ui.UserSelect(placeholder=t("ticket.member_select_placeholder", self.locale), min_values=1, max_values=1)
        self.user_select.callback = self._on_select
        self.add_item(self.user_select)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(t("ticket.member_select_only_initiator", self.locale), ephemeral=True)
            return False
        return True

    async def _on_select(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        member = self.user_select.values[0]
        prompt_key = "ticket.member_confirm_add_prompt" if self.action == "add" else "ticket.member_confirm_remove_prompt"
        view = TicketMemberConfirmView(self.cog, self.owner_id, self.action, member.id, locale=loc)
        await interaction.followup.send(
            t(prompt_key, loc, member=member.display_name),
            view=view, ephemeral=True,
        )


class TicketCloseView(discord.ui.View):
    def __init__(self, cog: "Tickets", ticket_id: str = None, locale=None) -> None:
        super().__init__(timeout=None)
        self.locale = _loc(locale)
        _set_button_labels(self, {
            "claim_ticket_btn": t("ticket.claim_button", self.locale),
            "close_ticket_btn": t("ticket.close_button", self.locale),
            "add_member_ticket_btn": t("ticket.add_member_button", self.locale),
            "remove_member_ticket_btn": t("ticket.remove_member_button", self.locale),
        })
        self.cog = cog
        self.ticket_id = ticket_id

    @discord.ui.button(
        label=t("ticket.claim_button", "tr"),
        style=discord.ButtonStyle.primary,
        custom_id="claim_ticket_btn",
    )
    async def claim_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await interaction.response.defer()
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        channel = interaction.channel
        guild = interaction.guild
        g_id = str(guild.id)
        
        # Check if already claimed
        active = await self.cog.bot.db.fetchone("SELECT * FROM active_tickets WHERE channel_id=?", str(channel.id))
        if not active:
            return await interaction.followup.send(t("ticket.claim_not_found", loc), ephemeral=True)
        
        if active["claimed_by"]:
            return await interaction.followup.send(t("ticket.claim_already", loc, user_id=active['claimed_by']), ephemeral=True)

        settings = await self.cog.bot.db.fetchone("SELECT support_role_id, support_user_ids FROM ticket_settings WHERE guild_id=?", g_id)
        
        is_support = False
        support_roles_list = []
        support_users_list = []
        if settings:
            if "support_user_ids" in settings.keys() and settings["support_user_ids"]:
                try:
                    import json
                    parsed_u = json.loads(settings["support_user_ids"])
                    if isinstance(parsed_u, list):
                        support_users_list = parsed_u
                        if str(interaction.user.id) in parsed_u:
                            is_support = True
                except Exception: pass
            if "support_role_id" in settings.keys() and settings["support_role_id"]:
                try:
                    import json
                    parsed_r = json.loads(settings["support_role_id"])
                    if isinstance(parsed_r, list):
                        support_roles_list = parsed_r
                        for r_id in parsed_r:
                            role = guild.get_role(int(r_id))
                            if role and role in interaction.user.roles:
                                is_support = True
                    else:
                        support_roles_list = [settings["support_role_id"]]
                        role = guild.get_role(int(settings["support_role_id"]))
                        if role and role in interaction.user.roles: is_support = True
                except Exception:
                    support_roles_list = [settings["support_role_id"]]
                    role = guild.get_role(int(settings["support_role_id"]))
                    if role and role in interaction.user.roles: is_support = True
        
        is_admin = interaction.user.guild_permissions.administrator
        
        if not (is_support or is_admin):
            return await interaction.followup.send(t("ticket.claim_no_permission", loc), ephemeral=True)
            
        # Update permissions: clear support roles/users from the channel
        for r_id in support_roles_list:
            role = guild.get_role(int(r_id))
            if role: await channel.set_permissions(role, overwrite=None)
        for u_id in support_users_list:
            user_obj = guild.get_member(int(u_id))
            if user_obj: await channel.set_permissions(user_obj, overwrite=None)
            
        await channel.set_permissions(interaction.user, view_channel=True, send_messages=True, read_message_history=True)
        
        # Update the DB
        await self.cog.bot.db.execute("UPDATE active_tickets SET claimed_by=? WHERE ticket_id=? AND guild_id=?", str(interaction.user.id), active["ticket_id"], g_id)
        
        if hasattr(self.cog.bot, "db"):
            await self.cog.bot.db.log_db_event(
                guild_id=g_id,
                event_type="ticket_claim",
                setting_key="ticket_create_on", # Using ticket_create_on as the toggle for simplicity
                user_id=str(interaction.user.id),
                details={
                    "username": str(interaction.user.id),
                    "text": t("ticket.log_claimed", loc, ticket_id=active['ticket_id'], user=interaction.user.mention)
                },
                channel_id=str(channel.id)
            )
        
        button.disabled = True
        button.style = discord.ButtonStyle.secondary
        button.label = t("ticket.claimed_button_label", loc)
        await interaction.message.edit(view=self)
        
        await channel.send(t("ticket.claimed_message", loc, user=interaction.user.mention))

    @discord.ui.button(
        label=t("ticket.close_button", "tr"),
        style=discord.ButtonStyle.danger,
        emoji="🔒",
        custom_id="close_ticket_btn",
    )
    async def close_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        if not await ticket_close_authorized(interaction, _ticket_view_db(self, interaction)):
            return await interaction.response.send_message(
                t("ticket.close_no_permission", loc), ephemeral=True
            )
        confirm_view = TicketConfirmCloseView(self.cog, locale=loc)
        await interaction.response.send_message(
            t("ticket.close_confirm_prompt", loc),
            view=confirm_view,
            ephemeral=True,
        )


    async def _open_member_select(self, interaction: discord.Interaction, action: str) -> None:
        cog = self.cog or interaction.client.get_cog("Tickets")
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        if cog is None or interaction.guild is None or interaction.channel is None:
            return await interaction.response.send_message(t("ticket.panel_not_found", loc), ephemeral=True)
        if not await cog._can_manage_ticket(interaction.guild, interaction.channel, interaction.user):
            return await interaction.response.send_message(t("ticket.no_permission_manage", loc), ephemeral=True)
        view = TicketMemberSelectView(cog, interaction.user.id, action, locale=loc)
        await interaction.response.send_message(t("ticket.member_select_prompt", loc), view=view, ephemeral=True)

    @discord.ui.button(
        label=t("ticket.add_member_button", "tr"),
        style=discord.ButtonStyle.secondary,
        emoji="👤",
        custom_id="add_member_ticket_btn",
    )
    async def add_member(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._open_member_select(interaction, "add")

    @discord.ui.button(
        label=t("ticket.remove_member_button", "tr"),
        style=discord.ButtonStyle.secondary,
        emoji="🚪",
        custom_id="remove_member_ticket_btn",
    )
    async def remove_member(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._open_member_select(interaction, "remove")


class TicketConfirmCloseView(discord.ui.View):
    def __init__(self, cog: "Tickets", locale=None) -> None:
        super().__init__(timeout=None)
        self.locale = _loc(locale)
        _set_button_labels(self, {
            "confirm_close_btn": t("ticket.confirm_close_button", self.locale),
            "cancel_close_btn": t("ticket.cancel_close_button", self.locale),
        })
        self.cog = cog

    @discord.ui.button(
        label=t("ticket.confirm_close_button", "tr"),
        style=discord.ButtonStyle.danger,
        custom_id="confirm_close_btn",
    )
    async def confirm_close(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        if not await ticket_close_authorized(interaction, _ticket_view_db(self, interaction)):
            return await interaction.response.send_message(
                t("ticket.close_no_permission", loc), ephemeral=True
            )
        await interaction.response.defer()

        channel = interaction.channel
        guild = interaction.guild
        g_id = str(guild.id)
        
        active_ticket = await self.cog.bot.db.fetchone("SELECT * FROM active_tickets WHERE channel_id=?", str(channel.id))
        
        html_content = await generate_html_transcript(channel, self.cog.bot, locale=loc)
        
        owner_id = None
        ticket_id = channel.name
        if active_ticket:
            owner_id = int(active_ticket["owner_id"])
            ticket_id = active_ticket["ticket_id"]
        elif channel.topic and channel.topic.isdigit():
            owner_id = int(channel.topic)
            
        owner = guild.get_member(owner_id) if owner_id else None

        # DM Owner
        if owner:
            try:
                embed_dm = standard_embed(
                    title=t("ticket.closed_dm_title", loc),
                    description=t("ticket.closed_dm_description", loc, guild=guild.name, ticket_id=ticket_id),
                    color=discord.Color.red(),
                    thumbnail_url=guild.icon.url if guild.icon else None,
                    footer=t("ticket.footer_support", loc),
                )
                transcript_file = discord.File(
                    io.BytesIO(html_content.encode("utf-8")), 
                    filename=f"transcript-{ticket_id}.html"
                )
                await owner.send(embed=embed_dm, file=transcript_file)
            except Exception:
                log.warning("Transcript DM send failed (ticket_id=%s)", ticket_id, exc_info=True)

        # Log channel
        settings = await self.cog.bot.db.fetchone("SELECT log_channel_id FROM ticket_settings WHERE guild_id=?", g_id)
        if settings and settings["log_channel_id"]:
            log_chan = guild.get_channel(int(settings["log_channel_id"]))
            if log_chan:
                try:
                    embed_log = standard_embed(
                        title=t("ticket.closed_log_title", loc),
                        description=t("ticket.closed_log_description", loc, ticket_id=ticket_id, owner=f"<@{owner_id}>", closer=interaction.user.mention),
                        color=discord.Color.dark_gray(),
                        thumbnail_url=guild.icon.url if guild.icon else None,
                        footer=t("ticket.footer_records", loc),
                    )
                    transcript_file = discord.File(
                        io.BytesIO(html_content.encode("utf-8")), 
                        filename=f"transcript-{ticket_id}.html"
                    )
                    await log_chan.send(embed=embed_log, file=transcript_file)
                except Exception:
                    log.warning("Transcript send to log channel failed (ticket_id=%s log_chan=%s)", ticket_id, getattr(log_chan, "id", log_chan), exc_info=True)

        # Update DB status
        if active_ticket:
            await self.cog.bot.db.execute("UPDATE active_tickets SET status='closed' WHERE ticket_id=? AND guild_id=?", ticket_id, g_id)

        # GAP-B2 depth slice: archive the closure and offer the owner the
        # one-shot satisfaction rating by DM. Both are best-effort and
        # must never break (or add warning-level noise to) the close flow.
        db = getattr(self.cog.bot, "db", None)
        await _archive_closed_ticket(
            db, guild, channel, ticket_id, owner_id,
            interaction.user.id, _col(active_ticket, "reason"),
        )
        if owner:
            depth = await _ticket_depth_settings(db, g_id)
            if depth["rating_enabled"]:
                try:
                    rating_embed = standard_embed(
                        title=t("ticket.rating_dm_title", loc),
                        description=t("ticket.rating_dm_description", loc, ticket_id=ticket_id),
                        color=discord.Color.yellow(),
                        thumbnail_url=guild.icon.url if guild.icon else None,
                        footer=t("ticket.footer_support", loc),
                    )
                    rating_message = await owner.send(
                        embed=rating_embed,
                        view=TicketRateView(self.cog.bot, locale=loc),
                    )
                    setter = _coroutine_accessor(db, "set_ticket_rating_message")
                    if setter is not None and rating_message is not None:
                        await setter(g_id, ticket_id, str(rating_message.id))
                except Exception:
                    log.debug("Ticket rating DM send failed (ticket_id=%s)", ticket_id, exc_info=True)

        if hasattr(self.cog.bot, "db"):
            await self.cog.bot.db.log_db_event(
                guild_id=g_id,
                event_type="ticket_close",
                setting_key="ticket_close_on",
                user_id=str(interaction.user.id),
                details={
                    "username": str(interaction.user.id),
                    "text": t("ticket.log_closed", loc, ticket_id=ticket_id, owner_id=owner_id) if owner_id else t("ticket.log_closed_no_owner", loc, ticket_id=ticket_id)
                },
                channel_id=str(channel.id)
            )

        await channel.send(t("ticket.channel_deleting", loc))
        await asyncio.sleep(5)
        try:
            await channel.delete(reason=f"Ticket closed by {interaction.user.name}")
        except Exception:
            pass

    @discord.ui.button(
        label=t("ticket.cancel_close_button", "tr"),
        style=discord.ButtonStyle.secondary,
        custom_id="cancel_close_btn",
    )
    async def cancel_close(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        if not await ticket_close_authorized(interaction, _ticket_view_db(self, interaction)):
            return await interaction.response.send_message(
                t("ticket.confirm_no_permission", loc), ephemeral=True
            )
        await interaction.message.delete()


class TicketRateView(discord.ui.View):
    """One-shot 1-5 satisfaction buttons sent to the ticket owner by DM.

    Persistent (``timeout=None``) with static custom ids, mirroring the
    polls pattern: a generic instance is registered at cog load so the
    buttons keep working after a restart, and the handler resolves the
    ticket from the archive row keyed by this DM message's id. Only the
    ticket owner may vote and the DB write is conditional on no rating
    being stored yet, so a vote can be cast exactly once.
    """

    def __init__(self, bot=None, locale=None) -> None:
        super().__init__(timeout=None)
        self.locale = _loc(locale)
        self.bot = bot
        for value in range(1, 6):
            button = discord.ui.Button(
                label=str(value),
                emoji="⭐",
                style=discord.ButtonStyle.primary,
                custom_id=f"ticket_rate_{value}",
            )
            button.callback = self._make_callback(value)
            self.add_item(button)

    def _make_callback(self, value: int):
        async def _rate_callback(interaction: discord.Interaction) -> None:
            await _handle_ticket_rating(self.bot, interaction, value)

        return _rate_callback


async def _handle_ticket_rating(bot, interaction, rating_value) -> None:
    """Record the owner's one-shot rating from the DM buttons."""
    db = getattr(bot, "db", None) if bot is not None else None
    loc = await _resolve_loc(db, interaction, fallback="tr")
    message = getattr(interaction, "message", None)
    row = None
    getter = _coroutine_accessor(db, "get_ticket_by_rating_message")
    if getter is not None and message is not None:
        try:
            row = await getter(str(message.id))
        except Exception:
            log.debug("ticket rating lookup failed (message=%s)",
                      getattr(message, "id", None), exc_info=True)
    if not row:
        return await interaction.response.send_message(
            t("ticket.rating_unavailable", loc), ephemeral=True
        )
    if str(interaction.user.id) != str(row.get("owner_id")):
        return await interaction.response.send_message(
            t("ticket.rating_only_owner", loc), ephemeral=True
        )
    if row.get("rating") is not None:
        return await interaction.response.send_message(
            t("ticket.rating_already", loc), ephemeral=True
        )
    rater = _coroutine_accessor(db, "rate_ticket")
    stored = False
    if rater is not None:
        try:
            stored = bool(await rater(row["guild_id"], row["ticket_id"],
                                      row["owner_id"], rating_value))
        except Exception:
            log.debug("ticket rating write failed (ticket=%s)",
                      row.get("ticket_id"), exc_info=True)
    if not stored:
        return await interaction.response.send_message(
            t("ticket.rating_already", loc), ephemeral=True
        )
    stars = "⭐" * int(rating_value)
    await interaction.response.send_message(
        t("ticket.rating_saved", loc, rating=rating_value, stars=stars),
        ephemeral=True,
    )
    try:
        await message.edit(view=None)
    except Exception:
        log.debug("ticket rating buttons could not be removed (ticket=%s)",
                  row.get("ticket_id"), exc_info=True)


async def _send_ticket_view_error(interaction, locale) -> None:
    """FIX-R2-A2: send a single ephemeral generic-error embed.

    Raw error text NEVER reaches the user; only the existing
    errors.unexpected_* keys are used. When the error followup itself
    fails, the secondary error is logged and swallowed.
    """
    embed = error_embed(t("errors.unexpected_title", locale), t("errors.unexpected_body", locale))
    try:
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)
    except Exception:
        log.exception("ticket open view: could not send the generic error message")


class TicketPreFormModal(discord.ui.Modal):
    """GAP-G9R: the category's pre-ticket question form.

    Shows the bound forms-engine form's questions (at most five, the
    Discord modal limit) before the reason modal. On submit the
    answers are carried by ``TicketPreFormContinueView`` into
    ``TicketReasonModal``; nothing is published anywhere else.
    """

    def __init__(self, cog, guild, category, support_roles, support_users,
                 admin_roles, ticket_counter, pre_form, locale=None):
        loc = _loc(locale)
        title = str((pre_form or {}).get("title") or "")[:45]
        super().__init__(title=title or t("ticket.preform_answers_title", loc, title=""))
        self.locale = loc
        self.cog = cog
        self.guild = guild
        self.category = category
        self.support_roles = support_roles
        self.support_users = support_users
        self.admin_roles = admin_roles
        self.ticket_counter = ticket_counter
        self.pre_form = dict(pre_form or {})
        self.questions = list(self.pre_form.get("questions") or [])[:MAX_PRE_FORM_QUESTIONS]
        self.inputs = []
        for question in self.questions:
            text_input = discord.ui.TextInput(
                label=str(question)[:45],
                style=discord.TextStyle.paragraph,
                required=True,
                max_length=1000,
            )
            self.inputs.append(text_input)
            self.add_item(text_input)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        db = getattr(getattr(self.cog, "bot", None), "db", None)
        loc = await _resolve_loc(db, interaction, fallback=self.locale)
        answers = [
            (question, self.inputs[index].value)
            for index, question in enumerate(self.questions)
        ]
        view = TicketPreFormContinueView(
            self.cog, interaction.user.id, self.guild, self.category,
            self.support_roles, self.support_users, self.admin_roles,
            self.ticket_counter, answers,
            pre_form_title=self.pre_form.get("title"), locale=loc,
        )
        await interaction.followup.send(
            t("ticket.preform_continue_body", loc),
            view=view, ephemeral=True,
        )


class TicketPreFormContinueView(discord.ui.View):
    """Owner-only bridge from the pre-form answers to the reason modal.

    A modal submission cannot open the next modal directly, so the
    pre-form submit posts this ephemeral button; its callback is the
    first response of a fresh interaction and may ``send_modal``.
    """

    def __init__(self, cog, owner_id, guild, category, support_roles,
                 support_users, admin_roles, ticket_counter, answers,
                 pre_form_title=None, locale=None):
        super().__init__(timeout=300)
        self.locale = _loc(locale)
        _set_button_labels(self, {
            "ticket_preform_continue_btn": t("ticket.preform_continue_button", self.locale),
        })
        self.cog = cog
        self.owner_id = owner_id
        self.guild = guild
        self.category = category
        self.support_roles = support_roles
        self.support_users = support_users
        self.admin_roles = admin_roles
        self.ticket_counter = ticket_counter
        self.answers = list(answers or [])
        self.pre_form_title = pre_form_title

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                t("ticket.preform_only_owner", self.locale), ephemeral=True)
            return False
        return True

    @discord.ui.button(
        label=t("ticket.preform_continue_button", "tr"),
        style=discord.ButtonStyle.primary,
        emoji="🎟️",
        custom_id="ticket_preform_continue_btn",
    )
    async def continue_to_reason(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        modal = TicketReasonModal(
            self.cog, self.guild, self.category, self.support_roles,
            self.support_users, self.admin_roles, self.ticket_counter,
            locale=self.locale,
            pre_form_answers=self.answers,
            pre_form_title=self.pre_form_title,
        )
        await interaction.response.send_modal(modal)


class TicketOpenView(discord.ui.View):
    def __init__(self, cog: "Tickets", locale=None) -> None:
        super().__init__(timeout=None)
        self.locale = _loc(locale)
        self._error_ix_id = None
        _set_button_labels(self, {"open_ticket_btn": t("ticket.open_button", self.locale)})
        self.cog = cog

    async def on_error(self, interaction: discord.Interaction, error_: Exception, item=None) -> None:
        # FIX-R2-A2: one ephemeral generic error; this persistent view is
        # NOT stopped, so the open button keeps working afterwards.
        log.error("ticket open view error", exc_info=error_)
        if getattr(self, "_error_ix_id", None) == id(interaction):
            return
        self._error_ix_id = id(interaction)
        await _send_ticket_view_error(interaction, self.locale)

    @discord.ui.button(
        label=t("ticket.open_button", "tr"),
        style=discord.ButtonStyle.blurple,
        emoji="🎟️",
        custom_id="open_ticket_btn",
    )
    async def open_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        guild = interaction.guild
        g_id = str(guild.id)
        loc = await _resolve_loc(_ticket_view_db(self, interaction), interaction, fallback=self.locale)
        
        settings = await self.cog.bot.db.fetchone("SELECT * FROM ticket_settings WHERE guild_id=?", g_id)
        if not settings:
            return await interaction.response.send_message(t("ticket.open_not_setup", loc), ephemeral=True)
            
        category_id = settings["category_id"]
        category = guild.get_channel(int(category_id)) if category_id else None
        
        support_roles = []
        if settings and settings["support_role_id"]:
            try:
                import json
                parsed = json.loads(settings["support_role_id"])
                if isinstance(parsed, list):
                    for r_id in parsed:
                        role = guild.get_role(int(r_id))
                        if role: support_roles.append(role)
                else:
                    role = guild.get_role(int(settings["support_role_id"]))
                    if role: support_roles.append(role)
            except Exception:
                role = guild.get_role(int(settings["support_role_id"]))
                if role: support_roles.append(role)

        support_users = []
        if "support_user_ids" in settings.keys() and settings["support_user_ids"]:
            try:
                import json
                parsed = json.loads(settings["support_user_ids"])
                if isinstance(parsed, list):
                    for u_id in parsed:
                        member = guild.get_member(int(u_id))
                        if member: support_users.append(member)
            except Exception:
                pass
        
        # Fetch admin roles
        admin_roles = []
        if settings and "admin_role_id" in settings.keys() and settings["admin_role_id"]:
            try:
                import json
                parsed = json.loads(settings["admin_role_id"])
                if isinstance(parsed, list):
                    for r_id in parsed:
                        role = guild.get_role(int(r_id))
                        if role: admin_roles.append(role)
                else:
                    role = guild.get_role(int(settings["admin_role_id"]))
                    if role: admin_roles.append(role)
            except Exception:
                role = guild.get_role(int(settings["admin_role_id"]))
                if role: admin_roles.append(role)
        
        ticket_counter = settings["ticket_counter"] or 0

        # GAP-G9R: a category-bound pre-form runs before the reason
        # modal. Without one (or without a usable form) the historical
        # direct reason-modal opening is unchanged.
        pre_form = await _load_ticket_pre_form(
            getattr(self.cog.bot, "db", None), g_id, category_id)
        if pre_form is not None:
            modal = TicketPreFormModal(
                self.cog, guild, category, support_roles, support_users,
                admin_roles, ticket_counter, pre_form, locale=loc)
            await interaction.response.send_modal(modal)
            return

        modal = TicketReasonModal(self.cog, guild, category, support_roles, support_users, admin_roles, ticket_counter, locale=loc)
        await interaction.response.send_modal(modal)


class Tickets(commands.Cog):
    category = "Destek ve İletişim"
    category_emoji = "🎫"
    """
    State-of-the-art server-scoped button ticket support system.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Destek ve İletişim"
        self.category_emoji = "🎫"
        self.bot = bot
        # Persistent template so rating buttons in DMs keep working
        # after a restart (polls precedent).
        try:
            bot.add_view(TicketRateView(bot))
        except Exception:
            log.debug("ticket rating view could not be registered", exc_info=True)


    async def cog_load(self) -> None:
        self.cleanup_task.start()

    def cog_unload(self) -> None:
        self.cleanup_task.cancel()

    @tasks.loop(minutes=30)
    async def cleanup_task(self):
        # Clean up ghost channels
        try:
            # 1. Clean up channels and records of closed tickets
            closed_tickets = await self.bot.db.fetchall("SELECT channel_id, guild_id, ticket_id FROM active_tickets WHERE status='closed'")
            for t in closed_tickets:
                guild = self.bot.get_guild(int(t["guild_id"]))
                if guild:
                    chan = guild.get_channel(int(t["channel_id"]))
                    if chan:
                        try:
                            await chan.delete(reason="Cleanup of ghost ticket channel")
                        except discord.NotFound:
                            pass
                        except Exception as e:
                            log.error(f"Failed to delete ghost channel {chan.id}: {e}")
                # Remove from db to not check again
                await self.bot.db.execute("DELETE FROM active_tickets WHERE ticket_id=? AND guild_id=?", t["ticket_id"], t["guild_id"])
                
            # 2. Clean up DB rows of open tickets deleted manually on Discord (right-click -> delete)
            open_tickets = await self.bot.db.fetchall("SELECT channel_id, guild_id, ticket_id FROM active_tickets WHERE status='open'")
            for t in open_tickets:
                guild = self.bot.get_guild(int(t["guild_id"]))
                if guild:
                    chan = guild.get_channel(int(t["channel_id"]))
                    if chan is None:
                        # Verify via fetch (may not be in cache)
                        try:
                            chan_test = await guild.fetch_channel(int(t["channel_id"]))
                        except discord.NotFound:
                            chan_test = None
                        except discord.Forbidden:
                            chan_test = True # Assume it exists when we lack permission
                        except Exception:
                            chan_test = True
                            
                        if chan_test is None:
                            await self.bot.db.execute("DELETE FROM active_tickets WHERE ticket_id=? AND guild_id=?", t["ticket_id"], t["guild_id"])
                            log.info(f"Cleaned up manually deleted ghost ticket: {t['ticket_id']}")
                            
        except Exception as e:
            log.error(f"Ticket cleanup error: {e}")

        # 3. GAP-B2: one-shot stale-ticket reminders (own guard so a
        # reminder failure never masks the cleanup outcome above).
        try:
            await self._remind_stale_tickets()
        except Exception:
            log.debug("ticket stale reminder pass failed", exc_info=True)

        # 4. GAP-G9R: inactivity auto-close (own guard, same reason).
        try:
            await self._autoclose_inactive_tickets()
        except Exception:
            log.debug("ticket autoclose pass failed", exc_info=True)

    async def _remind_stale_tickets(self) -> None:
        """Post the single stale reminder per over-age open ticket.

        The reminder claim is recorded before sending, so the same
        ticket is never reminded twice even if the send itself fails
        or the bot restarts between passes.
        """
        db = getattr(self.bot, "db", None)
        if db is None:
            return
        open_tickets = await db.fetchall(
            "SELECT channel_id, guild_id, ticket_id, owner_id "
            "FROM active_tickets WHERE status='open'"
        )
        now_epoch = time.time()
        guild_cache: dict = {}
        for row in open_tickets or []:
            g_id = str(_col(row, "guild_id"))
            if g_id not in guild_cache:
                guild_cache[g_id] = await _ticket_depth_settings(db, g_id)
            hours = guild_cache[g_id]["reminder_hours"]
            if hours <= 0:
                continue
            guild = self.bot.get_guild(int(g_id))
            if guild is None:
                continue
            channel = guild.get_channel(int(_col(row, "channel_id")))
            if channel is None:
                continue
            if not is_stale_ticket(_channel_opened_epoch(channel), now_epoch, hours):
                continue
            claimed = await _record_reminder_once(
                db, g_id, _col(row, "ticket_id"), _col(row, "channel_id"), now_epoch
            )
            if not claimed:
                continue
            loc = await _resolve_loc(db, guild_id=g_id, fallback="tr")
            support_mention = ""
            try:
                settings = await db.fetchone(
                    "SELECT support_role_id FROM ticket_settings WHERE guild_id=?", g_id
                )
                role_ids = _parse_id_list(_col(settings, "support_role_id"))
                if role_ids:
                    support_mention = f"<@&{role_ids[0]}>"
            except Exception:
                log.debug("ticket reminder support lookup failed (guild=%s)", g_id, exc_info=True)
            try:
                await channel.send(t(
                    "ticket.reminder_message", loc,
                    owner=f"<@{_col(row, 'owner_id')}>",
                    support=support_mention, hours=hours,
                ))
            except Exception:
                log.debug("ticket reminder send failed (ticket=%s)",
                          _col(row, "ticket_id"), exc_info=True)

    async def _autoclose_inactive_tickets(self) -> None:
        """Warn once per silence episode, then auto-close after grace.

        Timing semantics:
        * Inactivity is measured from the last *human* message
          (bot-authored warning/pin messages never count).
        * A ticket idle at least ``autoclose_hours`` first gets one
          warning for that episode (claimed in
          ``ticket_autoclose_reminders`` before sending) and is
          never closed on the warning pass itself.
        * It closes only when ``now >= last_human +
          autoclose_hours`` *and* ``now >= warned_at +
          autoclose_grace_hours`` (grace runs from the warning
          timestamp, not from absolute inactivity).
        * A human reply after the warning clears the claim, so a
          later silence episode gets a fresh warning.
        Unknown activity/warning time never closes.
        """
        db = getattr(self.bot, "db", None)
        if db is None or _coroutine_accessor(db, "record_ticket_autoclose_reminder") is None:
            return
        open_tickets = await db.fetchall(
            "SELECT channel_id, guild_id, ticket_id, owner_id, reason "
            "FROM active_tickets WHERE status='open'"
        )
        now_epoch = time.time()
        guild_cache: dict = {}
        for row in open_tickets or []:
            g_id = str(_col(row, "guild_id"))
            if g_id not in guild_cache:
                guild_cache[g_id] = await _ticket_depth_settings(db, g_id)
            settings = guild_cache[g_id]
            inactive_hours = settings["autoclose_hours"]
            if inactive_hours <= 0:
                continue
            try:
                guild = self.bot.get_guild(int(g_id))
                channel = guild.get_channel(int(_col(row, "channel_id"))) if guild else None
            except (TypeError, ValueError):
                continue
            if guild is None or channel is None:
                continue
            bot_id = getattr(getattr(guild, "me", None), "id", None)
            if not _is_digit_id(bot_id):
                bot_id = getattr(getattr(self.bot, "user", None), "id", None)
            if not _is_digit_id(bot_id):
                bot_id = None
            last_activity = await _channel_last_activity_epoch(channel, bot_id=bot_id)
            ticket_id = _col(row, "ticket_id")
            warned_at = await _get_autoclose_warned_at(db, g_id, ticket_id)
            if warned_at is not None and last_activity is not None \
                    and last_activity > warned_at:
                # A human replied after the warning: this silence
                # episode is over. Clear the claim so the next
                # episode gets its own warning.
                await _clear_autoclose_warning(db, g_id, ticket_id)
                warned_at = None
            if not is_inactive_ticket(last_activity, now_epoch, inactive_hours):
                continue
            loc = await _resolve_loc(db, guild_id=g_id, fallback="tr")
            if warned_at is None:
                claimed = await _record_autoclose_reminder_once(
                    db, g_id, ticket_id, _col(row, "channel_id"), now_epoch
                )
                if claimed:
                    support_mention = ""
                    try:
                        ticket_settings = await db.fetchone(
                            "SELECT support_role_id FROM ticket_settings WHERE guild_id=?", g_id
                        )
                        role_ids = _parse_id_list(_col(ticket_settings, "support_role_id"))
                        if role_ids:
                            support_mention = f"<@&{role_ids[0]}>"
                    except Exception:
                        log.debug("ticket autoclose support lookup failed (guild=%s)", g_id, exc_info=True)
                    try:
                        await channel.send(t(
                            "ticket.autoclose_warning_message", loc,
                            owner=f"<@{_col(row, 'owner_id')}>",
                            support=support_mention,
                            hours=inactive_hours,
                            grace=settings["autoclose_grace_hours"],
                        ))
                    except Exception:
                        log.debug("ticket autoclose warning send failed (ticket=%s)",
                                  _col(row, "ticket_id"), exc_info=True)
                    # Never close on the pass that sends the warning,
                    # however long the ticket was already idle.
                    continue
                # Claim already existed but its timestamp was not
                # readable above: re-read once. Still unknown means
                # grace cannot be proven — fail closed this pass.
                warned_at = await _get_autoclose_warned_at(db, g_id, ticket_id)
                if warned_at is None:
                    continue
                if last_activity is not None and last_activity > warned_at:
                    await _clear_autoclose_warning(db, g_id, ticket_id)
                    continue
            # Already warned for this episode and no human message
            # since (bot messages do not count): close only once
            # the grace window measured from the warning has elapsed.
            # The inactivity condition above already guarantees
            # now >= last_human + autoclose_hours.
            if now_epoch < warned_at + settings["autoclose_grace_hours"] * 3600:
                continue
            await self._close_ticket_automatically(db, guild, channel, row, loc)

    async def _close_ticket_automatically(self, db, guild, channel, row, loc) -> None:
        """Close one idle ticket with no interaction: archive + reap.

        Mirrors the confirm-close side effects that do not need a
        user interaction (transcript DM/log, status flip, archive
        record, close log event, channel notice and delete); the
        cleanup loop's closed-ticket sweep reaps the channel again
        if the direct delete fails.
        """
        g_id = str(guild.id)
        ticket_id = _col(row, "ticket_id") or getattr(channel, "name", None)
        try:
            owner_id = int(_col(row, "owner_id"))
        except (TypeError, ValueError):
            owner_id = None
        html_content = None
        try:
            html_content = await generate_html_transcript(channel, self.bot, locale=loc)
        except Exception:
            log.debug("ticket autoclose transcript failed (ticket=%s)", ticket_id, exc_info=True)
        owner = None
        if owner_id:
            try:
                owner = guild.get_member(owner_id)
            except Exception:
                owner = None
        if owner is not None and html_content:
            try:
                embed_dm = standard_embed(
                    title=t("ticket.closed_dm_title", loc),
                    description=t("ticket.closed_dm_description", loc, guild=guild.name, ticket_id=ticket_id),
                    color=discord.Color.red(),
                    thumbnail_url=guild.icon.url if getattr(guild, "icon", None) else None,
                    footer=t("ticket.footer_support", loc),
                )
                transcript_file = discord.File(
                    io.BytesIO(html_content.encode("utf-8")),
                    filename=f"transcript-{ticket_id}.html",
                )
                await owner.send(embed=embed_dm, file=transcript_file)
            except Exception:
                log.debug("ticket autoclose transcript DM failed (ticket=%s)", ticket_id, exc_info=True)
        try:
            settings = await db.fetchone(
                "SELECT log_channel_id FROM ticket_settings WHERE guild_id=?", g_id)
            log_channel_id = _col(settings, "log_channel_id")
            if log_channel_id and html_content:
                log_chan = guild.get_channel(int(log_channel_id))
                if log_chan is not None:
                    embed_log = standard_embed(
                        title=t("ticket.closed_log_title", loc),
                        description=t("ticket.closed_log_description", loc, ticket_id=ticket_id,
                                      owner=f"<@{owner_id}>", closer=t("ticket.autoclose_closer", loc)),
                        color=discord.Color.dark_gray(),
                        thumbnail_url=guild.icon.url if getattr(guild, "icon", None) else None,
                        footer=t("ticket.footer_records", loc),
                    )
                    transcript_file = discord.File(
                        io.BytesIO(html_content.encode("utf-8")),
                        filename=f"transcript-{ticket_id}.html",
                    )
                    await log_chan.send(embed=embed_log, file=transcript_file)
        except Exception:
            log.debug("ticket autoclose log send failed (ticket=%s)", ticket_id, exc_info=True)
        try:
            await db.execute(
                "UPDATE active_tickets SET status='closed' WHERE ticket_id=? AND guild_id=?",
                ticket_id, g_id)
        except Exception:
            log.debug("ticket autoclose status update failed (ticket=%s)", ticket_id, exc_info=True)
        me_id = getattr(getattr(guild, "me", None), "id", None)
        closer_id = me_id if str(me_id).isdigit() else None
        await _archive_closed_ticket(
            db, guild, channel, ticket_id, owner_id, closer_id, _col(row, "reason"))
        log_event = getattr(db, "log_db_event", None)
        if inspect.iscoroutinefunction(log_event):
            try:
                await log_event(
                    guild_id=g_id,
                    event_type="ticket_close",
                    setting_key="ticket_close_on",
                    user_id=str(closer_id) if closer_id else None,
                    details={
                        "username": str(closer_id) if closer_id else None,
                        "text": t("ticket.autoclose_log_closed", loc, ticket_id=ticket_id),
                    },
                    channel_id=str(channel.id),
                )
            except Exception:
                log.debug("ticket autoclose log event failed (ticket=%s)", ticket_id, exc_info=True)
        try:
            await channel.send(t("ticket.autoclose_closed_message", loc))
        except Exception:
            log.debug("ticket autoclose notice send failed (ticket=%s)", ticket_id, exc_info=True)
        await asyncio.sleep(5)
        try:
            await channel.delete(reason="Ticket auto-closed due to inactivity")
        except Exception:
            pass

    @cleanup_task.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    # ── Slash + prefix (hybrid) commands ──────────────────────────────────
    # One implementation serves both `/ticket ...` and `f.ticket ...`;
    # the prefix path is kept for backward compatibility.

    async def _member_is_staff(self, guild, member) -> bool:
        """Is the member ticket staff (admin / support role / support user)?"""
        perms = member.guild_permissions
        if perms.administrator or perms.manage_channels:
            return True
        settings = await self.bot.db.fetchone(
            "SELECT support_role_id, support_user_ids FROM ticket_settings WHERE guild_id=?",
            str(guild.id),
        )
        if not settings:
            return False
        if str(member.id) in _parse_id_list(_col(settings, "support_user_ids")):
            return True
        member_roles = {str(r.id) for r in member.roles}
        return any(rid in member_roles for rid in _parse_id_list(_col(settings, "support_role_id")))

    async def _ticket_owner(self, channel) -> tuple[bool, int]:
        """(is a ticket channel, owner id). Falls back to the topic ID without a DB row."""
        active_ticket = await self.bot.db.fetchone(
            "SELECT owner_id FROM active_tickets WHERE channel_id=?", str(channel.id)
        )
        if active_ticket is None and not (channel.name or "").startswith("ticket-"):
            return False, 0
        owner_id = 0
        if active_ticket is not None:
            owner_id = int(_col(active_ticket, "owner_id") or 0)
        elif channel.topic and channel.topic.isdigit():
            owner_id = int(channel.topic)
        return True, owner_id

    async def _can_manage_ticket(self, guild, channel, member) -> bool:
        """Ticket owner or staff (team) may manage members; shared command+panel path."""
        # UX-I: verify the channel is a ticket channel first. The command
        # path checked this separately, but the panel path only used this
        # helper; a support-role member could open the add/remove
        # confirmation in any channel whose name starts with ticket-*.
        is_ticket, owner_id = await self._ticket_owner(channel)
        if not is_ticket:
            return False
        return member.id == owner_id or await self._member_is_staff(guild, member)

    @commands.hybrid_group(
        name="ticket",
        aliases=["bilet"],
        invoke_without_command=True,
        description=locale_str("ticket.cmd_group_description"),
    )
    @kumiho_check("owner")
    async def ticket_group(self, ctx: commands.Context) -> None:
        """Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        from Commands.administration.setup import TicketSetupView, with_save_hint
        embed = standard_embed(
            title=t("ticket.setup_title", loc),
            description=t("ticket.setup_description", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("ticket.footer_support", loc),
            fields=[
                (t("ticket.field_install", loc), "`/ticket` • `f.ticket`", True),
                (t("ticket.field_send_panel", loc), "`/ticket setup` • `f.ticket setup`", True),
                (t("ticket.field_add_remove_member", loc), "`/ticket add|remove`", True),
                (t("ticket.field_claim_ticket", loc), t("ticket.field_claim_ticket_body", loc), True),
            ],
        )
        await ctx.send(embed=with_save_hint(embed, loc), view=TicketSetupView(self.bot, loc=loc))

    @ticket_group.command(
        name="setup",
        description=locale_str("ticket.cmd_setup_description"),
    )
    @kumiho_check("owner")
    async def ticket_setup(self, ctx: commands.Context) -> None:
        """Sends the support panel to the current channel.

**Usage:** `{prefix}ticket setup` • `/ticket setup`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        settings = await self.bot.db.fetchone(
            "SELECT panel_title, panel_desc FROM ticket_settings WHERE guild_id=?", g_id
        )

        # DB panel title/description are admin-defined content; only defaults localize.
        title = _col(settings, "panel_title") or t("ticket.panel_default_title", loc)
        desc = _col(settings, "panel_desc") or t("ticket.panel_default_description", loc)

        panel = standard_embed(
            title=title,
            description=desc,
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer=t("ticket.footer_center", loc),
            fields=[
                (
                    t("ticket.panel_how_title", loc),
                    t("ticket.panel_how_body", loc),
                    False,
                )
            ],
        )
        await ctx.channel.send(embed=panel, view=TicketOpenView(self, locale=loc))
        await ctx.send(
            embed=success_embed(
                t("ticket.panel_sent_title", loc),
                t("ticket.panel_sent_description", loc, channel=ctx.channel.mention),
                thumbnail_url=thumb,
                footer=t("ticket.footer_support", loc),
            )
        )

    @ticket_group.command(
        name="add",
        description=locale_str("ticket.cmd_add_description"),
    )
    # No owner gate here by design: _can_manage_ticket below is the shared
    # command+panel check (ticket owner or support staff), so the command
    # door matches the panel buttons. Only the group root and setup stay
    # owner-gated.
    @app_commands.describe(member=locale_str("ticket.add_member_param"))
    async def ticket_add(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if member is None:
            return await ctx.send(
                embed=usage_embed(t("ticket.add_usage", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc)
            )

        is_ticket, _ = await self._ticket_owner(ctx.channel)
        if not is_ticket:
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_not_ticket_channel_title", loc),
                    t("ticket.error_not_ticket_channel_body", loc),
                    thumbnail_url=thumb,
                )
            )

        if not await self._can_manage_ticket(ctx.guild, ctx.channel, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )

        await ctx.channel.set_permissions(
            member, view_channel=True, send_messages=True, read_message_history=True
        )
        await ctx.send(
            embed=success_embed(
                t("ticket.added_title", loc),
                t("ticket.added_description", loc, member=member.mention),
                thumbnail_url=member.display_avatar.url if member.display_avatar else thumb,
                footer=t("ticket.footer_support", loc),
                fields=[
                    (t("ticket.field_ticket_channel", loc), ctx.channel.mention, True),
                    (t("ticket.field_added_by", loc), ctx.author.mention, True),
                ],
            )
        )

    @ticket_group.command(
        name="remove",
        description=locale_str("ticket.cmd_remove_description"),
    )
    # No owner gate here by design: see ticket_add (_can_manage_ticket is
    # the shared command+panel check).
    @app_commands.describe(member=locale_str("ticket.remove_member_param"))
    async def ticket_remove(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if member is None:
            return await ctx.send(
                embed=usage_embed(
                    t("ticket.remove_usage", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        is_ticket, _ = await self._ticket_owner(ctx.channel)
        if not is_ticket:
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_not_ticket_channel_title", loc),
                    t("ticket.error_not_ticket_channel_body", loc),
                    thumbnail_url=thumb,
                )
            )

        if not await self._can_manage_ticket(ctx.guild, ctx.channel, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )

        await ctx.channel.set_permissions(member, overwrite=None)
        await ctx.send(
            embed=success_embed(
                t("ticket.removed_title", loc),
                t("ticket.removed_description", loc, member=member.mention),
                thumbnail_url=member.display_avatar.url if member.display_avatar else thumb,
                footer=t("ticket.footer_support", loc),
                fields=[
                    (t("ticket.field_ticket_channel", loc), ctx.channel.mention, True),
                    (t("ticket.field_removed_by", loc), ctx.author.mention, True),
                ],
            )
        )


    @ticket_group.command(
        name="history",
        description=locale_str("ticket.cmd_history_description"),
    )
    # No owner gate here by design: _member_is_staff below is the gate
    # (ticket staff may review the archive, regular members may not).
    @app_commands.describe(limit=locale_str("ticket.history_limit_param"))
    async def ticket_history(
        self, ctx: commands.Context, limit: int = 10
    ) -> None:
        """Lists the most recently closed tickets from the archive.

        **Usage:** `{prefix}ticket history [limit]` • `/ticket history limit:10`
        """
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if not await self._member_is_staff(ctx.guild, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )
        try:
            limit = max(1, min(int(limit), 15))
        except (TypeError, ValueError):
            limit = 10
        entries = []
        getter = _coroutine_accessor(getattr(self.bot, "db", None), "get_recent_tickets")
        if getter is not None:
            try:
                entries = await getter(str(ctx.guild.id), limit) or []
            except Exception:
                log.debug("ticket history lookup failed (guild=%s)", ctx.guild.id, exc_info=True)
        if not entries:
            return await ctx.send(
                embed=standard_embed(
                    title=t("ticket.history_empty_title", loc),
                    description=t("ticket.history_empty_body", loc),
                    color=discord.Color.blurple(),
                    thumbnail_url=thumb,
                    footer=t("ticket.footer_support", loc),
                )
            )
        lines = []
        for entry in entries:
            rating = entry.get("rating")
            rating_text = (
                "⭐" * int(rating) + f" ({int(rating)}/5)"
                if rating is not None else t("ticket.history_no_rating", loc)
            )
            lines.append(t(
                "ticket.history_entry", loc,
                ticket_id=entry.get("ticket_id"),
                owner=f"<@{entry.get('owner_id')}>" if entry.get("owner_id") else "—",
                closer=f"<@{entry.get('closer_id')}>" if entry.get("closer_id") else "—",
                category=entry.get("category_name") or t("ticket.log_none", loc),
                duration=format_duration(entry.get("duration_seconds"), loc),
                rating=rating_text,
            ))
        await ctx.send(
            embed=standard_embed(
                title=t("ticket.history_title", loc),
                description=(t("ticket.history_description", loc) + "\n\n" + "\n".join(lines))[:4000],
                color=discord.Color.blurple(),
                thumbnail_url=thumb,
                footer=t("ticket.footer_support", loc),
            )
        )

    @ticket_group.command(
        name="rating",
        description=locale_str("ticket.cmd_rating_description"),
    )
    @app_commands.describe(status=locale_str("ticket.rating_status_param"))
    @app_commands.choices(status=[
        app_commands.Choice(name=locale_str("ticket.rating_choice_on"), value="on"),
        app_commands.Choice(name=locale_str("ticket.rating_choice_off"), value="off"),
    ])
    async def ticket_rating_setting(
        self, ctx: commands.Context, status: str
    ) -> None:
        """Enables or disables the closing satisfaction rating DM.

        **Usage:** `{prefix}ticket rating on|off` • `/ticket rating status:on`
        """
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if not await self._member_is_staff(ctx.guild, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )
        enabled = parse_ticket_rating_toggle(status)
        if enabled is None:
            return await ctx.send(
                embed=error_embed(
                    t("ticket.depth_rating_invalid_title", loc),
                    t("ticket.depth_rating_invalid_body", loc),
                    thumbnail_url=thumb,
                )
            )
        setter = _coroutine_accessor(getattr(self.bot, "db", None), "set_ticket_depth_settings")
        if setter is not None:
            try:
                await setter(str(ctx.guild.id), rating_enabled=enabled)
            except Exception:
                log.debug("ticket rating setting write failed (guild=%s)", ctx.guild.id, exc_info=True)
        state = t("ticket.depth_state_on" if enabled else "ticket.depth_state_off", loc)
        await ctx.send(
            embed=success_embed(
                t("ticket.depth_rating_set_title", loc),
                t("ticket.depth_rating_set_body", loc, state=state),
                thumbnail_url=thumb,
                footer=t("ticket.footer_support", loc),
            )
        )

    @ticket_group.command(
        name="reminder",
        description=locale_str("ticket.cmd_reminder_description"),
    )
    @app_commands.describe(hours=locale_str("ticket.reminder_hours_param"))
    async def ticket_reminder_setting(
        self, ctx: commands.Context, hours: int
    ) -> None:
        """Sets the stale-ticket reminder threshold in hours (0 disables).

        **Usage:** `{prefix}ticket reminder <hours>` • `/ticket reminder hours:72`
        """
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if not await self._member_is_staff(ctx.guild, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )
        try:
            hours = int(hours)
        except (TypeError, ValueError):
            hours = -1
        if not 0 <= hours <= 8760:
            return await ctx.send(
                embed=error_embed(
                    t("ticket.reminder_invalid_title", loc),
                    t("ticket.reminder_invalid_body", loc),
                    thumbnail_url=thumb,
                )
            )
        setter = _coroutine_accessor(getattr(self.bot, "db", None), "set_ticket_depth_settings")
        if setter is not None:
            try:
                await setter(str(ctx.guild.id), reminder_hours=hours)
            except Exception:
                log.debug("ticket reminder setting write failed (guild=%s)", ctx.guild.id, exc_info=True)
        body_key = "ticket.depth_reminder_disabled" if hours == 0 else "ticket.depth_reminder_set"
        await ctx.send(
            embed=success_embed(
                t("ticket.depth_reminder_set_title", loc),
                t(body_key, loc, hours=hours),
                thumbnail_url=thumb,
                footer=t("ticket.footer_support", loc),
            )
        )

    @ticket_group.command(
        name="autoclose",
        description=locale_str("ticket.cmd_autoclose_description"),
    )
    @app_commands.describe(
        hours=locale_str("ticket.autoclose_hours_param"),
        grace_hours=locale_str("ticket.autoclose_grace_param"),
    )
    async def ticket_autoclose_setting(
        self, ctx: commands.Context, hours: int, grace_hours: int = 24
    ) -> None:
        """Sets inactivity auto-close for open tickets (0 hours disables).

        A ticket idle for ``hours`` gets one warning; if it stays
        idle for ``hours + grace_hours`` it is auto-closed and
        archived.

        **Usage:** `{prefix}ticket autoclose <hours> [grace_hours]` • `/ticket autoclose hours:72 grace_hours:24`
        """
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if not await self._member_is_staff(ctx.guild, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )
        try:
            hours = int(hours)
            grace_hours = int(grace_hours)
        except (TypeError, ValueError):
            hours, grace_hours = -1, -1
        if not (0 <= hours <= 8760 and 0 <= grace_hours <= 8760):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.autoclose_invalid_title", loc),
                    t("ticket.autoclose_invalid_body", loc),
                    thumbnail_url=thumb,
                )
            )
        setter = _coroutine_accessor(getattr(self.bot, "db", None), "set_ticket_depth_settings")
        if setter is not None:
            try:
                if hours == 0:
                    await setter(str(ctx.guild.id), autoclose_hours=0)
                else:
                    await setter(str(ctx.guild.id), autoclose_hours=hours,
                                 autoclose_grace_hours=grace_hours)
            except Exception:
                log.debug("ticket autoclose setting write failed (guild=%s)", ctx.guild.id, exc_info=True)
        body_key = "ticket.depth_autoclose_disabled" if hours == 0 else "ticket.depth_autoclose_set"
        await ctx.send(
            embed=success_embed(
                t("ticket.depth_autoclose_set_title", loc),
                t(body_key, loc, hours=hours, grace=grace_hours),
                thumbnail_url=thumb,
                footer=t("ticket.footer_support", loc),
            )
        )

    @ticket_group.command(
        name="preform",
        description=locale_str("ticket.cmd_preform_description"),
    )
    @app_commands.describe(form_id=locale_str("ticket.preform_form_param"))
    async def ticket_preform_setting(
        self, ctx: commands.Context, form_id: str
    ) -> None:
        """Binds a forms-engine form as the ticket opening questions.

        The form runs before the reason modal for new tickets in
        the guild's ticket category. `off` clears the binding.

        **Usage:** `{prefix}ticket preform <form_id|off>` • `/ticket preform form_id:onboarding`
        """
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(getattr(self.bot, "db", None), getattr(ctx, "interaction", None), user_id=getattr(ctx.author, "id", None), guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None)
        thumb = bot_thumbnail(ctx.bot)
        if not await self._member_is_staff(ctx.guild, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    t("ticket.error_no_permission_title", loc),
                    t("ticket.error_no_permission_body", loc),
                    thumbnail_url=thumb,
                )
            )
        g_id = str(ctx.guild.id)
        settings = await self.bot.db.fetchone(
            "SELECT category_id FROM ticket_settings WHERE guild_id=?", g_id
        )
        category_id = _col(settings, "category_id")
        if not category_id:
            return await ctx.send(
                embed=error_embed(
                    t("ticket.preform_no_category_title", loc),
                    t("ticket.preform_no_category_body", loc),
                    thumbnail_url=thumb,
                )
            )
        form_id = str(form_id or "").strip()
        setter = _coroutine_accessor(getattr(self.bot, "db", None), "set_ticket_pre_form")
        if form_id.lower() in ("off", "none", "kapat", ""):
            if setter is not None:
                try:
                    await setter(g_id, str(category_id), None)
                except Exception:
                    log.debug("ticket pre-form clear failed (guild=%s)", g_id, exc_info=True)
            return await ctx.send(
                embed=success_embed(
                    t("ticket.preform_set_title", loc),
                    t("ticket.preform_cleared_body", loc),
                    thumbnail_url=thumb,
                    footer=t("ticket.footer_support", loc),
                )
            )
        form_row = await self.bot.db.fetchone(
            "SELECT form_id, title FROM custom_forms WHERE form_id=? AND guild_id=?",
            form_id, g_id,
        )
        if form_row is None:
            return await ctx.send(
                embed=error_embed(
                    t("ticket.preform_not_found_title", loc),
                    t("ticket.preform_not_found_body", loc, form_id=form_id),
                    thumbnail_url=thumb,
                )
            )
        if setter is not None:
            try:
                await setter(g_id, str(category_id), form_id)
            except Exception:
                log.debug("ticket pre-form bind failed (guild=%s)", g_id, exc_info=True)
        await ctx.send(
            embed=success_embed(
                t("ticket.preform_set_title", loc),
                t("ticket.preform_set_body", loc, form_id=form_id,
                  title=_col(form_row, "title") or form_id),
                thumbnail_url=thumb,
                footer=t("ticket.footer_support", loc),
            )
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))
