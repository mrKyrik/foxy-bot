// Phase-3 flow catalog definitions for the dashboard graph editor.
//
// These mirror the backend vocabularies in core/flows.py as extended by
// the Phase-3 slices (FLOW-P3A content triggers, 3C invoke_command):
//   EVENTS           += message_created
//   CONDITION_KINDS  += content_exact / content_prefix / content_contains
//                       / content_word   (param: literal, 1..128 chars,
//                       no leading/trailing whitespace, no controls;
//                       valid only on a message_created trigger)
//   ACTIONS          += invoke_command   (tier L2; params
//                       flow_command_key + flow_args, where the v1
//                       registry holds exactly one key: rep_count,
//                       with structured argv target_member_ref=actor /
//                       target_channel_ref=event)
// The live catalog endpoint stays the authority at runtime: kinds the
// backend does not advertise yet (invoke_command on a pre-Phase-3
// backend) are rendered disabled-with-reason instead of being offered
// as creatable nodes the API would reject with bad_action_kind.
// Kept as a pure module (no JSX/React) so node tests can pin it.

// Param keys per kind, mirroring core.flows.GRAPH_PARAM_KEYS (Phase-3).
// An unknown key must never be invented here, and params the inspector
// does not render are preserved untouched by cleanParams below.
export const PARAM_KEYS = {
  level_at_least: ['level'],
  channel_is: ['channel_id'],
  actor_has_role: ['role_id'],
  actor_lacks_role: ['role_id'],
  content_exact: ['literal'],
  content_prefix: ['literal'],
  content_contains: ['literal'],
  content_word: ['literal'],
  send_message: ['template', 'channel_id'],
  send_embed: ['title', 'template', 'color', 'footer', 'channel_id'],
  grant_role: ['role_id'],
  revoke_role: ['role_id'],
  timeout_member: ['minutes'],
  untimeout_member: [],
  set_nickname: ['template'],
  add_reaction: ['emoji', 'channel_id'],
  grant_xp: ['amount'],
  grant_coins: ['amount'],
  invoke_command: ['flow_command_key', 'flow_args'],
};

export const PHASE3_EVENTS = ['message_created'];
export const CONTENT_CONDITION_KINDS = [
  'content_exact', 'content_prefix', 'content_contains', 'content_word',
];
// Backend CONTENT_LITERAL_MAX_CHARS (core/flows.py, Phase-3A). The
// catalog endpoint does not expose it yet, so the editor mirrors the
// constant and prefers catalog.limits.content_literal_max_chars when
// a future backend sends one.
export const CONTENT_LITERAL_MAX_CHARS = 128;

export const INVOKE_COMMAND_KIND = 'invoke_command';
export const INVOKE_TIER = 'L2'; // core.flows.ACTION_TIERS["invoke_command"]

// Registry v1 (core.flows.INVOKE_REGISTRY, slice 3C): rep_count only.
// Every other designed key stays disabled-with-reason in the picker
// until the backend registry actually registers it.
export const INVOKE_REGISTRY_V1 = [
  { key: 'rep_count', enabled: true },
  { key: 'avatar', enabled: false },
  { key: 'userinfo', enabled: false },
  { key: 'rank', enabled: false },
  { key: 'slowmode', enabled: false },
];

// Closed argv schema for rep_count (INVOKE_REGISTRY["rep_count"]
// ["arg_schema"]): ref enums or ASCII snowflakes only, defaults fill
// missing keys server-side; the editor stores the explicit form.
export const INVOKE_ARG_SCHEMAS = {
  rep_count: {
    target_member_ref: { enum: ['actor'], default: 'actor' },
    target_channel_ref: { enum: ['event'], default: 'event' },
  },
};

export const invokeArgDefaults = (flowCommandKey) => {
  const schema = INVOKE_ARG_SCHEMAS[flowCommandKey] || {};
  const out = {};
  for (const [k, spec] of Object.entries(schema)) out[k] = spec.default;
  return out;
};

export const defaultParams = (kind) => {
  switch (kind) {
    case 'level_at_least': return { level: 15 };
    case 'timeout_member': return { minutes: 10 };
    case 'grant_xp': case 'grant_coins': return { amount: 10 };
    case 'send_message': case 'set_nickname': return { template: '' };
    case 'send_embed': return { template: '' };
    case 'add_reaction': return { emoji: '' };
    case 'actor_has_role': case 'actor_lacks_role':
    case 'grant_role': case 'revoke_role': return { role_id: '' };
    case 'channel_is': return { channel_id: '' };
    case 'content_exact': case 'content_prefix':
    case 'content_contains': case 'content_word': return { literal: '' };
    case 'invoke_command': return {
      flow_command_key: 'rep_count',
      flow_args: invokeArgDefaults('rep_count'),
    };
    default: return {};
  }
};

// Payload hygiene only (never widening): drop empty channel_id (the
// "event channel" default) so the API's allowlist sees rule-shaped
// params; coerce numeric params; and normalise invoke_command's
// structured argv to the closed schema (defaults filled, unknown
// argv keys dropped rather than invented). Everything else is sent
// as-is for the server to judge.
export const cleanParams = (params) => {
  const out = {};
  for (const [k, v] of Object.entries(params || {})) {
    if (v === undefined) continue;
    if (k === 'channel_id' && (v === '' || v === null)) continue;
    if ((k === 'level' || k === 'minutes' || k === 'amount') && v !== '') {
      const n = parseInt(v, 10);
      out[k] = Number.isNaN(n) ? v : n;
      continue;
    }
    out[k] = v;
  }
  if (out.flow_command_key !== undefined || out.flow_args !== undefined) {
    const key = out.flow_command_key || 'rep_count';
    out.flow_command_key = key;
    const schema = INVOKE_ARG_SCHEMAS[key] || {};
    const rawArgs = (out.flow_args && typeof out.flow_args === 'object'
      && !Array.isArray(out.flow_args)) ? out.flow_args : {};
    const args = {};
    for (const [argKey, spec] of Object.entries(schema)) {
      const value = rawArgs[argKey];
      args[argKey] = (typeof value === 'string' && value !== '') ? value : spec.default;
    }
    out.flow_args = args;
  }
  return out;
};

// True when the live catalog advertises invoke_command. On a backend
// that has not landed Phase-3 yet the palette entry is disabled with
// reason (the API would reject the kind as bad_action_kind).
export const catalogAdvertisesInvoke = (catalog) =>
  (catalog?.actions || []).some((a) => a.kind === INVOKE_COMMAND_KIND);
