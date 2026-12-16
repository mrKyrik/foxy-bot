// Localized Flows save-error mapping (flow13-flowserr).
//
// The API reports save failures as a plain-string detail
// ("Invalid graph (bad_condition).", web/api/main.py) whose parenthetical
// is the core/flows.py validation reason code. Changing that string to a
// structured detail object would NOT be additive: getApiError() only
// surfaces string details and existing clients/tests pin the string
// shape. So the code is parsed client-side and mapped to a localized
// sentence (`flows.save_error.<code>`) instead — the raw verbatim code
// string is never shown on its own. If a future payload ever carries
// {code|reason, node_id, field} as an object detail, parseFlowSaveError
// surfaces node_id/field directly and the editor highlights that node.
//
// Pure module (no JSX/React) so node tests can pin the dictionary
// coverage against the core reason codes and the locale files.
export const FLOW_SAVE_ERROR_CODES = [
  // validate_rule / _validate_action / _validate_condition (core/flows.py)
  'bad_shape', 'bad_event', 'too_many_actions', 'action_not_allowlisted',
  'too_many_send_actions', 'too_many_conditions', 'bad_condition',
  'bad_action_params', 'comma_action', 'template_too_long', 'bad_template',
  'bad_color', 'invoke_not_allowlisted', 'invoke_bad_args', 'unknown_option',
  'bad_cooldown', 'bad_actor', 'bad_channel', 'bad_emoji', 'bad_level',
  'bad_role', 'invalid_rule',
  // validate_graph (core/flows.py graph shape)
  'bad_node_id', 'duplicate_node_id', 'bad_node_type', 'bad_trigger_kind',
  'bad_condition_kind', 'bad_action_kind', 'bad_params', 'bad_position',
  'trigger_count', 'too_many_nodes', 'no_actions', 'dangling_edge',
  'self_loop', 'duplicate_edge', 'branching', 'cycle', 'disconnected',
  'bad_edge_order', 'unknown_template_var',
  // Enable-path denial (web/api/main.py: "Enable denied (<reason>)."):
  // author tried to enable their own L2 rule; approver must be a
  // guild owner who is not the author.
  'l2_self_approval_denied',
];

const CODE_SET = new Set(FLOW_SAVE_ERROR_CODES);

// Extract {code, nodeId, field} from an axios error, a response body, or
// a raw detail string. Handles the current string detail
// ("Invalid graph (bad_condition)."), a bare code, and a hypothetical
// future object detail ({code|reason, node_id|nodeId, field}).
export const parseFlowSaveError = (err) => {
  const data = err?.response?.data ?? err?.data ?? err;
  const detail = (data && typeof data === 'object')
    ? (data.detail ?? data.error ?? data)
    : data;
  if (detail && typeof detail === 'object') {
    const code = String(detail.code || detail.reason || '').trim() || null;
    return {
      code,
      nodeId: detail.node_id || detail.nodeId || null,
      field: detail.field || null,
    };
  }
  if (typeof detail !== 'string') return { code: null, nodeId: null, field: null };
  const parenthesised = detail.match(/\(([a-z][a-z0-9_]*)\)/);
  const bare = /^[a-z][a-z0-9_]*$/.test(detail.trim()) ? detail.trim() : null;
  return { code: parenthesised?.[1] || bare, nodeId: null, field: null };
};

export const flowSaveErrorI18nKey = (code) => (
  code && CODE_SET.has(code) ? `flows.save_error.${code}` : 'flows.save_error.unknown'
);

// Localized sentence for the error; unknown codes keep a plain-words
// sentence (with the code appended as diagnostic context, never alone).
export const localizeFlowSaveError = (err, t, fallback) => {
  const { code } = parseFlowSaveError(err);
  const key = flowSaveErrorI18nKey(code);
  const sentence = typeof t === 'function' ? t(key) : '';
  if (sentence && sentence !== key) {
    return code && !CODE_SET.has(code) ? `${sentence} (${code})` : sentence;
  }
  return fallback || sentence || key;
};

