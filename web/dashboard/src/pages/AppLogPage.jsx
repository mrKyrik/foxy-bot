import { useState } from 'react';
import { FileText } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { Link } from 'react-router-dom';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const kindOf = (ev) => {
  const t = ev.event_type.toLowerCase();
  if (t.includes('accept') || t.includes('approve')) return 'basvuru_accept';
  if (t.includes('reject') || t.includes('deny')) return 'basvuru_reject';
  return 'basvuru_create';
};

const AppLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags }) => {
  const [selectedEvents, setSelectedEvents] = useState(['basvuru_create', 'basvuru_accept', 'basvuru_reject']);
  const { t } = useLocale();
  const EVENT_OPTIONS = [
    { value: 'basvuru_create', label: t('logs.app.event_create'), color: '#6366f1' },
    { value: 'basvuru_accept', label: t('logs.app.event_accept'), color: 'var(--accent-green)' },
    { value: 'basvuru_reject', label: t('logs.app.event_reject'), color: 'var(--accent-red)' }
  ];

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('app') || type.includes('basvuru'),
    eventMatcher: (log, type, selected) => selected.some(se => type.includes(se.replace('basvuru_', ''))),
    selectedEvents,
    selectedTags,
    reducer: (filteredLogs) => {
      const apps = {};
      filteredLogs.forEach(log => {
        const appId = log.category_name || t('logs.app.general');
        if (!apps[appId]) apps[appId] = [];
        apps[appId].push(log);
      });
      return apps;
    }
  });

  const hasAnyData = Object.keys(parsed).length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const rows = Object.entries(parsed).map(([appId, events]) => ({
    id: appId,
    name: appId,
    description: t('logs.app.chart_title'),
    segments: events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
  }));

  return (
    <LogPageLayout
      title={t('logs.app.title')}
      subtitle={t('logs.app.subtitle')}
      icon={<FileText />}
      iconColor="#6366f1"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.app.subtitle')}{' '}{t('logs.common.empty_dual_cause')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <LogGanttChart
        title={t('logs.app.chart_title')}
        rows={rows}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          return (
            <div className="min-w-[220px]">
              <TooltipHeader>{t('logs.app.tooltip_title')}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.common.time')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.common.user')}</span>
                  <span className="font-medium text-chart-tooltip-foreground">{ev.username || t('logs.common.unknown')}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                  {(ev.details_obj && ev.details_obj.text) ? ev.details_obj.text : (ev.details || t('logs.app.tooltip_fallback'))}
                </div>
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default AppLogPage;
