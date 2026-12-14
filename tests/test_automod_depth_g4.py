"""GAP-B2 (G4 first slice): AutoMod depth rules.

Pins: mention-rate window, caps ratio, duplicate detection, link
whitelist expansion, optional timeout, mod-log records, and the
no-false-positive guarantee for normal conversation. No live Discord:
fake messages + a temporary automod.json.
"""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.automod as mod  # noqa: E402
from core.automod_rules import (  # noqa: E402
    CAPS_DEFAULT_MIN_LETTERS,
    caps_exceeded,
    caps_stats,
    count_in_window,
    count_message_mentions,
    domain_whitelisted,
    duplicate_count,
    extract_link_domains,
    link_verdict,
    normalize_duplicate,
    validate_rule_config,
)

GUILD_ID = 4242
USER_ID = 777


# ---------------------------------------------------------------------------
# Pure helper pins
# ---------------------------------------------------------------------------

class TestCapsHelpers(unittest.TestCase):
    def test_stats_counts_letters_only(self):
        self.assertEqual(caps_stats("ABc! 12 de"), (2, 5))
        self.assertEqual(caps_stats(""), (0, 0))
        self.assertEqual(caps_stats("1234 !!!"), (0, 0))

    def test_below_and_at_threshold_pass_above_triggers(self):
        # 10 letters: 7 upper = exactly 70% passes, 8 upper = 80% triggers.
        self.assertFalse(caps_exceeded("ABCDEFGhij", 70))
        self.assertTrue(caps_exceeded("ABCDEFGHij", 70))
        self.assertFalse(caps_exceeded("Hello there friend", 70))

    def test_short_shouting_never_triggers(self):
        self.assertLess(len("OK!!"), CAPS_DEFAULT_MIN_LETTERS)
        self.assertFalse(caps_exceeded("OK!!!", 50))
        self.assertFalse(caps_exceeded("WOW WOW WOW", 0))


class TestMentionHelpers(unittest.TestCase):
    def test_count_weights(self):
        self.assertEqual(count_message_mentions(2, 1, False), 3)
        self.assertEqual(count_message_mentions(2, 1, True), 4)
        self.assertEqual(count_message_mentions(0, 0, False), 0)

    def test_window_counts_and_prunes(self):
        hist = [101.0, 109.0, 95.0]
        self.assertEqual(count_in_window(hist, 110.0, 10), 2)
        self.assertEqual(sorted(hist), [101.0, 109.0])


class TestDuplicateHelpers(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_duplicate("  Hello   WORLD "), "hello world")
        self.assertEqual(normalize_duplicate(""), "")

    def test_count_increments_and_expires(self):
        hist = []
        self.assertEqual(duplicate_count(hist, "hi", 100.0, 30), 1)
        self.assertEqual(duplicate_count(hist, "hi", 101.0, 30), 2)
        self.assertEqual(duplicate_count(hist, "other", 102.0, 30), 1)
        # first "hi" (@100) falls out of the 30s window by t=130; @101 stays
        self.assertEqual(duplicate_count(hist, "hi", 130.0, 30), 2)


class TestRuleConfig(unittest.TestCase):
    def test_defaults_when_unset(self):
        cfg = validate_rule_config(None, "antimention")
        self.assertEqual(cfg, {"enabled": False, "threshold": 5,
                               "window": 10, "timeout_minutes": 0})
        cfg = validate_rule_config(None, "anticaps")
        self.assertEqual(cfg["threshold"], 70)
        cfg = validate_rule_config(None, "antiduplicate")
        self.assertEqual((cfg["threshold"], cfg["window"]), (3, 30))

    def test_legacy_bool_shape(self):
        self.assertTrue(validate_rule_config(True, "anticaps")["enabled"])
        self.assertFalse(validate_rule_config(False, "anticaps")["enabled"])

    def test_clamping(self):
        cfg = validate_rule_config(
            {"enabled": True, "threshold": 999, "timeout_minutes": 99999},
            "anticaps")
        self.assertEqual(cfg["threshold"], 100)
        self.assertEqual(cfg["timeout_minutes"], 1440)
        cfg = validate_rule_config({"threshold": 0}, "antimention")
        self.assertEqual(cfg["threshold"], 1)
        cfg = validate_rule_config({"threshold": "x"}, "antiduplicate")
        self.assertEqual(cfg["threshold"], 3)


