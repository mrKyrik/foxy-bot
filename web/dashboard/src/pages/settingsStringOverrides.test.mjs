import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import pagesTr from '../i18n/locales/tr/pages.js';
import pagesEn from '../i18n/locales/en/pages.js';
import pagesDe from '../i18n/locales/de/pages.js';
import pagesFr from '../i18n/locales/fr/pages.js';
import pagesEs from '../i18n/locales/es/pages.js';
import { fillWelcomePlaceholders, WELCOME_PREVIEW_SAMPLES } from '../utils/welcomePreview.js';

const here = dirname(fileURLToPath(import.meta.url));
const pageSource = readFileSync(join(here, 'StringOverridesPage.jsx'), 'utf8');

// The curated overridable keys (core/string_overrides.OVERRIDABLE_KEYS).
const OVERRIDABLE_KEYS = [
  'tour.welcome_title',
  'tour.welcome_body',
  'tour.welcome_guidance',
  'tour.footer_private',
  'events.welcome_ping',
];

function slug(key) {
  return key.replace(/\./g, '_');
}

test('custom-strings label/hint/default keys exist in all five locales', () => {
  const locales = { tr: pagesTr, en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs };
  const extra = ['pages.stringovr.current_default_label', 'pages.stringovr.blank_hint', 'pages.stringovr.same_values_hint', 'pages.stringovr.default_badge'];
  for (const key of OVERRIDABLE_KEYS) {
    extra.push(`pages.stringovr.label_${slug(key)}`, `pages.stringovr.hint_${slug(key)}`);
  }
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const k of extra) {
      assert.ok(typeof bundle[k] === 'string' && bundle[k].length > 0, `${loc}: ${k}`);
      assert.notEqual(bundle[k], k, `${loc}: ${k}`);
    }
    // Labels/hints are per-key human text, never the raw dotted key.
    for (const key of OVERRIDABLE_KEYS) {
      assert.notEqual(bundle[`pages.stringovr.label_${slug(key)}`], key, `${loc}: label for ${key}`);
      assert.ok(bundle[`pages.stringovr.hint_${slug(key)}`].length >= 40, `${loc}: hint for ${key} describes when it appears`);
    }
  }
});

test('StringOverridesPage maps every key to a human label and a when-it-appears hint', () => {
  for (const key of OVERRIDABLE_KEYS) {
    assert.match(pageSource, new RegExp(`'${key.replace('.', '\\.')}': \\{`), key);
    assert.match(pageSource, new RegExp(`label_${slug(key)}`), key);
    assert.match(pageSource, new RegExp(`hint_${slug(key)}`), key);
  }
  // Label is a real <label> bound to the textarea, hint is wired via aria-describedby.
  assert.match(pageSource, /<label htmlFor=\{`stringovr-\$\{entry\.key\}`\}/);
  assert.match(pageSource, /aria-describedby=/);
  assert.match(pageSource, /t\(meta\.labelKey\)/);
  assert.match(pageSource, /t\(meta\.hintKey\)/);
});

test('current default text from the API is previewed, raw key demoted to a small caption', () => {
  assert.match(pageSource, /entry\.default_text/);
  assert.match(pageSource, /t\('pages\.stringovr\.current_default_label'\)/);
  assert.match(pageSource, /fillWelcomePlaceholders\(/);
  assert.match(pageSource, /placeholder=\{fillWelcomePlaceholders\(/);
  // The bare "(default text)" placeholder is only the no-API fallback now.
  assert.doesNotMatch(pageSource, /placeholder=\{t\('pages\.stringovr\.default_placeholder'\)\}/);
  // Raw key survives only as a small secondary caption.
  assert.match(pageSource, /fontSize: '0\.75rem'/);
  assert.match(pageSource, /<code>\{entry\.key\}<\/code>/);
});

test('Save/Reset semantics are unchanged', () => {
  assert.match(pageSource, /axios\.post\(`\$\{API_BASE_URL\}\/string-overrides\/\$\{activeGuildId\}`, \{ key, text: drafts\[key\] \|\| '' \}\)/);
  assert.match(pageSource, /axios\.delete\(`\$\{API_BASE_URL\}\/string-overrides\/\$\{activeGuildId\}\/\$\{key\}`\)/);
  assert.match(pageSource, /onClick=\{\(\) => handleSave\(entry\.key\)\}/);
  assert.match(pageSource, /onClick=\{\(\) => handleDelete\(entry\.key\)\}/);
  assert.match(pageSource, /const canWrite = guildPermission === 'owner' \|\| guildPermission === 'write';/);
  assert.match(pageSource, /disabled=\{!canWrite\}/);
});

test('preview fill parity: per-field placeholders mirror the bot exactly', () => {
  const all = 'A {member} B {guild} C {mention}';
  const { member, guild, mention } = WELCOME_PREVIEW_SAMPLES;
  assert.equal(fillWelcomePlaceholders(all, 'tour.welcome_title'), `A ${member} B ${guild} C {mention}`);
  assert.equal(fillWelcomePlaceholders(all, 'tour.welcome_body'), `A ${member} B ${guild} C ${mention}`);
  assert.equal(fillWelcomePlaceholders(all, 'tour.welcome_guidance'), all);
  assert.equal(fillWelcomePlaceholders(all, 'tour.footer_private'), all);
  assert.equal(fillWelcomePlaceholders(all, 'events.welcome_ping'), `A {member} B {guild} C ${mention}`);
});

test('live welcome embed mock is wired: render, click-to-focus, sync, blank=default+badge', () => {
  // Mock renders above the fields (mobile order) with ping bubble + embed parts.
  assert.match(pageSource, /className="welcome-preview-mock"/);
  assert.ok(pageSource.indexOf('welcome-preview-mock') < pageSource.indexOf('keys.map'), 'mock sits above the field list');
  for (const key of OVERRIDABLE_KEYS) {
    assert.match(pageSource, new RegExp(`data-preview-field="${key.replace('.', '\\.')}"`), key);
    assert.match(pageSource, new RegExp(`focusField\\('${key.replace('.', '\\.')}'\\)`), key);
  }
  // Click -> focus + scroll + highlight on the labelled textarea.
  assert.match(pageSource, /document\.getElementById\(`stringovr-\$\{key\}`\)/);
  assert.match(pageSource, /el\.focus\(\)/);
  assert.match(pageSource, /scrollIntoView\(\{ behavior: 'smooth', block: 'center' \}\)/);
  assert.match(pageSource, /highlightedKey === entry\.key/);
  // Live sync: mock text derives from drafts (or default_text when blank).
  assert.match(pageSource, /const draft = drafts\[key\] \|\| ''/);
  assert.match(pageSource, /entry\.default_text/);
  assert.match(pageSource, /fillWelcomePlaceholders\(raw, key\)/);
  // Blank fields show the "default" badge in the mock.
  assert.match(pageSource, /isDefault && defaultBadge/);
  assert.match(pageSource, /t\('pages\.stringovr\.default_badge'\)/);
  // Textareas remain the labelled entry points (mock is complementary).
  assert.match(pageSource, /<label htmlFor=\{`stringovr-\$\{entry\.key\}`\}/);
});
