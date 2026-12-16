import { useState, useEffect, useContext, useCallback, useMemo } from 'react';
import { Keyboard, Plus, Trash2, Sparkles } from 'lucide-react';
import { GuildContext } from '../GuildContext';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { TEMPLATE_VARIABLES, renderPreviewText } from './customCommandVariables.js';

// GAP G14: static custom commands. A trigger word typed with the bot
// prefix (f.<trigger>) makes the bot send the saved response; triggers
// are prefix-only by design and never become slash commands. The same
// definitions are manageable in Discord via f.ozelkomut ekle/sil/liste.
//
// Comprehension layer (flow13-customcmd): labels, hints, a live
// preview rendering template variables with sample values, inline
// validation mirroring core/custom_commands.py validators, and
// humanized save errors.
//
// Template variables (flow13-cmdvars), verified in
// core/custom_commands.py + main.py:_try_custom_command:
// {user} {username} {server} {channel} {args} are substituted at
// send time BEFORE sanitise_response breaks @everyone/@here, and the
// 2000-char cap applies after substitution. Unknown placeholders
// stay literal. The cheat-sheet chips insert exactly the implemented
// set and the preview mirrors the bot rendering via
// customCommandVariables.js (substitute -> sanitise -> cap).
const MAX_TRIGGER_CHARS = 32;
const MAX_RESPONSE_CHARS = 2000;
const MAX_COOLDOWN_SECONDS = 86400;
const RESERVED_TRIGGERS = new Set(['ozelkomut', 'özelkomut', 'customcommand', 'customcommands']);
// Mirror of core.custom_commands._TRIGGER_RE: letter first, then letters/digits/_/-
const TRIGGER_RE = /^[^\W_][\w-]*$/u;

function normaliseTrigger(raw) {
  if (typeof raw !== 'string') return '';
  let word = raw.trim();
  let changed = true;
  while (changed && word) {
    changed = false;
    const lowered = word.toLowerCase();
    for (const prefix of ['f.', '!', '/']) {
      if (lowered.startsWith(prefix) && word.length > prefix.length) {
        word = word.slice(prefix.length).trim();
        changed = true;
        break;
      }
    }
  }
  return word.toLowerCase();
}

function validateTrigger(raw) {
  const word = normaliseTrigger(raw);
  if (!word) return 'empty';
  if (word.length > MAX_TRIGGER_CHARS) return 'too_long';
  if (!TRIGGER_RE.test(word)) return 'bad_chars';
  if (RESERVED_TRIGGERS.has(word)) return 'reserved';
  return null;
}

// (sanitiseForPreview / substitute + preview rendering live in
// customCommandVariables.js, mirroring core/custom_commands.py.)

