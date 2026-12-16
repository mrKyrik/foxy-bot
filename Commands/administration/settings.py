from __future__ import annotations
import inspect
import logging
import discord
from discord.ext import commands

from core.database import log_row_insert_sql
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


# ``f.log set`` type tokens -> ``log_settings`` columns. Turkish tokens are
# the originals; the English tokens are aliases onto the very same columns
# (EVALUATION E8: an English admin should not have to type TR tokens).
LOG_TYPE_COLUMNS = {
    "mesaj": "msg_channel", "message": "msg_channel",
    "ses": "ses_channel", "voice": "ses_channel",
    "uyari": "uyari_channel", "warning": "uyari_channel",
    "ticket": "ticket_channel", "mod": "mod_channel",
    "basvuru": "basvuru_channel", "application": "basvuru_channel",
    "davet": "davet_channel", "invite": "davet_channel",
    "sunucu": "sunucu_channel", "server": "sunucu_channel",
    "rol": "rol_channel", "role": "rol_channel",
}


class Settings(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """Server settings and system configuration."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot


    async def get_log_settings(self, guild_id: int):
        # Create with default values (if missing)
        await self.bot.db.execute(log_row_insert_sql("log_settings"), str(guild_id))
        return await self.bot.db.fetchone("SELECT * FROM log_settings WHERE guild_id=?", str(guild_id))

    @commands.group(invoke_without_command=True)
    async def log(self, ctx: commands.Context) -> None:
        """Safely performs the log operation. Usage: `f.log`"""
        loc = await _resolve_ctx_loc(ctx)
        from Commands.administration.setup import LogSetupView
        embed = discord.Embed(
            title=t("logsys.log_title", loc),
            description=t("logsys.log_description", loc) + "\n\n" + t("setup.common.web_panel_hint", loc),
            color=discord.Color.blurple()
        )
        await ctx.send(embed=embed, view=LogSetupView(self.bot, loc=loc))


    @log.command(name="set")
    async def log_set(self, ctx: commands.Context, log_type: str, channel: discord.TextChannel) -> None:
        """Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role)"""
        loc = await _resolve_ctx_loc(ctx)
        types = LOG_TYPE_COLUMNS
        log_type = log_type.lower()
        if log_type not in types:
            # Message template follows the user's locale; the token list
            # names both languages because both spellings are accepted.
            valid_types = ", ".join(types.keys())
            return await ctx.send(t("logsys.log_set_invalid", loc, types=valid_types))

        col = types[log_type]
        await self.bot.db.execute(log_row_insert_sql("log_settings"), str(ctx.guild.id))
        await self.bot.db.execute(f"UPDATE log_settings SET {col}=? WHERE guild_id=?", str(channel.id), str(ctx.guild.id))

        await ctx.send(t("logsys.log_set_ok", loc, type=log_type.capitalize(), channel=channel.mention))

    async def _toggle_log(self, ctx, column_name: str, state: str, label_key: str):
        loc = await _resolve_ctx_loc(ctx)
        state = state.lower()
        if state not in ["on", "off"]:
            return await ctx.send(t("logsys.invalid_state", loc))
        val = 1 if state == "on" else 0

        # Update log_settings (DC Embeds)
        await self.bot.db.execute(log_row_insert_sql("log_settings"), str(ctx.guild.id))
        await self.bot.db.execute(f"UPDATE log_settings SET {column_name}=? WHERE guild_id=?", val, str(ctx.guild.id))

        # Sync db_log_settings (Web Dashboard)
        sync_ok = True
        try:
            await self.bot.db.execute(log_row_insert_sql("db_log_settings"), str(ctx.guild.id))
            await self.bot.db.execute(f"UPDATE db_log_settings SET {column_name}=? WHERE guild_id=?", val, str(ctx.guild.id))
        except Exception:
            sync_ok = False
            log.exception("db_log_settings sync failed (guild=%s, column=%s)", ctx.guild.id, column_name)

        name = t(label_key, loc)
        durum = t("logsys.toggle_on_word", loc) if val == 1 else t("logsys.toggle_off_word", loc)
        if sync_ok:
            await ctx.send(t("logsys.toggle_log_ok", loc, name=name, state=durum))
        else:
            await ctx.send(t("logsys.toggle_log_warn", loc, name=name, state=durum))

    # TEXT
    @log.group(name="text", invoke_without_command=True)
    async def log_text(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_text", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_text.command(name="delete")
    async def log_text_delete(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "msg_delete_on", state, "logsys.label_msg_delete")

    @log_text.command(name="edit")
    async def log_text_edit(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "msg_edit_on", state, "logsys.label_msg_edit")

    # VOICE
    @log.group(name="voice", invoke_without_command=True)
    async def log_voice(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_voice", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_voice.command(name="join")
    async def log_voice_join(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "ses_join_on", state, "logsys.label_ses_join")

    @log_voice.command(name="switch")
    async def log_voice_switch(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "ses_switch_on", state, "logsys.label_ses_switch")

    @log_voice.command(name="stream")
    async def log_voice_stream(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "ses_stream_on", state, "logsys.label_ses_stream")

    @log_voice.command(name="camera")
    async def log_voice_camera(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "ses_camera_on", state, "logsys.label_ses_camera")

    # MOD
    @log.group(name="mod", invoke_without_command=True)
    async def log_mod(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_mod", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_mod.command(name="role")
    async def log_mod_role(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "mod_role_on", state, "logsys.label_mod_role")

    @log_mod.command(name="channel")
    async def log_mod_channel(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "mod_channel_on", state, "logsys.label_mod_channel")

    @log_mod.command(name="msg")
    async def log_mod_msg(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "mod_msg_on", state, "logsys.label_mod_msg")

    @log_mod.command(name="nick")
    async def log_mod_nick(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "member_nick_on", state, "logsys.label_member_nick")

    @log_mod.command(name="avatar")
    async def log_mod_avatar(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "member_avatar_on", state, "logsys.label_member_avatar")

    @log_mod.command(name="thread")
    async def log_mod_thread(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "thread_state_on", state, "logsys.label_thread_state")

    # SERVER
    @log.group(name="server", invoke_without_command=True)
    async def log_server(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_server", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_server.command(name="update")
    async def log_server_update(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "srv_update_on", state, "logsys.label_srv_update")

    @log_server.command(name="emoji")
    async def log_server_emoji(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "srv_emoji_on", state, "logsys.label_srv_emoji")

    @log_server.command(name="role")
    async def log_server_role(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "srv_role_on", state, "logsys.label_srv_role")

    @log_server.command(name="perm")
    async def log_server_perm(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "srv_perm_on", state, "logsys.label_srv_perm")

    # WARN
    @log.group(name="warn", invoke_without_command=True)
    async def log_warn(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_warn", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_warn.command(name="add")
    async def log_warn_add(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "warn_add_on", state, "logsys.label_warn_add")

    @log_warn.command(name="remove")
    async def log_warn_remove(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "warn_remove_on", state, "logsys.label_warn_remove")

    # TICKET
    @log.group(name="ticket", invoke_without_command=True)
    async def log_ticket(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_ticket", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_ticket.command(name="create")
    async def log_ticket_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "ticket_create_on", state, "logsys.label_ticket_create")

    @log_ticket.command(name="close")
    async def log_ticket_close(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "ticket_close_on", state, "logsys.label_ticket_close")

    # APP
    @log.group(name="app", invoke_without_command=True)
    async def log_app(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_app", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_app.command(name="create")
    async def log_app_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "app_create_on", state, "logsys.label_app_create")

    @log_app.command(name="accept")
    async def log_app_accept(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "app_accept_on", state, "logsys.label_app_accept")

    @log_app.command(name="reject")
    async def log_app_reject(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "app_reject_on", state, "logsys.label_app_reject")

    # INVITE
    @log.group(name="invite", invoke_without_command=True)
    async def log_invite(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_invite", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_invite.command(name="create")
    async def log_invite_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "invite_create_on", state, "logsys.label_invite_create")

    @log_invite.command(name="use")
    async def log_invite_use(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "invite_use_on", state, "logsys.label_invite_use")

    # ROLE
    @log.group(name="role", invoke_without_command=True)
    async def log_role(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_role", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_role.command(name="add")
    async def log_role_add(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "role_add_on", state, "logsys.label_role_add")

    @log_role.command(name="remove")
    async def log_role_remove(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "role_remove_on", state, "logsys.label_role_remove")

    # ODA (private voice room)
    @log.group(name="oda", invoke_without_command=True)
    async def log_oda(self, ctx: commands.Context) -> None:
        await ctx.send(t("logsys.usage_oda", await _resolve_ctx_loc(ctx), cmd="f.log"))

    @log_oda.command(name="create")
    async def log_oda_create(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "oda_create_on", state, "logsys.label_oda_create")

    @log_oda.command(name="delete")
    async def log_oda_delete(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "oda_delete_on", state, "logsys.label_oda_delete")

    @log_oda.command(name="update")
    async def log_oda_update(self, ctx: commands.Context, state: str) -> None:
        await self._toggle_log(ctx, "oda_update_on", state, "logsys.label_oda_update")

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Settings(bot))
