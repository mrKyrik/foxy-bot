"""core/embed.py EmbedBuilder doğrudan birim testleri.

Gerçek discord.py Embed nesnesi kullanılır (mock yok); mevcut test
desenine uygun unittest tabanlıdır.
"""

import datetime
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

from core.embed import EmbedBuilder  # noqa: E402


class TestEmbedBuilderDefaults(unittest.TestCase):
    def test_default_color_is_blurple(self):
        embed = EmbedBuilder().build()
        self.assertEqual(embed.color, discord.Color.blurple())
        assert embed.color is not None
        self.assertEqual(embed.color.value, 0x5865F2)

    def test_default_title_and_description_are_none(self):
        embed = EmbedBuilder().build()
        self.assertIsNone(embed.title)
        self.assertIsNone(embed.description)

    def test_constructor_title_description_color_pass_through(self):
        embed = EmbedBuilder(
            title="Başlık",
            description="Açıklama",
            color=discord.Color.green(),
        ).build()
        self.assertEqual(embed.title, "Başlık")
        self.assertEqual(embed.description, "Açıklama")
        self.assertEqual(embed.color, discord.Color.green())

    def test_unset_proxies_are_empty_not_none(self):
        embed = EmbedBuilder().build()
        self.assertIsNone(embed.author.name)
        self.assertIsNone(embed.footer.text)
        self.assertIsNone(embed.thumbnail.url)
        self.assertIsNone(embed.image.url)
        self.assertEqual(embed.fields, [])


class TestEmbedBuilderSetters(unittest.TestCase):
    def test_set_author_full(self):
        embed = (
            EmbedBuilder()
            .set_author(
                name="Yazar",
                icon_url="https://example.com/icon.png",
                url="https://example.com/author",
            )
            .build()
        )
        self.assertEqual(embed.author.name, "Yazar")
        self.assertEqual(embed.author.icon_url, "https://example.com/icon.png")
        self.assertEqual(embed.author.url, "https://example.com/author")

    def test_set_author_defaults_icon_and_url_none(self):
        embed = EmbedBuilder().set_author(name="Yalnız İsim").build()
        self.assertEqual(embed.author.name, "Yalnız İsim")
        self.assertIsNone(embed.author.icon_url)
        self.assertIsNone(embed.author.url)

    def test_set_thumbnail(self):
        embed = (
            EmbedBuilder()
            .set_thumbnail("https://example.com/thumb.png")
            .build()
        )
        self.assertEqual(embed.thumbnail.url, "https://example.com/thumb.png")

    def test_set_image(self):
        embed = EmbedBuilder().set_image("https://example.com/img.png").build()
        self.assertEqual(embed.image.url, "https://example.com/img.png")

    def test_set_footer_full(self):
        embed = (
            EmbedBuilder()
            .set_footer(
                text="Alt bilgi",
                icon_url="https://example.com/footer.png",
            )
            .build()
        )
        self.assertEqual(embed.footer.text, "Alt bilgi")
        self.assertEqual(embed.footer.icon_url, "https://example.com/footer.png")

    def test_set_footer_default_icon_none(self):
        embed = EmbedBuilder().set_footer(text="Sadece metin").build()
        self.assertEqual(embed.footer.text, "Sadece metin")
        self.assertIsNone(embed.footer.icon_url)

    def test_set_color(self):
        embed = EmbedBuilder().set_color(discord.Color.red()).build()
        self.assertEqual(embed.color, discord.Color.red())
        assert embed.color is not None
        self.assertEqual(embed.color.value, 0xE74C3C)


class TestEmbedBuilderFields(unittest.TestCase):
    def test_add_field_default_inline_is_false(self):
        embed = EmbedBuilder().add_field(name="Alan", value="Değer").build()
        self.assertEqual(len(embed.fields), 1)
        self.assertEqual(embed.fields[0].name, "Alan")
        self.assertEqual(embed.fields[0].value, "Değer")
        self.assertIs(embed.fields[0].inline, False)

    def test_add_field_explicit_inline_true(self):
        embed = (
            EmbedBuilder()
            .add_field(name="Alan", value="Değer", inline=True)
            .build()
        )
        self.assertIs(embed.fields[0].inline, True)

    def test_add_field_preserves_order(self):
        embed = (
            EmbedBuilder()
            .add_field(name="Bir", value="1")
            .add_field(name="İki", value="2", inline=True)
            .add_field(name="Üç", value="3")
            .build()
        )
        self.assertEqual([f.name for f in embed.fields], ["Bir", "İki", "Üç"])
        self.assertEqual([f.value for f in embed.fields], ["1", "2", "3"])


