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
  // flow22 kinds (manager contract, shared with the backend sibling):
  // message-content attachment/length, hour window, member count and
  // account age. Params mirror the contract exactly; ranges below.
  content_has_attachment: [],
  content_length_at_least: ['min_chars'],
  hour_in_window: ['start_hour', 'end_hour'],
  member_count_at_least: ['min_count'],
  account_age_days_at_least: ['min_days'],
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
  // Boolean combinator nodes: params {op, children} (rule-shaped
  // entries). Editable in the inspector via the bool-edit helpers
  // below; never offered as creatable palette kinds.
  or: ['op', 'children'],
  not: ['op', 'children'],
  // Logic-gate node (shared with the graph editor): kind 'gate' with
  // params {op, children}; op is one of and/or/not (GATE_OPS below).
  // Compiles to the existing backend condition shapes — see the gate
  // conversion section near the bool-edit helpers.
  gate: ['op', 'children'],
};

export const PHASE3_EVENTS = ['message_created'];
export const CONTENT_CONDITION_KINDS = [
  'content_exact', 'content_prefix', 'content_contains', 'content_word',
  // flow22: both only match in message context, so they share the
  // content trigger-gating warning (message_created required).
  'content_has_attachment', 'content_length_at_least',
];
// flow22 contract ranges (manager contract): content length
// 1..2000 chars, hours 0..23 (end exclusive, wrap past midnight
// allowed), member count at least 1, account age at least 0 days.
export const CONTENT_LENGTH_MIN_CHARS = 1;
export const CONTENT_LENGTH_MAX_CHARS = 2000;
export const HOUR_MIN = 0;
export const HOUR_MAX = 23;
export const MEMBER_COUNT_MIN = 1;
export const ACCOUNT_AGE_MIN_DAYS = 0;
// The five flow22 condition kinds, in palette order.
export const FLOW22_CONDITION_KINDS = [
  'content_has_attachment', 'content_length_at_least', 'hour_in_window',
  'member_count_at_least', 'account_age_days_at_least',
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
    case 'content_has_attachment': return {};
    case 'content_length_at_least': return { min_chars: 100 };
    case 'hour_in_window': return { start_hour: 9, end_hour: 17 };
    case 'member_count_at_least': return { min_count: 100 };
    case 'account_age_days_at_least': return { min_days: 30 };
    case 'invoke_command': return {
      flow_command_key: 'rep_count',
      flow_args: invokeArgDefaults('rep_count'),
    };
    case 'gate': return { op: 'and', children: [] };
    default: return {};
  }
};

// First text channel id for a channel_is default. Channels arrive in
// both dashboard shapes: FlowsPage normalises to {id, kind:'text'|'voice'}
// while raw API rows may carry kind/type/channel_type text-ish values.
// Falls back to the first entry with an id when no kind is recorded.
export const firstTextChannelId = (channels) => {
  const list = Array.isArray(channels) ? channels : [];
  const kindOf = (c) => String(c?.kind || c?.type || c?.channel_type || '').toLowerCase();
  const text = list.find((c) => c?.id && (kindOf(c) === 'text' || kindOf(c).includes('text')));
  const any = text || list.find((c) => c?.id && !kindOf(c).includes('voice'));
  return any ? String(any.id) : '';
};

// channel_is must never keep the empty "event channel" default: cleanParams
// drops an empty channel_id and the server then rejects bad_condition.
// Preselect the first text channel instead (less surprising than blocking
// save) whenever a channel_is params object has no concrete channel yet.
export const withChannelIsDefault = (params, kind, channels) => {
  const out = { ...(params || {}) };
  if (kind === 'channel_is' && (out.channel_id === undefined || out.channel_id === null || out.channel_id === '')) {
    const first = firstTextChannelId(channels);
    if (first) out.channel_id = first;
  }
  return out;
};

