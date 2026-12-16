import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import logsEn from '../i18n/locales/en/logs.js';
import logsTr from '../i18n/locales/tr/logs.js';
import logsDe from '../i18n/locales/de/logs.js';
import logsEs from '../i18n/locales/es/logs.js';
import logsFr from '../i18n/locales/fr/logs.js';

const here = dirname(fileURLToPath(import.meta.url));
const read = (...parts) => readFileSync(join(here, ...parts), 'utf8');

const SETTINGS_ANCHOR = '/logs/settings#settings-section-log-switches';

// Live log routes (LogSystemLayout): ses, mesaj, mod, sunucu, uyari,
// ticket, basvuru, davet, rol, oda — plus Analytics at /analytics.
const LOG_PAGES = [
  { file: 'VoiceLogPage.jsx', ns: 'logs.voiceLog', specificEmpty: true },
  { file: 'MessageLogPage.jsx', ns: 'logs.message', specificEmpty: false },
  { file: 'ModLogPage.jsx', ns: 'logs.mod', specificEmpty: false },
  { file: 'ServerLogPage.jsx', ns: 'logs.serverLog', specificEmpty: true },
  { file: 'WarnLogPage.jsx', ns: 'logs.warnLog', specificEmpty: true },
  { file: 'TicketLogPage.jsx', ns: 'logs.ticketLog', specificEmpty: true },
  { file: 'AppLogPage.jsx', ns: 'logs.app', specificEmpty: false },
  { file: 'InviteLogPage.jsx', ns: 'logs.invite', specificEmpty: false },
  { file: 'RoleLogPage.jsx', ns: 'logs.roleLog', specificEmpty: true },
  { file: 'OdaLogPage.jsx', ns: 'logs.oda', specificEmpty: false },
];

const SUBTITLE_KEYS = LOG_PAGES.map((p) => `${p.ns}.subtitle`);

test('every log page subtitle key exists, non-empty and key≠value in all five logs locales', () => {
  const locales = { en: logsEn, tr: logsTr, de: logsDe, es: logsEs, fr: logsFr };
  for (const [loc, bundle] of Object.entries(locales)) {
    for (const key of SUBTITLE_KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].trim().length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
      assert.ok(bundle[key].trim().endsWith('.'), `${loc}: ${key} is a full sentence`);
    }
    // Parity: no logs key in one locale is missing from another (subtitle set included).
    assert.deepEqual(
      Object.keys(bundle).sort(),
      Object.keys(logsEn).sort(),
      `${loc}: logs key set differs from en`,
    );
  }
});

test('LogPageLayout renders the optional subtitle under the title', () => {
  const layout = read('../components/LogPageLayout.jsx');
  assert.match(layout, /subtitle/);
  assert.match(layout, /\{subtitle && <p/);
});

test('each log page passes its subtitle and deep-links its empty state to the log-switches anchor', () => {
  for (const { file, ns, specificEmpty } of LOG_PAGES) {
    const src = read(file);
    assert.ok(src.includes(`subtitle={t('${ns}.subtitle')}`), `${file}: subtitle prop`);
    assert.ok(src.includes(`to="${SETTINGS_ANCHOR}"`), `${file}: anchored settings link`);
    assert.ok(!src.includes('to="/logs/settings"'), `${file}: must not link to bare /logs/settings`);
    assert.ok(src.includes("t('logs.common.empty_settings_link')"), `${file}: settings link label`);
    if (specificEmpty) {
      assert.ok(src.includes(`t('${ns}.empty')`), `${file}: keeps page-specific empty text`);
    } else {
      assert.ok(src.includes(`t('${ns}.subtitle')`), `${file}: empty names what appears here`);
      assert.ok(src.includes("t('logs.common.empty_dual_cause')"), `${file}: keeps dual-cause text`);
    }
  }
});

test('AnalyticsPage already carries a purpose line under its title (no duplicate added)', () => {
  const src = read('AnalyticsPage.jsx');
  assert.match(src, /pages\.analytics\.desc_before/);
  assert.match(src, /pages\.analytics\.desc_after/);
});
