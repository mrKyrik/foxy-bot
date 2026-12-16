import { useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import { Link } from 'react-router-dom';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import { useLocale } from '../i18n/LocaleContext.jsx';

const kindOf = (ev) => (ev.event_type.toLowerCase().includes('remove') ? 'warn_remove' : 'warn_add');

const WarnLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const { t } = useLocale();
  const [activeTab, setActiveTab] = useState('global'); // global, admin

  const EVENT_OPTIONS = [
    { value: 'warn_add', label: t('logs.warnLog.event_added'), color: 'var(--accent-yellow)' },
    { value: 'warn_remove', label: t('logs.warnLog.event_removed'), color: 'var(--accent-red)' }
  ];
  const [selectedEvents, setSelectedEvents] = useState(['warn_add', 'warn_remove']);

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('uyari') || type.includes('warn'),
    eventMatcher: (log, type, selected) => selected.some(se => type.includes(se.replace('warn_', ''))),
    selectedEvents,
    selectedTags,
    reducer: (filteredLogs) => {
      const globalEvents = [];
      const adminEvents = {};

      filteredLogs.forEach(log => {
        globalEvents.push(log);
        const adminId = log.admin_id || t('logs.warnLog.system_user');
        const adminName = log.admin_name || adminId;
        if (!adminEvents[adminId]) adminEvents[adminId] = { id: adminId, name: adminName, avatar_url: log.admin_avatar_url, events: [] };
        adminEvents[adminId].events.push(log);
      });

      return { parsedGlobal: globalEvents, parsedAdmin: adminEvents };
    }
  });

  const hasAnyData = parsed.parsedGlobal.length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const globalRowsByKey = {};
  parsed.parsedGlobal.forEach((ev) => {
    const key = ev.username || ev.user_id || t('logs.warnLog.unknown_user');
    if (!globalRowsByKey[key]) globalRowsByKey[key] = { id: key, name: key, description: ev.admin_name || t('logs.warnLog.description_warn'), segments: [], userId: ev.user_id, avatarUrl: ev.avatar_url };
    globalRowsByKey[key].segments.push(pointSegment(ev.ts, kindOf(ev), ev, span));
  });

  const adminRows = Object.values(parsed.parsedAdmin).map((admin) => ({
    id: admin.id,
    name: admin.name,
    description: t('logs.warnLog.chart_admin'),
    avatarUrl: admin.avatar_url,
    onLabelClick: onUserClick ? () => onUserClick({ id: admin.id, name: admin.name, avatar_url: admin.avatar_url }) : undefined,
    segments: admin.events.map((ev) => pointSegment(ev.ts, kindOf(ev), ev, span)),
  }));

  const tabs = (
    <div style={{ display: 'flex', background: '#eef3dd', borderRadius: '8px', padding: '4px' }}>
      <button
        onClick={() => setActiveTab('global')}
        style={{ padding: '6px 16px', background: activeTab === 'global' ? 'var(--accent-yellow)' : 'transparent', color: activeTab === 'global' ? '#fff' : 'var(--text-secondary)', fontWeight: activeTab === 'global' ? 'bold' : 'normal', border: 'none', borderRadius: '6px', cursor: 'pointer' }}>
        {t('logs.warnLog.tab_global')}
      </button>
      <button
        onClick={() => setActiveTab('admin')}
        style={{ padding: '6px 16px', background: activeTab === 'admin' ? 'var(--accent-yellow)' : 'transparent', color: activeTab === 'admin' ? '#fff' : 'var(--text-secondary)', fontWeight: activeTab === 'admin' ? 'bold' : 'normal', border: 'none', borderRadius: '6px', cursor: 'pointer' }}>
        {t('logs.warnLog.tab_admin')}
      </button>
    </div>
  );

  const renderTooltip = ({ event: ev }) => {
    if (!ev) return null;
    const isRemove = kindOf(ev) === 'warn_remove';
    return (
      <div className="min-w-[240px]">
        <TooltipHeader>{isRemove ? t('logs.warnLog.event_removed') : t('logs.warnLog.tooltip_warned')}</TooltipHeader>
        <div className="space-y-2 px-3.5 py-3 text-sm">
          <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
            {t('logs.warnLog.tooltip_sentence', { admin: ev.admin_name || ev.admin_id || t('logs.warnLog.system_user'), user: ev.username || ev.user_id })}
          </div>
          <div className="flex items-center justify-between gap-6">
            <span className="text-chart-tooltip-muted">{t('logs.warnLog.tooltip_time')}</span>
            <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
          </div>
          <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
            <span className="text-chart-tooltip-muted">{t('logs.warnLog.tooltip_reason_label')}</span>
            {ev.reason || ev.details || t('logs.warnLog.tooltip_reason_missing')}
          </div>
        </div>
      </div>
    );
  };

  return (
    <LogPageLayout
      title={t('logs.warnLog.title')}
      subtitle={t('logs.warnLog.subtitle')}
      icon={<AlertTriangle />}
      iconColor="var(--accent-yellow)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.warnLog.empty')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
      headerRight={tabs}
    >
      {activeTab === 'global' && (
        <LogGanttChart
          title={t('logs.warnLog.chart_user')}
          rows={Object.values(globalRowsByKey).map((row) => ({
            ...row,
            onLabelClick: onUserClick && row.userId ? () => onUserClick({ id: row.userId, name: row.name, avatar_url: row.avatarUrl }) : undefined,
          }))}
          config={configFromOptions(EVENT_OPTIONS)}
          viewWindow={viewWindow}
          renderTooltip={renderTooltip}
        />
      )}
      {activeTab === 'admin' && (
        <LogGanttChart
          title={t('logs.warnLog.chart_admin')}
          rows={adminRows}
          config={configFromOptions(EVENT_OPTIONS)}
          viewWindow={viewWindow}
          renderTooltip={renderTooltip}
        />
      )}
    </LogPageLayout>
  );
};

export default WarnLogPage;
