"""GAP-G14 custom commands (static prefix replies) pin tests.

Scope: pure trigger/response/cooldown/role decisions in
core.custom_commands; Database accessor parsing and the _ensure
pattern; the main.py invocation hook (defined command sends, embed
option, role gate + owner bypass, per-member and per-channel
cooldowns, built-in collision falls through, unknown triggers fall
through, legacy fake DBs stay inert, mention sanitisation on send);
the f.ozelkomut management cog (add/update/delete/list, permission
gate, built-in collision and validation rejections); panel API
validation helpers; 4-language locale parity/alphabetical order.
"""
import asyncio
import inspect
import json
import logging
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import discord  # noqa: E402

from Commands.ozelkomut import CustomCommands, parse_add_rest  # noqa: E402
from core import custom_commands as cc  # noqa: E402
from core.database import TABLE_PRIMARY_KEYS, Database  # noqa: E402

import main as bot_main  # noqa: E402


def run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Pure decisions
# ---------------------------------------------------------------------------

class TestTriggerValidation(unittest.TestCase):
    def test_normalise_strips_prefixes_and_lowercases(self):
        self.assertEqual(cc.normalise_trigger("!Duyuru"), "duyuru")
        self.assertEqual(cc.normalise_trigger("f.duyuru"), "duyuru")
        self.assertEqual(cc.normalise_trigger("  /DUYURU "), "duyuru")
        self.assertEqual(cc.normalise_trigger("!f.duyuru"), "duyuru")
        self.assertEqual(cc.normalise_trigger(None), "")
        self.assertEqual(cc.normalise_trigger(123), "")

    def test_validate_ok_and_turkish(self):
        self.assertEqual(cc.validate_trigger("duyuru"), (True, "duyuru", "ok"))
        ok, word, _ = cc.validate_trigger("kayıtlar_açık")
        self.assertTrue(ok)
        self.assertEqual(word, "kayıtlar_açık")

    def test_validate_rejections(self):
        self.assertEqual(cc.validate_trigger("")[2], "empty")
        self.assertEqual(cc.validate_trigger("   ")[2], "empty")
        self.assertEqual(cc.validate_trigger("x" * 33)[2], "too_long")
        self.assertEqual(cc.validate_trigger("iki kelime")[2], "bad_chars")
        self.assertEqual(cc.validate_trigger("@everyone")[2], "bad_chars")
        self.assertEqual(cc.validate_trigger("<@123>")[2], "bad_chars")
        self.assertEqual(cc.validate_trigger("a/b")[2], "bad_chars")
        self.assertEqual(cc.validate_trigger("ozelkomut")[2], "reserved")
        self.assertEqual(cc.validate_trigger("ÖZELKOMUT")[2], "reserved")

    def test_response_cap_boundary(self):
        self.assertEqual(cc.validate_response("x" * 2000), (True, "ok"))
        self.assertEqual(cc.validate_response("x" * 2001), (False, "too_long"))
        self.assertEqual(cc.validate_response("   "), (False, "empty"))
        self.assertEqual(cc.validate_response("merhaba", use_embed=True), (True, "ok"))

    def test_cooldown_and_scope(self):
        self.assertEqual(cc.validate_cooldown(0), (0, True))
        self.assertEqual(cc.validate_cooldown(86400), (86400, True))
        self.assertEqual(cc.validate_cooldown(86401), (0, False))
        self.assertEqual(cc.validate_cooldown(-1), (0, False))
        self.assertEqual(cc.validate_cooldown("abc"), (0, False))
        self.assertEqual(cc.normalise_scope("channel"), "channel")
        self.assertEqual(cc.normalise_scope("CHANNEL"), "channel")
        self.assertEqual(cc.normalise_scope("saçma"), "user")
        self.assertEqual(cc.normalise_scope(None), "user")


