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

const FIRST_GLANCE_KEYS = [
  'flows.first_glance_explainer', 'flows.summary_label', 'flows.summary_active',
  'flows.summary_not_live', 'flows.summary_paused', 'flows.summary_zero_write',
  'flows.summary_zero_readonly', 'flows.summary_zero_cta',
  'flows.tier_plain_l0', 'flows.tier_plain_l1', 'flows.tier_plain_l2', 'flows.tier_plain_l3',
  'flows.tier_title_l0', 'flows.tier_title_l1', 'flows.tier_title_l2', 'flows.tier_title_l3',
];

test('first-glance keys exist in all five locales with placeholders', () => {
  for (const [loc, dict] of Object.entries(LOCALES)) {
    for (const k of FIRST_GLANCE_KEYS) {
      assert.ok(dict[k] && dict[k].length > 3, `${loc} missing ${k}`);
    }
    for (const k of ['flows.summary_active', 'flows.summary_not_live', 'flows.summary_paused']) {
      assert.match(dict[k], /\{count\}/, `${loc} ${k} needs {count}`);
    }
    // Gate line must read in plain words, never the env-var names.
    for (const k of ['flows.gate_title', 'flows.gate_flow_enabled_on', 'flows.gate_flow_enabled_off', 'flows.gate_guild_suspended_yes', 'flows.gate_guild_suspended_no']) {
      assert.ok(!dict[k].includes('FLOW_ENABLED'), `${loc} ${k} still technical`);
      assert.ok(!dict[k].includes('FLOW_SUSPENDED_GUILDS'), `${loc} ${k} still technical`);
    }
  }
  // EN content pins from the verified core/flows.py semantics:
  // L0 message-only, L1 preview-required, L2 preview + second person.
  assert.match(en['flows.first_glance_explainer'], /voice channel/);
  assert.match(en['flows.first_glance_explainer'], /Welcome/);
  assert.match(en['flows.tier_plain_l0'], /message/i);
  assert.match(en['flows.tier_plain_l1'], /preview/i);
  assert.match(en['flows.tier_plain_l2'], /second person/);
  assert.match(en['flows.tier_title_l1'], /preview \(dry-run\)/);
  assert.match(en['flows.tier_title_l2'], /not the author/);
  assert.match(en['flows.gate_flow_enabled_on'], /flows are on/);
});

test('first-glance wiring: explainer, summary strip, plain tier chips, wizard anchor', () => {
  assert.match(flowsPageSource, /data-flows-explainer="true"/);
  assert.match(flowsPageSource, /flows\.first_glance_explainer/);
  assert.match(flowsPageSource, /data-flows-summary="true"/);
  assert.match(flowsPageSource, /flows\.summary_active', \{ count: flowSummaryCounts\.active \}/);
  assert.match(flowsPageSource, /flows\.summary_not_live', \{ count: flowSummaryCounts\.notLive \}/);
  assert.match(flowsPageSource, /flows\.summary_paused', \{ count: flowSummaryCounts\.paused \}/);
  assert.match(flowsPageSource, /r\.state === 'draft' \|\| r\.state === 'testing'/);
  assert.match(flowsPageSource, /flows\.summary_zero_write/);
  assert.match(flowsPageSource, /href="#flows-quick-create"/);
  assert.match(flowsPageSource, /id="flows-quick-create"/);
  assert.match(flowsPageSource, /badge\(tierChipLabel\(rule\.tier\), tierChipColor\(rule\.tier\), tierChipTitle\(rule\.tier\)\)/);
  assert.match(flowsPageSource, /badge\(tierChipLabel\(d\.action_tier\)/);
  assert.match(flowsPageSource, /badge\(tierChipLabel\(tierOf\(a\.kind\)\)/);
  assert.ok(!/badge\(rule\.tier,/.test(flowsPageSource), 'rule tier chip must not be the bare code');
  assert.ok(!/badge\(d\.action_tier,/.test(flowsPageSource), 'dry-run tier chip must not be the bare code');
  assert.ok(!flowsPageSource.includes('[${tier}]'), 'summaries must not show a bare [tier] code');
});
