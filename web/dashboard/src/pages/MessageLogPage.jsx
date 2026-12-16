import { useState, useEffect } from 'react';
import { MessageSquare, ChevronDown, ChevronRight } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { Link } from 'react-router-dom';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import { resolveChannelName, channelDisplayLabel } from '../utils/channelLabel';

const MessageLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags }) => {
  const [selectedEvents, setSelectedEvents] = useState(['msg_delete', 'msg_edit']);
  const { t } = useLocale();
  const EVENT_OPTIONS = [
    { value: 'msg_delete', label: t('logs.message.event_delete'), color: 'var(--accent-red)' },
    { value: 'msg_edit', label: t('logs.message.event_edit'), color: '#c2410c' }
  ];
  const [expandedCategories, setExpandedCategories] = useState({});

  const { parsed } = useLogFilter(logs, {
      typeFilter: (log, type) => type.startsWith('msg_'),
      eventMatcher: (log, type, selected) => selected.includes(type),
      selectedEvents,
      selectedTags,
      reducer: (filteredLogs) => {
          const categories = {};
          filteredLogs.forEach(log => {
              const cId = log.channel_id || t('logs.common.unknown_channel');
              const cName = resolveChannelName(log) || cId;
              const catName = log.category_name || t('logs.message.general_channels');

              if (!categories[catName]) categories[catName] = {};
              if (!categories[catName][cId]) categories[catName][cId] = { id: cId, name: cName, deleted: !!log.channel_deleted, events: [] };
              if (categories[catName][cId].name === cId && cName !== cId) categories[catName][cId].name = cName;
              if (log.channel_deleted) categories[catName][cId].deleted = true;
              categories[catName][cId].events.push(log);
          });
          return categories;
      }
  });

  // İlk kategori geldiğinde otomatik aç — sadece henüz hiç açılmamışsa
  useEffect(() => {
    const keys = Object.keys(parsed);
    if (keys.length > 0) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      setExpandedCategories(prev => {
        // Eğer hiç açık kategori yoksa ilkini aç
        const anyOpen = Object.values(prev).some(Boolean);
        if (!anyOpen) {
          return { [keys[0]]: true };
        }
        return prev;
      });
    }
  }, [parsed]);

  const toggleCategory = (cat) => {
    setExpandedCategories(prev => ({ ...prev, [cat]: !prev[cat] }));
  };

  const hasAnyData = Object.keys(parsed).length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  return (
    <LogPageLayout
      title={t('logs.message.title')}
      subtitle={t('logs.message.subtitle')}
      icon={<MessageSquare />}
      iconColor="var(--accent-blue)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.message.subtitle')}{' '}{t('logs.common.empty_dual_cause')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      {Object.entries(parsed).map(([catName, channels]) => {
        const isExpanded = !!expandedCategories[catName];
        return (
          <div key={catName} style={{ marginBottom: '24px' }}>
            <div
              onClick={() => toggleCategory(catName)}
              style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', background: 'rgba(17,21,8,0.05)', padding: '12px', borderRadius: '8px', marginBottom: '12px' }}
            >
              {isExpanded ? <ChevronDown size={20} /> : <ChevronRight size={20} />}
              <h3 style={{ fontSize: '1.1rem', margin: 0 }}>{catName}</h3>
              <span style={{ marginLeft: 'auto', background: '#eef3dd', padding: '2px 8px', borderRadius: '12px', fontSize: '0.8rem' }}>
                {t('logs.common.channel_count', { count: Object.keys(channels).length })}
              </span>
            </div>

            {isExpanded && (
              <LogGanttChart
                title={t('logs.message.chart_title')}
                rows={Object.values(channels).map((channel) => ({
                  id: channel.id,
                  name: channelDisplayLabel(channel, { hashPrefix: true }),
                  description: t('logs.common.event_count', { count: channel.events.length }),
                  segments: channel.events.map((ev) => pointSegment(ev.ts, ev.event_type, ev, span)),
                }))}
                config={configFromOptions(EVENT_OPTIONS)}
                viewWindow={viewWindow}
                renderTooltip={({ event: ev }) => {
                  if (!ev) return null;
                  const isDelete = ev.event_type === 'msg_delete';
                  return (
                    <div className="min-w-[240px]" style={{ maxWidth: '300px' }}>
                      <TooltipHeader>{ev.username || ev.user_id || t('logs.common.unknown_user')}</TooltipHeader>
                      <div className="space-y-2 px-3.5 py-3 text-sm">
                        <div className="flex items-center justify-between gap-6">
                          <span className="text-chart-tooltip-muted">{isDelete ? t('logs.message.tooltip_deleted') : t('logs.message.tooltip_edited')}</span>
                          <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                        </div>
                        <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word' }}>
                          {ev.details_obj ? (
                            isDelete ? (
                              <>
                                <div style={{ color: 'var(--accent-red)', marginBottom: '4px', opacity: 0.8 }}>{t('logs.message.deleted_content')}</div>
                                <div>{ev.details_obj.content}</div>
                                {ev.details_obj.mod_username && <div style={{ marginTop: '8px', fontSize: '0.8rem', color: 'var(--text-muted)' }}>{t('logs.message.deleted_by', { username: ev.details_obj.mod_username })}</div>}
                              </>
                            ) : (
                              <>
                                <div style={{ color: 'var(--accent-red)', marginBottom: '4px', textDecoration: 'line-through', opacity: 0.8 }}>{ev.details_obj.old_content}</div>
                                <div style={{ color: 'var(--color-cyan)' }}>{ev.details_obj.new_content}</div>
                              </>
                            )
                          ) : (
                            ev.details || t('logs.message.tooltip_no_content')
                          )}
                        </div>
                      </div>
                    </div>
                  );
                }}
              />
            )}
          </div>
        );
      })}
    </LogPageLayout>
  );
};

export default MessageLogPage;
