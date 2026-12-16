import { useState, useEffect, useContext, useCallback, useRef, lazy, Suspense } from 'react';
import { Workflow, Plus, Trash2, Play, Pencil, Lock, ShieldAlert, FlaskConical, X, MessageCircle, Volume2, TrendingUp } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
// Lazy: the graph editor (47kB source) is only needed on the editor tab;
// the flows list must not pay for it on first load of this route.
const FlowGraphEditor = lazy(() => import('../components/FlowGraphEditor'));
import { useModalDialog } from '../hooks/useModalDialog';
import { presetDraftGraph, normalizeMembers } from '../components/flowCatalog';
import {
  WIZARD_CARD_IDS, WIZARD_CHOICES, wizardDefaults, wizardParamDefault,
  wizardPreview, wizardRequest, wizardGateWarnings,
} from '../components/flowWizard';
import { flowGateState, mergeSwitchSources, recentExecutionsByRule } from '../components/flowObservability';
import {
  parseFlowSaveError, localizeFlowSaveError, findLikelyOffendingFormIssue,
} from '../components/flowSaveErrors';

// Logic flows (event -> conditions -> allowlisted actions). The API is
// the authority: closed vocabularies + caps come from the live catalog
// endpoint, kill switches ride on every list/status/catalog response,
// and created_by is bound to the JWT user server-side (§4.1 ceiling —
// this page only relocates the form, it never widens authority).
const EVENT_LABEL_KEYS = {
  level_up: 'flows.event_level_up',
  voice_join: 'flows.event_voice_join',
  voice_leave: 'flows.event_voice_leave',
  member_join: 'flows.event_member_join',
  message_created: 'flows.graph_editor.event_message_created',
};
const ACTION_LABEL_KEYS = {
  send_message: 'flows.action_send_message',
  grant_role: 'flows.action_grant_role',
  revoke_role: 'flows.action_revoke_role',
  timeout_member: 'flows.action_timeout_member',
  add_reaction: 'flows.graph_editor.action_add_reaction',
  untimeout_member: 'flows.graph_editor.action_untimeout_member',
  set_nickname: 'flows.graph_editor.action_set_nickname',
  grant_xp: 'flows.graph_editor.action_grant_xp',
  grant_coins: 'flows.graph_editor.action_grant_coins',
  send_embed: 'flows.graph_editor.action_send_embed',
  invoke_command: 'flows.graph_editor.action_invoke_command',
};
const CONDITION_LABEL_KEYS = {
  level_at_least: 'flows.condition_level_at_least',
  actor_has_role: 'flows.condition_actor_has_role',
  actor_lacks_role: 'flows.condition_actor_lacks_role',
  channel_is: 'flows.condition_channel_is',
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
};
const CONTENT_CONDITION_KINDS_FORM = ['content_exact', 'content_prefix', 'content_contains', 'content_word'];
const STATE_LABEL_KEYS = {
  draft: 'flows.state_draft',
  testing: 'flows.state_testing',
  enabled: 'flows.state_enabled',
  suspended: 'flows.state_suspended',
  disabled: 'flows.state_disabled',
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
const STATE_COLORS = {
  draft: '#64748b',
  testing: '#92400e',
  enabled: '#15803d',
  suspended: '#b91c1c',
  disabled: '#475569',
};
const FALLBACK_CATALOG = {
  // Mirrors core.flows vocabularies, but every kind the live catalog
  // has not confirmed yet is listed as unavailable (disabled-with-
  // reason in the editor palette) instead of being hidden silently:
  // the fallback only ever enables the Phase-3 base kinds it knows
  // the API accepts, and the live catalog replaces this wholesale.
  is_fallback_catalog: true,
  events: ['level_up', 'voice_join', 'voice_leave', 'member_join', 'message_created'],
  actions: [
    { kind: 'send_message', tier: 'L0' },
    { kind: 'grant_role', tier: 'L1' },
    { kind: 'revoke_role', tier: 'L1' },
    { kind: 'timeout_member', tier: 'L2' },
    { kind: 'invoke_command', tier: 'L2' },
  ],
  actions_unavailable: ['send_embed', 'add_reaction', 'set_nickname', 'grant_xp', 'grant_coins', 'untimeout_member'],
  condition_kinds: ['level_at_least', 'actor_has_role', 'actor_lacks_role', 'channel_is',
    'content_exact', 'content_prefix', 'content_contains', 'content_word'],
  condition_kinds_unavailable: ['actor_is', 'msg_burst', 'voice_minutes_at_least', 'stream_minutes_at_least',
    'content_has_attachment', 'content_length_at_least', 'hour_in_window', 'member_count_at_least', 'account_age_days_at_least'],
  template_vars: ['user', 'user.id', 'user.name', 'server.name', 'channel', 'role', 'level'],
  rule_states: ['draft', 'testing', 'enabled', 'suspended', 'disabled'],
  limits: {
    max_rules_per_guild: 50,
    max_actions_per_rule: 3,
    max_conditions_per_rule: 3,
    max_template_chars: 2000,
    timeout_max_minutes: 60,
    content_literal_max_chars: 128,
    slowmode_max_seconds: 3600,
    burst_max_count: 100,
    burst_max_window_seconds: 600,
    voice_minutes_max: 10080,
    stream_minutes_max: 10080,
    embed_title_max_chars: 256,
    embed_description_max_chars: 4096,
    embed_footer_max_chars: 2048,
  },
};
const blankCondition = (kind) => ({ kind: kind || 'level_at_least', level: 15, role_id: '', channel_id: '', literal: '', actor_id: '' });
const blankAction = (kind) => ({ kind: kind || 'send_message', template: '', channel_id: '', role_id: '', minutes: 10, emoji: '' });
const FLOW_OPTS = { skipForbiddenLogout: true };

const FlowsPage = () => {
  const { activeGuildId, guildPermission, channelMap, roleMap } = useContext(GuildContext);
  const { t, locale } = useLocale();
  const eventLabel = (k) => (EVENT_LABEL_KEYS[k] ? t(EVENT_LABEL_KEYS[k]) : k);
  const actionLabel = (k) => (ACTION_LABEL_KEYS[k] ? t(ACTION_LABEL_KEYS[k]) : k);
  const conditionLabel = (k) => (CONDITION_LABEL_KEYS[k] ? t(CONDITION_LABEL_KEYS[k]) : k);
  const stateLabel = (k) => (STATE_LABEL_KEYS[k] ? t(STATE_LABEL_KEYS[k]) : k);
  const outcomeLabel = (k) => (k && OUTCOME_LABEL_KEYS[k] ? t(OUTCOME_LABEL_KEYS[k]) : k || '—');
  const reasonLabel = (k) => (k && REASON_LABEL_KEYS[k] ? t(REASON_LABEL_KEYS[k]) : k || '—');
  const channelKindLabel = (k) => t(k === 'voice' ? 'flows.kind_voice' : 'flows.kind_text');
  // Plain-language tier labels (verified in core/flows.py can_enable /
  // l2_approval_denial): L0 = message-only (preview, or a recorded
  // bypass confirm), L1 = a preview of the current version is required
  // before first enable, L2 = preview plus a second person (not the
  // author) must enable it, L3 = unknown action, can never go live.
  // The code is kept as a suffix / title, never shown bare alone.
  const TIER_PLAIN_KEYS = { L0: 'flows.tier_plain_l0', L1: 'flows.tier_plain_l1', L2: 'flows.tier_plain_l2', L3: 'flows.tier_plain_l3' };
  const TIER_TITLE_KEYS = { L0: 'flows.tier_title_l0', L1: 'flows.tier_title_l1', L2: 'flows.tier_title_l2', L3: 'flows.tier_title_l3' };
  const tierPlainLabel = (tier) => (TIER_PLAIN_KEYS[tier] ? t(TIER_PLAIN_KEYS[tier]) : tier || '');
  const tierChipLabel = (tier) => (tier ? `${tierPlainLabel(tier)} (${tier})` : '');
  const tierChipTitle = (tier) => (tier && TIER_TITLE_KEYS[tier] ? t(TIER_TITLE_KEYS[tier]) : undefined);
  const tierChipColor = (tier) => (tier === 'L0' ? '#15803d' : tier === 'L1' ? '#92400e' : '#b91c1c');
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const [rules, setRules] = useState([]);
  const [presets, setPresets] = useState([]);
  const [presetDraft, setPresetDraft] = useState(null);
  const [presetDraftNonce, setPresetDraftNonce] = useState(0);
  // Preset quick-create modal: { preset, values, name, error, busy, created }
  const [presetCreate, setPresetCreate] = useState(null);
  const presetDialogRef = useModalDialog(!!presetCreate, () => { if (!presetCreate?.busy) setPresetCreate(null); });
  // Guided quick-create wizard (persona P20/P09): one plain-language
  // choice at a time, mapped onto the existing preset/direct create
  // paths by flowWizard. Values hold every card's fields at once so
  // switching cards never loses typed input.
  const [wizardChoice, setWizardChoice] = useState('reaction');
  const [wizardStep, setWizardStep] = useState('pick'); // pick | preview | done
  const [wizardValues, setWizardValues] = useState(() => ({
    ...wizardDefaults('reaction', null, ''),
    ...wizardDefaults('voice_message', null, ''),
    role: '',
    ...wizardDefaults('level', null, ''),
  }));
  const [wizardBusy, setWizardBusy] = useState(false);
  const [wizardError, setWizardError] = useState('');
  const [wizardCreated, setWizardCreated] = useState(null);
  const [secondaryNotice, setSecondaryNotice] = useState('');
  const [catalog, setCatalog] = useState(FALLBACK_CATALOG);
  const [statusInfo, setStatusInfo] = useState(null);
  const [executions, setExecutions] = useState([]);
  const [recentExecutions, setRecentExecutions] = useState([]);
  const [recentLoaded, setRecentLoaded] = useState(false);
  const [auditRuleFilter, setAuditRuleFilter] = useState('');
  const [roles, setRoles] = useState([]);
  const [channels, setChannels] = useState([]);
  const [members, setMembers] = useState([]);
  const [switches, setSwitches] = useState({ flow_enabled: true, kill_switch_global: false, guild_suspended: false });
  const [loading, setLoading] = useState(true);
  const [accessDenied, setAccessDenied] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [formError, setFormError] = useState('');
  const [formErrorField, setFormErrorField] = useState('');
  const [flowStatus, setFlowStatus] = useState('');
  const pendingEditorFocusRef = useRef(false);
  const viewTabRefs = useRef({});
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
      setLoadError(getRequestError(error, t('flows.error_executions_load')));
    }
  }, [activeGuildId, t]);

  // Unfiltered copy for the per-rule mini-lists (rule cards, form
  // editor, graph editor inspector). Kept separate from `executions`
  // so the history filter never starves the cards; same existing GET.
  const fetchRecentExecutions = useCallback(async () => {
    try {
      const res = await axios.get(`${API_BASE_URL}/flows/${activeGuildId}/executions?limit=100`, FLOW_OPTS);
      setRecentExecutions(res.data.executions || []);
      setRecentLoaded(true);
    } catch (error) {
      if (error?.response?.status === 403) { setAccessDenied(true); return; }
      setRecentLoaded(false);
    }
  }, [activeGuildId]);

  const fetchAll = useCallback(async () => {
    if (!activeGuildId) return;
    setLoading(true);
    setSecondaryNotice('');
    try {
      // Secondary surfaces (catalog/status/presets) never block the
      // rule list, but a failure must be visible — silently falling
      // back to the baked-in catalog hid outages (states audit).
      const notices = [];
      const noteSecondary = (key, fallback) => (error) => {
        if (error?.response?.status === 403) throw error;
        notices.push(t(key) || fallback);
        return null;
      };
      const [listRes, catalogRes, statusRes, presetsRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/flows/${activeGuildId}`, FLOW_OPTS),
        axios.get(`${API_BASE_URL}/flows/${activeGuildId}/catalog`, FLOW_OPTS)
          .catch(noteSecondary('flows.error_catalog_load')),
        axios.get(`${API_BASE_URL}/flows/${activeGuildId}/status`, FLOW_OPTS)
          .catch(noteSecondary('flows.error_status_load')),
        axios.get(`${API_BASE_URL}/flows/presets?guild_id=${encodeURIComponent(activeGuildId)}`, FLOW_OPTS)
          .catch(noteSecondary('flows.error_presets_load')),
      ]);
      if (notices.length) setSecondaryNotice(notices.join(' '));
      setRules(listRes.data.rules || []);
      setSwitches({
        flow_enabled: listRes.data.flow_enabled !== false,
        kill_switch_global: !!listRes.data.kill_switch_global,
        guild_suspended: !!listRes.data.guild_suspended,
      });
      if (catalogRes?.data) {
        const mergedCatalog = { ...FALLBACK_CATALOG, ...catalogRes.data, limits: { ...FALLBACK_CATALOG.limits, ...(catalogRes.data.limits || {}) } };
        // A live catalog supersedes the fallback wholesale: drop the
        // fallback markers so its unavailable lists stop disabling
        // kinds the server just advertised.
        delete mergedCatalog.is_fallback_catalog;
        delete mergedCatalog.condition_kinds_unavailable;
        delete mergedCatalog.actions_unavailable;
        setCatalog(mergedCatalog);
        setSwitches((s) => ({
          flow_enabled: catalogRes.data.flow_enabled !== false ? s.flow_enabled : false,
          kill_switch_global: s.kill_switch_global || !!catalogRes.data.kill_switch_global,
          guild_suspended: s.guild_suspended || !!catalogRes.data.guild_suspended,
        }));
      }
      if (statusRes?.data) {
        setStatusInfo(statusRes.data);
        // Status carries the same switches; fold them in without
        // losing a blocking signal already seen on list/catalog.
        setSwitches((s) => mergeSwitchSources(s, statusRes.data));
      }
      if (presetsRes?.data) setPresets(presetsRes.data.presets || []);
      setAccessDenied(false);
      setLoadError('');
    } catch (error) {
      if (error?.response?.status === 403) {
        setAccessDenied(true);
      } else {
        setLoadError(getRequestError(error, t('flows.error_load')));
      }
    }
    // Helper lists (role/channel picks) must never break the page.
    const [rolesRes, channelsRes, membersRes] = await Promise.allSettled([
      axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`, FLOW_OPTS),
      axios.get(`${API_BASE_URL}/discord-channels/${activeGuildId}`, FLOW_OPTS),
      // Best-effort member list for the actor_is picker fallback, the
      // preset-modal user select, and rule-summary name labels; a failed
      // fetch just leaves the snowflake text input in the editor.
      // INTENTIONALLY no q/limit/offset params: the bare-list shape is
      // load-bearing for those continuous consumers, and the graph
      // editor's actor picker does its own debounced paged fetch
      // (q, limit=50, offset=0 + load-more) via its guildId prop.
      axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`, FLOW_OPTS),
    ]);
    if (membersRes.status === 'fulfilled') {
      // Same normaliser the graph editor's actor picker uses, so the
      // /discord-members payload (bare [{id, username, avatar}] array)
      // lands on one {id, name} shape everywhere (preset modal too).
      setMembers(normalizeMembers(membersRes.value.data));
    }
    if (rolesRes.status === 'fulfilled') setRoles(rolesRes.value.data.roles || []);
    if (channelsRes.status === 'fulfilled') {
      const d = channelsRes.value.data || {};
      const merged = [
        ...(d.text_channels || []).map((c) => ({ id: String(c.channel_id || c.id), name: c.channel_name || c.name, kind: 'text' })),
        ...(d.voice_channels || []).map((c) => ({ id: String(c.id), name: c.name, kind: 'voice' })),
      ].filter((c) => c.id && c.name);
      setChannels(merged);
    }
    setLoading(false);
    await fetchExecutions(auditRuleFilter);
    await fetchRecentExecutions();
  }, [activeGuildId, auditRuleFilter, fetchExecutions, fetchRecentExecutions, t]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- data-fetch effect; the initial-load setState is deliberate
      fetchAll();
    }
  }, [activeGuildId, fetchAll]);

  // Opening the visual editor from a rule card unmounts that card (focus
  // would drop to <body>); move focus into the editor's first field once
  // the lazy editor mounts. Retry bridges the Suspense load.
  useEffect(() => {
    if (viewTab !== 'editor' || !pendingEditorFocusRef.current) return;
    let attempts = 0;
    let timer = null;
    const tryFocus = () => {
      const el = document.getElementById('flow-editor-rule-select');
      if (el) { pendingEditorFocusRef.current = false; el.focus?.(); return; }
      attempts += 1;
      if (attempts < 20) timer = setTimeout(tryFocus, 50);
    };
    requestAnimationFrame(tryFocus);
    return () => { if (timer) clearTimeout(timer); };
  }, [viewTab]);

  const onViewTabKeyDown = (e) => {
    const tabs = canWrite ? ['list', 'editor'] : ['list'];
    if (tabs.length < 2) return;
    const current = tabs.indexOf(viewTab);
    let next = null;
    if (e.key === 'ArrowRight') next = tabs[(current + 1) % tabs.length];
    else if (e.key === 'ArrowLeft') next = tabs[(current - 1 + tabs.length) % tabs.length];
    else if (e.key === 'Home') next = tabs[0];
    else if (e.key === 'End') next = tabs[tabs.length - 1];
    else return;
    e.preventDefault();
    setViewTab(next);
    requestAnimationFrame(() => viewTabRefs.current[next]?.focus?.());
  };
  // Editing the form makes a previous list preview stale: clear it
  // instead of leaving a verdict that no longer describes the rule
  // being edited (startEdit also lands here, which is correct).
  useEffect(() => { setDryRunResult(null); }, [formData]);

  // Wizard sensible defaults once helper lists land: first text
  // channel pre-picked, welcome text from the preset row default.
  useEffect(() => {
    if (!channels.length) return;
    setWizardValues((v) => {
      if (v.channel) return v;
      const first = channels.find((c) => c.kind !== 'voice') || channels[0];
      return first ? { ...v, channel: first.id } : v;
    });
  }, [channels]);
  useEffect(() => {
    if (!presets.length) return;
    const row = presets.find((p) => p.name === 'welcome-voice');
    const d = wizardParamDefault(row, 'text', locale);
    if (d) setWizardValues((v) => (v.text ? v : { ...v, text: d }));
  }, [presets, locale]);

  const limits = catalog.limits || FALLBACK_CATALOG.limits;
  const tierOf = (kind) => (catalog.actions || []).find((a) => a.kind === kind)?.tier || FALLBACK_CATALOG.actions.find((a) => a.kind === kind)?.tier || '';
  const locked = !!switches.kill_switch_global || !!switches.guild_suspended;
  const gate = flowGateState(switches);
  // First-glance summary counts, derived only from the rules already
  // loaded on this page: running now (enabled), not live yet
  // (draft/testing) and paused (suspended/disabled).
  const flowSummaryCounts = {
    active: rules.filter((r) => r.state === 'enabled').length,
    notLive: rules.filter((r) => r.state === 'draft' || r.state === 'testing').length,
    paused: rules.filter((r) => r.state === 'suspended' || r.state === 'disabled').length,
  };
  const recentByRule = recentExecutionsByRule(recentExecutions, 5);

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
    if (c.kind === 'level_at_least') return `${conditionLabel(c.kind)}: ${c.level ?? '?'}`;
    if (c.kind === 'channel_is') return `${conditionLabel(c.kind)}: ${channelName(c.channel_id)}`;
    if (c.actor_id) {
      const member = members.find((m) => String(m.id) === String(c.actor_id));
      return `${t('flows.graph_editor.param_actor_id')}: ${member ? member.name : String(c.actor_id)}`;
    }
    if (c.literal) return `${conditionLabel(c.kind)}: “${String(c.literal).slice(0, 40)}”`;
    if (c.minutes != null) return `${conditionLabel(c.kind)}: ${c.minutes}`;
    if (c.count != null) return `${conditionLabel(c.kind)}: ${c.count}`;
    return `${conditionLabel(c.kind)}: ${roleName(c.role_id)}`;
  };
  const summarizeAction = (a) => {
    const tier = tierOf(a.kind);
    const label = actionLabel(a.kind);
    if (a.kind === 'send_message') return `${label} → ${a.channel_id ? channelName(a.channel_id) : t('flows.event_channel')}: “${String(a.template || '').slice(0, 60)}”${tier ? ` · ${tierChipLabel(tier)}` : ''}`;
    if (a.kind === 'grant_role' || a.kind === 'revoke_role') return `${label}: ${roleName(a.role_id)}${tier ? ` · ${tierChipLabel(tier)}` : ''}`;
    if (a.kind === 'timeout_member') return `${label}: ${t('flows.action_minutes', { minutes: a.minutes ?? '?' })}${tier ? ` · ${tierChipLabel(tier)}` : ''}`;
    if (a.kind === 'add_reaction') return `${label}: ${a.emoji || '—'}${tier ? ` · ${tierChipLabel(tier)}` : ''}`;
    return `${label}${tier ? ` · ${tierChipLabel(tier)}` : ''}`;
  };
  const ruleNameOf = (ruleId) => rules.find((r) => String(r.id) === String(ruleId))?.name || String(ruleId || '—').slice(0, 8);

  // Node-graph view (FLOW-WEB-N8N-API): read-only chain rendering of the
  // API graph — the rule stays the source of truth, this never edits.
  const NODE_TYPE_COLORS = { trigger: '#2563eb', condition: '#92400e', action: '#15803d' };
  const graphNodeLabel = (node) => {
    const entry = { kind: node.kind, ...(node.params || {}) };
    if (node.type === 'trigger') return eventLabel(node.kind);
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
      else { setActionError(getRequestError(error, t('flows.error_graph_load'))); }
    }
    setBusyId('');
  };

  const buildPayload = () => {
    const conditions = formData.conditions.map((c) => {
      if (c.kind === 'level_at_least') return { kind: c.kind, level: parseInt(c.level, 10) || 0 };
      if (c.kind === 'channel_is') return { kind: c.kind, channel_id: c.channel_id || null };
      if (CONTENT_CONDITION_KINDS_FORM.includes(c.kind)) return { kind: c.kind, literal: c.literal || '' };
      if (c.kind === 'actor_is') return { kind: c.kind, actor_id: c.actor_id || null };
      return { kind: c.kind, role_id: c.role_id || null };
    }).filter((c) => (c.kind === 'level_at_least' ? c.level >= 1 : (c.role_id || c.channel_id || c.literal || c.actor_id)));
    const actions = formData.actions.map((a) => {
      if (a.kind === 'send_message') return { kind: a.kind, template: a.template, ...(a.channel_id ? { channel_id: a.channel_id } : {}) };
      if (a.kind === 'grant_role' || a.kind === 'revoke_role') return { kind: a.kind, role_id: a.role_id || null };
      if (a.kind === 'add_reaction') return { kind: a.kind, emoji: a.emoji || '', ...(a.channel_id ? { channel_id: a.channel_id } : {}) };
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
    setFormErrorField('');
    setFormData({ name: '', event_type: (catalog.events || [])[0] || 'level_up', cooldown_seconds: 0, conditions: [], actions: [blankAction()] });
  };

  const setValidationError = (message, fieldId) => {
    setFormError(message);
    setFormErrorField(fieldId);
    requestAnimationFrame(() => document.getElementById(fieldId)?.focus?.());
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    setFormErrorField('');
    setActionError('');
    setFlowStatus('');
    const payload = buildPayload();
    if (!String(payload.name || '').trim()) {
      setValidationError(t('flows.error_name_required'), 'flow-name'); return;
    }
    const roleActionIdx = payload.actions.findIndex((a) => (a.kind === 'grant_role' || a.kind === 'revoke_role') && !a.role_id);
    if (roleActionIdx >= 0) {
      setValidationError(t('flows.error_role_required'), `flow-action-role-${roleActionIdx}`); return;
    }
    const messageActionIdx = payload.actions.findIndex((a) => a.kind === 'send_message' && !String(a.template || '').trim());
    if (messageActionIdx >= 0) {
      setValidationError(t('flows.error_message_required'), `flow-action-template-${messageActionIdx}`); return;
    }
    const timeoutActionIdx = payload.actions.findIndex((a) => a.kind === 'timeout_member' && (a.minutes < 1 || a.minutes > (limits.timeout_max_minutes || 60)));
    if (timeoutActionIdx >= 0) {
      setValidationError(t('flows.error_timeout_range', { max: limits.timeout_max_minutes || 60 }), `flow-action-minutes-${timeoutActionIdx}`); return;
    }
    if (formData.conditions.some((c) => CONTENT_CONDITION_KINDS_FORM.includes(c.kind) && !String(c.literal || '').trim())) {
      setFormError(t('flows.error_literal_required')); return;
    }
    if (formData.actions.some((a) => a.kind === 'add_reaction' && !String(a.emoji || '').trim())) {
      setFormError(t('flows.error_emoji_required')); return;
    }
    try {
      if (editingId) {
        await axios.put(`${API_BASE_URL}/flows/${activeGuildId}/${editingId}`, payload, FLOW_OPTS);
      } else {
        await axios.post(`${API_BASE_URL}/flows/${activeGuildId}`, payload, FLOW_OPTS);
      }
      const savedName = payload.name || '';
      resetForm();
      setFlowStatus(t('flows.rule_saved', { name: savedName }));
      await fetchAll();
    } catch (error) {
      // Localized sentence naming the likely form field (never the raw code).
      const { code } = parseFlowSaveError(error);
      let sentence = localizeFlowSaveError(error, t, t('flows.error_save'));
      const likely = findLikelyOffendingFormIssue(formData, code);
      if (likely) {
        const label = likely.section === 'condition' ? conditionLabel(likely.kind) : actionLabel(likely.kind);
        sentence += ` ${t('flows.save_error_likely_form_field', { label })}`;
      }
      setFormError(sentence);
    }
  };

  // One-click preset fill: populate the graph editor with an unsaved
  // draft built from the registry row. This never creates a rule —
  // the user picks the required snowflakes, dry-runs and saves.
  const applyPreset = (preset) => {
    setPresetDraft(presetDraftGraph(preset));
    setPresetDraftNonce((n) => n + 1);
    setEditorRuleId(null);
    pendingEditorFocusRef.current = true;
    setViewTab('editor');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const presetDescription = (preset) => {
    const key = preset.description_key || `flows.preset_${String(preset.name || '').replace(/-/g, '_')}`;
    const localized = t(key);
    return localized && localized !== key ? localized : (preset.description || preset.name || '');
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
    requestAnimationFrame(() => document.getElementById('flow-name')?.focus?.());
  };

  const handleDelete = async (rule) => {
    if (!window.confirm(t('flows.confirm_delete', { name: rule.name || rule.id }))) return;
    setActionError('');
    try {
      await axios.delete(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}`, FLOW_OPTS);
      if (editingId === rule.id) resetForm();
      setFlowStatus(t('flows.rule_deleted', { name: rule.name || String(rule.id) }));
      await fetchAll();
    } catch (error) {
      setActionError(getRequestError(error, t('flows.error_delete')));
    }
  };

  const handleDryRun = async (rule) => {
    setBusyId(rule.id); setActionError('');
    try {
      const res = await axios.post(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/dry-run`, {}, FLOW_OPTS);
      setDryRunResult({ ruleId: rule.id, ruleName: rule.name, data: res.data });
      await fetchAll();
    } catch (error) {
      setActionError(getRequestError(error, t('flows.error_dry_run')));
    }
    setBusyId('');
  };

  const handleEnable = async (rule) => {
    if (rule.tier === 'L0' && !(rule.dry_run_count > 0)) {
      if (!window.confirm(t('flows.confirm_enable_bypass', { name: rule.name }))) return;
      await postEnable(rule, true);
      return;
    }
    await postEnable(rule, false);
  };

  const postEnable = async (rule, l0Bypass) => {
    setBusyId(rule.id); setActionError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/enable`, l0Bypass ? { l0_bypass: true } : {}, FLOW_OPTS);
      setFlowStatus(t('flows.rule_enabled', { name: rule.name || String(rule.id) }));
      await fetchAll();
    } catch (error) {
      const detail = error?.response?.data?.detail;
      if (detail === 'kill_switch_global') {
        setActionError(t('flows.error_kill_switch'));
      } else if (parseFlowSaveError(error).code === 'l2_self_approval_denied') {
        // Enable path: localized remediation sentence, never the raw code.
        setActionError(localizeFlowSaveError(error, t, t('flows.error_enable')));
      } else {
        setActionError(getRequestError(error, t('flows.error_enable')));
      }
    }
    setBusyId('');
  };

  const handleDisable = async (rule) => {
    setBusyId(rule.id); setActionError('');
    try {
      await axios.post(`${API_BASE_URL}/flows/${activeGuildId}/${rule.id}/disable`, {}, FLOW_OPTS);
      setFlowStatus(t('flows.rule_disabled', { name: rule.name || String(rule.id) }));
      await fetchAll();
    } catch (error) {
      setActionError(getRequestError(error, t('flows.error_disable')));
    }
    setBusyId('');
  };

  // Preset quick-create: the modal collects the preset's params
  // (snowflake pickers reuse this page's members/roles/channels
  // lists) and POSTs {preset, preset_params} to the EXISTING create
  // endpoint; the server expands + validates and lands a draft rule
  // (never auto-enabled — test/enable stay explicit on the rule card).
  const PRESET_NUMERIC_PARAMS = ['min_level', 'count', 'window', 'minutes', 'cooldown'];
  const PRESET_PARAM_LABEL_KEYS = {
    user: 'flows.graph_editor.param_actor_id',
    channel: 'flows.graph_editor.param_channel',
    role: 'flows.graph_editor.param_role',
    revoke_role: 'flows.preset_param_revoke_role',
    grant_role: 'flows.preset_param_grant_role',
    text: 'flows.graph_editor.param_text',
    emoji: 'flows.graph_editor.param_emoji',
    content_contains: 'flows.graph_editor.param_literal',
    title: 'flows.graph_editor.param_title',
    color: 'flows.graph_editor.param_color',
    min_level: 'flows.graph_editor.param_level',
    count: 'flows.graph_editor.param_count',
    window: 'flows.graph_editor.param_window_seconds',
    minutes: 'flows.graph_editor.param_minutes',
    cooldown: 'flows.preset_param_cooldown',
  };
  const presetParamLabel = (param) => {
    const key = PRESET_PARAM_LABEL_KEYS[param];
    if (!key) return param;
    const localized = t(key);
    return localized && localized !== key ? localized : param;
  };
  // -- Guided quick-create wizard --------------------------------------
  // Card -> choice mapping lives in flowWizard (reaction ->
  // selam-reaction preset, voice message -> welcome-voice preset,
  // voice role -> direct grant_role rule, level -> level-swap preset).
  // Preview validates via wizardRequest first, so a missing required
  // field is reported before the preview step instead of at the API.
  const wizardPresetRow = (choiceId) => {
    const presetName = WIZARD_CHOICES[choiceId]?.preset;
    return presetName ? (presets.find((p) => p.name === presetName) || null) : null;
  };
  const pickWizardChoice = (choiceId) => {
    setWizardChoice(choiceId);
    setWizardStep('pick');
    setWizardError('');
    setWizardCreated(null);
    // Fill any still-empty defaults (e.g. welcome text) for the choice.
    setWizardValues((v) => {
      const d = wizardDefaults(choiceId, wizardPresetRow(choiceId), locale);
      const next = { ...v };
      Object.entries(d).forEach(([k, val]) => {
        if (val && !String(next[k] || '').trim()) next[k] = val;
      });
      return next;
    });
  };
  const buildWizardRequest = () => wizardRequest(wizardChoice, wizardValues, {
    locale,
    ruleName: wizardChoice === 'voice_role' ? t('flows.wizard_default_name_voice_role') : '',
  });
  const previewWizard = () => {
    const wizardReq = buildWizardRequest();
    if (!wizardReq.ok) {
      setWizardError(t('flows.wizard_required_missing', { params: wizardReq.missing.map(presetParamLabel).join(', ') }));
      return;
    }
    setWizardError('');
    setWizardStep('preview');
  };
  const submitWizard = async () => {
    const wizardReq = buildWizardRequest();
    if (!wizardReq.ok || wizardBusy) {
      setWizardStep('pick');
      if (!wizardReq.ok) setWizardError(t('flows.wizard_required_missing', { params: wizardReq.missing.map(presetParamLabel).join(', ') }));
      return;
    }
    setWizardBusy(true);
    setWizardError('');
    try {
      const res = await axios.post(`${API_BASE_URL}/flows/${activeGuildId}`, wizardReq.body, FLOW_OPTS);
      setWizardCreated(res.data.rule || null);
      setWizardStep('done');
      await fetchAll();
    } catch (error) {
      setWizardError(getRequestError(error, t('flows.error_save')));
    }
    setWizardBusy(false);
  };
  const renderWizardWarnings = (choiceId) => {
    const warnings = wizardGateWarnings(choiceId, { gate, presetRow: wizardPresetRow(choiceId), catalog });
    if (!warnings.length) return null;
    return (
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
        {warnings.map((w) => {
          if (w.kind === 'flow_off') return badge(t('flows.gate_flow_enabled_off'), '#b91c1c');
          if (w.kind === 'suspended') return badge(t('flows.gate_guild_suspended_yes'), '#b45309');
          if (w.kind === 'env_gate') {
            return (
              <span key={`env-${w.switch}`} style={{ background: '#92400e', color: '#ffffff', borderRadius: '999px', padding: '2px 10px', fontSize: '12px', fontWeight: 600, overflowWrap: 'anywhere' }} title={t('flows.preset_env_gate_off', { switch: w.switch })}>
                {t('flows.preset_env_gate_badge', { switch: w.switch })}
              </span>
            );
          }
          return badge(t('flows.wizard_gate_action_unavailable'), '#92400e');
        })}
      </div>
    );
  };
  const setWizardValue = (keyName, val) => setWizardValues((v) => ({ ...v, [keyName]: val }));
  // Optional-param default from the API params_schema (server expansion
  // applies it when left blank). Localized text defaults arrive as a
  // per-locale dict; pick this panel's locale, fall back to English.
  const presetParamDefault = (preset, param) => {
    const raw = preset?.params_schema?.[param]?.default;
    if (raw === null || raw === undefined || raw === '') return '';
    if (typeof raw === 'object') {
      const loc = String(locale || '').slice(0, 2);
      const v = raw[loc] ?? raw.en ?? '';
      return v ? String(v) : '';
    }
    return String(raw);
  };
  const openPresetCreate = (preset) => {
    const values = {};
    (preset.params || []).forEach((p) => { values[p] = ''; });
    setPresetCreate({ preset, values, name: '', error: '', busy: false, created: null });
  };
  const submitPresetCreate = async (e) => {
    e.preventDefault();
    if (!presetCreate || presetCreate.busy) return;
    const { preset, values, name } = presetCreate;
    const required = preset.required_params || [];
    const missing = required.filter((p) => !String(values[p] ?? '').trim());
    if (missing.length) {
      setPresetCreate((s) => ({ ...s, error: t('flows.preset_create_required_missing', { params: missing.map(presetParamLabel).join(', ') }) }));
      return;
    }
    const presetParams = {};
    Object.entries(values).forEach(([k, v]) => {
      const text = String(v ?? '').trim();
      if (!text) return;
      presetParams[k] = PRESET_NUMERIC_PARAMS.includes(k) && /^[0-9]+$/.test(text) ? parseInt(text, 10) : v;
    });
    const loc = String(locale || '').slice(0, 2);
    if (loc) presetParams.locale = loc;
    setPresetCreate((s) => ({ ...s, busy: true, error: '' }));
    try {
      const res = await axios.post(
        `${API_BASE_URL}/flows/${activeGuildId}`,
        { preset: preset.name, preset_params: presetParams, ...(name.trim() ? { name: name.trim() } : {}) },
        FLOW_OPTS,
      );
      setPresetCreate((s) => ({ ...s, busy: false, created: res.data.rule || null }));
      await fetchAll();
    } catch (error) {
      setPresetCreate((s) => ({ ...s, busy: false, error: getRequestError(error, t('flows.error_save')) }));
    }
  };
  const goToCreatedRule = (testDryRun) => {
    const created = presetCreate?.created;
    setPresetCreate(null);
    setViewTab('list');
    if (testDryRun && created) {
      handleDryRun(created);
      return;
    }
    if (created) {
      requestAnimationFrame(() => document.getElementById(`flow-rule-${created.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }));
    }
  };

  const updateCondition = (i, patch) => setFormData((f) => ({ ...f, conditions: f.conditions.map((c, idx) => (idx === i ? { ...c, ...patch } : c)) }));
  const updateAction = (i, patch) => setFormData((f) => ({ ...f, actions: f.actions.map((a, idx) => (idx === i ? { ...a, ...patch } : a)) }));
  const insertTemplateVar = (i, v) => updateAction(i, { template: `${formData.actions[i].template || ''}{${v}}` });

  const badge = (text, color, title) => (
    <span title={title || undefined} style={{ background: color, color: '#ffffff', borderRadius: '999px', padding: '2px 10px', fontSize: '12px', fontWeight: 600, whiteSpace: 'nowrap' }}>{text}</span>
  );
  // Per-rule recent executions (newest first, already per-rule capped
  // by recentExecutionsByRule). Hidden until the unfiltered fetch
  // lands so a failed load never masquerades as "no executions".
  const renderRecentExecutions = (ruleId) => {
    if (!recentLoaded || !ruleId) return null;
    const rows = recentByRule[String(ruleId)] || [];
    return (
      <div style={{ display: 'grid', gap: '4px' }}>
        <strong style={{ fontSize: '13px' }}>{t('flows.recent_executions_title')}</strong>
        {rows.length === 0 ? (
          <p style={{ margin: 0, fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.recent_executions_empty')}</p>
        ) : (
          <ul style={{ margin: 0, paddingLeft: '16px', display: 'grid', gap: '2px' }}>
            {rows.map((ex) => (
              <li key={ex.execution_id || `${ex.rule_id}-${ex.created_at}`} style={{ fontSize: '12px' }}>
                <span style={{ color: 'var(--text-muted)' }}>{ex.created_at ? String(ex.created_at).replace('T', ' ').slice(0, 19) : '—'}</span>
                {' · '}{badge(outcomeLabel(ex.outcome), ex.outcome === 'executed' ? '#15803d' : ex.outcome === 'dry_run' ? '#92400e' : '#b91c1c', ex.outcome || undefined)}
                {ex.action_kind ? ` · ${actionLabel(ex.action_kind)}` : ''}
                {ex.reason_code ? <> · <span title={ex.reason_code}>{reasonLabel(ex.reason_code)}</span></> : ''}
              </li>
            ))}
          </ul>
        )}
      </div>
    );
  };
  // One modal field per preset param: snowflake params get a picker
  // over this page's lists plus a manual snowflake text input (the
  // list may be stale/short); numeric params a number input; the
  // rest plain text. Values live in presetCreate.values.
  const presetParamInput = (param) => {
    const value = presetCreate.values[param] ?? '';
    const setValue = (v) => setPresetCreate((s) => ({ ...s, values: { ...s.values, [param]: v } }));
    const defaultText = presetParamDefault(presetCreate.preset, param);
    const defaultPlaceholder = defaultText ? t('flows.preset_param_default', { default: defaultText }) : param;
    const snowflakeInput = (
      <input style={inputStyle} type="text" inputMode="numeric" value={value} placeholder={defaultPlaceholder} onChange={(e) => setValue(e.target.value)} aria-label={presetParamLabel(param)} />
    );
    if (param === 'user' && members.length > 0) {
      return (
        <>
          <select style={inputStyle} value={members.some((m) => String(m.id) === String(value)) ? value : ''} onChange={(e) => setValue(e.target.value)} aria-label={presetParamLabel(param)}>
            <option value="">{t('flows.graph_editor.actor_pick')}</option>
            {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
          {snowflakeInput}
        </>
      );
    }
    if (param === 'channel' && channels.length > 0) {
      return (
        <>
          <select style={inputStyle} value={channels.some((c) => String(c.id) === String(value)) ? value : ''} onChange={(e) => setValue(e.target.value)} aria-label={presetParamLabel(param)}>
            <option value="">{t('flows.channel_select')}</option>
            {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name} ({channelKindLabel(ch.kind)})</option>)}
          </select>
          {snowflakeInput}
        </>
      );
    }
    if ((param === 'role' || param === 'revoke_role' || param === 'grant_role') && roles.length > 0) {
      return (
        <>
          <select style={inputStyle} value={roles.some((r) => String(r.id) === String(value)) ? value : ''} onChange={(e) => setValue(e.target.value)} aria-label={presetParamLabel(param)}>
            <option value="">{t('flows.role_select')}</option>
            {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
          </select>
          {snowflakeInput}
        </>
      );
    }
    if (PRESET_NUMERIC_PARAMS.includes(param)) {
      return <input style={inputStyle} type="number" min="0" value={value} placeholder={defaultPlaceholder} onChange={(e) => setValue(e.target.value)} aria-label={presetParamLabel(param)} />;
    }
    return snowflakeInput;
  };
  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px' };
  const smallBtn = { display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '6px 12px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: '#ffffff', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '13px' };

  if (accessDenied) {
    return (
      <div style={{ padding: '24px', maxWidth: '720px' }}>
        <h1 className="visually-hidden">{t('flows.title')}</h1>
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}><Workflow size={22} /> {t('flows.title')}</h2>
        <div style={{ border: '1px solid #fecaca', background: 'rgba(220, 38, 38, 0.06)', borderRadius: '12px', padding: '20px', display: 'grid', gap: '8px' }}>
          <strong style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#b91c1c' }}><ShieldAlert size={18} /> {t('flows.access_denied_title')}</strong>
          <p style={{ margin: 0, color: 'var(--text-muted)' }}>
            {t('flows.access_denied_body')}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('flows.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}><Workflow size={22} /> {t('flows.title')}</h2>
      <p style={{ color: 'var(--text-muted)', maxWidth: '820px' }}>
        {t('flows.subtitle')}
      </p>
      <p data-flows-explainer="true" style={{ color: 'var(--text-primary)', maxWidth: '820px', marginTop: '8px', border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '10px 14px', fontSize: '14px', lineHeight: 1.6, background: 'var(--card-bg, #ffffff)' }}>
        {t('flows.first_glance_explainer')}
      </p>
      <p style={{ color: 'var(--text-muted)', maxWidth: '820px', marginTop: '8px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('flows.discord_note')}</p>

      {!loading && (
        <p role="status" style={{ border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '8px 12px', maxWidth: '820px', fontSize: '13px', color: 'var(--text-muted)' }}>
          <strong style={{ color: 'var(--text-primary)' }}>{t('flows.gate_title')}:</strong>{' '}
          <span style={{ color: gate.flowEnabled ? '#15803d' : '#b91c1c', fontWeight: 600 }}>{gate.flowEnabled ? t('flows.gate_flow_enabled_on') : t('flows.gate_flow_enabled_off')}</span>
          {' · '}
          <span style={{ color: gate.guildSuspended ? '#92400e' : 'inherit', fontWeight: gate.guildSuspended ? 600 : 400 }}>{gate.guildSuspended ? t('flows.gate_guild_suspended_yes') : t('flows.gate_guild_suspended_no')}</span>
        </p>
      )}

      {!loading && !loadError && (
        <div data-flows-summary="true" role="status" style={{ border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '8px 12px', maxWidth: '820px', marginBottom: '12px', fontSize: '13px', color: 'var(--text-muted)' }}>
          <strong style={{ color: 'var(--text-primary)' }}>{t('flows.summary_label')}:</strong>{' '}
          {rules.length === 0 ? (
            canWrite ? (
              <span>{t('flows.summary_zero_write')} <a href="#flows-quick-create">{t('flows.summary_zero_cta')}</a></span>
            ) : (
              <span>{t('flows.summary_zero_readonly')}</span>
            )
          ) : (
            <span>
              {t('flows.summary_active', { count: flowSummaryCounts.active })}
              {' · '}
              {t('flows.summary_not_live', { count: flowSummaryCounts.notLive })}
              {' · '}
              {t('flows.summary_paused', { count: flowSummaryCounts.paused })}
            </span>
          )}
        </div>
      )}

      {switches.kill_switch_global && (
        <div style={{ border: '1px solid #fecaca', background: 'rgba(220, 38, 38, 0.06)', borderRadius: '12px', padding: '14px 18px', marginBottom: '12px', display: 'flex', gap: '10px', alignItems: 'flex-start' }} role="alert">
          <Lock size={18} style={{ color: '#b91c1c', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong style={{ color: '#b91c1c' }}>{t('flows.kill_switch_title')}</strong>
            <p style={{ margin: '4px 0 0', color: 'var(--text-muted)' }}>
              {t('flows.kill_switch_body_a')}<code>FLOW_ENABLED</code>{t('flows.kill_switch_body_b')}
            </p>
          </div>
        </div>
      )}
      {switches.guild_suspended && (
        <div style={{ border: '1px solid #fde68a', background: 'rgba(217, 119, 6, 0.08)', borderRadius: '12px', padding: '14px 18px', marginBottom: '12px', display: 'flex', gap: '10px', alignItems: 'flex-start' }} role="alert">
          <Lock size={18} style={{ color: '#b45309', flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong style={{ color: '#b45309' }}>{t('flows.suspended_title')}</strong>
            <p style={{ margin: '4px 0 0', color: 'var(--text-muted)' }}>{t('flows.suspended_body')}</p>
          </div>
        </div>
      )}

      <div role="status" aria-live="polite" aria-atomic="true" style={flowStatus ? { color: '#15803d', marginBottom: '12px', fontSize: '13px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{flowStatus}</div>
      <div role="alert" aria-live="assertive" aria-atomic="true" style={loadError ? { color: '#b91c1c', marginBottom: '12px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{loadError}</div>
      {secondaryNotice && (
        <div style={{ border: '1px solid #fde68a', background: 'rgba(217, 119, 6, 0.08)', borderRadius: '12px', padding: '12px 16px', marginBottom: '12px', color: '#92400e', fontSize: '13px' }} role="alert">
          {secondaryNotice}
        </div>
      )}
      <div role="alert" aria-live="assertive" aria-atomic="true" style={actionError ? { color: '#b91c1c', marginBottom: '12px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{actionError}</div>
      {!canWrite && !loading && (
        <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{t('flows.read_only_note')}</p>
      )}

      {canWrite && (
        <section id="flows-quick-create" aria-label={t('flows.wizard_title')} style={{ border: '2px solid #5865F2', borderRadius: '12px', padding: '18px', marginBottom: '18px', display: 'grid', gap: '12px', background: 'var(--card-bg, #ffffff)' }}>
          <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px', fontSize: '18px' }}><Plus size={20} /> {t('flows.wizard_title')}</h3>
          <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '13px' }}>{t('flows.wizard_hint')}</p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(300px, 100%), 1fr))', gap: '12px' }}>
            {WIZARD_CARD_IDS.map((cardId) => {
              const card = { id: cardId };
              const cardDef = {
                reaction: { title: 'flows.wizard_reaction_title', desc: 'flows.wizard_reaction_desc', Icon: MessageCircle, choice: 'reaction' },
                voice: { title: 'flows.wizard_voice_title', desc: 'flows.wizard_voice_desc', Icon: Volume2, choice: wizardChoice.startsWith('voice') ? wizardChoice : 'voice_message' },
                level: { title: 'flows.wizard_level_title', desc: 'flows.wizard_level_desc', Icon: TrendingUp, choice: 'level' },
              }[card.id];
              const { Icon } = cardDef;
              const selected = WIZARD_CHOICES[wizardChoice].card === card.id;
              const channelField = (
                <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                  {presetParamLabel('channel')}
                  <select style={inputStyle} value={wizardValues.channel || ''} onChange={(e) => setWizardValue('channel', e.target.value)} aria-label={presetParamLabel('channel')}>
                    <option value="">{t('flows.channel_select')}</option>
                    {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name} ({channelKindLabel(ch.kind)})</option>)}
                  </select>
                </label>
              );
              const roleField = (field) => (
                <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                  {presetParamLabel(field)}
                  <select style={inputStyle} value={wizardValues[field] || ''} onChange={(e) => setWizardValue(field, e.target.value)} aria-label={presetParamLabel(field)}>
                    <option value="">{t('flows.role_select')}</option>
                    {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
                  </select>
                </label>
              );
              return (
                <div key={card.id} data-wizard-card={card.id} style={{ border: selected ? '2px solid #5865F2' : '1px solid var(--panel-border)', borderRadius: '12px', padding: '14px', display: 'grid', gap: '10px', alignContent: 'start' }}>
                  <button type="button" data-wizard-choice={cardDef.choice} aria-pressed={selected} onClick={() => pickWizardChoice(cardDef.choice)} style={{ background: 'transparent', border: 'none', color: 'inherit', textAlign: 'left', cursor: 'pointer', display: 'grid', gap: '6px', padding: 0 }}>
                    <strong style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '16px' }}><Icon size={20} /> {t(cardDef.title)}</strong>
                    <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>{t(cardDef.desc)}</span>
                  </button>
                  {renderWizardWarnings(cardDef.choice)}
                  {selected && wizardStep === 'pick' && (
                    <div style={{ display: 'grid', gap: '10px' }}>
                      {wizardChoice === 'reaction' && (
                        <>
                          {channelField}
                          <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                            {t('flows.wizard_field_keyword')}
                            <input style={inputStyle} type="text" value={wizardValues.content_contains || ''} onChange={(e) => setWizardValue('content_contains', e.target.value)} aria-label={t('flows.wizard_field_keyword')} />
                          </label>
                          <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                            {t('flows.wizard_field_emoji')}
                            <input style={inputStyle} type="text" value={wizardValues.emoji || ''} onChange={(e) => setWizardValue('emoji', e.target.value)} aria-label={t('flows.wizard_field_emoji')} />
                          </label>
                        </>
                      )}
                      {card.id === 'voice' && (
                        <>
                          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }} role="group" aria-label={t('flows.wizard_voice_title')}>
                            <button type="button" aria-pressed={wizardChoice === 'voice_message'} onClick={() => pickWizardChoice('voice_message')} style={{ ...smallBtn, fontWeight: wizardChoice === 'voice_message' ? 700 : 400, borderColor: wizardChoice === 'voice_message' ? '#5865F2' : 'var(--panel-border)' }}>{t('flows.wizard_mode_message')}</button>
                            <button type="button" aria-pressed={wizardChoice === 'voice_role'} onClick={() => pickWizardChoice('voice_role')} style={{ ...smallBtn, fontWeight: wizardChoice === 'voice_role' ? 700 : 400, borderColor: wizardChoice === 'voice_role' ? '#5865F2' : 'var(--panel-border)' }}>{t('flows.wizard_mode_role')}</button>
                          </div>
                          {wizardChoice === 'voice_role' ? roleField('role') : (
                            <>
                              {channelField}
                              <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                                {t('flows.wizard_field_message')}
                                <input style={inputStyle} type="text" value={wizardValues.text || ''} onChange={(e) => setWizardValue('text', e.target.value)} aria-label={t('flows.wizard_field_message')} />
                              </label>
                            </>
                          )}
                        </>
                      )}
                      {wizardChoice === 'level' && (
                        <>
                          <label style={{ display: 'grid', gap: '4px', fontSize: '13px' }}>
                            {presetParamLabel('min_level')}
                            <input style={inputStyle} type="number" min="1" value={wizardValues.min_level || ''} onChange={(e) => setWizardValue('min_level', e.target.value)} aria-label={presetParamLabel('min_level')} />
                          </label>
                          {roleField('revoke_role')}
                          {roleField('grant_role')}
                        </>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
          <div role="alert" aria-live="assertive" style={wizardError ? { color: '#b91c1c', fontSize: '13px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{wizardError}</div>
          {wizardStep === 'pick' && (
            <div>
              <button type="button" onClick={previewWizard} style={{ ...smallBtn, background: '#5865F2', borderColor: '#5865F2', color: '#ffffff', fontWeight: 700, padding: '10px 18px' }}>
                <Plus size={16} /> {t('flows.wizard_preview_cta')}
              </button>
            </div>
          )}
          {wizardStep === 'preview' && (
            <div style={{ border: '1px solid var(--panel-border)', borderRadius: '10px', padding: '14px', display: 'grid', gap: '8px' }}>
              <strong>{t('flows.wizard_preview_title')}: {eventLabel(wizardPreview(wizardChoice, wizardValues)?.event_type)}</strong>
              {renderWizardWarnings(wizardChoice)}
              <ul style={{ margin: 0, paddingLeft: '18px', display: 'grid', gap: '4px', fontSize: '13px' }}>
                {(wizardPreview(wizardChoice, wizardValues)?.conditions || []).map((c, i) => <li key={`cond-${i}`}>{summarizeCondition(c)}</li>)}
                {(wizardPreview(wizardChoice, wizardValues)?.actions || []).map((a, i) => <li key={`act-${i}`}>{summarizeAction(a)}</li>)}
              </ul>
              <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>{t('flows.preset_create_draft_note')}</p>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <button type="button" onClick={() => setWizardStep('pick')} style={smallBtn}>{t('flows.wizard_back')}</button>
                <button type="button" onClick={submitWizard} disabled={wizardBusy} style={{ ...smallBtn, background: '#5865F2', borderColor: '#5865F2', color: '#ffffff', fontWeight: 700 }}>
                  <Plus size={14} /> {t('flows.wizard_save_cta')}
                </button>
              </div>
            </div>
          )}
          {wizardStep === 'done' && (
            <div style={{ display: 'grid', gap: '8px' }}>
              <p role="status" style={{ margin: 0, color: '#15803d', fontSize: '14px' }}>
                {t('flows.wizard_created', { name: wizardCreated?.name || wizardChoice })}
              </p>
              <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>{t('flows.preset_create_draft_note')}</p>
            </div>
          )}
        </section>
      )}

      {presets.length > 0 && (
        <section aria-label={t('flows.presets_title')} style={{ border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px', marginBottom: '18px', display: 'grid', gap: '10px' }}>
          <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}><Workflow size={18} /> {t('flows.presets_title')}</h3>
          <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '13px' }}>{t('flows.presets_hint')}</p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(300px, 100%), 1fr))', gap: '12px' }}>
            {presets.map((preset) => {
              const required = preset.required_params || [];
              const optional = (preset.params || []).filter((p) => !required.includes(p));
              return (
                <div key={preset.name} style={{ border: '1px solid var(--panel-border)', borderRadius: '10px', padding: '12px', display: 'grid', gap: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                    <strong style={{ wordBreak: 'break-word' }}><code>{preset.name}</code></strong>
                    {preset.event_type && badge(eventLabel(preset.event_type), '#2563eb')}
                  </div>
                  <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>{presetDescription(preset)}</p>
                  {preset.env_gate && preset.env_gate.enabled === false && (
                    <div style={{ display: 'flex', flexWrap: 'wrap' }}>
                      <span style={{ background: '#92400e', color: '#ffffff', borderRadius: '999px', padding: '2px 10px', fontSize: '12px', fontWeight: 600, overflowWrap: 'anywhere' }} title={t('flows.preset_env_gate_off', { switch: preset.env_gate.switch })}>
                        {t('flows.preset_env_gate_badge', { switch: preset.env_gate.switch })}
                      </span>
                    </div>
                  )}
                  {required.length > 0 && (
                    <p style={{ margin: 0, fontSize: '12px' }}>{t('flows.presets_required_params', { params: required.join(', ') })}</p>
                  )}
                  {optional.length > 0 && (
                    <p style={{ margin: 0, fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.presets_optional_params', { params: optional.join(', ') })}</p>
                  )}
                  {canWrite && (
                    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                      <button type="button" onClick={() => openPresetCreate(preset)} style={{ ...smallBtn, background: '#5865F2', borderColor: '#5865F2', color: '#ffffff' }} title={t('flows.presets_quick_create_title')}>
                        <Plus size={14} /> {t('flows.presets_quick_create')}
                      </button>
                      <button type="button" onClick={() => applyPreset(preset)} style={smallBtn} title={t('flows.presets_use_title')}>
                        <Workflow size={14} /> {t('flows.presets_use')}
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* List is the fallback/read-only surface; the visual editor tab
          exists only for write-permitted members (the APIs re-check
          the same gates server-side regardless). */}
      <div role="tablist" aria-label={t('flows.view_aria')} onKeyDown={onViewTabKeyDown} style={{ display: 'flex', gap: '8px', marginBottom: '18px' }}>
        <button type="button" id="flows-tab-list" ref={(el) => { viewTabRefs.current.list = el; }} role="tab" aria-selected={viewTab === 'list'} aria-controls="flows-panel-list" tabIndex={viewTab === 'list' ? 0 : -1} onClick={() => setViewTab('list')} style={{ ...smallBtn, fontWeight: viewTab === 'list' ? 700 : 400, borderColor: viewTab === 'list' ? '#5865F2' : 'var(--panel-border)' }}>
          {t('flows.view_list_form')}
        </button>
        {canWrite && (
          <button type="button" id="flows-tab-editor" ref={(el) => { viewTabRefs.current.editor = el; }} role="tab" aria-selected={viewTab === 'editor'} aria-controls="flows-panel-editor" tabIndex={viewTab === 'editor' ? 0 : -1} onClick={() => setViewTab('editor')} style={{ ...smallBtn, fontWeight: viewTab === 'editor' ? 700 : 400, borderColor: viewTab === 'editor' ? '#5865F2' : 'var(--panel-border)' }}>
            <Workflow size={14} /> {t('flows.view_advanced_editor')}
          </button>
        )}
      </div>

      {dryRunResult && (
        <div style={{ border: '1px solid var(--panel-border)', background: 'var(--card-bg, #ffffff)', borderRadius: '12px', padding: '16px', marginBottom: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><FlaskConical size={18} /> {t('flows.dry_run_title', { name: dryRunResult.ruleName || dryRunResult.ruleId })}</strong>
            <button onClick={() => setDryRunResult(null)} style={smallBtn} title={t('flows.close')}><X size={14} /> {t('flows.close')}</button>
          </div>
          <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
            {t('flows.dry_run_note_a')}<strong>{t('flows.dry_run_note_strong')}</strong>{t('flows.dry_run_note_b')}
            {dryRunResult.data.kill_switch_global ? t('flows.dry_run_kill_switch_note') : ''}
            {dryRunResult.data.guild_suspended ? t('flows.dry_run_suspended_note') : ''}
          </p>
          <p style={{ color: 'var(--text-muted)', fontSize: '13px', margin: '0 0 12px' }}>{t('flows.dry_run_synthetic_note')}</p>
          <p style={{ color: 'var(--text-muted)', fontSize: '12px', margin: '0 0 12px' }}>{t('flows.dry_run_audit_note')}</p>
          {dryRunResult.data.message && (
            <p style={{ color: '#b45309', fontSize: '13px', margin: '0 0 12px' }}>{dryRunResult.data.message}</p>
          )}
          {(dryRunResult.data.decisions || []).length === 0 ? (
            <p style={{ color: 'var(--text-muted)' }}>{t('flows.dry_run_no_conditions')}</p>
          ) : (
            <div style={{ display: 'grid', gap: '8px' }}>
              {(dryRunResult.data.decisions || []).map((d, i) => (
                <div key={i} style={{ border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '10px 12px' }}>
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
                    <strong>{d.action_kind ? actionLabel(d.action_kind) : '—'}</strong>
                    {d.action_tier && badge(tierChipLabel(d.action_tier), tierChipColor(d.action_tier), tierChipTitle(d.action_tier))}
                    {badge(outcomeLabel(d.outcome), d.outcome === 'dry_run' ? '#92400e' : '#b91c1c', d.outcome || undefined)}
                    {!d.message && d.reason && <span title={d.reason} style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{reasonLabel(d.reason)}</span>}
                  </div>
                  {d.message && <p style={{ margin: '6px 0 0', color: '#b45309', fontSize: '13px', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{d.message}</p>}
                  {d.rendered && <p style={{ margin: '6px 0 0', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{d.rendered}</p>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {viewTab === 'editor' && canWrite ? (
        <div role="tabpanel" id="flows-panel-editor" aria-labelledby="flows-tab-editor" tabIndex={-1}>
        <Suspense fallback={<div style={{ padding: '48px 32px', color: 'var(--text-secondary)' }} role="status">{t('common.loading')}</div>}>
        <FlowGraphEditor
          key={presetDraftNonce ? `preset-${presetDraftNonce}` : (editorRuleId || 'new')}
          guildId={activeGuildId}
          catalog={catalog}
          rules={rules}
          roles={roles}
          channels={channels}
          members={members}
          locked={locked}
          killSwitchGlobal={switches.kill_switch_global}
          guildSuspended={switches.guild_suspended}
          initialRuleId={editorRuleId}
          recentExecutions={recentExecutions}
          recentLoaded={recentLoaded}
          initialDraftGraph={presetDraft}
          onRuleChange={setEditorRuleId}
          onAfterChange={fetchAll}
        />
        </Suspense>
        </div>
      ) : (
      <div role="tabpanel" id="flows-panel-list" aria-labelledby="flows-tab-list" tabIndex={-1}>
      {loading ? (
        <p>{t('flows.loading')}</p>
      ) : rules.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>{t('flows.empty_rules')}</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(340px, 100%), 1fr))', gap: '20px', marginBottom: '28px' }}>
          {rules.map((rule) => {
            const isEnabled = rule.state === 'enabled';
            return (
              <div key={rule.id} id={`flow-rule-${rule.id}`} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px', display: 'grid', gap: '8px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '10px' }}>
                  <strong style={{ wordBreak: 'break-word' }}>{rule.name || t('flows.unnamed_rule')}</strong>
                  <span style={{ display: 'flex', gap: '6px', flexShrink: 0 }}>
                    {rule.tier && badge(tierChipLabel(rule.tier), tierChipColor(rule.tier), tierChipTitle(rule.tier))}
                    {badge(stateLabel(rule.state), STATE_COLORS[rule.state] || '#64748b')}
                  </span>
                </div>
                <p style={{ margin: 0, fontSize: '14px' }}>
                  <strong>{t('flows.event_label')}</strong> {eventLabel(rule.event_type)}
                </p>
                <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>
                  <strong>{t('flows.conditions_label')}</strong> {(rule.conditions || []).length ? (rule.conditions || []).map(summarizeCondition).join(' · ') : t('flows.conditions_none')}
                </p>
                <div style={{ display: 'grid', gap: '4px' }}>
                  {(rule.actions || []).map((a, i) => (
                    <p key={i} style={{ margin: 0, fontSize: '13px' }}>{summarizeAction(a)}</p>
                  ))}
                </div>
                <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
                  {t('flows.meta_cooldown', { seconds: rule.cooldown_seconds ?? 0 })} · {t('flows.meta_dry_runs', { count: rule.dry_run_count ?? 0 })}
                  {rule.version ? t('flows.meta_version', { version: String(rule.version).slice(0, 8) }) : ''}
                  {rule.created_by ? t('flows.meta_owner', { owner: String(rule.created_by).slice(0, 10) }) : ''}
                  {t('flows.meta_snapshot', { count: (rule.owner_role_ids_snapshot || []).length })}
                </p>
                {rule.tier === 'L2' && (
                  <div style={{ border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '8px 10px' }}>
                    <strong style={{ fontSize: '12px' }}>{t('flows.l2_explainer_title')}</strong>
                    <p style={{ margin: '4px 0 0', fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.l2_explainer_body', { tier: rule.tier })}</p>
                  </div>
                )}
                {renderRecentExecutions(rule.id)}
                {locked && !isEnabled && (
                  <p style={{ margin: 0, fontSize: '12px', color: '#b45309', display: 'flex', gap: '6px', alignItems: 'center' }}>
                    <Lock size={13} /> {switches.kill_switch_global ? t('flows.locked_kill_switch') : t('flows.locked_suspended')}
                  </p>
                )}
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  <button disabled={busyId === rule.id} onClick={() => toggleGraph(rule)} style={smallBtn} title={t('flows.graph_toggle_title')}>
                    <Workflow size={14} /> {graphByRule[rule.id] ? t('flows.graph_hide') : t('flows.graph_show')}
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
                      {t('flows.graph_source', { source: graphByRule[rule.id].source === 'stored' ? t('flows.graph_source_stored') : t('flows.graph_source_generated') })}
                    </p>
                  </div>
                )}
                {canWrite && (
                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '4px' }}>
                    {isEnabled ? (
                      <button disabled={busyId === rule.id} onClick={() => handleDisable(rule)} style={{ ...smallBtn, borderColor: '#b91c1c', color: '#b91c1c' }} title={t('flows.disable_title')}>
                        <Lock size={14} /> {t('flows.disable')}
                      </button>
                    ) : (
                      <button
                        disabled={busyId === rule.id || locked}
                        onClick={() => handleEnable(rule)}
                        style={{ ...smallBtn, opacity: locked ? 0.5 : 1, cursor: locked ? 'not-allowed' : 'pointer' }}
                        title={locked ? t('flows.enable_title_locked') : t('flows.enable_title')}
                      >
                        <Play size={14} /> {t('flows.enable')}
                      </button>
                    )}
                    <button disabled={busyId === rule.id} onClick={() => handleDryRun(rule)} style={smallBtn} title={t('flows.preview_title')}>
                      <FlaskConical size={14} /> {t('flows.preview_button')}
                    </button>
                    <button onClick={() => startEdit(rule)} style={smallBtn} title={t('flows.edit_title')}><Pencil size={14} /> {t('flows.edit')}</button>
                    <button onClick={() => { setPresetDraft(null); setPresetDraftNonce(0); setEditorRuleId(rule.id); pendingEditorFocusRef.current = true; setViewTab('editor'); window.scrollTo({ top: 0, behavior: 'smooth' }); }} style={smallBtn} title={t('flows.open_in_visual_editor_title')}><Workflow size={14} /> {t('flows.graph_editor_button')}</button>
                    <button onClick={() => handleDelete(rule)} style={{ ...smallBtn, color: '#b91c1c', borderColor: '#fecaca' }} title={t('flows.delete_title')}><Trash2 size={14} /> {t('flows.delete')}</button>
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
            <Plus size={18} /> {editingId ? t('flows.edit_flow') : t('flows.new_flow')}
            <span style={{ color: 'var(--text-muted)', fontSize: '13px', fontWeight: 400 }}>{t('flows.rule_count', { count: rules.length, max: limits.max_rules_per_guild ?? 50 })}</span>
          </h3>
          {editingId && <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '13px' }}>{t('flows.editing_note')}</p>}
          {editingId && renderRecentExecutions(editingId)}
          {formError && <div id="flow-form-error" style={{ color: '#b91c1c' }} role="alert">{formError}</div>}

          <label htmlFor="flow-name" style={{ display: 'block', color: 'var(--text-secondary)', fontWeight: 600 }}>{t('flows.name_label')}</label>
          <input id="flow-name" style={inputStyle} placeholder={t('flows.name_placeholder')} value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} aria-required="true" aria-invalid={formErrorField === 'flow-name' ? true : undefined} aria-describedby={formErrorField === 'flow-name' ? 'flow-form-error' : undefined} />
          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
            <select style={{ ...inputStyle, flex: '1 1 220px' }} value={formData.event_type} onChange={(e) => setFormData({ ...formData, event_type: e.target.value })} aria-label={t('flows.event_aria')}>
              {(catalog.events || FALLBACK_CATALOG.events).map((ev) => (
                <option key={ev} value={ev}>{eventLabel(ev)}</option>
              ))}
            </select>
            <input style={{ ...inputStyle, flex: '1 1 160px' }} type="number" min="0" max="86400" placeholder={t('flows.cooldown_placeholder')} value={formData.cooldown_seconds} onChange={(e) => setFormData({ ...formData, cooldown_seconds: e.target.value })} aria-label={t('flows.cooldown_aria')} />
          </div>

          <div style={{ display: 'grid', gap: '8px' }}>
            <strong style={{ fontSize: '14px' }}>{t('flows.conditions_heading', { max: limits.max_conditions_per_rule })}</strong>
            {formData.conditions.map((c, i) => (
              <div key={i} style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                <select style={{ ...inputStyle, flex: '1 1 180px' }} value={c.kind} onChange={(e) => updateCondition(i, { ...blankCondition(e.target.value), kind: e.target.value })} aria-label={t('flows.condition_kind_aria')}>
                  {(catalog.condition_kinds || FALLBACK_CATALOG.condition_kinds).map((k) => (
                    <option key={k} value={k}>{conditionLabel(k)}</option>
                  ))}
                </select>
                {c.kind === 'level_at_least' && (
                  <input style={{ ...inputStyle, flex: '1 1 120px' }} type="number" min="1" placeholder={t('flows.level_placeholder')} value={c.level} onChange={(e) => updateCondition(i, { level: e.target.value })} aria-label={t('flows.level_aria')} />
                )}
                {(c.kind === 'actor_has_role' || c.kind === 'actor_lacks_role') && (
                  <select style={{ ...inputStyle, flex: '1 1 180px' }} value={c.role_id} onChange={(e) => updateCondition(i, { role_id: e.target.value })} aria-label={t('flows.condition_role_aria')}>
                    <option value="">{t('flows.role_select')}</option>
                    {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
                  </select>
                )}
                {c.kind === 'channel_is' && (
                  <select style={{ ...inputStyle, flex: '1 1 180px' }} value={c.channel_id} onChange={(e) => updateCondition(i, { channel_id: e.target.value })} aria-label={t('flows.condition_channel_aria')}>
                    <option value="">{t('flows.channel_select')}</option>
                    {channels.map((ch) => <option key={ch.id} value={ch.id}>#{ch.name} ({channelKindLabel(ch.kind)})</option>)}
                  </select>
                )}
                {CONTENT_CONDITION_KINDS_FORM.includes(c.kind) && (
                  <input style={{ ...inputStyle, flex: '1 1 200px' }} type="text" placeholder={t('flows.graph_editor.param_literal_hint', { max: limits.content_literal_max_chars || 128 })} maxLength={limits.content_literal_max_chars || 128} value={c.literal || ''} onChange={(e) => updateCondition(i, { literal: e.target.value })} aria-label={t('flows.graph_editor.param_literal')} />
                )}
                {c.kind === 'actor_is' && (
                  <input style={{ ...inputStyle, flex: '1 1 200px' }} type="text" inputMode="numeric" placeholder={t('flows.graph_editor.actor_snowflake_placeholder')} value={c.actor_id || ''} onChange={(e) => updateCondition(i, { actor_id: e.target.value.replace(/[^0-9]/g, '') })} aria-label={t('flows.graph_editor.param_actor_id')} />
                )}
                <button type="button" onClick={() => setFormData((f) => ({ ...f, conditions: f.conditions.filter((_, idx) => idx !== i) }))} style={{ ...smallBtn, color: '#b91c1c' }} title={t('flows.remove_condition_title')} aria-label={t('flows.remove_condition_title')}><Trash2 size={14} /></button>
              </div>
            ))}
            <div>
              <button type="button" disabled={formData.conditions.length >= (limits.max_conditions_per_rule || 3)} onClick={() => setFormData((f) => ({ ...f, conditions: [...f.conditions, blankCondition()] }))} style={smallBtn}>
                <Plus size={14} /> {t('flows.add_condition')}
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gap: '10px' }}>
            <strong style={{ fontSize: '14px' }}>{t('flows.actions_heading', { max: limits.max_actions_per_rule })}</strong>
            {formData.actions.map((a, i) => (
              <div key={i} style={{ border: '1px solid var(--panel-border)', borderRadius: '10px', padding: '12px', display: 'grid', gap: '8px' }}>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                  <select style={{ ...inputStyle, flex: '1 1 200px' }} value={a.kind} onChange={(e) => updateAction(i, { ...blankAction(e.target.value), kind: e.target.value })} aria-label={t('flows.action_kind_aria')}>
                    {(catalog.actions || FALLBACK_CATALOG.actions).map((act) => (
                      <option key={act.kind} value={act.kind}>{act.tier ? `${actionLabel(act.kind)} — ${tierChipLabel(act.tier)}` : actionLabel(act.kind)}</option>
                    ))}
                  </select>
                  {tierOf(a.kind) && badge(tierChipLabel(tierOf(a.kind)), tierChipColor(tierOf(a.kind)), tierChipTitle(tierOf(a.kind)))}
                  {formData.actions.length > 1 && (
                    <button type="button" onClick={() => setFormData((f) => ({ ...f, actions: f.actions.filter((_, idx) => idx !== i) }))} style={{ ...smallBtn, color: '#b91c1c' }} title={t('flows.remove_action_title')} aria-label={t('flows.remove_action_title')}><Trash2 size={14} /></button>
                  )}
                </div>
                {a.kind === 'send_message' && (
                  <>
                    <select style={inputStyle} value={a.channel_id} onChange={(e) => updateAction(i, { channel_id: e.target.value })} aria-label={t('flows.message_channel_aria')}>
                      <option value="">{t('flows.message_channel_event')}</option>
                      {channels.filter((ch) => ch.kind === 'text').map((ch) => <option key={ch.id} value={ch.id}>#{ch.name}</option>)}
                    </select>
                    <textarea id={`flow-action-template-${i}`} style={inputStyle} placeholder={t('flows.template_placeholder')} rows={3} maxLength={limits.max_template_chars || 2000} value={a.template} onChange={(e) => updateAction(i, { template: e.target.value })} aria-label={t('flows.template_aria')} aria-invalid={formErrorField === `flow-action-template-${i}` ? true : undefined} aria-describedby={formErrorField === `flow-action-template-${i}` ? 'flow-form-error' : undefined} />
                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.variables_label')}</span>
                      {(catalog.template_vars || FALLBACK_CATALOG.template_vars).map((v) => (
                        <button type="button" key={v} onClick={() => insertTemplateVar(i, v)} style={{ ...smallBtn, padding: '2px 8px', fontSize: '12px' }} title={t('flows.insert_var_title')}><code>{`{${v}}`}</code></button>
                      ))}
                    </div>
                  </>
                )}
                {(a.kind === 'grant_role' || a.kind === 'revoke_role') && (
                  <select id={`flow-action-role-${i}`} style={inputStyle} value={a.role_id} onChange={(e) => updateAction(i, { role_id: e.target.value })} aria-label={t('flows.target_role_aria')} aria-invalid={formErrorField === `flow-action-role-${i}` ? true : undefined} aria-describedby={formErrorField === `flow-action-role-${i}` ? 'flow-form-error' : undefined}>
                    <option value="">{t('flows.role_select')}</option>
                    {roles.map((r) => <option key={r.id} value={r.id}>@{r.name}</option>)}
                  </select>
                )}
                {a.kind === 'timeout_member' && (
                  <input id={`flow-action-minutes-${i}`} style={inputStyle} type="number" min="1" max={limits.timeout_max_minutes || 60} placeholder={t('flows.minutes_placeholder', { max: limits.timeout_max_minutes || 60 })} value={a.minutes} onChange={(e) => updateAction(i, { minutes: e.target.value })} aria-label={t('flows.minutes_aria')} aria-invalid={formErrorField === `flow-action-minutes-${i}` ? true : undefined} aria-describedby={formErrorField === `flow-action-minutes-${i}` ? 'flow-form-error' : undefined} />
                )}
                {a.kind === 'add_reaction' && (
                  <>
                    <input style={inputStyle} type="text" placeholder={t('flows.emoji_hint')} value={a.emoji || ''} onChange={(e) => updateAction(i, { emoji: e.target.value })} aria-label={t('flows.graph_editor.param_emoji')} />
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.emoji_hint')}</span>
                  </>
                )}
              </div>
            ))}
            <div>
              <button type="button" disabled={formData.actions.length >= (limits.max_actions_per_rule || 3)} onClick={() => setFormData((f) => ({ ...f, actions: [...f.actions, blankAction()] }))} style={smallBtn}>
                <Plus size={14} /> {t('flows.add_action')}
              </button>
            </div>
            {formData.actions.some((a) => a.kind === 'timeout_member') && (
              <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '12px' }}>
                {t('flows.timeout_note', { max: limits.timeout_max_minutes || 60 })}
              </p>
            )}
            {formData.actions.some((a) => tierOf(a.kind) === 'L2') && (
              <div style={{ border: '1px solid var(--panel-border)', borderRadius: '8px', padding: '8px 10px' }}>
                <strong style={{ fontSize: '12px' }}>{t('flows.l2_explainer_title')}</strong>
                <p style={{ margin: '4px 0 0', fontSize: '12px', color: 'var(--text-muted)' }}>{t('flows.l2_explainer_body', { tier: 'L2' })}</p>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button type="submit" style={{ display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'center', padding: '10px 20px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' }}>
              <Plus size={18} /> {editingId ? t('flows.save_changes') : t('flows.save_new')}
            </button>
            {editingId && (
              <button type="button" onClick={resetForm} style={smallBtn}><X size={14} /> {t('flows.cancel_edit')}</button>
            )}
          </div>
        </form>
      )}

      <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>{t('flows.history_title')}</h3>
      <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap', marginBottom: '12px' }}>
        <select
          style={{ ...inputStyle, maxWidth: '320px' }}
          value={auditRuleFilter}
          onChange={(e) => { setAuditRuleFilter(e.target.value); fetchExecutions(e.target.value); }}
          aria-label={t('flows.rule_filter_aria')}
        >
          <option value="">{t('flows.all_rules')}</option>
          {rules.map((r) => <option key={r.id} value={r.id}>{r.name || r.id}</option>)}
        </select>
        <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{t('flows.records_count', { count: executions.length })}</span>
      </div>
      {executions.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>{t('flows.history_empty')}</p>
      ) : (
        <div style={{ overflowX: 'auto', border: '1px solid var(--panel-border)', borderRadius: '12px' }}>
          <table style={{ borderCollapse: 'collapse', width: '100%', minWidth: '760px', fontSize: '13px' }}>
            <thead>
              <tr>
                {[t('flows.col_time'), t('flows.col_rule'), t('flows.col_trigger'), t('flows.col_action'), t('flows.col_outcome'), t('flows.col_reason'), t('flows.col_target'), t('flows.col_preview')].map((h) => (
                  <th key={h} style={{ textAlign: 'left', padding: '10px 12px', borderBottom: '1px solid var(--panel-border)', whiteSpace: 'nowrap', background: 'var(--card-bg, #ffffff)' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {executions.map((ex) => (
                <tr key={ex.execution_id || `${ex.rule_id}-${ex.created_at}`}>
                  <td style={{ padding: '8px 12px', whiteSpace: 'nowrap' }}>{ex.created_at ? String(ex.created_at).replace('T', ' ').slice(0, 19) : '—'}</td>
                  <td style={{ padding: '8px 12px' }}>{ruleNameOf(ex.rule_id)}</td>
                  <td style={{ padding: '8px 12px' }}>{ex.trigger_type ? eventLabel(ex.trigger_type) : '—'}</td>
                  <td style={{ padding: '8px 12px' }}>{ex.action_kind ? `${actionLabel(ex.action_kind)}${ex.action_tier ? ` · ${tierChipLabel(ex.action_tier)}` : ''}` : '—'}</td>
                  <td style={{ padding: '8px 12px' }}>{badge(outcomeLabel(ex.outcome), ex.outcome === 'executed' ? '#15803d' : ex.outcome === 'dry_run' ? '#92400e' : '#b91c1c', ex.outcome || undefined)}</td>
                  <td style={{ padding: '8px 12px' }}>{ex.reason_code ? <span title={ex.reason_code}>{reasonLabel(ex.reason_code)}</span> : '—'}</td>
                  <td style={{ padding: '8px 12px' }}>
                    {[
                      ex.target_role_id ? roleName(ex.target_role_id) : '',
                      ex.target_channel_id ? channelName(ex.target_channel_id) : '',
                      ex.target_name ? String(ex.target_name) : (ex.trigger_actor_id ? String(ex.trigger_actor_id).slice(0, 10) : ''),
                    ].filter(Boolean).join(' · ') || '—'}
                  </td>
                  <td style={{ padding: '8px 12px', whiteSpace: 'nowrap' }}>
                    {ex.rendered_preview_len != null ? t('flows.preview_chars', { len: ex.rendered_preview_len }) : '—'}
                    {ex.rendered_preview_hash ? <span style={{ color: 'var(--text-muted)' }}> · {String(ex.rendered_preview_hash).slice(0, 8)}</span> : ''}
                    {ex.depth != null && ex.depth !== 0 ? <span style={{ color: 'var(--text-muted)' }}> · d={ex.depth}</span> : ''}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      </div>
      )}

      {presetCreate && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(15, 23, 42, 0.55)', display: 'flex', alignItems: 'flex-start', justifyContent: 'center', padding: '24px 12px', overflowY: 'auto', zIndex: 1000 }} role="presentation" onClick={() => { if (!presetCreate.busy) setPresetCreate(null); }}>
          <div ref={presetDialogRef} role="dialog" aria-modal="true" tabIndex={-1} aria-label={t('flows.preset_create_title', { preset: presetCreate.preset.name })} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '20px', width: 'min(560px, 100%)', display: 'grid', gap: '12px' }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
              <strong style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Workflow size={18} /> {t('flows.preset_create_title', { preset: presetCreate.preset.name })}</strong>
              <button type="button" onClick={() => setPresetCreate(null)} disabled={presetCreate.busy} style={smallBtn} title={t('flows.close')}><X size={14} /> {t('flows.close')}</button>
            </div>
            {presetCreate.created ? (
              <div style={{ display: 'grid', gap: '10px' }}>
                <p style={{ margin: 0, color: '#15803d' }} role="status">{t('flows.preset_create_success', { name: presetCreate.created.name || presetCreate.preset.name })}</p>
                <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>{t('flows.preset_create_draft_note')}</p>
                <div style={{ border: '1px solid var(--panel-border)', borderRadius: '10px', padding: '12px', display: 'grid', gap: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                    <strong style={{ wordBreak: 'break-word' }}>{presetCreate.created.name}</strong>
                    <span style={{ display: 'flex', gap: '6px', flexShrink: 0 }}>
                      {presetCreate.created.tier && badge(presetCreate.created.tier, '#475569')}
                      {badge(stateLabel(presetCreate.created.state), STATE_COLORS[presetCreate.created.state] || '#64748b')}
                    </span>
                  </div>
                  <p style={{ margin: 0, fontSize: '13px' }}><strong>{t('flows.event_label')}</strong> {eventLabel(presetCreate.created.event_type)}</p>
                  <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>
                    <strong>{t('flows.conditions_label')}</strong> {(presetCreate.created.conditions || []).length ? presetCreate.created.conditions.map(summarizeCondition).join(' · ') : t('flows.conditions_none')}
                  </p>
                  {(presetCreate.created.actions || []).map((a, i) => (
                    <p key={i} style={{ margin: 0, fontSize: '13px' }}>{summarizeAction(a)}</p>
                  ))}
                </div>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  <button type="button" onClick={() => goToCreatedRule(true)} style={{ ...smallBtn, background: '#5865F2', borderColor: '#5865F2', color: '#ffffff' }}>
                    <FlaskConical size={14} /> {t('flows.preset_create_test')}
                  </button>
                  <button type="button" onClick={() => goToCreatedRule(false)} style={smallBtn}>
                    <Play size={14} /> {t('flows.preset_create_open_rule')}
                  </button>
                </div>
              </div>
            ) : (
              <form onSubmit={submitPresetCreate} style={{ display: 'grid', gap: '12px' }}>
                <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>{presetDescription(presetCreate.preset)}</p>
                <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>{t('flows.preset_create_draft_note')}</p>
                {presetCreate.preset.env_gate && !presetCreate.preset.env_gate.enabled && (
                  <div style={{ border: '1px solid #fde68a', background: 'rgba(217, 119, 6, 0.08)', borderRadius: '10px', padding: '10px 12px', color: '#92400e', fontSize: '13px' }} role="alert">
                    {t('flows.preset_env_gate_off', { switch: presetCreate.preset.env_gate.switch })}
                  </div>
                )}
                {presetCreate.error && <div style={{ color: '#b91c1c' }} role="alert">{presetCreate.error}</div>}
                <label style={{ display: 'grid', gap: '6px', fontSize: '13px' }}>
                  {t('flows.preset_create_name_label')}
                  <input style={inputStyle} value={presetCreate.name} placeholder={presetCreate.preset.name} onChange={(e) => setPresetCreate((s) => ({ ...s, name: e.target.value }))} aria-label={t('flows.preset_create_name_label')} />
                </label>
                {(presetCreate.preset.params || []).map((param) => {
                  const required = (presetCreate.preset.required_params || []).includes(param);
                  const defaultText = presetParamDefault(presetCreate.preset, param);
                  return (
                    <label key={param} style={{ display: 'grid', gap: '6px', fontSize: '13px' }}>
                      <span>{presetParamLabel(param)}{required ? ' *' : ''} <code>({param})</code></span>
                      {presetParamInput(param)}
                      {defaultText && (
                        <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{t('flows.preset_param_default', { default: defaultText })}</span>
                      )}
                    </label>
                  );
                })}
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  <button type="submit" disabled={presetCreate.busy} style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '10px 20px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: presetCreate.busy ? 'wait' : 'pointer', opacity: presetCreate.busy ? 0.6 : 1 }}>
                    <Plus size={16} /> {t('flows.preset_create_submit')}
                  </button>
                  <button type="button" onClick={() => setPresetCreate(null)} disabled={presetCreate.busy} style={smallBtn}><X size={14} /> {t('flows.close')}</button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default FlowsPage;
