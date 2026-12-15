"""FLOW-NIGHT-5 template safety + payload completeness pin tests.

Scope: one populated-render test per template variable, the
event x variable matrix against ``Commands/flows.build_event`` /
``_synthetic_event`` (``TEMPLATE_VAR_EVENTS``), the hostile-payload
suite (mass-mention smuggling, raw mention markup, control/bidi
smuggling, brace injection, oversized values, non-ASCII snowflakes),
the dispatcher role-mention allowlist, and structured-parameter
proof (no template text reaches a command string or SQL).

Sandbox rule: pure unit tests with fakes only — no Discord gateway,
no production server.
"""
import os
import re
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import _synthetic_event, build_event  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
EVIL_ROLE_ID = "900000000000000099"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def fake_guild(**overrides):
    guild = SimpleNamespace(id=int(GUILD_ID), name="Srv<@&1>")
    for key, value in overrides.items():
        setattr(guild, key, value)
    return guild


def fake_member(**overrides):
    member = SimpleNamespace(
        id=int(ACTOR_ID), display_name="Evil@everyone\nsecond", bot=False, roles=(),
    )
    for key, value in overrides.items():
        setattr(member, key, value)
    return member


def fake_channel(**overrides):
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="#gen<@1>")
    for key, value in overrides.items():
        setattr(channel, key, value)
    return channel


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True,
        "owner_is_guild_owner": False,
        "owner_top_position": 10,
        "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles", "moderate_members"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members",
                            "send_messages", "view_channel"},
        "target_role_position": 5,
        "target_role_permissions": set(),
        "target_is_guild_owner": False,
        "panic_locked": False,
    }
    ctx.update(overrides)
    return ctx


FULL_TEMPLATE = "{user}|{user.id}|{user.name}|{server.name}|{channel}|{role}|{level}|{duration}"


def assert_no_unescaped_angle(case, rendered):
    """Every '<' in rendered output must be backslash-escaped."""
    for index, char in enumerate(rendered):
        if char == "<":
            case.assertTrue(
                index > 0 and rendered[index - 1] == "\\",
                f"unescaped '<' at {index}: {rendered!r}",
            )


# ---------------------------------------------------------------------------
# One populated render per variable
# ---------------------------------------------------------------------------

class TestPerVariable(unittest.TestCase):
    def test_user_mention(self):
        self.assertEqual(
            fc.render_template("{user}", {"user_id": ACTOR_ID}), f"<@{ACTOR_ID}>")

    def test_user_id(self):
        self.assertEqual(
            fc.render_template("{user.id}", {"user_id": ACTOR_ID}), ACTOR_ID)

    def test_user_name(self):
        self.assertEqual(
            fc.render_template("{user.name}", {"user_name": "Ada"}), "Ada")

    def test_server_name(self):
        self.assertEqual(
            fc.render_template("{server.name}", {"server_name": "Ada HQ"}), "Ada HQ")

    def test_channel_mention_and_name_fallback(self):
        self.assertEqual(
            fc.render_template("{channel}", {"channel_id": CHANNEL_ID}),
            f"<#{CHANNEL_ID}>")
        self.assertEqual(
            fc.render_template("{channel}", {"channel_name": "general"}), "general")

    def test_role_mention_and_name_fallback(self):
        self.assertEqual(
            fc.render_template("{role}", {"role_id": ROLE_ID}), f"<@&{ROLE_ID}>")
        self.assertEqual(
            fc.render_template("{role}", {"role_name": "Mods"}), "Mods")

    def test_level(self):
        self.assertEqual(fc.render_template("{level}", {"level": 15}), "15")

    def test_duration(self):
        self.assertEqual(
            fc.render_template("{duration}", {"duration_minutes": 42}), "42")
        self.assertEqual(
            fc.render_template("{duration}", {"duration_minutes": 0}), "0")

    def test_absent_level_and_duration_render_empty_not_zero(self):
        self.assertEqual(fc.render_template("[{level}][{duration}]", {}), "[][]")

    def test_validate_template_accepts_duration_rejects_lookalikes(self):
        self.assertEqual(fc.validate_template("in voice {duration} min"), (True, "ok"))
        self.assertEqual(
            fc.validate_template("{duration_min}")[1], "unknown_template_var")
        self.assertEqual(fc.validate_template("{duration }")[0], True)


