"""PATCH /api/voice_settings/{user_id} davranissal testleri (t_2bf63073).

web/api/main.py:1327 ``update_user_voice_settings`` icin yalniz bu dosya;
urun kodu degismez. Fake cursor/conn ile SELECT-merge-upsert sirasi ve
parametreler pinlenir; ag/DB yok.

Kapsanan dallar:
- tam guncelleme (tum alanlar dolu) ve upsert parametre sirasi
- kismi guncelleme: ``None`` alanlar mevcut satirdan merge edilir
- satir yokken varsayilanlar (room_name=None, limit 0, bitrate 64000,
  is_locked/is_hidden=False)
- bool -> 1/0 donusumu (verilen degerden ve satirdaki int degerden)
- guild_id varsa admin_events + db_event_logs insertleri
- guild_id None/"" ise log insertlerinin atlanmasi
- commit + {"success": True} (+ close), baglanti yoksa DB_CONNECTION_FAILED
- uyusmayan payload -> yetkisiz (DB'ye gidilmez), execute hatasi -> jenerik
  hata (commit yok, close var)

Etki analizi: night/voice-mismatch-tests@f243df6 yalniz user_id
mismatch/bos-payload dallarini pinliyordu (4 test); bu dosyadaki
basari/upsert/merge/log dallari daha once hicbir testte yoktu.
``test_webapi_error_leak.py`` yalniz execute-hatasi dalini kapsiyordu.
"""

import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

from web.api import main as api_main  # noqa: E402

USER_ID = "u1"
GUILD_ID = "g1"


class _FakeCursor:
    """Tek paylasilan cursor: SELECT + upsert + (opsiyonel) 2 log insert."""

    def __init__(self, row=None, fail=False):
        self._row = row
        self._fail = fail
        self.executed = []  # [(sql, params)]

    async def execute(self, sql, params=()):
        self.executed.append((sql, params))
        if self._fail:
            raise RuntimeError("SECRET_ORACLE ORA-12170 host=db.internal:1521")

    async def fetchone(self):
        return self._row


class _FakeDb:
    def __init__(self, row=None, fail=False):
        self.cur = _FakeCursor(row=row, fail=fail)
        self.commit_calls = 0
        self.close_calls = 0

    def cursor(self):
        return self.cur

    async def commit(self):
        self.commit_calls += 1

    async def close(self):
        self.close_calls += 1


def _fake_conn(db, calls=None):
    async def _conn(*a, **kw):
        if calls is not None:
            calls.append((a, kw))
        return db

    return _conn


async def _fake_conn_none(*a, **kw):
    return None


def _settings(**kw):
    return api_main.PrivateVoiceSettingsUpdate(**kw)


_EXISTING_ROW = {
    "room_name": "Eski Oda",
    "user_limit": 5,
    "bitrate": 32000,
    "is_locked": 1,
    "is_hidden": 0,
}


