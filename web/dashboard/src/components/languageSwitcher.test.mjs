import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import commonTr from '../i18n/locales/tr/common.js';
import commonEn from '../i18n/locales/en/common.js';
import commonDe from '../i18n/locales/de/common.js';
import commonFr from '../i18n/locales/fr/common.js';
import commonEs from '../i18n/locales/es/common.js';

const here = dirname(fileURLToPath(import.meta.url));
const read = (rel) => readFileSync(join(here, rel), 'utf8');
const switcherSource = read('LanguageSwitcher.jsx');
const sidebarSource = read('MainSidebar.jsx');
const loginSource = read('../pages/LoginPage.jsx');
const loginCss = read('../pages/Login.css');
const logLayoutSource = read('../layouts/LogSystemLayout.jsx');

test('(1) shared LanguageSwitcher reuses LocaleContext.setLocale and the supported-locale lists', () => {
  assert.match(switcherSource, /import \{ useLocale \} from '\.\.\/i18n\/LocaleContext\.jsx'/);
  assert.match(switcherSource, /import \{ SUPPORTED_LOCALES, LANGUAGE_NAMES \} from '\.\.\/i18n\/i18n\.js'/);
  assert.match(switcherSource, /const \{ locale, setLocale, t \} = useLocale\(\)/);
  assert.match(switcherSource, /value=\{locale\}/);
  assert.match(switcherSource, /onChange=\{\(e\) => setLocale\(e\.target\.value\)\}/);
  assert.match(switcherSource, /data-testid="language-switcher"/);
  assert.match(switcherSource, /aria-label=\{label\}/);
  // No duplicate locale/URL logic: prefix rewriting stays in i18n.js
  // (assert on call sites, since the doc comment names syncUrlLocalePrefix).
  assert.doesNotMatch(switcherSource, /pushState\(|history\.|window\.location\.|localStorage\.(get|set)Item/);
});

test('(2) MainSidebar renders the shared switcher instead of its own inline copy', () => {
  assert.match(sidebarSource, /import LanguageSwitcher from '\.\/LanguageSwitcher\.jsx'/);
  assert.match(sidebarSource, /<LanguageSwitcher \/>/);
  assert.doesNotMatch(sidebarSource, /SUPPORTED_LOCALES|LANGUAGE_NAMES/);
});

test('(3) LoginPage shows the compact switcher pre-login, above the login button', () => {
  assert.match(loginSource, /import LanguageSwitcher from '\.\.\/components\/LanguageSwitcher\.jsx'/);
  const switcherIdx = loginSource.indexOf('<LanguageSwitcher compact');
  const loginBtnIdx = loginSource.indexOf("t('common.login_with_discord')");
  assert.ok(switcherIdx > 0, 'switcher rendered on LoginPage');
  assert.ok(loginBtnIdx > switcherIdx, 'switcher sits before the Discord login button');
  assert.match(loginSource, /className="login-lang-switcher"/);
  assert.match(loginCss, /\.login-lang-switcher \{[\s\S]*?position: absolute/);
});

test('(4) LogSystemLayout shows the compact switcher in the persistent toolbar (every /logs/* route)', () => {
  assert.match(logLayoutSource, /import LanguageSwitcher from '\.\.\/components\/LanguageSwitcher\.jsx'/);
  const toolbarIdx = logLayoutSource.indexOf('Persistent toolbar');
  const switcherIdx = logLayoutSource.indexOf('<LanguageSwitcher compact');
  const headerIdx = logLayoutSource.indexOf('{!isSettings && (', switcherIdx);
  assert.ok(toolbarIdx > 0 && switcherIdx > toolbarIdx, 'switcher inside the persistent toolbar');
  assert.ok(headerIdx > switcherIdx, 'switcher is outside the !isSettings header, so /logs/settings keeps it too');
});

test('(5) read-only chip is conditional on the settled read permission, next to the guild switcher', () => {
  assert.match(sidebarSource, /guilds, activeGuildId, changeGuild, refreshGuilds, guildPermission, guildPermissionLoading/);
  assert.match(sidebarSource, /\{!guildPermissionLoading && guildPermission === 'read' && \(/);
  assert.match(sidebarSource, /data-testid="read-only-chip"/);
  assert.match(sidebarSource, /\{t\('nav\.read_only'\)\}/);
  const guildSelectIdx = sidebarSource.indexOf("aria-label={t('nav.selected_server')}");
  const chipIdx = sidebarSource.indexOf('data-testid="read-only-chip"');
  assert.ok(guildSelectIdx > 0 && chipIdx > guildSelectIdx, 'chip follows the guild switcher');
});

test('(6) nav.read_only chip label exists in all five locales (tr is Salt-okunur)', () => {
  const commons = { tr: commonTr, en: commonEn, de: commonDe, fr: commonFr, es: commonEs };
  for (const [loc, bundle] of Object.entries(commons)) {
    assert.ok(typeof bundle['nav.read_only'] === 'string' && bundle['nav.read_only'].length > 0, `${loc}: nav.read_only`);
  }
  assert.equal(commonTr['nav.read_only'], 'Salt-okunur');
});