# ---------------------------------------------------------------------------
# Event x variable matrix (build_event + synthetic parity)
# ---------------------------------------------------------------------------

class TestEventMatrix(unittest.TestCase):
    CASES = {
        # event: (channel passed, level kwarg, duration kwarg)
        "level_up": (True, 15, None),
        "voice_join": (True, None, None),
        "voice_leave": (True, None, 42),
        "member_join": (False, None, None),
        "message_created": (True, None, None),
    }

    def _event(self, event_type):
        with_channel, level, duration = self.CASES[event_type]
        return build_event(
            event_type, fake_guild(), fake_member(),
            fake_channel() if with_channel else None,
            level=level, duration_minutes=duration,
        )

    def test_matrix_matches_template_var_events(self):
        populated = {
            "user": "user_id", "user.id": "user_id", "user.name": "user_name",
            "server.name": "server_name", "channel": "channel_id",
            "role": None, "level": "level", "duration": "duration_minutes",
        }
        for event_type in fc.EVENTS:
            event = self._event(event_type)
            rendered = fc.render_template(FULL_TEMPLATE, event["values"])
            fields = rendered.split("|")
            expected_present = {
                var for var, events in fc.TEMPLATE_VAR_EVENTS.items()
                if event_type in events
            }
            for var, field in zip(
                    ("user", "user.id", "user.name", "server.name",
                     "channel", "role", "level", "duration"), fields):
                if var in expected_present:
                    self.assertTrue(field, (event_type, var, rendered))
                    self.assertIsNotNone(event["values"].get(populated[var]),
                                         (event_type, var))
                else:
                    # role is dispatcher-filled only; others must be empty.
                    self.assertEqual(field, "", (event_type, var, rendered))

    def test_level_up_values_carry_level_and_channel(self):
        event = self._event("level_up")
        self.assertEqual(event["values"]["level"], 15)
        self.assertEqual(event["values"]["channel_id"], CHANNEL_ID)
        self.assertNotIn("duration_minutes", event["values"])

    def test_voice_leave_values_carry_duration(self):
        event = self._event("voice_leave")
        self.assertEqual(event["values"]["duration_minutes"], 42)
        self.assertNotIn("level", event["values"])

    def test_member_join_has_no_channel_level_or_duration(self):
        event = self._event("member_join")
        for key in ("channel_id", "channel_name", "level", "duration_minutes"):
            self.assertNotIn(key, event["values"])
        self.assertEqual(event["values"]["user_id"], ACTOR_ID)

    def test_rendered_hostile_names_are_safe_through_build_event(self):
        for event_type in fc.EVENTS:
            rendered = fc.render_template(FULL_TEMPLATE, self._event(event_type)["values"])
            lowered = rendered.lower()
            self.assertNotIn("@everyone", lowered)
            self.assertNotIn("@here", lowered.replace("@\u200bhere", ""))
            self.assertNotIn("\n", rendered)
            fields = rendered.split("|")
            # Name fields (user.name, server.name) must have no raw markup;
            # mention fields ({user}/{channel}) legitimately contain <@..>.
            assert_no_unescaped_angle(self, fields[2])
            assert_no_unescaped_angle(self, fields[3])

    def test_synthetic_event_mirrors_live_contract(self):
        guild = fake_guild()
        guild.get_channel = lambda _id: None
        author = fake_member()
        author.voice = None
        ctx = SimpleNamespace(guild=guild, author=author, channel=fake_channel())

        voice_record = {"id": "r1", "event_type": "voice_join", "conditions": [],
                        "actions": [{"kind": "send_message", "template": "hi"}]}
        voice_event = _synthetic_event(voice_record, ctx)
        self.assertNotIn("level", voice_event["values"])
        self.assertNotIn("duration_minutes", voice_event["values"])

        level_record = {"id": "r2", "event_type": "level_up", "conditions": [],
                        "actions": [{"kind": "send_message", "template": "hi"}]}
        level_event = _synthetic_event(level_record, ctx)
        self.assertEqual(level_event["values"]["level"], 15)


