import { useContext, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Menu, X } from 'lucide-react';
import MainSidebar from '../components/MainSidebar';
import NoGuildState from '../components/NoGuildState';
import { GuildContext } from '../GuildContext';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useModalDialog } from '../hooks/useModalDialog';
import { useMobileDrawer } from '../hooks/useMobileDrawer';

const MainLayout = ({ setAuthToken }) => {
  const location = useLocation();
  const { guilds, guildsLoading } = useContext(GuildContext);
  const { t } = useLocale();
  const hasGuild = Array.isArray(guilds) && guilds.length > 0;
  // Off-canvas drawer state; only rendered visible <=860px (index.css),
  // harmless on desktop where the sidebar is always in flow.
  const [navOpen, setNavOpen] = useState(false);
  const closeNav = () => setNavOpen(false);
  // Mobile drawer a11y (useModalDialog pattern): on open, focus moves to the
  // first focusable inside the drawer, Tab is trapped while open, Escape
  // closes, and focus returns to the hamburger toggle on close (the hook
  // restores the pre-open element, i.e. the toggle that was activated).
  const drawerRef = useModalDialog(navOpen, closeNav);
  // Crossing >860px (resize/rotation) closes the drawer, releasing the
  // focus trap, and locks background scroll while open (P25 F7).
  useMobileDrawer(navOpen, closeNav);

  return (
    <div className="dashboard-layout">
      <a className="skip-link visually-hidden" href="#main-content">{t('common.skip_to_content')}</a>
      <MainSidebar setAuthToken={setAuthToken} isOpen={navOpen} onClose={closeNav} drawerRef={drawerRef} />
      {navOpen && <div className="sidebar-backdrop" onClick={closeNav} aria-hidden="true" />}
      <main id="main-content" tabIndex={-1} className="main-content" style={{ display: 'flex', flexDirection: 'column' }}>
        <div className="mobile-topbar">
          <button
            type="button"
            className="mobile-nav-toggle"
            aria-label={t('nav.main_menu')}
            aria-expanded={navOpen}
            aria-controls="main-sidebar"
            onClick={() => setNavOpen((v) => !v)}
          >
            {navOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
          <span className="mobile-topbar-title">Kumiho</span>
        </div>
        <AnimatePresence mode="wait">
          <motion.div 
            key={location.pathname}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            style={{ flex: 1, minWidth: 0, overflow: 'visible', display: 'flex', flexDirection: 'column' }}
          >
            {/* While the guild list loads (or when the user manages no
                guild) show an explicit state instead of a blank panel. */}
            {guildsLoading || !hasGuild ? <NoGuildState /> : <Outlet />}
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  );
};

export default MainLayout;
