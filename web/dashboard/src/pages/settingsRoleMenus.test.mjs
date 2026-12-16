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
  'settings.role_menus.publish_created',
  'settings.role_menus.publish_not_visible',
  'settings.role_menus.publish_role_everyone',
  'settings.role_menus.publish_role_managed',
  'settings.role_menus.publish_role_admin',
  'settings.role_menus.publish_role_above_bot',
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
  assert.match(settingsPageSource, /channel_id: channelId,/);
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
  assert.match(settingsPageSource, /const isReadOnlyRoleMenuPublish = !canWrite;/);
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

test('SettingsPage publishes with text-only picker, eligible roles, gate probe and polling', () => {
  // Picker offers the typed text_capable_channels list.
  assert.match(settingsPageSource, /settings-role-menu-publish-channel[\s\S]*?\{queueTextChannelOptions\.map\(ch => \(/);
  // Gate state from the role-menus GET payload pre-disables the form.
  assert.match(settingsPageSource, /res\.data\.web_publish_enabled/);
  assert.match(settingsPageSource, /const roleMenuPublishGateOff = roleMenuWebPublishEnabled === false;/);
  assert.match(settingsPageSource, /disabled=\{roleMenuPublishSaving \|\| roleMenuPublishPending \|\| roleMenuPublishGateOff\}/);
  assert.match(settingsPageSource, /\{roleMenuPublishGateOff && \(/);
  // Ineligible roles (flags when present) are annotated and disabled.
  assert.match(settingsPageSource, /const roleMenuRoleIneligibleKey = \(role\) => \{/);
  assert.match(settingsPageSource, /publish_role_managed/);
  assert.match(settingsPageSource, /publish_role_everyone/);
  assert.match(settingsPageSource, /publish_role_admin/);
  assert.match(settingsPageSource, /publish_role_above_bot/);
  assert.match(settingsPageSource, /disabled=\{!!ineligibleKey \|\| roleMenuPublishGateOff/);
  assert.match(settingsPageSource, /@\{role\.name\}\{ineligibleKey \? ` \(\$\{t\(ineligibleKey\)\}\)` : ''\}/);
  // Poll the menus list after the queue POST; dedupe while pending.
  assert.match(settingsPageSource, /settings\.role_menus\.publish_created/);
  assert.match(settingsPageSource, /settings\.role_menus\.publish_not_visible/);
  assert.match(settingsPageSource, /for \(let attempt = 0; attempt < 6 && !created; attempt\+\+\)/);
  assert.match(settingsPageSource, /setRoleMenuPublishPending\(true\)/);
  // Any-503 tolerance: only feature_disabled detail maps to disabled copy.
  assert.match(settingsPageSource, /if \(detail === 'feature_disabled'\) setRoleMenuWebPublishEnabled\(false\);/);
  assert.doesNotMatch(settingsPageSource, /err\?\.response\?\.status === 503 \? 'settings\.role_menus\.publish_disabled'/);
  for (const [loc, bundle] of Object.entries({ tr: settingsTr, en: settingsEn, de: settingsDe, es: settingsEs, fr: settingsFr })) {
    assert.match(bundle['settings.role_menus.publish_disabled'], /FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED/, loc);
    assert.match(bundle['settings.role_menus.publish_disabled'], /f\.setup/, loc);
    assert.doesNotMatch(bundle['settings.role_menus.publish_disabled'], /bu sunucuda|on this server|auf diesem Server|en este servidor|sur ce serveur/, loc);
  }
});

const ROLE_MENU_EDIT_KEYS = [
  'settings.role_menus.edit_button',
  'settings.role_menus.edit_title',
  'settings.role_menus.edit_channel_readonly',
  'settings.role_menus.edit_success',
  'settings.role_menus.edit_updated',
  'settings.role_menus.edit_not_visible',
  'settings.role_menus.edit_invalid_menu',
  'settings.role_menus.edit_failed',
];

test('role menu edit keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of ROLE_MENU_EDIT_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
    // Channel copy must carry the delete + republish guidance.
    assert.match(bundle['settings.role_menus.edit_channel_readonly'], /\{channel\}/, loc);
  }
});

test('SettingsPage wires the queued role-menu edit form (write-gated, channel read-only)', () => {
  // Edit POST to the bot-mediated /edit endpoint (no channel_id sent).
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/role-menus\/\$\{activeGuildId\}\/edit`, \{/);
  assert.match(settingsPageSource, /menu_id: menuId,/);
  assert.match(settingsPageSource, /role_ids: roleMenuEditRoleIds,/);
  assert.match(settingsPageSource, /mode: roleMenuEditMode,/);
  assert.doesNotMatch(settingsPageSource, /settings\/role-menus\/\$\{activeGuildId\}\/edit`, \{[^}]*channel_id/);
  // Localized outcome/error mappings from the stable API detail codes.
  assert.match(settingsPageSource, /invalid_menu_id: 'settings\.role_menus\.edit_invalid_menu'/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_failed/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_success/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_updated/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_not_visible/);
  // Edit button per menu row opens a prefilled form; channel is text only.
  assert.match(settingsPageSource, /onClick=\{\(\) => handleRoleMenuEditOpen\(menu\)\}/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_button/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_title/);
  assert.match(settingsPageSource, /settings\.role_menus\.edit_channel_readonly/);
  assert.match(settingsPageSource, /id="settings-role-menu-edit-mode"/);
  assert.match(settingsPageSource, /roleMenuEditRoleIds\.includes\(roleId\)/);
  assert.match(settingsPageSource, /roleMenuEditMode === 'buttons' \? 5 : 25/);
  // Prefill comes from the stored menu row.
  assert.match(settingsPageSource, /setRoleMenuEditMode\(menu\.menu_mode \|\| menu\.mode \|\| 'select'\)/);
  assert.match(settingsPageSource, /setRoleMenuEditMenuId\(String\(menu\.menu_id\)\)/);
});
