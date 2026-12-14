"""Behaviour pins for POST /api/voice_rooms/{channel_id}/kick/{user_id}.

kick_voice_room_user (web/api/main.py) branches: empty payload, a row whose
owner does not match, a missing DISCORD_TOKEN, a non-200 channel GET, a missing guild_id,
a successful PATCH 200/204, and a generic message when the PATCH fails.

The pattern is the same as test_webapi_error_leak.py: the in-handler `import requests`
is faked by patching sys.modules, get_db_connection returns a fake async value;
there is no network/DB call. There is no conflict with the existing pins: the fail-closed test
covers only the broken-DB branch, and the error-leak test covers only PATCH-error non-leakage
(see tests/test_voice_owner_fail_closed.py,
tests/test_webapi_error_leak.py::TestVoiceKickLeak).
"""
import os
import sys
import types
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("JWT_SECRET", "test-secret-for-voice-kick")

from web.api import main as api_main

CHANNEL_ID = "c123"
TARGET_USER_ID = "u456"
OWNER_ID = "owner1"
GUILD_ID = "g123"
TOKEN = "bot-token"

EXPECTED_HEADERS = {
    "Authorization": f"Bot {TOKEN}",
    "Content-Type": "application/json",
}


class _FakeResp:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text
        self.json_calls = 0

    def json(self):
        self.json_calls += 1
        return self._payload


class _FakeCursor:
    def __init__(self, row):
        self._row = row
        self.executed = []

    async def execute(self, sql, params=()):
        self.executed.append((sql, params))

    async def fetchone(self):
        return self._row


class _FakeConn:
    def __init__(self, row):
        self.cursor_obj = _FakeCursor(row)
        self.closed = False

    def cursor(self):
        return self.cursor_obj

    async def close(self):
        self.closed = True


def _make_requests_module(calls, get_resp, patch_resp):
    mod = types.ModuleType("requests")

    def fake_get(url, headers=None, timeout=None, **kw):
        calls["get"].append({"url": url, "headers": headers, "timeout": timeout})
        return get_resp

    def fake_patch(url, json=None, headers=None, timeout=None, **kw):
        calls["patch"].append(
            {"url": url, "json": json, "headers": headers, "timeout": timeout}
        )
        return patch_resp

    setattr(mod, "get", fake_get)
    setattr(mod, "patch", fake_patch)
    return mod


