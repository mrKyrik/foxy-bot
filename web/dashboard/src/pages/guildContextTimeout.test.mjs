import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, '..');
const read = (rel) => readFileSync(join(src, rel), 'utf8');
const guildContext = read('GuildContext.jsx');
const config = read('config.js');

// Live-bug regression: /logs/settings pinned on "Checking your permission..."
// because the permission fetch (GET /stats/{guild}) and the other
// GuildContext fetches carried no per-call timeout — a hung backend/DB left
// guildPermissionLoading true forever (SettingsPage saveReason renders
// permission_checking while it is set). Every GuildContext fetch must carry
// an explicit bounded timeout, and the settle path must survive rejection:
// fail-safe 'read' + error banner, loading cleared in finally, cancelled
// (guild-switch) results still ignored.

test('GuildContext fetches: explicit bounded timeout on guilds/stats/channels/roles', () => {
  assert.match(guildContext, /const GUILD_FETCH_TIMEOUT_MS = (\d+);/);
  const ms = Number(guildContext.match(/const GUILD_FETCH_TIMEOUT_MS = (\d+);/)[1]);
  assert.ok(ms >= 8000 && ms <= 10000, `timeout ${ms}ms must be an 8-10s bound`);
  assert.match(guildContext, /axios\.get\(`\$\{API_BASE_URL\}\/guilds`, \{ timeout: GUILD_FETCH_TIMEOUT_MS \}\)/);
  assert.match(guildContext, /axios\.get\(`\$\{API_BASE_URL\}\/stats\/\$\{activeGuildId\}`, \{ timeout: GUILD_FETCH_TIMEOUT_MS \}\)/);
  assert.match(guildContext, /axios\.get\(`\$\{API_BASE_URL\}\/channels\/\$\{activeGuildId\}`, \{ timeout: GUILD_FETCH_TIMEOUT_MS \}\)/);
  assert.match(guildContext, /axios\.get\(`\$\{API_BASE_URL\}\/roles\/\$\{activeGuildId\}`, \{ timeout: GUILD_FETCH_TIMEOUT_MS \}\)/);
});

test('permission fetch settles on rejection: fail-safe read, error banner, finally clears loading', () => {
  // Rejection (incl. axios timeout) lands in catch: read tier + banner source.
  assert.match(guildContext, /setGuildPermission\('read'\);\s*\n\s*showLoadError\('permission', getRequestError\(err, t\('common\.permission_load_error'\)\)\)/);
  // Loading always settles when the fetch settles, unless superseded.
  assert.match(guildContext, /\.finally\(\(\) => \{\s*\n\s*if \(!cancelled\) setGuildPermissionLoading\(false\);\s*\n\s*\}\);/);
  // Fail-safe read is also set before the fetch starts (previous guild's
  // write access must not apply while loading).
  assert.match(guildContext, /setGuildPermission\('read'\);\s*\n\s*setGuildPermissionLoading\(true\);/);
});

test('cancelled-flag semantics on guild switch preserved', () => {
  assert.match(guildContext, /let cancelled = false;\s*\n\s*axios\.get\(`\$\{API_BASE_URL\}\/stats\/\$\{activeGuildId\}`/);
  assert.match(guildContext, /\.then\(res => \{\s*\n\s*if \(cancelled\) return;/);
  assert.match(guildContext, /\.catch\(err => \{\s*\n\s*if \(cancelled\) return;/);
  assert.match(guildContext, /return \(\) => \{ cancelled = true; \};/);
});

test('success path unchanged: permission from stats response, no shape change', () => {
  assert.match(guildContext, /setGuildPermission\(res\.data\.guild_permission \|\| 'read'\);/);
  assert.match(guildContext, /clearLoadError\('permission'\);/);
});

test('guilds full-refresh path bounded too (config refreshAccessTokenAndGuilds)', () => {
  assert.match(config, /axios\.post\(`\$\{API_BASE_URL\}\/auth\/refresh`, \{\}, \{\s*\n\s*headers: \{ 'X-Kumiho-Refresh': '1' \},\s*\n\s*withCredentials: true,\s*\n\s*timeout: 10000,\s*\n\s*\}\);/);
  assert.match(config, /axios\.get\(`\$\{API_BASE_URL\}\/guilds`, \{ timeout: 10000 \}\)/);
  // Global singleton default remains as the safety net for other callers.
  assert.match(config, /axios\.defaults\.timeout = 10000;/);
});
