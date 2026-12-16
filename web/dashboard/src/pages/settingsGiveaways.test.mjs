import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import settingsTr from '../i18n/locales/tr/settings.js';
import settingsEn from '../i18n/locales/en/settings.js';
import settingsDe from '../i18n/locales/de/settings.js';
import settingsFr from '../i18n/locales/fr/settings.js';
import settingsEs from '../i18n/locales/es/settings.js';

const here = dirname(fileURLToPath(import.meta.url));
const settingsPageSource = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');

const GIVEAWAY_KEYS = [
  'settings.giveaways.title',
  'settings.giveaways.desc',
  'settings.giveaways.empty',
  'settings.giveaways.not_loaded',
  'settings.giveaways.load_failed',
  'settings.giveaways.hint',
  'settings.giveaways.channel',
  'settings.giveaways.ends_at',
  'settings.giveaways.winners',
  'settings.giveaways.history_title',
  'settings.giveaways.history_empty',
  'settings.giveaways.history_ended_at',
  'settings.giveaways.history_winners',
  'settings.giveaways.history_no_winners',
  'settings.giveaways.cancel_button',
  'settings.giveaways.cancel_confirm',
  'settings.giveaways.cancel_queued',
  'settings.giveaways.cancel_feature_disabled',
  'settings.giveaways.cancel_failed',
  'settings.giveaways.reroll_button',
  'settings.giveaways.reroll_confirm',
  'settings.giveaways.reroll_queued',
  'settings.giveaways.reroll_feature_disabled',
  'settings.giveaways.reroll_failed',
  'settings.giveaways.start_title',
  'settings.giveaways.start_pick_channel',
  'settings.giveaways.start_prize',
  'settings.giveaways.start_duration_minutes',
  'settings.giveaways.start_button',
  'settings.giveaways.start_success',
  'settings.giveaways.start_failed',
  'settings.giveaways.start_disabled',
  'settings.giveaways.start_invalid_channel',
  'settings.giveaways.start_invalid_prize',
  'settings.giveaways.start_invalid_winners',
  'settings.giveaways.start_invalid_duration',
  'settings.giveaways.start_created',
  'settings.giveaways.start_not_visible',
];

test('giveaway keys exist in all five locales', () => {
  const locales = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of GIVEAWAY_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage wires the giveaways section to the API', () => {
  assert.match(settingsPageSource, /settings\.giveaways\.title/);
  assert.match(settingsPageSource, /axios\.get\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\?include_history=true`\)/);
  assert.match(settingsPageSource, /setGiveaways\(Array\.isArray\(res\.data\.active\)/);
  assert.match(settingsPageSource, /setGiveawayHistory\(\(Array\.isArray\(res\.data\.history\) \? res\.data\.history : \[\]\)\.slice\(0, 20\)\)/);
  assert.match(settingsPageSource, /settings\.giveaways\.empty/);
  assert.match(settingsPageSource, /<details/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_title/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_empty/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_ended_at/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_winners/);
  assert.match(settingsPageSource, /settings\.giveaways\.history_no_winners/);
  assert.match(settingsPageSource, /giveawayHistory\.slice\(0, 20\)/);
});

test('SettingsPage wires the write-gated giveaway cancel action', () => {
  // Same read-only gating pattern as the neighbouring sections.
  assert.match(settingsPageSource, /const isReadOnlyGiveaways = guildPermission !== 'write' && guildPermission !== 'owner';/);
  assert.match(settingsPageSource, /\{!isReadOnlyGiveaways && \(/);
  // Inline confirm state (no modal), keyed by the giveaway message id.
  assert.match(settingsPageSource, /giveawayCancelConfirmId === String\(gw\.message_id\)/);
  assert.match(settingsPageSource, /settings\.giveaways\.cancel_confirm/);
  assert.match(settingsPageSource, /settings\.giveaways\.cancel_button/);
  assert.match(settingsPageSource, /setGiveawayCancelConfirmId\(""\)/);
  // POST to the bot-mediated cancel endpoint with the message id.
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\/cancel`, \{ message_id: messageId \}\)/);
  assert.match(settingsPageSource, /handleGiveawayCancel/);
  // Success: localized queued message + refetch of the list.
  assert.match(settingsPageSource, /settings\.giveaways\.cancel_queued/);
  assert.match(settingsPageSource, /fetchGiveawaysList\(\);/);
  // 503 / feature_disabled gate: localized feature-disabled message.
  assert.match(settingsPageSource, /err\?\.response\?\.status === 503/);
  assert.match(settingsPageSource, /'feature_disabled'/);
  assert.match(settingsPageSource, /settings\.giveaways\.cancel_feature_disabled/);
  // Other errors fall back to the localized cancel-failed message.
  assert.match(settingsPageSource, /getRequestError\(err, t\('settings\.giveaways\.cancel_failed'\)\)/);
  // The only writes against the giveaways endpoint are the bot-mediated
  // cancel/start POSTs (gated write/owner in UI, verify_write_access + env
  // gates on the API); end stays Discord-only here.
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\/start`/);
  assert.match(settingsPageSource, /duration_minutes: Number\(giveawayStartDurationMinutes\)/);
  assert.match(settingsPageSource, /!isReadOnlyGiveawayStart/);
  assert.match(settingsPageSource, /feature_disabled: 'settings\.giveaways\.start_disabled'/);
  assert.match(settingsPageSource, /settings\.giveaways\.start_via_discord_hint|settings\.giveaways\.start_disabled/);
});

test('SettingsPage wires the write-gated giveaway reroll action in history rows', () => {
  // Same read-only gating as cancel; reroll lives on HISTORY rows.
  assert.match(settingsPageSource, /giveawayHistory\.slice\(0, 20\)\.map/);
  assert.match(settingsPageSource, /giveawayRerollConfirmId === String\(gw\.message_id\)/);
  assert.match(settingsPageSource, /settings\.giveaways\.reroll_confirm/);
  assert.match(settingsPageSource, /settings\.giveaways\.reroll_button/);
  assert.match(settingsPageSource, /setGiveawayRerollConfirmId\(""\)/);
  // POST to the bot-mediated reroll endpoint with the message id.
  assert.match(settingsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/settings\/giveaways\/\$\{activeGuildId\}\/reroll`, \{ message_id: messageId \}\)/);
  assert.match(settingsPageSource, /handleGiveawayReroll/);
  // Success: localized queued message.
  assert.match(settingsPageSource, /settings\.giveaways\.reroll_queued/);
  // 503 / feature_disabled gate: localized feature-disabled message.
  assert.match(settingsPageSource, /settings\.giveaways\.reroll_feature_disabled/);
  assert.match(settingsPageSource, /getRequestError\(err, t\('settings\.giveaways\.reroll_failed'\)\)/);
});

