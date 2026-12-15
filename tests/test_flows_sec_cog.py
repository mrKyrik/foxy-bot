"""FIX-SEC-COG regression pins (FLOW-SECURITY-REVIEW M-2/M-9/M-10/M-11/M-13).

Each test is named after its finding ID. Sandbox only: FakeDB-style
in-memory fakes, no live Discord.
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

from Commands.flows import Flows, _FLOW_IN_FLIGHT, _breaker_key, build_event  # noqa: E402
from core import flows as fc  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def make_event(**overrides):
    event = {
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-m13", "depth": 0, "origin": "user",
        "values": {
            "user_id": ACTOR_ID, "user_name": "Actor",
            "server_name": "Server", "channel_id": CHANNEL_ID,
            "channel_name": "general", "level": 15,
        },
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-1", "name": "Level 15 reward", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    if not rule.get("version"):
        rule["version"] = fc.rule_version(rule)
    return rule


class FakeChannel:
    def __init__(self, channel_id=CHANNEL_ID):
        self.id = int(channel_id)
        self.name = "general"
        self.send = AsyncMock()


class FakeGuild:
    def __init__(self):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5,
                                     permissions=perms())
        self._channel = FakeChannel()
        self._channel.permissions_for = lambda member: perms(
            send_messages=True, view_channel=True)
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), top_role=SimpleNamespace(position=10),
            roles=[self._role],
            guild_permissions=perms(manage_guild=True, manage_roles=True,
                                    moderate_members=True))
        ap = self._owner
        ap.send = AsyncMock()
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, moderate_members=True,
                                    send_messages=True, view_channel=True))
        self._actor = SimpleNamespace(
            id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
            top_role=SimpleNamespace(position=1))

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


def fake_actor(**overrides):
    actor = SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
        top_role=SimpleNamespace(position=3),
        add_roles=AsyncMock(), remove_roles=AsyncMock(), timeout=AsyncMock())
    for key, value in overrides.items():
        setattr(actor, key, value)
    return actor


class FakeDB:
    """In-memory flow DB with switchable transient read failures."""

    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []
        self.fail_stamp_reads = 0
        self.fail_breaker_reads = 0
        self.stamp_reads = 0
        self.breaker_reads = 0
        self.stamps = {}
        self.breaker_states = {}
        self.fail_updates = 0

    async def fetchone(self, sql, *params):
        return None

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        row = self.rules.get(str(rule_id))
        return dict(row) if row else None

    async def get_flow_actor_stamps(self, guild_id, actor_id):
        self.stamp_reads += 1
        if self.fail_stamp_reads > 0:
            self.fail_stamp_reads -= 1
            raise RuntimeError("transient DB failure")
        return dict(self.stamps)

    async def get_flow_breaker_states(self, guild_id):
        self.breaker_reads += 1
        if self.fail_breaker_reads > 0:
            self.fail_breaker_reads -= 1
            raise RuntimeError("transient DB failure")
        return dict(self.breaker_states)

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_executions_today(self, guild_id):
        return 0

    async def update_flow_rule(self, guild_id, rule_id, record):
        if self.fail_updates > 0:
            self.fail_updates -= 1
            raise RuntimeError("transient DB failure")
        self.rules[str(rule_id)] = dict(record)


class TestM13SeedGuard(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def test_m13_transient_seed_failure_retried_on_next_event(self):
        # First read fails transiently; the keys must NOT be marked
        # seeded/loaded, so the second event re-reads and restores.
        rule = make_rule()
        db = FakeDB([rule])
        db.fail_stamp_reads = 1
        db.fail_breaker_reads = 1
        db.stamps = {"rule-1": 12345.0}
        db.breaker_states = {"rule-1": {
            "denial_stamps": [1.0, 2.0], "error_streak": 3,
            "target_streak": 1}}
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()

        async def _seed_twice():
            await cog._seed_guard_state(guild, make_event(), [rule])
            # Transient failure consumed; nothing marked yet.
            self.assertEqual(cog._actor_seeded, set())
            self.assertEqual(cog._breaker_loaded, set())
            await cog._seed_guard_state(guild, make_event(), [rule])

        run(_seed_twice())
        # Second event re-read both stores and restored the state.
        self.assertEqual(db.stamp_reads, 2)
        self.assertEqual(db.breaker_reads, 2)
        self.assertIn((GUILD_ID, ACTOR_ID), cog._actor_seeded)
        self.assertIn((GUILD_ID, "rule-1"), cog._breaker_loaded)
        self.assertEqual(cog.limiter.actor_stamp(guild.id, "rule-1", ACTOR_ID),
                         12345.0)
        snap = cog.breakers.snapshot(_breaker_key(GUILD_ID, "rule-1"))
        self.assertEqual(snap["error_streak"], 3)
        self.assertEqual(snap["target_streak"], 1)

    def test_m13_successful_seed_reads_once_per_process(self):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()

        async def _seed_thrice():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                for i in range(3):
                    await cog.handle_event(make_event(trace_id=f"m13-c{i}"),
                                           guild, actor, rules=[rule])

        run(_seed_thrice())
        self.assertEqual(db.stamp_reads, 1)
        self.assertEqual(db.breaker_reads, 1)


class TestM11OriginTagging(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def test_m11_bot_initiated_event_on_user_member_is_flow_origin(self):
        guild = FakeGuild()
        user = SimpleNamespace(id=int(ACTOR_ID), bot=False,
                               display_name="Actor", roles=[])
        event = build_event("level_up", guild, user, bot_initiated=True)
        self.assertEqual(event["origin"], "flow")
        self.assertTrue(event["bot_initiated"])
        # Dispatcher layer-1 suppression now catches it end to end.
        rule = make_rule()
        cog = Flows(SimpleNamespace(db=FakeDB([rule])))
        decisions = run(cog.handle_event(event, guild, fake_actor(),
                                         rules=[rule]))
        self.assertEqual(decisions[0]["outcome"], "suppressed_bot_origin")

    def test_m11_plain_bot_member_stays_bot_origin_and_user_stays_user(self):
        guild = FakeGuild()
        bot_member = SimpleNamespace(id=int(ACTOR_ID), bot=True,
                                     display_name="Bot", roles=[])
        user_member = SimpleNamespace(id=int(ACTOR_ID), bot=False,
                                      display_name="Actor", roles=[])
        self.assertEqual(build_event("level_up", guild, bot_member)["origin"],
                         "bot")
        self.assertEqual(build_event("level_up", guild, user_member)["origin"],
                         "user")

    def test_m11_suppression_counter_and_sampled_audit(self):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()

        async def _fire_bot_events():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                for i in range(3):
                    await cog.handle_event(
                        make_event(trace_id=f"m11-{i}", origin="bot",
                                   actor_is_bot=True),
                        guild, actor, rules=[rule])
                # In-flight drop: nested emission inside a dispatch.
                async def _nested():
                    return await cog.handle_event(
                        make_event(trace_id="m11-nested"), guild, actor,
                        rules=[rule])
                token_ctx = cog._guild_lock(guild.id)
                async with token_ctx:
                    # Use the import-time _FLOW_IN_FLIGHT above (the one
                    # the Flows class under test reads), NOT a runtime
                    # `from Commands.flows import ...`: load_extension
                    # re-execs the module and swaps sys.modules, giving
                    # a fresh ContextVar that handle_event never sees.
                    tok = _FLOW_IN_FLIGHT.set(True)
                    try:
                        await _nested()
                    finally:
                        _FLOW_IN_FLIGHT.reset(tok)

        run(_fire_bot_events())
        # 3 dispatch suppressions + 1 in-flight drop, all counted.
        self.assertEqual(cog.suppressed_bot_origin_counts[GUILD_ID], 4)
        self.assertEqual(cog.suppressed_bot_origin_last[GUILD_ID],
                         "flow_in_flight")
        # Audit: one row per dispatch suppression (decision path) +
        # the sampled first in-flight row.
        suppressed_rows = [a for a in db.audit
                           if a.get("outcome") == "suppressed_bot_origin"]
        self.assertEqual(len(suppressed_rows), 4)
        self.assertEqual(
            sum(1 for a in suppressed_rows
                if a.get("reason_code") == "flow_in_flight"), 1)
        # Suppression itself is kept: no Discord action fired.
        actor.add_roles.assert_not_awaited()


class TestM9SuspendPersistence(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _notice_texts(self, guild):
        texts = []
        for call in guild._owner.send.await_args_list:
            texts.append(str(call.kwargs.get("content") or
                             (call.args[0] if call.args else "")))
        return texts

    def test_m9_persist_failure_held_in_memory_surfaced_and_retried(self):
        rule = make_rule()
        db = FakeDB([rule])
        db.fail_updates = 1
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()

        async def _scenario():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                persisted = await cog._suspend_rule(guild, dict(rule), "ceiling")
                self.assertFalse(persisted)
                # DB still says enabled — but memory now holds the rule.
                self.assertEqual(db.rules["rule-1"]["state"], "enabled")
                self.assertIn((GUILD_ID, "rule-1"), cog._memory_suspended)
                # Next event retries the write (fails again), and the
                # rule is withheld from dispatch either way.
                db.fail_updates = 1
                decisions = await cog.handle_event(
                    make_event(trace_id="m9-a"), guild, actor)
                self.assertEqual(decisions, [])
                self.assertIn((GUILD_ID, "rule-1"), cog._memory_suspended)
                # DB recovers: the retry lands, memory clears, and the
                # rule stays out of this event (now suspended in DB).
                decisions = await cog.handle_event(
                    make_event(trace_id="m9-b"), guild, actor)
                self.assertEqual(decisions, [])
                self.assertEqual(db.rules["rule-1"]["state"], "suspended")
                self.assertNotIn((GUILD_ID, "rule-1"), cog._memory_suspended)

        run(_scenario())
        actor.add_roles.assert_not_awaited()
        texts = self._notice_texts(guild)
        self.assertTrue(any("suspend_persist_failed:ceiling" in t
                            for t in texts), texts)
        self.assertTrue(any("ceiling" in t for t in texts), texts)

    def test_m9_successful_suspend_persists_fresh_merge_and_clears(self):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        # A concurrent admin rename landed in the DB after dispatch
        # loaded its copy; the suspend merge must preserve it.
        db.rules["rule-1"]["name"] = "Renamed by admin"
        persisted = run(cog._suspend_rule(guild, dict(rule), "breaker_denials"))
        self.assertTrue(persisted)
        self.assertEqual(db.rules["rule-1"]["state"], "suspended")
        self.assertEqual(db.rules["rule-1"]["name"], "Renamed by admin")
        self.assertEqual(cog._memory_suspended, set())

    def test_m9_ceiling_suspension_posts_notice(self):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        persisted = run(cog._suspend_rule(guild, dict(rule), "ceiling"))
        self.assertTrue(persisted)
        texts = self._notice_texts(guild)
        self.assertTrue(any("ceiling" in t for t in texts), texts)


class TestM2ExecutorBinding(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _handle_with_midflight_mutation(self, mutate):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()

        async def _stamp_hook(*args, **kwargs):
            mutate(db)

        cog._persist_fired_stamps = AsyncMock(side_effect=_stamp_hook)

        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                await cog.handle_event(make_event(), guild, actor,
                                       rules=[rule])

        run(_run())
        return db, actor

    def test_m2_disable_mid_queue_blocks_execution(self):
        def _disable(db):
            db.rules["rule-1"]["state"] = "disabled"

        db, actor = self._handle_with_midflight_mutation(_disable)
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "rule_not_enabled")

    def test_m2_edit_mid_queue_stale_decision_refused(self):
        def _edit(db):
            db.rules["rule-1"]["actions"] = [
                {"kind": "grant_role", "role_id": "900000000000000099"}]

        db, actor = self._handle_with_midflight_mutation(_edit)
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "stale_decision")

    def test_m2_delete_mid_queue_rule_unavailable(self):
        def _delete(db):
            del db.rules["rule-1"]

        db, actor = self._handle_with_midflight_mutation(_delete)
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "rule_unavailable")

    def test_m2_unchanged_rule_executes_control(self):
        db, actor = self._handle_with_midflight_mutation(lambda db: None)
        actor.add_roles.assert_awaited_once()
        self.assertEqual(db.audit[-1]["outcome"], "executed")

    def test_m2_mutating_command_takes_guild_lock(self):
        # The disable wrapper must hold the guild lock while its
        # mutation runs: a dispatch already holding the lock delays
        # the command until release (no interleave with execution).
        rule = make_rule(name="L15 reward")
        db = FakeDB([rule])

        async def delete_flow_rule(guild_id, rule_id):
            db.rules.pop(str(rule_id), None)
            return True

        db.delete_flow_rule = delete_flow_rule
        db.get_flow_rule_by_name = AsyncMock(return_value=dict(rule))
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        ctx = SimpleNamespace(
            guild=guild, bot=SimpleNamespace(db=db),
            author=SimpleNamespace(
                id=int(OWNER_ID), guild_permissions=perms(manage_guild=True)),
            send=AsyncMock())
        ctx.bot.db = db

        async def _scenario():
            lock = cog._guild_lock(guild.id)
            await lock.acquire()
            task = asyncio.ensure_future(
                cog.akis_sil.callback(cog, ctx, name="L15 reward"))
            await asyncio.sleep(0.05)
            self.assertFalse(task.done())
            self.assertIn("rule-1", db.rules)
            lock.release()
            await asyncio.wait_for(task, timeout=2)

        run(_scenario())
        self.assertNotIn("rule-1", db.rules)


class TestM10RateLimitBackoff(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    @staticmethod
    def _http_error(status, retry_after=None):
        import discord as _discord
        exc = _discord.HTTPException.__new__(_discord.HTTPException)
        exc.status = status
        exc.retry_after = retry_after
        exc.code = 0
        exc.message = "injected"
        return exc

    def _fire(self, cog, guild, actor, trace, actor_id):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                await cog.handle_event(
                    make_event(trace_id=trace, actor_id=actor_id),
                    guild, actor)
        run(_run())

    def test_m10_429_honors_retry_after_and_blocks_immediate_retry(self):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()
        actor.add_roles = AsyncMock(
            side_effect=[self._http_error(429, retry_after=2.0), None])
        key = (GUILD_ID, "rule-1")
        self._fire(cog, guild, actor, "m10-a", "900000000000000101")
        self.assertEqual(actor.add_roles.await_count, 1)
        self.assertEqual(db.audit[-1]["outcome"], "discord_error")
        self.assertEqual(db.audit[-1]["reason_code"], "discord_error")
        # Retry-After honored exactly (bounded), breaker counted it.
        self.assertEqual(cog._rate_limit_backoff_delay[key], 2.0)
        self.assertGreater(cog._rate_limit_backoff_remaining(GUILD_ID, "rule-1"), 0)
        self.assertEqual(
            cog.breakers.snapshot(_breaker_key(GUILD_ID, "rule-1"))["error_streak"], 1)
        # Immediate next event: no Discord retry, audited backoff hold.
        self._fire(cog, guild, actor, "m10-b", "900000000000000102")
        self.assertEqual(actor.add_roles.await_count, 1)
        self.assertEqual(db.audit[-1]["outcome"], "discord_error")
        self.assertEqual(db.audit[-1]["reason_code"], "discord_429_backoff")
        # Backoff window passes -> execution resumes, streak cleared.
        cog._rate_limit_backoff_until[key] = 0.0
        self._fire(cog, guild, actor, "m10-c", "900000000000000103")
        self.assertEqual(actor.add_roles.await_count, 2)
        self.assertEqual(db.audit[-1]["outcome"], "executed")
        self.assertNotIn(key, cog._rate_limit_backoff_delay)

    def test_m10_exponential_backoff_without_retry_after_is_capped(self):
        cog = Flows(SimpleNamespace(db=FakeDB()))
        delays = [cog._note_rate_limited(GUILD_ID, "rule-1") for _ in range(4)]
        self.assertEqual(delays, [1.0, 2.0, 4.0, 8.0])
        capped = cog._note_rate_limited(GUILD_ID, "rule-1", retry_after=99999.0)
        self.assertEqual(capped, 300.0)

    def test_m10_non_429_http_error_counts_without_backoff(self):
        rule = make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()
        actor.add_roles = AsyncMock(side_effect=self._http_error(403))
        self._fire(cog, guild, actor, "m10-d", "900000000000000104")
        self.assertEqual(db.audit[-1]["outcome"], "discord_error")
        self.assertEqual(cog._rate_limit_backoff_remaining(GUILD_ID, "rule-1"), 0.0)
        self.assertEqual(cog._rate_limit_backoff_delay, {})


if __name__ == "__main__":
    unittest.main()
