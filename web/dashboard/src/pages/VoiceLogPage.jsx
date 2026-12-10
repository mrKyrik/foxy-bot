import React, { useState, useRef } from 'react';
import { Mic } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'ses_join', label: 'Kanala Katıldı', color: 'var(--color-cyan)' },
  { value: 'ses_leave', label: 'Kanaldan Ayrıldı', color: 'var(--accent-red)' },
  { value: 'ses_move', label: 'Kanal Değiştirdi', color: 'var(--accent-blue)' },
  { value: 'ses_camera', label: 'Kamera', color: 'var(--color-cyan)' },
  { value: 'ses_stream', label: 'Ekran Paylaşımı', color: 'var(--accent-purple)' }
];

const VoiceLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['ses_join', 'ses_leave', 'ses_move', 'ses_camera', 'ses_stream']);
  const containerRef = useRef(null);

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
        const cId = log.channel_id || "Bilinmeyen Kanal";
        const cName = log.channel_name || cId;
        const uId = log.user_id;
        const uname = log.username || (log.details_obj && log.details_obj.username) || uId;
        const uav = log.avatar_url || (log.details_obj && log.details_obj.avatar_url) || null;

        if (!channels[cId]) channels[cId] = { id: cId, name: cName, users: {} };
        if (!channels[cId].users[uId]) {
          channels[cId].users[uId] = { id: uId, username: uname, avatar_url: uav, sessions: [] };
        }

        const userObj = channels[cId].users[uId];
        let activeSession = userObj.sessions.find(s => !s.leave);

        if (type === 'ses_join' || type === 'ses_switch_join') {
          if (!activeSession) {
            userObj.sessions.push({ join: log.ts, leave: null, streams: [], cameras: [] });
            activeSession = userObj.sessions[userObj.sessions.length - 1];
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
  const nowTS = Date.now();

  const userRows = (channel) =>
    Object.values(channel.users).map((user) => ({
      id: user.id,
      name: user.username,
      description: 'Ses',
      onLabelClick: onUserClick
        ? () => onUserClick({ id: user.id, name: user.username, avatar_url: user.avatar_url })
        : undefined,
      segments: user.sessions.flatMap((session) => {
        const portals = parsed.portals.filter(
          (p) => p.uId === user.id && p.cId === channel.id && (Math.abs(p.ts - session.join) < 2000 || (session.leave && Math.abs(p.ts - session.leave) < 2000))
        );
        const meta = { user, session, portals, channelName: channel.name };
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
              event: { ...meta, cam },
            })
          );
        if (selectedEvents.includes('ses_stream'))
          session.streams.forEach((str) =>
            segs.push({
              start: new Date(str.start),
              end: str.end ? new Date(str.end) : session.leave ? new Date(session.leave) : new Date(nowTS),
              kind: 'ses_stream',
              event: { ...meta, str },
            })
          );
        return segs;
      }),
    }));

  return (
    <LogPageLayout
      title="Ses Hareketleri"
      icon={<Mic />}
      iconColor="var(--color-cyan)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen zaman diliminde gösterilecek ses etkinliği yok."
    >
      <div ref={containerRef} style={{ position: 'relative', width: '100%', minHeight: '100%' }}>
        {Object.values(parsed.channels).map(channel => (
          <div key={channel.id} style={{ marginBottom: '24px' }}>
            <h4 style={{ color: 'var(--text-secondary)', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '1rem' }}>
              <span style={{ display: 'inline-block', width: '10px', height: '10px', background: 'var(--color-cyan)', borderRadius: '50%', boxShadow: '0 0 8px var(--color-cyan)' }}></span>
              {channel.name !== channel.id ? channel.name : (channel.id === 'Bilinmeyen Kanal' ? channel.id : (<span className="mono" style={{ color: 'var(--text-muted)', fontSize: '0.85em' }} title={channel.id}>Silinmiş kanal · {channel.id}</span>))}
            </h4>
            <LogGanttChart
              title="Kullanıcı"
              rows={userRows(channel)}
              config={configFromOptions(EVENT_OPTIONS)}
              viewWindow={viewWindow}
              renderTooltip={({ event: meta, segment }) => {
                if (!meta) return null;
                const { user, session } = meta;
                const kindLabel =
                  segment?.kind === 'ses_camera' ? 'Kamera' : segment?.kind === 'ses_stream' ? 'Ekran Paylaşımı' : 'Oturum';
                return (
                  <div className="min-w-[220px]">
                    <TooltipHeader>{user.username}</TooltipHeader>
                    <div className="space-y-2 px-3.5 py-3 text-sm">
                      <div className="flex items-center justify-between gap-6">
                        <span className="text-chart-tooltip-muted">Tür</span>
                        <span className="font-medium text-chart-tooltip-foreground">{kindLabel}</span>
                      </div>
                      <div className="flex items-center justify-between gap-6">
                        <span className="text-chart-tooltip-muted">Start</span>
                        <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(segment?.start?.getTime() || session.join)}</span>
                      </div>
                      <div className="flex items-center justify-between gap-6">
                        <span className="text-chart-tooltip-muted">End</span>
                        <span className="font-medium text-chart-tooltip-foreground tabular-nums">
                          {segment?.end ? formatTime(segment.end.getTime()) : 'Sürüyor'}
                        </span>
                      </div>
                      {meta.portals?.length > 0 && (
                        <div className="text-chart-tooltip-foreground">
                          {meta.portals.map((p, i) => (
                            <div key={i}>Kanal Değiştirdi ({p.type === 'join' ? 'Buraya Geldi' : 'Buradan Gitti'}) · {formatTime(p.ts)}</div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              }}
            />
          </div>
        ))}
      </div>
    </LogPageLayout>
  );
};

export default VoiceLogPage;
