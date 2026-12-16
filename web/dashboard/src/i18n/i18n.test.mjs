import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import {
  SUPPORTED_LOCALES, LANGUAGE_NAMES, DEFAULT_LOCALE, normalizeLocale, detectLocale,
  getLocale, setLocale, resetLocale, loadLocale, isLocaleLoaded, getLocaleSnapshot, t,
  getLocaleFromPath, getRouterBasename, stripLocalePrefix, withLocalePrefix, syncUrlLocalePrefix,
} from './i18n.js';
import commonTr from './locales/tr/common.js';
import commonEn from './locales/en/common.js';
import commonDe from './locales/de/common.js';
import commonFr from './locales/fr/common.js';
import commonEs from './locales/es/common.js';
import settingsTr from './locales/tr/settings.js';
import settingsEn from './locales/en/settings.js';
import settingsDe from './locales/de/settings.js';
import settingsFr from './locales/fr/settings.js';
import settingsEs from './locales/es/settings.js';
import flowsTr from './locales/tr/flows.js';
import flowsEn from './locales/en/flows.js';
import flowsDe from './locales/de/flows.js';
import flowsFr from './locales/fr/flows.js';
import flowsEs from './locales/es/flows.js';
import overviewTr from './locales/tr/overview.js';
import overviewEn from './locales/en/overview.js';
import overviewDe from './locales/de/overview.js';
import overviewFr from './locales/fr/overview.js';
import overviewEs from './locales/es/overview.js';
import logsTr from './locales/tr/logs.js';
import logsEn from './locales/en/logs.js';
import logsDe from './locales/de/logs.js';
import logsFr from './locales/fr/logs.js';
import logsEs from './locales/es/logs.js';
import pagesTr from './locales/tr/pages.js';
import pagesEn from './locales/en/pages.js';
import pagesDe from './locales/de/pages.js';
import pagesFr from './locales/fr/pages.js';
import pagesEs from './locales/es/pages.js';

// Async locale: secim senkron uygulanir, dict yuklenene kadar t() tr'ye duser.
async function useLocale(code) {
  setLocale(code);
  await loadLocale(code);
}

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

test('detectLocale zinciri: stored > navigator > tr (varsayilan)', () => {
  assert.equal(DEFAULT_LOCALE, 'tr');
  assert.equal(detectLocale({ stored: 'de', navigatorLanguage: 'tr-TR' }), 'de');
  assert.equal(detectLocale({ stored: 'xx', navigatorLanguage: 'tr-TR' }), 'tr');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'fr-FR' }), 'fr');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'es-ES' }), 'es');
  assert.equal(detectLocale({ stored: null, navigatorLanguage: 'xx-YY' }), 'tr');
  assert.equal(detectLocale({}), 'tr');
});

test('setLocale gecerli kodu kabul, gecersizi reddeder; t() yuklenme oncesi tr, sonrasi aktif dil', async () => {
  assert.equal(setLocale('tr'), true);
  assert.equal(getLocale(), 'tr');
  assert.equal(t('settings.language.title'), 'Sunucu Dili');
  assert.equal(setLocale('xx'), false);
  assert.equal(getLocale(), 'tr');
  // en henuz bu instance'ta yuklenmedi: secim aninda tr fallback, ham key yok.
  assert.equal(setLocale('en'), true);
  assert.equal(getLocale(), 'en');
  assert.equal(isLocaleLoaded('en'), false);
  assert.equal(t('settings.language.title'), 'Sunucu Dili');
  await loadLocale('en');
  assert.equal(isLocaleLoaded('en'), true);
  assert.equal(t('settings.language.title'), 'Server Language');
});

test('t(): eksik anahtarda anahtarin kendisi; {param} interpolasyonu', async () => {
  await useLocale('de');
  assert.equal(t('settings.language.unsupported_current', { code: 'es' }).includes('es'), true);
  assert.equal(t('yok.boyle.anahtar'), 'yok.boyle.anahtar');
  await useLocale('en');
});

