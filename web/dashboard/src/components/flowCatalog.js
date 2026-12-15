// Graph-editor catalog (Phase-4 kinds), extracted from FlowGraphEditor.
//
// The live catalog endpoint stays the authority for which kinds may be
// created: the editor only offers kinds the server advertises
// (condition_kinds / actions), mirroring the invoke_command pattern —
// so on a backend without the Phase-4 kinds these entries simply never
// render in the palette or the inspector kind selector. The definitions
// below only describe HOW to edit a kind once it is advertised (param
// keys mirror the backend GRAPH_PARAM_KEYS contract; an unknown key is
// never invented here and stored params the inspector does not render
// are preserved untouched).

export const PARAM_KEYS = {
  level_at_least: ['level'],
  channel_is: ['channel_id'],
  actor_has_role: ['role_id'],
  actor_lacks_role: ['role_id'],
  // Phase-4 conditions (FLOW-PHASE4): person-specific snowflake,
  // message-velocity burst (count within a window), and voice/stream
  // duration minima (evaluated on voice_leave — see editor hint).
  actor_is: ['actor_id'],
  msg_burst: ['count', 'window_seconds'],
  voice_minutes_at_least: ['minutes'],
  stream_minutes_at_least: ['minutes'],
  send_message: ['template', 'channel_id'],
  // Phase-4 alert action: closed colour palette, no free-form hex.
  send_embed: ['title', 'template', 'color', 'footer', 'channel_id'],
  grant_role: ['role_id'],
  revoke_role: ['role_id'],
  timeout_member: ['minutes'],
  untimeout_member: [],
  set_nickname: ['template'],
  add_reaction: ['emoji', 'channel_id'],
  grant_xp: ['amount'],
  grant_coins: ['amount'],
  // Boolean combinator nodes arrive read-only (design D4): their params
  // are recognised so they round-trip untouched, never edited/created.
  or: ['op', 'children'],
  not: ['op', 'children'],
};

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

export const defaultParams = (kind) => {
  switch (kind) {
    case 'level_at_least': return { level: 15 };
    case 'timeout_member': return { minutes: 10 };
    case 'voice_minutes_at_least':
    case 'stream_minutes_at_least': return { minutes: 30 };
    case 'msg_burst': return { count: 20, window_seconds: 180 };
    case 'grant_xp': case 'grant_coins': return { amount: 10 };
    case 'send_message': case 'set_nickname': return { template: '' };
    case 'send_embed': return { title: '', template: '', color: 'red', footer: '' };
    case 'add_reaction': return { emoji: '' };
    case 'actor_has_role': case 'actor_lacks_role':
    case 'grant_role': case 'revoke_role': return { role_id: '' };
    case 'actor_is': return { actor_id: '' };
    case 'channel_is': return { channel_id: '' };
    default: return {};
  }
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
