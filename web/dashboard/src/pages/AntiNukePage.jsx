import { useState, useEffect, useContext, useCallback } from 'react';
import { ShieldAlert, Lock } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';

// GAP-B2/G7R: anti-nuke panic lock settings. Bot tarafında bu ayarlar
// yalnızca sunucu sahibine açıktır (/anti-nuke komutları); API de aynı
// tavanı owner-only uygular. Panic kilidi açma/kapama (/panic-lock,
// /panic-unlock) canlı bot eylemidir — bu sayfada kilit durumu yalnızca
// görüntülenir, dashboard botu baypas etmez.
const AntiNukePage = () => {
  const { activeGuildId, guildPermission } = useContext(GuildContext);
  const isOwner = guildPermission === 'owner';
  const [form, setForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [saveError, setSaveError] = useState('');
  const [saved, setSaved] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_BASE_URL}/settings/anti-nuke/${activeGuildId}`);
      setForm(res.data);
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, 'Anti-nuke ayarları yüklenemedi. Lütfen tekrar deneyin.'));
    }
    setLoading(false);
  }, [activeGuildId]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const set = (field, value) => setForm({ ...form, [field]: value });

  const handleSave = async (e) => {
    e.preventDefault();
    setSaveError('');
    setSaved(false);
    try {
      const payload = {
        enabled: Boolean(form.enabled),
        mode: form.mode,
        window_seconds: parseInt(form.window_seconds, 10) || 0,
        ban_threshold: parseInt(form.ban_threshold, 10) || 0,
        kick_threshold: parseInt(form.kick_threshold, 10) || 0,
        role_threshold: parseInt(form.role_threshold, 10) || 0,
        channel_delete_threshold: parseInt(form.channel_delete_threshold, 10) || 0,
      };
      const res = await axios.post(`${API_BASE_URL}/settings/anti-nuke/${activeGuildId}`, payload);
      setForm(res.data);
      setSaved(true);
    } catch (error) {
      setSaveError(getRequestError(error, 'Anti-nuke ayarları kaydedilemedi. Lütfen tekrar deneyin.'));
    }
  };

  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const labelStyle = { display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 };

  if (loading) return <div style={{ padding: '24px' }}><p>Yükleniyor...</p></div>;

  return (
    <div style={{ padding: '24px' }}>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <ShieldAlert size={22} /> Anti-Nuke Koruması
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        Bir yönetici kısa sürede çok sayıda yasaklama/kick/rol/kanal silme yaparsa sunucu panik kilidine girer.
        Bu ayarlar bot tarafındaki <code>/anti-nuke</code> komutlarıyla aynıdır ve yalnızca sunucu sahibine açıktır.
      </p>

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {saveError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{saveError}</div>}
      {saved && <div style={{ color: '#16a34a', marginBottom: '12px' }}>Ayarlar kaydedildi.</div>}

      {form?.locked && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', border: '1px solid #dc2626', borderRadius: '12px', padding: '14px 16px', marginBottom: '20px', color: '#dc2626' }}>
          <Lock size={18} />
          <span>
            Sunucu şu an panik kilitli{form.locked_by ? ` (kilitleyen: ${form.locked_by})` : ''}.
            Kilidi kaldırmak için Discord içinde <code>/panic-unlock</code> kullanın.
          </span>
        </div>
      )}

      {!isOwner && (
        <p style={{ color: 'var(--text-muted)', marginBottom: '16px' }}>
          Ayarları değiştirmek için sunucu sahibi olmalısınız (bot tarafındaki <code>/anti-nuke</code> kuralıyla aynı).
        </p>
      )}

      {form && (
        <form onSubmit={handleSave} style={{ display: 'grid', gap: '14px', maxWidth: '560px' }}>
          <label style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <input type="checkbox" checked={Boolean(form.enabled)} disabled={!isOwner} onChange={(e) => set('enabled', e.target.checked)} />
            Koruma etkin
          </label>
          <div>
            <label style={labelStyle} htmlFor="antinuke-mode">Kilit modu</label>
            <select id="antinuke-mode" style={inputStyle} value={form.mode} disabled={!isOwner} onChange={(e) => set('mode', e.target.value)}>
              <option value="stop_actions">Bot komutlarını durdur</option>
              <option value="strip_admin">Botun yönetici yetkisini al</option>
            </select>
          </div>
          <div>
            <label style={labelStyle} htmlFor="antinuke-window">Pencere (saniye, 10-3600)</label>
            <input id="antinuke-window" style={inputStyle} type="number" min="10" max="3600" value={form.window_seconds} disabled={!isOwner} onChange={(e) => set('window_seconds', e.target.value)} />
          </div>
          <div>
            <label style={labelStyle} htmlFor="antinuke-ban">Yasaklama eşiği (0 = kapalı)</label>
            <input id="antinuke-ban" style={inputStyle} type="number" min="0" max="100" value={form.ban_threshold} disabled={!isOwner} onChange={(e) => set('ban_threshold', e.target.value)} />
          </div>
          <div>
            <label style={labelStyle} htmlFor="antinuke-kick">Kick eşiği (0 = kapalı)</label>
            <input id="antinuke-kick" style={inputStyle} type="number" min="0" max="100" value={form.kick_threshold} disabled={!isOwner} onChange={(e) => set('kick_threshold', e.target.value)} />
          </div>
          <div>
            <label style={labelStyle} htmlFor="antinuke-role">Rol değişikliği eşiği (0 = kapalı)</label>
            <input id="antinuke-role" style={inputStyle} type="number" min="0" max="100" value={form.role_threshold} disabled={!isOwner} onChange={(e) => set('role_threshold', e.target.value)} />
          </div>
          <div>
            <label style={labelStyle} htmlFor="antinuke-channel">Kanal silme eşiği (0 = kapalı)</label>
            <input id="antinuke-channel" style={inputStyle} type="number" min="0" max="100" value={form.channel_delete_threshold} disabled={!isOwner} onChange={(e) => set('channel_delete_threshold', e.target.value)} />
          </div>
          {isOwner && (
            <button type="submit" style={{ padding: '10px 18px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer', justifyContent: 'center' }}>
              Kaydet
            </button>
          )}
        </form>
      )}
    </div>
  );
};

export default AntiNukePage;