class TestPatchVoiceSettings(unittest.IsolatedAsyncioTestCase):
    async def _call(self, db, settings, guild_id=None, user_id=USER_ID,
                    payload_user_id=USER_ID):
        with patch.object(api_main, "get_db_connection", _fake_conn(db)):
            return await api_main.update_user_voice_settings(
                user_id, settings, guild_id=guild_id,
                payload={"user_id": payload_user_id})

    async def test_full_update_upsert_params_and_commit_success_no_guild(self):
        """Tam guncelleme: tum alanlar yeni degerden, upsert parametre sirasi,
        guild yokken log insert yok, commit+success."""
        db = _FakeDb(row=dict(_EXISTING_ROW))
        result = await self._call(db, _settings(
            room_name="Yeni Oda", user_limit=13, bitrate=96000,
            is_locked=True, is_hidden=False))

        self.assertEqual(result, {"success": True})
        self.assertEqual(db.commit_calls, 1)
        self.assertEqual(db.close_calls, 1)
        # SELECT + upsert; guild_id None -> log insertleri yok
        self.assertEqual(len(db.cur.executed), 2)
        select_sql, select_params = db.cur.executed[0]
        self.assertIn("FROM private_voice_settings WHERE user_id = ?", select_sql)
        self.assertEqual(select_params, (USER_ID,))
        upsert_sql, upsert_params = db.cur.executed[1]
        self.assertIn("INSERT INTO private_voice_settings", upsert_sql)
        self.assertIn("ON CONFLICT(user_id) DO UPDATE", upsert_sql)
        for frag in ("room_name=excluded.room_name", "user_limit=excluded.user_limit",
                     "bitrate=excluded.bitrate", "is_locked=excluded.is_locked",
                     "is_hidden=excluded.is_hidden"):
            self.assertIn(frag, upsert_sql)
        # (user_id, rn, ul, br, il->1, ih->0) sirasi; degerler birbirinden farkli
        self.assertEqual(upsert_params, (USER_ID, "Yeni Oda", 13, 96000, 1, 0))

    async def test_bool_conversion_true_true_and_false_true(self):
        """is_locked/is_hidden bool -> 1/0 (iki kombinasyon da pinli)."""
        for il, ih, exp_il, exp_ih in ((True, True, 1, 1), (False, True, 0, 1),
                                      (False, False, 0, 0)):
            with self.subTest(is_locked=il, is_hidden=ih):
                db = _FakeDb(row=None)
                result = await self._call(db, _settings(
                    room_name="Oda", user_limit=2, bitrate=8000,
                    is_locked=il, is_hidden=ih))
                self.assertEqual(result, {"success": True})
                self.assertEqual(db.cur.executed[1][1],
                                 (USER_ID, "Oda", 2, 8000, exp_il, exp_ih))

    async def test_partial_update_merges_none_fields_from_existing_row(self):
        """Kismi guncelleme: None alanlar mevcut satirdan; satirdaki int
        is_locked=1/is_hidden=0 bool'a cevrilip tekrar 1/0 yazilir."""
        db = _FakeDb(row=dict(_EXISTING_ROW))
        result = await self._call(db, _settings(room_name="Degisen Oda"))

        self.assertEqual(result, {"success": True})
        self.assertEqual(db.cur.executed[1][1],
                         (USER_ID, "Degisen Oda", 5, 32000, 1, 0))

    async def test_partial_update_only_bool_override_keeps_other_row_fields(self):
        """Yalniz is_hidden override edilirsa diger alanlar satirdan gelir."""
        db = _FakeDb(row=dict(_EXISTING_ROW))
        result = await self._call(db, _settings(is_hidden=True))

        self.assertEqual(result, {"success": True})
        _sql, params = db.cur.executed[1]
        self.assertEqual(params, (USER_ID, "Eski Oda", 5, 32000, 1, 1))

    async def test_no_row_defaults_when_all_fields_none(self):
        """Satir yok + tum alanlar None -> room_name None, limit 0,
        bitrate 64000, kilitli/gizli False -> 1/0 ile 0/0."""
        db = _FakeDb(row=None)
        result = await self._call(db, _settings())

        self.assertEqual(result, {"success": True})
        self.assertEqual(db.commit_calls, 1)
        self.assertEqual(len(db.cur.executed), 2)
        self.assertEqual(db.cur.executed[1][1], (USER_ID, None, 0, 64000, 0, 0))

    async def test_no_row_partial_settings_use_defaults_for_missing(self):
        """Satir yokken verilen alan kullanilir, kalanlar varsayilan."""
        db = _FakeDb(row=None)
        result = await self._call(db, _settings(bitrate=128000, is_locked=True))

        self.assertEqual(result, {"success": True})
        self.assertEqual(db.cur.executed[1][1],
                         (USER_ID, None, 0, 128000, 1, 0))

    async def test_guild_id_present_inserts_admin_and_db_event_logs(self):
        """guild_id varsa: upsert sonrasi admin_events (UPDATE_VOICE_SETTINGS)
        ve db_event_logs (oda_update) insertleri, ayni details ile, committen
        once; details merge edilmis degerleri tasir."""
        db = _FakeDb(row=dict(_EXISTING_ROW))
        result = await self._call(
            db, _settings(room_name="Loglu Oda", is_hidden=True),
            guild_id=GUILD_ID)

        self.assertEqual(result, {"success": True})
        self.assertEqual(db.commit_calls, 1)
        self.assertEqual(db.close_calls, 1)
        self.assertEqual(len(db.cur.executed), 4)
        upsert_params = db.cur.executed[1][1]
        self.assertEqual(upsert_params, (USER_ID, "Loglu Oda", 5, 32000, 1, 1))

        expected_details = (
            "Admin Panelinden Güncelleme - Odanın yeni ayarları: "
            "Loglu Oda, Limit: 5, Bitrate: 32000, Kilitli: True, Gizli: True"
        )
        admin_sql, admin_params = db.cur.executed[2]
        self.assertIn("INSERT INTO admin_events", admin_sql)
        self.assertEqual(
            admin_params,
            (GUILD_ID, USER_ID, "UPDATE_VOICE_SETTINGS", USER_ID, expected_details))

        db_sql, db_params = db.cur.executed[3]
        self.assertIn("INSERT INTO db_event_logs", db_sql)
        self.assertEqual(
            db_params, (GUILD_ID, "oda_update", USER_ID, expected_details))

    async def test_guild_id_none_and_empty_skip_log_inserts(self):
        """guild_id None/"" ise log insertleri atlanir (SELECT+upsert=2)."""
        for guild_id in (None, ""):
            with self.subTest(guild_id=guild_id):
                db = _FakeDb(row=dict(_EXISTING_ROW))
                result = await self._call(
                    db, _settings(room_name="Logsuz Oda"), guild_id=guild_id)
                self.assertEqual(result, {"success": True})
                self.assertEqual(db.commit_calls, 1)
                self.assertEqual(len(db.cur.executed), 2)
                all_sql = " ".join(sql for sql, _p in db.cur.executed)
                self.assertNotIn("admin_events", all_sql)
                self.assertNotIn("db_event_logs", all_sql)

    async def test_no_connection_returns_db_connection_failed(self):
        """get_db_connection None donerse DB_CONNECTION_FAILED, success yok."""
        with patch.object(api_main, "get_db_connection", _fake_conn_none):
            result = await api_main.update_user_voice_settings(
                USER_ID, _settings(room_name="Oda"), guild_id=GUILD_ID,
                payload={"user_id": USER_ID})
        self.assertEqual(result, {"error": "DB_CONNECTION_FAILED"})

    async def test_mismatched_payload_unauthorized_and_db_not_called(self):
        """payload user_id != path user_id -> Yetkisiz; conn hic cagrilmaz."""
        mock_conn = AsyncMock()
        with patch.object(api_main, "get_db_connection", mock_conn):
            result = await api_main.update_user_voice_settings(
                USER_ID, _settings(room_name="Oda"), guild_id=GUILD_ID,
                payload={"user_id": "u2"})
        self.assertEqual(result, {"error": "Yetkisiz işlem."})
        mock_conn.assert_not_awaited()

    async def test_execute_failure_generic_error_no_commit_but_close(self):
        """execute patlarsa jenerik hata doner (sizinti yok), commit yok,
        finally close yine cagrilir."""
        db = _FakeDb(row=dict(_EXISTING_ROW), fail=True)
        with self.assertLogs(api_main.logger, level="ERROR"):
            result = await self._call(db, _settings(room_name="Oda"))
        self.assertEqual(
            result, {"error": "Ses ayarları güncellenemedi. Lütfen daha sonra tekrar deneyin."})
        self.assertNotIn("SECRET_ORACLE", result["error"])
        self.assertEqual(db.commit_calls, 0)
        self.assertEqual(db.close_calls, 1)


if __name__ == "__main__":
    unittest.main()
