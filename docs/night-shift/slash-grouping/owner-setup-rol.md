# GRUP-6 — Owner + Setup + Rol slash gruplama önerisi

Kapsam: `Commands/owner.py`, `Commands/administration/setup.py`, `Commands/role_sync.py`, `Commands/onboarding.py` (`tur`), `main.py` (owner/misc + `MyHelp`).
Tür: araştırma + öneri. **Ürün kodu değişmedi.**

> **REVİZYON (GRUP-6G, t_3490abe5):** yardım kararı değişti — `/help` slash olarak eklenecek (+1 slot,
> mevcut `MyHelp` paneline bağlanır) ve `Commands/onboarding.py`'deki `tur` komutunun slash karşılığı
> `/tur` eklenecek (+1 slot; `f.tur` prefix yolu kalır). Nihai slot hesabı **8 → 5** (`/owner`, `/sync`,
> `/setup`, `/help`, `/tur`); bkz. §3–§6. İlk önerideki 8 → 3 hesabı bu iki eklemeyle geçersizleşmiştir.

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
| 10 | `help` | `main.py:250` (`MyHelp`, :493'te kayıtlı) | `f.help` | **yok → `/help` eklenecek (REVİZE)** | `h` | — | bilgi (panel açar) | herkese açık |
| 11 | `tur` | `Commands/onboarding.py:34` (main) | `f.tur` | **yok → `/tur` eklenecek** | `yardim-panel`, `rehber`, `baslangic` | — | bilgi (panel açar) | herkese açık; cooldown 1/10 sn (kullanıcı) |

\* `Owner` cog'unun `cog_check`'i (`owner.py:60`): yalnız `OWNER_ID` / `EXTRA_ADMIN_IDS` env listesindeki
bot sahipleri. Guild admin'i / sunucu sahibi bu coga giremez.

**Toplamlar (açık):**
- Kanonik komut girişi: **11** (owner 7 + role_sync 1 + setup 1 + help 1 + tur 1)
- Üst düzey slash slotu işgal eden (bugün): **8** (1–8 numaralar; hepsi `hybrid_command`/hybrid yol)
- Prefix-only (slot harcamayan, bugün): **3** (`setup`, `help`, `tur`)
- Alt komut: **0** (kapsamda grup/subcommand yok)
- Alias adı: **13** (`givemoney` 2 + `sync_roles` 2 + `tur` 3 dahil) → prefix ile çağrılabilen toplam ad: 11 kanonik + 13 alias = **24**

`tur` notu (kod değişikliği yapılmadı, yalnız nihai plana alındı): `Commands/onboarding.py` docstring'i
"Yeni slash komutu eklenmez (100 global slash limiti…)" der; GRUP-6G kararı bu satırı REVİZE eder —
`/tur` slash karşılığı eklenir, mevcut `HelpTourView` paneli aynen kullanılır ve `f.tur` prefix yolu kalır.
Dosya bu çalışma ağacının eski HEAD'inde yoktur; envanter `main` üzerinden sayılmıştır.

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
4. **Cooldown: ilk dört dosyada 0; `tur`'da var.** `owner.py`/`setup.py`/`role_sync.py`/`main.py`'de `cooldown`
   dekoratörü yok (grep boş; `main.py`'deki 2 eşleşme hata işleme metni). Buna karşılık `tur`
   (`Commands/onboarding.py:37`) 1/10 sn kullanıcı cooldown'ına sahiptir — nihai planda aynen sürer.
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
| `help` | **NADIR → REVİZE: `/help` eklenecek** | İlk öneride "slot harcamaması yeterli, dokunma" denmişti; **GRUP-6G kararı bunu REVİZE eder**: `/help` slash'ı mevcut `MyHelp` etkileşimli paneline bağlanır (+1 slot). Yeni panel yazılmaz, `f.help` prefix yolu sürer; gerekçe §4'te. |
| `tur` | **NADIR → `/tur` eklenecek** | Yeni üye turu paneli; kullanım sayacı yok, sınıf yapısal. `/tur` slash'ı `Commands/onboarding.py`'deki mevcut `HelpTourView`'e bağlanır (+1 slot); `f.tur` prefix + cooldown (1/10 sn) kalır. |

SIK sınıfına giren komut bu alanda **yoktur** — bu bir eksiklik değil, sayımın sonucudur: kitle dar (bot sahibi)
veya iş kurulum/bakım niteliğinde; hiçbir girişte günlük-tekrar kanıtı bulunamadı.

## 3) Gruplama tasarımı ve slot hesabı

Discord sınırı: **100 global üst düzey slash + guild başına 22**. FINAL-3 kaydı (`f165c9f`): global sync 100 dolmuş,
22 komut guild kapsamına taşmış (2 sunucu), registry 243 satır. Taşma sırası cog yükleme sırasına bağlıdır
(`main.py:513` `_add_to_global_or_overflow`); bu alandaki slot değişimi global havuza doğrudan yansır —
nihai planda net −3 slot (aşağıda), `/help` + `/tur` eklemeleri bu kazancın 2 slotunu geri alır.

Önerilen yapı (nihai):

```
/owner   (hybrid_group; cog_check bot sahibi korunur)
├── eco-give     target:<Member> amount:<int>        ← givemoney
├── eco-take     target:<Member> amount:<int>        ← takemoney
└── ban          target:<Member> system:<eco|bot> action:<ban|unban>
                                                     ← ecoban + ecounban + botban + botunban (4→1)

/sync   (olduğu gibi üst düzey kalır — bkz. §4)

/setup  (hybrid_command olur; kumiho_check("owner") korunur)
└── sync-roles   (parametresiz alt komut)               ← sync_roles

/help   (REVİZE: mevcut MyHelp paneline bağlı slash; f.help prefix kalır)        ← help (+1 slot)
/tur    (mevcut HelpTourView paneline bağlı slash; f.tur prefix kalır)           ← tur (+1 slot)
```

- `/owner ban`choice'ları: `system` (eco/bot) ve `action` (ban/unban) — 4 komutun gövdeleri zaten aynı
  `_resolve_user` + tablo yazımı deseninde; tek gövdeye iner.
- `/setup` parametresiz çağrılınca mevcut ana menü paneli açılır (davranış aynı); alt komut olarak yalnız `sync-roles`.
  9 setup kategorisi **alt komut yapılmaz** — panel içi dropdown zaten tek bakışta seçim sunuyor (bkz. §4).
- `/help` ve `/tur`, parametresiz çağrıda mevcut panelleri (`MyHelp` / `HelpTourView`) açar; yeni gövde/panel yok.
  `help`'in prefix yolu `f.help` aynen sürer, `tur`'un `f.tur` yolu + cooldown'ı aynen sürer.

**Slot hesabı (nihai):** önce **8** → sonra **5** (`/owner`, `/sync`, `/setup`, `/help`, `/tur`) = **3 slot
kazanımı** (bu alanın slotunun %37,5'i). İlk önerideki 8 → 3 (−5) hesabı, GRUP-6G'nin `/help` (+1) ve
`/tur` (+1) eklemeleriyle revize edilmiştir; net kazanç 5 değil **3**'tür. `/setup`'ın slash olması ilk
hesapta olduğu gibi +1 olarak katılır (setup bugün 0 slot harcıyordu).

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

### `help` — REVİZE: `/help` slash, mevcut `MyHelp` paneline bağlanır
İlk öneri "değişiklik yok" demişti; **GRUP-6G bu kararı REVİZE eder**: `/help` slash olarak eklenir (+1 slot)
ve mevcut etkileşimli yardım panelini (`MyHelp`, `main.py:250`) açar — yeni panel/gövde yazılmaz.
`f.help` prefix yolu aynen kalır (ikisi de aynı paneli açar). Parametre kararı: parametresiz ana panel;
istenirse ileride opsiyonel komut-argümanı `command_callback`'ın mevcut `command` yoluna bağlanabilir —
bu kartta kapsam dışı, yalnız not.

### `tur` — `/tur` slash, mevcut `HelpTourView` paneline bağlanır (yeni)
`Commands/onboarding.py:34`'teki `tur` komutunun slash karşılığı eklenir (+1 slot). Panel/embed kararı:
mevcut butonlu tur (`HelpTourView`, `core/onboarding.py`) aynen kullanılır — kategori seçimi panel içinde
sürer, yanıtlar ephemeral/yalnız çağırana görünür kalır. `f.tur` prefix yolu ve cooldown (1/10 sn,
kullanıcı) aynen sürer; alias'lar (`yardim-panel`, `rehber`, `baslangic`) prefix'te kalır. Dosyanın
docstring'indeki "Yeni slash komutu eklenmez" satırı nihai planda REVİZE sayılır (kod bu kartta değişmedi).

## 5) Sonuç tablosu

| Ölçü | Önce | Sonra (nihai) | Fark |
|---|---|---|---|
| Üst düzey slash slotu (bu alan) | 8 | 5 (`/owner`, `/sync`, `/setup`, `/help`, `/tur`) | **−3** |
| Kanonik komut girişi (prefix+slash) | 11 | 7 üst giriş (`/owner` altındaki 3 + `/sync` + `/setup` + `/help` + `/tur`) | −4 giriş |
| Alt komut | 0 | 4 (`eco-give`, `eco-take`, `ban`, `sync-roles`) | slot sayılmaz |
| Prefix-only giriş | 3 (`setup`, `help`, `tur`) | 0 (`setup`/`help`/`tur` slash'a açılır; prefix yolları sürer) | −3 |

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
- `/help` eklemesi: slash gövdesi `MyHelp` panelini açar; `f.help` prefix yolu ve `h` alias'ı sürer.
  `MyHelp`'in `help_command` kaydı (`main.py:493`) ile çakışma uygulama anında doğrulanmalı.
- `/tur` eklemesi: slash gövdesi mevcut `HelpTourView`'i açar (ephemeral); `f.tur` prefix yolu, alias'ları
  ve cooldown'ı (1/10 sn) aynen sürer. `Commands/onboarding.py` docstring'indeki "Yeni slash eklenmez"
  satırı uygulama anında güncellenmeli.
- Global 100 sınırında +2 slot (`/help`, `/tur`): overflow sırası cog yükleme sırasına bağlı olduğundan
  `/sync`'in globalde kalması uygulama anında doğrulanmalı (§4 `/sync` kararı).

## 6) Nihai Plan özeti (GRUP-6G)

| Üst slash | İçerik | Kaynak | Panel mi parametre mi |
|---|---|---|---|
| `/owner` | `eco-give`, `eco-take`, `ban` alt komutları | `givemoney`, `takemoney`, `ecoban`/`ecounban`/`botban`/`botunban` | parametre (panel yok) |
| `/sync` | olduğu gibi | `sync` | dokunulmaz, üst düzey |
| `/setup` | parametresiz panel + `sync-roles` alt komutu | `setup` + `sync_roles` | panel (mevcut) + tek-atımlık alt komut |
| `/help` | REVİZE — yeni | `help` (`MyHelp`) | mevcut panel, `f.help` kalır |
| `/tur` | yeni | `tur` (`Commands/onboarding.py`) | mevcut `HelpTourView` paneli, `f.tur` kalır |

- Slot: **8 → 5** (`/owner`, `/sync`, `/setup`, `/help`, `/tur`), net **−3**. İlk önerideki 8 → 3 (−5)
  hesabı `/help` (+1) ve `/tur` (+1) eklemeleriyle REVİZE edilmiştir.
- Kanonik giriş: 11 → 7 üst giriş; alt komut 4; prefix-only 3 → 0 (prefix yolları `f.help`/`f.tur` dahil sürer,
  yalnız owner düz yolları `f.owner …` altına taşınır).
- Bu kart yalnız belge güncellemesidir; ürün kodu değişmedi, uygulama backlog'a aittir.
