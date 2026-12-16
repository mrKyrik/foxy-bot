"""Settings write API tests: GET/POST /api/settings/{guild}, tickets, channel-setting.

Scope (web/api/main.py):
- GET  /api/settings/{guild}        (:1520, verify_guild_access — read is sufficient)
- POST /api/settings/tickets/{guild}(:1587, verify_write_access — None fields are skipped)
- POST /api/settings/{guild}        (:1667, verify_write_access — outside TOGGLE_COLUMNS -> 400,
                                     on/off is written to both tables: db_log_settings + log_settings)
- POST /api/channel-setting/{guild} (:1704, verify_write_access — outside CHANNEL_COLUMNS -> 400,
                                     channel_id=None clears the channel)
- no-DB (get_db_connection -> None): all three POSTs return 500 NO_DB_DETAIL;
  GET, however, raises NameError and returns 500 because the ``private_voice``/``ticket_settings``
  variables are undefined (the current behavior at main.py:1575 is pinned; production code does not change in this card).

Excluded: room-setup POST/DELETE (:592/:639) make live Discord calls.

Pattern: tests/test_panel_auth_api.py (real JWT + fake DB get_db_connection patch).
However, unlike panel_auth, the settings handlers do not use ``async with``;
they do ``user_conn = await get_db_connection()`` and call ``cursor()/commit()/close()`` directly
(main.py:1589,1673,1713). The fake DB therefore works both as an async context manager
(for non-owner member verification) and as a direct connection object.
The live DB is not touched.
"""

import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import CHANNEL_COLUMNS, JWT_SECRET, TOGGLE_COLUMNS, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"
CHANNEL_ID = "333444555666777888"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."
GUILD_FORBIDDEN_DETAIL = "You do not have permission to manage this server."
NO_DB_DETAIL = "Could not connect to the database."


def _make_token(*, allowed_guilds=(), owned_guilds=()) -> str:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": list(allowed_guilds),
        "owned_guilds": list(owned_guilds),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers() -> dict:
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])
    return {"Authorization": f"Bearer {token}"}


