import { useState, useEffect, useContext, useCallback } from 'react';
import { Keyboard, Plus, Trash2 } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

// GAP G14: static custom commands. A trigger word typed with the bot
// prefix (f.<trigger>) makes the bot send the saved response; triggers
// are prefix-only by design and never become slash commands. The same
// definitions are manageable in Discord via f.ozelkomut ekle/sil/liste.
const CustomCommandsPage = () => {
  const { activeGuildId, guildPermission } = useContext(GuildContext);
  const { t } = useLocale();
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const [commands, setCommands] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [formError, setFormError] = useState('');
  const [formData, setFormData] = useState({
    trigger_name: '',
    response_text: '',
    use_embed: false,
    cooldown_seconds: 0,
    cooldown_scope: 'user',
    required_role_id: '',
  });

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [commandsRes, rolesRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/custom-commands/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`),
      ]);
      setCommands(commandsRes.data.commands || []);
      setRoles(rolesRes.data.roles || []);
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.customcmd.load_error')));
    }
    setLoading(false);
  }, [activeGuildId, t]);

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId, fetchData]);

  const roleName = (roleId) => {
    if (!roleId) return t('pages.customcmd.everyone');
    const role = roles.find((r) => String(r.id) === String(roleId));
    return role ? `@${role.name}` : roleId;
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setFormError('');
    const payload = {
      ...formData,
      cooldown_seconds: parseInt(formData.cooldown_seconds, 10) || 0,
      required_role_id: formData.required_role_id || null,
    };
    try {
      await axios.post(`${API_BASE_URL}/custom-commands/${activeGuildId}`, payload);
      setFormData({ trigger_name: '', response_text: '', use_embed: false, cooldown_seconds: 0, cooldown_scope: 'user', required_role_id: '' });
      await fetchData();
    } catch (error) {
      setFormError(getRequestError(error, t('pages.customcmd.save_error')));
    }
  };

  const handleDelete = async (triggerName) => {
    if (!window.confirm(t('pages.customcmd.delete_confirm', { trigger: triggerName }))) return;
    try {
      await axios.delete(`${API_BASE_URL}/custom-commands/${activeGuildId}/${triggerName}`);
      await fetchData();
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.customcmd.delete_error')));
    }
  };

  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('pages.customcmd.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Keyboard size={22} /> {t('pages.customcmd.title')}
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        {t('pages.customcmd.intro_before')}<code>f.&lt;tetikleyici&gt;</code>{t('pages.customcmd.intro_middle')}<code>f.ozelkomut ekle/sil/liste</code>{t('pages.customcmd.intro_after')}
      </p>

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {loading ? (
        <p>{t('common.loading')}</p>
      ) : commands.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>{t('pages.customcmd.empty')}</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '20px', marginBottom: '28px' }}>
          {commands.map((cmd) => (
            <div key={cmd.trigger_name} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <strong><code>f.{cmd.trigger_name}</code></strong>
                {canWrite && (
                  <button onClick={() => handleDelete(cmd.trigger_name)} title={t('pages.customcmd.delete')} aria-label={t('pages.customcmd.delete')} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#dc2626' }}>
                    <Trash2 size={18} />
                  </button>
                )}
              </div>
              <p style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{cmd.response_text}</p>
              <p style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
                {cmd.use_embed ? t('pages.customcmd.embed_label') : t('pages.customcmd.plain_label')} · {t('pages.customcmd.cooldown_meta', { seconds: cmd.cooldown_seconds, scope: cmd.cooldown_scope === 'channel' ? t('pages.customcmd.per_channel') : t('pages.customcmd.per_member') })} · {t('pages.customcmd.role_meta', { role: roleName(cmd.required_role_id) })}
              </p>
            </div>
          ))}
        </div>
      )}

      {canWrite && (
        <form onSubmit={handleCreate} style={{ display: 'grid', gap: '12px', maxWidth: '640px' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Plus size={18} /> {t('pages.customcmd.new_title')}</h3>
          {formError && <div style={{ color: '#dc2626' }}>{formError}</div>}
          <input style={inputStyle} placeholder={t('pages.customcmd.trigger_placeholder')} value={formData.trigger_name} onChange={(e) => setFormData({ ...formData, trigger_name: e.target.value })} required />
          <textarea style={inputStyle} placeholder={t('pages.customcmd.response_placeholder')} rows={4} value={formData.response_text} onChange={(e) => setFormData({ ...formData, response_text: e.target.value })} required />
          <label style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <input type="checkbox" checked={formData.use_embed} onChange={(e) => setFormData({ ...formData, use_embed: e.target.checked })} />
            {t('pages.customcmd.use_embed_label')}
          </label>
          <div style={{ display: 'flex', gap: '12px' }}>
            <input style={inputStyle} type="number" min="0" max="86400" placeholder={t('pages.customcmd.cooldown_placeholder')} value={formData.cooldown_seconds} onChange={(e) => setFormData({ ...formData, cooldown_seconds: e.target.value })} />
            <select style={inputStyle} value={formData.cooldown_scope} onChange={(e) => setFormData({ ...formData, cooldown_scope: e.target.value })}>
              <option value="user">{t('pages.customcmd.per_member')}</option>
              <option value="channel">{t('pages.customcmd.per_channel')}</option>
            </select>
            <select style={inputStyle} value={formData.required_role_id} onChange={(e) => setFormData({ ...formData, required_role_id: e.target.value })}>
              <option value="">{t('pages.customcmd.role_meta', { role: t('pages.customcmd.everyone') })}</option>
              {roles.filter((r) => !r.managed).map((role) => (
                <option key={role.id} value={role.id}>@{role.name}</option>
              ))}
            </select>
          </div>
          <button type="submit" style={{ display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'center', padding: '10px 16px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' }}>
            <Plus size={18} /> {t('common.save')}
          </button>
        </form>
      )}
    </div>
  );
};

export default CustomCommandsPage;
