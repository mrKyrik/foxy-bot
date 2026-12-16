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
const read = (rel) => readFileSync(join(srcRoot, rel), 'utf8');

const timePicker = read('components/GlobalTimePicker.jsx');
const roomAdmin = read('components/RoomAdminPanel.jsx');
const userLook = read('components/UserLookPanel.jsx');
const formMgmt = read('pages/FormManagementPage.jsx');
const login = read('pages/LoginPage.jsx');
const panelAuth = read('pages/PanelAuthPage.jsx');
const css = read('index.css');

const productFiles = [
  ['GlobalTimePicker', timePicker],
  ['RoomAdminPanel', roomAdmin],
  ['UserLookPanel', userLook],
  ['FormManagementPage', formMgmt],
  ['LoginPage', login],
  ['PanelAuthPage', panelAuth],
];

test('flow15: no alert() remains in the six former alert files', () => {
  for (const [name, source] of productFiles) {
    assert.doesNotMatch(source, /\balert\(/, `${name} must not call alert()`);
  }
});

test('flow15: errors use inline role=alert feedback with the existing localized keys', () => {
  // GlobalTimePicker: custom-range validation inside the dropdown.
  assert.match(timePicker, /setCustomError\(t\('logs\.timepicker\.end_after_start_alert'\)\)/);
  assert.match(timePicker, /role="alert"[^>]*>\{customError\}/);
  // RoomAdminPanel: delete/kick failures reuse the red banner pattern.
  assert.match(roomAdmin, /setActionError\(t\('pages\.roomadmin\.error_message'/);
  assert.match(roomAdmin, /setActionError\(t\('pages\.roomadmin\.delete_failed'\)\)/);
  assert.match(roomAdmin, /setActionError\(t\('pages\.roomadmin\.kick_failed'\)\)/);
  assert.match(roomAdmin, /role="alert"[^>]*>\{actionError\}/);
  // UserLookPanel: note/action failures reuse getRequestError into the banner.
  assert.match(userLook, /setActionError\(getRequestError\(err, t\('logs\.userlook\.note_add_error'\)\)\)/);
  assert.match(userLook, /setActionError\(getRequestError\(err, t\('logs\.userlook\.note_delete_error'\)\)\)/);
  assert.match(userLook, /setActionError\(t\('logs\.userlook\.action_failed'\)\)/);
  assert.match(userLook, /role="alert"[^>]*>\s*\{actionError\}/);
  // LoginPage: PKCE/login-start failure beside the forced-logout alert.
  assert.match(login, /setLoginError\(getRequestError\(err, t\('common\.login_start_failed'\)\)\)/);
  assert.match(login, /role="alert"[^>]*>\{loginError\}/);
  // FormManagementPage: page banner for delete/appeal, modal banner for summon.
  assert.match(formMgmt, /setLoadError\(t\('pages\.formmgmt\.error_delete'\)\)/);
  assert.match(formMgmt, /setLoadError\(t\('pages\.formmgmt\.appeal_already_exists'\)\)/);
  assert.match(formMgmt, /setSummonError\(t\('pages\.formmgmt\.error_select_summon_channel'\)\)/);
  assert.match(formMgmt, /setSummonError\(getRequestError\(error, t\('pages\.formmgmt\.error_summon_failed'\)\)\)/);
  assert.match(formMgmt, /role="alert"[^>]*>\s*\{summonError\}/);
  // PanelAuthPage: add/delete/update failures into the page alert banner.
  assert.match(panelAuth, /setActionError\(getRequestError\(err, t\('pages\.panelauth\.add_error'\)\)\)/);
  assert.match(panelAuth, /setActionError\(getRequestError\(err, t\('pages\.panelauth\.delete_error'\)\)\)/);
  assert.match(panelAuth, /setActionError\(getRequestError\(err, t\('pages\.panelauth\.update_error'\)\)\)/);
  assert.match(panelAuth, /role="alert"[^>]*>\s*\{actionError\}/);
});

test('flow15: successes use polite live-region feedback, never a blocking dialog', () => {
  assert.match(roomAdmin, /setActionStatus\(t\('pages\.roomadmin\.user_kicked'\)\)/);
  assert.match(roomAdmin, /role="status" aria-live="polite"[^>]*>\{actionStatus\}/);
  assert.match(userLook, /setActionStatus\(t\('logs\.userlook\.action_queued'\)\)/);
  assert.match(userLook, /role="status" aria-live="polite"[^>]*>\s*\{actionStatus\}/);
  assert.match(formMgmt, /setActionStatus\(t\('pages\.formmgmt\.summon_success'\)\)/);
  assert.match(formMgmt, /role="status" aria-live="polite"[^>]*>\s*\{actionStatus\}/);
});

test('flow15: PanelAuth delete is visible/operable on touch with a named accessible label', () => {
  // Confirm + semantics unchanged.
  assert.match(panelAuth, /window\.confirm\(t\('pages\.panelauth\.delete_confirm'\)\)/);
  assert.match(panelAuth, /onClick=\{\(\) => handleDelete\(p\.target_id\)\}/);
  // No hover-only affordance: at-rest visible styling + 44px touch target.
  assert.doesNotMatch(panelAuth, /panelauth-delete-btn[\s\S]*?onMouseEnter=/);
  assert.match(panelAuth, /className="panelauth-delete-btn"/);
  assert.match(panelAuth, /minWidth: '44px', minHeight: '44px'/);
  assert.match(panelAuth, /opacity: 1/);
  assert.match(panelAuth, /aria-label=\{t\('pages\.panelauth\.remove_permission_named', \{ name: getEntityName\(p\.target_id, p\.target_type\) \}\)\}/);
  // Shared hover:none rule keeps it opaque/red and 44px on touch devices.
  assert.match(css, /@media \(hover: none\) \{[\s\S]*?\.panelauth-delete-btn \{[\s\S]*?opacity: 1 !important;[\s\S]*?color: var\(--accent-red\) !important;[\s\S]*?min-width: 44px;[\s\S]*?min-height: 44px;/);
});

test('flow15: remove_permission_named exists in all five locales', () => {
  const bundles = { en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs, tr: pagesTr };
  for (const [loc, bundle] of Object.entries(bundles)) {
    const value = bundle['pages.panelauth.remove_permission_named'];
    assert.ok(typeof value === 'string' && value.includes('{name}'), `${loc}: remove_permission_named`);
  }
});
