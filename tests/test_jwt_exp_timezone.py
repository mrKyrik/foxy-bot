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
        """Tokens built the way production builds them decode via verify_token."""
        now = datetime.now(timezone.utc)
        for lifetime, delta in (("access", timedelta(minutes=15)), ("refresh", timedelta(days=7))):
            payload = {
                "type": lifetime,
                "user_id": "111222333444555666",
                "exp": now + delta,
            }
            token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
            creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
            decoded = asyncio.new_event_loop().run_until_complete(verify_token(creds))
            expected = int((now + delta).timestamp())
            self.assertAlmostEqual(decoded["exp"], expected, delta=2)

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
