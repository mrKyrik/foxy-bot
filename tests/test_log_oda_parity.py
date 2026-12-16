"""flow20: f.log oda + voice camera Discord parity leaves.

The oda toggles (oda_create_on/oda_delete_on/oda_update_on) and
ses_camera_on were web-only: no f.log leaf wrote those columns while the
other 26 toggles had dual-write equivalents via ``_toggle_log``. These
tests pin the new leaves write both ``log_settings`` and
``db_log_settings`` (via fake ctx/db), carry the same (empty) check list
as sibling leaves, and that the new bot locale keys exist in all five
locales at their alphabetical positions. No live Discord/DB.
"""
import asyncio
import json
import os
import re
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

NEW_LEAVES = {
    "log oda create": "oda_create_on",
    "log oda delete": "oda_delete_on",
    "log oda update": "oda_update_on",
    "log voice camera": "ses_camera_on",
}
SIBLINGS = ("log voice stream", "log role add", "log text delete")
LOCALES = ("tr", "en", "de", "fr", "es")


def _load(loc):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _commands_by_qualified():
    from Commands.administration.settings import Settings

    cog = Settings(SimpleNamespace())
    out = {}

    def walk(cmd):
        out[cmd.qualified_name] = cmd
        for sub in getattr(cmd, "commands", []) or []:
            walk(sub)

    for cmd in cog.get_commands():
        walk(cmd)
    return cog, out


class _FakeDB:
    def __init__(self):
        self.calls = []

    async def execute(self, sql, *params):
        self.calls.append((sql, params))
        return None


def _fake_ctx(bot):
    sent = []

    async def send(*args, **kwargs):
        sent.append((args, kwargs))

    ctx = SimpleNamespace(
        bot=bot,
        guild=SimpleNamespace(id=42),
        author=SimpleNamespace(id=7),
        send=send,
    )
    return ctx, sent


class TestOdaCameraLogParity(unittest.TestCase):
    def test_each_new_leaf_writes_both_tables(self):
        cog, cmds = _commands_by_qualified()
        for qualified, column in NEW_LEAVES.items():
            for state, val in (("off", 0), ("on", 1)):
                with self.subTest(qualified=qualified, state=state):
                    cmd = cmds[qualified]
                    db = _FakeDB()
                    cog.bot = SimpleNamespace(db=db)
                    ctx, sent = _fake_ctx(cog.bot)
                    asyncio.run(cmd.callback(cog, ctx, state))
                    updates = {
                        sql: params
                        for sql, params in db.calls
                        if sql.startswith("UPDATE ")
                    }
                    self.assertEqual(
                        updates.get(f"UPDATE log_settings SET {column}=? WHERE guild_id=?"),
                        (val, "42"),
                    )
                    self.assertEqual(
                        updates.get(f"UPDATE db_log_settings SET {column}=? WHERE guild_id=?"),
                        (val, "42"),
                    )
                    self.assertTrue(sent, "leaf must confirm to the user")

    def test_permission_checks_match_siblings(self):
        _, cmds = _commands_by_qualified()
        for qualified in SIBLINGS:
            self.assertIn(qualified, cmds)
        sibling_checks = {q: list(cmds[q].checks) for q in SIBLINGS}
        ref = sibling_checks[SIBLINGS[0]]
        for q, checks in sibling_checks.items():
            self.assertEqual(checks, ref, q)
        for qualified in NEW_LEAVES:
            self.assertIn(qualified, cmds)
            self.assertEqual(list(cmds[qualified].checks), ref, qualified)
            # Parent groups carry no extra gate either.
            parent = cmds[qualified].parent
            self.assertEqual(list(parent.checks), list(cmds[SIBLINGS[0]].parent.checks), qualified)

    def test_all_toggle_columns_have_a_leaf(self):
        from core.database import LOG_TOGGLE_COLUMNS

        with open(
            os.path.join(PROJECT_ROOT, "Commands", "administration", "settings.py"),
            encoding="utf-8",
        ) as fh:
            source = fh.read()
        written = set(re.findall(r'_toggle_log\(ctx, "(\w+_on)"', source))
        self.assertEqual(written, set(LOG_TOGGLE_COLUMNS))
        self.assertEqual(len(written), len(LOG_TOGGLE_COLUMNS))

    def test_locale_keys_parity_and_alphabetical_pins(self):
        new_logsys = [
            "label_oda_create", "label_oda_delete", "label_oda_update", "usage_oda",
        ]
        new_cmd = [
            "log-oda", "log-oda-create", "log-oda-delete", "log-oda-update",
            "log-voice-camera",
        ]
        for loc in LOCALES:
            with self.subTest(loc=loc):
                data = _load(loc)
                logsys, cmd = data["logsys"], data["cmd"]
                for key in new_logsys:
                    self.assertIn(key, logsys, f"{loc} logsys.{key}")
                    self.assertTrue(logsys[key].strip())
                # Pre-existing camera label is reused, not duplicated.
                self.assertIn("label_ses_camera", logsys)
                for key in new_cmd:
                    self.assertIn(key, cmd, f"{loc} cmd.{key}")
                    help_text = cmd[key].get("help", "")
                    self.assertTrue(help_text.strip(), f"{loc} cmd.{key}")
                # Placeholder parity for the usage string.
                self.assertEqual(
                    set(re.findall(r"\{(\w+)\}", logsys["usage_oda"])), {"cmd"}
                )
                self.assertIn("camera", logsys["usage_voice"])
                self.assertIn("camera", cmd["log-voice"]["help"])
                # Alphabetical positions.
                lkeys = list(logsys)
                self.assertLess(lkeys.index("label_msg_edit"), lkeys.index("label_oda_create"))
                self.assertLess(lkeys.index("label_oda_create"), lkeys.index("label_oda_delete"))
                self.assertLess(lkeys.index("label_oda_delete"), lkeys.index("label_oda_update"))
                self.assertLess(lkeys.index("label_oda_update"), lkeys.index("label_role_add"))
                self.assertLess(lkeys.index("usage_mod"), lkeys.index("usage_oda"))
                self.assertLess(lkeys.index("usage_oda"), lkeys.index("usage_role"))
                ckeys = list(cmd)
                self.assertEqual(ckeys, sorted(ckeys), f"{loc} cmd keys sorted")
                self.assertLess(ckeys.index("log-mod-role"), ckeys.index("log-oda"))
                self.assertLess(ckeys.index("log-oda-update"), ckeys.index("log-role"))
                self.assertLess(ckeys.index("log-voice"), ckeys.index("log-voice-camera"))
                self.assertLess(ckeys.index("log-voice-camera"), ckeys.index("log-voice-join"))


if __name__ == "__main__":
    unittest.main()
