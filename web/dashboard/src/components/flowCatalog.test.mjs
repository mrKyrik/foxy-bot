import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  PARAM_KEYS, PHASE3_EVENTS, CONTENT_CONDITION_KINDS,
  CONTENT_LITERAL_MAX_CHARS, INVOKE_COMMAND_KIND, INVOKE_TIER,
  INVOKE_REGISTRY_V1, INVOKE_ARG_SCHEMAS, invokeArgDefaults,
  invokeRegistryEntries, invokeTierOf, effectiveInvokeArgSchema,
  defaultParams, cleanParams, catalogAdvertisesInvoke,
  NUMERIC_PARAM_KEYS, EMBED_COLORS, EMBED_DESCRIPTION_MAX_CHARS,
  paramRange, triggerGatingWarnings, collectConditionLeaves,
  leafParamSummary, conditionPaletteEntries, actionPaletteEntries,
  isBoolOpKind, isBoolOpNode,
  creatableConditionKinds, embedColorsOf, presetDraftGraph,
  MAX_BOOL_LEAF_COUNT, MAX_BOOL_GROUP_DEPTH,
  boolEntryOp, boolEntryChildren, boolEntryLeafCount, boolEntryDepth,
  totalConditionLeafCount, makeLeafEntry, canSwitchBoolOp, switchBoolOp,
  addBoolChild, removeBoolChild, toggleNotEntry, wrapLeafAsNot,
  unwrapNotEntry, validateBoolEntry, cleanBoolEntry,
  GATE_KIND, GATE_OPS, isGateEntry, gateOpOf, makeGateEntry,
  validateGateEntry, validateGateEntries,
  gateEntryToConditionEntries, gateEntriesToConditionEntries,
  conditionEntryToGateEntry, conditionEntriesToGateEntries,
  normalizeMembers, filterMembers, MEMBER_PICKER_LIMIT,
  FLOW22_CONDITION_KINDS, CONTENT_LENGTH_MIN_CHARS, CONTENT_LENGTH_MAX_CHARS,
  HOUR_MIN, HOUR_MAX, MEMBER_COUNT_MIN, ACCOUNT_AGE_MIN_DAYS, KNOWN_CONDITION_KINDS,
  memberPageParams, parseMemberPage, memberPageHasMore, nextMemberPageParams,
  appendMemberPage, visibleActorMembers, spliceAndGateNodes,
} from './flowCatalog.js';

// Phase-3 editor catalog definitions must mirror the backend graph
// contract (core.flows GRAPH_PARAM_KEYS / INVOKE_REGISTRY):
// message_created trigger, content_* conditions with a single
// literal param, and invoke_command tiered per key — rep_count (L2)
// and slowmode (L1, required bounded-int seconds).

test('Phase-3 kinds: message_created + content_* (literal) + invoke_command', () => {
  assert.deepEqual(PHASE3_EVENTS, ['message_created']);
  const phase3Content = [
    'content_exact', 'content_prefix', 'content_contains', 'content_word',
  ];
  assert.deepEqual(CONTENT_CONDITION_KINDS.slice(0, 4), phase3Content);
  for (const kind of phase3Content) {
    assert.deepEqual(PARAM_KEYS[kind], ['literal'], kind);
    assert.deepEqual(defaultParams(kind), { literal: '' }, kind);
  }
  assert.equal(CONTENT_LITERAL_MAX_CHARS, 128);
  assert.equal(INVOKE_COMMAND_KIND, 'invoke_command');
  assert.equal(INVOKE_TIER, 'L2');
  assert.deepEqual(PARAM_KEYS.invoke_command, ['flow_command_key', 'flow_args']);
});

test('invoke registry: rep_count (L2) + slowmode (L1) enabled, argv schema defaults fill', () => {
  const enabled = INVOKE_REGISTRY_V1.filter((e) => e.enabled).map((e) => e.key);
  assert.deepEqual(enabled, ['rep_count', 'slowmode']);
  assert.deepEqual(INVOKE_ARG_SCHEMAS.rep_count, {
    target_member_ref: { enum: ['actor'], default: 'actor' },
    target_channel_ref: { enum: ['event'], default: 'event' },
  });
  assert.deepEqual(INVOKE_ARG_SCHEMAS.slowmode, {
    seconds: { type: 'int', min: 0, max: 3600, required: true },
    target_channel_ref: { enum: ['event'], default: 'event' },
  });
  assert.deepEqual(invokeArgDefaults('rep_count'), {
    target_member_ref: 'actor', target_channel_ref: 'event',
  });
  // Required int is never invented; only the ref default fills.
  assert.deepEqual(invokeArgDefaults('slowmode'), { target_channel_ref: 'event' });
  assert.deepEqual(defaultParams('invoke_command'), {
    flow_command_key: 'rep_count',
    flow_args: { target_member_ref: 'actor', target_channel_ref: 'event' },
  });
  // Per-key tiers mirror the backend (slowmode L1, not the L2 kind default).
  assert.equal(invokeTierOf('rep_count'), 'L2');
  assert.equal(invokeTierOf('slowmode'), 'L1');
  assert.equal(invokeTierOf('slowmode', { invoke_registry: { slowmode: { tier: 'L1' } } }), 'L1');
  assert.equal(invokeTierOf('rep_count', { invoke_registry: { rep_count: { tier: 'L2' } } }), 'L2');
  const entries = invokeRegistryEntries({ invoke_registry: { slowmode: { tier: 'L1' } } });
  assert.deepEqual(
    entries.filter((e) => e.enabled).map((e) => e.key),
    ['rep_count', 'slowmode'],
  );
  assert.equal(effectiveInvokeArgSchema('nope'), null);
  assert.ok(NUMERIC_PARAM_KEYS.has('seconds'));
});

test('cleanParams: invoke argv normalised to the closed schema, others untouched', () => {
  // Partial argv fills defaults; unknown argv keys are dropped.
  assert.deepEqual(
    cleanParams({
      flow_command_key: 'rep_count',
      flow_args: { target_member_ref: 'actor', evil: 'x' },
    }),
    {
      flow_command_key: 'rep_count',
      flow_args: { target_member_ref: 'actor', target_channel_ref: 'event' },
    },
  );
  // Missing argv entirely -> explicit defaults (backend fills these too).
  assert.deepEqual(
    cleanParams({ flow_command_key: 'rep_count' }).flow_args,
    { target_member_ref: 'actor', target_channel_ref: 'event' },
  );
  // Pre-existing hygiene still holds alongside Phase-3 params.
  assert.deepEqual(
    cleanParams({ literal: 'selam', channel_id: '', level: '15' }),
    { literal: 'selam', level: 15 },
  );
});

