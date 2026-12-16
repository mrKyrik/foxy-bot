import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CALLBACK_TIMEOUT_MS,
  callbackPreExchangeErrorKey,
  mapCallbackExchangeError,
  authFailureReasonKey,
} from './authCallback.js';
import { classifyOverview } from './overviewState.js';

const params = (obj) => new URLSearchParams(obj);

test('callback: Discord denial is distinct from missing code', () => {
  assert.equal(callbackPreExchangeErrorKey(params({ error: 'access_denied', error_description: 'The resource owner denied' })), 'common.callback_access_denied');
  assert.equal(callbackPreExchangeErrorKey(params({})), 'common.callback_no_code');
  assert.equal(callbackPreExchangeErrorKey(params({ error: 'temporarily_unavailable' })), 'common.callback_generic_failure');
  assert.equal(callbackPreExchangeErrorKey(params({ code: 'abc' })), null);
});

test('callback: raw backend/Discord bodies never surface from exchange errors', () => {
  const rawJson = { response: { status: 400, data: { detail: '{"error":"invalid_grant","stack":"secret"}' } }, message: 'Request failed 400 {"x":1}' };
  const key = mapCallbackExchangeError(rawJson);
  assert.equal(key, 'common.callback_generic_failure');
  assert.ok(!key.includes('invalid_grant') && !key.includes('{'));
  assert.equal(mapCallbackExchangeError(new Error('{"detail":"boom"}')), 'common.callback_generic_failure');
  assert.equal(mapCallbackExchangeError(null), 'common.callback_generic_failure');
});

test('callback: timeout shapes map to timed_out; timeout is bounded', () => {
  assert.ok(CALLBACK_TIMEOUT_MS > 0 && CALLBACK_TIMEOUT_MS <= 30000);
  assert.equal(mapCallbackExchangeError({ code: 'ECONNABORTED', message: 'timeout of 15000ms exceeded' }), 'common.callback_timed_out');
  assert.equal(mapCallbackExchangeError({ name: 'TimeoutError' }), 'common.callback_timed_out');
  assert.equal(mapCallbackExchangeError({ code: 'ERR_CANCELED', cause: { name: 'TimeoutError' } }), 'common.callback_timed_out');
});

test('401/403 forced-logout reasons', () => {
  assert.equal(authFailureReasonKey(401), 'common.session_expired');
  assert.equal(authFailureReasonKey(403), 'common.no_permission');
  assert.equal(authFailureReasonKey(500), null);
  assert.equal(authFailureReasonKey(NaN), null);
});

test('overview classification: loading vs error vs empty vs ready', () => {
  const base = { activeGuildId: 'g1', loading: true, loadError: '', stats: null };
  assert.equal(classifyOverview(base), 'loading');
  assert.equal(classifyOverview({ ...base, loading: false }), 'loading');
  assert.equal(classifyOverview({ ...base, activeGuildId: null, loading: false }), 'loading');
  assert.equal(classifyOverview({ ...base, loadError: 'x' }), 'error');
  // stats present wins over loading/error (background refresh / stale banner)
  assert.equal(classifyOverview({ ...base, stats: { recent_logs: [] } }), 'empty');
  assert.equal(classifyOverview({ ...base, stats: {} }), 'empty');
  assert.equal(classifyOverview({ ...base, stats: { recent_logs: [{ event_type: 'BAN' }] } }), 'ready');
  assert.equal(classifyOverview({ ...base, loadError: 'x', stats: { recent_logs: [{}] } }), 'ready');
  assert.equal(classifyOverview({ ...base, loadError: 'x', stats: { recent_logs: [] } }), 'empty');
});
