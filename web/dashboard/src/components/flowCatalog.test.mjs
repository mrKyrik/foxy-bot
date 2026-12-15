import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  PARAM_KEYS, PHASE3_EVENTS, CONTENT_CONDITION_KINDS,
  CONTENT_LITERAL_MAX_CHARS, INVOKE_COMMAND_KIND, INVOKE_TIER,
  INVOKE_REGISTRY_V1, INVOKE_ARG_SCHEMAS, invokeArgDefaults,
  defaultParams, cleanParams, catalogAdvertisesInvoke,
  NUMERIC_PARAM_KEYS, EMBED_COLORS, isBoolOpKind, isBoolOpNode,
  creatableConditionKinds, embedColorsOf, presetDraftGraph,
  normalizeMembers, filterMembers, MEMBER_PICKER_LIMIT,
} from './flowCatalog.js';

// Phase-3 editor catalog definitions must mirror the backend graph
// contract (core.flows GRAPH_PARAM_KEYS / INVOKE_REGISTRY on the
// Phase-3 branches): message_created trigger, content_* conditions
// with a single literal param, and invoke_command (L2) whose v1
// registry holds rep_count only with structured argv.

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

test('invoke registry v1: rep_count only enabled, argv schema defaults fill', () => {
  const enabled = INVOKE_REGISTRY_V1.filter((e) => e.enabled).map((e) => e.key);
  assert.deepEqual(enabled, ['rep_count']);
  assert.deepEqual(INVOKE_ARG_SCHEMAS.rep_count, {
    target_member_ref: { enum: ['actor'], default: 'actor' },
    target_channel_ref: { enum: ['event'], default: 'event' },
  });
  assert.deepEqual(invokeArgDefaults('rep_count'), {
    target_member_ref: 'actor', target_channel_ref: 'event',
  });
  assert.deepEqual(invokeArgDefaults('slowmode'), {});
  assert.deepEqual(defaultParams('invoke_command'), {
    flow_command_key: 'rep_count',
    flow_args: { target_member_ref: 'actor', target_channel_ref: 'event' },
  });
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