test('cleanParams: slowmode seconds survive (coerced), required stays missing, undeclared argv passes through', () => {
  // The P1 regression: seconds must not be stripped to {}.
  assert.deepEqual(
    cleanParams({
      flow_command_key: 'slowmode',
      flow_args: { seconds: '60', target_channel_ref: 'event' },
    }, 'invoke_command'),
    {
      flow_command_key: 'slowmode',
      flow_args: { seconds: 60, target_channel_ref: 'event' },
    },
  );
  // Missing ref fills the event-channel default; seconds stays absent
  // for the server to judge (never invented client-side).
  assert.deepEqual(
    cleanParams({ flow_command_key: 'slowmode', flow_args: { seconds: 0 } }).flow_args,
    { seconds: 0, target_channel_ref: 'event' },
  );
  assert.deepEqual(
    cleanParams({ flow_command_key: 'slowmode', flow_args: {} }).flow_args,
    { target_channel_ref: 'event' },
  );
  // Unknown keys for a DECLARED key still drop (closed schema).
  assert.deepEqual(
    cleanParams({ flow_command_key: 'slowmode', flow_args: { seconds: 5, evil: 'x' } }).flow_args,
    { seconds: 5, target_channel_ref: 'event' },
  );
  // A key declared nowhere: declared argv passes through, numerics coerced.
  assert.deepEqual(
    cleanParams({ flow_command_key: 'future_key', flow_args: { seconds: '30', note: 'keep' } }).flow_args,
    { seconds: 30, note: 'keep' },
  );
  // A catalog-declared schema wins over the local mirror.
  const catalog = {
    invoke_registry: {
      future_key: {
        tier: 'L1',
        arg_schema: {
          seconds: { type: 'int', min: 0, max: 3600, required: true, default: null },
          target_channel_ref: { enum: ['event'], default: 'event' },
        },
      },
    },
  };
  assert.deepEqual(
    cleanParams({ flow_command_key: 'future_key', flow_args: { seconds: '45' } }, 'invoke_command', catalog).flow_args,
    { seconds: 45, target_channel_ref: 'event' },
  );
});

test('catalogAdvertisesInvoke gates the palette disabled-with-reason state', () => {
  assert.equal(catalogAdvertisesInvoke({ actions: [{ kind: 'send_message' }] }), false);
  assert.equal(catalogAdvertisesInvoke({ actions: [] }), false);
  assert.equal(catalogAdvertisesInvoke({}), false);
  assert.equal(catalogAdvertisesInvoke(null), false);
  assert.equal(
    catalogAdvertisesInvoke({ actions: [{ kind: 'invoke_command', tier: 'L2' }] }),
    true,
  );
});

test('phase-4 param keys: actor_is / msg_burst / voice+stream minutes / send_embed', () => {
  assert.deepEqual(PARAM_KEYS.actor_is, ['actor_id']);
  assert.deepEqual(PARAM_KEYS.msg_burst, ['count', 'window_seconds']);
  assert.deepEqual(PARAM_KEYS.voice_minutes_at_least, ['minutes']);
  assert.deepEqual(PARAM_KEYS.stream_minutes_at_least, ['minutes']);
  assert.deepEqual(PARAM_KEYS.send_embed, ['title', 'template', 'color', 'footer', 'channel_id']);
  for (const k of ['count', 'window_seconds', 'minutes']) assert.ok(NUMERIC_PARAM_KEYS.has(k), k);
});

test('defaults: msg_burst count/window, embed palette colour, actor snowflake empty', () => {
  assert.deepEqual(defaultParams('msg_burst'), { count: 20, window_seconds: 180 });
  assert.deepEqual(defaultParams('voice_minutes_at_least'), { minutes: 30 });
  assert.deepEqual(defaultParams('stream_minutes_at_least'), { minutes: 30 });
  assert.deepEqual(defaultParams('actor_is'), { actor_id: '' });
  const embed = defaultParams('send_embed');
  assert.ok(EMBED_COLORS.includes(embed.color));
  assert.equal(embed.title, ''); assert.equal(embed.template, ''); assert.equal(embed.footer, '');
  assert.ok(!('text' in embed));
});

test('degrade: unadvertised kinds never become creatable; fallback palette without catalog', () => {
  // Backend that does not advertise phase-4 kinds (base behaviour).
  const old = { condition_kinds: ['level_at_least', 'channel_is'] };
  assert.deepEqual(creatableConditionKinds(old), ['level_at_least', 'channel_is']);
  assert.deepEqual(creatableConditionKinds({}), []);
  assert.deepEqual(creatableConditionKinds(null), []);
  assert.deepEqual(embedColorsOf({}), EMBED_COLORS);
  assert.deepEqual(embedColorsOf({ embed_colors: ['red', ''] }), ['red']);
});

test('palette entries: fallback catalog shows new kinds disabled-with-reason, alias deduped', () => {
  // Live catalog leaks the burst alias; canonical msg_burst only.
  const live = {
    condition_kinds: ['level_at_least', 'msg_burst', 'message_velocity_at_least', 'any_of', 'actor_is'],
    actions: [{ kind: 'send_message', tier: 'L0' }, { kind: 'send_embed', tier: 'L1' }],
  };
  assert.deepEqual(creatableConditionKinds(live), ['level_at_least', 'msg_burst', 'actor_is']);
  const condEntries = conditionPaletteEntries(live);
  assert.equal(condEntries.filter((e) => e.kind === 'msg_burst').length, 1);
  assert.ok(!condEntries.some((e) => e.kind === 'message_velocity_at_least'));
  assert.ok(!condEntries.some((e) => e.kind === 'any_of'));
  assert.equal(condEntries.find((e) => e.kind === 'msg_burst').disabled, false);
  // Unadvertised known kinds stay visible but disabled.
  const voice = condEntries.find((e) => e.kind === 'voice_minutes_at_least');
  assert.ok(voice && voice.disabled === true);

  // Fallback catalog shape (FlowsPage): new kinds listed unavailable.
  const fallback = {
    is_fallback_catalog: true,
    condition_kinds: ['level_at_least', 'content_contains'],
    condition_kinds_unavailable: ['actor_is', 'msg_burst', 'voice_minutes_at_least', 'stream_minutes_at_least'],
    actions: [{ kind: 'send_message', tier: 'L0' }],
    actions_unavailable: ['send_embed'],
  };
  const fbCond = conditionPaletteEntries(fallback);
  for (const k of ['actor_is', 'msg_burst', 'voice_minutes_at_least', 'stream_minutes_at_least']) {
    const e = fbCond.find((x) => x.kind === k);
    assert.ok(e && e.disabled === true, k);
  }
  assert.equal(fbCond.find((e) => e.kind === 'level_at_least').disabled, false);
  const fbActions = actionPaletteEntries(fallback);
  const embed = fbActions.find((a) => a.kind === 'send_embed');
  assert.ok(embed && embed.disabled === true && embed.tier === 'L1');
  assert.equal(fbActions.find((a) => a.kind === 'send_message').disabled, false);
  const liveActions = actionPaletteEntries(live);
  assert.equal(liveActions.find((a) => a.kind === 'send_embed').disabled, false);
});

test('paramRange: burst 100/600, voice 10080, catalog limits win', () => {
  assert.deepEqual(paramRange('msg_burst', 'count'), [1, 100]);
  assert.deepEqual(paramRange('msg_burst', 'window_seconds'), [1, 600]);
  assert.deepEqual(paramRange('voice_minutes_at_least', 'minutes'), [1, 10080]);
  assert.deepEqual(paramRange('stream_minutes_at_least', 'minutes'), [1, 10080]);
  assert.deepEqual(paramRange('timeout_member', 'minutes'), [1, 60]);
  assert.equal(paramRange('level_at_least', 'level'), undefined);
  assert.deepEqual(
    paramRange('msg_burst', 'count', { limits: { burst_max_count: 50 } }),
    [1, 50],
  );
  assert.equal(EMBED_DESCRIPTION_MAX_CHARS, 4096);
});

