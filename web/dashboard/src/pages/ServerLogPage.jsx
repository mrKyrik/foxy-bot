import { useState } from 'react';
import { Settings } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import { Link } from 'react-router-dom';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import DiscordMention from '../components/DiscordMention';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import { useLocale } from '../i18n/LocaleContext.jsx';

const kindOf = (ev) => {
  const detailStr = String(ev.details || '').toLowerCase();
  if (ev.event_type.includes('create') || ev.event_type.includes('add') || detailStr.includes('oluşturuldu') || detailStr.includes('eklendi')) return 'create';
  if (ev.event_type.includes('delete') || ev.event_type.includes('remove') || detailStr.includes('silindi')) return 'delete';
  return 'update';
};

const ServerLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags }) => {
  const { t } = useLocale();
  const [selectedEvents, setSelectedEvents] = useState(['create', 'delete', 'update']);

  const EVENT_OPTIONS = [
    { value: 'create', label: t('logs.serverLog.event_create'), color: 'var(--accent-green)' },
    { value: 'delete', label: t('logs.serverLog.event_delete'), color: 'var(--accent-red)' },
    { value: 'update', label: t('logs.serverLog.event_update'), color: 'var(--accent-steel)' }
  ];
  const actionOf = (ev) => ({ create: t('logs.serverLog.tooltip_created'), delete: t('logs.serverLog.tooltip_deleted'), update: t('logs.serverLog.tooltip_changed') }[kindOf(ev)]);

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.startsWith('srv_') || type.includes('channel') || type.includes('emoji'),
    eventMatcher: (log, type, selected) => {
        const detailStr = String(log.details || "").toLowerCase();
        const isCreate = type.includes('create') || type.includes('add') || detailStr.includes('oluşturuldu') || detailStr.includes('eklendi');
        const isDelete = type.includes('delete') || type.includes('remove') || detailStr.includes('silindi');
        const isUpdate = type.includes('update') || type.includes('edit') || detailStr.includes('güncellendi') || type === 'srv_perm';

        return selected.some(se => {
            if (se === 'create') return isCreate;
            if (se === 'delete') return isDelete;
            if (se === 'update') return isUpdate;
            return false;
        });
    },
    selectedEvents,
    selectedTags,
    reducer: (filteredLogs) => {
      const categories = {
        channel: [],
        emoji: [],
        general: []
      };

      filteredLogs.forEach(log => {
        const type = log.event_type;
        if (type.includes('channel')) {
            categories.channel.push(log);
        } else if (type.includes('emoji') || type.includes('sticker')) {
            categories.emoji.push(log);
        } else {
            categories.general.push(log);
        }
      });
      return categories;
    }
  });

  const hasAnyData = Object.values(parsed).some(arr => arr.length > 0);
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const CATEGORY_LABELS = {
    channel: t('logs.serverLog.category_channel'),
    emoji: t('logs.serverLog.category_emoji'),
    general: t('logs.serverLog.category_general'),
  };
  const rows = Object.entries(parsed)
    .filter(([, events]) => events.length > 0)
    .map(([catName, events]) => ({
      id: catName,
      name: CATEGORY_LABELS[catName],
      description: t('logs.serverLog.description_server'),
      segments: events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
    }));

  return (
    <LogPageLayout
      title={t('logs.serverLog.title')}
      subtitle={t('logs.serverLog.subtitle')}
      icon={<Settings />}
      iconColor="#a855f7"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.serverLog.empty')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <LogGanttChart
        title={t('logs.serverLog.chart_category')}
        rows={rows}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          return (
            <div className="min-w-[220px]">
              <TooltipHeader>{actionOf(ev)}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.serverLog.tooltip_time')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  <DiscordMention text={ev.details || t('logs.serverLog.tooltip_no_detail')} />
                </div>
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default ServerLogPage;
