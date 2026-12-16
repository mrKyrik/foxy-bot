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
  'settings.role_menus.publish_title',
  'settings.role_menus.publish_pick_channel',
  'settings.role_menus.publish_mode_select',
  'settings.role_menus.publish_mode_buttons',
  'settings.role_menus.publish_no_roles',
  'settings.role_menus.publish_button',
  'settings.role_menus.publish_success',
  'settings.role_menus.publish_disabled',
  'settings.role_menus.publish_invalid_channel',
  'settings.role_menus.publish_invalid_roles',
  'settings.role_menus.publish_invalid_mode',
  'settings.role_menus.publish_failed',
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
});

test('SettingsPage wires the bot-mediated role-menu publish form (write-gated)', () => {
  // Publish POST (queued for the bot; 503 feature_disabled while the
  // FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED gate is off).
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/role-menus\/\$\{activeGuildId\}\/publish`, \{/);
  assert.match(settingsPageSource, /channel_id: roleMenuPublishChannelId/);
  assert.match(settingsPageSource, /role_ids: roleMenuPublishRoleIds/);
  assert.match(settingsPageSource, /mode: roleMenuPublishMode/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_success/);
  // Localized 503/invalid mappings from the stable API detail codes.
  assert.match(settingsPageSource, /feature_disabled: 'settings\.role_menus\.publish_disabled'/);
  assert.match(settingsPageSource, /invalid_channel_id: 'settings\.role_menus\.publish_invalid_channel'/);
  assert.match(settingsPageSource, /invalid_role_ids: 'settings\.role_menus\.publish_invalid_roles'/);
  assert.match(settingsPageSource, /invalid_mode: 'settings\.role_menus\.publish_invalid_mode'/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_failed/);
  // Write-gated rendering, channel/mode selects, capped role checkboxes
  // fed from the existing discordRoles data.
  assert.match(settingsPageSource, /const isReadOnlyRoleMenuPublish = guildPermissionLoading \|\| \(guildPermission !== 'write' && guildPermission !== 'owner'\);/);
  assert.match(settingsPageSource, /\{!isReadOnlyRoleMenuPublish && roleMenusLoaded && !loading && \(/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_title/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_pick_channel/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_mode_select/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_mode_buttons/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_button/);
  assert.match(settingsPageSource, /discordRoles\.map/);
  assert.match(settingsPageSource, /type="checkbox"/);
  assert.match(settingsPageSource, /roleMenuPublishMode === 'buttons' \? 5 : 25/);
});
