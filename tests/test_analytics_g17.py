"""GAP-G17 community analytics pin tests.

Scope: channel counters increment on every non-bot guild message
(no leveling-XP cooldown coupling); top-channel ranking; member
statistics surface (level + balance + channel split); activity
roles granted inside the window and EXPIRED when the member falls
out of it; provenance (a role another system granted is never
recorded and never removed here); guild toggle inertness; DB
registration; 4-language locale parity.
"""
import asyncio
import inspect
import json
import logging
import re
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

from Commands.analytics import Analytics
from core import analytics as an
from core.database import ANALYTICS_UNSET, TABLE_PRIMARY_KEYS, Database


def run(coro):
    return asyncio.run(coro)


NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


class FakeRole:
    def __init__(self, rid, position=1, name=None, managed=False, is_default=False, guild=None):
        self.id = rid
        self.position = position
        self.name = name or f"role-{rid}"
        self.managed = managed
        self.is_default = is_default
        self.guild = guild


class FakeGuild:
    def __init__(self, gid=999, bot_top=10):
        self.id = gid
        self.me = SimpleNamespace(top_role=SimpleNamespace(position=bot_top))
        self._roles = {}
        self.members = []

    def add_role(self, role):
        role.guild = self
        self._roles[role.id] = role
        return role

    def get_role(self, rid):
        return self._roles.get(int(rid))

    def add_member(self, member):
        self.members.append(member)
        return member


class FakeChannel:
    def __init__(self, cid, guild):
        self.id = cid
        self.guild = guild
        self.name = f"chan-{cid}"
        self.mention = f"<#{cid}>"


class FakeMember:
    def __init__(self, guild, mid=333, roles=(), joined_at=None):
        self.id = mid
        self.bot = False
        self.guild = guild
        self.mention = f"<@{mid}>"
        self.display_name = f"uye-{mid}"
        self.roles = list(roles)
        self.joined_at = joined_at
        self.add_roles = AsyncMock(side_effect=self._add)
        self.remove_roles = AsyncMock(side_effect=self._remove)
        self.fail_add = None
        self.fail_remove = None

    async def _add(self, role, **kwargs):
        if self.fail_add is not None:
            raise self.fail_add
        if role not in self.roles:
            self.roles.append(role)

    async def _remove(self, role, **kwargs):
        if self.fail_remove is not None:
            raise self.fail_remove
        if role in self.roles:
            self.roles.remove(role)

    def role_ids(self):
        return {str(r.id) for r in self.roles}


def _forbidden():
    resp = SimpleNamespace(status=403, reason="Forbidden", message="Forbidden", code=50013)
    return discord.Forbidden(resp, "Missing Access")


