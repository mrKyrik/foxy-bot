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
  // Phase-4 conditions (FLOW-PHASE4): person-specific snowflake,
  // message-velocity burst, voice/stream duration minima.
  actor_is: ['actor_id'],
  msg_burst: ['count', 'window_seconds'],
  voice_minutes_at_least: ['minutes'],
  stream_minutes_at_least: ['minutes'],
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
  // Boolean combinator nodes arrive read-only (design D4): their
  // params are recognised so they round-trip untouched, never
  // edited/created by the palette (creatableConditionKinds).
  or: ['op', 'children'],
  not: ['op', 'children'],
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
    case 'send_embed': return { title: '', template: '', color: 'red', footer: '' };
    case 'voice_minutes_at_least':
    case 'stream_minutes_at_least': return { minutes: 30 };
    case 'msg_burst': return { count: 20, window_seconds: 180 };
    case 'actor_is': return { actor_id: '' };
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
export const cleanParams = (params, kind) => {
  const out = {};
  for (const [k, v] of Object.entries(params || {})) {
    if (v === undefined) continue;
    // send_embed description travels as `template` (backend
    // GRAPH_PARAM_KEYS allowlist); migrate any legacy `text` key from
    // drafts saved under the old name, template wins if both present.
    if (k === 'text' && kind === 'send_embed') {
      if ((params || {}).template === undefined) out.template = v;
      continue;
    }
    if (k === 'channel_id' && (v === '' || v === null)) continue;
    if (NUMERIC_PARAM_KEYS.has(k) && v !== '') {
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

// Phase-4 additions (FLOW6 editor-p4 grafted onto the Phase-3
// catalog above; content_*/invoke_command handling preserved).
// Param keys that travel as numbers (cleanParams coerces them).
export const NUMERIC_PARAM_KEYS = new Set([
  'level', 'minutes', 'amount', 'count', 'window_seconds',
]);

// Closed embed colour palette (design §6.4). A live catalog may narrow
// or replace this list via `embed_colors`; the editor falls back here.
export const EMBED_COLORS = [
  'red', 'yellow', 'green', 'blue', 'purple', 'teal', 'blurple', 'grey',
];

export const BOOL_OPS = ['or', 'not'];

export const isBoolOpKind = (kind) => BOOL_OPS.includes(kind);

// A node is a boolean group when its kind is an op or its params carry
// one (rule_to_graph emits kind=<op> with params {op, children}).
export const isBoolOpNode = (node) => !!node && (
  isBoolOpKind(node.kind) || isBoolOpKind(node.params?.op)
);

// Kinds the palette/inspector may CREATE from the live catalog: bool
// ops are filtered out unconditionally — the editor cannot create or
// malformed-proof a boolean tree in v1 (design D4, grouped view only).
export const creatableConditionKinds = (catalog) => (
  (catalog?.condition_kinds || []).filter((k) => !isBoolOpKind(k))
);

export const embedColorsOf = (catalog) => {
  const advertised = (catalog?.embed_colors || []).filter((c) => typeof c === 'string' && c);
  return advertised.length ? advertised : EMBED_COLORS;
};


// Locale keys (flows.graph_editor.*) for the Phase-4 kinds/params. Kinds
// listed here resolve through t(); everything else keeps the editor's
// legacy hardcoded labels, so existing strings stay untouched.
export const CONDITION_LABEL_KEYS = {
  actor_is: 'flows.graph_editor.condition_actor_is',
  msg_burst: 'flows.graph_editor.condition_msg_burst',
  voice_minutes_at_least: 'flows.graph_editor.condition_voice_minutes_at_least',
  stream_minutes_at_least: 'flows.graph_editor.condition_stream_minutes_at_least',
  or: 'flows.graph_editor.bool_or',
  not: 'flows.graph_editor.bool_not',
};
export const ACTION_LABEL_KEYS = {
  send_embed: 'flows.graph_editor.action_send_embed',
};
export const PARAM_LABEL_KEYS = {
  actor_id: 'flows.graph_editor.param_actor_id',
  count: 'flows.graph_editor.param_count',
  window_seconds: 'flows.graph_editor.param_window_seconds',
  title: 'flows.graph_editor.param_title',
  // send_embed's `template` param keeps the description label
  // (flows.graph_editor.param_text); resolved kind-aware in the editor.
  color: 'flows.graph_editor.param_color',
  footer: 'flows.graph_editor.param_footer',
};

// -- Member picker (actor_is) ------------------------------------------
// Source of truth for guild members is the EXISTING dashboard endpoint
// GET /api/discord-members/{guild_id} (web/api/main.py, gated by
// verify_guild_access, read-only): FlowsPage fetches it and PanelAuth's
// SearchableSelect consumes the same payload. It returns a bare array
// [{id, username, avatar}] (max 1000); callers may also hand us the
// already-normalised {id, name} shape or a {members: [...]} wrapper.
// Normalising here keeps every consumer on one shape: the picker never
// renders `undefined` names and never stores anything but the snowflake.
export const MEMBER_PICKER_LIMIT = 50;

export const normalizeMembers = (raw) => {
  const list = Array.isArray(raw) ? raw : (Array.isArray(raw?.members) ? raw.members : []);
  const seen = new Set();
  const out = [];
  for (const m of list) {
    const id = String(m?.id || m?.user_id || m?.member_id || '');
    if (!id || seen.has(id)) continue;
    seen.add(id);
    const name = m?.name || m?.username || m?.global_name || m?.display_name || id;
    out.push({ id, name: String(name) });
  }
  return out;
};

// Case-insensitive substring search by member name (the picker input),
// bounded so a 1000-member guild never dumps its whole roster into the
// inspector. Empty query returns the first `limit` members.
export const filterMembers = (members, query, limit = MEMBER_PICKER_LIMIT) => {
  const q = String(query || '').trim().toLowerCase();
  const list = Array.isArray(members) ? members : [];
  const matched = q ? list.filter((m) => String(m?.name || '').toLowerCase().includes(q)) : list;
  const cap = Number.isFinite(limit) && limit > 0 ? Math.floor(limit) : MEMBER_PICKER_LIMIT;
  return matched.slice(0, cap);
};

// -- Preset drafts (dashboard presets section) -------------------------
// Mirrors core.flows.expand_preset's expansion shapes: a preset fills
// the graph editor as an unsaved draft (trigger -> conditions ->
// actions), with required snowflake params left empty for the user to
// pick in the editor and preset defaults (level 10, burst 20/180,
// voice-vip 300 min, reaction emojis, selam literal) pre-filled.
// Nothing is saved by this builder — dry-run + save stay explicit
// editor actions. Unknown/new registry names degrade to a bare
// trigger draft on their declared event_type.
const PRESET_DRAFT_TEMPLATES = {
  'person-watch': {
    conditions: [['actor_is', { actor_id: '' }]],
    actions: [['send_message', { template: '' }]],
  },
  'person-speak': {
    conditions: [['actor_is', { actor_id: '' }]],
    actions: [['add_reaction', { emoji: '👀' }]],
  },
  'selam-reaction': {
    conditions: [
      ['channel_is', { channel_id: '' }],
      ['content_contains', { literal: 'selam' }],
    ],
    actions: [['add_reaction', { emoji: '👋' }]],
  },
  'level-swap': {
    conditions: [['level_at_least', { level: 10 }]],
    actions: [
      ['revoke_role', { role_id: '' }],
      ['grant_role', { role_id: '' }],
    ],
  },
  'welcome-voice': {
    conditions: [],
    actions: [['send_message', { template: '' }]],
  },
  'burst-alert': {
    conditions: [['msg_burst', { count: 20, window_seconds: 180 }]],
    actions: [['send_embed', {
      title: '', template: '', color: 'red', footer: '', channel_id: '',
    }]],
  },
  'voice-vip': {
    conditions: [['voice_minutes_at_least', { minutes: 300 }]],
    actions: [['grant_role', { role_id: '' }]],
  },
};

export const presetDraftGraph = (preset) => {
  const name = String(preset?.name || '');
  const eventType = String(preset?.event_type || 'level_up');
  const template = PRESET_DRAFT_TEMPLATES[name] || { conditions: [], actions: [] };
  const chain = [
    { type: 'trigger', kind: eventType, params: {} },
    ...template.conditions.map(([kind, params]) => ({ type: 'condition', kind, params })),
    ...template.actions.map(([kind, params]) => ({ type: 'action', kind, params })),
  ];
  const nodes = chain.map((node, i) => ({
    id: i === 0 ? 'trigger' : `${node.type}${i}`,
    ...node,
    position: { x: 20 + i * 260, y: 180 },
  }));
  const edges = nodes.slice(1).map((node, i) => ({ from: nodes[i].id, to: node.id }));
  return {
    name,
    cooldown_seconds: 0,
    graph: { nodes, edges },
  };
};
