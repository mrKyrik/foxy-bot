"""GAP-G4R: AutoMod per-rule punishment, exemptions, escalation ladder.

Pins: each punishment action (delete/warn/timeout/kick), per-filter
channel/role exemptions, ladder counter persistence + stage-change
log line, the single ladder panel, and default-behaviour regression
(plain delete + log, antispam legacy timeout). No live Discord:
fake messages + a temporary automod.json, mirroring the GAP-B2 suite.
"""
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
    is_exempt,
    ladder_step_at,
    normalize_action,
    validate_ladder,
    validate_punishment_config,
)

GUILD_ID = 4242
USER_ID = 777
BOT_ID = 999
CAPS_MSG = "ABCDEFGHij"  # 80% caps over 10 letters: triggers at 70


# ---------------------------------------------------------------------------
# Pure helper pins
# ---------------------------------------------------------------------------

class TestPunishmentConfig(unittest.TestCase):
    def test_defaults_are_plain_delete(self):
        self.assertEqual(
            validate_punishment_config(None),
            {"action": "delete", "timeout_minutes": 0,
             "exempt_channels": [], "exempt_roles": []})

    def test_action_aliases_and_invalid_fallback(self):
        self.assertEqual(normalize_action("warn"), "warn")
        self.assertEqual(normalize_action("UYARI"), "warn")
        self.assertEqual(normalize_action("sustur"), "timeout")
        self.assertEqual(normalize_action("sil"), "delete")
        self.assertIsNone(normalize_action("banish"))
        self.assertIsNone(normalize_action(None))
        cfg = validate_punishment_config({"action": "banish"})
        self.assertEqual(cfg["action"], "delete")

    def test_timeout_clamped_and_id_lists_deduped(self):
        cfg = validate_punishment_config({
            "action": "timeout", "timeout_minutes": 99999,
            "exempt_channels": [9001, "9001", "x"], "exempt_roles": ["55"]})
        self.assertEqual(cfg["timeout_minutes"], 1440)
        self.assertEqual(cfg["exempt_channels"], ["9001"])
        self.assertEqual(cfg["exempt_roles"], ["55"])


class TestExemptHelper(unittest.TestCase):
    CFG = {"exempt_channels": ["9001"], "exempt_roles": ["555"]}

    def test_channel_and_role_match(self):
        self.assertTrue(is_exempt(self.CFG, 9001, []))
        self.assertTrue(is_exempt(self.CFG, 9002, [555]))
        self.assertFalse(is_exempt(self.CFG, 9002, [111]))
        self.assertFalse(is_exempt(self.CFG, None, None))
        self.assertFalse(is_exempt(None, 9001, [555]))


class TestLadderHelpers(unittest.TestCase):
    def test_sorted_deduped_clamped_and_invalid_dropped(self):
        steps = validate_ladder([
            {"count": 5, "action": "timeout", "timeout_minutes": 30},
            {"count": 3, "action": "warn"},
            {"count": 3, "action": "kick"},  # later duplicate wins
            {"count": 0, "action": "warn"},
            {"count": 99999, "action": "warn"},  # clamps to 1000
            {"count": 7, "action": "bogus"},
            "not-a-step",
        ])
        self.assertEqual([s["count"] for s in steps], [3, 5, 1000])
        self.assertEqual(steps[0]["action"], "kick")
        self.assertEqual(steps[1]["timeout_minutes"], 30)

    def test_step_fires_only_at_exact_count(self):
        steps = validate_ladder([
            {"count": 3, "action": "warn"},
            {"count": 5, "action": "timeout", "timeout_minutes": 10},
        ])
        self.assertIsNone(ladder_step_at(steps, 2))
        self.assertEqual(ladder_step_at(steps, 3)["action"], "warn")
        self.assertIsNone(ladder_step_at(steps, 4))
        self.assertEqual(ladder_step_at(steps, 5)["timeout_minutes"], 10)
        self.assertIsNone(ladder_step_at([], 3))


# ---------------------------------------------------------------------------
# Cog integration pins (fake messages)
# ---------------------------------------------------------------------------

