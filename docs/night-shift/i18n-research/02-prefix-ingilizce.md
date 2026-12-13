# I18N-2: Prefix komut adlarını İngilizce yapma araştırması

- **Kart:** t_c17ec5d9 (I18N-2) · **Tür:** doc-only araştırma, ürün kodu değişikliği yok
- **Anlık görüntü:** bu worktree'nin HEAD'i `ec321a4`; yöntem aşağıda §1 — merge sonrası envanterin
  yeniden koşulması gerekir (özellikle GRUP dalında önerilen `/help` + `/tur` bu ağaçta henüz yok).
- **Tasarım başkenti (bağlayıcı):** tüm komut adları (prefix + slash) **İngilizce** kalacak;
  açıklamalar ve bot yanıtları kullanıcının dilinde olacak. Dil zinciri: kullanıcı tercihi
  (`/language`) > sunucu varsayılanı > İngilizce.

## 0. Özet / hüküm

1. Toplam **299 komut tanımı** tarandı. Birincil adı Türkçe olan yalnızca **23 tanım** (+ 2 slash grup adı
   = 25 ad yüzeyi) var; kalanı zaten İngilizce. Sorun "tüm prefix'ler Türkçe" değil, **5 dosyaya
   sıkışmış bir Türkçe adlı yönetim komutları kümesi**.
