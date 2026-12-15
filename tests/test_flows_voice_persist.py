"""Voice-time persistence pin tests (FLOW-VOICE-PERSISTENCE).

Spec: additive ``flow_voice_day_totals`` table behind
``FLOW_VOICE_PERSISTENCE_ENABLED`` (default OFF). OFF = in-memory
tracker only, zero DB reads/writes. ON = flush at voice_leave and
stream stop/switch-close via the translator ON CONFLICT (MERGE)
upsert; read ctx = DB all-days sum + unflushed remainder + live
segment, one PK-prefix SUM only when a loaded rule carries a
voice-time condition. DB failure falls back to in-memory totals
and never raises. No backfill; a segment is credited whole to its
UTC close day (v1 documented boundary).

All timing uses a fake clock; the DB is an in-memory FakeDB
implementing the accessor seam.
"""
import asyncio
import logging
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import (  # noqa: E402
    Flows,
    VoiceTimeTracker,
    _voice_persist_day,
)
from core import flows as fc  # noqa: E402
from core.database import TABLE_PRIMARY_KEYS, Database  # noqa: E402

GUILD_ID = "910000000000000011"
GUILD2_ID = "910000000000000012"
ACTOR_ID = "910000000000000013"
OTHER_ID = "910000000000000014"

ON = {"FLOW_VOICE_PERSISTENCE_ENABLED": "1"}


def run(coro):
    return asyncio.run(coro)


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += float(seconds)
        return self.now


class FakeDB:
    """In-memory flow_voice_day_totals behind the accessor seam."""

    def __init__(self):
        self.rows = {}          # (guild, user, day) -> [voice, stream]
        self.add_calls = []
        self.sum_calls = []
        self.fail_add = False
        self.fail_sum = False

    async def add_flow_voice_seconds(self, guild_id, user_id, day,
                                     voice_seconds, stream_seconds):
        self.add_calls.append((str(guild_id), str(user_id), str(day),
                               int(voice_seconds), int(stream_seconds)))
        if self.fail_add:
            raise RuntimeError("db down (add)")
        key = (str(guild_id), str(user_id), str(day))
        row = self.rows.setdefault(key, [0, 0])
        row[0] += int(voice_seconds)
        row[1] += int(stream_seconds)

    async def sum_flow_voice_seconds(self, guild_id, user_id):
        self.sum_calls.append((str(guild_id), str(user_id)))
        if self.fail_sum:
            raise RuntimeError("db down (sum)")
        voice = stream = 0
        for (g, u, _day), (v, s) in self.rows.items():
            if g == str(guild_id) and u == str(user_id):
                voice += v
                stream += s
        return (voice, stream)

    def total(self, guild_id, user_id):
        return run(self.sum_flow_voice_seconds(guild_id, user_id))


def make_cog(clock, db):
    cog = Flows.__new__(Flows)
    cog._voice_tracker = VoiceTimeTracker(clock=clock)
    cog.bot = SimpleNamespace(db=db)
    cog._guild_locks = {}
    return cog


def guild_member(guild_id=GUILD_ID, user_id=ACTOR_ID):
    return (SimpleNamespace(id=guild_id),
            SimpleNamespace(id=user_id, bot=False))


