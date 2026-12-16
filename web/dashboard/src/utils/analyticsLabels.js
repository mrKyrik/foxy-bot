// Community Analytics satır etiketleri: sayaç girdileri yalnızca
// snowflake id taşır (channel_id / user_id), kullanıcıya görünen ad
// mevcut çözümleyicilerden gelir — burada yeni isim çözümleme mantığı
// yok, yalnız id -> mevcut helper'lara köprü var:
// - kanal adı: GuildContext.channelMap (GET /channels) + girdideki
//   channel_name snapshot'ı, etiket için channelDisplayLabel
//   (bilinen "# <ad>", silinmişse "Silinmiş kanal (<ad>)").
// - üye adı: GET /discord-members çıktısı, normalizeMembers ile
//   tek {id, name} şekline indirgenir (flowCatalog/actor picker ile aynı).

import { t } from '../i18n/i18n.js';
import { channelDisplayLabel, isChannelDeleted, resolveChannelName } from './channelLabel.js';
import { normalizeMembers } from '../components/flowCatalog.js';

// Tam snowflake yerine son 4 hane: satırlar ayırt edilebilir kalsın,
// ham "<#…>"/"<@…>" mention metni ekrana hiç çıkmasın.
const shortId = (id) => {
  const s = String(id ?? '');
  return s.length > 4 ? s.slice(-4) : s;
};

/**
 * Analytics kanal girdisini etikete çevirir.
 * - adı bilinen aktif kanal -> "# <ad>" (channelDisplayLabel, hashPrefix)
 * - adı bilinen silinmiş kanal -> "Silinmiş kanal (<ad>)" / "Deleted channel (<name>)"
 * - adı bilinmeyen (silinmiş ya da haritada yok) ->
 *   "Bilinmeyen Kanal (#<son4>)" — sakin etiket + kısa id eki,
 *   asla ham "<#<id>>" mention metni.
 */
export const analyticsChannelLabel = (entry, channelMap) => {
  const id = String(entry?.channel_id ?? entry?.id ?? '');
  const name = resolveChannelName(entry) || (id ? channelMap?.[id] : null);
  if (name && name !== id) {
    return channelDisplayLabel({ id, name, deleted: isChannelDeleted(entry) }, { hashPrefix: true });
  }
  if (!id) return channelDisplayLabel({});
  return `${channelDisplayLabel({ id })} (#${shortId(id)})`;
};

/**
 * Analytics üye girdisini etikete çevirir.
 * - üye listede varsa -> "@<username/görünen ad>"
 * - girdide doğrudan ad varsa (gelecek API şekli) -> "@<ad>"
 * - üye listede yoksa -> mevcut mention fallback'i "@user-<ilk4>"
 *   (logs.mention.unknown_user; DiscordMention ile aynı), asla "<@<id>>".
 */
export const analyticsMemberLabel = (entryOrId, members) => {
  const entry = entryOrId && typeof entryOrId === 'object' ? entryOrId : null;
  const rawId = entry ? (entry.user_id ?? entry.id ?? '') : (entryOrId ?? '');
  const id = String(rawId);
  const direct = entry?.username || entry?.global_name || entry?.display_name || entry?.name || null;
  if (direct && String(direct) !== id) return `@${direct}`;
  const member = normalizeMembers(members).find((m) => m.id === id);
  if (member && member.name && member.name !== id) return `@${member.name}`;
  if (!id) return t('logs.common.unknown_user');
  return t('logs.mention.unknown_user', { prefix: id.slice(0, 4) });
};
