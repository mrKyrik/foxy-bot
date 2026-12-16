import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { Workflow, Plus, Trash2, Play, Lock, FlaskConical, Save, X, Link2 } from 'lucide-react';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import {
  PARAM_KEYS, CONTENT_LITERAL_MAX_CHARS, CONTENT_CONDITION_KINDS,
  HOUR_MIN, HOUR_MAX,
  INVOKE_COMMAND_KIND, INVOKE_TIER,
  NUMERIC_PARAM_KEYS, EMBED_TITLE_MAX_CHARS,
  EMBED_DESCRIPTION_MAX_CHARS, EMBED_FOOTER_MAX_CHARS,
  embedColorsOf, isBoolOpKind, isBoolOpNode,
  creatableConditionKinds, conditionPaletteEntries, actionPaletteEntries,
  effectiveInvokeArgSchema, invokeRegistryEntries, invokeTierOf, invokeArgDefaults,
  paramRange, triggerGatingWarnings, leafParamSummary,
  defaultParams, cleanParams, catalogAdvertisesInvoke,
  MAX_BOOL_LEAF_COUNT, MAX_BOOL_GROUP_DEPTH,
  boolEntryOp, boolEntryChildren, boolEntryDepth, totalConditionLeafCount,
  makeLeafEntry, canSwitchBoolOp, switchBoolOp, addBoolChild,
  removeBoolChild, toggleNotEntry,
  normalizeMembers, MEMBER_PICKER_LIMIT,
  memberPageParams, parseMemberPage, memberPageHasMore, nextMemberPageParams,
  appendMemberPage, visibleActorMembers, spliceAndGateNodes,
  withChannelIsDefault, applyChannelIsDefaultsToNodes,
} from './flowCatalog.js';
import {
  parseFlowSaveError, localizeFlowSaveError, findLikelyOffendingNode,
} from './flowSaveErrors.js';
import { recentExecutionsForRule } from './flowObservability.js';

// Visual flow editor (FLOW-WEB-N8N-UI). The API stays the authority:
// this component only edits a graph document and sends it through the
// graph endpoints (PUT /graph, POST /graph/convert, POST /graph/dry-run).
// All validation — linear-chain shape, param allowlists, caps, cycle
// check, dry-run-first enable, kill switches — is re-enforced
// server-side (§4.1 ceiling included); API 400 reason codes are mapped
// to localized sentences (flowSaveErrors.js) and the likely offending
// node is highlighted, so the editor can never silently widen what the
// bot allows.
const FLOW_OPTS = { skipForbiddenLogout: true };
const NODE_W = 230;
const NODE_H = 68;

// Param keys / defaults / payload cleaning live in ./flowCatalog.js
// (Phase-3 definitions mirroring core.flows.GRAPH_PARAM_KEYS and the
// invoke registry; kept pure there so node tests can pin them).
// i18n keys for node-kind labels; resolved through useLocale().t inside
// the component so labels follow the active dashboard locale.
const ACTION_LABEL_KEYS = {
  send_message: 'flows.graph_editor.action_send_message',
  grant_role: 'flows.graph_editor.action_grant_role',
  revoke_role: 'flows.graph_editor.action_revoke_role',
  timeout_member: 'flows.graph_editor.action_timeout_member',
  untimeout_member: 'flows.graph_editor.action_untimeout_member',
  add_reaction: 'flows.graph_editor.action_add_reaction',
  set_nickname: 'flows.graph_editor.action_set_nickname',
  grant_xp: 'flows.graph_editor.action_grant_xp',
  grant_coins: 'flows.graph_editor.action_grant_coins',
  invoke_command: 'flows.graph_editor.action_invoke_command',
  send_embed: 'flows.graph_editor.action_send_embed',
};
const CONDITION_LABEL_KEYS = {
  level_at_least: 'flows.graph_editor.condition_level_at_least',
  actor_has_role: 'flows.graph_editor.condition_actor_has_role',
  actor_lacks_role: 'flows.graph_editor.condition_actor_lacks_role',
  channel_is: 'flows.graph_editor.condition_channel_is',
  content_exact: 'flows.graph_editor.condition_content_exact',
  content_prefix: 'flows.graph_editor.condition_content_prefix',
  content_contains: 'flows.graph_editor.condition_content_contains',
  content_word: 'flows.graph_editor.condition_content_word',
  content_has_attachment: 'flows.graph_editor.condition_content_has_attachment',
  content_length_at_least: 'flows.graph_editor.condition_content_length_at_least',
  hour_in_window: 'flows.graph_editor.condition_hour_in_window',
  member_count_at_least: 'flows.graph_editor.condition_member_count_at_least',
  account_age_days_at_least: 'flows.graph_editor.condition_account_age_days_at_least',
  actor_is: 'flows.graph_editor.condition_actor_is',
  msg_burst: 'flows.graph_editor.condition_msg_burst',
  voice_minutes_at_least: 'flows.graph_editor.condition_voice_minutes_at_least',
  stream_minutes_at_least: 'flows.graph_editor.condition_stream_minutes_at_least',
  or: 'flows.graph_editor.bool_or',
  not: 'flows.graph_editor.bool_not',
  gate: 'flows.graph_editor.gate_kind',
};
const EVENT_LABEL_KEYS = {
  level_up: 'flows.graph_editor.event_level_up',
  voice_join: 'flows.graph_editor.event_voice_join',
  voice_leave: 'flows.graph_editor.event_voice_leave',
  member_join: 'flows.graph_editor.event_member_join',
  message_created: 'flows.graph_editor.event_message_created',
};
// Live execution vocabulary (core/flows.py dispatcher + web/api writers):
// localized via flows.outcome.* / flows.reason.* in the five flows locales;
// unknown codes fall back to the raw code (never blank, never crash).
const OUTCOME_LABEL_KEYS = {
  executed: 'flows.outcome.executed',
  dry_run: 'flows.outcome.dry_run',
  denied_rate: 'flows.outcome.denied_rate',
  denied_ceiling: 'flows.outcome.denied_ceiling',
  denied_loop: 'flows.outcome.denied_loop',
  denied_depth: 'flows.outcome.denied_depth',
  denied_target: 'flows.outcome.denied_target',
  suppressed_bot_origin: 'flows.outcome.suppressed_bot_origin',
  queue_full: 'flows.outcome.queue_full',
  breaker_trip: 'flows.outcome.breaker_trip',
  discord_error: 'flows.outcome.discord_error',
};
const REASON_LABEL_KEYS = {
  ok: 'flows.reason.ok',
  bot_origin: 'flows.reason.bot_origin',
  cross_guild: 'flows.reason.cross_guild',
  feature_off: 'flows.reason.feature_off',
  trace_reentry: 'flows.reason.trace_reentry',
  event_rule_cap: 'flows.reason.event_rule_cap',
  send_cap_exceeded: 'flows.reason.send_cap_exceeded',
  action_not_allowlisted: 'flows.reason.action_not_allowlisted',
  kill_switch_global: 'flows.reason.kill_switch_global',
  kill_switch_guild: 'flows.reason.kill_switch_guild',
  invoke_feature_off: 'flows.reason.invoke_feature_off',
  depth_exceeded: 'flows.reason.depth_exceeded',
  daily_guild_cap: 'flows.reason.daily_guild_cap',
  guild_unavailable: 'flows.reason.guild_unavailable',
  member_not_in_guild: 'flows.reason.member_not_in_guild',
  target_role_missing: 'flows.reason.target_role_missing',
  target_channel_missing: 'flows.reason.target_channel_missing',
  target_guild_owner: 'flows.reason.target_guild_owner',
  target_rule_owner: 'flows.reason.target_rule_owner',
  bot_initiated_leave: 'flows.reason.bot_initiated_leave',
  bad_action_params: 'flows.reason.bad_action_params',
  invoke_not_allowlisted: 'flows.reason.invoke_not_allowlisted',
  invoke_bad_args: 'flows.reason.invoke_bad_args',
  ceiling_owner_lost: 'flows.reason.ceiling_owner_lost',
  panic_locked: 'flows.reason.panic_locked',
  ceiling_role_elevated: 'flows.reason.ceiling_role_elevated',
  ceiling_owner_perm_lost: 'flows.reason.ceiling_owner_perm_lost',
  ceiling_bot_lost: 'flows.reason.ceiling_bot_lost',
  target_bot_owner: 'flows.reason.target_bot_owner',
  target_above_bot: 'flows.reason.target_above_bot',
  target_above_owner: 'flows.reason.target_above_owner',
  invoke_guild_denied: 'flows.reason.invoke_guild_denied',
  invoke_panic_locked: 'flows.reason.invoke_panic_locked',
  invoke_owner_lost: 'flows.reason.invoke_owner_lost',
  invoke_bot_lost: 'flows.reason.invoke_bot_lost',
  rate_rule_actor: 'flows.reason.rate_rule_actor',
  rate_rule: 'flows.reason.rate_rule',
  rate_guild: 'flows.reason.rate_guild',
  invoke_cooldown: 'flows.reason.invoke_cooldown',
  rendered_too_long: 'flows.reason.rendered_too_long',
  bad_color: 'flows.reason.bad_color',
  bad_rendered_nickname: 'flows.reason.bad_rendered_nickname',
  missing_message_ref: 'flows.reason.missing_message_ref',
  reward_cap_daily: 'flows.reason.reward_cap_daily',
  reward_cap_weekly: 'flows.reason.reward_cap_weekly',
  reward_cap_guild_daily: 'flows.reason.reward_cap_guild_daily',
  reward_cap_unknown: 'flows.reason.reward_cap_unknown',
  already_paid: 'flows.reason.already_paid',
  l2_second_admin_approval: 'flows.reason.l2_second_admin_approval',
  enabled_l0_bypass: 'flows.reason.enabled_l0_bypass',
  rule_unavailable: 'flows.reason.rule_unavailable',
  rule_not_enabled: 'flows.reason.rule_not_enabled',
  stale_decision: 'flows.reason.stale_decision',
  suspend_unpersisted: 'flows.reason.suspend_unpersisted',
  discord_429_backoff: 'flows.reason.discord_429_backoff',
  discord_error: 'flows.reason.discord_error',
  target_missing: 'flows.reason.target_missing',
  invoke_grant_owner_only: 'flows.reason.invoke_grant_owner_only',
  invoke_unknown_key: 'flows.reason.invoke_unknown_key',
  invoke_grant_already: 'flows.reason.invoke_grant_already',
  invoke_grant_granted: 'flows.reason.invoke_grant_granted',
  invoke_grant_not_found: 'flows.reason.invoke_grant_not_found',
  invoke_grant_revoked: 'flows.reason.invoke_grant_revoked',
};
const PARAM_LABEL_KEYS = {
  level: 'flows.graph_editor.param_level',
  minutes: 'flows.graph_editor.param_minutes',
  amount: 'flows.graph_editor.param_amount',
  template: 'flows.graph_editor.param_template',
  emoji: 'flows.graph_editor.param_emoji',
  role_id: 'flows.graph_editor.param_role',
  channel_id: 'flows.graph_editor.param_channel',
  literal: 'flows.graph_editor.param_literal',
  flow_command_key: 'flows.graph_editor.param_flow_command_key',
  flow_args: 'flows.graph_editor.param_flow_args',
  target_member_ref: 'flows.graph_editor.param_target_member_ref',
  target_channel_ref: 'flows.graph_editor.param_target_channel_ref',
  seconds: 'flows.graph_editor.param_seconds',
  actor_id: 'flows.graph_editor.param_actor_id',
  min_chars: 'flows.graph_editor.param_min_chars',
  start_hour: 'flows.graph_editor.param_start_hour',
  end_hour: 'flows.graph_editor.param_end_hour',
  min_count: 'flows.graph_editor.param_min_count',
  min_days: 'flows.graph_editor.param_min_days',
  count: 'flows.graph_editor.param_count',
  window_seconds: 'flows.graph_editor.param_window_seconds',
  title: 'flows.graph_editor.param_title',
  color: 'flows.graph_editor.param_color',
  footer: 'flows.graph_editor.param_footer',
};
const TYPE_COLORS = { trigger: '#2563eb', condition: '#92400e', action: '#15803d' };
const TYPE_LABEL_KEYS = {
  trigger: 'flows.graph_editor.type_trigger',
  condition: 'flows.graph_editor.type_condition',
  action: 'flows.graph_editor.type_action',
};
// Logic gates (flow21): condition-side visual nodes in circuit style.
// Representation is kind 'gate' with params {op: 'and'|'or'|'not',
// children:[...]}, wired into the linear chain like any condition
// node (palette auto-wiring inserts before the first action; the
// gate's own inputs are its params.children entries, edited in the
// inspector — never separate canvas nodes, so the linear-chain /
// backend caps stay intact). OR/NOT gates compile back to the
// canonical bool-group nodes on save (compileGateNodesForSave);
// AND gates keep kind 'gate' for the catalog conversion layer.
const GATE_OPS = ['and', 'or', 'not'];
const GATE_GLYPHS = { and: '∧', or: '∨', not: '¬' };
const GATE_COLOR = '#7c3aed';
const GATE_LABEL_KEYS = {
  and: 'flows.graph_editor.gate_and',
  or: 'flows.graph_editor.gate_or',
  not: 'flows.graph_editor.gate_not',
};
const GATE_DESC_KEYS = {
  and: 'flows.graph_editor.gate_and_desc',
  or: 'flows.graph_editor.gate_or_desc',
  not: 'flows.graph_editor.gate_not_desc',
};
const isGateOp = (op) => GATE_OPS.includes(op);
const gateOpOf = (node) => (!node || node.kind !== 'gate' || !isGateOp(node.params?.op) ? null : node.params.op);
const isGateNode = (node) => gateOpOf(node) !== null;
const gateChildrenOf = (node) => (Array.isArray(node?.params?.children) ? node.params.children : []);
const gateChildCountValid = (op, count) => (op === 'not' ? count === 1 : (op === 'and' || op === 'or') ? count >= 2 : false);
const gateEntryDepth = (entry) => {
  const op = entry?.op || entry?.kind;
  const kids = entry?.children || entry?.params?.children || [];
  if (!isGateOp(op) && !isBoolOpKind(op)) return 0;
  if (!Array.isArray(kids) || !kids.length) return 1;
  return 1 + Math.max(0, ...kids.map((c) => gateEntryDepth(c)));
};
// Load-path mapping: existing boolean groups gain the gate visual
// without data loss — canonical or/not groups and the legacy
// any_of group become OR/NOT gates, a not:true leaf wrapper becomes
// a NOT gate around that leaf; id/type/position/edges and every
// child entry are preserved verbatim.
const gateNodeFromLoaded = (node) => {
  if (!node || node.type !== 'condition') return node;
  if (isGateNode(node)) return node;
  const params = node.params || {};
  if (isBoolOpKind(node.kind) || isBoolOpKind(params.op)) {
    const op = isBoolOpKind(params.op) ? params.op : node.kind;
    const children = Array.isArray(params.children) ? [...params.children] : [];
    return { ...node, kind: 'gate', params: { ...params, op, children } };
  }
  if (node.kind === 'any_of') {
    const rawKids = params.any_of || params.children || [];
    const children = Array.isArray(rawKids) ? [...rawKids] : [];
    const rest = { ...params }; delete rest.any_of;
    return { ...node, kind: 'gate', params: { ...rest, op: 'or', children } };
  }
  if (params.not === true && node.kind && !isBoolOpKind(node.kind)) {
    const leafParams = { ...params }; delete leafParams.not;
    return { ...node, kind: 'gate', params: { op: 'not', children: [{ kind: node.kind, ...leafParams }] } };
  }
  return node;
};
const normalizeGateNodes = (nodes) => (Array.isArray(nodes) ? nodes : []).map((n) => gateNodeFromLoaded(n));
// Save-time compile for the ops the backend already executes
// natively: OR/NOT gates become canonical bool-group nodes
// (kind=op, params {op, children}); AND gates are spliced into
// their children by the catalog layer (spliceAndGateNodes) so the
// payload never carries kind 'gate' — the backend validate_graph
// rejects that kind outright. Canvas state is never mutated by
// this — only the outgoing payload.
const compileGateNodesForSave = (nodes, edges) => {
  const mapped = (Array.isArray(nodes) ? nodes : []).map((n) => {
    const op = gateOpOf(n);
    if (op === 'or' || op === 'not') {
      return { ...n, kind: op, params: { op, children: gateChildrenOf(n) } };
    }
    return n;
  });
  return spliceAndGateNodes(mapped, edges);
};