def make_rule(**overrides):
    rule = {
        "id": "rule-vp", "name": "VP rule", "event_type": "voice_leave",
        "guild_id": GUILD_ID,
        "conditions": [{"kind": "voice_minutes_at_least", "minutes": 60}],
        "actions": [{"kind": "send_message", "template": "hi",
                     "channel_id": None}],
        "state": "enabled", "created_by": ACTOR_ID,
        "owner_role_ids_snapshot": [], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


# ---------------------------------------------------------------------------
# Flag gate
# ---------------------------------------------------------------------------

class TestPersistenceGate(unittest.TestCase):
    def test_defaults_off(self):
        self.assertFalse(fc.voice_persistence_enabled({}))
        for off in ("0", "off", "false", "", "2"):
            self.assertFalse(
                fc.voice_persistence_enabled(
                    {"FLOW_VOICE_PERSISTENCE_ENABLED": off}), off)

    def test_explicit_on_values(self):
        for on in ("1", "true", "yes", "on", " ON "):
            self.assertTrue(
                fc.voice_persistence_enabled(
                    {"FLOW_VOICE_PERSISTENCE_ENABLED": on}), on)

    def test_independent_of_conditions_gate(self):
        env = {"FLOW_VOICE_TIME_CONDITIONS_ENABLED": "1"}
        self.assertFalse(fc.voice_persistence_enabled(env))
        env = {"FLOW_VOICE_PERSISTENCE_ENABLED": "1"}
        self.assertFalse(fc.voice_time_conditions_enabled(env))


# ---------------------------------------------------------------------------
# Flag OFF: zero DB interaction, in-memory behaviour unchanged
# ---------------------------------------------------------------------------

class TestFlagOffNoDb(unittest.TestCase):
    def test_track_and_flush_and_enrich_touch_no_db(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, {}, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(3600)
                leave = {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}}
                cog._track_voice_time(leave, guild, member)
                self.assertEqual(leave["voice_minutes"], 60)
                cog.note_voice_stream_transition(GUILD_ID, ACTOR_ID, True)
                clock.advance(600)
                cog.note_voice_stream_transition(GUILD_ID, ACTOR_ID, False)
                # Explicit file-path calls must also stay inert OFF.
                self.assertFalse(
                    await cog._flush_voice_persistence(GUILD_ID, ACTOR_ID))
                await cog._enrich_voice_time_persistence(
                    leave, guild, member, [make_rule()])
                self.assertEqual(leave["voice_minutes"], 60)
                await asyncio.sleep(0)  # let any scheduled task run
        run(scenario())
        self.assertEqual(db.add_calls, [])
        self.assertEqual(db.sum_calls, [])
        self.assertEqual(db.rows, {})


# ---------------------------------------------------------------------------
# Flag ON: flush / read round-trip, no double count, remainder carry
# ---------------------------------------------------------------------------

class TestFlushReadRoundTrip(unittest.TestCase):
    def test_flush_then_restart_read_survives(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(3600)
                leave = {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}}
                cog._track_voice_time(leave, guild, member)
                self.assertTrue(await cog._flush_voice_persistence(
                    GUILD_ID, ACTOR_ID))
                # "Restart": brand-new tracker/cog, same DB.
                cog2 = make_cog(FakeClock(), db)
                preview = {"type": "voice_leave", "actor_id": ACTOR_ID,
                           "values": {}, "voice_minutes": 0,
                           "stream_minutes": 0}
                await cog2._enrich_voice_time_persistence(
                    preview, guild, member, [make_rule()])
                self.assertEqual(preview["voice_minutes"], 60)
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (3600, 0))
        self.assertEqual(len(db.add_calls), 1)
        g, u, day, v, s = db.add_calls[0]
        self.assertEqual((g, u, v, s), (GUILD_ID, ACTOR_ID, 3600, 0))
        self.assertEqual(day, _voice_persist_day())

    def test_no_double_count_flush_plus_snapshot(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(1800)
                leave = {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}}
                cog._track_voice_time(leave, guild, member)
                await cog._flush_voice_persistence(GUILD_ID, ACTOR_ID)
                # Same-process read: DB 1800 + unflushed 0 + live 0 = 30m
                # (not 60m from DB + memory snapshot stacked).
                event = {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}, "voice_minutes": 0,
                         "stream_minutes": 0}
                await cog._enrich_voice_time_persistence(
                    event, guild, member, [make_rule()])
                self.assertEqual(event["voice_minutes"], 30)
                # Second close adds only the new segment.
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(1800)
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                await cog._flush_voice_persistence(GUILD_ID, ACTOR_ID)
                event2 = {"type": "voice_leave", "actor_id": ACTOR_ID,
                          "values": {}, "voice_minutes": 0,
                          "stream_minutes": 0}
                await cog._enrich_voice_time_persistence(
                    event2, guild, member, [make_rule()])
                self.assertEqual(event2["voice_minutes"], 60)
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (3600, 0))

    def test_subsecond_remainder_carries_across_restart_floor(self):
        # Two 30s segments after a flushed 3600s: remainder is kept
        # in-process; across restart only whole flushed seconds live.
        clock = FakeClock()
        db = FakeDB()
        db.rows[(GUILD_ID, ACTOR_ID, "2026-12-15")] = [3600, 0]
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                for _ in range(2):
                    cog._track_voice_time(
                        {"type": "voice_join", "actor_id": ACTOR_ID,
                         "values": {}}, guild, member)
                    clock.advance(30)
                    cog._track_voice_time(
                        {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}}, guild, member)
                await cog._flush_voice_persistence(GUILD_ID, ACTOR_ID)
                event = {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}, "voice_minutes": 0,
                         "stream_minutes": 0}
                await cog._enrich_voice_time_persistence(
                    event, guild, member, [make_rule()])
                self.assertEqual(event["voice_minutes"], 61)  # 3660s
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (3660, 0))

    def test_read_gated_on_voice_time_rule(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()
        plain = make_rule(conditions=[])
        event = {"type": "voice_leave", "actor_id": ACTOR_ID,
                 "values": {}, "voice_minutes": 7, "stream_minutes": 3}
        with patch.dict(os.environ, ON, clear=True):
            run(cog._enrich_voice_time_persistence(
                event, guild, member, [plain]))
        self.assertEqual(db.sum_calls, [])  # zero queries without a rule
        self.assertEqual(event["voice_minutes"], 7)

    def test_track_persisted_totals_param(self):
        clock = FakeClock()
        cog = make_cog(clock, FakeDB())
        guild, member = guild_member()
        event = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(event, guild, member, persisted_totals=(7200, 3600))
        self.assertEqual(event["voice_minutes"], 120)
        self.assertEqual(event["stream_minutes"], 60)


# ---------------------------------------------------------------------------
# Restart loss bounded to the unflushed tail
# ---------------------------------------------------------------------------

class TestRestartLossBounded(unittest.TestCase):
    def test_only_unflushed_tail_and_open_segment_lost(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(3661)  # 3661s close; flush credits 3661
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                await cog._flush_voice_persistence(GUILD_ID, ACTOR_ID)
                # Open a second segment that never closes (lost tail).
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(600)
                # Restart: flushed 3661s survive; the 600s open segment
                # and any <1s remainder do not.
                cog2 = make_cog(FakeClock(), db)
                tracker2 = cog2._get_voice_tracker()
                self.assertEqual(
                    tracker2.persisted_minutes(GUILD_ID, ACTOR_ID, 3661, 0),
                    {"voice_minutes": 61, "stream_minutes": 0})
                self.assertEqual(
                    tracker2.unflushed_seconds(GUILD_ID, ACTOR_ID), (0.0, 0.0))
        run(scenario())


# ---------------------------------------------------------------------------
# Stream segment close (incl. switch-close via voice_leave)
# ---------------------------------------------------------------------------

class TestStreamFlush(unittest.TestCase):
    def test_stream_stop_flushes_stream_seconds(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog.note_voice_stream_transition(GUILD_ID, ACTOR_ID, True)
                clock.advance(900)
                cog.note_voice_stream_transition(GUILD_ID, ACTOR_ID, False)
                # Scheduled flush task: drain it deterministically.
                tasks = list(getattr(cog, "_voice_flush_tasks", ()) or ())
                for task in tasks:
                    await task
                event = {"type": "voice_leave", "actor_id": ACTOR_ID,
                         "values": {}, "voice_minutes": 0,
                         "stream_minutes": 0}
                rule = make_rule(conditions=[
                    {"kind": "stream_minutes_at_least", "minutes": 15}])
                await cog._enrich_voice_time_persistence(
                    event, guild, member, [rule])
                self.assertEqual(event["stream_minutes"], 15)
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (0, 900))

    def test_voice_leave_flush_closes_stream_too(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                cog.note_voice_stream_transition(GUILD_ID, ACTOR_ID, True)
                clock.advance(1800)
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                await cog._flush_voice_persistence(GUILD_ID, ACTOR_ID)
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (1800, 1800))


# ---------------------------------------------------------------------------
# handle_event wiring: flush at live voice_leave only
# ---------------------------------------------------------------------------

class TestHandleEventFlush(unittest.TestCase):
    def _run_leave(self, cog, guild, member, *, dry_run=False):
        async def scenario():
            return await cog.handle_event(
                {"type": "voice_leave", "actor_id": ACTOR_ID,
                 "origin": "user", "values": {}}, guild, member,
                dry_run=dry_run, rules=[])
        return run(scenario())

    def test_live_leave_flushes_dry_run_writes_nothing(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()
        cog._track_voice_time(
            {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}},
            guild, member)
        clock.advance(1200)
        with patch.dict(os.environ, ON, clear=True):
            self._run_leave(cog, guild, member, dry_run=True)
            self.assertEqual(db.add_calls, [])  # dry-run writes nothing
            cog._track_voice_time(
                {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}},
                guild, member)  # no-op: dry-run kept the segment open
            clock.advance(1200)
            self._run_leave(cog, guild, member)
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (2400, 0))

    def test_flag_off_leave_writes_nothing(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()
        cog._track_voice_time(
            {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}},
            guild, member)
        clock.advance(1200)
        with patch.dict(os.environ, {}, clear=True):
            self._run_leave(cog, guild, member)
        self.assertEqual(db.add_calls, [])
        self.assertEqual(db.sum_calls, [])
        self.assertEqual(db.rows, {})


