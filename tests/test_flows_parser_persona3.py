"""FLOW3 persona defects 2+3 (S10/S25) pin tests.

- D2: a comma-separated second ``action=`` inside a ``text=`` template
  must be rejected with a localized reason naming the ``|`` pipe form,
  never silently swallowed into the message text. The pipe form keeps
  working. ``liste`` shows each rule's stored actions.
- D3: ``flows.bad_event`` exists in all 5 locales naming the valid
  events; a missing-pipe / unknown-condition guess on an otherwise
  valid event reports ``unknown_option``, not ``bad_event``.
"""
import asyncio
import json
import os
import re
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, parse_add_rest  # noqa: E402
from core import flows as flow_core  # noqa: E402

GUILD_ID = "3001"
LOCALES = ("en", "tr", "de", "fr", "es")
PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def make_guild():
    role = SimpleNamespace(id=4003, name="Üye", position=1, permissions=perms())
    channel = SimpleNamespace(id=2002, name="duyurular")
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=9999,
        roles=[role], channels=[channel],
        me=SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, send_messages=True, view_channel=True)),
    )
    guild.get_role = lambda rid: role if str(rid) == "4003" else None
    guild.get_channel = lambda cid: channel if str(cid) == "2002" else None
    guild.get_member = lambda mid: None
    return guild


def load_flows(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"), encoding="utf-8") as fh:
        return json.load(fh)["flows"]


class StubDB:
    def __init__(self, rules=()):
        self.created = []
        self.rules = list(rules)

    async def count_flow_rules(self, guild_id, states=None):
        return len(self.rules)

    async def get_flow_rules(self, guild_id, states=None):
        return [dict(r) for r in self.rules]

    async def create_flow_rule(self, guild_id, record):
        self.created.append(dict(record))
        self.rules.append(dict(record))

    async def get_flow_rule_by_name(self, guild_id, name):
        for row in self.rules:
            if row.get("name") == name:
                return dict(row)
        return None

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return 0


def make_ctx(db, guild, sent, embeds):
    author = SimpleNamespace(
        id=1002, bot=False, display_name="Admin", roles=[],
        guild_permissions=perms(manage_guild=True),
    )
    ctx = SimpleNamespace(guild=guild, author=author, bot=SimpleNamespace(db=db))

    async def _send(content=None, **kwargs):
        sent.append(content)
        if "embed" in kwargs:
            embeds.append(kwargs["embed"])

    ctx.send = _send
    ctx.channel = guild.channels[0]
    return ctx


class TestCommaMultiAction(unittest.TestCase):
    def test_comma_guess_rejected_at_parse(self):
        for text in (
            "M2 | on=voice_join | action=send_message text=hi, action=grant_xp amount=10",
            "M2 | on=voice_join | action=send_message text=hi,action=grant_xp amount=10",
            "M2 | on=voice_join | action=send_message text=hi, ACTION=grant_xp amount=10",
        ):
            data, reason = parse_add_rest(text, guild_id=GUILD_ID)
            self.assertIsNone(data, text)
            self.assertEqual(reason, "comma_action", text)

    def test_comma_guess_rejected_in_core_validate(self):
        ok, reason, _ = flow_core.validate_rule({
            "name": "M2", "event_type": "voice_join", "conditions": [],
            "actions": [{"kind": "send_message",
                         "template": "hi, action=grant_xp amount=10"}],
        })
        self.assertFalse(ok)
        self.assertEqual(reason, "comma_action")

    def test_pipe_form_still_works(self):
        data, reason = parse_add_rest(
            "M1 | on=voice_join | action=send_message text=hi "
            "| action=grant_xp amount=10",
            guild_id=GUILD_ID)
        self.assertEqual(reason, "")
        self.assertEqual([a["kind"] for a in data["actions"]],
                         ["send_message", "grant_xp"])
        ok, vreason, normalised = flow_core.validate_rule(data)
        self.assertTrue(ok, vreason)
        self.assertEqual(len(normalised["actions"]), 2)

    def test_plain_comma_in_text_still_works(self):
        data, reason = parse_add_rest(
            "M3 | on=voice_join | action=send_message text=hi, welcome {user}",
            guild_id=GUILD_ID)
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["template"], "hi, welcome {user}")

    def test_cog_sends_localized_pipe_sentence_and_creates_nothing(self):
        db = StubDB()
        sent, embeds = [], []
        cog = Flows(SimpleNamespace(db=db))
        ctx = make_ctx(db, make_guild(), sent, embeds)

        async def _go():
            await cog.akis_ekle.callback(
                cog, ctx,
                rest="M2 | on=voice_join | action=send_message text=hi, action=grant_xp amount=10")

        run(_go())
        self.assertEqual(db.created, [])
        # Locale resolution falls back to tr without a locale getter.
        self.assertEqual(sent[-1], load_flows("tr")["comma_action"])
        self.assertIn("|", sent[-1])


