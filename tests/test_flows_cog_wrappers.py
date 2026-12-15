"""Flow4 coverage pins for the Commands/flows.py cog wrappers.

The flow3 audit (main @ ab87ac8) measured ``Commands/flows.py`` as the
thinnest surface: the enable/disable locked bodies, the ekle/liste/
son/istatistik prefix commands and most ``parse_add_rest`` branches
had never run under the flow-test subset. These tests exercise the
main and denial paths of those wrappers through the same in-memory
FakeDB / fake-ctx patterns as test_flows_ux_audit.py and
test_flows_impl1.py. Test-only: no product code is changed.
"""
import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "3001"
MANAGER_ID = 1002
GUILD_OWNER_ID = 9999
ROLE_ID = "4003"
ELEVATED_ROLE_ID = "4004"
CHANNEL_ID = "2002"
GENERAL_CHANNEL_ID = "2003"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "manage_nicknames": False, "add_reactions": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def load_locale(lang="tr"):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"), encoding="utf-8") as fh:
        return json.load(fh)["flows"]


TR = load_locale()


def make_guild(*, owner_moderate=True, owner_manage_roles=True):
    role = SimpleNamespace(id=int(ROLE_ID), name="Üye", position=1, permissions=perms())
    elevated = SimpleNamespace(
        id=int(ELEVATED_ROLE_ID), name="Yönetici", position=5,
        permissions=perms(administrator=True))
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="duyurular")
    general = SimpleNamespace(id=int(GENERAL_CHANNEL_ID), name="general")
    channel.permissions_for = lambda member: perms(send_messages=True, view_channel=True)
    general.permissions_for = lambda member: perms(send_messages=True, view_channel=True)
    manager = SimpleNamespace(
        id=MANAGER_ID, bot=False, display_name="Manager", roles=[role],
        top_role=SimpleNamespace(position=20),
        guild_permissions=perms(
            manage_guild=True,
            manage_roles=owner_manage_roles,
            moderate_members=owner_moderate,
            manage_nicknames=True, send_messages=True, view_channel=True))
    owner = SimpleNamespace(
        id=GUILD_OWNER_ID, bot=False, display_name="GuildOwner", roles=[role],
        top_role=SimpleNamespace(position=30), guild_permissions=perms(manage_guild=True))
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=GUILD_OWNER_ID,
        roles=[role, elevated], channels=[channel, general],
        members=[manager, owner],
        me=SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(
                manage_roles=True, moderate_members=True, send_messages=True,
                view_channel=True, manage_nicknames=True, add_reactions=True)))
    guild.get_role = lambda rid: {ROLE_ID: role, ELEVATED_ROLE_ID: elevated}.get(str(rid))
    guild.get_channel = lambda cid: {CHANNEL_ID: channel, GENERAL_CHANNEL_ID: general}.get(str(cid))
    guild.get_member = lambda mid: {str(MANAGER_ID): manager, str(GUILD_OWNER_ID): owner}.get(str(mid))
    guild._role = role
    guild._elevated = elevated
    guild._manager = manager
    return guild


class FakeDB:
    """In-memory flow DB covering every accessor the cog wrappers use."""

    def __init__(self, rules=(), executions=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.executions = [dict(e) for e in executions]
        self.created = []
        self.updated = []
        self.dry_runs = {}          # rule_id -> count (else counted from executions)
        self.count_override = None  # sentinel: None = count live rules
        self._count_sentinel = object()
        self.count_override = self._count_sentinel
        self.fail_count = False
        self.fail_get_rules = False
        self.return_none_rules = False
        self.fail_by_name = False
        self.fail_create = False
        self.fail_update = False
        self.fail_counters = False
        self.fail_recent = False
        self.recent_limits = []

    async def count_flow_rules(self, guild_id, states=None):
        if self.fail_count:
            raise RuntimeError("count failed")
        if self.count_override is not self._count_sentinel:
            return self.count_override
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r.get("state") in states]
        return len(rows)

    async def get_flow_rules(self, guild_id, states=None):
        if self.fail_get_rules:
            raise RuntimeError("get rules failed")
        if self.return_none_rules:
            return None
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r.get("state") in states]
        return [dict(r) for r in rows]

    async def get_flow_rule_by_name(self, guild_id, name):
        if self.fail_by_name:
            raise RuntimeError("by-name failed")
        for row in self.rules.values():
            if row.get("name") == name:
                return dict(row)
        return None

    async def create_flow_rule(self, guild_id, record):
        if self.fail_create:
            raise RuntimeError("create failed")
        self.created.append(dict(record))
        self.rules[record["id"]] = dict(record)

    async def update_flow_rule(self, guild_id, rule_id, record):
        if self.fail_update:
            raise RuntimeError("update failed")
        self.updated.append((str(rule_id), dict(record)))
        self.rules[str(rule_id)] = dict(record)

    async def delete_flow_rule(self, guild_id, rule_id):
        return self.rules.pop(str(rule_id), None) is not None

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        if str(rule_id) in self.dry_runs:
            return self.dry_runs[str(rule_id)]
        return sum(
            1 for e in self.executions
            if e.get("outcome") == "dry_run" and str(e.get("rule_id")) == str(rule_id))

    async def record_flow_execution(self, guild_id, row):
        self.executions.append(dict(row))

    async def get_recent_flow_executions(self, guild_id, limit=10, rule_id=None):
        if self.fail_recent:
            raise RuntimeError("recent failed")
        self.recent_limits.append(limit)
        rows = list(reversed(self.executions))
        if rule_id:
            rows = [r for r in rows if str(r.get("rule_id")) == str(rule_id)]
        return rows[:fc.clamp_recent_limit(limit)]

    async def get_flow_rule_counters(self, guild_id, rule_id=None):
        if self.fail_counters:
            raise RuntimeError("counters failed")
        grouped = {}
        for row in self.executions:
            if rule_id and str(row.get("rule_id")) != str(rule_id):
                continue
            key = (row.get("rule_id"), row.get("outcome"), row.get("reason_code"))
            entry = grouped.setdefault(key, {
                "rule_id": key[0], "outcome": key[1], "reason_code": key[2],
                "n": 0, "last_at": row.get("created_at")})
            entry["n"] += 1
            stamp = row.get("created_at")
            if stamp and (entry["last_at"] is None or str(stamp) > str(entry["last_at"])):
                entry["last_at"] = stamp
        return list(grouped.values())


