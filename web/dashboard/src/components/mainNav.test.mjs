import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildMainNavGroups, MAIN_NAV_ITEMS, NAV_GROUPS } from './mainNav.js';

const allRoutes = (groups) => groups.flatMap((g) => g.items.map((i) => i.to));
const allItems = (groups) => groups.flatMap((g) => g.items);

test('main nav includes Settings linked to /logs/settings in the system group', () => {
  const groups = buildMainNavGroups({ hasGuild: true });
  const settings = allItems(groups).find((i) => i.labelKey === 'nav.settings');
  assert.ok(settings, 'settings item exists');
  assert.equal(settings.to, '/logs/settings');
  assert.equal(settings.group, 'system');
});

test('main nav keeps every pre-existing route unchanged (plus settings)', () => {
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
    '/auth',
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

test('Authorization is visible to non-owner managers (any guild), hidden without a guild', () => {
  const authItem = MAIN_NAV_ITEMS.find((i) => i.to === '/auth');
  assert.ok(authItem);
  assert.equal(authItem.requiresGuild, true);
  assert.equal(authItem.ownerOnly, undefined, 'auth must not be owner-gated');

  const withGuild = allItems(buildMainNavGroups({ hasGuild: true }));
  assert.ok(withGuild.some((i) => i.to === '/auth'), 'visible when a guild is selected');

  const withoutGuild = allItems(buildMainNavGroups({ hasGuild: false }));
  assert.ok(!withoutGuild.some((i) => i.to === '/auth'), 'hidden with no guild to authorize');
  // Settings stays reachable regardless; the log layout shows the
  // explanatory zero-guild screen instead of a blank panel.
  assert.ok(withoutGuild.some((i) => i.to === '/logs/settings'));
});
