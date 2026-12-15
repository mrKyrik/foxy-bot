// Phase-3 flow catalog definitions for the dashboard graph editor.
//
// These mirror the backend vocabularies in core/flows.py as extended by
// the Phase-3 slices (FLOW-P3A content triggers, 3C invoke_command):
//   EVENTS           += message_created
//   CONDITION_KINDS  += content_exact / content_prefix / content_contains
//                       / content_word   (param: literal, 1..128 chars,
//                       no leading/trailing whitespace, no controls;
//                       valid only on a message_created trigger)
//   ACTIONS          += invoke_command   (params flow_command_key +
//                       flow_args; the registry tiers per key:
//                       rep_count L2 read-only with structured argv
//                       target_member_ref=actor /
//                       target_channel_ref=event, and slowmode L1 with
//                       a required bounded-int `seconds` argv (0..3600)
//                       plus target_channel_ref=event)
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
  // Canonicalisation alias (core BURST_CONDITION_KINDS): recognised so
  // legacy stored leaves keep their params, never creatable (palette
  // dedupes to msg_burst only).
  message_velocity_at_least: ['count', 'window_seconds'],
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
export const INVOKE_TIER = 'L2'; // core.flows.ACTION_TIERS["invoke_command"] (kind default; rep_count)
export const SLOWMODE_MAX_SECONDS = 3600; // core.flows.SLOWMODE_MAX_SECONDS

// Invoke registry (core.flows.INVOKE_REGISTRY): rep_count (L2,
// read-only) and slowmode (L1, mutating) are registered; every other
// designed key stays disabled-with-reason in the picker until the
// backend registry actually registers it. A live catalog's
// invoke_registry overrides tier/enabled per key (see
// invokeRegistryEntries / invokeTierOf).
export const INVOKE_REGISTRY_V1 = [
  { key: 'rep_count', enabled: true, tier: 'L2' },
  { key: 'slowmode', enabled: true, tier: 'L1' },
  { key: 'avatar', enabled: false },
  { key: 'userinfo', enabled: false },
  { key: 'rank', enabled: false },
];
export const INVOKE_REGISTRY = INVOKE_REGISTRY_V1;

// Closed argv schemas (INVOKE_REGISTRY[key]["arg_schema"]): ref enums
// or ASCII snowflakes, plus slowmode's required bounded-int seconds;
// defaults fill missing ref keys, a required int is never invented.
export const INVOKE_ARG_SCHEMAS = {
  rep_count: {
    target_member_ref: { enum: ['actor'], default: 'actor' },
    target_channel_ref: { enum: ['event'], default: 'event' },
  },
  slowmode: {
    seconds: { type: 'int', min: 0, max: SLOWMODE_MAX_SECONDS, required: true },
    target_channel_ref: { enum: ['event'], default: 'event' },
  },
};

// Effective argv schema for a key: the live catalog's declared schema
// wins (it is the backend authority and may declare args the local
// mirror lacks); otherwise the local closed schema. Null when the key
// is not declared anywhere — callers must then pass argv through
// untouched instead of stripping it.
export const effectiveInvokeArgSchema = (flowCommandKey, catalog) => {
  const advertised = catalog?.invoke_registry?.[flowCommandKey]?.arg_schema;
  if (advertised && typeof advertised === 'object' && !Array.isArray(advertised)) {
    const out = {};
    for (const [k, spec] of Object.entries(advertised)) {
      out[k] = spec?.type === 'int'
        ? { type: 'int', min: spec.min, max: spec.max, required: !!spec.required, default: spec.default }
        : { enum: [...(spec?.enum || [])], default: spec?.default };
    }
    return out;
  }
  return INVOKE_ARG_SCHEMAS[flowCommandKey] || null;
};

// Picker entries: local registry merged with the live catalog's
// invoke_registry (catalog keys are enabled by definition; its tier
// wins). Disabled local keys stay disabled-with-reason.
export const invokeRegistryEntries = (catalog) => {
  const advertised = catalog?.invoke_registry || {};
  const merged = INVOKE_REGISTRY_V1.map((e) => {
    const live = advertised[e.key];
    return live
      ? { ...e, enabled: true, tier: live.tier || e.tier }
      : { ...e };
  });
  for (const [key, live] of Object.entries(advertised)) {
    if (!merged.some((e) => e.key === key)) {
      merged.push({ key, enabled: true, tier: live?.tier || '' });
    }
  }
  return merged;
};

