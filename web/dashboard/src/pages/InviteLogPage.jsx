import { useContext, useEffect, useState } from 'react';
import { UserPlus } from 'lucide-react';
import axios from 'axios';
import LogPageLayout from '../components/LogPageLayout';
import LogGanttChart, { configFromOptions, pointSegment } from '../components/LogGanttChart';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { Link } from 'react-router-dom';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useLogFilter } from '../hooks/useLogFilter';
import { formatTime } from '../utils/time';
import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { normalizeMembers } from '../components/flowCatalog';
import { resolvedInviteDetailText } from '../utils/memberLabel';

const InviteLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['invite_create', 'invite_use', 'invite_delete']);
  // Davet eden adları best-effort etiket çözümlemesidir: /discord-members
  // listesi (actor picker ile aynı kaynak/normaliser) gelirse "@<ad>",
  // gelmezse metindeki ham <@id> çifti sakin fallback'e iner. Fetch
  // hatası log sayfasını bloklamaz (FlowsPage deseni).
  // flow20 data-map: bu liste yalnızca tooltip'te resolvedInviteDetailText
  // ile kimliği bilinen davet edeni etikete çevirir (id -> ad); üye arama/
  // seçim arayüzü yoktur. Sayfalı moddaki q ad-arama olduğu için buraya
  // yardım etmez (ad bilinmiyor, id biliniyor); offset ile tüm sayfaları
  // yürümek sunucu üst gezginini sayfa başına katlar — bilinçli olarak
  // parametresiz (legacy) çağrı kalır. normalizeMembers iki şekli de
  // (bare liste / {members} sarmalayıcı) kabul eder.
  const { activeGuildId } = useContext(GuildContext);
  const [members, setMembers] = useState([]);
  useEffect(() => {
    if (!activeGuildId) return;
    axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`)
      .then((res) => setMembers(normalizeMembers(res.data)))
      .catch(() => setMembers([]));
  }, [activeGuildId]);
  const { t } = useLocale();
  const EVENT_OPTIONS = [
    { value: 'invite_create', label: t('logs.invite.event_create'), color: 'var(--accent-steel)' },
    { value: 'invite_use', label: t('logs.invite.event_use'), color: 'var(--accent-green)' },
    { value: 'invite_delete', label: t('logs.invite.event_delete'), color: 'var(--accent-red)' }
  ];

  const { parsed } = useLogFilter(logs, {
    typeFilter: (log, type) => type.includes('invite') || type.includes('davet'),
    eventMatcher: (log, type, selected) => selected.includes(type),
    selectedEvents,
    selectedTags
  });

  const hasAnyData = parsed.length > 0;
  const span = viewWindow ? viewWindow[1] - viewWindow[0] : 0;

  const rowsByKey = {};
  parsed.forEach((ev) => {
    const key = ev.channel_name || ev.username || t('logs.invite.general');
    if (!rowsByKey[key]) rowsByKey[key] = { id: key, name: key, description: t('logs.invite.description'), segments: [], userId: ev.user_id, avatarUrl: ev.avatar_url, isUserKey: !ev.channel_name && !!ev.username };
    rowsByKey[key].segments.push(pointSegment(ev.ts, ev.event_type, ev, span));
  });

  return (
    <LogPageLayout
      title={t('logs.invite.title')}
      subtitle={t('logs.invite.subtitle')}
      icon={<UserPlus />}
      iconColor="var(--accent-steel)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage={
        <span>
          {t('logs.invite.subtitle')}{' '}{t('logs.common.empty_dual_cause')}{' '}
          <Link to="/logs/settings#settings-section-log-switches" style={{ color: 'var(--accent-blue)' }}>{t('logs.common.empty_settings_link')}</Link>
        </span>
      }
    >
      <LogGanttChart
        title={t('logs.invite.chart_title')}
        rows={Object.values(rowsByKey).map((row) => ({
          ...row,
          onLabelClick: onUserClick && row.isUserKey && row.userId ? () => onUserClick({ id: row.userId, name: row.name, avatar_url: row.avatarUrl }) : undefined,
        }))}
        config={configFromOptions(EVENT_OPTIONS)}
        viewWindow={viewWindow}
        renderTooltip={({ event: ev }) => {
          if (!ev) return null;
          const isLeave = ev.event_type.includes('leave') || ev.event_type.includes('quit');
          return (
            <div className="min-w-[200px]">
              <TooltipHeader>{isLeave ? t('logs.invite.tooltip_left') : t('logs.invite.tooltip_joined')}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <span className="text-chart-tooltip-muted">{t('logs.common.time')}</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">{formatTime(ev.ts)}</span>
                </div>
                <div className="text-chart-tooltip-foreground" style={{ wordBreak: 'break-word', whiteSpace: 'pre-wrap' }}>
                  {resolvedInviteDetailText(ev, members) || t('logs.invite.tooltip_fallback')}
                </div>
              </div>
            </div>
          );
        }}
      />
    </LogPageLayout>
  );
};

export default InviteLogPage;
