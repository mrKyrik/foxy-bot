import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  SUPPORTED_LOCALES, LANGUAGE_NAMES, normalizeLocale, detectLocale,
  getLocale, setLocale, resetLocale, t,
} from './i18n.js';

test('normalizeLocale: bolge kodu ve buyuk harf indirgenir', () => {
  assert.equal(normalizeLocale('tr-TR'), 'tr');
  assert.equal(normalizeLocale('EN_us'), 'en');
  assert.equal(normalizeLocale(' de '), 'de');
  assert.equal(normalizeLocale('fr-FR'), 'fr');
});

test('normalizeLocale: desteklenmeyen/bos -> null (zincirde sonraki halka)', () => {
  assert.equal(normalizeLocale('es'), null);
  assert.equal(normalizeLocale(''), null);
  assert.equal(normalizeLocale(null), null);
  assert.equal(normalizeLocale(undefined), null);
});

test('detectLocale zinciri: stored > navigator > en', () => {
  assert.equal(detectLocale({ stored: 'de', navigatorLanguage: 'tr-TR' }), 'de');
  assert.equal(detectLocale({ stored: 'xx', navigatorLanguage: 'tr-TR' }), 'tr');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'fr-FR' }), 'fr');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'es-ES' }), 'en');
  assert.equal(detectLocale({}), 'en');
});

test('setLocale gecerli kodu kabul, gecersizi reddeder; t() aktif dil + en fallback', () => {
  assert.equal(setLocale('tr'), true);
  assert.equal(getLocale(), 'tr');
  assert.equal(t('settings.language.title'), 'Sunucu Dili');
  assert.equal(setLocale('xx'), false);
  assert.equal(getLocale(), 'tr');
  assert.equal(setLocale('en'), true);
  assert.equal(t('settings.language.title'), 'Server Language');
});

test('t(): eksik anahtarda anahtarin kendisi; {param} interpolasyonu', () => {
  setLocale('de');
  assert.equal(t('settings.language.unsupported_current', { code: 'es' }).includes('es'), true);
  assert.equal(t('yok.boyle.anahtar'), 'yok.boyle.anahtar');
  setLocale('en');
});

test('tum desteklenen dillerde settings anahtarlari eksiksiz + endonym adlar', () => {
  const keys = [
    'settings.language.title', 'settings.language.desc', 'settings.language.panel_note',
    'settings.language.current_default_hint', 'settings.language.unsupported_current',
    'settings.language.save', 'settings.language.save_hint', 'settings.language.saved',
    'settings.language.save_failed', 'settings.language.invalid',
    'settings.language.read_only', 'settings.language.not_loaded',
    'common.loading', 'common.save', 'common.saved',
  ];
  for (const loc of SUPPORTED_LOCALES) {
    setLocale(loc);
    for (const k of keys) assert.notEqual(t(k), k, `${loc}: ${k}`);
    assert.ok(LANGUAGE_NAMES[loc], `${loc} endonym`);
  }
  resetLocale();
});