class TestSanitiseAndParse(unittest.TestCase):
    def test_mass_mentions_broken(self):
        out = cc.sanitise_response("selam @everyone ve @HERE!")
        self.assertNotIn("@everyone", out)
        self.assertNotIn("@HERE", out)
        self.assertIn("@\u200beveryone", out)
        self.assertIn("@\u200bHERE", out)

    def test_plain_text_unchanged(self):
        self.assertEqual(cc.sanitise_response("eposta@ornek.com"), "eposta@ornek.com")
        self.assertEqual(cc.sanitise_response(""), "")

    def test_parse_invocation(self):
        self.assertEqual(cc.parse_invocation("f.duyuru"), "duyuru")
        self.assertEqual(cc.parse_invocation("f.duyuru ekstra arg"), "duyuru")
        self.assertEqual(cc.parse_invocation("f.DUYURU"), "duyuru")
        self.assertEqual(cc.parse_invocation("<@42> duyuru", bot_id=42), "duyuru")
        self.assertEqual(cc.parse_invocation("<@!42> duyuru", bot_id=42), "duyuru")
        self.assertIsNone(cc.parse_invocation("duyuru", bot_id=42))
        self.assertIsNone(cc.parse_invocation("f.", bot_id=42))
        self.assertEqual(cc.parse_invocation("f.iki kelime"), "iki")  # args ignored
        self.assertIsNone(cc.parse_invocation("", bot_id=42))
        self.assertIsNone(cc.parse_invocation("merhaba f.duyuru"))


class TestTemplateVariables(unittest.TestCase):
    """flow13-cmdvars: send-time variables, order, cap, args capture."""

    VALUES = dict(user="<@333>", username="Ahmet", server="Test Sunucu",
                  channel="<#555>", args="iki kelime")

    def test_each_variable_substituted(self):
        for token, expected in [
            ("{user}", "<@333>"), ("{username}", "Ahmet"),
            ("{server}", "Test Sunucu"), ("{channel}", "<#555>"),
            ("{args}", "iki kelime"),
        ]:
            self.assertEqual(cc.substitute_variables(token, **self.VALUES), expected, token)
        out = cc.substitute_variables(
            "{user} {username} @ {server} / {channel}: {args}", **self.VALUES)
        self.assertEqual(out, "<@333> Ahmet @ Test Sunucu / <#555>: iki kelime")

    def test_unknown_placeholders_stay_literal(self):
        out = cc.substitute_variables("{bilinmeyen} {user.id} {user}", **self.VALUES)
        self.assertEqual(out, "{bilinmeyen} {user.id} <@333>")
        self.assertEqual(cc.substitute_variables("{nope}", **self.VALUES), "{nope}")

    def test_missing_values_become_empty(self):
        self.assertEqual(cc.substitute_variables("[{args}][{server}]"), "[][]")
        self.assertEqual(cc.substitute_variables("{user}", user=None), "")

    def test_documented_set(self):
        self.assertEqual(cc.TEMPLATE_VARIABLES,
                         ("user", "username", "server", "channel", "args"))

    def test_substitution_before_sanitise_neutralises_everyone(self):
        # @everyone arriving via a substituted value must still break.
        out = cc.render_response_text(
            "selam {username} {args}", username="@everyone", args="@here!")
        self.assertNotIn("@everyone", out)
        self.assertNotIn("@here", out)
        self.assertIn("@\u200beveryone", out)
        self.assertIn("@\u200bhere", out)

    def test_cap_applies_after_substitution(self):
        out = cc.render_response_text("x" * 1990 + "{args}", args="y" * 100)
        self.assertEqual(len(out), cc.MAX_RESPONSE_CHARS)
        self.assertTrue(out.startswith("x" * 1990))
        # Short stored text under the cap is untouched.
        self.assertEqual(cc.render_response_text("kisa {args}", args="metin"),
                         "kisa metin")

    def test_parse_invocation_with_args(self):
        self.assertEqual(cc.parse_invocation_with_args("f.duyuru"), ("duyuru", ""))
        self.assertEqual(cc.parse_invocation_with_args("f.duyuru iki  kelime "),
                         ("duyuru", "iki  kelime"))
        self.assertEqual(cc.parse_invocation_with_args("<@42> duyuru a b", bot_id=42),
                         ("duyuru", "a b"))
        self.assertEqual(cc.parse_invocation_with_args("<@!42> duyuru", bot_id=42),
                         ("duyuru", ""))
        self.assertIsNone(cc.parse_invocation_with_args("duyuru x", bot_id=42))
        self.assertIsNone(cc.parse_invocation_with_args("f.", bot_id=42))
        # parse_invocation keeps its old word-only contract.
        self.assertEqual(cc.parse_invocation("f.duyuru a b"), "duyuru")


