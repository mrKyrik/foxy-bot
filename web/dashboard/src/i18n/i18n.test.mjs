import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  SUPPORTED_LOCALES, LANGUAGE_NAMES, normalizeLocale, detectLocale,
  getLocale, setLocale, resetLocale, t,
} from './i18n.js';
import commonTr from './locales/tr/common.js';
import commonEn from './locales/en/common.js';
import commonDe from './locales/de/common.js';
import commonFr from './locales/fr/common.js';
import settingsTr from './locales/tr/settings.js';
import settingsEn from './locales/en/settings.js';
import settingsDe from './locales/de/settings.js';
import settingsFr from './locales/fr/settings.js';
import flowsTr from './locales/tr/flows.js';
import flowsEn from './locales/en/flows.js';
import flowsDe from './locales/de/flows.js';
import flowsFr from './locales/fr/flows.js';
import flowsEs from './locales/es/flows.js';
import logsTr from './locales/tr/logs.js';
import logsEn from './locales/en/logs.js';
import logsDe from './locales/de/logs.js';
import logsFr from './locales/fr/logs.js';
import logsEs from './locales/es/logs.js';

test('normalizeLocale: bolge kodu ve buyuk harf indirgenir', () => {
  assert.equal(normalizeLocale('tr-TR'), 'tr');
  assert.equal(normalizeLocale('EN_us'), 'en');
  assert.equal(normalizeLocale(' de '), 'de');
  assert.equal(normalizeLocale('fr-FR'), 'fr');
  assert.equal(normalizeLocale('es'), 'es');
  assert.equal(normalizeLocale('es-ES'), 'es');
});

test('normalizeLocale: desteklenmeyen/bos -> null (zincirde sonraki halka)', () => {
  assert.equal(normalizeLocale(''), null);
  assert.equal(normalizeLocale(null), null);
  assert.equal(normalizeLocale(undefined), null);
});

test('detectLocale zinciri: stored > navigator > en', () => {
  assert.equal(detectLocale({ stored: 'de', navigatorLanguage: 'tr-TR' }), 'de');
  assert.equal(detectLocale({ stored: 'xx', navigatorLanguage: 'tr-TR' }), 'tr');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'fr-FR' }), 'fr');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'es-ES' }), 'es');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'xx-YY' }), 'en');
  assert.equal(detectLocale({}), 'en');
});

test('setLocale gecerli kodu kabul, gecersizi reddeder; t() aktif dil + en fallback', () => {
  assert.equal(setLocale('tr'), true);
  assert.equal(getLocale(), 'tr');
  assert.equal(t('settings.language.title'), 'Sunucu Dili');
  assert.equal(setLocale('xx'), false);
  assert.equal(getLocale(), 'tr');
  assert.equal(setLocale('en'), true);
  assert.equal(t('settings.language.title'), 'Server Language');
});

test('t(): eksik anahtarda anahtarin kendisi; {param} interpolasyonu', () => {
  setLocale('de');
  assert.equal(t('settings.language.unsupported_current', { code: 'es' }).includes('es'), true);
  assert.equal(t('yok.boyle.anahtar'), 'yok.boyle.anahtar');
  setLocale('en');
});

test('tum desteklenen dillerde settings anahtarlari eksiksiz + endonym adlar', () => {
  const keys = [
    'settings.language.title', 'settings.language.desc', 'settings.language.panel_note',
    'settings.language.current_default_hint', 'settings.language.unsupported_current',
    'settings.language.save', 'settings.language.save_hint', 'settings.language.saved',
    'settings.language.save_failed', 'settings.language.invalid',
    'settings.language.read_only', 'settings.language.not_loaded',
    'common.loading', 'common.save', 'common.saved',
    'common.cancel', 'common.saving', 'common.clear', 'common.selected_channel_id',
    'common.toggle_switch', 'common.no_channel_selected', 'common.channel_list_empty',
    'common.not_found_or_loading',
    'settings.page.title', 'settings.page.subtitle', 'settings.page.settings_loading',
    'settings.page.log_switches', 'settings.page.switches_desc',
    'settings.category.mesaj', 'settings.category.oda',
    'settings.toggle.msg_delete_on.label', 'settings.toggle.msg_delete_on.desc',
    'settings.toggle.oda_update_on.label', 'settings.toggle.oda_update_on.desc',
    'settings.private_room.auto_setup_note', 'settings.private_room.active',
    'settings.ticket.setup_title', 'settings.ticket.save_settings',
    'settings.application.desc', 'settings.application.go_form_management',
  ];
  for (const loc of SUPPORTED_LOCALES) {
    setLocale(loc);
    for (const k of keys) assert.notEqual(t(k), k, `${loc}: ${k}`);
    assert.ok(LANGUAGE_NAMES[loc], `${loc} endonym`);
  }
  resetLocale();
});

