"""P1-6: refresh JWT'sinde Discord access tokeni bulunmamali.

Discord tokeni sunucu tarafi kasada (sid ile) tutulur. Eski (claim'li) tokenlar
gecis icin okunur ama yeni tokenlara claim yazilmaz. DB/ag erimez: sadece
_issue_refresh_token / _resolve_discord_token helper'lari test edilir.
"""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

os.environ.setdefault("JWT_SECRET", "p1-6-unit-test-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import jwt as pyjwt

from web.api.main import (
    JWT_SECRET,
    REFRESH_TOKEN_TTL,
    _discord_token_store,
    _get_discord_token,
    _issue_refresh_token,
    _prune_discord_token_store,
    _resolve_discord_token,
    _store_discord_token,
)

FAKE_DISCORD_TOKEN = "fake-discord-access-token-for-test"


class TestRefreshTokenPayload(unittest.TestCase):
    def setUp(self):
        _discord_token_store.clear()

    def test_new_refresh_jwt_has_no_discord_token_claim(self):
        token = _issue_refresh_token("user-1", FAKE_DISCORD_TOKEN)
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        self.assertNotIn("discord_access_token", payload)
        self.assertEqual(payload["type"], "refresh")
        self.assertEqual(payload["user_id"], "user-1")
        self.assertIn("sid", payload)
        self.assertNotIn(FAKE_DISCORD_TOKEN, token)

    def test_discord_token_resolved_from_server_store_via_sid(self):
        token = _issue_refresh_token("user-1", FAKE_DISCORD_TOKEN)
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        resolved, sid = _resolve_discord_token(payload)
        self.assertEqual(resolved, FAKE_DISCORD_TOKEN)
        self.assertEqual(sid, payload["sid"])

    def test_rotation_keeps_sid_and_still_resolves(self):
        token1 = _issue_refresh_token("user-1", FAKE_DISCORD_TOKEN)
        payload1 = pyjwt.decode(token1, JWT_SECRET, algorithms=["HS256"])
        token2 = _issue_refresh_token("user-1", FAKE_DISCORD_TOKEN, sid=payload1["sid"])
        payload2 = pyjwt.decode(token2, JWT_SECRET, algorithms=["HS256"])
        self.assertEqual(payload2["sid"], payload1["sid"])
        self.assertNotIn("discord_access_token", payload2)
        resolved, _ = _resolve_discord_token(payload2)
        self.assertEqual(resolved, FAKE_DISCORD_TOKEN)

    def test_legacy_claim_token_still_resolves_for_migration(self):
        legacy = pyjwt.encode(
            {
                "type": "refresh",
                "user_id": "user-1",
                "discord_access_token": FAKE_DISCORD_TOKEN,
                "exp": datetime.now(timezone.utc) + timedelta(days=7),
            },
            JWT_SECRET,
            algorithm="HS256",
        )
        payload = pyjwt.decode(legacy, JWT_SECRET, algorithms=["HS256"])
        resolved, sid = _resolve_discord_token(payload)
        self.assertEqual(resolved, FAKE_DISCORD_TOKEN)
        # Migrasyon: legacy tokenla yenilenen refresh'te claim artik olmamali.
        new_token = _issue_refresh_token(payload["user_id"], resolved, sid=sid)
        new_payload = pyjwt.decode(new_token, JWT_SECRET, algorithms=["HS256"])
        self.assertNotIn("discord_access_token", new_payload)

    def test_unknown_sid_without_legacy_claim_resolves_to_none(self):
        payload = {"type": "refresh", "user_id": "user-1", "sid": "yok-boyle-bir-sid"}
        resolved, sid = _resolve_discord_token(payload)
        self.assertIsNone(resolved)
        self.assertEqual(sid, "yok-boyle-bir-sid")

    def test_expired_store_entry_is_not_returned(self):
        sid = "expiring-sid"
        _store_discord_token(sid, FAKE_DISCORD_TOKEN, datetime.now(timezone.utc) - timedelta(seconds=1))
        self.assertIsNone(_get_discord_token(sid))
        self.assertNotIn(sid, _discord_token_store)


class TestPruneDiscordTokenStore(unittest.TestCase):
    """_prune_discord_token_store (web/api/main.py:243-247) dogrudan testleri."""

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
        # Kosul exp <= now: tam sinirdaki kayit da silinir.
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
        # _store_discord_token, yazmadan once expires_at - REFRESH_TOKEN_TTL
        # anina gore budar; yeni kaydini o andan sonra yazar.
        _discord_token_store["eski"] = (FAKE_DISCORD_TOKEN, self.NOW)
        gelecek_exp = self.NOW + timedelta(days=1)
        _discord_token_store["gelecek"] = (FAKE_DISCORD_TOKEN, gelecek_exp)
        yeni_exp = self.NOW + REFRESH_TOKEN_TTL
        _store_discord_token("yeni", FAKE_DISCORD_TOKEN, yeni_exp)
        # eski'nin exp'i budama anina (yeni_exp - TTL == NOW) esit: <= ile silinir.
        self.assertNotIn("eski", _discord_token_store)
        self.assertEqual(_discord_token_store["gelecek"], (FAKE_DISCORD_TOKEN, gelecek_exp))
        self.assertEqual(_discord_token_store["yeni"], (FAKE_DISCORD_TOKEN, yeni_exp))


if __name__ == "__main__":
    unittest.main()
