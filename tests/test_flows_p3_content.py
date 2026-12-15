"""FLOW-P3 slice 3A pin tests: message_created content triggers.

Covers design §4: closed literal matchers (exact/prefix/contains/word,
case-sensitive, no regex), guild-only + DM ignored, command-prefix
content skip (D2), kill-switch default OFF, content matched in memory
only and never persisted in audit rows (§4.4), content never a template
value (§4.5), 5s content rate floor (§4.3), and add_reaction firing
live via the Events/messages.py emission (persona2 known issue).
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, build_event, parse_add_rest  # noqa: E402
from Events.messages import Messages  # noqa: E402
from core import flows as fc  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"
MESSAGE_ID = "900000000000000030"
BOT_ID = "900000000000000099"
SECRET = "s3cr3t-ayan-marker-7f3a"


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "manage_nicknames": False, "add_reactions": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True,
        "owner_is_guild_owner": False,
        "owner_top_position": 10,
        "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles", "moderate_members", "manage_nicknames"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members", "manage_nicknames",
                            "add_reactions", "send_messages", "view_channel"},
        "target_role_position": 5,
        "target_role_permissions": set(),
        "target_is_guild_owner": False,
        "target_member_present": True,
        "target_member_id": ACTOR_ID,
        "target_is_bot": False,
        "target_top_position": 3,
        "panic_locked": False,
        "reward_daily_total": 0,
        "reward_weekly_total": 0,
        "reward_guild_daily_total": 0,
        "reward_already_paid": False,
    }
    ctx.update(overrides)
    return ctx


def make_event(content="hello world", **overrides):
    event = {
        "type": "message_created", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "message_id": MESSAGE_ID,
        "level": 0, "old_level": 0,
        "trace_id": "trace-p3", "depth": 0, "origin": "user",
        "_content_match_view": content,
        "is_command_invocation": False,
        "values": {
            "user_id": ACTOR_ID, "user_name": "Actor",
            "server_name": "Server", "channel_id": CHANNEL_ID,
            "channel_name": "general",
        },
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-p3", "name": "P3 rule", "event_type": "message_created",
        "guild_id": GUILD_ID,
        "conditions": [{"kind": "content_contains", "literal": "hello"}],
        "actions": [{"kind": "send_message", "template": "help is coming",
                     "channel_id": None}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: ceiling_ctx())
    kwargs.setdefault("limiter", fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)
    kwargs.setdefault("content_feature_off", False)
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


# ---------------------------------------------------------------------------
# Match semantics (each kind, case policy, no regex)
# ---------------------------------------------------------------------------

class TestContentMatchSemantics(unittest.TestCase):
    def test_exact_strips_and_is_case_sensitive(self):
        self.assertTrue(fc.content_match("content_exact", "hello", "  hello  "))
        self.assertFalse(fc.content_match("content_exact", "hello", "hello!"))
        self.assertFalse(fc.content_match("content_exact", "Hello", "hello"))
        self.assertFalse(fc.content_match("content_exact", "hello", "HELLO"))

    def test_prefix(self):
        self.assertTrue(fc.content_match("content_prefix", "!sos", "!sos now"))
        self.assertTrue(fc.content_match("content_prefix", "!sos", "  !sos"))
        self.assertFalse(fc.content_match("content_prefix", "!sos", "say !sos"))
        self.assertFalse(fc.content_match("content_prefix", "!SOS", "!sos"))

    def test_contains(self):
        self.assertTrue(fc.content_match("content_contains", "ell", "hello"))
        self.assertFalse(fc.content_match("content_contains", "Ell", "hello"))
        self.assertFalse(fc.content_match("content_contains", "bye", "hello"))

    def test_word_boundaries(self):
        self.assertTrue(fc.content_match("content_word", "sos", "send sos now"))
        self.assertTrue(fc.content_match("content_word", "sos", "sos!"))
        self.assertTrue(fc.content_match("content_word", "sos", "(sos)"))
        self.assertFalse(fc.content_match("content_word", "sos", "sosos"))
        self.assertFalse(fc.content_match("content_word", "sos", "assetsos"))
        self.assertFalse(fc.content_match("content_word", "sos", "sos_2"))

    def test_literal_is_never_a_pattern(self):
        # Regex metacharacters in the literal match literally only.
        self.assertTrue(fc.content_match("content_contains", "a.*b", "xx a.*b yy"))
        self.assertFalse(fc.content_match("content_contains", "a.*b", "axxb"))
        self.assertFalse(fc.content_match("content_exact", "a+b", "aaab"))

    def test_examined_content_capped_and_garbage_never_raises(self):
        long_tail = "x" * 2100 + "needle"
        self.assertFalse(fc.content_match("content_contains", "needle", long_tail))
        self.assertTrue(fc.content_match("content_contains", "needle",
                                         "needle" + "x" * 2100))
        for bad in (None, 123, b"hello", object()):
            self.assertFalse(fc.content_match("content_contains", "hello", bad))
            self.assertFalse(fc.content_match("content_contains", bad, "hello"))
        self.assertFalse(fc.content_match("content_regex", ".*", "anything"))
        self.assertFalse(fc.content_match("content_contains", "x" * 129, "x" * 129))

    def test_condition_matches_requires_guild_view_and_non_command(self):
        cond = {"kind": "content_contains", "literal": "hello"}
        self.assertTrue(fc.condition_matches(cond, make_event()))
        # No ephemeral view -> no match (hops / non-message events).
        ev = make_event()
        del ev["_content_match_view"]
        self.assertFalse(fc.condition_matches(cond, ev))
        # DM-shaped event (no guild) -> no match.
        self.assertFalse(fc.condition_matches(cond, make_event(guild_id=None)))
        self.assertFalse(fc.condition_matches(
            cond, make_event(type="level_up")))
        # Command-prefixed messages skip content matching (D2).
        self.assertFalse(fc.condition_matches(
            cond, make_event(is_command_invocation=True)))


class TestContentValidation(unittest.TestCase):
    def _validate(self, conditions, event_type="message_created"):
        return fc.validate_rule({
            "event_type": event_type,
            "conditions": conditions,
            "actions": [{"kind": "send_message", "template": "hi"}],
        })

    def test_each_kind_validates(self):
        for kind in ("content_exact", "content_prefix", "content_contains",
                     "content_word"):
            ok, reason, norm = self._validate([{"kind": kind, "literal": "!sos"}])
            self.assertTrue(ok, (kind, reason))
            self.assertEqual(norm["conditions"][0]["literal"], "!sos")

    def test_literal_bounds_and_shape(self):
        for bad in ("", "   ", " hello", "hello ", "a\nb", "a\tb", "x" * 129):
            ok, reason, _ = self._validate(
                [{"kind": "content_exact", "literal": bad}])
            self.assertFalse(ok, repr(bad))
            self.assertEqual(reason, "bad_condition")
        ok, _, _ = self._validate([{"kind": "content_exact", "literal": 42}])
        self.assertFalse(ok)

    def test_regex_kind_rejected(self):
        ok, reason, _ = self._validate([{"kind": "content_regex", "literal": ".*"}])
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")

    def test_content_condition_only_on_message_created(self):
        ok, reason, _ = self._validate(
            [{"kind": "content_contains", "literal": "hi"}],
            event_type="level_up")
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")

    def test_parser_content_segments(self):
        data, err = parse_add_rest(
            "SOS | on=message_created | content_word=help me | "
            "action=add_reaction emoji=👍", guild_id=GUILD_ID)
        self.assertEqual(err, "")
        self.assertEqual(data["conditions"],
                         [{"kind": "content_word", "literal": "help me"}])
        ok, reason, _ = fc.validate_rule(data)
        self.assertTrue(ok, reason)
        data, err = parse_add_rest(
            "X | on=message_created | content_exact= | action=send_message text=hi",
            guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "bad_literal")


# ---------------------------------------------------------------------------
# Dispatcher: no-match silent, kill-switch, rate floor, injection posture
# ---------------------------------------------------------------------------

class TestContentDispatch(unittest.TestCase):
    def test_no_match_is_silent(self):
        decisions = decide(make_event("nothing here"), [make_rule()])
        self.assertEqual(decisions, [])

    def test_match_executes(self):
        decisions = decide(make_event("say hello there"), [make_rule()])
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_kill_switch_off_denies_feature_off(self):
        decisions = decide(make_event("hello"), [make_rule()],
                           content_feature_off=True)
        self.assertEqual(len(decisions), 1)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "feature_off"))

    def test_kill_switch_default_off_from_env(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(fc.content_triggers_enabled())
        with patch.dict(os.environ, {"FLOW_CONTENT_TRIGGERS_ENABLED": "1"}):
            self.assertTrue(fc.content_triggers_enabled())
        # Dispatcher derives the gate from env when not told otherwise.
        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}, clear=True):
            decisions, _ = fc.dispatch_decisions(
                make_event("hello"), [make_rule()],
                ctx_for=lambda r, a, e: ceiling_ctx(),
                limiter=fc.FlowLimiter(), panic_locked=False)
        self.assertEqual(decisions[0]["reason"], "feature_off")

    def test_content_rate_floor_despite_zero_cooldown(self):
        limiter = fc.FlowLimiter()
        rule = make_rule(cooldown_seconds=0)
        first = decide(make_event("hello a", trace_id="t1"), [rule],
                       limiter=limiter)
        second = decide(make_event("hello b", trace_id="t2"), [rule],
                        limiter=limiter)
        self.assertEqual(first[0]["outcome"], "executed")
        self.assertEqual(second[0]["outcome"], "denied_rate")

    def test_matched_content_never_rendered_as_value(self):
        # §4.5: no {content} var; message text is not a template value.
        self.assertNotIn("content", fc.TEMPLATE_VARS)
        rule = make_rule(
            conditions=[{"kind": "content_contains", "literal": "{user}"}],
            actions=[{"kind": "send_message", "template": "help is coming",
                      "channel_id": None}])
        decisions = decide(make_event("{user} please"), [rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        rendered = decisions[0]["rendered"]
        self.assertEqual(rendered, "help is coming")
        self.assertNotIn("{user}", rendered or "")


# ---------------------------------------------------------------------------
# Cog / FakeDB harness + Events/messages.py live emission
# ---------------------------------------------------------------------------

class FakeDB:
    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        row = self.rules.get(str(rule_id))
        return dict(row) if row else None

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_executions_today(self, guild_id):
        return 0

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return 0

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)


class FakeMessage:
    def __init__(self, content="hello", guild=None, author=None, channel=None):
        self.id = int(MESSAGE_ID)
        self.content = content
        self.guild = guild
        self.author = author
        self.channel = channel
        self.add_reaction = AsyncMock()


class FakeChannel:
    def __init__(self):
        self.id = int(CHANNEL_ID)
        self.name = "general"
        self.send = AsyncMock()
        self.fetch_message = AsyncMock()

    def permissions_for(self, member):
        return perms(send_messages=True, view_channel=True, add_reactions=True)


def fake_actor():
    return SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", name="actor",
        roles=[], top_role=SimpleNamespace(position=3),
        add_roles=AsyncMock(), remove_roles=AsyncMock(),
        timeout=AsyncMock(), edit=AsyncMock())


class FakeGuild:
    def __init__(self):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5, permissions=perms())
        self._channel = FakeChannel()
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), top_role=SimpleNamespace(position=10),
            roles=[self._role], guild_permissions=perms(
                manage_guild=True, manage_roles=True, moderate_members=True,
                manage_nicknames=True))
        self._actor = fake_actor()
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(
                manage_roles=True, moderate_members=True, manage_nicknames=True,
                add_reactions=True, send_messages=True, view_channel=True))

    def get_member(self, member_id):
        if str(member_id) == OWNER_ID:
            return self._owner
        if str(member_id) == ACTOR_ID:
            return self._actor
        return None

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


class TestContentLiveEmission(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {
            "FLOW_ENABLED": "1", "FLOW_CONTENT_TRIGGERS_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _setup(self, rules):
        guild = FakeGuild()
        db = FakeDB(rules)
        holder = {}

        def get_cog(name):
            return holder.get("flows") if name == "Flows" else None

        bot = SimpleNamespace(
            db=db, user=SimpleNamespace(id=int(BOT_ID)), get_cog=get_cog)
        flows_cog = Flows(bot)
        holder["flows"] = flows_cog
        return guild, db, bot, flows_cog, Messages(bot)

    def _emit(self, messages_cog, message):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                await messages_cog.on_message(message)
        return run(_run())

    def _message(self, guild, content, *, bot_author=False):
        author = fake_actor()
        if bot_author:
            author.bot = True
        return FakeMessage(content=content, guild=guild, author=author,
                           channel=guild._channel)

    def test_add_reaction_live_fires_via_message_event(self):
        # Persona2 known issue fixed: a real message-carrying event now
        # drives add_reaction end-to-end (listener -> emit -> cog).
        rule = make_rule(
            conditions=[{"kind": "content_contains", "literal": "hello"}],
            actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, _cog, messages_cog = self._setup([rule])
        msg = self._message(guild, "hello there")
        self._emit(messages_cog, msg)
        msg.add_reaction.assert_awaited_once_with("👍")
        self.assertEqual(len(db.audit), 1)
        self.assertEqual(db.audit[0]["action_kind"], "add_reaction")
        self.assertEqual(db.audit[0]["outcome"], "executed")
        self.assertEqual(db.audit[0]["trigger_type"], "message_created")

    def test_no_match_is_silent_live(self):
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, _cog, messages_cog = self._setup([rule])
        msg = self._message(guild, "nothing matching here")
        self._emit(messages_cog, msg)
        msg.add_reaction.assert_not_awaited()
        self.assertEqual(db.audit, [])

    def test_dm_ignored_live(self):
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, _cog, messages_cog = self._setup([rule])
        msg = self._message(guild, "hello", )
        msg.guild = None
        self._emit(messages_cog, msg)
        msg.add_reaction.assert_not_awaited()
        self.assertEqual(db.audit, [])

    def test_bot_author_ignored_live(self):
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, _cog, messages_cog = self._setup([rule])
        msg = self._message(guild, "hello", bot_author=True)
        self._emit(messages_cog, msg)
        msg.add_reaction.assert_not_awaited()
        self.assertEqual(db.audit, [])

    def test_kill_switch_off_no_emission_live(self):
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, _cog, messages_cog = self._setup([rule])
        msg = self._message(guild, "hello")
        with patch.dict(os.environ, {"FLOW_CONTENT_TRIGGERS_ENABLED": "0"}):
            self._emit(messages_cog, msg)
        msg.add_reaction.assert_not_awaited()
        self.assertEqual(db.audit, [])

    def test_command_prefix_skips_content_but_not_reaction_rules(self):
        # D2 ordering (§4.1): a bot-command message must not satisfy a
        # content condition, while a non-content message_created rule
        # still fires (flows never consume messages; process_commands
        # is untouched by this listener).
        content_rule = make_rule(
            id="rule-content",
            conditions=[{"kind": "content_contains", "literal": "ping"}],
            actions=[{"kind": "add_reaction", "emoji": "👍"}])
        plain_rule = make_rule(
            id="rule-plain", conditions=[],
            actions=[{"kind": "add_reaction", "emoji": "🎉"}])
        guild, db, _bot, _cog, messages_cog = self._setup(
            [content_rule, plain_rule])
        msg = self._message(guild, "f.ping hello")
        self._emit(messages_cog, msg)
        # Only the non-content rule reacted (🎉), not the content rule.
        msg.add_reaction.assert_awaited_once_with("🎉")
        self.assertEqual([r["rule_id"] for r in db.audit], ["rule-plain"])

        # The same literal in ordinary chatter fires the content rule.
        guild2, db2, _b2, _c2, mc2 = self._setup([content_rule])
        msg2 = self._message(guild2, "please ping me")
        self._emit(mc2, msg2)
        msg2.add_reaction.assert_awaited_once_with("👍")
        self.assertEqual(db2.audit[0]["rule_id"], "rule-content")

    def test_content_never_persisted_in_audit_rows(self):
        rule = make_rule(
            conditions=[{"kind": "content_contains", "literal": SECRET}],
            actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, _cog, messages_cog = self._setup([rule])
        msg = self._message(guild, f"hey {SECRET} !")
        self._emit(messages_cog, msg)
        msg.add_reaction.assert_awaited_once_with("👍")
        self.assertEqual(len(db.audit), 1)
        self.assertNotIn(SECRET, repr(db.audit))
        for value in db.audit[0].values():
            self.assertNotIn(SECRET, str(value))

    def test_builder_view_is_ephemeral_and_not_a_value(self):
        guild = FakeGuild()
        msg = self._message(guild, f"hey {SECRET}")
        event = build_event("message_created", guild, guild._actor,
                            guild._channel, message=msg)
        self.assertEqual(event["_content_match_view"], f"hey {SECRET}")
        self.assertNotIn("content", event["values"])
        self.assertNotIn(SECRET, repr(event["values"]))

    def test_handle_event_drops_ephemeral_view(self):
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, cog, _mc = self._setup([rule])
        event = make_event(f"hello {SECRET}")
        msg = self._message(guild, f"hello {SECRET}")

        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(
                    event, guild, guild._actor, guild._channel,
                    rules=[rule], message=msg)
        decisions = run(_run())
        self.assertEqual(decisions[0]["outcome"], "executed")
        self.assertNotIn("_content_match_view", event)
        self.assertNotIn(SECRET, repr(db.audit))

    def test_kill_switch_off_denies_via_cog_with_audit(self):
        # Direct handle_event while the feature env is off: the content
        # rule denies feature_off (audited), it does not silently fire.
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        guild, db, _bot, cog, _mc = self._setup([rule])
        event = make_event("hello")
        msg = self._message(guild, "hello")
        with patch.dict(os.environ, {"FLOW_CONTENT_TRIGGERS_ENABLED": "0"}):
            async def _run():
                with patch("core.anti_nuke.is_guild_locked",
                           new=AsyncMock(return_value=False)):
                    return await cog.handle_event(
                        event, guild, guild._actor, guild._channel,
                        rules=[rule], message=msg)
            decisions = run(_run())
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "feature_off"))
        msg.add_reaction.assert_not_awaited()
        self.assertEqual(db.audit[0]["reason_code"], "feature_off")


if __name__ == "__main__":
    unittest.main()
