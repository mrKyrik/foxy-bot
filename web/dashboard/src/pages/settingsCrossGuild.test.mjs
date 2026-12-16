import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const settingsPageSource = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');
const guildContextSource = readFileSync(join(here, '..', 'GuildContext.jsx'), 'utf8');

// SettingsPage body only (the MultiSelectDropdown helper above it has its
// own guild-independent useState and must not enter the reset pin).
const body = settingsPageSource.slice(settingsPageSource.indexOf('const SettingsPage'));

// Load effect reset prologue: from its first setter to the no-guild bail.
const prologueStart = body.indexOf('setLoading(true);');
const prologueEnd = body.indexOf('if (!activeGuildId)', prologueStart);
assert.ok(prologueStart > 0 && prologueEnd > prologueStart, 'load-effect prologue located');
const prologue = body.slice(prologueStart, prologueEnd);

const SAVE_HANDLERS = [
  'handleGiveawayCancel', 'handleGiveawayReroll', 'handlePollEnd',
  'handleSetupPrivateVoice', 'handleManualSetupPrivateVoice',
  'handleDeletePrivateVoice', 'handleTicketSave', 'handleLanguageSave',
  'handleWelcomeSave', 'handleWelcomeCardSave', 'handleWelcomeCardUpload',
  'handleWelcomeCardDelete', 'handleWelcomeCardToken', 'handleJoinVerifySave', 'handleAutoRoleSave',
  'handleGiveawayStart', 'handleRoleMenuPublish', 'handleRoleMenuEdit', 'handleAutoModSave',
  'handleLevelRewardsSave', 'handleLevelSettingsSave',
  'toggleSetting', 'handleChannelChange',
];

