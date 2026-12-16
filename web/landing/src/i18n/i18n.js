// Landing i18n — small sync singleton mirroring the dashboard patterns
// (web/dashboard/src/i18n/i18n.js) at landing scale. No package, no async
// loading: the landing is one page, so en + tr both ship sync.
//
// Fallback contract:
// - Offered locales: en (default) and tr (full translation).
// - de / fr / es are recognized *path* segments but have no landing
//   translation yet, so they deliberately fall back to en. Do NOT add
//   machine-faked de/fr/es dicts; add a real dict here + in LOCALES when
//   a human translation lands.
// - t(key): active locale -> en -> the key itself (never blank).
//
// Path contract:
// - /tr and /en (and /de, /fr, /es -> en) select the language from the
//   first path segment. Bare / (or any non-locale first segment) falls
//   back to the stored choice, then en.
// - The stored choice (localStorage) is ONLY a fallback for prefix-less
//   paths; a path prefix always wins over storage.
// - Host note: a static host must serve index.html for /tr, /en, /de ...
//   (SPA fallback, as vite dev/preview do). The app itself never 404s on
//   a locale path: unknown/de/fr/es prefixes render the landing in en.

import en from './locales/en.js';
import tr from './locales/tr.js';

export const LOCALES = { en, tr };
export const SUPPORTED_LOCALES = ['en', 'tr'];
export const DEFAULT_LOCALE = 'en';
export const LANGUAGE_STORAGE_KEY = 'kumiho_landing_locale';
// Path segments recognized as locale prefixes. de/fr/es resolve to en
// (see FALLBACK_LOCALE_BY_SEGMENT) until real translations exist.
export const PATH_LOCALE_SEGMENTS = ['en', 'tr', 'de', 'fr', 'es'];
const FALLBACK_LOCALE_BY_SEGMENT = { de: 'en', fr: 'en', es: 'en' };

/** 'tr-TR' -> 'tr'; de/fr/es/unsupported -> resolved offered locale or null. */
export function normalizeLocale(raw) {
  if (raw == null) return null;
  const code = String(raw).trim().toLowerCase().replace('_', '-').split('-')[0].trim();
  if (SUPPORTED_LOCALES.includes(code)) return code;
  if (code in FALLBACK_LOCALE_BY_SEGMENT) return FALLBACK_LOCALE_BY_SEGMENT[code];
  return null;
}

/**
 * Parse a pathname's first segment as a locale prefix.
 * Returns { segment, locale, hasPrefix }: bare '/' and non-locale first
 * segments -> { segment: null, locale: null, hasPrefix: false }.
 * '/de/...' -> { segment: 'de', locale: 'en', hasPrefix: true }.
 */
export function parseLocaleFromPath(pathname) {
  const first = String(pathname ?? '').split('/').filter(Boolean)[0] ?? null;
  if (!first) return { segment: null, locale: null, hasPrefix: false };
  const segment = first.toLowerCase();
  if (!PATH_LOCALE_SEGMENTS.includes(segment)) {
    return { segment: null, locale: null, hasPrefix: false };
  }
  return { segment, locale: normalizeLocale(segment) ?? DEFAULT_LOCALE, hasPrefix: true };
}

/** Path prefix wins (incl. de/fr/es -> en) > stored > en. Pure/testable. */
export function detectLocale({ pathname = null, stored = null } = {}) {
  const fromPath = parseLocaleFromPath(pathname);
  if (fromPath.hasPrefix) return fromPath.locale;
  return normalizeLocale(stored) ?? DEFAULT_LOCALE;
}

/** '/features' + 'tr' -> '/tr/features'; '/de/x?y=1#z' handled by caller parts. */
export function buildPathForLocale(pathname, code) {
  const locale = normalizeLocale(code) ?? DEFAULT_LOCALE;
  const parts = String(pathname ?? '/').split('/').filter(Boolean);
  const first = parts[0]?.toLowerCase();
  const rest = first && PATH_LOCALE_SEGMENTS.includes(first) ? parts.slice(1) : parts;
  return `/${locale}${rest.length ? `/${rest.join('/')}` : ''}`;
}

function readStored() {
  try { return globalThis.localStorage?.getItem(LANGUAGE_STORAGE_KEY) ?? null; } catch { return null; }
}
function writeStored(code) {
  try {
    if (code) globalThis.localStorage?.setItem(LANGUAGE_STORAGE_KEY, code);
  } catch { /* storage unavailable (private mode etc.) — path still works */ }
}

const listeners = new Set();
let currentLocale = detectLocale({
  pathname: globalThis.location?.pathname ?? null,
  stored: readStored(),
});
let localeSnapshot = currentLocale;

function notify() {
  localeSnapshot = currentLocale;
  listeners.forEach((fn) => fn(currentLocale));
}

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
export function getLocale() { return currentLocale; }
export function getLocaleSnapshot() { return localeSnapshot; }

/** t('a.b', {x}) with "{x}" interpolation; fallback active -> en -> key. */
export function t(key, params = {}, locale = currentLocale) {
  const resolved = normalizeLocale(locale) ?? DEFAULT_LOCALE;
  const raw = LOCALES[resolved]?.[key] ?? LOCALES[DEFAULT_LOCALE]?.[key] ?? key;
  return String(raw).replace(/\{(\w+)\}/g, (_, name) =>
    params[name] != null ? String(params[name]) : `{${name}}`);
}

/** html lang + <title>/meta description follow the locale. og:* tags are
 *  intentionally left unchanged (social cards stay on the static index.html values). */
export function applyLocaleToDocument(code = currentLocale) {
  const doc = globalThis.document;
  if (!doc) return;
  const locale = normalizeLocale(code) ?? DEFAULT_LOCALE;
  doc.documentElement.lang = locale;
  doc.title = t('meta.title', {}, locale);
  doc.querySelector('meta[name="title"]')?.setAttribute('content', t('meta.title', {}, locale));
  doc.querySelector('meta[name="description"]')?.setAttribute('content', t('meta.description', {}, locale));
}

/**
 * Switch locale: stores the choice, optionally pushes the locale path via
 * the History API (no reload), updates the document, notifies listeners.
 */
export function setLocale(code, { pushHistory = false } = {}) {
  const locale = normalizeLocale(code) ?? DEFAULT_LOCALE;
  currentLocale = locale;
  writeStored(locale);
  if (pushHistory && globalThis.history && globalThis.location) {
    const { pathname, search, hash } = globalThis.location;
    // Bare '/' (no prefix) going to en may stay '/', but explicit is fine
    // too. Keep non-en as '/tr'; en from '/tr' becomes '/' so the canonical
    // bare URL stays clean, matching detectLocale's stored fallback.
    const next = locale === DEFAULT_LOCALE && !parseLocaleFromPath(pathname).hasPrefix
      ? pathname
      : buildPathForLocale(pathname, locale);
    if (next !== pathname) globalThis.history.pushState(null, '', `${next}${search}${hash}`);
  }
  applyLocaleToDocument(locale);
  notify();
  return locale;
}

/** Re-derive from the URL (popstate). Path prefix wins over stored. */
export function setLocaleFromPath(pathname) {
  if (!parseLocaleFromPath(pathname).hasPrefix) return currentLocale;
  const locale = detectLocale({ pathname, stored: readStored() });
  if (locale !== currentLocale) {
    currentLocale = locale;
    applyLocaleToDocument(locale);
    notify();
  }
  return currentLocale;
}

// Initial document sync (lang/title/meta) for the detected locale.
applyLocaleToDocument(currentLocale);
