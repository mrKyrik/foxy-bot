import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const src = readFileSync(join(here, '../components/FlowGraphEditor.jsx'), 'utf8');
const LOCALES = ['en', 'de', 'es', 'fr', 'tr'];

const loadLocale = async (loc) => (await import(`../i18n/locales/${loc}/flows.js`)).default;

test('blankGraph seed is trigger-only message_created (no level_up/action seed)', () => {
  const m = src.match(/const blankGraph = \(\) => \(\{([\s\S]*?)\n\}\);/);
  assert.ok(m, 'blankGraph definition found');
  const body = m[1];
  assert.match(body, /id: 'trigger', type: 'trigger', kind: 'message_created'/);
  assert.match(body, /edges: \[\]/);
  assert.ok(!body.includes('level_up'), 'no level_up seed kind');
  assert.ok(!body.includes('action1'), 'no seeded action node');
  assert.ok(!body.includes('send_message'), 'no seeded send_message action');
});

test('existing-trigger palette click selects it and shows a localized notice, without switching kind', () => {
  const start = src.indexOf("if (type === 'trigger')");
  assert.ok(start >= 0);
  const branch = src.slice(start, src.indexOf("const node = { id: 'trigger'", start));
  assert.match(branch, /setSelectedId\(existing\.id\)/);
  assert.match(branch, /flows\.graph_editor\.trigger_already_exists/);
  assert.match(branch, /existing: eventLabel\(existing\.kind\), requested: eventLabel\(kind\)/);
  // No silent kind switch / graph mutation on this path.
  assert.ok(!branch.includes('patchNode('), 'palette branch must not patch/switch the trigger kind');
  assert.ok(!branch.includes('mutateGraph('), 'palette branch must not mutate the graph');
  assert.ok(!branch.includes('changeKind('), 'palette branch must not changeKind');
});

test('trigger_already_exists key exists in all five flows locales with both placeholders', async () => {
  for (const loc of LOCALES) {
    const dict = await loadLocale(loc);
    const v = dict['flows.graph_editor.trigger_already_exists'];
    assert.equal(typeof v, 'string', `${loc} has trigger_already_exists`);
    assert.ok(v.length > 20, `${loc} message is substantive`);
    assert.ok(v.includes('{existing}'), `${loc} interpolates {existing}`);
    assert.ok(v.includes('{requested}'), `${loc} interpolates {requested}`);
  }
});

