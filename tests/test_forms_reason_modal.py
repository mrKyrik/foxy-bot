"""ReasonModal DM Forbidden regression: if DMs are closed, on_submit must not raise,
no raw error must reach the user, but a log.warning must be logged (forms.py:118).
No live Discord connection: AsyncMock is used for interaction/DM.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.forms as forms  # noqa: E402


def make_modal(action="reject", submitter_id=222):
    msg = MagicMock()
    msg.embeds = [discord.Embed(title="basvuru")]
    msg.edit = AsyncMock()
    modal = forms.ReasonModal(action, submitter_id, msg, {"title": "T"}, None, MagicMock())
    modal.reason_input = SimpleNamespace(value="sebep")
    return modal, msg


def make_interaction(dm_send):
    interaction = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.user.mention = "<@111>"
    dm = MagicMock()
    dm.send = dm_send
    interaction.client.get_user.return_value = dm
    return interaction, dm


class TestReasonModalDMForbidden(unittest.IsolatedAsyncioTestCase):
    async def test_dm_forbidden_no_raise_and_warning_logged(self):
        modal, msg = make_modal()
        forbidden = discord.Forbidden(
            SimpleNamespace(status=403, reason="Forbidden"),
            "Cannot send messages to this user",
        )
        interaction, dm = make_interaction(AsyncMock(side_effect=forbidden))

        with self.assertLogs(forms.log, level="WARNING") as cm:
            await modal.on_submit(interaction)  # must not raise

        joined = "\n".join(cm.output)
        self.assertIn("DM", joined)
        self.assertIn("222", joined)  # submitter_id context
        dm.send.assert_awaited_once()
        msg.edit.assert_awaited_once()
        interaction.followup.send.assert_not_called()  # no raw error to the user
        interaction.response.send_message.assert_not_called()

    async def test_dm_success_no_warning(self):
        modal, msg = make_modal(action="approve")
        interaction, dm = make_interaction(AsyncMock())

        with self.assertNoLogs(forms.log, level="WARNING"):
            await modal.on_submit(interaction)

        dm.send.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