test('locale parity: identical key sets across tr/en/de/fr (common + settings)', () => {
  const commons = { tr: commonTr, en: commonEn, de: commonDe, fr: commonFr };
  const settings = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr };
  const flows = { tr: flowsTr, en: flowsEn, de: flowsDe, fr: flowsFr };
  const sorted = (o) => Object.keys(o).sort();
  assert.deepEqual(sorted(commons.en), sorted(commons.tr));
  assert.deepEqual(sorted(commons.de), sorted(commons.tr));
  assert.deepEqual(sorted(commons.fr), sorted(commons.tr));
  assert.deepEqual(sorted(settings.en), sorted(settings.tr));
  assert.deepEqual(sorted(settings.de), sorted(settings.tr));
  assert.deepEqual(sorted(settings.fr), sorted(settings.tr));
  assert.deepEqual(sorted(flows.en), sorted(flows.tr));
  assert.deepEqual(sorted(flows.de), sorted(flows.tr));
  assert.deepEqual(sorted(flows.fr), sorted(flows.tr));
  for (const dict of [...Object.values(commons), ...Object.values(settings), ...Object.values(flows)]) {
    for (const [k, v] of Object.entries(dict)) {
      assert.equal(typeof v, 'string', `${k} must be a string`);
      assert.ok(v.trim().length > 0, `${k} must not be empty`);
    }
  }
});

test('flows.graph_editor parity: identical key sets across tr/en/de/fr/es', () => {
  const pick = (o) => Object.keys(o).filter((k) => k.startsWith('flows.graph_editor.')).sort();
  const dicts = [flowsTr, flowsEn, flowsDe, flowsFr, flowsEs];
  const baseKeys = pick(flowsTr);
  assert.ok(baseKeys.length > 0, 'graph_editor keys exist');
  for (const d of dicts) assert.deepEqual(pick(d), baseKeys);
});

test('flows.graph_editor Phase-3 keys exist in all five locales', () => {
  const phase3 = [
    'flows.graph_editor.event_message_created',
    'flows.graph_editor.condition_content_exact',
    'flows.graph_editor.condition_content_prefix',
    'flows.graph_editor.condition_content_contains',
    'flows.graph_editor.condition_content_word',
    'flows.graph_editor.action_invoke_command',
    'flows.graph_editor.param_literal',
    'flows.graph_editor.param_literal_hint',
    'flows.graph_editor.param_flow_command_key',
    'flows.graph_editor.param_flow_args',
    'flows.graph_editor.param_target_member_ref',
    'flows.graph_editor.param_target_channel_ref',
    'flows.graph_editor.invoke_key_rep_count',
    'flows.graph_editor.invoke_key_disabled_reason',
    'flows.graph_editor.invoke_disabled_backend',
    'flows.graph_editor.invoke_arg_target_member_ref_actor',
    'flows.graph_editor.invoke_arg_target_channel_ref_event',
    'flows.graph_editor.content_condition_requires_message_created',
  ];
  for (const dict of [flowsTr, flowsEn, flowsDe, flowsFr, flowsEs]) {
    for (const k of phase3) {
      assert.equal(typeof dict[k], 'string', `${k} must exist`);
      assert.ok(dict[k].trim().length > 0, `${k} must not be empty`);
    }
  }
});

test('logs parity: identical key sets across tr/en/de/fr/es, non-empty strings', () => {
  const dicts = { tr: logsTr, en: logsEn, de: logsDe, fr: logsFr, es: logsEs };
  const sorted = (o) => Object.keys(o).sort();
  assert.ok(sorted(logsTr).length > 0, 'logs keys exist');
  for (const loc of ['en', 'de', 'fr', 'es']) {
    assert.deepEqual(sorted(dicts[loc]), sorted(logsTr), `${loc} logs keys must match tr`);
  }
  for (const [loc, dict] of Object.entries(dicts)) {
    for (const [k, v] of Object.entries(dict)) {
      assert.equal(typeof v, 'string', `${loc}:${k} must be a string`);
      assert.ok(v.trim().length > 0, `${loc}:${k} must not be empty`);
    }
  }
});

test('logs placeholders: identical {param} sets across all five locales', () => {
  const placeholders = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
  const dicts = [logsEn, logsDe, logsFr, logsEs];
  for (const [k, trVal] of Object.entries(logsTr)) {
    for (const d of dicts) assert.deepEqual(placeholders(d[k]), placeholders(trVal), `${k} placeholders`);
  }
});

test('logs t(): chrome + empty-state keys resolve in every locale; interpolation works', () => {
  for (const loc of SUPPORTED_LOCALES) {
    setLocale(loc);
    assert.notEqual(t('logs.chrome.title'), 'logs.chrome.title', `${loc} chrome title`);
    assert.notEqual(t('logs.common.empty_dual_cause'), 'logs.common.empty_dual_cause', `${loc} empty dual-cause`);
    assert.notEqual(t('logs.common.empty_settings_link'), 'logs.common.empty_settings_link', `${loc} empty settings link`);
    assert.ok(t('logs.message.deleted_by', { username: 'mod1' }).includes('mod1'), `${loc} deleted_by interpolation`);
    assert.ok(t('logs.common.event_count', { count: 3 }).includes('3'), `${loc} event_count interpolation`);
    assert.ok(t('logs.oda.rooms_of', { name: 'ahmet' }).includes('ahmet'), `${loc} rooms_of interpolation`);
  }
  resetLocale();
});