class TestLinkWhitelistHelpers(unittest.TestCase):
    def test_extract_domains(self):
        self.assertEqual(
            extract_link_domains("see https://WWW.Example.COM/a and http://x.io"),
            ["www.example.com", "x.io"])
        self.assertEqual(extract_link_domains("no links here"), [])

    def test_domain_whitelisted_proper_suffix(self):
        wl = ["google.com"]
        self.assertTrue(domain_whitelisted("google.com", wl))
        self.assertTrue(domain_whitelisted("www.google.com", wl))
        self.assertFalse(domain_whitelisted("evilgoogle.com", wl))
        self.assertFalse(domain_whitelisted("google.com.evil.example", wl))
        self.assertFalse(domain_whitelisted("youtube.com", wl))

    def test_verdict_requires_every_domain_whitelisted(self):
        wl = ["google.com"]
        self.assertEqual(link_verdict("https://google.com/a", wl), (True, True))
        self.assertEqual(
            link_verdict("https://google.com/a https://evil.example", wl),
            (True, False))
        self.assertEqual(link_verdict("plain chat", wl), (False, False))

    def test_invite_never_whitelisted(self):
        self.assertEqual(
            link_verdict("join discord.gg/abc123", ["discord.gg"]),
            (True, False))


# ---------------------------------------------------------------------------
# Cog integration pins (fake messages)
# ---------------------------------------------------------------------------

def make_cog():
    bot = MagicMock()
    bot.user = None
    bot.db = MagicMock()  # non-coroutine get_user_locale -> locale 'tr'
    return mod.AutoMod(bot)


def make_message(content="hello friends", mentions=0, role_mentions=0,
                 everyone=False, timeout_side_effect=None):
    author = SimpleNamespace(
        id=USER_ID, bot=False,
        mention=f"<@{USER_ID}>",
        roles=[],
        guild_permissions=SimpleNamespace(manage_messages=False),
        timeout=AsyncMock(side_effect=timeout_side_effect),
    )
    channel = SimpleNamespace(
        id=9001, mention="<#9001>", send=AsyncMock(return_value=SimpleNamespace(id=1)))
    guild = SimpleNamespace(id=GUILD_ID, name="TestGuild", get_channel=MagicMock())
    msg = SimpleNamespace(
        id=5001, content=content, author=author, guild=guild, channel=channel,
        mentions=[SimpleNamespace(id=1000 + i) for i in range(mentions)],
        role_mentions=[SimpleNamespace(id=2000 + i) for i in range(role_mentions)],
        mention_everyone=everyone,
        delete=AsyncMock(),
    )
    return msg


class CogCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig = mod.DB_FILE
        mod.DB_FILE = Path(self._tmp.name) / "automod.json"
        self.addCleanup(self._restore)
        self.cog = make_cog()
        self.log_channel = SimpleNamespace(id=9002, send=AsyncMock())
        self.guild_get_channel = MagicMock(return_value=self.log_channel)

    def _restore(self):
        mod.DB_FILE = self._orig
        self._tmp.cleanup()

    def seed(self, **sections):
        data = {"log_channels": {str(GUILD_ID): 9002}}
        data.update(sections)
        mod.DB_FILE.write_text(json.dumps(data), encoding="utf-8")

    def cfg(self, key, **kw):
        base = {"enabled": True}
        base.update(kw)
        return {str(GUILD_ID): base}

    async def run_msg(self, msg):
        msg.guild.get_channel = self.guild_get_channel
        await self.cog.on_message(msg)
        return msg

    def log_embeds(self):
        return [c.kwargs["embed"] for c in self.log_channel.send.call_args_list]


