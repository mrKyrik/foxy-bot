import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const flowsPageSource = readFileSync(join(here, 'FlowsPage.jsx'), 'utf8');
const graphEditorSource = readFileSync(join(here, '../components/FlowGraphEditor.jsx'), 'utf8');

test('FlowsPage dry-run panel renders backend preview message instead of raw feature_off', () => {
  // Top-level preview_message (data.message) and per-decision remedy (d.message).
  assert.match(flowsPageSource, /dryRunResult\.data\.message/);
  assert.match(flowsPageSource, /\{d\.message &&/);
  // Raw reason only shown when there is no remedy message.
  assert.match(flowsPageSource, /\{!d\.message && d\.reason/);
});

test('FlowGraphEditor dry-run panel renders backend preview message instead of raw feature_off', () => {
  assert.match(graphEditorSource, /dryResult\.message/);
  assert.match(graphEditorSource, /d\.message \? `: \$\{d\.message\}` : d\.reason/);
});
