from __future__ import annotations
"""
Commands/giveaways.py
---------------------
Sunucu bazlı, arka planda çalışan otomatik çekiliş sistemi.

Veri depolama: Data/giveaways.json
(çekiliş verileri JSON'da kalır — anlık, geçici veridir)

Komutlar hem slash (`/giveaway ...`) hem prefix (`f.giveaway ...`) olarak
çalışır; prefix biçimi geriye dönük uyumluluk için korunmuştur.
"""

from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
import logging
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.utils import json_load, json_save, parse_duration

log = logging.getLogger(__name__)

DB_FILE = Path("Data/giveaways.json")

FOOTER = "Kumiho • Çekiliş Sistemi"


def _load() -> dict:
    data = json_load(DB_FILE)
    data.setdefault("active", [])
    data.setdefault("history", [])
    return data


def _format_relative_ts(ts) -> str:
    """Epoch'u `discord.utils.format_dt(..., style="R")` çıktısına çevirir.

    (Kurulu discord.py sürümünde `utils.utcfromtimestamp` yok.)
    """
    return discord.utils.format_dt(
        datetime.fromtimestamp(ts, tz=timezone.utc), style="R"
    )


# ── Panel (UX-L) yardımcıları ─────────────────────────────────────────────
# Panel akışı: buton -> tek modal (süre + ödül) -> confirm -> çalıştır.
# Typed (`f.giveaway start <süre> <ödül>`) yol korunur; ikisi de aynı
# `_create_giveaway` helper'ını kullanır.

_PANEL_DURATION_RE = re.compile(r"(?:\d+\s*[smhd]?\s*)+", re.IGNORECASE)
_PANEL_DURATION_TOKEN_RE = re.compile(r"(?P<value>\d+)\s*(?P<unit>[smhd]?)", re.IGNORECASE)


