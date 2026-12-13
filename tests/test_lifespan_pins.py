"""Lifespan davranış pinleri: web/api/main.py:42-72 (app bağlantısı :75).

Pinlenen davranış (ürün kodu değiştirilmeden, mevcut hâliyle):
- ``FastAPI(..., lifespan=lifespan)`` bağlantısı (main.py:72):
  ``app.router.lifespan_context`` bizzat ``lifespan`` fonksiyonudur veya
  yeni Starlette'teki gibi onu kapsayan ``merged_lifespan`` sarmalayıcısıdır
  (FINAL-4 CI düzeltmesi: fastapi>=0.100 pinlenmemiş olduğundan CI 0.168 /
  starlette 1.10 kurar ve kimlik yerine sarılmış hâli verir; ikisi de
  aynı bağlantının kanıtıdır).
- happy path sırası: ``shared_db.init()`` (argümansız, tam bir kez) ->
  ``get_db_connection()`` -> cursor ile tek ``ALTER TABLE channel_cache
  ADD (deleted_at TIMESTAMP)`` denemesi -> ``_conn.close()`` -> gövdeye
  ``yield`` (değeri ``None``) -> çıkışta ``shared_db.close()`` (tam bir kez).
- ALTER hatası yutulur (main.py:57-58): bağlantı yine ``finally`` ile
  kapatılır, gövde yine yield eder, hata yukarı çıkmaz.
- ``get_db_connection()`` hatası / falsy dönüşü yutulur/atlanır
  (main.py:53, 61-62): ALTER denenmez, gövde ve kapanış yine çalışır.
- ``_conn.cursor()`` ``None`` dönerse ``_c.execute`` AttributeError'ı da
  aynı iç blokta yutulur; ``finally`` bağlantıyı yine kapatır.
- ``shared_db.init()`` hatası yutulur (main.py:63-64) AMA aynı try bloğunda
  olduğu için ALTER dalına hiç girilmez; gövde yine yield eder ve
  ``finally`` kapanışı ``shared_db.close()`` yine çağrılır (main.py:65-72).
- ``shared_db.close()`` hatası yutulur (main.py:71-72): çıkış temiz biter.
- Gövde exception fırlatırsa ``finally`` yine ``close()`` çağırır ve
  gövdenin exception'ı yukarı propagate olur (close hatası olsa bile
  gövde exception'ı korunur).

Desen: tests/test_panel_auth_api.py başlığı (dbtools -> web.api.main import
sırası) + tests/test_webapi_error_leak.py ``patch.object`` deseni. Burada
``shared_db`` ve ``get_db_connection`` modül globalleri patch'lenir; lifespan
gövdesi çağrı anında global'lere baktığı için (main.py:45-46) bu yeterlidir.
Canlı DB'ye dokunulmaz; TestClient kullanılmaz (doğrudan async context
manager çağrılır, böylece sıra event listesiyle kanıtlanır).
"""

