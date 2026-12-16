// Üye adı çözümleme — paylaşılan köprü (src/utils).
//
// Sayaç satırları / log metinleri yalnızca snowflake id taşır; görünen ad
// mevcut kaynaklardan gelir, burada yeni çözümleme mantığı yok:
// - üye listesi: GET /api/discord-members/{guild} çıktısı, actor picker
//   ile aynı normalizeMembers (components/flowCatalog.js) ile {id, name}'e
//   indirgenir. Analytics ("analyticsLabels") köprüsü de üye etiketi için
//   bu modülü kullanmalıdır — isim→etiket kuralı tek yerde yaşar.
// - bilinmeyen üye: ham "<@<id>>" mention metni ve tam id ekrana asla
//   çıkmaz; mevcut sakin fallback "kullanıcı-<ilk4>" (DiscordMention ile
//   aynı logs.mention.unknown_user anahtarı), idsiz girdide
//   logs.common.unknown_user.
//
// Davet logları (Events/invites.py) davet edeni metne gömer:
//   "Davetle Katıldı\nDavet Eden: <@<id>> (`<id>`)\nKod: <code>"
// Yeni kayıtlarda ayrıca yapılandırılmış inviter_id + inviter_name
// snapshot'ı (details_obj) taşınır — snapshot, davet eden sonradan
// ayrılsa bile adı yaşatır (channel_name snapshot deseniyle aynı).
// Tarihsel kayıtlarda alan yoksa id metindeki mention'dan ayrıştırılır.

import { t } from '../i18n/i18n.js';
import { normalizeMembers } from '../components/flowCatalog.js';

const ID_KEYS = ['user_id', 'inviter_id', 'invited_by', 'member_id', 'id'];
const DIRECT_NAME_KEYS = ['username', 'global_name', 'display_name', 'name'];
const INVITER_NAME_KEYS = ['inviter_name', 'inviter_username'];

const firstDefined = (obj, keys) => {
  for (const key of keys) {
    const value = obj?.[key];
    if (value !== undefined && value !== null && String(value) !== '') return value;
  }
  return null;
};

// "<@123>" / "<@!123>" mention'ı; rol/kanal mention'ları (@&, #) user sayılmaz.
const USER_MENTION_RE = /<@!?(\d+)>/g;
// Mention + aynı id'nin backtick kopyası: "<@123> (`123`)" çifti tek etikete iner.
const MENTION_WITH_BACKTICK_ID_RE = /<@!?(\d+)>\s*\(\s*`(\d+)`\s*\)/g;

const labelForId = (rawId, members, directName) => {
  const id = String(rawId ?? '');
  if (directName && String(directName) !== id) return `@${directName}`;
  if (!id) return t('logs.common.unknown_user');
  const member = normalizeMembers(members).find((m) => m.id === id);
  // normalizeMembers adsız kayıtta name=id üretir — "@<tam id>" gerçek ad sanılmaz.
  if (member && member.name && member.name !== id) return `@${member.name}`;
  return t('logs.mention.unknown_user', { prefix: id.slice(0, 4) });
};

/**
 * Analytics/üye girdisini etikete çevirir (analytics köprüsüyle aynı kural).
 * - üye listede/direct alanda varsa -> "@<username/görünen ad>"
 * - üye listede yoksa -> "@kullanıcı-<ilk4>" (kısa, opak; tam id yok)
 * - idsiz girdi -> "Bilinmeyen Kullanıcı"
 */
export const memberDisplayLabel = (entryOrId, members) => {
  const entry = entryOrId && typeof entryOrId === 'object' ? entryOrId : null;
  if (!entry) return labelForId(entryOrId ?? '', members, null);
  const rawId = firstDefined(entry, ID_KEYS) ?? '';
  const direct = firstDefined(entry, DIRECT_NAME_KEYS);
  return labelForId(rawId, members, direct);
};

/** Log kaydının metin gövdesi: details_obj.text > details (API zaten text'i details'a taşır). */
export const logDetailText = (log) => {
  if (!log) return '';
  const text = log.details_obj?.text ?? log.details;
  return typeof text === 'string' ? text : '';
};

