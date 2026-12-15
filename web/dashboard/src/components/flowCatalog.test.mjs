import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  PARAM_KEYS, NUMERIC_PARAM_KEYS, EMBED_COLORS, defaultParams,
  isBoolOpKind, isBoolOpNode, creatableConditionKinds, embedColorsOf,
} from './flowCatalog.js';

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
