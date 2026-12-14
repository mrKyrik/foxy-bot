"""GAP-G7R guild snapshot + additive restore tests.

Contract pins:
- capture records categories/channels/roles (name, position,
  permission summary, channel type) and excludes @everyone;
- acceptance flow: snapshot -> channel/role/category deleted ->
  plan sees exactly the missing entries -> apply recreates them,
  under the original category, without deleting anything;
- a second plan after a restore is empty (idempotent by
  type+parent+name+position even though Discord ids changed);
- roles at/above the bot's top role and managed roles are never
  created — they are reported as skipped (hierarchy safety);
- /restore and /snapshot are guild-owner-only (admins rejected);
- restore writes a SERVER_RESTORE admin-event log row;
- documented caps truncate and are reported in the snapshot;
- JSON roundtrip tolerates corrupt stored payloads.
"""
import asyncio
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = __file__.rsplit("/tests/", 1)[0].rsplit("\\tests\\", 1)[0]
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

from core.server_snapshot import (  # noqa: E402
    MAX_SNAPSHOT_ROLES,
    apply_restore,
    bot_top_position,
    capture_snapshot,
    plan_restore,
    snapshot_from_json,
    snapshot_to_json,
)

GUILD_ID = 777009
OWNER_ID = 4242
ADMIN_ID = 3131


def run(coro):
    return asyncio.run(coro)


class FakeRole:
    def __init__(self, rid, name, position, permissions=0, color=0,
                 hoist=False, mentionable=False, managed=False, is_default=False):
        self.id = rid
        self.name = name
        self.position = position
        self.permissions = discord.Permissions(permissions)
        self.color = discord.Colour(color)
        self.colour = self.color
        self.hoist = hoist
        self.mentionable = mentionable
        self.managed = managed
        self.is_default = is_default


class FakeCategory:
    def __init__(self, cid, name, position, overwrites=None):
        self.id = cid
        self.name = name
        self.position = position
        self.type = SimpleNamespace(name="category")
        self.overwrites = overwrites or {}


class FakeChannel:
    def __init__(self, cid, name, type_name, position, category=None, topic=None, overwrites=None):
        self.id = cid
        self.name = name
        self.type = SimpleNamespace(name=type_name)
        self.position = position
        self.category = category
        self.topic = topic
        self.overwrites = overwrites or {}


_next_id = [9000]


def _fresh_id():
    _next_id[0] += 1
    return _next_id[0]


class FakeGuild:
    """Duck-typed guild whose create_* methods actually add entries."""

    def __init__(self, roles, categories, channels, bot_top_position=20):
        self.id = GUILD_ID
        self.owner_id = OWNER_ID
        self.roles = roles
        self.categories = categories
        self.channels = channels
        top = FakeRole(999, "BotTop", bot_top_position)
        self.me = SimpleNamespace(top_role=top, roles=list(roles) + [top])
        self.created_roles = []
        self.created_categories = []
        self.created_channels = []

    async def create_role(self, name=None, permissions=None, colour=None, hoist=False,
                          mentionable=False, reason=None):
        role = FakeRole(_fresh_id(), name, 1,
                        permissions=getattr(permissions, "value", 0) if permissions is not None else 0,
                        hoist=hoist, mentionable=mentionable)
        self.roles.append(role)
        self.created_roles.append(role)
        return role

    async def create_category(self, name=None, overwrites=None, position=0, reason=None):
        category = FakeCategory(_fresh_id(), name, position, overwrites)
        self.categories.append(category)
        self.created_categories.append(category)
        return category

    async def _add_channel(self, type_name, name=None, category=None, overwrites=None,
                           position=0, topic=None, reason=None):
        channel = FakeChannel(_fresh_id(), name, type_name, position, category, topic, overwrites)
        self.channels.append(channel)
        self.created_channels.append(channel)
        return channel

    async def create_text_channel(self, **kwargs):
        return await self._add_channel("text", **kwargs)

    async def create_voice_channel(self, **kwargs):
        return await self._add_channel("voice", **kwargs)

    async def create_forum_channel(self, **kwargs):
        return await self._add_channel("forum", **kwargs)

    async def create_stage_channel(self, **kwargs):
        return await self._add_channel("stage_voice", **kwargs)


class FakeDB:
    def __init__(self):
        self.snapshots = {}
        self.admin_events = []

    async def set_server_snapshot(self, guild_id, snapshot):
        self.snapshots[str(guild_id)] = snapshot

    async def get_server_snapshot(self, guild_id):
        return self.snapshots.get(str(guild_id))

    async def log_admin_event(self, guild_id, admin_id, action_type, target_id, reason):
        self.admin_events.append((str(guild_id), str(admin_id), action_type, str(target_id), reason))


