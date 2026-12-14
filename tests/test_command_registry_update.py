"""FINAL-4: hardening of the bot_commands_registry update.

The CREATE (in its own try, swallowing ORA-00955) / ALTER / DELETE /
INSERT steps are separate: even if CREATE fails because the table
already exists, DELETE+INSERT still run; if DELETE fails, INSERT is
skipped so that no duplicate rows are created.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import main  # noqa: E402


def _cmd(name="ping", hidden=False, category="Genel"):
    return SimpleNamespace(
        hidden=hidden,
        cog=SimpleNamespace(category=category) if category else None,
        short_doc="Ping komutu",
        callback=SimpleNamespace(),
        qualified_name=name,
    )


class _FakeDB:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on or {}

    async def execute(self, sql, *args):
        self.calls.append((sql, args))
        for prefix, exc in self.fail_on.items():
            if sql.strip().upper().startswith(prefix):
                raise exc
        return None

    def kinds(self):
        out = []
        for sql, _ in self.calls:
            s = sql.strip().upper()
            out.append(s.split()[0])
        return out


class TestUpdateBotCommandsRegistry(unittest.IsolatedAsyncioTestCase):
    async def test_happy_path_creates_deletes_inserts(self):
        db = _FakeDB()
        n = await main._update_bot_commands_registry(db, [_cmd(), _cmd("yardim")])
        self.assertEqual(n, 2)
        self.assertEqual(db.kinds()[:3], ["CREATE", "ALTER", "DELETE"])
        inserts = [c for c in db.calls if c[0].strip().upper().startswith("INSERT")]
        self.assertEqual(len(inserts), 2)
        self.assertEqual(inserts[0][1][0], "ping")

    async def test_create_ora_00955_is_swallowed_and_delete_insert_run(self):
        db = _FakeDB(fail_on={"CREATE": Exception("ORA-00955: name is already used by an existing object")})
        n = await main._update_bot_commands_registry(db, [_cmd()])
        self.assertEqual(n, 1)
        self.assertIn("DELETE", db.kinds())
        self.assertIn("INSERT", db.kinds())

    async def test_create_other_error_still_attempts_delete_insert(self):
        db = _FakeDB(fail_on={"CREATE": Exception("ORA-01031: insufficient privileges")})
        n = await main._update_bot_commands_registry(db, [_cmd()])
        self.assertEqual(n, 1)
        self.assertIn("INSERT", db.kinds())

    async def test_delete_failure_skips_inserts(self):
        db = _FakeDB(fail_on={"DELETE": Exception("ORA-00060: deadlock")})
        n = await main._update_bot_commands_registry(db, [_cmd()])
        self.assertEqual(n, 0)
        self.assertNotIn("INSERT", db.kinds())

    async def test_hidden_commands_skipped_and_defaults(self):
        db = _FakeDB()
        gizli = _cmd("gizli", hidden=True)
        cogsiz = _cmd("cogsuz", category=None)
        cogsiz.short_doc = ""
        n = await main._update_bot_commands_registry(db, [gizli, cogsiz])
        self.assertEqual(n, 1)
        inserts = [c for c in db.calls if c[0].strip().upper().startswith("INSERT")]
        self.assertEqual(inserts[0][1][1], "Diğer")
        self.assertEqual(inserts[0][1][2], "Açıklama yok.")
        self.assertEqual(inserts[0][1][3], "public")

    async def test_insert_failure_returns_partial_count(self):
        db = _FakeDB()
        orig = db.execute

        async def flaky(sql, *a):
            if sql.strip().upper().startswith("INSERT") and a and a[0] == "ikinci":
                raise Exception("ORA-00001: unique constraint")
            return await orig(sql, *a)

        db.execute = flaky
        n = await main._update_bot_commands_registry(db, [_cmd("birinci"), _cmd("ikinci"), _cmd("ucuncu")])
        self.assertEqual(n, 1)


if __name__ == "__main__":
    unittest.main()
