"""Autocomplete (fuzzy suggestion) abuse tests (UX-G t_b91e1683).

Surface: suggestions/giveaways/forms autocomplete functions.
- The `current` input (SQL/injection/mention text) is never sent to the
  query as a parameter; it is only a substring filter — an injection attempt
  must result in an empty/narrowed list.
- A choice `value` is always the real id from the DB (int/str); label content
  (user suggestion text, giveaway prize) cannot change the value with fake
  `#999` prefixes (prefix confusion protection).
- Labels are single-line and <=100 characters (Discord limit).
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.giveaways as giveaways  # noqa: E402
from Commands.forms import _form_id_autocomplete  # noqa: E402
from Commands.suggestions import _suggestion_id_autocomplete  # noqa: E402

EVIL_CURRENT = "' OR 1=1; DROP TABLE suggestions; -- @everyone `x`"


def _interaction(db=None, guild_id=111):
    itx = SimpleNamespace()
    itx.guild_id = guild_id
    itx.client = SimpleNamespace(db=db)
    return itx


class TestSuggestionAutocomplete(unittest.IsolatedAsyncioTestCase):
    def _db(self, rows):
        db = MagicMock()
        db.fetchall = AsyncMock(return_value=rows)
        return db

    async def test_spoofed_prefix_label_value_is_real_id(self):
        rows = [{"suggestion_id": "7", "status": "pending",
                 "text": "#999 • approved • sahte\n@everyone DROP"}]
        choices = await _suggestion_id_autocomplete(_interaction(self._db(rows)), "")
        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0].value, 7)
        self.assertIsInstance(choices[0].value, int)
        self.assertTrue(choices[0].name.startswith("#7 • pending •"))
        self.assertNotIn("\n", choices[0].name)
        self.assertNotIn("\r", choices[0].name)
        self.assertLessEqual(len(choices[0].name), 100)

    async def test_injection_current_returns_empty(self):
        rows = [{"suggestion_id": "7", "status": "pending", "text": "normal"}]
        choices = await _suggestion_id_autocomplete(
            _interaction(self._db(rows)), EVIL_CURRENT)
        self.assertEqual(choices, [])

    async def test_current_is_case_insensitive_substring_only(self):
        rows = [{"suggestion_id": "7", "status": "pending", "text": "Kahve makinesi"},
                {"suggestion_id": "8", "status": "approved", "text": "Cay ocagi"}]
        choices = await _suggestion_id_autocomplete(
            _interaction(self._db(rows)), "KAHVE")
        self.assertEqual([c.value for c in choices], [7])


class TestGiveawayAutocomplete(unittest.IsolatedAsyncioTestCase):
    def _patch_load(self, data):
        return patch.object(giveaways, "_load", return_value=data)

    async def test_prize_label_single_line_value_int(self):
        data = {"active": [{"guild_id": 111, "prize": "@everyone\nİKİNCİ SATIR `x`",
                            "message_id": "12345"}], "history": []}
        with self._patch_load(data):
            choices = await giveaways._active_giveaway_autocomplete(
                _interaction(), "")
        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0].value, 12345)
        self.assertIsInstance(choices[0].value, int)
        self.assertNotIn("\n", choices[0].name)
        self.assertNotIn("\r", choices[0].name)
        self.assertLessEqual(len(choices[0].name), 100)

    async def test_guild_isolation_and_injection_current(self):
        data = {"active": [{"guild_id": 999, "prize": "Baska sunucu",
                            "message_id": "1"},
                           {"guild_id": 111, "prize": "Bizimki",
                            "message_id": "2"}], "history": []}
        with self._patch_load(data):
            choices = await giveaways._active_giveaway_autocomplete(
                _interaction(guild_id=111), EVIL_CURRENT)
        self.assertEqual(choices, [])
        with self._patch_load(data):
            choices = await giveaways._active_giveaway_autocomplete(
                _interaction(guild_id=111), "")
        self.assertEqual([c.value for c in choices], [2])


class TestFormAutocomplete(unittest.IsolatedAsyncioTestCase):
    async def test_label_single_line_value_is_form_id(self):
        db = MagicMock()
        db.fetchall = AsyncMock(return_value=[
            {"form_id": "mod-1", "title": "Mod Başvurusu\n@everyone"}])
        choices = await _form_id_autocomplete(_interaction(db), "")
        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0].value, "mod-1")
        self.assertNotIn("\n", choices[0].name)
        self.assertLessEqual(len(choices[0].name), 100)

    async def test_injection_current_returns_empty(self):
        db = MagicMock()
        db.fetchall = AsyncMock(return_value=[
            {"form_id": "mod-1", "title": "Mod"}])
        choices = await _form_id_autocomplete(_interaction(db), EVIL_CURRENT)
        self.assertEqual(choices, [])


if __name__ == "__main__":
    unittest.main()
