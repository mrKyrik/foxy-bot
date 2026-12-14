"""GAP-B3 (G13) voice-linked roles pin tests.

Scope: join grants the mapped role(s), leave/switch removes exactly
the roles this feature granted; a role the member already held
(granted by another system) is never recorded and survives the
leave; hierarchy/@everyone/managed rejections are logged; Discord
Forbidden on add/remove is logged and never breaks voice logging;
the guild toggle stops future grants but granted roles still come
off; legacy fake DBs stay inert; DB accessor parsing; /voiceroles
admin commands; 4-language locale parity.
"""
import asyncio
import logging
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

from Commands.voiceroles import VoiceRoles
import Events.voice as voice_module
from core import voice_roles as vr
from core.database import TABLE_PRIMARY_KEYS, Database


def run(coro):
    return asyncio.run(coro)


def _forbidden():
    resp = SimpleNamespace(status=403, reason="Forbidden", message="Forbidden", code=50013)
    return discord.Forbidden(resp, "Missing Access")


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
        self.voice_channels = []

    def add_role(self, role):
        role.guild = self
        self._roles[role.id] = role
        return role

    def get_role(self, rid):
        return self._roles.get(int(rid))


class FakeChannel:
    def __init__(self, cid, guild, name="vc"):
        self.id = cid
        self.guild = guild
        self.name = name
        self.mention = f"<#{cid}>"
        self.members = []


class FakeMember:
    def __init__(self, guild, mid=333, roles=()):
        self.id = mid
        self.bot = False
        self.name = "uye-a"
        self.guild = guild
        self.display_avatar = SimpleNamespace(url="http://x/a.png")
        self.mention = f"<@{mid}>"
        self.roles = list(roles)
        self.add_roles = AsyncMock(side_effect=self._add)
        self.remove_roles = AsyncMock(side_effect=self._remove)
        self.fail_add = None
        self.fail_remove = None

    async def _add(self, role):
        if self.fail_add is not None:
            raise self.fail_add
        if role not in self.roles:
            self.roles.append(role)

    async def _remove(self, role):
        if self.fail_remove is not None:
            raise self.fail_remove
        if role in self.roles:
            self.roles.remove(role)

    def role_ids(self):
        return {str(r.id) for r in self.roles}


class FakeDB:
    """Real coroutine accessors backed by dicts (the live-DB shape)."""

    def __init__(self):
        self.mappings = []  # [{"channel_id", "role_id"}]
        self.settings = {}  # guild_id -> {"enabled": bool}
        self.update_user_cache = AsyncMock()
        self.update_channel_cache = AsyncMock()
        self.log_db_event = AsyncMock()

    async def get_voice_roles(self, guild_id, channel_id=None):
        return [
            dict(m) for m in self.mappings
            if channel_id is None or m["channel_id"] == str(channel_id)
        ]

    async def get_voice_role_settings(self, guild_id):
        row = self.settings.get(str(guild_id))
        return dict(row) if row else None

    async def set_voice_role_enabled(self, guild_id, enabled):
        self.settings[str(guild_id)] = {"enabled": bool(enabled)}

    async def add_voice_role(self, guild_id, channel_id, role_id):
        row = {
            "channel_id": str(channel_id), "role_id": str(role_id),
        }
        if row in self.mappings:
            return False
        self.mappings.append(row)
        return True

    async def remove_voice_role(self, guild_id, channel_id, role_id):
        row = {
            "channel_id": str(channel_id), "role_id": str(role_id),
        }
        if row in self.mappings:
            self.mappings.remove(row)
            return True
        return False


def _vs(channel):
    return SimpleNamespace(channel=channel, self_stream=False, self_video=False)


