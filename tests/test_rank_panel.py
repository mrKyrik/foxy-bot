"""Rank panel (t_2098b2fb) tests — unittest, stub guild/db/member.

Run: python -m unittest tests.test_rank_panel -v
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
    LeaderboardView,
    RankPanelView,
    _get_xp_needed,
    compute_xp_after,
    parse_hex_color,
    parse_role_ref,
    parse_member_ref,
)


def _old_add(xp, level, amount):
    """Old `level add` loop (reference)."""
    new_xp = xp + amount
    while new_xp >= _get_xp_needed(level):
        new_xp -= _get_xp_needed(level)
        level += 1
    return new_xp, level


def _old_remove(xp, level, amount):
    """Old `level remove` loop (reference)."""
    new_xp = xp - amount
    while new_xp < 0:
        if level == 0:
            new_xp = 0
            break
        level -= 1
        new_xp += _get_xp_needed(level)
    return new_xp, level


class TestComputeXpAfter(unittest.TestCase):
    def test_add_matches_old_loop(self):
        for xp, level, amt in [(0, 0, 100), (90, 0, 250), (0, 3, 10000), (50, 1, 199)]:
            self.assertEqual(compute_xp_after(xp, level, amt), _old_add(xp, level, amt))

    def test_remove_matches_old_loop(self):
        for xp, level, amt in [(10, 1, 50), (0, 0, 50), (5, 2, 9999), (0, 1, 200)]:
            self.assertEqual(compute_xp_after(xp, level, -amt), _old_remove(xp, level, amt))

    def test_zero_delta_is_identity(self):
        self.assertEqual(compute_xp_after(42, 3, 0), (42, 3))


class TestParseRefs(unittest.TestCase):
    def setUp(self):
        self.role = SimpleNamespace(id=777, name="VIP", mention="<@&777>")
        self.member = SimpleNamespace(id=555, display_name="Uye")
        self.guild = SimpleNamespace(
            get_role=lambda i: self.role if i == 777 else None,
            get_member=lambda i: self.member if i == 555 else None,
            roles=[self.role],
        )

    def test_hex(self):
        self.assertEqual(parse_hex_color("#FF5733"), "#FF5733")
        self.assertEqual(parse_hex_color("#F53"), "#F53")
        self.assertIsNone(parse_hex_color("FF5733"))
        self.assertIsNone(parse_hex_color("#GGGGGG"))
        self.assertIsNone(parse_hex_color("#12345"))
        self.assertIsNone(parse_hex_color(""))

    def test_role_ref(self):
        self.assertIs(parse_role_ref("<@&777>", self.guild), self.role)
        self.assertIs(parse_role_ref("777", self.guild), self.role)
        self.assertIs(parse_role_ref("VIP", self.guild), self.role)
        self.assertIsNone(parse_role_ref("999", self.guild))
        self.assertIsNone(parse_role_ref("YokRol", self.guild))

    def test_member_ref(self):
        self.assertIs(parse_member_ref("<@555>", self.guild), self.member)
        self.assertIs(parse_member_ref("<@!555>", self.guild), self.member)
        self.assertIs(parse_member_ref("555", self.guild), self.member)
        self.assertIsNone(parse_member_ref("999", self.guild))
        self.assertIsNone(parse_member_ref("birileri", self.guild))


class FakeDB:
    """Minimal fake DB mimicking the critical SQL of the `levels` table."""

    def __init__(self):
        self.rows = {}  # (user_id, guild_id) -> {"xp":..., "level":...}

    async def execute(self, sql, *args):
        if sql.startswith("INSERT OR IGNORE INTO levels"):
            self.rows.setdefault((args[0], args[1]), {"xp": 0, "level": 0})
        elif sql.startswith("UPDATE levels SET xp"):
            self.rows[(args[2], args[3])] = {"xp": args[0], "level": args[1]}

    async def fetchone(self, sql, *args):
        if "FROM levels" in sql and "COUNT" not in sql:
            row = self.rows.get((args[0], args[1]))
            return dict(row) if row else None
        if "COUNT(*) as rank" in sql:
            guild_id, level, _level, xp = args
            count = sum(
                1 for (u, g), r in self.rows.items()
                if g == guild_id and (r["level"] > level or (r["level"] == level and r["xp"] > xp))
            )
            return {"rank": count}
        return None


class TestApplyXpDelta(unittest.TestCase):
    def _cog(self, db):
        cog = Leveling.__new__(Leveling)
        cog.bot = SimpleNamespace(db=db)
        return cog

    def test_add_creates_profile_and_levels_up(self):
        db = FakeDB()
        cog = self._cog(db)

        async def run():
            return await cog._apply_xp_delta("g1", "u1", 250)

        self.assertEqual(asyncio.run(run()), _old_add(0, 0, 250))
        self.assertEqual(db.rows[("u1", "g1")]["level"], 1)

    def test_remove_without_profile_returns_none(self):
        db = FakeDB()
        cog = self._cog(db)
        self.assertIsNone(asyncio.run(cog._apply_xp_delta("g1", "yok", -10)))

    def test_remove_floors_at_zero(self):
        db = FakeDB()
        db.rows[("u1", "g1")] = {"xp": 5, "level": 0}
        cog = self._cog(db)
        self.assertEqual(asyncio.run(cog._apply_xp_delta("g1", "u1", -50)), (0, 0))


class TestRankPanelView(unittest.TestCase):
    def test_owner_only_interaction_check(self):
        view = RankPanelView(object(), owner_id=123, is_admin=False)

        async def run(uid):
            return await view.interaction_check(SimpleNamespace(user=SimpleNamespace(id=uid)))

        self.assertTrue(asyncio.run(run(123)))
        self.assertFalse(asyncio.run(run(999)))

    def test_admin_buttons_disabled_for_non_admin(self):
        view = RankPanelView(object(), owner_id=1, is_admin=False)
        by_label = {c.label: c for c in view.children}
        self.assertTrue(by_label["Rol Ödülü Ekle"].disabled)
        self.assertTrue(by_label["XP Ekle"].disabled)
        self.assertTrue(by_label["XP Çıkar"].disabled)
        self.assertFalse(by_label["Rank Kartım"].disabled)

    def test_admin_buttons_enabled_for_admin(self):
        view = RankPanelView(object(), owner_id=1, is_admin=True)
        self.assertTrue(all(not c.disabled for c in view.children))

    def test_xp_embed_fields(self):
        view = RankPanelView(object(), owner_id=1, is_admin=False)
        member = SimpleNamespace(display_name="Uye", display_avatar=SimpleNamespace(url="http://x/y.png"))
        embed = view._xp_embed(member, 40, 2, 7)
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["Level"], "`2`")
        self.assertEqual(fields["Rank"], "`#7`")
        self.assertEqual(fields["XP Progress"], f"`40 / {_get_xp_needed(2)} XP`")


class TestRenderRankCardSync(unittest.TestCase):
    def test_renders_png_bytes(self):
        from Commands.leveling import _PILLOW, _render_rank_card_sync

        if not _PILLOW:
            self.skipTest("Pillow not available")
        member = SimpleNamespace(id=42, display_name="TestUser")
        buf = _render_rank_card_sync(member, "g1", 40, 2, 7, None, None)
        data = buf.getvalue()
        self.assertTrue(data.startswith(b"\x89PNG"))


class TestLeaderboardCompat(unittest.TestCase):
    def test_panel_mode_construction(self):
        rows = [{"user_id": "1", "level": 1, "xp": 5}] * 25
        guild = SimpleNamespace(get_member=lambda i: None, name="g")
        view = LeaderboardView(None, rows, lb_type="xp", guild=guild, author_id=5, ephemeral=True)
        self.assertEqual(view.total_pages, 3)
        self.assertEqual(view._author_id, 5)
        self.assertTrue(view._ephemeral)
        self.assertTrue(view.prev_btn.disabled)

    def test_old_ctx_mode_construction(self):
        ctx = SimpleNamespace(guild=SimpleNamespace(name="g"), author=SimpleNamespace(id=9))
        view = LeaderboardView(ctx, [{"user_id": "1"}], lb_type="voice")
        self.assertEqual(view._author_id, 9)
        self.assertFalse(view._ephemeral)


class TestCommandRegistryUnchanged(unittest.TestCase):
    def test_old_commands_still_registered_and_panel_added(self):
        cog = Leveling.__new__(Leveling)
        names = {c.name for c in cog.__cog_commands__}
        # FINAL5-G3: leaderboard_xp/leaderboard_voice became the xp/voice
        # leaves of the single /leaderboard group; rankpanel was removed
        # (bare /level opens the member panel). Old root names remain only
        # as group names.
        for expected in ("rank", "level", "leaderboard",
                         "reward_add", "reward_remove", "rank_color", "rank_bg",
                         "add", "remove"):
            self.assertIn(expected, names)
        leaderboard = next(c for c in cog.__cog_commands__ if c.name == "leaderboard")
        self.assertEqual({c.name for c in leaderboard.commands}, {"xp", "voice"})
        self.assertNotIn("leaderboard_xp", names)
        self.assertNotIn("rankpanel", names)


if __name__ == "__main__":
    unittest.main()