// Fill every still-empty channel_is node (and bool-group child carrying
// channel_is) with the first text channel. Returns the SAME array when
// nothing changes so callers can skip a re-render/setState round-trip.
export const applyChannelIsDefaultsToNodes = (nodes, channels) => {
  const first = firstTextChannelId(channels);
  if (!first || !Array.isArray(nodes)) return nodes;
  let changed = false;
  const fixParams = (params) => {
    if (!params || params.channel_id) return params;
    changed = true;
    return { ...params, channel_id: first };
  };
  const next = nodes.map((node) => {
    if (node?.kind === 'channel_is' && node.type === 'condition') {
      const params = fixParams(node.params || {});
      return params === (node.params || {}) && params.channel_id === node.params?.channel_id ? node : { ...node, params };
    }
    const children = node?.params?.children;
    if (Array.isArray(children)) {
      const nextChildren = children.map((child) => {
        const target = child?.kind === 'channel_is' ? child : null;
        if (!target) return child;
        const params = target.params && typeof target.params === 'object' ? target.params : target;
        if (params.channel_id) return child;
        changed = true;
        return target.params && typeof target.params === 'object'
          ? { ...child, params: { ...target.params, channel_id: first } }
          : { ...child, channel_id: first };
      });
      if (nextChildren.some((c, i) => c !== children[i])) {
        return { ...node, params: { ...node.params, children: nextChildren } };
      }
    }
    return node;
  });
  return changed ? next : nodes;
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
  // Logic gates: clean children recursively (leaves normalised like
  // standalone conditions, nested gates preserved as gate entries)
  // while the {op, children} gate shape the editor shows is kept.
  // Compilation to backend condition structures happens in
  // gateEntryToConditionEntries / gateEntriesToConditionEntries —
  // the backend validate_graph rejects kind 'gate' outright.
  if (kind === 'gate' && Array.isArray(params?.children)) {
    return {
      op: params.op,
      children: params.children.map((c) => cleanBoolEntry(c, catalog)),
    };
  }
  // Boolean groups: clean children recursively so edited leaves are
  // normalised exactly like standalone condition nodes (numeric
  // coercion, empty channel_id dropped) while the {op, children}
  // rule shape the backend expects is preserved.
  if (isBoolOpKind(kind) && Array.isArray(params?.children)) {
    return {
      op: isBoolOpKind(params.op) ? params.op : kind,
      children: params.children.map((c) => cleanBoolEntry(c, catalog)),
    };
  }
  if (kind === 'any_of' && Array.isArray(params?.any_of)) {
    return { any_of: params.any_of.map((c) => cleanBoolEntry(c, catalog)) };
  }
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
  'min_chars', 'start_hour', 'end_hour', 'min_count', 'min_days',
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
  // flow22 contract ranges; unbounded minima keep max undefined so
  // the inspector renders an "at least {min}" hint, never a fake cap.
  content_length_at_least: { min_chars: [CONTENT_LENGTH_MIN_CHARS, CONTENT_LENGTH_MAX_CHARS] },
  hour_in_window: { start_hour: [HOUR_MIN, HOUR_MAX], end_hour: [HOUR_MIN, HOUR_MAX] },
  member_count_at_least: { min_count: [MEMBER_COUNT_MIN, undefined] },
  account_age_days_at_least: { min_days: [ACCOUNT_AGE_MIN_DAYS, undefined] },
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

// Logic-gate nodes (editor-owned representation, shared contract):
// a condition node/entry with kind 'gate' and params.op one of
// and/or/not; children live at params.children (entry-shaped
// children also accepted: {kind:'gate', op, children}). Gates are a
// purely client-side view — they compile to the backend shapes
// core.flows already validates (BOOL_OPS stays ['or','not'] there):
//   and -> children promoted into the surrounding top-level AND
//          chain (the conditions list itself; no backend AND group)
//   or  -> {op:'or', children:[...]} (any_of alias also accepted)
//   not -> {op:'not', children:[one]}
// See gateEntryToConditionEntries for the exact rules.
export const GATE_KIND = 'gate';
export const GATE_OPS = ['and', 'or', 'not'];

export const isGateEntry = (entry) => !!entry && typeof entry === 'object' && entry.kind === GATE_KIND;

// Op of a gate node/entry in any editor shape (graph node params,
// rule-shaped entry, or nested {kind:'gate', op, children}), or null
// when the entry is not a gate or carries no recognised op.
export const gateOpOf = (entry) => {
  if (!isGateEntry(entry)) return null;
  const op = entry.params?.op || entry.op;
  return GATE_OPS.includes(op) ? op : null;
};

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
  'content_has_attachment', 'content_length_at_least',
  'msg_burst', 'voice_minutes_at_least', 'stream_minutes_at_least',
  'hour_in_window', 'member_count_at_least', 'account_age_days_at_least',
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
    (k) => !isBoolOpKind(k) && k !== GATE_KIND && !CONDITION_KIND_ALIASES.includes(k),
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
  ].filter((k) => !CONDITION_KIND_ALIASES.includes(k) && !isBoolOpKind(k) && k !== GATE_KIND);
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


