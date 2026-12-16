import { useState } from 'react';
import { Mic } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import { Link } from 'react-router-dom';
import LogGanttChart, { configFromOptions } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import { resolveChannelName, channelDisplayLabel } from '../utils/channelLabel';
import { useLocale } from '../i18n/LocaleContext.jsx';

const channelLabel = (channel) => channelDisplayLabel(channel);

const VoiceLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const { t } = useLocale();
  const [selectedEvents, setSelectedEvents] = useState(['ses_join', 'ses_leave', 'ses_move', 'ses_camera', 'ses_stream']);

  const EVENT_OPTIONS = [
    { value: 'ses_join', label: t('logs.voiceLog.event_join'), color: 'var(--color-cyan)' },
    { value: 'ses_leave', label: t('logs.voiceLog.event_leave'), color: 'var(--accent-red)' },
    { value: 'ses_move', label: t('logs.voiceLog.event_move'), color: 'var(--accent-blue)' },
    { value: 'ses_camera', label: t('logs.voiceLog.event_camera'), color: 'var(--color-cyan)' },
    { value: 'ses_stream', label: t('logs.voiceLog.event_stream'), color: 'var(--accent-purple)' }
  ];

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.startsWith('ses_') || type.startsWith('voice'),
    eventMatcher: (log, type, selected) => {
      if (type === 'ses_join' && selected.includes('ses_join')) return true;
      if (type === 'ses_leave' && selected.includes('ses_leave')) return true;
      if ((type === 'ses_switch_join' || type === 'ses_switch_leave') && selected.includes('ses_move')) return true;
      if ((type === 'ses_camera_on' || type === 'ses_camera_off') && selected.includes('ses_camera')) return true;
      if ((type === 'ses_stream_on' || type === 'ses_stream_off') && selected.includes('ses_stream')) return true;
      return false;
    },
    selectedEvents,
    selectedTags,
    reducer: (filteredLogs) => {
      const channels = {};
      const portalList = [];

      filteredLogs.forEach(log => {
        const type = log.event_type;
        const cId = log.channel_id || t('logs.voiceLog.unknown_channel');
        const cName = resolveChannelName(log) || cId;
        const uId = log.user_id;
        const uname = log.username || (log.details_obj && log.details_obj.username) || uId;
        const uav = log.avatar_url || (log.details_obj && log.details_obj.avatar_url) || null;

        if (!channels[cId]) channels[cId] = { id: cId, name: cName, deleted: !!log.channel_deleted, users: {} };
        if (channels[cId].name === cId && cName !== cId) channels[cId].name = cName;
        if (log.channel_deleted) channels[cId].deleted = true;
        if (!channels[cId].users[uId]) {
          channels[cId].users[uId] = { id: uId, username: uname, avatar_url: uav, sessions: [] };
        }

        const userObj = channels[cId].users[uId];
        let activeSession = userObj.sessions.find(s => !s.leave);

        if (type === 'ses_join' || type === 'ses_switch_join') {
          if (!activeSession) {
            userObj.sessions.push({ join: log.ts, leave: null, streams: [], cameras: [] });
          }
          if (type === 'ses_switch_join') {
            portalList.push({ type: 'join', uId, cId, ts: log.ts });
          }
        } else if (type === 'ses_leave' || type === 'ses_switch_leave') {
          if (activeSession) activeSession.leave = log.ts;
          if (type === 'ses_switch_leave') {
            portalList.push({ type: 'leave', uId, cId, ts: log.ts });
          }
        } else if (type === 'ses_camera_on') {
          const targetSession = activeSession || userObj.sessions[userObj.sessions.length - 1];
          if (targetSession) targetSession.cameras.push({ start: log.ts, end: null });
        } else if (type === 'ses_camera_off') {
          const targetSession = activeSession || userObj.sessions[userObj.sessions.length - 1];
          if (targetSession) {
            let activeCam = targetSession.cameras.find(c => !c.end);
            if (activeCam) activeCam.end = log.ts;
          }
        } else if (type === 'ses_stream_on') {
          const targetSession = activeSession || userObj.sessions[userObj.sessions.length - 1];
          if (targetSession) targetSession.streams.push({ start: log.ts, end: null });
        } else if (type === 'ses_stream_off') {
          const targetSession = activeSession || userObj.sessions[userObj.sessions.length - 1];
          if (targetSession) {
            let activeStream = targetSession.streams.find(s => !s.end);
            if (activeStream) activeStream.end = log.ts;
          }
        }
      });
      return { channels, portals: portalList };
    }
  });

  const hasAnyData = Object.keys(parsed.channels).length > 0;
  const [nowTS] = useState(() => Date.now());

  // Birleşik grafik: tek eksen, kanal grupları içinde (kanal, kullanıcı) satırları.
  const rows = [];
  const rowIdOf = (channelId, userId) => `${channelId}::${userId}`;
  Object.values(parsed.channels).forEach((channel) => {
    Object.values(channel.users).forEach((user) => {
      rows.push({
        id: rowIdOf(channel.id, user.id),
        name: user.username,
        description: t('logs.voiceLog.description_voice'),
        group: channelLabel(channel),
        avatarUrl: user.avatar_url,
        onLabelClick: onUserClick
          ? () => onUserClick({ id: user.id, name: user.username, avatar_url: user.avatar_url })
          : undefined,
        segments: user.sessions.flatMap((session) => {
          const portals = parsed.portals.filter(
            (p) => p.uId === user.id && p.cId === channel.id && (Math.abs(p.ts - session.join) < 2000 || (session.leave && Math.abs(p.ts - session.leave) < 2000))
          );
          const meta = { user, session, portals, channelName: channelLabel(channel) };
          const segs = [
            {
              start: new Date(session.join),
              end: session.leave ? new Date(session.leave) : null,
              kind: 'ses_join',
              event: meta,
            },
          ];
          if (selectedEvents.includes('ses_camera'))
            session.cameras.forEach((cam) =>
              segs.push({
                start: new Date(cam.start),
                end: cam.end ? new Date(cam.end) : session.leave ? new Date(session.leave) : new Date(nowTS),
                kind: 'ses_camera',
                event: { ...meta, cam, segmentKind: 'ses_camera' },
              })
            );
          if (selectedEvents.includes('ses_stream'))
            session.streams.forEach((str) =>
              segs.push({
                start: new Date(str.start),
                end: str.end ? new Date(str.end) : session.leave ? new Date(session.leave) : new Date(nowTS),
                kind: 'ses_stream',
                event: { ...meta, str, segmentKind: 'ses_stream' },
              })
            );
          return segs;
        }),
      });
    });
  });

  // Switch okları: kullanıcı bazlı oturum zincirinde, kısa sürede arka arkaya
  // kapanıp açılan (leave -> join) oturum eşleri (bot switch'i ms'ler içinde loglar).
  const links = [];
  if (selectedEvents.includes('ses_move')) {
    const byUser = {};
    Object.values(parsed.channels).forEach((channel) => {
      Object.values(channel.users).forEach((user) => {
        user.sessions.forEach((session) => {
          if (!byUser[user.id]) byUser[user.id] = [];
          byUser[user.id].push({ channelId: channel.id, session });
        });
      });
    });
    Object.entries(byUser).forEach(([userId, list]) => {
      const sorted = list.sort((a, b) => a.session.join - b.session.join);
      for (let i = 0; i < sorted.length - 1; i++) {
        const cur = sorted[i];
        const nxt = sorted[i + 1];
        if (cur.channelId === nxt.channelId) continue;
        if (!cur.session.leave) continue;
        const gap = nxt.session.join - cur.session.leave;
        if (gap >= -5000 && gap <= 30000) {
          links.push({
            sourceRowId: rowIdOf(cur.channelId, userId),
            sourceStart: cur.session.join,
            targetRowId: rowIdOf(nxt.channelId, userId),
            targetStart: nxt.session.join,
          });
        }
      }
    });
  }

  return (
    <LogPageLayout
      title={t('logs.voiceLog.title')}
      subtitle={t('logs.voiceLog.subtitle')}
      icon={<Mic />}
      iconColor="var(--color-cyan)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.voiceLog.empty')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <LogGanttChart
        title={t('logs.voiceLog.chart_user')}
        rows={rows}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        links={links}
        renderTooltip={({ event: meta, segment }) => {
          if (!meta) return null;
          const { user, session } = meta;
          const kindLabel =
            segment?.kind === 'ses_camera' ? t('logs.voiceLog.event_camera') : segment?.kind === 'ses_stream' ? t('logs.voiceLog.event_stream') : t('logs.voiceLog.tooltip_session');
          return (
            <div className="min-w-[220px]">
              <TooltipHeader>{user.username}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.voiceLog.tooltip_channel')}</span>
                  <span className="font-medium text-chart-tooltip-foreground">{meta.channelName}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.voiceLog.tooltip_type')}</span>
                  <span className="font-medium text-chart-tooltip-foreground">{kindLabel}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.voiceLog.tooltip_start')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(segment?.start?.getTime() || session.join)}</span>
                </div>
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.voiceLog.tooltip_end')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">
                    {segment?.end ? formatTime(segment.end.getTime()) : t('logs.voiceLog.tooltip_ongoing')}
                  </span>
                </div>
                {meta.portals?.length > 0 && (
                  <div className="text-chart-tooltip-foreground">
                    {meta.portals.map((p, i) => (
                      <div key={i}>{t('logs.voiceLog.event_move')} ({p.type === 'join' ? t('logs.voiceLog.portal_arrived') : t('logs.voiceLog.portal_departed')}) · {formatTime(p.ts)}</div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default VoiceLogPage;
