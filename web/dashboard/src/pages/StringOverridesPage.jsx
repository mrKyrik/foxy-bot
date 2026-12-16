import { useState, useEffect, useContext, useCallback } from 'react';
import { Type, Trash2 } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';

// GAP G16: per-guild overrides for the curated welcome/onboarding
// strings (core/string_overrides.OVERRIDABLE_KEYS). Blank text falls
// back to the locale default. The same overrides are manageable in
// Discord via Welcome -> Custom texts.
//
// Each raw key is shown with a human label + hint describing WHEN the
// text appears in the bot (source: core/onboarding.py
// build_welcome_embed / build_landing_embed and
// Events/onboarding.py's welcome ping line; the short labels mirror
// core/string_overrides.OVERRIDABLE_KEYS -> setup.welcome_override.*).
// The raw key itself is demoted to a small caption, and the current
// default text (API default_text, resolved from the bot locale
// catalog) is shown as a preview instead of a bare "(default text)".
const STRINGOVR_META = {
  'tour.welcome_title': {
    labelKey: 'pages.stringovr.label_tour_welcome_title',
    hintKey: 'pages.stringovr.hint_tour_welcome_title',
  },
  'tour.welcome_body': {
    labelKey: 'pages.stringovr.label_tour_welcome_body',
    hintKey: 'pages.stringovr.hint_tour_welcome_body',
  },
  'tour.welcome_guidance': {
    labelKey: 'pages.stringovr.label_tour_welcome_guidance',
    hintKey: 'pages.stringovr.hint_tour_welcome_guidance',
  },
  'tour.footer_private': {
    labelKey: 'pages.stringovr.label_tour_footer_private',
    hintKey: 'pages.stringovr.hint_tour_footer_private',
  },
  'events.welcome_ping': {
    labelKey: 'pages.stringovr.label_events_welcome_ping',
    hintKey: 'pages.stringovr.hint_events_welcome_ping',
  },
};

const StringOverridesPage = () => {
  const { activeGuildId, guildPermission } = useContext(GuildContext);
  const { t } = useLocale();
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
      setLoadError(getRequestError(error, t('pages.stringovr.load_error')));
    }
    setLoading(false);
  }, [activeGuildId, t]);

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
      setSaveError(getRequestError(error, t('pages.stringovr.save_error')));
    }
  };

  const handleDelete = async (key) => {
    setSaveError('');
    try {
      await axios.delete(`${API_BASE_URL}/string-overrides/${activeGuildId}/${key}`);
      await fetchData();
    } catch (error) {
      setSaveError(getRequestError(error, t('pages.stringovr.reset_error')));
    }
  };

  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const buttonStyle = { padding: '8px 14px', borderRadius: '8px', border: 'none', background: '#5865F2', color: '#ffffff', cursor: 'pointer' };
  const ghostStyle = { padding: '8px 14px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'none', color: '#dc2626', cursor: 'pointer' };

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('pages.stringovr.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Type size={22} /> {t('pages.stringovr.title')}
      </h2>
      <p style={{ color: 'var(--text-muted)' }}>
        {t('pages.stringovr.intro_before')}<code>Welcome -&gt; Custom texts</code>{t('pages.stringovr.intro_after')}
      </p>

      {loadError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{loadError}</div>}
      {saveError && <div style={{ color: '#dc2626', marginBottom: '12px' }}>{saveError}</div>}

      {loading ? (
        <p>{t('common.loading')}</p>
      ) : keys.length === 0 ? (
        <p style={{ color: 'var(--text-muted)' }}>{t('pages.stringovr.empty')}</p>
      ) : (
        <div style={{ display: 'grid', gap: '16px', maxWidth: '760px' }}>
          {keys.map((entry) => {
            const meta = STRINGOVR_META[entry.key];
            const label = meta ? t(meta.labelKey) : entry.key;
            const hintId = `stringovr-hint-${entry.key}`;
            const defaultId = `stringovr-default-${entry.key}`;
            const defaultText = entry.default_text || '';
            return (
            <div key={entry.key} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: '12px' }}>
                <label htmlFor={`stringovr-${entry.key}`} style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '1rem' }}>
                  {label}
                </label>
                {savedKey === entry.key && <span style={{ color: '#16a34a', fontSize: '13px' }}>{t('common.saved')}</span>}
              </div>
              {meta && (
                <p id={hintId} style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', marginTop: '6px', marginBottom: 0 }}>
                  {t(meta.hintKey)}
                </p>
              )}
              <textarea
                id={`stringovr-${entry.key}`}
                aria-describedby={meta ? `${hintId} ${defaultId}` : defaultId}
                style={{ ...inputStyle, marginTop: '10px', resize: 'vertical' }}
                rows={3}
                value={drafts[entry.key] || ''}
                disabled={!canWrite}
                onChange={(e) => setDrafts({ ...drafts, [entry.key]: e.target.value })}
                placeholder={defaultText || t('pages.stringovr.default_placeholder')}
              />
              <p id={defaultId} style={{ color: 'var(--text-muted)', fontSize: '0.8125rem', marginTop: '8px', marginBottom: 0, whiteSpace: 'pre-wrap' }}>
                <span style={{ fontWeight: 600 }}>{t('pages.stringovr.current_default_label')}</span>{' '}
                {defaultText || t('pages.stringovr.default_placeholder')}
              </p>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.75rem', marginTop: '6px', marginBottom: 0 }}>
                <code>{entry.key}</code>
              </p>
              {canWrite && (
                <div style={{ display: 'flex', gap: '8px', marginTop: '10px' }}>
                  <button style={buttonStyle} onClick={() => handleSave(entry.key)}>{t('common.save')}</button>
                  <button style={ghostStyle} onClick={() => handleDelete(entry.key)} title={t('pages.stringovr.reset_title')}>
                    <Trash2 size={14} /> {t('pages.stringovr.reset')}
                  </button>
                </div>
              )}
            </div>
            );
          })}
        </div>
      )}
      {!canWrite && <p style={{ color: 'var(--text-muted)', marginTop: '12px' }}>{t('pages.stringovr.no_write')}</p>}
    </div>
  );
};

export default StringOverridesPage;
