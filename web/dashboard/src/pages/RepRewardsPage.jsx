import { useState, useEffect, useContext, useCallback } from 'react';
import { Award, Plus, Trash2 } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

// GAP G20: rep threshold role rewards. The same definitions are
// manageable in Discord via rep reward_add/reward_remove/reward_list
// (Manage Server). Roles added here are granted when a member's next
// rep gift reaches the threshold; the bot-side reward_add command
// additionally runs an immediate retroactive sweep.
const RepRewardsPage = () => {
  const { activeGuildId, guildPermission } = useContext(GuildContext);
  const { t } = useLocale();
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const [rewards, setRewards] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [formError, setFormError] = useState('');
  const [form, setForm] = useState({ min_rep: '', role_id: '' });

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [rewardsRes, rolesRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/rep-rewards/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`),
      ]);
      setRewards(rewardsRes.data.rewards || []);
      setRoles(rolesRes.data.roles || []);
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.reprewards.load_error')));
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
    const role = roles.find((r) => String(r.id) === String(roleId));
    return role ? `@${role.name}` : roleId;
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setFormError('');
    try {
      await axios.post(`${API_BASE_URL}/rep-rewards/${activeGuildId}`, {
        min_rep: parseInt(form.min_rep, 10) || 0,
        role_id: form.role_id,
      });
      setForm({ min_rep: '', role_id: '' });
      await fetchData();
    } catch (error) {
      setFormError(getRequestError(error, t('pages.reprewards.create_error')));
    }
  };

  const handleDelete = async (minRep) => {
    if (!window.confirm(t('pages.reprewards.delete_confirm', { minRep }))) return;
    try {
      await axios.delete(`${API_BASE_URL}/rep-rewards/${activeGuildId}/${minRep}`);
      await fetchData();
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.reprewards.delete_error')));
    }
  };

  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('pages.reprewards.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Award size={22} /> {t('pages.reprewards.title')}
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        {t('pages.reprewards.desc_before')}<code>rep reward_add/reward_remove/reward_list</code>{t('pages.reprewards.desc_after')}
      </p>

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {loading ? (
        <p>{t('common.loading')}</p>
      ) : rewards.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>{t('pages.reprewards.empty')}</p>
      ) : (
        <div style={{ display: 'grid', gap: '10px', maxWidth: '560px', marginBottom: '24px' }}>
          {rewards.map((reward) => (
            <div key={reward.min_rep} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '12px 16px' }}>
              <span><strong>{t('pages.reprewards.rep_count', { minRep: reward.min_rep })}</strong> → {roleName(reward.role_id)}</span>
              {canWrite && (
                <button onClick={() => handleDelete(reward.min_rep)} title={t('pages.reprewards.delete_title')} aria-label={t('pages.reprewards.delete_title')} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#dc2626' }}>
                  <Trash2 size={18} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {canWrite && (
        <form onSubmit={handleCreate} style={{ display: 'flex', gap: '10px', maxWidth: '560px', alignItems: 'end' }}>
          <div style={{ flex: 1 }}>
            <label style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }} htmlFor="rep-min">{t('pages.reprewards.min_rep_label')}</label>
            <input id="rep-min" style={inputStyle} type="number" min="1" placeholder={t('pages.reprewards.min_rep_placeholder')} value={form.min_rep} onChange={(e) => setForm({ ...form, min_rep: e.target.value })} required />
          </div>
          <div style={{ flex: 2 }}>
            <label style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }} htmlFor="rep-role">{t('pages.reprewards.role_label')}</label>
            <select id="rep-role" style={inputStyle} value={form.role_id} onChange={(e) => setForm({ ...form, role_id: e.target.value })} required>
              <option value="">{t('pages.reprewards.role_select')}</option>
              {roles.filter((r) => !r.managed).map((role) => (
                <option key={role.id} value={role.id}>@{role.name}</option>
              ))}
            </select>
          </div>
          <button type="submit" style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '10px 16px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' }}>
            <Plus size={16} /> {t('pages.reprewards.add')}
          </button>
        </form>
      )}
      {formError && <div style={{ color: '#dc2626', marginTop: '12px' }}>{formError}</div>}
    </div>
  );
};

export default RepRewardsPage;
