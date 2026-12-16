"""Logic flows (FLOW-IMPL-1, Phase 1): closed event -> action automations.

An admin defines a rule (trigger + <=3 leaves total (FLOW6 boolean
combinators per FLOW-PHASE4-DESIGN §2: top-level entries are AND-ed;
an entry is a leaf, an OR group ``{"op": "or", "children": [...]}``,
or a NOT group ``{"op": "not", "children": [<one entry>]}``; group
nesting depth <=2 and the leaf cap stays 3 (design D3) — groups
reorganise leaves, they do not multiply them) + <=3 actions);
when the event occurs the deterministic dispatcher decides whether the
rule may fire and the bot executes only allowlisted, bounded actions.
The rule proposes; this code authorizes, bounds, and executes. There
is deliberately no generic "run a command" action, no scripting, no
regex and no template re-parsing in Phase 1 (see
``docs/night-shift/flows/FLOW-SECURITY-RESEARCH.md`` §4 and
``FLOW-EVENTS-CATALOG.md`` §5/§6). FLOW-P3 slice 3C adds a bounded
``invoke_command`` kind that selects a registered leaf adapter
(never generic command dispatch) behind a feature kill-switch that
defaults off; see the registry section below.

Guardrails implemented here (each pinned by tests):

- Permission ceiling (RES-1 §4.1): effective authority at fire time is
  bot ∩ rule-owner ∩ enable-time snapshot. Elevated-permission roles
  are never grantable by flows; timeout additionally needs the owner
  to hold Moderate Members at fire time.
- Loop prevention (RES-1 §4.2): bot-origin events never fire flows;
  a static cycle check runs at save; runtime depth cap 3 plus a
  per-trace visited set make re-entry a hard denial.
- Rate limits + breakers (RES-1 §4.3): token buckets per
  (rule,actor), per rule and per guild; rules fired per single event
  capped; denial/error storms suspend the rule.
- Kill switches (RES-1 §4.8): global env ``FLOW_ENABLED`` (default
  off), per-guild suspend flag and per-rule state — any one halts.
- Dry-run lifecycle (RES-1 §4.5): rules start as drafts, must pass a
  dry-run, and any edit returns an enabled rule to testing.
- Template safety (RES-1 §4.6): closed variable allowlist parsed at
  save, single-pass rendering at fire time, user-derived values
  escaped, rendered length re-checked, sends carry no mentions.
- Audit (RES-1 §4.7): every decision appends one ``flow_executions``
  row with metadata + hashes only (rendered content is never stored).

This module stays Discord-free: events, rules and ceiling contexts
are plain dicts so the security decisions can be pinned without a
gateway. ``Commands/flows.py`` resolves ids to Discord objects,
builds the ceiling context, and executes the allowed actions.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import time
import uuid
from datetime import datetime, timezone

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Closed vocabularies (Phase 1). Anything outside these sets is rejected
# at save time or denied at fire time — never silently ignored.
# ---------------------------------------------------------------------------

EVENTS = ("level_up", "voice_join", "voice_leave", "member_join", "message_created")
ACTIONS = (
    "send_message", "send_embed", "grant_role", "revoke_role", "timeout_member",
    # Phase 2 (FLOW-P2): reaction / nickname / capped rewards plus the
    # timeout undo path. Every kind stays closed and typed.
    "add_reaction", "set_nickname", "grant_xp", "grant_coins",
    "untimeout_member",
    # FLOW-P3 slice 3C (minimal v1): bounded leaf-adapter invocation.
    # The kind only SELECTS a key in INVOKE_REGISTRY below; it never
    # dispatches a discord.py command.
    "invoke_command",
)
ACTION_TIERS = {
    "send_message": "L0",
    # FLOW6 send_embed: L1 per FLOW-PHASE4-DESIGN §6 recommendation
    # (richer surface than send_message + embed_links gate; dry-run
    # required before first enable, no L0 bypass).
    "send_embed": "L1",
    "grant_role": "L1",
    "revoke_role": "L1",
    # The owner's "leave voice -> timeout" example ships capped in
    # Phase 1 (see catalog §5): <=60 min, >=1h per-(rule,user)
    # cooldown, bot-initiated-leave suppression, panic fail-closed.
    "timeout_member": "L2",
    # Phase 2 L1 actions (RES-1 §4.4): bounded below the intersection
    # ceiling (manage_nicknames / add_reactions for the bot and the
    # rule owner), per-fire/per-day caps for rewards, dry-run required
    # before first enable via the generic L1 lifecycle.
    "add_reaction": "L1",
    "set_nickname": "L1",
    "grant_xp": "L1",
    "grant_coins": "L1",
    # Undo path for a flow timeout (mod-panel untimeout parity): same
    # L2 gate as timeout_member and blocked while panic-locked, so a
    # flow can never lift an anti-nuke timeout mid-lock.
    "untimeout_member": "L2",
    # FLOW-P3 3C invoke is L2-tiered by default (design §3.5): dry-run
    # required before first enable via the generic L1/L2 lifecycle,
    # audit rows carry tier L2. INTEGRATION DEPENDENCY: the hash-bound
    # second-admin approval machinery (M-12 / RES-1 §4.8) is NOT
    # present on this base, so L2 here means exactly what it means
    # for timeout_member today (Deviation 1) — it must not be read
    # as approval-gated. When M-12 lands, invoke enable must consult
    # it (approval-compatible: the tier + rule_version hash are the
    # binding surface) instead of bypassing it; bot-tier invoke
    # stays deferred behind that machinery (design §3.2/D8).
    #
    # FLOW11 slowmode leaf (design D6, §3.5 recommendation adopted):
    # ``slowmode`` registers a per-key tier of L1 (see
    # INVOKE_REGISTRY["slowmode"]["tier"] and ``action_tier`` below) —
    # L1 invoker-tier with the owner-side ``manage_channels``
    # requirement re-checked live at every fire, dry-run required,
    # panic-blocked, seconds capped at 3600. ``rep_count`` keeps the
    # shipped L2 kind default, so existing L2 approval binding for
    # read-only invoke rules is unchanged.
    "invoke_command": "L2",
}
CONDITION_KINDS = ("level_at_least", "actor_has_role", "actor_lacks_role", "channel_is",
                   # Person-specific targeting: fires only when the event
                   # actor is exactly this user (e.g. that person joins
                   # voice / speaks). AND-combines with every other kind.
                   "actor_is",
                   # Phase 3A (FLOW-PHASE3 §4): closed literal matchers only,
                   # case-sensitive, no regex/glob in v1 (task slice 3A).
                   "content_exact", "content_prefix", "content_contains", "content_word",
                   # FLOW6-BURST: message velocity. The cog owns the
                   # rolling timestamp window and feeds prev/current
                   # counts on the event; this module stays pure.
                   "msg_burst",
                   # Alias surface (graph builders may spell the same
                   # condition message_velocity_at_least); validation
                   # normalises it to the canonical "msg_burst" kind.
                   "message_velocity_at_least",
                   # FLOW6 voice/stream duration conditions (v1, gated):
                   # cumulative in-process minutes fed via event ctx keys
                   # (see Commands/flows.VoiceTimeTracker); core stays pure.
                   "voice_minutes_at_least", "stream_minutes_at_least",
                   # FLOW22 core kinds: message-context (attachment /
                   # length), UTC hour window, guild member-count
                   # snapshot and actor account age. All fail closed
                   # when the cog-fed context field is absent (see
                   # _leaf_base_matches); core stays pure/read-only.
                   "content_has_attachment", "content_length_at_least",
                   "hour_in_window", "member_count_at_least",
                   "account_age_days_at_least")
BURST_CONDITION_KINDS = frozenset({"msg_burst", "message_velocity_at_least"})
BURST_CANONICAL_KIND = "msg_burst"
BURST_DEFAULT_COUNT = 20
BURST_DEFAULT_WINDOW_SECONDS = 180
BURST_MAX_COUNT = 100
BURST_MAX_WINDOW_SECONDS = 600
CONTENT_CONDITION_KINDS = frozenset({
    "content_exact", "content_prefix", "content_contains", "content_word"})
VOICE_TIME_CONDITION_KINDS = frozenset({
    "voice_minutes_at_least", "stream_minutes_at_least"})
# FLOW22: message-context kinds ride message_created only (like the
# literal CONTENT kinds) but are NOT literal matchers, so they stay
# out of CONTENT_CONDITION_KINDS (that set owns literal validation,
# the content-trigger feature gate and help-token parity).
MESSAGE_CONTEXT_CONDITION_KINDS = frozenset({
    "content_has_attachment", "content_length_at_least"})
# FLOW22 snapshot kinds: cog-fed at build time, stripped on hops,
# hop-closed at evaluation (a stale snapshot must never match a
# chained hop), and gateway-only in find_cycle — mirroring voice-time.
COREKIND_CONDITION_KINDS = MESSAGE_CONTEXT_CONDITION_KINDS | frozenset({
    "hour_in_window", "member_count_at_least",
    "account_age_days_at_least"})
CONTENT_LENGTH_MIN_CHARS_MIN = 1
CONTENT_LENGTH_MIN_CHARS_MAX = 2000
# Hard caps in code (10080 min = 7 days of accumulated presence per
# process lifetime). A rule row can never widen these.
VOICE_MINUTES_MAX = 10080
STREAM_MINUTES_MAX = 10080
CONTENT_LITERAL_MAX_CHARS = 128
CONTENT_EXAMINE_MAX_CHARS = 2000
RULE_STATES = ("draft", "testing", "enabled", "suspended", "disabled")
# Rule states in which a rule may fire live.
LIVE_STATE = "enabled"
# Rule states a dry-run may evaluate.
DRY_RUN_STATES = ("testing", "enabled", "suspended")

# Hard bounds (RES-1 §4.3/§4.8 + catalog §6.7). These live in code, not
# in rule rows, so tightening them is a code change.
MAX_RULES_PER_GUILD = 50
MAX_ENABLED_RULES_PER_GUILD = 50
MAX_ACTIONS_PER_RULE = 3
MAX_ROLE_OPS_PER_FIRE = 3
MAX_CONDITIONS_PER_RULE = 3
# Person-specific targeting cap: at most this many actor_is conditions
# per rule (v1 has no bulk user lists; each entry names one user).
MAX_ACTOR_IS_PER_RULE = 3
# FLOW6 boolean combinators (FLOW-PHASE4-DESIGN §2, decision D3):
# the leaf cap stays 3 in v1 — groups reorganise <=3 leaves, they do
# not multiply them (raising it is a separate owner decision). Both
# the top-level entry count and the total leaf count are capped at
# MAX_CONDITIONS_PER_RULE; group nesting depth is capped at 2
# (e.g. not -> or -> leaf).
MAX_LEAF_CONDITIONS_PER_RULE = MAX_CONDITIONS_PER_RULE
MAX_BOOL_GROUP_DEPTH = 2
BOOL_OPS = ("or", "not")
# Param key each leaf kind carries (used for strict unknown-key checks).
CONDITION_PARAM_KEYS = {
    "level_at_least": "level",
    "actor_has_role": "role_id",
    "actor_lacks_role": "role_id",
    "channel_is": "channel_id",
    "actor_is": "actor_id",
    "content_exact": "literal",
    "content_prefix": "literal",
    "content_contains": "literal",
    "content_word": "literal",
    # Burst leaves carry count+window_seconds (two params); the map
    # value names the primary param and burst branches special-case
    # the second key (see _validate_leaf_condition/_leaf_shape_ok).
    "msg_burst": "count",
    "message_velocity_at_least": "count",
    "voice_minutes_at_least": "minutes",
    "stream_minutes_at_least": "minutes",
    # FLOW22 kinds. content_has_attachment is paramless (None):
    # strict-key checks subtract this value harmlessly and the
    # branches special-case it. hour_in_window carries two params
    # (start_hour primary + end_hour), like the burst pair.
    "content_has_attachment": None,
    "content_length_at_least": "min_chars",
    "hour_in_window": "start_hour",
    "member_count_at_least": "min_count",
    "account_age_days_at_least": "min_days",
}
MAX_TEMPLATE_CHARS = 2000
# Discord embed field caps (FLOW6 send_embed): literal (saved) lengths
# are rejected past these; rendered overflow is clipped at fire time.
EMBED_TITLE_MAX_CHARS = 256
EMBED_DESCRIPTION_MAX_CHARS = 4096
EMBED_FOOTER_MAX_CHARS = 2048
MAX_NAME_CHARS = 100
TIMEOUT_MAX_MINUTES = 60
TIMEOUT_MIN_USER_COOLDOWN = 3600
# Phase 2 caps (catalog §6.7 defaults + task daily/weekly ceilings).
# Code-only constants: tightening a cap is a code change, never a
# rule-row edit, so a rule can never widen its own reward budget.
NICKNAME_MAX_CHARS = 32
NICKNAME_MAX_TEMPLATE_CHARS = 128
REACTION_MAX_CHARS = 32
XP_MAX_PER_FIRE = 1000
XP_DAILY_CAP_PER_USER = 5000
XP_WEEKLY_CAP_PER_USER = 20000
COINS_MAX_PER_FIRE = 10000
COINS_DAILY_CAP_PER_USER = 50000
COINS_WEEKLY_CAP_PER_USER = 200000
COINS_DAILY_CAP_GUILD = 1000000
DEPTH_CAP = 3
RULE_ACTOR_MIN_INTERVAL = 5
RULE_RATE_PER_MIN = 10
RULE_BURST = 20
GUILD_RATE_PER_MIN = 120
GUILD_BURST = 240
MAX_RULES_PER_EVENT = 5
# M-5 per-effect cap: effective sends per rule-fire, counting every
# kind in SEND_MESSAGE_ACTIONS together (channel-send today; no
# DM-send kind exists yet — a future one joins the set and shares
# this one cap instead of getting its own budget).
MAX_SENDS_PER_FIRE = 1
SEND_MESSAGE_ACTIONS = frozenset({"send_message", "send_embed", "invoke_command"})
# Dispatcher-side hard bound for a rule's actor cooldown (M-8):
# a tampered/negative value can never zero the interval, and an
# oversized one cannot exceed a day.
MAX_COOLDOWN_SECONDS = 86400
DAILY_GUILD_CAP = 10000
DENIAL_BREAKER_COUNT = 50
DENIAL_BREAKER_WINDOW = 60
ERROR_BREAKER_COUNT = 10
# Consecutive dangling-target denials (role/channel deleted after rule
# creation, member left, guild gone) before the rule is auto-suspended
# as flagged-broken (FLOW-NIGHT-6 item 1, RES-1 R14).
TARGET_MISSING_SUSPEND_COUNT = 3

# Discord permission flags that make a role never grantable by flows,
# regardless of snapshot (RES-1 §4.1.1 / §4.4 forbidden tier).
ELEVATED_ROLE_PERMISSIONS = frozenset({
    "administrator", "manage_guild", "manage_roles",
    "kick_members", "ban_members", "mention_everyone",
})

# Discord permission flag vocabulary (discord.py PermissionFlag names).
# A target-role flag outside this set is unknown to this build, so the
# elevated check fails closed instead of silently passing (L-3).
KNOWN_PERMISSION_FLAGS = frozenset({
    "create_instant_invite", "kick_members", "ban_members",
    "administrator", "manage_channels", "manage_guild", "add_reactions",
    "view_audit_log", "priority_speaker", "stream", "view_channel",
    "send_messages", "send_tts_messages", "manage_messages",
    "embed_links", "attach_files", "read_message_history",
    "mention_everyone", "use_external_emojis", "view_guild_insights",
    "connect", "speak", "mute_members", "deafen_members",
    "move_members", "use_vad", "change_nickname", "manage_nicknames",
    "manage_roles", "manage_webhooks", "manage_emojis",
    "use_application_commands", "request_to_speak", "manage_events",
    "manage_threads", "create_public_threads", "create_private_threads",
    "use_external_stickers", "send_messages_in_threads",
    "use_shared_voice_activity", "bypass_slowmode", "moderate_members",
    "send_polls", "use_soundboard", "pin_messages",
})


def has_elevated_flag(flags) -> bool:
    """True when a role-flag collection is elevated OR unprovable (L-3).

    Fail closed: ``None``, a non-collection (e.g. a bare string), a
    non-string entry, or any flag name outside
    ``KNOWN_PERMISSION_FLAGS`` counts as elevated — the grant path
    denies rather than trusting a fact shape it cannot interpret. An
    explicit empty collection is a proven non-elevated role.
    """
    if not isinstance(flags, (set, frozenset, list, tuple)):
        return True
    for flag in flags:
        if not isinstance(flag, str) or flag not in KNOWN_PERMISSION_FLAGS:
            return True
    return bool({str(f) for f in flags} & ELEVATED_ROLE_PERMISSIONS)

# Closed template variable allowlist (RES-1 §4.6.1).
TEMPLATE_VARS = ("user", "user.id", "user.name", "server.name", "channel",
                 "role", "level", "duration")
_TEMPLATE_VAR_RE = re.compile(r"\{([^{}]*)\}")
_MASS_MENTION_RE = re.compile(r"@(everyone|here)", re.IGNORECASE)
# "<" is escaped so payload text can never smuggle raw mention markup
# such as <@&123> / <#123> / <@123>; ">" likewise. "\" stays first so
# pre-existing backslashes are doubled before we add our own escapes.
_MD_SPECIALS = ("\\", "`", "*", "_", "~", "|", ">", "<", "[", "]", "(", ")", "#")
# Control / bidi / zero-width characters stripped from user-derived
# values before anything else (ZWJ/ZWNJ are kept: emoji sequences and
# legitimate names use them; the bidi override/isolate range and the
# LRM/RLM marks are the spoofing surface). Stripping runs before the
# mass-mention ZWSP insert, so our own ZWSP survives.
_UNSAFE_CHARS_RE = re.compile(
    "[\x00-\x1f\x7f\u061c\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff\ufffe\uffff]"
)
_UNSAFE_CHARS_MULTILINE_RE = re.compile(
    "[\x00-\x09\x0b-\x1f\x7f\u061c\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff\ufffe\uffff]"
)
# C0 controls + DEL never belong in a rendered value or output line;
# multiline text), never inside an escaped single-line value.
_VALUE_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
# Bidi overrides/isolates, directional marks, ZWSP and BOM: spoofing
# surface in template literals and nicknames (values already strip
# these via _UNSAFE_CHARS_RE; RT3-10 strips literal text too). ZWSP
# is stripped here, BEFORE the mass-mention break inserts our own.
_BIDI_CONTROL_RE = re.compile(
    "[\u061c\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff\ufffe\uffff]"
)
_OUTPUT_CONTROL_RE = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f"
    "\u061c\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff\ufffe\uffff]"
)
# Literal Discord mention markup in template text (<@id>, <@!id>,
# <@&id>, <#id>). Mentions generated by {user}/{channel}/{role}
# substitution are intended and preserved; literal ones are broken.
_LITERAL_MENTION_RE = re.compile(r"<(?:@!?&?|#)\d+>")

# Which Phase-1 events populate each template variable at emission
# time (Commands/flows.build_event is the emission side). "role" is
# special: no event populates it — the dispatcher fills it only from
# the rule's own configured grant_role/revoke_role actions, which is
# the role-mention allowlist policy (an event/payload-supplied role id
# is never rendered). "channel" is absent on member_join (the event
# has no natural channel); "level" exists only on level_up and
# "duration" (minutes, catalog E3) only on voice_leave.
TEMPLATE_VAR_EVENTS = {
    "user": EVENTS,
    "user.id": EVENTS,
    "user.name": EVENTS,
    "server.name": EVENTS,
    "channel": ("level_up", "voice_join", "voice_leave", "message_created"),
    "role": (),
    "level": ("level_up",),
    "duration": ("voice_leave",),
}

# Gate: a punitive-class action (timeout, and untimeout so a flow can
# never lift an anti-nuke timeout mid-lock) is blocked while the
# guild is panic-locked; unknown lock state fails closed (§6.2).
PUNITIVE_ACTIONS = frozenset({"timeout_member", "untimeout_member"})

# Actions whose concrete target is the event actor member. Target-side
# hierarchy/self checks apply to these at fire time (RES-1 §4.1.3,
# extended Phase 2 for timeout/nickname).
MEMBER_TARGET_ACTIONS = frozenset({
    "grant_role", "revoke_role", "timeout_member", "untimeout_member",
    "set_nickname", "grant_xp", "grant_coins",
})

# Guild-owner target guard exemptions (persona-p4 S09): the guard exists
# so a flow never *mutates* the guild owner (§4.1.3). These kinds do not
# mutate the event actor member at all: add_reaction reacts to the
# actor's message, and send_message/send_embed write to a channel (their
# ctx target is a channel, not the actor). Exempting them keeps
# selam-reaction working on an owner-authored message. Every other kind
# — grant_role/revoke_role/timeout_member/untimeout_member/set_nickname
# plus the ledger-crediting grant_xp/grant_coins — stays owner-protected,
# as does a mutating invoke_command (read-only invokes were already
# exempt; see guild_owner_target_denied).
GUILD_OWNER_EXEMPT_ACTIONS = frozenset({
    "add_reaction", "send_message", "send_embed",
})

# Custom-emoji reference: <:name:id> / <a:name:id> with a snowflake id.
_CUSTOM_EMOJI_RE = re.compile(r"^<a?:[A-Za-z0-9_]{2,32}:[0-9]{5,32}>$")

# A comma-separated second action inside a text= template
# (``text=hi, action=grant_xp ...``) is a multi-action guess folded
# into the message text (FLOW3 S10); reject it so the admin rewrites
# it with the ``|`` pipe form instead of silently losing the action.
_COMMA_ACTION_RE = re.compile(r",\s*action\s*=", re.IGNORECASE)

# Reference action -> events-it-can-emit table for the static cycle
# check (RES-1 §4.2 Layer 2; FLOW-P3 §5.2 internal-hop edges). Only
# internal cog-generated hops are declared here — gateway-visible
# side effects of bot actions (real role grants, real sends) are
# origin-suppressed and never chain (R13), so they earn no edge.
# `grant_xp` can level the target up, producing a `level_up` hop
# (leveling.add_xp decides the crossing and emits it; the cog
# captures that emission as a hop instead of dropping it);
# `send_message` produces a `message_created` hop carrying ids
# only — no content match view (FLOW-P3 §5.5). Every other kind
# explicitly emits nothing in v1; invoke adapters (3C) must declare
# any future edge here or `find_cycle` cannot see it.
ACTION_EMITTED_EVENTS = {
    "send_message": ("message_created",),
    "send_embed": ("message_created",),
    "grant_role": (),
    "revoke_role": (),
    "timeout_member": (),
    "add_reaction": (),
    "set_nickname": (),
    "grant_xp": ("level_up",),
    "grant_coins": (),
    "untimeout_member": (),
    # FLOW-P3 3C / FLOW11: invoke adapters declare no internal-
    # emission edge (design §3.7; slowmode's channel edit emits no
    # flow event, §3.6) — invoke can never chain.
    "invoke_command": (),
}


# Closed embed colour whitelist (FLOW6): a name from this table, a
# ``#RRGGBB`` / ``0xRRGGBB`` hex string, a decimal string, or an int in
# 0..0xFFFFFF. Anything else is rejected at save (``bad_color``) and
# denied at fire time for tampered rows — never passed through raw.
EMBED_COLORS = {
    "black": 0x000000, "white": 0xFFFFFF, "red": 0xED4245,
    "green": 0x57F287, "blue": 0x5865F2, "blurple": 0x5865F2,
    "yellow": 0xFEE75C, "gold": 0xF1C40F, "orange": 0xE67E22,
    "purple": 0x9B59B6, "pink": 0xEB459E, "teal": 0x1ABC9C,
    "grey": 0x95A5A6, "gray": 0x95A5A6, "dark": 0x232428,
}
_EMBED_HEX_RE = re.compile(r"^(?:#|0x)([0-9a-fA-F]{1,6})$")


def parse_embed_color(value):
    """Normalise an embed colour to an int in 0..0xFFFFFF, or None.

    Accepts whitelisted names (case-insensitive), ``#RRGGBB`` /
    ``0xRRGGBB`` hex strings, decimal digit strings, and ints.
    Booleans, floats, containers and out-of-range values reject.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 <= value <= 0xFFFFFF else None
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if not text:
        return None
    if text in EMBED_COLORS:
        return EMBED_COLORS[text]
    match = _EMBED_HEX_RE.match(text)
    if match:
        return int(match.group(1), 16)
    if text.isdigit():
        number = int(text, 10)
        return number if 0 <= number <= 0xFFFFFF else None
    return None


