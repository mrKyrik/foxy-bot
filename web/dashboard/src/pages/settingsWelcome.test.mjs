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
