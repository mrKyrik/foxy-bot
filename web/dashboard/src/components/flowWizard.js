// Guided quick-create wizard: pure mapping layer between the three
// plain-language FlowsPage cards and the EXISTING creation paths.
//
//   reaction card -> preset "selam-reaction"   (server expand_preset)
//   voice card    -> preset "welcome-voice"    (message mode)
//                 -> direct rule POST          (grant-role mode: no
//                    preset expands voice_join + grant_role, so the
//                    plain {event_type, conditions, actions} shape the
//                    form editor already posts is used instead)
//   level card    -> preset "level-swap"       (server expand_preset)
//
// Preset bodies are exactly what the preset quick-create modal posts
// ({preset, preset_params[, name]} to POST /flows/{guild}); defaults
// mirror core.flows so the preview shows what the server will build
// when a field is left blank. Nothing here talks to the network.

export const WIZARD_CARD_IDS = ['reaction', 'voice', 'level'];

export const WIZARD_CHOICES = {
  // card a: message_created + channel_is + content_contains -> add_reaction
  reaction: {
    id: 'reaction',
    card: 'reaction',
    preset: 'selam-reaction',
    eventType: 'message_created',
    actionKinds: ['add_reaction'],
  },
  // card b, message mode: voice_join -> send_message (welcome-voice)
  voice_message: {
    id: 'voice_message',
    card: 'voice',
    preset: 'welcome-voice',
    eventType: 'voice_join',
    actionKinds: ['send_message'],
  },
  // card b, role mode: voice_join -> grant_role (no preset; direct POST)
  voice_role: {
    id: 'voice_role',
    card: 'voice',
    preset: null,
    eventType: 'voice_join',
    actionKinds: ['grant_role'],
  },
  // card c: level_up + level_at_least -> revoke old role, grant new role
  level: {
    id: 'level',
    card: 'level',
    preset: 'level-swap',
    eventType: 'level_up',
    actionKinds: ['revoke_role', 'grant_role'],
  },
};

// Server-side defaults (core.flows) mirrored for prefill/preview.
export const WIZARD_DEFAULTS = {
  reactionLiteral: 'selam',
  reactionEmoji: '👋',
  levelMinLevel: 10,
};

// Optional-param default from a live preset row's params_schema
// (localized text defaults arrive as a per-locale dict; pick the
// panel locale, fall back to English) — same rule the preset modal
// applies, so blanks prefill with what expansion would use.
export const wizardParamDefault = (presetRow, param, locale) => {
  const raw = presetRow?.params_schema?.[param]?.default;
  if (raw === null || raw === undefined || raw === '') return '';
  if (typeof raw === 'object') {
    const loc = String(locale || '').slice(0, 2).toLowerCase();
    const v = raw[loc] ?? raw.en ?? '';
    return v ? String(v) : '';
  }
  return String(raw);
};

// Sensible prefilled values for a choice. Snowflakes (channel/roles)
// start empty — there is no safe universal pick for a role; the page
// prefills the first suitable channel once its lists load.
export const wizardDefaults = (choiceId, presetRow, locale) => {
  switch (choiceId) {
    case 'reaction':
      return {
        channel: '',
        content_contains: wizardParamDefault(presetRow, 'content_contains', locale) || WIZARD_DEFAULTS.reactionLiteral,
        emoji: wizardParamDefault(presetRow, 'emoji', locale) || WIZARD_DEFAULTS.reactionEmoji,
      };
    case 'voice_message':
      return { channel: '', text: wizardParamDefault(presetRow, 'text', locale) };
    case 'voice_role':
      return { role: '' };
    case 'level':
      return {
        min_level: wizardParamDefault(presetRow, 'min_level', locale) || String(WIZARD_DEFAULTS.levelMinLevel),
        revoke_role: '',
        grant_role: '',
      };
    default:
      return {};
  }
};

const clean = (v) => String(v ?? '').trim();

