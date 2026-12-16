import { useState } from 'react';
import { Shield } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { Link } from 'react-router-dom';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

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
  const { t } = useLocale();
  const EVENT_OPTIONS = [
    { value: 'mod_ban', label: t('logs.mod.event_ban'), color: 'var(--accent-red)' },
    { value: 'mod_kick', label: t('logs.mod.event_kick'), color: '#c2410c' },
    { value: 'mod_softban', label: t('logs.mod.event_softban'), color: 'var(--accent-orange)' },
    { value: 'mod_timeout', label: t('logs.mod.event_timeout'), color: 'var(--accent-yellow)' },
    { value: 'mod_role', label: t('logs.mod.event_role'), color: 'var(--accent-green)' },
    { value: 'mod_slowmode', label: t('logs.mod.event_slowmode'), color: 'var(--accent-steel)' },
  ];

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
        const modId = log.user_id || t('logs.mod.unknown_moderator');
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
    description: t('logs.mod.chart_title'),
    avatarUrl: mod.avatar_url,
    onLabelClick: onUserClick ? () => onUserClick({ id: mod.id, name: mod.name, avatar_url: mod.avatar_url }) : undefined,
    segments: mod.events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
  }));

  return (
    <LogPageLayout
      title={t('logs.mod.title')}
      subtitle={t('logs.mod.subtitle')}
      icon={<Shield />}
      iconColor="var(--accent-red)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.mod.subtitle')}{' '}{t('logs.common.empty_dual_cause')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <LogGanttChart
        title={t('logs.mod.chart_title')}
        rows={rows}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          const t = ev.event_type.toLowerCase();
          const action = t.includes('kick') ? t('logs.mod.tooltip_kick') : (t.includes('role') || t.includes('rol')) ? t('logs.mod.event_role') : t.includes('ban') || t.includes('timeout') ? t('logs.mod.tooltip_sanction') : t('logs.mod.tooltip_edit');
          return (
            <div className="min-w-[220px]">
              <TooltipHeader>{action}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.mod.tooltip_target')}</span>
                  <span className="font-medium text-chart-tooltip-foreground">{ev.target_name || ev.target_id || ev.user_id || t('logs.common.unknown')}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.common.time')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                  <span className="text-chart-tooltip-muted">{t('logs.mod.tooltip_reason')}</span>
                  {ev.reason || ev.details || t('logs.mod.tooltip_no_reason')}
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
