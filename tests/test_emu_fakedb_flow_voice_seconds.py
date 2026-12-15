"""FLOW12-EMUFAKEDB pins: emu FakeDB flow voice-seconds mirror.

The emu harness (docs/night-shift/ux-sim/fixtures.py FakeDB) lacked
``add_flow_voice_seconds`` / ``sum_flow_voice_seconds``: both fell
through ``__getattr__`` to the silent ``_noop``, so the cog flush
marked seconds flushed, the DB-sum read 0, and minutes reset (SC4
live voice-time never fired in emu). The raw ON CONFLICT upsert via
``execute`` also vanished (lazy table without the composite unique
index, error recorded but rowcount 0).

These pins prove the mirror matches core/database.py semantics:
clamped additive upsert keyed by (guild_id, user_id, day) with the
day string credited whole, 0/0 writes nothing, all-days sum returns
a (voice, stream) tuple, (0, 0) when the pair has no rows.
"""

import asyncio
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UXSIM_DIR = os.path.join(PROJECT_ROOT, "docs", "night-shift", "ux-sim")
for _p in (PROJECT_ROOT, UXSIM_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import fixtures as fx  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD = "3001"
USER = "1003"
DAY1 = "2026-12-15"
DAY2 = "2026-12-16"


def test_methods_are_real_not_getattr_noop():
    assert "add_flow_voice_seconds" in fx.FakeDB.__dict__
    assert "sum_flow_voice_seconds" in fx.FakeDB.__dict__


def test_add_then_sum_roundtrip():
    db = fx.FakeDB()
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (0, 0)
    # Real Database.add returns None.
    assert run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 60, 10)) is None
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (60, 10)
    assert db.errors == []


def test_same_day_accumulates_never_sets():
    db = fx.FakeDB()
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 60, 10))
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 30, 5))
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 0, 7))
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (90, 22)
    rows = run(db.fetchall(
        "SELECT day, voice_seconds, stream_seconds "
        "FROM flow_voice_day_totals WHERE guild_id = ? AND user_id = ?",
        GUILD, USER))
    assert len(rows) == 1
    assert dict(rows[0]) == {
        "day": DAY1, "voice_seconds": 90, "stream_seconds": 22}


def test_cross_day_separation_and_all_days_sum():
    db = fx.FakeDB()
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 60, 10))
    run(db.add_flow_voice_seconds(GUILD, USER, DAY2, 100, 0))
    # Lifetime read sums every day bucket.
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (160, 10)
    # ...while the day rows themselves stay separate (no overwrite).
    rows = run(db.fetchall(
        "SELECT day, voice_seconds, stream_seconds "
        "FROM flow_voice_day_totals WHERE guild_id = ? AND user_id = ? "
        "ORDER BY day", GUILD, USER))
    assert [dict(r) for r in rows] == [
        {"day": DAY1, "voice_seconds": 60, "stream_seconds": 10},
        {"day": DAY2, "voice_seconds": 100, "stream_seconds": 0},
    ]
    # Other pairs are isolated.
    assert run(db.sum_flow_voice_seconds(GUILD, "9999")) == (0, 0)
    assert run(db.sum_flow_voice_seconds("9999", USER)) == (0, 0)


def test_zero_and_negative_credits_write_nothing():
    db = fx.FakeDB()
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 0, 0))
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, None, None))
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, -50, -1))
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (0, 0)
    rows = run(db.fetchall("SELECT * FROM flow_voice_day_totals"))
    assert rows == []
    # Negative side clamps to 0 while the positive side still credits.
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, -50, 12))
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (0, 12)


def test_ids_and_day_are_stringified_verbatim():
    db = fx.FakeDB()
    run(db.add_flow_voice_seconds(3001, 1003, DAY1, 7, 3))
    assert run(db.sum_flow_voice_seconds("3001", "1003")) == (7, 3)
    assert run(db.sum_flow_voice_seconds(3001, 1003)) == (7, 3)


def test_raw_upsert_sql_path_shares_the_same_store():
    # The cog's execute() fallback SQL must not be swallowed either:
    # ON CONFLICT (with the space the product SQL carries) resolves
    # to the composite unique index on the lazily created table.
    from Commands.flows import _FLOW_VOICE_SUM_SQL, _FLOW_VOICE_UPSERT_SQL

    db = fx.FakeDB()
    run(db.execute(_FLOW_VOICE_UPSERT_SQL, GUILD, USER, DAY1, 60, 10))
    run(db.execute(_FLOW_VOICE_UPSERT_SQL, GUILD, USER, DAY1, 30, 5))
    run(db.execute(_FLOW_VOICE_UPSERT_SQL, GUILD, USER, DAY2, 100, 0))
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (190, 15)
    row = run(db.fetchone(_FLOW_VOICE_SUM_SQL, GUILD, USER))
    assert dict(row) == {"voice_seconds": 190, "stream_seconds": 15}
    assert db.errors == []


def test_sum_before_any_add_then_add():
    db = fx.FakeDB()
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (0, 0)
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 42, 2))
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (42, 2)
    assert db.errors == []


def test_reset_clears_voice_totals():
    db = fx.FakeDB()
    run(db.add_flow_voice_seconds(GUILD, USER, DAY1, 60, 10))
    db.reset()
    assert run(db.sum_flow_voice_seconds(GUILD, USER)) == (0, 0)
