// Static search index for the SettingsPage search box. Entries reuse the
// existing locale keys (section titles/descriptions and category labels);
// no backend involved. Sections jump to their settingsux anchor ids,
// categories switch the right-hand pane and jump to the log-switches
// anchor that wraps that pane.

export const SETTINGS_CATEGORY_ANCHOR = 'settings-section-log-switches';

export const SETTINGS_SEARCH_INDEX = [
  { kind: 'section', id: 'settings-section-language', labelKey: 'settings.language.title', descKey: 'settings.language.desc' },
  { kind: 'section', id: 'settings-section-welcome', labelKey: 'settings.welcome.title', descKey: 'settings.welcome.desc' },
  { kind: 'section', id: 'settings-section-join-verify', labelKey: 'settings.join_verify.title', descKey: 'settings.join_verify.desc' },
  { kind: 'section', id: 'settings-section-auto-role', labelKey: 'settings.auto_role.title', descKey: 'settings.auto_role.desc' },
  { kind: 'section', id: 'settings-section-automod', labelKey: 'settings.automod.title', descKey: 'settings.automod.desc' },
  { kind: 'section', id: 'settings-section-giveaways', labelKey: 'settings.giveaways.title', descKey: 'settings.giveaways.desc' },
  { kind: 'section', id: 'settings-section-role-menus', labelKey: 'settings.role_menus.title', descKey: 'settings.role_menus.desc' },
  { kind: 'section', id: 'settings-section-polls', labelKey: 'settings.polls.title', descKey: 'settings.polls.desc' },
  { kind: 'section', id: 'settings-section-log-switches', labelKey: 'settings.page.log_switches', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'mesaj', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.mesaj', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'ses', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.ses', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'mod', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.mod', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'sunucu', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.sunucu', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'uyari', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.uyari', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'ticket', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.ticket', descKey: 'settings.ticket.setup_title' },
  { kind: 'category', categoryId: 'basvuru', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.basvuru', descKey: 'settings.application.desc' },
  { kind: 'category', categoryId: 'davet', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.davet', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'rol', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.rol', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'oda', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.oda', descKey: 'settings.page.switches_desc' },
  { kind: 'category', categoryId: 'seviye', id: SETTINGS_CATEGORY_ANCHOR, labelKey: 'settings.category.seviye', descKey: 'settings.levelsettings.desc' },
];

function normalizeText(value) {
  return String(value ?? '').toLowerCase();
}

export function filterSettingsSearch(index, query, t) {
  const q = normalizeText(String(query ?? '').trim());
  if (!q) return [];
  const results = [];
  for (const entry of index) {
    const label = t(entry.labelKey);
    const desc = entry.descKey ? t(entry.descKey) : '';
    const haystack = normalizeText(`${label} ${desc}`);
    if (haystack.includes(q)) {
      results.push({ ...entry, label, desc });
    }
  }
  return results;
}
