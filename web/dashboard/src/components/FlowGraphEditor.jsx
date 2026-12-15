import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { Workflow, Plus, Trash2, Play, Lock, FlaskConical, Save, X, Link2 } from 'lucide-react';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import {
  PARAM_KEYS, CONTENT_CONDITION_KINDS, CONTENT_LITERAL_MAX_CHARS,
  INVOKE_COMMAND_KIND, INVOKE_TIER, INVOKE_REGISTRY_V1, INVOKE_ARG_SCHEMAS,
  NUMERIC_PARAM_KEYS, embedColorsOf, isBoolOpKind, isBoolOpNode,
  creatableConditionKinds,
  defaultParams, cleanParams, catalogAdvertisesInvoke,
  normalizeMembers, filterMembers,
} from './flowCatalog.js';

// Visual flow editor (FLOW-WEB-N8N-UI). The API stays the authority:
// this component only edits a graph document and sends it through the
// graph endpoints (PUT /graph, POST /graph/convert, POST /graph/dry-run).
// All validation — linear-chain shape, param allowlists, caps, cycle
// check, dry-run-first enable, kill switches — is re-enforced
// server-side (§4.1 ceiling included); API 400 reasons are surfaced
// verbatim so the editor can never silently widen what the bot allows.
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
  actor_is: 'flows.graph_editor.condition_actor_is',
  msg_burst: 'flows.graph_editor.condition_msg_burst',
  voice_minutes_at_least: 'flows.graph_editor.condition_voice_minutes_at_least',
  stream_minutes_at_least: 'flows.graph_editor.condition_stream_minutes_at_least',
  or: 'flows.graph_editor.bool_or',
  not: 'flows.graph_editor.bool_not',
};
const EVENT_LABEL_KEYS = {
  level_up: 'flows.graph_editor.event_level_up',
  voice_join: 'flows.graph_editor.event_voice_join',
  voice_leave: 'flows.graph_editor.event_voice_leave',
  member_join: 'flows.graph_editor.event_member_join',
  message_created: 'flows.graph_editor.event_message_created',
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
  actor_id: 'flows.graph_editor.param_actor_id',
  count: 'flows.graph_editor.param_count',
  window_seconds: 'flows.graph_editor.param_window_seconds',
  title: 'flows.graph_editor.param_title',
  color: 'flows.graph_editor.param_color',
  footer: 'flows.graph_editor.param_footer',
};
const TYPE_COLORS = { trigger: '#2563eb', condition: '#d97706', action: '#16a34a' };
const TYPE_LABEL_KEYS = {
  trigger: 'flows.graph_editor.type_trigger',
  condition: 'flows.graph_editor.type_condition',
  action: 'flows.graph_editor.type_action',
};

const blankGraph = () => ({
  nodes: [
    { id: 'trigger', type: 'trigger', kind: 'level_up', params: {}, position: { x: 20, y: 180 } },
    { id: 'action1', type: 'action', kind: 'send_message', params: { template: '' }, position: { x: 320, y: 180 } },
  ],
  edges: [{ from: 'trigger', to: 'action1' }],
});
const cleanGraph = (nodes, edges) => ({
  nodes: nodes.map((n) => ({
    id: n.id, type: n.type, kind: n.kind, params: cleanParams(n.params, n.kind),
    position: { x: Math.round(n.position?.x || 0), y: Math.round(n.position?.y || 0) },
  })),
  edges: edges.map((e) => ({ from: e.from, to: e.to })),
});

