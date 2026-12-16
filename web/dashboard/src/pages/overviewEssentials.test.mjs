import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { summarizeEssentials, countLogChannels, ESSENTIAL_LINKS } from '../utils/overviewEssentials.js';
import overviewTr from '../i18n/locales/tr/overview.js';
import overviewEn from '../i18n/locales/en/overview.js';
import overviewDe from '../i18n/locales/de/overview.js';
import overviewFr from '../i18n/locales/fr/overview.js';
import overviewEs from '../i18n/locales/es/overview.js';

const here = dirname(fileURLToPath(import.meta.url));
const overviewSource = readFileSync(join(here, 'OverviewPage.jsx'), 'utf8');

const ESSENTIAL_KEYS = [
  'overview.essentials.title',
  'overview.essentials.subtitle',
  'overview.essentials.all_set',
  'overview.essentials.status_not_set',
  'overview.essentials.status_unknown',
  'overview.essentials.welcome_set_channel',
  'overview.essentials.welcome_set_auto',
  'overview.essentials.logs_count',
  'overview.essentials.language_value',
  'overview.essentials.language_default',
];

const FIRST_GLANCE_KEYS = [
  'overview.first_glance.aria',
  'overview.first_glance.checking',
  'overview.first_glance.ready',
  'overview.first_glance.missing_one',
  'overview.first_glance.missing_many',
  'overview.first_glance.unverified_welcome',
  'overview.first_glance.item_log_channels',
  'overview.first_glance.item_language',
  'overview.first_glance.item_welcome',
  'overview.first_glance.action_log_channels',
  'overview.first_glance.action_language',
  'overview.first_glance.action_welcome',
  'overview.first_glance.action_check_welcome',
  'overview.first_glance.action_recent_activity',
  'overview.first_glance.action_flows',
];

test('log channel count ignores null/empty channel values', () => {
  assert.equal(countLogChannels({ msg_channel: '111', ses_channel: null, mod_channel: '', ticket_channel: '222' }), 2);
  assert.equal(countLogChannels({}), 0);
  assert.equal(countLogChannels(undefined), 0);
});

test('summarizeEssentials: all set only when welcome enabled, logs exist, language chosen', () => {
  const all = summarizeEssentials({
    channels: { msg_channel: '111' },
    language: 'tr',
    welcome: { enabled: true, channel_id: '999' },
  });
  assert.deepEqual(all, {
    logChannelCount: 1,
    logChannelsConfigured: true,
    welcomeSet: true,
    welcomeChannelId: '999',
    languageCode: 'tr',
    languageSet: true,
    allSet: true,
  });
});

test('summarizeEssentials: welcome disabled / auto channel / unverified welcome', () => {
  const off = summarizeEssentials({ channels: { m: '1' }, language: 'en', welcome: { enabled: false, channel_id: '9' } });
  assert.equal(off.welcomeSet, false);
  assert.equal(off.allSet, false);

  const auto = summarizeEssentials({ channels: { m: '1' }, language: 'en', welcome: { enabled: true, channel_id: '' } });
  assert.equal(auto.welcomeSet, true);
  assert.equal(auto.welcomeChannelId, '');
  assert.equal(auto.allSet, true);

  const unknown = summarizeEssentials({ channels: { m: '1' }, language: 'en', welcome: null });
  assert.equal(unknown.welcomeSet, null);
  assert.equal(unknown.allSet, false);
});

test('summarizeEssentials: missing logs or language is not all-set', () => {
  assert.equal(summarizeEssentials({ channels: {}, language: 'de', welcome: { enabled: true } }).allSet, false);
  assert.equal(summarizeEssentials({ channels: { m: '1' }, language: '', welcome: { enabled: true } }).allSet, false);
  assert.equal(summarizeEssentials({ channels: { m: '1' }, language: null, welcome: { enabled: true } }).languageSet, false);
});

test('essential deep links point at the exact SettingsPage anchors', () => {
  assert.deepEqual(ESSENTIAL_LINKS, {
    welcome: '/logs/settings#settings-section-welcome',
    language: '/logs/settings#settings-section-language',
    logs: '/logs/settings#settings-section-log-switches',
  });
});

