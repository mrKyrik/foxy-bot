// Pure helpers for the FlowsPage observability header + per-rule
// recent-executions mini-lists. Display-only: inputs are the switch
// fields already riding list/catalog/status responses and rows from
// GET /api/flows/{guild_id}/executions (newest first).
export function flowGateState(switches = {}) {
  const killSwitchGlobal = !!switches?.kill_switch_global;
  return {
    // FLOW_ENABLED off is reported as flow_enabled=false and/or the
    // kill_switch_global flag; either one means flows cannot run.
    flowEnabled: switches?.flow_enabled !== false && !killSwitchGlobal,
    killSwitchGlobal,
    guildSuspended: !!switches?.guild_suspended,
  };
}

// Merge one more switches payload (list/catalog/status all carry the
// same fields) without losing a blocking signal from another source:
// once off/suspended is reported anywhere it stays reported.
export function mergeSwitchSources(current = {}, incoming = {}) {
  return {
    flow_enabled: current.flow_enabled !== false && incoming.flow_enabled !== false,
    kill_switch_global: !!current.kill_switch_global || !!incoming.kill_switch_global,
    guild_suspended: !!current.guild_suspended || !!incoming.guild_suspended,
  };
}

function clampLimit(limit, fallback = 5) {
  const n = Number(limit);
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : fallback;
}

export function recentExecutionsForRule(rows, ruleId, limit = 5) {
  if (!ruleId || !Array.isArray(rows)) return [];
  const cap = clampLimit(limit);
  return rows.filter((row) => row && String(row.rule_id) === String(ruleId)).slice(0, cap);
}

export function recentExecutionsByRule(rows, perRuleLimit = 5) {
  const grouped = {};
  if (!Array.isArray(rows)) return grouped;
  const cap = clampLimit(perRuleLimit);
  for (const row of rows) {
    if (!row || row.rule_id == null) continue;
    const key = String(row.rule_id);
    if (!grouped[key]) grouped[key] = [];
    if (grouped[key].length < cap) grouped[key].push(row);
  }
  return grouped;
}
