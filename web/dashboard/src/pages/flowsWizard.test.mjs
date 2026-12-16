import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import {
  WIZARD_CARD_IDS, WIZARD_CHOICES, WIZARD_DEFAULTS,
  wizardDefaults, wizardParamDefault, wizardPreview, wizardRequest, wizardGateWarnings,
} from '../components/flowWizard.js';
import en from '../i18n/locales/en/flows.js';
import tr from '../i18n/locales/tr/flows.js';
import de from '../i18n/locales/de/flows.js';
import es from '../i18n/locales/es/flows.js';
import fr from '../i18n/locales/fr/flows.js';

const here = dirname(fileURLToPath(import.meta.url));
const flowsPageSource = readFileSync(join(here, 'FlowsPage.jsx'), 'utf8');
const LOCALES = { en, tr, de, es, fr };

const WIZARD_KEYS = [
  'flows.wizard_title', 'flows.wizard_hint',
  'flows.wizard_reaction_title', 'flows.wizard_reaction_desc',
  'flows.wizard_voice_title', 'flows.wizard_voice_desc',
  'flows.wizard_level_title', 'flows.wizard_level_desc',
  'flows.wizard_field_keyword', 'flows.wizard_field_emoji', 'flows.wizard_field_message',
  'flows.wizard_mode_message', 'flows.wizard_mode_role',
  'flows.wizard_preview_cta', 'flows.wizard_preview_title', 'flows.wizard_back',
  'flows.wizard_save_cta', 'flows.wizard_required_missing', 'flows.wizard_created',
  'flows.wizard_gate_action_unavailable', 'flows.wizard_default_name_voice_role',
  'flows.view_advanced_editor',
];

test('wizard keys exist in all five locales', () => {
  for (const [loc, dict] of Object.entries(LOCALES)) {
    for (const k of WIZARD_KEYS) {
      assert.ok(dict[k] && dict[k].length > 3, `${loc} missing ${k}`);
    }
  }
  assert.equal(tr['flows.wizard_title'], 'Hızlı kural oluştur');
  assert.match(tr['flows.view_advanced_editor'], /Gelişmiş/);
  assert.match(en['flows.view_advanced_editor'], /Advanced/);
});

test('three cards map to the intended presets/direct shape', () => {
  assert.deepEqual(WIZARD_CARD_IDS, ['reaction', 'voice', 'level']);
  assert.equal(WIZARD_CHOICES.reaction.preset, 'selam-reaction');
  assert.equal(WIZARD_CHOICES.reaction.eventType, 'message_created');
  assert.deepEqual(WIZARD_CHOICES.reaction.actionKinds, ['add_reaction']);
  assert.equal(WIZARD_CHOICES.voice_message.preset, 'welcome-voice');
  assert.equal(WIZARD_CHOICES.voice_role.preset, null);
  assert.equal(WIZARD_CHOICES.voice_role.eventType, 'voice_join');
  assert.equal(WIZARD_CHOICES.level.preset, 'level-swap');
  assert.equal(WIZARD_CHOICES.level.eventType, 'level_up');
});

test('wizardRequest: reaction posts selam-reaction preset_params', () => {
  const r = wizardRequest('reaction', { channel: ' 2002 ', content_contains: 'günaydın', emoji: '☀️' }, { locale: 'tr-TR' });
  assert.equal(r.ok, true);
  assert.deepEqual(r.body, {
    preset: 'selam-reaction',
    preset_params: { channel: '2002', content_contains: 'günaydın', emoji: '☀️', locale: 'tr' },
  });
});

test('wizardRequest: reaction requires a channel', () => {
  const r = wizardRequest('reaction', { channel: '', content_contains: 'selam', emoji: '👋' });
  assert.equal(r.ok, false);
  assert.deepEqual(r.missing, ['channel']);
});

test('wizardRequest: voice message posts welcome-voice, blanks omitted for server defaults', () => {
  const r = wizardRequest('voice_message', { channel: '', text: '  ' }, { locale: 'en' });
  assert.equal(r.ok, true);
  assert.deepEqual(r.body, { preset: 'welcome-voice', preset_params: { locale: 'en' } });
  const r2 = wizardRequest('voice_message', { channel: '3003', text: 'Hoş geldin {user}!' }, { locale: 'tr', ruleName: 'Karşılama' });
  assert.deepEqual(r2.body, {
    preset: 'welcome-voice',
    preset_params: { channel: '3003', text: 'Hoş geldin {user}!', locale: 'tr' },
    name: 'Karşılama',
  });
});

