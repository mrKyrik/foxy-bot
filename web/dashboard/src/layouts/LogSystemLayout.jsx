import { useState, useEffect, useRef, useContext, lazy, Suspense } from 'react';
import axios from 'axios';
import { Routes, Route, useLocation, Navigate, NavLink } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeft, Server, Menu, X } from 'lucide-react';
import LogSidebar from '../components/LogSidebar';
import LanguageSwitcher from '../components/LanguageSwitcher.jsx';
import NoGuildState from '../components/NoGuildState';
import TimelineMinimap from '../components/TimelineMinimap';
import GlobalTimePicker from '../components/GlobalTimePicker';
import UserLookPanel from '../components/UserLookPanel';

// Pages
import VoiceLogPage from '../pages/VoiceLogPage';
import MessageLogPage from '../pages/MessageLogPage';
import ModLogPage from '../pages/ModLogPage';
import ServerLogPage from '../pages/ServerLogPage';
import WarnLogPage from '../pages/WarnLogPage';
import TicketLogPage from '../pages/TicketLogPage';
import AppLogPage from '../pages/AppLogPage';
import InviteLogPage from '../pages/InviteLogPage';
import RoleLogPage from '../pages/RoleLogPage';
import OdaLogPage from '../pages/OdaLogPage';
// SettingsPage is by far the largest log-area page (93kB source) and is
// only reached at /logs/settings — keep it out of the log chunk that
// every other log route loads.
const SettingsPage = lazy(() => import('../pages/SettingsPage'));

import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { getRequestError } from '../utils/apiError';
import { useModalDialog } from '../hooks/useModalDialog';
import { useMobileDrawer } from '../hooks/useMobileDrawer';

