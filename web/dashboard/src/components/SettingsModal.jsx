import { useState, useEffect } from 'react';
import axios from 'axios';
import { X, Settings, Shield, Server, Video, Ticket } from 'lucide-react';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useModalDialog } from '../hooks/useModalDialog';

const getSettingsMap = (t) => [
  {
    category: t('pages.settingsmodal.category_message_logs'),
    icon: <Settings size={18} color="var(--accent-steel)" />,
    items: [
      { id: "msg_delete_on", label: t('pages.settingsmodal.msg_delete_on_label'), desc: t('pages.settingsmodal.msg_delete_on_desc') },
      { id: "msg_edit_on", label: t('pages.settingsmodal.msg_edit_on_label'), desc: t('pages.settingsmodal.msg_edit_on_desc') }
    ]
  },
  {
    category: t('pages.settingsmodal.category_voice_logs'),
    icon: <Video size={18} color="var(--accent-green)" />,
    items: [
      { id: "ses_join_on", label: t('pages.settingsmodal.ses_join_on_label'), desc: t('pages.settingsmodal.ses_join_on_desc') },
      { id: "ses_leave_on", label: t('pages.settingsmodal.ses_leave_on_label'), desc: t('pages.settingsmodal.ses_leave_on_desc') },
      { id: "ses_change_on", label: t('pages.settingsmodal.ses_change_on_label'), desc: t('pages.settingsmodal.ses_change_on_desc') },
      { id: "ses_stream_on", label: t('pages.settingsmodal.ses_stream_on_label'), desc: t('pages.settingsmodal.ses_stream_on_desc') }
    ]
  },
  {
    category: t('pages.settingsmodal.category_moderator_logs'),
    icon: <Shield size={18} color="var(--accent-red)" />,
    items: [
      { id: "mod_role_on", label: t('pages.settingsmodal.mod_role_on_label'), desc: t('pages.settingsmodal.mod_role_on_desc') },
      { id: "mod_channel_on", label: t('pages.settingsmodal.mod_channel_on_label'), desc: t('pages.settingsmodal.mod_channel_on_desc') },
      { id: "mod_msg_on", label: t('pages.settingsmodal.mod_msg_on_label'), desc: t('pages.settingsmodal.mod_msg_on_desc') }
    ]
  },
  {
    category: t('pages.settingsmodal.category_server_logs'),
    icon: <Server size={18} color="var(--accent)" />,
    items: [
      { id: "srv_update_on", label: t('pages.settingsmodal.srv_update_on_label'), desc: t('pages.settingsmodal.srv_update_on_desc') },
      { id: "srv_emoji_on", label: t('pages.settingsmodal.srv_emoji_on_label'), desc: t('pages.settingsmodal.srv_emoji_on_desc') },
      { id: "srv_role_on", label: t('pages.settingsmodal.srv_role_on_label'), desc: t('pages.settingsmodal.srv_role_on_desc') },
      { id: "srv_perm_on", label: t('pages.settingsmodal.srv_perm_on_label'), desc: t('pages.settingsmodal.srv_perm_on_desc') }
    ]
  },
  {
    category: t('pages.settingsmodal.category_invite_and_application'),
    icon: <Ticket size={18} color="var(--accent-yellow)" />,
    items: [
      { id: "invite_use_on", label: t('pages.settingsmodal.invite_use_on_label'), desc: t('pages.settingsmodal.invite_use_on_desc') },
      { id: "app_accept_on", label: t('pages.settingsmodal.app_accept_on_label'), desc: t('pages.settingsmodal.app_accept_on_desc') },
      { id: "app_reject_on", label: t('pages.settingsmodal.app_reject_on_label'), desc: t('pages.settingsmodal.app_reject_on_desc') }
    ]
  },
  {
    category: t('pages.settingsmodal.category_other_settings'),
    icon: <Settings size={18} color="var(--accent-purple)" />,
    items: [
      { id: "ticket_on", label: t('pages.settingsmodal.ticket_on_label'), desc: t('pages.settingsmodal.ticket_on_desc') },
      { id: "role_add_on", label: t('pages.settingsmodal.role_add_on_label'), desc: t('pages.settingsmodal.role_add_on_desc') },
      { id: "role_remove_on", label: t('pages.settingsmodal.role_remove_on_label'), desc: t('pages.settingsmodal.role_remove_on_desc') }
    ]
  }
];

