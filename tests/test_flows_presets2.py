"""burst-alert / voice-vip preset pins (flow6-presets2).

Both presets live in the unified ``core.flows.PRESET_REGISTRY`` and
expand to ordinary validated rules: burst-alert is
``message_created + msg_burst -> send_embed`` (log channel), voice-vip
is ``voice_leave + voice_minutes_at_least -> grant_role``. The burst /
voice-time kinds already exist on this base and stay env-gated default
OFF at fire time; expansion itself validates regardless. Missing
channel/role errors reuse the existing ``bad_channel`` / ``bad_role``
locale keys. ``f.akıs templates`` lists all seven presets.
"""
import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, _FLOW_PRESET_NAMES, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "3001"
MANAGER_ID = 1002
CHANNEL_ID = "2002"
ROLE_ID = "4004"
SEVEN = {"person-watch", "person-speak", "selam-reaction", "level-swap",
         "welcome-voice", "burst-alert", "voice-vip",
         "member-count-milestone", "quiet-hours"}  # FLOW22: nine


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": True,
        "manage_roles": True, "moderate_members": True,
        "send_messages": True, "view_channel": True,
        "manage_nicknames": True, "add_reactions": True,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def load_locale(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
              encoding="utf-8") as fh:
        return json.load(fh)["flows"]


TR = load_locale("tr")


def make_guild():
    role = SimpleNamespace(id=int(ROLE_ID), name="Yeni", position=2,
                           permissions=perms())
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="genel")
    channel.permissions_for = lambda member: perms(send_messages=True)
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=9999,
        roles=[role], channels=[channel], members=[],
        me=SimpleNamespace(top_role=SimpleNamespace(position=20),
                           guild_permissions=perms()))
    guild.get_role = lambda rid: role if str(rid) == ROLE_ID else None
    guild.get_channel = lambda cid: (
        channel if str(cid) == CHANNEL_ID else None)
    return guild


def parse(rest):
    return parse_add_rest(rest, guild_id=GUILD_ID, guild=make_guild())


def assert_valid(testcase, data):
    testcase.assertIsNotNone(data)
    ok, reason, norm = fc.validate_rule(data)
    testcase.assertTrue(ok, reason)
    return norm


class TestBurstAlertCore(unittest.TestCase):
    def test_defaults_expand_and_validate(self):
        rule, reason = fc.expand_preset(
            "burst-alert", {"channel": CHANNEL_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "message_created")
        self.assertEqual(rule["conditions"], [{
            "kind": "msg_burst", "count": 20, "window_seconds": 180}])
        self.assertEqual(rule["actions"], [{
            "kind": "send_embed", "title": "Message burst alert",
            "template": "{user} sent a burst of messages in {channel}",
            "color": fc.EMBED_COLORS["red"], "channel_id": CHANNEL_ID}])
        self.assertEqual(fc.rule_tier({"actions": rule["actions"]}), "L1")
        ok, vreason, _ = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)

    def test_param_overrides(self):
        rule, reason = fc.expand_preset("burst-alert", {
            "channel": f"<#{CHANNEL_ID}>", "count": "5", "window": 60,
            "title": "Spam!", "text": "Burst by {user} in {channel}",
            "color": "blue", "cooldown": 30})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["conditions"], [{
            "kind": "msg_burst", "count": 5, "window_seconds": 60}])
        self.assertEqual(rule["actions"][0]["title"], "Spam!")
        self.assertEqual(rule["actions"][0]["template"],
                         "Burst by {user} in {channel}")
        self.assertEqual(rule["actions"][0]["color"],
                         fc.EMBED_COLORS["blue"])
        self.assertEqual(rule["cooldown_seconds"], 30)

    def test_turkish_default_text(self):
        rule, reason = fc.expand_preset(
            "burst-alert", {"channel": CHANNEL_ID}, locale="tr")
        self.assertEqual(reason, "ok")
        self.assertIn("{user}", rule["actions"][0]["template"])
        self.assertIn("{channel}", rule["actions"][0]["template"])
        self.assertNotEqual(
            rule["actions"][0]["template"],
            "{user} sent a burst of messages in {channel}")

    def test_missing_or_bad_channel_reuses_bad_channel(self):
        for params in ({}, {"channel": ""}, {"channel": "genel"}):
            rule, reason = fc.expand_preset("burst-alert", params)
            self.assertIsNone(rule, params)
            self.assertEqual(reason, "bad_channel", params)

    def test_bad_count_window_color(self):
        cases = [
            ({"channel": CHANNEL_ID, "count": 0}, "bad_condition"),
            ({"channel": CHANNEL_ID, "count": 101}, "bad_condition"),
            ({"channel": CHANNEL_ID, "count": "x"}, "bad_condition"),
            ({"channel": CHANNEL_ID, "window": 0}, "bad_condition"),
            ({"channel": CHANNEL_ID, "window": 601}, "bad_condition"),
            ({"channel": CHANNEL_ID, "color": "nope"}, "bad_color"),
            ({"channel": CHANNEL_ID, "title": ""}, "bad_template"),
            ({"channel": CHANNEL_ID, "text": "hi {nope}"}, "bad_template"),
        ]
        for params, expected in cases:
            rule, reason = fc.expand_preset("burst-alert", params)
            self.assertIsNone(rule, params)
            self.assertEqual(reason, expected, params)


