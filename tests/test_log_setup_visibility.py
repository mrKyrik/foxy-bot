"""Tests for non-owner staff visibility during log/ticket setup and existing log access repair."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.administration.setup as setup_mod  # noqa: E402


class FakeRole:
    def __init__(
        self,
        rid: int,
        name: str,
        *,
        administrator: bool = False,
        manage_guild: bool = False,
        manage_channels: bool = False,
        manage_messages: bool = False,
    ):
        self.id = rid
        self.name = name
        self.mention = f"<@&{rid}>"
        self.permissions = SimpleNamespace(
            administrator=administrator,
            manage_guild=manage_guild,
            manage_channels=manage_channels,
            manage_messages=manage_messages,
        )


class FakeMember:
    def __init__(self, uid: int, name: str = "staff", roles=()):
        self.id = uid
        self.name = name
        self.mention = f"<@{uid}>"
        self.roles = list(roles)
        self.guild_permissions = SimpleNamespace(administrator=False)


class FakeChannel:
    def __init__(self, cid: int, name: str, *, category=None, fail: bool = False):
        self.id = cid
        self.name = name
        self.category = category
        self.fail = fail
        self.calls: list[tuple[object, dict]] = []

    async def set_permissions(self, target, **kwargs):
        self.calls.append((target, kwargs))
        if self.fail:
            resp = SimpleNamespace(status=403, reason="Forbidden")
            raise discord.Forbidden(resp, "Missing Permissions")


class FakeCategory(FakeChannel):
    def __init__(self, cid: int, name: str, channels=()):
        super().__init__(cid, name)
        self.channels = list(channels)


class FakeGuild:
    def __init__(self, gid: int = 100, owner_id: int = 1, me=None, roles=(), default_role=None, members=(), channels=()):
        self.id = gid
        self.owner_id = owner_id
        self.me = me
        self.roles = list(roles)
        self.default_role = default_role
        self.members = list(members)
        self.channels = list(channels)
        self.created_categories = []
        self.created_channels = []
        self._next_id = 9000

    def get_role(self, rid: int):
        return next((r for r in self.roles if r.id == rid), None)

    def get_member(self, uid: int):
        return next((m for m in self.members if m.id == uid), None)

    def get_channel(self, cid: int):
        return next((c for c in self.channels if c.id == cid), None)

    async def create_category(self, name: str, reason: str | None = None):
        self._next_id += 1
        cat = FakeCategory(self._next_id, name)
        self.created_categories.append(cat)
        self.channels.append(cat)
        return cat

    async def create_text_channel(self, name: str, category=None, topic: str | None = None):
        self._next_id += 1
        ch = FakeChannel(self._next_id, name, category=category)
        if category is not None:
            category.channels.append(ch)
        self.created_channels.append(ch)
        self.channels.append(ch)
        return ch


class FakeDB:
    def __init__(self, *, log_row=None, setup_roles=(), ticket_row=None):
        self.log_row = log_row
        self.setup_roles = list(setup_roles)
        self.ticket_row = ticket_row
        self.executed = []

    async def fetchone(self, sql: str, *args):
        if "command_permissions" in sql:
            return (json.dumps(self.setup_roles),) if self.setup_roles else None
        if "FROM log_settings" in sql:
            return self.log_row
        if "FROM ticket_settings" in sql:
            return self.ticket_row
        return None

    async def execute(self, sql: str, *args):
        self.executed.append((sql, args))

    async def get_user_locale(self, user_id):
        return ("tr", "explicit")

    async def get_guild_locale(self, guild_id):
        return "tr"


class TestGrantSetupVisibility(unittest.IsolatedAsyncioTestCase):
    async def test_grants_actor_selected_and_manager_roles_only(self):
        everyone = FakeRole(0, "@everyone", manage_guild=True, manage_channels=True)
        admin_role = FakeRole(10, "Admin", administrator=True)
        ekip_role = FakeRole(20, "Ekip")
        channel_mgr = FakeRole(21, "KanalMod", manage_channels=True)
        guild_mgr = FakeRole(22, "SunucuMod", manage_guild=True)
        chat_mod = FakeRole(23, "ChatMod", manage_messages=True)
        normal = FakeRole(24, "Uye")
        setup_granted = FakeRole(25, "KurulumYetkili")

        actor = FakeMember(555, "kyrik", roles=[ekip_role])
        bot_member = FakeMember(999, "foxy")
        guild = FakeGuild(
            owner_id=1,
            me=bot_member,
            roles=[everyone, admin_role, ekip_role, channel_mgr, guild_mgr, chat_mod, normal, setup_granted],
            default_role=everyone,
            members=[actor, bot_member],
        )
        cat = FakeCategory(500, "Kumiho Loglar")
        db = FakeDB(setup_roles=["25"])

        updated, recipients, failures = await setup_mod._grant_setup_visibility(
            guild,
            [cat],
            actor=actor,
            extra_roles=[ekip_role, everyone],
            db=db,
            include_admins=False,
        )

        self.assertEqual(updated, 1)
        self.assertEqual(failures, [])
        self.assertEqual(recipients, [ekip_role, actor, channel_mgr, guild_mgr, setup_granted])
        self.assertNotIn(everyone, recipients)
        self.assertNotIn(chat_mod, recipients)
        self.assertNotIn(normal, recipients)
        self.assertNotIn(admin_role, recipients)
        for _target, kwargs in cat.calls:
            self.assertEqual(kwargs, {"view_channel": True})

    async def test_http_exception_is_collected_and_remaining_targets_continue(self):
        ekip_role = FakeRole(20, "Ekip")
        guild = FakeGuild(roles=[ekip_role], default_role=FakeRole(0, "@everyone"))
        bad_ch = FakeChannel(1, "broken", fail=True)
        good_ch = FakeChannel(2, "working")

        updated, recipients, failures = await setup_mod._grant_setup_visibility(
            guild,
            [bad_ch, good_ch],
            extra_roles=[ekip_role],
            include_managers=False,
        )

        self.assertEqual(recipients, [ekip_role])
        self.assertEqual(updated, 1)
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0][0], "broken")
        self.assertEqual(good_ch.calls, [(ekip_role, {"view_channel": True})])


class TestLogSetupViewVisibility(unittest.IsolatedAsyncioTestCase):
    async def test_quick_setup_grants_non_owner_actor_and_selected_role_and_edits_response(self):
        everyone = FakeRole(0, "@everyone")
        admin_role = FakeRole(10, "Admin", administrator=True)
        ekip_role = FakeRole(20, "Ekip")
        actor = FakeMember(555, "kyrik", roles=[ekip_role])
        bot_member = FakeMember(999, "foxy")
        guild = FakeGuild(
            owner_id=1,
            me=bot_member,
            roles=[everyone, admin_role, ekip_role],
            default_role=everyone,
            members=[actor, bot_member],
        )
        db = FakeDB()
        bot = SimpleNamespace(db=db)
        view = setup_mod.LogSetupView(bot, loc="tr")
        view.selected_roles = [ekip_role]
        view.staff_role_ids = ["20"]

        interaction = SimpleNamespace(
            guild=guild,
            user=actor,
            locale="tr",
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
        )

        orig_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()
        try:
            await view.quick_setup(interaction)
        finally:
            asyncio.sleep = orig_sleep

        self.assertEqual(len(guild.created_categories), 1)
        self.assertEqual(len(guild.created_channels), 9)
        cat = guild.created_categories[0]
        targets_called = [t for t, _ in cat.calls]
        self.assertIn(everyone, targets_called)
        self.assertIn(bot_member, targets_called)
        self.assertIn(admin_role, targets_called)
        self.assertIn(ekip_role, targets_called)
        self.assertIn(actor, targets_called)
        # Bot must be granted view_channel BEFORE @everyone is closed (prevents self-lockout).
        self.assertLess(targets_called.index(bot_member), targets_called.index(everyone))
        interaction.edit_original_response.assert_awaited_once()
        _, kwargs = interaction.edit_original_response.await_args
        self.assertIsNone(kwargs["view"])
        self.assertIn("Hızlı kurulum tamamlandı", kwargs["embed"].description)

    async def test_grant_access_updates_existing_log_category_and_channels(self):
        everyone = FakeRole(0, "@everyone")
        admin_role = FakeRole(10, "Admin", administrator=True)
        ekip_role = FakeRole(20, "Ekip")
        actor = FakeMember(555, "kyrik", roles=[ekip_role])
        bot_member = FakeMember(999, "foxy")

        log_cat = FakeCategory(500, "Kumiho Loglar")
        ch_msg = FakeChannel(501, "mesaj-log", category=log_cat)
        ch_mod = FakeChannel(502, "mod-log", category=log_cat)
        log_cat.channels = [ch_msg, ch_mod]

        shared_cat = FakeCategory(600, "Genel")
        ch_voice = FakeChannel(601, "ses-log", category=shared_cat)
        ch_other = FakeChannel(602, "sohbet", category=shared_cat)
        shared_cat.channels = [ch_voice, ch_other]

        guild = FakeGuild(
            owner_id=1,
            me=bot_member,
            roles=[everyone, admin_role, ekip_role],
            default_role=everyone,
            members=[actor, bot_member],
            channels=[log_cat, ch_msg, ch_mod, shared_cat, ch_voice, ch_other],
        )
        db = FakeDB(log_row={"msg_channel": "501", "mod_channel": "502", "ses_channel": "601"})
        bot = SimpleNamespace(db=db)
        view = setup_mod.LogSetupView(bot, loc="tr")
        view.selected_roles = [ekip_role]
        view.staff_role_ids = ["20"]

        interaction = SimpleNamespace(
            guild=guild,
            user=actor,
            locale="tr",
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
        )

        orig_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()
        try:
            await view.grant_access(interaction)
        finally:
            asyncio.sleep = orig_sleep

        # Dedicated log category and all configured log channels receive Ekip + actor
        for target in (log_cat, ch_msg, ch_mod, ch_voice):
            granted_targets = [t for t, _ in target.calls]
            self.assertIn(ekip_role, granted_targets)
            self.assertIn(actor, granted_targets)

        # Shared non-log category and unrelated channel are untouched
        self.assertEqual(shared_cat.calls, [])
        self.assertEqual(ch_other.calls, [])

        interaction.edit_original_response.assert_awaited_once()
        _, kwargs = interaction.edit_original_response.await_args
        self.assertIs(kwargs["view"], view)
        self.assertIn("4", kwargs["embed"].description)
        self.assertIn(ekip_role.mention, kwargs["embed"].description)

    async def test_grant_access_warns_when_no_log_channels_configured(self):
        ekip_role = FakeRole(20, "Ekip")
        actor = FakeMember(555, "kyrik", roles=[ekip_role])
        guild = FakeGuild(owner_id=1, roles=[ekip_role], default_role=FakeRole(0, "@everyone"), members=[actor])
        bot = SimpleNamespace(db=FakeDB(log_row=None))
        view = setup_mod.LogSetupView(bot, loc="tr")
        interaction = SimpleNamespace(
            guild=guild,
            user=actor,
            locale="tr",
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
        )

        await view.grant_access(interaction)

        interaction.edit_original_response.assert_awaited_once()
        _, kwargs = interaction.edit_original_response.await_args
        self.assertIn("Henüz kurulmuş bir log kanalı bulunamadı", kwargs["embed"].description)

    async def test_ticket_quick_setup_grants_actor_and_configured_support_role(self):
        everyone = FakeRole(0, "@everyone")
        support_role = FakeRole(30, "Destek")
        actor = FakeMember(555, "kyrik", roles=[support_role])
        bot_member = FakeMember(999, "foxy")
        guild = FakeGuild(
            owner_id=1,
            me=bot_member,
            roles=[everyone, support_role],
            default_role=everyone,
            members=[actor, bot_member],
        )
        db = FakeDB(ticket_row={"support_role_id": "30", "admin_role_id": None})
        view = setup_mod.TicketSetupView(SimpleNamespace(db=db), loc="tr")
        interaction = SimpleNamespace(
            guild=guild,
            user=actor,
            locale="tr",
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
        )

        await view.quick_setup(interaction)

        cat = guild.created_categories[0]
        targets_called = [t for t, _ in cat.calls]
        self.assertIn(everyone, targets_called)
        self.assertIn(bot_member, targets_called)
        self.assertIn(support_role, targets_called)
        self.assertIn(actor, targets_called)

    async def test_log_setup_view_discord_component_limits_all_locales(self):
        from core.i18n import SUPPORTED_LOCALES

        for loc in SUPPORTED_LOCALES:
            view = setup_mod.LogSetupView(SimpleNamespace(), loc=loc)
            for item in view.children:
                if isinstance(item, discord.ui.Select):
                    if item.placeholder:
                        self.assertLessEqual(len(item.placeholder), 150, (loc, item.placeholder))
                    for opt in item.options:
                        self.assertLessEqual(len(opt.label), 100, (loc, opt.value, opt.label))
                        if opt.description:
                            self.assertLessEqual(
                                len(opt.description), 100, (loc, opt.value, opt.description)
                            )
                elif isinstance(item, discord.ui.RoleSelect):
                    if item.placeholder:
                        self.assertLessEqual(len(item.placeholder), 150, (loc, item.placeholder))
                elif isinstance(item, discord.ui.Button):
                    if item.label:
                        self.assertLessEqual(len(item.label), 80, (loc, item.label))

    async def test_quick_setup_passes_atomic_overwrites_when_supported(self):
        everyone = FakeRole(0, "@everyone")
        ekip_role = FakeRole(20, "Ekip")
        actor = FakeMember(555, "kyrik", roles=[ekip_role])
        bot_member = FakeMember(999, "foxy")
        guild = FakeGuild(
            owner_id=1,
            me=bot_member,
            roles=[everyone, ekip_role],
            default_role=everyone,
            members=[actor, bot_member],
        )

        async def _atomic_create_category(name, overwrites=None, reason=None):
            guild._next_id += 1
            cat = FakeCategory(guild._next_id, name)
            cat.overwrites = dict(overwrites or {})
            guild.created_categories.append(cat)
            guild.channels.append(cat)
            return cat

        guild.create_category = _atomic_create_category
        view = setup_mod.LogSetupView(SimpleNamespace(db=FakeDB()), loc="tr")
        view.selected_roles = [ekip_role]
        view.staff_role_ids = ["20"]
        interaction = SimpleNamespace(
            guild=guild,
            user=actor,
            locale="tr",
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
        )

        orig_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()
        try:
            await view.quick_setup(interaction)
        finally:
            asyncio.sleep = orig_sleep

        cat = guild.created_categories[0]
        self.assertFalse(cat.overwrites[everyone].view_channel)
        self.assertTrue(cat.overwrites[bot_member].view_channel)
        self.assertTrue(cat.overwrites[ekip_role].view_channel)
        self.assertTrue(cat.overwrites[actor].view_channel)
        # No post-creation set_permissions calls needed when atomic overwrites succeeded.
        self.assertEqual(cat.calls, [])


if __name__ == "__main__":
    unittest.main()
