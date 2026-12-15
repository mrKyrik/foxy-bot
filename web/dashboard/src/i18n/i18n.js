// Hafif panel i18n singleton'i (plan DASHBOARD-I18N-PLAN §4, karar A — paket yok).
// Sozlesme bot core/i18n.py ile ayni: t('a.b.key', {param}) -> "{param}" interpolasyonu,
// eksik anahtar: aktif dil -> en -> anahtarin kendisi.
// Panel dili zinciri (§3.2): localStorage[kumiho_ui_lang] > navigator.language > 'en'.
// Guild dili zincire GIRMEZ; bu modul yalniz panel (kullanicinin ekrani) dilidir.

import commonTr from './locales/tr/common.js';
import commonEn from './locales/en/common.js';
import commonDe from './locales/de/common.js';
import commonFr from './locales/fr/common.js';
import commonEs from './locales/es/common.js';
import settingsTr from './locales/tr/settings.js';
import settingsEn from './locales/en/settings.js';
import settingsDe from './locales/de/settings.js';
import settingsFr from './locales/fr/settings.js';
import settingsEs from './locales/es/settings.js';
import flowsTr from './locales/tr/flows.js';
import flowsEn from './locales/en/flows.js';
import flowsDe from './locales/de/flows.js';
import flowsFr from './locales/fr/flows.js';
import flowsEs from './locales/es/flows.js';
import overviewTr from './locales/tr/overview.js';
import overviewEn from './locales/en/overview.js';
import overviewDe from './locales/de/overview.js';
import overviewFr from './locales/fr/overview.js';
import overviewEs from './locales/es/overview.js';
import logsTr from './locales/tr/logs.js';
import logsEn from './locales/en/logs.js';
import logsDe from './locales/de/logs.js';
import logsFr from './locales/fr/logs.js';
import logsEs from './locales/es/logs.js';
import pagesTr from './locales/tr/pages.js';
import pagesEn from './locales/en/pages.js';
import pagesDe from './locales/de/pages.js';
import pagesFr from './locales/fr/pages.js';
import pagesEs from './locales/es/pages.js';

export const SUPPORTED_LOCALES = ['tr', 'en', 'de', 'fr', 'es'];
export const DEFAULT_LOCALE = 'en';
export const LANGUAGE_STORAGE_KEY = 'kumiho_ui_lang';
export const LANGUAGE_NAMES = { tr: 'Türkçe', en: 'English', de: 'Deutsch', fr: 'Français', es: 'Español' };

const DICTS = {
  tr: { ...commonTr, ...settingsTr, ...flowsTr, ...overviewTr, ...logsTr, ...pagesTr },
  en: { ...commonEn, ...settingsEn, ...flowsEn, ...overviewEn, ...logsEn, ...pagesEn },
  de: { ...commonDe, ...settingsDe, ...flowsDe, ...overviewDe, ...logsDe, ...pagesDe },
  fr: { ...commonFr, ...settingsFr, ...flowsFr, ...overviewFr, ...logsFr, ...pagesFr },
  es: { ...commonEs, ...settingsEs, ...flowsEs, ...overviewEs, ...logsEs, ...pagesEs },
};

/** 'tr-TR' -> 'tr', 'EN_us' -> 'en'; desteklenmeyen/bos -> null (zincirde sonraki halka). */
export function normalizeLocale(raw) {
  if (raw == null) return null;
  const code = String(raw).trim().toLowerCase().replace('_', '-').split('-')[0].trim();
  return SUPPORTED_LOCALES.includes(code) ? code : null;
}

/** Saf tespit: stored > navigatorLanguage > DEFAULT_LOCALE. Test edilebilir. */
export function detectLocale({ stored = null, navigatorLanguage = null } = {}) {
  return normalizeLocale(stored) || normalizeLocale(navigatorLanguage) || DEFAULT_LOCALE;
}

function readStored() {
  try { return globalThis.localStorage?.getItem(LANGUAGE_STORAGE_KEY) ?? null; } catch { return null; }
}
function writeStored(code) {
  try {
    if (code) globalThis.localStorage?.setItem(LANGUAGE_STORAGE_KEY, code);
    else globalThis.localStorage?.removeItem(LANGUAGE_STORAGE_KEY);
  } catch { /* storage yoksa sessiz gec (guvenli mod vb.) */ }
}

let currentLocale = detectLocale({
  stored: readStored(),
  navigatorLanguage: globalThis.navigator?.language ?? null,
});
const listeners = new Set();
const warnedKeys = new Set();

export function getLocale() { return currentLocale; }

export function setLocale(code) {
  const next = normalizeLocale(code);
  if (!next) return false;
  currentLocale = next;
  writeStored(next);
  listeners.forEach((fn) => fn(next));
  return true;
}

/** Acik tercihi kaldirir;-zincir navigator'a duser (bot /language sifirla semantigi). */
export function resetLocale() {
  writeStored(null);
  currentLocale = detectLocale({
    stored: null,
    navigatorLanguage: globalThis.navigator?.language ?? null,
  });
  listeners.forEach((fn) => fn(currentLocale));
  return currentLocale;
}

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

function lookup(dict, key) {
  return dict && Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : undefined;
}

export function t(key, params = {}) {
  let text = lookup(DICTS[currentLocale], key) ?? lookup(DICTS[DEFAULT_LOCALE], key);
  if (text === undefined) {
    if (!warnedKeys.has(key) && typeof globalThis.console?.warn === 'function') {
      warnedKeys.add(key);
      console.warn(`i18n: missing key ${key} (${currentLocale})`);
    }
    text = key;
  }
  return String(text).replace(/\{(\w+)\}/g, (m, name) =>
    params[name] !== undefined ? String(params[name]) : m);
}
