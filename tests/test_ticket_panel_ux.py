"""UX-D ticket paneli: uye ekle/cikar buton -> UserSelect -> onay testleri."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.tickets as tickets  # noqa: E402


def make_cog(can_manage=True):
    cog = tickets.Tickets(SimpleNamespace(db=MagicMock()))
    cog._can_manage_ticket = AsyncMock(return_value=can_manage)
    return cog


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.guild.get_member = MagicMock(return_value=SimpleNamespace(id=222, mention="<@222>", display_name="Hedef"))
    interaction.channel.set_permissions = AsyncMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.message.edit = AsyncMock()
    interaction.client.get_cog = MagicMock(return_value=None)
    return interaction


class TestTicketMemberPanel(unittest.IsolatedAsyncioTestCase):
    async def test_close_view_has_member_buttons(self):
        view = tickets.TicketCloseView(make_cog(), "001-x")
        ids = {c.custom_id for c in view.children}
        self.assertIn("add_member_ticket_btn", ids)
        self.assertIn("remove_member_ticket_btn", ids)
        self.assertIn("close_ticket_btn", ids)

    async def test_staff_click_opens_select(self):
        cog = make_cog(can_manage=True)
        view = tickets.TicketCloseView(cog, "001-x")
        interaction = make_interaction()
        await view.add_member.callback(interaction)
        _, kwargs = interaction.response.send_message.call_args
        sel = kwargs["view"]
        self.assertIsInstance(sel, tickets.TicketMemberSelectView)
        self.assertEqual(sel.action, "add")

    async def test_unauthorized_click_no_select(self):
        cog = make_cog(can_manage=False)
        view = tickets.TicketCloseView(cog, "001-x")
        interaction = make_interaction()
        await view.remove_member.callback(interaction)
        _, kwargs = interaction.response.send_message.call_args
        self.assertNotIsInstance(kwargs.get("view"), tickets.TicketMemberSelectView)

    async def test_select_shows_confirm(self):
        cog = make_cog()
        view = tickets.TicketMemberSelectView(cog, 111, "add")
        member = SimpleNamespace(id=222, display_name="Hedef")
        view.user_select._values = [member]
        interaction = make_interaction()
        await view._on_select(interaction)
        _, kwargs = interaction.followup.send.call_args
        confirm = kwargs["view"]
        self.assertIsInstance(confirm, tickets.TicketMemberConfirmView)
        self.assertEqual((confirm.action, confirm.member_id), ("add", 222))
        interaction.response.defer.assert_awaited_once()

    async def test_confirm_add_sets_permissions_once(self):
        cog = make_cog()
        view = tickets.TicketMemberConfirmView(cog, 111, "add", 222)
        interaction = make_interaction()
        await view.confirm.callback(interaction)
        interaction.channel.set_permissions.assert_awaited_once()
        args, kwargs = interaction.channel.set_permissions.call_args
        self.assertEqual(args[0].id, 222)
        self.assertTrue(kwargs["view_channel"])
        # ikinci tiklama is yapmaz
        await view.confirm.callback(make_interaction())
        interaction.channel.set_permissions.assert_awaited_once()

    async def test_confirm_remove_resets_permissions(self):
        cog = make_cog()
        view = tickets.TicketMemberConfirmView(cog, 111, "remove", 222)
        interaction = make_interaction()
        await view.confirm.callback(interaction)
        _, kwargs = interaction.channel.set_permissions.call_args
        self.assertIsNone(kwargs["overwrite"])

    async def test_cancel_never_changes_permissions(self):
        cog = make_cog()
        view = tickets.TicketMemberConfirmView(cog, 111, "add", 222)
        interaction = make_interaction()
        await view.cancel.callback(interaction)
        interaction.channel.set_permissions.assert_not_called()

    async def test_confirm_rechecks_permission_at_execute_time(self):
        cog = make_cog(can_manage=False)
        view = tickets.TicketMemberConfirmView(cog, 111, "add", 222)
        interaction = make_interaction()
        await view.confirm.callback(interaction)
        interaction.channel.set_permissions.assert_not_called()

    async def test_other_user_blocked(self):
        cog = make_cog()
        view = tickets.TicketMemberConfirmView(cog, 111, "add", 222)
        interaction = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))


if __name__ == "__main__":
    unittest.main()
