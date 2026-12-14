import { useState, useEffect, useContext, useCallback } from 'react';
import { Ticket, Lightbulb } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';

// GAP G9R ticket depth (rating / reminder / autoclose) + GAP-B1
// suggestion channels. Bot counterparts: ticket rating/reminder/
// autoclose commands and suggest channel/logchannel. Suggestion
// writes are owner-only here too, mirroring kumiho_check("owner");
// ticket depth writes use panel write like the other ticket settings.
const TicketDepthPage = () => {
  const { activeGuildId, guildPermission } = useContext(GuildContext);
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const isOwner = guildPermission === 'owner';
  const [depth, setDepth] = useState(null);
  const [suggestions, setSuggestions] = useState({ channel_id: '', log_channel_id: '' });
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [saveError, setSaveError] = useState('');
  const [saved, setSaved] = useState('');

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [depthRes, suggRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/settings/ticket-depth/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/settings/suggestions/${activeGuildId}`),
      ]);
      setDepth(depthRes.data);
      setSuggestions({
        channel_id: suggRes.data.channel_id || '',
        log_channel_id: suggRes.data.log_channel_id || '',
      });
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, 'Ayarlar yüklenemedi. Lütfen tekrar deneyin.'));
    }
    setLoading(false);
  }, [activeGuildId]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const handleDepthSave = async (e) => {
    e.preventDefault();
    setSaveError('');
    setSaved('');
    try {
      await axios.post(`${API_BASE_URL}/settings/ticket-depth/${activeGuildId}`, {
        rating_enabled: Boolean(depth.rating_enabled),
        reminder_hours: parseInt(depth.reminder_hours, 10) || 0,
        autoclose_hours: parseInt(depth.autoclose_hours, 10) || 0,
        autoclose_grace_hours: parseInt(depth.autoclose_grace_hours, 10) || 0,
      });
      setSaved('depth');
    } catch (error) {
      setSaveError(getRequestError(error, 'Destek ayarları kaydedilemedi. Lütfen tekrar deneyin.'));
    }
  };

  const handleSuggestionSave = async (e) => {
    e.preventDefault();
    setSaveError('');
    setSaved('');
    try {
      await axios.post(`${API_BASE_URL}/settings/suggestions/${activeGuildId}`, {
        channel_id: suggestions.channel_id || '',
        log_channel_id: suggestions.log_channel_id || '',
      });
      setSaved('suggestions');
    } catch (error) {
      setSaveError(getRequestError(error, 'Öneri ayarları kaydedilemedi. Lütfen tekrar deneyin.'));
    }
  };

  const setDepthField = (field, value) => setDepth({ ...depth, [field]: value });
  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const labelStyle = { display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 };
  const buttonStyle = { padding: '10px 18px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' };
  const cardStyle = { background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '20px', marginBottom: '24px' };

  if (loading) return <div style={{ padding: '24px' }}><p>Yükleniyor...</p></div>;

  return (
    <div style={{ padding: '24px' }}>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Ticket size={22} /> Destek ve Öneriler
      </h2>
      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {saveError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{saveError}</div>}

      {depth && (
        <form onSubmit={handleDepthSave} style={cardStyle}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
            <Ticket size={18} /> Destek Derinliği
          </h3>
          <p style={{ color: 'var(--text-muted)' }}>
            Bot tarafındaki <code>ticket rating/reminder/autoclose</code> ayarlarıyla aynıdır. Saatler 0-8760 arasıdır; 0 kapatır.
          </p>
          {saved === 'depth' && <div style={{ color: '#16a34a', marginBottom: '12px' }}>Destek ayarları kaydedildi.</div>}
          <div style={{ display: 'grid', gap: '12px', maxWidth: '480px' }}>
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <input type="checkbox" checked={Boolean(depth.rating_enabled)} disabled={!canWrite} onChange={(e) => setDepthField('rating_enabled', e.target.checked)} />
              Kapanışta puanlama sor (rating)
            </label>
            <div>
              <label style={labelStyle} htmlFor="ticket-reminder">Hatırlatma aralığı (saat, 0 = kapalı)</label>
              <input id="ticket-reminder" style={inputStyle} type="number" min="0" max="8760" value={depth.reminder_hours} disabled={!canWrite} onChange={(e) => setDepthField('reminder_hours', e.target.value)} />
            </div>
            <div>
              <label style={labelStyle} htmlFor="ticket-autoclose">Otomatik kapatma (saat, 0 = kapalı)</label>
              <input id="ticket-autoclose" style={inputStyle} type="number" min="0" max="8760" value={depth.autoclose_hours} disabled={!canWrite} onChange={(e) => setDepthField('autoclose_hours', e.target.value)} />
            </div>
            <div>
              <label style={labelStyle} htmlFor="ticket-grace">Kapatma uyarısı sonrası süre (saat)</label>
              <input id="ticket-grace" style={inputStyle} type="number" min="0" max="8760" value={depth.autoclose_grace_hours} disabled={!canWrite} onChange={(e) => setDepthField('autoclose_grace_hours', e.target.value)} />
            </div>
            {canWrite && <button type="submit" style={buttonStyle}>Kaydet</button>}
          </div>
        </form>
      )}

      <form onSubmit={handleSuggestionSave} style={cardStyle}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
          <Lightbulb size={18} /> Öneri Kanalları
        </h3>
        <p style={{ color: 'var(--text-muted)' }}>
          Bot tarafındaki <code>suggest channel</code> ve <code>suggest logchannel</code> ayarlarıyla aynıdır.
          Değiştirmek için sunucu sahibi olmalısınız. Kanal kimlikleri boş bırakılırsa ayar temizlenir.
        </p>
        {saved === 'suggestions' && <div style={{ color: '#16a34a', marginBottom: '12px' }}>Öneri ayarları kaydedildi.</div>}
        <div style={{ display: 'grid', gap: '12px', maxWidth: '480px' }}>
          <div>
            <label style={labelStyle} htmlFor="suggest-channel">Öneri kanalı kimliği</label>
            <input id="suggest-channel" style={inputStyle} value={suggestions.channel_id} disabled={!isOwner} onChange={(e) => setSuggestions({ ...suggestions, channel_id: e.target.value })} placeholder="örn. 123456789012345678" />
          </div>
          <div>
            <label style={labelStyle} htmlFor="suggest-log">Öneri karar günlüğü kanalı kimliği</label>
            <input id="suggest-log" style={inputStyle} value={suggestions.log_channel_id} disabled={!isOwner} onChange={(e) => setSuggestions({ ...suggestions, log_channel_id: e.target.value })} placeholder="örn. 123456789012345678" />
          </div>
          {isOwner && <button type="submit" style={buttonStyle}>Kaydet</button>}
        </div>
      </form>
    </div>
  );
};

export default TicketDepthPage;