test('SettingsPage queues giveaway start with text-only picker, gate probe and post-submit polling', () => {
  // Picker offers the typed text_capable_channels list, not every cached channel.
  assert.match(settingsPageSource, /setQueueTextChannels\(Array\.isArray\(res\.data\.text_capable_channels\)/);
  assert.match(settingsPageSource, /const queueTextChannelOptions = queueTextChannels \?\? availableChannels\.filter\(/);
  assert.match(settingsPageSource, /settings-giveaway-start-channel[\s\S]*?\{queueTextChannelOptions\.map\(ch => \(/);
  // Gate state comes from the giveaways GET payload and pre-disables the form.
  assert.match(settingsPageSource, /res\.data\.web_start_enabled/);
  assert.match(settingsPageSource, /const giveawayStartGateOff = giveawayWebStartEnabled === false;/);
  assert.match(settingsPageSource, /disabled=\{giveawayStartGateOff \|\| giveawayStartPending\}/);
  assert.match(settingsPageSource, /disabled=\{giveawayStartSaving \|\| giveawayStartPending \|\| giveawayStartGateOff\}/);
  assert.match(settingsPageSource, /\{giveawayStartGateOff && \(/);
  // After the queue POST: poll the active list (~15s), show created/not-visible, dedupe resubmit.
  assert.match(settingsPageSource, /settings\.giveaways\.start_created', \{ prize \}/);
  assert.match(settingsPageSource, /settings\.giveaways\.start_not_visible/);
  assert.match(settingsPageSource, /for \(let attempt = 0; attempt < 6 && !created; attempt\+\+\)/);
  assert.match(settingsPageSource, /setGiveawayStartPending\(true\)/);
  // Any-503 tolerance: only detail=feature_disabled maps to the disabled copy.
  assert.match(settingsPageSource, /if \(detail === 'feature_disabled'\) setGiveawayWebStartEnabled\(false\);/);
  assert.doesNotMatch(settingsPageSource, /err\?\.response\?\.status === 503 \? 'settings\.giveaways\.start_disabled'/);
  // Corrected global-flag wording (no per-server blame) in every locale.
  for (const [loc, bundle] of Object.entries({ tr: settingsTr, en: settingsEn, de: settingsDe, es: settingsEs, fr: settingsFr })) {
    assert.match(bundle['settings.giveaways.start_disabled'], /FLOW_GIVEAWAY_WEB_START_ENABLED/, loc);
    assert.match(bundle['settings.giveaways.start_disabled'], /\/giveaway start/, loc);
    assert.doesNotMatch(bundle['settings.giveaways.start_disabled'], /bu sunucuda|on this server|auf diesem Server|en este servidor|sur ce serveur/, loc);
  }
});