# ---------------------------------------------------------------------------
# Hostile payloads
# ---------------------------------------------------------------------------

class TestHostilePayloads(unittest.TestCase):
    def test_mass_mention_case_variants_broken_in_every_name_field(self):
        for key in ("user_name", "server_name", "channel_name", "role_name"):
            template = {
                "user_name": "{user.name}", "server_name": "{server.name}",
                "channel_name": "{channel}", "role_name": "{role}",
            }[key]
            rendered = fc.render_template(
                template, {key: "@Everyone @HERE @everyone @Here"})
            lowered = rendered.lower()
            self.assertNotIn("@everyone", lowered.replace("@\u200beveryone", ""))
            self.assertNotIn("@here", lowered.replace("@\u200bhere", ""))
            self.assertIn("@\u200beveryone", lowered)

    def test_raw_mention_markup_in_names_is_escaped(self):
        for payload in ("<@&900000000000000099>", "<@900000000000000099>",
                        "<#900000000000000099>", "<@!900000000000000099>"):
            rendered = fc.render_template("{user.name}", {"user_name": payload})
            assert_no_unescaped_angle(self, rendered)
            self.assertNotIn("<@&", rendered.replace("\\<", ""))

    def test_control_and_bidi_characters_stripped(self):
        payload = "a\x00b\x07c\x1fd\te\nf\rg\u202eh\u2066i\u200bj\ufeffk\x7f"
        rendered = fc.render_template("{user.name}", {"user_name": payload})
        for char in ("\x00", "\x07", "\x1f", "\t", "\n", "\r", "\u202e",
                     "\u2066", "\u200b", "\ufeff", "\x7f"):
            self.assertNotIn(char, rendered)
        self.assertEqual(rendered, "abcdefghijk")

    def test_zwsp_in_payload_cannot_preempt_mass_mention_defense(self):
        rendered = fc.render_template("{user.name}", {"user_name": "@\u200beveryone"})
        self.assertNotIn("@everyone", rendered.lower().replace("@\u200beveryone", ""))

    def test_markdown_escaped_in_names(self):
        rendered = fc.render_template(
            "{user.name}", {"user_name": "*a* `b` _c_ ~d~ |e| >f \\g"})
        for token in ("\\*", "\\`", "\\_", "\\~", "\\|", "\\>", "\\\\"):
            self.assertIn(token, rendered)

    def test_brace_injection_stays_inert_single_pass(self):
        values = {"user_id": ACTOR_ID, "level": 15, "user_name": "{user.id}"}
        self.assertEqual(fc.render_template("{user.name}", values), "{user.id}")
        values["user_name"] = "{level}"
        self.assertEqual(fc.render_template("{user.name}", values), "{level}")
        values["user_name"] = "{{user}} {cmdAdmin:ban @everyone}"
        rendered = fc.render_template("{user.name}", values)
        self.assertEqual(rendered, "{{user}} {cmdAdmin:ban @\u200beveryone}")

    def test_oversized_names_capped_at_100_in_every_field(self):
        big = "n" * 5000
        cases = (
            ("{user.name}", {"user_name": big}),
            ("{server.name}", {"server_name": big}),
            ("{channel}", {"channel_name": big}),
            ("{role}", {"role_name": big}),
        )
        for template, values in cases:
            rendered = fc.render_template(template, values)
            self.assertEqual(len(rendered), fc.MAX_NAME_CHARS, template)

    def test_oversized_and_non_ascii_snowflakes_render_empty(self):
        self.assertEqual(
            fc.render_template("{user}", {"user_id": "9" * 5000}), "")
        self.assertEqual(
            fc.render_template("{user.id}", {"user_id": "9" * 33}), "")
        # Arabic-Indic digits: str.isdigit() is True, ASCII check must refuse.
        self.assertEqual(
            fc.render_template("{user}", {"user_id": "١٢٣٤٥٦٧٨٩٠١٢٣٤٥٦٧٨"}), "")
        self.assertTrue("١٢٣".isdigit())

    def test_markup_in_id_fields_never_becomes_a_mention(self):
        rendered = fc.render_template(
            "{channel}", {"channel_id": "<@&1>", "channel_name": "safe"})
        self.assertEqual(rendered, "safe")
        rendered = fc.render_template(
            "{role}", {"role_id": "12345; DROP", "role_name": "safe"})
        self.assertEqual(rendered, "safe")

    def test_hostile_numeric_values_coerced_and_clamped(self):
        self.assertEqual(fc.render_template("{level}", {"level": -3}), "0")
        self.assertEqual(fc.render_template("{level}", {"level": "abc"}), "0")
        self.assertEqual(
            fc.render_template("{level}", {"level": "15; DROP TABLE x"}), "0")
        self.assertEqual(
            fc.render_template("{duration}", {"duration_minutes": -5}), "0")
        self.assertEqual(
            fc.render_template("{duration}", {"duration_minutes": "x"}), "0")

    def test_long_template_plus_long_name_rechecked_at_render(self):
        rendered = fc.render_template("{user.name}" + "x" * 1995,
                                      {"user_name": "n" * 5000})
        self.assertTrue(fc.rendered_too_long(rendered))