2. Türkçe adların **8'i hybrid** (prefix+slash aynı ad — tek rename her iki yüzeyi düzeltir),
   **3'ü prefix-only kısayol**, **12'si slash-only** (asıl kırılgan grup: slash'te alias kavramı yok).
3. **Zero-breaking, slash rename için teknik olarak imkânsızdır:** Discord app-command adı değişince
   eski ad sync sonrası kaybolur, redirect/alias yoktur. Prefix tarafı alias ile sorunsuz korunabilir.
   Öneri: prefix alias'ları **süresiz/uzun dönem** kalsın (maliyeti ~0), slash tek seferde taşınsın
   ve duyurulsun (§5).
4. En gizli risk ad değil **DB anahtarı**: `command_permissions.command_name` kök komutun
   `qualified_name`'iyle yazılıyor (`core/checks.py:100-110` `_permission_key`). Kök rename =
   mevcut yetki satırları sessizce yetim kalır. Başlangıçta idempotent bir old→new taşıma şart (§4).
5. "Ad İngilizce, açıklama/yanıt kişinin dili" ayrımı doğru yöndür; zararı esas olarak
   **Türkçe-only yönetici kullanıcının** keşfedilebilirliğindedir ve admin komutlarına yoğunlaşır.
   Günlük kullanıcı komutları (economy/fun/leveling) zaten İngilizce ad taşır, orada zarar yoktur (§6).

## 1. Yöntem (yeniden üretilebilir)

`Commands/**/*.py` AST ile tarandı; `command/group/hybrid_command/hybrid_group` öznitelikli her
dekoratör için etkin ad (`name=` yoksa fonksiyon adı), `aliases=` ve nitelikli dekoratör
(`commands.hybrid_command`, `yetki_group.command`, `app_commands.command`, …) çıkarıldı.
Türkçe sınıflaması elle sözlükle yapıldı (yalnız `ğüşöçıİ` karakteri yetmez: `ticket`, `kick`,
`bal` gibi yanlış pozitifler ayıklandı). Ek olarak: `app_commands.Group(name=...)` atamaları,
`core/checks.py` yetki anahtarı, `main.py` registry yeniden kurulumu ve `MyHelp` alias gösterimi
koddan doğrulandı. Tam envanter Ek A'da.

Dekoratör dağılımı (299): `hybrid_command` 69 · `hybrid_group` 9 · `commands.command` 43 ·
`commands.group` 4 · `app_commands.command` 43 · grup alt komutları 131.

## 2. Türkçe birincil adlar (23 tanım + 2 grup adı)

| # | Dosya | Mevcut ad | Yüzey | Önerilen İngilizce ad | Kaybolacak yetki anahtarı riski |
|---|---|---|---|---|---|
| 1 | `administration/permissions.py:22,24` | `yetki` (grup) + `yetki ekle` | slash-only | `permission add` | var (kök `yetki`) |
| 2 | `administration/permissions.py:64` | `yetki kaldir` | slash-only | `permission remove` | kökle aynı |
| 3 | `administration/permissions.py:95` | `yetki listele` | slash-only | `permission list` | kökle aynı |
| 4 | `administration/permissions.py:124` | `komut-kapat` | slash-only | `command-disable` | var (kökün kendisi) |
| 5 | `administration/permissions.py:147` | `komut-ac` | slash-only | `command-enable` | var |
| 6 | `administration/permissions.py:170,172` | `panel-yetki` (grup) + `panel-yetki ekle` | slash-only | `panel-permission add` | var (kök `panel-yetki`) |
| 7 | `administration/permissions.py:201` | `panel-yetki sil` | slash-only | `panel-permission remove` | kökle aynı |
| 8 | `administration/permissions.py:217` | `panel-yetki listele` | slash-only | `panel-permission list` | kökle aynı |
| 9 | `forms.py:684` | `form_olustur` | hybrid | `form_create` | var (kök) |
| 10 | `forms.py:822` | `form_sil` | hybrid | `form_delete` | var (kök) |
| 11 | `forms.py:852` | `form_mesaji_gonder` | hybrid | `form_send_message` | var (kök) |
| 12 | `forums.py:170` | `forum olustur` | hybrid grup altı | `forum create` | yok (kök `forum` İngilizce) |
| 13 | `forums.py:180` | `forum mesaj` | hybrid grup altı | `forum post` | yok |
| 14 | `forums.py:201` | `forum sil` | hybrid grup altı | `forum delete` | yok |
| 15 | `forums.py:214` | `forum_olustur` (prefix kısayolu, `with_app_command=False`) | prefix-only | `forum_create` | var (kök, prefix tarafı) |
| 16 | `forums.py:228` | `forum_mesaj` (kısayol) | prefix-only | `forum_post` (mevcut EN alias terfi eder) | var |
| 17 | `forums.py:242` | `forum_sil` (kısayol) | prefix-only | `forum_delete` | var |
| 18 | `fun.py:1246` | `rage ver` (slash grubu) | slash-only | `rage add` | yok (kök `rage`); ayrıca prefix paritesi eksik — bkz. §3 |
| 19 | `fun.py:1277` | `rage listele` | slash-only | `rage list` | yok |
| 20 | `fun.py:1309` | `rage sil` | slash-only | `rage remove` | yok |
| 21 | `fun.py:1349` | `rage ayarla` | slash-only | `rage set` | yok |
| 22 | `private_voice.py:460` | `oda-kurulum` (alias `oda`) | hybrid | `room-setup` | var (kök) |
| 23 | `suggestions.py:112` | `suggest gonder` | hybrid grup altı | `suggest send` | yok (kök `suggest`) |

Öneri gerekçeleri: alt komut fiilleri repodaki yerleşik İngilizce kümeye oturtuldu
(`add/remove/list/set/delete/create` — bkz. `automod whitelist`, `level reward_*`, `log/db` ağaçları).
`permission/panel-permission` tekil seçildi çünkü grup adları repoda tekil (`ticket`, `suggest`, `form`).
`command-disable/enable`, `komut-kapat/aç` çiftinin tireli yapısını ve alfabetik komşuluğunu korur.

### 2.1 Birincili İngilizce ama Türkçe alias taşıyanlar (12 alias, 10 tanım)

| Tanım | Türkçe alias | Not |
|---|---|---|
| `moderation.py:623` `slowmode` | `yavasmod` | EN alias `slow` da var |
| `forms.py:585` `form` | `basvuru` | EN alias `app` da var |
| `forums.py:220` `forum_create` (kısayol) | `forumkur` | EN alias `createforum` da var |
| `forums.py:248` `forum_delete` (kısayol) | `forumkapat` | EN alias `deleteforum` da var |
| `giveaways.py:154` `giveaway` | `cekilis` | EN alias `gway` da var |
| `leveling.py:1241` `leaderboard_voice` | `sestop`, `ses_top`, `ses_rank` | 3 Türkçe alias |
| `private_voice.py:460` `oda-kurulum` | `oda` | birincil de Türkçe (§2 #22) |
| `role_sync.py:34` `sync_roles` | `rol_senkronize` | EN alias `rolesync` da var |
| `suggestions.py:80` `suggest` | `oneri` | |
| `tickets.py:613` `ticket` | `bilet` | |

### 2.2 Kapsam dışı ama aynı release'e yazılmaya aday parametre adları

Slash parametre adları kullanıcıya görünür; Türkçe olanlar: `forms` (`baslik`, `form_turu`,
`hedef_kanal`, `hedef_roller`, `yayin_kanali`, `soru_1..5`), `forums` (`isim`, `baslik`, `icerik`),
`permissions` (`komut_adi`, `rol`, `hedef`, `seviye`). Öneri: `title`, `form_type`, `target_channel`,
`target_roles`, `publish_channel`, `question_1..5`, `name`, `content`, `command_name`, `role`,
`target`, `level`. Parametre rename'i prefix'te (çoğu pozisyonel/`keyword-only` metin) davranışı
bozmaz; slash'te sync ile birlikte değişir. Komut adından ayrı kart konusu — burada sadece işaretli.

## 3. Slash/prefix parite tablosu (Türkçe kümeyle sınırlı)

| İş | Prefix bugün | Slash bugün | Parite durumu |
|---|---|---|---|
| form oluştur/sil/gönder | `f.form_olustur` vb. (hybrid) | `/form_olustur` vb. | tam, adlar TR |
| forum aç/post/sil | `f.forum olustur` **ve** `f.forum_olustur` kısayolu | `/forum olustur` | tam ama **çift prefix yolu** var |
| yetki/panel-yetki/komut-kapat-aç | yok (`permissions.py` tamamen slash) | TR adlar | slash-only |
| rage ver | **yok** (prefix `rage` grup gövdesi + `list/remove/set`) | `/rage ver` | **asimetri: slash'te var, prefix'te yok** |
| rage listele/sil/ayarla | `f.rage list/remove/set` | TR adlar | aynı iş, iki dil — en düzeltilebilir çelişki |
| oda kurulumu | `f.oda-kurulum`/`f.oda` | `/oda-kurulum` | tam, ad TR |
| suggest gönder | `f.suggest gonder` | `/suggest gonder` | tam, alt ad TR |

Ek notlar:

- **`rage add` parite borcu:** `/rage ver`'in prefix karşılığı olan `rage_group` gövdesi zaten
  "puan ekle" işini grup komutu olarak yapıyor (`fun.py:359-383`). Rename sırasında prefix'e
  `rage add` alt komutu eklenirse parite tamamlanır; yapılmazsa EN adla bile asimetri sürer.
- **Forum kısayolları:** `forum_olustur/mesaj/sil` üç prefix kısayolu, `with_app_command=False` ile
  bilinçli korunmuş geriye-uyumluluk yolları (`forums.py:23-25`). İngilizceleştirirken seçenek:
  (a) birincili EN yap + TR alias bırak (önerilen, §5), (b) kısayolları tamamen kaldırıp
  `f.forum create`'e yönlendir. (b) slot değil ama alışkanlık kırar; ayrı karar, bu kartın önerisi (a).
- **Form yapısal fırsat (kapsam dışı, işaret):** `form` grubu bugün hybrid grup; üç form komutu
  üst-düzey ayrı komut. `form create/delete/send-message` alt komutuna çevirmek 4 slotu 1'e indirir.
  GRUP-5G'deki slot hesabıyla birlikte kararlaştırılmalı; bu kart sadece ad diline bakar.

## 4. Gizli kırılma yüzeyleri (ad değişince sessizce bozulanlar)

1. **`command_permissions` yetimi (en kritik).** Anahtar = kök `qualified_name`
   (`core/checks.py:100-110`), satırlar `permissions.py:56/136` UPSERT'leriyle yazılır.
   Kök rename listesi: `yetki→permission`, `panel-yetki→panel-permission`, `komut-kapat→command-disable`,
   `komut-ac→command-enable`, `form_olustur→form_create`, `form_sil→form_delete`,
   `form_mesaji_gonder→form_send_message`, `oda-kurulum→room-setup`, `forum_olustur/forum_mesaj/forum_sil→…`.
   Taşıma yapılmazsa: eski satır yetim, yeni ad varsayılan erişime düşer (kilit açma veya kilitlenme
   yönünde sessiz yetki değişimi). Alt-komut rename'leri (örn. `forum olustur→create`) kök anahtarı
   etkilemez — risksiz katman budur.
2. **Registry kendini iyileştirir:** `main.py:686` açılışta `DELETE FROM bot_commands_registry`
   + `walk_commands()` ile yeniden yazar; rename sonrası panel listesi kendiliğinden güncellenir.
   Ama panelde eski adla kayıtlı ekran/sekmeler (varsa) ve dokümantasyon linkleri elle düzeltilir.
3. **`komut_adi` argümanı string'dir:** `yetki ekle`/`komut-kapat` kullanıcının yazdığı adı
   `bot.get_command()` + `tree.get_commands(name=…)` ile arar (`permissions.py:33-40` deseni).
   Prefix alias'lar `get_command`'da çözülür; **slash tarafında eski TR ad bulunamaz**.
   Çözüm: argümanda küçük bir kanonikleştirme sözlüğü (old→new) — rename kartının parçası olmalı.
4. **Hardcoded kullanım metinleri:** embed alanları ve docstring'ler eski adı basar:
   `forms.py:608-610` (`/form_olustur` alanları), `forms.py:723,747,767,775,830,872`,
   `forums.py:38,163-165,176,223`, `private_voice.py:468,477` (footer `/oda-kurulum`),
   `moderation` footprint'i (`footer="Kumiho • /<komut>"` deseni).
5. **Web API rotasıyla karıştırma:** `/api/settings/oda-kurulum/{guild_id}` (`web/api/main.py:592,639,1483`)
   Discord komutu **değildir**; komut rename'i bu rotayı değiştirmez, değiştirmemelidir de (HTTP API
   kırılması ayrı breaking-change konusudur). Aynı şekilde DB şema/tablo adları kapsam dışı.
6. **100 global slash limiti:** yeniden adlandırma slot sayısını değiştirmez; ama "eski slash adını
   bir süre çift kaydet" seçeneği (§5B) slot ister — o seçenek seçilirse önce ağaç sayımı şart.

## 5. Geçiş planı ve alias süresi (zero-breaking ile çelişkinin çözümü)

### İlke

Zero-breaking bu projede tarihsel olarak "prefix yolu korunur" demekti (slash göçü hybrid deseni).
Bu ilke **prefix'te aynen korunabilir, slash'te korunamaz** — farkı kabul edip katmanlara ayır:

- **Prefix katmanı:** eski TR ad `aliases=`'e alınır → `f.oda`, `f.form_olustur`, `f.forum sil`… sonsuza
  dek (veya en az 12 ay + ayrı kaldırma kartı) çalışmaya devam eder. Maliyet: sıfır slot, sıfır risk;
  bedel: help'te alias satırı görünür (`main.py:402,432` alias'ları listeler) — kabul edilebilir,
  hatta keşif yardımıdır.