class VoiceWorld(unittest.TestCase):
    """Shared fake world: guild 999, bot top role position 10."""

    def setUp(self):
        self.guild = FakeGuild()
        self.everyone = self.guild.add_role(
            FakeRole(999, position=0, name="@everyone", is_default=True)
        )
        self.dj = self.guild.add_role(FakeRole(501, position=2, name="DJ"))
        self.gamer = self.guild.add_role(FakeRole(502, position=3, name="Gamer"))
        self.admin_role = self.guild.add_role(FakeRole(503, position=10, name="Admin"))
        self.managed = self.guild.add_role(FakeRole(504, position=1, managed=True))
        self.chan_a = FakeChannel(100, self.guild, "stage")
        self.chan_b = FakeChannel(200, self.guild, "games")
        self.db = FakeDB()
        self.bot = SimpleNamespace(db=self.db, guilds=[self.guild])
        self.cog = voice_module.VoiceEvents(self.bot)

        async def _no_log_settings(guild):
            return None, None

        self.cog.get_log_settings = _no_log_settings
        self.member = FakeMember(self.guild)

    def map(self, channel, role):
        self.db.mappings.append(
            {"channel_id": str(channel.id), "role_id": str(role.id)}
        )

    def voice(self, before, after):
        run(self.cog.on_voice_state_update(self.member, _vs(before), _vs(after)))


class TestPureDecisions(unittest.TestCase):
    def _role(self, rid=1, **kw):
        return SimpleNamespace(id=rid, position=kw.get("position", 1),
                               managed=kw.get("managed", False),
                               is_default=kw.get("is_default", False),
                               name=kw.get("name", "r"))

    def test_grant_basic(self):
        self.assertEqual(
            vr.grant_decision(self._role(), guild_id=999,
                              member_role_ids=set(), bot_top_position=10),
            "grant",
        )

    def test_grant_already_has(self):
        self.assertEqual(
            vr.grant_decision(self._role(), guild_id=999,
                              member_role_ids={"1"}, bot_top_position=10),
            "already_has",
        )

    def test_grant_hierarchy_boundary(self):
        at = self._role(position=10)
        below = self._role(position=9)
        self.assertEqual(
            vr.grant_decision(at, guild_id=999, member_role_ids=set(),
                              bot_top_position=10),
            "hierarchy",
        )
        self.assertEqual(
            vr.grant_decision(below, guild_id=999, member_role_ids=set(),
                              bot_top_position=10),
            "grant",
        )

    def test_grant_everyone_managed_missing(self):
        self.assertEqual(
            vr.grant_decision(self._role(999), guild_id=999,
                              member_role_ids=set(), bot_top_position=10),
            "everyone",
        )
        self.assertEqual(
            vr.grant_decision(self._role(managed=True), guild_id=999,
                              member_role_ids=set(), bot_top_position=10),
            "managed",
        )
        self.assertEqual(
            vr.grant_decision(None, guild_id=999, member_role_ids=set(),
                              bot_top_position=10),
            "missing_role",
        )

    def test_removal_decisions(self):
        role = self._role()
        self.assertEqual(
            vr.removal_decision(role, member_role_ids={"1"}, bot_top_position=10),
            "remove",
        )
        self.assertEqual(
            vr.removal_decision(role, member_role_ids=set(), bot_top_position=10),
            "not_present",
        )
        above = self._role(position=11)
        self.assertEqual(
            vr.removal_decision(above, member_role_ids={"1"}, bot_top_position=10),
            "hierarchy",
        )
        self.assertEqual(
            vr.removal_decision(None, member_role_ids={"1"}, bot_top_position=10),
            "missing_role",
        )
        everyone = self._role(999, name="@everyone", is_default=True)
        self.assertEqual(
            vr.removal_decision(everyone, member_role_ids={"999"}, bot_top_position=10),
            "everyone",
        )

    def test_parse_mapping_rows(self):
        rows = [
            {"channel_id": 100, "role_id": 501},
            (200, 502),
            {"channel_id": None, "role_id": 1},
            "junk",
        ]
        self.assertEqual(
            vr.parse_mapping_rows(rows),
            [
                {"channel_id": "100", "role_id": "501"},
                {"channel_id": "200", "role_id": "502"},
            ],
        )

    def test_fetch_inert_on_fake_db(self):
        self.assertIsNone(run(vr.fetch_channel_role_ids(MagicMock(), 999, 100)))
        self.assertIsNone(run(vr.fetch_guild_enabled(MagicMock(), 999)))
        self.assertIsNone(run(vr.fetch_channel_role_ids(None, 999, 100)))

    def test_fetch_enabled_default_and_explicit(self):
        db = FakeDB()
        self.assertTrue(run(vr.fetch_guild_enabled(db, 999)))
        db.settings["999"] = {"enabled": False}
        self.assertFalse(run(vr.fetch_guild_enabled(db, 999)))


