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

const LEVEL_REWARD_KEYS = [
  'settings.category.seviye',
  'settings.levelrewards.desc',
  'settings.levelrewards.empty',
  'settings.levelrewards.level_label',
  'settings.levelrewards.role_label',
  'settings.levelrewards.role_select',
  'settings.levelrewards.add_row',
  'settings.levelrewards.remove_row',
  'settings.levelrewards.save',
  'settings.levelrewards.saved',
  'settings.levelrewards.save_failed',
  'settings.levelrewards.load_failed',
  'settings.levelrewards.level_range',
  'settings.levelrewards.duplicate_level',
  'settings.levelrewards.role_missing',
  'settings.levelrewards.level_value',
  'settings.levelrewards.mode_label',
  'settings.levelrewards.mode_stack',
  'settings.levelrewards.mode_sequential',
];

test('level-reward keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of LEVEL_REWARD_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage wires the seviye rewards editor to the level-rewards API', () => {
  assert.match(settingsPageSource, /id: 'seviye'/);
  assert.match(settingsPageSource, /settings\.category\.seviye/);
  assert.match(settingsPageSource, /\/level-rewards\/\$\{activeGuildId\}/);
  assert.match(settingsPageSource, /axios\.put\(`\$\{API_BASE_URL\}\/level-rewards\/\$\{activeGuildId\}`/);
  assert.match(settingsPageSource, /handleAddLevelRewardRow/);
  assert.match(settingsPageSource, /handleRemoveLevelRewardRow/);
  assert.match(settingsPageSource, /handleLevelRewardsSave/);
  assert.match(settingsPageSource, /min="1" max="100"/);
});

test('SettingsPage wires the reward-mode select into load and save', () => {
  assert.match(settingsPageSource, /levelRewardMode/);
  assert.match(settingsPageSource, /id="levelreward-mode"/);
  assert.match(settingsPageSource, /settings\.levelrewards\.mode_label/);
  assert.match(settingsPageSource, /value="stack"/);
  assert.match(settingsPageSource, /value="sequential"/);
  assert.match(settingsPageSource, /setLevelRewardMode\(res\.data\.mode === 'sequential' \? 'sequential' : 'stack'\)/);
  assert.match(settingsPageSource, /mode: levelRewardMode/);
});
