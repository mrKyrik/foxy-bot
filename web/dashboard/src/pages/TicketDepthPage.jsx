import { useState, useEffect, useContext, useCallback } from 'react';
import { Ticket, Lightbulb } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { buildTicketDepthPayload, isAutocloseOff } from '../utils/ticketDepthPayload';

// GAP G9R ticket depth (rating / reminder / autoclose) + GAP-B1
// suggestion channels. Bot counterparts: ticket rating/reminder/
// autoclose commands and suggest channel/logchannel. Suggestion
// writes are owner-only here too, mirroring kumiho_check("owner");
// ticket depth writes use panel write like the other ticket settings.
const TicketDepthPage = () => {
  const { activeGuildId, guildPermission, channelMap } = useContext(GuildContext);
  const { t } = useLocale();
  const canWrite = guildPermission === 'owner' || guildPermission === 'write';
  const isOwner = guildPermission === 'owner';
  const [depth, setDepth] = useState(null);
  const [suggestions, setSuggestions] = useState({ channel_id: '', log_channel_id: '' });
  const [textChannels, setTextChannels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [saveError, setSaveError] = useState('');
  const [saved, setSaved] = useState('');

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [depthRes, suggRes, channelsRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/settings/ticket-depth/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/settings/suggestions/${activeGuildId}`),
        // Picker data (SettingsPage/FormManagementPage pattern); failure
        // must not block the page -- the manual-ID fallback stays usable.
        axios.get(`${API_BASE_URL}/discord-channels/${activeGuildId}`).catch(() => null),
      ]);
      const picked = channelsRes?.data?.text_channels || channelsRes?.data?.channels || [];
      setTextChannels(Array.isArray(picked) ? picked.filter((c) => c && (c.channel_id || c.id)) : []);
      setDepth(depthRes.data);
      setSuggestions({
        channel_id: suggRes.data.channel_id || '',
        log_channel_id: suggRes.data.log_channel_id || '',
      });
      setLoadError('');
    } catch (error) {
      setLoadError(getRequestError(error, t('pages.ticketdepth.load_error')));
    }
    setLoading(false);
  }, [activeGuildId, t]);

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
      // Blank numeric fields are omitted (keep stored value) — see
      // buildTicketDepthPayload; never coerce blank to 0.
      await axios.post(`${API_BASE_URL}/settings/ticket-depth/${activeGuildId}`, buildTicketDepthPayload(depth));
      setSaved('depth');
    } catch (error) {
      setSaveError(getRequestError(error, t('pages.ticketdepth.depth_save_error')));
    }
  };

  const handleSuggestionSave = async (e) => {
    e.preventDefault();
    setSaveError('');
    setSaved('');
    try {
      const cleanId = (v) => (v || '').trim().replace(/^<#(\d+)>$/, '$1');
      await axios.post(`${API_BASE_URL}/settings/suggestions/${activeGuildId}`, {
        channel_id: cleanId(suggestions.channel_id),
        log_channel_id: cleanId(suggestions.log_channel_id),
      });
      setSaved('suggestions');
    } catch (error) {
      setSaveError(getRequestError(error, t('pages.ticketdepth.suggestion_save_error')));
    }
  };

  const setDepthField = (field, value) => setDepth({ ...depth, [field]: value });
  const channelNameFor = (id) => {
    const found = textChannels.find((c) => String(c.channel_id || c.id) === String(id));
    return (found && (found.channel_name || found.name)) || channelMap?.[String(id)] || null;
  };
  const renderSuggestionChannelField = (field, labelKey, selectId) => {
    const value = suggestions[field] || '';
    return (
      <div>
        <label style={labelStyle} htmlFor={selectId}>{t(labelKey)}</label>
        <select
          id={selectId}
          style={inputStyle}
          value={value}
          disabled={!isOwner}
          onChange={(e) => setSuggestions({ ...suggestions, [field]: e.target.value })}
        >
          <option value="">{t('common.no_channel_selected')}</option>
          {value && !channelNameFor(value) && (
            <option value={value} disabled>{t('pages.ticketdepth.suggestion_unknown_channel', { id: value })}</option>
          )}
          {textChannels.map((ch) => {
            const chId = String(ch.channel_id || ch.id);
            return <option key={chId} value={chId}># {ch.channel_name || ch.name}</option>;
          })}
        </select>
        {textChannels.length === 0 && (
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '6px', marginBottom: 0 }}>{t('common.channel_list_empty')}</p>
        )}
        {value && channelNameFor(value) && (
          <div style={{ fontSize: '0.85rem', color: 'var(--color-cyan)', marginTop: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            {t('pages.ticketdepth.suggestion_selected_name', { name: channelNameFor(value) })}
            {isOwner && (
              <button type="button" style={{ color: 'var(--accent-red)', cursor: 'pointer', fontWeight: 600, fontFamily: 'inherit', fontSize: 'inherit', border: 'none', padding: '4px 8px', background: 'rgba(244, 63, 94, 0.1)', borderRadius: '6px' }} onClick={() => setSuggestions({ ...suggestions, [field]: '' })}>
                {t('common.clear')}
              </button>
            )}
          </div>
        )}
        <details style={{ marginTop: '8px' }}>
          <summary style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', cursor: 'pointer' }}>{t('pages.ticketdepth.suggestion_manual_summary')}</summary>
          <input
            id={`${selectId}-manual`}
            style={{ ...inputStyle, marginTop: '8px' }}
            value={value}
            disabled={!isOwner}
            inputMode="numeric"
            onChange={(e) => setSuggestions({ ...suggestions, [field]: e.target.value })}
            placeholder={t('pages.ticketdepth.channel_id_placeholder')}
            aria-label={t(labelKey)}
          />
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '6px', marginBottom: 0 }}>{t('pages.ticketdepth.suggestion_manual_hint')}</p>
        </details>
      </div>
    );
  };
  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const labelStyle = { display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 };
  const hintStyle = { color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '6px', marginBottom: 0 };
  const buttonStyle = { padding: '10px 18px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' };
  const cardStyle = { background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '20px', marginBottom: '24px' };

  if (loading) return <div style={{ padding: '24px' }}><h1 className="visually-hidden">{t('pages.ticketdepth.title')}</h1><p>{t('common.loading')}</p></div>;

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('pages.ticketdepth.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Ticket size={22} /> {t('pages.ticketdepth.title')}
      </h2>
      {loadError && <div style={{ color: '#b91c1c', marginBottom: '12px' }}>{loadError}</div>}
      {saveError && <div style={{ color: '#b91c1c', marginBottom: '12px' }}>{saveError}</div>}

      {depth && (
        <form onSubmit={handleDepthSave} style={cardStyle}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
            <Ticket size={18} /> {t('pages.ticketdepth.depth_title')}
          </h3>
          <p style={{ color: 'var(--text-muted)' }}>
            {t('pages.ticketdepth.depth_desc_before')}<code>ticket rating/reminder/autoclose</code>{t('pages.ticketdepth.depth_desc_after')}
          </p>
          {saved === 'depth' && <div style={{ color: '#15803d', marginBottom: '12px' }}>{t('pages.ticketdepth.depth_saved')}</div>}
          <div style={{ display: 'grid', gap: '12px', maxWidth: '480px' }}>
            <div>
              <label style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <input type="checkbox" checked={Boolean(depth.rating_enabled)} disabled={!canWrite} onChange={(e) => setDepthField('rating_enabled', e.target.checked)} />
                {t('pages.ticketdepth.rating_label')}
              </label>
              <p style={hintStyle}>{t('pages.ticketdepth.rating_hint')}</p>
            </div>
            <div>
              <label style={labelStyle} htmlFor="ticket-reminder">{t('pages.ticketdepth.reminder_label')}</label>
              <input id="ticket-reminder" style={inputStyle} type="number" min="0" max="8760" value={depth.reminder_hours} disabled={!canWrite} onChange={(e) => setDepthField('reminder_hours', e.target.value)} />
              <p style={hintStyle}>{t('pages.ticketdepth.reminder_hint')}</p>
            </div>
            <div>
              <label style={labelStyle} htmlFor="ticket-autoclose">{t('pages.ticketdepth.autoclose_label')}</label>
              <input id="ticket-autoclose" style={inputStyle} type="number" min="0" max="8760" value={depth.autoclose_hours} disabled={!canWrite} onChange={(e) => setDepthField('autoclose_hours', e.target.value)} />
            </div>
            <div>
              <label style={labelStyle} htmlFor="ticket-grace">{t('pages.ticketdepth.grace_label')}</label>
              <input id="ticket-grace" style={{ ...inputStyle, ...(isAutocloseOff(depth.autoclose_hours) ? { opacity: 0.6 } : {}) }} type="number" min="0" max="8760" value={depth.autoclose_grace_hours} disabled={!canWrite || isAutocloseOff(depth.autoclose_hours)} onChange={(e) => setDepthField('autoclose_grace_hours', e.target.value)} />
              <p style={hintStyle}>{t('pages.ticketdepth.grace_hint')}</p>
              {isAutocloseOff(depth.autoclose_hours) && (
                <p style={hintStyle}>{t('pages.ticketdepth.grace_inert_hint')}</p>
              )}
            </div>
            <p style={hintStyle}>{t('pages.ticketdepth.blank_hint')}</p>
            {canWrite && <button type="submit" style={buttonStyle}>{t('common.save')}</button>}
          </div>
        </form>
      )}

      <form onSubmit={handleSuggestionSave} style={cardStyle}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: 0 }}>
          <Lightbulb size={18} /> {t('pages.ticketdepth.suggestions_title')}
        </h3>
        <p style={{ color: 'var(--text-muted)' }}>
          {t('pages.ticketdepth.suggestions_desc_before')}<code>suggest channel</code>{t('pages.ticketdepth.suggestions_desc_mid')}<code>suggest logchannel</code>{t('pages.ticketdepth.suggestions_desc_after')}
        </p>
        {saved === 'suggestions' && <div style={{ color: '#15803d', marginBottom: '12px' }}>{t('pages.ticketdepth.suggestions_saved')}</div>}
          {!isOwner && <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: 0 }}>{t('pages.ticketdepth.suggestions_owner_note')}</p>}
          <div style={{ display: 'grid', gap: '12px', maxWidth: '480px' }}>
            {renderSuggestionChannelField('channel_id', 'pages.ticketdepth.suggest_channel_label', 'suggest-channel')}
            {renderSuggestionChannelField('log_channel_id', 'pages.ticketdepth.suggest_log_label', 'suggest-log')}
            {isOwner && <button type="submit" style={buttonStyle}>{t('common.save')}</button>}
          </div>
      </form>
    </div>
  );
};

export default TicketDepthPage;
