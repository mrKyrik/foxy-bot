import { useEffect, useState, useContext } from 'react';
import axios from 'axios';
import { Activity, AlertTriangle, Shield, Clock, LayoutDashboard, RefreshCw, Volume2, MessageSquare, Wrench, CheckCircle2, Circle, ArrowRight, ListChecks } from 'lucide-react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { GuildContext } from '../GuildContext';
import { useLocale } from '../i18n/LocaleContext.jsx';
import UserAvatar from '../components/UserAvatar';
import { API_BASE_URL } from '../config';
import DitherFox from '../components/DitherFox';
import { getRequestError } from '../utils/apiError';
import { analyticsChannelLabel } from '../utils/analyticsLabels';
import { classifyOverview } from '../utils/overviewState';
import { summarizeEssentials, ESSENTIAL_LINKS } from '../utils/overviewEssentials';
import { LANGUAGE_NAMES } from '../i18n/i18n.js';

const EVENT_TYPE_MAP = {
  ses_join: { labelKey: 'overview.event.joined_channel', color: 'var(--accent-green, #556B2F)', icon: Volume2 },
  ses_leave: { labelKey: 'overview.event.left_channel', color: 'var(--accent-red, #65A30D)', icon: Volume2 },
  ses_switch_join: { labelKey: 'overview.event.channel_changed', color: 'var(--accent-blue, #556B2F)', icon: Volume2 },
  ses_switch_leave: { labelKey: 'overview.event.channel_changed', color: 'var(--accent-blue, #556B2F)', icon: Volume2 },
  ses_camera_on: { labelKey: 'overview.event.camera_on', color: 'var(--accent-green, #556B2F)', icon: Volume2 },
  ses_camera_off: { labelKey: 'overview.event.camera_off', color: 'var(--text-muted, #5A6B45)', icon: Volume2 },
  ses_stream_on: { labelKey: 'overview.event.stream_started', color: 'var(--accent, #4D7C0F)', icon: Volume2 },
  ses_stream_off: { labelKey: 'overview.event.stream_stopped', color: 'var(--text-muted, #5A6B45)', icon: Volume2 },
  msg_delete: { labelKey: 'overview.event.message_deleted', color: 'var(--accent-red, #65A30D)', icon: MessageSquare },
  msg_edit: { labelKey: 'overview.event.message_edited', color: 'var(--accent-orange, #C2410C)', icon: MessageSquare },
  mod_msg_delete: { labelKey: 'overview.event.moderator_deleted_message', color: 'var(--accent-red, #65A30D)', icon: MessageSquare },
  mod_channel: { labelKey: 'overview.event.channel_changed_by_moderator', color: 'var(--accent-orange, #C2410C)', icon: Wrench },
  mod_role: { labelKey: 'overview.event.role_changed', color: 'var(--color-purple, #78716C)', icon: Shield },
  srv_role: { labelKey: 'overview.event.server_role_updated', color: 'var(--color-purple, #78716C)', icon: Shield },
  srv_perm: { labelKey: 'overview.event.permission_updated', color: 'var(--color-purple, #78716C)', icon: Shield },
  role_add: { labelKey: 'overview.event.role_granted', color: 'var(--accent-green, #556B2F)', icon: Shield },
  role_remove: { labelKey: 'overview.event.role_removed', color: 'var(--accent-red, #65A30D)', icon: Shield },
  role_sync_add: { labelKey: 'overview.event.role_synced', color: 'var(--accent-blue, #556B2F)', icon: Shield },
  ticket_create: { labelKey: 'overview.event.ticket_opened', color: 'var(--accent, #4D7C0F)', icon: Activity },
  ticket_close: { labelKey: 'overview.event.ticket_closed', color: 'var(--text-muted, #5A6B45)', icon: Activity },
  app_create: { labelKey: 'overview.event.application_submitted', color: 'var(--accent-blue, #556B2F)', icon: Activity },
  invite_use: { labelKey: 'overview.event.invite_used', color: 'var(--accent-green, #556B2F)', icon: Activity },
  oda_create: { labelKey: 'overview.event.private_room_created', color: 'var(--accent-green, #556B2F)', icon: Volume2 },
  oda_delete: { labelKey: 'overview.event.private_room_deleted', color: 'var(--accent-red, #65A30D)', icon: Volume2 },
  oda_update: { labelKey: 'overview.event.private_room_updated', color: 'var(--accent-orange, #C2410C)', icon: Volume2 },
  BAN: { labelKey: 'overview.event.user_banned', color: 'var(--accent-red, #65A30D)', icon: Shield },
  mod_ban: { labelKey: 'overview.event.moderator_banned', color: 'var(--accent-red, #65A30D)', icon: Shield },
  PURGE: { labelKey: 'overview.event.bulk_message_delete', color: 'var(--accent-red, #65A30D)', icon: MessageSquare },
  NUKE: { labelKey: 'overview.event.channel_nuked', color: 'var(--accent-red, #65A30D)', icon: Wrench },
  ROLE_ADD: { labelKey: 'overview.event.admin_granted_role', color: 'var(--accent-green, #556B2F)', icon: Shield },
  ROLE_REMOVE: { labelKey: 'overview.event.admin_removed_role', color: 'var(--accent-red, #65A30D)', icon: Shield }
};

