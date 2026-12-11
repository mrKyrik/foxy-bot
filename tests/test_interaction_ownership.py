"""UX-F guvenlik testleri: buton/select/modallarinda sahiplik + yetki.

Baskasinin butonuna basma, yetkisiz interaksiyon, interaction.user
dogrulamasi. Canli Discord yok; view/modal callback'leri sahte
interaction/DB ile dogrudan cagrilir, yikici yan etkiler (kanal silme,
move_to vb.) AsyncMock uzerinden gozlenir.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.private_voice as voice  # noqa: E402
import Commands.tickets as tickets  # noqa: E402


class FakeTicketDB:
    """active_tickets / ticket_settings satirlarini dict olarak donen sahte DB."""

    def __init__(self, active=None, settings=None, broken=False):
        self.active = active
        self.settings = settings
        self.broken = broken
        self.execute = AsyncMock()
        self.log_db_event = AsyncMock()

    async def fetchone(self, sql, *args):
        if self.broken:
            raise RuntimeError("simulated broken DB")
        if "active_tickets" in sql:
            return self.active
        if "ticket_settings" in sql:
            return self.settings
        return None


def make_ticket_interaction(user_id=999, roles=(), admin=False, db=None,
                            owner_id="111", claimed_by=None, settings=None):
    user = SimpleNamespace(
        id=user_id,
        roles=[SimpleNamespace(id=r) for r in roles],
        guild_permissions=SimpleNamespace(administrator=admin),
        mention=f"<@{user_id}>",
        name=f"user{user_id}",
    )
    channel = MagicMock()
    channel.id = 4242
    channel.name = "ticket-0001"
    channel.topic = None
    channel.send = AsyncMock()
    channel.delete = AsyncMock()
    guild = MagicMock()
    guild.id = 777
    guild.get_member = MagicMock(return_value=None)
    guild.get_channel = MagicMock(return_value=None)
    interaction = SimpleNamespace(
        user=user,
        guild=guild,
        channel=channel,
        client=SimpleNamespace(db=db),
        message=MagicMock(),
    )
    interaction.message.delete = AsyncMock()
    interaction.response = SimpleNamespace(
        send_message=AsyncMock(),
        defer=AsyncMock(),
        is_done=lambda: True,
    )
    interaction.followup = SimpleNamespace(send=AsyncMock())
    return interaction


def make_ticket_views(db):
    cog = SimpleNamespace(bot=SimpleNamespace(db=db))
    return cog, tickets.TicketCloseView(cog), tickets.TicketConfirmCloseView(cog)


ACTIVE = {"owner_id": "111", "claimed_by": "222", "ticket_id": "T1"}
SETTINGS = {"support_role_id": '["555"]', "support_user_ids": '["666"]',
            "log_channel_id": None}


class TestTicketCloseAuthorization(unittest.IsolatedAsyncioTestCase):
    async def _authorized(self, user_id, roles=(), admin=False, db=None):
        db = db or FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        ix = make_ticket_interaction(user_id=user_id, roles=roles, admin=admin, db=db)
        return await tickets.ticket_close_authorized(ix, db)

    async def test_owner_claimed_support_admin_allowed(self):
        self.assertTrue(await self._authorized(111))           # bilet sahibi
        self.assertTrue(await self._authorized(222))           # sahiplenen
        self.assertTrue(await self._authorized(666))           # destek kullanicisi
        self.assertTrue(await self._authorized(999, roles=(555,)))  # destek rolu
        self.assertTrue(await self._authorized(999, admin=True))

    async def test_stranger_denied(self):
        self.assertFalse(await self._authorized(999))
        self.assertFalse(await self._authorized(999, roles=(556,)))

    async def test_broken_db_fails_closed(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS), broken=True)
        self.assertFalse(await self._authorized(111, db=db))

    async def test_stranger_cannot_open_confirm(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        _, close_view, _ = make_ticket_views(db)
        ix = make_ticket_interaction(user_id=999, db=db)
        await close_view.close_ticket.callback(ix)
        ix.response.send_message.assert_awaited_once()
        _, kwargs = ix.response.send_message.call_args
        self.assertNotIn("view", kwargs)
        self.assertTrue(kwargs["ephemeral"])

    async def test_owner_opens_ephemeral_confirm(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        _, close_view, _ = make_ticket_views(db)
        ix = make_ticket_interaction(user_id=111, db=db)
        await close_view.close_ticket.callback(ix)
        _, kwargs = ix.response.send_message.call_args
        self.assertIsInstance(kwargs["view"], tickets.TicketConfirmCloseView)
        self.assertTrue(kwargs["ephemeral"])

    async def test_stranger_confirm_close_never_deletes_channel(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        _, _, confirm_view = make_ticket_views(db)
        ix = make_ticket_interaction(user_id=999, db=db)
        with patch.object(tickets, "generate_html_transcript", new=AsyncMock(return_value="<html/>")) as gen:
            await confirm_view.confirm_close.callback(ix)
        gen.assert_not_awaited()
        ix.channel.delete.assert_not_awaited()
        ix.channel.send.assert_not_awaited()
        db.execute.assert_not_awaited()

    async def test_owner_confirm_close_deletes_channel(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        _, _, confirm_view = make_ticket_views(db)
        ix = make_ticket_interaction(user_id=111, db=db)
        with patch.object(tickets, "generate_html_transcript", new=AsyncMock(return_value="<html/>")), \
             patch.object(tickets.asyncio, "sleep", new=AsyncMock()):
            await confirm_view.confirm_close.callback(ix)
        ix.channel.delete.assert_awaited_once()

    async def test_stranger_cancel_close_cannot_delete_message(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        _, _, confirm_view = make_ticket_views(db)
        ix = make_ticket_interaction(user_id=999, db=db)
        await confirm_view.cancel_close.callback(ix)
        ix.message.delete.assert_not_awaited()

    async def test_owner_cancel_close_deletes_message(self):
        db = FakeTicketDB(active=dict(ACTIVE), settings=dict(SETTINGS))
        _, _, confirm_view = make_ticket_views(db)
        ix = make_ticket_interaction(user_id=111, db=db)
        await confirm_view.cancel_close.callback(ix)
        ix.message.delete.assert_awaited_once()


class TestAdminActionViewAuthorization(unittest.IsolatedAsyncioTestCase):
    def _interaction(self, manage=False, db=None):
        channel = MagicMock()
        channel.delete = AsyncMock()
        ix = SimpleNamespace(
            user=SimpleNamespace(
                id=999,
                guild_permissions=SimpleNamespace(manage_channels=manage),
                roles=[],
            ),
            guild=SimpleNamespace(get_channel=MagicMock(return_value=channel)),
            channel=SimpleNamespace(id=4242),
            client=SimpleNamespace(db=db),
            message=MagicMock(),
        )
        ix.response = SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock())
        ix.followup = SimpleNamespace(send=AsyncMock())
        return ix, channel

    async def test_interaction_check_requires_manage_channels(self):
        view = voice.AdminActionView(3131)
        ix_ok, _ = self._interaction(manage=True)
        ix_no, _ = self._interaction(manage=False)
        self.assertTrue(await view.interaction_check(ix_ok))
        self.assertFalse(await view.interaction_check(ix_no))

    async def test_unauthorized_force_delete_never_deletes(self):
        view = voice.AdminActionView(3131)
        ix, channel = self._interaction(manage=False)
        await view.force_delete.callback(ix)
        channel.delete.assert_not_awaited()
        ix.guild.get_channel.assert_not_called()

    async def test_authorized_force_delete_deletes_room(self):
        view = voice.AdminActionView(3131)
        ix, channel = self._interaction(manage=True)
        await view.force_delete.callback(ix)
        channel.delete.assert_awaited_once()

    async def test_admin_panel_open_denied_without_manage_channels(self):
        db = SimpleNamespace(fetchone=AsyncMock())
        ix, _ = self._interaction(manage=False, db=db)
        ix.message = SimpleNamespace(id=555)
        view = voice.AdminVoicePanelView()
        await view.open_panel.callback(ix)
        db.fetchone.assert_not_awaited()
        ix.response.send_message.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
