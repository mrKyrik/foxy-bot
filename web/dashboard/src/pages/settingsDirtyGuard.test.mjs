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
const settingsPage = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');
const guildContext = readFileSync(join(here, '..', 'GuildContext.jsx'), 'utf8');
const mainSidebar = readFileSync(join(here, '..', 'components', 'MainSidebar.jsx'), 'utf8');
const logSystemLayout = readFileSync(join(here, '..', 'layouts', 'LogSystemLayout.jsx'), 'utf8');
const multiSelect = settingsPage.slice(
  settingsPage.indexOf('const MultiSelectDropdown'),
  settingsPage.indexOf('// ─── Category list'),
);

test('dirty-leave confirm string exists in all five dashboard locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    const value = bundle['settings.page.dirty_leave_confirm'];
    assert.ok(typeof value === 'string' && value.length > 0, `${loc}: settings.page.dirty_leave_confirm`);
    assert.notEqual(value, 'settings.page.dirty_leave_confirm');
    assert.match(value, /lost|kaybol|verloren|perderán|perdues/, `${loc}: names the loss`);
  }
});

test('isSettingsDirty is derived from the existing snapshot comparisons (no parallel state)', () => {
  assert.match(settingsPage, /const isSettingsDirty = languageDirty \|\| welcomeDirty \|\| welcomeCardDirty \|\| joinVerifyDirty \|\| autoRoleDirty \|\| autoModDirty \|\| levelRewardsDirty \|\| levelSettingsDirty \|\| ticketDirty \|\| privateVoiceManualDirty;/);
  assert.doesNotMatch(settingsPage, /const \[isSettingsDirty/, 'no parallel dirty useState');
  assert.match(settingsPage, /const levelRewardsDirty = levelRewardsLoaded && !!levelRewardsSavedJson && JSON\.stringify\(\{ rewards: levelRewards, mode: levelRewardMode \}\) !== levelRewardsSavedJson;/);
  assert.match(settingsPage, /const ticketDirty = !!ticketSettingsSavedJson && JSON\.stringify\(ticketSettings\) !== ticketSettingsSavedJson;/);
  assert.match(settingsPage, /const privateVoiceManualDirty = selectedCat !== \(privateVoice\?\.category_id \|\| ""\) \|\| selectedVoice !== \(privateVoice\?\.hub_id \|\| ""\);/);
});

test('guild switch is vetoable through GuildContext; cancel leaves the guild unchanged', () => {
  assert.match(guildContext, /const guildChangeGuardRef = useRef\(null\);/);
  assert.match(guildContext, /const registerGuildChangeGuard = useCallback/);
  assert.match(guildContext, /const requestGuildChange = \(id\) => \{/);
  const changeGuild = guildContext.slice(guildContext.indexOf('const changeGuild'), guildContext.indexOf('const requestGuildChange'));
  assert.match(changeGuild, /guildChangeGuardRef\.current\(id\)/);
  assert.match(changeGuild, /if \(allowed === false\) return false;/);
  assert.ok(changeGuild.indexOf('return false') < changeGuild.indexOf("setGuildPermission('read')"),
    'veto precedes every state change in changeGuild');
  assert.match(guildContext, /registerGuildChangeGuard, refreshGuilds/);
  // SettingsPage registers the guard; MainSidebar goes through the guarded
  // entry point and snaps the select back on a veto.
  assert.match(settingsPage, /registerGuildChangeGuard\(\(nextGuildId\) => \{/);
  assert.match(settingsPage, /window\.confirm\(t\('settings\.page\.dirty_leave_confirm'\)\)/);
  assert.match(mainSidebar, /requestGuildChange/);
  assert.match(mainSidebar, /e\.target\.value = activeGuildId \|\| ''/);
  // LogSystemLayout's toolbar select must behave the same way: guarded
  // request, snap back on veto, never a bare changeGuild call.
  assert.match(logSystemLayout, /requestGuildChange/);
  assert.match(logSystemLayout, /if \(requestChange\(e\.target\.value\) === false\) e\.target\.value = activeGuildId \|\| '';/);
  assert.doesNotMatch(logSystemLayout, /onChange=\{\(e\) => changeGuild\(e\.target\.value\)\}/);
});

test('SPA navigation and unload are guarded while dirty', () => {
  assert.match(settingsPage, /window\.addEventListener\('beforeunload', onBeforeUnload\);/);
  assert.match(settingsPage, /document\.addEventListener\('click', onClickCapture, true\);/);
  assert.match(settingsPage, /window\.confirm\(message\)/);
  assert.match(settingsPage, /anchor\.click\(\);/);
});

test('MultiSelectDropdown is a real multiselect listbox', () => {
  assert.match(multiSelect, /role="listbox"/);
  assert.match(multiSelect, /aria-multiselectable="true"/);
  assert.match(multiSelect, /role="option"/);
  assert.match(multiSelect, /aria-selected=\{selected\.includes\(opt\.value\)\}/);
  assert.match(multiSelect, /aria-controls=\{open \? listboxId : undefined\}/);
  assert.match(multiSelect, /aria-activedescendant=\{options\[activeIndex\]/);
  assert.match(multiSelect, /const optionIdFor = \(value\) =>/);
  assert.match(multiSelect, /id=\{optionIdFor\(opt\.value\)\}/);
  assert.doesNotMatch(multiSelect, /aria-pressed/);
});

test('MultiSelectDropdown keyboard map: arrows/home/end move, Enter/Space toggle, Escape refocuses', () => {
  for (const key of ['ArrowDown', 'ArrowUp', 'Home', 'End', 'Enter', 'Escape']) {
    assert.ok(multiSelect.includes(`'${key}'`), `${key} handled`);
  }
  assert.match(multiSelect, /event\.key === 'Enter' \|\| event\.key === ' '/);
  assert.match(multiSelect, /closeListbox\(true\)/);
  assert.match(multiSelect, /triggerRef\.current\?\.focus\(\)/);
  assert.match(multiSelect, /listboxRef\.current\?\.focus\(\)/);
  // Outside-click close and disabled semantics retained.
  assert.match(multiSelect, /handleClickOutside/);
  assert.match(multiSelect, /disabled=\{disabled\}/);
});

test('MultiSelectDropdown chips are non-interactive text (no nested controls)', () => {
  assert.doesNotMatch(multiSelect, /aria-hidden="true"[^>]*>×</);
  const triggerStart = multiSelect.indexOf('<button');
  const trigger = multiSelect.slice(multiSelect.indexOf('>', triggerStart), multiSelect.indexOf('</button>'));
  assert.doesNotMatch(trigger, /<(button|a|input|select)\b/, 'no nested interactive element inside the trigger button');
  assert.doesNotMatch(multiSelect, /onClick=\{\(\) => toggle\(opt\.value\)\}[^>]*>\s*<button/);
});
