import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import {
  FLOW_SAVE_ERROR_CODES, parseFlowSaveError, flowSaveErrorI18nKey,
  localizeFlowSaveError, findLikelyOffendingNode, findLikelyOffendingFormIssue,
} from '../components/flowSaveErrors.js';
import {
  firstTextChannelId, withChannelIsDefault, applyChannelIsDefaultsToNodes,
} from '../components/flowCatalog.js';
import en from '../i18n/locales/en/flows.js';
import tr from '../i18n/locales/tr/flows.js';
import de from '../i18n/locales/de/flows.js';
import es from '../i18n/locales/es/flows.js';
import fr from '../i18n/locales/fr/flows.js';

const here = dirname(fileURLToPath(import.meta.url));
const flowsPageSource = readFileSync(join(here, 'FlowsPage.jsx'), 'utf8');
const graphEditorSource = readFileSync(join(here, '../components/FlowGraphEditor.jsx'), 'utf8');
const LOCALES = { en, tr, de, es, fr };

test('save-error dictionary covers every code in all five locales', () => {
  assert.ok(FLOW_SAVE_ERROR_CODES.length >= 40);
  for (const [loc, dict] of Object.entries(LOCALES)) {
    for (const code of FLOW_SAVE_ERROR_CODES) {
      const v = dict[`flows.save_error.${code}`];
      assert.ok(v && typeof v === 'string' && v.length > 10, `${loc} missing flows.save_error.${code}`);
      assert.ok(!v.includes(`(${code})`), `${loc} ${code} sentence must not be the verbatim code`);
    }
    for (const k of [
      'flows.save_error.unknown', 'flows.save_error_likely_node',
      'flows.save_error_likely_node_no_field', 'flows.save_error_likely_form_field',
      'flows.dry_run_synthetic_note', 'flows.error_literal_required',
      'flows.error_emoji_required', 'flows.emoji_hint',
    ]) {
      assert.ok(dict[k], `${loc} missing ${k}`);
    }
    // L2 disclosure: approver != author + guild owner, no false preview-only copy.
    assert.match(dict['flows.graph_editor.l2_note'], /3600/);
    assert.ok(!/enabled after a preview;/.test(dict['flows.graph_editor.l2_note'].replace('after a preview,', 'after a preview;')), loc);
    assert.ok(!dict['flows.graph_editor.footer_note'].includes('verbatim'), loc);
    assert.ok(!dict['flows.graph_editor.footer_note'].includes('aynen'), loc);
  }
  assert.match(en['flows.graph_editor.l2_note'], /not the rule's author must enable/);
  assert.match(en['flows.graph_editor.l2_note'], /guild owner/);
  assert.match(en['flows.dry_run_synthetic_note'], /sample event from this rule itself/);
});

test('parseFlowSaveError reads current string detail and future object detail', () => {
  assert.deepEqual(
    parseFlowSaveError({ response: { data: { detail: 'Invalid graph (bad_condition).' } } }),
    { code: 'bad_condition', nodeId: null, field: null },
  );
  assert.equal(parseFlowSaveError('Invalid rule (bad_emoji).').code, 'bad_emoji');
  assert.equal(parseFlowSaveError('branching').code, 'branching');
  assert.deepEqual(
    parseFlowSaveError({ response: { data: { detail: { code: 'bad_template', node_id: 'a1', field: 'template' } } } }),
    { code: 'bad_template', nodeId: 'a1', field: 'template' },
  );
  assert.equal(parseFlowSaveError(null).code, null);
  assert.equal(flowSaveErrorI18nKey('bad_condition'), 'flows.save_error.bad_condition');
  assert.equal(flowSaveErrorI18nKey('nope'), 'flows.save_error.unknown');
});

test('localizeFlowSaveError never returns the verbatim Invalid graph string', () => {
  const t = (k) => en[k] || k;
  const s = localizeFlowSaveError({ response: { data: { detail: 'Invalid graph (bad_action_params).' } } }, t, 'fallback');
  assert.equal(s, en['flows.save_error.bad_action_params']);
  assert.ok(!s.includes('Invalid graph'));
  const unknown = localizeFlowSaveError('Invalid graph (weird_code).', t, 'fallback');
  assert.match(unknown, /could not be saved/);
  assert.match(unknown, /weird_code/); // diagnostic context only, after the sentence
});

test('likely-offending heuristic points at the empty required field', () => {
  const nodes = [
    { id: 'trigger', type: 'trigger', kind: 'message_created', params: {} },
    { id: 'c1', type: 'condition', kind: 'channel_is', params: { channel_id: '' } },
    { id: 'c2', type: 'condition', kind: 'content_contains', params: { literal: 'selam' } },
    { id: 'a1', type: 'action', kind: 'add_reaction', params: { emoji: '' } },
  ];
  assert.deepEqual(findLikelyOffendingNode(nodes, 'bad_condition'), { nodeId: 'c1', field: 'channel_id' });
  assert.deepEqual(findLikelyOffendingNode(nodes, 'bad_action_params'), { nodeId: 'a1', field: 'emoji' });
  assert.deepEqual(findLikelyOffendingNode(nodes, 'bad_trigger_kind'), { nodeId: 'trigger', field: null });
  const form = {
    conditions: [{ kind: 'content_contains', literal: '' }],
    actions: [{ kind: 'add_reaction', emoji: '👋' }],
  };
  assert.deepEqual(findLikelyOffendingFormIssue(form, 'bad_condition'),
    { section: 'condition', index: 0, kind: 'content_contains', field: 'literal' });
});

test('channel_is default preselects first text channel, never voice/event', () => {
  const channels = [
    { id: 'v1', name: 'voice', kind: 'voice' },
    { id: 't1', name: 'general', kind: 'text' },
    { id: 't2', name: 'random', kind: 'text' },
  ];
  assert.equal(firstTextChannelId(channels), 't1');
  assert.equal(firstTextChannelId([{ id: 'v1', kind: 'voice' }]), '');
  assert.deepEqual(withChannelIsDefault({ channel_id: '' }, 'channel_is', channels), { channel_id: 't1' });
  assert.deepEqual(withChannelIsDefault({ channel_id: 't2' }, 'channel_is', channels), { channel_id: 't2' });
  assert.deepEqual(withChannelIsDefault({}, 'send_message', channels), {});
  const nodes = [
    { id: 'c1', type: 'condition', kind: 'channel_is', params: { channel_id: '' } },
    { id: 'a1', type: 'action', kind: 'send_message', params: { channel_id: '' } },
  ];
  const filled = applyChannelIsDefaultsToNodes(nodes, channels);
  assert.equal(filled[0].params.channel_id, 't1');
  assert.equal(filled[1].params.channel_id, ''); // actions keep "event channel"
  assert.equal(applyChannelIsDefaultsToNodes(filled, channels), filled); // same ref, no loop
});

test('editor wiring: localized save errors, highlight, channel trap, stale clearing, synthetic note', () => {
  assert.match(graphEditorSource, /applySaveError\(e, 'flows\.graph_editor\.error_save'\)/);
  assert.match(graphEditorSource, /setOffendingNode\(likely\)/);
  assert.match(graphEditorSource, /offendingNode\?\.nodeId === node\.id/);
  assert.match(graphEditorSource, /withChannelIsDefault\(defaultParams\(kind\), kind, channels\)/);
  assert.match(graphEditorSource, /applyChannelIsDefaultsToNodes\(nodes, channels\)/);
  // channel_is picker no longer offers the empty event-channel option.
  assert.match(graphEditorSource, /node\.kind !== 'channel_is' && <option value="">\{t\('flows\.graph_editor\.param_channel_event'\)\}/);
  assert.match(graphEditorSource, /child\.kind !== 'channel_is'/);
  // Stale preview clearing on any edit (markDirty) and on undo.
  assert.match(graphEditorSource, /const markDirty = \(\) => \{ setDirty\(true\); setDryResult\(null\); setOffendingNode\(null\); \}/);
  assert.match(graphEditorSource, /flows\.dry_run_synthetic_note/);
  assert.match(graphEditorSource, /flows\.emoji_hint/);
  assert.ok(!graphEditorSource.includes('shown verbatim'));
});

test('list/form wiring: literal + emoji inputs, payload, labels, localized errors, stale clearing', () => {
  // Real inputs when the kinds are selected.
  assert.match(flowsPageSource, /CONTENT_CONDITION_KINDS_FORM\.includes\(c\.kind\)/);
  assert.match(flowsPageSource, /a\.kind === 'add_reaction' && \(/);
  assert.match(flowsPageSource, /flows\.emoji_hint/);
  // buildPayload carries literal / emoji instead of dropping them.
  assert.match(flowsPageSource, /return \{ kind: c\.kind, literal: c\.literal \|\| '' \}/);
  assert.match(flowsPageSource, /return \{ kind: a\.kind, emoji: a\.emoji \|\| ''/);
  // Labels resolve (no raw add_reaction / content_contains fallback).
  assert.match(flowsPageSource, /add_reaction: 'flows\.graph_editor\.action_add_reaction'/);
  assert.match(flowsPageSource, /content_contains: 'flows\.graph_editor\.condition_content_contains'/);
  // Client validation + localized server error with likely-field suffix.
  assert.match(flowsPageSource, /flows\.error_literal_required/);
  assert.match(flowsPageSource, /flows\.error_emoji_required/);
  assert.match(flowsPageSource, /localizeFlowSaveError\(error, t, t\('flows\.error_save'\)\)/);
  assert.match(flowsPageSource, /flows\.save_error_likely_form_field/);
  // Stale dry-run cleared when the form is edited; synthetic disclosure shown.
  assert.match(flowsPageSource, /useEffect\(\(\) => \{ setDryRunResult\(null\); \}, \[formData\]\)/);
  assert.match(flowsPageSource, /flows\.dry_run_synthetic_note/);
});
