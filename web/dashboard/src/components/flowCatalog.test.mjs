import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  PARAM_KEYS, PHASE3_EVENTS, CONTENT_CONDITION_KINDS,
  CONTENT_LITERAL_MAX_CHARS, INVOKE_COMMAND_KIND, INVOKE_TIER,
  INVOKE_REGISTRY_V1, INVOKE_ARG_SCHEMAS, invokeArgDefaults,
  defaultParams, cleanParams, catalogAdvertisesInvoke,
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
