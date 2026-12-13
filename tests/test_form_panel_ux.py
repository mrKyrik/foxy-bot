"""UX-M form deletion panel tests (t_6b62781c) — unittest, stub interaction/db.

Flow: f.formpanel (prefix-only) -> panel button -> Select -> confirmation View -> DELETE.
Format: python -m unittest tests.test_form_panel_ux -v
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from Commands.forms import (
    FormsCog,
    FormDeletePanelView,
    FormDeleteSelectView,
    FormDeleteConfirmView,
)


class _FakeDB:
    def __init__(self, rows=None, row=None):
        self.rows = rows or []
        self.row = row
        self.executed = []

    async def fetchall(self, query, *args):
        if "custom_forms" in query:
            return list(self.rows)
        return []

    async def fetchone(self, query, *args):
        if "command_permissions" in query:
            return None
        if "custom_forms" in query:
            return self.row
        return None

    async def execute(self, query, *args):
        self.executed.append((query, args))


class _FakeBot:
    user = None

    def __init__(self, db):
        self.db = db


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
    def __init__(self, bot, user, guild):
        self.bot = bot
        self.client = bot
        self.user = user
        self.author = user
        self.guild = guild
        self.response = _FakeResponse()
        self.followup = _FakeFollowup()
        self.message = _FakeMessage()


def _user(uid, *, administrator=True):
    return SimpleNamespace(
        id=uid,
        guild_permissions=SimpleNamespace(administrator=administrator),
        roles=[],
    )


def _guild(owner_id=999):
    return SimpleNamespace(id=111, owner_id=owner_id)


def _button(view, label):
    return next(c for c in view.children if getattr(c, "label", None) == label)


ROWS = [
    {"form_id": "itiraf", "title": "İtiraf Formu"},
    {"form_id": "kayit", "title": "Kayıt Formu"},
]


class TestFormPanelRegistry(unittest.TestCase):
    def test_formpanel_is_prefix_only_not_hybrid(self):
        from discord.ext import commands as discord_commands

        cog = FormsCog.__new__(FormsCog)
        names = {c.name for c in cog.__cog_commands__}
        self.assertIn("formpanel", names)
        cmd = next(c for c in cog.__cog_commands__ if c.name == "formpanel")
        self.assertNotIsInstance(cmd, discord_commands.HybridCommand)
        # FINAL5-G5: form_sil is now the /form sil leaf (hybrid); the
        # form_delete prefix-only shim delegates to the same body.
        form_group = next(c for c in cog.__cog_commands__ if c.name == "form")
        sil = next(c for c in form_group.commands if c.name == "sil")
        self.assertIsInstance(sil, discord_commands.HybridCommand)


class TestFormPanelCommand(unittest.TestCase):
    def _ctx(self, bot, guild):
        sent = []

        async def defer(*args, **kwargs):
            sent.append({"deferred": True})

        async def send(content=None, **kwargs):
            sent.append({"content": content, **kwargs})

        return SimpleNamespace(
            bot=bot, guild=guild, author=_user(123), prefix="f.",
            defer=defer, send=send, _sent=sent,
        )

    def test_panel_command_sends_panel_view(self):
        db = _FakeDB(rows=ROWS)
        bot = _FakeBot(db)
        cog = FormsCog.__new__(FormsCog)
        cog.bot = bot
        ctx = self._ctx(bot, _guild())
        asyncio.run(FormsCog.form_panel.callback(cog, ctx))
        sends = [s for s in ctx._sent if "view" in s]
        self.assertEqual(len(sends), 1)
        self.assertIsInstance(sends[0]["view"], FormDeletePanelView)
        self.assertEqual(sends[0]["view"].owner_id, 123)

    def test_panel_command_dm_rejected(self):
        db = _FakeDB(rows=ROWS)
        bot = _FakeBot(db)
        cog = FormsCog.__new__(FormsCog)
        cog.bot = bot
        ctx = self._ctx(bot, None)
        asyncio.run(FormsCog.form_panel.callback(cog, ctx))
        embeds = [s.get("embed") for s in ctx._sent if s.get("embed") is not None]
        self.assertTrue(any("Sunucuda" in (e.title or "") for e in embeds))


class TestInteractionCheck(unittest.TestCase):
    def test_all_views_owner_only(self):
        bot = _FakeBot(_FakeDB())
        panel = FormDeletePanelView(bot, 123)
        select = FormDeleteSelectView(bot, 123, "111", ROWS)
        confirm = FormDeleteConfirmView(bot, 123, "111", "itiraf", "İtiraf Formu")
        for view in (panel, select, confirm):
            self.assertTrue(asyncio.run(view.interaction_check(
                SimpleNamespace(user=SimpleNamespace(id=123)))))
            self.assertFalse(asyncio.run(view.interaction_check(
                SimpleNamespace(user=SimpleNamespace(id=999)))))


class TestPanelFlow(unittest.TestCase):
    def test_button_select_confirm_delete(self):
        db = _FakeDB(rows=ROWS, row={"form_id": "itiraf", "title": "İtiraf Formu"})
        bot = _FakeBot(db)
        user = _user(123, administrator=True)
        inter = _FakeInteraction(bot, user, _guild())

        panel = FormDeletePanelView(bot, 123)
        btn = _button(panel, "Form Sil")
        asyncio.run(btn.callback(inter))

        select_view = inter.followup.sent[-1]["view"]
        self.assertIsInstance(select_view, FormDeleteSelectView)
        select = select_view.children[0]
        self.assertEqual([o.value for o in select.options], ["itiraf", "kayit"])

        select._values = ["itiraf"]  # discord.py Select.values is read-only; use _values
        asyncio.run(select.callback(inter))
        confirm_view = inter.followup.sent[-1]["view"]
        self.assertIsInstance(confirm_view, FormDeleteConfirmView)
        self.assertEqual(confirm_view.form_id, "itiraf")

        cbtn = _button(confirm_view, "Evet, Sil")
        asyncio.run(cbtn.callback(inter))

        deletes = [e for e in db.executed if e[0].startswith("DELETE FROM custom_forms")]
        self.assertEqual(len(deletes), 1)
        self.assertEqual(deletes[0][1], ("itiraf", "111"))
        embed = inter.followup.sent[-1]["embed"]
        self.assertIn("Silindi", embed.title)
        self.assertTrue(all(c.disabled for c in confirm_view.children))

    def test_panel_button_no_forms(self):
        db = _FakeDB(rows=[])
        bot = _FakeBot(db)
        inter = _FakeInteraction(bot, _user(123), _guild())
        panel = FormDeletePanelView(bot, 123)
        asyncio.run(_button(panel, "Form Sil").callback(inter))
        embed = inter.followup.sent[-1]["embed"]
        self.assertIn("Bulunamadı", embed.title)
        self.assertIsNone(inter.followup.sent[-1]["view"])

    def test_cancel_no_delete(self):
        db = _FakeDB(rows=ROWS, row={"form_id": "itiraf", "title": "İtiraf Formu"})
        bot = _FakeBot(db)
        inter = _FakeInteraction(bot, _user(123), _guild())
        confirm = FormDeleteConfirmView(bot, 123, "111", "itiraf", "İtiraf Formu")
        asyncio.run(_button(confirm, "Vazgeç").callback(inter))
        self.assertEqual([e for e in db.executed if e[0].startswith("DELETE")], [])
        self.assertIn("İptal", inter.followup.sent[-1]["embed"].title)


class TestConfirmAuthorization(unittest.TestCase):
    def test_unauthorized_user_cannot_delete_at_confirm(self):
        # Even if the panel owner passes interaction_check, at confirmation
        # time the owner permission (the same kumiho "owner" check as
        # form_sil) is re-checked: a user who is neither admin nor guild
        # owner cannot delete.
        db = _FakeDB(rows=ROWS, row={"form_id": "itiraf", "title": "İtiraf Formu"})
        bot = _FakeBot(db)
        user = _user(123, administrator=False)
        inter = _FakeInteraction(bot, user, _guild(owner_id=999))
        confirm = FormDeleteConfirmView(bot, 123, "111", "itiraf", "İtiraf Formu")
        asyncio.run(_button(confirm, "Evet, Sil").callback(inter))
        self.assertEqual([e for e in db.executed if e[0].startswith("DELETE")], [])
        self.assertIn("Yetkisiz", inter.followup.sent[-1]["embed"].title)

    def test_confirm_missing_form_no_delete(self):
        db = _FakeDB(rows=ROWS, row=None)
        bot = _FakeBot(db)
        inter = _FakeInteraction(bot, _user(123), _guild())
        confirm = FormDeleteConfirmView(bot, 123, "111", "yok", "Yok")
        asyncio.run(_button(confirm, "Evet, Sil").callback(inter))
        self.assertEqual([e for e in db.executed if e[0].startswith("DELETE")], [])
        self.assertIn("Bulunamadı", inter.followup.sent[-1]["embed"].title)


class TestFormSilRegression(unittest.TestCase):
    def _ctx(self, bot):
        sent = []
        ctx = SimpleNamespace(
            bot=bot, guild=SimpleNamespace(id=111), author=_user(123),
            prefix="f.", sent=sent,
        )

        async def defer(*args, **kwargs):
            return None

        async def send(content=None, **kwargs):
            sent.append({"content": content, **kwargs})

        ctx.defer = defer
        ctx.send = send
        return ctx

    def test_form_sil_existing_form_deletes(self):
        db = _FakeDB(row={"form_id": "itiraf", "title": "İtiraf Formu"})
        bot = _FakeBot(db)
        cog = FormsCog.__new__(FormsCog)
        cog.bot = bot
        ctx = self._ctx(bot)
        asyncio.run(FormsCog.form_sil.callback(cog, ctx, "itiraf"))
        deletes = [e for e in db.executed if e[0].startswith("DELETE")]
        self.assertEqual(len(deletes), 1)
        self.assertIn("Silindi", ctx.sent[-1]["embed"].title)


if __name__ == "__main__":
    unittest.main()