class TestCapsCog(CogCase):
    async def test_normal_sentence_passes(self):
        self.seed(anticaps=self.cfg("anticaps"))
        msg = await self.run_msg(make_message("Hello there, how are you today?"))
        msg.delete.assert_not_awaited()

    async def test_at_threshold_passes_above_triggers_and_logs(self):
        self.seed(anticaps=self.cfg("anticaps", threshold=70))
        ok = await self.run_msg(make_message("ABCDEFGhij"))  # exactly 70%
        ok.delete.assert_not_awaited()
        bad = await self.run_msg(make_message("ABCDEFGHij"))  # 80%
        bad.delete.assert_awaited_once()
        self.assertEqual(len(self.log_embeds()), 1)
        self.assertIn("Büyük Harf", self.log_embeds()[0].title)

    async def test_short_shouting_passes(self):
        self.seed(anticaps=self.cfg("anticaps", threshold=50))
        msg = await self.run_msg(make_message("OK!!! WOW"))
        msg.delete.assert_not_awaited()

    async def test_disabled_rule_never_triggers(self):
        self.seed(anticaps={str(GUILD_ID): {"enabled": False, "threshold": 50}})
        msg = await self.run_msg(make_message("HELLO WORLD THIS IS SHOUTING"))
        msg.delete.assert_not_awaited()

    async def test_optional_timeout_applied_and_failure_still_logs(self):
        self.seed(anticaps=self.cfg("anticaps", threshold=70, timeout_minutes=5))
        msg = await self.run_msg(make_message("ABCDEFGHij"))
        call = msg.author.timeout.call_args
        self.assertEqual(call.args[0], timedelta(minutes=5))
        self.assertEqual(call.kwargs["reason"], "AutoMod: Caps")
        failing = make_message("ABCDEFGHij", timeout_side_effect=RuntimeError("no perms"))
        await self.run_msg(failing)  # must not raise
        failing.delete.assert_awaited_once()
        # both violations reached the mod-log despite the timeout failure
        self.assertEqual(len(self.log_embeds()), 2)


class TestMentionCog(CogCase):
    async def test_at_threshold_passes_over_triggers(self):
        self.seed(antimention=self.cfg("antimention", threshold=5, window=10))
        ok = await self.run_msg(make_message(mentions=5))
        ok.delete.assert_not_awaited()
        bad = await self.run_msg(make_message(mentions=6))
        bad.delete.assert_awaited_once()
        self.assertEqual(len(self.log_embeds()), 1)

    async def test_cumulative_within_window_and_everyone_counts(self):
        self.seed(antimention=self.cfg("antimention", threshold=5, window=60))
        first = await self.run_msg(make_message(mentions=3))
        first.delete.assert_not_awaited()
        second = await self.run_msg(make_message(mentions=2, everyone=True))  # 3+3 > 5
        second.delete.assert_awaited_once()

    async def test_old_mentions_expire(self):
        self.seed(antimention=self.cfg("antimention", threshold=5, window=10))
        first = await self.run_msg(make_message(mentions=5))
        first.delete.assert_not_awaited()
        # backdate history beyond the window, then mention again
        hist = self.cog.mention_history[str(GUILD_ID)][str(USER_ID)]
        self.cog.mention_history[str(GUILD_ID)][str(USER_ID)] = [t - 100 for t in hist]
        second = await self.run_msg(make_message(mentions=5))
        second.delete.assert_not_awaited()


class TestDuplicateCog(CogCase):
    async def test_repeats_at_threshold_pass_over_triggers(self):
        self.seed(antiduplicate=self.cfg("antiduplicate", threshold=3, window=30))
        for i in range(3):
            msg = await self.run_msg(make_message("same message here"))
            msg.delete.assert_not_awaited()
        bad = await self.run_msg(make_message("Same   Message Here"))  # normalized dup #4
        bad.delete.assert_awaited_once()
        self.assertEqual(len(self.log_embeds()), 1)
        self.assertIn("Tekrarlanan Mesaj", self.log_embeds()[0].title)

    async def test_different_messages_pass(self):
        self.seed(antiduplicate=self.cfg("antiduplicate", threshold=3, window=30))
        for text in ("one", "two", "three", "four", "five"):
            msg = await self.run_msg(make_message(text))
            msg.delete.assert_not_awaited()


