"""UX-O XP multiplier removal panel tests (t_748b9afe) — unittest, stub interaction/db.

Flow: f.carpanpanel (prefix-only) -> panel button -> Select -> confirmation View
-> existing DELETE FROM level_multipliers path + _load_caches.
Format: python -m unittest tests.test_multiplier_remove_panel -v
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from Commands.leveling import (
    Leveling,
    MultiplierRemovePanelView,
    MultiplierRemoveSelectView,
    MultiplierRemoveConfirmView,
)


class _FakeDB:
    def __init__(self, rows=None, row=None):
        self.rows = rows or []
        self.row = row
        self.executed = []

    async def fetchall(self, query, *args):
        if "level_multipliers" in query:
            return list(self.rows)
        return []

    async def fetchone(self, query, *args):
        if "command_permissions" in query:
            return None
        if "level_multipliers" in query:
            return self.row
        return None

    async def execute(self, query, *args):
        self.executed.append((query, args))


class _FakeResponse:
    def __init__(self):
        self.deferred = False

    async def defer(self, *args, **kwargs):
        self.deferred = True


class _FakeFollowup:
    def __init__(self):
        self.sent = []

    async def send(self, content=None, *args, **kwargs):
        kwargs.setdefault("embed", None)
        kwargs.setdefault("view", None)
        kwargs.setdefault("ephemeral", False)
        self.sent.append({"content": content, **kwargs})


class _FakeMessage:
    def __init__(self):
        self.edits = []

    async def edit(self, **kwargs):
        self.edits.append(kwargs)


class _FakeInteraction:
    def __init__(self, user, guild, bot=None):
        self.user = user
        self.author = user
        self.guild = guild
        self.bot = bot
        self.client = bot
        self.response = _FakeResponse()
        self.followup = _FakeFollowup()
        self.message = _FakeMessage()


def _user(uid, *, administrator=True):
    return SimpleNamespace(
        id=uid,
        guild_permissions=SimpleNamespace(administrator=administrator),
        roles=[],
    )


ROLE = SimpleNamespace(id=777, name="VIP", mention="<@&777>")


def _guild(owner_id=999):
    return SimpleNamespace(
        id=111,
        owner_id=owner_id,
        get_role=lambda i: ROLE if i == 777 else None,
    )


def _button(view, label):
    return next(c for c in view.children if getattr(c, "label", None) == label)


def _cog(db):
    cog = Leveling.__new__(Leveling)
    cog.bot = SimpleNamespace(db=db)
    cog._load_calls = []

    async def _load():
        cog._load_calls.append(True)

    cog._load_caches = _load
    return cog


ROWS = [
    {"role_id": "777", "multiplier": 2.0},
    {"role_id": "888", "multiplier": 1.5},
]


class TestMultiplierPanelRegistry(unittest.TestCase):
    def test_carpanpanel_is_prefix_only_not_hybrid(self):
        from discord.ext import commands as discord_commands

        cog = Leveling.__new__(Leveling)
        names = {c.name for c in cog.__cog_commands__}
        self.assertIn("carpanpanel", names)
        cmd = next(c for c in cog.__cog_commands__ if c.name == "carpanpanel")
        self.assertNotIsInstance(cmd, discord_commands.HybridCommand)
        # No new slash node: carpanpanel must not be an app command.
        self.assertFalse(getattr(cmd, "app_command", None))

    def test_multiplier_remove_still_registered(self):
        # The existing hybrid subcommand registration must be preserved (no regression).
        group = Leveling.level_group  # HybridGroup descriptor/command
        sub_names = set()
        for cmd in getattr(group, "commands", group):
            sub_names.add(getattr(cmd, "name", None))
        self.assertIn("multiplier_remove", sub_names)


class TestMultiplierPanelCommand(unittest.TestCase):
    def _ctx(self, guild):
        sent = []

        async def defer(*args, **kwargs):
            sent.append({"deferred": True})

        async def send(content=None, **kwargs):
            sent.append({"content": content, **kwargs})

        return SimpleNamespace(
            guild=guild, author=_user(123), prefix="f.",
            defer=defer, send=send, _sent=sent,
        )

    def test_panel_command_sends_panel_view(self):
        cog = _cog(_FakeDB(rows=ROWS))
        ctx = self._ctx(_guild())
        asyncio.run(Leveling.level_multiplier_remove_panel.callback(cog, ctx))
        sends = [s for s in ctx._sent if "view" in s]
        self.assertEqual(len(sends), 1)
        self.assertIsInstance(sends[0]["view"], MultiplierRemovePanelView)
        self.assertEqual(sends[0]["view"].owner_id, 123)

    def test_panel_command_dm_rejected(self):
        cog = _cog(_FakeDB(rows=ROWS))
        ctx = self._ctx(None)
        asyncio.run(Leveling.level_multiplier_remove_panel.callback(cog, ctx))
        embeds = [s.get("embed") for s in ctx._sent if s.get("embed") is not None]
        self.assertTrue(any("Sunucuda" in (e.title or "") for e in embeds))


class TestInteractionCheck(unittest.TestCase):
    def test_all_views_owner_only(self):
        cog = _cog(_FakeDB())
        panel = MultiplierRemovePanelView(cog, 123)
        select = MultiplierRemoveSelectView(cog, 123, "111", ROWS, _guild())
        confirm = MultiplierRemoveConfirmView(cog, 123, "111", "777", "VIP", 2.0)
        for view in (panel, select, confirm):
            self.assertTrue(asyncio.run(view.interaction_check(
                SimpleNamespace(user=SimpleNamespace(id=123)))))
            self.assertFalse(asyncio.run(view.interaction_check(
                SimpleNamespace(user=SimpleNamespace(id=999)))))


class TestPanelFlow(unittest.TestCase):
    def test_button_select_confirm_delete(self):
        db = _FakeDB(rows=ROWS, row={"role_id": "777", "multiplier": 2.0})
        cog = _cog(db)
        inter = _FakeInteraction(_user(123), _guild(), bot=cog.bot)

        panel = MultiplierRemovePanelView(cog, 123)
        btn = _button(panel, "Çarpan Kaldır")
        asyncio.run(btn.callback(inter))

        select_view = inter.followup.sent[-1]["view"]
        self.assertIsInstance(select_view, MultiplierRemoveSelectView)
        select = select_view.children[0]
        self.assertEqual([o.value for o in select.options], ["777", "888"])
        # The role name is visible in the label; the user does not have to type role text.
        self.assertIn("VIP", select.options[0].label)

        select._values = ["777"]
        asyncio.run(select.callback(inter))
        confirm_view = inter.followup.sent[-1]["view"]
        self.assertIsInstance(confirm_view, MultiplierRemoveConfirmView)
        self.assertEqual(confirm_view.role_id, "777")

        cbtn = _button(confirm_view, "Evet, Kaldır")
        asyncio.run(cbtn.callback(inter))

        deletes = [e for e in db.executed if e[0].startswith("DELETE FROM level_multipliers")]
        self.assertEqual(len(deletes), 1)
        self.assertEqual(deletes[0][1], ("111", "777"))
        self.assertEqual(len(cog._load_calls), 1)
        embed = inter.followup.sent[-1]["embed"]
        self.assertIn("Kaldırıldı", embed.title)
        self.assertTrue(all(c.disabled for c in confirm_view.children))

    def test_panel_button_no_multipliers(self):
        cog = _cog(_FakeDB(rows=[]))
        inter = _FakeInteraction(_user(123), _guild())
        panel = MultiplierRemovePanelView(cog, 123)
        asyncio.run(_button(panel, "Çarpan Kaldır").callback(inter))
        embed = inter.followup.sent[-1]["embed"]
        self.assertIn("Bulunamadı", embed.title)
        self.assertIsNone(inter.followup.sent[-1]["view"])

    def test_select_truncates_at_25_with_list_note(self):
        rows = [{"role_id": str(1000 + i), "multiplier": 1.0} for i in range(30)]
        cog = _cog(_FakeDB(rows=rows))
        inter = _FakeInteraction(_user(123), _guild())
        panel = MultiplierRemovePanelView(cog, 123)
        asyncio.run(_button(panel, "Çarpan Kaldır").callback(inter))
        select_view = inter.followup.sent[-1]["view"]
        select = select_view.children[0]
        self.assertEqual(len(select.options), 25)
        self.assertIn("multiplier_list", inter.followup.sent[-1]["embed"].description)

    def test_cancel_no_delete(self):
        db = _FakeDB(rows=ROWS, row={"role_id": "777", "multiplier": 2.0})
        cog = _cog(db)
        inter = _FakeInteraction(_user(123), _guild())
        confirm = MultiplierRemoveConfirmView(cog, 123, "111", "777", "VIP", 2.0)
        asyncio.run(_button(confirm, "Vazgeç").callback(inter))
        self.assertEqual([e for e in db.executed if e[0].startswith("DELETE")], [])
        self.assertEqual(cog._load_calls, [])
        self.assertIn("İptal", inter.followup.sent[-1]["embed"].title)


class TestConfirmAuthorization(unittest.TestCase):
    def test_unauthorized_user_cannot_delete_at_confirm(self):
        # Even if the panel owner passes interaction_check, owner authority is
        # re-checked at confirmation time (the same kumiho "owner" check as the
        # existing command): a user who is neither admin nor guild owner cannot delete.
        db = _FakeDB(rows=ROWS, row={"role_id": "777", "multiplier": 2.0})
        cog = _cog(db)
        user = _user(123, administrator=False)
        inter = _FakeInteraction(user, _guild(owner_id=999), bot=cog.bot)
        confirm = MultiplierRemoveConfirmView(cog, 123, "111", "777", "VIP", 2.0)
        asyncio.run(_button(confirm, "Evet, Kaldır").callback(inter))
        self.assertEqual([e for e in db.executed if e[0].startswith("DELETE")], [])
        self.assertIn("Yetkisiz", inter.followup.sent[-1]["embed"].title)

    def test_confirm_missing_multiplier_no_delete(self):
        db = _FakeDB(rows=ROWS, row=None)
        cog = _cog(db)
        inter = _FakeInteraction(_user(123), _guild(), bot=cog.bot)
        confirm = MultiplierRemoveConfirmView(cog, 123, "111", "777", "VIP", 2.0)
        asyncio.run(_button(confirm, "Evet, Kaldır").callback(inter))
        self.assertEqual([e for e in db.executed if e[0].startswith("DELETE")], [])
        self.assertIn("Bulunamadı", inter.followup.sent[-1]["embed"].title)


class TestMultiplierRemoveRegression(unittest.TestCase):
    def test_existing_multiplier_remove_still_deletes(self):
        db = _FakeDB()
        cog = _cog(db)
        sent = []

        async def defer(*args, **kwargs):
            return None

        async def send(content=None, **kwargs):
            sent.append({"content": content, **kwargs})

        ctx = SimpleNamespace(
            guild=SimpleNamespace(id=111), author=_user(123), prefix="f.",
            defer=defer, send=send,
        )
        role = SimpleNamespace(id=777, name="VIP")
        asyncio.run(Leveling.level_multiplier_remove.callback(cog, ctx, role))
        deletes = [e for e in db.executed if e[0].startswith("DELETE FROM level_multipliers")]
        self.assertEqual(len(deletes), 1)
        self.assertEqual(deletes[0][1], ("111", "777"))
        self.assertEqual(len(cog._load_calls), 1)
        self.assertIn("Kaldırıldı", sent[-1]["embed"].title)


if __name__ == "__main__":
    unittest.main()
