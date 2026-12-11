import { useState } from 'react';
import { Shield } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'mod_ban', label: 'Ban İşlemleri', color: 'var(--accent-red)' },
  { value: 'mod_kick', label: 'Kick İşlemleri', color: '#f97316' },
  { value: 'mod_softban', label: 'Softban İşlemleri', color: 'var(--accent-orange)' },
  { value: 'mod_timeout', label: 'Zamanaşımı', color: 'var(--accent-yellow)' },
  { value: 'mod_role', label: 'Rol İşlemi', color: 'var(--accent-green)' },
  { value: 'mod_slowmode', label: 'Yavaş Mod', color: 'var(--accent-steel)' },
];

const kindOf = (ev) => {
  const t = ev.event_type.toLowerCase();
  if (t.includes('softban')) return 'mod_softban';
  if (t.includes('ban')) return 'mod_ban';
  if (t.includes('kick')) return 'mod_kick';
  if (t.includes('timeout')) return 'mod_timeout';
  if (t.includes('slowmode')) return 'mod_slowmode';
  if (t.includes('role') || t.includes('rol')) return 'mod_role';
  return 'mod_slowmode';
};

const ModLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['mod_ban', 'mod_kick', 'mod_softban', 'mod_timeout', 'mod_role', 'mod_slowmode']);

  const { parsed } = useLogFilter(logs, {
    // Hem 'mod_' prefix'li (db_event_logs) hem admin kaynaklı (admin_events) logları al
    typeFilter: (log, type) => {
      const ltype = type.toLowerCase();
      return ltype.startsWith('mod_') || log.source === 'admin';
    },
    eventMatcher: (log, type, selected) => {
      const ltype = type.toLowerCase();
      return selected.some(se => {
        const lse = se.toLowerCase();
        // 'mod_ban' filtresi: mod_ban, ban, BAN hepsini eşleştir
        const keyword = lse.replace('mod_', '');
        return ltype.includes(keyword);
      });
    },
    selectedTags,
    reducer: (filteredLogs) => {
      const mods = {};
      filteredLogs.forEach(log => {
        const modId = log.user_id || "Bilinmeyen Yetkili";
        const modName = log.username || modId;

        if (!mods[modId]) mods[modId] = { id: modId, name: modName, avatar_url: log.avatar_url, events: [] };
        mods[modId].events.push(log);
      });
      return mods;
    }
  });

  const hasAnyData = Object.keys(parsed).length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const rows = Object.values(parsed).map((mod) => ({
    id: mod.id,
    name: mod.name,
    description: 'Yetkili',
    avatarUrl: mod.avatar_url,
    onLabelClick: onUserClick ? () => onUserClick({ id: mod.id, name: mod.name, avatar_url: mod.avatar_url }) : undefined,
    segments: mod.events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
  }));

  return (
    <LogPageLayout
      title="Moderatör İşlemleri"
      icon={<Shield />}
      iconColor="var(--accent-red)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen günde yetkili işlemi yok."
    >
      <LogGanttChart
        title="Yetkili"
        rows={rows}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          const t = ev.event_type.toLowerCase();
          const action = t.includes('kick') ? 'Uzaklaştırma' : (t.includes('role') || t.includes('rol')) ? 'Rol İşlemi' : t.includes('ban') || t.includes('timeout') ? 'Yaptırım' : 'Düzenleme';
          return (
            <div className="min-w-[220px]">
              <TooltipHeader>{action}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Hedef</span>
                  <span className="font-medium text-chart-tooltip-foreground">{ev.target_name || ev.target_id || ev.user_id || 'Bilinmiyor'}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">Saat</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  <span className="text-chart-tooltip-muted">Sebep: </span>
                  {ev.reason || ev.details || 'Belirtilmemiş'}
                </div>
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default ModLogPage;
