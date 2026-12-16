import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import pagesEn from '../i18n/locales/en/pages.js';
import pagesTr from '../i18n/locales/tr/pages.js';
import pagesDe from '../i18n/locales/de/pages.js';
import pagesEs from '../i18n/locales/es/pages.js';
import pagesFr from '../i18n/locales/fr/pages.js';

const here = dirname(fileURLToPath(import.meta.url));
const src = readFileSync(join(here, 'AnalyticsPage.jsx'), 'utf8');
const locales = { en: pagesEn, tr: pagesTr, de: pagesDe, es: pagesEs, fr: pagesFr };

const NEW_KEYS = [
  'pages.analytics.top_channels_subtitle',
  'pages.analytics.top_members_subtitle',
  'pages.analytics.messages_total_note',
];

test('new analytics glance keys exist, non-empty and translated in all five pages locales', () => {
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of NEW_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].trim().length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key} resolves`);
      assert.ok(bundle[key].trim().endsWith('.'), `${loc}: ${key} is a full sentence`);
    }
    // Parity: pages key set identical across locales (new keys included).
    assert.deepEqual(Object.keys(bundle).sort(), Object.keys(pagesEn).sort(), `${loc}: pages key set differs from en`);
  }
});

test('each major block carries one muted plain-word subtitle under its title', () => {
  for (const [titleKey, subKey] of [
    ['top_channels_title', 'top_channels_subtitle'],
    ['top_members_title', 'top_members_subtitle'],
  ]) {
    const titleAt = src.indexOf(`t('pages.analytics.${titleKey}')`);
    const subAt = src.indexOf(`t('pages.analytics.${subKey}')`);
    assert.ok(titleAt > 0 && subAt > titleAt && subAt < titleAt + 300, `${subKey} sits under ${titleKey}`);
    assert.ok(src.includes(`<p style={captionStyle}>{t('pages.analytics.${subKey}')}`), `${subKey} uses the muted caption style`);
  }
  // Page-level purpose subtitle from flow16 is kept, not duplicated.
  assert.match(src, /pages\.analytics\.desc_before/);
  assert.match(src, /pages\.analytics\.desc_after/);
});

test('counts are explained as all-time totals (payload carries absolute totals, no percentages)', () => {
  // The /analytics payload is {channel_id/user_id,total,last_active} only —
  // absolute sums of message_count, no percent/share field — so the page must
  // say totals are not percentages instead of inventing a share suffix.
  assert.ok(!/%|percent/i.test(src.replace(/100%/g, '')), 'no bare percentage rendered');
  const titles = src.match(/title=\{t\('pages\.analytics\.messages_total_note'\)\}/g) || [];
  assert.equal(titles.length, 2, 'both blocks annotate their message counts');
});

test('empty states keep honest copy, strengthened to say what will appear', () => {
  for (const [loc, bundle] of Object.entries(locales)) {
    assert.ok(bundle['pages.analytics.empty_channels'].trim().endsWith('.'), `${loc}: empty_channels sentence`);
    assert.ok(bundle['pages.analytics.empty_members'].trim().endsWith('.'), `${loc}: empty_members sentence`);
  }
  assert.match(pagesEn['pages.analytics.empty_channels'], /will be listed here/);
  assert.match(pagesEn['pages.analytics.empty_members'], /will be listed here/);
  assert.match(src, /pages\.analytics\.empty_channels/);
  assert.match(src, /pages\.analytics\.empty_members/);
});

test('no data/fetch behaviour changed', () => {
  assert.ok(src.includes('/analytics/${activeGuildId}?limit=10'), 'same analytics endpoint and limit');
  assert.ok(src.includes('top_channels'), 'channels payload rendering unchanged');
  assert.ok(src.includes('top_members'), 'members payload rendering unchanged');
});
