import { useState, useEffect, useContext, useCallback } from 'react';
import { BarChart3, MessageSquare, Users } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { analyticsChannelLabel, analyticsMemberLabel } from '../utils/analyticsLabels';
import { normalizeMembers } from '../components/flowCatalog';
import { parseTimestamp } from '../utils/time';
import { useLocale } from '../i18n/LocaleContext.jsx';

// GAP G17: community analytics — busiest channels and most active
// members from the same channel_message_stats counters the bot's
// {prefix}analytics command reads. Read-only view.
const AnalyticsPage = () => {
  const { activeGuildId, channelMap } = useContext(GuildContext);
  const { t, locale } = useLocale();
  const [data, setData] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const fetchData = useCallback(async () => {
    setLoading(true);
    // Names are best-effort label resolution only: channels come from
    // GuildContext.channelMap, members from the same /discord-members
    // list the actor picker normalises. A failed member fetch must
    // never block or error the analytics payload itself.
    // flow20 data-map: members here only resolve top_members user_ids
    // to labels by id (analyticsMemberLabel); there is no member
    // search/select UI on this page. Paged-mode q is a name search and
    // cannot help (the name is what is missing, only the id is known),
    // and offset-walking every page would multiply the server-side
    // upstream walk per request for a cosmetic label — so this call
    // deliberately stays the bare legacy list. normalizeMembers accepts
    // both shapes (bare list / {members} envelope) if that ever changes.
    const [res, membersRes] = await Promise.allSettled([
      axios.get(`${API_BASE_URL}/analytics/${activeGuildId}?limit=10`),
      axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`),
    ]);
    if (res.status === 'fulfilled') {
      setData(res.value.data);
      setLoadError('');
    } else {
      setLoadError(getRequestError(res.reason, t('pages.analytics.error_load')));
    }
    setMembers(membersRes.status === 'fulfilled' ? normalizeMembers(membersRes.value.data) : []);
    setLoading(false);
  }, [activeGuildId, t]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const cardStyle = { background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' };
  const captionStyle = { color: 'var(--text-muted)', fontSize: '0.82rem', margin: '0 0 10px' };

  // P27-3: MAX(updated_at) already arrives as last_active in the
  // payload but was never rendered, so a years-silent member could
  // headline "most active" unexplained. Relative buckets reuse the
  // overview.* keys; older than 30d falls back to a locale date.
  const formatLastActive = (ts) => {
    const ms = parseTimestamp(ts);
    if (!ms) return '';
    const diff = Date.now() - ms;
    const m = Math.floor(diff / 60000);
    let when;
    if (m < 1) when = t('overview.just_now');
    else if (m < 60) when = t('overview.minutes_ago', { minutes: m });
    else if (m < 60 * 24) when = t('overview.hours_ago', { hours: Math.floor(m / 60) });
    else if (m < 60 * 24 * 30) when = t('overview.days_ago', { days: Math.floor(m / (60 * 24)) });
    else when = new Date(ms).toLocaleDateString(locale);
    return t('pages.analytics.last_active', { when });
  };

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('pages.analytics.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <BarChart3 size={22} /> {t('pages.analytics.title')}
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        {t('pages.analytics.desc_before')}
        <code>{'{prefix}'}analytics</code>
        {t('pages.analytics.desc_after')}
      </p>

      {loadError && <div style={{ color: '#b91c1c', marginBottom: '12px' }}>{loadError}</div>}
      {loading ? (
        <p>{t('common.loading')}</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px', alignItems: 'start' }}>
          <div style={cardStyle}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
              <MessageSquare size={18} /> {t('pages.analytics.top_channels_title')}
            </h3>
            <p style={captionStyle}>{t('pages.analytics.top_channels_subtitle')}</p>
            {data?.top_channels?.length ? (
              <div>
                {data.top_channels.map((entry) => (
                  <div key={entry.channel_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--panel-border)' }}>
                    <span title={String(entry.channel_id)}>{analyticsChannelLabel(entry, channelMap)}</span>
                    <span title={t('pages.analytics.messages_total_note')}>{t('pages.analytics.messages_count', { count: Number(entry.total || 0).toLocaleString(locale) })}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>{t('pages.analytics.empty_channels')}</p>
            )}
          </div>
          <div style={cardStyle}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
              <Users size={18} /> {t('pages.analytics.top_members_title')}
            </h3>
            <p style={captionStyle}>{t('pages.analytics.top_members_subtitle')}</p>
            {data?.top_members?.length ? (
              <div>
                {data.top_members.map((entry) => (
                  <div key={entry.user_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--panel-border)' }}>
                    <span style={{ display: 'flex', flexDirection: 'column' }}>
                      <span title={String(entry.user_id)}>{analyticsMemberLabel(entry, members)}</span>
                      {entry.last_active && formatLastActive(entry.last_active) && (
                        <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }} title={String(entry.last_active)}>{formatLastActive(entry.last_active)}</span>
                      )}
                    </span>
                    <span title={t('pages.analytics.messages_total_note')}>{t('pages.analytics.messages_count', { count: Number(entry.total || 0).toLocaleString(locale) })}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>{t('pages.analytics.empty_members')}</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AnalyticsPage;