class TestRoleGate(unittest.TestCase):
    def _rec(self, role=None):
        return {"required_role_id": role}

    def test_empty_role_everyone(self):
        self.assertTrue(cc.role_allowed(self._rec(), member_role_ids=[]))
        self.assertTrue(cc.role_allowed(None, member_role_ids=[]))

    def test_holder_only(self):
        self.assertTrue(cc.role_allowed(self._rec("501"), member_role_ids=[501]))
        self.assertTrue(cc.role_allowed(self._rec("501"), member_role_ids=["501"]))
        self.assertFalse(cc.role_allowed(self._rec("501"), member_role_ids=[502]))
        self.assertFalse(cc.role_allowed(self._rec("501"), member_role_ids=[]))

    def test_owner_bypass(self):
        self.assertTrue(cc.role_allowed(self._rec("501"), member_role_ids=[], is_guild_owner=True))


class TestCooldown(unittest.TestCase):
    def test_window_and_no_extend_on_deny(self):
        tracker = cc.CooldownTracker()
        key = (("999", "duyuru", "user", "333"))
        self.assertEqual(tracker.check(key, 60, 1000.0), (True, 0))
        allowed, remaining = tracker.check(key, 60, 1030.0)
        self.assertFalse(allowed)
        self.assertAlmostEqual(remaining, 30.0)
        allowed, _ = tracker.check(key, 60, 1050.0)
        self.assertFalse(allowed)  # denied attempt did not stamp
        self.assertEqual(tracker.check(key, 60, 1061.0), (True, 0))

    def test_zero_cooldown_never_blocks(self):
        tracker = cc.CooldownTracker()
        for now in (0.0, 0.0, 1.0):
            self.assertTrue(tracker.check(("k",), 0, now)[0])

    def test_keys_scope(self):
        user_rec = {"trigger_name": "duyuru", "cooldown_scope": "user"}
        chan_rec = {"trigger_name": "duyuru", "cooldown_scope": "channel"}
        k1 = cc.cooldown_key(user_rec, guild_id=999, author_id=1, channel_id=5)
        k2 = cc.cooldown_key(user_rec, guild_id=999, author_id=2, channel_id=5)
        k3 = cc.cooldown_key(chan_rec, guild_id=999, author_id=1, channel_id=5)
        k4 = cc.cooldown_key(chan_rec, guild_id=999, author_id=2, channel_id=5)
        self.assertNotEqual(k1, k2)   # per-member: different authors differ
        self.assertEqual(k3, k4)      # per-channel: same channel, any author
        self.assertNotEqual(k1, k3)


class TestParseRows(unittest.TestCase):
    def test_dict_and_tuple_rows(self):
        expected = {
            "trigger_name": "duyuru", "response_text": "metin",
            "use_embed": True, "cooldown_seconds": 60,
            "cooldown_scope": "channel", "required_role_id": "501",
        }
        self.assertEqual(cc.parse_row({
            "trigger_name": "duyuru", "response_text": "metin", "use_embed": 1,
            "cooldown_seconds": 60, "cooldown_scope": "channel",
            "required_role_id": 501,
        }), expected)
        self.assertEqual(
            cc.parse_row(("duyuru", "metin", 1, 60, "channel", "501")), expected)

    def test_bad_rows_skipped(self):
        self.assertIsNone(cc.parse_row(None))
        self.assertIsNone(cc.parse_row("duyuru"))
        self.assertIsNone(cc.parse_row((1, 2)))
        self.assertEqual(cc.parse_rows([("a", "b", 0, 0, "user", None), None, "x"]),
                         [{"trigger_name": "a", "response_text": "b", "use_embed": False,
                           "cooldown_seconds": 0, "cooldown_scope": "user",
                           "required_role_id": None}])


# ---------------------------------------------------------------------------
# Database accessors (stubbed fetch/execute)
# ---------------------------------------------------------------------------

