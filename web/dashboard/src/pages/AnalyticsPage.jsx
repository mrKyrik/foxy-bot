import { useState, useEffect, useContext, useCallback } from 'react';
import { BarChart3, MessageSquare, Users } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';

// GAP G17: community analytics — busiest channels and most active
// members from the same channel_message_stats counters the bot's
// {prefix}analytics command reads. Read-only view.
const AnalyticsPage = () => {
  const { activeGuildId } = useContext(GuildContext);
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
      setLoadError(getRequestError(error, 'Analitik verileri yüklenemedi. Lütfen tekrar deneyin.'));
    }
    setLoading(false);
  }, [activeGuildId]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const cardStyle = { background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' };

  return (
    <div style={{ padding: '24px' }}>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <BarChart3 size={22} /> Topluluk Analitiği
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        Mesaj sayaçlarına göre en yoğun kanallar ve en aktif üyeler. Aynı veriyi Discord içinde
        {' '}<code>{'{prefix}'}analytics</code> komutu da gösterir.
      </p>

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {loading ? (
        <p>Yükleniyor...</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px', alignItems: 'start' }}>
          <div style={cardStyle}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
              <MessageSquare size={18} /> En Yoğun Kanallar
            </h3>
            {data?.top_channels?.length ? (
              <div>
                {data.top_channels.map((entry) => (
                  <div key={entry.channel_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--panel-border)' }}>
                    <span>&lt;#{entry.channel_id}&gt;</span>
                    <span>{Number(entry.total || 0).toLocaleString('tr-TR')} mesaj</span>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>Henüz mesaj sayacı verisi yok.</p>
            )}
          </div>
          <div style={cardStyle}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
              <Users size={18} /> En Aktif Üyeler
            </h3>
            {data?.top_members?.length ? (
              <div>
                {data.top_members.map((entry) => (
                  <div key={entry.user_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--panel-border)' }}>
                    <span>&lt;@{entry.user_id}&gt;</span>
                    <span>{Number(entry.total || 0).toLocaleString('tr-TR')} mesaj</span>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>Henüz üye aktivite verisi yok.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AnalyticsPage;