class TestEmbedBuilderTimestamp(unittest.TestCase):
    def test_set_timestamp_explicit_aware_dt(self):
        dt = datetime.datetime(2026, 12, 11, 12, 0, 0, tzinfo=datetime.timezone.utc)
        embed = EmbedBuilder().set_timestamp(dt).build()
        self.assertEqual(embed.timestamp, dt)

    def test_set_timestamp_no_arg_falls_back_to_now_utc(self):
        before = datetime.datetime.now(datetime.timezone.utc)
        embed = EmbedBuilder().set_timestamp().build()
        after = datetime.datetime.now(datetime.timezone.utc)
        ts = embed.timestamp
        assert ts is not None
        self.assertGreaterEqual(ts, before)
        self.assertLessEqual(ts, after)
        self.assertEqual(ts.utcoffset(), datetime.timedelta(0))

    def test_set_timestamp_none_falls_back_to_now_utc(self):
        before = datetime.datetime.now(datetime.timezone.utc)
        embed = EmbedBuilder().set_timestamp(None).build()
        after = datetime.datetime.now(datetime.timezone.utc)
        ts = embed.timestamp
        assert ts is not None
        self.assertGreaterEqual(ts, before)
        self.assertLessEqual(ts, after)
        self.assertEqual(ts.utcoffset(), datetime.timedelta(0))


class TestEmbedBuilderBuildAndChaining(unittest.TestCase):
    def test_build_returns_real_discord_embed(self):
        builder = EmbedBuilder(title="T")
        embed = builder.build()
        self.assertIsInstance(embed, discord.Embed)

    def test_build_returns_the_live_internal_embed(self):
        builder = EmbedBuilder(title="T")
        self.assertIs(builder.build(), builder.embed)
        self.assertIs(builder.build(), builder.build())

    def test_every_setter_returns_self(self):
        builder = EmbedBuilder()
        dt = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
        self.assertIs(builder.set_author(name="A"), builder)
        self.assertIs(builder.set_thumbnail("https://example.com/t.png"), builder)
        self.assertIs(builder.set_image("https://example.com/i.png"), builder)
        self.assertIs(builder.set_footer(text="F"), builder)
        self.assertIs(builder.add_field(name="N", value="V"), builder)
        self.assertIs(builder.set_timestamp(dt), builder)
        self.assertIs(builder.set_timestamp(), builder)
        self.assertIs(builder.set_color(discord.Color.blue()), builder)

    def test_full_fluent_chain(self):
        dt = datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc)
        embed = (
            EmbedBuilder(title="Başarılı", description="İşlem tamam.")
            .set_author(name="Bot", icon_url="https://example.com/a.png")
            .set_thumbnail("https://example.com/thumb.png")
            .set_image("https://example.com/img.png")
            .set_footer(text="Azalea Bot")
            .add_field(name="Kullanıcı", value="Emir")
            .add_field(name="Durum", value="OK", inline=True)
            .set_timestamp(dt)
            .set_color(discord.Color.green())
            .build()
        )
        self.assertIsInstance(embed, discord.Embed)
        self.assertEqual(embed.title, "Başarılı")
        self.assertEqual(embed.description, "İşlem tamam.")
        self.assertEqual(embed.color, discord.Color.green())
        self.assertEqual(embed.author.name, "Bot")
        self.assertEqual(embed.thumbnail.url, "https://example.com/thumb.png")
        self.assertEqual(embed.image.url, "https://example.com/img.png")
        self.assertEqual(embed.footer.text, "Azalea Bot")
        self.assertEqual([f.name for f in embed.fields], ["Kullanıcı", "Durum"])
        self.assertEqual(embed.timestamp, dt)


if __name__ == "__main__":
    unittest.main()
