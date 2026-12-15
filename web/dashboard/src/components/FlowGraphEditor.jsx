import { useState, useEffect, useCallback, useRef } from 'react';
import { Workflow, Plus, Trash2, Play, Lock, FlaskConical, Save, X, Link2 } from 'lucide-react';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import {
  PARAM_KEYS, NUMERIC_PARAM_KEYS, embedColorsOf,
  isBoolOpKind, isBoolOpNode, creatableConditionKinds, defaultParams,
  CONDITION_LABEL_KEYS, ACTION_LABEL_KEYS, PARAM_LABEL_KEYS,
} from './flowCatalog';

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

// Param keys / defaults / Phase-4 palette live in ./flowCatalog (the
// catalog-driven contract header there explains the degrade rule).
const ACTION_LABELS = {
  send_message: 'Mesaj gönder', grant_role: 'Rol ver', revoke_role: 'Rolü al',
  timeout_member: 'Süre aşımı (timeout)', untimeout_member: 'Timeoutu kaldır',
  add_reaction: 'Tepki ekle', set_nickname: 'Takma ad ayarla',
  grant_xp: 'XP ver', grant_coins: 'Para ver',
};
const CONDITION_LABELS = {
  level_at_least: 'Seviye en az', actor_has_role: 'Kişide şu rol var',
  actor_lacks_role: 'Kişide şu rol yok', channel_is: 'Kanal şudur',
};
const EVENT_LABELS = {
  level_up: 'Seviye atlama', voice_join: 'Sese katılma',
  voice_leave: 'Sesten ayrılma', member_join: 'Sunucuya katılma',
};
const TYPE_COLORS = { trigger: '#2563eb', condition: '#d97706', action: '#16a34a' };
const TYPE_LABELS = { trigger: 'Tetikleyici', condition: 'Koşul', action: 'Eylem' };

const blankGraph = () => ({
  nodes: [
    { id: 'trigger', type: 'trigger', kind: 'level_up', params: {}, position: { x: 20, y: 180 } },
    { id: 'action1', type: 'action', kind: 'send_message', params: { template: '' }, position: { x: 320, y: 180 } },
  ],
  edges: [{ from: 'trigger', to: 'action1' }],
});
// Payload hygiene only (never widening): drop empty channel_id (the
// "event channel" default) so the API's allowlist sees rule-shaped
// params. Everything else is sent as-is for the server to judge.
const cleanParams = (params, kind) => {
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
    // send_embed has no event-channel default: an empty channel_id is
    // sent as-is so the API surfaces its reason instead of guessing.
    if (k === 'channel_id' && kind !== 'send_embed' && (v === '' || v === null)) continue;
    // Numeric params travel as numbers (validate_rule coerces too, but
    // the stored graph should carry the rule-shaped value).
    if (NUMERIC_PARAM_KEYS.has(k) && v !== '') {
      const n = parseInt(v, 10);
      out[k] = Number.isNaN(n) ? v : n;
      continue;
    }
    out[k] = v;
  }
  return out;
};
const cleanGraph = (nodes, edges) => ({
  nodes: nodes.map((n) => ({
    id: n.id, type: n.type, kind: n.kind, params: cleanParams(n.params, n.kind),
    position: { x: Math.round(n.position?.x || 0), y: Math.round(n.position?.y || 0) },
  })),
  edges: edges.map((e) => ({ from: e.from, to: e.to })),
});

