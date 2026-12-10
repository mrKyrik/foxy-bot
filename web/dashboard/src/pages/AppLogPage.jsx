import React, { useState } from 'react';
import { FileText } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'basvuru_create', label: 'Başvuru Yapıldı', color: '#6366f1' },
  { value: 'basvuru_accept', label: 'Onaylandı', color: 'var(--accent-green)' },
  { value: 'basvuru_reject', label: 'Reddedildi', color: 'var(--accent-red)' }
];

const kindOf = (ev) => {
  const t = ev.event_type.toLowerCase();
  if (t.includes('accept') || t.includes('approve')) return 'basvuru_accept';
  if (t.includes('reject') || t.includes('deny')) return 'basvuru_reject';
  return 'basvuru_create';
};

const AppLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags }) => {
  const [selectedEvents, setSelectedEvents] = useState(['basvuru_create', 'basvuru_accept', 'basvuru_reject']);

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('app') || type.includes('basvuru'),
    eventMatcher: (log, type, selected) => selected.some(se => type.includes(se.replace('basvuru_', ''))),
    selectedEvents,
    selectedTags,
    reducer: (filteredLogs) => {
      const apps = {};
      filteredLogs.forEach(log => {
        const appId = log.category_name || "Genel Başvuru";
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
    description: 'Başvuru',
    segments: events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
  }));

  return (
    <LogPageLayout
      title="Başvuru Logları"
      icon={<FileText />}
      iconColor="#6366f1"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen günde başvuru etkinliği yok."
    >
      <LogGanttChart
        title="Başvuru"
        rows={rows}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          return (
            <div className="min-w-[220px]">
              <TooltipHeader>Başvuru İşlemi</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Saat</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Kullanıcı</span>
                  <span className="font-medium text-chart-tooltip-foreground">{ev.username || 'Bilinmiyor'}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                  {(ev.details_obj && ev.details_obj.text) ? ev.details_obj.text : (ev.details || 'Başvuru olayı.')}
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