- **Slash katmanı:** Discord'da alias yok. İki seçenek:

  - **A (önerilen) — Tek seferde taşı:** yeni EN ad sync ile gelir, eski TR slash kaybolur.
    Kullanıcı slash'ı zaten autocomplete menüsünden seçer; kas hafızası prefix'teki kadar değildir.
    Duyuru help/tur + changelog ile yapılır.
  - **B — Çift kayıt penceresi:** eski+ yeni slash aynı anda ~1 ay durur. 12 slash-only TR tanım için
    ~12 ek slot; 100 limiti sayımı şart, guild-scope'a taşıma gerekebilir. Bedel/değer oranı düşük.

### Alias süresi önerisi

| Katman | Karar |
|---|---|
| Prefix TR alias'lar (yeni düşürülen birinciller + mevcut §2.1'dekiler) | **Süresiz bırak, 12 ayda gözden geçir.** Kaldırma ancak kullanım telemetrisiyle (aşağıda) ve ayrı major duyuruyla. |
| Slash eski adlar | Alias yok; A seçeneğinde anında düşer. B seçilirse pencere = 1 release (~1 ay), sonra tek ad. |
| `f.forum_*` kısayolları | Adları EN olur, TR alias kalır; kısayolun kendisine dokunulmaz (ayrı karar, §3). |