import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (test JWT_SECRET varsayılanını web.api.main import'undan önce kurar)
from web.api import main as api_main  # noqa: E402
from web.api.main import app  # noqa: E402

ALTER_SQL = "ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)"


class _FakeCursor:
    """Lifespan'ın kullandığı tek metot: async execute(query)."""

    def __init__(self, events, error=None):
        self.events = events
        self.error = error
        self.queries = []

    async def execute(self, query, params=()):
        self.events.append("cursor.execute")
        self.queries.append(query)
        if self.error is not None:
            raise self.error


class _FakeConn:
    """cursor() senkron, close() async (AsyncOracleConnection sözleşmesi)."""

    def __init__(self, events, cursor=None, close_error=None):
        self.events = events
        self._cursor = cursor
        self.close_error = close_error
        self.close_calls = 0

    def cursor(self):
        self.events.append("conn.cursor")
        return self._cursor

    async def close(self):
        self.events.append("conn.close")
        self.close_calls += 1
        if self.close_error is not None:
            raise self.close_error


class _FakeSharedDb:
    """shared_db.init/close yerine geçen, çağrıları event listesine yazan sahte."""

    def __init__(self, events, init_error=None, close_error=None):
        self.events = events
        self.init_error = init_error
        self.close_error = close_error
        self.init_calls = []   # her çağrının args demeti
        self.close_calls = 0

    async def init(self, *args, **kwargs):
        self.events.append("shared.init")
        self.init_calls.append((args, kwargs))
        if self.init_error is not None:
            raise self.init_error

    async def close(self):
        self.events.append("shared.close")
        self.close_calls += 1
        if self.close_error is not None:
            raise self.close_error


def _get_db_connection_factory(events, conn=None, error=None):
    """api_main.get_db_connection yerine geçecek async fabrika."""

    async def _fake_get_db_connection():
        events.append("get_db_connection")
        if error is not None:
            raise error
        return conn

    return _fake_get_db_connection


class TestLifespanPins(unittest.IsolatedAsyncioTestCase):
    def _patched(self, events, *, shared=None, conn=None, get_error=None):
        """(shared_fake, patch_cm, patch_cm) üçlüsünü kurar; with içinde kullanılır."""
        if shared is None:
            shared = _FakeSharedDb(events)
        cm_shared = patch.object(api_main, "shared_db", shared)
        cm_conn = patch.object(
            api_main, "get_db_connection",
            _get_db_connection_factory(events, conn=conn, error=get_error),
        )
        return shared, cm_shared, cm_conn

    async def test_app_wired_with_lifespan(self):
        # main.py:72 FastAPI(..., lifespan=lifespan) bağlantısı pinlenir.
        # Eski Starlette'te lifespan_context bizzat lifespan'dır; yeni
        # Starlette (1.x, fastapi 0.168) onu merged_lifespan ile sarar ve
        # orijinal fonksiyon closure hücresinde durur. İkisi de geçer.
        ctx = app.router.lifespan_context
        if ctx is not api_main.lifespan:
            # fastapi 0.168: _merge_lifespan_context, asıl lifespan'ı
            # original_context olarak kapatır; @asynccontextmanager de
            # merged_lifespan'ı __wrapped__ arkasında tutar. Zinciri gez.
            found = []
            seen = set()
            queue = [ctx]
            while queue:
                fn = queue.pop()
                if id(fn) in seen:
                    continue
                seen.add(id(fn))
                for cell in (getattr(fn, "__closure__", None) or ()):
                    try:
                        val = cell.cell_contents
                    except ValueError:
                        continue
                    found.append(val)
                    if callable(val):
                        queue.append(val)
                wrapped = getattr(fn, "__wrapped__", None)
                if callable(wrapped):
                    queue.append(wrapped)
            self.assertIn(api_main.lifespan, found)

    async def test_happy_path_order_alter_yield_and_close(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app) as state:
                events.append("body")
                self.assertIsNone(state)  # bare yield (main.py:66)

        # init argümansız tam bir kez; ALTER tek deneme, birebir SQL;
        # _conn.close() gövdeden ÖNCE (finally, main.py:59-60),
        # shared.close() gövdeden SONRA (main.py:67-69).
        self.assertEqual(shared.init_calls, [((), {})])
        self.assertEqual(cursor.queries, [ALTER_SQL])
        self.assertEqual(conn.close_calls, 1)
        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events,
            ["shared.init", "get_db_connection", "conn.cursor",
             "cursor.execute", "conn.close", "body", "shared.close"],
        )

    async def test_alter_failure_swallowed_conn_closed_still_yields(self):
        events = []
        cursor = _FakeCursor(events, error=RuntimeError("ORA-01430: column being added already exists"))
        conn = _FakeConn(events, cursor=cursor)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        # ALTER hatası (kolon zaten var vb.) yukarı çıkmaz (main.py:57-58).
        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(cursor.queries, [ALTER_SQL])  # denendi
        self.assertEqual(conn.close_calls, 1)          # finally yine kapattı
        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events,
            ["shared.init", "get_db_connection", "conn.cursor",
             "cursor.execute", "conn.close", "body", "shared.close"],
        )

    async def test_cursor_none_failure_swallowed_conn_closed(self):
        # Gerçek kopuk bağlantı karşılığı: AsyncOracleConnection(None, None)
        # truthy'dir ama cursor() None döner -> _c.execute AttributeError.
        events = []
        conn = _FakeConn(events, cursor=None)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(conn.close_calls, 1)
        self.assertEqual(shared.close_calls, 1)
        self.assertIn("body", events)

    async def test_get_db_connection_failure_swallowed(self):
        events = []
        shared, cm_shared, cm_conn = self._patched(
            events, get_error=RuntimeError("havuz yok"))

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events, ["shared.init", "get_db_connection", "body", "shared.close"])

    async def test_get_db_connection_falsy_skips_alter(self):
        # main.py:53 ``if _conn:`` dalı: falsy dönüşte ALTER denenmez.
        events = []
        shared, cm_shared, cm_conn = self._patched(events, conn=None)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events, ["shared.init", "get_db_connection", "body", "shared.close"])

    async def test_init_failure_swallowed_still_yields_close_called_alter_skipped(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared = _FakeSharedDb(events, init_error=RuntimeError("Oracle unreachable"))
        shared, cm_shared, cm_conn = self._patched(events, shared=shared, conn=conn)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        # init hatası yutulur (main.py:63-64); aynı try bloğu olduğu için
        # get_db_connection/ALTER hiç denenmez; gövde yine yield eder ve
        # finally'deki close() yine çağrılır (main.py:65-70).
        self.assertEqual(shared.init_calls, [((), {})])
        self.assertEqual(cursor.queries, [])
        self.assertEqual(conn.close_calls, 0)
        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(events, ["shared.init", "body", "shared.close"])

    async def test_close_failure_swallowed_on_exit(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared = _FakeSharedDb(events, close_error=RuntimeError("close boom"))
        shared, cm_shared, cm_conn = self._patched(events, shared=shared, conn=conn)

        with cm_shared, cm_conn:
            # close hatası (main.py:71-72) çıkışta exception fırlatmaz.
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(events[-1], "shared.close")
        self.assertIn("body", events)

    async def test_body_exception_propagates_but_close_called(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        with cm_shared, cm_conn:
            with self.assertRaisesRegex(ValueError, "govde-hatasi"):
                async with api_main.lifespan(app):
                    events.append("body")
                    raise ValueError("govde-hatasi")

        # finally (main.py:67-72) gövde hatasında da close'u çağırır;
        # gövdenin exception'ı aynen yukarı çıkar.
        self.assertEqual(shared.close_calls, 1)

    async def test_body_exception_kept_when_close_also_fails(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared = _FakeSharedDb(events, close_error=RuntimeError("close boom"))
        shared, cm_shared, cm_conn = self._patched(events, shared=shared, conn=conn)

        with cm_shared, cm_conn:
            with self.assertRaisesRegex(ValueError, "govde-hatasi"):
                async with api_main.lifespan(app):
                    raise ValueError("govde-hatasi")

        # close hatası yutulduğu için (main.py:71-72) maskeleme yok:
        # kullanıcıya ulaşan exception gövdeninkidir.
        self.assertEqual(shared.close_calls, 1)


if __name__ == "__main__":
    unittest.main()