class TestVoiceVipCore(unittest.TestCase):
    def test_defaults_expand_and_validate(self):
        rule, reason = fc.expand_preset("voice-vip", {"role": ROLE_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "voice_leave")
        self.assertEqual(rule["conditions"], [{
            "kind": "voice_minutes_at_least", "minutes": 300}])
        self.assertEqual(rule["actions"],
                         [{"kind": "grant_role", "role_id": ROLE_ID}])
        self.assertEqual(fc.rule_tier({"actions": rule["actions"]}), "L1")
        ok, vreason, _ = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)

    def test_param_overrides(self):
        rule, reason = fc.expand_preset("voice-vip", {
            "role": f"<@&{ROLE_ID}>", "minutes": "600", "cooldown": 45})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["conditions"][0]["minutes"], 600)
        self.assertEqual(rule["actions"][0]["role_id"], ROLE_ID)
        self.assertEqual(rule["cooldown_seconds"], 45)

    def test_missing_or_bad_role_reuses_bad_role(self):
        for params in ({}, {"role": ""}, {"role": "Yeni"}):
            rule, reason = fc.expand_preset("voice-vip", params)
            self.assertIsNone(rule, params)
            self.assertEqual(reason, "bad_role", params)

    def test_bad_minutes(self):
        for minutes in (0, "abc", -1, True, fc.VOICE_MINUTES_MAX + 1):
            rule, reason = fc.expand_preset(
                "voice-vip", {"role": ROLE_ID, "minutes": minutes})
            self.assertIsNone(rule, minutes)
            self.assertEqual(reason, "bad_condition", minutes)


class TestKindsAndGates(unittest.TestCase):
    def test_underlying_kinds_exist_on_base(self):
        self.assertIn("message_created", fc.EVENTS)
        self.assertIn("voice_leave", fc.EVENTS)
        self.assertIn("msg_burst", fc.CONDITION_KINDS)
        self.assertIn("voice_minutes_at_least", fc.CONDITION_KINDS)
        self.assertIn("send_embed", fc.ACTIONS)
        self.assertIn("grant_role", fc.ACTIONS)

    def test_gates_default_off_but_expansion_validates(self):
        # Preset expansion is pure validation; the env gates only
        # deny at fire time and stay default OFF.
        self.assertFalse(fc.burst_conditions_enabled({}))
        self.assertFalse(fc.voice_time_conditions_enabled({}))
        for name, params in (("burst-alert", {"channel": CHANNEL_ID}),
                             ("voice-vip", {"role": ROLE_ID})):
            rule, reason = fc.expand_preset(name, params)
            self.assertEqual(reason, "ok", name)
            self.assertIsNotNone(rule, name)


