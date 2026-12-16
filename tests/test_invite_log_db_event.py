"""invite_create / invite_delete must each write exactly one correctly-typed
db_event_logs row via Database.log_db_event.

Regression test for the arity bug (persona P32, F4): the handlers passed 7
positional arguments to the 6-parameter bound method (guild_id, event_type,
setting_key, user_id, details, channel_id=None), so every call raised
TypeError before the body ran and no row ever reached the panel DB; the
delete handler was also mislabelled as a create.

The fake DB mirrors the REAL Database.log_db_event signature, so passing an
extra positional arg raises TypeError here exactly as in production
(discord.py swallows listener exceptions, hence the silent data loss).

Also includes an AST arity audit over every log_db_event caller in the repo
(the same mismatch class existed at moderation.py warn_remove).
"""
import ast
import asyncio
import pathlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

from Events.invites import InviteEvents

GUILD_ID = 777
INVITER_ID = 424242
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent


class FakeDB:
    """Records rows using the real log_db_event signature (core/database.py)."""

    def __init__(self):
        self.rows = []

    async def log_db_event(
        self, guild_id, event_type, setting_key, user_id, details, channel_id=None
    ):
        self.rows.append(
            {
                "guild_id": guild_id,
                "event_type": event_type,
                "setting_key": setting_key,
                "user_id": user_id,
                "details": details,
                "channel_id": channel_id,
            }
        )


def _invite(code="abc123"):
    guild = SimpleNamespace(id=GUILD_ID, invites=AsyncMock(return_value=[]))
    return SimpleNamespace(
        guild=guild,
        code=code,
        inviter=SimpleNamespace(id=INVITER_ID),
    )


def _cog(db):
    return InviteEvents(SimpleNamespace(db=db))


def test_invite_create_writes_exactly_one_create_row():
    db = FakeDB()
    asyncio.run(_cog(db).on_invite_create(_invite()))

    assert len(db.rows) == 1
    row = db.rows[0]
    assert row["event_type"] == "invite_create"
    assert row["guild_id"] == GUILD_ID
    assert row["setting_key"] == "invite_create_on"
    assert row["user_id"] == str(INVITER_ID)
    assert "abc123" in row["details"]
    assert row["channel_id"] is None


def test_invite_delete_writes_exactly_one_delete_row():
    db = FakeDB()
    asyncio.run(_cog(db).on_invite_delete(_invite()))

    assert len(db.rows) == 1
    row = db.rows[0]
    # Delete must not be mislabelled as a create.
    assert row["event_type"] == "invite_delete"
    assert row["guild_id"] == GUILD_ID
    assert row["setting_key"] == "invite_create_on"
    assert row["user_id"] == str(INVITER_ID)
    assert "abc123" in row["details"]
    assert "Silindi" in row["details"]
    assert row["channel_id"] is None


def test_all_log_db_event_callers_match_real_signature():
    """AST audit: no caller may pass more positional args than the bound
    Database.log_db_event accepts (6, incl. optional channel_id), and every
    keyword must name a real parameter."""
    sig_tree = ast.parse((PROJECT_ROOT / "core" / "database.py").read_text(encoding="utf-8"))
    params = None
    for node in ast.walk(sig_tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "log_db_event":
            params = [a.arg for a in node.args.args]
            break
    assert params == [
        "self", "guild_id", "event_type", "setting_key", "user_id", "details", "channel_id",
    ], params
    max_positional = len(params) - 1  # exclude self

    offenders = []
    for path in sorted(PROJECT_ROOT.rglob("*.py")):
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        if rel.startswith(".worktrees/") or rel.startswith("tests/"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "log_db_event"
            ):
                continue
            if len(node.args) > max_positional:
                offenders.append(f"{rel}:{node.lineno} passes {len(node.args)} positional args (max {max_positional})")
            for kw in node.keywords:
                if kw.arg is not None and kw.arg not in params:
                    offenders.append(f"{rel}:{node.lineno} passes unknown kwarg {kw.arg!r}")

    assert offenders == [], "\n" + "\n".join(offenders)
