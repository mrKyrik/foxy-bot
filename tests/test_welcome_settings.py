"""UX-FIX7 (F9/E15) customizable welcome setting tests.

Scope: when there is no setting, the old fixed text/automatic channel exactly; when there is one,
a custom text (with placeholders) + the selected channel; the DB accessors; the setup panel's
11th system "Karsilama"; _ensure idempotency.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import core.onboarding as ob  # noqa: E402
import Events.onboarding as ev_ob  # noqa: E402
from Commands.administration.setup import (  # noqa: E402
    SetupDropdown,
    WelcomeMessageModal,
    WelcomeSetupView,
)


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


def fake_member(guild=None):
    member = SimpleNamespace()
    member.id = 4242
    member.bot = False
    member.display_name = "yeniuye"
    member.mention = "<@4242>"
    member.guild = guild or fake_guild()
    member.send = AsyncMock()
    return member


def fake_interaction(guild_id=999):
    return SimpleNamespace(
        user=SimpleNamespace(id=111),
        guild=SimpleNamespace(id=guild_id),
        locale="tr",
        response=SimpleNamespace(defer=AsyncMock(), edit_message=AsyncMock(), send_message=AsyncMock()),
        edit_original_response=AsyncMock(),
    )


class TestWelcomeEmbedText(unittest.TestCase):
    def test_ayar_yoksa_sabit_metin_birebir(self):
        default = ob.build_welcome_embed("yeniuye", "Test Sunucusu")
        explicit_empty = ob.build_welcome_embed(
            "yeniuye", "Test Sunucusu", custom_message="   "
        )
        self.assertEqual(default.description, explicit_empty.description)
        self.assertIn("Kumiho", default.description)
        self.assertIn("Test Sunucusu", default.title)

    def test_ozel_metin_ve_yer_tutucular(self):
        embed = ob.build_welcome_embed(
            "yeniuye", "Test Sunucusu",
            custom_message="Hoş geldin {mention} ({member}) — {guild}!",
            mention="<@4242>",
        )
        # CONF-3: the guild text stays verbatim as the prefix; the localized
        # first-steps guidance block is appended after it.
        self.assertTrue(embed.description.startswith("Hoş geldin <@4242> (yeniuye) — Test Sunucusu!"))
        self.assertIn("/tur", embed.description)
        self.assertIn("/language", embed.description)

    def test_bilinmeyen_suslu_parantez_cokmez(self):
        embed = ob.build_welcome_embed(
            "yeniuye", "G", custom_message="selam {bilinmeyen} {}"
        )
        # CONF-3: unknown braces stay untouched in the custom prefix.
        self.assertTrue(embed.description.startswith("selam {bilinmeyen} {}"))


class TestPickWelcomeChannelWithSetting(unittest.TestCase):
    def test_ayarli_kanal_sistemden_once(self):
        system = fake_channel(1)
        configured = fake_channel(7)
        guild = fake_guild(system=system, channels=[configured])
        self.assertIs(ob.pick_welcome_channel(guild, "7"), configured)

    def test_ayarli_kanal_yazilamazsa_otomatige_duser(self):
        system = fake_channel(1)
        configured = fake_channel(7, writable=False)
        guild = fake_guild(system=system, channels=[configured])
        self.assertIs(ob.pick_welcome_channel(guild, "7"), system)

    def test_bilinmeyen_ayarli_id_otomatige_duser(self):
        system = fake_channel(1)
        guild = fake_guild(system=system, channels=[fake_channel(2)])
        self.assertIs(ob.pick_welcome_channel(guild, "404404"), system)

    def test_ayarsiz_eski_davranis(self):
        system = fake_channel(1)
        guild = fake_guild(system=system, channels=[fake_channel(2)])
        self.assertIs(ob.pick_welcome_channel(guild), system)
        self.assertIs(ob.pick_welcome_channel(guild, None), system)


class TestFetchWelcomeSettings(unittest.IsolatedAsyncioTestCase):
    async def test_accessor_tuple(self):
        db = SimpleNamespace(get_welcome_settings=AsyncMock(return_value=("7", "metin")))
        self.assertEqual(await ob.fetch_welcome_settings(db, 999), ("7", "metin"))

    async def test_ayar_yoksa_none_cifti(self):
        db = SimpleNamespace(get_welcome_settings=AsyncMock(return_value=None))
        self.assertEqual(await ob.fetch_welcome_settings(db, 999), (None, None))

    async def test_db_yok_ve_hata_varsayilana_duser(self):
        self.assertEqual(await ob.fetch_welcome_settings(None, 999), (None, None))
        db = SimpleNamespace(
            get_welcome_settings=AsyncMock(side_effect=RuntimeError("tablo yok"))
        )
        self.assertEqual(await ob.fetch_welcome_settings(db, 999), (None, None))

    async def test_accessor_yoksa_fetchone_sozluk_satiri(self):
        db = SimpleNamespace(fetchone=AsyncMock(return_value={
            "welcome_channel_id": "7", "welcome_message": "  ",
        }))
        self.assertEqual(await ob.fetch_welcome_settings(db, 999), ("7", None))


class TestWelcomeFlowWithSettings(unittest.IsolatedAsyncioTestCase):
    def make_cog(self, db):
        return ev_ob.OnboardingEvents(SimpleNamespace(db=db))

    async def test_ayarli_kanala_ozel_metin_gider_dm_atlanir(self):
        configured = fake_channel(7)
        guild = fake_guild(channels=[configured])
        member = fake_member(guild=guild)
        db = SimpleNamespace(get_welcome_settings=AsyncMock(
            return_value=("7", "Hoş geldin {member}!")
        ))
        cog = self.make_cog(db)
        self.assertTrue(await cog._send_welcome(member))
        member.send.assert_not_called()
        configured.send.assert_awaited_once()
        embed = configured.send.call_args.kwargs["embed"]
        self.assertTrue(embed.description.startswith("Hoş geldin yeniuye!"))

    async def test_kanal_ayari_yoksa_dm_ozel_metinle(self):
        guild = fake_guild(channels=[fake_channel(5)])
        member = fake_member(guild=guild)
        db = SimpleNamespace(get_welcome_settings=AsyncMock(
            return_value=(None, "DM ozel metni")
        ))
        cog = self.make_cog(db)
        self.assertTrue(await cog._send_welcome(member))
        embed = member.send.call_args.kwargs["embed"]
        self.assertTrue(embed.description.startswith("DM ozel metni"))

    async def test_bayat_kanal_ayari_dm_acikken_kaybettirmez(self):
        guild = fake_guild(channels=[fake_channel(5)])
        member = fake_member(guild=guild)
        db = SimpleNamespace(get_welcome_settings=AsyncMock(
            return_value=("404404", None)
        ))
        cog = self.make_cog(db)
        self.assertTrue(await cog._send_welcome(member))
        member.send.assert_awaited_once()


class TestDatabaseAccessors(unittest.IsolatedAsyncioTestCase):
    def make_db(self):
        from core.database import Database

        db = Database.__new__(Database)
        db.execute = AsyncMock()
        db.fetchone = AsyncMock(return_value={
            "welcome_channel_id": "7", "welcome_message": "merhaba",
        })
        return db

    async def test_get_ve_set(self):
        db = self.make_db()
        self.assertEqual(await db.get_welcome_settings(999), ("7", "merhaba"))
        await db.set_welcome_settings(999, "7", "  ozel  ")
        args = db.execute.call_args.args
        self.assertIn("INSERT OR REPLACE INTO welcome_settings", args[0])
        self.assertEqual(args[1:], ("999", "7", "ozel"))

    async def test_set_bos_degerler_null(self):
        db = self.make_db()
        await db.set_welcome_settings(999, "", "   ")
        self.assertEqual(db.execute.call_args.args[1:], ("999", None, None))

    async def test_ensure_hatada_rais_etmez(self):
        db = self.make_db()
        db.execute = AsyncMock(side_effect=Exception("ORA-00955 name is already used"))
        await db._ensure_welcome_settings()  # 00955 is swallowed
        db.execute = AsyncMock(side_effect=RuntimeError("baska hata"))
        await db._ensure_welcome_settings()  # other errors also do not block startup


class TestWelcomeSetupPanel(unittest.IsolatedAsyncioTestCase):
    def make_bot(self):
        db = SimpleNamespace(
            set_welcome_settings=AsyncMock(),
            execute=AsyncMock(),
        )
        return SimpleNamespace(db=db), db

    def test_dropdown_14_sistem_var(self):
        dropdown = SetupDropdown(MagicMock())
        values = [o.value for o in dropdown.options]
        self.assertIn("welcome", values)
        self.assertEqual(len(values), 14)  # GAP-B2: 14th category (verify)
        self.assertIn("permissions", values)  # FIX-R8-A1: 12th category
        self.assertIn("roles", values)  # GAP-1: 13th category
        self.assertIn("verify", values)  # GAP-B2: 14th category

    def test_panel_embed_mevcut_ayari_gosterir(self):
        bot, _db = self.make_bot()
        view = WelcomeSetupView(bot, channel_id="7", custom_message="selam {member}")
        desc = view.build_embed().description
        self.assertIn("<#7>", desc)
        self.assertIn("selam {member}", desc)
        self.assertFalse(view.dirty)

    def test_panel_embed_varsayilanlari_gosterir(self):
        bot, _db = self.make_bot()
        desc = WelcomeSetupView(bot).build_embed().description
        self.assertIn("Otomatik", desc)
        self.assertIn("Varsayılan", desc)

    async def test_otomatik_kanal_butonu(self):
        bot, _db = self.make_bot()
        view = WelcomeSetupView(bot, channel_id="7")
        interaction = fake_interaction()
        await view.use_automatic_channel(interaction)
        self.assertIsNone(view.channel_id)
        self.assertTrue(view.dirty)
        interaction.response.edit_message.assert_awaited_once()

    async def test_kaydet_ayari_yazar(self):
        bot, db = self.make_bot()
        view = WelcomeSetupView(bot, channel_id="7", custom_message="ozel")
        view.dirty = True
        interaction = fake_interaction()
        await view.save_setup(interaction)
        db.set_welcome_settings.assert_awaited_once_with("999", "7", "ozel")
        embed = interaction.edit_original_response.call_args.kwargs["embed"]
        self.assertIn("<#7>", embed.description)

    async def test_modal_metin_panel_durumuna_yansir(self):
        bot, _db = self.make_bot()
        view = WelcomeSetupView(bot)
        modal = WelcomeMessageModal(view)
        try:
            modal.message_input.value = "  yeni metin  "
        except Exception:
            modal.message_input._value = "  yeni metin  "
        interaction = fake_interaction()
        await modal.on_submit(interaction)
        self.assertEqual(view.custom_message, "yeni metin")
        self.assertTrue(view.dirty)
        self.assertFalse(view._save_button.disabled)


if __name__ == "__main__":
    unittest.main()
