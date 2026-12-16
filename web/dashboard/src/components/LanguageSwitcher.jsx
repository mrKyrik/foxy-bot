import { Globe } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { SUPPORTED_LOCALES, LANGUAGE_NAMES } from '../i18n/i18n.js';

/**
 * Shared panel-language switcher (extracted from MainSidebar so the same
 * control can render pre-login and on the log layout, which have no
 * MainSidebar). Locale logic stays in one place: this component only
 * renders the select and forwards the choice to LocaleContext.setLocale.
 * setLocale (i18n.js syncUrlLocalePrefix) rewrites the URL locale prefix
 * while preserving the current route suffix, search and hash, so
 * /logs/settings -> /de/logs/settings with no extra routing code here.
 */
export default function LanguageSwitcher({ compact = false, className = '', selectStyle } = {}) {
  const { locale, setLocale, t } = useLocale();
  const label = t('nav.language');

  const select = (
    <select
      data-testid="language-switcher"
      className="guild-select"
      style={selectStyle}
      value={locale}
      onChange={(e) => setLocale(e.target.value)}
      aria-label={label}
    >
      {SUPPORTED_LOCALES.map((code) => (
        <option key={code} value={code}>
          {LANGUAGE_NAMES[code] || code}
        </option>
      ))}
    </select>
  );

  if (compact) {
    return (
      <div
        data-testid="language-switcher-compact"
        className={`language-switcher language-switcher-compact${className ? ` ${className}` : ''}`}
        style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
      >
        <Globe size={14} aria-hidden="true" />
        {select}
      </div>
    );
  }

  return (
    <div className={`language-switcher${className ? ` ${className}` : ''}`}>
      <div className="kicker" style={{ marginBottom: '8px' }}>
        <Globe size={12} /> {label}
      </div>
      {select}
    </div>
  );
}