test('flow22 kinds: param keys, defaults, numeric keys, contract ranges', () => {
  assert.deepEqual(FLOW22_CONDITION_KINDS, [
    'content_has_attachment', 'content_length_at_least', 'hour_in_window',
    'member_count_at_least', 'account_age_days_at_least',
  ]);
  for (const k of FLOW22_CONDITION_KINDS) assert.ok(KNOWN_CONDITION_KINDS.includes(k), k);
  assert.deepEqual(PARAM_KEYS.content_has_attachment, []);
  assert.deepEqual(PARAM_KEYS.content_length_at_least, ['min_chars']);
  assert.deepEqual(PARAM_KEYS.hour_in_window, ['start_hour', 'end_hour']);
  assert.deepEqual(PARAM_KEYS.member_count_at_least, ['min_count']);
  assert.deepEqual(PARAM_KEYS.account_age_days_at_least, ['min_days']);
  assert.deepEqual(defaultParams('content_has_attachment'), {});
  assert.deepEqual(defaultParams('content_length_at_least'), { min_chars: 100 });
  assert.deepEqual(defaultParams('hour_in_window'), { start_hour: 9, end_hour: 17 });
  assert.deepEqual(defaultParams('member_count_at_least'), { min_count: 100 });
  assert.deepEqual(defaultParams('account_age_days_at_least'), { min_days: 30 });
  for (const k of ['min_chars', 'start_hour', 'end_hour', 'min_count', 'min_days']) {
    assert.ok(NUMERIC_PARAM_KEYS.has(k), k);
  }
  assert.equal(CONTENT_LENGTH_MIN_CHARS, 1);
  assert.equal(CONTENT_LENGTH_MAX_CHARS, 2000);
  assert.deepEqual(paramRange('content_length_at_least', 'min_chars'), [1, 2000]);
  assert.deepEqual(paramRange('hour_in_window', 'start_hour'), [0, 23]);
  assert.deepEqual(paramRange('hour_in_window', 'end_hour'), [0, 23]);
  assert.deepEqual(paramRange('member_count_at_least', 'min_count'), [1, undefined]);
  assert.deepEqual(paramRange('account_age_days_at_least', 'min_days'), [0, undefined]);
  assert.equal(HOUR_MIN, 0); assert.equal(HOUR_MAX, 23);
  assert.equal(MEMBER_COUNT_MIN, 1); assert.equal(ACCOUNT_AGE_MIN_DAYS, 0);
});

test('flow22 round-trip: graph params clean to rule conditions unchanged in shape', () => {
  // Standalone leaves: string inputs from the inspector coerce to numbers.
  assert.deepEqual(cleanParams({ min_chars: '250' }, 'content_length_at_least'), { min_chars: 250 });
  assert.deepEqual(cleanParams({ start_hour: '22', end_hour: '6' }, 'hour_in_window'), { start_hour: 22, end_hour: 6 });
  assert.deepEqual(cleanParams({ min_count: '500' }, 'member_count_at_least'), { min_count: 500 });
  assert.deepEqual(cleanParams({ min_days: '0' }, 'account_age_days_at_least'), { min_days: 0 });
  assert.deepEqual(cleanParams({}, 'content_has_attachment'), {});
  assert.deepEqual(makeLeafEntry('hour_in_window'), { kind: 'hour_in_window', start_hour: 9, end_hour: 17 });
  // Inside a bool group (graph node -> rule entry): params preserved.
  const cleaned = cleanParams({
    op: 'or',
    children: [
      { kind: 'content_has_attachment' },
      { type: 'condition', kind: 'hour_in_window', params: { start_hour: '22', end_hour: '6' } },
      { kind: 'member_count_at_least', min_count: '42' },
    ],
  }, 'or');
  assert.deepEqual(cleaned, {
    op: 'or',
    children: [
      { kind: 'content_has_attachment' },
      { kind: 'hour_in_window', start_hour: 22, end_hour: 6 },
      { kind: 'member_count_at_least', min_count: 42 },
    ],
  });
  assert.equal(leafParamSummary(cleaned.children[1]), 'start_hour=22, end_hour=6');
});

test('flow22 gating: only the two message-content kinds require message_created', () => {
  const trig = (kind) => ({ id: 'trigger', type: 'trigger', kind, params: {} });
  const cond = (kind, params = {}) => ({ id: `c-${kind}`, type: 'condition', kind, params });
  for (const kind of ['content_has_attachment', 'content_length_at_least']) {
    assert.deepEqual(
      triggerGatingWarnings([trig('level_up'), cond(kind)]).map((w) => w.code),
      ['content_requires_message_created'], kind,
    );
    assert.deepEqual(triggerGatingWarnings([trig('message_created'), cond(kind)]), [], kind);
    // Bool-group leaf also gates.
    const group = { id: 'g', type: 'condition', kind: 'not', params: { op: 'not', children: [{ kind, ...defaultParams(kind) }] } };
    assert.deepEqual(
      triggerGatingWarnings([trig('member_join'), group]).map((w) => w.code),
      ['content_requires_message_created'], `${kind} in group`,
    );
  }
  // Hour/member-count/account-age match in any trigger context.
  for (const kind of ['hour_in_window', 'member_count_at_least', 'account_age_days_at_least']) {
    assert.deepEqual(triggerGatingWarnings([trig('level_up'), cond(kind, defaultParams(kind))]), [], kind);
    assert.deepEqual(triggerGatingWarnings([trig('member_join'), cond(kind, defaultParams(kind))]), [], kind);
  }
});

test('flow22 palette honesty: advertised kinds enabled, omitted kinds disabled-with-reason', () => {
  const live = { condition_kinds: [...FLOW22_CONDITION_KINDS] };
  for (const kind of FLOW22_CONDITION_KINDS) {
    assert.equal(conditionPaletteEntries(live).find((e) => e.kind === kind).disabled, false, kind);
  }
  const omitting = { condition_kinds: ['level_at_least'] };
  for (const kind of FLOW22_CONDITION_KINDS) {
    const e = conditionPaletteEntries(omitting).find((x) => x.kind === kind);
    assert.ok(e && e.disabled === true, kind);
  }
  const fallback = { condition_kinds: ['level_at_least'], condition_kinds_unavailable: [...FLOW22_CONDITION_KINDS] };
  for (const kind of FLOW22_CONDITION_KINDS) {
    const e = conditionPaletteEntries(fallback).find((x) => x.kind === kind);
    assert.ok(e && e.disabled === true, kind);
    assert.equal(conditionPaletteEntries(fallback).filter((x) => x.kind === kind).length, 1, kind);
  }
});

test('triggerGatingWarnings: burst/voice/content over leaves incl. bool groups', () => {
  const trig = (kind) => ({ id: 'trigger', type: 'trigger', kind, params: {} });
  const cond = (kind, params = {}) => ({ id: `c-${kind}`, type: 'condition', kind, params });
  // Burst on a non-message trigger warns; on message_created it does not.
  assert.deepEqual(
    triggerGatingWarnings([trig('level_up'), cond('msg_burst', { count: 20, window_seconds: 180 })]).map((w) => w.code),
    ['burst_requires_message_created'],
  );
  assert.deepEqual(triggerGatingWarnings([trig('message_created'), cond('msg_burst')]), []);
  // The alias leaf counts as burst too.
  assert.deepEqual(
    triggerGatingWarnings([trig('voice_join'), cond('message_velocity_at_least')]).map((w) => w.code),
    ['burst_requires_message_created'],
  );
  // Voice leaf inside a bool group warns (graph shape: params.children).
  const group = {
    id: 'g1', type: 'condition', kind: 'or',
    params: { op: 'or', children: [{ kind: 'voice_minutes_at_least', params: { minutes: 30 } }] },
  };
  const warnings = triggerGatingWarnings([trig('message_created'), group]);
  assert.deepEqual(warnings.map((w) => w.code), ['voice_requires_voice_leave']);
  assert.deepEqual(warnings[0].kinds, ['voice_minutes_at_least']);
  assert.deepEqual(collectConditionLeaves([group]).map((l) => l.kind), ['voice_minutes_at_least']);
  // Correct voice trigger: no warning.
  assert.deepEqual(
    triggerGatingWarnings([trig('voice_leave'), cond('stream_minutes_at_least', { minutes: 30 })]),
    [],
  );
  // No trigger node: no gating noise.
  assert.deepEqual(triggerGatingWarnings([cond('msg_burst')]), []);
});