const FlowGraphEditor = ({ guildId, catalog, rules, roles, channels, members = [], locked, killSwitchGlobal, guildSuspended, initialRuleId, onRuleChange, onAfterChange }) => {
  const { t } = useLocale();
  const [ruleId, setRuleId] = useState(initialRuleId || null);
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);
  const [name, setName] = useState('');
  const [cooldown, setCooldown] = useState(0);
  const [source, setSource] = useState('');
  const [selectedId, setSelectedId] = useState(null);
  const [connectFrom, setConnectFrom] = useState(null);
  const [dirty, setDirty] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState('');
  const [dryResult, setDryResult] = useState(null);
  const dragRef = useRef(null);
  const idCounter = useRef(1);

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
      setError(getRequestError(e, 'Düğüm grafı yüklenemedi. Lütfen tekrar deneyin.'));
    }
    setBusy('');
  }, [guildId, rules]);

  useEffect(() => {
    if (initialRuleId) { setRuleId(initialRuleId); loadRule(initialRuleId); }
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
    setError(''); setMessage('');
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
    const nextNodes = nodes.filter((n) => n.id !== id);
    const incoming = edges.find((e) => e.to === id);
    const outgoing = edges.find((e) => e.from === id);
    let nextEdges = edges.filter((e) => e.from !== id && e.to !== id);
    if (incoming && outgoing && !nextEdges.some((e) => e.from === incoming.from && e.to === outgoing.to)) nextEdges = [...nextEdges, { from: incoming.from, to: outgoing.to }];
    mutateGraph(nextNodes, nextEdges);
    if (selectedId === id) setSelectedId(null);
    if (connectFrom === id) setConnectFrom(null);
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
      markDirty(); setMessage(`Bağlantı kuruldu: ${connectFrom} → ${nodeId}`);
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
      setMessage(ruleId ? 'Graf kaydedildi (kural içeriği güncellendi). Etkin bir kural testte durumuna döner.' : 'Yeni akış taslak olarak kaydedildi. Etkinleştirmeden önce önizleme çalıştırın.');
      await onAfterChange?.();
    } catch (e) {
      // API validation reasons are shown verbatim (e.g. "Invalid graph (branching).").
      setError(getRequestError(e, 'Graf kaydedilemedi. Lütfen tekrar deneyin.'));
    }
    setBusy('');
  };

  const dryRun = async () => {
    if (!ruleId) { setError('Önizleme için önce grafı kaydedin (taslak), sonra önizlemeyi çalıştırın.'); return; }
    setBusy('dry'); setError(''); setMessage('');
    try {
      const res = await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/graph/dry-run`, { graph: cleanGraph(nodes, edges) }, FLOW_OPTS);
      setDryResult(res.data);
      await onAfterChange?.();
    } catch (e) {
      setError(getRequestError(e, 'Önizleme çalıştırılamadı. Lütfen tekrar deneyin.'));
    }
    setBusy('');
  };

  const tierOfKind = (kind) => (catalog.actions || []).find((a) => a.kind === kind)?.tier || '';
  const graphTier = nodes.filter((n) => n.type === 'action').reduce((acc, n) => {
    const t = tierOfKind(n.kind);
    return (t === 'L2' || acc === 'L2') ? 'L2' : (t === 'L1' || acc === 'L1' ? 'L1' : (t || acc));
  }, '');

  const enableBlockedReason = !ruleId ? 'Önce kaydedin.'
    : dirty ? 'Kaydedilmemiş değişiklikler var; etkinleştirme için önce kaydedin.'
    : locked ? (killSwitchGlobal ? 'Global kill switch kapalıyken kural etkinleştirilemez (FLOW_ENABLED).' : 'Sunucu askıdayken kural etkinleştirilemez.')
    : (rule && rule.tier !== 'L0' && !(rule.dry_run_count > 0)) ? 'Rol/timeout içeren kurallar etkinleştirmeden önce önizleme (dry-run) gerektirir.'
    : '';

  const postEnable = async (l0Bypass) => {
    setBusy('enable'); setError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/enable`, l0Bypass ? { l0_bypass: true } : {}, FLOW_OPTS);
      setMessage('Kural etkinleştirildi.');
      await onAfterChange?.();
    } catch (e) {
      setError(getRequestError(e, 'Akış etkinleştirilemedi. Lütfen tekrar deneyin.'));
    }
    setBusy('');
  };
  const handleEnable = async () => {
    if (rule?.tier === 'L0' && !(rule.dry_run_count > 0)) {
      if (!window.confirm(`"${rule.name || name}" henüz test çalıştırması yapmadı. Test etmeden etkinleştirilsin mi? Bu seçim denetim kaydına yazılır.`)) return;
      await postEnable(true); return;
    }
    await postEnable(false);
  };
  const handleDisable = async () => {
    setBusy('enable'); setError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${guildId}/${ruleId}/disable`, {}, FLOW_OPTS);
      setMessage('Kural devre dışı bırakıldı.');
      await onAfterChange?.();
    } catch (e) { setError(getRequestError(e, 'Akış devre dışı bırakılamadı. Lütfen tekrar deneyin.')); }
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

  const conditionLabel = (k) => (CONDITION_LABEL_KEYS[k] ? t(CONDITION_LABEL_KEYS[k]) : (CONDITION_LABELS[k] || k));
  const actionLabel = (k) => (ACTION_LABEL_KEYS[k] ? t(ACTION_LABEL_KEYS[k]) : (ACTION_LABELS[k] || k));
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
    if (node.type === 'trigger') return EVENT_LABELS[node.kind] || node.kind;
    if (node.type === 'condition') {
      const op = boolOpOf(node);
      if (op) return `${boolOpLabel(op)} · ${boolChildren(node).length}`;
      return conditionLabel(node.kind);
    }
    return `${actionLabel(node.kind)}${tierOfKind(node.kind) ? ` [${tierOfKind(node.kind)}]` : ''}`;
  };
  const paramLabel = (key, kind) => {
    // send_embed's description param is keyed `template` (backend
    // allowlist) but keeps its description label.
    if (key === 'template' && kind === 'send_embed') return t('flows.graph_editor.param_text');
    return PARAM_LABEL_KEYS[key] ? t(PARAM_LABEL_KEYS[key])
      : ({ level: 'Seviye eşiği', minutes: 'Süre (dk)', amount: 'Miktar', template: 'Metin', emoji: 'Emoji', role_id: 'Rol', channel_id: 'Kanal' }[key] || key);
  };

  const renderParamField = (node, key) => {
    const value = node.params?.[key];
    const label = paramLabel(key, node.kind);
    if (key === 'actor_id') return (
      <span style={{ display: 'grid', gap: '6px' }}>
        {members.length > 0 && (
          <select style={inputStyle} value={(members.some((m) => String(m.id) === String(value || '')) ? value : '')} onChange={(e) => patchParams(node.id, { actor_id: e.target.value })} aria-label={label}>
            <option value="">{t('flows.graph_editor.actor_pick')}</option>
            {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        )}
        <input style={inputStyle} type="text" inputMode="numeric" pattern="[0-9]*" value={value ?? ''} placeholder={t('flows.graph_editor.actor_snowflake_placeholder')} onChange={(e) => patchParams(node.id, { actor_id: e.target.value.replace(/[^0-9]/g, '') })} aria-label={label} />
      </span>
    );
    if (key === 'color' && node.kind === 'send_embed') return (
      <select style={inputStyle} value={value || 'red'} onChange={(e) => patchParams(node.id, { color: e.target.value })} aria-label={label}>
        {embedColorsOf(catalog).map((c) => <option key={c} value={c}>{c}</option>)}
      </select>
    );
    if (key === 'role_id') return (
      <select style={inputStyle} value={value || ''} onChange={(e) => patchParams(node.id, { role_id: e.target.value })} aria-label={label}>
        <option value="">Rol seçin…</option>
        {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
      </select>
    );
    if (key === 'channel_id') return (
      <select style={inputStyle} value={value || ''} onChange={(e) => patchParams(node.id, { channel_id: e.target.value })} aria-label={label}>
        <option value="">Kanal: olayın kanalı</option>
        {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name}</option>)}
      </select>
    );
    if (key === 'template') return (
      <textarea style={inputStyle} rows={3} maxLength={catalog.limits?.max_template_chars || 2000} value={value || ''} onChange={(e) => patchParams(node.id, { [key]: e.target.value })} aria-label={label} placeholder="En fazla 2000 karakter" />
    );
    const numeric = NUMERIC_PARAM_KEYS.has(key);
    return <input style={inputStyle} type={numeric ? 'number' : 'text'} min={numeric ? 0 : undefined} value={value ?? ''} onChange={(e) => patchParams(node.id, { [key]: numeric ? e.target.value : e.target.value })} aria-label={label} />;
  };

  const CANVAS_W = 1800; const CANVAS_H = 560;

  return (
    <div style={{ display: 'grid', gap: '14px' }}>
      <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
        <select style={{ ...inputStyle, maxWidth: '300px' }} value={ruleId || ''} onChange={(e) => switchRule(e.target.value)} aria-label="Düzenlenecek kural">
          <option value="">Yeni akış (taslak)</option>
          {(rules || []).map((r) => <option key={r.id} value={r.id}>{r.name || r.id} — {r.state}</option>)}
        </select>
        <input style={{ ...inputStyle, maxWidth: '280px' }} placeholder="Kural adı" value={name} onChange={(e) => { setName(e.target.value); markDirty(); }} aria-label="Kural adı" />
        <input style={{ ...inputStyle, maxWidth: '150px' }} type="number" min="0" max="86400" placeholder="Bekleme (sn)" value={cooldown} onChange={(e) => { setCooldown(e.target.value); markDirty(); }} aria-label="Bekleme saniye" />
        {graphTier && <span style={{ background: '#475569', color: '#fff', borderRadius: '999px', padding: '2px 10px', fontSize: '12px', fontWeight: 600 }}>Katman {graphTier}</span>}
        {dirty && <span style={{ color: '#b45309', fontSize: '13px' }}>Kaydedilmemiş değişiklikler</span>}
        {source && <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>Kaynak: {source === 'stored' ? 'kayıtlı graf' : 'kuraldan üretilmiş yerleşim'}</span>}
      </div>

      {locked && (
        <p style={{ margin: 0, fontSize: '13px', color: '#b45309', display: 'flex', gap: '6px', alignItems: 'center' }} role="alert">
          <Lock size={14} /> {killSwitchGlobal ? 'Global kill switch kapalı: graf kaydedilebilir ancak kural etkinleştirilemez ve çalışmaz.' : 'Bu sunucu askıda: graf kaydedilebilir ancak kural etkinleştirilemez ve çalışmaz.'}
        </p>
      )}
      {error && <div style={{ color: '#dc2626' }} role="alert">{error}</div>}
      {message && <div style={{ color: '#16a34a', fontSize: '13px' }} role="status">{message}</div>}
      {connectFrom && <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}><Link2 size={14} /> Bağlantı kaynağı seçildi: {connectFrom}. Şimdi bir düğümün sol (girdi) tutamacına tıklayın ya da vazgeçmek için kaynağa tekrar tıklayın.</p>}

      <div style={{ display: 'flex', gap: '18px', flexWrap: 'wrap', alignItems: 'flex-start' }}>
        <div style={{ display: 'grid', gap: '14px', flex: '1 1 640px', minWidth: 0 }}>
          <div aria-label="Düğüm paleti" style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '12px', display: 'flex', gap: '14px', flexWrap: 'wrap' }}>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.trigger }}>Tetikleyici</strong>
              {(catalog.events || []).map((ev) => (
                <button key={ev} type="button" onClick={() => addNode('trigger', ev)} style={smallBtn} title="Paletten ekle (klavye ile kullanılabilir)"><Plus size={13} /> {EVENT_LABELS[ev] || ev}</button>
              ))}
            </div>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.condition }}>Koşul (en fazla {catalog.limits?.max_conditions_per_rule ?? 3})</strong>
              {creatableConditionKinds(catalog).map((k) => (
                <button key={k} type="button" onClick={() => addNode('condition', k)} style={smallBtn}><Plus size={13} /> {conditionLabel(k)}</button>
              ))}
            </div>
            <div style={{ display: 'grid', gap: '6px' }}>
              <strong style={{ fontSize: '12px', color: TYPE_COLORS.action }}>Eylem (en fazla {catalog.limits?.max_actions_per_rule ?? 3})</strong>
              {(catalog.actions || []).map((a) => (
                <button key={a.kind} type="button" onClick={() => addNode('action', a.kind)} style={smallBtn}><Plus size={13} /> {actionLabel(a.kind)} <span style={{ color: 'var(--text-muted)' }}>({a.tier})</span></button>
              ))}
            </div>
          </div>

          <div style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', background: 'var(--card-bg, #ffffff)', overflow: 'auto' }}>
            <div ref={canvasInnerRef} style={{ position: 'relative', width: CANVAS_W, height: CANVAS_H }} role="application" aria-label="Akış düğüm tuvali. Düğümler fare ile sürüklenebilir veya odaklayıp ok tuşlarıyla taşınabilir; palet düğmeleri klavye ile düğüm ekler.">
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
                  tabIndex={0}
                  role="button"
                  aria-label={`${TYPE_LABELS[node.type]} düğümü: ${nodeLabel(node)}. Ok tuşlarıyla taşıyın, Delete ile silin.`}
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
                  <div style={{ fontSize: '11px', fontWeight: 700, color: TYPE_COLORS[node.type] }}>{TYPE_LABELS[node.type]} · {node.id}</div>
                  <div style={{ fontSize: '13px', fontWeight: 600, wordBreak: 'break-word' }}>{nodeLabel(node)}
                    {boolOpOf(node) && <span style={{ marginLeft: '6px', background: '#7c3aed', color: '#fff', borderRadius: '999px', padding: '1px 8px', fontSize: '11px', fontWeight: 700 }}>{boolOpOf(node).toUpperCase()}</span>}
                  </div>
                  {boolOpOf(node) && (
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px', wordBreak: 'break-word' }}>
                      {boolChildren(node).map((c, ci) => <span key={ci}>{ci > 0 ? ' · ' : ''}{childSummary(c)}</span>)}
                    </div>
                  )}
                  <button type="button" aria-label={`Girdi tutamacı ${node.id}`} title="Girdi tutamacı: bağlantı kaynağı seçiliyken tıklayın" onClick={(e) => { e.stopPropagation(); onHandleClick(node.id, 'in'); }}
                    style={{ position: 'absolute', left: -11, top: '50%', transform: 'translateY(-50%)', width: 20, height: 20, borderRadius: '50%', border: '2px solid #64748b', background: '#ffffff', cursor: 'pointer', padding: 0 }} />
                  <button type="button" aria-label={`Çıktı tutamacı ${node.id}`} title="Çıktı tutamacı: tıklayın, sonra hedef düğümün girdi tutamacına tıklayın" onClick={(e) => { e.stopPropagation(); onHandleClick(node.id, 'out'); }}
                    style={{ position: 'absolute', right: -11, top: '50%', transform: 'translateY(-50%)', width: 20, height: 20, borderRadius: '50%', border: `2px solid ${connectFrom === node.id ? '#5865F2' : '#64748b'}`, background: connectFrom === node.id ? '#5865F2' : '#ffffff', cursor: 'pointer', padding: 0 }} />
                </div>
              ))}
              {nodes.length === 0 && <p style={{ padding: '20px', color: 'var(--text-muted)' }}>Tuval boş. Paletten bir tetikleyici ve en az bir eylem ekleyin.</p>}
            </div>
          </div>

          {edges.length > 0 && (
            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }} aria-label="Bağlantılar">
              <strong style={{ fontSize: '13px' }}>Bağlantılar:</strong>
              {edges.map((e, i) => (
                <span key={i} style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', border: '1px solid var(--panel-border)', borderRadius: '999px', padding: '2px 6px 2px 10px', fontSize: '12px' }}>
                  {e.from} → {e.to}
                  <button type="button" onClick={() => { setEdges(edges.filter((_, idx) => idx !== i)); markDirty(); }} style={{ ...smallBtn, padding: '1px 5px', fontSize: '11px' }} aria-label={`Bağlantıyı kaldır ${e.from} -> ${e.to}`} title="Bağlantıyı kaldır"><X size={11} /></button>
                </span>
              ))}
            </div>
          )}

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
            <button type="button" disabled={busy === 'save' || busy === 'load'} onClick={saveGraph} style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '10px 18px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' }}>
              <Save size={16} /> {ruleId ? 'Grafı Kaydet' : 'Taslak Olarak Kaydet'}
            </button>
            <button type="button" disabled={busy === 'dry' || !ruleId} onClick={dryRun} style={smallBtn} title={!ruleId ? 'Önce kaydedin' : 'Kaydedilmemiş grafı önizleyin; kayıtlı sürüm değişmez'}>
              <FlaskConical size={15} /> Önizle (Dry-run)
            </button>
            {ruleId && rule?.state === 'enabled' ? (
              <button type="button" disabled={busy === 'enable'} onClick={handleDisable} style={{ ...smallBtn, borderColor: '#dc2626', color: '#dc2626' }}><Lock size={14} /> Devre Dışı Bırak</button>
            ) : (
              <>
                <button type="button" disabled={busy === 'enable' || !!enableBlockedReason || !ruleId} onClick={handleEnable} style={smallBtn} title={enableBlockedReason || 'Kuralı etkinleştir'}>
                  <Play size={14} /> Etkinleştir
                </button>
                {enableBlockedReason && ruleId && <span style={{ color: 'var(--text-muted)', fontSize: '12px', display: 'inline-flex', gap: '5px', alignItems: 'center' }}><Lock size={13} /> {enableBlockedReason}</span>}
              </>
            )}
          </div>
          <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
            Önizleme kaydedilmemiş grafı değerlendirir; etkinleştirme kredisi ancak aynı graf kaydedildikten sonra geçerli olur.
            Yetki tavanı (bot ∩ sahip ∩ anlık görüntü) önizlemede doğrulanmaz — bot canlıda yeniden denetler. Sunucu doğrulaması her kayıtta yeniden çalışır; hata nedeni aynen gösterilir.
          </p>

          {dryResult && (
            <div style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '14px' }} role="status">
              <strong style={{ display: 'flex', gap: '8px', alignItems: 'center' }}><FlaskConical size={17} /> Önizleme sonucu</strong>
              <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
                Hiçbir eylem uygulanmadı. ceiling_verified: {String(dryResult.ceiling_verified)} · graph_applied: {String(dryResult.graph_applied)}
                {dryResult.kill_switch_global ? ' · Global kill switch kararları engelledi.' : ''}
                {dryResult.guild_suspended ? ' · Sunucu askıda olduğu için kararlar engellendi.' : ''}
              </p>
              {(dryResult.decisions || []).length === 0
                ? <p style={{ color: 'var(--text-muted)' }}>Koşullar karşılanmadı; eylem üretilmedi.</p>
                : (dryResult.decisions || []).map((d, i) => (
                  <p key={i} style={{ margin: '4px 0', fontSize: '13px' }}>
                    <strong>{d.action_kind ? actionLabel(d.action_kind) : '—'}</strong> [{d.action_tier || '—'}] → {d.outcome || '—'}{d.reason ? ` (${d.reason})` : ''}{d.rendered ? `: “${d.rendered}”` : ''}
                  </p>
                ))}
            </div>
          )}
        </div>

        <aside aria-label="Düğüm denetçisi" style={{ flex: '1 1 280px', maxWidth: '360px', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '14px', display: 'grid', gap: '10px', background: 'var(--card-bg, #ffffff)' }}>
          <strong style={{ display: 'flex', gap: '8px', alignItems: 'center' }}><Workflow size={17} /> Denetçi</strong>
          {!selected ? (
            <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>Parametreleri düzenlemek için bir düğüm seçin. Düğümler klavyeyle odaklanabilir, ok tuşlarıyla taşınabilir ve Delete ile silinebilir.</p>
          ) : (
            <>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{TYPE_LABELS[selected.type]} · <code>{selected.id}</code></span>
              <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>Tür
                <select style={inputStyle} disabled={!!boolOpOf(selected)} value={selected.kind} onChange={(e) => changeKind(selected, e.target.value)} aria-label="Düğüm türü">
                  {(selected.type === 'trigger' ? (catalog.events || []) : selected.type === 'condition' ? creatableConditionKinds(catalog) : (catalog.actions || []).map((a) => a.kind)).map((k) => (
                    <option key={k} value={k}>{selected.type === 'trigger' ? (EVENT_LABELS[k] || k) : selected.type === 'condition' ? conditionLabel(k) : actionLabel(k)}</option>
                  ))}
                  {selected.kind && !boolOpOf(selected) && !advertisedKinds(selected.type).includes(selected.kind) && (
                    <option value={selected.kind} disabled>{selected.type === 'condition' ? conditionLabel(selected.kind) : selected.type === 'action' ? actionLabel(selected.kind) : (EVENT_LABELS[selected.kind] || selected.kind)} — {t('flows.graph_editor.kind_unavailable')}</option>
                  )}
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
                  <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Değişkenler:</span>
                  {(catalog.template_vars || []).map((v) => (
                    <button key={v} type="button" style={{ ...smallBtn, padding: '2px 8px', fontSize: '12px' }} onClick={() => patchParams(selected.id, { template: `${selected.params?.template || ''}{${v}}` })} title="Metne ekle"><code>{`{${v}}`}</code></button>
                  ))}
                </div>
              )}
              {selected.type === 'action' && tierOfKind(selected.kind) === 'L2' && (
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>Bu eylem cezalandırıcıdır (L2): önizleme sonrası etkinleştirilir; uzun bir bekleme (örn. 3600 sn) önerilir.</p>
              )}
              <button type="button" disabled={!!boolOpOf(selected)} title={boolOpOf(selected) ? t('flows.graph_editor.bool_read_only') : undefined} onClick={() => removeNode(selected.id)} style={{ ...smallBtn, color: '#dc2626', borderColor: '#fecaca', justifyContent: 'center', opacity: boolOpOf(selected) ? 0.5 : 1 }}>
                <Trash2 size={14} /> Düğümü sil
              </button>
            </>
          )}
        </aside>
      </div>
    </div>
  );
};

export default FlowGraphEditor;
