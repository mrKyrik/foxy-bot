import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { getRequestError } from '../utils/apiError.js';
import { t } from '../i18n/i18n.js';
import settingsTr from '../i18n/locales/tr/settings.js';
import settingsEn from '../i18n/locales/en/settings.js';
import settingsDe from '../i18n/locales/de/settings.js';
import settingsFr from '../i18n/locales/fr/settings.js';
import settingsEs from '../i18n/locales/es/settings.js';
import commonTr from '../i18n/locales/tr/common.js';
import commonEn from '../i18n/locales/en/common.js';
import commonDe from '../i18n/locales/de/common.js';
import commonFr from '../i18n/locales/fr/common.js';
import commonEs from '../i18n/locales/es/common.js';

const here = dirname(fileURLToPath(import.meta.url));
const read = (rel) => readFileSync(join(here, rel), 'utf8');
const settingsPage = read('SettingsPage.jsx');
const guildContext = read('../GuildContext.jsx');
const formsPage = read('FormManagementPage.jsx');
const userLook = read('../components/UserLookPanel.jsx');
const commandsPage = read('CommandManagementPage.jsx');

const NEW_SETTINGS_KEYS = [
  'settings.page.permission_checking',
  'settings.page.save_reason_loading',
  'settings.page.save_reason_read_only',
  'settings.page.save_reason_untouched',
  'settings.page.log_saved',
  'settings.page.read_only_note',
  'settings.ticket.read_only',
  'settings.private_room.read_only',
];