def make_rule(**overrides):
    rule = {
        "id": "rule-1", "name": "L15", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        "state": "testing", "created_by": str(MANAGER_ID),
        "owner_role_ids_snapshot": [ROLE_ID], "tier": "L1",
        "version": "v1", "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def make_ctx(db, guild=None, sent=None, *, manage=True):
    sent = [] if sent is None else sent
    guild = make_guild() if guild is None else guild

    async def _send(*args, **kwargs):
        sent.append((args, kwargs))

    ctx = SimpleNamespace(
        guild=guild,
        author=SimpleNamespace(
            id=MANAGER_ID, bot=False, display_name="Manager", roles=[],
            guild_permissions=perms(manage_guild=manage)),
        bot=SimpleNamespace(db=db), send=_send, channel=guild.channels[0])
    return ctx, sent


def sent_text(sent):
    parts = []
    for args, kwargs in sent:
        if args and args[0]:
            parts.append(str(args[0]))
        embed = kwargs.get("embed")
        if embed is not None:
            parts.append(embed.title or "")
            parts.append(embed.description or "")
    return "\n".join(parts)


def cog_and_ctx(db, guild=None, *, manage=True):
    cog = Flows(SimpleNamespace(db=db))
    ctx, sent = make_ctx(db, guild, manage=manage)
    return cog, ctx, sent


# ---------------------------------------------------------------------------
# parse_add_rest branches
# ---------------------------------------------------------------------------

class TestParseAddRestBranches(unittest.TestCase):
    def parse(self, rest, guild=None):
        return parse_add_rest(rest, guild_id=GUILD_ID, guild=guild or make_guild())

    def test_empty_rest_is_missing_name(self):
        for rest in ("", "   ", None):
            data, reason = self.parse(rest)
            self.assertIsNone(data)
            self.assertEqual(reason, "missing_name")

    def test_bad_name_empty_and_too_long(self):
        data, reason = self.parse("| on=level_up | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "bad_name"))
        data, reason = self.parse(
            "x" * 65 + " | on=level_up | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "bad_name"))

    def test_missing_event_and_missing_action(self):
        data, reason = self.parse("X | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "missing_event"))
        data, reason = self.parse("X | on=level_up")
        self.assertEqual((data, reason), (None, "missing_action"))

    def test_bad_level_and_valid_level(self):
        data, reason = self.parse(
            "X | on=level_up | min_level=abc | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "bad_level"))
        data, reason = self.parse(
            "X | on=level_up | min_level=7 | action=grant_xp amount=5")
        self.assertEqual(reason, "")
        self.assertEqual(data["conditions"], [{"kind": "level_at_least", "level": 7}])

    def test_has_role_and_lacks_role_good_and_bad(self):
        data, reason = self.parse(
            "X | on=voice_join | has_role=Üye | lacks_role=<@&4003> | "
            "action=grant_xp amount=5")
        self.assertEqual(reason, "")
        kinds = [c["kind"] for c in data["conditions"]]
        self.assertEqual(kinds, ["actor_has_role", "actor_lacks_role"])
        for cond in ("has_role=Yok", "lacks_role=Yok", "has_role="):
            data, reason = self.parse(
                f"X | on=voice_join | {cond} | action=grant_xp amount=5")
            self.assertEqual((data, reason), (None, "bad_role"), cond)
        # An id equal to the guild id is never a role.
        data, reason = self.parse(
            f"X | on=voice_join | has_role=<@&{GUILD_ID}> | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "bad_role"))

    def test_channel_is_and_kanal_alias(self):
        for segment in ("channel_is=duyurular", "kanal=<#2002>", "channel_is=@duyurular"):
            data, reason = self.parse(
                f"X | on=voice_join | {segment} | action=grant_xp amount=5")
            self.assertEqual(reason, "", segment)
            self.assertEqual(data["conditions"][0],
                             {"kind": "channel_is", "channel_id": CHANNEL_ID})
        data, reason = self.parse(
            "X | on=voice_join | channel_is=yokboyle | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "bad_channel"))

    def test_cooldown_bounds(self):
        for bad in ("cooldown=abc", "cooldown=-1", "cooldown=86401"):
            data, reason = self.parse(
                f"X | on=voice_join | {bad} | action=grant_xp amount=5")
            self.assertEqual((data, reason), (None, "bad_cooldown"), bad)
        for good, expected in (("cooldown=0", 0), ("cooldown=3600", 3600), ("cooldown=86400", 86400)):
            data, reason = self.parse(
                f"X | on=voice_join | {good} | action=grant_xp amount=5")
            self.assertEqual(reason, "", good)
            self.assertEqual(data["cooldown_seconds"], expected)

    def test_unknown_option_and_empty_segments_skipped(self):
        data, reason = self.parse(
            "X | on=voice_join | bilinmeyen=1 | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "unknown_option"))
        data, reason = self.parse(
            "X || on=voice_join |  | action=send_message text=selam |")
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["template"], "selam")

    def test_case_insensitive_prefixes_and_stray_tokens(self):
        data, reason = self.parse(
            "X | ON=LEVEL_UP | MIN_LEVEL=5 | ACTION=SEND_MESSAGE stray text=Merhaba")
        self.assertEqual(reason, "")
        self.assertEqual(data["event_type"], "level_up")
        self.assertEqual(data["actions"][0]["template"], "Merhaba")

    def test_multiple_actions_accumulate(self):
        data, reason = self.parse(
            "X | on=level_up | action=grant_xp amount=10 | action=grant_coins amount=20")
        self.assertEqual(reason, "")
        self.assertEqual([a["kind"] for a in data["actions"]], ["grant_xp", "grant_coins"])
        self.assertEqual([a["amount"] for a in data["actions"]], [10, 20])

    def test_send_message_channel_and_bad_template(self):
        data, reason = self.parse(
            "X | on=voice_join | action=send_message channel=general text=hi {user}")
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["channel_id"], GENERAL_CHANNEL_ID)
        for rest in ("X | on=voice_join | action=send_message",
                     "X | on=voice_join | action=send_message text="):
            data, reason = self.parse(rest)
            self.assertEqual((data, reason), (None, "bad_template"), rest)

    def test_grant_and_revoke_role_bad_and_guild_id(self):
        for kind in ("grant_role", "revoke_role"):
            data, reason = self.parse(f"X | on=level_up | action={kind} role=Üye")
            self.assertEqual(reason, "")
            self.assertEqual(data["actions"][0], {"kind": kind, "role_id": ROLE_ID})
            data, reason = self.parse(f"X | on=level_up | action={kind} role=Yok")
            self.assertEqual((data, reason), (None, "bad_role"))
            data, reason = self.parse(
                f"X | on=level_up | action={kind} role=<@&{GUILD_ID}>")
            self.assertEqual((data, reason), (None, "bad_role"))

    def test_timeout_minutes_bounds_and_aliases(self):
        for bad in ("action=timeout", "action=timeout minutes=0",
                    "action=timeout minutes=61", "action=timeout minutes=abc"):
            data, reason = self.parse(f"X | on=voice_leave | {bad}")
            self.assertEqual((data, reason), (None, "bad_minutes"), bad)
        for token in ("action=timeout minutes=60", "action=timeout_member minutes=1"):
            data, reason = self.parse(f"X | on=voice_leave | {token}")
            self.assertEqual(reason, "", token)
            self.assertEqual(data["actions"][0]["kind"], "timeout_member")

    def test_untimeout_aliases(self):
        for token in ("untimeout", "untimeout_member"):
            data, reason = self.parse(f"X | on=voice_leave | action={token}")
            self.assertEqual(reason, "", token)
            self.assertEqual(data["actions"][0], {"kind": "untimeout_member"})

    def test_add_reaction_emoji_validation(self):
        data, reason = self.parse(
            "X | on=voice_join | action=add_reaction emoji=🔥 channel=general")
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["kind"], "add_reaction")
        self.assertEqual(data["actions"][0]["channel_id"], GENERAL_CHANNEL_ID)
        for bad in ("action=add_reaction", "action=reaction emoji=x",
                    "action=react emoji=@everyone"):
            data, reason = self.parse(f"X | on=voice_join | {bad}")
            self.assertEqual((data, reason), (None, "bad_emoji"), bad)

    def test_set_nickname_template(self):
        data, reason = self.parse(
            "X | on=member_join | action=set_nickname text={user}")
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["template"], "{user}")
        data, reason = self.parse("X | on=member_join | action=nickname")
        self.assertEqual((data, reason), (None, "bad_template"))

    def test_reward_amount_bounds_and_aliases(self):
        for bad in ("action=grant_xp amount=0", "action=xp amount=1001",
                    "action=grant_xp amount=abc", "action=grant_coins amount=10001",
                    "action=coins amount=-5"):
            data, reason = self.parse(f"X | on=level_up | {bad}")
            self.assertEqual((data, reason), (None, "bad_amount"), bad)
        for token, kind, amount in (("action=xp amount=1000", "grant_xp", 1000),
                                    ("action=coins amount=10000", "grant_coins", 10000)):
            data, reason = self.parse(f"X | on=level_up | {token}")
            self.assertEqual(reason, "", token)
            self.assertEqual(data["actions"][0], {"kind": kind, "amount": amount})

    def test_unknown_action_not_allowlisted(self):
        data, reason = self.parse("X | on=voice_join | action=ban_member")
        self.assertEqual((data, reason), (None, "action_not_allowlisted"))

    def test_extract_id_guild_channel_lookup_failure(self):
        # A digit token no role/channel matches, and get_channel raises:
        # _extract_id must swallow and report no id -> bad_role.
        guild = make_guild()

        def _exploding(cid):
            raise RuntimeError("lookup exploded")

        guild.get_channel = _exploding
        data, reason = parse_add_rest(
            "X | on=level_up | action=grant_role role=7777",
            guild_id=GUILD_ID, guild=guild)
        self.assertEqual((data, reason), (None, "bad_role"))


# ---------------------------------------------------------------------------
# akis_ekle
# ---------------------------------------------------------------------------

class TestAkisEkleWrappers(unittest.TestCase):
    GOOD = "YENI | on=voice_join | cooldown=60 | action=send_message text=hos geldin {user}"

    def test_denied_without_manager(self):
        cog, ctx, sent = cog_and_ctx(FakeDB(), manage=False)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertEqual(len(cog.bot.db.rules), 0)
        self.assertIn(TR["no_permission"], sent_text(sent))

    def test_denied_without_db(self):
        cog = Flows(SimpleNamespace(db=None))
        ctx, sent = make_ctx(None)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertIn(TR["db_unavailable"], sent_text(sent))

    def test_parse_failure_sends_locale_sentence(self):
        cog, ctx, sent = cog_and_ctx(FakeDB())
        run(cog.akis_ekle.callback(
            cog, ctx, rest="LV | on=level_up | action=grant_role role=Yok"))
        self.assertIn(TR["bad_role"], sent_text(sent))
        self.assertEqual(len(cog.bot.db.rules), 0)

    def test_validate_failure_sends_invalid_rule(self):
        # Parser integration: a bad event now sends the localized
        # bad_event sentence (naming the valid events), not the
        # generic invalid_rule(reason) code line.
        cog, ctx, sent = cog_and_ctx(FakeDB())
        run(cog.akis_ekle.callback(
            cog, ctx, rest="X | on=bogus_event | action=send_message text=hi"))
        self.assertIn(TR["bad_event"], sent_text(sent))
        self.assertEqual(len(cog.bot.db.rules), 0)

    def test_rule_cap_when_count_at_max_and_on_count_error(self):
        db = FakeDB()
        db.count_override = fc.MAX_RULES_PER_GUILD
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertIn(TR["rule_cap"], sent_text(sent))
        self.assertEqual(db.created, [])

        db2 = FakeDB()
        db2.fail_count = True  # fail-closed: treated as at-cap
        cog2, ctx2, sent2 = cog_and_ctx(db2)
        run(cog2.akis_ekle.callback(cog2, ctx2, rest=self.GOOD))
        self.assertIn(TR["rule_cap"], sent_text(sent2))
        self.assertEqual(db2.created, [])

    def test_create_success_record_shape(self):
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertEqual(len(db.created), 1)
        record = db.created[0]
        self.assertEqual(record["name"], "YENI")
        self.assertEqual(record["state"], "draft")
        self.assertEqual(record["tier"], "L0")
        self.assertEqual(record["cooldown_seconds"], 60)
        self.assertTrue(record["version"])
        self.assertIn("YENI", sent_text(sent))

    def test_create_stamps_creator_snapshot_at_create(self):
        # MOD-DEADLOCK (persona-p4): the non-owner manager's live
        # roles (guild.get_member facts, the same source enable
        # restamps from) are stamped at create, and the content
        # version binds that stamped snapshot.
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertEqual(len(db.created), 1)
        record = db.created[0]
        self.assertEqual(record["created_by"], str(MANAGER_ID))
        self.assertNotEqual(str(MANAGER_ID), str(GUILD_OWNER_ID))
        self.assertEqual(record["owner_role_ids_snapshot"], [ROLE_ID])
        self.assertEqual(record["version"], fc.rule_version(record))

    def test_moderator_l0_send_test_then_enable(self):
        # persona-p4 deadlock regression: a non-guild-owner manager
        # creates an L0 send rule; with the create-time snapshot the
        # dry-run ceiling passes RT3-01 (no ceiling_owner_lost),
        # the draft promotes to testing, and enable succeeds with
        # the enable-time restamp.
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        record = db.created[0]
        self.assertEqual(record["tier"], "L0")
        self.assertEqual(record["owner_role_ids_snapshot"], [ROLE_ID])
        ctx2, sent2 = make_ctx(db)
        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}, clear=False):
            run(cog.akis_test.callback(cog, ctx2, name="YENI"))
        text2 = sent_text(sent2)
        self.assertNotIn("ceiling_owner_lost", text2)
        self.assertEqual(db.rules[record["id"]]["state"], "testing")
        ctx3, sent3 = make_ctx(db)
        run(cog.akis_enable.callback(cog, ctx3, rest="YENI"))
        stored = db.rules[record["id"]]
        self.assertEqual(stored["state"], "enabled")
        self.assertEqual(stored["owner_role_ids_snapshot"], [ROLE_ID])
        self.assertIn(TR["enabled_ok"].format(name="YENI", tier="L0"),
                      sent_text(sent3))

    def test_moderator_l1_grant_role_test_then_enable(self):
        # L1 moderator path: create stamps the snapshot, dry-run
        # passes the role ceiling, enable restamps + goes live.
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(
            cog, ctx,
            rest=f"ROL | on=level_up | action=grant_role role={ROLE_ID}"))
        self.assertEqual(len(db.created), 1)
        record = db.created[0]
        self.assertEqual(record["tier"], "L1")
        self.assertEqual(record["owner_role_ids_snapshot"], [ROLE_ID])
        self.assertEqual(record["version"], fc.rule_version(record))
        ctx2, sent2 = make_ctx(db)
        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}, clear=False):
            run(cog.akis_test.callback(cog, ctx2, name="ROL"))
        self.assertNotIn("ceiling_owner_lost", sent_text(sent2))
        self.assertEqual(db.rules[record["id"]]["state"], "testing")
        ctx3, sent3 = make_ctx(db)
        run(cog.akis_enable.callback(cog, ctx3, rest="ROL"))
        stored = db.rules[record["id"]]
        self.assertEqual(stored["state"], "enabled")
        self.assertEqual(stored["owner_role_ids_snapshot"], [ROLE_ID])

    def test_enable_tampered_empty_snapshot_no_live_owner_denied(self):
        # RT3-01 at enable (bot): a tampered empty snapshot whose
        # creator no longer resolves live restamps to [] and the
        # enable ceiling loop fails closed — never enabled.
        rule = make_rule(
            state="testing",
            actions=[{"kind": "send_message", "template": "hi"}],
            owner_role_ids_snapshot=[])
        db = FakeDB(rules=[rule])
        db.dry_runs["rule-1"] = 1
        guild = make_guild()
        _real_get_member = guild.get_member
        guild.get_member = lambda mid: (
            None if str(mid) == str(MANAGER_ID) else _real_get_member(mid))
        cog, ctx, sent = cog_and_ctx(db, guild)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")
        self.assertIn(
            TR["enable_denied"].format(reason="ceiling_owner_lost"),
            sent_text(sent))

    def test_create_survives_sibling_listing_failure(self):
        db = FakeDB()
        db.fail_get_rules = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertEqual(len(db.created), 1)

    def test_create_survives_by_name_lookup_failure(self):
        db = FakeDB()
        db.fail_by_name = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertEqual(len(db.created), 1)

    def test_cycle_rejected(self):
        # grant_xp on level_up emits level_up: a self-loop the static
        # cycle check must reject at save time.
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(
            cog, ctx,
            rest="LOOP | on=level_up | action=grant_xp amount=10"))
        self.assertEqual(db.created, [])
        # cycle_rejected template with the (random) record id repeated.
        self.assertTrue(sent_text(sent).startswith(
            TR["cycle_rejected"].split("{cycle}")[0]))
        # Persona-p3 D1: the rejection names the rule, never its raw
        # hex id.
        text = sent_text(sent)
        self.assertIn("LOOP", text)
        self.assertNotRegex(text, r"\b[0-9a-f]{32}\b")

    def test_canonical_content_rule_saves_and_enables(self):
        # Persona-p3 D1/S02: the rule the surfaces teach —
        # message_created + content_word + send_message — must save
        # (not rejected as a self-loop) and then enable.
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(
            cog, ctx,
            rest="SOS | on=message_created | content_word=help | "
                 "action=send_message text=help is coming"))
        self.assertEqual(len(db.created), 1)
        self.assertNotIn(TR["cycle_rejected"].split("{cycle}")[0],
                         sent_text(sent))
        record = db.created[0]
        self.assertEqual(record["event_type"], "message_created")
        self.assertEqual(record["conditions"],
                         [{"kind": "content_word", "literal": "help"}])
        # Simulate the successful test step, then enable for real.
        db.rules[record["id"]]["state"] = "testing"
        db.dry_runs[record["id"]] = 1
        ctx2, sent2 = make_ctx(db)
        run(cog.akis_enable.callback(cog, ctx2, rest="SOS"))
        self.assertEqual(db.rules[record["id"]]["state"], "enabled")
        self.assertIn(TR["enabled_ok"].format(name="SOS", tier="L0"),
                      sent_text(sent2))

    def test_true_cycle_A_B_A_rejected_at_save_with_names(self):
        # A (plain message_created -> grant_xp emits level_up) and
        # B (level_up -> send_message emits message_created) form a
        # true cycle: saving the second rule is rejected, naming
        # both rules — with no raw hex ids in the message.
        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(
            cog, ctx,
            rest="BBB | on=level_up | action=send_message text=hi"))
        self.assertEqual(len(db.created), 1)
        ctx2, sent2 = make_ctx(db)
        run(cog.akis_ekle.callback(
            cog, ctx2,
            rest="AAA | on=message_created | action=grant_xp amount=10"))
        self.assertEqual(len(db.created), 1)
        text = sent_text(sent2)
        self.assertTrue(text.startswith(
            TR["cycle_rejected"].split("{cycle}")[0]))
        self.assertIn("AAA", text)
        self.assertIn("BBB", text)
        self.assertNotRegex(text, r"\b[0-9a-f]{32}\b")
        rejected_id = db.created[0]["id"]
        self.assertNotIn(rejected_id, text)

    def test_create_db_failure_sends_db_unavailable(self):
        db = FakeDB()
        db.fail_create = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        self.assertIn(TR["db_unavailable"], sent_text(sent))
        self.assertEqual(len(db.rules), 0)

    def test_unknown_parser_reason_falls_back_to_invalid_rule(self):
        # Defensive fallback (L1293): a reason key with no locale
        # sentence must render invalid_rule, never the raw flows.* key.
        from unittest.mock import patch as _patch

        db = FakeDB()
        cog, ctx, sent = cog_and_ctx(db)
        with _patch("Commands.flows.parse_add_rest",
                    return_value=(None, "no_such_reason_xyz")):
            run(cog.akis_ekle.callback(cog, ctx, rest=self.GOOD))
        text = sent_text(sent)
        self.assertIn(
            TR["invalid_rule"].format(reason="no_such_reason_xyz"), text)
        self.assertNotIn("flows.no_such_reason_xyz", text)
        self.assertEqual(db.created, [])


