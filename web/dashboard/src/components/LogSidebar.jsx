import { NavLink } from 'react-router-dom';
import { Users, Shield, MessageSquare, AlertTriangle, Ticket, FileText, UserPlus, Tag, Settings, ArrowLeft, Headphones } from 'lucide-react';
import { motion } from 'framer-motion';
import GlobalTagSelector from './GlobalTagSelector';
import TailMark from './TailMark';
import { useLocale } from '../i18n/LocaleContext.jsx';

const LogSidebar = ({ availableTags, selectedTags, setSelectedTags, isOpen = false, onClose, drawerRef }) => {
  const { t } = useLocale();
  const getNavClass = ({ isActive }) => isActive ? "nav-item active" : "nav-item";

  const logItems = [
    { to: "/logs/ses", icon: <Users size={18} />, label: t('logs.sidebar.nav_voice') },
    { to: "/logs/mesaj", icon: <MessageSquare size={18} />, label: t('logs.sidebar.nav_message') },
    { to: "/logs/mod", icon: <Shield size={18} />, label: t('logs.sidebar.nav_mod') },
    { to: "/logs/sunucu", icon: <Settings size={18} />, label: t('logs.sidebar.nav_server') },
    { to: "/logs/rol", icon: <Tag size={18} />, label: t('logs.sidebar.nav_role') },
    { to: "/logs/oda", icon: <Headphones size={18} />, label: t('logs.sidebar.nav_room') },
    { to: "/logs/uyari", icon: <AlertTriangle size={18} />, label: t('logs.sidebar.nav_warn') },
    { to: "/logs/ticket", icon: <Ticket size={18} />, label: t('logs.sidebar.nav_ticket') },
    { to: "/logs/basvuru", icon: <FileText size={18} />, label: t('logs.sidebar.nav_application') },
    { to: "/logs/davet", icon: <UserPlus size={18} />, label: t('logs.sidebar.nav_invite') },
    { to: "/logs/settings", icon: <Settings size={18} />, label: t('logs.sidebar.nav_settings') },
  ];

  return (
    <aside id="log-sidebar" ref={drawerRef} tabIndex={-1} className={`sidebar${isOpen ? ' sidebar-open' : ''}`}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '4px' }}>
        <TailMark size={36} />
        <div>
          <div className="sidebar-title" style={{ fontSize: '1.3rem' }}>{t('logs.sidebar.title')}</div>
          <div className="brand-sub" style={{ marginTop: '2px' }}>{t('logs.sidebar.subtitle')}</div>
        </div>
      </div>
      
      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', flex: 1, overflowY: 'auto', paddingRight: '4px' }}>
        {logItems.map((item, i) => (
          <motion.div 
            key={item.to}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.05 }}
          >
            <NavLink to={item.to} className={getNavClass} style={{ fontSize: '0.9rem', padding: '10px 14px' }} onClick={() => onClose?.()}>
              {item.icon} {item.label}
            </NavLink>
          </motion.div>
        ))}
        
        <div style={{ marginTop: 'auto', paddingTop: '16px', borderTop: '1px solid var(--panel-border)' }}>
          <motion.div
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            <NavLink to="/" className="nav-item" style={{ background: 'rgba(17,21,8,0.05)', color: 'var(--text-secondary)', textDecoration: 'none' }}>
              <ArrowLeft size={18} /> {t('common.back_to_main_panel')}
            </NavLink>
          </motion.div>
        </div>
      </div>

      <GlobalTagSelector availableTags={availableTags} selectedTags={selectedTags} setSelectedTags={setSelectedTags} />
    </aside>
  );
};

export default LogSidebar;
