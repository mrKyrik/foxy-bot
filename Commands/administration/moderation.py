from __future__ import annotations
"""
Commands/administration/moderation.py
--------------------------------------
Server moderation commands — hybrid (prefix + slash) surface.

Slash tree (FINAL5-G1 grouping, was 22 top-level slots):
    Direct:        /kick, /purge, /warn, /modpanel
    /ban group:    ban, unban, softban
    /timeout grp:  timeout, untimeout
    /ses group:    mute, unmute, deafen, undeafen, disconnect, move
    /kanal group:  olustur, sil, nuke, slowmode
    /kayit group:  liste, uyarilar, uyari-sil

Prefix compatibility: every legacy top-level prefix name (`f.ban`,
`f.unban`, `f.vmute`, `f.slowmode`, ...) keeps working — either through
the group callback (ban/timeout), sub-command aliases (`f.ses vmute`),
or prefix-only shim commands that delegate to the same leaf body, so
no leaf behaviour was removed or changed.

All handlers defer first (``ctx.defer(ephemeral=True)``) and answer via
``core.embed`` helpers. Every action is logged (Python logging +
ADMIN-EVENTS.db).
"""

from core.checks import kumiho_check, evaluate_kumiho_permissions, CommandNotAllowed
import logging
import typing
import re
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Görsel standart — docs/slash-migration/PLAN.md §3.3 renk paleti
# ---------------------------------------------------------------------------
COLOR_SUCCESS = discord.Color.from_str("#2ECC71")
COLOR_ERROR = discord.Color.from_str("#E74C3C")
COLOR_WARNING = discord.Color.from_str("#E67E22")
COLOR_INFO = discord.Color.from_str("#5865F2")
COLOR_NEUTRAL = discord.Color.from_str("#95A5A6")


def _footer(command: str) -> str:
    """Embed footer metni: ``Kumiho • /<komut>``."""
    return f"Kumiho • /{command}"


SLOWMODE_CHOICES: tuple[tuple[str, str], ...] = (
    ("Kapalı", "off"),
    ("5 saniye", "5"),
    ("10 saniye", "10"),
    ("30 saniye", "30"),
    ("1 dakika", "60"),
    ("5 dakika", "300"),
)


async def slowmode_seconds_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[str]]:
    """``slowmode`` komutunun ``seconds`` seçeneği için hazır süre önerileri."""
    needle = (current or "").strip().lower()
    choices: list[app_commands.Choice[str]] = []
    for label, value in SLOWMODE_CHOICES:
        if needle and needle not in label.lower() and needle not in value:
            continue
        choices.append(app_commands.Choice(name=label, value=value))
    return choices[:25]


