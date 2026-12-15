"""UX-H independent verification tests (t_2118faf6).

Edge cases independent of the UX-A (t_659be411) and UX-C (t_eab14ab8) tests:
fuzzy suggestion correction (case-insensitive argument preservation,
alias suggestion, hidden help), onboarding demo latency=inf (before a heartbeat
discord.py returns float('inf')), binding the welcome view.message for DM/channel
(button lock on timeout), fail-closed channel selection when permissions_for
raises, `Kategorilere Don` stopping the old view, and whether
category entries point to real commands in the repo.
"""
import os
import re
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import discord  # noqa: E402

import main  # noqa: E402
import core.onboarding as ob  # noqa: E402
import Events.onboarding as ev_ob  # noqa: E402
from discord.ext import commands  # noqa: E402


# ---------------------------------------------------------------- helpers
def _cmd(name, aliases=None, hidden=False):
    return SimpleNamespace(name=name, aliases=aliases or [], hidden=hidden)


def _fake_bot_suggestion():
    return SimpleNamespace(
        commands=[_cmd("ping"), _cmd("rank", aliases=["lvl"])],
        help_command=_cmd("help", aliases=["h"]),
        db=None,
        process_commands=AsyncMock(),
    )


def _fake_ctx_suggestion(bot, typed, content, author_id=42):
    sent = SimpleNamespace(delete=AsyncMock())
    ctx = SimpleNamespace(
        bot=bot,
        invoked_with=typed,
        prefix="f.",
        author=SimpleNamespace(id=author_id),
        message=SimpleNamespace(content=content),
        send=AsyncMock(return_value=sent),
    )
    return ctx, sent


def _interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.response.send_message = AsyncMock()
    interaction.response.defer = AsyncMock()
    return interaction


def _find_button(view, label):
    for child in view.children:
        if getattr(child, "label", None) == label:
            return child
    raise AssertionError(f"no such button: {label!r}")


def _channel(cid, writable=True, perms_side_effect=None):
    ch = MagicMock()
    ch.id = cid
    if perms_side_effect is not None:
        ch.permissions_for.side_effect = perms_side_effect
    else:
        ch.permissions_for.return_value = SimpleNamespace(
            send_messages=writable, embed_links=writable
        )
    ch.send = AsyncMock()
    return ch


def _guild(system=None, channels=()):
    guild = SimpleNamespace()
    guild.id = 999
    guild.name = "Test Sunucusu"
    guild.me = MagicMock()
    guild.system_channel = system
    guild.text_channels = list(channels)
    return guild


def _member(guild=None, send_side_effect=None, send_return=None):
    member = SimpleNamespace()
    member.id = 4242
    member.bot = False
    member.display_name = "yeniuye"
    member.mention = "<@4242>"
    member.guild = guild or _guild()
    member.send = AsyncMock(side_effect=send_side_effect, return_value=send_return)
    return member


def _forbidden():
    return discord.Forbidden(
        SimpleNamespace(status=403, reason="Forbidden", text=""), "DM kapali"
    )


# ---------------------------------------------------------------------- UX-A
class TestSuggestionIndependentEdges(unittest.IsolatedAsyncioTestCase):
    async def test_remainder_preserved_when_typed_case_differs(self):
        bot = _fake_bot_suggestion()
        ctx, _sent = _fake_ctx_suggestion(bot, "PNIMG", "f.PNIMG @x 5")
        await main._send_command_suggestion(ctx)
        view = ctx.send.await_args.kwargs["view"]
        self.assertEqual(view.corrected_content, "f.ping @x 5")

    async def test_alias_suggestion_reinvokes_via_alias(self):
        bot = _fake_bot_suggestion()
        ctx, _sent = _fake_ctx_suggestion(bot, "lvll", "f.lvll")
        await main._send_command_suggestion(ctx)
        view = ctx.send.await_args.kwargs["view"]
        self.assertEqual(view.suggestion, "lvl")
        self.assertEqual(view.corrected_content, "f.lvl")

    def test_hidden_help_command_not_a_candidate(self):
        bot = _fake_bot_suggestion()
        bot.help_command = _cmd("help", hidden=True)
        cands = main._command_suggestion_candidates(bot)
        self.assertNotIn("help", cands)

    def test_candidates_dedup_case_insensitive(self):
        bot = _fake_bot_suggestion()
        bot.commands = [_cmd("Ping"), _cmd("ping"), _cmd("PING")]
        cands = [c.lower() for c in main._command_suggestion_candidates(bot)]
        self.assertEqual(cands.count("ping"), 1)

    def test_whitespace_padded_typed_still_matches(self):
        self.assertEqual(
            main._find_command_suggestion("  pnig  ", ["ping", "rank"]), "ping"
        )

    async def test_prefix_itself_only_no_suggestion_no_crash(self):
        bot = _fake_bot_suggestion()
        ctx, _sent = _fake_ctx_suggestion(bot, "", "f.")
        self.assertFalse(await main._send_command_suggestion(ctx))
        ctx.send.assert_not_called()


