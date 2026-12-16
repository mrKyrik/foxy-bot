import { useState } from 'react';
import { Ticket } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import { Link } from 'react-router-dom';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import { useLocale } from '../i18n/LocaleContext.jsx';

const kindOf = (ev) => {
  const t = ev.event_type.toLowerCase();
  if (t.includes('close')) return 'ticket_close';
  if (t.includes('claim')) return 'ticket_claim';
  return 'ticket_create';
};
const TicketLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const { t } = useLocale();
  const [selectedEvents, setSelectedEvents] = useState(['ticket_create', 'ticket_claim', 'ticket_close']);

  const EVENT_OPTIONS = [
    { value: 'ticket_create', label: t('logs.ticketLog.event_created'), color: 'var(--accent-green)' },
    { value: 'ticket_claim', label: t('logs.ticketLog.event_claimed'), color: 'var(--accent-orange)' },
    { value: 'ticket_close', label: t('logs.ticketLog.event_closed'), color: 'var(--accent-red)' }
  ];
  const actionOf = (ev) => {
    const type = ev.event_type.toLowerCase();
    if (type.includes('close')) return t('logs.ticketLog.action_closed');
    if (type.includes('claim')) return t('logs.ticketLog.action_claimed');
    if (type.includes('msg')) return t('logs.ticketLog.action_message');
    return t('logs.ticketLog.action_opened');
  };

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
    const key = ev.channel_name || ev.username || t('logs.ticketLog.fallback_general');
    if (!rowsByKey[key]) rowsByKey[key] = { id: key, name: key, description: 'Ticket', segments: [], userId: ev.user_id, avatarUrl: ev.avatar_url, isUserKey: !ev.channel_name && !!ev.username };
    rowsByKey[key].segments.push(pointSegment(ev.ts, kindOf(ev), ev, span));
  });

  return (
    <LogPageLayout
      title={t('logs.ticketLog.title')}
      subtitle={t('logs.ticketLog.subtitle')}
      icon={<Ticket />}
      iconColor="var(--accent)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.ticketLog.empty')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <LogGanttChart
        title={t('logs.ticketLog.chart_ticket')}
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
              <TooltipHeader>{t('logs.ticketLog.tooltip_title', { action: actionOf(ev) })}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.ticketLog.tooltip_user')}</span>
                  <span className="font-medium text-chart-tooltip-foreground">{ev.username || ev.user_id || t('logs.ticketLog.unknown_user')}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.ticketLog.tooltip_time')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  {ev.details || t('logs.ticketLog.tooltip_no_detail')}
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
