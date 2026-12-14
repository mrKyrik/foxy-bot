from __future__ import annotations
import inspect
import logging
import discord
from discord.ext import commands

from core.i18n import t


log = logging.getLogger(__name__)


async def _resolve_ctx_loc(ctx) -> str:
    """Resolve the effective locale for a command context.

    Fake/legacy DBs without a coroutine ``get_user_locale`` keep the
    legacy ``tr`` surface (same rule as main._resolve_ctx_locale).
    """
    bot = getattr(ctx, "bot", None)
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        interaction = getattr(ctx, "interaction", None)
        return await resolve_locale(
            db,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=interaction,
        )
    except Exception:
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


class DBSettings(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """Database (DB) log record system settings."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot


    @commands.group(invoke_without_command=True)
    async def db(self, ctx: commands.Context) -> None:
        """Database log system panel. Shows the record switch states for the web dashboard."""
        loc = await _resolve_ctx_loc(ctx)
        await self.bot.db.execute("INSERT OR IGNORE INTO db_log_settings (guild_id) VALUES (?)", str(ctx.guild.id))
        row = await self.bot.db.fetchone("SELECT * FROM db_log_settings WHERE guild_id=?", str(ctx.guild.id))
        row = dict(row) if row else {}

        def sw(col: str) -> str:
            return t("logsys.state_on", loc) if row.get(col, 0) else t("logsys.state_off", loc)

        embed = discord.Embed(
            title=t("logsys.db_title", loc),
            description=t("logsys.db_description", loc),
            color=discord.Color.og_blurple(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(name=ctx.guild.name, icon_url=ctx.guild.icon.url if ctx.guild.icon else None)

        # ── Switch states ──
        embed.add_field(
            name=t("logsys.field_message", loc),
            value=f"{t('logsys.row_msg_delete', loc, state=sw('msg_delete_on'))}\n{t('logsys.row_msg_edit', loc, state=sw('msg_edit_on'))}",
            inline=True
        )
        embed.add_field(
            name=t("logsys.field_voice", loc),
            value=(
                f"{t('logsys.row_ses_join', loc, state=sw('ses_join_on'))}\n"
                f"{t('logsys.row_ses_switch', loc, state=sw('ses_switch_on'))}\n"
                f"{t('logsys.row_ses_stream', loc, state=sw('ses_stream_on'))}\n"
                f"{t('logsys.row_ses_camera', loc, state=sw('ses_camera_on'))}"
            ),
            inline=True
        )
        embed.add_field(
            name=t("logsys.field_moderator", loc),
            value=(
                f"{t('logsys.row_mod_role', loc, state=sw('mod_role_on'))}\n"
                f"{t('logsys.row_mod_channel', loc, state=sw('mod_channel_on'))}\n"
                f"{t('logsys.row_mod_msg', loc, state=sw('mod_msg_on'))}\n"
                f"{t('logsys.row_member_nick', loc, state=sw('member_nick_on'))}\n"
                f"{t('logsys.row_member_avatar', loc, state=sw('member_avatar_on'))}\n"
                f"{t('logsys.row_thread_state', loc, state=sw('thread_state_on'))}"
            ),
            inline=True
        )
        embed.add_field(
            name=t("logsys.field_server", loc),
            value=(
                f"{t('logsys.row_srv_update', loc, state=sw('srv_update_on'))}\n"
                f"{t('logsys.row_srv_emoji', loc, state=sw('srv_emoji_on'))}\n"
                f"{t('logsys.row_srv_role', loc, state=sw('srv_role_on'))}\n"
                f"{t('logsys.row_srv_perm', loc, state=sw('srv_perm_on'))}"
            ),
            inline=True
        )
        embed.add_field(
            name=t("logsys.field_warn_ticket", loc),
            value=(
                f"{t('logsys.row_warn_add', loc, state=sw('warn_add_on'))}\n"
                f"{t('logsys.row_warn_remove', loc, state=sw('warn_remove_on'))}\n"
                f"{t('logsys.row_ticket_create', loc, state=sw('ticket_create_on'))}\n"
                f"{t('logsys.row_ticket_close', loc, state=sw('ticket_close_on'))}"
            ),
            inline=True
        )
        embed.add_field(
            name=t("logsys.field_applications", loc),
            value=(
                f"{t('logsys.row_app_create', loc, state=sw('app_create_on'))}\n"
                f"{t('logsys.row_app_accept_reject', loc, accept=sw('app_accept_on'), reject=sw('app_reject_on'))}\n"
                f"{t('logsys.row_invite_create', loc, state=sw('invite_create_on'))}\n"
                f"{t('logsys.row_invite_use', loc, state=sw('invite_use_on'))}\n"
                f"{t('logsys.row_role_add_remove', loc, add=sw('role_add_on'), remove=sw('role_remove_on'))}"
            ),
            inline=True
        )
        embed.add_field(
            name=t("logsys.field_reference", loc),
            value=t("logsys.db_reference", loc),
            inline=False
        )
        embed.set_footer(text=t("logsys.db_footer", loc))
        await ctx.send(embed=embed)


    async def _toggle_db_log(self, ctx, column_name: str, state: str, label_key: str):
        loc = await _resolve_ctx_loc(ctx)
        state = state.lower()
        if state not in ["on", "off"]:
            return await ctx.send(t("logsys.invalid_state", loc))
        val = 1 if state == "on" else 0

        await self.bot.db.execute("INSERT OR IGNORE INTO db_log_settings (guild_id) VALUES (?)", str(ctx.guild.id))
        await self.bot.db.execute(f"UPDATE db_log_settings SET {column_name}=? WHERE guild_id=?", val, str(ctx.guild.id))

        # Sync log_settings (DC Embeds)
        sync_ok = True
        try:
            await self.bot.db.execute("INSERT OR IGNORE INTO log_settings (guild_id) VALUES (?)", str(ctx.guild.id))
            await self.bot.db.execute(f"UPDATE log_settings SET {column_name}=? WHERE guild_id=?", val, str(ctx.guild.id))
        except Exception:
            sync_ok = False
            log.exception("log_settings sync failed (guild=%s, column=%s)", ctx.guild.id, column_name)

        name = t(label_key, loc)
        durum = t("logsys.toggle_on_word", loc) if val == 1 else t("logsys.toggle_off_word", loc)
        if sync_ok:
            await ctx.send(t("logsys.toggle_db_ok", loc, name=name, state=durum))
        else:
            await ctx.send(t("logsys.toggle_db_warn", loc, name=name, state=durum))

    # TEXT
    @db.group(name="text", invoke_without_command=True)
    async def db_text(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_text", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_text.command(name="delete")
    async def db_text_delete(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "msg_delete_on", state, "logsys.label_msg_delete")

    @db_text.command(name="edit")
    async def db_text_edit(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "msg_edit_on", state, "logsys.label_msg_edit")

    # VOICE
    @db.group(name="voice", invoke_without_command=True)
    async def db_voice(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_voice", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_voice.command(name="join")
    async def db_voice_join(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "ses_join_on", state, "logsys.label_ses_join")

    @db_voice.command(name="switch")
    async def db_voice_switch(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "ses_switch_on", state, "logsys.label_ses_switch")

    @db_voice.command(name="stream")
    async def db_voice_stream(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "ses_stream_on", state, "logsys.label_ses_camera")

    # MOD
    @db.group(name="mod", invoke_without_command=True)
    async def db_mod(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_mod", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_mod.command(name="role")
    async def db_mod_role(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "mod_role_on", state, "logsys.label_mod_role")

    @db_mod.command(name="channel")
    async def db_mod_channel(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "mod_channel_on", state, "logsys.label_mod_channel")

    @db_mod.command(name="msg")
    async def db_mod_msg(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "mod_msg_on", state, "logsys.label_mod_msg")

    @db_mod.command(name="nick")
    async def db_mod_nick(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "member_nick_on", state, "logsys.label_member_nick")

    @db_mod.command(name="avatar")
    async def db_mod_avatar(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "member_avatar_on", state, "logsys.label_member_avatar")

    @db_mod.command(name="thread")
    async def db_mod_thread(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "thread_state_on", state, "logsys.label_thread_state")

    # SERVER
    @db.group(name="server", invoke_without_command=True)
    async def db_server(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_server", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_server.command(name="update")
    async def db_server_update(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "srv_update_on", state, "logsys.label_srv_update")

    @db_server.command(name="emoji")
    async def db_server_emoji(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "srv_emoji_on", state, "logsys.label_srv_emoji")

    @db_server.command(name="role")
    async def db_server_role(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "srv_role_on", state, "logsys.label_srv_role")

    @db_server.command(name="perm")
    async def db_server_perm(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "srv_perm_on", state, "logsys.label_srv_perm")

    # WARN
    @db.group(name="warn", invoke_without_command=True)
    async def db_warn(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_warn", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_warn.command(name="add")
    async def db_warn_add(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "warn_add_on", state, "logsys.label_warn_add")

    @db_warn.command(name="remove")
    async def db_warn_remove(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "warn_remove_on", state, "logsys.label_warn_remove")

    # TICKET
    @db.group(name="ticket", invoke_without_command=True)
    async def db_ticket(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_ticket", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_ticket.command(name="create")
    async def db_ticket_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "ticket_create_on", state, "logsys.label_ticket_create")

    @db_ticket.command(name="close")
    async def db_ticket_close(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "ticket_close_on", state, "logsys.label_ticket_close")

    # APP
    @db.group(name="app", invoke_without_command=True)
    async def db_app(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_app", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_app.command(name="create")
    async def db_app_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "app_create_on", state, "logsys.label_app_create")

    @db_app.command(name="accept")
    async def db_app_accept(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "app_accept_on", state, "logsys.label_app_accept")

    @db_app.command(name="reject")
    async def db_app_reject(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "app_reject_on", state, "logsys.label_app_reject")

    # INVITE
    @db.group(name="invite", invoke_without_command=True)
    async def db_invite(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_invite", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_invite.command(name="create")
    async def db_invite_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "invite_create_on", state, "logsys.label_invite_create")

    @db_invite.command(name="use")
    async def db_invite_use(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "invite_use_on", state, "logsys.label_invite_use")

    # ROLE
    @db.group(name="role", invoke_without_command=True)
    async def db_role(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_role", await _resolve_ctx_loc(ctx), cmd="f.db"))

    @db_role.command(name="add")
    async def db_role_add(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "role_add_on", state, "logsys.label_role_add")

    @db_role.command(name="remove")
    async def db_role_remove(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_db_log(ctx, "role_remove_on", state, "logsys.label_role_remove")

    # DBLOG Command
    @commands.command(name="dblog")
    async def dblog(self, ctx: commands.Context, event_type: str = None, user: discord.Member = None, limit: int = 10):
        """Lists recent db_event_logs records. Usage: `{prefix}dblog <type> [@user] [limit]`"""
        loc = await _resolve_ctx_loc(ctx)
        if not event_type:
            types = [
                "msg_delete", "msg_edit",
                "ses_join", "ses_switch", "ses_stream",
                "mod_role", "mod_channel", "mod_msg",
                "srv_update", "srv_emoji", "srv_role", "srv_perm",
                "warn_add", "warn_remove", "ticket_create", "ticket_close",
                "app_create", "app_accept", "app_reject",
                "invite_create", "invite_use", "role_add", "role_remove",
                "member_nick", "member_avatar", "thread_create", "thread_delete", "thread_archived", "thread_unarchived"
            ]
            return await ctx.send(t("logsys.dblog_need_type", loc, types=", ".join(types)))

        if user:
            query = "SELECT log_id, user_id, details, timestamp FROM db_event_logs WHERE guild_id = ? AND event_type = ? AND user_id = ? ORDER BY timestamp DESC LIMIT ?"
            params = [str(ctx.guild.id), event_type, str(user.id), limit]
        else:
            query = "SELECT log_id, user_id, details, timestamp FROM db_event_logs WHERE guild_id = ? AND event_type = ? ORDER BY timestamp DESC LIMIT ?"
            params = [str(ctx.guild.id), event_type, limit]

        rows = await self.bot.db.fetchall(query, *params)

        if not rows:
            return await ctx.send(t("logsys.dblog_no_logs", loc))

        embed = discord.Embed(
            title=t("logsys.dblog_title", loc, event=event_type),
            color=discord.Color.orange()
        )
        for row in rows:
            log_id, u_id, details, ts = row["log_id"], row["user_id"], row["details"], row["timestamp"]
            usr = f"<@{u_id}>" if u_id else t("logsys.dblog_unknown_user", loc)

            # Truncated text
            if len(details) > 800:
                details = details[:800] + "..."

            embed.add_field(name=f"Log ID: {log_id} | {ts}", value=t("logsys.dblog_field", loc, user=usr, details=details), inline=False)

        await ctx.send(embed=embed)

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DBSettings(bot))
