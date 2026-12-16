import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import pagesTr from '../i18n/locales/tr/pages.js';
import pagesEn from '../i18n/locales/en/pages.js';
import pagesDe from '../i18n/locales/de/pages.js';
import pagesFr from '../i18n/locales/fr/pages.js';
import pagesEs from '../i18n/locales/es/pages.js';

const here = dirname(fileURLToPath(import.meta.url));
const pageSource = readFileSync(join(here, 'TicketDepthPage.jsx'), 'utf8');

const SUGGESTION_KEYS = [
  'pages.ticketdepth.suggest_channel_label',
  'pages.ticketdepth.suggest_log_label',
  'pages.ticketdepth.suggestion_selected_name',
  'pages.ticketdepth.suggestion_unknown_channel',
  'pages.ticketdepth.suggestion_manual_summary',
  'pages.ticketdepth.suggestion_manual_hint',
  'pages.ticketdepth.suggestions_owner_note',
];

test('suggestion picker keys exist in all five locales (labels drop "ID")', () => {
  const locales = { tr: pagesTr, en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of SUGGESTION_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
  assert.doesNotMatch(pagesEn['pages.ticketdepth.suggest_channel_label'], /ID/);
  assert.doesNotMatch(pagesEn['pages.ticketdepth.suggest_log_label'], /ID/);
});

test('TicketDepthPage uses discord-channels pickers, not raw ID inputs', () => {
  assert.match(pageSource, /\/discord-channels\/\$\{activeGuildId\}/);
  assert.match(pageSource, /text_channels/);
  assert.match(pageSource, /<select/);
  assert.match(pageSource, /id=\{selectId\}/);
  assert.match(pageSource, /renderSuggestionChannelField\('channel_id', 'pages\.ticketdepth\.suggest_channel_label', 'suggest-channel'\)/);
  assert.match(pageSource, /renderSuggestionChannelField\('log_channel_id', 'pages\.ticketdepth\.suggest_log_label', 'suggest-log'\)/);
  // Saved channel shown by NAME (picker list / GuildContext channelMap), not a bare number.
  assert.match(pageSource, /channelMap/);
  assert.match(pageSource, /channelNameFor/);
  assert.match(pageSource, /suggestion_selected_name/);
  // Stale saved ID stays visible as an unknown option instead of vanishing.
  assert.match(pageSource, /suggestion_unknown_channel/);
  // Manual-ID fallback remains, collapsed, with the Developer Mode hint.
  assert.match(pageSource, /<details/);
  assert.match(pageSource, /suggestion_manual_summary/);
  assert.match(pageSource, /suggestion_manual_hint/);
  assert.match(pageSource, /inputMode="numeric"/);
  // Owner gate discoverability.
  assert.match(pageSource, /suggestions_owner_note/);
});
