import { useState, lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

// Layouts
import MainLayout from './layouts/MainLayout';
// Lazy: log layout pulls the Gantt/chart components and every log page;
// keep it (and the cropper-backed upload page and the flows page) out of
// the initial chunk. Loaded only when their route is visited.
const LogSystemLayout = lazy(() => import('./layouts/LogSystemLayout'));

// Pages
import LoginPage from './pages/LoginPage';
import OverviewPage from './pages/OverviewPage';
import CommandManagementPage from './pages/CommandManagementPage';
import FormManagementPage from './pages/FormManagementPage';
import CustomCommandsPage from './pages/CustomCommandsPage';
import StringOverridesPage from './pages/StringOverridesPage';
import AntiNukePage from './pages/AntiNukePage';
import AnalyticsPage from './pages/AnalyticsPage';
import RepRewardsPage from './pages/RepRewardsPage';
import TicketDepthPage from './pages/TicketDepthPage';
import PanelAuthPage from './pages/PanelAuthPage';

import CallbackPage from './pages/CallbackPage';

// Lazy routes: FlowsPage carries the graph editor surface, BannerUpload
// carries cropperjs — neither is needed for the initial/overview load.
const FlowsPage = lazy(() => import('./pages/FlowsPage'));
const BannerUpload = lazy(() => import('./pages/BannerUpload'));

import { GuildProvider } from './GuildContext';
import { useLocale } from './i18n/LocaleContext.jsx';
import './index.css';

// Same loading treatment as NoGuildState/LogSystemLayout (`common.loading`).
const RouteFallback = () => {
  const { t } = useLocale();
  return (
    <div style={{ padding: '48px 32px', color: 'var(--text-secondary)' }} role="status">
      {t('common.loading')}
    </div>
  );
};

const suspended = (element) => (
  <Suspense fallback={<RouteFallback />}>{element}</Suspense>
);

function App() {
  const [authToken, setAuthToken] = useState(localStorage.getItem('kumiho_token'));

  if (!authToken) {
    return (
      <Routes>
        <Route path="/upload/:token" element={suspended(<BannerUpload />)} />
        <Route path="/auth/callback" element={<CallbackPage />} />
        <Route path="*" element={<LoginPage />} />
      </Routes>
    );
  }

  return (
    <GuildProvider>
      <Routes>
        <Route path="/upload/:token" element={suspended(<BannerUpload />)} />
        {/* Genel Yönetim Sayfaları (Main Layout) */}
        <Route path="/" element={<MainLayout setAuthToken={setAuthToken} />}>
          <Route index element={<OverviewPage />} />
          <Route path="commands" element={<CommandManagementPage />} />
          <Route path="forms" element={<FormManagementPage />} />
          <Route path="custom-commands" element={<CustomCommandsPage />} />
          <Route path="strings" element={<StringOverridesPage />} />
          <Route path="anti-nuke" element={<AntiNukePage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="rep" element={<RepRewardsPage />} />
          <Route path="ticket-depth" element={<TicketDepthPage />} />
          <Route path="flows" element={suspended(<FlowsPage />)} />
          <Route path="auth" element={<PanelAuthPage />} />
        </Route>

        {/* Log Sistemi (Log Layout) */}
        <Route path="/logs/*" element={suspended(<LogSystemLayout />)} />

        {/* Fallback Route */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </GuildProvider>
  );
}

export default App;
