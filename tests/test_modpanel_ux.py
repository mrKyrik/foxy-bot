"""Regression tests for the ModPanel UX (button + modal + confirm) flow.

No live Discord connection: AsyncMock is used for interaction/cog.
"""
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from types import SimpleNamespace  # noqa: E402

def set_input(modal, attr, val):
    setattr(modal, attr, SimpleNamespace(value=val))


import Commands.administration.moderation as mod  # noqa: E402


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.channel = MagicMock()
    interaction.guild = MagicMock()
    interaction.message = MagicMock()
    return interaction


def make_cog():
    bot = MagicMock()
    cog = mod.Moderation(bot)
    cog.bot = bot
    # Fabricated ctx for execution paths
    ctx = MagicMock()
    ctx.author = MagicMock()
    bot.get_context = AsyncMock(return_value=ctx)
    # panel permission: default allow unless a test patches evaluation
    return cog, bot, ctx


def allow_panel():
    return patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True))


def deny_panel():
    return patch.object(
        mod, "evaluate_kumiho_permissions",
        new=AsyncMock(side_effect=mod.CommandNotAllowed("yetki yok")),
    )


def call_order(interaction):
    names = []
    for name in ("defer", "send_message", "send_modal"):
        m = getattr(interaction.response, name)
        names.append((m.call_count, name))
    return names