// -- Boolean group editing (inspector) --------------------------------
// Pure helpers mirroring core.flows _validate_bool_group /
// _graph_clean_bool_entry so an edited group always round-trips
// through validate_graph -> validate_rule unchanged in shape:
//   or  : >= 2 children (backend has no "and" group op; the top-level
//         chain itself is the AND, so "and" is never emitted)
//   not : exactly 1 child
//   total leaves across the whole rule <= 3 (MAX_LEAF_CONDITIONS_PER_RULE)
//   group nesting depth <= 2 (MAX_BOOL_GROUP_DEPTH; outermost group = 1)
// Entries are rule-shaped dicts ({kind, ...params} leaves, {op,
// children} groups) — the shape stored under a group node's
// params.children. Every helper returns a NEW entry (inputs are
// never mutated) or null when the edit would break a backend rule.
export const MAX_BOOL_LEAF_COUNT = 3;
export const MAX_BOOL_GROUP_DEPTH = 2;

export const boolEntryOp = (entry) => {
  if (!entry || typeof entry !== 'object') return null;
  const gateOp = gateOpOf(entry);
  if (gateOp) return gateOp;
  if (isBoolOpKind(entry.op)) return entry.op;
  if (isBoolOpKind(entry.kind)) return entry.kind;
  if (isBoolOpKind(entry.params?.op)) return entry.params.op;
  if (Array.isArray(entry.any_of)) return 'or';
  return null;
};

export const boolEntryChildren = (entry) => {
  if (!entry || typeof entry !== 'object') return [];
  const kids = entry.params?.children || entry.children || entry.any_of;
  return Array.isArray(kids) ? kids : [];
};

export const isBoolEntry = (entry) => boolEntryOp(entry) !== null
  || !!entry?.params?.children || Array.isArray(entry?.children) && !!entry?.op;

export const boolEntryLeafCount = (entry) => {
  if (!entry || typeof entry !== 'object') return 0;
  if (boolEntryOp(entry)) {
    return boolEntryChildren(entry).reduce((acc, c) => acc + boolEntryLeafCount(c), 0);
  }
  if (entry.not === true) return 1;
  // Graph-shaped leaf ({type, kind, params}) or rule leaf ({kind, ...}).
  return 1;
};

export const boolEntryDepth = (entry) => {
  if (!boolEntryOp(entry)) return 0;
  const kids = boolEntryChildren(entry);
  // An AND gate splices into the surrounding chain: it adds no
  // backend group depth (only or/not groups count, MAX_BOOL_GROUP_DEPTH).
  if (gateOpOf(entry) === 'and') {
    return kids.length ? Math.max(0, ...kids.map((c) => boolEntryDepth(c))) : 0;
  }
  if (!kids.length) return 1;
  return 1 + Math.max(0, ...kids.map((c) => boolEntryDepth(c)));
};

// Whole-graph leaf total (standalone condition nodes + group leaves),
// the number the <=3 cap is judged against.
export const totalConditionLeafCount = (nodes) => collectConditionLeaves(nodes).length;

export const makeLeafEntry = (kind) => ({ kind, ...defaultParams(kind) });

export const makeBoolGroupEntry = (op, children) => ({ op, children: [...(children || [])] });

// Legality of switching a group's op: `not` needs exactly 1 child,
// `or` needs >= 2 (backend _validate_bool_group). Same-op is legal.
export const canSwitchBoolOp = (entry, nextOp) => {
  const op = boolEntryOp(entry);
  if (!op || !BOOL_OPS.includes(nextOp)) return false;
  if (nextOp === op) return true;
  const n = boolEntryChildren(entry).length;
  return nextOp === 'not' ? n === 1 : n >= 2;
};

export const switchBoolOp = (entry, nextOp) => {
  if (!canSwitchBoolOp(entry, nextOp)) return null;
  return { op: nextOp, children: [...boolEntryChildren(entry)] };
};

// Add a child entry to an `or` group. `leavesNow` is the whole-rule
// leaf total before the add; the add is refused at the cap, for
// `not` groups, and when the resulting depth would exceed 2.
export const addBoolChild = (entry, child, leavesNow, cap = MAX_BOOL_LEAF_COUNT) => {
  if (boolEntryOp(entry) !== 'or' || !child || typeof child !== 'object') return null;
  if (leavesNow >= cap) return null;
  const next = { op: 'or', children: [...boolEntryChildren(entry), child] };
  if (boolEntryDepth(next) > MAX_BOOL_GROUP_DEPTH) return null;
  if (boolEntryLeafCount(next) > cap) return null;
  return next;
};

