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

// --- flow19: paged member search in the Panel Access pickers ---

test('flow19: member requests carry q/limit/offset and accept the envelope', () => {
  // Initial page and picker pages both send the paged params...
  assert.match(panelAuth, /params: \{ q: "", limit: MEMBER_PAGE_SIZE, offset: 0 \}/);
  assert.match(panelAuth, /params: \{ q, limit, offset \}/);
  assert.match(panelAuth, /const MEMBER_PAGE_SIZE = 50;/);
  // ...and the old bare-array assumption is gone in favour of the envelope
  // normaliser (which also tolerates the legacy bare list).
  assert.doesNotMatch(panelAuth, /Array\.isArray\(membersRes\.data\) \? membersRes\.data : \[\]/);
  assert.match(panelAuth, /normalizeMembersEnvelope\(membersRes\.data\)\.members/);
  assert.match(panelAuth, /if \(Array\.isArray\(data\)\)/);
  assert.match(panelAuth, /if \(data && Array\.isArray\(data\.members\)\)/);
  assert.match(panelAuth, /matched: typeof data\.matched === "number" \? data\.matched : data\.members\.length/);
});

test('flow19: search is debounced, pages append deduped by id', () => {
  assert.match(panelAuth, /const MEMBER_SEARCH_DEBOUNCE_MS = 250;/);
  assert.match(panelAuth, /setTimeout\(async \(\) => \{[\s\S]*?await searchFn\(\{ q: query, limit: MEMBER_PAGE_SIZE, offset: 0 \}\)/);
  assert.match(panelAuth, /\}, MEMBER_SEARCH_DEBOUNCE_MS\);/);
  assert.match(panelAuth, /await searchFn\(\{ q, limit: MEMBER_PAGE_SIZE, offset \}\)/);
  assert.match(panelAuth, /items: dedupeMembersById\(prev\.items, page\.members\), search: searchFn/);
  assert.match(panelAuth, /const seen = new Set\(existing\.map\(\(m\) => m\.id\)\);/);
  assert.match(panelAuth, /if \(!member \|\| !member\.id \|\| seen\.has\(member\.id\)\) continue;/);
  // Scrolling the existing listbox to the bottom loads the next page.
  assert.match(panelAuth, /onScroll=\{isRemote \? onListboxScroll : undefined\}/);
  assert.match(panelAuth, /el\.scrollTop \+ el\.clientHeight >= el\.scrollHeight - 8/);
});

test('flow19: role picker is untouched — paging only for the user picker', () => {
  assert.match(panelAuth, /onPagedSearch=\{newTargetType === "user" \? fetchMembersPage : undefined\}/);
  assert.match(panelAuth, /const isRemote = type === "user" && typeof onPagedSearch === "function";/);
  // The previous client-side filter survives verbatim for non-remote rows.
  assert.match(panelAuth, /const filteredItems = isRemote \? remoteItems : items\.filter\(\(item\) => \{\s*const name = type === "role" \? item\.name : item\.username;\s*return name\.toLowerCase\(\)\.includes\(query\.toLowerCase\(\)\);/);
});

test('flow19: failed or empty paged responses degrade to the existing empty state', () => {
  // First-page failure clears rows; the pre-existing no_results copy renders.
  assert.match(panelAuth, /catch \{\s*if \(seq !== requestSeqRef\.current\) return;\s*\/\/ Degrade to the existing empty state below, never a crash\.\s*setRemoteState\(\{ items: \[\], search: searchFn \}\);/);
  assert.match(panelAuth, /t\('pages\.panelauth\.no_results'\)/);
  // Malformed payloads normalise to an empty page instead of throwing.
  assert.match(panelAuth, /return \{ members: \[\], matched: 0, total: 0 \};/);
  // A failed later page keeps loaded rows and stops paging.
  assert.match(panelAuth, /remoteMatchedRef\.current = remoteOffsetRef\.current;/);
});

test('flow19: guild switches invalidate in-flight member pages', () => {
  assert.match(panelAuth, /const fetchMembersPage = useCallback\(async \(\{ q, limit, offset \}\) => \{[\s\S]*?\}, \[activeGuildId\]\);/);
  assert.match(panelAuth, /if \(seq !== requestSeqRef\.current\) return;/);
  assert.match(panelAuth, /const remoteItems = remoteState\.search === onPagedSearch \? remoteState\.items : \[\];/);
});

test('flow19: every other discord-members consumer stays a bare default call', () => {
  const bareFiles = [
    'pages/FlowsPage.jsx',
    'pages/SettingsPage.jsx',
    'pages/InviteLogPage.jsx',
    'pages/AnalyticsPage.jsx',
    'components/UserLookPanel.jsx',
  ];
  for (const rel of bareFiles) {
    const src = readFileSync(join(srcRoot, rel), 'utf8');
    assert.match(src, /discord-members\/\$\{activeGuildId\}`/, `${rel} still calls discord-members`);
    assert.doesNotMatch(src, /discord-members\/\$\{activeGuildId\}\?/, `${rel} must not send paged params`);
    assert.doesNotMatch(src, /discord-members[^`]*`[^)]*params:/, `${rel} must not pass axios params`);
  }
});
