import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { SETTINGS_SEARCH_INDEX, filterSettingsSearch, SETTINGS_CATEGORY_ANCHOR } from '../utils/settingsSearch.js';
import settingsTr from '../i18n/locales/tr/settings.js';
import settingsEn from '../i18n/locales/en/settings.js';
import settingsDe from '../i18n/locales/de/settings.js';
import settingsFr from '../i18n/locales/fr/settings.js';
import settingsEs from '../i18n/locales/es/settings.js';

const here = dirname(fileURLToPath(import.meta.url));
const settingsPageSource = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');

const enT = (key) => settingsEn[key] ?? key;

function extractIds(source, startMarker) {
  const start = source.indexOf(startMarker);
  assert.notEqual(start, -1, startMarker);
  const end = source.indexOf('];', start);
  const block = source.slice(start, end);
  return [...block.matchAll(/id:\s*'([^']+)'/g)].map((m) => m[1]);
}

test('search index covers every always-visible section and every category', () => {
  const sectionIds = extractIds(settingsPageSource, 'const SETTINGS_SECTION_LINKS = [');
  const categoryIds = extractIds(settingsPageSource, 'const CATEGORIES = [');

  const indexedSections = SETTINGS_SEARCH_INDEX.filter((e) => e.kind === 'section').map((e) => e.id);
  const indexedCategories = SETTINGS_SEARCH_INDEX.filter((e) => e.kind === 'category').map((e) => e.categoryId);

  for (const id of sectionIds) {
    assert.ok(indexedSections.includes(id), `section not indexed: ${id}`);
  }
  for (const id of categoryIds) {
    assert.ok(indexedCategories.includes(id), `category not indexed: ${id}`);
  }
  // No stale entries pointing at anchors/categories that no longer exist.
  for (const id of indexedSections) assert.ok(sectionIds.includes(id), `stale section index entry: ${id}`);
  for (const id of indexedCategories) assert.ok(categoryIds.includes(id), `stale category index entry: ${id}`);
  assert.equal(SETTINGS_CATEGORY_ANCHOR, 'settings-section-log-switches');
});

test('every index label/desc key exists in all five settings locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const entry of SETTINGS_SEARCH_INDEX) {
    for (const [loc, bundle] of Object.entries(locales)) {
      assert.ok(typeof bundle[entry.labelKey] === 'string' && bundle[entry.labelKey].length > 0, `${loc}: ${entry.labelKey}`);
      if (entry.descKey) {
        assert.ok(typeof bundle[entry.descKey] === 'string' && bundle[entry.descKey].length > 0, `${loc}: ${entry.descKey}`);
      }
    }
  }
});

test('filter matches localized titles and descriptions, empty query gives nothing', () => {
  assert.deepEqual(filterSettingsSearch(SETTINGS_SEARCH_INDEX, '', enT), []);
  assert.deepEqual(filterSettingsSearch(SETTINGS_SEARCH_INDEX, '   ', enT), []);

  const byTitle = filterSettingsSearch(SETTINGS_SEARCH_INDEX, 'welcome', enT);
  assert.ok(byTitle.some((e) => e.kind === 'section' && e.id === 'settings-section-welcome'));

  // 'greets' appears only in the welcome description, not its title.
  const byDesc = filterSettingsSearch(SETTINGS_SEARCH_INDEX, 'greets', enT);
  assert.ok(byDesc.some((e) => e.id === 'settings-section-welcome'), JSON.stringify(byDesc.map((e) => e.id)));

  const byCategory = filterSettingsSearch(SETTINGS_SEARCH_INDEX, 'Ticket Switches', enT);
  assert.ok(byCategory.some((e) => e.kind === 'category' && e.categoryId === 'ticket'));

  const none = filterSettingsSearch(SETTINGS_SEARCH_INDEX, 'zzz-no-such-section', enT);
  assert.deepEqual(none, []);
});

test('SettingsPage wiring: search input, Esc clears, Enter jumps to first match, highlight ring', () => {
  assert.match(settingsPageSource, /id="settings-search-input"/);
  assert.match(settingsPageSource, /placeholder=\{t\('settings\.page\.search_placeholder'\)\}/);
  assert.match(settingsPageSource, /filterSettingsSearch\(SETTINGS_SEARCH_INDEX, settingsSearchQuery, t\)/);
  assert.match(settingsPageSource, /e\.key === 'Escape'\) \{ setSettingsSearchQuery\(''\); setSettingsSearchOpen\(false\); \}/);
  assert.match(settingsPageSource, /e\.key === 'Enter'\) \{ e\.preventDefault\(\); jumpToSettingsSearchResult\(settingsSearchResults\[0\]\)/);
  assert.match(settingsPageSource, /entry\.kind === 'category'\) \{\s*\n\s*setActiveCategory\(entry\.categoryId\)/);
  assert.match(settingsPageSource, /scrollToSettingsSection\(SETTINGS_CATEGORY_ANCHOR\)/);
  assert.match(settingsPageSource, /el\.style\.boxShadow = '0 0 0 2px var\(--accent, #4D7C0F\)'/);
  assert.match(settingsPageSource, /settings\.page\.search_no_results/);
});

test('SettingsPage wiring: incoming hash deep link scrolls to the section anchor', () => {
  assert.match(settingsPageSource, /const location = useLocation\(\);/);
  assert.match(settingsPageSource, /SETTINGS_SECTION_LINKS\.some\(\(section\) => section\.id === id\)/);
  assert.match(settingsPageSource, /scrollToSettingsSection\(id\)/);
});

test('search locale keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of ['settings.page.search_label', 'settings.page.search_placeholder', 'settings.page.search_no_results']) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
    }
  }
});
