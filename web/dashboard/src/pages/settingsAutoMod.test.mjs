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

const AUTOMOD_KEYS = [
  'settings.automod.title', 'settings.automod.desc', 'settings.automod.hint',
  'settings.automod.rule_antispam', 'settings.automod.rule_antimention',
  'settings.automod.rule_anticaps', 'settings.automod.rule_antiduplicate',
  'settings.automod.rule_antilink', 'settings.automod.rule_antiprofanity',
  'settings.automod.rule_antizalgo', 'settings.automod.threshold',
  'settings.automod.window_seconds', 'settings.automod.timeout_minutes',
  'settings.automod.punishment', 'settings.automod.action_delete',
  'settings.automod.action_warn', 'settings.automod.action_timeout',
  'settings.automod.action_kick', 'settings.automod.whitelist',
  'settings.automod.whitelist_placeholder', 'settings.automod.whitelist_hint',
  'settings.automod.log_channel', 'settings.automod.log_channel_none',
  'settings.automod.ignored_role', 'settings.automod.ignored_role_none',
  'settings.automod.discord_only_note', 'settings.automod.save',
  'settings.automod.save_hint', 'settings.automod.saved',
  'settings.automod.save_failed', 'settings.automod.load_failed',
  'settings.automod.read_only', 'settings.automod.not_loaded',
  'settings.automod.limits_invalid', 'settings.automod.timeout_zero_hint',
  'settings.automod.rule_timeout_legacy_hint',
];

test('automod keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of AUTOMOD_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage wires the AutoMod section to the automod settings API', () => {
  assert.match(settingsPageSource, /settings\.automod\.title/);
  assert.match(settingsPageSource, /\/settings\/automod\/\$\{activeGuildId\}/);
  assert.match(settingsPageSource, /axios\.put\(`\$\{API_BASE_URL\}\/settings\/automod\/\$\{activeGuildId\}`/);
  assert.match(settingsPageSource, /handleAutoModSave/);
  assert.match(settingsPageSource, /handleAutoModRuleChange/);
  assert.match(settingsPageSource, /handleAutoModPunishmentChange/);
  assert.match(settingsPageSource, /settings-automod-whitelist/);
  assert.match(settingsPageSource, /settings-automod-log-channel/);
  assert.match(settingsPageSource, /settings-automod-ignored-role/);
  // flow13 P23: timeout-0 hint, legacy rule-timeout mark, stored flags.
  assert.match(settingsPageSource, /settings\.automod\.timeout_zero_hint/);
  assert.match(settingsPageSource, /settings\.automod\.rule_timeout_legacy_hint/);
  assert.match(settingsPageSource, /punishment_stored/);
  assert.match(settingsPageSource, /autoModPunishmentStored/);
});
