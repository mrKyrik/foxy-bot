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
import { buildTicketDepthPayload, isAutocloseOff, parseDepthHours } from '../utils/ticketDepthPayload.js';

const here = dirname(fileURLToPath(import.meta.url));
const pageSource = readFileSync(join(here, 'TicketDepthPage.jsx'), 'utf8');

const LOCALES = { tr: pagesTr, en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs };
const HONESTY_KEYS = [
  'pages.ticketdepth.reminder_label',
  'pages.ticketdepth.reminder_hint',
  'pages.ticketdepth.rating_label',
  'pages.ticketdepth.rating_hint',
  'pages.ticketdepth.grace_label',
  'pages.ticketdepth.grace_hint',
  'pages.ticketdepth.grace_inert_hint',
  'pages.ticketdepth.blank_hint',
  'pages.ticketdepth.depth_desc_after',
];

test('F4/F5/F6/F7 keys exist in all five dashboard locales', () => {
  for (const [loc, bundle] of Object.entries(LOCALES)) {
    for (const key of HONESTY_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
    }
  }
});

test('F4 reminder label/hint says one-time ping after ticket opens, never "interval"', () => {
  assert.match(pagesTr['pages.ticketdepth.reminder_label'], /ticket açılışından X saat sonra tek seferlik ping/);
  assert.match(pagesEn['pages.ticketdepth.reminder_label'], /one-time ping X hours after a ticket opens/);
  assert.match(pagesEn['pages.ticketdepth.reminder_hint'], /One-time only/);
  assert.match(pagesTr['pages.ticketdepth.reminder_hint'], /Tek seferliktir/);
  for (const [loc, bundle] of Object.entries(LOCALES)) {
    assert.doesNotMatch(bundle['pages.ticketdepth.reminder_label'], /interval|aralık|Intervall|Intervalle|Intervalo/i, `${loc} reminder_label`);
  }
});

test('F5 rating label/hint says manual close only, auto-close sends none', () => {
  assert.match(pagesTr['pages.ticketdepth.rating_label'], /Elle kapatılınca/);
  assert.match(pagesEn['pages.ticketdepth.rating_label'], /manual close/);
  assert.match(pagesTr['pages.ticketdepth.rating_hint'], /yalnızca elle kapatılan/);
  assert.match(pagesTr['pages.ticketdepth.rating_hint'], /otomatik kapatmada puanlama sorulmaz/);
  assert.match(pagesEn['pages.ticketdepth.rating_hint'], /only when a ticket is closed manually/);
  assert.match(pagesEn['pages.ticketdepth.rating_hint'], /auto-close sends no rating/);
});

test('F6 grace hint + header note: grace 0 is no extra time, not a disable', () => {
  assert.match(pagesEn['pages.ticketdepth.grace_label'], /0 = no extra time/);
  assert.match(pagesEn['pages.ticketdepth.grace_hint'], /does not disable closing/);
  assert.match(pagesEn['pages.ticketdepth.depth_desc_after'], /0 disables reminder\/auto-close/);
  assert.match(pagesEn['pages.ticketdepth.depth_desc_after'], /grace 0 = no extra time/);
  assert.match(pagesTr['pages.ticketdepth.grace_inert_hint'], /Otomatik kapatma kapalıyken \(0\) bu süre uygulanmaz/);
  assert.match(pagesEn['pages.ticketdepth.grace_inert_hint'], /While auto-close is off \(0\) this grace period is not applied/);
});

test('TicketDepthPage wires grace inertness, hints, and the payload builder (no parseInt||0)', () => {
  assert.match(pageSource, /buildTicketDepthPayload\(depth\)/);
  assert.match(pageSource, /from '..\/utils\/ticketDepthPayload'/);
  assert.doesNotMatch(pageSource, /parseInt\([^)]*\)\s*\|\|\s*0/);
  // Grace disabled + annotated exactly when autoclose is off.
  assert.match(pageSource, /id="ticket-grace"[^>]*disabled=\{!canWrite \|\| isAutocloseOff\(depth\.autoclose_hours\)\}/);
  assert.match(pageSource, /isAutocloseOff\(depth\.autoclose_hours\) && \([\s\S]*?grace_inert_hint/);
  assert.match(pageSource, /pages\.ticketdepth\.grace_hint/);
  assert.match(pageSource, /pages\.ticketdepth.reminder_hint/);
  assert.match(pageSource, /pages\.ticketdepth.rating_hint/);
  assert.match(pageSource, /pages\.ticketdepth.blank_hint/);
});

test('F7 payload: blank numeric fields are omitted (keep stored), explicit 0 is kept', () => {
  // Blank grace must NOT become 0 (the old parseInt||0 bug turned 24 -> 0).
  assert.deepEqual(
    buildTicketDepthPayload({ rating_enabled: true, reminder_hours: '', autoclose_hours: '72', autoclose_grace_hours: '' }),
    { rating_enabled: true, autoclose_hours: 72 },
  );
  assert.deepEqual(
    buildTicketDepthPayload({ rating_enabled: false, reminder_hours: '  ', autoclose_hours: '', autoclose_grace_hours: '   ' }),
    { rating_enabled: false },
  );
  // Explicit zeros are real values and survive.
  assert.deepEqual(
    buildTicketDepthPayload({ rating_enabled: true, reminder_hours: '0', autoclose_hours: 0, autoclose_grace_hours: '0' }),
    { rating_enabled: true, reminder_hours: 0, autoclose_hours: 0, autoclose_grace_hours: 0 },
  );
  assert.deepEqual(
    buildTicketDepthPayload({ rating_enabled: true, reminder_hours: '24', autoclose_hours: '168', autoclose_grace_hours: '72' }),
    { rating_enabled: true, reminder_hours: 24, autoclose_hours: 168, autoclose_grace_hours: 72 },
  );
  assert.equal(parseDepthHours(''), null);
  assert.equal(parseDepthHours(undefined), null);
  assert.equal(parseDepthHours('0'), 0);
});

test('F6 helper: isAutocloseOff only for an explicit 0, not blank', () => {
  assert.equal(isAutocloseOff(0), true);
  assert.equal(isAutocloseOff('0'), true);
  assert.equal(isAutocloseOff(''), false);
  assert.equal(isAutocloseOff('168'), false);
  assert.equal(isAutocloseOff(undefined), false);
});
