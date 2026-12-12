from __future__ import annotations
import inspect
import logging
import math
import os
import platform
import time

import discord
import psutil
import asyncio
from discord.ext import commands
from discord import app_commands

from core.embed import EmbedBuilder
from core.checks import kumiho_app_check
from core.i18n import t

log = logging.getLogger(__name__)

_OWNER_IDS: list[str] = [
    o.strip() for o in (os.getenv("OWNER_ID") or "").split(",") if o.strip()
]
# Kumiho Bot banner — static fallback
_KUMIHO_BANNER = (
    "https://cdn.discordapp.com/banners/1505199750855659570/"
    "7b097c5d9cffbb17df26b5357adf92a1.png?size=512"
)

def build_utils_embed(
    title: str | None,
    description: str | None = None,
    color: discord.Color = discord.Color.blurple(),
    image_url: str | None = None,
    thumbnail_url: str | None = None,
    *,
    locale: str = "tr",
) -> discord.Embed:
    """Build the standard embed for utility slash commands."""
    builder = EmbedBuilder(title=title, description=description, color=color)
    if image_url:
        builder.set_image(image_url)
    if thumbnail_url:
        builder.set_thumbnail(thumbnail_url)
    return builder.set_footer(t("utils.footer", locale)).set_timestamp().build()


