"""PRESET templates pins (flow6, unified core registry).

``f.akıs ekle <name> from=<preset> [params]`` must expand via the
single ``core.flows.PRESET_REGISTRY`` to an ordinary validated rule
dict (no new stored shape, tiers computed by the normal path),
``f.akıs templates`` lists all seven presets, and an unknown preset
yields the localized error. Burst/voice-time presets ride the
existing env-gated kinds on this base (see flow6-presets2).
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

from Commands.flows import (  # noqa: E402
    Flows,
    _FLOW_PRESET_NAMES,
    expand_flow_preset,
    parse_add_rest,
)
from core import flows as fc  # noqa: E402

GUILD_ID = "3001"
MANAGER_ID = 1002
CHANNEL_ID = "2002"
OLD_ROLE_ID = "4003"
NEW_ROLE_ID = "4004"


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
    old = SimpleNamespace(id=int(OLD_ROLE_ID), name="Eski", position=1,
                          permissions=perms())
    new = SimpleNamespace(id=int(NEW_ROLE_ID), name="Yeni", position=2,
                          permissions=perms())
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="genel")
    channel.permissions_for = lambda member: perms(send_messages=True)
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=9999,
        roles=[old, new], channels=[channel], members=[],
        me=SimpleNamespace(top_role=SimpleNamespace(position=20),
                           guild_permissions=perms()))
    guild.get_role = lambda rid: {OLD_ROLE_ID: old,
                                  NEW_ROLE_ID: new}.get(str(rid))
    guild.get_channel = lambda cid: (
        channel if str(cid) == CHANNEL_ID else None)
    return guild


class FakeDB:
    def __init__(self):
        self.rules = {}
        self.created = []

    async def count_flow_rules(self, guild_id, states=None):
        return len(self.rules)

    async def get_flow_rules(self, guild_id, states=None):
        return [dict(r) for r in self.rules.values()]

    async def get_flow_rule_by_name(self, guild_id, name):
        for row in self.rules.values():
            if row.get("name") == name:
                return dict(row)
        return None

    async def create_flow_rule(self, guild_id, record):
        self.created.append(dict(record))
        self.rules[record["id"]] = dict(record)


def make_ctx(db, guild=None, *, manage=True):
    sent = []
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


def parse(rest):
    return parse_add_rest(rest, guild_id=GUILD_ID, guild=make_guild())


def assert_valid(testcase, data):
    testcase.assertIsNotNone(data)
    testcase.assertEqual(
        set(data),
        {"name", "event_type", "conditions", "actions", "cooldown_seconds"})
    ok, reason, norm = fc.validate_rule(data)
    testcase.assertTrue(ok, reason)
    return norm


class TestSelamReaction(unittest.TestCase):
    def test_defaults_expand_and_validate(self):
        data, reason = parse("SelamX from=selam-reaction channel=genel")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["event_type"], "message_created")
        self.assertEqual(norm["conditions"], [
            {"kind": "channel_is", "channel_id": CHANNEL_ID},
            {"kind": "content_contains", "literal": "selam"},
        ])
        self.assertEqual(norm["actions"],
                         [{"kind": "add_reaction", "emoji": "👋"}])
        self.assertEqual(fc.rule_tier({"actions": norm["actions"]}), "L1")

    def test_params_override_defaults(self):
        data, reason = parse(
            "SelamX from=selam-reaction channel=<#2002> emoji=🔥 "
            "content=merhaba cooldown=60")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["conditions"][1],
                         {"kind": "content_contains", "literal": "merhaba"})
        self.assertEqual(norm["actions"][0]["emoji"], "🔥")
        self.assertEqual(data["cooldown_seconds"], 60)

    def test_pipe_separated_params(self):
        data, reason = parse("SelamX | from=selam-reaction | channel=genel")
        self.assertEqual(reason, "")
        assert_valid(self, data)

    def test_missing_channel_and_bad_emoji(self):
        data, reason = parse("SelamX from=selam-reaction")
        self.assertEqual((data, reason), (None, "bad_channel"))
        data, reason = parse(
            "SelamX from=selam-reaction channel=genel emoji=x")
        self.assertEqual((data, reason), (None, "bad_emoji"))


class TestLevelSwap(unittest.TestCase):
    def test_defaults_expand_and_validate(self):
        data, reason = parse(
            "SwapX from=level-swap revoke_role=Eski grant_role=Yeni")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["event_type"], "level_up")
        self.assertEqual(norm["conditions"],
                         [{"kind": "level_at_least", "level": 10}])
        self.assertEqual(norm["actions"], [
            {"kind": "revoke_role", "role_id": OLD_ROLE_ID},
            {"kind": "grant_role", "role_id": NEW_ROLE_ID},
        ])
        self.assertEqual(fc.rule_tier({"actions": norm["actions"]}), "L1")

    def test_min_level_override(self):
        data, reason = parse(
            "SwapX from=level-swap revoke_role=@Eski grant_role=@Yeni "
            "min_level=25")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["conditions"][0]["level"], 25)

    def test_missing_role_and_bad_level(self):
        data, reason = parse("SwapX from=level-swap grant_role=Yeni")
        self.assertEqual((data, reason), (None, "bad_role"))
        data, reason = parse(
            "SwapX from=level-swap revoke_role=Eski grant_role=Yeni "
            "min_level=abc")
        self.assertEqual((data, reason), (None, "bad_level"))


class TestWelcomeVoice(unittest.TestCase):
    def test_defaults_expand_and_validate(self):
        data, reason = parse("HosX from=welcome-voice")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["event_type"], "voice_join")
        self.assertEqual(norm["conditions"], [])
        self.assertEqual(len(norm["actions"]), 1)
        self.assertEqual(norm["actions"][0]["kind"], "send_message")
        self.assertIn("{user}", norm["actions"][0]["template"])
        self.assertEqual(fc.rule_tier({"actions": norm["actions"]}), "L0")

    def test_text_and_channel_override(self):
        data, reason = parse(
            "HosX from=welcome-voice channel=genel "
            "text=Seslendirme odasına hoş geldin {user.name}!")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["actions"][0]["template"],
                         "Seslendirme odasına hoş geldin {user.name}!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)

    def test_bad_channel(self):
        data, reason = parse("HosX from=welcome-voice channel=yokboyle")
        self.assertEqual((data, reason), (None, "bad_channel"))


class TestTemplatesCopyPathBug(unittest.TestCase):
    """Persona FAIL probe (flow6-persona-presets): the templates
    listing showed ``[text=...] [channel=...]`` and a verbatim copy
    let ``text=`` swallow ``channel=...`` (polluted template,
    ``channel_id`` null, still validates). Pin both orders, a
    non-channel terminator, and the dict wrapper path."""

    def test_person_watch_text_before_channel_verbatim(self):
        # Exact shown order/values of the old templates line, with
        # the bracket optionality markers dropped (persona probe).
        data, reason = parse(
            "AhmetWatch from=person-watch user=<@5005> "
            "text={user} joined! channel=genel")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["conditions"],
                         [{"kind": "actor_is", "actor_id": "5005"}])
        self.assertEqual(norm["actions"][0]["template"], "{user} joined!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)

    def test_welcome_voice_text_before_channel_verbatim(self):
        data, reason = parse(
            "HosX from=welcome-voice text=Welcome {user}! channel=genel")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["actions"][0]["template"], "Welcome {user}!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)

    def test_channel_before_text_order_still_works(self):
        # The (now listed) defense order: channel= before text=.
        data, reason = parse(
            "AhmetWatch from=person-watch user=<@5005> "
            "channel=genel text={user} joined!")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["actions"][0]["template"], "{user} joined!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)
        data, reason = parse(
            "HosX from=welcome-voice channel=genel text=Welcome {user}!")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["actions"][0]["template"], "Welcome {user}!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)

    def test_text_terminates_at_cooldown_token(self):
        data, reason = parse(
            "AhmetWatch from=person-watch user=<@5005> "
            "text={user} joined! channel=genel cooldown=60")
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["actions"][0]["template"], "{user} joined!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)
        self.assertEqual(data["cooldown_seconds"], 60)

    def test_dict_wrapper_splits_swallowed_channel_name(self):
        data, reason = expand_flow_preset(
            "W", "welcome-voice",
            {"text": "Welcome {user}! channel=genel"},
            guild_id=GUILD_ID, guild=make_guild())
        self.assertEqual(reason, "")
        norm = assert_valid(self, data)
        self.assertEqual(norm["actions"][0]["template"], "Welcome {user}!")
        self.assertEqual(norm["actions"][0]["channel_id"], CHANNEL_ID)


class TestPresetErrors(unittest.TestCase):
    def test_unknown_preset_reason(self):
        for rest in ("X from=burst-ban channel=genel",
                     "X from=voice-time-xp",
                     "X from="):
            data, reason = parse(rest)
            self.assertEqual((data, reason), (None, "unknown_preset"), rest)
        data, reason = expand_flow_preset(
            "X", "nope", {}, guild_id=GUILD_ID, guild=make_guild())
        self.assertEqual((data, reason), (None, "unknown_preset"))

    def test_deferred_presets_not_listed(self):
        # Unified registry: the parser list IS core's registry (all
        # nine presets). The old burst-ban / voice-time-xp names
        # were never registered and stay unlisted.
        self.assertEqual(
            set(_FLOW_PRESET_NAMES),
            {"person-watch", "person-speak", "selam-reaction",
             "level-swap", "welcome-voice", "burst-alert", "voice-vip",
             "member-count-milestone", "quiet-hours"})
        self.assertEqual(set(_FLOW_PRESET_NAMES), set(fc.PRESET_REGISTRY))
        self.assertNotIn("burst-ban", fc.PRESET_REGISTRY)
        self.assertNotIn("voice-time-xp", fc.PRESET_REGISTRY)

    def test_unknown_param_and_mixed_grammar(self):
        data, reason = parse(
            "X from=welcome-voice channel=genel bogus=1")
        self.assertEqual((data, reason), (None, "unknown_option"))
        data, reason = parse(
            "X from=welcome-voice | on=voice_join | action=grant_xp amount=5")
        self.assertEqual((data, reason), (None, "unknown_option"))
        data, reason = parse("X from=welcome-voice straytoken")
        self.assertEqual((data, reason), (None, "unknown_option"))

    def test_bad_cooldown(self):
        data, reason = parse("X from=welcome-voice cooldown=99999")
        self.assertEqual((data, reason), (None, "bad_cooldown"))


class TestCogPaths(unittest.TestCase):
    def _cog_ctx(self, manage=True):
        db = FakeDB()
        cog = Flows(SimpleNamespace(db=db))
        ctx, sent = make_ctx(db, manage=manage)
        return db, cog, ctx, sent

    def test_ekle_from_preset_creates_normal_draft(self):
        db, cog, ctx, sent = self._cog_ctx()
        run(cog.akis_ekle.callback(
            cog, ctx, rest="SelamX from=selam-reaction channel=genel"))
        self.assertEqual(len(db.created), 1)
        record = db.created[0]
        self.assertNotIn("preset", record)
        self.assertNotIn("from", record)
        self.assertEqual(record["state"], "draft")
        self.assertEqual(record["tier"], "L1")
        self.assertEqual(record["event_type"], "message_created")
        self.assertIn("SelamX", sent_text(sent))

    def test_ekle_level_swap_and_welcome_tiers(self):
        db, cog, ctx, sent = self._cog_ctx()
        run(cog.akis_ekle.callback(
            cog, ctx,
            rest="SwapX from=level-swap revoke_role=Eski grant_role=Yeni "
                 "min_level=15"))
        run(cog.akis_ekle.callback(
            cog, ctx, rest="HosX from=welcome-voice text=Selam {user}"))
        self.assertEqual([r["tier"] for r in db.created], ["L1", "L0"])
        self.assertEqual(
            db.created[0]["conditions"],
            [{"kind": "level_at_least", "level": 15}])

    def test_ekle_unknown_preset_localized(self):
        db, cog, ctx, sent = self._cog_ctx()
        run(cog.akis_ekle.callback(
            cog, ctx, rest="X from=boyle-bir-sey channel=genel"))
        self.assertEqual(db.created, [])
        expected = TR["unknown_preset"].format(preset="boyle-bir-sey")
        self.assertIn(expected, sent_text(sent))

    def test_templates_command_lists_presets(self):
        db, cog, ctx, sent = self._cog_ctx()
        run(cog.akis_templates.callback(cog, ctx))
        text = sent_text(sent)
        self.assertIn(TR["templates_title"], text)
        self.assertIn(TR["templates_usage"], text)
        for name in ("person-watch", "person-speak", "selam-reaction",
                     "level-swap", "welcome-voice", "burst-alert",
                     "voice-vip"):
            self.assertIn(name, text)
        self.assertEqual(db.created, [])

    def test_templates_denied_without_manager(self):
        db, cog, ctx, sent = self._cog_ctx(manage=False)
        run(cog.akis_templates.callback(cog, ctx))
        self.assertIn(TR["no_permission"], sent_text(sent))

    def test_templates_listing_channel_before_text(self):
        # Defense in depth: the rendered examples put channel=
        # before text= so even a copy that ignores tokenization
        # order cannot swallow the channel into the text.
        db, cog, ctx, sent = self._cog_ctx()
        run(cog.akis_templates.callback(cog, ctx))
        for line in sent_text(sent).splitlines():
            if "from=person-watch" in line or "from=welcome-voice" in line:
                self.assertLess(line.index("channel="),
                                line.index("text="), line)


class TestLocaleParity(unittest.TestCase):
    def test_new_keys_in_all_five_locales(self):
        keys = ("unknown_preset", "templates_title", "templates_usage",
                "preset_selam_reaction", "preset_level_swap",
                "preset_welcome_voice", "preset_person_watch",
                "preset_person_speak", "preset_burst_alert",
                "preset_voice_vip")
        for lang in ("tr", "en", "de", "es", "fr"):
            fl = load_locale(lang)
            for key in keys:
                self.assertIn(key, fl, f"{lang}.{key}")
                self.assertTrue(fl[key].strip(), f"{lang}.{key}")
                self.assertNotEqual(fl[key], key)
            self.assertIn("templates", fl["help"], lang)
            self.assertIn("templates", fl["unknown_subcommand"], lang)
            self.assertIn("{preset}", fl["unknown_preset"], lang)

    def test_examples_show_channel_before_text_all_locales(self):
        for lang in ("tr", "en", "de", "es", "fr"):
            fl = load_locale(lang)
            for key in ("preset_person_watch", "preset_welcome_voice"):
                line = fl[key]
                self.assertLess(line.index("channel="),
                                line.index("text="), f"{lang}.{key}")


class TestPersonPresetsViaParser(unittest.TestCase):
    """Integration6 unification pin: person-watch/person-speak (core
    registry, presetwatch) expand through the bot parser grammar."""

    def test_person_watch_and_speak_via_parser(self):
        data, reason = parse(
            "WatchX from=person-watch user=<@12345> text=hi there {user}")
        self.assertEqual(reason, "")
        self.assertEqual(data["event_type"], "voice_join")
        self.assertEqual(data["conditions"],
                         [{"kind": "actor_is", "actor_id": "12345"}])
        self.assertEqual(data["actions"][0]["kind"], "send_message")
        data, reason = parse(
            "SpeakX from=person-speak user=12345 content=selam")
        self.assertEqual(reason, "")
        self.assertEqual(data["event_type"], "message_created")
        self.assertEqual(
            data["conditions"],
            [{"kind": "actor_is", "actor_id": "12345"},
             {"kind": "content_contains", "literal": "selam"}])
        data, reason = parse("WatchX from=person-watch user=@Rol")
        self.assertEqual((data, reason), (None, "bad_actor"))


if __name__ == "__main__":
    unittest.main()
