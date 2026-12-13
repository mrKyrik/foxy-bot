"""core/embeds.py — tests for the _build branches and palette helpers.

Scope (branches that previously had no tests):
  • fields: 2-element (inline defaults to False) and 3-element (explicit inline)
  • author: display_name / display_avatar and their fallbacks
  • thumbnail / image
  • footer / command defaults
  • warning / info / neutral / economy (+success/error) emoji + colour palette
Production code is unchanged; this file only pins the behaviour.
"""

import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.embeds import (  # noqa: E402
    ECONOMY_COLOR,
    ERROR_COLOR,
    INFO_COLOR,
    NEUTRAL_COLOR,
    SUCCESS_COLOR,
    WARNING_COLOR,
    _build,
    economy,
    error,
    info,
    neutral,
    success,
    warning,
)

THUMB = "https://cdn.example.com/thumb.png"
IMG = "https://cdn.example.com/image.png"
AVATAR = "https://cdn.example.com/avatar.png"


def _fields(embed):
    return [(f.name, f.value, f.inline) for f in embed.fields]


class FakeUser:
    """A user carrying no display_name/display_avatar (str fallback)."""

    def __init__(self, text):
        self._text = text

    def __str__(self):
        return self._text


class TestPaletteHelpers(unittest.TestCase):
    def test_success_emoji_and_color(self):
        e = success("Bakiye", "açıklama")
        self.assertEqual(e.title, "✅ Bakiye")
        self.assertEqual(e.description, "açıklama")
        self.assertEqual(e.color.value, SUCCESS_COLOR)
        self.assertEqual(SUCCESS_COLOR, 0x2ECC71)

    def test_error_emoji_and_color(self):
        e = error("Hata")
        self.assertEqual(e.title, "❌ Hata")
        self.assertIsNone(e.description)
        self.assertEqual(e.color.value, ERROR_COLOR)
        self.assertEqual(ERROR_COLOR, 0xE74C3C)

    def test_warning_emoji_and_color(self):
        e = warning("Dikkat", "kontrol et")
        self.assertEqual(e.title, "⚠️ Dikkat")
        self.assertEqual(e.description, "kontrol et")
        self.assertEqual(e.color.value, WARNING_COLOR)
        self.assertEqual(WARNING_COLOR, 0xE67E22)

    def test_info_emoji_and_color(self):
        e = info("Bilgi")
        self.assertEqual(e.title, "ℹ️ Bilgi")
        self.assertEqual(e.color.value, INFO_COLOR)
        self.assertEqual(INFO_COLOR, 0x5865F2)

    def test_neutral_emoji_and_color(self):
        e = neutral("Not", "sıradan")
        self.assertEqual(e.title, "• Not")
        self.assertEqual(e.description, "sıradan")
        self.assertEqual(e.color.value, NEUTRAL_COLOR)
        self.assertEqual(NEUTRAL_COLOR, 0x95A5A6)

    def test_economy_emoji_and_color(self):
        e = economy("Bakiye", "+100")
        self.assertEqual(e.title, "💰 Bakiye")
        self.assertEqual(e.description, "+100")
        self.assertEqual(e.color.value, ECONOMY_COLOR)
        self.assertEqual(ECONOMY_COLOR, 0xF1C40F)

    def test_all_helpers_have_timestamp_and_default_footer(self):
        for helper in (success, error, warning, info, neutral, economy):
            with self.subTest(helper=helper.__name__):
                e = helper("T")
                self.assertIsNotNone(e.timestamp)
                self.assertEqual(e.footer.text, "Kumiho")
                self.assertIsNone(e.author.name)
                self.assertEqual(_fields(e), [])


