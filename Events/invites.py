from __future__ import annotations
import logging
import discord
from discord.ext import commands

from core.i18n import t
from core.i18n_store import resolve_locale
from core.invites import grant_earned_rewards

log = logging.getLogger(__name__)

async def _resolve_loc(bot, user_id=None, guild_id=None) -> str:
    """Resolve locale (user > guild > en); legacy "tr" for a fake/missing db.

    Mirrors main._resolve_ctx_locale: a db without coroutine locale getters
    (e.g. MagicMock fakes) does not behave like a real DB, so the legacy
    Turkish behaviour is preserved instead of silently falling back to en.
    """
    db = getattr(bot, "db", None)
    if db is None:
        return "tr"
    import inspect

    usable = any(
        inspect.iscoroutinefunction(getattr(db, name, None))
        for name in ("get_user_locale", "get_guild_locale")
    )
    if not usable:
        return "tr"
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception as exc:  # resolve_locale is documented not to raise
        log.warning("invites: locale resolution failed (guild=%s): %s", guild_id, exc)
        return "tr"


class InviteEvents(commands.Cog):
    """Manages invite tracking and keeps the invite log (davet_channel)."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.invites = {}  # {guild_id: {invite_code: uses}}

    async def get_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        row = await self.bot.db.fetchone("SELECT davet_channel FROM log_settings WHERE guild_id=?", str(guild.id))
        if not row or not row["davet_channel"]: return None
        try: return guild.get_channel(int(row["davet_channel"])) or await guild.fetch_channel(int(row["davet_channel"]))
        except (ValueError, TypeError, discord.NotFound, discord.Forbidden, discord.HTTPException, discord.InvalidData) as exc:
            log.warning("could not resolve davet_channel (guild=%s, channel=%s): %s", guild.id, row["davet_channel"], exc)
            return None

    async def update_invites_cache(self, guild: discord.Guild):
        try:
            guild_invites = await guild.invites()
            self.invites[guild.id] = {invite.code: invite.uses for invite in guild_invites}
        except discord.Forbidden as exc:
            log.warning("could not fetch invites (guild=%s): %s", guild.id, exc)

    async def _record_invite_and_rewards(self, member, used_invite) -> None:
        """Count the join toward the inviter and grant earned reward roles.

        Anti-abuse: ``record_invite_join`` only counts a member's first
        attributed join per guild (leave/rejoin cycles and self-invites
        never count; bot accounts are excluded here). Rows are kept after
        a member leaves, which is exactly what makes rejoin farming
        impossible. Reward roles are permanent once earned. Any failure
        is logged and swallowed: invite logging must never break joins.
        """
        db = getattr(self.bot, "db", None)
        if db is None or not hasattr(db, "record_invite_join"):
            return
        inviter = getattr(used_invite, "inviter", None)
        if inviter is None or getattr(member, "bot", False):
            return
        try:
            counted = await db.record_invite_join(
                member.guild.id, member.id, inviter.id, used_invite.code,
            )
        except Exception:
            log.exception(
                "invite count failed (guild=%s, member=%s, inviter=%s)",
                member.guild.id, member.id, inviter.id,
            )
            return
        if not counted:
            return
        inviter_member = None
        get_member = getattr(member.guild, "get_member", None)
        if callable(get_member):
            inviter_member = get_member(inviter.id)
        if inviter_member is None:
            # The inviter object from the invite may already be a Member.
            inviter_member = inviter if hasattr(inviter, "add_roles") else None
        if inviter_member is not None:
            await grant_earned_rewards(member.guild, inviter_member, db)

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            await self.update_invites_cache(guild)

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        await self.update_invites_cache(guild)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        if invite.guild:
            await self.update_invites_cache(invite.guild)
            if hasattr(self.bot, "db"):
                loc = await _resolve_loc(self.bot, guild_id=invite.guild.id)
                await self.bot.db.log_db_event(invite.guild.id, "invite_create", "invite_create_on", str(invite.inviter.id) if invite.inviter else None, t("events.invites.invite_created_text", loc, code=invite.code), None, invite.inviter)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite):
        if invite.guild:
            await self.update_invites_cache(invite.guild)
            if hasattr(self.bot, "db"):
                loc = await _resolve_loc(self.bot, guild_id=invite.guild.id)
                await self.bot.db.log_db_event(invite.guild.id, "invite_create", "invite_create_on", str(invite.inviter.id) if invite.inviter else None, t("events.invites.invite_created_text", loc, code=invite.code), None, invite.inviter)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        log_channel = await self.get_log_channel(member.guild)
        discord_on = bool(log_channel)

        # Compare the new invites against the cached ones
        old_invites = self.invites.get(member.guild.id, {})
        invites_ok = True
        try:
            new_invites = await member.guild.invites()
        except discord.Forbidden as exc:
            invites_ok = False
            new_invites = []
            log.warning("could not fetch invites (guild=%s): %s", member.guild.id, exc)

        used_invite = None
        for invite in new_invites:
            old_uses = old_invites.get(invite.code, 0)
            if invite.uses > old_uses:
                used_invite = invite
                break

        # Update the cache (on Forbidden the old cache is preserved)
        if invites_ok:
            self.invites[member.guild.id] = {invite.code: invite.uses for invite in new_invites}

        loc = await _resolve_loc(self.bot, user_id=member.id, guild_id=member.guild.id)
        embed = discord.Embed(
            title=t("events.invites.welcome_title", loc),
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(name=str(member), icon_url=member.display_avatar.url)
        embed.description = t("events.invites.welcome_body", loc, user=member.mention, user_id=member.id)

        if used_invite:
            inviter = used_invite.inviter
            inviter_str = f"{inviter.mention} (`{inviter.id}`)" if inviter else t("events.invites.unknown_user", loc)
            embed.add_field(name=t("events.invites.inviter_field", loc), value=inviter_str, inline=False)
            embed.add_field(name=t("events.invites.invite_code_field", loc), value=f"`{used_invite.code}`", inline=True)
            embed.add_field(name=t("events.invites.uses_field", loc), value=str(used_invite.uses), inline=True)
            await self._record_invite_and_rewards(member, used_invite)
            if hasattr(self.bot, "db"):
                await self.bot.db.log_db_event(
                    guild_id=member.guild.id, 
                    event_type="invite_use", 
                    setting_key="invite_use_on", 
                    user_id=str(member.id), 
                    details={
                        "username": member.name,
                        "avatar_url": member.display_avatar.url if member.display_avatar else None,
                        # Structured inviter snapshot (channel_name deseni):
                        # web log görünümleri "@<ad>" çözümlemesini buradan
                        # yapar; davet eden ayrılsa bile ad yaşar. Tarihsel
                        # kayıtlarda bu alanlar yok — metin mention'ından
                        # ayrıştırma frontend köprüsünde (utils/memberLabel).
                        **({"inviter_id": str(inviter.id), "inviter_name": getattr(inviter, "name", None)} if inviter else {}),
                        "text": t("events.invites.invite_use_text", loc, inviter=inviter_str, code=used_invite.code)
                    }
                )
        else:
            embed.add_field(name=t("events.invites.inviter_field", loc), value=t("events.invites.inviter_not_found", loc), inline=False)
            if hasattr(self.bot, "db"):
                await self.bot.db.log_db_event(
                    guild_id=member.guild.id, 
                    event_type="invite_use", 
                    setting_key="invite_use_on", 
                    user_id=str(member.id), 
                    details={
                        "username": member.name,
                        "avatar_url": member.display_avatar.url if member.display_avatar else None,
                        "text": t("events.invites.joined_no_invite_text", loc)
                    }
                )

        if discord_on:
            try: await log_channel.send(embed=embed)
            except discord.Forbidden as exc:
                log.warning(
                    "could not send invite log (guild=%s, channel=%s, member=%s): %s",
                    member.guild.id, log_channel.id, member.id, exc, exc_info=True,
                )

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(InviteEvents(bot))