**Telemetri önerisi:** kaldırma kararı veri olmadan verilmesin. `on_command` kancasında hangi
alias'ın kullanıldığı sayacı (günlük/haftalık, kullanıcı başına değil olay sayacı) tutulursa
"TR alias hâlâ kullanılıyor mu" sorusu ölçülebilir olur. Bu, rename kartının küçük bir parçasıdır.

### Fazlar (her faz ayrı kart/dilim olabilir)

0. **Harita kilidi:** bu belge + §2 tablosu old→new kanonik sözlüğün tek kaynağı olur.
1. **DB taşıma + kanonikleştirici:** açılışta idempotent `command_permissions` old→new UPDATE'i
   (kök rename listesi §4.1) ve `komut_adi` argümanında old→new çözümleme. Test: eski satır → yeni ad.
2. **Hybrid grup altı rename'leri (risksiz katman):** `forum create/post/delete`, `suggest send`,
   `rage list/remove/set` + prefix'e `rage add` paritesi. Kök anahtar etkilenmez.
3. **Hybrid kök rename'leri:** `form_create/delete/send_message`, `room-setup`; TR adlar alias'a.
   Aynı dilimde hardcoded kullanım metinleri (§4.4) güncellenir.
4. **Prefix kısayol rename'leri:** `forum_create/post/delete` (TR alias korunur).
5. **Slash-only rename'leri (son ve duyurulu faz):** `permission*`, `panel-permission*`,
   `command-disable/enable`, `rage add` slash tarafı. Seçenek A ile tek sync.