class FakeDB:
    """Real coroutine accessors backed by dicts (the live-DB shape)."""

    def __init__(self):
        self.stats = {}  # (guild, channel, user) -> {"count": int, "updated_at": dt}
        self.settings = {}  # guild -> settings dict
        self.grants = set()  # (guild, user, role)
        self.levels = {}  # (user, guild) -> row tuple (xp, level, message_count)
        self.economy = {}  # (user, guild) -> row tuple (wallet, bank)
        self.clock = NOW

    async def increment_channel_message_stat(self, guild_id, channel_id, user_id):
        key = (str(guild_id), str(channel_id), str(user_id))
        row = self.stats.setdefault(key, {"count": 0, "updated_at": self.clock})
        row["count"] += 1
        row["updated_at"] = self.clock

    async def get_top_channel_stats(self, guild_id):
        totals = {}
        for (g, c, _u), row in self.stats.items():
            if g == str(guild_id):
                totals[c] = totals.get(c, 0) + row["count"]
        return [{"channel_id": c, "total": t} for c, t in totals.items()]

    async def get_member_channel_stats(self, guild_id, user_id):
        return [
            {"channel_id": c, "message_count": row["count"]}
            for (g, c, u), row in self.stats.items()
            if g == str(guild_id) and u == str(user_id)
        ]

    async def get_guild_activity_summaries(self, guild_id):
        agg = {}
        for (g, _c, u), row in self.stats.items():
            if g != str(guild_id):
                continue
            slot = agg.setdefault(u, {"user_id": u, "total": 0, "last_active": None})
            slot["total"] += row["count"]
            if slot["last_active"] is None or row["updated_at"] > slot["last_active"]:
                slot["last_active"] = row["updated_at"]
        return list(agg.values())

    async def get_activity_role_settings(self, guild_id):
        row = self.settings.get(str(guild_id))
        return dict(row) if row else None

    async def set_activity_role_config(self, guild_id, **fields):
        existing = self.settings.get(str(guild_id)) or {
            "enabled": False,
            "active_role_id": None,
            "inactive_role_id": None,
            "window_days": 30,
            "min_messages": 1,
        }
        merged = {
            k: (existing[k] if v is ANALYTICS_UNSET else v) for k, v in fields.items()
        }
        existing.update(merged)
        self.settings[str(guild_id)] = existing
        return dict(existing)

    async def clear_activity_role_settings(self, guild_id):
        return self.settings.pop(str(guild_id), None) is not None

    async def record_activity_role_grant(self, guild_id, user_id, role_id):
        self.grants.add((str(guild_id), str(user_id), str(role_id)))

    async def remove_activity_role_grant(self, guild_id, user_id, role_id):
        key = (str(guild_id), str(user_id), str(role_id))
        if key in self.grants:
            self.grants.discard(key)
            return True
        return False

    async def get_activity_role_grants(self, guild_id, user_id=None):
        return [
            {"user_id": u, "role_id": r}
            for (g, u, r) in self.grants
            if g == str(guild_id) and (user_id is None or u == str(user_id))
        ]

    async def fetchone(self, query, *args):
        if "FROM levels" in query:
            return self.levels.get((str(args[0]), str(args[1])))
        if "FROM economy" in query:
            return self.economy.get((str(args[0]), str(args[1])))
        return None


class AnalyticsWorld(unittest.TestCase):
    def setUp(self):
        self.db = FakeDB()
        self.guild = FakeGuild()
        self.active_role = self.guild.add_role(FakeRole(501))
        self.inactive_role = self.guild.add_role(FakeRole(502))
        self.bot = SimpleNamespace(
            db=self.db,
            guilds=[self.guild],
            wait_until_ready=AsyncMock(return_value=None),
        )

        async def _make():
            cog = Analytics(self.bot)
            cog.activity_sweep.cancel()
            return cog

        self.cog = run(_make())
        self.chan_a = FakeChannel(100, self.guild)
        self.chan_b = FakeChannel(200, self.guild)
        self.member = self.guild.add_member(FakeMember(self.guild))

    def _enable(self, window=30, min_messages=1):
        self.db.settings["999"] = {
            "enabled": True,
            "active_role_id": "501",
            "inactive_role_id": "502",
            "window_days": window,
            "min_messages": min_messages,
        }

    def _seed_activity(self, user_id, when, count=3, channel=100):
        self.db.stats[("999", str(channel), str(user_id))] = {
            "count": count,
            "updated_at": when,
        }

    def _msg(self, author, channel, guild):
        return SimpleNamespace(author=author, guild=guild, channel=channel)