# ---------------------------------------------------------------------------
# Dispatcher role-mention allowlist
# ---------------------------------------------------------------------------

class TestRoleAllowlist(unittest.TestCase):
    def _dispatch(self, actions, values):
        rule = {
            "id": "rule-1", "name": "r", "event_type": "voice_join",
            "conditions": [], "actions": actions, "state": "enabled",
            "created_by": OWNER_ID, "owner_role_ids_snapshot": [],
        }
        event = {
            "type": "voice_join", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
            "actor_is_bot": False, "actor_role_ids": set(),
            "channel_id": CHANNEL_ID, "level": 0, "old_level": 0,
            "trace_id": "t", "depth": 0, "origin": "user", "values": values,
        }
        decisions, _ = fc.dispatch_decisions(
            event, [rule], ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter())
        return decisions

    def test_payload_role_id_never_rendered_without_configured_role(self):
        decisions = self._dispatch(
            [{"kind": "send_message", "template": "hi {role}"}],
            {"user_id": ACTOR_ID, "role_id": EVIL_ROLE_ID, "role_name": "evil"})
        rendered = [d["rendered"] for d in decisions if d.get("rendered")]
        self.assertEqual(rendered, ["hi "])

    def test_configured_role_wins_over_payload_role_id(self):
        decisions = self._dispatch(
            [{"kind": "grant_role", "role_id": ROLE_ID},
             {"kind": "send_message", "template": "hi {role}"}],
            {"user_id": ACTOR_ID, "role_id": EVIL_ROLE_ID})
        rendered = [d["rendered"] for d in decisions if d.get("rendered")]
        self.assertEqual(rendered, [f"hi <@&{ROLE_ID}>"])

    def test_configured_role_found_when_send_comes_first(self):
        decisions = self._dispatch(
            [{"kind": "send_message", "template": "hi {role}"},
             {"kind": "revoke_role", "role_id": ROLE_ID}],
            {"user_id": ACTOR_ID})
        rendered = [d["rendered"] for d in decisions if d.get("rendered")]
        self.assertEqual(rendered, [f"hi <@&{ROLE_ID}>"])

    def test_hostile_template_text_renders_as_inert_data(self):
        decisions = self._dispatch(
            [{"kind": "send_message",
              "template": "{user.name}'; DROP TABLE flow_rules; --"}],
            {"user_id": ACTOR_ID, "user_name": "@everyone"})
        rendered = [d["rendered"] for d in decisions if d.get("rendered") is not None]
        self.assertEqual(
            rendered, ["@\u200beveryone'; DROP TABLE flow_rules; --"])


