import { useState, useEffect, useContext, useCallback } from 'react';
import { Workflow, Plus, Trash2, Play, Pencil, Lock, ShieldAlert, FlaskConical, X } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import FlowGraphEditor from '../components/FlowGraphEditor';

// Logic flows (event -> conditions -> allowlisted actions). The API is
// the authority: closed vocabularies + caps come from the live catalog
// endpoint, kill switches ride on every list/status/catalog response,
// and created_by is bound to the JWT user server-side (§4.1 ceiling —
// this page only relocates the form, it never widens authority).
const EVENT_LABELS = {
  level_up: 'Seviye atlama',
  voice_join: 'Sese katılma',
  voice_leave: 'Sesten ayrılma',
  member_join: 'Sunucuya katılma',
};
const ACTION_LABELS = {
  send_message: 'Mesaj gönder',
  grant_role: 'Rol ver',
  revoke_role: 'Rolü al',
  timeout_member: 'Süre aşımı (timeout)',
};
const CONDITION_LABELS = {
  level_at_least: 'Seviye en az',
  actor_has_role: 'Kişide şu rol var',
  actor_lacks_role: 'Kişide şu rol yok',
  channel_is: 'Kanal şudur',
};
const STATE_LABELS = {
  draft: 'Taslak',
  testing: 'Testte',
  enabled: 'Etkin',
  suspended: 'Askıda',
  disabled: 'Devre dışı',
};
const STATE_COLORS = {
  draft: '#64748b',
  testing: '#d97706',
  enabled: '#16a34a',
  suspended: '#dc2626',
  disabled: '#475569',
};
const FALLBACK_CATALOG = {
  events: ['level_up', 'voice_join', 'voice_leave', 'member_join'],
  actions: [
    { kind: 'send_message', tier: 'L0' },
    { kind: 'grant_role', tier: 'L1' },
    { kind: 'revoke_role', tier: 'L1' },
    { kind: 'timeout_member', tier: 'L2' },
  ],
  condition_kinds: ['level_at_least', 'actor_has_role', 'actor_lacks_role', 'channel_is'],
  template_vars: ['user', 'user.id', 'user.name', 'server.name', 'channel', 'role', 'level'],
  rule_states: ['draft', 'testing', 'enabled', 'suspended', 'disabled'],
  limits: {
    max_rules_per_guild: 50,
    max_actions_per_rule: 3,
    max_conditions_per_rule: 3,
    max_template_chars: 2000,
    timeout_max_minutes: 60,
  },
};
const blankCondition = (kind) => ({ kind: kind || 'level_at_least', level: 15, role_id: '', channel_id: '' });
const blankAction = (kind) => ({ kind: kind || 'send_message', template: '', channel_id: '', role_id: '', minutes: 10 });
const FLOW_OPTS = { skipForbiddenLogout: true };

