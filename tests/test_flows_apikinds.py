"""FLOW22 API-kinds tests: the five new condition kinds mirrored in
the web graph API (web/api/main.py).

Pins the manager contract — exactly five kinds with exact param
shapes, no others:
  content_has_attachment {} / content_length_at_least {min_chars} /
  hour_in_window {start_hour, end_hour} /
  member_count_at_least {min_count} /
  account_age_days_at_least {min_days}

Catalog advertises all five with param schemas; graph convert/PUT
and plain create accept valid params and reject out-of-range ones;
dry-run previews synthesize the matching facts (attachment
presence, content length, UTC hour, member count, account age) so
a rule can earn its dry-run credit, and fail closed (no dry_run
decision) when a fixture fact is absent/below threshold.

Reuses the test_flows_api / test_flows_graph_api harness (fake
shared DB + panel DB, real JWT, ASGI transport, fake ceiling
facts — live DB/Discord never touched).

These tests pass whether or not core.flows has merged the kinds:
pre-merge the API's bounded FLOW22 fallback validates/evaluates
them; post-merge every path delegates to core. Assertions pin
only the contract shapes and clearly-inside/clearly-outside facts,
never a merged core's private keyword spellings or boundaries.
"""

import os
import sys
import unittest
import uuid
from unittest.mock import patch

import httpx

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_flows_api as base  # noqa: E402
import test_flows_graph_api as gbase  # noqa: E402
from core import flows as flow_core  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import FlowDryRunReq, app  # noqa: E402

GUILD_ID = base.GUILD_ID
USER_ID = base.USER_ID
ROLE_ID = base.ROLE_ID

FIVE_KINDS = [
    "content_has_attachment",
    "content_length_at_least",
    "hour_in_window",
    "member_count_at_least",
    "account_age_days_at_least",
]

# (leaf, event_type, action) — valid shapes per the contract.
VALID_CASES = [
    ({"kind": "content_has_attachment"}, "message_created",
     {"kind": "add_reaction", "emoji": "🔥"}),
    ({"kind": "content_length_at_least", "min_chars": 10}, "message_created",
     {"kind": "add_reaction", "emoji": "🔥"}),
    ({"kind": "hour_in_window", "start_hour": 9, "end_hour": 17},
     "level_up", {"kind": "grant_role", "role_id": ROLE_ID}),
    ({"kind": "member_count_at_least", "min_count": 100}, "member_join",
     {"kind": "grant_role", "role_id": ROLE_ID}),
    ({"kind": "account_age_days_at_least", "min_days": 30}, "member_join",
     {"kind": "grant_role", "role_id": ROLE_ID}),
]

# Out-of-range / malformed params per kind (graph + plain paths).
INVALID_PARAMS = [
    ("content_has_attachment", {"min_chars": 3}),
    ("content_has_attachment", {"literal": "x"}),
    ("content_length_at_least", {}),
    ("content_length_at_least", {"min_chars": 0}),
    ("content_length_at_least", {"min_chars": 2001}),
    ("content_length_at_least", {"min_chars": -5}),
    ("content_length_at_least", {"min_chars": "ten"}),
    ("hour_in_window", {"start_hour": 9}),
    ("hour_in_window", {"end_hour": 17}),
    ("hour_in_window", {"start_hour": -1, "end_hour": 17}),
    ("hour_in_window", {"start_hour": 9, "end_hour": 24}),
    ("hour_in_window", {"start_hour": 9, "end_hour": 9}),
    ("hour_in_window", {"start_hour": 9, "end_hour": 17, "min_chars": 1}),
    ("member_count_at_least", {}),
    ("member_count_at_least", {"min_count": 0}),
    ("member_count_at_least", {"min_count": -1}),
    ("account_age_days_at_least", {}),
    ("account_age_days_at_least", {"min_days": -1}),
]


