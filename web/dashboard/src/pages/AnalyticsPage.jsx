import { useState, useEffect, useContext, useCallback } from 'react';
import { BarChart3, MessageSquare, Users } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

// GAP G17: community analytics — busiest channels and most active
// members from the same channel_message_stats counters the bot's
// {prefix}analytics command reads. Read-only view.
const AnalyticsPage = () => {
  const { activeGuildId } = useContext(GuildContext);
  const { t, locale } = useLocale();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_BASE_URL}/analytics/${activeGuildId}?limit=10`);
      setData(res.data);
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.analytics.error_load')));
    }
    setLoading(false);
  }, [activeGuildId, t]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const cardStyle = { background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' };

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
            {data?.top_channels?.length ? (
              <div>
                {data.top_channels.map((entry) => (
                  <div key={entry.channel_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--panel-border)' }}>
                    <span>&lt;#{entry.channel_id}&gt;</span>
                    <span>{t('pages.analytics.messages_count', { count: Number(entry.total || 0).toLocaleString(locale) })}</span>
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
            {data?.top_members?.length ? (
              <div>
                {data.top_members.map((entry) => (
                  <div key={entry.user_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--panel-border)' }}>
                    <span>&lt;@{entry.user_id}&gt;</span>
                    <span>{t('pages.analytics.messages_count', { count: Number(entry.total || 0).toLocaleString(locale) })}</span>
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