test('leafParamSummary: bool view shows leaf values in both stored shapes', () => {
  assert.equal(
    leafParamSummary({ kind: 'msg_burst', params: { count: 20, window_seconds: 180 } }),
    'count=20, window_seconds=180',
  );
  assert.equal(
    leafParamSummary({ kind: 'msg_burst', count: 5, window_seconds: 60 }),
    'count=5, window_seconds=60',
  );
  assert.equal(leafParamSummary({ kind: 'actor_is', actor_id: '123' }), 'actor_id=123');
  assert.equal(leafParamSummary({ kind: 'level_at_least', params: {} }), '');
  assert.equal(
    leafParamSummary({
      kind: 'or',
      params: {
        op: 'or',
        children: [
          { kind: 'voice_minutes_at_least', params: { minutes: 300 } },
          { kind: 'actor_is', actor_id: '42' },
        ],
      },
    }),
    'minutes=300 · actor_id=42',
  );
});

test('bool ops: recognised read-only, never creatable even when advertised', () => {
  assert.ok(isBoolOpKind('or')); assert.ok(isBoolOpKind('not'));
  assert.ok(isBoolOpNode({ kind: 'or', params: { op: 'or', children: [] } }));
  assert.ok(isBoolOpNode({ kind: 'condition', params: { op: 'not', children: [] } }));
  assert.ok(!isBoolOpNode({ kind: 'level_at_least', params: { level: 5 } }));
  const advertised = { condition_kinds: ['level_at_least', 'or', 'not', 'actor_is'] };
  assert.deepEqual(creatableConditionKinds(advertised), ['level_at_least', 'actor_is']);
  assert.deepEqual(defaultParams('or'), {});
});

test('presetDraftGraph: registry presets fill a chained unsaved draft', () => {
  const kinds = (g) => g.graph.nodes.map((n) => `${n.type}:${n.kind}`);

  const watch = presetDraftGraph({ name: 'person-watch', event_type: 'voice_join' });
  assert.equal(watch.name, 'person-watch');
  assert.equal(watch.cooldown_seconds, 0);
  assert.deepEqual(kinds(watch), ['trigger:voice_join', 'condition:actor_is', 'action:send_message']);
  assert.deepEqual(watch.graph.nodes[1].params, { actor_id: '' });
  assert.deepEqual(watch.graph.edges, [
    { from: 'trigger', to: 'condition1' },
    { from: 'condition1', to: 'action2' },
  ]);

  const swap = presetDraftGraph({ name: 'level-swap', event_type: 'level_up' });
  assert.deepEqual(kinds(swap), [
    'trigger:level_up', 'condition:level_at_least', 'action:revoke_role', 'action:grant_role',
  ]);
  assert.deepEqual(swap.graph.nodes[1].params, { level: 10 });

  const burst = presetDraftGraph({ name: 'burst-alert', event_type: 'message_created' });
  assert.deepEqual(burst.graph.nodes[1].params, { count: 20, window_seconds: 180 });
  assert.equal(burst.graph.nodes[2].kind, 'send_embed');
  assert.equal(burst.graph.nodes[2].params.color, 'red');

  const vip = presetDraftGraph({ name: 'voice-vip', event_type: 'voice_leave' });
  assert.deepEqual(vip.graph.nodes[1].params, { minutes: 300 });

  const welcome = presetDraftGraph({ name: 'welcome-voice', event_type: 'voice_join' });
  assert.deepEqual(kinds(welcome), ['trigger:voice_join', 'action:send_message']);
});

test('presetDraftGraph: unknown registry names degrade to a bare trigger', () => {
  const g = presetDraftGraph({ name: 'future-preset', event_type: 'member_join' });
  assert.deepEqual(g.graph.nodes.map((n) => n.kind), ['member_join']);
  assert.deepEqual(g.graph.edges, []);
  assert.equal(presetDraftGraph(null).graph.nodes[0].kind, 'level_up');
});

// -- Boolean group editing helpers (flow11-booledit) -------------------
// Mirrors core.flows _validate_bool_group: or >= 2 children, not == 1,
// <= 3 leaves total, depth <= 2. There is no backend "and" group op
// (the top-level chain is the AND), so helpers must never emit one.

const leaf = (kind, params = {}) => ({ kind, ...params });
const orGroup = (...children) => ({ op: 'or', children });
const notGroup = (child) => ({ op: 'not', children: [child] });

test('bool edit: switch op legality (not == 1 child, or >= 2)', () => {
  const or2 = orGroup(leaf('level_at_least', { level: 5 }), leaf('channel_is', { channel_id: '42' }));
  assert.equal(canSwitchBoolOp(or2, 'or'), true);
  assert.equal(canSwitchBoolOp(or2, 'not'), false);
  assert.equal(switchBoolOp(or2, 'not'), null);
  assert.deepEqual(switchBoolOp(or2, 'or'), or2);
  const not1 = notGroup(leaf('level_at_least', { level: 5 }));
  assert.equal(canSwitchBoolOp(not1, 'not'), true);
  assert.equal(canSwitchBoolOp(not1, 'or'), false);
  assert.equal(switchBoolOp(not1, 'or'), null);
  // No "and" op exists on the backend; it must never be switchable/emitted.
  assert.equal(canSwitchBoolOp(or2, 'and'), false);
  assert.equal(switchBoolOp(or2, 'and'), null);
  assert.equal(switchBoolOp(leaf('level_at_least', { level: 1 }), 'or'), null);
  // Immutability: original untouched.
  assert.equal(or2.op, 'or');
  assert.equal(or2.children.length, 2);
});

test('bool edit: add/remove child with arity and leaf-cap enforcement', () => {
  const or2 = orGroup(leaf('level_at_least', { level: 5 }), leaf('level_at_least', { level: 9 }));
  const added = addBoolChild(or2, makeLeafEntry('channel_is'), 2);
  assert.equal(added.children.length, 3);
  assert.deepEqual(added.children[2], { kind: 'channel_is', channel_id: '' });
  assert.equal(or2.children.length, 2); // input untouched
  // Cap: whole-rule total already at 3 -> refused.
  assert.equal(addBoolChild(or2, makeLeafEntry('channel_is'), 3), null);
  assert.equal(addBoolChild(or2, makeLeafEntry('channel_is'), MAX_BOOL_LEAF_COUNT), null);
  // not groups never grow.
  assert.equal(addBoolChild(notGroup(leaf('level_at_least', { level: 1 })), makeLeafEntry('actor_is'), 1), null);
  // Removal keeps or >= 2; not children cannot be removed.
  const or3 = orGroup(leaf('level_at_least', { level: 1 }), leaf('level_at_least', { level: 2 }), leaf('level_at_least', { level: 3 }));
  assert.equal(removeBoolChild(or3, 1).children.length, 2);
  assert.equal(removeBoolChild(or2, 0), null);
  assert.equal(removeBoolChild(notGroup(leaf('level_at_least', { level: 1 })), 0), null);
  assert.equal(removeBoolChild(or3, 9), null);
  assert.equal(removeBoolChild(or3, -1), null);
  assert.equal(or3.children.length, 3);
});

