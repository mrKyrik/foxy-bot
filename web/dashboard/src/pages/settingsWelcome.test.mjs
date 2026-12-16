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
const indexCssSource = readFileSync(join(here, '../index.css'), 'utf8');

const SECTION_IDS = [
  'settings-section-language',
  'settings-section-welcome',
  'settings-section-join-verify',
  'settings-section-auto-role',
  'settings-section-automod',
  'settings-section-giveaways',
  'settings-section-role-menus',
  'settings-section-polls',
  'settings-section-log-switches',
];

test('sections_nav label exists in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    assert.ok(typeof bundle['settings.page.sections_nav'] === 'string' && bundle['settings.page.sections_nav'].length > 0, `${loc}: settings.page.sections_nav`);
    assert.notEqual(bundle['settings.page.sections_nav'], 'settings.page.sections_nav', `${loc}: settings.page.sections_nav`);
  }
});

test('SettingsPage root is a scroll container (welcome not clipped by ancestor overflow)', () => {
  // Regression: the root column was height:100% with no overflow inside
  // LogSystemLayout's overflow:hidden route wrapper, so the stacked
  // always-visible panels were clipped at the viewport bottom.
  assert.match(settingsPageSource, /className="settings-page-scroll"/);
  assert.match(settingsPageSource, /overflowY: 'auto'/);
  assert.match(settingsPageSource, /overflowX: 'hidden'/);
  assert.match(settingsPageSource, /minHeight: 0/);
  assert.match(indexCssSource, /\.settings-page-scroll > \* \{ flex-shrink: 0; \}/);
});

test('every always-visible section has an anchor id reachable from the jump nav', () => {
  for (const id of SECTION_IDS) {
    assert.match(settingsPageSource, new RegExp(`id="${id}"`), id);
    assert.match(settingsPageSource, new RegExp(`\\{ id: '${id}'`), id);
  }
  assert.match(settingsPageSource, /id="settings-section-welcome"[^>]*scrollMarginTop: '16px'/);
  assert.match(settingsPageSource, /scrollToSettingsSection/);
  assert.match(settingsPageSource, /scrollIntoView\(\{ behavior: 'smooth', block: 'start' \}\)/);
  assert.match(settingsPageSource, /aria-label=\{t\('settings\.page\.sections_nav'\)\}/);
  assert.match(settingsPageSource, /onClick=\{\(\) => scrollToSettingsSection\(section\.id\)\}/);
});

test('left category nav has a Welcome shortcut entry', () => {
  assert.match(settingsPageSource, /onClick=\{\(\) => scrollToSettingsSection\('settings-section-welcome'\)\}/);
  assert.match(settingsPageSource, /<Sparkles size=\{18\} \/> \{t\('settings\.welcome\.title'\)\}/);
  assert.match(settingsPageSource, /onClick=\{\(\) => scrollToSettingsSection\('settings-section-language'\)\}/);
});

test('category row keeps its own scroll on desktop and stacks on mobile', () => {
  assert.match(settingsPageSource, /className="settings-category-row"/);
  assert.match(settingsPageSource, /className="glass-panel settings-category-nav"/);
  assert.match(settingsPageSource, /className="glass-panel settings-category-pane"/);
  assert.match(indexCssSource, /\.settings-category-row \{ display: flex; flex: 1 0 0; min-height: 520px; overflow: hidden; gap: 24px; \}/);
  assert.match(indexCssSource, /\.settings-category-pane \{ min-width: 0; overflow-y: auto; \}/);
  assert.match(indexCssSource, /@media \(max-width: 860px\) \{\s*\.settings-category-row \{ flex-direction: column; flex: none; min-height: 0; overflow: visible; \}/);
});

test('join verification exposes the master gate switch, text-only picker and hold hints in all locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  const keys = [
    'settings.join_verify.gate_enabled',
    'settings.join_verify.gate_enabled_hint',
    'settings.join_verify.hold_hint_3600',
    'settings.join_verify.hold_hint_21600',
    'settings.join_verify.hold_hint_86400',
    'settings.join_verify.hold_hint_259200',
    'settings.join_verify.hold_hint_never',
  ];
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of keys) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
    }
  }
  assert.match(settingsPageSource, /id="settings-join-verify-gate-enabled"/);
  assert.match(settingsPageSource, /settings\.join_verify\.gate_enabled_hint/);
  assert.match(settingsPageSource, /joinVerifyChannelOptions\.map/);
  assert.match(settingsPageSource, /text_capable_channels/);
  assert.match(settingsPageSource, /enabled: joinVerifyGateEnabled/);
  assert.match(settingsPageSource, /hold_hint_3600/);
  assert.match(settingsPageSource, /hold_hint_never/);
});

