import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import pagesEn from '../i18n/locales/en/pages.js';
import pagesTr from '../i18n/locales/tr/pages.js';
import pagesDe from '../i18n/locales/de/pages.js';
import pagesEs from '../i18n/locales/es/pages.js';
import pagesFr from '../i18n/locales/fr/pages.js';

const here = dirname(fileURLToPath(import.meta.url));
const page = readFileSync(join(here, 'FormManagementPage.jsx'), 'utf8');
const LOCALES = { en: pagesEn, tr: pagesTr, de: pagesDe, es: pagesEs, fr: pagesFr };
const NEW_KEYS = [
  'pages.formmgmt.empty_how',
  'pages.formmgmt.summon_hint',
];
const CLARIFIED_KEYS = [
  'pages.formmgmt.subtitle',
  'pages.formmgmt.empty_desc',
  'pages.formmgmt.summon_button',
  'pages.formmgmt.form_type_auto_publish',
  'pages.formmgmt.form_type_option_auto',
];

test('purpose line, empty-state how-to, and plain sublabels exist in all five locales', () => {
  for (const [loc, bundle] of Object.entries(LOCALES)) {
    for (const key of [...NEW_KEYS, ...CLARIFIED_KEYS]) {
      const value = bundle[key];
      assert.ok(typeof value === 'string' && value.trim().length > 0, `${loc}: ${key}`);
      assert.notEqual(value, key, `${loc}: ${key} resolves`);
    }
    // Verified Discord creation path: /form olustur (alias /form create)
    // in Commands/forms.py, alongside the web "Create New Form" path.
    assert.ok(bundle['pages.formmgmt.empty_how'].includes('/form olustur'), `${loc}: empty_how names the Discord command`);
    assert.ok(bundle['pages.formmgmt.empty_how'].includes('/form create'), `${loc}: empty_how names the alias`);
    // Cryptic "Summon" wording is gone from the row button in every locale.
    assert.ok(!bundle['pages.formmgmt.summon_button'].includes('Summon'), `${loc}: summon_button is plain`);
    // Purpose line says what forms are for and where members fill them in.
    assert.ok(bundle['pages.formmgmt.subtitle'].length > 40, `${loc}: subtitle explains the purpose`);
    assert.ok(!bundle['pages.formmgmt.empty_how'].includes('pages.formmgmt'), `${loc}: no raw key leaked`);
  }
});

test('page renders purpose line under title, how-to in empty state, hint on cards', () => {
  const titleAt = page.indexOf("t('pages.formmgmt.title')");
  const subtitleAt = page.indexOf("t('pages.formmgmt.subtitle')");
  assert.ok(titleAt >= 0 && subtitleAt > titleAt, 'subtitle renders under the title');

  const emptyTitleAt = page.indexOf("t('pages.formmgmt.empty_title')");
  const emptyHowAt = page.indexOf("t('pages.formmgmt.empty_how')");
  assert.ok(emptyTitleAt >= 0 && emptyHowAt > emptyTitleAt, 'empty state shows how the first form is created');

  const summonAt = page.indexOf("t('pages.formmgmt.summon_button')");
  const hintAt = page.indexOf("t('pages.formmgmt.summon_hint')");
  assert.ok(summonAt >= 0 && hintAt > summonAt, 'card shows a plain sublabel for the post/summon action');
});

test('existing actions are unchanged (no behavior change)', () => {
  assert.match(page, /onClick=\{\(\) => openSummon\(form\)\}/);
  assert.match(page, /onClick=\{\(\) => openEditModal\(form\)\}/);
  assert.match(page, /onClick=\{\(\) => handleDelete\(form\.form_id\)\}/);
  assert.ok(page.includes('axios.post(`${API_BASE_URL}/forms/${activeGuildId}`'), 'web create posts to /forms');
  assert.ok(page.includes('/summon`'), 'summon/publish still posts to /summon');
});
