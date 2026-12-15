from __future__ import annotations
import logging
import discord
from discord.ext import commands

from core.i18n import plural, t
from core.i18n_store import resolve_locale

log = logging.getLogger(__name__)


async def _resolve_loc(db, user_id=None, guild_id=None) -> str:
    """Resolve the target-author locale for a system log message."""
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception:
        log.warning("locale resolution failed (user=%s, guild=%s); falling back to en", user_id, guild_id, exc_info=True)
        return "en"


# Caps mirroring the PURGE mod-log samples in
# Commands/administration/moderation.py (purge_deleted_samples).
BULK_DELETE_SAMPLE_LIMIT = 5
BULK_DELETE_CONTENT_CAP = 120

# Documented content cap for single-message delete/edit logs: both the
# Discord embed and the DB log record keep at most this many characters
# of message content (plus an ellipsis when truncated). Content is only
# ever written to the guild's configured log channel / DB log table —
# never anywhere else — and bot-authored messages are never logged.
MESSAGE_LOG_CONTENT_CAP = 1000
# Discord-send rate limit per (guild, author, kind): at most this many
# log embeds per fixed window; excess events are coalesced into a
# suppressed-count note on the next allowed send. DB logging is not
# gated (the audit trail stays complete).
MESSAGE_LOG_RATE_LIMIT = 10
MESSAGE_LOG_RATE_WINDOW = 60.0  # seconds
_ATTACHMENT_NAME_LIMIT = 10


def _cap_content(text, cap: int = MESSAGE_LOG_CONTENT_CAP):
    """Return ``(capped_text, truncated)`` keeping at most ``cap`` chars."""
    text = text or ""
    if len(text) <= cap:
        return text, False
    return text[: max(cap - 3, 0)].rstrip() + "...", True


def _attachment_names(message, limit: int = _ATTACHMENT_NAME_LIMIT) -> list:
    """Return up to ``limit`` attachment filenames of a message."""
    names = []
    for attachment in getattr(message, "attachments", None) or []:
        filename = getattr(attachment, "filename", None)
        if isinstance(filename, str) and filename.strip():
            names.append(filename.strip())
        if len(names) >= limit:
            break
    return names


def _edit_diff_summary(before: str, after: str, cap: int = 512) -> str:
    """Word-level diff summary: ``- removed words`` / ``+ added words``.

    Returns an empty string when the word sequences are identical
    (e.g. pure whitespace/punctuation reflow the caller already
    filtered) or when nothing fits under ``cap``.
    """
    import difflib

    before_words = (before or "").split()
    after_words = (after or "").split()
    matcher = difflib.SequenceMatcher(a=before_words, b=after_words, autojunk=False)
    removed, added = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ("replace", "delete"):
            removed.extend(before_words[i1:i2])
        if tag in ("replace", "insert"):
            added.extend(after_words[j1:j2])
    lines = []
    if removed:
        lines.append("- " + " ".join(removed))
    if added:
        lines.append("+ " + " ".join(added))
    summary = "\n".join(lines)
    if len(summary) > cap:
        summary = summary[: max(cap - 3, 0)].rstrip() + "..."
    return summary


def _bulk_delete_samples(messages, limit: int = BULK_DELETE_SAMPLE_LIMIT,
                         content_cap: int = BULK_DELETE_CONTENT_CAP) -> list:
    """Return up to `limit` ``author: content`` samples from deleted messages.

    Content is whitespace-collapsed and truncated to `content_cap`;
    contentless messages without attachments are skipped, while an
    attachment-only message is represented by its first filename.
    """
    samples = []
    for message in messages or []:
        if len(samples) >= limit:
            break
        author = getattr(message, "author", None)
        author_name = getattr(author, "display_name", None)
        if not isinstance(author_name, str) or not author_name.strip():
            author_name = getattr(author, "name", None)
        if not isinstance(author_name, str) or not author_name.strip():
            author_name = str(author) if author is not None else "unknown"
        author_name = " ".join(author_name.split()) or "unknown"

        content = " ".join(str(getattr(message, "content", "") or "").split())
        if not content:
            attachments = getattr(message, "attachments", None)
            first = attachments[0] if isinstance(attachments, (list, tuple)) and attachments else None
            filename = getattr(first, "filename", None) if first is not None else None
            if not isinstance(filename, str) or not filename.strip():
                continue
            content = f"[{filename.strip()}]"
        if len(content) > content_cap:
            content = content[: max(content_cap - 3, 0)].rstrip() + "..."
        samples.append(f"{author_name}: {content}")
    return samples

