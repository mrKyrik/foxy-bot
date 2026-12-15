import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  flowGateState,
  mergeSwitchSources,
  recentExecutionsByRule,
  recentExecutionsForRule,
} from './flowObservability.js';

test('flowGateState: on only when FLOW_ENABLED set and kill switch off', () => {
  assert.deepEqual(flowGateState({ flow_enabled: true, kill_switch_global: false, guild_suspended: false }),
    { flowEnabled: true, killSwitchGlobal: false, guildSuspended: false });
  assert.equal(flowGateState({ flow_enabled: false }).flowEnabled, false);
  assert.equal(flowGateState({ flow_enabled: true, kill_switch_global: true }).flowEnabled, false);
  assert.equal(flowGateState({ guild_suspended: true }).guildSuspended, true);
  assert.equal(flowGateState(undefined).flowEnabled, true);
});

test('mergeSwitchSources never loses a blocking signal', () => {
  assert.deepEqual(
    mergeSwitchSources({ flow_enabled: true, kill_switch_global: false, guild_suspended: true }, { flow_enabled: false }),
    { flow_enabled: false, kill_switch_global: false, guild_suspended: true });
  assert.deepEqual(
    mergeSwitchSources({ flow_enabled: false }, { flow_enabled: true, kill_switch_global: true }),
    { flow_enabled: false, kill_switch_global: true, guild_suspended: false });
});

test('recentExecutionsForRule filters by string id and caps', () => {
  const rows = [
    { rule_id: 'a', execution_id: '1' }, { rule_id: 'b', execution_id: '2' },
    { rule_id: 'a', execution_id: '3' }, { rule_id: 42, execution_id: '4' },
  ];
  assert.deepEqual(recentExecutionsForRule(rows, 'a').map((r) => r.execution_id), ['1', '3']);
  assert.deepEqual(recentExecutionsForRule(rows, '42').map((r) => r.execution_id), ['4']);
  assert.deepEqual(recentExecutionsForRule(rows, ''), []);
  assert.deepEqual(recentExecutionsForRule(null, 'a'), []);
  assert.equal(recentExecutionsForRule(rows, 'a', 1).length, 1);
});

test('recentExecutionsByRule groups newest-first, capped per rule', () => {
  const rows = [
    { rule_id: 'a', execution_id: '1' }, { rule_id: 'a', execution_id: '2' },
    { rule_id: 'a', execution_id: '3' }, { rule_id: 'b', execution_id: '4' },
    { execution_id: '5' }, null,
  ];
  const grouped = recentExecutionsByRule(rows, 2);
  assert.deepEqual(grouped.a.map((r) => r.execution_id), ['1', '2']);
  assert.deepEqual(grouped.b.map((r) => r.execution_id), ['4']);
  assert.deepEqual(recentExecutionsByRule(undefined), {});
});