class TestDatabaseAccessors(unittest.TestCase):
    def _db(self, *, fetchone_rows=(), fetchall_rows=(), rowcount=1):
        db = Database.__new__(Database)
        rows = list(fetchone_rows)
        db.fetchone = AsyncMock(side_effect=lambda *a: rows.pop(0) if rows else None)
        db.fetchall = AsyncMock(return_value=list(fetchall_rows))
        db.execute = AsyncMock(return_value=SimpleNamespace(rowcount=rowcount))
        return db

    def test_registry_and_ensure_wiring(self):
        self.assertEqual(TABLE_PRIMARY_KEYS["custom_commands"], ["guild_id", "trigger_name"])
        init_src = inspect.getsource(Database.init)
        self.assertLess(init_src.index("_ensure_voice_role_tables()"),
                        init_src.index("_ensure_custom_command_tables()"))
        self.assertTrue(hasattr(Database, "_ensure_custom_command_tables"))

    def test_ensure_swallows_00955_and_other_errors(self):
        db = Database.__new__(Database)

        async def _exists(query, *args):
            raise Exception("ORA-00955: name is already used by an existing object")

        db.execute = _exists
        run(db._ensure_custom_command_tables())  # no raise, no log needed

        async def _boom(query, *args):
            raise Exception("connection lost")

        db.execute = _boom
        with self.assertLogs("core.database", level="ERROR"):
            run(db._ensure_custom_command_tables())

    def test_get_parsing_tuple_and_dict(self):
        db = self._db(fetchone_rows=[("duyuru", "metin", 1, 30, "channel", "501")])
        self.assertEqual(run(db.get_custom_command(999, "duyuru")), {
            "trigger_name": "duyuru", "response_text": "metin", "use_embed": True,
            "cooldown_seconds": 30, "cooldown_scope": "channel",
            "required_role_id": "501",
        })
        db = self._db(fetchone_rows=[None])
        self.assertIsNone(run(db.get_custom_command(999, "yok")))

    def test_get_all_order_and_skip_bad(self):
        db = self._db(fetchall_rows=[
            {"trigger_name": "a", "response_text": "1", "use_embed": 0,
             "cooldown_seconds": 0, "cooldown_scope": "user", "required_role_id": None},
            "bozuk-satir",
        ])
        records = run(db.get_custom_commands(999))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["trigger_name"], "a")

    def test_set_created_then_updated(self):
        db = self._db(fetchone_rows=[None])
        created = run(db.set_custom_command(999, "duyuru", "metin", True, 60, "user", "501", 7))
        self.assertTrue(created)
        sql = db.execute.call_args[0][0]
        self.assertIn("INSERT INTO custom_commands", sql)
        args = db.execute.call_args[0][1:]
        self.assertEqual(args[:3], ("999", "duyuru", "metin"))

        db = self._db(fetchone_rows=[("duyuru",)])
        created = run(db.set_custom_command(999, "duyuru", "yeni", False, 0, "user", None, 7))
        self.assertFalse(created)
        sql = db.execute.call_args[0][0]
        self.assertIn("UPDATE custom_commands", sql)

    def test_delete_rowcount_gated(self):
        db = self._db(rowcount=1)
        self.assertTrue(run(db.delete_custom_command(999, "duyuru")))
        db = self._db(rowcount=0)
        self.assertFalse(run(db.delete_custom_command(999, "yok")))


# ---------------------------------------------------------------------------
# Invocation hook (main._try_custom_command)
# ---------------------------------------------------------------------------

class FakeRole:
    def __init__(self, rid, name=None, managed=False, is_default=False):
        self.id = rid
        self.name = name or f"role-{rid}"
        self.managed = managed
        self.is_default = is_default
        self.guild = None


class FakeRecordDB:
    """Coroutine accessor over a dict (the live-DB shape)."""

    def __init__(self):
        self.records = {}
        self.calls = []

    async def get_custom_command(self, guild_id, trigger_name):
        self.calls.append((str(guild_id), str(trigger_name)))
        record = self.records.get((str(guild_id), str(trigger_name)))
        return dict(record) if record else None


def _record(**kw):
    base = {
        "trigger_name": "duyuru", "response_text": "Kayitlar acik.",
        "use_embed": False, "cooldown_seconds": 0, "cooldown_scope": "user",
        "required_role_id": None,
    }
    base.update(kw)
    return base


class HookWorld(unittest.TestCase):
    def setUp(self):
        self.guild = SimpleNamespace(id=999, owner_id=777)
        self.db = FakeRecordDB()
        self.builtins = {"kick": object(), "help": object(), "duyuru-builtin": object()}
        self.bot = SimpleNamespace(
            db=self.db,
            user=SimpleNamespace(id=42),
            get_command=lambda name: self.builtins.get(name),
        )
        self.channel = SimpleNamespace(send=AsyncMock())
        self.author = SimpleNamespace(id=333, bot=False, roles=[])

    def message(self, content, *, author=None, channel=None):
        return SimpleNamespace(
            guild=self.guild, author=author or self.author,
            channel=channel or self.channel, content=content,
        )

    def try_hook(self, message):
        return run(bot_main._try_custom_command(self.bot, message))


