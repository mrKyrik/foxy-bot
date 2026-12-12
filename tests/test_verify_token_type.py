import os

# web.api.main import aninda JWT_SECRET ister; import oncesi set edilmeli.
os.environ.setdefault("JWT_SECRET", "test-secret-for-local-tests-1234567890")

import asyncio
import sys
import unittest
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api.main import JWT_SECRET, verify_token


def _token(payload_type):
    payload = {
        "user_id": "111222333444555666",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
    }
    if payload_type is not None:
        payload["type"] = payload_type
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def _verify(creds):
    return asyncio.new_event_loop().run_until_complete(verify_token(creds))


class TestVerifyTokenType(unittest.TestCase):
    def test_refresh_token_rejected_as_bearer(self):
        """type=refresh token, access token gibi kabul edilmemeli (401)."""
        with self.assertRaises(HTTPException) as ctx:
            _verify(_token("refresh"))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_access_token_still_accepted(self):
        """type=access davranisi korunur: payload aynen doner."""
        payload = _verify(_token("access"))
        self.assertEqual(payload["type"], "access")
        self.assertEqual(payload["user_id"], "111222333444555666")

    def test_missing_type_rejected(self):
        """type alani olmayan token da access sayilmaz (401)."""
        with self.assertRaises(HTTPException) as ctx:
            _verify(_token(None))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_other_type_rejected(self):
        with self.assertRaises(HTTPException) as ctx:
            _verify(_token("baska-tip"))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_garbage_token_still_rejected(self):
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="degil.bir.jwt")
        with self.assertRaises(HTTPException) as ctx:
            _verify(creds)
        self.assertEqual(ctx.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