class TestVoiceRoomKickApi(unittest.IsolatedAsyncioTestCase):
    async def _run(
        self,
        payload=None,
        row=None,
        conn_none=False,
        token=TOKEN,
        get_status=200,
        get_payload=None,
        patch_status=200,
        patch_text="",
    ):
        """Calls the handler with a fake DB + fake requests.

        Returns: (result, calls, conn, db_calls, get_resp)
        """
        if payload is None:
            payload = {"user_id": OWNER_ID}
        if get_payload is None:
            get_payload = {"guild_id": GUILD_ID}
        conn = None if conn_none else _FakeConn(row)
        db_calls = []

        async def fake_get_db_connection(*a, **kw):
            db_calls.append(1)
            return conn

        get_resp = _FakeResp(get_status, get_payload)
        patch_resp = _FakeResp(patch_status, text=patch_text)
        calls = {"get": [], "patch": []}
        mod = _make_requests_module(calls, get_resp, patch_resp)
        with patch.object(api_main, "DISCORD_TOKEN", token), \
             patch.dict(sys.modules, {"requests": mod}), \
             patch.object(api_main, "get_db_connection", fake_get_db_connection):
            result = await api_main.kick_voice_room_user(
                CHANNEL_ID, TARGET_USER_ID, payload=payload
            )
        return result, calls, conn, db_calls, get_resp

    # ---------------------------------------------------------- authorization branches

    async def test_empty_payload_unauthorized_no_db_no_discord(self):
        for payload in ({}, {"user_id": None}, {"user_id": ""}):
            with self.subTest(payload=payload):
                result, calls, _conn, db_calls, _resp = await self._run(
                    payload=payload, row={"owner_id": OWNER_ID}
                )
                self.assertEqual(result, {"error": "Unauthorized request."})
                self.assertEqual(db_calls, [])
                self.assertEqual(calls["get"], [])
                self.assertEqual(calls["patch"], [])

    async def test_non_owner_row_unauthorized(self):
        result, calls, conn, db_calls, _resp = await self._run(
            row={"owner_id": "someone-else"}
        )
        self.assertEqual(
            result, {"error": "You do not have permission to kick users from this room."}
        )
        self.assertEqual(len(db_calls), 1)
        self.assertEqual(
            conn.cursor_obj.executed,
            [
                (
                    "SELECT owner_id FROM private_voice_rooms "
                    "WHERE channel_id = ?",
                    (CHANNEL_ID,),
                )
            ],
        )
        self.assertTrue(conn.closed)
        self.assertEqual(calls["get"], [])
        self.assertEqual(calls["patch"], [])

    async def test_no_row_unauthorized(self):
        result, calls, conn, _db, _resp = await self._run(row=None)
        self.assertEqual(
            result, {"error": "You do not have permission to kick users from this room."}
        )
        self.assertTrue(conn.closed)
        self.assertEqual(calls["get"], [])
        self.assertEqual(calls["patch"], [])

    async def test_no_db_connection_unauthorized(self):
        result, calls, _conn, db_calls, _resp = await self._run(conn_none=True)
        self.assertEqual(
            result, {"error": "You do not have permission to kick users from this room."}
        )
        self.assertEqual(len(db_calls), 1)
        self.assertEqual(calls["get"], [])
        self.assertEqual(calls["patch"], [])

    # --------------------------------------------------------------- token

    async def test_missing_discord_token(self):
        for token in (None, ""):
            with self.subTest(token=token):
                result, calls, conn, _db, _resp = await self._run(
                    row={"owner_id": OWNER_ID}, token=token
                )
                self.assertEqual(result, {"error": "DISCORD_TOKEN not found."})
                self.assertTrue(conn.closed)
                self.assertEqual(calls["get"], [])
                self.assertEqual(calls["patch"], [])

    # ------------------------------------------------------- channel / guild

    async def test_channel_get_non_200(self):
        for status in (403, 404, 500):
            with self.subTest(status=status):
                result, calls, _conn, _db, get_resp = await self._run(
                    row={"owner_id": OWNER_ID}, get_status=status
                )
                self.assertEqual(result, {"error": "Channel not found."})
                self.assertEqual(get_resp.json_calls, 0)
                self.assertEqual(
                    calls["get"],
                    [
                        {
                            "url": (
                                "https://discord.com/api/v10/channels/"
                                f"{CHANNEL_ID}"
                            ),
                            "headers": EXPECTED_HEADERS,
                            "timeout": 5,
                        }
                    ],
                )
                self.assertEqual(calls["patch"], [])

    async def test_missing_guild_id(self):
        for get_payload in ({}, {"guild_id": None}, {"guild_id": ""}):
            with self.subTest(get_payload=get_payload):
                result, calls, _conn, _db, _resp = await self._run(
                    row={"owner_id": OWNER_ID}, get_payload=get_payload
                )
                self.assertEqual(result, {"error": "Guild id not found."})
                self.assertEqual(len(calls["get"]), 1)
                self.assertEqual(calls["patch"], [])

    # ---------------------------------------------------------------- PATCH

    async def test_patch_success_200_and_204(self):
        for status in (200, 204):
            with self.subTest(status=status):
                result, calls, conn, _db, _resp = await self._run(
                    row={"owner_id": OWNER_ID}, patch_status=status
                )
                self.assertEqual(
                    result,
                    {
                        "success": True,
                        "message": "User kicked from the room successfully.",
                    },
                )
                self.assertTrue(conn.closed)
                self.assertEqual(
                    calls["get"],
                    [
                        {
                            "url": (
                                "https://discord.com/api/v10/channels/"
                                f"{CHANNEL_ID}"
                            ),
                            "headers": EXPECTED_HEADERS,
                            "timeout": 5,
                        }
                    ],
                )
                self.assertEqual(
                    calls["patch"],
                    [
                        {
                            "url": (
                                "https://discord.com/api/v10/guilds/"
                                f"{GUILD_ID}/members/{TARGET_USER_ID}"
                            ),
                            "json": {"channel_id": None},
                            "headers": EXPECTED_HEADERS,
                            "timeout": 5,
                        }
                    ],
                )

    async def test_patch_error_generic_no_leak_and_logged(self):
        for status in (403, 500):
            with self.subTest(status=status):
                with self.assertLogs(api_main.logger, level="ERROR") as logs:
                    result, calls, _conn, _db, _resp = await self._run(
                        row={"owner_id": OWNER_ID},
                        patch_status=status,
                        patch_text="SECRET_KICK_BODY Missing Permissions",
                    )
                self.assertEqual(
                    result,
                    {
                        "error": (
                            "The user could not be kicked from the room. Please try again later."
                        )
                    },
                )
                self.assertNotIn("SECRET_KICK_BODY", result["error"])
                self.assertNotIn(str(status), result["error"])
                joined = "\n".join(logs.output)
                self.assertIn(f"status={status}", joined)
                self.assertIn("SECRET_KICK_BODY", joined)
                self.assertIn(GUILD_ID, joined)
                self.assertIn(TARGET_USER_ID, joined)
                self.assertEqual(len(calls["patch"]), 1)


if __name__ == "__main__":
    unittest.main()