class TestFields(unittest.TestCase):
    def test_two_element_field_defaults_inline_false(self):
        e = success("T", fields=[("Ad", "Değer")])
        self.assertEqual(_fields(e), [("Ad", "Değer", False)])

    def test_three_element_field_inline_true(self):
        e = info("T", fields=[("Ad", "Değer", True)])
        self.assertEqual(_fields(e), [("Ad", "Değer", True)])

    def test_three_element_field_inline_false_explicit(self):
        e = warning("T", fields=[("Ad", "Değer", False)])
        self.assertEqual(_fields(e), [("Ad", "Değer", False)])

    def test_mixed_fields_preserve_order(self):
        e = economy(
            "T",
            fields=[("A", "1"), ("B", "2", True), ("C", "3", False), ("D", "4")],
        )
        self.assertEqual(
            _fields(e),
            [("A", "1", False), ("B", "2", True), ("C", "3", False), ("D", "4", False)],
        )

    def test_no_fields_is_empty(self):
        self.assertEqual(_fields(neutral("T")), [])


class TestAuthor(unittest.TestCase):
    def test_display_name_and_avatar_url(self):
        author = SimpleNamespace(
            display_name="Emir",
            display_avatar=SimpleNamespace(url=AVATAR),
        )
        e = success("T", author=author)
        self.assertEqual(e.author.name, "Emir")
        self.assertEqual(e.author.icon_url, AVATAR)

    def test_fallback_to_str_when_no_display_name(self):
        e = success("T", author=FakeUser("fake-user"))
        self.assertEqual(e.author.name, "fake-user")

    def test_no_display_avatar_gives_no_icon(self):
        e = success("T", author=FakeUser("fake-user"))
        self.assertIsNone(e.author.icon_url)

    def test_display_avatar_none_gives_no_icon(self):
        author = SimpleNamespace(display_name="Emir", display_avatar=None)
        e = success("T", author=author)
        self.assertEqual(e.author.name, "Emir")
        self.assertIsNone(e.author.icon_url)

    def test_display_avatar_without_url_gives_no_icon(self):
        author = SimpleNamespace(display_name="Emir", display_avatar=SimpleNamespace())
        e = success("T", author=author)
        self.assertIsNone(e.author.icon_url)

    def test_author_none_leaves_author_empty(self):
        e = success("T", author=None)
        self.assertIsNone(e.author.name)
        self.assertIsNone(e.author.icon_url)


class TestThumbnailImage(unittest.TestCase):
    def test_thumbnail_set(self):
        e = info("T", thumbnail=THUMB)
        self.assertEqual(e.thumbnail.url, THUMB)
        self.assertIsNone(e.image.url)

    def test_image_set(self):
        e = info("T", image=IMG)
        self.assertEqual(e.image.url, IMG)
        self.assertIsNone(e.thumbnail.url)

    def test_both_set_together(self):
        e = economy("T", thumbnail=THUMB, image=IMG)
        self.assertEqual(e.thumbnail.url, THUMB)
        self.assertEqual(e.image.url, IMG)

    def test_neither_set(self):
        e = warning("T")
        self.assertIsNone(e.thumbnail.url)
        self.assertIsNone(e.image.url)

    def test_empty_string_thumbnail_and_image_ignored(self):
        e = warning("T", thumbnail="", image="")
        self.assertIsNone(e.thumbnail.url)
        self.assertIsNone(e.image.url)


class TestFooterCommand(unittest.TestCase):
    def test_default_footer_is_kumiho(self):
        self.assertEqual(info("T").footer.text, "Kumiho")

    def test_command_in_footer(self):
        self.assertEqual(info("T", command="bakiye").footer.text, "Kumiho • /bakiye")

    def test_explicit_footer_overrides_command(self):
        e = info("T", command="bakiye", footer="Özel")
        self.assertEqual(e.footer.text, "Özel")

    def test_explicit_footer_without_command(self):
        self.assertEqual(info("T", footer="Özel").footer.text, "Özel")

    def test_empty_footer_falls_back_to_command(self):
        e = info("T", command="bakiye", footer="")
        self.assertEqual(e.footer.text, "Kumiho • /bakiye")


class TestBuildDirect(unittest.TestCase):
    def test_title_strips_when_emoji_empty(self):
        e = _build("", "Başlık", None, SUCCESS_COLOR)
        self.assertEqual(e.title, "Başlık")

    def test_build_color_wraps_int(self):
        e = _build("•", "T", "d", NEUTRAL_COLOR)
        self.assertEqual(e.color.value, NEUTRAL_COLOR)
        self.assertEqual(e.description, "d")


if __name__ == "__main__":
    unittest.main()
