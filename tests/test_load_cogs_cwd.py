"""CWD independence test: load_cogs must find the cogs under Commands/,
Commands/administration/ and Events/ even when the CWD is outside the repo root.

main.py import requires TOKEN; the test loads it with a fake value (no network/DB).
The bot object's load_extension is replaced with a recording fake.
"""
import asyncio
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_main_module():
    os.environ.setdefault("TOKEN", "test-token-not-real")
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    spec = importlib.util.spec_from_file_location(
        "_kumiho_main_under_test", REPO_ROOT / "main.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _expected_extensions():
    expected = set()
    skip = {"moderation"}  # legacy flat Commands/moderation.py
    for d, prefix in (
        (REPO_ROOT / "Commands", "Commands"),
        (REPO_ROOT / "Commands" / "administration", "Commands.administration"),
        (REPO_ROOT / "Events", "Events"),
    ):
        for f in d.iterdir():
            if f.suffix == ".py" and not f.name.startswith("_"):
                mod = f.stem
                if prefix == "Commands" and mod in skip:
                    continue
                expected.add(f"{prefix}.{mod}")
    return expected


class TestLoadCogsCwd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = _load_main_module()

    def test_load_cogs_from_foreign_cwd(self):
        self.main.bot.load_extension = AsyncMock(return_value=None)
        old_cwd = os.getcwd()
        tmp = tempfile.mkdtemp()
        try:
            os.chdir(tmp)
            self.assertNotEqual(Path.cwd(), REPO_ROOT)
            asyncio.run(self.main.load_cogs())
        finally:
            os.chdir(old_cwd)
            shutil.rmtree(tmp, ignore_errors=True)

        called = {c.args[0] for c in self.main.bot.load_extension.await_args_list}
        expected = _expected_extensions()
        self.assertTrue(expected, "expected extension set cannot be empty (test setup)")
        self.assertEqual(called, expected)

    def test_load_cogs_does_not_use_cwd_relative_paths(self):
        # The source must not contain CWD-dependent "./Commands" etc. listings;
        # it must use a Path(__file__).parent-based BASE_DIR.
        src = (REPO_ROOT / "main.py").read_text(encoding="utf-8")
        self.assertFalse('os.listdir("./Commands")' in src)
        self.assertFalse('os.listdir("./Events")' in src)
        self.assertFalse('"./Commands/administration"' in src)
        self.assertTrue("Path(__file__)" in src)


if __name__ == "__main__":
    unittest.main()