class TestInvocationHook(HookWorld):
    def test_defined_command_sends_plain_no_mentions(self):
        self.db.records[("999", "duyuru")] = _record(response_text="selam @everyone")
        handled = self.try_hook(self.message("f.duyuru"))
        self.assertTrue(handled)
        self.channel.send.assert_awaited_once()
        args, kwargs = self.channel.send.call_args
        self.assertEqual(args[0], "selam @\u200beveryone")  # sanitised on send
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        self.assertFalse(kwargs["allowed_mentions"].users)
        self.assertFalse(kwargs["allowed_mentions"].roles)

    def test_template_variables_substituted_at_send(self):
        self.guild.name = "Test Sunucu"
        self.author.mention = "<@333>"
        self.author.display_name = "Ahmet"
        self.author.name = "ahmet_dev"
        self.channel.mention = "<#555>"
        self.channel.name = "genel"
        self.db.records[("999", "duyuru")] = _record(
            response_text="{user} ({username}) @ {server} / {channel}: {args} {bilinmeyen}")
        handled = self.try_hook(self.message("f.duyuru merhaba dunya"))
        self.assertTrue(handled)
        sent = self.channel.send.call_args[0][0]
        self.assertEqual(
            sent, "<@333> (Ahmet) @ Test Sunucu / <#555>: merhaba dunya {bilinmeyen}")
        self.assertFalse(self.channel.send.call_args[1]["allowed_mentions"].users)

    def test_template_fallbacks_without_mention_attrs(self):
        # Fakes/objects lacking mention/display attrs: id- and name-based.
        self.guild.name = "Sunucu"
        self.channel.name = "genel"
        self.assertFalse(hasattr(self.author, "mention"))
        self.channel.id = 555
        self.db.records[("999", "duyuru")] = _record(
            response_text="{user} {channel} {server}")
        self.assertTrue(self.try_hook(self.message("f.duyuru")))
        sent = self.channel.send.call_args[0][0]
        self.assertEqual(sent, "<@333> #genel Sunucu")

    def test_template_everyone_from_args_still_neutralised(self):
        self.db.records[("999", "duyuru")] = _record(response_text="dikkat {args}")
        self.assertTrue(self.try_hook(self.message("f.duyuru @everyone @here")))
        sent = self.channel.send.call_args[0][0]
        self.assertNotIn("@everyone", sent)
        self.assertNotIn("@here", sent)
        self.assertEqual(sent, "dikkat @\u200beveryone @\u200bhere")

    def test_template_cap_applies_after_substitution(self):
        self.db.records[("999", "duyuru")] = _record(
            response_text="x" * 1990 + "{args}")
        self.assertTrue(self.try_hook(self.message("f.duyuru " + "y" * 100)))
        sent = self.channel.send.call_args[0][0]
        self.assertEqual(len(sent), 2000)

    def test_embed_option_sends_embed(self):
        self.db.records[("999", "duyuru")] = _record(use_embed=True, response_text="icerik @here")
        handled = self.try_hook(self.message("f.duyuru baska sey"))
        self.assertTrue(handled)
        _, kwargs = self.channel.send.call_args
        self.assertEqual(kwargs["embed"].description, "icerik @\u200bhere")

    def test_mention_prefix_invocation(self):
        self.db.records[("999", "duyuru")] = _record()
        self.assertTrue(self.try_hook(self.message("<@42> duyuru")))
        self.assertEqual(self.channel.send.await_count, 1)

    def test_builtin_wins_and_db_untouched(self):
        self.db.records[("999", "kick")] = _record(trigger_name="kick")
        handled = self.try_hook(self.message("f.kick"))
        self.assertFalse(handled)  # falls through to process_commands
        self.assertEqual(self.db.calls, [])
        self.channel.send.assert_not_awaited()

    def test_unknown_trigger_falls_through(self):
        handled = self.try_hook(self.message("f.bilinmeyen"))
        self.assertFalse(handled)
        self.assertEqual(self.db.calls, [("999", "bilinmeyen")])
        self.channel.send.assert_not_awaited()

    def test_no_prefix_and_dm_fall_through(self):
        self.assertFalse(self.try_hook(self.message("duyuru")))
        dm = SimpleNamespace(guild=None, author=self.author, channel=self.channel, content="f.duyuru")
        self.assertFalse(run(bot_main._try_custom_command(self.bot, dm)))

    def test_role_gate_denies_silently(self):
        self.db.records[("999", "duyuru")] = _record(required_role_id="501")
        handled = self.try_hook(self.message("f.duyuru"))
        self.assertTrue(handled)  # consumed, so no suggestion spam
        self.channel.send.assert_not_awaited()

    def test_role_holder_and_owner_pass(self):
        self.db.records[("999", "duyuru")] = _record(required_role_id="501")
        holder = SimpleNamespace(id=333, bot=False, roles=[FakeRole(501)])
        self.assertTrue(self.try_hook(self.message("f.duyuru", author=holder)))
        self.assertEqual(self.channel.send.await_count, 1)
        owner = SimpleNamespace(id=777, bot=False, roles=[])
        self.assertTrue(self.try_hook(self.message("f.duyuru", author=owner)))
        self.assertEqual(self.channel.send.await_count, 2)

    def test_member_cooldown_blocks_second(self):
        self.db.records[("999", "duyuru")] = _record(cooldown_seconds=60)
        self.assertTrue(self.try_hook(self.message("f.duyuru")))
        self.assertTrue(self.try_hook(self.message("f.duyuru")))
        self.assertEqual(self.channel.send.await_count, 1)  # second silently denied
        other = SimpleNamespace(id=444, bot=False, roles=[])
        self.assertTrue(self.try_hook(self.message("f.duyuru", author=other)))
        self.assertEqual(self.channel.send.await_count, 2)  # per-member scope

    def test_channel_cooldown_blocks_any_author(self):
        self.db.records[("999", "duyuru")] = _record(
            cooldown_seconds=60, cooldown_scope="channel")
        self.assertTrue(self.try_hook(self.message("f.duyuru")))
        other = SimpleNamespace(id=444, bot=False, roles=[])
        self.assertTrue(self.try_hook(self.message("f.duyuru", author=other)))
        self.assertEqual(self.channel.send.await_count, 1)

    def test_inert_without_real_accessor(self):
        bot = SimpleNamespace(db=MagicMock(), user=SimpleNamespace(id=42),
                              get_command=lambda name: None)
        self.assertFalse(run(bot_main._try_custom_command(bot, self.message("f.duyuru"))))

    def test_send_failure_logged_never_raises(self):
        self.db.records[("999", "duyuru")] = _record()
        resp = SimpleNamespace(status=403, reason="Forbidden", message="Forbidden", code=50013)
        self.channel.send = AsyncMock(side_effect=discord.Forbidden(resp, "Missing Access"))
        with self.assertLogs("main", level="WARNING"):
            handled = self.try_hook(self.message("f.duyuru"))
        self.assertTrue(handled)


