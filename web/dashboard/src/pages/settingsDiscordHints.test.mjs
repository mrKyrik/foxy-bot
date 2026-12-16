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
// Repo-root bot command registry for the log toggles.
const botSettingsSource = readFileSync(
  join(here, '../../../../Commands/administration/settings.py'),
  'utf8',
);

const LOCALES = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };

// SETTINGS_MAP entries as written in SettingsPage.jsx.
function parseSettingsMap() {
  const entries = new Map();
  const re = /\{ id: '(\w+)', labelKey: '[^']+', descKey: '[^']+'(?:, discordHint: '([^']+)')?(, webOnly: true)? \}/g;
  for (const m of settingsPageSource.matchAll(re)) {
    entries.set(m[1], { discordHint: m[2] || null, webOnly: Boolean(m[3]) });
  }
  return entries;
}

// column -> "f.log <group> <sub> on/off" from the bot command tree:
// @log.group var names, then @<var>.command(name=...) bodies that call
// _toggle_log(ctx, "<column>", ...).
function parseBotLogCommands() {
  const groups = new Map();
  const groupRe = /@log\.group\(name="(\w+)"[^)]*\)\s+async def (\w+)/g;
  for (const m of botSettingsSource.matchAll(groupRe)) groups.set(m[2], m[1]);
  const byColumn = new Map();
  const subRe = /@(\w+)\.command\(name="(\w+)"\)[\s\S]{0,300}?_toggle_log\(ctx, "(\w+_on)"/g;
  for (const m of botSettingsSource.matchAll(subRe)) {
    const group = groups.get(m[1]);
    assert.ok(group, `unknown log group var ${m[1]}`);
    byColumn.set(m[3], `f.log ${group} ${m[2]} on/off`);
  }
  return byColumn;
}

test('every SETTINGS_MAP toggle has a Discord hint or an explicit web-only marker', () => {
  const entries = parseSettingsMap();
  assert.equal(entries.size, 30, 'SETTINGS_MAP toggle count');
  const webOnly = [];
  let hinted = 0;
  for (const [id, entry] of entries) {
    assert.ok(
      (entry.discordHint && !entry.webOnly) || (!entry.discordHint && entry.webOnly),
      `${id}: exactly one of discordHint / webOnly`,
    );
    if (entry.discordHint) hinted += 1;
    else webOnly.push(id);
  }
  assert.equal(hinted, 26);
  assert.deepEqual(webOnly.sort(), ['oda_create_on', 'oda_delete_on', 'oda_update_on', 'ses_camera_on']);
});

test('every hinted command exists in the bot registry and toggles the same column', () => {
  // The bot write path is dual-write: _toggle_log updates both tables.
  assert.match(botSettingsSource, /UPDATE log_settings SET \{column_name\}=\?/);
  assert.match(botSettingsSource, /UPDATE db_log_settings SET \{column_name\}=\?/);
  const byColumn = parseBotLogCommands();
  assert.equal(byColumn.size, 26, 'bot f.log toggle subcommands');
  for (const [id, entry] of parseSettingsMap()) {
    if (entry.discordHint) {
      assert.equal(entry.discordHint, byColumn.get(id), `${id} hint matches bot command for its column`);
    } else {
      assert.ok(!byColumn.has(id), `${id} is web-only and must not exist in the bot registry`);
    }
  }
});

test('toggle hint keys exist in all five locales', () => {
  for (const [loc, bundle] of Object.entries(LOCALES)) {
    for (const key of ['settings.toggle.discord_hint_prefix', 'settings.toggle.web_only']) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('SettingsPage renders the hint under every toggle (both switch lists)', () => {
  assert.equal(settingsPageSource.match(/<ToggleHint item=/g)?.length, 2);
  assert.match(settingsPageSource, /settings\.toggle\.discord_hint_prefix/);
  assert.match(settingsPageSource, /settings\.toggle\.web_only/);
});

test('section-level Discord hints are present in all five locales', () => {
  // welcome / join verification / auto-role / automod keep their existing
  // f.setup notes; level rewards name the reward commands; language gained
  // its missing f.setup note with this change.
  const expectations = {
    'settings.welcome.discord_note': 'f.setup',
    'settings.join_verify.hint': 'f.setup',
    'settings.auto_role.hint': 'f.setup',
    'settings.automod.desc': 'f.setup',
    'settings.levelrewards.desc': 'reward_add',
    'settings.language.discord_hint': 'f.setup',
  };
  for (const [loc, bundle] of Object.entries(LOCALES)) {
    for (const [key, needle] of Object.entries(expectations)) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].includes(needle), `${loc}: ${key} mentions ${needle}`);
    }
  }
  assert.match(settingsPageSource, /settings\.language\.discord_hint/);
});
