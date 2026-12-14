"""FormQuestionsModal.on_submit defer tests (t_1cf19dc2).

No live Discord/Oracle: fake interaction + fake db. Acceptance:
- response.defer(ephemeral=True) before DB writes
- success via edit_original_response (with FormSummonView), not followup/response.send_message
- DB error does not propagate; log.exception is preserved, error via followup.send(ephemeral=True),
  no double response via response.send_message/edit_message
"""
import ast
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


def make_interaction(order=None):
    interaction = MagicMock()
    interaction.response = MagicMock()
    if order is not None:
        async def _defer(**kwargs):
            order.append(("defer", kwargs))
        interaction.response.defer = AsyncMock(side_effect=_defer)
    else:
        interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.edit_message = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.edit_original_response = AsyncMock()
    return interaction


def make_state(form_type=1):
    state = setup.FormWizardState("999")
    state.form_id = "form1"
    state.title = "Kayit Formu"
    state.form_type = form_type
    state.channel_id = "111"
    state.action_target = "222"
    state.auto_approve = 0
    state.roles = ["r1"]
    return state


def make_bot(db_error=False, order=None):
    db = SimpleNamespace()
    if db_error:
        db.execute = AsyncMock(side_effect=RuntimeError("db down"))
    elif order is not None:
        async def _execute(*args, **kwargs):
            order.append(("db", args))
        db.execute = AsyncMock(side_effect=_execute)
    else:
        db.execute = AsyncMock()
    return SimpleNamespace(db=db)


def make_modal(bot, state, q2=""):
    modal = setup.FormQuestionsModal(state, bot)
    set_input(modal, "q1", "Adiniz?")
    set_input(modal, "q2", q2)
    set_input(modal, "q3", "")
    set_input(modal, "q4", "")
    set_input(modal, "q5", "")
    return modal


class TestFormQuestionsModalDefer(unittest.IsolatedAsyncioTestCase):
    async def test_happy_defers_before_db_and_edits_original(self):
        order = []
        bot = make_bot(order=order)
        modal = make_modal(bot, make_state(form_type=1), q2="Yasiniz?")
        interaction = make_interaction(order=order)
        await modal.on_submit(interaction)

        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        # defer must come before the first DB write
        self.assertEqual(order[0][0], "defer")
        self.assertTrue(any(kind == "db" for kind, _ in order[1:]))
        # upsert + DELETE + 2 question INSERTs = 4 executes (type 1, no role UPDATE)
        self.assertEqual(bot.db.execute.await_count, 4)
        interaction.edit_original_response.assert_awaited_once()
        _, kwargs = interaction.edit_original_response.call_args
        self.assertIn("embed", kwargs)
        self.assertIsInstance(kwargs.get("view"), setup.FormSummonView)
        # no double response
        interaction.response.send_message.assert_not_called()
        interaction.response.edit_message.assert_not_called()
        interaction.followup.send.assert_not_called()

    async def test_happy_type2_role_update_after_defer(self):
        bot = make_bot()
        modal = make_modal(bot, make_state(form_type=2))
        interaction = make_interaction()
        await modal.on_submit(interaction)

        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        # upsert + DELETE + 1 question INSERT + role UPDATE = 4 executes
        self.assertEqual(bot.db.execute.await_count, 4)
        last_sql = bot.db.execute.call_args_list[-1].args[0]
        self.assertIn("UPDATE custom_forms SET action_target", last_sql)
        interaction.edit_original_response.assert_awaited_once()
        interaction.response.send_message.assert_not_called()
        interaction.response.edit_message.assert_not_called()

    async def test_db_error_followup_error_no_double_response_no_raise(self):
        bot = make_bot(db_error=True)
        modal = make_modal(bot, make_state())
        interaction = make_interaction()
        await modal.on_submit(interaction)  # must not raise

        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        interaction.followup.send.assert_awaited_once()
        args, kwargs = interaction.followup.send.call_args
        self.assertTrue(args[0].startswith("❌"), args)
        self.assertTrue(kwargs.get("ephemeral"))
        self.assertIn("Kayıt sırasında bir hata oluştu", args[0])
        # no double response in the error branch
        interaction.response.send_message.assert_not_called()
        interaction.response.edit_message.assert_not_called()
        interaction.edit_original_response.assert_not_called()


class TestStaticDeferOrder(unittest.TestCase):
    def test_defer_before_db_no_response_after_defer(self):
        path = os.path.join(PROJECT_ROOT, "Commands", "administration", "setup.py")
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        cls = next(
            n for n in tree.body
            if isinstance(n, ast.ClassDef) and n.name == "FormQuestionsModal"
        )
        fn = next(
            n for n in cls.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "on_submit"
        )
        events = []  # (lineno, kind)
        for node in ast.walk(fn):
            if not isinstance(node, ast.Call):
                continue
            src = ast.dump(node.func)
            if "defer" in src:
                events.append((node.lineno, "defer"))
            elif "send_message" in src or "edit_message" in src:
                # edit_original_response also contains "edit_..."; distinguish:
                events.append((node.lineno, "response_send"))
            elif "followup" in src and "send" in src:
                events.append((node.lineno, "followup_send"))
            elif "edit_original_response" in src:
                events.append((node.lineno, "edit_original"))
            elif "execute" in src:
                events.append((node.lineno, "db"))
        # edit_original_response does not contain the 'edit_message' substring
        # in the dump (the attr name is entirely different); but since the elif
        # order above would catch response_send first, edit_original is checked separately below.
        kinds = [k for _, k in sorted(events)]
        self.assertIn("defer", kinds, events)
        defer_idx = kinds.index("defer")
        self.assertIn("db", kinds[defer_idx + 1:], f"defer is not before DB: {events}")
        self.assertNotIn(
            "response_send", kinds[defer_idx:],
            f"response.send_message/edit_message after defer: {events}",
        )
        self.assertIn("followup_send", kinds[defer_idx:], f"no followup: {events}")

        funcs = [ast.dump(n.func) for n in ast.walk(fn) if isinstance(n, ast.Call)]
        self.assertTrue(any("edit_original_response" in s for s in funcs), funcs)
        self.assertFalse(any("response" in s and "edit_message" in s for s in funcs))


if __name__ == "__main__":
    unittest.main()
