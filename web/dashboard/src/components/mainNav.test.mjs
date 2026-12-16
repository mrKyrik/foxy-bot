import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { buildMainNavGroups, MAIN_NAV_ITEMS, NAV_GROUPS } from './mainNav.js';

const here = dirname(fileURLToPath(import.meta.url));
const mainSidebarSource = readFileSync(join(here, 'MainSidebar.jsx'), 'utf8');

const allRoutes = (groups) => groups.flatMap((g) => g.items.map((i) => i.to));
const allItems = (groups) => groups.flatMap((g) => g.items);

test('main nav includes Settings linked to /logs/settings in the system group', () => {
  const groups = buildMainNavGroups({ hasGuild: true });
  const settings = allItems(groups).find((i) => i.labelKey === 'nav.settings');
  assert.ok(settings, 'settings item exists');
  assert.equal(settings.to, '/logs/settings');
  assert.equal(settings.group, 'system');
});

test('main nav keeps every pre-existing route (panel-access replaces /auth; /auth stays a route alias in App.jsx)', () => {
  const groups = buildMainNavGroups({ hasGuild: true });
  const routes = allRoutes(groups);
  const expected = [
    '/',
    '/commands',
    '/forms',
    '/custom-commands',
    '/strings',
    '/flows',
    '/analytics',
    '/rep',
    '/ticket-depth',
    '/anti-nuke',
    '/logs/ses',
    '/logs/settings',
    '/panel-access',
  ];
  assert.deepEqual([...routes].sort(), [...expected].sort());
  assert.equal(new Set(routes).size, routes.length, 'no duplicate routes');
});

test('groups render in main -> manage -> community -> system order', () => {
  const groups = buildMainNavGroups({ hasGuild: true });
  assert.deepEqual(groups.map((g) => g.key), NAV_GROUPS.map((g) => g.key));
  for (const group of groups) {
    assert.equal(typeof group.labelKey, 'string');
    assert.ok(group.items.length > 0, `${group.key} is not empty`);
    for (const item of group.items) assert.equal(item.group, group.key);
  }
});

test('Panel Access is visible to non-owner managers (any guild), hidden without a guild', () => {
  const authItem = MAIN_NAV_ITEMS.find((i) => i.to === '/panel-access');
  assert.ok(authItem);
  assert.equal(authItem.requiresGuild, true);
  assert.equal(authItem.ownerOnly, undefined, 'auth must not be owner-gated');

  const withGuild = allItems(buildMainNavGroups({ hasGuild: true }));
  assert.ok(withGuild.some((i) => i.to === '/panel-access'), 'visible when a guild is selected');

  const withoutGuild = allItems(buildMainNavGroups({ hasGuild: false }));
  assert.ok(!withoutGuild.some((i) => i.to === '/panel-access'), 'hidden with no guild to authorize');
  // Settings stays reachable regardless; the log layout shows the
  // explanatory zero-guild screen instead of a blank panel.
  assert.ok(withoutGuild.some((i) => i.to === '/logs/settings'));
});

test('first-glance clarity: every group header carries a plain-language hint, rendered under the header', () => {
  for (const group of NAV_GROUPS) {
    assert.match(mainSidebarSource, new RegExp(`${group.key}: 'nav\\.group_${group.key}_hint'`), `${group.key} hint key`);
  }
  assert.match(mainSidebarSource, /NAV_GROUP_HINTS\[group\.key\]/);
  assert.match(mainSidebarSource, /t\(NAV_GROUP_HINTS\[group\.key\]\)/);
});

test('first-glance clarity: jargon items carry a one-line description; plain labels do not', () => {
  const described = ['strings', 'flows', 'analytics', 'rep', 'antiNuke', 'logs', 'auth'];
  for (const icon of described) {
    assert.match(mainSidebarSource, new RegExp(`${icon}: 'nav\\.desc_[a-z_]+'`), `${icon} description`);
  }
  for (const icon of ['overview', 'commands', 'forms', 'customCommands', 'ticketDepth', 'settings']) {
    assert.doesNotMatch(mainSidebarSource, new RegExp(`${icon}: 'nav\\.desc_`), `${icon} stays description-free`);
  }
  assert.match(mainSidebarSource, /NAV_ITEM_DESCRIPTIONS\[item\.icon\]/);
  assert.match(mainSidebarSource, /t\(NAV_ITEM_DESCRIPTIONS\[item\.icon\]\)/);
});

test('first-glance clarity: active item has a shape cue beyond the lime fill', () => {
  assert.match(mainSidebarSource, /style=\{\(\{ isActive \}\) => \(isActive \? \{ boxShadow: 'inset 3px 0 0 var\(--accent\)', fontWeight: 800 \} : undefined\)\}/);
  assert.match(mainSidebarSource, /getNavClass = \(\{ isActive \}\) => isActive \? "nav-item active" : "nav-item"/);
});
