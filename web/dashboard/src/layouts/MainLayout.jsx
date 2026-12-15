import { useContext } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import MainSidebar from '../components/MainSidebar';
import NoGuildState from '../components/NoGuildState';
import { GuildContext } from '../GuildContext';

const MainLayout = ({ setAuthToken }) => {
  const location = useLocation();
  const { guilds, guildsLoading } = useContext(GuildContext);
  const hasGuild = Array.isArray(guilds) && guilds.length > 0;

  return (
    <div className="dashboard-layout">
      <MainSidebar setAuthToken={setAuthToken} />
      <main className="main-content" style={{ display: 'flex', flexDirection: 'column' }}>
        <AnimatePresence mode="wait">
          <motion.div 
            key={location.pathname}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}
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