const SettingsModal = ({ isOpen, onClose, guildId }) => {
  const { t } = useLocale();
  const SETTINGS_MAP = getSettingsMap(t);
  const [settings, setSettings] = useState({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const dialogRef = useModalDialog(isOpen, onClose);

  useEffect(() => {
    if (isOpen) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      setLoading(true);
      setLoadError('');
      axios.get(`${API_BASE_URL}/settings/${guildId}`)
        .then(res => {
          setLoadError('');
          setSettings(res.data.settings || {});
        })
        .catch(err => setLoadError(getRequestError(err, t('pages.settingsmodal.load_error_fallback'))))
        .finally(() => setLoading(false));
    }
  }, [isOpen, guildId]);

  const toggleSetting = async (settingName) => {
    const currentState = settings[settingName] || "off";
    const newState = currentState === "on" ? "off" : "on";
    
    // Optimistic UI update
    setSettings(prev => ({ ...prev, [settingName]: newState }));

    try {
      await axios.post(`${API_BASE_URL}/settings/${guildId}`, {
        setting_name: settingName,
        state: newState
      });
      setLoadError('');
    } catch (err) {
      setLoadError(getRequestError(err, t('pages.settingsmodal.update_error_fallback')));
      // Revert on failure
      setSettings(prev => ({ ...prev, [settingName]: currentState }));
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.6)',
      backdropFilter: 'blur(10px)',
      display: 'flex', justifyContent: 'center', alignItems: 'center',
      zIndex: 9999,
      animation: 'fadeIn 0.3s ease'
    }}>
      <style>{`
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        @keyframes slideUp { from { transform: translateY(20px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
        
        .toggle-switch {
          position: relative;
          width: 48px;
          height: 24px;
          border-radius: 12px;
          background-color: rgba(17,21,8,0.12);
          cursor: pointer;
          transition: background-color 0.3s;
        }
        .toggle-switch.on { background-color: var(--accent-fill); }
        
        .toggle-knob {
          position: absolute;
          top: 2px;
          left: 2px;
          width: 20px;
          height: 20px;
          background-color: #fff; border: 1px solid rgba(17,21,8,0.25);
          border-radius: 50%;
          transition: transform 0.3s;
        }
        .toggle-switch.on .toggle-knob {
          transform: translateX(24px);
        }
      `}</style>
      
      <div ref={dialogRef} role="dialog" aria-modal="true" aria-label={t('pages.settingsmodal.title')} tabIndex={-1} className="glass-panel" style={{
        width: '75%', maxHeight: '80vh',
        display: 'flex', flexDirection: 'column',
        animation: 'slideUp 0.4s ease',
        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
        border: '1px solid rgba(17, 21, 8, 0.1)',
        borderRadius: '16px',
        overflow: 'hidden'
      }}>
        {/* Header */}
        <div style={{
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          padding: '24px 32px', borderBottom: '1px solid rgba(17,21,8,0.1)',
          background: 'rgba(0,0,0,0.2)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ background: 'rgba(17,21,8,0.1)', padding: '10px', borderRadius: '12px' }}>
              <Settings size={28} color="#111508" />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: '1.5rem', color: 'var(--text-primary)' }}>{t('pages.settingsmodal.title')}</h2>
              <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>{t('pages.settingsmodal.subtitle')}</span>
            </div>
          </div>
          <button onClick={onClose} style={{
            background: 'transparent', border: 'none', color: 'var(--text-secondary)',
            cursor: 'pointer', padding: '8px', borderRadius: '50%',
            transition: 'background 0.2s'
          }} onMouseOver={e => e.currentTarget.style.background='rgba(17,21,8,0.1)'} 
             onMouseOut={e => e.currentTarget.style.background='transparent'}>
            <X size={24} />
          </button>
        </div>

        {/* Content */}
        <div style={{ padding: '32px', overflowY: 'auto', flex: 1 }}>
          {loadError && (
            <div style={{
              padding: '12px 16px',
              background: 'rgba(239, 68, 68, 0.1)',
              border: '1px solid rgba(239, 68, 68, 0.2)',
              color: 'var(--accent-red)',
              borderRadius: '8px',
              fontSize: '0.9rem',
              marginBottom: '24px'
            }}>
              {loadError}
            </div>
          )}
          {loading ? (
            <div style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '40px' }}>{t('pages.settingsmodal.loading')}</div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '32px' }}>
              {SETTINGS_MAP.map((group, idx) => (
                <div key={idx} style={{ background: 'rgba(0,0,0,0.2)', borderRadius: '12px', padding: '24px', border: '1px solid rgba(17,21,8,0.05)' }}>
                  <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '20px', color: 'var(--text-primary)', fontSize: '1.1rem' }}>
                    {group.icon} {group.category}
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    {group.items.map(item => {
                      const isOn = settings[item.id] === "on";
                      return (
                        <div key={item.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div style={{ flex: 1, paddingRight: '16px' }}>
                            <div style={{ color: '#eee', fontWeight: '500', marginBottom: '4px' }}>{item.label}</div>
                            <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{item.desc}</div>
                          </div>
                          <div 
                            className={`toggle-switch ${isOn ? 'on' : ''}`} 
                            onClick={() => toggleSetting(item.id)}
                          >
                            <div className="toggle-knob"></div>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SettingsModal;