def _graph_for(leaf, event_type, action):
    params = {k: v for k, v in leaf.items() if k != "kind"}
    action_params = {k: v for k, v in action.items() if k != "kind"}
    return {
        "nodes": [
            {"id": "trigger", "type": "trigger", "kind": event_type,
             "params": {}, "position": {"x": 0, "y": 0}},
            {"id": "when", "type": "condition", "kind": leaf["kind"],
             "params": params, "position": {"x": 280, "y": 0}},
            {"id": "act", "type": "action", "kind": action["kind"],
             "params": action_params, "position": {"x": 560, "y": 0}},
        ],
        "edges": [{"from": "trigger", "to": "when"},
                  {"from": "when", "to": "act"}],
        "name": f"flow22 {leaf['kind']}",
    }


def _seeded_record(leaf, event_type, action, *, state="draft"):
    """Stored-rule record built directly (core validate_rule on a
    pre-merge base would reject the kind; the record shape is the
    DB row shape either way)."""
    record = {
        "id": uuid.uuid4().hex[:32],
        "guild_id": GUILD_ID,
        "name": f"flow22 {leaf['kind']}",
        "event_type": event_type,
        "conditions": [dict(leaf)],
        "actions": [dict(action)],
        "state": state,
        "created_by": USER_ID,
        "owner_role_ids_snapshot": [base.SNAPSHOT_ROLE_ID],
        "tier": "",
        "version": "",
        "cooldown_seconds": 0,
    }
    record["tier"] = flow_core.rule_tier(record)
    record["version"] = flow_core.rule_version(record)
    return record