def global_kill_switch_active(env=None) -> bool:
    """True when flows are globally off (``FLOW_ENABLED`` unset/off).

    Default is OFF at first deploy (RES-1 §4.8): the bot owner flips
    the env deliberately per rollout stage.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_ENABLED", "")).strip().lower() not in ("1", "true", "yes", "on")


def content_triggers_enabled(env=None) -> bool:
    """True only when ``FLOW_CONTENT_TRIGGERS_ENABLED`` is explicitly on.

    Per-feature kill-switch (design §6): default OFF, independent of the
    global ``FLOW_ENABLED`` gate. Rules using a ``content_*`` condition
    deny ``feature_off`` when this is off.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_CONTENT_TRIGGERS_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def burst_conditions_enabled(env=None) -> bool:
    """True only when ``FLOW_BURST_CONDITIONS_ENABLED`` is explicitly on.

    Per-feature kill-switch, default OFF, independent of the global
    ``FLOW_ENABLED`` and content gates. Rules using a ``msg_burst``
    condition deny ``feature_off`` when this is off.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_BURST_CONDITIONS_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")
def voice_time_conditions_enabled(env=None) -> bool:
    """True only when ``FLOW_VOICE_TIME_CONDITIONS_ENABLED`` is explicitly on.

    Per-feature kill-switch, default OFF, independent of the global
    ``FLOW_ENABLED`` gate. Rules using a ``voice_minutes_at_least`` /
    ``stream_minutes_at_least`` condition deny ``feature_off`` when
    this is off (mirrors the content-trigger gate).
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_VOICE_TIME_CONDITIONS_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def voice_persistence_enabled(env=None) -> bool:
    """True only when ``FLOW_VOICE_PERSISTENCE_ENABLED`` is explicitly on.

    Separate kill-switch for durable voice/stream totals
    (``flow_voice_day_totals``), default OFF and independent of
    ``FLOW_VOICE_TIME_CONDITIONS_ENABLED``: with it off the tracker is
    exactly the in-memory v1 (no DB reads or writes at all), so
    persistence can be rolled back without touching condition gating
    and vice versa. With it on, closed segments flush to the DB and
    the cog ctx adds the DB day-sum to the unflushed in-memory
    remainder. No backfill: totals start at zero on enable day.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_VOICE_PERSISTENCE_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def chaining_enabled(env=None) -> bool:
    """True only when flow->flow chaining is deliberately on.

    FLOW-P3 §6 per-feature gate ``FLOW_CHAINING_ENABLED``, default
    OFF: with it off, depth-0 firing is unaffected and declared
    hops drain as no-ops (nothing is enqueued). Independent of the
    global ``FLOW_ENABLED`` switch — both must be on for a hop.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_CHAINING_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


# Ephemeral content-bearing keys a hop must never carry (FLOW-P3
# §5.5): hops transport ids and numbers only, so a content
# condition can never match bot-generated text through a chain.
_HOP_STRIPPED_KEYS = ("_content_match_view", "content", "_content",
                      "message_content", "content_view",
                      "_burst_counts", "_burst_prev_counts",
                      "voice_minutes", "stream_minutes",
                      # FLOW22 snapshot/context keys: a hop must never
                      # carry the origin event's message/member/time
                      # snapshot (see COREKIND_CONDITION_KINDS).
                      "attachment_count", "content_length",
                      "event_hour_utc", "event_timestamp",
                      "guild_member_count", "member_count",
                      "actor_account_age_days", "account_age_days",
                      "actor_created_at", "account_created_at")


def build_hop_event(event, emitted_type, *, level=None, old_level=None,
                    channel_id=None, drop_message_ref=False, trace_id=None,
                    depth=None):
    """Build an internal hop event from ``event`` (FLOW-P3 §5.4).

    The hop inherits the origin guild, actor and trace verbatim —
    there is deliberately no guild parameter, so a hop can never
    cross guilds — and advances ``depth`` by one under
    ``origin="flow"`` + ``internal_hop=True``. Content-bearing keys
    are stripped; ``level``/``old_level``/``channel_id`` override
    only when explicitly given.
    """
    hop = dict(event or {})
    for key in _HOP_STRIPPED_KEYS:
        hop.pop(key, None)
    values = hop.get("values")
    hop["values"] = dict(values) if isinstance(values, dict) else values
    hop["type"] = emitted_type
    hop["origin"] = "flow"
    hop["internal_hop"] = True
    hop["depth"] = _coerce_int(hop.get("depth"), 0) + 1
    if depth is not None:
        hop["depth"] = _coerce_int(depth, 0)
    if trace_id:
        hop["trace_id"] = str(trace_id)
    if not hop.get("trace_id"):
        hop["trace_id"] = uuid.uuid4().hex
    if level is not None:
        hop["level"] = _coerce_int(level, 0)
        if isinstance(hop.get("values"), dict):
            hop["values"]["level"] = hop["level"]
    if old_level is not None:
        hop["old_level"] = _coerce_int(old_level, 0)
    if channel_id is not None:
        hop["channel_id"] = str(channel_id)
    if drop_message_ref:
        hop["message_id"] = None
    return hop
# ---------------------------------------------------------------------------
# FLOW-P3 slice 3C: bounded invoke_command (leaf-adapter registry).
#
# The action stores only a closed registry key + structured argv
# (``flow_args``); there is no command-line string anywhere (design
# §3.3). The executor in Commands/flows.py maps the key to a leaf
# adapter function — it never dispatches a discord.py command.
# Authority is invoker-tier per §3.2: the rule owner is the invoker,
# evaluated at fire time; the trigger actor is only a subject.
#
# v1 scope first shipped ONE read-only adapter (``rep_count``).
# FLOW11 adds the second leaf, ``slowmode`` — the only write in the
# design starter set (§3.6): one registry row here (mutating,
# panic_blocked, bounded ``seconds`` arg, owner+bot
# ``manage_channels``) plus its leaf in the cog.
#
# Tier decision (design §3.5/D6, recommendation adopted): slowmode is
# L1 invoker-tier in v1 — dry-run required before first enable via
# the shipped L1 lifecycle, single-manager enable, owner
# ``manage_channels`` re-checked live at every fire (§3.4.3), panic-
# blocked, reversible (0 = off), channel-scoped, audit-reasoned.
# That is strictly stronger at fire time than a bare L2 enable, and
# the flow cap (3600s) is stricter than the manual command's
# 21600s. ``rep_count`` keeps its shipped L2 kind default.
SLOWMODE_MAX_SECONDS = 3600

INVOKE_REGISTRY = {
    "rep_count": {
        "flow_command_key": "rep_count",
        # Manual surface mirrored: `rep count [@member]`.
        "manual_command": "rep count",
        # command_permissions key for the owner-as-invoker gate; the
        # manual command is public (no kumiho_check restriction).
        "permission_key": "rep",
        "default_access": "public",
        # Owner invokes; target is a read-only subject (design §3.2
        # identity trap: no adapter may act-as/debit the trigger actor).
        "actor_binding": "subject_read_only",
        "tier": "L2",
        "mutating": False,
        # Read-only adapters are not panic-blocked (design §3.4.3);
        # a future mutating adapter sets this True and unknown lock
        # state then fails closed.
        "panic_blocked": False,
        # Owner-scoped command cooldown (design §3.4.4): keyed
        # (key, guild, owner) in FlowLimiter, never trigger-actor or
        # per-rule keyed, so rule churn cannot refund it. The manual
        # command has no cooldown; this floor is the flow-side bound
        # that keeps a trigger from becoming a rep-count cannon.
        "cooldown_seconds": 5,
        # Bot must hold these in the OUTPUT channel at fire time.
        "bot_permissions": frozenset({"send_messages", "view_channel"}),
        "emitted_events": (),
        # Closed argv schema (design §3.3): ref enums or ASCII
        # snowflakes only. No free-text args exist in v1.
        "arg_schema": {
            "target_member_ref": {"enum": ("actor",), "default": "actor"},
            "target_channel_ref": {"enum": ("event",), "default": "event"},
        },
    },
    "slowmode": {
        "flow_command_key": "slowmode",
        # Manual surface mirrored: `kanal slowmode <seconds> [#channel]`
        # (Commands/administration/moderation.py slowmode; manual cap
        # 21600s, flow cap below is stricter per design §3.3/§3.6).
        "manual_command": "kanal slowmode",
        # Root command_permissions key for the slash manual path
        # (``_permission_key`` uses the root parent ``kanal``); the
        # manual gate is kumiho_check("owner").
        "permission_key": "kanal",
        "default_access": "owner",
        # The rule owner invokes as themselves; the trigger actor is
        # never a subject (no member ref in the argv schema at all).
        "actor_binding": "owner",
        # D6/§3.5 (see SLOWMODE_MAX_SECONDS note above): L1 invoker-tier.
        "tier": "L1",
        # The only mutating starter adapter: sets a channel's
        # slowmode delay (reversible, 0 = off).
        "mutating": True,
        # Channel-config write: blocked while panic-locked, unknown
        # lock state fails closed (design §3.4.3).
        "panic_blocked": True,
        # Owner-scoped command cooldown (design §3.4.4): the manual
        # command has no cooldown, so this 5s flow-side floor (plus
        # the per-(rule,actor) interval and guild buckets) bounds
        # on/off oscillation (§3.6).
        "cooldown_seconds": 5,
        # Bot must hold manage_channels in the TARGET channel now
        # (manual bot_has_permissions parity, design §3.4.3).
        "bot_permissions": frozenset({"manage_channels"}),
        # Owner must hold manage_channels (or Administrator / guild
        # ownership) live at fire time, re-checked in the ceiling
        # layer alongside the kumiho owner-as-invoker gate.
        "owner_permissions": frozenset({"manage_channels"}),
        # A channel edit emits no flow event (design §3.6/§3.7).
        "emitted_events": (),
        # Closed argv schema (design §3.3): bounded int seconds
        # (required, 0..3600 — stricter than the manual 21600 cap)
        # plus the channel ref (event channel or a snowflake).
        "arg_schema": {
            "seconds": {
                "type": "int", "min": 0, "max": SLOWMODE_MAX_SECONDS,
                "required": True,
            },
            "target_channel_ref": {"enum": ("event",), "default": "event"},
        },
    },
}

# Invoke audit reason codes (design §3.8, stable strings).
INVOKE_REASONS = frozenset({
    "invoke_not_allowlisted", "invoke_guild_denied", "invoke_owner_lost",
    "invoke_bot_lost", "invoke_cooldown", "invoke_bad_args",
    "invoke_panic_locked", "invoke_feature_off",
})

_INVOKE_ARG_TOKEN_RE = re.compile(r"\A[A-Za-z0-9_-]+\Z")
_INVOKE_SNOWFLAKE_RE = re.compile(r"\A[0-9]{5,32}\Z")


def invoke_kill_switch_active(env=None) -> bool:
    """True when invoke_command is off (``FLOW_INVOKE_ENABLED`` unset).

    Per-feature kill-switch (design §6), independent of the global
    FLOW_ENABLED switch. Default OFF at first deploy; rule rows using
    invoke stay inert (denied ``invoke_feature_off``) while it is off.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_INVOKE_ENABLED", "")).strip().lower() not in ("1", "true", "yes", "on")


# --- feature_off display mapping (locale ``flows.feature_off``) ----------
# Audit reason codes stay ``feature_off`` / ``invoke_feature_off``
# unchanged; this mapping only names the bot-owner env switch an admin
# must flip, for bot/web replies. Not a kill-switch (kill_switch_*),
# ceiling, rate or any other denial: those map to None here so their
# replies stay unchanged.
FEATURE_OFF_REASONS = frozenset({"feature_off", "invoke_feature_off"})

FLOW_SWITCH_FLOW_ENABLED = "FLOW_ENABLED"
FLOW_SWITCH_CONTENT_TRIGGERS_ENABLED = "FLOW_CONTENT_TRIGGERS_ENABLED"
FLOW_SWITCH_BURST_CONDITIONS_ENABLED = "FLOW_BURST_CONDITIONS_ENABLED"
FLOW_SWITCH_VOICE_TIME_CONDITIONS_ENABLED = "FLOW_VOICE_TIME_CONDITIONS_ENABLED"
FLOW_SWITCH_VOICE_PERSISTENCE_ENABLED = "FLOW_VOICE_PERSISTENCE_ENABLED"
FLOW_SWITCH_INVOKE_ENABLED = "FLOW_INVOKE_ENABLED"
FLOW_SWITCH_CHAINING_ENABLED = "FLOW_CHAINING_ENABLED"


def feature_switch_enabled(switch_name, env=None):
    """True/False for a known flow switch name; None when unknown."""
    if switch_name == FLOW_SWITCH_FLOW_ENABLED:
        return not global_kill_switch_active(env)
    if switch_name == FLOW_SWITCH_CONTENT_TRIGGERS_ENABLED:
        return content_triggers_enabled(env)
    if switch_name == FLOW_SWITCH_BURST_CONDITIONS_ENABLED:
        return burst_conditions_enabled(env)
    if switch_name == FLOW_SWITCH_VOICE_TIME_CONDITIONS_ENABLED:
        return voice_time_conditions_enabled(env)
    if switch_name == FLOW_SWITCH_VOICE_PERSISTENCE_ENABLED:
        return voice_persistence_enabled(env)
    if switch_name == FLOW_SWITCH_INVOKE_ENABLED:
        return not invoke_kill_switch_active(env)
    if switch_name == FLOW_SWITCH_CHAINING_ENABLED:
        return chaining_enabled(env)
    return None


def feature_off_switch_name(rule=None, action=None, decision=None,
                            event=None, *, reason=None, context=None):
    """Map a denial context to its bot-owner switch name, or None.

    Precedence mirrors ``dispatch_decisions``: content leaves, then
    burst leaves, then voice/stream leaves; an ``invoke_command``
    action (or an ``invoke_feature_off`` reason) names
    ``FLOW_INVOKE_ENABLED``; a chaining hop (``context="chaining"``
    or an internal-hop event) names ``FLOW_CHAINING_ENABLED``;
    ``kill_switch_global`` and an otherwise unclassifiable
    ``feature_off`` fall back to ``FLOW_ENABLED``. Any other reason
    (ceiling/rate/loop/target/...) returns None. With no reason at
    all the rule/action context alone classifies (enable/save-time
    pre-checks pair this with ``disabled_feature_switch_for_rule``).
    """
    if isinstance(decision, dict):
        if reason is None:
            reason = decision.get("reason")
        if action is None:
            action = decision.get("action")
    if context == "chaining":
        return FLOW_SWITCH_CHAINING_ENABLED
    if reason == "invoke_feature_off":
        return FLOW_SWITCH_INVOKE_ENABLED
    if reason == "kill_switch_global":
        return FLOW_SWITCH_FLOW_ENABLED
    if reason not in (None, "feature_off", "invoke_feature_off"):
        return None
    if isinstance(event, dict) and reason == "feature_off" and (
            event.get("internal_hop") or event.get("origin") == "flow"):
        return FLOW_SWITCH_CHAINING_ENABLED
    if isinstance(action, dict) and action.get("kind") == "invoke_command":
        return FLOW_SWITCH_INVOKE_ENABLED
    if isinstance(rule, dict):
        if _rule_has_content_condition(rule):
            return FLOW_SWITCH_CONTENT_TRIGGERS_ENABLED
        if _rule_has_burst_condition(rule):
            return FLOW_SWITCH_BURST_CONDITIONS_ENABLED
        if _rule_has_voice_time_condition(rule):
            return FLOW_SWITCH_VOICE_TIME_CONDITIONS_ENABLED
    if reason == "feature_off":
        return FLOW_SWITCH_FLOW_ENABLED
    return None


def feature_off_switch_for_decision(decision, rule=None, event=None):
    """Switch name for one decision, or None for non-feature denials."""
    if not isinstance(decision, dict):
        return None
    if decision.get("reason") not in FEATURE_OFF_REASONS:
        return None
    return feature_off_switch_name(
        rule=rule, decision=decision, event=event)


def feature_off_switches_for_decisions(decisions, rule=None, event=None):
    """Ordered unique switch names for a decision list (display only)."""
    switches = []
    for decision in decisions or ():
        switch = feature_off_switch_for_decision(
            decision, rule=rule, event=event)
        if switch and switch not in switches:
            switches.append(switch)
    return switches


def disabled_feature_switch_for_rule(rule=None, action=None, event=None,
                                     *, context=None, env=None):
    """Switch name only when that feature is currently off, else None.

    Rule/action-context classification (no denial reason required),
    gated on the live env so enable/save-time replies name a switch
    that actually needs flipping.
    """
    switch = feature_off_switch_name(
        rule=rule, action=action, event=event, context=context)
    if switch is None:
        return None
    return switch if feature_switch_enabled(switch, env) is False else None


def invoke_registry_entry(flow_command_key):
    """Registry row for a key, or None. Non-str keys never match."""
    if not isinstance(flow_command_key, str):
        return None
    return INVOKE_REGISTRY.get(flow_command_key)


def action_tier(action) -> str:
    """Tier for one action dict.

    ``invoke_command`` tiers per registry key (FLOW11: slowmode L1
    per design D6/§3.5, rep_count keeps the shipped L2 kind default);
    every other kind tiers by ``ACTION_TIERS`` (unknown kinds L3,
    mirroring ``rule_tier``).
    """
    kind = (action or {}).get("kind")
    if kind == "invoke_command":
        entry = invoke_registry_entry((action or {}).get("flow_command_key"))
        tier = (entry or {}).get("tier")
        if tier:
            return str(tier)
    return ACTION_TIERS.get(kind, "L3")


def validate_invoke_args(flow_command_key, flow_args) -> tuple:
    """Validate structured argv against the closed per-key schema.

    Returns ``(normalised, "ok")`` or ``(None, reason)`` where reason
    is ``invoke_not_allowlisted`` / ``invoke_bad_args``. Every string
    value must be a string token (enum literal or ASCII snowflake):
    any whitespace, template braces, mention markup, punctuation,
    quotes or non-ASCII digits reject — event text, display names and
    template rendering can never reach argv (design §3.3, R23).
    Bounded-int args (``{"type": "int", "min": .., "max": ..}``, e.g.
    slowmode ``seconds``) must be an int (never bool/float) or an
    ASCII-digit string, normalised to int and range-checked; a
    required int arg that is missing rejects. Missing ref keys are
    filled from schema defaults so the stored form is explicit.
    Re-run at fire time against tampered rows.
    """
    entry = invoke_registry_entry(flow_command_key)
    if entry is None:
        return None, "invoke_not_allowlisted"
    if flow_args is None:
        flow_args = {}
    if not isinstance(flow_args, dict):
        return None, "invoke_bad_args"
    schema = entry["arg_schema"]
    for key in flow_args:
        if key not in schema:
            return None, "invoke_bad_args"
    normalised = {}
    for key, spec in schema.items():
        if spec.get("type") == "int":
            if key not in flow_args:
                if spec.get("required"):
                    return None, "invoke_bad_args"
                if "default" not in spec:
                    continue
                value = spec["default"]
            else:
                value = flow_args[key]
            if isinstance(value, bool):
                return None, "invoke_bad_args"
            if isinstance(value, str):
                if not value or not value.isascii() or not value.isdigit():
                    return None, "invoke_bad_args"
                value = int(value)
            if not isinstance(value, int):
                return None, "invoke_bad_args"
            if value < spec.get("min", value) or value > spec.get("max", value):
                return None, "invoke_bad_args"
            normalised[key] = value
            continue
        value = flow_args.get(key, spec.get("default"))
        if not isinstance(value, str) or not _INVOKE_ARG_TOKEN_RE.match(value):
            return None, "invoke_bad_args"
        if value in spec["enum"]:
            normalised[key] = value
        elif _INVOKE_SNOWFLAKE_RE.match(value):
            normalised[key] = value
        else:
            return None, "invoke_bad_args"
    return normalised, "ok"


def _is_snowflake(value) -> bool:
    # RT3-14 / redteam4: isdigit() alone accepts non-ASCII digits
    # (Arabic-Indic etc.) which int() would parse but which can
    # never be a canonical Discord snowflake; require ASCII.
    text = str(value or "")
    return text.isascii() and text.isdigit() and 1 <= len(text) <= 32


def _coerce_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# Rule validation (save-time; deny by absence, RES-1 §3/§4.4)
# ---------------------------------------------------------------------------

def validate_rule(data) -> tuple:
    """Validate a proposed rule dict.

    Returns ``(ok, reason, normalised)``. Reasons are stable enum
    strings: ``ok``, ``bad_shape``, ``bad_event``, ``too_many_actions``,
    ``too_many_send_actions`` (M-5),
    ``action_not_allowlisted``, ``bad_action_params``,
    ``invoke_not_allowlisted`` / ``invoke_bad_args`` (3C),
    ``too_many_conditions``,
    ``bad_condition``, ``bad_template``, ``unknown_template_var``,
    ``template_too_long``.
    """
    if not isinstance(data, dict):
        return False, "bad_shape", None
    event_type = str(data.get("event_type") or "").strip()
    if event_type not in EVENTS:
        return False, "bad_event", None

    raw_actions = data.get("actions")
    if not isinstance(raw_actions, (list, tuple)) or not raw_actions:
        return False, "bad_shape", None
    if len(raw_actions) > MAX_ACTIONS_PER_RULE:
        return False, "too_many_actions", None
    actions = []
    for raw in raw_actions:
        if not isinstance(raw, dict):
            return False, "bad_shape", None
        kind = str(raw.get("kind") or "").strip()
        if kind not in ACTIONS:
            return False, "action_not_allowlisted", None
        action, reason = _validate_action(kind, raw)
        if action is None:
            return False, reason, None
        actions.append(action)
    # M-5: at most MAX_SENDS_PER_FIRE send actions per rule (the
    # dispatch layer re-checks this for tampered rows).
    if sum(1 for a in actions if a.get("kind") in SEND_MESSAGE_ACTIONS) \
            > MAX_SENDS_PER_FIRE:
        return False, "too_many_send_actions", None

    raw_conditions = data.get("conditions") or []
    if not isinstance(raw_conditions, (list, tuple)):
        return False, "bad_shape", None
    # Top-level entries (leaves and OR groups) keep the legacy cap;
    # the leaf total across groups is capped separately below.
    if len(raw_conditions) > MAX_CONDITIONS_PER_RULE:
        return False, "too_many_conditions", None
    conditions = []
    for raw in raw_conditions:
        condition, reason = _validate_condition(raw)
        if condition is None:
            return False, reason, None
        conditions.append(condition)
    if sum(1 for c in conditions for leaf in _condition_leaves(c)
            if leaf.get("kind") == "actor_is") \
            > MAX_ACTOR_IS_PER_RULE:
        return False, "bad_condition", None
    if sum(len(_condition_leaves(c)) for c in conditions) \
            > MAX_LEAF_CONDITIONS_PER_RULE:
        return False, "too_many_conditions", None
    if event_type != "message_created" and any(
            leaf.get("kind") in CONTENT_CONDITION_KINDS
            or leaf.get("kind") in BURST_CONDITION_KINDS
            or leaf.get("kind") in MESSAGE_CONTEXT_CONDITION_KINDS
            for c in conditions for leaf in _condition_leaves(c)):
        return False, "bad_condition", None
    # FLOW6 v1 (§4): voice/stream duration conditions are
    # leave-thresholds — they may only ride a voice_leave trigger,
    # where the cog's session tracker has just closed the segment.
    if event_type != "voice_leave" and any(
            leaf.get("kind") in VOICE_TIME_CONDITION_KINDS
            for c in conditions for leaf in _condition_leaves(c)):
        return False, "bad_condition", None

    name = str(data.get("name") or "").strip()[:64]
    normalised = {
        "name": name,
        "event_type": event_type,
        "conditions": conditions,
        "actions": actions,
    }
    return True, "ok", normalised


def _validate_action(kind, raw) -> tuple:
    if kind == "send_message":
        template = raw.get("template")
        if not isinstance(template, str) or not template.strip():
            return None, "bad_action_params"
        if _COMMA_ACTION_RE.search(template):
            return None, "comma_action"
        if len(template) > MAX_TEMPLATE_CHARS:
            return None, "template_too_long"
        ok, reason = validate_template(template)
        if not ok:
            return None, reason
        channel_id = raw.get("channel_id")
        if channel_id is not None and not _is_snowflake(channel_id):
            return None, "bad_action_params"
        return {
            "kind": kind,
            "template": template,
            "channel_id": str(channel_id) if channel_id else None,
        }, "ok"
    if kind == "send_embed":
        # FLOW6: title/description(text=)/footer are templates rendered
        # with the same closed variables + sanitiser as send_message.
        # Saved (literal) lengths are rejected past the Discord caps;
        # fire-time rendering clips any expansion overflow instead.
        title = raw.get("title")
        template = raw.get("template")
        if template is None:
            template = raw.get("text")
        footer = raw.get("footer")
        for field in (title, template, footer):
            if field is not None and not isinstance(field, str):
                return None, "bad_action_params"
        title = title.strip() if isinstance(title, str) else ""
        template = template.strip() if isinstance(template, str) else ""
        footer = footer.strip() if isinstance(footer, str) else ""
        if not title and not template:
            return None, "bad_action_params"
        if len(title) > EMBED_TITLE_MAX_CHARS \
                or len(template) > EMBED_DESCRIPTION_MAX_CHARS \
                or len(footer) > EMBED_FOOTER_MAX_CHARS:
            return None, "template_too_long"
        for field in (title, template, footer):
            if field and _COMMA_ACTION_RE.search(field):
                return None, "comma_action"
        for field, cap in ((title, EMBED_TITLE_MAX_CHARS),
                           (template, EMBED_DESCRIPTION_MAX_CHARS),
                           (footer, EMBED_FOOTER_MAX_CHARS)):
            if field:
                ok, reason = validate_template(field, max_chars=cap)
                if not ok:
                    return None, reason
        channel_id = raw.get("channel_id")
        if channel_id is not None and not _is_snowflake(channel_id):
            return None, "bad_action_params"
        action = {"kind": kind}
        if title:
            action["title"] = title
        if template:
            action["template"] = template
        if raw.get("color") is not None:
            colour = parse_embed_color(raw.get("color"))
            if colour is None:
                return None, "bad_color"
            action["color"] = colour
        if footer:
            action["footer"] = footer
        action["channel_id"] = str(channel_id) if channel_id else None
        return action, "ok"
    if kind in ("grant_role", "revoke_role"):
        role_id = raw.get("role_id")
        if not _is_snowflake(role_id):
            return None, "bad_action_params"
        return {"kind": kind, "role_id": str(role_id)}, "ok"
    if kind == "timeout_member":
        minutes = _coerce_int(raw.get("minutes"), 0)
        if minutes < 1 or minutes > TIMEOUT_MAX_MINUTES:
            return None, "bad_action_params"
        return {"kind": kind, "minutes": minutes}, "ok"
    if kind == "untimeout_member":
        # Undo path for a flow timeout; no parameters (the event actor
        # is the subject, exactly like timeout_member).
        return {"kind": kind}, "ok"
    if kind == "set_nickname":
        template = raw.get("template")
        if not isinstance(template, str) or not template.strip():
            return None, "bad_action_params"
        if _COMMA_ACTION_RE.search(template):
            return None, "comma_action"
        if len(template) > NICKNAME_MAX_TEMPLATE_CHARS:
            return None, "template_too_long"
        ok, reason = validate_template(template)
        if not ok:
            return None, reason
        return {"kind": kind, "template": template}, "ok"
    if kind == "add_reaction":
        emoji = raw.get("emoji")
        if not isinstance(emoji, str) or not _valid_emoji(emoji):
            return None, "bad_action_params"
        channel_id = raw.get("channel_id")
        if channel_id is not None and not _is_snowflake(channel_id):
            return None, "bad_action_params"
        action = {"kind": kind, "emoji": emoji.strip()}
        if channel_id:
            action["channel_id"] = str(channel_id)
        return action, "ok"
    if kind in ("grant_xp", "grant_coins"):
        amount = _coerce_int(raw.get("amount"), 0)
        cap = XP_MAX_PER_FIRE if kind == "grant_xp" else COINS_MAX_PER_FIRE
        if amount < 1 or amount > cap:
            return None, "bad_action_params"
        return {"kind": kind, "amount": amount}, "ok"
    if kind == "invoke_command":
        # FLOW-P3 3C: closed registry key + closed argv schema only.
        # An unregistered key (including the deferred slowmode write)
        # rejects at save; fire-time revalidation catches tampered rows.
        flow_command_key = raw.get("flow_command_key")
        if invoke_registry_entry(flow_command_key) is None:
            return None, "invoke_not_allowlisted"
        args, reason = validate_invoke_args(flow_command_key, raw.get("flow_args"))
        if args is None:
            return None, reason
        return {
            "kind": kind,
            "flow_command_key": flow_command_key,
            "flow_args": args,
        }, "ok"
    # timeout_member fall-through kept unreachable: every allowlisted
    # kind is handled above and unknown kinds never reach here.
    minutes = _coerce_int(raw.get("minutes"), 0)
    if minutes < 1 or minutes > TIMEOUT_MAX_MINUTES:
        return None, "bad_action_params"
    return {"kind": kind, "minutes": minutes}, "ok"


def _valid_emoji(emoji) -> bool:
    """Bounded emoji reference: a custom-emoji mention or a short
    non-ASCII unicode emoji (no whitespace / control / mention text)."""
    text = str(emoji or "").strip()
    if not text or len(text) > REACTION_MAX_CHARS:
        return False
    if _CUSTOM_EMOJI_RE.match(text):
        return True
    if any(ord(c) < 33 or ord(c) == 127 for c in text):
        return False
    if any(c in "@#<>" for c in text):
        return False
    return any(ord(c) > 127 for c in text)


def sanitise_nickname(rendered) -> str:
    """Nickname-safe rendering outcome: single line, no controls, no
    mass mentions. Template literals are neutralised too (unlike a
    message template, a nickname is a displayed name, not markup)."""
    text = str(rendered or "")
    text = _BIDI_CONTROL_RE.sub("", text)
    text = "".join(" " if (ord(c) < 32 or ord(c) == 127) else c for c in text)
    text = _LITERAL_MENTION_RE.sub(lambda m: "<\u200b" + m.group(0)[1:], text)
    text = _MASS_MENTION_RE.sub(lambda m: "@\u200b" + m.group(1), text)
    return text.strip()


def _condition_leaves(entry):
    """Leaf dicts under one entry (tree walk; canonical + alias shapes).

    Bounded and defensive: used for leaf-cap counting on validated
    entries and for fail-closed counting on tampered ones."""
    leaves = []
    stack = [entry]
    steps = 0
    while stack and steps < 100:
        steps += 1
        item = stack.pop()
        if not isinstance(item, dict):
            continue
        if "op" in item or "any_of" in item:
            children = item.get("children") if "op" in item else item.get("any_of")
            if isinstance(children, (list, tuple)):
                stack.extend(children)
            continue
        leaves.append(item)
    return leaves


def _strict_int(value):
    """Int for a genuine int / decimal string param, else None.

    Tamper surface: bools (``True == 1``), floats and partial strings
    must never coerce into a valid burst count/window.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isascii():
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def _burst_params(raw):
    """Normalised ``(count, window_seconds)`` or None when tampered.

    Missing/None params fall back to the code defaults (the shape
    ``validate_rule`` writes); present-but-invalid or out-of-cap
    values always reject/fail closed.
    """
    raw = raw or {}
    count_raw = raw.get("count")
    window_raw = raw.get("window_seconds")
    count = BURST_DEFAULT_COUNT if count_raw is None else _strict_int(count_raw)
    window = (BURST_DEFAULT_WINDOW_SECONDS if window_raw is None
              else _strict_int(window_raw))
    if count is None or window is None:
        return None
    if not (1 <= count <= BURST_MAX_COUNT):
        return None
    if not (1 <= window <= BURST_MAX_WINDOW_SECONDS):
        return None
    return count, window