// Per-key invoke tier (backend tiers invoke_command per registry key:
// slowmode L1, rep_count L2 — never the L2 kind default for slowmode).
export const invokeTierOf = (flowCommandKey, catalog) => {
  const live = catalog?.invoke_registry?.[flowCommandKey]?.tier;
  if (live) return live;
  return INVOKE_REGISTRY_V1.find((e) => e.key === flowCommandKey)?.tier
    || (flowCommandKey === 'rep_count' ? INVOKE_TIER : '');
};

export const invokeArgDefaults = (flowCommandKey, catalog) => {
  const schema = effectiveInvokeArgSchema(flowCommandKey, catalog) || {};
  const out = {};
  for (const [k, spec] of Object.entries(schema)) {
    if (spec.default !== undefined && spec.default !== null) out[k] = spec.default;
  }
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
    case 'msg_burst':
    case 'message_velocity_at_least': return { count: 20, window_seconds: 180 };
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
// structured argv against its effective schema (catalog-declared when
// a catalog is passed, else the local closed schema): enum defaults
// fill missing refs, bounded ints coerce to numbers and a missing
// required int stays missing (the server judges it), unknown argv
// keys for a declared key are dropped — but for a key declared
// nowhere the argv passes through untouched (numeric args coerced)
// instead of being stripped. Everything else is sent as-is.
export const cleanParams = (params, kind, catalog) => {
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
    const rawArgs = (out.flow_args && typeof out.flow_args === 'object'
      && !Array.isArray(out.flow_args)) ? out.flow_args : {};
    const schema = effectiveInvokeArgSchema(key, catalog);
    if (!schema) {
      const passthrough = {};
      for (const [argKey, v] of Object.entries(rawArgs)) {
        if (v === undefined) continue;
        if (NUMERIC_PARAM_KEYS.has(argKey) && v !== '') {
          const n = parseInt(v, 10);
          passthrough[argKey] = Number.isNaN(n) ? v : n;
        } else {
          passthrough[argKey] = v;
        }
      }
      out.flow_args = passthrough;
    } else {
      const args = {};
      for (const [argKey, spec] of Object.entries(schema)) {
        const value = rawArgs[argKey];
        if (spec.type === 'int') {
          if (value === undefined || value === null || value === '') {
            if (spec.default !== undefined && spec.default !== null) args[argKey] = spec.default;
            continue; // required int missing: never invented
          }
          if (typeof value === 'number' && Number.isInteger(value)) args[argKey] = value;
          else if (typeof value === 'string' && /^-?\d+$/.test(value.trim())) args[argKey] = parseInt(value, 10);
          else args[argKey] = value;
          continue;
        }
        args[argKey] = (typeof value === 'string' && value !== '') ? value : spec.default;
      }
      out.flow_args = args;
    }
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
  'level', 'minutes', 'amount', 'count', 'window_seconds', 'seconds',
]);

// Mirrored backend caps (core.flows): burst 1..100 msgs / 1..600 s,
// voice+stream minutes 1..10080 (7 days), embed fields 256/4096/2048.
// A live catalog's limits win when it sends them (paramRange below);
// the mirrored values keep hints correct over the fallback catalog.
export const BURST_MAX_COUNT = 100;
export const BURST_MAX_WINDOW_SECONDS = 600;
export const VOICE_MINUTES_MAX = 10080;
export const STREAM_MINUTES_MAX = 10080;
export const EMBED_TITLE_MAX_CHARS = 256;
export const EMBED_DESCRIPTION_MAX_CHARS = 4096;
export const EMBED_FOOTER_MAX_CHARS = 2048;

const PARAM_RANGES = {
  msg_burst: { count: [1, BURST_MAX_COUNT], window_seconds: [1, BURST_MAX_WINDOW_SECONDS] },
  message_velocity_at_least: { count: [1, BURST_MAX_COUNT], window_seconds: [1, BURST_MAX_WINDOW_SECONDS] },
  voice_minutes_at_least: { minutes: [1, VOICE_MINUTES_MAX] },
  stream_minutes_at_least: { minutes: [1, STREAM_MINUTES_MAX] },
  timeout_member: { minutes: [1, 60] },
};

