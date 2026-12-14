import { useContext } from 'react';
import axios from 'axios';
import { NavLink } from 'react-router-dom';
import { API_BASE_URL } from '../config';
import { LayoutDashboard, Terminal, LogOut, Activity, Server, Shield, ShieldAlert, FileText, Keyboard, Type, BarChart3, Award, Ticket, Workflow } from 'lucide-react';
import { motion } from 'framer-motion';
import { GuildContext } from '../GuildContext';
import TailMark from './TailMark';

const MainSidebar = ({ setAuthToken }) => {
  const { guilds, activeGuildId, changeGuild, guildPermission } = useContext(GuildContext);
  const getNavClass = ({ isActive }) => isActive ? "nav-item active" : "nav-item";

  const navItems = [
    { to: "/", icon: <LayoutDashboard size={18} />, label: "Genel Bakış" },
    { to: "/commands", icon: <Terminal size={18} />, label: "Komut Yönetimi" },
    { to: "/forms", icon: <FileText size={18} />, label: "Form Yönetimi" },
    { to: "/custom-commands", icon: <Keyboard size={18} />, label: "Özel Komutlar" },
    { to: "/strings", icon: <Type size={18} />, label: "Özel Metinler" },
    { to: "/anti-nuke", icon: <ShieldAlert size={18} />, label: "Anti-Nuke" },
    { to: "/analytics", icon: <BarChart3 size={18} />, label: "Topluluk Analitiği" },
    { to: "/rep", icon: <Award size={18} />, label: "İtibar Ödülleri" },
    { to: "/ticket-depth", icon: <Ticket size={18} />, label: "Destek ve Öneriler" },
    { to: "/flows", icon: <Workflow size={18} />, label: "Akışlar" },
    { to: "/logs/ses", icon: <Activity size={18} />, label: "Log Sistemi" },
  ];

  if (guildPermission === 'owner') {
    navItems.splice(2, 0, { to: "/auth", icon: <Shield size={18} />, label: "Yetkilendirme" });
  }

  const handleLogout = async () => {
    // Sunucudaki oturumu sil + HttpOnly cookie'yi temizle (best-effort).
    try {
      await axios.post(`${API_BASE_URL}/auth/logout`, {}, {
        headers: { 'X-Kumiho-Refresh': '1' },
        withCredentials: true,
      });
    } catch {
      // Sunucu oturumu zaten dusmus olabilir; yerel temizlik yine yapilir.
    } finally {
      localStorage.removeItem('kumiho_token');
      setAuthToken(null);
    }
  };

  return (
    <aside className="sidebar">
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <TailMark size={44} />
        <div>
          <div className="sidebar-title">Kumiho</div>
          <div className="brand-sub" style={{ marginTop: '3px' }}>Yönetim Paneli</div>
        </div>
      </div>

      {guilds && guilds.length > 0 && (
        <div>
          <div className="kicker" style={{ marginBottom: '8px' }}>
            <Server size={12} /> Seçili Sunucu
          </div>
          <select
            className="guild-select"
            value={activeGuildId || ''}
            onChange={(e) => changeGuild(e.target.value)}
            aria-label="Seçili sunucu"
          >
            {guilds.map(g => (
              <option key={g.id} value={g.id}>
                {g.name}
              </option>
            ))}
          </select>
        </div>
      )}

      <nav aria-label="Ana menü" style={{ display: 'flex', flexDirection: 'column', gap: '4px', flex: 1, overflowY: 'auto' }}>
        {navItems.map((item, i) => (
          <motion.div
            key={item.to}
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.05, duration: 0.25 }}
          >
            <NavLink
              to={item.to}
              className={getNavClass}
              end={item.to === "/"}
            >
              {item.icon}
              <span>{item.label}</span>
              <span className="nav-index">{String(i + 1).padStart(2, '0')}</span>
            </NavLink>
          </motion.div>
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
            <LogOut size={18} /> Çıkış Yap
          </button>
          <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', padding: '10px 14px 0', lineHeight: 1.5 }}>
            Kumiho · gece defteri<br />sunucu sakin, tilki uyanık.
          </p>
        </div>
      </nav>
    </aside>
  );
};

export default MainSidebar;
