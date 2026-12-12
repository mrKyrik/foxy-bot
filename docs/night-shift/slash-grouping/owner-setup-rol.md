# GRUP-6 — Owner + Setup + Rol slash gruplama önerisi

Kapsam: `Commands/owner.py`, `Commands/administration/setup.py`, `Commands/role_sync.py`, `main.py` (owner/misc).
Tür: araştırma + öneri. **Ürün kodu değişmedi.**

Yöntem / baz: Envanter, çalışma ağacındaki eski HEAD (`ec321a4`, FINAL-4 öncesi) yerine ürünün güncel
`main` ref'indeki (193eecf) dosyalar `git show main:<dosya>` ile AST + dekoratör grep'iyle sayılarak çıkarıldı.
İki ağaçta kapsamdaki komut adları birebir aynıdır (dekoratör diff'i boş; fark yalnız `setup.py` satır kayması ve gövde düzeltmeleridir).

## 1) Mevcut komut envanteri (kod ürününden sayıldı)

| # | Komut | Dosya:satır (main) | Prefix | Slash (üst düzey) | Alias'lar | Alt komut | Tip | Yetki |
|---|---|---|---|---|---|---|---|---|
| 1 | `givemoney` | `Commands/owner.py:116` | `f.givemoney` | `/givemoney` | `ecogive`, `mint` | — | eylem (bakiye +) | bot sahibi* |
| 2 | `takemoney` | `Commands/owner.py:164` | `f.takemoney` | `/takemoney` | `ecotake` | — | eylem (bakiye −) | bot sahibi* |
| 3 | `ecoban` | `Commands/owner.py:209` | `f.ecoban` | `/ecoban` | `economyban` | — | eylem (yasak) | bot sahibi* |
| 4 | `ecounban` | `Commands/owner.py:246` | `f.ecounban` | `/ecounban` | `economyunban` | — | eylem (yasak kaldır) | bot sahibi* |
| 5 | `botban` | `Commands/owner.py:281` | `f.botban` | `/botban` | `banbot` | — | eylem (yasak) | bot sahibi* |
| 6 | `botunban` | `Commands/owner.py:318` | `f.botunban` | `/botunban` | `unbanbot` | — | eylem (yasak kaldır) | bot sahibi* |
| 7 | `sync` | `Commands/owner.py:355` | `f.sync` | `/sync` | — | — | eylem (sistem) | `is_owner()` + bot sahibi* |
| 8 | `sync_roles` | `Commands/role_sync.py:31` | `f.sync_roles` | `/sync_roles` | `rol_senkronize`, `rolesync` | — | eylem (bakım) | `kumiho_check("owner")` + admin |
| 9 | `setup` | `Commands/administration/setup.py:1696` | `f.setup` | **yok** | — | — | ayar (panel açar) | `kumiho_check("owner")` |
| 10 | `help` | `main.py:250` (`MyHelp`, :493'te kayıtlı) | `f.help` | **yok** | `h` | — | bilgi (panel açar) | herkese açık |

\* `Owner` cog'unun `cog_check`'i (`owner.py:60`): yalnız `OWNER_ID` / `EXTRA_ADMIN_IDS` env listesindeki
bot sahipleri. Guild admin'i / sunucu sahibi bu coga giremez.

**Toplamlar (açık):**
- Kanonik komut girişi: **10** (owner 7 + role_sync 1 + setup 1 + help 1)
- Üst düzey slash slotu işgal eden: **8** (1–8 numaralar; hepsi `hybrid_command`/hybrid yol)
- Prefix-only (slot harcamayan): **2** (`setup`, `help`)
- Alt komut: **0** (kapsamda grup/subcommand yok)
- Alias adı: **10** (`givemoney` 2 + `sync_roles` 2 dahil) → prefix ile çağrılabilen toplam ad: 10 kanonik + 10 alias = **20**

### Setup panel yüzeyleri (komut değil — tek `f.setup` panelinin iç kategorileri)

`SetupDropdown` (`setup.py:1585`) 9 kategori sunar; her biri ayrı View açar: log, ticket, voice (özel ses),
level, form/başvuru, suggestion, automod, forum, giveaway. Bunlar komut sayısına girmez ama §2'de ayrı sınıflandırıldı.

**Bulgu (kod değişikliği yapılmadı, ayrı kart önerilir):** `setup.py:1592`'deki seçenek değeri `app` iken
callback `setup.py:1635`'te `sys_type == "form"` bekliyor → Başvuru kategorisi seçilince panel yerine
"Bu modül (app) henüz yüklenmedi!" (`else` dalı) düşer. Başvuru kurulum paneli şu an erişilemez durumda.

## 2) Kullanım sıklığı / priorite sınıflandırması

### Kanıtlı proxy'ler

1. **DB'de kullanım sayacı YOK.** `main.py:580` `_update_bot_commands_registry` yalnız ad/kategori/açıklama/yetki
   kaydını tazeler (sayaç kolonu yok). `admin_events` (`core/database.py:417`) moderasyon eylemlerini yazar;
   owner/setup/rol komutları ona yazmaz — owner komutları yalnız `log.info` düşer (`owner.py:151,194,234,306`),
   setup yazımları `db_log_settings` vb. ayar tablolarına gider ama komut-bazlı kullanım istatistiği tutulmaz.
   → Frekans iddiası kanıtlanamaz; sınıflar aşağıdaki yapısal proxy'lere dayanır, "SIK" kanıtı olmayan hiçbir komuta verilmedi.
2. **Panelden (web) erişim:** owner komutları (`givemoney`…`sync`) için web/api ucu YOK; yalnız statik
   `web/api/commands_list.json` içinde listeleniyorlar ve `web/docs/.../rol-senkronizasyonu.mdx` belgesi var.
   → Bunları web paneline taşımak yeni iş olur (mevcut erişim yok), öneri buna dayanmıyor.
3. **Setup kategorilerinin bir kısmı zaten web'e delege:** log şalterleri web `SettingsPage.jsx`'den de ayarlanabiliyor;
   level/form/forum/giveaway "Detaylı Ayarlar" seçenekleri doğrudan "Web Dashboard" embed'ine yönlendiriyor
   (`setup.py:918,1228,1531,1570`). Buna karşılık `quick_setup` akışları (kanal oluşturma vb.) yalnız Discord panelinde.
4. **Cooldown: kapsamda 0.** Dört dosyada da `cooldown` dekoratörü yok (grep boş; `main.py`'deki 2 eşleşme hata işleme metni).
   → "Cooldown kısa" proxy'si bu alan için ayırt edici değil.
5. **Kitle:** owner cog'u bot sahibiyle sınırlı (1–3 kişi); `sync_roles` ve `setup` ise `kumiho_check("owner")`
   (`core/checks.py:20,113`) ile **guild admini / sunucu sahibi / panelden atanmış rol** — yani kitle guild bazında değişir.
   Frekans üst sınırı kitleyle orantılıdır.
6. **Tekrar ihtiyacı:** `sync_roles`, açılışta `on_ready` içindeki `bg_sync_cache` (`main.py:658`) zaten tüm
   üyeleri/kanalları/rolleri otomatik taradığı için ancak "rol log şalteri sonradan açıldı / cache bayat" durumunda elle gerekir;
   üstelik `mod_role_on` kapalıysa kendini reddediyor (`role_sync.py:66`) — yani işlevi setup akışının devamı.

### Sınıflar

| Komut / yüzey | Sınıf | Gerekçe (proxy) |
|---|---|---|
| `givemoney`, `takemoney` | **ORTA** | Eylem, az parametreli (hedef+miktar); ihtiyaç anlık olabilir (etkinlik/ödül düzeltme) ama kitle bot sahibiyle sınırlı ve kullanım sayacı yok → SIK kanıtı yok. Panel değil: 2 parametre, panel 3+ tıklama olurdu. |
| `ecoban`, `ecounban`, `botban`, `botunban` | **NADIR** | Yasak/yasak-kaldırma; tekrarı düşük, ikili çiftler halinde. Hedef Member picker ile tek adımda seçilebildiği için panel yerine tek alt komut + choice yeterli. |
| `sync` | **NADIR** (istisna: doğrudan kalır) | Frekansı düşük ama kritikliği yüksek: slash ağacının kendisini senkronize eder; `_slash_overflow` özel mantığı üst düzey komut varsayar (`main.py:450,513`). Grup altına gömmek kurtarma girişini bulanıklaştırır. |
| `sync_roles` | **NADIR** | Bakım eylemi; otomatik cache senkronu zaten var, elle çalıştırma istisnai. Aynı yetki kitlesi ve aynı bağlam (rol log şalteri) `setup` ile. |
| `setup` + 9 kategorisi (log, ticket, voice, level, form, suggestion, automod, forum, giveaway) | **NADIR** | Kurulum ayarı: bir kez yapılır, sonra nadiren değişir. Zaten tek panel girişi; kategori başına slash slotu açmak israf olurdu. |
| `help` | **NADIR / dokunma** | Zaten slot harcamıyor (prefix-only panel). Slash'a çevirmek +1 slot getirir, kazanç yok. |

SIK sınıfına giren komut bu alanda **yoktur** — bu bir eksiklik değil, sayımın sonucudur: kitle dar (bot sahibi)
veya iş kurulum/bakım niteliğinde; hiçbir girişte günlük-tekrar kanıtı bulunamadı.

## 3) Gruplama tasarımı ve slot hesabı

Discord sınırı: **100 global üst düzey slash + guild başına 22**. FINAL-3 kaydı (`f165c9f`): global sync 100 dolmuş,
22 komut guild kapsamına taşmış (2 sunucu), registry 243 satır. Taşma sırası cog yükleme sırasına bağlıdır
(`main.py:513` `_add_to_global_or_overflow`); bu alandaki 8 slotun boşalması global havuza doğrudan nefes aldırır.

Önerilen yapı:

```
/owner   (hybrid_group; cog_check bot sahibi korunur)
├── eco-give     target:<Member> amount:<int>        ← givemoney
├── eco-take     target:<Member> amount:<int>        ← takemoney
└── ban          target:<Member> system:<eco|bot> action:<ban|unban>
                                                     ← ecoban + ecounban + botban + botunban (4→1)

/sync   (olduğu gibi üst düzey kalır — bkz. §4)

/setup  (hybrid_command olur; kumiho_check("owner") korunur)
└── sync-roles   (parametresiz alt komut)               ← sync_roles
```

- `/owner ban`choice'ları: `system` (eco/bot) ve `action` (ban/unban) — 4 komutun gövdeleri zaten aynı
  `_resolve_user` + tablo yazımı deseninde; tek gövdeye iner.
- `/setup` parametresiz çağrılınca mevcut ana menü paneli açılır (davranış aynı); alt komut olarak yalnız `sync-roles`.
  9 setup kategorisi **alt komut yapılmaz** — panel içi dropdown zaten tek bakışta seçim sunuyor (bkz. §4).
- `help` dokunulmaz (0 slot).

**Slot hesabı:** önce **8** → sonra **3** (`/owner`, `/sync`, `/setup`) = **5 slot kazanımı** (bu alanın slotunun %62,5'i).
Setup bugün 0 slot harcadığı için net kazanç 5'tir (8→3); `/setup`'ın slash olması +1 olarak hesaba katıldı.

## 4) Her grup için tasarım kararı: parametre mi, panel/embed mi?

### `/owner` — doğrudan slash parametreleri (panel YOK)
Kullanıcı alt komutu seçer, parametreyi doldurur, biter. Gerekçe: (a) işler 1–2 parametreli eylem; panel (select →
buton → onay) her işi 3+ etkileşime çıkarır ve bot sahibinin hızlı düzeltme ihtiyacına ters. (b) Bugün `target` serbest
metin (`str`) + elle `_resolve_user` kullanılıyor ve **autocomplete yok** (grep: 0) — `Member` tipine geçiş Discord'un
yerel kullanıcı seçicisini verir, hem hızlanır hem `_resolve_user`'ın kullanıcı-adı eşleştirme yolu kaybolur (kabul edilen
fırsat maliyeti; ID/metion yolu seçicide zaten var). (c) `ban` alt komutundaki iki choice, dört ayrı girişi tek girişte
toplar ama yine parametre doldurma hızında kalır. Yetki uyarısı: gruba `kumiho_check("owner")` **eklenmemeli** —
o, guild adminine açar; mevcut `cog_check` bot-sahibi sınırı aynen korunmalı.

### `/setup` — panel/embed (mevcut davranış korunur)
Kullanıcı `/setup` çağırır → mevcut `SetupMainView` embed + dropdown paneli açılır; kategori seçimi panel içinde sürer.
Gerekçe: kurulum tek seferlik ve çok adımlı (kanal seç, rol seç, kaydet, hızlı kurulum); bunu 9 alt komuta bölmek
hem 9 ayrı çağrı yolu yaratır hem de hızlı-kurulum/sıfırla/kaydet buton desenini bozar. Örnekteki "nadir ayarlar tek
giriş altında" ilkesi burada zaten uygulanıyor — değişiklik yalnız girişin slash'a da açılması + `sync-roles`'un
aynı girişe eklenmesi. `sync-roles` panel açmaz: parametresiz alt komut doğrudan çalışır ve ilerleme embed'ini basar
(mevcut gövde korunur), çünkü o bir ayar değil tek-atımlık bakım eylemidir. Ayrıca `setup`'a da `sync_roles`'taki gibi
`default_permissions(administrator=True)` eklenmesi önerilir (bugün setup menüsü herkese görünür, panel
`_GuardedSetupView.interaction_check` engeller; tutarlılık için).

### `/sync` — dokunulmaz, panel de değil
Üst düzey standalone kalır. Gerekçe: bu komut ağacın kendisini günceller; grup altına gömülmesi ve `_slash_overflow`
geçici-kaldır/geri-ekle mantığıyla (`owner.py:368` civarı) çakışması, kurtarma anında en çok ihtiyaç duyulan girişin
bulunabilirliğini düşürür. Maliyeti 1 slot; kritikliği gerekçesiyle kabul edilir.

### `help` — değişiklik yok
Prefix-only etkileşimli panel kalır; slash'a taşımak slot (+1) harcar, kazanç üretmez. Kapsam kararıyla dokunulmadı.

## 5) Sonuç tablosu

| Ölçü | Önce | Sonra | Fark |
|---|---|---|---|
| Üst düzey slash slotu (bu alan) | 8 | 3 (`/owner`, `/sync`, `/setup`) | **−5** |
| Kanonik komut girişi (prefix+slash) | 10 | 6 üst giriş (`/owner` altındaki 3 + `/sync` + `/setup` + `help`) | −4 giriş |
| Alt komut | 0 | 4 (`eco-give`, `eco-take`, `ban`, `sync-roles`) | slot sayılmaz |
| Prefix-only giriş | 2 | 1 (`help`) | `setup` slash'a açıldı |

Geçiş notları (uygulama bu kartta yapılmadı — kararlar backlog'a):
- Prefix yolları değişir: `f.givemoney …` → `f.owner eco-give …`. Eski düz adları prefix'te alias kollamak
  slash slotu geri getirir (hybrid kayıt); kitle bot sahibiyle sınırlı olduğundan kırılma + help embed'inde yeni yol
  gösterme kabul edilebilir. Owner cog_check sınırı bozulmadan uygulanmalıdır.
- `_permission_key` (`core/checks.py:100`) kök komuta normalize eder: `/owner` tek panel şalteri olur,
  alt komut bazlı aç/kapat kaybolur. Owner komutları bot-sahibi kitlesinde olduğu için pratikte kayıp yok;
  `/setup sync-roles` için de aynı normalize geçerli.
- Bulgu: `setup.py:1592` `app` değeri ile `:1635` `form` koşulu uyumsuz — gruplama öncesi ayrıca düzeltilmeli
  (bu kart kapsamına yalnız not olarak girer).
- `target: str` → `Member` geçişinde `_resolve_user`'ın metin/ID yolları kontrol edilmeli; slash'ta seçici yeterli,
  prefix yolunda argümansız çağrı mevcut davranışla (usage embed) uyumlu tutulmalı.
