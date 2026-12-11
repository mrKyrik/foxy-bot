# UX-D Envanteri — Hâlâ Yazı Girdisi İsteyen Komutlar (2026-12-11)

Kart: t_70768248 · Yöntem: AST taraması (`@commands.command/hybrid/group` + `@app_commands.command`, listener hariç) + `wait_for` taraması. Bu rapor taban (öncesi) ölçümüdür.

## 1. Sayılar (öncesi)

- Toplam komut düğümü: **299**
- İmza gereği zorunlu yazı argümanı olan: **90**
- Hybrid (slash'ta Discord seçici, prefix'te yazı): **78**
- Yalnız slash: **43** · Yalnız prefix: **178**
- `bot.wait_for("message", ...)` noktası: **5** (economy 3, fun 2 — §4)

| Dosya | Düğüm | Zorunlu yazı |
|---|---:|---:|
| `Commands/administration/db_settings.py` | 34 | 23 |
| `Commands/administration/moderation.py` | 22 | 11 |
| `Commands/administration/permissions.py` | 8 | 6 |
| `Commands/administration/settings.py` | 34 | 24 |
| `Commands/administration/setup.py` | 1 | 0 |
| `Commands/automod.py` | 8 | 0 |
| `Commands/economy.py` | 36 | 0 |
| `Commands/forms.py` | 4 | 3 |
| `Commands/forums.py` | 7 | 6 |
| `Commands/fun.py` | 78 | 9 |
| `Commands/giveaways.py` | 5 | 0 |
| `Commands/leveling.py` | 22 | 7 |
| `Commands/nsfw.py` | 9 | 0 |
| `Commands/owner.py` | 7 | 0 |
| `Commands/private_voice.py` | 1 | 0 |
| `Commands/role_sync.py` | 1 | 0 |
| `Commands/suggestions.py` | 6 | 1 |
| `Commands/tickets.py` | 4 | 0 |
| `Commands/utils.py` | 12 | 0 |

Nüans: ekonomi `buy/sell/use/pay/deposit/withdraw` argümanları imzoda opsiyonel (`=None`) ama pratikte zorunlu; boş çağrı hata embed'i döner (§2'de ayrıca).

## 2. Hedef alanlar

### Ekonomi — PANEL UYGULANACAK
- `buy <esya>`: prefix'te ID yazılıyor → **f.econpanel: mağaza Select → onay → buy helper**.
- `sell <esya> [adet]`: → **panel: envanter Select → adet modalı → onay**.
- `use/pay/deposit/withdraw`: modal/seçim adayı; bu dilimde ertelendi (helper riski).
- `wait_for` oyunları (blackjack/highlow/marry): kapsam dışı.

### Ticket — PANEL UYGULANACAK (mevcut desene ek)
- Açma buton+modal, kapatma onaylı, sahiplenme butonlu (zaten tamam).
- Eksik `ticket add/remove <üye>` → **TicketCloseView'a Ekle/Çıkar butonları → UserSelect → onay**.

