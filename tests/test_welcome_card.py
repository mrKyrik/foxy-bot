"""flow16 welcome/goodbye image-card tests (no live Discord).

Renderer smoke (tiny generated background + fake avatar bytes, Turkish
greeting path), the ``Data/welcome_cards`` storage contract, and the
activation matrix with fake bot/db/member/channel:
active -> file attachment (no embed), inactive -> current embed path,
render failure -> embed fallback, goodbye disabled -> nothing sent.
"""

import io
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from PIL import Image  # noqa: E402

import core.welcome_card as wc  # noqa: E402
import Events.onboarding as ev_ob  # noqa: E402


def _png_bytes(size=(64, 48), color=(30, 90, 160, 255)):
    buf = io.BytesIO()
    Image.new("RGBA", size, color).save(buf, format="PNG")
    return buf.getvalue()


def fake_channel(cid=5):
    ch = MagicMock()
    ch.id = cid
    ch.permissions_for.return_value = SimpleNamespace(send_messages=True, embed_links=True)
    ch.send = AsyncMock()
    return ch


def fake_guild(channel):
    guild = SimpleNamespace()
    guild.id = 999
    guild.name = "Test Sunucusu"
    guild.me = MagicMock()
    guild.system_channel = None
    guild.text_channels = [channel]
    guild.member_count = 42
    return guild


def fake_member(guild):
    member = SimpleNamespace()
    member.id = 4242
    member.bot = False
    member.display_name = "Şğüöçı Üye"
    member.mention = "<@4242>"
    member.name = "uye"
    member.guild = guild
    member.send = AsyncMock()
    return member


