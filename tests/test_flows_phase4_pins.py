"""FLOW6 Phase-4 red-team pins (base night/flow6-presetwatch @aa45c6a5).

Scope note: on this base the reachable new kinds are ``actor_is``,
the unified presets (person-watch/person-speak/selam-reaction/
level-swap/welcome-voice) and their parser sugar. Boolean
combinators are NOT present on this base and are not probed here.
The ``send_embed`` action kind is likewise absent from
ACTION_TIERS / GRAPH_PARAM_KEYS / validate_rule on this base
(only an unrelated local variable in Events/voice.py carries the
name), so colour/template/footer render-cap bypasses are NOT
pinnable here — see the red-team report residuals.

Every test below is a CONFIRMED issue on this base, written as a
failing pin (expected secure behaviour). Severity in docstrings:
MEDIUM = save-time accepts a wrong-typed security target;
LOW = hardening/consistency/robustness gaps with mitigations
downstream (ceiling re-checks, AllowedMentions off, fail-closed
live matching).
"""
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import _dry_run_member, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "999999999999999999"
USER_ID = "123456789012345678"
OTHER_USER_ID = "223456789012345678"
CHANNEL_ID = "200200200200200200"
ROLE_ID = "400400400400400400"
OLD_ROLE_ID = "400300400300400300"
# Arabic-Indic rendering of USER_ID's digits: str.isdigit() is True,
# int() parses it, but it is not an ASCII snowflake.
NONASCII_ID = USER_ID.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
NONASCII_EMOJI = "<a:wave:" + "١٢٣٤٥٦٧٨" + ">"


def make_guild():
    role = SimpleNamespace(id=int(ROLE_ID), name="Mod")
    old = SimpleNamespace(id=int(OLD_ROLE_ID), name="Old")
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="general")
    victim = SimpleNamespace(id=int(USER_ID), name="Victim",
                             display_name="Victim", bot=False, roles=[])
    author = SimpleNamespace(id=999, name="Author",
                             display_name="Author", bot=False, roles=[])
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=999,
        roles=[role, old], channels=[channel], members=[victim, author])
    guild.get_channel = lambda cid: channel if str(cid) == CHANNEL_ID else None
    guild.get_member = lambda mid: victim if int(mid) == int(USER_ID) else None
    return guild, victim, author


class TestParserTypeLaundering(unittest.TestCase):
    """MEDIUM: expand_flow_preset/_extract_id launders object types.

    _extract_id resolves ANY mention kind (<@&role>, <#channel>,
    <@user>) and ANY guild name (roles searched before channels)
    to bare digits before core's typed _preset_id regexes ever see
    the original form, so a role mention passes as a channel and a
    channel mention/name passes as a grant_role role_id — forms
    core expand_preset rejects outright when called directly.
    """

    def test_channel_param_rejects_role_and_user_targets(self):
        guild, _victim, _author = make_guild()
        for channel in (f"<@&{ROLE_ID}>", f"<@{USER_ID}>", "Mod"):
            data, reason = parse_add_rest(
                f"w from=person-watch user={USER_ID} channel={channel}",
                guild_id=GUILD_ID, guild=guild)
            self.assertIsNone(data, channel)
            self.assertEqual(reason, "bad_channel", channel)

    def test_selam_channel_condition_rejects_user_target(self):
        guild, _victim, _author = make_guild()
        data, reason = parse_add_rest(
            f"s from=selam-reaction channel=<@{USER_ID}>",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "bad_channel")

    def test_role_params_reject_channel_and_user_targets(self):
        guild, _victim, _author = make_guild()
        for grant in (f"<#{CHANNEL_ID}>", f"<@{USER_ID}>", "general"):
            data, reason = parse_add_rest(
                f"s from=level-swap revoke_role=<@&{OLD_ROLE_ID}> "
                f"grant_role={grant}",
                guild_id=GUILD_ID, guild=guild)
            self.assertIsNone(data, grant)
            self.assertEqual(reason, "bad_role", grant)
        data, reason = parse_add_rest(
            f"s from=level-swap revoke_role=<@{USER_ID}> "
            f"grant_role=<@&{ROLE_ID}>",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "bad_role")


class TestParserTokenisation(unittest.TestCase):
    def test_embedded_mention_in_junk_rejected(self):
        """LOW: _extract_* use .search(), so junk<@id>junk and
        <#id>junk resolve, while core's typed regexes are anchored."""
        guild, _victim, _author = make_guild()
        data, reason = parse_add_rest(
            f"w from=person-watch user=junk<@{USER_ID}>junk",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "bad_actor")
        data, reason = parse_add_rest(
            f"w from=person-watch user={USER_ID} channel=<#{CHANNEL_ID}>junk",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "bad_channel")

    def test_duplicate_preset_tokens_rejected(self):
        """LOW: exact duplicate key=value preset tokens silently
        last-win in the parser params dict; core rejects duplicate
        canonical params (user + user_id alias) but the parser
        collapses exact duplicates before core ever sees them."""
        guild, _victim, _author = make_guild()
        data, reason = parse_add_rest(
            f"w from=person-watch user=<@{OTHER_USER_ID}> user=<@{USER_ID}>",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "unknown_option")
        data, reason = parse_add_rest(
            f"w from=person-watch user={USER_ID} "
            f"channel=<#{CHANNEL_ID}> channel=<#{ROLE_ID}>",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "unknown_option")

    def test_from_token_inside_normal_text_does_not_reroute(self):
        """LOW: a " from=" substring inside a normal pipe-grammar
        text= template reroutes the whole parse into preset
        grammar (unknown_preset) instead of building the rule."""
        guild, _victim, _author = make_guild()
        data, reason = parse_add_rest(
            "n | on=voice_join | action=send_message text=hi from=there how",
            guild_id=GUILD_ID, guild=guild)
        self.assertEqual(reason, "")
        self.assertIsNotNone(data)
        self.assertEqual(data["actions"][0]["template"], "hi from=there how")