const OverviewPage = () => {
  const { t, locale } = useLocale();
  const { activeGuildId, guilds, channelMap } = useContext(GuildContext);
  const [stats, setStats] = useState(null);
  // Ilk-kurulum karti icin tek ekstra settings GET'i: null = henuz yuklenmedi/hata
  // (kart gosterilmez; uydurma "yapilmadi" durumu uretilmez).
  const [setup, setSetup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const fetchStats = async () => {
    if (!activeGuildId) { setLoading(false); return; }
    try {
      const res = await axios.get(`${API_BASE_URL}/stats/${activeGuildId}`);
      setStats(res.data);
      setLoadError('');
    } catch (e) {
      setLoadError(getRequestError(e, t('overview.stats_load_failed')));
    } finally {
      setLoading(false);
    }
  };

  // GET'ler: /settings/{guild} -> channels + language (SettingsPage ile ayni sozlesme),
  // /settings/welcome/{guild} -> hosgeldin durumu (Settings welcome blogu ile ayni sozlesme;
  // basarisiz olursa welcomeSet null kalir = dogrulanamadi, uydurma durum uretilmez).
  const fetchSetup = async () => {
    if (!activeGuildId) { setSetup(null); return; }
    try {
      const [res, welcomeRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/settings/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/settings/welcome/${activeGuildId}`).catch(() => null),
      ]);
      const channels = res.data?.channels || {};
      // Essentials summary (log count, welcome channel, language value) from
      // the same two payloads; summarizeEssentials keeps welcomeSet null
      // when the welcome fetch failed so no status is invented.
      const essentials = summarizeEssentials({
        channels,
        language: res.data?.language,
        welcome: welcomeRes ? welcomeRes.data : null,
      });
      setSetup(essentials);
    } catch {
      setSetup(null);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- data-fetch effect; the initial-load setState is intentional
    setLoading(true);
    fetchStats();

    // Auto-refresh every 10 seconds
    const interval = setInterval(fetchStats, 10000);
    return () => clearInterval(interval);
  }, [activeGuildId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- guild degisince eski setup durumunu temizle; yeni fetch asagida
    setSetup(null);
    fetchSetup();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- fetchSetup her render'da yeniden kurulur; guild degisince tek sefer calisir
  }, [activeGuildId]);

  const activeGuild = guilds.find(g => g.id === activeGuildId);
  // loading (skeleton) vs error (retry panel) vs empty/ready (stats) are
  // distinct states; a failed background refresh with stats present only
  // adds the banner below, it does not swap in the error/loading card.
  const overviewStatus = classifyOverview({ activeGuildId, loading, loadError, stats });
  const retryLoad = () => { setLoading(true); setLoadError(''); fetchStats(); fetchSetup(); };

  const formatEventInfo = (eventType) => {
    const entry = EVENT_TYPE_MAP[eventType];
    if (!entry) return { label: eventType || t('overview.unknown_event'), color: 'var(--accent-blue, #556B2F)', icon: Activity };
    return { ...entry, label: t(entry.labelKey) };
  };


  const relativeTime = (ts) => {
    if (!ts) return t('overview.unknown_time');
    // eslint-disable-next-line react-hooks/purity -- current time needed (display/preset calc)
    const diff = Date.now() - new Date(ts).getTime();
    const m = Math.floor(diff / 60000);
    if (m < 1) return t('overview.just_now');
    if (m < 60) return t('overview.minutes_ago', { minutes: m });
    const h = Math.floor(m / 60);
    if (h < 24) return t('overview.hours_ago', { hours: h });
    const day = Math.floor(h / 24);
    if (day < 30) return t('overview.days_ago', { days: day });
    return new Date(ts).toLocaleDateString(locale);
  };

  // From event type to the related log page — makes the row clickable
  const logRouteFor = (eventType = '') => {
    if (eventType.startsWith('ses_')) return '/logs/ses';
    if (eventType.startsWith('msg_') || eventType.startsWith('mod_msg')) return '/logs/mesaj';
    if (eventType.startsWith('mod_') || eventType === 'PURGE' || eventType === 'NUKE') return '/logs/mod';
    if (eventType.startsWith('srv_') || eventType.includes('channel') || eventType.includes('emoji')) return '/logs/sunucu';
    if (eventType.startsWith('warn_') || eventType.includes('uyari')) return '/logs/uyari';
    if (eventType.startsWith('role_') || eventType.startsWith('ROLE_')) return '/logs/rol';
    if (eventType.startsWith('ticket_')) return '/logs/ticket';
    if (eventType.startsWith('app_')) return '/logs/basvuru';
    if (eventType.startsWith('invite_')) return '/logs/davet';
    if (eventType.startsWith('oda_')) return '/logs/oda';
    if (eventType === 'BAN' || eventType === 'mod_ban') return '/logs/mod';
    return '/logs/ses';
  };

  // Ilk-kurulum maddeleri. done=true/false yalniz settings/welcome GET'lerinden
  // uretilebilenler icin; done=null = bu veri sozlesmesinden dogrulanamaz (panel
  // erisimi, akis varligi): madde yol gosterme olarak durur, "yapilmadi" diye
  // isaretlenmez ve karti gizlemez. Hosgeldin maddesi Settings welcome bloguna gider.
  // Getting-started essentials: status text is derived from the loaded
  // payloads (welcome enabled/channel, log-channel count, language code);
  // each row deep-links to its SettingsPage anchor (logs to log switches).
  const welcomeStatus = !setup || setup.welcomeSet === null
    ? t('overview.essentials.status_unknown')
    : setup.welcomeSet
      ? (setup.welcomeChannelId
        ? t('overview.essentials.welcome_set_channel', { channel: analyticsChannelLabel({ channel_id: setup.welcomeChannelId }, channelMap) })
        : t('overview.essentials.welcome_set_auto'))
      : t('overview.essentials.status_not_set');
  const logStatus = setup && setup.logChannelCount > 0
    ? t('overview.essentials.logs_count', { count: setup.logChannelCount })
    : t('overview.essentials.status_not_set');
  const languageStatus = setup && setup.languageCode
    ? t('overview.essentials.language_value', { language: LANGUAGE_NAMES[setup.languageCode] || setup.languageCode })
    : t('overview.essentials.language_default');
  const setupItems = setup ? [
    { key: 'log_channels', done: setup.logChannelsConfigured, to: ESSENTIAL_LINKS.logs, status: logStatus },
    { key: 'language', done: setup.languageSet, to: ESSENTIAL_LINKS.language, status: languageStatus },
    { key: 'panel_access', done: null, to: '/panel-access' },
    { key: 'welcome', done: setup.welcomeSet ?? null, to: ESSENTIAL_LINKS.welcome, status: welcomeStatus },
    { key: 'flows', done: null, to: '/flows' },
  ] : [];
  // Kart yalniz dogrulanabilir maddelerden biri eksikse gorunur; hepsi tamamsa gizlenir.
  const showSetupCard = Boolean(setup && (!setup.logChannelsConfigured || !setup.languageSet || setup.welcomeSet === false));

  // First-glance layer (plain-language status + one next action), derived
  // only from payloads already loaded above: `setup` (essentials summary)
  // and `stats.recent_logs`. No new fetch. Verifiably-missing essentials
  // are the setupItems with done === false (logs, language, welcome), in
  // checklist order; null items (panel access, flows) are never claimed
  // missing. With nothing missing the action goes to this page's strongest
  // card (Recent Activities, when it has records) or to Flows.
  const missingEssentials = setup ? setupItems.filter((item) => item.done === false) : [];
  const missingNames = missingEssentials.map((item) => t(`overview.first_glance.item_${item.key}`));
  const firstGlanceStatus = !setup
    ? t('overview.first_glance.checking')
    : setup.allSet
      ? t('overview.first_glance.ready')
      : missingEssentials.length === 1
        ? t('overview.first_glance.missing_one', { item: missingNames[0] })
        : missingEssentials.length > 1
          ? t('overview.first_glance.missing_many', {
              count: missingEssentials.length,
              items: new Intl.ListFormat(locale, { style: 'long', type: 'conjunction' }).format(missingNames),
            })
          : t('overview.first_glance.unverified_welcome');
  const firstMissingEssential = missingEssentials[0] || null;
  const primaryAction = !setup
    ? null
    : firstMissingEssential
      ? { to: firstMissingEssential.to, labelKey: `overview.first_glance.action_${firstMissingEssential.key}` }
      : setup.allSet
        ? (stats?.recent_logs?.length
            ? { to: '#overview-recent-activity', labelKey: 'overview.first_glance.action_recent_activity' }
            : { to: '/flows', labelKey: 'overview.first_glance.action_flows' })
        : { to: ESSENTIAL_LINKS.welcome, labelKey: 'overview.first_glance.action_check_welcome' };

  return (
    <div style={{ height: '100%', overflowY: 'auto', maxWidth: '1120px' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '24px', marginBottom: '28px', flexWrap: 'wrap' }}>
        <div className="page-head">
          <div className="kicker" style={{ marginBottom: '10px' }}>
            <LayoutDashboard size={13} /> {activeGuild ? activeGuild.name : t('overview.panel_name')}
          </div>
          <h1 className="page-title">
            {t('overview.title_before')} <em>{t('overview.title_highlight')}</em>
          </h1>
          <p className="page-sub">
            {activeGuild
              ? t('overview.subtitle_with_guild')
              : t('overview.subtitle_loading')}
          </p>
        </div>
        <button
          onClick={retryLoad}
          style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.85rem', flex: 'none', marginTop: '6px' }}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          {t('common.refresh')}
        </button>
      </header>

      <motion.section
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="glass-panel"
        style={{ marginBottom: '26px', padding: '18px 26px', display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}
        aria-label={t('overview.first_glance.aria')}
      >
        <p role="status" style={{ flex: '1 1 320px', margin: 0, fontSize: '1.05rem', lineHeight: 1.45, color: 'var(--text-primary)', fontWeight: setup?.allSet ? 600 : 400 }}>
          {firstGlanceStatus}
        </p>
        {primaryAction && (
          <Link
            to={primaryAction.to}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'var(--accent-fill, #C8FF2E)', color: 'var(--text-primary)', fontWeight: 700, textDecoration: 'none', padding: '10px 18px', borderRadius: '999px', flex: 'none' }}
          >
            {t(primaryAction.labelKey)} <ArrowRight size={15} aria-hidden="true" />
          </Link>
        )}
      </motion.section>

      {loadError && stats && (
        <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {loadError}
        </div>
      )}

      {setup?.allSet ? (
        <motion.section
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          className="glass-panel"
          style={{ marginBottom: '26px', padding: '14px 26px', display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}
          aria-label={t('overview.essentials.all_set')}
        >
          <CheckCircle2 size={16} color="var(--accent-green, #556B2F)" aria-hidden="true" />
          <strong style={{ color: 'var(--text-primary)', fontSize: '0.95rem' }}>{t('overview.essentials.all_set')}</strong>
          <span style={{ color: 'var(--text-muted)', fontSize: '0.83rem' }}>{welcomeStatus} · {logStatus} · {languageStatus}</span>
        </motion.section>
      ) : showSetupCard && (
        <motion.section
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          className="glass-panel"
          style={{ marginBottom: '26px', padding: '10px 26px 14px' }}
          aria-label={t('overview.essentials.title')}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0 6px', gap: '12px', flexWrap: 'wrap' }}>
            <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <ListChecks size={18} color="var(--accent)" /> {t('overview.essentials.title')}
            </h2>
          </div>
          <p style={{ color: 'var(--text-secondary)', margin: '0 0 8px' }}>{t('overview.essentials.subtitle')}</p>
          <div>
            {setupItems.map((item) => {
              const inner = (
                <>
                  <span className="activity-icon" aria-hidden="true">
                    {item.done === true
                      ? <CheckCircle2 size={16} color="var(--accent-green, #556B2F)" />
                      : <Circle size={16} color="var(--text-muted)" />}
                  </span>
                  <span style={{ flex: 1, minWidth: 0 }}>
                    <span style={{ display: 'block', fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.95rem' }}>
                      {t(`overview.setup.${item.key}.label`)}
                      {item.done === true && <span className="kicker" style={{ marginLeft: '10px' }}>{t('overview.setup.done')}</span>}
                    </span>
                    <span style={{ display: 'block', color: 'var(--text-muted)', fontSize: '0.83rem' }}>
                      {t(`overview.setup.${item.key}.desc`)}
                    </span>
                    {item.status && (
                      <span style={{ display: 'block', color: item.done === true ? 'var(--accent-green, #556B2F)' : 'var(--text-secondary)', fontSize: '0.83rem', fontWeight: 600 }}>
                        {item.status}
                      </span>
                    )}
                  </span>
                  {item.to && <ArrowRight size={15} color="var(--text-muted)" aria-hidden="true" />}
                </>
              );
              const rowStyle = item.to ? { textDecoration: 'none' } : {};
              return item.to ? (
                <Link key={item.key} to={item.to} className="activity-row" style={rowStyle}>{inner}</Link>
              ) : (
                <div key={item.key} className="activity-row" style={rowStyle}>{inner}</div>
              );
            })}
          </div>
        </motion.section>
      )}

      {stats ? (
        <>
          <motion.section
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="ledger"
            aria-label={t('overview.summary_aria')}
          >
            <div className="ledger-cell">
              <div className="ledger-label"><AlertTriangle size={13} color="var(--accent-red)" /> {t('overview.warns_label')}</div>
              <div className="ledger-value" style={{ color: 'var(--accent-red)' }}>{Number(stats.total_warns || 0).toLocaleString(locale)}</div>
              <div className="ledger-note">{t('overview.warns_note')}</div>
            </div>
            <div className="ledger-cell">
              <div className="ledger-label"><Shield size={13} color="var(--accent-blue)" /> {t('overview.admin_actions_label')}</div>
              <div className="ledger-value">{Number(stats.total_admin_actions || 0).toLocaleString(locale)}</div>
              <div className="ledger-note">{t('overview.admin_actions_note')}</div>
            </div>
            <div className="ledger-cell">
              <div className="ledger-label"><Activity size={13} color="var(--accent)" /> {t('overview.total_log_actions_label')}</div>
              <div className="ledger-value">{Number(stats.total_logs || 0).toLocaleString(locale)}</div>
              <div className="ledger-note">{t('overview.total_log_actions_note')}</div>
            </div>
          </motion.section>

          {stats.top_channels && stats.top_channels.length > 0 && (
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.06, duration: 0.3 }}
              className="glass-panel"
              style={{ marginTop: '26px', padding: '10px 26px 14px' }}
              aria-label={t('overview.top_channels_aria')}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0 6px' }}>
                <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <MessageSquare size={18} color="var(--accent)" /> {t('overview.top_channels_title')}
                </h2>
                <span className="kicker">{t('overview.top_channels_kicker')}</span>
              </div>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.82rem', margin: '0 0 8px' }}>{t('pages.analytics.all_time_note')}</p>
              <div>
                {stats.top_channels.map((entry, idx) => (
                  <div key={entry.channel_id} className="activity-row">
                    <span className="activity-icon"><MessageSquare size={16} color="var(--accent)" /></span>
                    <span style={{ flex: 1 }} title={String(entry.channel_id)}>{analyticsChannelLabel(entry, channelMap)}</span>
                    <span>{t('overview.channel_messages', { count: Number(entry.total || 0).toLocaleString(locale) })}</span>
                  </div>
                ))}
              </div>
            </motion.section>
          )}

          {stats.recent_logs && stats.recent_logs.length > 0 ? (
            <motion.section
              id="overview-recent-activity"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.12, duration: 0.3 }}
              className="glass-panel"
              style={{ marginTop: '26px', padding: '10px 26px 14px' }}
              aria-label={t('overview.recent_activities_aria')}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0 6px' }}>
                <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <Clock size={18} color="var(--accent)" /> {t('overview.recent_activities_title')}
                </h2>
                <span className="kicker">{t('overview.recent_activities_kicker')}</span>
              </div>
              <div>
                {stats.recent_logs.map((log, idx) => {
                  const evInfo = formatEventInfo(log.event_type);
                  const EventIcon = evInfo.icon;
                  return (
                    <a
                      key={idx}
                      href={logRouteFor(log.event_type)}
                      className="activity-row"
                      title={t('overview.open_log_page')}
                      style={{ textDecoration: 'none' }}
                    >
                      <span className="activity-icon" aria-hidden="true">
                        <EventIcon size={16} color={evInfo.color} />
                      </span>
                      <UserAvatar
                        src={log.avatar_url}
                        userId={log.user_id}
                        size={38}
                        alt="avatar"
                        style={{ borderRadius: '10px', border: '1px solid var(--panel-border)', flex: 'none' }}
                      />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                          <span style={{ fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.95rem' }}>{evInfo.label}</span>
                          {log.source === 'admin' && (
                            <span className="admin-chip">ADMIN</span>
                          )}
                        </div>
                        <div className="mono" style={{ color: 'var(--text-muted)', fontSize: '0.78rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {log.username ? `${log.username} (${log.user_id})` : (log.user_id ? t('overview.user_id', { id: log.user_id }) : (log.details_text || t('overview.generic_action')))}
                        </div>
                      </div>
                      <div
                        style={{ color: 'var(--text-secondary)', fontSize: '0.83rem', display: 'flex', alignItems: 'center', gap: '5px', flex: 'none', fontVariantNumeric: 'tabular-nums' }}
                        title={log.timestamp ? new Date(log.timestamp).toLocaleString(locale) : undefined}
                      >
                        <Clock size={13} color="var(--text-muted)" />
                        {relativeTime(log.timestamp)}
                      </div>
                    </a>
                  );
                })}
              </div>
            </motion.section>
          ) : (
            <div className="glass-panel" style={{ marginTop: '26px', padding: '44px 32px', textAlign: 'center' }}>
              <DitherFox width={150} style={{ marginBottom: '10px' }} />
              <h3 style={{ fontSize: '1.3rem', marginBottom: '8px' }}>{t('overview.no_records_title')}</h3>
              <p style={{ color: 'var(--text-secondary)' }}>{t('overview.no_records_desc')}</p>
            </div>
          )}
        </>
      ) : overviewStatus === 'error' ? (
        <div className="glass-panel" style={{ padding: '52px 32px', textAlign: 'center' }} role="alert">
          <DitherFox width={150} style={{ marginBottom: '10px' }} />
          <h3 style={{ fontSize: '1.4rem', marginBottom: '8px' }}>{t('overview.stats_failed_title')}</h3>
          <p style={{ color: 'var(--text-secondary)' }}>{t('overview.stats_failed_desc')}</p>
          <button onClick={retryLoad} style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', fontSize: '0.85rem', marginTop: '14px' }}>
            <RefreshCw size={14} /> {t('common.retry')}
          </button>
        </div>
      ) : (
        <div className="glass-panel" style={{ padding: '32px' }} role="status" aria-busy="true" aria-label={t('overview.stats_loading_desc')}>
          {['62%', '38%', '84%'].map((w) => (
            <div key={w} aria-hidden="true" style={{ height: '26px', width: w, borderRadius: '8px', marginBottom: '16px', background: 'rgba(255,255,255,0.08)' }} />
          ))}
        </div>
      )}
    </div>
  );
};

export default OverviewPage;