# ---------------------------------------------------------------------- UX-C
class TestDemoLatencyInf(unittest.TestCase):
    def test_latency_inf_olculemiyor(self):
        embed = ob.build_demo_embed("genel", bot=SimpleNamespace(latency=float("inf")))
        self.assertIsNotNone(embed)
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["🏓 Bot gecikmesi (canlı)"], "`ölçülemiyor`")

    def test_latency_neg_inf_olculemiyor(self):
        embed = ob.build_demo_embed("genel", bot=SimpleNamespace(latency=float("-inf")))
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["🏓 Bot gecikmesi (canlı)"], "`ölçülemiyor`")

    def test_latency_none_olculemiyor(self):
        embed = ob.build_demo_embed("genel", bot=SimpleNamespace(latency=None))
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["🏓 Bot gecikmesi (canlı)"], "`ölçülemiyor`")


class TestWelcomeViewMessageBinding(unittest.IsolatedAsyncioTestCase):
    def _cog(self):
        return ev_ob.OnboardingEvents(MagicMock())

    async def test_dm_welcome_binds_view_message(self):
        sent = MagicMock()
        member = _member(send_return=sent)
        self.assertTrue(await self._cog()._send_welcome(member))
        view = member.send.await_args.kwargs["view"]
        self.assertIs(view.message, sent)

    async def test_channel_fallback_binds_view_message(self):
        channel = _channel(5)
        sent = MagicMock()
        channel.send = AsyncMock(return_value=sent)
        member = _member(
            guild=_guild(channels=[channel]), send_side_effect=_forbidden()
        )
        self.assertTrue(await self._cog()._send_welcome(member))
        view = channel.send.await_args.kwargs["view"]
        self.assertIs(view.message, sent)

    async def test_on_timeout_disables_buttons_and_edits_message(self):
        view = ob.HelpTourView(owner_id=111)
        view.message = MagicMock()
        view.message.edit = AsyncMock()
        await view.on_timeout()
        self.assertTrue(all(btn.disabled for btn in view.children))
        view.message.edit.assert_awaited_once()


class TestPickWelcomeChannelFailClosed(unittest.TestCase):
    def test_channel_whose_permissions_raise_is_skipped(self):
        bad = _channel(1, perms_side_effect=RuntimeError("boom"))
        good = _channel(2)
        guild = _guild(channels=[bad, good])
        self.assertIs(ob.pick_welcome_channel(guild), good)

    def test_all_channels_raise_returns_none(self):
        bad = _channel(1, perms_side_effect=RuntimeError("boom"))
        guild = _guild(system=bad, channels=[bad])
        self.assertIsNone(ob.pick_welcome_channel(guild))


class TestCategoryViewLifecycle(unittest.IsolatedAsyncioTestCase):
    async def test_back_stops_old_view(self):
        view = ob.CategoryActionView(owner_id=111, category_key="seviye")
        stop_calls = []
        orig_stop = view.stop
        view.stop = lambda: (stop_calls.append(1), orig_stop())
        interaction = _interaction(111)
        await _find_button(view, "Kategorilere Dön").callback(interaction)
        self.assertEqual(stop_calls, [1])
        self.assertTrue(all(btn.disabled for btn in view.children))

    async def test_try_demo_with_inf_latency_ephemeral_not_crash(self):
        view = ob.CategoryActionView(
            owner_id=111,
            category_key="genel",
            bot=SimpleNamespace(latency=float("inf")),
        )
        interaction = _interaction(111)
        await _find_button(view, "Örnekle Dene").callback(interaction)
        kwargs = interaction.response.send_message.await_args.kwargs
        self.assertTrue(kwargs["ephemeral"])


class TestCategoryEntriesPointToRealCommands(unittest.TestCase):
    def test_every_entry_token_is_a_registered_command_name(self):
        names = set()
        for root, _dirs, files in os.walk(os.path.join(PROJECT_ROOT, "Commands")):
            for fname in files:
                if fname.endswith(".py"):
                    with open(os.path.join(root, fname), encoding="utf-8", errors="ignore") as fh:
                        src = fh.read()
                    names.update(re.findall(r'name\s*=\s*["\']([\w\-]+)["\']', src))
                    # Alias names are also invocable command names (e.g. the wallet
                    # group's `balance` alias); an input token can also resolve
                    # to an alias.
                    for alias_block in re.findall(r'aliases\s*=\s*[\[(]([^\]\)]*)[\])]', src):
                        names.update(re.findall(r'["\']([\w\-]+)["\']', alias_block))
        self.assertTrue(names, "command-name scan came up empty")
        for cat in ob.CATEGORIES:
            for usage, _desc in cat["entries"]:
                token = usage.split()[0].lstrip("/").removeprefix("f.")
                self.assertIn(token, names, f"{cat['key']}: {usage}")


if __name__ == "__main__":
    unittest.main()
