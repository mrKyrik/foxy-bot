"""GET /api/settings error-branch logging tests (t_090681f2).

main.py:1559/1569 print -> logger.error(..., exc_info=True) conversion:
- Return contract unchanged: error branches return settings defaults /
  ticket_settings={}, exception text does not leak into the result; the
  error goes to the logger with exc_info.
- Settings branch: succeeds past the private_voice unbound NameError edge --
  the error is triggered AFTER the private_voice={} assignment (1554), in
  the late select unpack (1556, pv_row missing hub_id key -> KeyError); an
  early select error raises UnboundLocalError at return (known behavior,
  outside this card).
- Ticket branch: first three selects succeed, ticket select fails late.
DB connection is mocked with a fake cursor/conn; the handler is called directly.
"""
import unittest
from unittest.mock import patch

from web.api import main as api_main


class _FakeCursor:
    def __init__(self, db):
        self._db = db
        self._kind = None
        self.rowcount = 1

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        low = " ".join(str(sql).lower().split())
        if "from ticket_settings" in low:
            if self._db.fail_ticket:
                raise RuntimeError("SECRET_TICKET_DB_DOWN")
            self._kind = "ticket"
        elif "from private_voice_hubs" in low:
            self._kind = "pv"
        elif "from log_settings" in low:
            self._kind = "channels"
        elif "from db_log_settings" in low:
            self._kind = "db"

    async def fetchone(self):
        return self._db.rows.get(self._kind)


class _FakeDb:
    def __init__(self, rows, *, fail_ticket=False):
        self.rows = rows
        self.fail_ticket = fail_ticket
        self.executed = []
        self.closed = False

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        pass

    async def close(self):
        self.closed = True


def _factory(db):
    async def _get(*a, **kw):
        return db

    return _get


class TestGetLogSettingsErrorLogging(unittest.IsolatedAsyncioTestCase):
    async def test_settings_branch_late_pv_error_returns_defaults_and_logs(self):
        # no db_log_settings row -> settings defaults (all "on");
        # no log_settings row -> all channels None.
        # PV row without hub_id -> 1556 unpack KeyError (after 1554, return succeeds).
        db = _FakeDb({
            "db": None,
            "channels": None,
            "pv": {"category_id": "cat-1"},
            "ticket": {"guild_id": "g1", "panel_title": "Destek"},
        })
        with patch.object(api_main, "get_db_connection", _factory(db)), \
                self.assertLogs(api_main.logger, level="ERROR") as cm:
            result = await api_main.get_log_settings("g1", _={})

        self.assertEqual(result["guild_id"], "g1")
        self.assertEqual(result["settings"],
                         {tk: "on" for tk in api_main.TOGGLE_COLUMNS})
        self.assertEqual(result["channels"],
                         {ck: None for ck in api_main.CHANNEL_COLUMNS})
        self.assertEqual(result["private_voice"], {})
        self.assertEqual(result["ticket_settings"],
                         {"guild_id": "g1", "panel_title": "Destek"})
        joined = "\n".join(cm.output)
        self.assertIn("Settings read error", joined)
        self.assertIn("hub_id", joined)
        # exc_info=True: traceback attached, its type is KeyError
        self.assertEqual(len(cm.records), 1)
        self.assertIsNotNone(cm.records[0].exc_info)
        self.assertIs(cm.records[0].exc_info[0], KeyError)
        self.assertTrue(db.closed)

    async def test_ticket_branch_error_returns_empty_ticket_settings_and_logs(self):
        db = _FakeDb({
            "db": {api_main.TOGGLE_COLUMNS[0]: 0},
            "channels": {"msg_channel": "chan-1"},
            "pv": {"hub_id": "hub-1", "category_id": "cat-1"},
            "ticket": {"guild_id": "g1"},
        }, fail_ticket=True)
        with patch.object(api_main, "get_db_connection", _factory(db)), \
                self.assertLogs(api_main.logger, level="ERROR") as cm:
            result = await api_main.get_log_settings("g1", _={})

        self.assertEqual(result["private_voice"],
                         {"hub_id": "hub-1", "category_id": "cat-1"})
        self.assertEqual(result["ticket_settings"], {})
        self.assertEqual(result["settings"][api_main.TOGGLE_COLUMNS[0]], "off")
        self.assertEqual(result["channels"]["msg_channel"], "chan-1")
        self.assertNotIn("SECRET_TICKET_DB_DOWN", str(result))
        joined = "\n".join(cm.output)
        self.assertIn("Ticket Settings read error", joined)
        self.assertIn("SECRET_TICKET_DB_DOWN", joined)
        self.assertEqual(len(cm.records), 1)
        self.assertIsNotNone(cm.records[0].exc_info)
        self.assertIs(cm.records[0].exc_info[0], RuntimeError)
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