test('OverviewPage wiring: essentials rows, statuses, links, compact all-set state', () => {
  assert.match(overviewSource, /summarizeEssentials\(\{/);
  assert.match(overviewSource, /channels,\s*\n?\s*language: res\.data\?\.language,\s*\n?\s*welcome: welcomeRes \? welcomeRes\.data : null/);
  assert.match(overviewSource, /to: ESSENTIAL_LINKS\.logs, status: logStatus/);
  assert.match(overviewSource, /to: ESSENTIAL_LINKS\.language, status: languageStatus/);
  assert.match(overviewSource, /to: ESSENTIAL_LINKS\.welcome, status: welcomeStatus/);
  assert.match(overviewSource, /overview\.essentials\.logs_count/);
  assert.match(overviewSource, /overview\.essentials\.language_value/);
  assert.match(overviewSource, /overview\.essentials\.welcome_set_channel/);
  assert.match(overviewSource, /setup\?\.allSet \? \(/);
  assert.match(overviewSource, /overview\.essentials\.all_set/);
  assert.ok(!overviewSource.includes("key: 'welcome', done: setup.welcomeSet ?? null, to: '/logs/settings'"), 'welcome must not link to bare /logs/settings');
  assert.ok(!overviewSource.includes("key: 'language', done: setup.languageSet, to: '/logs/settings'"), 'language must not link to bare /logs/settings');
});

test('essentials locale keys exist in all five locales', () => {
  const locales = { tr: overviewTr, en: overviewEn, de: overviewDe, fr: overviewFr, es: overviewEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of ESSENTIAL_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('first-glance locale keys exist in all five locales with matching placeholders', () => {
  const locales = { tr: overviewTr, en: overviewEn, de: overviewDe, fr: overviewFr, es: overviewEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of FIRST_GLANCE_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
    assert.match(bundle['overview.first_glance.missing_one'], /\{item\}/, `${loc}: missing_one placeholder`);
    assert.match(bundle['overview.first_glance.missing_many'], /\{count\}/, `${loc}: missing_many count`);
    assert.match(bundle['overview.first_glance.missing_many'], /\{items\}/, `${loc}: missing_many items`);
  }
});

test('first-glance layer: status sentence before details, one primary action', () => {
  // Status + action render right after the header, before the essentials
  // card and the stats ledger (hierarchy: status, next action, details).
  const glanceIdx = overviewSource.indexOf("{firstGlanceStatus}");
  const essentialsIdx = overviewSource.indexOf("setup?.allSet ? (");
  const ledgerIdx = overviewSource.indexOf("overview.summary_aria");
  assert.ok(glanceIdx > 0, 'status sentence rendered');
  assert.ok(glanceIdx < essentialsIdx, 'first-glance status precedes essentials card');
  assert.ok(glanceIdx < ledgerIdx, 'first-glance status precedes stats ledger');
  assert.match(overviewSource, /overview\.first_glance\.ready/);
  assert.match(overviewSource, /overview\.first_glance\.missing_one/);
  assert.match(overviewSource, /overview\.first_glance\.missing_many/);
  assert.match(overviewSource, /overview\.first_glance\.unverified_welcome/);
  assert.match(overviewSource, /overview\.first_glance\.checking/);
  // Derived only from already-loaded data: verifiably missing = done === false.
  assert.match(overviewSource, /setupItems\.filter\(\(item\) => item\.done === false\)/);
  assert.match(overviewSource, /new Intl\.ListFormat\(locale/);
  // Primary action: first missing essential's exact Settings anchor.
  assert.match(overviewSource, /firstMissingEssential\.to/);
  assert.match(overviewSource, /overview\.first_glance\.action_\$\{firstMissingEssential\.key\}/);
  // Nothing missing (allSet): strongest on-page card, else Flows.
  assert.match(overviewSource, /to: '#overview-recent-activity', labelKey: 'overview\.first_glance\.action_recent_activity'/);
  assert.match(overviewSource, /id="overview-recent-activity"/);
  assert.match(overviewSource, /stats\?\.recent_logs\?\.length/);
  assert.match(overviewSource, /to: '\/flows', labelKey: 'overview\.first_glance\.action_flows'/);
  // Unverified welcome (no verifiable missing, not allSet): honest check action.
  assert.match(overviewSource, /to: ESSENTIAL_LINKS\.welcome, labelKey: 'overview\.first_glance\.action_check_welcome'/);
  // No new fetch introduced by the first-glance layer.
  assert.equal((overviewSource.match(/axios\.get/g) || []).length, 3, 'still only the three pre-existing GETs (stats, settings, welcome)');
});