// Neutral seed for a new rule: trigger-only, generic message_created
// event, no pre-seeded action. The old seed (level_up into an empty
// send_message) implied a level category and a message action the
// user never chose. Trigger-only keeps palette auto-wiring working
// (chainOrder starts at the trigger; addNode wires conditions/actions
// onto it) and stays honestly unsavable (validate_graph: no_actions)
// until the user adds an action; the trigger kind stays changeable in
// the inspector like any other node.
const blankGraph = () => ({
  nodes: [
    { id: 'trigger', type: 'trigger', kind: 'message_created', params: {}, position: { x: 20, y: 180 } },
  ],
  edges: [],
});
const cleanGraph = (nodes, edges, catalog) => ({
  nodes: nodes.map((n) => ({
    id: n.id, type: n.type, kind: n.kind, params: cleanParams(n.params, n.kind, catalog),
    position: { x: Math.round(n.position?.x || 0), y: Math.round(n.position?.y || 0) },
  })),
  edges: edges.map((e) => ({ from: e.from, to: e.to })),
});

const FlowGraphEditor = ({ guildId, catalog, rules, roles, channels, members = [], locked, killSwitchGlobal, guildSuspended, initialRuleId, initialDraftGraph, onRuleChange, onAfterChange, recentExecutions = [], recentLoaded = false }) => {
  const { t } = useLocale();
  // Preset fill arrives as initialDraftGraph: an unsaved draft for a
  // NEW rule (ruleId stays null so save goes through graph/convert
  // as a draft). It seeds initial state only — the parent remounts
  // this editor (key by preset nonce) per fill, and nothing reaches
  // the server until the user dry-runs/saves here.
  const draftNodes = initialDraftGraph?.graph?.nodes || [];
  const [ruleId, setRuleId] = useState(initialDraftGraph ? null : (initialRuleId || null));
  const [nodes, setNodes] = useState(() => normalizeGateNodes(draftNodes));
  const [edges, setEdges] = useState(initialDraftGraph?.graph?.edges || []);
  const [name, setName] = useState(initialDraftGraph?.name || '');
  const [cooldown, setCooldown] = useState(initialDraftGraph?.cooldown_seconds ?? 0);
  const [source, setSource] = useState(initialDraftGraph ? 'preset' : '');
  const [selectedId, setSelectedId] = useState(draftNodes[0]?.id || null);
  const [connectFrom, setConnectFrom] = useState(null);
  const [dirty, setDirty] = useState(!!initialDraftGraph?.graph);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [lastDeleted, setLastDeleted] = useState(null);
  const [busy, setBusy] = useState('');
  const [dryResult, setDryResult] = useState(null);
  const [offendingNode, setOffendingNode] = useState(null); // {nodeId, field} from last failed save
  const [boolAddKind, setBoolAddKind] = useState('');
  // actor_is member picker: server-paged search over
  // GET /discord-members/{guild}?q&limit=50&offset=0 (envelope mode,
  // flow15) so guilds past the bare list's 1000 cap are reachable;
  // the manual snowflake input below always remains as fallback.
  // Search state is keyed by node id so one node's query never leaks
  // to another (and no reset effect is needed when the inspected node
  // changes). The `members` prop (FlowsPage's bare, no-params fetch)
  // is kept ONLY as the pre-fetch / fetch-failed fallback here, and
  // stays the source for the bool-child select + preset modal.
  const [actorSearch, setActorSearch] = useState({ nodeId: null, query: '', open: false });
  const searchForNode = (id) => (actorSearch.nodeId === id ? actorSearch : { nodeId: id, query: '', open: false });
  const memberOptions = useMemo(() => normalizeMembers(members), [members]);
  // Server pages for the inspected actor_is node: {nodeId, q (the query
  // these pages were fetched for), members (appended, deduped), matched,
  // total, limit, offset, hasMore, loading, loadingMore, failed}.
  const [actorPage, setActorPage] = useState({ nodeId: null, q: null, members: [], matched: 0, total: 0, limit: MEMBER_PICKER_LIMIT, offset: 0, hasMore: false, loading: false, loadingMore: false, failed: false });
  const actorPageRef = useRef(actorPage);
  useEffect(() => { actorPageRef.current = actorPage; }, [actorPage]);
  const actorReqRef = useRef(0);
  // Debounced server search: 300ms after the picker opens / the query
  // stops changing, fetch page 1 for that q. Reopening with the same q
  // reuses the loaded pages instead of refetching.
  useEffect(() => {
    const { nodeId, query, open } = actorSearch;
    if (!open || !nodeId || !guildId) return undefined;
    const q = String(query || '').trim();
    const cur = actorPageRef.current;
    if (cur.nodeId === nodeId && cur.q === q && !cur.failed) return undefined;
    const seq = ++actorReqRef.current;
    const timer = setTimeout(async () => {
      setActorPage((p) => (p.nodeId === nodeId && p.q === q ? { ...p, loading: true } : { nodeId, q, members: [], matched: 0, total: 0, limit: MEMBER_PICKER_LIMIT, offset: 0, hasMore: false, loading: true, loadingMore: false, failed: false }));
      try {
        const res = await axios.get(`${API_BASE_URL}/discord-members/${guildId}`, { ...FLOW_OPTS, params: memberPageParams({ q, limit: MEMBER_PICKER_LIMIT, offset: 0 }) });
        if (seq !== actorReqRef.current) return;
        const page = parseMemberPage(res.data);
        setActorPage({ nodeId, q: page.q || q, members: page.members, matched: page.matched, total: page.total, limit: page.limit, offset: page.offset, hasMore: memberPageHasMore(page), loading: false, loadingMore: false, failed: false });
      } catch {
        if (seq !== actorReqRef.current) return;
        // Fall back to the bare-list prop (visibleActorMembers + failed).
        setActorPage({ nodeId, q, members: [], matched: 0, total: 0, limit: MEMBER_PICKER_LIMIT, offset: 0, hasMore: false, loading: false, loadingMore: false, failed: true });
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [actorSearch, guildId]);
  // Append the next server page, deduped by snowflake, stopping at
  // matched. A load-more failure keeps the already-loaded pages.
  const loadMoreActorMembers = useCallback(async () => {
    const page = actorPageRef.current;
    const next = nextMemberPageParams(page);
    if (!next || page.loading || page.loadingMore) return;
    const seq = ++actorReqRef.current;
    setActorPage((p) => ({ ...p, loadingMore: true }));
    try {
      const res = await axios.get(`${API_BASE_URL}/discord-members/${guildId}`, { ...FLOW_OPTS, params: next });
      if (seq !== actorReqRef.current) return;
      const parsed = parseMemberPage(res.data);
      setActorPage((p) => {
        if (p.nodeId !== page.nodeId || p.q !== page.q) return p;
        return { ...p, members: appendMemberPage(p.members, parsed), matched: parsed.matched, total: parsed.total, limit: parsed.limit, offset: parsed.offset, hasMore: memberPageHasMore(parsed), loadingMore: false, failed: false };
      });
    } catch {
      if (seq !== actorReqRef.current) return;
      setActorPage((p) => ({ ...p, loadingMore: false, hasMore: false }));
    }
  }, [guildId]);
  const dragRef = useRef(null);
  const nodeRefs = useRef(new Map());
  const idCounter = useRef(1);
  const typeLabel = (type) => (TYPE_LABEL_KEYS[type] ? t(TYPE_LABEL_KEYS[type]) : type);
  const eventLabel = (kind) => (EVENT_LABEL_KEYS[kind] ? t(EVENT_LABEL_KEYS[kind]) : kind);
  const conditionLabel = (kind) => (CONDITION_LABEL_KEYS[kind] ? t(CONDITION_LABEL_KEYS[kind]) : kind);
  const actionLabel = (kind) => (ACTION_LABEL_KEYS[kind] ? t(ACTION_LABEL_KEYS[kind]) : kind);
  const outcomeLabel = (k) => (k && OUTCOME_LABEL_KEYS[k] ? t(OUTCOME_LABEL_KEYS[k]) : k || '—');
  const reasonLabel = (k) => (k && REASON_LABEL_KEYS[k] ? t(REASON_LABEL_KEYS[k]) : k || '—');
  const kindLabelForType = (type, kind) => (type === 'trigger' ? eventLabel(kind)
    : type === 'condition' ? conditionLabel(kind) : actionLabel(kind));
  const paramLabel = (key, kind) => {
    // send_embed's description param is keyed `template` (backend
    // allowlist) but keeps its description label (editor-p4 graft).
    if (key === 'template' && kind === 'send_embed') return t('flows.graph_editor.param_text');
    return PARAM_LABEL_KEYS[key] ? t(PARAM_LABEL_KEYS[key]) : key;
  };

  const rule = (rules || []).find((r) => String(r.id) === String(ruleId)) || null;

  const freshId = useCallback((prefix, existing) => {
    let id;
    do { id = `${prefix}${idCounter.current++}`; } while (existing.some((n) => n.id === id));
    return id;
  }, []);

  const loadRule = useCallback(async (id) => {
    setBusy('load'); setError(''); setMessage(''); setDryResult(null); setOffendingNode(null);
    try {
      const res = await axios.get(`${API_BASE_URL}/flows/${guildId}/${id}/graph`, FLOW_OPTS);
      const g = res.data.graph || { nodes: [], edges: [] };
      setNodes(normalizeGateNodes(g.nodes || [])); setEdges(g.edges || []);
      setSource(res.data.source || '');
      const meta = (rules || []).find((r) => String(r.id) === String(id));
      setName(meta?.name || ''); setCooldown(meta?.cooldown_seconds ?? 0);
      setSelectedId((g.nodes || [])[0]?.id || null);
      setConnectFrom(null); setDirty(false);
    } catch (e) {
      setError(getRequestError(e, t('flows.graph_editor.error_load_graph')));
    }
    setBusy('');
  }, [guildId, rules, t]);

  useEffect(() => {
    if (initialRuleId && !initialDraftGraph) { setRuleId(initialRuleId); loadRule(initialRuleId); }
    else if (!nodes.length) { const g = blankGraph(); setNodes(g.nodes); setEdges(g.edges); setSelectedId('trigger'); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialRuleId]);

  // channel_is trap: an empty channel_id is dropped by cleanParams and
  // guaranteed bad_condition. Preselect the first text channel as soon
  // as the channel list lands (covers preset drafts loaded before the
  // fetch resolves). Helper returns the same ref when nothing changes.
  useEffect(() => {
    if (!channels?.length || !nodes.length) return;
    const next = applyChannelIsDefaultsToNodes(nodes, channels);
    if (next !== nodes) { setNodes(next); setDirty(true); setDryResult(null); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [channels, nodes]);

  // Any edit makes a previous preview stale: clear it (and any failed-save
  // highlight) instead of leaving a verdict that describes the old graph.
  const markDirty = () => { setDirty(true); setDryResult(null); setOffendingNode(null); };
  const nodeById = (id) => nodes.find((n) => n.id === id);
  const selected = nodeById(selectedId);

  const chainOrder = useCallback(() => {
    const trigger = nodes.find((n) => n.type === 'trigger');
    if (!trigger) return [];
    const out = {};
    edges.forEach((e) => { out[e.from] = e.to; });
    const order = []; const seen = new Set();
    let cur = trigger.id;
    while (cur && !seen.has(cur)) { seen.add(cur); order.push(cur); cur = out[cur]; }
    return order;
  }, [nodes, edges]);

  const mutateGraph = (nextNodes, nextEdges) => { setNodes(nextNodes); setEdges(nextEdges); markDirty(); };

  const advertisedKinds = (type) => (type === 'condition'
    ? creatableConditionKinds(catalog)
    : type === 'action' ? (catalog?.actions || []).map((a) => a.kind) : (catalog?.events || []));
  const addNode = (type, kind, gateOp) => {
    setError(''); setMessage(''); setLastDeleted(null);
    if (kind === 'gate') {
      // Logic gates are always creatable (no catalog kind to
      // advertise); the op must be a known gate op. Wiring below is
      // the ordinary condition path: insert before the first
      // action (or append after the chain tail) so the gate's
      // output continues the chain like any condition node.
      if (type !== 'condition' || !isGateOp(gateOp)) { setError(t('flows.graph_editor.bool_op_illegal_hint')); return; }
    } else if (isBoolOpKind(kind)) { setError(t('flows.graph_editor.bool_read_only')); return; }
    if (kind !== 'gate' && type !== 'trigger' && !advertisedKinds(type).includes(kind)) {
      setError(t('flows.graph_editor.kind_unavailable')); return;
    }
    if (type === 'trigger') {
      const existing = nodes.find((n) => n.type === 'trigger');
      if (existing) {
        // Truthful feedback instead of a silent kind switch: the
        // inspector's changeKind would replace params wholesale
        // (trigger events carry no PARAM_KEYS, so defaultParams is
        // {}), but a palette "add" must not silently re-trigger the
        // whole chain — switching kinds can invalidate gating
        // conditions (content_*/msg_burst need message_created,
        // voice_minutes needs voice_leave). Select the existing
        // trigger and say so; switching stays an explicit inspector
        // action (kind select / gating one-click switch), after
        // which the gating warnings re-evaluate. No graph mutation,
        // so dirty/save/enable behavior is unchanged.
        setSelectedId(existing.id);
        setMessage(t('flows.graph_editor.trigger_already_exists', {
          existing: eventLabel(existing.kind), requested: eventLabel(kind),
        }));
        return;
      }
      const node = { id: 'trigger', type, kind, params: {}, position: { x: 20, y: 180 } };
      mutateGraph([...nodes, node], edges); setSelectedId(node.id); return;
    }
    const id = freshId(kind === 'gate' ? 'gate' : type === 'condition' ? 'condition' : 'action', nodes);
    const order = chainOrder();
    const byId = {};
    nodes.forEach((n) => { byId[n.id] = n; });
    let nextNodes = [...nodes]; let nextEdges = [...edges]; let position = { x: 20 + nextNodes.length * 260, y: 180 };
    if (order.length) {
      if (type === 'condition') {
        const firstActionIdx = order.findIndex((nid) => byId[nid]?.type === 'action');
        const succId = firstActionIdx >= 0 ? order[firstActionIdx] : null;
        const predId = succId ? order[firstActionIdx - 1] : order[order.length - 1];
        const pred = byId[predId];
        position = { x: (pred?.position?.x || 20) + 260, y: (pred?.position?.y || 180) + 120 };
        if (succId) {
          nextNodes = nextNodes.map((n) => (order.slice(firstActionIdx).includes(n.id)
            ? { ...n, position: { x: (n.position?.x || 0) + 260, y: n.position?.y || 0 } } : n));
          nextEdges = nextEdges.filter((e) => !(e.from === predId && e.to === succId));
          nextEdges.push({ from: predId, to: id }, { from: id, to: succId });
        } else {
          nextEdges.push({ from: predId, to: id });
        }
      } else {
        const last = byId[order[order.length - 1]];
        position = { x: (last?.position?.x || 20) + 260, y: last?.position?.y || 180 };
        nextEdges.push({ from: last.id, to: id });
      }
    }
    const node = { id, type, kind, params: kind === 'gate' ? { op: gateOp, children: [] } : withChannelIsDefault(defaultParams(kind), kind, channels), position };
    mutateGraph([...nextNodes, node], nextEdges);
    setSelectedId(id);
  };

  const removeNode = (id) => {
    // A bool group is one graph node; deleting/reconnecting it as a
    // unit is allowed (its children live in params, never as canvas
    // nodes that could be dragged apart).
    setLastDeleted({ nodes, edges, selectedId });
    const nextNodes = nodes.filter((n) => n.id !== id);
    const incoming = edges.find((e) => e.to === id);
    const outgoing = edges.find((e) => e.from === id);
    let nextEdges = edges.filter((e) => e.from !== id && e.to !== id);
    if (incoming && outgoing && !nextEdges.some((e) => e.from === incoming.from && e.to === outgoing.to)) nextEdges = [...nextEdges, { from: incoming.from, to: outgoing.to }];
    mutateGraph(nextNodes, nextEdges);
    if (selectedId === id) setSelectedId(null);
    if (connectFrom === id) setConnectFrom(null);
    setMessage(`${t('flows.graph_editor.node_deleted', { id })} ${t('flows.graph_editor.node_deleted_undo_hint')}`);
    // The deleted node (keyboard path) or the inspector delete button
    // unmounts, which would drop focus on <body>. Land focus on the
    // canvas instead so keyboard users stay in the graph (Ctrl+Z undo
    // is handled on the canvas itself; Tab reaches the remaining nodes).
    requestAnimationFrame(() => canvasInnerRef.current?.focus?.());
  };

  const undoDeleteNode = () => {
    if (!lastDeleted) return;
    const restoredId = lastDeleted.selectedId;
    setNodes(lastDeleted.nodes); setEdges(lastDeleted.edges);
    setDryResult(null); setOffendingNode(null); markDirty();
    setSelectedId(lastDeleted.selectedId);
    setLastDeleted(null);
    setMessage(t('flows.graph_editor.node_restored'));
    // Undo unmounts the Undo button that had focus; return focus to the
    // restored node (canvas fallback when nothing was selected).
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const restoredEl = restoredId ? nodeRefs.current.get(restoredId) : null;
      if (restoredEl) restoredEl.focus?.(); else canvasInnerRef.current?.focus?.();
    }));
  };

  const patchNode = (id, patch) => {
    setNodes((ns) => ns.map((n) => (n.id === id ? { ...n, ...patch } : n)));
    markDirty();
  };
  const patchParams = (id, patch) => {
    const node = nodeById(id); if (!node) return;
    patchNode(id, { params: { ...node.params, ...patch } });
  };
  const changeKind = (node, kind) => {
    if (isGateNode(node) || isBoolOpNode(node) || isBoolOpKind(kind) || kind === 'gate') { setError(t('flows.graph_editor.bool_read_only')); return; }
    patchNode(node.id, { kind, params: withChannelIsDefault(defaultParams(kind), kind, channels) });
  };

  // -- Boolean group editing (inspector) -------------------------------
  // All edits go through the pure flowCatalog helpers, which mirror
  // the backend caps (or >= 2 children, not == 1, <= 3 leaves total,
  // depth <= 2); illegal edits are refused client-side with a hint
  // and never reach the graph payload.
  const boolLeafCap = catalog.limits?.max_conditions_per_rule ?? MAX_BOOL_LEAF_COUNT;
  const applyBoolEntry = (node, entry) => {
    if (!entry || !(boolEntryOp(entry) || isGateOp(entry.op || entry.kind))) return false;
    if (isGateNode(node)) {
      // Gate parity: editing a gate's children/op keeps kind 'gate'
      // (params.op carries and/or/not) instead of collapsing to a
      // bool-group kind; save-time compile maps or/not back.
      patchNode(node.id, { kind: 'gate', type: 'condition',
        params: { op: entry.op || entry.kind || boolEntryOp(entry), children: boolEntryChildren(entry) } });
      setError(''); setMessage('');
      return true;
    }
    patchNode(node.id, { kind: entry.op, type: 'condition',
      params: { op: entry.op, children: boolEntryChildren(entry) } });
    setError(''); setMessage('');
    return true;
  };
  const boolNodeEntry = (node) => ({ op: boolOpOf(node), children: [...boolChildren(node)] });
  const switchNodeBoolOp = (node, nextOp) => {
    if (isGateNode(node)) {
      const kids = [...boolChildren(node)];
      if (!gateChildCountValid(nextOp, kids.length) || !applyBoolEntry(node, { op: nextOp, children: kids })) {
        setError(nextOp === 'not'
          ? t('flows.graph_editor.bool_not_requires_one_child')
          : t('flows.graph_editor.gate_requires_two_inputs'));
      }
      return;
    }
    const entry = switchBoolOp(boolNodeEntry(node), nextOp);
    if (!entry || !applyBoolEntry(node, entry)) {
      setError(nextOp === 'not'
        ? t('flows.graph_editor.bool_not_requires_one_child')
        : t('flows.graph_editor.bool_or_requires_two_children'));
    }
  };
  const addNodeBoolChild = (node, kind) => {
    if (isGateNode(node) && boolOpOf(node) === 'and') {
      // AND gates share the OR add-child UI/caps, but the pure
      // addBoolChild helper only knows backend or-groups — append
      // locally under the same leaf-cap + depth rules.
      const cur = boolNodeEntry(node);
      const child = withChannelIsDefault(makeLeafEntry(kind), kind, channels);
      const next = { op: 'and', children: [...cur.children, child] };
      if (totalConditionLeafCount(nodes) >= boolLeafCap) {
        setError(t('flows.graph_editor.bool_leaf_cap_hint', { max: boolLeafCap })); return;
      }
      if (gateEntryDepth(next) > MAX_BOOL_GROUP_DEPTH) {
        setError(t('flows.graph_editor.bool_depth_hint', { max: MAX_BOOL_GROUP_DEPTH })); return;
      }
      if (!applyBoolEntry(node, next)) setError(t('flows.graph_editor.bool_op_illegal_hint'));
      return;
    }
    const entry = addBoolChild(boolNodeEntry(node), withChannelIsDefault(makeLeafEntry(kind), kind, channels),
      totalConditionLeafCount(nodes), boolLeafCap);
    if (!entry || !applyBoolEntry(node, entry)) {
      setError(totalConditionLeafCount(nodes) >= boolLeafCap
        ? t('flows.graph_editor.bool_leaf_cap_hint', { max: boolLeafCap })
        : t('flows.graph_editor.bool_op_illegal_hint'));
    }
  };
  const removeNodeBoolChild = (node, index) => {
    if (isGateNode(node) && boolOpOf(node) === 'and') {
      const cur = boolNodeEntry(node);
      if (!Number.isInteger(index) || index < 0 || index >= cur.children.length || cur.children.length - 1 < 2) {
        setError(t('flows.graph_editor.gate_requires_two_inputs')); return;
      }
      if (!applyBoolEntry(node, { op: 'and', children: cur.children.filter((_, i) => i !== index) })) {
        setError(t('flows.graph_editor.gate_requires_two_inputs'));
      }
      return;
    }
    const entry = removeBoolChild(boolNodeEntry(node), index);
    if (!entry || !applyBoolEntry(node, entry)) {
      setError(t('flows.graph_editor.bool_or_requires_two_children'));
    }
  };
  const toggleNodeBoolChildNot = (node, index) => {
    const cur = boolNodeEntry(node);
    const child = cur.children[index];
    if (!child) return;
    // child sits inside this group (depth 1); nested groups one more.
    const toggled = toggleNotEntry(child, 1);
    if (!toggled) { setError(t('flows.graph_editor.bool_depth_hint', { max: MAX_BOOL_GROUP_DEPTH })); return; }
    const children = cur.children.map((c, i) => (i === index ? toggled : c));
    if (!applyBoolEntry(node, { op: cur.op, children })) {
      setError(t('flows.graph_editor.bool_depth_hint', { max: MAX_BOOL_GROUP_DEPTH }));
    }
  };
  const patchBoolChild = (node, index, patch) => {
    const cur = boolNodeEntry(node);
    const child = cur.children[index];
    if (!child) return;
    const nextChild = (child.params && typeof child.params === 'object' && !Array.isArray(child.params))
      ? { ...child, params: { ...child.params, ...patch } }
      : { ...child, ...patch };
    const children = cur.children.map((c, i) => (i === index ? nextChild : c));
    applyBoolEntry(node, { op: cur.op, children });
  };
  // Toggle NOT on a standalone leaf node: wrap it as a not-group
  // node, or unwrap a not:true / sole-child not shape back to a leaf.
  const toggleLeafNot = (node) => {
    if (isBoolOpNode(node)) {
      const child = boolChildren(node)[0];
      if (boolOpOf(node) !== 'not' || !child) return;
      const leafParams = (child.params && typeof child.params === 'object' && !Array.isArray(child.params))
        ? child.params : Object.fromEntries(Object.entries(child).filter(([k]) => k !== 'kind'));
      patchNode(node.id, { kind: child.kind, params: leafParams });
      setError(''); setMessage('');
      return;
    }
    const leafEntry = { kind: node.kind, ...(node.params || {}) };
    const wrapped = toggleNotEntry(leafEntry, 0);
    if (!wrapped || wrapped.op !== 'not') {
      setError(t('flows.graph_editor.bool_depth_hint', { max: MAX_BOOL_GROUP_DEPTH })); return;
    }
    // Wrapping a leaf in NOT now lands as a NOT gate (same visual
    // as a loaded not group); unwrapping above returns the leaf.
    patchNode(node.id, { kind: 'gate', type: 'condition',
      params: { op: 'not', children: wrapped.children } });
    setError(''); setMessage('');
  };

  const onHandleClick = (nodeId, side) => {
    // Bool groups connect/disconnect as a single unit (like any
    // node); only per-child canvas manipulation stays impossible
    // because children are entries inside the group's params.
    if (side === 'out') { setConnectFrom(connectFrom === nodeId ? null : nodeId); return; }
    if (connectFrom && connectFrom !== nodeId) {
      setEdges((es) => (es.some((e) => e.from === connectFrom && e.to === nodeId)
        ? es : [...es, { from: connectFrom, to: nodeId }]));
      markDirty(); setMessage(t('flows.graph_editor.connection_created', { from: connectFrom, to: nodeId }));
    }
    setConnectFrom(null);
  };

  const onNodePointerDown = (e, node) => {
    if (e.target.closest('button')) return;
    const rect0 = canvasInnerRef.current?.getBoundingClientRect();
    const nodeEl = e.currentTarget;
    dragRef.current = {
      id: node.id,
      dx: rect0 ? e.clientX - rect0.left - nodeEl.offsetLeft : 0,
      dy: rect0 ? e.clientY - rect0.top - nodeEl.offsetTop : 0,
    };
    setSelectedId(node.id);
    const move = (ev) => {
      const d = dragRef.current; if (!d) return;
      const rect = canvasInnerRef.current?.getBoundingClientRect();
      if (!rect) return;
      const x = Math.max(0, ev.clientX - rect.left - d.dx);
      const y = Math.max(0, ev.clientY - rect.top - d.dy);
      setNodes((ns) => ns.map((n) => (n.id === d.id ? { ...n, position: { x, y } } : n)));
    };
    const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); if (dragRef.current) markDirty(); dragRef.current = null; };
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', up);
  };
  const canvasInnerRef = useRef(null);

  const onNodeKeyDown = (e, node) => {
    const step = e.shiftKey ? 48 : 12;
    const deltas = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
    if (deltas[e.key]) {
      e.preventDefault();
      const [dx, dy] = deltas[e.key];
      patchNode(node.id, { position: { x: Math.max(0, (node.position?.x || 0) + dx), y: Math.max(0, (node.position?.y || 0) + dy) } });
    } else if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'Z')) {
      e.preventDefault(); e.stopPropagation(); undoDeleteNode();
    } else if (e.key === 'Delete' || e.key === 'Backspace') {
      e.preventDefault(); removeNode(node.id);
    }
  };

  // Map a failed save/dry-run to a localized sentence naming the likely
  // node/field, highlight + select that node. A structured payload
  // node_id (if the API ever sends one) wins over the heuristic.
  const applySaveError = (e, fallbackKey) => {
    const parsed = parseFlowSaveError(e);
    let likely = parsed.nodeId
      ? { nodeId: parsed.nodeId, field: parsed.field }
      : findLikelyOffendingNode(nodes, parsed.code);
    if (likely?.nodeId && !nodes.some((n) => n.id === likely.nodeId)) likely = null;
    let sentence = localizeFlowSaveError(e, t, t(fallbackKey));
    if (likely?.nodeId) {
      const kind = nodes.find((n) => n.id === likely.nodeId)?.kind;
      sentence += likely.field
        ? ` ${t('flows.save_error_likely_node', { node: likely.nodeId, field: paramLabel(likely.field, kind) })}`
        : ` ${t('flows.save_error_likely_node_no_field', { node: likely.nodeId })}`;
      setOffendingNode(likely);
      setSelectedId(likely.nodeId);
    } else {
      setOffendingNode(null);
    }
    setError(sentence);
  };

  const saveGraph = async () => {
    setBusy('save'); setError(''); setMessage('');
    const compiledGraph = compileGateNodesForSave(applyChannelIsDefaultsToNodes(nodes, channels), edges);
    const payload = { ...cleanGraph(compiledGraph.nodes, compiledGraph.edges, catalog), cooldown_seconds: Math.max(0, parseInt(cooldown, 10) || 0) };
    // Existing rule: an empty name field means "keep current name"
    // (PUT treats a missing name as unchanged); a new draft sends the
    // empty name so the API surfaces its reason.
    payload.name = name.trim() || (ruleId ? undefined : '');
    try {
      const res = ruleId
        ? await axios.put(`${API_BASE_URL}/flows/${guildId}/${ruleId}/graph`, payload, FLOW_OPTS)
        : await axios.post(`${API_BASE_URL}/flows/${guildId}/graph/convert`, payload, FLOW_OPTS);
      const newId = res.data.rule?.id || ruleId;
      if (newId) { setRuleId(String(newId)); onRuleChange?.(String(newId)); }
      setDirty(false); setOffendingNode(null);
      setMessage(ruleId ? t('flows.graph_editor.saved_existing') : t('flows.graph_editor.saved_new'));
      await onAfterChange?.();
    } catch (e) {
      // Localized sentence naming the likely node/field (never the raw code).
      applySaveError(e, 'flows.graph_editor.error_save');
    }
    setBusy('');
  };

  const dryRun = async () => {
    if (!ruleId) { setError(t('flows.graph_editor.error_dry_run_save_first')); return; }
    setBusy('dry'); setError(''); setMessage('');
    try {
      const compiledDry = compileGateNodesForSave(applyChannelIsDefaultsToNodes(nodes, channels), edges);
      const res = await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/graph/dry-run`, { graph: cleanGraph(compiledDry.nodes, compiledDry.edges, catalog) }, FLOW_OPTS);
      setDryResult(res.data);
      await onAfterChange?.();
    } catch (e) {
      applySaveError(e, 'flows.graph_editor.error_dry_run');
    }
    setBusy('');
  };

  const tierOfKind = (kind) => (catalog.actions || []).find((a) => a.kind === kind)?.tier
    || (kind === INVOKE_COMMAND_KIND ? INVOKE_TIER : '');
  // Per-key tier for invoke_command (slowmode L1 vs rep_count L2);
  // every other action tiers by kind. Node labels, the graph tier
  // badge and the L2 note all read this, never the kind default.
  const actionTierOf = (node) => (node.kind === INVOKE_COMMAND_KIND
    ? (invokeTierOf(node.params?.flow_command_key || 'rep_count', catalog) || tierOfKind(node.kind))
    : tierOfKind(node.kind));
  // Palette actions: live catalog kinds, plus known kinds the loaded
  // catalog does not advertise (fallback catalog included) rendered
  // disabled-with-reason instead of being hidden silently.
  const invokeAdvertised = catalogAdvertisesInvoke(catalog);
  const paletteActions = actionPaletteEntries(catalog);
  const graphTier = nodes.filter((n) => n.type === 'action').reduce((acc, n) => {
    const t = actionTierOf(n);
    return (t === 'L2' || acc === 'L2') ? 'L2' : (t === 'L1' || acc === 'L1' ? 'L1' : (t || acc));
  }, '');
  const gatingWarnings = triggerGatingWarnings(nodes);
  const switchTriggerTo = (requiredKind) => {
    const triggerNode = nodes.find((n) => n.type === 'trigger');
    if (triggerNode) patchNode(triggerNode.id, { kind: requiredKind, params: {} });
  };

  const enableBlockedReason = !ruleId ? t('flows.graph_editor.enable_blocked_save_first')
    : dirty ? t('flows.graph_editor.enable_blocked_dirty')
    : locked ? (killSwitchGlobal ? t('flows.graph_editor.enable_blocked_kill_switch') : t('flows.graph_editor.enable_blocked_suspended'))
    : (rule && rule.tier !== 'L0' && !(rule.dry_run_count > 0)) ? t('flows.graph_editor.enable_blocked_dry_run')
    : '';

  const postEnable = async (l0Bypass) => {
    setBusy('enable'); setError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/enable`, l0Bypass ? { l0_bypass: true } : {}, FLOW_OPTS);
      setMessage(t('flows.graph_editor.rule_enabled'));
      await onAfterChange?.();
    } catch (e) {
      // Enable path: l2_self_approval_denied gets the localized sentence.
      if (parseFlowSaveError(e).code === 'l2_self_approval_denied') {
        setError(localizeFlowSaveError(e, t, t('flows.graph_editor.error_enable')));
      } else {
        setError(getRequestError(e, t('flows.graph_editor.error_enable')));
      }
    }
    setBusy('');
  };
  const handleEnable = async () => {
    if (rule?.tier === 'L0' && !(rule.dry_run_count > 0)) {
      if (!window.confirm(t('flows.graph_editor.confirm_enable_bypass', { name: rule.name || name }))) return;
      await postEnable(true); return;
    }
    await postEnable(false);
  };
  const handleDisable = async () => {
    setBusy('enable'); setError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/disable`, {}, FLOW_OPTS);
      setMessage(t('flows.graph_editor.rule_disabled'));
      await onAfterChange?.();
    } catch (e) { setError(getRequestError(e, t('flows.graph_editor.error_disable'))); }
    setBusy('');
  };

  const switchRule = (id) => {
    onRuleChange?.(id || null);
    if (!id) {
      setRuleId(null); setName(''); setCooldown(0); setSource('');
      const g = blankGraph(); setNodes(g.nodes); setEdges(g.edges); setSelectedId('trigger');
      setDirty(false); setDryResult(null); setOffendingNode(null); setError(''); setMessage('');
      return;
    }
    setRuleId(id); loadRule(id);
  };

  const inputStyle = { width: '100%', padding: '9px 11px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px' };
  const smallBtn = { display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '6px 11px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: '#ffffff', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '13px' };

  const boolOpOf = (node) => {
    if (!node) return null;
    const gateOp = gateOpOf(node);
    if (gateOp) return gateOp;
    return isBoolOpKind(node.kind) ? node.kind : (isBoolOpKind(node.params?.op) ? node.params.op : null);
  };
  const gateLabel = (op) => (GATE_LABEL_KEYS[op] ? t(GATE_LABEL_KEYS[op]) : op);
  const boolChildren = (node) => (Array.isArray(node.params?.children) ? node.params.children : []);
  // Flat child summary for the grouped read-only view (D4): kind only,
  // never a nested editable tree.
  const childSummary = (c) => {
    if (!c || typeof c !== 'object') return String(c ?? '—');
    if (isBoolOpKind(c.op) || isBoolOpKind(c.kind)) {
      const kids = c.children || c.params?.children || [];
      const inner = kids.map((k) => childSummary(k)).filter(Boolean).join(' · ');
      return `${boolOpLabel(c.op || c.kind)} (${kids.length})${inner ? `: ${inner}` : ''}`;
    }
    const summary = leafParamSummary(c);
    const base = conditionLabel(c.kind);
    return summary ? `${base} (${summary})` : base;
  };
  const boolOpLabel = (op) => (!(op in CONDITION_LABEL_KEYS) ? op : t(CONDITION_LABEL_KEYS[op]));
  const nodeLabel = (node) => {
    if (node.type === 'condition' && isGateNode(node)) {
      return `${gateLabel(gateOpOf(node))} · ${gateChildrenOf(node).length}`;
    }
    if (node.type === 'condition' && isBoolOpNode(node)) {
      const op = node.params?.op || node.kind;
      return `${boolOpLabel(op)} · ${boolChildren(node).length}`;
    }
    const base = kindLabelForType(node.type, node.kind);
    return node.type === 'action' && actionTierOf(node) ? `${base} [${actionTierOf(node)}]` : base;
  };
  // Compact one-line parameter summary for canvas node faces, so the
  // values that matter (channel, keyword/literal, emoji, message text,
  // role/actor) are visible before selecting a node. Text only from
  // already-loaded props (roles/channels/members) — no new fetches;
  // unresolved ids fall back to the raw id. Long text is truncated
  // with an ellipsis. Bool-op nodes keep their childSummary line.
  const faceText = (v, max = 32) => {
    const s = String(v ?? '').replace(/\s+/g, ' ').trim();
    return s.length > max ? `${s.slice(0, max - 1)}…` : s;
  };
  const nodeFaceSummary = (node) => {
    if (!node || isBoolOpNode(node)) return '';
    const p = node.params || {};
    // flow22 faces: attachment presence has no params to list, and the
    // hour window reads as a clock range instead of raw param keys.
    // (Length/member-count/account-age use the generic param loop.)
    if (node.kind === 'content_has_attachment') {
      return t('flows.graph_editor.condition_content_has_attachment_hint');
    }
    if (node.kind === 'hour_in_window'
      && p.start_hour !== undefined && p.start_hour !== null && p.start_hour !== ''
      && p.end_hour !== undefined && p.end_hour !== null && p.end_hour !== '') {
      const pad = (v) => String(v).padStart(2, '0');
      return t('flows.graph_editor.hour_window_face', { start: pad(p.start_hour), end: pad(p.end_hour) });
    }
    const parts = [];
    for (const key of (PARAM_KEYS[node.kind] || [])) {
      if (key === 'op' || key === 'children' || key === 'flow_args') continue;
      const v = p[key];
      if (v === undefined || v === null || v === '') continue;
      if (key === 'channel_id') {
        const ch = (channels || []).find((c) => String(c.id) === String(v));
        parts.push(ch ? `#${ch.name}` : faceText(v));
      } else if (key === 'role_id') {
        const r = (roles || []).find((x) => String(x.id) === String(v));
        parts.push(r ? `@${r.name}` : faceText(v));
      } else if (key === 'actor_id') {
        const m = memberOptions.find((x) => String(x.id) === String(v));
        parts.push(m ? `@${m.name}` : faceText(v));
      } else if (key === 'emoji') {
        parts.push(faceText(v, 8));
      } else if (key === 'template' || key === 'literal' || key === 'title' || key === 'footer') {
        parts.push(`${paramLabel(key, node.kind)}: ${faceText(v)}`);
      } else if (key === 'flow_command_key') {
        parts.push(faceText(v));
      } else {
        parts.push(`${paramLabel(key, node.kind)}: ${faceText(v)}`);
      }
    }
    return parts.join(' · ');
  };

  const renderParamField = (node, key) => {
    const value = node.params?.[key];
    const label = paramLabel(key, node.kind);
    if (key === 'actor_id') {
      // Member picker: debounced server search (q, limit 50, offset 0)
      // over GET /discord-members in paged envelope mode, storing only
      // the snowflake in actor_id; load-more appends the next page
      // deduped by id until matched is exhausted. The manual snowflake
      // input stays below as fallback (stale/short list, member who
      // left). When no guildId is wired in, the bare-list prop remains
      // the source (visibleActorMembers fallback). An empty/failed list
      // says so explicitly instead of silently degrading.
      const search = searchForNode(node.id);
      const pageForNode = actorPage.nodeId === node.id ? actorPage : null;
      const filtered = visibleActorMembers({
        members: pageForNode?.members || [],
        serverQ: pageForNode ? pageForNode.q : null,
        query: search.query,
        fallback: memberOptions,
        failed: !!pageForNode?.failed,
      });
      const chosen = [...(pageForNode?.members || []), ...memberOptions].find((m) => String(m.id) === String(value || ''));
      const pickActor = (m) => {
        patchParams(node.id, { actor_id: m.id });
        setActorSearch({ nodeId: node.id, query: '', open: false });
      };
      const canLoadMore = !!pageForNode && !pageForNode.failed && pageForNode.hasMore && String(pageForNode.q || '').trim() === String(search.query || '').trim();
      return (
        <span style={{ display: 'grid', gap: '6px' }}>
          {memberOptions.length > 0 || guildId || pageForNode ? (
            <>
              <input
                style={inputStyle} type="text" autoComplete="off"
                value={search.query}
                placeholder={t('flows.graph_editor.actor_search_placeholder')}
                aria-label={label}
                onFocus={() => setActorSearch({ nodeId: node.id, query: search.query, open: true })}
                onChange={(e) => setActorSearch({ nodeId: node.id, query: e.target.value, open: true })}
                onKeyDown={(e) => {
                  if (e.key === 'Escape') setActorSearch({ nodeId: node.id, query: search.query, open: false });
                  else if (e.key === 'Enter' && filtered[0]) { e.preventDefault(); pickActor(filtered[0]); }
                }}
              />
              {search.open && (
                <div role="listbox" aria-label={label} style={{ maxHeight: '160px', overflowY: 'auto', border: '1px solid var(--panel-border)', borderRadius: '8px', background: '#ffffff' }}>
                  {filtered.length === 0 ? (
                    <div style={{ padding: '8px 10px', color: 'var(--text-muted)', fontSize: '0.85rem' }}>{t('pages.panelauth.no_results')}</div>
                  ) : filtered.map((m) => (
                    <button
                      key={m.id} type="button" role="option"
                      aria-selected={String(value || '') === String(m.id)}
                      onClick={() => pickActor(m)}
                      style={{ display: 'flex', width: '100%', justifyContent: 'space-between', gap: '8px', padding: '7px 10px', background: String(value || '') === String(m.id) ? 'rgba(17,21,8,0.08)' : 'transparent', border: 'none', borderBottom: '1px solid rgba(17,21,8,0.04)', color: 'var(--text-primary)', cursor: 'pointer', textAlign: 'left', fontSize: '0.85rem' }}
                    >
                      <span>{m.name}</span><span style={{ color: 'var(--text-muted)', fontFamily: 'monospace' }}>{m.id}</span>
                    </button>
                  ))}
                  {canLoadMore && (
                    <button
                      type="button" disabled={pageForNode.loadingMore}
                      onClick={() => loadMoreActorMembers()}
                      style={{ display: 'flex', width: '100%', justifyContent: 'center', gap: '8px', padding: '7px 10px', background: 'transparent', border: 'none', borderTop: '1px solid rgba(17,21,8,0.08)', color: 'var(--text-primary)', cursor: pageForNode.loadingMore ? 'wait' : 'pointer', textAlign: 'center', fontSize: '0.85rem' }}
                    >{t('flows.graph_editor.actor_load_more')}</button>
                  )}
                </div>
              )}
              {chosen && <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>@{chosen.name}</span>}
              {pageForNode?.failed && memberOptions.length === 0 && <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.graph_editor.actor_members_unavailable')}</span>}
            </>
          ) : (
            <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.graph_editor.actor_members_unavailable')}</span>
          )}
          <input style={inputStyle} type="text" inputMode="numeric" pattern="[0-9]*" value={value ?? ''} placeholder={t('flows.graph_editor.actor_snowflake_placeholder')} onChange={(e) => patchParams(node.id, { actor_id: e.target.value.replace(/[^0-9]/g, '') })} aria-label={label} />
        </span>
      );
    }
    if (key === 'color' && node.kind === 'send_embed') return (
      <select style={inputStyle} value={value || 'red'} onChange={(e) => patchParams(node.id, { color: e.target.value })} aria-label={label}>
        {embedColorsOf(catalog).map((c) => <option key={c} value={c}>{c}</option>)}
      </select>
    );
    if (key === 'role_id') return (
      <select style={inputStyle} value={value || ''} onChange={(e) => patchParams(node.id, { role_id: e.target.value })} aria-label={label}>
        <option value="">{t('flows.graph_editor.param_role_select')}</option>
        {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
      </select>
    );
    if (key === 'channel_id') return (
      <select style={inputStyle} value={value || ''} onChange={(e) => patchParams(node.id, { channel_id: e.target.value })} aria-label={label}>
        {/* channel_is must be a concrete channel: the empty "event
            channel" option is dropped by cleanParams and then rejected,
            so it is not offered for that kind (first text channel is
            preselected when the node is created). */}
        {node.kind !== 'channel_is' && <option value="">{t('flows.graph_editor.param_channel_event')}</option>}
        {node.kind === 'channel_is' && <option value="">{t('flows.channel_select')}</option>}
        {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name}</option>)}
      </select>
    );
    if (key === 'template') {
      // send_embed descriptions cap at the embed limit (4096), not
      // the 2000-char template cap send_message uses.
      const maxChars = node.kind === 'send_embed'
        ? (catalog.limits?.embed_description_max_chars || EMBED_DESCRIPTION_MAX_CHARS)
        : (catalog.limits?.max_template_chars || 2000);
      return (
        <span style={{ display: 'grid', gap: '4px' }}>
          <textarea style={inputStyle} rows={3} maxLength={maxChars} value={value || ''} onChange={(e) => patchParams(node.id, { template: e.target.value })} aria-label={label} placeholder={t('flows.graph_editor.template_placeholder', { max: maxChars })} />
          {node.kind === 'send_embed' && (
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.graph_editor.embed_description_hint', { max: maxChars })}</span>
          )}
        </span>
      );
    }
    if (key === 'literal') {
      const maxLiteral = catalog.limits?.content_literal_max_chars || CONTENT_LITERAL_MAX_CHARS;
      return (
        <input style={inputStyle} type="text" maxLength={maxLiteral} value={value || ''}
          onChange={(e) => patchParams(node.id, { literal: e.target.value })}
          aria-label={label} placeholder={t('flows.graph_editor.param_literal_hint', { max: maxLiteral })} />
      );
    }
    if (key === 'flow_command_key') {
      const entries = invokeRegistryEntries(catalog);
      const options = entries.some((e) => e.key === value) ? entries
        : [{ key: value || 'rep_count', enabled: true }, ...entries];
      const keyLabel = (entryKey) => (entryKey === 'rep_count'
        ? t('flows.graph_editor.invoke_key_rep_count')
        : entryKey === 'slowmode'
          ? t('flows.graph_editor.invoke_key_slowmode')
          : entryKey);
      return (
        <select style={inputStyle} value={value || 'rep_count'}
          onChange={(e) => patchParams(node.id, {
            flow_command_key: e.target.value,
            flow_args: invokeArgDefaults(e.target.value, catalog),
          })} aria-label={label}>
          {options.map((entry) => (
            <option key={entry.key} value={entry.key} disabled={!entry.enabled}>
              {entry.enabled
                ? keyLabel(entry.key)
                : t('flows.graph_editor.invoke_key_disabled_reason', { key: entry.key })}
            </option>
          ))}
        </select>
      );
    }
    if (key === 'flow_args') {
      const args = (value && typeof value === 'object') ? value : {};
      const commandKey = node.params?.flow_command_key || 'rep_count';
      const schema = effectiveInvokeArgSchema(commandKey, catalog);
      if (!schema) {
        // Key declared nowhere: render its stored argv losslessly
        // instead of stripping/inventing fields.
        const entries = Object.entries(args);
        return (
          <span style={{ display: 'grid', gap: '6px' }}>
            {entries.length === 0 && (
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.graph_editor.invoke_args_unknown_key')}</span>
            )}
            {entries.map(([argKey, argValue]) => (
              <label key={argKey} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                {paramLabel(argKey)}
                <input style={inputStyle} type={NUMERIC_PARAM_KEYS.has(argKey) ? 'number' : 'text'}
                  value={argValue ?? ''}
                  onChange={(e) => patchParams(node.id, { flow_args: { ...args, [argKey]: e.target.value } })}
                  aria-label={paramLabel(argKey)} />
              </label>
            ))}
          </span>
        );
      }
      return (
        <span style={{ display: 'grid', gap: '6px' }}>
          {Object.entries(schema).map(([argKey, spec]) => (spec.type === 'int' ? (
            <label key={argKey} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
              {paramLabel(argKey)}
              <input style={inputStyle} type="number"
                min={spec.min ?? 0} max={spec.max ?? catalog.limits?.slowmode_max_seconds}
                value={args[argKey] ?? ''}
                onChange={(e) => patchParams(node.id, { flow_args: { ...args, [argKey]: e.target.value } })}
                aria-label={paramLabel(argKey)} />
              {spec.max != null && (
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  {t('flows.graph_editor.param_range_hint', { min: spec.min ?? 0, max: spec.max })}
                  {spec.required ? ` · ${t('flows.graph_editor.param_required_hint')}` : ''}
                </span>
              )}
            </label>
          ) : (
            <label key={argKey} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
              {paramLabel(argKey)}
              <select style={inputStyle} value={args[argKey] || spec.default}
                onChange={(e) => patchParams(node.id, { flow_args: { ...args, [argKey]: e.target.value } })}
                aria-label={paramLabel(argKey)}>
                {(spec.enum || []).map((opt) => (
                  <option key={opt} value={opt}>
                    {t(`flows.graph_editor.invoke_arg_${argKey}_${opt}`)}
                  </option>
                ))}
              </select>
            </label>
          )))}
          {!invokeAdvertised && (
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              {t('flows.graph_editor.invoke_disabled_backend')}
            </span>
          )}
        </span>
      );
    }
    if (node.kind === 'hour_in_window' && (key === 'start_hour' || key === 'end_hour')) {
      // Hour selects (0..23) keep invalid values un-enterable; the
      // overnight hint lives in the inspector (it needs both params).
      return (
        <select style={inputStyle} value={value ?? ''} onChange={(e) => patchParams(node.id, { [key]: e.target.value })} aria-label={label}>
          {Array.from({ length: HOUR_MAX - HOUR_MIN + 1 }, (_, i) => HOUR_MIN + i).map((h) => (
            <option key={h} value={h}>{String(h).padStart(2, '0')}:00</option>
          ))}
        </select>
      );
    }
    const numeric = NUMERIC_PARAM_KEYS.has(key);
    const range = numeric ? paramRange(node.kind, key, catalog) : undefined;
    const embedMax = node.kind === 'send_embed' && key === 'title'
      ? (catalog.limits?.embed_title_max_chars || EMBED_TITLE_MAX_CHARS)
      : node.kind === 'send_embed' && key === 'footer'
        ? (catalog.limits?.embed_footer_max_chars || EMBED_FOOTER_MAX_CHARS)
        : undefined;
    return (
      <span style={{ display: 'grid', gap: '4px' }}>
        <input style={inputStyle} type={numeric ? 'number' : 'text'}
          min={numeric ? (range?.[0] ?? 0) : undefined} max={numeric ? range?.[1] : undefined}
          maxLength={embedMax}
          placeholder={key === 'emoji' ? t('flows.emoji_hint') : undefined}
          value={value ?? ''} onChange={(e) => patchParams(node.id, { [key]: e.target.value })} aria-label={label} />
        {key === 'emoji' && (
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.emoji_hint')}</span>
        )}
        {range && (
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            {range[1] == null
              ? t('flows.graph_editor.param_at_least_hint', { min: range[0] })
              : t('flows.graph_editor.param_range_hint', { min: range[0], max: range[1] })}
          </span>
        )}
      </span>
    );
  };

  // Param field for a leaf entry inside a bool group (rule-shaped
  // child: params inline, or graph-shaped under child.params).
  const renderBoolChildField = (node, childIndex, child, key) => {
    const params = (child.params && typeof child.params === 'object' && !Array.isArray(child.params))
      ? child.params : child;
    const value = params[key];
    const label = paramLabel(key, child.kind);
    const apply = (patch) => patchBoolChild(node, childIndex, patch);
    if (key === 'role_id') return (
      <select style={inputStyle} value={value || ''} onChange={(e) => apply({ role_id: e.target.value })} aria-label={label}>
        <option value="">{t('flows.graph_editor.param_role_select')}</option>
        {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
      </select>
    );
    if (key === 'channel_id') return (
      <select style={inputStyle} value={value || ''} onChange={(e) => apply({ channel_id: e.target.value })} aria-label={label}>
        {child.kind !== 'channel_is' && <option value="">{t('flows.graph_editor.param_channel_event')}</option>}
        {child.kind === 'channel_is' && <option value="">{t('flows.channel_select')}</option>}
        {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name}</option>)}
      </select>
    );
    if (key === 'actor_id') return (
      <span style={{ display: 'grid', gap: '6px' }}>
        {members.length > 0 && (
          <select style={inputStyle} value={(members.some((m) => String(m.id) === String(value || '')) ? value : '')} onChange={(e) => apply({ actor_id: e.target.value })} aria-label={label}>
            <option value="">{t('flows.graph_editor.actor_pick')}</option>
            {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        )}
        <input style={inputStyle} type="text" inputMode="numeric" pattern="[0-9]*" value={value ?? ''} placeholder={t('flows.graph_editor.actor_snowflake_placeholder')} onChange={(e) => apply({ actor_id: e.target.value.replace(/[^0-9]/g, '') })} aria-label={label} />
      </span>
    );
    const numeric = NUMERIC_PARAM_KEYS.has(key);
    const isLiteral = key === 'literal';
    return (
      <input style={inputStyle} type={numeric ? 'number' : 'text'}
        min={numeric ? (paramRange(child.kind, key, catalog)?.[0] ?? 0) : undefined}
        max={numeric ? paramRange(child.kind, key, catalog)?.[1] : undefined}
        maxLength={isLiteral ? (catalog.limits?.content_literal_max_chars || CONTENT_LITERAL_MAX_CHARS) : undefined}
        value={value ?? ''} onChange={(e) => apply({ [key]: e.target.value })} aria-label={label} />
    );
  };

  const CANVAS_W = 1800; const CANVAS_H = 560;
  // Palette drag path for logic gates (click path stays primary and
  // keyboard-creatable, like every other palette entry).
  const onCanvasDropGate = (e) => {
    const v = e.dataTransfer?.getData('text/plain') || '';
    if (v.startsWith('flow-gate:')) {
      e.preventDefault();
      addNode('condition', 'gate', v.slice('flow-gate:'.length));
    }
  };

  return (
    <div style={{ display: 'grid', gap: '14px' }}>
      <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
        <select id="flow-editor-rule-select" style={{ ...inputStyle, maxWidth: '300px' }} value={ruleId || ''} onChange={(e) => switchRule(e.target.value)} aria-label={t('flows.graph_editor.rule_select_aria')}>
          <option value="">{t('flows.graph_editor.new_flow_draft')}</option>
          {(rules || []).map((r) => <option key={r.id} value={r.id}>{r.name || r.id} — {r.state}</option>)}
        </select>
        <input style={{ ...inputStyle, maxWidth: '280px' }} placeholder={t('flows.graph_editor.rule_name')} value={name} onChange={(e) => { setName(e.target.value); markDirty(); }} aria-label={t('flows.graph_editor.rule_name')} />
        <input style={{ ...inputStyle, maxWidth: '150px' }} type="number" min="0" max="86400" placeholder={t('flows.graph_editor.cooldown_placeholder')} value={cooldown} onChange={(e) => { setCooldown(e.target.value); markDirty(); }} aria-label={t('flows.graph_editor.cooldown_aria')} />
        {graphTier && <span style={{ background: '#475569', color: '#fff', borderRadius: '999px', padding: '2px 10px', fontSize: '12px', fontWeight: 600 }}>{t('flows.graph_editor.tier_badge', { tier: graphTier })}</span>}
        {dirty && <span style={{ color: '#b45309', fontSize: '13px' }}>{t('flows.graph_editor.unsaved_changes')}</span>}
        {source && <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{source === 'stored' ? t('flows.graph_editor.source_stored') : t('flows.graph_editor.source_generated')}</span>}
      </div>

      {locked && (
        <p style={{ margin: 0, fontSize: '13px', color: '#b45309', display: 'flex', gap: '6px', alignItems: 'center' }} role="alert">
          <Lock size={14} /> {killSwitchGlobal ? t('flows.graph_editor.locked_kill_switch') : t('flows.graph_editor.locked_suspended')}
        </p>
      )}
      {error && <div style={{ color: '#b91c1c' }} role="alert">{error}</div>}
      {/* Live region is pre-mounted (always in the DOM) so a message set
          in the same render as its text is reliably announced; the Undo
          button inside it only appears while an undo is available. */}
      <div style={{ color: '#15803d', fontSize: '13px', display: 'flex', gap: '8px', alignItems: 'center' }} role="status" aria-live="polite"><span>{message}</span></div>
      {connectFrom && <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}><Link2 size={14} /> {t('flows.graph_editor.connect_from_hint', { id: connectFrom })}</p>}
      {/* Trigger gating is a graph-level warning (all leaves, bool
          groups included), shown regardless of selection so it does
          not vanish when the user clicks the trigger to change it. */}
      {gatingWarnings.map((w) => (
        <div key={w.code} role="alert" style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center', border: '1px solid #f59e0b', background: '#fffbeb', color: '#92400e', borderRadius: '10px', padding: '10px 12px', fontSize: '13px' }}>
          <span>
            {w.code === 'voice_requires_voice_leave'
              ? t('flows.graph_editor.gating_voice_requires_voice_leave')
              : w.code === 'content_requires_message_created'
                ? t('flows.graph_editor.content_condition_requires_message_created')
                : t('flows.graph_editor.gating_burst_requires_message_created')}
          </span>
          <button type="button" onClick={() => switchTriggerTo(w.requiredTrigger)} style={{ ...smallBtn, padding: '4px 10px', fontSize: '12px' }}>
            {t('flows.graph_editor.gating_switch_trigger', { trigger: eventLabel(w.requiredTrigger) })}
          </button>
        </div>
      ))}

      <div style={{ display: 'flex', gap: '18px', flexWrap: 'wrap', alignItems: 'flex-start' }}>
        <div style={{ display: 'grid', gap: '14px', flex: '1 1 640px', minWidth: 0 }}>
          <div aria-label={t('flows.graph_editor.palette_aria')} style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '12px', display: 'flex', gap: '14px', flexWrap: 'wrap' }}>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.trigger }}>{t('flows.graph_editor.type_trigger')}</strong>
              {(catalog.events || []).map((ev) => (
                <button key={ev} type="button" onClick={() => addNode('trigger', ev)} style={smallBtn} title={t('flows.graph_editor.add_from_palette_title')}><Plus size={13} /> {eventLabel(ev)}</button>
              ))}
            </div>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.condition }}>{t('flows.graph_editor.conditions_heading', { max: catalog.limits?.max_conditions_per_rule ?? 3 })}</strong>
              {conditionPaletteEntries(catalog).map((entry) => {
                const gated = gatingWarnings.some(
                  (w) => w.code === 'burst_requires_message_created' && entry.kind === 'msg_burst',
                ) || gatingWarnings.some(
                  (w) => w.code === 'content_requires_message_created'
                    && CONTENT_CONDITION_KINDS.includes(entry.kind),
                ) || gatingWarnings.some(
                  (w) => w.code === 'voice_requires_voice_leave'
                    && (entry.kind === 'voice_minutes_at_least' || entry.kind === 'stream_minutes_at_least'),
                );
                return (
                  <button key={entry.kind} type="button" disabled={entry.disabled}
                    onClick={() => addNode('condition', entry.kind)}
                    style={{ ...smallBtn, opacity: entry.disabled ? 0.55 : 1, cursor: entry.disabled ? 'not-allowed' : 'pointer' }}
                    title={entry.disabled ? t('flows.graph_editor.kind_disabled_reason') : undefined}>
                    <Plus size={13} /> {conditionLabel(entry.kind)}
                    {gated && <span aria-hidden="true" title={t('flows.graph_editor.gating_palette_hint')}>⚠</span>}
                    {entry.disabled && <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>— {t('flows.graph_editor.kind_disabled_reason')}</span>}
                  </button>
                );
              })}
            </div>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: GATE_COLOR }}>{t('flows.graph_editor.gate_section')}</strong>
              {GATE_OPS.map((op) => (
                <button key={op} type="button" draggable
                  onDragStart={(e) => { e.dataTransfer.setData('text/plain', `flow-gate:${op}`); }}
                  onClick={() => addNode('condition', 'gate', op)}
                  style={{ ...smallBtn, borderColor: GATE_COLOR }}
                  title={t('flows.graph_editor.add_from_palette_title')}>
                  <span aria-hidden="true" style={{ fontSize: '16px', fontWeight: 800, color: GATE_COLOR }}>{GATE_GLYPHS[op]}</span> {op.toUpperCase()} · {gateLabel(op)}
                  <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{t(GATE_DESC_KEYS[op])}</span>
                </button>
              ))}
            </div>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.action }}>{t('flows.graph_editor.actions_heading', { max: catalog.limits?.max_actions_per_rule ?? 3 })}</strong>
              {paletteActions.map((a) => {
                const reason = a.kind === INVOKE_COMMAND_KIND && !invokeAdvertised
                  ? t('flows.graph_editor.invoke_disabled_backend')
                  : t('flows.graph_editor.kind_disabled_reason');
                return (
                  <button key={a.kind} type="button" disabled={a.disabled}
                    onClick={() => addNode('action', a.kind)} style={{ ...smallBtn, opacity: a.disabled ? 0.55 : 1, cursor: a.disabled ? 'not-allowed' : 'pointer' }}
                    title={a.disabled ? reason : undefined}>
                    <Plus size={13} /> {actionLabel(a.kind)} <span style={{ color: 'var(--text-muted)' }}>({a.tier})</span>
                    {a.disabled && <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>— {reason}</span>}
                  </button>
                );
              })}
            </div>
          </div>

          <div style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', background: 'var(--card-bg, #ffffff)', overflow: 'auto' }}>
            <div ref={canvasInnerRef} className="flow-canvas" tabIndex={-1} onDragOver={(e) => e.preventDefault()} onDrop={onCanvasDropGate} onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'Z')) { e.preventDefault(); undoDeleteNode(); } }} style={{ position: 'relative', width: CANVAS_W, height: CANVAS_H }} role="application" aria-label={t('flows.graph_editor.canvas_aria')}>
              <svg width={CANVAS_W} height={CANVAS_H} style={{ position: 'absolute', inset: 0 }} aria-hidden="true">
                {edges.map((e, i) => {
                  const a = nodeById(e.from); const b = nodeById(e.to);
                  if (!a || !b) return null;
                  const x1 = (a.position?.x || 0) + NODE_W; const y1 = (a.position?.y || 0) + NODE_H / 2;
                  const x2 = b.position?.x || 0; const y2 = (b.position?.y || 0) + NODE_H / 2;
                  const mid = Math.max(40, Math.abs(x2 - x1) / 2);
                  return <path key={i} d={`M ${x1} ${y1} C ${x1 + mid} ${y1}, ${x2 - mid} ${y2}, ${x2} ${y2}`} stroke="#94a3b8" strokeWidth="2" fill="none" markerEnd="url(#flowArrow)" />;
                })}
                <defs><marker id="flowArrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="#94a3b8" /></marker></defs>
              </svg>
              {nodes.map((node) => {
                const gateOp = gateOpOf(node);
                const gateInvalid = !!gateOp && !gateChildCountValid(gateOp, gateChildrenOf(node).length);
                return (
                <div
                  key={node.id}
                  data-gate-op={gateOp || undefined}
                  ref={(el) => { if (el) nodeRefs.current.set(node.id, el); else nodeRefs.current.delete(node.id); }}
                  tabIndex={0}
                  role="group"
                  aria-label={t('flows.graph_editor.node_aria', { type: typeLabel(node.type), label: nodeLabel(node) })}
                  onPointerDown={(e) => onNodePointerDown(e, node)}
                  onKeyDown={(e) => onNodeKeyDown(e, node)}
                  onFocus={() => setSelectedId(node.id)}
                  style={{
                    position: 'absolute', left: node.position?.x || 0, top: node.position?.y || 0, width: NODE_W, minHeight: NODE_H,
                    border: `2px solid ${offendingNode?.nodeId === node.id || gateInvalid ? '#b91c1c' : (selectedId === node.id ? '#111827' : (gateOp ? GATE_COLOR : TYPE_COLORS[node.type]))}`, borderRadius: gateOp ? '12px' : '10px',
                    background: gateOp ? '#f5f3ff' : 'var(--card-bg, #ffffff)', padding: '10px 12px', cursor: 'grab', userSelect: 'none',
                    boxShadow: offendingNode?.nodeId === node.id || gateInvalid ? '0 0 0 2px rgba(185,28,28,0.35)' : (selectedId === node.id ? '0 0 0 2px rgba(88,101,242,0.35)' : 'none'),
                  }}
                >
                  <div style={{ fontSize: '11px', fontWeight: 700, color: TYPE_COLORS[node.type] }}>{typeLabel(node.type)} · {node.id}</div>
                  <div style={{ fontSize: '13px', fontWeight: 600, wordBreak: 'break-word' }}>{nodeLabel(node)}</div>
                  {gateOp && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
                      <span aria-hidden="true" style={{ fontSize: '30px', lineHeight: 1, fontWeight: 800, color: GATE_COLOR }}>{GATE_GLYPHS[gateOp]}</span>
                      <span style={{ fontSize: '12px', fontWeight: 700, color: GATE_COLOR }}>{gateOp.toUpperCase()}</span>
                      <span style={{ fontSize: '11px', color: gateInvalid ? '#b91c1c' : 'var(--text-muted)' }}>
                        {gateChildrenOf(node).length === 1
                          ? t('flows.graph_editor.gate_input_singular', { count: 1 })
                          : t('flows.graph_editor.gate_inputs', { count: gateChildrenOf(node).length })}
                      </span>
                    </div>
                  )}
                  {gateOp && gateInvalid && (
                    <div role="note" style={{ fontSize: '11px', color: '#b91c1c', marginTop: '4px', wordBreak: 'break-word' }}>
                      {gateOp === 'not' ? t('flows.graph_editor.bool_not_requires_one_child') : t('flows.graph_editor.gate_requires_two_inputs')}
                    </div>
                  )}
                  {isBoolOpNode(node) && <span style={{ marginLeft: '6px', background: '#7c3aed', color: '#fff', borderRadius: '999px', padding: '1px 8px', fontSize: '11px', fontWeight: 700 }}>{(node.params?.op || node.kind || '').toUpperCase()}</span>}
                  {(isBoolOpNode(node) || isGateNode(node)) && (
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px', wordBreak: 'break-word' }}>
                      {boolChildren(node).map((c, ci) => <span key={ci}>{ci > 0 ? ' · ' : ''}{childSummary(c)}</span>)}
                    </div>
                  )}
                  {!isBoolOpNode(node) && nodeFaceSummary(node) && (
                    <div title={nodeFaceSummary(node)} style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px', wordBreak: 'break-word' }}>
                      {nodeFaceSummary(node)}
                    </div>
                  )}
                  <button type="button" aria-label={t('flows.graph_editor.input_handle_aria', { id: node.id })} title={t('flows.graph_editor.input_handle_title')} onClick={(e) => { e.stopPropagation(); onHandleClick(node.id, 'in'); }}
                    style={{ position: 'absolute', left: -11, top: '50%', transform: 'translateY(-50%)', width: 20, height: 20, borderRadius: '50%', border: '2px solid #64748b', background: '#ffffff', cursor: 'pointer', padding: 0 }} />
                  <button type="button" aria-label={t('flows.graph_editor.output_handle_aria', { id: node.id })} title={t('flows.graph_editor.output_handle_title')} onClick={(e) => { e.stopPropagation(); onHandleClick(node.id, 'out'); }}
                    style={{ position: 'absolute', right: -11, top: '50%', transform: 'translateY(-50%)', width: 20, height: 20, borderRadius: '50%', border: `2px solid ${connectFrom === node.id ? '#5865F2' : '#64748b'}`, background: connectFrom === node.id ? '#5865F2' : '#ffffff', cursor: 'pointer', padding: 0 }} />
                </div>
                );
              })}
              {nodes.length === 0 && <p style={{ padding: '20px', color: 'var(--text-muted)' }}>{t('flows.graph_editor.canvas_empty')}</p>}
            </div>
          </div>
          {lastDeleted && (
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <button type="button" onClick={undoDeleteNode} style={{ ...smallBtn, padding: '4px 12px', fontSize: '12px' }}>{t('flows.graph_editor.undo_delete')}</button>
              <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.graph_editor.node_deleted_undo_hint')}</span>
            </div>
          )}

          {edges.length > 0 && (
            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }} aria-label={t('flows.graph_editor.connections_aria')}>
              <strong style={{ fontSize: '13px' }}>{t('flows.graph_editor.connections_label')}</strong>
              {edges.map((e, i) => (
                <span key={i} style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', border: '1px solid var(--panel-border)', borderRadius: '999px', padding: '2px 6px 2px 10px', fontSize: '12px' }}>
                  {e.from} → {e.to}
                  <button type="button" onClick={() => { setEdges(edges.filter((_, idx) => idx !== i)); markDirty(); }} style={{ ...smallBtn, padding: '1px 5px', fontSize: '11px' }} aria-label={t('flows.graph_editor.remove_connection_aria', { from: e.from, to: e.to })} title={t('flows.graph_editor.remove_connection_title')}><X size={11} /></button>
                </span>
              ))}
            </div>
          )}

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
            <button type="button" disabled={busy === 'save' || busy === 'load'} onClick={saveGraph} style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '10px 18px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' }}>
              <Save size={16} /> {ruleId ? t('flows.graph_editor.save_graph') : t('flows.graph_editor.save_draft')}
            </button>
            <button type="button" disabled={busy === 'dry' || !ruleId} onClick={dryRun} style={smallBtn} title={!ruleId ? t('flows.graph_editor.preview_title_save_first') : t('flows.graph_editor.preview_title')}>
              <FlaskConical size={15} /> {t('flows.graph_editor.preview_button')}
            </button>
            {ruleId && rule?.state === 'enabled' ? (
              <button type="button" disabled={busy === 'enable'} onClick={handleDisable} style={{ ...smallBtn, borderColor: '#b91c1c', color: '#b91c1c' }}><Lock size={14} /> {t('flows.graph_editor.disable_button')}</button>
            ) : (
              <>
                <button type="button" disabled={busy === 'enable' || !!enableBlockedReason || !ruleId} onClick={handleEnable} style={smallBtn} title={enableBlockedReason || t('flows.graph_editor.enable_title')}>
                  <Play size={14} /> {t('flows.graph_editor.enable_button')}
                </button>
                {enableBlockedReason && ruleId && <span style={{ color: 'var(--text-muted)', fontSize: '12px', display: 'inline-flex', gap: '5px', alignItems: 'center' }}><Lock size={13} /> {enableBlockedReason}</span>}
              </>
            )}
          </div>
          {(graphTier === 'L2' || rule?.tier === 'L2') && (
            <div style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '10px 12px' }}>
              <strong style={{ fontSize: '13px' }}>{t('flows.l2_explainer_title')}</strong>
              <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.l2_explainer_body', { tier: graphTier || rule?.tier || 'L2' })}</p>
            </div>
          )}
          {ruleId && rule?.state === 'enabled' && (
            <p style={{ margin: 0, color: '#b45309', fontSize: '13px' }} role="alert">{t('flows.graph_editor.edit_enabled_warning')}</p>
          )}
          <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
{t('flows.graph_editor.footer_note')}
          </p>

          {dryResult && (
            <div style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '14px' }} role="status">
              <strong style={{ display: 'flex', gap: '8px', alignItems: 'center' }}><FlaskConical size={17} /> {t('flows.graph_editor.dry_result_title')}</strong>
              <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
                {t('flows.graph_editor.dry_result_line', { ceiling: String(dryResult.ceiling_verified), applied: String(dryResult.graph_applied) })}
                {dryResult.kill_switch_global ? t('flows.graph_editor.dry_blocked_kill_switch') : ''}
                {dryResult.guild_suspended ? t('flows.graph_editor.dry_blocked_suspended') : ''}
              </p>
              <p style={{ color: 'var(--text-muted)', fontSize: '13px', margin: '4px 0' }}>{t('flows.dry_run_synthetic_note')}</p>
              <p style={{ color: 'var(--text-muted)', fontSize: '12px', margin: '4px 0' }}>{t('flows.dry_run_audit_note')}</p>
              {dryResult.message && (
                <p style={{ color: '#b45309', fontSize: '13px', margin: '4px 0' }}>{dryResult.message}</p>
              )}
              {(dryResult.decisions || []).length === 0
                ? <p style={{ color: 'var(--text-muted)' }}>{t('flows.graph_editor.dry_no_conditions')}</p>
                : (dryResult.decisions || []).map((d, i) => (
                  <p key={i} style={{ margin: '4px 0', fontSize: '13px' }}>
                    <strong>{actionLabel(d.action_kind) || '—'}</strong> [{d.action_tier || '—'}] → <span title={d.outcome || undefined}>{outcomeLabel(d.outcome)}</span>{d.message ? `: ${d.message}` : d.reason ? <> (<span title={d.reason}>{reasonLabel(d.reason)}</span>)</> : ''}{d.rendered ? `: “${d.rendered}”` : ''}
                  </p>
                ))}
            </div>
          )}
        </div>

        <aside aria-label={t('flows.graph_editor.inspector_aria')} style={{ flex: '1 1 280px', maxWidth: '360px', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '14px', display: 'grid', gap: '10px', background: 'var(--card-bg, #ffffff)' }}>
          <strong style={{ display: 'flex', gap: '8px', alignItems: 'center' }}><Workflow size={17} /> {t('flows.graph_editor.inspector_title')}</strong>
          {!selected ? (
            <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{t('flows.graph_editor.inspector_empty')}</p>
          ) : (
            <>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{typeLabel(selected.type)} · <code>{selected.id}</code></span>
              <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>{t('flows.graph_editor.kind_label')}
                <select style={inputStyle} disabled={!!boolOpOf(selected)} value={selected.kind} onChange={(e) => changeKind(selected, e.target.value)} aria-label={t('flows.graph_editor.node_kind_aria')}>
                  {(() => {
                    // Always include the node's current kind so the
                    // select never lies (bool ops, aliases, and kinds
                    // missing from a fallback catalog included).
                    const base = selected.type === 'trigger'
                      ? (catalog.events || []).map((k) => ({ kind: k, disabled: false }))
                      : selected.type === 'condition'
                        ? conditionPaletteEntries(catalog)
                          .filter((e) => !e.disabled || e.kind === selected.kind)
                          .map((e) => ({ kind: e.kind, disabled: e.disabled && e.kind !== selected.kind }))
                        : paletteActions.map((a) => ({ kind: a.kind, disabled: a.disabled && a.kind !== selected.kind }));
                    const options = base.some((o) => o.kind === selected.kind)
                      ? base : [{ kind: selected.kind, disabled: false }, ...base];
                    return options.map((o) => (
                      <option key={o.kind} value={o.kind} disabled={o.disabled}>
                        {kindLabelForType(selected.type, o.kind)}{o.disabled ? ` — ${t('flows.graph_editor.kind_disabled_reason')}` : ''}
                      </option>
                    ));
                  })()}
                </select>
              </label>
              {selected.type === 'condition' && !boolOpOf(selected) && !advertisedKinds('condition').includes(selected.kind) && (
                <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{t('flows.graph_editor.kind_unavailable')}</p>
              )}
              {boolOpOf(selected) && (() => {
                const op = boolOpOf(selected);
                const entry = boolNodeEntry(selected);
                const kids = boolEntryChildren(entry);
                const totalLeaves = totalConditionLeafCount(nodes);
                const depth = boolEntryDepth(entry);
                const creatable = creatableConditionKinds(catalog);
                const addKind = creatable.includes(boolAddKind) ? boolAddKind : (creatable[0] || '');
                const atCap = totalLeaves >= boolLeafCap;
                const canAdd = (op === 'or' || (isGateNode(selected) && op === 'and')) && !atCap && !!addKind;
                return (
                  <div style={{ display: 'grid', gap: '8px' }}>
                    <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>{isGateNode(selected) ? t('flows.graph_editor.gate_op_label') : t('flows.graph_editor.bool_op_label')}
                      <select style={inputStyle} value={op} onChange={(e) => switchNodeBoolOp(selected, e.target.value)} aria-label={isGateNode(selected) ? t('flows.graph_editor.gate_op_label') : t('flows.graph_editor.bool_op_label')}>
                        {isGateNode(selected) && <option value="and" disabled={!gateChildCountValid('and', kids.length)}>{gateLabel('and')} ∧</option>}
                        <option value="or" disabled={isGateNode(selected) ? !gateChildCountValid('or', kids.length) : !canSwitchBoolOp(entry, 'or')}>{boolOpLabel('or')}</option>
                        <option value="not" disabled={isGateNode(selected) ? !gateChildCountValid('not', kids.length) : !canSwitchBoolOp(entry, 'not')}>{boolOpLabel('not')}</option>
                      </select>
                    </label>
                    {op === 'not' && kids.length === 1 && (
                      <button type="button" style={{ ...smallBtn, justifyContent: 'center' }} onClick={() => toggleLeafNot(selected)}>
                        {t('flows.graph_editor.bool_unwrap_not')}
                      </button>
                    )}
                    {op === 'not' && kids.length !== 1 && (
                      <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{t('flows.graph_editor.bool_not_requires_one_child')}</p>
                    )}
                    {isGateNode(selected) && !gateChildCountValid(op, kids.length) && (
                      <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{op === 'not' ? t('flows.graph_editor.bool_not_requires_one_child') : t('flows.graph_editor.gate_requires_two_inputs')}</p>
                    )}
                    <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }} role="note">
                      {t('flows.graph_editor.bool_leaf_count', { count: totalLeaves, max: boolLeafCap })}
                      {atCap ? ` ${t('flows.graph_editor.bool_leaf_cap_hint', { max: boolLeafCap })}` : ''}
                    </p>
                    {depth >= MAX_BOOL_GROUP_DEPTH && (
                      <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }} role="note">{t('flows.graph_editor.bool_depth_hint', { max: MAX_BOOL_GROUP_DEPTH })}</p>
                    )}
                    <strong style={{ fontSize: '12px' }}>{t('flows.graph_editor.bool_children')}</strong>
                    {kids.map((c, ci) => {
                      const cOp = boolEntryOp(c);
                      const cParams = (c.params && typeof c.params === 'object' && !Array.isArray(c.params)) ? c.params : c;
                      const leafKeys = !cOp ? (PARAM_KEYS[c.kind] || Object.keys(cParams).filter((k) => !['kind', 'type', 'params', 'not'].includes(k))) : [];
                      const canToggleNot = !cOp || cOp === 'not';
                      const canRemove = ((op === 'or') || (isGateNode(selected) && op === 'and')) && kids.length > 2;
                      return (
                        <div key={ci} style={{ display: 'grid', gap: '6px', fontSize: '12px', border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '8px' }}>
                          <span>{childSummary(c)}</span>
                          {!cOp && leafKeys.map((key) => (
                            <label key={key} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                              {paramLabel(key, c.kind)}
                              {renderBoolChildField(selected, ci, c, key)}
                            </label>
                          ))}
                          <span style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                            {canToggleNot && (
                              <button type="button" style={{ ...smallBtn, padding: '3px 9px', fontSize: '12px' }}
                                onClick={() => toggleNodeBoolChildNot(selected, ci)}
                                title={cOp === 'not' ? t('flows.graph_editor.bool_unwrap_not') : t('flows.graph_editor.bool_wrap_not')}>
                                {cOp === 'not' ? t('flows.graph_editor.bool_unwrap_not') : t('flows.graph_editor.bool_wrap_not')}
                              </button>
                            )}
                            <button type="button" style={{ ...smallBtn, padding: '3px 9px', fontSize: '12px', color: '#b91c1c', borderColor: '#fecaca', opacity: canRemove ? 1 : 0.5 }}
                              disabled={!canRemove}
                              title={canRemove ? undefined : (isGateNode(selected) ? t('flows.graph_editor.gate_requires_two_inputs') : t('flows.graph_editor.bool_or_requires_two_children'))}
                              onClick={() => removeNodeBoolChild(selected, ci)}
                              aria-label={t('flows.graph_editor.bool_remove_child')}>
                              <Trash2 size={12} /> {t('flows.graph_editor.bool_remove_child')}
                            </button>
                          </span>
                        </div>
                      );
                    })}
                    {((op === 'or') || (isGateNode(selected) && op === 'and')) && (
                      <div style={{ display: 'grid', gap: '6px' }}>
                        <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>{t('flows.graph_editor.kind_label')}
                          <select style={inputStyle} value={addKind} disabled={creatable.length === 0}
                            onChange={(e) => setBoolAddKind(e.target.value)} aria-label={t('flows.graph_editor.bool_add_child_kind_aria')}>
                            {creatable.map((k) => <option key={k} value={k}>{conditionLabel(k)}</option>)}
                          </select>
                        </label>
                        {creatable.length === 0 && (
                          <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{t('flows.graph_editor.kind_unavailable')}</p>
                        )}
                        <button type="button" style={{ ...smallBtn, justifyContent: 'center', opacity: canAdd ? 1 : 0.5 }}
                          disabled={!canAdd}
                          title={atCap ? t('flows.graph_editor.bool_leaf_cap_hint', { max: boolLeafCap }) : undefined}
                          onClick={() => addNodeBoolChild(selected, addKind)}>
                          <Plus size={14} /> {t('flows.graph_editor.bool_add_child')}
                        </button>
                        {atCap && (
                          <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{t('flows.graph_editor.bool_leaf_cap_hint', { max: boolLeafCap })}</p>
                        )}
                      </div>
                    )}
                    {op === 'not' && (
                      <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }} role="note">{t('flows.graph_editor.bool_not_requires_one_child')}</p>
                    )}
                  </div>
                );
              })()}
              {selected.kind === 'send_embed' && (
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }} role="note">{t('flows.graph_editor.embed_channel_hint')}</p>
              )}
              {['content_has_attachment', 'content_length_at_least', 'hour_in_window', 'member_count_at_least', 'account_age_days_at_least'].includes(selected.kind) && (
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }} role="note">
                  {t(`flows.graph_editor.condition_${selected.kind}_hint`)}
                </p>
              )}
              {selected.kind === 'hour_in_window'
                && Number.isFinite(Number(selected.params?.start_hour))
                && Number.isFinite(Number(selected.params?.end_hour))
                && Number(selected.params.end_hour) < Number(selected.params.start_hour) && (
                <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">
                  {t('flows.graph_editor.hour_window_overnight_hint')}
                </p>
              )}
              {!boolOpOf(selected) && (PARAM_KEYS[selected.kind] || []).map((key) => (
                <label key={key} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                  {paramLabel(key, selected.kind)}
                  {renderParamField(selected, key)}
                </label>
              ))}
              {/* Any params already stored on the node stay editable and
                  are never dropped by the inspector (lossless round-trip). */}
              {!boolOpOf(selected) && Object.keys(selected.params || {}).filter((k) => !(PARAM_KEYS[selected.kind] || []).includes(k)).map((key) => (
                <label key={key} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>{key}
                  {renderParamField(selected, key)}
                </label>
              ))}
              {(selected.kind === 'send_message' || selected.kind === 'send_embed') && (
                <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
                  <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.graph_editor.variables_label')}</span>
                  {(catalog.template_vars || []).map((v) => (
                    <button key={v} type="button" style={{ ...smallBtn, padding: '2px 8px', fontSize: '12px' }} onClick={() => patchParams(selected.id, { template: `${selected.params?.template || ''}{${v}}` })} title={t('flows.graph_editor.insert_var_title')}><code>{`{${v}}`}</code></button>
                  ))}
                </div>
              )}
              {selected.type === 'action' && actionTierOf(selected) === 'L2' && (
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.graph_editor.l2_note')}</p>
              )}
              {selected.type === 'condition' && !boolOpOf(selected) && (
                <button type="button" onClick={() => toggleLeafNot(selected)} style={{ ...smallBtn, justifyContent: 'center' }}
                  title={selected.params?.not === true ? t('flows.graph_editor.bool_unwrap_not') : t('flows.graph_editor.bool_wrap_not')}>
                  {selected.params?.not === true ? t('flows.graph_editor.bool_unwrap_not') : t('flows.graph_editor.bool_wrap_not')}
                </button>
              )}
              <button type="button" onClick={() => removeNode(selected.id)} style={{ ...smallBtn, color: '#b91c1c', borderColor: '#fecaca', justifyContent: 'center' }}>
                <Trash2 size={14} /> {t('flows.graph_editor.delete_node')}
              </button>
            </>
          )}
          {recentLoaded && ruleId && (
            <div style={{ display: 'grid', gap: '4px', borderTop: '1px solid var(--panel-border)', paddingTop: '10px' }}>
              <strong style={{ fontSize: '13px' }}>{t('flows.recent_executions_title')}</strong>
              {recentExecutionsForRule(recentExecutions, ruleId, 5).length === 0 ? (
                <p style={{ margin: 0, fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.recent_executions_empty')}</p>
              ) : (
                <ul style={{ margin: 0, paddingLeft: '16px', display: 'grid', gap: '2px' }}>
                  {recentExecutionsForRule(recentExecutions, ruleId, 5).map((ex) => (
                    <li key={ex.execution_id || `${ex.rule_id}-${ex.created_at}`} style={{ fontSize: '12px' }}>
                      <span style={{ color: 'var(--text-muted)' }}>{ex.created_at ? String(ex.created_at).replace('T', ' ').slice(0, 19) : '—'}</span>
                      {' · '}<span title={ex.outcome || undefined}>{outcomeLabel(ex.outcome)}</span>
                      {ex.action_kind ? ` · ${actionLabel(ex.action_kind)}` : ''}
                      {ex.reason_code ? <> · <span title={ex.reason_code}>{reasonLabel(ex.reason_code)}</span></> : ''}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
};

export default FlowGraphEditor;