const FlowsPage = () => {
  const { activeGuildId, guildPermission, channelMap, roleMap } = useContext(GuildContext);
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const [rules, setRules] = useState([]);
  const [catalog, setCatalog] = useState(FALLBACK_CATALOG);
  const [statusInfo, setStatusInfo] = useState(null);
  const [executions, setExecutions] = useState([]);
  const [auditRuleFilter, setAuditRuleFilter] = useState('');
  const [roles, setRoles] = useState([]);
  const [channels, setChannels] = useState([]);
  const [switches, setSwitches] = useState({ flow_enabled: true, kill_switch_global: false, guild_suspended: false });
  const [loading, setLoading] = useState(true);
  const [accessDenied, setAccessDenied] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [formError, setFormError] = useState('');
  const [actionError, setActionError] = useState('');
  const [busyId, setBusyId] = useState('');
  const [dryRunResult, setDryRunResult] = useState(null);
  const [graphByRule, setGraphByRule] = useState({});
  const [viewTab, setViewTab] = useState('list');
  const [editorRuleId, setEditorRuleId] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({
    name: '', event_type: 'level_up', cooldown_seconds: 0,
    conditions: [], actions: [blankAction()],
  });

  const fetchExecutions = useCallback(async (ruleId) => {
    try {
      const params = ruleId ? `?limit=100&rule_id=${encodeURIComponent(ruleId)}` : '?limit=100';
      const res = await axios.get(`${API_BASE_URL}/flows/${activeGuildId}/executions${params}`, FLOW_OPTS);
      setExecutions(res.data.executions || []);
    } catch (error) {
      if (error?.response?.status === 403) { setAccessDenied(true); return; }
      setLoadError(getRequestError(error, 'Çalışma geçmişi yüklenemedi. Lütfen tekrar deneyin.'));
    }
  }, [activeGuildId]);

  const fetchAll = useCallback(async () => {
    if (!activeGuildId) return;
    setLoading(true);
    try {
      const [listRes, catalogRes, statusRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/flows/${activeGuildId}`, FLOW_OPTS),
        axios.get(`${API_BASE_URL}/flows/${activeGuildId}/catalog`, FLOW_OPTS).catch(() => null),
        axios.get(`${API_BASE_URL}/flows/${activeGuildId}/status`, FLOW_OPTS).catch(() => null),
      ]);
      setRules(listRes.data.rules || []);
      setSwitches({
        flow_enabled: listRes.data.flow_enabled !== false,
        kill_switch_global: !!listRes.data.kill_switch_global,
        guild_suspended: !!listRes.data.guild_suspended,
      });
      if (catalogRes?.data) {
        setCatalog({ ...FALLBACK_CATALOG, ...catalogRes.data, limits: { ...FALLBACK_CATALOG.limits, ...(catalogRes.data.limits || {}) } });
        setSwitches((s) => ({
          flow_enabled: catalogRes.data.flow_enabled !== false ? s.flow_enabled : false,
          kill_switch_global: s.kill_switch_global || !!catalogRes.data.kill_switch_global,
          guild_suspended: s.guild_suspended || !!catalogRes.data.guild_suspended,
        }));
      }
      if (statusRes?.data) setStatusInfo(statusRes.data);
      setAccessDenied(false);
      setLoadError('');
    } catch (error) {
      if (error?.response?.status === 403) {
        setAccessDenied(true);
      } else {
        setLoadError(getRequestError(error, 'Akış verileri yüklenemedi. Lütfen tekrar deneyin.'));
      }
    }
    // Yardımcı listeler (rol/kanal seçimleri) sayfayı düşürmemeli.
    const [rolesRes, channelsRes] = await Promise.allSettled([
      axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`, FLOW_OPTS),
      axios.get(`${API_BASE_URL}/discord-channels/${activeGuildId}`, FLOW_OPTS),
    ]);
    if (rolesRes.status === 'fulfilled') setRoles(rolesRes.value.data.roles || []);
    if (channelsRes.status === 'fulfilled') {
      const d = channelsRes.value.data || {};
      const merged = [
        ...(d.text_channels || []).map((c) => ({ id: String(c.channel_id || c.id), name: c.channel_name || c.name, kind: 'metin' })),
        ...(d.voice_channels || []).map((c) => ({ id: String(c.id), name: c.name, kind: 'ses' })),
      ].filter((c) => c.id && c.name);
      setChannels(merged);
    }
    setLoading(false);
    await fetchExecutions(auditRuleFilter);
  }, [activeGuildId, auditRuleFilter, fetchExecutions]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchAll();
    }
  }, [activeGuildId, fetchAll]);

  const limits = catalog.limits || FALLBACK_CATALOG.limits;
  const tierOf = (kind) => (catalog.actions || []).find((a) => a.kind === kind)?.tier || FALLBACK_CATALOG.actions.find((a) => a.kind === kind)?.tier || '';
  const locked = !!switches.kill_switch_global || !!switches.guild_suspended;

  const roleName = (roleId) => {
    if (!roleId) return '—';
    const local = roles.find((r) => String(r.id) === String(roleId));
    if (local) return `@${local.name}`;
    return roleMap?.[String(roleId)] ? `@${roleMap[String(roleId)]}` : String(roleId);
  };
  const channelName = (channelId) => {
    if (!channelId) return '—';
    const local = channels.find((c) => String(c.id) === String(channelId));
    if (local) return `#${local.name}`;
    return channelMap?.[String(channelId)] ? `#${channelMap[String(channelId)]}` : String(channelId);
  };
  const summarizeCondition = (c) => {
    if (c.kind === 'level_at_least') return `${CONDITION_LABELS.level_at_least}: ${c.level ?? '?'}`;
    if (c.kind === 'channel_is') return `${CONDITION_LABELS.channel_is}: ${channelName(c.channel_id)}`;
    return `${CONDITION_LABELS[c.kind] || c.kind}: ${roleName(c.role_id)}`;
  };
  const summarizeAction = (a) => {
    const tier = tierOf(a.kind);
    const label = ACTION_LABELS[a.kind] || a.kind;
    if (a.kind === 'send_message') return `${label} → ${a.channel_id ? channelName(a.channel_id) : 'olay kanalı'}: “${String(a.template || '').slice(0, 60)}”${tier ? ` [${tier}]` : ''}`;
    if (a.kind === 'grant_role' || a.kind === 'revoke_role') return `${label}: ${roleName(a.role_id)}${tier ? ` [${tier}]` : ''}`;
    if (a.kind === 'timeout_member') return `${label}: ${a.minutes ?? '?'} dk${tier ? ` [${tier}]` : ''}`;
    return `${label}${tier ? ` [${tier}]` : ''}`;
  };
  const ruleNameOf = (ruleId) => rules.find((r) => String(r.id) === String(ruleId))?.name || String(ruleId || '—').slice(0, 8);

  // Node-graph view (FLOW-WEB-N8N-API): read-only chain rendering of the
  // API graph — the rule stays the source of truth, this never edits.
  const NODE_TYPE_COLORS = { trigger: '#2563eb', condition: '#d97706', action: '#16a34a' };
  const graphNodeLabel = (node) => {
    const entry = { kind: node.kind, ...(node.params || {}) };
    if (node.type === 'trigger') return EVENT_LABELS[node.kind] || node.kind;
    if (node.type === 'condition') return summarizeCondition(entry);
    return summarizeAction(entry);
  };

  const toggleGraph = async (rule) => {
    if (graphByRule[rule.id]) {
      setGraphByRule((g) => { const next = { ...g }; delete next[rule.id]; return next; });
      return;
    }
    setBusyId(rule.id); setActionError('');
    try {
      const res = await axios.get(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/graph`, FLOW_OPTS);
      setGraphByRule((g) => ({ ...g, [rule.id]: res.data }));
    } catch (error) {
      if (error?.response?.status === 403) { setAccessDenied(true); }
      else { setActionError(getRequestError(error, 'Düğüm grafı yüklenemedi. Lütfen tekrar deneyin.')); }
    }
    setBusyId('');
  };

  const buildPayload = () => {
    const conditions = formData.conditions.map((c) => {
      if (c.kind === 'level_at_least') return { kind: c.kind, level: parseInt(c.level, 10) || 0 };
      if (c.kind === 'channel_is') return { kind: c.kind, channel_id: c.channel_id || null };
      return { kind: c.kind, role_id: c.role_id || null };
    }).filter((c) => (c.kind === 'level_at_least' ? c.level >= 1 : (c.role_id || c.channel_id)));
    const actions = formData.actions.map((a) => {
      if (a.kind === 'send_message') return { kind: a.kind, template: a.template, ...(a.channel_id ? { channel_id: a.channel_id } : {}) };
      if (a.kind === 'grant_role' || a.kind === 'revoke_role') return { kind: a.kind, role_id: a.role_id || null };
      return { kind: a.kind, minutes: parseInt(a.minutes, 10) || 0 };
    });
    return {
      name: formData.name.trim(),
      event_type: formData.event_type,
      conditions,
      actions,
      cooldown_seconds: Math.max(0, parseInt(formData.cooldown_seconds, 10) || 0),
    };
  };

  const resetForm = () => {
    setEditingId(null);
    setFormError('');
    setFormData({ name: '', event_type: (catalog.events || [])[0] || 'level_up', cooldown_seconds: 0, conditions: [], actions: [blankAction()] });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    setActionError('');
    const payload = buildPayload();
    if (payload.actions.some((a) => (a.kind === 'grant_role' || a.kind === 'revoke_role') && !a.role_id)) {
      setFormError('Rol eylemi için bir rol seçmelisiniz.'); return;
    }
    if (payload.actions.some((a) => a.kind === 'send_message' && !String(a.template || '').trim())) {
      setFormError('Mesaj eylemi için metin yazmalısınız.'); return;
    }
    if (payload.actions.some((a) => a.kind === 'timeout_member' && (a.minutes < 1 || a.minutes > (limits.timeout_max_minutes || 60)))) {
      setFormError(`Timeout süresi 1-${limits.timeout_max_minutes || 60} dakika arasında olmalıdır.`); return;
    }
    try {
      if (editingId) {
        await axios.put(`${API_BASE_URL}/flows/${activeGuildId}/${editingId}`, payload, FLOW_OPTS);
      } else {
        await axios.post(`${API_BASE_URL}/flows/${activeGuildId}`, payload, FLOW_OPTS);
      }
      resetForm();
      await fetchAll();
    } catch (error) {
      setFormError(getRequestError(error, 'Akış kaydedilemedi. Lütfen tekrar deneyin.'));
    }
  };

  const startEdit = (rule) => {
    setEditingId(rule.id);
    setFormError('');
    setFormData({
      name: rule.name || '',
      event_type: rule.event_type,
      cooldown_seconds: rule.cooldown_seconds ?? 0,
      conditions: (rule.conditions || []).map((c) => ({ ...blankCondition(c.kind), ...c })),
      actions: (rule.actions || []).map((a) => ({ ...blankAction(a.kind), ...a })),
    });
    document.getElementById('flow-form')?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleDelete = async (rule) => {
    if (!window.confirm(`"${rule.name || rule.id}" akışı silinsin mi?`)) return;
    setActionError('');
    try {
      await axios.delete(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}`, FLOW_OPTS);
      if (editingId === rule.id) resetForm();
      await fetchAll();
    } catch (error) {
      setActionError(getRequestError(error, 'Akış silinemedi. Lütfen tekrar deneyin.'));
    }
  };

  const handleDryRun = async (rule) => {
    setBusyId(rule.id); setActionError('');
    try {
      const res = await axios.post(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/dry-run`, {}, FLOW_OPTS);
      setDryRunResult({ ruleId: rule.id, ruleName: rule.name, data: res.data });
      await fetchAll();
    } catch (error) {
      setActionError(getRequestError(error, 'Önizleme çalıştırılamadı. Lütfen tekrar deneyin.'));
    }
    setBusyId('');
  };

  const handleEnable = async (rule) => {
    if (rule.tier === 'L0' && !(rule.dry_run_count > 0)) {
      if (!window.confirm(`"${rule.name}" henüz test çalıştırması yapmadı. Test etmeden etkinleştirilsin mi? Bu seçim denetim kaydına yazılır.`)) return;
      await postEnable(rule, true);
      return;
    }
    await postEnable(rule, false);
  };

  const postEnable = async (rule, l0Bypass) => {
    setBusyId(rule.id); setActionError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/enable`, l0Bypass ? { l0_bypass: true } : {}, FLOW_OPTS);
      await fetchAll();
    } catch (error) {
      const detail = error?.response?.data?.detail;
      if (detail === 'kill_switch_global') {
        setActionError('Akışlar global olarak kapalı (FLOW_ENABLED). Kural etkinleştirilemedi; bot sahibi anahtarı açana kadar bekleyin.');
      } else {
        setActionError(getRequestError(error, 'Akış etkinleştirilemedi. Lütfen tekrar deneyin.'));
      }
    }
    setBusyId('');
  };

  const handleDisable = async (rule) => {
    setBusyId(rule.id); setActionError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/disable`, {}, FLOW_OPTS);
      await fetchAll();
    } catch (error) {
      setActionError(getRequestError(error, 'Akış devre dışı bırakılamadı. Lütfen tekrar deneyin.'));
    }
    setBusyId('');
  };

  const updateCondition = (i, patch) => setFormData((f) => ({ ...f, conditions: f.conditions.map((c, idx) => (idx === i ? { ...c, ...patch } : c)) }));
  const updateAction = (i, patch) => setFormData((f) => ({ ...f, actions: f.actions.map((a, idx) => (idx === i ? { ...a, ...patch } : a)) }));
  const insertTemplateVar = (i, v) => updateAction(i, { template: `${formData.actions[i].template || ''}{${v}}` });

  const badge = (text, color) => (
    <span style={{ background: color, color: '#ffffff', borderRadius: '999px', padding: '2px 10px', fontSize: '12px', fontWeight: 600, whiteSpace: 'nowrap' }}>{text}</span>
  );
  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const smallBtn = { display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '6px 12px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: '#ffffff', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '13px' };

  if (accessDenied) {
    return (
      <div style={{ padding: '24px', maxWidth: '720px' }}>
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}><Workflow size={22} /> Akışlar</h2>
        <div style={{ border: '1px solid #fecaca', background: 'rgba(220, 38, 38, 0.06)', borderRadius: '12px', padding: '20px', display: 'grid', gap: '8px' }}>
          <strong style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#b91c1c' }}><ShieldAlert size={18} /> Bu sunucuya erişim reddedildi</strong>
          <p style={{ margin: 0, color: 'var(--text-muted)' }}>
            Seçili sunucu için akışları görüntüleme yetkiniz yok. Panel yalnızca OAuth ile erişebildiğiniz sunucuları listeler;
            sunucu değiştirdikten sonra sayfayı yenilemeyi deneyin. Yetkiniz yoksa sunucu yöneticisinden panel erişimi isteyin.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: '24px' }}>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}><Workflow size={22} /> Akışlar</h2>
      <p style={{ color: 'var(--text-muted)', maxWidth: '820px' }}>
        Olay → koşul → eylem otomasyonları. Kural; bot yetkisi ∩ kural sahibinin yetkisi ∩ etkinleştirme anındaki yetki anlık görüntüsü
        tavanına tabidir — panel bu tavanı aşamaz. Etkinleştirmeden önce önizleme (dry-run) çalıştırılması gerekir; canlıda yaptığı her
        şey alttaki çalışma geçmişine yazılır.
      </p>

      {switches.kill_switch_global && (
        <div style={{ border: '1px solid #fecaca', background: 'rgba(220, 38, 38, 0.06)', borderRadius: '12px', padding: '14px 18px', marginBottom: '12px', display: 'flex', gap: '10px', alignItems: 'flex-start' }} role="alert">
          <Lock size={18} style={{ color: '#b91c1c', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong style={{ color: '#b91c1c' }}>Akışlar global olarak kapalı (kill switch)</strong>
            <p style={{ margin: '4px 0 0', color: 'var(--text-muted)' }}>
              Bot sahibi <code>FLOW_ENABLED</code> anahtarını açana kadar hiçbir kural etkinleştirilemez ve çalışmaz.
              Kurulu kurallar korunur; kural oluşturup düzenleyebilirsiniz.
            </p>
          </div>
        </div>
      )}
      {switches.guild_suspended && (
        <div style={{ border: '1px solid #fde68a', background: 'rgba(217, 119, 6, 0.08)', borderRadius: '12px', padding: '14px 18px', marginBottom: '12px', display: 'flex', gap: '10px', alignItems: 'flex-start' }} role="alert">
          <Lock size={18} style={{ color: '#b45309', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong style={{ color: '#b45309' }}>Bu sunucu askıya alındı</strong>
            <p style={{ margin: '4px 0 0', color: 'var(--text-muted)' }}>Sunucu düzeyinde akışlar durduruldu; kurallar korunur ancak hiçbiri çalışmaz.</p>
          </div>
        </div>
      )}
      {!switches.kill_switch_global && !switches.guild_suspended && switches.flow_enabled && (
        <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
          Durum: akışlar açık · {statusInfo ? `toplam ${statusInfo.total ?? rules.length} kural` : `${rules.length} kural`}
          {statusInfo?.counts_by_state ? ` (${Object.entries(statusInfo.counts_by_state).map(([s, n]) => `${STATE_LABELS[s] || s}: ${n}`).join(', ')})` : ''}
        </p>
      )}

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {actionError && <div style={{ color: '#dc2626', marginBottom: '12px' }} role="alert">{actionError}</div>}
      {!canWrite && !loading && (
        <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>Salt-okunur panel yetkisine sahipsiniz: akışları görüntüleyebilirsiniz, oluşturma/değiştirme kapalıdır.</p>
      )}

      {/* List is the fallback/read-only surface; the visual editor tab
          exists only for write-permitted members (the APIs re-check
          the same gates server-side regardless). */}
      <div role="tablist" aria-label="Akış görünümü" style={{ display: 'flex', gap: '8px', marginBottom: '18px' }}>
        <button type="button" role="tab" aria-selected={viewTab === 'list'} onClick={() => setViewTab('list')} style={{ ...smallBtn, fontWeight: viewTab === 'list' ? 700 : 400, borderColor: viewTab === 'list' ? '#5865F2' : 'var(--panel-border)' }}>
          Liste ve Form
        </button>
        {canWrite && (
          <button type="button" role="tab" aria-selected={viewTab === 'editor'} onClick={() => setViewTab('editor')} style={{ ...smallBtn, fontWeight: viewTab === 'editor' ? 700 : 400, borderColor: viewTab === 'editor' ? '#5865F2' : 'var(--panel-border)' }}>
            <Workflow size={14} /> Görsel Düzenleyici
          </button>
        )}
      </div>

      {dryRunResult && (
        <div style={{ border: '1px solid var(--panel-border)', background: 'var(--card-bg, #ffffff)', borderRadius: '12px', padding: '16px', marginBottom: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><FlaskConical size={18} /> Önizleme: {dryRunResult.ruleName || dryRunResult.ruleId}</strong>
            <button onClick={() => setDryRunResult(null)} style={smallBtn} title="Kapat"><X size={14} /> Kapat</button>
          </div>
          <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
            Bu bir önizlemedir; hiçbir eylem Discord&apos;da uygulanmadı. Yetki tavanı bu önizlemede <strong>doğrulanmadı</strong> —
            kural canlıda çalışırken tavanı bot yeniden denetler, önizleme en fazla fazla söz verebilir, aşamaz.
            {dryRunResult.data.kill_switch_global ? ' Global kill switch kapalı olduğu için kararlar engellendi olarak işaretlendi.' : ''}
            {dryRunResult.data.guild_suspended ? ' Sunucu askıda olduğu için kararlar engellendi olarak işaretlendi.' : ''}
          </p>
          {(dryRunResult.data.decisions || []).length === 0 ? (
            <p style={{ color: 'var(--text-muted)' }}>Koşullar karşılanmadı; eylem üretilmedi.</p>
          ) : (
            <div style={{ display: 'grid', gap: '8px' }}>
              {(dryRunResult.data.decisions || []).map((d, i) => (
                <div key={i} style={{ border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '10px 12px' }}>
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
                    <strong>{ACTION_LABELS[d.action_kind] || d.action_kind || '—'}</strong>
                    {d.action_tier && badge(d.action_tier, '#475569')}
                    {badge(d.outcome || '—', d.outcome === 'dry_run' ? '#d97706' : '#dc2626')}
                    {d.reason && <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{d.reason}</span>}
                  </div>
                  {d.rendered && <p style={{ margin: '6px 0 0', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{d.rendered}</p>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {viewTab === 'editor' && canWrite ? (
        <FlowGraphEditor
          guildId={activeGuildId}
          catalog={catalog}
          rules={rules}
          roles={roles}
          channels={channels}
          locked={locked}
          killSwitchGlobal={switches.kill_switch_global}
          guildSuspended={switches.guild_suspended}
          initialRuleId={editorRuleId}
          onRuleChange={setEditorRuleId}
          onAfterChange={fetchAll}
        />
      ) : (
      <>
      {loading ? (
        <p>Yükleniyor...</p>
      ) : rules.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>Bu sunucuda henüz akış kuralı yok. Aşağıdan ilk kuralı tanımlayın.</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(340px, 100%), 1fr))', gap: '20px', marginBottom: '28px' }}>
          {rules.map((rule) => {
            const isEnabled = rule.state === 'enabled';
            return (
              <div key={rule.id} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px', display: 'grid', gap: '8px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px' }}>
                  <strong style={{ wordBreak: 'break-word' }}>{rule.name || '(adsız kural)'}</strong>
                  <span style={{ display: 'flex', gap: '6px', flexShrink: 0 }}>
                    {rule.tier && badge(rule.tier, '#475569')}
                    {badge(STATE_LABELS[rule.state] || rule.state, STATE_COLORS[rule.state] || '#64748b')}
                  </span>
                </div>
                <p style={{ margin: 0, fontSize: '14px' }}>
                  <strong>Olay:</strong> {EVENT_LABELS[rule.event_type] || rule.event_type}
                </p>
                <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>
                  <strong>Koşullar:</strong> {(rule.conditions || []).length ? (rule.conditions || []).map(summarizeCondition).join(' · ') : '— (koşulsuz)'}
                </p>
                <div style={{ display: 'grid', gap: '4px' }}>
                  {(rule.actions || []).map((a, i) => (
                    <p key={i} style={{ margin: 0, fontSize: '13px' }}>{summarizeAction(a)}</p>
                  ))}
                </div>
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
                  Bekleme: {rule.cooldown_seconds ?? 0}sn · Test çalıştırması: {rule.dry_run_count ?? 0}
                  {rule.version ? ` · Sürüm: ${String(rule.version).slice(0, 8)}` : ''}
                  {rule.created_by ? ` · Sahibi: ${String(rule.created_by).slice(0, 10)}…` : ''}
                  {` · Yetki anlık görüntüsü: ${(rule.owner_role_ids_snapshot || []).length} rol`}
                </p>
                {locked && !isEnabled && (
                  <p style={{ margin: 0, fontSize: '12px', color: '#b45309', display: 'flex', gap: '6px', alignItems: 'center' }}>
                    <Lock size={13} /> {switches.kill_switch_global ? 'Global kill switch kapalıyken kural etkinleştirilemez.' : 'Sunucu askıdayken kural etkinleştirilemez.'}
                  </p>
                )}
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  <button disabled={busyId === rule.id} onClick={() => toggleGraph(rule)} style={smallBtn} title="Düğüm grafını göster/gizle">
                    <Workflow size={14} /> {graphByRule[rule.id] ? 'Grafı Gizle' : 'Düğüm Grafı'}
                  </button>
                </div>
                {graphByRule[rule.id] && (
                  <div style={{ display: 'grid', gap: '6px' }}>
                    <div style={{ display: 'flex', gap: '6px', alignItems: 'stretch', overflowX: 'auto', paddingBottom: '4px' }}>
                      {(graphByRule[rule.id].graph?.nodes || []).map((node, i, arr) => (
                        <span key={node.id} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                          <span style={{ border: `2px solid ${NODE_TYPE_COLORS[node.type] || '#64748b'}`, borderRadius: '8px', padding: '6px 10px', fontSize: '12px', fontWeight: 600, whiteSpace: 'nowrap', background: 'var(--card-bg, #ffffff)' }}>
                            {graphNodeLabel(node)}
                          </span>
                          {i < arr.length - 1 && <span aria-hidden="true" style={{ color: 'var(--text-muted)', fontWeight: 700 }}>→</span>}
                        </span>
                      ))}
                    </div>
                    <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '11px' }}>
                      Kaynak: {graphByRule[rule.id].source === 'stored' ? 'kayıtlı graf' : 'kuraldan üretilmiş yerleşim'} · düzenlenebilir graf API üzerinden yazılır; bu görünüm değiştiremez.
                    </p>
                  </div>
                )}
                {canWrite && (
                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '4px' }}>
                    {isEnabled ? (
                      <button disabled={busyId === rule.id} onClick={() => handleDisable(rule)} style={{ ...smallBtn, borderColor: '#dc2626', color: '#dc2626' }} title="Kuralı devre dışı bırak">
                        <Lock size={14} /> Devre Dışı Bırak
                      </button>
                    ) : (
                      <button
                        disabled={busyId === rule.id || locked}
                        onClick={() => handleEnable(rule)}
                        style={{ ...smallBtn, opacity: locked ? 0.5 : 1, cursor: locked ? 'not-allowed' : 'pointer' }}
                        title={locked ? 'Kill switch kapalıyken etkinleştirilemez' : 'Kuralı etkinleştir'}
                      >
                        <Play size={14} /> Etkinleştir
                      </button>
                    )}
                    <button disabled={busyId === rule.id} onClick={() => handleDryRun(rule)} style={smallBtn} title="Hiçbir şey çalıştırmadan önizle">
                      <FlaskConical size={14} /> Önizle (Dry-run)
                    </button>
                    <button onClick={() => startEdit(rule)} style={smallBtn} title="Düzenle"><Pencil size={14} /> Düzenle</button>
                    <button onClick={() => { setEditorRuleId(rule.id); setViewTab('editor'); window.scrollTo({ top: 0, behavior: 'smooth' }); }} style={smallBtn} title="Görsel düzenleyicide aç"><Workflow size={14} /> Graf Editörü</button>
                    <button onClick={() => handleDelete(rule)} style={{ ...smallBtn, color: '#dc2626', borderColor: '#fecaca' }} title="Sil"><Trash2 size={14} /> Sil</button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {canWrite && (
        <form id="flow-form" onSubmit={handleSubmit} style={{ display: 'grid', gap: '12px', maxWidth: '760px', marginBottom: '32px' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Plus size={18} /> {editingId ? 'Akışı Düzenle' : 'Yeni Akış'}
            <span style={{ color: 'var(--text-muted)', fontSize: '13px', fontWeight: 400 }}>({rules.length}/{limits.max_rules_per_guild ?? 50} kural)</span>
          </h3>
          {editingId && <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '13px' }}>Düzenlenen etkin kural, kaydedildikten sonra yeniden test edilmek üzere “testte” durumuna döner.</p>}
          {formError && <div style={{ color: '#dc2626' }} role="alert">{formError}</div>}

          <input style={inputStyle} placeholder="Kural adı (örn. Seviye 15 ödülü)" value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} required />
          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
            <select style={{ ...inputStyle, flex: '1 1 220px' }} value={formData.event_type} onChange={(e) => setFormData({ ...formData, event_type: e.target.value })} aria-label="Olay">
              {(catalog.events || FALLBACK_CATALOG.events).map((ev) => (
                <option key={ev} value={ev}>{EVENT_LABELS[ev] || ev}</option>
              ))}
            </select>
            <input style={{ ...inputStyle, flex: '1 1 160px' }} type="number" min="0" max="86400" placeholder="Bekleme (sn)" value={formData.cooldown_seconds} onChange={(e) => setFormData({ ...formData, cooldown_seconds: e.target.value })} aria-label="Bekleme saniye" />
          </div>

          <div style={{ display: 'grid', gap: '8px' }}>
            <strong style={{ fontSize: '14px' }}>Koşullar (hepsi birlikte, en fazla {limits.max_conditions_per_rule})</strong>
            {formData.conditions.map((c, i) => (
              <div key={i} style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                <select style={{ ...inputStyle, flex: '1 1 180px' }} value={c.kind} onChange={(e) => updateCondition(i, { ...blankCondition(e.target.value), kind: e.target.value })} aria-label="Koşul türü">
                  {(catalog.condition_kinds || FALLBACK_CATALOG.condition_kinds).map((k) => (
                    <option key={k} value={k}>{CONDITION_LABELS[k] || k}</option>
                  ))}
                </select>
                {c.kind === 'level_at_least' && (
                  <input style={{ ...inputStyle, flex: '1 1 120px' }} type="number" min="1" placeholder="Seviye" value={c.level} onChange={(e) => updateCondition(i, { level: e.target.value })} aria-label="Seviye eşiği" />
                )}
                {(c.kind === 'actor_has_role' || c.kind === 'actor_lacks_role') && (
                  <select style={{ ...inputStyle, flex: '1 1 180px' }} value={c.role_id} onChange={(e) => updateCondition(i, { role_id: e.target.value })} aria-label="Koşul rolü">
                    <option value="">Rol seçin…</option>
                    {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
                  </select>
                )}
                {c.kind === 'channel_is' && (
                  <select style={{ ...inputStyle, flex: '1 1 180px' }} value={c.channel_id} onChange={(e) => updateCondition(i, { channel_id: e.target.value })} aria-label="Koşul kanalı">
                    <option value="">Kanal seçin…</option>
                    {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name} ({ch.kind})</option>)}
                  </select>
                )}
                <button type="button" onClick={() => setFormData((f) => ({ ...f, conditions: f.conditions.filter((_, idx) => idx !== i) }))} style={{ ...smallBtn, color: '#dc2626' }} title="Koşulu kaldır"><Trash2 size={14} /></button>
              </div>
            ))}
            <div>
              <button type="button" disabled={formData.conditions.length >= (limits.max_conditions_per_rule || 3)} onClick={() => setFormData((f) => ({ ...f, conditions: [...f.conditions, blankCondition()] }))} style={smallBtn}>
                <Plus size={14} /> Koşul ekle
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gap: '10px' }}>
            <strong style={{ fontSize: '14px' }}>Eylemler (en fazla {limits.max_actions_per_rule})</strong>
            {formData.actions.map((a, i) => (
              <div key={i} style={{ border: '1px solid var(--panel-border)', borderRadius: '10px', padding: '12px', display: 'grid', gap: '8px' }}>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                  <select style={{ ...inputStyle, flex: '1 1 200px' }} value={a.kind} onChange={(e) => updateAction(i, { ...blankAction(e.target.value), kind: e.target.value })} aria-label="Eylem türü">
                    {(catalog.actions || FALLBACK_CATALOG.actions).map((act) => (
                      <option key={act.kind} value={act.kind}>{ACTION_LABELS[act.kind] || act.kind} ({act.tier})</option>
                    ))}
                  </select>
                  {tierOf(a.kind) && badge(`Katman ${tierOf(a.kind)}`, tierOf(a.kind) === 'L0' ? '#16a34a' : tierOf(a.kind) === 'L1' ? '#d97706' : '#dc2626')}
                  {formData.actions.length > 1 && (
                    <button type="button" onClick={() => setFormData((f) => ({ ...f, actions: f.actions.filter((_, idx) => idx !== i) }))} style={{ ...smallBtn, color: '#dc2626' }} title="Eylemi kaldır"><Trash2 size={14} /></button>
                  )}
                </div>
                {a.kind === 'send_message' && (
                  <>
                    <select style={inputStyle} value={a.channel_id} onChange={(e) => updateAction(i, { channel_id: e.target.value })} aria-label="Mesaj kanalı">
                      <option value="">Kanal: olayın kanalı</option>
                      {channels.filter((ch) => ch.kind === 'metin').map((ch) => <option key={ch.id} value={ch.id}>#{ch.name}</option>)}
                    </select>
                    <textarea style={inputStyle} placeholder="Mesaj metni (en fazla 2000 karakter)" rows={3} maxLength={limits.max_template_chars || 2000} value={a.template} onChange={(e) => updateAction(i, { template: e.target.value })} aria-label="Mesaj metni" />
                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Değişkenler:</span>
                      {(catalog.template_vars || FALLBACK_CATALOG.template_vars).map((v) => (
                        <button type="button" key={v} onClick={() => insertTemplateVar(i, v)} style={{ ...smallBtn, padding: '2px 8px', fontSize: '12px' }} title="Metne ekle"><code>{`{${v}}`}</code></button>
                      ))}
                    </div>
                  </>
                )}
                {(a.kind === 'grant_role' || a.kind === 'revoke_role') && (
                  <select style={inputStyle} value={a.role_id} onChange={(e) => updateAction(i, { role_id: e.target.value })} aria-label="Hedef rol">
                    <option value="">Rol seçin…</option>
                    {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
                  </select>
                )}
                {a.kind === 'timeout_member' && (
                  <input style={inputStyle} type="number" min="1" max={limits.timeout_max_minutes || 60} placeholder={`Süre (dk, 1-${limits.timeout_max_minutes || 60})`} value={a.minutes} onChange={(e) => updateAction(i, { minutes: e.target.value })} aria-label="Timeout dakika" />
                )}
              </div>
            ))}
            <div>
              <button type="button" disabled={formData.actions.length >= (limits.max_actions_per_rule || 3)} onClick={() => setFormData((f) => ({ ...f, actions: [...f.actions, blankAction()] }))} style={smallBtn}>
                <Plus size={14} /> Eylem ekle
              </button>
            </div>
            {formData.actions.some((a) => a.kind === 'timeout_member') && (
              <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
                Timeout eylemi cezalandırıcıdır: en fazla {limits.timeout_max_minutes || 60} dk uygulanır ve kişinin kendi başına tekrar tetiklemesini önlemek için uzun bir bekleme (örn. 3600 sn) önerilir.
              </p>
            )}
          </div>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button type="submit" style={{ display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'center', padding: '10px 20px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' }}>
              <Plus size={18} /> {editingId ? 'Değişiklikleri Kaydet' : 'Kaydet'}
            </button>
            {editingId && (
              <button type="button" onClick={resetForm} style={smallBtn}><X size={14} /> Düzenlemeyi iptal et</button>
            )}
          </div>
        </form>
      )}

      <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>Çalışma Geçmişi</h3>
      <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap', marginBottom: '12px' }}>
        <select
          style={{ ...inputStyle, maxWidth: '320px' }}
          value={auditRuleFilter}
          onChange={(e) => { setAuditRuleFilter(e.target.value); fetchExecutions(e.target.value); }}
          aria-label="Kural filtresi"
        >
          <option value="">Tüm kurallar</option>
          {rules.map((r) => <option key={r.id} value={r.id}>{r.name || r.id}</option>)}
        </select>
        <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{executions.length} kayıt (en yeni üstte)</span>
      </div>
      {executions.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>Henüz çalışma kaydı yok. Önizleme çalıştırmaları ve canlı çalıştırmalar burada listelenir.</p>
      ) : (
        <div style={{ overflowX: 'auto', border: '1px solid var(--panel-border)', borderRadius: '12px' }}>
          <table style={{ borderCollapse: 'collapse', width: '100%', minWidth: '760px', fontSize: '13px' }}>
            <thead>
              <tr>
                {['Zaman', 'Kural', 'Tetik', 'Eylem', 'Sonuç', 'Neden', 'Hedef', 'Önizleme'].map((h) => (
                  <th key={h} style={{ textAlign: 'left', padding: '10px 12px', borderBottom: '1px solid var(--panel-border)', whiteSpace: 'nowrap', background: 'var(--card-bg, #ffffff)' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {executions.map((ex) => (
                <tr key={ex.execution_id || `${ex.rule_id}-${ex.created_at}`}>
                  <td style={{ padding: '8px 12px', whiteSpace: 'nowrap' }}>{ex.created_at ? String(ex.created_at).replace('T', ' ').slice(0, 19) : '—'}</td>
                  <td style={{ padding: '8px 12px' }}>{ruleNameOf(ex.rule_id)}</td>
                  <td style={{ padding: '8px 12px' }}>{EVENT_LABELS[ex.trigger_type] || ex.trigger_type || '—'}</td>
                  <td style={{ padding: '8px 12px' }}>{ex.action_kind ? `${ACTION_LABELS[ex.action_kind] || ex.action_kind}${ex.action_tier ? ` [${ex.action_tier}]` : ''}` : '—'}</td>
                  <td style={{ padding: '8px 12px' }}>{badge(ex.outcome || '—', ex.outcome === 'executed' ? '#16a34a' : ex.outcome === 'dry_run' ? '#d97706' : '#dc2626')}</td>
                  <td style={{ padding: '8px 12px' }}>{ex.reason_code || '—'}</td>
                  <td style={{ padding: '8px 12px' }}>
                    {[
                      ex.target_role_id ? roleName(ex.target_role_id) : '',
                      ex.target_channel_id ? channelName(ex.target_channel_id) : '',
                      ex.target_name ? String(ex.target_name) : (ex.trigger_actor_id ? String(ex.trigger_actor_id).slice(0, 10) : ''),
                    ].filter(Boolean).join(' · ') || '—'}
                  </td>
                  <td style={{ padding: '8px 12px', whiteSpace: 'nowrap' }}>
                    {ex.rendered_preview_len != null ? `${ex.rendered_preview_len} kr` : '—'}
                    {ex.rendered_preview_hash ? <span style={{ color: 'var(--text-muted)' }}> · {String(ex.rendered_preview_hash).slice(0, 8)}</span> : ''}
                    {ex.depth != null && ex.depth !== 0 ? <span style={{ color: 'var(--text-muted)' }}> · d={ex.depth}</span> : ''}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      </>
      )}
    </div>
  );
};

export default FlowsPage;