test('bool edit: toggle NOT wraps/unwraps a single leaf, depth <= 2 enforced', () => {
  const lf = leaf('level_at_least', { level: 7 });
  assert.deepEqual(toggleNotEntry(lf), { op: 'not', children: [lf] });
  assert.deepEqual(toggleNotEntry(notGroup(lf)), lf);
  assert.deepEqual(unwrapNotEntry(notGroup(lf)), lf);
  assert.equal(unwrapNotEntry(orGroup(lf, lf)), null);
  assert.deepEqual(wrapLeafAsNot(lf), { op: 'not', children: [lf] });
  assert.equal(wrapLeafAsNot(notGroup(lf)), null);
  // Legacy negated-leaf alias unwraps by dropping the flag.
  assert.deepEqual(toggleNotEntry({ kind: 'level_at_least', level: 7, not: true }),
    { kind: 'level_at_least', level: 7 });
  // OR groups cannot be NOT-toggled.
  assert.equal(toggleNotEntry(orGroup(lf, lf)), null);
  // Depth: leaf inside a depth-1 group may wrap (becomes depth 2);
  // a leaf already at depth 2 may not.
  assert.ok(toggleNotEntry(lf, 1));
  assert.deepEqual(toggleNotEntry(lf, MAX_BOOL_GROUP_DEPTH), null);
  assert.equal(wrapLeafAsNot(lf, 2), null);
  // Adding a depth-2 subgroup into a depth-2 or group would exceed
  // depth (3); a wrapped leaf (depth 2 total) is still fine there.
  const deepOr = orGroup(notGroup(lf), leaf('actor_is', { actor_id: '1' }));
  assert.equal(boolEntryDepth(deepOr), 2);
  assert.ok(addBoolChild(deepOr, wrapLeafAsNot(leaf('channel_is', { channel_id: '3' })), 2));
  assert.equal(addBoolChild(deepOr, orGroup(notGroup(lf), leaf('channel_is', { channel_id: '3' })), 2), null);
  // ...but a plain leaf at depth 2 is fine.
  assert.ok(addBoolChild(deepOr, leaf('channel_is', { channel_id: '3' }), 2));
});

test('bool edit: leaf counts, depth, whole-graph total, validate codes', () => {
  const lf = leaf('level_at_least', { level: 1 });
  assert.equal(boolEntryLeafCount(lf), 1);
  assert.equal(boolEntryLeafCount(orGroup(lf, notGroup(lf))), 2);
  assert.equal(boolEntryDepth(lf), 0);
  assert.equal(boolEntryDepth(notGroup(lf)), 1);
  assert.equal(boolEntryDepth(orGroup(notGroup(lf), lf)), 2);
  assert.equal(boolEntryDepth(orGroup(orGroup(notGroup(lf), lf), lf)), 3);
  assert.equal(boolEntryOp({ op: 'or', children: [] }), 'or');
  assert.equal(boolEntryOp({ any_of: [] }), 'or');
  assert.equal(boolEntryOp(lf), null);
  assert.deepEqual(boolEntryChildren(notGroup(lf)), [lf]);

  const nodes = [
    { id: 'trigger', type: 'trigger', kind: 'level_up', params: {} },
    { id: 'c1', type: 'condition', kind: 'level_at_least', params: { level: 1 } },
    { id: 'c2', type: 'condition', kind: 'or', params: { op: 'or', children: [lf, leaf('actor_is', { actor_id: '9' })] } },
    { id: 'a1', type: 'action', kind: 'send_message', params: { template: 'hi' } },
  ];
  assert.equal(totalConditionLeafCount(nodes), 3);

  assert.deepEqual(validateBoolEntry(orGroup(lf, lf)), { ok: true, code: 'ok' });
  assert.deepEqual(validateBoolEntry(notGroup(lf)), { ok: true, code: 'ok' });
  assert.equal(validateBoolEntry({ op: 'not', children: [lf, lf] }).code, 'not_child_count');
  assert.equal(validateBoolEntry({ op: 'or', children: [lf] }).code, 'or_child_count');
  assert.equal(validateBoolEntry(orGroup(orGroup(notGroup(lf), lf), lf)).code, 'too_deep');
  assert.equal(validateBoolEntry(orGroup(lf, lf, lf, lf)).code, 'too_many_leaves');
  assert.equal(validateBoolEntry(orGroup(lf, lf), 4).code, 'too_many_leaves');
  assert.equal(validateBoolEntry(lf).code, 'bad_op');
  assert.equal(MAX_BOOL_LEAF_COUNT, 3);
  assert.equal(MAX_BOOL_GROUP_DEPTH, 2);
});

test('bool edit: round-trip shape + cleanParams recursion (validate_graph -> validate_rule)', () => {
  // A group edited through the helpers, cleaned for save, must be
  // exactly the {op, children:[{kind, ...params}]} shape the backend
  // _graph_clean_bool_entry accepts and validate_rule re-validates.
  const edited = addBoolChild(
    orGroup(leaf('level_at_least', { level: '5' }), leaf('channel_is', { channel_id: '' })),
    toggleNotEntry(leaf('msg_burst', { count: '20', window_seconds: '180' })),
    2,
  );
  assert.ok(edited);
  const cleaned = cleanParams({ op: edited.op, children: edited.children }, 'or');
  assert.deepEqual(cleaned, {
    op: 'or',
    children: [
      { kind: 'level_at_least', level: 5 },
      { kind: 'channel_is' },
      { op: 'not', children: [{ kind: 'msg_burst', count: 20, window_seconds: 180 }] },
    ],
  });
  // Graph-shaped leaf (params nested) also normalises to rule shape.
  assert.deepEqual(
    cleanBoolEntry({ type: 'condition', kind: 'level_at_least', params: { level: '3' } }),
    { kind: 'level_at_least', level: 3 },
  );
  // Switching a 2-child or to not is refused before it can be saved.
  assert.equal(switchBoolOp(edited, 'not'), null);
  // PARAM_KEYS for the group kinds stay the backend allowlist.
  assert.deepEqual(PARAM_KEYS.or, ['op', 'children']);
  assert.deepEqual(PARAM_KEYS.not, ['op', 'children']);
});

// -- Logic gates (gate nodes <-> backend conditions) -------------------
// Representation: kind 'gate', params {op, children}. Compilation
// targets only shapes core.flows validates today: the top-level
// conditions list is the AND, {op:'or'} the OR group, {op:'not'}
// the NOT wrapper. The backend rejects {op:'and'} (bad_condition)
// and graph kind 'gate' (bad_condition_kind), so gates must compile
// client-side and never reach validate_graph as-is.
const gateEntry = (op, ...children) => ({ kind: 'gate', params: { op, children } });
const glf = (level) => leaf('level_at_least', { level });

