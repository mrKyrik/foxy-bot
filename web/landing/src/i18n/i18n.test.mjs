import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  LOCALES, SUPPORTED_LOCALES, DEFAULT_LOCALE,
  normalizeLocale, parseLocaleFromPath, detectLocale, buildPathForLocale, t,
} from './i18n.js';
import en from './locales/en.js';
import tr from './locales/tr.js';

const placeholders = (s) => [...String(s).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

test('en/tr key parity (exact sets, non-empty, placeholder parity)', () => {
  assert.deepEqual(Object.keys(tr).sort(), Object.keys(en).sort());
  for (const [key, value] of Object.entries(en)) {
    assert.ok(String(value).trim().length > 0, `${key} en empty`);
    assert.ok(String(tr[key]).trim().length > 0, `${key} tr empty`);
    assert.deepEqual(placeholders(tr[key]), placeholders(value), `${key} placeholders differ`);
  }
  assert.deepEqual(SUPPORTED_LOCALES, ['en', 'tr']);
  assert.equal(LOCALES.en, en);
  assert.equal(LOCALES.tr, tr);
});

test('meta keys exist in both locales (title/description sync)', () => {
  for (const dict of [en, tr]) {
    assert.ok(dict['meta.title']?.includes('Kumiho Bot'));
    assert.ok(dict['meta.description']?.length > 20);
  }
});

test('fallback: de/fr/es resolve to en, never a faked dict', () => {
  assert.equal(normalizeLocale('de'), 'en');
  assert.equal(normalizeLocale('fr-FR'), 'en');
  assert.equal(normalizeLocale('es-ES'), 'en');
  assert.equal(normalizeLocale('xx'), null);
  assert.equal(normalizeLocale(null), null);
  assert.equal(t('nav.home', {}, 'de'), en['nav.home']);
  assert.equal(t('nav.home', {}, 'fr'), en['nav.home']);
  assert.equal(t('missing.key', {}, 'tr'), 'missing.key');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'en'), 'Level 12 • Rank #3');
  assert.equal(t('commands.rank.level', { level: 12, rank: 3 }, 'tr'), 'Seviye 12 • Sıralama #3');
  assert.equal(DEFAULT_LOCALE, 'en');
});

test('path parse: /tr /en /de prefixes, bare and non-locale paths', () => {
  assert.deepEqual(parseLocaleFromPath('/tr'), { segment: 'tr', locale: 'tr', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/tr/'), { segment: 'tr', locale: 'tr', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/en/features'), { segment: 'en', locale: 'en', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/de'), { segment: 'de', locale: 'en', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/fr/x'), { segment: 'fr', locale: 'en', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/es'), { segment: 'es', locale: 'en', hasPrefix: true });
  assert.deepEqual(parseLocaleFromPath('/'), { segment: null, locale: null, hasPrefix: false });
  assert.deepEqual(parseLocaleFromPath('/features'), { segment: null, locale: null, hasPrefix: false });
  assert.deepEqual(parseLocaleFromPath(''), { segment: null, locale: null, hasPrefix: false });
});

test('detect: path prefix wins over stored; stored only for bare paths', () => {
  assert.equal(detectLocale({ pathname: '/tr', stored: 'en' }), 'tr');
  assert.equal(detectLocale({ pathname: '/en', stored: 'tr' }), 'en');
  assert.equal(detectLocale({ pathname: '/de', stored: 'tr' }), 'en');
  assert.equal(detectLocale({ pathname: '/', stored: 'tr' }), 'tr');
  assert.equal(detectLocale({ pathname: '/', stored: null }), 'en');
  assert.equal(detectLocale({ pathname: '/', stored: 'de' }), 'en');
  assert.equal(detectLocale({ pathname: null, stored: 'tr-TR' }), 'tr');
  assert.equal(detectLocale({}), 'en');
});

test('buildPathForLocale swaps/prepends the locale segment', () => {
  assert.equal(buildPathForLocale('/', 'tr'), '/tr');
  assert.equal(buildPathForLocale('/tr', 'en'), '/en');
  assert.equal(buildPathForLocale('/de/foo', 'tr'), '/tr/foo');
  assert.equal(buildPathForLocale('/features', 'tr'), '/tr/features');
  assert.equal(buildPathForLocale('/tr/features', 'tr'), '/tr/features');
});
