"""DDL guard: no bare reserved/risky column names in production DDL.

Live-incident context (2026-12-15): a column literally named ``mode`` in a
``CREATE TABLE`` passed every sqlite-backed fake-DB test but failed on the
real Oracle database with ORA-00904 (``MODE`` is an Oracle reserved word),
so two tables were never born live. The fix renamed them to ``menu_mode``
/ ``lock_mode``; this suite is the regression guard so the next bare
``mode``/``user``/``order``/... column is caught in CI, not in production.

Scope: every ``CREATE TABLE`` and ``ALTER TABLE ... ADD`` string literal in
production Python (``core/``, ``Commands/``, ``web/`` and ``main.py``) —
i.e. the ``_ensure_*`` DDL pattern plus the registry/ban-table creators.
Test fixtures and docs are excluded (fake-DB DDL there may legitimately use
generic names), as are the DBA-run ``.sql`` scripts, which no code path
executes. Quoted identifiers (``"order"``) are legal in Oracle and are not
flagged; only bare names are guarded.

Blocklist rationale: Oracle reserved words (the ones that actually raise
ORA-00904/ORA-00933 when used unquoted as column names) plus the generic
risky names from the incident brief (``value status key type timestamp``).
Candidates audited and deliberately pruned: ``text`` and ``name`` are not
reserved in Oracle or SQLite, and ``guild_string_overrides.text`` already
exists live, so renaming it would need a data migration for no benefit.
"""

import ast
import itertools
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Oracle reserved words that may not be used unquoted as identifiers,
# plus generic risky names from the incident brief.
BLOCKLIST = frozenset(
    """
    access add all alter and any as asc audit between by char check cluster
    column comment compress connect create current date decimal default
    delete desc distinct drop else exclusive exists file float for from
    grant group having identified immediate in increment index initial
    insert integer intersect into is level like lock long maxextents minus
    mode modify nocompress not nowait null number of offline on online
    option or order pctfree prior privileges public raw rename resource
    revoke row rowid rownum rows select session set share size smallint
    start successful synonym sysdate table then to trigger uid union
    unique update user values varchar varchar2 view whenever where with
    value status key type timestamp
    """.split()
)

# Definition starters that are table constraints, not columns.
CONSTRAINT_STARTERS = frozenset(
    {"constraint", "primary", "foreign", "unique", "check", "key", "index",
     "exclude", "like"}
)

CREATE_RE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"(?P<table>\"[^\"]+\"|[\w$#]+(?:\.[\w$#]+)?)\s*\(",
    re.IGNORECASE,
)
ALTER_RE = re.compile(
    r"ALTER\s+TABLE\s+(?P<table>\"[^\"]+\"|[\w$#]+(?:\.[\w$#]+)?)"
    r"\s+ADD\s+(?:COLUMN\s+)?",
    re.IGNORECASE,
)


def _split_top_level(body):
    """Split a DDL body on commas that are not nested or quoted."""
    parts, depth, quote, cur = [], 0, None, ""
    i = 0
    while i < len(body):
        ch = body[i]
        if quote:
            cur += ch
            if ch == quote:
                if quote == "'" and i + 1 < len(body) and body[i + 1] == "'":
                    cur += body[i + 1]
                    i += 1
                else:
                    quote = None
        elif ch in "'\"":
            quote = ch
            cur += ch
        elif ch == "(":
            depth += 1
            cur += ch
        elif ch == ")":
            depth -= 1
            cur += ch
        elif ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    if cur.strip():
        parts.append(cur)
    return parts


