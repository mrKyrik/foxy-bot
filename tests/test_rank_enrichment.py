"""DEC-D4 rank enrichment pins — unittest, stub guild/db/member (no network).

Covers: voice-duration formatting, shared rank embed fields (level/rank/XP +
voice + messages + top-5 + in-embed image), top-entry resolution, and the
graceful degradation of `_fetch_rank_extras` on DBs without the extra columns.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from Commands.leveling import (
    Leveling,
    RankPanelView,
    _get_xp_needed,
    build_rank_embed,
    format_voice_duration,
    resolve_top_entries,
)


def _member(uid=42, name="Alex"):
    return SimpleNamespace(
        id=uid,
        display_name=name,
        display_avatar=SimpleNamespace(url="http://x/y.png"),
    )


class TestFormatVoiceDuration(unittest.TestCase):
    def test_hours_and_minutes_en(self):
        self.assertEqual(format_voice_duration(90, "en"), "`1h 30m`")

    def test_zero(self):
        self.assertEqual(format_voice_duration(0, "en"), "`0h 0m`")

    def test_days_en(self):
        self.assertEqual(format_voice_duration(1500, "en"), "`1d 1h 0m`")

    def test_turkish_units(self):
        self.assertEqual(format_voice_duration(90, "tr"), "`1sa 30dk`")
        self.assertEqual(format_voice_duration(1500, "tr"), "`1g 1sa 0dk`")

    def test_negative_and_none_clamp_to_zero(self):
        self.assertEqual(format_voice_duration(-5, "en"), "`0h 0m`")
        self.assertEqual(format_voice_duration(None, "en"), "`0h 0m`")


class TestResolveTopEntries(unittest.TestCase):
    def test_names_self_flag_and_unknown_fallback(self):
        guild = SimpleNamespace(get_member=lambda i: _member(i, f"U{i}") if i == 7 else None)
        rows = [
            {"user_id": "7", "level": 5, "xp": 10},
            {"user_id": "999", "level": 3, "xp": 1},
        ]
        entries = resolve_top_entries(guild, rows, "en", self_user_id=7)
        self.assertEqual([e["rank"] for e in entries], [1, 2])
        self.assertEqual(entries[0]["name"], "U7")
        self.assertTrue(entries[0]["is_self"])
        self.assertFalse(entries[1]["is_self"])
        self.assertIn("999", entries[1]["name"])

    def test_empty_rows(self):
        self.assertEqual(resolve_top_entries(None, None, "en"), [])


class TestBuildRankEmbed(unittest.TestCase):
    def test_fields_and_image_inside_embed(self):
        member = _member(42, "Alex")
        top = [
            {"rank": 1, "name": "Alex", "level": 4, "xp": 320, "is_self": True},
            {"rank": 2, "name": "Bob", "level": 3, "xp": 10, "is_self": False},
        ]
        embed = build_rank_embed(
            member, 320, 4, 1, voice_minutes=90, message_count=1234,
            top_entries=top, loc="en", image_filename="rank-42.png",
        )
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["Level"], "`4`")
        self.assertEqual(fields["Rank"], "`#1`")
        self.assertEqual(
            fields["XP Progress"],
            f"`320 / {_get_xp_needed(4):,} XP — {_get_xp_needed(4) - 320:,} left`",
        )
        self.assertEqual(fields["Voice Time"], "`1h 30m`")
        self.assertEqual(fields["Messages"], "`1,234`")
        self.assertIn("**`#1` Alex — Lv 4 (320 XP)**", fields["Top 5"])
        self.assertIn("`#2` Bob — Lv 3 (10 XP)", fields["Top 5"])
        self.assertEqual(embed.image.url, "attachment://rank-42.png")
        self.assertEqual(embed.thumbnail.url, "http://x/y.png")

    def test_empty_top_uses_sentence(self):
        embed = build_rank_embed(_member(), 0, 0, 1, top_entries=[], loc="en")
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["Top 5"], "No ranked members in this server yet.")

    def test_no_top_entries_omits_field(self):
        embed = build_rank_embed(_member(), 0, 0, 1, loc="en")
        self.assertNotIn("Top 5", {f.name for f in embed.fields})


class ExtrasDB:
    """Fake DB answering the extras queries (and nothing else)."""

    async def fetchone(self, sql, *args):
        if "voice_time" in sql:
            return {"voice_time": 1500, "message_count": 77}
        return None

    async def fetchall(self, sql, *args):
        if "ORDER BY" in sql:
            return [
                {"user_id": "7", "level": 5, "xp": 10},
                {"user_id": "8", "level": 4, "xp": 1},
            ]
        return []


class BrokenDB:
    async def fetchone(self, sql, *args):
        raise RuntimeError("no such column")

    async def fetchall(self, sql, *args):
        raise RuntimeError("no such table")


class TestFetchRankExtras(unittest.TestCase):
    def _cog(self, db):
        cog = Leveling.__new__(Leveling)
        cog.bot = SimpleNamespace(db=db)
        return cog

    def test_reads_voice_messages_and_top5(self):
        extras = asyncio.run(self._cog(ExtrasDB())._fetch_rank_extras("7", "g1"))
        self.assertEqual(extras["voice_minutes"], 1500)
        self.assertEqual(extras["message_count"], 77)
        self.assertEqual(len(extras["top"]), 2)

    def test_broken_db_degrades_to_zeros(self):
        extras = asyncio.run(self._cog(BrokenDB())._fetch_rank_extras("7", "g1"))
        self.assertEqual(extras, {"voice_minutes": 0, "message_count": 0, "top": []})


class TestPanelXpEmbedEnrichment(unittest.TestCase):
    def test_voice_messages_top5_fields(self):
        view = RankPanelView(object(), owner_id=1, is_admin=False, loc="en")
        top = [{"rank": 1, "name": "Alex", "level": 4, "xp": 320, "is_self": True}]
        embed = view._xp_embed(_member(), 320, 4, 1, voice_minutes=61, message_count=9, top_entries=top)
        fields = {f.name: f.value for f in embed.fields}
        # Pre-existing pinned fields stay intact.
        self.assertEqual(fields["Level"], "`4`")
        self.assertEqual(fields["Rank"], "`#1`")
        self.assertEqual(fields["Voice Time"], "`1h 1m`")
        self.assertEqual(fields["Messages"], "`9`")
        self.assertIn("Alex", fields["Top 5"])


class TestRenderRankCardWithExtras(unittest.TestCase):
    def test_png_with_voice_and_messages(self):
        from Commands.leveling import _PILLOW, _render_rank_card_sync

        if not _PILLOW:
            self.skipTest("Pillow yok")
        member = SimpleNamespace(id=42, display_name="TestUser")
        buf = _render_rank_card_sync(
            member, "g1", 40, 2, 7, None, None, "en", voice_minutes=125, message_count=33,
        )
        self.assertTrue(buf.getvalue().startswith(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
