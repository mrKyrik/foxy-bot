import { createContext, useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { API_BASE_URL } from './config';
import { getRequestError } from './utils/apiError';

// eslint-disable-next-line react-refresh/only-export-components -- Fast Refresh ipucu; context/sabitler bilerek ayni dosyada
export const GuildContext = createContext();

export const GuildProvider = ({ children }) => {
  const [guilds, setGuilds] = useState([]);
  const [activeGuildId, setActiveGuildId] = useState(localStorage.getItem('kumiho_active_guild') || null);
  const [guildPermission, setGuildPermission] = useState('read');
  // True until the first guild-list fetch settles, so layouts can show a
  // loading state instead of flashing the zero-guild empty state.
  const [guildsLoading, setGuildsLoading] = useState(true);
  // True until the first permission fetch for the active guild settles.
  const [guildPermissionLoading, setGuildPermissionLoading] = useState(true);
  const [channelMap, setChannelMap] = useState({});
  const [roleMap, setRoleMap] = useState({});
  const [loadError, setLoadError] = useState(null);
  // Hangi fetch'in hatayi koydugunu izle: bir fetch'in basarisi digerinin
  // hatasini silmesin (tek loadError state; yaris durumunda son hata kalir).
  const loadErrorSourceRef = useRef(null);
  const showLoadError = (source, message) => {
    loadErrorSourceRef.current = source;
    setLoadError(message);
  };
  const clearLoadError = (source) => {
    if (loadErrorSourceRef.current === source) {
      loadErrorSourceRef.current = null;
      setLoadError(null);
    }
  };

  useEffect(() => {
    const fetchGuilds = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/guilds`);
        clearLoadError('guilds');
        if (res.data.guilds && res.data.guilds.length > 0) {
          setGuilds(res.data.guilds);
          if (!activeGuildId || !res.data.guilds.find(g => g.id === activeGuildId)) {
            setActiveGuildId(res.data.guilds[0].id);
            localStorage.setItem('kumiho_active_guild', res.data.guilds[0].id);
          }
        }
      } catch (error) {
        console.error("Guilds could not be fetched:", error);
        showLoadError('guilds', getRequestError(error, 'Sunucu listesi yüklenemedi. Lütfen tekrar deneyin.'));
      } finally {
        setGuildsLoading(false);
      }
    };
    fetchGuilds();
  }, [activeGuildId]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- permission fetch lifecycle; reload marker is deliberate
      setGuildPermissionLoading(true);
      axios.get(`${API_BASE_URL}/stats/${activeGuildId}`)
        .then(res => {
          setGuildPermission(res.data.guild_permission || 'read');
          clearLoadError('permission');
        })
        .catch(err => {
          console.error("Error fetching permission:", err);
          setGuildPermission('read');
          showLoadError('permission', getRequestError(err, 'Yetki bilgisi yüklenemedi. Lütfen tekrar deneyin.'));
        })
        .finally(() => setGuildPermissionLoading(false));
    } else {
      setGuildPermissionLoading(false);
    }
  }, [activeGuildId]);

  // İsim çözümleme haritaları (mention'lar ve silinmiş varlık fallback'leri için)
  useEffect(() => {
    if (!activeGuildId) return;
    let cancelled = false;
    (async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/channels/${activeGuildId}`);
        if (!cancelled && Array.isArray(res.data?.channels)) {
          const m = {};
          res.data.channels.forEach(c => {
            const id = c.channel_id || c.id;
            const name = c.channel_name || c.name;
            if (id && name) m[String(id)] = name;
          });
          setChannelMap(m);
        }
      } catch { /* kanal adi opsiyonel, sessiz gec */ }
      try {
        const res = await axios.get(`${API_BASE_URL}/roles/${activeGuildId}`);
        if (!cancelled && Array.isArray(res.data?.roles)) {
          const m = {};
          res.data.roles.forEach(r => {
            const id = r.role_id || r.id;
            const name = r.role_name || r.name;
            if (id && name) m[String(id)] = name;
          });
          setRoleMap(m);
        }
      } catch { /* kanal adi opsiyonel, sessiz gec */ }
    })();
    return () => { cancelled = true; };
  }, [activeGuildId]);

  const changeGuild = (id) => {
    setActiveGuildId(id);
    localStorage.setItem('kumiho_active_guild', id);
  };

  return (
    <GuildContext.Provider value={{ guilds, activeGuildId, changeGuild, guildPermission, guildsLoading, guildPermissionLoading, channelMap, roleMap, loadError, error: loadError }}>
      {loadError && (
        <div role="alert" style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', margin: '12px 24px 0', flexShrink: 0 }}>
          {loadError}
        </div>
      )}
      {children}
    </GuildContext.Provider>
  );
};