class TestCoreDecisions(unittest.TestCase):
    def test_active_inside_window(self):
        self.assertEqual(
            an.activity_decision(
                total_messages=5, last_active=NOW - timedelta(days=2),
                joined_at=None, now=NOW, window_days=30,
            ),
            "active",
        )

    def test_below_minimum_is_none_not_inactive(self):
        self.assertEqual(
            an.activity_decision(
                total_messages=1, last_active=NOW - timedelta(days=1),
                joined_at=None, now=NOW, window_days=30, min_messages=3,
            ),
            "none",
        )

    def test_stale_last_message_is_inactive(self):
        self.assertEqual(
            an.activity_decision(
                total_messages=9, last_active=NOW - timedelta(days=31),
                joined_at=NOW - timedelta(days=90), now=NOW, window_days=30,
            ),
            "inactive",
        )

    def test_never_messaged_old_member_is_inactive(self):
        self.assertEqual(
            an.activity_decision(
                total_messages=0, last_active=None,
                joined_at=NOW - timedelta(days=45), now=NOW, window_days=30,
            ),
            "inactive",
        )

    def test_never_messaged_new_member_is_none(self):
        self.assertEqual(
            an.activity_decision(
                total_messages=0, last_active=None,
                joined_at=NOW - timedelta(days=2), now=NOW, window_days=30,
            ),
            "none",
        )

    def test_no_signal_is_none_and_future_is_active(self):
        self.assertEqual(
            an.activity_decision(
                total_messages=0, last_active=None, joined_at=None,
                now=NOW, window_days=30,
            ),
            "none",
        )
        self.assertEqual(
            an.activity_decision(
                total_messages=2, last_active=NOW + timedelta(days=1),
                joined_at=None, now=NOW, window_days=30,
            ),
            "active",
        )

    def test_clamps_and_timestamp_shapes(self):
        self.assertEqual(an.clamp_top_limit(999), an.MAX_TOP_LIMIT)
        self.assertEqual(an.clamp_top_limit(-1), 1)
        self.assertEqual(an.clamp_top_limit("junk"), an.DEFAULT_TOP_LIMIT)
        self.assertEqual(an.clamp_window_days(0), 1)
        self.assertIsNone(an.coerce_timestamp("not a date"))
        self.assertEqual(
            an.coerce_timestamp("2026-12-14T12:00:00Z"),
            datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(
            an.coerce_timestamp(datetime(2026, 12, 14, 12, 0)),
            datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc),
        )

    def test_ranking_distribution_and_settings_parsing(self):
        ranked = an.parse_channel_totals(
            [
                {"channel_id": 200, "total": 5},
                {"channel_id": 100, "total": 5},
                {"channel_id": 300, "total": 9},
                "junk",
                {"channel_id": None, "total": 3},
            ]
        )
        self.assertEqual(
            [(r["channel_id"], r["total"]) for r in ranked],
            [("300", 9), ("100", 5), ("200", 5)],
        )
        dist = an.parse_member_distribution(
            [(100, 3), (200, 1), {"channel_id": 300, "message_count": 0}]
        )
        self.assertEqual([d["channel_id"] for d in dist], ["100", "200", "300"])
        self.assertEqual(dist[0]["percent"], 75.0)
        settings = an.parse_activity_settings((1, 501, None, 0, 2))
        self.assertEqual(settings["window_days"], 1)  # clamped, never 0
        self.assertIsNone(settings["inactive_role_id"])
        self.assertIsNone(an.parse_activity_settings(None))


class TestCounterHook(AnalyticsWorld):
    def test_every_non_bot_guild_message_counts_without_cooldown(self):
        bot_author = SimpleNamespace(bot=True, id=9999)
        for _ in range(3):
            run(self.cog.on_message(self._msg(self.member, self.chan_a, self.guild)))
        run(self.cog.on_message(self._msg(bot_author, self.chan_a, self.guild)))
        run(self.cog.on_message(self._msg(self.member, self.chan_a, None)))
        stats = run(self.db.get_top_channel_stats(999))
        self.assertEqual(stats, [{"channel_id": "100", "total": 3}])

    def test_counter_failure_is_logged_not_raised(self):
        self.db.increment_channel_message_stat = AsyncMock(
            side_effect=RuntimeError("db down")
        )
        with self.assertLogs("Commands.analytics", level="ERROR"):
            run(self.cog.on_message(self._msg(self.member, self.chan_a, self.guild)))


