"""P2-5: CORS origins must be read from the CORS_ORIGINS env.

- When the env is set, the list must contain only the origins from the env (localhost is off in prod).
- When the env is absent/empty, the current default list must remain unchanged (backward-compatible behaviour).
--Whitespace must be trimmed, empty items dropped, and duplicates deduplicated.

Dependency note: importing web.api.main requires `oracledb`; if it is absent from the environment,
the test stubs the module and verifies only the CORS wiring (no connection to the DB,
`shared_db.init()` is not called).
"""
import importlib.util
import json
import os
import subprocess
import sys
import types
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("JWT_SECRET", "test-cors-secret")

try:
    importlib.import_module("oracledb")
except ImportError:
    sys.modules.setdefault("oracledb", types.ModuleType("oracledb"))

from web.api.main import (  # noqa: E402
    DEFAULT_CORS_ORIGINS,
    app,
    origins,
    parse_cors_origins,
)

EXPECTED_DEFAULT = [
    "https://kyrik.duckdns.org",
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]


def _cors_allow_origins(fetched_app):
    for mw in fetched_app.user_middleware:
        if "CORSMiddleware" in mw.cls.__name__:
            return mw.kwargs.get("allow_origins")
    return None


class TestParseCorsOrigins(unittest.TestCase):
    def test_default_constant_unchanged(self):
        self.assertEqual(DEFAULT_CORS_ORIGINS, EXPECTED_DEFAULT)

    def test_none_falls_back_to_default_when_env_unset(self):
        saved = os.environ.pop("CORS_ORIGINS", None)
        try:
            self.assertEqual(parse_cors_origins(None), EXPECTED_DEFAULT)
        finally:
            if saved is not None:
                os.environ["CORS_ORIGINS"] = saved

    def test_env_value_is_used_verbatim(self):
        raw = "https://kyrik.duckdns.org"
        self.assertEqual(parse_cors_origins(raw), ["https://kyrik.duckdns.org"])

    def test_comma_separated_with_spaces_and_empties(self):
        raw = " https://a.example ,https://b.example,, https://c.example "
        self.assertEqual(
            parse_cors_origins(raw),
            ["https://a.example", "https://b.example", "https://c.example"],
        )

    def test_duplicates_deduped_keeping_order(self):
        raw = "https://a.example,https://b.example,https://a.example"
        self.assertEqual(
            parse_cors_origins(raw), ["https://a.example", "https://b.example"]
        )

    def test_empty_or_blank_falls_back_to_default(self):
        for raw in ("", "   ", ", ,"):
            self.assertEqual(parse_cors_origins(raw), EXPECTED_DEFAULT)

    def test_default_return_is_a_copy(self):
        parsed = parse_cors_origins("")
        parsed.append("https://evil.example")
        self.assertEqual(DEFAULT_CORS_ORIGINS, EXPECTED_DEFAULT)


class TestImportTimeOrigins(unittest.TestCase):
    def test_current_import_matches_env_or_default(self):
        env_raw = os.environ.get("CORS_ORIGINS", "").strip()
        expected = (
            [o.strip() for o in env_raw.split(",") if o.strip()]
            if env_raw
            else EXPECTED_DEFAULT
        )
        self.assertEqual(origins, expected)
        self.assertEqual(_cors_allow_origins(app), expected)


def _run_fresh_import(cors_origins_value):
    """Import main in a fresh interpreter and return (origins, middleware_kwargs)."""
    script = (
        "import os, sys, types, json\n"
        "sys.path.insert(0, r'%s')\n"
        "os.environ.setdefault('JWT_SECRET', 'test-cors-secret')\n"
        "try:\n"
        "    import oracledb\n"
        "except ImportError:\n"
        "    sys.modules.setdefault('oracledb', types.ModuleType('oracledb'))\n"
        "from web.api.main import app, origins\n"
        "allow = None\n"
        "for mw in app.user_middleware:\n"
        "    if 'CORSMiddleware' in mw.cls.__name__:\n"
        "        allow = mw.kwargs.get('allow_origins')\n"
        "print(json.dumps({'origins': origins, 'allow': allow}))\n"
    ) % PROJECT_ROOT
    env = dict(os.environ)
    env["CORS_ORIGINS"] = cors_origins_value
    proc = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )
    if proc.returncode != 0:
        raise AssertionError(f"fresh import failed:\n{proc.stderr}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


class TestFreshImportEnvWiring(unittest.TestCase):
    def test_env_set_excludes_localhost_and_reaches_middleware(self):
        result = _run_fresh_import("https://kyrik.duckdns.org")
        self.assertEqual(result["origins"], ["https://kyrik.duckdns.org"])
        self.assertEqual(result["allow"], ["https://kyrik.duckdns.org"])

    def test_env_unset_empty_keeps_default_behaviour(self):
        result = _run_fresh_import("")
        self.assertEqual(result["origins"], EXPECTED_DEFAULT)
        self.assertEqual(result["allow"], EXPECTED_DEFAULT)


if __name__ == "__main__":
    unittest.main()