class TestListener(VoiceWorld):
    def test_join_grants_and_leave_removes(self):
        self.map(self.chan_a, self.dj)
        self.voice(None, self.chan_a)
        self.assertIn("501", self.member.role_ids())
        self.member.add_roles.assert_awaited_once()
        self.voice(self.chan_a, None)
        self.assertNotIn("501", self.member.role_ids())
        self.member.remove_roles.assert_awaited_once()

    def test_multi_mapping_grants_all(self):
        self.map(self.chan_a, self.dj)
        self.map(self.chan_a, self.gamer)
        self.voice(None, self.chan_a)
        self.assertEqual(self.member.role_ids(), {"501", "502"})
        self.assertEqual(self.member.add_roles.await_count, 2)
        self.voice(self.chan_a, None)
        self.assertEqual(self.member.role_ids(), set())

    def test_preexisting_role_survives_leave(self):
        # Role granted by another system before joining: the feature
        # must not record it, call add again, or remove it on leave.
        self.member.roles.append(self.dj)
        self.map(self.chan_a, self.dj)
        self.voice(None, self.chan_a)
        self.member.add_roles.assert_not_awaited()
        self.voice(self.chan_a, None)
        self.member.remove_roles.assert_not_awaited()
        self.assertIn("501", self.member.role_ids())

    def test_switch_removes_old_grants_new(self):
        self.map(self.chan_a, self.dj)
        self.map(self.chan_b, self.gamer)
        self.voice(None, self.chan_a)
        self.voice(self.chan_a, self.chan_b)
        self.assertEqual(self.member.role_ids(), {"502"})
        self.voice(self.chan_b, None)
        self.assertEqual(self.member.role_ids(), set())

    def test_stream_toggle_does_not_regrant(self):
        self.map(self.chan_a, self.dj)
        self.voice(None, self.chan_a)
        self.assertEqual(self.member.add_roles.await_count, 1)
        before = _vs(self.chan_a)
        after = _vs(self.chan_a)
        after.self_stream = True
        run(self.cog.on_voice_state_update(self.member, before, after))
        self.assertEqual(self.member.add_roles.await_count, 1)
        self.assertEqual(self.member.role_ids(), {"501"})

    def test_unmapped_channel_inert(self):
        self.voice(None, self.chan_a)
        self.member.add_roles.assert_not_awaited()
        self.assertEqual(self.member.role_ids(), set())

    def test_hierarchy_rejection_logged_and_skipped(self):
        self.map(self.chan_a, self.admin_role)  # position 10 == bot top
        with self.assertLogs("Events.voice", level="WARNING") as cm:
            self.voice(None, self.chan_a)
        self.member.add_roles.assert_not_awaited()
        joined = "\n".join(cm.output)
        self.assertIn("hierarchy", joined)
        self.assertIn("503", joined)
        self.voice(self.chan_a, None)
        self.member.remove_roles.assert_not_awaited()

    def test_forbidden_on_add_logged_not_tracked(self):
        self.map(self.chan_a, self.dj)
        self.member.fail_add = _forbidden()
        with self.assertLogs("Events.voice", level="WARNING") as cm:
            self.voice(None, self.chan_a)  # must not raise
        self.assertIn("hierarchy", "\n".join(cm.output))
        self.assertEqual(self.member.role_ids(), set())
        self.member.fail_add = None
        self.voice(self.chan_a, None)
        self.member.remove_roles.assert_not_awaited()

    def test_forbidden_on_remove_logged(self):
        self.map(self.chan_a, self.dj)
        self.voice(None, self.chan_a)
        self.member.fail_remove = _forbidden()
        with self.assertLogs("Events.voice", level="WARNING") as cm:
            self.voice(self.chan_a, None)  # must not raise
        self.assertIn("hierarchy", "\n".join(cm.output))

    def test_disabled_guild_grants_nothing_but_leave_still_cleans(self):
        self.map(self.chan_a, self.dj)
        self.voice(None, self.chan_a)
        self.assertIn("501", self.member.role_ids())
        run(self.db.set_voice_role_enabled(999, False))
        # Joining again while disabled grants nothing new.
        self.voice(self.chan_a, None)
        self.assertNotIn("501", self.member.role_ids())  # cleanup ran
        self.voice(None, self.chan_a)
        self.assertNotIn("501", self.member.role_ids())

    def test_adopt_existing_on_restart_sync(self):
        # Member already holds the role when the bot restarts with
        # them inside the channel: adopt (no add call), leave removes.
        self.member.roles.append(self.dj)
        self.map(self.chan_a, self.dj)
        run(self.cog._apply_voice_role_grants(
            self.member, self.chan_a, adopt_existing=True))
        self.member.add_roles.assert_not_awaited()
        self.voice(self.chan_a, None)
        self.assertNotIn("501", self.member.role_ids())

    def test_fake_db_stays_inert(self):
        bot = MagicMock()
        bot.db.update_user_cache = AsyncMock()
        bot.db.update_channel_cache = AsyncMock()
        bot.db.log_db_event = AsyncMock()
        cog = voice_module.VoiceEvents(bot)

        async def _settings(guild):
            return None, None

        cog.get_log_settings = _settings
        run(cog.on_voice_state_update(self.member, _vs(None), _vs(self.chan_a)))
        self.member.add_roles.assert_not_awaited()
        self.assertEqual(self.member.role_ids(), set())

    def test_deleted_mapped_role_logged_not_fatal(self):
        self.db.mappings.append({"channel_id": "100", "role_id": "9999"})
        with self.assertLogs("Events.voice", level="WARNING") as cm:
            self.voice(None, self.chan_a)
        self.assertIn("missing_role", "\n".join(cm.output))
        self.member.add_roles.assert_not_awaited()


