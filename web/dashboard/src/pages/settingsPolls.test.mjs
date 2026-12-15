import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import settingsTr from '../i18n/locales/tr/settings.js';
import settingsEn from '../i18n/locales/en/settings.js';
import settingsDe from '../i18n/locales/de/settings.js';
import settingsFr from '../i18n/locales/fr/settings.js';
import settingsEs from '../i18n/locales/es/settings.js';

const here = dirname(fileURLToPath(import.meta.url));
const settingsPageSource = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');

const POLL_KEYS = [
  'settings.polls.title',
  'settings.polls.desc',
  'settings.polls.empty',
  'settings.polls.not_loaded',
  'settings.polls.load_failed',
  'settings.polls.hint',
  'settings.polls.channel',
  'settings.polls.ends_at',
  'settings.polls.votes',
  'settings.polls.end_button',
  'settings.polls.end_confirm',
  'settings.polls.end_queued',
  'settings.polls.end_feature_disabled',
  'settings.polls.end_failed',
];

test('poll keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of POLL_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage wires the polls section to the API', () => {
  assert.match(settingsPageSource, /settings\.polls\.title/);
  assert.match(settingsPageSource, /axios\.get\(`\$\{API_BASE_URL\}\/settings\/polls\/\$\{activeGuildId\}`\)/);
  assert.match(settingsPageSource, /setPolls\(Array\.isArray\(res\.data\.active\)/);
  assert.match(settingsPageSource, /settings\.polls\.empty/);
});

test('SettingsPage wires the write-gated poll end action', () => {
  assert.match(settingsPageSource, /const isReadOnlyPolls = guildPermission !== 'write' && guildPermission !== 'owner';/);
  assert.match(settingsPageSource, /\{!isReadOnlyPolls && poll\.live !== false && \(/);
  assert.match(settingsPageSource, /pollEndConfirmId === String\(poll\.message_id\)/);
  assert.match(settingsPageSource, /settings\.polls\.end_confirm/);
  assert.match(settingsPageSource, /settings\.polls\.end_button/);
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/polls\/\$\{activeGuildId\}\/end`, \{ message_id: messageId \}\)/);
  assert.match(settingsPageSource, /handlePollEnd/);
  assert.match(settingsPageSource, /settings\.polls\.end_queued/);
  assert.match(settingsPageSource, /fetchPollsList\(\);/);
  assert.match(settingsPageSource, /settings\.polls\.end_feature_disabled/);
  assert.match(settingsPageSource, /getRequestError\(err, t\('settings\.polls\.end_failed'\)\)/);
});