class Utils(commands.Cog):
    category = "Genel Araçlar"
    category_emoji = "🔧"
    """
    Utility commands for the bot.
    """

    def __init__(self, bot):
        self.category = "Genel Araçlar"
        self.category_emoji = "🔧"
        self.bot = bot
        self.bot_start_time = time.time()

    async def _resolve_locale(self, obj, interaction=None) -> str:
        # Resolve the effective locale once per command (user > guild > en).
        # Without a real DB (unit-test fakes) keep the legacy "tr" default,
        # mirroring main._resolve_ctx_locale.
        db = getattr(self.bot, "db", None)
        if db is None:
            return "tr"
        getter = getattr(db, "get_user_locale", None)
        if getter is None or not inspect.iscoroutinefunction(getter):
            return "tr"
        user = getattr(obj, "author", None) or getattr(obj, "user", None)
        guild = getattr(obj, "guild", None)
        if interaction is not None:
            user = getattr(interaction, "user", None) or user
            guild = getattr(interaction, "guild", None) or guild
        try:
            from core.i18n_store import resolve_locale

            return await resolve_locale(
                db,
                user_id=getattr(user, "id", None),
                guild_id=getattr(guild, "id", None) if guild is not None else None,
                interaction=interaction,
            )
        except Exception:
            log.exception("Utils: locale resolution failed; falling back to tr")
            return "tr"


    @commands.command()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def ping(self, ctx):
        """Check the bot's latency.

**Usage:** `{prefix}ping`"""
        loc = await self._resolve_locale(ctx)
        embed = discord.Embed(
            title=t("utils.ping.title", loc),
            description=t("utils.ping.prefix_description", loc, ms=round(self.bot.latency * 1000)),
            color=discord.Color.from_rgb(0, 200, 255),
        )
        embed.set_image(url=_KUMIHO_BANNER)
        await ctx.send(embed=embed)

    # NOTE: no "owner" alias here. FINAL5-G6's `/owner` hybrid group
    # (Commands/owner.py) owns the `owner` name on BOTH slash and prefix
    # (`f.owner` opens that group); an `owner` alias on this command made
    # the second-loaded cog fail with CommandRegistrationError regardless
    # of load order. `f.owners` (prefix) and `/bot owners` (slash, below)
    # are unaffected -- see tests/test_cog_load_owner_utils.py.
    @commands.command()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def owners(self, ctx):
        """List the bot owners.

**Usage:** `{prefix}owners`"""
        loc = await self._resolve_locale(ctx)
        names = []
        for user_id in _OWNER_IDS:
            user = ctx.bot.get_user(int(user_id))
            names.append(user.display_name if user else t("utils.owners.unknown_user", loc, user_id=user_id))
        if not names:
            return await ctx.send(t("utils.owners.no_owners", loc))
        await ctx.send(t("utils.owners.list_prefix", loc, names=", ".join(names)))

    @commands.command()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def banner(self, ctx, member: discord.Member = None):
        """View a user's banner.\n\n**Usage:** `{prefix}banner [@user]`"""
        loc = await self._resolve_locale(ctx)
        member = member or ctx.author
        user = await self.bot.fetch_user(member.id)
        banner = user.banner
        embed = discord.Embed(
            title=t("utils.banner.prefix_title", loc, name=member.display_name),
            color=discord.Color.blurple(),
        )
        if banner:
            banner_url = banner.with_format("gif" if banner.is_animated() else "png").url
            embed.description = t("utils.banner.link", loc, url=banner_url)
            embed.set_image(url=banner_url)
            await ctx.send(embed=embed)
        else:
            await ctx.send(t("utils.banner.prefix_none", loc))

    @commands.command(
        aliases=["pfp", "profile picture"],
    )
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def avatar(self, ctx, member: discord.Member = None):
        """View a user's avatar.\n\n**Usage:** `{prefix}avatar [@user]`"""
        loc = await self._resolve_locale(ctx)
        member = member or ctx.author

        display_avatar = member.display_avatar
        avatar = member.avatar

        embed = discord.Embed(
            title=t("utils.avatar.prefix_title", loc, name=member.display_name),
            color=discord.Color.blurple(),
        )
        global_url = avatar.url if avatar else display_avatar.url

        embed.add_field(
            name=t("utils.avatar.links_label", loc),
            value=t("utils.avatar.links", loc, display_url=display_avatar.url, global_url=global_url),
        )
        embed.set_image(url=display_avatar.url)

        await ctx.send(embed=embed)

    @commands.command(name="about", aliases=["botinfo", "stats"])
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def about(self, ctx):
        """Get information about the bot.\n\n**Usage:** `{prefix}about`"""

        loc = await self._resolve_locale(ctx)
        uptime = round(time.time() - self.bot_start_time)

        mins, secs = divmod(uptime, 60)
        hours, mins = divmod(mins, 60)
        days, hours = divmod(hours, 24)
        uptime_str = t(
            "utils.about.uptime_format", loc, days=days, hours=hours, minutes=mins, seconds=secs
        )
        
        pm2_stats_str = ""
        try:
            stats = {
                "Kumiho-Bot": {"cpu": 0.0, "ram": 0.0},
                "Kumiho-API": {"cpu": 0.0, "ram": 0.0},
                "Kumiho-Dashboard": {"cpu": 0.0, "ram": 0.0}
            }
            
            for p in psutil.process_iter(['cmdline']):
                try:
                    cmdline = p.info.get('cmdline')
                    if not cmdline:
                        continue
                    
                    cmd_str = ' '.join(cmdline).lower()
                    app_name = None
                    
                    if "main.py" in cmd_str and "python" in cmd_str:
                        app_name = "Kumiho-Bot"
                    elif "uvicorn" in cmd_str and "main:app" in cmd_str:
                        app_name = "Kumiho-API"
                    elif ("processcontainerfork" in cmd_str and "node" in cmd_str) or "vite" in cmd_str:
                        app_name = "Kumiho-Dashboard"
                    
                    if app_name:
                        # Fetch CPU percent (non-blocking if interval=None, but we need a quick measure so interval=0.1)
                        # To avoid blocking discord loop, we just use memory_percent or non-blocking cpu_percent
                        cpu = p.cpu_percent(interval=None) 
                        ram = p.memory_info().rss / (1024 * 1024)
                        stats[app_name]["cpu"] += cpu
                        stats[app_name]["ram"] += ram
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            # Need to call cpu_percent twice for accurate readings (first call is usually 0.0 without interval)
            await asyncio.sleep(0.5)
            
            for p in psutil.process_iter(['cmdline']):
                try:
                    cmdline = p.info.get('cmdline')
                    if not cmdline:
                        continue
                    
                    cmd_str = ' '.join(cmdline).lower()
                    app_name = None
                    
                    if "main.py" in cmd_str and "python" in cmd_str:
                        app_name = "Kumiho-Bot"
                    elif "uvicorn" in cmd_str and "main:app" in cmd_str:
                        app_name = "Kumiho-API"
                    elif ("processcontainerfork" in cmd_str and "node" in cmd_str) or "vite" in cmd_str:
                        app_name = "Kumiho-Dashboard"
                    
                    if app_name:
                        cpu = p.cpu_percent(interval=None) 
                        # Update the CPU value with the second reading
                        stats[app_name]["cpu"] = cpu
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass

            stats_lines = []
            for name, data in stats.items():
                stats_lines.append(f"• **{name}**: `{data['cpu']:.1f}%` CPU | `{data['ram']:.1f} MB` RAM")
            
            pm2_stats_str = "\n".join(stats_lines)
        except Exception as e:
            log.error(f"Failed to get psutil app stats: {e}")
            pass

        embed = discord.Embed(
            title=t("utils.about.prefix_title", loc),
            color=discord.Color.blurple(),
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.add_field(
            name=t("utils.about.library", loc), value=f"discord.py `v{discord.__version__}`", inline=True
        )
        embed.add_field(
            name=t("utils.about.python", loc), value=f"`v{platform.python_version()}`", inline=True
        )
        embed.add_field(name=t("utils.about.platform", loc), value=f"`{platform.system()}`", inline=True)

        if pm2_stats_str:
            embed.add_field(name=t("utils.about.apps_usage", loc), value=pm2_stats_str, inline=False)
        else:
            embed.add_field(name=t("utils.about.host_cpu", loc), value=f"{psutil.cpu_percent()}%", inline=True)
            embed.add_field(name=t("utils.about.host_ram", loc), value=f"{psutil.virtual_memory().percent}%", inline=True)
        embed.add_field(name=t("utils.about.uptime", loc), value=f"`{uptime_str}`", inline=True)
        embed.add_field(
            name=t("utils.about.servers", loc),
            value=t("utils.about.server_value", loc, count=len(self.bot.guilds)),
            inline=True,
        )
        embed.add_field(
            name=t("utils.about.total_users", loc),
            value=t(
                "utils.about.member_value",
                loc,
                count=sum(g.member_count for g in self.bot.guilds if g.member_count) if self.bot.guilds else 0,
            ),
            inline=True,
        )
        embed.add_field(
            name=t("utils.about.ping_latency", loc),
            value=f"`{round(self.bot.latency * 1000)}ms`",
            inline=True,
        )
        await ctx.send(embed=embed)

    @commands.command(aliases=["ui", "whois"])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def userinfo(self, ctx, member: discord.Member = None):
        """View detailed information about a user.\n\n**Usage:** `{prefix}userinfo [@user]`"""
        loc = await self._resolve_locale(ctx)
        member = member or ctx.author

        profile = member.display_avatar.url
        name = member.name
        id = member.id

        status_map = {
            "online": t("utils.status.online", loc),
            "idle": t("utils.status.idle", loc),
            "dnd": t("utils.status.dnd", loc),
            "offline": t("utils.status.offline", loc),
        }

        status = status_map.get(str(member.status).lower(), t("utils.status.offline", loc))
        activity = member.activity.name if member.activity else t("utils.userinfo.no_activity", loc)
        activity = f"{status} | {activity}"

        created = f"<t:{int(member.created_at.timestamp())}:F>\n(<t:{int(member.created_at.timestamp())}:R>)"
        joined = (
            f"<t:{int(member.joined_at.timestamp())}:F>\n(<t:{int(member.joined_at.timestamp())}:R>)"
            if member.joined_at
            else "N/A"
        )

        key_perms = []
        perms = {
            "administrator": t("utils.perm.administrator", loc),
            "manage_guild": t("utils.perm.manage_guild", loc),
            "manage_roles": t("utils.perm.manage_roles", loc),
            "manage_channels": t("utils.perm.manage_channels", loc),
            "kick_members": t("utils.perm.kick_members", loc),
            "ban_members": t("utils.perm.ban_members", loc),
        }
        for perm, label in perms.items():
            if getattr(member.guild_permissions, perm):
                key_perms.append(label)

        key_perms_text = ", ".join(key_perms) if key_perms else t("utils.userinfo.standard_member", loc)

        roles = [role.mention for role in reversed(member.roles[1:])]
        roles_text = ", ".join(roles) if roles else t("utils.userinfo.prefix_roles_none", loc)

        colour = member.color if member.color.value != 0 else discord.Color.blurple()

        embed = discord.Embed(
            title=t("utils.userinfo.prefix_title", loc, name=member.display_name),
            color=colour,
        )
        embed.set_thumbnail(url=profile)

        embed.add_field(name=t("utils.userinfo.username", loc), value=name, inline=True)
        embed.add_field(name=t("utils.userinfo.id_label", loc), value=f"```{id}```", inline=True)
        embed.add_field(
            name=t("utils.userinfo.status_activity", loc),
            value=activity,
            inline=True,
        )

        embed.add_field(name=t("utils.userinfo.created", loc), value=created, inline=True)
        embed.add_field(name=t("utils.userinfo.joined", loc), value=joined, inline=True)

        embed.add_field(
            name=t("utils.userinfo.key_permissions", loc), value=f"`{key_perms_text}`", inline=False
        )
        embed.add_field(
            name=t("utils.userinfo.roles", loc, count=len(roles)), value=roles_text, inline=False
        )

        await ctx.send(embed=embed)

    # ──────────────────────────────────────────────────────────────────────
    # Slash commands — prefix commands above are kept for backwards compatibility.
    # /profil and /bot group the rarer leaves to save global slots (43 -> 19 overall).
    profil_slash = app_commands.Group(name="profil", description="utils.profil_group.description")
    info_slash = app_commands.Group(name="bot", description="utils.bot_group.description")
    # ──────────────────────────────────────────────────────────────────────

    @app_commands.command(name="ping", description="cmd.ping.help")
    @kumiho_app_check("public")
    async def slash_ping(self, interaction: discord.Interaction) -> None:
        """Latency slash command."""
        await interaction.response.defer()
        loc = await self._resolve_locale(interaction, interaction=interaction)
        raw_latency = self.bot.latency
        latency_text = t("utils.latency_unmeasured", loc) if math.isnan(raw_latency) else f"{round(raw_latency * 1000)} ms"
        embed = build_utils_embed(
            t("utils.ping.title", loc),
            t("utils.ping.slash_description", loc, latency=latency_text),
            discord.Color.from_rgb(0, 200, 255),
            image_url=_KUMIHO_BANNER,
            locale=loc,
        )
        embed.add_field(name=t("utils.ping.status_label", loc), value=t("utils.ping.online", loc), inline=True)
        embed.add_field(name=t("utils.ping.latency_label", loc), value=f"`{latency_text}`", inline=True)
        await interaction.followup.send(embed=embed)

    @info_slash.command(name="owners", description="cmd.owners.help")
    @kumiho_app_check("public")
    async def slash_owners(self, interaction: discord.Interaction) -> None:
        """Bot owners slash command."""
        await interaction.response.defer()
        loc = await self._resolve_locale(interaction, interaction=interaction)
        names = []
        for user_id in _OWNER_IDS:
            user = self.bot.get_user(int(user_id))
            names.append(user.display_name if user else t("utils.owners.unknown_user", loc, user_id=user_id))
        description = "\n".join(f"• **{name}**" for name in names) if names else t("utils.owners.no_owners", loc)
        embed = build_utils_embed(t("utils.owners.title", loc), description, discord.Color.gold(), locale=loc)
        await interaction.followup.send(embed=embed)

    @profil_slash.command(name="banner", description="cmd.banner.help")
    @app_commands.describe(uye="utils.banner.param_member")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_banner(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Banner slash command."""
        await interaction.response.defer()
        loc = await self._resolve_locale(interaction, interaction=interaction)
        member = uye or interaction.user
        try:
            user = await self.bot.fetch_user(member.id)
        except discord.HTTPException:
            embed = build_utils_embed(
                t("utils.banner.error_title", loc),
                t("utils.banner.error_body", loc),
                discord.Color.red(),
                locale=loc,
            )
            return await interaction.followup.send(embed=embed, ephemeral=True)

        banner = user.banner
        if banner:
            banner_url = banner.with_format("gif" if banner.is_animated() else "png").url
            embed = build_utils_embed(
                t("utils.banner.title", loc, name=member.display_name),
                t("utils.banner.link", loc, url=banner_url),
                discord.Color.blurple(),
                image_url=banner_url,
                locale=loc,
            )
        else:
            embed = build_utils_embed(
                t("utils.banner.none_title", loc),
                t("utils.banner.none_body", loc, name=member.display_name),
                discord.Color.orange(),
                thumbnail_url=member.display_avatar.url,
                locale=loc,
            )
        await interaction.followup.send(embed=embed)

    @profil_slash.command(name="avatar", description="cmd.avatar.help")
    @app_commands.describe(uye="utils.avatar.param_member")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_avatar(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Avatar slash command."""
        await interaction.response.defer()
        loc = await self._resolve_locale(interaction, interaction=interaction)
        member = uye or interaction.user
        display_avatar = member.display_avatar
        global_avatar = member.avatar
        global_url = global_avatar.url if global_avatar else display_avatar.url
        embed = build_utils_embed(
            t("utils.avatar.title", loc, name=member.display_name),
            t("utils.avatar.links", loc, display_url=display_avatar.url, global_url=global_url),
            discord.Color.blurple(),
            image_url=display_avatar.url,
            locale=loc,
        )
        await interaction.followup.send(embed=embed)

    @info_slash.command(name="about", description="utils.botinfo.description")
    @kumiho_app_check("public")
    async def slash_about(self, interaction: discord.Interaction) -> None:
        """Bot info slash command."""
        await interaction.response.defer()
        loc = await self._resolve_locale(interaction, interaction=interaction)
        uptime = round(time.time() - self.bot_start_time)
        mins, secs = divmod(uptime, 60)
        hours, mins = divmod(mins, 60)
        days, hours = divmod(hours, 24)
        uptime_str = t(
            "utils.about.uptime_format", loc, days=days, hours=hours, minutes=mins, seconds=secs
        )

        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            system_line = f"CPU `{cpu:.1f}%` • RAM `{ram:.1f}%`"
        except Exception as exc:  # psutil may be restricted in some environments
            log.warning("Slash about: could not read system info: %s", exc)
            system_line = t("utils.about.system_unavailable", loc)

        raw_latency = self.bot.latency
        latency_text = t("utils.latency_unmeasured", loc) if math.isnan(raw_latency) else f"{round(raw_latency * 1000)} ms"
        guild_count = len(self.bot.guilds)
        member_count = sum(g.member_count or 0 for g in self.bot.guilds)
        builder = (
            EmbedBuilder(
                title=t("utils.about.title", loc),
                description=t("utils.about.description", loc),
                color=discord.Color.blurple(),
            )
            .set_thumbnail(self.bot.user.display_avatar.url)
            .add_field(name=t("utils.about.library", loc), value=f"discord.py `v{discord.__version__}`", inline=True)
            .add_field(name=t("utils.about.python", loc), value=f"`v{platform.python_version()}`", inline=True)
            .add_field(name=t("utils.about.platform", loc), value=f"`{platform.system()}`", inline=True)
            .add_field(name=t("utils.about.servers", loc), value=f"`{guild_count}`", inline=True)
            .add_field(name=t("utils.about.total_users", loc), value=f"`{member_count}`", inline=True)
            .add_field(name=t("utils.ping.latency_label", loc), value=f"`{latency_text}`", inline=True)
            .add_field(name=t("utils.about.system", loc), value=system_line, inline=False)
            .add_field(name=t("utils.about.uptime", loc), value=f"`{uptime_str}`", inline=False)
            .set_footer(t("utils.footer", loc))
            .set_timestamp()
        )
        await interaction.followup.send(embed=builder.build())

    @app_commands.command(name="userinfo", description="cmd.userinfo.help")
    @app_commands.describe(uye="utils.userinfo.param_member")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_userinfo(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """User info slash command."""
        await interaction.response.defer()
        loc = await self._resolve_locale(interaction, interaction=interaction)
        member = uye if uye is not None else interaction.user
        if not isinstance(member, discord.Member):  # guild_only guarantees this; safety net
            embed = build_utils_embed(
                t("utils.userinfo.guild_context_title", loc),
                t("utils.userinfo.guild_context_body", loc),
                discord.Color.red(),
                locale=loc,
            )
            return await interaction.followup.send(embed=embed, ephemeral=True)

        status_map = {
            "online": t("utils.status.online", loc),
            "idle": t("utils.status.idle", loc),
            "dnd": t("utils.status.dnd", loc),
            "offline": t("utils.status.offline", loc),
        }
        status = status_map.get(
            str(getattr(member, "status", "offline")).lower(), t("utils.status.offline", loc)
        )
        activity = getattr(getattr(member, "activity", None), "name", None) or t(
            "utils.userinfo.no_activity", loc
        )

        perms = {
            "administrator": t("utils.perm.administrator", loc),
            "manage_guild": t("utils.perm.manage_guild", loc),
            "manage_roles": t("utils.perm.manage_roles", loc),
            "manage_channels": t("utils.perm.manage_channels", loc),
            "kick_members": t("utils.perm.kick_members", loc),
            "ban_members": t("utils.perm.ban_members", loc),
        }
        key_perms = [label for perm, label in perms.items() if getattr(member.guild_permissions, perm, False)]
        roles = [role.mention for role in reversed(member.roles[1:])]

        created_ts = int(member.created_at.timestamp())
        builder = (
            EmbedBuilder(
                title=t("utils.userinfo.title", loc, name=member.display_name),
                description=f"{member.mention} • `{member.id}`",
                color=member.color if member.color.value != 0 else discord.Color.blurple(),
            )
            .set_thumbnail(member.display_avatar.url)
            .add_field(name=t("utils.userinfo.username", loc), value=member.name, inline=True)
            .add_field(name=t("utils.userinfo.status", loc), value=status, inline=True)
            .add_field(name=t("utils.userinfo.activity", loc), value=activity, inline=True)
            .add_field(
                name=t("utils.userinfo.created", loc),
                value=f"<t:{created_ts}:F>\n(<t:{created_ts}:R>)",
                inline=True,
            )
        )
        if member.joined_at:
            joined_ts = int(member.joined_at.timestamp())
            builder.add_field(
                name=t("utils.userinfo.joined", loc),
                value=f"<t:{joined_ts}:F>\n(<t:{joined_ts}:R>)",
                inline=True,
            )
        builder.add_field(
            name=t("utils.userinfo.key_permissions", loc),
            value=", ".join(key_perms) if key_perms else t("utils.userinfo.standard_member", loc),
            inline=False,
        )
        builder.add_field(
            name=t("utils.userinfo.roles", loc, count=len(roles)),
            value=", ".join(roles) if roles else t("utils.userinfo.no_roles", loc),
            inline=False,
        )
        embed = builder.set_footer(t("utils.footer", loc)).set_timestamp().build()
        await interaction.followup.send(embed=embed)

    async def cog_command_error(self, ctx, error):
        # Central formatter (localized embed + help button); raw error goes to the log only.
        from core.command_errors import build_error_message

        loc = await self._resolve_locale(ctx, interaction=getattr(ctx, "interaction", None))
        embed, view, kind = build_error_message(ctx, error, locale=loc)
        if kind in ("unexpected", "db_error"):
            log.error(
                "Utils command error [%s]: %s",
                getattr(ctx, "command", None),
                error,
                exc_info=(type(error), error, error.__traceback__),
            )
        await ctx.send(embed=embed, view=view)


async def setup(bot):
    await bot.add_cog(Utils(bot))
