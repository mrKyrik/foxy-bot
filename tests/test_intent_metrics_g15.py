"""GAP-G15-P0 (AI Phase 0) intent-gap measurement pin tests.

Privacy contract: only normalized first tokens / catalog command
names are stored. Raw message remainders, argument values, mentions,
URLs and long digit runs must never reach the counters table.
"""

import asyncio
import os
import sys
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core import intent_metrics as im
from core.database import INTENT_METRIC_KINDS, TABLE_PRIMARY_KEYS
from tests.test_db_execute_rowcount_contract import make_sqlite_database

SECRET_PHRASE = "gizli-sifre-token"
SECRET_ARG = "cok-gizli-arguman-degeri"
SECRET_ID = "123456789012345678"


def run(coro):
    return asyncio.run(coro)


def _sqlite_db_with_counters():
    db, raw = make_sqlite_database()
    raw.execute(
        "CREATE TABLE intent_metric_counters ("
        "metric_kind TEXT NOT NULL, metric_key TEXT NOT NULL, "
        "metric_count INTEGER NOT NULL DEFAULT 0, "
        "first_seen_at TEXT, last_seen_at TEXT, "
        "PRIMARY KEY (metric_kind, metric_key))"
    )
    raw.commit()
    return db, raw


# ---------------------------------------------------------------------------
# Pure normalization
# ---------------------------------------------------------------------------


def test_normalize_takes_first_token_only():
    assert im.normalize_intent_token("Bilet! cok uzun gizli cumle") == "bilet"
    assert im.normalize_intent_token("ping") == "ping"
    assert im.normalize_intent_token("") is None
    assert im.normalize_intent_token(None) is None
    assert im.normalize_intent_token("!!!") is None


def test_normalize_masks_sensitive_shapes():
    assert im.normalize_intent_token("<@123456789> selam") == "mention"
    assert im.normalize_intent_token("kullanici@ornek.com") == "mention"
    assert im.normalize_intent_token("https://ornek.com/gizli") == "url"
    assert im.normalize_intent_token(SECRET_ID) == "id"
    assert im.normalize_intent_token(f"ticket{SECRET_ID}") == "ticket#"
    assert im.normalize_intent_token("a" * 200) == "a" * 48


def test_extract_unknown_token_never_leaks_remainder():
    ctx = SimpleNamespace(
        invoked_with=None,
        prefix="f.",
        message=SimpleNamespace(content=f"f.bilinmeyen {SECRET_PHRASE} {SECRET_ARG}"),
    )
    key = im.extract_unknown_token(ctx)
    assert key == "bilinmeyen"
    assert SECRET_PHRASE not in key and SECRET_ARG not in key


def test_extract_prefers_invoked_with():
    ctx = SimpleNamespace(invoked_with="PnIg", prefix="f.", message=None)
    assert im.extract_unknown_token(ctx) == "pnig"


def test_invalid_argument_key_excludes_values():
    key = im.invalid_argument_key("warn member reason", "missing_argument")
    assert key == "warn member reason:missing_argument"
    assert im.invalid_argument_key("warn", "unexpected") is None


def test_help_keys():
    assert im.help_hit_key(None) == "bot_help"
    assert im.help_hit_key("log set") == "log set"
    assert im.normalize_help_query(f"yokboyle {SECRET_PHRASE}") == "yokboyle"


# ---------------------------------------------------------------------------
# DB layer (real sqlite-backed Database)
# ---------------------------------------------------------------------------


def test_pk_registry_and_kind_allowlist():
    assert TABLE_PRIMARY_KEYS["intent_metric_counters"] == [
        "metric_kind",
        "metric_key",
    ]
    assert INTENT_METRIC_KINDS == im.METRIC_KINDS


def test_record_and_summary_counts():
    db, raw = _sqlite_db_with_counters()

    async def scenario():
        assert await db.record_intent_metric("unknown_command", "pnig") is True
        assert await db.record_intent_metric("unknown_command", "pnig") is True
        assert await db.record_intent_metric("help_miss", "yok") is True
        assert await db.record_intent_metric("bogus_kind", "pnig") is False
        assert await db.record_intent_metric("unknown_command", "") is False
        return await db.get_intent_metric_summary(limit_per_kind=20)

    summary = run(scenario())
    assert summary["unknown_command"] == [("pnig", 2)]
    assert summary["help_miss"] == [("yok", 1)]
    rows = raw.execute(
        "SELECT metric_kind, metric_key, metric_count FROM intent_metric_counters"
    ).fetchall()
    assert ("unknown_command", "pnig", 2) in rows


def test_privacy_no_raw_text_reaches_db():
    """End-to-end: normalize -> record; secrets must not appear in any cell."""
    db, raw = _sqlite_db_with_counters()
    bot = SimpleNamespace(db=db)
    ctx = SimpleNamespace(
        invoked_with=None,
        prefix="f.",
        message=SimpleNamespace(
            content=f"f.{SECRET_PHRASE} {SECRET_ARG} {SECRET_ID} user@ornek.com"
        ),
    )

    async def scenario():
        key = im.extract_unknown_token(ctx)
        # First token is the command-token bucket; mask risky shapes too.
        await im.record_intent_metric(bot, im.KIND_UNKNOWN_COMMAND, key)
        await im.record_intent_metric(
            bot,
            im.KIND_INVALID_ARGUMENT,
            im.invalid_argument_key("kayit", "bad_argument"),
        )
        mention_key = im.normalize_intent_token(f"{SECRET_ID} {SECRET_ARG}")
        await im.record_intent_metric(bot, im.KIND_HELP_MISS, mention_key)

    run(scenario())
    cells = [
        str(v)
        for row in raw.execute("SELECT * FROM intent_metric_counters").fetchall()
        for v in row
    ]
    joined = " ".join(cells)
    assert SECRET_ARG not in joined
    assert SECRET_ID not in joined
    assert "ornek.com" not in joined
    assert "cok-gizli" not in joined
    # The remainder after the first token was never stored.
    assert im.normalize_intent_token(ctx.message.content[2:]) == SECRET_PHRASE


def test_record_helper_inert_without_db_accessor():
    bot = SimpleNamespace(db=SimpleNamespace())
    assert run(im.record_intent_metric(bot, "unknown_command", "pnig")) is False
    bot_none = SimpleNamespace(db=None)
    assert run(im.record_intent_metric(bot_none, "unknown_command", "pnig")) is False


def test_record_helper_swallows_db_failure():
    class BoomDB:
        async def record_intent_metric(self, kind, key):
            raise RuntimeError("connection lost")

    bot = SimpleNamespace(db=BoomDB())
    assert run(im.record_intent_metric(bot, "unknown_command", "pnig")) is False


def test_summary_limit_and_ordering():
    db, raw = _sqlite_db_with_counters()

    async def scenario():
        for i in range(25):
            await db.record_intent_metric("unknown_command", f"tok{i:02d}")
        await db.record_intent_metric("unknown_command", "tok24")
        return await db.get_intent_metric_summary(limit_per_kind=20)

    summary = run(scenario())
    bucket = summary["unknown_command"]
    assert len(bucket) == 20
    assert bucket[0] == ("tok24", 2)