6. **Duyuru yüzeyi:** `/help` (MyHelp otomatik listeler; GRUP-6G'deki `/help` slash'ı gelirse
   aynı liste), `/tur` metinleri (GRUP-6G), embed footer'ları, `web/docs` mdx
   (`yetki-yonetimi` vb.), dashboard komut yönetimi sayfası, changelog. Eski alias prefix'te
   kullanıldığında bir kez ephemeral ipucu: "Bu komutun yeni adı: `f.room-setup`" (oturum başına 1).

## 6. "Ad İngilizce, açıklama/yanıt kişinin dili" ayrımının fayda/zarar tartısı

### Faydalar

- **Tek öğrenme yüzeyi:** prefix ve slash aynı adı söyler; dokümantasyon, support cevabı ve
  muscle-memory tek listeye bakar. Bugün `rage sil` vs `f.rage remove` gibi iki dilli aynı iş,
  kullanıcıya "hangisi doğru" sorusu üretiyor.
- **i18n maliyeti adlara bulaşmaz:** çeviri yalnızca `description`/yanıt metinlerine uygulanır;
  komut adı değişmeden dil değiştirilebilir. Discord'un kendi slash UI'ı da (autocomplete)
  EN ad + lokalize açıklama desenini varsayar.
- **Küresel keşfedilebilirlik:** çok dilli sunucularda EN ad ortak paydaydır; TR ad, TR olmayan
  üyeye tamamen opak (`komut-kapat` ne demek?). Mevcut kullanıcının çoğu komutu zaten EN
  (`/balance`, `/daily`, `/rank`) — parite artar, istisna azalır.
- **Doküman/panel tarafı:** registry ve dashboard zaten ad üzerinden çalışır; EN tek kanonik ad,
  çeviri tablosu gerektirmez.

### Zararlar