class TestParserPaths(unittest.TestCase):
    def test_burst_alert_via_parser(self):
        data, reason = parse(
            "BurstX from=burst-alert channel=genel count=8 window=90 "
            "title=Alert color=green text=Burst {user} in {channel}")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["event_type"], "message_created")
        self.assertEqual(norm["conditions"], [{
            "kind": "msg_burst", "count": 8, "window_seconds": 90}])
        self.assertEqual(norm["actions"][0]["kind"], "send_embed")
        self.assertEqual(norm["actions"][0]["title"], "Alert")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)
        self.assertEqual(norm["actions"][0]["color"],
                         fc.EMBED_COLORS["green"])

    def test_burst_alert_defaults_via_parser(self):
        data, reason = parse("BurstX from=burst-alert channel=<#2002>")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["conditions"][0]["count"], 20)
        self.assertEqual(norm["conditions"][0]["window_seconds"], 180)
        self.assertEqual(norm["actions"][0]["title"],
                         "Message burst alert")

    def test_voice_vip_via_parser_resolves_role_name(self):
        data, reason = parse(
            "VipX from=voice-vip role=Yeni minutes=120")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["event_type"], "voice_leave")
        self.assertEqual(norm["conditions"], [{
            "kind": "voice_minutes_at_least", "minutes": 120}])
        self.assertEqual(norm["actions"],
                         [{"kind": "grant_role", "role_id": ROLE_ID}])

    def test_parser_missing_channel_and_role(self):
        data, reason = parse("BurstX from=burst-alert")
        self.assertEqual((data, reason), (None, "bad_channel"))
        data, reason = parse("BurstX from=burst-alert channel=yokboyle")
        self.assertEqual((data, reason), (None, "bad_channel"))
        data, reason = parse("VipX from=voice-vip")
        self.assertEqual((data, reason), (None, "bad_role"))
        data, reason = parse("VipX from=voice-vip role=yokboyle")
        self.assertEqual((data, reason), (None, "bad_role"))


class FakeDB:
    def __init__(self):
        self.rules = {}
        self.created = []

    async def count_flow_rules(self, guild_id, states=None):
        return len(self.rules)

    async def get_flow_rules(self, guild_id, states=None):
        return [dict(r) for r in self.rules.values()]

    async def get_flow_rule_by_name(self, guild_id, name):
        return None

    async def create_flow_rule(self, guild_id, record):
        self.created.append(dict(record))
        self.rules[record["id"]] = dict(record)


class TestTemplatesListCount(unittest.TestCase):
    def test_registry_and_parser_names_are_seven(self):  # FLOW22: now nine
        self.assertEqual(set(fc.PRESET_REGISTRY), SEVEN)
        self.assertEqual(len(fc.PRESET_REGISTRY), 9)
        self.assertEqual(set(_FLOW_PRESET_NAMES), SEVEN)
        self.assertEqual(len(_FLOW_PRESET_NAMES), 9)

    def test_templates_command_lists_seven(self):
        db = FakeDB()
        cog = Flows(SimpleNamespace(db=db))
        sent = []

        async def _send(*args, **kwargs):
            sent.append((args, kwargs))

        ctx = SimpleNamespace(
            guild=make_guild(),
            author=SimpleNamespace(
                id=MANAGER_ID, bot=False, display_name="Manager", roles=[],
                guild_permissions=perms(manage_guild=True)),
            bot=SimpleNamespace(db=db), send=_send)
        run(cog.akis_templates.callback(cog, ctx))
        self.assertEqual(len(sent), 1)
        embed = sent[0][1].get("embed")
        self.assertIsNotNone(embed)
        text = "\n".join([embed.title or "", embed.description or ""])
        self.assertIn(TR["templates_title"], text)
        for name in sorted(SEVEN):
            self.assertIn(name, text, name)
        for name in ("burst-alert", "voice-vip"):
            self.assertIn(name, text)


class TestLocaleParity(unittest.TestCase):
    def test_new_keys_and_reused_reasons_in_all_five(self):
        for lang in ("tr", "en", "de", "es", "fr"):
            fl = load_locale(lang)
            for key in ("preset_burst_alert", "preset_voice_vip",
                        "bad_channel", "bad_role", "bad_color",
                        "bad_condition", "bad_template"):
                self.assertIn(key, fl, f"{lang}.{key}")
                self.assertTrue(fl[key].strip(), f"{lang}.{key}")
            self.assertIn("burst-alert", fl["preset_burst_alert"], lang)
            self.assertIn("voice-vip", fl["preset_voice_vip"], lang)
            self.assertIn("burst-alert", fl["help"], lang)
            self.assertIn("voice-vip", fl["help"], lang)


if __name__ == "__main__":
    unittest.main()