// Required param per kind, for the likely-offending-node heuristic.
const CONDITION_REQUIRED = {
  channel_is: 'channel_id',
  content_exact: 'literal', content_prefix: 'literal',
  content_contains: 'literal', content_word: 'literal',
  actor_has_role: 'role_id', actor_lacks_role: 'role_id',
  actor_is: 'actor_id', level_at_least: 'level',
};
const ACTION_REQUIRED = {
  send_message: 'template', send_embed: 'template', set_nickname: 'template',
  add_reaction: 'emoji', grant_role: 'role_id', revoke_role: 'role_id',
  timeout_member: 'minutes', grant_xp: 'amount', grant_coins: 'amount',
};
const isEmpty = (v) => v === undefined || v === null || v === '' || v === 0;

const leavesOf = (node) => {
  const children = node?.params?.children;
  return Array.isArray(children) ? children : [node];
};
const paramsOf = (entry) => (
  entry?.params && typeof entry.params === 'object' && !Array.isArray(entry.params)
    ? entry.params : (entry || {})
);

// First condition/action node whose required param is empty (or the
// first node of the implicated type as a fallback). Bool-group children
// are searched too; the group node itself is the highlight target.
export const findLikelyOffendingNode = (nodes, code) => {
  const list = Array.isArray(nodes) ? nodes : [];
  const conditionCodes = new Set([
    'bad_condition', 'bad_condition_kind', 'bad_level', 'bad_role',
    'bad_channel', 'bad_actor', 'too_many_conditions',
  ]);
  const actionCodes = new Set([
    'bad_action_params', 'bad_action_kind', 'bad_template', 'bad_emoji',
    'bad_color', 'comma_action', 'template_too_long', 'unknown_template_var',
    'invoke_bad_args', 'invoke_not_allowlisted', 'action_not_allowlisted',
    'too_many_actions', 'too_many_send_actions', 'no_actions',
  ]);
  const triggerCodes = new Set(['bad_trigger_kind', 'trigger_count', 'bad_event']);
  const search = (type, requiredByKind) => {
    const ofType = list.filter((n) => n?.type === type);
    for (const node of ofType) {
      for (const leaf of leavesOf(node)) {
        const field = requiredByKind[leaf?.kind];
        if (field && isEmpty(paramsOf(leaf)[field])) {
          return { nodeId: node.id, field };
        }
        if (code === 'bad_emoji' && leaf?.kind === 'add_reaction' && !isEmpty(paramsOf(leaf).emoji)) {
          return { nodeId: node.id, field: 'emoji' };
        }
      }
    }
    const first = ofType[0];
    if (!first) return null;
    const leaf = leavesOf(first)[0] || first;
    return { nodeId: first.id, field: requiredByKind[leaf?.kind] || null };
  };
  if (conditionCodes.has(code)) return search('condition', CONDITION_REQUIRED);
  if (actionCodes.has(code)) return search('action', ACTION_REQUIRED);
  if (triggerCodes.has(code)) {
    const trigger = list.find((n) => n?.type === 'trigger');
    return trigger ? { nodeId: trigger.id, field: null } : null;
  }
  return null;
};

// Same heuristic over the list/form shape ({conditions, actions}); the
// caller renders the localized label for the returned section/index.
export const findLikelyOffendingFormIssue = (formData, code) => {
  const conditions = Array.isArray(formData?.conditions) ? formData.conditions : [];
  const actions = Array.isArray(formData?.actions) ? formData.actions : [];
  const conditionCodes = new Set([
    'bad_condition', 'bad_level', 'bad_role', 'bad_channel', 'bad_actor', 'too_many_conditions',
  ]);
  const actionCodes = new Set([
    'bad_action_params', 'bad_template', 'bad_emoji', 'bad_color', 'comma_action',
    'template_too_long', 'unknown_template_var', 'too_many_actions', 'no_actions',
  ]);
  if (conditionCodes.has(code)) {
    const idx = conditions.findIndex((c) => {
      const field = CONDITION_REQUIRED[c?.kind];
      return field ? isEmpty(c[field]) : false;
    });
    const at = idx >= 0 ? idx : 0;
    const c = conditions[at];
    return c ? { section: 'condition', index: at, kind: c.kind, field: CONDITION_REQUIRED[c.kind] || null } : null;
  }
  if (actionCodes.has(code)) {
    const idx = actions.findIndex((a) => {
      const field = ACTION_REQUIRED[a?.kind];
      return field ? isEmpty(a[field]) : false;
    });
    const at = idx >= 0 ? idx : 0;
    const a = actions[at];
    return a ? { section: 'action', index: at, kind: a.kind, field: ACTION_REQUIRED[a.kind] || null } : null;
  }
  return null;
};
