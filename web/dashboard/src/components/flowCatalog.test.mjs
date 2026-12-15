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
} from './flowCatalog.js';

// Phase-3 editor catalog definitions must mirror the backend graph
// contract (core.flows GRAPH_PARAM_KEYS / INVOKE_REGISTRY):
// message_created trigger, content_* conditions with a single
// literal param, and invoke_command tiered per key — rep_count (L2)
// and slowmode (L1, required bounded-int seconds).

test('Phase-3 kinds: message_created + content_* (literal) + invoke_command', () => {
  assert.deepEqual(PHASE3_EVENTS, ['message_created']);
  assert.deepEqual(CONTENT_CONDITION_KINDS, [
    'content_exact', 'content_prefix', 'content_contains', 'content_word',
  ]);
  for (const kind of CONTENT_CONDITION_KINDS) {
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