def _validate_condition(raw, *, _group_depth=0) -> tuple:
    """Validate one condition entry (FLOW6 boolean combinators, design §2).

    Canonical stored shapes (backward compatible — a plain leaf is
    byte-identical to legacy):
    - leaf: ``{"kind": ..., <param>}``
    - OR group: ``{"op": "or", "children": [<entry>, ...]}`` (>=2)
    - NOT group: ``{"op": "not", "children": [<one entry>]}``

    Group nesting depth (count of enclosing groups) must stay
    <= ``MAX_BOOL_GROUP_DEPTH``; unknown keys anywhere reject
    (``bad_condition``). Two alias shapes from the interrupted first
    FLOW6 draft are accepted and *normalised to canonical*: a leaf
    carrying ``"not": True`` becomes a NOT group, and
    ``{"any_of": [...]}`` becomes an OR group. No other shape widens.
    """
    if not isinstance(raw, dict):
        return None, "bad_condition"
    # Alias OR group -> canonical or.
    if "any_of" in raw:
        if set(raw) != {"any_of"}:
            return None, "bad_condition"
        return _validate_bool_group("or", raw.get("any_of"), _group_depth)
    if "op" in raw:
        if set(raw) != {"op", "children"}:
            return None, "bad_condition"
        op = raw.get("op")
        if op not in BOOL_OPS:
            return None, "bad_condition"
        return _validate_bool_group(op, raw.get("children"), _group_depth)
    # Alias negated leaf -> canonical not(leaf).
    if raw.get("not") is True and "kind" in raw:
        leaf_raw = {k: v for k, v in raw.items() if k != "not"}
        leaf, reason = _validate_leaf_condition(leaf_raw)
        if leaf is None:
            return None, reason
        if _group_depth + 1 > MAX_BOOL_GROUP_DEPTH:
            return None, "bad_condition"
        return {"op": "not", "children": [leaf]}, "ok"
    return _validate_leaf_condition(raw)


def _validate_bool_group(op, children, group_depth) -> tuple:
    if group_depth + 1 > MAX_BOOL_GROUP_DEPTH:
        return None, "bad_condition"
    if not isinstance(children, (list, tuple)):
        return None, "bad_condition"
    if op == "not" and len(children) != 1:
        return None, "bad_condition"
    if op == "or" and len(children) < 2:
        return None, "bad_condition"
    if len(children) > MAX_LEAF_CONDITIONS_PER_RULE:
        return None, "too_many_conditions"
    normalised = []
    for child in children:
        condition, reason = _validate_condition(
            child, _group_depth=group_depth + 1)
        if condition is None:
            return None, reason
        normalised.append(condition)
    return {"op": op, "children": normalised}, "ok"


def _validate_leaf_condition(raw) -> tuple:
    if not isinstance(raw, dict) or "any_of" in raw or "op" in raw or "not" in raw:
        return None, "bad_condition"
    kind = str(raw.get("kind") or "").strip()
    if kind not in CONDITION_KINDS:
        return None, "bad_condition"
    param = CONDITION_PARAM_KEYS[kind]
    if kind in BURST_CONDITION_KINDS:
        if set(raw) - {"kind", "count", "window_seconds"}:
            return None, "bad_condition"
    elif kind == "hour_in_window":
        if set(raw) - {"kind", "start_hour", "end_hour"}:
            return None, "bad_condition"
    elif kind == "content_has_attachment":
        if set(raw) - {"kind"}:
            return None, "bad_condition"
    elif set(raw) - {"kind", param}:
        return None, "bad_condition"
    if kind == "level_at_least":
        level = _coerce_int(raw.get("level"), 0)
        if level < 1 or isinstance(raw.get("level"), bool):
            return None, "bad_condition"
        condition = {"kind": kind, "level": level}
    elif kind == "channel_is":
        if not _is_snowflake(raw.get("channel_id")):
            return None, "bad_condition"
        condition = {"kind": kind, "channel_id": str(raw.get("channel_id"))}
    elif kind == "actor_is":
        actor_id = _ascii_snowflake(raw.get("actor_id"))
        if not actor_id:
            return None, "bad_condition"
        condition = {"kind": kind, "actor_id": actor_id}
    elif kind in BURST_CONDITION_KINDS:
        params = _burst_params(raw)
        if params is None:
            return None, "bad_condition"
        count, window = params
        condition = {"kind": BURST_CANONICAL_KIND, "count": count,
                     "window_seconds": window}
    elif kind in CONTENT_CONDITION_KINDS:
        literal = raw.get("literal")
        if not isinstance(literal, str):
            return None, "bad_condition"
        if not (1 <= len(literal) <= CONTENT_LITERAL_MAX_CHARS):
            return None, "bad_condition"
        if literal != literal.strip() or not literal.strip():
            return None, "bad_condition"
        if any(ord(c) < 32 or ord(c) == 127 for c in literal):
            return None, "bad_condition"
        condition = {"kind": kind, "literal": literal}
    elif kind in VOICE_TIME_CONDITION_KINDS:
        cap = (VOICE_MINUTES_MAX if kind == "voice_minutes_at_least"
               else STREAM_MINUTES_MAX)
        raw_minutes = raw.get("minutes")
        if isinstance(raw_minutes, bool):
            return None, "bad_condition"
        minutes = _coerce_int(raw_minutes, 0)
        if minutes < 1 or minutes > cap:
            return None, "bad_condition"
        condition = {"kind": kind, "minutes": minutes}
    elif kind == "content_has_attachment":
        condition = {"kind": kind}
    elif kind == "content_length_at_least":
        min_chars = _strict_int(raw.get("min_chars"))
        if (min_chars is None
                or not (CONTENT_LENGTH_MIN_CHARS_MIN <= min_chars
                        <= CONTENT_LENGTH_MIN_CHARS_MAX)):
            return None, "bad_condition"
        condition = {"kind": kind, "min_chars": min_chars}
    elif kind == "hour_in_window":
        start_hour = _strict_int(raw.get("start_hour"))
        end_hour = _strict_int(raw.get("end_hour"))
        if (start_hour is None or end_hour is None
                or not (0 <= start_hour <= 23)
                or not (0 <= end_hour <= 23)
                or start_hour == end_hour):
            return None, "bad_condition"
        condition = {"kind": kind, "start_hour": start_hour,
                     "end_hour": end_hour}
    elif kind == "member_count_at_least":
        min_count = _strict_int(raw.get("min_count"))
        if min_count is None or min_count < 1:
            return None, "bad_condition"
        condition = {"kind": kind, "min_count": min_count}
    elif kind == "account_age_days_at_least":
        min_days = _strict_int(raw.get("min_days"))
        if min_days is None or min_days < 0:
            return None, "bad_condition"
        condition = {"kind": kind, "min_days": min_days}
    else:
        # actor_has_role / actor_lacks_role
        if not _is_snowflake(raw.get("role_id")):
            return None, "bad_condition"
        condition = {"kind": kind, "role_id": str(raw.get("role_id"))}
    return condition, "ok"


# ---------------------------------------------------------------------------
# Presets (expansion only): a named preset expands to a plain rule dict
# and nothing else — no execution, no storage, no new rule kinds. The
# expanded dict always goes through validate_rule above, so allowlists,
# caps and template safety apply unchanged, and any future preset
# (e.g. the presets branch) merges by adding registry entries here.
#
# NOTE (unified): the parser-side presets branch (selam-reaction /
# level-swap / welcome-voice + ``f.akıs templates``) merged into this
# registry — there is exactly one preset system, here in core. The
# Commands layer only tokenises ``from=`` args and resolves guild
# names to ids before delegating to ``expand_preset``.
# Expansion reasons reuse existing ``flows.<reason>`` locale keys
# (unknown_option / bad_actor / bad_channel / bad_role / bad_level /
# bad_cooldown / bad_template / bad_emoji / bad_condition /
# invalid_rule — all present in tr/en/de/es/fr), so an unknown preset
# or param localizes with no new reason strings.
# ---------------------------------------------------------------------------

# Localized default text for person-watch. English is the default
# locale; the Turkish entry is the originally requested default.
PERSON_WATCH_DEFAULT_TEXT = {
    "en": "{user} joined the voice channel!",
    "tr": "{user} sese katıldı!",
    "de": "{user} ist dem Sprachkanal beigetreten!",
    "es": "{user} se unió al canal de voz!",
    "fr": "{user} a rejoint le canal vocal!",
}
PERSON_SPEAK_DEFAULT_EMOJI = "👀"
SELAM_REACTION_DEFAULT_EMOJI = "👋"
SELAM_REACTION_DEFAULT_LITERAL = "selam"
LEVEL_SWAP_DEFAULT_LEVEL = 10
WELCOME_VOICE_DEFAULT_TEXT = {
    "en": "Welcome {user}!",
    "tr": "Hoş geldin {user}!",
    "de": "Willkommen {user}!",
    "es": "¡Bienvenido {user}!",
    "fr": "Bienvenue {user} !",
}
# Burst-alert / voice-vip (flow6-presets2): expansion only. The
# underlying kinds (msg_burst / voice_minutes_at_least / send_embed)
# already exist on this base and stay env-gated default OFF at fire
# time (burst_conditions_enabled / voice_time_conditions_enabled);
# expanding a preset never flips those gates.
BURST_ALERT_DEFAULT_TITLE = "Message burst alert"
BURST_ALERT_DEFAULT_TEXT = {
    "en": "{user} sent a burst of messages in {channel}",
    "tr": "{user}, {channel} kanalında art arda çok mesaj gönderdi!",
    "de": "{user} hat in {channel} eine Nachrichtenflut gesendet!",
    "es": "¡{user} envió una ráfaga de mensajes en {channel}!",
    "fr": "{user} a envoyé une rafale de messages dans {channel} !",
}
BURST_ALERT_DEFAULT_COLOR = "red"
VOICE_VIP_DEFAULT_MINUTES = 300
# FLOW22 presets (expansion only, like the rest of the registry):
# a member-count milestone on member_join and a quiet-hours reminder
# on message_created (default window wraps midnight: 22 -> 6 UTC).
MEMBER_MILESTONE_DEFAULT_MIN_COUNT = 100
MEMBER_MILESTONE_DEFAULT_TEXT = {
    "en": "We hit a member milestone - welcome {user}!",
    "tr": "Üye kilometre taşına ulaştık - hoş geldin {user}!",
    "de": "Wir haben einen Mitglieder-Meilenstein erreicht - willkommen {user}!",
    "es": "¡Alcanzamos un hito de miembros! ¡Bienvenido {user}!",
    "fr": "Nous avons atteint un palier de membres - bienvenue {user} !",
}
QUIET_HOURS_DEFAULT_START_HOUR = 22
QUIET_HOURS_DEFAULT_END_HOUR = 6
QUIET_HOURS_DEFAULT_TEXT = {
    "en": "Quiet hours are on - please keep it down, {user}.",
    "tr": "Sessiz saatler başladı - lütfen sessiz ol, {user}.",
    "de": "Ruhezeit ist an - bitte leise sein, {user}.",
    "es": "El horario de silencio está activo: por favor, en silencio, {user}.",
    "fr": "Heures calmes en cours - merci de rester discret, {user}.",
}
PRESET_COOLDOWN_MAX_SECONDS = 86400

_PRESET_USER_MENTION_RE = re.compile(r"^<@!?([0-9]+)>$")
_PRESET_CHANNEL_MENTION_RE = re.compile(r"^<#([0-9]+)>$")
_PRESET_ROLE_MENTION_RE = re.compile(r"^<@&([0-9]+)>$")

# Param aliases normalized before the unknown-param check. Canonical
# params are listed in each entry's "params" mapping.
PRESET_REGISTRY = {
    "person-watch": {
        "event_type": "voice_join",
        "params": ("user", "channel", "text", "cooldown"),
        "required_params": ("user",),
        "aliases": {
            "user_id": "user", "actor_id": "user",
            "template": "text", "channel_id": "channel",
        },
    },
    "person-speak": {
        "event_type": "message_created",
        "params": ("user", "emoji", "content_contains", "cooldown"),
        "required_params": ("user",),
        "aliases": {
            "user_id": "user", "actor_id": "user",
            "reaction": "emoji", "content": "content_contains",
            "contains": "content_contains",
        },
    },
    "selam-reaction": {
        "event_type": "message_created",
        "params": ("channel", "emoji", "content_contains", "cooldown"),
        "required_params": ("channel",),
        "aliases": {
            "channel_id": "channel", "reaction": "emoji",
            "content": "content_contains",
            "contains": "content_contains",
        },
    },
    "level-swap": {
        "event_type": "level_up",
        "params": ("min_level", "revoke_role", "grant_role", "cooldown"),
        "required_params": ("revoke_role", "grant_role"),
        "aliases": {
            "level": "min_level", "revoke": "revoke_role",
            "grant": "grant_role", "old_role": "revoke_role",
            "new_role": "grant_role",
            "revoke_role_id": "revoke_role",
            "grant_role_id": "grant_role",
        },
    },
    "welcome-voice": {
        "event_type": "voice_join",
        "params": ("channel", "text", "cooldown"),
        "required_params": (),
        "aliases": {
            "template": "text", "channel_id": "channel",
        },
    },
    "burst-alert": {
        "event_type": "message_created",
        "params": ("channel", "count", "window", "title", "text",
                   "color", "cooldown"),
        "required_params": ("channel",),
        "aliases": {
            "channel_id": "channel", "log_channel": "channel",
            "template": "text", "description": "text",
            "window_seconds": "window",
        },
    },
    "voice-vip": {
        "event_type": "voice_leave",
        "params": ("role", "minutes", "cooldown"),
        "required_params": ("role",),
        "aliases": {
            "role_id": "role", "grant_role": "role",
            "voice_minutes": "minutes", "min_minutes": "minutes",
        },
    },
    "member-count-milestone": {
        "event_type": "member_join",
        "params": ("channel", "min_count", "text", "cooldown"),
        "required_params": ("channel",),
        "aliases": {
            "channel_id": "channel", "log_channel": "channel",
            "template": "text", "count": "min_count",
            "members": "min_count", "member_count": "min_count",
        },
    },
    "quiet-hours": {
        "event_type": "message_created",
        "params": ("channel", "start_hour", "end_hour", "text",
                   "cooldown"),
        "required_params": (),
        "aliases": {
            "channel_id": "channel", "template": "text",
            "start": "start_hour", "end": "end_hour",
        },
    },
}
# Compatibility alias for callers expecting the shorter name.
PRESETS = PRESET_REGISTRY

