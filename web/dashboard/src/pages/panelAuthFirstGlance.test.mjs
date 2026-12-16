import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import pagesEn from '../i18n/locales/en/pages.js';
import pagesDe from '../i18n/locales/de/pages.js';
import pagesFr from '../i18n/locales/fr/pages.js';
import pagesEs from '../i18n/locales/es/pages.js';
import pagesTr from '../i18n/locales/tr/pages.js';

const here = dirname(fileURLToPath(import.meta.url));
const srcRoot = join(here, '..');
const panelAuth = readFileSync(join(srcRoot, 'pages/PanelAuthPage.jsx'), 'utf8');

const bundles = { en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs, tr: pagesTr };
const NEW_KEYS = [
  'pages.panelauth.summary_line',
  'pages.panelauth.summary_role_note',
  'pages.panelauth.highest_wins_note',
  'pages.panelauth.tier_read_chip',
  'pages.panelauth.tier_write_chip',
];

test('flow18: plain summary + two-tier explainer sit in the header, above the add form', () => {
  const formIdx = panelAuth.indexOf("t('pages.panelauth.new_rule_title')");
  assert.ok(formIdx > 0, 'add-form heading must exist');
  for (const key of [
    'pages.panelauth.summary_line',
    'pages.panelauth.summary_role_note',
    'pages.panelauth.entry_gate_note',
    'pages.panelauth.highest_wins_note',
    'pages.panelauth.revoke_note',
  ]) {
    const idx = panelAuth.indexOf(`t('${key}'`);
    assert.ok(idx > 0 && idx < formIdx, `${key} must render before the add form (header area)`);
  }
  // The revoke note was moved up, not duplicated in the table footer.
  assert.equal(panelAuth.split("t('pages.panelauth.revoke_note'").length - 1, 1);
});

test('flow18: summary counts are derived from the loaded permission rows only', () => {
  assert.match(panelAuth, /permissions\.filter\(\(p\) => p\?\.permission_level === "write"\)\.length/);
  assert.match(panelAuth, /permissions\.filter\(\(p\) => p\?\.permission_level === "read"\)\.length/);
  assert.match(
    panelAuth,
    /t\('pages\.panelauth\.summary_line', \{ writeCount: writeRuleCount, readCount: readRuleCount, totalCount: permissions\.length \}\)/,
  );
});

test('flow18: every listed person/role carries a visible text tier chip, never color-only', () => {
  // Chip sits beside the entity name inside each permission row.
  const nameIdx = panelAuth.indexOf('getEntityName(p.target_id, p.target_type)');
  const chipIdx = panelAuth.indexOf('data-tier-chip=');
  assert.ok(nameIdx > 0 && chipIdx > nameIdx && chipIdx - nameIdx < 1200, 'chip must render next to the listed name');
  assert.match(panelAuth, /data-tier-chip=\{p\.permission_level === "write" \? "write" : "read"\}/);
  assert.match(panelAuth, /p\.permission_level === "write" \? t\('pages\.panelauth\.tier_write_chip'\) : t\('pages\.panelauth\.tier_read_chip'\)/);
});

test('flow18: new panelauth keys exist in all five locales with matching placeholders', () => {
  for (const [loc, bundle] of Object.entries(bundles)) {
    for (const key of NEW_KEYS) {
      assert.equal(typeof bundle[key], 'string', `${loc}: ${key} must be a string`);
      assert.ok(bundle[key].length > 0, `${loc}: ${key} must be non-empty`);
    }
    const summary = bundle['pages.panelauth.summary_line'];
    for (const ph of ['{writeCount}', '{readCount}', '{totalCount}']) {
      assert.ok(summary.includes(ph), `${loc}: summary_line must carry ${ph}`);
    }
    assert.notEqual(
      bundle['pages.panelauth.tier_read_chip'],
      bundle['pages.panelauth.tier_write_chip'],
      `${loc}: tier chips must use different words`,
    );
  }
  assert.match(bundles.en['pages.panelauth.summary_line'], /server owner can always edit/i);
  assert.match(bundles.en['pages.panelauth.tier_write_chip'], /can edit/i);
  assert.match(bundles.en['pages.panelauth.tier_read_chip'], /read-only/i);
});

test('flow18: no permission-behavior change — grant/update/delete calls unchanged', () => {
  assert.match(panelAuth, /axios\.post\(`\$\{API_BASE_URL\}\/panel_auth\/\$\{activeGuildId\}`, \{[^}]*permission_level: newPermission/);
  assert.match(panelAuth, /axios\.post\(`\$\{API_BASE_URL\}\/panel_auth\/\$\{activeGuildId\}`, \{[^}]*permission_level: newLevel/);
  assert.match(panelAuth, /axios\.delete\(\s*`[^`]*\/panel_auth\/[^`]*\/\$\{targetId\}`/);
  assert.match(panelAuth, /window\.confirm\(t\('pages\.panelauth\.delete_confirm'\)\)/);
});