class TestPresetParamSmuggling(unittest.TestCase):
    def test_kwargs_do_not_silently_override_params(self):
        """LOW: expand_preset merges kwargs over the params dict
        before the duplicate-canonical check, so a caller passing
        both {"user": A} and user=B gets B with no error, unlike
        the alias-duplicate path which rejects."""
        rule, reason = fc.expand_preset(
            "person-watch", {"user": OTHER_USER_ID}, user=USER_ID)
        self.assertIsNone(rule)
        self.assertEqual(reason, "unknown_option")

    def test_oversized_int_params_reject_instead_of_raising(self):
        """LOW: _preset_int int()s unbounded digit strings; a
        >4300-digit value raises ValueError out of expand_preset
        instead of returning bad_cooldown/bad_level."""
        rule, reason = fc.expand_preset(
            "person-watch", {"user": USER_ID, "cooldown": "9" * 5000})
        self.assertIsNone(rule)
        self.assertEqual(reason, "bad_cooldown")
        rule, reason = fc.expand_preset("level-swap", {
            "revoke_role": OLD_ROLE_ID, "grant_role": ROLE_ID,
            "min_level": "9" * 5000})
        self.assertIsNone(rule)
        self.assertEqual(reason, "bad_level")


class TestPresetTextAndEmoji(unittest.TestCase):
    # DEFERRED (redteam4fix task decision): text= literal markup is
    # left accepted because the cog executor sends with
    # AllowedMentions(all False), so the markup cannot ping live;
    # this is display-spoofing only. Marked expectedFailure so the
    # suite stays green — remove the mark when core rejects it.
    @unittest.expectedFailure
    def test_text_literal_mention_markup_rejected(self):
        """LOW: text= literal role/user/channel mention markup is
        accepted by preset expansion and survives render_template
        verbatim (only @everyone/@here are neutralised). The cog
        sends with AllowedMentions(all False) today, so this is
        display spoofing, but core's own render contract claims
        safety even if that backstop is dropped."""
        for text in (f"hi <@&{ROLE_ID}>", f"hi <@{USER_ID}>",
                     f"hi <#{CHANNEL_ID}>"):
            rule, reason = fc.expand_preset(
                "person-watch", {"user": USER_ID, "text": text})
            self.assertIsNone(rule, text)
            self.assertEqual(reason, "bad_template", text)

    def test_custom_emoji_nonascii_digits_rejected(self):
        """LOW: _CUSTOM_EMOJI_RE \\d matches Unicode digits, so a
        custom-emoji reference with Arabic-Indic digits validates
        as an emoji (actor_is snowflakes were ASCII-hardened for
        exactly this class)."""
        rule, reason = fc.expand_preset(
            "person-speak", {"user": USER_ID, "emoji": NONASCII_EMOJI})
        self.assertIsNone(rule)
        self.assertEqual(reason, "bad_emoji")


class TestSnowflakeHardeningGaps(unittest.TestCase):
    def test_nonascii_snowflakes_rejected_for_other_kinds(self):
        """LOW: actor_is rejects non-ASCII snowflakes via
        _ascii_snowflake, but _is_snowflake (isdigit + len<=32)
        still accepts them for channel_is / grant_role /
        send_message channel_id, storing non-canonical rows that
        live matching can never satisfy in ASCII form."""
        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join",
            "conditions": [{"kind": "channel_is",
                            "channel_id": NONASCII_ID}],
            "actions": [{"kind": "send_message", "template": "hi"}]})
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")

        ok, reason, _ = fc.validate_rule({
            "event_type": "level_up", "conditions": [],
            "actions": [{"kind": "grant_role", "role_id": NONASCII_ID}]})
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_action_params")

        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join", "conditions": [],
            "actions": [{"kind": "send_message", "template": "hi",
                         "channel_id": NONASCII_ID}]})
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_action_params")

    def test_dry_run_member_nonascii_actor_is_stays_fail_closed(self):
        """LOW: live condition_matches fail-closes a tampered
        non-ASCII actor_is, but the cog dry-run preview resolves
        it to the real member via int() (which parses Arabic-Indic
        digits), so the preview satisfies a condition live firing
        never will. The web mirror already ASCII-guards this."""
        guild, victim, author = make_guild()
        ctx = SimpleNamespace(guild=guild, author=author, channel=None,
                              message=None)
        record = {
            "conditions": [{"kind": "actor_is", "actor_id": NONASCII_ID}],
            "actions": [{"kind": "send_message", "template": "hi"}],
        }
        member = _dry_run_member(ctx, record)
        self.assertIsNot(member, victim)
        self.assertIs(member, author)


if __name__ == "__main__":
    unittest.main()
