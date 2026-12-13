"""FIX-R2-A2: panel view on_error — one ephemeral generic error, no raw leak,
and EconConfirmView not permanently claimed by a failed execute."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
for _p in (PROJECT_ROOT, TESTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import Commands.economy as eco  # noqa: E402
import Commands.tickets as tickets  # noqa: E402
from core.i18n import t  # noqa: E402
from test_econ_panel_ux import make_cog, make_interaction  # noqa: E402

RAW = "SECRET_RAW_TRACEBACK wallet-table exploded"


def _interaction(*, done, user_id=111, guild_id=999):
    interaction = make_interaction(user_id=user_id, guild_id=guild_id)
    interaction.response.is_done = MagicMock(return_value=done)
    return interaction


def _embed_text(send_mock):
    _, kwargs = send_mock.call_args
    embed = kwargs.get("embed")
    assert embed is not None, "expected an embed in the error send"
    return embed, str(embed.to_dict())


class TestEconPanelOnError(unittest.IsolatedAsyncioTestCase):
    async def test_deferred_panel_error_sends_one_ephemeral_followup_no_raw(self):
        cog = make_cog()
        view = eco.EconPanelView(cog, 111, 999)
        interaction = _interaction(done=True)
        await view.on_error(interaction, RuntimeError(RAW), None)
        interaction.followup.send.assert_awaited_once()
        _, kwargs = interaction.followup.send.call_args
        self.assertTrue(kwargs.get("ephemeral"))
        embed, text = _embed_text(interaction.followup.send)
        self.assertIn(t("errors.unexpected_title", "tr"), embed.title)
        self.assertIn(t("errors.unexpected_body", "tr"), embed.description)
        self.assertNotIn(RAW, text)
        self.assertNotIn("exploded", text)
        interaction.response.send_message.assert_not_called()

    async def test_undeferred_panel_error_uses_initial_response(self):
        cog = make_cog()
        view = eco.EconPanelView(cog, 111, 999)
        interaction = _interaction(done=False)
        await view.on_error(interaction, RuntimeError(RAW), None)
        interaction.response.send_message.assert_awaited_once()
        _, kwargs = interaction.response.send_message.call_args
        self.assertTrue(kwargs.get("ephemeral"))
        self.assertNotIn(RAW, str(kwargs["embed"].to_dict()))
        interaction.followup.send.assert_not_called()

    async def test_panel_reusable_and_duplicate_error_same_interaction_suppressed(self):
        cog = make_cog()
        view = eco.EconPanelView(cog, 111, 999)
        interaction = _interaction(done=True)
        await view.on_error(interaction, RuntimeError(RAW), None)
        await view.on_error(interaction, RuntimeError(RAW), None)
        interaction.followup.send.assert_awaited_once()
        self.assertFalse(getattr(view, "_BaseView__stopped").done())
        # A fresh interaction (retry click) still works end to end.
        retry = _interaction(done=False)
        await view.btn_balance.callback(retry)
        retry.followup.send.assert_awaited_once()


class TestEconConfirmOnError(unittest.IsolatedAsyncioTestCase):
    async def test_failed_execute_resets_done_and_retry_executes(self):
        cog = make_cog()
        ok = ("ok", {"item": eco.SHOP_ITEMS["scratch_card"], "price": 200, "wallet_before": 5000})
        cog.execute_buy = AsyncMock(side_effect=[RuntimeError(RAW), ok])
        view = eco.EconConfirmView(cog, 111, "buy", "scratch_card")
        first = _interaction(done=False)
        with self.assertRaises(RuntimeError):
            await view.confirm.callback(first)
        self.assertFalse(view._done, "failed execute must not leave the view claimed")
        # discord.py routes the failure to on_error (response already deferred):
        err_ix = _interaction(done=True)
        await view.on_error(err_ix, RuntimeError(RAW), None)
        err_ix.followup.send.assert_awaited_once()
        _, kwargs = err_ix.followup.send.call_args
        self.assertTrue(kwargs.get("ephemeral"))
        self.assertNotIn(RAW, str(kwargs["embed"].to_dict()))
        self.assertFalse(view._done)
        # Retry now executes again instead of "already used".
        await view.confirm.callback(_interaction(done=False))
        self.assertEqual(cog.execute_buy.await_count, 2)
        self.assertTrue(view._done)

    async def test_successful_execute_stays_claimed_after_late_failure(self):
        # If execute already succeeded, on_error must NOT reopen the one-shot
        # claim (a retry could charge twice).
        cog = make_cog()
        view = eco.EconConfirmView(cog, 111, "buy", "scratch_card")
        view._done = True
        view._executed = True
        interaction = _interaction(done=True)
        await view.on_error(interaction, RuntimeError(RAW), None)
        self.assertTrue(view._done)
        interaction.followup.send.assert_awaited_once()


class TestTicketOpenOnError(unittest.IsolatedAsyncioTestCase):
    def _view(self):
        cog = SimpleNamespace(bot=SimpleNamespace(db=None))
        return tickets.TicketOpenView(cog, locale="en")

    async def test_ticket_error_ephemeral_embed_no_raw(self):
        view = self._view()
        interaction = _interaction(done=False)
        interaction.guild.id = 999
        await view.on_error(interaction, RuntimeError(RAW), None)
        interaction.response.send_message.assert_awaited_once()
        _, kwargs = interaction.response.send_message.call_args
        self.assertTrue(kwargs.get("ephemeral"))
        embed, text = _embed_text(interaction.response.send_message)
        self.assertIn(t("errors.unexpected_title", "en"), embed.title)
        self.assertIn(t("errors.unexpected_body", "en"), embed.description)
        self.assertNotIn(RAW, text)
        self.assertFalse(getattr(view, "_BaseView__stopped").done())

    async def test_ticket_error_after_defer_uses_followup_once(self):
        view = self._view()
        interaction = _interaction(done=True)
        await view.on_error(interaction, RuntimeError(RAW), None)
        await view.on_error(interaction, RuntimeError(RAW), None)
        interaction.followup.send.assert_awaited_once()
        _, kwargs = interaction.followup.send.call_args
        self.assertTrue(kwargs.get("ephemeral"))
        self.assertNotIn(RAW, str(kwargs["embed"].to_dict()))


if __name__ == "__main__":
    unittest.main()