class TestReconcile(AnalyticsWorld):
    def test_active_member_granted_and_recorded(self):
        self._enable()
        self._seed_activity(self.member.id, NOW - timedelta(days=1))
        counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertEqual(counters["granted"], 1)
        self.assertIn("501", self.member.role_ids())
        self.assertIn(("999", str(self.member.id), "501"), self.db.grants)

    def test_expired_active_role_removed_and_grant_forgotten(self):
        self._enable()
        self.member.roles.append(self.active_role)
        self.db.grants.add(("999", str(self.member.id), "501"))
        self._seed_activity(self.member.id, NOW - timedelta(days=40), count=9)
        counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertEqual(counters["removed"], 1)
        self.assertEqual(counters["granted"], 1)  # inactive role granted instead
        self.assertNotIn("501", self.member.role_ids())
        self.assertIn("502", self.member.role_ids())
        self.assertNotIn(("999", str(self.member.id), "501"), self.db.grants)
        self.assertIn(("999", str(self.member.id), "502"), self.db.grants)

    def test_foreign_role_is_never_recorded_or_removed(self):
        self._enable()
        # Active role held from another system (level reward/manual):
        # provenance has no row, so going stale must not strip it.
        self.member.roles.append(self.active_role)
        self._seed_activity(self.member.id, NOW - timedelta(days=40), count=9)
        counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertEqual(counters["removed"], 0)
        self.assertIn("501", self.member.role_ids())  # foreign grant intact
        self.assertNotIn(("999", str(self.member.id), "501"), self.db.grants)

    def test_never_messaged_old_member_gets_inactive_role(self):
        self._enable()
        old = self.guild.add_member(
            FakeMember(self.guild, mid=444, joined_at=NOW - timedelta(days=60))
        )
        counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertEqual(counters["granted"], 1)
        self.assertIn("502", old.role_ids())

    def test_disabled_and_unconfigured_are_inert(self):
        self._seed_activity(self.member.id, NOW - timedelta(days=1))
        counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertTrue(counters["inert"])
        self._enable()
        self.db.settings["999"]["enabled"] = False
        counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertTrue(counters["inert"])
        self.assertEqual(self.member.role_ids(), set())

    def test_forbidden_grant_is_skipped_without_provenance(self):
        self._enable()
        self.member.fail_add = _forbidden()
        self._seed_activity(self.member.id, NOW - timedelta(days=1))
        with self.assertLogs("Commands.analytics", level="ERROR"):
            counters = run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertEqual(counters["granted"], 0)
        self.assertEqual(counters["skipped"], 1)
        self.assertEqual(self.db.grants, set())

    def test_bot_members_are_skipped(self):
        self._enable()
        robot = self.guild.add_member(FakeMember(self.guild, mid=555))
        robot.bot = True
        self._seed_activity(555, NOW - timedelta(days=90))
        run(self.cog.reconcile_guild(self.guild, now=NOW))
        self.assertEqual(robot.role_ids(), set())


def fake_ctx(guild, db, *, manage=True, author_id=31337):
    ctx = SimpleNamespace()
    ctx.guild = guild
    ctx.author = SimpleNamespace(
        id=author_id,
        mention=f"<@{author_id}>",
        guild_permissions=SimpleNamespace(manage_guild=manage),
    )
    ctx.bot = SimpleNamespace(db=db)
    ctx.interaction = None
    ctx.send = AsyncMock()
    return ctx


def sent_text(ctx):
    args, kwargs = ctx.send.call_args
    if kwargs.get("embed") is not None:
        embed = kwargs["embed"]
        return (embed.title or "") + "\n" + (embed.description or "")
    return args[0] if args else ""


