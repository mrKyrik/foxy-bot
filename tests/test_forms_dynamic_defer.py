"""DynamicFormModal.on_submit defer order regression test.

``interaction.response.defer(ephemeral=True)`` must be called before
Discord's ~3s initial response window expires; network calls inside
on-submit such as ``add_roles`` / ``publish_channel.send`` / ``bot_db.execute``
must not delay this acknowledgement. The cooldown response (synchronous,
before defer) stays via response.send_message; all subsequent responses use
``interaction.followup.send(ephemeral=True)``.
"""
import itertools
import os
import sys
import time
import unittest
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from types import SimpleNamespace  # noqa: E402

import Commands.forms as forms_mod  # noqa: E402

_counter = itertools.count(900001)


def make_modal(form_type=1, auto_approve=1, selected_role_id=None,
               publish_mode="now", action_target=None):
    form_data = {
        "title": "Test Formu",
        "channel_id": "999",
        "form_id": "42",
        "form_type": form_type,
        "auto_approve": auto_approve,
        "action_target": action_target,
    }
    bot_db = MagicMock()
    bot_db.execute = AsyncMock()
    bot = MagicMock()
    bot.db.log_db_event = AsyncMock()
    modal = forms_mod.DynamicFormModal(
        form_data, [{"question_text": "Soru 1"}], bot_db, bot,
        selected_role_id=selected_role_id, publish_mode=publish_mode,
    )
    modal.inputs = [SimpleNamespace(value="bir cevap")]
    return modal


def make_interaction(role=None, events=None):
    uid = next(_counter)
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = uid
    interaction.user.mention = "<@%d>" % uid
    interaction.user.add_roles = AsyncMock()
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    target_channel = MagicMock()
    target_channel.id = 999
    target_channel.send = AsyncMock()
    interaction.client = MagicMock()
    interaction.client.get_channel = MagicMock(return_value=target_channel)
    interaction.guild = MagicMock()
    interaction.guild.id = 123
    interaction.guild.get_role = MagicMock(return_value=role)
    interaction.channel_id = 555
    if events is not None:
        interaction.response.defer = AsyncMock(
            side_effect=lambda **kw: events.append("defer"))
        interaction.user.add_roles = AsyncMock(
            side_effect=lambda *a, **kw: events.append("add_roles"))
        interaction.followup.send = AsyncMock(
            side_effect=lambda *a, **kw: events.append("followup"))
    return interaction


def assert_deferred_followup(case, interaction):
    case.assertEqual(interaction.response.defer.call_count, 1)
    _, kwargs = interaction.response.defer.call_args
    case.assertTrue(kwargs.get("ephemeral"))
    interaction.response.send_message.assert_not_called()
    case.assertEqual(interaction.followup.send.call_count, 1)
    _, kwargs = interaction.followup.send.call_args
    case.assertTrue(kwargs.get("ephemeral"))


class TestDynamicFormDefer(unittest.IsolatedAsyncioTestCase):
    async def test_role_success_defer_before_add_roles_then_followup(self):
        events = []
        role = MagicMock()
        role.mention = "<@&7>"
        role.name = "Rol"
        modal = make_modal(form_type=2, selected_role_id="7")
        interaction = make_interaction(role=role, events=events)
        await modal.on_submit(interaction)
        assert_deferred_followup(self, interaction)
        interaction.user.add_roles.assert_called_once()
        self.assertEqual(events, ["defer", "add_roles", "followup"])

    async def test_role_add_roles_exception_uses_followup(self):
        role = MagicMock()
        role.mention = "<@&7>"
        role.name = "Rol"
        modal = make_modal(form_type=2, selected_role_id="7")
        interaction = make_interaction(role=role)
        interaction.user.add_roles = AsyncMock(side_effect=RuntimeError("boom"))
        await modal.on_submit(interaction)
        assert_deferred_followup(self, interaction)

    async def test_role_missing_uses_followup(self):
        modal = make_modal(form_type=2, selected_role_id="7")
        interaction = make_interaction(role=None)
        await modal.on_submit(interaction)
        assert_deferred_followup(self, interaction)
        interaction.user.add_roles.assert_not_called()

    async def test_role_none_selected_uses_followup(self):
        modal = make_modal(form_type=2, selected_role_id=None)
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_deferred_followup(self, interaction)

    async def test_default_branch_uses_followup(self):
        modal = make_modal(form_type=1)
        interaction = make_interaction()
        await modal.on_submit(interaction)
        assert_deferred_followup(self, interaction)

    async def test_confession_branches_use_followup(self):
        for mode in ("offline", "random", "now"):
            modal = make_modal(form_type=4, publish_mode=mode)
            interaction = make_interaction()
            await modal.on_submit(interaction)
            assert_deferred_followup(self, interaction)

    async def test_cooldown_stays_response_no_defer(self):
        modal = make_modal(form_type=1)
        interaction = make_interaction()
        forms_mod._form_cooldowns[interaction.user.id] = time.time()
        await modal.on_submit(interaction)
        interaction.response.defer.assert_not_called()
        interaction.response.send_message.assert_called_once()
        interaction.followup.send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
