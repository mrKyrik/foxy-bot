import { createContext, useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE_URL } from './config';

// eslint-disable-next-line react-refresh/only-export-components -- Fast Refresh ipucu; context/sabitler bilerek ayni dosyada
export const GuildContext = createContext();

export const GuildProvider = ({ children }) => {
  const [guilds, setGuilds] = useState([]);
  const [activeGuildId, setActiveGuildId] = useState(localStorage.getItem('kumiho_active_guild') || null);
  const [guildPermission, setGuildPermission] = useState('read');
  const [channelMap, setChannelMap] = useState({});
  const [roleMap, setRoleMap] = useState({});

  useEffect(() => {
    const fetchGuilds = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/guilds`);
        if (res.data.guilds && res.data.guilds.length > 0) {
          setGuilds(res.data.guilds);
          if (!activeGuildId || !res.data.guilds.find(g => g.id === activeGuildId)) {
            setActiveGuildId(res.data.guilds[0].id);
            localStorage.setItem('kumiho_active_guild', res.data.guilds[0].id);
          }
        }
      } catch (error) {
        console.error("Guilds could not be fetched:", error);
      }
    };
    fetchGuilds();
  }, [activeGuildId]);

  useEffect(() => {
    if (activeGuildId) {
      axios.get(`${API_BASE_URL}/stats/${activeGuildId}`)
        .then(res => {
          setGuildPermission(res.data.guild_permission || 'read');
        })
        .catch(err => {
          console.error("Error fetching permission:", err);
          setGuildPermission('read');
        });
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
    <GuildContext.Provider value={{ guilds, activeGuildId, changeGuild, guildPermission, channelMap, roleMap }}>
      {children}
    </GuildContext.Provider>
  );
};