# ---------------------------------------------------------------------------
# Structured parameters only: no template text in commands or SQL
# ---------------------------------------------------------------------------

class TestStructuredParamsOnly(unittest.TestCase):
    def _read(self, relpath):
        with open(os.path.join(PROJECT_ROOT, relpath), encoding="utf-8") as handle:
            return handle.read()

    def test_no_command_or_eval_surface_in_flow_modules(self):
        for relpath in ("core/flows.py", "Commands/flows.py"):
            source = self._read(relpath)
            self.assertNotIn("process_commands", source, relpath)
            self.assertNotIn("get_context(", source, relpath)
            self.assertNotIn("os.system", source, relpath)
            self.assertNotIn("subprocess", source, relpath)
            self.assertIsNone(re.search(r"(?<![\w.])eval\s*\(", source), relpath)
            self.assertIsNone(re.search(r"(?<![\w.])exec\s*\(", source), relpath)
            # No SQL line in the flow modules interpolates template text.
            for line in source.splitlines():
                if "SELECT" in line or "INSERT" in line or "UPDATE" in line:
                    self.assertNotIn("template", line, (relpath, line))

    def test_flow_store_uses_bound_parameters(self):
        source = self._read("core/database.py")
        for method in ("create_flow_rule", "update_flow_rule",
                       "record_flow_execution"):
            match = re.search(rf"async def {method}\b.*?(\n    async def |\n    def )",
                              source, re.DOTALL)
            self.assertIsNotNone(match, method)
            assert match is not None
            body = match.group(0)
            self.assertIn("?", body, method)
            self.assertNotIn(".format(", body, method)
            self.assertNotIn("% record", body, method)

    def test_hostile_template_validates_as_data_not_code(self):
        ok, reason, norm = fc.validate_rule({
            "event_type": "voice_join",
            "actions": [{"kind": "send_message",
                         "template": "{user.name}'; DROP TABLE flow_rules; -- "
                                     "f.ban @everyone"}],
        })
        self.assertTrue(ok, reason)
        self.assertEqual(norm["actions"][0]["kind"], "send_message")
        # The template is stored verbatim as a bound parameter value;
        # rendering never re-parses it (single-pass pinned above).
        self.assertIn("DROP TABLE", norm["actions"][0]["template"])


# ---------------------------------------------------------------------------
# Emission source pins
# ---------------------------------------------------------------------------

class TestEmissionPins(unittest.TestCase):
    def _read(self, relpath):
        with open(os.path.join(PROJECT_ROOT, relpath), encoding="utf-8") as handle:
            return handle.read()

    def test_voice_leave_emits_duration_minutes(self):
        source = self._read("Events/voice.py")
        self.assertIn("duration_minutes=duration_minutes", source)
        self.assertIn("duration_minutes = diff // 60", source)

    def test_all_four_emission_sites_present(self):
        self.assertIn('"level_up"', self._read("Commands/leveling.py"))
        self.assertGreaterEqual(
            self._read("Events/voice.py").count("emit_flow_event(self.bot"), 3)
        self.assertIn('"member_join"', self._read("Events/members.py"))

    def test_send_carries_allowlist_mentions_off(self):
        source = self._read("Commands/flows.py")
        self.assertIn("everyone=False, users=False, roles=False", source)


if __name__ == "__main__":
    unittest.main()
