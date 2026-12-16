"""Leveling role-rewards web API tests (flow12).

Scope (web/api/main.py):
- GET  /api/level-rewards/{guild}  (verify_guild_access — read is enough)
- PUT  /api/level-rewards/{guild}  (verify_write_access — replace-all)
  levels unique int 1..100; role snowflake 17..20 digits, != guild
  (@everyone); when the live guild-role payload is available the role
  must exist in it, when unavailable (None) shape validation applies.
  A rejected payload never reaches replace_level_rewards.

Plus Database.get_level_rewards / replace_level_rewards accessor pins
with stubbed fetch/execute (no live DB), mirroring the rep-rewards
accessor tests.
"""
import base64
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("JWT_SECRET", "level-rewards-unit-test-secret")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", base64.b64encode(b"\x01" * 32).decode())

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import HTTPException
from fastapi.testclient import TestClient

from web.api import main

GUILD = "999888777666555444"
ROLE_A = "111222333444555666"
ROLE_B = "222333444555666777"
ROLE_UNKNOWN = "333444555666777888"


class FakeSharedDB:
    def __init__(self):
        self.level_rewards = {}  # level -> role_id
        self.replace_calls = []
        self.mode = "stack"
        self.mode_set_calls = []

    async def get_level_rewards(self, guild_id):
        return sorted(self.level_rewards.items())

    async def replace_level_rewards(self, guild_id, rewards):
        self.replace_calls.append(list(rewards))
        self.level_rewards = {int(level): str(role) for level, role in rewards}
        return sorted(self.level_rewards.items())

    async def get_level_reward_mode(self, guild_id):
        return self.mode

    async def set_level_reward_mode(self, guild_id, mode):
        self.mode_set_calls.append(mode)
        self.mode = mode
        return mode


class LevelRewardsBase(unittest.TestCase):
    permission = "write"

    def setUp(self):
        self.db = FakeSharedDB()
        self.live_roles = None  # None = payload unavailable (fallback path)
        self._state = {"permission": self.permission}

        async def fake_ensure():
            return None

        def guild_access():
            return {"user_id": "1", "guild_permission": self._state["permission"]}

        def write_access():
            if self._state["permission"] not in ("write", "owner"):
                raise HTTPException(status_code=403, detail="write required")
            return {"user_id": "1", "guild_permission": self._state["permission"]}

        self._patches = [
            mock.patch.object(main, "shared_db", self.db),
            mock.patch.object(main, "_ensure_shared_db_pool", fake_ensure),
            mock.patch.object(main, "RATE_LIMIT", 100000),
            mock.patch.object(main, "_fetch_guild_role_ids", lambda gid: self.live_roles),
        ]
        for p in self._patches:
            p.start()
        saved_counts = dict(main.ip_request_counts)
        main.ip_request_counts.clear()

        def _restore():
            for p in reversed(self._patches):
                p.stop()
            main.ip_request_counts.clear()
            main.ip_request_counts.update(saved_counts)

        self.addCleanup(_restore)
        main.app.dependency_overrides[main.verify_guild_access] = guild_access
        main.app.dependency_overrides[main.verify_write_access] = write_access
        self.addCleanup(main.app.dependency_overrides.clear)
        self.client = TestClient(main.app, raise_server_exceptions=False)

    def put(self, rewards, mode=None):
        payload = {"rewards": rewards}
        if mode is not None:
            payload["mode"] = mode
        return self.client.put(f"/api/level-rewards/{GUILD}", json=payload)


