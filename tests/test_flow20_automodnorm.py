"""Flow20: one whitelist normalizer for slash/panel and web API.

Parity: the same input through the Discord-side helper
(Commands.automod._normalize_whitelist_domain, now delegating to
core.automod_rules) and the web validator
(web.api.main._automod_whitelist) yields the identical stored shape;
invalid inputs are rejected on both sides. The slash add/remove
callbacks are exercised against a temp automod.json (no live Discord).
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (sets up test JWT_SECRET before web.api.main)
import Commands.automod as mod  # noqa: E402
from core.automod_rules import (  # noqa: E402
    ANTISPAM_MESSAGE_LIMIT,
    ANTISPAM_WINDOW_SECONDS,
    normalize_whitelist_domain,
    normalize_whitelist_domains,
    validate_rule_config,
)
from web.api import main as api_main  # noqa: E402

GUILD_ID = 555

VALID = {
    "google.com": "google.com",
    "  Google.COM  ": "google.com",
    "https://example.com/sayfa?x=1": "example.com",
    "http://sub.ornek.com.tr": "sub.ornek.com.tr",
    "example.com.": "example.com",
    "example.com:8443": "example.com",
    "HTTPS://www.Google.com/page": "www.google.com",
}

INVALID = [None, "", "   ", "google", "google.c", "g oogle.com",
           "*.google.com", "-bad.com", "bad-.com", "goo..gle.com",
           "google_com", "google.com/path with space", "not a domain"]


class TestNormalizerParity(unittest.TestCase):
    def test_valid_same_shape_both_surfaces(self):
        for raw, expected in VALID.items():
            self.assertEqual(normalize_whitelist_domain(raw), expected, raw)
            self.assertEqual(mod._normalize_whitelist_domain(raw), expected, raw)
            self.assertEqual(api_main._automod_whitelist([raw]), [expected], raw)

    def test_invalid_rejected_both_surfaces(self):
        for raw in INVALID:
            self.assertIsNone(normalize_whitelist_domain(raw), repr(raw))
            self.assertIsNone(mod._normalize_whitelist_domain(raw), repr(raw))
            with self.assertRaises(Exception) as cm:
                api_main._automod_whitelist([raw])
            self.assertEqual(cm.exception.status_code, 400, repr(raw))

    def test_canonical_entries_roundtrip_unchanged(self):
        canonical = ["google.com", "www.google.com", "sub.ornek.com.tr"]
        self.assertEqual(normalize_whitelist_domains(canonical), canonical)
        self.assertEqual(api_main._automod_whitelist(canonical), canonical)
        for entry in canonical:
            self.assertEqual(normalize_whitelist_domain(entry), entry)

    def test_list_helper_rejects_any_invalid_and_dedupes(self):
        self.assertIsNone(normalize_whitelist_domains(["google.com", "bad domain"]))
        self.assertEqual(
            normalize_whitelist_domains(
                ["google.com", "HTTPS://google.com/page", "example.com"]),
            ["google.com", "example.com"])


class TestAnticapsAndAntispamPins(unittest.TestCase):
    def test_anticaps_window_shape_preserved_for_roundtrip(self):
        # Stored-shape compat only: the engine never reads this key.
        cfg = validate_rule_config(None, "anticaps")
        self.assertEqual(cfg["window"], 10)
        cfg = validate_rule_config(
            {"enabled": True, "threshold": 80, "window": 30}, "anticaps")
        self.assertEqual(cfg["window"], 30)

    def test_antispam_constants_match_hardcoded_engine_values(self):
        # Zero-behavior-change surfacing: values the engine always used.
        self.assertEqual(ANTISPAM_WINDOW_SECONDS, 4.0)
        self.assertEqual(ANTISPAM_MESSAGE_LIMIT, 5)


def make_ctx():
    ctx = MagicMock()
    ctx.author.id = 111
    ctx.guild.id = GUILD_ID
    ctx.guild.name = "Test Guild"
    ctx.interaction = None
    ctx.bot = MagicMock()
    ctx.bot.db = MagicMock()  # non-coroutine get_user_locale -> locale 'tr'
    ctx.defer = AsyncMock()
    ctx.send = AsyncMock()
    return ctx


class SlashCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig = mod.DB_FILE
        mod.DB_FILE = Path(self._tmp.name) / "automod.json"
        self.addCleanup(self._restore)
        bot = MagicMock()
        bot.user = None
        bot.db = MagicMock()
        self.cog = mod.AutoMod(bot)

    def _restore(self):
        mod.DB_FILE = self._orig
        self._tmp.cleanup()

    def seed(self, domains):
        mod.DB_FILE.write_text(
            json.dumps({"whitelist": {str(GUILD_ID): list(domains)}}),
            encoding="utf-8")

    def stored(self):
        return json.loads(mod.DB_FILE.read_text(encoding="utf-8"))["whitelist"][str(GUILD_ID)]

    async def add(self, domain):
        ctx = make_ctx()
        await self.cog.whitelist_add.callback(self.cog, ctx, domain=domain)
        return ctx

    async def remove(self, domain):
        ctx = make_ctx()
        await self.cog.whitelist_remove.callback(self.cog, ctx, domain=domain)
        return ctx


class TestSlashWhitelist(SlashCase):
    async def test_add_normalizes_like_web(self):
        self.seed([])
        await self.add("HTTPS://Example.COM/page")
        self.assertEqual(self.stored(), ["example.com"])

    async def test_add_invalid_rejected_no_write_no_crash(self):
        self.seed(["google.com"])
        ctx = await self.add("gecersiz alan")
        self.assertEqual(self.stored(), ["google.com"])
        ctx.send.assert_awaited_once()

    async def test_add_empty_rejected_no_crash(self):
        self.seed([])
        await self.add("   ")
        # Whitespace-only normalizes to None (invalid branch) or the
        # missing branch; either way nothing is stored.
        self.assertEqual(self.stored(), [])

    async def test_add_duplicate_other_shape_no_second_entry(self):
        self.seed([])
        await self.add("google.com")
        await self.add("https://GOOGLE.com/page")
        self.assertEqual(self.stored(), ["google.com"])

    async def test_remove_other_shape_removes_entry(self):
        self.seed(["example.com"])
        await self.remove("https://EXAMPLE.com/other")
        self.assertEqual(self.stored(), [])

    async def test_remove_legacy_divergent_entry_by_canonical(self):
        self.seed(["https://google.com/page"])
        await self.remove("google.com")
        self.assertEqual(self.stored(), [])

    async def test_remove_missing_is_noop_no_crash(self):
        self.seed(["google.com"])
        await self.remove("not a domain")
        self.assertEqual(self.stored(), ["google.com"])


if __name__ == "__main__":
    unittest.main()
