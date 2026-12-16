import { useState } from 'react';
import { Tag } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import { Link } from 'react-router-dom';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import UserAvatar from '../components/UserAvatar';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import DiscordMention from '../components/DiscordMention';
import { useLocale } from '../i18n/LocaleContext.jsx';


const sessionSegments = (sessions, meta) =>
  sessions.map((sess) => ({
    start: new Date(sess.start),
    end: sess.end ? new Date(sess.end) : null,
    kind: 'role_session',
    progress: sess.end ? 1 : undefined,
    event: { ...meta, start: sess.start, end: sess.end },
  }));

const RoleLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const { t } = useLocale();
  const [activeTab, setActiveTab] = useState('user'); // user, role, global

  const EVENT_OPTIONS = [
    { value: 'role_add', label: t('logs.roleLog.event_role_added'), color: 'var(--accent-green)' },
    { value: 'role_remove', label: t('logs.roleLog.event_role_removed'), color: 'var(--accent-red)' },
    { value: 'role_session', label: t('logs.roleLog.event_role_session'), color: 'var(--chart-1)' },
  ];

const sessionTooltip = ({ event: ev }) => {
  if (!ev) return null;
  return (
    <div className="min-w-[200px]">
      <TooltipHeader>{ev.userName || t('logs.roleLog.chart_user')}</TooltipHeader>
      <div className="space-y-2 px-3.5 py-3 text-sm">
        <div className="flex items-center justify-between gap-6">
          <span className="text-chart-tooltip-muted">{t('logs.roleLog.chart_role')}</span>
          <span className="font-medium text-chart-tooltip-foreground">{ev.roleId}</span>
        </div>
        <div className="flex items-center justify-between gap-6">
          <span className="text-chart-tooltip-muted">{t('logs.roleLog.tooltip_start')}</span>
          <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.start)}</span>
        </div>
        <div className="flex items-center justify-between gap-6">
          <span className="text-chart-tooltip-muted">{t('logs.roleLog.tooltip_end')}</span>
          <span className="font-medium text-chart-tooltip-foreground tabular-nums">{ev.end ? formatTime(ev.end) : t('logs.roleLog.tooltip_ongoing')}</span>
        </div>
      </div>
    </div>
  );
};


  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('role') && log.source !== 'admin',
    selectedTags,
    reducer: (filteredLogs) => {
      const users = {};
      const roles = {};
      const globalEvs = [];

      filteredLogs.forEach(log => {
        const type = log.event_type;
        const rawRoleId = log.role_id || log.channel_id;
        let roleId = log.role_name ? log.role_name : (rawRoleId && rawRoleId.match(/^\d+$/) ? t('logs.roleLog.role_mention', { mention: `<@&${rawRoleId}>` }) : (rawRoleId || log.details || t('logs.roleLog.unknown_role')));
        if (typeof roleId === 'string') {
           roleId = roleId.replace(/^(Rol Eklendi:|Rol Alındı:|Rol Eklendi|Rol Alındı)\s*/i, '').trim();
        }

        const uId = log.user_id || t('logs.roleLog.unknown_user');
        const uName = log.username || uId;

        globalEvs.push({ ...log, roleId });

        // User grouping
        if (!users[uId]) users[uId] = { id: uId, name: uName, avatar_url: log.avatar_url, roles: {} };
        if (!users[uId].roles[roleId]) users[uId].roles[roleId] = { id: roleId, sessions: [] };

        const userRole = users[uId].roles[roleId];
        if (type.includes('add') || type.includes('give')) {
           userRole.sessions.push({ start: log.ts, end: null });
        } else if (type.includes('remove') || type.includes('take')) {
           const activeSession = userRole.sessions.find(s => !s.end);
           if (activeSession) activeSession.end = log.ts;
        }

        // Role grouping
        if (!roles[roleId]) roles[roleId] = { id: roleId, users: {} };
        if (!roles[roleId].users[uId]) roles[roleId].users[uId] = { id: uId, name: uName, avatar_url: log.avatar_url, sessions: [] };

        const roleUser = roles[roleId].users[uId];
        if (type.includes('add') || type.includes('give')) {
           roleUser.sessions.push({ start: log.ts, end: null });
        } else if (type.includes('remove') || type.includes('take')) {
           const activeSession = roleUser.sessions.find(s => !s.end);
           if (activeSession) activeSession.end = log.ts;
        }
      });

      return { userParsed: users, roleParsed: roles, globalParsed: globalEvs };
    }
  });

  const hasAnyData = parsed.globalParsed.length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const tabs = (
    <div style={{ display: 'flex', background: '#eef3dd', borderRadius: '8px', padding: '4px' }}>
      <button
        onClick={() => setActiveTab('user')}
        style={{ padding: '6px 16px', background: activeTab === 'user' ? 'var(--accent)' : 'transparent', color: 'var(--text-primary)', border: 'none', borderRadius: '6px', cursor: 'pointer', transition: '0.2s' }}>
        {t('logs.roleLog.tab_user')}
      </button>
      <button
        onClick={() => setActiveTab('role')}
        style={{ padding: '6px 16px', background: activeTab === 'role' ? 'var(--accent)' : 'transparent', color: 'var(--text-primary)', border: 'none', borderRadius: '6px', cursor: 'pointer', transition: '0.2s' }}>
        {t('logs.roleLog.tab_role')}
      </button>
      <button
        onClick={() => setActiveTab('global')}
        style={{ padding: '6px 16px', background: activeTab === 'global' ? 'var(--accent)' : 'transparent', color: 'var(--text-primary)', border: 'none', borderRadius: '6px', cursor: 'pointer', transition: '0.2s' }}>
        {t('logs.roleLog.tab_global')}
      </button>
    </div>
  );

  const globalRowsByKey = {};
  parsed.globalParsed.forEach((ev) => {
    const key = ev.username || ev.user_id || t('logs.roleLog.unknown_user');
    if (!globalRowsByKey[key]) globalRowsByKey[key] = { id: key, name: key, description: ev.roleId, segments: [], userId: ev.user_id, avatarUrl: ev.avatar_url };
    const isAdd = ev.event_type.includes('add') || ev.event_type.includes('give');
    globalRowsByKey[key].segments.push(pointSegment(ev.ts, isAdd ? 'role_add' : 'role_remove', ev, span));
  });

  return (
    <LogPageLayout
      title={t('logs.roleLog.title')}
      subtitle={t('logs.roleLog.subtitle')}
      icon={<Tag />}
      iconColor="var(--accent)"
      eventOptions={null}
      selectedEvents={null}
      setSelectedEvents={null}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.roleLog.empty')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
      headerRight={tabs}
    >
        {activeTab === 'user' && Object.values(parsed.userParsed).map(user => (
          <div key={user.id} style={{ marginBottom: '30px', background: 'rgba(17,21,8,0.02)', padding: '16px', borderRadius: '12px' }}>
             <div
               style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px', cursor: 'pointer', transition: 'opacity 0.2s' }}
               onClick={() => onUserClick && onUserClick({ id: user.id, name: user.name, avatar_url: user.avatar_url })}
               onMouseOver={(e) => e.currentTarget.style.opacity = '0.8'}
               onMouseOut={(e) => e.currentTarget.style.opacity = '1'}
             >
                <UserAvatar src={user.avatar_url} userId={user.id} size={32} alt={t('logs.roleLog.chart_user')} />
               <h3 style={{ fontSize: '1.1rem', color: 'var(--text-primary)', margin: 0 }}>{user.name}</h3>
             </div>
             <LogGanttChart
               title={t('logs.roleLog.chart_role')}
               rows={Object.values(user.roles).map(role => ({
                 id: role.id,
                 avatarUrl: user.avatar_url,
                 name: role.id.startsWith('<@&') ? t('logs.roleLog.role_mention', { mention: role.id }) : role.id,
                 segments: sessionSegments(role.sessions, { userName: user.name, roleId: role.id }),
               }))}
               config={configFromOptions(EVENT_OPTIONS)}
               viewWindow={viewWindow}
               renderTooltip={sessionTooltip}
             />
          </div>
        ))}

        {activeTab === 'role' && Object.values(parsed.roleParsed).map(role => (
          <div key={role.id} style={{ marginBottom: '30px', background: 'rgba(17,21,8,0.02)', padding: '16px', borderRadius: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
              <Tag size={20} color="var(--accent)" />
              <h4 style={{ color: 'var(--accent)', fontSize: '1.1rem', margin: 0 }}>
                <DiscordMention text={role.id.startsWith('<@&') ? t('logs.roleLog.role_mention', { mention: role.id }) : role.id} />
              </h4>
            </div>
            <LogGanttChart
              title={t('logs.roleLog.chart_user')}
              rows={Object.values(role.users).map(user => ({
                id: user.id,
                name: user.name,
                avatarUrl: user.avatar_url,
                onLabelClick: onUserClick ? () => onUserClick({ id: user.id, name: user.name, avatar_url: user.avatar_url }) : undefined,
                segments: sessionSegments(user.sessions, { userName: user.name, roleId: role.id }),
              }))}
              config={configFromOptions(EVENT_OPTIONS)}
              viewWindow={viewWindow}
              renderTooltip={sessionTooltip}
            />
          </div>
        ))}

        {activeTab === 'global' && (
          <LogGanttChart
            title={t('logs.roleLog.chart_user')}
            rows={Object.values(globalRowsByKey).map((row) => ({
              ...row,
              onLabelClick: onUserClick && row.userId ? () => onUserClick({ id: row.userId, name: row.name, avatar_url: row.avatarUrl }) : undefined,
            }))}
            config={configFromOptions(EVENT_OPTIONS)}
            viewWindow={viewWindow}
            renderTooltip={({ event: ev }) => {
              if (!ev) return null;
              const isAdd = ev.event_type.includes('add') || ev.event_type.includes('give');
              return (
                <div className="min-w-[220px]">
                  <TooltipHeader>{isAdd ? t('logs.roleLog.event_role_added') : t('logs.roleLog.event_role_removed')}</TooltipHeader>
                  <div className="space-y-2 px-3.5 py-3 text-sm">
                    <div className="flex items-center justify-between gap-6">
                      <span className="text-chart-tooltip-muted">{t('logs.roleLog.chart_user')}</span>
                      <span className="font-medium text-chart-tooltip-foreground">{ev.username || ev.user_id || t('logs.roleLog.unknown_user')}</span>
                    </div>
                    <div className="flex items-center justify-between gap-6">
                      <span className="text-chart-tooltip-muted">{t('logs.roleLog.chart_role')}</span>
                      <span className="font-medium text-chart-tooltip-foreground">{ev.roleId}</span>
                    </div>
                    <div className="flex items-center justify-between gap-6">
                      <span className="text-chart-tooltip-muted">{t('logs.roleLog.tooltip_time')}</span>
                      <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                    </div>
                  </div>
                </div>
              );
            }}
          />
        )}
    </LogPageLayout>
  );
};

export default RoleLogPage;