test('wizardRequest: voice role mode posts a direct grant_role rule (no preset)', () => {
  const r = wizardRequest('voice_role', { role: '4004' }, { ruleName: 'Ses rolü' });
  assert.equal(r.ok, true);
  assert.equal(r.preset, null);
  assert.deepEqual(r.body, {
    name: 'Ses rolü',
    event_type: 'voice_join',
    conditions: [],
    actions: [{ kind: 'grant_role', role_id: '4004' }],
    cooldown_seconds: 0,
  });
  assert.deepEqual(wizardRequest('voice_role', { role: '' }).missing, ['role']);
});

test('wizardRequest: level posts level-swap preset_params with numeric min_level', () => {
  const r = wizardRequest('level', { min_level: '15', revoke_role: '4003', grant_role: '4004' }, { locale: 'de' });
  assert.equal(r.ok, true);
  assert.deepEqual(r.body, {
    preset: 'level-swap',
    preset_params: { min_level: 15, revoke_role: '4003', grant_role: '4004', locale: 'de' },
  });
  assert.deepEqual(wizardRequest('level', { min_level: '0', revoke_role: '', grant_role: '' }).missing,
    ['revoke_role', 'grant_role', 'min_level']);
});

test('wizardDefaults prefill mirrors server defaults and localized preset defaults', () => {
  assert.deepEqual(wizardDefaults('reaction', null, 'tr'), {
    channel: '', content_contains: WIZARD_DEFAULTS.reactionLiteral, emoji: WIZARD_DEFAULTS.reactionEmoji,
  });
  assert.equal(wizardDefaults('level', null, 'en').min_level, '10');
  const welcomeRow = { params_schema: { text: { default: { tr: 'Hoş geldin {user}!', en: 'Welcome {user}!' } } } };
  assert.equal(wizardDefaults('voice_message', welcomeRow, 'tr-TR').text, 'Hoş geldin {user}!');
  assert.equal(wizardParamDefault(welcomeRow, 'text', 'fr'), 'Welcome {user}!');
  assert.equal(wizardParamDefault(null, 'text', 'en'), '');
});

test('wizardPreview mirrors the server expansion for each card', () => {
  assert.deepEqual(wizardPreview('reaction', { channel: '2002', content_contains: '', emoji: '' }), {
    event_type: 'message_created',
    conditions: [
      { kind: 'channel_is', channel_id: '2002' },
      { kind: 'content_contains', literal: 'selam' },
    ],
    actions: [{ kind: 'add_reaction', emoji: '👋' }],
  });
  assert.deepEqual(wizardPreview('voice_role', { role: '4004' }).actions,
    [{ kind: 'grant_role', role_id: '4004' }]);
  assert.deepEqual(wizardPreview('level', { min_level: 'abc', revoke_role: '1', grant_role: '2' }).conditions,
    [{ kind: 'level_at_least', level: 10 }]);
  assert.equal(wizardPreview('nope', {}), null);
});

test('wizardGateWarnings surface flow-off, env-gate and unavailable actions per choice', () => {
  const gate = { flowEnabled: false, guildSuspended: true };
  const presetRow = { env_gate: { switch: 'FLOW_SWITCH_CONTENT_TRIGGERS_ENABLED', enabled: false } };
  const catalog = { actions_unavailable: ['add_reaction'] };
  const kinds = wizardGateWarnings('reaction', { gate, presetRow, catalog }).map((w) => w.kind);
  assert.deepEqual(kinds, ['flow_off', 'suspended', 'env_gate', 'action_unavailable']);
  // a choice whose preset has no env gate and whose action is available warns on nothing extra
  assert.deepEqual(wizardGateWarnings('level', {
    gate: { flowEnabled: true, guildSuspended: false },
    presetRow: { env_gate: null },
    catalog: { actions_unavailable: ['add_reaction'] },
  }), []);
});

test('FlowsPage wiring: wizard panel, preview/save flow, existing create endpoint, advanced editor label', () => {
  // Panel + three cards render from the wizard module constants
  assert.match(flowsPageSource, /from '\.\.\/components\/flowWizard'/);
  assert.match(flowsPageSource, /wizardGateWarnings\(/);
  assert.match(flowsPageSource, /wizardRequest\(/);
  assert.match(flowsPageSource, /wizardPreview\(/);
  assert.match(flowsPageSource, /flows\.wizard_title/);
  assert.match(flowsPageSource, /flows\.wizard_preview_cta/);
  assert.match(flowsPageSource, /flows\.wizard_save_cta/);
  // Submission goes through the existing create endpoint only
  assert.match(flowsPageSource, /axios\.post\(`\$\{API_BASE_URL\}\/flows\/\$\{activeGuildId\}`, wizardReq\.body, FLOW_OPTS\)/);
  // Manual graph editor keeps a subtle advanced label
  assert.match(flowsPageSource, /flows\.view_advanced_editor/);
  // Cards are real selectable controls
  assert.match(flowsPageSource, /data-wizard-card=\{card\.id\}/);
  assert.match(flowsPageSource, /data-wizard-choice/);
});
