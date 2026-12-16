// Hafif panel i18n singleton'i (plan DASHBOARD-I18N-PLAN §4, karar A — paket yok).
// Sozlesme bot core/i18n.py ile ayni: t('a.b.key', {param}) -> "{param}" interpolasyonu,
// eksik anahtar: aktif dil -> en -> tr -> anahtarin kendisi.
// Panel dili zinciri (§3.2, yol öneki en üstte): URL ilk segmenti (path)
//   > localStorage[kumiho_ui_lang] > navigator.language > 'tr'.
// Path öneki (/tr /en /de /fr /es): ilk segment SUPPORTED_LOCALES'ta ise dili
// belirler ve BrowserRouter basename'i olarak ayrilir (bkz. LocaleContext/main).
// Gecersiz segment normal routing'e dokunmadan dusulur (criterion 4).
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

/**
 * Saf tespit: path > stored > navigatorLanguage > DEFAULT_LOCALE. Test edilebilir.
 * `path` tam pathname ('/tr/logs/settings') ya da tek segment ('tr') olabilir;
 * ilk segment desteklenmiyorsa null sayilir ve zincirde sonraki halkaya dusulur.
 */
export function detectLocale({ path = null, stored = null, navigatorLanguage = null } = {}) {
  return getLocaleFromPath(path) || normalizeLocale(stored) || normalizeLocale(navigatorLanguage) || DEFAULT_LOCALE;
}

/**
 * Pathname'in ilk segmentinden dil: '/tr/logs/settings' -> 'tr', '/en' -> 'en',
 * '/logs/settings'/'/xx/logs'/''/null -> null (segment normalizeLocale ile cozunur,
 * bu yuzden 'EN'/'tr-TR' de gecerlidir). Routing'e hic dokunmaz; saf fonksiyon.
 */
export function getLocaleFromPath(pathname) {
  if (pathname == null) return null;
  const segments = String(pathname).split('/').filter(Boolean);
  if (segments.length === 0) return null;
  return normalizeLocale(segments[0]);
}

/** Router basename'i: gecerli onek -> '/tr'; yok/gecersiz -> undefined (basename yok, bare davranis). */
export function getRouterBasename(pathname) {
  const loc = getLocaleFromPath(pathname);
  return loc ? `/${loc}` : undefined;
}

/**
 * Gecerli dil onekini pathname'den atar: '/tr/logs/settings' -> '/logs/settings',
 * '/tr' -> '/', '/tr/' -> '/'. Onek yok/gecersizse pathname aynen (leading '/' korunur).
 */
export function stripLocalePrefix(pathname) {
  const raw = pathname == null || pathname === '' ? '/' : String(pathname);
  const withSlash = raw.startsWith('/') ? raw : `/${raw}`;
  const segments = withSlash.split('/').filter(Boolean);
  if (segments.length === 0 || !getLocaleFromPath(withSlash)) return withSlash;
  const rest = segments.slice(1);
  return rest.length ? `/${rest.join('/')}` : '/';
}

/**
 * Pathname'e dil oneki yazar (varsa eskisini degistirir):
 * '/tr/logs/settings'+'en' -> '/en/logs/settings'; '/logs'+'en' -> '/en/logs';
 * '/'+'en' -> '/en'; '/tr'+'en' -> '/en'. Gecersiz onek route suffix'i sayilir
 * ('/xx/logs'+'en' -> '/en/xx/logs'). Gecersiz kodda pathname aynen doner.
 * Trailing slash kok disinda korunur ('/tr/logs/' -> '/en/logs/').
 */
export function withLocalePrefix(pathname, code) {
  const loc = normalizeLocale(code);
  if (!loc) return pathname;
  const raw = pathname == null || pathname === '' ? '/' : String(pathname);
  const stripped = stripLocalePrefix(raw);
  if (stripped === '/') return `/${loc}`;
  const trailing = raw.endsWith('/') ? '/' : '';
  return `/${loc}${stripped}${trailing}`;
}

function currentPathname() {
  try { return globalThis.location?.pathname ?? null; } catch { return null; }
}

/**
 * Secilen dili URL onekine yansitir (pushState; replace istenirse replaceState),
 * suffix/search/hash korunur, sayfa yenilenmez. Browser-benzeri global yoksa
 * (node testleri) no-op -> null. URL zaten dogru onekteyse hicbir sey yapmaz.
 * pushState sonrasi popstate dispatch edilir; router + LocaleContext senkron olur.
 */
export function syncUrlLocalePrefix(code, { replace = false } = {}) {
  const loc = normalizeLocale(code);
  if (!loc) return null;
  let location;
  let history;
  try { location = globalThis.location; history = globalThis.history; } catch { return null; }
  if (!location || !history || typeof history.pushState !== 'function') return null;
  const pathname = location.pathname || '/';
  const nextPath = withLocalePrefix(pathname, loc);
  if (nextPath === pathname) return nextPath;
  const url = `${nextPath}${location.search || ''}${location.hash || ''}`;
  try {
    if (replace) history.replaceState(null, '', url);
    else history.pushState(null, '', url);
  } catch { return null; }
  try {
    const event = typeof globalThis.PopStateEvent === 'function'
      ? new PopStateEvent('popstate', { state: null })
      : new Event('popstate');
    globalThis.dispatchEvent?.(event);
  } catch { /* olay firlatilamazsa URL yine de guncel; router bir sonraki navigasyonda senkron olur */ }
  return nextPath;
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

const initialPathLocale = getLocaleFromPath(currentPathname());
let currentLocale = detectLocale({
  path: currentPathname(),
  stored: readStored(),
  navigatorLanguage: globalThis.navigator?.language ?? null,
});
// URL öneki açık bir seçimdir: bare yüzeylere (örn. 401 sonrasi '/') taşinabilmesi
// için stored'a da yazilir. Öneksiz boot'ta zincir aynen eskisi gibi calisir.
if (initialPathLocale) writeStored(initialPathLocale);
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
  // Panel içi dil değişimi URL öneğini de günceller (suffix korunur, reload yok).
  // Browser globali yoksa (node) syncUrlLocalePrefix no-op'tur.
  syncUrlLocalePrefix(next);
  if (!isLocaleLoaded(next)) void loadLocale(next);
  return true;
}

/** Acik tercihi kaldirir;-zincir navigator'a duser (bot /language sifirla semantigi). */
export function resetLocale() {
  writeStored(null);
  currentLocale = detectLocale({
    path: currentPathname(),
    stored: null,
    navigatorLanguage: globalThis.navigator?.language ?? null,
  });
  notify();
  syncUrlLocalePrefix(currentLocale);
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
