import { useState } from 'react';
import { UserPlus } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'invite_create', label: 'Davet Oluşturuldu', color: 'var(--accent-steel)' },
  { value: 'invite_use', label: 'Davet Kullanıldı', color: 'var(--accent-green)' }
];

const InviteLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['invite_create', 'invite_use']);

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('invite') || type.includes('davet'),
    eventMatcher: (log, type, selected) => selected.includes(type),
    selectedEvents,
    selectedTags
  });

  const hasAnyData = parsed.length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const rowsByKey = {};
  parsed.forEach((ev) => {
    const key = ev.channel_name || ev.username || 'Genel';
    if (!rowsByKey[key]) rowsByKey[key] = { id: key, name: key, description: 'Davet', segments: [], userId: ev.user_id, avatarUrl: ev.avatar_url, isUserKey: !ev.channel_name && !!ev.username };
    rowsByKey[key].segments.push(pointSegment(ev.ts, ev.event_type, ev, span));
  });

  return (
    <LogPageLayout
      title="Davet Logları"
      icon={<UserPlus />}
      iconColor="var(--accent-steel)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen günde davet etkinliği yok."
    >
      <LogGanttChart
        title="Kanal"
        rows={Object.values(rowsByKey).map((row) => ({
          ...row,
          onLabelClick: onUserClick && row.isUserKey && row.userId ? () => onUserClick({ id: row.userId, name: row.name, avatar_url: row.avatarUrl }) : undefined,
        }))}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          const isLeave = ev.event_type.includes('leave') || ev.event_type.includes('quit');
          return (
            <div className="min-w-[200px]">
              <TooltipHeader>{isLeave ? 'Ayrıldı' : 'Katıldı'}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Saat</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  {ev.details || 'Davet olayı.'}
                </div>
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default InviteLogPage;