// Remove a child by index, keeping the group's minimum arity
// (or >= 2, not >= 1 — so a `not` child can never be removed, and
// the last-but-one `or` child is protected).
export const removeBoolChild = (entry, index) => {
  const op = boolEntryOp(entry);
  if (!op) return null;
  const kids = boolEntryChildren(entry);
  if (!Number.isInteger(index) || index < 0 || index >= kids.length) return null;
  if (op === 'not') return null;
  if (kids.length - 1 < 2) return null;
  return { op, children: kids.filter((_, i) => i !== index) };
};

// Wrap a leaf in NOT, or unwrap a NOT. `depth` is the number of
// groups enclosing the entry (0 for a top-level graph node); wrapping
// is refused when it would push nesting past the depth cap. An `or`
// group cannot be toggled (use remove/unwrap of an enclosing not).
export const toggleNotEntry = (entry, depth = 0) => {
  if (!entry || typeof entry !== 'object') return null;
  const op = boolEntryOp(entry);
  if (op === 'not') {
    const kids = boolEntryChildren(entry);
    return kids.length === 1 ? kids[0] : null;
  }
  if (op) return null;
  if (entry.not === true) {
    const leaf = { ...entry }; delete leaf.not;
    return leaf;
  }
  if (depth + 1 > MAX_BOOL_GROUP_DEPTH) return null;
  return { op: 'not', children: [entry] };
};

export const wrapLeafAsNot = (entry, depth = 0) => {
  if (!entry || boolEntryOp(entry) || entry.not === true) return null;
  if (depth + 1 > MAX_BOOL_GROUP_DEPTH) return null;
  return { op: 'not', children: [entry] };
};

export const unwrapNotEntry = (entry) => {
  if (boolEntryOp(entry) !== 'not') return null;
  const kids = boolEntryChildren(entry);
  return kids.length === 1 ? kids[0] : null;
};

// Mirror of the backend's group checks, as a stable reason code for
// inspector hints. `leavesNow` (whole-rule total) is optional; when
// given, the total-leaf cap is judged against it.
export const validateBoolEntry = (entry, leavesNow = null, cap = MAX_BOOL_LEAF_COUNT, _ctx = null) => {
  // Gate entries validate through the gate walk (gate arities differ:
  // an or gate needs >= 1 child, while a backend or group needs >= 2).
  if (isGateEntry(entry)) return validateGateEntry(entry, leavesNow, cap, _ctx);
  const op = boolEntryOp(entry);
  if (!op) return { ok: false, code: 'bad_op' };
  const kids = boolEntryChildren(entry);
  if (op === 'not' && kids.length !== 1) return { ok: false, code: 'not_child_count' };
  if (op === 'or' && kids.length < 2) return { ok: false, code: 'or_child_count' };
  if (boolEntryDepth(entry) > MAX_BOOL_GROUP_DEPTH) return { ok: false, code: 'too_deep' };
  if (boolEntryLeafCount(entry) > cap) return { ok: false, code: 'too_many_leaves' };
  if (leavesNow !== null && leavesNow > cap) return { ok: false, code: 'too_many_leaves' };
  for (const kid of kids) {
    if (boolEntryOp(kid)) {
      const res = validateBoolEntry(kid, null, cap, { inGroup: true });
      if (!res.ok) return res;
    } else if (isGateEntry(kid)) {
      const res = validateBoolEntry(kid, null, cap, { inGroup: true });
      if (!res.ok) return res;
    }
  }
  return { ok: true, code: 'ok' };
};

// Recursive payload cleaning for one rule-shaped entry (graph save):
// leaves go through cleanParams (numeric coercion, empty channel_id
// dropped), groups keep {op, children}; unknown/legacy shapes pass
// through untouched so stored params are never silently dropped.
export const cleanBoolEntry = (entry, catalog) => {
  if (!entry || typeof entry !== 'object') return entry;
  // Gate entries keep their gate shape under payload cleaning
  // (compilation to backend shapes is a separate, explicit step).
  if (isGateEntry(entry)) {
    return {
      kind: GATE_KIND,
      params: {
        op: gateOpOf(entry) || entry.params?.op || entry.op,
        children: boolEntryChildren(entry).map((c) => cleanBoolEntry(c, catalog)),
      },
    };
  }
  const op = boolEntryOp(entry);
  if (op) {
    const kids = boolEntryChildren(entry);
    return { op, children: kids.map((c) => cleanBoolEntry(c, catalog)) };
  }
  if (entry.kind) {
    // Rule leaves carry params inline; graph-shaped leaves nest them
    // under `params` — accept both, always emit the rule shape.
    const source = (entry.params && typeof entry.params === 'object'
      && !Array.isArray(entry.params))
      ? entry.params
      : Object.fromEntries(Object.entries(entry).filter(
        ([k]) => !['kind', 'type', 'id', 'position', 'params'].includes(k),
      ));
    return { kind: entry.kind, ...cleanParams(source, entry.kind, catalog) };
  }
  return entry;
};

