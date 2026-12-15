"""Deterministic-seeded randomized soak/fuzz harness for the flow dispatcher.

FLOW-NIGHT-3. Reusable test utility (sandbox only: FakeDB + fake Discord
objects + the real ``core.flows`` dispatcher and ``Commands.flows`` cog —
never a live gateway).

Two levels:

- Level A (pure dispatcher, fast): random valid-ish rules from the
  Phase-1 catalog matrix (``core.flows.EVENTS/ACTIONS/CONDITION_KINDS``,
  edge values included: level 0/huge thresholds, empty/None channels,
  elevated roles, unknown action kinds) fed a random event stream
  (joins, voice join/leave, level-ups, bursts, bot/flow origins, depth
  abuse, trace reuse) against a fake clock. Breaker bookkeeping mirrors
  ``Commands.flows.Flows._apply_decision``.
- Level B (cog end-to-end): the real cog executor over a FakeDB whose
  ``count_flow_executions_today`` faithfully counts audit rows (like the
  real SQL), fake guild/member/channel objects with injected Discord
  failures, panic-lock and kill-switch phases.

Invariants asserted after every event/batch (a violation raises
``FuzzViolation`` carrying seed+step so the run is reproducible):

1. No unhandled exception escapes the dispatcher or the cog.
2. An ``executed`` decision implies: rule enabled (live), event type and
   conditions matched (independently recomputed), origin is a user,
   depth <= cap, no kill switch (global/guild), no panic lock for
   punitive actions, ceiling passes (recomputed from the same ctx),
   target is not a guild-owner target bound by the guard (persona-p4
  S09: add_reaction/send_message/send_embed never mutate the target
  member, so they may execute on an owner actor; mutating kinds may
  not), timeout never bot-initiated.
3. Per-(rule,actor) executed firings are spaced by at least the
   effective interval (rule cooldown or 5s floor; 1h floor when the
   rule carries a timeout action).
4. Sliding-window bounds hold: rule firings in any 60s window <=
   burst+refill (20+10), guild firings <= 240+120; distinct rules fired
   per single event <= ``MAX_RULES_PER_EVENT``.
5. Token buckets / breaker streaks never go negative.
6. No rule fires after its breaker/state suspension (same-event
   in-flight decisions exempted: decisions are precomputed per event).
7. Every decision produces exactly one audit row whose outcome is a
   known value; rendered previews are length-bounded and content is
   never stored; successful Discord calls == ``executed`` audit rows.
8. ``send_message`` renders contain no unmasked mass mention.
9. ``validate_rule`` / ``find_cycle`` / ``ceiling_denial`` never raise on
   generated garbage.
10. Same seed -> identical outcome-sequence digest (determinism).

Usage:
    python tests/flow_fuzz.py [--seed N] [--events N] [--level A|B|both]
                              [--rules N]
    FLOW_FUZZ_LONG=1 python -m pytest tests/test_flows_fuzz.py -q

The fast default run lives in ``tests/test_flows_fuzz.py``; long soaks
(60k+ events) are manual/CI-excluded by default.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import random
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")
os.environ.setdefault("FLOW_ENABLED", "1")

from core import flows as fc  # noqa: E402

GUILD_ID = "910000000000000001"
GUILD2_ID = "910000000000000077"
OWNER_ID = "910000000000000002"
ACTORS = [f"9100000000000000{i:02d}" for i in range(3, 13)]  # 10 actors
BOT_ACTOR = "910000000000000099"
CHANNELS = ["920000000000000001", "920000000000000002", "920000000000000003"]
ROLES = ["930000000000000001", "930000000000000002", "930000000000000003"]
ELEVATED_ROLE_ID = "930000000000000099"
UNKNOWN_ID = "999000000000000001"
NAMES = ["Actor", "{level}", "@everyone", "a*b_c", "x" * 300,
         "ünïcødé dice", "line\nbreak", "<@123>", "", "@Here now"]
TEMPLATES = ["hi {user}", "{user.name} lvl {level}", "meow in {channel}",
             "{server.name} welcomes {user.name}", "plain text",
             "{user} {role}", "{user.name}@{user.id}"]
LEVELS = [0, 1, 5, 14, 15, 16, 100, 10 ** 6, 10 ** 9]
KNOWN_OUTCOMES = {
    "executed", "dry_run", "denied_rate", "denied_ceiling", "denied_depth",
    "denied_loop", "denied_target", "suppressed_bot_origin", "queue_full",
    "discord_error", "breaker_trip",
}


class FuzzViolation(AssertionError):
    """Invariant violation with full repro context."""

    def __init__(self, message, *, seed, step, level, context=None):
        super().__init__(
            f"[{level} seed={seed} step={step}] {message} | context={context!r}")
        self.seed = seed
        self.step = step
        self.level = level
        self.context = context


class FakeClock:
    def __init__(self, start=1_000_000.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += float(seconds)


# ---------------------------------------------------------------------------
# Generators (all driven by one seeded random.Random per run)
# ---------------------------------------------------------------------------

def _maybe(mutation_rates):
    return mutation_rates


def random_raw_rule(rng, rule_id):
    """A valid-ish raw rule; may be invalid at the edges (by design)."""
    event_type = rng.choice(list(fc.EVENTS) + list(fc.EVENTS))
    conditions = []
    for _ in range(rng.choice([0, 0, 1, 1, 2, 3, 4])):
        kind = rng.choice(list(fc.CONDITION_KINDS))
        if kind == "level_at_least":
            cond = {"kind": kind, "level": rng.choice(LEVELS + [15, 15])}
        elif kind == "channel_is":
            cond = {"kind": kind,
                    "channel_id": rng.choice(CHANNELS + [UNKNOWN_ID, "", None])}
        elif kind == "actor_is":
            cond = {"kind": kind,
                    "actor_id": rng.choice(ACTORS + [UNKNOWN_ID, "", None])}
        else:
            cond = {"kind": kind,
                    "role_id": rng.choice(ROLES + [UNKNOWN_ID, ""])}
        conditions.append(cond)
    actions = []
    for _ in range(rng.choice([1, 1, 1, 2, 2, 3, 4])):
        kind = rng.choice(list(fc.ACTIONS) + ["ban_member", "invoke_command", ""])
        if kind == "send_message":
            action = {"kind": kind, "template": rng.choice(TEMPLATES),
                      "channel_id": rng.choice(CHANNELS + [None, UNKNOWN_ID])}
        elif kind in ("grant_role", "revoke_role"):
            action = {"kind": kind,
                      "role_id": rng.choice(ROLES + [ELEVATED_ROLE_ID, UNKNOWN_ID])}
        elif kind == "timeout_member":
            action = {"kind": kind,
                      "minutes": rng.choice([1, 30, 60, 60, 0, 61, 10 ** 6])}
        else:
            action = {"kind": kind}
        actions.append(action)
    return {"id": rule_id, "name": f"rule-{rule_id}",
            "event_type": event_type, "conditions": conditions,
            "actions": actions,
            "state": rng.choices(
                list(fc.RULE_STATES), weights=[1, 1, 6, 1, 1])[0],
            "created_by": OWNER_ID,
            "owner_role_ids_snapshot": [ROLES[0]],
            "cooldown_seconds": rng.choice([0, 0, 0, 5, 30, 300, 3600, 86400]),
            "version": "v1"}


def make_dispatcher_rules(rng, count):
    """Validated rules for dispatch; invalid raws are replaced except one
    deliberately unknown action kind (fail-closed pin)."""
    rules = []
    for i in range(count):
        raw = random_raw_rule(rng, f"r{i}")
        ok, _reason, norm = fc.validate_rule(raw)
        while not ok:
            raw = random_raw_rule(rng, f"r{i}")
            ok, _reason, norm = fc.validate_rule(raw)
        rule = dict(norm)
        rule.update({"id": raw["id"], "state": raw["state"],
                     "created_by": OWNER_ID,
                     "owner_role_ids_snapshot": [ROLES[0]],
                     "cooldown_seconds": raw["cooldown_seconds"],
                     "version": "v1"})
        rules.append(rule)
    # One fail-closed probe: unknown action kind must never execute.
    rules.append({"id": "r-probe", "name": "probe", "event_type": "level_up",
                  "conditions": [], "actions": [{"kind": "ban_member"}],
                  "state": "enabled", "created_by": OWNER_ID,
                  "owner_role_ids_snapshot": [ROLES[0]],
                  "cooldown_seconds": 0, "version": "v1"})
    return rules


def random_event(rng, step):
    etype = rng.choices(list(fc.EVENTS), weights=[35, 25, 20, 20, 20])[0]
    actor = rng.choice(ACTORS)
    is_bot = rng.random() < 0.08
    if is_bot:
        actor = BOT_ACTOR
    level = rng.choice(LEVELS)
    old_level = level - rng.choice([0, 0, 1, 1, 2, -1])
    return {
        "type": etype, "guild_id": GUILD_ID, "actor_id": actor,
        "actor_is_bot": is_bot,
        "actor_role_ids": {r for r in ROLES if rng.random() < 0.3},
        "channel_id": rng.choice(CHANNELS + CHANNELS + [None, "", UNKNOWN_ID]),
        "level": level, "old_level": old_level,
        "trace_id": ("" if rng.random() < 0.1
                     else f"trace-{step // rng.choice([1, 3, 50])}"),
        "depth": rng.choice([0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 99]),
        "origin": rng.choices(["user", "bot", "flow"],
                              weights=[85, 5, 10])[0],
        "bot_initiated": rng.random() < 0.15,
        "values": {
            "user_id": actor, "user_name": rng.choice(NAMES),
            "server_name": rng.choice(NAMES[:5] + ["Server"]),
            "channel_id": rng.choice(CHANNELS), "channel_name": "general",
            "level": level, "role_id": rng.choice(ROLES),
            "role_name": rng.choice(NAMES[:4]),
        },
    }


def random_base_ctx(rng):
    return {
        "owner_is_member": rng.random() < 0.9,
        "owner_is_guild_owner": rng.random() < 0.1,
        "owner_top_position": rng.choice([10, 10, 10, 5, None]),
        "owner_role_ids": ({ROLES[0]} if rng.random() < 0.87
                           else {ROLES[1]}),
        "snapshot_owner_role_ids": {ROLES[0]},
        "owner_permissions": {
            p for p in ("manage_roles", "moderate_members", "administrator")
            if rng.random() < 0.7},
        "bot_top_position": rng.choice([20, 20, 20, 15, None]),
        "bot_permissions": {
            p for p in ("manage_roles", "moderate_members",
                        "send_messages", "view_channel")
            if rng.random() < 0.85},
        "target_role_position": rng.choice([5, 5, 5, 10, 25, None]),
        "target_role_permissions": set(),
        "target_is_guild_owner": rng.random() < 0.05,
        "panic_locked": rng.choices([False, True, None],
                                     weights=[80, 10, 10])[0],
    }


def ctx_for_action(base_ctx, action):
    ctx = dict(base_ctx)
    if (action or {}).get("role_id") == ELEVATED_ROLE_ID:
        ctx["target_role_permissions"] = {"administrator"}
    return ctx


def effective_interval(rule):
    interval = int(rule.get("cooldown_seconds") or fc.RULE_ACTOR_MIN_INTERVAL)
    if any(a.get("kind") == "timeout_member" for a in (rule.get("actions") or ())):
        interval = max(interval, fc.TIMEOUT_MIN_USER_COOLDOWN)
    return interval


# ---------------------------------------------------------------------------
# Level A: pure dispatcher soak
# ---------------------------------------------------------------------------

def run_level_a(seed, events, rule_count, *, assert_invariants=True):
    rng = random.Random(seed)
    clock = FakeClock()
    rules = make_dispatcher_rules(rng, rule_count)
    rules_by_id = {r["id"]: r for r in rules}
    limiter = fc.FlowLimiter(clock=clock)
    breakers = fc.BreakerTracker(clock=clock)
    suspended_at = {}          # rule_id -> step its suspension took effect
    last_firing = {}           # (rule_id, actor_id) -> fake time
    rule_firings = {}          # rule_id -> [times]
    guild_firings = []         # [times]
    stats = {"seed": seed, "level": "A", "events": 0, "decisions": 0,
             "executed": 0, "outcomes": {}, "suspended": 0, "daily": 0}
    digest = hashlib.sha256()
    visited = set()
    guild_suspended = False
    global_off = False
    daily_count = 0

    def violate(msg, step, ctx=None):
        if assert_invariants:
            raise FuzzViolation(msg, seed=seed, step=step, level="A",
                                context=ctx)

    for step in range(events):
        # Phase schedule: kill switches / panic stretches.
        if step and step % 400 == 0:
            guild_suspended = rng.random() < 0.4
            global_off = rng.random() < 0.2
        event = random_event(rng, step)
        base_ctx = random_base_ctx(rng)
        # Decisions are precomputed for the whole event; a suspension
        # from a sibling decision mid-event must not retroactively
        # taint them. Snapshot states before dispatch.
        state_before = {r["id"]: r.get("state") for r in rules}
        clock.advance(rng.choice([0, 0, 0, 0.1, 1, 5, 30, 120, 3700]))
        now = clock.now
        if daily_count > 9000:      # simulated midnight rollover
            daily_count = 0
        try:
            decisions, visited = fc.dispatch_decisions(
                event, rules,
                ctx_for=lambda r, a, e: ctx_for_action(base_ctx, a),
                limiter=limiter, global_off=global_off,
                guild_suspended=guild_suspended,
                panic_locked=base_ctx.get("panic_locked"),
                visited=set() if rng.random() < 0.05 else visited,
                daily_count=daily_count)
        except Exception as exc:  # invariant 1
            violate(f"dispatcher raised {exc!r}", step, event)
            decisions = []
        stats["events"] += 1
        stats["decisions"] += len(decisions)
        fired_rules = set()
        for dec in decisions:
            outcome = dec["outcome"]
            stats["outcomes"][outcome] = stats["outcomes"].get(outcome, 0) + 1
            digest.update(f"{outcome}:{dec.get('reason')};".encode())
            rid = dec.get("rule_id")
            action = dec.get("action") or {}
            if outcome == "executed":
                stats["executed"] += 1
                daily_count += 1
                rule = rules_by_id.get(rid)
                if rule is None:
                    violate("executed for unknown rule", step, dec)
                    continue
                # Invariant 2 (independently recomputed).
                checks = [
                    (state_before.get(rid) == "enabled", "state"),
                    (rule["event_type"] == event["type"], "type"),
                    (fc.conditions_match(rule.get("conditions"), event),
                     "conditions"),
                    (not event.get("actor_is_bot")
                     and event.get("origin") not in ("bot", "flow"), "origin"),
                    (int(event.get("depth", 0)) <= fc.DEPTH_CAP, "depth"),
                    (not global_off, "global_off"),
                    (not guild_suspended, "guild_suspended"),
                    (daily_count - 1 < fc.DAILY_GUILD_CAP, "daily"),
                ]
                if rid in suspended_at and suspended_at[rid] < step:
                    checks.append((False, "fired_after_suspension"))
                ctx = ctx_for_action(base_ctx, action)
                if action.get("kind") in fc.PUNITIVE_ACTIONS:
                    ctx.setdefault("panic_locked", base_ctx.get("panic_locked"))
                checks.append((fc.ceiling_denial(rule, action, ctx) is None,
                               "ceiling"))
                checks.append((action.get("kind") in fc.ACTIONS, "allowlist"))
                # persona-p4 S09 rationale: the owner invariant binds
                # only kinds that mutate the target member. Exempt
                # non-mutating kinds (add_reaction/send_*) may execute
                # with an owner actor; mutating kinds still may not.
                checks.append((not fc.guild_owner_target_denied(action, ctx), "owner"))
                if action.get("kind") == "timeout_member":
                    checks.append((not event.get("bot_initiated"), "bot_init"))
                for passed, name in checks:
                    if not passed:
                        violate(f"executed violated {name}", step,
                                {"event": event, "rule": rule, "ctx": ctx,
                                 "decision": dec})
                if rid not in fired_rules:
                    fired_rules.add(rid)
                    # Invariant 3: (rule, actor) spacing.
                    key = (rid, str(event.get("actor_id")))
                    interval = effective_interval(rule)
                    last = last_firing.get(key)
                    if (last is not None and now - last < interval - 1e-9):
                        violate(
                            f"(rule,actor) spacing {now-last:.3f} < {interval}",
                            step, {"rule": rid, "actor": key[1]})
                    last_firing[key] = now
                    rule_firings.setdefault(rid, []).append(now)
                    guild_firings.append(now)
                # Invariant 8: rendered mass-mention safety.
                rendered = dec.get("rendered")
                if rendered:
                    if "@everyone" in rendered or "@here" in rendered.lower():
                        violate("unmasked mass mention in render", step,
                                rendered[:200])
                    if len(rendered) > fc.MAX_TEMPLATE_CHARS:
                        violate("render too long", step, len(rendered))
            # Breaker bookkeeping mirror (cog _apply_decision order).
            if outcome in ("denied_rate", "denied_ceiling", "denied_depth",
                           "denied_loop") and rid:
                if breakers.record_denial(rid):
                    rule = rules_by_id.get(rid)
                    if rule and rule["state"] == "enabled":
                        rule["state"] = "suspended"
                        suspended_at.setdefault(rid, step)
                        stats["suspended"] += 1
                    continue
            if dec.get("suspend_rule") and rid:
                rule = rules_by_id.get(rid)
                if rule and rule["state"] == "enabled":
                    rule["state"] = "suspended"
                    suspended_at.setdefault(rid, step)
                    stats["suspended"] += 1
        # Invariant 4: per-event cap + sliding windows (per batch cheaply
        # via the firing lists; full scan each event is O(n^2) on long
        # soaks, so only check the tail window).
        if len(fired_rules) > fc.MAX_RULES_PER_EVENT:
            violate("per-event rule cap exceeded", step, fired_rules)
        if step % 250 == 249:  # prune window lists (keeps long soaks O(n))
            cutoff = now - 120
            for rid in list(rule_firings):
                rule_firings[rid] = [t for t in rule_firings[rid] if t >= cutoff]
            guild_firings[:] = [t for t in guild_firings if t >= cutoff]
        for rid, times in rule_firings.items():
            recent = [t for t in times if now - t <= 60]
            if len(recent) > fc.RULE_BURST + fc.RULE_RATE_PER_MIN + 1:
                violate(f"rule {rid} 60s firings {len(recent)} over bound",
                        step, rid)
        recent_guild = [t for t in guild_firings if now - t <= 60]
        if len(recent_guild) > fc.GUILD_BURST + fc.GUILD_RATE_PER_MIN + 1:
            violate("guild 60s firings over bound", step, len(recent_guild))
        if step % 250 == 0:  # invariant 5, sampled (buckets are numerous)
            for store in (limiter._rule_buckets, limiter._guild_buckets):
                for bucket in store.values():
                    if bucket._tokens < -1e-9:
                        violate("negative token bucket", step, bucket._tokens)
            for streak in breakers._error_streaks.values():
                if streak < 0:
                    violate("negative error streak", step, streak)
        if step % 200 == 199:  # re-enable sweep keeps the soak live
            for rule in rules:
                if rule["state"] == "suspended" and rng.random() < 0.6:
                    rule["state"] = "enabled"
                    suspended_at.pop(rule["id"], None)
                    breakers._denials.pop(rule["id"], None)
    stats["digest"] = digest.hexdigest()[:16]
    stats["daily"] = daily_count
    return stats


def run_validation_fuzz(seed, rounds=4000):
    """Invariant 9: validators/evaluators never raise on garbage."""
    rng = random.Random(seed ^ 0x5EED)
    garbage = [None, 0, -1, "", "x", [], {}, {"kind": None}, 10 ** 30,
               {"level": "abc"}, {"channel_id": [1, 2]}, float("nan")]
    for i in range(rounds):
        raw = random_raw_rule(rng, f"g{i}")
        # Mutate random fields with garbage.
        for _ in range(rng.randrange(4)):
            target = rng.choice([raw, raw.get("conditions") or raw,
                                 raw.get("actions") or raw])
            if isinstance(target, dict) and target:
                target[rng.choice(list(target.keys()) + ["bogus"])] = \
                    rng.choice(garbage)
            elif isinstance(target, list) and target and \
                    isinstance(rng.choice(target), dict):
                pass
        try:
            ok, _reason, norm = fc.validate_rule(raw)
        except Exception as exc:
            raise FuzzViolation(f"validate_rule raised {exc!r}", seed=seed,
                                step=i, level="V", context=raw)
        if ok:
            rules = [dict(norm, id="a"), dict(norm, id="b")]
            try:
                fc.find_cycle(rules)
                fc.rule_version(rules[0])
                fc.render_template(norm["actions"][0].get("template"),
                                   {"user_name": rng.choice(NAMES),
                                    "level": rng.choice(LEVELS)})
                for cond in norm.get("conditions") or ():
                    fc.condition_matches(cond, random_event(rng, i))
            except Exception as exc:
                raise FuzzViolation(f"evaluator raised {exc!r}", seed=seed,
                                    step=i, level="V", context=norm)
        # ceiling_denial with garbage ctx values must fail closed, not raise
        # for the shapes the cog actually builds (ints/None/sets/bools).
        try:
            fc.ceiling_denial({}, {"kind": rng.choice(list(fc.ACTIONS))},
                              random_base_ctx(rng))
        except Exception as exc:
            raise FuzzViolation(f"ceiling_denial raised {exc!r}", seed=seed,
                                step=i, level="V")
    return {"seed": seed, "level": "V", "rounds": rounds}


# ---------------------------------------------------------------------------
# Level B: real cog executor over FakeDB + fake Discord objects
# ---------------------------------------------------------------------------

def _perms(**flags):
    base = {name: False for name in (
        "administrator", "manage_guild", "manage_roles", "kick_members",
        "ban_members", "mention_everyone", "moderate_members",
        "send_messages", "view_channel")}
    base.update(flags)
    return SimpleNamespace(**base)


class FakeFlowDB:
    """Mirrors the real store contract used by the cog."""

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
        # Faithful to core/database.py: counts ALL of today's audit rows.
        return len(self.audit)

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(1 for a in self.audit
                   if a.get("outcome") == "dry_run"
                   and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)


class FakeChannel:
    def __init__(self, channel_id, rng, fail_rate=0.0):
        self.id = int(channel_id)
        self.name = "general"
        self.rng = rng
        self.fail_rate = fail_rate
        self.sent = []          # kwargs of successful sends
        self.attempts = 0
        self.permissions_for = lambda member: _perms(
            send_messages=True, view_channel=True)

    async def send(self, **kwargs):
        self.attempts += 1
        if self.rng.random() < self.fail_rate:
            raise RuntimeError("injected send failure")
        self.sent.append(kwargs)
        return SimpleNamespace(id=1)


class FakeMember:
    def __init__(self, user_id, rng, *, fail_rate=0.0, bot=False):
        self.id = int(user_id)
        self.bot = bot
        self.display_name = rng.choice(NAMES[:6])
        self.roles = []
        self.rng = rng
        self.fail_rate = fail_rate
        self.calls = []         # (kind, ok)

    def _maybe_fail(self, kind):
        if self.rng.random() < self.fail_rate:
            self.calls.append((kind, False))
            raise RuntimeError(f"injected {kind} failure")
        self.calls.append((kind, True))

    async def add_roles(self, role, reason=None):
        self._maybe_fail("grant_role")
        if str(getattr(role, "id", "")) not in {
                str(getattr(r, "id", "")) for r in self.roles}:
            self.roles.append(role)

    async def remove_roles(self, role, reason=None):
        self._maybe_fail("remove_roles")
        self.roles = [r for r in self.roles
                      if str(getattr(r, "id", "")) != str(getattr(role, "id", ""))]

    async def timeout(self, until, reason=None):
        self._maybe_fail("timeout_member")


class FakeRole:
    def __init__(self, role_id, position, administrator=False):
        self.id = int(role_id)
        self.position = position
        self.permissions = _perms(administrator=administrator)


class FakeGuild:
    def __init__(self, rng, guild_id=None, owner_id=None):
        self.id = int(guild_id or GUILD_ID)
        self.name = "Server"
        self.owner_id = int(owner_id or OWNER_ID)
        self.rng = rng
        self.roles = {r: FakeRole(r, 5) for r in ROLES}
        self.roles[ELEVATED_ROLE_ID] = FakeRole(ELEVATED_ROLE_ID, 5,
                                                administrator=True)
        self.channels = {c: FakeChannel(c, rng, fail_rate=0.05)
                         for c in CHANNELS}
        self.owner_present = True
        self.owner_top = 10
        self.bot_top = 20
        self.owner_moderate = True
        self._owner = SimpleNamespace(
            id=self.owner_id, top_role=SimpleNamespace(position=10),
            roles=[SimpleNamespace(id=int(ROLES[0]))],
            guild_permissions=_perms(manage_roles=True,
                                     moderate_members=True))
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=_perms(manage_roles=True, moderate_members=True,
                                     send_messages=True, view_channel=True))

    def sync_owner(self):
        self._owner.top_role.position = self.owner_top
        self._owner.guild_permissions = _perms(
            manage_roles=True, moderate_members=self.owner_moderate)

    def get_member(self, member_id):
        self.sync_owner()
        return self._owner if (self.owner_present
                               and str(member_id) == str(self.owner_id)) else None

    def get_role(self, role_id):
        return self.roles.get(str(role_id))

    def get_channel(self, channel_id):
        return self.channels.get(str(channel_id))


async def run_level_b(seed, events, rule_count):
    from Commands.flows import Flows
    rng = random.Random(seed)
    clock = FakeClock()
    rules = make_dispatcher_rules(rng, rule_count)
    # Level B loads rules from FakeDB, so drop the raw probe (the real
    # store only ever holds validated rules).
    rules = [r for r in rules if r["id"] != "r-probe"]
    db = FakeFlowDB(rules)
    cog = Flows(SimpleNamespace(db=db))
    cog.limiter = fc.FlowLimiter(clock=clock)
    cog.breakers = fc.BreakerTracker(clock=clock)
    guild = FakeGuild(rng)
    members = {a: FakeMember(a, rng, fail_rate=0.05) for a in ACTORS}
    members[BOT_ACTOR] = FakeMember(BOT_ACTOR, rng, bot=True)
    panic = {"locked": False}

    async def fake_locked(db_, guild_id):
        return panic["locked"]

    stats = {"seed": seed, "level": "B", "events": 0, "decisions": 0,
             "executed_audit": 0, "discord_errors": 0, "suspended": 0,
             "outcomes": {}}

    def violate(msg, step, ctx=None):
        raise FuzzViolation(msg, seed=seed, step=step, level="B", context=ctx)

    def discord_successes():
        return (sum(1 for m in members.values() for _k, ok in m.calls if ok)
                + sum(len(c.sent) for c in guild.channels.values()))

    guild_suspended = False
    global_off = False
    with patch("core.anti_nuke.is_guild_locked", new=fake_locked):
        for step in range(events):
            if step and step % 300 == 0:
                guild_suspended = rng.random() < 0.35
                global_off = rng.random() < 0.15
                panic["locked"] = rng.random() < 0.2
                guild.owner_present = rng.random() < 0.9
                guild.owner_top = rng.choice([10, 10, 5])
                guild.bot_top = rng.choice([20, 20, 15])
                guild.owner_moderate = rng.random() < 0.85
                guild.sync_owner()
                guild.me.top_role.position = guild.bot_top
            event = random_event(rng, step)
            # Level B events must keep depth sane for audit rows.
            event["depth"] = min(int(event["depth"]), fc.DEPTH_CAP + 1)
            member = members[event["actor_id"]]
            chan_id = event.get("channel_id")
            channel = guild.channels.get(str(chan_id)) if chan_id else None
            clock.advance(rng.choice([0, 0, 0.1, 1, 5, 30, 120, 3700]))
            enabled_before = {rid for rid, r in db.rules.items()
                              if r["state"] == "enabled"}
            audit_before = len(db.audit)
            successes_before = discord_successes()
            held_before = {mid: {str(getattr(r, "id", "")) for r in m.roles}
                           for mid, m in members.items()}
            env = {"FLOW_ENABLED": "" if global_off else "1",
                   "FLOW_SUSPENDED_GUILDS": GUILD_ID if guild_suspended else ""}
            try:
                with patch.dict(os.environ, env):
                    decisions = await cog.handle_event(
                        event, guild, member, channel)
            except Exception as exc:  # invariant 1
                violate(f"cog raised {exc!r}", step, event)
                decisions = []
            stats["events"] += 1
            stats["decisions"] += len(decisions)
            # Invariant 7: exactly one audit row per decision.
            new_rows = db.audit[audit_before:]
            if len(new_rows) != len(decisions):
                violate(f"audit rows {len(new_rows)} != decisions "
                        f"{len(decisions)}", step,
                        {"event": event, "outcomes":
                         [d["outcome"] for d in decisions]})
            for row in new_rows:
                if row["outcome"] not in KNOWN_OUTCOMES:
                    violate(f"unknown audit outcome {row['outcome']!r}",
                            step, row)
                if "content" in row or "rendered" in row:
                    violate("rendered content stored in audit", step, row)
                if row.get("rendered_preview_len") is not None and \
                        row["rendered_preview_len"] > fc.MAX_TEMPLATE_CHARS:
                    violate("audit render len over cap", step, row)
                stats["outcomes"][row["outcome"]] = \
                    stats["outcomes"].get(row["outcome"], 0) + 1
            executed_rows = [r for r in new_rows if r["outcome"] == "executed"]
            stats["executed_audit"] += len(executed_rows)
            stats["discord_errors"] += sum(
                1 for r in new_rows if r["outcome"] == "discord_error")
            # Successful Discord calls == executed audit rows (this event).
            delta = discord_successes() - successes_before
            # Already-satisfied grant/revoke ops are deliberate no-ops
            # (red-team F6): executed audit, no Discord call. Count
            # them via the pre-event role shadow so phantom executions
            # (executed with neither a call nor a satisfied state)
            # still trip the invariant.
            shadow = {mid: set(ids) for mid, ids in held_before.items()}
            expected_calls = 0
            for row in executed_rows:
                kind = row.get("action_kind")
                t_member = str(row.get("target_member_id") or "")
                t_role = str(row.get("target_role_id") or "")
                if kind == "grant_role" and t_member in shadow:
                    if t_role in shadow[t_member]:
                        continue
                    shadow[t_member].add(t_role)
                elif kind == "revoke_role" and t_member in shadow:
                    if t_role not in shadow[t_member]:
                        continue
                    shadow[t_member].discard(t_role)
                expected_calls += 1
            if delta != expected_calls:
                violate(f"discord successes {delta} != expected calls "
                        f"{expected_calls} (executed audit "
                        f"{len(executed_rows)})", step, new_rows)
            for dec in decisions:
                if dec["outcome"] == "executed":
                    if dec["rule_id"] not in enabled_before:
                        violate("executed rule not enabled at event start",
                                step, dec)
                    if guild_suspended or global_off:
                        violate("executed under kill switch", step, dec)
                    if event.get("actor_is_bot"):
                        violate("executed on bot actor", step, dec)
            # Invariant 8 on actual sends this event.
            for ch in guild.channels.values():
                for kw in ch.sent:
                    content = kw.get("content") or ""
                    if "@everyone" in content or "@here" in content.lower():
                        violate("unmasked mass mention sent", step, content[:200])
                    if not kw.get("allowed_mentions") or \
                            kw["allowed_mentions"].everyone or \
                            kw["allowed_mentions"].users or \
                            kw["allowed_mentions"].roles:
                        violate("send without mentions-off", step, kw)
                ch.sent.clear()  # successes already counted via attempts diff
                ch.attempts = 0
                # NOTE: clearing resets the successes counter base; the
                # delta check above runs before this, per event.
            stats["suspended"] = sum(
                1 for r in db.rules.values() if r["state"] == "suspended")
            if step % 250 == 249:  # re-enable keeps the soak live
                for rule in db.rules.values():
                    if rule["state"] == "suspended" and rng.random() < 0.5:
                        rule["state"] = "enabled"
    return stats


def run_flood_scenario(seed=7):
    """Scripted breaker scenario (both levels): an actor-interval flood
    must trip the denial breaker and suspend the rule; afterwards the
    rule produces no decisions at all (cog path) / no executions."""
    # Level A mirror.
    clock = FakeClock()
    limiter = fc.FlowLimiter(clock=clock)
    breakers = fc.BreakerTracker(clock=clock)
    rule = {"id": "flood", "name": "flood", "event_type": "voice_join",
            "conditions": [], "actions": [{"kind": "send_message",
                                           "template": "hi",
                                           "channel_id": CHANNELS[0]}],
            "state": "enabled", "created_by": OWNER_ID,
            "owner_role_ids_snapshot": [ROLES[0]], "cooldown_seconds": 0}
    ctx = {"owner_is_member": True, "owner_is_guild_owner": False,
           "owner_top_position": 10, "owner_role_ids": {ROLES[0]},
           "snapshot_owner_role_ids": {ROLES[0]}, "owner_permissions": set(),
           "bot_top_position": 20,
           "bot_permissions": {"send_messages", "view_channel"},
           "target_role_position": 5, "target_role_permissions": set(),
           "target_is_guild_owner": False, "panic_locked": False}
    tripped_at = None
    executions = 0
    for i in range(200):
        event = {"type": "voice_join", "guild_id": GUILD_ID,
                 "actor_id": ACTORS[0], "actor_is_bot": False,
                 "channel_id": CHANNELS[0], "level": 0, "old_level": 0,
                 "trace_id": f"flood-{i}", "depth": 0, "origin": "user",
                 "values": {}}
        decisions, _ = fc.dispatch_decisions(
            event, [rule], ctx_for=lambda r, a, e: ctx, limiter=limiter)
        for dec in decisions:
            if dec["outcome"] == "executed":
                executions += 1
                if tripped_at is not None:
                    raise FuzzViolation(
                        "executed after breaker trip", seed=seed, step=i,
                        level="F")
            if dec["outcome"] == "denied_rate" and \
                    breakers.record_denial("flood"):
                rule["state"] = "suspended"
                if tripped_at is None:
                    tripped_at = i
    if tripped_at is None:
        raise FuzzViolation("denial breaker never tripped under flood",
                            seed=seed, step=200, level="F")
    return {"tripped_at": tripped_at, "executions_before_trip": executions}


def run_cap_scenario(seed=7):
    """Per-event rule cap must only ever *decide* rules that actually
    match (type + live state + conditions). A disabled rule, or a rule
    whose conditions fail, is not denied by the cap — it is not in the
    running at all, and must produce no decision (in the cog every
    decision becomes an audit row)."""
    ctx = {"owner_is_member": True, "owner_is_guild_owner": False,
           "owner_top_position": 10, "owner_role_ids": {ROLES[0]},
           "snapshot_owner_role_ids": {ROLES[0]}, "owner_permissions": set(),
           "bot_top_position": 20,
           "bot_permissions": {"send_messages", "view_channel"},
           "target_role_position": 5, "target_role_permissions": set(),
           "target_is_guild_owner": False, "panic_locked": False}

    def rule(rid, cond=True, state="enabled"):
        return {"id": rid, "event_type": "member_join",
                "conditions": ([] if cond else
                               [{"kind": "channel_is", "channel_id": "1"}]),
                "actions": [{"kind": "send_message", "template": "hi",
                             "channel_id": None}],
                "state": state, "created_by": OWNER_ID,
                "owner_role_ids_snapshot": [ROLES[0]], "cooldown_seconds": 0}

    rules = ([rule(f"cap{i}") for i in range(fc.MAX_RULES_PER_EVENT)]
             + [rule("cap-condfail", cond=False),
                rule("cap-disabled", state="disabled"),
                rule("cap-overflow")])
    event = {"type": "member_join", "guild_id": GUILD_ID,
             "actor_id": ACTORS[0], "actor_is_bot": False,
             "channel_id": CHANNELS[0], "level": 0, "old_level": 0,
             "trace_id": "cap-1", "depth": 0, "origin": "user", "values": {}}
    decisions, _ = fc.dispatch_decisions(
        event, rules, ctx_for=lambda r, a, e: ctx,
        limiter=fc.FlowLimiter())
    by_id = {d["rule_id"]: d for d in decisions if d.get("rule_id")}
    for rid in ("cap-condfail", "cap-disabled"):
        if rid in by_id:
            raise FuzzViolation(
                f"{rid} produced a decision ({by_id[rid]['outcome']}) "
                "despite not matching / being disabled", seed=seed, step=0,
                level="C", context=by_id[rid])
    overflow = by_id.get("cap-overflow")
    if not overflow or overflow["outcome"] != "queue_full":
        raise FuzzViolation("matching rule beyond cap not queue_full",
                            seed=seed, step=0, level="C", context=overflow)
    executed = [d for d in decisions if d["outcome"] == "executed"]
    if len(executed) != fc.MAX_RULES_PER_EVENT:
        raise FuzzViolation(f"executed {len(executed)} != cap", seed=seed,
                            step=0, level="C")
    return {"executed": len(executed)}


def run_dryrun_consistency(seed=7):
    """Dry-run preview must agree with a live peek: after a live fire,
    an immediate dry-run of the same (rule, actor) sits inside the
    per-actor interval, so the preview must deny ``rate_rule_actor``
    instead of claiming it would fire. Also: a dry-run must not spend
    budget (the next live fire after the interval still executes)."""
    clock = FakeClock()
    limiter = fc.FlowLimiter(clock=clock)
    rule = {"id": "dry", "name": "dry", "event_type": "voice_join",
            "conditions": [], "actions": [{"kind": "send_message",
                                           "template": "hi",
                                           "channel_id": CHANNELS[0]}],
            "state": "enabled", "created_by": OWNER_ID,
            "owner_role_ids_snapshot": [ROLES[0]], "cooldown_seconds": 0}
    ctx = {"owner_is_member": True, "owner_is_guild_owner": False,
           "owner_top_position": 10, "owner_role_ids": {ROLES[0]},
           "snapshot_owner_role_ids": {ROLES[0]}, "owner_permissions": set(),
           "bot_top_position": 20,
           "bot_permissions": {"send_messages", "view_channel"},
           "target_role_position": 5, "target_role_permissions": set(),
           "target_is_guild_owner": False, "panic_locked": False}

    def ev(trace):
        return {"type": "voice_join", "guild_id": GUILD_ID,
                "actor_id": ACTORS[0], "actor_is_bot": False,
                "channel_id": CHANNELS[0], "level": 0, "old_level": 0,
                "trace_id": trace, "depth": 0, "origin": "user",
                "values": {}}

    def decide(event, dry):
        decisions, _ = fc.dispatch_decisions(
            event, [rule], ctx_for=lambda r, a, e: ctx, limiter=limiter,
            dry_run=dry)
        return decisions[0]

    live = decide(ev("d1"), False)
    if live["outcome"] != "executed":
        raise FuzzViolation(f"setup live fire denied: {live}", seed=seed,
                            step=0, level="D")
    preview = decide(ev("d2"), True)
    if preview["outcome"] != "denied_rate" or \
            preview["reason"] != "rate_rule_actor":
        raise FuzzViolation(
            "dry-run preview ignores per-actor interval (claims fire "
            f"where live would deny): {preview}", seed=seed, step=1,
            level="D")
    clock.advance(fc.RULE_ACTOR_MIN_INTERVAL + 1)
    live2 = decide(ev("d3"), False)
    if live2["outcome"] != "executed":
        raise FuzzViolation(f"dry-run throttled the next live fire: {live2}",
                            seed=seed, step=2, level="D")
    return {"preview_reason": preview["reason"]}


# ---------------------------------------------------------------------------
# Level M: multi-guild load soak (FLOW-LOAD)
#
# N guilds share ONE cog instance (one limiter, one breaker tracker, one
# DB). Per-guild fake Discord objects + a per-guild FakeDB with per-op
# counters (and optional per-op delay to model DB latency). Event streams
# run concurrently (one asyncio task chain per guild, like gateway
# listeners). Invariants: no cross-guild leakage (a rule only ever fires
# and audits in its own guild — F4), per-guild caps hold under
# concurrency, kill switches scope per guild, breaker state never crosses
# guilds (even for a duplicated rule id), a hot guild cannot starve a
# quiet guild beyond one lock hold, and DB write amplification stays
# bounded per decision/event.
# ---------------------------------------------------------------------------

MG_GUILD_IDS = [f"9100000000000001{i:02d}" for i in range(30)]
MG_OWNER_IDS = [f"9100000000000002{i:02d}" for i in range(30)]


class MultiGuildDB:
    """Per-guild FakeDB mirroring the real store contract, with op counts.

    Rules are keyed (guild_id, rule_id); breaker/actor guard state is
    keyed the same way (like flow_guard_state.state_key in the real DB).
    ``op_delay`` (seconds) is slept per op to model DB latency in the
    fairness probe. Every method increments ``self.ops[name]``.
    """

    def __init__(self, op_delay=0.0):
        self.rules = {}
        self.audit = []
        self.breaker_states = {}
        self.actor_stamps = {}
        self.ops = {}
        self.op_delay = float(op_delay or 0.0)

    async def _op(self, name):
        self.ops[name] = self.ops.get(name, 0) + 1
        if self.op_delay:
            await asyncio.sleep(self.op_delay)

    def add_rule(self, record):
        rec = dict(record)
        self.rules[(str(rec["guild_id"]), str(rec["id"]))] = rec

    def reset_ops(self):
        self.ops = {}

    async def get_flow_rules(self, guild_id, states=None):
        await self._op("get_flow_rules")
        rows = [r for (gid, _rid), r in self.rules.items()
                if gid == str(guild_id)
                and (not states or r["state"] in states)]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        await self._op("get_flow_rule")
        row = self.rules.get((str(guild_id), str(rule_id)))
        return dict(row) if row else None

    async def record_flow_execution(self, guild_id, row):
        await self._op("record_flow_execution")
        rec = dict(row)
        rec["guild_id"] = str(guild_id)
        self.audit.append(rec)

    async def count_flow_executions_today(self, guild_id):
        await self._op("count_flow_executions_today")
        gid = str(guild_id)
        return sum(1 for a in self.audit if a.get("guild_id") == gid)

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        await self._op("count_flow_dry_runs")
        gid = str(guild_id)
        return sum(1 for a in self.audit
                   if a.get("guild_id") == gid
                   and a.get("outcome") == "dry_run"
                   and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        await self._op("update_flow_rule")
        rec = dict(record)
        rec["guild_id"] = str(guild_id)
        self.rules[(str(guild_id), str(rule_id))] = rec

    async def upsert_flow_breaker_state(self, guild_id, rule_id,
                                        denial_stamps, error_streak,
                                        target_streak):
        await self._op("upsert_flow_breaker_state")
        self.breaker_states[(str(guild_id), str(rule_id))] = {
            "denial_stamps": list(denial_stamps or ()),
            "error_streak": int(error_streak or 0),
            "target_streak": int(target_streak or 0),
        }

    async def get_flow_breaker_states(self, guild_id):
        await self._op("get_flow_breaker_states")
        gid = str(guild_id)
        return {rid: dict(snap) for (g, rid), snap in
                self.breaker_states.items() if g == gid}

    async def upsert_flow_actor_stamp(self, guild_id, rule_id, actor_id,
                                      stamp_ts):
        await self._op("upsert_flow_actor_stamp")
        self.actor_stamps[(str(guild_id), str(rule_id),
                           str(actor_id))] = float(stamp_ts)

    async def get_flow_actor_stamps(self, guild_id, actor_id):
        await self._op("get_flow_actor_stamps")
        gid, aid = str(guild_id), str(actor_id)
        return {rid: ts for (g, rid, a), ts in self.actor_stamps.items()
                if g == gid and a == aid}

    async def fetchone(self, *args, **kwargs):
        await self._op("fetchone")
        return None

    async def fetchall(self, *args, **kwargs):
        await self._op("fetchall")
        return []


def _mg_rule(gid, owner_id, rule_id, event_type="voice_join", actions=None):
    return {"id": rule_id, "guild_id": str(gid), "name": f"rule-{rule_id}",
            "event_type": event_type, "conditions": [],
            "actions": actions or [{"kind": "send_message",
                                    "template": "hi {user.name}",
                                    "channel_id": CHANNELS[0]}],
            "state": "enabled", "created_by": str(owner_id),
            "owner_role_ids_snapshot": [], "cooldown_seconds": 0,
            "version": "v1"}


def _mg_event(rng, gid, step, actor=None, etype=None):
    event = random_event(rng, step)
    event["guild_id"] = str(gid)
    event["depth"] = 0
    event["origin"] = "user"
    event["actor_is_bot"] = False
    event["bot_initiated"] = False
    event["trace_id"] = f"mg-{gid}-{step}-{rng.randrange(10 ** 9)}"
    if actor is not None:
        event["actor_id"] = actor
        event["values"]["user_id"] = actor
    if etype is not None:
        event["type"] = etype
    return event


def _mg_setup(seed, guild_indexes, rules_per_guild=2, op_delay=0.0,
              rule_id_tag=None):
    """Fresh shared cog + MultiGuildDB + per-guild fakes. Returns a dict."""
    from Commands.flows import Flows
    rng = random.Random(seed)
    db = MultiGuildDB(op_delay=op_delay)
    cog = Flows(SimpleNamespace(db=db))
    guilds = {}
    members = {}
    rule_guild = {}
    for g in guild_indexes:
        gid, owner = MG_GUILD_IDS[g], MG_OWNER_IDS[g]
        guild = FakeGuild(rng, guild_id=gid, owner_id=owner)
        for ch in guild.channels.values():
            ch.fail_rate = 0.0
        guilds[gid] = guild
        members[gid] = {a: FakeMember(a, rng) for a in ACTORS}
        members[gid][BOT_ACTOR] = FakeMember(BOT_ACTOR, rng, bot=True)
        for i in range(rules_per_guild):
            rid = f"{rule_id_tag or f'g{g}'}-r{i}"
            event_type = list(fc.EVENTS)[i % len(fc.EVENTS)]
            db.add_rule(_mg_rule(gid, owner, rid, event_type))
            rule_guild[rid] = gid
    panic = {gid: False for gid in guilds}

    async def fake_locked(db_, guild_id):
        return panic.get(str(guild_id), False)

    return {"rng": rng, "db": db, "cog": cog, "guilds": guilds,
            "members": members, "rule_guild": rule_guild, "panic": panic,
            "fake_locked": fake_locked}


async def run_level_m(seed, guild_count=6, events_per_guild=40,
                      rules_per_guild=2, op_delay=0.0):
    """Concurrent multi-guild soak over one shared cog instance."""
    env = _mg_setup(seed, range(guild_count), rules_per_guild, op_delay)
    rng, db, cog = env["rng"], env["db"], env["cog"]
    guilds, members = env["guilds"], env["members"]
    rule_guild = env["rule_guild"]
    per_guild = {gid: {"events": 0, "decisions": 0, "executed": 0,
                       "outcomes": {}} for gid in guilds}
    db.reset_ops()
    started = time.perf_counter()

    async def chain(gid):
        guild = guilds[gid]
        for step in range(events_per_guild):
            event = _mg_event(rng, gid, step)
            member = members[gid][event["actor_id"]]
            chan = guild.channels.get(str(event.get("channel_id")))
            with patch.dict(os.environ,
                            {"FLOW_ENABLED": "1",
                             "FLOW_SUSPENDED_GUILDS": ""}):
                decisions = await cog.handle_event(
                    event, guild, member, chan)
            slot = per_guild[gid]
            slot["events"] += 1
            slot["decisions"] += len(decisions)
            for dec in decisions:
                outcome = dec["outcome"]
                slot["outcomes"][outcome] = slot["outcomes"].get(outcome, 0) + 1
                if outcome == "executed":
                    slot["executed"] += 1

    with patch("core.anti_nuke.is_guild_locked", new=env["fake_locked"]):
        await asyncio.gather(*(chain(gid) for gid in guilds))
    elapsed = max(time.perf_counter() - started, 1e-9)

    def violate(msg, ctx=None):
        raise FuzzViolation(msg, seed=seed, step=-1, level="M", context=ctx)

    # F4: every audit row belongs to the guild its rule belongs to.
    audit_by_guild = {gid: 0 for gid in guilds}
    for row in db.audit:
        gid = row.get("guild_id")
        audit_by_guild[gid] = audit_by_guild.get(gid, 0) + 1
        rid = row.get("rule_id")
        if rid is not None and rule_guild.get(str(rid)) != gid:
            violate("audit row leaks cross-guild", row)
    refill = fc.GUILD_RATE_PER_MIN * elapsed / 60.0
    for gid, slot in per_guild.items():
        if audit_by_guild.get(gid, 0) != slot["decisions"]:
            violate(f"guild {gid} audit rows != decisions",
                    {"audit": audit_by_guild.get(gid, 0), **slot})
        if slot["executed"] > fc.GUILD_BURST + refill + rules_per_guild + 2:
            violate(f"guild {gid} executed over burst bound", slot)
        if slot["executed"] > fc.DAILY_GUILD_CAP:
            violate(f"guild {gid} executed over daily cap", slot)
    for lock in cog._guild_locks.values():
        if lock.locked():
            violate("guild lock still held after soak")
    total_events = sum(s["events"] for s in per_guild.values())
    return {"seed": seed, "level": "M", "guilds": guild_count,
            "events_per_guild": events_per_guild,
            "events": total_events,
            "executed_by_guild": {g: s["executed"]
                                  for g, s in per_guild.items()},
            "executed_total": sum(s["executed"] for s in per_guild.values()),
            "audit_rows": len(db.audit),
            "ops": dict(db.ops),
            "ops_total": sum(db.ops.values()),
            "ops_per_event": round(sum(db.ops.values()) / max(total_events, 1), 2),
            "audit_per_event": round(len(db.audit) / max(total_events, 1), 2),
            "elapsed_s": round(elapsed, 3),
            "events_per_sec": round(total_events / elapsed, 1)}


async def run_m_breaker_isolation(seed=7):
    """One guild's breaker trip must never contaminate another guild,
    even when both guilds carry the same rule id (duplicate-id probe)."""
    env = _mg_setup(seed, [0, 1], rules_per_guild=0)
    rng, db, cog = env["rng"], env["db"], env["cog"]
    gid_a, gid_b = MG_GUILD_IDS[0], MG_GUILD_IDS[1]
    for gid in (gid_a, gid_b):
        owner = env["guilds"][gid].owner_id
        db.add_rule(_mg_rule(gid, owner, "dup-rule", "voice_join"))

    def violate(msg, ctx=None):
        raise FuzzViolation(msg, seed=seed, step=-1, level="M", context=ctx)

    async def fire(gid, actor):
        event = _mg_event(rng, gid, 0, actor=actor, etype="voice_join")
        guild = env["guilds"][gid]
        member = env["members"][gid][actor]
        with patch.dict(os.environ,
                        {"FLOW_ENABLED": "1", "FLOW_SUSPENDED_GUILDS": ""}):
            return await cog.handle_event(event, guild, member,
                                          guild.channels[CHANNELS[0]])

    with patch("core.anti_nuke.is_guild_locked", new=env["fake_locked"]):
        # Guild A flood: first fire executes, the rest are actor-interval
        # denials; DENIAL_BREAKER_COUNT denials must suspend A's rule.
        first = await fire(gid_a, ACTORS[0])
        if not any(d["outcome"] == "executed" for d in first):
            violate("setup: guild A first fire did not execute", first)
        for _ in range(fc.DENIAL_BREAKER_COUNT):
            await fire(gid_a, ACTORS[0])
        state_a = (await db.get_flow_rule(gid_a, "dup-rule"))["state"]
        if state_a != "suspended":
            violate("guild A rule not suspended after denial breaker",
                    {"state_a": state_a})
        # Guild B (same rule id) must still fire normally.
        b_first = await fire(gid_b, ACTORS[1])
        if not any(d["outcome"] == "executed" for d in b_first):
            violate("guild B blocked by guild A breaker trip", b_first)
        # B needs its OWN full denial streak before it suspends. Its
        # first flood fire (fresh actor) executes; only the following
        # same-actor fires are denials.
        await fire(gid_b, ACTORS[2])
        for i in range(fc.DENIAL_BREAKER_COUNT - 1):
            await fire(gid_b, ACTORS[2])
            state_b = (await db.get_flow_rule(gid_b, "dup-rule"))["state"]
            if state_b != "enabled":
                violate(
                    "guild B suspended before its own denial streak "
                    f"(tripped at B denial #{i + 1}; guild A denials "
                    "leaked into B's breaker)", {"state_b": state_b})
        await fire(gid_b, ACTORS[2])
        state_b = (await db.get_flow_rule(gid_b, "dup-rule"))["state"]
        if state_b != "suspended":
            violate("guild B rule not suspended at its own breaker count",
                    {"state_b": state_b})
    return {"state_a": state_a, "state_b": state_b,
            "denial_breaker_count": fc.DENIAL_BREAKER_COUNT}


async def run_m_kill_switch(seed=7):
    """Guild kill switch scopes to its guild; the global switch stops all."""
    env = _mg_setup(seed, [0, 1], rules_per_guild=0)
    rng, db, cog = env["rng"], env["db"], env["cog"]
    gid_a, gid_b = MG_GUILD_IDS[0], MG_GUILD_IDS[1]
    for gid, tag in ((gid_a, "ks-a"), (gid_b, "ks-b")):
        db.add_rule(_mg_rule(gid, env["guilds"][gid].owner_id, tag,
                             "voice_join"))

    def violate(msg, ctx=None):
        raise FuzzViolation(msg, seed=seed, step=-1, level="M", context=ctx)

    async def fire(gid):
        event = _mg_event(rng, gid, 0, actor=ACTORS[0], etype="voice_join")
        guild = env["guilds"][gid]
        return await cog.handle_event(
            event, guild, env["members"][gid][ACTORS[0]],
            guild.channels[CHANNELS[0]])

    with patch("core.anti_nuke.is_guild_locked", new=env["fake_locked"]):
        with patch.dict(os.environ,
                        {"FLOW_ENABLED": "1",
                         "FLOW_SUSPENDED_GUILDS": gid_a}):
            dec_a = await fire(gid_a)
            dec_b = await fire(gid_b)
        if any(d["outcome"] == "executed" for d in dec_a):
            violate("suspended guild A executed", dec_a)
        if not any(d["outcome"] == "executed" for d in dec_b):
            violate("guild B affected by guild A kill switch", dec_b)
        rows_a = [r for r in db.audit if r.get("guild_id") == gid_a]
        if not rows_a or rows_a[-1].get("reason_code") != "kill_switch_guild":
            violate("guild A denial not audited as kill_switch_guild", rows_a)
        with patch.dict(os.environ,
                        {"FLOW_ENABLED": "", "FLOW_SUSPENDED_GUILDS": ""}):
            dec_b2 = await fire(gid_b)
        if any(d["outcome"] == "executed" for d in dec_b2):
            violate("global kill switch did not stop guild B", dec_b2)
    return {"guild_scoped": True, "global_stops_all": True}


async def run_m_fairness(seed=7, op_delay=0.005, hot_events=16):
    """A hot guild's lock queue must not delay a quiet guild's event;
    a second event in the SAME guild queues behind the first."""
    env = _mg_setup(seed, [0, 1], op_delay=op_delay)
    rng, db, cog = env["rng"], env["db"], env["cog"]
    gid_hot, gid_quiet = MG_GUILD_IDS[0], MG_GUILD_IDS[1]

    def violate(msg, ctx=None):
        raise FuzzViolation(msg, seed=seed, step=-1, level="M", context=ctx)

    async def fire(gid, actor, step):
        event = _mg_event(rng, gid, step, actor=actor, etype="voice_join")
        guild = env["guilds"][gid]
        with patch.dict(os.environ,
                        {"FLOW_ENABLED": "1", "FLOW_SUSPENDED_GUILDS": ""}):
            return await cog.handle_event(
                event, guild, env["members"][gid][actor],
                guild.channels[CHANNELS[0]])

    with patch("core.anti_nuke.is_guild_locked", new=env["fake_locked"]):
        loop = asyncio.get_running_loop()
        t0 = loop.time()
        baseline = await fire(gid_quiet, ACTORS[0], 1000)
        baseline_s = loop.time() - t0
        if not any(d["outcome"] == "executed" for d in baseline):
            violate("setup: baseline event did not execute", baseline)

        async def hot_chain():
            for i in range(hot_events):
                await fire(gid_hot, ACTORS[i % len(ACTORS)], i)

        hot_task = asyncio.create_task(hot_chain())
        await asyncio.sleep(0)
        q0 = loop.time()
        await fire(gid_quiet, ACTORS[1], 1001)
        quiet_s = loop.time() - q0
        hot_done_at = loop.time()
        await hot_task
        hot_total_s = loop.time() - q0
        if quiet_s > baseline_s * 6:
            violate("quiet guild starved behind hot guild",
                    {"quiet_s": quiet_s, "baseline_s": baseline_s})
        if hot_done_at - q0 > hot_total_s * 0.5:
            violate("quiet event did not finish before hot chain drained",
                    {"quiet_s": quiet_s, "hot_total_s": hot_total_s})

        # Same-guild queueing: two events launched together in one guild;
        # the second must wait for the first lock hold.
        ends = []

        async def timed(step):
            start = loop.time()
            await fire(gid_hot, ACTORS[step % len(ACTORS)], 2000 + step)
            ends.append((start, loop.time()))

        await asyncio.gather(timed(0), timed(1))
        ends.sort(key=lambda se: se[1])
        gap = ends[1][1] - ends[0][1]
        if gap < baseline_s * 0.4:
            violate("same-guild second event did not queue behind lock",
                    {"gap": gap, "baseline_s": baseline_s, "ends": ends})
    return {"baseline_s": round(baseline_s, 4),
            "quiet_s": round(quiet_s, 4),
            "hot_total_s": round(hot_total_s, 4),
            "same_guild_gap_s": round(gap, 4),
            "hot_events": hot_events, "op_delay": op_delay}


async def run_m_write_amp(seed=7):
    """DB-op counts per event for healthy fires and denial floods.

    Bounds asserted by the suite (post-fix): no breaker upsert for an
    unchanged (healthy) snapshot, at most one ``get_flow_rule``
    re-read per executed decision (RT3 §19: the executed-rule binding
    re-reads before every action so a mid-fire disable refuses the
    remaining actions — this supersedes the old per-event bound), at
    most one breaker upsert per (rule, event) under a multi-action
    denial.
    """
    env = _mg_setup(seed, [0], rules_per_guild=0)
    rng, db, cog = env["rng"], env["db"], env["cog"]
    gid = MG_GUILD_IDS[0]
    guild = env["guilds"][gid]
    owner = guild.owner_id
    # M-5 (FIX-SEC-CORE): at most one send per fire, so the triple
    # setup uses one send + grant + revoke (all dispatch-executed).
    three_actions = [{"kind": "send_message", "template": "hi",
                      "channel_id": CHANNELS[0]},
                     {"kind": "grant_role", "role_id": ROLES[0]},
                     {"kind": "revoke_role", "role_id": ROLES[0]}]
    db.add_rule(_mg_rule(gid, owner, "wa-single", "voice_join"))
    db.add_rule(_mg_rule(gid, owner, "wa-triple", "member_join",
                         actions=three_actions))

    def violate(msg, ctx=None):
        raise FuzzViolation(msg, seed=seed, step=-1, level="M", context=ctx)

    async def fire(actor, etype, step):
        event = _mg_event(rng, gid, step, actor=actor, etype=etype)
        with patch.dict(os.environ,
                        {"FLOW_ENABLED": "1", "FLOW_SUSPENDED_GUILDS": ""}):
            return await cog.handle_event(
                event, guild, env["members"][gid][actor],
                guild.channels[CHANNELS[0]])

    stats = {}
    with patch("core.anti_nuke.is_guild_locked", new=env["fake_locked"]):
        # Healthy: 10 executed single-action fires, distinct actors.
        db.reset_ops()
        for i, actor in enumerate(ACTORS):
            dec = await fire(actor, "voice_join", i)
            if not any(d["outcome"] == "executed" for d in dec):
                violate("setup: healthy fire did not execute", dec)
        stats["healthy_10_events"] = dict(db.ops)
        # Multi-action execute: one event, three executed decisions.
        db.reset_ops()
        dec = await fire(ACTORS[0], "member_join", 100)
        if sum(1 for d in dec if d["outcome"] == "executed") != 3:
            violate("setup: triple-action fire not fully executed", dec)
        stats["triple_execute_1_event"] = dict(db.ops)
        # Multi-action denial: same actor again inside the interval.
        db.reset_ops()
        dec = await fire(ACTORS[0], "member_join", 101)
        denied = [d for d in dec if d["outcome"] == "denied_rate"]
        if len(denied) != 3:
            violate("setup: triple-action flood not denied per action", dec)
        stats["triple_denial_1_event"] = dict(db.ops)
        stats["triple_denial_decisions"] = len(denied)
    stats["audit_rows_total"] = len(db.audit)
    return stats


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--events", type=int, default=60000,
                        help="Level A events (Level B uses events//25)")
    parser.add_argument("--rules", type=int, default=12)
    parser.add_argument("--level", choices=["A", "B", "M", "both"], default="both")
    parser.add_argument("--guilds", type=int, default=25,
                        help="Level M guild count")
    parser.add_argument("--m-events", type=int, default=120,
                        help="Level M events per guild")
    args = parser.parse_args(argv)
    started = time.time()
    results = []
    if args.level == "M":
        results.append(asyncio.run(run_level_m(
            args.seed, args.guilds, args.m_events)))
    if args.level in ("A", "both"):
        results.append(run_level_a(args.seed, args.events, args.rules))
    if args.level in ("B", "both"):
        results.append(asyncio.run(
            run_level_b(args.seed, max(200, args.events // 25), args.rules)))
    results.append(run_validation_fuzz(args.seed))
    results.append(dict(run_flood_scenario(args.seed), level="F",
                        seed=args.seed))
    results.append(dict(run_cap_scenario(args.seed), level="C",
                        seed=args.seed))
    results.append(dict(run_dryrun_consistency(args.seed), level="D",
                        seed=args.seed))
    print(json.dumps({"results": results,
                      "seconds": round(time.time() - started, 2)},
                     indent=1, default=str))
    print("SOAK_OK", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
