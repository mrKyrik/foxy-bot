// Silinmiş kanal etiketi: adı bilinen silinmiş kanal "Silinmiş kanal (<ad>)",
// adı hiçbir yerde olmayan kanal "Bilinmeyen Kanal" olarak gösterilir.

import { t } from '../i18n/i18n.js';

/** Log kaydından kanal adını çözer: API'nin JOIN'i, yoksa details snapshot'ı. */
export const resolveChannelName = (log) =>
  log?.channel_name || log?.details_obj?.channel_name || null;

export const isChannelDeleted = (channel) =>
  !!channel?.deleted || !!channel?.channel_deleted;

/**
 * Kanal etiketi üretir.
 * - adı bilinen + silinmiş  -> "Silinmiş kanal (<ad>)"
 * - adı bilinen + aktif     -> "<ad>" (hashPrefix ise "# <ad>")
 * - adı bilinmeyen          -> "Bilinmeyen Kanal"
 */
export const channelDisplayLabel = (channel, { hashPrefix = false } = {}) => {
  const name = channel?.name && channel.name !== channel?.id ? channel.name : null;
  if (!name) return t('logs.common.unknown_channel');
  if (isChannelDeleted(channel)) return t('logs.common.deleted_channel', { name });
  return hashPrefix ? `# ${name}` : name;
};
