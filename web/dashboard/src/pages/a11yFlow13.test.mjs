import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import flowsEn from '../i18n/locales/en/flows.js';
import flowsDe from '../i18n/locales/de/flows.js';
import flowsFr from '../i18n/locales/fr/flows.js';
import flowsEs from '../i18n/locales/es/flows.js';
import flowsTr from '../i18n/locales/tr/flows.js';
import settingsEn from '../i18n/locales/en/settings.js';
import settingsDe from '../i18n/locales/de/settings.js';
import settingsFr from '../i18n/locales/fr/settings.js';
import settingsEs from '../i18n/locales/es/settings.js';
import settingsTr from '../i18n/locales/tr/settings.js';

const here = dirname(fileURLToPath(import.meta.url));
const settingsSource = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');
const flowsSource = readFileSync(join(here, 'FlowsPage.jsx'), 'utf8');
const editorSource = readFileSync(join(here, '../components/FlowGraphEditor.jsx'), 'utf8');
const cssSource = readFileSync(join(here, '../index.css'), 'utf8');

test('(1) Settings category nav items are real buttons with aria-current', () => {
  assert.match(settingsSource, /<motion\.button[\s\S]*?aria-current=\{isActive \? 'page' : undefined\}/);
  assert.match(settingsSource, /<motion\.button[\s\S]*?type="button"[\s\S]*?onClick=\{\(\) => setActiveCategory\(cat\.id\)\}/);
  assert.match(settingsSource, /<motion\.button[\s\S]*?onClick=\{\(\) => scrollToSettingsSection\('settings-section-welcome'\)\}/);
  assert.doesNotMatch(settingsSource, /<motion\.div\s+key=\{cat\.id\}/);
});

test('(2) inline outline:none is gone from Flows/editor inputs; global ring covers number inputs', () => {
  assert.doesNotMatch(flowsSource, /outline: 'none'/);
  assert.doesNotMatch(editorSource, /outline: 'none'/);
  assert.match(cssSource, /input:focus-visible, select:focus-visible, textarea:focus-visible/);
  assert.match(cssSource, /^input, select, textarea \{/m);
  assert.match(cssSource, /input:focus, select:focus, textarea:focus/);
  assert.doesNotMatch(cssSource, /input\[type="text"\], select, textarea/);
});

test('(3) opening visual editor moves focus into it; post-delete canvas is visibly focused with reachable Undo', () => {
  assert.match(flowsSource, /pendingEditorFocusRef\.current = true/);
  assert.match(flowsSource, /getElementById\('flow-editor-rule-select'\)/);
  assert.match(editorSource, /id="flow-editor-rule-select"/);
  assert.match(editorSource, /className="flow-canvas"/);
  assert.match(cssSource, /\.flow-canvas:focus/);
  assert.match(editorSource, /node_deleted_undo_hint/);
  // Undo button sits after the canvas in DOM order (Tab-forward), not only above the palette.
  const canvasIdx = editorSource.indexOf('className="flow-canvas"');
  const undoIdx = editorSource.indexOf("t('flows.graph_editor.undo_delete')");
  assert.ok(canvasIdx > 0 && undoIdx > canvasIdx, 'undo button after canvas');
  assert.match(editorSource, /onClick=\{undoDeleteNode\}/);
});

test('(4) pre-mounted polite live regions for Settings and Flows saves; no alert() in Settings saves', () => {
  assert.doesNotMatch(settingsSource, /\balert\(/);
  assert.match(settingsSource, /role="status" aria-live="polite" aria-atomic="true"/);
  assert.match(settingsSource, /role="alert" aria-live="assertive" aria-atomic="true"/);
  assert.match(settingsSource, /setSettingsStatus\(t\('settings\.page\.ticket_saved'\)\)/);
  assert.match(settingsSource, /setSettingsAlert\(t\('settings\.page\.ticket_save_failed'\)\)/);
  assert.match(settingsSource, /setSettingsStatus\(t\('settings\.page\.manual_setup_success'\)\)/);
  assert.match(flowsSource, /role="status" aria-live="polite" aria-atomic="true"/);
  assert.match(flowsSource, /setFlowStatus\(t\('flows\.rule_saved'/);
  assert.match(flowsSource, /setFlowStatus\(t\('flows\.rule_enabled'/);
  assert.match(flowsSource, /setFlowStatus\(t\('flows\.rule_disabled'/);
});

test('(5) Flows tablist has roving tabindex, arrow keys and tabpanel semantics', () => {
  assert.match(flowsSource, /role="tablist"/);
  assert.match(flowsSource, /id="flows-tab-list"[\s\S]*?aria-controls="flows-panel-list" tabIndex=\{viewTab === 'list' \? 0 : -1\}/);
  assert.match(flowsSource, /id="flows-tab-editor"[\s\S]*?aria-controls="flows-panel-editor" tabIndex=\{viewTab === 'editor' \? 0 : -1\}/);
  assert.match(flowsSource, /role="tabpanel" id="flows-panel-editor" aria-labelledby="flows-tab-editor"/);
  assert.match(flowsSource, /role="tabpanel" id="flows-panel-list" aria-labelledby="flows-tab-list"/);
  assert.match(flowsSource, /onViewTabKeyDown/);
  assert.match(flowsSource, /e\.key === 'ArrowRight'/);
  assert.match(flowsSource, /e\.key === 'ArrowLeft'/);
  assert.match(flowsSource, /e\.key === 'Home'/);
  assert.match(flowsSource, /e\.key === 'End'/);
});

test('(5) rule-name input has a real label and validation wiring with focus-to-field', () => {
  assert.match(flowsSource, /<label htmlFor="flow-name"[^>]*>/);
  assert.match(flowsSource, /<input id="flow-name"/);
  assert.match(flowsSource, /aria-invalid=\{formErrorField === 'flow-name' \? true : undefined\} aria-describedby=\{formErrorField === 'flow-name' \? 'flow-form-error' : undefined\}/);
  assert.match(flowsSource, /id="flow-form-error"/);
  assert.match(flowsSource, /setValidationError\(t\('flows\.error_name_required'\), 'flow-name'\)/);
  assert.match(flowsSource, /document\.getElementById\(fieldId\)\?\.focus/);
  assert.match(flowsSource, /flow-action-role-\$\{i\}/);
  assert.match(flowsSource, /flow-action-template-\$\{i\}/);
  assert.match(flowsSource, /flow-action-minutes-\$\{i\}/);
});

test('new a11y locale keys exist in all five locales', () => {
  const flowBundles = { en: flowsEn, de: flowsDe, fr: flowsFr, es: flowsEs, tr: flowsTr };
  const flowKeys = ['flows.name_label', 'flows.error_name_required', 'flows.rule_saved', 'flows.rule_enabled', 'flows.rule_disabled', 'flows.rule_deleted', 'flows.graph_editor.node_deleted_undo_hint'];
  for (const [loc, bundle] of Object.entries(flowBundles)) {
    for (const key of flowKeys) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
    }
  }
  const settingsBundles = { en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs, tr: settingsTr };
  for (const [loc, bundle] of Object.entries(settingsBundles)) {
    assert.ok(typeof bundle['settings.page.private_voice_deactivated'] === 'string' && bundle['settings.page.private_voice_deactivated'].length > 0, `${loc}: private_voice_deactivated`);
  }
});