test('gate: representation constants, defaults, never creatable', () => {
  assert.equal(GATE_KIND, 'gate');
  assert.deepEqual(GATE_OPS, ['and', 'or', 'not']);
  assert.deepEqual(PARAM_KEYS.gate, ['op', 'children']);
  assert.deepEqual(defaultParams('gate'), { op: 'and', children: [] });
  assert.deepEqual(makeGateEntry('or', [glf(1)]), gateEntry('or', glf(1)));
  assert.equal(isGateEntry(gateEntry('and', glf(1))), true);
  assert.equal(isGateEntry({ kind: 'gate', op: 'or', children: [] }), true);
  assert.equal(isGateEntry(glf(1)), false);
  assert.equal(gateOpOf(gateEntry('not', glf(1))), 'not');
  assert.equal(gateOpOf({ kind: 'gate', op: 'or', children: [] }), 'or');
  assert.equal(gateOpOf({ kind: 'gate', params: { op: 'xor', children: [] } }), null);
  assert.equal(gateOpOf(glf(1)), null);
  assert.deepEqual(creatableConditionKinds({ condition_kinds: ['gate', 'level_at_least', 'or'] }), ['level_at_least']);
  assert.equal(conditionPaletteEntries({ condition_kinds: ['gate', 'level_at_least'] }).some((e) => e.kind === 'gate'), false);
});

test('gate compile: and splices, or/not become backend groups', () => {
  const [a, b, c] = [glf(1), glf(2), glf(3)];
  assert.deepEqual(gateEntryToConditionEntries(gateEntry('or', a, b)),
    [{ op: 'or', children: [a, b] }]);
  assert.deepEqual(gateEntryToConditionEntries(gateEntry('not', a)),
    [{ op: 'not', children: [a] }]);
  assert.deepEqual(gateEntryToConditionEntries(gateEntry('and', a, b)), [a, b]);
  // Nested AND flattens into the surrounding chain.
  assert.deepEqual(gateEntryToConditionEntries(gateEntry('and', a, gateEntry('and', b, c))), [a, b, c]);
  // NOT over an OR gate stays a depth-2 backend group.
  assert.deepEqual(gateEntryToConditionEntries(gateEntry('not', gateEntry('or', a, b))),
    [{ op: 'not', children: [{ op: 'or', children: [a, b] }] }]);
  // One-child OR collapses to the child (backend or needs >= 2).
  assert.deepEqual(gateEntryToConditionEntries(gateEntry('or', a)), [a]);
  // Backend aliases compile identically.
  assert.deepEqual(gateEntryToConditionEntries({ any_of: [a, b] }), [{ op: 'or', children: [a, b] }]);
  assert.deepEqual(gateEntryToConditionEntries({ kind: 'level_at_least', level: 5, not: true }),
    [{ op: 'not', children: [{ kind: 'level_at_least', level: 5 }] }]);
  assert.deepEqual(gateEntryToConditionEntries(orGroup(a, notGroup(b))),
    [{ op: 'or', children: [a, { op: 'not', children: [b] }] }]);
  // Whole-list compile splices AND gates between plain entries.
  assert.deepEqual(gateEntriesToConditionEntries([gateEntry('and', a, b), c]), [a, b, c]);
  // Graph-shaped gate node + graph leaf children clean to rule shape.
  const node = {
    id: 'g1', type: 'condition', kind: 'gate',
    params: {
      op: 'or',
      children: [
        { type: 'condition', kind: 'level_at_least', params: { level: '5' } },
        { kind: 'channel_is', channel_id: '42' },
      ],
    },
  };
  assert.deepEqual(gateEntryToConditionEntries(node), [{
    op: 'or',
    children: [{ kind: 'level_at_least', level: 5 }, { kind: 'channel_is', channel_id: '42' }],
  }]);
});

test('gate load: any/not structures become gate entries; round-trip', () => {
  const [a, b] = [glf(1), glf(2)];
  assert.deepEqual(conditionEntryToGateEntry({ op: 'or', children: [a, b] }), gateEntry('or', a, b));
  assert.deepEqual(conditionEntryToGateEntry({ op: 'not', children: [a] }), gateEntry('not', a));
  assert.deepEqual(conditionEntryToGateEntry({ any_of: [a, b] }), gateEntry('or', a, b));
  assert.deepEqual(conditionEntryToGateEntry({ kind: 'level_at_least', level: 5, not: true }),
    gateEntry('not', { kind: 'level_at_least', level: 5 }));
  assert.deepEqual(conditionEntryToGateEntry(a), a);
  // Exact round-trip for or/not gate trees: load(save(x)) === x.
  const orTree = [gateEntry('or', a, gateEntry('not', b))];
  assert.deepEqual(conditionEntriesToGateEntries(gateEntriesToConditionEntries(orTree)), orTree);
  const notTree = [gateEntry('not', gateEntry('or', a, b))];
  assert.deepEqual(conditionEntriesToGateEntries(gateEntriesToConditionEntries(notTree)), notTree);
  // AND has no backend marker: it loads back as its promoted
  // entries, and from there the round-trip is a fixed point.
  const andTree = [gateEntry('and', a, b)];
  const loadedAnd = conditionEntriesToGateEntries(gateEntriesToConditionEntries(andTree));
  assert.deepEqual(loadedAnd, [a, b]);
  assert.deepEqual(gateEntriesToConditionEntries(loadedAnd), gateEntriesToConditionEntries(andTree));
  assert.deepEqual(
    conditionEntriesToGateEntries(gateEntriesToConditionEntries(loadedAnd)), loadedAnd);
  // Inputs are never mutated by compile/load.
  const orig = gateEntry('or', glf(1), gateEntry('not', glf(2)));
  const snapshot = JSON.parse(JSON.stringify(orig));
  conditionEntriesToGateEntries(gateEntriesToConditionEntries([orig]));
  assert.deepEqual(orig, snapshot);
});

test('gate validation: arities, dangling, AND placement, caps, depth', () => {
  const [a, b] = [glf(1), glf(2)];
  assert.deepEqual(validateGateEntry(gateEntry('or', a)), { ok: true, code: 'ok' });
  assert.deepEqual(validateGateEntry(gateEntry('and', a)), { ok: true, code: 'ok' });
  assert.deepEqual(validateGateEntry(gateEntry('not', a)), { ok: true, code: 'ok' });
  assert.equal(validateGateEntry(gateEntry('not')).code, 'not_child_count');
  assert.equal(validateGateEntry(gateEntry('not', a, b)).code, 'not_child_count');
  assert.equal(validateGateEntry(gateEntry('or')).code, 'or_child_count');
  assert.equal(validateGateEntry(gateEntry('and')).code, 'and_child_count');
  assert.equal(validateGateEntry({ kind: 'gate', params: { children: [a] } }).code, 'bad_op');
  assert.equal(validateGateEntry({ kind: 'gate', params: { op: 'xor', children: [a] } }).code, 'bad_op');
  // Dangling children fail loudly, never silently drop.
  assert.equal(validateGateEntry(gateEntry('or', a, null)).code, 'dangling_child');
  assert.equal(validateGateEntry(gateEntry('or', a, {})).code, 'dangling_child');
  assert.equal(validateGateEntry(null).code, 'dangling_child');
  assert.equal(gateEntryToConditionEntries(gateEntry('or', a, null)), null);
  assert.equal(gateEntryToConditionEntries(gateEntry('and')), null);
  // AND inside an or/not group has no backend shape: rejected.
  assert.equal(validateGateEntry(gateEntry('or', gateEntry('and', a, b), a)).code, 'gate_and_in_group');
  assert.equal(validateGateEntry(gateEntry('not', gateEntry('and', a, b))).code, 'gate_and_in_group');
  assert.equal(gateEntryToConditionEntries(gateEntry('not', gateEntry('and', a, b))), null);
  // Also through a plain backend group (validateBoolEntry surface).
  assert.equal(validateBoolEntry(orGroup(gateEntry('and', a, b), a)).code, 'gate_and_in_group');
  assert.deepEqual(validateBoolEntry(gateEntry('or', a)), { ok: true, code: 'ok' });
  // Depth <= 2 through gates; AND splice adds no depth.
  assert.equal(validateGateEntry(gateEntry('not', gateEntry('not', gateEntry('not', a)))).code, 'too_deep');
  assert.deepEqual(validateGateEntry(gateEntry('and', gateEntry('not', gateEntry('or', a, b)))), { ok: true, code: 'ok' });
  // Leaf cap <= 3 counted through nested gates / splices.
  assert.equal(validateGateEntry(gateEntry('or', a, b, a, b)).code, 'too_many_leaves');
  assert.equal(validateGateEntries([gateEntry('and', a, b), a, b]).code, 'too_many_leaves');
  assert.equal(gateEntriesToConditionEntries([gateEntry('and', a, b), a, b]), null);
  assert.deepEqual(validateGateEntries([gateEntry('and', a, b), a]), { ok: true, code: 'ok' });
  // Zero-child gate *node* in a graph list fails, not dropped.
  const dangling = [{ id: 'g1', type: 'condition', kind: 'gate', params: { op: 'and', children: [] } }];
  assert.equal(validateGateEntries(dangling).code, 'and_child_count');
});

