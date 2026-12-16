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
const read = (...parts) => readFileSync(join(here, ...parts), 'utf8');

const page = read('CommandManagementPage.jsx');
const css = read('CommandManagement.css');

const NEW_KEYS = [
  'pages.commandmgmt.state_on',
  'pages.commandmgmt.state_off',
  'pages.commandmgmt.no_search_results',
];
const CHANGED_KEYS = [
  'pages.commandmgmt.subtitle',
  'pages.commandmgmt.search_placeholder',
  'pages.commandmgmt.no_commands_found',
  ...NEW_KEYS,
];

test('first-glance keys exist, non-empty, placeholder parity in all five pages locales', () => {
  const locales = { en: pagesEn, tr: pagesTr, de: pagesDe, es: pagesEs, fr: pagesFr };
  const placeholders = (s) => [...String(s).matchAll(/\{\w+\}/g)].map((m) => m[0]).sort();
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of CHANGED_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].trim().length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
      assert.deepEqual(placeholders(bundle[key]), placeholders(pagesEn[key]), `${loc}: ${key} placeholders`);
    }
    // No bare old jargon in the changed copy of any locale.
    assert.ok(!/criteria|Kriterienkriterien|kritelere|criterios|critères/i.test(bundle['pages.commandmgmt.no_commands_found']), `${loc}: no_commands_found plain`);
    assert.ok(!/role-based access|rol bazlı|rollenbasierten|basado en roles|basé sur les rôles/i.test(bundle['pages.commandmgmt.subtitle']), `${loc}: subtitle plain`);
  }
});

test('en intro line states the verified toggle semantics truthfully (blocked, owner exception)', () => {
  // core/checks.py: is_enabled == 0 raises CommandDisabled; bot/guild owners
  // bypass the DB check earlier, so "blocked for members" + owner exception.
  const intro = pagesEn['pages.commandmgmt.subtitle'];
  assert.match(intro, /turns bot commands on or off/i);
  assert.match(intro, /blocked for members/i);
  assert.match(intro, /bot and server owners can still use it/i);
  assert.ok(!/hide/i.test(intro), 'intro must not claim disabling hides the command');
});

test('page renders the intro as the single line under the title', () => {
  assert.match(page, /<p className="cmdmgmt-intro"[^>]*>\s*\{t\('pages\.commandmgmt\.subtitle'\)\}/);
});

test('per-command state is a visible word label next to the toggle, not colour alone', () => {
  assert.match(page, /cmdmgmt-toggle-stack/);
  assert.match(page, /cmdmgmt-state-label \$\{cmd\.is_enabled \? 'is-on' : 'is-off'\}/);
  assert.match(page, /cmd\.is_enabled \? t\('pages\.commandmgmt\.state_on'\) : t\('pages\.commandmgmt\.state_off'\)/);
  assert.match(css, /\.cmdmgmt-state-label\s*\{/);
  assert.match(css, /\.cmdmgmt-state-label\.is-off\s*\{[^}]*border-style:\s*dashed/);
  // Category master toggle keeps its existing visible Open/Close word label.
  assert.match(page, /allEnabled \? t\('pages\.commandmgmt\.category_close_label'\) : t\('pages\.commandmgmt\.category_open_label'\)/);
});

test('disabled rows are muted but readable (0.78, was opaque 0.6 inline)', () => {
  assert.match(page, /cmd-card-disabled/);
  assert.match(page, /animate=\{\{ opacity: cmd\.is_enabled \? 1 : 0\.78, scale: 1 \}\}/);
  assert.ok(!/opacity: cmd\.is_enabled \? 1 : 0\.6/.test(page), 'old 0.6 muting gone');
  assert.match(css, /\.cmd-card-disabled\s*\{[^}]*opacity:\s*0\.78/);
});

test('search placeholder names scope and fields; not-found distinguishes search from empty category', () => {
  assert.match(pagesEn['pages.commandmgmt.search_placeholder'], /Search this category by name or description/i);
  assert.match(page, /aria-label=\{t\('pages\.commandmgmt\.search_placeholder'\)\}/);
  assert.match(page, /globalSearch\.trim\(\)\s*\n?\s*\? t\('pages\.commandmgmt\.no_search_results', \{ query: globalSearch\.trim\(\) \}\)/);
  assert.match(page, /: t\('pages\.commandmgmt\.no_commands_found'\)\}/);
  assert.match(pagesEn['pages.commandmgmt.no_search_results'], /\{query\}/);
  assert.match(pagesEn['pages.commandmgmt.no_search_results'], /clear the search/i);
});

test('category rail affordance: pressed state is semantic and a chevron marks it selectable', () => {
  // Categories are tabs (click swaps the grid below), not expandable groups,
  // so aria-pressed + a chevron is the truthful affordance; no aria-expanded.
  assert.match(page, /aria-pressed=\{activeCategory === cat\}/);
  assert.match(page, /<ChevronRight size=\{14\} aria-hidden="true"/);
  assert.ok(!/aria-expanded=\{activeCategory/.test(page), 'no false expansion semantics on category tabs');
});

test('no toggle/fetch/payload behaviour changed (source pins)', () => {
  assert.match(page, /axios\.post\(`\$\{API_BASE_URL\}\/commands\/\$\{activeGuildId\}`, \{\s*command_name: cmdToUpdate\.name,\s*is_enabled: cmdToUpdate\.is_enabled \? 1 : 0,\s*allowed_roles: JSON\.stringify\(cmdToUpdate\.allowed_roles\)\s*\}\)/);
  assert.match(page, /const toggleCommand = \(catName, cmdName\) => \{\s*if \(!canWrite\) return;/);
  assert.match(page, /onClick=\{\(\) => toggleCommand\(activeCategory, cmd\.name\)\}/);
  assert.match(page, /onClick=\{\(\) => toggleMasterCategory\(activeCategory\)\}/);
  assert.match(page, /disabled=\{!canWrite \|\| !cmd\.is_enabled\}/);
});
