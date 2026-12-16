import logging
import os
import re
import itertools
import oracledb

_UNSET = object()  # sentinel: "argument not supplied" for partial upserts



CUSTOM_COMMAND_COLUMNS = (
    "trigger_name",
    "response_text",
    "use_embed",
    "cooldown_seconds",
    "cooldown_scope",
    "required_role_id",
)

INTENT_METRIC_KINDS = frozenset(
    {"unknown_command", "help_hit", "help_miss", "invalid_argument"}
)

ANALYTICS_UNSET = object()

MEMBER_UPDATE_LOG_TOGGLE_COLUMNS = (
    "member_avatar_on",
    "member_nick_on",
    "thread_state_on",
)

# Canonical fresh-guild log-toggle set + default. Every ``*_on`` column
# of ``log_settings`` / ``db_log_settings`` defaults to ON (1) for a
# guild with no explicit choice: the GET settings payload reports an
# absent db row (and NULL values) as "on", ``log_db_event`` treats an
# absent row as on, ``_ensure_member_update_log_columns`` adds its
# columns DEFAULT 1 "like the other log toggles", and f.setup
# quick-setup turns every toggle on. Row-creation paths must write
# that default explicitly (see ``log_row_insert_sql``) instead of
# relying on schema defaults: a bare ``(guild_id)`` insert leaves the
# toggles NULL, which most bot readers (``== 1`` checks) treat as off
# while the panel displays on. Keep this list identical to
# ``TOGGLE_COLUMNS`` in web/api/main.py and the dashboard
# SETTINGS_MAP ids (pinned by tests/test_log_toggle_fresh_defaults.py).
LOG_TOGGLE_COLUMNS = (
    "msg_delete_on", "msg_edit_on", "ses_join_on", "ses_switch_on",
    "ses_stream_on", "ses_camera_on",
    "mod_role_on", "mod_channel_on", "mod_msg_on",
    "srv_update_on", "srv_emoji_on", "srv_role_on", "srv_perm_on",
    "warn_add_on", "warn_remove_on", "ticket_create_on",
    "ticket_close_on",
    "app_create_on", "app_accept_on", "app_reject_on",
    "invite_create_on", "invite_use_on",
    "role_add_on", "role_remove_on", "oda_create_on", "oda_delete_on",
    "oda_update_on",
    "member_avatar_on", "member_nick_on", "thread_state_on",
)


def log_row_insert_sql(table: str) -> str:
    """INSERT OR IGNORE creating a log row with canonical defaults.

    Lists every toggle column with literal ``1`` so a freshly created
    row *says* on in storage, matching the API payload default. The
    ``OR IGNORE`` keeps an existing row (including explicit user-off
    values) untouched. ``table`` is an internal constant only — never
    caller input — and is validated against the two log tables.
    """
    if table not in ("log_settings", "db_log_settings"):
        raise ValueError(f"not a log settings table: {table!r}")
    cols = ", ".join(LOG_TOGGLE_COLUMNS)
    marks = ", ".join("1" for _ in LOG_TOGGLE_COLUMNS)
    return f"INSERT OR IGNORE INTO {table} (guild_id, {cols}) VALUES (?, {marks})"


class DBRow(dict):
    def __init__(self, cols, vals):
        self.vals = vals
        lower_cols = [c.lower() if isinstance(c, str) else c for c in cols]
        super().__init__(zip(lower_cols, vals))

    def __getitem__(self, key):
        if isinstance(key, int):
            return self.vals[key]
        if isinstance(key, str):
            key_lower = key.lower()
            if super().__contains__(key_lower):
                return super().__getitem__(key_lower)
        return super().__getitem__(key)

    def get(self, key, default=None):
        if isinstance(key, int):
            if 0 <= key < len(self.vals):
                return self.vals[key]
            return default
        if isinstance(key, str):
            key_lower = key.lower()
            if super().__contains__(key_lower):
                return super().get(key_lower, default)
        return super().get(key, default)

    def __contains__(self, key):
        if isinstance(key, str):
            return super().__contains__(key.lower())
        return super().__contains__(key)

    # __iter__ is deliberately not overridden: the dict contract iterates
    # over keys (list(row) == list(row.keys())). Values are reached via
    # row.values() or index/key access.


class ExecuteResult:
    """Result of ``Database.execute()`` / ``executemany()``: only ``rowcount``.

    ``rowcount`` carries the driver semantics verbatim (see the oracledb
    4.x ``Cursor.rowcount`` docstring; sqlite3 follows the same contract):

    - INSERT / UPDATE / DELETE / MERGE: number of affected rows (>= 0).
      Economy's conditional balance updates (``... AND wallet >= ?``)
      rely only on this branch; 0 = condition did not hold (insufficient funds).
    - Other statements (DDL, PL/SQL blocks): always 0 on Oracle;
      -1 on sqlite (unknown). So never use rowcount as a success measure
      for non-DML statements.
    - SELECT: Oracle returns the number of rows fetched so far (usually
      0 right after execute); sqlite returns -1.

    The value is captured before the cursor closes and before commit: a
    closed Oracle cursor returns -1, so a late read would silently take
    the wrong branch (mistaken for insufficient funds).
    """

    __slots__ = ("rowcount",)

    def __init__(self, rowcount=-1):
        try:
            self.rowcount = int(rowcount)
        except (TypeError, ValueError):
            self.rowcount = -1

    def __repr__(self):
        return f"ExecuteResult(rowcount={self.rowcount})"


from dotenv import load_dotenv

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
load_dotenv()

log = logging.getLogger(__name__)

WALLET_DIR = os.getenv("KUMIHO_WALLET_DIR") or os.path.join(os.path.dirname(__file__), "wallet")

FLOW_EXECUTION_RETENTION_DEFAULT_DAYS = 90
# FLOW13-RETENTION (P06-F5): channel_message_stats rows are bounded by
# (guild, channel, user) triples, so storage stays small and the prune
# criterion is staleness, not volume: a row whose updated_at (last
# counted message in that channel) is over a year old only keeps a
# ghost in the all-time rankings (P27-2). 365 keeps a full year of
# seasonality for the cumulative totals the {prefix}analytics command
# promises, while eventually dropping abandoned members/channels.
FLOW_STATS_RETENTION_DEFAULT_DAYS = 365
# db_event_logs is append-only and its details can carry deleted/edited
# message content, so it needs a privacy bound (P06-F5); but it is also
# the human moderation audit trail, where appeals routinely reference
# incidents many months later -- the 90d flow-audit window is too short
# for that cadence. 365 caps content retention at one year.
FLOW_LOG_RETENTION_DEFAULT_DAYS = 365


def _retention_days_from_env(env, key, default) -> int:
    """Shared knob parser: unset/invalid -> ``default``; <= 0 -> 0 (off)."""
    env = os.environ if env is None else env
    raw = env.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return max(0, int(str(raw).strip()))
    except (TypeError, ValueError):
        return default


def flow_execution_retention_days(env=None) -> int:
    """Retention window (days) for the flow_executions audit table.

    ``FLOW_EXECUTION_RETENTION_DAYS``: unset/invalid -> 90 (house
    default); ``0`` or negative -> 0, meaning retention is off
    (unlimited). Resolved per call so operators/tests can change it
    without reimporting; the only caller is the startup prune in
    ``Database.init``.
    """
    return _retention_days_from_env(
        env, "FLOW_EXECUTION_RETENTION_DAYS", FLOW_EXECUTION_RETENTION_DEFAULT_DAYS
    )


def channel_stats_retention_days(env=None) -> int:
    """Retention window (days) for channel_message_stats rows.

    ``FLOW_STATS_RETENTION_DAYS``: unset/invalid -> 365 (see the
    default's rationale by ``FLOW_STATS_RETENTION_DEFAULT_DAYS``);
    ``0``/negative -> 0 (off, true all-time cumulative counters).
    """
    return _retention_days_from_env(
        env, "FLOW_STATS_RETENTION_DAYS", FLOW_STATS_RETENTION_DEFAULT_DAYS
    )


def db_event_log_retention_days(env=None) -> int:
    """Retention window (days) for db_event_logs rows.

    ``FLOW_LOG_RETENTION_DAYS``: unset/invalid -> 365 (see the
    default's rationale by ``FLOW_LOG_RETENTION_DEFAULT_DAYS``);
    ``0``/negative -> 0 (off, logs kept indefinitely).
    """
    return _retention_days_from_env(
        env, "FLOW_LOG_RETENTION_DAYS", FLOW_LOG_RETENTION_DEFAULT_DAYS
    )

TABLE_PRIMARY_KEYS = {
    "private_voice_hubs": ["guild_id"],
    "custom_forms": ["guild_id", "form_id"],
    "form_admin_roles": ["guild_id"],
    "ragepoints": ["guild_id", "user_id"],
    "level_rewards": ["guild_id", "level"],
    "level_reward_settings": ["guild_id"],
    "suggestion_config": ["guild_id"],
    "suggestion_vote_counts": ["guild_id", "suggestion_id"],
    "suggestion_votes": ["guild_id", "suggestion_id", "user_id"],
    "private_voice_settings": ["user_id"],
    "command_permissions": ["guild_id", "command_name"],
    "roles": ["guild_id", "role_id"],
    "user_cache": ["user_id"],
    "channel_cache": ["channel_id"],
    "ticket_settings": ["guild_id"],
    "ticket_archive": ["guild_id", "ticket_id"],
    "ticket_reminders": ["guild_id", "ticket_id"],
    "ticket_depth_settings": ["guild_id"],
    "welcome_card_tokens": ["token_value"],
    "log_settings": ["guild_id"],
    "db_log_settings": ["guild_id"],
    "join_gate_settings": ["guild_id"],
    "join_gate_holds": ["guild_id", "user_id"],
    "join_verify_pending": ["guild_id", "user_id"],
    "level_settings": ["guild_id"],
    "levels": ["user_id", "guild_id"],
    "saved_roles": ["user_id", "guild_id", "role_id"],
    "temp_bans": ["guild_id", "user_id"],
    "eco_bans": ["user_id", "guild_id"],
    "level_ignores": ["guild_id", "channel_id"],
    "user_current_roles": ["guild_id", "user_id", "role_id"],
    "user_preferences": ["user_id"],
    "guild_preferences": ["guild_id"],
    "voice_role_settings": ["guild_id"],
    "voice_roles": ["guild_id", "channel_id", "role_id"],
    "ticket_pre_forms": ["guild_id", "category_id"],
    "ticket_autoclose_reminders": ["guild_id", "ticket_id"],
    "custom_commands": ["guild_id", "trigger_name"],
    "flow_rules": ["rule_id"],
    "flow_rule_graphs": ["rule_id"],
    "flow_executions": ["execution_id"],
    "intent_metric_counters": ["metric_kind", "metric_key"],
    "guild_string_overrides": ["guild_id", "string_key"],
    "channel_message_stats": ["guild_id", "channel_id", "user_id"],
    "activity_role_settings": ["guild_id"],
    "activity_role_grants": ["guild_id", "user_id", "role_id"],
    "rep_events": ["guild_id", "giver_id", "target_id", "given_at_epoch"],
    "rep_rewards": ["guild_id", "min_rep"],
    "flow_reward_ledger": ["ledger_id"],
    "flow_guard_state": ["state_key"],
    "flow_command_allowlist": ["allow_id"],
    "flow_voice_day_totals": ["guild_id", "user_id", "day"],
}

def _split_sql_segments(query: str):
    """
    Splits a query into (text, is_protected) segments.

    Protected segments: single-quoted string literals ('' escape),
    double-quoted identifiers ("" escape), and SQL comments (-- and
    /* */). Transforms apply only to unprotected segments, so literal
    contents like '%?%', 'level', 'LIMIT 10' stay intact and a '?' inside
    a literal does not shift bind numbering.
    Oracle q-escape (q'[...]') is not supported; the repo has no such use.
    """
    segments = []
    n = len(query)
    i = 0
    code_start = 0
    while i < n:
        ch = query[i]
        end = None
        if ch in ("'", '"'):
            j = i + 1
            while j < n:
                if query[j] == ch:
                    if j + 1 < n and query[j + 1] == ch:
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            end = j
        elif ch == "-" and i + 1 < n and query[i + 1] == "-":
            nl = query.find("\n", i)
            end = n if nl == -1 else nl
        elif ch == "/" and i + 1 < n and query[i + 1] == "*":
            close = query.find("*/", i + 2)
            end = n if close == -1 else close + 2
        if end is not None:
            if code_start < i:
                segments.append((query[code_start:i], False))
            segments.append((query[i:end], True))
            i = end
            code_start = i
        else:
            i += 1
    if code_start < n:
        segments.append((query[code_start:], False))
    return segments


def _apply_outside_literals(query: str, func) -> str:
    """Apply func only to segments outside literals/identifiers/comments."""
    return "".join(
        text if protected else func(text)
        for text, protected in _split_sql_segments(query)
    )


def _code_only(query: str) -> str:
    """Code segments only; used by branch-trigger checks."""
    return "".join(
        text for text, protected in _split_sql_segments(query) if not protected
    )


def _split_top_level_commas(text: str) -> list:
    """Split on top-level commas; commas inside protected segments/parens do not split."""
    parts = []
    cur = ""
    depth = 0
    for seg, protected in _split_sql_segments(text):
        if protected:
            cur += seg
            continue
        for ch in seg:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            if ch == "," and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                cur += ch
    parts.append(cur)
    return parts


def _mask_protected(text: str) -> str:
    """Replace protected-segment characters with spaces (positions preserved)."""
    return "".join(
        "".join("\n" if c == "\n" else " " for c in seg) if protected else seg
        for seg, protected in _split_sql_segments(text)
    )


def _extract_balanced_group(text: str, open_index: int):
    """
    Return the inside of the balanced group starting at '(' at open_index:
    (inner_text, index_after_closing_paren) or None.

    Depth is counted only in unprotected segments; parens inside a
    literal/identifier/comment do not cut the group. Returns None when
    no closing paren is found (unbalanced) — the caller then leaves the
    query untranslated.
    """
    if open_index < 0 or open_index >= len(text) or text[open_index] != "(":
        return None
    depth = 0
    offset = 0
    for seg, protected in _split_sql_segments(text):
        seg_start = offset
        offset += len(seg)
        if protected or offset <= open_index:
            continue
        start = max(seg_start, open_index) - seg_start
        for i in range(start, len(seg)):
            if seg[i] == "(":
                depth += 1
            elif seg[i] == ")":
                depth -= 1
                if depth == 0:
                    close_index = seg_start + i
                    return text[open_index + 1 : close_index], close_index + 1
    return None


def _flow_actor_state_key(guild_id, rule_id, actor_id) -> str:
    """flow_guard_state primary key for one actor cooldown stamp."""
    return f"a:{guild_id}:{rule_id}:{actor_id}"


def _flow_breaker_state_key(guild_id, rule_id) -> str:
    """flow_guard_state primary key for one breaker snapshot."""
    return f"b:{guild_id}:{rule_id}"