# ---------------------------------------------------------------------------
# akis_liste
# ---------------------------------------------------------------------------

class TestAkisListeWrappers(unittest.TestCase):
    def test_denied_without_manager_and_without_db(self):
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()]), manage=False)
        run(cog.akis_liste.callback(cog, ctx))
        self.assertIn(TR["no_permission"], sent_text(sent))

        cog2, ctx2, sent2 = cog_and_ctx(None)
        # cog bot db is the FakeDB above; rebuild with a db-less cog.
        cog2 = Flows(SimpleNamespace(db=None))
        run(cog2.akis_liste.callback(cog2, ctx2))
        self.assertIn(TR["db_unavailable"], sent_text(sent2))

    def test_empty_listing(self):
        cog, ctx, sent = cog_and_ctx(FakeDB())
        run(cog.akis_liste.callback(cog, ctx))
        self.assertIn(TR["list_empty"], sent_text(sent))

    def test_listing_failure_falls_back_to_empty(self):
        db = FakeDB([make_rule()])
        db.fail_get_rules = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_liste.callback(cog, ctx))
        self.assertIn(TR["list_empty"], sent_text(sent))

    def test_listing_embed_lines_and_id_fallback(self):
        named = make_rule()
        unnamed = make_rule(id="rule-2", name=None, event_type="voice_join",
                            state="draft", tier="L0")
        cog, ctx, sent = cog_and_ctx(FakeDB([named, unnamed]))
        run(cog.akis_liste.callback(cog, ctx))
        text = sent_text(sent)
        self.assertIn(TR["list_title"], text)
        self.assertIn("L15", text)
        self.assertIn("level_up", text)
        self.assertIn("testing", text)
        self.assertIn("rule-2", text)  # name fallen back to id