/**
 * Davet eden id'sini çözer: yapılandırılmış alanlar öncelikli
 * (inviter_id / invited_by, kökte ya da details_obj içinde), yoksa
 * metindeki ilk kullanıcı mention'ı (tarihsel kayıtlar). Bulunamazsa null.
 */
export const extractInviterId = (logOrText) => {
  if (typeof logOrText === 'string' || typeof logOrText === 'number') {
    const match = [...String(logOrText).matchAll(USER_MENTION_RE)][0];
    return match ? match[1] : null;
  }
  if (!logOrText || typeof logOrText !== 'object') return null;
  const structured =
    firstDefined(logOrText, ['inviter_id', 'invited_by']) ??
    firstDefined(logOrText.details_obj, ['inviter_id', 'invited_by']);
  if (structured) return String(structured);
  return extractInviterId(logDetailText(logOrText));
};

/**
 * Davet eden etiketini çözer: log kaydı, id ya da metin verilebilir.
 * Log'daki `username` davet edilen üyedir — davet eden adı olarak ASLA
 * kullanılmaz; doğrudan ad yalnız inviter_name/inviter_username
 * snapshot'ından gelir. Çözülemezse sakin "@kullanıcı-<ilk4>" fallback'i.
 */
export const inviterDisplayLabel = (logOrIdOrText, members) => {
  if (!logOrIdOrText || (typeof logOrIdOrText === 'object' && !Object.keys(logOrIdOrText).length)) {
    return t('logs.common.unknown_user');
  }
  if (typeof logOrIdOrText === 'object') {
    const log = logOrIdOrText;
    const id = extractInviterId(log);
    // id yoksa (metinde mention'sız kayıt) doğrudan id anahtarlarıyla da bak.
    const rawId = id ?? firstDefined(log, ID_KEYS) ?? firstDefined(log.details_obj, ID_KEYS);
    if (!rawId) return t('logs.common.unknown_user');
    const direct =
      firstDefined(log, INVITER_NAME_KEYS) ?? firstDefined(log.details_obj, INVITER_NAME_KEYS);
    return labelForId(rawId, members, direct);
  }
  const extracted = extractInviterId(logOrIdOrText);
  if (!extracted) {
    // Mention içermeyen serbest metin id değildir ("Bilinmeyen Kullanıcı").
    if (!/^\d+$/.test(String(logOrIdOrText))) return t('logs.common.unknown_user');
    return labelForId(String(logOrIdOrText), members, null);
  }
  return labelForId(extracted, members, null);
};

/**
 * Davet metnindeki ham davet eden gösterimini tek etikete indirger:
 * "<@<id>> (`<id>`)" çifti ve tekil "<@<id>>" mention'ları "@<ad>" olur;
 * kod gibi diğer parçalar (Kod: uRe78sNcgX) aynen kalır. Mention içermeyen
 * metin değiştirilmeden döner.
 */
export const rewriteInviteDetailText = (text, members, logHint) => {
  if (typeof text !== 'string' || !text) return text ?? '';
  const hintLabel = (id) => {
    // Yapılandırılmış snapshot/id ipucu yalnız aynı id için geçerli.
    if (logHint && extractInviterId(logHint) === id) {
      return inviterDisplayLabel(logHint, members);
    }
    return labelForId(id, members, null);
  };
  return text
    .replace(MENTION_WITH_BACKTICK_ID_RE, (_m, id) => hintLabel(id))
    .replace(USER_MENTION_RE, (_m, id) => hintLabel(id));
};

/**
 * Log kaydının detay metnini davet eden adı çözülmüş hâliyle döndürür.
 * InviteLogPage tooltip'i ve UserLookPanel "RECENT ACTIVITY" kartı bu
 * köprüyü birlikte kullanır (aynı metin, aynı çözümleme).
 */
export const resolvedInviteDetailText = (log, members) => {
  const text = logDetailText(log);
  if (!text) return text;
  return rewriteInviteDetailText(text, members, log);
};