def make_cog():
    bot = MagicMock()
    bot.user = SimpleNamespace(id=BOT_ID)
    bot.db = MagicMock()
    bot.db.execute = AsyncMock()
    return mod.AutoMod(bot)


def make_message(content="hello friends", *, roles=None, channel_id=9001,
                 kick_side_effect=None, timeout_side_effect=None):
    author = SimpleNamespace(
        id=USER_ID, bot=False,
        mention=f"<@{USER_ID}>",
        roles=roles or [],
        guild_permissions=SimpleNamespace(manage_messages=False),
        timeout=AsyncMock(side_effect=timeout_side_effect),
        kick=AsyncMock(side_effect=kick_side_effect),
    )
    channel = SimpleNamespace(
        id=channel_id, mention=f"<#{channel_id}>",
        send=AsyncMock(return_value=SimpleNamespace(id=1)))
    guild = SimpleNamespace(id=GUILD_ID, name="TestGuild", get_channel=MagicMock())
    return SimpleNamespace(
        id=5001, content=content, author=author, guild=guild, channel=channel,
        mentions=[], role_mentions=[], mention_everyone=False,
        delete=AsyncMock(),
    )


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

    def stored(self):
        return json.loads(mod.DB_FILE.read_text(encoding="utf-8"))

    def punishments(self, rule, **kw):
        return {str(GUILD_ID): {rule: kw}}

    async def run_msg(self, msg):
        msg.guild.get_channel = self.guild_get_channel
        await self.cog.on_message(msg)
        return msg

    def log_embeds(self):
        return [c.kwargs["embed"] for c in self.log_channel.send.call_args_list]

    def warn_calls(self):
        return [c for c in self.cog.bot.db.execute.call_args_list
                if "INSERT INTO warns" in c.args[0]]


class TestDefaultBehaviour(CogCase):
    async def test_default_is_delete_only_and_counter_persists(self):
        self.seed(anticaps={str(GUILD_ID): {"enabled": True, "threshold": 70}})
        msg = await self.run_msg(make_message(CAPS_MSG))
        msg.delete.assert_awaited_once()
        msg.author.timeout.assert_not_awaited()
        msg.author.kick.assert_not_awaited()
        self.assertEqual(self.warn_calls(), [])
        self.assertEqual(len(self.log_embeds()), 1)
        self.assertNotIn("Ceza aşaması", self.log_embeds()[0].description)
        counts = self.stored()["ladder_counts"][str(GUILD_ID)]
        self.assertEqual(counts["anticaps"][str(USER_ID)], 1)

    async def test_antispam_default_still_times_out_ten_minutes(self):
        self.seed(antispam={str(GUILD_ID): True})
        msgs = [await self.run_msg(make_message(f"flood {i}")) for i in range(5)]
        msgs[-1].delete.assert_awaited_once()
        call = msgs[-1].author.timeout.call_args
        self.assertEqual(call.args[0], timedelta(minutes=10))
        self.assertEqual(call.kwargs["reason"], "AutoMod: Spam")
        self.assertEqual(len(self.log_embeds()), 1)


class TestPunishmentActions(CogCase):
    def seed_caps(self, **punish_kw):
        self.seed(
            anticaps={str(GUILD_ID): {"enabled": True, "threshold": 70}},
            punishments=self.punishments("anticaps", **punish_kw))

    async def test_warn_action_records_warns_row(self):
        self.seed_caps(action="warn")
        msg = await self.run_msg(make_message(CAPS_MSG))
        msg.delete.assert_awaited_once()
        msg.author.timeout.assert_not_awaited()
        msg.author.kick.assert_not_awaited()
        calls = self.warn_calls()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[1:], (
            str(GUILD_ID), str(USER_ID), str(BOT_ID), "AutoMod: Caps"))
        self.assertEqual(len(self.log_embeds()), 1)

    async def test_timeout_action_uses_configured_minutes(self):
        self.seed_caps(action="timeout", timeout_minutes=15)
        msg = await self.run_msg(make_message(CAPS_MSG))
        msg.delete.assert_awaited_once()
        call = msg.author.timeout.call_args
        self.assertEqual(call.args[0], timedelta(minutes=15))
        self.assertEqual(call.kwargs["reason"], "AutoMod: Caps")
        self.assertEqual(self.warn_calls(), [])

    async def test_kick_action_kicks_and_failure_still_logs(self):
        self.seed_caps(action="kick")
        msg = await self.run_msg(make_message(CAPS_MSG))
        msg.delete.assert_awaited_once()
        msg.author.kick.assert_awaited_once()
        self.assertEqual(msg.author.kick.call_args.kwargs["reason"], "AutoMod: Caps")
        failing = await self.run_msg(
            make_message(CAPS_MSG, kick_side_effect=RuntimeError("no perms")))
        failing.delete.assert_awaited_once()
        self.assertEqual(len(self.log_embeds()), 2)

    async def test_legacy_timeout_minutes_becomes_timeout_action(self):
        self.seed(anticaps={str(GUILD_ID): {
            "enabled": True, "threshold": 70, "timeout_minutes": 5}})
        msg = await self.run_msg(make_message(CAPS_MSG))
        call = msg.author.timeout.call_args
        self.assertEqual(call.args[0], timedelta(minutes=5))