# ---------------------------------------------------------------------------
# Management cog
# ---------------------------------------------------------------------------

class FakeDB:
    """Real coroutine accessors backed by a dict (the live-DB shape)."""

    def __init__(self):
        self.records = {}

    async def get_custom_command(self, guild_id, trigger_name):
        record = self.records.get((str(guild_id), str(trigger_name)))
        return dict(record) if record else None

    async def get_custom_commands(self, guild_id):
        return [dict(r) for (g, _), r in sorted(self.records.items()) if g == str(guild_id)]

    async def set_custom_command(self, guild_id, trigger_name, response_text,
                                 use_embed=False, cooldown_seconds=0,
                                 cooldown_scope="user", required_role_id=None,
                                 created_by=None):
        key = (str(guild_id), str(trigger_name))
        created = key not in self.records
        self.records[key] = {
            "trigger_name": str(trigger_name), "response_text": str(response_text),
            "use_embed": bool(use_embed), "cooldown_seconds": int(cooldown_seconds or 0),
            "cooldown_scope": str(cooldown_scope or "user"),
            "required_role_id": str(required_role_id) if required_role_id else None,
        }
        return created

    async def delete_custom_command(self, guild_id, trigger_name):
        key = (str(guild_id), str(trigger_name))
        if key in self.records:
            del self.records[key]
            return True
        return False


class FakeGuild:
    def __init__(self, gid=999):
        self.id = gid
        self._roles = {}

    def add_role(self, role):
        role.guild = self
        self._roles[role.id] = role
        return role

    def get_role(self, rid):
        return self._roles.get(int(rid))

    @property
    def roles(self):
        return list(self._roles.values())


def fake_ctx(guild, db, *, manage=True, builtins=None):
    ctx = SimpleNamespace()
    ctx.guild = guild
    ctx.author = SimpleNamespace(
        id=31337,
        guild_permissions=SimpleNamespace(manage_guild=manage),
    )
    ctx.bot = SimpleNamespace(
        db=db, get_command=lambda name: (builtins or {}).get(name))
    ctx.interaction = None
    ctx.send = AsyncMock()
    return ctx