- **Türkçe-only yönetici keşfi düşer:** etkilenen 23 adın neredeyse tamamı admin/owner komutu
  (`yetki`, `form oluştur`, `oda kurulum`). Causal zarar burada yoğunlaşır; mitigation: prefix
  alias'ları (typed kullanım korunur), slash autocomplete (menüden seçim dil engelini kaldırır),
  açıklamaların TR kalması (işlev anlatımı ana dilde).
- **Kas hafızası / eski alışkanlık:** `f.oda-kurulum` yazan admin ilk günlerde hata alır —
  prefix alias sayesinde doğru cevabı yine alır; slash'ta `/oda-kurulum` kaybolur, `/room-` yazmak
  autocomplete'te bulunur. Kalıcı zarar düşük, geçiş şoku orta.
- **Destek yükü (geçici):** "komut çalışmıyor" iletileri ilk release'te artar; §5 faz-6 ipucu ve
  duyuru bunu bastırır.
- **Tutarlılık kaybı riski:** adlar EN ama açıklamalar TR iken fiil kökü karışıklığı olabilir
  (`/permission add` açıklaması "yetki verir" — kullanıcı adın anlamını açıklamadan öğrenir).
  Bu, çeviri kalitesiyle yönetilir; adın TR olması da aynı sorunu ters yönde üretirdi.

### Reddedilen alternatif: `name_localizations`

Discord app-command'ları `name_localizations` ile kullanıcının dilinde görünen ad taşıyabilir
(kanonik ad EN kalır). Tasarım başkenti "adlar İngilizce" dediği için v1'de **kapsam dışı**;
ama ileride TR kullanıcı baskısı artarsa en ucuz rahatlatma budur (slot maliyeti yok, sync ile gelir).
Prefix tarafında karşılığı yoktur — pariteyi yeniden bozar, o yüzden ancak slash keşif sorunu
ölçülürse gündeme alınmalı.

## 7. Karar bekleyen noktalar (bu kart karar vermez, sıralar)

1. Slash-only fazda seçenek A (tek seferde) mi B (çift kayıt) mi? Öneri: A.
2. `f.forum_*` kısayolları EN adla yaşamaya devam mı, `f.forum create`'e tamamen yönlendirilsin mi?
3. Form komutları `form create/delete/send-message` alt komutuna çevrilsin mi (4→1 slot)? GRUP-5G ile ortak.
4. Parametre adları (§2.2) aynı release'te mi, ayrı mı?
5. Prefix alias kullanım sayacı (§5 telemetri) eklensin mi — alias kaldırma kararının ön şartı.

---

## Ek A: Tam envanter (299 tanım, dosya bazında)

Tür kodları: **H** hybrid, **P** prefix-only, **S** slash-only, **G** grup/alt-komut (ebeveyne bağlı).
Kalın yazılanlar birincil adı Türkçe olanlar (§2).

- `Commands/administration/db_settings.py` (34, hepsi P/G): `db`, `db text delete/edit`, `db voice join/switch/stream`,
  `db mod role/channel/msg`, `db server update/emoji/role/perm`, `db warn add/remove`, `db ticket create/close`,
  `db app create/accept/reject`, `db invite create/use`, `db role add/remove`, `dblog`
- `Commands/administration/moderation.py` (22, H): `kick, ban, unban, softban, timeout, untimeout, purge,
  slowmode(yavasmod), warn, warns, clearwarn, vmute, vunmute, vdeafen, vundeafen, vdisconnect, vmove,
  create_channel, delete_channel, nuke, modlogs, modpanel`
- `Commands/administration/permissions.py` (8 tanım + 2 `app_commands.Group`, hepsi S):
  **yetki ekle/kaldir/listele**, **komut-kapat**, **komut-ac**, **panel-yetki ekle/sil/listele**
- `Commands/administration/settings.py` (34, hepsi P/G): `log` altında `db` ağacıyla aynı alt adlar
  (`set`, `text delete/edit`, `voice join/switch/stream`, `mod role/channel/msg`, `server update/emoji/role/perm`,
  `warn add/remove`, `ticket create/close`, `app create/accept/reject`, `invite create/use`, `role add/remove`)