class TestExemptions(CogCase):
    async def test_exempt_channel_skips_filter_without_counting(self):
        self.seed(
            anticaps={str(GUILD_ID): {"enabled": True, "threshold": 70}},
            punishments=self.punishments(
                "anticaps", exempt_channels=["9001"]))
        msg = await self.run_msg(make_message(CAPS_MSG, channel_id=9001))
        msg.delete.assert_not_awaited()
        self.assertEqual(self.log_embeds(), [])
        # same message elsewhere triggers, and this is violation #1
        other = await self.run_msg(make_message(CAPS_MSG, channel_id=9003))
        other.delete.assert_awaited_once()
        counts = self.stored()["ladder_counts"][str(GUILD_ID)]
        self.assertEqual(counts["anticaps"][str(USER_ID)], 1)

    async def test_exempt_role_skips_filter(self):
        self.seed(
            anticaps={str(GUILD_ID): {"enabled": True, "threshold": 70}},
            punishments=self.punishments(
                "anticaps", exempt_roles=["555"]))
        staff = await self.run_msg(make_message(
            CAPS_MSG, roles=[SimpleNamespace(id=555)]))
        staff.delete.assert_not_awaited()
        member = await self.run_msg(make_message(
            CAPS_MSG, roles=[SimpleNamespace(id=111)]))
        member.delete.assert_awaited_once()
        self.assertEqual(len(self.log_embeds()), 1)

    async def test_exemption_is_per_filter_not_global(self):
        # anticaps exempts the channel, antilink still applies there.
        pun = {str(GUILD_ID): {
            "anticaps": {"action": "delete", "exempt_channels": ["9001"]}}}
        self.seed(
            anticaps={str(GUILD_ID): {"enabled": True, "threshold": 70}},
            antilink={str(GUILD_ID): True},
            punishments=pun)
        caps = await self.run_msg(make_message(CAPS_MSG))
        caps.delete.assert_not_awaited()
        link = await self.run_msg(make_message("see https://evil.example/x"))
        link.delete.assert_awaited_once()
        self.assertEqual(len(self.log_embeds()), 1)