test('welcome card block wires upload/delete/preview/card-save and the Discord token contract in all locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  const keys = [
    'settings.welcome.card.title', 'settings.welcome.card.desc',
    'settings.welcome.card.preview_alt', 'settings.welcome.card.no_background',
    'settings.welcome.card.upload', 'settings.welcome.card.remove',
    'settings.welcome.card.upload_hint', 'settings.welcome.card.welcome_enabled',
    'settings.welcome.card.goodbye_enabled', 'settings.welcome.card.needs_background',
    'settings.welcome.card.welcome_phrase', 'settings.welcome.card.goodbye_phrase',
    'settings.welcome.card.phrase_placeholder', 'settings.welcome.card.phrase_hint',
    'settings.welcome.card.save', 'settings.welcome.card.save_hint',
    'settings.welcome.card.saved', 'settings.welcome.card.save_failed',
    'settings.welcome.card.uploaded', 'settings.welcome.card.upload_failed',
    'settings.welcome.card.removed', 'settings.welcome.card.remove_failed',
    'settings.welcome.card.invalid_image', 'settings.welcome.card.image_too_large',
    'settings.welcome.card.token_title', 'settings.welcome.card.token_hint',
    'settings.welcome.card.token_button', 'settings.welcome.card.token_failed',
    'settings.welcome.card.token_how', 'settings.welcome.card.token_expires',
  ];
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of keys) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
  // Card endpoints (upload/delete/preview share the background path; the
  // separate PUT saves toggles/phrases without touching welcome text).
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/welcome\/\$\{activeGuildId\}\/card\/background`, form/);
  assert.match(settingsPageSource, /axios\.delete\(`\$\{API_BASE_URL\}\/settings\/welcome\/\$\{activeGuildId\}\/card\/background`\)/);
  assert.match(settingsPageSource, /axios\.get\(`\$\{API_BASE_URL\}\/settings\/welcome\/\$\{activeGuildId\}\/card\/background`, \{ responseType: 'blob' \}\)/);
  assert.match(settingsPageSource, /axios\.put\(`\$\{API_BASE_URL\}\/settings\/welcome\/\$\{activeGuildId\}\/card`,/);
  assert.match(settingsPageSource, /welcomeCardDirty/);
  assert.match(settingsPageSource, /id="settings-welcome-card-phrase"/);
  assert.match(settingsPageSource, /id="settings-goodbye-card-phrase"/);
  // Discord token mint contract (sibling-owned endpoint): the button
  // POSTs the card-token path and renders {token, expires_at} only.
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/welcome\/\$\{activeGuildId\}\/card-token`, \{\}\)/);
  assert.match(settingsPageSource, /setWelcomeCardToken\(\{ token: res\.data\.token, expires_at: res\.data\.expires_at \?\? null \}\)/);
  assert.match(settingsPageSource, /onClick=\{handleWelcomeCardToken\}/);
  assert.match(settingsPageSource, /welcomeCardToken\.token/);
});

test('welcome disabled-reason line and disable confirm exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of ['settings.welcome.disabled_reason', 'settings.welcome.disable_confirm']) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
  // The confirm names the destructive consequence (saved settings removed).
  assert.match(settingsEn['settings.welcome.disable_confirm'], /will be removed/);
  assert.match(settingsEn['settings.welcome.disabled_reason'], /welcome switch on/);
});

test('welcome controls explain the off-switch disabled state inline', () => {
  // Flow18 section subtitle stays intact above the block.
  assert.match(settingsPageSource, /id="settings-section-welcome"[\s\S]{0,500}className="settings-section-subtitle"[\s\S]{0,200}t\('settings\.welcome\.desc'\)/);
  assert.match(settingsPageSource, /\{!isReadOnlyWelcome && !welcomeEnabled && \(/);
  assert.match(settingsPageSource, /id="settings-welcome-disabled-reason"/);
  assert.match(settingsPageSource, /t\('settings\.welcome\.disabled_reason'\)/);
  // Select, typed channel input and message textarea all point at it.
  const described = settingsPageSource.match(/aria-describedby=\{!isReadOnlyWelcome && !welcomeEnabled \? 'settings-welcome-disabled-reason' : undefined\}/g) || [];
  assert.equal(described.length, 3);
  // Read-only still has its own separate reason line (pattern reused).
  assert.match(settingsPageSource, /id="settings-save-reason-welcome"/);
  assert.match(settingsPageSource, /t\('settings\.welcome\.read_only'\)/);
});

test('turning welcome off behind a saved row confirms before any request', () => {
  const start = settingsPageSource.indexOf('const handleWelcomeSave = async');
  assert.ok(start > 0, 'handleWelcomeSave located');
  const end = settingsPageSource.indexOf('const handleWelcomeCardSave', start);
  assert.ok(end > start, 'handleWelcomeCardSave follows');
  const handler = settingsPageSource.slice(start, end);
  assert.match(handler, /welcomeSaved\?\.enabled && !welcomeEnabled/);
  assert.match(handler, /if \(!window\.confirm\(t\('settings\.welcome\.disable_confirm'\)\)\) return;/);
  const confirmAt = handler.indexOf("window.confirm(t('settings.welcome.disable_confirm'))");
  assert.ok(confirmAt > 0);
  // Cancel path: confirm (and its early return) precedes every state
  // change and the PUT, so cancelling sends no request and changes nothing.
  assert.ok(handler.indexOf('const stillCurrentGuild = currentGuildRequest();') < confirmAt);
  assert.ok(confirmAt < handler.indexOf('setWelcomeSaving(true)'));
  assert.ok(confirmAt < handler.indexOf('setWelcomeSuccess("")'));
  assert.ok(confirmAt < handler.indexOf('axios.put(`${API_BASE_URL}/settings/welcome/${activeGuildId}`'));
  assert.match(handler, /axios\.put\(`\$\{API_BASE_URL\}\/settings\/welcome\/\$\{activeGuildId\}`, \{/);
});
