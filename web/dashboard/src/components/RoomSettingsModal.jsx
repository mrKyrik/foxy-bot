import React, { useState, useEffect, useId } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Settings, X, Save, Lock, Unlock, Eye, EyeOff, Users, Headphones } from 'lucide-react';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { getApiError, getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

// Backend GET /voice_settings/{userId} ilk kullanımda (kayıt yoksa) HTTP 200 ile
// {error: "Ayarlar bulunamadı."} döner; bu gerçek boş durumdur, hata değildir.
const NO_SETTINGS_ERROR = 'Ayarlar bulunamadı.';

const RoomSettingsModal = ({ isOpen, onClose, userId, userName }) => {
  const { activeGuildId } = React.useContext(GuildContext);
  const { t } = useLocale();
  const uid = useId().replace(/:/g, '');
  const roomNameId = `${uid}-room-name`;
  const userLimitId = `${uid}-user-limit`;
  const bitrateId = `${uid}-bitrate`;
  const [settings, setSettings] = useState({
    room_name: '',
    user_limit: 0,
    bitrate: 64000,
    is_locked: false,
    is_hidden: false
  });
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const fetchSettings = async () => {
    setError("");
    setLoadError("");
    setLoading(true);
    try {
      const res = await axios.get(`${API_BASE_URL}/voice_settings/${userId}`);
      if (res.data && !res.data.error) {
        setSettings({
          room_name: res.data.room_name || '',
          user_limit: res.data.user_limit || 0,
          bitrate: res.data.bitrate || 64000,
          is_locked: res.data.is_locked || false,
          is_hidden: res.data.is_hidden || false
        });
      } else if (res.data?.error === NO_SETTINGS_ERROR) {
        // Gerçek ilk kullanım: kayıt yok, varsayılanlarla oda oluşturulabilir.
        setSettings({
          room_name: t('pages.roomsettingsmodal.default_room_name', { userName }),
          user_limit: 0,
          bitrate: 64000,
          is_locked: false,
          is_hidden: false
        });
      } else {
        // Gerçek hata (yetkisiz, DB vb.): uydurma varsayılan gösterme ve yazma
        // akışını kilitle; bilinmeyen gerçek ayarlar varsayılanlarla ezilmesin.
        const message = getApiError(res.data, t('pages.roomsettingsmodal.fetch_error'));
        setLoadError(message === 'DB_CONNECTION_FAILED' ? t('pages.roomsettingsmodal.fetch_error') : message);
      }
    } catch (err) {
      console.error("Error fetching room settings", err);
      setLoadError(getRequestError(err, t('pages.roomsettingsmodal.fetch_error')));
    }
    setLoading(false);
  };

  useEffect(() => {
    if (isOpen && userId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchSettings();
    }
  }, [isOpen, userId]);

  // ESC ile kapat (settings-panel-fix; fetch effect'i dashboard-audit deseninde korundu)
  useEffect(() => {
    if (!isOpen) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') onClose && onClose(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  const handleSave = async () => {
    if (loadError) return;
    setError("");
    setSaving(true);
    try {
      const url = activeGuildId 
        ? `${API_BASE_URL}/voice_settings/${userId}?guild_id=${activeGuildId}`
        : `${API_BASE_URL}/voice_settings/${userId}`;
      await axios.patch(url, settings);
      onClose();
    } catch (err) {
      console.error("Error saving room settings", err);
      setError(getRequestError(err, t('pages.roomsettingsmodal.save_error')));
    }
    setSaving(false);
  };

  if (!isOpen) return null;

  return createPortal(
    <AnimatePresence>
      <motion.div
        data-panel="room-settings"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(8px)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 99999
        }}
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.9, y: 20 }}
          animate={{ scale: 1, y: 0 }}
          exit={{ scale: 0.9, y: 20 }}
          transition={{ type: 'spring', damping: 25, stiffness: 300 }}
          style={{
            background: 'rgba(15, 23, 42, 0.9)', border: '1px solid rgba(17,21,8,0.1)',
            borderRadius: '16px', padding: '24px', width: '400px', maxWidth: '90%',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)'
          }}
          onClick={e => e.stopPropagation()}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Settings size={20} color="var(--accent-blue)" />
              {t('pages.roomsettingsmodal.title', { userName })}
            </h2>
            <button onClick={onClose} aria-label={t('common.close_aria')} style={{ background: 'transparent', border: 'none', padding: '4px', cursor: 'pointer', color: 'var(--text-secondary)' }}>
              <X size={20} />
            </button>
          </div>

          {error && (<div style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '16px' }}>{error}</div>)}

          {loading ? (
            <div style={{ textAlign: 'center', padding: '20px', color: 'var(--text-secondary)' }}>{t('common.loading')}</div>
          ) : loadError ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem' }}>{loadError}</div>
              <button
                onClick={fetchSettings}
                style={{
                  width: '100%', padding: '12px', borderRadius: '8px', border: '1px solid rgba(239, 68, 68, 0.3)', cursor: 'pointer',
                  background: 'transparent', color: 'var(--accent-red)', fontWeight: 600
                }}
              >
                {t('pages.roomsettingsmodal.retry')}
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              
              {/* Oda Adı */}
              <div>
                <label htmlFor={roomNameId} style={{ display: 'block', marginBottom: '8px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>{t('pages.roomsettingsmodal.room_name_label')}</label>
                <input
                  id={roomNameId}
                  type="text"
                  value={settings.room_name}
                  onChange={e => setSettings({...settings, room_name: e.target.value})}
                  placeholder={t('pages.roomsettingsmodal.room_name_placeholder')}
                  style={{ width: '100%', padding: '10px 14px', background: '#ffffff', border: '1px solid rgba(17,21,8,0.1)', borderRadius: '8px', color: 'var(--text-primary)', outline: 'none' }}
                />
              </div>

              {/* Kullanıcı Limiti */}
              <div>
                <label htmlFor={userLimitId} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}><Users size={16} /> {t('pages.roomsettingsmodal.user_limit_label')}</span>
                  <span style={{ color: 'var(--accent-blue)' }}>{settings.user_limit === 0 ? t('pages.roomsettingsmodal.unlimited') : settings.user_limit}</span>
                </label>
                <input
                  id={userLimitId}
                  type="range"
                  min="0" max="99"
                  value={settings.user_limit}
                  onChange={e => setSettings({...settings, user_limit: parseInt(e.target.value)})}
                  style={{ width: '100%', accentColor: 'var(--accent-blue)' }}
                />
              </div>

              {/* Bitrate */}
              <div>
                <label htmlFor={bitrateId} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}><Headphones size={16} /> {t('pages.roomsettingsmodal.bitrate_label')}</span>
                  <span style={{ color: 'var(--accent-purple)' }}>{Math.round(settings.bitrate / 1000)} kbps</span>
                </label>
                <input
                  id={bitrateId}
                  type="range"
                  min="8000" max="96000" step="1000"
                  value={settings.bitrate}
                  onChange={e => setSettings({...settings, bitrate: parseInt(e.target.value)})}
                  style={{ width: '100%', accentColor: 'var(--accent-purple)' }}
                />
              </div>

              {/* Toggles */}
              <div style={{ display: 'flex', gap: '12px' }}>
                <button
                  aria-pressed={settings.is_locked}
                  onClick={() => setSettings({...settings, is_locked: !settings.is_locked})}
                  style={{
                    flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
                    padding: '12px', borderRadius: '8px', border: 'none', cursor: 'pointer',
                    background: settings.is_locked ? 'rgba(244, 63, 94, 0.2)' : 'rgba(17,21,8,0.05)',
                    color: settings.is_locked ? 'var(--accent-red)' : 'var(--text-secondary)',
                    transition: 'all 0.2s'
                  }}
                >
                  {settings.is_locked ? <Lock size={18} /> : <Unlock size={18} />}
                  {settings.is_locked ? t('pages.roomsettingsmodal.locked') : t('pages.roomsettingsmodal.open')}
                </button>

                <button
                  aria-pressed={settings.is_hidden}
                  onClick={() => setSettings({...settings, is_hidden: !settings.is_hidden})}
                  style={{
                    flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
                    padding: '12px', borderRadius: '8px', border: 'none', cursor: 'pointer',
                    background: settings.is_hidden ? 'rgba(59, 130, 246, 0.2)' : 'rgba(17,21,8,0.05)',
                    color: settings.is_hidden ? 'var(--accent-blue)' : 'var(--text-secondary)',
                    transition: 'all 0.2s'
                  }}
                >
                  {settings.is_hidden ? <EyeOff size={18} /> : <Eye size={18} />}
                  {settings.is_hidden ? t('pages.roomsettingsmodal.hidden') : t('pages.roomsettingsmodal.visible')}
                </button>
              </div>

              {/* Save Button */}
              <button
                onClick={handleSave}
                disabled={saving || !!loadError}
                style={{
                  width: '100%', padding: '12px', borderRadius: '8px', border: 'none', cursor: 'pointer',
                  background: 'var(--color-cyan)', color: '#000', fontWeight: 600,
                  display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
                  marginTop: '12px', opacity: saving ? 0.7 : 1
                }}
              >
                <Save size={18} />
                {saving ? t('common.saving') : t('pages.roomsettingsmodal.save_settings')}
              </button>

            </div>
          )}
        </motion.div>
      </motion.div>
    </AnimatePresence>,
    document.body
  );
};

export default RoomSettingsModal;
