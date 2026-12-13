"""P1-6 follow-up: no Discord token in the refresh JWT; session is in web_sessions.

No DB/network access: only _issue_refresh_token + encryption + in-memory
fallback helpers are tested. Endpoint/DB tests are in
tests/test_web_sessions.py. Legacy claim reading REMOVED (sharp cookie-only
transition).
"""
import base64
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

os.environ.setdefault("JWT_SECRET", "p1-6-unit-test-secret")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", base64.b64encode(b"\x01" * 32).decode())

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import jwt as pyjwt

from web.api.main import (
    JWT_SECRET,
    _decrypt_token,
    REFRESH_TOKEN_TTL,
    _discord_token_store,
    _encrypt_token,
    _get_discord_token,
    _issue_refresh_token,
    _memory_sessions,
    _prune_discord_token_store,
    _store_discord_token,
)

FAKE_DISCORD_TOKEN = "fake-discord-access-token-for-test"
OTHER_KEY = base64.b64encode(b"\x02" * 32).decode()


class TestRefreshTokenPayload(unittest.TestCase):
    def setUp(self):
        _discord_token_store.clear()
        _memory_sessions.clear()

    def test_new_refresh_jwt_has_no_discord_token_claim(self):
        token = _issue_refresh_token("user-1")
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        self.assertNotIn("discord_access_token", payload)
        self.assertEqual(payload["type"], "refresh")
        self.assertEqual(payload["user_id"], "user-1")
        self.assertIn("sid", payload)
        self.assertNotIn(FAKE_DISCORD_TOKEN, token)

    def test_rotation_keeps_sid(self):
        token1 = _issue_refresh_token("user-1")
        payload1 = pyjwt.decode(token1, JWT_SECRET, algorithms=["HS256"])
        token2 = _issue_refresh_token("user-1", sid=payload1["sid"])
        payload2 = pyjwt.decode(token2, JWT_SECRET, algorithms=["HS256"])
        self.assertEqual(payload2["sid"], payload1["sid"])
        self.assertNotIn("discord_access_token", payload2)

    def test_expired_store_entry_is_not_returned(self):
        sid = "expiring-sid"
        _store_discord_token(sid, FAKE_DISCORD_TOKEN, datetime.now(timezone.utc) - timedelta(seconds=1))
        self.assertIsNone(_get_discord_token(sid))
        self.assertNotIn(sid, _discord_token_store)


class TestTokenEncryption(unittest.TestCase):
    def test_roundtrip(self):
        enc = _encrypt_token(FAKE_DISCORD_TOKEN)
        self.assertTrue(enc.startswith("v1:"))
        self.assertNotIn(FAKE_DISCORD_TOKEN, enc)
        self.assertEqual(_decrypt_token(enc), FAKE_DISCORD_TOKEN)

    def test_same_plaintext_encrypts_differently(self):
        self.assertNotEqual(_encrypt_token(FAKE_DISCORD_TOKEN), _encrypt_token(FAKE_DISCORD_TOKEN))

    def test_wrong_key_rejected(self):
        enc = _encrypt_token(FAKE_DISCORD_TOKEN)
        with mock.patch.dict(os.environ, {"TOKEN_ENCRYPTION_KEY": OTHER_KEY}):
            self.assertIsNone(_decrypt_token(enc))

    def test_bad_prefix_and_garbage_rejected(self):
        self.assertIsNone(_decrypt_token("v0:abc"))
        self.assertIsNone(_decrypt_token("v1:not-base64!!"))
        self.assertIsNone(_decrypt_token(None))

    def test_missing_key_disables_encryption(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TOKEN_ENCRYPTION_KEY", None)
            self.assertIsNone(_encrypt_token(FAKE_DISCORD_TOKEN))
class TestPruneDiscordTokenStore(unittest.TestCase):
    """Direct tests for _prune_discord_token_store (web/api/main.py:243-247)."""

    NOW = datetime(2026, 12, 11, 12, 0, 0, tzinfo=timezone.utc)

    def setUp(self):
        _discord_token_store.clear()

    def test_empty_store_is_noop(self):
        self.assertIsNone(_prune_discord_token_store(self.NOW))
        self.assertEqual(_discord_token_store, {})

    def test_past_exp_removed_future_exp_kept(self):
        _discord_token_store["gecmis"] = (FAKE_DISCORD_TOKEN, self.NOW - timedelta(seconds=1))
        _discord_token_store["gelecek"] = (FAKE_DISCORD_TOKEN, self.NOW + timedelta(seconds=1))
        _prune_discord_token_store(self.NOW)
        self.assertNotIn("gecmis", _discord_token_store)
        self.assertEqual(
            _discord_token_store["gelecek"],
            (FAKE_DISCORD_TOKEN, self.NOW + timedelta(seconds=1)),
        )

    def test_boundary_exp_equal_now_is_removed(self):
        # condition exp <= now: the record exactly at the boundary is also deleted.
        _discord_token_store["sinir"] = (FAKE_DISCORD_TOKEN, self.NOW)
        _prune_discord_token_store(self.NOW)
        self.assertNotIn("sinir", _discord_token_store)

    def test_now_none_uses_real_now(self):
        gercek_simdi = datetime.now(timezone.utc)
        _discord_token_store["gecmis"] = (
            FAKE_DISCORD_TOKEN,
            gercek_simdi - timedelta(seconds=1),
        )
        _discord_token_store["gelecek"] = (
            FAKE_DISCORD_TOKEN,
            gercek_simdi + timedelta(hours=1),
        )
        _prune_discord_token_store()
        self.assertNotIn("gecmis", _discord_token_store)
        self.assertIn("gelecek", _discord_token_store)

    def test_store_prunes_old_entries_before_writing(self):
        # _store_discord_token prunes by the expires_at - REFRESH_TOKEN_TTL
        # instant before writing; it writes its new record after that instant.
        _discord_token_store["eski"] = (FAKE_DISCORD_TOKEN, self.NOW)
        gelecek_exp = self.NOW + timedelta(days=1)
        _discord_token_store["gelecek"] = (FAKE_DISCORD_TOKEN, gelecek_exp)
        yeni_exp = self.NOW + REFRESH_TOKEN_TTL
        _store_discord_token("yeni", FAKE_DISCORD_TOKEN, yeni_exp)
        # old entry's exp equals the prune instant (yeni_exp - TTL == NOW): deleted via <=
        self.assertNotIn("eski", _discord_token_store)
        self.assertEqual(_discord_token_store["gelecek"], (FAKE_DISCORD_TOKEN, gelecek_exp))
        self.assertEqual(_discord_token_store["yeni"], (FAKE_DISCORD_TOKEN, yeni_exp))


if __name__ == "__main__":
    unittest.main()