test('gate-aware existing helpers: leaves, depth, gating warnings, cleaning', () => {
  const [a, b] = [glf(1), glf(2)];
  assert.equal(boolEntryOp(gateEntry('and', a, b)), 'and');
  assert.equal(boolEntryOp(gateEntry('or', a, b)), 'or');
  assert.equal(boolEntryLeafCount(gateEntry('and', a, gateEntry('or', a, b))), 3);
  assert.equal(boolEntryDepth(gateEntry('and', a)), 0);
  assert.equal(boolEntryDepth(gateEntry('or', a, b)), 1);
  assert.equal(boolEntryDepth(gateEntry('and', gateEntry('not', gateEntry('or', a, b)))), 2);
  const nodes = [
    { id: 'trigger', type: 'trigger', kind: 'level_up', params: {} },
    { id: 'g1', type: 'condition', kind: 'gate', params: { op: 'or', children: [a, { kind: 'msg_burst', count: 20, window_seconds: 180 }] } },
    { id: 'c1', type: 'condition', kind: 'level_at_least', params: { level: 1 } },
    { id: 'a1', type: 'action', kind: 'send_message', params: { template: 'hi' } },
  ];
  assert.equal(totalConditionLeafCount(nodes), 3);
  assert.deepEqual(collectConditionLeaves(nodes).map((l) => l.kind),
    ['level_at_least', 'msg_burst', 'level_at_least']);
  // Feature/trigger gates see burst leaves hidden inside a gate.
  assert.ok(triggerGatingWarnings(nodes).some((w) => w.code === 'burst_requires_message_created'));
  // Payload cleaning keeps gate shape and cleans leaves recursively.
  assert.deepEqual(
    cleanParams({ op: 'or', children: [{ kind: 'level_at_least', level: '5' }, gateEntry('not', b)] }, 'gate'),
    { op: 'or', children: [{ kind: 'level_at_least', level: 5 }, gateEntry('not', b)] });
  assert.deepEqual(cleanBoolEntry(gateEntry('and', a)), gateEntry('and', a));
  assert.deepEqual(
    cleanParams({ op: 'or', children: [gateEntry('not', a), b] }, 'or'),
    { op: 'or', children: [gateEntry('not', a), b] });
});

test('normalizeMembers: /discord-members payload shapes land on one {id, name}', () => {
  // Bare array from GET /api/discord-members/{guild} (PanelAuth shape).
  assert.deepEqual(
    normalizeMembers([{ id: '111', username: 'ayse', avatar: 'abc' }, { id: 222, username: 'bob' }]),
    [{ id: '111', name: 'ayse' }, { id: '222', name: 'bob' }],
  );
  // {members: [...]} wrapper + already-normalised {id, name} entries.
  assert.deepEqual(
    normalizeMembers({ members: [{ id: '333', name: 'can' }] }),
    [{ id: '333', name: 'can' }],
  );
  // Alt id/name spellings fall back in order; missing names use the id.
  assert.deepEqual(
    normalizeMembers([
      { user_id: '444', global_name: 'Deniz' },
      { member_id: '555' },
      { id: '666', display_name: 'Ece' },
    ]),
    [{ id: '444', name: 'Deniz' }, { id: '555', name: '555' }, { id: '666', name: 'Ece' }],
  );
  // Id-less rows drop; duplicate snowflakes keep the first entry.
  assert.deepEqual(
    normalizeMembers([{ username: 'ghost' }, null, { id: '777', name: 'first' }, { id: '777', name: 'second' }]),
    [{ id: '777', name: 'first' }],
  );
  assert.deepEqual(normalizeMembers(undefined), []);
  assert.deepEqual(normalizeMembers(null), []);
  assert.deepEqual(normalizeMembers({}), []);
});
test('filterMembers: case-insensitive name search, bounded picker page', () => {
  const members = normalizeMembers([
    { id: '1', username: 'Ayse' },
    { id: '2', username: 'mehmet' },
    { id: '3', username: 'AYLIN' },
  ]);
  assert.deepEqual(filterMembers(members, 'ay').map((m) => m.id), ['1', '3']);
  assert.deepEqual(filterMembers(members, ' AY ').map((m) => m.id), ['1', '3']);
  assert.deepEqual(filterMembers(members, 'zzz'), []);
  // Empty query = first page only, never the whole roster.
  assert.deepEqual(filterMembers(members, '').map((m) => m.id), ['1', '2', '3']);
  assert.equal(filterMembers(members, '', 2).length, 2);
  const big = Array.from({ length: 300 }, (_, i) => ({ id: String(i), name: `user${i}` }));
  assert.equal(filterMembers(big, 'user').length, MEMBER_PICKER_LIMIT);
  assert.equal(filterMembers(big, '').length, MEMBER_PICKER_LIMIT);
  assert.deepEqual(filterMembers(null, 'x'), []);
});

test('memberPageParams: paged-mode params (q trimmed, limit 50 default, offset clamped)', () => {
  assert.deepEqual(memberPageParams({ q: ' ayse ', limit: 50, offset: 0 }), { q: 'ayse', limit: 50, offset: 0 });
  assert.deepEqual(memberPageParams({ query: 'bob' }), { q: 'bob', limit: MEMBER_PICKER_LIMIT, offset: 0 });
  assert.deepEqual(memberPageParams({ q: '', limit: 50, offset: 50 }), { q: '', limit: 50, offset: 50 });
  assert.deepEqual(memberPageParams({ q: 'x', limit: -1, offset: -5 }), { q: 'x', limit: MEMBER_PICKER_LIMIT, offset: 0 });
  assert.deepEqual(memberPageParams(), { q: '', limit: MEMBER_PICKER_LIMIT, offset: 0 });
});

