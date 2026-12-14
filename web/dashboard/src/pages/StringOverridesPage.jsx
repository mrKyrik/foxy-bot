import { useState, useEffect, useContext, useCallback } from 'react';
import { Type, Trash2 } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';

// GAP G16: per-guild overrides for the curated welcome/onboarding
// strings (core/string_overrides.OVERRIDABLE_KEYS). Blank text falls
// back to the locale default. The same overrides are manageable in
// Discord via Welcome -> Custom texts.
const StringOverridesPage = () => {
  const { activeGuildId, guildPermission } = useContext(GuildContext);
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const [keys, setKeys] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [saveError, setSaveError] = useState('');
  const [savedKey, setSavedKey] = useState('');

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_BASE_URL}/string-overrides/${activeGuildId}`);
      setKeys(res.data.keys || []);
      const initial = {};
      (res.data.keys || []).forEach((entry) => { initial[entry.key] = entry.text || ''; });
      setDrafts(initial);
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, 'Özel metinler yüklenemedi. Lütfen tekrar deneyin.'));
    }
    setLoading(false);
  }, [activeGuildId]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const handleSave = async (key) => {
    setSaveError('');
    setSavedKey('');
    try {
      await axios.post(`${API_BASE_URL}/string-overrides/${activeGuildId}`, { key, text: drafts[key] || '' });
      setSavedKey(key);
      await fetchData();
    } catch (error) {
      setSaveError(getRequestError(error, 'Özel metin kaydedilemedi. Lütfen tekrar deneyin.'));
    }
  };

  const handleDelete = async (key) => {
    setSaveError('');
    try {
      await axios.delete(`${API_BASE_URL}/string-overrides/${activeGuildId}/${key}`);
      await fetchData();
    } catch (error) {
      setSaveError(getRequestError(error, 'Özel metin sıfırlanamadı. Lütfen tekrar deneyin.'));
    }
  };

  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const buttonStyle = { padding: '8px 14px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' };
  const ghostStyle = { padding: '8px 14px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'none', color: '#dc2626', cursor: 'pointer' };

  return (
    <div style={{ padding: '24px' }}>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Type size={22} /> Özel Metinler
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        Karşılama ve tanıtım metinlerini sunucunuza özel değiştirin. Boş bırakılan metin varsayılan dile döner.
        Aynı ayarları Discord içinde <code>Welcome -&gt; Custom texts</code> adımından da yapabilirsiniz.
      </p>

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {saveError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{saveError}</div>}

      {loading ? (
        <p>Yükleniyor...</p>
      ) : keys.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>Bu sunucu için düzenlenebilir özel metin yok.</p>
      ) : (
        <div style={{ display: 'grid', gap: '16px', maxWidth: '760px' }}>
          {keys.map((entry) => (
            <div key={entry.key} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
                <strong><code>{entry.key}</code></strong>
                {savedKey === entry.key && <span style={{ color: '#16a34a', fontSize: '13px' }}>Kaydedildi</span>}
              </div>
              <textarea
                style={{ ...inputStyle, marginTop: '10px', resize: 'vertical' }}
                rows={3}
                value={drafts[entry.key] || ''}
                disabled={!canWrite}
                onChange={(e) => setDrafts({ ...drafts, [entry.key]: e.target.value })}
                placeholder="(varsayılan metin)"
              />
              {canWrite && (
                <div style={{ display: 'flex', gap: '8px', marginTop: '10px' }}>
                  <button style={buttonStyle} onClick={() => handleSave(entry.key)}>Kaydet</button>
                  <button style={ghostStyle} onClick={() => handleDelete(entry.key)} title="Özel metni sil, varsayılana dön">
                    <Trash2 size={14} /> Sıfırla
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
      {!canWrite && <p style={{ color: 'var(--text-muted)', marginTop: '12px' }}>Metinleri değiştirmek için yazma yetkiniz olmalı.</p>}
    </div>
  );
};

export default StringOverridesPage;
