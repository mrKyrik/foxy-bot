import { useState } from 'react';
import { Headphones, ChevronDown, ChevronRight, Settings, Users } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import RoomAdminPanel from '../components/RoomAdminPanel';
import RoomSettingsModal from '../components/RoomSettingsModal';
import UserAvatar from '../components/UserAvatar';
import { Link } from 'react-router-dom';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';

const OdaLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['oda_create', 'oda_delete', 'oda_update', 'oda_participant']);
  const { t } = useLocale();
  const EVENT_OPTIONS = [
    { value: 'oda_create', label: t('logs.oda.event_create'), color: 'var(--color-cyan)' },
    { value: 'oda_delete', label: t('logs.oda.event_delete'), color: 'var(--accent-red)' },
    { value: 'oda_update', label: t('logs.oda.event_update'), color: 'var(--accent-blue)' },
    { value: 'oda_participant', label: t('logs.oda.event_participant'), color: 'var(--accent-purple)' }
  ];
  const [expandedRooms, setExpandedRooms] = useState({});
  const [modalState, setModalState] = useState({ isOpen: false, userId: null, userName: '' });

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.startsWith('oda_'),
    eventMatcher: (log, type, selected) => {
      if (type === 'oda_create' && selected.includes('oda_create')) return true;
      if (type === 'oda_delete' && selected.includes('oda_delete')) return true;
      if (type === 'oda_update' && selected.includes('oda_update')) return true;
      if (type === 'oda_participant' && selected.includes('oda_participant')) return true;
      return false;
    },
    selectedEvents,
    selectedTags,
    reducer: (filteredLogs) => {
      // 1. Aşama: Hangi oda (channel_id) kimin? (owner_id)
      const roomOwners = {};
      filteredLogs.forEach(log => {
        if (['oda_create', 'oda_update', 'oda_delete'].includes(log.event_type) && log.channel_id) {
          if (!roomOwners[log.channel_id]) {
            roomOwners[log.channel_id] = {
              userId: log.user_id,
              username: log.username || (log.details_obj && log.details_obj.username) || (log.details && log.details.username) || log.user_id,
              avatar: log.avatar_url || (log.details_obj && log.details_obj.avatar_url) || (log.details && log.details.avatar_url) || null
            };
          }
        }
      });

      // 2. Aşama: Kullanıcı (Owner) bazlı gruplama
      const groups = {};
      filteredLogs.forEach(log => {
        let ownerId = log.user_id; // Default to log's user
        let ownerName = log.username || (log.details_obj && log.details_obj.username) || (log.details && log.details.username) || ownerId;
        let ownerAvatar = log.avatar_url || (log.details_obj && log.details_obj.avatar_url) || (log.details && log.details.avatar_url) || null;

        // Katılımcı olayları (participant) oda sahibine yazılmalı
        if (log.event_type === 'oda_participant' && log.channel_id && roomOwners[log.channel_id]) {
            const owner = roomOwners[log.channel_id];
            ownerId = owner.userId;
            ownerName = owner.username;
            ownerAvatar = owner.avatar;
        }

        const groupId = `user_${ownerId}`;

        if (!groups[groupId]) {
            groups[groupId] = {
                id: groupId,
                userId: ownerId,
                name: ownerName,
                avatar: ownerAvatar,
                events: [],
                lastChannelId: null,
                participants: {} // For the voice-log style timeline
            };
        }
        groups[groupId].events.push(log);

        if (log.channel_id && log.event_type !== 'oda_participant') {
            groups[groupId].lastChannelId = log.channel_id;
        }

        // Katılımcı olayıysa session'a çevir
        if (log.event_type === 'oda_participant') {
            const pId = log.user_id; // Katılan kişinin ID'si
            const pName = log.username || (log.details_obj && log.details_obj.username) || (log.details && log.details.username) || pId;
            const pAvatar = log.avatar_url || (log.details_obj && log.details_obj.avatar_url) || (log.details && log.details.avatar_url) || null;
            const text = (log.details_obj && log.details_obj.text) ? log.details_obj.text : ((log.details && log.details.text) ? log.details.text : "");

            if (!groups[groupId].participants[pId]) {
                groups[groupId].participants[pId] = {
                    id: pId, username: pName, avatar_url: pAvatar, sessions: []
                };
            }
            const pUser = groups[groupId].participants[pId];
            let activeSession = pUser.sessions.find(s => !s.leave);

            if (text.includes("katıldı")) {
                if (!activeSession) {
                    pUser.sessions.push({ join: log.ts, leave: null, streams: [], cameras: [] });
                }
            } else if (text.includes("ayrıldı")) {
                if (activeSession) activeSession.leave = log.ts;
            } else if (text.includes("Kamerasını açtı")) {
                const targetSession = activeSession || pUser.sessions[pUser.sessions.length - 1];
                if (targetSession) targetSession.cameras.push({ start: log.ts, end: null });
            } else if (text.includes("Kamerasını kapattı")) {
                const targetSession = activeSession || pUser.sessions[pUser.sessions.length - 1];
                if (targetSession) {
                    let activeCam = targetSession.cameras.find(c => !c.end);
                    if (activeCam) activeCam.end = log.ts;
                }
            } else if (text.includes("Ekran yayını açtı")) {
                const targetSession = activeSession || pUser.sessions[pUser.sessions.length - 1];
                if (targetSession) targetSession.streams.push({ start: log.ts, end: null });
            } else if (text.includes("Yayını kapattı")) {
                const targetSession = activeSession || pUser.sessions[pUser.sessions.length - 1];
                if (targetSession) {
                    let activeStream = targetSession.streams.find(s => !s.end);
                    if (activeStream) activeStream.end = log.ts;
                }
            }
        }
      });

      return Object.values(groups).sort((a, b) => {
         const lastA = a.events[a.events.length - 1];
         const lastB = b.events[b.events.length - 1];
         return (lastB?.ts || 0) - (lastA?.ts || 0);
      });
    }
  });

  const [nowTS] = useState(() => Date.now());
  const hasAnyData = Object.keys(parsed).length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const toggleRoom = (roomId) => {
    setExpandedRooms(prev => ({ ...prev, [roomId]: !prev[roomId] }));
  };

  const settingsTooltip = ({ event: ev }) => {
    if (!ev) return null;
    let text = ev.event_type;
    if (ev.event_type === 'oda_create') text = t('logs.oda.tooltip_created');
    if (ev.event_type === 'oda_delete') text = t('logs.oda.tooltip_deleted');
    if (ev.event_type === 'oda_update') text = t('logs.oda.tooltip_updated');
    const uName = ev.username || (ev.details_obj && ev.details_obj.username) || (ev.details && ev.details.username);
    const uText = (ev.details_obj && ev.details_obj.text) ? ev.details_obj.text : ((ev.details && ev.details.text) ? ev.details.text : null);
    return (
      <div className="min-w-[220px]">
        <TooltipHeader>{text}</TooltipHeader>
        <div className="space-y-2 px-3.5 py-3 text-sm">
          {uName && (
            <div className="flex items-center justify-between gap-6">
              <span className="text-chart-tooltip-muted">{t('logs.common.user')}</span>
              <span className="font-medium text-chart-tooltip-foreground">{uName}</span>
            </div>
          )}
          <div className="flex items-center justify-between gap-6">
            <span className="text-chart-tooltip-muted">{t('logs.common.time')}</span>
            <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
          </div>
          {uText && <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word', whiteSpace: 'pre-wrap' }}>{uText}</div>}
        </div>
      </div>
    );
  };

  const sessionTooltip = ({ event: meta, segment }) => {
    if (!meta) return null;
    const { user, session } = meta;
    const kindLabel = segment?.kind === 'oda_camera' ? t('logs.oda.camera') : segment?.kind === 'oda_stream' ? t('logs.oda.stream') : t('logs.oda.session');
    return (
      <div className="min-w-[200px]">
        <TooltipHeader>{user.username}</TooltipHeader>
        <div className="space-y-2 px-3.5 py-3 text-sm">
          <div className="flex items-center justify-between gap-6">
            <span className="text-chart-tooltip-muted">{t('logs.oda.tooltip_type')}</span>
            <span className="font-medium text-chart-tooltip-foreground">{kindLabel}</span>
          </div>
          <div className="flex items-center justify-between gap-6">
            <span className="text-chart-tooltip-muted">{t('logs.oda.tooltip_start')}</span>
            <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(segment?.start?.getTime() || session.join)}</span>
          </div>
          <div className="flex items-center justify-between gap-6">
            <span className="text-chart-tooltip-muted">{t('logs.oda.tooltip_end')}</span>
            <span className="font-medium text-chart-tooltip-foreground tabular-nums">{segment?.end ? formatTime(segment.end.getTime()) : t('logs.oda.tooltip_ongoing')}</span>
          </div>
        </div>
      </div>
    );
  };

  const participantRows = (participants) =>
    Object.values(participants).map((user) => ({
      id: user.id,
      name: user.username,
      description: t('logs.oda.chart_participant_title'),
      avatarUrl: user.avatar_url,
      onLabelClick: onUserClick ? () => onUserClick({ id: user.id, name: user.username, avatar_url: user.avatar_url }) : undefined,
      segments: user.sessions.flatMap((session) => {
        const meta = { user, session };
        const segs = [{ start: new Date(session.join), end: session.leave ? new Date(session.leave) : null, kind: 'oda_participant', event: meta }];
        (session.cameras || []).forEach((cam) =>
          segs.push({ start: new Date(cam.start), end: cam.end ? new Date(cam.end) : session.leave ? new Date(session.leave) : new Date(nowTS), kind: 'oda_camera', event: { ...meta, cam } })
        );
        (session.streams || []).forEach((str) =>
          segs.push({ start: new Date(str.start), end: str.end ? new Date(str.end) : session.leave ? new Date(session.leave) : new Date(nowTS), kind: 'oda_stream', event: { ...meta, str } })
        );
        return segs;
      }),
    }));

  const ganttConfig = {
    ...configFromOptions(EVENT_OPTIONS),
    oda_camera: { label: t('logs.oda.camera'), color: 'var(--color-cyan)' },
    oda_stream: { label: t('logs.oda.stream'), color: 'var(--accent-purple)' },
  };

  return (
    <LogPageLayout
      title={t('logs.oda.title')}
      subtitle={t('logs.oda.subtitle')}
      icon={<Headphones />}
      iconColor="var(--accent-purple)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.oda.subtitle')}{' '}{t('logs.common.empty_dual_cause')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <div>
        {(Array.isArray(parsed) ? parsed : Object.values(parsed)).map(group => {
          const isExpanded = expandedRooms[group.id];
          const settingsEvents = group.events.filter(e => e.event_type !== 'oda_participant');
          const latestEvent = group.events[group.events.length - 1];
          const isDeleted = latestEvent?.event_type === 'oda_delete';
          const hasParticipants = Object.keys(group.participants).length > 0;

          const settingsRowsByType = {};
          settingsEvents.forEach((ev) => {
            if (!settingsRowsByType[ev.event_type])
              settingsRowsByType[ev.event_type] = { id: ev.event_type, name: group.name, description: ({ oda_create: t('logs.oda.event_create'), oda_delete: t('logs.oda.event_delete'), oda_update: t('logs.oda.event_update'), oda_participant: t('logs.oda.event_participant') })[ev.event_type] || ev.event_type.replace('oda_', ''), segments: [], onLabelClick: onUserClick ? () => onUserClick({ id: group.userId, name: group.name, avatar_url: group.avatar }) : undefined };
            settingsRowsByType[ev.event_type].segments.push(pointSegment(ev.ts, ev.event_type, ev, span));
          });

          return (
            <div key={group.id} style={{ marginBottom: '24px', background: 'rgba(17,21,8,0.02)', border: '1px solid rgba(17,21,8,0.05)', borderRadius: '12px', overflow: 'hidden' }}>
              <div
                onClick={() => toggleRoom(group.id)}
                style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px', cursor: 'pointer', background: isExpanded ? 'rgba(17,21,8,0.05)' : 'transparent', transition: 'background 0.2s' }}
              >
                <h4 style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '12px' }}>
                  {isExpanded ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
                  <UserAvatar
                    src={group.avatar}
                    userId={group.userId}
                    size={24}
                    alt={group.name}
                    style={{ border: '1px solid rgba(17,21,8,0.1)' }}
                  />
                  <span
                    title={onUserClick ? t('logs.oda.click_for_details', { name: group.name }) : undefined}
                    onClick={onUserClick ? (e) => { e.stopPropagation(); onUserClick({ id: group.userId, name: group.name, avatar_url: group.avatar }); } : undefined}
                    style={{ fontWeight: 600, color: 'var(--accent-blue)', cursor: onUserClick ? 'pointer' : undefined }}
                  >{t('logs.oda.rooms_of', { name: group.name })}</span>
                  {isDeleted && <span style={{ fontSize: '0.75rem', background: 'rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', padding: '2px 6px', borderRadius: '4px', marginLeft: '8px' }}>{t('logs.oda.deleted_badge')}</span>}
                </h4>
                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                    {t('logs.common.event_count', { count: group.events.length })}
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); setModalState({ isOpen: true, userId: group.userId, userName: group.name }); }}
                    style={{ background: 'rgba(59, 130, 246, 0.1)', color: 'var(--accent-blue)', border: '1px solid rgba(59, 130, 246, 0.2)', padding: '6px 12px', borderRadius: '6px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer', transition: 'all 0.2s' }}
                    onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(59, 130, 246, 0.2)'}
                    onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(59, 130, 246, 0.1)'}
                  >
                    <Settings size={14} /> {t('logs.oda.manage_settings')}
                  </button>
                </div>
              </div>

              {isExpanded && (
                <div style={{ padding: '16px', borderTop: '1px solid rgba(17,21,8,0.05)' }}>
                  <div style={{ marginBottom: '24px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                      <Settings size={14} />
                      {t('logs.oda.history_heading')}
                    </div>
                    <LogGanttChart
                      title={t('logs.oda.chart_room_title')}
                      rows={Object.values(settingsRowsByType)}
                      config={ganttConfig}
                      viewWindow={viewWindow}
                      renderTooltip={settingsTooltip}
                    />
                  </div>

                  {hasParticipants && (
                    <div style={{ marginBottom: '16px', position: 'relative' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                        <Users size={14} />
                        {t('logs.oda.participants_heading')}
                      </div>
                      <LogGanttChart
                        title={t('logs.oda.chart_participant_title')}
                        rows={participantRows(group.participants)}
                        config={ganttConfig}
                        viewWindow={viewWindow}
                        renderTooltip={sessionTooltip}
                      />
                    </div>
                  )}

                  {group.lastChannelId && !isDeleted && (
                    <div style={{ marginTop: '24px' }}>
                      <RoomAdminPanel channelId={group.lastChannelId} guildId={latestEvent?.guild_id} />
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      <RoomSettingsModal
        isOpen={modalState.isOpen}
        onClose={() => setModalState({ isOpen: false, userId: null, userName: '' })}
        userId={modalState.userId}
        userName={modalState.userName}
      />
    </LogPageLayout>
  );
};

export default OdaLogPage;
