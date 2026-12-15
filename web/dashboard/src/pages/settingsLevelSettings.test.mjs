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

const LEVEL_SETTINGS_KEYS = [
  'settings.levelsettings.title',
  'settings.levelsettings.desc',
  'settings.levelsettings.channel',
  'settings.levelsettings.channel_none',
  'settings.levelsettings.min_xp',
  'settings.levelsettings.max_xp',
  'settings.levelsettings.xp_hint',
  'settings.levelsettings.ignored',
  'settings.levelsettings.ignored_select',
  'settings.levelsettings.add_ignored',
  'settings.levelsettings.remove_row',
  'settings.levelsettings.multipliers',
  'settings.levelsettings.mult_empty',
  'settings.levelsettings.add_multiplier',
  'settings.levelsettings.mult_role',
  'settings.levelsettings.mult_value',
  'settings.levelsettings.save',
  'settings.levelsettings.saved',
  'settings.levelsettings.save_failed',
  'settings.levelsettings.load_failed',
  'settings.levelsettings.not_loaded',
  'settings.levelsettings.xp_range',
  'settings.levelsettings.mult_invalid',
  'settings.levelsettings.mult_role_missing',
  'settings.levelsettings.mult_duplicate',
];

test('level-settings keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of LEVEL_SETTINGS_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
    // Placeholder parity for the one interpolated key.
    assert.match(bundle['settings.levelsettings.mult_duplicate'], /\{role\}/, `${loc}: mult_duplicate placeholder`);
  }
});

test('SettingsPage wires the seviye settings editor to the level-settings API', () => {
  assert.match(settingsPageSource, /settings\.levelsettings\.title/);
  assert.match(settingsPageSource, /\/level-settings\/\$\{activeGuildId\}/);
  assert.match(settingsPageSource, /axios\.put\(`\$\{API_BASE_URL\}\/level-settings\/\$\{activeGuildId\}`/);
  assert.match(settingsPageSource, /handleLevelSettingsSave/);
  assert.match(settingsPageSource, /handleAddLevelIgnored/);
  assert.match(settingsPageSource, /handleAddLevelMultiplier/);
});
