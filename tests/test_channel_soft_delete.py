"""channel_cache soft-delete regresyon testleri (DB bağlantısız).

Kapsam: main.py:on_guild_channel_delete hard-delete yerine soft-delete
yapmalı; core/database.py:mark_channel_deleted aynı UPDATE'i kullanmalı;
update_channel_cache MERGE'i deleted_at'i NULL'a döndürmeli (resurrection).
"""
import ast
import asyncio
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

SOFT_DELETE_SQL = (
    "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP "
    "WHERE channel_id = ? AND deleted_at IS NULL"
)


def _handler_source() -> str:
    """main.py içindeki on_guild_channel_delete fonksiyonunun kaynak kodu."""
    path = os.path.join(PROJECT_ROOT, "main.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "on_guild_channel_delete":
            return ast.get_source_segment(open(path, encoding="utf-8").read(), node) or ""
    raise AssertionError("on_guild_channel_delete bulunamadı")


class TestChannelSoftDelete(unittest.TestCase):
    def test_main_handler_uses_soft_delete_not_hard_delete(self):
        src = _handler_source()
        self.assertIn(SOFT_DELETE_SQL, src)
        self.assertNotIn("DELETE FROM channel_cache", src)

    def test_no_hard_delete_anywhere_for_channel_cache(self):
        for rel in ("main.py", "core/database.py", "Events/server.py", "Events/voice.py"):
            path = os.path.join(PROJECT_ROOT, rel)
            if os.path.exists(path):
                self.assertNotIn(
                    "DELETE FROM channel_cache",
                    open(path, encoding="utf-8").read(),
                    f"{rel} kanal satırını hard-delete ediyor",
                )

    def test_mark_channel_deleted_sql_matches(self):
        from core.database import Database

        db = Database()
        captured = {}

        async def fake_execute(query, *args):
            captured["query"] = query
            captured["args"] = args

        db.execute = fake_execute
        asyncio.run(db.mark_channel_deleted("123"))
        self.assertEqual(captured["query"], SOFT_DELETE_SQL)
        self.assertEqual(captured["args"], ("123",))

    def test_update_channel_cache_resurrects_deleted_at_null(self):
        """Aynı kanal tekrar eklenince MERGE deleted_at'i NULL yapmalı."""
        path = os.path.join(PROJECT_ROOT, "core", "database.py")
        src = open(path, encoding="utf-8").read()
        self.assertIn("t.deleted_at = NULL", src)

    def test_active_channel_listing_filters_deleted(self):
        """Panelin aktif kanal listesi soft-deleted satırları gizlemeli."""
        path = os.path.join(PROJECT_ROOT, "web", "api", "main.py")
        src = open(path, encoding="utf-8").read()
        self.assertIn("WHERE guild_id = ? AND deleted_at IS NULL", src)


if __name__ == "__main__":
    unittest.main()
