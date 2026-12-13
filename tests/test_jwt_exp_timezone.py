import os
import sys
import unittest
import asyncio
from datetime import datetime, timezone, timedelta

os.environ.setdefault("JWT_SECRET", "test-secret-for-local-tests")

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api.main import JWT_SECRET, verify_token

MAIN_PY = os.path.join(PROJECT_ROOT, "web", "api", "main.py")


class TestJwtExpTimezone(unittest.TestCase):
    def test_no_naive_utcnow_in_api_main(self):
        """JWT exp production must use timezone-aware now(), never utcnow()."""
        with open(MAIN_PY, encoding="utf-8") as f:
            source = f.read()
        self.assertNotIn("datetime." + "utcnow", source)
        # Both endpoints (OAuth callback + refresh) mint access+refresh tokens.
        self.assertGreaterEqual(source.count("datetime.now(timezone.utc)"), 4)

    def test_aware_exp_token_verifies_and_lifetime_is_correct(self):
        """Access token (in the form production produces) passes verify_token.

        Final-merge adaptation: a refresh token must NOT pass verify_token
        (p0-token-type: a refresh token is not accepted as a Bearer token;
        the refresh flow performs its own type check). Therefore the
        refresh lifetime is verified by decoding it, without passing it
        to verify_token.
        """
        now = datetime.now(timezone.utc)
        payload = {
            "type": "access",
            "user_id": "111222333444555666",
            "exp": now + timedelta(minutes=15),
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        decoded = asyncio.new_event_loop().run_until_complete(verify_token(creds))
        expected = int((now + timedelta(minutes=15)).timestamp())
        self.assertAlmostEqual(decoded["exp"], expected, delta=2)

        refresh_payload = {
            "type": "refresh",
            "user_id": "111222333444555666",
            "exp": now + timedelta(days=7),
        }
        refresh_token = jwt.encode(refresh_payload, JWT_SECRET, algorithm="HS256")
        decoded_refresh = jwt.decode(refresh_token, JWT_SECRET, algorithms=["HS256"])
        self.assertAlmostEqual(
            decoded_refresh["exp"],
            int((now + timedelta(days=7)).timestamp()),
            delta=2,
        )
        refresh_creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=refresh_token
        )
        with self.assertRaises(HTTPException) as ctx:
            asyncio.new_event_loop().run_until_complete(verify_token(refresh_creds))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_expired_token_is_rejected(self):
        payload = {
            "type": "access",
            "user_id": "111222333444555666",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        with self.assertRaises(HTTPException) as ctx:
            asyncio.new_event_loop().run_until_complete(verify_token(creds))
        self.assertEqual(ctx.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