class TestDatabaseAccessors(unittest.TestCase):
    def _db(self):
        return Database.__new__(Database)

    def test_pk_map_entries(self):
        self.assertEqual(TABLE_PRIMARY_KEYS["voice_role_settings"], ["guild_id"])
        self.assertEqual(
            TABLE_PRIMARY_KEYS["voice_roles"],
            ["guild_id", "channel_id", "role_id"],
        )

    def test_add_remove_mapping_existence_first(self):
        db = self._db()
        calls = []
        db.fetchone = AsyncMock(return_value=None)

        async def _execute(query, *args):
            calls.append((query, args))
            return SimpleNamespace(rowcount=1)

        db.execute = _execute
        self.assertTrue(run(db.add_voice_role(999, 100, 501)))
        self.assertIn("INSERT INTO voice_roles", calls[0][0])
        # Already mapped: fetchone finds the row, no INSERT happens.
        db.fetchone = AsyncMock(return_value={"role_id": "501"})
        calls.clear()
        self.assertFalse(run(db.add_voice_role(999, 100, 501)))
        self.assertEqual(calls, [])
        self.assertTrue(run(db.remove_voice_role(999, 100, 501)))

    def test_get_settings_tuple_and_dict_rows(self):
        db = self._db()
        db.fetchone = AsyncMock(return_value=(0,))
        self.assertEqual(run(db.get_voice_role_settings(999)), {"enabled": False})
        db.fetchone = AsyncMock(return_value={"enabled": 1})
        self.assertEqual(run(db.get_voice_role_settings(999)), {"enabled": True})
        db.fetchone = AsyncMock(return_value=None)
        self.assertIsNone(run(db.get_voice_role_settings(999)))

    def test_get_voice_roles_rows(self):
        db = self._db()
        db.fetchall = AsyncMock(return_value=[
            {"channel_id": 100, "role_id": 501}, (200, 502),
        ])
        self.assertEqual(
            run(db.get_voice_roles(999)),
            [
                {"channel_id": "100", "role_id": "501"},
                {"channel_id": "200", "role_id": "502"},
            ],
        )

    def test_ensure_swallows_00955_never_raises(self):
        db = self._db()
        ddl = []

        async def _execute(query, *args):
            ddl.append(query)
            if "voice_roles" in query and "settings" not in query:
                raise Exception("ORA-00955: name is already used by existing object")
            return SimpleNamespace(rowcount=0)

        db.execute = _execute
        run(db._ensure_voice_role_tables())  # must not raise
        self.assertEqual(len(ddl), 2)
        self.assertTrue(any("voice_role_settings" in q for q in ddl))
        self.assertTrue(any("voice_roles" in q and "settings" not in q for q in ddl))

        async def _boom(query, *args):
            raise Exception("connection lost")

        db.execute = _boom
        with self.assertLogs("core.database", level="ERROR"):
            run(db._ensure_voice_role_tables())  # logged, still no raise