class TestLadder(CogCase):
    async def test_counter_rises_and_steps_override_then_base_resumes(self):
        self.seed(
            anticaps={str(GUILD_ID): {"enabled": True, "threshold": 70}},
            ladders={str(GUILD_ID): {"anticaps": [
                {"count": 2, "action": "warn"},
                {"count": 3, "action": "timeout", "timeout_minutes": 7},
            ]}})

        first = await self.run_msg(make_message(CAPS_MSG))
        first.delete.assert_awaited_once()
        first.author.timeout.assert_not_awaited()
        self.assertEqual(self.warn_calls(), [])
        self.assertNotIn("Ceza aşaması", self.log_embeds()[-1].description)

        second = await self.run_msg(make_message(CAPS_MSG))
        second.delete.assert_awaited_once()
        second.author.timeout.assert_not_awaited()
        self.assertEqual(len(self.warn_calls()), 1)
        self.assertIn("Ceza aşaması", self.log_embeds()[-1].description)
        self.assertIn("2. ihlal", self.log_embeds()[-1].description)

        third = await self.run_msg(make_message(CAPS_MSG))
        third.delete.assert_awaited_once()
        self.assertEqual(len(self.warn_calls()), 1)  # stage 3 is timeout
        call = third.author.timeout.call_args
        self.assertEqual(call.args[0], timedelta(minutes=7))
        self.assertIn("3. ihlal", self.log_embeds()[-1].description)

        fourth = await self.run_msg(make_message(CAPS_MSG))
        fourth.delete.assert_awaited_once()
        self.assertEqual(len(self.warn_calls()), 1)
        fourth.author.timeout.assert_not_awaited()
        self.assertNotIn("Ceza aşaması", self.log_embeds()[-1].description)

        self.assertEqual(len(self.log_embeds()), 4)
        counts = self.stored()["ladder_counts"][str(GUILD_ID)]
        self.assertEqual(counts["anticaps"][str(USER_ID)], 4)


class TestCommands(CogCase):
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

    async def test_punishment_command_stores_and_shows(self):
        ctx, sent = self.make_ctx()
        await self.cog.automod_punishment.callback(
            self.cog, ctx, rule="anticaps", action="timeout",
            timeout_minutes=15)
        cfg = self.stored()["punishments"][str(GUILD_ID)]["anticaps"]
        self.assertEqual(cfg["action"], "timeout")
        self.assertEqual(cfg["timeout_minutes"], 15)
        self.assertEqual(len(sent), 1)

    async def test_punishment_command_invalid_filter_writes_nothing(self):
        ctx, sent = self.make_ctx()
        await self.cog.automod_punishment.callback(
            self.cog, ctx, rule="bogus", action="warn")
        self.assertFalse(mod.DB_FILE.exists())
        self.assertEqual(len(sent), 1)  # usage embed

    async def test_exempt_channel_command_add_remove_roundtrip(self):
        ctx, sent = self.make_ctx()
        channel = SimpleNamespace(id=9001, mention="<#9001>")
        await self.cog.automod_exempt_channel.callback(
            self.cog, ctx, rule="antilink", mode="add", channel=channel)
        cfg = self.stored()["punishments"][str(GUILD_ID)]["antilink"]
        self.assertEqual(cfg["exempt_channels"], ["9001"])
        await self.cog.automod_exempt_channel.callback(
            self.cog, ctx, rule="antilink", mode="remove", channel=channel)
        cfg = self.stored()["punishments"][str(GUILD_ID)]["antilink"]
        self.assertEqual(cfg["exempt_channels"], [])

    async def test_ladder_add_panel_and_reset(self):
        ctx, sent = self.make_ctx()
        await self.cog.ladder_add.callback(
            self.cog, ctx, rule="antispam", count=3, action="uyari")
        steps = self.stored()["ladders"][str(GUILD_ID)]["antispam"]
        self.assertEqual(steps, [
            {"count": 3, "action": "warn", "timeout_minutes": 0}])

        ctx2, sent2 = self.make_ctx()
        await self.cog.ladder_group.callback(self.cog, ctx2)
        embed = sent2[0]["embed"]
        text = "\n".join(f"{f.name}\n{f.value}" for f in embed.fields)
        self.assertIn("antispam", text)
        self.assertIn("3. ihlal", text)

        # reset clears a seeded counter for that user+filter only
        data = self.stored()
        data["ladder_counts"] = {str(GUILD_ID): {
            "antispam": {str(USER_ID): 4}, "anticaps": {str(USER_ID): 2}}}
        mod.DB_FILE.write_text(json.dumps(data), encoding="utf-8")
        user = SimpleNamespace(id=USER_ID, mention=f"<@{USER_ID}>")
        await self.cog.ladder_reset.callback(
            self.cog, ctx, rule="antispam", user=user)
        counts = self.stored()["ladder_counts"][str(GUILD_ID)]
        self.assertNotIn(str(USER_ID), counts.get("antispam", {}))
        self.assertEqual(counts["anticaps"][str(USER_ID)], 2)


if __name__ == "__main__":
    unittest.main()
