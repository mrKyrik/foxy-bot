import { useState, useEffect } from 'react';
import { Users, Activity, Loader, Trash2, UserMinus } from 'lucide-react';
import UserAvatar from './UserAvatar';
import { API_BASE_URL } from '../config';
import { getApiError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

const RoomAdminPanel = ({ channelId }) => {
  const { t } = useLocale();
  const [liveData, setLiveData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [actionError, setActionError] = useState('');
  const [actionStatus, setActionStatus] = useState('');
  const token = localStorage.getItem('kumiho_token');

  const fetchLiveData = async () => {
    setLoading(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await fetch(`${API_BASE_URL}/voice_rooms/${channelId}`, {
        headers: { Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(10000)
       });
      const data = await res.json();
      // Hata alanı varsa (string olsun olmasın) hata say; mesajı shared desen çözer
      if (data?.error ?? data?.detail) {
        setError(getApiError(data, t('pages.roomadmin.connection_error')));
      } else {
        setLiveData(data);
      }
    } catch {
      setError(t('pages.roomadmin.connection_error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
    fetchLiveData();
  }, [channelId]);

  const handleDeleteRoom = async () => {
    if (!window.confirm(t('pages.roomadmin.confirm_delete_room'))) return;
    setActionError('');
    setActionStatus('');
    try {
      const res = await fetch(`${API_BASE_URL}/voice_rooms/${channelId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(10000)
      });
      const data = await res.json();
      if (data.success) {
        setSuccess(t('pages.roomadmin.room_deleted'));
        setError(null);
        setLiveData(null);
      } else {
        setActionError(t('pages.roomadmin.error_message', { error: getApiError(data, t('pages.roomadmin.unknown_error')) }));
      }
    } catch {
      setActionError(t('pages.roomadmin.delete_failed'));
    }
  };

  const handleKickUser = async (userId, userName) => {
    if (!window.confirm(t('pages.roomadmin.confirm_kick_user', { userName }))) return;
    setActionError('');
    setActionStatus('');
    try {
      const res = await fetch(`${API_BASE_URL}/voice_rooms/${channelId}/kick/${userId}`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(10000)
      });
      const data = await res.json();
      if (data.success) {
        setActionStatus(t('pages.roomadmin.user_kicked'));
        fetchLiveData(); // Yenile
      } else {
        setActionError(t('pages.roomadmin.error_message', { error: getApiError(data, t('pages.roomadmin.unknown_error')) }));
      }
    } catch {
      setActionError(t('pages.roomadmin.kick_failed'));
    }
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '16px', color: 'var(--text-secondary)' }}>
        <Loader className="animate-spin" size={16} /> {t('pages.roomadmin.loading_live_data')}
      </div>
    );
  }

  if (error) {
    return (
      <div role="alert" style={{ padding: '16px', color: 'var(--accent-red)', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '8px', border: '1px solid rgba(239, 68, 68, 0.2)', marginTop: '16px' }}>
        ⚠️ {error}
      </div>
    );
  }

  if (success) {
    return (
      <div role="status" aria-live="polite" style={{ padding: '16px', color: 'var(--accent-green)', background: 'rgba(77, 124, 15, 0.1)', borderRadius: '8px', border: '1px solid rgba(77, 124, 15, 0.2)', marginTop: '16px' }}>
        ✅ {success}
      </div>
    );
  }

  if (!liveData) return null;

  return (
    <div style={{ background: '#f2f6e4', borderRadius: '8px', padding: '16px', border: '1px solid rgba(17,21,8,0.05)', marginTop: '16px' }}>
      {actionError && (
        <div role="alert" style={{ padding: '12px', color: 'var(--accent-red)', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '8px', border: '1px solid rgba(239, 68, 68, 0.2)', marginBottom: '16px' }}>{actionError}</div>
      )}
      {actionStatus && (
        <div role="status" aria-live="polite" style={{ padding: '12px', color: 'var(--accent-green)', background: 'rgba(77, 124, 15, 0.1)', borderRadius: '8px', border: '1px solid rgba(77, 124, 15, 0.2)', marginBottom: '16px' }}>{actionStatus}</div>
      )}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', paddingBottom: '12px', borderBottom: '1px solid rgba(17,21,8,0.1)' }}>
        <h4 style={{ margin: 0, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={18} color="var(--color-cyan)" /> {t('pages.roomadmin.live_room_status')}
        </h4>
        <div style={{ display: 'flex', gap: '12px' }}>
            <button 
                onClick={fetchLiveData}
                style={{ background: 'transparent', border: '1px solid rgba(17,21,8,0.2)', color: 'var(--text-secondary)', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer', fontSize: '0.85rem' }}>
                {t('pages.roomadmin.refresh')}
            </button>
            <button 
                onClick={handleDeleteRoom}
                style={{ background: 'var(--accent-red)', border: 'none', color: '#fff', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem', fontWeight: 600 }}>
                <Trash2 size={14} /> {t('pages.roomadmin.force_delete')}
            </button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '16px' }}>
        <div style={{ background: 'rgba(17,21,8,0.03)', padding: '12px', borderRadius: '8px' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '1px' }}>{t('pages.roomadmin.capacity')}</span>
          <div style={{ fontSize: '1.2rem', fontWeight: 600, color: 'var(--text-primary)', marginTop: '4px' }}>
            {liveData.user_limit === 0 ? t('pages.roomadmin.unlimited') : `${liveData.members.length} / ${liveData.user_limit}`}
          </div>
        </div>
        <div style={{ background: 'rgba(17,21,8,0.03)', padding: '12px', borderRadius: '8px' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '1px' }}>{t('pages.roomadmin.audio_quality')}</span>
          <div style={{ fontSize: '1.2rem', fontWeight: 600, color: 'var(--text-primary)', marginTop: '4px' }}>
            {Math.round(liveData.bitrate / 1000)} kbps
          </div>
        </div>
      </div>

      <div>
        <h5 style={{ color: 'var(--text-secondary)', marginBottom: '12px', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Users size={16} /> {t('pages.roomadmin.users_inside', { count: liveData.members.length })}
        </h5>
        
        {liveData.members.length === 0 ? (
          <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem', fontStyle: 'italic' }}>{t('pages.roomadmin.room_empty')}</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {liveData.members.map(m => (
              <div key={m.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(17,21,8,0.05)', padding: '8px 12px', borderRadius: '6px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <UserAvatar src={m.avatar} userId={m.id} size={28} alt={m.name} />
                  <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{m.name}</span>
                </div>
                
                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                  <div style={{ display: 'flex', gap: '8px', fontSize: '1.1rem' }}>
                    {m.video ? '📹' : ''}
                    {m.stream ? '📺' : ''}
                    {m.mute ? '🔇' : ''}
                    {m.deaf ? '🎧' : ''}
                  </div>
                  <button 
                    onClick={() => handleKickUser(m.id, m.name)}
                    style={{ background: 'transparent', border: '1px solid rgba(239, 68, 68, 0.5)', color: 'var(--accent-red)', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.75rem' }}
                    title={t('pages.roomadmin.kick_title')}
                  >
                    <UserMinus size={14} /> {t('pages.roomadmin.kick')}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default RoomAdminPanel;
