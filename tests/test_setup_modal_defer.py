"""setup.py modal defer tests (t_74379736).

No live Discord/Oracle: fake interaction + fake db. Acceptance:
- after validation passes, response.defer(ephemeral=True) before the DB
- success/error via followup.send(ephemeral=True), not response.send_message
- a DB error does not raise; an error message is sent via followup
- a validation error stays on response.send_message without deferring
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.administration.setup as setup  # noqa: E402


def set_input(modal, attr, val):
    setattr(modal, attr, SimpleNamespace(value=val))


def make_interaction():
    interaction = MagicMock()
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.guild = SimpleNamespace(id=123)
    return interaction


def make_bot(db_error=False, profile=None):
    db = SimpleNamespace()
    if db_error:
        db.execute = AsyncMock(side_effect=RuntimeError("db down"))
    else:
        db.execute = AsyncMock()
    db.fetchone = AsyncMock(return_value=profile if profile is not None else {"xp": 0, "level": 0})
    return SimpleNamespace(db=db)


def assert_deferred_then_followup_error(test, interaction, db):
    interaction.response.defer.assert_awaited_once_with(ephemeral=True)
    interaction.response.send_message.assert_not_called()
    interaction.followup.send.assert_awaited_once()
    args, kwargs = interaction.followup.send.call_args
    test.assertTrue(args[0].startswith("❌"))
    test.assertTrue(kwargs.get("ephemeral"))
    db.execute.assert_awaited()


def assert_validation_rejected(test, interaction, bot):
    interaction.response.defer.assert_not_awaited()
    interaction.followup.send.assert_not_called()
    interaction.response.send_message.assert_awaited_once()
    _, kwargs = interaction.response.send_message.call_args
    test.assertTrue(kwargs.get("ephemeral"))
    bot.db.execute.assert_not_called()


def assert_success(test, interaction, bot):
    interaction.response.defer.assert_awaited_once_with(ephemeral=True)
    interaction.response.send_message.assert_not_called()
    interaction.followup.send.assert_awaited_once()
    args, kwargs = interaction.followup.send.call_args
    test.assertTrue(args[0].startswith("✅"), args)
    test.assertTrue(kwargs.get("ephemeral"))
    bot.db.execute.assert_awaited()


ROLE = SimpleNamespace(id=42, mention="<@&42>")
USER = SimpleNamespace(id=7, mention="<@7>")


class TestLevelRewardModalDefer(unittest.IsolatedAsyncioTestCase):
    async def test_happy_defers_before_db_and_followups(self):
        bot = make_bot()
        modal = setup.LevelRewardModal(bot, ROLE)
        set_input(modal, "level_input", "10")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_success(self, interaction, bot)
        self.assertIn("Seviye 10", interaction.followup.send.call_args.args[0])

    async def test_db_error_followup_error_no_raise(self):
        bot = make_bot(db_error=True)
        modal = setup.LevelRewardModal(bot, ROLE)
        set_input(modal, "level_input", "10")
        interaction = make_interaction()
        await modal.on_submit(interaction)  # must not raise
        assert_deferred_then_followup_error(self, interaction, bot.db)

    async def test_invalid_no_defer_no_db(self):
        bot = make_bot()
        modal = setup.LevelRewardModal(bot, ROLE)
        set_input(modal, "level_input", "abc")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_validation_rejected(self, interaction, bot)


class TestLevelMultiplierModalDefer(unittest.IsolatedAsyncioTestCase):
    async def test_happy_defers_before_db_and_followups(self):
        bot = make_bot()
        modal = setup.LevelMultiplierModal(bot, ROLE)
        set_input(modal, "mult_input", "1,5")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_success(self, interaction, bot)
        self.assertIn("1.5x", interaction.followup.send.call_args.args[0])

    async def test_db_error_followup_error_no_raise(self):
        bot = make_bot(db_error=True)
        modal = setup.LevelMultiplierModal(bot, ROLE)
        set_input(modal, "mult_input", "1.5")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_deferred_then_followup_error(self, interaction, bot.db)

    async def test_invalid_no_defer_no_db(self):
        bot = make_bot()
        modal = setup.LevelMultiplierModal(bot, ROLE)
        set_input(modal, "mult_input", "0")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_validation_rejected(self, interaction, bot)


class TestXPManageModalDefer(unittest.IsolatedAsyncioTestCase):
    async def _run(self, bot, amount, op):
        modal = setup.XPManageModal(bot, USER)
        set_input(modal, "amount", amount)
        set_input(modal, "operation", op)
        interaction = make_interaction()
        await modal.on_submit(interaction)
        return interaction

    async def test_ekle_happy(self):
        bot = make_bot(profile={"xp": 50, "level": 0})
        interaction = await self._run(bot, "500", "ekle")
        assert_success(self, interaction, bot)
        # INSERT OR IGNORE + UPDATE = 2 execute
        self.assertEqual(bot.db.execute.await_count, 2)
        self.assertIn("500 XP", interaction.followup.send.call_args.args[0])

    async def test_cikar_happy(self):
        bot = make_bot(profile={"xp": 500, "level": 1})
        interaction = await self._run(bot, "100", "cikar")
        assert_success(self, interaction, bot)
        self.assertEqual(bot.db.execute.await_count, 2)
        self.assertIn("silindi", interaction.followup.send.call_args.args[0])

    async def test_db_error_followup_error_no_raise(self):
        bot = make_bot(db_error=True)
        interaction = await self._run(bot, "500", "ekle")
        assert_deferred_then_followup_error(self, interaction, bot.db)

    async def test_bad_amount_no_defer_no_db(self):
        bot = make_bot()
        interaction = await self._run(bot, "abc", "ekle")
        assert_validation_rejected(self, interaction, bot)

    async def test_bad_operation_no_defer_no_db(self):
        # the second validation must also happen before defer
        bot = make_bot()
        interaction = await self._run(bot, "500", "bilinmez")
        assert_validation_rejected(self, interaction, bot)


class TestStaticDeferOrder(unittest.TestCase):
    def test_defer_after_validation_before_db(self):
        import ast
        path = os.path.join(PROJECT_ROOT, "Commands", "administration", "setup.py")
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for cls_name in ("LevelRewardModal", "LevelMultiplierModal", "XPManageModal"):
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls_name)
            fn = next(n for n in cls.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "on_submit")
            events = []  # (lineno, kind)
            for node in ast.walk(fn):
                if not isinstance(node, ast.Call):
                    continue
                src = ast.dump(node.func)
                if "defer" in src:
                    events.append((node.lineno, "defer"))
                elif "send_message" in src:
                    events.append((node.lineno, "response_send"))
                elif "followup" in src and "send" in src:
                    events.append((node.lineno, "followup_send"))
                elif "execute" in src or "fetchone" in src:
                    events.append((node.lineno, "db"))
            kinds = [k for _, k in sorted(events)]
            defer_idx = kinds.index("defer")
            self.assertIn("db", kinds[defer_idx + 1:], f"{cls_name}: defer is not before the DB: {events}")
            self.assertNotIn("response_send", kinds[defer_idx:], f"{cls_name}: response.send_message after defer: {events}")
            self.assertIn("followup_send", kinds[defer_idx:], f"{cls_name}: no followup: {events}")


if __name__ == "__main__":
    unittest.main()