const LogSystemLayout = () => {
  const { guilds, activeGuildId, changeGuild, refreshGuilds, guildsLoading, requestGuildChange } = useContext(GuildContext);
  const { t } = useLocale();
  const hasGuild = Array.isArray(guilds) && guilds.length > 0;
  const location = useLocation();
  const isSettings = location.pathname.includes('/settings');
  const [logs, setLogs] = useState([]);
  const [loadError, setLoadError] = useState('');
  // True until the first log fetch for the current guild/range settles;
  // prevents the inner log pages flashing their empty states.
  const [logsLoading, setLogsLoading] = useState(true);
  
  // User Look Panel State
  const [selectedUserForLook, setSelectedUserForLook] = useState(null);

  // Off-canvas drawer state (<=860px, index.css); harmless on desktop.
  const [navOpen, setNavOpen] = useState(false);
  const closeNav = () => setNavOpen(false);
  // Mobile drawer a11y (useModalDialog pattern): focus into the drawer on
  // open, Tab trapped while open, Escape closes, focus returns to the
  // hamburger toggle on close (hook restores the pre-open element).
  const drawerRef = useModalDialog(navOpen, closeNav);
  // Crossing >860px (resize/rotation) closes the drawer, releasing the
  // focus trap, and locks background scroll while open (P25 F7).
  useMobileDrawer(navOpen, closeNav);
  
  // Zaman State'leri
  const [fetchRange, setFetchRange] = useState(() => {
    const end = Date.now();
    const start = end - (86400000 * 7); // Default: Son 7 gün
    return { start, end, isLive: true, hours: 168 };
  });
  const [globalRange, setGlobalRange] = useState(null);
  const [viewWindow, setViewWindow] = useState(null);

  const [selectedTags, setSelectedTags] = useState([]);
  const [availableTags, setAvailableTags] = useState([]);

  const lastDataSignature = useRef('');

  const fetchData = async () => {
    try {
      let currentStart = fetchRange.start;
      let currentEnd = fetchRange.end;
      
      if (fetchRange.isLive && fetchRange.hours) {
        currentEnd = Date.now();
        currentStart = currentEnd - (fetchRange.hours * 60 * 60 * 1000);
      }
      
      if (!activeGuildId) return;

      const url = `${API_BASE_URL}/logs/${activeGuildId}?start_time=${currentStart}&end_time=${currentEnd}`;
      const logRes = await axios.get(url);
      setLoadError('');
      const allLogs = logRes.data.logs || []; 
      
      const newSig = allLogs.length > 0 ? `${allLogs.length}-${allLogs[0].id}-${allLogs[allLogs.length-1].id}` : 'empty';
      if (lastDataSignature.current === newSig) {
        setGlobalRange([currentStart, currentEnd]);
        return;
      }
      lastDataSignature.current = newSig;

      const userMap = new Map();
      const channelMap = new Map();
      const categoryMap = new Map();
      const roleMap = new Map();

      setGlobalRange([currentStart, currentEnd]);
      setViewWindow(prev => {
          if (!prev || prev[0] < currentStart || prev[1] > currentEnd) {
              return [currentStart, currentEnd];
          }
          return prev;
      });

      allLogs.forEach(l => {
         l.ts = l.timestamp; // Fix ev.ts undefined issue
         // Users
         if (l.user_id && !userMap.has(l.user_id)) {
            userMap.set(l.user_id, { type: 'user', id: l.user_id, name: l.username || l.user_id, avatar_url: l.avatar_url });
         }
         if (l.admin_id && !userMap.has(l.admin_id)) {
            userMap.set(l.admin_id, { type: 'user', id: l.admin_id, name: l.admin_name || l.admin_id, avatar_url: l.admin_avatar_url });
         }
         // Roles & Channels
         const isRoleEvent = l.event_type && (l.event_type.includes('role') || l.event_type.includes('rol'));
         if (isRoleEvent) {
             const rId = l.role_id || l.channel_id;
             if (rId && !roleMap.has(rId)) {
                 roleMap.set(rId, { type: 'role', id: rId, name: l.role_name || rId });
             }
         } else {
             if (l.channel_id && !channelMap.has(l.channel_id)) {
                 channelMap.set(l.channel_id, { type: 'channel', id: l.channel_id, name: l.channel_name || l.channel_id });
             }
         }
         
         // Categories
         if (l.category_id && !categoryMap.has(l.category_id)) {
            categoryMap.set(l.category_id, { type: 'category', id: l.category_id, name: l.category_name || l.category_id });
         }
      });
      setAvailableTags([...userMap.values(), ...roleMap.values(), ...channelMap.values(), ...categoryMap.values()]);
      setLogs(allLogs);

    } catch (error) {
      console.error("Veri çekme hatası:", error);
      setLoadError(prev => prev || getRequestError(error, t('logs.chrome.load_error')));
    } finally {
      setLogsLoading(false);
    }
  };

  useEffect(() => {
    // Mark loading so the inner pages do not flash empty states while
    // the first fetch for this guild/range is in flight. Polling calls
    // fetchData directly and does not re-enter this effect.
    setLogsLoading(true);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
    fetchData();

    // Sadece canlı izleme modunda ve sekme görünürken periyodik güncelle
    if (!fetchRange.isLive) return;

    const intervalTime = 10000; // 10 saniye
    let pollInterval = null;

    const startPolling = () => {
      if (!pollInterval && document.visibilityState === 'visible') {
        pollInterval = setInterval(fetchData, intervalTime);
      }
    };

    const stopPolling = () => {
      if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
      }
    };

    const handleVisibilityChange = () => {
      if (document.visibilityState === 'visible') {
        fetchData();
        startPolling();
      } else {
        stopPolling();
      }
    };

    startPolling();
    document.addEventListener('visibilitychange', handleVisibilityChange);

    return () => {
      stopPolling();
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [fetchRange, activeGuildId]);


  return (
    <div className="dashboard-layout">
      <a className="skip-link visually-hidden" href="#main-content">{t('common.skip_to_content')}</a>
      <LogSidebar availableTags={availableTags} selectedTags={selectedTags} setSelectedTags={setSelectedTags} isOpen={navOpen} onClose={closeNav} drawerRef={drawerRef} />
      {navOpen && <div className="sidebar-backdrop" onClick={closeNav} aria-hidden="true" />}
      
      <main id="main-content" tabIndex={-1} className="main-content" style={{ display: 'flex', flexDirection: 'column' }}>
        <motion.div 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          style={{ flex: 1, minHeight: 0, minWidth: 0, overflow: 'visible', display: 'flex', flexDirection: 'column' }}
        >
          
          {/* Persistent toolbar: back to the main panel + guild selector
              (GuildContext) stay available on every log sub-page,
              including settings. */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap', marginBottom: '20px', flexShrink: 0 }}>
            <button
              type="button"
              className="mobile-nav-toggle"
              aria-label={t('nav.main_menu')}
              aria-expanded={navOpen}
              aria-controls="log-sidebar"
              onClick={() => setNavOpen((v) => !v)}
            >
              {navOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <NavLink to="/" className="nav-item" style={{ textDecoration: 'none' }}>
              <ArrowLeft size={18} /> {t('common.back_to_main_panel')}
            </NavLink>
            {hasGuild && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span className="kicker" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                  <Server size={12} /> {t('nav.selected_server')}
                </span>
                <select
                  className="guild-select"
                  style={{ width: 'auto', minWidth: '180px' }}
                  value={activeGuildId || ''}
                  onFocus={() => refreshGuilds?.()}
                  onChange={(e) => {
                    const requestChange = requestGuildChange || changeGuild;
                    // A dirty-page guard may veto the switch; snap the
                    // select back to the still-active guild so it never
                    // shows a guild the panel did not switch to
                    // (mirrors MainSidebar).
                    if (requestChange(e.target.value) === false) e.target.value = activeGuildId || '';
                  }}
                  aria-label={t('nav.selected_server')}
                >
                  {guilds.map(g => (
                    <option key={g.id} value={g.id}>{g.name}</option>
                  ))}
                </select>
              </div>
            )}
            {/* Shared language switcher: setLocale rewrites the path
                prefix preserving the /logs/* suffix (e.g.
                /logs/settings -> /de/logs/settings). */}
            <LanguageSwitcher compact selectStyle={{ width: 'auto', minWidth: '150px' }} />
          </div>

          {!isSettings && (
            <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', flexShrink: 0, position: 'relative' }}>
              <div>
                <h1 style={{ fontSize: '2rem', fontWeight: 'bold' }}>{t('logs.chrome.title')}</h1>
                <p style={{ color: 'var(--text-secondary)' }}>{t('logs.chrome.subtitle')}</p>
              </div>
              <GlobalTimePicker fetchRange={fetchRange} setFetchRange={setFetchRange} />
            </header>
          )}

          {!isSettings && loadError && (
            <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px', flexShrink: 0 }}>
              {loadError}
            </div>
          )}

          <div style={{ flex: 1, minHeight: 0, minWidth: 0, overflow: 'hidden' }}>
            {guildsLoading || !hasGuild ? (
              <NoGuildState showBackLink />
            ) : logsLoading && logs.length === 0 && !isSettings ? (
              <div style={{ padding: '48px 32px', color: 'var(--text-secondary)' }} role="status">
                {t('common.loading')}
              </div>
            ) : (
            <Routes>
              <Route index element={<Navigate to="ses" replace />} />
              <Route path="*" element={<Navigate to="ses" replace />} />
              <Route path="ses" element={<VoiceLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="mesaj" element={<MessageLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="mod" element={<ModLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="sunucu" element={<ServerLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="uyari" element={<WarnLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="ticket" element={<TicketLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="basvuru" element={<AppLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="davet" element={<InviteLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="rol" element={<RoleLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="oda" element={<OdaLogPage logs={logs} viewWindow={viewWindow} setViewWindow={setViewWindow} globalRange={globalRange} selectedTags={selectedTags} onUserClick={setSelectedUserForLook} />} />
              <Route path="settings" element={<Suspense fallback={<div style={{ padding: '48px 32px', color: 'var(--text-secondary)' }} role="status">{t('common.loading')}</div>}><SettingsPage /></Suspense>} />
            </Routes>
            )}
          </div>

          {!isSettings && globalRange && viewWindow && (
            <div style={{ flexShrink: 0, marginTop: '24px' }}>
              <TimelineMinimap globalRange={globalRange} viewWindow={viewWindow} setViewWindow={setViewWindow} />
            </div>
          )}
          
        </motion.div>
      </main>

      {selectedUserForLook && (
        <UserLookPanel 
          user={selectedUserForLook} 
          allLogs={logs} 
          onClose={() => setSelectedUserForLook(null)} 
        />
      )}
    </div>
  );
};

export default LogSystemLayout;