def parse_panel_duration(text: str | None) -> int | None:
    """Modal süresini saniyeye çevirir; geçersizse None.

    Typed yoldan farklı olarak tüm metin tüketilmelidir: "abc", "10x",
    "0m", "" gibi girişler kibarca reddedilir (kullanıcıya tekrar modal).
    Birim yoksa dakika varsayılır (`parse_duration` ile aynı).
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


def format_panel_duration(secs: int) -> str:
    """Saniyeyi confirm embed'i için okunabilir biçime çevirir (örn. "1g 2s 30dk")."""
    parts = []
    days, rem = divmod(int(secs), 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    if days:
        parts.append(f"{days}g")
    if hours:
        parts.append(f"{hours}sa")
    if minutes:
        parts.append(f"{minutes}dk")
    if seconds:
        parts.append(f"{seconds}sn")
    return " ".join(parts) or "0sn"


async def _panel_can_start(interaction: discord.Interaction) -> bool:
    """Panelin her adımında yeniden izin kontrolü (typed yoldaki `owner` kapısı).

    Yetki reddi/DB hatası sessizce False döner — çağıran kibar hata gösterir,
    panel akışı asla izinsiz çalışmaz.
    """
    if interaction.guild is None:
        return False
    try:
        return bool(
            await evaluate_kumiho_permissions(interaction, "giveaway", "owner")
        )
    except Exception:
        return False


async def _create_giveaway(bot, channel, guild_id, author, secs, prize, winners_count=1):
    """Çekiliş duyuru mesajını gönderir, 🎉 tepkisini ekler ve kaydı yazar.

    Typed ve panel yolları ortak kullanır; kayıt şeması
    (`Data/giveaways.json` active girdisi) her iki yolda da aynıdır.
    Returns: (message, end_time)
    """
    end_time = time.time() + secs
    end_time_dt = _format_relative_ts(end_time)
    embed = standard_embed(
        title="🎊 YENİ ÇEKİLİŞ!",
        description=(
            "Katılmak için 🎉 tepkisine basın!\n\n"
            f"Ödül: **{prize}**\n"
            f"Bitiş: {end_time_dt}\n"
            f"Kazanan sayısı: **{int(winners_count)}**"
        ),
        color=discord.Color.green(),
        thumbnail_url=bot_thumbnail(bot),
        footer=f"{FOOTER} • Ev sahibi: {author}",
        fields=[
            ("Süre", f"{secs // 60} dk", True),
            ("Ev Sahibi", author.mention, True),
            ("Ödül", prize, True),
        ],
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
            "winners_count": int(winners_count),
        }
    )
    json_save(DB_FILE, data)
    return msg, end_time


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
        data = _load()
        active_list = data.get("active", [])
        if not active_list:
            return

        now = time.time()
        updated_active = []
        changed = False

        for gw in active_list:
            if now >= gw["end_time"]:
                changed = True
                await self._end_giveaway(gw, data)
            else:
                updated_active.append(gw)

        if changed:
            data["active"] = updated_active
            json_save(DB_FILE, data)

    async def _end_giveaway(self, gw: dict, data: dict) -> None:
        guild = self.bot.get_guild(gw["guild_id"])
        if not guild:
            data["history"].append(gw)
            return
        channel = guild.get_channel(gw["channel_id"])
        if not channel:
            data["history"].append(gw)
            return
        try:
            msg = await channel.fetch_message(gw["message_id"])
        except discord.NotFound:
            data["history"].append(gw)
            return
        except Exception:
            log.exception(
                "_end_giveaway: cekilis mesaji cekilemedi, kayit history'e "
                "tasiniyor (message_id=%s, prize=%r)",
                gw.get("message_id"),
                gw.get("prize"),
            )
            data["history"].append(gw)
            return

        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        no_entry_embed = standard_embed(
            title="🎊 ÇEKİLİŞ SONA ERDİ",
            description=f"Ödül: **{gw['prize']}**\nKazanan: *Katılım olmadı.*",
            color=discord.Color.red(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=FOOTER,
        )

        if not reaction:
            await msg.edit(embed=no_entry_embed)
            await channel.send(f"❌ **{gw['prize']}** çekilişi sona erdi ama hiç katılım olmadı!")
            data["history"].append(gw)
            return

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            await msg.edit(embed=no_entry_embed)
            await channel.send(f"❌ **{gw['prize']}** çekilişi sona erdi ama hiç katılım olmadı!")
            data["history"].append(gw)
            return

        winners_count = gw.get("winners_count", 1)
        winners = random.sample(users, min(len(users), winners_count))
        mentions = ", ".join(w.mention for w in winners)

        embed_ended = standard_embed(
            title="🎊 ÇEKİLİŞ SONA ERDİ",
            description=f"Ödül: **{gw['prize']}**\nKazanan(lar): {mentions}",
            color=discord.Color.green(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=FOOTER,
            fields=[("Katılımcı Sayısı", str(len(users)), True)],
        )
        await msg.edit(embed=embed_ended)
        await channel.send(
            f"🎉 Tebrikler {mentions}! **{gw['prize']}** çekilişini kazandınız!"
        )
        gw["winners"] = [w.id for w in winners]
        data["history"].append(gw)

    # ── Commands ─────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="giveaway",
        aliases=["gway", "cekilis"],
        invoke_without_command=True,
        description="Çekilişleri başlatır ve yönetir",
    )
    @kumiho_check("owner")
    async def giveaway_group(self, ctx: commands.Context) -> None:
        """Çekiliş sistemi kurulum menüsünü açar.

**Kullanım:** `{prefix}giveaway` • `/giveaway`"""
        await ctx.defer(ephemeral=True)
        from Commands.administration.setup import GiveawaySetupView
        embed = standard_embed(
            title="🎉 Çekiliş Sistemi Kurulumu",
            description=(
                "**Gelişmiş Çekiliş Sihirbazı**\n"
                "Aşağıdaki **🎉 Çekiliş Başlat** butonuna tıklayarak adım adım yeni bir çekiliş başlatabilirsiniz — komut veya süre biçimi yazmanıza gerek yok; formda süre ve ödülü yazmanız yeterli.\n\n"
                "Hızlı başlatmak için: `/giveaway start sure:<10m> odul:<Ödül>`"
            ),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=FOOTER,
            fields=[
                ("Çekiliş Başlat", "`/giveaway start` • `f.giveaway start`", True),
                ("Erken Bitir", "`/giveaway end`", True),
                ("Yeniden Çek", "`/giveaway reroll`", True),
                ("Aktif Liste", "`/giveaway list`", True),
            ],
        )
        # Panel butonu + mevcut kurulum view'inin item'ları (kanal kurulumu korunur).
        view = GiveawayStartPanelView(
            self.bot, owner_id=ctx.author.id, channel=ctx.channel
        )
        for item in GiveawaySetupView(self.bot).children:
            view.add_item(item)
        await ctx.send(embed=embed, view=view)

    @giveaway_group.command(
        name="start",
        description="Bulunduğunuz kanalda yeni bir çekiliş başlatır",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        duration="Çekiliş süresi (örn. 30s, 15m, 2h, 1d)",
        prize="Verilecek ödül",
        winners_count="Kaç kazanan seçilecek (varsayılan 1)",
    )
    async def giveaway_start(
        self,
        ctx: commands.Context,
        duration: str = None,
        *,
        prize: str = None,
        winners_count: app_commands.Range[int, 1, 20] = 1,
    ) -> None:
        """Bulunduğunuz kanalda çekiliş başlatır.

**Kullanım:** `{prefix}giveaway start <süre> <ödül>` • `/giveaway start duration:<10m> prize:<Ödül>`
"""
        thumb = bot_thumbnail(ctx.bot)
        if not duration or not prize:
            # Argümansız kullanım: yazma gerektirmeyen panel (buton -> modal -> confirm).
            # Typed alternatif embed metninde korunur.
            await ctx.defer(ephemeral=True)
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}giveaway start <süre> <ödül>",
                    description=(
                        "veya aşağıdaki **🎉 Çekiliş Başlat** butonuyla formu doldurun — "
                        "komut/süre biçimi yazmanıza gerek yok.\n"
                        "Örnek: `/giveaway start duration:10m prize:Nitro`"
                    ),
                    thumbnail_url=thumb,
                ),
                view=GiveawayStartPanelView(
                    self.bot, owner_id=ctx.author.id, channel=ctx.channel
                ),
            )

        secs = parse_duration(duration)
        if secs <= 0:
            await ctx.defer(ephemeral=True)
            return await ctx.send(
                embed=error_embed(
                    "❌ Geçersiz Süre",
                    "Süre biçimi geçersiz. `30s`, `15m`, `2h`, `1d` gibi biçimler kullanın.",
                    thumbnail_url=thumb,
                )
            )

        await ctx.defer(ephemeral=True)
        msg, end_time = await _create_giveaway(
            ctx.bot, ctx.channel, ctx.guild.id, ctx.author, secs, prize, winners_count
        )
        end_time_dt = _format_relative_ts(end_time)

        # Prefix yolunda komut mesajını temizle (slash'te etkisiz).
        if ctx.interaction is None:
            try:
                await ctx.message.delete()
            except Exception:
                pass

        await ctx.send(
            embed=success_embed(
                "✅ Çekiliş Başlatıldı",
                f"**{prize}** ödüllü çekiliş {end_time_dt} tarihinde sona erecek.",
                thumbnail_url=thumb,
                footer=FOOTER,
                fields=[
                    ("Kanal", ctx.channel.mention, True),
                    ("Mesaj ID", f"`{msg.id}`", True),
                    ("Kazanan", str(int(winners_count)), True),
                ],
            )
        )

    @giveaway_group.command(
        name="end",
        description="Aktif bir çekilişi erken bitirir",
    )
    @kumiho_check("owner")
    @app_commands.describe(message_id="Bitirilecek çekiliş mesajının ID'si (yazarken aktif çekilişler gelir)")
    async def giveaway_end(
        self, ctx: commands.Context, message_id: int = None
    ) -> None:
        """Aktif bir çekilişi erken bitirir.

**Kullanım:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}giveaway end <message_id>", thumbnail_url=thumb
                )
            )

        data = _load()
        target = next(
            (gw for gw in data["active"] if gw["message_id"] == message_id), None
        )

        if not target:
            return await ctx.send(
                embed=error_embed(
                    "❌ Çekiliş Bulunamadı",
                    f"`{message_id}` ID'li aktif bir çekiliş yok.",
                    thumbnail_url=thumb,
                )
            )

        target["end_time"] = time.time()
        await self._end_giveaway(target, data)
        data["active"].remove(target)
        json_save(DB_FILE, data)
        await ctx.send(
            embed=success_embed(
                "✅ Çekiliş Bitirildi",
                f"`{message_id}` ID'li çekiliş erken sona erdirildi ve kazanan açıklandı.",
                thumbnail_url=thumb,
                footer=FOOTER,
                fields=[("Ödül", target.get("prize", "—"), True)],
            )
        )

    @giveaway_group.command(
        name="reroll",
        description="Bitmiş bir çekiliş için yeniden kazanan seçer",
    )
    @kumiho_check("owner")
    @app_commands.describe(message_id="Yeniden çekilecek çekiliş mesajının ID'si (yazarken geçmiş çekilişler gelir)")
    async def giveaway_reroll(
        self, ctx: commands.Context, message_id: int = None
    ) -> None:
        """Bitmiş bir çekiliş için yeniden kazanan seçer.

