import { useState, useEffect, useMemo, useContext } from 'react';
import { createPortal } from 'react-dom';
import axios from 'axios';
import { X, Mic, MessageSquare, ShieldAlert, Tag, Hash, Calendar, Edit3, Send, ShieldX, Hammer, Trash2 } from 'lucide-react';
import UserAvatar from './UserAvatar';
import { formatTime } from '../utils/time';
import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { getRequestError } from '../utils/apiError';
import { normalizeMembers } from './flowCatalog';
import { resolvedInviteDetailText } from '../utils/memberLabel';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { useModalDialog } from '../hooks/useModalDialog';

const UserLookPanel = ({ user, allLogs, onClose }) => {
  const { activeGuildId, guildPermission, guildPermissionLoading } = useContext(GuildContext);
  const canWrite = !guildPermissionLoading && (guildPermission === 'write' || guildPermission === 'owner');
  const { t } = useLocale();
  const [notes, setNotes] = useState([]);
  const [currentAdminId, setCurrentAdminId] = useState(null);
  const [isOwner, setIsOwner] = useState(false);
  const [currentRoles, setCurrentRoles] = useState([]);
  const [newNote, setNewNote] = useState('');
  const [loadingNotes, setLoadingNotes] = useState(false);
  const [loadingRoles, setLoadingRoles] = useState(false);
  // Davet loglarındaki davet eden adı çözümlemesi için üye listesi
  // (best-effort): fetch fail olursa kartlar sakin "@kullanıcı-<ilk4>"
  // fallback'iyle basılır, panel/notlar bloklanmaz.
  const [members, setMembers] = useState([]);
  const [actionLoading, setActionLoading] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [actionStatus, setActionStatus] = useState("");

  // Sadece bu kullanıcıya ait (user_id veya admin_id) logları filtrele
  const userLogs = useMemo(() => {
    if (!user || !user.id) return [];
    const id = user.id;
    return allLogs
      .filter(l => l.user_id === id || l.admin_id === id)
      .sort((a, b) => b.timestamp - a.timestamp); // En yeni en üstte
  }, [user, allLogs]);

  // Mini istatistikleri hesapla
  const stats = useMemo(() => {
    let msgCount = 0;
    let voiceCount = 0;
    let modCount = 0;
    
    userLogs.forEach(l => {
      const type = l.event_type || '';
      if (type.includes('msg')) msgCount++;
      else if (type.includes('voice')) voiceCount++;
      else if (type.includes('mod') || type.includes('warn') || type.includes('ban') || type.includes('kick')) modCount++;
    });

    return { msgCount, voiceCount, modCount };
  }, [userLogs]);

  const fetchCurrentRoles = async () => {
    if (!activeGuildId || !user) return;
    setLoadingRoles(true);
    try {
      const token = localStorage.getItem('kumiho_token');
      const res = await axios.get(`${API_BASE_URL}/users/${activeGuildId}/${user.id}/roles`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setCurrentRoles(res.data.roles || []);
      setLoadError("");
    } catch (err) {
      setLoadError(getRequestError(err, t('logs.userlook.roles_load_error')));
    } finally {
      setLoadingRoles(false);
    }
  };

  const fetchNotes = async () => {
    setLoadingNotes(true);
    try {
      if (!activeGuildId) return;
      const res = await axios.get(`${API_BASE_URL}/notes/${activeGuildId}/${user.id}`);
      setNotes(res.data.notes || []);
      setLoadError("");
      if (res.data.current_admin_id) setCurrentAdminId(res.data.current_admin_id);
      if (res.data.is_owner !== undefined) setIsOwner(res.data.is_owner);
    } catch (err) {
      setLoadError(getRequestError(err, t('logs.userlook.notes_load_error')));
    } finally {
      setLoadingNotes(false);
    }
  };

  useEffect(() => {
    if (user && user.id) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchNotes();
      fetchCurrentRoles();
    }
    // Davet eden adları için üye listesi (actor picker ile aynı kaynak).
    // Best-effort: hata paneli bloklamaz, kartlar fallback etiketi basar.
    // flow20 data-map: bu liste yalnızca resolvedInviteDetailText ile
    // kimliği bilinen davet edeni etikete çevirir (id -> ad); üye arama/
    // seçim arayüzü yoktur. Sayfalı moddaki q ad-arama olduğu için buraya
    // yardım etmez (ad bilinmiyor, id biliniyor); offset ile tüm sayfaları
    // yürümek de sunucuda sayfa başına üst gezgini katlar — kozmetik etiket
    // için bilinçli olarak parametresiz (legacy) çağrı kalır. normalizeMembers
    // iki şekli de (bare liste / {members} sarmalayıcı) kabul eder.
    if (activeGuildId) {
      axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`)
        .then((res) => setMembers(normalizeMembers(res.data)))
        .catch(() => setMembers([]));
    }
  }, [user, activeGuildId]);

  // Escape close + initial/return focus + Tab trap (shared dialog hook)
  const dialogRef = useModalDialog(!!user, onClose);



  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!canWrite) return;
    if (!newNote.trim()) return;

    try {
      if (!activeGuildId) return;
      await axios.post(`${API_BASE_URL}/notes/${activeGuildId}`, {
        user_id: user.id,
        note: newNote
      });
      setNewNote('');
      setActionError('');
      fetchNotes(); // Notları yenile
    } catch (err) {
      console.error("Not eklenemedi:", err);
      setActionStatus('');
      setActionError(getRequestError(err, t('logs.userlook.note_add_error')));
    }
  };

  const handleDeleteNote = async (noteId) => {
    if (!canWrite) return;
    if (!window.confirm(t('logs.userlook.note_delete_confirm'))) return;
    try {
      await axios.delete(`${API_BASE_URL}/notes/${activeGuildId}/${noteId}`);
      setActionError('');
      fetchNotes();
    } catch (err) {
      console.error("Not silinemedi:", err);
      setActionStatus('');
      setActionError(getRequestError(err, t('logs.userlook.note_delete_error')));
    }
  };

  const handleAction = async (actionType) => {
    if (!canWrite) return;
    if (!window.confirm(t('logs.userlook.action_confirm', { action: actionType }))) return;
    
    setActionLoading(true);
    setActionError('');
    setActionStatus('');
    try {
      if (!activeGuildId) return;
      await axios.post(`${API_BASE_URL}/actions/${activeGuildId}`, {
        target_user_id: user.id,
        action_type: actionType,
        reason: t('logs.userlook.action_reason')
      });
      setActionStatus(t('logs.userlook.action_queued'));
    } catch (err) {
      console.error("İşlem başarısız:", err);
      setActionError(t('logs.userlook.action_failed'));
    } finally {
      setActionLoading(false);
    }
  };

  if (!user) return null;

  // Event tipine göre ikon ve renk belirle
  const getEventMeta = (type) => {
    if (type.includes('voice')) return { icon: <Mic size={14} />, color: 'var(--accent-blue)', bg: 'var(--accent-blue-glow)' };
    if (type.includes('msg')) return { icon: <MessageSquare size={14} />, color: 'var(--accent-yellow)', bg: 'rgba(234, 179, 8, 0.2)' };
    if (type.includes('mod') || type.includes('warn')) return { icon: <ShieldAlert size={14} />, color: 'var(--accent-red)', bg: 'var(--accent-red-glow)' };
    if (type.includes('role')) return { icon: <Tag size={14} />, color: 'var(--accent-purple)', bg: 'rgba(120,113,108,0.14)' };
    if (type.includes('channel')) return { icon: <Hash size={14} />, color: 'var(--accent-green)', bg: 'var(--color-cyan-glow)' };
    return { icon: <Calendar size={14} />, color: 'var(--text-primary)', bg: 'rgba(17,21,8,0.1)' };
  };

  const parseDetails = (log) => {
      // INVITE USE kartı: metindeki "<@id> (`id`)" davet eden çifti tek
      // "@<ad>" etikete iner (InviteLogPage tooltip'iyle aynı köprü).
      if ((log.event_type || '').includes('invite')) {
          const resolved = resolvedInviteDetailText(log, members);
          if (resolved) return resolved;
      }
      if (log.details_obj) {
          if (log.details_obj.content) return log.details_obj.content;
          if (log.details_obj.new_content) return t('logs.userlook.edited_message', { content: log.details_obj.new_content });
          if (log.details_obj.channel_name) return log.details_obj.channel_name;
          if (log.details_obj.role_name) return log.details_obj.role_name;
      }
      return log.details || t('logs.userlook.no_detail');
  };

  return createPortal(
    <div data-panel="user-look" onClick={onClose} style={{
      position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.35)', zIndex: 1000,
    }}>
    <div ref={dialogRef} role="dialog" aria-modal="true" aria-label={user.name || undefined} tabIndex={-1} onClick={(e) => e.stopPropagation()} style={{
      position: 'fixed', top: 0, right: 0, bottom: 0, width: 'min(450px, 100vw)',
      background: '#ffffff',
      borderLeft: '1px dashed rgba(17,21,8,0.3)', zIndex: 1000,
      display: 'flex', flexDirection: 'column', overflowX: 'hidden', boxShadow: '-10px 0 30px rgba(17,21,8,0.18)',
      animation: 'slideInRight 0.3s cubic-bezier(0.4, 0, 0.2, 1)'
    }}>
      {/* Kapanış Butonu */}
      <button onClick={onClose} aria-label={t('common.close_aria')} style={{
        position: 'absolute', top: '16px', right: '16px', background: 'rgba(17,21,8,0.1)',
        border: 'none', borderRadius: '50%', width: '32px', height: '32px', display: 'flex',
        alignItems: 'center', justifyContent: 'center', color: 'var(--text-primary)', cursor: 'pointer', transition: 'all 0.2s'
      }} onMouseOver={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.2)'}
         onMouseOut={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.1)'}>
        <X size={18} />
      </button>

      {/* Profil Header */}
      <div style={{ padding: '40px 24px 24px 24px', borderBottom: '1px solid var(--panel-border)', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
        <UserAvatar 
            src={user.avatar_url} 
            userId={user.id}
            size={80}
            style={{ border: '2px solid var(--panel-border-glow)', boxShadow: '0 0 20px rgba(0,0,0,0.3)', marginBottom: '16px' }} 
            alt="avatar" 
        />
        <h2 style={{ margin: '0 0 4px 0', fontSize: '1.4rem', overflowWrap: 'anywhere' }}>{user.name}</h2>
        <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem', fontFamily: 'monospace', marginBottom: '16px' }}>{user.id}</span>
        
        {/* Current Roles */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', justifyContent: 'center' }}>
          {loadingRoles ? (
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{t('logs.userlook.roles_loading')}</span>
          ) : currentRoles.length === 0 ? (
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{t('logs.userlook.role_not_found')}</span>
          ) : (
            currentRoles.map((role) => (
              <div key={role.role_id} style={{
                background: 'rgba(120,113,108,0.14)',
                border: '1px solid var(--accent-purple)',
                color: 'var(--text-primary)',
                padding: '4px 10px',
                borderRadius: '12px',
                fontSize: '0.75rem',
                display: 'flex',
                alignItems: 'center',
                gap: '4px'
              }}>
                <Tag size={12} /> {role.role_name}
              </div>
            ))
          )}
        </div>
      </div>

      {loadError && (
        <div role="alert" style={{ margin: '12px 24px 0', padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem' }}>
          {loadError}
        </div>
      )}
      {actionError && (
        <div role="alert" style={{ margin: '12px 24px 0', padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem' }}>
          {actionError}
        </div>
      )}
      {actionStatus && (
        <div role="status" aria-live="polite" style={{ margin: '12px 24px 0', padding: '12px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.2)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem' }}>
          {actionStatus}
        </div>
      )}

      {!canWrite && (<p id="userlook-readonly-note" style={{ padding: '8px 24px 0', color: 'var(--text-muted)', fontSize: '0.85rem' }}>{t('settings.page.save_reason_read_only')}</p>)}
      {/* Aksiyon Butonları (Moderasyon) */}
      <div style={{ padding: '16px 24px', display: 'flex', gap: '8px', borderBottom: '1px solid var(--panel-border)', background: 'rgba(17,21,8,0.02)' }}>
        <button disabled={actionLoading || !canWrite} title={!canWrite ? t('settings.page.save_reason_read_only') : undefined} aria-describedby={!canWrite ? 'userlook-readonly-note' : undefined} onClick={() => handleAction('mute')} style={{ flex: 1, background: 'rgba(234, 179, 8, 0.1)', border: '1px solid var(--accent-yellow)', color: 'var(--accent-yellow)', padding: '8px', borderRadius: '8px', cursor: 'pointer', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '6px', fontSize: '0.85rem', fontWeight: 600 }}>
          <ShieldAlert size={14} /> {t('logs.userlook.action_mute')}
        </button>
        <button disabled={actionLoading || !canWrite} title={!canWrite ? t('settings.page.save_reason_read_only') : undefined} aria-describedby={!canWrite ? 'userlook-readonly-note' : undefined} onClick={() => handleAction('kick')} style={{ flex: 1, background: 'rgba(249, 115, 22, 0.1)', border: '1px solid #c2410c', color: '#c2410c', padding: '8px', borderRadius: '8px', cursor: 'pointer', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '6px', fontSize: '0.85rem', fontWeight: 600 }}>
          <ShieldX size={14} /> {t('logs.userlook.action_kick')}
        </button>
        <button disabled={actionLoading || !canWrite} title={!canWrite ? t('settings.page.save_reason_read_only') : undefined} aria-describedby={!canWrite ? 'userlook-readonly-note' : undefined} onClick={() => handleAction('ban')} style={{ flex: 1, background: 'rgba(244, 63, 94, 0.1)', border: '1px solid var(--accent-red)', color: 'var(--accent-red)', padding: '8px', borderRadius: '8px', cursor: 'pointer', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '6px', fontSize: '0.85rem', fontWeight: 600 }}>
          <Hammer size={14} /> {t('logs.userlook.action_ban')}
        </button>
      </div>

      {/* Mini İstatistikler */}
      <div style={{ padding: '20px 24px', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', borderBottom: '1px solid var(--panel-border)' }}>
        <div style={{ background: 'rgba(17,21,8,0.03)', borderRadius: '12px', padding: '12px', textAlign: 'center', border: '1px solid var(--panel-border)' }}>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: '4px', textTransform: 'uppercase' }}>{t('logs.userlook.stat_voice')}</div>
          <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: 'var(--accent-blue)' }}>{stats.voiceCount}</div>
        </div>
        <div style={{ background: 'rgba(17,21,8,0.03)', borderRadius: '12px', padding: '12px', textAlign: 'center', border: '1px solid var(--panel-border)' }}>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: '4px', textTransform: 'uppercase' }}>{t('logs.userlook.stat_message')}</div>
          <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: 'var(--accent-yellow)' }}>{stats.msgCount}</div>
        </div>
        <div style={{ background: 'rgba(17,21,8,0.03)', borderRadius: '12px', padding: '12px', textAlign: 'center', border: '1px solid var(--panel-border)' }}>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: '4px', textTransform: 'uppercase' }}>{t('logs.userlook.stat_rule_violation')}</div>
          <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: 'var(--accent-red)' }}>{stats.modCount}</div>
        </div>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column' }}>
        
        {/* Admin Notları (Watchlist) */}
        <div style={{ padding: '24px', borderBottom: '1px solid var(--panel-border)' }}>
          <h3 style={{ margin: 0, fontSize: '1rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
            <Edit3 size={16} /> {t('logs.userlook.admin_notes_title')}
          </h3>
          
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '16px', maxHeight: '150px', overflowY: 'auto' }}>
            {loadingNotes ? (
              <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{t('logs.userlook.notes_loading')}</div>
            ) : notes.length === 0 ? (
              <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem', fontStyle: 'italic' }}>{t('logs.userlook.no_notes')}</div>
            ) : (
              notes.map((n, i) => (
                <div key={i} style={{ background: 'rgba(59, 130, 246, 0.1)', borderLeft: '3px solid var(--accent-blue)', padding: '8px 12px', borderRadius: '4px', position: 'relative' }}>
                  <div style={{ fontSize: '0.9rem', color: 'var(--text-primary)', marginBottom: '4px', paddingRight: '24px', overflowWrap: 'anywhere' }}>{n.note}</div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{n.added_by} • {n.created_at}</div>
                  {canWrite && (n.admin_id === currentAdminId || isOwner) && currentAdminId && (
                    <button 
                      onClick={() => handleDeleteNote(n.id)}
                      style={{ position: 'absolute', top: '8px', right: '8px', background: 'transparent', border: 'none', color: 'var(--accent-red)', cursor: 'pointer', padding: '4px' }}
                      title={t('logs.userlook.delete_note_title')}
                      aria-label={t('logs.userlook.delete_note_title')}
                    >
                      <Trash2 size={14} />
                    </button>
                  )}
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleAddNote} style={{ display: 'flex', gap: '8px' }}>
            <input
              disabled={!canWrite}
              aria-label={t('logs.userlook.new_note_placeholder')}
              type="text" 
              value={newNote} 
              onChange={(e) => setNewNote(e.target.value)} 
              placeholder={t('logs.userlook.new_note_placeholder')} 
              style={{ flex: 1, background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', padding: '10px 12px', borderRadius: '8px', fontSize: '0.9rem', outline: 'none' }} 
            />
            <button type="submit" disabled={!canWrite} title={!canWrite ? t('settings.page.save_reason_read_only') : undefined} aria-label={t('logs.userlook.send_note_aria')} style={{ background: 'var(--accent-blue)', border: 'none', color: '#fff', padding: '0 16px', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Send size={16} />
            </button>
          </form>
        </div>

        {/* Timeline Gövdesi */}
        <div style={{ padding: '24px' }}>
          <h3 style={{ margin: 0, fontSize: '1rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '20px' }}>
            <Calendar size={16} /> {t('logs.userlook.recent_activity')}
          </h3>
          
          {userLogs.length === 0 ? (
            <div style={{ textAlign: 'center', color: 'var(--text-muted)', marginTop: '20px' }}>{t('logs.userlook.no_logs')}</div>
          ) : (
            <div style={{ position: 'relative', paddingLeft: '20px' }}>
              {/* Timeline çizgisi */}
              <div style={{ position: 'absolute', left: '7px', top: '0', bottom: '0', width: '2px', background: 'var(--panel-border)' }}></div>
              
              {userLogs.slice(0, 100).map((log, idx) => {
                const meta = getEventMeta(log.event_type || '');
                return (
                  <div key={idx} style={{ position: 'relative', marginBottom: '24px' }}>
                    {/* Nokta */}
                    <div style={{ position: 'absolute', left: '-20px', top: '0', width: '16px', height: '16px', borderRadius: '50%', background: meta.bg, border: `2px solid ${meta.color}`, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 2 }}>
                      <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: meta.color }}></div>
                    </div>
                    
                    {/* İçerik */}
                    <div style={{ background: 'rgba(17,21,8,0.02)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '12px', marginLeft: '12px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                        <span style={{ fontSize: '0.8rem', color: meta.color, display: 'flex', alignItems: 'center', gap: '6px', fontWeight: '600', textTransform: 'uppercase' }}>
                          {meta.icon} {log.event_type?.replace(/_/g, ' ') || t('logs.userlook.unknown_event')}
                        </span>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{formatTime(log.timestamp)}</span>
                      </div>
                      <div style={{ fontSize: '0.9rem', color: 'var(--text-primary)', wordBreak: 'break-word', whiteSpace: 'pre-wrap', lineHeight: '1.4' }}>
                        {parseDetails(log)}
                      </div>
                    </div>
                  </div>
                )
              })}
              {userLogs.length > 100 && (
                  <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '10px' }}>
                      {t('logs.userlook.more_actions', { count: userLogs.length - 100 })}
                  </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
    </div>,
    document.body
  );
};

export default UserLookPanel;