def _matching_paren(text, start):
    """Index of the ')' matching the '(' at ``start`` (quote-aware)."""
    depth, quote = 0, None
    for i in range(start, len(text)):
        ch = text[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _column_of_definition(definition):
    """Return (name, quoted) for one column definition, or None for
    table constraints."""
    definition = definition.strip()
    if not definition:
        return None
    match = re.match(r'("?)([A-Za-z_][\w$]*)\1', definition)
    if not match:
        return None
    quoted, name = bool(match.group(1)), match.group(2)
    if not quoted and name.lower() in CONSTRAINT_STARTERS:
        return None
    return name, quoted


def extract_columns(sql):
    """Extract (kind, table, column, quoted) for each DDL column in ``sql``.

    ``kind`` is ``create`` or ``alter``. Only the column position of each
    definition is returned, so type names / keywords elsewhere in the
    statement (``VARCHAR2``, ``DEFAULT 'x'``, ...) never count.
    """
    found = []
    for match in CREATE_RE.finditer(sql):
        open_paren = match.end() - 1
        close = _matching_paren(sql, open_paren)
        if close < 0:
            continue
        for definition in _split_top_level(sql[open_paren + 1:close]):
            parsed = _column_of_definition(definition)
            if parsed:
                found.append(("create", match.group("table"), parsed[0], parsed[1]))
    for match in ALTER_RE.finditer(sql):
        rest = sql[match.end():]
        if rest.lstrip().startswith("("):
            open_paren = match.end() + rest.index("(")
            close = _matching_paren(sql, open_paren)
            if close < 0:
                continue
            for definition in _split_top_level(sql[open_paren + 1:close]):
                parsed = _column_of_definition(definition)
                if parsed:
                    found.append(
                        ("alter", match.group("table"), parsed[0], parsed[1]))
        else:
            parsed = _column_of_definition(rest)
            if parsed:
                found.append(("alter", match.group("table"), parsed[0], parsed[1]))
    return found


def _string_constants(tree):
    """Map names assigned a tuple/list/single string anywhere in the file
    to their string values, for resolving f-string DDL templates."""
    constants = {}
    for node in ast.walk(tree):
        targets, value = [], None
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        values = None
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            values = [value.value]
        elif isinstance(value, (ast.Tuple, ast.List)):
            values = [
                elt.value for elt in value.elts
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            ] or None
        if not values:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                constants.setdefault(target.id, values)
    # Loop variables bound directly to a constant collection, e.g.
    # ``for column in MEMBER_UPDATE_LOG_TOGGLE_COLUMNS`` in the
    # f-string ALTER builder of _ensure_member_update_log_columns.
    for node in ast.walk(tree):
        if not isinstance(node, ast.For):
            continue
        values = None
        if isinstance(node.iter, ast.Name):
            values = constants.get(node.iter.id)
        elif isinstance(node.iter, (ast.Tuple, ast.List)):
            values = [
                elt.value for elt in node.iter.elts
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            ] or None
        if values and isinstance(node.target, ast.Name):
            constants.setdefault(node.target.id, values)
    return constants


def _ddl_variants(node, constants):
    """All concrete strings for a literal/f-string node (template names
    resolved through ``constants``; unresolvable ones become a generic
    identifier so the surrounding column position still parses)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        option_sets = []
        for part in node.values:
            if isinstance(part, ast.Constant):
                option_sets.append([str(part.value)])
            elif isinstance(part, ast.FormattedValue) and isinstance(
                    part.value, ast.Name) and part.value.id in constants:
                option_sets.append(list(constants[part.value.id]))
            else:
                option_sets.append(["dyn_ident"])
        variants = ["".join(parts) for parts in itertools.product(*option_sets)]
        return variants[:64]
    return []


def scan_production_ddl():
    """Return (columns, creates, alters) across production Python files.

    ``columns`` is a list of (relpath, kind, table, column, quoted).
    """
    files = sorted((ROOT / "main.py",))
    for dirname in ("core", "Commands", "web"):
        base = ROOT / dirname
        if base.is_dir():
            files.extend(
                p for p in base.rglob("*.py")
                if "__pycache__" not in p.parts and "node_modules" not in p.parts
            )
    columns, creates, alters = [], 0, 0
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        constants = _string_constants(tree)
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        # Skip the Constant fragments inside JoinedStr nodes: the template
        # as a whole is scanned (once per resolved variant), so counting
        # its fragments too would double-count statements.
        joined_parts = {
            id(part)
            for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)
            for part in node.values if isinstance(part, ast.Constant)
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and id(node) in joined_parts:
                continue
            for sql in _ddl_variants(node, constants):
                if not CREATE_RE.search(sql) and not ALTER_RE.search(sql):
                    continue
                creates += len(list(CREATE_RE.finditer(sql)))
                alters += len(list(ALTER_RE.finditer(sql)))
                columns.extend(
                    (rel, kind, table, column, quoted)
                    for kind, table, column, quoted in extract_columns(sql)
                )
    return columns, creates, alters


class DdlGuardExtractionTest(unittest.TestCase):
    """The extractor itself is pinned: a guard that parses nothing (or
    flags the wrong token) would pass vacuously."""

    def test_bare_blocklisted_name_is_extracted(self):
        found = extract_columns(
            "CREATE TABLE demo (mode VARCHAR2(10) NOT NULL, user_id VARCHAR2(20))"
        )
        self.assertIn(("create", "demo", "mode", False), found)
        self.assertIn(("create", "demo", "user_id", False), found)

    def test_quoted_identifier_is_marked_quoted(self):
        found = extract_columns('CREATE TABLE demo ("order" NUMBER, kept NUMBER)')
        self.assertIn(("create", "demo", "order", True), found)
        self.assertIn(("create", "demo", "kept", False), found)

    def test_table_constraints_are_not_columns(self):
        found = extract_columns(
            "CREATE TABLE demo (gid VARCHAR2(20) NOT NULL, "
            "PRIMARY KEY (gid), UNIQUE (gid))"
        )
        self.assertEqual([c for _k, _t, c, _q in found], ["gid"])

    def test_alter_add_single_and_parenthesised(self):
        single = extract_columns(
            "ALTER TABLE demo ADD status VARCHAR2(10) DEFAULT 'x'")
        paren = extract_columns(
            "ALTER TABLE demo ADD (user NUMBER(1), note VARCHAR2(5))")
        self.assertEqual(single, [("alter", "demo", "status", False)])
        self.assertEqual(
            paren,
            [("alter", "demo", "user", False), ("alter", "demo", "note", False)],
        )

    def test_type_names_are_not_columns(self):
        found = extract_columns(
            "CREATE TABLE demo (created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)"
        )
        self.assertEqual([c for _k, _t, c, _q in found], ["created_at"])


class DdlGuardScanTest(unittest.TestCase):
    """Guard over the real tree: no bare blocklisted column in any
    production CREATE TABLE / ALTER ... ADD."""

    @classmethod
    def setUpClass(cls):
        cls.columns, cls.creates, cls.alters = scan_production_ddl()

    def test_scan_is_not_vacuous(self):
        # Lower bounds (not exact counts) so the guard cannot silently
        # shrink to scanning nothing, while still allowing new tables.
        self.assertGreaterEqual(self.creates, 30)
        self.assertGreaterEqual(self.alters, 8)
        self.assertGreaterEqual(len(self.columns), 100)
        tables = {table for _rel, _k, table, _c, _q in self.columns}
        # Tables from the live incident and the newest _ensure_* must be
        # inside the scanned set.
        self.assertIn("anti_nuke_settings", tables)
        self.assertIn("role_menus", tables)
        self.assertIn("flow_rules", tables)

    def test_no_bare_blocklisted_columns(self):
        offenders = [
            f"{rel}: {kind} {table}.{column}"
            for rel, kind, table, column, quoted in self.columns
            if not quoted and column.lower() in BLOCKLIST
        ]
        self.assertEqual(
            offenders, [],
            "bare reserved/risky column names in production DDL "
            "(rename to a prefixed form, e.g. mode -> menu_mode):\n"
            + "\n".join(offenders),
        )

    def test_incident_tables_use_prefixed_names(self):
        cols = {(table, column) for _r, _k, table, column, _q in self.columns}
        self.assertIn(("anti_nuke_settings", "lock_mode"), cols)
        self.assertIn(("role_menus", "menu_mode"), cols)
        self.assertNotIn(("anti_nuke_settings", "mode"), cols)
        self.assertNotIn(("role_menus", "mode"), cols)

    def test_flow_rule_graphs_pk_registered(self):
        # DDL audit (flow5-ddl-audit): flow_rule_graphs is created in
        # _ensure_flow_tables with PRIMARY KEY (rule_id) but was
        # missing from TABLE_PRIMARY_KEYS, so INSERT OR REPLACE ->
        # MERGE translation fell back to the first column by luck.
        # Pin the registration and the scanned DDL columns.
        from core.database import TABLE_PRIMARY_KEYS
        self.assertEqual(TABLE_PRIMARY_KEYS.get("flow_rule_graphs"),
                         ["rule_id"])
        cols = {(table, column)
                for _rel, _k, table, column, _q in self.columns}
        self.assertIn(("flow_rule_graphs", "rule_id"), cols)
        self.assertIn(("flow_rule_graphs", "guild_id"), cols)
        self.assertIn(("flow_rule_graphs", "graph_json"), cols)

    def test_dynamic_alter_columns_resolved_and_clean(self):
        # _ensure_member_update_log_columns builds its ALTER from the
        # MEMBER_UPDATE_LOG_TOGGLE_COLUMNS constant; the resolved values
        # must be what the guard checked, and they must be clean.
        toggles = {
            column for _rel, kind, _table, column, _q in self.columns
            if kind == "alter" and column.endswith("_on")
        }
        self.assertGreaterEqual(len(toggles), 3)
        for column in toggles:
            self.assertNotIn(column.lower(), BLOCKLIST)

    def test_pruned_candidates_stay_pruned_with_rationale(self):
        # `text` / `name` were audited in the incident review: neither is
        # reserved in Oracle/SQLite. If either ever appears, it must be a
        # deliberate blocklist change, not a silent drift.
        self.assertNotIn("text", BLOCKLIST)
        self.assertNotIn("name", BLOCKLIST)


if __name__ == "__main__":
    unittest.main()
