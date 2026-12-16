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

const CATEGORY_IDS = ['mesaj', 'ses', 'mod', 'sunucu', 'uyari', 'ticket', 'basvuru', 'davet', 'rol', 'oda', 'seviye'];
const NEW_KEYS = [
  'settings.giveaways.subtitle',
  'settings.role_menus.subtitle',
  'settings.polls.subtitle',
  ...CATEGORY_IDS.map((id) => `settings.category.${id}.subtitle`),
];
// Sections whose existing desc already explains the section: reused as the
// subtitle (restyled muted, carries the subtitle class) instead of a new key.
const REUSED_DESCS = [
  'settings.language.desc',
  'settings.welcome.desc',
  'settings.join_verify.desc',
  'settings.auto_role.desc',
  'settings.automod.desc',
];

test('every new subtitle key exists, non-empty and translated in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of NEW_KEYS) {
      const value = bundle[key];
      assert.ok(typeof value === 'string' && value.length > 0, `${loc}: ${key}`);
      assert.notEqual(value, key, `${loc}: ${key} resolves`);
    }
    for (const key of REUSED_DESCS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: reused ${key}`);
    }
    // General log-switch intro reuses the existing switches_desc key.
    assert.ok(bundle['settings.page.switches_desc']?.length > 0, `${loc}: switches_desc`);
  }
});

test('SectionSubtitle is a muted one-line renderer', () => {
  assert.match(settingsPage, /const SectionSubtitle = \(\{ subtitleKey \}\) => \{/);
  const helper = settingsPage.slice(
    settingsPage.indexOf('const SectionSubtitle'),
    settingsPage.indexOf('const MotionToggle'),
  );
  assert.match(helper, /className="settings-section-subtitle"/);
  assert.match(helper, /color: 'var\(--text-muted\)'/);
  assert.match(helper, /\{t\(subtitleKey\)\}/);
});

test('reused desc paragraphs render as muted subtitles under their titles', () => {
  for (const key of REUSED_DESCS) {
    const pattern = new RegExp(
      `<p className="settings-section-subtitle" style=\\{\\{ color: 'var\\(--text-muted\\)', fontSize: '0\\.85rem', marginBottom: '\\d+px' \\}\\}>\\s*\\n\\s*\\{t\\('${key.replaceAll('.', '\\.')}'\\)\\}`,
    );
    assert.match(settingsPage, pattern, `${key} is the muted subtitle under its title`);
  }
});

test('giveaways, role menus and polls get a new subtitle right after the title', () => {
  for (const key of ['settings.giveaways.subtitle', 'settings.role_menus.subtitle', 'settings.polls.subtitle']) {
    assert.match(
      settingsPage,
      new RegExp(`<SectionSubtitle subtitleKey="${key.replaceAll('.', '\\.')}" />`),
      key,
    );
  }
  // Each sits between its section title </h2> and the pre-existing desc.
  for (const [title, sub] of [
    ['settings.giveaways.title', 'settings.giveaways.subtitle'],
    ['settings.role_menus.title', 'settings.role_menus.subtitle'],
    ['settings.polls.title', 'settings.polls.subtitle'],
  ]) {
    const titleAt = settingsPage.indexOf(`{t('${title}')}`);
    const subAt = settingsPage.indexOf(`subtitleKey="${sub}"`);
    assert.ok(titleAt > 0 && subAt > titleAt && subAt < titleAt + 400, `${sub} follows ${title}`);
  }
});

test('all 11 categories carry a subtitleKey and the pane renders it under the header', () => {
  const categoriesBlock = settingsPage.slice(
    settingsPage.indexOf('const CATEGORIES = ['),
    settingsPage.indexOf('];', settingsPage.indexOf('const CATEGORIES = [')),
  );
  for (const id of CATEGORY_IDS) {
    assert.ok(
      categoriesBlock.includes(`subtitleKey: 'settings.category.${id}.subtitle'`),
      `${id} subtitleKey`,
    );
  }
  assert.match(settingsPage, /\{activeCat\.subtitleKey && <SectionSubtitle subtitleKey=\{activeCat\.subtitleKey\} \/>\}/);
  assert.match(settingsPage, /<SectionSubtitle subtitleKey="settings\.category\.seviye\.subtitle" \/>/);
});

test('log-switch intro sits at the top of the category pane, exactly once', () => {
  const occurrences = settingsPage.match(/settings\.page\.switches_desc/g) || [];
  assert.equal(occurrences.length, 1, 'switches_desc rendered once (moved, not duplicated)');
  const paneStart = settingsPage.indexOf('<motion.div key={activeCategory}');
  const introAt = settingsPage.indexOf('subtitleKey="settings.page.switches_desc"');
  const pickerAt = settingsPage.indexOf("{t('settings.page.discord_log_channel')}");
  const headingAt = settingsPage.indexOf("{t('settings.page.switches_heading')}");
  assert.ok(paneStart > 0 && introAt > paneStart, 'intro inside the generic category pane');
  assert.ok(introAt < pickerAt, 'intro precedes the channel picker (top of pane)');
  assert.ok(introAt < headingAt, 'intro precedes the switches list');
});
