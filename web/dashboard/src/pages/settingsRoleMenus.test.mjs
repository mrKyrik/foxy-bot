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

const ROLE_MENU_KEYS = [
  'settings.role_menus.title',
  'settings.role_menus.desc',
  'settings.role_menus.empty',
  'settings.role_menus.not_loaded',
  'settings.role_menus.load_failed',
  'settings.role_menus.hint',
  'settings.role_menus.mode',
  'settings.role_menus.channel',
  'settings.role_menus.message',
  'settings.role_menus.roles',
];

test('role menu keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of ROLE_MENU_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage wires the read-only role menus section to the API', () => {
  assert.match(settingsPageSource, /settings\.role_menus\.title/);
  assert.match(settingsPageSource, /axios\.get\(`\$\{API_BASE_URL\}\/settings\/role-menus\/\$\{activeGuildId\}`\)/);
  assert.match(settingsPageSource, /setRoleMenus\(Array\.isArray\(res\.data\.menus\) \? res\.data\.menus : \[\]\)/);
  assert.match(settingsPageSource, /settings\.role_menus\.empty/);
  assert.match(settingsPageSource, /settings\.role_menus\.hint/);
  assert.match(settingsPageSource, /settings\.role_menus\.mode/);
  assert.match(settingsPageSource, /settings\.role_menus\.channel/);
  assert.match(settingsPageSource, /settings\.role_menus\.message/);
  assert.match(settingsPageSource, /settings\.role_menus\.roles/);
  assert.match(settingsPageSource, /menu\.menu_mode \|\| menu\.mode/);
  // Read-only by design: no write call against the role-menus endpoint.
  assert.doesNotMatch(settingsPageSource, /axios\.(post|put|delete|patch)\(`\$\{API_BASE_URL\}\/settings\/role-menus\//);
});
