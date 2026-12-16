// Main sidebar navigation model (pure data, no JSX) so grouping and
// visibility rules stay unit-testable with `node --test`.
// Routes are the existing dashboard routes; grouping only reorders
// presentation, it never changes a `to` path.

export const NAV_GROUPS = [
  { key: 'main', labelKey: 'nav.group_main' },
  { key: 'manage', labelKey: 'nav.group_manage' },
  { key: 'community', labelKey: 'nav.group_community' },
  { key: 'system', labelKey: 'nav.group_system' },
];

export const MAIN_NAV_ITEMS = [
  { to: '/', icon: 'overview', labelKey: 'nav.overview', group: 'main' },
  { to: '/commands', icon: 'commands', labelKey: 'nav.commands', group: 'manage' },
  { to: '/forms', icon: 'forms', labelKey: 'nav.forms', group: 'manage' },
  { to: '/custom-commands', icon: 'customCommands', labelKey: 'nav.custom_commands', group: 'manage' },
  { to: '/strings', icon: 'strings', labelKey: 'nav.strings', group: 'manage' },
  { to: '/flows', icon: 'flows', labelKey: 'nav.flows', group: 'manage' },
  { to: '/analytics', icon: 'analytics', labelKey: 'nav.analytics', group: 'community' },
  { to: '/rep', icon: 'rep', labelKey: 'nav.rep', group: 'community' },
  { to: '/ticket-depth', icon: 'ticketDepth', labelKey: 'nav.ticket_depth', group: 'community' },
  { to: '/anti-nuke', icon: 'antiNuke', labelKey: 'nav.anti_nuke', group: 'community' },
  { to: '/logs/ses', icon: 'logs', labelKey: 'nav.logs', group: 'system' },
  // Settings lives inside the log layout; the route itself is unchanged.
  { to: '/logs/settings', icon: 'settings', labelKey: 'nav.settings', group: 'system' },
  // Panel-access permissions are visible to every manager of the
  // selected guild, not only the owner. The page itself stays
  // read-only for non-owners (the API still requires owner access
  // for any change). Primary route /panel-access; /auth is an alias.
  { to: '/panel-access', icon: 'auth', labelKey: 'nav.auth', group: 'system', requiresGuild: true },
];

/**
 * Grouped nav items for the sidebar.
 * @param {{ hasGuild?: boolean }} opts - `auth` needs a selected guild;
 *   without one there is nothing to authorize against.
 * @returns {{ key: string, labelKey: string, items: object[] }[]}
 */
export function buildMainNavGroups({ hasGuild = false } = {}) {
  return NAV_GROUPS.map((group) => ({
    ...group,
    items: MAIN_NAV_ITEMS.filter(
      (item) => item.group === group.key && (!item.requiresGuild || hasGuild),
    ),
  })).filter((group) => group.items.length > 0);
}
