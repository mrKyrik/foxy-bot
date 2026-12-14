"""UX-I security regressions (Wave-1 UX flows).

Pinned findings:
1) In the Econ/Ticket confirmation views the _done flag was set after execution
   -> a simultaneous double-click could run the operation twice.
2) ModUndoView/ModConfirmView sent raw exception text to the user.
3) HelpButtonView had no ownership check (a third party could click and stop it).

4) _can_manage_ticket did not verify that the channel is a ticket channel.
5) ModUndoView/ModConfirmView failed open when owner_id=None.
No real Discord/DB; AsyncMock/SimpleNamespace fakes are used.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import Commands.economy as eco  # noqa: E402
import Commands.tickets as tickets  # noqa: E402
import Commands.administration.moderation as mod  # noqa: E402
from core.command_errors import build_error_message  # noqa: E402

SECRET = "HAM-HATA-SENTINEL-uxi"


def _econ_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.guild.id = 999
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.message.edit = AsyncMock()
    return interaction


def _ticket_interaction(user_id=111, channel=None):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.guild.id = 999
    interaction.guild.get_member = MagicMock(
        return_value=SimpleNamespace(id=222, mention="<@222>", display_name="Hedef")
    )
    interaction.channel = channel or MagicMock()
    interaction.channel.set_permissions = AsyncMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.message.edit = AsyncMock()
    interaction.client.get_cog = MagicMock(return_value=None)
    return interaction


def _mod_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.message.edit = AsyncMock()
    interaction.channel = MagicMock()
    interaction.guild = MagicMock()
    interaction.message = MagicMock()
    return interaction


class TestEconConfirmRace(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_double_click_executes_buy_once(self):
        cog = MagicMock()
        entered = asyncio.Event()
        release = asyncio.Event()

        async def _slow_buy(*args):
            entered.set()
            await release.wait()
            return ("ok", {"item": eco.SHOP_ITEMS["scratch_card"], "price": 200})

        cog.execute_buy = AsyncMock(side_effect=_slow_buy)
        view = eco.EconConfirmView(cog, 111, "buy", "scratch_card")
        first = asyncio.create_task(view.confirm.callback(_econ_interaction()))
        await asyncio.wait_for(entered.wait(), timeout=5)
        second = asyncio.create_task(view.confirm.callback(_econ_interaction()))
        await asyncio.sleep(0.05)
        release.set()
        await asyncio.gather(first, second)
        self.assertEqual(cog.execute_buy.await_count, 1)


class TestTicketConfirmRace(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_double_confirm_executes_once(self):
        cog = tickets.Tickets(SimpleNamespace(db=MagicMock()))
        cog._can_manage_ticket = AsyncMock(return_value=True)
        view = tickets.TicketMemberConfirmView(cog, 111, "add", 222)
        entered = asyncio.Event()
        release = asyncio.Event()

        async def _slow_set(*args, **kwargs):
            entered.set()
            await release.wait()

        interaction = _ticket_interaction()
        interaction.channel.set_permissions = AsyncMock(side_effect=_slow_set)
        first = asyncio.create_task(view.confirm.callback(interaction))
        await asyncio.wait_for(entered.wait(), timeout=5)
        # If a second click on the same confirmation arrives while executing, the work must not run twice.
        second = asyncio.create_task(view.confirm.callback(interaction))
        await asyncio.sleep(0.05)
        release.set()
        await asyncio.gather(first, second)
        self.assertEqual(interaction.channel.set_permissions.await_count, 1)


class TestTicketChannelGate(unittest.IsolatedAsyncioTestCase):
    async def test_non_ticket_channel_staff_cannot_manage(self):
        # A channel with no DB record whose name is not ticket-*: even a support/admin
        # member must not be able to run the add/remove-member confirmation in this channel.
        bot = SimpleNamespace(db=MagicMock())
        bot.db.fetchone = AsyncMock(return_value=None)
        cog = tickets.Tickets(bot)
        channel = SimpleNamespace(id=555, name="genel-sohbet", topic=None)
        channel.set_permissions = AsyncMock()
        member = SimpleNamespace(
            id=777,
            guild_permissions=SimpleNamespace(administrator=True, manage_channels=True),
            roles=[],
        )
        self.assertFalse(await cog._can_manage_ticket(SimpleNamespace(id=999), channel, member))

        interaction = _ticket_interaction(user_id=777, channel=channel)
        interaction.user = member
        view = tickets.TicketMemberConfirmView(cog, 777, "add", 222)
        await view.confirm.callback(interaction)
        channel.set_permissions.assert_not_called()


class TestNoRawExceptionLeak(unittest.IsolatedAsyncioTestCase):
    async def test_undo_failure_hides_raw_error(self):
        cog = mod.Moderation(MagicMock())
        on_undo = AsyncMock(side_effect=RuntimeError(SECRET))
        view = mod.ModUndoView(cog, owner_id=111, on_undo=on_undo, summary="x")
        interaction = _mod_interaction(111)
        with patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True)):
            await view.btn_undo.callback(interaction)
        sent = interaction.followup.send.call_args.args[0]
        self.assertNotIn(SECRET, sent)
        self.assertIn("manuel", sent)

    async def test_confirm_failure_hides_raw_error(self):
        cog = mod.Moderation(MagicMock())
        view = mod.ModConfirmView(cog, owner_id=111, action="ban", payload={}, summary="x")
        view._execute = AsyncMock(side_effect=RuntimeError(SECRET))
        cog._panel_ctx = AsyncMock(return_value=SimpleNamespace())
        interaction = _mod_interaction(111)
        with patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True)):
            await view.btn_confirm.callback(interaction)
        sent = interaction.followup.send.call_args.args[0]
        self.assertNotIn(SECRET, sent)

    async def test_ownerless_views_fail_closed(self):
        cog = mod.Moderation(MagicMock())
        undo = mod.ModUndoView(cog, on_undo=AsyncMock(return_value="x"), summary="x")
        self.assertFalse(await undo.interaction_check(_mod_interaction(111)))
        confirm = mod.ModConfirmView(cog, action="ban", payload={}, summary="x")
        self.assertFalse(await confirm.interaction_check(_mod_interaction(111)))


class TestHelpButtonOwnership(unittest.IsolatedAsyncioTestCase):
    def _ctx(self):
        async def cb(ctx, member: discord.Member):
            raise NotImplementedError

        return SimpleNamespace(
            prefix="f.",
            command=commands.Command(cb, name="kick"),
            author=SimpleNamespace(id=111),
        )

    async def test_third_party_cannot_use_help_button(self):
        _, view, _ = build_error_message(self._ctx(), commands.CommandNotFound("yok"))
        stranger = _mod_interaction(999)
        self.assertFalse(await view.interaction_check(stranger))
        stranger.response.send_message.assert_awaited_once()

    async def test_owner_can_use_help_button(self):
        _, view, _ = build_error_message(self._ctx(), commands.CommandNotFound("yok"))
        owner = _mod_interaction(111)
        self.assertTrue(await view.interaction_check(owner))


if __name__ == "__main__":
    unittest.main()