**Kullanım:** `{prefix}giveaway reroll <message_id>` • `/giveaway reroll message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}giveaway reroll <message_id>", thumbnail_url=thumb
                )
            )

        data = _load()
        # Check still active
        if any(gw["message_id"] == message_id for gw in data["active"]):
            return await ctx.send(
                embed=error_embed(
                    "❌ Çekiliş Hâlâ Aktif",
                    "Bu çekiliş henüz bitmedi. Önce `/giveaway end` ile bitirin.",
                    thumbnail_url=thumb,
                )
            )

        target = next(
            (gw for gw in data["history"] if gw["message_id"] == message_id), None
        )
        if not target:
            return await ctx.send(
                embed=error_embed(
                    "❌ Kayıt Bulunamadı",
                    f"`{message_id}` ID'li bir çekiliş kaydı yok.",
                    thumbnail_url=thumb,
                )
            )

        channel = ctx.guild.get_channel(target["channel_id"])
        if not channel:
            return await ctx.send(
                embed=error_embed(
                    "❌ Kanal Bulunamadı",
                    "Çekilişin yapıldığı kanal artık mevcut değil.",
                    thumbnail_url=thumb,
                )
            )

        try:
            msg = await channel.fetch_message(target["message_id"])
        except Exception:
            return await ctx.send(
                embed=error_embed(
                    "❌ Mesaj Bulunamadı",
                    "Orijinal çekiliş mesajı bulunamadı.",
                    thumbnail_url=thumb,
                )
            )

        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        if not reaction:
            return await ctx.send(
                embed=error_embed(
                    "❌ Tepki Yok",
                    "Çekiliş mesajında 🎉 tepkisi bulunamadı.",
                    thumbnail_url=thumb,
                )
            )

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            return await ctx.send(
                embed=error_embed(
                    "❌ Katılımcı Yok",
                    "Yeniden çekilecek uygun katılımcı bulunamadı.",
                    thumbnail_url=thumb,
                )
            )

        new_winner = random.choice(users)
        await channel.send(
            f"🎉 **YENİDEN ÇEKİM!** **{target['prize']}** ödülünün yeni sahibi "
            f"{new_winner.mention}! Tebrikler!"
        )
        await ctx.send(
            embed=success_embed(
                "✅ Yeniden Çekildi",
                f"**{target['prize']}** için yeni kazanan {new_winner.mention}.",
                thumbnail_url=thumb,
                footer=FOOTER,
                fields=[
                    ("Ödül", target["prize"], True),
                    ("Kazanan", new_winner.mention, True),
                    ("Kanal", channel.mention, True),
                ],
            )
        )

    @giveaway_group.command(
        name="list",
        description="Sunucudaki aktif çekilişleri listeler",
    )
    async def giveaway_list(self, ctx: commands.Context) -> None:
        """Sunucudaki aktif çekilişleri listeler.

**Kullanım:** `{prefix}giveaway list` • `/giveaway list`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        data = _load()
        guild_active = [
            gw for gw in data["active"] if gw["guild_id"] == ctx.guild.id
        ]

        if not guild_active:
            return await ctx.send(
                embed=standard_embed(
                    "🎊 Aktif Çekiliş Yok",
                    "Bu sunucuda şu anda aktif bir çekiliş bulunmuyor.",
                    discord.Color.orange(),
                    thumbnail_url=thumb,
                    footer=FOOTER,
                    fields=[("Yeni Çekiliş", "`/giveaway start`", False)],
                )
            )

        fields = []
        for idx, gw in enumerate(guild_active, 1):
            chan = ctx.guild.get_channel(gw["channel_id"])
            chan_mention = chan.mention if chan else f"ID: {gw['channel_id']}"
            time_dt = _format_relative_ts(gw["end_time"])
            fields.append((
                f"#{idx} • {gw['prize']}",
                f"Kanal: {chan_mention}\nBitiş: {time_dt}\n"
                f"`Mesaj ID: {gw['message_id']}`\nKazanan: {gw.get('winners_count', 1)}",
                False,
            ))

        await ctx.send(
            embed=standard_embed(
                "🎊 Aktif Sunucu Çekilişleri",
                f"Bu sunucuda **{len(guild_active)}** aktif çekiliş var.",
                discord.Color.green(),
                thumbnail_url=thumb,
                footer=FOOTER,
                fields=fields[:25],
            )
        )

    @commands.command(name="giveawaypanel", aliases=["cekilispanel"])
    @kumiho_check("owner")
    async def giveaway_panel(self, ctx: commands.Context) -> None:
        """Çekiliş başlatma panelini açar (buton -> form -> onay).

**Kullanım:** `{prefix}giveawaypanel`"""
        await ctx.defer(ephemeral=True)
        embed = standard_embed(
            title="🎉 Çekiliş Başlat",
            description=(
                "Aşağıdaki butona tıklayın, süre ve ödülü formda yazın, onayın ve çekiliş başlasın. "
                "Komut veya süre biçimi yazmanız gerekmez."
            ),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=FOOTER,
            fields=[("Kanal", ctx.channel.mention, True)],
        )
        await ctx.send(
            embed=embed,
            view=GiveawayStartPanelView(
                self.bot, owner_id=ctx.author.id, channel=ctx.channel
            ),
        )


# ---------------------------------------------------------------------------
# Panel akışı (UX-L): buton -> modal (süre + ödül aynı formda) -> confirm
# ---------------------------------------------------------------------------
# İzin her adımda iki katmanlı denetlenir: (1) paneli açan sahip dışındakiler
# `interaction_check` ile reddedilir, (2) her handler `_panel_can_start` ile komutun
# `owner` kapısını yeniden değerlendirir (rol/komut kapalı ayarı değişmiş olabilir).
# Modal açan butonlarda ilk yanıt `send_modal` olmak zorundadır (Discord kuralı);
# diğer tüm handler'larda ilk satır `defer(ephemeral=True)`.


async def _open_start_modal(interaction: discord.Interaction, bot, owner_id: int, channel) -> None:
    """Yetkiyi (yeniden) denetleyip süre+ödül modalını açar."""
    if interaction.user.id != owner_id:
        return await interaction.response.send_message(
            embed=error_embed(
                "❌ Yetkisiz",
                "Bu paneli yalnızca açan kişi kullanabilir.",
                thumbnail_url=bot_thumbnail(bot),
            ),
            ephemeral=True,
        )
    if not await _panel_can_start(interaction):
        return await interaction.response.send_message(
            embed=error_embed(
                "❌ Yetkisiz",
                "Çekiliş başlatmak için yetkiniz yok.",
                thumbnail_url=bot_thumbnail(bot),
            ),
            ephemeral=True,
        )
    await interaction.response.send_modal(
        GiveawayStartModal(bot, owner_id=owner_id, channel=channel or interaction.channel)
    )


class GiveawayStartModal(discord.ui.Modal, title="🎉 Çekiliş Başlat"):
    duration_input = discord.ui.TextInput(
        label="Süre",
        placeholder="Örn: 10m, 2h, 30s, 1d (birimsiz sayı dakika demektir)",
        required=True,
        max_length=20,
    )
    prize_input = discord.ui.TextInput(
        label="Ödül",
        placeholder="Örn: Nitro, 1000 puan...",
        required=True,
        max_length=100,
    )

    def __init__(self, bot, owner_id: int, channel=None):
        super().__init__()
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if interaction.user.id != self.owner_id or not await _panel_can_start(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Yetkisiz",
                    "Çekiliş başlatmak için yetkiniz yok.",
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        prize = self.prize_input.value.strip()
        secs = parse_panel_duration(self.duration_input.value)
        if secs is None or not prize:
            # Kibar hata + tekrar modal imkânı (aynı form yeniden açılır).
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Geçersiz Süre",
                    "Süreyi `30s`, `15m`, `2h`, `1d` gibi yazın (birimsiz sayı dakika demektir) "
                    "ve ödülü boş bırakmayın. Aşağıdaki butonla formu yeniden açabilirsiniz.",
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
                view=GiveawayRetryView(self.bot, owner_id=self.owner_id, channel=self.channel or interaction.channel),
            )
        end_time_dt = _format_relative_ts(time.time() + secs)
        channel = self.channel or interaction.channel
        embed = standard_embed(
            title="🎉 Çekiliş Onayı",
            description=(
                f"Ödül: **{prize}**\n"
                f"Süre: **{format_panel_duration(secs)}**\n"
                f"Bitiş: {end_time_dt}\n"
                f"Kanal: {channel.mention}\n"
                f"Kazanan sayısı: **1**\n\n"
                "Onaylarsanız çekiliş bu kanalda başlar."
            ),
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer=FOOTER,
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
            ),
        )


class GiveawayStartPanelView(discord.ui.View):
    """Tek butonlu başlatma paneli: buton -> modal."""

    def __init__(self, bot, owner_id: int, channel=None):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🎉 Çekiliş Başlat", style=discord.ButtonStyle.success, emoji="🎉")
    async def btn_start(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await _open_start_modal(interaction, self.bot, self.owner_id, self.channel)


class GiveawayRetryView(discord.ui.View):
    """Geçersiz süre sonrası tek buton: formu yeniden açar."""

    def __init__(self, bot, owner_id: int, channel=None):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🔁 Tekrar Dene", style=discord.ButtonStyle.primary, emoji="🔁")
    async def btn_retry(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await _open_start_modal(interaction, self.bot, self.owner_id, self.channel)


class GiveawayConfirmView(discord.ui.View):
    """Modal sonrası confirm: Onayla -> gerçek çekiliş, Vazgeç -> hiçbir şey yazılmaz."""

    def __init__(self, bot, owner_id: int, channel, secs: int, prize: str, winners_count: int = 1):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.secs = secs
        self.prize = prize
        self.winners_count = winners_count
        self._finished = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def _deny(self, interaction: discord.Interaction) -> None:
        await interaction.followup.send(
            embed=error_embed(
                "❌ Yetkisiz",
                "Çekiliş başlatmak için yetkiniz yok.",
                thumbnail_url=bot_thumbnail(self.bot),
            ),
            ephemeral=True,
        )

    @discord.ui.button(label="✅ Onayla ve Başlat", style=discord.ButtonStyle.success, emoji="✅")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if self._finished:
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Zaten İşlendi",
                    "Bu çekiliş isteği zaten sonlandırıldı.",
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
        )
        end_time_dt = _format_relative_ts(end_time)
        await interaction.edit_original_response(
            embed=success_embed(
                "✅ Çekiliş Başlatıldı",
                f"**{self.prize}** ödüllü çekiliş {end_time_dt} tarihinde sona erecek.",
                thumbnail_url=thumb,
                footer=FOOTER,
                fields=[
                    ("Kanal", self.channel.mention, True),
                    ("Mesaj ID", f"`{msg.id}`", True),
                    ("Kazanan", str(int(self.winners_count)), True),
                ],
            ),
            view=self,
        )

    @discord.ui.button(label="❌ Vazgeç", style=discord.ButtonStyle.danger, emoji="❌")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await self._deny(interaction)
        self._finished = True
        for child in self.children:
            child.disabled = True
        await interaction.edit_original_response(
            embed=standard_embed(
                "🎉 Çekiliş İptal Edildi",
                "Çekiliş başlatılmadı.",
                color=discord.Color.orange(),
                thumbnail_url=bot_thumbnail(self.bot),
                footer=FOOTER,
            ),
            view=self,
        )


# ---------------------------------------------------------------------------
# Autocomplete'ler (hibrit komutlara sınıf tanımından sonra bağlanır)
# ---------------------------------------------------------------------------

async def _active_giveaway_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Aktif çekiliş mesaj ID'lerini öner."""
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
    """Geçmiş (bitmiş) çekiliş mesaj ID'lerini öner."""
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
Giveaways.giveaway_reroll.autocomplete("message_id")(_history_giveaway_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Giveaways(bot))