test('parseMemberPage: envelope + bare-list degradation', () => {
  const env = parseMemberPage({ members: [{ id: '1', username: 'Ayse' }, { id: '2', username: 'bob' }], total: 120, matched: 75, limit: 50, offset: 0, q: 'a' });
  assert.deepEqual(env.members, [{ id: '1', name: 'Ayse' }, { id: '2', name: 'bob' }]);
  assert.equal(env.total, 120); assert.equal(env.matched, 75);
  assert.equal(env.limit, 50); assert.equal(env.offset, 0); assert.equal(env.q, 'a');
  const bare = parseMemberPage([{ id: '9', username: 'zeynep' }]);
  assert.deepEqual(bare.members, [{ id: '9', name: 'zeynep' }]);
  assert.equal(bare.matched, 1); assert.equal(bare.total, 1); assert.equal(bare.q, '');
  assert.deepEqual(parseMemberPage(undefined).members, []);
  assert.deepEqual(parseMemberPage({}).members, []);
  // Missing/garbage counts fall back to the page itself, never NaN.
  const sloppy = parseMemberPage({ members: [{ id: '3', username: 'can' }], matched: 'x', total: null, limit: 0, offset: -1 });
  assert.equal(sloppy.matched, 1); assert.equal(sloppy.offset, 0);
});

test('memberPageHasMore/nextMemberPageParams: stops at matched, empty page stops', () => {
  const p1 = { members: Array.from({ length: 50 }, (_, i) => ({ id: String(i), name: `u${i}` })), matched: 120, total: 5000, limit: 50, offset: 0, q: '' };
  assert.equal(memberPageHasMore(p1), true);
  assert.deepEqual(nextMemberPageParams(p1), { q: '', limit: 50, offset: 50 });
  const p2 = { ...p1, offset: 50 };
  assert.deepEqual(nextMemberPageParams(p2), { q: '', limit: 50, offset: 100 });
  const last = { ...p1, offset: 100, members: p1.members.slice(0, 20) };
  assert.equal(memberPageHasMore(last), false);
  assert.equal(nextMemberPageParams(last), null);
  assert.equal(memberPageHasMore({ ...p1, members: [] }), false);
  assert.equal(nextMemberPageParams({ ...p1, members: [] }), null);
  // q-filtered: matched (not total) is the stop line.
  assert.equal(memberPageHasMore({ ...p1, matched: 50, total: 5000 }), false);
});

test('appendMemberPage: dedupes by snowflake across pages, first wins, order kept', () => {
  const first = normalizeMembers([{ id: '1', username: 'a' }, { id: '2', username: 'b' }]);
  const merged = appendMemberPage(first, parseMemberPage({ members: [{ id: '2', username: 'b-DUP' }, { id: '3', username: 'c' }], total: 3, matched: 3, limit: 50, offset: 2, q: '' }));
  assert.deepEqual(merged, [{ id: '1', name: 'a' }, { id: '2', name: 'b' }, { id: '3', name: 'c' }]);
  assert.deepEqual(appendMemberPage(first, [{ id: '3', name: 'c' }]).map((m) => m.id), ['1', '2', '3']);
  assert.deepEqual(appendMemberPage(null, null), []);
});

test('visibleActorMembers: server page as-is when q matches; client filter only in debounce lag / fallback', () => {
  const loaded = [{ id: '1', name: 'Ayse' }, { id: '2', name: 'mehmet' }];
  const fallback = [{ id: '9', name: 'zeynep' }];
  // q matches the fetched pages: server already filtered (incl. nick/
  // global matches the client cannot see) — never re-filter, and a
  // server-empty result stays empty instead of reviving the fallback.
  assert.deepEqual(visibleActorMembers({ members: loaded, serverQ: 'ay', query: 'ay', fallback }), loaded);
  assert.deepEqual(visibleActorMembers({ members: [], serverQ: 'zzz', query: 'zzz', fallback }), []);
  // Debounce lag: typed query differs from the loaded pages' q ->
  // instant refinement over already-loaded pages only.
  assert.deepEqual(visibleActorMembers({ members: loaded, serverQ: 'a', query: 'meh', fallback }).map((m) => m.id), ['2']);
  // Pre-fetch (no server page yet) and fetch-failed: bare-list fallback.
  assert.deepEqual(visibleActorMembers({ members: [], serverQ: null, query: 'zey', fallback }).map((m) => m.id), ['9']);
  assert.deepEqual(visibleActorMembers({ members: loaded, serverQ: 'a', query: 'zey', fallback, failed: true }).map((m) => m.id), ['9']);
});

test('spliceAndGateNodes: AND gate splices children into the chain with edges rewired', () => {
  const nodes = [
    { id: 'trigger', type: 'trigger', kind: 'voice_join', params: {}, position: { x: 0, y: 0 } },
    { id: 'gate1', type: 'condition', kind: 'gate', params: { op: 'and', children: [
      { kind: 'channel_is', channel_id: '111' },
      { kind: 'level_at_least', level: 5 },
    ] }, position: { x: 100, y: 0 } },
    { id: 'act1', type: 'action', kind: 'send_message', params: { template: 'hi' }, position: { x: 200, y: 0 } },
  ];
  const edges = [{ from: 'trigger', to: 'gate1' }, { from: 'gate1', to: 'act1' }];
  const out = spliceAndGateNodes(nodes, edges);
  assert.deepEqual(out.nodes.map((n) => n.id), ['trigger', 'gate1-and-0', 'gate1-and-1', 'act1']);
  assert.equal(out.nodes[1].kind, 'channel_is');
  assert.deepEqual(out.nodes[1].params, { channel_id: '111' });
  assert.equal(out.nodes[2].kind, 'level_at_least');
  assert.deepEqual(out.nodes[2].params, { level: 5 });
  assert.ok(out.edges.some((e) => e.from === 'trigger' && e.to === 'gate1-and-0'));
  assert.ok(out.edges.some((e) => e.from === 'gate1-and-0' && e.to === 'gate1-and-1'));
  assert.ok(out.edges.some((e) => e.from === 'gate1-and-1' && e.to === 'act1'));
  assert.ok(!out.nodes.some((n) => n.kind === 'gate'), 'no gate kind reaches the backend payload');
});

test('spliceAndGateNodes: nested AND flattens, OR child becomes bool node, zero-child AND untouched', () => {
  const orChild = { op: 'or', children: [{ kind: 'channel_is', channel_id: '1' }, { kind: 'channel_is', channel_id: '2' }] };
  const nested = { kind: 'gate', params: { op: 'and', children: [{ kind: 'level_at_least', level: 3 }, orChild] } };
  const nodes = [
    { id: 'g', type: 'condition', kind: 'gate', params: { op: 'and', children: [nested, { kind: 'actor_is', actor_id: '9' }] }, position: { x: 0, y: 0 } },
    { id: 'g0', type: 'condition', kind: 'gate', params: { op: 'and', children: [] }, position: { x: 0, y: 0 } },
  ];
  const out = spliceAndGateNodes(nodes, [{ from: 'g', to: 'g0' }]);
  assert.deepEqual(out.nodes.map((n) => n.kind), ['level_at_least', 'or', 'actor_is', 'gate']);
  assert.equal(out.nodes[1].params.op, 'or');
  assert.deepEqual(out.edges, [
    { from: 'g-and-1', to: 'g0' },
    { from: 'g-and-0-0', to: 'g-and-0-1' },
    { from: 'g-and-0-1', to: 'g-and-1' },
  ]);
});
