import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import en from '../i18n/locales/en/flows.js';
import tr from '../i18n/locales/tr/flows.js';
import de from '../i18n/locales/de/flows.js';
import es from '../i18n/locales/es/flows.js';
import fr from '../i18n/locales/fr/flows.js';

const here = dirname(fileURLToPath(import.meta.url));
const flowsPageSource = readFileSync(join(here, 'FlowsPage.jsx'), 'utf8');
const graphEditorSource = readFileSync(join(here, '../components/FlowGraphEditor.jsx'), 'utf8');
const LOCALES = { en, tr, de, es, fr };

// Live vocabulary from core/flows.py (dispatcher/ceiling/target/limiter)
// plus the web/api + Commands/flows.py writers of flow_executions rows.
const OUTCOMES = [
  'executed', 'dry_run', 'denied_rate', 'denied_ceiling', 'denied_loop',
  'denied_depth', 'denied_target', 'suppressed_bot_origin', 'queue_full',
  'breaker_trip', 'discord_error',
];
const REASONS = [
  'ok', 'bot_origin', 'cross_guild', 'feature_off', 'trace_reentry',
  'event_rule_cap', 'send_cap_exceeded', 'action_not_allowlisted',
  'kill_switch_global', 'kill_switch_guild', 'invoke_feature_off',
  'depth_exceeded', 'daily_guild_cap', 'guild_unavailable',
  'member_not_in_guild', 'target_role_missing', 'target_channel_missing',
  'target_guild_owner', 'target_rule_owner', 'bot_initiated_leave',
  'bad_action_params', 'invoke_not_allowlisted', 'invoke_bad_args',
  'ceiling_owner_lost', 'panic_locked', 'ceiling_role_elevated',
  'ceiling_owner_perm_lost', 'ceiling_bot_lost', 'target_bot_owner',
  'target_above_bot', 'target_above_owner', 'invoke_guild_denied',
  'invoke_panic_locked', 'invoke_owner_lost', 'invoke_bot_lost',
  'rate_rule_actor', 'rate_rule', 'rate_guild', 'invoke_cooldown',
  'rendered_too_long', 'bad_color', 'bad_rendered_nickname',
  'missing_message_ref', 'reward_cap_daily', 'reward_cap_weekly',
  'reward_cap_guild_daily', 'reward_cap_unknown', 'already_paid',
  'l2_second_admin_approval', 'enabled_l0_bypass', 'rule_unavailable',
  'rule_not_enabled', 'stale_decision', 'suspend_unpersisted',
  'discord_429_backoff', 'discord_error', 'target_missing',
  'invoke_grant_owner_only', 'invoke_unknown_key', 'invoke_grant_already',
  'invoke_grant_granted', 'invoke_grant_not_found', 'invoke_grant_revoked',
];