# Reasons expand_preset may return: every one is an existing
# flows.<reason> locale key in all five locales (or "ok").
# "bad_color" joins for burst-alert's send_embed colour (existing
# flows.bad_color key in tr/en/de/es/fr).
PRESET_REASONS = frozenset({
    "ok", "unknown_option", "bad_actor", "bad_channel", "bad_role",
    "bad_level", "bad_cooldown", "bad_template", "bad_color",
    "bad_emoji", "bad_condition", "invalid_rule",
})


def preset_registry_entry(name):
    """Registry row for a preset name, or None. Non-str never matches.

    Lookup is case-insensitive and treats ``_`` as ``-`` so
    ``person_watch`` finds ``person-watch``.
    """
    if not isinstance(name, str):
        return None
    key = name.strip().lower().replace("_", "-")
    return PRESET_REGISTRY.get(key)


def _preset_id(value, mention_re) -> str:
    """Snowflake from an int, bare id string, or mention markup."""
    if isinstance(value, bool) or value is None:
        return ""
    if isinstance(value, int):
        value = str(value)
    if not isinstance(value, str):
        return ""
    text = value.strip()
    match = mention_re.match(text)
    if match:
        text = match.group(1)
    return _ascii_snowflake(text)


def _preset_int(value):
    """Strict int for preset params: int or ASCII digit string, else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        # Bound length before int(): a >4300-digit string raises
        # ValueError from the int-conversion limit instead of a clean
        # bad_* reason, and no legitimate cooldown/level is anywhere
        # near 20 digits.
        if text.isascii() and text.isdigit() and len(text) <= 20:
            try:
                return int(text)
            except ValueError:
                return None
    return None


def _preset_literal_ok(literal) -> bool:
    return (isinstance(literal, str)
            and 1 <= len(literal) <= CONTENT_LITERAL_MAX_CHARS
            and literal == literal.strip() and literal.strip()
            and not any(ord(c) < 32 or ord(c) == 127 for c in literal))


def _preset_text_ok(text) -> bool:
    if (not isinstance(text, str) or not text.strip()
            or len(text) > MAX_TEMPLATE_CHARS):
        return False
    # Literal mention markup in preset text= is display spoofing
    # (render_template breaks it at fire time, but the preset surface
    # rejects it outright so a stored template never carries it).
    if _LITERAL_MENTION_RE.search(text):
        return False
    ok, _reason = validate_template(text)
    return ok and not _COMMA_ACTION_RE.search(text)


# Known preset param tokens that terminate an unquoted ``text=``
# value for direct ``expand_preset`` callers (mirrored in
# Commands.flows, which tokenises the ``from=`` rest). A verbatim
# templates copy in ``text=... channel=...`` order used to swallow
# ``channel=...`` into the template (``channel_id`` null, still
# validates); the text now ends at the next token below and the
# tail is promoted to params before alias normalisation.
_PRESET_TEXT_PARAM_TOKENS = (
    "channel", "emoji", "user", "content", "min_level",
    "grant_role", "revoke_role", "cooldown",
    "min_count", "start_hour", "end_hour")
_PRESET_TEXT_TERMINATOR_RE = re.compile(
    r"(?is)\s+(" + "|".join(_PRESET_TEXT_PARAM_TOKENS) + r")=")


def _split_preset_text_value(value):
    """Split a ``text`` value at the next known preset param token.

    Returns ``(clean_text, tail_params)``; ``tail_params`` is ``{}``
    when no terminator is present and ``None`` when the tail holds a
    bare (no ``=``) token.
    """
    if not isinstance(value, str):
        return value, {}
    match = _PRESET_TEXT_TERMINATOR_RE.search(value)
    if not match:
        return value, {}
    clean = value[:match.start()].strip()
    tail = {}
    for token in value[match.start():].split():
        if "=" not in token:
            return clean, None
        key, val = token.split("=", 1)
        key = key.strip().lower()
        if not key or key in tail:
            return clean, None
        tail[key] = val.strip()
    return clean, tail


def expand_preset(name, params=None, *, locale="en", rule_name=None,
                  **kwargs):
    """Expand a preset to a plain validated rule dict.

    Returns ``(rule_or_None, reason)`` where reason is ``"ok"`` or one
    of PRESET_REASONS (existing locale keys; see the section note).
    ``params`` is a plain dict (keyword arguments merge into it) using
    the preset's canonical param names, e.g.::

        expand_preset("person-watch", {"user": "<@123>", "text": "hi {user}"})
        expand_preset("person-speak", {"user": "123", "content_contains": "selam"})
        expand_preset("selam-reaction", {"channel": "2002"})
        expand_preset("level-swap", {"revoke_role": "4003", "grant_role": "4004"})
        expand_preset("welcome-voice", {"channel": "2002"})
        expand_preset("burst-alert", {"channel": "2002"})
        expand_preset("voice-vip", {"role": "4004"})

    Any preset may also take ``cooldown`` (0..86400 seconds); when
    supplied it is carried as ``cooldown_seconds`` on the returned
    rule alongside the ``validate_rule``-normalised shape. ``locale``
    (or a ``locale`` param) only selects the localized default text;
    unknown locales fall back to English. ``rule_name`` overrides the
    default rule name (the preset name).
    """
    entry = preset_registry_entry(name)
    if entry is None:
        return None, "unknown_option"
    raw = {}
    if params is not None:
        if not isinstance(params, dict):
            return None, "unknown_option"
        # A kwarg that repeats a params key must reject, not silently
        # override it (the canonical-alias duplicate check below only
        # sees the merged dict, where the override already won).
        param_keys = {str(k).strip().lower() for k in params}
        if param_keys & {str(k).strip().lower() for k in kwargs}:
            return None, "unknown_option"
        raw.update(params)
    raw.update(kwargs)
    loc = str(raw.pop("locale", locale) or "en").strip().lower()
    if loc not in PERSON_WATCH_DEFAULT_TEXT:
        loc = "en"
    # Unquoted ``text=`` terminates at the next known preset param
    # token (verbatim templates copy): promote the tail to params
    # so ``channel=...`` sets the channel instead of polluting the
    # template text. Duplicates are rejected below as before.
    for text_key in ("text", "template"):
        if isinstance(raw.get(text_key), str):
            clean, tail = _split_preset_text_value(raw[text_key])
            if tail is None:
                return None, "unknown_option"
            for tail_key, tail_value in tail.items():
                if tail_key in raw:
                    return None, "unknown_option"
                raw[tail_key] = tail_value
            raw[text_key] = clean
    aliases = entry["aliases"]
    normalised_params = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            return None, "unknown_option"
        canonical = aliases.get(key.strip().lower(), key.strip().lower())
        if canonical not in entry["params"]:
            return None, "unknown_option"
        if canonical in normalised_params:
            return None, "unknown_option"
        normalised_params[canonical] = value

    cooldown = None
    if "cooldown" in normalised_params:
        cooldown = _preset_int(normalised_params["cooldown"])
        if (cooldown is None or cooldown < 0
                or cooldown > PRESET_COOLDOWN_MAX_SECONDS):
            return None, "bad_cooldown"

    preset_name = str(name).strip().lower().replace("_", "-")
    conditions = []

    if "user" in entry["params"]:
        actor_id = _preset_id(
            normalised_params.get("user"), _PRESET_USER_MENTION_RE)
        if not actor_id:
            return None, "bad_actor"
        conditions.append({"kind": "actor_is", "actor_id": actor_id})

    if preset_name == "person-watch":
        text = normalised_params.get(
            "text", PERSON_WATCH_DEFAULT_TEXT[loc])
        if not _preset_text_ok(text):
            return None, "bad_template"
        channel_id = None
        if normalised_params.get("channel") not in (None, ""):
            channel_id = _preset_id(
                normalised_params["channel"], _PRESET_CHANNEL_MENTION_RE)
            if not channel_id:
                return None, "bad_channel"
        actions = [{
            "kind": "send_message", "template": text,
            "channel_id": channel_id,
        }]
    elif preset_name == "person-speak":
        literal = normalised_params.get("content_contains")
        if literal is not None:
            if not _preset_literal_ok(literal):
                return None, "bad_condition"
            conditions.append(
                {"kind": "content_contains", "literal": literal})
        emoji = normalised_params.get("emoji", PERSON_SPEAK_DEFAULT_EMOJI)
        if not isinstance(emoji, str) or not _valid_emoji(emoji):
            return None, "bad_emoji"
        actions = [{"kind": "add_reaction", "emoji": emoji.strip()}]
    elif preset_name == "selam-reaction":
        channel_id = _preset_id(
            normalised_params.get("channel"), _PRESET_CHANNEL_MENTION_RE)
        if not channel_id:
            return None, "bad_channel"
        literal = normalised_params.get(
            "content_contains", SELAM_REACTION_DEFAULT_LITERAL)
        if not _preset_literal_ok(literal):
            return None, "bad_condition"
        emoji = normalised_params.get(
            "emoji", SELAM_REACTION_DEFAULT_EMOJI)
        if not isinstance(emoji, str) or not _valid_emoji(emoji):
            return None, "bad_emoji"
        conditions = [
            {"kind": "channel_is", "channel_id": channel_id},
            {"kind": "content_contains", "literal": literal},
        ]
        actions = [{"kind": "add_reaction", "emoji": emoji.strip()}]
    elif preset_name == "level-swap":
        level = LEVEL_SWAP_DEFAULT_LEVEL
        if "min_level" in normalised_params:
            level = _preset_int(normalised_params["min_level"])
            if level is None or level < 1:
                return None, "bad_level"
        revoke_id = _preset_id(
            normalised_params.get("revoke_role"), _PRESET_ROLE_MENTION_RE)
        grant_id = _preset_id(
            normalised_params.get("grant_role"), _PRESET_ROLE_MENTION_RE)
        if not revoke_id or not grant_id:
            return None, "bad_role"
        conditions = [{"kind": "level_at_least", "level": level}]
        actions = [
            {"kind": "revoke_role", "role_id": revoke_id},
            {"kind": "grant_role", "role_id": grant_id},
        ]
    elif preset_name == "welcome-voice":
        text = normalised_params.get(
            "text", WELCOME_VOICE_DEFAULT_TEXT[loc])
        # The parser layer strips text= values; keep the stored
        # template exactly as supplied here (validate_template and
        # the comma check still apply).
        if isinstance(text, str):
            text = text.strip()
        if not _preset_text_ok(text):
            return None, "bad_template"
        action = {"kind": "send_message", "template": text}
        if normalised_params.get("channel") not in (None, ""):
            channel_id = _preset_id(
                normalised_params["channel"], _PRESET_CHANNEL_MENTION_RE)
            if not channel_id:
                return None, "bad_channel"
            action["channel_id"] = channel_id
        actions = [action]
    elif preset_name == "burst-alert":
        channel_id = _preset_id(
            normalised_params.get("channel"), _PRESET_CHANNEL_MENTION_RE)
        if not channel_id:
            return None, "bad_channel"
        count = BURST_DEFAULT_COUNT
        if "count" in normalised_params:
            count = _preset_int(normalised_params["count"])
            if count is None or not (1 <= count <= BURST_MAX_COUNT):
                return None, "bad_condition"
        window = BURST_DEFAULT_WINDOW_SECONDS
        if "window" in normalised_params:
            window = _preset_int(normalised_params["window"])
            if window is None or not (1 <= window <= BURST_MAX_WINDOW_SECONDS):
                return None, "bad_condition"
        title = normalised_params.get("title", BURST_ALERT_DEFAULT_TITLE)
        if isinstance(title, str):
            title = title.strip()
        if (not isinstance(title, str) or not title
                or len(title) > EMBED_TITLE_MAX_CHARS
                or _COMMA_ACTION_RE.search(title)):
            return None, "bad_template"
        title_ok, _title_reason = validate_template(
            title, max_chars=EMBED_TITLE_MAX_CHARS)
        if not title_ok:
            return None, "bad_template"
        text = normalised_params.get(
            "text", BURST_ALERT_DEFAULT_TEXT[loc])
        if isinstance(text, str):
            text = text.strip()
        if not _preset_text_ok(text):
            return None, "bad_template"
        color = normalised_params.get("color", BURST_ALERT_DEFAULT_COLOR)
        if parse_embed_color(color) is None:
            return None, "bad_color"
        conditions = [{
            "kind": BURST_CANONICAL_KIND, "count": count,
            "window_seconds": window,
        }]
        actions = [{
            "kind": "send_embed", "title": title, "template": text,
            "color": color, "channel_id": channel_id,
        }]
    elif preset_name == "voice-vip":
        minutes = VOICE_VIP_DEFAULT_MINUTES
        if "minutes" in normalised_params:
            minutes = _preset_int(normalised_params["minutes"])
            if (minutes is None or minutes < 1
                    or minutes > VOICE_MINUTES_MAX):
                return None, "bad_condition"
        role_id = _preset_id(
            normalised_params.get("role"), _PRESET_ROLE_MENTION_RE)
        if not role_id:
            return None, "bad_role"
        conditions = [{
            "kind": "voice_minutes_at_least", "minutes": minutes,
        }]
        actions = [{"kind": "grant_role", "role_id": role_id}]
    elif preset_name == "member-count-milestone":
        channel_id = _preset_id(
            normalised_params.get("channel"), _PRESET_CHANNEL_MENTION_RE)
        if not channel_id:
            return None, "bad_channel"
        min_count = MEMBER_MILESTONE_DEFAULT_MIN_COUNT
        if "min_count" in normalised_params:
            min_count = _preset_int(normalised_params["min_count"])
            if min_count is None or min_count < 1:
                return None, "bad_condition"
        text = normalised_params.get(
            "text", MEMBER_MILESTONE_DEFAULT_TEXT[loc])
        if isinstance(text, str):
            text = text.strip()
        if not _preset_text_ok(text):
            return None, "bad_template"
        conditions = [{
            "kind": "member_count_at_least", "min_count": min_count,
        }]
        actions = [{
            "kind": "send_message", "template": text,
            "channel_id": channel_id,
        }]
    elif preset_name == "quiet-hours":
        start_hour = QUIET_HOURS_DEFAULT_START_HOUR
        if "start_hour" in normalised_params:
            start_hour = _preset_int(normalised_params["start_hour"])
            if start_hour is None or not (0 <= start_hour <= 23):
                return None, "bad_condition"
        end_hour = QUIET_HOURS_DEFAULT_END_HOUR
        if "end_hour" in normalised_params:
            end_hour = _preset_int(normalised_params["end_hour"])
            if end_hour is None or not (0 <= end_hour <= 23):
                return None, "bad_condition"
        if start_hour == end_hour:
            return None, "bad_condition"
        text = normalised_params.get(
            "text", QUIET_HOURS_DEFAULT_TEXT[loc])
        if isinstance(text, str):
            text = text.strip()
        if not _preset_text_ok(text):
            return None, "bad_template"
        action = {"kind": "send_message", "template": text}
        if normalised_params.get("channel") not in (None, ""):
            channel_id = _preset_id(
                normalised_params["channel"], _PRESET_CHANNEL_MENTION_RE)
            if not channel_id:
                return None, "bad_channel"
            action["channel_id"] = channel_id
        conditions = [{
            "kind": "hour_in_window", "start_hour": start_hour,
            "end_hour": end_hour,
        }]
        actions = [action]
    else:  # registry grew without an expansion branch: fail closed
        return None, "unknown_option"

    rule = {
        "name": str(rule_name or preset_name).strip()[:MAX_NAME_CHARS],
        "event_type": entry["event_type"],
        "conditions": conditions,
        "actions": actions,
    }
    ok, reason, normalised = validate_rule(rule)
    if not ok:
        return None, reason if reason in PRESET_REASONS else "invalid_rule"
    if cooldown is not None:
        normalised["cooldown_seconds"] = cooldown
    return normalised, "ok"


# Aliases for callers using the other natural spellings.
build_preset_rule = expand_preset
preset_expand = expand_preset


# ---------------------------------------------------------------------------
# Node-graph representation (FLOW-WEB-N8N-API): an n8n-style editing/view
# representation of a rule. The rule dict stays the execution source of
# truth; a graph converts losslessly to a rule payload ONLY when it is a
# single linear chain trigger -> conditions* -> actions+ (the exact
# shape a rule can express). Anything branching, cyclic, disconnected,
# or carrying params a rule cannot express is rejected, never dropped
# silently. Every converted payload still goes through validate_rule
# above, so allowlists/caps/template safety apply unchanged.
# ---------------------------------------------------------------------------

# Research §6.1 caps: max 5 conditions, max 3 actions (+ 1 trigger).
# The graph cap is a transport bound; validate_rule enforces the
# tighter in-code MAX_CONDITIONS_PER_RULE on conversion, so the graph
# path can never widen the rule path.
GRAPH_MAX_CONDITIONS = 5
MAX_GRAPH_NODES = 1 + GRAPH_MAX_CONDITIONS + MAX_ACTIONS_PER_RULE
GRAPH_GENERATED_STEP_X = 280
_GRAPH_NODE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_GRAPH_NODE_TYPES = ("trigger", "condition", "action")
# Param keys a rule dict can carry per kind. A key outside this set has
# no rule equivalent -- rejecting it is what makes conversion lossless
# (validate_rule would otherwise ignore unknown keys silently).
GRAPH_PARAM_KEYS = {
    "level_at_least": frozenset({"level", "not"}),
    "channel_is": frozenset({"channel_id", "not"}),
    "actor_is": frozenset({"actor_id", "not"}),

    "actor_has_role": frozenset({"role_id", "not"}),
    "actor_lacks_role": frozenset({"role_id", "not"}),
    "content_exact": frozenset({"literal", "not"}),
    "content_prefix": frozenset({"literal", "not"}),
    "content_contains": frozenset({"literal", "not"}),
    "content_word": frozenset({"literal", "not"}),
    "msg_burst": frozenset({"count", "window_seconds", "not"}),
    "message_velocity_at_least": frozenset({"count", "window_seconds", "not"}),
    "voice_minutes_at_least": frozenset({"minutes", "not"}),
    "stream_minutes_at_least": frozenset({"minutes", "not"}),
    "content_has_attachment": frozenset({"not"}),
    "content_length_at_least": frozenset({"min_chars", "not"}),
    "hour_in_window": frozenset({"start_hour", "end_hour", "not"}),
    "member_count_at_least": frozenset({"min_count", "not"}),
    "account_age_days_at_least": frozenset({"min_days", "not"}),
    # FLOW6 graph passthrough (task overrides design D4 view-only):
    # a boolean entry renders as ONE condition node whose kind is its
    # op ("or"/"not") and whose params are exactly
    # {"op": ..., "children": [<entry-dict>, ...]}. Conversion back
    # re-validates via validate_rule, so the graph path cannot widen
    # caps/depth. The legacy alias node kind "any_of" is also accepted
    # on input and normalised to an or group on conversion.
    "or": frozenset({"op", "children"}),
    "not": frozenset({"op", "children"}),
    "any_of": frozenset({"any_of"}),
    "send_message": frozenset({"template", "channel_id"}),
    "send_embed": frozenset({"title", "template", "color", "footer", "channel_id"}),
    "grant_role": frozenset({"role_id"}),
    "revoke_role": frozenset({"role_id"}),
    "timeout_member": frozenset({"minutes"}),
    "untimeout_member": frozenset(),
    "set_nickname": frozenset({"template"}),
    "add_reaction": frozenset({"emoji", "channel_id"}),
    "grant_xp": frozenset({"amount"}),
    "grant_coins": frozenset({"amount"}),
    "invoke_command": frozenset({"flow_command_key", "flow_args"}),
}
_GRAPH_STAGE = {"trigger": 0, "condition": 1, "action": 2}


def _graph_params(entry) -> dict:
    """Rule-dict entry (condition/action) -> graph node params."""
    return {k: v for k, v in entry.items() if k != "kind" and v is not None}


def rule_to_graph(record) -> dict:
    """Render a validated rule record as a node graph.

    Ids are deterministic (``trigger``, ``condition1``..., ``action1``...)
    and positions form a generated left-to-right layout, so a rule with
    no stored graph still views sensibly in a builder. Params mirror
    the rule exactly (minus ``kind``, which becomes the node kind), so
    ``graph_to_rule(rule_to_graph(r))`` round-trips through
    ``validate_rule`` unchanged.
    """
    nodes = [{
        "id": "trigger", "type": "trigger",
        "kind": str(record.get("event_type") or ""), "params": {},
        "position": {"x": 0, "y": 0},
    }]
    edges = []
    previous = "trigger"
    for index, condition in enumerate(record.get("conditions") or (), 1):
        node_id = f"condition{index}"
        if isinstance(condition, dict) and ("op" in condition or "any_of" in condition
                                           or condition.get("not") is True):
            # Normalise alias shapes to the canonical op node; a raw
            # entry that fails validation is passed through verbatim
            # (rule_to_graph renders stored rows, validate owns them).
            _norm, _reason = _validate_condition(condition)
            entry = _norm if _norm is not None else condition
            if isinstance(entry, dict) and "op" in entry:
                nodes.append({
                    "id": node_id, "type": "condition",
                    "kind": entry.get("op"),
                    "params": {"op": entry.get("op"),
                               "children": [dict(c) if isinstance(c, dict) else c
                                            for c in (entry.get("children") or ())]},
                    "position": {"x": GRAPH_GENERATED_STEP_X * (index), "y": 0},
                })
            else:
                nodes.append({
                    "id": node_id, "type": "condition",
                    "kind": "any_of",
                    "params": {"any_of": [dict(leaf) if isinstance(leaf, dict)
                                          else leaf
                                          for leaf in (entry.get("any_of") or ())]},
                    "position": {"x": GRAPH_GENERATED_STEP_X * (index), "y": 0},
                })
        else:
            nodes.append({
                "id": node_id, "type": "condition",
                "kind": condition.get("kind") or "",
                "params": _graph_params(condition),
                "position": {"x": GRAPH_GENERATED_STEP_X * (index), "y": 0},
            })
        edges.append({"from": previous, "to": node_id})
        previous = node_id
    for index, action in enumerate(
            record.get("actions") or (), 1):
        node_id = f"action{index}"
        nodes.append({
            "id": node_id, "type": "action",
            "kind": action.get("kind") or "",
            "params": _graph_params(action),
            "position": {
                "x": GRAPH_GENERATED_STEP_X * (len(record.get("conditions") or ()) + index),
                "y": 0,
            },
        })
        edges.append({"from": previous, "to": node_id})
        previous = node_id
    return {"nodes": nodes, "edges": edges}


def _graph_position(raw, index):
    """Normalise one node position; missing -> generated layout slot."""
    if raw is None:
        return {"x": GRAPH_GENERATED_STEP_X * index, "y": 0}
    if not isinstance(raw, dict) or set(raw) - {"x", "y"}:
        return None
    if "x" not in raw or "y" not in raw:
        return None
    for value in (raw["x"], raw["y"]):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if value != value or value in (float("inf"), float("-inf")):
            return None
        if abs(value) > 1_000_000:
            return None
    return {"x": raw["x"], "y": raw["y"]}


def _graph_flow_args(kind, params, value):
    """Validated invoke argv for a graph node, or None.

    ``flow_args`` is the one param allowed to be a nested dict: it is
    the closed structured argv of an ``invoke_command`` action. It
    must validate against the registry argv schema for the node's
    ``flow_command_key`` (registered keys only, string token values,
    no unknown argv keys, no nested containers); the normalised argv
    (defaults filled) is returned, matching ``_validate_action``'s
    stored form. Every other param stays scalar-only.
    """
    if kind != "invoke_command":
        return None
    flow_command_key = params.get("flow_command_key")
    if invoke_registry_entry(flow_command_key) is None:
        return None
    normalised, _reason = validate_invoke_args(flow_command_key, value)
    return normalised
def _graph_clean_bool_entry(entry, group_depth):
    """Shape-check one boolean graph entry; return a clean copy or None.

    Passthrough only: leaf kind/keys must be rule-shaped and group
    nesting must stay within ``MAX_BOOL_GROUP_DEPTH``; leaf *values*
    and the leaf cap remain ``validate_rule``'s job on conversion.
    Accepts canonical op groups and the ``any_of``/``not``-leaf aliases.
    """
    if not isinstance(entry, dict) or group_depth > MAX_BOOL_GROUP_DEPTH:
        return None
    if "any_of" in entry:
        if set(entry) != {"any_of"} or group_depth + 1 > MAX_BOOL_GROUP_DEPTH:
            return None
        children = entry.get("any_of")
        if not isinstance(children, (list, tuple)) or len(children) < 2 \
                or len(children) > MAX_LEAF_CONDITIONS_PER_RULE:
            return None
        clean = [_graph_clean_bool_entry(c, group_depth + 1) for c in children]
        if any(c is None for c in clean):
            return None
        return {"any_of": clean}
    if "op" in entry:
        if set(entry) != {"op", "children"} or entry.get("op") not in BOOL_OPS \
                or group_depth + 1 > MAX_BOOL_GROUP_DEPTH:
            return None
        children = entry.get("children")
        if not isinstance(children, (list, tuple)):
            return None
        if entry["op"] == "not" and len(children) != 1:
            return None
        if entry["op"] == "or" and len(children) < 2:
            return None
        # sec-int6 F-3: breadth cap at the graph layer, mirroring
        # _validate_bool_group -- without it packing 5000 leaves into
        # one or-node sidesteps GRAPH_MAX_CONDITIONS/MAX_GRAPH_NODES.
        if entry["op"] == "or" \
                and len(children) > MAX_LEAF_CONDITIONS_PER_RULE:
            return None
        clean = [_graph_clean_bool_entry(c, group_depth + 1) for c in children]
        if any(c is None for c in clean):
            return None
        return {"op": entry["op"], "children": clean}
    kind = str(entry.get("kind") or "").strip()
    if kind not in CONDITION_KINDS:
        return None
    if set(entry) - {"kind", "not", CONDITION_PARAM_KEYS[kind]} \
            - ({"count", "window_seconds"} if kind in BURST_CONDITION_KINDS
               else {"start_hour", "end_hour"}
               if kind == "hour_in_window" else set()):
        return None
    return dict(entry)


def validate_graph(graph) -> tuple:
    """Validate a graph dict; return ``(ok, reason, ordered_nodes)``.

    On success ``ordered_nodes`` is the chain-ordered node list with
    positions filled in (generated layout where absent) and ``None``
    params dropped. Reasons are stable strings: ``bad_shape``,
    ``bad_node_id``, ``duplicate_node_id``, ``bad_node_type``,
    ``trigger_count``, ``bad_trigger_kind``, ``bad_condition_kind``,
    ``bad_action_kind``, ``bad_params``, ``bad_position``,
    ``too_many_nodes``, ``too_many_conditions``, ``too_many_actions``,
    ``no_actions``, ``dangling_edge``, ``self_loop``, ``duplicate_edge``,
    ``branching``, ``cycle``, ``disconnected``, ``bad_edge_order``.
    Param *values* are not type-checked here -- ``validate_rule``
    owns that on conversion -- with one exception: ``flow_args`` on
    an ``invoke_command`` node may be a nested dict, and it is
    validated here against the invoke registry argv schema
    (unknown keys or non-token values reject as ``bad_params``).
    Every other param value must stay scalar.
    """
    if not isinstance(graph, dict) or set(graph) - {"nodes", "edges"}:
        return False, "bad_shape", None
    raw_nodes = graph.get("nodes")
    raw_edges = graph.get("edges")
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        return False, "bad_shape", None
    if len(raw_nodes) > MAX_GRAPH_NODES:
        return False, "too_many_nodes", None

    nodes: dict = {}
    ordered_input = []
    for index, raw in enumerate(raw_nodes):
        if not isinstance(raw, dict) or set(raw) - {"id", "type", "kind", "params", "position"}:
            return False, "bad_shape", None
        node_id = raw.get("id")
        if not isinstance(node_id, str) or not _GRAPH_NODE_ID_RE.match(node_id):
            return False, "bad_node_id", None
        if node_id in nodes:
            return False, "duplicate_node_id", None
        node_type = raw.get("type")
        if node_type not in _GRAPH_NODE_TYPES:
            return False, "bad_node_type", None
        kind = str(raw.get("kind") or "").strip()
        if node_type == "trigger" and kind not in EVENTS:
            return False, "bad_trigger_kind", None
        if node_type == "condition" and kind not in CONDITION_KINDS \
                and kind not in ("any_of", "or", "not"):
            return False, "bad_condition_kind", None
        if node_type == "action" and kind not in ACTIONS:
            return False, "bad_action_kind", None
        params = raw.get("params") or {}
        if not isinstance(params, dict):
            return False, "bad_params", None
        if node_type == "trigger" and params:
            return False, "bad_params", None
        allowed = GRAPH_PARAM_KEYS.get(kind, frozenset())
        if set(params) - allowed:
            return False, "bad_params", None
        if node_type == "condition" and kind in ("any_of", "or", "not"):
            # Passthrough shape only (bounded recursive entry check);
            # leaf values/caps/depth are validate_rule's job on
            # conversion (same split as scalar params below).
            if kind == "any_of" and set(params) != {"any_of"}:
                return False, "bad_params", None
            if kind in ("or", "not") and (set(params) != {"op", "children"}
                                          or params.get("op") != kind):
                return False, "bad_params", None
            raw_entry = ({"any_of": params.get("any_of")} if kind == "any_of"
                         else {"op": kind, "children": params.get("children")})
            clean_entry = _graph_clean_bool_entry(raw_entry, 0)
            if clean_entry is None:
                return False, "bad_params", None
            clean_params = clean_entry
        else:
            clean_params = {}
            for key, value in params.items():
                if value is None:
                    if key == "channel_id":
                        continue
                    return False, "bad_params", None
                if key == "flow_args":
                    cleaned_args = _graph_flow_args(kind, params, value)
                    if cleaned_args is None:
                        return False, "bad_params", None
                    clean_params[key] = cleaned_args
                    continue
                if isinstance(value, (dict, list, tuple, set)):
                    return False, "bad_params", None
                clean_params[key] = value
        position = _graph_position(raw.get("position"), index)
        if position is None:
            return False, "bad_position", None
        node = {"id": node_id, "type": node_type, "kind": kind,
                "params": clean_params, "position": position}
        nodes[node_id] = node
        ordered_input.append(node)

    triggers = [n for n in ordered_input if n["type"] == "trigger"]
    if len(triggers) != 1:
        return False, "trigger_count", None
    conditions = [n for n in ordered_input if n["type"] == "condition"]
    actions = [n for n in ordered_input if n["type"] == "action"]
    if len(conditions) > GRAPH_MAX_CONDITIONS:
        return False, "too_many_conditions", None
    if not actions:
        return False, "no_actions", None
    if len(actions) > MAX_ACTIONS_PER_RULE:
        return False, "too_many_actions", None

    outgoing = {}
    incoming = {}
    seen_edges = set()
    for raw in raw_edges:
        if not isinstance(raw, dict) or set(raw) != {"from", "to"}:
            return False, "bad_shape", None
        source, target = raw["from"], raw["to"]
        if source not in nodes or target not in nodes:
            return False, "dangling_edge", None
        if source == target:
            return False, "self_loop", None
        if (source, target) in seen_edges:
            return False, "duplicate_edge", None
        seen_edges.add((source, target))
        if source in outgoing or target in incoming:
            return False, "branching", None
        outgoing[source] = target
        incoming[target] = source

    # Walk the single chain from the trigger: revisits mean a cycle,
    # leftover nodes mean a disconnected component.
    chain = []
    visited = set()
    current = triggers[0]["id"]
    while current is not None:
        if current in visited:
            return False, "cycle", None
        visited.add(current)
        chain.append(nodes[current])
        current = outgoing.get(current)
    if len(visited) != len(nodes):
        return False, "disconnected", None
    stages = [_GRAPH_STAGE[n["type"]] for n in chain]
    if stages != sorted(stages) or stages[0] != 0:
        return False, "bad_edge_order", None
    return True, "ok", chain


def graph_to_rule(graph, name="") -> tuple:
    """Convert a validated graph to a rule payload via validate_rule.

    Returns ``(ok, reason, normalised_or_None)`` where the normalised
    dict is exactly what ``validate_rule`` returns for the equivalent
    hand-written rule (``name``/``event_type``/``conditions``/``actions``).
    Graph-validation failures keep their graph reasons; rule-level
    failures (caps, templates, snowflakes) keep validate_rule's.
    """
    ok, reason, chain = validate_graph(graph)
    if not ok:
        return False, reason, None
    payload = {
        "name": name,
        "event_type": chain[0]["kind"],
        "conditions": [
            ({"op": n["kind"], "children": n["params"]["children"]}
             if n["kind"] in ("or", "not")
             else {"any_of": n["params"]["any_of"]}
             if n["kind"] == "any_of" else {"kind": n["kind"], **n["params"]})
            for n in chain if n["type"] == "condition"
        ],
        "actions": [
            {"kind": n["kind"], **n["params"]}
            for n in chain if n["type"] == "action"
        ],
    }
    return validate_rule(payload)


def validate_template(template, max_chars=None) -> tuple:
    """Save-time template check: closed variables only (RES-1 §4.6.1).

    ``max_chars`` overrides the send_message cap for embed fields
    (title/description/footer carry their own Discord caps).
    """
    if not isinstance(template, str) or not template.strip():
        return False, "bad_template"
    if len(template) > (MAX_TEMPLATE_CHARS if max_chars is None else max_chars):
        return False, "template_too_long"
    for match in _TEMPLATE_VAR_RE.finditer(template):
        if match.group(1).strip() not in TEMPLATE_VARS:
            return False, "unknown_template_var"
    # A stray unclosed brace is a template error, not a runtime surprise.
    residue = _TEMPLATE_VAR_RE.sub("", template)
    if "{" in residue or "}" in residue:
        return False, "bad_template"
    return True, "ok"


# ---------------------------------------------------------------------------
# Template rendering (single-pass, RES-1 §4.6.2-4)
# ---------------------------------------------------------------------------

def _ascii_snowflake(value) -> str:
    """Return ``value`` only when it is a plain ASCII snowflake string.

    ``str.isdigit()`` alone accepts non-ASCII digits (e.g. Arabic-Indic),
    which must never reach mention markup; length is capped at 32 so an
    oversized digit string renders empty instead of a giant mention.
    """
    text = str(value or "")
    if text.isascii() and text.isdigit() and 1 <= len(text) <= 32:
        return text
    return ""


def _escape_value(value, *, multiline_ok=False) -> str:
    """Escape one user-derived value before substitution.

    Order matters: control/bidi stripping first (so an attacker-supplied
    ZWSP cannot pre-neutralize or double our own), then mass-mention
    breaking, then markdown escaping (backslash first). Display names
    are data, never markup.
    """
    text = str(value if value is not None else "")
    if multiline_ok:
        text = _UNSAFE_CHARS_MULTILINE_RE.sub("", text)
    else:
        text = _UNSAFE_CHARS_RE.sub("", text)
    # Control-character smuggling (R7): C0/DEL have no place in a value.
    text = _VALUE_CONTROL_RE.sub("", text)
    text = _MASS_MENTION_RE.sub(lambda m: "@\u200b" + m.group(1), text)
    for char in _MD_SPECIALS:
        text = text.replace(char, "\\" + char)
    return text


def _name_value(values, key) -> str:
    """Escaped, length-capped name value, used for every name variable."""
    return _escape_value(str(values.get(key) or "")[:MAX_NAME_CHARS])


def render_template(template, values) -> str:
    """Render ``template`` single-pass.

    The template is scanned once; substituted values are data and are
    never re-parsed, so a display name of ``{level}`` stays inert
    text. Unknown variables render empty (save-time validation is the
    rejecting layer; fire time stays total). Variables the event does
    not provide render empty — never a misleading ``0``: ``{level}``
    only when ``values["level"]`` is present (level_up), ``{duration}``
    only when ``values["duration_minutes"]`` is present (voice_leave).

    Variable table (which events populate each — TEMPLATE_VAR_EVENTS):
    ``{user}``/``{user.id}``/``{user.name}``/``{server.name}`` — every
    Phase-1 event; ``{channel}`` — level_up, voice_join, voice_leave
    (not member_join: no natural channel); ``{role}`` — only the rule's
    own configured grant/revoke role, filled by the dispatcher;
    ``{level}`` — level_up only; ``{duration}`` — voice_leave only.
    """
    values = values or {}
    # Mentions generated by {user}/{channel}/{role} below are the
    # intended ones; the final pass preserves exactly those
    # occurrences and breaks every other literal <@...>/<@&...>/<#
    # markup. Preservation is per-occurrence (placeholder per
    # generated mention), not per-string: a literal occurrence that
    # happens to equal a generated mention is still broken.
    _generated_mentions = []
    _sentinel = "\ue000generated-mention\ue001"
    _template_text = str(template or "")
    while _sentinel in _template_text:
        _sentinel += "x"

    def _sub(match):
        var = match.group(1).strip()
        if var == "user.id":
            return _ascii_snowflake(values.get("user_id"))
        if var == "user":
            raw = _ascii_snowflake(values.get("user_id"))
            out = f"<@{raw}>" if raw else ""
        elif var == "user.name":
            out = _name_value(values, "user_name")
        elif var == "server.name":
            out = _name_value(values, "server_name")
        elif var == "channel":
            raw = _ascii_snowflake(values.get("channel_id"))
            out = f"<#{raw}>" if raw else _name_value(values, "channel_name")
        elif var == "role":
            raw = _ascii_snowflake(values.get("role_id"))
            out = f"<@&{raw}>" if raw else _name_value(values, "role_name")
        elif var == "level":
            if values.get("level") is None:
                return ""
            out = str(max(0, _coerce_int(values.get("level"), 0)))
        elif var == "duration":
            if values.get("duration_minutes") is None:
                return ""
            out = str(max(0, _coerce_int(values.get("duration_minutes"), 0)))
        else:
            out = ""
        if _LITERAL_MENTION_RE.fullmatch(out):
            _generated_mentions.append(out)
            return f"{_sentinel}{len(_generated_mentions) - 1}\ue002"
        return out

    rendered = _TEMPLATE_VAR_RE.sub(_sub, _template_text)
    # Final-output pass (red-team F3): a literal mass mention or control
    # character in the template text itself is neutralised too, so the
    # rendered output is safe even if the executor's AllowedMentions
    # backstop were ever dropped. Values were already escaped above, so
    # a masked "@<ZWSP>everyone" does not match the regex again.
    # Order: strip controls/bidi first (incl. any attacker ZWSP), then
    # break non-generated literal mention markup and mass mentions by
    # inserting our own ZWSP (which therefore survives).
    rendered = _OUTPUT_CONTROL_RE.sub("", rendered)
    rendered = _LITERAL_MENTION_RE.sub(
        lambda m: "<\u200b" + m.group(0)[1:],
        rendered,
    )
    rendered = _MASS_MENTION_RE.sub(lambda m: "@\u200b" + m.group(1), rendered)
    # Restore generated mentions per-occurrence (after the final
    # pass, so a literal twin of a generated mention stays broken).
    for index, mention in enumerate(_generated_mentions):
        rendered = rendered.replace(f"{_sentinel}{index}\ue002", mention)
    return rendered


def rendered_too_long(rendered) -> bool:
    """Post-render length re-check (RES-1 §4.6.4)."""
    return len(str(rendered or "")) > MAX_TEMPLATE_CHARS


def render_embed(action, values):
    """Render a send_embed action to clipped embed fields (FLOW6).

    Every field goes through ``render_template`` (the sec-render
    sanitiser: literal mention markup/bidi neutralised, intended
    {user}/{channel}/{role} mentions preserved). Rendered overflow
    past the Discord caps is clipped safely instead of denying —
    the literal saved lengths were already rejected at save time.
    Returns ``{"title", "description", "footer", "color"}`` with
    ``None`` for absent fields; ``color`` is the validated int.
    """
    action = action or {}
    title_t = action.get("title")
    desc_t = action.get("template")
    if desc_t is None:
        desc_t = action.get("text")
    footer_t = action.get("footer")
    title = render_template(title_t, values)[:EMBED_TITLE_MAX_CHARS] \
        if isinstance(title_t, str) and title_t.strip() else None
    description = render_template(desc_t, values)[:EMBED_DESCRIPTION_MAX_CHARS] \
        if isinstance(desc_t, str) and desc_t.strip() else None
    footer = render_template(footer_t, values)[:EMBED_FOOTER_MAX_CHARS] \
        if isinstance(footer_t, str) and footer_t.strip() else None
    colour = action.get("color")
    color = parse_embed_color(colour) if colour is not None else None
    return {"title": title or None, "description": description or None,
            "footer": footer or None, "color": color}


# ---------------------------------------------------------------------------
# Conditions (closed enum, AND-ed, crossing semantics live in callers:
# a level_up event carries old/new level and the level_at_least
# condition additionally requires the threshold to be crossed, so
# re-leveling past an already-held threshold does not re-fire.)
# ---------------------------------------------------------------------------

def content_match(kind, literal, content) -> bool:
    """Pure closed-literal matcher (§4.2): case-sensitive, never raises.

    ``content`` is examined capped at ``CONTENT_EXAMINE_MAX_CHARS`` and is
    never stored by callers. Garbage in -> no match. No regex/glob: the
    literal is compared byte-for-byte (word = bounded occurrence where a
    neighbouring char is absent or not alphanumeric/underscore).
    """
    try:
        if not isinstance(literal, str) or not literal:
            return False
        if len(literal) > CONTENT_LITERAL_MAX_CHARS:
            return False
        if not isinstance(content, str):
            return False
        examined = content[:CONTENT_EXAMINE_MAX_CHARS]
        if kind == "content_exact":
            return examined.strip() == literal
        if kind == "content_prefix":
            return examined.strip().startswith(literal)
        if kind == "content_contains":
            return literal in examined
        if kind == "content_word":
            hay = examined
            start = 0
            idx = hay.find(literal, start)
            while idx != -1:
                before_ok = idx == 0 or not (hay[idx - 1].isalnum() or hay[idx - 1] == "_")
                end = idx + len(literal)
                after_ok = end >= len(hay) or not (hay[end].isalnum() or hay[end] == "_")
                if before_ok and after_ok:
                    return True
                start = idx + 1
                idx = hay.find(literal, start)
            return False
        return False
    except Exception:
        return False


def _rule_has_content_condition(rule) -> bool:
    # FLOW6: content leaves may sit negated or inside an OR group; that
    # must not dodge the hop/feature gates. Walk the stored structure
    # defensively (bounded) so even a tampered nested shape is closed.
    stack = list((rule or {}).get("conditions") or ())
    steps = 0
    while stack and steps < 100:
        steps += 1
        item = stack.pop()
        if isinstance(item, dict):
            if item.get("kind") in CONTENT_CONDITION_KINDS:
                return True
            stack.extend(item.values())
        elif isinstance(item, (list, tuple)):
            stack.extend(item)
    return False


def _rule_has_burst_condition(rule) -> bool:
    return any(leaf.get("kind") in BURST_CONDITION_KINDS
               for c in (rule.get("conditions") or ())
               for leaf in _condition_leaves(c))


def _burst_count_for(counts, window):
    """Count for ``window`` from a cog-fed counts dict, or None.

    Keys may be ints (in-process cog) or decimal strings (any
    serialised hop/test shape); anything else fails closed.
    """
    if not isinstance(counts, dict):
        return None
    for key in (window, str(window)):
        if key in counts:
            return _strict_int(counts[key])
    return None



def _rule_has_corekind_condition(rule) -> bool:
    return any(leaf.get("kind") in COREKIND_CONDITION_KINDS
               for c in (rule.get("conditions") or ())
               for leaf in _condition_leaves(c))


def _context_int(value):
    """Int for a cog-fed context field, else None (fail closed).

    Accepts genuine ints, integral floats and decimal strings;
    bools never coerce (``True == 1`` must not satisfy a count).
    """
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    if isinstance(value, str):
        return _strict_int(value)
    return None


def _event_int_field(event, names):
    for name in names:
        if name in event and event.get(name) is not None:
            return _context_int(event.get(name))
    return None


def _coerce_datetime(value):
    """Aware UTC datetime for datetime/epoch/ISO inputs, else None."""
    try:
        if isinstance(value, datetime):
            moment = value
        elif isinstance(value, bool) or value is None:
            return None
        elif isinstance(value, (int, float)):
            moment = datetime.fromtimestamp(value, tz=timezone.utc)
        elif isinstance(value, str) and value.strip():
            text = value.strip()
            if text.endswith(("Z", "z")):
                text = text[:-1] + "+00:00"
            moment = datetime.fromisoformat(text)
        else:
            return None
    except Exception:
        return None
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _event_datetime(event):
    for name in ("event_timestamp", "timestamp", "event_time",
                 "event_at", "occurred_at"):
        if name in event and event.get(name) is not None:
            moment = _coerce_datetime(event.get(name))
            if moment is not None:
                return moment
    return None


def _event_hour_utc(event):
    hour = _event_int_field(
        event, ("event_hour_utc", "hour_utc", "utc_hour", "event_hour"))
    if hour is not None and 0 <= hour <= 23:
        return hour
    moment = _event_datetime(event)
    return moment.hour if moment is not None else None


def _hour_in_window(hour, start_hour, end_hour) -> bool:
    if start_hour == end_hour:
        return False
    if start_hour < end_hour:
        return start_hour <= hour < end_hour
    # Wrap-around (e.g. 22 -> 6): late evening OR early morning.
    return hour >= start_hour or hour < end_hour


def _account_age_days(event):
    age = _event_int_field(
        event, ("actor_account_age_days", "account_age_days"))
    if age is not None:
        return age
    created = None
    for name in ("actor_created_at", "account_created_at",
                 "actor_account_created_at"):
        if name in event and event.get(name) is not None:
            created = _coerce_datetime(event.get(name))
            if created is not None:
                break
    moment = _event_datetime(event)
    if created is None or moment is None:
        return None
    return int((moment - created).total_seconds() // 86400)


def _rule_has_voice_time_condition(rule) -> bool:
    return any(leaf.get("kind") in VOICE_TIME_CONDITION_KINDS
               for c in (rule.get("conditions") or ())
               for leaf in _condition_leaves(c))


def _leaf_shape_ok(condition) -> bool:
    """Strict stored-leaf shape for fire-time evaluation (FLOW6).

    A malformed leaf must fail closed — in particular a negated leaf
    whose shape is garbage must never flip to True. Values are checked
    with the same bounds ``_validate_leaf_condition`` enforces at save.
    """
    if not isinstance(condition, dict) or "any_of" in condition or "op" in condition:
        return False
    # RT3-15: a tampered condition with a missing/empty/non-snowflake
    # id must never match (empty == empty for channel_is, and a
    # missing role_id vacuously satisfies actor_lacks_role).
    kind = condition.get("kind")
    if kind not in CONDITION_KINDS:
        return False
    if kind in BURST_CONDITION_KINDS:
        # Two-param leaf: _burst_params owns the bounds/defaults.
        if set(condition) - {"kind", "count", "window_seconds", "not"}:
            return False
        if "not" in condition and condition.get("not") is not True:
            return False
        return _burst_params(condition) is not None
    if kind in VOICE_TIME_CONDITION_KINDS:
        if set(condition) - {"kind", "minutes", "not"}:
            return False
        if "not" in condition and condition.get("not") is not True:
            return False
        cap = (VOICE_MINUTES_MAX if kind == "voice_minutes_at_least"
               else STREAM_MINUTES_MAX)
        minutes = condition.get("minutes")
        return (isinstance(minutes, int) and not isinstance(minutes, bool)
                and 1 <= minutes <= cap)
    if kind == "content_has_attachment":
        if set(condition) - {"kind", "not"}:
            return False
        return not ("not" in condition
                    and condition.get("not") is not True)
    if kind == "hour_in_window":
        if set(condition) - {"kind", "start_hour", "end_hour", "not"}:
            return False
        if "not" in condition and condition.get("not") is not True:
            return False
        start_hour = condition.get("start_hour")
        end_hour = condition.get("end_hour")
        return (isinstance(start_hour, int)
                and not isinstance(start_hour, bool)
                and isinstance(end_hour, int)
                and not isinstance(end_hour, bool)
                and 0 <= start_hour <= 23 and 0 <= end_hour <= 23
                and start_hour != end_hour)
    if kind in ("content_length_at_least", "member_count_at_least",
                "account_age_days_at_least"):
        param = CONDITION_PARAM_KEYS[kind]
        if set(condition) - {"kind", param, "not"}:
            return False
        if "not" in condition and condition.get("not") is not True:
            return False
        value = condition.get(param)
        if not isinstance(value, int) or isinstance(value, bool):
            return False
        if kind == "content_length_at_least":
            return (CONTENT_LENGTH_MIN_CHARS_MIN <= value
                    <= CONTENT_LENGTH_MIN_CHARS_MAX)
        if kind == "member_count_at_least":
            return value >= 1
        return value >= 0
    param = CONDITION_PARAM_KEYS[kind]
    if set(condition) - {"kind", param, "not"}:
        return False
    if "not" in condition and condition.get("not") is not True:
        return False
    value = condition.get(param)
    if kind == "level_at_least":
        return isinstance(value, int) and not isinstance(value, bool) and value >= 1
    if kind == "channel_is":
        return _is_snowflake(value)
    if kind in CONTENT_CONDITION_KINDS:
        return (isinstance(value, str)
                and 1 <= len(value) <= CONTENT_LITERAL_MAX_CHARS
                and value == value.strip() and bool(value.strip())
                and not any(ord(c) < 32 or ord(c) == 127 for c in value))
    if kind == "actor_is":
        # ASCII snowflake only (see _validate_leaf_condition).
        return bool(_ascii_snowflake(value))
    return _is_snowflake(value)


def _leaf_base_matches(condition, event) -> bool:
    kind = condition.get("kind")
    if kind == "level_at_least":
        threshold = _coerce_int(condition.get("level"), 0)
        if threshold < 1:
            return False
        new_level = _coerce_int(event.get("level"), 0)
        old_level = _coerce_int(event.get("old_level"), new_level)
        return new_level >= threshold and old_level < threshold
    if kind == "actor_has_role":
        if not _is_snowflake(condition.get("role_id")):
            return False
        return str(condition.get("role_id")) in {str(r) for r in (event.get("actor_role_ids") or ())}
    if kind == "actor_lacks_role":
        if not _is_snowflake(condition.get("role_id")):
            return False
        return str(condition.get("role_id")) not in {str(r) for r in (event.get("actor_role_ids") or ())}
    if kind == "channel_is":
        if not _is_snowflake(condition.get("channel_id")):
            return False
        return str(event.get("channel_id") or "") == str(condition.get("channel_id") or "")
    if kind == "actor_is":
        # Fail closed: a missing/DM actor (no actor_id) or a tampered
        # non-ASCII configured id never matches — including the
        # empty==empty case a plain equality would wrongly admit.
        configured = _ascii_snowflake(condition.get("actor_id"))
        if not configured:
            return False
        actor = _ascii_snowflake(event.get("actor_id"))
        return bool(actor) and actor == configured
    if kind in VOICE_TIME_CONDITION_KINDS:
        # FLOW6 v1: cumulative totals arrive ONLY as ctx keys on the
        # gateway event (the cog's in-memory tracker is the sole
        # producer; core stays pure and reads no DB/clock). Internal
        # hops never carry them (build_hop_event strips the keys), so
        # a chained rule can never match a stale snapshot. Missing /
        # non-numeric / bool values fail closed; plain >= semantics
        # (no crossing requirement, unlike level_at_least).
        # Fire-time re-check (sec-int6 F-1): mirror the content/burst
        # branches -- a tampered/misrouted rule whose event_type is not
        # voice_leave (validate_rule rejects it at save) must not match
        # merely because the cog enriches every event with the totals.
        if event.get("type") != "voice_leave":
            return False
        if event.get("internal_hop"):
            return False
        cap = (VOICE_MINUTES_MAX if kind == "voice_minutes_at_least"
               else STREAM_MINUTES_MAX)
        threshold = _coerce_int(condition.get("minutes"), 0)
        if threshold < 1 or threshold > cap:
            return False
        raw_value = event.get("voice_minutes" if kind == "voice_minutes_at_least"
                               else "stream_minutes")
        if raw_value is None or isinstance(raw_value, bool):
            return False
        return _coerce_int(raw_value, 0) >= threshold
    if kind in CONTENT_CONDITION_KINDS:
        # §4.1/§4.4/§4.5: ephemeral in-memory view only; command-prefixed
        # messages skip content matching (D2); never a template value.
        if event.get("type") != "message_created":
            return False
        if not event.get("guild_id"):
            return False
        if event.get("is_command_invocation"):
            return False
        view = event.get("_content_match_view")
        if not isinstance(view, str):
            return False
        return content_match(kind, condition.get("literal"), view)
    if kind in MESSAGE_CONTEXT_CONDITION_KINDS:
        # FLOW22: message-context kinds match only on a real gateway
        # message carrying the cog-fed snapshot fields. Missing /
        # non-numeric context fails closed (never True); hops are
        # closed in _eval_condition_node and re-checked here.
        if event.get("type") != "message_created":
            return False
        if not event.get("guild_id"):
            return False
        if event.get("is_command_invocation"):
            return False
        if event.get("internal_hop"):
            return False
        if kind == "content_has_attachment":
            count = _event_int_field(
                event, ("attachment_count", "attachments_count"))
            if count is not None:
                return count >= 1
            if isinstance(event.get("has_attachment"), bool):
                return bool(event.get("has_attachment"))
            attachments = event.get("attachments")
            if isinstance(attachments, (list, tuple, set, frozenset)):
                return len(attachments) >= 1
            return False
        threshold = _strict_int(condition.get("min_chars"))
        if (threshold is None
                or not (CONTENT_LENGTH_MIN_CHARS_MIN <= threshold
                        <= CONTENT_LENGTH_MIN_CHARS_MAX)):
            return False
        length = _event_int_field(
            event, ("content_length", "message_length",
                    "_content_length"))
        if length is None:
            view = event.get("_content_match_view")
            if not isinstance(view, str):
                return False
            length = len(view[:CONTENT_EXAMINE_MAX_CHARS])
        return length >= threshold
    if kind == "hour_in_window":
        if event.get("internal_hop"):
            return False
        start_hour = _strict_int(condition.get("start_hour"))
        end_hour = _strict_int(condition.get("end_hour"))
        if (start_hour is None or end_hour is None
                or not (0 <= start_hour <= 23)
                or not (0 <= end_hour <= 23)
                or start_hour == end_hour):
            return False
        hour = _event_hour_utc(event)
        if hour is None:
            return False
        return _hour_in_window(hour, start_hour, end_hour)
    if kind == "member_count_at_least":
        if event.get("internal_hop"):
            return False
        threshold = _strict_int(condition.get("min_count"))
        if threshold is None or threshold < 1:
            return False
        count = _event_int_field(
            event, ("guild_member_count", "member_count"))
        if count is None:
            return False
        return count >= threshold
    if kind == "account_age_days_at_least":
        if event.get("internal_hop"):
            return False
        threshold = _strict_int(condition.get("min_days"))
        if threshold is None or threshold < 0:
            return False
        age = _account_age_days(event)
        if age is None:
            return False
        return age >= threshold
    if kind in BURST_CONDITION_KINDS:
        # Crossing semantics (once-per-window): the cog feeds counts
        # before/after recording this message; match only when this
        # message crosses the threshold (prev < count <= current).
        # Later messages in the same window stay silent until the
        # count drops below threshold (window expiry) and re-crosses.
        # A crossing consumed by a limiter denial does not retry.
        if event.get("type") != "message_created":
            return False
        if not event.get("guild_id"):
            return False
        params = _burst_params(condition)
        if params is None:
            return False
        threshold, window = params
        current = _burst_count_for(event.get("_burst_counts"), window)
        previous = _burst_count_for(event.get("_burst_prev_counts"), window)
        if current is None or previous is None:
            return False
        if current < 0 or previous < 0:
            return False
        return previous < threshold <= current
    return False


def _eval_condition_node(node, event, budget, group_depth=0):
    """Tree-walk one entry; return True/False, or None when malformed.

    None propagates through every combinator (a NOT or OR over garbage
    is garbage, never a rescue) and is also returned for hop-closed
    content leaves (FLOW-P3 §5.5), so neither negation nor grouping
    can resurrect them. ``budget`` is a one-element list holding the
    remaining leaf evaluations for the whole rule (design §2.3):
    exhausted -> None. Canonical ``op`` groups and the alias shapes
    (``any_of`` group, ``not: True`` leaf) evaluate identically.
    """
    try:
        if not isinstance(node, dict):
            return None
        op = None
        children = None
        if "op" in node:
            if set(node) != {"op", "children"} or node.get("op") not in BOOL_OPS:
                return None
            op, children = node["op"], node.get("children")
        elif "any_of" in node:
            if set(node) != {"any_of"}:
                return None
            op, children = "or", node.get("any_of")
        if op is not None:
            if group_depth + 1 > MAX_BOOL_GROUP_DEPTH:
                return None
            if not isinstance(children, (list, tuple)):
                return None
            if op == "not" and len(children) != 1:
                return None
            if op == "or" and len(children) < 2:
                return None
            results = []
            for child in children:
                result = _eval_condition_node(
                    child, event, budget, group_depth + 1)
                if result is None:
                    return None
                results.append(result)
            if op == "not":
                return not results[0]
            return any(results)
        # Leaf (canonical, or alias carrying "not": True).
        if not _leaf_shape_ok(node):
            return None
        if budget[0] <= 0:
            return None
        budget[0] -= 1
        kind = node.get("kind")
        if event.get("internal_hop") and (
                str(kind or "").startswith("content_")
                or kind in BURST_CONDITION_KINDS
                or kind in COREKIND_CONDITION_KINDS
                or kind in VOICE_TIME_CONDITION_KINDS):
            return None
        matched = _leaf_base_matches(node, event)
        return (not matched) if node.get("not") is True else matched
    except Exception:
        return None


def condition_matches(condition, event) -> bool:
    """Evaluate one entry (leaf / or / not, canonical or alias shape).

    Fail closed on any malformed shape: non-dict entries, unknown
    keys, unknown ops, wrong child counts, depth > 2, a leaf total
    over the cap, or any malformed leaf anywhere inside (the whole
    entry fails, even if another leaf would match).
    """
    try:
        event = event or {}
        if not isinstance(condition, dict):
            return False
        if len(_condition_leaves(condition)) > MAX_LEAF_CONDITIONS_PER_RULE:
            return False
        return _eval_condition_node(
            condition, event, [MAX_LEAF_CONDITIONS_PER_RULE]) is True
    except Exception:
        return False


def conditions_match(conditions, event) -> bool:
    """AND of entries with one shared leaf budget; legacy lists unchanged."""
    try:
        if conditions is None:
            return True
        if not isinstance(conditions, (list, tuple)):
            return False
        if sum(len(_condition_leaves(c)) for c in conditions) \
                > MAX_LEAF_CONDITIONS_PER_RULE:
            return False
        budget = [MAX_LEAF_CONDITIONS_PER_RULE]
        return all(_eval_condition_node(c, event or {}, budget) is True
                   for c in conditions)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Permission ceiling (RES-1 §4.1). The context is a plain dict built by
# the caller from live Discord objects:
#   owner_is_member, owner_is_guild_owner, owner_top_position,
#   owner_role_ids (snapshotted at enable), bot_top_position,
#   bot_permissions (set of flags the bot holds right now),
#   target_role_position, target_role_permissions (set of flags),
#   target_member_top_position, target_is_bot_owner (timeout gate),
#   owner_permissions (set of flags), panic_locked (None = unknown).
# ---------------------------------------------------------------------------

ELEVATED = ELEVATED_ROLE_PERMISSIONS


def guild_owner_target_denied(action, ctx):
    """True when the guild-owner target guard (§4.1.3) binds this action.

    Single source for the dispatcher (``_decide_action``, incl.
    dry-runs) and the cog execution-time recheck, so live and dry-run
    verdicts cannot drift. Non-mutating kinds in
    ``GUILD_OWNER_EXEMPT_ACTIONS`` (add_reaction / send_message /
    send_embed) and read-only invoke adapters are exempt; every
    member-mutating kind is denied on a guild-owner target.
    """
    if not ctx or not ctx.get("target_is_guild_owner"):
        return False
    kind = (action or {}).get("kind")
    if kind in GUILD_OWNER_EXEMPT_ACTIONS:
        return False
    if kind == "invoke_command" and (
            invoke_registry_entry((action or {}).get("flow_command_key"))
            or {}).get("mutating") is False:
        return False
    return True


def _target_hierarchy_denial(ctx, owner_is_owner, owner_top, bot_top):
    """Target-side hierarchy gate for member-targeting punitive/naming
    actions (RES-1 §6.2 timeout gate, R19): a flow may never act on a
    bot, on a member at/above the bot's top role, or on a member
    at/above the rule owner's top role (guild owners exempt from the
    owner side only — Discord still binds the bot side).

    Only evaluated when the caller resolved a concrete target
    (``target_member_present``); enable-time pre-checks have no
    target yet and skip this layer. When a target is present, every
    unknown fact fails closed.
    """
    if not ctx.get("target_member_present"):
        return None
    if ctx.get("target_is_bot"):
        return "target_bot"
    target_top = ctx.get("target_top_position")
    if target_top is None or bot_top is None:
        return "target_above_bot"
    if not (int(target_top) < int(bot_top)):
        return "target_above_bot"
    if not owner_is_owner:
        if owner_top is None:
            return "target_above_owner"
        if not (int(target_top) < int(owner_top)):
            return "target_above_owner"
    return None


def _invoke_ceiling_denial(rule, action, ctx):
    """FLOW-P3 3C four-gate fire-time evaluation (design §3.4), fail-closed.

    Gates, in order — all must pass:
    1. code allowlist: key in INVOKE_REGISTRY (``invoke_not_allowlisted``)
