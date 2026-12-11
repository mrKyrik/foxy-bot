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

from core.checks import kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
import logging
import random
import time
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
                "Aşağıdaki butona tıklayarak adım adım yeni bir çekiliş başlatabilirsiniz.\n\n"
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
        await ctx.send(embed=embed, view=GiveawaySetupView(self.bot))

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
            await ctx.defer(ephemeral=True)
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}giveaway start <süre> <ödül>",
                    description="Örnek: `/giveaway start duration:10m prize:Nitro`",
                    thumbnail_url=thumb,
                )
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
        end_time = time.time() + secs
        end_time_dt = discord.utils.format_dt(
            discord.utils.utcfromtimestamp(end_time), style="R"
        )

        embed = standard_embed(
            title="🎊 YENİ ÇEKİLİŞ!",
            description=(
                "Katılmak için 🎉 tepkisine basın!\n\n"
                f"Ödül: **{prize}**\n"
                f"Bitiş: {end_time_dt}\n"
                f"Kazanan sayısı: **{int(winners_count)}**"
            ),
            color=discord.Color.green(),
            thumbnail_url=thumb,
            footer=f"{FOOTER} • Ev sahibi: {ctx.author}",
            fields=[
                ("Süre", f"{secs // 60} dk", True),
                ("Ev Sahibi", ctx.author.mention, True),
                ("Ödül", prize, True),
            ],
        )
        msg = await ctx.channel.send(embed=embed)
        await msg.add_reaction("🎉")

        data = _load()
        data["active"].append(
            {
                "guild_id": ctx.guild.id,
                "channel_id": ctx.channel.id,
                "message_id": msg.id,
                "end_time": end_time,
                "prize": prize,
                "winners_count": int(winners_count),
            }
        )
        json_save(DB_FILE, data)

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
            time_dt = discord.utils.format_dt(
                discord.utils.utcfromtimestamp(gw["end_time"]), style="R"
            )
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
        label = f"{gw.get('prize', '?')} • {gw['message_id']}"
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
        label = f"{gw.get('prize', '?')} • {gw['message_id']}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=int(gw["message_id"])))
    return choices[:25]


Giveaways.giveaway_end.autocomplete("message_id")(_active_giveaway_autocomplete)
Giveaways.giveaway_reroll.autocomplete("message_id")(_history_giveaway_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Giveaways(bot))
