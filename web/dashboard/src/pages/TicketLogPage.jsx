import { useState } from 'react';
import { Ticket } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'ticket_create', label: 'Ticket Oluşturuldu', color: 'var(--accent-green)' },
  { value: 'ticket_claim', label: 'Sahiplenildi', color: 'var(--accent-orange)' },
  { value: 'ticket_close', label: 'Ticket Kapatıldı', color: 'var(--accent-red)' }
];

const kindOf = (ev) => {
  const t = ev.event_type.toLowerCase();
  if (t.includes('close')) return 'ticket_close';
  if (t.includes('claim')) return 'ticket_claim';
  return 'ticket_create';
};
const actionOf = (ev) => {
  const t = ev.event_type.toLowerCase();
  if (t.includes('close')) return 'Kapatıldı';
  if (t.includes('claim')) return 'Sahiplenildi';
  if (t.includes('msg')) return 'Mesaj';
  return 'Açıldı';
};

const TicketLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['ticket_create', 'ticket_claim', 'ticket_close']);

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('ticket'),
    eventMatcher: (log, type, selected) => selected.includes(type),
    selectedEvents,
    selectedTags
  });

  const hasAnyData = parsed.length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const rowsByKey = {};
  parsed.forEach((ev) => {
    const key = ev.channel_name || ev.username || 'Genel';
    if (!rowsByKey[key]) rowsByKey[key] = { id: key, name: key, description: 'Ticket', segments: [], userId: ev.user_id, avatarUrl: ev.avatar_url, isUserKey: !ev.channel_name && !!ev.username };
    rowsByKey[key].segments.push(pointSegment(ev.ts, kindOf(ev), ev, span));
  });

  return (
    <LogPageLayout
      title="Ticket Logları"
      icon={<Ticket />}
      iconColor="var(--accent)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen günde ticket etkinliği yok."
    >
      <LogGanttChart
        title="Ticket"
        rows={Object.values(rowsByKey).map((row) => ({
          ...row,
          onLabelClick: onUserClick && row.isUserKey && row.userId ? () => onUserClick({ id: row.userId, name: row.name, avatar_url: row.avatarUrl }) : undefined,
        }))}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          return (
            <div className="min-w-[200px]">
              <TooltipHeader>Ticket {actionOf(ev)}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Kullanıcı</span>
                  <span className="font-medium text-chart-tooltip-foreground">{ev.username || ev.user_id || 'Bilinmeyen Kullanıcı'}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Saat</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  {ev.details || 'Ticket olayı gerçekleşti.'}
                </div>
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default TicketLogPage;