def sent_text(ctx):
    args, kwargs = ctx.send.call_args
    if kwargs.get("embed") is not None:
        embed = kwargs["embed"]
        return (embed.title or "") + "\n" + (embed.description or "")
    return args[0] if args else ""


class CogWorld(unittest.TestCase):
    def setUp(self):
        self.guild = FakeGuild()
        self.everyone = self.guild.add_role(
            FakeRole(999, name="@everyone", is_default=True))
        self.dj = self.guild.add_role(FakeRole(501, name="DJ"))
        self.managed = self.guild.add_role(FakeRole(504, name="Botrol", managed=True))
        self.db = FakeDB()
        self.builtins = {"kick": object(), "help": object(), "ozelkomut": object()}
        self.bot = SimpleNamespace(
            db=self.db,
            get_command=lambda name: self.builtins.get(name),
        )
        self.cog = CustomCommands(self.bot)

    def ctx(self, **kw):
        return fake_ctx(self.guild, self.db, builtins=self.builtins, **kw)

    def ekle(self, ctx, trigger, rest=""):
        run(self.cog.ozelkomut_ekle.callback(self.cog, ctx, trigger, rest=rest))


class TestParseAddRest(unittest.TestCase):
    def test_plain_response(self):
        response, options, err = parse_add_rest("Kayitlar acik", "tr")
        self.assertIsNone(err)
        self.assertEqual(response, "Kayitlar acik")
        self.assertEqual(options["cooldown_seconds"], 0)

    def test_options(self):
        response, options, err = parse_add_rest(
            "Duyuru metni | embed=evet | cooldown=60 | scope=kanal | role=<@&501>", "tr")
        self.assertIsNone(err)
        self.assertEqual(response, "Duyuru metni")
        self.assertTrue(options["use_embed"])
        self.assertEqual(options["cooldown_seconds"], 60)
        self.assertEqual(options["cooldown_scope"], "channel")
        self.assertEqual(options["role"], "<@&501>")

    def test_bad_options(self):
        self.assertEqual(parse_add_rest("m | bil=1", "tr")[2], "customcommands.option_invalid")
        self.assertEqual(parse_add_rest("m | embed=belki", "tr")[2], "customcommands.embed_invalid")
        self.assertEqual(parse_add_rest("m | cooldown=-5", "tr")[2], "customcommands.cooldown_invalid")
        self.assertEqual(parse_add_rest("m | cooldown=999999", "tr")[2], "customcommands.cooldown_invalid")
        self.assertEqual(parse_add_rest("m | scope=her-yer", "tr")[2], "customcommands.scope_invalid")


class TestManagementCommands(CogWorld):
    def test_add_and_list(self):
        ctx = self.ctx()
        self.ekle(ctx, "!Duyuru", "Kayitlar acik | embed=evet | cooldown=60 | scope=user | role=<@&501>")
        record = self.db.records[("999", "duyuru")]
        self.assertEqual(record["response_text"], "Kayitlar acik")
        self.assertTrue(record["use_embed"])
        self.assertEqual(record["cooldown_seconds"], 60)
        self.assertEqual(record["required_role_id"], "501")
        run(self.cog.ozelkomut_group.callback(self.cog, ctx))
        self.assertIn("duyuru", sent_text(ctx))

    def test_add_overwrites_and_reports(self):
        ctx = self.ctx()
        self.ekle(ctx, "duyuru", "ilk")
        self.ekle(ctx, "duyuru", "ikinci")
        self.assertEqual(len(self.db.records), 1)
        self.assertEqual(self.db.records[("999", "duyuru")]["response_text"], "ikinci")

    def test_builtin_collision_rejected(self):
        ctx = self.ctx()
        self.ekle(ctx, "kick", "metin")
        self.assertEqual(self.db.records, {})
        self.assertIn("kick", sent_text(ctx))
        self.ekle(ctx, "help", "metin")  # alias/help resolution also collides
        self.assertEqual(self.db.records, {})

    def test_validation_rejections(self):
        ctx = self.ctx()
        self.ekle(ctx, "iki kelime", "metin")
        self.ekle(ctx, "ozelkomut", "metin")
        self.ekle(ctx, "duyuru", "")
        self.ekle(ctx, "duyuru", "x" * 2001)
        self.ekle(ctx, "duyuru", "metin | cooldown=abc")
        self.assertEqual(self.db.records, {})

    def test_role_rejections(self):
        ctx = self.ctx()
        self.ekle(ctx, "duyuru", "metin | role=@everyone")
        self.ekle(ctx, "duyuru", "metin | role=<@&504>")  # managed
        self.ekle(ctx, "duyuru", "metin | role=OlmayanRol")
        other = FakeGuild(888)
        foreign = other.add_role(FakeRole(601, name="Yabanci"))
        self.ekle(ctx, "duyuru", f"metin | role=<@&{foreign.id}>")
        self.assertEqual(self.db.records, {})

    def test_delete_and_not_found(self):
        ctx = self.ctx()
        self.ekle(ctx, "duyuru", "metin")
        run(self.cog.ozelkomut_sil.callback(self.cog, ctx, "duyuru"))
        self.assertEqual(self.db.records, {})
        run(self.cog.ozelkomut_sil.callback(self.cog, ctx, "duyuru"))
        self.assertIn("duyuru", sent_text(ctx))  # not-found reply, no raise

    def test_permission_gate_all_paths(self):
        ctx = self.ctx(manage=False)
        self.ekle(ctx, "duyuru", "metin")
        run(self.cog.ozelkomut_sil.callback(self.cog, ctx, "duyuru"))
        run(self.cog.ozelkomut_liste.callback(self.cog, ctx))
        run(self.cog.ozelkomut_group.callback(self.cog, ctx))
        self.assertEqual(self.db.records, {})
        self.assertEqual(ctx.send.await_count, 4)  # every path answered with the denial

    def test_guild_only(self):
        ctx = self.ctx()
        ctx.guild = None
        self.ekle(ctx, "duyuru", "metin")
        self.assertEqual(self.db.records, {})


