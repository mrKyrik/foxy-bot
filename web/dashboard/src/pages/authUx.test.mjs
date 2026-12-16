import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, '..');
const read = (rel) => readFileSync(join(src, rel), 'utf8');
const callback = read('pages/CallbackPage.jsx');
const config = read('config.js');
const login = read('pages/LoginPage.jsx');
const overview = read('pages/OverviewPage.jsx');
const mainLayout = read('layouts/MainLayout.jsx');

test('callback wiring: denial classified pre-exchange, bounded timeout, retry/back actions, no raw body', () => {
  assert.match(callback, /callbackPreExchangeErrorKey\(searchParams\)/);
  assert.match(callback, /AbortSignal\.timeout\(CALLBACK_TIMEOUT_MS\)/);
  assert.match(callback, /timeout: CALLBACK_TIMEOUT_MS/);
  assert.match(callback, /mapCallbackExchangeError\(err\)/);
  assert.match(callback, /common\.callback_retry/);
  assert.match(callback, /common\.callback_support_hint/);
  assert.match(callback, /setAttempt\(\(n\) => n \+ 1\)/);
  assert.match(callback, /common\.back_to_login/);
  // Raw backend/Discord payloads must never be rendered on this page.
  assert.ok(!callback.includes('getRequestError'), 'callback must not render backend error strings');
  assert.ok(!callback.includes('response?.data'), 'callback must not touch response body');
  assert.ok(!callback.includes('err.message'), 'callback must not render axios message');
});

test('401/403 wiring: reason stashed before token wipe + reload, opt-out preserved', () => {
  assert.match(config, /function forceLogout\(status\)/);
  const stash = config.indexOf('sessionStorage.setItem(AUTH_REASON_STORAGE_KEY');
  const wipe = config.indexOf("localStorage.removeItem('kumiho_token')", stash);
  const reload = config.indexOf("window.location.href = '/'", wipe);
  assert.ok(stash > -1 && wipe > stash && reload > wipe, 'stash reason -> wipe tokens -> reload, in order');
  assert.match(config, /forceLogout\(error\.response\.status\)/);
  assert.match(config, /forceLogout\(refreshError\.response\?\.status \|\| 401\)/);
  assert.match(config, /skipForbiddenLogout/);
});

test('login wiring: forced-logout reason consumed once; counters never fake 0/0', () => {
  assert.match(login, /authFailureReasonKey\(Number\(raw\)\)/);
  assert.match(login, /sessionStorage\.removeItem\(AUTH_REASON_STORAGE_KEY\)/);
  assert.match(login, /role="alert"/);
  assert.ok(!login.includes('total_guilds: 0') && !login.includes('total_users: 0'), 'no fabricated counters');
  assert.match(login, /useState\(null\)/);
  assert.ok(login.includes("stats?.total_guilds != null") && login.includes("stats?.total_users != null"));
});

test('overview wiring: skeleton vs error-with-retry vs empty are separate branches; zero-guild untouched', () => {
  assert.match(overview, /classifyOverview\(\{ activeGuildId, loading, loadError, stats \}\)/);
  assert.match(overview, /overviewStatus === 'error'/);
  assert.match(overview, /aria-busy="true"/);
  assert.match(overview, /onClick=\{retryLoad\}/);
  assert.match(overview, /common\.retry/);
  assert.ok(!overview.includes('opening_ledger_title'), 'conflated loading/error card gone');
  // Empty-guild experience still owned by MainLayout/NoGuildState.
  assert.match(mainLayout, /<NoGuildState \/>/);
  assert.match(mainLayout, /guildsLoading \|\| !hasGuild/);
});