class TestCommands(AnalyticsWorld):
    def test_channels_ranking_and_empty_state(self):
        ctx = fake_ctx(self.guild, self.db)
        run(self.cog.analytics_channels.callback(self.cog, ctx, 10))
        self.assertTrue(sent_text(ctx))  # empty state, no crash
        self._seed_activity(self.member.id, NOW, count=7, channel=100)
        self._seed_activity(self.member.id, NOW, count=2, channel=200)
        ctx = fake_ctx(self.guild, self.db)
        run(self.cog.analytics_channels.callback(self.cog, ctx, 10))
        text = sent_text(ctx)
        self.assertLess(text.index("<#100>"), text.index("<#200>"))
        self.assertIn("7", text)

    def test_member_surface_combines_level_balance_and_split(self):
        self.db.levels[("333", "999")] = (120, 4, 42)
        self.db.economy[("333", "999")] = (30, 70)
        self._seed_activity(333, NOW - timedelta(hours=2), count=3, channel=100)
        self._seed_activity(333, NOW - timedelta(hours=2), count=1, channel=200)
        ctx = fake_ctx(self.guild, self.db)
        run(self.cog.analytics_member.callback(self.cog, ctx, self.member))
        text = sent_text(ctx)
        self.assertIn("**4**", text)
        self.assertIn("**120**", text)
        self.assertIn("**30**", text)
        self.assertIn("**100**", text)
        self.assertIn("<#100>", text)
        self.assertIn("75.0%", text)

    def test_activity_config_commands_and_manager_gate(self):
        ctx = fake_ctx(self.guild, self.db, manage=False)
        run(self.cog.analytics_activity_set_active.callback(
            self.cog, ctx, self.active_role, 30, 1))
        self.assertEqual(self.db.settings, {})

        ctx = fake_ctx(self.guild, self.db)
        run(self.cog.analytics_activity_set_active.callback(
            self.cog, ctx, self.active_role, 14, 2))
        run(self.cog.analytics_activity_set_inactive.callback(
            self.cog, ctx, self.inactive_role, 14))
        run(self.cog.analytics_activity_enable.callback(self.cog, ctx))
        settings = self.db.settings["999"]
        self.assertEqual(settings["active_role_id"], "501")
        self.assertEqual(settings["inactive_role_id"], "502")
        self.assertEqual(settings["window_days"], 14)
        self.assertEqual(settings["min_messages"], 2)
        self.assertTrue(settings["enabled"])

        ctx = fake_ctx(self.guild, self.db)
        run(self.cog.analytics_activity.callback(self.cog, ctx))
        self.assertIn("<@&501>", sent_text(ctx))
        run(self.cog.analytics_activity_clear.callback(self.cog, ctx))
        self.assertEqual(self.db.settings, {})

    def test_activity_role_validation_rejects_everyone_hierarchy_managed(self):
        everyone = self.guild.add_role(FakeRole(999, is_default=True, name="@everyone"))
        top = self.guild.add_role(FakeRole(601, position=10))
        managed = self.guild.add_role(FakeRole(602, managed=True))
        for role in (everyone, top, managed):
            ctx = fake_ctx(self.guild, self.db)
            run(self.cog.analytics_activity_set_active.callback(
                self.cog, ctx, role, 30, 1))
            self.assertTrue(sent_text(ctx))
        self.assertEqual(self.db.settings, {})

    def test_activity_sync_command_reconciles(self):
        self._enable()
        self._seed_activity(self.member.id, NOW - timedelta(days=1))
        ctx = fake_ctx(self.guild, self.db)
        run(self.cog.analytics_activity_sync.callback(self.cog, ctx))
        self.assertIn("501", self.member.role_ids())


class TestDatabaseRegistration(unittest.TestCase):
    def test_tables_registered_and_ensure_present(self):
        for table, pk in {
            "channel_message_stats": ["guild_id", "channel_id", "user_id"],
            "activity_role_settings": ["guild_id"],
            "activity_role_grants": ["guild_id", "user_id", "role_id"],
        }.items():
            self.assertEqual(TABLE_PRIMARY_KEYS.get(table), pk)
        self.assertTrue(inspect.iscoroutinefunction(Database._ensure_analytics_tables))
        source = inspect.getsource(Database._ensure_analytics_tables)
        for table in ("channel_message_stats", "activity_role_settings", "activity_role_grants"):
            self.assertIn(table, source)
        for name in (
            "increment_channel_message_stat",
            "get_top_channel_stats",
            "get_member_channel_stats",
            "get_guild_activity_summaries",
            "get_activity_role_settings",
            "set_activity_role_config",
            "clear_activity_role_settings",
            "record_activity_role_grant",
            "remove_activity_role_grant",
            "get_activity_role_grants",
        ):
            self.assertTrue(
                inspect.iscoroutinefunction(getattr(Database, name)), name
            )
        # The module-level sentinel backs the partial-update defaults.
        sig = inspect.signature(Database.set_activity_role_config)
        self.assertIs(sig.parameters["active_role_id"].default, ANALYTICS_UNSET)
        connect_source = inspect.getsource(Database.init)
        self.assertLess(
            connect_source.index("_ensure_voice_role_tables()"),
            connect_source.index("_ensure_analytics_tables()"),
        )


class TestLocales(unittest.TestCase):
    def test_analytics_key_parity_placeholders_and_order(self):
        base = None
        en_block = None
        for lang in ("en", "tr", "de", "fr"):
            with open(f"locales/{lang}.json", encoding="utf-8") as fh:
                data = json.load(fh)
            block = data["analytics"]
            if base is None:
                base = set(block)
                en_block = block
            self.assertEqual(set(block), base, lang)
            self.assertEqual(list(block), sorted(block), lang)
            for key, value in block.items():
                self.assertEqual(
                    sorted(re.findall(r"\{(\w+)\}", value)),
                    sorted(re.findall(r"\{(\w+)\}", en_block[key])),
                    (lang, key),
                )


if __name__ == "__main__":
    unittest.main()