def fake_ctx(guild, db, *, manage=True):
    ctx = SimpleNamespace()
    ctx.guild = guild
    ctx.author = SimpleNamespace(
        id=31337,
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


class TestCommands(VoiceWorld):
    def setUp(self):
        super().setUp()
        self.cmd_bot = SimpleNamespace(db=self.db)
        self.stage_cog = VoiceRoles(self.cmd_bot)

    def _add(self, ctx, channel, role):
        run(self.stage_cog.voiceroles_add.callback(self.stage_cog, ctx, channel, role))

    def test_add_ok_and_duplicate_reported(self):
        ctx = fake_ctx(self.guild, self.db)
        self._add(ctx, self.chan_a, self.dj)
        self.assertEqual(len(self.db.mappings), 1)
        self._add(ctx, self.chan_a, self.dj)
        self.assertEqual(len(self.db.mappings), 1)  # not stored twice
        self.assertIn("<@&501>", sent_text(ctx))  # duplicate reported

    def test_add_rejects_hierarchy_everyone_managed_foreign(self):
        ctx = fake_ctx(self.guild, self.db)
        with self.assertLogs("Commands.voiceroles", level="WARNING"):
            self._add(ctx, self.chan_a, self.admin_role)
        self._add(ctx, self.chan_a, self.everyone)
        self._add(ctx, self.chan_a, self.managed)
        other = FakeGuild(888)
        foreign_role = other.add_role(FakeRole(601, position=1))
        self._add(ctx, self.chan_a, foreign_role)
        foreign_chan = FakeChannel(300, other)
        self._add(ctx, foreign_chan, self.dj)
        self.assertEqual(self.db.mappings, [])

    def test_remove_and_not_mapped(self):
        ctx = fake_ctx(self.guild, self.db)
        self._add(ctx, self.chan_a, self.dj)
        run(self.stage_cog.voiceroles_remove.callback(
            self.stage_cog, ctx, self.chan_a, self.dj))
        self.assertEqual(self.db.mappings, [])
        run(self.stage_cog.voiceroles_remove.callback(
            self.stage_cog, ctx, self.chan_a, self.dj))
        self.assertTrue(sent_text(ctx))

    def test_enable_disable_toggle(self):
        ctx = fake_ctx(self.guild, self.db)
        run(self.stage_cog.voiceroles_disable.callback(self.stage_cog, ctx))
        self.assertEqual(self.db.settings["999"], {"enabled": False})
        run(self.stage_cog.voiceroles_enable.callback(self.stage_cog, ctx))
        self.assertEqual(self.db.settings["999"], {"enabled": True})

    def test_status_lists_mappings(self):
        ctx = fake_ctx(self.guild, self.db)
        self._add(ctx, self.chan_a, self.dj)
        run(self.stage_cog.voiceroles_group.callback(self.stage_cog, ctx))
        text = sent_text(ctx)
        self.assertIn("<#100>", text)
        self.assertIn("<@&501>", text)

    def test_no_permission_rejected(self):
        ctx = fake_ctx(self.guild, self.db, manage=False)
        self._add(ctx, self.chan_a, self.dj)
        self.assertEqual(self.db.mappings, [])
        text = sent_text(ctx)
        self.assertTrue(text)


class TestLocales(unittest.TestCase):
    def test_voiceroles_key_parity_and_placeholders(self):
        import json
        import re

        base = None
        for lang in ("en", "tr", "de", "fr"):
            with open(f"locales/{lang}.json", encoding="utf-8") as fh:
                data = json.load(fh)
            block = data["voiceroles"]
            keys = set(block)
            if base is None:
                base = keys
            self.assertEqual(keys, base, lang)
            self.assertEqual(list(block), sorted(block), lang)
            for key in ("voiceroles", "voiceroles-add", "voiceroles-remove",
                        "voiceroles-enable", "voiceroles-disable"):
                self.assertIn(key, data["cmd"], (lang, key))
            if lang != "en":
                en_block = None
                with open("locales/en.json", encoding="utf-8") as fh:
                    en_block = json.load(fh)["voiceroles"]
                for key, value in block.items():
                    self.assertEqual(
                        sorted(re.findall(r"\{(\w+)\}", value)),
                        sorted(re.findall(r"\{(\w+)\}", en_block[key])),
                        (lang, key),
                    )


if __name__ == "__main__":
    unittest.main()
