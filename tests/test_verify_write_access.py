"""Direct characterization tests for verify_write_access (web/api/main.py:353-356).

verify_write_access passes only guild_permission in ["write", "owner"]
(case-sensitive) and returns the payload unchanged; anything else
(including a missing key) raises HTTPException 403 with a fixed detail.
"""
import os
import sys
import unittest

os.environ.setdefault("JWT_SECRET", "test-verify-write-access-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi import HTTPException

from web.api import main as api_main

EXPECTED_FORBIDDEN_DETAIL = "You do not have write permission to perform this action."


class TestVerifyWriteAccess(unittest.IsolatedAsyncioTestCase):
    async def _assert_forbidden(self, payload):
        with self.assertRaises(HTTPException) as exc:
            await api_main.verify_write_access(payload=payload)
        self.assertEqual(exc.exception.status_code, 403)
        self.assertEqual(exc.exception.detail, EXPECTED_FORBIDDEN_DETAIL)

    async def test_write_permission_passes_and_returns_same_payload(self):
        payload = {"user_id": "u1", "guild_permission": "write"}
        result = await api_main.verify_write_access(payload=payload)
        self.assertIs(result, payload)
        self.assertEqual(result, payload)

    async def test_owner_permission_passes(self):
        payload = {"user_id": "u1", "guild_permission": "owner"}
        result = await api_main.verify_write_access(payload=payload)
        self.assertIs(result, payload)
        self.assertEqual(result, payload)

    async def test_forbidden_permissions_raise_403(self):
        cases = [
            ("read", {"user_id": "u1", "guild_permission": "read"}),
            ("missing_guild_permission", {"user_id": "u1"}),
            ("none_guild_permission", {"user_id": "u1", "guild_permission": None}),
            ("empty_string_guild_permission", {"user_id": "u1", "guild_permission": ""}),
            ("admin_guild_permission", {"user_id": "u1", "guild_permission": "admin"}),
            ("capitalized_Write_guild_permission", {"user_id": "u1", "guild_permission": "Write"}),
        ]
        for case_name, payload in cases:
            with self.subTest(case=case_name):
                await self._assert_forbidden(payload)


if __name__ == "__main__":
    unittest.main()
