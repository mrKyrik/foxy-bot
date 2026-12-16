"""FLOW-NIGHT-6 person-watch / person-speak preset pins.

Scope: the unified preset registry in ``core/flows`` (the parser
presets selam-reaction / level-swap / welcome-voice merged into the
same ``PRESET_REGISTRY`` — one preset system; expansion is plain
rule dicts through ``validate_rule``). Covers expansion shapes,
defaults (English default text, Turkish via locale), param
validation, unknown preset/param errors reusing existing locale
keys, and 5-locale presence of every reason expand_preset can
return.
"""
import json
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from core import flows as fc  # noqa: E402

USER_ID = "123456789012345678"
OTHER_ID = "223456789012345678"
CHANNEL_ID = "2002"
NONASCII_ID = "١٢٣٤٥٦٧٨٩٠١٢٣٤٥٦٧٨"


class TestPersonWatch(unittest.TestCase):
    def test_default_expansion_validates(self):
        rule, reason = fc.expand_preset("person-watch", {"user": USER_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "voice_join")
        self.assertEqual(rule["conditions"],
                         [{"kind": "actor_is", "actor_id": USER_ID}])
        self.assertEqual(rule["actions"], [{
            "kind": "send_message",
            "template": "{user} joined the voice channel!",
            "channel_id": None,
        }])
        ok, vreason, normalised = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)
        self.assertEqual(normalised, rule)

    def test_turkish_default_via_locale(self):
        rule, reason = fc.expand_preset(
            "person-watch", {"user": USER_ID}, locale="tr")
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["template"],
                         "{user} sese katıldı!")

    def test_unknown_locale_falls_back_to_english(self):
        rule, reason = fc.expand_preset(
            "person-watch", {"user": USER_ID}, locale="xx")
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["template"],
                         "{user} joined the voice channel!")

    def test_user_forms_and_custom_text_and_channel(self):
        for user in (USER_ID, int(USER_ID), f"<@{USER_ID}>", f"<@!{USER_ID}>"):
            rule, reason = fc.expand_preset(
                "person-watch",
                {"user": user, "text": "hey {user}", "channel": CHANNEL_ID})
            self.assertEqual(reason, "ok", repr(user))
            self.assertEqual(rule["conditions"][0]["actor_id"], USER_ID)
            self.assertEqual(rule["actions"][0]["template"], "hey {user}")
            self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)
        rule, reason = fc.expand_preset(
            "person-watch",
            {"user": USER_ID, "channel": f"<#{CHANNEL_ID}>"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)

    def test_expanded_rule_matches_only_that_person(self):
        rule, reason = fc.expand_preset("person-watch", {"user": USER_ID})
        self.assertEqual(reason, "ok")
        self.assertTrue(fc.conditions_match(
            rule["conditions"], {"actor_id": USER_ID}))
        self.assertFalse(fc.conditions_match(
            rule["conditions"], {"actor_id": OTHER_ID}))

    def test_graph_round_trip(self):
        rule, reason = fc.expand_preset(
            "person-watch", {"user": USER_ID, "channel": CHANNEL_ID})
        self.assertEqual(reason, "ok")
        graph = fc.rule_to_graph(rule)
        ok, greason, back = fc.graph_to_rule(graph, name=rule["name"])
        self.assertTrue(ok, greason)
        self.assertEqual(back["conditions"], rule["conditions"])
        self.assertEqual(back["actions"], rule["actions"])


class TestTextTermination(unittest.TestCase):
    """Direct ``expand_preset`` dict calls: an unquoted ``text``
    value terminates at the next known preset param token, so a
    verbatim templates copy (``text=... channel=...``) keeps its
    channel instead of polluting the template."""

    def test_person_watch_text_swallowing_channel(self):
        rule, reason = fc.expand_preset("person-watch", {
            "user": USER_ID, "text": "{user} joined! channel=2002"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["template"], "{user} joined!")
        self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)

    def test_welcome_voice_text_swallowing_channel_and_cooldown(self):
        rule, reason = fc.expand_preset("welcome-voice", {
            "text": "Welcome {user}! channel=2002 cooldown=30"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["template"], "Welcome {user}!")
        self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)
        self.assertEqual(rule["cooldown_seconds"], 30)

    def test_swallowed_param_duplicating_explicit_param_rejected(self):
        rule, reason = fc.expand_preset("welcome-voice", {
            "text": "Welcome {user}! channel=2002", "channel": CHANNEL_ID})
        self.assertIsNone(rule)
        self.assertEqual(reason, "unknown_option")

    def test_plain_text_without_token_unchanged(self):
        rule, reason = fc.expand_preset("welcome-voice", {
            "text": "Welcome to the channel {user}!"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["template"],
                         "Welcome to the channel {user}!")
        self.assertIsNone(rule["actions"][0].get("channel_id"))


class TestPersonSpeak(unittest.TestCase):
    def test_default_expansion_validates(self):
        rule, reason = fc.expand_preset("person-speak", {"user": USER_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "message_created")
        self.assertEqual(rule["conditions"],
                         [{"kind": "actor_is", "actor_id": USER_ID}])
        self.assertEqual(rule["actions"],
                         [{"kind": "add_reaction", "emoji": "👀"}])
        ok, vreason, _ = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)

    def test_content_contains_and_custom_emoji(self):
        rule, reason = fc.expand_preset(
            "person-speak",
            {"user": USER_ID, "emoji": "🔥", "content_contains": "selam"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["conditions"], [
            {"kind": "actor_is", "actor_id": USER_ID},
            {"kind": "content_contains", "literal": "selam"},
        ])
        self.assertEqual(rule["actions"][0]["emoji"], "🔥")
        ok, vreason, _ = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)


class TestUnifiedPresets(unittest.TestCase):
    def test_registry_is_the_seven(self):  # FLOW22: now nine
        self.assertEqual(set(fc.PRESET_REGISTRY), {
            "person-watch", "person-speak", "selam-reaction",
            "level-swap", "welcome-voice", "burst-alert", "voice-vip",
            "member-count-milestone", "quiet-hours"})
        self.assertIs(fc.PRESETS, fc.PRESET_REGISTRY)

    def test_selam_reaction_defaults_and_overrides(self):
        rule, reason = fc.expand_preset(
            "selam-reaction", {"channel": CHANNEL_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "message_created")
        self.assertEqual(rule["conditions"], [
            {"kind": "channel_is", "channel_id": CHANNEL_ID},
            {"kind": "content_contains", "literal": "selam"},
        ])
        self.assertEqual(rule["actions"],
                         [{"kind": "add_reaction", "emoji": "👋"}])
        rule, reason = fc.expand_preset("selam_reaction", {
            "channel": f"<#{CHANNEL_ID}>", "emoji": "🔥",
            "content": "merhaba", "cooldown": "60"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["conditions"][1]["literal"], "merhaba")
        self.assertEqual(rule["cooldown_seconds"], 60)

    def test_level_swap_defaults_and_overrides(self):
        rule, reason = fc.expand_preset("level-swap", {
            "revoke_role": "4003", "grant_role": "<@&4004>"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "level_up")
        self.assertEqual(rule["conditions"],
                         [{"kind": "level_at_least", "level": 10}])
        self.assertEqual(rule["actions"], [
            {"kind": "revoke_role", "role_id": "4003"},
            {"kind": "grant_role", "role_id": "4004"},
        ])
        rule, reason = fc.expand_preset("level-swap", {
            "revoke_role": "4003", "grant_role": "4004", "min_level": 25})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["conditions"][0]["level"], 25)

    def test_welcome_voice_defaults_and_overrides(self):
        rule, reason = fc.expand_preset("welcome-voice", {})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "voice_join")
        self.assertEqual(rule["conditions"], [])
        self.assertEqual(rule["actions"][0]["template"], "Welcome {user}!")
        rule, reason = fc.expand_preset(
            "welcome-voice", {}, locale="tr")
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["template"],
                         "Hoş geldin {user}!")
        rule, reason = fc.expand_preset("welcome-voice", {
            "text": "Selam {user}", "channel": CHANNEL_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)

    def test_unified_errors(self):
        cases = [
            ("selam-reaction", {}, "bad_channel"),
            ("selam-reaction", {"channel": "genel"}, "bad_channel"),
            ("selam-reaction",
             {"channel": CHANNEL_ID, "emoji": "x"}, "bad_emoji"),
            ("selam-reaction",
             {"channel": CHANNEL_ID, "content_contains": ""},
             "bad_condition"),
            ("level-swap", {"grant_role": "4004"}, "bad_role"),
            ("level-swap",
             {"revoke_role": "4003", "grant_role": "4004",
              "min_level": "abc"}, "bad_level"),
            ("level-swap",
             {"revoke_role": "4003", "grant_role": "4004",
              "min_level": 0}, "bad_level"),
            ("welcome-voice", {"channel": "yok"}, "bad_channel"),
            ("welcome-voice", {"text": ""}, "bad_template"),
            ("welcome-voice", {"cooldown": 99999}, "bad_cooldown"),
            ("welcome-voice", {"cooldown": "abc"}, "bad_cooldown"),
            ("person-watch",
             {"user": USER_ID, "cooldown": -1}, "bad_cooldown"),
        ]
        for preset, params, expected in cases:
            rule, reason = fc.expand_preset(preset, params)
            self.assertIsNone(rule, params)
            self.assertEqual(reason, expected, params)

    def test_cooldown_carried_only_when_supplied(self):
        rule, reason = fc.expand_preset(
            "person-watch", {"user": USER_ID, "cooldown": 30})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["cooldown_seconds"], 30)
        rule, reason = fc.expand_preset("person-watch", {"user": USER_ID})
        self.assertEqual(reason, "ok")
        self.assertNotIn("cooldown_seconds", rule)


class TestPresetErrors(unittest.TestCase):
    def test_unknown_preset_and_param(self):
        rule, reason = fc.expand_preset("person-wave", {"user": USER_ID})
        self.assertIsNone(rule)
        self.assertEqual(reason, "unknown_option")
        rule, reason = fc.expand_preset(
            "person-watch", {"user": USER_ID, "bogus": 1})
        self.assertIsNone(rule)
        self.assertEqual(reason, "unknown_option")
        rule, reason = fc.expand_preset(
            "person-speak", {"user": USER_ID, "text": "hi"})
        self.assertIsNone(rule)
        self.assertEqual(reason, "unknown_option")

    def test_bad_user(self):
        for params in ({}, {"user": ""}, {"user": None}, {"user": True},
                       {"user": NONASCII_ID}, {"user": "Alice"},
                       {"user": "<@&4003>"}, {"user": "<#2002>"}):
            rule, reason = fc.expand_preset("person-watch", params)
            self.assertIsNone(rule, params)
            self.assertEqual(reason, "bad_actor", params)

    def test_bad_channel_text_emoji_content(self):
        cases = [
            ("person-watch", {"user": USER_ID, "channel": "general"},
             "bad_channel"),
            ("person-watch", {"user": USER_ID, "channel": "<@123>"},
             "bad_channel"),
            ("person-watch", {"user": USER_ID, "text": ""}, "bad_template"),
            ("person-watch", {"user": USER_ID, "text": "hi {nope}"},
             "bad_template"),
            ("person-speak", {"user": USER_ID, "emoji": "abc"}, "bad_emoji"),
            ("person-speak", {"user": USER_ID, "emoji": ""}, "bad_emoji"),
            ("person-speak", {"user": USER_ID, "content_contains": ""},
             "bad_condition"),
            ("person-speak",
             {"user": USER_ID, "content_contains": " padded "},
             "bad_condition"),
            ("person-speak",
             {"user": USER_ID, "content_contains": "x" * 129},
             "bad_condition"),
        ]
        for preset, params, expected in cases:
            rule, reason = fc.expand_preset(preset, params)
            self.assertIsNone(rule, params)
            self.assertEqual(reason, expected, params)

    def test_lookup_and_alias_forms(self):
        self.assertIsNotNone(fc.preset_registry_entry("person-watch"))
        self.assertIsNotNone(fc.preset_registry_entry("Person_Watch"))
        self.assertIsNone(fc.preset_registry_entry("nope"))
        self.assertIsNone(fc.preset_registry_entry(None))
        rule, reason = fc.expand_preset(
            "person_watch", user_id=USER_ID, channel_id=CHANNEL_ID)
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)


class TestPresetLocales(unittest.TestCase):
    def test_every_reason_is_an_existing_key_in_all_locales(self):
        for lang in ("tr", "en", "de", "es", "fr"):
            path = os.path.join(PROJECT_ROOT, "locales", f"{lang}.json")
            with open(path, encoding="utf-8") as fh:
                flows = json.load(fh)["flows"]
            for reason in fc.PRESET_REASONS - {"ok"}:
                self.assertIn(reason, flows, f"{lang}:{reason}")
            for name in fc.PRESET_REGISTRY:
                key = f"preset_{name.replace('-', '_')}"
                self.assertIn(key, flows, f"{lang}:{key}")


if __name__ == "__main__":
    unittest.main()
