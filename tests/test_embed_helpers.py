"""core/embed.py helpers (bot_thumbnail / standard_embed / usage_embed).

A real discord.py Embed object is used (no mock); unittest-based, following
the existing test pattern. EmbedBuilder primitives live in
tests/test_embed_builder.py and are not repeated here.
"""

import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

from core.embed import (  # noqa: E402
    BOT_NAME,
    bot_thumbnail,
    standard_embed,
    usage_embed,
)

AVATAR_URL = "https://cdn.example.com/avatar.png"


def _bot(user):
    return SimpleNamespace(user=user)


class TestBotThumbnail(unittest.TestCase):
    def test_bot_without_user_attribute_returns_none(self):
        self.assertIsNone(bot_thumbnail(object()))

    def test_bot_none_returns_none(self):
        self.assertIsNone(bot_thumbnail(None))

    def test_user_none_returns_none(self):
        # Can be called before the bot has logged in (client.user is None).
        self.assertIsNone(bot_thumbnail(_bot(None)))

    def test_user_without_display_avatar_returns_none(self):
        self.assertIsNone(bot_thumbnail(_bot(SimpleNamespace())))

    def test_display_avatar_none_returns_none(self):
        user = SimpleNamespace(display_avatar=None)
        self.assertIsNone(bot_thumbnail(_bot(user)))

    def test_avatar_without_url_returns_none(self):
        user = SimpleNamespace(display_avatar=SimpleNamespace())
        self.assertIsNone(bot_thumbnail(_bot(user)))

    def test_avatar_url_is_returned(self):
        user = SimpleNamespace(
            display_avatar=SimpleNamespace(url=AVATAR_URL)
        )
        self.assertEqual(bot_thumbnail(_bot(user)), AVATAR_URL)


class TestStandardEmbedDefaults(unittest.TestCase):
    def test_default_color_is_blurple(self):
        embed = standard_embed("Başlık")
        self.assertEqual(embed.color, discord.Color.blurple())
        assert embed.color is not None
        self.assertEqual(embed.color.value, 0x5865F2)

    def test_explicit_color_none_falls_back_to_blurple(self):
        embed = standard_embed("Başlık", color=None)
        self.assertEqual(embed.color, discord.Color.blurple())

    def test_explicit_color_overrides_default(self):
        embed = standard_embed("Başlık", color=discord.Color.green())
        self.assertEqual(embed.color, discord.Color.green())

    def test_bot_name_constant(self):
        self.assertEqual(BOT_NAME, "Kumiho")

    def test_default_footer_is_bot_name(self):
        embed = standard_embed("Başlık")
        self.assertEqual(embed.footer.text, BOT_NAME)
        self.assertEqual(embed.footer.text, "Kumiho")

    def test_explicit_footer_overrides_default(self):
        embed = standard_embed("Başlık", footer="Özel Alt Bilgi")
        self.assertEqual(embed.footer.text, "Özel Alt Bilgi")

    def test_empty_footer_falls_back_to_bot_name(self):
        embed = standard_embed("Başlık", footer="")
        self.assertEqual(embed.footer.text, BOT_NAME)

    def test_title_and_description_pass_through(self):
        embed = standard_embed("Başlık", "Açıklama metni")
        self.assertEqual(embed.title, "Başlık")
        self.assertEqual(embed.description, "Açıklama metni")

    def test_timestamp_is_set(self):
        embed = standard_embed("Başlık")
        self.assertIsNotNone(embed.timestamp)


class TestStandardEmbedThumbnail(unittest.TestCase):
    def test_thumbnail_url_none_leaves_thumbnail_unset(self):
        embed = standard_embed("Başlık", thumbnail_url=None)
        self.assertIsNone(embed.thumbnail.url)

    def test_thumbnail_url_omitted_leaves_thumbnail_unset(self):
        embed = standard_embed("Başlık")
        self.assertIsNone(embed.thumbnail.url)

    def test_empty_thumbnail_url_leaves_thumbnail_unset(self):
        embed = standard_embed("Başlık", thumbnail_url="")
        self.assertIsNone(embed.thumbnail.url)

    def test_thumbnail_url_is_set_when_given(self):
        embed = standard_embed("Başlık", thumbnail_url=AVATAR_URL)
        self.assertEqual(embed.thumbnail.url, AVATAR_URL)


class TestUsageEmbed(unittest.TestCase):
    def test_default_description_is_used(self):
        embed = usage_embed("!ban @kullanıcı [sebep]")
        self.assertEqual(embed.description, "Komut şu şekilde kullanılır:")

    def test_description_override_is_used(self):
        embed = usage_embed(
            "!ban @kullanıcı [sebep]",
            description="Önce bir kullanıcı seçmelisin:",
        )
        self.assertEqual(embed.description, "Önce bir kullanıcı seçmelisin:")

    def test_empty_description_falls_back_to_default(self):
        embed = usage_embed("!ban", description="")
        self.assertEqual(embed.description, "Komut şu şekilde kullanılır:")

    def test_title_color_footer_and_usage_field(self):
        embed = usage_embed("!ban @kullanıcı")
        self.assertEqual(embed.title, "ℹ️ Kullanım")
        self.assertEqual(embed.color, discord.Color.orange())
        self.assertEqual(embed.footer.text, f"{BOT_NAME} • Yardım")
        self.assertEqual(len(embed.fields), 1)
        self.assertEqual(embed.fields[0].name, "Komut")
        self.assertEqual(embed.fields[0].value, "`!ban @kullanıcı`")
        self.assertIs(embed.fields[0].inline, False)

    def test_thumbnail_url_passes_through(self):
        embed = usage_embed("!ban", thumbnail_url=AVATAR_URL)
        self.assertEqual(embed.thumbnail.url, AVATAR_URL)
        embed = usage_embed("!ban", thumbnail_url=None)
        self.assertIsNone(embed.thumbnail.url)


if __name__ == "__main__":
    unittest.main()