def _member_headers(*, allowed_guilds=(GUILD_ID,)) -> dict:
    """Non-owner member; permission_level is not a claim, the fake DB determines it."""
    token = _make_token(allowed_guilds=list(allowed_guilds), owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


class _FakeCursor:
    """Answers verify_guild_access + settings/tickets/channel queries based on the SQL."""

    def __init__(self, db):
        self._db = db
        self._kind = None
        self.rowcount = 1

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"  # verify_guild_access's 1st query (main.py:319)
        elif "from user_current_roles" in lowered:
            self._kind = "roles"  # verify_guild_access's 2nd query (main.py:323)
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        elif "from db_log_settings" in lowered:
            self._kind = "db_settings"  # GET toggle row (main.py:1535)
        elif "from private_voice_hubs" in lowered:
            self._kind = "pv_hub"  # GET private voice (main.py:1552)
        elif "from ticket_settings" in lowered:
            self._kind = "ticket_row"  # GET (1563) / POST existence check (1601)
        elif "from log_settings" in lowered:
            self._kind = "log_settings"  # GET channel row (main.py:1546)
        else:
            self._kind = "write"  # INSERT/UPDATE/ALTER/DELETE
            # Apply toggle/channel UPDATEs to the in-memory rows so a
            # POST -> GET round-trip is observable (flow10 log toggles).
            if "insert or ignore into db_log_settings" in lowered and self._db.db_settings_row is None:
                self._db.db_settings_row = {}
            elif "insert or ignore into log_settings" in lowered and self._db.log_settings_row is None:
                self._db.log_settings_row = {}
            m = re.search(r"update (db_log_settings|log_settings) set (\w+) = \?", lowered)
            if m and params:
                row = (self._db.db_settings_row if m.group(1) == "db_log_settings"
                       else self._db.log_settings_row)
                if isinstance(row, dict):
                    row[m.group(2)] = params[0]

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        if self._kind == "db_settings":
            return self._db.db_settings_row
        if self._kind == "log_settings":
            return self._db.log_settings_row
        if self._kind == "pv_hub":
            return self._db.pv_row
        if self._kind == "ticket_row":
            return self._db.ticket_row
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": role_id} for role_id in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        return []


class _FakeDb:
    """Connection object + async context manager (``async with await get_db_connection()``).

    Handlers use the ``await get_db_connection()`` result directly;
    verify_guild_access instead uses ``async with ... as conn`` (main.py:313).
    Both are served by the same object.
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 role_permissions=(), db_settings_row=None, log_settings_row=None,
                 pv_row=None, ticket_row=None):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.db_settings_row = db_settings_row
        self.log_settings_row = log_settings_row
        self.pv_row = pv_row
        self.ticket_row = ticket_row
        self.executed = []
        self.committed = False
        self.closed = False

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        self.committed = True

    async def close(self):
        self.closed = True

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


class _FakeRaiseDb(_FakeDb):
    """Cursor that raises on every execute (DB error -> handler 500 branches)."""

    def cursor(self):
        db = self

        class _RaisingCursor(_FakeCursor):
            async def execute(self, sql, params=None):
                db.executed.append((sql, params))
                raise RuntimeError("SECRET_DB_DOWN")

        return _RaisingCursor(db)


def _fake_connection_factory(db, calls):
    """Factory returning the db object from ``await get_db_connection()``."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return db

    return _get_db_connection


async def _none_connection_factory(*a, **kw):
    """Falls into the ``if not user_conn`` branches when no connection can be established."""
    return None


def _norm(sql) -> str:
    return " ".join(str(sql).lower().split())


class TestSettingsWriteAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    def _patch_db(self, db):
        calls = []
        return patch.object(api_main, "get_db_connection",
                            _fake_connection_factory(db, calls)), calls

    async def _call_all_endpoints(self, headers):
        return {
            "GET settings": await self.client.get(
                f"/api/settings/{GUILD_ID}", headers=headers),
            "POST settings": await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "on"},
                headers=headers),
            "POST tickets": await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}",
                json={"category_id": CHANNEL_ID}, headers=headers),
            "POST channel": await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "msg_channel", "channel_id": CHANNEL_ID},
                headers=headers),
        }

    # ------------------------------------------------------------------ 401

    async def test_missing_token_returns_401_on_all_endpoints(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            responses = await self._call_all_endpoints(headers={})
        for name, res in responses.items():
            with self.subTest(endpoint=name):
                self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ 403

    async def test_token_without_guild_returns_403(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.get(
                f"/api/settings/{GUILD_ID}",
                headers=_member_headers(allowed_guilds=["000111222333444555"]))
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), GUILD_FORBIDDEN_DETAIL)

    async def test_read_member_can_get_but_writes_forbidden(self):
        """verify_guild_access grants read (main.py:1521); verify_write_access raises 403 (:1588/:1668/:1705)."""
        db = _FakeDb(user_permission="read")
        ctx, calls = self._patch_db(db)
        with ctx:
            responses = await self._call_all_endpoints(headers=_member_headers())
        self.assertEqual(responses["GET settings"].status_code, 200)
        for name in ("POST settings", "POST tickets", "POST channel"):
            with self.subTest(endpoint=name):
                self.assertEqual(responses[name].status_code, 403)
                self.assertEqual(responses[name].json().get("detail"),
                                 WRITE_REQUIRED_DETAIL)
        # Permission resolution queries the (guild, user) row in panel_access_controls.
        user_perm_params = [
            params for sql, params in db.executed
            if "target_type = 'user'" in _norm(sql)
        ]
        self.assertTrue(user_perm_params)
        self.assertEqual(user_perm_params[0], (GUILD_ID, USER_ID))
        self.assertFalse(any(
            _norm(sql).startswith(("insert", "update"))
            for sql, _ in db.executed))
        self.assertFalse(db.committed)

    async def test_write_member_can_post_toggle(self):
        db = _FakeDb(user_permission="write")
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "off"},
                headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["state"], "off")
        self.assertTrue(db.committed)

    # ------------------------------------------------------------------ GET

    async def test_get_defaults_when_no_rows(self):
        """When there are no rows: all toggles are 'on', channels are None, pv/ticket are empty (main.py:1541-1570)."""
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.get(
                f"/api/settings/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["guild_id"], GUILD_ID)
        self.assertEqual(body["settings"], {tk: "on" for tk in TOGGLE_COLUMNS})
        self.assertEqual(body["channels"], {ck: None for ck in CHANNEL_COLUMNS})
        self.assertEqual(body["private_voice"], {})
        self.assertEqual(body["ticket_settings"], {})
        selects = [_norm(sql) for sql, _ in db.executed]
        self.assertTrue(any("from db_log_settings" in s for s in selects))
        self.assertTrue(any("from log_settings" in s for s in selects))
        self.assertTrue(any("from private_voice_hubs" in s for s in selects))
        self.assertTrue(any("from ticket_settings" in s for s in selects))

    async def test_get_maps_toggle_values_channels_and_rows(self):
        """0 -> 'off'; 1/None/missing -> 'on' (main.py:1539-1540); channel/pv/ticket are returned as-is."""
        db_row: dict = {tk: 1 for tk in TOGGLE_COLUMNS}
        db_row["msg_delete_on"] = 0
        db_row["ses_join_on"] = None  # None != 0 -> 'on'
        del db_row["mod_role_on"]     # missing column .get -> None -> 'on'
        db = _FakeDb(
            db_settings_row=db_row,
            log_settings_row={"msg_channel": CHANNEL_ID, "oda_channel": None},
            pv_row={"hub_id": "444555666777888999", "category_id": CHANNEL_ID},
            ticket_row={"guild_id": GUILD_ID, "category_id": CHANNEL_ID,
                        "panel_title": "Destek"},
        )
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.get(
                f"/api/settings/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["settings"]["msg_delete_on"], "off")
        self.assertEqual(body["settings"]["ses_join_on"], "on")
        self.assertEqual(body["settings"]["mod_role_on"], "on")
        self.assertEqual(set(body["settings"]), set(TOGGLE_COLUMNS))
        self.assertEqual(body["channels"]["msg_channel"], CHANNEL_ID)
        self.assertIsNone(body["channels"]["oda_channel"])
        self.assertEqual(set(body["channels"]), set(CHANNEL_COLUMNS))
        self.assertEqual(body["private_voice"],
                         {"hub_id": "444555666777888999",
                          "category_id": CHANNEL_ID})
        self.assertEqual(body["ticket_settings"]["panel_title"], "Destek")

    async def test_get_without_db_connection_returns_500(self):
        """When conn is None, private_voice/ticket_settings stay undefined -> NameError -> 500
        (main.py:1554/1575; current behavior is pinned)."""
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        client = httpx.AsyncClient(transport=transport, base_url="http://test")
        try:
            with patch.object(api_main, "get_db_connection",
                              _none_connection_factory):
                res = await client.get(
                    f"/api/settings/{GUILD_ID}", headers=_owner_headers())
        finally:
            await client.aclose()
        self.assertEqual(res.status_code, 500)

    # ------------------------------------------------------- POST /settings

    async def test_post_toggle_invalid_column_returns_400_before_db(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        for bad in ("guild_id", "msg_delete_on = 1"):
            with self.subTest(setting_name=bad), ctx:
                res = await self.client.post(
                    f"/api/settings/{GUILD_ID}",
                    json={"setting_name": bad, "state": "on"},
                    headers=_owner_headers())
                self.assertEqual(res.status_code, 400)
                self.assertEqual(res.json().get("detail"), "Invalid settings column.")
        # The whitelist check runs before the DB connection (main.py:1670-1673).
        self.assertEqual(calls, [])

    async def test_post_toggle_on_writes_both_tables_and_commits(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "ses_join_on", "state": "on"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success",
                                      "setting": "ses_join_on", "state": "on"})
        self.assertTrue(db.committed)
        self.assertTrue(db.closed)  # finally: user_conn.close() (main.py:1701)
        executed = [(_norm(sql), params) for sql, params in db.executed]
        # Flow15: created rows carry explicit on-defaults for every
        # toggle (log_row_insert_sql); the UPDATE then flips one column.
        self.assertTrue(executed[0][0].startswith(
            "insert or ignore into db_log_settings (guild_id, msg_delete_on,"))
        self.assertEqual(executed[1][0],
                         "update db_log_settings set ses_join_on = ? where guild_id = ?")
        self.assertTrue(executed[2][0].startswith(
            "insert or ignore into log_settings (guild_id, msg_delete_on,"))
        self.assertEqual(executed[3][0],
                         "update log_settings set ses_join_on = ? where guild_id = ?")
        self.assertEqual(len(executed), 4)
        self.assertEqual([p for _, p in executed],
                         [(GUILD_ID,), (1, GUILD_ID), (GUILD_ID,), (1, GUILD_ID)])

    async def test_post_toggle_off_writes_zero(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "off"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["state"], "off")
        updates = [params for sql, params in db.executed
                   if _norm(sql).startswith("update")]
        self.assertEqual(updates, [(0, GUILD_ID), (0, GUILD_ID)])

    async def test_member_update_log_toggles_round_trip(self):
        """flow10 discord-only toggles: POST off -> GET 'off', POST on -> GET 'on'.

        Columns exist on log_settings/db_log_settings (core.database
        MEMBER_UPDATE_LOG_TOGGLE_COLUMNS) and the API allowlist carries
        them (TOGGLE_COLUMNS); this pins the round-trip for each.
        """
        from core.database import MEMBER_UPDATE_LOG_TOGGLE_COLUMNS

        toggles = ("member_nick_on", "member_avatar_on", "thread_state_on")
        for tk in toggles:
            self.assertIn(tk, TOGGLE_COLUMNS)
            self.assertIn(tk, MEMBER_UPDATE_LOG_TOGGLE_COLUMNS)
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            for tk in toggles:
                with self.subTest(toggle=tk, state="off"):
                    res = await self.client.post(
                        f"/api/settings/{GUILD_ID}",
                        json={"setting_name": tk, "state": "off"},
                        headers=_owner_headers())
                    self.assertEqual(res.status_code, 200)
                    self.assertEqual(res.json(), {"status": "success",
                                                  "setting": tk, "state": "off"})
                    self.assertEqual((db.db_settings_row or {})[tk], 0)
                    self.assertEqual((db.log_settings_row or {})[tk], 0)
            res = await self.client.get(
                f"/api/settings/{GUILD_ID}", headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            for tk in toggles:
                self.assertEqual(res.json()["settings"][tk], "off")
            for tk in toggles:
                with self.subTest(toggle=tk, state="on"):
                    res = await self.client.post(
                        f"/api/settings/{GUILD_ID}",
                        json={"setting_name": tk, "state": "on"},
                        headers=_owner_headers())
                    self.assertEqual(res.status_code, 200)
                    self.assertEqual((db.db_settings_row or {})[tk], 1)
                    self.assertEqual((db.log_settings_row or {})[tk], 1)
            res = await self.client.get(
                f"/api/settings/{GUILD_ID}", headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            for tk in toggles:
                self.assertEqual(res.json()["settings"][tk], "on")

    async def test_post_toggle_state_is_case_insensitive_for_on(self):
        """val = 1 if state.lower() == 'on' else 0 (main.py:1679); the response returns the raw state."""
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "ON"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["state"], "ON")
        updates = [params for sql, params in db.executed
                   if _norm(sql).startswith("update")]
        self.assertEqual(updates, [(1, GUILD_ID), (1, GUILD_ID)])

    async def test_post_toggle_non_on_state_writes_zero(self):
        """Every value other than 'on' (no validation) writes 0; current behavior is pinned."""
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "banana"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        updates = [params for sql, params in db.executed
                   if _norm(sql).startswith("update")]
        self.assertEqual(updates, [(0, GUILD_ID), (0, GUILD_ID)])

    async def test_post_toggle_without_db_returns_500(self):
        with patch.object(api_main, "get_db_connection",
                          _none_connection_factory):
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "on"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), NO_DB_DETAIL)

    async def test_post_toggle_db_error_returns_500(self):
        db = _FakeRaiseDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/{GUILD_ID}",
                json={"setting_name": "msg_delete_on", "state": "on"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), "Settings could not be saved.")
        self.assertFalse(db.committed)
        self.assertTrue(db.closed)

    # ------------------------------------------------- POST /channel-setting

    async def test_post_channel_invalid_column_returns_400_before_db(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "msg_delete_on", "channel_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json().get("detail"), "Invalid channel column.")
        self.assertEqual(calls, [])  # whitelist before DB (main.py:1710-1713)

    async def test_post_channel_success_upserts_and_commits(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "ticket_channel", "channel_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success",
                                      "column": "ticket_channel",
                                      "channel_id": CHANNEL_ID})
        self.assertTrue(db.committed)
        executed = [(_norm(sql), params) for sql, params in db.executed]
        self.assertTrue(executed[0][0].startswith(
            "insert or ignore into log_settings (guild_id, msg_delete_on,"))
        self.assertEqual(executed[1][0],
                         "update log_settings set ticket_channel = ? where guild_id = ?")
        self.assertEqual(len(executed), 2)
        self.assertEqual([p for _, p in executed],
                         [(GUILD_ID,), (CHANNEL_ID, GUILD_ID)])

    async def test_post_channel_none_clears_channel(self):
        """channel_id=None -> UPDATE parameter is None (clear) (main.py:1717,1722)."""
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "msg_channel", "channel_id": None},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.json()["channel_id"])
        updates = [params for sql, params in db.executed
                   if _norm(sql).startswith("update")]
        self.assertEqual(updates, [(None, GUILD_ID)])

    async def test_post_channel_missing_channel_id_defaults_to_clear(self):
        """If the field is never sent, the Optional default is None -> clearing (main.py:1517)."""
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "ses_channel"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.json()["channel_id"])
        updates = [params for sql, params in db.executed
                   if _norm(sql).startswith("update")]
        self.assertEqual(updates, [(None, GUILD_ID)])

    async def test_post_channel_without_db_returns_500(self):
        with patch.object(api_main, "get_db_connection",
                          _none_connection_factory):
            res = await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "msg_channel", "channel_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), NO_DB_DETAIL)

    async def test_post_channel_db_error_returns_500(self):
        db = _FakeRaiseDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/channel-setting/{GUILD_ID}",
                json={"column": "msg_channel", "channel_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), "Channel could not be saved.")
        self.assertFalse(db.committed)

    # ------------------------------------------------------ POST /tickets

    def _ticket_updates(self, db):
        return [(_norm(sql), params) for sql, params in db.executed
                if _norm(sql).startswith("update ticket_settings")]

    async def test_post_tickets_all_none_skips_all_updates(self):
        """Empty body: ALTER + SELECT run, there is no UPDATE, and a commit is made (main.py:1605-1622)."""
        db = _FakeDb(ticket_row={"guild_id": GUILD_ID})
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ok"})
        self.assertTrue(db.committed)
        self.assertEqual(self._ticket_updates(db), [])
        self.assertTrue(any(_norm(sql).startswith("alter table ticket_settings")
                            for sql, _ in db.executed))
        self.assertFalse(any(
            _norm(sql).startswith("insert into ticket_settings")
            for sql, _ in db.executed))

    async def test_post_tickets_only_non_none_fields_are_updated(self):
        db = _FakeDb(ticket_row={"guild_id": GUILD_ID})
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}",
                json={"category_id": CHANNEL_ID, "panel_title": "Destek",
                      "support_role_id": None},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self._ticket_updates(db), [
            ("update ticket_settings set category_id = ? where guild_id = ?",
             (CHANNEL_ID, GUILD_ID)),
            ("update ticket_settings set panel_title = ? where guild_id = ?",
             ("Destek", GUILD_ID)),
        ])

    async def test_post_tickets_all_fields_are_updated(self):
        body = {
            "category_id": "1", "support_role_id": "2",
            "support_user_ids": '["u1"]', "admin_role_id": "3",
            "log_channel_id": "4", "panel_title": "T", "panel_desc": "D",
            "panel_channel_id": "5",
        }
        db = _FakeDb(ticket_row={"guild_id": GUILD_ID})
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}", json=body,
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        updates = self._ticket_updates(db)
        self.assertEqual(len(updates), 8)
        updated_columns = {
            sql.split(" set ", 1)[1].split(" = ")[0] for sql, _ in updates
        }
        self.assertEqual(updated_columns, set(body))
        for sql, params in updates:
            self.assertEqual(params[1], GUILD_ID)

    async def test_post_tickets_inserts_row_when_missing(self):
        """If SELECT returns None, INSERT (guild_id) first, then UPDATE (main.py:1601-1603)."""
        db = _FakeDb(ticket_row=None)
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}",
                json={"category_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        executed = [_norm(sql) for sql, _ in db.executed]
        insert_idx = next(i for i, s in enumerate(executed)
                          if s.startswith("insert into ticket_settings"))
        update_idx = next(i for i, s in enumerate(executed)
                          if s.startswith("update ticket_settings"))
        self.assertLess(insert_idx, update_idx)
        insert_params = db.executed[insert_idx][1]
        self.assertEqual(insert_params, (GUILD_ID,))

    async def test_post_tickets_without_db_returns_500(self):
        with patch.object(api_main, "get_db_connection",
                          _none_connection_factory):
            res = await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}",
                json={"category_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), NO_DB_DETAIL)

    async def test_post_tickets_db_error_returns_500(self):
        """An ALTER error is swallowed internally (main.py:1596-1599); a SELECT error produces the outer 500."""
        db = _FakeRaiseDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/tickets/{GUILD_ID}",
                json={"category_id": CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"),
                         "Ticket settings could not be updated.")
        self.assertFalse(db.committed)
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