// -- Logic-gate conversion (gate nodes <-> backend conditions) --------
// Representation mapping (editor gate -> backend condition entry),
// mirroring core.flows _validate_condition/_validate_bool_group:
//   gate and[c1..cn] -> [compile(c1), ...] spliced into the
//                        surrounding top-level AND chain (the
//                        conditions list is the only AND the backend
//                        has; {op:'and'} is rejected bad_condition)
//   gate or[c1..cn]  -> {op:'or', children:[compile(ci)]}; a single
//                        child collapses to compile(c1) (the backend
//                        or group requires >= 2 and would reject it)
//   gate not[c1]     -> {op:'not', children:[compile(c1)]}
//   backend or/not groups and any_of / not-leaf aliases compile the
//   same way; leaves clean through cleanBoolEntry.
// An AND gate can only splice where a list is expected (top level,
// or inside another AND gate): inside an or/not group there is no
// backend shape for it, so compilation/validation fails with
// 'gate_and_in_group' instead of dropping or mangling a condition.
// Caps are the backend ones, enforced by tree-walk over the gate
// tree: leaves (incl. through AND splices) <= cap (default 3) and
// or/not group nesting depth <= 2 (AND gates add no depth).
// Load direction is the inverse for or/not groups; a spliced AND
// has no backend marker, so it loads back as its promoted entries
// (semantically identical, and a fixed point from then on).

export const makeGateEntry = (op, children) => ({
  kind: GATE_KIND,
  params: { op, children: [...(children || [])] },
});

// One recursive walk behind both validation and compilation so the
// two can never disagree. Returns {code} on failure or
// {entries, leaves} where entries is the compiled condition list
// for this subtree (length 1 inside a group, any length at a
// splice point). ctx: {depth (enclosing backend groups),
// splice (a list is expected here), catalog}.
const walkGateEntry = (entry, ctx) => {
  if (!entry || typeof entry !== 'object' || Array.isArray(entry)) {
    return { code: 'dangling_child' };
  }
  const gateOp = gateOpOf(entry);
  if (isGateEntry(entry) && !gateOp) return { code: 'bad_op' };
  const backendOp = gateOp || (isBoolOpKind(entry.op) || isBoolOpKind(entry.kind)
    || isBoolOpKind(entry.params?.op) ? boolEntryOp(entry) : null);
  const isGroup = gateOp !== null || backendOp !== null || Array.isArray(entry.any_of);
  if (isGroup) {
    const op = gateOp || backendOp || 'or';
    const kidsRaw = gateOp || backendOp
      ? (entry.params?.children ?? entry.children)
      : entry.any_of;
    const kids = Array.isArray(kidsRaw) ? kidsRaw : [];
    if (op === 'and') {
      if (!ctx.splice) return { code: 'gate_and_in_group' };
      if (kids.length < 1) return { code: 'and_child_count' };
      const entries = [];
      let leaves = 0;
      for (const kid of kids) {
        const res = walkGateEntry(kid, { ...ctx, splice: true });
        if (res.code) return res;
        entries.push(...res.entries);
        leaves += res.leaves;
      }
      return { entries, leaves };
    }
    if (ctx.depth + 1 > MAX_BOOL_GROUP_DEPTH) return { code: 'too_deep' };
    if (op === 'not' && kids.length !== 1) return { code: 'not_child_count' };
    if (op === 'or' && kids.length < (gateOp ? 1 : 2)) {
      return { code: 'or_child_count' };
    }
    const singles = [];
    let leaves = 0;
    for (const kid of kids) {
      const res = walkGateEntry(kid, {
        ...ctx, depth: ctx.depth + 1, splice: false,
      });
      if (res.code) return res;
      if (res.entries.length !== 1) return { code: 'gate_and_in_group' };
      singles.push(res.entries[0]);
      leaves += res.leaves;
    }
    // One-child or (gate only; backend groups require >= 2 above):
    // identity — the single compiled child stands alone.
    if (op === 'or' && singles.length === 1) return { entries: singles, leaves };
    return { entries: [{ op, children: singles }], leaves };
  }
  if (entry.not === true && entry.kind) {
    if (ctx.depth + 1 > MAX_BOOL_GROUP_DEPTH) return { code: 'too_deep' };
    const leafEntry = { ...entry };
    delete leafEntry.not;
    const res = walkGateEntry(leafEntry, { ...ctx, splice: false });
    if (res.code) return res;
    return { entries: [{ op: 'not', children: res.entries }], leaves: res.leaves };
  }
  if (typeof entry.kind !== 'string' || !entry.kind) {
    return { code: entry.params?.children || entry.children ? 'bad_op' : 'dangling_child' };
  }
  return { entries: [cleanBoolEntry(entry, ctx.catalog)], leaves: 1 };
};