class TestRendererSmoke(unittest.TestCase):
    def setUp(self):
        # Upload handlers legitimately lower PIL's global decompression-bomb
        # limit to 10MP in-process; renderer tests must not inherit it
        # (full-suite order pollution). Save, disable, restore afterwards.
        from PIL import Image as _PILImage
        self._prior_pixels = _PILImage.MAX_IMAGE_PIXELS
        _PILImage.MAX_IMAGE_PIXELS = None

    def tearDown(self):
        from PIL import Image as _PILImage
        _PILImage.MAX_IMAGE_PIXELS = self._prior_pixels

    def test_turkish_greeting_png_signature_and_dimensions(self):
        data = wc.render_welcome_card(
            background=_png_bytes(),
            avatar_bytes=_png_bytes((32, 32), (255, 180, 0, 255)),
            display_name="Şğüöçı Üye",
            user_id=4242,
            member_count=42,
            greeting_phrase="Hoş geldin Şğüöçı!",
            direction="welcome",
            locale="tr",
        )
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        with Image.open(io.BytesIO(data)) as img:
            self.assertEqual(img.size, (wc.CARD_WIDTH, wc.CARD_HEIGHT))
            self.assertEqual(img.format, "PNG")

    def test_locale_default_goodbye_and_oversize_clamp(self):
        data = wc.render_welcome_card(
            background=_png_bytes((6000, 4000)),
            avatar_bytes=_png_bytes((32, 32)),
            display_name="uye",
            user_id="7",
            member_count=3,
            greeting_phrase=None,
            direction="goodbye",
            locale="tr",
            width=99999,
            height=99999,
        )
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        with Image.open(io.BytesIO(data)) as img:
            self.assertEqual(img.size, (wc.MAX_CARD_DIMENSION, wc.MAX_CARD_DIMENSION))

    def test_all_locale_card_keys_exist(self):
        import json

        for loc in ("tr", "en", "de", "fr", "es"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as f:
                events = json.load(f)["events"]
            for card in ("welcome_card", "goodbye_card"):
                for key in ("greeting", "user_id", "member_count"):
                    self.assertTrue(events[card][key].strip(), (loc, card, key))


class TestStorageContract(unittest.TestCase):
    def test_sidecar_roundtrip_and_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = wc.welcome_cards_dir(tmp)
            directory.mkdir(parents=True)
            bg = directory / "bg-999.png"
            bg.write_bytes(_png_bytes())

            saved = wc.save_card_config(
                999,
                {
                    "welcome_enabled": True,
                    "goodbye_enabled": None,
                    "welcome_phrase": "Hoş geldin!",
                    "goodbye_phrase": None,
                    "unexpected": "dropped",
                },
                base_dir=tmp,
            )
            self.assertEqual(
                set(saved),
                {"welcome_enabled", "goodbye_enabled", "welcome_phrase", "goodbye_phrase"},
            )
            self.assertEqual(wc.sidecar_path(999, tmp).name, "bg-999.json")
            config = wc.load_card_config(999, base_dir=tmp)
            self.assertEqual(config, saved)
            self.assertEqual(wc.find_background(999, tmp), bg)
            self.assertTrue(wc.card_active(config, bg, "welcome"))
            self.assertFalse(wc.card_active(config, bg, "goodbye"))  # null flag = off
            self.assertFalse(wc.card_active(config, None, "welcome"))

    def test_missing_sidecar_is_all_null(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                wc.load_card_config(123, base_dir=tmp),
                {
                    "welcome_enabled": None,
                    "goodbye_enabled": None,
                    "welcome_phrase": None,
                    "goodbye_phrase": None,
                },
            )


class TestActivationMatrix(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._env = patch.dict(os.environ, {"WELCOME_CARDS_DIR": self._tmp.name})
        self._env.start()
        self.addCleanup(self._env.stop)
        wc.clear_background_cache()
        self.addCleanup(wc.clear_background_cache)
        directory = wc.welcome_cards_dir()
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "bg-999.png").write_bytes(_png_bytes((800, 400)))
        self.channel = fake_channel()
        self.guild = fake_guild(self.channel)
        self.member = fake_member(self.guild)
        self.cog = ev_ob.OnboardingEvents(SimpleNamespace(db=None))

    def _config(self, **overrides):
        config = {
            "welcome_enabled": True,
            "goodbye_enabled": True,
            "welcome_phrase": None,
            "goodbye_phrase": None,
        }
        config.update(overrides)
        wc.save_card_config(999, config)

    async def test_card_active_sends_file_attachment_no_embed(self):
        self._config()
        self.assertTrue(await self.cog._send_welcome(self.member))
        self.channel.send.assert_awaited_once()
        kwargs = self.channel.send.call_args.kwargs
        self.assertIn("file", kwargs)
        self.assertNotIn("embed", kwargs)
        self.assertIn("<@4242>", kwargs["content"])  # ping line kept
        self.assertEqual(kwargs["file"].filename, "welcome-4242.png")
        self.member.send.assert_not_called()

    async def test_card_inactive_sends_current_embed_unchanged(self):
        self._config(welcome_enabled=False)
        self.assertTrue(await self.cog._send_welcome(self.member))
        self.member.send.assert_awaited_once()
        kwargs = self.member.send.call_args.kwargs
        self.assertIn("embed", kwargs)
        self.assertNotIn("file", kwargs)
        self.channel.send.assert_not_called()

    async def test_render_failure_falls_back_to_embed(self):
        self._config()
        with patch.object(wc, "render_welcome_card", side_effect=RuntimeError("boom")):
            self.assertTrue(await self.cog._send_welcome(self.member))
        self.member.send.assert_awaited_once()
        self.assertIn("embed", self.member.send.call_args.kwargs)
        self.channel.send.assert_not_called()

    async def test_goodbye_disabled_sends_nothing(self):
        self._config(goodbye_enabled=False)
        await self.cog.on_member_remove(self.member)
        self.channel.send.assert_not_called()
        self.member.send.assert_not_called()

    async def test_goodbye_enabled_sends_file(self):
        self._config()
        await self.cog.on_member_remove(self.member)
        self.channel.send.assert_awaited_once()
        kwargs = self.channel.send.call_args.kwargs
        self.assertIn("file", kwargs)
        self.assertEqual(kwargs["file"].filename, "goodbye-4242.png")


if __name__ == "__main__":
    unittest.main()
