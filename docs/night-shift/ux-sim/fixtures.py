"""Sahte Discord fixture'lari (UX-SIM1 snapshot ureteci).

Gercek Discord baglantisi YOK: bu nesneler yalniz botun kendi render
yollarina (embed/view/link kuran fonksiyonlara) girdi saglar; gorunur
metinler her zaman gercek koddan render edilir. Sunucu geneldir:
kanallar #genel / #duyurular / #mod-log, roller Kurucu / Moderator /
Uye, ornek bot kullanici adi "Kumiho".
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

GUILD_ID = 3001
GUILD_NAME = "Example Community"

BOT_USER_NAME = "Kumiho"  # ornek bot kullanici adi (fixture)

KURUCU_ID = 1001
MOD_ID = 1002
UYE_ID = 1003
UYE2_ID = 1004
BOT_MEMBER_ID = 1009

MODERATOR_ROLE_ID = 4002
# Root keys only: core/checks.py _permission_key resolves every
# subcommand to its root, so panel rows are keyed by the root name.
MODERATOR_SPECIAL_ROLE_COMMANDS = ("modpanel", "purge", "warn", "kayit", "modlogs")

# FIX-R6-HC (H8): fixture-completeness seed ids/names. The example guild
# carries one real category (with channels under it) and one seeded open
# ticket channel; hidden/forum channels exist only on explicit opt-in.
CATEGORY_ID = 2101
CATEGORY_NAME = "topluluk"
TICKET_CHANNEL_ID = 2004
TICKET_CHANNEL_NAME = "ticketler"
HIDDEN_CHANNEL_ID = 2005
HIDDEN_CHANNEL_NAME = "gizli-salon"
FORUM_CHANNEL_ID = 2006
FORUM_CHANNEL_NAME = "forum"
EXAMPLE_TICKET_ID = "001-alex"
# AutoMod root granted only when a scenario explicitly asks for it
# (engine automod_grant flag); never part of the default seed above.
MODERATOR_AUTOMOD_COMMAND = "automod"

# FIX-R7-HF (H-R7-2/H-R7-5): opt-in persona seeds. The Etkinlik role
# (4006) gets the giveaway root only when a scenario passes the
# engine giveaway_grant flag; the suggestion board channel (2001,
# #genel) is seeded only under the suggest_channel flag. Both stay
# off by default so ungranted-denial pins keep their meaning.
EVENT_ROLE_ID = 4006
EVENT_ROLE_COMMAND = "giveaway"
SUGGEST_CHANNEL_ID = 2001

# EMU-HB2: seeded open poll + starboard example (P1 fixture legs). The
# poll record lives in the polls JSON store (see engine seed); these
# constants are the shared ids the engine renders into STATE with.
EXAMPLE_POLL_MESSAGE_ID = 99100
EXAMPLE_POLL_CHANNEL_ID = 2001
EXAMPLE_POLL_AUTHOR_ID = 1002
# Fixed seed instant (2026-12-13T12:00:00Z, the session clock start) so
# the upserted record is byte-stable across runs instead of churned by
# however many ticks the join dispatch consumed.
EXAMPLE_POLL_CREATED_AT = 1797163200.0
EXAMPLE_POLL_QUESTION = "Hafta sonu film gecesi yapalim mi?"
EXAMPLE_POLL_OPTIONS = ("Evet", "Hayir")
STARBOARD_CHANNEL_ID = 2002
STARBOARD_ORIGIN_CHANNEL_ID = 2001
STARBOARD_MESSAGE_ID = 88001
STARBOARD_POST_MESSAGE_ID = 88002
STARBOARD_STAR_COUNT = 5
STARBOARD_EXAMPLE_CONTENT = "Film gecesi cuma 20:00'de, fikirlerinizi bekliyoruz!"


async def _noop(*args, **kwargs):
    return None


class ExecuteResult:
    """Stand-in for ``core.database.ExecuteResult`` (FIX-EMU-A1 contract).

    Real ``Database.execute`` returns this (rowcount captured pre-commit);
    economy code reads ``.rowcount`` at 13 sites. Duck-typed locally so the
    emulator tracks the post-A1 contract without importing the Oracle
    layer (``oracledb``) into the harness.
    """

    __slots__ = ("rowcount",)

    def __init__(self, rowcount=-1):
        try:
            self.rowcount = int(rowcount)
        except (TypeError, ValueError):
            self.rowcount = -1

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"ExecuteResult(rowcount={self.rowcount})"


class FakeRow(dict):
    """Dict row like ``core.database.DBRow``: string + int index access."""

    def __init__(self, columns, values):
        self._values = list(values)
        super().__init__((str(c).lower(), v) for c, v in zip(columns, values))

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(str(key).lower())


def _fake_translate(query, args):
    """SQLite-ify the handful of Oracle-isms product queries may carry."""
    query = re.sub(r"\bSYSTIMESTAMP\b", "CURRENT_TIMESTAMP", query, flags=re.I)
    args = list(args)
    numbered = re.findall(r":(\d+)", query)
    if numbered:
        reordered = [args[int(n) - 1] if int(n) - 1 < len(args) else None
                     for n in numbered]
        query = re.sub(r":\d+", "?", query)
        return query, tuple(reordered)
    return query, tuple(args)


_FAKE_ID_COLS = ("user_id", "guild_id", "id")

# FIX-R2-B1 (R2-01): column defaults for lazily-created tables. Product
# code first-touches rows by inserting only the id columns (e.g.
# ``_ensure_economy`` inserts ``(user_id, guild_id)`` and relies on the
# real schema's ``wallet DEFAULT 0``) and then subscripts the row
# unguarded (``eco["wallet"]``). A lazy table built from the INSERT
# column list alone has no such column, so ``SELECT *`` raises
# KeyError. The registry mirrors the real-schema defaults (economy /
# inventory shape per ``tests/test_db_execute_rowcount_contract.py``
# SCHEMA) plus presence-only columns the product subscripts on
# first-touch rows (value ``None`` -> plain column, reads as NULL and
# the product's ``or 0`` guards apply). Audited against the persona
# flows: economy (+cooldown/extras reads), ticket_settings,
# inventory, command_permissions, levels.
_FAKE_COLUMN_DEFAULTS = {
    "economy": {
        "wallet": "0",
        "bank": "0",
        "padlock_active": "0",
        "daily_cooldown": None,
        "work_cooldown": None,
        "fish_cooldown": None,
        "hunt_cooldown": None,
        "mine_cooldown": None,
        "rob_cooldown": None,
    },
    "economy_extras": {
        "last_message_time": None,
        "custom_title_text": None,
        "married_to": None,
        "farm_crop": None,
        "farm_time": "0",
        "farm_watered": "0",
    },
    "ticket_settings": {
        "ticket_counter": "0",
        "category_id": None,
        "log_channel_id": None,
        "support_role_id": None,
        "support_user_ids": None,
        "admin_role_id": None,
        "panel_title": None,
        "panel_desc": None,
        "panel_channel_id": None,
    },
    "inventory": {"quantity": "0"},
    "command_permissions": {"is_enabled": "1", "allowed_roles": "'[]'"},
    "levels": {
        "xp": "0",
        "level": "0",
        "message_count": "0",
        "voice_time": "0",
    },
    # GAPFIX-1: join-gate / anti-nuke / voice-role settings tables.
    # The status-first flow (SELECT * before any INSERT) lazily creates
    # these tables; without the full column registry the follow-up
    # INSERT OR REPLACE exhausts the one-column-per-retry budget and
    # the write silently vanishes (stale-status root cause on emu).
    # Defaults mirror the real DDL in core/database.py.
    "join_gate_settings": {
        "enabled": "0",
        "min_account_age_days": "0",
        "block_default_avatar": "0",
        "name_patterns": None,
        "action": "'hold'",
        "spike_enabled": "0",
        "spike_threshold": "5",
        "spike_window_seconds": "60",
        "spike_pause_seconds": "300",
        "hold_role_id": None,
        "paused_until_epoch": "0",
        "verify_enabled": "0",
        "verify_channel_id": None,
        "verified_role_id": None,
        "verify_hold_seconds": "86400",
        "verify_remind_seconds": "3600",
        "updated_at": None,
    },
    "anti_nuke_settings": {
        "enabled": "1",
        "mode": "'stop_actions'",
        "window_seconds": "60",
        "ban_threshold": "5",
        "kick_threshold": "5",
        "role_threshold": "10",
        "channel_delete_threshold": "3",
        "locked": "0",
        "locked_at_epoch": "0",
        "locked_by": None,
        "strip_role_id": None,
        "updated_at": None,
    },
    "voice_role_settings": {
        "enabled": "1",
        "updated_at": None,
    },
    "voice_roles": {
        "updated_at": None,
    },
    # FLOW12-EMUFakedb: flow_voice_day_totals defaults mirror the real
    # DDL (core/database.py _ensure_flow_tables: voice/stream NUMBER
    # DEFAULT 0 NOT NULL, PK (guild_id, user_id, day)).
    "flow_voice_day_totals": {
        "voice_seconds": "0",
        "stream_seconds": "0",
    },
}


# FIX-R4-H (F1/F2a): first-touch column definitions the product code
# presupposes but never writes. ``warn()`` inserts only
# ``(guild_id, user_id, mod_id, reason)`` (moderation.py:1065-1071) and
# then reads the generated identity back (``SELECT warn_id ...``,
# ``:1075-1091``), deletes by it on undo/clearwarn (``:1110-1112``,
# ``:1285``) and prints ``#<warn_id>`` + ``timestamp[:10]`` unguarded
# (``:1158-1159``). The real Oracle DDL is external to this repo (no
# ``CREATE TABLE warns`` anywhere in-tree), so the presupposition
# evidence is product-code consistency: every warn path assumes a
# DB-generated ``warn_id`` and a DB-defaulted ``timestamp``. These defs
# apply ONLY at first-touch table creation: a column ALTER-added later
# can never become a PRIMARY KEY, so the "no such column" retry must
# not introduce them (see ``_add_column``).
_FAKE_FIRST_TOUCH_DEFS = {
    "warns": {
        "warn_id": '"warn_id" INTEGER PRIMARY KEY AUTOINCREMENT',
        "timestamp": '"timestamp" DEFAULT CURRENT_TIMESTAMP',
    },
    # FIX-R6-HA (H3): suggestions.py inserts (guild_id, author_id, text,
    # status, reason) and reads suggestion_id back (suggestions.py:
    # 397-404) to print "Suggestion #<id>"; without a generated column
    # the lazy schema ALTER-adds a plain nullable suggestion_id and the
    # card renders "#None". Same first-touch-only treatment as warns.
    "suggestions": {
        "suggestion_id": '"suggestion_id" INTEGER PRIMARY KEY AUTOINCREMENT',
    },
}
# Columns the retry path must never ALTER in (generated at creation).
_FAKE_FIRST_TOUCH_ONLY = {
    table: frozenset(cols) for table, cols in _FAKE_FIRST_TOUCH_DEFS.items()
}


def _fake_col_def(table, col):
    """Column definition for a lazy schema, with registry DEFAULT if any.

    Registry value ``None`` means presence-only (plain column); a column
    absent from the registry renders the same way.
    """
    defaults = _FAKE_COLUMN_DEFAULTS.get(str(table).lower(), {})
    default = defaults.get(str(col).lower())
    if default is not None:
        return f'"{col}" DEFAULT {default}'
    return f'"{col}"'


def _fake_insert_parts(query):
    m = re.search(r"INSERT\s+(OR\s+(IGNORE|REPLACE)\s+)?INTO\s+(\w+)\s*\(([^)]+)\)",
                  query, re.I)
    if not m:
        return None
    cols = [c.strip().strip('"') for c in m.group(4).split(",")]
    return (m.group(3), cols, (m.group(1) or "").strip().upper())


def _fake_id_cols(cols):
    ids = [c for c in cols if c.endswith("_id") or c == "id"]
    return ids or cols[:1]


def _fake_select_cols(query):
    cols = []
    m = re.search(r"SELECT\s+(.*?)\s+FROM\s", query, re.I | re.S)
    if m:
        for tok in m.group(1).split(","):
            tok = tok.strip()
            alias = re.search(r"\bAS\s+(\w+)\s*$", tok, re.I)
            if alias:
                cols.append(alias.group(1))
            elif re.fullmatch(r"[\w.]+", tok):
                cols.append(tok.split(".")[-1])
    for name in re.findall(r'"?(\w+)"?\s*(?:=|>|<|\bIN\b|\bLIKE\b|\bIS\b)',
                           query.replace('"', " "), re.I):
        if name.upper() not in ("SELECT", "WHERE", "AND", "OR", "CASE", "WHEN"):
            cols.append(name.split(".")[-1])
    return list(dict.fromkeys(cols))


class FakeDB:
    """Stateful in-memory stand-in for ``core.database.Database``.

    Backed by a real in-memory sqlite3 database, tables created lazily
    from the queries product code actually runs (INSERT column lists,
    SELECT identifiers, ``no such column`` retries). This makes the
    FIX-EMU-A1 contract real in the emulator:

    - ``execute`` returns an ``ExecuteResult`` carrying ``rowcount``
      (economy's conditional-update branches read it);
    - ``INSERT OR IGNORE`` + ``fetchone`` roundtrips (rank profile:
      EMU-11) actually roundtrip;
    - ``INSERT OR REPLACE`` / ``ON CONFLICT`` upserts work via the
      id-column uniqueness heuristic below.

    Locale dicts (``users``/``guilds``) stay separate storage, but the
    user dict is kept coherent with the SQL surface (FIX-R6-HA H4):
    ``get_user_locale`` returns ``None`` when unset (the real-DB
    contract) and a SQL ``DELETE FROM user_preferences`` drops the
    dict entry too, so the i18n reset path sticks in emu. ``reset()``
    clears only SQL tables (engine calls it per session so sessions
    stay isolated universes). Unrecoverable SQL errors are recorded in
    ``errors`` instead of raising, preserving the old silent surface
    without hiding the failure from state inspection.
    """

    def __init__(self, locale="tr"):
        self.locale = locale
        self.users = {}
        self.guilds = {}
        self.errors = []
        # Flow store (FLOW-NIGHT-1): dict-backed mirror of the real
        # Database flow surface so rule lifecycle is auditable in emu.
        self.flow_rules = {}
        self.flow_executions = []
        # (FLOW-UX-PERSONA2) Phase-2 reward ledger mirror: without
        # sum/claim the cog fails closed with reward_cap_unknown and
        # grant_xp/grant_coins are unobservable in the emulator.
        self.flow_reward_ledger = []
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)

    # -- locale surface -----------------------------------------------------
    async def get_user_locale(self, user_id):
        # FIX-R6-HA (H4): mirror core.database.Database.get_user_locale —
        # None when unset, never a synthesized (self.locale, "explicit")
        # fallback (that fallback resurrected deleted preferences).
        return self.users.get(str(user_id))

    async def delete_user_locale(self, user_id):
        """Drop a user preference from both the dict and the SQL table."""
        self.users.pop(str(user_id), None)
        await self.execute(
            "DELETE FROM user_preferences WHERE user_id = ?", str(user_id))

    async def get_guild_locale(self, guild_id):
        if str(guild_id) in self.guilds:
            return self.guilds[str(guild_id)]
        return self.locale

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.users[str(user_id)] = (locale, source)

    async def set_guild_locale(self, guild_id, locale):
        self.guilds[str(guild_id)] = locale

    # -- flow surface (dict-backed; mirrors core.database.Database) -------
    async def get_flow_rules(self, guild_id, states=None):
        rows = [r for r in self.flow_rules.values()
                if str(r.get("guild_id")) == str(guild_id)]
        if states:
            rows = [r for r in rows if r.get("state") in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        row = self.flow_rules.get(str(rule_id))
        return dict(row) if row and str(row.get("guild_id")) == str(guild_id) else None

    async def get_flow_rule_by_name(self, guild_id, name):
        for row in self.flow_rules.values():
            if str(row.get("guild_id")) == str(guild_id) and row.get("name") == name:
                return dict(row)
        return None

    async def create_flow_rule(self, guild_id, record):
        row = dict(record)
        row["guild_id"] = str(guild_id)
        self.flow_rules[str(row["id"])] = row

    async def update_flow_rule(self, guild_id, rule_id, record):
        row = dict(record)
        row["guild_id"] = str(guild_id)
        self.flow_rules[str(rule_id)] = row

    async def delete_flow_rule(self, guild_id, rule_id):
        row = self.flow_rules.get(str(rule_id))
        if row and str(row.get("guild_id")) == str(guild_id):
            del self.flow_rules[str(rule_id)]
            return True
        return False

    async def count_flow_rules(self, guild_id, states=None):
        return len(await self.get_flow_rules(guild_id, states=states))

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(
            1 for a in self.flow_executions
            if str(a.get("guild_id")) == str(guild_id)
            and str(a.get("rule_id")) == str(rule_id)
            and str(a.get("rule_version")) == str(version)
            and a.get("outcome") == "dry_run")

    async def count_flow_executions_today(self, guild_id):
        return sum(1 for a in self.flow_executions
                   if str(a.get("guild_id")) == str(guild_id))

    async def record_flow_execution(self, guild_id, row):
        stored = dict(row)
        stored["guild_id"] = str(guild_id)
        # Mirror the production table default: audit rows carry a
        # created_at, which `f.akıs istatistik` renders as the last
        # fire time (without the stamp the emu showed "never" forever).
        stored.setdefault(
            "created_at", datetime.now(timezone.utc).isoformat())
        self.flow_executions.append(stored)

    # -- Phase-2 reward ledger (mirrors Database flow reward surface) --
    async def claim_flow_reward(self, guild_id, row):
        """Check-then-insert claim; False when already claimed."""
        if await self.flow_reward_exists(
                guild_id, row.get("rule_id"), row.get("trace_id"),
                row.get("reward_kind"), row.get("target_member_id")):
            return False
        stored = dict(row)
        stored["guild_id"] = str(guild_id)
        stored.setdefault(
            "created_at", datetime.now(timezone.utc).isoformat())
        self.flow_reward_ledger.append(stored)
        return True

    async def flow_reward_exists(
            self, guild_id, rule_id, trace_id, reward_kind,
            target_member_id):
        if not trace_id:
            return False
        return any(
            str(r.get("guild_id")) == str(guild_id)
            and str(r.get("rule_id") or "") == str(rule_id or "")
            and str(r.get("trace_id") or "") == str(trace_id)
            and str(r.get("reward_kind")) == str(reward_kind)
            and str(r.get("target_member_id") or "")
            == str(target_member_id or "")
            for r in self.flow_reward_ledger)

    async def sum_flow_rewards(
            self, guild_id, reward_kind, target_member_id=None, days=1):
        """Total granted in the trailing ``days`` window (all rows
        here are stamped now, so the window only bites on aged rows)."""
        try:
            window = timedelta(days=max(0, int(days)))
        except (TypeError, ValueError):
            window = timedelta(days=1)
        cutoff = datetime.now(timezone.utc) - window
        total = 0
        for r in self.flow_reward_ledger:
            if str(r.get("guild_id")) != str(guild_id):
                continue
            if str(r.get("reward_kind")) != str(reward_kind):
                continue
            if target_member_id and \
                    str(r.get("target_member_id") or "") \
                    != str(target_member_id):
                continue
            stamp = r.get("created_at")
            if isinstance(stamp, str):
                try:
                    if datetime.fromisoformat(stamp) < cutoff:
                        continue
                except ValueError:
                    pass
            try:
                total += int(r.get("amount_value") or 0)
            except (TypeError, ValueError):
                continue
        return total

    # -- Flow voice-time persistence (mirrors Database flow_voice_day_totals)
    async def add_flow_voice_seconds(self, guild_id, user_id, day,
                                     voice_seconds, stream_seconds) -> None:
        """Additively credit flushed voice/stream seconds for one day.

        Faithful mirror of ``core.database.Database.add_flow_voice_seconds``:
        seconds are clamped via ``max(0, int(x or 0))``, a 0/0 credit
        writes nothing, ids/day are stringified verbatim (``day`` is the
        caller's UTC close day ``YYYY-MM-DD`` bucket, never re-parsed),
        and the credit increments the ``(guild_id, user_id, day)`` row
        via the same ON CONFLICT upsert SQL the real method issues.
        Without this the ``__getattr__`` ``_noop`` answered the cog's
        flush as a silent success: seconds were marked flushed, the
        DB-sum read 0, and minutes reset (SC4 live voice-time never
        fired in emu).
        """
        voice_seconds = max(0, int(voice_seconds or 0))
        stream_seconds = max(0, int(stream_seconds or 0))
        if not voice_seconds and not stream_seconds:
            return
        await self.execute(
            "INSERT INTO flow_voice_day_totals "
            "(guild_id, user_id, day, voice_seconds, stream_seconds) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id, day) DO UPDATE SET "
            "voice_seconds = flow_voice_day_totals.voice_seconds "
            "+ excluded.voice_seconds, "
            "stream_seconds = flow_voice_day_totals.stream_seconds "
            "+ excluded.stream_seconds",
            str(guild_id), str(user_id), str(day),
            voice_seconds, stream_seconds,
        )

    async def sum_flow_voice_seconds(self, guild_id, user_id):
        """All-days flushed (voice, stream) seconds for one pair.

        Faithful mirror of ``Database.sum_flow_voice_seconds``: one
        PK-prefix aggregate over the pair's day rows, ``(0, 0)`` when
        the pair has no rows yet, each side clamped to ``>= 0``.
        """
        row = await self.fetchone(
            "SELECT COALESCE(SUM(voice_seconds), 0) AS voice_seconds, "
            "COALESCE(SUM(stream_seconds), 0) AS stream_seconds "
            "FROM flow_voice_day_totals "
            "WHERE guild_id = ? AND user_id = ?",
            str(guild_id), str(user_id),
        )
        if not row:
            return (0, 0)

        def _pick(name, index):
            try:
                value = row[name]
            except (KeyError, IndexError, TypeError):
                try:
                    value = row[index]
                except (IndexError, TypeError):
                    return 0
            try:
                return max(0, int(value or 0))
            except (TypeError, ValueError):
                return 0

        return (_pick("voice_seconds", 0), _pick("stream_seconds", 1))

    async def get_recent_flow_executions(self, guild_id, limit=10, rule_id=None):
        # Mirror of core.database.Database.get_recent_flow_executions:
        # newest first (insertion order reversed; audit rows carry no
        # created_at here), limit clamped to 1..25 with <=0 meaning the
        # default 10. Without this the __getattr__ _noop made
        # `f.akıs son` silently report "no runs" forever in the emu.
        try:
            capped = int(limit)
        except (TypeError, ValueError):
            capped = 0
        if capped <= 0:
            capped = 10
        capped = max(1, min(25, capped))
        rows = [
            dict(a) for a in reversed(self.flow_executions)
            if str(a.get("guild_id")) == str(guild_id)
            and (not rule_id or str(a.get("rule_id")) == str(rule_id))
        ]
        return rows[:capped]

    async def get_flow_rule_counters(self, guild_id, rule_id=None):
        # Mirror of Database.get_flow_rule_counters: one grouped row per
        # (rule_id, outcome, reason_code) with n and last_at, so
        # core.flows.summarize_execution_rows derives the same counters
        # in the emu as in production. Without it `f.akıs istatistik`
        # silently showed zeros over a non-empty audit log.
        grouped = {}
        for a in self.flow_executions:
            if str(a.get("guild_id")) != str(guild_id):
                continue
            if rule_id and str(a.get("rule_id")) != str(rule_id):
                continue
            key = (str(a.get("rule_id") or ""), str(a.get("outcome") or ""),
                   str(a.get("reason_code") or ""))
            entry = grouped.setdefault(key, {
                "rule_id": key[0], "outcome": key[1],
                "reason_code": key[2], "n": 0, "last_at": None,
            })
            entry["n"] += 1
            stamp = a.get("created_at")
            if stamp is not None and (entry["last_at"] is None
                                      or str(stamp) > str(entry["last_at"])):
                entry["last_at"] = stamp
        return list(grouped.values())

    def reset(self):
        """Drop every lazily-created table; locale dicts are kept."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'").fetchall()
            for (name,) in rows:
                self._conn.execute(f'DROP TABLE IF EXISTS "{name}"')
            self._conn.commit()
        self.errors.clear()
        self.flow_rules.clear()
        self.flow_executions.clear()
        self.flow_reward_ledger.clear()

    # -- sqlite plumbing ---------------------------------------------------
    def _create_table(self, table, cols):
        cols = [c for c in cols if re.fullmatch(r"\w+", c or "")]
        if not cols:
            cols = ["_fake_id"]
        # FIX-R2-B1: union in the registry columns for this table so a
        # first-touch INSERT of id columns alone still yields a row
        # carrying the real schema's DEFAULTs on ``SELECT *``.
        registered = _FAKE_COLUMN_DEFAULTS.get(str(table).lower(), {})
        merged = list(dict.fromkeys([*cols, *registered]))
        # FIX-R4-H (F1/F2a): first-touch-only generated columns (warns
        # warn_id PK + timestamp default) join the creation column
        # list here — never via ALTER in _add_column.
        first_touch = _FAKE_FIRST_TOUCH_DEFS.get(str(table).lower(), {})
        merged = list(dict.fromkeys([*merged, *first_touch]))
        defs = ", ".join(
            first_touch.get(str(c).lower()) or _fake_col_def(table, c)
            for c in merged)
        self._conn.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({defs})')

    def _add_column(self, table, col):
        if not re.fullmatch(r"\w+", col or ""):
            return False
        # FIX-R4-H (F1/F2a): first-touch-only generated columns must
        # never be ALTER-added by the "no such column" retry — an
        # ALTER-added warn_id can never become the PRIMARY KEY the
        # product presupposes, and a late timestamp would leave
        # existing rows NULL. _create_table always seeds them, so
        # refusing here only fires for a table that bypassed creation.
        if str(col).lower() in _FAKE_FIRST_TOUCH_ONLY.get(
                str(table).lower(), frozenset()):
            return False
        existing = {r[1] for r in self._conn.execute(
            f'PRAGMA table_info("{table}")').fetchall()}
        if existing and col not in existing:
            self._conn.execute(
                f'ALTER TABLE "{table}" ADD COLUMN {_fake_col_def(table, col)}')
            return True
        return False

    def _main_table(self, query):
        m = (re.search(r"INSERT\s+(?:OR\s+\w+\s+)?INTO\s+(\w+)", query, re.I)
             or re.search(r"UPDATE\s+(\w+)", query, re.I)
             or re.search(r"DELETE\s+FROM\s+(\w+)", query, re.I)
             or re.search(r"\bFROM\s+(\w+)", query, re.I))
        return m.group(1) if m else None

    def _run(self, query, args):
        """Execute with lazy-schema retries; cursor or None (error recorded)."""
        sql, params = _fake_translate(query, args)
        with self._lock:
            for _ in range(12):
                try:
                    cur = self._conn.execute(sql, params)
                    return cur
                except sqlite3.OperationalError as exc:
                    msg = str(exc)
                    m = re.search(r"no such table: ([\w.]+)", msg)
                    if m:
                        table = m.group(1).split(".")[-1]
                        parts = _fake_insert_parts(query)
                        cols = (parts[1] if parts and parts[0] == table
                                else _fake_select_cols(query))
                        self._create_table(table, cols)
                        continue
                    m = re.search(r"table (\w+) has no column named (\w+)", msg)
                    if m and self._add_column(m.group(1), m.group(2)):
                        continue
                    m = re.search(r"no such column: ([\w.]+)", msg)
                    if m:
                        dotted = m.group(1)
                        table = (dotted.split(".")[0]
                                 if "." in dotted else self._main_table(query))
                        if table and self._add_column(table, dotted.split(".")[-1]):
                            continue
                    m = re.search(r"ON CONFLICT\s*\(([^)]+)\)", query, re.I)
                    if m and "ON CONFLICT" in msg:
                        parts = _fake_insert_parts(query)
                        table = parts[0] if parts else self._main_table(query)
                        cols = [c.strip() for c in m.group(1).split(",")]
                        for c in cols:
                            if table:
                                self._add_column(table, c)
                        if table:
                            idx = f"fake_uq_{table}_{'_'.join(cols)}"
                            self._conn.execute(
                                f'CREATE UNIQUE INDEX IF NOT EXISTS "{idx}" '
                                f'ON "{table}" ({", ".join(cols)})')
                            continue
                    self.errors.append((query, msg))
                    return None
                except sqlite3.Error as exc:  # syntax etc: record, stay silent
                    self.errors.append((query, str(exc)))
                    return None
            self.errors.append((query, "lazy-schema retries exhausted"))
            return None

    def _id_match(self, table, cols, values):
        """True if a row already exists on the id-columns of an insert."""
        id_cols = _fake_id_cols(cols)
        positions = [cols.index(c) for c in id_cols]
        if any(p >= len(values) for p in positions):
            return False, id_cols, positions
        with self._lock:
            exists_table = self._conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name = ?",
                (table,)).fetchone()
        if exists_table is None:
            return False, id_cols, positions
        where = " AND ".join(f'"{c}" = ?' for c in id_cols)
        params = [values[i] for i in positions]
        cur = self._run(f'SELECT 1 FROM "{table}" WHERE {where} LIMIT 1',
                        tuple(params))
        return cur is not None and cur.fetchone() is not None, id_cols, positions

    # -- Database surface --------------------------------------------------
    async def fetchone(self, query, *args):
        cur = self._run(query, args)
        if cur is None:
            return None
        row = cur.fetchone()
        if row is None:
            return None
        return FakeRow([d[0] for d in cur.description], row)

    async def fetchall(self, query, *args):
        cur = self._run(query, args)
        if cur is None:
            return []
        cols = [d[0] for d in cur.description]
        return [FakeRow(cols, r) for r in cur.fetchall()]

    async def execute(self, query, *args):
        parts = _fake_insert_parts(query)
        if parts and parts[2]:
            table, cols, mode = parts
            # VALUES (...) arg positions follow the column list; literal
            # VALUES (rank profile: 0, 0, 0) leave fewer params than cols.
            values = list(args)
            if len(values) >= len(cols) or mode == "OR IGNORE":
                exists, id_cols, positions = self._id_match(table, cols, values)
                if exists:
                    if mode == "OR IGNORE":
                        return ExecuteResult(0)
                    where = " AND ".join(f'"{c}" = ?' for c in id_cols)
                    self._run(f'DELETE FROM "{table}" WHERE {where}',
                              tuple(values[i] for i in positions))
        cur = self._run(query, args)
        if cur is None:
            return ExecuteResult(0)
        # FIX-R6-HA (H4): keep the locale dict coherent with SQL deletes
        # (i18n_store.delete_user_locale reaches the DB only through
        # this DELETE). Numbered binds are reordered by _fake_translate.
        if re.search(r"DELETE\s+FROM\s+\"?user_preferences\"?\b", query, re.I):
            _sql, params = _fake_translate(query, args)
            if params:
                self.users.pop(str(params[0]), None)
            else:
                self.users.clear()
        rowcount = cur.rowcount
        with self._lock:
            self._conn.commit()
        return ExecuteResult(rowcount)

    async def executemany(self, query, data):
        total = 0
        for row in data or []:
            total += (await self.execute(query, *row)).rowcount
        return ExecuteResult(total)

    async def mark_locale_prompt_seen(self, *args):
        return None

    # -- FIX-R4-H (F2b): admin-events surface, sqlite-backed --------------
    # Mirrors core/database.py log_admin_event (:674-693) and
    # fetch_admin_events (:896-920): _log writes one row per moderation
    # action (moderation.py:223-240,234) and both history surfaces read
    # them back through fetch_admin_events (moderation.py:1901-1906).
    # Defined ahead of __getattr__ so these no longer fall through to
    # the silent _noop (which made panel Gecmis / f.modlogs always
    # empty). SYSTIMESTAMP is translated to CURRENT_TIMESTAMP by
    # _fake_translate; `since` genuinely filters in SQL.
    async def log_admin_event(
        self,
        guild_id,
        admin_id,
        action_type,
        target_id,
        reason="Belirtilmedi",
    ):
        await self.execute(
            "INSERT INTO admin_events "
            "(guild_id, admin_id, action_type, target_id, reason, timestamp) "
            "VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(admin_id), action_type, str(target_id), reason,
        )

    async def fetch_admin_events(
        self, guild_id, target_id=None, limit=10, since=None,
    ):
        """Rows newest-first; `since` (YYYY-MM-DD HH:MM:SS) floors ts."""
        where = "guild_id = ?"
        params = [str(guild_id)]
        if target_id:
            where += " AND target_id = ?"
            params.append(str(target_id))
        if since:
            where += " AND timestamp >= ?"
            params.append(str(since))
        try:
            cap = int(limit)
        except (TypeError, ValueError):
            cap = 10
        if cap < 0:
            cap = 0
        return await self.fetchall(
            f"SELECT * FROM admin_events WHERE {where} "
            f"ORDER BY timestamp DESC LIMIT {cap}",
            *params,
        )

    # -- EMU-HB2: voice-role surface, sqlite-backed ------------------------
    # Mirrors core/database.py get/set_voice_role_settings and
    # add/remove/get_voice_roles: without these the __getattr__ _noop
    # answered the Events/voice.py listener with None and every grant
    # silently no-opped in emu.
    async def get_voice_role_settings(self, guild_id):
        row = await self.fetchone(
            "SELECT enabled FROM voice_role_settings WHERE guild_id = ?",
            str(guild_id))
        if row is None:
            return None
        try:
            enabled = row["enabled"]
        except (KeyError, IndexError, TypeError):
            enabled = row[0]
        return {"enabled": bool(int(enabled)) if enabled is not None else True}

    async def set_voice_role_enabled(self, guild_id, enabled):
        await self.execute(
            "INSERT OR REPLACE INTO voice_role_settings "
            "(guild_id, enabled, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
            str(guild_id), 1 if enabled else 0)

    async def add_voice_role(self, guild_id, channel_id, role_id):
        existing = await self.fetchone(
            "SELECT role_id FROM voice_roles "
            "WHERE guild_id = ? AND channel_id = ? AND role_id = ?",
            str(guild_id), str(channel_id), str(role_id))
        if existing is not None:
            return False
        await self.execute(
            "INSERT INTO voice_roles (guild_id, channel_id, role_id, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(channel_id), str(role_id))
        return True

    async def remove_voice_role(self, guild_id, channel_id, role_id):
        result = await self.execute(
            "DELETE FROM voice_roles "
            "WHERE guild_id = ? AND channel_id = ? AND role_id = ?",
            str(guild_id), str(channel_id), str(role_id))
        return getattr(result, "rowcount", 0) == 1

    async def get_voice_roles(self, guild_id, channel_id=None):
        if channel_id is None:
            rows = await self.fetchall(
                "SELECT channel_id, role_id FROM voice_roles "
                "WHERE guild_id = ? ORDER BY channel_id, role_id",
                str(guild_id))
        else:
            rows = await self.fetchall(
                "SELECT channel_id, role_id FROM voice_roles "
                "WHERE guild_id = ? AND channel_id = ? ORDER BY role_id",
                str(guild_id), str(channel_id))
        mappings = []
        for row in rows or ():
            try:
                channel_val, role_val = row["channel_id"], row["role_id"]
            except (KeyError, IndexError, TypeError):
                channel_val, role_val = row[0], row[1]
            mappings.append(
                {"channel_id": str(channel_val), "role_id": str(role_val)})
        return mappings

    def __getattr__(self, name):
        # Bilinmeyen DB yuzeyi: sessiz no-op coroutine (render kirilmaz).
        return _noop


async def seed_moderator_automod_grant(db, guild_id=GUILD_ID, role_id=MODERATOR_ROLE_ID):
    """Seed only the ``automod`` root grant for the Moderator role.

    FIX-R6-HC (H8): the single-row counterpart of the special-role
    seed, for sessions opened with moderator_grant=False but an
    explicit automod_grant request.
    """
    await db.execute(
        "INSERT INTO command_permissions "
        "(guild_id, command_name, is_enabled, allowed_roles) "
        "VALUES (?, ?, ?, ?)",
        str(guild_id), MODERATOR_AUTOMOD_COMMAND, 1,
        json.dumps([str(role_id)]),
    )


async def seed_moderator_special_role_grants(db, guild_id=GUILD_ID, role_id=MODERATOR_ROLE_ID, *, automod_grant=False):
    """Seed the panel special-role grant for the Moderator role (R2-03).

    Mirrors the product's own grant path (permissions.py yetki_ekle):
    guild_id as text (checks.py queries str(guild.id)) and allowed_roles
    as a JSON list of role-id *strings* (checks.py compares against
    str(role.id); a bare ``[4002]`` int list would never match).
    Plain INSERT: FakeDB.reset() drops the table per session, and
    INSERT OR REPLACE would trip its guild_id-only id heuristic and
    delete the previous command's row.

    FIX-R6-HC (H8): ``automod_grant=True`` additionally seeds the
    ``automod`` root for the same role. The default stays False, so a
    plain moderator session keeps being denied at f.automod exactly
    like a real ungranted moderator; only an explicit scenario request
    (engine ``automod_grant`` session flag) widens the seed.
    """
    roles_json = json.dumps([str(role_id)])
    for command_name in MODERATOR_SPECIAL_ROLE_COMMANDS:
        await db.execute(
            "INSERT INTO command_permissions "
            "(guild_id, command_name, is_enabled, allowed_roles) "
            "VALUES (?, ?, ?, ?)",
            str(guild_id), command_name, 1, roles_json,
        )
    if automod_grant:
        await seed_moderator_automod_grant(db, guild_id=guild_id,
                                           role_id=role_id)


async def seed_event_role_grant(db, guild_id=GUILD_ID,
                                role_id=EVENT_ROLE_ID,
                                command=EVENT_ROLE_COMMAND):
    """Seed the giveaway root grant for the Etkinlik (event) role.

    FIX-R7-HF (H-R7-2): mirrors ``seed_moderator_automod_grant`` — a
    single ``command_permissions`` row keyed by the root name with
    ``allowed_roles`` as a JSON list of role-id strings (checks.py
    compares against ``str(role.id)``). Opt-in only (engine
    ``giveaway_grant`` session flag): a default session keeps the
    product's real denial for p5, and only a scenario that explicitly
    requests the grant universe opens typed/panel giveaway start for
    the event role.
    """
    await db.execute(
        "INSERT INTO command_permissions "
        "(guild_id, command_name, is_enabled, allowed_roles) "
        "VALUES (?, ?, ?, ?)",
        str(guild_id), command, 1, json.dumps([str(role_id)]),
    )


async def seed_suggestion_channel(db, guild_id=GUILD_ID,
                                  channel_id=SUGGEST_CHANNEL_ID):
    """Seed the suggestion board channel config row (H-R7-5).

    FIX-R7-HF: mirrors the product insert shape in
    ``Commands/suggestions.py`` / ``setup.py``
    (``suggestion_config(guild_id, channel_id)`` as text ids) so a
    member persona can submit without an admin proxy session setting
    the channel first. Opt-in only (engine ``suggest_channel`` flag);
    the default universe keeps the real "channel not set" error.
    """
    await db.execute(
        "INSERT INTO suggestion_config (guild_id, channel_id) "
        "VALUES (?, ?)",
        str(guild_id), str(channel_id),
    )


async def seed_example_ticket(db, guild_id=GUILD_ID,
                              channel_id=TICKET_CHANNEL_ID,
                              owner_id=UYE_ID,
                              ticket_id=EXAMPLE_TICKET_ID):
    """Seed one open ``active_tickets`` row for the example ticket channel.

    FIX-R6-HC (H8): mirrors the product insert shape
    (Commands/tickets.py: ticket_id, guild_id, channel_id, owner_id,
    reason, status='open') so ticket-channel paths that read the row
    back (close authorization, transcript/claim lookups) have a real
    seeded ticket to work against instead of an empty table.
    """
    await db.execute(
        "INSERT INTO active_tickets "
        "(ticket_id, guild_id, channel_id, owner_id, reason, status) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ticket_id, str(guild_id), str(channel_id), str(owner_id),
        "seeded example ticket", "open",
    )


async def seed_example_starboard(db, guild_id=GUILD_ID,
                                 channel_id=STARBOARD_CHANNEL_ID,
                                 origin_channel_id=STARBOARD_ORIGIN_CHANNEL_ID,
                                 message_id=STARBOARD_MESSAGE_ID,
                                 starboard_message_id=STARBOARD_POST_MESSAGE_ID,
                                 star_count=STARBOARD_STAR_COUNT):
    """Seed starboard settings + one entry for the example guild.

    EMU-HB2 (P1): mirrors the product insert shapes in
    Commands/starboard.py (``starboard_settings`` guild/channel/
    threshold and ``starboard_entries`` guild/message/channel/post/
    count) so a member persona finds a configured board with a starred
    example instead of an empty/unconfigured surface. The settings row
    points at #duyurular (2002); the entry's origin is #genel (2001).
    """
    await db.execute(
        "INSERT OR REPLACE INTO starboard_settings "
        "(guild_id, channel_id, threshold, updated_at) "
        "VALUES (?, ?, ?, SYSTIMESTAMP)",
        str(guild_id), str(channel_id), 3,
    )
    await db.execute(
        "INSERT OR REPLACE INTO starboard_entries "
        "(guild_id, message_id, channel_id, starboard_message_id, "
        "star_count, updated_at) VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)",
        str(guild_id), str(message_id), str(origin_channel_id),
        str(starboard_message_id), int(star_count),
    )


class FakeRole:
    def __init__(self, role_id, name, position=0):
        self.id = role_id
        self.name = name
        self.mention = f"<@&{role_id}>"
        # FIX-R3-H1 (R3-02 fallout): can_moderate hierarchy checks read
        # top_role.position unguarded; warn execute died on its absence.
        self.position = position

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeRole {self.name}>"


class _FakeBannerAsset:
    """Banner asset stand-in: product calls ``with_format(fmt).url``
    and ``is_animated()`` (Commands/utils.py banner paths)."""

    def __init__(self, user_id):
        self._user_id = user_id
        self.url = f"https://example.invalid/banner-{user_id}.png"

    def is_animated(self):
        return False

    def with_format(self, fmt):
        return SimpleNamespace(
            url=f"https://example.invalid/banner-{self._user_id}.{fmt}"
        )


class _FakeDiscordChannelMixin:
    """Property overrides for the discord channel subclasses below.

    discord.py channel classes expose read-only properties (mention,
    type, category, channels, overwrites, members, ...) backed by
    gateway state the fake never has, so plain attribute assignment
    raises AttributeError. These overrides store the fake values in
    private attributes instead; everything else (name/id/guild/topic
    slots) keeps the discord storage.
    """

    @property
    def mention(self):
        return getattr(self, "_fake_mention", f"<#{self.id}>")

    @mention.setter
    def mention(self, value):
        self._fake_mention = value

    @property
    def type(self):
        return getattr(self, "_fake_type", None)

    @type.setter
    def type(self, value):
        self._fake_type = value

    @property
    def category(self):
        return getattr(self, "_fake_category", None)

    @category.setter
    def category(self, value):
        self._fake_category = value

    @property
    def overwrites(self):
        if "_fake_overwrites" not in self.__dict__:
            self._fake_overwrites = []
        return self._fake_overwrites

    @overwrites.setter
    def overwrites(self, value):
        self._fake_overwrites = value

    @property
    def channels(self):
        # CategoryChannel.channels: explicit assignment wins, else the
        # guild channels whose category is this channel.
        if "_fake_channels" in self.__dict__:
            return self._fake_channels
        guild = getattr(self, "guild", None)
        if guild is None:
            return []
        return [c for c in guild.channels
                if getattr(c, "_fake_category", None) is self
                or getattr(c, "category", None) is self]

    @channels.setter
    def channels(self, value):
        self._fake_channels = value

    @property
    def members(self):
        return getattr(self, "_fake_members", [])

    @members.setter
    def members(self, value):
        self._fake_members = value

    @property
    def threads(self):
        return getattr(self, "_fake_threads", [])

    @threads.setter
    def threads(self, value):
        self._fake_threads = value

    @property
    def last_message(self):
        return getattr(self, "_fake_last_message", None)

    @last_message.setter
    def last_message(self, value):
        self._fake_last_message = value


_FAKE_CHANNEL_KINDS = {
    "text": "TextChannel",
    "voice": "VoiceChannel",
    "category": "CategoryChannel",
    # FIX-R6-HC (H8): forum kind so opt-in forum channels pass the
    # ForumChannel converter's isinstance check like the other kinds.
    "forum": "ForumChannel",
}
_FAKE_CHANNEL_CLASSES = {}


class FakeReaction:
    """Stand-in for ``discord.Reaction`` on a sent fake message.

    FLOW12-EMUFakeReact: reactors are recorded (not just a count)
    so ``reaction.users()`` -- the async iterator giveaway
    end/reroll read entrants through (``[u async for u in
    reaction.users() if not u.bot]``) -- yields them on messages
    created by ``FakeChannel.send`` (tick-sent announcements).
    ``_users`` is the single store: ``FakeSentMessage.add_reaction``
    writes it (product adds with no user -> the bot author; the
    engine reaction act / test seeding passes ``user=member``),
    ``users()`` reads it, and ``count`` derives from it. Mirrors
    ``emu/fakes.FakeCaptureReaction``.
    """

    def __init__(self, emoji, users=(), me=True):
        self.emoji = emoji
        self._users = list(users)
        self.me = me

    @property
    def count(self):
        return len(self._users)

    def _add_user(self, user):
        """Record one reactor, de-duplicated per user like Discord."""
        uid = getattr(user, "id", None)
        if uid is not None:
            if any(getattr(u, "id", None) == uid for u in self._users):
                return
        elif any(u is user for u in self._users):
            return
        self._users.append(user)

    async def users(self, *, limit=None, **kwargs):
        reactors = list(self._users)
        if limit is not None:
            try:
                reactors = reactors[:int(limit)]
            except (TypeError, ValueError):
                pass
        for user in reactors:
            yield user

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeReaction {self.emoji!r} x{self.count}>"


class FakeSentMessage:
    """Message returned by ``FakeChannel.send`` (FIX-R6-HA H2).

    The old SimpleNamespace had no add_reaction/edit/delete, so
    giveaway start died before its record append and suggest send
    reported "could not be sent". Reactions accrue as FakeReaction
    rows (giveaway end/reroll read them via discord.utils.get with
    ``emoji=...``); edits/deletes are recorded, never raised.
    """

    def __init__(self, channel, message_id, args=(), kwargs=None):
        kwargs = kwargs or {}
        self.id = message_id
        self.channel = channel
        self.content = kwargs.get("content") or (
            args[0] if args and isinstance(args[0], str) else "")
        # FIX-R7-HF (H-R7-3): history()/transcript readers (tickets
        # transcript, purge preview) read clean_content/attachments;
        # keep the sent-message surface at InboundMessage depth.
        self.clean_content = self.content
        self.attachments = []
        self.embed = kwargs.get("embed")
        # FLOW12-EMUSTATE: keep the full send payload (embeds list /
        # view / file) like emu/fakes.FakeMessage does, so the engine
        # can mirror a tick/cog send into STATE with the same record
        # shape/controls an act-captured send renders.
        self.embeds = list(
            kwargs.get("embeds")
            or ([self.embed] if self.embed is not None else []))
        self.view = kwargs.get("view")
        self.file = kwargs.get("file")
        self.author = getattr(getattr(channel, "guild", None), "me", None)
        self.reactions = []
        self.edits = []
        self.deleted = False
        self.pinned = False
        self.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    @property
    def guild(self):
        return getattr(self.channel, "guild", None)

    @property
    def jump_url(self):
        guild = self.guild
        guild_id = guild.id if guild is not None else "@me"
        return (f"https://discord.com/channels/{guild_id}/"
                f"{self.channel.id}/{self.id}")

    async def add_reaction(self, emoji, user=None, **kwargs):
        # FLOW12-EMUFakeReact: record the reacting user in the
        # reaction's _users store (product adds its own reaction
        # with no user -> the bot author; the engine reaction act
        # and fixture seeding pass user=member), so users() yields
        # entrants/voters de-duplicated per user like real Discord.
        reactor = user
        if reactor is None:
            reactor = self.author or SimpleNamespace(
                id=0, name=BOT_USER_NAME, display_name=BOT_USER_NAME,
                bot=True, mention=f"@{BOT_USER_NAME}")
        for reaction in self.reactions:
            if reaction.emoji == emoji:
                reaction._add_user(reactor)
                return reaction
        reaction = FakeReaction(emoji, users=[reactor], me=user is None)
        self.reactions.append(reaction)
        return reaction

    async def remove_reaction(self, emoji, member=None, **kwargs):
        # With a member, drop only that user's reaction; without
        # one, keep the old whole-reaction removal.
        kept = []
        for reaction in self.reactions:
            if reaction.emoji != emoji:
                kept.append(reaction)
            elif member is not None:
                reaction._users = [
                    u for u in reaction._users
                    if getattr(u, "id", None) != getattr(member, "id", None)]
                if reaction._users:
                    kept.append(reaction)
        self.reactions = kept
        return None

    async def clear_reactions(self, **kwargs):
        self.reactions = []
        return None

    async def clear_reaction(self, emoji, **kwargs):
        return await self.remove_reaction(emoji)

    async def edit(self, *args, **kwargs):
        self.edits.append((args, kwargs))
        if "content" in kwargs and kwargs["content"] is not None:
            self.content = kwargs["content"]
        elif args and isinstance(args[0], str):
            self.content = args[0]
        self.clean_content = self.content
        if "embed" in kwargs:
            self.embed = kwargs["embed"]
            self.embeds = ([self.embed] if self.embed is not None else [])
        if kwargs.get("embeds") is not None:
            self.embeds = list(kwargs["embeds"])
            self.embed = self.embeds[0] if self.embeds else None
        if "view" in kwargs:
            self.view = kwargs["view"]
        return self

    async def delete(self, *args, **kwargs):
        self.deleted = True
        return None

    async def pin(self, *args, **kwargs):
        self.pinned = True
        return None

    async def unpin(self, *args, **kwargs):
        self.pinned = False
        return None

    async def reply(self, *args, **kwargs):
        return await self.channel.send(*args, **kwargs)

    async def fetch_message(self, message_id):
        return await self.channel.fetch_message(message_id)

    async def fetch_reaction(self, emoji, user_id, **kwargs):
        for reaction in self.reactions:
            if reaction.emoji == emoji:
                return reaction
        raise LookupError(f"no fake reaction {emoji!r}")

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeSentMessage {self.id}>"


def _fake_channel_kind(channel_type):
    """Normalize a channel_type argument to text/voice/category/None."""
    if channel_type is None:
        return "text"
    name = getattr(channel_type, "name", None)
    if isinstance(name, str) and name in _FAKE_CHANNEL_KINDS:
        return name
    if isinstance(channel_type, str):
        label = channel_type.rsplit(".", 1)[-1].lower()
        return label if label in _FAKE_CHANNEL_KINDS else None
    return {0: "text", 2: "voice", 4: "category", 15: "forum"}.get(channel_type)


def _fake_channel_class(kind):
    """Discord-subclass stand-in for a fake channel kind (cached).

    GuildChannelConverter requires isinstance(result, discord.TextChannel
    & friends), so a plain FakeChannel fails every channel conversion
    even by name. The subclass keeps FakeChannel storage/behaviour and
    only changes the type identity the converter checks.
    """
    if kind in _FAKE_CHANNEL_CLASSES:
        return _FAKE_CHANNEL_CLASSES[kind]
    target = FakeChannel
    try:
        import discord

        base = getattr(discord, _FAKE_CHANNEL_KINDS[kind])
        target = type(
            f"Fake{base.__name__}",
            (_FakeDiscordChannelMixin, FakeChannel, base),
            {"__module__": __name__},
        )
    except Exception:  # pragma: no cover - discord.py yoksa
        target = FakeChannel
    _FAKE_CHANNEL_CLASSES[kind] = target
    return target


class FakeMember:
    def __init__(self, user_id, name, roles, guild_permissions, bot=False):
        self.id = user_id
        self.name = name
        self.display_name = name
        self.mention = f"<@{user_id}>"
        self.roles = list(roles)
        self.guild_permissions = guild_permissions
        self.bot = bot
        self.display_avatar = SimpleNamespace(
            url=f"https://example.invalid/avatar-{user_id}.png"
        )
        self.avatar = self.display_avatar
        # FIX-R2-B4 (R2-08): fields userinfo/banner read unguarded
        # (Commands/utils.py: member.status/.activity/.created_at/
        # .joined_at/.color, user.banner). Fixed timestamps keep the
        # rendered <t:...> stamps deterministic across sessions.
        try:
            import discord

            self.status = discord.Status.online
            self.color = discord.Color.blurple()
        except Exception:  # pragma: no cover - discord.py yoksa
            self.status = "online"
            self.color = SimpleNamespace(value=0x5865F2)
        self.activity = None
        self.voice = None
        self.created_at = datetime(2023, 5, 17, 12, 0, tzinfo=timezone.utc)
        self.joined_at = datetime(2024, 3, 2, 9, 30, tzinfo=timezone.utc)
        self.banner = _FakeBannerAsset(user_id)
        # FIX-R3-H1 (R3-02): discord.py MemberConverter.query_member_named's
        # find() predicate reads m.global_name / m.nick for every member
        # whose name does not match, and m.discriminator on the
        # name#discriminator branch. Migrated accounts carry "0".
        self.global_name = name
        self.nick = None
        self.discriminator = "0"

    def __str__(self):
        # FIX-R6-HA (H9): real discord.Member.__str__ is the username;
        # without it f-string log rows render "<FakeMember object at ...>".
        return str(self.name)

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeMember {self.name!r}>"

    # EMU-HB2: role/voice mutation surface the real listeners call
    # (Events/voice.py grants, role menus, joingate holds, private_voice
    # move_to). Mutates the roles list like a gateway update would and
    # keeps top_role coherent for hierarchy checks.
    async def add_roles(self, *roles, reason=None, **kwargs):
        for role in roles:
            if role is not None and not any(r.id == role.id for r in self.roles):
                self.roles.append(role)
        if self.roles:
            self.top_role = max(self.roles, key=lambda r: getattr(r, "position", 0))
        return self

    async def remove_roles(self, *roles, reason=None, **kwargs):
        remove_ids = {getattr(r, "id", None) for r in roles}
        self.roles = [r for r in self.roles if r.id not in remove_ids]
        if self.roles:
            self.top_role = max(self.roles, key=lambda r: getattr(r, "position", 0))
        return self

    async def move_to(self, channel, reason=None, **kwargs):
        # Mirror discord.py Member.move_to: the voice state follows.
        from types import SimpleNamespace as _NS

        if channel is None:
            self.voice = None
        else:
            self.voice = _NS(
                channel=channel, afk=False, mute=False, deaf=False,
                self_mute=False, self_deaf=False, self_stream=False,
                self_video=False, suppress=False,
                request_to_speak_timestamp=None)
            members = getattr(channel, "_fake_members", None)
            if members is not None and self not in members and \
                    not any(m.id == self.id for m in members):
                members.append(self)
        return self


class FakeChannel:
    def __new__(cls, channel_id=None, name=None, guild=None, topic="",
                category=None, channel_type=None, **kwargs):
        # FIX-R6-HA (H1): allocate the discord-subclass stand-in for the
        # requested kind so converter isinstance checks pass; plain
        # FakeChannel stays the fallback (discord.py missing / other
        # kinds). __init__ still runs FakeChannel's own on the subclass.
        if cls is FakeChannel:
            kind = _fake_channel_kind(channel_type)
            if kind is not None:
                target = _fake_channel_class(kind)
                if target is not FakeChannel:
                    return object.__new__(target)
        return object.__new__(cls)

    def __init__(self, channel_id, name, guild=None, topic="",
                 category=None, channel_type=None, hidden=False):
        self.id = channel_id
        self.name = name
        self.mention = f"<#{channel_id}>"
        self.guild = guild
        self.topic = topic or ""
        self.category = category
        # FIX-R6-HC (H8): opt-in hidden channel flag. Real Discord has
        # no "hidden" channel type — invisibility comes from permission
        # overwrites — so the flag is the seed-level stand-in and
        # permissions_for() below derives the member-visible effect.
        self.hidden = bool(hidden)
        self.sent = []  # (args, kwargs) kaydi
        self.deleted = False
        self.edits = []
        self._sent_messages = []  # FakeSentMessage kaydi (fetch_message)
        # FIX-R7-HF (H-R7-3): the channel record purge()/history()
        # read — direct sends plus inbound messages the engine
        # records (dispatched InboundMessage objects and plain-act
        # stand-ins), in insertion order. Capture sends registered
        # by the emu layer stay fetch-only in _sent_messages.
        self._recorded_messages = []
        self.purged = []  # purge(limit) kaydi
        self._next_message_id = 7700 + channel_id
        self.overwrites = []  # (target, kwargs) set_permissions kaydi
        if channel_type is None:
            try:
                import discord

                channel_type = discord.ChannelType.text
            except Exception:  # pragma: no cover - discord.py yoksa
                channel_type = "text"
        self.type = channel_type
        # FIX-R6-HA (H1): discord channel slots (position/category_id)
        # stay unset without gateway state and raise on read; seed them
        # where the subclass has those slots (plain fake: __dict__).
        for _attr, _value in (
            ("position", 0),
            ("category_id", getattr(category, "id", None) if category else None),
            ("nsfw", False),
            # EMU-HB2: private_voice reads/writes channel.bitrate (the
            # pv_bitrate button cycles it) and create_voice_channel
            # receives user_limit/bitrate kwargs; seed voice defaults.
            ("bitrate", 64000),
            ("user_limit", 0),
            ("slowmode_delay", 0),
        ):
            try:
                setattr(self, _attr, _value)
            except (AttributeError, TypeError):
                pass

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeChannel {self.name!r}>"

    def __str__(self):
        # Real discord GuildChannel.__str__ is the channel name.
        return str(self.name)

    async def send(self, *args, **kwargs):
        # FIX-R6-HA (H2): return a FakeSentMessage (reactions/edit/
        # delete) instead of a bare SimpleNamespace id; ids stay unique
        # per channel via the counter seeded at 7700 + channel_id.
        self.sent.append((args, kwargs))
        message = FakeSentMessage(self, self._next_message_id, args, kwargs)
        self._next_message_id += 1
        self._sent_messages.append(message)
        self._recorded_messages.append(message)
        self.last_message = message
        return message

    async def fetch_message(self, message_id, **kwargs):
        """Return a previously sent fake message (FIX-R6-HA H2).

        Giveaway end/reroll and suggest status read the board message
        back through channel.fetch_message; unknown/deleted ids raise
        discord.NotFound like the real API (404 stand-in).
        """
        try:
            wanted = int(message_id)
        except (TypeError, ValueError):
            wanted = message_id
        for message in getattr(self, "_sent_messages", []):
            if message.id == wanted and not message.deleted:
                return message
        # FIX-R7-HF (H-R7-3): inbound recorded messages are fetchable
        # too, like real channel history.
        for message in getattr(self, "_recorded_messages", []):
            if message.id == wanted and not getattr(message, "deleted", False):
                return message
        try:
            import discord

            raise discord.NotFound(
                SimpleNamespace(status=404, reason="Not Found"),
                "Unknown Message")
        except ImportError:  # pragma: no cover - discord.py yoksa
            raise LookupError(f"unknown message {message_id}") from None

    def record_message(self, message):
        """Append an inbound message object to the channel record.

        FIX-R7-HF (H-R7-3): the engine records each dispatched
        ``InboundMessage`` here so ``purge``/``history`` read the same
        objects (author + content + id) the product dispatch saw —
        the purge mod-log sample exclusion by invoking-message id
        then matches exactly. Identity-deduplicated.
        """
        recorded = getattr(self, "_recorded_messages", None)
        if recorded is None:
            recorded = []
            self._recorded_messages = recorded
        if not any(item is message for item in recorded):
            recorded.append(message)
        return message

    def record_inbound(self, content, author, created_at=None):
        """Record a plain (non-dispatched) inbound message stand-in.

        FIX-R7-HF (H-R7-3): plain user acts never reach dispatch, so
        the engine records them through here as contentful
        ``FakeSentMessage`` stand-ins (author overridden from the
        bot default), sharing the channel's send id counter.
        """
        message = FakeSentMessage(self, self._next_message_id, (content,), {})
        self._next_message_id += 1
        message.author = author
        if created_at is not None:
            message.created_at = created_at
        self.record_message(message)
        return message

    def _recorded_active(self):
        """Non-deleted recorded messages in insertion order."""
        return [m for m in getattr(self, "_recorded_messages", [])
                if not getattr(m, "deleted", False)]

    def _record_window(self, messages, before=None, after=None):
        """Filter insertion-ordered messages by before/after anchors."""
        recorded = getattr(self, "_recorded_messages", [])
        positions = {id(item): i for i, item in enumerate(recorded)}

        def _index(target):
            tid = getattr(target, "id", target)
            for i, item in enumerate(recorded):
                if item is target or getattr(item, "id", None) == tid:
                    return i
            return None

        start, stop = 0, len(messages)
        if after is not None:
            idx = _index(after)
            if idx is not None:
                start = next((i for i, m in enumerate(messages)
                              if positions.get(id(m), -1) > idx),
                             len(messages))
        if before is not None:
            idx = _index(before)
            if idx is not None:
                stop = next((i for i, m in enumerate(messages)
                             if positions.get(id(m), 1 << 30) >= idx),
                            len(messages))
        return messages[start:stop]

    async def history(self, limit=None, oldest_first=False,
                      before=None, after=None, **kwargs):
        """Yield recorded messages like ``TextChannel.history``.

        FIX-R7-HF (H-R7-3): newest-first by default (discord.py
        default), ``oldest_first=True`` reverses; ``limit`` caps the
        count; deleted (purged) messages are excluded. Over the same
        record ``purge`` deletes from, so the purge confirm preview
        and the tickets transcript read real emu history.
        """
        messages = self._record_window(self._recorded_active(),
                                        before=before, after=after)
        if not oldest_first:
            messages = list(reversed(messages))
        if limit is not None:
            try:
                messages = messages[:int(limit)]
            except (TypeError, ValueError):
                pass
        for message in messages:
            yield message

    async def purge(self, limit=100, check=None, before=None, after=None,
                    oldest_first=False, **kwargs):
        # FIX-R3-H1 (R3-01 fallout): confirmed purge executes
        # ctx.channel.purge(limit=amount+1) and reports len(deleted)-1.
        # FIX-R7-HF (H-R7-3): return the newest recorded messages
        # (author + content intact) and mark them deleted, so the
        # PURGE mod-log reason carries samples in emu exactly as in
        # product; when the record holds fewer than `limit`, top up
        # with the historical contentless stand-ins so the returned
        # length (and thus the reported count) keeps its contract —
        # samples skip contentless stand-ins by design.
        self.purged = getattr(self, "purged", []) + [limit]
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = 100
        candidates = self._record_window(self._recorded_active(),
                                         before=before, after=after)
        if check is not None:
            candidates = [m for m in candidates if check(m)]
        if not oldest_first:
            candidates = list(reversed(candidates))
        deleted = candidates[:limit] if limit > 0 else []
        for message in deleted:
            try:
                message.deleted = True
            except Exception:  # pragma: no cover - odd stand-in
                pass
        top_up = [SimpleNamespace(id=88000 + i)
                  for i in range(max(0, limit - len(deleted)))]
        return deleted + top_up

    async def set_permissions(self, target, **kwargs):
        # FIX-R2-B3: setup quick-setup closes the category to @everyone
        # (guild.default_role) then grants admin visibility; record the
        # overwrites instead of raising AttributeError.
        self.overwrites.append((target, kwargs))
        return None

    # EMU-HB2: channel edit/delete surface private_voice drives off the
    # real voice listener (bitrate button edits, empty-room deletion
    # deletes). Edits apply the known fields and record the call;
    # delete marks the channel gone from its guild like the gateway.
    async def edit(self, reason=None, **kwargs):
        for key in ("name", "topic", "bitrate", "user_limit", "slowmode_delay",
                    "position", "nsfw"):
            if key in kwargs:
                try:
                    setattr(self, key, kwargs[key])
                except Exception:
                    pass
        self.edits = getattr(self, "edits", []) + [(kwargs, reason)]
        return self

    async def delete(self, reason=None, **kwargs):
        self.deleted = True
        guild = getattr(self, "guild", None)
        if guild is not None and self in getattr(guild, "channels", []):
            guild.channels.remove(self)
        return None

    async def create_text_channel(self, name=None, **kwargs):
        # Real CategoryChannel.create_text_channel shape (setup chains
        # may call it on the category instead of the guild).
        if self.guild is None:
            raise AttributeError("FakeChannel without guild cannot create")
        kwargs.setdefault("category", self)
        return await self.guild.create_text_channel(name=name, **kwargs)

    async def create_voice_channel(self, name=None, **kwargs):
        if self.guild is None:
            raise AttributeError("FakeChannel without guild cannot create")
        kwargs.setdefault("category", self)
        return await self.guild.create_voice_channel(name=name, **kwargs)

    def permissions_for(self, member):
        import discord

        # FIX-R6-HC (H8): a hidden channel is invisible to plain
        # members; the bot itself, administrators and the guild owner
        # keep full access (mirrors a view_channel=False overwrite
        # for @everyone).
        if getattr(self, "hidden", False) and member is not None:
            guild = getattr(self, "guild", None)
            is_bot = bool(getattr(member, "bot", False))
            is_admin = bool(getattr(
                getattr(member, "guild_permissions", None),
                "administrator", False))
            is_owner = guild is not None and getattr(member, "id", None) == getattr(guild, "owner_id", None)
            if not (is_bot or is_admin or is_owner):
                return discord.Permissions(
                    view_channel=False, send_messages=False,
                    read_message_history=False)
        return discord.Permissions.all()


class FakeGuild:
    def __init__(self, guild_id, name, owner_id, roles, channels, members):
        self.id = guild_id
        self.name = name
        self.owner_id = owner_id
        self.roles = list(roles)
        self.channels = list(channels)
        self.members = list(members)
        self.me = next((m for m in members if m.bot), None)
        self._by_id = {item.id: item for item in (*roles, *channels, *members)}
        # FIX-R2-B3: @everyone role (discord.py: id == guild id). Kept as
        # an attribute only, not appended to ``roles``, so native role
        # selects / state role lists stay exactly as before; setup code
        # reads ``guild.default_role`` for the category overwrite.
        self.default_role = FakeRole(guild_id, "@everyone")
        # FIX-R4-H (F3): discord.py Guild.icon always exists (Asset|None);
        # wallet leaderboard reads `ctx.guild.icon.url if ctx.guild.icon`
        # (economy.py:2820) unguarded against a missing attribute.
        self.icon = None
        # EMU-HB2: private_voice reads guild.bitrate_limit unguarded
        # (room creation caps the requested bitrate by it, the bitrate
        # button cycles against it) — its absence crashed the listener.
        self.bitrate_limit = 384000
        self._next_channel_id = 9001
        # FIX-R3-H1 (R3-02): discord.py MemberConverter's fallback reads
        # guild._state.member_cache_flags.joined before querying; the
        # fake cache is always joined (members list IS the cache).
        self._state = SimpleNamespace(
            member_cache_flags=SimpleNamespace(joined=True))

    # FIX-R6-HA (H1): discord.py converter internals read guild._roles
    # (RoleConverter name branch) and guild.text_channels /
    # voice_channels / categories (GuildChannelConverter by-name
    # branch). _roles is a live view over ``roles`` (+ @everyone, as on
    # a real guild) so direct list appends (engine persona roles) stay
    # visible; the filtered channel views key off each channel's type.
    @property
    def _roles(self):
        merged = {role.id: role for role in self.roles}
        default_role = self.__dict__.get("default_role")
        if default_role is not None:
            merged.setdefault(default_role.id, default_role)
        return merged

    @_roles.setter
    def _roles(self, value):
        self.roles = list(value.values()) if isinstance(value, dict) else list(value)

    def _channels_of_kind(self, kind):
        return [c for c in self.channels
                if _fake_channel_kind(getattr(c, "type", None)) == kind]

    @property
    def text_channels(self):
        return self._channels_of_kind("text")

    @property
    def voice_channels(self):
        return self._channels_of_kind("voice")

    @property
    def categories(self):
        return self._channels_of_kind("category")

    @property
    def forum_channels(self):
        # FIX-R6-HC (H8): same type-filtered view for the opt-in forum
        # kind; empty unless a scenario seeded a forum channel.
        return self._channels_of_kind("forum")

    def get_member(self, user_id):
        return next((m for m in self.members if m.id == user_id), None)

    def get_member_named(self, argument):
        """Resolve a name / mention / bare-id token to a fake member.

        FIX-R3-H1 (R3-02): the converter's first pass. Fake ids are
        4-digit, so a real-Discord mention/id token (``<@1003>``, ``1003``)
        misses discord.py's 15-20 digit regex and lands here in the
        named branch; resolving it here serves direct product callers
        and the converter's cache pass alike. Exact, case-insensitive
        match over name/display/global/nick, ``name#discriminator``,
        mention and bare-id forms.
        """
        text = str(argument).strip()
        mention = re.fullmatch(r"<@!?(\d+)>", text)
        if mention:
            return self.get_member(int(mention.group(1)))
        if text.isdigit():
            return self.get_member(int(text))
        name_part, sep, disc = text.rpartition("#")
        lowered = text.lower()
        for m in self.members:
            candidates = (m.name, m.display_name,
                          getattr(m, "global_name", None),
                          getattr(m, "nick", None))
            if any(c and c.lower() == lowered for c in candidates):
                return m
            if sep and m.name.lower() == name_part.lower() and (
                    disc in ("0", getattr(m, "discriminator", "0"))):
                return m
        return None

    async def query_members(self, query=None, limit=100, user_ids=None,
                            cache=True, presences=False, **kwargs):
        """Gateway-query stand-in: filter the fake member list.

        FIX-R3-H1 (R3-02): MemberConverter.query_member_named calls
        ``query_members(lookup, limit=100, cache=...)`` and then applies
        its own name/global/nick predicate, so a text query must at
        least return the matching fake(s); query_member_by_id calls
        with ``user_ids=[...]``. A mention/id query resolves by id.
        """
        if user_ids is not None:
            wanted = {int(u) for u in user_ids}
            result = [m for m in self.members if m.id in wanted]
        elif query:
            text = str(query).strip()
            mention = re.fullmatch(r"<@!?(\d+)>", text)
            if mention:
                result = [m for m in self.members
                          if m.id == int(mention.group(1))]
            elif text.isdigit():
                result = [m for m in self.members if m.id == int(text)]
            else:
                needle = text.lower()

                def _matches(m):
                    fields = (m.name, m.display_name,
                              getattr(m, "global_name", None),
                              getattr(m, "nick", None))
                    return any(c and needle in c.lower() for c in fields)

                result = [m for m in self.members if _matches(m)]
        else:
            result = list(self.members)
        if limit is not None:
            result = result[:int(limit)]
        return result

    async def fetch_member(self, user_id, cache=True, **kwargs):
        """HTTP fetch stand-in: the fake, or discord.NotFound (404)."""
        member = self.get_member(int(user_id))
        if member is not None:
            return member
        try:
            import discord

            raise discord.NotFound(
                SimpleNamespace(status=404, reason="Not Found"),
                "Unknown Member")
        except ImportError:  # pragma: no cover - discord.py yoksa
            raise LookupError(f"unknown member {user_id}") from None

    def get_role(self, role_id):
        return next((r for r in self.roles if r.id == role_id), None)

    async def audit_logs(self, *args, **kwargs):
        # EMU-HB2: the message-delete listener scans audit logs for the
        # deleting moderator; an empty history is the faithful stand-in
        # for a fresh fake guild (no moderators acted).
        if False:
            yield None
        return

    def get_channel(self, channel_id):
        return next((c for c in self.channels if c.id == channel_id), None)

    # -- FIX-R2-B3: guild mutation surface (setup.py quick-setup chains)
    def _new_channel(self, name, channel_type, category=None, topic="", **kwargs):
        try:
            import discord

            ctype = getattr(discord.ChannelType, channel_type)
        except Exception:  # pragma: no cover - discord.py yoksa
            ctype = channel_type
        ch = FakeChannel(
            self._next_channel_id, name, guild=self, topic=topic or "",
            category=category, channel_type=ctype)
        self._next_channel_id += 1
        # EMU-HB2: honour the voice kwargs private_voice passes at room
        # creation (bitrate/user_limit) instead of dropping them.
        for key in ("bitrate", "user_limit"):
            if kwargs.get(key) is not None:
                try:
                    setattr(ch, key, kwargs[key])
                except Exception:
                    pass
        self.channels.append(ch)
        self._by_id[ch.id] = ch
        return ch

    async def create_category(self, name=None, **kwargs):
        return self._new_channel(
            name or kwargs.get("name") or "category", "category")

    async def create_text_channel(self, name=None, category=None,
                                  topic=None, **kwargs):
        return self._new_channel(
            name or kwargs.get("name") or "text", "text",
            category=category, topic=topic or kwargs.get("topic") or "")

    async def create_voice_channel(self, name=None, category=None,
                                   **kwargs):
        return self._new_channel(
            name or kwargs.get("name") or "voice", "voice",
            category=category,
            bitrate=kwargs.get("bitrate"), user_limit=kwargs.get("user_limit"))


def make_example_server(*, include_hidden=False, include_forum=False):
    """Generic ornek sunucu: 3 kanal, 3 tasarim rolu, 4 uye (bot dahil).

    FIX-R6-HC (H8): the guild also carries one real category with
    #genel/#duyurular under it, plus the seeded ticket channel
    #ticketler (its open active_tickets row is seeded per session DB
    by seed_example_ticket). ``include_hidden`` / ``include_forum``
    are explicit opt-ins: only a scenario that asks gets the hidden
    text channel or the forum channel.
    """
    import discord

    rol_kurucu = FakeRole(4001, "Kurucu", position=100)
    rol_mod = FakeRole(4002, "Moderatör", position=50)
    rol_uye = FakeRole(4003, "Üye", position=10)
    # Harness v6 (E5-C2): ikinci ornek rol — alex/4003 tekduzeligini kirar;
    # hiyerarsi hata dali bu rol ile orneklenir (snapshot errors_section).
    rol_uye2 = FakeRole(4004, "Destek", position=30)

    uye_perms = discord.Permissions(
        send_messages=True, view_channel=True, connect=True, read_message_history=True
    )
    mod_perms = discord.Permissions(
        send_messages=True,
        view_channel=True,
        connect=True,
        read_message_history=True,
        kick_members=True,
        ban_members=True,
        manage_messages=True,
        moderate_members=True,
    )

    kurucu = FakeMember(
        KURUCU_ID, "mayasem", [rol_kurucu], discord.Permissions.all()
    )
    moderator = FakeMember(MOD_ID, "deniz", [rol_mod], mod_perms)
    uye = FakeMember(UYE_ID, "alex", [rol_uye], uye_perms)
    # Harness v6 (E5-C2): ikinci ornek uye (alex'in disinda bir ornek uye).
    uye2 = FakeMember(UYE2_ID, "mert", [rol_uye2], uye_perms)
    bot_uye = FakeMember(
        BOT_MEMBER_ID, BOT_USER_NAME, [], discord.Permissions.all(), bot=True
    )

    kanal_kategori = FakeChannel(
        CATEGORY_ID, CATEGORY_NAME,
        channel_type=discord.ChannelType.category)
    kanal_genel = FakeChannel(2001, "genel", category=kanal_kategori)
    kanal_duyurular = FakeChannel(2002, "duyurular", category=kanal_kategori)
    kanal_mod_log = FakeChannel(2003, "mod-log")
    # Seeded ticket channel; topic mirrors the product convention
    # (Commands/tickets.py sets topic=str(owner id) on ticket channels).
    kanal_ticketler = FakeChannel(
        TICKET_CHANNEL_ID, TICKET_CHANNEL_NAME, topic=str(UYE_ID))
    # Category stays last in the channel list on purpose: existing
    # STATE asserts pin the first four channel names in order.
    kanallar = [kanal_genel, kanal_duyurular, kanal_mod_log,
                kanal_ticketler, kanal_kategori]
    kanal_gizli = None
    if include_hidden:
        kanal_gizli = FakeChannel(
            HIDDEN_CHANNEL_ID, HIDDEN_CHANNEL_NAME, hidden=True)
        kanallar.append(kanal_gizli)
    kanal_forum = None
    if include_forum:
        kanal_forum = FakeChannel(
            FORUM_CHANNEL_ID, FORUM_CHANNEL_NAME,
            channel_type=discord.ChannelType.forum)
        kanallar.append(kanal_forum)

    guild = FakeGuild(
        GUILD_ID,
        GUILD_NAME,
        owner_id=KURUCU_ID,
        roles=[rol_kurucu, rol_mod, rol_uye, rol_uye2],
        channels=kanallar,
        members=[kurucu, moderator, uye, uye2, bot_uye],
    )
    for kanal in kanallar:
        kanal.guild = guild

    return SimpleNamespace(
        guild=guild,
        kanallar=kanallar,
        kanal_genel=kanal_genel,
        kanal_duyurular=kanal_duyurular,
        kanal_mod_log=kanal_mod_log,
        kanal_ticketler=kanal_ticketler,
        kanal_kategori=kanal_kategori,
        kategori=kanal_kategori,
        kanal_gizli=kanal_gizli,
        kanal_forum=kanal_forum,
        roller=[rol_kurucu, rol_mod, rol_uye, rol_uye2],
        rol_kurucu=rol_kurucu,
        rol_mod=rol_mod,
        rol_uye=rol_uye,
        rol_uye2=rol_uye2,
        kurucu=kurucu,
        moderator=moderator,
        uye=uye,
        uye2=uye2,
        bot_uye=bot_uye,
    )


FAKE_LATENCY_SECONDS = 0.042


def pin_fake_latency(bot):
    """Sahte botun latency'sini sonlu sabitle (Harness v2 notu 5).

    Baglanmamis botta `bot.latency` nan/inf doner; tur demo embed'i bunu
    "olculemiyor" diye basar. Snapshot subprocess'inde bot sinifina sonlu
    degerli property takilir (canli bot etkilenmez). Basarisiz olursa
    sessizce gecilir.

    FIX-R2-B4: this is also the one bot-setup seam both harnesses call
    (engine.py / snapshot.py), so the fake ``fetch_user`` and the
    default-context ``get_context`` pins ride along here — the banner
    command dies at ``bot.fetch_user`` (unconnected http) before it
    ever reads ``user.banner``, and the suggestion Dene retry calls
    ``bot.process_commands`` which dispatches with the plain Context
    class instead of the emulator's capture context.
    """
    try:
        type(bot).latency = property(lambda self: FAKE_LATENCY_SECONDS)
    except Exception:  # pragma: no cover - savunma
        pass
    _pin_fake_fetch_user(bot)
    _pin_fake_get_context(bot)
    return bot


_FETCH_USER_MEMBERS = None


def _fake_fetch_user(user_id):
    """Known fake member for ``user_id``, else a banner-carrying stub."""
    global _FETCH_USER_MEMBERS
    if _FETCH_USER_MEMBERS is None:
        _FETCH_USER_MEMBERS = {
            m.id: m for m in make_example_server().guild.members}
    member = _FETCH_USER_MEMBERS.get(user_id)
    if member is not None:
        return member
    return SimpleNamespace(
        id=user_id, name=str(user_id), display_name=str(user_id),
        mention=f"<@{user_id}>", banner=_FakeBannerAsset(user_id),
        avatar=SimpleNamespace(
            url=f"https://example.invalid/avatar-{user_id}.png"),
    )


def _pin_fake_fetch_user(bot):
    try:
        current = bot.__dict__.get("fetch_user")
        if getattr(current, "_fake_pinned", False):
            return

        async def _fetch_user(user_id):
            return _fake_fetch_user(int(user_id))

        _fetch_user._fake_pinned = True
        bot.fetch_user = _fetch_user
    except Exception:  # pragma: no cover - savunma
        pass


def _pin_fake_get_context(bot):
    """Route default-class ``get_context`` through the emu capture ctx.

    Only the implicit/plain ``discord.ext.commands.Context`` case is
    swapped; explicit classes (the engine passes ``EmuContext``
    itself) pass through untouched. Lazy import: snapshot runs
    without the emu dir on sys.path simply skip this pin.
    """
    try:
        from fakes import EmuContext

        if EmuContext is None:
            return
        current = bot.__dict__.get("get_context")
        if getattr(current, "_fake_pinned", False):
            return
        from discord.ext import commands as _commands

        orig_get_context = bot.get_context

        async def _get_context(message, *, cls=None):
            if cls is None or cls is _commands.Context:
                cls = EmuContext
            return await orig_get_context(message, cls=cls)

        _get_context._fake_pinned = True
        bot.get_context = _get_context
    except Exception:  # pragma: no cover - savunma
        pass


def unpin_fake_latency(bot):
    """`pin_fake_latency` ozelligini kaldir (Harness v4, E3-16).

    Alt sinifta pinlenmis `latency` property'si silinince discord.py'nin
    baglanmamis bot davranisi (sonlu olmayan latency) geri gelir; tur
    demosundaki olculemiyor dali boylece gercekten render edilebilir.
    Pin yoksa hicbir sey yapmaz.
    """
    try:
        if "latency" in vars(type(bot)):
            del type(bot).latency
    except Exception:  # pragma: no cover - savunma
        pass
    # FIX-R2-B4: drop the fetch_user/get_context instance pins too
    # (only when they are ours); pin_fake_latency re-installs them.
    try:
        for attr in ("fetch_user", "get_context"):
            current = bot.__dict__.get(attr)
            if getattr(current, "_fake_pinned", False):
                del bot.__dict__[attr]
    except Exception:  # pragma: no cover - savunma
        pass
    return bot


# ---------------------------------------------------------------------------
# Statik SONUC embed fixture'lari (Harness v2 notu 3).
#
# Her komutun yardim sayfasina eklenen "ornek sonuc" bolumu bu tablodan
# beslenir. Satirlar fixture sunucusuyla (alex/deniz/mayasem uyeleri,
# #genel/#duyurular/#mod-log kanallari) yazilmis ornek basarili cikti
# metinleridir; gercek render'in yerini tutmaz, persona'nin "sonuc
# ekrani nasil gorunur" sorusunu yanitlar. Harness v3 (E2-6/E2-7):
# eslesme TAM nitelikli adla yapilir; ilk-token fallback yoktur.
# Alt-komut icin el-fixture yoksa sonuc satiri BASILMAZ (yanlis ornek
# hic ornekten kotudur). Ust-duzey komutlarda cog sablonu yalniz
# denylist disi komutlarda ve NOTR metinle kullanilir.
# Harness v4 (E3-12/E3-13): form olustur kapanisi, wallet deposit,
# market buy, giveawaypanel, room-setup el-fixture'lari; rank kalan-XP
# metni; warns/modlogs alias'lari kanonik ornegi paylasir.
# Harness v5 (E4-20/E4-22): `level reward_remove` kapanisi (urun
# leveling.reward.removed_*), `form sil` kapanisi
# (forms.delete.deleted_*) + `form mesaj` gonderimi
# (forms.send.success_*); prefix kisayollari form_create/form_delete/
# form_send_message ayni govdeleri calistirdigi icin kanonik fixture'i
# paylasir (jenerik cog sablonu basilmaz).
# Harness v6 (E5-C1/C5): daily kapanislari urun metniyle
# (economy.daily_success_*), room-setup kapanisi (setup.voice.saved_*)
# ve EN/DE hub literali urun degeriyle (setup.voice.hub_channel_name).
# Harness v6 (E5-C4): suggest approve/consider/deny kapanislari
# (suggestions.update_success_* + status_*) ve suggest send gonderimi
# (suggestions.submit_success_*).
# ---------------------------------------------------------------------------

RESULT_EXAMPLES = {
    "tr": {
        "ping": ["**🏓 Pong!**", "- Bot gecikmesi: `42 ms`"],
        "help": ["**❓ Yardım**", "- Komut listesi ve kategori secimi acildi."],
        "kick": ["**👢 Üye uzaklaştırıldı**", "- alex sunucudan uzaklaştırıldı. Sebep: örnek sebep"],
        "ban": ["**🔨 Üye yasaklandı**", "- alex sunucudan yasaklandı. Sebep: örnek sebep"],
        "softban": ["**🧹 Üye yumuşak yasaklandı**", "- alex yasaklandı ve son mesajları silindi."],
        "unban": ["**✅ Yasak kaldırıldı**", "- alex artık sunucuya tekrar katılabilir."],
        "timeout": ["**⏱️ Üyeye zaman aşımı uygulandı**", "- alex 10 dakika susturuldu. Sebep: örnek sebep"],
        "untimeout": ["**⏱️ Zaman aşımı kaldırıldı**", "- alex tekrar konuşabilir."],
        "warn": ["**⚠️ Uyarı verildi**", "- alex uyarıldı. Toplam uyarı: 1. Sebep: örnek sebep"],
        "warns": ["**⚠️ Uyarılar**", "- alex: 1 uyarı (örnek sebep)"],
        "clearwarn": ["**✅ Uyarılar temizlendi**", "- alex'in uyarıları silindi."],
        "purge": ["**🧹 Temizlik tamamlandı**", "- #genel kanalında 25 mesaj silindi."],
        "nuke": ["**☢️ Kanal yenilendi**", "- #genel kanalı silinip yeniden oluşturuldu."],
        "slowmode": ["**⏳ Yavaş mod açıldı**", "- #genel kanalında mesaj aralığı 5 saniye oldu."],
        "modpanel": ["**🛡️ Moderatör Kontrol Paneli**", "- Butonlu panel açıldı; işlem üye seçimi ve onaydan geçer."],
        "modlogs": ["**📜 Moderasyon kayıtları**", "- Son işlemler listelendi (kick/ban/warn)."],
        "setup": ["**⚙️ Kumiho Sistem Kurulum Menüsü**", "- Bir sistem seçip ayarlarına geçebilirsiniz."],
        "language": ["**🌐 Dil**", "- Dil tercihiniz kaydedildi."],
        "tur": ["**🧭 Tur**", "- Adım adım tur başlatıldı."],
        "daily": ["**🎁 Günlük Ödül Alındı**", "- **500 coin** kazandınız! Bir sonraki ödül için yarın tekrar uğrayın."],
        "wallet": ["**💰 alex Bakiyesi**", "- 🪙 Cüzdan: `1.250` coin", "- 🏦 Banka: `750` coin", "- 💰 Toplam: `2.000` coin"],
        "inventory": ["**🎒 Envanter**", "- 🗡️ Demir Kılıç x1"],
        "market": ["**🛒 Sunucu Mağazası**", "- Ekipman, kalkan, ayrıcalık ve daha fazlasını satın alın.", "- Fishing Rod 🎣 — 500 coin (`ID: fishing_rod`)", "- Steel Pickaxe ⛏️ — 2.000 coin (`ID: pickaxe`)", "- Gold Bank Card 💳 — 3.000 coin (`ID: bank_card`)"],
        "pay": ["**💸 Ödeme gönderildi**", "- Belirtilen miktar karşı tarafa aktarıldı."],
        "work": ["**💼 Çalışma tamamlandı**", "- Mesainizden **+120** coin kazandınız."],
        "leaderboard": ["**🏆 Liderlik Tablosu**", "- Kullanım: `/leaderboard xp` veya `/leaderboard voice`"],
        "rank": ["**⭐ Seviye kartı**", "- alex — Seviye 4", "- XP İlerlemesi: `320 / 500 XP — 180 kaldı`"],
        "level": ["**⭐ Seviye sistemi**", "- Seviye ayarları gösterildi."],
        "avatar": ["**🖼️ Avatar**", "- alex kullanıcısının avatarı gösterildi."],
        "userinfo": ["**👤 Kullanıcı bilgisi**", "- alex — katıldı: örnek tarih, roller: Üye"],
        "about": ["**🤖 Kumiho**", "- Sürüm ve sistem bilgisi gösterildi."],
        "suggest": ["**💡 Öneri**", "- Öneriniz öneri kanalında paylaşıldı."],
        "ticket": ["**🎫 Destek bileti**", "- Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak."],
        "giveaway": ["**🎉 Çekiliş**", "- Çekiliş başlatıldı; katılım için tepki bırakın."],
        "say": ["**💬 Mesaj**", "- Metniniz kanala gönderildi."],
        "8ball": ["**🎱 8-ball**", "- Topun cevabı: Evet."],
        "coinflip": ["**🪙 Yazı tura**", "- Sonuç: Yazı"],
        "rps": ["**✂️ Taş kâğıt makas**", "- Kazandınız!"],
        "trivia": ["**❓ Bilgi yarışması**", "- Doğru cevap! **+50** coin"],
        "cat": ["**🐱 Kedi**", "- Rastgele bir kedi görseli gönderildi."],
        "dog": ["**🐶 Köpek**", "- Rastgele bir köpek görseli gönderildi."],
        "meme": ["**😂 Meme**", "- Rastgele bir meme gönderildi."],
        "joke": ["**😄 Şaka**", "- Rastgele bir şaka gönderildi."],
        "fact": ["**📚 Bilgi**", "- Rastgele bir bilgi gönderildi."],
        "choose": ["**🎲 Seçim**", "- Seçildi: pizza"],
        "roll": ["**🎲 Zar**", "- **42** geldi."],
        "kayit": ["**📝 Kayıt**", "- Moderasyon kayıtları grubu; geçmiş için `kayit liste`, uyarılar için `kayit uyarilar` kullanın."],
        "giveaway start": ["**🎉 Çekiliş**", "- Katılmak için 🎉 tepkisine basın!", "- Ödül: **Nitro**", "- Bitiş: örnek tarih", "- Kazanan sayısı: **1**"],
        "giveaway end": ["**🎊 ÇEKİLİŞ SONA ERDİ**", "- Ödül: **Nitro**", "- Kazanan(lar): <@1003>", "- Katılımcı Sayısı: 12", "- 🎉 Tebrikler <@1003>! **Nitro** çekilişini kazandınız!"],
        "giveaway list": ["**🎊 Aktif Sunucu Çekilişleri**", "- Kanal: <#2001>", "- Bitiş: örnek tarih", "- `Mesaj ID: 88001`", "- Kazanan: 1"],
        "giveaway reroll": ["**🎉 Yeni Kazanan**", "- **Nitro** için yeni kazanan <@1003>."],
        "leaderboard xp": ["**🏆 XP Liderlik Tablosu**", "- **#1** mayasem — `1.250 XP`", "- **#2** alex — `980 XP`", "- **#3** deniz — `640 XP`"],
        "leaderboard voice": ["**🏆 Ses Süresi Liderlik Tablosu**", "- **#1** deniz — `12s 30dk`", "- **#2** alex — `9s 15dk`", "- **#3** mayasem — `7s 05dk`"],
        "wallet leaderboard": ["**🏆 Sunucu Zenginlik Sıralaması**", "- **#1** mayasem — `12.500` coin", "- **#2** alex — `2.000` coin", "- **#3** deniz — `900` coin"],
        "suggest channel": ["✅ **Öneri Kanalı Ayarlandı**", "- Öneri panosu artık <#2001> kanalı.", "- Kanal: <#2001>"],
        "suggest approve": ["✅ **Öneri Durumu Güncellendi**", "- Öneri #1 artık **✅ Onaylandı** olarak işaretli."],
        "suggest consider": ["✅ **Öneri Durumu Güncellendi**", "- Öneri #1 artık **🔵 Değerlendiriliyor** olarak işaretli."],
        "suggest deny": ["✅ **Öneri Durumu Güncellendi**", "- Öneri #1 artık **❌ Reddedildi** olarak işaretli."],
        "suggest send": ["**✅ Öneriniz Gönderildi**", "- Öneri #1 <#2001> kanalında yayınlandı. 👍 / 👎 ile oylayabilirsiniz."],
        "level reward_add": ["**Rol Ödülü Tanımlandı**", "- Seviye **10** ödülü <@&4003> olarak ayarlandı."],
        "level reward_remove": ["**Rol Ödülü Kaldırıldı**", "- Seviye **10** için tanımlı rol ödülü silindi."],
        "level reward_list": ["**Seviye Rol Ödülleri**", "- • **Seviye 10** ➡️ <@&4003>", "- • **Seviye 20** ➡️ <@&4002>"],
        "kayit liste": ["**📜 Mod Log — alex**", "- **warn** • 2026-12-01 12:00", "- › Yetkili: deniz • Hedef: <@1003>", "- › Sebep: örnek sebep", "- Boş durum: Hiçbir kayıt bulunamadı."],
        "kayit uyarilar": ["**📋 alex — Uyarılar (1 toplam)**", "- **#7** — örnek sebep", "- › Yetkili: deniz • 2026-12-01", "- Boş durum: Bu kullanıcının uyarısı yok."],
        "timeout timeout": ["**⏱️ Üyeye zaman aşımı uygulandı**", "- alex 10 dakika susturuldu. Sebep: örnek sebep"],
        "timeout untimeout": ["**⏱️ Zaman aşımı kaldırıldı**", "- alex tekrar konuşabilir."],
        "yetki liste": ["**🛡️ Özel Komut Yetkileri**", "- `ban`: <@&4002>", "- Boş durum: Bu sunucu için ayarlanmış özel bir komut yetkisi bulunmuyor."],
        "log set": ["✅ **Mod Log** kanalı başarıyla <#2003> olarak ayarlandı.", "- Tür: mod (Mod) → Kanal: #mod-log"],
        "form olustur": ["**✅ Form Oluşturuldu**", "- **Moderatör Alım Formu** formu başarıyla oluşturuldu. Formu göndermek için `/form mesaj` komutunu kullanın.", "- Form ID: `mod-1`", "- Soru Sayısı: 3", "- Hedef Kanal: <#2003>", "- Yayın Kanalı: <#2002>"],
        "form sil": ["**🗑️ Form Silindi**", "- `mod-1` ID'li form veritabanından kaldırıldı.", "- Form: `mod-1` — Moderatör Alım Formu"],
        "form mesaj": ["**✅ Form Mesajı Gönderildi**", "- `mod-1` ID'li formun butonu <#2002> kanalına gönderildi.", "- Form: Moderatör Alım Formu", "- Kanal: <#2002>"],
        "wallet deposit": ["**💰 Para Yatırıldı**", "- **500 coin** bankanıza yatırıldı.", "- 🏦 Banka: `1.250` coin", "- 🪙 Cüzdan: `750` coin"],
        "market buy": ["**🛒 Satın Alma Tamamlandı**", "- **Fishing Rod 🎣** satın alındı.", "- 🪙 Cüzdan: `750` coin"],
        "giveawaypanel": ["**🎉 Çekiliş Başlat**", "- Aşağıdaki butona tıklayın, süre ve ödülü formda yazın, onayın ve çekiliş başlasın. Komut veya süre biçimi yazmanız gerekmez.", "- Kanal: <#2001>"],
        "room-setup": ["**🎙️ Özel Ses Odası Kurulumu**", "- **Hızlı Kurulum** ile anında gerekli kategoriyi ve kanalı oluşturabilirsiniz.", "- Var olan bir ses kanalını ayarlamak için **Mevcut Kanalı Ayarla** butonunu kullanabilirsiniz.", "- Hızlı Kurulum: Kategori ve `➕ Oda Oluştur` hub kanalı otomatik oluşturulur.", "- Mevcut Kanal: Hazır bir ses kanalını hub olarak seçebilirsiniz.", "- ✅ Özel kurulum tamamlandı!"],
    },
    "en": {
        "ping": ["**🏓 Pong!**", "- Bot latency: `42 ms`"],
        "help": ["**❓ Help**", "- Command list and category selection opened."],
        "kick": ["**👢 Member kicked**", "- alex was kicked from the server. Reason: example reason"],
        "ban": ["**🔨 Member banned**", "- alex was banned from the server. Reason: example reason"],
        "softban": ["**🧹 Member soft-banned**", "- alex was banned and their recent messages were deleted."],
        "unban": ["**✅ Ban removed**", "- alex can join the server again."],
        "timeout": ["**⏱️ Member timed out**", "- alex was muted for 10 minutes. Reason: example reason"],
        "untimeout": ["**⏱️ Timeout removed**", "- alex can speak again."],
        "warn": ["**⚠️ Warning issued**", "- alex was warned. Total warnings: 1. Reason: example reason"],
        "warns": ["**⚠️ Warnings**", "- alex: 1 warning (example reason)"],
        "clearwarn": ["**✅ Warnings cleared**", "- alex's warnings were deleted."],
        "purge": ["**🧹 Cleanup complete**", "- 25 messages were deleted in #genel."],
        "nuke": ["**☢️ Channel recreated**", "- The #genel channel was deleted and recreated."],
        "slowmode": ["**⏳ Slowmode enabled**", "- Message interval in #genel is now 5 seconds."],
        "modpanel": ["**🛡️ Moderator Control Panel**", "- Button panel opened; actions pass through member selection and confirmation."],
        "modlogs": ["**📜 Moderation records**", "- Recent actions listed (kick/ban/warn)."],
        "setup": ["**⚙️ Kumiho System Setup Menu**", "- Pick a system to open its settings."],
        "language": ["**🌐 Language**", "- Your language preference was saved."],
        "tour": ["**🧭 Tour**", "- The step-by-step tour started."],
        "daily": ["**🎁 Daily Reward Claimed**", "- **500 coin** earned! Come back tomorrow for your next reward."],
        "wallet": ["**💰 alex Balance**", "- 🪙 Wallet: `1,250` coins", "- 🏦 Bank: `750` coins", "- 💰 Total: `2,000` coins"],
        "inventory": ["**🎒 Inventory**", "- 🗡️ Iron Sword x1"],
        "market": ["**🛒 Server Shop**", "- Buy gear, shields, perks and more.", "- Fishing Rod 🎣 — 500 coins (`ID: fishing_rod`)", "- Steel Pickaxe ⛏️ — 2,000 coins (`ID: pickaxe`)", "- Gold Bank Card 💳 — 3.000 coins (`ID: bank_card`)"],
        "pay": ["**💸 Payment sent**", "- The amount was transferred to the other user."],
        "work": ["**💼 Work complete**", "- You earned **+120** coins from your shift."],
        "leaderboard": ["**🏆 Leaderboard**", "- Usage: `/leaderboard xp` or `/leaderboard voice`"],
        "rank": ["**⭐ Level card**", "- alex — Level 4", "- XP Progress: `320 / 500 XP — 180 left`"],
        "level": ["**⭐ Level system**", "- Level settings shown."],
        "avatar": ["**🖼️ Avatar**", "- alex's avatar was shown."],
        "userinfo": ["**👤 User info**", "- alex — joined: example date, roles: Member"],
        "about": ["**🤖 Kumiho**", "- Version and system info shown."],
        "suggest": ["**💡 Suggestion**", "- Your suggestion was posted in the suggestion channel."],
        "ticket": ["**🎫 Support ticket**", "- Your ticket was created; the team will reply soon."],
        "giveaway": ["**🎉 Giveaway**", "- Giveaway started; react to enter."],
        "say": ["**💬 Message**", "- Your text was posted to the channel."],
        "8ball": ["**🎱 8-ball**", "- The ball says: Yes."],
        "coinflip": ["**🪙 Coin flip**", "- Result: Heads"],
        "rps": ["**✂️ Rock paper scissors**", "- You won!"],
        "trivia": ["**❓ Trivia**", "- Correct answer! **+50** coins"],
        "cat": ["**🐱 Cat**", "- A random cat image was sent."],
        "dog": ["**🐶 Dog**", "- A random dog image was sent."],
        "meme": ["**😂 Meme**", "- A random meme was sent."],
        "joke": ["**😄 Joke**", "- A random joke was sent."],
        "fact": ["**📚 Fact**", "- A random fact was sent."],
        "choose": ["**🎲 Choice**", "- Chosen: pizza"],
        "roll": ["**🎲 Roll**", "- Rolled **42**."],
        "kayit": ["**📝 Registration**", "- Moderation records group; use `kayit liste` for history and `kayit uyarilar` for warnings."],
        "giveaway start": ["**🎉 Giveaway**", "- React with 🎉 to enter!", "- **Prize:** **Nitro**", "- **Ends:** example date", "- **Winners:** **1**"],
        "giveaway end": ["**🎊 GIVEAWAY ENDED**", "**Prize:** **Nitro**", "**Winner(s):** <@1003>", "- Entrants: 12", "🎉 Congratulations <@1003>! You won the **Nitro** giveaway!"],
        "giveaway list": ["**🎊 Active Server Giveaways**", "- Channel: <#2001>", "- Ends: example date", "- `Message ID: 88001`", "- Winners: 1"],
        "giveaway reroll": ["**🎉 New Winner**", "- New winner for **Nitro**: <@1003>."],
        "leaderboard xp": ["**🏆 XP Leaderboard**", "- **#1** mayasem — `1,250 XP`", "- **#2** alex — `980 XP`", "- **#3** deniz — `640 XP`"],
        "leaderboard voice": ["**🏆 Voice Time Leaderboard**", "- **#1** deniz — `12h 30m`", "- **#2** alex — `9h 15m`", "- **#3** mayasem — `7h 05m`"],
        "wallet leaderboard": ["**🏆 Server Wealth Ranking**", "- **#1** mayasem — `12,500` coins", "- **#2** alex — `2,000` coins", "- **#3** deniz — `900` coins"],
        "suggest channel": ["✅ **Suggestion Channel Set**", "- The suggestion board is now the <#2001> channel.", "- Channel: <#2001>"],
        "suggest approve": ["✅ **Suggestion Status Updated**", "- Suggestion #1 is now marked as **✅ Approved**."],
        "suggest consider": ["✅ **Suggestion Status Updated**", "- Suggestion #1 is now marked as **🔵 Under Consideration**."],
        "suggest deny": ["✅ **Suggestion Status Updated**", "- Suggestion #1 is now marked as **❌ Rejected**."],
        "suggest send": ["**✅ Your Suggestion Was Sent**", "- Suggestion #1 was published in the <#2001> channel. You can vote with 👍 / 👎."],
        "level reward_add": ["**Role Reward Set**", "- The reward for level **10** was set to <@&4003>."],
        "level reward_remove": ["**Role Reward Removed**", "- The role reward defined for level **10** was deleted."],
        "level reward_list": ["**Level Role Rewards**", "- • **Level 10** ➡️ <@&4003>", "- • **Level 20** ➡️ <@&4002>"],
        "kayit liste": ["**📜 Mod Log — alex**", "- **warn** • 2026-12-01 12:00", "- › Moderator: deniz • Target: <@1003>", "- › Reason: example reason", "- Empty state: No records found."],
        "kayit uyarilar": ["**📋 alex — Warnings (1 total)**", "- **#7** — example reason", "- › Moderator: deniz • 2026-12-01", "- Empty state: This user has no warnings."],
        "timeout timeout": ["**⏱️ Member timed out**", "- alex was muted for 10 minutes. Reason: example reason"],
        "timeout untimeout": ["**⏱️ Timeout removed**", "- alex can speak again."],
        "yetki liste": ["**🛡️ Custom Command Permissions**", "- `ban`: <@&4002>", "- Empty state: There are no custom command permissions configured for this server."],
        "log set": ["✅ **Mod Log** channel successfully set to <#2003>.", "- Type: mod (Mod) → Channel: #mod-log"],
        "form olustur": ["**✅ Form Created**", "- The form **Moderator Application Form** was created successfully. Use `/form mesaj` to post the form.", "- Form ID: `mod-1`", "- Question Count: 3", "- Target Channel: <#2003>", "- Publish Channel: <#2002>"],
        "form sil": ["**🗑️ Form Deleted**", "- The form with ID `mod-1` was removed from the database.", "- Form: `mod-1` — Moderator Application Form"],
        "form mesaj": ["**✅ Form Message Sent**", "- The button for the form with ID `mod-1` was sent to the <#2002> channel.", "- Form: Moderator Application Form", "- Channel: <#2002>"],
        "wallet deposit": ["**💰 Money Deposited**", "- **500 coins** was deposited into your bank.", "- 🏦 Bank: `1,250` coins", "- 🪙 Wallet: `750` coins"],
        "market buy": ["**🛒 Purchase Complete**", "- **Fishing Rod 🎣** purchased.", "- 🪙 Wallet: `750` coins"],
        "giveawaypanel": ["**🎉 Start Giveaway**", "- Click the button below, enter the duration and prize in the form, confirm, and the giveaway starts. You don't need to type a command or duration format.", "- Channel: <#2001>"],
        "room-setup": ["**🎙️ Private Voice Room Setup**", "- Use **Quick Setup** to create the required category and channel instantly.", "- To configure an existing voice channel, use the **Set Existing Channel** button.", "- Quick Setup: The category and the `➕ Create Room` hub channel are created automatically.", "- Existing Channel: You can select a ready voice channel as the hub.", "- ✅ Custom setup complete!"],
    },
    "de": {
        "ping": ["**🏓 Pong!**", "- Bot-Latenz: `42 ms`"],
        "help": ["**❓ Hilfe**", "- Befehlsliste und Kategorieauswahl geöffnet."],
        "kick": ["**👢 Mitglied gekickt**", "- alex wurde vom Server gekickt. Grund: Beispielgrund"],
        "ban": ["**🔨 Mitglied gebannt**", "- alex wurde vom Server gebannt. Grund: Beispielgrund"],
        "softban": ["**🧹 Mitglied soft-gebannt**", "- alex wurde gebannt und seine letzten Nachrichten gelöscht."],
        "unban": ["**✅ Bann aufgehoben**", "- alex kann dem Server wieder beitreten."],
        "timeout": ["**⏱️ Mitglied stummgeschaltet**", "- alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund"],
        "untimeout": ["**⏱️ Stummschaltung aufgehoben**", "- alex kann wieder schreiben."],
        "warn": ["**⚠️ Verwarnung erteilt**", "- alex wurde verwarnt. Verwarnungen gesamt: 1. Grund: Beispielgrund"],
        "warns": ["**⚠️ Verwarnungen**", "- alex: 1 Verwarnung (Beispielgrund)"],
        "clearwarn": ["**✅ Verwarnungen gelöscht**", "- alex' Verwarnungen wurden gelöscht."],
        "purge": ["**🧹 Aufräumen fertig**", "- 25 Nachrichten wurden in #genel gelöscht."],
        "nuke": ["**☢️ Kanal neu erstellt**", "- Der Kanal #genel wurde gelöscht und neu erstellt."],
        "slowmode": ["**⏳ Langsamer Modus an**", "- Nachrichtenintervall in #genel jetzt 5 Sekunden."],
        "modpanel": ["**🛡️ Moderator-Kontrollpanel**", "- Button-Panel geöffnet; Aktionen laufen über Mitgliederauswahl und Bestätigung."],
        "modlogs": ["**📜 Moderationsprotokoll**", "- Aktuelle Aktionen gelistet (Kick/Bann/Verwarnung)."],
        "setup": ["**⚙️ Kumiho System-Einrichtungsmenü**", "- Wählen Sie ein System, um seine Einstellungen zu öffnen."],
        "language": ["**🌐 Sprache**", "- Ihre Spracheinstellung wurde gespeichert."],
        "tour": ["**🧭 Tour**", "- Die Schritt-für-Schritt-Tour wurde gestartet."],
        "daily": ["**🎁 Tagesbelohnung abgeholt**", "- **500 Münzen** verdient! Komm morgen für deine nächste Belohnung wieder."],
        "wallet": ["**💰 Guthaben von alex**", "- 🪙 Brieftasche: `1.250` Münzen", "- 🏦 Bank: `750` Münzen", "- 💰 Gesamt: `2.000` Münzen"],
        "inventory": ["**🎒 Inventar**", "- 🗡️ Eisenschwert x1"],
        "market": ["**🛒 Server-Shop**", "- Kaufe Ausrüstung, Schilde, Perks und mehr.", "- Fishing Rod 🎣 — 500 Münzen (`ID: fishing_rod`)", "- Steel Pickaxe ⛏️ — 2.000 Münzen (`ID: pickaxe`)", "- Gold Bank Card 💳 — 3.000 Münzen (`ID: bank_card`)"],
        "pay": ["**💸 Zahlung gesendet**", "- Der Betrag wurde an den anderen Nutzer überwiesen."],
        "work": ["**💼 Arbeit erledigt**", "- Sie haben **+120** Münzen verdient."],
        "leaderboard": ["**🏆 Rangliste**", "- Verwendung: `/leaderboard xp` oder `/leaderboard voice`"],
        "rank": ["**⭐ Level-Karte**", "- alex — Level 4", "- XP-Fortschritt: `320 / 500 XP — 180 übrig`"],
        "level": ["**⭐ Level-System**", "- Level-Einstellungen angezeigt."],
        "avatar": ["**🖼️ Avatar**", "- alex' Avatar wurde angezeigt."],
        "userinfo": ["**👤 Nutzerinfo**", "- alex — beigetreten: Beispieldatum, Rollen: Mitglied"],
        "about": ["**🤖 Kumiho**", "- Versions- und Systeminfo angezeigt."],
        "suggest": ["**💡 Vorschlag**", "- Ihr Vorschlag wurde im Vorschlagskanal gepostet."],
        "ticket": ["**🎫 Support-Ticket**", "- Ihr Ticket wurde erstellt; das Team antwortet bald."],
        "giveaway": ["**🎉 Verlosung**", "- Verlosung gestartet; reagieren Sie zur Teilnahme."],
        "say": ["**💬 Nachricht**", "- Ihr Text wurde in den Kanal gepostet."],
        "8ball": ["**🎱 8-Ball**", "- Die Kugel sagt: Ja."],
        "coinflip": ["**🪙 Münzwurf**", "- Ergebnis: Kopf"],
        "rps": ["**✂️ Schere Stein Papier**", "- Sie haben gewonnen!"],
        "trivia": ["**❓ Quiz**", "- Richtige Antwort! **+50** Münzen"],
        "cat": ["**🐱 Katze**", "- Ein zufälliges Katzenbild wurde gesendet."],
        "dog": ["**🐶 Hund**", "- Ein zufälliges Hundebild wurde gesendet."],
        "meme": ["**😂 Meme**", "- Ein zufälliges Meme wurde gesendet."],
        "joke": ["**😄 Witz**", "- Ein zufälliger Witz wurde gesendet."],
        "fact": ["**📚 Fakt**", "- Ein zufälliger Fakt wurde gesendet."],
        "choose": ["**🎲 Auswahl**", "- Gewählt: Pizza"],
        "roll": ["**🎲 Würfel**", "- **42** gewürfelt."],
        "kayit": ["**📝 Registrierung**", "- Moderationsprotokoll-Gruppe; `kayit liste` für Verlauf und `kayit uyarilar` für Verwarnungen."],
        "giveaway start": ["**🎉 Verlosung**", "- Reagiere mit 🎉, um teilzunehmen!", "- **Gewinn:** **Nitro**", "- **Endet:** Beispieldatum", "- **Gewinner:** **1**"],
        "giveaway end": ["**🎊 VERLOSUNG BEENDET**", "**Gewinn:** **Nitro**", "**Gewinner:** <@1003>", "- Teilnehmer: 12", "🎉 Herzlichen Glückwunsch <@1003>! Du hast die Verlosung um **Nitro** gewonnen!"],
        "giveaway list": ["**🎊 Aktive Server-Verlosungen**", "- Kanal: <#2001>", "- Endet: Beispieldatum", "- `Nachrichten-ID: 88001`", "- Gewinner: 1"],
        "giveaway reroll": ["**🎉 Neuer Gewinner**", "- Neuer Gewinner für **Nitro**: <@1003>."],
        "leaderboard xp": ["**🏆 XP-Rangliste**", "- **#1** mayasem — `1.250 XP`", "- **#2** alex — `980 XP`", "- **#3** deniz — `640 XP`"],
        "leaderboard voice": ["**🏆 Rangliste der Sprachzeit**", "- **#1** deniz — `12 Std. 30 Min.`", "- **#2** alex — `9 Std. 15 Min.`", "- **#3** mayasem — `7 Std. 05 Min.`"],
        "wallet leaderboard": ["**🏆 Server-Reichtumsrangliste**", "- **#1** mayasem — `12.500` Münzen", "- **#2** alex — `2.000` Münzen", "- **#3** deniz — `900` Münzen"],
        "suggest channel": ["✅ **Vorschlags-Kanal festgelegt**", "- Die Vorschlags-Tafel ist jetzt der Kanal <#2001>.", "- Kanal: <#2001>"],
        "suggest approve": ["✅ **Vorschlagsstatus aktualisiert**", "- Vorschlag #1 ist jetzt als **✅ Genehmigt** markiert."],
        "suggest consider": ["✅ **Vorschlagsstatus aktualisiert**", "- Vorschlag #1 ist jetzt als **🔵 Wird erwogen** markiert."],
        "suggest deny": ["✅ **Vorschlagsstatus aktualisiert**", "- Vorschlag #1 ist jetzt als **❌ Abgelehnt** markiert."],
        "suggest send": ["**✅ Dein Vorschlag wurde gesendet**", "- Vorschlag #1 wurde im Kanal <#2001> veröffentlicht. Du kannst mit 👍 / 👎 abstimmen."],
        "level reward_add": ["**Belohnungsrolle gesetzt**", "- Die Belohnung für Level **10** wurde auf <@&4003> gesetzt."],
        "level reward_remove": ["**Belohnungsrolle entfernt**", "- Die für Level **10** definierte Belohnungsrolle wurde gelöscht."],
        "level reward_list": ["**Level-Belohnungsrollen**", "- • **Level 10** ➡️ <@&4003>", "- • **Level 20** ➡️ <@&4002>"],
        "kayit liste": ["**📜 Mod-Log — alex**", "- **warn** • 2026-12-01 12:00", "- › Moderator: deniz • Ziel: <@1003>", "- › Grund: Beispielgrund", "- Leerzustand: Keine Einträge gefunden."],
        "kayit uyarilar": ["**📋 alex — Verwarnungen (1 gesamt)**", "- **#7** — Beispielgrund", "- › Moderator: deniz • 2026-12-01", "- Leerzustand: Dieser Benutzer hat keine Verwarnungen."],
        "timeout timeout": ["**⏱️ Mitglied stummgeschaltet**", "- alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund"],
        "timeout untimeout": ["**⏱️ Stummschaltung aufgehoben**", "- alex kann wieder schreiben."],
        "yetki liste": ["**🛡️ Benutzerdefinierte Befehlsberechtigungen**", "- `ban`: <@&4002>", "- Leerzustand: Für diesen Server sind keine benutzerdefinierten Befehlsberechtigungen konfiguriert."],
        "log set": ["✅ **Mod-Log**-Kanal erfolgreich auf <#2003> eingestellt.", "- Typ: mod (Mod) → Kanal: #mod-log"],
        "form olustur": ["**✅ Formular erstellt**", "- Das Formular **Moderator-Bewerbungsformular** wurde erfolgreich erstellt. Verwende `/form mesaj`, um das Formular zu posten.", "- Formular-ID: `mod-1`", "- Anzahl der Fragen: 3", "- Ziel-Kanal: <#2003>", "- Veröffentlichungs-Kanal: <#2002>"],
        "form sil": ["**🗑️ Formular gelöscht**", "- Das Formular mit der ID `mod-1` wurde aus der Datenbank entfernt.", "- Formular: `mod-1` — Moderator-Bewerbungsformular"],
        "form mesaj": ["**✅ Formular-Nachricht gesendet**", "- Die Schaltfläche für das Formular mit der ID `mod-1` wurde an den Kanal <#2002> gesendet.", "- Formular: Moderator-Bewerbungsformular", "- Kanal: <#2002>"],
        "wallet deposit": ["**💰 Geld eingezahlt**", "- **500 Münzen** wurden auf deine Bank eingezahlt.", "- 🏦 Bank: `1.250` Münzen", "- 🪙 Brieftasche: `750` Münzen"],
        "market buy": ["**🛒 Kauf abgeschlossen**", "- **Fishing Rod 🎣** gekauft.", "- 🪙 Brieftasche: `750` Münzen"],
        "giveawaypanel": ["**🎉 Verlosung starten**", "- Klicke auf die Schaltfläche unten, gib Dauer und Gewinn im Formular ein, bestätige, und die Verlosung startet. Du musst keinen Befehl oder ein Dauerformat eingeben.", "- Kanal: <#2001>"],
        "room-setup": ["**🎙️ Einrichtung privater Voice-Räume**", "- Verwende **Schnelleinrichtung**, um die erforderliche Kategorie und den Kanal sofort zu erstellen.", "- Um einen vorhandenen Voice-Kanal zu konfigurieren, verwende die Schaltfläche **Vorhandenen Kanal setzen**.", "- Schnelleinrichtung: Die Kategorie und der Hub-Kanal `➕ Raum erstellen` werden automatisch erstellt.", "- Vorhandener Kanal: Du kannst einen fertigen Voice-Kanal als Hub auswählen.", "- ✅ Benutzerdefinierte Einrichtung abgeschlossen!"],
    },
}

# Harness v4 (E3-13): alias sayfalar kanonik fixture'i paylassin.
# `warns` ayni govdeyi (`warns_prefix` -> `self.warns`) calistirir,
# `modlogs` ayni govdeyi (`kayit liste`) calistirir; iki ayri ornek
# render etmek yerine kanonik satirlar kopyalanir. `room-setup`'un
# slash karsiligi `oda-kurulum` da ayni paneli acar.
# Harness v5 (E4-22): form prefix kisayollari da ayni govdeleri
# calistirir (`form_create` -> `form_olustur.callback`,
# `form_delete` -> `form_sil.callback`,
# `form_send_message` -> `form_mesaji_gonder.callback`,
# Commands/forms.py:1428-1482); kanonik fixture paylasilir, sayfa
# jenerik cog sablonuna dusmez.
for _loc in RESULT_EXAMPLES:
    RESULT_EXAMPLES[_loc]["warns"] = list(RESULT_EXAMPLES[_loc]["kayit uyarilar"])
    RESULT_EXAMPLES[_loc]["modlogs"] = list(RESULT_EXAMPLES[_loc]["kayit liste"])
    RESULT_EXAMPLES[_loc]["oda-kurulum"] = list(RESULT_EXAMPLES[_loc]["room-setup"])
    RESULT_EXAMPLES[_loc]["form_create"] = list(RESULT_EXAMPLES[_loc]["form olustur"])
    RESULT_EXAMPLES[_loc]["form_delete"] = list(RESULT_EXAMPLES[_loc]["form sil"])
    RESULT_EXAMPLES[_loc]["form_send_message"] = list(RESULT_EXAMPLES[_loc]["form mesaj"])

# Cog kategorisine gore yerellesik sonuc sablonlari ({cmd} = nitelikli ad).
RESULT_TEMPLATES = {
    "tr": {
        "fun": ["**🎮 Sonuç**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "economy": ["**💰 Ekonomi**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "moderation": ["**🛡️ Moderasyon**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "setup": ["**⚙️ Kurulum**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "ticket": ["**🎫 Destek**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "level": ["**⭐ Seviye**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "form": ["**📋 Başvuru**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "giveaway": ["**🎉 Çekiliş**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "voice": ["**🎙️ Ses**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
        "generic": ["**✅ Sonuç**", "- `{cmd}` çalıştırıldı; sonuç gösterildi."],
    },
    "en": {
        "fun": ["**🎮 Result**", "- `{cmd}` ran; the result was shown."],
        "economy": ["**💰 Economy**", "- `{cmd}` ran; the result was shown."],
        "moderation": ["**🛡️ Moderation**", "- `{cmd}` ran; the result was shown."],
        "setup": ["**⚙️ Setup**", "- `{cmd}` ran; the result was shown."],
        "ticket": ["**🎫 Support**", "- `{cmd}` ran; the result was shown."],
        "level": ["**⭐ Level**", "- `{cmd}` ran; the result was shown."],
        "form": ["**📋 Application**", "- `{cmd}` ran; the result was shown."],
        "giveaway": ["**🎉 Giveaway**", "- `{cmd}` ran; the result was shown."],
        "voice": ["**🎙️ Voice**", "- `{cmd}` ran; the result was shown."],
        "generic": ["**✅ Result**", "- `{cmd}` ran; the result was shown."],
    },
    "de": {
        "fun": ["**🎮 Ergebnis**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "economy": ["**💰 Wirtschaft**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "moderation": ["**🛡️ Moderation**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "setup": ["**⚙️ Einrichtung**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "ticket": ["**🎫 Support**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "level": ["**⭐ Level**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "form": ["**📋 Bewerbung**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "giveaway": ["**🎉 Verlosung**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "voice": ["**🎙️ Sprache**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
        "generic": ["**✅ Ergebnis**", "- `{cmd}` wurde ausgeführt; das Ergebnis wurde gezeigt."],
    },
}

# Cog sablonu denylist'i (Harness v3 / E2-7): liste/history/sorgu turu
# komutlarda sablon "kaydedildi" iddiasi kuramaz; bu komutlara sablon
# hic uygulanmaz (el-fixture yoksa satir basilmaz).
_TEMPLATE_DENY_SUBSTRINGS = (
    "liste",
    "list",
    "uyarilar",
    "history",
    "modlogs",
    "modlog",
)

# Soru-cevap / sorgu komutlari (son token'a gore): bunlar da yanit/sorgu
# uretir, mutasyon sablonu uygulanmaz.
_TEMPLATE_DENY_TOKENS = frozenset(
    {
        "8ball",
        "choose",
        "coinflip",
        "cat",
        "dog",
        "fact",
        "joke",
        "meme",
        "roll",
        "rps",
        "trivia",
        "userinfo",
        "avatar",
        "rank",
        "about",
        "ping",
    }
)


def _template_denylisted(qualified_name):
    """Cog sablonunun uygulanmayacagi komut adi mi? (denylist)"""
    qname = (qualified_name or "").strip().lower()
    tokens = [tok for tok in re.split(r"[\s\-]+", qname) if tok]
    if any(tok in _TEMPLATE_DENY_TOKENS for tok in tokens):
        return True
    return any(
        deny in qname
        for deny in _TEMPLATE_DENY_SUBSTRINGS
    )


_COG_TEMPLATE_HINTS = (
    ("fun", ("fun",)),
    ("economy", ("econom", "wallet", "market", "farm", "gamble")),
    ("moderation", ("moderat", "settings", "permissions", "categorypermission")),
    ("setup", ("setup", "language")),
    ("ticket", ("ticket",)),
    ("level", ("level",)),
    ("form", ("form",)),
    ("giveaway", ("giveaway",)),
    ("voice", ("voice",)),
)


def result_example(locale, qualified_name, cog_name=None):
    """Komut icin statik ornek sonuc satirlari (fixture) — Harness v3.

    Eslesme kurallari (E2-6/E2-7):
    1. Yalnizca TAM nitelikli ad ("giveaway end") eslesebilir;
       ilk-token fallback ("giveaway end" -> "giveaway") KALDIRILDI.
    2. Alt-komut (cok kelimeli ad) icin el-yapimi fixture yoksa
       sonuc satiri BASILMAZ (`[]` doner) — yanlis komutun ornegi
       hic ornekten kotudur.
    3. Cog sablonu yalniz ust-duzey, denylist disi komutlarda ve
       notr metinle ("calistirildi; sonuc gosterildi") uygulanir;
       "kaydedildi" iddiasi sablonda asla yoktur.
    """
    examples = RESULT_EXAMPLES.get(locale) or RESULT_EXAMPLES["en"]
    templates = RESULT_TEMPLATES.get(locale) or RESULT_TEMPLATES["en"]
    qname = (qualified_name or "").strip()
    lines = examples.get(qname)
    if lines is not None:
        return list(lines)
    if " " in qname:
        return []
    if _template_denylisted(qname):
        return []
    cog_l = (cog_name or "").lower()
    for kind, hints in _COG_TEMPLATE_HINTS:
        if any(h in cog_l for h in hints):
            return [row.format(cmd=qname) for row in templates[kind]]
    return [row.format(cmd=qname) for row in templates["generic"]]


def capture_send(store):
    """ctx.send yerine gecen gonderme yakalayici (store'a kwargs ekler)."""

    async def _send(*args, **kwargs):
        kwargs.setdefault("_args", args)
        store.append(kwargs)
        return SimpleNamespace(id=4242)

    return _send


__all__ = [
    "BOT_USER_NAME",
    "ExecuteResult",
    "FAKE_LATENCY_SECONDS",
    "RESULT_EXAMPLES",
    "RESULT_TEMPLATES",
    "FakeChannel",
    "FakeDB",
    "FakeGuild",
    "FakeMember",
    "FakeRole",
    "FakeRow",
    "FakeReaction",
    "FakeSentMessage",
    "UYE2_ID",
    "capture_send",
    "make_example_server",
    "pin_fake_latency",
    "unpin_fake_latency",
    "result_example",
]
