import React, { useState } from 'react';
import { Settings } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import DiscordMention from '../components/DiscordMention';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'create', label: 'Oluşturma', color: 'var(--accent-green)' },
  { value: 'delete', label: 'Silme', color: 'var(--accent-red)' },
  { value: 'update', label: 'Güncelleme', color: 'var(--accent-steel)' }
];

const kindOf = (ev) => {
  const detailStr = String(ev.details || '').toLowerCase();
  if (ev.event_type.includes('create') || ev.event_type.includes('add') || detailStr.includes('oluşturuldu') || detailStr.includes('eklendi')) return 'create';
  if (ev.event_type.includes('delete') || ev.event_type.includes('remove') || detailStr.includes('silindi')) return 'delete';
  return 'update';
};
const actionOf = (ev) => ({ create: 'Oluşturuldu', delete: 'Silindi', update: 'Değiştirildi' }[kindOf(ev)]);

const ServerLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags }) => {
  const [selectedEvents, setSelectedEvents] = useState(['create', 'delete', 'update']);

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
        "Kanal Olayları": [],
        "Emoji/Sticker Olayları": [],
        "Genel Ayarlar": []
      };

      filteredLogs.forEach(log => {
        const type = log.event_type;
        if (type.includes('channel')) {
            categories["Kanal Olayları"].push(log);
        } else if (type.includes('emoji') || type.includes('sticker')) {
            categories["Emoji/Sticker Olayları"].push(log);
        } else {
            categories["Genel Ayarlar"].push(log);
        }
      });
      return categories;
    }
  });

  const hasAnyData = Object.values(parsed).some(arr => arr.length > 0);
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const rows = Object.entries(parsed)
    .filter(([, events]) => events.length > 0)
    .map(([catName, events]) => ({
      id: catName,
      name: catName,
      description: 'Sunucu',
      segments: events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
    }));

  return (
    <LogPageLayout
      title="Sunucu Yapılandırma Logları"
      icon={<Settings />}
      iconColor="#a855f7"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen günde sunucu yapılandırma olayı yok."
    >
      <LogGanttChart
        title="Kategori"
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
                  <span className="text-chart-tooltip-muted">Saat</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  <DiscordMention text={ev.details || 'Ayar değişti.'} />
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
