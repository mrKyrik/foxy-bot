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