class Moderation(commands.Cog):
    """Sunucu moderasyon komutları. Tüm eylemler veritabanına loglanır."""

    category = "Moderasyon"
    category_emoji = "🔨"

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Moderasyon"
        self.category_emoji = "🔨"
        self.bot = bot

    # ------------------------------------------------------------------
    # İç yardımcı
    # ------------------------------------------------------------------
    async def _can_use_panel(self, interaction: discord.Interaction) -> bool:
        """Re-evaluate permission on every panel step.

        Cog methods called directly bypass @kumiho_check, so button/modal/
        confirmation steps use this helper. Fail-closed (deny) on error.
        """
        try:
            return bool(await evaluate_kumiho_permissions(interaction, "modpanel", "owner"))
        except Exception:
            return False

    async def _panel_ctx(self, interaction: discord.Interaction):
        """Build a fake ctx AFTER defer (get_context before defer is forbidden)."""
        ctx = await self.bot.get_context(interaction.message)
        ctx.author = interaction.user
        return ctx

    async def _reauthorize(self, interaction: discord.Interaction, cmd_name: str) -> bool:
        """Onay/geri-alma aninda komuta ozgu yetkiyi yeniden degerlendirir.

        Panel akisi `modpanel` anahtarini kullanir; dogrudan komuttan acilan
        onay gorunumleri kendi komut adiyla denetlenir. Hata durumunda
        fail-closed (False) doner.
        """
        try:
            return bool(await evaluate_kumiho_permissions(interaction, cmd_name, "owner"))
        except Exception:
            return False

    @staticmethod
    def _is_confirmed(ctx) -> bool:
        """Onaydan gecmis ctx bayragi (ModConfirmView yurutmeden once isaretler)."""
        return bool(getattr(ctx, "_kumiho_confirmed", False))

    async def _send_command_confirm(self, ctx, action, payload, summary,
                                    preview: typing.Optional[str] = None,
                                    irreversible: typing.Optional[bool] = None):
        """Dogrudan (panel disi) komut icin onay gorunumunu ctx.send ile gosterir."""
        embed = standard_embed(
            "⚠️ İşlem Onayı",
            _confirm_embed_text(summary, preview, irreversible),
            COLOR_WARNING,
            footer=_footer(action),
        )
        view = ModConfirmView(self, owner_id=ctx.author.id, action=action,
                              payload=payload, summary=summary, cmd_name=action)
        await ctx.send(embed=embed, view=view, ephemeral=True)
        return view

    async def _log(
        self,
        ctx: commands.Context,
        action_type: str,
        target_id: int,
        reason: str,
    ) -> None:
        """Log the action to Python logging + ADMIN-EVENTS.db."""
        # Master Log Architecture trigger
        self.bot.dispatch("mod_action", ctx, action_type.lower(), target_id, reason)

        await ctx.bot.db.log_admin_event(
            guild_id=ctx.guild.id,
            admin_id=ctx.author.id,
            action_type=action_type,
            target_id=target_id,
            reason=reason,
        )

    async def can_moderate(self, ctx: commands.Context, user: discord.Member) -> bool:
        """Hierarchy and bot-permission checks."""
        thumb = bot_thumbnail(ctx.bot)
        # Server-owner check (owner bypass)
        if ctx.author.id == ctx.guild.owner_id:
            pass  # Server owner always passes
        elif user.id == ctx.guild.owner_id:
            await ctx.send(embed=error_embed(
                "⚠️ Hiyerarşi Hatası",
                "Sunucu sahibine işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("modpanel"),
            ), ephemeral=True)
            return False
        elif user.top_role.position >= ctx.author.top_role.position:
            await ctx.send(embed=error_embed(
                "⚠️ Hiyerarşi Hatası",
                "Bu kullanıcının rolü sizinkiyle eşit ya da daha yüksek.",
                thumbnail_url=thumb,
                footer=_footer("modpanel"),
            ), ephemeral=True)
            return False

        # Bot hierarchy check
        if ctx.guild.me.top_role.position <= user.top_role.position and user.id != ctx.guild.owner_id:
            await ctx.send(embed=error_embed(
                "❌ Bot Yetkisi Yetersiz",
                "Benim rolüm bu kullanıcıdan daha düşük veya eşit olduğu için işlem yapamam.",
                thumbnail_url=thumb,
                footer=_footer("modpanel"),
            ), ephemeral=True)
            return False

        return True

    # ==================================================================
    # Üye komutları
    # ==================================================================

    @commands.hybrid_command(
        name="kick",
        description="Bir üyeyi sunucudan atar (kick)",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(kick_members=True)
    @app_commands.describe(
        user="Sunucudan atılacak üye (boş bırakılırsa seçim paneli açılır)",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def kick(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Kullanıcıyı sunucudan atar.

**Kullanım:** `{prefix}kick <@üye> [sebep]` • `/kick user:@üye reason:sebep`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    "/kick user:@üye reason:sebep",
                    description="Kimi sunucudan atacağınızı seçin: aşağıdaki listeden bir üye seçin.",
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("kick", self, owner_id=ctx.author.id),
                ephemeral=True,
            )

        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinizi veya botu atamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("kick"),
            ), ephemeral=True)

        if not await self.can_moderate(ctx, user):
            return

        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "kick", {"member": user, "reason": reason},
                f"{user.mention} sunucudan atılacak (Sebep: {reason})",
                preview="Kullanıcı ancak davet linkiyle geri dönebilir.",
                irreversible=True)
            return

        await user.kick(reason=reason)
        await self._log(ctx, "KICK", user.id, reason)

        embed = success_embed(
            "👢 Kullanıcı Atıldı",
            f"{user.mention} sunucudan atıldı.\n**Sebep:** {reason}\n"
            "⚠️ Atma işlemi geri alınamaz; kullanıcı ancak davet linkiyle geri dönebilir.",
            thumbnail_url=thumb,
            footer=_footer("kick"),
            fields=[
                ("Hedef Üye", f"{user} (`{user.id}`)", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed)

    @commands.hybrid_group(
        name="ban",
        invoke_without_command=True,
        description="Ban islemlerini yonetir (ban, unban, softban)",
    )
    @kumiho_check("owner")
    async def ban_group(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Ban group entry point.

        Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
        prefix: bare `f.ban <@member> [reason]` keeps working by
        delegating to the ban leaf with the same parameters.

        **Usage:** `{prefix}ban <@üye> [sebep]` • `/ban ban user:@uye reason:sebep`"""
        await self.ban(ctx, user, reason=reason)

    @ban_group.command(
        name="ban",
        description="Bir üyeyi sunucudan kalıcı olarak banlar",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        user="Sunucudan banlanacak üye (boş bırakılırsa seçim paneli açılır)",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def ban(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Ban a member from the server.

**Usage:** `{prefix}ban ban <@üye> [sebep]` • `/ban ban user:@üye reason:sebep`
Legacy prefix `f.ban <@üye> [sebep]` also works (group callback delegates here)."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    "/ban ban user:@üye reason:sebep",
                    description="Kimi yasaklayacağınızı seçin: aşağıdaki listeden bir üye seçin.",
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("ban", self, owner_id=ctx.author.id),
                ephemeral=True,
            )

        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinizi veya botu banlayamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ban ban"),
            ), ephemeral=True)

        if not await self.can_moderate(ctx, user):
            return

        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "ban", {"member": user, "reason": reason},
                f"{user.mention} sunucudan banlanacak (Sebep: {reason})",
                preview="Kullanıcı sunucuya geri dönemez; ban Geri Al ile kaldırılabilir.",
                irreversible=False)
            return

        await user.ban(reason=reason)
        await self._log(ctx, "BAN", user.id, reason)

        ban_user_id = user.id

        async def _undo_ban(interaction):
            undo_ctx = await self._panel_ctx(interaction)
            undo_ctx._kumiho_confirmed = True
            await self.unban(undo_ctx, ban_user_id, reason="Geri Al ile ban kaldırıldı")
            return f"<@{ban_user_id}> kullanıcısının banı kaldırıldı"

        embed = success_embed(
            "🔨 Kullanıcı Banlandı",
            f"{user.mention} sunucudan banlandı.\n**Sebep:** {reason}\n"
            "Yanlışlık olduysa aşağıdaki **Geri Al** ile banı kaldırabilirsiniz.",
            thumbnail_url=thumb,
            footer=_footer("ban ban"),
            fields=[
                ("Hedef Üye", f"{user} (`{user.id}`)", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_ban, cmd_name="unban",
            summary=f"{user.mention} banı geri alındı"))

    @ban_group.command(
        name="unban",
        description="Banlı bir kullanıcının sunucu banını kaldırır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        user_id="Banı kaldırılacak kullanıcının Discord ID'si",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def unban(
        self,
        ctx: commands.Context,
        user_id: int,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Remove a member's ban.

**Usage:** `{prefix}ban unban <kullanıcı_id> [sebep]` • `/ban unban user_id:123456789 reason:sebep`
Legacy prefix `f.unban` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        try:
            user = await self.bot.fetch_user(user_id)
            await ctx.guild.unban(user, reason=reason)
            await self._log(ctx, "UNBAN", user_id, reason)

            embed = success_embed(
                "✅ Ban Kaldırıldı",
                f"**{user}** adlı kullanıcının banı kaldırıldı.\n**Sebep:** {reason}",
                thumbnail_url=thumb,
                footer=_footer("ban unban"),
                fields=[
                    ("Kullanıcı ID", f"`{user_id}`", True),
                    ("Yetkili", ctx.author.mention, True),
                ],
            )
            await ctx.send(embed=embed)
        except discord.NotFound:
            await ctx.send(embed=error_embed(
                "❌ Kullanıcı Bulunamadı",
                f"`{user_id}` ID'li kullanıcı ban listesinde yok.",
                thumbnail_url=thumb,
                footer=_footer("ban unban"),
            ))

    @ban_group.command(
        name="softban",
        description="Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        user="Softban uygulanacak üye (boş bırakılırsa seçim paneli açılır)",
        days="Silinecek son mesaj gün sayısı (1-7, varsayılan 7)",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def softban(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        days: typing.Optional[int] = 7,
        *,
        reason: str = "Softban uygulandı (Mesajlar temizlendi)",
    ) -> None:
        """Ban a member, delete their recent messages, then instantly unban.

**Usage:** `{prefix}ban softban <@üye> [gün] [sebep]` • `/ban softban user:@üye days:7 reason:sebep`
Legacy prefix `f.softban` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    "/ban softban user:@üye days:7 reason:sebep",
                    description="Kime softban uygulayacağınızı seçin: aşağıdaki listeden bir üye seçin.",
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("softban", self, owner_id=ctx.author.id),
                ephemeral=True,
            )

        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota softban uygulayamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ban softban"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        if not self._is_confirmed(ctx):
            preview_days = max(1, min(days or 7, 7))
            await self._send_command_confirm(
                ctx, "softban", {"member": user, "days": days, "reason": reason},
                f"{user.mention} kullanıcısına softban uygulanacak (Sebep: {reason})",
                preview=(f"Kullanıcı sunucudan atılacak, son **{preview_days} günlük** "
                         "mesajları silinecek ve banı hemen kaldırılacak. "
                         "Silinen mesajlar geri getirilemez."),
                irreversible=True)
            return

        delete_days = max(1, min(days or 7, 7))
        user_id = user.id
        user_mention = user.mention

        try:
            await ctx.guild.ban(user, reason=f"Softban: {reason}", delete_message_days=delete_days)
            await ctx.guild.unban(discord.Object(id=user_id), reason="Softban: Otomatik ban kaldırma")
            await self._log(ctx, "SOFTBAN", user_id, f"{delete_days} günlük mesaj temizliği | {reason}")

            embed = success_embed(
                "🧹 Softban Uygulandı",
                f"{user_mention} kullanıcısına softban uygulandı (sunucudan atıldı ve son "
                f"{delete_days} günlük mesajları silindi).\n"
                "⚠️ Silinen mesajlar geri getirilemez.",
                thumbnail_url=thumb,
                footer=_footer("ban softban"),
                fields=[
                    ("Hedef Kullanıcı", f"{user} (`{user_id}`)", True),
                    ("Mesaj Temizliği", f"Son **{delete_days}** gün", True),
                    ("Gerekçe", f"```{reason}```", False),
                ],
            )
            await ctx.send(embed=embed)
        except discord.HTTPException:
            log.exception("Softban failed for user %s", user_id)
            await ctx.send(embed=error_embed(
                "❌ Softban Başarısız",
                "Discord API hatası oluştu; işlem tamamlanmadı.",
                thumbnail_url=thumb,
                footer=_footer("ban softban"),
            ))


    # Legacy prefix-only shims: same leaf bodies, no slash slot consumed.
    @commands.command(name="unban", description="Banlı bir kullanıcının sunucu banını kaldırır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def unban_prefix(
        self, ctx: commands.Context, user_id: int, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Legacy prefix alias for `/ban unban` (same leaf body)."""
        await self.unban(ctx, user_id, reason=reason)

    @commands.command(name="softban", description="Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def softban_prefix(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        days: typing.Optional[int] = 7,
        *,
        reason: str = "Softban uygulandı (Mesajlar temizlendi)",
    ) -> None:
        """Legacy prefix alias for `/ban softban` (same leaf body)."""
        await self.softban(ctx, user, days, reason=reason)

    @commands.hybrid_group(
        name="timeout",
        invoke_without_command=True,
        description="Susturma islemlerini yonetir (timeout, untimeout)",
    )
    @kumiho_check("owner")
    async def timeout_group(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        minutes: typing.Optional[int] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Timeout group entry point.

        Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
        prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
        working by delegating to the timeout leaf.

        **Usage:** `{prefix}timeout <@üye> [dakika] [sebep]` • `/timeout timeout user:@üye minutes:10 reason:sebep`"""
        await self.timeout(ctx, user, minutes, reason=reason)

    @timeout_group.command(
        name="timeout",
        description="Bir üyeyi belirtilen süre boyunca susturur",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    @app_commands.describe(
        user="Susturulacak üye (boş bırakılırsa seçim paneli açılır)",
        minutes="Susturma süresi (dakika, en fazla 40320)",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def timeout(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        minutes: typing.Optional[int] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Timeout a member for the given duration.

**Usage:** `{prefix}timeout timeout <@üye> <dakika> [sebep]` • `/timeout timeout user:@üye minutes:10 reason:sebep`
Legacy prefix `f.timeout <@üye> [dakika] [sebep]` also works (group callback)."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    "/timeout timeout user:@üye minutes:10 reason:sebep",
                    description="Kimi susturacağınızı seçin: aşağıdaki listeden bir üye seçin.",
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("timeout", self, owner_id=ctx.author.id),
                ephemeral=True,
            )
        if minutes is None:
            minutes = 10

        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("timeout timeout"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        if minutes > 40320:
            return await ctx.send(embed=error_embed(
                "❌ Sınır Aşıldı",
                "Maksimum 28 gün (40320 dakika) susturabilirsiniz.",
                thumbnail_url=thumb,
                footer=_footer("timeout timeout"),
            ))

        duration = timedelta(minutes=minutes)
        await user.timeout(duration, reason=reason)
        await self._log(ctx, "TIMEOUT", user.id, f"{minutes}dk | {reason}")

        timed_out_member = user

        async def _undo_timeout(interaction):
            undo_ctx = await self._panel_ctx(interaction)
            undo_ctx._kumiho_confirmed = True
            member = timed_out_member
            guild = getattr(interaction, "guild", None) or undo_ctx.guild
            if guild is not None and getattr(guild, "get_member", None):
                member = guild.get_member(timed_out_member.id) or timed_out_member
            await self.untimeout(undo_ctx, member, reason="Geri Al ile susturma kaldırıldı")
            return f"{member.mention} artık konuşabilir (susturma kaldırıldı)"

        embed = standard_embed(
            "⏱️ Kullanıcı Susturuldu",
            f"{user.mention} **{minutes} dakika** susturuldu.\n**Sebep:** {reason}\n"
            "Yanlışlık olduysa aşağıdaki **Geri Al** ile susturmayı kaldırabilirsiniz.",
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("timeout timeout"),
            fields=[
                ("Hedef Üye", f"{user} (`{user.id}`)", True),
                ("Süre", f"**{minutes}** dakika", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_timeout, cmd_name="untimeout",
            summary=f"{user.mention} susturması geri alındı"))

    @timeout_group.command(
        name="untimeout",
        description="Bir üyenin susturmasını (timeout) kaldırır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    @app_commands.describe(
        user="Susturması kaldırılacak üye (boş bırakılırsa seçim paneli açılır)",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def untimeout(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Remove a member's timeout.

**Usage:** `{prefix}timeout untimeout <@üye> [sebep]` • `/timeout untimeout user:@üye reason:sebep`
Legacy prefix `f.untimeout` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    "/timeout untimeout user:@üye reason:sebep",
                    description="Kimin susturmasını kaldıracağınızı seçin: aşağıdaki listeden bir üye seçin.",
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("timeout", self, owner_id=ctx.author.id),
                ephemeral=True,
            )

        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("timeout untimeout"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        await user.timeout(None, reason=reason)
        await self._log(ctx, "UNTIMEOUT", user.id, reason)

        embed = success_embed(
            "✅ Susturma Kaldırıldı",
            f"{user.mention} artık konuşabilir.\n**Sebep:** {reason}",
            thumbnail_url=thumb,
            footer=_footer("timeout untimeout"),
            fields=[
                ("Hedef Üye", f"{user} (`{user.id}`)", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed)


    # Legacy prefix-only shims: same leaf bodies, no slash slot consumed.
    @commands.command(name="untimeout", description="Bir üyenin susturmasını (timeout) kaldırır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    async def untimeout_prefix(
        self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Legacy prefix alias for `/timeout untimeout` (same leaf body)."""
        await self.untimeout(ctx, user, reason=reason)

    # ==================================================================
    # Mesaj komutları
    # ==================================================================

    @commands.hybrid_command(
        name="purge",
        description="Kanaldan belirtilen sayıda mesajı toplu olarak siler",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_messages=True)
    @app_commands.describe(
        amount="Silinecek mesaj sayısı (1-500; boş bırakılırsa panel açılır)",
    )
    async def purge(
        self, ctx: commands.Context, amount: typing.Optional[int] = None
    ) -> None:
        """Kanalda toplu mesaj siler.

**Kullanım:** `{prefix}purge [adet]` • `/purge amount:25`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if amount is None:
            return await ctx.send(
                embed=usage_embed(
                    "/purge amount:25",
                    description="Silinecek mesaj sayısını girin: panelden bir sayı yazın veya komuta `amount` ekleyin.",
                    thumbnail_url=thumb,
                ),
                view=ModPanelView(self, owner_id=ctx.author.id),
                ephemeral=True,
            )

        if amount < 1 or amount > 500:
            return await ctx.send(embed=error_embed(
                "❌ Geçersiz Miktar",
                "Miktar 1-500 arasında olmalıdır.",
                thumbnail_url=thumb,
                footer=_footer("purge"),
            ))

        if not self._is_confirmed(ctx):
            preview = format_purge_preview(
                amount, await channel_purge_preview(ctx.channel, amount))
            await self._send_command_confirm(
                ctx, "purge", {"amount": amount},
                f"{getattr(ctx.channel, 'mention', 'Bu kanal')} kanalından mesajlar silinecek",
                preview=preview, irreversible=True)
            return

        try:
            deleted = await ctx.channel.purge(limit=amount + 1)
            await self._log(ctx, "PURGE", ctx.channel.id, f"{len(deleted) - 1} mesaj silindi")

            embed = success_embed(
                "🗑️ Mesajlar Silindi",
                f"`{len(deleted) - 1}` mesaj başarıyla silindi.\n⚠️ Silinen mesajlar geri getirilemez.",
                thumbnail_url=thumb,
                footer=_footer("purge"),
            )
            msg = await ctx.send(embed=embed)
            try:
                await msg.delete(delay=5)
            except discord.HTTPException:
                pass
        except discord.HTTPException:
            log.exception("Purge failed in channel %s", ctx.channel.id)
            await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Discord API hatası oluştu. Muhtemelen 14 günden eski mesajları silmeye çalıştınız.",
                thumbnail_url=thumb,
                footer=_footer("purge"),
            ))

    @commands.hybrid_group(
        name="kanal",
        invoke_without_command=True,
        description="Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)",
    )
    @kumiho_check("owner")
    async def kanal_group(self, ctx: commands.Context) -> None:
        """Channel group entry point: list sub-commands.

        **Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`"""
        await ctx.defer(ephemeral=True)
        await ctx.send(embed=standard_embed(
            "Kanal Komutlari",
            "Bir alt komut secin: `olustur`, `sil`, `nuke`, `slowmode`.",
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_footer("kanal"),
            fields=[("Alt Komutlar", "`/kanal olustur` · `/kanal sil` · `/kanal nuke` · `/kanal slowmode`", False)],
        ), ephemeral=True)


    @kanal_group.command(
        name="slowmode",
        aliases=["yavasmod", "slow"],
        description="Kanalın yavaş mod (slowmode) süresini ayarlar",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        seconds="Bekleme süresi saniye cinsinden ya da 'off'",
        channel="Ayarın uygulanacağı kanal (boş bırakılırsa bu kanal)",
    )
    @app_commands.autocomplete(seconds=slowmode_seconds_autocomplete)
    async def slowmode(
        self,
        ctx: commands.Context,
        seconds: str = "0",
        channel: typing.Optional[discord.TextChannel] = None,
    ) -> None:
        """Set the channel slowmode delay.

**Usage:** `{prefix}kanal slowmode <saniye/off> [#kanal]` • `/kanal slowmode seconds:10 channel:#kanal`
Legacy prefix `f.slowmode` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        target_channel = channel or ctx.channel
        sec_str = (seconds or "").lower().replace("sn", "").replace("s", "")
        if sec_str in ("off", "kapat", "0", "none", ""):
            delay = 0
        elif sec_str.isdigit():
            delay = int(sec_str)
        else:
            return await ctx.send(
                embed=usage_embed(
                    "/kanal slowmode seconds:10",
                    description="Geçersiz süre. Örnek: `5`, `60` ya da `off`.",
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )

        if delay < 0 or delay > 21600:
            return await ctx.send(embed=error_embed(
                "❌ Geçersiz Süre",
                "Yavaş mod süresi 0 ile 21600 saniye (6 saat) arasında olmalıdır.",
                thumbnail_url=thumb,
                footer=_footer("kanal slowmode"),
            ))

        try:
            previous_delay = getattr(target_channel, "slowmode_delay", 0) or 0
            await target_channel.edit(slowmode_delay=delay, reason=f"Yavaş Mod: {ctx.author}")
            await self._log(ctx, "SLOWMODE", target_channel.id, f"{delay} saniye gecikme ayarlandı")

            if delay == 0:
                embed = success_embed(
                    "⚡ Yavaş Mod Kapatıldı",
                    f"{target_channel.mention} kanalında yavaş mod devre dışı bırakıldı.",
                    thumbnail_url=thumb,
                    footer=_footer("kanal slowmode"),
                )
            else:
                embed = standard_embed(
                    "⏳ Yavaş Mod Ayarlandı",
                    f"{target_channel.mention} kanalında üyeler her **{delay}** saniyede bir mesaj atabilir.",
                    COLOR_INFO,
                    thumbnail_url=thumb,
                    footer=_footer("kanal slowmode"),
                    fields=[
                        ("Kanal", target_channel.mention, True),
                        ("Bekleme", f"**{delay}** saniye", True),
                        ("Yetkili", ctx.author.mention, True),
                    ],
                )

            async def _undo_slowmode(interaction):
                undo_ctx = await self._panel_ctx(interaction)
                undo_ctx._kumiho_confirmed = True
                await self.slowmode(undo_ctx, seconds=str(previous_delay),
                                    channel=target_channel)
                return f"{target_channel.mention} yavaş modu **{previous_delay}** saniyeye geri alındı"

            await ctx.send(embed=embed, view=ModUndoView(
                self, owner_id=ctx.author.id, on_undo=_undo_slowmode, cmd_name="slowmode",
                summary=f"{target_channel.mention} yavaş modu geri alındı"))
        except discord.HTTPException:
            log.exception("Slowmode update failed for channel %s", target_channel.id)
            await ctx.send(embed=error_embed(
                "❌ Hata",
                "Kanal yavaş modu güncellenemedi.",
                thumbnail_url=thumb,
                footer=_footer("kanal slowmode"),
            ))


    # Legacy prefix-only shims for channel commands (no slash slot).
    @commands.command(name="create_channel", description="Sunucuda yeni bir metin kanalı oluşturur (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def create_channel_prefix(self, ctx: commands.Context, *, channel_name: str) -> None:
        """Legacy prefix alias for `/kanal olustur` (same leaf body)."""
        await self.create_channel(ctx, channel_name=channel_name)

    @commands.command(name="delete_channel", description="Belirtilen metin kanalını kalıcı olarak siler (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def delete_channel_prefix(self, ctx: commands.Context, channel: discord.TextChannel) -> None:
        """Legacy prefix alias for `/kanal sil` (same leaf body)."""
        await self.delete_channel(ctx, channel)

    @commands.command(name="nuke", description="Kanalı klonlayıp eski kanalı silerek sıfırlar (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def nuke_prefix(self, ctx: commands.Context, channel: typing.Optional[discord.TextChannel] = None) -> None:
        """Legacy prefix alias for `/kanal nuke` (same leaf body)."""
        await self.nuke(ctx, channel)

    @commands.command(name="slowmode", aliases=["yavasmod", "slow"], description="Kanalın yavaş mod (slowmode) süresini ayarlar (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def slowmode_prefix(self, ctx: commands.Context, seconds: str = "0", channel: typing.Optional[discord.TextChannel] = None) -> None:
        """Legacy prefix alias for `/kanal slowmode` (same leaf body)."""
        await self.slowmode(ctx, seconds, channel)

    # ==================================================================
    # Warning system (/warn direct; /kayit group below)
    # ==================================================================

    @commands.hybrid_command(
        name="warn",
        description="Bir üyeye uyarı verir ve veritabanına kaydeder",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        user="Uyarılacak üye",
        reason="Uyarı gerekçesi; kayda yazılır",
    )
    async def warn(
        self,
        ctx: commands.Context,
        user: discord.Member,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Kullanıcıya uyarı verir ve veritabanına kaydeder.

**Kullanım:** `{prefix}warn <@üye> [sebep]` • `/warn user:@üye reason:sebep`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinizi uyaramazsınız.",
                thumbnail_url=thumb,
                footer=_footer("warn"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        db = self.bot.db
        await db.execute(
            """
            INSERT INTO warns (guild_id, user_id, mod_id, reason)
            VALUES (?, ?, ?, ?)
            """,
            str(ctx.guild.id), str(user.id), str(ctx.author.id), reason[:1000],
        )
        await self._log(ctx, "WARN", user.id, reason[:1000])

        # Toplam uyarı sayısını al
        rows = await db.fetchall(
            "SELECT warn_id FROM warns WHERE guild_id=? AND user_id=?",
            str(ctx.guild.id), str(user.id),
        )
        total = len(rows)

        embed = standard_embed(
            "⚠️ Uyarı Verildi",
            f"{user.mention} uyarıldı.\n**Sebep:** {reason}\n**Toplam Uyarı:** {total}",
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("warn"),
            fields=[
                ("Hedef Üye", f"{user} (`{user.id}`)", True),
                ("Toplam Uyarı", f"**{total}**", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed)

    async def _warns_embed(self, guild, user):
        """Bir kullanıcının uyarı listesi embed'ini üretir (komut + panel ortak yolu)."""
        rows = await self.bot.db.fetchall(
            """
            SELECT warn_id, reason, mod_id, timestamp
            FROM warns
            WHERE guild_id=? AND user_id=?
            ORDER BY timestamp DESC
            """,
            str(guild.id), str(user.id),
        )

        if not rows:
            return standard_embed(
                f"📋 {user.display_name} — Uyarılar",
                "Bu kullanıcının uyarısı yok.",
                COLOR_NEUTRAL,
                footer="Kumiho • /kayit uyarilar",
            )

        description = ""
        for row in rows[:10]:  # En fazla 10 göster
            mod = guild.get_member(int(row["mod_id"])) or f"<@{row['mod_id']}>"
            description += (
                f"**#{row['warn_id']}** — {row['reason']}\n"
                f"› Yetkili: {mod} • {row['timestamp'][:10]}\n\n"
            )

        return standard_embed(
            f"📋 {user.display_name} — Uyarılar ({len(rows)} toplam)",
            description.strip(),
            COLOR_WARNING,
            footer="Kumiho • /kayit uyarilar",
        )

    @commands.hybrid_group(
        name="kayit",
        invoke_without_command=True,
        description="Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)",
    )
    @kumiho_check("owner")
    async def kayit_group(self, ctx: commands.Context) -> None:
        """Records group entry point: list sub-commands.

        **Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`"""
        await ctx.defer(ephemeral=True)
        await ctx.send(embed=standard_embed(
            "Kayit Komutlari",
            "Bir alt komut secin: `liste` (mod kayitlari), `uyarilar`, `uyari-sil`.",
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_footer("kayit"),
            fields=[("Alt Komutlar", "`/kayit liste` · `/kayit uyarilar` · `/kayit uyari-sil`", False)],
        ), ephemeral=True)

    @kayit_group.command(
        name="uyarilar",
        aliases=["warns", "warnlist"],
        description="Bir üyenin uyarı kayıtlarını listeler",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        user="Uyarıları listelenecek üye (boş bırakılırsa seçim paneli açılır)",
    )
    async def warns(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
    ) -> None:
        """List a member's warnings.

**Usage:** `{prefix}kayit uyarilar [@üye]` • `/kayit uyarilar user:@üye`
Legacy prefix `f.warns` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            await ctx.send(
                embed=usage_embed(
                    "/kayit uyarilar user:@üye",
                    description="Kimin uyarılarını görmek istediğinizi seçin: aşağıdaki listeden bir üye seçin.",
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("warns", self, owner_id=ctx.author.id),
                ephemeral=True,
            )
            return
        await ctx.send(embed=await self._warns_embed(ctx.guild, user))

    @kayit_group.command(
        name="uyari-sil",
        aliases=["clearwarn"],
        description="Tek bir uyarı kaydını sistemden siler",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        warn_id="Silinecek uyarının numarası (`/kayit uyarilar` çıktısındaki #ID)",
    )
    async def clearwarn(self, ctx: commands.Context, warn_id: int) -> None:
        """Delete a warning record.

**Usage:** `{prefix}kayit uyari-sil <uyarı_id>` • `/kayit uyari-sil warn_id:12`
Legacy prefix `f.clearwarn` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        row = await self.bot.db.fetchone(
            "SELECT user_id, mod_id, reason FROM warns WHERE warn_id=? AND guild_id=?",
            warn_id, str(ctx.guild.id),
        )

        if not row:
            return await ctx.send(embed=error_embed(
                "❌ Bulunamadı",
                f"`#{warn_id}` numaralı uyarı bu sunucuda yok.",
                thumbnail_url=thumb,
                footer=_footer("kayit uyari-sil"),
            ))

        if not self._is_confirmed(ctx):
            def _gate_val(key, default="Bilinmiyor"):
                try:
                    return row[key] or default
                except Exception:
                    return default

            await self._send_command_confirm(
                ctx, "clearwarn", {"warn_id": warn_id},
                f"`#{warn_id}` numaralı uyarı silinecek",
                preview=(f"Uyarı sahibi: <@{_gate_val('user_id')}> • "
                         f"Veren yetkili: <@{_gate_val('mod_id')}> • "
                         f"Sebep: {_gate_val('reason')}"),
                irreversible=False)
            return

        # Geri Al icin satirin kopyasini sakla (alan yoksa guvenle atla).
        def _row_val(key, default=None):
            try:
                return row[key]
            except Exception:
                return default

        warn_snapshot = {
            "guild_id": str(ctx.guild.id),
            "user_id": str(_row_val("user_id")),
            "mod_id": str(_row_val("mod_id", ctx.author.id)),
            "reason": (_row_val("reason") or "Belirtilmedi")[:1000],
        }

        await self.bot.db.execute(
            "DELETE FROM warns WHERE warn_id=?", warn_id
        )
        if hasattr(self.bot, "db"):
            await self.bot.db.log_db_event(ctx.guild.id, "warn_remove", "warn_remove_on", None, f"Uyarı Silindi (ID: {warn_id})\nYetkili: <@{ctx.author.id}>", None, ctx.author)
        await self._log(ctx, "CLEARWARN", int(row["user_id"]), f"warn#{warn_id}")

        async def _undo_clearwarn(interaction):
            undo_ctx = await self._panel_ctx(interaction)
            await undo_ctx.bot.db.execute(
                "INSERT INTO warns (guild_id, user_id, mod_id, reason) VALUES (?, ?, ?, ?)",
                warn_snapshot["guild_id"], warn_snapshot["user_id"],
                warn_snapshot["mod_id"], warn_snapshot["reason"],
            )
            await self._log(undo_ctx, "WARN-RESTORE", int(warn_snapshot["user_id"]),
                            f"#{warn_id} numarali uyari Geri Al ile yazildi")
            return (f"`#{warn_id}` numaralı uyarı geri yazıldı "
                    "(yeni kaydın ID'si farklı olabilir).")

        embed = success_embed(
            "✅ Uyarı Silindi",
            f"`#{warn_id}` numaralı uyarı kaldırıldı.\n"
            "Yanlışlık olduysa aşağıdaki **Geri Al** ile uyarıyı geri yazabilirsiniz.",
            thumbnail_url=thumb,
            footer=_footer("kayit uyari-sil"),
            fields=[("Uyarı ID", f"`#{warn_id}`", True), ("Yetkili", ctx.author.mention, True)],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_clearwarn, cmd_name="clearwarn",
            summary=f"`#{warn_id}` numaralı uyarı geri yazıldı"))

    # ==================================================================
    # Voice commands (slash group /ses; legacy prefix shims after vmove)
    # ==================================================================

    @commands.hybrid_group(
        name="ses",
        invoke_without_command=True,
        description="Ses kanali komutlarini yonetir (mute, deafen, move vb.)",
    )
    @kumiho_check("owner")
    async def ses_group(self, ctx: commands.Context) -> None:
        """Voice group entry point: list sub-commands.

        **Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
        • `/ses mute user:@üye reason:sebep`"""
        await ctx.defer(ephemeral=True)
        await ctx.send(embed=standard_embed(
            "Ses Komutlari",
            "Bir alt komut secin: `mute`, `unmute`, `deafen`, `undeafen`, `disconnect`, `move`.",
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_footer("ses"),
            fields=[("Alt Komutlar", "`/ses mute` · `/ses unmute` · `/ses deafen` · `/ses undeafen` · `/ses disconnect` · `/ses move`", False)],
        ), ephemeral=True)

    @ses_group.command(
        name="mute",
        aliases=["vmute"],
        description="Bir üyeyi ses kanalında susturur",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    @app_commands.describe(
        user="Ses kanalında susturulacak üye",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def vmute(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Mute a member in a voice channel.

**Usage:** `{prefix}ses mute <@üye> [sebep]` • `/ses mute user:@üye reason:sebep`
Legacy prefix `f.vmute` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ses mute"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                "❌ Ses Kanalında Değil",
                "Kullanıcı bir ses kanalında yok.",
                thumbnail_url=thumb,
                footer=_footer("ses mute"),
            ))
        await user.edit(mute=True, reason=reason)
        await self._log(ctx, "VOICE_MUTE", user.id, reason)
        await ctx.send(embed=standard_embed(
            "🔇 Ses Susturuldu",
            f"{user.mention} ses kanalında susturuldu.\n**Sebep:** {reason}",
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("ses mute"),
            fields=[("Hedef Üye", f"{user} (`{user.id}`)", True), ("Yetkili", ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="unmute",
        aliases=["vunmute"],
        description="Bir üyenin ses kanalı susturmasını kaldırır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    @app_commands.describe(
        user="Ses susturması kaldırılacak üye",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def vunmute(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Unmute a member in a voice channel.

**Usage:** `{prefix}ses unmute <@üye> [sebep]` • `/ses unmute user:@üye reason:sebep`
Legacy prefix `f.vunmute` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ses unmute"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                "❌ Ses Kanalında Değil",
                "Kullanıcı bir ses kanalında yok.",
                thumbnail_url=thumb,
                footer=_footer("ses unmute"),
            ))
        await user.edit(mute=False, reason=reason)
        await self._log(ctx, "VOICE_UNMUTE", user.id, reason)
        await ctx.send(embed=success_embed(
            "🔊 Ses Açıldı",
            f"{user.mention} ses susturması kaldırıldı.\n**Sebep:** {reason}",
            thumbnail_url=thumb,
            footer=_footer("ses unmute"),
            fields=[("Hedef Üye", f"{user} (`{user.id}`)", True), ("Yetkili", ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="deafen",
        aliases=["vdeafen"],
        description="Bir üyeyi ses kanalında sağırlaştırır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    @app_commands.describe(
        user="Sağırlaştırılacak üye",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def vdeafen(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Deafen a member in a voice channel.

**Usage:** `{prefix}ses deafen <@üye> [sebep]` • `/ses deafen user:@üye reason:sebep`
Legacy prefix `f.vdeafen` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ses deafen"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                "❌ Ses Kanalında Değil",
                "Kullanıcı bir ses kanalında yok.",
                thumbnail_url=thumb,
                footer=_footer("ses deafen"),
            ))
        await user.edit(deafen=True, reason=reason)
        await self._log(ctx, "VOICE_DEAFEN", user.id, reason)
        await ctx.send(embed=standard_embed(
            "🔕 Sağırlaştırıldı",
            f"{user.mention} ses kanalında sağırlaştırıldı.\n**Sebep:** {reason}",
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("ses deafen"),
            fields=[("Hedef Üye", f"{user} (`{user.id}`)", True), ("Yetkili", ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="undeafen",
        aliases=["vundeafen"],
        description="Bir üyenin ses kanalı sağırlaştırmasını kaldırır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    @app_commands.describe(
        user="Sağırlaştırması kaldırılacak üye",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def vundeafen(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Undeafen a member in a voice channel.

**Usage:** `{prefix}ses undeafen <@üye> [sebep]` • `/ses undeafen user:@üye reason:sebep`
Legacy prefix `f.vundeafen` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ses undeafen"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                "❌ Ses Kanalında Değil",
                "Kullanıcı bir ses kanalında yok.",
                thumbnail_url=thumb,
                footer=_footer("ses undeafen"),
            ))
        await user.edit(deafen=False, reason=reason)
        await self._log(ctx, "VOICE_UNDEAFEN", user.id, reason)
        await ctx.send(embed=success_embed(
            "🔔 Sağırlaştırma Kaldırıldı",
            f"{user.mention} artık sesi duyabilir.\n**Sebep:** {reason}",
            thumbnail_url=thumb,
            footer=_footer("ses undeafen"),
            fields=[("Hedef Üye", f"{user} (`{user.id}`)", True), ("Yetkili", ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="disconnect",
        aliases=["vdisconnect"],
        description="Bir üyeyi bulunduğu ses kanalından çıkarır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    @app_commands.describe(
        user="Ses kanalından çıkarılacak üye",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def vdisconnect(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Disconnect a member from their voice channel.

**Usage:** `{prefix}ses disconnect <@üye> [sebep]` • `/ses disconnect user:@üye reason:sebep`
Legacy prefix `f.vdisconnect` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ses disconnect"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice or not user.voice.channel:
            return await ctx.send(embed=error_embed(
                "❌ Ses Kanalında Değil",
                "Kullanıcı bir ses kanalında yok.",
                thumbnail_url=thumb,
                footer=_footer("ses disconnect"),
            ))
        if not user.voice.channel.permissions_for(ctx.author).move_members:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Hatası",
                "Kullanıcının bulunduğu ses kanalında üyeleri taşıma yetkiniz yok.",
                thumbnail_url=thumb,
                footer=_footer("ses disconnect"),
            ))
        await user.move_to(None, reason=reason)
        await self._log(ctx, "VOICE_DISCONNECT", user.id, reason)
        await ctx.send(embed=success_embed(
            "🚪 Ses Kanalından Atıldı",
            f"{user.mention} ses kanalından çıkarıldı.\n**Sebep:** {reason}",
            thumbnail_url=thumb,
            footer=_footer("ses disconnect"),
            fields=[("Hedef Üye", f"{user} (`{user.id}`)", True), ("Yetkili", ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="move",
        aliases=["vmove"],
        description="Bir üyeyi başka bir ses kanalına taşır",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    @app_commands.describe(
        user="Taşınacak üye",
        channel="Hedef ses kanalı",
        reason="İşlem gerekçesi; denetim kaydına yazılır",
    )
    async def vmove(
        self,
        ctx: commands.Context,
        user: discord.Member,
        channel: discord.VoiceChannel,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Move a member to another voice channel.

**Usage:** `{prefix}ses move <@üye> <#ses-kanalı> [sebep]` • `/ses move user:@üye channel:ses reason:sebep`
Legacy prefix `f.vmove` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                "❌ İşlem Başarısız",
                "Kendinize veya bota işlem yapamazsınız.",
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice or not user.voice.channel:
            return await ctx.send(embed=error_embed(
                "❌ Ses Kanalında Değil",
                "Kullanıcı bir ses kanalında yok.",
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        if not user.voice.channel.permissions_for(ctx.author).move_members:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Hatası",
                "Kullanıcının bulunduğu ses kanalında üyeleri taşıma yetkiniz yok.",
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        if not channel.permissions_for(ctx.author).connect:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Hatası",
                "Hedef ses kanalına bağlanma yetkiniz yok.",
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        await user.move_to(channel, reason=reason)
        await self._log(ctx, "VOICE_MOVE", user.id, f"→ #{channel.name} | {reason}")
        await ctx.send(embed=success_embed(
            "📢 Kullanıcı Taşındı",
            f"{user.mention} → {channel.mention}\n**Sebep:** {reason}",
            thumbnail_url=thumb,
            footer=_footer("ses move"),
            fields=[
                ("Hedef Üye", f"{user} (`{user.id}`)", True),
                ("Yeni Kanal", channel.mention, True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))


    # Legacy prefix-only shims for voice commands (no slash slot).
    @commands.command(name="vmute", description="Bir üyeyi ses kanalında susturur (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    async def vmute_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi") -> None:
        """Legacy prefix alias for `/ses mute` (same leaf body)."""
        await self.vmute(ctx, user, reason=reason)

    @commands.command(name="vunmute", description="Bir üyenin ses kanalı susturmasını kaldırır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    async def vunmute_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi") -> None:
        """Legacy prefix alias for `/ses unmute` (same leaf body)."""
        await self.vunmute(ctx, user, reason=reason)

    @commands.command(name="vdeafen", description="Bir üyeyi ses kanalında sağırlaştırır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    async def vdeafen_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi") -> None:
        """Legacy prefix alias for `/ses deafen` (same leaf body)."""
        await self.vdeafen(ctx, user, reason=reason)

    @commands.command(name="vundeafen", description="Bir üyenin ses kanalı sağırlaştırmasını kaldırır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    async def vundeafen_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi") -> None:
        """Legacy prefix alias for `/ses undeafen` (same leaf body)."""
        await self.vundeafen(ctx, user, reason=reason)

    @commands.command(name="vdisconnect", description="Bir üyeyi bulunduğu ses kanalından çıkarır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    async def vdisconnect_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi") -> None:
        """Legacy prefix alias for `/ses disconnect` (same leaf body)."""
        await self.vdisconnect(ctx, user, reason=reason)

    @commands.command(name="vmove", description="Bir üyeyi başka bir ses kanalına taşır (eski prefix yolu)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    async def vmove_prefix(self, ctx: commands.Context, user: discord.Member, channel: discord.VoiceChannel, *, reason: str = "Belirtilmedi") -> None:
        """Legacy prefix alias for `/ses move` (same leaf body)."""
        await self.vmove(ctx, user, channel, reason=reason)

    # ==================================================================
    # Channel commands (slash group /kanal; legacy prefix shims below)
    # ==================================================================

    @kanal_group.command(
        name="olustur",
        aliases=["create_channel"],
        description="Sunucuda yeni bir metin kanalı oluşturur",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        channel_name="Oluşturulacak metin kanalının adı",
    )
    async def create_channel(self, ctx: commands.Context, *, channel_name: str) -> None:
        """Create a new text channel in the server.

**Usage:** `{prefix}kanal olustur <kanal-adı>` • `/kanal olustur channel_name:duyurular`
Legacy prefix `f.create_channel` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        channel = await ctx.guild.create_text_channel(name=channel_name)
        await self._log(ctx, "CREATE_CHANNEL", channel.id, channel_name)
        await ctx.send(embed=success_embed(
            "✅ Kanal Oluşturuldu",
            f"{channel.mention} başarıyla oluşturuldu.",
            thumbnail_url=thumb,
            footer=_footer("kanal olustur"),
            fields=[("Kanal", channel.mention, True), ("Yetkili", ctx.author.mention, True)],
        ))

    @kanal_group.command(
        name="sil",
        aliases=["delete_channel"],
        description="Belirtilen metin kanalını kalıcı olarak siler",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        channel="Silinecek metin kanalı",
    )
    async def delete_channel(
        self, ctx: commands.Context, channel: discord.TextChannel
    ) -> None:
        """Delete a text channel.

**Usage:** `{prefix}kanal sil <#kanal>` • `/kanal sil channel:#kanal`
Legacy prefix `f.delete_channel` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if not channel.permissions_for(ctx.author).manage_channels:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Hatası",
                "Bu kanalı silme yetkiniz yok.",
                thumbnail_url=thumb,
                footer=_footer("kanal sil"),
            ))
        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "delete_channel", {"channel": channel},
                f"`#{channel.name}` kanalı silinecek",
                preview="Kanaldaki tüm mesajlar kalıcı olarak silinir.",
                irreversible=True)
            return

        channel_id = channel.id
        channel_name = channel.name
        embed = success_embed(
            "🗑️ Kanal Silindi",
            f"`#{channel_name}` kanalı silindi.\n⚠️ Kanal ve mesajları geri getirilemez.",
            thumbnail_url=thumb,
            footer=_footer("kanal sil"),
            fields=[("Kanal", f"`#{channel_name}`", True), ("Yetkili", ctx.author.mention, True)],
        )
        # Reply BEFORE deleting the channel (no followup possible afterwards).
        if getattr(ctx.channel, "id", None) == channel_id:
            await ctx.send(embed=embed, ephemeral=True)
            await channel.delete()
        else:
            await channel.delete()
            await ctx.send(embed=embed, ephemeral=True)
        await self._log(ctx, "DELETE_CHANNEL", channel_id, channel_name)

    @kanal_group.command(
        name="nuke",
        description="Kanalı klonlayıp eski kanalı silerek sıfırlar",
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        channel="Sıfırlanacak kanal (boş bırakılırsa bu kanal)",
    )
    async def nuke(
        self, ctx: commands.Context, channel: typing.Optional[discord.TextChannel] = None
    ) -> None:
        """Reset a channel (clone + delete the old channel).

**Usage:** `{prefix}kanal nuke [#kanal]` • `/kanal nuke channel:#kanal`
Legacy prefix `f.nuke` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        target_channel = channel or ctx.channel
        if not target_channel.permissions_for(ctx.author).manage_channels:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Hatası",
                "Bu kanalı sıfırlama (nuke) yetkiniz yok.",
                thumbnail_url=thumb,
                footer=_footer("kanal nuke"),
            ))
        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "nuke", {"channel": target_channel},
                f"{target_channel.mention} kanalı sıfırlanacak (nuke)",
                preview=("Kanal klonlanacak, eski kanal ve içindeki tüm mesajlar "
                         "silinecek; yeni kanal aynı isim/izinlerle açılacak."),
                irreversible=True)
            return

        pos = target_channel.position

        new_channel = await target_channel.clone(reason=f"Nuke by {ctx.author}")
        # Send the interaction reply BEFORE deleting the old channel.
        await ctx.send(embed=success_embed(
            "☢️ Kanal Sıfırlandı",
            f"Kanal **{ctx.author}** tarafından nukelendi; yeni kanal: {new_channel.mention}\n"
            "⚠️ Eski kanaldaki mesajlar geri getirilemez.",
            thumbnail_url=thumb,
            footer=_footer("kanal nuke"),
            fields=[
                ("Eski Kanal", f"`#{target_channel.name}`", True),
                ("Yeni Kanal", new_channel.mention, True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ), ephemeral=True)
        await target_channel.delete(reason=f"Nuke by {ctx.author}")
        await new_channel.edit(position=pos)

        announcement = standard_embed(
            "☢️ Kanal Sıfırlandı",
            f"Kanal **{ctx.author}** tarafından nukelendi.",
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("kanal nuke"),
        )
        await new_channel.send(embed=announcement)
        await self._log(ctx, "NUKE", new_channel.id, f"Kanal sıfırlandı: {new_channel.name}")


    # Legacy prefix-only shims for record commands (no slash slot).
    @commands.command(name="warns", aliases=["warnlist"], description="Bir üyenin uyarı kayıtlarını listeler (eski prefix yolu)")
    @kumiho_check("owner")
    async def warns_prefix(self, ctx: commands.Context, user: typing.Optional[discord.Member] = None) -> None:
        """Legacy prefix alias for `/kayit uyarilar` (same leaf body)."""
        await self.warns(ctx, user)

    @commands.command(name="clearwarn", description="Tek bir uyarı kaydını sistemden siler (eski prefix yolu)")
    @kumiho_check("owner")
    async def clearwarn_prefix(self, ctx: commands.Context, warn_id: int) -> None:
        """Legacy prefix alias for `/kayit uyari-sil` (same leaf body)."""
        await self.clearwarn(ctx, warn_id)

    # ==================================================================
    # Mod log history (slash group /kayit, sub-command liste)
    # ==================================================================

    @kayit_group.command(
        name="liste",
        aliases=["modlogs", "history", "modlog"],
        description="Sunucunun moderasyon işlem geçmişini listeler",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        user="Yalnızca bu üyeye ait kayıtları göster",
        limit="Gösterilecek kayıt sayısı (en fazla 25)",
    )
    async def modlogs(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        limit: int = 10,
    ) -> None:
        """Show the server's moderation action history.

**Usage:** `{prefix}kayit liste [@üye] [limit]` • `/kayit liste user:@üye limit:10`
Legacy prefix `f.modlogs` (aliases `f.modlog`, `f.history`) kept via shim below."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        rows = await self.bot.db.fetch_admin_events(
            guild_id=ctx.guild.id,
            target_id=user.id if user else None,
            limit=min(limit, 25),
        )

        if not rows:
            return await ctx.send(embed=standard_embed(
                "📜 Mod Log",
                "Hiçbir kayıt bulunamadı.",
                COLOR_NEUTRAL,
                thumbnail_url=thumb,
                footer=_footer("kayit liste"),
            ))

        title = f"📜 Mod Log{f' — {user.display_name}' if user else ''}"
        description = ""
        for row in rows:
            admin = ctx.guild.get_member(int(row["admin_id"])) or f"<@{row['admin_id']}>"
            description += (
                f"**{row['action_type']}** • {row['timestamp'][:16]}\n"
                f"› Yetkili: {admin} • Hedef: <@{row['target_id']}>\n"
                f"› Sebep: {row['reason']}\n\n"
            )

        embed = standard_embed(
            title,
            description.strip(),
            COLOR_INFO,
            thumbnail_url=thumb,
            footer=f"{_footer('kayit liste')} • {len(rows)} kayıt",
        )
        await ctx.send(embed=embed)


    @commands.command(name="modlogs", aliases=["history", "modlog"], description="Sunucunun moderasyon işlem geçmişini listeler (eski prefix yolu)")
    @kumiho_check("owner")
    async def modlogs_prefix(self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, limit: int = 10) -> None:
        """Legacy prefix alias for `/kayit liste` (same leaf body)."""
        await self.modlogs(ctx, user, limit)

    # ==================================================================
    # Panel
    # ==================================================================

    @commands.hybrid_command(
        name="modpanel",
        aliases=["mod_panel"],
        description="Butonlu moderatör kontrol panelini açar",
    )
    @kumiho_check("owner")
    async def modpanel(self, ctx: commands.Context) -> None:
        """Moderatör kontrol panelini açar.

**Kullanım:** `{prefix}modpanel` • `/modpanel`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        embed = standard_embed(
            "🛡️ Moderatör Kontrol Paneli",
            "Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. "
            "Yıkıcı işlemler onay aşamasından geçer.",
            COLOR_INFO,
            thumbnail_url=thumb,
            footer=_footer("modpanel"),
            fields=[
                ("Üye İşlemleri", "Kick • Ban • Softban • Mute/Unmute • Unban", False),
                ("Kanal İşlemleri", "Purge • Nuke • Lock/Unlock • Slowmode", False),
            ],
        )
        await ctx.send(
            embed=embed,
            view=ModPanelView(self, owner_id=ctx.author.id),
            ephemeral=True,
        )

def parse_timeout_duration(time_str: str) -> int:
    """Parses w-d-h-m string to total minutes."""
    if not time_str:
        return 0
    time_str = time_str.lower().strip()
    pattern = r'(?:(\d+)w)?\s*(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?'
    match = re.match(pattern, time_str)
    if not match:
        return 0
    w, d, h, m = match.groups()
    total_minutes = 0
    if w: total_minutes += int(w) * 7 * 24 * 60
    if d: total_minutes += int(d) * 24 * 60
    if h: total_minutes += int(h) * 60
    if m: total_minutes += int(m)
    return total_minutes

def parse_purge_amount(value: str) -> typing.Optional[int]:
    """'25' -> 25; gecersiz/aralik disi (1-500) -> None."""
    try:
        amt = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return amt if 1 <= amt <= 500 else None


# Discord toplu silme siniri: 14 gunden eski mesajlar tek tek silinir,
# sabitlenmis (pinned) mesajlar toplu silme disinda kalabilir.
PURGE_OLD_THRESHOLD = timedelta(days=14)


def purge_preview_counts(messages, now=None) -> dict:
    """Mesaj listesini onizleme sayilarina indirger (saf fonksiyon, test edilebilir).

    Dondurur: {"found": toplam, "pinned": sabitlenen, "older_than_14d": eski}
    """
    now = now or discord.utils.utcnow()
    found = pinned = older = 0
    for msg in messages or []:
        found += 1
        if getattr(msg, "pinned", False):
            pinned += 1
        created = getattr(msg, "created_at", None)
        if created is not None and now - created >= PURGE_OLD_THRESHOLD:
            older += 1
    return {"found": found, "pinned": pinned, "older_than_14d": older}


def format_purge_preview(amount: int, counts: typing.Optional[dict]) -> str:
    """Kullaniciya onay oncesi gosterilecek purge onizleme metni (Turkce)."""
    if not counts:
        return (
            f"Silinmesi istenen mesaj: en fazla **{amount}**. "
            "(Kanal gecmisi onizleme icin okunamadi; kesin sayi silme sonrasi ozette verilir.)"
        )
    lines = [
        f"Son **{amount}** mesajda **{counts['found']}** mesaj bulundu.",
    ]
    if counts["older_than_14d"]:
        lines.append(
            f"Bunlarin **{counts['older_than_14d']}** tanesi 14 gunden eski "
            "(tek tek silinir, biraz daha yavas olabilir)."
        )
    if counts["pinned"]:
        lines.append(
            f"**{counts['pinned']}** sabitlenmis mesaj var; "
            "sabitlenmis mesajlar toplu silme disinda kalabilir."
        )
    if counts["found"] < amount:
        lines.append("Kanalda daha fazla mesaj yok; gercekte bulunanlar silinecek.")
    return "\n".join(lines)


async def channel_purge_preview(channel, amount: int) -> typing.Optional[dict]:
    """Kanalin son `amount` mesajini okuyup onizleme sayimlarini dondurur.

    Kanal `history()` sunmuyorsa veya okuma basarisizsa None doner;
    cagiran `format_purge_preview(amount, None)` ile yedek metni kullanir.
    Onizleme basarisizligi onay akisini engellemez (fail-open degil,
    sayim yokken de kullanici sayiyi onayda gorur).
    """
    history = getattr(channel, "history", None)
    if not callable(history):
        return None
    try:
        messages = []
        async for msg in channel.history(limit=amount):
            messages.append(msg)
            if len(messages) >= amount:
                break
        return purge_preview_counts(messages)
    except Exception:
        log.warning("Purge onizlemesi okunamadi (kanal=%s)", getattr(channel, "id", "?"), exc_info=True)
        return None


def _confirm_embed_text(summary, preview: typing.Optional[str] = None,
                        irreversible: typing.Optional[bool] = None) -> str:
    """Onay embed'i aciklama metni (panel ve dogrudan komut ortak yolu)."""
    parts = [f"**{summary}**"]
    if preview:
        parts.append(preview)
    if irreversible is True:
        parts.append("⚠️ Bu işlem **geri alınamaz**. Emin değilseniz Vazgeç'e basın.")
    elif irreversible is False:
        parts.append("Onaylarsanız işlem sonrası **Geri Al** seçeneği sunulacak.")
    else:
        parts.append("Bu işlem geri alınamayabilir. Onaylıyor musunuz?")
    return "\n\n".join(parts)


async def _show_confirm(interaction, moderation_cog, action, payload, summary,
                        preview: typing.Optional[str] = None,
                        irreversible: typing.Optional[bool] = None):
    """Onay gorunumunu gosterir; cagiran onceden defer() yapmis olmali.

    `preview`: onay oncesi ozet satirlari (orn. purge sayimlari).
    `irreversible`: True ise ozete acik "geri alinamaz" uyarisi eklenir;
    False ise geri-alinabilirlik belirtilir; None ise genel uyarı kalır.
    """
    embed = standard_embed(
        "⚠️ İşlem Onayı",
        _confirm_embed_text(summary, preview, irreversible),
        COLOR_WARNING,
        footer=_footer("modpanel"),
    )
    view = ModConfirmView(moderation_cog, owner_id=interaction.user.id,
                          action=action, payload=payload, summary=summary)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    return view


class ModConfirmView(discord.ui.View):
    """Yikici mod islemleri icin tek onay gorunumu (purge/kick/ban/...).

    Onaylanmadan hicbir yikici islem calismaz; sahibi disindaki kullanici
    butonlari kullanamaz ve yetki onay aninda yeniden degerlendirilir.
    """

    def __init__(self, moderation_cog, owner_id=None, action="", payload=None, summary="", cmd_name=None):
        super().__init__(timeout=120)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id
        self.action = action
        self.payload = payload or {}
        self.summary = summary
        # Dogrudan komuttan acilan onaylarda komuta ozgu yeniden yetki denetimi;
        # panelden acilanlarda None kalir ve _can_use_panel kullanilir.
        self.cmd_name = cmd_name
        self.done = False

    async def _reauthorized(self, interaction) -> bool:
        if self.cmd_name:
            return await self.moderation_cog._reauthorize(interaction, self.cmd_name)
        return await self.moderation_cog._can_use_panel(interaction)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: owner_id verilmemis view fail-open olamaz; cagri sitelerinin
        # tamami owner gonderiyor, varsayilan kapali olmali.
        return interaction.user.id == self.owner_id

    async def _execute(self, ctx):
        cog = self.moderation_cog
        a, pl = self.action, self.payload
        if a == "purge":
            await cog.purge(ctx, pl["amount"])
        elif a == "kick":
            await cog.kick(ctx, pl["member"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "ban":
            await cog.ban(ctx, pl["member"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "softban":
            await cog.softban(ctx, pl["member"], days=pl.get("days", 7), reason=pl.get("reason", "Belirtilmedi"))
        elif a == "timeout":
            await cog.timeout(ctx, pl["member"], pl["minutes"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "untimeout":
            await cog.untimeout(ctx, pl["member"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "unban":
            await cog.unban(ctx, pl["user_id"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "nuke":
            await cog.nuke(ctx, pl["channel"])
        elif a == "delete_channel":
            await cog.delete_channel(ctx, pl["channel"])
        elif a == "clearwarn":
            await cog.clearwarn(ctx, pl["warn_id"])
        else:
            raise ValueError(f"Bilinmeyen onay aksiyonu: {a!r}")

    @discord.ui.button(label="✅ Onayla", style=discord.ButtonStyle.success, emoji="✅")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu onayı yalnızca işlemi başlatan kişi kullanabilir.", ephemeral=True)
        if self.done:
            return await interaction.followup.send("ℹ️ Bu işlem için onay zaten kullanıldı.", ephemeral=True)
        if not await self._reauthorized(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        ctx = await self.moderation_cog._panel_ctx(interaction)
        # Komut metodu onay kapisindan gecmis sayilsin (cift onay yok).
        ctx._kumiho_confirmed = True
        try:
            await self._execute(ctx)
        except Exception:
            log.exception("ModPanel onayli islem basarisiz: %s", self.action)
            # UX-I: ham hata metni kullaniciya gitmez (UX-B kurali); detay logda.
            return await interaction.followup.send("❌ İşlem uygulanamadı. Durumu kontrol edip gerekirse manuel düzeltin.", ephemeral=True)
        await interaction.followup.send(f"✅ İşlem uygulandı: {self.summary}", ephemeral=True)

    @discord.ui.button(label="❌ Vazgeç", style=discord.ButtonStyle.secondary, emoji="❌")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu onayı yalnızca işlemi başlatan kişi kullanabilir.", ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        await interaction.followup.send(f"↩️ İşlem iptal edildi: {self.summary}", ephemeral=True)


class ModUndoView(discord.ui.View):
    """Islem sonrasi tek kullanimlik "Geri Al" gorunumu.

    `on_undo(interaction)` geri alma islemini yapar ve sonuc metnini doner.
    Sahibi disindaki kullanici butonu kullanamaz; yetki geri alma aninda
    yeniden degerlendirilir (panel deseniyle ayni). Geri alma basarisiz
    olursa kullaniciya acikca "manuel duzeltmeniz gerekebilir" denir —
    sessizce yutulmaz.
    """

    def __init__(self, moderation_cog, owner_id=None, on_undo=None, summary="", timeout=180, cmd_name=None):
        super().__init__(timeout=timeout)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id
        self.on_undo = on_undo
        self.summary = summary
        self.cmd_name = cmd_name
        self.done = False

    async def _reauthorized(self, interaction) -> bool:
        if self.cmd_name:
            return await self.moderation_cog._reauthorize(interaction, self.cmd_name)
        return await self.moderation_cog._can_use_panel(interaction)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: owner_id verilmemis view fail-open olamaz; cagri sitelerinin
        # tamami owner gonderiyor, varsayilan kapali olmali.
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="↩️ Geri Al", style=discord.ButtonStyle.primary, emoji="↩️")
    async def btn_undo(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu geri almayı yalnızca işlemi yapan kişi kullanabilir.", ephemeral=True)
        if self.done:
            return await interaction.followup.send("ℹ️ Bu geri alma zaten kullanıldı.", ephemeral=True)
        if not await self._reauthorized(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        if self.on_undo is None:
            return await interaction.followup.send("ℹ️ Bu işlem için geri alma tanımlı değil.", ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        try:
            result = await self.on_undo(interaction)
        except Exception:
            log.exception("ModPanel geri alma basarisiz: %s", self.summary)
            # UX-I: ham hata metni kullaniciya gitmez (UX-B kurali); detay logda.
            return await interaction.followup.send(
                "❌ Geri alma uygulanamadı.\nDurumu manuel düzeltmeniz gerekebilir.", ephemeral=True)
        await interaction.followup.send(f"↩️ Geri alındı: {result or self.summary}", ephemeral=True)

    @discord.ui.button(label="Kapat", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def btn_dismiss(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu görünümü yalnızca işlemi yapan kişi kullanabilir.", ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        await interaction.followup.send("ℹ️ Geri alma kapatıldı; işlem aynen kaldı.", ephemeral=True)


class ReasonModal(discord.ui.Modal, title='İşlem Sebebi'):
    reason = discord.ui.TextInput(
        label='Sebep',
        style=discord.TextStyle.paragraph,
        placeholder='Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)',
        required=False,
        max_length=300
    )

    def __init__(self, action: str, member: discord.Member, moderation_cog):
        super().__init__()
        self.action = action
        self.member = member
        self.moderation_cog = moderation_cog
        self.title = f"{action.capitalize()} - {member.display_name}"

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        reason_val = self.reason.value or "Belirtilmedi"
        if self.action not in ("kick", "ban", "softban"):
            return await interaction.followup.send("❌ Geçersiz işlem.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        summary = f"{self.member.mention} için `{self.action}` işlemi (Sebep: {reason_val})"
        await _show_confirm(interaction, self.moderation_cog, self.action,
                            {"member": self.member, "reason": reason_val}, summary,
                            irreversible=(self.action != "ban"))


class TimeoutModal(discord.ui.Modal, title='Susturma (Mute)'):
    duration = discord.ui.TextInput(
        label='Süre (w-d-h-m)',
        style=discord.TextStyle.short,
        placeholder='Örn: 1d 2h 30m',
        required=True,
        max_length=50
    )
    reason = discord.ui.TextInput(
        label='Sebep',
        style=discord.TextStyle.paragraph,
        placeholder='Neden susturuyorsunuz? (İsteğe bağlı)',
        required=False,
        max_length=300
    )

    def __init__(self, member: discord.Member, moderation_cog):
        super().__init__()
        self.member = member
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        reason_val = self.reason.value or "Belirtilmedi"
        minutes = parse_timeout_duration(self.duration.value)
        if minutes <= 0:
            return await interaction.followup.send("❌ Geçersiz süre formatı! Lütfen '1d 2h' gibi bir format kullanın.", ephemeral=True)
        if minutes > 40320:
            return await interaction.followup.send("❌ Maksimum 28 gün (40320 dakika) susturabilirsiniz.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        summary = f"{self.member.mention} {minutes} dakika susturulacak (Sebep: {reason_val})"
        await _show_confirm(interaction, self.moderation_cog, "timeout",
                            {"member": self.member, "minutes": minutes, "reason": reason_val}, summary,
                            irreversible=False)


class PurgeModal(discord.ui.Modal, title='Mesajları Temizle'):
    amount = discord.ui.TextInput(
        label='Silinecek Mesaj Sayısı',
        style=discord.TextStyle.short,
        placeholder='1-500 arası bir sayı',
        required=True,
        max_length=4
    )

    def __init__(self, moderation_cog):
        super().__init__()
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        amt = parse_purge_amount(self.amount.value)
        if amt is None:
            return await interaction.followup.send("❌ Lütfen 1-500 arasında geçerli bir sayı girin.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        channel = interaction.channel
        ch_name = getattr(channel, "mention", None) or getattr(channel, "name", "bu kanal")
        summary = f"{ch_name} kanalından {amt} mesaj toplu silinecek"
        preview = format_purge_preview(amt, await channel_purge_preview(channel, amt))
        await _show_confirm(interaction, self.moderation_cog, "purge", {"amount": amt}, summary,
                            preview=preview, irreversible=True)


class UnbanModal(discord.ui.Modal, title='Ban Kaldır (Unban)'):
    user_id_input = discord.ui.TextInput(
        label='Kullanıcı ID',
        style=discord.TextStyle.short,
        placeholder='Banı kaldırılacak kullanıcının IDsi',
        required=True,
        max_length=20
    )
    reason = discord.ui.TextInput(
        label='Sebep',
        style=discord.TextStyle.paragraph,
        placeholder='Neden banı kaldırıyorsunuz? (İsteğe bağlı)',
        required=False,
        max_length=300
    )

    def __init__(self, moderation_cog):
        super().__init__()
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        raw = (self.user_id_input.value or "").strip()
        if not raw.isdigit():
            return await interaction.followup.send("❌ Geçerli bir kullanıcı ID girin (sadece rakam).", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        reason_val = self.reason.value or "Belirtilmedi"
        user_id = int(raw)
        summary = f"<@{user_id}> kullanıcısının banı kaldırılacak (Sebep: {reason_val})"
        await _show_confirm(interaction, self.moderation_cog, "unban",
                            {"user_id": user_id, "reason": reason_val}, summary)


class SlowmodeModal(discord.ui.Modal, title='Kanal Yavaş Modu'):
    seconds = discord.ui.TextInput(
        label='Bekleme Süresi (Saniye veya "off")',
        style=discord.TextStyle.short,
        placeholder='Örn: 5, 10, 60 veya off',
        required=True,
        max_length=10
    )

    def __init__(self, moderation_cog):
        super().__init__()
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        ctx = await self.moderation_cog._panel_ctx(interaction)
        await self.moderation_cog.slowmode(ctx, seconds=self.seconds.value.strip(), channel=interaction.channel)
        await interaction.followup.send("✅ Yavaş mod güncellendi.", ephemeral=True)


class MemberSelect(discord.ui.UserSelect):
    def __init__(self, action: str, moderation_cog, owner_id=None):
        super().__init__(placeholder="İşlem yapılacak üyeyi seçin...", min_values=1, max_values=1)
        self.action_type = action
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id

    async def callback(self, interaction: discord.Interaction):
        member = self.values[0]
        # Modal acma yolu defer edemez (modal ilk yanittir); yetki once kontrol edilir.
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.response.send_message("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        if not isinstance(member, discord.Member):
            return await interaction.response.send_message("❌ Sadece sunucudaki üyeleri seçebilirsiniz.", ephemeral=True)

        if self.action_type in ["kick", "ban", "softban"]:
            modal = ReasonModal(self.action_type, member, self.moderation_cog)
            await interaction.response.send_modal(modal)
        elif self.action_type == "warns":
            await interaction.response.defer(ephemeral=True)
            embed = await self.moderation_cog._warns_embed(interaction.guild, member)
            await interaction.followup.send(embed=embed, ephemeral=True)
        elif self.action_type == "timeout":
            if member.is_timed_out():
                await interaction.response.defer(ephemeral=True)
                summary = f"{member.mention} kullanıcısının susturması kaldırılacak"
                await _show_confirm(interaction, self.moderation_cog, "untimeout",
                                    {"member": member, "reason": "ModPanel üzerinden kaldırıldı"}, summary)
            else:
                modal = TimeoutModal(member, self.moderation_cog)
                await interaction.response.send_modal(modal)


class MemberSelectView(discord.ui.View):
    def __init__(self, action: str, moderation_cog, owner_id=None):
        super().__init__(timeout=120)
        self.add_item(MemberSelect(action, moderation_cog, owner_id=owner_id))


class ModPanelView(discord.ui.View):
    """Tek giris noktasi `f.modpanel`: buton -> (uye secimi/modal) -> onay -> islem."""

    def __init__(self, moderation_cog, owner_id=None):
        super().__init__(timeout=None)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: owner_id verilmemis view fail-open olamaz; cagri sitelerinin
        # tamami owner gonderiyor, varsayilan kapali olmali.
        return interaction.user.id == self.owner_id

    async def _open_member_select(self, interaction, action, prompt):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        await interaction.followup.send(prompt, view=MemberSelectView(action, self.moderation_cog, owner_id=self.owner_id), ephemeral=True)

    async def _open_modal_checked(self, interaction, modal):
        # Modal ilk yanit olmak zorunda; defer edilemez, yetki modal oncesi kontrol edilir.
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.response.send_message("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Kick", style=discord.ButtonStyle.danger, emoji="👢", row=0)
    async def btn_kick(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "kick", "Kimi sunucudan atacaksınız?")

    @discord.ui.button(label="Ban", style=discord.ButtonStyle.danger, emoji="🔨", row=0)
    async def btn_ban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "ban", "Kimi yasaklayacaksınız?")

    @discord.ui.button(label="Softban", style=discord.ButtonStyle.danger, emoji="🧹", row=0)
    async def btn_softban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "softban", "Kime softban uygulayacaksınız (Mesajları silinip atılacak)?")

    @discord.ui.button(label="Mute/Unmute", style=discord.ButtonStyle.secondary, emoji="⏱️", row=0)
    async def btn_mute(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "timeout", "Kimi susturacaksınız (veya susturmasını kaldıracaksınız)?")

    @discord.ui.button(label="Unban", style=discord.ButtonStyle.primary, emoji="✅", row=0)
    async def btn_unban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_modal_checked(interaction, UnbanModal(self.moderation_cog))

    @discord.ui.button(label="Purge", style=discord.ButtonStyle.primary, emoji="🧹", row=1)
    async def btn_purge(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_modal_checked(interaction, PurgeModal(self.moderation_cog))

    @discord.ui.button(label="Nuke", style=discord.ButtonStyle.danger, emoji="☢️", row=1)
    async def btn_nuke(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        channel = interaction.channel
        ch_name = getattr(channel, "mention", None) or getattr(channel, "name", "bu kanal")
        await _show_confirm(interaction, self.moderation_cog, "nuke",
                            {"channel": channel}, f"{ch_name} kanalı sıfırlanacak (nuke)",
                            irreversible=True)

    @discord.ui.button(label="Lock / Unlock", style=discord.ButtonStyle.secondary, emoji="🔒", row=1)
    async def btn_lock(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        ctx = await self.moderation_cog._panel_ctx(interaction)
        channel = interaction.channel
        perms = channel.overwrites_for(ctx.guild.default_role)

        if perms.send_messages is False:
            perms.send_messages = None
            await channel.set_permissions(ctx.guild.default_role, overwrite=perms, reason="ModPanel: Unlock")
            await interaction.followup.send("✅ Kanal kilidi açıldı.", ephemeral=True)
        else:
            perms.send_messages = False
            await channel.set_permissions(ctx.guild.default_role, overwrite=perms, reason="ModPanel: Lock")
            await interaction.followup.send("✅ Kanal kilitlendi.", ephemeral=True)

    @discord.ui.button(label="Slowmode", style=discord.ButtonStyle.secondary, emoji="⏳", row=1)
    async def btn_slowmode(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_modal_checked(interaction, SlowmodeModal(self.moderation_cog))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