test('guild epoch token: bumped on switch, captured by loads and every save handler', () => {
  assert.match(settingsPageSource, /const guildEpochRef = useRef\(0\);/);
  assert.match(settingsPageSource, /useEffect\(\(\) => \{\s+guildEpochRef\.current \+= 1;\s+\}, \[activeGuildId\]\);/);
  assert.match(settingsPageSource, /const currentGuildRequest = \(\) => \{/);
  // The bump effect is declared before the load effect so its increment
  // lands before the load effect captures its token on a guild switch.
  assert.ok(body.indexOf('guildEpochRef.current += 1') < body.indexOf('const fetchSettings'),
    'epoch bump precedes load effect');
  // One capture in the load effect, one in fetchGiveawaysList, one per save handler.
  const captures = settingsPageSource.match(/const stillCurrentGuild = currentGuildRequest\(\);/g) || [];
  assert.equal(captures.length, 1 + 1 + SAVE_HANDLERS.length);
  for (const handler of SAVE_HANDLERS) {
    const start = body.indexOf(`const ${handler} = async`);
    assert.ok(start > 0, `${handler} exists`);
    const slice = body.slice(start, start + 4000);
    assert.match(slice, /const stillCurrentGuild = currentGuildRequest\(\);/,
      `${handler} captures the epoch token before awaiting`);
    assert.match(slice, /if \(!stillCurrentGuild\(\)\) return;/,
      `${handler} drops stale post-await setters`);
  }
});

test('load effect drops every stale-guild response before touching state', () => {
  const effectStart = body.indexOf('const stillCurrentGuild = currentGuildRequest();');
  const effectEnd = body.indexOf('}, [activeGuildId, t]);', effectStart);
  assert.ok(effectStart > 0 && effectEnd > effectStart, 'load effect located');
  const effect = body.slice(effectStart, effectEnd);
  const guards = effect.match(/if \(!stillCurrentGuild\(\)\) return;/g) || [];
  // 13 fetch chains x (then + catch) + the final Promise.all catch.
  assert.ok(guards.length >= 27, `expected >=27 load guards, got ${guards.length}`);
  assert.match(effect, /\.finally\(\(\) => \{ if \(stillCurrentGuild\(\)\) setLoading\(false\); \}\);/);
});

test('stale rollbacks and finally-blocks cannot touch the new guild', () => {
  const toggleStart = body.indexOf('const toggleSetting = async');
  const toggle = body.slice(toggleStart, body.indexOf('const handleChannelChange', toggleStart));
  const guardAt = toggle.indexOf('if (!stillCurrentGuild()) return;');
  assert.ok(guardAt > 0 && guardAt < toggle.indexOf("setSettings(prev => ({ ...prev, [settingName]: current }))"),
    'toggle rollback is guild-guarded');
  const chanStart = body.indexOf('const handleChannelChange = async');
  const chan = body.slice(chanStart, chanStart + 1500);
  assert.match(chan, /if \(stillCurrentGuild\(\)\) setChannelLoading\(false\);/);
  const cancelStart = body.indexOf('const handleGiveawayCancel = async');
  const cancel = body.slice(cancelStart, body.indexOf('const handleGiveawayReroll', cancelStart));
  assert.ok(cancel.indexOf('if (!stillCurrentGuild()) return;') < cancel.indexOf('fetchGiveawaysList();'),
    'cancel refetch is only fired for the guild that queued it');
});

test('reset completeness pin: every SettingsPage useState setter appears in the guild-switch prologue', () => {
  const setters = [...body.matchAll(/const \[\w+,\s*(set\w+)\] = useState/g)].map((m) => m[1]);
  assert.ok(setters.length > 80, `expected >80 setters, got ${setters.length}`);
  // Intentionally NOT reset: the active settings category is plain UI
  // navigation state and persona-friendly to keep across a guild switch.
  const guildIndependent = new Set(['setActiveCategory']);
  const missing = setters.filter((s) => !guildIndependent.has(s) && !prologue.includes(`${s}(`));
  assert.deepEqual(missing, []);
  assert.ok(!prologue.includes('setActiveCategory('),
    'setActiveCategory intentionally survives a guild switch');
});

test('prologue resets the previously leaked publish / private-voice / reroll state', () => {
  for (const setter of [
    'setRoleMenuPublishChannelId', 'setRoleMenuPublishMode', 'setRoleMenuPublishRoleIds',
    'setRoleMenuPublishSaving', 'setRoleMenuPublishSuccess', 'setRoleMenuPublishError',
    'setSelectedCat', 'setSelectedVoice',
    'setGiveawayRerollConfirmId', 'setGiveawayRerollBusyId',
    'setGiveawayRerollSuccess', 'setGiveawayRerollError', 'setGiveawayStartSaving',
    'setPrivateVoice', 'setPvLoading',
  ]) {
    assert.ok(prologue.includes(`${setter}(`), `prologue resets ${setter}`);
  }
});

test('private-voice selects are restored unconditionally (empty when the guild has none)', () => {
  assert.match(settingsPageSource, /setSelectedCat\(res\.data\.private_voice\?\.category_id \|\| ""\);/);
  assert.match(settingsPageSource, /setSelectedVoice\(res\.data\.private_voice\?\.hub_id \|\| ""\);/);
  assert.doesNotMatch(settingsPageSource, /if \(res\.data\.private_voice\) \{/);
});

test('role-menu publish and manual private-voice forms render only behind their loaded gates', () => {
  assert.match(settingsPageSource, /\{!isReadOnlyRoleMenuPublish && roleMenusLoaded && !loading && \(/);
  assert.match(settingsPageSource, /\{!loading && \(\s*<div style=\{\{ marginTop: '32px', paddingTop: '32px'/);
});

test('stale permission: read while loading, reset on switch, late responses dropped', () => {
  assert.match(settingsPageSource, /const \{ activeGuildId, guildPermission, guildPermissionLoading \} = useContext\(GuildContext\);/);
  assert.match(settingsPageSource, /const permissionLoading = guildPermissionLoading \|\| \(!!activeGuildId && resolvedPermGuildId !== activeGuildId\);/);
  assert.match(settingsPageSource, /const canWrite = !permissionLoading && \(guildPermission === 'write' \|\| guildPermission === 'owner'\);/);
  const readOnlyLines = settingsPageSource.match(/const isReadOnly\w+ = !canWrite;/g) || [];
  assert.equal(readOnlyLines.length, 13);
  assert.doesNotMatch(settingsPageSource, /const isReadOnly\w+ = guildPermissionLoading/);
  const permStart = guildContextSource.indexOf("axios.get(`${API_BASE_URL}/stats/${activeGuildId}`, { timeout: GUILD_FETCH_TIMEOUT_MS })");
  assert.ok(permStart > 0, 'permission fetch located');
  const permEffect = guildContextSource.slice(guildContextSource.lastIndexOf('useEffect(() => {', permStart), permStart);
  assert.ok(permEffect.includes("setGuildPermission('read');"),
    'permission resets to read at switch/effect start');
  assert.ok(permEffect.indexOf("setGuildPermission('read');") < permEffect.indexOf('setGuildPermissionLoading(true);'),
    'reset precedes the loading flag');
  assert.match(guildContextSource, /let cancelled = false;/);
  assert.match(guildContextSource, /if \(cancelled\) return;/);
  assert.match(guildContextSource, /return \(\) => \{ cancelled = true; \};/);
});

test('resolvedPermGuildId sync effect runs AFTER the load-effect reset prologue', () => {
  const resetIdx = settingsPageSource.indexOf('setResolvedPermGuildId(null);');
  const syncMatch = settingsPageSource.match(/useEffect\(\(\) => \{\s*if \(!guildPermissionLoading && activeGuildId\) setResolvedPermGuildId\(activeGuildId\);\s*\}, \[guildPermissionLoading, activeGuildId, t\]\);/);
  assert.ok(resetIdx > 0, 'prologue reset exists');
  assert.ok(syncMatch, 'sync effect exists with [guildPermissionLoading, activeGuildId, t]');
  assert.ok(syncMatch.index > resetIdx,
    'sync effect must be declared after load effect so prologue reset never leaves permissionLoading stuck true');
});
