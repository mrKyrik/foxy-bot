"""UX-C onboarding + butonlu yardim turu icin regresyon testleri.

Canli Discord yok: interaction/member/channel uzerinde mock kullanilir.
Kapsam: kategori secimi (ephemeral), Ornekle Dene (yalnizca guvenli
ornek), sahip-disi erisim reddi, DM kapaliysa kanal fallback, bot uyeyi
atma ve kapatma anahtari.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import core.onboarding as ob  # noqa: E402
import Commands.onboarding as cmd_ob  # noqa: E402
import Events.onboarding as ev_ob  # noqa: E402


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.response.send_message = AsyncMock()
    interaction.response.defer = AsyncMock()
    return interaction


def find_button(view, label):
    for child in view.children:
        if getattr(child, "label", None) == label:
            return child
    raise AssertionError(f"buton bulunamadi: {label!r} ({[c.label for c in view.children]})")


def fake_channel(cid, writable=True):
    ch = MagicMock()
    ch.id = cid
    ch.permissions_for.return_value = SimpleNamespace(
        send_messages=writable, embed_links=writable
    )
    ch.send = AsyncMock()
    return ch


def fake_guild(system=None, channels=()):
    guild = SimpleNamespace()
    guild.id = 999
    guild.name = "Test Sunucusu"
    guild.me = MagicMock()
    guild.system_channel = system
    guild.text_channels = list(channels)
    return guild


def fake_member(guild=None, bot=False, send_side_effect=None):
    member = SimpleNamespace()
    member.id = 4242
    member.bot = bot
    member.display_name = "yeniuye"
    member.mention = "<@4242>"
    member.guild = guild or fake_guild()
    member.send = AsyncMock(side_effect=send_side_effect)
    return member


def forbidden():
    return discord.Forbidden(
        SimpleNamespace(status=403, reason="Forbidden", text=""), "DM kapali"
    )


class TestCategoryData(unittest.TestCase):
    def test_kategoriler_benzersiz_ve_dolu(self):
        keys = [c["key"] for c in ob.CATEGORIES]
        self.assertEqual(len(keys), len(set(keys)))
        for cat in ob.CATEGORIES:
            self.assertTrue(cat["entries"], cat["key"])
            self.assertTrue(cat["demo_usage"], cat["key"])
            # demo, o kategorideki gercek bir komutla baslamali
            self.assertTrue(
                any(cat["demo_usage"].startswith(u) for u, _ in cat["entries"]),
                cat["key"],
            )

    def test_bilinmeyen_kategori_none(self):
        self.assertIsNone(ob.build_category_embed("yok-boyle"))
        self.assertIsNone(ob.build_demo_embed("yok-boyle"))


class TestHelpTourView(unittest.IsolatedAsyncioTestCase):
    async def test_kategori_butonlari_ephemeral_yanit_verir(self):
        view = ob.HelpTourView(owner_id=111)
        interaction = make_interaction(111)
        btn = find_button(view, "Ekonomi")
        await btn.callback(interaction)
        interaction.response.send_message.assert_awaited_once()
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        self.assertIn("Ekonomi", kwargs["embed"].title)
        self.assertIsInstance(kwargs["view"], ob.CategoryActionView)

    async def test_sahibi_degilse_red_ephemeral(self):
        view = ob.HelpTourView(owner_id=111)
        interaction = make_interaction(222)
        self.assertFalse(await view.interaction_check(interaction))
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])

    async def test_sahibi_gecdi(self):
        view = ob.HelpTourView(owner_id=111)
        self.assertTrue(await view.interaction_check(make_interaction(111)))

    async def test_ornekle_dene_ephemeral_ve_guvenli(self):
        view = ob.CategoryActionView(owner_id=111, category_key="genel", bot=SimpleNamespace(latency=0.042))
        interaction = make_interaction(111)
        await find_button(view, "Örnekle Dene").callback(interaction)
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        embed = kwargs["embed"]
        self.assertIn("/ping", embed.description)
        fields = {f.name: f.value for f in embed.fields}
        self.assertIn("42 ms", fields["🏓 Bot gecikmesi (canlı)"])

    async def test_kategorilere_don_ephemeral(self):
        view = ob.CategoryActionView(owner_id=111, category_key="seviye")
        interaction = make_interaction(111)
        await find_button(view, "Kategorilere Dön").callback(interaction)
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        self.assertIsInstance(kwargs["view"], ob.HelpTourView)

    async def test_sonraki_sabit_siradaki_kategoriye_gider(self):
        view = ob.CategoryActionView(owner_id=111, category_key="genel")
        interaction = make_interaction(111)
        await find_button(view, "Sonraki").callback(interaction)
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        self.assertIsInstance(kwargs["view"], ob.CategoryActionView)
        self.assertEqual(kwargs["view"].category_key, "eglence")
        self.assertIn("Eğlence", kwargs["embed"].title)

    async def test_son_kategoride_turu_bitir_tamam_varyanti(self):
        last = ob.CATEGORIES[-1]["key"]
        view = ob.CategoryActionView(owner_id=111, category_key=last)
        labels = [getattr(c, "label", None) for c in view.children]
        self.assertIn("Turu Bitir", labels)
        self.assertNotIn("Sonraki", labels)
        interaction = make_interaction(111)
        await find_button(view, "Turu Bitir").callback(interaction)
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertTrue(kwargs["ephemeral"])
        self.assertIn("Tur tamam", kwargs["embed"].title)
        self.assertIsInstance(kwargs["view"], ob.HelpTourView)

    def test_sonraki_yardimcilari(self):
        self.assertEqual(ob.next_category("genel")["key"], "eglence")
        self.assertIsNone(ob.next_category(ob.CATEGORIES[-1]["key"]))
        self.assertIsNone(ob.next_category("yok-boyle"))
        self.assertTrue(ob.is_last_category(ob.CATEGORIES[-1]["key"]))
        self.assertFalse(ob.is_last_category("genel"))

    def test_seviye_kategorisi_leaderboard_xp_ve_xp_aciklamasi(self):
        usages = [u for u, _ in ob.get_category("seviye")["entries"]]
        self.assertIn("/leaderboard xp", usages)
        self.assertNotIn("/leaderboard", usages)
        embed = ob.build_category_embed("seviye")
        self.assertIn("XP, sohbet ettikçe biriken puandır", embed.description)
        self.assertIn("`/leaderboard xp`", [f.name for f in embed.fields])


class TestWelcomeChannelPick(unittest.TestCase):
    def test_sistem_kanali_oncelikli(self):
        system = fake_channel(1)
        other = fake_channel(2)
        guild = fake_guild(system=system, channels=[other])
        self.assertIs(ob.pick_welcome_channel(guild), system)

    def test_sistem_yazilamazsa_ilk_uygun_kanal(self):
        system = fake_channel(1, writable=False)
        first_bad = fake_channel(2, writable=False)
        good = fake_channel(3)
        guild = fake_guild(system=system, channels=[first_bad, good])
        self.assertIs(ob.pick_welcome_channel(guild), good)

    def test_hic_uygun_yoksa_none(self):
        guild = fake_guild(channels=[fake_channel(1, writable=False)])
        self.assertIsNone(ob.pick_welcome_channel(guild))


class TestWelcomeFlow(unittest.IsolatedAsyncioTestCase):
    def make_cog(self):
        return ev_ob.OnboardingEvents(MagicMock())

    async def test_dm_acikssa_kanala_yazilmaz(self):
        channel = fake_channel(5)
        member = fake_member(guild=fake_guild(channels=[channel]))
        cog = self.make_cog()
        self.assertTrue(await cog._send_welcome(member))
        member.send.assert_awaited_once()
        channel.send.assert_not_called()

    async def test_dm_kapaliysa_kanal_fallback(self):
        channel = fake_channel(5)
        member = fake_member(
            guild=fake_guild(channels=[channel]), send_side_effect=forbidden()
        )
        cog = self.make_cog()
        self.assertTrue(await cog._send_welcome(member))
        channel.send.assert_awaited_once()
        kwargs = channel.send.call_args.kwargs
        self.assertIn("<@4242>", kwargs["content"])
        self.assertIsInstance(kwargs["view"], ob.HelpTourView)

    async def test_bot_uye_atlanir(self):
        member = fake_member(bot=True)
        cog = self.make_cog()
        await cog.on_member_join(member)
        member.send.assert_not_called()

    async def test_kapatma_anahtari(self):
        member = fake_member()
        cog = self.make_cog()
        original = ev_ob.WELCOME_ENABLED
        try:
            ev_ob.WELCOME_ENABLED = False
            await cog.on_member_join(member)
        finally:
            ev_ob.WELCOME_ENABLED = original
        member.send.assert_not_called()


class TestTurCommand(unittest.IsolatedAsyncioTestCase):
    async def test_tur_komutu_panel_gonderir(self):
        bot = MagicMock()
        cog = cmd_ob.Onboarding(bot)
        ctx = MagicMock()
        ctx.author.id = 777
        sent = MagicMock()
        ctx.send = AsyncMock(return_value=sent)
        # G6: tur hibrit komut; handler once ctx.defer cagirir, slash yolunda
        # interaction.followup.send kullanir. Prefix yolu test ediliyor:
        # defer awaitable + interaction None olmali.
        ctx.defer = AsyncMock()
        ctx.interaction = None
        await cmd_ob.Onboarding.tur.callback(cog, ctx)
        ctx.send.assert_awaited_once()
        kwargs = ctx.send.call_args.kwargs
        self.assertIsInstance(kwargs["view"], ob.HelpTourView)
        self.assertEqual(kwargs["view"].owner_id, 777)

    def test_yeni_slash_komutu_yok(self):
        # 100 global slash limiti: tur yalnizca prefix komutudur.
        app_cmds = getattr(cmd_ob.Onboarding, "__cog_app_commands__", [])
        self.assertEqual(list(app_cmds), [])


if __name__ == "__main__":
    unittest.main()