### Eğlence — PANEL UYGULANACAK
- Tepki komutları: eylem adı yazılıyor (`f.hug @x`) → **f.funpanel: eylem Select + UserSelect + Uygula** (mevcut callback'ler).
- `8ball <soru>` → modal butonu; `coinflip` argümansız buton.
- `trivia` wait_for harf oyunu: aynen bırakıldı.

### Kalan alanlar — envanter (gerekçeyle ertelendi)
- `settings.py`+`db_settings.py` (47 toggle): `f.setup` dropdown'ları aynı DB'ye yazıyor; ikinci panel çakışma yüzeyi → aday: `f.logpanel`.
- `moderation.py` (11): modpanel+seçimli hybrid kapatıyor; `warn/clearwarn` modalı sonraki iş.
- `permissions.py` (6): komut adı Select/autocomplete adayı.
- `leveling.py` (7): rankpanel var; kalanlar setup dropdown kapsamında.
- `forums/forms/suggestions`: modal/soru-Select akışları mevcut; `suggest approve/deny <id>` ID-Select adayı.
- `giveaways`: süre/ödül modal adayı. `utils/owner/private_voice/role_sync/automod/nsfw`: yazı zorunluluğu az.

## 3. Desen kararları (etki analizi)

- Yeni girişler **prefix-only** (`f.econpanel`, `f.funpanel`): 100 global slash limiti (FINAL-3 dersi); hybrid düğüm sayısı/test sözleşmeleri bozulmaz.
- Sahip kontrolü `interaction_check`; modal açan adımda kontrol→`send_modal`; diğerlerinde ilk satır `defer(ephemeral=True)`.
- Ekonomi buy/sell SQL'i komut ve panel ortak helper'dan; komut embed metinleri aynı kalır.
- Ticket add/remove yetki mantığı tek helper; komut + panel aynı yolu kullanır.
- Fun paneli mevcut callback'leri gerçek prefix ctx ile çağırır (FunMemberSelectView deseni).

## 4. wait_for noktaları

- `Commands/economy.py:1703` — blackjack
- `Commands/economy.py:1831` — highlow
- `Commands/economy.py:2219` — marry
- `Commands/fun.py:771` — trivia
- `Commands/fun.py:1705` — slash trivia

## 5. Tam liste — imzası zorunlu yazı isteyenler

- `Commands/administration/db_settings.py:146` `db_text_delete` — state
- `Commands/administration/db_settings.py:150` `db_text_edit` — state
- `Commands/administration/db_settings.py:159` `db_voice_join` — state
- `Commands/administration/db_settings.py:163` `db_voice_switch` — state
- `Commands/administration/db_settings.py:167` `db_voice_stream` — state
- `Commands/administration/db_settings.py:176` `db_mod_role` — state
- `Commands/administration/db_settings.py:180` `db_mod_channel` — state
- `Commands/administration/db_settings.py:184` `db_mod_msg` — state
- `Commands/administration/db_settings.py:193` `db_server_update` — state
- `Commands/administration/db_settings.py:197` `db_server_emoji` — state
- `Commands/administration/db_settings.py:201` `db_server_role` — state
- `Commands/administration/db_settings.py:205` `db_server_perm` — state
- `Commands/administration/db_settings.py:214` `db_warn_add` — state
- `Commands/administration/db_settings.py:218` `db_warn_remove` — state
- `Commands/administration/db_settings.py:227` `db_ticket_create` — state
- `Commands/administration/db_settings.py:231` `db_ticket_close` — state
- `Commands/administration/db_settings.py:240` `db_app_create` — state
- `Commands/administration/db_settings.py:244` `db_app_accept` — state
- `Commands/administration/db_settings.py:248` `db_app_reject` — state
- `Commands/administration/db_settings.py:257` `db_invite_create` — state
- `Commands/administration/db_settings.py:261` `db_invite_use` — state
- `Commands/administration/db_settings.py:270` `db_role_add` — state
- `Commands/administration/db_settings.py:274` `db_role_remove` — state
- `Commands/administration/moderation.py:301` `unban` — user_id
- `Commands/administration/moderation.py:706` `warn` — user
- `Commands/administration/moderation.py:835` `clearwarn` — warn_id
- `Commands/administration/moderation.py:884` `vmute` — user
- `Commands/administration/moderation.py:929` `vunmute` — user
- `Commands/administration/moderation.py:973` `vdeafen` — user
- `Commands/administration/moderation.py:1018` `vundeafen` — user
- `Commands/administration/moderation.py:1062` `vdisconnect` — user
- `Commands/administration/moderation.py:1114` `vmove` — user, channel
- `Commands/administration/moderation.py:1184` `create_channel` — channel_name
- `Commands/administration/moderation.py:1209` `delete_channel` — channel
- `Commands/administration/permissions.py:31` `yetki_ekle` — komut_adi, rol
- `Commands/administration/permissions.py:71` `yetki_kaldir` — komut_adi, rol
- `Commands/administration/permissions.py:128` `komut_kapat` — komut_adi
- `Commands/administration/permissions.py:151` `komut_ac` — komut_adi
- `Commands/administration/permissions.py:183` `panel_yetki_ekle` — hedef, seviye
- `Commands/administration/permissions.py:205` `panel_yetki_sil` — hedef
- `Commands/administration/settings.py:39` `log_set` — log_type, channel
- `Commands/administration/settings.py:84` `log_text_delete` — state
- `Commands/administration/settings.py:88` `log_text_edit` — state
- `Commands/administration/settings.py:97` `log_voice_join` — state
- `Commands/administration/settings.py:101` `log_voice_switch` — state
- `Commands/administration/settings.py:105` `log_voice_stream` — state
- `Commands/administration/settings.py:114` `log_mod_role` — state
- `Commands/administration/settings.py:118` `log_mod_channel` — state
- `Commands/administration/settings.py:122` `log_mod_msg` — state
- `Commands/administration/settings.py:131` `log_server_update` — state
- `Commands/administration/settings.py:135` `log_server_emoji` — state
- `Commands/administration/settings.py:139` `log_server_role` — state
- `Commands/administration/settings.py:143` `log_server_perm` — state
- `Commands/administration/settings.py:152` `log_warn_add` — state
- `Commands/administration/settings.py:156` `log_warn_remove` — state
- `Commands/administration/settings.py:165` `log_ticket_create` — state
- `Commands/administration/settings.py:169` `log_ticket_close` — state
- `Commands/administration/settings.py:178` `log_app_create` — state
- `Commands/administration/settings.py:182` `log_app_accept` — state
- `Commands/administration/settings.py:186` `log_app_reject` — state
- `Commands/administration/settings.py:195` `log_invite_create` — state
- `Commands/administration/settings.py:199` `log_invite_use` — state
- `Commands/administration/settings.py:208` `log_role_add` — state
- `Commands/administration/settings.py:212` `log_role_remove` — state
- `Commands/forms.py:706` `form_olustur` — form_id, baslik, form_turu, soru_1
- `Commands/forms.py:827` `form_sil` — form_id
- `Commands/forms.py:857` `form_mesaji_gonder` — form_id
- `Commands/forums.py:173` `forum_olustur_sub` — isim
- `Commands/forums.py:187` `forum_mesaj_sub` — forum, baslik, icerik
- `Commands/forums.py:204` `forum_sil_sub` — forum
- `Commands/forums.py:220` `forum_olustur` — isim
- `Commands/forums.py:234` `forum_mesaj` — forum, baslik, icerik
- `Commands/forums.py:248` `forum_sil` — forum
- `Commands/fun.py:1083` `slash_8ball` — soru
- `Commands/fun.py:1098` `slash_say` — mesaj
- `Commands/fun.py:1174` `slash_mock` — mesaj
- `Commands/fun.py:1184` `slash_love` — uye
- `Commands/fun.py:1250` `slash_rage_ver` — uye
- `Commands/fun.py:1313` `slash_rage_remove` — uye, miktar
- `Commands/fun.py:1353` `slash_rage_set` — uye, miktar
- `Commands/fun.py:1574` `slash_rps` — secim
- `Commands/fun.py:1602` `slash_choose` — secenekler
- `Commands/leveling.py:928` `level_multiplier_add` — role, multiplier
- `Commands/leveling.py:955` `level_multiplier_remove` — role
- `Commands/leveling.py:1062` `level_channel_set` — channel
- `Commands/leveling.py:1113` `level_xp_rate_set` — min_xp, max_xp
- `Commands/leveling.py:1178` `level_rank_color` — hex_code
- `Commands/leveling.py:1268` `addxp_cmd` — member, amount
- `Commands/leveling.py:1292` `removexp_cmd` — member, amount
- `Commands/suggestions.py:114` `suggest_gonder` — metin


## 6. Sonrası — etki analizi (2026-12-12)

| Panel | Giriş | Kapsanan eski komut | Akış |
|---|---|---|---|
| Ekonomi | `f.econpanel` | `buy`, `sell` (+ bakiye/envanter görüntüleme) | Mağaza Select→onay; envanter Select→adet modalı→onay |
| Ticket | Mevcut bilet mesajı | `ticket add`, `ticket remove` | 👤 buton→UserSelect→onay (yetki onay anında tekrar) |
| Eğlence | `f.funpanel` | 18 tepki (`hug`…`dance`, `slap`), `8ball`, `roll`, `coinflip` | Eylem Select+UserSelect→Uygula; soru/yüz modalı |

- Yazısız erişilen komut yüzeyi: **25** (2 ekonomi + 2 ticket + 21 eğlence). Eski yazı yolları geriye dönük uyumlu kaldı (kırılma yok); imzası zorunlu 90 düğüm sayısı bu yüzden değişmedi — kazanç yeni giriş noktalarında.
- Yeni hybrid düğüm: **0** (100 global slash limiti korundu; `econpanel`/`funpanel` prefix-only). Registry/sync etkisi yok.
- Ortak helper refactor'ları: ekonomi `execute_buy/execute_sell`, ticket `_ticket_owner/_can_manage_ticket` — komut ve panel aynı SQL/yetki yolunu kullanır, embed metinleri korundu.
- Ertelenenler §2'deki gerekçelerle aynı (settings/db toggle'ları setup dropdown kapsamında; permissions/forums/forms/giveaways modal/Select adayları).
- Testler: `tests/test_econ_panel_ux.py` (13), `tests/test_ticket_panel_ux.py` (9), `tests/test_fun_panel_ux.py` (10) + sözleşme test güncellemeleri (`test_slash_economy`, `test_slash_eglence`).
