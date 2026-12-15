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

const GIVEAWAY_KEYS = [
  'settings.giveaways.title',
  'settings.giveaways.desc',
  'settings.giveaways.empty',
  'settings.giveaways.not_loaded',
  'settings.giveaways.load_failed',
  'settings.giveaways.hint',
  'settings.giveaways.channel',
  'settings.giveaways.ends_at',
  'settings.giveaways.winners',
  'settings.giveaways.history_title',
  'settings.giveaways.history_empty',
  'settings.giveaways.history_ended_at',
  'settings.giveaways.history_winners',
  'settings.giveaways.history_no_winners',
  'settings.giveaways.start_title',
  'settings.giveaways.start_pick_channel',
  'settings.giveaways.start_prize',
  'settings.giveaways.start_duration_minutes',
  'settings.giveaways.start_button',
  'settings.giveaways.start_success',
  'settings.giveaways.start_failed',
  'settings.giveaways.start_disabled',
  'settings.giveaways.start_invalid_channel',
  'settings.giveaways.start_invalid_prize',
  'settings.giveaways.start_invalid_winners',
  'settings.giveaways.start_invalid_duration',
];

test('giveaway keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of GIVEAWAY_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage wires the giveaways section to the API', () => {
  assert.match(settingsPageSource, /settings\.giveaways\.title/);
  assert.match(settingsPageSource, /axios\.get\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\?include_history=true`\)/);
  assert.match(settingsPageSource, /setGiveaways\(Array\.isArray\(res\.data\.active\)/);
  assert.match(settingsPageSource, /setGiveawayHistory\(\(Array\.isArray\(res\.data\.history\) \? res\.data\.history : \[\]\)\.slice\(0, 20\)\)/);
  assert.match(settingsPageSource, /settings\.giveaways\.empty/);
  assert.match(settingsPageSource, /<details/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_title/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_empty/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_ended_at/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_winners/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_no_winners/);
  assert.match(settingsPageSource, /giveawayHistory\.slice\(0, 20\)/);
  // The only write against the giveaways endpoint is the bot-mediated
  // start POST (gated write/owner in UI, verify_write_access + env gate
  // on the API); cancel/end/reroll stay Discord-only here.
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\/start`/);
  assert.match(settingsPageSource, /duration_minutes: Number\(giveawayStartDurationMinutes\)/);
  assert.match(settingsPageSource, /!isReadOnlyGiveawayStart/);
  assert.match(settingsPageSource, /feature_disabled: 'settings\.giveaways\.start_disabled'/);
  assert.doesNotMatch(settingsPageSource, /axios\.(post|put|delete|patch)\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\/(cancel|end|reroll)/);
});
