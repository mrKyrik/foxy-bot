from __future__ import annotations
import logging
import math
import os
import platform
import time

import discord
import psutil
import asyncio
import json
from discord.ext import commands
from discord import app_commands

from core.embed import EmbedBuilder
from core.checks import kumiho_app_check

log = logging.getLogger(__name__)

_OWNER_IDS: list[str] = [
    o.strip() for o in (os.getenv("OWNER_ID") or "").split(",") if o.strip()
]
# Kumiho Bot banner — static fallback
_KUMIHO_BANNER = (
    "https://cdn.discordapp.com/banners/1505199750855659570/"
    "7b097c5d9cffbb17df26b5357adf92a1.png?size=512"
)

UTILS_FOOTER = "Kumiho • Araçlar"


def build_utils_embed(
    title: str | None,
    description: str | None = None,
    color: discord.Color = discord.Color.blurple(),
    image_url: str | None = None,
    thumbnail_url: str | None = None,
) -> discord.Embed:
    """Araçlar slash komutları için standart embed üretir."""
    builder = EmbedBuilder(title=title, description=description, color=color)
    if image_url:
        builder.set_image(image_url)
    if thumbnail_url:
        builder.set_thumbnail(thumbnail_url)
    return builder.set_footer(UTILS_FOOTER).set_timestamp().build()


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


    @commands.command()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def ping(self, ctx):
        """Check the bot's latency.

**Usage:** `{prefix}ping`"""
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"Latency: **{round(self.bot.latency * 1000)}ms**",
            color=discord.Color.from_rgb(0, 200, 255),
        )
        embed.set_image(url=_KUMIHO_BANNER)
        await ctx.send(embed=embed)

    @commands.command(aliases=["owner"])
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def owners(self, ctx):
        """List the bot owners.

**Usage:** `{prefix}owners`"""
        names = []
        for user_id in _OWNER_IDS:
            user = ctx.bot.get_user(int(user_id))
            names.append(user.display_name if user else f"Unknown User ({user_id})")
        if not names:
            return await ctx.send("No owners found.")
        await ctx.send(f"The owners of this bot are: {', '.join(names)}")

    @commands.command()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def banner(self, ctx, member: discord.Member = None):
        """View a user's banner.\n\n**Usage:** `{prefix}banner [@user]`"""
        member = member or ctx.author
        user = await self.bot.fetch_user(member.id)
        banner = user.banner
        embed = discord.Embed(
            title=f"{member.display_name}'s Banner",
            color=discord.Color.blurple(),
        )
        if banner:
            banner_url = banner.with_format("gif" if banner.is_animated() else "png").url
            embed.description = f"[Banner Link]({banner_url})"
            embed.set_image(url=banner_url)
            await ctx.send(embed=embed)
        else:
            await ctx.send("No banner found.")

    @commands.command(
        aliases=["pfp", "profile picture"],
    )
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def avatar(self, ctx, member: discord.Member = None):
        """View a user's avatar.\n\n**Usage:** `{prefix}avatar [@user]`"""
        member = member or ctx.author

        dAvatar = member.display_avatar
        avatar = member.avatar

        embeded = discord.Embed(
            title=f"{member.display_name}'s Avatar",
            color=discord.Color.blurple(),
        )
        globalUrl = avatar.url if avatar else dAvatar.url

        embeded.add_field(
            name="Links",
            value=f"[Display Avatar]({dAvatar.url}) | [Global Avatar]({globalUrl})",
        )
        embeded.set_image(url=dAvatar.url)

        await ctx.send(embed=embeded)

    @commands.command(name="about", aliases=["botinfo", "stats"])
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def about(self, ctx):
        """Get information about the bot.\n\n**Usage:** `{prefix}about`"""

        uptime = round(time.time() - self.bot_start_time)

        mins, secs = divmod(uptime, 60)
        hours, mins = divmod(mins, 60)
        days, hours = divmod(hours, 24)
        uptime_str = f"`{days}d {hours}h {mins}m {secs}s`"
        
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
            title="🤖 **Bot Information & System Stats**",
            color=discord.Color.blurple(),
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.add_field(
            name="Library", value=f"discord.py `v{discord.__version__}`", inline=True
        )
        embed.add_field(
            name="Python Version", value=f"`v{platform.python_version()}`", inline=True
        )
        embed.add_field(name="OS Platform", value=f"`{platform.system()}`", inline=True)
        
        if pm2_stats_str:
            embed.add_field(name="Kumiho Apps Usage (PM2)", value=pm2_stats_str, inline=False)
        else:
            embed.add_field(name="Host CPU Usage", value=f"{psutil.cpu_percent()}%", inline=True)
            embed.add_field(name="Host RAM Usage", value=f"{psutil.virtual_memory().percent}%", inline=True)
        embed.add_field(name="Uptime", value=uptime_str, inline=True)
        embed.add_field(
            name="Servers Count", value=f"`{len(self.bot.guilds)} guilds`", inline=True
        )
        embed.add_field(
            name="Total Users",
            value=f"`{sum(g.member_count for g in self.bot.guilds if g.member_count) if self.bot.guilds else 0} members`",
            inline=True,
        )
        embed.add_field(
            name="Ping / Latency",
            value=f"`{round(self.bot.latency * 1000)}ms`",
            inline=True,
        )
        await ctx.send(embed=embed)

    @commands.command(aliases=["ui", "whois"])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def userinfo(self, ctx, member: discord.Member = None):
        """View detailed information about a user.\n\n**Usage:** `{prefix}userinfo [@user]`"""
        member = member or ctx.author

        profile = member.display_avatar.url
        name = member.name
        id = member.id

        statusEmojis = {
            "online": "🟢 Online",
            "idle": "🌙 Idle",
            "dnd": "🔴 Do Not Disturb",
            "offline": "⚪ Offline",
        }

        status = statusEmojis.get(str(member.status).lower(), "⚪ Offline")
        activity = member.activity.name if member.activity else "None"
        activity = f"{status} | {activity}"

        created = f"<t:{int(member.created_at.timestamp())}:F>\n(<t:{int(member.created_at.timestamp())}:R>)"
        joined = (
            f"<t:{int(member.joined_at.timestamp())}:F>\n(<t:{int(member.joined_at.timestamp())}:R>)"
            if member.joined_at
            else "N/A"
        )

        key_perms = []
        perms = {
            "administrator": "👑 Administrator",
            "manage_guild": "⚙️ Manage Server",
            "manage_roles": "🛡️ Manage Roles",
            "manage_channels": "📁 Manage Channels",
            "kick_members": "👢 Kick Members",
            "ban_members": "🔨 Ban Members",
        }
        for perm, label in perms.items():
            if getattr(member.guild_permissions, perm):
                key_perms.append(label)

        key_perms_text = ", ".join(key_perms) if key_perms else "Standard Member"

        roles = [role.mention for role in reversed(member.roles[1:])]
        rolesText = ", ".join(roles) if roles else "N/A"

        colour = member.color if member.color.value != 0 else discord.Color.blurple()

        embeded = discord.Embed(
            title=f"User Info | {member.display_name}",
            color=colour,
        )
        embeded.set_thumbnail(url=profile)

        embeded.add_field(name="Username", value=name, inline=True)
        embeded.add_field(name="ID", value=f"```{id}```", inline=True)
        embeded.add_field(
            name="Status | Activity",
            value=activity,
            inline=True,
        )

        embeded.add_field(name="📅 Account Created", value=created, inline=True)
        embeded.add_field(name="📥 Joined Server", value=joined, inline=True)

        embeded.add_field(
            name="🔑 Key Permissions", value=f"`{key_perms_text}`", inline=False
        )
        embeded.add_field(
            name=f"🎭 Roles ({len(roles)})", value=rolesText, inline=False
        )

        await ctx.send(embed=embeded)

    # ──────────────────────────────────────────────────────────────────────
    # Slash commands — prefix commands above are kept for backwards compatibility.
    # /profil and /bot group the rarer leaves to save global slots (43 -> 19 overall).
    profil_slash = app_commands.Group(name="profil", description="Profil görselleri: avatar ve banner resmi")
    info_slash = app_commands.Group(name="bot", description="Bot bilgisi: hakkında ve sahiplerini listeleme")
    # ──────────────────────────────────────────────────────────────────────

    @app_commands.command(name="ping", description="Botun WebSocket gecikmesini gösterir")
    @kumiho_app_check("public")
    async def slash_ping(self, interaction: discord.Interaction) -> None:
        """Gecikme slash komutu."""
        await interaction.response.defer()
        raw_latency = self.bot.latency
        latency_text = "ölçülemiyor" if math.isnan(raw_latency) else f"{round(raw_latency * 1000)} ms"
        embed = build_utils_embed(
            "🏓 Pong!",
            f"WebSocket gecikmesi: **{latency_text}**",
            discord.Color.from_rgb(0, 200, 255),
            image_url=_KUMIHO_BANNER,
        )
        embed.add_field(name="Durum", value="🟢 Çevrimiçi", inline=True)
        embed.add_field(name="Gecikme", value=f"`{latency_text}`", inline=True)
        await interaction.followup.send(embed=embed)

    @info_slash.command(name="owners", description="Botun sahiplerini listeler")
    @kumiho_app_check("public")
    async def slash_owners(self, interaction: discord.Interaction) -> None:
        """Bot sahipleri slash komutu."""
        await interaction.response.defer()
        names = []
        for user_id in _OWNER_IDS:
            user = self.bot.get_user(int(user_id))
            names.append(user.display_name if user else f"Bilinmeyen kullanıcı ({user_id})")
        description = "\n".join(f"• **{name}**" for name in names) if names else "Kayıtlı bot sahibi yok."
        embed = build_utils_embed("👑 Bot Sahipleri", description, discord.Color.gold())
        await interaction.followup.send(embed=embed)

    @profil_slash.command(name="banner", description="Bir kullanıcının profil banner görselini gösterir")
    @app_commands.describe(uye="Banner'ı görüntülenecek üye (boş bırakılırsa sen)")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_banner(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Banner slash komutu."""
        await interaction.response.defer()
        member = uye or interaction.user
        try:
            user = await self.bot.fetch_user(member.id)
        except discord.HTTPException:
            embed = build_utils_embed(
                "❌ Banner alınamadı",
                "Kullanıcı bilgisi Discord'dan çekilemedi, biraz sonra tekrar dene.",
                discord.Color.red(),
            )
            return await interaction.followup.send(embed=embed, ephemeral=True)

        banner = user.banner
        if banner:
            banner_url = banner.with_format("gif" if banner.is_animated() else "png").url
            embed = build_utils_embed(
                f"🖼️ {member.display_name} — Banner",
                f"[Banner bağlantısı]({banner_url})",
                discord.Color.blurple(),
                image_url=banner_url,
            )
        else:
            embed = build_utils_embed(
                "🖼️ Banner yok",
                f"**{member.display_name}** için özel bir banner ayarlanmamış.",
                discord.Color.orange(),
                thumbnail_url=member.display_avatar.url,
            )
        await interaction.followup.send(embed=embed)

    @profil_slash.command(name="avatar", description="Bir kullanıcının avatarını gösterir")
    @app_commands.describe(uye="Avatarı görüntülenecek üye (boş bırakılırsa sen)")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_avatar(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Avatar slash komutu."""
        await interaction.response.defer()
        member = uye or interaction.user
        display_avatar = member.display_avatar
        global_avatar = member.avatar
        global_url = global_avatar.url if global_avatar else display_avatar.url
        embed = build_utils_embed(
            f"🖼️ {member.display_name} — Avatar",
            f"[Görünen avatar]({display_avatar.url}) | [Global avatar]({global_url})",
            discord.Color.blurple(),
            image_url=display_avatar.url,
        )
        await interaction.followup.send(embed=embed)

    @info_slash.command(name="about", description="Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir")
    @kumiho_app_check("public")
    async def slash_about(self, interaction: discord.Interaction) -> None:
        """Bot bilgisi slash komutu."""
        await interaction.response.defer()
        uptime = round(time.time() - self.bot_start_time)
        mins, secs = divmod(uptime, 60)
        hours, mins = divmod(mins, 60)
        days, hours = divmod(hours, 24)
        uptime_str = f"{days}g {hours}s {mins}d {secs}sn"

        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            system_line = f"CPU `{cpu:.1f}%` • RAM `{ram:.1f}%`"
        except Exception as exc:  # psutil bazı ortamlarda kısıtlı olabilir
            log.warning("Slash about: sistem bilgisi okunamadı: %s", exc)
            system_line = "Sistem bilgisi okunamadı"

        raw_latency = self.bot.latency
        latency_text = "ölçülemiyor" if math.isnan(raw_latency) else f"{round(raw_latency * 1000)} ms"
        guild_count = len(self.bot.guilds)
        member_count = sum(g.member_count or 0 for g in self.bot.guilds)
        builder = (
            EmbedBuilder(
                title="🤖 Kumiho — Bot Bilgisi",
                description="Kumiho, topluluk yönetimi ve eğlence komutlarını tek botta toplar.",
                color=discord.Color.blurple(),
            )
            .set_thumbnail(self.bot.user.display_avatar.url)
            .add_field(name="Kütüphane", value=f"discord.py `v{discord.__version__}`", inline=True)
            .add_field(name="Python", value=f"`v{platform.python_version()}`", inline=True)
            .add_field(name="Platform", value=f"`{platform.system()}`", inline=True)
            .add_field(name="Sunucu", value=f"`{guild_count}`", inline=True)
            .add_field(name="Toplam Üye", value=f"`{member_count}`", inline=True)
            .add_field(name="Gecikme", value=f"`{latency_text}`", inline=True)
            .add_field(name="Sistem", value=system_line, inline=False)
            .add_field(name="Çalışma Süresi", value=f"`{uptime_str}`", inline=False)
            .set_footer(UTILS_FOOTER)
            .set_timestamp()
        )
        await interaction.followup.send(embed=builder.build())

    @app_commands.command(name="userinfo", description="Bir kullanıcı hakkında ayrıntılı bilgi gösterir")
    @app_commands.describe(uye="Bilgisi görüntülenecek üye (boş bırakılırsa sen)")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_userinfo(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Kullanıcı bilgisi slash komutu."""
        await interaction.response.defer()
        member = uye if uye is not None else interaction.user
        if not isinstance(member, discord.Member):  # guild_only bunu garanti eder; güvenlik ağı
            embed = build_utils_embed(
                "❌ Sunucu bağlamı gerekli",
                "Bu komut yalnızca sunucu içinde kullanılabilir.",
                discord.Color.red(),
            )
            return await interaction.followup.send(embed=embed, ephemeral=True)

        status_map = {
            "online": "🟢 Çevrimiçi",
            "idle": "🌙 Boşta",
            "dnd": "🔴 Rahatsız Etme",
            "offline": "⚪ Çevrimdışı",
        }
        status = status_map.get(str(getattr(member, "status", "offline")).lower(), "⚪ Çevrimdışı")
        activity = getattr(getattr(member, "activity", None), "name", None) or "Yok"

        perms = {
            "administrator": "👑 Yönetici",
            "manage_guild": "⚙️ Sunucu Yönetimi",
            "manage_roles": "🛡️ Rol Yönetimi",
            "manage_channels": "📁 Kanal Yönetimi",
            "kick_members": "👢 Üye Atma",
            "ban_members": "🔨 Üye Yasaklama",
        }
        key_perms = [label for perm, label in perms.items() if getattr(member.guild_permissions, perm, False)]
        roles = [role.mention for role in reversed(member.roles[1:])]

        created_ts = int(member.created_at.timestamp())
        builder = (
            EmbedBuilder(
                title=f"👤 {member.display_name}",
                description=f"{member.mention} • `{member.id}`",
                color=member.color if member.color.value != 0 else discord.Color.blurple(),
            )
            .set_thumbnail(member.display_avatar.url)
            .add_field(name="Kullanıcı Adı", value=member.name, inline=True)
            .add_field(name="Durum", value=status, inline=True)
            .add_field(name="Aktivite", value=activity, inline=True)
            .add_field(
                name="📅 Hesap Açılışı",
                value=f"<t:{created_ts}:F>\n(<t:{created_ts}:R>)",
                inline=True,
            )
        )
        if member.joined_at:
            joined_ts = int(member.joined_at.timestamp())
            builder.add_field(
                name="📥 Sunucuya Katılım",
                value=f"<t:{joined_ts}:F>\n(<t:{joined_ts}:R>)",
                inline=True,
            )
        builder.add_field(
            name="🔑 Önemli Yetkiler",
            value=", ".join(key_perms) if key_perms else "Standart üye",
            inline=False,
        )
        builder.add_field(
            name=f"🎭 Roller ({len(roles)})",
            value=", ".join(roles) if roles else "Rol yok",
            inline=False,
        )
        embed = builder.set_footer(UTILS_FOOTER).set_timestamp().build()
        await interaction.followup.send(embed=embed)

    async def cog_command_error(self, ctx, error):

        if isinstance(error, commands.MissingPermissions):
            await ctx.send("You do not have permission to use this command.")
            return
        elif isinstance(error, commands.BotMissingPermissions):
            await ctx.send("I do not have permission to do that.")
            return
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(
                f"On cooldown. Please wait **{error.retry_after:.1f} seconds**."
            )
            return

        log.exception("Utils command error in %s", ctx.command, exc_info=error)
        await ctx.send("❌ An error occurred. Please try again later.")


async def setup(bot):
    await bot.add_cog(Utils(bot))