# ---------------------------------------------------------------------------
# _akis_enable_locked (via akis_enable.callback)
# ---------------------------------------------------------------------------

class TestAkisEnableLocked(unittest.TestCase):
    def _setup(self, rule, *, dry_runs=None, manage=True):
        db = FakeDB([rule])
        if dry_runs is not None:
            db.dry_runs[rule["id"]] = dry_runs
        cog, ctx, sent = cog_and_ctx(db, manage=manage)
        return cog, ctx, sent, db

    def test_denied_without_manager(self):
        cog, ctx, sent, db = self._setup(make_rule(), dry_runs=1, manage=False)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(TR["no_permission"], sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")

    def test_denied_without_db(self):
        cog = Flows(SimpleNamespace(db=None))
        ctx, sent = make_ctx(None)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(TR["db_unavailable"], sent_text(sent))

    def test_missing_name_and_not_found(self):
        cog, ctx, sent, db = self._setup(make_rule(), dry_runs=1)
        run(cog.akis_enable.callback(cog, ctx, rest=""))
        self.assertIn(TR["missing_rule_name"], sent_text(sent))
        ctx, sent = make_ctx(db)
        cog2, _, _ = cog_and_ctx(db)
        run(cog2.akis_enable.callback(cog2, ctx, rest="YOKBOYLE"))
        self.assertIn(TR["not_found"].format(name="YOKBOYLE"), sent_text(sent))

    def test_enable_denied_without_dry_run_l1(self):
        cog, ctx, sent, db = self._setup(make_rule(), dry_runs=0)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(
            TR["enable_denied"].format(reason="dry_run_required"), sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")

    def test_enable_denied_draft_is_not_tested(self):
        cog, ctx, sent, db = self._setup(make_rule(state="draft"), dry_runs=5)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(
            TR["enable_denied"].format(reason="not_tested"), sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "draft")

    def test_enable_denied_when_sibling_and_dry_run_reads_fail(self):
        db = FakeDB([make_rule()])
        db.fail_get_rules = True  # siblings+dry_runs read fails closed to 0
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(
            TR["enable_denied"].format(reason="dry_run_required"), sent_text(sent))

    def test_enable_cycle_rejected(self):
        rule = make_rule(
            name="LOOP", actions=[{"kind": "grant_xp", "amount": 10}], tier="L1")
        cog, ctx, sent, db = self._setup(rule, dry_runs=1)
        run(cog.akis_enable.callback(cog, ctx, rest="LOOP"))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")
        self.assertNotIn(TR["enabled_ok"].format(name="LOOP", tier="L1"), sent_text(sent))

    def test_enable_ceiling_denied_elevated_role(self):
        rule = make_rule(actions=[{"kind": "grant_role", "role_id": ELEVATED_ROLE_ID}])
        cog, ctx, sent, db = self._setup(rule, dry_runs=1)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(
            TR["enable_denied"].format(reason="ceiling_role_elevated"), sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")

    def test_enable_ceiling_denied_owner_snapshot_lost(self):
        # RT3-01/base semantics: the bot stamps the owner's LIVE
        # snapshot before the ceiling loop, so a stale stored
        # snapshot ([777777], a role nobody holds) is replaced —
        # not subset-checked. Enable proceeds with the fresh
        # snapshot persisted (see grant_role snapshot test below).
        rule = make_rule(owner_role_ids_snapshot=["777777"])
        cog, ctx, sent, db = self._setup(rule, dry_runs=1)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")
        self.assertEqual(
            db.rules["rule-1"]["owner_role_ids_snapshot"], [ROLE_ID])

    def test_enable_success_grant_role_snapshots_owner(self):
        cog, ctx, sent, db = self._setup(make_rule(), dry_runs=1)
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(TR["enabled_ok"].format(name="L15", tier="L1"), sent_text(sent))
        stored = db.rules["rule-1"]
        self.assertEqual(stored["state"], "enabled")
        self.assertEqual(stored["owner_role_ids_snapshot"], [ROLE_ID])

    def test_enable_success_send_message_l0_with_dry_run(self):
        rule = make_rule(
            name="SELAM", event_type="voice_join", conditions=[],
            actions=[{"kind": "send_message", "template": "hi"}], tier="L0")
        cog, ctx, sent, db = self._setup(rule, dry_runs=1)
        run(cog.akis_enable.callback(cog, ctx, rest="SELAM"))
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")

    def test_enable_success_timeout_rule(self):
        # M-12: an L2 timeout cannot be self-enabled by its author.
        # The guild owner (enabler != author MANAGER_ID) enabling
        # the manager-authored rule is the valid success shape.
        rule = make_rule(
            name="BYE", event_type="voice_leave", conditions=[],
            actions=[{"kind": "timeout_member", "minutes": 30}], tier="L2")
        cog, ctx, sent, db = self._setup(rule, dry_runs=1)
        ctx.author = SimpleNamespace(
            id=GUILD_OWNER_ID, bot=False, display_name="GuildOwner",
            roles=[], guild_permissions=perms(manage_guild=True))
        run(cog.akis_enable.callback(cog, ctx, rest="BYE"))
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")

    def test_enable_l0_bypass_audited_and_clears_memory_suspension(self):
        rule = make_rule(
            name="SELAM", event_type="voice_join", conditions=[],
            actions=[{"kind": "send_message", "template": "hi"}], tier="L0")
        cog, ctx, sent, db = self._setup(rule, dry_runs=0)
        cog._memory_suspended.add((GUILD_ID, "rule-1"))
        run(cog.akis_enable.callback(cog, ctx, rest="SELAM bypass"))
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")
        self.assertNotIn("_l0_bypass", db.rules["rule-1"])
        self.assertNotIn((GUILD_ID, "rule-1"), cog._memory_suspended)
        bypass_rows = [e for e in db.executions
                       if e.get("reason_code") == "enabled_l0_bypass"]
        self.assertEqual(len(bypass_rows), 1)

    def test_enable_bypass_does_not_help_l1(self):
        cog, ctx, sent, db = self._setup(make_rule(), dry_runs=0)
        run(cog.akis_enable.callback(cog, ctx, rest="L15 bypass"))
        self.assertIn(
            TR["enable_denied"].format(reason="dry_run_required"), sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")

    def test_enable_update_failure_sends_db_unavailable(self):
        cog, ctx, sent, db = self._setup(make_rule(), dry_runs=1)
        db.fail_update = True
        run(cog.akis_enable.callback(cog, ctx, rest="L15"))
        self.assertIn(TR["db_unavailable"], sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "testing")


# ---------------------------------------------------------------------------
# _akis_disable_locked (via akis_disable.callback)
# ---------------------------------------------------------------------------

class TestAkisDisableLocked(unittest.TestCase):
    def test_denied_without_manager(self):
        db = FakeDB([make_rule(state="enabled")])
        cog, ctx, sent = cog_and_ctx(db, manage=False)
        run(cog.akis_disable.callback(cog, ctx, name="L15"))
        self.assertIn(TR["no_permission"], sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")

    def test_denied_without_db(self):
        cog = Flows(SimpleNamespace(db=None))
        ctx, sent = make_ctx(None)
        run(cog.akis_disable.callback(cog, ctx, name="L15"))
        self.assertIn(TR["db_unavailable"], sent_text(sent))

    def test_missing_name_and_not_found(self):
        db = FakeDB([make_rule(state="enabled")])
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_disable.callback(cog, ctx, name=""))
        self.assertIn(TR["missing_rule_name"], sent_text(sent))
        ctx, sent = make_ctx(db)
        run(cog.akis_disable.callback(cog, ctx, name="YOK"))
        self.assertIn(TR["not_found"].format(name="YOK"), sent_text(sent))

    def test_disable_success_clears_memory_suspension(self):
        db = FakeDB([make_rule(state="enabled")])
        cog, ctx, sent = cog_and_ctx(db)
        cog._memory_suspended.add((GUILD_ID, "rule-1"))
        run(cog.akis_disable.callback(cog, ctx, name="L15"))
        self.assertEqual(db.rules["rule-1"]["state"], "disabled")
        self.assertNotIn((GUILD_ID, "rule-1"), cog._memory_suspended)
        self.assertIn(TR["disabled_ok"].format(name="L15"), sent_text(sent))

    def test_disable_update_failure_sends_db_unavailable(self):
        db = FakeDB([make_rule(state="enabled")])
        db.fail_update = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_disable.callback(cog, ctx, name="L15"))
        self.assertIn(TR["db_unavailable"], sent_text(sent))
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")


# ---------------------------------------------------------------------------
# akis_istatistik
# ---------------------------------------------------------------------------

def exec_row(rule_id="rule-1", outcome="executed", reason="ok", when="2026-01-01 00:00:00"):
    return {"rule_id": rule_id, "outcome": outcome, "reason_code": reason,
            "created_at": when}


class TestAkisIstatistikWrappers(unittest.TestCase):
    def test_denied_without_manager_and_without_db(self):
        db = FakeDB([make_rule()], [exec_row()])
        cog, ctx, sent = cog_and_ctx(db, manage=False)
        run(cog.akis_istatistik.callback(cog, ctx, name="L15"))
        self.assertIn(TR["no_permission"], sent_text(sent))
        self.assertNotIn("rate_rule_actor", sent_text(sent))

        cog2 = Flows(SimpleNamespace(db=None))
        ctx2, sent2 = make_ctx(None)
        run(cog2.akis_istatistik.callback(cog2, ctx2, name=""))
        self.assertIn(TR["db_unavailable"], sent2 and sent_text(sent2))

    def test_missing_counter_getter_sends_db_unavailable(self):
        db = FakeDB([make_rule()])
        db.get_flow_rule_counters = None
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        self.assertIn(TR["db_unavailable"], sent_text(sent))

    def test_named_not_found(self):
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()]))
        run(cog.akis_istatistik.callback(cog, ctx, name="YOK"))
        self.assertIn(TR["not_found"].format(name="YOK"), sent_text(sent))

    def test_named_stats_with_sorted_denials(self):
        rows = ([exec_row(when="2026-01-01 00:00:01")] * 2
                + [exec_row(outcome="denied_rate", reason="rate_rule_actor",
                            when="2026-01-01 00:00:02")] * 2
                + [exec_row(outcome="denied_ceiling", reason="ceiling_owner_lost",
                            when="2026-01-01 00:00:03")] * 3)
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()], rows))
        run(cog.akis_istatistik.callback(cog, ctx, name="L15"))
        text = sent_text(sent)
        self.assertIn("L15", text)
        self.assertIn("ceiling_owner_lost", text)
        # Denial reasons sorted by count desc: 3 before 2.
        self.assertLess(text.index("ceiling_owner_lost"), text.index("rate_rule_actor"))

    def test_named_stats_no_denials_line(self):
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()], [exec_row()]))
        run(cog.akis_istatistik.callback(cog, ctx, name="L15"))
        text = sent_text(sent)
        self.assertIn(TR["stats_no_denials"], text)

    def test_named_stats_counter_failure_falls_back_to_empty(self):
        db = FakeDB([make_rule()], [exec_row()])
        db.fail_counters = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_istatistik.callback(cog, ctx, name="L15"))
        text = sent_text(sent)
        self.assertIn("L15", text)
        self.assertIn(TR["stats_no_denials"], text)

    def test_named_stats_typeerror_fallback_without_rule_id_kwarg(self):
        class LegacyCountersDB(FakeDB):
            async def get_flow_rule_counters(self, guild_id):  # no rule_id kwarg
                return await FakeDB.get_flow_rule_counters(self, guild_id)

        db = LegacyCountersDB([make_rule()], [exec_row()])
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_istatistik.callback(cog, ctx, name="L15"))
        self.assertIn("L15", sent_text(sent))

    def test_named_stats_typeerror_fallback_failure_falls_back_to_empty(self):
        class LegacyFailingCountersDB(FakeDB):
            async def get_flow_rule_counters(self, guild_id):  # no rule_id kwarg
                raise RuntimeError("counters exploded")

        db = LegacyFailingCountersDB([make_rule()], [exec_row()])
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_istatistik.callback(cog, ctx, name="L15"))
        text = sent_text(sent)
        self.assertIn("L15", text)
        self.assertIn(TR["stats_no_denials"], text)

    def test_unnamed_empty_sends_list_empty(self):
        cog, ctx, sent = cog_and_ctx(FakeDB())
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        self.assertIn(TR["list_empty"], sent_text(sent))

    def test_unnamed_list_includes_orphan_counters(self):
        rows = [exec_row(), exec_row(rule_id="orphan-9", outcome="denied_rate",
                                     reason="rate_rule_actor")]
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()], rows))
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        text = sent_text(sent)
        self.assertIn(TR["stats_title"], text)
        self.assertIn("L15", text)
        self.assertIn("orphan-9", text)

    def test_unnamed_rules_read_failure_uses_counters_only(self):
        db = FakeDB([make_rule()], [exec_row()])
        cog, ctx, sent = cog_and_ctx(db)
        db.fail_get_rules = True
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        text = sent_text(sent)
        self.assertIn(TR["stats_title"], text)
        self.assertIn("rule-1", text)

    def test_unnamed_counter_failure_lists_rules_with_zeroes(self):
        db = FakeDB([make_rule()], [exec_row()])
        db.fail_counters = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        text = sent_text(sent)
        self.assertIn("L15", text)