export const paramRange = (kind, key, catalog) => {
  const limits = catalog?.limits || {};
  if (kind === 'msg_burst' || kind === 'message_velocity_at_least') {
    if (key === 'count' && limits.burst_max_count) return [1, limits.burst_max_count];
    if (key === 'window_seconds' && limits.burst_max_window_seconds) return [1, limits.burst_max_window_seconds];
  }
  if (kind === 'voice_minutes_at_least' && key === 'minutes' && limits.voice_minutes_max) return [1, limits.voice_minutes_max];
  if (kind === 'stream_minutes_at_least' && key === 'minutes' && limits.stream_minutes_max) return [1, limits.stream_minutes_max];
  if (kind === 'timeout_member' && key === 'minutes' && limits.timeout_max_minutes) return [1, limits.timeout_max_minutes];
  const range = PARAM_RANGES[kind]?.[key];
  return range ? [...range] : undefined;
};

// Closed embed colour palette (design §6.4). A live catalog may narrow
// or replace this list via `embed_colors`; the editor falls back here.
export const EMBED_COLORS = [
  'red', 'yellow', 'green', 'blue', 'purple', 'teal', 'blurple', 'grey',
];

export const BOOL_OPS = ['or', 'not'];

// `any_of` is the legacy group alias core still accepts on read; like
// the burst alias it must never surface as a second creatable entry.
export const CONDITION_KIND_ALIASES = ['message_velocity_at_least', 'any_of'];
export const BURST_CONDITION_KINDS = ['msg_burst', 'message_velocity_at_least'];
export const VOICE_TIME_CONDITION_KINDS = ['voice_minutes_at_least', 'stream_minutes_at_least'];

// Every condition kind the editor knows (canonical spellings only),
// in palette order. Kinds the loaded catalog does not advertise are
// rendered disabled-with-reason, never hidden silently.
export const KNOWN_CONDITION_KINDS = [
  'level_at_least', 'actor_has_role', 'actor_lacks_role', 'channel_is',
  'actor_is',
  'content_exact', 'content_prefix', 'content_contains', 'content_word',
  'msg_burst', 'voice_minutes_at_least', 'stream_minutes_at_least',
];

// Every action kind the editor knows, with mirrored kind tiers
// (core.flows.ACTION_TIERS; invoke_command tiers per key instead).
export const KNOWN_ACTION_KINDS = [
  'send_message', 'send_embed', 'grant_role', 'revoke_role', 'timeout_member',
  'add_reaction', 'set_nickname', 'grant_xp', 'grant_coins',
  'untimeout_member', 'invoke_command',
];
export const KNOWN_ACTION_TIERS = {
  send_message: 'L0', send_embed: 'L1', grant_role: 'L1', revoke_role: 'L1',
  timeout_member: 'L2', add_reaction: 'L1', set_nickname: 'L1',
  grant_xp: 'L1', grant_coins: 'L1', untimeout_member: 'L2',
  invoke_command: 'L2',
};

export const isBoolOpKind = (kind) => BOOL_OPS.includes(kind);

// A node is a boolean group when its kind is an op or its params carry
// one (rule_to_graph emits kind=<op> with params {op, children}).
export const isBoolOpNode = (node) => !!node && (
  isBoolOpKind(node.kind) || isBoolOpKind(node.params?.op)
);

// Kinds the palette/inspector may CREATE from the live catalog: bool
// ops and non-canonical aliases are filtered out unconditionally —
// the editor cannot create or malformed-proof a boolean tree in v1
// (design D4, grouped view only), and the burst alias must not
// duplicate canonical msg_burst (core normalises it on save).
export const creatableConditionKinds = (catalog) => (
  (catalog?.condition_kinds || []).filter(
    (k) => !isBoolOpKind(k) && !CONDITION_KIND_ALIASES.includes(k),
  )
);

// Palette entries for conditions: every known kind (in palette
// order) plus any advertised creatable/fallback-unavailable kinds,
// each flagged disabled when the loaded catalog does not advertise
// it — including over the fallback catalog, where the new kinds are
// listed as unavailable instead of being hidden silently.
export const conditionPaletteEntries = (catalog) => {
  const creatable = creatableConditionKinds(catalog);
  const extra = [
    ...creatable,
    ...(catalog?.condition_kinds_unavailable || []),
  ].filter((k) => !CONDITION_KIND_ALIASES.includes(k) && !isBoolOpKind(k));
  const kinds = [];
  for (const k of [...KNOWN_CONDITION_KINDS, ...extra]) {
    if (!kinds.includes(k)) kinds.push(k);
  }
  return kinds.map((kind) => ({ kind, disabled: !creatable.includes(kind) }));
};