class TestLevelRewardsApi(LevelRewardsBase):
    def test_get_empty_then_put_replaces_all_sorted(self):
        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"guild_id": GUILD, "rewards": [], "mode": "stack"})

        r = self.put([
            {"level": 10, "role_id": ROLE_B},
            {"level": 5, "role_id": ROLE_A},
        ])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["rewards"], [
            {"level": 5, "role_id": ROLE_A},
            {"level": 10, "role_id": ROLE_B},
        ])

        # PUT is replace-all: omitting a level removes its reward.
        r = self.put([{"level": 5, "role_id": ROLE_A}])
        self.assertEqual(r.status_code, 200)
        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.json()["rewards"], [{"level": 5, "role_id": ROLE_A}])

        # Empty list clears everything.
        r = self.put([])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["rewards"], [])

    def test_level_bounds_and_duplicates_rejected_without_write(self):
        self.put([{"level": 5, "role_id": ROLE_A}])
        calls = len(self.db.replace_calls)
        for bad in (
            [{"level": 0, "role_id": ROLE_A}],
            [{"level": 101, "role_id": ROLE_A}],
            [{"level": -1, "role_id": ROLE_A}],
            [{"level": 5, "role_id": ROLE_A}, {"level": 5, "role_id": ROLE_B}],
        ):
            r = self.put(bad)
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(len(self.db.replace_calls), calls)
        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.json()["rewards"], [{"level": 5, "role_id": ROLE_A}])

    def test_role_snowflake_shape_rejected(self):
        for bad_role in ("555", "not-a-role", GUILD, "", ROLE_A + "99999"):
            r = self.put([{"level": 5, "role_id": bad_role}])
            self.assertEqual(r.status_code, 400, bad_role)
        self.assertEqual(self.db.replace_calls, [])

    def test_role_must_exist_in_live_payload_when_available(self):
        self.live_roles = {ROLE_A, ROLE_B}
        r = self.put([{"level": 5, "role_id": ROLE_UNKNOWN}])
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.db.replace_calls, [])
        r = self.put([{"level": 5, "role_id": ROLE_A}])
        self.assertEqual(r.status_code, 200)

    def test_role_shape_only_when_live_payload_unavailable(self):
        self.live_roles = None
        r = self.put([{"level": 5, "role_id": ROLE_UNKNOWN}])
        self.assertEqual(r.status_code, 200)

    def test_put_write_gated_but_get_readable(self):
        self._state["permission"] = "read"
        r = self.put([{"level": 5, "role_id": ROLE_A}])
        self.assertEqual(r.status_code, 403)
        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.status_code, 200)

    def test_mode_defaults_stack_and_round_trips(self):
        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.json()["mode"], "stack")  # unset -> historical default

        r = self.put([{"level": 5, "role_id": ROLE_A}], mode="sequential")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["mode"], "sequential")
        self.assertEqual(self.db.mode_set_calls, ["sequential"])

        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.json()["mode"], "sequential")

        # Omitted mode keeps the current value (no setter call).
        r = self.put([{"level": 5, "role_id": ROLE_A}])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["mode"], "sequential")
        self.assertEqual(self.db.mode_set_calls, ["sequential"])

        r = self.put([], mode="stack")
        self.assertEqual(r.json()["mode"], "stack")

    def test_invalid_mode_400_without_any_write(self):
        self.put([{"level": 5, "role_id": ROLE_A}], mode="sequential")
        replace_calls = len(self.db.replace_calls)
        set_calls = len(self.db.mode_set_calls)
        for bad in ("both", "", "STACKED", "seq"):
            r = self.put([{"level": 5, "role_id": ROLE_A}], mode=bad)
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(len(self.db.replace_calls), replace_calls)
        self.assertEqual(len(self.db.mode_set_calls), set_calls)
        r = self.client.get(f"/api/level-rewards/{GUILD}")
        self.assertEqual(r.json()["mode"], "sequential")


class TestLevelRewardsDbAccessors(unittest.TestCase):
    def _db(self):
        from core.database import Database

        db = Database.__new__(Database)
        db.calls = []
        db.rows = [
            {"level": 10, "role_id": ROLE_B},
            {"level": 5, "role_id": ROLE_A},
        ]

        async def fake_fetchall(query, *args):
            db.calls.append(("fetchall", query, args))
            return list(db.rows)

        async def fake_execute(query, *args):
            db.calls.append(("execute", query, args))
            return mock.Mock(rowcount=2)

        async def fake_executemany(query, data):
            db.calls.append(("executemany", query, data))
            return mock.Mock(rowcount=len(data))

        db.fetchall = fake_fetchall
        db.execute = fake_execute
        db.executemany = fake_executemany
        db.mode_row = {"reward_mode": "sequential"}

        async def fake_fetchone(query, *args):
            db.calls.append(("fetchone", query, args))
            return db.mode_row

        db.fetchone = fake_fetchone
        return db

    def test_get_parses_dict_rows(self):
        import asyncio

        db = self._db()
        rows = asyncio.run(db.get_level_rewards(GUILD))
        self.assertEqual(rows, [(10, ROLE_B), (5, ROLE_A)])
        self.assertIn("level_rewards", db.calls[0][1])

    def test_replace_deletes_then_inserts_then_rereads(self):
        import asyncio

        db = self._db()
        rows = asyncio.run(db.replace_level_rewards(GUILD, [(5, ROLE_A)]))
        kinds = [c[0] for c in db.calls]
        self.assertEqual(kinds, ["execute", "executemany", "fetchall"])
        self.assertEqual(db.calls[1][2], [(GUILD, 5, ROLE_A)])
        self.assertEqual(rows, [(10, ROLE_B), (5, ROLE_A)])  # stubbed read-back

    def test_replace_empty_skips_insert(self):
        import asyncio

        db = self._db()
        asyncio.run(db.replace_level_rewards(GUILD, []))
        kinds = [c[0] for c in db.calls]
        self.assertEqual(kinds, ["execute", "fetchall"])

    def test_mode_get_defaults_stack_on_missing_or_unknown_row(self):
        import asyncio

        db = self._db()
        db.mode_row = None
        self.assertEqual(asyncio.run(db.get_level_reward_mode(GUILD)), "stack")
        db.mode_row = {"reward_mode": "bogus"}
        self.assertEqual(asyncio.run(db.get_level_reward_mode(GUILD)), "stack")
        db.mode_row = {"reward_mode": "sequential"}
        self.assertEqual(asyncio.run(db.get_level_reward_mode(GUILD)), "sequential")
        self.assertIn("level_reward_settings", db.calls[-1][1])

    def test_mode_set_deletes_then_inserts_and_validates(self):
        import asyncio

        db = self._db()
        self.assertEqual(asyncio.run(db.set_level_reward_mode(GUILD, "sequential")), "sequential")
        kinds = [c[0] for c in db.calls]
        self.assertEqual(kinds, ["execute", "execute"])
        self.assertIn("DELETE FROM level_reward_settings", db.calls[0][1])
        self.assertEqual(db.calls[1][2], (GUILD, "sequential"))
        db.calls.clear()
        with self.assertRaises(ValueError):
            asyncio.run(db.set_level_reward_mode(GUILD, "both"))
        self.assertEqual(db.calls, [])  # invalid mode never writes


if __name__ == "__main__":
    unittest.main()
