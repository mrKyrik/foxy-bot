import { useContext } from 'react';
import axios from 'axios';
import { NavLink } from 'react-router-dom';
import { API_BASE_URL } from '../config';
import {
  LayoutDashboard, Terminal, LogOut, Activity, Server, Shield, ShieldAlert,
  FileText, Keyboard, Type, BarChart3, Award, Ticket, Workflow, Settings, Eye,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { GuildContext } from '../GuildContext';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { buildMainNavGroups } from './mainNav.js';
import LanguageSwitcher from './LanguageSwitcher.jsx';
import TailMark from './TailMark';

const NAV_ICONS = {
  overview: <LayoutDashboard size={18} />,
  commands: <Terminal size={18} />,
  forms: <FileText size={18} />,
  customCommands: <Keyboard size={18} />,
  strings: <Type size={18} />,
  flows: <Workflow size={18} />,
  analytics: <BarChart3 size={18} />,
  rep: <Award size={18} />,
  ticketDepth: <Ticket size={18} />,
  antiNuke: <ShieldAlert size={18} />,
  logs: <Activity size={18} />,
  settings: <Settings size={18} />,
  auth: <Shield size={18} />,
};

// Plain-language hints shown under each group header: one short phrase
// saying what the group is for, for users who do not know panel jargon.
const NAV_GROUP_HINTS = {
  main: 'nav.group_main_hint',
  manage: 'nav.group_manage_hint',
  community: 'nav.group_community_hint',
  system: 'nav.group_system_hint',
};

// One-line muted descriptions, only under items whose label is bare
// jargon (keyed by the item's icon id in mainNav.js). Items with a
// self-explanatory label get no description, keeping the sidebar short.
const NAV_ITEM_DESCRIPTIONS = {
  strings: 'nav.desc_strings',
  flows: 'nav.desc_flows',
  analytics: 'nav.desc_analytics',
  rep: 'nav.desc_rep',
  antiNuke: 'nav.desc_anti_nuke',
  logs: 'nav.desc_logs',
  auth: 'nav.desc_auth',
};

const MainSidebar = ({ setAuthToken, isOpen = false, onClose, drawerRef }) => {
  const { guilds, activeGuildId, changeGuild, refreshGuilds, guildPermission, guildPermissionLoading, requestGuildChange } = useContext(GuildContext);
  const { t } = useLocale();
  const getNavClass = ({ isActive }) => isActive ? "nav-item active" : "nav-item";

  const hasGuild = Array.isArray(guilds) && guilds.length > 0;
  const navGroups = buildMainNavGroups({ hasGuild });
  // Pre-compute 1-based display indexes so render callbacks stay pure.
  const navIndexes = new Map();
  navGroups.forEach((group) => group.items.forEach((item) => navIndexes.set(item.to, navIndexes.size + 1)));

  const handleLogout = async () => {
    // Delete the server session + clear the HttpOnly cookie (best effort).
    try {
      await axios.post(`${API_BASE_URL}/auth/logout`, {}, {
        headers: { 'X-Kumiho-Refresh': '1' },
        withCredentials: true,
      });
    } catch {
      // The server session may already be gone; local cleanup still runs.
    } finally {
      localStorage.removeItem('kumiho_token');
      setAuthToken(null);
    }
  };

  return (
    <aside id="main-sidebar" ref={drawerRef} tabIndex={-1} className={`sidebar${isOpen ? ' sidebar-open' : ''}`}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <TailMark size={44} />
        <div>
          <div className="sidebar-title">Kumiho</div>
          <div className="brand-sub" style={{ marginTop: '3px' }}>{t('nav.panel_subtitle')}</div>
        </div>
      </div>

      {/* Panel language switcher: shared component; LocaleProvider#setLocale
          persists the choice and rewrites the path-locale URL prefix. */}
      <LanguageSwitcher />

      {hasGuild && (
        <div>
          <div className="kicker" style={{ marginBottom: '8px' }}>
            <Server size={12} /> {t('nav.selected_server')}
          </div>
          <select
            className="guild-select"
            value={activeGuildId || ''}
            onFocus={() => refreshGuilds?.()}
            onChange={(e) => {
              const requestChange = requestGuildChange || changeGuild;
              // A dirty-page guard may veto the switch; snap the select
              // back to the still-active guild so it never shows a guild
              // the panel did not actually switch to.
              if (requestChange(e.target.value) === false) e.target.value = activeGuildId || '';
            }}
            aria-label={t('nav.selected_server')}
          >
            {guilds.map(g => (
              <option key={g.id} value={g.id}>
                {g.name}
              </option>
            ))}
          </select>
          {/* Global read-only chrome indicator: permission defaults to
              'read' while loading (GuildContext), so the chip waits for
              the permission fetch to settle instead of flashing for
              write/owner users on every guild switch. */}
          {!guildPermissionLoading && guildPermission === 'read' && (
            <span
              data-testid="read-only-chip"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                marginTop: '8px',
                padding: '4px 10px',
                border: '1px solid var(--panel-border)',
                borderRadius: '999px',
                fontSize: '0.72rem',
                fontWeight: 700,
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
                color: 'var(--text-secondary)',
              }}
            >
              <Eye size={12} aria-hidden="true" /> {t('nav.read_only')}
            </span>
          )}
        </div>
      )}

      <nav aria-label={t('nav.main_menu')} style={{ display: 'flex', flexDirection: 'column', gap: '4px', flex: 1, overflowY: 'auto' }}>
        {navGroups.map((group) => (
          <div key={group.key} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <div style={{ margin: '10px 0 4px' }}>
              <div className="kicker">{t(group.labelKey)}</div>
              {NAV_GROUP_HINTS[group.key] && (
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '3px', lineHeight: 1.4 }}>
                  {t(NAV_GROUP_HINTS[group.key])}
                </div>
              )}
            </div>
            {group.items.map((item) => {
              const index = navIndexes.get(item.to) || 0;
              return (
                <motion.div
                  key={item.to}
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.03, duration: 0.25 }}
                >
                  <NavLink
                    to={item.to}
                    className={getNavClass}
                    // Active is more than the lime fill in index.css:
                    // an inset left bar + heavier weight is a shape cue
                    // that reads at a glance without relying on colour.
                    style={({ isActive }) => (isActive ? { boxShadow: 'inset 3px 0 0 var(--accent)', fontWeight: 800 } : undefined)}
                    end={item.to === "/"}
                    onClick={() => onClose?.()}
                  >
                    {NAV_ICONS[item.icon]}
                    <span style={{ display: 'flex', flexDirection: 'column', gap: '1px', minWidth: 0 }}>
                      <span>{t(item.labelKey)}</span>
                      {NAV_ITEM_DESCRIPTIONS[item.icon] && (
                        <span style={{ fontSize: '0.72rem', fontWeight: 400, lineHeight: 1.35, opacity: 0.78 }}>
                          {t(NAV_ITEM_DESCRIPTIONS[item.icon])}
                        </span>
                      )}
                    </span>
                    <span className="nav-index">{String(index).padStart(2, '0')}</span>
                  </NavLink>
                </motion.div>
              );
            })}
          </div>
        ))}

        <div style={{ marginTop: 'auto', paddingTop: '18px', borderTop: '1px solid var(--panel-border)' }}>
          <button
            onClick={handleLogout}
            className="nav-item"
            style={{
              width: '100%',
              background: 'transparent',
              border: '1px solid transparent',
              cursor: 'pointer',
              textAlign: 'left',
              color: 'var(--text-secondary)',
              fontFamily: 'inherit'
            }}
          >
            <LogOut size={18} /> {t('nav.logout')}
          </button>
          <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', padding: '10px 14px 0', lineHeight: 1.5 }}>
            {t('common.tagline_title')}<br />{t('common.tagline_subtitle')}
          </p>
        </div>
      </nav>
    </aside>
  );
};

export default MainSidebar;
