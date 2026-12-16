import { useState, lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

// Layouts
import MainLayout from './layouts/MainLayout';
// Lazy: log layout pulls the Gantt/chart components and every log page;
// keep it (and the cropper-backed upload page and the flows page) out of
// the initial chunk. Loaded only when their route is visited.
const LogSystemLayout = lazy(() => import('./layouts/LogSystemLayout'));

// Pages: Login (unauthenticated landing) and Overview (authenticated
// index route) stay eager — they are the first paint on their routes.
// Every secondary page is route-lazy: it loads only when its route is
// visited, instead of inflating the initial chunk for all users.
import LoginPage from './pages/LoginPage';
import OverviewPage from './pages/OverviewPage';
const CommandManagementPage = lazy(() => import('./pages/CommandManagementPage'));
const FormManagementPage = lazy(() => import('./pages/FormManagementPage'));
const CustomCommandsPage = lazy(() => import('./pages/CustomCommandsPage'));
const StringOverridesPage = lazy(() => import('./pages/StringOverridesPage'));
const AntiNukePage = lazy(() => import('./pages/AntiNukePage'));
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'));
const RepRewardsPage = lazy(() => import('./pages/RepRewardsPage'));
const TicketDepthPage = lazy(() => import('./pages/TicketDepthPage'));
const PanelAuthPage = lazy(() => import('./pages/PanelAuthPage'));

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
          <Route path="commands" element={suspended(<CommandManagementPage />)} />
          <Route path="forms" element={suspended(<FormManagementPage />)} />
          <Route path="custom-commands" element={suspended(<CustomCommandsPage />)} />
          <Route path="strings" element={suspended(<StringOverridesPage />)} />
          <Route path="anti-nuke" element={suspended(<AntiNukePage />)} />
          <Route path="analytics" element={suspended(<AnalyticsPage />)} />
          <Route path="rep" element={suspended(<RepRewardsPage />)} />
          <Route path="ticket-depth" element={suspended(<TicketDepthPage />)} />
          <Route path="flows" element={suspended(<FlowsPage />)} />
          {/* Panel-access permissions (not login auth): primary route is
              /panel-access; /auth stays as a working alias so existing
              links/bookmarks keep working (flow13-panelperm C5). */}
          <Route path="auth" element={suspended(<PanelAuthPage />)} />
          <Route path="panel-access" element={suspended(<PanelAuthPage />)} />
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