# ---------------------------------------------------------------------------
# Panel API helpers + locales
# ---------------------------------------------------------------------------

class TestPanelApiAndLocales(unittest.TestCase):
    def test_builtin_names_snapshot(self):
        import web.api.main as api_main

        names = api_main._builtin_command_names()
        self.assertIn("kick", names)
        self.assertIn("help", names)

    def test_locale_parity_and_order(self):
        import re as _re

        data = {}
        for loc in ("en", "tr", "de", "fr"):
            raw = json.loads((PROJECT_ROOT + f"/locales/{loc}.json") and
                             open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8").read())
            data[loc] = raw
            self.assertEqual(list(raw), sorted(raw), loc)
            self.assertEqual(list(raw["cmd"]), sorted(raw["cmd"]), loc)
            self.assertEqual(list(raw["customcommands"]), sorted(raw["customcommands"]), loc)
        en_block = data["en"]["customcommands"]
        self.assertEqual(len(en_block), 30)
        en_placeholders = {k: sorted(_re.findall(r"\{(\w+)\}", v)) for k, v in en_block.items()}
        for loc in ("tr", "de", "fr"):
            self.assertEqual(set(data[loc]["customcommands"]), set(en_block), loc)
            for key, value in data[loc]["customcommands"].items():
                self.assertEqual(sorted(_re.findall(r"\{(\w+)\}", value)),
                                 en_placeholders[key], f"{loc}:{key}")
            for name in ("ozelkomut", "ozelkomut-ekle", "ozelkomut-liste", "ozelkomut-sil"):
                self.assertIn(name, data[loc]["cmd"], f"{loc}:{name}")

    def test_ozelkomut_help_mentions_variables_all_locales(self):
        for loc in ("en", "tr", "de", "fr", "es"):
            raw = json.loads(open(os.path.join(
                PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8").read())
            help_text = raw["cmd"]["ozelkomut"]["help"]
            for token in ("{user}", "{username}", "{server}", "{channel}", "{args}"):
                self.assertIn(token, help_text, f"{loc}:{token}")

    def test_every_cog_key_exists_in_en(self):
        import re as _re

        src = open(os.path.join(PROJECT_ROOT, "Commands", "ozelkomut.py"), encoding="utf-8").read()
        keys = set(_re.findall(r'"(customcommands\.[\w.]+)"', src))
        # dynamic keys built with f-strings:
        keys |= {
            "customcommands.trigger_empty", "customcommands.trigger_too_long",
            "customcommands.trigger_bad_chars", "customcommands.trigger_reserved",
            "customcommands.response_empty", "customcommands.response_too_long",
            "customcommands.trigger_invalid",
        }
        en = json.loads(open(os.path.join(PROJECT_ROOT, "locales", "en.json"), encoding="utf-8").read())
        flat = en["customcommands"]
        for dotted in sorted(keys):
            leaf = dotted.split(".", 1)[1]
            self.assertIn(leaf, flat, dotted)


if __name__ == "__main__":
    unittest.main()