- `Commands/administration/setup.py` (1, P): `setup`
- `Commands/automod.py` (8): `automod` (H grup) altında `antilink, antispam, antiprofanity, antizalgo`
  + `whitelist add/remove`
- `Commands/economy.py` (36, H + 2 G): `balance, deposit, withdraw, daily, work, beg, fish, hunt, mine, shop,
  buy, sell, inventory, use, slots, gamble, roulette, blackjack, highlow, crime, scratch, rob, pay, marry,
  divorce, profile, leaderboard, cooldowns`; gruplar `perk color/title`, `farm plant/water/status/harvest`
- `Commands/forms.py` (4, H): `form(basvuru)`, **form_olustur**, **form_sil**, **form_mesaji_gonder**
- `Commands/forums.py` (7, H): `forum` altında **olustur/mesaj/sil**; kısayollar **forum_olustur(forumkur),
  forum_mesaj, forum_sil(forumkapat)**
- `Commands/fun.py` (78): prefix `8ball, say, joke, mock, love, rage(list/remove/set), howgay, howaustic, iq,
  meme, cat, dog, coinflip, roll, rps, choose, fact, trivia, slap, hug, pat, kiss, cuddle, bite, punch, poke,
  lick, boop, tickle, wave, highfive, cry, laugh, blush, yeet, dance` (P veya H-dışı `commands.command`);
  slash ikizleri (S): aynı liste app_commands + `rage ver/listele/sil/ayarla` (**TR**)
- `Commands/giveaways.py` (5, H grup altı): `giveaway(cekilis) start/end/reroll/list`
- `Commands/leveling.py` (22): `rank, rankpanel, level reward_add/reward_remove/reward_list,
  multiplier_add/remove/list, ignore_add/remove, channel set/remove, xp_rate set, rank_bg, rank_color,
  add, remove; leaderboard_xp, leaderboard_voice(sestop/ses_top/ses_rank)`
- `Commands/nsfw.py` (9): `nsfw bdsm/hentai/feet/rule34` (P) + slash ikizleri (S)
- `Commands/owner.py` (7, H): `givemoney, takemoney, ecoban, ecounban, botban, botunban, sync`
- `Commands/private_voice.py` (1, H): **oda-kurulum** (alias `oda`)
- `Commands/role_sync.py` (1, H): `sync_roles` (alias `rol_senkronize`)
- `Commands/suggestions.py` (6): `suggest(oneri)` (H grup) altında **gonder**, `channel, approve, deny, consider`
- `Commands/tickets.py` (4, H grup altı): `ticket(bilet) setup/add/remove`
- `Commands/utils.py` (12): `ping, owners, banner, avatar, about, userinfo` (P) + slash ikizleri (S)

## Ek B: Kaynak kanıtı

- Envanter sayımı: AST taraması, 299 tanım (yöntem §1); dosya kırılımı Ek A ile mutabık (toplam 299).
- `_permission_key` kök-anahtar semantiği: `core/checks.py:100-110`; tüketim `:56,121,136`.
- Registry açılışta tam yeniden yazılır: `main.py:686-701` (`DELETE` + `walk_commands`).
- `MyHelp` alias gösterir: `main.py:399-402` (grup), `:429-432` (komut).
- Forum kısayolları `with_app_command=False`: `Commands/forums.py:214,233,248` civarı; gerekçe `:23-25`.
- Rage prefix/slash asimetrisi: `fun.py:359` (prefix grup gövdesi puan ekler) vs `fun.py:1244-1353` (slash `ver`).
- Hardcoded eski-ad metinleri: `forms.py:608-610,723,747,767,775,830,872`; `forums.py:38,163-165`;
  `private_voice.py:468,477`.
- Dil/i18n altyapısı bu ağaçta yok: `locale/language/i18n` taraması `Commands/core/main` altında
  komut-dil zinciri bulamadı (yalnızca alakasız `language=` API parametreleri) — §5 fazları
  I18N-1'in dil zinciri kararının üstüne oturur.

*Son: 2026-12-12 · doc-only; ürün kodu, test ve DB değişikliği yok; push/deploy yok.*
