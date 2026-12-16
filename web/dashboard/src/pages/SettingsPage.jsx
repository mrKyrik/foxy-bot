import React, { useState, useEffect, useContext, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import { motion } from 'framer-motion';
import { Settings, MessageSquare, Mic, Shield, Server, AlertTriangle, Ticket, UserCheck, UserPlus, Users, Hash, Loader, Headphones, Trash2, CheckCircle, FileText, Trophy, Plus, Sparkles, Search } from 'lucide-react';
import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { SUPPORTED_LOCALES, LANGUAGE_NAMES } from '../i18n/i18n.js';
import { SETTINGS_SEARCH_INDEX, filterSettingsSearch, SETTINGS_CATEGORY_ANCHOR } from '../utils/settingsSearch.js';

const MultiSelectDropdown = ({ options, selected, onChange, placeholder, ariaLabel, id, disabled = false }) => {
  const { t } = useLocale();
  const [open, setOpen] = React.useState(false);
  const [activeIndex, setActiveIndex] = React.useState(0);
  const dropdownRef = React.useRef(null);
  const triggerRef = React.useRef(null);
  const listboxRef = React.useRef(null);
  // Stable ids: caller id when given (all current callers pass one), else a
  // React-generated id that survives re-renders of this instance.
  const fallbackId = React.useId();
  const listboxId = `${id || fallbackId}-listbox`;
  const optionIdFor = (value) => `${listboxId}-option-${String(value).replace(/[^A-Za-z0-9_-]/g, '-')}`;

  React.useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // The listbox is the keyboard surface (aria-activedescendant): focus it
  // whenever the popup opens, however it was opened.
  React.useEffect(() => {
    if (open) listboxRef.current?.focus();
  }, [open]);

  const toggle = (val) => {
    if (disabled) return;
    if (selected.includes(val)) {
      onChange(selected.filter(i => i !== val));
    } else {
      onChange([...selected, val]);
    }
  };

  const firstActiveIndex = () => {
    const idx = options.findIndex(o => selected.includes(o.value));
    return idx >= 0 ? idx : 0;
  };

  const openListbox = (index) => {
    if (disabled) return;
    setActiveIndex(index ?? firstActiveIndex());
    setOpen(true);
  };

  const closeListbox = (refocusTrigger = false) => {
    setOpen(false);
    if (refocusTrigger) triggerRef.current?.focus();
  };

  const moveActive = (nextIndex) => {
    if (options.length === 0) return;
    setActiveIndex(((nextIndex % options.length) + options.length) % options.length);
  };

  const handleListboxKeyDown = (event) => {
    if (disabled) return;
    if (event.key === 'ArrowDown') { event.preventDefault(); moveActive(activeIndex + 1); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); moveActive(activeIndex - 1); }
    else if (event.key === 'Home') { event.preventDefault(); moveActive(0); }
    else if (event.key === 'End') { event.preventDefault(); moveActive(options.length - 1); }
    else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      const opt = options[activeIndex];
      if (opt) toggle(opt.value);
    }
    else if (event.key === 'Escape') { event.preventDefault(); closeListbox(true); }
    else if (event.key === 'Tab') { setOpen(false); }
  };

  const handleTriggerKeyDown = (event) => {
    if (disabled) return;
    if (event.key === 'ArrowDown') { event.preventDefault(); openListbox(open ? activeIndex : firstActiveIndex()); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); openListbox(open ? activeIndex : options.length - 1); }
    else if (event.key === 'Escape' && open) { event.preventDefault(); closeListbox(true); }
  };

  return (
    <div style={{ position: 'relative' }} ref={dropdownRef}>
      <button
        type="button"
        ref={triggerRef}
        id={id}
        aria-label={ariaLabel || placeholder}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? listboxId : undefined}
        disabled={disabled}
        onClick={() => { if (!disabled) { if (open) closeListbox(); else openListbox(); } }}
        onKeyDown={handleTriggerKeyDown}
        style={{ opacity: disabled ? 0.6 : 1, cursor: disabled ? 'not-allowed' : 'pointer', width: '100%', minHeight: '52px', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', fontFamily: 'inherit', textAlign: 'left', padding: '10px 16px', borderRadius: '12px', display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center' }}
      >
        {selected.length === 0 && <span style={{color: 'var(--text-muted)'}}>{placeholder}</span>}
        {/* Chips are plain non-interactive text inside the trigger; removal
            happens by toggling the option in the listbox, never by a
            nested control inside this button. */}
        {selected.map(val => {
           const opt = options.find(o => o.value === val);
           return (
             <span key={val} style={{ background: 'rgba(17,21,8,0.1)', border: '1px solid rgba(17,21,8,0.2)', padding: '4px 10px', borderRadius: '8px', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
               {opt ? opt.label : val}
             </span>
           );
        })}
      </button>
      {open && (
        <div
          ref={listboxRef}
          id={listboxId}
          role="listbox"
          aria-multiselectable="true"
          aria-label={ariaLabel || placeholder}
          aria-activedescendant={options[activeIndex] ? optionIdFor(options[activeIndex].value) : undefined}
          tabIndex={0}
          onKeyDown={handleListboxKeyDown}
          style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--panel-bg)', border: '1px solid var(--panel-border)', borderRadius: '12px', marginTop: '8px', zIndex: 50, maxHeight: '250px', overflowY: 'auto', boxShadow: '0 8px 24px rgba(0,0,0,0.5)' }}
        >
          {options.length === 0 ? (
            <div style={{ padding: '12px 16px', color: 'var(--text-muted)' }}>{t('common.not_found_or_loading')}</div>
          ) : (
            options.map((opt, index) => (
              <div
                key={opt.value}
                id={optionIdFor(opt.value)}
                role="option"
                aria-selected={selected.includes(opt.value)}
                onMouseEnter={() => setActiveIndex(index)}
                onClick={() => toggle(opt.value)}
                style={{ width: '100%', boxSizing: 'border-box', border: 'none', fontFamily: 'inherit', textAlign: 'left', padding: '12px 16px', cursor: 'pointer', background: selected.includes(opt.value) ? 'rgba(17,21,8,0.08)' : (index === activeIndex ? 'rgba(17,21,8,0.05)' : 'transparent'), color: opt.color || 'var(--text-primary)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', boxShadow: index === activeIndex ? 'inset 0 0 0 2px var(--panel-border)' : undefined }}
              >
                <span>{opt.label}</span>
                {selected.includes(opt.value) && <CheckCircle size={16} color="var(--color-cyan)" />}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

// ─── Category list ──────────────────────────────────────────────────────────
const CATEGORIES = [
  { id: 'mesaj', subtitleKey: 'settings.category.mesaj.subtitle',   labelKey: 'settings.category.mesaj',      icon: <MessageSquare size={18} />, channelKey: 'msg_channel'      },
  { id: 'ses', subtitleKey: 'settings.category.ses.subtitle',     labelKey: 'settings.category.ses',         icon: <Mic size={18} />,          channelKey: 'ses_channel'      },
  { id: 'mod', subtitleKey: 'settings.category.mod.subtitle',     labelKey: 'settings.category.mod',   icon: <Shield size={18} />,       channelKey: 'mod_channel'      },
  { id: 'sunucu', subtitleKey: 'settings.category.sunucu.subtitle',  labelKey: 'settings.category.sunucu',      icon: <Server size={18} />,       channelKey: 'sunucu_channel'   },
  { id: 'uyari', subtitleKey: 'settings.category.uyari.subtitle',   labelKey: 'settings.category.uyari',       icon: <AlertTriangle size={18} />,channelKey: 'uyari_channel'   },
  { id: 'ticket', subtitleKey: 'settings.category.ticket.subtitle',  labelKey: 'settings.category.ticket',      icon: <Ticket size={18} />,       channelKey: 'ticket_channel'   },
  { id: 'basvuru', subtitleKey: 'settings.category.basvuru.subtitle', labelKey: 'settings.category.basvuru',     icon: <UserCheck size={18} />,    channelKey: 'basvuru_channel'  },
  { id: 'davet', subtitleKey: 'settings.category.davet.subtitle',   labelKey: 'settings.category.davet',       icon: <UserPlus size={18} />,     channelKey: 'davet_channel'    },
  { id: 'rol', subtitleKey: 'settings.category.rol.subtitle',     labelKey: 'settings.category.rol',            icon: <Users size={18} />,        channelKey: 'rol_channel'      },
  { id: 'oda', subtitleKey: 'settings.category.oda.subtitle',     labelKey: 'settings.category.oda',       icon: <Headphones size={18} />,   channelKey: 'oda_channel'      },
  { id: 'seviye', subtitleKey: 'settings.category.seviye.subtitle',  labelKey: 'settings.category.seviye',    icon: <Trophy size={18} />,        channelKey: null               },
];

// Always-visible sections stacked above the log-switch categories. The
// category nav only switches the right-hand pane, so these panels need
// their own jump links; the page root is their scroll container.
const SETTINGS_SECTION_LINKS = [
  { id: 'settings-section-language', labelKey: 'settings.language.title' },
  { id: 'settings-section-welcome', labelKey: 'settings.welcome.title' },
  { id: 'settings-section-join-verify', labelKey: 'settings.join_verify.title' },
  { id: 'settings-section-auto-role', labelKey: 'settings.auto_role.title' },
  { id: 'settings-section-automod', labelKey: 'settings.automod.title' },
  { id: 'settings-section-giveaways', labelKey: 'settings.giveaways.title' },
  { id: 'settings-section-role-menus', labelKey: 'settings.role_menus.title' },
  { id: 'settings-section-polls', labelKey: 'settings.polls.title' },
  { id: 'settings-section-log-switches', labelKey: 'settings.page.log_switches' },
];

// AutoMod filters (core.automod_rules RULE_KEYS order). Depth rules
// carry threshold/window/timeout; bounds mirror THRESHOLD_BOUNDS /
// WINDOW_BOUNDS / MAX_TIMEOUT_MINUTES there. Punishment actions mirror
// PUNISHMENT_ACTIONS. The same Data/automod.json the Discord cog and
// f.setup panel use backs this section (GET/PUT /settings/automod).
const AUTOMOD_RULES = ['antispam', 'antimention', 'anticaps', 'antiduplicate', 'antilink', 'antiprofanity', 'antizalgo'];
const AUTOMOD_DEPTH_RULES = {
  antimention: { threshold: [1, 20], window: [1, 300] },
  anticaps: { threshold: [50, 100], window: [1, 300] },
  antiduplicate: { threshold: [2, 10], window: [1, 300] },
};
const AUTOMOD_ACTIONS = ['delete', 'warn', 'timeout', 'kick'];

// ─── ON/OFF switches ────────────────────────────────────────────────────────
const SETTINGS_MAP = {
  'mesaj': [
    { id: 'msg_delete_on', labelKey: 'settings.toggle.msg_delete_on.label', descKey: 'settings.toggle.msg_delete_on.desc', discordHint: 'f.log text delete on/off' },
    { id: 'msg_edit_on', labelKey: 'settings.toggle.msg_edit_on.label', descKey: 'settings.toggle.msg_edit_on.desc', discordHint: 'f.log text edit on/off' },
  ],
  'ses': [
    { id: 'ses_join_on', labelKey: 'settings.toggle.ses_join_on.label', descKey: 'settings.toggle.ses_join_on.desc', discordHint: 'f.log voice join on/off' },
    { id: 'ses_switch_on', labelKey: 'settings.toggle.ses_switch_on.label', descKey: 'settings.toggle.ses_switch_on.desc', discordHint: 'f.log voice switch on/off' },
    { id: 'ses_stream_on', labelKey: 'settings.toggle.ses_stream_on.label', descKey: 'settings.toggle.ses_stream_on.desc', discordHint: 'f.log voice stream on/off' },
    { id: 'ses_camera_on', labelKey: 'settings.toggle.ses_camera_on.label', descKey: 'settings.toggle.ses_camera_on.desc', discordHint: 'f.log voice camera on/off' },
  ],
  'mod': [
    { id: 'mod_role_on', labelKey: 'settings.toggle.mod_role_on.label', descKey: 'settings.toggle.mod_role_on.desc', discordHint: 'f.log mod role on/off' },
    { id: 'mod_channel_on', labelKey: 'settings.toggle.mod_channel_on.label', descKey: 'settings.toggle.mod_channel_on.desc', discordHint: 'f.log mod channel on/off' },
    { id: 'mod_msg_on', labelKey: 'settings.toggle.mod_msg_on.label', descKey: 'settings.toggle.mod_msg_on.desc', discordHint: 'f.log mod msg on/off' },
    { id: 'member_nick_on', labelKey: 'settings.toggle.member_nick_on.label', descKey: 'settings.toggle.member_nick_on.desc', discordHint: 'f.log mod nick on/off' },
    { id: 'member_avatar_on', labelKey: 'settings.toggle.member_avatar_on.label', descKey: 'settings.toggle.member_avatar_on.desc', discordHint: 'f.log mod avatar on/off' },
    { id: 'thread_state_on', labelKey: 'settings.toggle.thread_state_on.label', descKey: 'settings.toggle.thread_state_on.desc', discordHint: 'f.log mod thread on/off' },
  ],
  'sunucu': [
    { id: 'srv_update_on', labelKey: 'settings.toggle.srv_update_on.label', descKey: 'settings.toggle.srv_update_on.desc', discordHint: 'f.log server update on/off' },
    { id: 'srv_emoji_on', labelKey: 'settings.toggle.srv_emoji_on.label', descKey: 'settings.toggle.srv_emoji_on.desc', discordHint: 'f.log server emoji on/off' },
    { id: 'srv_role_on', labelKey: 'settings.toggle.srv_role_on.label', descKey: 'settings.toggle.srv_role_on.desc', discordHint: 'f.log server role on/off' },
    { id: 'srv_perm_on', labelKey: 'settings.toggle.srv_perm_on.label', descKey: 'settings.toggle.srv_perm_on.desc', discordHint: 'f.log server perm on/off' },
  ],
  'uyari': [
    { id: 'warn_add_on', labelKey: 'settings.toggle.warn_add_on.label', descKey: 'settings.toggle.warn_add_on.desc', discordHint: 'f.log warn add on/off' },
    { id: 'warn_remove_on', labelKey: 'settings.toggle.warn_remove_on.label', descKey: 'settings.toggle.warn_remove_on.desc', discordHint: 'f.log warn remove on/off' },
  ],
  'ticket': [
    { id: 'ticket_create_on', labelKey: 'settings.toggle.ticket_create_on.label', descKey: 'settings.toggle.ticket_create_on.desc', discordHint: 'f.log ticket create on/off' },
    { id: 'ticket_close_on', labelKey: 'settings.toggle.ticket_close_on.label', descKey: 'settings.toggle.ticket_close_on.desc', discordHint: 'f.log ticket close on/off' },
  ],
  'basvuru': [
    { id: 'app_create_on', labelKey: 'settings.toggle.app_create_on.label', descKey: 'settings.toggle.app_create_on.desc', discordHint: 'f.log app create on/off' },
    { id: 'app_accept_on', labelKey: 'settings.toggle.app_accept_on.label', descKey: 'settings.toggle.app_accept_on.desc', discordHint: 'f.log app accept on/off' },
    { id: 'app_reject_on', labelKey: 'settings.toggle.app_reject_on.label', descKey: 'settings.toggle.app_reject_on.desc', discordHint: 'f.log app reject on/off' },
  ],
  'davet': [
    { id: 'invite_create_on', labelKey: 'settings.toggle.invite_create_on.label', descKey: 'settings.toggle.invite_create_on.desc', discordHint: 'f.log invite create on/off' },
    { id: 'invite_use_on', labelKey: 'settings.toggle.invite_use_on.label', descKey: 'settings.toggle.invite_use_on.desc', discordHint: 'f.log invite use on/off' },
  ],
  'rol': [
    { id: 'role_add_on', labelKey: 'settings.toggle.role_add_on.label', descKey: 'settings.toggle.role_add_on.desc', discordHint: 'f.log role add on/off' },
    { id: 'role_remove_on', labelKey: 'settings.toggle.role_remove_on.label', descKey: 'settings.toggle.role_remove_on.desc', discordHint: 'f.log role remove on/off' },
  ],
  'oda': [
    { id: 'oda_create_on', labelKey: 'settings.toggle.oda_create_on.label', descKey: 'settings.toggle.oda_create_on.desc', discordHint: 'f.log oda create on/off' },
    { id: 'oda_delete_on', labelKey: 'settings.toggle.oda_delete_on.label', descKey: 'settings.toggle.oda_delete_on.desc', discordHint: 'f.log oda delete on/off' },
    { id: 'oda_update_on', labelKey: 'settings.toggle.oda_update_on.label', descKey: 'settings.toggle.oda_update_on.desc', discordHint: 'f.log oda update on/off' },
  ],
};

// Discord-equivalent hint per log toggle: the command is the verified
// prefix command that dual-writes the same column (Commands/administration/
// settings.py `_toggle_log` writes log_settings + db_log_settings). Toggles
// with webOnly have no Discord counterpart (see settings.page.discord_only_note).
const ToggleHint = ({ item }) => {
  const { t } = useLocale();
  if (item.discordHint) {
    return (
      <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '4px' }}>
        {t('settings.toggle.discord_hint_prefix')} <code>{item.discordHint}</code>
      </div>
    );
  }
  if (item.webOnly) {
    return (
      <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '4px' }}>
        {t('settings.toggle.web_only')}
      </div>
    );
  }
  return null;
};

// One-line plain-language purpose subtitle shown under a section/category
// title: muted, single sentence, says what the section controls. Pure
// rendering; reused desc paragraphs below carry the same class.
const SectionSubtitle = ({ subtitleKey }) => {
  const { t } = useLocale();
  return (
    <p className="settings-section-subtitle" style={{ color: 'var(--text-muted)', fontSize: '0.85rem', lineHeight: 1.5, marginBottom: '16px' }}>
      {t(subtitleKey)}
    </p>
  );
};

const MotionToggle = ({ isOn, toggle, label, disabled = false, disabledReason }) => {
  const { t } = useLocale();
  return (
  <motion.div
    role="switch"
    aria-checked={isOn}
    aria-label={label || t('common.toggle_switch')}
    aria-disabled={disabled || undefined}
    title={disabled ? disabledReason : undefined}
    tabIndex={disabled ? -1 : 0}
    onClick={() => { if (!disabled) toggle(); }}
    onKeyDown={(e) => { if (!disabled && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); toggle(); } }}
    style={{
      width: '48px', height: '26px', borderRadius: '13px',
      backgroundColor: isOn ? 'var(--accent-fill)' : 'rgba(17, 21, 8, 0.1)',
      display: 'flex', alignItems: 'center', padding: '0 3px', cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.6 : 1,
      border: '1px solid', borderColor: isOn ? 'rgba(17,21,8,0.35)' : 'rgba(17, 21, 8, 0.2)',
      transition: 'background-color 0.3s ease', boxShadow: 'none',
      flexShrink: 0
    }}
  >
    <motion.div
      layout
      transition={{ type: "spring", stiffness: 500, damping: 30 }}
      style={{ width: '20px', height: '20px', borderRadius: '50%', backgroundColor: '#fff', border: '1px solid rgba(17,21,8,0.25)', boxShadow: '0 2px 4px rgba(0,0,0,0.2)' }}
      animate={{ x: isOn ? 20 : 0 }}
    />
  </motion.div>
  );
};

const SettingsPage = () => {
  const { activeGuildId, guildPermission, guildPermissionLoading } = useContext(GuildContext);
  const { registerGuildChangeGuard } = useContext(GuildContext);
  // Unified loading-aware write gate: inert until the permission for the
  // CURRENT guild resolves (epoch guard also covers the render between a
  // guild switch and GuildContext's loading flag flipping).
  const [resolvedPermGuildId, setResolvedPermGuildId] = useState(null);
  const permissionLoading = guildPermissionLoading || (!!activeGuildId && resolvedPermGuildId !== activeGuildId);
  const canWrite = !permissionLoading && (guildPermission === 'write' || guildPermission === 'owner');
  const saveReason = (canSave, saving = false) => (canSave ? undefined : (saving ? t('common.saving') : permissionLoading ? t('settings.page.permission_checking') : !canWrite ? t('settings.page.save_reason_read_only') : t('settings.page.save_reason_untouched')));
  const [logBusyKey, setLogBusyKey] = useState(null);
  const [logStatus, setLogStatus] = useState(null);
  const { t } = useLocale();
  const navigate = useNavigate();
  const location = useLocation();
  const [settingsSearchQuery, setSettingsSearchQuery] = useState('');
  const [settingsSearchOpen, setSettingsSearchOpen] = useState(false);
  const sectionHighlightTimerRef = useRef(null);
  // Cross-guild stale-response guard (P17): every load/save captures the
  // current epoch (bumped on each guild switch by the effect below, which
  // is declared before the load effect so it runs first) and drops its
  // post-await setters once the epoch moved on. A slow guild-A response
  // can then neither overwrite guild B's screen nor roll back B's value.
  const guildEpochRef = useRef(0);
  useEffect(() => {
    guildEpochRef.current += 1;
  }, [activeGuildId]);
  const currentGuildRequest = () => {
    const epoch = guildEpochRef.current;
    return () => guildEpochRef.current === epoch;
  };
  const [activeCategory, setActiveCategory] = useState('mesaj');
  const [settings, setSettings] = useState({});
  const [channelSettings, setChannelSettings] = useState({});
  const [availableChannels, setAvailableChannels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [channelLoading, setChannelLoading] = useState(false);
  const [privateVoice, setPrivateVoice] = useState(null);
  const [pvLoading, setPvLoading] = useState(false);
  const [ticketSettings, setTicketSettings] = useState({});
  const [ticketSettingsSavedJson, setTicketSettingsSavedJson] = useState("");
  // Pre-mounted live regions (flow9 lesson): always rendered below the
  // header so a message set in the same render as its text is announced.
  const [settingsStatus, setSettingsStatus] = useState("");
  const [settingsAlert, setSettingsAlert] = useState("");
  const [ticketSaving, setTicketSaving] = useState(false);
  // Server-language block: serverLanguage = stored value (null = not chosen),
  // languageLoaded separates fetch success (silent null forbidden, plan 5.5.5).
  const [serverLanguage, setServerLanguage] = useState(null);
  const [selectedLanguage, setSelectedLanguage] = useState("");
  const [languageLoaded, setLanguageLoaded] = useState(false);
  const [languageSaving, setLanguageSaving] = useState(false);
  const [languageSuccess, setLanguageSuccess] = useState("");
  const [languageError, setLanguageError] = useState("");
  // Welcome block: saved snapshot vs editable fields (save enabled on dirty,
  // exactly like the language block above).
  const [welcomeSaved, setWelcomeSaved] = useState(null);
  const [welcomeEnabled, setWelcomeEnabled] = useState(false);
  const [welcomeChannelId, setWelcomeChannelId] = useState("");
  // Typed/pasted channel form (id, <#id> mention, #name or bare name);
  // resolved against availableChannels (the picker data) before save.
  const [welcomeChannelTyped, setWelcomeChannelTyped] = useState("");
  const [welcomeMessage, setWelcomeMessage] = useState("");
  const [welcomeLoaded, setWelcomeLoaded] = useState(false);
  const [welcomeSaving, setWelcomeSaving] = useState(false);
  const [welcomeSuccess, setWelcomeSuccess] = useState("");
  const [welcomeError, setWelcomeError] = useState("");
  // Welcome/goodbye CARD block (inside the welcome section, separate from
  // the welcome text fields above): background image + per-direction card
  // toggles/phrases stored in Data/welcome_cards/ via the card endpoints.
  // Its saved snapshot, dirty flag and save handler are independent of the
  // welcome text block, so neither save clobbers the other's edits.
  const [welcomeCardSaved, setWelcomeCardSaved] = useState(null);
  const [welcomeCardEnabled, setWelcomeCardEnabled] = useState(false);
  const [goodbyeCardEnabled, setGoodbyeCardEnabled] = useState(false);
  const [welcomeCardPhrase, setWelcomeCardPhrase] = useState("");
  const [goodbyeCardPhrase, setGoodbyeCardPhrase] = useState("");
  const [welcomeCardHasBackground, setWelcomeCardHasBackground] = useState(false);
  const [welcomeCardBackgroundVersion, setWelcomeCardBackgroundVersion] = useState(0);
  const [welcomeCardPreviewUrl, setWelcomeCardPreviewUrl] = useState(null);
  const [welcomeCardSaving, setWelcomeCardSaving] = useState(false);
  const [welcomeCardUploading, setWelcomeCardUploading] = useState(false);
  const [welcomeCardBusy, setWelcomeCardBusy] = useState(false);
  const [welcomeCardTokenMinting, setWelcomeCardTokenMinting] = useState(false);
  const [welcomeCardToken, setWelcomeCardToken] = useState(null);
  const [welcomeCardSuccess, setWelcomeCardSuccess] = useState("");
  const [welcomeCardError, setWelcomeCardError] = useState("");
  const welcomeCardFileRef = useRef(null);
  // Join-verification block: same saved-vs-editable pattern as Welcome.
  // Two switches: the master join gate (gate_enabled/enabled, the main
  // switch verification_active() requires) and verify_enabled, which the
  // API derives from the gate channel exactly like the Discord panel.
  const [joinVerifySaved, setJoinVerifySaved] = useState(null);
  const [joinVerifyGateEnabled, setJoinVerifyGateEnabled] = useState(false);
  const [joinVerifyTextChannels, setJoinVerifyTextChannels] = useState(null);
  // Text-capable channels from GET /channels (text_capable_channels),
  // shared by the queued-action pickers (giveaway start, role-menu
  // publish) so voice/category channels the bot cannot post to are
  // never offered. Null = payload carried no typed list (fallback).
  const [queueTextChannels, setQueueTextChannels] = useState(null);
  const [joinVerifyChannelId, setJoinVerifyChannelId] = useState("");
  const [joinVerifyRoleId, setJoinVerifyRoleId] = useState("");
  const [joinVerifyHoldSeconds, setJoinVerifyHoldSeconds] = useState("86400");
  const [joinVerifyLoaded, setJoinVerifyLoaded] = useState(false);
  const [joinVerifySaving, setJoinVerifySaving] = useState(false);
  const [joinVerifySuccess, setJoinVerifySuccess] = useState("");
  const [joinVerifyError, setJoinVerifyError] = useState("");
  // Join auto-role block: same saved-vs-editable pattern as Join
  // Verification. One role per guild (guild_auto_role storage, the same
  // row the Discord role-menu panel saves); empty = off.
  const [autoRoleSaved, setAutoRoleSaved] = useState(null);
  const [autoRoleId, setAutoRoleId] = useState("");
  const [autoRoleLoaded, setAutoRoleLoaded] = useState(false);
  const [autoRoleSaving, setAutoRoleSaving] = useState(false);
  const [autoRoleSuccess, setAutoRoleSuccess] = useState("");
  const [autoRoleError, setAutoRoleError] = useState("");
  // Active giveaways block: mirror of Discord's `/giveaway list`
  // (Data/giveaways.json active entries). Start/reroll still need
  // Discord; cancel goes through the bot-mediated web queue
  // (POST /settings/giveaways/{guild}/cancel, gate default OFF).
  // (Data/giveaways.json active entries). Starting and rerolling from
  // the web are bot-mediated (queued requests, gates default OFF);
  // ending still needs the bot, so there is no end action here.
  const [giveaways, setGiveaways] = useState([]);
  const [giveawayHistory, setGiveawayHistory] = useState([]);
  const [giveawaysLoaded, setGiveawaysLoaded] = useState(false);
  const [giveawayError, setGiveawayError] = useState("");
  const [giveawayCancelConfirmId, setGiveawayCancelConfirmId] = useState("");
  const [giveawayCancelBusyId, setGiveawayCancelBusyId] = useState("");
  const [giveawayCancelSuccess, setGiveawayCancelSuccess] = useState("");
  const [giveawayCancelError, setGiveawayCancelError] = useState("");
  const [giveawayRerollConfirmId, setGiveawayRerollConfirmId] = useState("");
  const [giveawayRerollBusyId, setGiveawayRerollBusyId] = useState("");
  const [giveawayRerollSuccess, setGiveawayRerollSuccess] = useState("");
  const [giveawayRerollError, setGiveawayRerollError] = useState("");
  // Web start form (bot-mediated): queues a start request the bot cog
  // drains through _create_giveaway; only rendered for write/owner.
  const [giveawayStartChannelId, setGiveawayStartChannelId] = useState("");
  const [giveawayStartPrize, setGiveawayStartPrize] = useState("");
  const [giveawayStartWinners, setGiveawayStartWinners] = useState("1");
  const [giveawayStartDurationMinutes, setGiveawayStartDurationMinutes] = useState("");
  const [giveawayStartSaving, setGiveawayStartSaving] = useState(false);
  const [giveawayStartSuccess, setGiveawayStartSuccess] = useState("");
  const [giveawayStartError, setGiveawayStartError] = useState("");
  const [giveawayStartPending, setGiveawayStartPending] = useState(false);
  const [giveawayWebStartEnabled, setGiveawayWebStartEnabled] = useState(null);
  // Role menus block: list mirror of the panels the bot posts in
  // Discord (f.setup -> Role Menu), plus a bot-mediated web publish
  // form (queued request, gate default OFF; only rendered for
  // write/owner).
  const [roleMenus, setRoleMenus] = useState([]);
  const [roleMenusLoaded, setRoleMenusLoaded] = useState(false);
  const [roleMenuError, setRoleMenuError] = useState("");
  // Active polls block: mirror of Discord's `/poll list`
  // (Data/polls.json active entries). Creating/voting a poll posts a
  // Discord message and stays Discord-only; ending one is bot-mediated
  // through the web queue (gate default OFF, write/owner only).
  const [polls, setPolls] = useState([]);
  const [pollsLoaded, setPollsLoaded] = useState(false);
  const [pollError, setPollError] = useState("");
  const [pollEndConfirmId, setPollEndConfirmId] = useState("");
  const [pollEndBusyId, setPollEndBusyId] = useState("");
  const [pollEndSuccess, setPollEndSuccess] = useState("");
  const [pollEndError, setPollEndError] = useState("");
  const [roleMenuPublishChannelId, setRoleMenuPublishChannelId] = useState("");
  const [roleMenuPublishMode, setRoleMenuPublishMode] = useState("select");
  const [roleMenuPublishRoleIds, setRoleMenuPublishRoleIds] = useState([]);
  const [roleMenuPublishSaving, setRoleMenuPublishSaving] = useState(false);
  const [roleMenuPublishSuccess, setRoleMenuPublishSuccess] = useState("");
  const [roleMenuPublishError, setRoleMenuPublishError] = useState("");
  const [roleMenuPublishPending, setRoleMenuPublishPending] = useState(false);
  const [roleMenuWebPublishEnabled, setRoleMenuWebPublishEnabled] = useState(null);
  // Edit-in-place form for one existing panel (roles + mode only;
  // channel is read-only). Queued like publish; outcome polled by
  // watching that menu's role_ids/mode in the refreshed list.
  const [roleMenuEditMenuId, setRoleMenuEditMenuId] = useState("");
  const [roleMenuEditMode, setRoleMenuEditMode] = useState("select");
  const [roleMenuEditRoleIds, setRoleMenuEditRoleIds] = useState([]);
  const [roleMenuEditSaving, setRoleMenuEditSaving] = useState(false);
  const [roleMenuEditPending, setRoleMenuEditPending] = useState(false);
  const [roleMenuEditSuccess, setRoleMenuEditSuccess] = useState("");
  const [roleMenuEditError, setRoleMenuEditError] = useState("");

  // Leveling role rewards: draft rows edited locally, saved as one
  // PUT replace-all (same level_rewards table the bot grants from).
  const [levelRewards, setLevelRewards] = useState([]);
  const [levelRewardsSavedJson, setLevelRewardsSavedJson] = useState("");
  const [levelRewardMode, setLevelRewardMode] = useState('stack');
  const [levelRewardsLoaded, setLevelRewardsLoaded] = useState(false);
  const [levelRewardSaving, setLevelRewardSaving] = useState(false);
  const [levelRewardSuccess, setLevelRewardSuccess] = useState("");
  const [levelRewardError, setLevelRewardError] = useState("");

  // AutoMod block: draft mirrors the automod.json sections the Discord
  // setters write (rules, punishments, whitelist, log channel, ignored
  // role). Exemptions/ladders stay Discord-managed and are preserved
  // by the API's partial PUT, so they are not part of the draft.
  const [autoModRules, setAutoModRules] = useState({});
  const [autoModPunishments, setAutoModPunishments] = useState({});
  // Per-filter flag: a punishment entry is actually stored (vs the
  // legacy-derived effective value the API reports). Stored entries
  // shadow the depth rules' legacy timeout_minutes field.
  const [autoModPunishmentStored, setAutoModPunishmentStored] = useState({});
  const [autoModWhitelistText, setAutoModWhitelistText] = useState("");
  const [autoModLogChannelId, setAutoModLogChannelId] = useState("");
  const [autoModIgnoredRoleId, setAutoModIgnoredRoleId] = useState("");
  const [autoModLoaded, setAutoModLoaded] = useState(false);
  const [autoModSaving, setAutoModSaving] = useState(false);
  const [autoModSuccess, setAutoModSuccess] = useState("");
  const [autoModError, setAutoModError] = useState("");
  const [autoModSavedJson, setAutoModSavedJson] = useState("");

  const autoModDraftFrom = (data) => {
    const rules = {};
    const punishments = {};
    for (const key of AUTOMOD_RULES) {
      const raw = (data?.rules || {})[key] || {};
      rules[key] = {
        enabled: !!raw.enabled,
        threshold: String(raw.threshold ?? ""),
        window: String(raw.window ?? ""),
        timeout_minutes: String(raw.timeout_minutes ?? 0),
      };
      const pun = (data?.punishments || {})[key] || {};
      punishments[key] = {
        action: pun.action || "delete",
        timeout_minutes: String(pun.timeout_minutes ?? 0),
      };
    }
    return {
      rules,
      punishments,
      whitelist: (data?.whitelist || []).join("\n"),
      log_channel_id: data?.log_channel_id || "",
      ignored_role_id: data?.ignored_role_id || "",
    };
  };

  // Welcome card snapshot -> editable fields (saved-vs-editable pattern,
  // same as applyAutoMod below). Tolerates a payload with no card block.
  const welcomeCardFrom = (card) => ({
    has_background: !!card?.has_background,
    welcome_enabled: !!card?.welcome_enabled,
    goodbye_enabled: !!card?.goodbye_enabled,
    welcome_phrase: card?.welcome_phrase || "",
    goodbye_phrase: card?.goodbye_phrase || "",
  });
  const applyWelcomeCard = (card) => {
    const saved = welcomeCardFrom(card);
    setWelcomeCardSaved(saved);
    setWelcomeCardEnabled(saved.welcome_enabled);
    setGoodbyeCardEnabled(saved.goodbye_enabled);
    setWelcomeCardPhrase(saved.welcome_phrase);
    setGoodbyeCardPhrase(saved.goodbye_phrase);
    setWelcomeCardHasBackground(saved.has_background);
    return saved;
  };

  // Live background preview: the preview endpoint is guild-access gated
  // (Bearer), so an <img src> cannot load it -- fetch a blob through the
  // shared axios instance (auth interceptor applies) and mint an object
  // URL, revoked on guild switch / background change / unmount.
  useEffect(() => {
    if (!activeGuildId || !welcomeCardHasBackground) {
      return undefined;
    }
    const guildId = String(activeGuildId);
    let cancelled = false;
    let objectUrl = null;
    axios.get(`${API_BASE_URL}/settings/welcome/${activeGuildId}/card/background`, { responseType: 'blob' })
      .then((res) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(res.data);
        setWelcomeCardPreviewUrl({ guildId, url: objectUrl });
      })
      .catch(() => { if (!cancelled) setWelcomeCardPreviewUrl(null); });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [activeGuildId, welcomeCardHasBackground, welcomeCardBackgroundVersion]);

  const applyAutoMod = (data) => {
    const draft = autoModDraftFrom(data);
    setAutoModRules(draft.rules);
    setAutoModPunishments(draft.punishments);
    setAutoModPunishmentStored(data?.punishment_stored || {});
    setAutoModWhitelistText(draft.whitelist);
    setAutoModLogChannelId(draft.log_channel_id);
    setAutoModIgnoredRoleId(draft.ignored_role_id);
    setAutoModSavedJson(JSON.stringify(draft));
  };

  const autoModDraft = {
    rules: autoModRules,
    punishments: autoModPunishments,
    whitelist: autoModWhitelistText,
    log_channel_id: autoModLogChannelId,
    ignored_role_id: autoModIgnoredRoleId,
  };
  // Leveling settings (same seviye category, above the rewards block):
  // announcement channel, per-message XP range, ignored channels and
  // role multipliers. One PUT replace-all over level_settings /
  // level_ignores / level_multipliers (the tables the Discord writers
  // maintain); empty XP fields mean the cog defaults (15/25).
  const [levelChannelId, setLevelChannelId] = useState("");
  const [levelMinXp, setLevelMinXp] = useState("");
  const [levelMaxXp, setLevelMaxXp] = useState("");
  const [levelIgnoredIds, setLevelIgnoredIds] = useState([]);
  const [levelMultipliers, setLevelMultipliers] = useState([]);
  const [levelSettingsLoaded, setLevelSettingsLoaded] = useState(false);
  const [levelSettingsSaving, setLevelSettingsSaving] = useState(false);
  const [levelSettingsSuccess, setLevelSettingsSuccess] = useState("");
  const [levelSettingsError, setLevelSettingsError] = useState("");
  const [levelSettingsSavedJson, setLevelSettingsSavedJson] = useState("");
  
  // Discord Channels for Manual Private Voice Setup
  const [discordCats, setDiscordCats] = useState([]);
  const [discordVoices, setDiscordVoices] = useState([]);
  const [discordRoles, setDiscordRoles] = useState([]);
  const [roleMenuBotTopPosition, setRoleMenuBotTopPosition] = useState(null);
  const [discordMembers, setDiscordMembers] = useState([]);
  const [selectedCat, setSelectedCat] = useState("");
  const [selectedVoice, setSelectedVoice] = useState("");

  // Shared by the initial load and the post-cancel refetch below.
  const fetchGiveawaysList = () => {
    const stillCurrentGuild = currentGuildRequest();
    return axios.get(`${API_BASE_URL}/settings/giveaways/${activeGuildId}?include_history=true`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        if (typeof res.data.web_start_enabled === 'boolean') setGiveawayWebStartEnabled(res.data.web_start_enabled);
        setGiveaways(Array.isArray(res.data.active) ? res.data.active : []);
        setGiveawayHistory((Array.isArray(res.data.history) ? res.data.history : []).slice(0, 20));
        setGiveawaysLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setGiveawayError(getRequestError(err, t('settings.giveaways.load_failed'))); });
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
    setLoading(true);
    setLoadError("");
    setSettingsSearchQuery("");
    setSettingsSearchOpen(false);
    setSettings({});
    setChannelSettings({});
    setAvailableChannels([]);
    setChannelLoading(false);
    setPrivateVoice(null);
    setPvLoading(false);
    setSelectedCat("");
    setSelectedVoice("");
    setTicketSettings({});
    setTicketSettingsSavedJson("");
    setTicketSaving(false);
    setServerLanguage(null);
    setSelectedLanguage("");
    setLanguageLoaded(false);
    setLanguageSaving(false);
    setLanguageSuccess("");
    setLanguageError("");
    setWelcomeSaved(null);
    setWelcomeLoaded(false);
    setWelcomeEnabled(false);
    setWelcomeChannelId("");
    setWelcomeChannelTyped("");
    setWelcomeMessage("");
    setWelcomeSaving(false);
    setWelcomeSuccess("");
    setWelcomeError("");
    setWelcomeCardSaved(null);
    setWelcomeCardEnabled(false);
    setGoodbyeCardEnabled(false);
    setWelcomeCardPhrase("");
    setGoodbyeCardPhrase("");
    setWelcomeCardHasBackground(false);
    setWelcomeCardBackgroundVersion(0);
    setWelcomeCardPreviewUrl(null);
    setWelcomeCardSaving(false);
    setWelcomeCardUploading(false);
    setWelcomeCardBusy(false);
    setWelcomeCardTokenMinting(false);
    setWelcomeCardToken(null);
    setWelcomeCardSuccess("");
    setWelcomeCardError("");
    setJoinVerifySaved(null);
    setJoinVerifyLoaded(false);
    setJoinVerifyGateEnabled(false);
    setJoinVerifyTextChannels(null);
    setJoinVerifyChannelId("");
    setJoinVerifyRoleId("");
    setJoinVerifyHoldSeconds("86400");
    setJoinVerifySaving(false);
    setJoinVerifySuccess("");
    setJoinVerifyError("");
    setAutoRoleSaved(null);
    setAutoRoleLoaded(false);
    setAutoRoleId("");
    setAutoRoleSaving(false);
    setAutoRoleSuccess("");
    setAutoRoleError("");
    setGiveaways([]);
    setGiveawayHistory([]);
    setGiveawaysLoaded(false);
    setGiveawayError("");
    setGiveawayCancelConfirmId("");
    setGiveawayCancelBusyId("");
    setGiveawayCancelSuccess("");
    setGiveawayCancelError("");
    setGiveawayRerollConfirmId("");
    setGiveawayRerollBusyId("");
    setGiveawayRerollSuccess("");
    setGiveawayRerollError("");
    setGiveawayStartChannelId("");
    setGiveawayStartPending(false);
    setGiveawayWebStartEnabled(null);
    setRoleMenuPublishPending(false);
    setRoleMenuWebPublishEnabled(null);
    setQueueTextChannels(null);
    setGiveawayStartPrize("");
    setGiveawayStartWinners("1");
    setGiveawayStartDurationMinutes("");
    setGiveawayStartSaving(false);
    setGiveawayStartSuccess("");
    setGiveawayStartError("");
    setRoleMenus([]);
    setRoleMenusLoaded(false);
    setRoleMenuError("");
    setRoleMenuPublishChannelId("");
    setRoleMenuPublishMode("select");
    setRoleMenuPublishRoleIds([]);
    setRoleMenuPublishSaving(false);
    setRoleMenuPublishSuccess("");
    setRoleMenuPublishError("");
    setRoleMenuEditMenuId("");
    setRoleMenuEditMode("select");
    setRoleMenuEditRoleIds([]);
    setRoleMenuEditSaving(false);
    setRoleMenuEditPending(false);
    setRoleMenuEditSuccess("");
    setRoleMenuEditError("");
    setPolls([]);
    setPollsLoaded(false);
    setPollError("");
    setLogBusyKey(null);
    setLogStatus(null);
    setResolvedPermGuildId(null);
    setSettingsStatus("");
    setSettingsAlert("");
    setRoleMenuBotTopPosition(null);
    setPollEndConfirmId("");
    setPollEndBusyId("");
    setPollEndSuccess("");
    setPollEndError("");
    setLevelRewards([]);
    setLevelRewardsSavedJson("");
    setLevelRewardsLoaded(false);
    setLevelRewardMode('stack');
    setLevelRewardSaving(false);
    setLevelRewardSuccess("");
    setLevelRewardError("");
    setAutoModRules({});
    setAutoModPunishments({});
    setAutoModPunishmentStored({});
    setAutoModWhitelistText("");
    setAutoModLogChannelId("");
    setAutoModIgnoredRoleId("");
    setAutoModLoaded(false);
    setAutoModSaving(false);
    setAutoModSuccess("");
    setAutoModError("");
    setAutoModSavedJson("");
    setLevelChannelId("");
    setLevelMinXp("");
    setLevelMaxXp("");
    setLevelIgnoredIds([]);
    setLevelMultipliers([]);
    setLevelSettingsLoaded(false);
    setLevelSettingsSaving(false);
    setLevelSettingsSuccess("");
    setLevelSettingsError("");
    setLevelSettingsSavedJson("");
    setDiscordCats([]);
    setDiscordVoices([]);
    setDiscordRoles([]);
    setDiscordMembers([]);

    if (!activeGuildId) { setLoading(false); return; }
    const stillCurrentGuild = currentGuildRequest();
    const fetchSettings = axios.get(`${API_BASE_URL}/settings/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        setSettings(res.data.settings || {});
        setChannelSettings(res.data.channels || {});
        setPrivateVoice(res.data.private_voice || null);
        setTicketSettings(res.data.ticket_settings || {});
        setTicketSettingsSavedJson(JSON.stringify(res.data.ticket_settings || {}));
        setServerLanguage(res.data.language ?? null);
        setSelectedLanguage(res.data.language ?? "");
        setLanguageLoaded(true);
        setSelectedCat(res.data.private_voice?.category_id || "");
        setSelectedVoice(res.data.private_voice?.hub_id || "");
      })
      .catch(err => { if (!stillCurrentGuild()) return; setLoadError(getRequestError(err, t('settings.page.error_load_settings'))); });

    const fetchChannels = axios.get(`${API_BASE_URL}/channels/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        setAvailableChannels(res.data.channels || []);
        setJoinVerifyTextChannels(Array.isArray(res.data.text_capable_channels) ? res.data.text_capable_channels : null);
        setQueueTextChannels(Array.isArray(res.data.text_capable_channels) ? res.data.text_capable_channels : null);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setLoadError(getRequestError(err, t('settings.page.error_load_channels'))); });

    const fetchDiscordChannels = axios.get(`${API_BASE_URL}/discord-channels/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        if(res.data.categories) setDiscordCats(res.data.categories);
        if(res.data.voice_channels) setDiscordVoices(res.data.voice_channels);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setLoadError(getRequestError(err, t('settings.page.error_load_discord_channels'))); });

    const fetchRoles = axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        setDiscordRoles(Array.isArray(res.data) ? res.data : (res.data?.roles || []));
        setRoleMenuBotTopPosition(res.data?.bot_top_position ?? null);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setLoadError(getRequestError(err, t('settings.page.error_load_roles'))); });

    const fetchMembers = axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`)
      .then(res => { if (!stillCurrentGuild()) return; setDiscordMembers(res.data || []); })
      .catch(err => { if (!stillCurrentGuild()) return; setLoadError(getRequestError(err, t('settings.page.error_load_members'))); });

    const fetchWelcome = axios.get(`${API_BASE_URL}/settings/welcome/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        const saved = {
          enabled: !!res.data.enabled,
          channel_id: res.data.channel_id || "",
          message: res.data.message || "",
        };
        setWelcomeSaved(saved);
        setWelcomeEnabled(saved.enabled);
        setWelcomeChannelId(saved.channel_id);
        setWelcomeChannelTyped(saved.channel_id || "");
        setWelcomeMessage(saved.message);
        applyWelcomeCard(res.data.card);
        setWelcomeCardBackgroundVersion((v) => v + 1);
        setWelcomeLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setWelcomeError(getRequestError(err, t('settings.welcome.load_failed'))); });

    const fetchJoinVerification = axios.get(`${API_BASE_URL}/settings/join-verification/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        const saved = {
          gate_enabled: !!(res.data.gate_enabled ?? res.data.enabled),
          channel_id: res.data.channel_id || "",
          verified_role_id: res.data.verified_role_id || "",
          hold_seconds: String(res.data.hold_seconds ?? 86400),
        };
        setJoinVerifySaved(saved);
        setJoinVerifyGateEnabled(saved.gate_enabled);
        setJoinVerifyChannelId(saved.channel_id);
        setJoinVerifyRoleId(saved.verified_role_id);
        setJoinVerifyHoldSeconds(saved.hold_seconds);
        setJoinVerifyLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setJoinVerifyError(getRequestError(err, t('settings.join_verify.load_failed'))); });

    const fetchAutoRole = axios.get(`${API_BASE_URL}/settings/auto-role/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        const saved = {
          role_id: res.data.role_id || "",
        };
        setAutoRoleSaved(saved);
        setAutoRoleId(saved.role_id);
        setAutoRoleLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setAutoRoleError(getRequestError(err, t('settings.auto_role.load_failed'))); });

    const fetchGiveaways = fetchGiveawaysList();

    const fetchLevelRewards = axios.get(`${API_BASE_URL}/level-rewards/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        setLevelRewards((res.data.rewards || []).map(r => ({ level: String(r.level), role_id: String(r.role_id) })));
        setLevelRewardMode(res.data.mode === 'sequential' ? 'sequential' : 'stack');
        setLevelRewardsSavedJson(JSON.stringify({ rewards: (res.data.rewards || []).map(r => ({ level: String(r.level), role_id: String(r.role_id) })), mode: res.data.mode === 'sequential' ? 'sequential' : 'stack' }));
        setLevelRewardsLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setLevelRewardError(getRequestError(err, t('settings.levelrewards.load_failed'))); });

    const fetchAutoMod = axios.get(`${API_BASE_URL}/settings/automod/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        applyAutoMod(res.data);
        setAutoModLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setAutoModError(getRequestError(err, t('settings.automod.load_failed'))); });

    const fetchLevelSettings = axios.get(`${API_BASE_URL}/level-settings/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        setLevelChannelId(res.data.channel_id || "");
        setLevelMinXp(res.data.min_xp === null || res.data.min_xp === undefined ? "" : String(res.data.min_xp));
        setLevelMaxXp(res.data.max_xp === null || res.data.max_xp === undefined ? "" : String(res.data.max_xp));
        setLevelIgnoredIds((res.data.ignored_channel_ids || []).map(String));
        setLevelMultipliers((res.data.multipliers || []).map(m => ({ role_id: String(m.role_id), multiplayer: String(m.multiplier) })));
        setLevelSettingsSavedJson(JSON.stringify({ channel_id: res.data.channel_id || "", min_xp: res.data.min_xp === null || res.data.min_xp === undefined ? "" : String(res.data.min_xp), max_xp: res.data.max_xp === null || res.data.max_xp === undefined ? "" : String(res.data.max_xp), ignored_channel_ids: (res.data.ignored_channel_ids || []).map(String), multipliers: (res.data.multipliers || []).map(m => ({ role_id: String(m.role_id), multiplayer: String(m.multiplier) })) }));
        setLevelSettingsLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setLevelSettingsError(getRequestError(err, t('settings.levelsettings.load_failed'))); });

    const fetchRoleMenus = axios.get(`${API_BASE_URL}/settings/role-menus/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        if (typeof res.data.web_publish_enabled === 'boolean') setRoleMenuWebPublishEnabled(res.data.web_publish_enabled);
        setRoleMenus(Array.isArray(res.data.menus) ? res.data.menus : []);
        setRoleMenusLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setRoleMenuError(getRequestError(err, t('settings.role_menus.load_failed'))); });

    const fetchPolls = axios.get(`${API_BASE_URL}/settings/polls/${activeGuildId}`)
      .then(res => {
        if (!stillCurrentGuild()) return;
        setPolls(Array.isArray(res.data.active) ? res.data.active : []);
        setPollsLoaded(true);
      })
      .catch(err => { if (!stillCurrentGuild()) return; setPollError(getRequestError(err, t('settings.polls.load_failed'))); });

    Promise.all([fetchSettings, fetchChannels, fetchDiscordChannels, fetchRoles, fetchMembers, fetchWelcome, fetchJoinVerification, fetchAutoRole, fetchGiveaways, fetchLevelRewards, fetchAutoMod, fetchLevelSettings, fetchRoleMenus, fetchPolls])
      .catch(err => { if (!stillCurrentGuild()) return; setLoadError(getRequestError(err, t('settings.page.error_load_settings'))); })
      .finally(() => { if (stillCurrentGuild()) setLoading(false); });
  }, [activeGuildId, t]);

  // Declared after the load effect so its reset prologue (setResolvedPermGuildId(null))
  // cannot clobber a permission state that already settled before SettingsPage mounted
  // or when locale `t` changes.
  useEffect(() => {
    if (!guildPermissionLoading && activeGuildId) setResolvedPermGuildId(activeGuildId);
  }, [guildPermissionLoading, activeGuildId, t]);


  const handleGiveawayCancel = async (gw) => {
    const stillCurrentGuild = currentGuildRequest();
    const messageId = String(gw.message_id);
    setGiveawayCancelBusyId(messageId);
    setGiveawayCancelSuccess("");
    setGiveawayCancelError("");
    try {
      await axios.post(`${API_BASE_URL}/settings/giveaways/${activeGuildId}/cancel`, { message_id: messageId });
    if (!stillCurrentGuild()) return;
      setGiveawayCancelConfirmId("");
      setGiveawayCancelSuccess(t('settings.giveaways.cancel_queued'));
      fetchGiveawaysList();
    } catch (err) {
      if (!stillCurrentGuild()) return;
      if (err?.response?.status === 503 || err?.response?.data?.detail === 'feature_disabled') {
        setGiveawayCancelError(t('settings.giveaways.cancel_feature_disabled'));
      } else {
        setGiveawayCancelError(getRequestError(err, t('settings.giveaways.cancel_failed')));
      }
    } finally {
      if (stillCurrentGuild()) setGiveawayCancelBusyId("");
    }
  };

  const handleGiveawayReroll = async (gw) => {
    const stillCurrentGuild = currentGuildRequest();
    const messageId = String(gw.message_id);
    setGiveawayRerollBusyId(messageId);
    setGiveawayRerollSuccess("");
    setGiveawayRerollError("");
    try {
      await axios.post(`${API_BASE_URL}/settings/giveaways/${activeGuildId}/reroll`, { message_id: messageId });
    if (!stillCurrentGuild()) return;
      setGiveawayRerollConfirmId("");
      setGiveawayRerollSuccess(t('settings.giveaways.reroll_queued'));
      fetchGiveawaysList();
    } catch (err) {
      if (!stillCurrentGuild()) return;
      if (err?.response?.status === 503 || err?.response?.data?.detail === 'feature_disabled') {
        setGiveawayRerollError(t('settings.giveaways.reroll_feature_disabled'));
      } else {
        setGiveawayRerollError(getRequestError(err, t('settings.giveaways.reroll_failed')));
      }
    } finally {
      if (stillCurrentGuild()) setGiveawayRerollBusyId("");
    }
  };

  const handlePollEnd = async (poll) => {
    const stillCurrentGuild = currentGuildRequest();
    const messageId = String(poll.message_id);
    setPollEndBusyId(messageId);
    setPollEndSuccess("");
    setPollEndError("");
    try {
      await axios.post(`${API_BASE_URL}/settings/polls/${activeGuildId}/end`, { message_id: messageId });
    if (!stillCurrentGuild()) return;
      setPollEndConfirmId("");
      setPollEndSuccess(t('settings.polls.end_queued'));
      setPolls(prev => prev.filter(p => String(p.message_id) !== messageId));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      if (err?.response?.status === 503 || err?.response?.data?.detail === 'feature_disabled') {
        setPollEndError(t('settings.polls.end_feature_disabled'));
      } else {
        setPollEndError(getRequestError(err, t('settings.polls.end_failed')));
      }
    } finally {
      if (stillCurrentGuild()) setPollEndBusyId("");
    }
  };

  const handleSetupPrivateVoice = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setPvLoading(true);
    setSettingsStatus(""); setSettingsAlert("");
    try {
      const res = await axios.post(`${API_BASE_URL}/settings/oda-kurulum/${activeGuildId}`);
    if (!stillCurrentGuild()) return;
      setPrivateVoice({ hub_id: res.data.hub_id, category_id: res.data.category_id });
      setSelectedCat(res.data.category_id || "");
      setSelectedVoice(res.data.hub_id || "");
      setSettingsStatus(t('settings.page.manual_setup_success'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setSettingsAlert(getRequestError(err, t('settings.page.error_setup')));
    } finally {
      if (stillCurrentGuild()) setPvLoading(false);
    }
  };

  const handleManualSetupPrivateVoice = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setSettingsStatus(""); setSettingsAlert("");
    if (!selectedCat || !selectedVoice) {
      setSettingsAlert(t('settings.page.manual_setup_missing'));
      return;
    }
    setPvLoading(true);
    try {
      await axios.post(`${API_BASE_URL}/settings/oda-kurulum/manual/${activeGuildId}`, {
        category_id: selectedCat,
        hub_id: selectedVoice
      });
    if (!stillCurrentGuild()) return;
      setPrivateVoice({ hub_id: selectedVoice, category_id: selectedCat });
      setSettingsStatus(t('settings.page.manual_setup_success'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setSettingsAlert(getRequestError(err, t('settings.page.error_setup')));
    } finally {
      if (stillCurrentGuild()) setPvLoading(false);
    }
  };

  const handleDeletePrivateVoice = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setPvLoading(true);
    setSettingsStatus(""); setSettingsAlert("");
    try {
      await axios.delete(`${API_BASE_URL}/settings/oda-kurulum/${activeGuildId}`);
    if (!stillCurrentGuild()) return;
      setPrivateVoice(null);
      setSettingsStatus(t('settings.page.private_voice_deactivated'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setSettingsAlert(t('settings.page.error_delete'));
    } finally {
      if (stillCurrentGuild()) setPvLoading(false);
    }
  };

  const handleTicketSettingChange = (field, value) => {
    setTicketSettings(prev => ({...prev, [field]: value}));
  };

  const getParsedArray = (val) => {
    if (!val) return [];
    try {
      const parsed = JSON.parse(val);
      return Array.isArray(parsed) ? parsed : [val];
    } catch {
      return [val];
    }
  };


  const handleTicketSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setTicketSaving(true);
    setSettingsStatus(""); setSettingsAlert("");
    try {
      await axios.post(`${API_BASE_URL}/settings/tickets/${activeGuildId}`, ticketSettings);
    if (!stillCurrentGuild()) return;
      setTicketSettingsSavedJson(JSON.stringify(ticketSettings));
      setSettingsStatus(t('settings.page.ticket_saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setSettingsAlert(t('settings.page.ticket_save_failed'));
    } finally {
      if (stillCurrentGuild()) setTicketSaving(false);
    }
  };

  const handleLanguageSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    setLanguageSaving(true);
    setLanguageSuccess("");
    setLanguageError("");
    try {
      const res = await axios.post(`${API_BASE_URL}/settings/language/${activeGuildId}`, {
        language: selectedLanguage,
      });
    if (!stillCurrentGuild()) return;
      setServerLanguage(res.data.language ?? selectedLanguage);
      setSelectedLanguage(res.data.language ?? selectedLanguage);
      setLanguageSuccess(t('settings.language.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      const detail = err?.response?.data?.detail;
      setLanguageError(detail === 'invalid_language'
        ? t('settings.language.invalid')
        : getRequestError(err, t('settings.language.save_failed')));
    } finally {
      if (stillCurrentGuild()) setLanguageSaving(false);
    }
  };

  // Accept a digit id, a <#id> mention, or a channel name (#name / bare
  // name) matched case-insensitively against the picker list. Anything
  // else is unresolved and blocks save with the localized hint (the
  // API itself stays digit-only, plus the <#id> mention form).
  const resolveWelcomeChannel = (raw) => {
    const text = String(raw ?? '').trim();
    if (!text) return { id: '', unresolved: false };
    if (/^[0-9]+$/.test(text)) return { id: text, unresolved: false };
    const mention = text.match(/^<#([0-9]+)>$/);
    if (mention) return { id: mention[1], unresolved: false };
    const name = text.replace(/^#\s*/, '').trim().toLowerCase();
    const hit = availableChannels.find((ch) => String(ch.channel_name || '').trim().toLowerCase() === name);
    if (hit) return { id: String(hit.channel_id), unresolved: false };
    return { id: '', unresolved: true };
  };
  const welcomeChannelResolved = resolveWelcomeChannel(welcomeChannelTyped);
  const welcomeChannelUnresolved = welcomeChannelResolved.unresolved;

  const handleWelcomeSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    // Turning welcome off deletes the saved row server-side (enabled =
    // row existence), so confirm before any state change or request;
    // cancelling returns here and changes nothing.
    if (welcomeSaved?.enabled && !welcomeEnabled) {
      if (!window.confirm(t('settings.welcome.disable_confirm'))) return;
    }
    if (welcomeChannelUnresolved) {
      setWelcomeError(t('settings.welcome.channel_unresolved', { value: welcomeChannelTyped.trim() }));
      return;
    }
    setWelcomeSaving(true);
    setWelcomeSuccess("");
    setWelcomeError("");
    try {
      const res = await axios.put(`${API_BASE_URL}/settings/welcome/${activeGuildId}`, {
        enabled: welcomeEnabled,
        channel_id: welcomeChannelResolved.id || null,
        message: welcomeMessage,
      });
    if (!stillCurrentGuild()) return;
      const saved = {
        enabled: !!res.data.enabled,
        channel_id: res.data.channel_id || "",
        message: res.data.message || "",
      };
      setWelcomeSaved(saved);
      setWelcomeEnabled(saved.enabled);
      setWelcomeChannelId(saved.channel_id);
      setWelcomeChannelTyped(saved.channel_id || "");
      setWelcomeMessage(saved.message);
      setWelcomeSuccess(t('settings.welcome.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setWelcomeError(getRequestError(err, t('settings.welcome.save_failed')));
    } finally {
      if (stillCurrentGuild()) setWelcomeSaving(false);
    }
  };

  // Welcome card handlers: independent of handleWelcomeSave above (the
  // welcome text save never touches card state and vice versa).
  const handleWelcomeCardSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setWelcomeCardSaving(true);
    setWelcomeCardSuccess("");
    setWelcomeCardError("");
    try {
      const res = await axios.put(`${API_BASE_URL}/settings/welcome/${activeGuildId}/card`, {
        welcome_enabled: welcomeCardEnabled,
        goodbye_enabled: goodbyeCardEnabled,
        welcome_phrase: welcomeCardPhrase,
        goodbye_phrase: goodbyeCardPhrase,
      });
    if (!stillCurrentGuild()) return;
      applyWelcomeCard(res.data.card);
      setWelcomeCardSuccess(t('settings.welcome.card.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setWelcomeCardError(getRequestError(err, t('settings.welcome.card.save_failed')));
    } finally {
      if (stillCurrentGuild()) setWelcomeCardSaving(false);
    }
  };

  const handleWelcomeCardUpload = async (e) => {
    const stillCurrentGuild = currentGuildRequest();
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !canWrite) return;
    // Client-side mirror of the rank BannerUpload checks + the API caps.
    if (!['image/png', 'image/jpeg', 'image/jpg', 'image/webp'].includes(file.type)) {
      setWelcomeCardError(t('settings.welcome.card.invalid_image'));
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setWelcomeCardError(t('settings.welcome.card.image_too_large'));
      return;
    }
    setWelcomeCardUploading(true);
    setWelcomeCardSuccess("");
    setWelcomeCardError("");
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await axios.post(`${API_BASE_URL}/settings/welcome/${activeGuildId}/card/background`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 30000,
      });
    if (!stillCurrentGuild()) return;
      applyWelcomeCard(res.data.card);
      setWelcomeCardBackgroundVersion((v) => v + 1);
      setWelcomeCardSuccess(t('settings.welcome.card.uploaded'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setWelcomeCardError(getRequestError(err, t('settings.welcome.card.upload_failed')));
    } finally {
      if (stillCurrentGuild()) setWelcomeCardUploading(false);
    }
  };

  const handleWelcomeCardDelete = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setWelcomeCardBusy(true);
    setWelcomeCardSuccess("");
    setWelcomeCardError("");
    try {
      const res = await axios.delete(`${API_BASE_URL}/settings/welcome/${activeGuildId}/card/background`);
    if (!stillCurrentGuild()) return;
      applyWelcomeCard(res.data.card);
      setWelcomeCardPreviewUrl(null);
      setWelcomeCardBackgroundVersion((v) => v + 1);
      setWelcomeCardSuccess(t('settings.welcome.card.removed'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setWelcomeCardError(getRequestError(err, t('settings.welcome.card.remove_failed')));
    } finally {
      if (stillCurrentGuild()) setWelcomeCardBusy(false);
    }
  };

  // Discord one-time-token mint. CONTRACT (sibling-owned endpoint, not
  // implemented here): POST /settings/welcome/{guild_id}/card-token
  // returns JSON { token, expires_at }. The button only renders what
  // that contract returns; wording mirrors the rank-bg DM flow
  // (single-use code, expires soon, paste it where the bot asks).
  const handleWelcomeCardToken = async () => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite) return;
    setWelcomeCardTokenMinting(true);
    setWelcomeCardToken(null);
    setWelcomeCardError("");
    try {
      const res = await axios.post(`${API_BASE_URL}/settings/welcome/${activeGuildId}/card-token`, {});
    if (!stillCurrentGuild()) return;
      if (!res.data?.token) {
        setWelcomeCardError(t('settings.welcome.card.token_failed'));
        return;
      }
      setWelcomeCardToken({ token: res.data.token, expires_at: res.data.expires_at ?? null });
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setWelcomeCardError(getRequestError(err, t('settings.welcome.card.token_failed')));
    } finally {
      if (stillCurrentGuild()) setWelcomeCardTokenMinting(false);
    }
  };

  const handleJoinVerifySave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    setJoinVerifySaving(true);
    setJoinVerifySuccess("");
    setJoinVerifyError("");
    try {
      const res = await axios.post(`${API_BASE_URL}/settings/join-verification/${activeGuildId}`, {
        enabled: joinVerifyGateEnabled,
        channel_id: joinVerifyChannelId || "",
        verified_role_id: joinVerifyRoleId || "",
        hold_seconds: Number(joinVerifyHoldSeconds),
      });
    if (!stillCurrentGuild()) return;
      const saved = {
        gate_enabled: !!(res.data.gate_enabled ?? res.data.enabled),
        channel_id: res.data.channel_id || "",
        verified_role_id: res.data.verified_role_id || "",
        hold_seconds: String(res.data.hold_seconds ?? 86400),
      };
      setJoinVerifySaved(saved);
      setJoinVerifyGateEnabled(saved.gate_enabled);
      setJoinVerifyChannelId(saved.channel_id);
      setJoinVerifyRoleId(saved.verified_role_id);
      setJoinVerifyHoldSeconds(saved.hold_seconds);
      setJoinVerifySuccess(t('settings.join_verify.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setJoinVerifyError(getRequestError(err, t('settings.join_verify.save_failed')));
    } finally {
      if (stillCurrentGuild()) setJoinVerifySaving(false);
    }
  };

  const handleAutoRoleSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    setAutoRoleSaving(true);
    setAutoRoleSuccess("");
    setAutoRoleError("");
    try {
      const res = await axios.put(`${API_BASE_URL}/settings/auto-role/${activeGuildId}`, {
        role_id: autoRoleId || null,
      });
    if (!stillCurrentGuild()) return;
      const saved = {
        role_id: res.data.role_id || "",
      };
      setAutoRoleSaved(saved);
      setAutoRoleId(saved.role_id);
      setAutoRoleSuccess(t('settings.auto_role.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setAutoRoleError(getRequestError(err, t('settings.auto_role.save_failed')));
    } finally {
      if (stillCurrentGuild()) setAutoRoleSaving(false);
    }
  };

  // Bot-mediated web giveaway start: the API only queues the request
  // (503 feature_disabled while FLOW_GIVEAWAY_WEB_START_ENABLED is off);
  // the bot cog drains it and posts the announcement. Error details are
  // stable codes from the API, mapped to localized messages here.
  const handleGiveawayStart = async (e) => {
    const stillCurrentGuild = currentGuildRequest();
    if (e) e.preventDefault();
    if (giveawayStartSaving || giveawayStartPending || giveawayStartGateOff) return;
    const prize = giveawayStartPrize.trim();
    const channelId = giveawayStartChannelId;
    const previousIds = new Set(giveaways.map((gw) => String(gw.message_id)));
    setGiveawayStartSaving(true);
    setGiveawayStartSuccess("");
    setGiveawayStartError("");
    try {
      await axios.post(`${API_BASE_URL}/settings/giveaways/${activeGuildId}/start`, {
        channel_id: channelId,
        prize,
        winners_count: Number(giveawayStartWinners),
        duration_minutes: Number(giveawayStartDurationMinutes),
      });
      if (!stillCurrentGuild()) return;
      setGiveawayStartSuccess(t('settings.giveaways.start_success'));
      setGiveawayStartPrize("");
      // The bot drains the queue every ~10s, so poll the active list
      // for up to ~15s for the new entry instead of one racing
      // refetch; resubmit stays disabled while pending (dedupe).
      setGiveawayStartPending(true);
      let created = null;
      for (let attempt = 0; attempt < 6 && !created; attempt++) {
        await new Promise((resolve) => setTimeout(resolve, 2500));
        try {
          const res = await axios.get(`${API_BASE_URL}/settings/giveaways/${activeGuildId}?include_history=true`);
          if (!stillCurrentGuild()) return;
          if (typeof res.data.web_start_enabled === 'boolean') setGiveawayWebStartEnabled(res.data.web_start_enabled);
          const active = Array.isArray(res.data.active) ? res.data.active : [];
          setGiveaways(active);
          setGiveawayHistory((Array.isArray(res.data.history) ? res.data.history : []).slice(0, 20));
          setGiveawaysLoaded(true);
          created = active.find((gw) => !previousIds.has(String(gw.message_id)) && String(gw.prize) === prize && String(gw.channel_id) === String(channelId))
            || active.find((gw) => !previousIds.has(String(gw.message_id))) || null;
        } catch { /* keep polling until the budget runs out */ }
      }
      if (!stillCurrentGuild()) return;
      setGiveawayStartSuccess(created
        ? t('settings.giveaways.start_created', { prize })
        : t('settings.giveaways.start_not_visible'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      const detail = err?.response?.data?.detail;
      const localized = {
        feature_disabled: 'settings.giveaways.start_disabled',
        invalid_channel_id: 'settings.giveaways.start_invalid_channel',
        invalid_prize: 'settings.giveaways.start_invalid_prize',
        invalid_winners: 'settings.giveaways.start_invalid_winners',
        invalid_duration: 'settings.giveaways.start_invalid_duration',
      }[detail];
      if (detail === 'feature_disabled') setGiveawayWebStartEnabled(false);
      // Any other 503 is an outage, not the gate: generic failure copy.
      setGiveawayStartError(localized ? t(localized) : t('settings.giveaways.start_failed'));
    } finally {
      if (stillCurrentGuild()) {
        setGiveawayStartSaving(false);
        setGiveawayStartPending(false);
      }
    }
  };

  // Bot-mediated web role-menu publish: the API only queues the request
  // (503 feature_disabled while FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED is
  // off); the RoleMenus cog drains it and posts the panel via
  // publish_role_menu. Error details are stable codes from the API,
  // mapped to localized messages here.
  const handleRoleMenuPublishRoleToggle = (roleId, checked) => {
    const id = String(roleId);
    setRoleMenuPublishSuccess("");
    setRoleMenuPublishError("");
    setRoleMenuPublishRoleIds((prev) => {
      if (checked) {
        const cap = roleMenuPublishMode === 'buttons' ? 5 : 25;
        return prev.includes(id) || prev.length >= cap ? prev : [...prev, id];
      }
      return prev.filter((r) => r !== id);
    });
  };

  const handleRoleMenuPublish = async (e) => {
    const stillCurrentGuild = currentGuildRequest();
    if (e) e.preventDefault();
    if (roleMenuPublishSaving || roleMenuPublishPending || roleMenuPublishGateOff) return;
    const channelId = roleMenuPublishChannelId;
    const previousIds = new Set(roleMenus.map((m) => String(m.menu_id || m.message_id)));
    setRoleMenuPublishSaving(true);
    setRoleMenuPublishSuccess("");
    setRoleMenuPublishError("");
    try {
      await axios.post(`${API_BASE_URL}/settings/role-menus/${activeGuildId}/publish`, {
        channel_id: channelId,
        role_ids: roleMenuPublishRoleIds,
        mode: roleMenuPublishMode,
      });
      if (!stillCurrentGuild()) return;
      setRoleMenuPublishSuccess(t('settings.role_menus.publish_success'));
      // Poll the menus list for up to ~15s (bot drains every ~10s)
      // instead of one racing refetch; selections stay until the
      // panel lands and resubmit is disabled while pending (dedupe).
      setRoleMenuPublishPending(true);
      let created = null;
      for (let attempt = 0; attempt < 6 && !created; attempt++) {
        await new Promise((resolve) => setTimeout(resolve, 2500));
        try {
          const res = await axios.get(`${API_BASE_URL}/settings/role-menus/${activeGuildId}`);
          if (!stillCurrentGuild()) return;
          if (typeof res.data.web_publish_enabled === 'boolean') setRoleMenuWebPublishEnabled(res.data.web_publish_enabled);
          const menus = Array.isArray(res.data.menus) ? res.data.menus : [];
          setRoleMenus(menus);
          setRoleMenusLoaded(true);
          created = menus.find((m) => !previousIds.has(String(m.menu_id || m.message_id)) && String(m.channel_id) === String(channelId))
            || menus.find((m) => !previousIds.has(String(m.menu_id || m.message_id))) || null;
        } catch { /* keep polling until the budget runs out */ }
      }
      if (!stillCurrentGuild()) return;
      if (created) {
        setRoleMenuPublishRoleIds([]);
        setRoleMenuPublishSuccess(t('settings.role_menus.publish_created'));
      } else {
        setRoleMenuPublishSuccess(t('settings.role_menus.publish_not_visible'));
      }
    } catch (err) {
      if (!stillCurrentGuild()) return;
      const detail = err?.response?.data?.detail;
      const localized = {
        feature_disabled: 'settings.role_menus.publish_disabled',
        invalid_channel_id: 'settings.role_menus.publish_invalid_channel',
        invalid_role_ids: 'settings.role_menus.publish_invalid_roles',
        invalid_mode: 'settings.role_menus.publish_invalid_mode',
      }[detail];
      if (detail === 'feature_disabled') setRoleMenuWebPublishEnabled(false);
      // Any other 503 is an outage, not the gate: generic failure copy.
      setRoleMenuPublishError(localized ? t(localized) : t('settings.role_menus.publish_failed'));
    } finally {
      if (stillCurrentGuild()) {
        setRoleMenuPublishSaving(false);
        setRoleMenuPublishPending(false);
      }
    }
  };

  // Edit-in-place for one existing panel: roles + mode editable,
  // channel read-only (moving = delete the Discord message +
  // publish a new menu). Same queue/gate/polling shape as publish:
  // POST queues action=edit, then poll the list until that menu's
  // role_ids/mode match what was submitted (or ~15s elapse).
  const handleRoleMenuEditOpen = (menu) => {
    setRoleMenuEditMenuId(String(menu.menu_id));
    setRoleMenuEditMode(menu.menu_mode || menu.mode || 'select');
    setRoleMenuEditRoleIds((Array.isArray(menu.role_ids) ? menu.role_ids : []).map((r) => String(r)));
    setRoleMenuEditSuccess("");
    setRoleMenuEditError("");
  };

  const handleRoleMenuEditRoleToggle = (roleId, checked) => {
    const id = String(roleId);
    setRoleMenuEditSuccess("");
    setRoleMenuEditError("");
    setRoleMenuEditRoleIds((prev) => {
      if (checked) {
        const cap = roleMenuEditMode === 'buttons' ? 5 : 25;
        return prev.includes(id) || prev.length >= cap ? prev : [...prev, id];
      }
      return prev.filter((r) => r !== id);
    });
  };

  const handleRoleMenuEdit = async (e) => {
    const stillCurrentGuild = currentGuildRequest();
    if (e) e.preventDefault();
    if (roleMenuEditSaving || roleMenuEditPending || roleMenuPublishGateOff) return;
    const menuId = roleMenuEditMenuId;
    const submittedMode = roleMenuEditMode;
    const submittedRoleIds = [...roleMenuEditRoleIds].map((r) => String(r)).sort();
    setRoleMenuEditSaving(true);
    setRoleMenuEditSuccess("");
    setRoleMenuEditError("");
    try {
      await axios.post(`${API_BASE_URL}/settings/role-menus/${activeGuildId}/edit`, {
        menu_id: menuId,
        role_ids: roleMenuEditRoleIds,
        mode: roleMenuEditMode,
      });
      if (!stillCurrentGuild()) return;
      setRoleMenuEditSuccess(t('settings.role_menus.edit_success'));
      setRoleMenuEditPending(true);
      let updated = null;
      for (let attempt = 0; attempt < 6 && !updated; attempt++) {
        await new Promise((resolve) => setTimeout(resolve, 2500));
        try {
          const res = await axios.get(`${API_BASE_URL}/settings/role-menus/${activeGuildId}`);
          if (!stillCurrentGuild()) return;
          if (typeof res.data.web_publish_enabled === 'boolean') setRoleMenuWebPublishEnabled(res.data.web_publish_enabled);
          const menus = Array.isArray(res.data.menus) ? res.data.menus : [];
          setRoleMenus(menus);
          setRoleMenusLoaded(true);
          updated = menus.find((m) => String(m.menu_id) === String(menuId)
            && String(m.menu_mode || m.mode) === submittedMode
            && (Array.isArray(m.role_ids) ? m.role_ids : []).map((r) => String(r)).sort().join(',') === submittedRoleIds.join(',')) || null;
        } catch { /* keep polling until the budget runs out */ }
      }
      if (!stillCurrentGuild()) return;
      if (updated) {
        setRoleMenuEditMenuId("");
        setRoleMenuEditRoleIds([]);
        setRoleMenuEditSuccess(t('settings.role_menus.edit_updated'));
      } else {
        setRoleMenuEditSuccess(t('settings.role_menus.edit_not_visible'));
      }
    } catch (err) {
      if (!stillCurrentGuild()) return;
      const detail = err?.response?.data?.detail;
      const localized = {
        feature_disabled: 'settings.role_menus.publish_disabled',
        invalid_menu_id: 'settings.role_menus.edit_invalid_menu',
        invalid_role_ids: 'settings.role_menus.publish_invalid_roles',
        invalid_mode: 'settings.role_menus.publish_invalid_mode',
      }[detail];
      if (detail === 'feature_disabled') setRoleMenuWebPublishEnabled(false);
      setRoleMenuEditError(localized ? t(localized) : t('settings.role_menus.edit_failed'));
    } finally {
      if (stillCurrentGuild()) {
        setRoleMenuEditSaving(false);
        setRoleMenuEditPending(false);
      }
    }
  };

  const handleAutoModRuleChange = (rule, field, value) => {
    setAutoModRules(prev => ({ ...prev, [rule]: { ...prev[rule], [field]: value } }));
    setAutoModSuccess("");
    setAutoModError("");
  };

  const handleAutoModPunishmentChange = (rule, field, value) => {
    setAutoModPunishments(prev => ({ ...prev, [rule]: { ...prev[rule], [field]: value } }));
    setAutoModSuccess("");
    setAutoModError("");
  };

  const handleAutoModSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    setAutoModSuccess("");
    setAutoModError("");
    const rules = {};
    const punishments = {};
    const parseLimit = (raw, min, max) => {
      const text = String(raw ?? "").trim();
      if (!/^-?\d+$/.test(text)) return null;
      const value = parseInt(text, 10);
      return value >= min && value <= max ? value : null;
    };
    for (const key of AUTOMOD_RULES) {
      const draft = autoModRules[key] || { enabled: false };
      if (AUTOMOD_DEPTH_RULES[key]) {
        const bounds = AUTOMOD_DEPTH_RULES[key];
        const threshold = parseLimit(draft.threshold, bounds.threshold[0], bounds.threshold[1]);
        const window = parseLimit(draft.window, bounds.window[0], bounds.window[1]);
        const timeout = parseLimit(draft.timeout_minutes, 0, 1440);
        if (threshold === null || window === null || timeout === null) {
          setAutoModError(t('settings.automod.limits_invalid'));
          return;
        }
        rules[key] = { enabled: !!draft.enabled, threshold, window, timeout_minutes: timeout };
      } else {
        rules[key] = { enabled: !!draft.enabled };
      }
      const pun = autoModPunishments[key] || { action: "delete", timeout_minutes: "0" };
      const punTimeout = parseLimit(pun.timeout_minutes, 0, 1440);
      if (punTimeout === null || !AUTOMOD_ACTIONS.includes(pun.action)) {
        setAutoModError(t('settings.automod.limits_invalid'));
        return;
      }
      punishments[key] = { action: pun.action, timeout_minutes: punTimeout };
    }
    const whitelist = autoModWhitelistText.split(/[\s,]+/).map(s => s.trim()).filter(Boolean);
    setAutoModSaving(true);
    try {
      const res = await axios.put(`${API_BASE_URL}/settings/automod/${activeGuildId}`, {
        rules,
        punishments,
        whitelist,
        log_channel_id: autoModLogChannelId || "",
        ignored_role_id: autoModIgnoredRoleId || "",
      });
      if (!stillCurrentGuild()) return;
      applyAutoMod(res.data);
      setAutoModSuccess(t('settings.automod.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setAutoModError(getRequestError(err, t('settings.automod.save_failed')));
    } finally {
      if (stillCurrentGuild()) setAutoModSaving(false);
    }
  };

  const handleLevelRewardRowChange = (index, field, value) => {
    setLevelRewards(prev => prev.map((row, i) => (i === index ? { ...row, [field]: value } : row)));
    setLevelRewardSuccess("");
  };

  const handleAddLevelRewardRow = () => {
    setLevelRewards(prev => [...prev, { level: "", role_id: "" }]);
    setLevelRewardSuccess("");
  };

  const handleRemoveLevelRewardRow = (index) => {
    setLevelRewards(prev => prev.filter((_, i) => i !== index));
    setLevelRewardSuccess("");
  };

  const handleLevelRewardsSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    setLevelRewardSuccess("");
    setLevelRewardError("");
    const seen = new Set();
    const rewards = [];
    for (const row of levelRewards) {
      const level = parseInt(row.level, 10);
      if (!Number.isInteger(level) || level < 1 || level > 100 || String(row.level).trim() !== String(level)) {
        setLevelRewardError(t('settings.levelrewards.level_range'));
        return;
      }
      if (seen.has(level)) {
        setLevelRewardError(t('settings.levelrewards.duplicate_level', { level }));
        return;
      }
      seen.add(level);
      if (!row.role_id) {
        setLevelRewardError(t('settings.levelrewards.role_missing'));
        return;
      }
      rewards.push({ level, role_id: String(row.role_id) });
    }
    setLevelRewardSaving(true);
    try {
      const res = await axios.put(`${API_BASE_URL}/level-rewards/${activeGuildId}`, { rewards, mode: levelRewardMode });
    if (!stillCurrentGuild()) return;
      setLevelRewards((res.data.rewards || rewards).map(r => ({ level: String(r.level), role_id: String(r.role_id) })));
      setLevelRewardMode(res.data.mode === 'sequential' ? 'sequential' : 'stack');
      setLevelRewardsSavedJson(JSON.stringify({ rewards: (res.data.rewards || rewards).map(r => ({ level: String(r.level), role_id: String(r.role_id) })), mode: res.data.mode === 'sequential' ? 'sequential' : 'stack' }));
      setLevelRewardSuccess(t('settings.levelrewards.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setLevelRewardError(getRequestError(err, t('settings.levelrewards.save_failed')));
    } finally {
      if (stillCurrentGuild()) setLevelRewardSaving(false);
    }
  };

  const handleLevelIgnoredChange = (index, value) => {
    setLevelIgnoredIds(prev => prev.map((id, i) => (i === index ? value : id)));
    setLevelSettingsSuccess("");
  };

  const handleAddLevelIgnored = () => {
    setLevelIgnoredIds(prev => [...prev, ""]);
    setLevelSettingsSuccess("");
  };

  const handleRemoveLevelIgnored = (index) => {
    setLevelIgnoredIds(prev => prev.filter((_, i) => i !== index));
    setLevelSettingsSuccess("");
  };

  const handleLevelMultiplierRowChange = (index, field, value) => {
    setLevelMultipliers(prev => prev.map((row, i) => (i === index ? { ...row, [field]: value } : row)));
    setLevelSettingsSuccess("");
  };

  const handleAddLevelMultiplier = () => {
    setLevelMultipliers(prev => [...prev, { role_id: "", multiplier: "" }]);
    setLevelSettingsSuccess("");
  };

  const handleRemoveLevelMultiplier = (index) => {
    setLevelMultipliers(prev => prev.filter((_, i) => i !== index));
    setLevelSettingsSuccess("");
  };

  const handleLevelSettingsSave = async () => {
    const stillCurrentGuild = currentGuildRequest();
    setLevelSettingsSuccess("");
    setLevelSettingsError("");
    const parseXp = (raw) => {
      if (String(raw).trim() === "") return null;
      const n = parseInt(raw, 10);
      if (!Number.isInteger(n) || n < 0 || String(raw).trim() !== String(n)) return undefined;
      return n;
    };
    const minXp = parseXp(levelMinXp);
    const maxXp = parseXp(levelMaxXp);
    if (minXp === undefined || maxXp === undefined) {
      setLevelSettingsError(t('settings.levelsettings.xp_range'));
      return;
    }
    if ((maxXp ?? 25) < (minXp ?? 15)) {
      setLevelSettingsError(t('settings.levelsettings.xp_range'));
      return;
    }
    const seenRoles = new Set();
    const multipliers = [];
    for (const row of levelMultipliers) {
      if (!row.role_id) {
        setLevelSettingsError(t('settings.levelsettings.mult_role_missing'));
        return;
      }
      if (seenRoles.has(String(row.role_id))) {
        setLevelSettingsError(t('settings.levelsettings.mult_duplicate', { role: row.role_id }));
        return;
      }
      seenRoles.add(String(row.role_id));
      const multiplier = Number(row.multiplier);
      if (!Number.isFinite(multiplier) || multiplier <= 0) {
        setLevelSettingsError(t('settings.levelsettings.mult_invalid'));
        return;
      }
      multipliers.push({ role_id: String(row.role_id), multiplier });
    }
    setLevelSettingsSaving(true);
    try {
      const res = await axios.put(`${API_BASE_URL}/level-settings/${activeGuildId}`, {
        channel_id: levelChannelId || null,
        min_xp: minXp,
        max_xp: maxXp,
        ignored_channel_ids: levelIgnoredIds.filter(Boolean).map(String),
        multipliers,
      });
      if (!stillCurrentGuild()) return;
      setLevelChannelId(res.data.channel_id || "");
      setLevelMinXp(res.data.min_xp === null || res.data.min_xp === undefined ? "" : String(res.data.min_xp));
      setLevelMaxXp(res.data.max_xp === null || res.data.max_xp === undefined ? "" : String(res.data.max_xp));
      setLevelIgnoredIds((res.data.ignored_channel_ids || []).map(String));
      setLevelMultipliers((res.data.multipliers || multipliers).map(m => ({ role_id: String(m.role_id), multiplayer: String(m.multiplier) })));
      setLevelSettingsSavedJson(JSON.stringify({ channel_id: res.data.channel_id || "", min_xp: res.data.min_xp === null || res.data.min_xp === undefined ? "" : String(res.data.min_xp), max_xp: res.data.max_xp === null || res.data.max_xp === undefined ? "" : String(res.data.max_xp), ignored_channel_ids: (res.data.ignored_channel_ids || []).map(String), multipliers: (res.data.multipliers || multipliers).map(m => ({ role_id: String(m.role_id), multiplayer: String(m.multiplier) })) }));
      setLevelSettingsSuccess(t('settings.levelsettings.saved'));
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error(err);
      setLevelSettingsError(getRequestError(err, t('settings.levelsettings.save_failed')));
    } finally {
      if (stillCurrentGuild()) setLevelSettingsSaving(false);
    }
  };

  const toggleSetting = async (settingName) => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite || logBusyKey) return;
    setSettingsAlert("");
    const current  = settings[settingName] || 'off';
    const newState = current === 'on' ? 'off' : 'on';
    setLogBusyKey(settingName);
    setLogStatus(null);
    setSettings(prev => ({ ...prev, [settingName]: newState }));
    try {
      await axios.post(`${API_BASE_URL}/settings/${activeGuildId}`, {
        setting_name: settingName,
        state: newState,
      });
      setLogStatus({ kind: 'success', text: t('settings.page.log_saved') });
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error('Failed to update switch:', err);
      setSettings(prev => ({ ...prev, [settingName]: current }));
      setLogStatus({ kind: 'error', text: getRequestError(err, t('settings.page.error_toggle_save')) });
    } finally {
      setLogBusyKey(null);
    }
  };

  const handleChannelChange = async (columnKey, channelId) => {
    const stillCurrentGuild = currentGuildRequest();
    if (!canWrite || channelLoading) return;
    setSettingsAlert("");
    const prev = channelSettings[columnKey];
    const newVal = channelId || null;
    setLogStatus(null);
    setChannelSettings(p => ({ ...p, [columnKey]: newVal }));
    setChannelLoading(true);
    try {
      await axios.post(`${API_BASE_URL}/channel-setting/${activeGuildId}`, {
        column: columnKey,
        channel_id: newVal,
      });
      setLogStatus({ kind: 'success', text: t('settings.page.log_saved') });
    } catch (err) {
      if (!stillCurrentGuild()) return;
      console.error('Failed to update channel setting:', err);
      setChannelSettings(p => ({ ...p, [columnKey]: prev }));
      setLogStatus({ kind: 'error', text: getRequestError(err, t('settings.page.error_channel_save')) });
    } finally {
      if (stillCurrentGuild()) setChannelLoading(false);
    }
  };

  const activeCat = CATEGORIES.find(c => c.id === activeCategory);

  const scrollToSettingsSection = (sectionId) => {
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      // Brief highlight ring so a search/deep-link jump is locatable.
      el.style.boxShadow = '0 0 0 2px var(--accent, #4D7C0F)';
      if (sectionHighlightTimerRef.current) window.clearTimeout(sectionHighlightTimerRef.current);
      sectionHighlightTimerRef.current = window.setTimeout(() => { el.style.boxShadow = ''; }, 2000);
    }
  };

  const settingsSearchResults = filterSettingsSearch(SETTINGS_SEARCH_INDEX, settingsSearchQuery, t);

  const jumpToSettingsSearchResult = (entry) => {
    if (!entry) return;
    setSettingsSearchOpen(false);
    if (entry.kind === 'category') {
      setActiveCategory(entry.categoryId);
      window.setTimeout(() => scrollToSettingsSection(SETTINGS_CATEGORY_ANCHOR), 50);
    } else {
      scrollToSettingsSection(entry.id);
    }
  };

  // Deep links from Overview essentials (e.g. /logs/settings#settings-section-welcome):
  // on arrival, scroll to the named section anchor and highlight it.
  useEffect(() => {
    const id = (location.hash || '').replace(/^#/, '');
    if (id && SETTINGS_SECTION_LINKS.some((section) => section.id === id)) {
      const timer = window.setTimeout(() => scrollToSettingsSection(id), 80);
      return () => window.clearTimeout(timer);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- scroll helper is recreated per render; hash is the trigger
  }, [location.hash]);

  const isReadOnlyLanguage = !canWrite;
  const languageDirty = languageLoaded && !!selectedLanguage && selectedLanguage !== (serverLanguage ?? "");
  const canSaveLanguage = languageLoaded && !isReadOnlyLanguage && languageDirty && !languageSaving;
  const serverLanguageUnsupported = languageLoaded && !!serverLanguage && !SUPPORTED_LOCALES.includes(serverLanguage);
  const isReadOnlyWelcome = !canWrite;
  const welcomeDirty = welcomeLoaded && !!welcomeSaved && (
    welcomeEnabled !== welcomeSaved.enabled ||
    (welcomeChannelUnresolved ? welcomeChannelTyped.trim() : welcomeChannelResolved.id) !== (welcomeSaved.channel_id || "") ||
    welcomeMessage !== welcomeSaved.message
  );
  const canSaveWelcome = welcomeLoaded && !isReadOnlyWelcome && welcomeDirty && !welcomeSaving && !welcomeChannelUnresolved;
  const welcomeCardDirty = welcomeLoaded && !!welcomeCardSaved && (
    welcomeCardEnabled !== welcomeCardSaved.welcome_enabled ||
    goodbyeCardEnabled !== welcomeCardSaved.goodbye_enabled ||
    welcomeCardPhrase !== welcomeCardSaved.welcome_phrase ||
    goodbyeCardPhrase !== welcomeCardSaved.goodbye_phrase
  );
  const canSaveWelcomeCard = welcomeLoaded && !isReadOnlyWelcome && welcomeCardDirty && !welcomeCardSaving && !welcomeCardUploading && !welcomeCardBusy;
  const welcomeCardTokenExpiresLabel = welcomeCardToken?.expires_at == null ? "" : (
    typeof welcomeCardToken.expires_at === 'number'
      ? new Date(welcomeCardToken.expires_at * 1000).toLocaleString()
      : String(welcomeCardToken.expires_at)
  );
  const isReadOnlyJoinVerify = !canWrite;
  // Text-capable channels only for the gate picker: voice/category/forum
  // channels cannot receive the verify button and would silently fail
  // open every join. Server list preferred; fall back to filtering the
  // cached list by channel_type (unknown legacy types kept until resync).
  const joinVerifyChannelOptions = joinVerifyTextChannels ?? availableChannels.filter(
    (ch) => ch.channel_type === null || ch.channel_type === undefined || ch.channel_type === "" || [0, 5].includes(Number(ch.channel_type))
  );
  const joinVerifyHoldHintKey = {
    '3600': 'settings.join_verify.hold_hint_3600',
    '21600': 'settings.join_verify.hold_hint_21600',
    '86400': 'settings.join_verify.hold_hint_86400',
    '259200': 'settings.join_verify.hold_hint_259200',
    '0': 'settings.join_verify.hold_hint_never',
  }[joinVerifyHoldSeconds];
  const joinVerifyDirty = joinVerifyLoaded && !!joinVerifySaved && (
    joinVerifyGateEnabled !== !!joinVerifySaved.gate_enabled ||
    joinVerifyChannelId !== (joinVerifySaved.channel_id || "") ||
    joinVerifyRoleId !== (joinVerifySaved.verified_role_id || "") ||
    joinVerifyHoldSeconds !== (joinVerifySaved.hold_seconds || "86400")
  );
  const canSaveJoinVerify = joinVerifyLoaded && !isReadOnlyJoinVerify && joinVerifyDirty && !joinVerifySaving;
  const isReadOnlyAutoRole = !canWrite;
  const autoRoleDirty = autoRoleLoaded && !!autoRoleSaved && (
    autoRoleId !== (autoRoleSaved.role_id || "")
  );
  const canSaveAutoRole = autoRoleLoaded && !isReadOnlyAutoRole && autoRoleDirty && !autoRoleSaving;
  const isReadOnlyLevelRewards = !canWrite;
  const canSaveLevelRewards = levelRewardsLoaded && !isReadOnlyLevelRewards && !levelRewardSaving;
  const isReadOnlyAutoMod = !canWrite;
  const autoModDirty = autoModLoaded && !!autoModSavedJson && JSON.stringify(autoModDraft) !== autoModSavedJson;
  const canSaveAutoMod = autoModLoaded && !isReadOnlyAutoMod && autoModDirty && !autoModSaving;
  const isReadOnlyLevelSettings = !canWrite;
  const isReadOnlyTicket = !canWrite;
  const isReadOnlyPrivateVoice = !canWrite;
  const canSaveTicket = canWrite && !ticketSaving;
  const canSavePrivateVoiceManual = canWrite && !pvLoading && !!selectedCat && !!selectedVoice;
  const canSaveLevelSettings = levelSettingsLoaded && !isReadOnlyLevelSettings && !levelSettingsSaving;
  // Level/ticket/private-voice drafts had no saved-snapshot comparison
  // (their canSave* above stay untouched); derive their dirty flags from
  // the loaded snapshots kept beside them, same pattern as autoModSavedJson.
  const levelRewardsDirty = levelRewardsLoaded && !!levelRewardsSavedJson && JSON.stringify({ rewards: levelRewards, mode: levelRewardMode }) !== levelRewardsSavedJson;
  const levelSettingsDirty = levelSettingsLoaded && !!levelSettingsSavedJson && JSON.stringify({ channel_id: levelChannelId, min_xp: levelMinXp, max_xp: levelMaxXp, ignored_channel_ids: levelIgnoredIds, multipliers: levelMultipliers }) !== levelSettingsSavedJson;
  const ticketDirty = !!ticketSettingsSavedJson && JSON.stringify(ticketSettings) !== ticketSettingsSavedJson;
  const privateVoiceManualDirty = selectedCat !== (privateVoice?.category_id || "") || selectedVoice !== (privateVoice?.hub_id || "");
  // Single derived dirty flag for the leave guard: OR of the existing
  // per-section snapshot comparisons above, no parallel dirty state.
  const isSettingsDirty = languageDirty || welcomeDirty || welcomeCardDirty || joinVerifyDirty || autoRoleDirty || autoModDirty || levelRewardsDirty || levelSettingsDirty || ticketDirty || privateVoiceManualDirty;
  const isSettingsDirtyRef = useRef(false);
  useEffect(() => { isSettingsDirtyRef.current = isSettingsDirty; }, [isSettingsDirty]);
  const leaveBypassRef = useRef(false);

  // Guild-switch guard: registered with GuildContext so a switch away
  // while dirty asks first; cancelling vetoes the switch (guild and
  // localStorage stay untouched — see changeGuild in GuildContext).
  useEffect(() => {
    if (!registerGuildChangeGuard) return undefined;
    return registerGuildChangeGuard((nextGuildId) => {
      if (!isSettingsDirtyRef.current || !nextGuildId || nextGuildId === activeGuildId) return true;
      return window.confirm(t('settings.page.dirty_leave_confirm'));
    });
  }, [registerGuildChangeGuard, activeGuildId, t]);

  // In-page navigation + unload guard while dirty. BrowserRouter has no
  // data-router blocker, so same-tab anchor clicks are intercepted in the
  // capture phase (sidebar NavLinks are anchors) and unload/reload goes
  // through beforeunload. Browser back/forward (popstate) cannot be
  // vetoed this way and is not intercepted (reported remainder).
  useEffect(() => {
    if (!isSettingsDirty) return undefined;
    const message = t('settings.page.dirty_leave_confirm');
    const onBeforeUnload = (event) => {
      if (leaveBypassRef.current) return;
      event.preventDefault();
      event.returnValue = message;
    };
    window.addEventListener('beforeunload', onBeforeUnload);
    const onClickCapture = (event) => {
      if (leaveBypassRef.current) return;
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const anchor = event.target instanceof Element ? event.target.closest('a[href]') : null;
      if (!anchor || anchor.target === '_blank') return;
      const href = anchor.getAttribute('href');
      if (!href || href.startsWith('#')) return;
      let url;
      try { url = new URL(anchor.href, window.location.href); } catch { return; }
      if (url.origin !== window.location.origin) return;
      if (url.pathname === window.location.pathname && url.search === window.location.search) return;
      event.preventDefault();
      event.stopPropagation();
      if (window.confirm(message)) {
        // Re-dispatch the confirmed click so React Router Link (or a plain
        // anchor) performs its own navigation; the bypass also covers the
        // beforeunload of a plain-anchor unload.
        leaveBypassRef.current = true;
        anchor.click();
        window.setTimeout(() => { leaveBypassRef.current = false; }, 0);
      }
    };
    document.addEventListener('click', onClickCapture, true);
    return () => {
      window.removeEventListener('beforeunload', onBeforeUnload);
      document.removeEventListener('click', onClickCapture, true);
    };
  }, [isSettingsDirty, t]);
  const isReadOnlyGiveaways = !canWrite;
  const isReadOnlyPolls = !canWrite;
  const isReadOnlyGiveawayStart = !canWrite;
  const isReadOnlyRoleMenuPublish = !canWrite;
  // Queued-action pickers offer text-capable channels only: the typed
  // list from GET /channels when present, else the cached list
  // filtered by channel_type (unknown legacy types kept), else all.
  const queueTextChannelOptions = queueTextChannels ?? availableChannels.filter(
    (ch) => ch.channel_type === null || ch.channel_type === undefined || ch.channel_type === "" || [0, 5].includes(Number(ch.channel_type))
  );
  const giveawayStartGateOff = giveawayWebStartEnabled === false;
  const roleMenuPublishGateOff = roleMenuWebPublishEnabled === false;
  // Mirror core.role_menus.role_ineligible_reason on whatever flags the
  // role payload carries (managed/@everyone/administrator/position vs
  // bot top); roles without flag data stay selectable.
  const roleMenuRoleIneligibleKey = (role) => {
    if (!role) return 'settings.role_menus.publish_role_everyone';
    if (String(role.id) === String(activeGuildId) || role.is_default || role.name === '@everyone') return 'settings.role_menus.publish_role_everyone';
    if (role.managed) return 'settings.role_menus.publish_role_managed';
    const perms = role.permissions;
    let isAdmin = false;
    try {
      isAdmin = !!(perms && typeof perms === 'object' ? perms.administrator : (perms != null && (BigInt(perms) & 8n) === 8n));
    } catch { isAdmin = false; }
    if (isAdmin) return 'settings.role_menus.publish_role_admin';
    if (roleMenuBotTopPosition != null && role.position != null && Number(role.position) >= Number(roleMenuBotTopPosition)) return 'settings.role_menus.publish_role_above_bot';
    return "";
  };

  // Root cause of the unreachable Welcome panel: this column used to be
  // height:100% with no overflow, nested inside LogSystemLayout's
  // overflow:hidden route wrapper, so the stacked always-visible panels
  // (language, welcome, ...) were clipped at the viewport bottom with
  // no way to scroll to them. The root is now the scroll container.
  return (
    <div className="settings-page-scroll" style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0, overflowY: 'auto', overflowX: 'hidden', padding: '24px', boxSizing: 'border-box' }}>
      <header style={{ marginBottom: '24px' }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Settings size={32} color="var(--accent-blue)" /> {t('settings.page.title')}
        </h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '8px' }}>{t('settings.page.subtitle')}</p>
        <p style={{ color: 'var(--text-muted)', marginTop: '8px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('settings.page.discord_only_note')}</p>
      </header>

      <div style={{ position: 'relative', marginBottom: '16px' }}>
        <label htmlFor="settings-search-input" style={{ position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{t('settings.page.search_label')}</label>
        <Search size={16} aria-hidden="true" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)', pointerEvents: 'none' }} />
        <input
          id="settings-search-input"
          type="search"
          role="combobox"
          aria-expanded={settingsSearchOpen}
          aria-controls="settings-search-results"
          aria-label={t('settings.page.search_label')}
          value={settingsSearchQuery}
          placeholder={t('settings.page.search_placeholder')}
          onChange={(e) => { setSettingsSearchQuery(e.target.value); setSettingsSearchOpen(true); }}
          onFocus={() => setSettingsSearchOpen(true)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') { setSettingsSearchQuery(''); setSettingsSearchOpen(false); }
            else if (e.key === 'Enter') { e.preventDefault(); jumpToSettingsSearchResult(settingsSearchResults[0]); }
          }}
          style={{ width: '100%', boxSizing: 'border-box', padding: '10px 14px 10px 38px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(17, 21, 8, 0.03)', color: 'var(--text-primary)', fontSize: '0.95rem', fontFamily: 'inherit' }}
        />
        {settingsSearchOpen && settingsSearchQuery.trim() !== '' && (
          <div id="settings-search-results" role="listbox" aria-label={t('settings.page.search_label')} style={{ position: 'absolute', top: '100%', left: 0, right: 0, marginTop: '8px', zIndex: 60, background: 'var(--panel-bg)', border: '1px solid var(--panel-border)', borderRadius: '12px', maxHeight: '320px', overflowY: 'auto', boxShadow: '0 8px 24px rgba(0,0,0,0.5)' }}>
            {settingsSearchResults.length === 0 ? (
              <div style={{ padding: '12px 16px', color: 'var(--text-muted)' }}>{t('settings.page.search_no_results')}</div>
            ) : settingsSearchResults.map((entry) => (
              <button
                key={`${entry.kind}-${entry.categoryId || entry.id}`}
                type="button"
                role="option"
                aria-selected="false"
                onMouseDown={(e) => { e.preventDefault(); jumpToSettingsSearchResult(entry); }}
                style={{ width: '100%', border: 'none', fontFamily: 'inherit', textAlign: 'left', padding: '10px 16px', cursor: 'pointer', background: 'transparent', color: 'var(--text-primary)' }}
              >
                <span style={{ display: 'block', fontWeight: 600, fontSize: '0.92rem' }}>{entry.label}</span>
                {entry.desc && <span style={{ display: 'block', color: 'var(--text-muted)', fontSize: '0.83rem', marginTop: '2px' }}>{entry.desc}</span>}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Pre-mounted live regions: rendered unconditionally so a save
          result set in the same render is announced (flow9 lesson). */}
      <div role="status" aria-live="polite" aria-atomic="true" style={settingsStatus ? { padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{settingsStatus}</div>
      <div role="alert" aria-live="assertive" aria-atomic="true" style={settingsAlert ? { padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{settingsAlert}</div>

      <nav aria-label={t('settings.page.sections_nav')} style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '24px' }}>
        {SETTINGS_SECTION_LINKS.map((section) => (
          <button
            key={section.id}
            type="button"
            onClick={() => scrollToSettingsSection(section.id)}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '8px 14px', borderRadius: '999px', border: '1px solid var(--panel-border)', background: 'rgba(17, 21, 8, 0.03)', color: 'var(--text-secondary)', fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer', fontFamily: 'inherit' }}
          >
            {section.id === 'settings-section-welcome' && <Sparkles size={14} aria-hidden="true" />}
            {t(section.labelKey)}
          </button>
        ))}
      </nav>

      {loadError && (
        <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {loadError}
        </div>
      )}

      {/* ── Server language (independent of category, always visible) ── */}
      <div id="settings-section-language" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.language.title')}
        </h2>
        <p className="settings-section-subtitle" style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '4px' }}>
          {t('settings.language.desc')}
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
          {t('settings.language.panel_note')}
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
          {t('settings.language.discord_hint')}
        </p>

        {!languageLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : t('settings.language.not_loaded')}
          </div>
        ) : (
          <>
            {serverLanguageUnsupported && (
              <div style={{ fontSize: '0.85rem', color: 'var(--accent-yellow)', marginBottom: '12px' }}>
                {t('settings.language.unsupported_current', { code: serverLanguage })}
              </div>
            )}
            {!serverLanguage && (
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.language.current_default_hint')}
              </div>
            )}
            <div role="radiogroup" aria-label={t('settings.language.title')} style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '16px' }}>
              {SUPPORTED_LOCALES.map((code) => {
                const isCurrent = serverLanguage === code;
                const isSelected = selectedLanguage === code;
                return (
                  <button
                    key={code}
                    type="button"
                    role="radio"
                    aria-checked={isSelected}
                    disabled={isReadOnlyLanguage}
                    onClick={() => { setSelectedLanguage(code); setLanguageSuccess(""); setLanguageError(""); }}
                    style={{
                      display: 'flex', alignItems: 'center', gap: '10px', textAlign: 'left',
                      padding: '10px 14px', borderRadius: '10px', cursor: isReadOnlyLanguage ? 'not-allowed' : 'pointer',
                      background: isSelected ? 'rgba(16, 185, 129, 0.12)' : 'rgba(17, 21, 8, 0.03)',
                      border: `1px solid ${isSelected ? 'var(--color-cyan)' : 'var(--panel-border)'}`,
                      color: 'var(--text-primary)', fontSize: '0.95rem', fontWeight: 600, opacity: isReadOnlyLanguage ? 0.6 : 1,
                    }}
                  >
                    <span>{isSelected ? '◉' : '○'}</span>
                    <span>{LANGUAGE_NAMES[code]}</span>
                    {isCurrent && <span aria-hidden="true">✅</span>}
                  </button>
                );
              })}
            </div>

            {isReadOnlyLanguage && (
              <div id="settings-save-reason-language" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {permissionLoading ? t('settings.page.permission_checking') : t('settings.language.read_only')}
              </div>
            )}
            {!isReadOnlyLanguage && !languageDirty && (
              <div id="settings-save-reason-language" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.language.save_hint')}
              </div>
            )}
            <div role="status" aria-live="polite" aria-atomic="true" style={languageSuccess ? { padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{languageSuccess}</div>
            <div role="alert" aria-live="assertive" aria-atomic="true" style={languageError ? { padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' } : { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' }}>{languageError}</div>
            <button
              className="settings-sticky-save"
              onClick={handleLanguageSave}
              disabled={!canSaveLanguage}
              title={saveReason(canSaveLanguage, languageSaving)}
              aria-describedby={saveReason(canSaveLanguage, languageSaving) ? 'settings-save-reason-language' : undefined}
              style={{
                padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                border: 'none', borderRadius: '8px', cursor: canSaveLanguage ? 'pointer' : 'not-allowed', opacity: canSaveLanguage ? 1 : 0.6,
              }}
            >
              {languageSaving ? t('common.loading') : t('settings.language.save')}
            </button>
          </>
        )}
      </div>

      {/* ── Welcome channel (independent of category, always visible) ── */}
      <div id="settings-section-welcome" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.welcome.title')}
        </h2>
        <p className="settings-section-subtitle" style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
          {t('settings.welcome.desc')}
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', lineHeight: 1.6, marginBottom: '16px' }}>{t('settings.welcome.discord_note')}</p>

        {!welcomeLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : t('settings.welcome.not_loaded')}
          </div>
        ) : (
          <>
            <label style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px', color: 'var(--text-primary)', fontSize: '0.95rem', fontWeight: 600, cursor: isReadOnlyWelcome ? 'not-allowed' : 'pointer' }}>
              <input
                type="checkbox"
                checked={welcomeEnabled}
                disabled={isReadOnlyWelcome}
                onChange={(e) => { setWelcomeEnabled(e.target.checked); setWelcomeSuccess(""); setWelcomeError(""); }}
              />
              {t('settings.welcome.enabled')}
            </label>

            {!isReadOnlyWelcome && !welcomeEnabled && (
              <div id="settings-welcome-disabled-reason" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.welcome.disabled_reason')}
              </div>
            )}

            <label htmlFor="settings-welcome-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.welcome.channel')}
            </label>
            <select
              id="settings-welcome-channel"
              value={welcomeChannelId}
              disabled={isReadOnlyWelcome || !welcomeEnabled}
              aria-describedby={!isReadOnlyWelcome && !welcomeEnabled ? 'settings-welcome-disabled-reason' : undefined}
              onChange={(e) => {
                const picked = availableChannels.find((ch) => String(ch.channel_id) === e.target.value);
                setWelcomeChannelId(e.target.value);
                setWelcomeChannelTyped(picked ? `# ${picked.channel_name}` : "");
                setWelcomeSuccess(""); setWelcomeError("");
              }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '8px' }}
            >
              <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.welcome.auto_channel')}</option>
              {availableChannels.map(ch => (
                <option key={ch.channel_id} value={ch.channel_id} style={{ background: 'var(--bg-color)' }}>
                  # {ch.channel_name}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={welcomeChannelTyped}
              disabled={isReadOnlyWelcome || !welcomeEnabled}
              aria-describedby={!isReadOnlyWelcome && !welcomeEnabled ? 'settings-welcome-disabled-reason' : undefined}
              placeholder="#channel-name"
              onChange={(e) => {
                const typed = e.target.value;
                setWelcomeChannelTyped(typed);
                const resolved = resolveWelcomeChannel(typed);
                setWelcomeChannelId(resolved.unresolved ? '' : resolved.id);
                setWelcomeSuccess(""); setWelcomeError("");
              }}
              aria-label={t('settings.welcome.channel')}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '8px', boxSizing: 'border-box' }}
            />
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
              {t('settings.welcome.channel_hint')}
            </p>
            {welcomeChannelUnresolved && (
              <div style={{ fontSize: '0.85rem', color: 'var(--accent-red)', marginBottom: '12px' }} role="alert">
                {t('settings.welcome.channel_unresolved', { value: welcomeChannelTyped.trim() })}
              </div>
            )}

            <label htmlFor="settings-welcome-message" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.welcome.message')}
            </label>
            <textarea
              id="settings-welcome-message"
              value={welcomeMessage}
              disabled={isReadOnlyWelcome || !welcomeEnabled}
              aria-describedby={!isReadOnlyWelcome && !welcomeEnabled ? 'settings-welcome-disabled-reason' : undefined}
              maxLength={1000}
              rows={4}
              placeholder={t('settings.welcome.message_placeholder')}
              onChange={(e) => { setWelcomeMessage(e.target.value); setWelcomeSuccess(""); setWelcomeError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '8px', resize: 'vertical', fontFamily: 'inherit' }}
            />
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
              {t('settings.welcome.message_hint')}
            </p>

            {isReadOnlyWelcome && (
              <div id="settings-save-reason-welcome" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {permissionLoading ? t('settings.page.permission_checking') : t('settings.welcome.read_only')}
              </div>
            )}
            {!isReadOnlyWelcome && !welcomeDirty && (
              <div id="settings-save-reason-welcome" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.welcome.save_hint')}
              </div>
            )}
            {welcomeSuccess && (
              <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {welcomeSuccess}
              </div>
            )}
            {welcomeError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {welcomeError}
              </div>
            )}
            <button
              className="settings-sticky-save"
              onClick={handleWelcomeSave}
              disabled={!canSaveWelcome}
              title={saveReason(canSaveWelcome, welcomeSaving)}
              aria-describedby={saveReason(canSaveWelcome, welcomeSaving) ? 'settings-save-reason-welcome' : undefined}
              style={{
                padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                border: 'none', borderRadius: '8px', cursor: canSaveWelcome ? 'pointer' : 'not-allowed', opacity: canSaveWelcome ? 1 : 0.6,
              }}
            >
              {welcomeSaving ? t('common.loading') : t('settings.welcome.save')}
            </button>

            {/* ── Welcome/goodbye card background (same welcome section) ── */}
            <div style={{ marginTop: '24px', paddingTop: '16px', borderTop: '1px solid var(--panel-border)' }}>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
                {t('settings.welcome.card.title')}
              </h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '16px' }}>
                {t('settings.welcome.card.desc')}
              </p>

              {welcomeCardHasBackground && welcomeCardPreviewUrl?.guildId === String(activeGuildId) && welcomeCardPreviewUrl?.url ? (
                <img
                  src={welcomeCardPreviewUrl.url}
                  alt={t('settings.welcome.card.preview_alt')}
                  style={{ width: '100%', maxWidth: '520px', borderRadius: '10px', border: '1px solid var(--panel-border)', display: 'block', marginBottom: '12px' }}
                />
              ) : (
                <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '12px' }}>
                  {t('settings.welcome.card.no_background')}
                </p>
              )}

              <input
                ref={welcomeCardFileRef}
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={handleWelcomeCardUpload}
                disabled={isReadOnlyWelcome || welcomeCardUploading || welcomeCardBusy}
                style={{ display: 'none' }}
                aria-label={t('settings.welcome.card.upload')}
              />
              <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', marginBottom: '8px' }}>
                <button
                  type="button"
                  onClick={() => welcomeCardFileRef.current?.click()}
                  disabled={isReadOnlyWelcome || welcomeCardUploading || welcomeCardBusy}
                  style={{
                    padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                    border: 'none', borderRadius: '8px', cursor: (isReadOnlyWelcome || welcomeCardUploading) ? 'not-allowed' : 'pointer', opacity: (isReadOnlyWelcome || welcomeCardUploading) ? 0.6 : 1,
                  }}
                >
                  {welcomeCardUploading ? t('common.loading') : t('settings.welcome.card.upload')}
                </button>
                {welcomeCardHasBackground && (
                  <button
                    type="button"
                    onClick={handleWelcomeCardDelete}
                    disabled={isReadOnlyWelcome || welcomeCardUploading || welcomeCardBusy}
                    style={{
                      padding: '10px 20px', background: 'rgba(239, 68, 68, 0.1)', color: 'var(--accent-red)', fontWeight: 600,
                      border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px', cursor: (isReadOnlyWelcome || welcomeCardBusy) ? 'not-allowed' : 'pointer', opacity: (isReadOnlyWelcome || welcomeCardBusy) ? 0.6 : 1,
                    }}
                  >
                    {welcomeCardBusy ? t('common.loading') : t('settings.welcome.card.remove')}
                  </button>
                )}
              </div>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
                {t('settings.welcome.card.upload_hint')}
              </p>

              <label style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px', color: 'var(--text-primary)', fontSize: '0.95rem', fontWeight: 600, cursor: (isReadOnlyWelcome || !welcomeCardHasBackground) ? 'not-allowed' : 'pointer' }}>
                <input
                  type="checkbox"
                  checked={welcomeCardEnabled}
                  disabled={isReadOnlyWelcome || !welcomeCardHasBackground || welcomeCardUploading || welcomeCardBusy}
                  onChange={(e) => { setWelcomeCardEnabled(e.target.checked); setWelcomeCardSuccess(""); setWelcomeCardError(""); }}
                />
                {t('settings.welcome.card.welcome_enabled')}
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px', color: 'var(--text-primary)', fontSize: '0.95rem', fontWeight: 600, cursor: (isReadOnlyWelcome || !welcomeCardHasBackground) ? 'not-allowed' : 'pointer' }}>
                <input
                  type="checkbox"
                  checked={goodbyeCardEnabled}
                  disabled={isReadOnlyWelcome || !welcomeCardHasBackground || welcomeCardUploading || welcomeCardBusy}
                  onChange={(e) => { setGoodbyeCardEnabled(e.target.checked); setWelcomeCardSuccess(""); setWelcomeCardError(""); }}
                />
                {t('settings.welcome.card.goodbye_enabled')}
              </label>
              {!welcomeCardHasBackground && (
                <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
                  {t('settings.welcome.card.needs_background')}
                </p>
              )}

              <label htmlFor="settings-welcome-card-phrase" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                {t('settings.welcome.card.welcome_phrase')}
              </label>
              <input
                id="settings-welcome-card-phrase"
                type="text"
                value={welcomeCardPhrase}
                disabled={isReadOnlyWelcome || welcomeCardUploading || welcomeCardBusy}
                maxLength={1000}
                placeholder={t('settings.welcome.card.phrase_placeholder')}
                onChange={(e) => { setWelcomeCardPhrase(e.target.value); setWelcomeCardSuccess(""); setWelcomeCardError(""); }}
                style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '8px', boxSizing: 'border-box' }}
              />
              <label htmlFor="settings-goodbye-card-phrase" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                {t('settings.welcome.card.goodbye_phrase')}
              </label>
              <input
                id="settings-goodbye-card-phrase"
                type="text"
                value={goodbyeCardPhrase}
                disabled={isReadOnlyWelcome || welcomeCardUploading || welcomeCardBusy}
                maxLength={1000}
                placeholder={t('settings.welcome.card.phrase_placeholder')}
                onChange={(e) => { setGoodbyeCardPhrase(e.target.value); setWelcomeCardSuccess(""); setWelcomeCardError(""); }}
                style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '8px', boxSizing: 'border-box' }}
              />
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
                {t('settings.welcome.card.phrase_hint')}
              </p>

              {isReadOnlyWelcome && (
                <div id="settings-save-reason-welcome-card" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                  {permissionLoading ? t('settings.page.permission_checking') : t('settings.welcome.read_only')}
                </div>
              )}
              {!isReadOnlyWelcome && !welcomeCardDirty && (
                <div id="settings-save-reason-welcome-card" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                  {t('settings.welcome.card.save_hint')}
                </div>
              )}
              {welcomeCardSuccess && (
                <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                  {welcomeCardSuccess}
                </div>
              )}
              {welcomeCardError && (
                <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
                  {welcomeCardError}
                </div>
              )}
              <button
                className="settings-sticky-save"
                onClick={handleWelcomeCardSave}
                disabled={!canSaveWelcomeCard}
                title={saveReason(canSaveWelcomeCard, welcomeCardSaving)}
                aria-describedby={saveReason(canSaveWelcomeCard, welcomeCardSaving) ? 'settings-save-reason-welcome-card' : undefined}
                style={{
                  padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                  border: 'none', borderRadius: '8px', cursor: canSaveWelcomeCard ? 'pointer' : 'not-allowed', opacity: canSaveWelcomeCard ? 1 : 0.6,
                }}
              >
                {welcomeCardSaving ? t('common.loading') : t('settings.welcome.card.save')}
              </button>

              {!isReadOnlyWelcome && (
                <div style={{ marginTop: '24px', paddingTop: '16px', borderTop: '1px solid var(--panel-border)' }}>
                  <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
                    {t('settings.welcome.card.token_title')}
                  </h3>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '12px' }}>
                    {t('settings.welcome.card.token_hint')}
                  </p>
                  <button
                    type="button"
                    onClick={handleWelcomeCardToken}
                    disabled={welcomeCardTokenMinting}
                    style={{
                      padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                      border: 'none', borderRadius: '8px', cursor: welcomeCardTokenMinting ? 'not-allowed' : 'pointer', opacity: welcomeCardTokenMinting ? 0.6 : 1,
                    }}
                  >
                    {welcomeCardTokenMinting ? t('common.loading') : t('settings.welcome.card.token_button')}
                  </button>
                  {welcomeCardToken?.token && (
                    <div style={{ marginTop: '12px' }}>
                      <code style={{ display: 'block', padding: '10px 14px', borderRadius: '8px', background: 'rgba(17, 21, 8, 0.05)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', wordBreak: 'break-all' }}>
                        {welcomeCardToken.token}
                      </code>
                      <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '8px' }}>
                        {t('settings.welcome.card.token_how')}
                        {welcomeCardTokenExpiresLabel && ` ${t('settings.welcome.card.token_expires', { when: welcomeCardTokenExpiresLabel })}`}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {/* ── Join verification (independent of category, always visible) ── */}
      <div id="settings-section-join-verify" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.join_verify.title')}
        </h2>
        <p className="settings-section-subtitle" style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
          {t('settings.join_verify.desc')}
        </p>

        {!joinVerifyLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : t('settings.join_verify.not_loaded')}
          </div>
        ) : (
          <>
            <label style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px', color: 'var(--text-primary)', fontSize: '0.95rem', fontWeight: 600, cursor: isReadOnlyJoinVerify ? 'not-allowed' : 'pointer' }}>
              <input
                type="checkbox"
                id="settings-join-verify-gate-enabled"
                checked={joinVerifyGateEnabled}
                disabled={isReadOnlyJoinVerify}
                onChange={(e) => { setJoinVerifyGateEnabled(e.target.checked); setJoinVerifySuccess(""); setJoinVerifyError(""); }}
              />
              {t('settings.join_verify.gate_enabled')}
            </label>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
              {t('settings.join_verify.gate_enabled_hint')}
            </p>

            <label htmlFor="settings-join-verify-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.join_verify.channel')}
            </label>
            <select
              id="settings-join-verify-channel"
              value={joinVerifyChannelId}
              disabled={isReadOnlyJoinVerify}
              onChange={(e) => { setJoinVerifyChannelId(e.target.value); setJoinVerifySuccess(""); setJoinVerifyError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '16px' }}
            >
              <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.channel_none')}</option>
              {joinVerifyChannelId && !joinVerifyChannelOptions.some(ch => String(ch.channel_id) === String(joinVerifyChannelId)) && (
                <option value={joinVerifyChannelId} style={{ background: 'var(--bg-color)' }}>
                  # {(availableChannels.find(ch => String(ch.channel_id) === String(joinVerifyChannelId)) || {}).channel_name || joinVerifyChannelId}
                </option>
              )}
              {joinVerifyChannelOptions.map(ch => (
                <option key={ch.channel_id} value={ch.channel_id} style={{ background: 'var(--bg-color)' }}>
                  # {ch.channel_name}
                </option>
              ))}
            </select>

            <label htmlFor="settings-join-verify-role" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.join_verify.role')}
            </label>
            <select
              id="settings-join-verify-role"
              value={joinVerifyRoleId}
              disabled={isReadOnlyJoinVerify}
              onChange={(e) => { setJoinVerifyRoleId(e.target.value); setJoinVerifySuccess(""); setJoinVerifyError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '16px' }}
            >
              <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.role_none')}</option>
              {discordRoles.map(role => (
                <option key={role.id} value={role.id} style={{ background: 'var(--bg-color)' }}>
                  {role.name}
                </option>
              ))}
            </select>

            <label htmlFor="settings-join-verify-hold" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.join_verify.hold')}
            </label>
            <select
              id="settings-join-verify-hold"
              value={joinVerifyHoldSeconds}
              disabled={isReadOnlyJoinVerify}
              onChange={(e) => { setJoinVerifyHoldSeconds(e.target.value); setJoinVerifySuccess(""); setJoinVerifyError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '16px' }}
            >
              <option value="3600" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.hold_3600')}</option>
              <option value="21600" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.hold_21600')}</option>
              <option value="86400" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.hold_86400')}</option>
              <option value="259200" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.hold_259200')}</option>
              <option value="0" style={{ background: 'var(--bg-color)' }}>{t('settings.join_verify.hold_never')}</option>
            </select>
            {joinVerifyHoldHintKey && (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '8px' }}>
                {t(joinVerifyHoldHintKey)}
              </p>
            )}
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
              {t('settings.join_verify.hint')}
            </p>

            {isReadOnlyJoinVerify && (
              <div id="settings-save-reason-join-verify" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {permissionLoading ? t('settings.page.permission_checking') : t('settings.join_verify.read_only')}
              </div>
            )}
            {!isReadOnlyJoinVerify && !joinVerifyDirty && (
              <div id="settings-save-reason-join-verify" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.join_verify.save_hint')}
              </div>
            )}
            {joinVerifySuccess && (
              <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {joinVerifySuccess}
              </div>
            )}
            {joinVerifyError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {joinVerifyError}
              </div>
            )}
            <button
              className="settings-sticky-save"
              onClick={handleJoinVerifySave}
              disabled={!canSaveJoinVerify}
              title={saveReason(canSaveJoinVerify, joinVerifySaving)}
              aria-describedby={saveReason(canSaveJoinVerify, joinVerifySaving) ? 'settings-save-reason-join-verify' : undefined}
              style={{
                padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                border: 'none', borderRadius: '8px', cursor: canSaveJoinVerify ? 'pointer' : 'not-allowed', opacity: canSaveJoinVerify ? 1 : 0.6,
              }}
            >
              {joinVerifySaving ? t('common.loading') : t('settings.join_verify.save')}
            </button>
          </>
        )}
      </div>

      {/* ── Join auto-role (independent of category, always visible) ── */}
      <div id="settings-section-auto-role" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.auto_role.title')}
        </h2>
        <p className="settings-section-subtitle" style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
          {t('settings.auto_role.desc')}
        </p>

        {!autoRoleLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : t('settings.auto_role.not_loaded')}
          </div>
        ) : (
          <>
            <label htmlFor="settings-auto-role-role" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.auto_role.role')}
            </label>
            <select
              id="settings-auto-role-role"
              value={autoRoleId}
              disabled={isReadOnlyAutoRole}
              onChange={(e) => { setAutoRoleId(e.target.value); setAutoRoleSuccess(""); setAutoRoleError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '16px' }}
            >
              <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.auto_role.role_none')}</option>
              {autoRoleId && !discordRoles.some(role => String(role.id) === autoRoleId) && (
                <option key={autoRoleId} value={autoRoleId} style={{ background: 'var(--bg-color)' }}>
                  {autoRoleId}
                </option>
              )}
              {discordRoles.map(role => (
                <option key={role.id} value={role.id} style={{ background: 'var(--bg-color)' }}>
                  {role.name}
                </option>
              ))}
            </select>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
              {t('settings.auto_role.hint')}
            </p>

            {isReadOnlyAutoRole && (
              <div id="settings-save-reason-auto-role" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {permissionLoading ? t('settings.page.permission_checking') : t('settings.auto_role.read_only')}
              </div>
            )}
            {!isReadOnlyAutoRole && !autoRoleDirty && (
              <div id="settings-save-reason-auto-role" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.auto_role.save_hint')}
              </div>
            )}
            {autoRoleSuccess && (
              <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {autoRoleSuccess}
              </div>
            )}
            {autoRoleError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {autoRoleError}
              </div>
            )}
            <button
              className="settings-sticky-save"
              onClick={handleAutoRoleSave}
              disabled={!canSaveAutoRole}
              title={saveReason(canSaveAutoRole, autoRoleSaving)}
              aria-describedby={saveReason(canSaveAutoRole, autoRoleSaving) ? 'settings-save-reason-auto-role' : undefined}
              style={{
                padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                border: 'none', borderRadius: '8px', cursor: canSaveAutoRole ? 'pointer' : 'not-allowed', opacity: canSaveAutoRole ? 1 : 0.6,
              }}
            >
              {autoRoleSaving ? t('common.loading') : t('settings.auto_role.save')}
            </button>
          </>
        )}
      </div>

      {/* ── AutoMod (independent of category, always visible) ── */}
      <div id="settings-section-automod" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Shield size={20} color="var(--color-cyan)" /> {t('settings.automod.title')}
        </h2>
        <p className="settings-section-subtitle" style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '4px' }}>
          {t('settings.automod.desc')}
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
          {t('settings.automod.hint')} {t('settings.automod.discord_only_note')}
        </p>

        {!autoModLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : t('settings.automod.not_loaded')}
          </div>
        ) : (
          <>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginBottom: '20px' }}>
              {AUTOMOD_RULES.map((key) => {
                const ruleDraft = autoModRules[key] || { enabled: false, threshold: "", window: "", timeout_minutes: "0" };
                const punDraft = autoModPunishments[key] || { action: "delete", timeout_minutes: "0" };
                const bounds = AUTOMOD_DEPTH_RULES[key];
                const inputStyle = { width: '100%', boxSizing: 'border-box', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', padding: '10px 14px', borderRadius: '10px' };
                const labelStyle = { display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', fontWeight: 600, marginBottom: '6px' };
                return (
                  <div key={key} style={{ display: 'flex', flexDirection: 'column', gap: '10px', padding: '14px 16px', border: '1px solid var(--panel-border)', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
                      <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{t(`settings.automod.rule_${key}`)}</span>
                      <MotionToggle disabled={!canWrite} disabledReason={t('settings.page.save_reason_read_only')}
                        isOn={!!ruleDraft.enabled}
                        label={t(`settings.automod.rule_${key}`)}
                        toggle={() => { if (!isReadOnlyAutoMod) handleAutoModRuleChange(key, 'enabled', !ruleDraft.enabled); }}
                      />
                    </div>
                    {bounds && (
                      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                        <div style={{ flex: '1 1 140px' }}>
                          <label htmlFor={`settings-automod-${key}-threshold`} style={labelStyle}>{t('settings.automod.threshold')}</label>
                          <input id={`settings-automod-${key}-threshold`} type="number" min={bounds.threshold[0]} max={bounds.threshold[1]} step="1"
                            value={ruleDraft.threshold} disabled={isReadOnlyAutoMod}
                            onChange={(e) => handleAutoModRuleChange(key, 'threshold', e.target.value)} style={inputStyle} />
                        </div>
                        <div style={{ flex: '1 1 140px' }}>
                          <label htmlFor={`settings-automod-${key}-window`} style={labelStyle}>{t('settings.automod.window_seconds')}</label>
                          <input id={`settings-automod-${key}-window`} type="number" min={bounds.window[0]} max={bounds.window[1]} step="1"
                            value={ruleDraft.window} disabled={isReadOnlyAutoMod}
                            onChange={(e) => handleAutoModRuleChange(key, 'window', e.target.value)} style={inputStyle} />
                        </div>
                        <div style={{ flex: '1 1 140px' }}>
                          <label htmlFor={`settings-automod-${key}-timeout`} style={labelStyle}>{t('settings.automod.timeout_minutes')}</label>
                          <input id={`settings-automod-${key}-timeout`} type="number" min="0" max="1440" step="1"
                            value={ruleDraft.timeout_minutes} disabled={isReadOnlyAutoMod}
                            onChange={(e) => handleAutoModRuleChange(key, 'timeout_minutes', e.target.value)} style={inputStyle} />
                          {autoModPunishmentStored[key] && (
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '6px', marginBottom: 0 }}>
                              {t('settings.automod.rule_timeout_legacy_hint')}
                            </p>
                          )}
                        </div>
                      </div>
                    )}
                    <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                      <div style={{ flex: '1 1 180px' }}>
                        <label htmlFor={`settings-automod-${key}-punishment`} style={labelStyle}>{t('settings.automod.punishment')}</label>
                        <select id={`settings-automod-${key}-punishment`} value={punDraft.action} disabled={isReadOnlyAutoMod}
                          onChange={(e) => handleAutoModPunishmentChange(key, 'action', e.target.value)} style={inputStyle}>
                          {AUTOMOD_ACTIONS.map(action => (
                            <option key={action} value={action} style={{ background: 'var(--bg-color)' }}>{t(`settings.automod.action_${action}`)}</option>
                          ))}
                        </select>
                      </div>
                      {punDraft.action === 'timeout' && (
                        <div style={{ flex: '1 1 140px' }}>
                          <label htmlFor={`settings-automod-${key}-punishment-timeout`} style={labelStyle}>{t('settings.automod.timeout_minutes')}</label>
                          <input id={`settings-automod-${key}-punishment-timeout`} type="number" min="0" max="1440" step="1"
                            value={punDraft.timeout_minutes} disabled={isReadOnlyAutoMod}
                            onChange={(e) => handleAutoModPunishmentChange(key, 'timeout_minutes', e.target.value)} style={inputStyle} />
                          {String(punDraft.timeout_minutes).trim() !== '' && Number(punDraft.timeout_minutes) === 0 && (
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '6px', marginBottom: 0 }}>
                              {t('settings.automod.timeout_zero_hint')}
                            </p>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            <label htmlFor="settings-automod-whitelist" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.automod.whitelist')}
            </label>
            <textarea id="settings-automod-whitelist" rows={3} placeholder={t('settings.automod.whitelist_placeholder')}
              value={autoModWhitelistText} disabled={isReadOnlyAutoMod}
              onChange={(e) => { setAutoModWhitelistText(e.target.value); setAutoModSuccess(""); setAutoModError(""); }}
              style={{ width: '100%', boxSizing: 'border-box', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', padding: '10px 14px', borderRadius: '10px', marginBottom: '6px' }} />
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>
              {t('settings.automod.whitelist_hint')}
            </p>

            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '16px' }}>
              <div style={{ flex: '1 1 240px' }}>
                <label htmlFor="settings-automod-log-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                  {t('settings.automod.log_channel')}
                </label>
                <select id="settings-automod-log-channel" value={autoModLogChannelId} disabled={isReadOnlyAutoMod}
                  onChange={(e) => { setAutoModLogChannelId(e.target.value); setAutoModSuccess(""); setAutoModError(""); }}
                  style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem' }}>
                  <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.automod.log_channel_none')}</option>
                  {autoModLogChannelId && !availableChannels.some(ch => String(ch.channel_id) === autoModLogChannelId) && (
                    <option value={autoModLogChannelId} style={{ background: 'var(--bg-color)' }}>{autoModLogChannelId}</option>
                  )}
                  {availableChannels.map(ch => (
                    <option key={ch.channel_id} value={ch.channel_id} style={{ background: 'var(--bg-color)' }}>#{ch.channel_name}</option>
                  ))}
                </select>
              </div>
              <div style={{ flex: '1 1 240px' }}>
                <label htmlFor="settings-automod-ignored-role" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                  {t('settings.automod.ignored_role')}
                </label>
                <select id="settings-automod-ignored-role" value={autoModIgnoredRoleId} disabled={isReadOnlyAutoMod}
                  onChange={(e) => { setAutoModIgnoredRoleId(e.target.value); setAutoModSuccess(""); setAutoModError(""); }}
                  style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem' }}>
                  <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.automod.ignored_role_none')}</option>
                  {autoModIgnoredRoleId && !discordRoles.some(role => String(role.id) === autoModIgnoredRoleId) && (
                    <option value={autoModIgnoredRoleId} style={{ background: 'var(--bg-color)' }}>{autoModIgnoredRoleId}</option>
                  )}
                  {discordRoles.map(role => (
                    <option key={role.id} value={role.id} style={{ background: 'var(--bg-color)' }}>@{role.name}</option>
                  ))}
                </select>
              </div>
            </div>

            {isReadOnlyAutoMod && (
              <div id="settings-save-reason-automod" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {permissionLoading ? t('settings.page.permission_checking') : t('settings.automod.read_only')}
              </div>
            )}
            {!isReadOnlyAutoMod && !autoModDirty && (
              <div id="settings-save-reason-automod" style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                {t('settings.automod.save_hint')}
              </div>
            )}
            {autoModSuccess && (
              <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {autoModSuccess}
              </div>
            )}
            {autoModError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {autoModError}
              </div>
            )}
            <button
              className="settings-sticky-save"
              onClick={handleAutoModSave}
              disabled={!canSaveAutoMod}
              title={saveReason(canSaveAutoMod, autoModSaving)}
              aria-describedby={saveReason(canSaveAutoMod, autoModSaving) ? 'settings-save-reason-automod' : undefined}
              style={{
                padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                border: 'none', borderRadius: '8px', cursor: canSaveAutoMod ? 'pointer' : 'not-allowed', opacity: canSaveAutoMod ? 1 : 0.6,
              }}
            >
              {autoModSaving ? t('common.loading') : t('settings.automod.save')}
            </button>
          </>
        )}
      </div>
      {/* ── Active giveaways (list + web cancel; independent of category) ── */}
      {/* ── Active giveaways (independent of category) ── */}
      <div id="settings-section-giveaways" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.giveaways.title')}
        </h2>
        <SectionSubtitle subtitleKey="settings.giveaways.subtitle" />
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '16px' }}>
          {t('settings.giveaways.desc')}
        </p>
        {giveawayCancelSuccess && (
          <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
            {giveawayCancelSuccess}
          </div>
        )}
        {giveawayCancelError && (
          <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
            {giveawayCancelError}
          </div>
        )}
        {giveawayRerollSuccess && (
          <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
            {giveawayRerollSuccess}
          </div>
        )}
        {giveawayRerollError && (
          <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
            {giveawayRerollError}
          </div>
        )}

        {!giveawaysLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : (giveawayError || t('settings.giveaways.not_loaded'))}
          </div>
        ) : giveaways.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {t('settings.giveaways.empty')}
          </div>
        ) : (
          giveaways.map((gw) => {
            const chan = availableChannels.find(c => String(c.id) === String(gw.channel_id));
            const endsAt = gw.end_time ? new Date(gw.end_time * 1000).toLocaleString() : '—';
            return (
              <div key={gw.message_id} style={{ padding: '10px 14px', border: '1px solid var(--panel-border)', borderRadius: '10px', marginBottom: '10px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                <strong style={{ color: 'var(--text-primary)' }}>🎉 {gw.prize}</strong>
                {' • '}{t('settings.giveaways.channel')}: {chan ? chan.name : `#${gw.channel_id}`}
                {' • '}{t('settings.giveaways.ends_at')}: {endsAt}
                {' • '}{t('settings.giveaways.winners')}: {gw.winners_count}
                {!isReadOnlyGiveaways && (
                  <div style={{ marginTop: '10px' }}>
                    {giveawayCancelConfirmId === String(gw.message_id) ? (
                      <>
                        <div style={{ fontSize: '0.9rem', color: 'var(--text-primary)', marginBottom: '10px' }}>
                          {t('settings.giveaways.cancel_confirm')}
                        </div>
                        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
                          <button
                            type="button"
                            onClick={() => handleGiveawayCancel(gw)}
                            disabled={giveawayCancelBusyId === String(gw.message_id)}
                            style={{
                              padding: '8px 16px', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--accent-red)', fontWeight: 600,
                              border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px',
                              cursor: giveawayCancelBusyId === String(gw.message_id) ? 'not-allowed' : 'pointer',
                              opacity: giveawayCancelBusyId === String(gw.message_id) ? 0.6 : 1,
                            }}
                          >
                            {giveawayCancelBusyId === String(gw.message_id) ? t('common.loading') : t('settings.giveaways.cancel_button')}
                          </button>
                          <button
                            type="button"
                            onClick={() => setGiveawayCancelConfirmId("")}
                            disabled={giveawayCancelBusyId === String(gw.message_id)}
                            style={{
                              padding: '8px 16px', background: 'transparent', color: 'var(--text-secondary)', fontWeight: 600,
                              border: '1px solid var(--panel-border)', borderRadius: '8px',
                              cursor: giveawayCancelBusyId === String(gw.message_id) ? 'not-allowed' : 'pointer',
                              opacity: giveawayCancelBusyId === String(gw.message_id) ? 0.6 : 1,
                            }}
                          >
                            {t('common.cancel')}
                          </button>
                        </div>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => { setGiveawayCancelConfirmId(String(gw.message_id)); setGiveawayCancelSuccess(""); setGiveawayCancelError(""); }}
                        disabled={giveawayCancelBusyId === String(gw.message_id)}
                        style={{
                          padding: '8px 16px', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--accent-red)', fontWeight: 600,
                          border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px',
                          cursor: giveawayCancelBusyId === String(gw.message_id) ? 'not-allowed' : 'pointer',
                          opacity: giveawayCancelBusyId === String(gw.message_id) ? 0.6 : 1,
                        }}
                      >
                        {t('settings.giveaways.cancel_button')}
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
        {!isReadOnlyGiveawayStart && (
          <form onSubmit={handleGiveawayStart} style={{ marginTop: '16px', marginBottom: '12px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '12px' }}>
              🎉 {t('settings.giveaways.start_title')}
            </h3>
            <label htmlFor="settings-giveaway-start-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.giveaways.channel')}
            </label>
            <select
              id="settings-giveaway-start-channel"
              disabled={giveawayStartGateOff || giveawayStartPending}
              value={giveawayStartChannelId}
              onChange={(e) => { setGiveawayStartChannelId(e.target.value); setGiveawayStartSuccess(""); setGiveawayStartError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px' }}
            >
              <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.giveaways.start_pick_channel')}</option>
              {queueTextChannelOptions.map(ch => (
                <option key={ch.channel_id || ch.id} value={ch.channel_id || ch.id} style={{ background: 'var(--bg-color)' }}>
                  # {ch.channel_name || ch.name}
                </option>
              ))}
            </select>
            <label htmlFor="settings-giveaway-start-prize" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.giveaways.start_prize')}
            </label>
            <input
              id="settings-giveaway-start-prize"
              disabled={giveawayStartGateOff || giveawayStartPending}
              type="text"
              value={giveawayStartPrize}
              maxLength={100}
              onChange={(e) => { setGiveawayStartPrize(e.target.value); setGiveawayStartSuccess(""); setGiveawayStartError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px', boxSizing: 'border-box' }}
            />
            <label htmlFor="settings-giveaway-start-winners" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.giveaways.winners')}
            </label>
            <input
              id="settings-giveaway-start-winners"
              disabled={giveawayStartGateOff || giveawayStartPending}
              type="number"
              min="1"
              max="20"
              value={giveawayStartWinners}
              onChange={(e) => { setGiveawayStartWinners(e.target.value); setGiveawayStartSuccess(""); setGiveawayStartError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px', boxSizing: 'border-box' }}
            />
            <label htmlFor="settings-giveaway-start-duration" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.giveaways.start_duration_minutes')}
            </label>
            <input
              id="settings-giveaway-start-duration"
              disabled={giveawayStartGateOff || giveawayStartPending}
              type="number"
              min="1"
              max="10080"
              value={giveawayStartDurationMinutes}
              onChange={(e) => { setGiveawayStartDurationMinutes(e.target.value); setGiveawayStartSuccess(""); setGiveawayStartError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px', boxSizing: 'border-box' }}
            />
            {giveawayStartSuccess && (
              <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {giveawayStartSuccess}
              </div>
            )}
            {giveawayStartError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
                {giveawayStartError}
              </div>
            )}
            {giveawayStartGateOff && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
                {t('settings.giveaways.start_disabled')}
              </div>
            )}
            <button
              type="submit"
              disabled={giveawayStartSaving || giveawayStartPending || giveawayStartGateOff}
              style={{ padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600, border: 'none', borderRadius: '8px', cursor: giveawayStartSaving || giveawayStartPending || giveawayStartGateOff ? 'not-allowed' : 'pointer', opacity: giveawayStartSaving || giveawayStartPending || giveawayStartGateOff ? 0.6 : 1 }}
            >
              {giveawayStartSaving ? t('common.loading') : t('settings.giveaways.start_button')}
            </button>
          </form>
        )}
        {giveawaysLoaded && (
          <details style={{ marginTop: '4px', marginBottom: '12px' }}>
            <summary style={{ cursor: 'pointer', color: 'var(--text-primary)', fontWeight: 600, fontSize: '0.95rem' }}>
              {t('settings.giveaways.history_title')}
            </summary>
            {giveawayHistory.length === 0 ? (
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginTop: '10px' }}>
                {t('settings.giveaways.history_empty')}
              </div>
            ) : (
              giveawayHistory.slice(0, 20).map((gw) => {
                const chan = availableChannels.find(c => String(c.id) === String(gw.channel_id));
                const endedAt = gw.ended_at ? new Date(gw.ended_at * 1000).toLocaleString() : '—';
                const winnerIds = Array.isArray(gw.winner_ids) ? gw.winner_ids : (Array.isArray(gw.winners) ? gw.winners : []);
                return (
                  <div key={gw.message_id} style={{ padding: '10px 14px', border: '1px solid var(--panel-border)', borderRadius: '10px', marginTop: '10px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                    <strong style={{ color: 'var(--text-primary)' }}>🎉 {gw.prize}</strong>
                    {' • '}{t('settings.giveaways.channel')}: {chan ? chan.name : `#${gw.channel_id}`}
                    {' • '}{t('settings.giveaways.history_ended_at')}: {endedAt}
                    {' • '}{t('settings.giveaways.history_winners')}: {winnerIds.length > 0 ? winnerIds.join(', ') : t('settings.giveaways.history_no_winners')}
                    {!isReadOnlyGiveaways && (
                      <div style={{ marginTop: '10px' }}>
                        {giveawayRerollConfirmId === String(gw.message_id) ? (
                          <>
                            <div style={{ fontSize: '0.9rem', color: 'var(--text-primary)', marginBottom: '10px' }}>
                              {t('settings.giveaways.reroll_confirm')}
                            </div>
                            <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
                              <button
                                type="button"
                                onClick={() => handleGiveawayReroll(gw)}
                                disabled={giveawayRerollBusyId === String(gw.message_id)}
                                style={{
                                  padding: '8px 16px', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--accent-red)', fontWeight: 600,
                                  border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px',
                                  cursor: giveawayRerollBusyId === String(gw.message_id) ? 'not-allowed' : 'pointer',
                                  opacity: giveawayRerollBusyId === String(gw.message_id) ? 0.6 : 1,
                                }}
                              >
                                {giveawayRerollBusyId === String(gw.message_id) ? t('common.loading') : t('settings.giveaways.reroll_button')}
                              </button>
                              <button
                                type="button"
                                onClick={() => setGiveawayRerollConfirmId("")}
                                disabled={giveawayRerollBusyId === String(gw.message_id)}
                                style={{
                                  padding: '8px 16px', background: 'transparent', color: 'var(--text-secondary)', fontWeight: 600,
                                  border: '1px solid var(--panel-border)', borderRadius: '8px',
                                  cursor: giveawayRerollBusyId === String(gw.message_id) ? 'not-allowed' : 'pointer',
                                  opacity: giveawayRerollBusyId === String(gw.message_id) ? 0.6 : 1,
                                }}
                              >
                                {t('common.cancel')}
                              </button>
                            </div>
                          </>
                        ) : (
                          <button
                            type="button"
                            onClick={() => { setGiveawayRerollConfirmId(String(gw.message_id)); setGiveawayRerollSuccess(""); setGiveawayRerollError(""); }}
                            disabled={giveawayRerollBusyId === String(gw.message_id)}
                            style={{
                              padding: '8px 16px', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--accent-red)', fontWeight: 600,
                              border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px',
                              cursor: giveawayRerollBusyId === String(gw.message_id) ? 'not-allowed' : 'pointer',
                              opacity: giveawayRerollBusyId === String(gw.message_id) ? 0.6 : 1,
                            }}
                          >
                            {t('settings.giveaways.reroll_button')}
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </details>
        )}
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '8px' }}>
          {t('settings.giveaways.hint')}
        </p>
      </div>

      {/* ── Role menus (list + web publish; independent of category) ── */}
      <div id="settings-section-role-menus" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.role_menus.title')}
        </h2>
        <SectionSubtitle subtitleKey="settings.role_menus.subtitle" />
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '16px' }}>
          {t('settings.role_menus.desc')}
        </p>

        {!roleMenusLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : (roleMenuError || t('settings.role_menus.not_loaded'))}
          </div>
        ) : roleMenus.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {t('settings.role_menus.empty')}
          </div>
        ) : (
          roleMenus.map((menu) => {
            const chan = availableChannels.find(c => String(c.id) === String(menu.channel_id));
            const roleNames = (Array.isArray(menu.role_ids) ? menu.role_ids : []).map((rid) => {
              const role = discordRoles.find(r => String(r.id) === String(rid));
              return role ? `@${role.name}` : String(rid);
            });
            return (
              <div key={menu.menu_id} style={{ padding: '10px 14px', border: '1px solid var(--panel-border)', borderRadius: '10px', marginBottom: '10px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                <strong style={{ color: 'var(--text-primary)' }}>🎛️ {menu.name || menu.menu_id}</strong>
                {' • '}{t('settings.role_menus.mode')}: {menu.menu_mode || menu.mode}
                {' • '}{t('settings.role_menus.channel')}: {menu.channel_id ? (chan ? chan.name : `#${menu.channel_id}`) : '—'}
                {' • '}{t('settings.role_menus.message')}: {menu.message_id || '—'}
                {' • '}{t('settings.role_menus.roles')}: {roleNames.length > 0 ? roleNames.join(', ') : '—'}
                {!isReadOnlyRoleMenuPublish && (
                  <button
                    type="button"
                    onClick={() => handleRoleMenuEditOpen(menu)}
                    style={{ marginLeft: '10px', padding: '4px 12px', background: 'transparent', color: 'var(--text-primary)', fontWeight: 600, border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer', fontSize: '0.85rem' }}
                  >
                    {t('settings.role_menus.edit_button')}
                  </button>
                )}
                {!isReadOnlyRoleMenuPublish && roleMenuEditMenuId === String(menu.menu_id) && (
                  <form onSubmit={handleRoleMenuEdit} style={{ marginTop: '12px' }}>
                    <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '12px' }}>
                      ✏️ {t('settings.role_menus.edit_title')}
                    </h3>
                    <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '12px' }}>
                      {t('settings.role_menus.edit_channel_readonly', { channel: chan ? `#${chan.name || chan.channel_name || chan.id}` : (menu.channel_id ? `#${menu.channel_id}` : '—') })}
                    </div>
                    <label htmlFor="settings-role-menu-edit-mode" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                      {t('settings.role_menus.mode')}
                    </label>
                    <select
                      id="settings-role-menu-edit-mode"
                      disabled={roleMenuPublishGateOff || roleMenuEditPending}
                      value={roleMenuEditMode}
                      onChange={(e) => { setRoleMenuEditMode(e.target.value); setRoleMenuEditSuccess(""); setRoleMenuEditError(""); }}
                      style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px' }}
                    >
                      <option value="select" style={{ background: 'var(--bg-color)' }}>{t('settings.role_menus.publish_mode_select')}</option>
                      <option value="buttons" style={{ background: 'var(--bg-color)' }}>{t('settings.role_menus.publish_mode_buttons')}</option>
                    </select>
                    <span style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                      {t('settings.role_menus.roles')}
                    </span>
                    {discordRoles.length === 0 ? (
                      <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '12px' }}>
                        {t('settings.role_menus.publish_no_roles')}
                      </div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '12px' }}>
                        {discordRoles.map(role => {
                          const roleId = String(role.id);
                          const selected = roleMenuEditRoleIds.includes(roleId);
                          const cap = roleMenuEditMode === 'buttons' ? 5 : 25;
                          const ineligibleKey = roleMenuRoleIneligibleKey(role);
                          return (
                            <label key={roleId} style={{ display: 'flex', alignItems: 'center', gap: '8px', color: ineligibleKey ? 'var(--text-muted)' : 'var(--text-secondary)', fontSize: '0.9rem', cursor: ineligibleKey ? 'not-allowed' : 'pointer' }}>
                              <input
                                type="checkbox"
                                checked={selected}
                                disabled={!!ineligibleKey || roleMenuPublishGateOff || roleMenuEditPending || (!selected && roleMenuEditRoleIds.length >= cap)}
                                onChange={(e) => handleRoleMenuEditRoleToggle(roleId, e.target.checked)}
                              />
                              @{role.name}{ineligibleKey ? ` (${t(ineligibleKey)})` : ''}
                            </label>
                          );
                        })}
                      </div>
                    )}
                    <button
                      type="submit"
                      disabled={roleMenuEditSaving || roleMenuEditPending || roleMenuPublishGateOff}
                      style={{ padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600, border: 'none', borderRadius: '8px', cursor: roleMenuEditSaving || roleMenuEditPending || roleMenuPublishGateOff ? 'not-allowed' : 'pointer', opacity: roleMenuEditSaving || roleMenuEditPending || roleMenuPublishGateOff ? 0.6 : 1 }}
                    >
                      {roleMenuEditSaving ? t('common.loading') : t('settings.role_menus.edit_button')}
                    </button>
                    <button
                      type="button"
                      disabled={roleMenuEditSaving || roleMenuEditPending}
                      onClick={() => { setRoleMenuEditMenuId(""); setRoleMenuEditRoleIds([]); setRoleMenuEditSuccess(""); setRoleMenuEditError(""); }}
                      style={{ marginLeft: '8px', padding: '10px 20px', background: 'transparent', color: 'var(--text-primary)', fontWeight: 600, border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer' }}
                    >
                      {t('common.cancel')}
                    </button>
                  </form>
                )}
              </div>
            );
          })
        )}
        {roleMenuEditSuccess && (
          <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
            {roleMenuEditSuccess}
          </div>
        )}
        {roleMenuEditError && (
          <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
            {roleMenuEditError}
          </div>
        )}
        {!isReadOnlyRoleMenuPublish && roleMenusLoaded && !loading && (
          <form onSubmit={handleRoleMenuPublish} style={{ marginTop: '16px', marginBottom: '12px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '12px' }}>
              🎛️ {t('settings.role_menus.publish_title')}
            </h3>
            <label htmlFor="settings-role-menu-publish-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.role_menus.channel')}
            </label>
            <select
              id="settings-role-menu-publish-channel"
              disabled={roleMenuPublishGateOff || roleMenuPublishPending}
              value={roleMenuPublishChannelId}
              onChange={(e) => { setRoleMenuPublishChannelId(e.target.value); setRoleMenuPublishSuccess(""); setRoleMenuPublishError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px' }}
            >
              <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.role_menus.publish_pick_channel')}</option>
              {queueTextChannelOptions.map(ch => (
                <option key={ch.channel_id || ch.id} value={ch.channel_id || ch.id} style={{ background: 'var(--bg-color)' }}>
                  # {ch.channel_name || ch.name}
                </option>
              ))}
            </select>
            <label htmlFor="settings-role-menu-publish-mode" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.role_menus.mode')}
            </label>
            <select
              id="settings-role-menu-publish-mode"
              disabled={roleMenuPublishGateOff || roleMenuPublishPending}
              value={roleMenuPublishMode}
              onChange={(e) => { setRoleMenuPublishMode(e.target.value); setRoleMenuPublishSuccess(""); setRoleMenuPublishError(""); }}
              style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '12px' }}
            >
              <option value="select" style={{ background: 'var(--bg-color)' }}>{t('settings.role_menus.publish_mode_select')}</option>
              <option value="buttons" style={{ background: 'var(--bg-color)' }}>{t('settings.role_menus.publish_mode_buttons')}</option>
            </select>
            <span style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
              {t('settings.role_menus.roles')}
            </span>
            {discordRoles.length === 0 ? (
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '12px' }}>
                {t('settings.role_menus.publish_no_roles')}
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '12px' }}>
                {discordRoles.map(role => {
                  const roleId = String(role.id);
                  const selected = roleMenuPublishRoleIds.includes(roleId);
                  const cap = roleMenuPublishMode === 'buttons' ? 5 : 25;
                  const ineligibleKey = roleMenuRoleIneligibleKey(role);
                  return (
                    <label key={roleId} style={{ display: 'flex', alignItems: 'center', gap: '8px', color: ineligibleKey ? 'var(--text-muted)' : 'var(--text-secondary)', fontSize: '0.9rem', cursor: ineligibleKey ? 'not-allowed' : 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={selected}
                        disabled={!!ineligibleKey || roleMenuPublishGateOff || roleMenuPublishPending || (!selected && roleMenuPublishRoleIds.length >= cap)}
                        onChange={(e) => handleRoleMenuPublishRoleToggle(roleId, e.target.checked)}
                      />
                      @{role.name}{ineligibleKey ? ` (${t(ineligibleKey)})` : ''}
                    </label>
                  );
                })}
              </div>
            )}
            {roleMenuPublishSuccess && (
              <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
                {roleMenuPublishSuccess}
              </div>
            )}
            {roleMenuPublishError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
                {roleMenuPublishError}
              </div>
            )}
            {roleMenuPublishGateOff && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }} role="alert">
                {t('settings.role_menus.publish_disabled')}
              </div>
            )}
            <button
              type="submit"
              disabled={roleMenuPublishSaving || roleMenuPublishPending || roleMenuPublishGateOff}
              style={{ padding: '10px 20px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600, border: 'none', borderRadius: '8px', cursor: roleMenuPublishSaving || roleMenuPublishPending || roleMenuPublishGateOff ? 'not-allowed' : 'pointer', opacity: roleMenuPublishSaving || roleMenuPublishPending || roleMenuPublishGateOff ? 0.6 : 1 }}
            >
              {roleMenuPublishSaving ? t('common.loading') : t('settings.role_menus.publish_button')}
            </button>
          </form>
        )}
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '8px' }}>
          {t('settings.role_menus.hint')}
        </p>
      </div>

      {/* ── Active polls (list + web end; independent of category) ── */}
      <div id="settings-section-polls" className="glass-panel" style={{ borderRadius: '16px', padding: '24px', marginBottom: '24px', scrollMarginTop: '16px' }}>
        <h2 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
          {t('settings.polls.title')}
        </h2>
        <SectionSubtitle subtitleKey="settings.polls.subtitle" />
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '16px' }}>
          {t('settings.polls.desc')}
        </p>
        {pollEndSuccess && (
          <div style={{ padding: '10px 14px', background: 'rgba(77, 124, 15, 0.1)', border: '1px solid rgba(77, 124, 15, 0.35)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
            {pollEndSuccess}
          </div>
        )}
        {pollEndError && (
          <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '12px' }}>
            {pollEndError}
          </div>
        )}

        {!pollsLoaded ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {loading ? t('common.loading') : (pollError || t('settings.polls.not_loaded'))}
          </div>
        ) : polls.length === 0 ? (
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {t('settings.polls.empty')}
          </div>
        ) : (
          polls.map((poll) => {
            const chan = availableChannels.find(c => String(c.id) === String(poll.channel_id));
            const endsAt = poll.end_time ? new Date(poll.end_time * 1000).toLocaleString() : '—';
            const options = Array.isArray(poll.options) ? poll.options : [];
            return (
              <div key={poll.message_id} style={{ padding: '10px 14px', border: '1px solid var(--panel-border)', borderRadius: '10px', marginBottom: '10px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                <strong style={{ color: 'var(--text-primary)' }}>📊 {poll.question}</strong>
                {' • '}{t('settings.polls.channel')}: {poll.channel_id ? (chan ? chan.name : `#${poll.channel_id}`) : '—'}
                {' • '}{t('settings.polls.ends_at')}: {endsAt}
                {' • '}{t('settings.polls.options')}: {options.length > 0 ? options.join(', ') : '—'}
                {' • '}{t('settings.polls.votes')}: {poll.total_votes ?? 0}
                {!isReadOnlyPolls && (
                  <div style={{ marginTop: '10px' }}>
                    {pollEndConfirmId === String(poll.message_id) ? (
                      <>
                        <div style={{ fontSize: '0.9rem', color: 'var(--text-primary)', marginBottom: '10px' }}>
                          {t('settings.polls.end_confirm')}
                        </div>
                        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
                          <button
                            type="button"
                            onClick={() => handlePollEnd(poll)}
                            disabled={pollEndBusyId === String(poll.message_id)}
                            style={{
                              padding: '8px 16px', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--accent-red)', fontWeight: 600,
                              border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px',
                              cursor: pollEndBusyId === String(poll.message_id) ? 'not-allowed' : 'pointer',
                              opacity: pollEndBusyId === String(poll.message_id) ? 0.6 : 1,
                            }}
                          >
                            {pollEndBusyId === String(poll.message_id) ? t('common.loading') : t('settings.polls.end_button')}
                          </button>
                          <button
                            type="button"
                            onClick={() => setPollEndConfirmId("")}
                            disabled={pollEndBusyId === String(poll.message_id)}
                            style={{
                              padding: '8px 16px', background: 'transparent', color: 'var(--text-secondary)', fontWeight: 600,
                              border: '1px solid var(--panel-border)', borderRadius: '8px',
                              cursor: pollEndBusyId === String(poll.message_id) ? 'not-allowed' : 'pointer',
                              opacity: pollEndBusyId === String(poll.message_id) ? 0.6 : 1,
                            }}
                          >
                            {t('common.cancel')}
                          </button>
                        </div>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => { setPollEndConfirmId(String(poll.message_id)); setPollEndSuccess(""); setPollEndError(""); }}
                        disabled={pollEndBusyId === String(poll.message_id)}
                        style={{
                          padding: '8px 16px', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--accent-red)', fontWeight: 600,
                          border: '1px solid rgba(239, 68, 68, 0.35)', borderRadius: '8px',
                          opacity: pollEndBusyId === String(poll.message_id) ? 0.6 : 1,
                        }}
                      >
                        {t('settings.polls.end_button')}
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '8px' }}>
          {t('settings.polls.hint')}
        </p>
      </div>

      <div id="settings-section-log-switches" className="settings-category-row" style={{ scrollMarginTop: '16px' }}>
        {/* Left menu (categories) */}
        <div className="glass-panel settings-category-nav" style={{ borderRadius: '16px', padding: '20px 12px', display: 'flex', flexDirection: 'column', gap: '8px', overflowY: 'auto' }}>
          <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '12px', paddingLeft: '12px', textTransform: 'uppercase', letterSpacing: '1px' }}>
            {t('settings.page.log_switches')}
          </div>
          <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', paddingLeft: '12px', textTransform: 'uppercase', letterSpacing: '1px' }}>
            {t('settings.page.sections_nav')}
          </div>
          <motion.button
            type="button"
            whileHover={{ scale: 1.02, x: 4 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => scrollToSettingsSection('settings-section-welcome')}
            style={{ padding: '12px 16px', borderRadius: '12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px', fontWeight: 600, fontSize: '0.95rem', fontFamily: 'inherit', textAlign: 'left', width: '100%', color: 'var(--text-secondary)', background: 'transparent', border: '1px solid transparent', transition: 'background 0.2s, color 0.2s' }}
          >
            <Sparkles size={18} /> {t('settings.welcome.title')}
          </motion.button>
          <motion.button
            type="button"
            whileHover={{ scale: 1.02, x: 4 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => scrollToSettingsSection('settings-section-language')}
            style={{ padding: '12px 16px', borderRadius: '12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px', fontWeight: 600, fontSize: '0.95rem', fontFamily: 'inherit', textAlign: 'left', width: '100%', color: 'var(--text-secondary)', background: 'transparent', border: '1px solid transparent', transition: 'background 0.2s, color 0.2s' }}
          >
            <Server size={18} /> {t('settings.language.title')}
          </motion.button>
          {CATEGORIES.map(cat => {
            const isActive = activeCategory === cat.id;
            return (
              <motion.button
                type="button"
                key={cat.id}
                aria-current={isActive ? 'page' : undefined}
                whileHover={{ scale: 1.02, x: 4 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setActiveCategory(cat.id)}
                style={{
                  padding: '12px 16px', borderRadius: '12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px',
                  fontWeight: 600, fontSize: '0.95rem', fontFamily: 'inherit', textAlign: 'left', width: '100%', color: isActive ? 'var(--color-cyan)' : 'var(--text-secondary)',
                  background: isActive ? 'rgba(16, 185, 129, 0.1)' : 'transparent',
                  border: `1px solid ${isActive ? 'var(--color-cyan-glow)' : 'transparent'}`,
                  transition: 'background 0.2s, color 0.2s'
                }}
              >
                {cat.icon} {t(cat.labelKey)}
              </motion.button>
            );
          })}
        </div>

        {/* Main content */}
        <div className="glass-panel settings-category-pane" style={{ flex: 1, borderRadius: '16px', padding: '32px' }}>
          {loading ? (
            <div style={{ color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Loader size={18} style={{ animation: 'spin 1s linear infinite' }} /> {t('settings.page.settings_loading')}
            </div>
          ) : activeCategory === 'seviye' ? (
            <motion.div key="seviye" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.3 }}>
              <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                <Trophy size={28} color="var(--color-cyan)" />
                {t('settings.category.seviye')}
              </h2>
              <SectionSubtitle subtitleKey="settings.category.seviye.subtitle" />

              {/* Leveling settings: channel/XP/ignores/multipliers (PUT replace-all) */}
              <h3 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
                {t('settings.levelsettings.title')}
              </h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '16px' }}>{t('settings.levelsettings.desc')}</p>
              {levelSettingsError && (
                <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '16px' }}>
                  {levelSettingsError}
                </div>
              )}
              {levelSettingsSuccess && (
                <div style={{ padding: '12px 16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '16px' }}>
                  {levelSettingsSuccess}
                </div>
              )}
              {!levelSettingsLoaded ? (
                <p style={{ color: 'var(--text-muted)', marginBottom: '24px' }}>{loading ? t('common.loading') : t('settings.levelsettings.not_loaded')}</p>
              ) : (
                <>
                  <label htmlFor="levelsettings-channel" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                    {t('settings.levelsettings.channel')}
                  </label>
                  <select
                    id="levelsettings-channel"
                    value={levelChannelId}
                    disabled={isReadOnlyLevelSettings}
                    onChange={e => { setLevelChannelId(e.target.value); setLevelSettingsSuccess(""); }}
                    style={{ width: '100%', padding: '10px 14px', borderRadius: '10px', background: 'rgba(17, 21, 8, 0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '0.95rem', marginBottom: '16px' }}
                  >
                    <option value="">{t('settings.levelsettings.channel_none')}</option>
                    {levelChannelId && !availableChannels.some(ch => String(ch.channel_id) === String(levelChannelId)) && (
                      <option value={levelChannelId}>#{levelChannelId}</option>
                    )}
                    {availableChannels.map(ch => (
                      <option key={ch.channel_id} value={ch.channel_id}># {ch.channel_name}</option>
                    ))}
                  </select>

                  <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '8px' }}>
                    <div style={{ minWidth: '160px', flex: 1 }}>
                      <label htmlFor="levelsettings-minxp" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                        {t('settings.levelsettings.min_xp')}
                      </label>
                      <input
                        id="levelsettings-minxp" type="number" min="0" step="1"
                        value={levelMinXp} disabled={isReadOnlyLevelSettings}
                        onChange={e => { setLevelMinXp(e.target.value); setLevelSettingsSuccess(""); }}
                        style={{ width: '100%', boxSizing: 'border-box', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                      />
                    </div>
                    <div style={{ minWidth: '160px', flex: 1 }}>
                      <label htmlFor="levelsettings-maxxp" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                        {t('settings.levelsettings.max_xp')}
                      </label>
                      <input
                        id="levelsettings-maxxp" type="number" min="0" step="1"
                        value={levelMaxXp} disabled={isReadOnlyLevelSettings}
                        onChange={e => { setLevelMaxXp(e.target.value); setLevelSettingsSuccess(""); }}
                        style={{ width: '100%', boxSizing: 'border-box', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                      />
                    </div>
                  </div>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '16px' }}>{t('settings.levelsettings.xp_hint')}</p>

                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                    {t('settings.levelsettings.ignored')}
                  </label>
                  {levelIgnoredIds.map((channelId, index) => (
                    <div key={index} style={{ display: 'flex', gap: '12px', alignItems: 'end', flexWrap: 'wrap', marginBottom: '12px' }}>
                      <div style={{ flex: 1, minWidth: '220px' }}>
                        <select
                          aria-label={t('settings.levelsettings.ignored')}
                          value={channelId} disabled={isReadOnlyLevelSettings}
                          onChange={e => handleLevelIgnoredChange(index, e.target.value)}
                          style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                        >
                          <option value="">{t('settings.levelsettings.ignored_select')}</option>
                          {channelId && !availableChannels.some(ch => String(ch.channel_id) === String(channelId)) && (
                            <option value={channelId}>#{channelId}</option>
                          )}
                          {availableChannels.map(ch => (
                            <option key={ch.channel_id} value={ch.channel_id}># {ch.channel_name}</option>
                          ))}
                        </select>
                      </div>
                      {!isReadOnlyLevelSettings && (
                        <button
                          type="button" onClick={() => handleRemoveLevelIgnored(index)}
                          aria-label={t('settings.levelsettings.remove_row')}
                          style={{ padding: '12px', background: 'rgba(244, 63, 94, 0.1)', color: 'var(--accent-red)', fontWeight: 600, border: '1px solid var(--accent-red)', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
                        >
                          <Trash2 size={18} />
                        </button>
                      )}
                    </div>
                  ))}
                  {!isReadOnlyLevelSettings && (
                    <button
                      type="button" onClick={handleAddLevelIgnored}
                      style={{ padding: '12px 20px', background: 'transparent', color: 'var(--text-primary)', fontWeight: 600, border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer', marginBottom: '16px' }}
                    >
                      {t('settings.levelsettings.add_ignored')}
                    </button>
                  )}

                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 600, marginBottom: '8px' }}>
                    {t('settings.levelsettings.multipliers')}
                  </label>
                  {levelMultipliers.length === 0 && (
                    <p style={{ color: 'var(--text-muted)', marginBottom: '12px' }}>{t('settings.levelsettings.mult_empty')}</p>
                  )}
                  {levelMultipliers.map((row, index) => {
                    const rowRoles = discordRoles.filter(r => !r.managed);
                    const knownRole = rowRoles.some(r => String(r.id) === String(row.role_id));
                    return (
                      <div key={index} style={{ display: 'flex', gap: '12px', alignItems: 'end', flexWrap: 'wrap', marginBottom: '12px' }}>
                        <div style={{ flex: 1, minWidth: '220px' }}>
                          <label htmlFor={`levelsettings-mult-role-${index}`} style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.levelsettings.mult_role')}</label>
                          <select
                            id={`levelsettings-mult-role-${index}`}
                            value={row.role_id} disabled={isReadOnlyLevelSettings}
                            onChange={e => handleLevelMultiplierRowChange(index, 'role_id', e.target.value)}
                            style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                          >
                            <option value="">{t('settings.levelrewards.role_select')}</option>
                            {!knownRole && row.role_id && <option value={row.role_id}>@{row.role_id}</option>}
                            {rowRoles.map(role => (
                              <option key={role.id} value={role.id}>@{role.name}</option>
                            ))}
                          </select>
                        </div>
                        <div style={{ minWidth: '140px' }}>
                          <label htmlFor={`levelsettings-mult-value-${index}`} style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.levelsettings.mult_value')}</label>
                          <input
                            id={`levelsettings-mult-value-${index}`} type="number" min="0" step="any"
                            value={row.multiplier} disabled={isReadOnlyLevelSettings}
                            onChange={e => handleLevelMultiplierRowChange(index, 'multiplier', e.target.value)}
                            style={{ width: '100%', boxSizing: 'border-box', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                          />
                        </div>
                        {!isReadOnlyLevelSettings && (
                          <button
                            type="button" onClick={() => handleRemoveLevelMultiplier(index)}
                            aria-label={t('settings.levelsettings.remove_row')}
                            style={{ padding: '12px', background: 'rgba(244, 63, 94, 0.1)', color: 'var(--accent-red)', fontWeight: 600, border: '1px solid var(--accent-red)', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
                          >
                            <Trash2 size={18} />
                          </button>
                        )}
                      </div>
                    );
                  })}
                  {!isReadOnlyLevelSettings && (
                    <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '24px' }}>
                      <button
                        type="button" onClick={handleAddLevelMultiplier}
                        style={{ padding: '12px 20px', background: 'transparent', color: 'var(--text-primary)', fontWeight: 600, border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer' }}
                      >
                        {t('settings.levelsettings.add_multiplier')}
                      </button>
                      <button
                        className="settings-sticky-save" type="button" onClick={handleLevelSettingsSave} disabled={!canSaveLevelSettings} title={saveReason(canSaveLevelSettings, levelSettingsSaving)} aria-describedby={saveReason(canSaveLevelSettings, levelSettingsSaving) ? 'settings-save-reason-levelsettings' : undefined}
                        style={{ padding: '12px 24px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600, border: 'none', borderRadius: '8px', cursor: canSaveLevelSettings ? 'pointer' : 'not-allowed', opacity: canSaveLevelSettings ? 1 : 0.6 }}
                      >
                        {levelSettingsSaving ? t('common.saving') : t('settings.levelsettings.save')}
                      </button>
                    </div>
                  )}
                  {isReadOnlyLevelSettings && (
                    <p id="settings-save-reason-levelsettings" style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '12px' }}>{permissionLoading ? t('settings.page.permission_checking') : t('settings.welcome.read_only')}</p>
                  )}
                </>
              )}

              <p style={{ color: 'var(--text-secondary)', marginBottom: '24px', lineHeight: 1.6 }}>{t('settings.levelrewards.desc')}</p>

              <div style={{ marginBottom: '24px', minWidth: '260px', maxWidth: '420px' }}>
                <label htmlFor="levelreward-mode" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.levelrewards.mode_label')}</label>
                <select
                  id="levelreward-mode"
                  value={levelRewardMode}
                  disabled={isReadOnlyLevelRewards}
                  onChange={e => { setLevelRewardMode(e.target.value); setLevelRewardSuccess(""); }}
                  style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                >
                  <option value="stack">{t('settings.levelrewards.mode_stack')}</option>
                  <option value="sequential">{t('settings.levelrewards.mode_sequential')}</option>
                </select>
              </div>

              {levelRewardError && (
                <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '16px' }}>
                  {levelRewardError}
                </div>
              )}
              {levelRewardSuccess && (
                <div style={{ padding: '12px 16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', color: 'var(--accent-green)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '16px' }}>
                  {levelRewardSuccess}
                </div>
              )}

              {levelRewards.length === 0 ? (
                <p style={{ color: 'var(--text-muted)', marginBottom: '24px' }}>{t('settings.levelrewards.empty')}</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '24px' }}>
                  {levelRewards.map((row, index) => {
                    const rowRoles = discordRoles.filter(r => !r.managed);
                    const knownRole = rowRoles.some(r => String(r.id) === String(row.role_id));
                    return (
                      <div key={index} style={{ display: 'flex', gap: '12px', alignItems: 'end', flexWrap: 'wrap' }}>
                        <div style={{ minWidth: '140px' }}>
                          <label htmlFor={`levelreward-level-${index}`} style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>
                            {row.level ? t('settings.levelrewards.level_value', { level: row.level }) : t('settings.levelrewards.level_label')}
                          </label>
                          <input
                            id={`levelreward-level-${index}`}
                            type="number" min="1" max="100" step="1"
                            value={row.level}
                            disabled={isReadOnlyLevelRewards}
                            onChange={e => handleLevelRewardRowChange(index, 'level', e.target.value)}
                            style={{ width: '100%', boxSizing: 'border-box', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                          />
                        </div>
                        <div style={{ flex: 1, minWidth: '220px' }}>
                          <label htmlFor={`levelreward-role-${index}`} style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.levelrewards.role_label')}</label>
                          <select
                            id={`levelreward-role-${index}`}
                            value={row.role_id}
                            disabled={isReadOnlyLevelRewards}
                            onChange={e => handleLevelRewardRowChange(index, 'role_id', e.target.value)}
                            style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                          >
                            <option value="">{t('settings.levelrewards.role_select')}</option>
                            {!knownRole && row.role_id && <option value={row.role_id}>@{row.role_id}</option>}
                            {rowRoles.map(role => (
                              <option key={role.id} value={role.id}>@{role.name}</option>
                            ))}
                          </select>
                        </div>
                        {!isReadOnlyLevelRewards && (
                          <button
                            type="button"
                            onClick={() => handleRemoveLevelRewardRow(index)}
                            aria-label={t('settings.levelrewards.remove_row')}
                            title={t('settings.levelrewards.remove_row')}
                            style={{ padding: '12px', background: 'rgba(244, 63, 94, 0.1)', color: 'var(--accent-red)', fontWeight: 600, border: '1px solid var(--accent-red)', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
                          >
                            <Trash2 size={18} />
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}

              {!isReadOnlyLevelRewards && (
                <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    onClick={handleAddLevelRewardRow}
                    style={{ padding: '12px 20px', background: 'transparent', color: 'var(--text-primary)', fontWeight: 600, border: '1px solid var(--panel-border)', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px' }}
                  >
                    <Plus size={18} /> {t('settings.levelrewards.add_row')}
                  </button>
                  <button
                    className="settings-sticky-save"
                    type="button"
                    onClick={handleLevelRewardsSave}
                    disabled={!canSaveLevelRewards}
                    title={saveReason(canSaveLevelRewards, levelRewardSaving)}
                    aria-describedby={saveReason(canSaveLevelRewards, levelRewardSaving) ? 'settings-save-reason-levelrewards' : undefined}
                    style={{
                      padding: '12px 24px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                      border: 'none', borderRadius: '8px', cursor: canSaveLevelRewards ? 'pointer' : 'not-allowed', opacity: canSaveLevelRewards ? 1 : 0.6,
                    }}
                  >
                    {levelRewardSaving ? t('common.saving') : t('settings.levelrewards.save')}
                  </button>
                </div>
              )}
              {isReadOnlyLevelRewards && (
                <p id="settings-save-reason-levelrewards" style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>{permissionLoading ? t('settings.page.permission_checking') : t('settings.welcome.read_only')}</p>
              )}
            </motion.div>
          ) : activeCategory === 'oda' ? (
            <motion.div key="oda" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.3 }}>
              <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '32px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                <Headphones size={28} color="var(--color-cyan)" />
                {t('settings.category.oda')}
              </h2>
              
              <div style={{ background: 'rgba(0,0,0,0.2)', padding: '24px', borderRadius: '16px', border: '1px solid var(--panel-border)' }}>
                {(!privateVoice || !privateVoice.hub_id) ? (
                  <div>
                    <div style={{ fontSize: '1.1rem', color: 'var(--text-secondary)', marginBottom: '16px' }}>
                      {t('settings.private_room.not_installed_desc')}
                    </div>
                    <button 
                      onClick={handleSetupPrivateVoice}
                      disabled={!canWrite || pvLoading}
                      title={!canWrite ? t('settings.page.save_reason_read_only') : undefined}
                      style={{
                        padding: '12px 24px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                        border: 'none', borderRadius: '8px', cursor: pvLoading ? 'not-allowed' : 'pointer',
                        display: 'flex', alignItems: 'center', gap: '8px', opacity: pvLoading ? 0.7 : 1
                      }}
                    >
                      {pvLoading ? <Loader size={18} style={{ animation: 'spin 1s linear infinite' }} /> : <Headphones size={18} />}
                      {t('settings.private_room.auto_setup')}
                    </button>
                    <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '12px' }}>
                      {t('settings.private_room.auto_setup_note', { category: t('settings.private_room.created_category_name'), channel: t('settings.private_room.created_channel_name') })}
                    </div>
                  </div>
                ) : (
                  <div>
                    <div style={{ fontSize: '1.1rem', color: 'var(--color-cyan)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontSize: '1.3rem' }}>✅</span> {t('settings.private_room.active')}
                    </div>
                    <div style={{ background: 'rgba(17,21,8,0.03)', padding: '16px', borderRadius: '12px', marginBottom: '24px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                        <div style={{ color: 'var(--text-secondary)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span>{t('settings.private_room.category_id_label')}</span> 
                        <code style={{ background: '#e9f2d2', padding: '4px 8px', borderRadius: '6px', color: 'var(--text-primary)' }}>{privateVoice.category_id}</code>
                        </div>
                        <div style={{ color: 'var(--text-secondary)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span>{t('settings.private_room.hub_channel_id_label')}</span> 
                        <code style={{ background: '#e9f2d2', padding: '4px 8px', borderRadius: '6px', color: 'var(--text-primary)' }}>{privateVoice.hub_id}</code>
                        </div>
                    </div>
                    
                    <button 
                      onClick={handleDeletePrivateVoice}
                      disabled={!canWrite || pvLoading}
                      title={!canWrite ? t('settings.page.save_reason_read_only') : undefined}
                      style={{
                        padding: '10px 20px', background: 'rgba(244, 63, 94, 0.1)', color: 'var(--accent-red)', fontWeight: 600,
                        border: '1px solid var(--accent-red)', borderRadius: '8px', cursor: pvLoading ? 'not-allowed' : 'pointer',
                        display: 'flex', alignItems: 'center', gap: '8px', opacity: pvLoading ? 0.7 : 1
                      }}
                    >
                      {pvLoading ? <Loader size={18} style={{ animation: 'spin 1s linear infinite' }} /> : <Trash2 size={18} />}
                      {t('settings.private_room.deactivate')}
                    </button>
                    <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '8px' }}>
                      {t('settings.private_room.deactivate_note')}
                    </div>
                  </div>
                )}
                
                {!loading && (
                <div style={{ marginTop: '32px', paddingTop: '32px', borderTop: '1px solid var(--panel-border)' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--text-primary)', marginBottom: '16px' }}>{t('settings.private_room.manual_title')}</h3>
                    {!canWrite && (<p id="settings-save-reason-private-voice" style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '16px' }}>{permissionLoading ? t('settings.page.permission_checking') : t('settings.private_room.read_only')}</p>)}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                       <div>
                         <label htmlFor="settings-pv-category" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.private_room.category_label')}</label>
                         <select id="settings-pv-category" disabled={!canWrite || pvLoading}
                           value={selectedCat} 
                           onChange={e => setSelectedCat(e.target.value)} 
                           style={{
                             width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)',
                             color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px', appearance: 'none'
                           }}
                         >
                            <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.private_room.select_category')}</option>
                            {discordCats.map(c => <option key={c.id} value={c.id} style={{ background: 'var(--bg-color)' }}>{c.name}</option>)}
                         </select>
                       </div>
                       <div>
                         <label htmlFor="settings-pv-voice" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.private_room.create_channel_label')}</label>
                         <select id="settings-pv-voice" disabled={!canWrite || pvLoading}
                           value={selectedVoice} 
                           onChange={e => setSelectedVoice(e.target.value)} 
                           style={{
                             width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)',
                             color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px', appearance: 'none'
                           }}
                         >
                            <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.private_room.select_voice_channel')}</option>
                            {discordVoices.map(c => <option key={c.id} value={c.id} style={{ background: 'var(--bg-color)' }}>{c.name}</option>)}
                         </select>
                       </div>
                       <button
                         className="settings-sticky-save"
                         onClick={handleManualSetupPrivateVoice}
                         disabled={!canSavePrivateVoiceManual}
                         title={saveReason(canSavePrivateVoiceManual, pvLoading)}
                         aria-describedby={saveReason(canSavePrivateVoiceManual, pvLoading) ? 'settings-save-reason-private-voice' : undefined} 
                         style={{
                           padding: '12px 24px', background: 'var(--accent-blue)', color: 'var(--text-primary)', fontWeight: 600,
                           border: 'none', borderRadius: '8px', cursor: pvLoading ? 'not-allowed' : 'pointer',
                           alignSelf: 'flex-start', marginTop: '8px'
                         }}
                       >
                         {pvLoading ? t('common.saving') : t('settings.private_room.save_or_update')}
                       </button>
                    </div>
                </div>
                )}
              </div>

              {/* ── Discord private-room log channel picker ── */}
              <div style={{ marginTop: '40px', background: 'rgba(0,0,0,0.2)', padding: '24px', borderRadius: '16px', border: '1px solid var(--panel-border)' }}>
                <label htmlFor="settings-oda-channel" style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  <Hash size={14} style={{ display: 'inline', marginRight: '6px', verticalAlign: 'middle' }} /> {t('settings.page.private_room_log_channel')}
                </label>

                {availableChannels.length === 0 ? (
                  <div style={{ fontSize: '0.9rem', color: 'var(--accent-yellow)', padding: '12px', background: 'rgba(234, 179, 8, 0.1)', borderRadius: '8px', border: '1px solid rgba(234, 179, 8, 0.2)' }}>
                    {t('common.channel_list_empty')}
                  </div>
                ) : (
                  <div style={{ position: 'relative' }}>
                    <select disabled={!canWrite || channelLoading}
                      id="settings-oda-channel"
                      value={channelSettings['oda_channel'] || ''}
                      onChange={e => handleChannelChange('oda_channel', e.target.value)}
                      style={{
                        width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)',
                        color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px', appearance: 'none', cursor: 'pointer', transition: 'border-color 0.2s', fontFamily: 'inherit'
                      }}
                      onFocus={(e) => e.target.style.borderColor = 'var(--accent-blue)'}
                      onBlur={(e) => e.target.style.borderColor = 'var(--panel-border)'}
                    >
                      <option value="" style={{ background: 'var(--bg-color)' }}>{t('common.no_channel_selected')}</option>
                      {availableChannels.map(ch => (
                        <option key={ch.channel_id} value={ch.channel_id} style={{ background: 'var(--bg-color)' }}>
                          # {ch.channel_name}
                        </option>
                      ))}
                    </select>
                    <div style={{ position: 'absolute', right: '16px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }}>
                       {channelLoading
                          ? (<Loader size={16} style={{ color: 'var(--text-secondary)' }} />)
                          : (<Hash size={16} color="var(--text-muted)" />)
                       }
                    </div>
                  </div>
                )}

                {!canWrite && (<p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '12px' }}>{permissionLoading ? t('settings.page.permission_checking') : t('settings.page.read_only_note')}</p>)}
                {logStatus && (<p role="status" style={{ color: logStatus.kind === 'success' ? 'var(--accent-green)' : 'var(--accent-red)', fontSize: '0.9rem', marginTop: '12px' }}>{logStatus.text}</p>)}
                {channelSettings['oda_channel'] && (
                  <div style={{ fontSize: '0.85rem', color: 'var(--color-cyan)', marginTop: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {t('common.selected_channel_id', { id: channelSettings['oda_channel'] })}
                    <button type="button" disabled={!canWrite || channelLoading} style={{ color: 'var(--accent-red)', cursor: 'pointer', fontWeight: 600, fontFamily: 'inherit', fontSize: 'inherit', border: 'none', padding: '4px 8px', background: 'rgba(244, 63, 94, 0.1)', borderRadius: '6px' }} onClick={() => handleChannelChange('oda_channel', null)}>
                      {t('common.clear')}
                    </button>
                  </div>
                )}
              </div>

              {/* ── Log switches ── */}
              <div style={{ marginTop: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {SETTINGS_MAP['oda'].map(setting => {
                  const isOn = settings[setting.id] === 'on';
                  return (
                    <div key={setting.id} style={{
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                      background: 'rgba(17,21,8,0.02)', border: '1px solid var(--panel-border)', padding: '16px 20px', borderRadius: '12px'
                    }}>
                      <div>
                        <div style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '1.05rem', marginBottom: '4px' }}>{t(setting.labelKey)}</div>
                        <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{t(setting.descKey)}</div>
                        <ToggleHint item={setting} />
                      </div>
                      <MotionToggle isOn={isOn} label={t(setting.labelKey)} disabled={!canWrite || !!logBusyKey} disabledReason={!canWrite ? t('settings.page.save_reason_read_only') : t('common.saving')} toggle={() => toggleSetting(setting.id)} />
                    </div>
                  );
                })}
              </div>

            </motion.div>
          ) : (
            <motion.div key={activeCategory} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.3 }}>
              <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                {React.cloneElement(activeCat.icon, { size: 28, color: 'var(--color-cyan)' })}
                {t(activeCat.labelKey)}
              </h2>
              <SectionSubtitle subtitleKey="settings.page.switches_desc" />
              {activeCat.subtitleKey && <SectionSubtitle subtitleKey={activeCat.subtitleKey} />}

              {/* ── Discord channel picker ── */}
              <div style={{ marginBottom: '40px', background: 'rgba(0,0,0,0.2)', padding: '24px', borderRadius: '16px', border: '1px solid var(--panel-border)' }}>
                <label htmlFor="settings-log-channel" style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  <Hash size={14} style={{ display: 'inline', marginRight: '6px', verticalAlign: 'middle' }} /> {t('settings.page.discord_log_channel')}
                </label>

                {availableChannels.length === 0 ? (
                  <div style={{ fontSize: '0.9rem', color: 'var(--accent-yellow)', padding: '12px', background: 'rgba(234, 179, 8, 0.1)', borderRadius: '8px', border: '1px solid rgba(234, 179, 8, 0.2)' }}>
                    {t('common.channel_list_empty')}
                  </div>
                ) : (
                  <div style={{ position: 'relative' }}>
                    <select disabled={!canWrite || channelLoading}
                      id="settings-log-channel"
                      value={channelSettings[activeCat?.channelKey] || ''}
                      onChange={e => handleChannelChange(activeCat.channelKey, e.target.value)}
                      style={{
                        width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)',
                        color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px', appearance: 'none', cursor: 'pointer', transition: 'border-color 0.2s', fontFamily: 'inherit'
                      }}
                      onFocus={(e) => e.target.style.borderColor = 'var(--accent-blue)'}
                      onBlur={(e) => e.target.style.borderColor = 'var(--panel-border)'}
                    >
                      <option value="" style={{ background: 'var(--bg-color)' }}>{t('common.no_channel_selected')}</option>
                      {availableChannels.map(ch => (
                        <option key={ch.channel_id} value={ch.channel_id} style={{ background: 'var(--bg-color)' }}>
                          # {ch.channel_name}
                        </option>
                      ))}
                    </select>
                    <div style={{ position: 'absolute', right: '16px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }}>
                       {channelLoading
                          ? (<Loader size={16} style={{ color: 'var(--text-secondary)' }} />)
                          : (<Hash size={16} color="var(--text-muted)" />)
                       }
                    </div>
                  </div>
                )}

                {!canWrite && (<p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '12px' }}>{permissionLoading ? t('settings.page.permission_checking') : t('settings.page.read_only_note')}</p>)}
                {logStatus && (<p role="status" style={{ color: logStatus.kind === 'success' ? 'var(--accent-green)' : 'var(--accent-red)', fontSize: '0.9rem', marginTop: '12px' }}>{logStatus.text}</p>)}
                {channelSettings[activeCat?.channelKey] && (
                  <div style={{ fontSize: '0.85rem', color: 'var(--color-cyan)', marginTop: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {t('common.selected_channel_id', { id: channelSettings[activeCat?.channelKey] })}
                    <button type="button" style={{ color: 'var(--accent-red)', cursor: 'pointer', fontWeight: 600, fontFamily: 'inherit', fontSize: 'inherit', border: 'none', padding: '4px 8px', background: 'rgba(244, 63, 94, 0.1)', borderRadius: '6px' }} disabled={!canWrite || channelLoading} onClick={() => handleChannelChange(activeCat.channelKey, null)}>
                      {t('common.clear')}
                    </button>
                  </div>
                )}
              </div>

              
              {/* ── Switches ── */}
              <div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '16px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  {t('settings.page.switches_heading')}
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  {(SETTINGS_MAP[activeCategory] || []).map(item => {
                    const isOn = settings[item.id] === 'on';
                    return (
                      <div 
                        key={item.id} 
                        style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px', background: 'rgba(17,21,8,0.02)', border: '1px solid var(--panel-border)', borderRadius: '16px', transition: 'background 0.2s' }}
                        onMouseOver={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.04)'}
                        onMouseOut={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.02)'}
                      >
                        <div style={{ paddingRight: '24px' }}>
                          <div style={{ fontSize: '1.05rem', color: 'var(--text-primary)', marginBottom: '6px', fontWeight: 600 }}>{t(item.labelKey)}</div>
                          <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>{t(item.descKey)}</div>
                          <ToggleHint item={item} />
                        </div>
                        <MotionToggle isOn={isOn} label={t(item.labelKey)} disabled={!canWrite || !!logBusyKey} disabledReason={!canWrite ? t('settings.page.save_reason_read_only') : t('common.saving')} toggle={() => toggleSetting(item.id)} />
                      </div>
                    );
                  })}
                </div>
              </div>

              {activeCategory === 'ticket' && (
                <div style={{ marginTop: '40px', background: 'rgba(0,0,0,0.2)', padding: '24px', borderRadius: '16px', border: '1px solid var(--panel-border)' }}>
                  <h3 style={{ fontSize: '1.4rem', color: 'var(--text-primary)', marginBottom: '24px' }}>{t('settings.ticket.setup_title')}</h3>
                  
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                     <div>
                       <label htmlFor="settings-ticket-category" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.category_label')}</label>
                       <select id="settings-ticket-category" disabled={!canWrite}
                         value={ticketSettings.category_id || ''} 
                         onChange={e => handleTicketSettingChange('category_id', e.target.value)} 
                         style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                       >
                          <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.ticket.select_category')}</option>
                          {discordCats.map(c => <option key={c.id} value={c.id} style={{ background: 'var(--bg-color)' }}>{c.name}</option>)}
                       </select>
                     </div>

                     <div>
                       <label htmlFor="settings-ticket-support-roles" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.support_roles_label')}</label>
                       <MultiSelectDropdown
                         id="settings-ticket-support-roles"
                         disabled={!canWrite}
                         ariaLabel={t('settings.ticket.support_roles_label')}
                         options={discordRoles.map(r => ({ value: r.id, label: r.name, color: r.color ? `#${r.color.toString(16).padStart(6, '0')}` : '#111508' }))}
                         selected={getParsedArray(ticketSettings.support_role_id)}
                         onChange={(selected) => setTicketSettings(prev => ({ ...prev, support_role_id: JSON.stringify(selected) }))}
                         placeholder={t('settings.ticket.select_role')}
                       />
                     </div>

                     <div>
                       <label htmlFor="settings-ticket-support-users" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.support_users_label')}</label>
                       <MultiSelectDropdown
                         id="settings-ticket-support-users"
                         disabled={!canWrite}
                         ariaLabel={t('settings.ticket.support_users_label')}
                         options={discordMembers.map(m => ({ value: m.id, label: m.username }))}
                         selected={getParsedArray(ticketSettings.support_user_ids)}
                         onChange={(selected) => setTicketSettings(prev => ({ ...prev, support_user_ids: JSON.stringify(selected) }))}
                         placeholder={t('settings.ticket.select_user')}
                       />
                     </div>

                     <div>
                       <label htmlFor="settings-ticket-admin-roles" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.admin_roles_label')}</label>
                       <MultiSelectDropdown
                         id="settings-ticket-admin-roles"
                         disabled={!canWrite}
                         ariaLabel={t('settings.ticket.admin_roles_label')}
                         options={discordRoles.map(r => ({ value: r.id, label: r.name, color: r.color ? `#${r.color.toString(16).padStart(6, '0')}` : '#111508' }))}
                         selected={getParsedArray(ticketSettings.admin_role_id)}
                         onChange={(selected) => setTicketSettings(prev => ({ ...prev, admin_role_id: JSON.stringify(selected) }))}
                         placeholder={t('settings.ticket.select_admin_role')}
                       />
                     </div>

                     <div>
                       <label htmlFor="settings-ticket-log-channel" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.log_channel_label')}</label>
                       <select id="settings-ticket-log-channel" disabled={!canWrite}
                         value={ticketSettings.log_channel_id || ''} 
                         onChange={e => handleTicketSettingChange('log_channel_id', e.target.value)} 
                         style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                       >
                          <option value="" style={{ background: 'var(--bg-color)' }}>{t('settings.ticket.select_text_channel')}</option>
                          {availableChannels.map(c => <option key={c.channel_id} value={c.channel_id} style={{ background: 'var(--bg-color)' }}># {c.channel_name}</option>)}
                       </select>
                     </div>

                     <div>
                       <label htmlFor="settings-ticket-panel-title" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.panel_title_label')}</label>
                       <input id="settings-ticket-panel-title" disabled={!canWrite}
                         type="text" 
                         value={ticketSettings.panel_title || ''} 
                         onChange={e => handleTicketSettingChange('panel_title', e.target.value)} 
                         placeholder={t('settings.ticket.panel_title_placeholder')}
                         style={{ width: '100%', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px' }}
                       />
                     </div>

                     <div>
                       <label htmlFor="settings-ticket-panel-desc" style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: '8px', fontWeight: 600 }}>{t('settings.ticket.panel_desc_label')}</label>
                       <textarea id="settings-ticket-panel-desc" disabled={!canWrite}
                         value={ticketSettings.panel_desc || ''} 
                         onChange={e => handleTicketSettingChange('panel_desc', e.target.value)} 
                         placeholder={t('settings.ticket.panel_desc_placeholder')}
                         style={{ width: '100%', height: '80px', background: 'rgba(17,21,8,0.03)', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', fontSize: '1rem', padding: '12px 16px', borderRadius: '12px', resize: 'vertical' }}
                       />
                     </div>
                     
                     <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)'}}>
                        {t('settings.ticket.setup_note', { command: 'f.ticket setup' })}
                     </div>

                     {!canWrite && (<p id="settings-save-reason-ticket" style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>{permissionLoading ? t('settings.page.permission_checking') : t('settings.ticket.read_only')}</p>)}
                     <button
                       className="settings-sticky-save"
                       onClick={handleTicketSave}
                       disabled={!canSaveTicket}
                       title={saveReason(canSaveTicket, ticketSaving)}
                       aria-describedby={saveReason(canSaveTicket, ticketSaving) ? 'settings-save-reason-ticket' : undefined} 
                       style={{
                         padding: '12px 24px', background: 'var(--color-cyan)', color: 'var(--text-primary)', fontWeight: 600,
                         border: 'none', borderRadius: '8px', cursor: ticketSaving ? 'not-allowed' : 'pointer',
                         alignSelf: 'flex-start', marginTop: '8px'
                       }}
                     >
                       {ticketSaving ? t('common.saving') : t('settings.ticket.save_settings')}
                     </button>
                  </div>
                </div>
              )}

              {activeCategory === 'basvuru' && (
                <div style={{ marginTop: '40px', background: 'rgba(0,0,0,0.2)', padding: '24px', borderRadius: '16px', border: '1px solid var(--panel-border)' }}>
                  <h3 style={{ fontSize: '1.4rem', color: 'var(--text-primary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <FileText size={24} color="var(--accent-blue)" /> {t('settings.application.setup_title')}
                  </h3>
                  <p style={{ color: 'var(--text-secondary)', marginBottom: '24px', lineHeight: '1.6' }}>
                    {t('settings.application.desc')}
                  </p>
                  <button 
                    onClick={() => navigate('/forms')} 
                    style={{
                      padding: '12px 24px', background: 'var(--accent-blue)', color: 'var(--text-primary)', fontWeight: 600,
                      border: 'none', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px'
                    }}
                  >
                    <FileText size={18} /> {t('settings.application.go_form_management')}
                  </button>
                </div>
              )}

          </motion.div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SettingsPage;