def make_guild():
    everyone = FakeRole(GUILD_ID, "@everyone", 0, is_default=True)
    vip = FakeRole(301, "VIP", 3, permissions=discord.Permissions(priority_speaker=True).value)
    mod = FakeRole(302, "ModTeam", 5, permissions=discord.Permissions(manage_messages=True).value)
    cat = FakeCategory(401, "Community", 1)
    general = FakeChannel(501, "general", "text", 1, cat, topic="chat here",
                          overwrites={vip: discord.PermissionOverwrite(read_messages=True)})
    voice = FakeChannel(502, "Lounge", "voice", 2, cat)
    return FakeGuild(
        roles=[everyone, vip, mod],
        categories=[cat],
        channels=[general, voice],
    ), {"vip": vip, "mod": mod, "cat": cat, "general": general, "voice": voice}


class CaptureTest(unittest.TestCase):
    def test_capture_records_structure_and_skips_everyone(self):
        guild, parts = make_guild()
        snap = capture_snapshot(guild, taken_by=str(OWNER_ID), taken_at=123.0)
        self.assertEqual(snap["counts"], {"roles": 2, "categories": 1, "channels": 2})
        self.assertEqual([r["name"] for r in snap["roles"]], ["VIP", "ModTeam"])
        channel = next(c for c in snap["channels"] if c["name"] == "general")
        self.assertEqual(channel["type"], "text")
        self.assertEqual(channel["category_name"], "Community")
        self.assertEqual(channel["category_id"], "401")
        self.assertEqual(channel["topic"], "chat here")
        self.assertEqual(len(channel["overwrites"]), 1)
        self.assertEqual(channel["overwrites"][0]["target_type"], "role")
        role = snap["roles"][0]
        self.assertGreater(role["permissions"], 0)

    def test_json_roundtrip_and_corrupt_payloads(self):
        guild, _ = make_guild()
        snap = capture_snapshot(guild, taken_at=1.0)
        restored = snapshot_from_json(snapshot_to_json(snap))
        self.assertEqual(restored["counts"], snap["counts"])
        self.assertIsNone(snapshot_from_json(""))
        self.assertIsNone(snapshot_from_json(None))
        self.assertIsNone(snapshot_from_json("{not json"))
        self.assertIsNone(snapshot_from_json('{"version": 99, "roles": []}'))

    def test_caps_truncate_and_report(self):
        roles = [FakeRole(1000 + i, f"R{i}", i) for i in range(MAX_SNAPSHOT_ROLES + 10)]
        guild = FakeGuild(roles=roles, categories=[], channels=[])
        snap = capture_snapshot(guild)
        self.assertEqual(len(snap["roles"]), MAX_SNAPSHOT_ROLES)
        self.assertEqual(snap["truncated"]["roles"], 10)


class PlanApplyTest(unittest.TestCase):
    def test_snapshot_delete_restore_acceptance(self):
        guild, parts = make_guild()
        snap = capture_snapshot(guild, taken_by=str(OWNER_ID))
        # Attacker deletes a channel, a role and the whole category.
        guild.channels = [c for c in guild.channels if c.id != parts["general"].id]
        guild.roles = [r for r in guild.roles if r.id != parts["vip"].id]
        guild.categories = []

        plan = plan_restore(snap, capture_snapshot(guild), bot_top_position(guild))
        self.assertEqual([r["name"] for r in plan["roles"]], ["VIP"])
        self.assertEqual([c["name"] for c in plan["categories"]], ["Community"])
        self.assertEqual([c["name"] for c in plan["channels"]], ["general"])

        result = run(apply_restore(guild, plan))
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["roles_created"], 1)
        self.assertEqual(result["categories_created"], 1)
        self.assertEqual(result["channels_created"], 1)
        recreated = guild.created_channels[0]
        self.assertEqual(recreated.name, "general")
        self.assertEqual(recreated.category.name, "Community")
        # Untouched entries still exist exactly once (restore never deletes).
        self.assertEqual([c.name for c in guild.channels].count("Lounge"), 1)
        self.assertEqual([r.name for r in guild.roles].count("ModTeam"), 1)

    def test_second_restore_is_idempotent(self):
        guild, parts = make_guild()
        snap = capture_snapshot(guild)
        guild.channels = [c for c in guild.channels if c.id != parts["voice"].id]
        run(apply_restore(guild, plan_restore(snap, capture_snapshot(guild), bot_top_position(guild))))
        plan2 = plan_restore(snap, capture_snapshot(guild), bot_top_position(guild))
        self.assertEqual(plan2["roles"], [])
        self.assertEqual(plan2["categories"], [])
        self.assertEqual(plan2["channels"], [])

    def test_hierarchy_and_managed_roles_skipped_not_created(self):
        guild, _ = make_guild()
        snap = capture_snapshot(guild)
        snap["roles"].append({"id": "8001", "name": "Overlord", "position": 25,
                              "color": 0, "permissions": 8, "hoist": False,
                              "mentionable": False, "managed": False})
        snap["roles"].append({"id": "8002", "name": "IntegrationBot", "position": 2,
                              "color": 0, "permissions": 0, "hoist": False,
                              "mentionable": False, "managed": True})
        plan = plan_restore(snap, capture_snapshot(guild), bot_top_position(guild))
        skipped = {s["name"]: s["reason"] for s in plan["skipped_roles"]}
        self.assertEqual(skipped, {"Overlord": "above_bot", "IntegrationBot": "managed"})
        self.assertEqual(plan["roles"], [])
        result = run(apply_restore(guild, plan))
        self.assertEqual(result["roles_created"], 0)
        self.assertEqual(guild.created_roles, [])

    def test_unknown_bot_top_position_creates_no_roles(self):
        guild, parts = make_guild()
        snap = capture_snapshot(guild)
        guild.roles = [r for r in guild.roles if r.id != parts["vip"].id]
        plan = plan_restore(snap, capture_snapshot(guild), 0)
        self.assertEqual(plan["roles"], [])
        self.assertTrue(any(s["name"] == "VIP" for s in plan["skipped_roles"]))

    def test_creation_failure_is_collected_not_fatal(self):
        guild, parts = make_guild()
        snap = capture_snapshot(guild)
        guild.channels = [c for c in guild.channels if c.id != parts["general"].id]

        async def boom(**kwargs):
            raise RuntimeError("missing access")

        guild.create_text_channel = boom
        plan = plan_restore(snap, capture_snapshot(guild), bot_top_position(guild))
        result = run(apply_restore(guild, plan))
        self.assertEqual(result["channels_created"], 0)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("general", result["errors"][0])