// Normalized {event_type, conditions, actions} the submission will
// create — mirrors core.flows.expand_preset (preset choices) so the
// preview step can render it with the page's existing summarizers.
export const wizardPreview = (choiceId, values = {}) => {
  const choice = WIZARD_CHOICES[choiceId];
  if (!choice) return null;
  if (choiceId === 'reaction') {
    return {
      event_type: 'message_created',
      conditions: [
        ...(clean(values.channel) ? [{ kind: 'channel_is', channel_id: clean(values.channel) }] : []),
        { kind: 'content_contains', literal: clean(values.content_contains) || WIZARD_DEFAULTS.reactionLiteral },
      ],
      actions: [{ kind: 'add_reaction', emoji: clean(values.emoji) || WIZARD_DEFAULTS.reactionEmoji }],
    };
  }
  if (choiceId === 'voice_message') {
    return {
      event_type: 'voice_join',
      conditions: [],
      actions: [{
        kind: 'send_message',
        template: clean(values.text),
        ...(clean(values.channel) ? { channel_id: clean(values.channel) } : {}),
      }],
    };
  }
  if (choiceId === 'voice_role') {
    return {
      event_type: 'voice_join',
      conditions: [],
      actions: [{ kind: 'grant_role', role_id: clean(values.role) }],
    };
  }
  const level = parseInt(values.min_level, 10);
  return {
    event_type: 'level_up',
    conditions: [{ kind: 'level_at_least', level: Number.isFinite(level) && level >= 1 ? level : WIZARD_DEFAULTS.levelMinLevel }],
    actions: [
      { kind: 'revoke_role', role_id: clean(values.revoke_role) },
      { kind: 'grant_role', role_id: clean(values.grant_role) },
    ],
  };
};

// Build the EXISTING create-endpoint body for a choice.
// Returns { ok: true, preset, body } or { ok: false, missing: [param…] }.
export const wizardRequest = (choiceId, values = {}, { locale, ruleName } = {}) => {
  const choice = WIZARD_CHOICES[choiceId];
  if (!choice) return { ok: false, missing: ['choice'] };
  const loc = String(locale || '').slice(0, 2).toLowerCase();

  if (choiceId === 'reaction') {
    const missing = [];
    if (!clean(values.channel)) missing.push('channel');
    if (missing.length) return { ok: false, missing };
    const presetParams = { channel: clean(values.channel) };
    if (clean(values.content_contains)) presetParams.content_contains = clean(values.content_contains);
    if (clean(values.emoji)) presetParams.emoji = clean(values.emoji);
    if (loc) presetParams.locale = loc;
    return {
      ok: true,
      preset: choice.preset,
      body: { preset: choice.preset, preset_params: presetParams, ...(clean(ruleName) ? { name: clean(ruleName) } : {}) },
    };
  }

  if (choiceId === 'voice_message') {
    // welcome-voice has no required params; blank optionals are
    // omitted so the server applies its localized defaults.
    const presetParams = {};
    if (clean(values.channel)) presetParams.channel = clean(values.channel);
    if (clean(values.text)) presetParams.text = clean(values.text);
    if (loc) presetParams.locale = loc;
    return {
      ok: true,
      preset: choice.preset,
      body: { preset: choice.preset, preset_params: presetParams, ...(clean(ruleName) ? { name: clean(ruleName) } : {}) },
    };
  }

  if (choiceId === 'voice_role') {
    if (!clean(values.role)) return { ok: false, missing: ['role'] };
    return {
      ok: true,
      preset: null,
      body: {
        name: clean(ruleName) || 'voice-grant-role',
        event_type: 'voice_join',
        conditions: [],
        actions: [{ kind: 'grant_role', role_id: clean(values.role) }],
        cooldown_seconds: 0,
      },
    };
  }

  // level via preset
  const missing = [];
  if (!clean(values.revoke_role)) missing.push('revoke_role');
  if (!clean(values.grant_role)) missing.push('grant_role');
  const level = parseInt(values.min_level, 10);
  if (!clean(values.min_level) || !Number.isFinite(level) || level < 1) missing.push('min_level');
  if (missing.length) return { ok: false, missing };
  const presetParams = { min_level: level, revoke_role: clean(values.revoke_role), grant_role: clean(values.grant_role) };
  if (loc) presetParams.locale = loc;
  return {
    ok: true,
    preset: choice.preset,
    body: { preset: choice.preset, preset_params: presetParams, ...(clean(ruleName) ? { name: clean(ruleName) } : {}) },
  };
};

// Per-choice gate warnings the card/preview must surface BEFORE
// submit: global switch state (flowGateState), the preset's
// bot-owner env gate (preset row), and catalog-advertised
// unavailable action kinds. Display only — the server re-checks.
export const wizardGateWarnings = (choiceId, { gate, presetRow, catalog } = {}) => {
  const choice = WIZARD_CHOICES[choiceId];
  if (!choice) return [];
  const warnings = [];
  if (gate && !gate.flowEnabled) warnings.push({ kind: 'flow_off' });
  if (gate?.guildSuspended) warnings.push({ kind: 'suspended' });
  if (presetRow?.env_gate && presetRow.env_gate.enabled === false) {
    warnings.push({ kind: 'env_gate', switch: presetRow.env_gate.switch });
  }
  const unavailable = catalog?.actions_unavailable || [];
  for (const actionKind of choice.actionKinds) {
    if (unavailable.includes(actionKind)) warnings.push({ kind: 'action_unavailable', actionKind });
  }
  return warnings;
};
