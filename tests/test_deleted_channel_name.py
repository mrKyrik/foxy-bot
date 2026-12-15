"""Deleted channel name: API snapshot COALESCE + channel_deleted flag + bulk snapshot.

test_channel_soft_delete.py covers the bot side; this file covers the API/panel
contract and the log_db_events_bulk snapshot (Events/voice.py path).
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
        # The deleted-channel inference must rely on the missing row, not just on a missing name
        self.assertIn("channel_cache_missing", src)
        self.assertIn('r_dict.pop("channel_cache_missing", None)', src)
        # The admin branch must have the legacy fallback too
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
        # Residue extraction: helper renders via i18n; TR format lives in tr/logs locale.
        src = _read("web/dashboard/src/utils/channelLabel.js")
        self.assertIn("t('logs.common.deleted_channel', { name })", src)
        self.assertIn("t('logs.common.unknown_channel')", src)
        tr_logs = _read("web/dashboard/src/i18n/locales/tr/logs.js")
        self.assertIn('"logs.common.deleted_channel": "Silinmiş kanal ({name})"', tr_logs)
        self.assertIn('"logs.common.unknown_channel": "Bilinmeyen Kanal"', tr_logs)


if __name__ == "__main__":
    unittest.main()