test('tum desteklenen dillerde settings anahtarlari eksiksiz + endonym adlar', async () => {
  const keys = [
    'settings.language.title', 'settings.language.desc', 'settings.language.panel_note',
    'settings.language.current_default_hint', 'settings.language.unsupported_current',
    'settings.language.save', 'settings.language.save_hint', 'settings.language.saved',
    'settings.language.save_failed', 'settings.language.invalid',
    'settings.language.read_only', 'settings.language.not_loaded',
    'common.loading', 'common.save', 'common.saved',
    'common.cancel', 'common.saving', 'common.clear', 'common.selected_channel_id',
    'common.toggle_switch', 'common.no_channel_selected', 'common.channel_list_empty',
    'common.not_found_or_loading', 'common.back_to_main_panel',
    'nav.overview', 'nav.commands', 'nav.forms', 'nav.custom_commands',
    'nav.strings', 'nav.flows', 'nav.analytics', 'nav.rep',
    'nav.ticket_depth', 'nav.anti_nuke', 'nav.logs', 'nav.settings', 'nav.auth',
    'nav.group_main', 'nav.group_manage', 'nav.group_community', 'nav.group_system',
    'nav.group_main_hint', 'nav.group_manage_hint', 'nav.group_community_hint', 'nav.group_system_hint',
    'nav.desc_strings', 'nav.desc_flows', 'nav.desc_analytics', 'nav.desc_rep',
    'nav.desc_anti_nuke', 'nav.desc_logs', 'nav.desc_auth',
    'nav.logout', 'nav.main_menu', 'nav.selected_server',
    'nav.panel_subtitle', 'nav.language',
    'guild.loading', 'guild.none_title', 'guild.none_desc', 'guild.none_hint',
    'logs.title', 'logs.subtitle',
    'panel_auth.title', 'panel_auth.your_level', 'panel_auth.read_only_notice',
    'panel_auth.ask_owner',
    'settings.page.title', 'settings.page.subtitle', 'settings.page.settings_loading',
    'settings.page.log_switches', 'settings.page.switches_desc',
    'settings.category.mesaj', 'settings.category.oda', 'settings.category.seviye',
    'settings.levelrewards.desc', 'settings.levelrewards.empty', 'settings.levelrewards.level_label',
    'settings.levelrewards.role_label', 'settings.levelrewards.role_select', 'settings.levelrewards.add_row',
    'settings.levelrewards.remove_row', 'settings.levelrewards.save', 'settings.levelrewards.saved',
    'settings.levelrewards.save_failed', 'settings.levelrewards.load_failed', 'settings.levelrewards.level_range',
    'settings.levelrewards.duplicate_level', 'settings.levelrewards.role_missing', 'settings.levelrewards.level_value',
    'settings.toggle.msg_delete_on.label', 'settings.toggle.msg_delete_on.desc',
    'settings.toggle.oda_update_on.label', 'settings.toggle.oda_update_on.desc',
    'settings.private_room.auto_setup_note', 'settings.private_room.active',
    'settings.ticket.setup_title', 'settings.ticket.save_settings',
    'settings.application.desc', 'settings.application.go_form_management',
  ];
  for (const loc of SUPPORTED_LOCALES) {
    await useLocale(loc);
    for (const k of keys) assert.notEqual(t(k), k, `${loc}: ${k}`);
    assert.ok(LANGUAGE_NAMES[loc], `${loc} endonym`);
  }
  resetLocale();
});