// Palette entries for actions, same disabled-with-reason contract:
// kinds the loaded catalog does not advertise (fallback catalog
// included) stay visible but disabled.
export const actionPaletteEntries = (catalog) => {
  const advertised = new Map(
    (catalog?.actions || []).filter((a) => a?.kind).map((a) => [a.kind, a]),
  );
  const kinds = [];
  for (const k of [
    ...KNOWN_ACTION_KINDS,
    ...[...advertised.keys()],
    ...(catalog?.actions_unavailable || []),
  ]) {
    if (!kinds.includes(k)) kinds.push(k);
  }
  return kinds.map((kind) => {
    const live = advertised.get(kind);
    return {
      kind,
      tier: live?.tier || KNOWN_ACTION_TIERS[kind] || '',
      disabled: !live,
      unavailable: !live,
    };
  });
};

// Flatten a node's condition leaves, descending into bool groups
// (params.children, nested groups included) — the editor-side
// mirror of core's _condition_leaves.
export const collectConditionLeaves = (input) => {
  const out = [];
  const visit = (entry) => {
    if (!entry || typeof entry !== 'object') return;
    const children = entry.params?.children || entry.children;
    if (Array.isArray(children)) {
      children.forEach(visit);
      return;
    }
    if (entry.type === undefined || entry.type === 'condition' || entry.kind) {
      if (entry.type !== 'trigger' && entry.type !== 'action') out.push(entry);
    }
  };
  (Array.isArray(input) ? input : [input]).forEach((item) => {
    if (item?.type === 'condition' || isBoolOpNode(item)) visit(item);
    else if (item && typeof item === 'object' && !('type' in item)) visit(item);
  });
  return out;
};

// Trigger-gating violations over ALL leaves (bool groups included):
// burst/content leaves need message_created, voice/stream leaves
// need voice_leave (core validate_rule rejects otherwise). Computed
// regardless of selection so the warning survives switching nodes.
export const triggerGatingWarnings = (nodes) => {
  const list = Array.isArray(nodes) ? nodes : [];
  const trigger = list.find((n) => n?.type === 'trigger');
  if (!trigger) return [];
  const leaves = collectConditionLeaves(list);
  const kindsOf = (set) => [...new Set(
    leaves.map((l) => l.kind).filter((k) => set.includes(k)),
  )];
  const warnings = [];
  const burstKinds = kindsOf(BURST_CONDITION_KINDS);
  if (burstKinds.length && trigger.kind !== 'message_created') {
    warnings.push({ code: 'burst_requires_message_created', requiredTrigger: 'message_created', kinds: burstKinds });
  }
  const contentKinds = kindsOf(CONTENT_CONDITION_KINDS);
  if (contentKinds.length && trigger.kind !== 'message_created') {
    warnings.push({ code: 'content_requires_message_created', requiredTrigger: 'message_created', kinds: contentKinds });
  }
  const voiceKinds = kindsOf(VOICE_TIME_CONDITION_KINDS);
  if (voiceKinds.length && trigger.kind !== 'voice_leave') {
    warnings.push({ code: 'voice_requires_voice_leave', requiredTrigger: 'voice_leave', kinds: voiceKinds });
  }
  return warnings;
};

// Human-readable leaf parameter values for the read-only bool view:
// `count=20, window_seconds=180` style, `''` when a leaf carries no
// values. Accepts both stored shapes: graph children nested under
// `params`, and rule leaves carrying params inline.
export const leafParamSummary = (child) => {
  if (!child || typeof child !== 'object') return '';
  const children = child.params?.children || child.children;
  if (Array.isArray(children)) {
    return children.map((c) => leafParamSummary(c)).filter(Boolean).join(' · ');
  }
  const source = (child.params && typeof child.params === 'object'
    && !Array.isArray(child.params))
    ? child.params
    : child;
  const skip = new Set(['kind', 'type', 'op', 'children', 'params', 'not', 'id', 'position']);
  const parts = [];
  for (const [k, v] of Object.entries(source)) {
    if (skip.has(k) || v === undefined || v === null || v === '') continue;
    parts.push(`${k}=${Array.isArray(v) ? v.join(',') : v}`);
  }
  return parts.join(', ');
};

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