# ---------------------------------------------------------------------------
# akis_son
# ---------------------------------------------------------------------------

class TestAkisSonWrappers(unittest.TestCase):
    def _audit(self):
        return [
            exec_row(when="2026-01-01 00:00:01") | {
                "trigger_type": "level_up", "action_kind": "grant_role"},
            exec_row(outcome="denied_rate", reason="rate_rule_actor",
                     when="2026-01-01 00:00:02") | {
                "trigger_type": "level_up", "action_kind": "grant_role"},
            exec_row(rule_id="rule-2", outcome="executed", reason="",
                     when="2026-01-01 00:00:03") | {
                "trigger_type": "voice_join", "action_kind": "send_message"},
            {"outcome": "executed", "created_at": "2026-01-01 00:00:04"},
        ]

    def test_denied_without_manager_and_without_db(self):
        db = FakeDB([make_rule()], self._audit())
        cog, ctx, sent = cog_and_ctx(db, manage=False)
        run(cog.akis_son.callback(cog, ctx, rest=""))
        self.assertIn(TR["no_permission"], sent_text(sent))
        self.assertNotIn("rate_rule_actor", sent_text(sent))

        cog2 = Flows(SimpleNamespace(db=None))
        ctx2, sent2 = make_ctx(None)
        run(cog2.akis_son.callback(cog2, ctx2, rest=""))
        self.assertIn(TR["db_unavailable"], sent_text(sent2))

    def test_missing_recent_fetcher_sends_db_unavailable(self):
        db = FakeDB([make_rule()])
        db.get_recent_flow_executions = None
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_son.callback(cog, ctx, rest=""))
        self.assertIn(TR["db_unavailable"], sent_text(sent))

    def test_empty_recent(self):
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()]))
        run(cog.akis_son.callback(cog, ctx, rest=""))
        self.assertIn(TR["recent_empty"], sent_text(sent))

    def test_recent_main_embed_newest_first_and_dash_reason(self):
        rules = [make_rule(), make_rule(id="rule-2", name="SELAM")]
        cog, ctx, sent = cog_and_ctx(FakeDB(rules, self._audit()))
        run(cog.akis_son.callback(cog, ctx, rest=""))
        text = sent_text(sent)
        self.assertIn(TR["recent_title"], text)
        self.assertIn("L15", text)
        self.assertIn("SELAM", text)
        self.assertIn("rate_rule_actor", text)
        # Newest first: the SELAM row (later audit) precedes the older denial.
        self.assertLess(text.index("SELAM"), text.index("rate_rule_actor"))

    def test_recent_limit_token_is_passed_through(self):
        db = FakeDB([make_rule()], self._audit())
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_son.callback(cog, ctx, rest="2"))
        self.assertEqual(db.recent_limits, [2])
        self.assertEqual(sent_text(sent).count("executed"), 2)

    def test_recent_rule_filter_by_name(self):
        rules = [make_rule(), make_rule(id="rule-2", name="SELAM")]
        db = FakeDB(rules, self._audit())
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_son.callback(cog, ctx, rest="5 SELAM"))
        text = sent_text(sent)
        self.assertIn("SELAM", text)
        self.assertNotIn("rate_rule_actor", text)

    def test_recent_unknown_rule_filter_not_found(self):
        cog, ctx, sent = cog_and_ctx(FakeDB([make_rule()], self._audit()))
        run(cog.akis_son.callback(cog, ctx, rest="2 YOKBOYLE"))
        self.assertIn(TR["not_found"].format(name="YOKBOYLE"), sent_text(sent))
        self.assertNotIn("rate_rule_actor", sent_text(sent))

    def test_recent_fetcher_failure_falls_back_to_empty(self):
        db = FakeDB([make_rule()], self._audit())
        db.fail_recent = True
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_son.callback(cog, ctx, rest=""))
        self.assertIn(TR["recent_empty"], sent_text(sent))

    def test_recent_typeerror_fallback_without_rule_id_kwarg(self):
        class LegacyRecentDB(FakeDB):
            async def get_recent_flow_executions(self, guild_id, limit=10):
                self.recent_limits.append(limit)
                return list(reversed(self.executions))[:fc.clamp_recent_limit(limit)]

        db = LegacyRecentDB([make_rule()], self._audit())
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_son.callback(cog, ctx, rest="3 L15"))
        text = sent_text(sent)
        self.assertIn(TR["recent_title"], text)
        self.assertIn("L15", text)

    def test_recent_typeerror_fallback_failure_falls_back_to_empty(self):
        class LegacyFailingRecentDB(FakeDB):
            async def get_recent_flow_executions(self, guild_id, limit=10):
                raise RuntimeError("recent exploded")

        db = LegacyFailingRecentDB([make_rule()], self._audit())
        cog, ctx, sent = cog_and_ctx(db)
        run(cog.akis_son.callback(cog, ctx, rest="3 L15"))
        self.assertIn(TR["recent_empty"], sent_text(sent))

    def test_recent_rules_read_failure_falls_back_to_rule_id(self):
        db = FakeDB([make_rule()], self._audit())
        cog, ctx, sent = cog_and_ctx(db)
        db.fail_get_rules = True
        run(cog.akis_son.callback(cog, ctx, rest=""))
        text = sent_text(sent)
        self.assertIn(TR["recent_title"], text)
        self.assertIn("rule-1", text)


if __name__ == "__main__":
    unittest.main()