const gateWalkRoot = (entry, ctx) => walkGateEntry(entry, {
  depth: 0, splice: true, catalog: undefined, ...ctx,
});

// Validate one gate node/entry (root splice context unless _ctx says
// it sits inside a group). Mirrors validateBoolEntry's result shape;
// codes: bad_op, and_child_count, or_child_count, not_child_count,
// gate_and_in_group, dangling_child, too_deep, too_many_leaves.
export const validateGateEntry = (entry, leavesNow = null, cap = MAX_BOOL_LEAF_COUNT, _ctx = null) => {
  const res = gateWalkRoot(entry, { splice: !(_ctx?.inGroup) });
  if (res.code) return { ok: false, code: res.code };
  if (res.leaves > cap) return { ok: false, code: 'too_many_leaves' };
  if (leavesNow !== null && leavesNow > cap) return { ok: false, code: 'too_many_leaves' };
  return { ok: true, code: 'ok' };
};

// Validate a whole condition list (graph condition nodes and/or
// entries, gates included) against gate arities/placement, the
// leaf cap and the group-depth cap — tree-walk, so nested gates
// count their leaves and cannot bypass either cap.
export const validateGateEntries = (entries, cap = MAX_BOOL_LEAF_COUNT) => {
  const list = Array.isArray(entries) ? entries : [];
  let leaves = 0;
  for (const entry of list) {
    const res = gateWalkRoot(entry, {});
    if (res.code) return { ok: false, code: res.code };
    leaves += res.leaves;
    if (leaves > cap) return { ok: false, code: 'too_many_leaves' };
  }
  return { ok: true, code: 'ok' };
};

// Compile one gate node/entry to backend condition entries (list
// context: an AND gate splices). Returns null when the gate is
// invalid (see validateGateEntry codes) — a condition is never
// silently dropped. Leaves are cleaned like cleanBoolEntry.
export const gateEntryToConditionEntries = (entry, catalog) => {
  const res = gateWalkRoot(entry, { catalog });
  if (res.code || res.leaves > MAX_BOOL_LEAF_COUNT) return null;
  return res.entries;
};

// Compile a whole condition list (graph nodes and/or entries) to
// backend condition entries, enforcing the leaf cap over the
// compiled total. Returns null on any invalid gate/child.
export const gateEntriesToConditionEntries = (entries, catalog) => {
  if (!Array.isArray(entries)) return null;
  const out = [];
  let leaves = 0;
  for (const entry of entries) {
    const res = gateWalkRoot(entry, { catalog });
    if (res.code) return null;
    leaves += res.leaves;
    if (leaves > MAX_BOOL_LEAF_COUNT) return null;
    out.push(...res.entries);
  }
  return out;
};

// Load direction: one backend condition entry -> gate entry.
// {op:'or'|'not'} and the any_of / negated-leaf aliases become
// kind:'gate' entries (children mapped recursively); leaves pass
// through as copies. Malformed/non-object entries pass through
// untouched (validate owns stored rows, as in rule_to_graph).
export const conditionEntryToGateEntry = (entry) => {
  if (!entry || typeof entry !== 'object' || Array.isArray(entry)) return entry;
  if (isGateEntry(entry)) {
    return makeGateEntry(
      gateOpOf(entry) || entry.params?.op || entry.op,
      boolEntryChildren(entry).map((c) => conditionEntryToGateEntry(c)),
    );
  }
  if (Array.isArray(entry.any_of)) {
    return makeGateEntry('or', entry.any_of.map((c) => conditionEntryToGateEntry(c)));
  }
  if (isBoolOpKind(entry.op) && Array.isArray(entry.children)) {
    return makeGateEntry(entry.op, entry.children.map((c) => conditionEntryToGateEntry(c)));
  }
  if (isBoolOpKind(entry.params?.op)) {
    return makeGateEntry(entry.params.op,
      boolEntryChildren(entry).map((c) => conditionEntryToGateEntry(c)));
  }
  if (entry.not === true && entry.kind) {
    const leafEntry = { ...entry };
    delete leafEntry.not;
    return makeGateEntry('not', [conditionEntryToGateEntry(leafEntry)]);
  }
  return { ...entry };
};

