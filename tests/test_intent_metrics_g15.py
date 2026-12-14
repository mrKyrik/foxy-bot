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


# ---------------------------------------------------------------------------
# Wiring: main error/help flows + owner summary (fake ctx, sqlite DB)
# ---------------------------------------------------------------------------

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import main  # noqa: E402
from Commands.owner import Owner  # noqa: E402


async def _ping_cb(ctx):
    """Ping command callback for wiring tests."""


def _wiring_ctx(db, *, content="f.pnig gizli"):
    sent = []

    async def _send(*args, **kwargs):
        sent.append((args, kwargs))
        return SimpleNamespace(id=1)

    bot = SimpleNamespace(db=db, all_commands={})
    ping = commands.Command(_ping_cb, name="ping")
    ctx = SimpleNamespace(
        bot=bot,
        prefix="f.",
        clean_prefix="f.",
        command=ping,
        invoked_with="pnig",
        message=SimpleNamespace(content=content),
        author=SimpleNamespace(id=42, mention="<@42>"),
        guild=None,
        send=_send,
        interaction=None,
    )
    ctx.sent = sent
    return ctx


def test_handle_command_error_counts_unknown_without_secret():
    db, raw = _sqlite_db_with_counters()
    ctx = _wiring_ctx(db, content=f"f.pnig {SECRET_PHRASE} {SECRET_ARG}")
    run(main._handle_command_error(ctx, commands.CommandNotFound("pnig")))
    rows = raw.execute(
        "SELECT metric_kind, metric_key FROM intent_metric_counters"
    ).fetchall()
    assert ("unknown_command", "pnig") in rows
    joined = " ".join(str(v) for r in rows for v in r)
    assert SECRET_PHRASE not in joined and SECRET_ARG not in joined


def test_handle_command_error_counts_invalid_argument_only():
    db, raw = _sqlite_db_with_counters()
    ctx = _wiring_ctx(db)
    run(main._handle_command_error(ctx, commands.BadArgument(SECRET_ARG)))
    rows = raw.execute(
        "SELECT metric_kind, metric_key FROM intent_metric_counters"
    ).fetchall()
    assert ("invalid_argument", "ping:bad_argument") in rows
    assert SECRET_ARG not in " ".join(str(v) for r in rows for v in r)


def test_help_miss_and_hit_counted():
    db, raw = _sqlite_db_with_counters()
    ctx = _wiring_ctx(db)
    help_cmd = main.MyHelp()
    help_cmd.context = ctx

    async def scenario():
        text = await help_cmd.command_not_found(f"yokboyle {SECRET_PHRASE}")
        assert text  # localized not-found rendering unchanged
        ping = commands.Command(_ping_cb, name="ping")

        class _Dest:
            async def send(self, content=None, **kwargs):
                return SimpleNamespace(id=2)

        help_cmd.get_destination = lambda: _Dest()
        await help_cmd.send_command_help(ping)

    run(scenario())
    rows = raw.execute(
        "SELECT metric_kind, metric_key FROM intent_metric_counters"
    ).fetchall()
    assert ("help_miss", "yokboyle") in rows
    assert ("help_hit", "ping") in rows
    joined = " ".join(str(v) for r in rows for v in r)
    assert SECRET_PHRASE not in joined


def test_owner_summary_rejects_non_owner_and_renders_for_owner():
    db, raw = _sqlite_db_with_counters()
    run(db.record_intent_metric("unknown_command", "pnig"))

    async def scenario():
        bot = SimpleNamespace(db=db, is_owner=None)

        async def _not_owner(user):
            return False

        bot.is_owner = _not_owner
        cog = Owner(bot)
        stranger_ctx = _wiring_ctx(db)
        stranger_ctx.author = SimpleNamespace(id=999, mention="<@999>")
        try:
            allowed = await cog.cog_check(stranger_ctx)
        except commands.NotOwner:
            allowed = False
        assert allowed is False

        async def _is_owner(user):
            return True

        bot.is_owner = _is_owner
        assert await cog.cog_check(stranger_ctx) is True

        owner_ctx = _wiring_ctx(db)
        owner_ctx.defer = __import__("unittest.mock", fromlist=["AsyncMock"]).AsyncMock()
        await cog.intent_summary.callback(cog, owner_ctx)
        assert owner_ctx.sent, "summary embed must be sent to the owner"
        _args, kwargs = owner_ctx.sent[-1]
        embed = kwargs.get("embed")
        assert embed is not None
        field_text = "\n".join(
            f"{f.name} {f.value}" for f in embed.fields
        )
        assert "pnig" in field_text and "×1" in field_text

    run(scenario())


def test_locale_keys_x4_alphabetical():
    import json

    expected_owner = {
        "body_empty",
        "label_help_hit",
        "label_help_miss",
        "label_invalid_argument",
        "label_unknown_command",
        "line_value",
        "title",
    }
    for loc in ("tr", "en", "de", "fr"):
        data = json.loads(
            open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8").read()
        )
        block = data["owner"]["intent_summary"]
        assert set(block) == expected_owner, loc
        assert list(block) == sorted(block), loc
        assert data["cmd"]["intent-summary"]["help"], loc
        assert list(data["cmd"]) == sorted(data["cmd"]), loc
        assert list(data["owner"]) == sorted(data["owner"]), loc