test('locale parity: identical key sets across tr/en/de/fr/es (common + settings + flows)', () => {
  const commons = { tr: commonTr, en: commonEn, de: commonDe, fr: commonFr, es: commonEs };
  const settings = { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs };
  const flows = { tr: flowsTr, en: flowsEn, de: flowsDe, fr: flowsFr, es: flowsEs };
  const overviews = { tr: overviewTr, en: overviewEn, de: overviewDe, fr: overviewFr };
  const sorted = (o) => Object.keys(o).sort();
  assert.deepEqual(sorted(commons.en), sorted(commons.tr));
  assert.deepEqual(sorted(commons.de), sorted(commons.tr));
  assert.deepEqual(sorted(commons.fr), sorted(commons.tr));
  assert.deepEqual(sorted(commonEs), sorted(commons.tr), 'es common keys match tr');
  assert.deepEqual(sorted(settings.en), sorted(settings.tr));
  assert.deepEqual(sorted(settings.de), sorted(settings.tr));
  assert.deepEqual(sorted(settings.fr), sorted(settings.tr));
  assert.deepEqual(sorted(settingsEs), sorted(settings.tr), 'es settings keys match tr (full, not subset)');
  assert.deepEqual(sorted(flows.en), sorted(flows.tr));
  assert.deepEqual(sorted(flows.de), sorted(flows.tr));
  assert.deepEqual(sorted(flows.fr), sorted(flows.tr));
  assert.deepEqual(sorted(flowsEs), sorted(flows.tr), 'es flows keys match tr (full, not subset)');
  assert.deepEqual(sorted(overviews.en), sorted(overviews.tr));
  assert.deepEqual(sorted(overviews.de), sorted(overviews.tr));
  assert.deepEqual(sorted(overviews.fr), sorted(overviews.tr));
  for (const dict of [...Object.values(commons), ...Object.values(settings), ...Object.values(flows), ...Object.values(overviews)]) {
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

test('flows.graph_editor flow22 keys exist in all five locales', () => {
  const flow22 = [
    'flows.graph_editor.condition_content_has_attachment',
    'flows.graph_editor.condition_content_has_attachment_hint',
    'flows.graph_editor.condition_content_length_at_least',
    'flows.graph_editor.condition_content_length_at_least_hint',
    'flows.graph_editor.condition_hour_in_window',
    'flows.graph_editor.condition_hour_in_window_hint',
    'flows.graph_editor.hour_window_overnight_hint',
    'flows.graph_editor.hour_window_face',
    'flows.graph_editor.condition_member_count_at_least',
    'flows.graph_editor.condition_member_count_at_least_hint',
    'flows.graph_editor.condition_account_age_days_at_least',
    'flows.graph_editor.condition_account_age_days_at_least_hint',
    'flows.graph_editor.param_min_chars',
    'flows.graph_editor.param_start_hour',
    'flows.graph_editor.param_end_hour',
    'flows.graph_editor.param_min_count',
    'flows.graph_editor.param_min_days',
    'flows.graph_editor.param_at_least_hint',
  ];
  for (const dict of [flowsTr, flowsEn, flowsDe, flowsFr, flowsEs]) {
    for (const k of flow22) {
      assert.equal(typeof dict[k], 'string', `${k} must exist`);
      assert.ok(dict[k].trim().length > 0, `${k} must not be empty`);
    }
    assert.ok(dict['flows.graph_editor.hour_window_face'].includes('{start}'), 'face interpolates start');
    assert.ok(dict['flows.graph_editor.hour_window_face'].includes('{end}'), 'face interpolates end');
    assert.ok(dict['flows.graph_editor.param_at_least_hint'].includes('{min}'), 'at-least interpolates min');
  }
});

test('overview + common additions parity: identical key sets across tr/en/de/fr/es', async () => {
  const pickParams = (v) => [...String(v).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
  const dicts = [overviewTr, overviewEn, overviewDe, overviewFr, overviewEs];
  const baseKeys = Object.keys(overviewTr).sort();
  assert.ok(baseKeys.length > 0, 'overview keys exist');
  for (const d of dicts) assert.deepEqual(Object.keys(d).sort(), baseKeys);
  for (const k of baseKeys) {
    assert.deepEqual(pickParams(overviewEn[k]), pickParams(overviewTr[k]), `${k} placeholders en`);
    assert.deepEqual(pickParams(overviewDe[k]), pickParams(overviewTr[k]), `${k} placeholders de`);
    assert.deepEqual(pickParams(overviewFr[k]), pickParams(overviewTr[k]), `${k} placeholders fr`);
    assert.deepEqual(pickParams(overviewEs[k]), pickParams(overviewTr[k]), `${k} placeholders es`);
  }
  // es/common.js carries only the new common additions; older keys fall back to en via t().
  const additions = [
    'common.refresh', 'common.back_to_home', 'common.login_kicker', 'common.login_subtitle',
    'common.login_with_discord', 'common.login_totals_aria', 'common.total_servers',
    'common.total_users', 'common.stats_unavailable', 'common.login_terms_before',
    'common.login_terms_of_service', 'common.login_terms_and', 'common.login_privacy_policy',
    'common.login_terms_after', 'common.login_foot_note', 'common.login_start_failed',
    'common.callback_no_code', 'common.callback_state_mismatch', 'common.callback_no_token',
    'common.login_failed', 'common.login_failed_title', 'common.back_to_login',
    'common.connecting_with_discord',
    'common.callback_access_denied', 'common.callback_generic_failure', 'common.callback_timed_out',
    'common.callback_support_hint', 'common.callback_retry', 'common.session_expired',
    'common.no_permission', 'common.retry',
  ];
  for (const k of additions) {
    assert.equal(typeof commonTr[k], 'string', `${k} tr`);
    assert.equal(typeof commonEn[k], 'string', `${k} en`);
    assert.equal(typeof commonDe[k], 'string', `${k} de`);
    assert.equal(typeof commonFr[k], 'string', `${k} fr`);
    assert.equal(typeof commonEs[k], 'string', `${k} es`);
    assert.ok(commonEs[k].trim().length > 0, `${k} es not empty`);
    assert.deepEqual(pickParams(commonEs[k]), pickParams(commonTr[k]), `${k} placeholders es`);
  }
  for (const loc of SUPPORTED_LOCALES) {
    await useLocale(loc);
    for (const k of [...baseKeys, ...additions]) assert.notEqual(t(k), k, `${loc}: ${k}`);
  }
  resetLocale();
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

test('logs t(): chrome + empty-state keys resolve in every locale; interpolation works', async () => {
  for (const loc of SUPPORTED_LOCALES) {
    await useLocale(loc);
    assert.notEqual(t('logs.chrome.title'), 'logs.chrome.title', `${loc} chrome title`);
    assert.notEqual(t('logs.common.empty_dual_cause'), 'logs.common.empty_dual_cause', `${loc} empty dual-cause`);
    assert.notEqual(t('logs.common.empty_settings_link'), 'logs.common.empty_settings_link', `${loc} empty settings link`);
    assert.ok(t('logs.message.deleted_by', { username: 'mod1' }).includes('mod1'), `${loc} deleted_by interpolation`);
    assert.ok(t('logs.common.event_count', { count: 3 }).includes('3'), `${loc} event_count interpolation`);
    assert.ok(t('logs.oda.rooms_of', { name: 'ahmet' }).includes('ahmet'), `${loc} rooms_of interpolation`);
  }
  resetLocale();
});

test('logs parity (half B: role/server/ticket/voice/warn): identical key sets + placeholders across tr/en/de/fr/es', async () => {
  const dicts = { tr: logsTr, en: logsEn, de: logsDe, fr: logsFr, es: logsEs };
  const sorted = (o) => Object.keys(o).sort();
  const base = sorted(logsEn);
  assert.ok(base.length > 0, 'logs keys exist');
  for (const [loc, dict] of Object.entries(dicts)) {
    assert.deepEqual(sorted(dict), base, `${loc}: logs key set differs`);
    for (const [k, v] of Object.entries(dict)) {
      assert.equal(typeof v, 'string', `${loc}:${k} must be a string`);
      assert.ok(v.trim().length > 0, `${loc}:${k} must not be empty`);
      const ph = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
      assert.deepEqual(ph(v), ph(logsEn[k]), `${loc}:${k} placeholders differ from en`);
    }
    // half B scopes only in this branch (sibling half A merges at integration)
    for (const k of base) {
      assert.ok(!/^logs\.(appLog|inviteLog|messageLog|modLog|odaLog)\./.test(k), `${k} belongs to half A`);
    }
  }
  for (const loc of SUPPORTED_LOCALES) {
    await useLocale(loc);
    for (const k of ['logs.roleLog.title', 'logs.serverLog.title', 'logs.ticketLog.title', 'logs.voiceLog.title', 'logs.warnLog.title', 'logs.roleLog.empty', 'logs.warnLog.empty']) {
      assert.notEqual(t(k), k, `${loc}: ${k}`);
    }
  }
  await useLocale('en');
  assert.equal(t('logs.ticketLog.tooltip_title', { action: 'Closed' }), 'Ticket Closed');
  assert.equal(t('logs.warnLog.tooltip_sentence', { admin: 'A', user: 'U' }), 'Admin A warned user U.');
  resetLocale();
});
test('pages parity: identical key sets across tr/en/de/fr/es, non-empty', () => {
  const pages = { tr: pagesTr, en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs };
  const sorted = (o) => Object.keys(o).sort();
  assert.ok(sorted(pages.tr).length > 0, 'pages keys exist');
  for (const loc of ['en', 'de', 'fr', 'es']) assert.deepEqual(sorted(pages[loc]), sorted(pages.tr), loc);
  const ph = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
  for (const [loc, dict] of Object.entries(pages)) {
    for (const [k, v] of Object.entries(dict)) {
      assert.equal(typeof v, 'string', `${loc} ${k} must be a string`);
      assert.ok(v.trim().length > 0, `${loc} ${k} must not be empty`);
      assert.deepEqual(ph(v), ph(pages.tr[k]), `${loc} ${k} placeholders`);
    }
  }
});

test('flows presets keys exist in all five locales', () => {
  const presetKeys = [
    'flows.presets_title', 'flows.presets_hint', 'flows.presets_use',
    'flows.presets_use_title', 'flows.presets_required_params',
    'flows.presets_optional_params', 'flows.error_catalog_load',
    'flows.error_status_load', 'flows.error_presets_load',
    'flows.preset_person_watch', 'flows.preset_person_speak',
    'flows.preset_selam_reaction', 'flows.preset_level_swap',
    'flows.preset_welcome_voice', 'flows.preset_burst_alert',
    'flows.preset_voice_vip',
  ];
  for (const dict of [flowsTr, flowsEn, flowsDe, flowsFr, flowsEs]) {
    for (const k of presetKeys) {
      assert.equal(typeof dict[k], 'string', `${k} must exist`);
      assert.ok(dict[k].trim().length > 0, `${k} must not be empty`);
    }
  }
});

test('settings+flows FULL 5-locale parity: identical key sets, placeholders, t() (not subsets)', async () => {
  const sorted = (o) => Object.keys(o).sort();
  const ph = (s) => [...String(s).matchAll(/\{\w+\}/g)].map((m) => m[0]).sort();
  const namespaces = [
    ['settings', { tr: settingsTr, en: settingsEn, de: settingsDe, fr: settingsFr, es: settingsEs }],
    ['flows', { tr: flowsTr, en: flowsEn, de: flowsDe, fr: flowsFr, es: flowsEs }],
  ];
  for (const [name, dicts] of namespaces) {
    const base = sorted(dicts.en);
    assert.ok(base.length > 0, `${name} keys exist`);
    for (const [loc, dict] of Object.entries(dicts)) {
      assert.deepEqual(sorted(dict), base, `${loc} ${name} full key set must match en`);
      for (const k of base) {
        assert.equal(typeof dict[k], 'string', `${loc}:${k} must be a string`);
        assert.ok(dict[k].trim().length > 0, `${loc}:${k} must not be empty`);
        assert.deepEqual(ph(dict[k]), ph(dicts.en[k]), `${loc}:${k} placeholders differ from en`);
      }
    }
    for (const loc of SUPPORTED_LOCALES) {
      await useLocale(loc);
      for (const k of base) assert.notEqual(t(k), k, `${loc} t(${k}) must resolve (no en fallback masking missing keys checked via dicts above)`);
    }
  }
  // es must resolve from its own dicts, not the en fallback: spot-check es-only wording.
  await useLocale('es');
  assert.equal(t('settings.page.title'), 'Ajustes del sistema');
  assert.equal(t('flows.title'), 'Flujos');
  assert.equal(t('flows.subtitle').includes('Automatizaciones'), true);
  resetLocale();
});

test('async locale: yuklenme oncesi t() tr stringi doner (ham key yok), bitince listener + snapshot degisir', async () => {
  // Taze modul instance'i: onceki testlerin yukledigi dict'ler bu ornege tasinmaz.
  const fresh = await import('./i18n.js?async-fallback=1');
  let notifications = 0;
  fresh.subscribe(() => { notifications += 1; });
  assert.equal(fresh.isLocaleLoaded('tr'), true, 'tr senkron yuklu');
  assert.equal(fresh.setLocale('fr'), true);
  assert.equal(fresh.getLocale(), 'fr');
  assert.equal(fresh.isLocaleLoaded('fr'), false);
  // Yuklenme oncesi: tr fallback (settingsTr'deki deger), fr degil, ham key degil.
  assert.equal(fresh.t('settings.language.title'), 'Sunucu Dili');
  assert.equal(fresh.t('settings.language.title'), settingsTr['settings.language.title']);
  const snapshotBefore = fresh.getLocaleSnapshot();
  const p1 = fresh.loadLocale('fr');
  const p2 = fresh.loadLocale('fr');
  assert.equal(p1, p2, 'ayni yukleme icin ayni Promise');
  const before = notifications;
  await p1;
  assert.equal(fresh.isLocaleLoaded('fr'), true);
  assert.equal(fresh.t('settings.language.title'), settingsFr['settings.language.title']);
  assert.ok(notifications > before, 'yukleme bitisi mevcut listener mekanizmasiyla bildirilir');
  assert.notEqual(fresh.getLocaleSnapshot(), snapshotBefore, 'snapshot surumu degisir (useSyncExternalStore rerender)');
});

test('async locale parity: loadLocale ile yuklenen birlesik dict anahtar kumeleri tum dillerde ayni', async () => {
  const dicts = {};
  for (const loc of SUPPORTED_LOCALES) dicts[loc] = await loadLocale(loc);
  const sorted = (o) => Object.keys(o).sort();
  assert.ok(sorted(dicts.tr).length > 0, 'tr dict keys exist');
  for (const loc of SUPPORTED_LOCALES) {
    assert.deepEqual(sorted(dicts[loc]), sorted(dicts.tr), `${loc} merged dict keys must match tr`);
    for (const [k, v] of Object.entries(dicts[loc])) {
      assert.equal(typeof v, 'string', `${loc}:${k} must be a string`);
      assert.ok(v.trim().length > 0, `${loc}:${k} must not be empty`);
    }
  }
});

// --- Path-based locale oneki (/tr /en /de /fr /es) ---

test('getLocaleFromPath: desteklenen ilk segment, bare/gecersiz -> null', () => {
  for (const loc of SUPPORTED_LOCALES) {
    assert.equal(getLocaleFromPath(`/${loc}`), loc, `/${loc}`);
    assert.equal(getLocaleFromPath(`/${loc}/logs/settings`), loc, `/${loc}/logs/settings`);
  }
  assert.equal(getLocaleFromPath('/EN/logs'), 'en', 'buyuk harf normalize edilir');
  assert.equal(getLocaleFromPath('/tr-TR/logs'), 'tr', 'bolge kodu normalize edilir');
  assert.equal(getLocaleFromPath('fr/logs'), 'fr', 'leading slash olmasa da ilk segment');
  assert.equal(getLocaleFromPath('/'), null);
  assert.equal(getLocaleFromPath(''), null);
  assert.equal(getLocaleFromPath(null), null);
  assert.equal(getLocaleFromPath(undefined), null);
  // Gecersiz onek: normal route segmentleri dil sanilmaz.
  assert.equal(getLocaleFromPath('/xx/logs'), null);
  assert.equal(getLocaleFromPath('/logs/settings'), null);
  assert.equal(getLocaleFromPath('/settings'), null);
  assert.equal(getLocaleFromPath('/trench/logs'), null);
  assert.equal(getLocaleFromPath('/upload/abc123'), null);
  assert.equal(getLocaleFromPath('/auth/callback'), null);
});

test('detectLocale zinciri: path > stored > navigator > tr; gecersiz path dusulur', () => {
  assert.equal(detectLocale({ path: '/de/logs', stored: 'en', navigatorLanguage: 'fr-FR' }), 'de');
  assert.equal(detectLocale({ path: '/tr', stored: 'en', navigatorLanguage: 'fr-FR' }), 'tr');
  assert.equal(detectLocale({ path: 'es', stored: 'en', navigatorLanguage: 'fr-FR' }), 'es');
  // Bare / gecersiz onek: eski zincir birebir.
  assert.equal(detectLocale({ path: '/', stored: 'en', navigatorLanguage: 'fr-FR' }), 'en');
  assert.equal(detectLocale({ path: '/xx/logs', stored: 'en', navigatorLanguage: 'fr-FR' }), 'en');
  assert.equal(detectLocale({ path: '/logs/settings', stored: null, navigatorLanguage: 'fr-FR' }), 'fr');
  assert.equal(detectLocale({ path: null, stored: 'xx', navigatorLanguage: 'xx-YY' }), 'tr');
  assert.equal(detectLocale({}), 'tr');
});

test('stripLocalePrefix: yalniz gecerli onek atilir, gecersiz/bare aynen', () => {
  assert.equal(stripLocalePrefix('/tr/logs/settings'), '/logs/settings');
  assert.equal(stripLocalePrefix('/en/logs'), '/logs');
  assert.equal(stripLocalePrefix('/de'), '/');
  assert.equal(stripLocalePrefix('/fr/'), '/');
  assert.equal(stripLocalePrefix('/'), '/');
  assert.equal(stripLocalePrefix('/logs/settings'), '/logs/settings', 'bare route dokunulmadi');
  assert.equal(stripLocalePrefix('/xx/logs'), '/xx/logs', 'gecersiz onek route olarak kalir');
  assert.equal(stripLocalePrefix('/upload/tok123'), '/upload/tok123');
  assert.equal(stripLocalePrefix('/auth/callback'), '/auth/callback');
});

test('withLocalePrefix: onek degistirilir/eklenir, route suffix korunur', () => {
  // Route preservation (criterion 2): /tr/logs/settings -> /en/logs/settings
  assert.equal(withLocalePrefix('/tr/logs/settings', 'en'), '/en/logs/settings');
  assert.equal(withLocalePrefix('/tr', 'en'), '/en');
  assert.equal(withLocalePrefix('/tr/', 'en'), '/en');
  assert.equal(withLocalePrefix('/', 'en'), '/en');
  assert.equal(withLocalePrefix('', 'en'), '/en');
  assert.equal(withLocalePrefix('/logs/settings', 'en'), '/en/logs/settings', 'bare yola onek eklenir');
  assert.equal(withLocalePrefix('/upload/tok123', 'fr'), '/fr/upload/tok123');
  assert.equal(withLocalePrefix('/tr/logs/', 'en'), '/en/logs/', 'trailing slash korunur');
  // Gecersiz mevcut onek suffix sayilir, ezilmez.
  assert.equal(withLocalePrefix('/xx/logs', 'en'), '/en/xx/logs');
  // Gecersiz hedef kod: pathname aynen.
  assert.equal(withLocalePrefix('/tr/logs', 'xx'), '/tr/logs');
  assert.equal(withLocalePrefix('/tr/logs', null), '/tr/logs');
  // Ayni dil: idempotent.
  assert.equal(withLocalePrefix('/en/logs/settings', 'en'), '/en/logs/settings');
});

test('getRouterBasename: gecerli onek -> /<dil>; bare/gecersiz -> undefined', () => {
  assert.equal(getRouterBasename('/tr'), '/tr');
  assert.equal(getRouterBasename('/es/logs/settings'), '/es');
  assert.equal(getRouterBasename('/'), undefined);
  assert.equal(getRouterBasename('/logs'), undefined);
  assert.equal(getRouterBasename('/xx/logs'), undefined);
  assert.equal(getRouterBasename(null), undefined);
  // Basename ile strip tutarli: router'in gorecegi pathname + yeniden kurulan URL.
  for (const loc of SUPPORTED_LOCALES) {
    const p = `/${loc}/logs/settings`;
    assert.equal(`/${loc}${stripLocalePrefix(p) === '/' ? '' : stripLocalePrefix(p)}`, p);
    assert.equal(withLocalePrefix(p, loc), p);
  }
});

test('setLocale URL onekini pushState ile yazar: suffix+search+hash korunur, gecersizde yazmaz', async () => {
  const saved = {};
  for (const key of ['location', 'history', 'dispatchEvent']) {
    saved[key] = { had: key in globalThis, value: globalThis[key] };
  }
  const pushes = [];
  const events = [];
  const fakeLocation = { pathname: '/tr/logs/settings', search: '?a=1', hash: '#h' };
  globalThis.location = fakeLocation;
  globalThis.history = {
    pushState(_state, _title, url) {
      pushes.push(url);
      const u = new URL(url, 'http://example.test');
      fakeLocation.pathname = u.pathname;
      fakeLocation.search = u.search;
      fakeLocation.hash = u.hash;
    },
    replaceState() { throw new Error('replaceState beklenmiyor'); },
  };
  globalThis.dispatchEvent = (ev) => { events.push(ev.type); return true; };
  try {
    assert.equal(setLocale('en'), true);
    assert.equal(getLocale(), 'en');
    assert.deepEqual(pushes, ['/en/logs/settings?a=1#h'], 'route suffix + search + hash korundu');
    assert.deepEqual(events, ['popstate'], 'router/LocaleContext senkronu icin popstate firlatildi');
    // Ayni dil tekrar: URL zaten dogru, ikinci kayit yok.
    assert.equal(setLocale('en'), true);
    assert.equal(pushes.length, 1);
    // Gecersiz kod: reddedilir, URL'ye dokunulmaz.
    assert.equal(setLocale('xx'), false);
    assert.equal(getLocale(), 'en');
    assert.equal(pushes.length, 1);
    // Bare yoldan dil degisimi: onek eklenir (suffix aynen).
    fakeLocation.pathname = '/logs/settings'; fakeLocation.search = ''; fakeLocation.hash = '';
    assert.equal(setLocale('fr'), true);
    assert.equal(pushes.at(-1), '/fr/logs/settings');
    // Gecersiz onekli yol: onek route suffix'i olarak korunur.
    fakeLocation.pathname = '/xx/logs';
    assert.equal(setLocale('es'), true);
    assert.equal(pushes.at(-1), '/es/xx/logs');
    // Saf yardimci da ayni davranista (replace modu mock'ta yoksa null doner, patlamaz).
    assert.equal(syncUrlLocalePrefix('xx'), null);
  } finally {
    for (const [key, entry] of Object.entries(saved)) {
      if (entry.had) globalThis[key] = entry.value;
      else delete globalThis[key];
    }
    await loadLocale('en');
  }
});

test('boot: path stored/navigator onunde; bare boot stored zincirini korur', async () => {
  const keys = ['location', 'localStorage'];
  const saved = {};
  for (const key of keys) saved[key] = { had: key in globalThis, value: globalThis[key] };
  const writes = [];
  const fakeStorage = {
    getItem: () => 'en',
    setItem: (_k, v) => writes.push(v),
    removeItem: () => {},
  };
  try {
    globalThis.localStorage = fakeStorage;
    globalThis.location = { pathname: '/de/logs/settings', search: '', hash: '' };
    const withPath = await import('./i18n.js?pathboot=1');
    assert.equal(withPath.getLocale(), 'de', 'path stored en onunde');
    assert.deepEqual(writes, ['de'], 'path secimi stored a da yazildi');

    writes.length = 0;
    globalThis.location = { pathname: '/', search: '', hash: '' };
    const bare = await import('./i18n.js?pathboot=2');
    assert.equal(bare.getLocale(), 'en', 'bare boot: stored zinciri (path yok)');
    assert.deepEqual(writes, [], 'bare boot storage a yazmaz');

    globalThis.location = { pathname: '/xx/logs', search: '', hash: '' };
    const invalid = await import('./i18n.js?pathboot=3');
    assert.equal(invalid.getLocale(), 'en', 'gecersiz onek stored zincirine duser');
    assert.deepEqual(writes, [], 'gecersiz onek storage a yazmaz');
  } finally {
    for (const [key, entry] of Object.entries(saved)) {
      if (entry.had) globalThis[key] = entry.value;
      else delete globalThis[key];
    }
  }
});

// --- P26: <html lang> senkronu (LocaleContext effect + index.html boot) ---
// JSX node:test'te import edilemez; diger i18n testleri gibi kaynak pini +
// index.html inline bootstrap'i gercekten calistirarak davranis pini.

const hereDir = dirname(fileURLToPath(import.meta.url));
const localeContextSource = readFileSync(join(hereDir, 'LocaleContext.jsx'), 'utf8');
const indexHtmlSource = readFileSync(join(hereDir, '../../index.html'), 'utf8');

test('P26: LocaleContext tek effect ile documentElement.lang = aktif locale yazar (mount + her degisim)', () => {
  assert.match(
    localeContextSource,
    /useEffect\(\(\) => \{\s*if \(globalThis\.document\?\.documentElement\) \{\s*globalThis\.document\.documentElement\.lang = locale;\s*\}\s*\}, \[locale\]\);/,
    'lang senkronu [locale] bagimli tek effect olmali',
  );
  const assignments = localeContextSource.match(/documentElement\.lang\s*=/g) || [];
  assert.equal(assignments.length, 1, 'lang tek yerden yazilmali (cleanup/world gereksiz)');
  // Aktif locale getLocale()'den beslenir; effect bu deger degisince rerun olur.
  assert.match(localeContextSource, /const locale = getLocale\(\);/);
});

test('P26: index.html statik varsayilan lang DEFAULT_LOCALE ile ayni (JSsiz/bare dogru deger)', () => {
  assert.equal(DEFAULT_LOCALE, 'tr');
  assert.match(indexHtmlSource, new RegExp(`<html lang="${DEFAULT_LOCALE}">`));
});

test('P26: index.html boot scripti path-onek dilini ilk boyamadan once langa yansitir (davranis pini)', () => {
  const m = indexHtmlSource.match(/<script>([\s\S]*?)<\/script>/);
  assert.ok(m, 'head icinde inline boot scripti olmali');
  assert.ok(indexHtmlSource.indexOf(m[0]) < indexHtmlSource.indexOf('</head>'), 'boot scripti head ekseninde, <body> oncesi');
  // Boot script gercek davranisi: sahte document/location ile calistir.
  const runBoot = (pathname) => {
    const fakeDocument = { documentElement: { lang: DEFAULT_LOCALE } };
    new Function('document', 'location', m[1])(fakeDocument, { pathname });
    return fakeDocument.documentElement.lang;
  };
  for (const loc of SUPPORTED_LOCALES) {
    assert.equal(runBoot(`/${loc}`), loc, `/${loc} -> lang="${loc}"`);
    assert.equal(runBoot(`/${loc}/logs/settings`), loc, `/${loc}/logs/settings -> lang="${loc}"`);
  }
  assert.equal(runBoot('/EN/logs'), 'en', 'buyuk harf normalize edilir');
  assert.equal(runBoot('/tr-TR/logs'), 'tr', 'bolge kodu normalize edilir');
  // Oneksiz/gecersiz: statik varsayilan korunur (stored/navigator halkasi effect'ten gelir).
  assert.equal(runBoot('/'), DEFAULT_LOCALE, 'bare -> statik varsayilan');
  assert.equal(runBoot('/xx/logs'), DEFAULT_LOCALE, 'gecersiz onek -> statik varsayilan');
  assert.equal(runBoot('/auth/callback'), DEFAULT_LOCALE, 'callback -> statik varsayilan');
  // Boot script yalniz path halkasini kapsar: storage okumaz (zincirin tek kaynagi i18n.js).
  assert.doesNotMatch(m[1], /localStorage|sessionStorage/);
});