const FlowGraphEditor = ({ guildId, catalog, rules, roles, channels, members = [], locked, killSwitchGlobal, guildSuspended, initialRuleId, initialDraftGraph, onRuleChange, onAfterChange }) => {
  const { t } = useLocale();
  // Preset fill arrives as initialDraftGraph: an unsaved draft for a
  // NEW rule (ruleId stays null so save goes through graph/convert
  // as a draft). It seeds initial state only — the parent remounts
  // this editor (key by preset nonce) per fill, and nothing reaches
  // the server until the user dry-runs/saves here.
  const draftNodes = initialDraftGraph?.graph?.nodes || [];
  const [ruleId, setRuleId] = useState(initialDraftGraph ? null : (initialRuleId || null));
  const [nodes, setNodes] = useState(draftNodes);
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
  // actor_is member picker (search-by-name over the members prop, which
  // FlowsPage fills from GET /discord-members/{guild}); the manual
  // snowflake input below it always remains as fallback. Search state is
  // keyed by node id so one node's query never leaks to another (and no
  // reset effect is needed when the inspected node changes).
  const [actorSearch, setActorSearch] = useState({ nodeId: null, query: '', open: false });
  const searchForNode = (id) => (actorSearch.nodeId === id ? actorSearch : { nodeId: id, query: '', open: false });
  const memberOptions = useMemo(() => normalizeMembers(members), [members]);
  const dragRef = useRef(null);
  const nodeRefs = useRef(new Map());
  const idCounter = useRef(1);
  const typeLabel = (type) => (TYPE_LABEL_KEYS[type] ? t(TYPE_LABEL_KEYS[type]) : type);
  const eventLabel = (kind) => (EVENT_LABEL_KEYS[kind] ? t(EVENT_LABEL_KEYS[kind]) : kind);
  const conditionLabel = (kind) => (CONDITION_LABEL_KEYS[kind] ? t(CONDITION_LABEL_KEYS[kind]) : kind);
  const actionLabel = (kind) => (ACTION_LABEL_KEYS[kind] ? t(ACTION_LABEL_KEYS[kind]) : kind);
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
    setBusy('load'); setError(''); setMessage(''); setDryResult(null);
    try {
      const res = await axios.get(`${API_BASE_URL}/flows/${guildId}/${id}/graph`, FLOW_OPTS);
      const g = res.data.graph || { nodes: [], edges: [] };
      setNodes(g.nodes || []); setEdges(g.edges || []);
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

  const markDirty = () => setDirty(true);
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
  const addNode = (type, kind) => {
    setError(''); setMessage(''); setLastDeleted(null);
    if (isBoolOpKind(kind)) { setError(t('flows.graph_editor.bool_read_only')); return; }
    if (type !== 'trigger' && !advertisedKinds(type).includes(kind)) {
      setError(t('flows.graph_editor.kind_unavailable')); return;
    }
    if (type === 'trigger') {
      const existing = nodes.find((n) => n.type === 'trigger');
      if (existing) { setSelectedId(existing.id); return; }
      const node = { id: 'trigger', type, kind, params: {}, position: { x: 20, y: 180 } };
      mutateGraph([...nodes, node], edges); setSelectedId(node.id); return;
    }
    const id = freshId(type === 'condition' ? 'condition' : 'action', nodes);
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
    const node = { id, type, kind, params: defaultParams(kind), position };
    mutateGraph([...nextNodes, node], nextEdges);
    setSelectedId(id);
  };

  const removeNode = (id) => {
    if (isBoolOpNode(nodeById(id))) { setError(t('flows.graph_editor.bool_read_only')); return; }
    setLastDeleted({ nodes, edges, selectedId });
    const nextNodes = nodes.filter((n) => n.id !== id);
    const incoming = edges.find((e) => e.to === id);
    const outgoing = edges.find((e) => e.from === id);
    let nextEdges = edges.filter((e) => e.from !== id && e.to !== id);
    if (incoming && outgoing && !nextEdges.some((e) => e.from === incoming.from && e.to === outgoing.to)) nextEdges = [...nextEdges, { from: incoming.from, to: outgoing.to }];
    mutateGraph(nextNodes, nextEdges);
    if (selectedId === id) setSelectedId(null);
    if (connectFrom === id) setConnectFrom(null);
    setMessage(t('flows.graph_editor.node_deleted', { id }));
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
    if (isBoolOpNode(node) || isBoolOpKind(kind)) { setError(t('flows.graph_editor.bool_read_only')); return; }
    patchNode(node.id, { kind, params: defaultParams(kind) });
  };

  const onHandleClick = (nodeId, side) => {
    if (isBoolOpNode(nodeById(nodeId)) || isBoolOpNode(nodeById(connectFrom))) {
      setError(t('flows.graph_editor.bool_read_only')); setConnectFrom(null); return;
    }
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

  const saveGraph = async () => {
    setBusy('save'); setError(''); setMessage('');
    const payload = { ...cleanGraph(nodes, edges), cooldown_seconds: Math.max(0, parseInt(cooldown, 10) || 0) };
    // Existing rule: an empty name field means "keep current name"
    // (PUT treats a missing name as unchanged); a new draft sends the
    // empty name so the API surfaces its reason verbatim.
    payload.name = name.trim() || (ruleId ? undefined : '');
    try {
      const res = ruleId
        ? await axios.put(`${API_BASE_URL}/flows/${guildId}/${ruleId}/graph`, payload, FLOW_OPTS)
        : await axios.post(`${API_BASE_URL}/flows/${guildId}/graph/convert`, payload, FLOW_OPTS);
      const newId = res.data.rule?.id || ruleId;
      if (newId) { setRuleId(String(newId)); onRuleChange?.(String(newId)); }
      setDirty(false);
      setMessage(ruleId ? t('flows.graph_editor.saved_existing') : t('flows.graph_editor.saved_new'));
      await onAfterChange?.();
    } catch (e) {
      // API validation reasons are shown verbatim (e.g. "Invalid graph (branching).").
      setError(getRequestError(e, t('flows.graph_editor.error_save')));
    }
    setBusy('');
  };

  const dryRun = async () => {
    if (!ruleId) { setError(t('flows.graph_editor.error_dry_run_save_first')); return; }
    setBusy('dry'); setError(''); setMessage('');
    try {
      const res = await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/graph/dry-run`, { graph: cleanGraph(nodes, edges) }, FLOW_OPTS);
      setDryResult(res.data);
      await onAfterChange?.();
    } catch (e) {
      setError(getRequestError(e, t('flows.graph_editor.error_dry_run')));
    }
    setBusy('');
  };

  const tierOfKind = (kind) => (catalog.actions || []).find((a) => a.kind === kind)?.tier
    || (kind === INVOKE_COMMAND_KIND ? INVOKE_TIER : '');
  // Palette actions: live catalog kinds, plus invoke_command rendered
  // disabled-with-reason when the backend catalog does not advertise
  // it yet (a pre-Phase-3 backend rejects it as bad_action_kind).
  const invokeAdvertised = catalogAdvertisesInvoke(catalog);
  const paletteActions = [
    ...(catalog.actions || []).map((a) => ({ ...a, disabled: false })),
    ...(invokeAdvertised ? [] : [{ kind: INVOKE_COMMAND_KIND, tier: INVOKE_TIER, disabled: true }]),
  ];
  const graphTier = nodes.filter((n) => n.type === 'action').reduce((acc, n) => {
    const t = tierOfKind(n.kind);
    return (t === 'L2' || acc === 'L2') ? 'L2' : (t === 'L1' || acc === 'L1' ? 'L1' : (t || acc));
  }, '');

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
      setError(getRequestError(e, t('flows.graph_editor.error_enable')));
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
      setDirty(false); setDryResult(null); setError(''); setMessage('');
      return;
    }
    setRuleId(id); loadRule(id);
  };

  const inputStyle = { width: '100%', padding: '9px 11px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const smallBtn = { display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '6px 11px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: '#ffffff', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '13px' };

  const boolOpOf = (node) => (!node ? null : (isBoolOpKind(node.kind) ? node.kind : (isBoolOpKind(node.params?.op) ? node.params.op : null)));
  const boolChildren = (node) => (Array.isArray(node.params?.children) ? node.params.children : []);
  // Flat child summary for the grouped read-only view (D4): kind only,
  // never a nested editable tree.
  const childSummary = (c) => {
    if (!c || typeof c !== 'object') return String(c ?? '—');
    if (isBoolOpKind(c.op)) return `${boolOpLabel(c.op)} (${(c.children || []).length})`;
    return conditionLabel(c.kind);
  };
  const boolOpLabel = (op) => (!(op in CONDITION_LABEL_KEYS) ? op : t(CONDITION_LABEL_KEYS[op]));
  const nodeLabel = (node) => {
    if (node.type === 'condition' && isBoolOpNode(node)) {
      const op = node.params?.op || node.kind;
      return `${boolOpLabel(op)} · ${boolChildren(node).length}`;
    }
    const base = kindLabelForType(node.type, node.kind);
    return node.type === 'action' && tierOfKind(node.kind) ? `${base} [${tierOfKind(node.kind)}]` : base;
  };

  const renderParamField = (node, key) => {
    const value = node.params?.[key];
    const label = paramLabel(key, node.kind);
    if (key === 'actor_id') {
      // Member picker: search by name over the guild member list
      // (GET /discord-members), storing only the snowflake in actor_id.
      // The manual snowflake input stays below as fallback (stale/short
      // list, member who left). An empty list says so explicitly instead
      // of silently degrading to the bare snowflake field.
      const search = searchForNode(node.id);
      const filtered = filterMembers(memberOptions, search.query);
      const chosen = memberOptions.find((m) => String(m.id) === String(value || ''));
      const pickActor = (m) => {
        patchParams(node.id, { actor_id: m.id });
        setActorSearch({ nodeId: node.id, query: '', open: false });
      };
      return (
        <span style={{ display: 'grid', gap: '6px' }}>
          {memberOptions.length > 0 ? (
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
                </div>
              )}
              {chosen && <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>@{chosen.name}</span>}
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
        <option value="">{t('flows.graph_editor.param_channel_event')}</option>
        {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name}</option>)}
      </select>
    );
    if (key === 'template') return (
      <textarea style={inputStyle} rows={3} maxLength={catalog.limits?.max_template_chars || 2000} value={value || ''} onChange={(e) => patchParams(node.id, { template: e.target.value })} aria-label={label} placeholder={t('flows.graph_editor.template_placeholder', { max: catalog.limits?.max_template_chars || 2000 })} />
    );
    if (key === 'literal') {
      const maxLiteral = catalog.limits?.content_literal_max_chars || CONTENT_LITERAL_MAX_CHARS;
      return (
        <input style={inputStyle} type="text" maxLength={maxLiteral} value={value || ''}
          onChange={(e) => patchParams(node.id, { literal: e.target.value })}
          aria-label={label} placeholder={t('flows.graph_editor.param_literal_hint', { max: maxLiteral })} />
      );
    }
    if (key === 'flow_command_key') {
      const known = INVOKE_REGISTRY_V1.map((e) => e.key);
      const options = known.includes(value) ? INVOKE_REGISTRY_V1
        : [{ key: value || 'rep_count', enabled: true }, ...INVOKE_REGISTRY_V1];
      return (
        <select style={inputStyle} value={value || 'rep_count'}
          onChange={(e) => patchParams(node.id, {
            flow_command_key: e.target.value,
            flow_args: defaultParams(INVOKE_COMMAND_KIND).flow_args,
          })} aria-label={label}>
          {options.map((entry) => (
            <option key={entry.key} value={entry.key} disabled={!entry.enabled}>
              {entry.enabled
                ? (entry.key === 'rep_count' ? t('flows.graph_editor.invoke_key_rep_count') : entry.key)
                : t('flows.graph_editor.invoke_key_disabled_reason', { key: entry.key })}
            </option>
          ))}
        </select>
      );
    }
    if (key === 'flow_args') {
      const args = (value && typeof value === 'object') ? value : {};
      const schema = INVOKE_ARG_SCHEMAS[node.params?.flow_command_key || 'rep_count'] || {};
      return (
        <span style={{ display: 'grid', gap: '6px' }}>
          {Object.entries(schema).map(([argKey, spec]) => (
            <label key={argKey} style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
              {paramLabel(argKey)}
              <select style={inputStyle} value={args[argKey] || spec.default}
                onChange={(e) => patchParams(node.id, { flow_args: { ...args, [argKey]: e.target.value } })}
                aria-label={paramLabel(argKey)}>
                {spec.enum.map((opt) => (
                  <option key={opt} value={opt}>
                    {t(`flows.graph_editor.invoke_arg_${argKey}_${opt}`)}
                  </option>
                ))}
              </select>
            </label>
          ))}
          {!invokeAdvertised && (
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              {t('flows.graph_editor.invoke_disabled_backend')}
            </span>
          )}
        </span>
      );
    }
    const numeric = NUMERIC_PARAM_KEYS.has(key);
    return <input style={inputStyle} type={numeric ? 'number' : 'text'} min={numeric ? 0 : undefined} value={value ?? ''} onChange={(e) => patchParams(node.id, { [key]: numeric ? e.target.value : e.target.value })} aria-label={label} />;
  };

  const CANVAS_W = 1800; const CANVAS_H = 560;

  return (
    <div style={{ display: 'grid', gap: '14px' }}>
      <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
        <select style={{ ...inputStyle, maxWidth: '300px' }} value={ruleId || ''} onChange={(e) => switchRule(e.target.value)} aria-label={t('flows.graph_editor.rule_select_aria')}>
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
      {error && <div style={{ color: '#dc2626' }} role="alert">{error}</div>}
      {/* Live region is pre-mounted (always in the DOM) so a message set
          in the same render as its text is reliably announced; the Undo
          button inside it only appears while an undo is available. */}
      <div style={{ color: '#16a34a', fontSize: '13px', display: 'flex', gap: '8px', alignItems: 'center' }} role="status" aria-live="polite"><span>{message}</span>{message && lastDeleted && <button type="button" onClick={undoDeleteNode} style={{ ...smallBtn, padding: '2px 10px', fontSize: '12px' }}>{t('flows.graph_editor.undo_delete')}</button>}</div>
      {connectFrom && <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}><Link2 size={14} /> {t('flows.graph_editor.connect_from_hint', { id: connectFrom })}</p>}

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
              {creatableConditionKinds(catalog).map((k) => (
                <button key={k} type="button" onClick={() => addNode('condition', k)} style={smallBtn}><Plus size={13} /> {conditionLabel(k)}</button>
              ))}
            </div>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.action }}>{t('flows.graph_editor.actions_heading', { max: catalog.limits?.max_actions_per_rule ?? 3 })}</strong>
              {paletteActions.map((a) => (
                <button key={a.kind} type="button" disabled={a.disabled}
                  onClick={() => addNode('action', a.kind)} style={{ ...smallBtn, opacity: a.disabled ? 0.55 : 1, cursor: a.disabled ? 'not-allowed' : 'pointer' }}
                  title={a.disabled ? t('flows.graph_editor.invoke_disabled_backend') : undefined}>
                  <Plus size={13} /> {actionLabel(a.kind)} <span style={{ color: 'var(--text-muted)' }}>({a.tier})</span>
                  {a.disabled && <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>— {t('flows.graph_editor.invoke_disabled_backend')}</span>}
                </button>
              ))}
            </div>
          </div>

          <div style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', background: 'var(--card-bg, #ffffff)', overflow: 'auto' }}>
            <div ref={canvasInnerRef} tabIndex={-1} onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'Z')) { e.preventDefault(); undoDeleteNode(); } }} style={{ position: 'relative', width: CANVAS_W, height: CANVAS_H }} role="application" aria-label={t('flows.graph_editor.canvas_aria')}>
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
              {nodes.map((node) => (
                <div
                  key={node.id}
                  ref={(el) => { if (el) nodeRefs.current.set(node.id, el); else nodeRefs.current.delete(node.id); }}
                  tabIndex={0}
                  role="group"
                  aria-label={t('flows.graph_editor.node_aria', { type: typeLabel(node.type), label: nodeLabel(node) })}
                  onPointerDown={(e) => onNodePointerDown(e, node)}
                  onKeyDown={(e) => onNodeKeyDown(e, node)}
                  onFocus={() => setSelectedId(node.id)}
                  style={{
                    position: 'absolute', left: node.position?.x || 0, top: node.position?.y || 0, width: NODE_W, minHeight: NODE_H,
                    border: `2px solid ${selectedId === node.id ? '#111827' : TYPE_COLORS[node.type]}`, borderRadius: '10px',
                    background: 'var(--card-bg, #ffffff)', padding: '10px 12px', cursor: 'grab', userSelect: 'none',
                    boxShadow: selectedId === node.id ? '0 0 0 2px rgba(88,101,242,0.35)' : 'none',
                  }}
                >
                  <div style={{ fontSize: '11px', fontWeight: 700, color: TYPE_COLORS[node.type] }}>{typeLabel(node.type)} · {node.id}</div>
                  <div style={{ fontSize: '13px', fontWeight: 600, wordBreak: 'break-word' }}>{nodeLabel(node)}</div>
                  {isBoolOpNode(node) && <span style={{ marginLeft: '6px', background: '#7c3aed', color: '#fff', borderRadius: '999px', padding: '1px 8px', fontSize: '11px', fontWeight: 700 }}>{(node.params?.op || node.kind || '').toUpperCase()}</span>}
                  {isBoolOpNode(node) && (
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px', wordBreak: 'break-word' }}>
                      {boolChildren(node).map((c, ci) => <span key={ci}>{ci > 0 ? ' · ' : ''}{childSummary(c)}</span>)}
                    </div>
                  )}
                  <button type="button" aria-label={t('flows.graph_editor.input_handle_aria', { id: node.id })} title={t('flows.graph_editor.input_handle_title')} onClick={(e) => { e.stopPropagation(); onHandleClick(node.id, 'in'); }}
                    style={{ position: 'absolute', left: -11, top: '50%', transform: 'translateY(-50%)', width: 20, height: 20, borderRadius: '50%', border: '2px solid #64748b', background: '#ffffff', cursor: 'pointer', padding: 0 }} />
                  <button type="button" aria-label={t('flows.graph_editor.output_handle_aria', { id: node.id })} title={t('flows.graph_editor.output_handle_title')} onClick={(e) => { e.stopPropagation(); onHandleClick(node.id, 'out'); }}
                    style={{ position: 'absolute', right: -11, top: '50%', transform: 'translateY(-50%)', width: 20, height: 20, borderRadius: '50%', border: `2px solid ${connectFrom === node.id ? '#5865F2' : '#64748b'}`, background: connectFrom === node.id ? '#5865F2' : '#ffffff', cursor: 'pointer', padding: 0 }} />
                </div>
              ))}
              {nodes.length === 0 && <p style={{ padding: '20px', color: 'var(--text-muted)' }}>{t('flows.graph_editor.canvas_empty')}</p>}
            </div>
          </div>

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
              <button type="button" disabled={busy === 'enable'} onClick={handleDisable} style={{ ...smallBtn, borderColor: '#dc2626', color: '#dc2626' }}><Lock size={14} /> {t('flows.graph_editor.disable_button')}</button>
            ) : (
              <>
                <button type="button" disabled={busy === 'enable' || !!enableBlockedReason || !ruleId} onClick={handleEnable} style={smallBtn} title={enableBlockedReason || t('flows.graph_editor.enable_title')}>
                  <Play size={14} /> {t('flows.graph_editor.enable_button')}
                </button>
                {enableBlockedReason && ruleId && <span style={{ color: 'var(--text-muted)', fontSize: '12px', display: 'inline-flex', gap: '5px', alignItems: 'center' }}><Lock size={13} /> {enableBlockedReason}</span>}
              </>
            )}
          </div>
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
              {(dryResult.decisions || []).length === 0
                ? <p style={{ color: 'var(--text-muted)' }}>{t('flows.graph_editor.dry_no_conditions')}</p>
                : (dryResult.decisions || []).map((d, i) => (
                  <p key={i} style={{ margin: '4px 0', fontSize: '13px' }}>
                    <strong>{actionLabel(d.action_kind) || '—'}</strong> [{d.action_tier || '—'}] → {d.outcome || '—'}{d.reason ? ` (${d.reason})` : ''}{d.rendered ? `: “${d.rendered}”` : ''}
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
                  {(selected.type === 'trigger' ? (catalog.events || []) : selected.type === 'condition' ? creatableConditionKinds(catalog) : paletteActions.map((a) => a.kind)).map((k) => {
                    const entry = paletteActions.find((a) => a.kind === k);
                    const disabled = !!entry?.disabled && k !== selected.kind;
                    return (
                      <option key={k} value={k} disabled={disabled}>
                        {kindLabelForType(selected.type, k)}{disabled ? ` — ${t('flows.graph_editor.invoke_disabled_backend')}` : ''}
                      </option>
                    );
                  })}
                </select>
              </label>
              {selected.type === 'condition' && !boolOpOf(selected) && !advertisedKinds('condition').includes(selected.kind) && (
                <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{t('flows.graph_editor.kind_unavailable')}</p>
              )}
              {boolOpOf(selected) && (
                <div style={{ display: 'grid', gap: '6px' }} role="note">
                  <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
                    <span style={{ background: '#7c3aed', color: '#fff', borderRadius: '999px', padding: '1px 8px', fontSize: '11px', fontWeight: 700 }}>{boolOpOf(selected).toUpperCase()}</span>{' '}
                    {t('flows.graph_editor.bool_read_only')}
                  </p>
                  <strong style={{ fontSize: '12px' }}>{t('flows.graph_editor.bool_children')}</strong>
                  {boolChildren(selected).map((c, ci) => (
                    <span key={ci} style={{ fontSize: '12px', border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '4px 8px' }}>{childSummary(c)}</span>
                  ))}
                </div>
              )}
              {(selected.kind === 'voice_minutes_at_least' || selected.kind === 'stream_minutes_at_least')
                && nodes.find((n) => n.type === 'trigger')?.kind !== 'voice_leave' && (
                <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="note">{t('flows.graph_editor.voice_leave_only_hint')}</p>
              )}
              {selected.kind === 'send_embed' && (
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }} role="note">{t('flows.graph_editor.embed_channel_hint')}</p>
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
              {selected.type === 'condition' && CONTENT_CONDITION_KINDS.includes(selected.kind)
                && nodes.find((n) => n.type === 'trigger')?.kind !== 'message_created' && (
                <p style={{ margin: 0, color: '#b45309', fontSize: '12px' }} role="alert">
                  {t('flows.graph_editor.content_condition_requires_message_created')}
                </p>
              )}
              {selected.type === 'action' && tierOfKind(selected.kind) === 'L2' && (
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.graph_editor.l2_note')}</p>
              )}
              <button type="button" disabled={!!boolOpOf(selected)} title={boolOpOf(selected) ? t('flows.graph_editor.bool_read_only') : undefined} onClick={() => removeNode(selected.id)} style={{ ...smallBtn, color: '#dc2626', borderColor: '#fecaca', justifyContent: 'center', opacity: boolOpOf(selected) ? 0.5 : 1 }}>
                <Trash2 size={14} /> {t('flows.graph_editor.delete_node')}
              </button>
            </>
          )}
        </aside>
      </div>
    </div>
  );
};

export default FlowGraphEditor;