const placeholders = (v) => [...String(v).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

test('outcome + reason dictionaries cover the live vocabulary in all five locales', () => {
  assert.equal(OUTCOMES.length, 11);
  assert.equal(REASONS.length, 63);
  for (const [loc, dict] of Object.entries(LOCALES)) {
    for (const code of OUTCOMES) {
      const k = `flows.outcome.${code}`;
      assert.ok(dict[k] && typeof dict[k] === 'string' && dict[k].trim().length > 0, `${loc} missing ${k}`);
      assert.notEqual(dict[k], code, `${loc} ${k} must not be the raw code`);
      assert.notEqual(dict[k], k, `${loc} ${k} must not be the raw key`);
    }
    for (const code of REASONS) {
      const k = `flows.reason.${code}`;
      assert.ok(dict[k] && typeof dict[k] === 'string' && dict[k].trim().length > 0, `${loc} missing ${k}`);
      assert.notEqual(dict[k], code, `${loc} ${k} must not be the raw code`);
      assert.notEqual(dict[k], k, `${loc} ${k} must not be the raw key`);
    }
    // Full key-set parity for the new block across locales.
    const outcomeKeys = Object.keys(dict).filter((k) => k.startsWith('flows.outcome.')).sort();
    const reasonKeys = Object.keys(dict).filter((k) => k.startsWith('flows.reason.')).sort();
    assert.deepEqual(outcomeKeys, OUTCOMES.map((c) => `flows.outcome.${c}`).sort(), `${loc} outcome key set`);
    assert.deepEqual(reasonKeys, REASONS.map((c) => `flows.reason.${c}`).sort(), `${loc} reason key set`);
  }
  // Placeholder parity (the new labels carry no placeholders today).
  for (const code of [...OUTCOMES.map((c) => `flows.outcome.${c}`), ...REASONS.map((c) => `flows.reason.${c}`)]) {
    const expected = placeholders(en[code]);
    for (const [loc, dict] of Object.entries(LOCALES)) {
      assert.deepEqual(placeholders(dict[code]), expected, `${loc} ${code} placeholders`);
    }
  }
});

test('both editors map every code through outcomeLabel/reasonLabel with raw-code title', () => {
  for (const [name, source] of [['FlowsPage', flowsPageSource], ['FlowGraphEditor', graphEditorSource]]) {
    const outcomeBlock = source.match(/const OUTCOME_LABEL_KEYS = \{([^}]*)\}/)[1];
    const reasonBlock = source.match(/const REASON_LABEL_KEYS = \{([^}]*)\}/)[1];
    for (const code of OUTCOMES) {
      assert.ok(outcomeBlock.includes(`${code}: 'flows.outcome.${code}'`), `${name} outcome map missing ${code}`);
    }
    for (const code of REASONS) {
      assert.ok(reasonBlock.includes(`${code}: 'flows.reason.${code}'`), `${name} reason map missing ${code}`);
    }
    // Unknown codes fall back to the raw code; empty falls back to a dash.
    assert.match(source, /const outcomeLabel = \(k\) => \(k && OUTCOME_LABEL_KEYS\[k\] \? t\(OUTCOME_LABEL_KEYS\[k\]\) : k \|\| '—'\);/);
    assert.match(source, /const reasonLabel = \(k\) => \(k && REASON_LABEL_KEYS\[k\] \? t\(REASON_LABEL_KEYS\[k\]\) : k \|\| '—'\);/);
    // Raw code stays available as a tooltip wherever the label is shown.
    assert.match(source, /title=\{ex\.reason_code\}/);
  }
  // FlowsPage passes the raw outcome as the badge title argument;
  // FlowGraphEditor uses a title attribute on the label span.
  assert.match(flowsPageSource, /badge\(outcomeLabel\(ex\.outcome\),[^)]*ex\.outcome \|\| undefined\)/);
  assert.match(graphEditorSource, /title=\{ex\.outcome \|\| undefined\}/);
  // FlowsPage sites: latest-5 cards, dry-run/audit decisions, executions table.
  assert.match(flowsPageSource, /badge\(outcomeLabel\(ex\.outcome\)/);
  assert.match(flowsPageSource, /badge\(outcomeLabel\(d\.outcome\)/);
  assert.match(flowsPageSource, /title=\{d\.reason\}/);
  assert.match(flowsPageSource, /\{reasonLabel\(d\.reason\)\}/);
  assert.ok(!flowsPageSource.includes('badge(ex.outcome'), 'raw outcome badge left in FlowsPage');
  assert.ok(!flowsPageSource.includes('badge(d.outcome'), 'raw dry-run outcome badge left in FlowsPage');
  assert.ok(!flowsPageSource.includes('` · ${ex.reason_code}`'), 'raw reason left in FlowsPage latest-5');
  assert.ok(!flowsPageSource.includes('{ex.reason_code ||'), 'raw reason cell left in FlowsPage table');
  assert.ok(!flowsPageSource.includes('>{d.reason}</span>'), 'raw dry-run reason left in FlowsPage');
  // FlowGraphEditor sites: dry-run decisions + per-rule execution rows.
  assert.match(graphEditorSource, /\{outcomeLabel\(d\.outcome\)\}/);
  assert.match(graphEditorSource, /title=\{d\.outcome \|\| undefined\}/);
  assert.match(graphEditorSource, /\{reasonLabel\(d\.reason\)\}/);
  assert.match(graphEditorSource, /\{outcomeLabel\(ex\.outcome\)\}/);
  assert.ok(!graphEditorSource.includes("→ {d.outcome || '—'}"), 'raw dry-run outcome left in FlowGraphEditor');
  assert.ok(!graphEditorSource.includes('` (${d.reason})`'), 'raw dry-run reason left in FlowGraphEditor');
  assert.ok(!graphEditorSource.includes('` · ${ex.reason_code}`'), 'raw reason left in FlowGraphEditor executions');
  // State labels were already localized via stateLabel; that path is untouched.
  assert.match(flowsPageSource, /const stateLabel = \(k\) => \(STATE_LABEL_KEYS\[k\] \? t\(STATE_LABEL_KEYS\[k\]\) : k\);/);
  assert.match(flowsPageSource, /badge\(stateLabel\(rule\.state\)/);
});
