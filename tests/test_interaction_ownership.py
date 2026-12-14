"""UX-F security tests: ownership + permission on buttons/selects/modals.

Pressing someone else's button, unauthorized interaction, interaction.user
verification. No live Discord; view/modal callbacks are called directly with fake
interaction/DB, and destructive side effects (channel deletion,
move_to, etc.) are observed via AsyncMock.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.administration.moderation as moderation  # noqa: E402
import Commands.administration.setup as setup_mod  # noqa: E402
import Commands.leveling as leveling  # noqa: E402
import Commands.private_voice as voice  # noqa: E402
import Commands.tickets as tickets  # noqa: E402


class FakeTicketDB:
    """Fake DB returning active_tickets / ticket_settings rows as dicts."""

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
        self.assertTrue(await self._authorized(111))           # ticket owner
        self.assertTrue(await self._authorized(222))           # the claimer
        self.assertTrue(await self._authorized(666))           # support user
        self.assertTrue(await self._authorized(999, roles=(555,)))  # support role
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


class _FakeVoiceDB:
    def __init__(self, owner_id="111", broken=False):
        self.owner_id = owner_id
        self.broken = broken
        self.execute = AsyncMock()

    async def fetchone(self, sql, *args):
        if self.broken:
            raise RuntimeError("simulated broken DB")
        return (self.owner_id,) if self.owner_id is not None else None


def _voice_interaction(user_id=999, db=None):
    target = MagicMock()
    target.id = 222
    target.display_name = "Hedef"
    target.mention = "<@222>"
    target.move_to = AsyncMock()
    channel = MagicMock()
    channel.id = 4242
    channel.members = [target]
    channel.edit = AsyncMock()
    channel.set_permissions = AsyncMock()
    channel.overwrites_for = MagicMock(return_value=MagicMock(is_empty=MagicMock(return_value=True)))
    ix = SimpleNamespace(
        user=SimpleNamespace(id=user_id, mention=f"<@{user_id}>"),
        guild=SimpleNamespace(get_member=MagicMock(return_value=target)),
        channel=channel,
        client=SimpleNamespace(db=db, get_cog=lambda name=None: None),
    )
    ix.response = SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock(), send_modal=AsyncMock())
    ix.followup = SimpleNamespace(send=AsyncMock())
    return ix, target, channel


class TestPrivateVoiceSelectModalOwnership(unittest.IsolatedAsyncioTestCase):
    async def test_kick_select_stranger_cannot_kick(self):
        ix, target, _ = _voice_interaction(db=_FakeVoiceDB())
        sel = voice.MemberKickSelect([target])
        sel._values = ["222"]
        await sel.callback(ix)
        target.move_to.assert_not_awaited()

    async def test_kick_select_owner_can_kick(self):
        ix, target, _ = _voice_interaction(user_id=111, db=_FakeVoiceDB())
        sel = voice.MemberKickSelect([target])
        sel._values = ["222"]
        await sel.callback(ix)
        target.move_to.assert_awaited_once()

    async def test_transfer_select_stranger_cannot_transfer(self):
        db = _FakeVoiceDB()
        ix, target, _ = _voice_interaction(db=db)
        sel = voice.MemberTransferSelect([target])
        sel._values = ["222"]
        await sel.callback(ix)
        db.execute.assert_not_awaited()

    async def test_transfer_select_owner_can_transfer(self):
        db = _FakeVoiceDB()
        ix, target, channel = _voice_interaction(user_id=111, db=db)
        sel = voice.MemberTransferSelect([target])
        sel._values = ["222"]
        await sel.callback(ix)
        db.execute.assert_awaited_once()
        channel.set_permissions.assert_awaited()

    async def test_rename_modal_stranger_cannot_rename(self):
        ix, _, channel = _voice_interaction(db=_FakeVoiceDB())
        modal = voice.RenameModal()
        modal.name_input = SimpleNamespace(value="Yeni İsim")
        await modal.on_submit(ix)
        channel.edit.assert_not_awaited()

    async def test_rename_modal_owner_can_rename(self):
        voice._rename_history.pop(4242, None)
        ix, _, channel = _voice_interaction(user_id=111, db=_FakeVoiceDB())
        modal = voice.RenameModal()
        modal.name_input = SimpleNamespace(value="Yeni İsim")
        await modal.on_submit(ix)
        channel.edit.assert_awaited_once()
        voice._rename_history.pop(4242, None)

    async def test_limit_modal_stranger_cannot_set_limit(self):
        ix, _, channel = _voice_interaction(db=_FakeVoiceDB())
        modal = voice.LimitModal()
        modal.limit_input = SimpleNamespace(value="5")
        await modal.on_submit(ix)
        channel.edit.assert_not_awaited()

    async def test_owner_check_fails_closed_on_broken_db_and_missing_row(self):
        ix, _, _ = _voice_interaction(user_id=111, db=_FakeVoiceDB(broken=True))
        self.assertFalse(await voice._pv_is_room_owner(ix))
        ix2, _, _ = _voice_interaction(user_id=111, db=_FakeVoiceDB(owner_id=None))
        self.assertFalse(await voice._pv_is_room_owner(ix2))


class TestRankModalAdminRecheck(unittest.IsolatedAsyncioTestCase):
    def _cog(self):
        return SimpleNamespace(
            db=SimpleNamespace(execute=AsyncMock()),
            _load_caches=AsyncMock(),
            _apply_xp_delta=AsyncMock(return_value=(10, 1)),
        )

    def _interaction(self, admin=False):
        member = SimpleNamespace(id=555, display_name="Uye", mention="<@555>")
        role = SimpleNamespace(id=777, name="VIP", mention="<@&777>")
        guild = SimpleNamespace(
            id=777,
            get_member=lambda i: member if i == 555 else None,
            get_role=lambda i: role if i == 777 else None,
            roles=[role],
            members=[member],
        )
        ix = SimpleNamespace(
            user=SimpleNamespace(
                id=111,
                guild_permissions=SimpleNamespace(administrator=admin),
            ),
            guild=guild,
        )
        ix.response = SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock())
        ix.followup = SimpleNamespace(send=AsyncMock())
        return ix

    async def test_xp_modal_non_admin_denied_before_any_change(self):
        cog = self._cog()
        modal = leveling.RankXpModal(cog, "add")
        modal.user_input = SimpleNamespace(value="555")
        modal.amount_input = SimpleNamespace(value="100")
        ix = self._interaction(admin=False)
        await modal.on_submit(ix)
        cog._apply_xp_delta.assert_not_awaited()
        ix.followup.send.assert_not_awaited()
        ix.response.send_message.assert_awaited_once()

    async def test_xp_modal_admin_reaches_confirm_only(self):
        cog = self._cog()
        modal = leveling.RankXpModal(cog, "add")
        modal.user_input = SimpleNamespace(value="555")
        modal.amount_input = SimpleNamespace(value="100")
        ix = self._interaction(admin=True)
        await modal.on_submit(ix)
        cog._apply_xp_delta.assert_not_awaited()  # not yet at the confirm step
        _, kwargs = ix.followup.send.call_args
        self.assertIsInstance(kwargs["view"], leveling.RankConfirmView)
        # The confirm view rejects another person's click
        other = self._interaction(admin=True)
        other.user.id = 999
        self.assertFalse(await kwargs["view"].interaction_check(other))

    async def test_reward_modal_non_admin_denied(self):
        cog = self._cog()
        modal = leveling.RankRewardModal(cog)
        modal.level_input = SimpleNamespace(value="10")
        modal.role_input = SimpleNamespace(value="777")
        ix = self._interaction(admin=False)
        await modal.on_submit(ix)
        cog.db.execute.assert_not_awaited()
        cog._load_caches.assert_not_awaited()

    async def test_reward_modal_admin_reaches_confirm_only(self):
        cog = self._cog()
        modal = leveling.RankRewardModal(cog)
        modal.level_input = SimpleNamespace(value="10")
        modal.role_input = SimpleNamespace(value="777")
        ix = self._interaction(admin=True)
        await modal.on_submit(ix)
        cog.db.execute.assert_not_awaited()
        _, kwargs = ix.followup.send.call_args
        self.assertIsInstance(kwargs["view"], leveling.RankConfirmView)


class TestSetupPanelGuard(unittest.IsolatedAsyncioTestCase):
    EXPECTED_VIEWS = {
        "LogToggleView", "LogSetupView", "TicketSetupView", "VoiceSetupView",
        "RewardRoleSelectView", "MultiplierRoleSelectView", "LevelSetupView",
        "FormSummonView", "FormStep3View", "FormTypeSelectView", "FormSetupView",
        "SuggestionSetupView", "AutoModSetupView", "ForumSetupView",
        "GiveawaySetupView", "RoleMenuSetupView", "SetupMainView",
    }

    def _interaction(self, user_id=999, admin=False, guild_owner=111):
        class _DB:
            async def fetchone(self, *a):
                return None
        ix = SimpleNamespace(
            user=SimpleNamespace(
                id=user_id,
                roles=[],
                guild_permissions=SimpleNamespace(administrator=admin),
            ),
            guild=SimpleNamespace(id=777, owner_id=guild_owner),
            client=SimpleNamespace(db=_DB()),
        )
        ix.response = SimpleNamespace(send_message=AsyncMock())
        return ix

    def test_all_setup_views_inherit_guard(self):
        import ast
        src = open(os.path.join(PROJECT_ROOT, "Commands/administration/setup.py"), encoding="utf-8").read()
        guarded = set()
        for node in ast.parse(src).body:
            if isinstance(node, ast.ClassDef) and any(
                isinstance(b, ast.Name) and b.id == "_GuardedSetupView" for b in node.bases
            ):
                guarded.add(node.name)
        self.assertTrue(self.EXPECTED_VIEWS <= guarded, f"missing: {self.EXPECTED_VIEWS - guarded}")
        for name in self.EXPECTED_VIEWS:
            cls = getattr(setup_mod, name)
            self.assertTrue(issubclass(cls, setup_mod._GuardedSetupView), name)

    async def test_admin_allowed(self):
        view = setup_mod.SetupMainView(SimpleNamespace())
        self.assertTrue(await view.interaction_check(self._interaction(admin=True)))

    async def test_guild_owner_allowed(self):
        view = setup_mod.LogSetupView(SimpleNamespace())
        self.assertTrue(await view.interaction_check(self._interaction(user_id=111)))

    async def test_stranger_denied_with_ephemeral_message(self):
        view = setup_mod.TicketSetupView(SimpleNamespace())
        ix = self._interaction(user_id=999)
        self.assertFalse(await view.interaction_check(ix))
        ix.response.send_message.assert_awaited_once()
        _, kwargs = ix.response.send_message.call_args
        self.assertTrue(kwargs["ephemeral"])

    async def test_dm_interaction_denied(self):
        view = setup_mod.SetupMainView(SimpleNamespace())
        ix = self._interaction(admin=True)
        ix.guild = None
        self.assertFalse(await view.interaction_check(ix))


class TestExistingPanelsOwnershipLocks(unittest.IsolatedAsyncioTestCase):
    """Regression tests locking in that flows which need no fix but were found
    'sound' in the scan reject another person's button."""

    def _ix(self, user_id):
        ix = SimpleNamespace(user=SimpleNamespace(id=user_id))
        ix.response = SimpleNamespace(
            send_message=AsyncMock(), defer=AsyncMock(), send_modal=AsyncMock()
        )
        ix.followup = SimpleNamespace(send=AsyncMock())
        return ix

    async def test_modpanel_and_confirm_owner_only(self):
        cog = SimpleNamespace(_can_use_panel=AsyncMock(return_value=True))
        panel = moderation.ModPanelView(cog, owner_id=111)
        self.assertTrue(await panel.interaction_check(self._ix(111)))
        self.assertFalse(await panel.interaction_check(self._ix(222)))
        confirm = moderation.ModConfirmView(cog, owner_id=111, action="purge",
                                            payload={"amount": 1}, summary="x")
        self.assertFalse(await confirm.interaction_check(self._ix(222)))

    async def test_member_select_stranger_cannot_open_modal(self):
        cog = SimpleNamespace(_can_use_panel=AsyncMock(return_value=True))
        sel = moderation.MemberSelect("kick", cog, owner_id=111)
        sel._values = [MagicMock()]
        ix = self._ix(222)
        await sel.callback(ix)
        ix.response.send_modal.assert_not_awaited()
        cog._can_use_panel.assert_not_awaited()

    async def test_rank_panel_owner_only_and_admin_buttons_disabled(self):
        panel = leveling.RankPanelView(SimpleNamespace(), owner_id=111, is_admin=False)
        self.assertTrue(await panel.interaction_check(self._ix(111)))
        self.assertFalse(await panel.interaction_check(self._ix(222)))
        self.assertTrue(panel.btn_reward.disabled)
        self.assertTrue(panel.btn_xp_add.disabled)
        self.assertTrue(panel.btn_xp_remove.disabled)

    async def test_leaderboard_stranger_cannot_page(self):
        guild = SimpleNamespace(name="G", get_member=lambda i: None)
        ctx = SimpleNamespace(guild=guild, author=SimpleNamespace(id=111))
        view = leveling.LeaderboardView(ctx, [{"user_id": "111"}, {"user_id": "222"}])
        ix = self._ix(222)
        await view.next_btn.callback(ix)
        ix.response.send_message.assert_awaited_once()
        ix.response.defer.assert_not_awaited()
        self.assertEqual(view.current_page, 0)

    async def test_fun_member_select_stranger_denied(self):
        import Commands.fun as fun_mod
        ctx = SimpleNamespace(author=SimpleNamespace(id=111), guild=MagicMock())
        view = fun_mod.FunMemberSelectView("slap", SimpleNamespace(), ctx)
        ix = self._ix(222)
        ix.message = SimpleNamespace(delete=AsyncMock())
        select_item = view.children[0]
        await select_item.callback(ix)
        ix.followup.send.assert_awaited_once()
        ix.message.delete.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
