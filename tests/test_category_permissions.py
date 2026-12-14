"""CATPERM: category-permissions sync/set-role + setup admin visibility.

Fake guild/category/channel/role objects only (no Discord, no DB):
- overwrite copying correctness (flags preserved, copies not aliases,
  0.5s delay only BETWEEN channels, failing channel collected, run continues)
- set-role scope (category + every channel under it)
- _grant_admin_visibility role selection (bot member + administrator roles,
  everyone/normal roles excluded)
- confirm-view flow at helper level (nothing runs before approval, cancel
  changes nothing, double-click cannot re-run)
- error path (not a category) sends the Turkish message, changes nothing
"""
from __future__ import annotations

import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord import app_commands  # noqa: E402

from Commands.administration.permissions import (  # noqa: E402
    CategorySyncConfirmView,
    Permissions,
    _apply_overwrites_to_channels,
    _apply_role_visibility,
    _copy_overwrite,
    _is_category_channel,
    _parse_visibility,
    _validate_category,
)
from Commands.administration.setup import _grant_admin_visibility  # noqa: E402


# --- fakes -------------------------------------------------------------------

class FakeRole:
    def __init__(self, rid, name="rol", administrator=False):
        self.id = rid
        self.name = name
        self.mention = f"<@&{rid}>"
        self.permissions = SimpleNamespace(administrator=administrator)


class FakeMember:
    def __init__(self, uid):
        self.id = uid
        self.name = "bot"


class FakeChannel:
    """Plain channel: records set_permissions calls, optionally fails."""

    def __init__(self, cid, name, fail=False):
        self.id = cid
        self.name = name
        self.fail = fail
        self.calls = []

    async def set_permissions(self, target, **kwargs):
        self.calls.append((target, kwargs))
        if self.fail:
            raise RuntimeError("yetki yok")


class FakeCategory(FakeChannel):
    def __init__(self, cid, name, channels=(), overwrites=None, fail=False):
        super().__init__(cid, name, fail=fail)
        self.channels = list(channels)
        self.overwrites = dict(overwrites or {})


class FakeGuild:
    def __init__(self, me=None, roles=(), default_role=None):
        self.me = me
        self.roles = list(roles)
        self.default_role = default_role


def _sleep_recorder():
    delays = []

    async def _sleep(delay):
        delays.append(delay)

    return delays, _sleep


def _button(view, label):
    return next(c for c in view.children if getattr(c, "label", None) == label)


