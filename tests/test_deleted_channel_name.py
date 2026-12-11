"""Silinmis kanal adi: API snapshot COALESCE + channel_deleted bayragi + bulk snapshot.

test_channel_soft_delete.py bot tarafini kapsar; bu dosya API/panel sozlesmesini
ve log_db_events_bulk snapshot'ini (Events/voice.py yolu) kapsar.
"""
import os
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _read(rel):
    with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as f:
        return f.read()


class TestDeletedChannelApiAndPanel(unittest.TestCase):
    def test_api_returns_channel_deleted_flag(self):
        src = _read("web/api/main.py")
        self.assertIn("c.deleted_at IS NOT NULL THEN 1 ELSE 0 END as channel_deleted", src)
        self.assertIn('r_dict["channel_deleted"] = int(', src)

    def test_api_snapshot_fallback_marks_deleted(self):
        src = _read("web/api/main.py")
        self.assertIn('r_dict["channel_name"] = details_obj["channel_name"]', src)
        self.assertIn('r_dict["channel_deleted"] = 1', src)
        # Silinmis cikarimi satir yokluguna dayanmali, sadece ad yokluguna degil
        self.assertIn("channel_cache_missing", src)
        self.assertIn('r_dict.pop("channel_cache_missing", None)', src)
        # Admin kolunda da legacy fallback olmali
        self.assertIn("query_admin_legacy", src)

    def test_api_active_channel_listing_still_filters_deleted(self):
        src = _read("web/api/main.py")
        self.assertIn("WHERE guild_id = ? AND deleted_at IS NULL", src)

    def test_bulk_log_writes_channel_name_snapshot(self):
        src = _read("core/database.py")
        bulk = src.split("async def log_db_events_bulk")[1].split("async def update_user_cache")[0]
        self.assertIn('"channel_name": _row[0]', bulk)

    def test_panel_pages_use_shared_label_helper(self):
        for rel in ("VoiceLogPage.jsx", "MessageLogPage.jsx"):
            src = _read(f"web/dashboard/src/pages/{rel}")
            self.assertIn("channelDisplayLabel", src, rel)
            self.assertIn("resolveChannelName(log)", src, rel)
            self.assertNotIn("Silinmiş kanal ·", src, rel)

    def test_label_helper_format(self):
        src = _read("web/dashboard/src/utils/channelLabel.js")
        self.assertIn("Silinmiş kanal (${name})", src)
        self.assertIn("Bilinmeyen Kanal", src)


if __name__ == "__main__":
    unittest.main()