class CogLayerTest(unittest.TestCase):
    def _ctx(self, guild, author_id, db):
        return SimpleNamespace(
            guild=guild,
            author=SimpleNamespace(id=author_id),
            bot=SimpleNamespace(db=db, user=None),
            interaction=None,
            defer=AsyncMock(),
            send=AsyncMock(),
        )

    def test_command_surface_exists(self):
        from Commands.restore import ServerSnapshot

        cog = ServerSnapshot(SimpleNamespace(db=FakeDB(), user=None))
        self.assertIsNotNone(cog.snapshot)
        self.assertIsNotNone(cog.restore)

    def test_only_guild_owner_passes_checks(self):
        from Commands.restore import _guild_owner_only
        from core.checks import CommandNotAllowed

        @_guild_owner_only()
        async def dummy(ctx):
            return True

        predicate = dummy.__commands_checks__[0]
        owner_ctx = SimpleNamespace(guild=SimpleNamespace(owner_id=OWNER_ID), author=SimpleNamespace(id=OWNER_ID))
        admin_ctx = SimpleNamespace(guild=SimpleNamespace(owner_id=OWNER_ID), author=SimpleNamespace(id=ADMIN_ID))
        self.assertTrue(run(predicate(owner_ctx)))
        with self.assertRaises(CommandNotAllowed):
            run(predicate(admin_ctx))

    def test_cog_restore_end_to_end_logs_event(self):
        from Commands.restore import ServerSnapshot

        db = FakeDB()
        guild, parts = make_guild()
        bot = SimpleNamespace(db=db, user=None, guilds=[guild])
        cog = ServerSnapshot(bot)

        snap_ctx = self._ctx(guild, OWNER_ID, db)
        run(ServerSnapshot.snapshot.callback(cog, snap_ctx))
        self.assertIn(str(GUILD_ID), db.snapshots)
        self.assertIn("SERVER_SNAPSHOT", [e[2] for e in db.admin_events])

        guild.channels = [c for c in guild.channels if c.id != parts["general"].id]
        restore_ctx = self._ctx(guild, OWNER_ID, db)
        run(ServerSnapshot.restore.callback(cog, restore_ctx))
        self.assertIn("general", [c.name for c in guild.channels])
        restore_events = [e for e in db.admin_events if e[2] == "SERVER_RESTORE"]
        self.assertEqual(len(restore_events), 1)
        self.assertIn("channels_created=1", restore_events[0][4])

    def test_cog_restore_without_snapshot_is_a_noop_reply(self):
        from Commands.restore import ServerSnapshot

        db = FakeDB()
        guild, _ = make_guild()
        cog = ServerSnapshot(SimpleNamespace(db=db, user=None, guilds=[guild]))
        ctx = self._ctx(guild, OWNER_ID, db)
        run(ServerSnapshot.restore.callback(cog, ctx))
        self.assertEqual(guild.created_channels, [])
        self.assertEqual([e for e in db.admin_events if e[2] == "SERVER_RESTORE"], [])


if __name__ == "__main__":
    unittest.main()
