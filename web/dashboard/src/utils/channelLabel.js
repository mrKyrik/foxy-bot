// Silinmiş kanal etiketi: adı bilinen silinmiş kanal "Silinmiş kanal (<ad>)",
// adı hiçbir yerde olmayan kanal "Bilinmeyen Kanal" olarak gösterilir.

export const UNKNOWN_CHANNEL_LABEL = 'Bilinmeyen Kanal';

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
  if (!name) return UNKNOWN_CHANNEL_LABEL;
  if (isChannelDeleted(channel)) return `Silinmiş kanal (${name})`;
  return hashPrefix ? `# ${name}` : name;
};