plus guild allowlist: ctx ``invoke_guild_granted`` is True
       (``invoke_guild_denied``; the cog prefetches the per-guild grant,
       absent/unknown denies);
    2. panic: entries flagged ``panic_blocked`` deny unless the lock
       state is proven unlocked — unknown = locked
       (``invoke_panic_locked``). Read-only v1 entries are not flagged.
    3. snapshot ceiling + owner-as-invoker: owner still a member and
       still holding every snapshotted role, and the prefetched
       owner-as-invoker gate (ctx ``invoke_owner_gate``: the manual
       command's own kumiho gate evaluated for the rule owner) is
       proven True — False/None/missing denies (``invoke_owner_lost``);
    4. bot permission: the entry's required flags present in
       ``bot_permissions`` (output-channel facts from the cog)
       (``invoke_bot_lost``).
    Args are re-validated here too (``invoke_bad_args``) so a tampered
    row cannot widen argv through any single layer.
    """
    entry = invoke_registry_entry(action.get("flow_command_key"))
    if entry is None:
        return "invoke_not_allowlisted"
    _args, reason = validate_invoke_args(
        action.get("flow_command_key"), action.get("flow_args"))
    if _args is None:
        return reason
    if ctx.get("invoke_guild_granted") is not True:
        return "invoke_guild_denied"
    if entry.get("panic_blocked") and ctx.get("panic_locked") is not False:
        return "invoke_panic_locked"
    if not ctx.get("owner_is_member"):
        return "invoke_owner_lost"
    snapshot_roles = {str(r) for r in (ctx.get("snapshot_owner_role_ids") or ())}
    current_roles = {str(r) for r in (ctx.get("owner_role_ids") or ())}
    if snapshot_roles and not snapshot_roles.issubset(current_roles):
        return "invoke_owner_lost"
    if ctx.get("invoke_owner_gate") is not True:
        return "invoke_owner_lost"
    # Per-entry owner Discord-permission requirement (design §3.4.3,
    # FLOW11 slowmode: owner needs manage_channels live). Guild
    # owners and Administrators pass, like every other owner-perm
    # layer in this module; unknown/absent facts fail closed.
    required_owner = set(entry.get("owner_permissions") or ())
    if required_owner and not ctx.get("owner_is_guild_owner"):
        owner_perms = {str(p) for p in (ctx.get("owner_permissions") or ())}
        if ("administrator" not in owner_perms
                and not required_owner.issubset(owner_perms)):
            return "invoke_owner_lost"
    bot_perms = {str(p) for p in (ctx.get("bot_permissions") or ())}
    if not set(entry.get("bot_permissions") or ()).issubset(bot_perms):
        return "invoke_bot_lost"
    return None


def ceiling_denial(rule, action, ctx):
    """Return a stable denial reason, or ``None`` when the ceiling passes.

    Fail-closed: a missing/unknown fact denies.
    """
    kind = action.get("kind")
    ctx = ctx or {}
    # FLOW-P3 3C: invoke has its own reason vocabulary (design §3.8);
    # route before the shared prelude so denials read invoke_*.
    if kind == "invoke_command":
        return _invoke_ceiling_denial(rule, action, ctx)
    if not ctx.get("owner_is_member"):
        return "ceiling_owner_lost"
    # Panic lock blocks punitive actions while locked; unknown = locked.
    if kind in PUNITIVE_ACTIONS and ctx.get("panic_locked") is not False:
        return "panic_locked"

    # Snapshot bound: the owner must still hold every snapshotted role
    # that vouched for this rule (a promotion never widens silently).
    snapshot_roles = {str(r) for r in (ctx.get("snapshot_owner_role_ids") or ())}
    current_roles = {str(r) for r in (ctx.get("owner_role_ids") or ())}
    if snapshot_roles and not snapshot_roles.issubset(current_roles):
        return "ceiling_owner_lost"
    # RT3-01: an empty/missing snapshot makes the subset bound above
    # vacuous. For kinds whose only owner-side binding is that snapshot
    # (rewards/sends write through the bot; reactions bind via the live
    # perm check below plus this bound), fail closed unless the owner
    # is the guild owner, whose authority needs no role snapshot.
    if kind in ("add_reaction", "grant_xp", "grant_coins", "send_message", "send_embed") \
            and not ctx.get("owner_is_guild_owner") and not snapshot_roles:
        return "ceiling_owner_lost"

    bot_perms = {str(p) for p in (ctx.get("bot_permissions") or ())}
    owner_perms = {str(p) for p in (ctx.get("owner_permissions") or ())}
    owner_is_owner = bool(ctx.get("owner_is_guild_owner"))
    owner_top = ctx.get("owner_top_position")
    bot_top = ctx.get("bot_top_position")

    if kind in ("grant_role", "revoke_role"):
        # L-3: missing/misformatted/unknown role flags fail closed —
        # an explicit empty set is the only proven non-elevated role.
        if kind == "grant_role" and has_elevated_flag(
                ctx.get("target_role_permissions")):
            return "ceiling_role_elevated"
        # Red-team F1 (R4/R5 stale authority): the owner must still hold
        # Manage Roles (or Administrator / guild ownership) live at fire
        # time. Role-position checks alone let a demoted author who kept
        # the snapshot roles keep granting roles forever.
        if not owner_is_owner and "manage_roles" not in owner_perms \
                and "administrator" not in owner_perms:
            # FLOW7-CEILREASON: a present snapshot proves the owner was
            # observed at enable time, so a live perm loss is a distinct,
            # diagnosable failure (persona-mod L1 grant_role denied with
            # opaque ceiling_owner_lost). Empty/missing snapshot keeps
            # ceiling_owner_lost (the empty-snapshot deadlock shape).
            return "ceiling_owner_perm_lost" if snapshot_roles \
                else "ceiling_owner_lost"
        if "manage_roles" not in bot_perms:
            return "ceiling_bot_lost"
        position = ctx.get("target_role_position")
        if position is None or bot_top is None:
            return "ceiling_bot_lost"
        if not (int(position) < int(bot_top)):
            return "ceiling_bot_lost"
        if not owner_is_owner:
            if owner_top is None:
                return "ceiling_owner_lost"
            if not (int(position) < int(owner_top)):
                return "ceiling_owner_lost"
        return None

    if kind in ("timeout_member", "untimeout_member"):
        if "moderate_members" not in bot_perms:
            return "ceiling_bot_lost"
        if not owner_is_owner and "moderate_members" not in owner_perms \
                and "administrator" not in owner_perms:
            # FLOW7-CEILREASON: same distinction as grant/revoke above.
            return "ceiling_owner_perm_lost" if snapshot_roles \
                else "ceiling_owner_lost"
        # Red-team F2 (R19): the bot owner is never a flow timeout target,
        if ctx.get("target_is_bot_owner"):
            return "target_bot_owner"
        denial = _target_hierarchy_denial(ctx, owner_is_owner, owner_top, bot_top)
        if denial:
            return denial
        # Enable-time shape (FLOW-UX-PERSONA2): the cog builds the
        # ceiling context with member=None, which still sets
        # target_member_top_position=None as a present key. Without
        # this guard a timeout rule could never enable through
        # f.akıs enable (always ceiling_bot_lost) even though the
        # dry-run passed — the hierarchy layer has no concrete target
        # to judge yet and is re-checked at every live fire.
        if "target_member_top_position" not in ctx \
                or ctx.get("target_member_present") is False:
            return None
        target_top = ctx.get("target_member_top_position")
        if target_top is None or bot_top is None:
            return "ceiling_bot_lost"
        if not int(target_top) < int(bot_top):
            return "ceiling_bot_lost"
        if not owner_is_owner:
            if owner_top is None:
                return "ceiling_owner_lost"
            if not int(target_top) < int(owner_top):
                return "ceiling_owner_lost"
        return None

    if kind == "set_nickname":
        if "manage_nicknames" not in bot_perms:
            return "ceiling_bot_lost"
        if not owner_is_owner and "manage_nicknames" not in owner_perms \
                and "administrator" not in owner_perms:
            return "ceiling_owner_lost"
        denial = _target_hierarchy_denial(ctx, owner_is_owner, owner_top, bot_top)
        if denial:
            return denial
        return None

    if kind == "add_reaction":
        if "add_reactions" not in bot_perms:
            return "ceiling_bot_lost"
        # RT3-01: the owner must still hold add_reactions live at fire
        # time (ACTION_TIERS contract), like set_nickname/grant_role.
        # Bot-only checking let a demoted author keep firing reactions.
        if not owner_is_owner and "add_reactions" not in owner_perms \
                and "administrator" not in owner_perms:
            return "ceiling_owner_lost"
        return None

    if kind in ("grant_xp", "grant_coins"):
        # Rewards write through the bot's own economy/level ledgers: no
        # extra Discord permission is needed, and the generic owner
        # membership + snapshot checks above still bind the rule to
        # the human who vouched for it (empty snapshot now fails
        # closed for non-owners, RT3-01). Amount caps are code
        # constants re-checked in the dispatcher.
        return None

    if kind in ("send_message", "send_embed"):
        # RT3-09: a dangling send target must fail the enable-time
        # ceiling loop too (web/bot enable call only ceiling_denial),
        # not just the fire-time target_denial.
        if ctx.get("target_channel_missing"):
            return "target_channel_missing"
        if "send_messages" not in bot_perms or "view_channel" not in bot_perms:
            return "ceiling_bot_lost"
        # Embeds additionally need the bot's embed_links in the
        # concrete send channel (proven by the cog's _send_ctx).
        if kind == "send_embed" and "embed_links" not in bot_perms:
            return "ceiling_bot_lost"
        return None

    return "action_not_allowlisted"


def target_denial(action, ctx):
    """Dangling-reference denial reason, or ``None`` when targets resolve.

    Checked independently of (and before) the permission ceiling: a
    role/channel deleted after rule creation, a member who left the
    guild between trigger and action, or a guild the bot is no longer
    in must fail soft as ``denied_target`` — never as a ceiling loss
    and never as a Discord API error (RES-1 R14, FLOW-NIGHT-6 items
    1/5). The caller builds these flags from live objects:

    - ``guild_unavailable``: bot no longer has the guild (deleted /
      bot removed mid-flight).
    - ``member_not_in_guild``: the action's member target is not a
      current guild member (left/kicked between trigger and action).
    - ``target_role_missing``: grant/revoke role id resolves to no
      role in this guild.
    - ``target_channel_missing``: send target channel resolves to no
      channel in this guild.
    """
    ctx = ctx or {}
    if ctx.get("guild_unavailable"):
        return "guild_unavailable"
    kind = (action or {}).get("kind")
    # L-2: every member-targeting kind gets the departed-member check
    # (MEMBER_TARGET_ACTIONS is the one shared constant; the executor
    # recheck routes through this same helper).
    if kind in MEMBER_TARGET_ACTIONS \
            and ctx.get("member_not_in_guild"):
        return "member_not_in_guild"
    if kind in ("grant_role", "revoke_role") and ctx.get("target_role_missing"):
        return "target_role_missing"
    # RT3-09: add_reaction lands in the triggering channel, so a
    # missing target channel is a dangling reference for it too.
    if kind in ("send_message", "send_embed", "add_reaction") and ctx.get("target_channel_missing"):
        return "target_channel_missing"
    # FLOW-P3 3C: unresolved invoke target member / output channel
    # (prefetched by the cog from live objects) fails soft like other
    # dangling references.
    if kind == "invoke_command" and ctx.get("invoke_target_missing"):
        return "member_not_in_guild"
    if kind == "invoke_command" and ctx.get("invoke_channel_missing"):
        return "target_channel_missing"
    return None


# ---------------------------------------------------------------------------
# Static cycle check (RES-1 §4.2 Layer 2)
# ---------------------------------------------------------------------------

def find_cycle(rules, emitted_map=None):
    """Return a cycle (list of rule ids) in the rule graph, or None.

    Edge R1 -> R2 exists when an action of R1 can emit R2's trigger
    event under ``emitted_map`` *as an internal hop*. A self-loop
    counts as a cycle.

    Gateway vs. hop entry (persona-p3 D1): a rule carrying a
    ``content_*`` condition can only fire on the gateway
    ``message_created`` entry (a real member message carrying an
    in-memory content view). Content conditions are closed on
    internal hops (``condition_matches`` / ``dispatch_decisions``:
    a hop has ``origin="flow"`` + ``internal_hop=True``, carries no
    content view, and such a rule is skipped), so no action emission
    can ever reach a content rule — draw no hop edge into it. In
    particular the canonical ``message_created + content_* ->
    send_message`` rule is not a self-loop: its own
    ``send_message`` hop cannot re-fire it, and the runtime
    ``origin="flow"`` suppression is the backstop for any other
    re-entry. Plain (non-content) ``message_created`` rules remain
    hop targets, so genuine cycles through them (including
    self-loops and A->B->A) are still rejected.
    """
    emitted_map = ACTION_EMITTED_EVENTS if emitted_map is None else emitted_map
    rules = list(rules or ())
    by_event = {}
    for rule in rules:
        # Content-conditioned rules are gateway-only targets: they
        # are never hop-reachable, so they must not appear as the
        # target of an emitted-event edge. FLOW6 voice/stream-time
        # rules are likewise gateway-only in v1 (hops never carry
        # tracker totals), so they draw no hop edge either.
        if _rule_has_content_condition(rule) \
                or _rule_has_voice_time_condition(rule) \
                or _rule_has_corekind_condition(rule) \
                or _rule_has_burst_condition(rule):
            continue
        by_event.setdefault(rule.get("event_type"), []).append(rule.get("id"))
    graph = {rule.get("id"): set() for rule in rules}
    for rule in rules:
        for action in rule.get("actions") or ():
            for emitted in emitted_map.get(action.get("kind"), ()):
                for target_id in by_event.get(emitted, ()):
                    graph[rule.get("id")].add(target_id)

    visiting, done, stack = set(), set(), []

    def _visit(node):
        visiting.add(node)
        stack.append(node)
        for nxt in sorted(graph.get(node, ()), key=str):
            if nxt in visiting:
                start = stack.index(nxt)
                return stack[start:] + [nxt]
            if nxt not in done:
                found = _visit(nxt)
                if found:
                    return found
        visiting.discard(node)
        stack.pop()
        done.add(node)
        return None

    for rule in rules:
        rid = rule.get("id")
        if rid not in done:
            found = _visit(rid)
            if found:
                return found
    return None


# ---------------------------------------------------------------------------
# Rate limiting (RES-1 §4.3): token buckets with an injectable clock.
# ---------------------------------------------------------------------------

class TokenBucket:
    """Sustained-rate token bucket with burst allowance."""

    def __init__(self, rate_per_min, burst):
        self.rate = float(rate_per_min) / 60.0
        self.capacity = float(burst)
        self._tokens = float(burst)
        self._last = None

    def available(self, now, cost=1.0) -> bool:
        """Peek without consuming (dry-run must not spend live budget)."""
        now = float(now)
        tokens = self._tokens
        if self._last is not None:
            elapsed = max(0.0, now - self._last)
            tokens = min(self.capacity, tokens + elapsed * self.rate)
        return tokens >= cost

    def take(self, now, cost=1.0) -> bool:
        now = float(now)
        if self._last is None:
            self._last = now
        else:
            elapsed = max(0.0, now - self._last)
            self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
            self._last = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False


# Synthetic actor key for system/no-actor events (M-4): the per-actor
# interval (including the 1h timeout floor) applies under this key
# instead of being skipped, so unattributed events cannot re-fire
# unboundedly. It is a plain string so guard-state persistence and
# seeding reuse the existing per-actor paths unchanged.
NONE_ACTOR_ID = "__none__"


def _actor_key_part(actor_id) -> str:
    return NONE_ACTOR_ID if actor_id is None else str(actor_id)


class FlowLimiter:
    """Per-(rule,actor) min-interval + per-rule + per-guild buckets."""

    def __init__(self, clock=None):
        self._clock = clock or time.time
        self._actor_stamps = {}
        self._rule_buckets = {}
        self._guild_buckets = {}
        # FLOW-P3 3C: owner-scoped invoke cooldown stamps keyed
        # (guild, owner, flow_command_key) — never trigger-actor or
        # per-rule keyed (design §3.4.4/R9). In-memory like the token
        # buckets; a restart can refund at most one cooldown window.
        self._invoke_stamps = {}

    def _bucket(self, store, key, rate, burst):
        bucket = store.get(key)
        if bucket is None:
            bucket = TokenBucket(rate, burst)
            store[key] = bucket
        return bucket

    def check(self, *, guild_id, rule_id, actor_id, min_interval=None,
              extra_actor_cooldown=0, consume=True) -> tuple:
        """Return ``(allowed, reason)``; stamps only when allowed.

        ``consume=False`` (dry-run) peeks without spending tokens or
        stamping the actor, so a test run never throttles a live fire.
        The limiter is spent once per rule per event by the
        dispatcher, never once per action (a multi-action rule's
        second action must not be denied by its own first stamp).
        """
        now = float(self._clock())
        interval = RULE_ACTOR_MIN_INTERVAL if min_interval is None else int(min_interval)
        interval = max(interval, int(extra_actor_cooldown or 0))
        # M-4: actor_id=None uses the synthetic system key — the
        # interval check and stamp below apply exactly as for a real
        # actor, so the timeout floor binds unattributed refires too.
        key = (str(guild_id), str(rule_id), _actor_key_part(actor_id))
        if interval > 0:
            last = self._actor_stamps.get(key)
            if last is not None and now - float(last) < interval:
                return False, "rate_rule_actor"
        rule_bucket = self._bucket(
            self._rule_buckets, (str(guild_id), str(rule_id)),
            RULE_RATE_PER_MIN, RULE_BURST,
        )
        guild_bucket = self._bucket(
            self._guild_buckets, str(guild_id), GUILD_RATE_PER_MIN, GUILD_BURST,
        )
        # Peek both buckets before taking either (M-3): a guild denial
        # must not strand the already-taken rule token.
        if not rule_bucket.available(now):
            return False, "rate_rule"
        if not guild_bucket.available(now):
            return False, "rate_guild"
        if not consume:
            return True, "ok"
        rule_bucket.take(now)
        guild_bucket.take(now)
        self._actor_stamps[key] = now
        return True, "ok"

    def actor_stamp(self, guild_id, rule_id, actor_id):
        """Current in-memory stamp for one (rule,actor), or None.

        ``actor_id=None`` reads the synthetic system key (M-4).
        """
        stamp = self._actor_stamps.get(
            (str(guild_id), str(rule_id), _actor_key_part(actor_id)))
        return float(stamp) if stamp is not None else None

    def seed_actor_stamp(self, guild_id, rule_id, actor_id, stamp_ts):
        """Restore a persisted stamp after restart (FLOW-NIGHT-6 item 4).

        Only fills an absent key: a stamp already recorded by this
        process is fresher and always wins. Returns True when seeded.
        """
        key = (str(guild_id), str(rule_id), _actor_key_part(actor_id))
        if key in self._actor_stamps:
            return False
        try:
            value = float(stamp_ts)
        except (TypeError, ValueError):
            return False
        # RT3-12: a future stamp (clock skew / tampered row) would
        # lock the actor out indefinitely; clamp to now. NaN never
        # compares sensibly, so reject it outright.
        if value != value:
            return False
        now = float(self._clock())
        if value > now:
            value = now
        self._actor_stamps[key] = value
        return True

    def invoke_cooldown(self, *, guild_id, owner_id, flow_command_key,
                        cooldown_seconds, consume=True) -> tuple:
        """Owner-scoped invoke cooldown (FLOW-P3 3C, design §3.4.4).

        Returns ``(allowed, reason)``; stamps only when allowed and
        ``consume`` (dry-runs peek). Keyed (guild, owner, key) so a
        spamming trigger actor cannot burn another owner's bucket and
        rule churn cannot reset it.
        """
        now = float(self._clock())
        interval = max(0, int(cooldown_seconds or 0))
        stamps = getattr(self, "_invoke_stamps", None)
        if stamps is None:
            stamps = self._invoke_stamps = {}
        key = (str(guild_id), _actor_key_part(owner_id), str(flow_command_key))
        if interval > 0:
            last = stamps.get(key)
            if last is not None and now - float(last) < interval:
                return False, "invoke_cooldown"
        if consume:
            stamps[key] = now
        return True, "ok"

    def reset(self):
        self._actor_stamps.clear()
        self._rule_buckets.clear()
        self._guild_buckets.clear()
        stamps = getattr(self, "_invoke_stamps", None)
        if stamps is not None:
            stamps.clear()


# ---------------------------------------------------------------------------
# Rule identity: content hash binds audit rows and enablement to the
# exact rule text that fired (RES-1 §4.7, hash-bound approval §4.8).
# ---------------------------------------------------------------------------

def rule_version(rule) -> str:
    """Content hash binding enablement/audit to the exact rule (M-8).

    Covers the trigger, conditions and actions PLUS every
    authorization-relevant field the security review listed:
    ``cooldown_seconds`` (rate identity), ``created_by`` and the
    ``owner_role_ids_snapshot`` (ceiling identity), ``guild_id``
    (scope binding) and ``name``. Editing any of them changes the
    version, so an enabled rule returns to testing and must
    re-dry-run instead of silently keeping its live state. Values
    are normalised (ints/strings/sorted snapshot) so equivalent
    records hash identically regardless of source types.
    """
    rule = rule or {}
    canonical = {
        "event_type": rule.get("event_type"),
        "conditions": sorted(
            (rule.get("conditions") or []),
            key=lambda c: json.dumps(c, sort_keys=True),
        ),
        "actions": rule.get("actions") or [],
        "cooldown_seconds": _coerce_int(rule.get("cooldown_seconds"), 0),
        "created_by": str(rule.get("created_by") or ""),
        "guild_id": str(rule.get("guild_id") or ""),
        "name": str(rule.get("name") or ""),
        "owner_role_ids_snapshot": sorted(
            str(r) for r in (rule.get("owner_role_ids_snapshot") or ())),
    }
    payload = json.dumps(canonical, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


def preview_hash(text) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:32]


# ---------------------------------------------------------------------------
# L2 second-admin approval (M-12 / FIX-3, RES-1 section 4.8).
#
# Enable-time only: fire-time gates (ceiling, hierarchy, panic, rate)
# are untouched and re-checked on every execution regardless of any
# approval. An approval is a plain dict minted for one exact rule
# content hash by a second admin (the enabler, who must differ from
# the rule author). It is single-use: callers mint it for one enable
# attempt and audit it on success; re-editing the rule changes
# ``rule_version`` so a stale approval stops matching and a fresh
# second-admin approval is required.
# ---------------------------------------------------------------------------

def make_l2_approval(rule, approver_id) -> dict:
    """Mint a hash-bound L2 approval for ``rule`` by ``approver_id``."""
    rule = rule or {}
    return {
        "approver_id": str(approver_id or ""),
        "rule_id": str(rule.get("id") or ""),
        "rule_version": rule_version(rule),
    }


def l2_approval_denial(rule, *, enabler_id=None, approval=None):
    """Return a denial reason when an L2 rule lacks a valid approval.

    ``None`` means no denial (including every non-L2 rule, so L0/L1
    enablement is unaffected). For L2 rules the approval must exist,
    its approver must differ from the rule author, the enabler must
    be that approver (single-use by the approving second admin), and
    the approval must be bound to the rule's current content hash.
    """
    rule = rule or {}
    if rule_tier(rule) != "L2":
        return None
    author_id = str(rule.get("created_by") or "")
    if not isinstance(approval, dict) or not approval:
        return "l2_approval_required"
    approver_id = str(approval.get("approver_id") or "")
    if not approver_id or not author_id:
        return "l2_approval_required"
    if approver_id == author_id:
        return "l2_self_approval_denied"
    enabler = str(enabler_id or "")
    if not enabler or approver_id != enabler:
        return "l2_approval_enabler_mismatch"
    approved_version = str(approval.get("rule_version") or "")
    if not approved_version or not hmac.compare_digest(
            approved_version, rule_version(rule)):
        return "l2_approval_hash_mismatch"
    approved_rule_id = str(approval.get("rule_id") or "")
    if approved_rule_id and rule.get("id") \
            and approved_rule_id != str(rule.get("id")):
        return "l2_approval_hash_mismatch"
    return None


# ---------------------------------------------------------------------------
# Dispatcher (decision only; the cog executes allowed actions).
#
# Event dict: {type, guild_id, actor_id, actor_is_bot, actor_role_ids,
#   channel_id, level, old_level, trace_id, depth, origin}
# Decision dict per action: {rule_id, action, outcome, reason,
#   dry_run, rendered (send_message preview), suspend_rule}
# Outcomes: executed (caller executes), dry_run, denied_rate,
# denied_ceiling, denied_loop, denied_depth, denied_target,
# suppressed_bot_origin, queue_full.
# ---------------------------------------------------------------------------

def dispatch_decisions(event, rules, *, ctx_for, limiter=None, dry_run=False,
                       global_off=False, guild_suspended=False, panic_locked=None,
                       visited=None, daily_count=0, content_feature_off=None,
                       burst_feature_off=None,
                       voice_time_feature_off=None,
                       fired_so_far=0, invoke_feature_off=False):
    """Decide firing for every action of every matching rule.

    ``ctx_for(rule, action, event)`` builds the ceiling context dict.
    Returns ``(decisions, visited)`` where ``visited`` is the updated
    per-trace visited set (callers thread it across chained hops).
    Denials are silent to members by construction — nothing here
    produces chat text; the caller audits every decision.

    ``fired_so_far`` carries the per-trace rule budget across hops
    (FLOW-P3 §5.4.3): ``MAX_RULES_PER_EVENT`` caps rules fired per
    *trace*, not per hop event, so fan-out cannot multiply through
    chaining. Callers thread it like ``visited`` by counting the
    distinct rules fired per hop. As a backstop, the budget also
    derives from the threaded ``visited`` set: rules already visited
    under this trace id (including the empty trace id of a hop minted
    without one) count against the cap even when the caller forgot
    ``fired_so_far`` — the effective spend is the max of the two.
    """
    event = event or {}
    decisions = []
    visited: set = set(visited or ())
    trace_id = str(event.get("trace_id") or "")
    depth = _coerce_int(event.get("depth"), 0)
    limiter = limiter or FlowLimiter()
    if content_feature_off is None:
        content_feature_off = not content_triggers_enabled()
    if burst_feature_off is None:
        burst_feature_off = not burst_conditions_enabled()
    if voice_time_feature_off is None:
        voice_time_feature_off = not voice_time_conditions_enabled()

    # Layer 1: bot-origin (and flow-origin) events never fire rules.
    # The one exception is a cog-generated internal hop
    # (FLOW-P3 §5.1): origin "flow" + internal_hop — gateway events
    # never carry that flag (the cog strips it at its entry point),
    # so this reopens no gateway re-entry path.
    is_internal_hop = bool(event.get("internal_hop")) and event.get("origin") == "flow"
    if event.get("actor_is_bot") or (
            event.get("origin") in ("bot", "flow") and not is_internal_hop):
        return [{
            "rule_id": None, "action": None,
            "outcome": "suppressed_bot_origin", "reason": "bot_origin",
            "dry_run": bool(dry_run), "rendered": None, "suspend_rule": False,
        }], visited

    fired = _coerce_int(fired_so_far, 0)
    # Per-trace budget backstop (RT3 §13): rules a previous hop of this
    # trace already visited count against the cap even if the caller
    # threaded only ``visited`` and not ``fired_so_far``. Counted once,
    # before this dispatch adds its own entries.
    fired = max(fired, sum(
        1 for key in visited
        if isinstance(key, tuple) and key and str(key[0]) == trace_id))
    for rule in rules or ():
        if str(rule.get("event_type")) != str(event.get("type")):
            continue
        # Red-team F4 (R11 defense in depth): a rule bound to another
        # guild never fires here, even if a caller handed the dispatcher
        # a foreign rule list. Rules without a guild binding (legacy
        # test fixtures) keep the historical behaviour; DB records and
        # the cog always carry guild_id.
        rule_guild = rule.get("guild_id")
        if rule_guild and str(rule_guild) != str(event.get("guild_id") or ""):
            decisions.append(_decision(rule, None, "denied_target",
                                       "cross_guild", dry_run, None))
            continue
        if rule.get("state") not in (LIVE_STATE,) and not (
                dry_run and rule.get("state") in DRY_RUN_STATES):
            continue
        # FLOW-P3 §5.5 (integration): content conditions are closed on
        # internal hops — the hop carries no content view, so such a
        # rule simply does not match (no decision), instead of the
        # gateway feature_off denial below.
        if is_internal_hop and (_rule_has_content_condition(rule)
                                or _rule_has_burst_condition(rule)):
            continue
        if is_internal_hop and _rule_has_voice_time_condition(rule):
            continue
        if is_internal_hop and _rule_has_corekind_condition(rule):
            continue
        if content_feature_off and _rule_has_content_condition(rule):
            for _action in (rule.get("actions") or ()):
                decisions.append(_decision(rule, _action, "denied_ceiling",
                                           "feature_off", dry_run, None))
            continue
        if burst_feature_off and _rule_has_burst_condition(rule):
            for _action in (rule.get("actions") or ()):
                decisions.append(_decision(rule, _action, "denied_ceiling",
                                           "feature_off", dry_run, None))
            continue
        if voice_time_feature_off and _rule_has_voice_time_condition(rule):
            for _action in (rule.get("actions") or ()):
                decisions.append(_decision(rule, _action, "denied_ceiling",
                                           "feature_off", dry_run, None))
            continue
        if not conditions_match(rule.get("conditions"), event):
            continue
        # Trace re-entry (Layer 3): same rule twice in one trace denies.
        # The empty trace id is a trace too (RT3 §11): a hop minted
        # without one must not reset re-entry protection when the
        # caller threads ``visited`` across hops.
        trace_key = (trace_id, str(rule.get("id")))
        if trace_key in visited:
            decisions.append(_decision(rule, None, "denied_loop", "trace_reentry",
                                       dry_run, None))
            continue
        # Per-event rule cap: only rules that actually match (type,
        # state, conditions, trace) are "denied by the cap" — a rule
        # that never entered the running must not produce a decision
        # (every decision becomes an audit row in the cog).
        if fired >= MAX_RULES_PER_EVENT:
            decisions.append(_decision(rule, None, "queue_full", "event_rule_cap",
                                       dry_run, None))
            continue
        fired += 1
        visited.add(trace_key)

        # M-3: decide every action BEFORE spending limiter budget.
        # Ceiling/target/render denials are computed first (the
        # _decide_action path needs no limiter state); the limiter is
        # consulted only when at least one action would execute, so a
        # denied fire leaves guild/rule tokens and actor stamps
        # untouched, while an approved fire still spends exactly once
        # per rule (anti-flood property preserved). Dry-runs peek.
        # A timeout action raises the per-(rule,actor) floor to >=1h
        # for the whole rule (stricter sibling actions are acceptable).
        extra_cooldown = (
            TIMEOUT_MIN_USER_COOLDOWN
            if any(a.get("kind") == "timeout_member"
                   for a in (rule.get("actions") or ()))
            else 0
        )
        rule_decisions = []
        sends_seen = 0
        for action in rule.get("actions") or ():
            # M-5: per-effect send cap — at most MAX_SENDS_PER_FIRE
            # channel executions per rule-fire, counting every kind
            # in SEND_MESSAGE_ACTIONS (channel-send today; a future
            # DM-send kind joins the set and shares the same cap).
            # Later sends in a tampered row deny before any ctx/render.
            if (action or {}).get("kind") in SEND_MESSAGE_ACTIONS:
                sends_seen += 1
                if sends_seen > MAX_SENDS_PER_FIRE:
                    rule_decisions.append(_decision(
                        rule, action, "denied_target", "send_cap_exceeded",
                        dry_run, None))
                    continue
            rule_decisions.append(_decide_action(
                rule, action, event,
                ctx_for=ctx_for, limiter=limiter, dry_run=dry_run,
                global_off=global_off, guild_suspended=guild_suspended,
                panic_locked=panic_locked, depth=depth,
                daily_count=daily_count,
                invoke_feature_off=invoke_feature_off,
            ))
        if any(d.get("outcome") in ("executed", "dry_run")
               for d in rule_decisions):
            cooldown = _coerce_int(rule.get("cooldown_seconds"), 0)
            if cooldown <= 0:
                cooldown = RULE_ACTOR_MIN_INTERVAL
            cooldown = min(cooldown, MAX_COOLDOWN_SECONDS)
            if _rule_has_content_condition(rule):
                # §4.3: content rules floor per-(rule,actor) at 5s even
                # when cooldown_seconds=0 / a small value is configured.
                cooldown = max(cooldown, RULE_ACTOR_MIN_INTERVAL)
            allowed, rate_reason = limiter.check(
                guild_id=event.get("guild_id"), rule_id=rule.get("id"),
                actor_id=event.get("actor_id"),
                min_interval=cooldown,
                extra_actor_cooldown=extra_cooldown,
                consume=not dry_run,
            )
            if not allowed:
                # Only would-execute actions become rate denials;
                # earlier ceiling/target/render denials keep their
                # more specific verdict (and spent nothing).
                for index, decision in enumerate(rule_decisions):
                    if decision.get("outcome") in ("executed", "dry_run"):
                        rule_decisions[index] = _decision(
                            rule, decision.get("action"), "denied_rate",
                            rate_reason, dry_run, None)
        decisions.extend(rule_decisions)
    return decisions, visited


def _decision(rule, action, outcome, reason, dry_run, rendered, suspend=False):
    return {
        "rule_id": rule.get("id") if rule else None,
        "action": action,
        "outcome": outcome,
        "reason": reason,
        "dry_run": bool(dry_run),
        "rendered": rendered,
        # RT3-13: a dry-run mutates nothing, so it may never request
        # suspension regardless of what the caller computed.
        "suspend_rule": bool(suspend) and not dry_run,
    }


def _decide_action(rule, action, event, *, ctx_for, limiter, dry_run,
                   global_off, guild_suspended, panic_locked, depth,
                   daily_count, invoke_feature_off=False):
    kind = (action or {}).get("kind")
    # Deny-by-default executor: unknown kinds fail closed (§4.4).
    if kind not in ACTIONS:
        return _decision(rule, action, "denied_target", "action_not_allowlisted", dry_run, None)
    # Kill switches (§4.8): global env, then guild, then rule state.
    if global_off:
        return _decision(rule, action, "denied_ceiling", "kill_switch_global", dry_run, None)
    if guild_suspended:
        return _decision(rule, action, "denied_ceiling", "kill_switch_guild", dry_run, None)
    # FLOW-P3 3C per-feature kill-switch (design §6): independent of
    # the global/guild switches, default off.
    if kind == "invoke_command" and invoke_feature_off:
        return _decision(rule, action, "denied_ceiling", "invoke_feature_off", dry_run, None)
    # Depth cap (§4.2 Layer 3). An invoke is one hop: depth is the
    # trace depth unchanged (design §3.7), so the same cap binds.
    # RT3-11: negative depth is a tampered/caller-bug seam and
    # fails closed like an over-cap one.
    if depth < 0 or depth > DEPTH_CAP:
        return _decision(rule, action, "denied_depth", "depth_exceeded", dry_run, None)
    # Daily guild cap: caller supplies today's execution count.
    if _coerce_int(daily_count, 0) >= DAILY_GUILD_CAP:
        return _decision(rule, action, "denied_rate", "daily_guild_cap", dry_run, None)
    # Target-side guard: never act on the guild owner via flows (§4.1.3).
    ctx = ctx_for(rule, action, event) or {}
    # Dangling references fail soft before the ceiling (R14): deleted
    # role/channel, departed member, unavailable guild. The denial is
    # audited and counted by the caller; suspension after repeated
    # dangling denials is the caller's breaker job, not this decision.
    dangling = target_denial(action, ctx)
    if dangling:
        return _decision(rule, action, "denied_target", dangling, dry_run, None)
    if guild_owner_target_denied(action, ctx):
        # FLOW-P3 3C: the guild-owner target guard binds writes; a
        # read-only adapter may describe the guild owner exactly like
        # the manual command may (design §3.4.3 target-side rules).
        # persona-p4 S09: GUILD_OWNER_EXEMPT_ACTIONS (add_reaction /
        # send_message / send_embed) never mutate the target member,
        # so they are exempt via the same helper the cog recheck uses.
        return _decision(rule, action, "denied_target", "target_guild_owner", dry_run, None)
    # Self-target guard (Phase 2): a punitive/naming flow may never aim
    # at the rule owner themselves (equal hierarchy would also deny
    # non-guild-owners in the ceiling layer; guild-owner authors are
    # denied here explicitly so the self-punish vector stays closed).
    if kind in ("timeout_member", "untimeout_member", "set_nickname") \
            and ctx.get("target_member_id") is not None \
            and str(ctx.get("target_member_id")) == str(rule.get("created_by") or "") \
            and str(rule.get("created_by") or ""):
        return _decision(rule, action, "denied_target", "target_rule_owner", dry_run, None)
    # Bot-initiated voice leave never triggers a timeout (catalog §5).
    if kind == "timeout_member" and event.get("bot_initiated"):
        return _decision(rule, action, "denied_target", "bot_initiated_leave", dry_run, None)
    # Duration cap re-checked at fire time (a tampered row must not be
    # able to widen the <=60 min bound the validator enforced).
    if kind == "timeout_member":
        minutes = _coerce_int(action.get("minutes"), 0)
        if minutes < 1 or minutes > TIMEOUT_MAX_MINUTES:
            return _decision(rule, action, "denied_target", "bad_action_params", dry_run, None)
    if kind in PUNITIVE_ACTIONS or kind == "invoke_command":
        # L-1: direct assignment — a pre-set ctx value must never beat
        # the dispatcher's authoritative panic state. (Invoke entries
        # decide in the ceiling layer whether panic blocks them.)
        ctx["panic_locked"] = panic_locked
    # FLOW-P3 3C: argv re-validated at fire time (design §3.3) — a
    # tampered row must not widen the invocation past save-time bounds.
    if kind == "invoke_command":
        _args, _reason = validate_invoke_args(
            action.get("flow_command_key"), action.get("flow_args"))
        if _args is None:
            return _decision(rule, action, "denied_target", _reason, dry_run, None)
    # Permission ceiling (§4.1): bot ∩ owner ∩ snapshot at fire time.
    denial = ceiling_denial(rule, action, ctx)
    if denial:
        suspend = denial in ("ceiling_owner_lost", "ceiling_owner_perm_lost",
                             "ceiling_role_elevated", "invoke_owner_lost")
        return _decision(rule, action, "denied_ceiling", denial, dry_run, None,
                         suspend=suspend)
    # FLOW-P3 3C gate 4 (cooldowns): owner-scoped command cooldown,
    # spent only after every other gate passes, peeked on dry-run.
    if kind == "invoke_command":
        _entry = invoke_registry_entry(action.get("flow_command_key")) or {}
        _allowed, _cd_reason = limiter.invoke_cooldown(
            guild_id=event.get("guild_id"), owner_id=rule.get("created_by"),
            flow_command_key=action.get("flow_command_key"),
            cooldown_seconds=_entry.get("cooldown_seconds", 0),
            consume=not dry_run)
        if not _allowed:
            return _decision(rule, action, "denied_rate", _cd_reason, dry_run, None)
    # Rate limits (§4.3) were spent once per rule by the dispatcher;
    # dry-run peeks never reach execution here.
    # Render the send_message preview with the same sanitiser as live
    # sends, so what dry-run shows is what would send (§4.5/§4.6).
    rendered = None
    embed_payload = None
    if kind in ("send_message", "send_embed"):
        values = dict(event.get("values") or {})
        # Role-mention allowlist: {role} may only render a role this
        # rule itself configures (grant_role/revoke_role action). An
        # event/payload-supplied role id or name is never rendered —
        # payload data cannot widen the mention surface beyond the
        # admin's own rule configuration.
        configured_role = ""
        for sibling in rule.get("actions") or ():
            if sibling.get("kind") in ("grant_role", "revoke_role") \
                    and sibling.get("role_id"):
                configured_role = str(sibling["role_id"])
                break
        if configured_role:
            values["role_id"] = configured_role
            values.pop("role_name", None)
        else:
            values.pop("role_id", None)
            values.pop("role_name", None)
        if kind == "send_message":
            rendered = render_template(action.get("template"), values)
            if rendered_too_long(rendered):
                return _decision(rule, action, "denied_target", "rendered_too_long",
                                 dry_run, None)
        else:
            # FLOW6 send_embed: render every field through the same
            # sanitiser (clipped to Discord caps); a tampered colour
            # denies like bad argv does for invoke. The combined
            # ``rendered`` preview feeds audit hash/len + dry-run
            # preview lines only (content is never stored).
            if action.get("color") is not None \
                    and parse_embed_color(action.get("color")) is None:
                return _decision(rule, action, "denied_target", "bad_color",
                                 dry_run, None)
            embed_payload = render_embed(action, values)
            if not (embed_payload["title"] or embed_payload["description"]
                    or embed_payload["footer"]):
                return _decision(rule, action, "denied_target", "bad_action_params",
                                 dry_run, None)
            rendered = "\n".join(
                part for part in (embed_payload["title"],
                                  embed_payload["description"],
                                  embed_payload["footer"]) if part)[:EMBED_DESCRIPTION_MAX_CHARS]
    if kind == "set_nickname":
        values = dict(event.get("values") or {})
        rendered = sanitise_nickname(render_template(action.get("template"), values))
        if not rendered:
            return _decision(rule, action, "denied_target", "bad_rendered_nickname",
                             dry_run, None)
        if len(rendered) > NICKNAME_MAX_CHARS:
            return _decision(rule, action, "denied_target", "rendered_too_long",
                             dry_run, None)
    if kind == "add_reaction":
        # The reaction lands on the triggering message: the event must
        # carry a concrete message reference (payload) or the caller
        # must have resolved the message object into the context.
        if not _is_snowflake(event.get("message_id")) \
                and not ctx.get("message_present"):
            return _decision(rule, action, "denied_target", "missing_message_ref",
                             dry_run, None)
        if not _valid_emoji(action.get("emoji") or ""):
            return _decision(rule, action, "denied_target", "bad_action_params",
                             dry_run, None)
    if kind in ("grant_xp", "grant_coins"):
        outcome, reason = _reward_cap_denial(action, ctx)
        if reason:
            return _decision(rule, action, outcome, reason, dry_run, None)
        if ctx.get("reward_already_paid"):
            return _decision(rule, action, "denied_target", "already_paid",
                             dry_run, None)
    decision = _decision(rule, action, "dry_run" if dry_run else "executed", "ok",
                         dry_run, rendered)
    if embed_payload is not None:
        # Executor-only payload (already sanitised + clipped); audit
        # rows hash ``rendered`` and never store this dict/content.
        decision["embed"] = embed_payload
    return decision


def _reward_cap_denial(action, ctx):
    """Per-fire + daily/weekly reward caps (Phase 2). Returns
    ``(outcome, reason)`` or ``(None, None)`` when the grant fits.

    ``ctx`` carries ledger totals prefetched by the cog
    (``reward_daily_total`` / ``reward_weekly_total`` per target and,
    for coins, ``reward_guild_daily_total``). A missing total fails
    closed: an uncapped grant is never the fallback.
    """
    kind = action.get("kind")
    amount = _coerce_int(action.get("amount"), 0)
    if kind == "grant_xp":
        if amount < 1 or amount > XP_MAX_PER_FIRE:
            return "denied_target", "bad_action_params"
        caps = (
            ("reward_daily_total", XP_DAILY_CAP_PER_USER, "reward_cap_daily"),
            ("reward_weekly_total", XP_WEEKLY_CAP_PER_USER, "reward_cap_weekly"),
        )
    else:
        if amount < 1 or amount > COINS_MAX_PER_FIRE:
            return "denied_target", "bad_action_params"
        caps = (
            ("reward_daily_total", COINS_DAILY_CAP_PER_USER, "reward_cap_daily"),
            ("reward_weekly_total", COINS_WEEKLY_CAP_PER_USER, "reward_cap_weekly"),
            ("reward_guild_daily_total", COINS_DAILY_CAP_GUILD, "reward_cap_guild_daily"),
        )
    for key, cap, reason in caps:
        total = ctx.get(key)
        if total is None:
            return "denied_target", "reward_cap_unknown"
        if _coerce_int(total, 0) + amount > cap:
            return "denied_rate", reason
    return None, None


class BreakerTracker:
    """Denial/error storm breakers (§4.3). ``suspend`` is advisory:
    the caller persists the state change and writes the audit row."""

    def __init__(self, clock=None):
        self._clock = clock or time.time
        self._denials = {}
        self._error_streaks = {}
        self._target_streaks = {}

    def record_denial(self, rule_id, now=None) -> bool:
        now = float(self._clock() if now is None else now)
        stamps = self._denials.setdefault(str(rule_id), [])
        stamps.append(now)
        cutoff = now - DENIAL_BREAKER_WINDOW
        self._denials[str(rule_id)] = [s for s in stamps if s >= cutoff]
        return len(self._denials[str(rule_id)]) >= DENIAL_BREAKER_COUNT

    def record_error(self, rule_id, success=False) -> bool:
        key = str(rule_id)
        if success:
            self._error_streaks[key] = 0
            return False
        streak = self._error_streaks.get(key, 0) + 1
        self._error_streaks[key] = streak
        return streak >= ERROR_BREAKER_COUNT

    def record_target_missing(self, rule_id) -> bool:
        """Count one dangling-target denial; True at the suspend streak.

        Consecutive only: a successful execution resets the streak, so
        a transient cache miss costs one denial, not the rule.
        """
        key = str(rule_id)
        streak = self._target_streaks.get(key, 0) + 1
        self._target_streaks[key] = streak
        return streak >= TARGET_MISSING_SUSPEND_COUNT

    def record_target_ok(self, rule_id) -> None:
        """Reset the dangling-target streak after a successful fire."""
        self._target_streaks[str(rule_id)] = 0

    def snapshot(self, rule_id, now=None) -> dict:
        """Persistable breaker state for one rule (restart item 4).

        Denial stamps are pruned to the live window so a restored
        tracker never resurrects expired evidence.
        """
        now = float(self._clock() if now is None else now)
        cutoff = now - DENIAL_BREAKER_WINDOW
        key = str(rule_id)
        stamps = [s for s in self._denials.get(key, ()) if s >= cutoff]
        self._denials[key] = stamps
        return {
            "denial_stamps": list(stamps),
            "error_streak": int(self._error_streaks.get(key, 0)),
            "target_streak": int(self._target_streaks.get(key, 0)),
        }

    def restore(self, rule_id, snapshot, now=None) -> None:
        """Reload breaker state persisted before a restart."""
        if not isinstance(snapshot, dict):
            return
        now = float(self._clock() if now is None else now)
        cutoff = now - DENIAL_BREAKER_WINDOW
        key = str(rule_id)
        stamps = []
        for stamp in snapshot.get("denial_stamps") or ():
            try:
                value = float(stamp)
            except (TypeError, ValueError):
                continue
            # RT3-12: drop future stamps (clock skew / tampered row);
            # keeping them trips the breaker on the next denial and
            # persists forever. Past-window stamps expire as before.
            if cutoff <= value <= now:
                stamps.append(value)
        self._denials[key] = stamps
        self._error_streaks[key] = _coerce_int(snapshot.get("error_streak"), 0)
        self._target_streaks[key] = _coerce_int(snapshot.get("target_streak"), 0)

    def reset(self):
        self._denials.clear()
        self._error_streaks.clear()
        self._target_streaks.clear()


# ---------------------------------------------------------------------------
# Owner-visible observability (FLOW-NIGHT-4): counters derived from the
# append-only audit table, plus the notice rate limiter. No counter table
# is kept: ``flow_executions`` already records every decision with its
# outcome/reason, so per-rule counters are a GROUP BY over that table.
# Duplicating them into a second table would create a drift surface for
# no query the audit table cannot already answer.
# ---------------------------------------------------------------------------

# Outcomes that count as a denial of a rule fire. ``breaker_trip`` rows
# are a denial that also suspended the rule (their reason_code keeps the
# original denial reason), so they count under denials_by_reason too.
DENIAL_OUTCOMES = frozenset({
    "denied_rate", "denied_ceiling", "denied_loop", "denied_depth",
    "denied_target",
})
# Kill-switch denial reasons (RES-1 §4.8 layers 1-2) and breaker-trip
# suspension reasons (§4.3). These are the two notice-worthy signals.
KILL_SWITCH_REASONS = frozenset({"kill_switch_global", "kill_switch_guild"})
BREAKER_SUSPEND_REASONS = frozenset({"breaker_denials", "breaker_discord_errors"})
# One notice per (guild, kind, rule/reason) key inside this window;
# repeat trips inside it are coalesced, not re-posted (the audit row
# still records every decision).
NOTICE_WINDOW_SECONDS = 600
DEFAULT_RECENT_LIMIT = 10
MAX_RECENT_LIMIT = 25


def clamp_recent_limit(value, default=DEFAULT_RECENT_LIMIT) -> int:
    """Clamp a user-supplied recent-executions limit to 1..MAX."""
    number = _coerce_int(value, 0)
    if number <= 0:
        number = _coerce_int(default, DEFAULT_RECENT_LIMIT) or DEFAULT_RECENT_LIMIT
    return max(1, min(MAX_RECENT_LIMIT, number))


def empty_counters() -> dict:
    return {
        "fires": 0, "dry_runs": 0, "denials": 0, "denials_by_reason": {},
        "breaker_trips": 0, "discord_errors": 0, "suppressed": 0,
        "queue_full": 0, "other": 0, "last_fire_at": None, "last_activity_at": None,
    }


def _row_field(row, *names):
    for name in names:
        try:
            value = row.get(name) if isinstance(row, dict) else row[name]
        except Exception:
            continue
        if value is not None:
            return value
    return None


def summarize_execution_rows(rows) -> dict:
    """Derive per-rule counters from audit rows.

    Accepts raw rows (one per execution: ``rule_id``, ``outcome``,
    ``reason_code``, ``created_at``/``ts``) and SQL-grouped rows
    (``n`` + ``last_at`` from ``GROUP BY rule_id, outcome, reason_code``)
    alike, so the DB can aggregate in SQL while the classification
    rules live in one tested place. Definitions: ``fires`` counts live
    ``executed`` rows only (dry-runs are separate); a ``breaker_trip``
    row is a denial under its original reason_code plus one trip.
    ``last_fire_at`` is the newest executed timestamp; string or
    numeric timestamps compare lexicographically/numerically as-is.
    """
    counters = {}
    for row in rows or ():
        rule_id = str(_row_field(row, "rule_id", "id") or "")
        if not rule_id:
            continue
        entry = counters.setdefault(rule_id, empty_counters())
        outcome = str(_row_field(row, "outcome") or "")
        reason = str(_row_field(row, "reason_code", "reason") or "")
        stamp = _row_field(row, "created_at", "ts", "last_at")
        count = _coerce_int(_row_field(row, "n", "count"), 1)
        if count <= 0:
            count = 1 if _row_field(row, "n", "count") is None else 0
        if outcome == "executed":
            entry["fires"] += count
            if count and (entry["last_fire_at"] is None or str(stamp or "") > str(entry["last_fire_at"])):
                entry["last_fire_at"] = stamp
        elif outcome == "dry_run":
            entry["dry_runs"] += count
        elif outcome in DENIAL_OUTCOMES:
            entry["denials"] += count
            if reason:
                entry["denials_by_reason"][reason] = entry["denials_by_reason"].get(reason, 0) + count
        elif outcome == "breaker_trip":
            entry["breaker_trips"] += count
            entry["denials"] += count
            if reason:
                entry["denials_by_reason"][reason] = entry["denials_by_reason"].get(reason, 0) + count
        elif outcome == "discord_error":
            entry["discord_errors"] += count
        elif outcome == "suppressed_bot_origin":
            entry["suppressed"] += count
        elif outcome == "queue_full":
            entry["queue_full"] += count
        else:
            entry["other"] += count
        if stamp is not None and (entry["last_activity_at"] is None
                                  or str(stamp) > str(entry["last_activity_at"])):
            entry["last_activity_at"] = stamp
    return counters


class NoticeRateLimiter:
    """Fixed-window coalescer for breaker/kill-switch notices.

    ``allow(key)`` returns True once per window per key; repeats inside
    the window return False so a denial flood (voice flapping, a
    kill-switch denying every fire) produces one notice, not a storm.
    Keys are caller-built tuples, e.g. ``(guild_id, "breaker", rule_id)``
    or ``(guild_id, "kill_switch", reason)``.
    """

    def __init__(self, clock=None, window=NOTICE_WINDOW_SECONDS):
        self._clock = clock or time.time
        self._window = float(window)
        self._seen = {}

    def allow(self, key, now=None) -> bool:
        moment = float(self._clock() if now is None else now)
        last = self._seen.get(key)
        if last is not None and moment - float(last) < self._window:
            return False
        self._seen[key] = moment
        # Opportunistic prune so a long-lived process does not grow the
        # key set without bound under many guilds/rules.
        if len(self._seen) > 4096:
            cutoff = moment - self._window
            self._seen = {k: v for k, v in self._seen.items() if v >= cutoff}
        return True

    def reset(self):
        self._seen.clear()


# ---------------------------------------------------------------------------
# Enablement lifecycle (§4.5). Pure decisions over plain rule dicts:
# a rule is {id, name, event_type, conditions, actions, state,
# created_by, owner_role_ids_snapshot, dry_runs, version}.
# ---------------------------------------------------------------------------

def rule_tier(rule) -> str:
    # FLOW11: invoke_command tiers per registry key via action_tier
    # (slowmode L1 per D6; rep_count L2 kind default).
    tiers = [action_tier(a) for a in (rule.get("actions") or ())]
    # RT3-04: an unknown kind must never fall through to "L0" — it
    # tiers as L3 (above every enable gate) so a bogus-kind rule
    # cannot ride the L0 bypass. Empty action lists keep legacy L0.
    for tier in ("L3", "L2", "L1", "L0"):
        if tier in tiers:
            return tier
    return "L0"


def can_enable(rule, *, dry_runs_for_version, enabler_id=None,
               approval=None, allow_l0_bypass=False) -> tuple:
    """Return ``(allowed, reason)`` for enabling ``rule``.

    L1/L2 rules require at least one dry-run against the current
    content hash — no bypass in Phase 1 (§4.5). L0 needs a dry-run or
    an explicit audited bypass by the enabler (``allow_l0_bypass``,
    a caller argument — never a flag inside the tamperable rule
    dict, RT3-04). Unknown action kinds (tier L3) never enable.

    M-12: L2 rules additionally require a valid second-admin
    approval (``enabler_id`` + hash-bound ``approval``; see
    ``l2_approval_denial``). Callers must always pass both on the bot
    and web enable paths, so a single admin (the author) cannot
    enable an L2 rule alone. L0/L1 are unaffected.
    """
    if rule.get("state") not in ("testing", "suspended", "enabled"):
        return False, "not_tested"
    tier = rule_tier(rule)
    if tier == "L3":
        return False, "unknown_action_kind"
    if _coerce_int(dry_runs_for_version, 0) < 1 \
            and not (tier == "L0" and allow_l0_bypass):
        return False, "dry_run_required"
    denial = l2_approval_denial(rule, enabler_id=enabler_id, approval=approval)
    if denial:
        return False, denial
    return True, "ok"


def edited_rule_state(old_rule, new_version) -> str:
    """Any edit to an enabled rule returns it to testing (§4.5):
    edits never silently inherit a live state."""
    if old_rule.get("state") == "enabled" and old_rule.get("version") != new_version:
        return "testing"
    return str(old_rule.get("state") or "draft")
