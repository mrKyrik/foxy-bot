import { useState, useEffect, useRef, useContext } from 'react';
import axios from 'axios';
import { Routes, Route, useLocation, Navigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import LogSidebar from '../components/LogSidebar';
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
import SettingsPage from '../pages/SettingsPage';

import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

const LogSystemLayout = () => {
  const { t } = useLocale();
  const { activeGuildId } = useContext(GuildContext);
  const location = useLocation();
  const isSettings = location.pathname.includes('/settings');
  const [logs, setLogs] = useState([]);
  const [loadError, setLoadError] = useState('');
  
  // User Look Panel State
  const [selectedUserForLook, setSelectedUserForLook] = useState(null);
  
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
    }
  };

  useEffect(() => {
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
      <LogSidebar availableTags={availableTags} selectedTags={selectedTags} setSelectedTags={setSelectedTags} />
      
      <main className="main-content" style={{ display: 'flex', flexDirection: 'column' }}>
        <motion.div 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          style={{ flex: 1, minHeight: 0, minWidth: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}
        >
          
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
              <Route path="settings" element={<SettingsPage />} />
            </Routes>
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