export const conditionEntriesToGateEntries = (entries) => (
  (Array.isArray(entries) ? entries : []).map((e) => conditionEntryToGateEntry(e))
);

// Save-graph AND splicing (integration wiring): the editor compiles
// OR/NOT gates to canonical bool-group nodes itself, but AND gates
// must never reach the backend as kind 'gate' (validate_graph
// rejects that kind outright). This pure helper replaces each AND
// gate node in a graph node list with its compiled children (nested
// ANDs flattened, OR/NOT children becoming bool-group nodes) and
// rewires edges: incoming edge lands on the first child, outgoing
// leaves from the last child, and consecutive children are chained.
// A zero-child AND gate is left untouched so the backend rejects it
// loudly instead of silently dropping conditions.
export const spliceAndGateNodes = (nodes, edges) => {
  const list = Array.isArray(nodes) ? nodes : [];
  const edgeList = Array.isArray(edges) ? edges : [];
  const outNodes = [];
  const chains = new Map();
  const childToNodes = (entry, baseId, position) => {
    const paramsObj = entry?.params && typeof entry.params === 'object' && !Array.isArray(entry.params) ? entry.params : null;
    const kids = Array.isArray(entry?.children) ? entry.children
      : (Array.isArray(paramsObj?.children) ? paramsObj.children : null);
    const rawOp = paramsObj?.op || entry?.op || null;
    const op = GATE_OPS.includes(rawOp) ? rawOp : (BOOL_OPS.includes(entry?.kind) ? entry.kind : null);
    if (kids && GATE_OPS.includes(op)) {
      if (op === 'and') return kids.flatMap((c, i) => childToNodes(c, `${baseId}-${i}`, position));
      return [{ id: baseId, type: 'condition', kind: op, params: { op, children: kids }, position }];
    }
    const { kind: _kind, op: _op, children: _children, ...rest } = (entry || {});
    const params = paramsObj ? { ...paramsObj } : rest;
    const kind = entry?.kind && entry.kind !== GATE_KIND ? entry.kind : 'channel_is';
    return [{ id: baseId, type: 'condition', kind, params, position }];
  };
  for (const n of list) {
    const op = isGateEntry(n) ? gateOpOf(n) : null;
    const kids = op === 'and' && Array.isArray(n?.params?.children) ? n.params.children : null;
    if (kids && kids.length > 0) {
      const compiled = kids.flatMap((c, i) => childToNodes(c, `${n.id}-and-${i}`, n.position || { x: 0, y: 0 }));
      if (compiled.length > 0) {
        chains.set(n.id, compiled.map((c) => c.id));
        outNodes.push(...compiled);
        continue;
      }
    }
    outNodes.push(n);
  }
  const outEdges = [];
  for (const e of edgeList) {
    const fromChain = chains.get(e.from);
    const toChain = chains.get(e.to);
    outEdges.push({ from: fromChain ? fromChain[fromChain.length - 1] : e.from, to: toChain ? toChain[0] : e.to });
  }
  chains.forEach((chain) => {
    for (let i = 0; i < chain.length - 1; i += 1) outEdges.push({ from: chain[i], to: chain[i + 1] });
  });
  return { nodes: outNodes, edges: outEdges };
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
  content_has_attachment: 'flows.graph_editor.condition_content_has_attachment',
  content_length_at_least: 'flows.graph_editor.condition_content_length_at_least',
  hour_in_window: 'flows.graph_editor.condition_hour_in_window',
  member_count_at_least: 'flows.graph_editor.condition_member_count_at_least',
  account_age_days_at_least: 'flows.graph_editor.condition_account_age_days_at_least',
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
  min_chars: 'flows.graph_editor.param_min_chars',
  start_hour: 'flows.graph_editor.param_start_hour',
  end_hour: 'flows.graph_editor.param_end_hour',
  min_count: 'flows.graph_editor.param_min_count',
  min_days: 'flows.graph_editor.param_min_days',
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
// SearchableSelect consumes the same payload. With NO params it returns
// a bare array [{id, username, avatar}] (max 1000) — that legacy shape
// is load-bearing for every continuous consumer (FlowsPage preset modal
// + rule summaries, UserLookPanel, AnalyticsPage, InviteLogPage,
// PanelAuthPage, SettingsPage); they keep calling with no params.
// ONLY the graph editor's actor_is picker opts into the additive paged
// mode (any of q/limit/offset present -> envelope {members, total,
// matched, limit, offset, q}; server walks past the old 1000 cap,
// deterministic order). Callers may also hand us the already-normalised
// {id, name} shape or a {members: [...]} wrapper. Normalising here keeps
// every consumer on one shape: the picker never renders `undefined`
// names and never stores anything but the snowflake.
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

// -- Paged discord-members mode (actor picker only) --------------------
// Params for one server page. Always sends q (possibly '') + limit +
// offset, which is what switches the endpoint from the legacy bare
// list to the {members,total,matched,limit,offset,q} envelope.
export const memberPageParams = ({ query = '', q, limit = MEMBER_PICKER_LIMIT, offset = 0 } = {}) => {
  const lim = Number.isFinite(limit) && limit > 0 ? Math.min(1000, Math.floor(limit)) : MEMBER_PICKER_LIMIT;
  const off = Number.isFinite(offset) && offset > 0 ? Math.floor(offset) : 0;
  return { q: String(q ?? query ?? '').trim(), limit: lim, offset: off };
};

const finiteCount = (v, fallback) => {
  const n = Number(v);
  return Number.isFinite(n) && n >= 0 ? Math.floor(n) : fallback;
};

// One server response -> one page record. A bare array (legacy shape,
// or a failed/old server) degrades to a single complete page.
export const parseMemberPage = (payload) => {
  const members = normalizeMembers(payload);
  if (Array.isArray(payload) || !payload || typeof payload !== 'object' || !Array.isArray(payload.members)) {
    return { members, total: members.length, matched: members.length, limit: members.length, offset: 0, q: payloadQ(payload) };
  }
  const matched = finiteCount(payload.matched, members.length);
  const total = finiteCount(payload.total, matched);
  const limit = finiteCount(payload.limit, MEMBER_PICKER_LIMIT) || MEMBER_PICKER_LIMIT;
  const offset = finiteCount(payload.offset, 0);
  return { members, total, matched, limit, offset, q: String(payload.q ?? '') };
};

const payloadQ = (payload) => (payload && !Array.isArray(payload) && typeof payload.q === 'string' ? payload.q : '');

// True while another server page exists for this query. Stops at
// `matched` (post-q count); an empty page also stops (never loops).
export const memberPageHasMore = (page) => {
  if (!page || !Array.isArray(page.members) || page.members.length === 0) return false;
  const matched = finiteCount(page.matched, page.members.length);
  const offset = finiteCount(page.offset, 0);
  const limit = finiteCount(page.limit, page.members.length) || page.members.length;
  return offset + limit < matched;
};

// Params for the page after `page`, or null when exhausted.
export const nextMemberPageParams = (page) => {
  if (!memberPageHasMore(page)) return null;
  return memberPageParams({
    q: page.q ?? '',
    limit: page.limit || MEMBER_PICKER_LIMIT,
    offset: finiteCount(page.offset, 0) + (finiteCount(page.limit, MEMBER_PICKER_LIMIT) || MEMBER_PICKER_LIMIT),
  });
};

// Append a page (raw array, envelope, or parsed page) to already-loaded
// members, deduped by snowflake; first occurrence wins, order kept.
export const appendMemberPage = (existing, next) => {
  const incoming = next && !Array.isArray(next) && Array.isArray(next.members) && ('matched' in next || 'total' in next)
    ? normalizeMembers(next.members)
    : normalizeMembers(next);
  const seen = new Set();
  const out = [];
  for (const m of [...(Array.isArray(existing) ? existing : []), ...incoming]) {
    const id = String(m?.id || '');
    if (!id || seen.has(id)) continue;
    seen.add(id);
    out.push({ id, name: String(m?.name || id) });
  }
  return out;
};

// What the picker list shows. Server pages are already filtered by q
// over username/global_name/nick, while the client only knows the
// normalised username — re-filtering a current server page client-side
// would wrongly hide nick/global_name matches, so it fights paging.
// Client filtering is therefore used ONLY as instant refinement of the
// already-loaded pages during the debounce lag (typed query != the q
// the loaded pages were fetched for), and as the pre-fetch /
// fetch-failed fallback over the FlowsPage-provided bare list.
export const visibleActorMembers = ({ members = [], serverQ = null, query = '', fallback = [], failed = false } = {}) => {
  const q = String(query || '').trim();
  if (!failed && serverQ !== null && serverQ !== undefined && String(serverQ).trim() === q) {
    return Array.isArray(members) ? members.slice() : [];
  }
  if (!failed && Array.isArray(members) && members.length > 0) {
    return filterMembers(members, q, members.length);
  }
  return filterMembers(fallback, q);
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