class TestAntilinkWhitelistCog(CogCase):
    def seed_link(self):
        self.seed(antilink={str(GUILD_ID): True},
                  whitelist={str(GUILD_ID): ["google.com"]})

    async def test_whitelisted_and_subdomain_pass(self):
        self.seed_link()
        for text in ("look https://google.com/search",
                     "look https://www.google.com/search"):
            msg = await self.run_msg(make_message(text))
            msg.delete.assert_not_awaited()

    async def test_non_whitelisted_and_lookalike_blocked(self):
        self.seed_link()
        for text in ("look https://youtube.com/watch",
                     "look https://evilgoogle.com/phish",
                     "look https://google.com/a https://evil.example/b",
                     "join discord.gg/abc123"):
            msg = await self.run_msg(make_message(text))
            msg.delete.assert_awaited_once()


class TestNormalChatNoFalsePositives(CogCase):
    async def test_ordinary_conversation_passes_all_rules(self):
        self.seed(
            antimention=self.cfg("antimention", threshold=5, window=10),
            anticaps=self.cfg("anticaps", threshold=70),
            antiduplicate=self.cfg("antiduplicate", threshold=3, window=30),
            antilink={str(GUILD_ID): True},
            whitelist={str(GUILD_ID): ["google.com"]},
        )
        messages = [
            make_message("Merhaba, bugün nasıllsın?"),
            make_message("I found this earlier today", mentions=1),
            make_message("thanks! checking https://google.com now"),
            make_message("LOL that was funny, OK wow"),
            make_message("another thought entirely"),
        ]
        for msg in messages:
            await self.run_msg(msg)
            msg.delete.assert_not_awaited()
        self.assertEqual(self.log_embeds(), [])


class TestToggleThresholdCommand(CogCase):
    def make_ctx(self):
        sent = []

        async def send(*args, **kwargs):
            sent.append(kwargs)

        ctx = SimpleNamespace(
            bot=self.cog.bot,
            guild=SimpleNamespace(id=GUILD_ID, name="TestGuild"),
            author=SimpleNamespace(id=USER_ID, mention=f"<@{USER_ID}>"),
            interaction=None,
            defer=AsyncMock(),
            send=send,
        )
        return ctx, sent

    async def test_enable_with_threshold_and_timeout_stores_cfg(self):
        ctx, sent = self.make_ctx()
        await self.cog.automod_anticaps.callback(
            self.cog, ctx, action="enable", threshold=80, timeout_minutes=10)
        data = json.loads(mod.DB_FILE.read_text(encoding="utf-8"))
        cfg = data["anticaps"][str(GUILD_ID)]
        self.assertEqual(cfg["enabled"], True)
        self.assertEqual(cfg["threshold"], 80)
        self.assertEqual(cfg["timeout_minutes"], 10)
        self.assertEqual(len(sent), 1)

    async def test_threshold_clamped_and_invalid_action_writes_nothing(self):
        ctx, sent = self.make_ctx()
        await self.cog.automod_antimention.callback(
            self.cog, ctx, action="enable", threshold=999)
        data = json.loads(mod.DB_FILE.read_text(encoding="utf-8"))
        self.assertEqual(data["antimention"][str(GUILD_ID)]["threshold"], 20)

        ctx2, sent2 = self.make_ctx()
        await self.cog.automod_antiduplicate.callback(
            self.cog, ctx2, action="yanlis")
        data2 = json.loads(mod.DB_FILE.read_text(encoding="utf-8"))
        self.assertNotIn(str(GUILD_ID), data2.get("antiduplicate", {}))


if __name__ == "__main__":
    unittest.main()