// Map API detail codes to localized sentences. Raw backend strings /
// codes are never rendered; unknown failures fall back to the generic
// localized save_error.
function humanizeSaveError(error, t) {
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string') {
    const triggerReason = detail.match(/^Invalid trigger \((empty|too_long|bad_chars|reserved)\)\./);
    if (triggerReason) return t(`pages.customcmd.err_trigger_${triggerReason[1]}`);
    if (detail.startsWith('That trigger collides with a built-in bot command')) {
      return t('pages.customcmd.err_save_collision');
    }
    const responseReason = detail.match(/^Invalid response \((empty|too_long)\)\./);
    if (responseReason) return t(`pages.customcmd.err_response_${responseReason[1]}`);
    if (detail.startsWith('Invalid cooldown seconds')) return t('pages.customcmd.err_cooldown_range');
    if (detail.startsWith('Invalid required role')) return t('pages.customcmd.err_save_role');
  }
  if (status === 404) return t('pages.customcmd.err_save_not_found');
  return t('pages.customcmd.save_error');
}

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

  // Inline validation, mirroring the bot validators (see header note).
  const normalisedTrigger = normaliseTrigger(formData.trigger_name);
  const triggerReason = formData.trigger_name ? validateTrigger(formData.trigger_name) : null;
  const isDuplicate = Boolean(normalisedTrigger) && !triggerReason
    && commands.some((cmd) => String(cmd.trigger_name).toLowerCase() === normalisedTrigger);
  const responseReason = !formData.response_text.trim()
    ? null // empty is only an error once the user tries to save
    : (formData.response_text.length > MAX_RESPONSE_CHARS ? 'too_long' : null);
  const cooldownValue = parseInt(formData.cooldown_seconds, 10);
  const cooldownInvalid = formData.cooldown_seconds !== ''
    && (Number.isNaN(cooldownValue) || cooldownValue < 0 || cooldownValue > MAX_COOLDOWN_SECONDS);

  const previewText = useMemo(
    () => renderPreviewText(formData.response_text),
    [formData.response_text],
  );

  // Click-to-insert chip: append the variable token to the response
  // draft (space-separated), then focus the textarea.
  const insertTemplateVariable = (name) => {
    const token = `{${name}}`;
    setFormData((prev) => ({
      ...prev,
      response_text: prev.response_text && !/\s$/.test(prev.response_text)
        ? `${prev.response_text} ${token}`
        : `${prev.response_text}${token}`,
    }));
    if (typeof document !== 'undefined') {
      document.getElementById('customcmd-response')?.focus();
    }
  };

  const roleName = (roleId) => {
    if (!roleId) return t('pages.customcmd.everyone');
    const role = roles.find((r) => String(r.id) === String(roleId));
    return role ? `@${role.name}` : roleId;
  };

  const fillExampleTemplate = () => {
    setFormData({
      trigger_name: t('pages.customcmd.example_trigger'),
      response_text: t('pages.customcmd.example_response'),
      use_embed: false,
      cooldown_seconds: 0,
      cooldown_scope: 'user',
      required_role_id: '',
    });
    setFormError('');
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setFormError('');
    // Block locally-known-invalid input before submit; the API remains
    // authoritative (built-in collisions etc. come back humanized).
    const reason = validateTrigger(formData.trigger_name);
    if (reason) { setFormError(t(`pages.customcmd.err_trigger_${reason}`)); return; }
    if (!formData.response_text.trim()) { setFormError(t('pages.customcmd.err_response_empty')); return; }
    if (formData.response_text.length > MAX_RESPONSE_CHARS) { setFormError(t('pages.customcmd.err_response_too_long')); return; }
    if (cooldownInvalid) { setFormError(t('pages.customcmd.err_cooldown_range')); return; }
    const payload = {
      ...formData,
      trigger_name: normalisedTrigger,
      cooldown_seconds: parseInt(formData.cooldown_seconds, 10) || 0,
      required_role_id: formData.required_role_id || null,
    };
    try {
      await axios.post(`${API_BASE_URL}/custom-commands/${activeGuildId}`, payload);
      setFormData({ trigger_name: '', response_text: '', use_embed: false, cooldown_seconds: 0, cooldown_scope: 'user', required_role_id: '' });
      await fetchData();
    } catch (error) {
      setFormError(humanizeSaveError(error, t));
    }
  };

  const handleDelete = async (triggerName) => {
    if (!window.confirm(t('pages.customcmd.delete_confirm', { trigger: triggerName }))) return;
    try {
      await axios.delete(`${API_BASE_URL}/custom-commands/${activeGuildId}/${triggerName}`);
      await fetchData();
    } catch (error) {
      setLoadError(error?.response?.status === 404
        ? t('pages.customcmd.err_save_not_found')
        : getRequestError(error, t('pages.customcmd.delete_error')));
    }
  };

  const inputStyle = { width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' };
  const hintStyle = { color: 'var(--text-muted)', fontSize: '13px', margin: '6px 0 0' };
  const fieldLabelStyle = { fontWeight: 600, display: 'block', marginBottom: '6px' };
  const errorStyle = { color: '#b91c1c', fontSize: '13px', margin: '6px 0 0' };
  const warningStyle = { color: '#b45309', fontSize: '13px', margin: '6px 0 0' };

  return (
    <div style={{ padding: '24px' }}>
      <h1 className="visually-hidden">{t('pages.customcmd.title')}</h1>
      <h2 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Keyboard size={22} /> {t('pages.customcmd.title')}
      </h2>

      {/* (1) Header explainer: what / example / where */}
      <div style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px', marginBottom: '20px', maxWidth: '820px' }}>
        <strong>{t('pages.customcmd.explainer_title')}</strong>
        <p style={{ margin: '8px 0' }}>{t('pages.customcmd.explainer_what')}</p>
        <p style={{ margin: '8px 0' }}>
          {t('pages.customcmd.explainer_example_label')}{' '}
          <code>f.{t('pages.customcmd.example_trigger')}</code> →{' '}
          <span>{t('pages.customcmd.example_response')}</span>
        </p>
        <p style={{ margin: '8px 0 0', color: 'var(--text-muted)' }}>
          {t('pages.customcmd.explainer_where')}{' '}
          <code>f.ozelkomut ekle/sil/liste</code>
        </p>
      </div>

      {/* (2) Variable cheat-sheet — chips insert the implemented set */}
      <div style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px', marginBottom: '20px', maxWidth: '820px' }}>
        <strong>{t('pages.customcmd.variables_title')}</strong>
        <p style={{ margin: '8px 0' }}>{t('pages.customcmd.variables_body')}</p>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', margin: '8px 0' }}>
          {TEMPLATE_VARIABLES.map((name) => (
            <button
              key={name}
              type="button"
              disabled={!canWrite}
              onClick={() => insertTemplateVariable(name)}
              aria-label={t('pages.customcmd.variables_insert_aria', { variable: `{${name}}` })}
              title={t('pages.customcmd.variables_insert_aria', { variable: `{${name}}` })}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '6px 10px', borderRadius: '999px', border: '1px solid var(--panel-border)', background: 'var(--card-bg, #ffffff)', cursor: canWrite ? 'pointer' : 'default' }}
            >
              <code>{`{${name}}`}</code>
              <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>{t(`pages.customcmd.var_${name}_desc`)}</span>
            </button>
          ))}
        </div>
        <p style={{ margin: '8px 0' }}>{t('pages.customcmd.variables_unknown')}</p>
        <p style={{ margin: '8px 0 0', color: 'var(--text-muted)' }}>
          <code>@everyone</code> / <code>@here</code> — {t('pages.customcmd.variables_mentions')}
        </p>
      </div>

      {loadError && <div style={{ color: '#b91c1c', marginBottom: '12px' }}>{loadError}</div>}
      {loading ? (
        <p>{t('common.loading')}</p>
      ) : commands.length === 0 ? (
        <div style={{ marginBottom: '28px' }}>
          <p style={{ color: 'var(--text-muted)' }}>{t('pages.customcmd.empty')}</p>
          {canWrite && (
            <button type="button" onClick={fillExampleTemplate} style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '8px 14px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'var(--card-bg, #ffffff)', cursor: 'pointer' }}>
              <Sparkles size={16} /> {t('pages.customcmd.empty_template_button')}
            </button>
          )}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '20px', marginBottom: '28px' }}>
          {commands.map((cmd) => (
            <div key={cmd.trigger_name} style={{ background: 'var(--card-bg, #ffffff)', border: '1px solid var(--panel-border)', borderRadius: '12px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <strong><code>f.{cmd.trigger_name}</code></strong>
                {canWrite && (
                  <button onClick={() => handleDelete(cmd.trigger_name)} title={t('pages.customcmd.delete')} aria-label={t('pages.customcmd.delete')} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#b91c1c' }}>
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
        <form onSubmit={handleCreate} style={{ display: 'grid', gap: '12px', maxWidth: '640px' }} noValidate>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Plus size={18} /> {t('pages.customcmd.new_title')}</h3>
          {formError && <div style={{ color: '#b91c1c' }} role="alert">{formError}</div>}

          <div>
            <label htmlFor="customcmd-trigger" style={fieldLabelStyle}>{t('pages.customcmd.label_trigger')}</label>
            <input id="customcmd-trigger" style={inputStyle} aria-describedby="customcmd-trigger-hint" placeholder={t('pages.customcmd.trigger_placeholder')} value={formData.trigger_name} onChange={(e) => setFormData({ ...formData, trigger_name: e.target.value })} />
            <p id="customcmd-trigger-hint" style={hintStyle}>{t('pages.customcmd.hint_trigger')}</p>
            {triggerReason && <p style={errorStyle} role="alert">{t(`pages.customcmd.err_trigger_${triggerReason}`)}</p>}
            {isDuplicate && <p style={warningStyle}>{t('pages.customcmd.warn_duplicate', { trigger: normalisedTrigger })}</p>}
          </div>

          <div>
            <label htmlFor="customcmd-response" style={fieldLabelStyle}>{t('pages.customcmd.label_response')}</label>
            <textarea id="customcmd-response" style={inputStyle} aria-describedby="customcmd-response-hint" placeholder={t('pages.customcmd.response_placeholder')} rows={4} value={formData.response_text} onChange={(e) => setFormData({ ...formData, response_text: e.target.value })} />
            <p id="customcmd-response-hint" style={hintStyle}>
              {t('pages.customcmd.hint_response')}{' '}
              {t('pages.customcmd.char_count', { count: formData.response_text.length, limit: MAX_RESPONSE_CHARS })}
            </p>
            {responseReason && <p style={errorStyle} role="alert">{t(`pages.customcmd.err_response_${responseReason}`)}</p>}
          </div>

          {/* (3) Live preview — variables rendered with sample values */}
          <div aria-live="polite" style={{ border: '1px dashed var(--panel-border)', borderRadius: '12px', padding: '12px 16px' }}>
            <strong style={{ fontSize: '13px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>{t('pages.customcmd.preview_title')}</strong>
            <p style={{ margin: '8px 0', color: 'var(--text-muted)' }}>{t('pages.customcmd.preview_sample_note')}</p>
            <p style={{ margin: '8px 0', color: 'var(--text-muted)' }}>
              <code>f.{normalisedTrigger || '…'}</code>
            </p>
            {previewText ? (
              formData.use_embed ? (
                <div style={{ borderLeft: '4px solid #5865F2', background: 'var(--card-bg, #ffffff)', padding: '10px 12px', borderRadius: '8px', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{previewText}</div>
              ) : (
                <p style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{previewText}</p>
              )
            ) : (
              <p style={{ margin: 0, color: 'var(--text-muted)' }}>{t('pages.customcmd.preview_empty')}</p>
            )}
          </div>

          <div>
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <input type="checkbox" checked={formData.use_embed} onChange={(e) => setFormData({ ...formData, use_embed: e.target.checked })} />
              {t('pages.customcmd.use_embed_label')}
            </label>
            <p style={hintStyle}>{t('pages.customcmd.hint_embed')}</p>
          </div>

          <div>
            <label htmlFor="customcmd-cooldown" style={fieldLabelStyle}>{t('pages.customcmd.label_cooldown')}</label>
            <div style={{ display: 'flex', gap: '12px' }}>
              <input id="customcmd-cooldown" style={inputStyle} aria-describedby="customcmd-cooldown-hint" type="number" min="0" max="86400" placeholder={t('pages.customcmd.cooldown_placeholder')} value={formData.cooldown_seconds} onChange={(e) => setFormData({ ...formData, cooldown_seconds: e.target.value })} />
            </div>
            <p id="customcmd-cooldown-hint" style={hintStyle}>{t('pages.customcmd.hint_cooldown')}</p>
            {cooldownInvalid && <p style={errorStyle} role="alert">{t('pages.customcmd.err_cooldown_range')}</p>}
          </div>

          <div>
            <label htmlFor="customcmd-scope" style={fieldLabelStyle}>{t('pages.customcmd.label_scope')}</label>
            <select id="customcmd-scope" style={inputStyle} aria-describedby="customcmd-scope-hint" value={formData.cooldown_scope} onChange={(e) => setFormData({ ...formData, cooldown_scope: e.target.value })}>
              <option value="user">{t('pages.customcmd.per_member')}</option>
              <option value="channel">{t('pages.customcmd.per_channel')}</option>
            </select>
            <p id="customcmd-scope-hint" style={hintStyle}>{t('pages.customcmd.hint_scope')}</p>
          </div>

          <div>
            <label htmlFor="customcmd-role" style={fieldLabelStyle}>{t('pages.customcmd.label_role')}</label>
            <select id="customcmd-role" style={inputStyle} aria-describedby="customcmd-role-hint" value={formData.required_role_id} onChange={(e) => setFormData({ ...formData, required_role_id: e.target.value })}>
              <option value="">{t('pages.customcmd.role_meta', { role: t('pages.customcmd.everyone') })}</option>
              {roles.filter((r) => !r.managed).map((role) => (
                <option key={role.id} value={role.id}>@{role.name}</option>
              ))}
            </select>
            <p id="customcmd-role-hint" style={hintStyle}>{t('pages.customcmd.hint_role')}</p>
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