class Database:
    """
    Async connection-pool wrapper for Oracle Autonomous Database.
    """

    def __init__(self) -> None:
        self.pool: oracledb.AsyncConnectionPool | None = None
        # oracledb pools have no direct "is open" equivalent
        # (``pool.opened`` is the number of open *connections*), so we track the state ourselves.
        self._pool_open: bool = False

    @property
    def user_db(self):
        return self

    @property
    def admin_db(self):
        return self

    async def init(self, ensure_schema: bool = True) -> None:
        """Create the Oracle DB connection pool.

        Idempotent: does not recreate an already-open pool, rebuilds a closed one.
        ``ensure_schema=False`` runs no DDL (ALTER TABLE) on the schema; used
        so tests stay read-only against the live database.
        """
        if self._pool_open and self.pool is not None:
            return

        log.info("Starting Oracle DB connection pool...")
        # Clear any leftover closed pool object (prevents DPY-1002)
        self.pool = None
        self._pool_open = False

        load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
        load_dotenv()

        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        dsn = os.getenv("DB_DSN")

        # Connect in thin mode only
        try:
            self.pool = oracledb.create_pool_async(
                user=user,
                password=password,
                dsn=dsn,
                min=2,
                max=20,
                increment=2,
                config_dir=WALLET_DIR,
                wallet_location=WALLET_DIR,
                wallet_password=password
            )
            log.info("Oracle Autonomous DB connection pool created successfully!")
            self._pool_open = True
            if ensure_schema:
                await self._ensure_channel_cache_columns()
                await self._ensure_i18n_tables()
                await self._ensure_welcome_settings()
                await self._ensure_welcome_card_token_table()
                await self._ensure_role_menu_tables()
                await self._ensure_join_gate_tables()
                await self._ensure_starboard_tables()
                await self._ensure_anti_nuke_table()
                await self._ensure_invite_tables()
                await self._ensure_suggestion_log_column()
                await self._ensure_ticket_depth_tables()
                await self._ensure_voice_role_tables()
                await self._ensure_suggestion_vote_tables()
                await self._ensure_server_snapshot_table()
                await self._ensure_ticket_g9r_tables()
                await self._ensure_custom_command_tables()
                await self._ensure_flow_tables()
                # FLOW12-EXEC-RETAIN: bounded retention for the
                # append-only flow_executions audit table (sole
                # delete path). Runs here, in the startup
                # ensure_schema series with the other _ensure_*
                # calls -- request-path inits (ensure_schema=False)
                # never prune. Never raises: a failed prune must
                # not block startup (house _ensure contract).
                # FLOW_EXECUTION_RETENTION_DAYS=0 disables it.
                try:
                    _pruned = await self.prune_old_flow_executions()
                    if _pruned:
                        log.info(
                            "flow_executions retention prune deleted %d old row(s).",
                            _pruned,
                        )
                except Exception as e:
                    log.error("flow_executions retention prune failed: %s", e)
                # FLOW13-RETENTION (P06-F5): same startup pattern for
                # the other two unbounded tables. db_event_logs is
                # pruned here, alongside the executions prune;
                # channel_message_stats runs just after
                # _ensure_analytics_tables below so a first-boot DB
                # (table just created there) cannot error the DELETE.
                # FLOW_LOG_RETENTION_DAYS=0 disables the log prune.
                try:
                    _pruned_logs = await self.prune_old_db_event_logs()
                    if _pruned_logs:
                        log.info(
                            "db_event_logs retention prune deleted %d old row(s).",
                            _pruned_logs,
                        )
                except Exception as e:
                    log.error("db_event_logs retention prune failed: %s", e)
                await self._ensure_intent_metric_tables()
                await self._ensure_guild_string_overrides()
                await self._ensure_analytics_tables()
                # FLOW_STATS_RETENTION_DAYS=0 disables the stats prune.
                try:
                    _pruned_stats = await self.prune_old_channel_stats()
                    if _pruned_stats:
                        log.info(
                            "channel_message_stats retention prune deleted %d old row(s).",
                            _pruned_stats,
                        )
                except Exception as e:
                    log.error("channel_message_stats retention prune failed: %s", e)
                await self._ensure_rep_tables()
                await self._ensure_level_reward_settings()
                await self._ensure_member_update_log_columns()
        except Exception as e:
            self.pool = None
            self._pool_open = False
            log.error(f"Oracle DB Connection Error: {e}")
            raise

    def is_pool_open(self) -> bool:
        """Is the pool really usable? (False for None or a closed pool)"""
        return self.pool is not None and self._pool_open

    async def _ensure_channel_cache_columns(self) -> None:
        """Add channel_cache.deleted_at/channel_type when missing. Idempotent."""
        try:
            await self.execute("ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)")
            log.info("channel_cache.deleted_at column added.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error(f"channel_cache.deleted_at could not be added: {e}")
        try:
            await self.execute("ALTER TABLE channel_cache ADD (channel_type NUMBER(2))")
            log.info("channel_cache.channel_type column added.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error(f"channel_cache.channel_type could not be added: {e}")

    async def _ensure_i18n_tables(self) -> None:
        """Create the i18n preference tables when missing. Idempotent.

        Copies the ``_ensure_channel_cache_columns`` pattern: attempt the
        CREATE TABLE, swallow ORA-00955 ("name is already used"), log any
        other error, and never raise -- a missing i18n table must not block
        bot startup (locale resolution falls back to ``en``). Oracle has no
        ``IF NOT EXISTS`` for CREATE TABLE, so the error is the guard.
        """
        ddl_statements = (
            (
                "user_preferences",
                "CREATE TABLE user_preferences "
                "(user_id VARCHAR2(20) PRIMARY KEY, locale VARCHAR2(10) NOT NULL, "
                "locale_source VARCHAR2(10) DEFAULT 'explicit' NOT NULL, "
                "locale_prompt_seen_at TIMESTAMP NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
            (
                "guild_preferences",
                "CREATE TABLE guild_preferences "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "default_locale VARCHAR2(10) DEFAULT 'en', "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_i18n_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)

    async def _ensure_welcome_settings(self) -> None:
        """Create the per-guild welcome settings table when missing.

        Idempotent, copies ``_ensure_i18n_tables``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (welcome flow falls back to the fixed text /
        automatic channel). This runs only from ``connect()``; no
        schema change is applied to a live DB by hand here.
        """
        ddl = (
            "CREATE TABLE welcome_settings "
            "(guild_id VARCHAR2(20) PRIMARY KEY, "
            "welcome_channel_id VARCHAR2(20) NULL, "
            "welcome_message VARCHAR2(1000) NULL, "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)"
        )
        try:
            await self.execute(ddl)
            log.info("welcome_settings table created by _ensure_welcome_settings.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("welcome_settings table could not be created: %s", e)

    async def _ensure_welcome_card_token_table(self) -> None:
        """Create the welcome-card one-time-token table when missing.

        Idempotent, copies ``_ensure_welcome_settings``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (the Discord upload then reports its generic
        failure instead). DDL lives in ``core.welcome_card`` next to the
        mint/consume helpers that share it with the web API. Runs only
        from ``connect()``.
        """
        from core.welcome_card import TOKEN_TABLE_DDL

        try:
            await self.execute(TOKEN_TABLE_DDL)
            log.info("welcome_card_tokens table created by _ensure_welcome_card_token_table.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("welcome_card_tokens table could not be created: %s", e)

    async def get_welcome_settings(self, guild_id) -> tuple[str | None, str | None] | None:
        """Return ``(welcome_channel_id, welcome_message)`` or None if unset."""
        row = await self.fetchone(
            "SELECT welcome_channel_id, welcome_message FROM welcome_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            channel_id = row["welcome_channel_id"]
            message = row["welcome_message"]
        except (KeyError, IndexError, TypeError):
            channel_id = row[0]
            message = row[1]
        return (
            str(channel_id) if channel_id is not None else None,
            str(message) if message is not None else None,
        )

    async def set_welcome_settings(self, guild_id, channel_id=None, message=None) -> None:
        """Upsert a guild's welcome settings (INSERT OR REPLACE -> MERGE).

        Empty/blank values are stored as NULL, which the welcome flow
        treats exactly like "no setting" (fixed text / automatic channel).
        """
        channel_value = str(channel_id) if channel_id not in (None, "") else None
        text = str(message).strip() if message is not None else ""
        message_value = text if text else None
        await self.execute(
            "INSERT OR REPLACE INTO welcome_settings "
            "(guild_id, welcome_channel_id, welcome_message, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), channel_value, message_value,
        )

    async def _ensure_role_menu_tables(self) -> None:
        """Create the role-menu and join auto-role tables when missing.

        Idempotent, copies ``_ensure_i18n_tables``: each CREATE TABLE is
        attempted and ORA-00955 ("name is already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (role menus fall back to "not found").
        Tables: ``role_menus`` (one published panel per row),
        ``role_menu_roles`` (the roles offered by that panel) and
        ``guild_auto_role`` (at most one auto-role per guild).
        """
        ddl_statements = (
            (
                "role_menus",
                "CREATE TABLE role_menus "
                "(menu_id VARCHAR2(32) PRIMARY KEY, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "channel_id VARCHAR2(20) NULL, "
                "message_id VARCHAR2(20) NULL, "
                "menu_mode VARCHAR2(10) DEFAULT 'select' NOT NULL, "
                "created_by VARCHAR2(20) NULL, "
                "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
            (
                "role_menu_roles",
                "CREATE TABLE role_menu_roles "
                "(menu_id VARCHAR2(32) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "role_id VARCHAR2(20) NOT NULL, "
                "PRIMARY KEY (menu_id, role_id))",
            ),
            (
                "guild_auto_role",
                "CREATE TABLE guild_auto_role "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "role_id VARCHAR2(20) NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_role_menu_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)

    async def create_role_menu(self, menu_id, guild_id, channel_id, message_id, mode, created_by, role_ids) -> None:
        """Store one published role-menu panel and the roles it offers."""
        await self.execute(
            "INSERT INTO role_menus "
            "(menu_id, guild_id, channel_id, message_id, menu_mode, created_by) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            str(menu_id), str(guild_id),
            str(channel_id) if channel_id is not None else None,
            str(message_id) if message_id is not None else None,
            str(mode or "select"), str(created_by) if created_by is not None else None,
        )
        rows = [(str(menu_id), str(guild_id), str(r)) for r in role_ids or []]
        if rows:
            await self.executemany(
                "INSERT INTO role_menu_roles (menu_id, guild_id, role_id) VALUES (?, ?, ?)",
                rows,
            )

    async def get_role_menu(self, menu_id, guild_id):
        """Return the menu dict (with ``role_ids``) or None when unknown.

        Canonical column is ``menu_mode`` (DDL + ``create_role_menu``
        INSERT agree; bare ``mode`` is reserved on Oracle). Legacy
        rows/tables keyed by the old ``mode`` name are dual-read: the
        SELECT falls back to the old column, and row parsing falls
        back to the old dict key -- no data migration needed. The
        returned dict carries both ``menu_mode`` (canonical) and
        ``mode`` (historical alias existing readers use), same value.
        """
        try:
            row = await self.fetchone(
                "SELECT menu_id, guild_id, channel_id, message_id, menu_mode "
                "FROM role_menus WHERE menu_id=? AND guild_id=?",
                str(menu_id), str(guild_id),
            )
        except Exception:
            # Legacy table predating the mode->menu_mode rename (only
            # possible on sqlite dev DBs; the Oracle CREATE failed
            # outright back then). Re-raise if that fails too.
            row = await self.fetchone(
                "SELECT menu_id, guild_id, channel_id, message_id, mode "
                "FROM role_menus WHERE menu_id=? AND guild_id=?",
                str(menu_id), str(guild_id),
            )
        if row is None:
            return None

        def _field(key, idx):
            try:
                return row[key]
            except (KeyError, IndexError, TypeError):
                return row[idx]

        # Dual-read: canonical menu_mode first, legacy mode key, then
        # positional (tuple rows / DBRow int access).
        mode_value = None
        for _key in ("menu_mode", "mode"):
            try:
                mode_value = row[_key]
            except (KeyError, IndexError, TypeError):
                continue
            if mode_value is not None:
                break
        if mode_value is None:
            try:
                mode_value = row[4]
            except (KeyError, IndexError, TypeError):
                mode_value = None
        mode = str(mode_value or "select")
        menu = {
            "menu_id": str(_field("menu_id", 0)),
            "guild_id": str(_field("guild_id", 1)),
            "channel_id": str(_field("channel_id", 2)) if _field("channel_id", 2) is not None else None,
            "message_id": str(_field("message_id", 3)) if _field("message_id", 3) is not None else None,
            "mode": mode,
            "menu_mode": mode,
        }
        role_rows = await self.fetchall(
            "SELECT role_id FROM role_menu_roles WHERE menu_id=? AND guild_id=?",
            str(menu_id), str(guild_id),
        )
        role_ids = []
        for r in role_rows or []:
            try:
                role_ids.append(str(r["role_id"]))
            except (KeyError, IndexError, TypeError):
                role_ids.append(str(r[0]))
        menu["role_ids"] = role_ids
        return menu

    async def list_role_menus(self, guild_id) -> list:
        """Return every role menu stored for one guild, by menu_id.

        Read accessor for the web panel (GET
        /api/settings/role-menus/{guild_id}); each entry has exactly
        the ``get_role_menu`` shape (menu_id/guild_id/channel_id/
        message_id/mode/menu_mode/role_ids), so the canonical
        ``menu_mode`` column and the legacy dual-read stay in one
        place. No menu_id/role rows from other guilds are returned.
        """
        rows = await self.fetchall(
            "SELECT menu_id FROM role_menus WHERE guild_id=? ORDER BY menu_id",
            str(guild_id),
        )
        menus = []
        for row in rows or []:
            try:
                menu_id = row["menu_id"]
            except (KeyError, IndexError, TypeError):
                menu_id = row[0]
            menu = await self.get_role_menu(menu_id, guild_id)
            if menu is not None:
                menus.append(menu)
        return menus

    async def update_role_menu(self, menu_id, guild_id, role_ids, menu_mode):
        """Replace one menu's mode + offered roles (guild-scoped).

        Edit-in-place accessor for the web edit queue: updates
        ``menu_mode`` and rewrites the ``role_menu_roles`` rows for
        exactly ``(menu_id, guild_id)``. ``channel_id``/``message_id``
        are never touched (moving a panel means delete + republish).
        No-op returning ``False`` when no menu with that id exists in
        the guild; returns ``True`` when the stored row was updated.
        Existence is probed via ``get_role_menu`` because ``rowcount``
        is not a reliable success measure across sqlite/Oracle drivers.
        """
        existing = await self.get_role_menu(menu_id, guild_id)
        if existing is None:
            return False
        await self.execute(
            "UPDATE role_menus SET menu_mode=? WHERE menu_id=? AND guild_id=?",
            str(menu_mode or "select"), str(menu_id), str(guild_id),
        )
        await self.execute(
            "DELETE FROM role_menu_roles WHERE menu_id=? AND guild_id=?",
            str(menu_id), str(guild_id),
        )
        rows = [(str(menu_id), str(guild_id), str(r)) for r in role_ids or []]
        if rows:
            await self.executemany(
                "INSERT INTO role_menu_roles (menu_id, guild_id, role_id) VALUES (?, ?, ?)",
                rows,
            )
        return True

    async def set_guild_auto_role(self, guild_id, role_id) -> None:
        """Upsert the guild's single join auto-role; None stores NULL (off)."""
        await self.execute(
            "INSERT OR REPLACE INTO guild_auto_role "
            "(guild_id, role_id, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
            str(guild_id), str(role_id) if role_id is not None else None,
        )

    async def get_guild_auto_role(self, guild_id):
        """Return the guild's join auto-role id, or None when unset/off."""
        row = await self.fetchone(
            "SELECT role_id FROM guild_auto_role WHERE guild_id=?", str(guild_id)
        )
        if row is None:
            return None
        try:
            value = row["role_id"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return str(value) if value is not None else None

    async def _ensure_join_gate_tables(self) -> None:
        """Create the join gate tables when missing (GAP-2 first slice).

        Idempotent, copies ``_ensure_welcome_settings``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any other
        error is logged and never raised -- a missing table must not block
        startup (the gate then fails open and every join proceeds exactly
        as before the feature existed).
        """
        ddl_statements = (
            "CREATE TABLE join_gate_settings "
            "(guild_id VARCHAR2(20) PRIMARY KEY, "
            "enabled NUMBER(1) DEFAULT 0 NOT NULL, "
            "min_account_age_days NUMBER(10) DEFAULT 0 NOT NULL, "
            "block_default_avatar NUMBER(1) DEFAULT 0 NOT NULL, "
            "name_patterns VARCHAR2(2000) NULL, "
            "action VARCHAR2(10) DEFAULT 'hold' NOT NULL, "
            "spike_enabled NUMBER(1) DEFAULT 0 NOT NULL, "
            "spike_threshold NUMBER(10) DEFAULT 5 NOT NULL, "
            "spike_window_seconds NUMBER(10) DEFAULT 60 NOT NULL, "
            "spike_pause_seconds NUMBER(10) DEFAULT 300 NOT NULL, "
            "hold_role_id VARCHAR2(20) NULL, "
            "paused_until_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "verify_enabled NUMBER(1) DEFAULT 0 NOT NULL, "
            "verify_channel_id VARCHAR2(20) NULL, "
            "verified_role_id VARCHAR2(20) NULL, "
            "verify_hold_seconds NUMBER(10) DEFAULT 86400 NOT NULL, "
            "verify_remind_seconds NUMBER(10) DEFAULT 3600 NOT NULL, "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            "CREATE TABLE join_gate_holds "
            "(guild_id VARCHAR2(20) NOT NULL, "
            "user_id VARCHAR2(20) NOT NULL, "
            "username VARCHAR2(100) NULL, "
            "reasons VARCHAR2(500) NULL, "
            "created_at_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "PRIMARY KEY (guild_id, user_id))",
            "CREATE TABLE join_verify_pending "
            "(guild_id VARCHAR2(20) NOT NULL, "
            "user_id VARCHAR2(20) NOT NULL, "
            "username VARCHAR2(100) NULL, "
            "channel_id VARCHAR2(20) NULL, "
            "message_id VARCHAR2(20) NULL, "
            "created_at_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "deadline_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "reminded_at_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "PRIMARY KEY (guild_id, user_id))",
        )
        for ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("join gate table created by _ensure_join_gate_tables.")
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("join gate table could not be created: %s", e)
        # Idempotent column migration for settings rows created before
        # the verification slice (copies _ensure_suggestion_log_column).
        alter_statements = (
            "ALTER TABLE join_gate_settings ADD (verify_enabled NUMBER(1) DEFAULT 0 NOT NULL)",
            "ALTER TABLE join_gate_settings ADD (verify_channel_id VARCHAR2(20))",
            "ALTER TABLE join_gate_settings ADD (verified_role_id VARCHAR2(20))",
            "ALTER TABLE join_gate_settings ADD (verify_hold_seconds NUMBER(10) DEFAULT 86400 NOT NULL)",
            "ALTER TABLE join_gate_settings ADD (verify_remind_seconds NUMBER(10) DEFAULT 3600 NOT NULL)",
        )
        for ddl in alter_statements:
            try:
                await self.execute(ddl)
                log.info("join gate verification column added by _ensure_join_gate_tables.")
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("join gate verification column could not be added: %s", e)

    async def get_join_gate_settings(self, guild_id):
        """Return the guild's JoinGateSettings, or None when no row exists."""
        from core.join_gate import JoinGateSettings

        row = await self.fetchone(
            "SELECT * FROM join_gate_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        settings = JoinGateSettings.from_row(row)
        settings.guild_id = str(guild_id)
        return settings

    async def set_join_gate_settings(self, guild_id, settings) -> None:
        """Upsert the full join gate settings row for a guild."""
        import json as _json

        await self.execute(
            "INSERT OR REPLACE INTO join_gate_settings "
            "(guild_id, enabled, min_account_age_days, block_default_avatar, "
            "name_patterns, action, spike_enabled, spike_threshold, "
            "spike_window_seconds, spike_pause_seconds, hold_role_id, "
            "paused_until_epoch, verify_enabled, verify_channel_id, "
            "verified_role_id, verify_hold_seconds, verify_remind_seconds, "
            "updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id),
            1 if settings.enabled else 0,
            int(settings.min_account_age_days),
            1 if settings.block_default_avatar else 0,
            _json.dumps(list(settings.name_patterns), ensure_ascii=False),
            str(settings.action),
            1 if settings.spike_enabled else 0,
            int(settings.spike_threshold),
            int(settings.spike_window_seconds),
            int(settings.spike_pause_seconds),
            str(settings.hold_role_id) if settings.hold_role_id else None,
            int(settings.paused_until_epoch or 0),
            1 if getattr(settings, "verify_enabled", False) else 0,
            str(settings.verify_channel_id) if getattr(settings, "verify_channel_id", None) else None,
            str(settings.verified_role_id) if getattr(settings, "verified_role_id", None) else None,
            int(getattr(settings, "verify_hold_seconds", 86400) or 0),
            int(getattr(settings, "verify_remind_seconds", 3600) or 0),
        )

    async def _ensure_starboard_tables(self) -> None:
        """Create the per-guild starboard settings/entry tables when missing.

        Idempotent, copies ``_ensure_welcome_settings``: each CREATE TABLE
        is attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (starboard stays inert until the tables exist).
        """
        ddl_statements = (
            (
                "starboard_settings",
                "CREATE TABLE starboard_settings "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "channel_id VARCHAR2(20) NULL, "
                "threshold NUMBER DEFAULT 3 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
            (
                "starboard_entries",
                "CREATE TABLE starboard_entries "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "message_id VARCHAR2(20) NOT NULL, "
                "channel_id VARCHAR2(20) NOT NULL, "
                "starboard_message_id VARCHAR2(20) NOT NULL, "
                "star_count NUMBER DEFAULT 0 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, message_id))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_starboard_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)
    async def get_starboard_settings(self, guild_id) -> dict | None:
        """Return ``{"channel_id": str|None, "threshold": int}`` or None."""
        row = await self.fetchone(
            "SELECT channel_id, threshold FROM starboard_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            channel_id = row["channel_id"]
            threshold = row["threshold"]
        except (KeyError, IndexError, TypeError):
            channel_id = row[0]
            threshold = row[1]
        return {
            "channel_id": str(channel_id) if channel_id is not None else None,
            "threshold": int(threshold) if threshold is not None else 3,
        }
    async def set_starboard_settings(self, guild_id, channel_id=_UNSET, threshold=_UNSET) -> None:
        """Upsert starboard settings; fields left as ``_UNSET`` keep their
        stored value (defaults: no channel, threshold 3)."""
        existing = await self.get_starboard_settings(guild_id) or {
            "channel_id": None,
            "threshold": 3,
        }
        new_channel = existing["channel_id"] if channel_id is _UNSET else (
            str(channel_id) if channel_id not in (None, "") else None
        )
        new_threshold = existing["threshold"] if threshold is _UNSET else int(threshold)  # type: ignore[arg-type]
        await self.execute(
            "INSERT OR REPLACE INTO starboard_settings "
            "(guild_id, channel_id, threshold, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), new_channel, new_threshold,
        )
    async def get_starboard_entry(self, guild_id, message_id) -> dict | None:
        """Return the starboard entry row for a message, or None."""
        row = await self.fetchone(
            "SELECT channel_id, starboard_message_id, star_count FROM starboard_entries "
            "WHERE guild_id = ? AND message_id = ?",
            str(guild_id), str(message_id),
        )
        if row is None:
            return None
        try:
            channel_id = row["channel_id"]
            sb_message_id = row["starboard_message_id"]
            star_count = row["star_count"]
        except (KeyError, IndexError, TypeError):
            channel_id, sb_message_id, star_count = row[0], row[1], row[2]
        return {
            "channel_id": str(channel_id),
            "starboard_message_id": str(sb_message_id),
            "star_count": int(star_count) if star_count is not None else 0,
        }
    async def upsert_starboard_entry(self, guild_id, message_id, channel_id,
                                     starboard_message_id, star_count) -> None:
        """Insert or replace the starboard entry of a message."""
        await self.execute(
            "INSERT OR REPLACE INTO starboard_entries "
            "(guild_id, message_id, channel_id, starboard_message_id, star_count, updated_at) "
            "VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(message_id), str(channel_id),
            str(starboard_message_id), int(star_count),
        )
    async def delete_starboard_entry(self, guild_id, message_id) -> None:
        """Delete the starboard entry of a message (no-op when absent)."""
        await self.execute(
            "DELETE FROM starboard_entries WHERE guild_id = ? AND message_id = ?",
            str(guild_id), str(message_id),
        )

    async def _ensure_anti_nuke_table(self) -> None:
        """Create the anti-nuke settings table when missing (GAP-B2).

        Idempotent, copies ``_ensure_starboard_tables``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (the panic lock then stays inert until the
        table exists).
        """
        ddl = (
            "CREATE TABLE anti_nuke_settings "
            "(guild_id VARCHAR2(20) PRIMARY KEY, "
            "enabled NUMBER(1) DEFAULT 1 NOT NULL, "
            "lock_mode VARCHAR2(20) DEFAULT 'stop_actions' NOT NULL, "
            "window_seconds NUMBER(10) DEFAULT 60 NOT NULL, "
            "ban_threshold NUMBER(10) DEFAULT 5 NOT NULL, "
            "kick_threshold NUMBER(10) DEFAULT 5 NOT NULL, "
            "role_threshold NUMBER(10) DEFAULT 10 NOT NULL, "
            "channel_delete_threshold NUMBER(10) DEFAULT 3 NOT NULL, "
            "locked NUMBER(1) DEFAULT 0 NOT NULL, "
            "locked_at_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "locked_by VARCHAR2(20) NULL, "
            "strip_role_id VARCHAR2(20) NULL, "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)"
        )
        try:
            await self.execute(ddl)
            log.info("anti-nuke table created by _ensure_anti_nuke_table.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("anti-nuke table could not be created: %s", e)

    async def get_anti_nuke_settings(self, guild_id):
        """Return the guild's AntiNukeSettings, or None when no row exists."""
        from core.anti_nuke import AntiNukeSettings

        row = await self.fetchone(
            "SELECT * FROM anti_nuke_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        settings = AntiNukeSettings.from_row(row)
        settings.guild_id = str(guild_id)
        return settings

    async def set_anti_nuke_settings(self, guild_id, settings) -> None:
        """Upsert the full anti-nuke settings row for a guild."""
        await self.execute(
            "INSERT OR REPLACE INTO anti_nuke_settings "
            "(guild_id, enabled, mode, window_seconds, ban_threshold, "
            "kick_threshold, role_threshold, channel_delete_threshold, "
            "locked, locked_at_epoch, locked_by, strip_role_id, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id),
            1 if settings.enabled else 0,
            str(settings.mode),
            int(settings.window_seconds),
            int(settings.ban_threshold),
            int(settings.kick_threshold),
            int(settings.role_threshold),
            int(settings.channel_delete_threshold),
            1 if settings.locked else 0,
            int(settings.locked_at_epoch or 0),
            str(settings.locked_by) if settings.locked_by else None,
            str(settings.strip_role_id) if settings.strip_role_id else None,
        )

    async def set_anti_nuke_lock_state(self, guild_id, locked, locked_by=None,
                                       locked_at_epoch=0, strip_role_id=_UNSET) -> None:
        """Persist only the lock state, creating a defaults row if needed.

        ``strip_role_id`` left as ``_UNSET`` keeps the stored value, so
        an unlock that does not pass a restore target still records
        which role to restore; pass None to clear it explicitly.
        """
        existing = await self.get_anti_nuke_settings(guild_id)
        if existing is None:
            from core.anti_nuke import AntiNukeSettings

            existing = AntiNukeSettings(guild_id=str(guild_id))
        if strip_role_id is not _UNSET:
            existing.strip_role_id = str(strip_role_id) if strip_role_id else None
        existing.locked = bool(locked)
        existing.locked_by = str(locked_by) if locked_by else ""
        existing.locked_at_epoch = float(locked_at_epoch or 0)
        await self.set_anti_nuke_settings(guild_id, existing)

    async def set_join_gate_paused_until(self, guild_id, epoch: float) -> None:
        """Persist the spike-pause deadline without touching other settings."""
        await self.execute(
            "INSERT OR IGNORE INTO join_gate_settings (guild_id) VALUES (?)",
            str(guild_id),
        )
        await self.execute(
            "UPDATE join_gate_settings SET paused_until_epoch=?, updated_at=SYSTIMESTAMP "
            "WHERE guild_id=?",
            int(epoch or 0), str(guild_id),
        )

    async def record_join_gate_hold(self, guild_id, user_id, username, reasons, created_at_epoch) -> None:
        """Record one held (not kicked) member for moderator review/release."""
        await self.execute(
            "INSERT OR REPLACE INTO join_gate_holds "
            "(guild_id, user_id, username, reasons, created_at_epoch) "
            "VALUES (?, ?, ?, ?, ?)",
            str(guild_id), str(user_id),
            str(username)[:100] if username else None,
            str(reasons)[:500] if reasons else None,
            int(created_at_epoch or 0),
        )

    async def delete_join_gate_hold(self, guild_id, user_id) -> None:
        await self.execute(
            "DELETE FROM join_gate_holds WHERE guild_id=? AND user_id=?",
            str(guild_id), str(user_id),
        )

    async def fetch_join_gate_hold(self, guild_id, user_id):
        """Return one hold row as a dict, or None when the member is not held."""
        row = await self.fetchone(
            "SELECT * FROM join_gate_holds WHERE guild_id=? AND user_id=?",
            str(guild_id), str(user_id),
        )
        return dict(row) if row is not None else None

    async def fetch_join_gate_holds(self, guild_id) -> list:
        """Return all current holds for a guild as dicts, oldest first."""
        rows = await self.fetchall(
            "SELECT * FROM join_gate_holds WHERE guild_id=? ORDER BY created_at_epoch ASC",
            str(guild_id),
        )
        return [dict(row) for row in (rows or [])]

    async def record_join_verify_pending(self, guild_id, user_id, username,
                                         channel_id, message_id,
                                         created_at_epoch, deadline_epoch) -> None:
        """Record one member awaiting the verification button press."""
        await self.execute(
            "INSERT OR REPLACE INTO join_verify_pending "
            "(guild_id, user_id, username, channel_id, message_id, "
            "created_at_epoch, deadline_epoch, reminded_at_epoch) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
            str(guild_id), str(user_id),
            str(username)[:100] if username else None,
            str(channel_id) if channel_id else None,
            str(message_id) if message_id else None,
            int(created_at_epoch or 0), int(deadline_epoch or 0),
        )

    async def fetch_join_verify_pending(self, guild_id, user_id):
        """Return one pending-verification row as a dict, or None."""
        row = await self.fetchone(
            "SELECT * FROM join_verify_pending WHERE guild_id=? AND user_id=?",
            str(guild_id), str(user_id),
        )
        return dict(row) if row is not None else None

    async def delete_join_verify_pending(self, guild_id, user_id) -> None:
        """Delete one pending-verification row (verified/expired/released)."""
        await self.execute(
            "DELETE FROM join_verify_pending WHERE guild_id=? AND user_id=?",
            str(guild_id), str(user_id),
        )

    async def mark_join_verify_reminded(self, guild_id, user_id, epoch) -> None:
        """Stamp the single reminder DM as sent (exactly-once guard)."""
        await self.execute(
            "UPDATE join_verify_pending SET reminded_at_epoch=? "
            "WHERE guild_id=? AND user_id=?",
            int(epoch or 0), str(guild_id), str(user_id),
        )

    async def fetch_all_join_verify_pending(self) -> list:
        """Return every pending-verification row (expiry/reminder sweep)."""
        rows = await self.fetchall(
            "SELECT * FROM join_verify_pending ORDER BY created_at_epoch ASC"
        )
        return [dict(row) for row in (rows or [])]

    # ------------------------------------------------------------------
    # Locale preference accessors (i18n_store is the caching layer above)
    # ------------------------------------------------------------------

    async def get_user_locale(self, user_id) -> tuple[str, str] | None:
        """Return ``(locale, locale_source)`` for a user, or None if unset."""
        row = await self.fetchone(
            "SELECT locale, locale_source FROM user_preferences WHERE user_id = ?",
            str(user_id),
        )
        if row is None:
            return None
        try:
            locale = row["locale"]
            source = row["locale_source"]
        except (KeyError, IndexError, TypeError):
            locale = row[0]
            source = row[1]
        if locale is None:
            return None
        return str(locale), str(source) if source else "explicit"

    async def set_user_locale(self, user_id, locale: str, source: str = "explicit") -> None:
        """Upsert a user's locale preference (INSERT OR REPLACE -> MERGE).

        ``locale_prompt_seen_at`` is deliberately not listed: MERGE only
        updates listed non-PK columns, so an upsert preserves the flag.
        """
        await self.execute(
            "INSERT OR REPLACE INTO user_preferences "
            "(user_id, locale, locale_source, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(user_id), str(locale), str(source),
        )

    async def mark_locale_prompt_seen(self, user_id) -> None:
        """Stamp ``locale_prompt_seen_at`` for a user (no-op without a row)."""
        await self.execute(
            "UPDATE user_preferences SET locale_prompt_seen_at = SYSTIMESTAMP, "
            "updated_at = SYSTIMESTAMP WHERE user_id = ?",
            str(user_id),
        )

    async def get_guild_locale(self, guild_id) -> str | None:
        """Return a guild's default locale, or None if unset."""
        row = await self.fetchone(
            "SELECT default_locale FROM guild_preferences WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            value = row["default_locale"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return str(value) if value is not None else None

    async def set_guild_locale(self, guild_id, locale: str) -> None:
        """Upsert a guild's default locale (INSERT OR REPLACE -> MERGE)."""
        await self.execute(
            "INSERT OR REPLACE INTO guild_preferences "
            "(guild_id, default_locale, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
            str(guild_id), str(locale),
        )

    async def close(self) -> None:
        """Clean up the pool when the bot shuts down.

        After closing, ``self.pool`` is set to None; otherwise the closed
        pool would be mistaken for "open" and later acquire calls would
        fail with ``DPY-1002: connection pool is not open``.
        """
        pool = self.pool
        self.pool = None
        self._pool_open = False
        if pool is not None:
            try:
                await pool.close()
            except Exception as e:
                log.warning(f"Error while closing the Oracle connection pool: {e}")
        log.info("Oracle DB connections closed.")

    def _translate_query(self, query: str) -> str:
        """
        Makes SQLite queries Oracle-compatible:
        - '?' -> ':1, :2'
        - 'LIMIT 1' -> 'FETCH FIRST 1 ROWS ONLY'
        - 'INSERT OR REPLACE INTO' -> 'MERGE INTO'
        - 'INSERT OR IGNORE INTO' -> 'BEGIN INSERT ... EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;'
        - 'ON CONFLICT DO UPDATE SET' -> 'MERGE INTO'
        - Quotes the 'level' column as "LEVEL".
        Text inside string literals / double-quoted identifiers / comments
        is never transformed (see _split_sql_segments); the LIMIT ->
        FETCH FIRST behavior is unchanged.
        """
        # LIMIT N -> FETCH FIRST N ROWS ONLY
        # LIMIT ? -> FETCH FIRST ? ROWS ONLY
        # (literal protection: 'LIMIT 10' text inside a string is not translated)
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'(?i)\bLIMIT\s+(\d+)\b', r'FETCH FIRST \1 ROWS ONLY', seg),
        )
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'(?i)\bLIMIT\s+\?', r'FETCH FIRST ? ROWS ONLY', seg),
        )

        # INSERT OR REPLACE INTO -> MERGE INTO
        # The trigger looks only at code segments; "INSERT OR REPLACE INTO"
        # text inside a literal must not take the wrong branch.
        if "INSERT OR REPLACE INTO" in _code_only(query).upper():
            # Extracted with balanced-paren + literal awareness: nested parens
            # like f(1,2) inside VALUES, or literals like 'x)y', must not cut
            # the group early. The header is searched in the masked text
            # (protected segments blanked, positions unchanged); groups come
            # from _extract_balanced_group, inner splits from _split_top_level_commas.
            # On an unbalanced/missing group the query is left untranslated (legacy fallthrough).
            masked = _mask_protected(query)
            header = re.search(
                r'(?is)INSERT\s+OR\s+REPLACE\s+INTO\s+(\w+)\s*\(', masked
            )
            table = cols_inner = vals_inner = None
            if header:
                cols_group = _extract_balanced_group(query, header.end() - 1)
                if cols_group:
                    cols_inner, after_cols = cols_group
                    values_match = re.match(
                        r'(?is)\s*VALUES\s*\(', masked[after_cols:]
                    )
                    if values_match:
                        vals_group = _extract_balanced_group(
                            query, after_cols + values_match.end() - 1
                        )
                        if vals_group:
                            vals_inner, _after_vals = vals_group
                            table = header.group(1).strip()
            if table is not None and cols_inner is not None and vals_inner is not None:
                cols = [c.strip() for c in _split_top_level_commas(cols_inner)]
                vals = [v.strip() for v in _split_top_level_commas(vals_inner)]

                pk_cols = TABLE_PRIMARY_KEYS.get(table.lower(), [cols[0]])
                upd_cols = [c for c in cols if c.lower() not in [pk.lower() for pk in pk_cols]]

                using_cols = [f"{v} as {c}" for c, v in zip(cols, vals)]
                using_str = "SELECT " + ", ".join(using_cols) + " FROM DUAL"

                on_cond = " AND ".join(f"t.{pk} = s.{pk}" for pk in pk_cols)
                matched_clause = f"WHEN MATCHED THEN UPDATE SET {', '.join(f't.{c} = s.{c}' for c in upd_cols)}" if upd_cols else ""

                query = f"""
                MERGE INTO {table} t
                USING ({using_str}) s
                ON ({on_cond})
                {matched_clause}
                WHEN NOT MATCHED THEN INSERT ({', '.join(cols)}) VALUES ({', '.join('s.'+c for c in cols)})
                """

        # INSERT OR IGNORE -> PL/SQL blok
        elif "INSERT OR IGNORE" in _code_only(query).upper():
            query = re.sub(r'(?is)INSERT\s+OR\s+IGNORE\s+INTO\s+(.*?)(?:;|\s*$)', r'BEGIN INSERT INTO \1; EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;', query)

        # ON CONFLICT DO UPDATE SET -> MERGE INTO
        elif "ON CONFLICT" in _code_only(query).upper():
            match = re.search(r'(?is)INSERT\s+INTO\s+(\w+)\s*\((.*?)\)\s*VALUES\s*\((.*?)\)\s*ON\s+CONFLICT\s*\((.*?)\)\s*DO\s+UPDATE\s+SET\s+(.*)', query)
            if match:
                table = match.group(1)
                cols = [c.strip() for c in _split_top_level_commas(match.group(2))]
                vals = [v.strip() for v in _split_top_level_commas(match.group(3))]
                conflicts = [c.strip() for c in _split_top_level_commas(match.group(4))]
                updates = match.group(5)

                using_cols = []
                for i, (col, val) in enumerate(zip(cols, vals)):
                    using_cols.append(f"{val} as {col}")
                using_str = "SELECT " + ", ".join(using_cols) + " FROM DUAL"

                on_cond = " AND ".join(f"t.{c} = s.{c}" for c in conflicts)
                upd_str = _apply_outside_literals(updates, lambda seg: seg.replace("excluded.", "s."))

                query = (
                    f"MERGE INTO {table} t "
                    f"USING ({using_str}) s "
                    f"ON ({on_cond}) "
                    f"WHEN MATCHED THEN UPDATE SET {upd_str} "
                    f"WHEN NOT MATCHED THEN INSERT ({', '.join(cols)}) VALUES ({', '.join('s.'+c for c in cols)})"
                )

        # LEVEL is a reserved word in Oracle, so quote the level word in
        # queries as "LEVEL" (inside literals/identifiers it stays untouched:
        # 'level', "LEVEL", -- level; the \b boundary still misses
        # levels/level_rewards/permission_level as before)
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'(?i)\blevel\b', '"LEVEL"', seg),
        )

        # ? -> :1, :2, :3  ('?' inside literals does not consume the counter)
        counter = itertools.count(1)
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'\?', lambda _: f":{next(counter)}", seg),
        )
        return query

    async def execute(self, query: str, *args) -> ExecuteResult:
        """Run INSERT/UPDATE/DELETE on the DB, commit, and return the result.

        Returns an ``ExecuteResult``; ``.rowcount`` is the affected-row
        count callers rely on for conditional updates (a safe extension
        for callers that ignore it). rowcount is captured BEFORE commit
        and cursor close (see ``ExecuteResult``).
        """
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(query, args)
                rowcount = getattr(cursor, "rowcount", -1)
                await conn.commit()
                return ExecuteResult(rowcount)

    async def fetchone(self, query: str, *args) -> dict | None:
        """Return a single row from the DB. Returns a dict like aiosqlite.Row."""
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            conn.autocommit = False
            async with conn.cursor() as cursor:
                await cursor.execute(query, args)

                columns = [col[0].lower() for col in cursor.description] if cursor.description else []
                cursor.rowfactory = lambda *vals: DBRow(columns, vals)

                return await cursor.fetchone()

    async def fetchall(self, query: str, *args) -> list[dict]:
        """Return all rows from the DB."""
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(query, args)

                columns = [col[0].lower() for col in cursor.description] if cursor.description else []
                cursor.rowfactory = lambda *vals: DBRow(columns, vals)

                return await cursor.fetchall()

    async def executemany(self, query: str, data: list) -> ExecuteResult:
        """Bulk INSERT/UPDATE on the DB; returns the same result as ``execute()``."""
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.executemany(query, data)
                rowcount = getattr(cursor, "rowcount", -1)
                await conn.commit()
                return ExecuteResult(rowcount)

    # ------------------------------------------------------------------
    # Specific log functions
    # ------------------------------------------------------------------

    async def ensure_log_settings_row(self, guild_id) -> bool:
        """Idempotently create the guild's log rows, if absent.

        Inserts with every toggle column explicitly set to the
        canonical fresh-guild default (on/1, see
        ``LOG_TOGGLE_COLUMNS``) in BOTH ``log_settings`` (Discord
        embeds + the web panel's guild-eligibility list) and
        ``db_log_settings`` (the table the GET settings payload reads
        its toggles from), so a brand-new server becomes
        panel-visible as soon as the bot joins it and the panel's
        displayed switches match what storage says. ``INSERT OR
        IGNORE`` never touches an existing row, so an explicit
        user-off is preserved; the explicit all-on pass remains
        ``f.setup``'s quick-setup action, not guild join. Failures
        are logged and swallowed (returns ``False``): a settings row
        must never break guild-join / cache sync.
        """
        try:
            await self.execute(
                log_row_insert_sql("log_settings"),
                str(guild_id),
            )
            await self.execute(
                log_row_insert_sql("db_log_settings"),
                str(guild_id),
            )
        except Exception as e:
            log.warning("ensure_log_settings_row failed (guild=%s): %s", guild_id, e)
            return False
        return True

    async def log_admin_event(
        self,
        guild_id: int,
        admin_id: int,
        action_type: str,
        target_id: int,
        reason: str = "Belirtilmedi",
    ) -> None:
        log.info(
            "ADMIN ACTION | guild=%s | %s | admin=%s | target=%s | reason=%s",
            guild_id, action_type, admin_id, target_id, reason,
        )

        await self.execute(
            """
            INSERT INTO admin_events (guild_id, admin_id, action_type, target_id, reason, timestamp)
            VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)
            """,
            str(guild_id), str(admin_id), action_type, str(target_id), reason,
        )

    async def log_db_event(
        self,
        guild_id,
        event_type,
        setting_key,
        user_id,
        details,
        channel_id=None
    ) -> None:
        if setting_key:
            try:
                row = await self.fetchone(
                    "SELECT * FROM db_log_settings WHERE guild_id=?", str(guild_id)
                )
                if row:
                    if setting_key in row and row[setting_key] != 1:
                        return
                else:
                    try:
                        await self.execute(log_row_insert_sql("db_log_settings"), str(guild_id))
                    except Exception as e:
                        log.warning("db_log_settings INSERT OR IGNORE error: %s", e)
            except Exception as e:
                log.error("log_db_event settings-check error: %s", e)

        import json
        # Name snapshot: the logged name stays resolvable even if the channel is later deleted.
        if channel_id and isinstance(details, dict) and not details.get("channel_name"):
            try:
                _row = await self.fetchone("SELECT channel_name FROM channel_cache WHERE channel_id = ?", str(channel_id))
                if _row and _row[0]:
                    details = {**details, "channel_name": _row[0]}
            except Exception as e:
                log.warning("log_db_event channel-name snapshot error: %s", e)
        details_str = json.dumps(details, ensure_ascii=False) if isinstance(details, dict) else str(details)

        try:
            await self.execute(
                """
                INSERT INTO db_event_logs (guild_id, event_type, user_id, details, channel_id, timestamp)
                VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)
                """,
                str(guild_id),
                event_type,
                str(user_id) if user_id else None,
                details_str,
                str(channel_id) if channel_id else None,
            )
        except Exception as e:
            log.error("log_db_event error: %s", e)

    async def log_db_events_bulk(self, events: list) -> None:
        import json
        insert_data = []
        for ev in events:
            guild_id, event_type, user_id, details, channel_id = ev
            # Same snapshot as the single path (:309): bulk logs embed the name too.
            if channel_id and isinstance(details, dict) and not details.get("channel_name"):
                try:
                    _row = await self.fetchone("SELECT channel_name FROM channel_cache WHERE channel_id = ?", str(channel_id))
                    if _row and _row[0]:
                        details = {**details, "channel_name": _row[0]}
                except Exception as e:
                    log.warning("log_db_events_bulk channel-name snapshot error: %s", e)
            details_str = json.dumps(details, ensure_ascii=False) if isinstance(details, dict) else str(details)

            insert_data.append((
                str(guild_id),
                event_type,
                str(user_id) if user_id else None,
                details_str,
                str(channel_id) if channel_id else None
            ))

        try:
            await self.executemany(
                """
                INSERT INTO db_event_logs (guild_id, event_type, user_id, details, channel_id, timestamp)
                VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)
                """,
                insert_data
            )
        except Exception as e:
            log.error(f"log_db_events_bulk error: {e}")

    async def update_user_cache(self, user_id: str, username: str, avatar_url: str | None) -> None:
        try:
            query = """
            MERGE INTO user_cache t
            USING (SELECT :1 as user_id, :2 as username, :3 as avatar_url FROM DUAL) s
            ON (t.user_id = s.user_id)
            WHEN MATCHED THEN
                UPDATE SET t.username = s.username, t.avatar_url = s.avatar_url, t.updated_at = SYSTIMESTAMP
            WHEN NOT MATCHED THEN
                INSERT (user_id, username, avatar_url) VALUES (s.user_id, s.username, s.avatar_url)
            """
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (str(user_id), username, avatar_url))
                    await conn.commit()
        except Exception as e:
            log.error(f"update_user_cache error: {e}")

    async def update_channel_cache(self, guild_id: str, channel_id: str, channel_name: str, channel_type=None) -> None:
        try:
            query = """
            MERGE INTO channel_cache t
            USING (SELECT :1 as channel_id, :2 as guild_id, :3 as channel_name, :4 as channel_type FROM DUAL) s
            ON (t.channel_id = s.channel_id)
            WHEN MATCHED THEN
                UPDATE SET t.guild_id = s.guild_id, t.channel_name = s.channel_name, t.channel_type = NVL(s.channel_type, t.channel_type), t.updated_at = SYSTIMESTAMP, t.deleted_at = NULL
            WHEN NOT MATCHED THEN
                INSERT (channel_id, guild_id, channel_name, channel_type) VALUES (s.channel_id, s.guild_id, s.channel_name, s.channel_type)
            """
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (str(channel_id), str(guild_id), channel_name,
                                                 int(channel_type) if channel_type is not None else None))
                    await conn.commit()
        except Exception as e:
            log.error(f"update_channel_cache error: {e}")

    async def bulk_sync_channel_cache(self, guild_id: str, channels: list) -> None:
        # Soft-delete: rows of channels no longer listed are kept, deleted_at is stamped.
        # Past log names keep resolving through the JOIN.
        # Entries are (channel_id, channel_name) or (channel_id, channel_name, channel_type).
        for entry in channels:
            channel_id, channel_name = entry[0], entry[1]
            channel_type = entry[2] if len(entry) > 2 else None
            await self.update_channel_cache(str(guild_id), str(channel_id), channel_name, channel_type)
        try:
            if channels:
                placeholders = ", ".join("?" for _ in channels)
                params = [str(guild_id)] + [str(c[0]) for c in channels]
                await self.execute(
                    f"UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE guild_id = ? AND deleted_at IS NULL AND channel_id NOT IN ({placeholders})",
                    *params,
                )
            else:
                await self.execute(
                    "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE guild_id = ? AND deleted_at IS NULL",
                    str(guild_id),
                )
        except Exception as e:
            log.error(f"bulk_sync_channel_cache soft-delete error: {e}")

    async def mark_channel_deleted(self, channel_id: str) -> None:
        try:
            await self.execute(
                "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE channel_id = ? AND deleted_at IS NULL",
                str(channel_id),
            )
        except Exception as e:
            log.error(f"mark_channel_deleted error: {e}")

    async def update_role_cache(self, guild_id: str, role_id: str, role_name: str) -> None:
        try:
            await self.execute(
                "INSERT OR IGNORE INTO roles (guild_id, role_id, role_name) VALUES (?, ?, ?)",
                str(guild_id), str(role_id), role_name
            )
        except Exception as e:
            log.error(f"update_role_cache error: {e}")

    async def sync_user_roles_bulk(self, guild_id: str, data: list) -> None:
        """
        Bulk-update users' current roles.
        data = [(guild_id, user_id, role_id, role_name), ...]
        """
        try:
            await self.execute("DELETE FROM user_current_roles WHERE guild_id=?", str(guild_id))
            await self.executemany(
                "INSERT INTO user_current_roles (guild_id, user_id, role_id, role_name) VALUES (?, ?, ?, ?)",
                data
            )
        except Exception as e:
            log.error(f"sync_user_roles_bulk error: {e}")

    async def add_user_role(self, guild_id: str, user_id: str, role_id: str, role_name: str) -> None:
        try:
            await self.execute(
                "INSERT OR IGNORE INTO user_current_roles (guild_id, user_id, role_id, role_name) VALUES (?, ?, ?, ?)",
                str(guild_id), str(user_id), str(role_id), role_name
            )
        except Exception as e:
            log.error(f"add_user_role error: {e}")

    async def remove_user_role(self, guild_id: str, user_id: str, role_id: str) -> None:
        try:
            await self.execute(
                "DELETE FROM user_current_roles WHERE guild_id=? AND user_id=? AND role_id=?",
                str(guild_id), str(user_id), str(role_id)
            )
        except Exception as e:
            log.error(f"remove_user_role error: {e}")

    async def clear_user_roles(self, guild_id: str, user_id: str) -> None:
        try:
            await self.execute(
                "DELETE FROM user_current_roles WHERE guild_id=? AND user_id=?",
                str(guild_id), str(user_id)
            )
        except Exception as e:
            log.error(f"clear_user_roles error: {e}")

    async def fetch_admin_events(
        self, guild_id: int, target_id: int | None = None, limit: int = 10,
        since: str | None = None,
    ) -> list[dict]:
        """Return a guild's moderation action history, with an optional target filter.

        When `since` (`YYYY-MM-DD HH:MM:SS`) is given, only later records
        are returned; without it, behavior is exactly as before.
        """
        where = "guild_id = ?"
        params: list = [str(guild_id)]
        if target_id:
            where += " AND target_id = ?"
            params.append(str(target_id))
        if since:
            where += " AND timestamp >= ?"
            params.append(str(since))
        return await self.fetchall(
            f"""
            SELECT * FROM admin_events
            WHERE {where}
            ORDER BY timestamp DESC FETCH FIRST {limit} ROWS ONLY
            """,
            *params,
        )

    async def _ensure_invite_tables(self) -> None:
        """Create the invite tracking tables when missing. Idempotent.

        Copies the ``_ensure_welcome_settings`` pattern (CREATE + swallow
        ORA-00955, log other errors, never raise) so a missing table cannot
        block startup. ``invite_rewards`` is deliberately separate from
        ``level_rewards``: leveling role rewards and invite achievement
        roles use different keys and never overwrite each other.
        """
        ddl_statements = (
            (
                "invite_joins",
                "CREATE TABLE invite_joins "
                "(guild_id VARCHAR2(20) NOT NULL, user_id VARCHAR2(20) NOT NULL, "
                "inviter_id VARCHAR2(20) NOT NULL, invite_code VARCHAR2(64) NULL, "
                "joined_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, user_id))",
            ),
            (
                "invite_rewards",
                "CREATE TABLE invite_rewards "
                "(guild_id VARCHAR2(20) NOT NULL, min_invites NUMBER(10) NOT NULL, "
                "role_id VARCHAR2(20) NOT NULL, "
                "PRIMARY KEY (guild_id, min_invites))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_invite_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)
    async def record_invite_join(self, guild_id, user_id, inviter_id, invite_code=None) -> bool:
        """Record one attributed join; True only when it counted.

        Returns False (no write) for a self-invite, a missing inviter, or
        an invited user who already has a counted join in this guild
        (leave/rejoin abuse). The existence check runs first because the
        INSERT OR IGNORE translation cannot report "ignored" reliably.
        """
        if not inviter_id or str(inviter_id) == str(user_id):
            return False
        existing = await self.fetchone(
            "SELECT user_id FROM invite_joins WHERE guild_id = ? AND user_id = ?",
            str(guild_id), str(user_id),
        )
        if existing is not None:
            return False
        await self.execute(
            "INSERT INTO invite_joins (guild_id, user_id, inviter_id, invite_code) "
            "VALUES (?, ?, ?, ?)",
            str(guild_id), str(user_id), str(inviter_id),
            str(invite_code) if invite_code else None,
        )
        return True
    async def get_invite_count(self, guild_id, inviter_id) -> int:
        """Return how many counted invites ``inviter_id`` has in a guild."""
        row = await self.fetchone(
            "SELECT COUNT(*) AS invite_count FROM invite_joins "
            "WHERE guild_id = ? AND inviter_id = ?",
            str(guild_id), str(inviter_id),
        )
        if row is None:
            return 0
        try:
            value = row["invite_count"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return int(value or 0)
    async def get_invite_leaderboard(self, guild_id, limit: int = 10) -> list:
        """Return ``[(inviter_id, invite_count), ...]`` best first."""
        try:
            limit = max(1, min(int(limit), 100))
        except (TypeError, ValueError):
            limit = 10
        rows = await self.fetchall(
            "SELECT inviter_id, COUNT(*) AS invite_count FROM invite_joins "
            "WHERE guild_id = ? GROUP BY inviter_id ORDER BY invite_count DESC "
            f"LIMIT {limit}",
            str(guild_id),
        )
        entries = []
        for row in rows or []:
            try:
                inviter_id, count = row["inviter_id"], row["invite_count"]
            except (KeyError, IndexError, TypeError):
                inviter_id, count = row[0], row[1]
            entries.append((str(inviter_id), int(count or 0)))
        return entries
    async def set_invite_reward(self, guild_id, min_invites: int, role_id) -> None:
        """Upsert one invite achievement threshold -> role mapping."""
        await self.execute(
            "INSERT OR REPLACE INTO invite_rewards (guild_id, min_invites, role_id) "
            "VALUES (?, ?, ?)",
            str(guild_id), int(min_invites), str(role_id),
        )
    async def remove_invite_reward(self, guild_id, min_invites: int) -> None:
        """Delete one invite achievement threshold mapping."""
        await self.execute(
            "DELETE FROM invite_rewards WHERE guild_id = ? AND min_invites = ?",
            str(guild_id), int(min_invites),
        )
    async def get_invite_rewards(self, guild_id) -> list:
        """Return ``[(min_invites, role_id), ...]`` ascending by threshold."""
        rows = await self.fetchall(
            "SELECT min_invites, role_id FROM invite_rewards WHERE guild_id = ? "
            "ORDER BY min_invites ASC",
            str(guild_id),
        )
        entries = []
        for row in rows or []:
            try:
                threshold, role_id = row["min_invites"], row["role_id"]
            except (KeyError, IndexError, TypeError):
                threshold, role_id = row[0], row[1]
            entries.append((int(threshold), str(role_id)))
        return entries

    async def _ensure_ticket_depth_tables(self) -> None:
        """Create the ticket depth tables (archive, reminders, settings).

        Idempotent, copies ``_ensure_invite_tables``: each CREATE TABLE
        is attempted and ORA-00955 swallowed; errors are logged and
        never raised -- a missing table must not block startup (ticket
        features simply stay inert until the tables exist).
        ``ticket_archive`` keeps one row per closed ticket (the
        ``active_tickets`` row is deleted by cleanup, so without this
        table closed-ticket history is lost). ``ticket_reminders``
        records the single stale-ticket reminder per ticket so the
        cleanup loop never repeats it. ``ticket_depth_settings``
        holds the per-guild rating toggle and reminder threshold.
        """
        ddl_statements = (
            (
                "ticket_archive",
                "CREATE TABLE ticket_archive "
                "(guild_id VARCHAR2(20) NOT NULL, ticket_id VARCHAR2(200) NOT NULL, "
                "channel_id VARCHAR2(20) NULL, owner_id VARCHAR2(20) NULL, "
                "closer_id VARCHAR2(20) NULL, category_name VARCHAR2(200) NULL, "
                "reason VARCHAR2(1000) NULL, opened_at_epoch NUMBER NULL, "
                "closed_at_epoch NUMBER NULL, duration_seconds NUMBER NULL, "
                "rating NUMBER NULL, rating_message_id VARCHAR2(20) NULL, "
                "PRIMARY KEY (guild_id, ticket_id))",
            ),
            (
                "ticket_reminders",
                "CREATE TABLE ticket_reminders "
                "(guild_id VARCHAR2(20) NOT NULL, ticket_id VARCHAR2(200) NOT NULL, "
                "channel_id VARCHAR2(20) NULL, reminded_at_epoch NUMBER NULL, "
                "PRIMARY KEY (guild_id, ticket_id))",
            ),
            (
                "ticket_depth_settings",
                "CREATE TABLE ticket_depth_settings "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "rating_enabled NUMBER DEFAULT 1 NOT NULL, "
                "reminder_hours NUMBER DEFAULT 0 NOT NULL)",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_ticket_depth_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)

    async def get_ticket_depth_settings(self, guild_id) -> dict:
        """Return the ticket depth settings dict.

        Keys: ``rating_enabled`` (bool), ``reminder_hours`` (int),
        ``autoclose_hours`` (int, 0 = inactivity auto-close off) and
        ``autoclose_grace_hours`` (int, hours between the auto-close
        warning and the actual close). Defaults (no row yet, or a
        legacy row predating the auto-close columns): rating on,
        reminder off, auto-close off with a 24h grace.
        """
        row = await self.fetchone(
            "SELECT rating_enabled, reminder_hours, autoclose_hours, "
            "autoclose_grace_hours FROM ticket_depth_settings "
            "WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return {"rating_enabled": True, "reminder_hours": 0,
                    "autoclose_hours": 0, "autoclose_grace_hours": 24}

        def _value(index, key, default):
            try:
                value = row[key]
            except (KeyError, IndexError, TypeError):
                try:
                    value = row[index]
                except (KeyError, IndexError, TypeError):
                    return default
            return default if value is None else value

        return {
            "rating_enabled": int(_value(0, "rating_enabled", 1)) != 0,
            "reminder_hours": int(_value(1, "reminder_hours", 0) or 0),
            "autoclose_hours": int(_value(2, "autoclose_hours", 0) or 0),
            "autoclose_grace_hours": int(
                _value(3, "autoclose_grace_hours", 24) or 0),
        }

    async def set_ticket_depth_settings(self, guild_id, rating_enabled=_UNSET,
                                        reminder_hours=_UNSET,
                                        autoclose_hours=_UNSET,
                                        autoclose_grace_hours=_UNSET) -> None:
        """Upsert ticket depth settings; fields left as ``_UNSET`` keep
        their stored value (defaults: rating on, reminder/auto-close off)."""
        existing = await self.get_ticket_depth_settings(guild_id)
        new_rating = existing["rating_enabled"] if rating_enabled is _UNSET else bool(rating_enabled)
        new_hours = existing["reminder_hours"] if reminder_hours is _UNSET else int(reminder_hours)  # type: ignore[arg-type]
        new_autoclose = existing["autoclose_hours"] if autoclose_hours is _UNSET else int(autoclose_hours)  # type: ignore[arg-type]
        new_grace = existing["autoclose_grace_hours"] if autoclose_grace_hours is _UNSET else int(autoclose_grace_hours)  # type: ignore[arg-type]
        await self.execute(
            "INSERT OR REPLACE INTO ticket_depth_settings "
            "(guild_id, rating_enabled, reminder_hours, autoclose_hours, "
            "autoclose_grace_hours) VALUES (?, ?, ?, ?, ?)",
            str(guild_id), 1 if new_rating else 0, new_hours,
            new_autoclose, new_grace,
        )

    async def archive_ticket(self, guild_id, ticket_id, channel_id, owner_id,
                             closer_id, category_name, reason,
                             opened_at_epoch, closed_at_epoch) -> None:
        """Insert (or replace) the archive row for one closed ticket.

        Duration is derived here from the two epochs so callers never
        disagree on the arithmetic; unknown open time stores NULL.
        The replace resets rating/rating_message_id: archiving happens
        exactly once at close, before any rating DM is sent, so no
        vote can exist yet at this point.
        """
        try:
            opened = float(opened_at_epoch) if opened_at_epoch is not None else None
        except (TypeError, ValueError):
            opened = None
        try:
            closed = float(closed_at_epoch) if closed_at_epoch is not None else None
        except (TypeError, ValueError):
            closed = None
        duration = int(closed - opened) if (opened is not None and closed is not None) else None
        await self.execute(
            "INSERT OR REPLACE INTO ticket_archive "
            "(guild_id, ticket_id, channel_id, owner_id, closer_id, "
            "category_name, reason, opened_at_epoch, closed_at_epoch, "
            "duration_seconds, rating, rating_message_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL)",
            str(guild_id), str(ticket_id),
            str(channel_id) if channel_id else None,
            str(owner_id) if owner_id else None,
            str(closer_id) if closer_id else None,
            str(category_name)[:200] if category_name else None,
            str(reason)[:1000] if reason else None,
            opened, closed, duration,
        )

    async def get_recent_tickets(self, guild_id, limit: int = 10) -> list:
        """Return recent closed tickets (newest first) as dicts."""
        try:
            limit = max(1, min(int(limit), 50))
        except (TypeError, ValueError):
            limit = 10
        rows = await self.fetchall(
            "SELECT ticket_id, channel_id, owner_id, closer_id, "
            "category_name, reason, opened_at_epoch, closed_at_epoch, "
            "duration_seconds, rating FROM ticket_archive "
            "WHERE guild_id = ? ORDER BY closed_at_epoch DESC "
            f"LIMIT {limit}",
            str(guild_id),
        )
        entries = []
        for row in rows or []:
            try:
                entries.append({
                    "ticket_id": row["ticket_id"],
                    "channel_id": row["channel_id"],
                    "owner_id": row["owner_id"],
                    "closer_id": row["closer_id"],
                    "category_name": row["category_name"],
                    "reason": row["reason"],
                    "opened_at_epoch": row["opened_at_epoch"],
                    "closed_at_epoch": row["closed_at_epoch"],
                    "duration_seconds": row["duration_seconds"],
                    "rating": row["rating"],
                })
            except (KeyError, IndexError, TypeError):
                entries.append({
                    "ticket_id": row[0], "channel_id": row[1],
                    "owner_id": row[2], "closer_id": row[3],
                    "category_name": row[4], "reason": row[5],
                    "opened_at_epoch": row[6], "closed_at_epoch": row[7],
                    "duration_seconds": row[8], "rating": row[9],
                })
        return entries

    async def set_ticket_rating_message(self, guild_id, ticket_id, message_id) -> None:
        """Record the DM message carrying the rating buttons for a ticket."""
        await self.execute(
            "UPDATE ticket_archive SET rating_message_id = ? "
            "WHERE guild_id = ? AND ticket_id = ?",
            str(message_id), str(guild_id), str(ticket_id),
        )

    async def get_ticket_by_rating_message(self, message_id) -> dict | None:
        """Return the archive row whose rating DM is ``message_id``."""
        row = await self.fetchone(
            "SELECT guild_id, ticket_id, owner_id, rating FROM ticket_archive "
            "WHERE rating_message_id = ?",
            str(message_id),
        )
        if row is None:
            return None
        try:
            return {
                "guild_id": str(row["guild_id"]),
                "ticket_id": str(row["ticket_id"]),
                "owner_id": str(row["owner_id"]) if row["owner_id"] else None,
                "rating": row["rating"],
            }
        except (KeyError, IndexError, TypeError):
            return {
                "guild_id": str(row[0]), "ticket_id": str(row[1]),
                "owner_id": str(row[2]) if row[2] else None, "rating": row[3],
            }

    async def rate_ticket(self, guild_id, ticket_id, owner_id, rating) -> bool:
        """Cast the one-shot satisfaction rating; True only when stored.

        The conditional UPDATE (rating IS NULL, owner match) makes a
        second vote a no-op reported as False, so the vote can never
        be changed or double-counted.
        """
        try:
            value = int(rating)
        except (TypeError, ValueError):
            return False
        if not 1 <= value <= 5:
            return False
        result = await self.execute(
            "UPDATE ticket_archive SET rating = ? "
            "WHERE guild_id = ? AND ticket_id = ? AND owner_id = ? "
            "AND rating IS NULL",
            value, str(guild_id), str(ticket_id), str(owner_id),
        )
        return getattr(result, "rowcount", 0) == 1

    async def record_ticket_reminder(self, guild_id, ticket_id, channel_id,
                                     reminded_at_epoch) -> bool:
        """Record the single stale-ticket reminder; True only when new.

        Existence-first like ``record_invite_join``: the INSERT OR
        IGNORE translation cannot report "ignored" reliably, so a
        second reminder attempt returns False without writing.
        """
        existing = await self.fetchone(
            "SELECT ticket_id FROM ticket_reminders "
            "WHERE guild_id = ? AND ticket_id = ?",
            str(guild_id), str(ticket_id),
        )
        if existing is not None:
            return False
        await self.execute(
            "INSERT INTO ticket_reminders "
            "(guild_id, ticket_id, channel_id, reminded_at_epoch) "
            "VALUES (?, ?, ?, ?)",
            str(guild_id), str(ticket_id),
            str(channel_id) if channel_id else None,
            float(reminded_at_epoch) if reminded_at_epoch is not None else None,
        )
        return True

    async def _ensure_suggestion_log_column(self) -> None:
        """Add suggestion_config.log_channel_id when missing. Idempotent.

        Copies the ``_ensure_channel_cache_columns`` pattern: attempt the
        ALTER, swallow ORA-00955 (column already exists), log any other
        error, and never raise -- a missing column must not block bot
        startup (the decision log simply falls back to the pre-migration
        behaviour: no log channel configured, silent skip). Existing
        rows keep NULL, which the suggestion flow treats as "no log
        channel set".
        """
        try:
            await self.execute(
                "ALTER TABLE suggestion_config ADD (log_channel_id VARCHAR2(20))"
            )
            log.info("suggestion_config.log_channel_id column added.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("suggestion_config.log_channel_id could not be added: %s", e)

    async def _ensure_suggestion_vote_tables(self) -> None:
        """Create the persistent suggestion vote tables when missing.

        Idempotent, copies ``_ensure_voice_role_tables``: each CREATE
        TABLE is attempted and ORA-00955 ("name already used") swallowed;
        any other error is logged and never raised -- a missing table
        must not block startup (vote counting stays inert until the
        tables exist). ``suggestion_vote_counts`` holds one counter row
        per suggestion; ``suggestion_votes`` holds one row per member
        per suggestion so the single-vote-per-member policy can be
        enforced and duplicate reaction events stay idempotent.
        """
        ddl_statements = (
            (
                "suggestion_vote_counts",
                "CREATE TABLE suggestion_vote_counts "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "suggestion_id NUMBER(19) NOT NULL, "
                "yes_count NUMBER(10) DEFAULT 0 NOT NULL, "
                "no_count NUMBER(10) DEFAULT 0 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, suggestion_id))",
            ),
            (
                "suggestion_votes",
                "CREATE TABLE suggestion_votes "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "suggestion_id NUMBER(19) NOT NULL, "
                "user_id VARCHAR2(20) NOT NULL, "
                "choice VARCHAR2(3) NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, suggestion_id, user_id))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_suggestion_vote_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)

    async def _fetch_suggestion_vote_choice(self, guild_id, suggestion_id, user_id):
        """Return the member's stored vote choice ('yes'/'no') or None."""
        row = await self.fetchone(
            "SELECT choice FROM suggestion_votes "
            "WHERE guild_id = ? AND suggestion_id = ? AND user_id = ?",
            str(guild_id), int(suggestion_id), str(user_id),
        )
        if row is None:
            return None
        try:
            choice = row["choice"]
        except (KeyError, IndexError, TypeError):
            choice = row[0]
        return choice if choice in ("yes", "no") else None

    async def get_suggestion_vote_counts(self, guild_id, suggestion_id) -> tuple[int, int]:
        """Return the persistent (yes, no) counters for one suggestion."""
        from core.suggestion_votes import parse_counts_row

        row = await self.fetchone(
            "SELECT yes_count, no_count FROM suggestion_vote_counts "
            "WHERE guild_id = ? AND suggestion_id = ?",
            str(guild_id), int(suggestion_id),
        )
        return parse_counts_row(row)

    async def _write_suggestion_vote_counts(self, guild_id, suggestion_id, yes_count, no_count) -> None:
        """Insert or update the counter row for one suggestion."""
        existing = await self.fetchone(
            "SELECT yes_count FROM suggestion_vote_counts "
            "WHERE guild_id = ? AND suggestion_id = ?",
            str(guild_id), int(suggestion_id),
        )
        if existing is None:
            await self.execute(
                "INSERT INTO suggestion_vote_counts "
                "(guild_id, suggestion_id, yes_count, no_count, updated_at) "
                "VALUES (?, ?, ?, ?, SYSTIMESTAMP)",
                str(guild_id), int(suggestion_id), int(yes_count), int(no_count),
            )
        else:
            await self.execute(
                "UPDATE suggestion_vote_counts "
                "SET yes_count = ?, no_count = ?, updated_at = SYSTIMESTAMP "
                "WHERE guild_id = ? AND suggestion_id = ?",
                int(yes_count), int(no_count), str(guild_id), int(suggestion_id),
            )

    async def cast_suggestion_vote(self, guild_id, suggestion_id, user_id, choice) -> tuple[str, int, int]:
        """Record one member's vote; return (outcome, yes_count, no_count).

        Existence-first like ``add_voice_role``: the member's stored
        choice is read first and the pure ``vote_decision`` policy in
        ``core.suggestion_votes`` decides. Only a ``counted`` outcome
        writes (vote row + incremented counters); ``already`` (duplicate)
        and ``rejected`` (opposite vote while one is recorded) write
        nothing, so counters can never double-count.
        """
        from core.suggestion_votes import (
            OUTCOME_COUNTED,
            apply_outcome,
            vote_decision,
        )

        yes_count, no_count = await self.get_suggestion_vote_counts(guild_id, suggestion_id)
        existing = await self._fetch_suggestion_vote_choice(guild_id, suggestion_id, user_id)
        outcome = vote_decision(existing, "add", choice)
        if outcome != OUTCOME_COUNTED:
            return outcome, yes_count, no_count
        await self.execute(
            "INSERT INTO suggestion_votes "
            "(guild_id, suggestion_id, user_id, choice, updated_at) "
            "VALUES (?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), int(suggestion_id), str(user_id), choice,
        )
        yes_count, no_count = apply_outcome(yes_count, no_count, outcome, choice)
        await self._write_suggestion_vote_counts(guild_id, suggestion_id, yes_count, no_count)
        return outcome, yes_count, no_count

    async def remove_suggestion_vote(self, guild_id, suggestion_id, user_id, choice) -> tuple[str, int, int]:
        """Withdraw one member's vote; return (outcome, yes_count, no_count).

        Only when the stored choice matches the removed emoji does the
        vote row get deleted and the matching counter decrement
        (floored at 0); any other removal is ignored without writing.
        """
        from core.suggestion_votes import (
            OUTCOME_REMOVED,
            apply_outcome,
            vote_decision,
        )

        yes_count, no_count = await self.get_suggestion_vote_counts(guild_id, suggestion_id)
        existing = await self._fetch_suggestion_vote_choice(guild_id, suggestion_id, user_id)
        outcome = vote_decision(existing, "remove", choice)
        if outcome != OUTCOME_REMOVED:
            return outcome, yes_count, no_count
        await self.execute(
            "DELETE FROM suggestion_votes "
            "WHERE guild_id = ? AND suggestion_id = ? AND user_id = ?",
            str(guild_id), int(suggestion_id), str(user_id),
        )
        yes_count, no_count = apply_outcome(yes_count, no_count, outcome, choice)
        await self._write_suggestion_vote_counts(guild_id, suggestion_id, yes_count, no_count)
        return outcome, yes_count, no_count

    async def _ensure_voice_role_tables(self) -> None:
        """Create the voice-role settings/mapping tables when missing.

        Idempotent, copies ``_ensure_starboard_tables``: each CREATE
        TABLE is attempted and ORA-00955 ("name already used")
        swallowed; any other error is logged and never raised -- a
        missing table must not block startup (voice roles stay inert
        until the tables exist).
        """
        ddl_statements = (
            (
                "voice_role_settings",
                "CREATE TABLE voice_role_settings "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "enabled NUMBER(1) DEFAULT 1 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
            (
                "voice_roles",
                "CREATE TABLE voice_roles "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "channel_id VARCHAR2(20) NOT NULL, "
                "role_id VARCHAR2(20) NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, channel_id, role_id))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_voice_role_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)

    async def get_voice_role_settings(self, guild_id) -> dict | None:
        """Return ``{"enabled": bool}`` or None when no row exists."""
        row = await self.fetchone(
            "SELECT enabled FROM voice_role_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            enabled = row["enabled"]
        except (KeyError, IndexError, TypeError):
            enabled = row[0]
        return {"enabled": bool(int(enabled)) if enabled is not None else True}

    async def set_voice_role_enabled(self, guild_id, enabled) -> None:
        """Upsert the guild voice-role toggle."""
        await self.execute(
            "INSERT OR REPLACE INTO voice_role_settings "
            "(guild_id, enabled, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
            str(guild_id), 1 if enabled else 0,
        )

    async def add_voice_role(self, guild_id, channel_id, role_id) -> bool:
        """Map a voice channel to a role; True only when newly added.

        Existence-first like ``record_invite_join``: the composite-PK
        INSERT OR REPLACE -> MERGE translation cannot report an
        ignored duplicate reliably, so a repeated mapping returns
        False without writing.
        """
        existing = await self.fetchone(
            "SELECT role_id FROM voice_roles "
            "WHERE guild_id = ? AND channel_id = ? AND role_id = ?",
            str(guild_id), str(channel_id), str(role_id),
        )
        if existing is not None:
            return False
        await self.execute(
            "INSERT INTO voice_roles (guild_id, channel_id, role_id, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(channel_id), str(role_id),
        )
        return True

    async def remove_voice_role(self, guild_id, channel_id, role_id) -> bool:
        """Drop one channel->role mapping; True when a row was deleted."""
        result = await self.execute(
            "DELETE FROM voice_roles "
            "WHERE guild_id = ? AND channel_id = ? AND role_id = ?",
            str(guild_id), str(channel_id), str(role_id),
        )
        return getattr(result, "rowcount", 0) == 1

    async def get_voice_roles(self, guild_id, channel_id=None) -> list:
        """Return ``{"channel_id", "role_id"}`` mappings for a guild.

        With ``channel_id`` the result is narrowed to that channel.
        """
        if channel_id is None:
            rows = await self.fetchall(
                "SELECT channel_id, role_id FROM voice_roles "
                "WHERE guild_id = ? ORDER BY channel_id, role_id",
                str(guild_id),
            )
        else:
            rows = await self.fetchall(
                "SELECT channel_id, role_id FROM voice_roles "
                "WHERE guild_id = ? AND channel_id = ? ORDER BY role_id",
                str(guild_id), str(channel_id),
            )
        mappings = []
        for row in rows or ():
            try:
                channel_val, role_val = row["channel_id"], row["role_id"]
            except (KeyError, IndexError, TypeError):
                channel_val, role_val = row[0], row[1]
            mappings.append(
                {"channel_id": str(channel_val), "role_id": str(role_val)}
            )
        return mappings

    async def _ensure_server_snapshot_table(self) -> None:
        """Create the guild structure snapshot table when missing (GAP-G7R).

        Idempotent, copies ``_ensure_voice_role_tables``: CREATE TABLE
        is attempted and ORA-00955 ("name already used") swallowed;
        any other error is logged and never raised -- a missing table
        must not block startup (snapshot/restore stay inert until the
        table exists). One row per guild: the newest snapshot always
        overwrites the previous one (single recovery image, deliberate).
        """
        ddl = (
            "CREATE TABLE server_snapshots "
            "(guild_id VARCHAR2(20) PRIMARY KEY, "
            "snapshot_json CLOB NOT NULL, "
            "taken_by VARCHAR2(20) NULL, "
            "taken_at_epoch NUMBER(19) DEFAULT 0 NOT NULL, "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)"
        )
        try:
            await self.execute(ddl)
            log.info("server_snapshots table created by _ensure_server_snapshot_table.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("server_snapshots table could not be created: %s", e)
    async def set_server_snapshot(self, guild_id, snapshot) -> None:
        """Store the guild's single active snapshot, overwriting any old one.

        ``snapshot`` is a ``core.server_snapshot`` dict (or ready JSON
        string); dicts are serialized with the core helper so the
        stored payload always matches ``snapshot_from_json``.
        """
        from core.server_snapshot import snapshot_to_json

        payload = snapshot if isinstance(snapshot, str) else snapshot_to_json(snapshot or {})
        taken_at = 0
        taken_by = None
        if isinstance(snapshot, dict):
            try:
                taken_at = int(float(snapshot.get("taken_at", 0) or 0))
            except (TypeError, ValueError):
                taken_at = 0
            taken_by = str(snapshot.get("taken_by") or "") or None
        await self.execute(
            "INSERT OR REPLACE INTO server_snapshots "
            "(guild_id, snapshot_json, taken_by, taken_at_epoch, updated_at) "
            "VALUES (?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), payload, taken_by, taken_at,
        )
    async def get_server_snapshot(self, guild_id) -> dict | None:
        """Return the guild's stored snapshot dict, or None when absent/corrupt."""
        from core.server_snapshot import snapshot_from_json

        row = await self.fetchone(
            "SELECT snapshot_json FROM server_snapshots WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            raw = row["snapshot_json"]
        except (KeyError, IndexError, TypeError):
            raw = row[0]
        return snapshot_from_json(raw)

    async def _ensure_ticket_g9r_tables(self) -> None:
        """Create the GAP-G9R ticket tables and depth-settings columns.

        Idempotent, copies ``_ensure_ticket_depth_tables``: CREATE
        TABLE statements are attempted and ORA-00955 swallowed;
        errors are logged and never raised. ``ticket_pre_forms``
        binds at most one forms-engine form to each ticket category
        (keyed by the category channel id the guild configured).
        ``ticket_autoclose_reminders`` is separate from
        ``ticket_reminders`` so the one-shot stale reminder and the
        one-shot auto-close warning never suppress each other. The
        two ALTERs add the auto-close thresholds to
        ``ticket_depth_settings`` on pre-existing databases (new
        databases get them from the CREATE in
        ``_ensure_ticket_depth_tables`` companions / column defaults).
        """
        ddl_statements = (
            (
                "ticket_pre_forms",
                "CREATE TABLE ticket_pre_forms "
                "(guild_id VARCHAR2(20) NOT NULL, category_id VARCHAR2(20) NOT NULL, "
                "form_id VARCHAR2(200) NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, category_id))",
            ),
            (
                "ticket_autoclose_reminders",
                "CREATE TABLE ticket_autoclose_reminders "
                "(guild_id VARCHAR2(20) NOT NULL, ticket_id VARCHAR2(200) NOT NULL, "
                "channel_id VARCHAR2(20) NULL, reminded_at_epoch NUMBER NULL, "
                "PRIMARY KEY (guild_id, ticket_id))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_ticket_g9r_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)
        for column, ddl in (
            ("autoclose_hours",
             "ALTER TABLE ticket_depth_settings ADD (autoclose_hours NUMBER DEFAULT 0)"),
            ("autoclose_grace_hours",
             "ALTER TABLE ticket_depth_settings ADD (autoclose_grace_hours NUMBER DEFAULT 24)"),
        ):
            try:
                await self.execute(ddl)
                log.info("ticket_depth_settings.%s column added.", column)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("ticket_depth_settings.%s column could not be added: %s", column, e)
    async def get_ticket_pre_form(self, guild_id, category_id) -> str | None:
        """Return the pre-ticket form id bound to a category, or None."""
        if category_id in (None, ""):
            return None
        row = await self.fetchone(
            "SELECT form_id FROM ticket_pre_forms "
            "WHERE guild_id = ? AND category_id = ?",
            str(guild_id), str(category_id),
        )
        if row is None:
            return None
        try:
            value = row["form_id"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return str(value) if value else None
    async def set_ticket_pre_form(self, guild_id, category_id, form_id=None) -> None:
        """Bind (or, with ``form_id=None``, clear) a category's pre-form."""
        if form_id in (None, ""):
            await self.execute(
                "DELETE FROM ticket_pre_forms "
                "WHERE guild_id = ? AND category_id = ?",
                str(guild_id), str(category_id),
            )
            return
        await self.execute(
            "INSERT OR REPLACE INTO ticket_pre_forms "
            "(guild_id, category_id, form_id, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(category_id), str(form_id),
        )
    async def record_ticket_autoclose_reminder(self, guild_id, ticket_id,
                                               channel_id,
                                               reminded_at_epoch) -> bool:
        """Record the single auto-close warning; True only when new.

        Existence-first like ``record_ticket_reminder``: a second
        warning attempt for the same ticket returns False without
        writing, so the warning is posted exactly once per ticket.
        """
        existing = await self.fetchone(
            "SELECT ticket_id FROM ticket_autoclose_reminders "
            "WHERE guild_id = ? AND ticket_id = ?",
            str(guild_id), str(ticket_id),
        )
        if existing is not None:
            return False
        await self.execute(
            "INSERT INTO ticket_autoclose_reminders "
            "(guild_id, ticket_id, channel_id, reminded_at_epoch) "
            "VALUES (?, ?, ?, ?)",
            str(guild_id), str(ticket_id),
            str(channel_id) if channel_id else None,
            float(reminded_at_epoch) if reminded_at_epoch is not None else None,
        )
        return True

    async def _ensure_custom_command_tables(self) -> None:
        """Create the custom_commands table when missing (GAP G14).

        Idempotent, copies ``_ensure_voice_role_tables``: the CREATE
        TABLE is attempted and ORA-00955 ("name already used")
        swallowed; any other error is logged and never raised -- a
        missing table must not block startup (custom commands stay
        inert until the table exists).
        """
        ddl = (
            "CREATE TABLE custom_commands "
            "(guild_id VARCHAR2(20) NOT NULL, "
            "trigger_name VARCHAR2(64) NOT NULL, "
            "response_text VARCHAR2(2000) NOT NULL, "
            "use_embed NUMBER(1) DEFAULT 0 NOT NULL, "
            "cooldown_seconds NUMBER DEFAULT 0 NOT NULL, "
            "cooldown_scope VARCHAR2(16) DEFAULT 'user' NOT NULL, "
            "required_role_id VARCHAR2(20), "
            "created_by VARCHAR2(20), "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
            "PRIMARY KEY (guild_id, trigger_name))"
        )
        try:
            await self.execute(ddl)
            log.info("custom_commands table created by _ensure_custom_command_tables.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("custom_commands table could not be created: %s", e)
    async def get_custom_command(self, guild_id, trigger_name) -> dict | None:
        """Return one custom-command record, or None when undefined."""
        row = await self.fetchone(
            "SELECT trigger_name, response_text, use_embed, "
            "cooldown_seconds, cooldown_scope, required_role_id "
            "FROM custom_commands WHERE guild_id = ? AND trigger_name = ?",
            str(guild_id), str(trigger_name),
        )
        return self._custom_command_record(row)
    async def get_custom_commands(self, guild_id) -> list:
        """Return all custom-command records of a guild, by trigger."""
        rows = await self.fetchall(
            "SELECT trigger_name, response_text, use_embed, "
            "cooldown_seconds, cooldown_scope, required_role_id "
            "FROM custom_commands WHERE guild_id = ? ORDER BY trigger_name",
            str(guild_id),
        )
        records = []
        for row in rows or ():
            record = self._custom_command_record(row)
            if record is not None:
                records.append(record)
        return records
    async def set_custom_command(self, guild_id, trigger_name, response_text,
                                 use_embed=False, cooldown_seconds=0,
                                 cooldown_scope="user", required_role_id=None,
                                 created_by=None) -> bool:
        """Create or replace one custom command.

        Returns True when the trigger was newly created, False when
        an existing definition was overwritten. Existence-first (like
        ``add_voice_role``) because the composite-PK INSERT OR
        REPLACE -> MERGE translation cannot report creation reliably.
        """
        existing = await self.fetchone(
            "SELECT trigger_name FROM custom_commands "
            "WHERE guild_id = ? AND trigger_name = ?",
            str(guild_id), str(trigger_name),
        )
        role_value = str(required_role_id) if required_role_id else None
        if existing is None:
            await self.execute(
                "INSERT INTO custom_commands (guild_id, trigger_name, "
                "response_text, use_embed, cooldown_seconds, cooldown_scope, "
                "required_role_id, created_by, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
                str(guild_id), str(trigger_name), str(response_text),
                1 if use_embed else 0, int(cooldown_seconds or 0),
                str(cooldown_scope or "user"), role_value,
                str(created_by) if created_by else None,
            )
            return True
        await self.execute(
            "UPDATE custom_commands SET response_text = ?, use_embed = ?, "
            "cooldown_seconds = ?, cooldown_scope = ?, required_role_id = ?, "
            "updated_at = SYSTIMESTAMP "
            "WHERE guild_id = ? AND trigger_name = ?",
            str(response_text), 1 if use_embed else 0,
            int(cooldown_seconds or 0), str(cooldown_scope or "user"),
            role_value, str(guild_id), str(trigger_name),
        )
        return False
    async def delete_custom_command(self, guild_id, trigger_name) -> bool:
        """Drop one custom command; True when a row was deleted."""
        result = await self.execute(
            "DELETE FROM custom_commands "
            "WHERE guild_id = ? AND trigger_name = ?",
            str(guild_id), str(trigger_name),
        )
        return getattr(result, "rowcount", 0) == 1

    async def _ensure_flow_tables(self) -> None:
        """Create the flow_rules / flow_executions tables when missing.

        Idempotent, copies ``_ensure_custom_command_tables``: each
        CREATE TABLE is attempted and ORA-00955 ("name already used")
        swallowed; any other error is logged and never raised -- a
        missing table must not block startup (flows stay inert until
        the tables exist). Conditions/actions are stored as validated
        JSON text (``core/flows.py``); the audit table is append-only
        by convention: no accessor updates its rows, and the sole
        delete path is the bounded retention prune run at startup
        from ``Database.init``.
        """
        ddls = (
            (
                "flow_rules",
                "CREATE TABLE flow_rules "
                "(rule_id VARCHAR2(40) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "name VARCHAR2(128), "
                "event_type VARCHAR2(32) NOT NULL, "
                "conditions_json VARCHAR2(4000), "
                "actions_json VARCHAR2(4000) NOT NULL, "
                "state VARCHAR2(16) DEFAULT 'draft' NOT NULL, "
                "created_by VARCHAR2(20), "
                "owner_role_ids_json VARCHAR2(4000), "
                "tier VARCHAR2(4), "
                "version VARCHAR2(64), "
                "cooldown_seconds NUMBER DEFAULT 0 NOT NULL, "
                "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (rule_id))",
            ),
            (
                "flow_executions",
                "CREATE TABLE flow_executions "
                "(execution_id VARCHAR2(40) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "rule_id VARCHAR2(40), "
                "rule_version VARCHAR2(64), "
                "trace_id VARCHAR2(64), "
                "depth NUMBER DEFAULT 0 NOT NULL, "
                "trigger_type VARCHAR2(32), "
                "trigger_actor_id VARCHAR2(20), "
                "rule_owner_id VARCHAR2(20), "
                "action_kind VARCHAR2(32), "
                "action_tier VARCHAR2(4), "
                # FLOW-P3 3C: registry key for invoke_command rows
                # (NULL = not an invoke); guarded ALTER below adds it
                # to pre-existing tables.
                "flow_command_key VARCHAR2(64), "
                "target_member_id VARCHAR2(20), "
                "target_channel_id VARCHAR2(20), "
                "target_role_id VARCHAR2(20), "
                "outcome VARCHAR2(32) NOT NULL, "
                "reason_code VARCHAR2(64), "
                "rendered_preview_hash VARCHAR2(64), "
                "rendered_preview_len NUMBER, "
                "target_name VARCHAR2(256), "
                "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (execution_id))",
            ),
            (
                # Phase 2 reward ledger (FLOW-P2): one row per paid
                # grant_xp/grant_coins. Backs the daily/weekly caps in
                # core.flows and the idempotent single-payment claim
                # (a re-fired trace finds its row and never pays twice).
                # No bare keyword column names (menu_mode lesson).
                "flow_reward_ledger",
                "CREATE TABLE flow_reward_ledger "
                "(ledger_id VARCHAR2(40) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "rule_id VARCHAR2(40), "
                "trace_id VARCHAR2(64), "
                "reward_kind VARCHAR2(16), "
                "target_member_id VARCHAR2(20), "
                "amount_value NUMBER NOT NULL, "
                "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (ledger_id))",
            ),
            (
                # Node-graph editing representation (FLOW-WEB-N8N-API):
                # one row per rule, graph JSON alongside the rule. The
                # rule row stays the execution source of truth; this
                # table only preserves builder layout/params. CLOB
                # because a graph with template params can exceed the
                # VARCHAR2(4000) JSON columns on flow_rules.
                "flow_rule_graphs",
                "CREATE TABLE flow_rule_graphs "
                "(rule_id VARCHAR2(40) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "graph_json CLOB, "
                "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (rule_id))",
            ),
            (
                # Persisted guard state (FLOW-NIGHT-6 item 4): actor
                # cooldown stamps (key "a:...") and breaker snapshots
                # (key "b:...") must survive restarts; token buckets
                # deliberately stay in memory (bounded burst refill).
                "flow_guard_state",
                "CREATE TABLE flow_guard_state "
                "(state_key VARCHAR2(256) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "rule_id VARCHAR2(40) NOT NULL, "
                "actor_id VARCHAR2(20), "
                "stamp_ts NUMBER, "
                "denials_json VARCHAR2(4000), "
                "error_streak NUMBER DEFAULT 0 NOT NULL, "
                "target_streak NUMBER DEFAULT 0 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (state_key))",
            ),
            (
                # FLOW-P3 3C per-guild invoke grants (design §3.4.2/§7):
                # one row per (guild, flow_command_key). Grants only
                # narrow the code registry; a grant for a dropped key
                # stays inert because the registry gate runs first.
                # No bare keyword column names (house DDL lesson).
                "flow_command_allowlist",
                "CREATE TABLE flow_command_allowlist "
                "(allow_id VARCHAR2(40) NOT NULL, "
                "guild_id VARCHAR2(20) NOT NULL, "
                "flow_command_key VARCHAR2(64), "
                "flow_granted_by VARCHAR2(20), "
                "flow_granted_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (allow_id))",
            ),
            (
                # Voice-time persistence (FLOW-VOICE-PERSISTENCE):
                # per-(guild, user, UTC day) flushed voice/stream
                # seconds. Additive only — created here even while
                # FLOW_VOICE_PERSISTENCE_ENABLED is off (no reads or
                # writes happen then). Day attribution v1: a segment
                # is credited whole to its close day (UTC); the read
                # path sums all days, preserving the lifetime meaning.
                # No backfill — pre-enable totals were never recorded.
                # No bare keyword column names (house DDL lesson);
                # PK registered in TABLE_PRIMARY_KEYS above.
                "flow_voice_day_totals",
                "CREATE TABLE flow_voice_day_totals "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "user_id VARCHAR2(20) NOT NULL, "
                "day VARCHAR2(10) NOT NULL, "
                "voice_seconds NUMBER DEFAULT 0 NOT NULL, "
                "stream_seconds NUMBER DEFAULT 0 NOT NULL, "
                "PRIMARY KEY (guild_id, user_id, day))",
            ),
        )
        for table, ddl in ddls:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_flow_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)
        # FLOW-P3 3C: flow_command_key on pre-existing flow_executions
        # tables (guarded ALTER, house pattern; duplicate-column
        # errors — Oracle ORA-01430 / SQLite wording — are success).
        try:
            await self.execute(
                "ALTER TABLE flow_executions ADD (flow_command_key VARCHAR2(64))")
            log.info("flow_command_key column added by _ensure_flow_tables.")
        except Exception as e:
            msg = str(e)
            if ("01430" in msg or "00955" in msg
                    or "already exists" in msg.lower()
                    or "duplicate column" in msg.lower()):
                pass
            else:
                log.error("flow_command_key column could not be added: %s", e)
        # FLOW-LOAD: the hot read paths filter by guild (daily-cap COUNT
        # per event, rule loads) over append-only tables; without these
        # indexes every event pays a growing full scan. Idempotent:
        # a same-named index raises ORA-00955 on later startups.
        for index_ddl in (
            "CREATE INDEX ix_flow_exec_g_c "
            "ON flow_executions (guild_id, created_at)",
            "CREATE INDEX ix_flow_rules_g_s "
            "ON flow_rules (guild_id, state)",
        ):
            try:
                await self.execute(index_ddl)
                log.info("flow index created by _ensure_flow_tables.")
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("flow index could not be created: %s", e)

    async def get_flow_rules(self, guild_id, states=None) -> list:
        """Return flow rule records for one guild (optionally filtered)."""
        if states:
            marks = ", ".join("?" for _ in states)
            rows = await self.fetchall(
                "SELECT rule_id, guild_id, name, event_type, conditions_json, "
                "actions_json, state, created_by, owner_role_ids_json, tier, "
                "version, cooldown_seconds FROM flow_rules "
                f"WHERE guild_id = ? AND state IN ({marks}) ORDER BY created_at",
                str(guild_id), *[str(s) for s in states],
            )
        else:
            rows = await self.fetchall(
                "SELECT rule_id, guild_id, name, event_type, conditions_json, "
                "actions_json, state, created_by, owner_role_ids_json, tier, "
                "version, cooldown_seconds FROM flow_rules "
                "WHERE guild_id = ? ORDER BY created_at",
                str(guild_id),
            )
        records = []
        for row in rows or ():
            record = self._flow_rule_record(row)
            if record is not None:
                records.append(record)
        return records

    async def get_flow_rule(self, guild_id, rule_id) -> dict | None:
        """Return one flow rule record, or None when undefined."""
        row = await self.fetchone(
            "SELECT rule_id, guild_id, name, event_type, conditions_json, "
            "actions_json, state, created_by, owner_role_ids_json, tier, "
            "version, cooldown_seconds FROM flow_rules "
            "WHERE guild_id = ? AND rule_id = ?",
            str(guild_id), str(rule_id),
        )
        return self._flow_rule_record(row)

    async def get_flow_rule_by_name(self, guild_id, name) -> dict | None:
        """Return one flow rule by display name, or None."""
        row = await self.fetchone(
            "SELECT rule_id, guild_id, name, event_type, conditions_json, "
            "actions_json, state, created_by, owner_role_ids_json, tier, "
            "version, cooldown_seconds FROM flow_rules "
            "WHERE guild_id = ? AND name = ?",
            str(guild_id), str(name),
        )
        return self._flow_rule_record(row)

    async def create_flow_rule(self, guild_id, record) -> None:
        """Insert one validated flow rule record (see core.flows)."""
        import json as _json

        await self.execute(
            "INSERT INTO flow_rules (rule_id, guild_id, name, event_type, "
            "conditions_json, actions_json, state, created_by, "
            "owner_role_ids_json, tier, version, cooldown_seconds, "
            "created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP, SYSTIMESTAMP)",
            str(record["id"]), str(guild_id), str(record.get("name") or ""),
            str(record["event_type"]),
            _json.dumps(record.get("conditions") or [], ensure_ascii=False),
            _json.dumps(record.get("actions") or [], ensure_ascii=False),
            str(record.get("state") or "draft"),
            str(record.get("created_by")) if record.get("created_by") else None,
            _json.dumps([str(r) for r in (record.get("owner_role_ids_snapshot") or ())]),
            str(record.get("tier") or "L0"),
            str(record.get("version") or ""),
            int(record.get("cooldown_seconds") or 0),
        )

    async def update_flow_rule(self, guild_id, rule_id, record) -> None:
        """Replace a rule's content/state (edits are new revisions)."""
        import json as _json

        await self.execute(
            "UPDATE flow_rules SET name = ?, event_type = ?, "
            "conditions_json = ?, actions_json = ?, state = ?, "
            "owner_role_ids_json = ?, tier = ?, version = ?, "
            "cooldown_seconds = ?, updated_at = SYSTIMESTAMP "
            "WHERE guild_id = ? AND rule_id = ?",
            str(record.get("name") or ""), str(record["event_type"]),
            _json.dumps(record.get("conditions") or [], ensure_ascii=False),
            _json.dumps(record.get("actions") or [], ensure_ascii=False),
            str(record.get("state") or "draft"),
            _json.dumps([str(r) for r in (record.get("owner_role_ids_snapshot") or ())]),
            str(record.get("tier") or "L0"),
            str(record.get("version") or ""),
            int(record.get("cooldown_seconds") or 0),
            str(guild_id), str(rule_id),
        )

    async def delete_flow_rule(self, guild_id, rule_id) -> bool:
        """Delete one flow rule; True when a row was deleted."""
        result = await self.execute(
            "DELETE FROM flow_rules WHERE guild_id = ? AND rule_id = ?",
            str(guild_id), str(rule_id),
        )
        deleted = getattr(result, "rowcount", 0) == 1
        if deleted:
            # Graph rows are subordinate editing state; never orphan one.
            try:
                await self.execute(
                    "DELETE FROM flow_rule_graphs "
                    "WHERE guild_id = ? AND rule_id = ?",
                    str(guild_id), str(rule_id),
                )
            except Exception as e:
                log.error("flow_rule_graphs cleanup failed (rule=%s): %s",
                          rule_id, e)
        return deleted

    async def get_flow_graph(self, guild_id, rule_id) -> dict | None:
        """Return the stored node graph for one rule, or None.

        Corrupt stored JSON reads as None (the API then serves a
        generated graph from the rule): a broken editing view must
        never break rule reads or execution.
        """
        import json as _json

        row = await self.fetchone(
            "SELECT graph_json FROM flow_rule_graphs "
            "WHERE guild_id = ? AND rule_id = ?",
            str(guild_id), str(rule_id),
        )
        if not row:
            return None
        try:
            value = row["graph_json"]
        except (KeyError, IndexError, TypeError):
            try:
                value = row[0]
            except (KeyError, IndexError, TypeError):
                return None
        if value is None:
            return None
        if hasattr(value, "read"):  # Oracle CLOB LOB object
            try:
                value = value.read()
            except Exception:
                return None
        try:
            graph = _json.loads(value)
        except Exception:
            return None
        return graph if isinstance(graph, dict) else None

    async def put_flow_graph(self, guild_id, rule_id, graph) -> None:
        """Store (upsert) the node graph for one rule."""
        import json as _json

        payload = _json.dumps(graph, ensure_ascii=False)
        result = await self.execute(
            "UPDATE flow_rule_graphs SET graph_json = ?, "
            "updated_at = SYSTIMESTAMP WHERE guild_id = ? AND rule_id = ?",
            payload, str(guild_id), str(rule_id),
        )
        if getattr(result, "rowcount", 0) != 1:
            await self.execute(
                "INSERT INTO flow_rule_graphs (rule_id, guild_id, "
                "graph_json, created_at, updated_at) "
                "VALUES (?, ?, ?, SYSTIMESTAMP, SYSTIMESTAMP)",
                str(rule_id), str(guild_id), payload,
            )

    async def count_flow_rules(self, guild_id, states=None) -> int:
        """Count flow rules for one guild (optionally by state)."""
        if states:
            marks = ", ".join("?" for _ in states)
            row = await self.fetchone(
                f"SELECT COUNT(*) AS n FROM flow_rules "
                f"WHERE guild_id = ? AND state IN ({marks})",
                str(guild_id), *[str(s) for s in states],
            )
        else:
            row = await self.fetchone(
                "SELECT COUNT(*) AS n FROM flow_rules WHERE guild_id = ?",
                str(guild_id),
            )
        try:
            return int(row["n"]) if row else 0
        except Exception:
            return 0

    async def count_flow_dry_runs(self, guild_id, rule_id, version) -> int:
        """Count dry-run audit rows for one rule content version."""
        row = await self.fetchone(
            "SELECT COUNT(*) AS n FROM flow_executions "
            "WHERE guild_id = ? AND rule_id = ? AND rule_version = ? "
            "AND outcome = 'dry_run'",
            str(guild_id), str(rule_id), str(version),
        )
        try:
            return int(row["n"]) if row else 0
        except Exception:
            return 0

    async def count_flow_executions_today(self, guild_id) -> int:
        """Count today's flow executions for the daily guild cap."""
        row = await self.fetchone(
            "SELECT COUNT(*) AS n FROM flow_executions "
            "WHERE guild_id = ? AND created_at >= TRUNC(SYSTIMESTAMP)",
            str(guild_id),
        )
        try:
            return int(row["n"]) if row else 0
        except Exception:
            return 0

    async def record_flow_execution(self, guild_id, row) -> None:
        """Append one audit row (append-only apart from the startup
        retention prune; never updated)."""
        await self.execute(
            "INSERT INTO flow_executions (execution_id, guild_id, rule_id, "
            "rule_version, trace_id, depth, trigger_type, trigger_actor_id, "
            "rule_owner_id, action_kind, action_tier, flow_command_key, "
            "target_member_id, target_channel_id, target_role_id, outcome, reason_code, "
            "rendered_preview_hash, rendered_preview_len, target_name, "
            "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
            "?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(row["execution_id"]), str(guild_id),
            str(row["rule_id"]) if row.get("rule_id") else None,
            str(row["rule_version"]) if row.get("rule_version") else None,
            str(row["trace_id"]) if row.get("trace_id") else None,
            int(row.get("depth") or 0),
            str(row["trigger_type"]) if row.get("trigger_type") else None,
            str(row["trigger_actor_id"]) if row.get("trigger_actor_id") else None,
            str(row["rule_owner_id"]) if row.get("rule_owner_id") else None,
            str(row["action_kind"]) if row.get("action_kind") else None,
            str(row["action_tier"]) if row.get("action_tier") else None,
            str(row["flow_command_key"]) if row.get("flow_command_key") else None,
            str(row["target_member_id"]) if row.get("target_member_id") else None,
            str(row["target_channel_id"]) if row.get("target_channel_id") else None,
            str(row["target_role_id"]) if row.get("target_role_id") else None,
            str(row["outcome"]), str(row["reason_code"] or ""),
            str(row["rendered_preview_hash"]) if row.get("rendered_preview_hash") else None,
            int(row["rendered_preview_len"]) if row.get("rendered_preview_len") is not None else None,
            str(row["target_name"])[:256] if row.get("target_name") else None,
        )

    async def prune_old_flow_executions(self, days=None, guild_id=None) -> int:
        """Delete flow_executions rows older than the retention window.

        Bounded retention for the append-only audit table (its sole
        delete path): rows with ``created_at`` older than ``days``
        are removed. ``days`` defaults to
        ``FLOW_EXECUTION_RETENTION_DAYS`` (90) resolved per call;
        ``<= 0`` disables the prune (0 deleted, nothing touched) and
        an unparseable explicit ``days`` deletes nothing.
        ``guild_id`` scopes the delete to one guild; omitting it
        prunes globally (the startup call from ``Database.init``).
        The window SQL copies ``sum_flow_rewards``'
        NUMTODSINTERVAL dialect. Returns the deleted row count;
        DB errors propagate (the startup caller logs, never raises).
        """
        if days is None:
            days = flow_execution_retention_days()
        try:
            days = int(days)
        except (TypeError, ValueError):
            return 0
        if days <= 0:
            return 0
        window = "created_at < SYSTIMESTAMP - NUMTODSINTERVAL(?, 'DAY')"
        if guild_id:
            result = await self.execute(
                f"DELETE FROM flow_executions WHERE guild_id = ? AND {window}",
                str(guild_id), days,
            )
        else:
            result = await self.execute(
                f"DELETE FROM flow_executions WHERE {window}", days,
            )
        deleted = getattr(result, "rowcount", 0) or 0
        return int(deleted) if deleted > 0 else 0

    async def _prune_older_than(self, table, column, days, guild_id=None) -> int:
        """DELETE rows with ``column`` older than ``days`` (internal).

        ``table``/``column`` are fixed internal literals from the two
        public wrappers below, never caller input. Same contract as
        ``prune_old_flow_executions``: ``days`` already resolved by the
        wrapper; unparseable -> 0 deleted, ``<= 0`` -> 0 deleted.
        """
        try:
            days = int(days)
        except (TypeError, ValueError):
            return 0
        if days <= 0:
            return 0
        window = f"{column} < SYSTIMESTAMP - NUMTODSINTERVAL(?, 'DAY')"
        if guild_id:
            result = await self.execute(
                f"DELETE FROM {table} WHERE guild_id = ? AND {window}",
                str(guild_id), days,
            )
        else:
            result = await self.execute(
                f"DELETE FROM {table} WHERE {window}", days,
            )
        deleted = getattr(result, "rowcount", 0) or 0
        return int(deleted) if deleted > 0 else 0

    async def prune_old_channel_stats(self, days=None, guild_id=None) -> int:
        """Delete channel_message_stats rows stale beyond the window.

        FLOW13-RETENTION (P06-F5): rows are cumulative per
        (guild, channel, user) with ``updated_at`` = last counted
        message in that channel, so the prune deletes a member's
        whole counter for a channel they have been silent in longer
        than ``FLOW_STATS_RETENTION_DAYS`` (365; ``<= 0`` off). The
        startup caller in ``Database.init`` runs it right after
        ``_ensure_analytics_tables``. ``guild_id`` scopes the delete.
        Returns the deleted row count; DB errors propagate (the
        startup caller logs, never raises).
        """
        if days is None:
            days = channel_stats_retention_days()
        return await self._prune_older_than(
            "channel_message_stats", "updated_at", days, guild_id
        )

    async def prune_old_db_event_logs(self, days=None, guild_id=None) -> int:
        """Delete db_event_logs rows older than the retention window.

        FLOW13-RETENTION (P06-F5): the append-only event log (its
        ``details`` can carry deleted/edited message content) is
        bounded at ``FLOW_LOG_RETENTION_DAYS`` (365; ``<= 0`` off)
        instead of growing forever. ``guild_id`` scopes the delete
        to one guild; omitting it prunes globally (the startup call
        from ``Database.init``). Returns the deleted row count; DB
        errors propagate (the startup caller logs, never raises).
        """
        if days is None:
            days = db_event_log_retention_days()
        return await self._prune_older_than(
            "db_event_logs", "timestamp", days, guild_id
        )

    async def get_flow_executions(self, guild_id, limit=50, rule_id=None) -> list:
        """Return newest-first flow audit rows for one guild (bounded).

        Read-only accessor for the dashboard audit list (WEB-FLOW-API):
        no accessor updates rows; old rows are removed only by the
        startup retention prune (``prune_old_flow_executions``).
        ``LIMIT ?`` is translated to FETCH FIRST for Oracle by
        ``_translate_query`` and stays native on SQLite.
        """
        try:
            limit = max(1, min(200, int(limit or 50)))
        except (TypeError, ValueError):
            limit = 50
        if rule_id:
            rows = await self.fetchall(
                "SELECT execution_id, guild_id, rule_id, rule_version, "
                "trace_id, depth, trigger_type, trigger_actor_id, "
                "rule_owner_id, action_kind, action_tier, "
                "target_member_id, target_channel_id, target_role_id, "
                "outcome, reason_code, rendered_preview_hash, "
                "rendered_preview_len, target_name, created_at, "
                "flow_command_key FROM flow_executions "
                "WHERE guild_id = ? AND rule_id = ? "
                "ORDER BY created_at DESC LIMIT ?",
                str(guild_id), str(rule_id), limit,
            )
        else:
            rows = await self.fetchall(
                "SELECT execution_id, guild_id, rule_id, rule_version, "
                "trace_id, depth, trigger_type, trigger_actor_id, "
                "rule_owner_id, action_kind, action_tier, "
                "target_member_id, target_channel_id, target_role_id, "
                "outcome, reason_code, rendered_preview_hash, "
                "rendered_preview_len, target_name, created_at, "
                "flow_command_key FROM flow_executions "
                "WHERE guild_id = ? ORDER BY created_at DESC LIMIT ?",
                str(guild_id), limit,
            )
        records = []
        for row in rows or ():
            record = self._flow_execution_record(row)
            if record is not None:
                records.append(record)
        return records

    async def flow_command_granted(self, guild_id, flow_command_key) -> bool:
        """True when this guild holds a 3C grant for the registry key.

        Grants only narrow the code registry (design §3.4.2): the
        dispatcher checks the registry key first, so a grant naming a
        dropped key is inert. Read errors propagate to the caller,
        which fails closed (``invoke_guild_denied``).
        """
        if not guild_id or not flow_command_key:
            return False
        row = await self.fetchone(
            "SELECT allow_id FROM flow_command_allowlist "
            "WHERE guild_id = ? AND flow_command_key = ?",
            str(guild_id), str(flow_command_key),
        )
        return row is not None

    async def grant_flow_command(self, guild_id, flow_command_key, granted_by) -> bool:
        """Record one per-guild invoke grant (existence-first, bound params)."""
        if not guild_id or not flow_command_key:
            return False
        if await self.flow_command_granted(guild_id, flow_command_key):
            return True
        import uuid as _uuid
        await self.execute(
            "INSERT INTO flow_command_allowlist "
            "(allow_id, guild_id, flow_command_key, flow_granted_by, flow_granted_at) "
            "VALUES (?, ?, ?, ?, SYSTIMESTAMP)",
            _uuid.uuid4().hex, str(guild_id), str(flow_command_key),
            str(granted_by) if granted_by else None,
        )
        return True

    async def revoke_flow_command(self, guild_id, flow_command_key) -> bool:
        """Delete one per-guild invoke grant. True when a row was removed.

        Revoking only narrows access, so this accessor deliberately
        does not re-check the code registry: a grant left behind by a
        dropped registry key must stay removable.
        """
        if not guild_id or not flow_command_key:
            return False
        if not await self.flow_command_granted(guild_id, flow_command_key):
            return False
        await self.execute(
            "DELETE FROM flow_command_allowlist "
            "WHERE guild_id = ? AND flow_command_key = ?",
            str(guild_id), str(flow_command_key),
        )
        return True

    async def list_flow_command_grants(self, guild_id) -> list:
        """All invoke grants for one guild, oldest first (bound params)."""
        if not guild_id:
            return []
        rows = await self.fetchall(
            "SELECT flow_command_key, flow_granted_by, flow_granted_at "
            "FROM flow_command_allowlist WHERE guild_id = ? "
            "ORDER BY flow_granted_at, flow_command_key",
            str(guild_id),
        )
        records = []
        for row in rows or ():
            try:
                key = row["flow_command_key"]
                granted_by = row["flow_granted_by"]
                granted_at = row["flow_granted_at"]
            except (KeyError, IndexError, TypeError):
                try:
                    key, granted_by, granted_at = row[0], row[1], row[2]
                except (KeyError, IndexError, TypeError):
                    continue
            if not key:
                continue
            records.append({
                "flow_command_key": str(key),
                "flow_granted_by": str(granted_by) if granted_by else None,
                "flow_granted_at": str(granted_at) if granted_at else None,
            })
        return records

    async def _ensure_intent_metric_tables(self) -> None:
        """Create the AI Phase 0 intent-metric counter table when missing.

        Idempotent, copies ``_ensure_starboard_tables``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (intent metrics stay inert until it exists).
        Only normalized keys are stored here (see core.intent_metrics).
        """
        try:
            await self.execute(
                "CREATE TABLE intent_metric_counters "
                "(metric_kind VARCHAR2(32) NOT NULL, "
                "metric_key VARCHAR2(160) NOT NULL, "
                "metric_count NUMBER DEFAULT 0 NOT NULL, "
                "first_seen_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "last_seen_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (metric_kind, metric_key))"
            )
            log.info("intent_metric_counters table created by _ensure_intent_metric_tables.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("intent_metric_counters table could not be created: %s", e)
    async def record_intent_metric(self, kind, key) -> bool:
        """Increment one aggregate intent counter. True when written.

        Existence-first like ``add_voice_role``: fetch, then UPDATE
        the count or INSERT a fresh row. Unknown kinds and empty
        keys are refused so raw/free-form text can never be stored
        through this accessor.
        """
        if kind not in INTENT_METRIC_KINDS or not key:
            return False
        clean_key = str(key)[:160]
        existing = await self.fetchone(
            "SELECT metric_count FROM intent_metric_counters "
            "WHERE metric_kind = ? AND metric_key = ?",
            str(kind),
            clean_key,
        )
        if existing is None:
            await self.execute(
                "INSERT INTO intent_metric_counters "
                "(metric_kind, metric_key, metric_count) VALUES (?, ?, 1)",
                str(kind),
                clean_key,
            )
        else:
            await self.execute(
                "UPDATE intent_metric_counters "
                "SET metric_count = metric_count + 1, last_seen_at = SYSTIMESTAMP "
                "WHERE metric_kind = ? AND metric_key = ?",
                str(kind),
                clean_key,
            )
        return True
    async def get_intent_metric_summary(self, limit_per_kind: int = 20) -> dict:
        """Top counters per kind: ``{kind: [(key, count), ...]}``.

        Ordered by count descending, then key ascending; sliced in
        Python so the same query works on Oracle and sqlite.
        """
        rows = await self.fetchall(
            "SELECT metric_kind, metric_key, metric_count "
            "FROM intent_metric_counters "
            "ORDER BY metric_kind, metric_count DESC, metric_key",
        )
        summary: dict[str, list] = {}
        for row in rows or ():
            try:
                kind_val = row["metric_kind"]
                key_val = row["metric_key"]
                count_val = row["metric_count"]
            except (KeyError, IndexError, TypeError):
                kind_val, key_val, count_val = row[0], row[1], row[2]
            bucket = summary.setdefault(str(kind_val), [])
            if len(bucket) < int(limit_per_kind):
                bucket.append((str(key_val), int(count_val)))
        return summary

    async def _ensure_guild_string_overrides(self) -> None:
        """Create the per-guild string override table when missing.

        Idempotent, copies ``_ensure_welcome_settings``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (welcome/onboarding text then simply uses the
        locale defaults). This runs only from ``connect()``; no schema
        change is applied to a live DB by hand here.
        """
        ddl = (
            "CREATE TABLE guild_string_overrides "
            "(guild_id VARCHAR2(20) NOT NULL, "
            "string_key VARCHAR2(80) NOT NULL, "
            "text VARCHAR2(1000) NOT NULL, "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
            "PRIMARY KEY (guild_id, string_key))"
        )
        try:
            await self.execute(ddl)
            log.info("guild_string_overrides table created by _ensure_guild_string_overrides.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("guild_string_overrides table could not be created: %s", e)
    async def get_guild_string_overrides(self, guild_id) -> dict:
        """Return ``{string_key: text}`` overrides stored for one guild."""
        rows = await self.fetchall(
            "SELECT string_key, text FROM guild_string_overrides WHERE guild_id = ?",
            str(guild_id),
        )
        overrides: dict[str, str] = {}
        for row in rows or []:
            try:
                key = row["string_key"]
                text = row["text"]
            except (KeyError, IndexError, TypeError):
                key, text = row[0], row[1]
            if key is not None and text is not None:
                overrides[str(key)] = str(text)
        return overrides
    async def set_guild_string_override(self, guild_id, string_key, text) -> None:
        """Upsert one guild string override; blank text deletes the row."""
        cleaned = str(text).strip() if text is not None else ""
        if not cleaned:
            await self.delete_guild_string_override(guild_id, string_key)
            return
        await self.execute(
            "INSERT OR REPLACE INTO guild_string_overrides "
            "(guild_id, string_key, text, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(string_key), cleaned,
        )
    async def delete_guild_string_override(self, guild_id, string_key) -> None:
        """Delete one guild string override (no-op when absent)."""
        await self.execute(
            "DELETE FROM guild_string_overrides WHERE guild_id = ? AND string_key = ?",
            str(guild_id), str(string_key),
        )

    async def _ensure_analytics_tables(self) -> None:
        """Create the community-analytics tables when missing.

        Idempotent, copies ``_ensure_voice_role_tables``: each CREATE
        TABLE is attempted and ORA-00955 ("name already used")
        swallowed; any other error is logged and never raised -- a
        missing table must not block startup (analytics stay inert
        until the tables exist).
        """
        ddl_statements = (
            (
                "channel_message_stats",
                "CREATE TABLE channel_message_stats "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "channel_id VARCHAR2(20) NOT NULL, "
                "user_id VARCHAR2(20) NOT NULL, "
                "message_count NUMBER(12) DEFAULT 0 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, channel_id, user_id))",
            ),
            (
                "activity_role_settings",
                "CREATE TABLE activity_role_settings "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "enabled NUMBER(1) DEFAULT 0 NOT NULL, "
                "active_role_id VARCHAR2(20), "
                "inactive_role_id VARCHAR2(20), "
                "window_days NUMBER(6) DEFAULT 30 NOT NULL, "
                "min_messages NUMBER(10) DEFAULT 1 NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
            (
                "activity_role_grants",
                "CREATE TABLE activity_role_grants "
                "(guild_id VARCHAR2(20) NOT NULL, "
                "user_id VARCHAR2(20) NOT NULL, "
                "role_id VARCHAR2(20) NOT NULL, "
                "granted_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, user_id, role_id))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_analytics_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)
    async def increment_channel_message_stat(self, guild_id, channel_id, user_id) -> None:
        """Count one message for (guild, channel, member).

        Copies the leveling pattern: INSERT OR IGNORE the zero row,
        then UPDATE the counter and ``updated_at`` -- the latter is
        the member's last-activity signal for activity roles.
        """
        await self.execute(
            "INSERT OR IGNORE INTO channel_message_stats "
            "(guild_id, channel_id, user_id, message_count) VALUES (?, ?, ?, 0)",
            str(guild_id), str(channel_id), str(user_id),
        )
        await self.execute(
            "UPDATE channel_message_stats "
            "SET message_count = message_count + 1, updated_at = SYSTIMESTAMP "
            "WHERE guild_id = ? AND channel_id = ? AND user_id = ?",
            str(guild_id), str(channel_id), str(user_id),
        )
    async def get_top_channel_stats(self, guild_id) -> list:
        """Return ``{"channel_id", "total"}`` rows for a guild (unsorted).

        Aggregation is one GROUP BY over the guild's stat rows; the
        number of distinct channels is bounded by the guild's channel
        count, so ranking/limiting happens in ``core.analytics``.
        """
        rows = await self.fetchall(
            "SELECT channel_id, SUM(message_count) AS total "
            "FROM channel_message_stats WHERE guild_id = ? GROUP BY channel_id",
            str(guild_id),
        )
        result = []
        for row in rows or ():
            try:
                channel_val, total_val = row["channel_id"], row["total"]
            except (KeyError, IndexError, TypeError):
                channel_val, total_val = row[0], row[1]
            result.append({"channel_id": str(channel_val), "total": total_val})
        return result
    async def get_member_channel_stats(self, guild_id, user_id) -> list:
        """Return ``{"channel_id", "message_count"}`` rows for one member."""
        rows = await self.fetchall(
            "SELECT channel_id, message_count FROM channel_message_stats "
            "WHERE guild_id = ? AND user_id = ?",
            str(guild_id), str(user_id),
        )
        result = []
        for row in rows or ():
            try:
                channel_val, count_val = row["channel_id"], row["message_count"]
            except (KeyError, IndexError, TypeError):
                channel_val, count_val = row[0], row[1]
            result.append({"channel_id": str(channel_val), "message_count": count_val})
        return result
    async def get_guild_activity_summaries(self, guild_id) -> list:
        """Return one ``{user_id,total,last_active}`` row per active member.

        One aggregate query per guild; the caller iterates the
        guild's cached members in memory (documented large-guild
        limit: members Discord has not cached are not reconciled).
        """
        rows = await self.fetchall(
            "SELECT user_id, SUM(message_count) AS total, "
            "MAX(updated_at) AS last_active "
            "FROM channel_message_stats WHERE guild_id = ? GROUP BY user_id",
            str(guild_id),
        )
        result = []
        for row in rows or ():
            try:
                user_val = row["user_id"]
                total_val = row["total"]
                last_val = row["last_active"]
            except (KeyError, IndexError, TypeError):
                user_val, total_val, last_val = row[0], row[1], row[2]
            result.append(
                {"user_id": str(user_val), "total": total_val, "last_active": last_val}
            )
        return result
    async def get_activity_role_settings(self, guild_id) -> dict | None:
        """Return the parsed activity-role settings, or None (unconfigured)."""
        from core.analytics import parse_activity_settings

        row = await self.fetchone(
            "SELECT enabled, active_role_id, inactive_role_id, window_days, "
            "min_messages FROM activity_role_settings WHERE guild_id = ?",
            str(guild_id),
        )
        return parse_activity_settings(row)
    async def set_activity_role_config(
        self,
        guild_id,
        *,
        active_role_id=ANALYTICS_UNSET,
        inactive_role_id=ANALYTICS_UNSET,
        window_days=ANALYTICS_UNSET,
        min_messages=ANALYTICS_UNSET,
        enabled=ANALYTICS_UNSET,
    ) -> dict:
        """Upsert activity-role settings, keeping unstated fields.

        ``ANALYTICS_UNSET`` (the module-level sentinel) means "keep
        the stored value"; passing None for a role clears it.
        Returns the resulting parsed settings.
        """
        existing = await self.get_activity_role_settings(guild_id) or {
            "enabled": False,
            "active_role_id": None,
            "inactive_role_id": None,
            "window_days": 30,
            "min_messages": 1,
        }

        def _pick(new_value, old_value):
            return old_value if new_value is ANALYTICS_UNSET else new_value

        merged = {
            "enabled": _pick(enabled, existing["enabled"]),
            "active_role_id": _pick(active_role_id, existing["active_role_id"]),
            "inactive_role_id": _pick(inactive_role_id, existing["inactive_role_id"]),
            "window_days": _pick(window_days, existing["window_days"]),
            "min_messages": _pick(min_messages, existing["min_messages"]),
        }
        await self.execute(
            "INSERT OR REPLACE INTO activity_role_settings "
            "(guild_id, enabled, active_role_id, inactive_role_id, window_days, "
            "min_messages, updated_at) VALUES (?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id),
            1 if merged["enabled"] else 0,
            str(merged["active_role_id"]) if merged["active_role_id"] is not None else None,
            str(merged["inactive_role_id"]) if merged["inactive_role_id"] is not None else None,
            int(merged["window_days"]),
            int(merged["min_messages"]),
        )
        return await self.get_activity_role_settings(guild_id) or merged
    async def clear_activity_role_settings(self, guild_id) -> bool:
        """Delete the guild's activity-role settings row."""
        result = await self.execute(
            "DELETE FROM activity_role_settings WHERE guild_id = ?",
            str(guild_id),
        )
        return getattr(result, "rowcount", 0) == 1
    async def record_activity_role_grant(self, guild_id, user_id, role_id) -> None:
        """Remember that this feature granted a role (provenance)."""
        await self.execute(
            "INSERT OR REPLACE INTO activity_role_grants "
            "(guild_id, user_id, role_id, granted_at) VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(user_id), str(role_id),
        )
    async def remove_activity_role_grant(self, guild_id, user_id, role_id) -> bool:
        """Drop one provenance row; True when a row was deleted."""
        result = await self.execute(
            "DELETE FROM activity_role_grants "
            "WHERE guild_id = ? AND user_id = ? AND role_id = ?",
            str(guild_id), str(user_id), str(role_id),
        )
        return getattr(result, "rowcount", 0) == 1
    async def get_activity_role_grants(self, guild_id, user_id=None) -> list:
        """Return ``{"user_id", "role_id"}`` provenance rows for a guild."""
        if user_id is None:
            rows = await self.fetchall(
                "SELECT user_id, role_id FROM activity_role_grants "
                "WHERE guild_id = ?",
                str(guild_id),
            )
        else:
            rows = await self.fetchall(
                "SELECT user_id, role_id FROM activity_role_grants "
                "WHERE guild_id = ? AND user_id = ?",
                str(guild_id), str(user_id),
            )
        result = []
        for row in rows or ():
            try:
                user_val, role_val = row["user_id"], row["role_id"]
            except (KeyError, IndexError, TypeError):
                user_val, role_val = row[0], row[1]
            result.append({"user_id": str(user_val), "role_id": str(role_val)})
        return result

    async def _ensure_rep_tables(self) -> None:
        """Create the reputation ledger/reward tables when missing.

        Idempotent, copies ``_ensure_invite_tables``: each CREATE TABLE
        is attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (rep stays inert until the tables exist).
        ``rep_rewards`` is deliberately separate from ``level_rewards``
        and ``invite_rewards``: reputation thresholds use their own
        keys and never overwrite the other systems' role mappings.
        ``given_at_epoch`` (seconds since the epoch) keeps the rolling
        cooldown windows portable and testable.
        """
        ddl_statements = (
            (
                "rep_events",
                "CREATE TABLE rep_events "
                "(guild_id VARCHAR2(20) NOT NULL, giver_id VARCHAR2(20) NOT NULL, "
                "target_id VARCHAR2(20) NOT NULL, given_at_epoch NUMBER(19) NOT NULL, "
                "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, giver_id, target_id, given_at_epoch))",
            ),
            (
                "rep_rewards",
                "CREATE TABLE rep_rewards "
                "(guild_id VARCHAR2(20) NOT NULL, min_rep NUMBER(10) NOT NULL, "
                "role_id VARCHAR2(20) NOT NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL, "
                "PRIMARY KEY (guild_id, min_rep))",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_rep_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)
    async def record_rep(self, guild_id, giver_id, target_id, given_at_epoch) -> None:
        """Append one rep gift to the ledger at ``given_at_epoch``."""
        await self.execute(
            "INSERT INTO rep_events "
            "(guild_id, giver_id, target_id, given_at_epoch) VALUES (?, ?, ?, ?)",
            str(guild_id), str(giver_id), str(target_id), int(given_at_epoch),
        )
    async def get_rep_total(self, guild_id, user_id) -> int:
        """Return the total rep a member has received in a guild."""
        row = await self.fetchone(
            "SELECT COUNT(*) AS rep_total FROM rep_events "
            "WHERE guild_id = ? AND target_id = ?",
            str(guild_id), str(user_id),
        )
        if row is None:
            return 0
        try:
            value = row["rep_total"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return int(value or 0)
    async def get_rep_given_count(self, guild_id, giver_id, since_epoch) -> int:
        """Return how much rep a giver gave at/after ``since_epoch``."""
        row = await self.fetchone(
            "SELECT COUNT(*) AS given_count FROM rep_events "
            "WHERE guild_id = ? AND giver_id = ? AND given_at_epoch >= ?",
            str(guild_id), str(giver_id), int(since_epoch),
        )
        if row is None:
            return 0
        try:
            value = row["given_count"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return int(value or 0)
    async def get_last_rep_at(self, guild_id, giver_id, target_id):
        """Return the epoch of the last giver->target rep, or None."""
        row = await self.fetchone(
            "SELECT MAX(given_at_epoch) AS last_at FROM rep_events "
            "WHERE guild_id = ? AND giver_id = ? AND target_id = ?",
            str(guild_id), str(giver_id), str(target_id),
        )
        if row is None:
            return None
        try:
            value = row["last_at"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return int(value) if value is not None else None
    async def get_rep_leaderboard(self, guild_id, limit: int = 10) -> list:
        """Return ``[(user_id, rep_total), ...]`` best first.

        Ties break by user id ascending so the order is deterministic
        for equal totals (the pure ``sort_leaderboard`` in core.rep
        pins the same ordering for in-memory rows).
        """
        try:
            limit = max(1, min(int(limit), 100))
        except (TypeError, ValueError):
            limit = 10
        rows = await self.fetchall(
            "SELECT target_id, COUNT(*) AS rep_total FROM rep_events "
            "WHERE guild_id = ? GROUP BY target_id "
            "ORDER BY rep_total DESC, target_id ASC "
            f"LIMIT {limit}",
            str(guild_id),
        )
        entries = []
        for row in rows or []:
            try:
                user_id, total = row["target_id"], row["rep_total"]
            except (KeyError, IndexError, TypeError):
                user_id, total = row[0], row[1]
            entries.append((str(user_id), int(total or 0)))
        return entries
    async def set_rep_reward(self, guild_id, min_rep: int, role_id) -> None:
        """Upsert one reputation threshold -> role mapping."""
        await self.execute(
            "INSERT OR REPLACE INTO rep_rewards (guild_id, min_rep, role_id, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), int(min_rep), str(role_id),
        )
    async def remove_rep_reward(self, guild_id, min_rep: int) -> bool:
        """Delete one reputation threshold mapping; True when a row went."""
        result = await self.execute(
            "DELETE FROM rep_rewards WHERE guild_id = ? AND min_rep = ?",
            str(guild_id), int(min_rep),
        )
        return getattr(result, "rowcount", 0) == 1
    async def get_rep_rewards(self, guild_id) -> list:
        """Return ``[(min_rep, role_id), ...]`` ascending by threshold."""
        rows = await self.fetchall(
            "SELECT min_rep, role_id FROM rep_rewards WHERE guild_id = ? "
            "ORDER BY min_rep ASC",
            str(guild_id),
        )
        entries = []
        for row in rows or []:
            try:
                threshold, role_id = row["min_rep"], row["role_id"]
            except (KeyError, IndexError, TypeError):
                threshold, role_id = row[0], row[1]
            entries.append((int(threshold), str(role_id)))
        return entries

    async def get_level_rewards(self, guild_id) -> list:
        """Return ``[(level, role_id), ...]`` ascending by level.

        Backs the web leveling-rewards editor and the leveling cog's
        grant-time cache refresh. ``level_rewards`` is the same table
        ``level reward_add`` and the setup panel write.
        """
        rows = await self.fetchall(
            "SELECT level, role_id FROM level_rewards WHERE guild_id = ? "
            "ORDER BY level ASC",
            str(guild_id),
        )
        entries = []
        for row in rows or []:
            try:
                level, role_id = row["level"], row["role_id"]
            except (KeyError, IndexError, TypeError):
                level, role_id = row[0], row[1]
            entries.append((int(level), str(role_id)))
        return entries

    async def replace_level_rewards(self, guild_id, rewards) -> list:
        """Replace all leveling role rewards for a guild.

        ``rewards`` is an iterable of ``(level, role_id)`` pairs, already
        validated by the caller. The delete commits before the insert
        (see ``execute``), mirroring the form-update replace pattern;
        validation happens before any write so a bad payload never
        reaches here.
        """
        await self.execute(
            "DELETE FROM level_rewards WHERE guild_id = ?",
            str(guild_id),
        )
        pairs = [(str(guild_id), int(level), str(role_id)) for level, role_id in rewards]
        if pairs:
            await self.executemany(
                "INSERT INTO level_rewards (guild_id, level, role_id) VALUES (?, ?, ?)",
                pairs,
            )
        return await self.get_level_rewards(guild_id)

    async def _ensure_level_reward_settings(self) -> None:
        """Create the per-guild level-reward mode table when missing.

        Idempotent, copies ``_ensure_welcome_settings``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (the grant path then falls back to the
        historical 'stack' behaviour, no row means 'stack').

        A dedicated one-row-per-guild table (not a new column on
        ``level_settings``): ``replace_level_settings`` DELETEs and
        re-INSERTs that row on every web level-settings save, which
        would silently wipe a mode column living there, and a guild
        may have reward rows with no ``level_settings`` row at all.
        """
        ddl = (
            "CREATE TABLE level_reward_settings "
            "(guild_id VARCHAR2(20) PRIMARY KEY, "
            "reward_mode VARCHAR2(20) DEFAULT 'stack' NOT NULL)"
        )
        try:
            await self.execute(ddl)
            log.info("level_reward_settings table created by _ensure_level_reward_settings.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("level_reward_settings table could not be created: %s", e)

    async def get_level_reward_mode(self, guild_id) -> str:
        """Return one guild's level-reward mode: 'stack' or 'sequential'.

        Absent row, NULL, or any unexpected value reads as 'stack' --
        the historical accumulate-roles behaviour -- so existing
        guilds keep working unchanged with no migration write.
        """
        row = await self.fetchone(
            "SELECT reward_mode FROM level_reward_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return "stack"
        try:
            value = row["reward_mode"]
        except (KeyError, IndexError, TypeError):
            try:
                value = row[0]
            except (KeyError, IndexError, TypeError):
                return "stack"
        value = str(value or "").strip().lower()
        return value if value in ("stack", "sequential") else "stack"

    async def set_level_reward_mode(self, guild_id, mode) -> str:
        """Persist one guild's level-reward mode (DELETE+INSERT replace).

        ``mode`` must be 'stack' or 'sequential' (caller/API validates;
        anything else raises ValueError before any write). Plain
        DELETE+INSERT keeps the statement Oracle-safe like
        ``replace_level_rewards``. Returns the stored normalized mode.
        """
        normalized = str(mode or "").strip().lower()
        if normalized not in ("stack", "sequential"):
            raise ValueError(f"invalid level reward mode: {mode!r}")
        await self.execute(
            "DELETE FROM level_reward_settings WHERE guild_id = ?",
            str(guild_id),
        )
        await self.execute(
            "INSERT INTO level_reward_settings (guild_id, reward_mode) VALUES (?, ?)",
            str(guild_id),
            normalized,
        )
        return normalized

    async def get_level_settings(self, guild_id) -> dict:
        """Return one guild's leveling settings as a plain dict.

        ``{"channel_id": str|None, "min_xp": int|None, "max_xp": int|None,
        "ignored_channel_ids": [str, ...],
        "multipliers": [(role_id, float), ...]}``

        Reads the same rows the Discord writers maintain
        (``level_settings`` via ``level channel_set``/``xp_rate_set`` and
        the setup wizard, ``level_ignores`` via ``level ignore_add``,
        ``level_multipliers`` via ``level multiplier_add``); NULL/absent
        values stay None here -- the cog applies its 15/25 defaults.
        Also backs the leveling cog's TTL cache refresh, so web writes
        (PUT /api/level-settings) reach the running bot without a restart.
        """
        def _val(row, key, idx):
            try:
                return row[key]
            except (KeyError, IndexError, TypeError):
                try:
                    return row[idx]
                except (KeyError, IndexError, TypeError):
                    return None

        row = await self.fetchone(
            "SELECT level_channel_id, min_xp, max_xp FROM level_settings "
            "WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            channel_id, min_xp, max_xp = None, None, None
        else:
            channel_val = _val(row, "level_channel_id", 0)
            channel_id = str(channel_val) if channel_val is not None else None
            min_val = _val(row, "min_xp", 1)
            max_val = _val(row, "max_xp", 2)
            min_xp = int(min_val) if min_val is not None else None
            max_xp = int(max_val) if max_val is not None else None

        ignore_rows = await self.fetchall(
            "SELECT channel_id FROM level_ignores WHERE guild_id = ? "
            "ORDER BY channel_id ASC",
            str(guild_id),
        )
        ignored = [
            str(_val(r, "channel_id", 0))
            for r in (ignore_rows or [])
            if _val(r, "channel_id", 0) is not None
        ]

        mult_rows = await self.fetchall(
            "SELECT role_id, multiplier FROM level_multipliers "
            "WHERE guild_id = ? ORDER BY multiplier DESC, role_id ASC",
            str(guild_id),
        )
        multipliers = [
            (str(_val(r, "role_id", 0)), float(_val(r, "multiplier", 1)))
            for r in (mult_rows or [])
            if _val(r, "role_id", 0) is not None and _val(r, "multiplier", 1) is not None
        ]

        return {
            "channel_id": channel_id,
            "min_xp": min_xp,
            "max_xp": max_xp,
            "ignored_channel_ids": ignored,
            "multipliers": multipliers,
        }

    async def replace_level_settings(
        self, guild_id, channel_id, min_xp, max_xp, ignored_channel_ids, multipliers
    ) -> dict:
        """Replace one guild's leveling settings (all three tables).

        Delete-then-insert per table (the replace_level_rewards pattern;
        plain INSERTs stay Oracle-safe), mirroring the Discord writers'
        statements: one ``level_settings`` row, ``level_ignores`` rows,
        ``level_multipliers`` rows. Caller validates everything before
        any write, so a bad payload never reaches here. Returns the
        re-read settings dict.
        """
        gid = str(guild_id)
        await self.execute(
            "DELETE FROM level_settings WHERE guild_id = ?",
            gid,
        )
        await self.execute(
            "INSERT INTO level_settings "
            "(guild_id, level_channel_id, min_xp, max_xp) VALUES (?, ?, ?, ?)",
            gid,
            str(channel_id) if channel_id is not None else None,
            int(min_xp) if min_xp is not None else None,
            int(max_xp) if max_xp is not None else None,
        )
        await self.execute(
            "DELETE FROM level_ignores WHERE guild_id = ?",
            gid,
        )
        ignore_pairs = [(gid, str(c)) for c in (ignored_channel_ids or [])]
        if ignore_pairs:
            await self.executemany(
                "INSERT INTO level_ignores (guild_id, channel_id) VALUES (?, ?)",
                ignore_pairs,
            )
        await self.execute(
            "DELETE FROM level_multipliers WHERE guild_id = ?",
            gid,
        )
        mult_pairs = [
            (gid, str(role_id), float(multiplier))
            for role_id, multiplier in (multipliers or [])
        ]
        if mult_pairs:
            await self.executemany(
                "INSERT INTO level_multipliers "
                "(guild_id, role_id, multiplier) VALUES (?, ?, ?)",
                mult_pairs,
            )
        return await self.get_level_settings(guild_id)

    async def _ensure_member_update_log_columns(self) -> None:
        """Add the GAP-G21R log toggles to log_settings/db_log_settings.

        Idempotent, copies ``_ensure_suggestion_log_column``: each ALTER
        is attempted and ORA-00955 (column already exists) swallowed; any
        other error is logged and never raised -- a missing toggle column
        must not block startup (the listeners treat a missing/NULL toggle
        as on, matching the pre-migration behaviour). New columns default
        to 1 (on), like the other log toggles.
        """
        for table in ("log_settings", "db_log_settings"):
            for column in MEMBER_UPDATE_LOG_TOGGLE_COLUMNS:
                try:
                    await self.execute(
                        f"ALTER TABLE {table} ADD ({column} NUMBER(1) DEFAULT 1)"
                    )
                    log.info("%s.%s column added by _ensure_member_update_log_columns.", table, column)
                except Exception as e:
                    msg = str(e)
                    if "00955" in msg or "already exists" in msg.lower():
                        pass
                    else:
                        log.error("%s.%s could not be added: %s", table, column, e)

    @staticmethod
    def _custom_command_record(row):
        """Map one custom_commands row (dict or tuple) to a record dict."""
        if row is None or isinstance(row, (str, bytes)):
            return None
        record = {}
        for index, column in enumerate(CUSTOM_COMMAND_COLUMNS):
            try:
                value = row[column]
            except (KeyError, IndexError, TypeError):
                try:
                    value = row[index]
                except (IndexError, TypeError, KeyError):
                    return None
            record[column] = value
        record["use_embed"] = bool(int(record["use_embed"])) if record["use_embed"] is not None else False
        try:
            record["cooldown_seconds"] = int(record["cooldown_seconds"] or 0)
        except (TypeError, ValueError):
            record["cooldown_seconds"] = 0
        record["required_role_id"] = str(record["required_role_id"]) if record["required_role_id"] else None
        return record

    @staticmethod
    def _flow_rule_record(row):
        """Map one flow_rules row (dict or tuple) to a record dict."""
        import json as _json

        if row is None or isinstance(row, (str, bytes)):
            return None
        columns = (
            "rule_id", "guild_id", "name", "event_type", "conditions_json",
            "actions_json", "state", "created_by", "owner_role_ids_json",
            "tier", "version", "cooldown_seconds",
        )
        record = {}
        for index, column in enumerate(columns):
            try:
                value = row[column]
            except (KeyError, IndexError, TypeError):
                try:
                    value = row[index]
                except (IndexError, TypeError, KeyError):
                    return None
            record[column] = value
        try:
            conditions = _json.loads(record.get("conditions_json") or "[]")
        except Exception:
            conditions = []
        try:
            actions = _json.loads(record.get("actions_json") or "[]")
        except Exception:
            actions = []
        try:
            snapshot = _json.loads(record.get("owner_role_ids_json") or "[]")
        except Exception:
            snapshot = []
        try:
            cooldown = int(record.get("cooldown_seconds") or 0)
        except (TypeError, ValueError):
            cooldown = 0
        return {
            "id": str(record["rule_id"]),
            "guild_id": str(record["guild_id"]) if record.get("guild_id") else None,
            "name": str(record.get("name") or ""),
            "event_type": str(record.get("event_type") or ""),
            "conditions": conditions if isinstance(conditions, list) else [],
            "actions": actions if isinstance(actions, list) else [],
            "state": str(record.get("state") or "draft"),
            "created_by": str(record["created_by"]) if record.get("created_by") else None,
            "owner_role_ids_snapshot": [str(r) for r in snapshot] if isinstance(snapshot, list) else [],
            "tier": str(record.get("tier") or "L0"),
            "version": str(record.get("version") or ""),
            "cooldown_seconds": max(0, cooldown),
        }

    @staticmethod
    def _flow_execution_record(row):
        """Map one flow_executions row (dict or tuple) to a record dict."""
        if row is None or isinstance(row, (str, bytes)):
            return None
        columns = (
            "execution_id", "guild_id", "rule_id", "rule_version",
            "trace_id", "depth", "trigger_type", "trigger_actor_id",
            "rule_owner_id", "action_kind", "action_tier",
            "target_member_id", "target_channel_id", "target_role_id",
            "outcome", "reason_code", "rendered_preview_hash",
            "rendered_preview_len", "target_name", "created_at",
            "flow_command_key",
        )
        if isinstance(row, (tuple, list)) and len(row) == 15:
            # Observability queries select an explicit 15-column
            # projection; map that shape by its own column order.
            columns = (
                "execution_id", "rule_id", "rule_version", "trigger_type",
                "trigger_actor_id", "rule_owner_id", "action_kind",
                "action_tier", "target_member_id", "target_channel_id",
                "target_role_id", "outcome", "reason_code", "target_name",
                "created_at",
            )
        record = {}
        for index, column in enumerate(columns):
            try:
                value = row[column]
            except (KeyError, IndexError, TypeError):
                if column == "flow_command_key":
                    # Pre-3C projections have no such column; NULL there
                    # means "not an invoke", never a malformed row.
                    record[column] = None
                    continue
                try:
                    value = row[index]
                except (IndexError, TypeError, KeyError):
                    return None
            record[column] = value

        def _text(key):
            value = record.get(key)
            return str(value) if value is not None else None

        try:
            depth = int(record.get("depth") or 0)
        except (TypeError, ValueError):
            depth = 0
        preview_len = record.get("rendered_preview_len")
        try:
            preview_len = int(preview_len) if preview_len is not None else None
        except (TypeError, ValueError):
            preview_len = None
        created_at = record.get("created_at")
        return {
            "execution_id": str(record["execution_id"]) if record.get("execution_id") else None,
            "guild_id": _text("guild_id"),
            "rule_id": _text("rule_id"),
            "rule_version": _text("rule_version"),
            "trace_id": _text("trace_id"),
            "depth": depth,
            "trigger_type": _text("trigger_type"),
            "trigger_actor_id": _text("trigger_actor_id"),
            "rule_owner_id": _text("rule_owner_id"),
            "action_kind": _text("action_kind"),
            "action_tier": _text("action_tier"),
            "target_member_id": _text("target_member_id"),
            "target_channel_id": _text("target_channel_id"),
            "target_role_id": _text("target_role_id"),
            "outcome": str(record.get("outcome") or ""),
            "reason_code": _text("reason_code"),
            "rendered_preview_hash": _text("rendered_preview_hash"),
            "rendered_preview_len": preview_len,
            "target_name": _text("target_name"),
            "created_at": str(created_at) if created_at is not None else None,
            "flow_command_key": _text("flow_command_key"),
        }

    async def flow_reward_exists(self, guild_id, rule_id, trace_id, reward_kind, target_member_id) -> bool:
        """True when this exact grant (rule + trace + kind + target)
        was already claimed — the idempotent single-payment check."""
        if not trace_id:
            return False
        row = await self.fetchone(
            "SELECT ledger_id FROM flow_reward_ledger "
            "WHERE guild_id = ? AND rule_id = ? AND trace_id = ? "
            "AND reward_kind = ? AND target_member_id = ?",
            str(guild_id), str(rule_id), str(trace_id),
            str(reward_kind), str(target_member_id),
        )
        return row is not None
    async def claim_flow_reward(self, guild_id, row) -> bool:
        """Claim one reward payment; False when already claimed.

        ``row`` carries ledger_id, rule_id, trace_id, reward_kind,
        target_member_id, amount_value. Check-then-insert in one
        bot process; the trace key makes a re-fired event a no-op
        instead of a second payment. The claim lands before the
        payout so a failed payout over-counts (conservative) rather
        than under-counting against the caps.
        """
        if await self.flow_reward_exists(
            guild_id, row.get("rule_id"), row.get("trace_id"),
            row.get("reward_kind"), row.get("target_member_id"),
        ):
            return False
        await self.execute(
            "INSERT INTO flow_reward_ledger (ledger_id, guild_id, rule_id, "
            "trace_id, reward_kind, target_member_id, amount_value, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(row["ledger_id"]), str(guild_id),
            str(row["rule_id"]) if row.get("rule_id") else None,
            str(row["trace_id"]) if row.get("trace_id") else None,
            str(row["reward_kind"]),
            str(row["target_member_id"]) if row.get("target_member_id") else None,
            int(row.get("amount_value") or 0),
        )
        return True
    async def sum_flow_rewards(self, guild_id, reward_kind, target_member_id=None, days=1) -> int:
        """Total granted amount of one kind inside the trailing
        window (``days``); guild-wide when no target is given."""
        window = (
            "AND created_at >= SYSTIMESTAMP - NUMTODSINTERVAL(?, 'DAY')"
        )
        if target_member_id:
            row = await self.fetchone(
                "SELECT NVL(SUM(amount_value), 0) AS total FROM flow_reward_ledger "
                f"WHERE guild_id = ? AND reward_kind = ? AND target_member_id = ? {window}",
                str(guild_id), str(reward_kind), str(target_member_id), int(days),
            )
        else:
            row = await self.fetchone(
                "SELECT NVL(SUM(amount_value), 0) AS total FROM flow_reward_ledger "
                f"WHERE guild_id = ? AND reward_kind = ? {window}",
                str(guild_id), str(reward_kind), int(days),
            )
        try:
            return int(row["total"]) if row else 0
        except Exception:
            return 0

    async def add_flow_voice_seconds(self, guild_id, user_id, day,
                                     voice_seconds, stream_seconds) -> None:
        """Additively credit flushed voice/stream seconds for one day.

        Single-statement ``ON CONFLICT`` upsert (translator rewrites
        it to an Oracle MERGE keyed on the PK; SQLite runs it
        natively): increments, never sets, so overlapping closes
        cannot lose each other's seconds. A 0/0 credit writes
        nothing. ``day`` is the UTC close day (``YYYY-MM-DD``) —
        the segment is credited whole to that day (v1 documented
        boundary; the lifetime read sum is unaffected).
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

        One PK-prefix aggregate over the pair's day rows. Returns
        ``(0, 0)`` when the pair has no rows yet.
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

    async def get_flow_actor_stamps(self, guild_id, actor_id) -> dict:
        """Persisted (rule_id -> epoch stamp) cooldowns for one actor."""
        rows = await self.fetchall(
            "SELECT rule_id, stamp_ts FROM flow_guard_state "
            "WHERE guild_id = ? AND actor_id = ? AND stamp_ts IS NOT NULL",
            str(guild_id), str(actor_id),
        )
        stamps = {}
        for row in rows or ():
            try:
                rule_id = row["rule_id"]
                stamp = row["stamp_ts"]
            except (KeyError, IndexError, TypeError):
                try:
                    rule_id, stamp = row[0], row[1]
                except (IndexError, TypeError):
                    continue
            try:
                stamps[str(rule_id)] = float(stamp)
            except (TypeError, ValueError):
                continue
        return stamps

    async def upsert_flow_actor_stamp(self, guild_id, rule_id, actor_id,
                                      stamp_ts) -> None:
        """Persist one (guild, rule, actor) cooldown stamp (epoch)."""
        await self.execute(
            "INSERT OR REPLACE INTO flow_guard_state "
            "(state_key, guild_id, rule_id, actor_id, stamp_ts, updated_at) "
            "VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)",
            _flow_actor_state_key(guild_id, rule_id, actor_id),
            str(guild_id), str(rule_id), str(actor_id), float(stamp_ts),
        )

    async def get_flow_breaker_states(self, guild_id) -> dict:
        """Persisted breaker snapshots: rule_id -> snapshot dict."""
        rows = await self.fetchall(
            "SELECT rule_id, denials_json, error_streak, target_streak "
            "FROM flow_guard_state "
            "WHERE guild_id = ? AND actor_id IS NULL",
            str(guild_id),
        )
        states = {}
        for row in rows or ():
            values = []
            for index, column in enumerate(
                    ("rule_id", "denials_json", "error_streak", "target_streak")):
                try:
                    values.append(row[column])
                except (KeyError, IndexError, TypeError):
                    try:
                        values.append(row[index])
                    except (IndexError, TypeError):
                        values.append(None)
            rule_id, denials_json, error_streak, target_streak = values
            try:
                import json as _json

                stamps = _json.loads(denials_json or "[]")
            except Exception:
                stamps = []
            try:
                streak_value = int(error_streak or 0)
            except (TypeError, ValueError):
                streak_value = 0
            try:
                target_value = int(target_streak or 0)
            except (TypeError, ValueError):
                target_value = 0
            states[str(rule_id)] = {
                "denial_stamps": stamps if isinstance(stamps, list) else [],
                "error_streak": streak_value,
                "target_streak": target_value,
            }
        return states

    async def upsert_flow_breaker_state(self, guild_id, rule_id,
                                        denial_stamps, error_streak,
                                        target_streak) -> None:
        """Persist one (guild, rule) breaker snapshot."""
        import json as _json

        await self.execute(
            "INSERT OR REPLACE INTO flow_guard_state "
            "(state_key, guild_id, rule_id, actor_id, stamp_ts, "
            "denials_json, error_streak, target_streak, updated_at) "
            "VALUES (?, ?, ?, NULL, NULL, ?, ?, ?, SYSTIMESTAMP)",
            _flow_breaker_state_key(guild_id, rule_id),
            str(guild_id), str(rule_id),
            _json.dumps([float(s) for s in (denial_stamps or ())]),
            int(error_streak or 0), int(target_streak or 0),
        )

    async def get_recent_flow_executions(self, guild_id, limit=10, rule_id=None) -> list:
        """Return the newest audit rows for one guild (owner-visible view).

        ``limit`` is clamped to 1..25 in Python before it is spliced
        into FETCH FIRST (the house pattern at the log queries), so the
        literal is always a small safe integer. Rows are newest first.
        """
        from core.flows import clamp_recent_limit

        capped = clamp_recent_limit(limit)
        sql = (
            "SELECT execution_id, rule_id, rule_version, trigger_type, "
            "trigger_actor_id, rule_owner_id, action_kind, action_tier, "
            "target_member_id, target_channel_id, target_role_id, outcome, "
            "reason_code, target_name, created_at FROM flow_executions "
            "WHERE guild_id = ?"
        )
        params = [str(guild_id)]
        if rule_id:
            sql += " AND rule_id = ?"
            params.append(str(rule_id))
        sql += f" ORDER BY created_at DESC FETCH FIRST {capped} ROWS ONLY"
        rows = await self.fetchall(sql, *params)
        records = []
        for row in rows or ():
            record = self._flow_execution_record(row)
            if record is not None:
                records.append(record)
        return records

    async def get_flow_rule_counters(self, guild_id, rule_id=None) -> list:
        """Return SQL-grouped audit counts for the counters surface.

        One row per (rule_id, outcome, reason_code) with the count and
        the newest timestamp in the group; ``core.flows``
        ``summarize_execution_rows`` turns these into per-rule counters
        (derived from the audit table — no duplicated counter state).
        """
        sql = (
            "SELECT rule_id, outcome, reason_code, COUNT(*) AS n, "
            "MAX(created_at) AS last_at FROM flow_executions "
            "WHERE guild_id = ?"
        )
        params = [str(guild_id)]
        if rule_id:
            sql += " AND rule_id = ?"
            params.append(str(rule_id))
        sql += " GROUP BY rule_id, outcome, reason_code"
        rows = await self.fetchall(sql, *params)
        grouped = []
        for row in rows or ():
            record = {}
            for column in ("rule_id", "outcome", "reason_code", "n", "last_at"):
                try:
                    record[column] = row[column]
                except Exception:
                    record[column] = None
            grouped.append(record)
        return grouped