test('new readonly/save-reason keys exist in all five locales', () => {
  const settings = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  const common = { tr: commonTr, en: commonEn, de: commonDe, fr: commonFr, es: commonEs };
  for (const [loc, bundle] of Object.entries(settings)) {
    for (const key of NEW_SETTINGS_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
  for (const [loc, bundle] of Object.entries(common)) {
    assert.ok(typeof bundle['common.error_forbidden'] === 'string' && bundle['common.error_forbidden'].length > 0, `${loc}: common.error_forbidden`);
  }
});

test('getRequestError maps 403 to localized forbidden copy', () => {
  const err403 = { response: { status: 403, data: { detail: 'raw detail' } }, message: 'Request failed with status code 403' };
  assert.equal(getRequestError(err403, 'FB'), t('common.error_forbidden'));
  const err401 = { response: { status: 401, data: { detail: 'Oturum' } } };
  assert.equal(getRequestError(err401, 'FB'), 'Oturum');
});

test('SettingsPage has one loading-aware canWrite consumed by every section gate', () => {
  assert.match(settingsPage, /guildPermissionLoading/);
  assert.match(settingsPage, /const permissionLoading = guildPermissionLoading \|\| \(!!activeGuildId && resolvedPermGuildId !== activeGuildId\)/);
  assert.match(settingsPage, /const canWrite = !permissionLoading && \(guildPermission === 'write' \|\| guildPermission === 'owner'\)/);
  assert.doesNotMatch(settingsPage, /guildPermission !== 'write' && guildPermission !== 'owner'/);
  for (const name of ['Language', 'Welcome', 'JoinVerify', 'AutoRole', 'LevelRewards', 'AutoMod', 'LevelSettings', 'Giveaways', 'Polls', 'GiveawayStart', 'RoleMenuPublish', 'Ticket', 'PrivateVoice']) {
    assert.match(settingsPage, new RegExp(`const isReadOnly${name} = !canWrite`), name);
  }
  // permission is reset per guild (epoch guard), cleared when loading settles for current guild
  assert.match(settingsPage, /setResolvedPermGuildId\(null\)/);
  assert.match(settingsPage, /if \(!guildPermissionLoading && activeGuildId\) setResolvedPermGuildId\(activeGuildId\)/);
});

test('GuildContext resets permission on guild switch', () => {
  const changeGuild = guildContext.slice(guildContext.indexOf('const changeGuild'));
  assert.match(changeGuild, /setGuildPermission\('read'\)/);
  assert.match(changeGuild, /setGuildPermissionLoading\(true\)/);
});

test('MotionToggle supports disabled state (aria-disabled, inert click/key)', () => {
  assert.match(settingsPage, /const MotionToggle = \(\{ isOn, toggle, label, disabled = false, disabledReason \}\)/);
  assert.match(settingsPage, /aria-disabled=\{disabled \|\| undefined\}/);
  assert.match(settingsPage, /tabIndex=\{disabled \? -1 : 0\}/);
  assert.match(settingsPage, /onClick=\{\(\) => \{ if \(!disabled\) toggle\(\); \}\}/);
});

test('log toggles + channel pickers: in-flight disable, inline success, revert-on-error, no alert', () => {
  const slice = settingsPage.slice(settingsPage.indexOf('const toggleSetting'), settingsPage.indexOf('const activeCat'));
  assert.doesNotMatch(slice, /alert\(/, 'log save must not alert');
  assert.match(slice, /if \(!canWrite \|\| logBusyKey\) return/);
  assert.match(slice, /setLogBusyKey\(settingName\)/);
  assert.match(slice, /setLogStatus\(\{ kind: 'success', text: t\('settings\.page\.log_saved'\) \}\)/);
  assert.match(slice, /setSettings\(prev => \(\{ \.\.\.prev, \[settingName\]: current \}\)/);
  assert.match(slice, /if \(!canWrite \|\| channelLoading\) return/);
  assert.match(slice, /setChannelSettings\(p => \(\{ \.\.\.p, \[columnKey\]: prev \}\)/);
  // live-looking controls are disabled for read tier / while saving
  assert.match(settingsPage, /disabled=\{!canWrite \|\| !!logBusyKey\}/);
  assert.match(settingsPage, /<select disabled=\{!canWrite \|\| channelLoading\}/);
  assert.match(settingsPage, /role="status"/);
  assert.match(settingsPage, /logStatus\.text/);
});

test('ticket + private voice blocks are gated like sibling sections', () => {
  assert.match(settingsPage, /id="settings-ticket-category" disabled=\{!canWrite\}/);
  assert.match(settingsPage, /id="settings-ticket-panel-title" disabled=\{!canWrite\}/);
  assert.match(settingsPage, /id="settings-ticket-panel-desc" disabled=\{!canWrite\}/);
  assert.match(settingsPage, /id="settings-save-reason-ticket"/);
  assert.match(settingsPage, /settings\.ticket\.read_only/);
  assert.match(settingsPage, /const canSaveTicket = canWrite && !ticketSaving/);
  assert.match(settingsPage, /id="settings-pv-category" disabled=\{!canWrite \|\| pvLoading\}/);
  assert.match(settingsPage, /id="settings-pv-voice" disabled=\{!canWrite \|\| pvLoading\}/);
  assert.match(settingsPage, /const canSavePrivateVoiceManual = canWrite && !pvLoading && !!selectedCat && !!selectedVoice/);
  assert.match(settingsPage, /settings\.private_room\.read_only/);
  // handlers guard too (defense in depth)
  for (const h of ['handleSetupPrivateVoice', 'handleManualSetupPrivateVoice', 'handleDeletePrivateVoice', 'handleTicketSave']) {
    const body = settingsPage.slice(settingsPage.indexOf(`const ${h}`));
    assert.match(body, /if \(!canWrite\) return;/, h);
  }
});

test('disabled Save buttons carry title + aria-describedby reason', () => {
  const reasons = settingsPage.match(/title=\{saveReason\(/g) || [];
  assert.ok(reasons.length >= 9, `expected >=9 saveReason titles, got ${reasons.length}`);
  const described = settingsPage.match(/aria-describedby=\{saveReason\(/g) || [];
  assert.ok(described.length >= 9, `expected >=9 saveReason aria-describedby, got ${described.length}`);
  assert.match(settingsPage, /settings\.page\.save_reason_untouched/);
  assert.match(settingsPage, /settings\.page\.save_reason_read_only/);
  assert.match(settingsPage, /settings\.page\.permission_checking/);
  for (const id of ['settings-save-reason-language', 'settings-save-reason-welcome', 'settings-save-reason-join-verify', 'settings-save-reason-auto-role', 'settings-save-reason-automod', 'settings-save-reason-levelsettings', 'settings-save-reason-levelrewards', 'settings-save-reason-ticket', 'settings-save-reason-private-voice']) {
    assert.match(settingsPage, new RegExp(`id="${id}"`), id);
  }
});

test('Forms Summon and UserLookPanel mutating controls are gated for read tier', () => {
  assert.match(formsPage, /const canWrite = !guildPermissionLoading && \(guildPermission === 'owner' \|\| guildPermission === 'write'\)/);
  assert.match(formsPage, /disabled=\{!canWrite\}/);
  assert.match(formsPage, /openSummon[\s\S]{0,80}if \(!canWrite\) return;/);
  assert.match(formsPage, /id="formmgmt-summon-readonly"/);
  assert.match(userLook, /const canWrite = !guildPermissionLoading && \(guildPermission === 'write' \|\| guildPermission === 'owner'\)/);
  for (const act of ['mute', 'kick', 'ban']) {
    assert.match(userLook, new RegExp(`disabled=\\{actionLoading \\|\\| !canWrite\\}.*handleAction\\('${act}'\\)`));
  }
  assert.match(userLook, /handleAction = async \(actionType\) => \{\s+if \(!canWrite\) return;/);
  assert.match(userLook, /id="userlook-readonly-note"/);
  assert.match(userLook, /disabled=\{!canWrite\}/);
});

test('Commands toggles use loading-aware canWrite with a reason title', () => {
  assert.match(commandsPage, /const canWrite = !guildPermissionLoading && guildPermission !== 'read'/);
  assert.doesNotMatch(commandsPage, /guildPermission === 'read'/);
  assert.match(commandsPage, /title=\{!canWrite \? t\('settings\.page\.save_reason_read_only'\) : undefined\}/);
  assert.match(commandsPage, /id="cmdmgmt-readonly-note"/);
});
