"""UX-A: typo-suggestion (did you mean) tests.

Scope: the pure difflib helper, the candidate list (hidden filter +
aliases + help), the suggestion embed / the old suggestion-less
plain-text behavior in the CommandNotFound flow, the ownership check
on the Try button, representing the user's own message (temporarily
corrected content + finally restore), single use, and the ban check.
No real Discord/DB connection.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import main  # noqa: E402
from discord.ext import commands  # noqa: E402


def _cmd(name, aliases=None, hidden=False):
    return SimpleNamespace(name=name, aliases=aliases or [], hidden=hidden)


def _fake_bot(process_commands=None, db=None):
    return SimpleNamespace(
        commands=[
            _cmd("ping"),
            _cmd("rank", aliases=["lvl"]),
            _cmd("gizli", hidden=True),
        ],
        help_command=_cmd("help", aliases=["h"]),
        db=db,
        process_commands=process_commands or AsyncMock(),
    )


def _fake_ctx(bot, typed="pnimg", content="f.pnimg @x 5", author_id=42):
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


def _fake_interaction(user_id=42, message=None):
    return SimpleNamespace(
        user=SimpleNamespace(id=user_id),
        message=message,
        response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
    )


class TestFindSuggestion(unittest.TestCase):
    def test_close_match(self):
        self.assertEqual(
            main._find_command_suggestion("pnig", ["ping", "rank", "help"]), "ping"
        )
        self.assertEqual(
            main._find_command_suggestion("hlep", ["ping", "help"]), "help"
        )

    def test_case_insensitive_returns_registered_spelling(self):
        self.assertEqual(
            main._find_command_suggestion("PINGG", ["ping"]), "ping"
        )

    def test_no_match_returns_none(self):
        self.assertIsNone(
            main._find_command_suggestion("xyzqq", ["ping", "rank", "help"])
        )

    def test_empty_and_short_and_no_candidates(self):
        self.assertIsNone(main._find_command_suggestion("", ["ping"]))
        self.assertIsNone(main._find_command_suggestion(None, ["ping"]))
        self.assertIsNone(main._find_command_suggestion("p", ["ping"]))
        self.assertIsNone(main._find_command_suggestion("pnig", []))
        self.assertIsNone(main._find_command_suggestion("pnig", None))


class TestCandidates(unittest.TestCase):
    def test_includes_names_aliases_help_excludes_hidden(self):
        cands = main._command_suggestion_candidates(_fake_bot())
        self.assertIn("ping", cands)
        self.assertIn("rank", cands)
        self.assertIn("lvl", cands)  # alias
        self.assertIn("help", cands)
        self.assertIn("h", cands)  # help alias
        self.assertNotIn("gizli", cands)

    def test_tolerates_missing_attrs(self):
        self.assertEqual(main._command_suggestion_candidates(SimpleNamespace()), [])


class TestHandleCommandError(unittest.IsolatedAsyncioTestCase):
    def _not_found(self):
        return commands.CommandNotFound('Command "pnig" is not found')

    async def test_with_suggestion_sends_embed_and_view(self):
        bot = _fake_bot()
        ctx, sent = _fake_ctx(bot)
        await main._handle_command_error(ctx, self._not_found())
        ctx.send.assert_awaited_once()
        kwargs = ctx.send.await_args.kwargs
        self.assertIn("embed", kwargs)
        self.assertIn("ping", kwargs["embed"].description)
        self.assertIn("f.pnimg", kwargs["embed"].description)
        view = kwargs["view"]
        self.assertIsInstance(view, main.CommandSuggestionView)
        self.assertEqual(view.author_id, 42)
        # arguments are preserved: "f.pnimg @x 5" -> "f.ping @x 5"
        self.assertEqual(view.corrected_content, "f.ping @x 5")
        self.assertIs(view.message, sent)
        labels = [c.label for c in view.children]
        self.assertIn("Dene", labels)

    async def test_without_suggestion_keeps_old_plain_text(self):
        bot = _fake_bot()
        ctx, _sent = _fake_ctx(bot, typed="xyzqq", content="f.xyzqq")
        await main._handle_command_error(ctx, self._not_found())
        ctx.send.assert_awaited_once_with("❌ Komut bulunamadı!")

    async def test_invoked_with_fallback_from_content(self):
        bot = _fake_bot()
        ctx, _sent = _fake_ctx(bot, typed="", content="f.pnimg")
        await main._handle_command_error(ctx, self._not_found())
        kwargs = ctx.send.await_args.kwargs
        self.assertEqual(kwargs["view"].corrected_content, "f.ping")


class TestSuggestionViewOwnership(unittest.IsolatedAsyncioTestCase):
    def _view(self, bot=None):
        bot = bot or _fake_bot()
        message = SimpleNamespace(content="f.pnimg @x 5")
        return main.CommandSuggestionView(bot, message, 42, "f.ping @x 5", "ping")

    async def test_owner_passes_check_without_ephemeral_reject(self):
        view = self._view()
        interaction = _fake_interaction(user_id=42)
        self.assertTrue(await view.interaction_check(interaction))
        interaction.response.send_message.assert_not_called()

    async def test_non_owner_rejected_ephemerally(self):
        view = self._view()
        interaction = _fake_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))
        interaction.response.send_message.assert_awaited_once()
        self.assertTrue(
            interaction.response.send_message.await_args.kwargs.get("ephemeral")
        )

    async def test_dene_represents_users_own_message_then_restores(self):
        seen = {}

        async def fake_process(message):
            seen["content"] = message.content

        bot = _fake_bot(process_commands=AsyncMock(side_effect=fake_process))
        view = self._view(bot)
        suggestion_msg = SimpleNamespace(delete=AsyncMock())
        view.message = suggestion_msg
        interaction = _fake_interaction(user_id=42, message=suggestion_msg)
        await view.try_again.callback(interaction)
        # process_commands saw the corrected content
        self.assertEqual(seen["content"], "f.ping @x 5")
        # finally: the original content was restored
        self.assertEqual(view._message.content, "f.pnimg @x 5")
        # defer ephemeral + suggestion message deleted + button disabled
        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        suggestion_msg.delete.assert_awaited_once()
        self.assertTrue(view.children[0].disabled)

    async def test_dene_single_use_second_click_no_reinvoke(self):
        bot = _fake_bot()
        view = self._view(bot)
        view.message = SimpleNamespace(delete=AsyncMock())
        interaction = _fake_interaction(user_id=42, message=view.message)
        await view.try_again.callback(interaction)
        bot.process_commands.assert_awaited_once()
        interaction2 = _fake_interaction(user_id=42, message=view.message)
        await view.try_again.callback(interaction2)
        bot.process_commands.assert_awaited_once()
        interaction2.response.send_message.assert_awaited_once()
        self.assertTrue(
            interaction2.response.send_message.await_args.kwargs.get("ephemeral")
        )

    async def test_dene_banned_user_not_invoked(self):
        bot = _fake_bot()
        db = SimpleNamespace(
            user_db=object(),
            fetchone=AsyncMock(return_value=(1,)),
        )
        bot.db = db
        view = self._view(bot)
        view.message = SimpleNamespace(delete=AsyncMock())
        interaction = _fake_interaction(user_id=42, message=view.message)
        await view.try_again.callback(interaction)
        bot.process_commands.assert_not_called()
        interaction.followup.send.assert_awaited_once()
        self.assertTrue(
            interaction.followup.send.await_args.kwargs.get("ephemeral")
        )


class TestIsBotBanned(unittest.IsolatedAsyncioTestCase):
    async def test_fail_open_without_db(self):
        self.assertFalse(await main._is_bot_banned(SimpleNamespace(), 1))
        self.assertFalse(
            await main._is_bot_banned(_fake_bot(db=None), 1)
        )

    async def test_fail_open_on_db_error_and_true_when_row(self):
        bad_db = SimpleNamespace(user_db=object(), fetchone=AsyncMock(side_effect=RuntimeError("x")))
        self.assertFalse(await main._is_bot_banned(_fake_bot(db=bad_db), 1))
        ok_db = SimpleNamespace(user_db=object(), fetchone=AsyncMock(return_value=(1,)))
        self.assertTrue(await main._is_bot_banned(_fake_bot(db=ok_db), 7))
        ok_db.fetchone.assert_awaited_once_with(
            "SELECT 1 FROM bot_bans WHERE user_id=?", "7"
        )


if __name__ == "__main__":
    unittest.main()