class TestListeShowsActions(unittest.TestCase):
    def test_liste_line_includes_stored_action_kinds(self):
        rules = [
            {"id": "r1", "name": "M1", "event_type": "voice_join",
             "state": "draft", "tier": "L1",
             "actions": [{"kind": "send_message", "template": "hi"},
                         {"kind": "grant_xp", "amount": 10}]},
            {"id": "r2", "name": "M2", "event_type": "level_up",
             "state": "disabled", "tier": "L0",
             "actions": [{"kind": "send_message", "template": "hi"}]},
        ]
        db = StubDB(rules)
        sent, embeds = [], []
        cog = Flows(SimpleNamespace(db=db))
        ctx = make_ctx(db, make_guild(), sent, embeds)

        async def _go():
            await cog.akis_liste.callback(cog, ctx)

        run(_go())
        self.assertEqual(len(embeds), 1)
        description = embeds[0].description
        self.assertIn("send_message, grant_xp", description)  # M1 both actions
        self.assertIn("**M2**", description)
        self.assertIn("send_message", description)


class TestBadEvent(unittest.TestCase):
    def test_bad_event_and_comma_action_localized_all_locales(self):
        for key in ("bad_event", "comma_action", "list_line"):
            placeholder_sets = []
            for lang in LOCALES:
                flows = load_flows(lang)
                self.assertIn(key, flows, f"{lang}:{key}")
                self.assertTrue(flows[key].strip(), f"{lang}:{key}")
                placeholder_sets.append(set(PLACEHOLDER_RE.findall(flows[key])))
            self.assertEqual(len({frozenset(s) for s in placeholder_sets}), 1,
                             f"{key} placeholder parity: {placeholder_sets}")

    def test_bad_event_sentence_names_valid_events(self):
        for lang in LOCALES:
            sentence = load_flows(lang)["bad_event"]
            for event in flow_core.EVENTS:
                self.assertIn(event, sentence, f"{lang}: missing {event}")

    def test_comma_action_sentence_names_pipe_form_all_locales(self):
        for lang in LOCALES:
            sentence = load_flows(lang)["comma_action"]
            self.assertIn("|", sentence, lang)
            self.assertIn("action=", sentence, lang)

    def test_list_line_has_actions_placeholder_all_locales(self):
        for lang in LOCALES:
            self.assertIn("{actions}", load_flows(lang)["list_line"], lang)

    def test_missing_pipe_condition_is_unknown_option_not_bad_event(self):
        # S25: valid event + space-separated unknown condition token.
        data, reason = parse_add_rest(
            "X | on=level_up level=5 | action=grant_xp amount=10",
            guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(reason, "unknown_option")

    def test_genuinely_bad_event_validates_as_bad_event(self):
        data, reason = parse_add_rest(
            "X | on=bogus_event | action=grant_xp amount=10",
            guild_id=GUILD_ID)
        self.assertEqual(reason, "")
        ok, vreason, _ = flow_core.validate_rule(data)
        self.assertFalse(ok)
        self.assertEqual(vreason, "bad_event")

    def test_cog_bad_event_sends_sentence_not_code(self):
        db = StubDB()
        sent, embeds = [], []
        cog = Flows(SimpleNamespace(db=db))
        ctx = make_ctx(db, make_guild(), sent, embeds)

        async def _go():
            await cog.akis_ekle.callback(
                cog, ctx, rest="X | on=bogus_event | action=grant_xp amount=10")

        run(_go())
        self.assertEqual(db.created, [])
        self.assertEqual(sent[-1], load_flows("tr")["bad_event"])
        self.assertNotIn("bad_event", sent[-1].replace("on=bogus_event", ""))


if __name__ == "__main__":
    unittest.main()
