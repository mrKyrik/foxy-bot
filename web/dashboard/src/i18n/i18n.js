// Hafif panel i18n singleton'i (plan DASHBOARD-I18N-PLAN §4, karar A — paket yok).
// Sozlesme bot core/i18n.py ile ayni: t('a.b.key', {param}) -> "{param}" interpolasyonu,
// eksik anahtar: aktif dil -> en -> tr -> anahtarin kendisi.
// Panel dili zinciri (§3.2): localStorage[kumiho_ui_lang] > navigator.language > 'tr'.
// Guild dili zincire GIRMEZ; bu modul yalniz panel (kullanicinin ekrani) dilidir.
//
// Async locale yukleme (bundle pass-2): tr varsayilan dildir ve ilk boyama icin
// SENKRON yuklenir. en/de/fr/es initial chunk'a girmez; loadLocale() ile dynamic
// import edilir (setLocale/resetLocale + modul acilisinda tespit edilen dil bunu
// tetikler). Yukleme bitene kadar t() tr dizelerine duser (tr-kapsamli anahtarda
// ham key asla render edilmez); yukleme tamamlaninca ayni subscribe/listener
// mekanizmasiyla bildirim gonderilir ve UI yeniden render olur.

import commonTr from './locales/tr/common.js';
import settingsTr from './locales/tr/settings.js';
import flowsTr from './locales/tr/flows.js';
import overviewTr from './locales/tr/overview.js';
import logsTr from './locales/tr/logs.js';
import pagesTr from './locales/tr/pages.js';

export const SUPPORTED_LOCALES = ['tr', 'en', 'de', 'fr', 'es'];
export const DEFAULT_LOCALE = 'tr';
export const LANGUAGE_STORAGE_KEY = 'kumiho_ui_lang';
export const LANGUAGE_NAMES = { tr: 'Türkçe', en: 'English', de: 'Deutsch', fr: 'Français', es: 'Español' };

// tr her zaman senkron hazir; diger diller loadLocale() ile doldurulur.
const DICTS = {
  tr: { ...commonTr, ...settingsTr, ...flowsTr, ...overviewTr, ...logsTr, ...pagesTr },
};
const pendingLoads = new Map();

const LOCALE_LOADERS = {
  en: () => import('./locales/en/index.js'),
  de: () => import('./locales/de/index.js'),
  fr: () => import('./locales/fr/index.js'),
  es: () => import('./locales/es/index.js'),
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

// useSyncExternalStore snapshot'i: locale string'i tek basina degismediginde
// (async yukleme bitisi) React'in yeniden render etmesi icin dict surumunu de tasir.
let dictVersion = 0;
let localeSnapshot = `${currentLocale}:${dictVersion}`;

function notify() {
  localeSnapshot = `${currentLocale}:${dictVersion}`;
  listeners.forEach((fn) => fn(currentLocale));
}

export function getLocale() { return currentLocale; }

/** LocaleContext'in useSyncExternalStore snapshot'i (locale + dict surumu). */
export function getLocaleSnapshot() { return localeSnapshot; }

export function isLocaleLoaded(code) {
  const loc = normalizeLocale(code);
  return !!loc && Object.prototype.hasOwnProperty.call(DICTS, loc);
}

/**
 * Dili (gerekirse) lazy yukler; ayni yukleme icin ayni Promise doner.
 * Basarisiz olursa null'a cozunur ve tekrar denenebilir (pending temizlenir);
 * t() o sirada tr fallback vermeye devam eder.
 */
export function loadLocale(code) {
  const loc = normalizeLocale(code);
  if (!loc) return Promise.resolve(null);
  if (isLocaleLoaded(loc)) return Promise.resolve(DICTS[loc]);
  if (pendingLoads.has(loc)) return pendingLoads.get(loc);
  const loader = LOCALE_LOADERS[loc];
  if (!loader) return Promise.resolve(null);
  const promise = loader()
    .then((m) => {
      const dict = { ...m.common, ...m.settings, ...m.flows, ...m.overview, ...m.logs, ...m.pages };
      DICTS[loc] = dict;
      pendingLoads.delete(loc);
      dictVersion += 1;
      notify();
      return dict;
    })
    .catch((err) => {
      pendingLoads.delete(loc);
      if (typeof globalThis.console?.warn === 'function') {
        console.warn(`i18n: locale ${loc} yuklenemedi`, err);
      }
      return null;
    });
  pendingLoads.set(loc, promise);
  return promise;
}

export function setLocale(code) {
  const next = normalizeLocale(code);
  if (!next) return false;
  currentLocale = next;
  writeStored(next);
  notify();
  if (!isLocaleLoaded(next)) void loadLocale(next);
  return true;
}

/** Acik tercihi kaldirir;-zincir navigator'a duser (bot /language sifirla semantigi). */
export function resetLocale() {
  writeStored(null);
  currentLocale = detectLocale({
    stored: null,
    navigatorLanguage: globalThis.navigator?.language ?? null,
  });
  notify();
  if (!isLocaleLoaded(currentLocale)) void loadLocale(currentLocale);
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
  // aktif dil (yuklu ise) -> en (yuklu ise, eski eksik-anahtar sozlesmesi) -> tr (senkron fallback)
  let text = lookup(DICTS[currentLocale], key) ?? lookup(DICTS.en, key) ?? lookup(DICTS.tr, key);
  if (text === undefined) {
    if (!warnedKeys.has(key) && typeof globalThis.console?.warn === 'function') {
      warnedKeys.add(key);
      console.warn(`i18n: missing key ${key} (${currentLocale})`);
    }
    text = key;
  }
  return String(text).replace(/\{\w+\}/g, (m) => {
    const name = m.slice(1, -1);
    return params[name] !== undefined ? String(params[name]) : m;
  });
}

// Tespit edilen dil tr degilse ilk boyamada tr fallback kullanilir; dili arka
// planda yukle, bitince notify() ile ayni mekanizmadan yeniden render edilir.
if (!isLocaleLoaded(currentLocale)) void loadLocale(currentLocale);