test('canvas node faces render a compact param summary for non-bool nodes', () => {
  // Summary builder: loaded-data resolution only, truncation, empty-skip.
  assert.match(src, /const nodeFaceSummary = \(node\) =>/);
  assert.match(src, /if \(!node \|\| isBoolOpNode\(node\)\) return '';/);
  assert.match(src, /key === 'channel_id'[\s\S]{0,200}#\$\{ch\.name\}/);
  assert.match(src, /key === 'role_id'[\s\S]{0,200}@\$\{r\.name\}/);
  assert.match(src, /key === 'actor_id'[\s\S]{0,200}@\$\{m\.name\}/);
  assert.match(src, /key === 'emoji'/);
  assert.match(src, /key === 'template' \|\| key === 'literal'/);
  assert.match(src, /v === undefined \|\| v === null \|\| v === ''/);
  // Truncation with ellipsis.
  assert.match(src, /const faceText = \(v, max = 32\)/);
  assert.match(src, /s\.length > max \? `\$\{s\.slice\(0, max - 1\)\}…`/);
  // Render path: non-bool faces only (bool faces keep childSummary).
  assert.match(src, /!isBoolOpNode\(node\) && nodeFaceSummary\(node\)/);
  assert.match(src, /title=\{nodeFaceSummary\(node\)\}/);
});

test('flow22 kinds: labels, hour selects, overnight hint, node faces, content gating', () => {
  for (const kind of ['content_has_attachment', 'content_length_at_least', 'hour_in_window', 'member_count_at_least', 'account_age_days_at_least']) {
    assert.match(src, new RegExp(`${kind}: 'flows\\.graph_editor\\.condition_${kind}'`), kind);
  }
  for (const key of ['min_chars', 'start_hour', 'end_hour', 'min_count', 'min_days']) {
    assert.match(src, new RegExp(`${key}: 'flows\\.graph_editor\\.param_${key}'`), key);
  }
  // Hour params render as 0..23 selects; overnight hint fires when end < start.
  assert.match(src, /node\.kind === 'hour_in_window' && \(key === 'start_hour' \|\| key === 'end_hour'\)/);
  assert.match(src, /hour_window_overnight_hint/);
  assert.match(src, /Number\(selected\.params\.end_hour\) < Number\(selected\.params\.start_hour\)/);
  // Node faces: attachment presence + hour clock range.
  assert.match(src, /node\.kind === 'content_has_attachment'/);
  assert.match(src, /condition_content_has_attachment_hint/);
  assert.match(src, /hour_window_face/);
  // Palette gating flag covers the message-only content kinds.
  assert.match(src, /content_requires_message_created[\s\S]{0,120}CONTENT_CONDITION_KINDS\.includes\(entry\.kind\)/);
  // Unbounded ranges render the at-least hint instead of a fake cap.
  assert.match(src, /param_at_least_hint/);
});

test('save/enable/dirty plumbing untouched by residue fixes', () => {
  assert.match(src, /const markDirty = \(\) => \{ setDirty\(true\); setDryResult\(null\); setOffendingNode\(null\); \}/);
  assert.match(src, /const enableBlockedReason =/);
  assert.match(src, /onClick=\{saveGraph\}/);
});

test('flow21 logic gates: palette section with AND/OR/NOT glyphs, words, drag+click', () => {
  assert.match(src, /const GATE_OPS = \['and', 'or', 'not'\]/);
  assert.match(src, /const GATE_GLYPHS = \{ and: '∧', or: '∨', not: '¬' \}/);
  assert.match(src, /flows\.graph_editor\.gate_section/);
  assert.match(src, /GATE_OPS\.map\(\(op\) =>/);
  assert.match(src, /onClick=\{\(\) => addNode\('condition', 'gate', op\)\}/);
  assert.match(src, /draggable/);
  assert.match(src, /flow-gate:\$\{op\}/);
  assert.match(src, /onDrop=\{onCanvasDropGate\}/);
  assert.match(src, /gateLabel\(op\)/);
  assert.match(src, /GATE_DESC_KEYS\[op\]/);
  // Gate creation: kind gate, params.op, empty children, condition wiring.
  assert.match(src, /params: kind === 'gate' \? \{ op: gateOp, children: \[\] \}/);
  assert.match(src, /kind === 'gate' \? 'gate'/);
});

test('flow21 logic gates: load mapping turns bool groups into gates without data loss', () => {
  assert.match(src, /const gateNodeFromLoaded = \(node\) =>/);
  // canonical or/not groups
  assert.match(src, /isBoolOpKind\(node\.kind\) \|\| isBoolOpKind\(params\.op\)/);
  assert.match(src, /return \{ \.\.\.node, kind: 'gate', params: \{ \.\.\.params, op, children \} \};/);
  // legacy any_of group -> OR gate
  assert.match(src, /node\.kind === 'any_of'/);
  assert.match(src, /params: \{ \.\.\.rest, op: 'or', children \}/);
  // not:true leaf wrapper -> NOT gate around the leaf
  assert.match(src, /params\.not === true/);
  assert.match(src, /params: \{ op: 'not', children: \[\{ kind: node\.kind, \.\.\.leafParams \}\] \}/);
  // Applied on both load paths (remote rule + preset draft seed).
  assert.match(src, /setNodes\(normalizeGateNodes\(g\.nodes \|\| \[\]\)\)/);
  assert.match(src, /useState\(\(\) => normalizeGateNodes\(draftNodes\)\)/);
  // Save compile: OR/NOT gates back to canonical bool nodes; AND gates
  // spliced by the catalog layer so no kind gate reaches the backend.
  assert.match(src, /const compileGateNodesForSave/);
  assert.match(src, /if \(op === 'or' \|\| op === 'not'\) \{\s+return \{ \.\.\.n, kind: op, params: \{ op, children: gateChildrenOf\(n\) \} \};/);
  assert.match(src, /return spliceAndGateNodes\(mapped, edges\);/);
  assert.match(src, /cleanGraph\(compiledGraph\.nodes, compiledGraph\.edges, catalog\)/);
  assert.match(src, /cleanGraph\(compiledDry\.nodes, compiledDry\.edges, catalog\)/);
});

test('flow21 logic gates: circuit faces show glyph, child count, invalid styling', () => {
  assert.match(src, /data-gate-op=\{gateOp \|\| undefined\}/);
  assert.match(src, /fontSize: '30px'/);
  assert.match(src, /GATE_GLYPHS\[gateOp\]/);
  assert.match(src, /gateOp\.toUpperCase\(\)/);
  assert.match(src, /flows\.graph_editor\.gate_inputs', \{ count: gateChildrenOf\(node\)\.length \}/);
  assert.match(src, /flows\.graph_editor\.gate_input_singular', \{ count: 1 \}/);
  // Invalid child counts use the existing offending-node red styling.
  assert.match(src, /const gateInvalid = !!gateOp && !gateChildCountValid\(gateOp, gateChildrenOf\(node\)\.length\)/);
  assert.match(src, /offendingNode\?\.nodeId === node\.id \|\| gateInvalid \? '#b91c1c'/);
  assert.match(src, /gateOp && gateInvalid/);
  assert.match(src, /flows\.graph_editor\.gate_requires_two_inputs/);
  // Children (incl. the NOT gate's single input) reuse childSummary line.
  assert.match(src, /\(isBoolOpNode\(node\) \|\| isGateNode\(node\)\) && \(/);
  assert.match(src, /gateChildCountValid = \(op, count\) => \(op === 'not' \? count === 1 : \(op === 'and' \|\| op === 'or'\) \? count >= 2 : false\)/);
});

test('flow21 logic gates: inspector parity reuses bool editor, gate kind preserved', () => {
  assert.match(src, /const gateOp = gateOpOf\(node\);/);
  assert.match(src, /flows\.graph_editor\.gate_op_label/);
  assert.match(src, /<option value="and" disabled=\{!gateChildCountValid\('and', kids\.length\)\}>/);
  assert.match(src, /\(isGateNode\(selected\) && op === 'and'\)/);
  assert.match(src, /isGateNode\(node\)\) \{\s+\/\/ Gate parity/);
  assert.match(src, /patchNode\(node\.id, \{ kind: 'gate', type: 'condition',/);
  // NOT wrap of a leaf lands as a NOT gate; unwrap path unchanged.
  assert.match(src, /params: \{ op: 'not', children: wrapped\.children \}/);
  // No gate kind-switch through the inspector kind select.
  assert.match(src, /if \(isGateNode\(node\) \|\| isBoolOpNode\(node\)/);
});

test('flow21 logic gate locale keys exist in all five flows locales', async () => {
  const keys = [
    'flows.graph_editor.gate_section', 'flows.graph_editor.gate_kind',
    'flows.graph_editor.gate_and', 'flows.graph_editor.gate_or', 'flows.graph_editor.gate_not',
    'flows.graph_editor.gate_and_desc', 'flows.graph_editor.gate_or_desc', 'flows.graph_editor.gate_not_desc',
    'flows.graph_editor.gate_op_label', 'flows.graph_editor.gate_inputs',
    'flows.graph_editor.gate_input_singular', 'flows.graph_editor.gate_requires_two_inputs',
  ];
  for (const loc of LOCALES) {
    const dict = await loadLocale(loc);
    for (const k of keys) {
      assert.equal(typeof dict[k], 'string', `${loc} has ${k}`);
      assert.ok(dict[k].length > 2, `${loc} ${k} non-empty`);
    }
    assert.ok(dict['flows.graph_editor.gate_inputs'].includes('{count}'), `${loc} gate_inputs interpolates count`);
    assert.ok(dict['flows.graph_editor.gate_input_singular'].includes('{count}'), `${loc} gate_input_singular interpolates count`);
  }
});
