import { useState, useEffect, useContext } from 'react';
import { FileText, Plus, Trash2, Send, X, Settings } from 'lucide-react';
import { motion } from 'framer-motion';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useModalDialog } from '../hooks/useModalDialog';

const FormManagementPage = () => {
  const { t } = useLocale();
  const { activeGuildId, guildPermission, guildPermissionLoading } = useContext(GuildContext);
  const canWrite = !guildPermissionLoading && (guildPermission === 'owner' || guildPermission === 'write');
  const [forms, setForms] = useState([]);
  const [channels, setChannels] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [formError, setFormError] = useState("");
  const [isSummonModalOpen, setIsSummonModalOpen] = useState(false);
  const [summonError, setSummonError] = useState("");
  const [actionStatus, setActionStatus] = useState("");
  const editDialogRef = useModalDialog(isModalOpen, () => setIsModalOpen(false));
  const summonDialogRef = useModalDialog(isSummonModalOpen, () => setIsSummonModalOpen(false));
  const [activeForm, setActiveForm] = useState(null);
  
  const [formData, setFormData] = useState({
    form_id: '',
    title: '',
    channel_id: '',
    form_type: 1,
    action_target: '',
    auto_approve: 1,
    questions: [''],
    roles: []
  });
  const [summonChannel, setSummonChannel] = useState('');

  const fetchData = async () => {
    setLoading(true);
    try {
      const [formsRes, channelsRes, rolesRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/forms/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-channels/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`)
      ]);
      setForms(formsRes.data);
      setChannels(channelsRes.data.channels || []);
      setRoles(rolesRes.data.roles || []);
      setLoadError("");
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.formmgmt.error_load_forms')));
    }
    setLoading(false);
  };

  useEffect(() => {
    if (activeGuildId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    }
  }, [activeGuildId]);


  const handleCreateForm = async (e) => {
    e.preventDefault();
    setFormError("");
    if (!formData.form_id || !formData.title || !formData.channel_id) {
      setFormError(t('pages.formmgmt.error_missing_required_fields'));
      return;
    }
    try {
      // Filter out empty questions
      const cleanedData = {
         ...formData,
         questions: formData.questions.filter(q => q.trim() !== '')
      };
      if (isEditing) {
        await axios.put(`${API_BASE_URL}/forms/${activeGuildId}/${formData.form_id}`, cleanedData);
      } else {
        await axios.post(`${API_BASE_URL}/forms/${activeGuildId}`, cleanedData);
      }
      setIsModalOpen(false);
      fetchData();
    } catch (error) {
      setFormError(getRequestError(error, t('pages.formmgmt.error_save_form')));
    }
  };

  const openEditModal = (form) => {
    setFormData({
      form_id: form.form_id,
      title: form.title,
      channel_id: form.channel_id,
      form_type: form.form_type,
      action_target: form.action_target || '',
      auto_approve: form.auto_approve || 1,
      questions: form.questions && form.questions.length > 0 ? form.questions : [''],
      roles: form.roles || []
    });
    setFormError("");
    setIsEditing(true);
    setIsModalOpen(true);
  };

  const handleDelete = async (form_id) => {
    if (window.confirm(t('pages.formmgmt.delete_confirm', { formId: form_id }))) {
      try {
        await axios.delete(`${API_BASE_URL}/forms/${activeGuildId}/${form_id}`);
        fetchData();
      } catch {
        setLoadError(t('pages.formmgmt.error_delete'));
      }
    }
  };

  // GAP-3 appeal template: one click prefills the create form with the
  // ready-made punishment appeal questions (case number, reason,
  // evidence). The admin only picks the staff review log channel and
  // saves; auto_approve stays off so staff always decide first.
  const openAppealTemplate = () => {
    if (forms.some((f) => f.form_id === 'appeal-1')) {
      setActionStatus('');
      setLoadError(t('pages.formmgmt.appeal_already_exists'));
      return;
    }
    setFormData({
      form_id: 'appeal-1',
      title: t('pages.formmgmt.appeal_template_title'),
      channel_id: '', form_type: 1, action_target: '', auto_approve: 0,
      questions: [
        t('pages.formmgmt.appeal_question1'),
        t('pages.formmgmt.appeal_question2'),
        t('pages.formmgmt.appeal_question3'),
        t('pages.formmgmt.appeal_question4'),
        t('pages.formmgmt.appeal_question5'),
      ],
      roles: []
    });
    setFormError("");
    setIsEditing(false);
    setIsModalOpen(true);
  };

  const openSummon = (form) => {
    if (!canWrite) return;
    setActiveForm(form);
    setSummonError("");
    setIsSummonModalOpen(true);
    setSummonChannel('');
  };

  const handleSummon = async () => {
    if (!canWrite) return;
    if (!summonChannel) {
        setSummonError(t('pages.formmgmt.error_select_summon_channel'));
        return;
    }
    setSummonError('');
    try {
      await axios.post(`${API_BASE_URL}/forms/${activeGuildId}/${activeForm.form_id}/summon`, { target_channel_id: summonChannel });
      setIsSummonModalOpen(false);
      setActionStatus(t('pages.formmgmt.summon_success'));
    } catch (error) {
      setSummonError(getRequestError(error, t('pages.formmgmt.error_summon_failed')));
    }
  };

  const handleQuestionChange = (index, value) => {
    const newQ = [...formData.questions];
    newQ[index] = value;
    setFormData({ ...formData, questions: newQ });
  };
  const addQuestion = () => setFormData({ ...formData, questions: [...formData.questions, ''] });
  const removeQuestion = (index) => {
    const newQ = formData.questions.filter((_, i) => i !== index);
    setFormData({ ...formData, questions: newQ });
  };

  const handleRoleToggle = (roleId) => {
      let newRoles = [...formData.roles];
      if (newRoles.includes(roleId)) newRoles = newRoles.filter(r => r !== roleId);
      else if (newRoles.length < 25) newRoles.push(roleId);
      setFormData({ ...formData, roles: newRoles });
  };

  const getFormTypeName = (type) => {
    if (type === 1) return t('pages.formmgmt.form_type_normal');
    if (type === 2) return t('pages.formmgmt.form_type_role');
    if (type === 4) return t('pages.formmgmt.form_type_auto_publish');
    return t('pages.formmgmt.form_type_unknown');
  };

  return (
    <div style={{ padding: '32px', height: '100%', overflowY: 'auto' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
        <div>
          <h1 style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '12px' }}>
            <FileText size={32} color="var(--accent-blue)" /> {t('pages.formmgmt.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '8px' }}>{t('pages.formmgmt.subtitle')}</p>
        </div>
        {canWrite && (
          <button 
            className="action-btn"
            style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'var(--accent-blue)', color: '#fff', padding: '10px 20px', borderRadius: '12px', border: 'none', fontWeight: 600, cursor: 'pointer' }}
            onClick={() => {
              setFormData({ form_id: '', title: '', channel_id: '', form_type: 1, action_target: '', auto_approve: 1, questions: [''], roles: [] });
              setIsEditing(false);
              setIsModalOpen(true);
            }}
          >
            <Plus size={18} /> {t('pages.formmgmt.create_form')}
          </button>
        )}
        {canWrite && (
          <button
            className="action-btn"
            style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'var(--color-amber, #92400e)', color: '#fff', padding: '10px 20px', borderRadius: '12px', border: 'none', fontWeight: 600, cursor: 'pointer', marginLeft: '12px' }}
            onClick={openAppealTemplate}
          >
            {t('pages.formmgmt.appeal_template_button')}
          </button>
        )}
      </header>

      {!canWrite && (<p id="formmgmt-summon-readonly" style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '16px' }}>{t('settings.page.save_reason_read_only')}</p>)}
      {loadError && (
        <div role="alert" style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {loadError}
        </div>
      )}
      {actionStatus && (
        <div role="status" aria-live="polite" style={{ padding: '12px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.2)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {actionStatus}
        </div>
      )}

      {loading ? (
        <div style={{ color: 'var(--text-secondary)' }}>{t('common.loading')}</div>
      ) : forms.length === 0 ? (
        <div className="glass-panel" style={{ padding: '48px', textAlign: 'center', borderRadius: '16px' }}>
          <FileText size={48} color="var(--text-muted)" style={{ marginBottom: '16px', opacity: 0.5 }} />
          <h3 style={{ color: 'var(--text-primary)', fontSize: '1.25rem', marginBottom: '8px' }}>{t('pages.formmgmt.empty_title')}</h3>
          <p style={{ color: 'var(--text-secondary)' }}>{t('pages.formmgmt.empty_desc')}</p>
          <p style={{ color: 'var(--text-secondary)', marginTop: '12px' }}>{t('pages.formmgmt.empty_how')}</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '24px' }}>
          {forms.map(form => (
            <motion.div key={form.form_id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="glass-panel" style={{ padding: '24px', borderRadius: '16px', display: 'flex', flexDirection: 'column' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                <h3 style={{ color: 'var(--text-primary)', fontSize: '1.25rem', margin: 0, fontWeight: 700 }}>{form.title}</h3>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  {canWrite && (
                    <button
                      onClick={() => openEditModal(form)}
                      style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '4px', display: 'flex', alignItems: 'center', transition: 'color 0.2s' }}
                      onMouseEnter={e => e.currentTarget.style.color = 'var(--accent-blue)'}
                      onMouseLeave={e => e.currentTarget.style.color = 'var(--text-secondary)'}
                      title={t('pages.formmgmt.edit_settings_title')}
                      aria-label={t('pages.formmgmt.edit_settings_title')}
                    >
                      <Settings size={18} />
                    </button>
                  )}
                  <span style={{ fontSize: '0.75rem', background: 'rgba(17,21,8,0.1)', padding: '4px 8px', borderRadius: '6px', color: 'var(--text-secondary)' }}>{t('pages.formmgmt.id_label', { id: form.form_id })}</span>
                </div>
              </div>
              
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '16px', flex: 1 }}>
                <p style={{ marginBottom: '4px' }}><strong>{t('pages.formmgmt.type_label')}</strong> {getFormTypeName(form.form_type)}</p>
                <p style={{ marginBottom: '4px' }}><strong>{t('pages.formmgmt.question_count_label')}</strong> {form.questions?.length || 0}</p>
                <p style={{ marginBottom: '0' }}><strong>{t('pages.formmgmt.target_channel_label')}</strong> {form.channel_id === "0" ? t('pages.formmgmt.no_log_db') : (channels.find(c => c.channel_id === form.channel_id)?.channel_name || form.channel_id)}</p>
              </div>
              
              <div style={{ display: 'flex', gap: '8px', marginTop: 'auto' }}>
                <button 
                  disabled={!canWrite}
                  title={!canWrite ? t('settings.page.save_reason_read_only') : undefined}
                  aria-describedby={!canWrite ? 'formmgmt-summon-readonly' : undefined}
                  onClick={() => openSummon(form)}
                  style={{ opacity: !canWrite ? 0.6 : 1, cursor: !canWrite ? 'not-allowed' : 'pointer', flex: 1, background: 'rgba(16, 185, 129, 0.15)', color: 'var(--color-cyan)', border: '1px solid rgba(16, 185, 129, 0.3)', padding: '10px', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', fontWeight: 600, transition: 'all 0.2s' }}
                  onMouseEnter={e => e.currentTarget.style.background = 'rgba(16, 185, 129, 0.25)'}
                  onMouseLeave={e => e.currentTarget.style.background = 'rgba(16, 185, 129, 0.15)'}
                >
                  <Send size={16} /> {t('pages.formmgmt.summon_button')}
                </button>
                {canWrite && (
                  <button 
                    onClick={() => handleDelete(form.form_id)}
                    style={{ background: 'rgba(239, 68, 68, 0.15)', color: 'var(--accent-red)', border: '1px solid rgba(239, 68, 68, 0.3)', padding: '10px', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'all 0.2s' }}
                    onMouseEnter={e => e.currentTarget.style.background = 'rgba(239, 68, 68, 0.25)'}
                    onMouseLeave={e => e.currentTarget.style.background = 'rgba(239, 68, 68, 0.15)'}
                    title={t('pages.formmgmt.delete_form_title')}
                    aria-label={t('pages.formmgmt.delete_form_title')}
                  >
                    <Trash2 size={16} />
                  </button>
                )}
              </div>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '8px', marginBottom: 0 }}>{t('pages.formmgmt.summon_hint')}</p>
            </motion.div>
          ))}
        </div>
      )}

      {/* --- FORM CREATE MODAL --- */}
      {isModalOpen && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 }}>
          <motion.div ref={editDialogRef} role="dialog" aria-modal="true" aria-label={isEditing ? t('pages.formmgmt.edit_form_heading') : t('pages.formmgmt.create_form')} tabIndex={-1} initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} style={{ background: 'var(--panel-bg)', width: '600px', maxWidth: '90%', borderRadius: '16px', border: '1px solid var(--panel-border)', display: 'flex', flexDirection: 'column', maxHeight: '90vh' }}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--panel-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.4rem', color: 'var(--text-primary)' }}>{isEditing ? t('pages.formmgmt.edit_form_heading') : t('pages.formmgmt.create_form')}</h2>
              <button onClick={() => setIsModalOpen(false)} aria-label={t('common.close_aria')} style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer' }}>
                <X size={24} />
              </button>
            </div>
            
            <form onSubmit={handleCreateForm} style={{ padding: '24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {formError && (
                <div style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem' }}>
                  {formError}
                </div>
              )}
              <div style={{ display: 'flex', gap: '16px' }}>
                <div style={{ flex: 1 }}>
                  <label htmlFor="formmgmt-form-id" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.formmgmt.form_id_label')}</label>
                  <input id="formmgmt-form-id" type="text" required disabled={isEditing} value={formData.form_id} onChange={e => setFormData({...formData, form_id: e.target.value.replace(/[^a-zA-Z0-9_-]/g, '')})} placeholder={t('pages.formmgmt.form_id_placeholder')} style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: isEditing ? 'var(--text-muted)' : 'var(--text-primary)', borderRadius: '8px', outline: 'none' }} />
                </div>
                <div style={{ flex: 2 }}>
                  <label htmlFor="formmgmt-title" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.formmgmt.title_label')}</label>
                  <input id="formmgmt-title" type="text" required value={formData.title} onChange={e => setFormData({...formData, title: e.target.value})} placeholder={t('pages.formmgmt.title_placeholder')} style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }} />
                </div>
              </div>

              <div>
                <label htmlFor="formmgmt-type" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.formmgmt.form_type_label')}</label>
                <select id="formmgmt-type" value={formData.form_type} onChange={e => setFormData({...formData, form_type: parseInt(e.target.value), roles: []})} style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }}>
                  <option value={1}>{t('pages.formmgmt.form_type_option_normal')}</option>
                  <option value={2}>{t('pages.formmgmt.form_type_option_role')}</option>
                  <option value={4}>{t('pages.formmgmt.form_type_option_auto')}</option>
                </select>
              </div>

              <div>
                <label htmlFor="formmgmt-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>
                  {t('pages.formmgmt.result_log_channel_label')} <span style={{color: 'var(--text-muted)'}}>{t('pages.formmgmt.result_log_channel_hint')}</span>
                </label>
                <select id="formmgmt-channel" required value={formData.channel_id} onChange={e => setFormData({...formData, channel_id: e.target.value})} style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }}>
                  <option value="">{t('pages.formmgmt.select_channel')}</option>
                  <option value="0">{t('pages.formmgmt.no_log_option')}</option>
                  {channels.map(c => <option key={c.channel_id} value={c.channel_id}># {c.channel_name}</option>)}
                </select>
              </div>

              {formData.form_type === 4 && (
                <div>
                  <label htmlFor="formmgmt-publish-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.formmgmt.publish_channel_label')}</label>
                  <select id="formmgmt-publish-channel" required value={formData.action_target} onChange={e => setFormData({...formData, action_target: e.target.value})} style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none', marginBottom: '12px' }}>
                    <option value="">{t('pages.formmgmt.select_channel')}</option>
                    {channels.map(c => <option key={c.channel_id} value={c.channel_id}># {c.channel_name}</option>)}
                  </select>
                  
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)', fontSize: '0.85rem', cursor: 'pointer' }}>
                    <input 
                      type="checkbox" 
                      checked={formData.auto_approve === 1}
                      onChange={e => setFormData({...formData, auto_approve: e.target.checked ? 1 : 0})}
                      style={{ width: '16px', height: '16px', accentColor: 'var(--accent-blue)' }}
                    />
                    {t('pages.formmgmt.auto_approve_confessions')}
                  </label>
                </div>
              )}

              {formData.form_type === 2 && (
                <div>
                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.formmgmt.selectable_roles_label')}</label>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', maxHeight: '120px', overflowY: 'auto', padding: '8px', background: '#ffffff', borderRadius: '8px', border: '1px solid var(--panel-border)' }}>
                    {roles.map(r => (
                      <button type="button" key={r.id} aria-pressed={formData.roles.includes(r.id)} onClick={() => handleRoleToggle(r.id)} style={{ padding: '6px 12px', fontFamily: 'inherit', background: formData.roles.includes(r.id) ? 'var(--accent-blue)' : 'rgba(17,21,8,0.05)', color: formData.roles.includes(r.id) ? '#fff' : 'var(--text-secondary)', borderRadius: '16px', fontSize: '0.8rem', cursor: 'pointer', border: `1px solid ${formData.roles.includes(r.id) ? 'transparent' : 'rgba(17,21,8,0.1)'}` }}>
                        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                           <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: r.color || '#99aab5' }} />
                           {r.name}
                        </span>
                      </button>
                    ))}
                  </div>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)', fontSize: '0.85rem', cursor: 'pointer', marginTop: '12px' }}>
                    <input 
                      type="checkbox" 
                      checked={formData.auto_approve === 1}
                      onChange={e => setFormData({...formData, auto_approve: e.target.checked ? 1 : 0})}
                      style={{ width: '16px', height: '16px', accentColor: 'var(--accent-blue)' }}
                    />
                    {t('pages.formmgmt.auto_give_role')}
                  </label>
                </div>
              )}

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <label style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{t('pages.formmgmt.questions_label')}</label>
                  {formData.questions.length < 5 && (
                    <button type="button" onClick={addQuestion} style={{ background: 'none', border: 'none', color: 'var(--color-cyan)', fontSize: '0.85rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Plus size={14} /> {t('pages.formmgmt.add_question')}
                    </button>
                  )}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {formData.questions.map((q, index) => (
                    <div key={index} style={{ display: 'flex', gap: '8px' }}>
                      <input
                        id={`formmgmt-question-${index}`}
                        aria-label={t('pages.formmgmt.question_placeholder', { number: index + 1 })}
                        type="text" 
                        required 
                        value={q} 
                        onChange={e => handleQuestionChange(index, e.target.value)} 
                        placeholder={t('pages.formmgmt.question_placeholder', { number: index + 1 })} 
                        style={{ flex: 1, padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }} 
                      />
                      {formData.questions.length > 1 && (
                        <button type="button" aria-label={t('pages.formmgmt.remove_question_aria', { number: index + 1 })} onClick={() => removeQuestion(index)} style={{ padding: '10px', background: 'rgba(239, 68, 68, 0.1)', color: 'var(--accent-red)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', cursor: 'pointer' }}>
                          <Trash2 size={16} />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              <div style={{ marginTop: '16px', display: 'flex', justifyContent: 'flex-end', gap: '12px', borderTop: '1px solid var(--panel-border)', paddingTop: '24px' }}>
                <button type="button" onClick={() => setIsModalOpen(false)} style={{ padding: '10px 20px', background: 'transparent', color: 'var(--text-secondary)', border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer' }}>
                  {t('common.cancel')}
                </button>
                <button type="submit" style={{ padding: '10px 20px', background: 'var(--accent-blue)', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 600, cursor: 'pointer' }}>
                  {isEditing ? t('common.save') : t('pages.formmgmt.create')}
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}

      {/* --- SUMMON MODAL --- */}
      {isSummonModalOpen && activeForm && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 }}>
          <motion.div ref={summonDialogRef} role="dialog" aria-modal="true" aria-label={t('pages.formmgmt.send_to_discord_title')} tabIndex={-1} initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="glass-panel" style={{ width: '400px', maxWidth: '90%', padding: '24px', borderRadius: '16px' }}>
            <h2 style={{ margin: '0 0 16px 0', fontSize: '1.25rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Send size={20} color="var(--color-cyan)" /> {t('pages.formmgmt.send_to_discord_title')}
            </h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '24px' }}>
              <strong>{activeForm.title}</strong> {t('pages.formmgmt.summon_desc_suffix')}
            </p>
            
            <div style={{ marginBottom: '24px' }}>
              <label htmlFor="formmgmt-summon-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.formmgmt.summon_channel_label')}</label>
              <select id="formmgmt-summon-channel" value={summonChannel} onChange={e => { setSummonChannel(e.target.value); setSummonError(''); }} style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }}>
                <option value="">{t('pages.formmgmt.select_channel')}</option>
                {channels.map(c => <option key={c.channel_id} value={c.channel_id}># {c.channel_name}</option>)}
              </select>
            </div>
            
            {summonError && (
              <div role="alert" style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '16px' }}>
                {summonError}
              </div>
            )}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
              <button type="button" onClick={() => setIsSummonModalOpen(false)} style={{ padding: '8px 16px', background: 'transparent', color: 'var(--text-secondary)', border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer' }}>
                {t('common.cancel')}
              </button>
              <button type="button" onClick={handleSummon} disabled={!summonChannel} style={{ padding: '8px 16px', background: 'var(--color-cyan)', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 600, cursor: summonChannel ? 'pointer' : 'not-allowed', opacity: summonChannel ? 1 : 0.5 }}>
                {t('pages.formmgmt.send_now')}
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  );
};

export default FormManagementPage;