class TestFlow22ApiKinds(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport,
                                        base_url="http://test")
        self.shared = gbase._GraphFakeSharedDb()
        self.panel = base._PanelFake(user_roles=[base.SNAPSHOT_ROLE_ID])

        async def _fake_conn(*a, **kw):
            return base._FakeDbCtx(self.panel)

        async def _noop_pool():
            return None

        def _fake_ceiling_facts(guild_id, owner_id, actor_id=None):
            return base._make_ceiling_facts(owner_id, None,
                                             actor_id=actor_id)

        self._patchers = [
            patch.object(api_main, "shared_db", self.shared),
            patch.object(api_main, "get_db_connection", _fake_conn),
            patch.object(api_main, "_ensure_shared_db_pool", _noop_pool),
            patch.object(api_main, "_flow_ceiling_facts",
                         _fake_ceiling_facts),
        ]
        for patcher in self._patchers:
            patcher.start()

    async def asyncTearDown(self):
        for patcher in reversed(self._patchers):
            patcher.stop()
        await self.client.aclose()

    def _env(self, **overrides):
        env = {"FLOW_ENABLED": "", "FLOW_SUSPENDED_GUILDS": "",
               "FLOW_CONTENT_TRIGGERS_ENABLED": "1"}
        env.update(overrides)
        return patch.dict(os.environ, env, clear=False)

    async def _seed(self, record):
        await self.shared.create_flow_rule(GUILD_ID, record)
        return record

    # -- catalog -----------------------------------------------------------

    async def test_catalog_advertises_all_five_with_param_schemas(self):
        api_main.ip_request_counts.clear()
        res = await self.client.get(
            f"/api/flows/{GUILD_ID}/catalog",
            headers=base._owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        payload = res.json()
        for kind in FIVE_KINDS:
            self.assertIn(kind, payload["condition_kinds"])
        params = payload["condition_params"]
        self.assertEqual(set(params), set(FIVE_KINDS))
        self.assertEqual(params["content_has_attachment"], {})
        self.assertEqual(
            params["content_length_at_least"],
            {"min_chars": {"type": "int", "min": 1, "max": 2000,
                           "required": True}})
        self.assertEqual(
            set(params["hour_in_window"]), {"start_hour", "end_hour"})
        for hour_param in ("start_hour", "end_hour"):
            self.assertEqual(
                params["hour_in_window"][hour_param],
                {"type": "int", "min": 0, "max": 23, "required": True})
        self.assertEqual(
            set(params["member_count_at_least"]), {"min_count"})
        self.assertEqual(
            params["member_count_at_least"]["min_count"],
            {"type": "int", "min": 1, "max": None, "required": True})
        self.assertEqual(
            set(params["account_age_days_at_least"]), {"min_days"})
        self.assertEqual(
            params["account_age_days_at_least"]["min_days"],
            {"type": "int", "min": 0, "max": None, "required": True})
        # No sixth kind snuck into the advertisement beyond core's own.
        advertised_new = [k for k in payload["condition_kinds"]
                          if k in FIVE_KINDS]
        self.assertEqual(sorted(advertised_new), sorted(FIVE_KINDS))

    # -- graph convert: accept valid / reject out-of-range -----------------

    async def test_graph_convert_accepts_each_kind(self):
        for leaf, event_type, action in VALID_CASES:
            with self.subTest(kind=leaf["kind"]):
                api_main.ip_request_counts.clear()
                res = await self.client.post(
                    f"/api/flows/{GUILD_ID}/graph/convert",
                    json=_graph_for(leaf, event_type, action),
                    headers=base._owner_headers())
                self.assertEqual(res.status_code, 200, res.text)
                rule = res.json()["rule"]
                self.assertEqual(rule["conditions"], [leaf])
                self.assertEqual(rule["state"], "draft")
                # Stored graph round-trips with the true kind/params.
                res = await self.client.get(
                    f"/api/flows/{GUILD_ID}/{rule['id']}/graph",
                    headers=base._owner_headers())
                self.assertEqual(res.status_code, 200, res.text)
                self.assertEqual(res.json()["source"], "stored")
                nodes = {n["id"]: n for n in res.json()["graph"]["nodes"]}
                self.assertEqual(nodes["when"]["kind"], leaf["kind"])
                self.assertEqual(
                    nodes["when"]["params"],
                    {k: v for k, v in leaf.items() if k != "kind"})

    async def test_graph_convert_rejects_out_of_range_params(self):
        for kind, params in INVALID_PARAMS:
            with self.subTest(kind=kind, params=params):
                api_main.ip_request_counts.clear()
                leaf = {"kind": kind, **params}
                res = await self.client.post(
                    f"/api/flows/{GUILD_ID}/graph/convert",
                    json=_graph_for(leaf, "message_created",
                                    {"kind": "add_reaction",
                                     "emoji": "🔥"}),
                    headers=base._owner_headers())
                self.assertEqual(res.status_code, 400, res.text)
                self.assertEqual(
                    await self.shared.count_flow_rules(GUILD_ID), 0)
        # Bool params never coerce into a valid threshold (graph path
        # carries raw params, so this pins the fallback/core check).
        api_main.ip_request_counts.clear()
        res = await self.client.post(
            f"/api/flows/{GUILD_ID}/graph/convert",
            json=_graph_for({"kind": "content_length_at_least",
                             "min_chars": True},
                            "message_created",
                            {"kind": "add_reaction", "emoji": "🔥"}),
            headers=base._owner_headers())
        self.assertEqual(res.status_code, 400, res.text)

    async def test_graph_put_accepts_kind_and_rejects_bad_params(self):
        record = await self._seed(base._seeded_rule())
        leaf, event_type, action = VALID_CASES[2]  # hour_in_window
        api_main.ip_request_counts.clear()
        res = await self.client.put(
            f"/api/flows/{GUILD_ID}/{record['id']}/graph",
            json=_graph_for(leaf, event_type, action),
            headers=base._owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["rule"]["conditions"], [leaf])
        # A bad-params PUT leaves the stored rule untouched.
        before = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        bad = _graph_for({"kind": "hour_in_window", "start_hour": 9,
                          "end_hour": 24}, event_type, action)
        res = await self.client.put(
            f"/api/flows/{GUILD_ID}/{record['id']}/graph",
            json=bad, headers=base._owner_headers())
        self.assertEqual(res.status_code, 400, res.text)
        after = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(after, before)

    # -- plain create: accept valid / reject out-of-range ------------------

    async def test_plain_create_accepts_each_kind(self):
        for leaf, event_type, action in VALID_CASES:
            with self.subTest(kind=leaf["kind"]):
                api_main.ip_request_counts.clear()
                # grant_role for every kind here: the plain action
                # model drops add_reaction's emoji (a pre-existing
                # web shaping gap unrelated to FLOW22), and the
                # condition accept/reject is what is pinned.
                body = {"name": f"plain {leaf['kind']}",
                        "event_type": event_type,
                        "conditions": [leaf],
                        "actions": [{"kind": "grant_role",
                                     "role_id": ROLE_ID}]}
                res = await self.client.post(
                    f"/api/flows/{GUILD_ID}", json=body,
                    headers=base._owner_headers())
                self.assertEqual(res.status_code, 200, res.text)
                self.assertEqual(res.json()["rule"]["conditions"], [leaf])

    async def test_plain_create_rejects_out_of_range_params(self):
        for kind, params in INVALID_PARAMS:
            with self.subTest(kind=kind, params=params):
                api_main.ip_request_counts.clear()
                body = {"name": "bad", "event_type": "message_created",
                        "conditions": [{"kind": kind, **params}],
                        "actions": [{"kind": "grant_role",
                                     "role_id": ROLE_ID}]}
                res = await self.client.post(
                    f"/api/flows/{GUILD_ID}", json=body,
                    headers=base._owner_headers())
                # Transport may reject a stray field with 422 on the
                # plain model; range failures are core's stable 400.
                self.assertIn(res.status_code, (400, 422), res.text)
                self.assertEqual(
                    await self.shared.count_flow_rules(GUILD_ID), 0)

    async def test_content_context_kinds_require_message_created(self):
        # Core restricts the two message-context kinds to a
        # message_created trigger; the plain and graph paths reject
        # them anywhere else (400) before and after core merges.
        api_main.ip_request_counts.clear()
        body = {"name": "wrong trigger",
                "event_type": "level_up",
                "conditions": [{"kind": "content_length_at_least",
                                "min_chars": 10}],
                "actions": [{"kind": "grant_role", "role_id": ROLE_ID}]}
        res = await self.client.post(
            f"/api/flows/{GUILD_ID}", json=body,
            headers=base._owner_headers())
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(await self.shared.count_flow_rules(GUILD_ID), 0)
        res = await self.client.post(
            f"/api/flows/{GUILD_ID}/graph/convert",
            json=_graph_for({"kind": "content_has_attachment"},
                            "level_up",
                            {"kind": "grant_role", "role_id": ROLE_ID}),
            headers=base._owner_headers())
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(await self.shared.count_flow_rules(GUILD_ID), 0)

    # -- synthetic preview facts (unit) ------------------------------------

    def test_synthetic_event_carries_new_facts(self):
        record = _seeded_record(
            {"kind": "content_length_at_least", "min_chars": 12},
            "message_created", {"kind": "add_reaction", "emoji": "🔥"})
        event = api_main._flow_synthetic_event(
            record, GUILD_ID, USER_ID, FlowDryRunReq())
        self.assertEqual(event["content_length"], 12)
        self.assertIsNone(event["has_attachment"])
        self.assertIsNone(event["utc_hour"])
        self.assertIsNone(event["member_count"])
        self.assertIsNone(event["account_age_days"])

        record = _seeded_record(
            {"kind": "hour_in_window", "start_hour": 22, "end_hour": 6},
            "level_up", {"kind": "grant_role", "role_id": ROLE_ID})
        record["conditions"].append(
            {"kind": "member_count_at_least", "min_count": 250})
        record["conditions"].append(
            {"kind": "account_age_days_at_least", "min_days": 90})
        event = api_main._flow_synthetic_event(
            record, GUILD_ID, USER_ID, FlowDryRunReq())
        self.assertEqual(event["utc_hour"], 22)
        self.assertEqual(event["member_count"], 250)
        self.assertEqual(event["account_age_days"], 90)

        record = _seeded_record(
            {"kind": "content_has_attachment"}, "message_created",
            {"kind": "add_reaction", "emoji": "🔥"})
        event = api_main._flow_synthetic_event(
            record, GUILD_ID, USER_ID, FlowDryRunReq())
        self.assertIs(event["has_attachment"], True)
        self.assertEqual(event["attachment_count"], 1)
        # Fixture override wins (previewing other branches).
        event = api_main._flow_synthetic_event(
            record, GUILD_ID, USER_ID,
            FlowDryRunReq(values={"has_attachment": False}))
        self.assertIs(event["has_attachment"], False)
        self.assertEqual(event["attachment_count"], 0)

    # -- dry-run truth per kind (fake-facts harness) -----------------------

    async def _dry_run(self, record, body=None):
        api_main.ip_request_counts.clear()
        with self._env(FLOW_ENABLED="1"):
            return await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run",
                json=body or {}, headers=base._owner_headers())

    async def test_dry_run_truth_per_kind(self):
        # (leaf, event, action, failing fixture, passing fixture=None)
        cases = [
            ({"kind": "content_has_attachment"}, "message_created",
             {"kind": "add_reaction", "emoji": "🔥"},
             {"values": {"has_attachment": False}}),
            ({"kind": "content_length_at_least", "min_chars": 10},
             "message_created",
             {"kind": "add_reaction", "emoji": "🔥"},
             {"values": {"content_length": 3}}),
            ({"kind": "hour_in_window", "start_hour": 9, "end_hour": 17},
             "level_up", {"kind": "grant_role", "role_id": ROLE_ID},
             {"values": {"utc_hour": 3}}),
            ({"kind": "member_count_at_least", "min_count": 100},
             "member_join", {"kind": "grant_role", "role_id": ROLE_ID},
             {"values": {"member_count": 42}}),
            ({"kind": "account_age_days_at_least", "min_days": 30},
             "member_join", {"kind": "grant_role", "role_id": ROLE_ID},
             {"values": {"account_age_days": 2}}),
        ]
        for leaf, event_type, action, failing in cases:
            with self.subTest(kind=leaf["kind"]):
                record = await self._seed(
                    _seeded_record(leaf, event_type, action))
                # Default synthesized facts satisfy the rule itself.
                res = await self._dry_run(record)
                self.assertEqual(res.status_code, 200, res.text)
                outcomes = [d["outcome"] for d in res.json()["decisions"]]
                self.assertIn("dry_run", outcomes, res.text)
                self.assertTrue(res.json()["ceiling_verified"])
                # A below-threshold fixture fails closed: no credit.
                res = await self._dry_run(record, failing)
                self.assertEqual(res.status_code, 200, res.text)
                outcomes = [d["outcome"] for d in res.json()["decisions"]]
                self.assertNotIn("dry_run", outcomes, res.text)
                self.assertNotIn("executed", outcomes)

    async def test_dry_run_missing_fact_fails_closed(self):
        # Explicit None fixture = fact unavailable: a positive
        # content_length rule must not earn a dry-run credit.
        record = await self._seed(_seeded_record(
            {"kind": "content_length_at_least", "min_chars": 10},
            "message_created", {"kind": "add_reaction", "emoji": "🔥"}))
        res = await self._dry_run(
            record, {"values": {"content_length": None}})
        self.assertEqual(res.status_code, 200, res.text)
        outcomes = [d["outcome"] for d in res.json()["decisions"]]
        self.assertNotIn("dry_run", outcomes, res.text)

    async def test_graph_dry_run_with_new_kind(self):
        record = await self._seed(base._seeded_rule())
        leaf, event_type, action = VALID_CASES[3]  # member_count
        api_main.ip_request_counts.clear()
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/graph/dry-run",
                json={"graph": _graph_for(leaf, event_type, action)},
                headers=base._owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        outcomes = [d["outcome"] for d in res.json()["decisions"]]
        self.assertIn("dry_run", outcomes, res.text)
        self.assertTrue(res.json()["graph_applied"])


if __name__ == "__main__":
    unittest.main()
