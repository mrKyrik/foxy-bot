import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import {
  FLOW_SAVE_ERROR_CODES, parseFlowSaveError, flowSaveErrorI18nKey,
  localizeFlowSaveError,
} from '../components/flowSaveErrors.js';
import en from '../i18n/locales/en/flows.js';
import tr from '../i18n/locales/tr/flows.js';
import de from '../i18n/locales/de/flows.js';
import es from '../i18n/locales/es/flows.js';
import fr from '../i18n/locales/fr/flows.js';

const here = dirname(fileURLToPath(import.meta.url));
const flowsPageSource = readFileSync(join(here, 'FlowsPage.jsx'), 'utf8');
const graphEditorSource = readFileSync(join(here, '../components/FlowGraphEditor.jsx'), 'utf8');
const LOCALES = { en, tr, de, es, fr };
const NEW_KEYS = [
  'flows.l2_explainer_title', 'flows.l2_explainer_body',
  'flows.save_error.l2_self_approval_denied',
  'flows.graph_editor.edit_enabled_warning', 'flows.dry_run_audit_note',
];

test('honesty keys exist in all five locales', () => {
  for (const [loc, dict] of Object.entries(LOCALES)) {
    for (const k of NEW_KEYS) {
      assert.ok(dict[k] && dict[k].length > 10, `${loc} missing ${k}`);
    }
    assert.match(dict['flows.l2_explainer_body'], /\{tier\}/, loc);
    assert.ok(!dict['flows.save_error.l2_self_approval_denied'].includes('(l2_self_approval_denied)'), loc);
    assert.match(dict['flows.dry_run_audit_note'], /dry_run/, loc);
  }
  // EN content pins: who may enable, what Enable does, demotion wording.
  assert.match(en['flows.l2_explainer_body'], /guild owner who is not the rule's author/);
  assert.match(en['flows.l2_explainer_body'], /Pressing Enable records/);
  assert.match(en['flows.l2_explainer_body'], /tier \{tier\}/);
  assert.match(en['flows.graph_editor.edit_enabled_warning'], /back to testing \(draft\)/);
  assert.match(tr['flows.graph_editor.edit_enabled_warning'], /kaydetmek kuralı testing durumuna çeker/);
});

test('l2_self_approval_denied is in the save-error dictionary and localizes', () => {
  assert.ok(FLOW_SAVE_ERROR_CODES.includes('l2_self_approval_denied'));
  assert.equal(flowSaveErrorI18nKey('l2_self_approval_denied'), 'flows.save_error.l2_self_approval_denied');
  const err = { response: { data: { detail: 'Enable denied (l2_self_approval_denied).' } } };
  assert.equal(parseFlowSaveError(err).code, 'l2_self_approval_denied');
  const t = (k) => en[k] || k;
  const s = localizeFlowSaveError(err, t, 'fallback');
  assert.equal(s, en['flows.save_error.l2_self_approval_denied']);
  assert.ok(!s.includes('l2_self_approval_denied'));
  assert.ok(!s.includes('Enable denied'));
});

test('graph editor wiring: L2 explainer, demotion warning, audit footer, enable localization', () => {
  assert.match(graphEditorSource, /graphTier === 'L2' \|\| rule\?\.tier === 'L2'/);
  assert.match(graphEditorSource, /flows\.l2_explainer_title/);
  assert.match(graphEditorSource, /flows\.l2_explainer_body', \{ tier: graphTier/);
  assert.match(graphEditorSource, /ruleId && rule\?\.state === 'enabled'/);
  assert.match(graphEditorSource, /flows\.graph_editor\.edit_enabled_warning/);
  assert.match(graphEditorSource, /flows\.dry_run_audit_note/);
  assert.match(graphEditorSource, /parseFlowSaveError\(e\)\.code === 'l2_self_approval_denied'/);
  assert.match(graphEditorSource, /localizeFlowSaveError\(e, t, t\('flows\.graph_editor\.error_enable'\)\)/);
});

test('list/form wiring: L2 note on card and form, audit footer, enable localization', () => {
  assert.match(flowsPageSource, /rule\.tier === 'L2' && \(/);
  assert.match(flowsPageSource, /flows\.l2_explainer_body', \{ tier: rule\.tier \}/);
  assert.match(flowsPageSource, /formData\.actions\.some\(\(a\) => tierOf\(a\.kind\) === 'L2'\)/);
  assert.match(flowsPageSource, /flows\.l2_explainer_title/);
  assert.match(flowsPageSource, /flows\.dry_run_audit_note/);
  assert.match(flowsPageSource, /parseFlowSaveError\(error\)\.code === 'l2_self_approval_denied'/);
  assert.match(flowsPageSource, /localizeFlowSaveError\(error, t, t\('flows\.error_enable'\)\)/);
});
