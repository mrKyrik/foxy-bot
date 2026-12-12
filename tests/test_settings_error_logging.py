"""GET /api/settings hata-dali loglama testleri (t_090681f2).

main.py:1559/1569 print -> logger.error(..., exc_info=True) donusumu:
- Donus sozlesmesi ayni: hata dallari settings defaults / ticket_settings={}
  doner, exception metni sonuca sizmaz; hata logger'a exc_info ile duser.
- Settings dali: private_voice unbound NameError kenarindan basariliyor —
  hata, private_voice={} atamasindan (1554) SONRA gec selectin unpack'inde
  (1556, pv_row hub_id anahtari eksik -> KeyError) tetiklenir; erken select
  hatasi return'de UnboundLocalError firlatir (bilinen, bu kart disi davranis).
- Ticket dali: ilk uc select basarili, ticket select gec hata verir.
DB baglantisi sahte cursor/conn ile mock'lanir; handler dogrudan cagrilir.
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
        # db_log_settings satiri yok -> settings defaults (hepsi "on");
        # log_settings satiri yok -> channels tumu None.
        # PV satiri hub_id'siz -> 1556 unpack KeyError (1554 sonrasi, return basarir).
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
        self.assertIn("Settings okuma hatası", joined)
        self.assertIn("hub_id", joined)
        # exc_info=True: traceback bagli, tipi KeyError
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
        self.assertIn("Ticket Settings okuma hatası", joined)
        self.assertIn("SECRET_TICKET_DB_DOWN", joined)
        self.assertEqual(len(cm.records), 1)
        self.assertIsNotNone(cm.records[0].exc_info)
        self.assertIs(cm.records[0].exc_info[0], RuntimeError)
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
