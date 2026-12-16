import { createContext, useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import { API_BASE_URL, refreshAccessTokenAndGuilds } from './config';
import { getRequestError } from './utils/apiError';
import { t } from './i18n/i18n.js';

// eslint-disable-next-line react-refresh/only-export-components -- Fast Refresh ipucu; context/sabitler bilerek ayni dosyada
export const GuildContext = createContext();

// Per-call bound for every GuildContext fetch (matches the axios global
// default in config.js): a hung backend/DB must settle the loading flags
// via the existing catch/finally paths instead of pinning the UI forever
// ("Checking your permission..." never clearing on Settings).
const GUILD_FETCH_TIMEOUT_MS = 10000;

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

  // Veto hook for the active page (SettingsPage registers its dirty-draft
  // guard here): changeGuild consults it before switching and aborts when
  // it returns false, so a cancelled guild switch leaves the guild (and
  // localStorage) untouched. The returned unregister only clears the guard
  // it registered, so a stale cleanup cannot drop a newer guard.
  const guildChangeGuardRef = useRef(null);
  const registerGuildChangeGuard = useCallback((guard) => {
    guildChangeGuardRef.current = guard || null;
    return () => {
      if (guildChangeGuardRef.current === guard) guildChangeGuardRef.current = null;
    };
  }, []);

  // Refetch the guild list. Plain mode re-reads GET /guilds (the JWT
  // snapshot; cheap, used when the picker opens). Full mode first calls
  // POST /auth/refresh, which re-derives allowed guilds live from
  // Discord — needed after inviting the bot to a new server, because
  // the login-time JWT snapshot predates that server. Exposed via
  // context so the picker and the zero-guild state can trigger it.
  const refreshGuilds = useCallback(async ({ full = false } = {}) => {
    // Only the full (zero-guild) check flips the loading flag; the
    // plain picker-open refetch must not flash the empty state over a
    // working panel on every guild switch.
    if (full) setGuildsLoading(true);
    try {
      const fresh = full
        ? await refreshAccessTokenAndGuilds()
        : (await axios.get(`${API_BASE_URL}/guilds`, { timeout: GUILD_FETCH_TIMEOUT_MS })).data?.guilds || [];
      clearLoadError('guilds');
      setGuilds(fresh);
      if (fresh.length > 0 && (!activeGuildId || !fresh.find(g => g.id === activeGuildId))) {
        setActiveGuildId(fresh[0].id);
        localStorage.setItem('kumiho_active_guild', fresh[0].id);
      }
      return fresh;
    } catch (error) {
      console.error("Guilds could not be fetched:", error);
      showLoadError('guilds', getRequestError(error, t('common.guilds_load_error')));
      return null;
    } finally {
      // Settles the initial true on first mount too; plain refetches
      // never raised it, so this is a no-op for them.
      setGuildsLoading(false);
    }
  }, [activeGuildId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- guild fetch lifecycle; reload marker is deliberate
    refreshGuilds();
  }, [refreshGuilds]);

  useEffect(() => {
    if (!activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- permission fetch lifecycle; reload marker is deliberate
      setGuildPermission('read');
      setGuildPermissionLoading(false);
      return;
    }
    // Back to a fail-safe read while the new guild's permission loads:
    // the previous guild's write access must not apply to this guild.
    setGuildPermission('read');
    setGuildPermissionLoading(true);
    let cancelled = false;
    axios.get(`${API_BASE_URL}/stats/${activeGuildId}`, { timeout: GUILD_FETCH_TIMEOUT_MS })
      .then(res => {
        if (cancelled) return;
        setGuildPermission(res.data.guild_permission || 'read');
        clearLoadError('permission');
      })
      .catch(err => {
        if (cancelled) return;
        console.error("Error fetching permission:", err);
        setGuildPermission('read');
        showLoadError('permission', getRequestError(err, t('common.permission_load_error')));
      })
      .finally(() => {
        if (!cancelled) setGuildPermissionLoading(false);
      });
    return () => { cancelled = true; };
  }, [activeGuildId]);

  // İsim çözümleme haritaları (mention'lar ve silinmiş varlık fallback'leri için)
  useEffect(() => {
    if (!activeGuildId) return;
    let cancelled = false;
    (async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/channels/${activeGuildId}`, { timeout: GUILD_FETCH_TIMEOUT_MS });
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
        const res = await axios.get(`${API_BASE_URL}/roles/${activeGuildId}`, { timeout: GUILD_FETCH_TIMEOUT_MS });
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
    // A registered page guard (dirty-settings confirm) may veto the
    // switch: cancelled switches must not touch permission state, the
    // active guild, or localStorage.
    if (id && activeGuildId && id !== activeGuildId && guildChangeGuardRef.current) {
      let allowed;
      try { allowed = guildChangeGuardRef.current(id); } catch { allowed = false; }
      if (allowed === false) return false;
    }
    // Reset before the new fetch settles so the previous guild's
    // permission never renders against the new guild (read-only flash).
    setGuildPermission('read');
    setGuildPermissionLoading(true);
    setActiveGuildId(id);
    localStorage.setItem('kumiho_active_guild', id);
    return true;
  };

  // Guarded switch entry point for guild switchers: returns false when a
  // page guard vetoed the change (callers snap their <select> back).
  const requestGuildChange = (id) => {
    if (!id || id === activeGuildId) return true;
    return changeGuild(id);
  };

  return (
    <GuildContext.Provider value={{ guilds, activeGuildId, changeGuild, requestGuildChange, registerGuildChangeGuard, refreshGuilds, guildPermission, guildsLoading, guildPermissionLoading, channelMap, roleMap, loadError, error: loadError }}>
      {loadError && (
        <div role="alert" style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', margin: '12px 24px 0', flexShrink: 0 }}>
          {loadError}
        </div>
      )}
      {children}
    </GuildContext.Provider>
  );
};