# ---------------------------------------------------------------------------
# DB failure: warning + fallback, retry at next close, never raises
# ---------------------------------------------------------------------------

class TestDbFailureFallback(unittest.TestCase):
    def test_failed_flush_retries_at_next_close_exactly_once(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(1800)
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                db.fail_add = True
                with self.assertLogs("Commands.flows", level="WARNING"):
                    ok = await cog._flush_voice_persistence(
                        GUILD_ID, ACTOR_ID)
                self.assertFalse(ok)
                # Baseline untouched: still fully unflushed.
                self.assertEqual(
                    cog._get_voice_tracker().pending_flush_seconds(
                        GUILD_ID, ACTOR_ID), (1800, 0))
                db.fail_add = False
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(1800)
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                self.assertTrue(await cog._flush_voice_persistence(
                    GUILD_ID, ACTOR_ID))
        run(scenario())
        # 1800 (retried) + 1800 (new) credited once each.
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (3600, 0))

    def test_concurrent_closes_credit_once(self):
        # A slow adder yields mid-flush; a second close lands during
        # the await. The in-flight guard defers the second flush and
        # the running flush's re-check pass credits its segment —
        # each second exactly once.
        clock = FakeClock()

        class SlowDB(FakeDB):
            async def add_flow_voice_seconds(self, *args):
                await asyncio.sleep(0)
                await super().add_flow_voice_seconds(*args)

        db = SlowDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(1800)
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                first = asyncio.create_task(
                    cog._flush_voice_persistence(GUILD_ID, ACTOR_ID))
                await asyncio.sleep(0)  # first flush now mid-await
                cog._track_voice_time(
                    {"type": "voice_join", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                clock.advance(1800)
                cog._track_voice_time(
                    {"type": "voice_leave", "actor_id": ACTOR_ID,
                     "values": {}}, guild, member)
                # Deferred to the in-flight flush (returns False).
                self.assertFalse(await cog._flush_voice_persistence(
                    GUILD_ID, ACTOR_ID))
                self.assertTrue(await first)
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (3600, 0))

    def test_failed_read_falls_back_to_memory_totals(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()
        cog._track_voice_time(
            {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}},
            guild, member)
        clock.advance(3600)
        leave = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(leave, guild, member)
        self.assertEqual(leave["voice_minutes"], 60)
        db.fail_sum = True

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                with self.assertLogs("Commands.flows", level="WARNING"):
                    await cog._enrich_voice_time_persistence(
                        leave, guild, member, [make_rule()])
        run(scenario())  # never raises
        self.assertEqual(leave["voice_minutes"], 60)  # memory fallback


# ---------------------------------------------------------------------------
# Dry-run synthetic preserved through the persisted read
# ---------------------------------------------------------------------------

class TestDryRunSynthetic(unittest.TestCase):
    def test_synthetic_threshold_preserved_and_nothing_written(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)
        guild, member = guild_member()
        event = {"type": "voice_leave", "actor_id": ACTOR_ID,
                 "values": {}, "voice_minutes": 500, "stream_minutes": 0}

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                await cog._enrich_voice_time_persistence(
                    event, guild, member, [make_rule()], dry_run=True)
        run(scenario())
        self.assertEqual(event["voice_minutes"], 500)  # max(synthetic, DB)
        self.assertEqual(db.add_calls, [])


# ---------------------------------------------------------------------------
# Isolation across guilds / users
# ---------------------------------------------------------------------------

class TestIsolation(unittest.TestCase):
    def test_pairs_flush_and_read_independently(self):
        clock = FakeClock()
        db = FakeDB()
        cog = make_cog(clock, db)

        async def scenario():
            with patch.dict(os.environ, ON, clear=True):
                for gid, uid, secs in ((GUILD_ID, ACTOR_ID, 3600),
                                       (GUILD2_ID, ACTOR_ID, 600),
                                       (GUILD_ID, OTHER_ID, 120)):
                    g = SimpleNamespace(id=gid)
                    m = SimpleNamespace(id=uid, bot=False)
                    cog._track_voice_time(
                        {"type": "voice_join", "actor_id": uid,
                         "values": {}}, g, m)
                    clock.advance(secs)
                    cog._track_voice_time(
                        {"type": "voice_leave", "actor_id": uid,
                         "values": {}}, g, m)
                    await cog._flush_voice_persistence(gid, uid)
        run(scenario())
        self.assertEqual(db.total(GUILD_ID, ACTOR_ID), (3600, 0))
        self.assertEqual(db.total(GUILD2_ID, ACTOR_ID), (600, 0))
        self.assertEqual(db.total(GUILD_ID, OTHER_ID), (120, 0))
        self.assertEqual(db.total(GUILD2_ID, OTHER_ID), (0, 0))


# ---------------------------------------------------------------------------
# DB layer: PK registration, translator MERGE, accessor SQL
# ---------------------------------------------------------------------------

class TestDatabaseLayer(unittest.TestCase):
    def test_pk_registered(self):
        self.assertEqual(TABLE_PRIMARY_KEYS["flow_voice_day_totals"],
                         ["guild_id", "user_id", "day"])

    def test_on_conflict_translates_to_merge(self):
        db = Database.__new__(Database)
        sql = (
            "INSERT INTO flow_voice_day_totals "
            "(guild_id, user_id, day, voice_seconds, stream_seconds) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id, day) DO UPDATE SET "
            "voice_seconds = flow_voice_day_totals.voice_seconds "
            "+ excluded.voice_seconds, "
            "stream_seconds = flow_voice_day_totals.stream_seconds "
            "+ excluded.stream_seconds"
        )
        translated = db._translate_query(sql)
        self.assertIn("MERGE INTO flow_voice_day_totals", translated)
        self.assertIn("t.guild_id = s.guild_id", translated)
        self.assertIn("t.user_id = s.user_id", translated)
        self.assertIn("t.day = s.day", translated)
        self.assertIn("s.voice_seconds", translated)
        self.assertNotIn("excluded.", translated)

    def test_accessors_emit_expected_sql_and_params(self):
        db = Database.__new__(Database)
        calls = []

        async def fake_execute(sql, *args):
            calls.append(("execute", sql, args))
            return SimpleNamespace(rowcount=1)

        async def fake_fetchone(sql, *args):
            calls.append(("fetchone", sql, args))
            return {"voice_seconds": 3660, "stream_seconds": 900}

        db.execute = fake_execute
        db.fetchone = fake_fetchone

        async def scenario():
            await db.add_flow_voice_seconds(
                GUILD_ID, ACTOR_ID, "2026-12-15", 90, 30)
            await db.add_flow_voice_seconds(
                GUILD_ID, ACTOR_ID, "2026-12-15", 0, 0)  # no-op, no SQL
            total = await db.sum_flow_voice_seconds(GUILD_ID, ACTOR_ID)
            return total
        total = run(scenario())
        self.assertEqual(total, (3660, 900))
        executes = [c for c in calls if c[0] == "execute"]
        self.assertEqual(len(executes), 1)
        self.assertIn("ON CONFLICT (guild_id, user_id, day)", executes[0][1])
        self.assertEqual(executes[0][2],
                         (GUILD_ID, ACTOR_ID, "2026-12-15", 90, 30))
        fetches = [c for c in calls if c[0] == "fetchone"]
        self.assertEqual(len(fetches), 1)
        self.assertIn("SUM(voice_seconds)", fetches[0][1])
        self.assertIn("WHERE guild_id = ? AND user_id = ?", fetches[0][1])


# ---------------------------------------------------------------------------
# UTC day bucket (v1 documented boundary)
# ---------------------------------------------------------------------------

class TestUtcDayBucket(unittest.TestCase):
    def test_bucket_is_utc_close_day(self):
        plus3 = timezone(timedelta(hours=3))
        moment = datetime(2026, 12, 15, 1, 30, tzinfo=plus3)
        self.assertEqual(_voice_persist_day(moment), "2026-12-14")
        naive = datetime(2026, 12, 15, 23, 59)  # naive read as UTC
        self.assertEqual(_voice_persist_day(naive), "2026-12-15")


if __name__ == "__main__":
    unittest.main()