class TestPurgeFlow(unittest.IsolatedAsyncioTestCase):
    async def test_purge_modal_shows_confirm_not_direct_purge(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        modal = mod.PurgeModal(cog)
        set_input(modal, 'amount', "25")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        cog.purge.assert_not_called()
        interaction.followup.send.assert_called_once()
        _, kwargs = interaction.followup.send.call_args
        self.assertIsInstance(kwargs.get("view"), mod.ModConfirmView)
        self.assertEqual(kwargs["view"].action, "purge")
        self.assertEqual(kwargs["view"].payload.get("amount"), 25)
        # defer must be the first response
        self.assertEqual(interaction.response.defer.call_count, 1)

    async def test_purge_modal_invalid_counts_rejected(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        for bad in ("abc", "0", "999", "-5"):
            modal = mod.PurgeModal(cog)
            set_input(modal, 'amount', bad)
            interaction = make_interaction()
            with allow_panel():
                await modal.on_submit(interaction)
            cog.purge.assert_not_called()
            interaction.followup.send.assert_called_once()
            interaction.followup.send.reset_mock()

    async def test_purge_modal_permission_denied_no_confirm(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        modal = mod.PurgeModal(cog)
        set_input(modal, 'amount', "10")
        interaction = make_interaction()
        with deny_panel():
            await modal.on_submit(interaction)
        cog.purge.assert_not_called()
        # the confirm view must not be shown
        for c in interaction.followup.send.call_args_list:
            self.assertNotIsInstance(c.kwargs.get("view"), mod.ModConfirmView)

    async def test_confirm_executes_purge_after_onay(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="10 mesaj silinecek")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_confirm.callback(interaction)
        cog.purge.assert_called_once()

    async def test_confirm_cancel_does_not_execute(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_cancel.callback(interaction)
        cog.purge.assert_not_called()

    async def test_confirm_other_user_cannot_execute(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=999)
        with allow_panel():
            await view.btn_confirm.callback(interaction)
        cog.purge.assert_not_called()


def _last_followup_text(interaction):
    return interaction.followup.send.call_args.args[0]


class TestConfirmClaimOrder(unittest.IsolatedAsyncioTestCase):
    """R3-07: ctx build happens before the view claims itself."""

    async def test_ctx_build_failure_visible_and_view_stays_usable(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        cog._panel_ctx = AsyncMock(side_effect=RuntimeError("ctx boom"))
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_confirm.callback(interaction)
        # Visible error, nothing executed, view NOT claimed.
        cog.purge.assert_not_called()
        self.assertIn("uygulanamadı", _last_followup_text(interaction))
        self.assertFalse(view.done)
        self.assertTrue(all(not c.disabled for c in view.children))
        # Cancel still works on the unclaimed view.
        with allow_panel():
            await view.btn_cancel.callback(interaction)
        self.assertTrue(view.done)
        self.assertIn("iptal", _last_followup_text(interaction).lower())
        cog.purge.assert_not_called()

    async def test_double_confirm_second_is_already_used(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_confirm.callback(interaction)
            await view.btn_confirm.callback(interaction)
        cog.purge.assert_called_once()
        self.assertIn("zaten kullanıldı", _last_followup_text(interaction))

    async def test_double_cancel_second_is_already_used(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_cancel.callback(interaction)
            await view.btn_cancel.callback(interaction)
        cog.purge.assert_not_called()
        self.assertIn("zaten kullanıldı", _last_followup_text(interaction))

    async def test_confirm_then_cancel_is_already_used(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_confirm.callback(interaction)
            await view.btn_cancel.callback(interaction)
        cog.purge.assert_called_once()
        self.assertIn("zaten kullanıldı", _last_followup_text(interaction))

    async def test_cancel_then_confirm_is_already_used(self):
        cog, bot, ctx = make_cog()
        cog.purge = AsyncMock()
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 10}, summary="x")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_cancel.callback(interaction)
            await view.btn_confirm.callback(interaction)
        cog.purge.assert_not_called()
        self.assertIn("zaten kullanıldı", _last_followup_text(interaction))


class TestMemberActionFlow(unittest.IsolatedAsyncioTestCase):
    def make_member(self):
        member = MagicMock(spec=discord.Member)
        member.id = 222
        member.display_name = "Hedef"
        member.mention = "<@222>"
        member.is_timed_out.return_value = False
        return member

    async def test_reason_modal_kick_shows_confirm_not_direct(self):
        cog, bot, ctx = make_cog()
        cog.kick = AsyncMock()
        member = self.make_member()
        modal = mod.ReasonModal("kick", member, cog)
        set_input(modal, 'reason', "spam")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        cog.kick.assert_not_called()
        _, kwargs = interaction.followup.send.call_args
        self.assertIsInstance(kwargs.get("view"), mod.ModConfirmView)
        self.assertEqual(kwargs["view"].action, "kick")

    async def test_timeout_modal_invalid_no_confirm(self):
        cog, bot, ctx = make_cog()
        cog.timeout = AsyncMock()
        member = self.make_member()
        modal = mod.TimeoutModal(member, cog)
        set_input(modal, 'duration', "xyz")
        set_input(modal, 'reason', "")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        cog.timeout.assert_not_called()
        _, kwargs = interaction.followup.send.call_args
        self.assertNotIsInstance(kwargs.get("view"), mod.ModConfirmView)

    async def test_timeout_modal_valid_shows_confirm(self):
        cog, bot, ctx = make_cog()
        cog.timeout = AsyncMock()
        member = self.make_member()
        modal = mod.TimeoutModal(member, cog)
        set_input(modal, 'duration', "2h")
        set_input(modal, 'reason', "bagirma")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        cog.timeout.assert_not_called()
        _, kwargs = interaction.followup.send.call_args
        self.assertIsInstance(kwargs.get("view"), mod.ModConfirmView)
        self.assertEqual(kwargs["view"].payload.get("minutes"), 120)

    async def test_unban_modal_confirm_executes_unban(self):
        cog, bot, ctx = make_cog()
        cog.unban = AsyncMock()
        modal = mod.UnbanModal(cog)
        set_input(modal, 'user_id_input', "333444")
        set_input(modal, 'reason', "hata duzeltildi")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        cog.unban.assert_not_called()
        _, kwargs = interaction.followup.send.call_args
        view = kwargs.get("view")
        self.assertIsInstance(view, mod.ModConfirmView)
        # unban runs once confirmed
        interaction2 = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_confirm.callback(interaction2)
        cog.unban.assert_called_once()


class TestWarnPanelFlow(unittest.IsolatedAsyncioTestCase):
    def make_member(self):
        member = MagicMock(spec=discord.Member)
        member.id = 222
        member.display_name = "Hedef"
        member.mention = "<@222>"
        member.is_timed_out.return_value = False
        return member

    async def test_warn_button_opens_member_select_for_warn(self):
        cog, bot, ctx = make_cog()
        view = mod.ModPanelView(cog, owner_id=111, loc="en")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_warn.callback(interaction)
        _, kwargs = interaction.followup.send.call_args
        select_view = kwargs.get("view")
        self.assertIsInstance(select_view, mod.MemberSelectView)
        self.assertEqual(select_view.children[0].action_type, "warn")

    async def test_member_select_warn_opens_reason_modal(self):
        cog, bot, ctx = make_cog()
        member = self.make_member()
        select = mod.MemberSelect("warn", cog, owner_id=111)
        select._values = [member]  # discord.py Select.values is read-only; use _values
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await select.callback(interaction)
        interaction.response.send_modal.assert_called_once()
        modal = interaction.response.send_modal.call_args[0][0]
        self.assertIsInstance(modal, mod.ReasonModal)
        self.assertEqual(modal.action, "warn")

    async def test_reason_modal_warn_shows_confirm_not_direct(self):
        cog, bot, ctx = make_cog()
        cog.warn = AsyncMock()
        member = self.make_member()
        modal = mod.ReasonModal("warn", member, cog)
        set_input(modal, 'reason', "spam")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        cog.warn.assert_not_called()
        _, kwargs = interaction.followup.send.call_args
        self.assertIsInstance(kwargs.get("view"), mod.ModConfirmView)
        view = kwargs["view"]
        self.assertEqual(view.action, "warn")
        self.assertIs(view.payload.get("member"), member)
        self.assertEqual(view.payload.get("reason"), "spam")

    async def test_confirm_executes_warn_via_existing_command(self):
        cog, bot, ctx = make_cog()
        cog.warn = AsyncMock()
        member = self.make_member()
        view = mod.ModConfirmView(cog, owner_id=111, action="warn",
                                   payload={"member": member, "reason": "spam"},
                                   summary="uyari")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_confirm.callback(interaction)
        cog.warn.assert_called_once()
        args, kwargs = cog.warn.call_args
        self.assertIs(args[1], member)
        self.assertEqual(kwargs.get("reason"), "spam")

    async def test_reason_modal_warn_permission_denied_no_confirm(self):
        cog, bot, ctx = make_cog()
        cog.warn = AsyncMock()
        member = self.make_member()
        modal = mod.ReasonModal("warn", member, cog)
        set_input(modal, 'reason', "spam")
        interaction = make_interaction()
        with deny_panel():
            await modal.on_submit(interaction)
        cog.warn.assert_not_called()
        for c in interaction.followup.send.call_args_list:
            self.assertNotIsInstance(c.kwargs.get("view"), mod.ModConfirmView)


class TestPanelStructure(unittest.IsolatedAsyncioTestCase):
    def test_panel_has_unban_and_purge_buttons(self):
        cog, bot, ctx = make_cog()
        view = mod.ModPanelView(cog, owner_id=111, loc="en")
        labels = [c.label for c in view.children]
        for expected in ("Purge", "Unban", "Kick", "Ban", "Nuke", "Warn"):
            self.assertIn(expected, labels)

    def test_panel_button_labels_localized(self):
        cog, bot, ctx = make_cog()
        en = [c.label for c in mod.ModPanelView(cog, owner_id=111, loc="en").children]
        tr = [c.label for c in mod.ModPanelView(cog, owner_id=111, loc="tr").children]
        de = [c.label for c in mod.ModPanelView(cog, owner_id=111, loc="de").children]
        self.assertEqual(len(en), 11)
        self.assertEqual(en, ["Kick", "Ban", "Softban", "Mute/Unmute", "Unban",
                              "Purge", "Nuke", "Lock / Unlock", "Slowmode", "Warn", "History"])
        self.assertEqual(len(tr), 11)
        self.assertEqual(len(de), 11)
        self.assertNotEqual(tr, en)
        self.assertNotEqual(de, en)
        self.assertIn("Uyar", tr)
        self.assertIn("Verwarnen", de)

    async def test_panel_purge_button_permission_denied_no_modal(self):
        cog, bot, ctx = make_cog()
        view = mod.ModPanelView(cog, owner_id=111)
        interaction = make_interaction(user_id=111)
        with deny_panel():
            await view.btn_purge.callback(interaction)
        interaction.response.send_modal.assert_not_called()

    async def test_panel_other_user_blocked_by_interaction_check(self):
        cog, bot, ctx = make_cog()
        view = mod.ModPanelView(cog, owner_id=111)
        interaction = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))


if __name__ == "__main__":
    unittest.main()
