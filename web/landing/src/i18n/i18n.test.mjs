import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  LOCALES, SUPPORTED_LOCALES, DEFAULT_LOCALE,
  normalizeLocale, parseLocaleFromPath, detectLocale, buildPathForLocale, t,
} from './i18n.js';
import en from './locales/en.js';
import tr from './locales/tr.js';
import de from './locales/de.js';
import fr from './locales/fr.js';
import es from './locales/es.js';

const placeholders = (s) => [...String(s).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

const ALL = { en, tr, de, fr, es };

test('all five locales: key parity (exact sets, non-empty, placeholder parity)', () => {
  assert.deepEqual(SUPPORTED_LOCALES, ['en', 'tr', 'de', 'fr', 'es']);
  assert.deepEqual(Object.keys(LOCALES).sort(), Object.keys(ALL).sort());
  for (const [code, dict] of Object.entries(ALL)) {
    assert.equal(LOCALES[code], dict);
    assert.deepEqual(Object.keys(dict).sort(), Object.keys(en).sort(), `${code} key set differs from en`);
    for (const [key, value] of Object.entries(en)) {
      assert.ok(String(value).trim().length > 0, `${key} en empty`);
      assert.ok(String(dict[key]).trim().length > 0, `${key} ${code} empty`);
      assert.deepEqual(placeholders(dict[key]), placeholders(value), `${key} ${code} placeholders differ`);
    }
  }
});

test('meta keys exist in all locales (title/description sync)', () => {
  for (const [code, dict] of Object.entries(ALL)) {
    assert.ok(dict['meta.title']?.includes('Kumiho Bot'), `${code} meta.title`);
    assert.ok(dict['meta.description']?.length > 20, `${code} meta.description`);
  }
});

test('de/fr/es are real dicts; en fallback only for unknown locale / missing key', () => {
  assert.equal(normalizeLocale('de'), 'de');
  assert.equal(normalizeLocale('de-DE'), 'de');
  assert.equal(normalizeLocale('fr-FR'), 'fr');
  assert.equal(normalizeLocale('es-ES'), 'es');
  assert.equal(normalizeLocale('fr'), 'fr');
  assert.equal(normalizeLocale('es'), 'es');
  assert.equal(normalizeLocale('xx'), null);
  assert.equal(normalizeLocale(null), null);
  assert.equal(t('nav.home', {}, 'de'), de['nav.home']);
  assert.equal(t('nav.home', {}, 'fr'), fr['nav.home']);
  assert.equal(t('nav.home', {}, 'es'), es['nav.home']);
  // Unsupported locale still resolves through en (future missing-key fallback).
  assert.equal(t('nav.home', {}, 'xx'), en['nav.home']);
  assert.equal(t('missing.key', {}, 'de'), 'missing.key');
  assert.equal(t('missing.key', {}, 'tr'), 'missing.key');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'en'), 'Level 12 • Rank #3');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'tr'), 'Seviye 12 • Sıralama #3');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'de'), 'Level 12 • Rang #3');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'fr'), 'Niveau 12 • Rang #3');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'es'), 'Nivel 12 • Rango #3');
  assert.equal(DEFAULT_LOCALE, 'en');
});

test('path parse: /tr /en /de /fr /es prefixes, bare and non-locale paths', () => {
  assert.deepEqual(parseLocaleFromPath('/tr'), { segment: 'tr', locale: 'tr', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/tr/'), { segment: 'tr', locale: 'tr', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/en/features'), { segment: 'en', locale: 'en', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/de'), { segment: 'de', locale: 'de', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/fr/x'), { segment: 'fr', locale: 'fr', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/es'), { segment: 'es', locale: 'es', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/es/features'), { segment: 'es', locale: 'es', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/'), { segment: null, locale: null, hasPrefix: false });
  assert.deepEqual(parseLocaleFromPath('/features'), { segment: null, locale: null, hasPrefix: false });
  assert.deepEqual(parseLocaleFromPath(''), { segment: null, locale: null, hasPrefix: false });
});

test('detect: path prefix wins over stored; stored only for bare paths', () => {
  assert.equal(detectLocale({ pathname: '/tr', stored: 'en' }), 'tr');
  assert.equal(detectLocale({ pathname: '/en', stored: 'tr' }), 'en');
  assert.equal(detectLocale({ pathname: '/de', stored: 'tr' }), 'de');
  assert.equal(detectLocale({ pathname: '/fr', stored: 'en' }), 'fr');
  assert.equal(detectLocale({ pathname: '/es', stored: 'fr' }), 'es');
  assert.equal(detectLocale({ pathname: '/', stored: 'tr' }), 'tr');
  assert.equal(detectLocale({ pathname: '/', stored: 'de' }), 'de');
  assert.equal(detectLocale({ pathname: '/', stored: 'fr-FR' }), 'fr');
  assert.equal(detectLocale({ pathname: '/', stored: 'es-ES' }), 'es');
  assert.equal(detectLocale({ pathname: '/', stored: null }), 'en');
  assert.equal(detectLocale({ pathname: '/', stored: 'xx' }), 'en');
  assert.equal(detectLocale({ pathname: null, stored: 'tr-TR' }), 'tr');
  assert.equal(detectLocale({}), 'en');
});

test('buildPathForLocale swaps/prepends the locale segment', () => {
  assert.equal(buildPathForLocale('/', 'tr'), '/tr');
  assert.equal(buildPathForLocale('/', 'de'), '/de');
  assert.equal(buildPathForLocale('/tr', 'en'), '/en');
  assert.equal(buildPathForLocale('/de/foo', 'tr'), '/tr/foo');
  assert.equal(buildPathForLocale('/de/foo', 'fr'), '/fr/foo');
  assert.equal(buildPathForLocale('/fr/foo', 'es'), '/es/foo');
  assert.equal(buildPathForLocale('/features', 'es'), '/es/features');
  assert.equal(buildPathForLocale('/features', 'tr'), '/tr/features');
  assert.equal(buildPathForLocale('/tr/features', 'tr'), '/tr/features');
});