def _fake_interaction(user_id=111):
    message = SimpleNamespace(edit=AsyncMock())
    return SimpleNamespace(
        user=SimpleNamespace(id=user_id),
        response=SimpleNamespace(
            defer=AsyncMock(), send_message=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
        message=message,
    )


def _fake_ctx(author_id=111):
    message = SimpleNamespace(edit=AsyncMock())
    return SimpleNamespace(
        defer=AsyncMock(),
        send=AsyncMock(return_value=message),
        author=SimpleNamespace(id=author_id),
        guild=SimpleNamespace(id=999),
        interaction=None,
    ), message


# --- overwrite copying -------------------------------------------------------

class TestCopyOverwrite(unittest.TestCase):
    def test_flags_preserved_and_copied_not_aliased(self):
        ow = discord.PermissionOverwrite(
            view_channel=False, send_messages=True, connect=None)
        copied = _copy_overwrite(ow)
        self.assertIsNot(copied, ow)
        self.assertEqual(copied.view_channel, ow.view_channel)
        self.assertEqual(copied.send_messages, ow.send_messages)
        self.assertIsNone(copied.connect)
        # mutating the copy must not touch the source
        copied.view_channel = True
        self.assertFalse(ow.view_channel)


class TestApplyOverwrites(unittest.IsolatedAsyncioTestCase):
    async def test_copies_category_overwrites_to_all_channels(self):
        role = FakeRole(10)
        member = FakeMember(20)
        ow_role = discord.PermissionOverwrite(view_channel=False)
        ow_member = discord.PermissionOverwrite(view_channel=True, send_messages=False)
        ch1, ch2 = FakeChannel(1, "a"), FakeChannel(2, "b")
        cat = FakeCategory(99, "Kategori", channels=[ch1, ch2],
                           overwrites={role: ow_role, member: ow_member})
        delays, fake_sleep = _sleep_recorder()
        progress = []

        async def on_progress(done, total, channel):
            progress.append((done, total, channel.name))

        applied, failures = await _apply_overwrites_to_channels(
            cat, on_progress=on_progress, sleep=fake_sleep)

        self.assertEqual(applied, 2)
        self.assertEqual(failures, [])
        for ch in (ch1, ch2):
            self.assertEqual([t for t, _ in ch.calls], [role, member])
            got_role = ch.calls[0][1]["overwrite"]
            got_member = ch.calls[1][1]["overwrite"]
            self.assertFalse(got_role.view_channel)
            self.assertTrue(got_member.view_channel)
            self.assertFalse(got_member.send_messages)
            self.assertIsNot(got_role, ow_role)
        # delay only BETWEEN channels (2 channels -> exactly one wait)
        self.assertEqual(delays, [0.5])
        self.assertEqual(progress, [(1, 2, "a"), (2, 2, "b")])

    async def test_failing_channel_collected_and_run_continues(self):
        role = FakeRole(10)
        ow = discord.PermissionOverwrite(view_channel=False)
        ch1 = FakeChannel(1, "iyi-1")
        bad = FakeChannel(2, "kotu", fail=True)
        ch3 = FakeChannel(3, "iyi-2")
        cat = FakeCategory(99, "K", channels=[ch1, bad, ch3], overwrites={role: ow})
        _delays, fake_sleep = _sleep_recorder()

        applied, failures = await _apply_overwrites_to_channels(cat, sleep=fake_sleep)

        self.assertEqual(applied, 2)
        self.assertEqual(len(failures), 1)
        self.assertIn("kotu", failures[0][0])
        self.assertIn("yetki yok", failures[0][1])
        self.assertEqual(len(ch3.calls), 1)  # later channels still processed


class TestApplyRoleVisibility(unittest.IsolatedAsyncioTestCase):
    async def test_applies_to_category_and_all_channels(self):
        role = FakeRole(10)
        ch1, ch2 = FakeChannel(1, "a"), FakeChannel(2, "b")
        cat = FakeCategory(99, "K", channels=[ch1, ch2])
        delays, fake_sleep = _sleep_recorder()

        applied, failures = await _apply_role_visibility(
            cat, role, True, sleep=fake_sleep)

        self.assertEqual((applied, failures), (3, []))
        for target in (cat, ch1, ch2):
            self.assertEqual(target.calls, [(role, {"view_channel": True})])
        self.assertEqual(delays, [0.5, 0.5])  # between targets only

    async def test_close_visibility(self):
        role = FakeRole(10)
        ch1 = FakeChannel(1, "a")
        cat = FakeCategory(99, "K", channels=[ch1])
        _d, fake_sleep = _sleep_recorder()
        applied, _f = await _apply_role_visibility(cat, role, False, sleep=fake_sleep)
        self.assertEqual(applied, 2)
        self.assertEqual(cat.calls[0][1], {"view_channel": False})


class TestParseVisibility(unittest.TestCase):
    def test_tokens(self):
        self.assertIs(_parse_visibility("ac"), True)
        self.assertIs(_parse_visibility("kapat"), False)
        self.assertIs(_parse_visibility("AÇ"), True)
        self.assertIs(_parse_visibility(True), True)
        self.assertIs(_parse_visibility(False), False)
        self.assertIs(_parse_visibility(
            app_commands.Choice(name="aç", value="ac")), True)
        self.assertIsNone(_parse_visibility("belki"))
        self.assertIsNone(_parse_visibility(""))


class TestCategoryValidation(unittest.TestCase):
    def test_plain_channel_is_not_a_category(self):
        ch = FakeChannel(1, "metin-kanali")
        self.assertFalse(_is_category_channel(ch))
        error = _validate_category(ch)
        self.assertIsNotNone(error)
        self.assertIn("kategori değil", error)

    def test_category_and_none(self):
        cat = FakeCategory(99, "K", channels=[FakeChannel(1, "a")])
        self.assertTrue(_is_category_channel(cat))
        self.assertIsNone(_validate_category(cat))
        self.assertIsNotNone(_validate_category(None))

    def test_category_with_no_channels_is_still_a_category(self):
        cat = FakeCategory(99, "Bos", channels=[])
        self.assertIsNone(_validate_category(cat))


# --- setup admin visibility --------------------------------------------------

class TestGrantAdminVisibility(unittest.IsolatedAsyncioTestCase):
    async def test_bot_and_admin_roles_only(self):
        everyone = FakeRole(0, "@everyone", administrator=False)
        admin_a = FakeRole(10, "AdminA", administrator=True)
        admin_b = FakeRole(11, "AdminB", administrator=True)
        normal = FakeRole(12, "Uye", administrator=False)
        bot_member = FakeMember(4242)
        guild = FakeGuild(me=bot_member,
                          roles=[everyone, admin_a, normal, admin_b],
                          default_role=everyone)
        cat = FakeCategory(99, "Kumiho Loglar")

        granted = await _grant_admin_visibility(guild, cat)

        self.assertEqual(granted, [bot_member, admin_a, admin_b])
        self.assertEqual([t for t, _ in cat.calls], [bot_member, admin_a, admin_b])
        for _target, kwargs in cat.calls:
            self.assertEqual(kwargs, {"view_channel": True})
        self.assertNotIn(everyone, [t for t, _ in cat.calls])
        self.assertNotIn(normal, [t for t, _ in cat.calls])

    async def test_everyone_never_granted_even_if_flagged_admin(self):
        everyone = FakeRole(0, "@everyone", administrator=True)
        guild = FakeGuild(me=FakeMember(1), roles=[everyone], default_role=everyone)
        cat = FakeCategory(99, "K")
        granted = await _grant_admin_visibility(guild, cat)
        self.assertNotIn(everyone, granted)

    async def test_missing_me_and_roles_is_noop(self):
        cat = FakeCategory(99, "K")
        granted = await _grant_admin_visibility(FakeGuild(), cat)
        self.assertEqual(granted, [])
        self.assertEqual(cat.calls, [])

    def test_both_quick_setups_call_the_helper(self):
        with open(os.path.join(PROJECT_ROOT, "Commands", "administration",
                               "setup.py"), encoding="utf-8") as fh:
            src = fh.read()
        # LogSetupView + TicketSetupView quick_setup, one call each.
        self.assertEqual(src.count("await _grant_admin_visibility(guild, category)"), 2)


# --- confirm view ------------------------------------------------------------

class TestCategorySyncConfirmView(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_runs_nothing(self):
        ran = []

        async def on_confirm(interaction):
            ran.append(interaction)

        cat = FakeCategory(99, "K", channels=[FakeChannel(1, "a")])
        view = CategorySyncConfirmView(111, cat, on_confirm=on_confirm)
        inter = _fake_interaction()

        await _button(view, "❌ Vazgeç").callback(inter)

        self.assertEqual(ran, [])
        self.assertFalse(view.confirmed)
        inter.message.edit.assert_awaited()

    async def test_confirm_runs_once_only(self):
        ran = []

        async def on_confirm(interaction):
            ran.append(interaction)

        cat = FakeCategory(99, "K", channels=[FakeChannel(1, "a")])
        view = CategorySyncConfirmView(111, cat, on_confirm=on_confirm)
        inter = _fake_interaction()

        await _button(view, "✅ Evet, senkronize et").callback(inter)
        await _button(view, "✅ Evet, senkronize et").callback(inter)

        self.assertEqual(len(ran), 1)
        self.assertTrue(view.confirmed)

    async def test_only_owner_may_use_the_view(self):
        view = CategorySyncConfirmView(111, FakeCategory(99, "K"))
        self.assertTrue(await view.interaction_check(_fake_interaction(111)))
        stranger = _fake_interaction(222)
        self.assertFalse(await view.interaction_check(stranger))
        stranger.response.send_message.assert_awaited()


# --- command level -----------------------------------------------------------

class TestCategoryPermissionsCommands(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cog = Permissions(MagicMock())

    def test_group_registration(self):
        grp = self.cog.category_permissions_group
        self.assertEqual(grp.name, "category-permissions")
        self.assertIn("kategori-izinleri", grp.aliases)
        subs = {c.name: c for c in grp.commands}
        self.assertEqual(set(subs), {"sync", "set-role"})
        self.assertIn("senkronize", subs["sync"].aliases)
        self.assertIn("rol-ayarla", subs["set-role"].aliases)
        for cmd in subs.values():
            self.assertIsInstance(cmd, discord.ext.commands.HybridCommand)
        self.assertIn("kategori-izinleri", grp.help or "")

    async def test_sync_sends_confirmation_and_changes_nothing_yet(self):
        role = FakeRole(10)
        ow = discord.PermissionOverwrite(view_channel=False)
        ch1, ch2 = FakeChannel(1, "a"), FakeChannel(2, "b")
        cat = FakeCategory(99, "Loglar", channels=[ch1, ch2], overwrites={role: ow})
        ctx, _msg = _fake_ctx()

        await Permissions.category_sync.callback(self.cog, ctx, cat)

        ctx.send.assert_awaited_once()
        kwargs = ctx.send.await_args.kwargs
        self.assertIsInstance(kwargs["view"], CategorySyncConfirmView)
        self.assertIn("2 kanala", kwargs["content"])
        # no channel changes before approval
        self.assertEqual(ch1.calls, [])
        self.assertEqual(ch2.calls, [])

    async def test_sync_rejects_non_category(self):
        ctx, _msg = _fake_ctx()
        not_cat = FakeChannel(5, "metin")

        await Permissions.category_sync.callback(self.cog, ctx, not_cat)

        sent = ctx.send.await_args
        embed = sent.kwargs["embed"]
        self.assertIn("kategori değil", embed.description)
        self.assertNotIn("view", sent.kwargs)

    async def test_set_role_applies_across_category_and_channels(self):
        role = FakeRole(10)
        ch1 = FakeChannel(1, "a")
        cat = FakeCategory(99, "K", channels=[ch1])
        ctx, message = _fake_ctx()

        await Permissions.category_set_role.callback(self.cog, ctx, cat, role, "ac")

        self.assertEqual(cat.calls, [(role, {"view_channel": True})])
        self.assertEqual(ch1.calls, [(role, {"view_channel": True})])
        final = message.edit.await_args.kwargs["content"]
        self.assertIn("açıldı", final)
        self.assertIn("<@&10>", final)

    async def test_set_role_invalid_visibility_changes_nothing(self):
        role = FakeRole(10)
        ch1 = FakeChannel(1, "a")
        cat = FakeCategory(99, "K", channels=[ch1])
        ctx, _msg = _fake_ctx()

        await Permissions.category_set_role.callback(self.cog, ctx, cat, role, "belki")

        embed = ctx.send.await_args.kwargs["embed"]
        self.assertIn("Geçersiz görünüm", embed.description)
        self.assertEqual(cat.calls, [])
        self.assertEqual(ch1.calls, [])


if __name__ == "__main__":
    unittest.main()