class Messages(commands.Cog):
    """Captures and logs message deletion and edit events."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._audit_cache = {}
        self._audit_cache_time = {}
        # (guild_id, author_id, kind) -> [window_start, sent, suppressed]
        self._log_rate: dict = {}

    def _log_rate_gate(self, guild_id, author_id, kind: str, now=None):
        """Fixed-window Discord-send gate; returns (allowed, suppressed).

        ``suppressed`` is the coalesced count of events dropped since
        the last allowed send (non-zero only on the first send after a
        window rollover that had suppressions), for a footer note.
        """
        import time

        now = time.time() if now is None else now
        key = (guild_id, author_id, kind)
        entry = self._log_rate.get(key)
        if entry is None or now - entry[0] >= MESSAGE_LOG_RATE_WINDOW:
            suppressed = entry[2] if entry else 0
            self._log_rate[key] = [now, 1, 0]
            return True, suppressed
        if entry[1] < MESSAGE_LOG_RATE_LIMIT:
            entry[1] += 1
            return True, 0
        entry[2] += 1
        return False, 0

    async def get_log_settings(self, guild: discord.Guild):
        """Fetch the guild log settings from the database."""
        row = await self.bot.db.fetchone(
            "SELECT msg_channel, msg_delete_on, msg_edit_on, mod_channel, mod_msg_on FROM log_settings WHERE guild_id=?", 
            str(guild.id)
        )
        return dict(row) if row else None

    async def get_log_channel(self, guild: discord.Guild, channel_id: int) -> discord.TextChannel | None:
        try:
            return guild.get_channel(channel_id) or await guild.fetch_channel(channel_id)
        except (ValueError, discord.NotFound, discord.Forbidden):
            return None

    @commands.Cog.listener()
    async def on_message(self, message) -> None:
        """FLOW-P3A: emit ``message_created`` for flow content/reaction rules.

        Guild-only, human-only, feature default-off (§4.1/§6). This
        listener never consumes the message and never raises into the
        host: command processing in ``main.on_message`` is untouched
        (flows fire independently of ``process_commands``). Content
        matching is skipped for bot-command-prefixed messages (D2)
        via ``is_command_invocation`` — the event still emits so
        non-content rules (e.g. ``add_reaction``) have a live trigger.
        Raw content is handed over in-memory only (§4.4); this
        listener logs nothing about it.
        """
        try:
            guild = getattr(message, "guild", None)
            author = getattr(message, "author", None)
            if guild is None or author is None or getattr(author, "bot", False):
                return
            from core import flows as _flow_core

            if not _flow_core.content_triggers_enabled():
                return
            from core.custom_commands import parse_invocation

            bot_id = getattr(getattr(self.bot, "user", None), "id", None)
            is_command = parse_invocation(
                getattr(message, "content", "") or "", bot_id=bot_id) is not None
            from Commands.flows import emit_flow_event

            member = author
            # Prefer the guild Member object when available (roles).
            get_member = getattr(guild, "get_member", None)
            if callable(get_member):
                resolved = get_member(author.id)
                if resolved is not None:
                    member = resolved
            await emit_flow_event(
                self.bot, "message_created", guild, member,
                getattr(message, "channel", None),
                message=message, is_command_invocation=is_command)
        except Exception:
            log.exception("flows: message_created emission failed (host unaffected)")

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if not message.guild or message.author.bot:
            return

        # Attachment-only messages are logged too; only a message with
        # neither content nor attachments carries nothing worth logging.
        attachment_names = _attachment_names(message)
        if not message.content and not attachment_names:
            return

        settings = await self.get_log_settings(message.guild)
        discord_on = bool(settings and settings.get("msg_delete_on") == 1 and settings.get("msg_channel"))
        mod_discord_on = bool(settings and settings.get("mod_msg_on") == 1 and settings.get("mod_channel"))

        # Discord audit log check (rate-limit protected)
        mod_user = None
        now = discord.utils.utcnow().timestamp()
        cache_key = (message.guild.id, message.author.id, message.channel.id)

        if now - self._audit_cache_time.get(message.guild.id, 0) < 2:
            mod_user = self._audit_cache.get(cache_key)
        else:
            if message.guild.me.guild_permissions.view_audit_log:
                try:
                    # Clear the cache and fetch recent entries
                    self._audit_cache = {k: v for k, v in self._audit_cache.items() if k[0] != message.guild.id}
                    async for entry in message.guild.audit_logs(action=discord.AuditLogAction.message_delete, limit=10):
                        self._audit_cache[(message.guild.id, entry.target.id, entry.extra.channel.id)] = entry.user
                    self._audit_cache_time[message.guild.id] = now
                    mod_user = self._audit_cache.get(cache_key)
                except Exception:
                    log.exception('message-delete audit-log check failed (guild=%s, channel=%s)', message.guild.id, message.channel.id)

        # Log to the database (DB logs are independent of the Discord channel).
        # Content is capped at the documented MESSAGE_LOG_CONTENT_CAP.
        capped_content, content_truncated = _cap_content(message.content)
        db_details = {
            "username": str(message.author.name),
            "avatar_url": message.author.display_avatar.url if message.author.display_avatar else None,
            "content": capped_content,
            "content_truncated": content_truncated,
            "attachments": attachment_names,
            "mod_user_id": str(mod_user.id) if mod_user else None,
            "mod_username": str(mod_user.name) if mod_user else None
        }
        await self.bot.db.log_db_event(
            guild_id=message.guild.id,
            event_type="mod_msg_delete" if mod_user else "msg_delete",
            setting_key="msg_delete_on",
            user_id=str(message.author.id),
            details=db_details,
            channel_id=str(message.channel.id)
        )

        # Discord log delivery
        loc = await _resolve_loc(self.bot.db, user_id=message.author.id, guild_id=message.guild.id)
        if mod_user and mod_discord_on:
            # Deleted by staff -> mod_channel
            target_channel_id = settings["mod_channel"]
            title = t("events.messages.mod_deleted_title", loc)
            color = discord.Color.brand_red()
            desc = t("events.messages.mod_deleted_desc", loc, actor=f"{mod_user.mention} (`{mod_user.id}`)", author=message.author.mention, channel=message.channel.mention)
        elif not mod_user and discord_on:
            # Self-deleted or not found -> msg_channel
            target_channel_id = settings["msg_channel"]
            title = t("events.messages.deleted_title", loc)
            color = discord.Color.red()
            desc = t("events.messages.deleted_desc", loc, author=message.author.mention, channel=message.channel.mention)
        else:
            # Discord embed log disabled
            target_channel_id = None

        if target_channel_id:
            allowed, suppressed = self._log_rate_gate(
                message.guild.id, message.author.id, "msg_delete")
            if not allowed:
                return
            log_channel = await self.get_log_channel(message.guild, int(target_channel_id))
            if log_channel:
                embed = discord.Embed(
                    title=title,
                    description=desc,
                    color=color,
                    timestamp=discord.utils.utcnow()
                )
                embed.set_author(name=str(message.author), icon_url=message.author.display_avatar.url)
                embed.add_field(name=t("events.messages.content_field", loc),
                                value=capped_content or t("events.messages.no_content", loc), inline=False)
                if attachment_names:
                    embed.add_field(
                        name=t("events.messages.attachments_field", loc),
                        value="\n".join(f"• {name}" for name in attachment_names)[:1024],
                        inline=False,
                    )
                footer = t("events.messages.footer_ids", loc, user_id=message.author.id, message_id=message.id)
                if suppressed:
                    footer += " • " + t("events.messages.suppressed_note", loc, count=suppressed)
                embed.set_footer(text=footer)
                
                try:
                    await log_channel.send(embed=embed)
                except discord.Forbidden:
                    log.warning("could not send message to log channel: %s (missing permission)", log_channel.id)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if not before.guild or before.author.bot:
            return

        if before.content == after.content:
            return

        settings = await self.get_log_settings(before.guild)
        discord_on = bool(settings and settings.get("msg_edit_on") == 1 and settings.get("msg_channel"))

        loc = await _resolve_loc(self.bot.db, user_id=before.author.id, guild_id=before.guild.id)
        capped_old, old_truncated = _cap_content(before.content)
        capped_new, new_truncated = _cap_content(after.content)
        old_c = capped_old or t("events.messages.no_content", loc)
        new_c = capped_new or t("events.messages.no_content", loc)
        diff_summary = _edit_diff_summary(before.content, after.content)

        # Log to the database (both sides capped at MESSAGE_LOG_CONTENT_CAP)
        db_details = {
            "username": str(before.author.name),
            "avatar_url": before.author.display_avatar.url if before.author.display_avatar else None,
            "old_content": capped_old,
            "new_content": capped_new,
            "old_truncated": old_truncated,
            "new_truncated": new_truncated,
            "attachments": _attachment_names(after),
            "message_url": after.jump_url
        }
        await self.bot.db.log_db_event(
            guild_id=before.guild.id,
            event_type="msg_edit",
            setting_key="msg_edit_on",
            user_id=str(before.author.id),
            details=db_details,
            channel_id=str(before.channel.id)
        )

        # Discord log delivery
        if discord_on:
            allowed, suppressed = self._log_rate_gate(
                before.guild.id, before.author.id, "msg_edit")
            if not allowed:
                return
            log_channel = await self.get_log_channel(before.guild, int(settings["msg_channel"]))
            if log_channel:
                embed = discord.Embed(
                    title=t("events.messages.edited_title", loc),
                    description=t("events.messages.edited_desc", loc, author=before.author.mention, channel=before.channel.mention, url=after.jump_url),
                    color=discord.Color.gold(),
                    timestamp=discord.utils.utcnow()
                )
                embed.set_author(name=str(before.author), icon_url=before.author.display_avatar.url)
                embed.add_field(name=t("events.messages.old_message_field", loc), value=old_c, inline=False)
                embed.add_field(name=t("events.messages.new_message_field", loc), value=new_c, inline=False)
                if diff_summary:
                    embed.add_field(
                        name=t("events.messages.diff_field", loc),
                        value=f"```diff\n{diff_summary}\n```"[:1024],
                        inline=False,
                    )
                footer = t("events.messages.footer_ids", loc, user_id=before.author.id, message_id=before.id)
                if suppressed:
                    footer += " • " + t("events.messages.suppressed_note", loc, count=suppressed)
                embed.set_footer(text=footer)
                
                try:
                    await log_channel.send(embed=embed)
                except discord.Forbidden:
                    log.warning("could not send message to log channel: %s (missing permission)", log_channel.id)

    @commands.Cog.listener()
    async def on_bulk_message_delete(self, messages: list[discord.Message]) -> None:
        if not messages: return
        # Bot-authored messages are never logged (bulk included).
        messages = [m for m in messages if not getattr(getattr(m, "author", None), "bot", False)]
        if not messages: return
        guild = messages[0].guild
        if not guild: return

        settings = await self.get_log_settings(guild)
        discord_on = bool(settings and settings.get("msg_delete_on") == 1 and settings.get("msg_channel"))

        if discord_on:
            allowed, _suppressed = self._log_rate_gate(guild.id, 0, "msg_bulk_delete")
            if not allowed:
                return
            log_channel = await self.get_log_channel(guild, int(settings["msg_channel"]))
            if log_channel:
                loc = await _resolve_loc(self.bot.db, guild_id=guild.id)
                embed = discord.Embed(
                    title=t("events.messages.bulk_deleted_title", loc),
                    description=plural("events.messages.bulk_deleted", len(messages), loc, channel=messages[0].channel.mention),
                    color=discord.Color.brand_red(),
                    timestamp=discord.utils.utcnow()
                )
                # Mirror the PURGE mod-log samples: capped author +
                # truncated content lines, so a bulk delete is not
                # visible as a bare count here either.
                samples = _bulk_delete_samples(messages)
                if samples:
                    value = "\n".join(f"- {sample}" for sample in samples)[:1024]
                    embed.add_field(
                        name=t("events.messages.bulk_samples_field", loc),
                        value=value,
                        inline=False,
                    )
                try:
                    await log_channel.send(embed=embed)
                except discord.Forbidden:
                    log.warning("could not send message to log channel: %s (missing permission)", log_channel.id)

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Messages(bot))
