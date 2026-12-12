# Komutlar (Commands/) — Geliştirici Kılavuzu

**Tarih:** 2026-12-11 12:36 (Asia/Istanbul)

> Kapsam: `Commands/` altındaki tüm cog'lar — birincil (`economy`, `leveling`, `fun`, `nsfw`, `utils`, `owner`, `role_sync`, `automod`, `tickets`, `forms`, `private_voice`, `giveaways`, `suggestions`, `forums`) ve `Commands/administration/` alt paketi (`moderation`, `permissions`, `settings`, `db_settings`, `setup`, `__init__`). Her iddia koddan doğrulanmıştır ve `dosya:satır` referansıyla verilmiştir. Kod değiştirilmemiştir; bu dosya tek çıktır.

## 1. Mimari özet

- **Yükleme:** `main.py`'deki `load_cogs()` önce `BASE_DIR / "Commands"` altındaki `_` ile başlamayan her `.py` dosyasını `Commands.<modül>` uzantısı olarak yükler; `moderation` adı legacy çakışma nedeniyle atlanır (`main.py:487-505`, atlama satırı `main.py:494`). Sonra `Commands/administration/` altındaki dosyalar `Commands.administration.<modül>` olarak yüklenir (`main.py:508-518`). Bir uzantı yüklenemezse hata loglanır ve diğer cog'ların yüklenmesi sürer (`main.py:504-505`, `main.py:517-518`).
- **Prefix ve bot sınıfı:** Bot, `command_prefix="f."` ile `KumihoBot(commands.Bot)` sınıfındandır (`main.py:440-445`, `main.py:474-481`).
- **Kalıcı görünümler:** Bot yeniden başladıktan sonra da çalışması gereken buton görünümleri `setup_hook` içinde `add_view` ile kaydedilir: ticket görünümleri (`main.py:449-455`), özel ses görünümleri (`main.py:457-463`) ve form görünümleri + dinamik öğeler (`main.py:465-471`). Bu yüzden bu dosyalardaki `View` sınıflarının `custom_id` değerleri değişirse eski mesajlardaki butonlar çalışmaz.
- **Yetki modeli (özet):** Çoğu komut `core.checks` içindeki `kumiho_check(...)` / `kumiho_app_check(...)` denetleyicileriyle işaretlenir (tanımlar `core/checks.py:100` ve `core/checks.py:112`). `public` herkes, `owner` yalnızca yetkili rol/sahip için varsayılan erişimdir; ayrıntı her dosyada komut satırında verilir. Sunucu bazlı özelleştirme (`yetki`, `panel-yetki`, `komut-kapat`/`komut-ac`) `Commands/administration/permissions.py` içindedir (Bölüm 6).
- **Veri katmanı:** Cog'lar kalıcı veriyi çoğunlukla `bot.db` (SQLite) üzerinden okur/yazar; bazıları JSON kullanır (`automod`, Bölüm 12; `giveaways`/`suggestions` yardımcıları, Bölüm 11). Her dosyanın kendi bölümünde hangi tabloları/dosyaları kullandığı ayrı ayrı yazılmıştır.
- **Kurulum sihirbazı:** `f.setup` komutu (`Commands/administration/setup.py:1511`) panelleri açar; her özellik modülü kendi `*SetupView` sınıfını buradan çağırır (örn. ticket: `Commands/tickets.py:552`, form: `Commands/forms.py:574`, automod: `Commands/automod.py:229`). Sabit `custom_id`'li butonlar bot yeniden başlasa bile çalışır.

### Dosya haritası

| Dosya | Satır | Ana sınıf(lar) | Bölüm |
|---|---|---|---|
| `Commands/economy.py` | 1489 | Economy | 3 |
| `Commands/leveling.py` | 1441 | Leveling, LeaderboardView, RankConfirmView, RankColorModal, RankRewardModal, RankXpModal, RankPanelView | 4 |
| `Commands/fun.py` | 1023 | Fun, FunMemberSelectView | 5 |
| `Commands/administration/moderation.py` | 1202 | Moderation, ModConfirmView, ModPanelView, modal sınıfları | 6 |
| `Commands/administration/permissions.py` | 215 | Permissions | 6 |
| `Commands/administration/setup.py` | 1523 | SetupSystem ve tüm *SetupView sınıfları | 7 |
| `Commands/administration/settings.py` | 216 | Settings | 7 |
| `Commands/administration/db_settings.py` | 322 | DBSettings | 7 |
| `Commands/administration/__init__.py` | 6 | (öğe yok — yalnızca paket docstring'i) | 7 / 13 |
| `Commands/tickets.py` | 682 | Tickets, TicketOpenView, TicketCloseView, TicketConfirmCloseView, TicketReasonModal | 8 |
| `Commands/forms.py` | 815 | FormsCog, DynamicFormModal, AdminReviewView, DynamicFormTriggerButton, DynamicFormRoleSelect | 9 |
| `Commands/private_voice.py` | 773 | PrivateVoice, PrivateVoiceView, AdminVoicePanelView | 10 |
| `Commands/giveaways.py` | 295 | Giveaways | 11.1 |
| `Commands/suggestions.py` | 210 | Suggestions | 11.2 |
| `Commands/forums.py` | 102 | Forums | 11.3 |
| `Commands/automod.py` | 369 | AutoMod | 12.1 |
| `Commands/utils.py` | 319 | Utils | 12.2 |
| `Commands/owner.py` | 219 | Owner | 13.1 |
| `Commands/nsfw.py` | 84 | Nsfw | 13.2 |
| `Commands/role_sync.py` | 70 | RoleSync | 13.3 |

Toplam 20 dosya, 11.375 satır.

### Okuma düzeni

Her dosya bölümü şu sırayı izler: amaç → mimari rol → sınıf/fonksiyon tablosu → her komutun amacı, kullanımı (örnek), parametreleri, denetim/cooldown, akışı ve dönüşü → görüş/olay dinleyiciler → riskler. Komut örneklerinde `f.` öneki kullanılır (`main.py:477`).

## 2. Genel veri akışı şeması

```
Komut çağrısı (Discord mesajı, "f." öneki — main.py:477)
        │
        ▼
discord.py komut çözümleme → cog komutu
        │
        ├── kumiho_check / kumiho_app_check (core/checks.py:100,112)
        │     reddedilirse: cog_command_error / bot hata işleyicisi
        ├── cooldown (varsa) ve bot_has_permissions / has_permissions
        ▼
Komut gövdesi (Commands/<dosya>.py:<satır>)
        │
        ├── bot.db (SQLite): fetchone/fetchall/execute → tablo güncelle
        ├── JSON dosyası (automod/giveaways/suggestions yardımcıları)
        ├── Discord API: mesaj/embed/kanal/rol/ses işlemleri
        └── View/Modal: etkileşim → callback → aynı adımlar
        ▼
Kullanıcıya yanıt (embed/mesaj) + gerekiyorsa log kanalına kayıt
        │
        └── Uzun ömürlü işler: tasks.loop döngüleri
              (economy cooldown'ları DB'de, leveling ses süresi,
               private_voice boş oda temizliği, tickets/forms,
               giveaways bitiş denetimi, automod spam temizliği)
```

Olay akışı (buton/modal/slash):

```
setup komutu (administration/setup.py:1511) → *SetupView → DB ayarı kaydet
        │
Kullanıcı panel mesajındaki butona tıklar (custom_id)
        │
setup_hook'ta kayıtlı View (main.py:446-471) → callback
        │
Modal açılır / select sorulur → on_submit → DB + Discord güncellemesi
```

> Ayrıntı her modülün kendi bölümündedir (economy §3, leveling §4, otomasyonlar §11-13).

## İçindekiler

3. Ekonomi
4. Seviye / XP
5. Eğlence
6. Moderasyon ve yetkilendirme
7. Yönetim kurulumu ve log ayarları
8. Destek biletleri
9. Formlar ve başvurular
10. Özel ses odaları
11. Çekilişler, öneriler ve forumlar
12. AutoMod ve genel yardımcılar
13. Sahip komutları, NSFW ve rol senkronizasyonu
14. Sık yapılan değişiklikler için adım adım rehber
15. Bilinen riskler (özet)
16. Kapsama ve doğrulama notu

---


---

### Ekonomi — `Commands/economy.py`

> Kapsam: Bu parça yalnızca `Commands/economy.py` dosyasını belgeler. Satır referansları `Commands/economy.py:<satır>` biçimindedir. Dosya dışındaki `bot.db` şeması, `core.checks.kumiho_check` tanımı ve bot prefix'i bu dosyada tanımlı değildir; o yüzden bu parçada o davranışlar hakkında çıkarım yapılmaz (`Commands/economy.py:15`, `Commands/economy.py:131-133`).

#### Mimari rol

- Bu modül, SQLite destekli kapsamlı bir Discord ekonomi sistemidir; dosya başlığı veri katmanını `economy` (cüzdan, banka, cooldown'lar, padlock), `inventory` (envanter kalemleri) ve `economy_extras` (evlilik, çiftçilik, özel başlık, master_crown zamanlayıcısı) olarak tanımlar (`Commands/economy.py:2-12`).
- Aynı başlık, JSON dosyası kullanılmadığını ve tüm erişimin `bot.db` üzerinden yapıldığını söyler (`Commands/economy.py:12`).
- Tek sınıf `Economy(commands.Cog)`'dur; kategori adı ve emojisi sınıf niteliklerinde `Gelişim ve Ekonomi` / `💰` olarak verilip `__init__` içinde tekrar atanır (`Commands/economy.py:102-114`).
- Modülün yükleme noktası `setup(bot)` fonksiyonudur ve `Economy(bot)` cog'unu ekler (`Commands/economy.py:1488-1489`).
- `bot.db` erişimi `db` property'si üzerinden tek merkezden yapılır: `return self.bot.db` (`Commands/economy.py:131-133`).
- Her komut çağrısı, yazar bazında bir `asyncio.Lock` ile serileştirilir: `cog_before_invoke` kilidi alır, `cog_after_invoke` kilidi serbest bırakır (`Commands/economy.py:114`, `Commands/economy.py:117-129`).
- Tüm komutlar çağrılmadan önce `cog_check` çalışır ve `eco_bans` tablosunda satırı olan kullanıcıyı kalıcı yasak mesajıyla reddeder (`Commands/economy.py:204-212`).
- Komut hataları `cog_command_error` içinde karşılanır: `CommandOnCooldown` özel mesaj üretir, diğer hatalar loglanıp genel hata mesajı gönderilir (`Commands/economy.py:214-219`).
- Ayrıca bir `on_message` listener'ı vardır; `master_crown` eşyasına sahip kullanıcının 3 saatlik (10800 sn) sessizliğinin ardından övgü mesajı atar (`Commands/economy.py:223-254`).
- Dosyadaki izole sözlükler: `SHOP_ITEMS` (satın alınabilir 15 eşya, `Commands/economy.py:28-44`), `NON_STACKABLE` (üst üste binemeyen 8 eşya, `Commands/economy.py:46-49`), `SELLABLE_ITEMS` (satılabilir 32 eşya, `Commands/economy.py:51-83`), `CROP_GROW_TIMES` (buğday 300 sn, havuç 600 sn, kavun 1200 sn, `Commands/economy.py:85`).

#### DB tabloları ve başvurulan sütunlar

Şema bu dosyada tanımlanmaz; aşağıdaki sütunlar yalnızca bu dosyadaki SQL cümlelerinden okunur:

| Tablo | Sütunlar (dosyadan okunan) | Referans |
|---|---|---|
| `economy` | `user_id`, `guild_id`, `wallet`, `bank`, `daily_cooldown`, `work_cooldown`, `fish_cooldown`, `hunt_cooldown`, `mine_cooldown`, `rob_cooldown`, `padlock_active` | `Commands/economy.py:139-142`, `Commands/economy.py:152-155`, `Commands/economy.py:353-354`, `Commands/economy.py:401-402`, `Commands/economy.py:444-445`, `Commands/economy.py:503-505`, `Commands/economy.py:537-539`, `Commands/economy.py:572-574`, `Commands/economy.py:698-700`, `Commands/economy.py:1131-1133` |
| `economy_extras` | `user_id`, `guild_id`, `custom_title_text`, `last_message_time`, `married_to`, `farm_crop`, `farm_time`, `farm_watered` | `Commands/economy.py:144-148`, `Commands/economy.py:159-162`, `Commands/economy.py:251-254`, `Commands/economy.py:308-311`, `Commands/economy.py:1232-1239`, `Commands/economy.py:1382-1387`, `Commands/economy.py:1401-1404`, `Commands/economy.py:1446-1451` |
| `inventory` | `user_id`, `guild_id`, `item_id`, `quantity` (birincil çakışma anahtarı olarak `(user_id, guild_id, item_id)` kullanılır) | `Commands/economy.py:164-183`, `Commands/economy.py:187-192` |
| `eco_bans` | `user_id` (yalnızca varlığı sorgulanır) | `Commands/economy.py:205-208` |

#### Yardımcı katman: her sınıf/fonksiyon

Toplam 63 fonksiyon tanımı vardır (57 üst düzey/metot + 6 iç içe fonksiyon); aşağıda hepsi kapsanmıştır. "Kim çağırır" sütununda yalnızca bu dosyada görünen çağıranlar listelenir; dosya dışı çağıranlar için dosya başlığındaki `Fun.trivia` örneği gibi notlar ayrıca belirtilir (`Commands/economy.py:194-195`).

| Fonksiyon | Ne yapar / parametreler / dönüş | Kim çağırır | Ref |
|---|---|---|---|
| `_fmt_cd(seconds: float) -> str` | Süreyi `h/m/s` parçalarına böler; saat varsa `Xh Ym Zs`, dakika/saat varsa `Ym Zs`, yoksa `Zs` döndürür | `daily`, `work`, `fish`, `hunt`, `mine`, `rob`, `cooldowns` komutları | `Commands/economy.py:90-99` |
| `Economy.__init__(bot: commands.Bot) -> None` | Kategori/emoji atar, `self.bot` ve boş `_locks` sözlüğünü başlatır | `setup` | `Commands/economy.py:110-114` |
| `_get_lock(user_id: int) -> asyncio.Lock` | Kullanıcı için yoksa yeni `asyncio.Lock` oluşturup sözlüğe kaydeder, kilidi döndürür | `cog_before_invoke`, `cog_after_invoke` | `Commands/economy.py:117-120` |
| `cog_before_invoke(ctx) -> None` | Her cog komutundan önce yazar kilidini `acquire` eder | discord.py cog yaşam döngüsü | `Commands/economy.py:122-124` |
| `cog_after_invoke(ctx) -> None` | Kilit kilitli ise `release` eder | discord.py cog yaşam döngüsü | `Commands/economy.py:126-129` |
| `db` (property) | `self.bot.db` döndürür; dönüş tipi bu dosyada belirtilmez | Sınıf içi tüm DB yardımcıları ve komutlar | `Commands/economy.py:131-133` |
| `_ensure_economy(guild_id, user_id) -> None` | `economy` satırını `INSERT OR IGNORE` ile yoksa varsayılan haliyle oluşturur; ID'ler `str(...)` ile yazılır | `get_economy`, `add_wallet` | `Commands/economy.py:137-142` |
| `_ensure_extras(guild_id, user_id) -> None` | `economy_extras` satırını `INSERT OR IGNORE` ile yoksa oluşturur | `get_extras`, `perk_title` | `Commands/economy.py:144-148` |
| `get_economy(guild_id, user_id)` | Önce `_ensure_economy`, sonra `SELECT * FROM economy WHERE user_id=? AND guild_id=?` satırını döndürür | Çoğu ekonomi komutu (`balance`, `daily`, `fish`, …) | `Commands/economy.py:150-155` |
| `get_extras(guild_id, user_id)` | Önce `_ensure_extras`, sonra `economy_extras` satırını döndürür | `balance`, `profile`, `marry`, `divorce`, farm komutları, `on_message`, `perk_title` | `Commands/economy.py:157-162` |
| `get_inventory(guild_id, user_id) -> dict[str, int]` | `inventory` satırlarından `quantity > 0` olanları `{item_id: quantity}` sözlüğü olarak döndürür | Neredeyse tüm eşya kullanan komutlar ve `on_message` | `Commands/economy.py:164-169` |
| `set_inventory_item(guild_id, user_id, item_id, quantity) -> None` | `quantity <= 0` ise satırı siler; değilse `INSERT ... ON CONFLICT ... DO UPDATE SET quantity=excluded.quantity` ile mutlak miktarı yazar | `buy`, `fish`, `hunt`, `mine`, `use`, `farm_plant`, `farm_harvest`, `marry` | `Commands/economy.py:171-183` |
| `add_inventory_item(guild_id, user_id, item_id, amount=1) -> None` | `amount <= 0` ise hiçbir şey yapmaz; değilse çakışmada miktarı artıran upsert yapar | `buy` (yığınlanabilir eşyalar için) | `Commands/economy.py:185-192` |
| `add_wallet(guild_id, user_id, amount) -> None` | `_ensure_economy` sonrası `wallet = wallet + amount` güncellemesi yapar; docstring'i diğer cog'ların (örn. `Fun.trivia`) coin ödüllendirmesi için "public helper" olduğunu söyler | `beg`, `sell`, `use` (scratch_card yolu), `blackjack`, `highlow`, `crime`, `scratch`, `rob`, `pay` | `Commands/economy.py:194-200` |
| `cog_check(ctx) -> bool` | `eco_bans`'ta yazar satırı varsa yasak mesajı gönderip `False`, yoksa `True` döndürür | discord.py cog yaşam döngüsü (her komut öncesi) | `Commands/economy.py:204-212` |
| `cog_command_error(ctx, error) -> None` | `CommandOnCooldown` ise kalan süreyi söyler; değilse `log.exception` ile loglar ve genel hata mesajı gönderir | discord.py cog yaşam döngüsü | `Commands/economy.py:214-219` |
| `on_message(message) -> None` (listener) | Bot/DM mesajlarını yoksayar; `master_crown` yoksa döner; `last_message_time` üzerinden ≥10800 sn geçtiyse rastgele övgüyü `message.reply` ile gönderir (hatayı yutar); her durumda `last_message_time`'ı günceller | discord.py `Cog.listener` event'i | `Commands/economy.py:223-254` |
| `_parse_int(value: str) -> int \| None` (static) | `int(value)` dener; `ValueError`/`TypeError`'da `None` döndürür (negatif/sıfır reddi çağırana bırakılmıştır) | `deposit`, `withdraw`, `sell`, kumar komutları | `Commands/economy.py:1456-1461` |
| `_weighted_choice(items) -> tuple[str, str]` (static) | `[0,1)` yuvarlamalı rastgele sayıyı kümülatif ağırlıklarla karşılaştırır; ilk eşleşen `(key, name)` çiftini, hiçbiri eşleşmezse ilk elemanı döndürür | `fish`, `hunt`, `mine` | `Commands/economy.py:1463-1472` |
| `_scratch_roll() -> tuple[int, str]` (static) | Küme şanslarına göre `(payout, mesaj)`: %30 → 0; %40 → 100–500; %25 → 800–2000; %5 → 5000 jackpot | `use` (scratch_card), `scratch` | `Commands/economy.py:1474-1485` |
| `setup(bot: commands.Bot) -> None` | `await bot.add_cog(Economy(bot))` yapar | discord.py extension yükleyici | `Commands/economy.py:1488-1489` |

##### İç içe fonksiyonlar

| Fonksiyon | Ne yapar | Kapsam | Ref |
|---|---|---|---|
| `make_deck()` | 4 takım × 13 değerden 52 kartlık desteyi üretir | `blackjack` gövdesi | `Commands/economy.py:901-902` |
| `get_value(hand)` | El değerini hesaplar; J/Q/K=10, A=11 (toplam >21 ise A'ları 10'ar düşürür) | `blackjack` gövdesi | `Commands/economy.py:904-915` |
| `fmt(hand, hide=False)` | Eli `` `[ val suit ]` `` biçiminde birleştirir; `hide=True` ise ilk kartı gizler | `blackjack` gövdesi | `Commands/economy.py:917-920` |
| `check(m)` (blackjack) | Mesaj yazarı+kanalı eşleşiyor ve içerik `hit/h/stand/s` ise `True` | `blackjack` `wait_for` filtresi | `Commands/economy.py:940-942` |
| `check(m)` (highlow) | Mesaj yazarı+kanalı eşleşiyor ve içerik `higher/h/lower/l` ise `True` | `highlow` `wait_for` filtresi | `Commands/economy.py:1022-1024` |
| `check(m)` (marry) | Mesaj yazarı hedef üye, kanal aynı ve içerik `yes/no/evet/hayır` ise `True` | `marry` `wait_for` filtresi | `Commands/economy.py:1225-1227` |

#### Yetki modeli

- `@kumiho_check("public")` dekoratörü, `core.checks`'ten import edilir ve çoğu komutta ikinci dekoratör olarak bulunur (`Commands/economy.py:15`, örn. `Commands/economy.py:317-318`). Bu dosyada dekoratörün iç davranışı tanımlı değildir; burada yalnızca varlığı raporlanır.
- `perk` grubu ve alt komutlarında (`perk`, `perk color`, `perk title`) `@kumiho_check` **bulunmaz** (`Commands/economy.py:258-268`, `Commands/economy.py:297-298`).
- `farm` grubu ve alt komutlarında (`farm`, `farm plant`, `farm water`, `farm status`, `farm harvest`) da `@kumiho_check` **bulunmaz** (`Commands/economy.py:1354-1366`, `Commands/economy.py:1390-1391`, `Commands/economy.py:1407-1408`, `Commands/economy.py:1430-1431`).
- Buna karşılık `cog_check` tüm cog komutlarını kapsadığı için bu komutlarda da eco-ban denetimi geçerlidir (`Commands/economy.py:204-212`); `on_message` listener'ı ise `cog_check` yolundan geçmez (`Commands/economy.py:223-225`).

#### Komutlar

Kullanım biçimleri, komut gövdelerindeki `Usage:` mesajlarından ve dekoratör adlarından alınmıştır. Birkaç komutun docstring'i yanlış/eksik kullanım gösterir; örn. `perk_color` docstring'i `` f.color [parametreler] `` derken gerçek komut `perk color`'dır (`Commands/economy.py:267-271`), `perk_title` docstring'i `` f.title `` der (`Commands/economy.py:297-301`), farm alt komutlarının docstring'leri `f.plant`/`f.water`/`f.status`/`f.harvest` der (`Commands/economy.py:1366-1367`, `Commands/economy.py:1391-1392`, `Commands/economy.py:1408-1409`, `Commands/economy.py:1431-1432`). Bu parçada otorite olarak dekoratör adları alınmıştır.

##### Perk grubu

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `perk` (group, `invoke_without_command=True`; fonksiyon: `perk_group`) | Parametresiz; iki alt komutu listeler | Yardım metni gönderir | `@kumiho_check` yok | — | — | — (`Commands/economy.py:258-265`) |
| `perk color` | `perk color <hex>`; `color_hex: str = None` | Eşya sahipliği (`chat_color`) → botun altındaki ilk rol → hex parse → `target_role.edit(color=...)` | `@kumiho_check` yok | `inventory` okuma | — | Hex yoksa kullanım; perk yoksa ret; rol bulunamazsa ret; geçersiz hex (`ValueError`) mesajı; `discord.Forbidden` mesajı (`Commands/economy.py:267-295`) |
| `perk title` | `perk title <text>`; `text: str = None` (kalan metnin tamamı) | Eşya sahipliği (`custom_title`) → `_ensure_extras` → `custom_title_text` güncellemesi, metin 50 karakterle sınırlı | `@kumiho_check` yok | `inventory` okuma, `economy_extras` yazma | Metin `text[:50]` kesilir | Metin yoksa kullanım; perk yoksa ret (`Commands/economy.py:297-312`) |

##### Bakiye / banka

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `balance` (alias `bal`, `wallet`) | `balance [@user]`; `member: discord.Member = None` (yoksa yazar) | `get_economy` + `get_extras`; wallet/bank/toplam embed'i; `custom_title_text` varsa başlığa eklenir | `@kumiho_check("public")` | `economy`, `economy_extras` okuma | — | Bu gövdede hata dalı yok; üye/cooldown sütunu yoksa `cog_command_error`'a düşer (`Commands/economy.py:315-334`) |
| `deposit` (alias `dep`) | `deposit <amount\|all>`; `amount: str = None` | `all` ise tüm wallet, değilse `_parse_int`; koşullu `wallet-=dep, bank+=dep` güncellemesi | `@kumiho_check("public")` | `economy` okuma/yazma | — | Parametre yok/geçersiz sayı/`dep <= 0`/`rowcount == 0` (yetersiz wallet) mesajları (`Commands/economy.py:335-359`) |
| `withdraw` (alias `with`) | `withdraw <amount\|all>`; `amount: str = None` | `all` ise tüm bank, değilse `_parse_int`; koşullu `bank-=amt, wallet+=amt` güncellemesi | `@kumiho_check("public")` | `economy` okuma/yazma | — | `deposit` ile aynı kalıp: kullanım/geçersiz/`amt <= 0`/yetersiz bank (`Commands/economy.py:360-384`) |

##### Gelir komutları

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `daily` | `daily`; parametre yok | `daily_cooldown` gelecekteyse kalan süreyi söyler; değilse 500–1000 rastgele ödül ekler ve cooldown'ı `now + 86400` yapar | `@kumiho_check("public")` | `economy` okuma/yazma | 24 saat (DB epoch sütunu) | Cooldown dolmamışsa `_fmt_cd(cd-now)` mesajı (`Commands/economy.py:387-409`) |
| `work` | `work`; parametre yok | Cooldown kontrolü → 7 işten biri + aralık içi ödeme → `lucky_gem` ile ×1.25, `bank_card` ile ×1.15 (sıralı, `int()` kesmeli) → cooldown `now + 1800` | `@kumiho_check("public")` | `economy`, `inventory` | 30 dakika (DB epoch sütunu) | Cooldown mesajı (`Commands/economy.py:410-452`) |
| `beg` | `beg`; parametre yok | %60 olasılıkla 15–80 coin (`add_wallet`), değilse flay mesajı | `@kumiho_check("public")` | `economy` (add_wallet üzerinden) | `@commands.cooldown(1, 30.0, BucketType.user)` | Discord cooldown'ı `cog_command_error` ile bildirilir (`Commands/economy.py:453-476`, `Commands/economy.py:214-216`) |

##### Toplama (gathering)

| Komut | Kullanım / gereksinim | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `fish` | `fish`; `fishing_rod > 0` | Ağırlıklı seçim (junk %15, common %55, salmon %22, golden_bass %8) → envantere +1 → `fish_cooldown = now + 120` | `@kumiho_check("public")` | `inventory`, `economy` | 120 sn (DB) | Çubuk yoksa satın alma yönlendirmesi; cooldown mesajı (`Commands/economy.py:479-512`) |
| `hunt` | `hunt`; `hunting_rifle > 0` | Ağırlıklı seçim (rabbit %50, deer %30, wild_boar %17, golden_dragon %3) → envantere +1 → `hunt_cooldown = now + 180` | `@kumiho_check("public")` | `inventory`, `economy` | 180 sn (DB) | Tüfek yoksa yönlendirme; cooldown mesajı (`Commands/economy.py:513-546`) |
| `mine` | `mine`; `pickaxe > 0` | Ağırlıklı seçim (coal %45, iron %30, gold %15, diamond %8, emerald %2) → envantere +1 → `mine_cooldown = now + 180` | `@kumiho_check("public")` | `inventory`, `economy` | 180 sn (DB) | Kazma yoksa yönlendirme; cooldown mesajı (`Commands/economy.py:547-581`) |

##### Dükkân / envanter

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `shop` (alias `store`) | `shop`; parametre yok | `SHOP_ITEMS` sözlüğünün tamamını fiyat/arama-ID ile embed'e yazar | `@kumiho_check("public")` | — (yalnızca sabit sözlük) | — | Hata dalı yok (`Commands/economy.py:584-601`) |
| `buy` | `buy <item_id>`; `item_id: str = None` | `SHOP_ITEMS` üyeliği → `NON_STACKABLE` sahiplik kontrolü → koşullu wallet düşümü (`wallet >= price`) → envanter: yığınlanamazsa mutlak 1, değilse +1 | `@kumiho_check("public")` | `economy`, `inventory` | Yığınlanamaz eşyada sahiplik limiti 1 | Geçersiz ID; zaten sahip olma; wallet yetersiz (`rowcount == 0`) (`Commands/economy.py:602-630`) |
| `sell` | `sell <item_id> [amount\|all]`; `amount: str = "1"` | Sahiplik → miktar parse (`all` = sahip olunanın tamamı) → koşullu envanter düşümü (`quantity >= qty`) → `add_wallet(value × qty)` | `@kumiho_check("public")` | `inventory`, `economy` | Satış miktarı sahip olunanla sınırlı | Geçersiz ID'de kullanım; sahip olmama; geçersiz miktar; koşullu düşüm `rowcount == 0` ise Türkçe yetersiz-miktar mesajı (`Commands/economy.py:631-660`) |
| `inventory` (alias `inv`) | `inventory [@user]`; `member = None` ise yazar | Envanteri `SELLABLE_ITEMS`'ta bulunanlarla listeler; yalnızca `SELLABLE_ITEMS`'ta olan eşyalar gösterilir | `@kumiho_check("public")` | `inventory` okuma | — | Boş envanterde `*Backpack is empty!*` (`Commands/economy.py:661-681`) |
| `use` | `use <item_id>`; `item_id: str = None` | Sahiplik → `padlock`: aktif değilse `padlock_active=1` + envanterden 1 düş; `scratch_card`: envanterden 1 düş + `_scratch_roll` + `add_wallet`; diğerleri reddedilir | `@kumiho_check("public")` | `inventory`, `economy` | `padlock` zaten aktifse ikinci kullanım engellenir | Parametre yok; sahip olmama; padlock zaten aktif; desteklenmeyen eşya mesajı (`Commands/economy.py:682-711`) |

##### Kumar

Ortak kalıp: bahis `wallet >= bet` koşullu düşümüyle önce çekilir; sonuç animasyonu (`sleep` + mesaj düzenleme) sonrasında kazanç eklenir. `slots`, `gamble`, `roulette`, `blackjack`, `highlow` hepsinde `@commands.cooldown(1, 5.0, BucketType.user)` vardır.

| Komut | Kullanım / parametreler | Akış / ödeme | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `slots` | `slots <bet\|all>` | Bahis düşümü → 0.7 sn animasyon ×3 adım → 3 makara; 3'lü: 👑 ×5, 💎 ×4, diğer ×3; ikili eşleşme ×1.5; `clover` varsa kazanç ×1.10; `lucky_gem` varsa sembol havuzu genişler (💎/👑 ikişer) | `@kumiho_check("public")` | `economy`, `inventory` | 5 sn | Bahis yok/geçersiz/yetersiz (`rowcount == 0`) (`Commands/economy.py:714-777`) |
| `gamble` (alias `cfg`) | `gamble <heads\|tails> <bet\|all>` | Bahis düşümü → 1.0 sn → yazı/tura; doğru tahminde `bet × 2` eklenir | `@kumiho_check("public")` | `economy` | 5 sn | Seçim/bahis yok; geçersiz seçim; geçersiz/yetersiz bahis (`Commands/economy.py:778-823`) |
| `roulette` | `roulette <red\|black\|green\|0-36> <bet\|all>` | Bahis düşümü → 1.0 sn → `0-36` yuvarlama; 0=green, çift=black, tek=red; renk tutarsa green ×3 / diğer ×2, sayı tutarsa ×35 | `@kumiho_check("public")` | `economy` | 5 sn | Bahis yoksa kullanım; geçersiz/yetersiz bahis. `bet_on` değer aralığı doğrulanmaz; eşleşmeyen tahmin her zaman kayıp sayılır (`Commands/economy.py:824-875`) |
| `blackjack` (alias `bj`) | `blackjack <bet\|all>` | Bahis düşümü → deste karıştırma → oyuncu 21 ise anında sonuç (bayide de 21 ise iade, değilse ×2.5); değilse `hit/stand` döngüsü (30 sn `wait_for`); aşma (bust) kaybı; dealer 17'ye kadar çeker; kazanç ×2, beraberlikte iade | `@kumiho_check("public")` | `economy` (düşüm + `add_wallet`) | 5 sn; hamle başına 30 sn zaman aşımı | Bahis yok/geçersiz/yetersiz; zaman aşımında oto-stand mesajı (`Commands/economy.py:876-993`) |
| `highlow` (alias `hl`) | `highlow <bet\|all>` | Bahis düşümü → başlangıç sayısı 10–90 → `higher/lower` cevabı (20 sn `wait_for`) → eşit olmayan yeni sayı 1–100; doğru tahminde ×2 | `@kumiho_check("public")` | `economy` | 5 sn; tahmin için 20 sn zaman aşımında iade | Bahis yok/geçersiz/yetersiz; zaman aşımında bahis iade edilir (`Commands/economy.py:994-1046`) |
| `crime` | `crime`; parametre yok | 4 suçtan biri; %60 başarıda aralık içi ödeme (`lucky_gem` ×1.25, `bank_card` ×1.15); başarısızlıkta `min(wallet, 200-600)` ceza | `@kumiho_check("public")` | `economy`, `inventory`, add_wallet | `@commands.cooldown(1, 2700, BucketType.user)` (45 dk) | Hata dalı yok; ceza koşulsuz `UPDATE` ile düşülür (`Commands/economy.py:1047-1086`) |
| `scratch` | `scratch`; parametre yok | Envanterde `scratch_card` yoksa 200 coin düşmeyi dener (`wallet >= 200`); varsa düşüm yapmadan `_scratch_roll` sonucunu ekler | `@kumiho_check("public")` | `inventory`, `economy` | 5 sn | Kart da 200 coin de yoksa ret mesajı (`Commands/economy.py:1087-1104`) |

##### Soygun / transfer

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `rob` (alias `steal`) | `rob @user`; `member: discord.Member = None` | Hedef kontrolleri → yazar ve hedef wallet ≥100 → yazarın `rob_cooldown`'ı kontrol edilip `now + 600` yazılır → hedefte `padlock_active` ise kalkan söner, yazara 100–500 ceza (hedefe ödenir); değilse %50 başarıda hedef wallet'ın %10–40'ı (en az 50) çalınır, başarısızlıkta yazar wallet'ının %10'u (en az 100) ceza olarak hedefe ödenir | `@kumiho_check("public")` | `economy` (her iki kullanıcı) | Discord 10 sn + DB 600 sn | Hedef yok/kendisi/bot; cooldown; yazar/hedef <100 coin; padlock yolu; koşullu düşüm başarısızsa "cepler boştu" mesajı (`Commands/economy.py:1107-1173`) |
| `pay` (alias `give`) | `pay @user <amount>`; `amount: int = None` | Hedef kontrolleri → koşullu wallet düşümü → hedefe `add_wallet(amount)` | `@kumiho_check("public")` | `economy` | 5 sn | Hedef/miktar yok veya `amount <= 0`; kendine ödeme; bota ödeme; yetersiz bakiye (`Commands/economy.py:1174-1195`) |

##### Evlilik

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `marry` | `marry @user`; `member = None` | Hedef geçerli mi → iki taraf da evli değil mi → yazarın `ring` sahipliği → hedefe 30 sn `wait_for` ile `yes/no/evet/hayır` sorulur; kabulde iki `economy_extras.married_to` karşılıklı yazılır ve yazarın yüzüğü 1 azaltılır | `@kumiho_check("public")` | `economy_extras`, `inventory` | Teklif cevabı için 30 sn | Hedef yok/geçersiz; iki taraf için evlilik durumu; yüzük yok; red mesajı; zaman aşımı ("expired") (`Commands/economy.py:1198-1245`) |
| `divorce` | `divorce`; parametre yok | `married_to` yoksa ret; varsa yazardan ve partnerden `married_to=NULL` yazar; partner guild'de yoksa ID gösterir | `@kumiho_check("public")` | `economy_extras` | — | Evli olmama mesajı (`Commands/economy.py:1246-1265`) |

##### Profil / sıralama / cooldown görünümü

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `profile` (alias `prof`) | `profile [@user]`; `member = None` ise yazar | Wallet/bank/net worth, ilişki durumu (partner mention veya tek), kalkan durumu; envanter `SELLABLE_ITEMS` filtresiyle listelenir | `@kumiho_check("public")` | `economy`, `economy_extras`, `inventory` | — | Hata dalı yok (`Commands/economy.py:1268-1300`) |
| `leaderboard` (alias `lb`, `richest`) | `leaderboard`; parametre yok | `ORDER BY (wallet+bank) DESC LIMIT 10` sorgusu; üye bulunamazsa ham ID gösterilir | `@kumiho_check("public")` | `economy` okuma | 5 sn; ilk 10 satır | Kayıt yoksa "No economy profiles" mesajı (`Commands/economy.py:1301-1323`) |
| `cooldowns` (alias `cd`) | `cooldowns`; parametre yok | 6 DB cooldown sütununu (daily, work, fish, hunt, mine, rob) kalan süre veya "Ready!" olarak listeler | `@kumiho_check("public")` | `economy` okuma | 5 sn | Hata dalı yok (`Commands/economy.py:1324-1350`) |

##### Çiftlik grubu (`farm`)

| Komut | Kullanım / parametreler | Akış | İzin | DB | Cooldown/limit | Hata yolları |
|---|---|---|---|---|---|---|
| `farm` (group, `invoke_without_command=True`; fonksiyon: `farm_group`) | Parametresiz | Dört alt komutu listeler | `@kumiho_check` yok | — | — | — (`Commands/economy.py:1354-1363`) |
| `farm plant` | `farm plant <wheat\|carrot\|melon>`; `crop: str = None` | Ürün `CROP_GROW_TIMES`'ta mı → arsa boş mu → tohum (`<crop>_seeds`) sahipliği → tohum 1 azaltılır, `farm_crop/farm_time/farm_watered=0` yazılır | `@kumiho_check` yok | `economy_extras`, `inventory` | Arsada tek ürün (`farm_crop` doluysa ekim engellenir) | Geçersiz ürün; arsa dolu; tohum yok (`Commands/economy.py:1365-1388`) |
| `farm water` | `farm water`; parametre yok | Ürün var mı + sulanmamış mı → `farm_time -= grow_needed // 2`, `farm_watered=1` | `@kumiho_check` yok | `economy_extras` | Döngü başına tek sulama | Ürün yok; zaten sulanmış (`Commands/economy.py:1390-1405`) |
| `farm status` (fonksiyon: `farm_status`) | `farm status`; parametre yok | Geçen süre ≥ büyüme süresi ise "Fully Grown"; değilse kalan süreyi `Xm Ys` ve sulama durumunu gösterir | `@kumiho_check` yok | `economy_extras` | — | Arsa boşsa ekim yönlendirmesi (`Commands/economy.py:1407-1428`) |
| `farm harvest` | `farm harvest`; parametre yok | Ürün var mı + tam büyümüş mü → envantere 1 ürün, arsa alanları sıfırlanır | `@kumiho_check` yok | `economy_extras`, `inventory` | Büyüme süresi `CROP_GROW_TIMES` (300/600/1200 sn) | Ürün yok; henüz büyümedi – kalan süre mesajı (`Commands/economy.py:1430-1452`) |

#### Cooldown ve limit özeti

| Tür | Komutlar | Süre / limit | Ref |
|---|---|---|---|
| Discord `@commands.cooldown(1, …, BucketType.user)` | `beg` 30 sn | `Commands/economy.py:456` |
| Discord cooldown | `slots`, `gamble`, `roulette`, `blackjack`, `highlow`, `scratch`, `pay`, `leaderboard`, `cooldowns` 5 sn | `Commands/economy.py:717`, `Commands/economy.py:781`, `Commands/economy.py:827`, `Commands/economy.py:879`, `Commands/economy.py:997`, `Commands/economy.py:1090`, `Commands/economy.py:1177`, `Commands/economy.py:1304`, `Commands/economy.py:1327` |
| Discord cooldown | `rob` 10 sn | `Commands/economy.py:1110` |
| Discord cooldown | `crime` 2700 sn (45 dk) | `Commands/economy.py:1050` |
| DB epoch sütunu | `daily` 86400 sn (24 saat) | `Commands/economy.py:401-402` |
| DB epoch sütunu | `work` 1800 sn (30 dk) | `Commands/economy.py:444-445` |
| DB epoch sütunu | `fish` 120 sn, `hunt` 180 sn, `mine` 180 sn | `Commands/economy.py:503-505`, `Commands/economy.py:537-539`, `Commands/economy.py:572-574` |
| DB epoch sütunu | `rob` 600 sn | `Commands/economy.py:1131-1133` |
| Etkileşim zaman aşımı | `blackjack` hamle 30 sn, `highlow` tahmin 20 sn, `marry` cevap 30 sn | `Commands/economy.py:947`, `Commands/economy.py:1027`, `Commands/economy.py:1230` |
| Miktar limitleri | `perk_title` 50 karakter; `leaderboard` 10 satır; `buy` yığınlanamazlarda 1 adet; `rob` iki taraf için ≥100 coin; `scratch` kart yoksa 200 coin | `Commands/economy.py:310`, `Commands/economy.py:1307-1309`, `Commands/economy.py:615-616`, `Commands/economy.py:1126-1129`, `Commands/economy.py:1095-1100` |

#### Hata yolları (genel)

- `cog_command_error` yalnızca `CommandOnCooldown`'u ayrıştırır; diğer tüm istisnalar `log.exception` ile loglanıp kullanıcıya genel mesaj gösterilir (`Commands/economy.py:214-219`).
- Çoğu komut `ctx.guild.id` ve satır sözlüğü anahtarlarına doğrudan erişir (örn. `eco["wallet"]`, `extras["married_to"]`); DM bağlamı veya eksik sütun bu dosyada ayrıca korunmaz, hata `cog_command_error`'a düşer (`Commands/economy.py:321-325`, `Commands/economy.py:1208-1214`).
- Bahis/satış/yatırma gibi para hareketlerinde koşullu `UPDATE ... AND wallet >= ?` + `res.rowcount == 0` kontrolü yetersiz bakiyenin yarış durumunu kapatmak için kullanılır (`Commands/economy.py:352-357`, `Commands/economy.py:618-623`, `Commands/economy.py:652-657`).
- `_parse_int` sonucu `None` dönen durumlarda her komut kendi mesajıyla reddeder (`Commands/economy.py:346-350`, `Commands/economy.py:645-647`, `Commands/economy.py:725-727`).
- `perk_color`'da hex ayrıştırma hatası `ValueError` ile, rol düzenleme yetkisi hatası `discord.Forbidden` ile karşılanır (`Commands/economy.py:286-295`).
- `on_message`'daki `message.reply` hatası boş `except Exception: pass` ile yutulur (`Commands/economy.py:246-249`).
- Etkileşimli komutlardaki zaman aşımı yolları: `blackjack` oto-stand, `highlow` bahis iadesi, `marry` teklifin düşmesi (`Commands/economy.py:965-967`, `Commands/economy.py:1041-1044`, `Commands/economy.py:1244-1245`).

#### Bilinen riskler (dosyadan gözlenen)

1. **`scratch` komutu sahip olunan kartı tüketmez:** Envanterde `scratch_card` varken 200 coin'lik düşüm dallanmaz ve kart sayısı azaltılmaz; yalnızca kart yokken 200 coin alınır. Böylece 1 kartla komut tekrar tekrar ücretsiz `_scratch_roll` yapılabilir (`Commands/economy.py:1093-1104`). (`use` yolu kartı tüketir: `Commands/economy.py:705-709`.)
2. **Çok adımlı para hareketleri tek transaction değildir:** Örn. `buy` önce wallet düşüp sonra envanter yazar (`Commands/economy.py:618-628`); `pay` önce düşüp sonra ekler (`Commands/economy.py:1187-1194`); `sell` önce envanter düşüp sonra wallet ekler (`Commands/economy.py:652-659`). Arada kesinti olursa tutarsız durum oluşabilir.
3. **Kumar komutlarında bahis önce çekilip animasyon sonrası kazanç eklenir:** `slots`/`gamble`/`roulette`'te `sleep` sırasında süreç durursa bahis çekilmiş, kazanç eklenmemiş kalır (`Commands/economy.py:729-742`, `Commands/economy.py:796-809`, `Commands/economy.py:839-852`).
4. **`highlow` düşümünde `wallet >= bet` koşulu UPDATE'te yoktur:** Ön kontrol `wallet < bet_amount` ile yapılır ama düşüm koşulsuzdur; okuma ile yazma arasındaki yarışta bakiye yetersizken negatif bakiye yazılabilir (`Commands/economy.py:1003-1012`). Diğer kumar komutları koşullu UPDATE kullanır (`Commands/economy.py:729-734`).
5. **`crime` cezası koşulsuz UPDATE'tir:** Ceza `min(wallet, ...)` anlık görüntüsünden hesaplanıp koşulsuz düşülür; eşzamanlı değişimde bakiye-negatife düşebilir (`Commands/economy.py:1075-1080`).
6. **`rob` ceza mesajı, koşullu düşüm tutmazsa da ceza miktarını bildirir:** Padlock ve yakalanma yollarında `rowcount > 0` değilse ödeme yapılmazken mesaj yine `fine` miktarını söyler (`Commands/economy.py:1141-1151`, `Commands/economy.py:1166-1173`).
7. **Yazar kilidi etkileşim boyunca tutulur:** `cog_before_invoke` kilidi komut süresince bırakmaz; `blackjack`/`highlow`/`marry`'deki `wait_for` beklemeleri (20–30 sn) boyunca aynı yazarın diğer ekonomi komutları kilitte bekler (`Commands/economy.py:122-129`, `Commands/economy.py:947`, `Commands/economy.py:1027`, `Commands/economy.py:1230`).
8. **`_locks` sözlüğü hiç temizlenmez:** Her yeni yazar için kalıcı `asyncio.Lock` tutulur; uzun ömürlü süreçte bellek büyümesi olur (`Commands/economy.py:114`, `Commands/economy.py:117-120`).
9. **`roulette` tahmini doğrulanmaz:** `bet_on` yalnızca renk/sayı karşılaştırmasına girer; aralık (0–36) dışı veya geçersiz girişler sessizce kayıp sayılır, bahis yine de çekilir (`Commands/economy.py:854-862`).
10. **`inventory` ve `profile` görünümleri `SELLABLE_ITEMS` dışı eşyaları gizler:** `SELLABLE_ITEMS`'ta olmayan (örn. gelecekte eklenen) eşyalar listede görünmez (`Commands/economy.py:676-679`, `Commands/economy.py:1294-1298`).
11. **`cog_check` yasaklı her denemede mesaj gönderir:** Hız sınırı olmadığından yasaklı kullanıcı komut spam'i yaptığında her seferinde kanala mesaj atılır (`Commands/economy.py:209-211`).
12. **Eşzamanlı envanter yazımları tutulan anlık görüntüye dayanır:** `set_inventory_item` mutlak miktar yazar; `use`, `marry`, `farm_plant`, `farm_harvest` miktarı daha önce okunan `inv` sözlüğünden türetir (`Commands/economy.py:501-502`, `Commands/economy.py:702`, `Commands/economy.py:1240`, `Commands/economy.py:1381`, `Commands/economy.py:1445`). Yazar kilidi aynı kullanıcının komutlarını serileştirdiği için bu dosyadaki ana koruma kilittir (`Commands/economy.py:122-124`).
13. **`on_message` eco-ban denetiminden geçmez:** Listener `cog_check`'e tabi değildir; yasaklı ama `master_crown`'a sahip kullanıcı övgü tetikleyebilir ve zaman damgası güncellenir (`Commands/economy.py:223-254`).
14. **Docstring/kullanım uyumsuzlukları:** Bazı komut docstring'leri gerçek komut yolunu göstermez (`perk color` için `` f.color ``, farm alt komutları için `` f.plant `` vb.); yardım metinleri dekoratörden değil gövdeden geldiği için tutarsızlık kullanıcıya yansıyabilir (`Commands/economy.py:268-271`, `Commands/economy.py:1366-1369`).

---

## 02 — `Commands/leveling.py`: Seviye (XP) Sistemi

> Kaynak ve tek doğruluk ölçütü: `Commands/leveling.py` (1441 satır). Bu parçadaki her iddia ilgili satır aralığıyla referanslıdır; referans biçimi `Commands/leveling.py:<satır>`. Kod bu görevde değiştirilmemiştir.
> Kapsam sayımı: dosyada 7 sınıf (`Leveling`, `LeaderboardView`, `RankConfirmView`, `RankColorModal`, `RankRewardModal`, `RankXpModal`, `RankPanelView`) ve 85 `def`/`async def` tanımı (iç içe yardımcılar dahil) bulunur; bu bölüm hepsini kapsar. `setup()` cog'u kaydeder: `Commands/leveling.py:1440-1441`.

### 1. Modülün rolü ve mimarisi

- Bu modül, sunucu (guild) kapsamlı XP/seviye sistemidir ve SQLite destekli olduğu dosya başlığında belirtilir: `Commands/leveling.py:3-13`.
- Temel veri tabloları olarak başlıkta `levels` (`user_id, guild_id, xp, level, message_count`), `level_rewards` (`guild_id, level, role_id`), `level_ignores` (`guild_id, channel_id`) ve `level_settings` (`guild_id, level_channel_id, min_xp, max_xp`) sayılır: `Commands/leveling.py:7-11`. Ancak kod ayrıca `level_multipliers`, `global_profiles` ve `upload_tokens` tablolarını da kullanır; başlık bu üçünü saymaz: `Commands/leveling.py:443`, `Commands/leveling.py:500`, `Commands/leveling.py:509-514`.
- Pillow yoksa `rank` komutu resim yerine metin embed döndürür: `Commands/leveling.py:13`, `Commands/leveling.py:34-38`, `Commands/leveling.py:725-733`.
- Dış bağımlılıklar: yetki kontrolleri `core.checks` içindeki `kumiho_check` ve `kumiho_app_check` (yalnızca ilki bu dosyada kullanılır), gömülü mesaj üretimi için `core.embed.EmbedBuilder` içe aktarılır: `Commands/leveling.py:16-17`. `kumiho_app_check` içe aktarıldığı hâlde dosyada hiçbir dekoratörde kullanılmaz: `Commands/leveling.py:16`.
- Cog, `commands.Cog` alt sınıfıdır; kategorisi sınıf niteliği olarak da `__init__` içinde de `"Gelişim ve Ekonomi"` / `"⭐"` olarak iki kez atanır: `Commands/leveling.py:366-377`.

#### 1.1 Katmanlar

1. **Saf yardımcılar** (DB/Discord bağımsız, panel modalları ve komutlarca paylaşılır): XP aritmetiği, HEX ve snowflake ayrıştırma: `Commands/leveling.py:45-110`.
2. **Senkron Pillow çizim yardımcıları** (`*_sync`): level-up kartı, liderlik tablosu resmi, rank kartı; CPU işi olduğu için çağıranlar `asyncio.to_thread` ile çalıştırır: `Commands/leveling.py:531-533`, `Commands/leveling.py:602-608`, `Commands/leveling.py:1125-1130`.
3. **`Leveling` cog'u**: RAM önbellekleri, DB yardımcıları, XP kazanma çekirdeği (`add_xp`), listener'lar, metin komutları: `Commands/leveling.py:366-1046`.
4. **Etkileşim katmanı**: `LeaderboardView` (sayfalı tablo), `RankPanelView` (buton paneli), üç modal ve onay view'ı: `Commands/leveling.py:1048-1437`.

#### 1.2 Cog durumu (RAM)

`__init__` şu durumu kurar: `Uzaklaştırma` değil XP bekleme sözlüğü `_xp_cd: dict[str,float]` (anahtar `user_id_str` olarak belgelenir ama gerçekte `guild_id:user_id` kullanılır — bkz. §6), `voice_sessions: dict[int, tuple[int,float]]` (`user_id -> (guild_id, join_time)`), `ignored_channels: set[str]` (`"guild_id:channel_id"`), `level_rewards` (`guild_id -> {level: role_id}`), `level_settings` (`guild_id -> {"channel_id", "min_xp", "max_xp"}`), `level_multipliers` (`guild_id -> {role_id: multiplier}`): `Commands/leveling.py:374-389`.

- `cog_load`: iki arka plan görevini başlatır, tablo kurulumunu çağırır ve önbellekleri yükler: `Commands/leveling.py:391-396`.
- `cog_unload`: iki görevi de iptal eder: `Commands/leveling.py:398-400`.
- `db` property'si `self.bot.db` döner; dosyadaki tüm DB erişimi buradan geçer: `Commands/leveling.py:409-411`.

#### 1.3 Önbellek senkronizasyonu

- `_ensure_level_tables()` gövdesi `pass`'tir; tabloların bu dosyada oluşturulmadığı, var olduklarının varsayıldığı anlamına gelir: `Commands/leveling.py:415-416`.
- `_load_caches()` dört sorguyla tüm önbellekleri baştan yükler: `level_ignores` → `ignored_channels`, `level_rewards` → `level_rewards`, `level_settings` → `level_settings` (`level_channel_id` boşsa `None`), `level_multipliers` → `level_multipliers`: `Commands/leveling.py:418-449`.
- Hemen her yazma komutu sonunda `_load_caches()` çağrılarak önbellek tazelenir: `Commands/leveling.py:788`, `Commands/leveling.py:801`, `Commands/leveling.py:835`, `Commands/leveling.py:846`, `Commands/leveling.py:881`, `Commands/leveling.py:895`, `Commands/leveling.py:912`, `Commands/leveling.py:923`, `Commands/leveling.py:942`, `Commands/leveling.py:1282`. Bu tam yeniden yüklemedir; artımlı güncelleme yoktur: `Commands/leveling.py:418-449`.
- DB tarafında satır yoksa önbellek varsayılanları kullanılır: mesaj XP aralığı varsayılanı `min_xp=15`, `max_xp=25` olarak `_get_setting` çağrısında verilir: `Commands/leveling.py:451-456`, `Commands/leveling.py:651-652`. `_get_setting(guild_id, key, default)`, önbellekte değer varsa ve `None` değilse onu, yoksa varsayılanı döner: `Commands/leveling.py:451-456`.

### 2. XP formülleri (koddan aynen)

#### 2.1 Seviye başına gereken XP

```python
def _get_xp_needed(level: int) -> int:
    return 100 * (level ** 2) + 100
```

Kaynak: `Commands/leveling.py:41-42`. Yani seviye `L`'den `L+1`'e geçmek için o seviyedeki XP'nin `100*L² + 100` olması gerekir (ör. seviye 0 → 100, seviye 1 → 200, seviye 2 → 500).

#### 2.2 Manuel XP ekle/çıkar aritmetiği — `compute_xp_after`

```python
def compute_xp_after(xp: int, level: int, delta: int) -> tuple[int, int]:
    """XP ekle/çıkar aritmetiği: (yeni_xp, yeni_level)."""
    new_xp = xp + delta
    new_level = level
    if delta > 0:
        while new_xp >= _get_xp_needed(new_level):
            new_xp -= _get_xp_needed(new_level)
            new_level += 1
    elif delta < 0:
        while new_xp < 0:
            if new_level == 0:
                new_xp = 0
                break
            new_level -= 1
            new_xp += _get_xp_needed(new_level)
    return new_xp, new_level
```

Kaynak: `Commands/leveling.py:49-64`. Özellikler:

- Pozitif delta'da çoklu seviye atlama döngüyle işlenir (kalan XP taşınır): `Commands/leveling.py:53-56`.
- Negatif delta'da XP negatife düşerse seviye düşürülür ve düşülen seviyenin `needed` değeri XP'ye geri eklenir; seviye 0'da XP 0'a sabitlenir: `Commands/leveling.py:57-63`.
- Dosya başındaki yorum, bu fonksiyonun eski `level add`/`level remove` döngülerinin panel ile paylaşılan kopyası olduğunu söyler: `Commands/leveling.py:45-47`.

#### 2.3 Mesaj ve ses XP kazanımı

- Mesaj XP'si: `base_xp = random.randint(min_xp, max_xp)`; `max_xp < min_xp` ise `max_xp = min_xp` yapılır: `Commands/leveling.py:651-654`.
- Ses XP'si: oturum süresi dakikaya çevrilir; yorumda "1 min = 1 XP" yazılıdır ve `add_xp(member, duration_mins, is_voice=True, voice_minutes=duration_mins)` çağrılır: `Commands/leveling.py:685-688`. Aynı formül periyodik senkronizasyonda da kullanılır: `Commands/leveling.py:696-702`.
- Rol çarpanları: üyenin rollerinden `level_multipliers`'ta tanımlı olanların çarpanları **çarpılarak** üst üste biner ve sonuç `int()` ile kesilir: `Commands/leveling.py:539-546`.
- Otomatik seviye atlama (`add_xp` içinde) tek seviye işler: `new_xp >= needed` ise `new_level = level + 1`, `leftover_xp = new_xp - needed` yazılır; döngü yoktur, yani tek çağrıda büyük XP kazancı birden çok seviye atlatmaz: `Commands/leveling.py:575-583`. Bu, `compute_xp_after`'ın döngülü davranışından farklıdır: `Commands/leveling.py:54-56`.

#### 2.4 Sıralama ve ilerleme oranları

- Sıra konumu: `SELECT COUNT(*) ... WHERE guild_id=? AND (level > ? OR (level = ? AND xp > ?))` sorgusunun sonucu +1: `Commands/leveling.py:492-496`.
- Rank kartı bar oranı: `ratio = xp / needed`, `0.0–1.0` aralığına sıkıştırılır: `Commands/leveling.py:351-353`.
- XP liderlik tablosu oranı: `xp / needed` (sıkıştırma çizimde `min(row["ratio"], 1.0)` ile yapılır): `Commands/leveling.py:1120`, `Commands/leveling.py:253-256`.
- Ses liderlik tablosu oranı (keyfî ölçek): `min(mins / 600, 1.0)`; yorumda "arbitrary max scale" denir: `Commands/leveling.py:1113`.
- Ses süresi saat gösterimi: `h = mins // 60`: `Commands/leveling.py:1110-1112`.

### 3. Modül düzeyi fonksiyonlar

| Fonksiyon | Ne yapar | Kim çağırır | Girdi → Çıktı |
|---|---|---|---|
| `_get_xp_needed(level)` | Seviye atlamak için gereken XP: `100*level²+100` | `compute_xp_after`, `add_xp`, `rank`, liderlik/rank çizimleri, XP komutları: `Commands/leveling.py:54`, `Commands/leveling.py:573`, `Commands/leveling.py:720`, `Commands/leveling.py:1033`, `Commands/leveling.py:1118`, `Commands/leveling.py:1363` | `int` → `int` (`Commands/leveling.py:41-42`) |
| `compute_xp_after(xp, level, delta)` | Ekle/çıkar sonrası `(new_xp, new_level)`; çoklu seviye yukarı/aşağı döngüsü | `_apply_xp_delta`, dolayısıyla `level add/remove` ve `RankXpModal`: `Commands/leveling.py:474`, `Commands/leveling.py:1323` | `(int,int,int)` → `tuple[int,int]` (`Commands/leveling.py:49-64`) |
| `parse_hex_color(raw)` | `#RGB`/`#RRGGBB` regex'iyle doğrular, geçerliyse olduğu gibi (strip sonrası ilk hâli), değilse `None` döner | `RankColorModal.on_submit`: `Commands/leveling.py:1236` | `str` → `str\|None` (`Commands/leveling.py:67-75`) |
| `_parse_snowflake_ref(raw)` | `<@&123>`, `<@!123>`, `<@123>` mention'ından veya düz ID metninden snowflake çıkarır; düz ID'de rakam dışı temizlenmiş metnin orijinalle aynı olması şarttır | `parse_role_ref`, `parse_member_ref`: `Commands/leveling.py:93`, `Commands/leveling.py:107` | `str` → `int\|None` (`Commands/leveling.py:78-86`) |
| `parse_role_ref(raw, guild)` | Önce snowflake dener (`guild.get_role`), bulamazsa `guild.roles` içinde tam ad eşleşmesi (baştaki `@` kırpılır) arar | `RankRewardModal.on_submit`: `Commands/leveling.py:1271` | `(str, Guild)` → `Role\|None` (`Commands/leveling.py:89-100`) |
| `parse_member_ref(raw, guild)` | Snowflake çözer, `guild.get_member` ile üye bulur; snowflake yoksa `None` (isimden arama yoktur) | `RankXpModal.on_submit`: `Commands/leveling.py:1309` | `(str, Guild)` → `Member\|None` (`Commands/leveling.py:103-110`) |
| `_generate_levelup_card_sync(member_name, avatar_bytes, new_level, user_id)` | 800×250 level-up kartı PNG `BytesIO` üretir; Pillow yoksa `None` | `add_xp` üzerinden `asyncio.to_thread`: `Commands/leveling.py:602-608` | `(str, bytes, int, str)` → `BytesIO\|None` (`Commands/leveling.py:112-159`) |
| `_generate_leaderboard_image_sync(lb_data, guild_name, lb_type)` | Liderlik tablosu PNG'si üretir; Pillow yoksa `None` | `LeaderboardView.get_page_content`: `Commands/leveling.py:1125-1130` | `(list, str, str)` → `BytesIO\|None` (`Commands/leveling.py:161-263`) |
| `_render_rank_card_sync(member, guild_id, xp, level, rank_pos, avatar_bytes, global_prof)` | 900×250 rank kartı çizer | `_render_rank_card` üzerinden `asyncio.to_thread`: `Commands/leveling.py:531-533` | Çıktı `BytesIO`; Pillow yoksa guard çağıranda: `Commands/leveling.py:265-363`, `Commands/leveling.py:520-521` |

İç içe yardımcılar:

- `_hex_to_rgb(h, fallback)` liderlik çiziminde ve rank kartı çiziminde iki ayrı tanım olarak vardır; `#` kırpıp 6 haneli HEX'i RGBA/RGB tuple'a çevirir, hatada fallback döner: `Commands/leveling.py:198-204`, `Commands/leveling.py:280-285`.
- `is_eligible(vs)` ses uygunluk predicate'idir: `Commands/leveling.py:666-672` (bkz. §6.2).
- `_do_confirm(_interaction)` iki yerde tanımlanır: rol ödülü yazımı (`Commands/leveling.py:1277-1283`) ve XP delta uygulama (`Commands/leveling.py:1322-1331`); ikisi de `RankConfirmView`'a callback olarak verilir: `Commands/leveling.py:1291`, `Commands/leveling.py:1339`.

### 4. `Leveling` cog'u — metodlar

#### 4.1 Yaşam döngüsü ve görevler

| Metod | Ne yapar | Çağıran / tetikleyici |
|---|---|---|
| `__init__(bot)` | Cooldown sözlüğü, ses oturumları ve dört önbelleği kurar: `Commands/leveling.py:374-389` | `setup()`: `Commands/leveling.py:1440-1441` |
| `cog_load()` | `cleanup_xp_cd` ve `sync_voice_times` görevlerini başlatır; `_ensure_level_tables` + `_load_caches` çalıştırır: `Commands/leveling.py:391-396` | discord.py |
| `cog_unload()` | İki görevi iptal eder: `Commands/leveling.py:398-400` | discord.py |
| `cleanup_xp_cd` (`@tasks.loop(minutes=10)`) | 60 saniyeden eski `_xp_cd` kayıtlarını siler: `Commands/leveling.py:402-407` | Görev döngüsü; başlangıç `cog_load`: `Commands/leveling.py:392` |
| `db` (property) | `self.bot.db` döner: `Commands/leveling.py:409-411` | Cog içindeki tüm DB çağrıları |
| `sync_voice_times` (`@tasks.loop(minutes=60)`) | Açık ses oturumlarının geçen dakikasını XP olarak yazar ve oturum başlangıcını şimdi'ye sıfırlar: `Commands/leveling.py:690-704` | Görev döngüsü; başlangıç `cog_load`: `Commands/leveling.py:393` |

#### 4.2 DB ve önbellek yardımcıları

| Metod | Ne yapar | Parametreler → Dönüş | Kim çağırır |
|---|---|---|---|
| `_ensure_level_tables()` | Boş gövde (`pass`); tablo oluşturmaz: `Commands/leveling.py:415-416` | `()` → `None` | `cog_load`: `Commands/leveling.py:395` |
| `_load_caches()` | Dört tablodan önbellekleri doldurur: `Commands/leveling.py:418-449` | `()` → `None` | `cog_load` ve her yazma komutu/modalı: `Commands/leveling.py:396`, `Commands/leveling.py:1282` |
| `_get_setting(guild_id, key, default)` | Önbellekte `None` olmayan değeri, yoksa varsayılanı döner: `Commands/leveling.py:451-456` | `(str,str,any)` → değer | `add_xp` (kanal), `on_message` (`min_xp`/`max_xp`): `Commands/leveling.py:585`, `Commands/leveling.py:651-652` |
| `_apply_xp_delta(guild_id, user_id, delta)` | Manuel XP: `delta>0` ise profil `INSERT OR IGNORE` ile oluşturulur; profil yoksa `None`; `compute_xp_after` sonucu `UPDATE` edilir. Dönüş `(new_xp, new_level)`: `Commands/leveling.py:458-479` | `(str,str,int)` → `tuple\|None` | `level add/remove` komutları ve `RankXpModal._do_confirm`: `Commands/leveling.py:1031`, `Commands/leveling.py:1042`, `Commands/leveling.py:1323` |
| `_fetch_rank_data(user_id, guild_id)` | Profil `INSERT OR IGNORE` ile yoksa yaratır, `(xp, level)` okur, `COUNT(*)` ile sıra hesaplar, `(xp, level, rank+1)` döner: `Commands/leveling.py:481-496` | `(str,str)` → `tuple[int,int,int]` | `rank` komutu ve panel butonları: `Commands/leveling.py:719`, `Commands/leveling.py:1371`, `Commands/leveling.py:1382` |
| `_set_rank_color(user_id, hex_code)` | `global_profiles`'a `INSERT ... ON CONFLICT(user_id) DO UPDATE SET color_hex=...`: `Commands/leveling.py:498-502` | `(str,str)` → `None` | `rank_color` komutu ve `RankColorModal`: `Commands/leveling.py:980`, `Commands/leveling.py:1242` |
| `_create_rank_bg_token(user_id)` | UUID token üretir, süresi dolan **veya** aynı kullanıcıya ait eski tokenları siler, 15 dakikalık (`+900`) yeni token ekler: `Commands/leveling.py:504-516` | `(str)` → `str` (token) | `level rank_bg` komutu ve panel `btn_bg`: `Commands/leveling.py:952`, `Commands/leveling.py:1413` |
| `_render_rank_card(member, guild_id, xp, level, rank_pos)` | Pillow yoksa `None`; `global_profiles` satırını ve 256px avatar byte'larını alıp `_render_rank_card_sync`'i thread'de çalıştırır: `Commands/leveling.py:518-533` | → `BytesIO\|None` | `rank` komutu, panel `btn_card`: `Commands/leveling.py:723`, `Commands/leveling.py:1372` |
| `add_xp(member, xp_gain, is_voice=False, voice_minutes=0, fallback_channel=None)` | Çekirdek XP kazanımı; bkz. §5 | → `None` | `on_message`, ses listener'ı, `sync_voice_times`: `Commands/leveling.py:657`, `Commands/leveling.py:688`, `Commands/leveling.py:702` |

### 5. `add_xp` çekirdek akışı

1. Rol çarpanları üst üste uygulanır ve `xp_gain` tamsayıya kesilir: `Commands/leveling.py:539-546`.
2. Profil yoksa `INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)` ile yaratılır: `Commands/leveling.py:548-552`.
3. Ses ise `xp = xp + ?`, `voice_time = voice_time + voice_minutes`; değilse `xp = xp + ?`, `message_count = message_count + 1`: `Commands/leveling.py:554-563`.
4. Profil okunur; yoksa sessizce dönülür: `Commands/leveling.py:565-569`.
5. `new_xp >= _get_xp_needed(level)` ise tek seviye atlanır, kalan XP yazılır: `Commands/leveling.py:573-583`.
6. Duyuru kanalı önceliği: `level_settings.channel_id` varsa o kanal; yoksa ve ses değilse `fallback_channel` (mesajın geldiği kanal): `Commands/leveling.py:585-591`.
7. Kanal varsa level-up kartı thread'de üretilir; kart varsa dosya+metin, yoksa (Pillow yok) yeşil embed gönderilir: `Commands/leveling.py:596-622`. Gönderim hatası loglanır, akış durmaz: `Commands/leveling.py:623-624`.
8. Yeni seviye `level_rewards`'ta tanımlıysa rol üyeye `add_roles(role, reason="Level role reward")` ile verilir; rol bulunamazsa veya hata olursa sessizce geçilir: `Commands/leveling.py:626-633`.

Notlar: Seviye ödülü yalnızca **tam olarak yeni seviyeye** karşılık gelirse verilir; önceki seviyelerin ödülleri geri alınmaz: `Commands/leveling.py:626-633`. Ödül bloğu duyuru `try/except`'inden **sonra** çalışır, yani duyuru başarısız olsa bile rol denemesi yapılır: `Commands/leveling.py:623-633`.

### 6. Listener'lar ve görevler

#### 6.1 `on_message` — mesaj XP'si

- Bot yazarlar ve guild dışı (DM) mesajlar dışlanır: `Commands/leveling.py:637-638`.
- Kanal `ignored_channels` kümesindeyse (`"guild:channel"`) XP verilmez: `Commands/leveling.py:642-643`.
- Kullanıcı başına 60 sn cooldown: anahtar `"{guild_id}:{author.id}"`; süre dolmadıysa dönülür, dolduysa şimdi yazılır: `Commands/leveling.py:645-649`. (Yani cooldown **guild kapsamlıdır**, salt `user_id` değildir.)
- `min_xp`/`max_xp` önbellekten (varsayılan 15/25) alınır, aralık düzeltilir, `random.randint` ile taban XP üretilir ve `add_xp(..., fallback_channel=message.channel)` çağrılır: `Commands/leveling.py:651-657`.

#### 6.2 `on_voice_state_update` — ses uygunluğu ve oturum

- Botlar ve guild dışı durumlar dışlanır: `Commands/leveling.py:661-662`.
- `is_eligible(vs)`: kanal yoksa veya AFK kanaldaysa uygun değildir; kendi kendine sağır (`self_deaf`) veya sunucu sağırı (`deaf`) ise yalnızca yayın (`self_stream`) veya video (`self_video`) açıksa uygundur: `Commands/leveling.py:666-672`.
- Uygunluk **başladıysa** oturum `voice_sessions[member.id] = (guild.id, time.time())` olarak açılır; **bitti ise** oturum çekilir, süre dakikaya çevrilir ve `> 0` ise XP yazılır: `Commands/leveling.py:677-688`. Anahtar yalnızca `member.id`'dir; guild anahtara dahil değildir: `Commands/leveling.py:383`, `Commands/leveling.py:679`.
- Kanal değişimi gibi `before_elig and after_elig` durumlarında oturum olduğu gibi kalır (sıfırlanmaz, kapatılmaz): `Commands/leveling.py:677-688`.

#### 6.3 Görevler

- `cleanup_xp_cd`: 10 dakikada bir, 60 sn'den eski cooldown anahtarlarını siler: `Commands/leveling.py:402-407`.
- `sync_voice_times`: 60 dakikada bir çalışan seslerdeki üyeleri bulup geçen dakikayı XP yazar ve başlangıcı sıfırlar; böylece uzun oturumlarda XP parça parça işlenir: `Commands/leveling.py:690-704`. Üye/guild bulunamazsa o oturum sıfırlanmadan bırakılır (sonraki döngüde yeniden denenir): `Commands/leveling.py:698-704`.

### 7. Komutlar

Yetki notu: `kumiho_check("public")` ve `kumiho_check("owner")` dekoratörlerinin iç mantığı bu dosyada değildir: `Commands/leveling.py:16`. Aşağıda "public/owner" etiketi yalnızca dekoratör argümanına dayanır. `rank` ve `rankpanel` ayrıca `@commands.guild_only()` taşır: `Commands/leveling.py:710`, `Commands/leveling.py:740`. Diğer komutlarda `guild_only` açıkça yoktur; guild varsayan komutlar (`leaderboard_*`, `level *` alt komutları) DM'de `ctx.guild` üzerinden çalışmaya çalışır: `Commands/leveling.py:997`, `Commands/leveling.py:784-787`.

| Komut | Kullanım | Parametreler | Yetki / sınırlama | Akış ve DB |
|---|---|---|---|---|
| `rank` | `{prefix}rank [@kullanıcı]` (`Commands/leveling.py:709-714`) | `member: Member = None` (boşsa yazar) | `guild_only`, cooldown 1/5sn/user, `kumiho_check("public")`: `Commands/leveling.py:710-712` | Bot hedefse "Bots do not earn XP!" döner: `Commands/leveling.py:716-717` (bu kontrol `_fetch_rank_data` öncesi olduğu için bot için profil yaratılmaz). `_fetch_rank_data` ile `(xp, level, rank_pos)` alınır: `Commands/leveling.py:719`. `ctx.typing()` içinde kart üretilir: `Commands/leveling.py:722-723`. Kart `None` ise metin embed (Level/Rank/XP Progress + avatar thumbnail), değilse `rank-{member.id}.png` dosyası gönderilir: `Commands/leveling.py:725-735` |
| `rankpanel` (alias `rank_panel`) | `{prefix}rankpanel` (`Commands/leveling.py:739-744`) | Yok | `guild_only`, cooldown 1/5sn/user, `public`: `Commands/leveling.py:740-742` | Panel embed'i + `RankPanelView(self, ctx.author.id, is_admin)` gönderilir; `is_admin`, yazarın `guild_permissions.administrator` yetkisidir: `Commands/leveling.py:759-760` |
| `level` (grup, `invoke_without_command=True`) | `{prefix}level` (`Commands/leveling.py:764-766`) | Yok | Grup kökünde check **yoktur** | `Commands.administration.setup.LevelSetupView` içe aktarılıp kurulum embed'iyle gönderilir: `Commands/leveling.py:767-773` |
| `level reward_add` (alias `add_reward`, `reward`) | `{prefix}level reward_add <level> <@role>` (`Commands/leveling.py:776-781`) | `level: int=None`, `role: Role=None`; eksikse kullanım metni | `kumiho_check("owner")`: `Commands/leveling.py:777` | `INSERT OR REPLACE INTO level_rewards` + `_load_caches` + onay mesajı: `Commands/leveling.py:782-789` |
| `level reward_remove` (alias `remove_reward`) | `{prefix}level reward_remove <level>` (`Commands/leveling.py:791-794`) | `level: int=None` | `owner`: `Commands/leveling.py:792` | `DELETE FROM level_rewards WHERE guild_id=? AND level=?` + cache + onay: `Commands/leveling.py:795-802` |
| `level reward_list` (alias `rewards`) | `{prefix}level reward_list` (`Commands/leveling.py:804-807`) | Yok | `owner`: `Commands/leveling.py:805` | `level_rewards` listelenir; rol yoksa `ID: ...` yazılır; satır yoksa hata metni: `Commands/leveling.py:808-821` |
| `level multiplier_add` | `{prefix}level multiplier_add <@role> <multiplier>` (`Commands/leveling.py:824-827`) | `role: Role`, `multiplier: float`; `<=0` reddedilir | `owner`: `Commands/leveling.py:825` | `INSERT ... ON CONFLICT(guild_id, role_id) DO UPDATE` + cache: `Commands/leveling.py:828-836` |
| `level multiplier_remove` | `{prefix}level multiplier_remove <@role>` (`Commands/leveling.py:838-841`) | `role: Role` | `owner`: `Commands/leveling.py:839` | `DELETE FROM level_multipliers` + cache: `Commands/leveling.py:842-847` |
| `level multiplier_list` | `{prefix}level multiplier_list` (`Commands/leveling.py:849-852`) | Yok | `owner`: `Commands/leveling.py:850` | `ORDER BY multiplier DESC` listeleme; yoksa hata metni: `Commands/leveling.py:853-867` |
| `level ignore_add` (alias `ignore`) | `{prefix}level ignore_add [<#kanal>]` (`Commands/leveling.py:870-875`) | `channel: TextChannel=None` (boşsa mevcut kanal) | `owner`: `Commands/leveling.py:871` | `INSERT OR IGNORE INTO level_ignores` + cache: `Commands/leveling.py:876-882` |
| `level ignore_remove` (alias `unignore`) | `{prefix}level ignore_remove [<#kanal>]` (`Commands/leveling.py:884-889`) | `channel=None` → mevcut kanal | `owner`: `Commands/leveling.py:885` | `DELETE FROM level_ignores` + cache: `Commands/leveling.py:890-896` |
| `level channel` (grup) | `{prefix}level channel` (`Commands/leveling.py:899-901`) | Yok | Grupta check yok; yalnızca kullanım metni: `Commands/leveling.py:902` | DB yazımı yok: `Commands/leveling.py:900-902` |
| `level channel set` | `{prefix}level channel set <#kanal>` (`Commands/leveling.py:904-907`) | `channel: TextChannel` | `owner`: `Commands/leveling.py:905` | `level_settings`'e upsert (`level_channel_id`) + cache: `Commands/leveling.py:908-913` |
| `level channel remove` | `{prefix}level channel remove` (`Commands/leveling.py:915-918`) | Yok | `owner`: `Commands/leveling.py:916` | `level_channel_id = NULL` UPDATE + cache; satır yoksa UPDATE hiçbir şeyi değiştirmez ama başarı mesajı yine gönderilir: `Commands/leveling.py:919-924` |
| `level xp_rate` (grup) | `{prefix}level xp_rate` (`Commands/leveling.py:926-928`) | Yok | Grupta check yok; yalnızca kullanım metni: `Commands/leveling.py:929` | DB yazımı yok: `Commands/leveling.py:927-929` |
| `level xp_rate set` | `{prefix}level xp_rate set <min> <max>` (`Commands/leveling.py:931-934`) | `min_xp: int`, `max_xp: int`; koşul `min>=0, max>=min` | `owner`: `Commands/leveling.py:932` | `level_settings` upsert (`min_xp`, `max_xp`) + cache: `Commands/leveling.py:935-943` |
| `level rank_bg` | Kullanım yardımda belirtilmez (docstring açıklama cümlesidir) (`Commands/leveling.py:946-950`) | Yok | `public`, cooldown 1/10sn/user: `Commands/leveling.py:947-948` | Token üretilir; hata olursa log + hata mesajı; link `https://kyrik.duckdns.org/upload/{token}` DM ile gönderilir, DM kapalıysa (`Forbidden`) kanalda 60 sn görünen mesaj olarak düşülür: `Commands/leveling.py:951-971` |
| `level rank_color` | `{prefix}... #FF0000` örneği docstring'de (`Commands/leveling.py:973-976`) | `hex_code: str` zorunlu | `public`: `Commands/leveling.py:974` | Doğrulama yalnızca `startswith("#")` ve uzunluk 4/7: `Commands/leveling.py:977-978`. `_set_rank_color` ile `global_profiles.color_hex` güncellenir: `Commands/leveling.py:980-981` |
| `leaderboard_xp` (alias `lb_xp`, `xplb`, `ranktop`, `toprank`) | `{prefix}leaderboard_xp` (`Commands/leveling.py:986-990`) | Yok | Cooldown 1/5sn/user, `public`: `Commands/leveling.py:987-988` | `levels LEFT JOIN global_profiles`, `ORDER BY level DESC, xp DESC`; satır yoksa hata; `LeaderboardView.start()` çağrılır: `Commands/leveling.py:991-1003` |
| `leaderboard_voice` (alias `lb_vc`, `lbvc`, `sestop`, `ses_top`, `ses_rank`) | `{prefix}leaderboard_voice` (`Commands/leveling.py:1005-1009`) | Yok | Cooldown 1/5sn/user, `public`: `Commands/leveling.py:1006-1007` | `voice_time > 0` filtresiyle `ORDER BY voice_time DESC`; satır yoksa hata; view başlatılır: `Commands/leveling.py:1010-1022` |
| `level add` | `{prefix}level add @kullanıcı <miktar>` (`Commands/leveling.py:1024-1027`) | `member: Member`, `amount: int`; `<=0` reddedilir | `@commands.has_permissions(administrator=True)` (diğer yönetim komutlarındaki `owner` check'inden farklı): `Commands/leveling.py:1025` | `_apply_xp_delta(..., +amount)`; sonuç `(new_xp, current_level)` açılır (None kontrolü yok — pozitif delta profili yarattığı için): `Commands/leveling.py:1028-1033` |
| `level remove` | `{prefix}level remove @kullanıcı <miktar>` (`Commands/leveling.py:1035-1038`) | `member`, `amount`; `<=0` reddedilir | `has_permissions(administrator=True)`: `Commands/leveling.py:1036` | `_apply_xp_delta(..., -amount)`; `None` ise "sistemde hiç XP'si yok" mesajı: `Commands/leveling.py:1039-1046` |

Kapsanan komut callback sayısı: 22 (`rank`, `rankpanel`, `level` grup kökü, 3 ödül, 3 çarpan, 2 ignore, `channel` grup + `set`/`remove`, `xp_rate` grup + `set`, `rank_bg`, `rank_color`, `leaderboard_xp`, `leaderboard_voice`, `level add`, `level remove`): `Commands/leveling.py:709-1046`.

Önemli yetki tutarsızlığı: Metin yoluyla rol ödülü/XP işlemleri `owner` (veya `administrator` permission) isterken panel yolu adminliği `guild_permissions.administrator` ile belirleyip aynı DB yazımlarını modal onayıyla yapabilir (bkz. §9): `Commands/leveling.py:759`, `Commands/leveling.py:1031-1042`, `Commands/leveling.py:1277-1283`, `Commands/leveling.py:1322-1331`.

### 8. Rank kartı ve resim üretimi

#### 8.1 `_render_rank_card` (async sarmalayıcı) → `_render_rank_card_sync`

- Sarmalayıcı Pillow yoksa `None` döner; `global_profiles`'tan `color_hex, bar_color, border_color, border_width, overlay_opacity, name_color, blur_amount` okur; avatarı 256px PNG olarak okumayı dener (hata yutulur); senkron çizimi thread'e verir: `Commands/leveling.py:518-533`.
- Renk/görsel ayarlarının zinciri: `bar_hex = bar_color or color_hex or "#10B981"`; `border_hex` varsayılan `"#00C8FF"`; `border_width` varsayılan 6; `overlay_opacity` varsayılan 60; `name_color` varsayılan `"#FFFFFF"`; `blur_amount` varsayılan 0: `Commands/leveling.py:267-278`. Değerler `global_prof` yoksa veya alan falsy ise varsayılana düşer (örn. `border_width=0` da 6 olur): `Commands/leveling.py:274-276`.
- Boyut 900×250'dir: `Commands/leveling.py:291`. Arka plan dosyası `<workspace>/../foxy-bg/{member.id}.png` altında aranır; varsa `ImageOps.fit` ile 900×250'ye oturtulur ve `blur_amount>0` ise Gaussian blur uygulanır; yoksa veya açılamazsa `(15,23,42,255)` lacivert tuval kurulur: `Commands/leveling.py:293-307`.
- Üzerine `int(ov_opacity * 2.55)` alfa değerli siyah overlay bindirilir: `Commands/leveling.py:311-313`.
- Avatar 180px, dairesel maskeli, `(35, (250-180)//2)` konumuna yapıştırılır; etrafına `border_color`'da `bwidth` kalınlığında elips çizilir: `Commands/leveling.py:316-332`.
- Fontlar `Data/fonts/Roboto-Bold.ttf` (57 isim, 45 level) ve `Roboto-Medium.ttf` (24 XP) denenir; hata olursa loglanır ve `ImageFont.load_default()`'a düşülür: `Commands/leveling.py:334-342`.
- İsim `(250,40)`, sağ üstte `Lvl {level} | #{rank_pos}`, bar `(250,150)` 600×30 yuvarlatılmış dikdörtgen; doluluk `xp/needed` oranıyla: `Commands/leveling.py:344-358`.

#### 8.2 `_generate_levelup_card_sync`

- 800×250 tuval; arka plan yine `../foxy-bg/{user_id}.png` (yoksa aynı lacivert), `(0,0,0,150)` overlay: `Commands/leveling.py:116-130`.
- Avatar 180px dairesel, yeşil `(16,185,129)` halka (width=6); fontlar `Data/fonts/Roboto-Black.ttf` 65 ve `Roboto-Bold.ttf` 40, hata log + varsayılan font: `Commands/leveling.py:133-151`.
- Metinler: `"LEVEL UP!"` ve `"{member_name} \nSeviye {new_level} ulaştı!"`: `Commands/leveling.py:153-154`.
- Pillow yoksa `None` döner (tür ipucu `BytesIO` yazsa da): `Commands/leveling.py:112-114`.

#### 8.3 `_generate_leaderboard_image_sync` ve `LeaderboardView.get_page_content`

- Tuval genişliği 800; yükseklik `80 + satır*70 + 20`; arka plan `(24,24,27)`: `Commands/leveling.py:165-173`.
- Fontlar işletim sistemine göre sabit yollardan denenir: Windows'ta `C:\Windows\Fonts\segoeuib.ttf`/`segoeui.ttf`, diğerinde DejaVu yolları; hata olursa varsayılan font: `Commands/leveling.py:175-189`.
- Başlık `"{guild_name} - {'XP'|'Ses'} Sıralaması"`: `Commands/leveling.py:191-192`.
- Satır başına: `#rank` (bar rengiyle), 46px dairesel avatar, isim (name_color), sağda `Lvl X` veya ses için `"N Saat"`, altında progress metni ve 8px bar (oran yukarıda): `Commands/leveling.py:194-258`. Satır içi `_hex_to_rgb` fallback'leri `(180,180,180)`/`(255,255,255)`: `Commands/leveling.py:198-208`.
- `get_page_content` her satır için üye/avatar (64px PNG) çözer, üye yoksa `"Bilinmeyen (ID: ...)"` yazar, avatar hatasını yutar: `Commands/leveling.py:1089-1099`. XP satırında `level/ratio/progress_text`, ses satırında `voice_hrs/ratio/progress_text` (`"{mins} Dakika"`) hazırlanır: `Commands/leveling.py:1109-1121`. Sonra thread'de resim üretilir; `buf` yoksa `None` döner: `Commands/leveling.py:1125-1134`.

### 9. Etkileşim katmanı (View ve Modal'lar)

#### 9.1 `LeaderboardView` (`timeout=180`)

Kurucu girdileri: `ctx, rows, lb_type="xp", per_page=10, sender=None, guild=None, author_id=None, ephemeral=False`; `sender/guild/author_id` panel (interaction) yolunda `ctx.send` yerine `interaction.followup.send` kullanılabilmesi için vardır: `Commands/leveling.py:1049-1064`. `total_pages = max(1, (len(rows)-1)//per_page + 1)`: `Commands/leveling.py:1058`.

| Metod | Davranış |
|---|---|
| `on_timeout()` | Tüm butonları devre dışı bırakıp mesajı düzenlemeye çalışır; `HTTPException` yutulur: `Commands/leveling.py:1066-1073` |
| `_send(**kwargs)` | `sender` varsa onu çağırır; yoksa `ephemeral`'i atıp `ctx.send` kullanır: `Commands/leveling.py:1074-1078` |
| `update_buttons()` | İlk sayfada `prev`, son sayfada `next` devre dışı: `Commands/leveling.py:1080-1082` |
| `get_page_content()` | bkz. §8.3: `Commands/leveling.py:1084-1134` |
| `start()` | Önce 10 sn sonra silinen "Tablo yükleniyor..." mesajı; resim varsa sayfa bilgisiyle view'lı mesaj, yoksa "Pillow kurulu mu?" ephemeral hatası: `Commands/leveling.py:1136-1146` |
| `prev_btn` / `next_btn` | Yalnızca açan (author_id) kullanabilir; değilse ephemeral ret. Sayfa değiştirip görseli düzenler: `Commands/leveling.py:1148-1156`, `Commands/leveling.py:1178-1186` |
| `find_me_btn` ("Beni Bul") | `rows` içinde author'ı arar; yoksa "Henüz sıralamada değilsin"; varsa sayfasına gider: `Commands/leveling.py:1158-1176` |

#### 9.2 `RankPanelView` (`timeout=180`)

- `interaction_check` yalnızca panel sahibinin etkileşimini kabul eder (başkasına mesaj gönderilmez, sessiz red): `Commands/leveling.py:1354-1355`. Not: Modal açan butonlar bu kontrolün **sonrasında** `interaction_check`'i geçtiği için çalışır; admin olmayanlarda ödül/XP butonları kurucu aşamada devre dışı bırakılır: `Commands/leveling.py:1346-1352`.
- `_xp_embed(member, xp, level, rank_pos)`: Level/Rank/XP Progress alanlarıyla metin embed üretir: `Commands/leveling.py:1357-1365`.

| Buton | Akış |
|---|---|
| `btn_card` "Rank Kartım" | `defer(ephemeral=True)` → `_fetch_rank_data` → `_render_rank_card`; kart yoksa metin embed, varsa PNG dosyası (ephemeral followup): `Commands/leveling.py:1367-1376` |
| `btn_xp` "XP Durumum" | `defer` → `_fetch_rank_data` → `_xp_embed` ephemeral: `Commands/leveling.py:1378-1383` |
| `btn_lb` "Liderlik Tablosu" | `defer` → XP sıralama sorgusu (metin komutuyla aynı SQL); satır yoksa hata; `LeaderboardView(ctx=None, sender=lambda followup ephemeral, guild, author_id, ephemeral=True)` başlatılır: `Commands/leveling.py:1385-1403` |
| `btn_color` "Renk Değiştir" | `send_modal(RankColorModal)`: `Commands/leveling.py:1405-1407` |
| `btn_bg` "Arkaplan Yükle" | `defer` → token üretimi (hata log+ephemeral hata) → aynı upload linkiyle ephemeral embed+URL butonu (DM yolu yok): `Commands/leveling.py:1409-1425` |
| `btn_reward` "Rol Ödülü Ekle" | `send_modal(RankRewardModal)`: `Commands/leveling.py:1427-1429` |
| `btn_xp_add` "XP Ekle" | `send_modal(RankXpModal(cog, "add"))`: `Commands/leveling.py:1431-1433` |
| `btn_xp_remove` "XP Çıkar" | `send_modal(RankXpModal(cog, "remove"))`: `Commands/leveling.py:1435-1437` |

#### 9.3 Modallar ve onay

- `RankColorModal`: tek alan `hex_input` (zorunlu, max 7). `parse_hex_color` başarısızsa ephemeral hata; başarılıysa `defer` + `_set_rank_color` + onay embed'i: `Commands/leveling.py:1223-1248`.
- `RankRewardModal`: alanlar `level_input` (max 6) ve `role_input` (max 100). Seviye `int<0` veya parse hatası reddedilir; rol `parse_role_ref` ile çözülür. `_do_confirm` metin komutundakiyle aynı `INSERT OR REPLACE INTO level_rewards` + `_load_caches` yapar; önce `RankConfirmView` ile onay sorulur: `Commands/leveling.py:1251-1291`.
- `RankXpModal`: alanlar `user_input` (max 100, `parse_member_ref`) ve `amount_input` (max 12, `>0` şartı). `delta = +amount` (`add`) veya `-amount` (`remove`); `_do_confirm` `_apply_xp_delta` çağırır, `None` sonuç metne dönüşür; onay yine `RankConfirmView` üzerinden: `Commands/leveling.py:1294-1339`.
- `RankConfirmView(owner_id, on_confirm)` (`timeout=60`): `interaction_check` sahip değilse reddeder; ✅ butonu butonları kapatıp `on_confirm(interaction)` sonucunu ephemeral embed ile gönderir ve view'ı durdurur; ❌ hiçbir DB yazımı yapmadan "iptal edildi" gönderir: `Commands/leveling.py:1190-1220`.

### 10. DB şeması kullanımı (özet tablo)

| Tablo | Okuma | Yazma |
|---|---|---|
| `levels` | profil/sıralama/liderlik: `Commands/leveling.py:469-471`, `Commands/leveling.py:487-495`, `Commands/leveling.py:565-568`, `Commands/leveling.py:991-998`, `Commands/leveling.py:1010-1017` | Otomatik XP artışı ve seviye: `Commands/leveling.py:549-563`, `Commands/leveling.py:580-583`; manuel delta: `Commands/leveling.py:465-478` |
| `level_rewards` | cache: `Commands/leveling.py:424-430`; liste: `Commands/leveling.py:808-811` | `INSERT OR REPLACE` / `DELETE`: `Commands/leveling.py:784-787`, `Commands/leveling.py:797-800`, `Commands/leveling.py:1278-1281` |
| `level_ignores` | cache: `Commands/leveling.py:420-421` | `INSERT OR IGNORE` / `DELETE`: `Commands/leveling.py:877-880`, `Commands/leveling.py:891-894` |
| `level_settings` | cache (kanal + min/max): `Commands/leveling.py:433-440` | kanal upsert, kanal NULL, xp_rate upsert: `Commands/leveling.py:908-911`, `Commands/leveling.py:919-922`, `Commands/leveling.py:938-941` |
| `level_multipliers` | cache: `Commands/leveling.py:443-449`; liste: `Commands/leveling.py:853-856` | upsert / delete: `Commands/leveling.py:831-834`, `Commands/leveling.py:842-845` |
| `global_profiles` | rank profili ve liderlik renkleri: `Commands/leveling.py:522-525`, `Commands/leveling.py:992-994`, `Commands/leveling.py:1011-1013` | `color_hex` upsert: `Commands/leveling.py:499-502` |
| `upload_tokens` | — (sıra kontrolü yok; temizlik var) | eski token silme + yeni ekleme: `Commands/leveling.py:508-515` |

### 11. Hata yolları

- Pillow yoksa: rank/level-up metin embed'e düşer; liderlik resmi üretilemez ve komut yolu "Pillow kurulu mu?" der: `Commands/leveling.py:34-38`, `Commands/leveling.py:615-622`, `Commands/leveling.py:725-733`, `Commands/leveling.py:1146`.
- Avatar okuma hataları her yerde yutulur ve kart düz renk avatarla çizilir: `Commands/leveling.py:527-530`, `Commands/leveling.py:597-600`, `Commands/leveling.py:1096-1099`, `Commands/leveling.py:221-227`.
- Font yükleme hataları loglanır ve varsayılan Pillow fontuna düşülür: `Commands/leveling.py:149-151`, `Commands/leveling.py:188-189`, `Commands/leveling.py:340-342`.
- Arka plan dosyası bozuksa loglanır ve lacivert tuval kullanılır (level-up yolunda log bile yok, sessiz `except`): `Commands/leveling.py:120-125`, `Commands/leveling.py:303-305`.
- Token üretimi başarısızsa komut ve panel butonu log + kullanıcıya hata mesajı döner: `Commands/leveling.py:951-955`, `Commands/leveling.py:1412-1416`.
- Level-up duyurusu gönderilemezse hata loglanır, rol ödülü yine de denenir: `Commands/leveling.py:594-633`.
- Rol verme hataları sessizce yutulur: `Commands/leveling.py:630-633`.
- DM gönderimi kapalı kullanıcılarda `rank_bg` kanala 60 sn'lik mesaj düşer: `Commands/leveling.py:967-971`.
- View timeout'larında mesaj düzenleme hatası (`HTTPException`) yutulur: `Commands/leveling.py:1070-1073`.
- Profil bulunamama: `_apply_xp_delta` negatif delta'da `None` döner ve çağıranlar bunu yönetir: `Commands/leveling.py:469-474`, `Commands/leveling.py:1042-1044`, `Commands/leveling.py:1324-1325`. Buna karşılık `add_xp`/`_fetch_rank_data` profilin `INSERT OR IGNORE` sonrası var olduğunu varsayar; satır yine de yoksa `profile["xp"]` erişimi hata verir: `Commands/leveling.py:491`, `Commands/leveling.py:565-572` (bu, DB hatası durumunda ortaya çıkar).

### 12. Riskler ve dikkat noktaları

1. **Tablo kurulumu bu dosyada yok.** `_ensure_level_tables` boştur; tablolar başka yerden gelmezse ilk cache yüklemesi ve tüm sorgular hata verir: `Commands/leveling.py:415-416`, `Commands/leveling.py:420`, `Commands/leveling.py:424`, `Commands/leveling.py:433`, `Commands/leveling.py:443`.
2. **Otomatik seviye atlama tek seviyedir.** Mesaj/ses XP'si tek seferde birden çok seviye için yetse bile yalnızca bir seviye atlanır; kalan XP yeni seviyenin `needed`'ını aşmış hâlde kalır: `Commands/leveling.py:575-583`. (Manuel yol döngülüdür: `Commands/leveling.py:54-56`.)
3. **Ses oturumu anahtarı guild içermez.** Aynı kullanıcı iki sunucuda sesdeyse tek oturum kaydı birbirinin üzerine yazar: `Commands/leveling.py:383`, `Commands/leveling.py:679`, `Commands/leveling.py:685`.
4. **Yetki tutarsızlığı.** Yönetim yazımları metin komutunda `owner`/`administrator` isterken panelde yalnızca guild `administrator` izni yeterli olur ve butonlar modal onayıyla aynı yazımları yapar: `Commands/leveling.py:777`, `Commands/leveling.py:1025`, `Commands/leveling.py:759`, `Commands/leveling.py:1351-1352`, `Commands/leveling.py:1278-1283`, `Commands/leveling.py:1322-1331`.
5. **`rank_color` komutu HEX doğrulaması yapmaz.** Yalnızca `#` öneki ve uzunluk denetlenir; modal yolu regex'li iken komut yolu geçersiz renkleri de DB'ye yazar (çizimde fallback'e düşer): `Commands/leveling.py:977-980`, `Commands/leveling.py:70-75`, `Commands/leveling.py:280-285`.
6. **DM çağrılarında guild varsayımı.** `leaderboard_xp`, `leaderboard_voice` ve `level ...` alt komutlarında `guild_only` yoktur; DM'de `ctx.guild.id` erişimi hata üretir: `Commands/leveling.py:986-988`, `Commands/leveling.py:1005-1007`, `Commands/leveling.py:997`, `Commands/leveling.py:719` (karşılaştır: `rank`'ta `guild_only` vardır: `Commands/leveling.py:710`).
7. **`level add` sonucu None denetimsiz açılır.** Pozitif delta profili yarattığı için pratikte güvenlidir ama `_apply_xp_delta` sözleşmesi `None` da dönebilir: `Commands/leveling.py:461-473`, `Commands/leveling.py:1031-1032`.
8. **Sayfa butonlarında resimsiz düzenleme.** `prev_btn`/`next_btn`/`find_me_btn`, `get_page_content` `None` dönerse `attachments=[None]` ile düzenlemeye çalışır; `start()`'taki koruma bu yollarda yoktur: `Commands/leveling.py:1156`, `Commands/leveling.py:1176`, `Commands/leveling.py:1186`, `Commands/leveling.py:1139-1146`.
9. **Sabit yollar.** Arka plan kökü dosyanın iki üstünün `../foxy-bg`'sidir ve fontlar `Data/fonts` altından beklenir; taşınma/yeniden adlandırma sessizce yedek görünüme düşürür: `Commands/leveling.py:117`, `Commands/leveling.py:146`, `Commands/leveling.py:294`, `Commands/leveling.py:336`. Upload linki de sabit domain olarak iki yerde tekrarlanır: `Commands/leveling.py:957`, `Commands/leveling.py:1417`.
10. **Önbellek tam reload maliyeti.** Her yazma, dört tablonun tamamını yeniden okur; zincirleme yönetim işlemlerinde tekrarlı tam yükleme oluşur: `Commands/leveling.py:418-449`.
11. **`level channel remove` var olmayan satırda başarı mesajı verir.** UPDATE hiç satır güncellemese bile onay gönderilir: `Commands/leveling.py:919-924`.
12. **Token tek kullanımlık iddiası koddan tam doğrulanamaz.** Kullanıcıya "tek kullanımlık" denir; bu dosyada token tüketimi yoktur, yalnızca süresi dolan/eski token temizliği ve 15 dk ekleme vardır; tüketim muhtemelen web tarafındadır: `Commands/leveling.py:504-515`, `Commands/leveling.py:960`.

### 13. Hızlı fonksiyon dizini

- Modül: `_get_xp_needed` (`Commands/leveling.py:41`), `compute_xp_after` (`Commands/leveling.py:49`), `parse_hex_color` (`Commands/leveling.py:70`), `_parse_snowflake_ref` (`Commands/leveling.py:78`), `parse_role_ref` (`Commands/leveling.py:89`), `parse_member_ref` (`Commands/leveling.py:103`), `_generate_levelup_card_sync` (`Commands/leveling.py:112`), `_generate_leaderboard_image_sync` (`Commands/leveling.py:161`), `_render_rank_card_sync` (`Commands/leveling.py:265`).
- `Leveling`: `__init__` (`Commands/leveling.py:374`), `cog_load` (`Commands/leveling.py:391`), `cog_unload` (`Commands/leveling.py:398`), `cleanup_xp_cd` (`Commands/leveling.py:403`), `db` (`Commands/leveling.py:410`), `_ensure_level_tables` (`Commands/leveling.py:415`), `_load_caches` (`Commands/leveling.py:418`), `_get_setting` (`Commands/leveling.py:451`), `_apply_xp_delta` (`Commands/leveling.py:458`), `_fetch_rank_data` (`Commands/leveling.py:481`), `_set_rank_color` (`Commands/leveling.py:498`), `_create_rank_bg_token` (`Commands/leveling.py:504`), `_render_rank_card` (`Commands/leveling.py:518`), `add_xp` (`Commands/leveling.py:535`), `on_message` (`Commands/leveling.py:636`), `on_voice_state_update` (`Commands/leveling.py:660`), `sync_voice_times` (`Commands/leveling.py:691`), komutlar §7'de.
- View/Modal: `LeaderboardView` metodları (`Commands/leveling.py:1049-1186`), `RankConfirmView` (`Commands/leveling.py:1193-1220`), `RankColorModal` (`Commands/leveling.py:1231-1248`), `RankRewardModal` (`Commands/leveling.py:1260-1291`), `RankXpModal` (`Commands/leveling.py:1303-1339`), `RankPanelView` (`Commands/leveling.py:1346-1437`), `setup` (`Commands/leveling.py:1440`).

---

## 03 — `Commands/fun.py`: Fun Cog'u

> Kapsam: Bu parça yalnızca `Commands/fun.py` dosyasını belgeler. Kod değiştirilmedi. Tüm teknik iddialar `Commands/fun.py:<satır>` biçiminde aynı dosyaya referanslanmıştır; dosya dışı davranışlara (ör. `core/checks.py`, `core/utils.py`, `Economy` cog'u ve `bot.db` arayüzünün iç işleyişi) ilişkin iddialar, bu dosyada yalnızca çağrı/ithal düzeyinde görülebildiği kadarıyla sınırlıdır (Commands/fun.py:10, Commands/fun.py:24, Commands/fun.py:350, Commands/fun.py:753).

### 1. Genel bakış

- Dosyanın kendi açıklaması, içeriğini "tepki GIF'leri, oyunlar, istatistikler, anket vs." olarak tanımlar (Commands/fun.py:3-8).
- Dosya açıklaması ayrıca trivia ödülünün ekonomi sistemine SQL üzerinden bağlandığını söyler (Commands/fun.py:7).
- Cog sınıfı `Fun(commands.Cog)` olarak tanımlanmıştır ve kategori adı `"Eğlence ve Araçlar"`, kategori emojisi `"🎮"` sabitleridir (Commands/fun.py:81-83).
- Aynı kategori bilgileri cog örneği oluşturulurken de (`__init__`) yeniden atanır (Commands/fun.py:88-91).
- Modül, `Data/answers.json` ve `Data/ragepoints.json` yollarını `ANSWERS_FILE` ve `RAGE_FILE` sabitleriyle tanımlar (Commands/fun.py:30-31); ancak bu parçada yalnızca `ANSWERS_FILE` okunur, `RAGE_FILE`'nin kullanıldığı bir satır yoktur (Commands/fun.py:94-95).
- `core.utils` içinden `json_load, json_save` ithal edilmiştir (Commands/fun.py:24); bu parçada bu iki adın kullanıldığı başka bir satır yoktur (Commands/fun.py:24).
- `core.checks` içinden `kumiho_check` ithal edilmiştir ve komut izinleri bu dekoratörün `"public"` / `"owner"` dizgeleriyle ifade edilmiştir (Commands/fun.py:10, Commands/fun.py:167, Commands/fun.py:180).

### 2. Sınıflar

| Sınıf | Satır aralığı | Ne yapar | Kim oluşturur/çağırır |
|---|---|---|---|
| `FunMemberSelectView(discord.ui.View)` | Commands/fun.py:34-78 | Üye seçimi için `UserSelect` menüsü (60 sn zaman aşımı); seçilen üyeyle `slap` veya başka bir tepki eylemini tetikler (Commands/fun.py:35-41, Commands/fun.py:52-57) | `Fun.slap` (Commands/fun.py:795) ve `Fun._send_reaction` (Commands/fun.py:820) |
| `Fun(commands.Cog)` | Commands/fun.py:81-1019 | Dosyadaki bütün eğlence komutlarını, yardımcıları ve hata işleyicisini barındıran cog (Commands/fun.py:81-86) | Modül düzeyi `setup(bot)` (Commands/fun.py:1022-1023) |

#### 2.1 `FunMemberSelectView`

| Fonksiyon | Satır | Parametreler / dönüş | Açıklama ve çağıran |
|---|---|---|---|
| `__init__(action, cog, ctx, reason=None)` | Commands/fun.py:35-41 | `action: str`, `cog`, `ctx`, `reason: str = None`; dönüş yok | 60 saniyelik view zaman aşımını üst sınıfa iletir; `action`, `cog`, `ctx`, `reason` ve başlangıçta `None` olan `message` alanlarını saklar (Commands/fun.py:35-41). `slap` bağlamında `reason` ile, `_send_reaction` bağlamında `reason` olmadan kurulur (Commands/fun.py:795, Commands/fun.py:820). |
| `on_timeout()` | Commands/fun.py:43-50 | Parametre/dönüş yok (`async`) | Tüm alt bileşenleri devre dışı bırakır ve `message` varsa view'i yeniden düzenler; `discord.HTTPException` yutulur (Commands/fun.py:44-50). Discord.py çerçevresi tarafından view zaman aşımında çağrılır (Commands/fun.py:43). |
| `select_user(interaction, select)` | Commands/fun.py:58-78 | `interaction: discord.Interaction`, `select: discord.ui.UserSelect`; dönüş yok (`async`) | `UserSelect` geri çağrısıdır (Commands/fun.py:52-58). Önce etkileşimi ephemeral olarak erteler (Commands/fun.py:59); etkileşim kullanıcısı komutu yazan kişi değilse ephemeral ret mesajı gönderir (Commands/fun.py:60-61); seçilen kullanıcı `discord.Member` değilse sunucu üyeliği yoksa ret mesajı gönderir (Commands/fun.py:63-67); menü mesajını siler (Commands/fun.py:69); `action == "slap"` ise `Fun.slap.callback`'i `reason` ile çağırır, değilse `getattr(cog, action)` üzerinden ilgili cog metodunun callback'ini çağırır, metod yoksa "Bilinmeyen eylem" mesajını kanala gönderir (Commands/fun.py:71-78). |

#### 2.2 `Fun` — yardımcı/yaşam döngüsü metotları

| Fonksiyon | Satır | Parametreler / dönüş | Ne yapar; kim çağırır |
|---|---|---|---|
| `__init__(bot)` | Commands/fun.py:88-98 | `bot: commands.Bot`; dönüş yok | Kategori/etiket alanlarını ve `self.bot`'u ayarlar (Commands/fun.py:89-91); `Data/answers.json` dosyasını `json.load` ile okuyup `self.answers` listesini doldurur (Commands/fun.py:94-95); dosya yoksa (`FileNotFoundError`) varsayılan `["Yes", "No", "Maybe", "Ask again later"]` listesini kullanır ve uyarı loglar (Commands/fun.py:96-98). `setup` tarafından `Fun(bot)` olarak çağrılır (Commands/fun.py:1023). |
| `cog_command_error(ctx, error)` | Commands/fun.py:100-105 | `ctx: commands.Context`, `error: Exception`; dönüş yok (`async`) | Cog düzeyinde hata işleyicisidir. `CommandOnCooldown` ise kalan süreyi tek ondalıklı saniye olarak kullanıcıya bildirir; değilse hatayı `log.exception` ile kaydeder ve genel bir hata mesajı gönderir (Commands/fun.py:101-105). Discord.py çerçevesi tarafından bu cog'daki komut hatalarında çağrılır (Commands/fun.py:100). |
| `get_reaction_gif(action)` | Commands/fun.py:111-160 | `action: str`; dönüş `str` (GIF URL'si) (`async`) | Aksiyon GIF URL'si üretir. `lick`/`boop` için otakugifs.xyz yolunu, `hug` ve diğerleri için nekos.best yolunu seçer (Commands/fun.py:141-146), 5 saniye zaman aşımıyla GET atar (Commands/fun.py:149-150), başarılı yanıtta otakugifs için `data["url"]`, nekos.best için `results[0]["url"]` döner (Commands/fun.py:151-157); aksiyon bazlı Giphy yedek URL'leri tanımlar (Commands/fun.py:120-139); istek/yanıt hatası yutulursa aksiyona özgü yedeği, o da yoksa genel Giphy yedeğini döner (Commands/fun.py:158-160). Çağıranlar: `slap` (Commands/fun.py:806), `_send_reaction` (Commands/fun.py:823), `cry` (Commands/fun.py:954), `laugh` (Commands/fun.py:968), `blush` (Commands/fun.py:982), `yeet` (Commands/fun.py:998), `dance` (Commands/fun.py:1012). |
| `_reaction_embed(desc, color)` | Commands/fun.py:779-782 | `desc: str`, `color: tuple`; dönüş `discord.Embed` | Verilen metin ve RGB üçlüsünden yalnızca açıklamalı bir embed oluşturur (Commands/fun.py:779-782). Çağıranlar: `slap` (Commands/fun.py:807), `_send_reaction` (Commands/fun.py:825), `cry` (Commands/fun.py:959), `laugh` (Commands/fun.py:973), `blush` (Commands/fun.py:986), `yeet` (Commands/fun.py:1003), `dance` (Commands/fun.py:1017). |
| `_send_reaction(ctx, action, member, self_msg, other_msg, color)` | Commands/fun.py:813-827 | `ctx`, `action`, `member`, `self_msg`, `other_msg`, `color`; dönüş: üye yoksa view mesajı, varsa `None` (`async`) | Ortak tepki akışıdır. `member` yoksa üye seçim menüsünü (`FunMemberSelectView`) gönderip döner (Commands/fun.py:814-822); varsa GIF'i alıp hedef kendisi ise `self_msg`, değilse `other_msg` metniyle embed gönderir (Commands/fun.py:823-827). Çağıranlar: `hug` (Commands/fun.py:834), `pat` (Commands/fun.py:844), `kiss` (Commands/fun.py:854), `cuddle` (Commands/fun.py:864), `bite` (Commands/fun.py:874), `punch` (Commands/fun.py:884), `poke` (Commands/fun.py:894), `lick` (Commands/fun.py:904), `boop` (Commands/fun.py:914), `tickle` (Commands/fun.py:924), `wave` (Commands/fun.py:934), `highfive` (Commands/fun.py:944). |
| `check(m)` (iç içe, `trivia` içinde) | Commands/fun.py:737-742 | `m: discord.Message`; dönüş `bool` | Trivia cevap filtresi: yazarın komutu yazan kişi, kanalın aynı kanal ve içeriğin (`upper`) `"A"`, `"B"`, `"C"` veya `"D"` olmasını koşul koşar (Commands/fun.py:737-742). `trivia` içinden `bot.wait_for("message", check=check, timeout=15.0)` ile çağrılır (Commands/fun.py:745). |
| `setup(bot)` (modül düzeyi) | Commands/fun.py:1022-1023 | `bot: commands.Bot`; dönüş yok (`async`) | `Fun(bot)` örneğini `bot.add_cog` ile kaydeder (Commands/fun.py:1022-1023). Discord.py extension yükleme sözleşmesinin giriş noktasıdır (Commands/fun.py:1022-1023). |

### 3. Komut desenleri: izinler, cooldown ve hata yolu

- Bu dosyadaki çoğu komut `@kumiho_check("public")` ve `@commands.cooldown(1, 5.0, commands.BucketType.user)` ikilisini taşır; ör. `8ball` (Commands/fun.py:165-169), `joke` (Commands/fun.py:235-239), `meme` (Commands/fun.py:506-510) aynı deseni kullanır.
- Sapmalar: `choose` 3 saniyelik cooldown kullanır (Commands/fun.py:642-646); `trivia` 10 saniyelik cooldown kullanır (Commands/fun.py:686-690); `say` izin olarak `"owner"` kullanır (Commands/fun.py:179-182); `rage` grubu ve alt komutları dosyada `kumiho_check` dekoratörü taşımaz (Commands/fun.py:337-338, Commands/fun.py:364, Commands/fun.py:386, Commands/fun.py:412).
- Cooldown'a giren hatalar cog işleyicisine düşer: `CommandOnCooldown` durumunda kalan süre kullanıcıya bildirilir (Commands/fun.py:100-102).
- Cog işleyicisi cooldown dışı hataları loglayıp genel mesaj gönderir (Commands/fun.py:103-105); bu nedenle kendi içinde `try/except` taşıyan komutlar dışındaki beklenmedik hatalar da bu genel mesaja dönüşür (Commands/fun.py:100-105).

### 4. Metin komutları

#### 4.1 `8ball` — sihirli küre

- Ad/kayıt: `@commands.command(name="8ball")`; iç fonksiyon adı `_8ball` (Commands/fun.py:165-169).
- Kullanım/akış: `question` yoksa kullanım mesajı gönderir; varsa `self.answers` listesinden rastgele yanıt seçip soru/yanıt alanlı embed gönderir (Commands/fun.py:169-178).
- Parametreler: `ctx`, `*, question: str = None` (Commands/fun.py:169).
- İzin/cooldown: `kumiho_check("public")`, 1 komut / 5 saniye / kullanıcı kovası (Commands/fun.py:167-168).
- Harici API: Yok; yanıtlar yerel dosyadan veya varsayılan listeden gelir (Commands/fun.py:94-98).
- Hata yolları: `self.answers` boşsa `random.choice` hata üretir ve cog genel hata mesajına düşer; dosyada bu duruma özgü koruma yoktur (Commands/fun.py:173, Commands/fun.py:103-105).

#### 4.2 `say` — botu konuşturma / webhook taklidi

- Ad/kayıt: `@commands.command()`; komut adı fonksiyon adından (`say`) türetilir (Commands/fun.py:179-182).
- Kullanım: `{prefix}say <mesaj>` veya `{prefix}say @kullanıcı <mesaj>` (Commands/fun.py:183-185).
- Parametreler: `ctx`, `target: str = None`, `*, message: str = None` (Commands/fun.py:182).
- İzin/cooldown: Dekoratör düzeyinde `@kumiho_check("owner")` ve 1/5 sn/kullanıcı cooldown vardır (Commands/fun.py:180-181). Buna ek olarak gövde içinde `OWNER_ID` ortam değişkeni, `ctx.bot.is_owner` ve sunucu sahibi/yönetici kontrolüyle ikinci bir yetki hesabı yapar (Commands/fun.py:193-196).
- Akış (taklit yolu): `target` bir üyeye çevrilebiliyor, kullanıcı yetkili (`is_authorized`) ve `message` dolu ise komut mesajını siler (Commands/fun.py:188-202), kullanıcının avatarını PNG/256 bayt olarak okumaya çalışır (Commands/fun.py:204-210), kanal webhook'unu kullanıcının adıyla oluşturup mesajı gönderir ve `finally` ile webhook'u siler (Commands/fun.py:212-221).
- Akış (düz yol): Koşul sağlanmazsa `target` ve `message` birleştirilip botun kendisi tarafından gönderilir; komut mesajı silinmeye çalışılır (Commands/fun.py:228-234).
- Harici arayüz: Discord webhook API'si (`create_webhook`/`webhook.send`/`webhook.delete`) kullanılır ve dosya içi yorum WebP'nin 415 hatası vereceğini belirtir (Commands/fun.py:206-221).
- Hata yolları: Mesaj silme hataları (`Forbidden`/`NotFound`/`HTTPException`) yutulur (Commands/fun.py:200-202, Commands/fun.py:231-233); avatar okuma hatası loglanır ve `None` avatarla devam edilir (Commands/fun.py:208-210); webhook `Forbidden` veya genel istisnada kullanıcıya düz bot mesajına düşülür (Commands/fun.py:222-227).
- Risk: Düz yolun yetki koşulu, taklit yolundan farklıdır; dosyadaki okumayla düz yol, yetkili olmayan bir çağrıda bile (`message` yoksa veya hedef üye değilse) bot adına mesaj gönderir (Commands/fun.py:198, Commands/fun.py:228-234). Dış kapı `kumiho_check("owner")` olduğu için bu yolun gerçekten kimlere açık olduğu bu dosya dışındaki kontrolün semantiğine bağlıdır (Commands/fun.py:180).

#### 4.3 `joke` — rastgele şaka

- Ad/kayıt: `@commands.command()` (Commands/fun.py:235-239).
- Kullanım/akış: Parametresiz; JokeAPI'den `Any?safe-mode` şakasını alır, `type == "single"` ise tek satırlık şakayı, değilse `setup`/`delivery` çiftini gönderir (Commands/fun.py:239-249).
- Parametreler: yalnızca `ctx` (Commands/fun.py:239).
- İzin/cooldown: `public`, 1/5 sn/kullanıcı (Commands/fun.py:237-238).
- Harici API: `https://v2.jokeapi.dev/joke/Any?safe-mode`, 5 sn zaman aşımı (Commands/fun.py:241-244).
- Hata yolları: `resp.raise_for_status()` ve JSON erişimi korunmasızdır; HTTP/JSON hataları cog genel hata mesajına düşer (Commands/fun.py:243-249, Commands/fun.py:103-105).

#### 4.4 `mock` — alaycı büyük/küçük harf

- Ad/kayıt: `@commands.command()` (Commands/fun.py:250-254).
- Kullanım/akış: `message` yok ve yanıtlanan mesaj yoksa kullanım mesajı gönderir (Commands/fun.py:256-257); yanıt varsa yanıtlanan mesajın içeriğini alır (Commands/fun.py:258-260); metni dönüşümlü büyük/küçük harfe çevirip `mention_author=False` ile yanıt olarak gönderir (Commands/fun.py:261-262).
- Parametreler: `ctx`, `*, message: str = None` (Commands/fun.py:254).
- İzin/cooldown: `public`, 1/5 sn/kullanıcı (Commands/fun.py:252-253).
- Harici API: Yok; yalnızca Discord mesaj çekme (`fetch_message`) kullanılır (Commands/fun.py:259).
- Hata yolları: `fetch_message` korunmasız çağrılır; yanıtlanan mesaj silinmişse hata cog genel mesajına düşer (Commands/fun.py:259, Commands/fun.py:103-105).

#### 4.5 `love` — aşk ölçer

- Ad/kayıt: `@commands.command()` (Commands/fun.py:263-267).
- Kullanım/akış: `f.love <user> [user2]`; ilk kullanıcı yoksa kullanım mesajı, ikinci kullanıcı yoksa kendini (`ctx.author`) varsayar (Commands/fun.py:273-280).
- Parametreler: `ctx`, `user: discord.Member = None`, `user2: discord.Member = None` (Commands/fun.py:267-272).
- İzin/cooldown: `public`, 1/5 sn/kullanıcı (Commands/fun.py:265-266).
- Akış ayrıntısı: Sabit bir `lovers` sözlüğündeki kullanıcı kimlik çiftleri karşılıklı eşleşirse ya da iki taraf aynı kişi ise yüzde 100 yazılır; aksi hâlde 0-100 rastgele yüzde üretilir (Commands/fun.py:282-310). Yüzde dilimlerine göre renk/yargı seçilir ve embed gönderilir (Commands/fun.py:312-328); aynı kişi ise kendini sevme notu, yüzde 100 ise evlilik esprili ek mesaj gönderilir (Commands/fun.py:330-333).
- Harici API: Yok (Commands/fun.py:267-333).
- Risk: Eşleşme sözlüğü kişisel kullanıcı kimliklerini kaynak koda gömer (Commands/fun.py:282-287); bu, amaçlı bir "easter egg" olsa da kimliklerin sürüm kontrolünde kalması riski taşır (Commands/fun.py:282-287).

### 5. `rage` grubu — ragebait puanları (SQL)

- Kayıt: `@commands.group(name="rage", aliases=["ragebait", "rb"], invoke_without_command=True)`; grup gövdesi parametresiz çağrıldığında puan ekleme akışını çalıştırır (Commands/fun.py:337-341). Grupta dekoratör olarak yalnızca cooldown vardır; `kumiho_check` yoktur (Commands/fun.py:337-338).
- Kalıcılık: Puanlar `bot.db` üzerinden `ragepoints(guild_id, user_id, points)` tablosunda tutulur; kimlikler metin olarak parametrelenir (Commands/fun.py:349-357).

| Komut | Kullanım | Parametreler | Akış | İzin / cooldown | Hata ve risk |
|---|---|---|---|---|---|
| `rage` (grup, `rage_group`) | `f.rage @user [amount]` (Commands/fun.py:343-347) | `member=None`, `amount=5` (kwonly) (Commands/fun.py:339-341) | Üye yoksa kullanım; yoksa mevcut puanı okuyup `amount` ekleyerek `INSERT OR REPLACE` ile yazar ve yeni toplamı duyurur (Commands/fun.py:346-362) | `kumiho_check` yok; grupta 1/5 sn/kullanıcı (Commands/fun.py:337-338) | `ctx.guild` varsayılır; DM bağlamında `ctx.guild.id` hata üretir (Commands/fun.py:349). `amount` için alt sınır/üst sınır denetimi yoktur ve negatif değer puanı azaltabilir (Commands/fun.py:352). Oku-ekle-yaz akışı eşzamanlılık kilidi olmadan yapılır (Commands/fun.py:350-357). |
| `rage list` (`rage_list`) | `{prefix}list` (docstring; gerçek tetik `rage list`) (Commands/fun.py:364-366) | yalnızca `ctx` (Commands/fun.py:365) | En yüksek 10 kaydı çeker; kayıt yoksa bilgi mesajı, varsa sıralı leaderboard embed'i gönderir; sunucuda olmayan kimlikler `Unknown (<id>)` olarak gösterilir (Commands/fun.py:367-384) | Alt komutta `kumiho_check`/cooldown dekoratörü yoktur (Commands/fun.py:364) | `int(uid)` dönüşümü korunmasızdır; bozuk kimlik satırı hata üretir (Commands/fun.py:378-381). |
| `rage remove` (`rage_remove`) | `f.rage remove @user <amount>` (Commands/fun.py:390-392) | `member=None`, `amount=None` (Commands/fun.py:387-389) | Üye/miktar yoksa kullanım; kayıt yoksa "puanı yok" mesajı; varsa `max(0, current - amount)` ile taban 0'a çekerek günceller (Commands/fun.py:391-410) | Alt komutta `kumiho_check`/cooldown dekoratörü yoktur (Commands/fun.py:386) | Negatif `amount`, çıkarmak yerine puan ekler (Commands/fun.py:400). DM bağlamında `ctx.guild.id` varsayımı aynı riski taşır (Commands/fun.py:393). |
| `rage set` (`rage_set`) | `f.rage set @user <amount>` (Commands/fun.py:416-418) | `member=None`, `amount=None` (Commands/fun.py:413-415) | Üye/miktar yoksa kullanım; yoksa `INSERT OR REPLACE` ile değeri doğrudan yazar ve duyurur (Commands/fun.py:417-425) | Alt komutta `kumiho_check`/cooldown dekoratörü yoktur (Commands/fun.py:412) | Negatif/son derece büyük değer denetimi yoktur (Commands/fun.py:421-424); yetki kapısı dosyada görünmediği için puanların kimler tarafından yazılabileceği bu dosyadan doğrulanamaz (Commands/fun.py:386-425). |

### 6. Sayaç komutları (`howgay`, `howaustic`, `iq`)

| Komut | Kullanım/akış | Parametreler | İzin/cooldown | Notlar |
|---|---|---|---|---|
| `howgay` | Parametresiz kullanımda kendini, üye verilirse onu hedefler; 0-100 rastgele yüzde ve dilime bağlı yargı cümlesiyle gökkuşağı tonlu embed gönderir (Commands/fun.py:428-452) | `user: discord.Member = None` (Commands/fun.py:432) | `public`, 1/5 sn/kullanıcı (Commands/fun.py:430-431) | Harici API yok; renk de rastgele üretilir (Commands/fun.py:439-441). |
| `howaustic` (alias `howautistic`) | `howgay` ile aynı kalıptadır; otizm oranı ve hiperodaklanma temalı yargı cümleleri kullanır (Commands/fun.py:453-477) | `user: discord.Member = None` (Commands/fun.py:457) | `public`, 1/5 sn/kullanıcı (Commands/fun.py:455-456) | Engellilikle ilgili alaycı etiketleme, şaka bağlamı dışında rahatsız edici bulunabilir; dosya bu metinleri sabitler (Commands/fun.py:462-473). |
| `iq` | Hedef üyenin kimliği ve gün sayısıyla tohumlanan `random` ile aynı gün boyunca sabit 50-150 arası değer üretir; aralıklara göre yargı cümleli embed gönderir (Commands/fun.py:482-503) | `member: discord.Member = None` (Commands/fun.py:482) | `public`, 1/5 sn/kullanıcı (Commands/fun.py:480-481) | `random.seed(member.id + gün)` küresel rasgele durumunu değiştirir ve sonra `random.seed()` ile sıfırlar; eşzamanlı diğer rasgele kullanımları etkileyebilecek küresel yan etki taşır (Commands/fun.py:485-487). |

### 7. Oyunlar ve API komutları

#### 7.1 `meme` (Reddit meme'i)

- Ad/izin/cooldown: `name="meme"`, `public`, 1/5 sn/kullanıcı (Commands/fun.py:506-510).
- Akış: meme-api.com'dan rastgele meme JSON'ı alır; başlık, gönderi bağlantısı, görsel URL'si, upvote sayısı ve subreddit bilgisiyle embed gönderir (Commands/fun.py:512-527).
- Parametreler: yalnızca `ctx` (Commands/fun.py:510).
- Harici API: `https://meme-api.com/gimme`, 5 sn zaman aşımı (Commands/fun.py:514).
- Hata yolları: HTTP 200 dışı yanıtta erken "Failed to fetch meme" mesajı; genel istisnalar loglanıp aynı mesaj gönderilir (Commands/fun.py:515-530).

#### 7.2 `cat` (alias `meow`) ve `dog` (alias `woof`)

- Ad/izin/cooldown: `cat`/`meow` ve `dog`/`woof`, `public`, 1/5 sn/kullanıcı (Commands/fun.py:531-535, Commands/fun.py:555-559).
- Akış: `cat`, TheCatAPI'den ilk görsel URL'sini; `dog`, dog.ceo'dan `data["message"]` görsel URL'sini embed görseli olarak gönderir (Commands/fun.py:538-551, Commands/fun.py:562-575).
- Parametreler: yalnızca `ctx` (Commands/fun.py:535, Commands/fun.py:559).
- Harici API: `https://api.thecatapi.com/v1/images/search` (Commands/fun.py:539) ve `https://dog.ceo/api/breeds/image/random` (Commands/fun.py:563); ikisinde de 5 sn zaman aşımı (Commands/fun.py:539, Commands/fun.py:563).
- Hata yolları: HTTP 200 dışı yanıt erken mesajla biter, genel istisnalar loglanır: `cat` (Commands/fun.py:540-554), `dog` (Commands/fun.py:564-578).

#### 7.3 `coinflip` (alias `cf`), `roll` (alias `dice`), `rps`, `choose` (alias `choice`)

| Komut | Kullanım ve parametreler | Akış | İzin/cooldown | Hata yolları |
|---|---|---|---|---|
| `coinflip` / `cf` | Parametresiz (Commands/fun.py:583-584) | `["Heads 🪙", "Tails 🪙"]` listesinden rastgele seçim yapıp altın renkli embed gönderir (Commands/fun.py:585-592) | `public`, 1/5 sn/kullanıcı (Commands/fun.py:581-582) | Özel hata yolu yok; beklenmedik hata cog mesajına düşer (Commands/fun.py:100-105). |
| `roll` / `dice` | `sides: int = 6` (Commands/fun.py:597) | `sides < 2` ise reddeder; değilse 1-`sides` arası sonuçla embed gönderir (Commands/fun.py:599-608) | `public`, 1/5 sn/kullanıcı (Commands/fun.py:595-596) | Üst sınır denetimi yoktur; çok büyük `sides` kabul edilir (Commands/fun.py:599-601). |
| `rps` | `choice: str = None` (Commands/fun.py:613) | Seçim yoksa kullanım; `rock/paper/scissors` dışındaysa reddeder; bot seçimini rastgele belirleyip kazanma kurallarına göre sonuç embed'i gönderir (Commands/fun.py:615-641) | `public`, 1/5 sn/kullanıcı (Commands/fun.py:611-612) | Geçersiz seçim için kullanıcı mesajı vardır; ek istisna yolu yoktur (Commands/fun.py:617-620). |
| `choose` / `choice` | `*, choices: str = None` (Commands/fun.py:646) | Virgülle ayrılmış en az iki seçenek ister, `strip` edilmiş seçeneklerden rastgele birini duyurur (Commands/fun.py:648-653) | `public`, 1/3 sn/kullanıcı (Commands/fun.py:644-645) | Seçenek sayısı 2'den azsa reddeder (Commands/fun.py:650-652). |

#### 7.4 `fact` — rastgele ilginç bilgi

- Ad/izin/cooldown: `name="fact"`, `public`, 1/5 sn/kullanıcı (Commands/fun.py:654-658).
- Akış: uselessfacts API'sinden İngilizce rastgele bilgi almaya çalışır; başarısızsa yerleşik beş yedek bilgiden birini seçer ve embed gönderir (Commands/fun.py:659-685).
- Parametreler: yalnızca `ctx` (Commands/fun.py:658).
- Harici API: `https://uselessfacts.jsph.pl/api/v2/facts/random?language=en`, 5 sn zaman aşımı (Commands/fun.py:670-673).
- Hata yolları: İstek istisnası ve metin yokluğu yedek bilgiye düşer (Commands/fun.py:677-680).

#### 7.5 `trivia` — çoktan seçmeli bilgi oyunu ve ekonomi ödülü

- Ad/izin/cooldown: `name="trivia"`, `public`, 1/10 sn/kullanıcı (Commands/fun.py:686-690).
- Akış:
  1. Open Trivia Database'den tek çoktan seçmeli soru almaya çalışır; `response_code == 0` değilse veya istek başarısızsa üç yerleşik yedek sorudan birini kullanır (Commands/fun.py:692-716).
  2. Soru ve seçeneklerdeki HTML kaçışlarını çözer, seçenekleri karıştırıp doğru cevabın `A`-`D` harfini hesaplar (Commands/fun.py:718-729).
  3. Soru embed'ini gönderir ve 15 saniye içinde aynı yazar/kanaldan `A`-`D` mesajı bekler (Commands/fun.py:731-745).
  4. Doğru cevapta `Economy` cog'unun `add_wallet(guild_id, user_id, 100)` metoduyla 100 coin ödülü vermeye çalışır; yanlışsa yalnızca sonuç embed'i güncellenir (Commands/fun.py:748-767).
  5. Zaman aşımında doğru cevabı gösteren kırmızı embed ile mesaj düzenlenir (Commands/fun.py:769-775).
- Parametreler: yalnızca `ctx` (Commands/fun.py:690).
- Harici API/ara yüzler: `https://opentdb.com/api.php?amount=1&type=multiple`, 5 sn zaman aşımı (Commands/fun.py:704-707); `bot.wait_for("message", ...)` (Commands/fun.py:745); `Economy.add_wallet` çağrısı (Commands/fun.py:750-753).
- Hata yolları: API hatası/isistek istisnası yedek soruya düşer (Commands/fun.py:702-716); ödül verme istisnası uyarı olarak loglanır (Commands/fun.py:752-755); cevap zaman aşımı ayrı yönetilir (Commands/fun.py:769-773).
- Riskler: Cooldown 10 saniye iken bekleme süresi 15 saniyedir, dolayısıyla aynı kullanıcı üst üste trivia başlatıp iki beklemeyi çakıştırabilir (Commands/fun.py:689, Commands/fun.py:745). Ödül çağrısı başarısız olsa bile embed "You won 100 coins!" der; kullanıcıya ödülün reddedildiğine dair bilgi verilmez (Commands/fun.py:752-761). Cevap filtresi yazar+kanal+tek harf ile sınırlıdır, bu nedenle aynı kanaldaki aynı kullanıcının araya girecek tek harfli mesajları cevap sayılabilir (Commands/fun.py:737-745).

### 8. Tepki (reaction) komutları

#### 8.1 Ortak akış ve harici GIF servisleri

- Ortak GIF alınan yol: `get_reaction_gif(action)`; `lick`/`boop` otakugifs.xyz'den, diğerleri nekos.best'ten istenir ve Giphy yedekleri kullanılır (Commands/fun.py:120-160).
- Menülü yol (`_send_reaction`): Üye yoksa `FunMemberSelectView` ile seçim istenir; seçimde `_send_reaction`, `action` adına karşılık gelen cog metodunun callback'ini çağırır (Commands/fun.py:814-822, Commands/fun.py:73-78).
- Menü güvenliği: Menüyü yalnızca komutu yazan kişi kullanabilir; seçim `defer` edildikten sonra bu kontrol yapılır ve yetkisiz etkileşim ephemeral mesajla reddedilir (Commands/fun.py:58-61). Menü mesajı, seçim sonrası `interaction.message.delete()` ile silinir (Commands/fun.py:69).
- `slap` menülü yolu ayrıca `reason` parametresini view üzerinden callback'e taşır (Commands/fun.py:71-72, Commands/fun.py:795).
- Bütün tepki komutları `public` izinlidir ve 1/5 sn/kullanıcı cooldown taşır; ör. `slap` (Commands/fun.py:785-786), `hug` (Commands/fun.py:830-831), `dance` (Commands/fun.py:1008-1009).
- GIF isteği 5 saniye zaman aşımıyla yapılır ve tarayıcı-benzeri `User-Agent` başlığı gönderilir (Commands/fun.py:113-119, Commands/fun.py:149-150); istek hatası yutulup Giphy yedeğine dönülür (Commands/fun.py:158-160).

#### 8.2 `slap` — menülü/özel akış

- Ad/izin/cooldown: `name="slap"`, `public`, 1/5 sn/kullanıcı (Commands/fun.py:783-787).
- Parametreler: `member: discord.Member = None`, `*, reason: str = None` (Commands/fun.py:787).
- Akış: Üye yoksa `"Kimi tokatlayacaksın?"` menüsünü gönderip view mesajını döner (Commands/fun.py:789-797); üye varsa rastgele tokat cümlelerinden birini, varsa `Reason:` satırını ve slap GIF'ini embed ile gönderir (Commands/fun.py:798-811).
- Harici API: `get_reaction_gif("slap")` üzerinden nekos.best/Giphy yolu (Commands/fun.py:806, Commands/fun.py:143-146).

#### 8.3 `_send_reaction` kullanan komutlar

Ortak gövde: Her biri `member` parametresiyle `_send_reaction` çağırır; üye yoksa menü, üye kendisi ise kendi kendine eylem metni, başkası ise hedefli metin üretilir (Commands/fun.py:813-827). Aşağıdaki satırlar her komutun kendi metin/renk seçimidir.

| Komut (alias yok) | Satır | Eylem anahtarı | Parametre | Kendi kendine / hedef metni özü | Embed rengi (RGB) |
|---|---|---|---|---|---|
| `hug` | Commands/fun.py:828-837 | `hug` | `member=None` (Commands/fun.py:832) | "hugged themselves" / "super warm hug" (Commands/fun.py:834-837) | (255, 100, 203) (Commands/fun.py:837) |
| `pat` | Commands/fun.py:838-847 | `pat` | `member=None` (Commands/fun.py:842) | "patted their own head" / "gently patted" (Commands/fun.py:844-847) | (255, 203, 100) (Commands/fun.py:847) |
| `kiss` | Commands/fun.py:848-857 | `kiss` | `member=None` (Commands/fun.py:852) | "kissed the mirror" / "kissed ... lovingly" (Commands/fun.py:854-857) | (255, 100, 203) (Commands/fun.py:857) |
| `cuddle` | Commands/fun.py:858-867 | `cuddle` | `member=None` (Commands/fun.py:862) | "cuddles a soft teddy bear" / "cuddles ... tightly" (Commands/fun.py:864-867) | (255, 150, 150) (Commands/fun.py:867) |
| `bite` | Commands/fun.py:868-877 | `bite` | `member=None` (Commands/fun.py:872) | "bit their own tongue" / "bit ... Ouch!" (Commands/fun.py:874-877) | (200, 50, 50) (Commands/fun.py:877) |
| `punch` | Commands/fun.py:878-887 | `punch` | `member=None` (Commands/fun.py:882) | "punched the air" / "punched ...!" (Commands/fun.py:884-887) | (180, 50, 50) (Commands/fun.py:887) |
| `poke` | Commands/fun.py:888-897 | `poke` | `member=None` (Commands/fun.py:892) | "poked their own cheek" / "poked ... Pay attention!" (Commands/fun.py:894-897) | (150, 200, 255) (Commands/fun.py:897) |
| `lick` | Commands/fun.py:898-907 | `lick` | `member=None` (Commands/fun.py:902) | "licks a strawberry ice cream" / "licked ...!" (Commands/fun.py:904-907) | (255, 100, 150) (Commands/fun.py:907) |
| `boop` | Commands/fun.py:908-917 | `boop` | `member=None` (Commands/fun.py:912) | "booped their own nose" / "booped ...'s nose" (Commands/fun.py:914-917) | (255, 180, 180) (Commands/fun.py:917) |
| `tickle` | Commands/fun.py:918-927 | `tickle` | `member=None` (Commands/fun.py:922) | "tried to tickle themselves" / "tickled ...!" (Commands/fun.py:924-927) | (255, 220, 100) (Commands/fun.py:927) |
| `wave` | Commands/fun.py:928-937 | `wave` | `member=None` (Commands/fun.py:932) | "waved to the crowd" / "waved at ...!" (Commands/fun.py:934-937) | (100, 255, 150) (Commands/fun.py:937) |
| `highfive` | Commands/fun.py:938-947 | `highfive` | `member=None` (Commands/fun.py:942) | "high-fived the wall" / "high-fived ...!" (Commands/fun.py:944-947) | (255, 200, 100) (Commands/fun.py:947) |

#### 8.4 Doğrudan GIF + metin üreten komutlar (`_send_reaction` kullanmayanlar)

| Komut | Satır | Parametre | Akış | İzin/cooldown | Harici API |
|---|---|---|---|---|---|
| `cry` | Commands/fun.py:948-961 | `member=None` (Commands/fun.py:952) | GIF'i doğrudan alır; üye yok/self ise köşede ağlama, başkası ise o kişi yüzünden ağlama metni üretir (Commands/fun.py:954-961) | `public`, 1/5 sn (Commands/fun.py:950-951) | `get_reaction_gif("cry")` → nekos.best/Giphy (Commands/fun.py:954, Commands/fun.py:131) |
| `laugh` | Commands/fun.py:962-975 | `member=None` (Commands/fun.py:966) | GIF'i doğrudan alır; self/boş ise kahkaha, başkası ise ona gülme metni üretir (Commands/fun.py:968-975) | `public`, 1/5 sn (Commands/fun.py:964-965) | `get_reaction_gif("laugh")` → nekos.best/Giphy (Commands/fun.py:968, Commands/fun.py:132) |
| `blush` | Commands/fun.py:976-989 | `member=None` (Commands/fun.py:980) | GIF'i doğrudan alır; self/boş ise ısınma, başkası ise onun yüzünden kızarma metni üretir (Commands/fun.py:982-989) | `public`, 1/5 sn (Commands/fun.py:978-979) | `get_reaction_gif("blush")` → nekos.best/Giphy (Commands/fun.py:982, Commands/fun.py:133) |
| `yeet` | Commands/fun.py:990-1005 | `member=None` (Commands/fun.py:994) | Üye yoksa kullanım mesajı gönderir (diğer tepki komutlarından farklı olarak menü açmaz); self ise ödev fırlatma, başkası ise yörüngeye fırlatma metni üretir (Commands/fun.py:996-1005) | `public`, 1/5 sn (Commands/fun.py:992-993) | `get_reaction_gif("yeet")` → nekos.best/Giphy (Commands/fun.py:998, Commands/fun.py:134) |
| `dance` | Commands/fun.py:1006-1019 | `member=None` (Commands/fun.py:1010) | GIF'i doğrudan alır; self/boş ise solo dans, başkası ile dans metni üretir (Commands/fun.py:1012-1019) | `public`, 1/5 sn (Commands/fun.py:1008-1009) | `get_reaction_gif("dance")` → nekos.best/Giphy (Commands/fun.py:1012, Commands/fun.py:135) |

### 9. Harici API ve servis envanteri

| Servis / uç nokta | Kim kullanır | Zaman aşımı / başarı ölçütü | Dosyada doğrulanan alanlar |
|---|---|---|---|
| `https://api.otakugifs.xyz/gif?reaction={action}` | `get_reaction_gif`, yalnızca `lick`/`boop` (Commands/fun.py:141-142) | 5 sn; HTTP 200 (Commands/fun.py:150-151) | `data["url"]` (Commands/fun.py:154) |
| `https://nekos.best/api/v2/{action}` ve `https://nekos.best/api/v2/hug` | `get_reaction_gif`, `hug` ve diğer tepki eylemleri (Commands/fun.py:143-146) | 5 sn; HTTP 200, `results` dolu (Commands/fun.py:150-157) | `results[0]["url"]` (Commands/fun.py:155-157) |
| `https://media.giphy.com/media/.../giphy.gif` sabit yedekleri | `get_reaction_gif` (Commands/fun.py:120-139) | İstek başarısızsa veya URL alanı boşsa (Commands/fun.py:153-160) | Eylem bazlı sabit URL tablosu (Commands/fun.py:120-139) |
| `https://v2.jokeapi.dev/joke/Any?safe-mode` | `joke` (Commands/fun.py:241) | 5 sn; `raise_for_status` (Commands/fun.py:243-245) | `type`, `joke`, `setup`, `delivery` (Commands/fun.py:246-249) |
| `https://meme-api.com/gimme` | `meme` (Commands/fun.py:514) | 5 sn; HTTP 200 (Commands/fun.py:514-516) | `title`, `postLink`, `url`, `ups`, `subreddit` (Commands/fun.py:518-527) |
| `https://api.thecatapi.com/v1/images/search` | `cat` (Commands/fun.py:539) | 5 sn; HTTP 200 (Commands/fun.py:539-542) | `data[0]["url"]` (Commands/fun.py:549) |
| `https://dog.ceo/api/breeds/image/random` | `dog` (Commands/fun.py:563) | 5 sn; HTTP 200 (Commands/fun.py:563-566) | `data["message"]` (Commands/fun.py:573) |
| `https://uselessfacts.jsph.pl/api/v2/facts/random?language=en` | `fact` (Commands/fun.py:670-672) | 5 sn; HTTP 200 ve `text` dolu (Commands/fun.py:674-676) | `text` (Commands/fun.py:676) |
| `https://opentdb.com/api.php?amount=1&type=multiple` | `trivia` (Commands/fun.py:704-706) | 5 sn; HTTP 200 ve `response_code == 0` (Commands/fun.py:708-711) | `question`, `correct_answer`, `incorrect_answers` (Commands/fun.py:718-720) |
| Discord webhook API | `say` (Commands/fun.py:213-221) | — | `create_webhook`, `send`, `delete` (Commands/fun.py:213-221) |
| `Economy.add_wallet(guild_id, user_id, 100)` | `trivia` (Commands/fun.py:750-753) | Hata loglanır, akış sürer (Commands/fun.py:752-755) | 100 coin ödülü iddiası (Commands/fun.py:759-761) |

### 10. Kalıcılık ve SQL

- `answers.json`, `Fun.__init__` içinde `Data/answers.json` göreli yoluyla, UTF-8 ile okunur (Commands/fun.py:30, Commands/fun.py:94-95); yol çalışma dizinine bağımlıdır.
- `ragepoints.json` sabiti tanımlanır ancak bu dosyada rage puanları dosyadan değil `bot.db` SQL katmanından okunup yazılır (Commands/fun.py:31, Commands/fun.py:350-357).
- Rage sorguları parametrelidir: `SELECT points ... WHERE guild_id=? AND user_id=?` (Commands/fun.py:350, Commands/fun.py:395), `INSERT OR REPLACE ... VALUES (?, ?, ?)` (Commands/fun.py:354-357, Commands/fun.py:421-424) ve `UPDATE ragepoints SET points=? WHERE guild_id=? AND user_id=?` (Commands/fun.py:402-405).
- Liderlik sorgusu en yüksek 10 kaydı `ORDER BY points DESC LIMIT 10` ile alır (Commands/fun.py:368).

### 11. Hata yolları özeti

| Yol | Nerede | Davranış |
|---|---|---|
| Cooldown | Cog işleyicisi (Commands/fun.py:100-102) | Kalan süre kullanıcıya bildirilir. |
| Cooldown dışı genel hata | Cog işleyicisi (Commands/fun.py:103-105) | `log.exception` + genel hata mesajı. |
| `answers.json` yok | `Fun.__init__` (Commands/fun.py:96-98) | Varsayılan dört yanıt ve uyarı logu. |
| `answers.json` bozuk JSON | `Fun.__init__` (Commands/fun.py:94-95) | Yalnızca `FileNotFoundError` yakalanır; JSON hatası cog kurulumuna yükselir (Commands/fun.py:96-98). |
| GIF servisi hatası | `get_reaction_gif` (Commands/fun.py:158-160) | İstisna yutulur, Giphy yedeği döner. |
| Webhook/avatar hatası (`say`) | Commands/fun.py:200-227 | Silme hatası yutulur; avatar hatası loglanır; webhook hatasında düz bot mesajına düşülür. |
| JokeAPI HTTP/JSON hatası | Commands/fun.py:243-249 | Korunmasız; cog genel mesajına düşer. |
| Meme/cat/dog HTTP veya genel hata | Commands/fun.py:515-530, Commands/fun.py:540-554, Commands/fun.py:564-578 | Log + kullanıcıya başarısız mesajı. |
| Fact API hatası | Commands/fun.py:677-680 | İstisna yutulur, yedek bilgi kullanılır. |
| Trivia API hatası | Commands/fun.py:702-716 | İstisna yutulur, yedek soru kullanılır. |
| Trivia zaman aşımı | Commands/fun.py:769-775 | Doğru cevabı gösteren zaman aşımı embed'i ile mesaj düzenlenir. |
| Trivia ödül hatası | Commands/fun.py:752-755 | Uyarı logu; embed yine ödül kazanıldığını söyler (Commands/fun.py:759-761). |
| View zaman aşımı düzenleme hatası | Commands/fun.py:47-50 | `discord.HTTPException` yutulur. |
| Bilinmeyen tepki eylemi | `select_user` (Commands/fun.py:77-78) | Kanala "Bilinmeyen eylem" mesajı gönderilir. |

### 12. Riskler ve dikkat noktaları

1. `rage` alt komutlarında dosyada görünen bir `kumiho_check` veya alt komut cooldown'ı yoktur; yetki kapısı bu dosyadan doğrulanamaz (Commands/fun.py:337-338, Commands/fun.py:364, Commands/fun.py:386, Commands/fun.py:412).
2. Rage puan yazma akışları miktar aralığını doğrulamaz; negatif değerler `remove`'da puan artırabilir ve `set`'te negatif toplam yazabilir (Commands/fun.py:352, Commands/fun.py:400, Commands/fun.py:421-424).
3. Rage ve liste akışları `ctx.guild`'in varlığını varsayar; guild bağlamı olmayan çağrılar hata üretir (Commands/fun.py:349, Commands/fun.py:367, Commands/fun.py:393, Commands/fun.py:419).
4. `say` komutunda taklit yolu ile düz yolun yetki koşulları farklıdır; düz yol bütünleşik yetki hesabını kullanmaz (Commands/fun.py:198, Commands/fun.py:228-234).
5. `say`, komut mesajını silmeye çalışır ve webhook'u kullanıcının ad/avatarıyla oluşturur; bu, yetki tasarımının bot dışında da doğru uygulanmasına bağımlıdır (Commands/fun.py:198-221).
6. `love` komutu kişisel kullanıcı kimliklerini kaynak koda gömer (Commands/fun.py:282-287).
7. `iq`, küresel `random` durumunu tohumlayıp sıfırlar; bu yan etki eşzamanlı rasgele seçimleri etkileyebilir (Commands/fun.py:485-487).
8. `trivia` cevap penceresi (15 sn), cooldown'ından (10 sn) uzundur; bekleme filtresi aynı kanaldaki aynı kullanıcının tek harfli mesajlarını cevap kabul eder (Commands/fun.py:689, Commands/fun.py:737-745).
9. Trivia ödül çağrısı başarısız olsa bile kullanıcıya "100 coins kazandın" embed'i gösterilir (Commands/fun.py:752-761).
10. Harici GIF/meme görsel URL'leri içerik denetimi yapılmadan embed'e gömülür; yalnızca durum kodu ve alan varlığı denetlenir (Commands/fun.py:525, Commands/fun.py:549, Commands/fun.py:573, Commands/fun.py:810).
11. `get_reaction_gif`, genel tarayıcı `User-Agent` başlığı gönderir ve istek hatalarını sessizce yedeğe çevirir; servis kesintileri kullanıcıya görünmez (Commands/fun.py:113-119, Commands/fun.py:158-160).
12. `FunMemberSelectView.select_user`, `getattr(cog, action)` ile cog niteliğini dinamik olarak callback'e çevirir; `action` dosyada iç sabitlerden geldiği için mevcut çağrılarda risk sınırlıdır, ancak genel bir nitelik çözümüdür (Commands/fun.py:73-78, Commands/fun.py:820).
13. `Fun.__init__`, bozuk JSON'da yalnızca `FileNotFoundError` yakaladığı için cog yüklemesi başarısız olabilir (Commands/fun.py:94-98).
14. `Data/answers.json` göreli yoldur; botun çalışma dizini değişirse farklı dosya okunur veya varsayılanlara düşülür (Commands/fun.py:30, Commands/fun.py:94-98).

### 13. Fonksiyon envanteri (doğrulama)

- Sınıflar: `FunMemberSelectView` (Commands/fun.py:34-78), `Fun` (Commands/fun.py:81-1019) — 2 sınıf.
- Fonksiyon/metot sayısı (iç içe `trivia.check` dahil): 49. Bu sayım, view metotları (3), cog kurulum/hata/yardımcı metotları, bütün komut gövdeleri, iç içe `check` ve modül düzeyi `setup` toplamıdır (Commands/fun.py:34-1023).
- Komut/grup girişi sayısı: 39 (1 grup + 3 rage alt komutu dahil) (Commands/fun.py:165-1019).
- Bu parçada 49 fonksiyonun tamamı 2.2, 4, 5, 6, 7 ve 8. bölümlerde parametreleri ve çağıranlarıyla belgelenmiştir (Commands/fun.py:34-1023).

---

## 04 — `Commands/administration/moderation.py` ve `Commands/administration/permissions.py`: Moderasyon ve Yetkilendirme

> Kapsam: Bu parça yalnızca `Commands/administration/moderation.py` (1202 satır) ve `Commands/administration/permissions.py` (215 satır) dosyalarını belgeler. Kod değiştirilmedi. Tüm teknik iddialar `moderation.py:<satır>` veya `permissions.py:<satır>` biçiminde referanslanmıştır; dosya dışı davranışlara (`core/checks.py` içindeki `kumiho_check`/`kumiho_app_check`/`evaluate_kumiho_permissions`, `bot.db` metotlarının iç işleyişi, `core.embed.EmbedBuilder`) ilişkin iddialar, bu iki dosyada yalnızca çağrı/ithal düzeyinde görülebildiği kadarıyla sınırlıdır (moderation.py:17, moderation.py:26, permissions.py:2).

### 1. Genel bakış

- `moderation.py` dosya açıklaması, bütün eylemlerin hem Python `logging`'e hem `ADMIN-EVENTS.db`'ye kaydedildiğini ve komut kümelerini (üye, mesaj, uyarı, ses, kanal, geçmiş) listeler (moderation.py:2-15).
- Ana cog `Moderation(commands.Cog)` sınıfıdır; kategori `"Moderasyon"`, kategori emojisi `"🔨"` sabitidir ve aynı değerler `__init__` içinde yeniden atanır (moderation.py:31-41).
- `permissions.py` ana cog'u `Permissions(commands.Cog)` sınıfıdır; kategori `"Yetkilendirme"`, kategori emojisi `"🛡️"` sabitidir ve aynı değerler `__init__` içinde yeniden atanır (permissions.py:11-18).
- İki dosyada da `@commands.cooldown` dekoratörü yoktur: bütün moderator komutları cooldown'suzdur; decorator blokları yalnızca `@commands.command`/`@app_commands.command`, `@kumiho_check("owner")` ve —moderasyonda— `@commands.bot_has_permissions(...)` içerir (moderation.py:119-121, permissions.py:23-25). Bkz. Bölüm 4 ve Bölüm 8'deki komut tabloları.
- İki dosyada da `@commands.Cog.listener` veya `on_*` olay dinleyicisi tanımlı değildir; View/Modal geri çağrıları dışında olaya tepki veren kod yoktur (moderation.py:1-1202, permissions.py:1-215).
- Bu parçada 11 sınıf ve 72 fonksiyon/metot belgelenmiştir (moderation.py:31-1202, permissions.py:11-215).

### 2. Sınıflar

| Sınıf | Satır aralığı | Ne yapar | Kim oluşturur/çağırır |
|---|---|---|---|
| `Moderation(commands.Cog)` | moderation.py:31-812 | Prefix moderasyon komutlarının ve panel yardımcılarının tamamı (moderation.py:31-36) | `setup(bot)` (moderation.py:1201-1202) |
| `ModConfirmView(discord.ui.View)` | moderation.py:854-925 | Yıkıcı işlemler için tek onay görünümü; onaylanmadan hiçbir yıkıcı işlem çalışmaz (moderation.py:855-859) | `_show_confirm` (moderation.py:848-850) |
| `ReasonModal(discord.ui.Modal)` | moderation.py:928-953 | Kick/ban/softban için sebep girişi; onay adımına devreder (moderation.py:944-953) | `MemberSelect.callback` (moderation.py:1091-1093) |
| `TimeoutModal(discord.ui.Modal)` | moderation.py:956-989 | `w-d-h-m` süre ve sebep girişi; onay adımına devreder (moderation.py:977-989) | `MemberSelect.callback` (moderation.py:1100-1102) |
| `PurgeModal(discord.ui.Modal)` | moderation.py:992-1015 | 1-500 arası silinecek mesaj sayısı girişi; onay adımına devreder (moderation.py:1005-1015) | `ModPanelView.btn_purge` (moderation.py:1160-1162) |
| `UnbanModal(discord.ui.Modal)` | moderation.py:1018-1049 | Kullanıcı ID ve sebep girişi; onay adımına devreder (moderation.py:1038-1049) | `ModPanelView.btn_unban` (moderation.py:1156-1158) |
| `SlowmodeModal(discord.ui.Modal)` | moderation.py:1052-1071 | Yavaş mod saniye/`off` girişi; onay adımı olmadan `slowmode` komutunu çağırır (moderation.py:1065-1071) | `ModPanelView.btn_slowmode` (moderation.py:1196-1198) |
| `MemberSelect(discord.ui.UserSelect)` | moderation.py:1074-1102 | Üye seçimi; eyleme göre Reason/Timeout modalı veya untimeout onayı açar (moderation.py:1081-1102) | `MemberSelectView.__init__` (moderation.py:1106-1108) |
| `MemberSelectView(discord.ui.View)` | moderation.py:1105-1108 | Tek `MemberSelect` bileşenini taşıyan 120 sn zaman aşımıı görünüm (moderation.py:1105-1108) | `kick`/`ban`/`softban`/`timeout`/`untimeout` (moderation.py:126, moderation.py:158, moderation.py:227, moderation.py:282, moderation.py:320) ve `ModPanelView._open_member_select` (moderation.py:1130) |
| `ModPanelView(discord.ui.View)` | moderation.py:1111-1198 | `f.modpanel` tek giriş noktası: buton → (üye seçimi/modal) → onay → işlem (moderation.py:1112) | `modpanel` (moderation.py:812) ve argümansız `purge` (moderation.py:350) |
| `Permissions(commands.Cog)` | permissions.py:11-212 | Slash komutlarıyla komut/panel yetkilerini yöneten cog (permissions.py:11-14) | `setup(bot)` (permissions.py:214-215) |

### 3. `Moderation` yardımcıları ve modül düzeyi fonksiyonlar

| Fonksiyon | Satır | Parametreler / dönüş | Ne yapar; kim çağırır |
|---|---|---|---|
| `Moderation.__init__(bot)` | moderation.py:38-41 | `bot: commands.Bot`; dönüş yok | Kategori alanlarını ve `self.bot`'u ayarlar (moderation.py:39-41). `setup` tarafından `Moderation(bot)` olarak çağrılır (moderation.py:1202). |
| `Moderation._can_use_panel(interaction)` | moderation.py:47-57 | `interaction: discord.Interaction`; dönüş `bool` (`async`) | Panel adımlarında yetkiyi her seferinde yeniden değerlendirir; cog metotları doğrudan çağrıldığnda `@kumiho_check` çalışmadığı için buton/modal/onay adımları bu yardımcıyı kullanır (moderation.py:48-52). `evaluate_kumiho_permissions(interaction, "modpanel", "owner")` sonucunun bool'unu döner; hata durumunda fail-closed (`False`) döner ve loglamaz (moderation.py:54-57). Çağıranlar: `ModConfirmView.btn_confirm` (moderation.py:904), `ReasonModal.on_submit` (moderation.py:949), `TimeoutModal.on_submit` (moderation.py:985), `PurgeModal.on_submit` (moderation.py:1010), `UnbanModal.on_submit` (moderation.py:1043), `SlowmodeModal.on_submit` (moderation.py:1067), `MemberSelect.callback` (moderation.py:1086), `ModPanelView._open_member_select` (moderation.py:1128), `ModPanelView._open_modal_checked` (moderation.py:1136), `ModPanelView.btn_nuke` (moderation.py:1169), `ModPanelView.btn_lock` (moderation.py:1181). |
| `Moderation._panel_ctx(interaction)` | moderation.py:59-63 | `interaction: discord.Interaction`; dönüş: sahte `commands.Context` (`async`) | `defer` sonrası, `interaction.message` üzerinden `bot.get_context(...)` ile sahte ctx üretir ve yazarını etkileşim kullanıcısıyla değiştirir (moderation.py:59-63). Çağıranlar: `ModConfirmView.btn_confirm` (moderation.py:909), `SlowmodeModal.on_submit` (moderation.py:1069), `ModPanelView.btn_lock` (moderation.py:1183). |
| `Moderation._log(ctx, action_type, target_id, reason)` | moderation.py:65-82 | `ctx: commands.Context`, `action_type: str`, `target_id: int`, `reason: str`; dönüş yok (`async`) | Önce `bot.dispatch("mod_action", ctx, action_type.lower(), target_id, reason)` ile Master Log Architecture tetikleyicisini çalıştırır, sonra `ctx.bot.db.log_admin_event(guild_id=ctx.guild.id, admin_id=ctx.author.id, action_type=..., target_id=..., reason=...)` çağırır (moderation.py:73-82). Her moderasyon komutunun sonunda çağrılır; örn. `kick` (moderation.py:142), `purge` (moderation.py:357), `nuke` (moderation.py:749). DB yazımının başarısızlığı bu dosyada yakalanmaz (moderation.py:76-82). |
| `Moderation.can_moderate(ctx, user)` | moderation.py:84-113 | `ctx: commands.Context`, `user: discord.Member`; dönüş `bool` (`async`) | İki katmanlı hiyerarşi kontrolü yapar ve retleri embed ile kanala bildirir (moderation.py:85-113): yazar sunucu sahibi ise ilk katman atlanır (`pass`); hedef sunucu sahibi ise ret; hedef rol pozisyonu yazarınkine eşit/yüksekse ret (moderation.py:87-102). İkinci katmanda botun rol pozisyonu hedefin pozisyonundan düşük/eşitse ve hedef sunucu sahibi değilse ret (moderation.py:105-111); aksi halde `True` (moderation.py:113). Çağıranlar: `kick` (moderation.py:138), `ban` (moderation.py:170), `softban` (moderation.py:236), `timeout` (moderation.py:292), `untimeout` (moderation.py:328), `warn` (moderation.py:441), `vmute` (moderation.py:547), `vunmute` (moderation.py:571), `vdeafen` (moderation.py:595), `vundeafen` (moderation.py:619), `vdisconnect` (moderation.py:643), `vmove` (moderation.py:674). `warns` (moderation.py:470), `clearwarn` (moderation.py:506), `create_channel` (moderation.py:700), `delete_channel` (moderation.py:713), `nuke` (moderation.py:732), `slowmode` (moderation.py:377) ve `purge` (moderation.py:348) bu kontrolü çağırmaz. |
| `parse_timeout_duration(time_str)` | moderation.py:815-830 | `time_str: str`; dönüş `int` (toplam dakika) | `w-d-h-m` dizgisini regex ile ayrıştırıp `(?:(\d+)w)?\s*(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?` örüntüsüyle toplam dakika hesaplar: hafta ×10080, gün ×1440, saat ×60, dakika ×1 (moderation.py:820-830). Boş girişte 0; örn. olmayan girişte 0 döner (moderation.py:817-823). Çağıran: `TimeoutModal.on_submit` (moderation.py:980). |
| `parse_purge_amount(value)` | moderation.py:832-838 | `value: str`; dönüş `Optional[int]` | `int(str(value).strip())` dener; `TypeError`/`ValueError` durumunda `None`; aralık 1-500 dışında `None`, içinde değeri döner (moderation.py:834-838). Çağıran: `PurgeModal.on_submit` (moderation.py:1007). |
| `_show_confirm(interaction, moderation_cog, action, payload, summary)` | moderation.py:841-851 | `interaction`, `moderation_cog`, `action: str`, `payload`, `summary: str`; dönüş `ModConfirmView` (`async`) | "⚠️ İşlem Onayı" embed'i ve `ModConfirmView` ile ephemeral followup gönderir; çağıranın önceden `defer()` yapmış olması gerekir (moderation.py:842-851). Çağıranlar: `ReasonModal.on_submit` (moderation.py:952), `TimeoutModal.on_submit` (moderation.py:988), `PurgeModal.on_submit` (moderation.py:1015), `UnbanModal.on_submit` (moderation.py:1048), `MemberSelect.callback` (moderation.py:1098), `ModPanelView.btn_nuke` (moderation.py:1173). |
| `setup(bot)` (moderasyon) | moderation.py:1201-1202 | `bot: commands.Bot`; dönüş yok (`async`) | `Moderation(bot)` örneğini `bot.add_cog` ile kaydeder (moderation.py:1201-1202). Discord.py extension yükleme sözleşmesinin giriş noktasıdır. |

### 4. `Moderation` prefix komutları

Ortak desen: komutların tamamı `@kumiho_check("owner")` taşır (moderation.py:120, moderation.py:152, moderation.py:184, moderation.py:212, moderation.py:271, moderation.py:346, moderation.py:375, moderation.py:430, moderation.py:469, moderation.py:505, moderation.py:539, moderation.py:563, moderation.py:587, moderation.py:611, moderation.py:635, moderation.py:661, moderation.py:698, moderation.py:711, moderation.py:730, moderation.py:756, moderation.py:804). `"owner"` dizgesinin `core/checks.py`'deki anlamı bu dosyanın kapsamı dışındadır (moderation.py:17). Hiçbirinde cooldown yoktur (moderation.py:119-121 ve izleyen decorator blokları).

Birçok komutta `if user is None:` bloğu fonksiyon gövdesinin docstring'inden **önce** yer alır; bu durumda üçlü tırnak bloğu fonksiyon docstring'i olmaz, çalışmayan bir ifade olarak kalır (moderation.py:125-130, moderation.py:157-162, moderation.py:281-288, moderation.py:319-324). Argümansız yolu kapatmak için üye seçim view'i gönderilir.

#### 4.1 Üye komutları

- **`kick`** — Ad: `kick`; kullanım `f.kick @kullanıcı [sebep]` (moderation.py:129). Parametreler: `user: Optional[Member] = None`, `*, reason: str = "Belirtilmedi"` (moderation.py:123). Akış: kullanıcı yoksa `MemberSelectView("kick", ...)` gönderir (moderation.py:125-126); hedef yazarın kendisi veya bot ise ret (moderation.py:131-136); `can_moderate` geçemezse sessizce döner (moderation.py:138-139); `user.kick(reason=reason)` uygular, `_log(ctx, "KICK", ...)` yazar ve başarı embed'i gönderir (moderation.py:141-149). Permissions: `kumiho_check("owner")` + `bot_has_permissions(kick_members=True)` (moderation.py:120-121). DB: `_log` üzerinden admin-event kaydı (moderation.py:142). Cooldown: yok (moderation.py:119-121).
- **`ban`** — Ad: `ban`; kullanım `f.ban @kullanıcı [sebep]` (moderation.py:161). `kick` ile aynı desen: argümansızda `MemberSelectView("ban", ...)` (moderation.py:157-158), kendisi/bot ret (moderation.py:163-168), `can_moderate` (moderation.py:170-171), `user.ban(reason=reason)` + `_log(ctx, "BAN", ...)` (moderation.py:173-174). Permissions: `bot_has_permissions(ban_members=True)` (moderation.py:153).
- **`unban`** — Ad: `unban`; kullanım `f.unban <kullanıcı_id> [sebep]` (moderation.py:191). Parametreler: `user_id: int`, `*, reason: str = "Belirtilmedi"` (moderation.py:187). Akış: `bot.fetch_user(user_id)` + `ctx.guild.unban(user, reason=reason)` + `_log(ctx, "UNBAN", user_id, reason)` (moderation.py:193-196). Permissions: `bot_has_permissions(ban_members=True)` (moderation.py:185). Hata yolu: yalnızca `discord.NotFound` yakalanır; "banlar listesinde yok" mesajı gönderilir (moderation.py:204-209). `Forbidden`/`HTTPException` yakalanmaz (moderation.py:193-209).
- **`softban`** — Ad: `@commands.command(name="softban")`; kullanım `f.softban @kullanıcı [gün] [sebep]` (moderation.py:211, moderation.py:224). Parametreler: `user: Optional[Member] = None`, `days: Optional[int] = 7`, `*, reason: str = "Softban uygulandı (Mesajlar temizlendi)"` (moderation.py:217-220). Akış: argümansızda `MemberSelectView("softban", ...)` (moderation.py:226-227); kendisi/bot ret (moderation.py:229-234); `can_moderate` (moderation.py:236-237); gün sayısı `max(1, min(days or 7, 7))` ile 1-7 arasına sıkıştırılır ve `user.id`/`user.mention` saldırı sonrası kullanılmak üzere saklanır (moderation.py:239-241); `ctx.guild.ban(user, reason=f"Softban: {reason}", delete_message_days=delete_days)` ardından `ctx.guild.unban(discord.Object(id=user_id), reason="Softban: Otomatik ban kaldırma")` çağrılır ve `_log(ctx, "SOFTBAN", user_id, f"{delete_days} günlük mesaj temizliği | {reason}")` yazılır (moderation.py:243-246). Permissions: `bot_has_permissions(ban_members=True)` (moderation.py:213). Hata yolu: `discord.HTTPException` `log.exception` ile kaydedilir ve genel hata embed'i gönderilir (moderation.py:262-268). Ban başarılı ama unban başarısız olursa yarım kalmış bir softban (kalıcı ban) durumu oluşur; bu dosyada telafi kodu yoktur (moderation.py:243-245).
- **`timeout`** — Ad: `timeout`; kullanım `f.timeout @kullanıcı <dakika> [sebep]` (moderation.py:287) ancak `minutes` varsayılanı `None` ise 10'a tamamlanır (moderation.py:283-284). Parametreler: `user: Optional[Member]`, `minutes: Optional[int]`, `*, reason` (moderation.py:276-279). Akış: argümansızda `MemberSelectView("timeout", ...)` (moderation.py:281-282); kendisi/bot ret (moderation.py:289-290); `can_moderate` (moderation.py:292-293); `minutes > 40320` ise ret — alt sınır kontrolü yoktur (moderation.py:295-300); `timedelta(minutes=minutes)` ile `user.timeout(duration, reason=reason)` + `_log(ctx, "TIMEOUT", user.id, f"{minutes}dk | {reason}")` (moderation.py:302-304). Permissions: `bot_has_permissions(moderate_members=True)` (moderation.py:272).
- **`untimeout`** — Ad: `untimeout`; kullanım `f.untimeout @kullanıcı [sebep]` (moderation.py:323). Parametreler: `user: Optional[Member]`, `*, reason` (moderation.py:317). Akış: argümansızda `MemberSelectView("timeout", ...)` — dikkat, `"untimeout"` değil `"timeout"` eylemiyle açılır (moderation.py:319-320); kendisi/bot ret ve `can_moderate` aynı desendedir (moderation.py:325-329); `user.timeout(None, reason=reason)` + `_log(ctx, "UNTIMEOUT", ...)` (moderation.py:331-332). Permissions: `bot_has_permissions(moderate_members=True)` (moderation.py:315).

#### 4.2 Mesaj komutları

- **`purge`** — Ad: `purge`; kullanım docstring'i yalnızca `f.purge [parametreler]` der (moderation.py:351). Parametreler: `amount: Optional[int] = None` (moderation.py:348). Akış: argüman yoksa `ModPanelView` gönderir (moderation.py:349-350); aralık 1-500 değilse düz metin ret (moderation.py:352-353); `ctx.channel.purge(limit=amount + 1)` — komut mesajının kendisini de silmek için +1 — ardından `_log(ctx, "PURGE", ctx.channel.id, f"{len(deleted)-1} mesaj silindi")` ve başarı embed'i 5 saniye sonra silinir (moderation.py:355-365). Permissions: `bot_has_permissions(manage_messages=True)` (moderation.py:347). Hata yolu: `discord.HTTPException` yakalanır, 14 günden eski mesajlara işaret eden hata mesajı gönderilir (moderation.py:366-372). `can_moderate` çağrılmaz (moderation.py:348-372).
- **`slowmode`** — Ad: `@commands.command(name="slowmode", aliases=["yavasmod", "slow"])` (moderation.py:374); kullanım `f.slowmode <saniye/off> [#kanal]` (moderation.py:385). Parametreler: `seconds: str = "0"`, `channel: Optional[TextChannel] = None` (moderation.py:379-381). Akış: hedef kanal verilmemişse `ctx.channel` (moderation.py:387); süre dizgisi küçük harfe çevrilip `"s"` ve `"sn"` silinir; `off`/`kapat`/`0`/`none` → 0, `isdigit()` → `int`, aksi halde ret (moderation.py:388-394); aralık 0-21600 saniye kontrolü (moderation.py:396-397); `target_channel.edit(slowmode_delay=delay, reason=f"Yavaş Mod: {ctx.author}")` + `_log(ctx, "SLOWMODE", target_channel.id, ...)` ve açma/kapama embed'leri (moderation.py:400-416). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:376). Hata yolu: `HTTPException` yakalanır ve "kanal yavaş modu güncellenemedi" embed'i gönderilir (moderation.py:417-423). Not: `"s"` silme işlemi `"sn"` silme işleminden önce yapıldığından `"5sn"` girdisi `"5n"` olur ve geçersiz sayılır; `"sn"` dalı pratikte ulaşılamazdır (moderation.py:388-392).

#### 4.3 Uyarı sistemi

- **`warn`** — Ad: `warn`; kullanım `f.warn @kullanıcı [sebep]` (moderation.py:436). Parametreler: `user: discord.Member` (zorunlu), `*, reason: str = "Belirtilmedi"` (moderation.py:432). Akış: yalnızca yazarın kendisi olma kontrolü vardır — botu uyarma kontrolü diğer komutlardaki gibi yoktur (moderation.py:438-439); `can_moderate` (moderation.py:441-442); `INSERT INTO warns (guild_id, user_id, mod_id, reason) VALUES (?, ?, ?, ?)` ile sebep `reason[:1000]` kırpılarak yazılır (moderation.py:444-451); `_log(ctx, "WARN", user.id, reason[:1000])` (moderation.py:452); toplam uyarı sayısı `SELECT warn_id FROM warns WHERE guild_id=? AND user_id=?` ile alınıp embed'de gösterilir — embed metni kırpılmamış `reason`'ı basar (moderation.py:454-466). Permissions: yalnızca `@kumiho_check("owner")`; `@bot_has_permissions` yoktur (moderation.py:429-430). DB: `warns` tablosuna INSERT (moderation.py:445-451).
- **`warns`** — Ad: `warns`, alias `warnlist` (moderation.py:468); kullanım docstring'i `f.warns [parametreler]` (moderation.py:471). Parametreler: `user: discord.Member` (zorunlu) (moderation.py:470). Akış: `warns` tablosundan `warn_id, reason, mod_id, timestamp` alanlarını `guild_id`/`user_id` filtresiyle ve zaman damgasına göre azalan sırayla çeker (moderation.py:472-480); kayıt yoksa bilgi embed'i (moderation.py:482-487); en fazla ilk 10 kaydı listeler, yetkili üyeyi bulamazsa `<@id>` mention'ına düşer ve `timestamp[:10]` (tarih kısmı) basar (moderation.py:489-502). Permissions: yalnızca `@kumiho_check("owner")` (moderation.py:468-469). `can_moderate` çağrılmaz; hiyerarşi kontrolü yoktur (moderation.py:470-502).
- **`clearwarn`** — Ad: `clearwarn`; kullanım docstring'i eksik argüman bilgisi içermez: `f.clearwarn` (moderation.py:507). Parametreler: `warn_id: int` (+ zorunlu) (moderation.py:506). Akış: önce `SELECT user_id FROM warns WHERE warn_id=? AND guild_id=?` ile sunucu kapsamlı varlık kontrolü (moderation.py:508-511); yoksa "bu sunucuda yok" ret'i (moderation.py:513-518); `DELETE FROM warns WHERE warn_id=?` — silme sorgusunda `guild_id` koşulu yoktur (moderation.py:520-522); ardından `hasattr(self.bot, "db")` koşuluyla `log_db_event(ctx.guild.id, "warn_remove", "warn_remove_on", None, "Uyarı Silindi (ID: ...)\nYetkili: <@...>", None, ctx.author)` çağrılır (moderation.py:523-524); son olarak `_log(ctx, "CLEARWARN", int(row["user_id"]), f"warn#{warn_id}")` (moderation.py:525). Permissions: yalnızca `@kumiho_check("owner")` (moderation.py:504-505).

#### 4.4 Ses komutları

Ortak desen (altı komutun tamamı): kendisi/bot ret'i → `can_moderate` → `user.voice` kontrolü → eylem → `_log` → başarı embed'i. Hiçbirinde `try/except` yoktur; Discord hataları yukarı yayılır (moderation.py:541-560 ve izleyen bloklar).

- **`vmute`** — Parametreler: `user: Member`, `*, reason` (moderation.py:542). Kullanım `f.vmute @kullanıcı [sebep]` (moderation.py:544). Akış: ses kanalında değilse ret (moderation.py:549-553); `user.edit(mute=True, reason=reason)` + `_log(ctx, "VOICE_MUTE", ...)` (moderation.py:554-555). Permissions: `@kumiho_check("owner")` + `@bot_has_permissions(mute_members=True)` (moderation.py:539-540).
- **`vunmute`** — `user.edit(mute=False, ...)` + `_log(ctx, "VOICE_UNMUTE", ...)`; geri kalan desen `vmute` ile aynıdır (moderation.py:565-584). Permissions: `bot_has_permissions(mute_members=True)` (moderation.py:564).
- **`vdeafen`** — `user.edit(deafen=True, ...)` + `_log(ctx, "VOICE_DEAFEN", ...)` (moderation.py:589-608). Permissions: `bot_has_permissions(deafen_members=True)` (moderation.py:588).
- **`vundeafen`** — `user.edit(deafen=False, ...)` + `_log(ctx, "VOICE_UNDEAFEN", ...)` (moderation.py:613-632). Permissions: `bot_has_permissions(deafen_members=True)` (moderation.py:612).
- **`vdisconnect`** — Parametreler: `user: Member`, `*, reason` (moderation.py:638). Kullanım `f.vdisconnect @kullanıcı [sebep]` (moderation.py:640). Ek kontroller: `user.voice.channel` varlığı (moderation.py:645-649) ve yazarın o kanaldaki `move_members` yetkisi (moderation.py:650-651); ardından `user.move_to(None, reason=reason)` + `_log(ctx, "VOICE_DISCONNECT", ...)` (moderation.py:652-653). Permissions: `bot_has_permissions(move_members=True)` (moderation.py:636).
- **`vmove`** — Parametreler: `user: Member`, `channel: VoiceChannel`, `*, reason` (moderation.py:666-669). Kullanım `f.vmove @kullanıcı #kanal [sebep]` (moderation.py:671). Ek kontroller: yazarı kaynak kanaldaki `move_members` (moderation.py:681-682) ve hedef kanaldaki `connect` (moderation.py:683-684) yetkileri; `user.move_to(channel, reason=reason)` + `_log(ctx, "VOICE_MOVE", user.id, f"→ #{channel.name} | {reason}")` (moderation.py:685-686). Permissions: `bot_has_permissions(move_members=True)` (moderation.py:662).

#### 4.5 Kanal komutları

- **`create_channel`** — Parametreler: `*, channel_name: str` (tümü sebep olarak alnır) (moderation.py:700). Akış: `ctx.guild.create_text_channel(name=channel_name)` + `_log(ctx, "CREATE_CHANNEL", channel.id, channel_name)` (moderation.py:702-703). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:699). Ad doğrulaması, uzunluk sınırı ve `try/except` yoktur (moderation.py:700-708).
- **`delete_channel`** — Parametreler: `channel: discord.TextChannel` (moderation.py:714). Kullanım `f.delete_channel #kanal` (moderation.py:716). Akış: yazarın kanaldaki `manage_channels` yetkisi şarttır (moderation.py:717-718); silme öncesi `channel_id`/`channel_name` kopyalanır (moderation.py:719-720); `channel.delete()` + `_log(ctx, "DELETE_CHANNEL", channel_id, channel_name)` (moderation.py:721-722). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:712). `try/except` yoktur (moderation.py:713-727).
- **`nuke`** — Parametreler: `channel: discord.TextChannel = None` (moderation.py:732). Akış: hedef kanal verilmemişse `ctx.channel` (moderation.py:734); yazarın kanaldaki `manage_channels` yetkisi şarttır (moderation.py:735-736); eski konum saklanır, `target_channel.clone(reason=f"Nuke by {ctx.author}")` ile klon alınır, eski kanal silinir, yeni kanal eski konuma çekilir (moderation.py:737-741); yeni kanala bildirim embed'i gönderilir ve `_log(ctx, "NUKE", new_channel.id, ...)` yazılır (moderation.py:743-749). Klonlama ile silme arasında hata olursa yetim klon/kanal durumu dosyada telafi edilmez (moderation.py:739-740). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:731).

#### 4.6 Geçmiş ve panel

- **`modlogs`** — Ad: `modlogs`, alias `history` (moderation.py:755); kullanım `f.modlogs [@kullanıcı] [limit]` (moderation.py:765). Parametreler: `user: Optional[Member] = None`, `limit: int = 10` (moderation.py:760-761). Akış: `bot.db.fetch_admin_events(guild_id=ctx.guild.id, target_id=user.id if user else None, limit=min(limit, 25))` — limit üstten 25 ile sınırlıdır, alttan sınırlama yoktur (moderation.py:767-771); kayıt yoksa bilgi embed'i (moderation.py:773-778); her kayıtta eylem, `timestamp[:16]` (dakika hassasiyeti), yetkili (üyede yoksa `<@id>`) ve sebep basılır (moderation.py:780-795). Permissions: yalnızca `@kumiho_check("owner")` (moderation.py:756-757). DB: admin-event kayıtları okunur; bu dosya yazılan kayıtları `_log` ile üretir (moderation.py:76-82).
- **`modpanel`** — Ad: `modpanel`, alias `mod_panel` (moderation.py:803); kullanım `f.modpanel` (moderation.py:806). Parametreler: yalnızca `ctx` (moderation.py:805). Akış: panel embed'i ve `ModPanelView(self, owner_id=ctx.author.id)` ile ephemeral mesaj gönderir (moderation.py:807-812). Permissions: yalnızca `@kumiho_check("owner")` (moderation.py:804-805). Panel akışı Bölüm 5'te anlatılır.

### 5. Panel akışı: View, Modal ve Select bileşenleri

Panel zinciri şudur: buton → üye seçimi ve/veya modal → onay görünümü → cog komutunun doğrudan çağrılması (moderation.py:1112, moderation.py:879-893). Cog metotları doğrudan çağrıldığnda `@kumiho_check` ve `@bot_has_permissions` dekoratörleri çalışmadığı için her adım `_can_use_panel` ile yetkiyi yeniden doğrular (moderation.py:50-52).

#### 5.1 `ModPanelView`

| Fonksiyon | Satır | Parametreler / dönüş | Ne yapar; kim çağırır |
|---|---|---|---|
| `__init__(moderation_cog, owner_id=None)` | moderation.py:1114-1117 | `moderation_cog`, `owner_id`; dönüş yok | `timeout=None` (hiçbir zaman zaman aşımı yok) ile üst sınıfı kurar; cog ve sahibini saklar (moderation.py:1115-1117). Çağıranlar: `modpanel` (moderation.py:812), argümansız `purge` (moderation.py:350). Butonlarda `custom_id` verilmediğinden, bot yeniden başlatıldığında bu görünümün butonları dosyada yeniden kaydolmaz (moderation.py:1140-1198). |
| `interaction_check(interaction)` | moderation.py:1119-1122 | `interaction: discord.Interaction`; dönüş `bool` (`async`) | `owner_id is None` ise `True`; değilse yalnızca panel sahibine izin verir (moderation.py:1119-1122). Discord.py çerçevesi her etkileşimde çağırır. |
| `_open_member_select(interaction, action, prompt)` | moderation.py:1124-1130 | `interaction`, `action: str`, `prompt: str`; dönüş yok (`async`) | Etkileşimi ephemeral `defer` eder (moderation.py:1125); sahip ve `_can_use_panel` kontrollerini yapar (moderation.py:1126-1129); `MemberSelectView(action, ...)` içeren ephemeral followup gönderir (moderation.py:1130). Çağıranlar: `btn_kick`/`btn_ban`/`btn_softban`/`btn_mute` (moderation.py:1141-1154). |
| `_open_modal_checked(interaction, modal)` | moderation.py:1132-1138 | `interaction`, `modal: discord.ui.Modal`; dönüş yok (`async`) | Modal ilk yanıt olmak zorunda olduğundan `defer` etmeden önce sahip ve yetki kontrolü yapar, sonra `send_modal` çağırır (moderation.py:1133-1138). Çağıranlar: `btn_unban` (moderation.py:1157-1158), `btn_purge` (moderation.py:1161-1162), `btn_slowmode` (moderation.py:1197-1198). |
| `btn_kick` / `btn_ban` / `btn_softban` / `btn_mute` | moderation.py:1140-1154 | Do dönüş yok (`async`) | Sırasıyla `"kick"`/`"ban"`/`"softban"`/`"timeout"` eylemleriyle `_open_member_select` çağırır (moderation.py:1141-1154). |
| `btn_unban` | moderation.py:1156-1158 | — | `_open_modal_checked` ile `UnbanModal` açar (moderation.py:1157-1158). |
| `btn_purge` | moderation.py:1160-1162 | — | `_open_modal_checked` ile `PurgeModal` açar (moderation.py:1161-1162). |
| `btn_nuke` | moderation.py:1164-1174 | — | `defer` sonrası sahip/yetki kontrolü yapar ve etkileşim kanalıyla `_show_confirm(..., "nuke", {"channel": channel}, ...)` çağırır (moderation.py:1166-1174). |
| `btn_lock` | moderation.py:1176-1194 | — | `defer` sonrası sahip/yetki kontrolü yapar; `channel.overwrites_for(ctx.guild.default_role)` üzerinden `send_messages is False` ise kilidi açar (`None`), değilse kilitler (`False`) ve `set_permissions(...)` uygular (moderation.py:1178-1194). Bu yol `_log` çağrımaz; lock/unlock admin-event kaydına işlenmez (moderation.py:1176-1194). |
| `btn_slowmode` | moderation.py:1196-1198 | — | `_open_modal_checked` ile `SlowmodeModal` açar (moderation.py:1197-1198). |

#### 5.2 `MemberSelect` ve `MemberSelectView`

| Fonksiyon | Satır | Parametreler / dönüş | Ne yapar; kim çağırır |
|---|---|---|---|
| `MemberSelect.__init__(action, moderation_cog, owner_id=None)` | moderation.py:1075-1079 | `action: str`, `moderation_cog`, `owner_id`; dönüş yok | Tek seçimli (min=max=1) `UserSelect` kurar; eylemi `action_type` olarak saklar (moderation.py:1075-1079). `MemberSelectView.__init__` çağırır (moderation.py:1108). |
| `MemberSelect.callback(interaction)` | moderation.py:1081-1102 | `interaction: discord.Interaction`; dönüş yok (`async`) | Seçilen `self.values[0]` üyesiyle çalışır (moderation.py:1082). Modal yolu `defer` edemediği için önce sahip kontrolü ve `_can_use_panel` yapar (moderation.py:1083-1087); seçilen `discord.Member` değilse ret (moderation.py:1088-1089). `kick`/`ban`/`softban` için `ReasonModal` açar (moderation.py:1091-1093). `timeout` eyleminde üye zaten susturulmuşsa `untimeout` onayı gösterir (`"ModPanel üzerinden kaldırıldı"` sebebiyle), değilse `TimeoutModal` açar (moderation.py:1094-1102). Bunların dışındaki eylem değerleri için etkileşime hiç yanıt verilmez (moderation.py:1091-1102). |
| `MemberSelectView.__init__(action, moderation_cog, owner_id=None)` | moderation.py:1106-1108 | `action: str`, `moderation_cog`, `owner_id`; dönüş yok | 120 sn zaman aşımı ile view kurar ve tek `MemberSelect` ögesini ekler (moderation.py:1107-1108). Çağıranlar: Bölüm 2'deki üye komutları ve `_open_member_select` (moderation.py:126, moderation.py:1130). |

#### 5.3 Modallar

- **`ReasonModal`** — Alan: `reason`, paragraftan oluşan isteğe bağlı metin girişi, `max_length=300` (moderation.py:928-935). `__init__(action, member, moderation_cog)` alanı saklar ve başlığı `f"{action.capitalize()} - {member.display_name}"` olarak ayarlar (moderation.py:937-942). `on_submit` (moderation.py:944-953): `defer(ephemeral=True)` yapar; boş sebebi `"Belirtilmedi"` yapar; eylem `("kick", "ban", "softban")` dışında ise ret (moderation.py:946-948); `_can_use_panel` kontrolünden sonra `{member, reason}` payload'ı ile `_show_confirm` çağırır (moderation.py:949-953).
- **`TimeoutModal`** — Alanlar: `duration` (zorunlu, kısa, `max_length=50`, `w-d-h-m`) ve `reason` (isteğe bağlı, paragraf, `max_length=300`) (moderation.py:957-970). `__init__(member, moderation_cog)` üye ve cog'u saklar (moderation.py:972-975). `on_submit` (moderation.py:977-989): `defer` yapar; `parse_timeout_duration` ile dakika hesaplar (moderation.py:980); `minutes <= 0` ise format ret'i, `minutes > 40320` ise sınır ret'i verir (moderation.py:981-984); yetki kontrolünden sonra `{"member", "minutes", "reason"}` ile `_show_confirm(..., "timeout", ...)` çağırır (moderation.py:985-989). Doğrulama, yetki kontrolünden önce yapılır (moderation.py:980-986).
- **`PurgeModal`** — Alan: `amount` (zorunlu, kısa, `max_length=4`, "1-500 arası bir sayı") (moderation.py:993-999). `__init__(moderation_cog)` (moderation.py:1001-1003). `on_submit` (moderation.py:1005-1015): `defer` yapar; `parse_purge_amount` `None` dönerse ret (moderation.py:1007-1009); yetki kontrolü sonrası etkileşim kanalı adını alıp `{"amount": amt}` ile `_show_confirm(..., "purge", ...)` çağırır (moderation.py:1010-1015).
- **`UnbanModal`** — Alanlar: `user_id_input` (zorunlu, kısa, `max_length=20`) ve `reason` (isteğe bağlı, paragraf, `max_length=300`) (moderation.py:1019-1032). `__init__(moderation_cog)` (moderation.py:1034-1036). `on_submit` (moderation.py:1038-1049): `defer` yapar; kırpılmış girdi yalnızca rakamlardan oluşmuyorsa ret (`raw.isdigit()`) (moderation.py:1040-1042); yetki kontrolü sonrası `{"user_id": int(raw), "reason": reason_val}` ile `_show_confirm(..., "unban", ...)` çağırır (moderation.py:1043-1049).
- **`SlowmodeModal`** — Alan: `seconds` (zorunlu, kısa, `max_length=10`) (moderation.py:1053-1059). `__init__(moderation_cog)` (moderation.py:1061-1063). `on_submit` (moderation.py:1065-1071): `defer` ve yetki kontrolü yapar (moderation.py:1066-1068); onay adımına **gitmeden** `_panel_ctx` ile `moderation_cog.slowmode(ctx, seconds=..., channel=interaction.channel)` çağırır ve koşulsuz "✅ Yavaş mod güncellendi." followup'ı gönderir (moderation.py:1069-1071). `slowmode` kendi içindeki `HTTPException`'ı yutup kullanıcıya hata embed'i gönderdiğinde bile bu satır başarı mesajı gönderir (moderation.py:417-423, moderation.py:1071).

#### 5.4 `ModConfirmView` — onay kapısı

| Fonksiyon | Satır | Parametreler / dönüş | Ne yapar; kim çağırır |
|---|---|---|---|
| `__init__(moderation_cog, owner_id=None, action="", payload=None, summary="")` | moderation.py:861-868 | Cog, sahip, eylem adı, payload sözlüğü, özet metni; dönüş yok | 120 sn zaman aşımı ile view kurar; `payload or {}` olarak saklar; `done=False` (moderation.py:861-868). `_show_confirm` tarafindan oluşturulur (moderation.py:848-850). |
| `interaction_check(interaction)` | moderation.py:870-873 | `interaction: discord.Interaction`; dönüş `bool` (`async`) | `owner_id is None` ise herkese izin verir; değilse yalnızca sahibe (moderation.py:870-873). |
| `_execute(ctx)` | moderation.py:875-895 | `ctx: commands.Context`; dönüş yok (`async`) | Eylem adına göre cog komutunu doğrudan çağırır: `purge`→`cog.purge(ctx, pl["amount"])`, `kick`/`ban`→`cog.<x>(ctx, pl["member"], reason=...)`, `softban`→`days` ile, `timeout`→`minutes` ile, `untimeout`, `unban`→`pl["user_id"]` ile, `nuke`→`pl["channel"]` ile; bilinmeyen eylemde `ValueError` fırlatır (moderation.py:877-895). `btn_confirm` çağırır (moderation.py:911). Doğrudan çağrı nedeniyle komut dekoratörleri (`@kumiho_check`, `@bot_has_permissions`) bu yolda çalışmaz; yetki yalnızca `btn_confirm`'deki `_can_use_panel` ile denetlenir (moderation.py:50-52, moderation.py:904). |
| `btn_confirm(interaction, button)` | moderation.py:897-915 | `interaction: discord.Interaction`, `button: discord.ui.Button`; dönüş yok (`async`) | `defer(ephemeral=True)` yapar (moderation.py:899); sahip değilse ret (moderation.py:900-901); `done` ise "zaten kullanıldı" ret'i (moderation.py:902-903); `_can_use_panel` yoksa ret (moderation.py:904-905); `done=True` yapar ve tüm alt bileşenleri devre dışı bırakır (moderation.py:906-908); `_panel_ctx` ile sahte ctx alıp `_execute(ctx)` çalıştırır (moderation.py:909-911); istisna olursa `log.exception` + hata mesajı, olmazsa başarı followup'ı (moderation.py:912-915). |
| `btn_cancel(interaction, button)` | moderation.py:917-925 | `interaction: discord.Interaction`, `button: discord.ui.Button`; dönüş yok (`async`) | `defer` yapar; sahip değilse ret (moderation.py:919-921); `done` kontrolü **yapmadan** `done=True` yapar, bileşenleri devre dışı bırakır ve iptal followup'ı gönderir (moderation.py:922-925). |

Sahte ctx notu: `_panel_ctx`, `interaction.message` üzerinden ctx üretir (moderation.py:61). Onay/panel yollarında mesaj kaynağı komut mesajıyken (`purge`'ün +1 mantığı komut mesajını siler, moderation.py:356), farklı etkileşim türlerinde `interaction.message` `None` olabilir; dosyada bu duruma özgü koruma yoktur (moderation.py:59-63).

### 6. Veritabanı etkileşimleri (moderasyon)

| Tablo / arayüz | İşlem | Satır |
|---|---|---|
| Admin-event kaydı (`bot.db.log_admin_event`) | Her moderasyon eylemi `_log` üzerinden `guild_id`, `admin_id`, `action_type`, `target_id`, `reason` ile yazılır | moderation.py:76-82 |
| Admin-event kaydı (`bot.dispatch("mod_action", ...)`) | DB yazımından önce Master Log tetikleyicisi ateşlenir; DB yazımı patlarsa dispatch çoktan gitmiş olur | moderation.py:74-82 |
| `warns` | INSERT (`guild_id`, `user_id`, `mod_id`, `reason`; sebep 1000 karaktere kırpılır), SELECT (toplam ve listeleme), DELETE (tek uyarı) | moderation.py:445-451 |
| `warns` SELECT/DELETE ayrıntısı | `warns` listesi zaman damgasına göre azalan; `clearwarn` varlık kontrolü sunucu kapsamlı SELECT, silme ise yalnızca `warn_id` koşullu DELETE | moderation.py:472-480, moderation.py:508-522 |
| `log_db_event` | `clearwarn` içinde `warn_remove` kaydı; `hasattr(self.bot, "db")` koşuluyla ve `_log`'dan önce çağrılır | moderation.py:523-525 |
| `fetch_admin_events` | `modlogs`: `guild_id`, isteğe bağlı `target_id`, `limit=min(limit, 25)` | moderation.py:767-771 |

### 7. Hata yolları (moderasyon)

- **Yakalanan hatalar:** `unban` yalnızca `discord.NotFound` yakalar (moderation.py:204-209); `softban` yalnızca `discord.HTTPException` yakalar ve loglar (moderation.py:262-268); `purge` de yalnızca `discord.HTTPException` yakalar (moderation.py:366-372); `slowmode` da yalnızca `discord.HTTPException` yakalar (moderation.py:417-423).
- **Yakalanmayan hatalar:** `kick` (moderation.py:141), `ban` (moderation.py:173), `timeout` (moderation.py:303), `untimeout` (moderation.py:331), ses komutları (moderation.py:554, moderation.py:578, moderation.py:602, moderation.py:626, moderation.py:652, moderation.py:685), `create_channel` (moderation.py:702), `delete_channel` (moderation.py:721) ve `nuke` (moderation.py:739-740) Discord çağrıları çevresinde `try/except` taşımaz; hatalar cog dışındaki genel işleyiciye yayılır. Bu dosyada cog düzeyinde hata işleyicisi yoktur (moderation.py:31-812).
- **Erken ret yolları (istisna değil, embed/metin ile dönüş):** kendi kendine/bot'a işlem ret'leri (moderation.py:131-136 ve benzeri), `can_moderate` hiyerarşi ret'leri — bunlar `can_moderate` içinde gönderilir, çağıran sessizce döner (moderation.py:90-111, moderation.py:138-139) — ses kanalı yokluğu ret'leri (moderation.py:549-553), `vdisconnect`/`vmove`/`delete_channel`/`nuke` kanal yetki ret'leri (moderation.py:650-651, moderation.py:681-684, moderation.py:717-718, moderation.py:735-736), aralık ret'leri (moderation.py:295-300, moderation.py:352-353, moderation.py:389-394), veri yokluğu ret'leri (moderation.py:482-487, moderation.py:513-518, moderation.py:773-778).
- **Panel hata yolları:** sahip değilse ret (moderation.py:900-901), onay zaten kullanıldıysa ret (moderation.py:902-903), yetki yoksa ret (moderation.py:904-905, moderation.py:949-950), onaylı işlem patlarsa `log.exception("ModPanel onayli islem basarisiz: %s", self.action)` + hata mesajı (moderation.py:912-914), bilinmeyen modal eylemi ret'i (moderation.py:947-948), geçersiz süre/sayı/ID ret'leri (moderation.py:981-984, moderation.py:1008-1009, moderation.py:1041-1042).

### 8. `Permissions` cog'u: yardımcı ve slash komutları

Komutların tamamı `@app_commands.default_permissions(administrator=True)` ve `@kumiho_check("owner")` taşır (permissions.py:24-25, permissions.py:59-60, permissions.py:85-86, permissions.py:113-114, permissions.py:134-135, permissions.py:157-158, permissions.py:181-182, permissions.py:195-196). Hiçbirinde cooldown yoktur. `kumiho_app_check` import edilmiştir ancak dosyada kullanılmaz (permissions.py:2).

| Komut | Satır | Parametreler / dönüş | Akış |
|---|---|---|---|
| `Permissions.__init__(bot)` | permissions.py:15-18 | `bot`; dönüş yok | Kategori alanları (`"Yetkilendirme"`, `"🛡️"`) ve `self.bot` atanır (permissions.py:16-18). `setup` çağırır (permissions.py:214-215). |
| `yetki` grubu | permissions.py:21 | — | `app_commands.Group(name="yetki", description="Komut yetkilerini yönetin")` (permissions.py:21). |
| `/yetki ekle` (`yetki_ekle`) | permissions.py:23-56 | `komut_adi: str`, `rol: discord.Role`; dönüş yok (`async`) | Önce prefix (`bot.get_command`) sonra slash (`bot.tree.get_commands()`) komut varlığını dener; yoksa ephemeral ret (permissions.py:29-33). Mevcut `allowed_roles` JSON'u okur; bozuk JSON'da uyarı loglayıp `[]` fallback kullanır (permissions.py:35-43). Rol ID listede yoksa ekler (permissions.py:45-46). `INSERT ... INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles) VALUES (?, ?, 1, ?) ON CONFLICT(guild_id, command_name) DO UPDATE SET allowed_roles=excluded.allowed_roles` ile yazar — çakışmada yalnızca `allowed_roles` güncellenir, mevcut `is_enabled` korunur (permissions.py:50-54). Başarı mesajı ephemeral değildir (permissions.py:56). |
| `/yetki kaldir` (`yetki_kaldir`) | permissions.py:58-82 | `komut_adi: str`, `rol: discord.Role`; dönüş yok (`async`) | Komut varlık kontrolü **yapmaz** (permissions.py:61-63). Kayıt yoksa veya `allowed_roles` boşsa ephemeral ret (permissions.py:65-66). Bozuk JSON'da uyarı + `[]` fallback (permissions.py:68-72). Rol listede varsa çıkarır; yoksa liste aynen kalır ama yine de UPDATE + başarı mesajı gönderilir (permissions.py:74-82). DB: `UPDATE command_permissions SET allowed_roles = ? WHERE guild_id = ? AND command_name = ?` (permissions.py:79-80). |
| `/yetki listele` (`yetki_listele`) | permissions.py:84-110 | Parametre yok; dönüş yok (`async`) | Sunucunun bütün `command_permissions` satırlarını çeker (permissions.py:89); kayıt yoksa bilgi mesajı (permissions.py:91-92). Boş/`'[]'` rollü satırları atlar (permissions.py:97-98); bozuk JSON'lu satırı uyarı loglayıp atlar (permissions.py:99-105); her komutu `/<ad>` başlığıyla role mention'larıyla embed'e ekler (permissions.py:101-102); alan oluşmamışsa bilgi mesajı (permissions.py:107-108). |
| `/komut-kapat` (`komut_kapat`) | permissions.py:112-131 | `komut_adi: str`; dönüş yok (`async`) | Komut varlığı kontrolü `yetki_ekle` ile aynıdır (permissions.py:116-120). `INSERT ... VALUES (?, ?, 0, '[]') ON CONFLICT(...) DO UPDATE SET is_enabled=0` — çakışmada yalnızca `is_enabled` sıfırlanır, mevcut `allowed_roles` korunur (permissions.py:122-125). |
| `/komut-ac` (`komut_ac`) | permissions.py:133-152 | `komut_adi: str`; dönüş yok (`async`) | Komut varlığı kontrolü aynıdır (permissions.py:137-141). `INSERT ... VALUES (?, ?, 1, '[]') ON CONFLICT(...) DO UPDATE SET is_enabled=1` — yeni satırda `allowed_roles='[]'` yazılırken çakışan satırda roller korunur (permissions.py:143-146). |
| `panel_yetki_group` grubu `panel-yetki` | permissions.py:154 | — | `app_commands.Group(name="panel-yetki", description="Web paneli erişim yetkilerini yönetin")` (permissions.py:154). |
| `/panel-yetki ekle` (`panel_yetki_ekle`) | permissions.py:156-178 | `hedef: Role \| Member \| User`, `seviye: Choice[str]` (`read`/`write`) (permissions.py:159-163); dönüş yok (`async`) | Hedef türünü `isinstance(hedef, discord.Role)` ile `role`/`user` diye belirler (permissions.py:164-165). `INSERT ... INTO panel_access_controls (guild_id, target_id, target_type, permission_level) ... ON CONFLICT(guild_id, target_id) DO UPDATE SET permission_level = excluded.permission_level, target_type = excluded.target_type` (permissions.py:167-171). |
| `/panel-yetki sil` (`panel_yetki_sil`) | permissions.py:180-192 | `hedef: Role \| Member \| User`; dönüş yok (`async`) | `DELETE FROM panel_access_controls WHERE guild_id = ? AND target_id = ?` çalıştırır; satır varlığı sorgulanmaz, her durumda başarı embed'i gönderir (permissions.py:184-192). |
| `/panel-yetki listele` (`panel_yetki_listele`) | permissions.py:194-212 | Parametre yok; dönüş yok (`async`) | Sunucunun `panel_access_controls` satırlarını çeker (permissions.py:198); yoksa bilgi embed'i (permissions.py:199-204); her satırda `perm_level.capitalize()` başlığıyla role mention'ı (`<@&id>`) veya kullanıcı mention'ı (`<@id>`) basar (permissions.py:207-210). `permission_level` `None` ise `.capitalize()` patlar; dosyada koruma yoktur (permissions.py:210). |
| `setup(bot)` (yetkilendirme) | permissions.py:214-215 | `bot`; dönüş yok (`async`) | `Permissions(bot)` örneğini `bot.add_cog` ile kaydeder (permissions.py:214-215). |

### 9. Veritabanı etkileşimleri (yetkilendirme)

| Tablo | İşlem | Satır |
|---|---|---|
| `command_permissions` | SELECT `allowed_roles` (ekle/kaldir), SELECT bütün satırlar (listele), INSERT/UPSERT (ekle/kapat/ac), UPDATE (kaldir) | permissions.py:35, permissions.py:50-54, permissions.py:63, permissions.py:79-80, permissions.py:89, permissions.py:122-125, permissions.py:143-146 |
| `panel_access_controls` | UPSERT (ekle), DELETE (sil), SELECT (listele) | permissions.py:167-171, permissions.py:184-185, permissions.py:198 |

### 10. Hata yolları (yetkilendirme)

- **Komut bulunamadı:** `yetki_ekle`, `komut_kapat` ve `komut_ac` prefix ve slash ağaçlarında arar; ikisinde de yoksa ephemeral ret gönderir (permissions.py:29-33, permissions.py:116-120, permissions.py:137-141). `yetki_kaldir` bu kontrolü yapmaz; olmayan komutta kayıt yoksa "özel rol bulunamadı" ret'i, kayit varsa sessiz UPDATE + başarı mesajı üretir (permissions.py:63-82). `yetki_listele`, `panel_yetki_ekle`, `panel_yetki_sil` ve `panel_yetki_listele` komut parametresi almadığından bu yolu taşımaz (permissions.py:87, permissions.py:163, permissions.py:183, permissions.py:197).
- **Bozuk JSON:** üç `allowed_roles` okuyucusu da `json.loads` hatasını yakalar — `yetki_ekle` (permissions.py:40-43) ve `yetki_kaldir` (permissions.py:68-72) `[]` fallback kullanır, `yetki_listele` satırı atlar (permissions.py:103-105). Üçü de `log.warning` ile kaydeder (permissions.py:42, permissions.py:71, permissions.py:104).
- **Kayıt yokluğu:** `yetki_kaldir` rol atanmamış komutta ephemeral ret (permissions.py:65-66); `yetki_listele` ve `panel_yetki_listele` bilgi embed/mesajı (permissions.py:91-92, permissions.py:107-108, permissions.py:199-204); `panel_yetki_sil` kayıt yokluğunda bile başarı mesajı gönderir (permissions.py:184-192).
- **Yakalanmayan hatalar:** DB çağrıları çevresinde `try/except` yoktur; kural dışı verilerde (örn. `panel_yetki_listele`'de `permission_level` `None` ise, permissions.py:210) hatalar yukarı yayılır.

### 11. Riskler ve dikkat noktaları

1. **Komut dekoratörleri panel yolunda çalışmaz.** Panelden eylem, cog metodunun doğrudan çağrılmasıyla uygulanır (moderation.py:879-893); `@kumiho_check` ve `@bot_has_permissions` denetlenmez. Tek yetki denetimi, onay anındaki `_can_use_panel` çağrısıdır (moderation.py:904-905). Bot izinleri onay anında yeniden doğrulanmaz (moderation.py:875-895).
2. **`_can_use_panel` fail-closed ama sessizdir.** İstisna yutulur ve log yazılmaz (moderation.py:56-57); yetki sistemi bozulursa panel sessizce reddeder, sebep izlenemez.
3. **`interaction_check` sahip yokken herkese açıktır.** `owner_id=None` ise `ModConfirmView` (moderation.py:870-873) ve `ModPanelView` (moderation.py:1119-1122) herkesin etkileşimine izin verir; `_show_confirm` sahibi etkileşim kullanıcısıyla doldurur (moderation.py:848) ancak kod yolunda `owner_id` verilmeyen bir kurulum eklenirse onay kapısı düşer.
4. **`ModConfirmView` onay mesajını güncellemeden bırakır.** Başarı/iptal followup'ı yeni mesaj olarak gönderilir; orijinal onay mesajındaki butonlar görsel olarak devre dışı bırakılsa da mesaj düzenlenmez (moderation.py:906-915). `btn_cancel`, `done` kontrolü yapmadan bileşenleri devre dışı bırakır ve iptal mesajı gönderir (moderation.py:922-925).
5. **`btn_lock` ve `SlowmodeModal` onaysız ve kısmen logsuzdur.** `btn_lock` kanal izinlerini doğrudan değiştirir ve `_log` çağrımaz (moderation.py:1185-1194). `SlowmodeModal` onaya gitmeden komutu çalıştırır ve iç hata olsa bile koşulsuz başarı mesajı gönderir (moderation.py:1069-1071, moderation.py:417-423). Yıkıcı işlemlerin "onaylanmadan çalışmaz" iddiası bu iki yol için geçerli değildir (moderation.py:855-859).
6. **`timeout` alt sınırı yoktur.** Prefix yolunda yalnızca üst sınır denetlenir (moderation.py:295); negatif `minutes` `timedelta` ile Discord'a gider ve hata yakalanmaz (moderation.py:302-303). Alt sınır yalnızca panel yolundaki `TimeoutModal`'da vardır (moderation.py:981).
7. **`slowmode` ayrıştırıcı hatası.** `"s"` silme, `"sn"` silmeden önce yapılır; `"5sn"` gibi girdiler `"5n"` olup geçersiz sayılır (moderation.py:388-394). Ayrıca `delay < 0` kontrolü `isdigit()` dalından sonra ulaşılamazdır, çünkü negatif sayı `isdigit()` olamaz (moderation.py:391-397).
8. **`purge` +1 varsayımı panel yolunda kırılgandır.** Miktar, komut mesajını da silmek için +1 yapılır ve silinen sayı `-1` ile raporlanır (moderation.py:356-357). Panel üzerinden sahte ctx ile çağrıldığında (moderation.py:879, moderation.py:909) silinen ilk mesaj komut mesajı olmayabilir; raporlanan sayı ve silinen içerik buna göre kayar.
9. **`ctx.send(..., ephemeral=True)` prefix yolunda kullanılır.** Argümansız üye seçimi ve `modpanel` mesajları prefix `Context.send`'e `ephemeral=True` ile gönderilir (moderation.py:126, moderation.py:158, moderation.py:227, moderation.py:282, moderation.py:320, moderation.py:812). Bu dosyada bu argümanın prefix ctx'de davranışına özgü koruma veya açıklama yoktur.
10. **Docstring konumları.** `kick`, `ban`, `timeout` ve `untimeout`'ta argümansız üye seçim bloğu docstring'den önce yer alır; yardım sistemi bu blokları komut açıklaması olarak görmez (moderation.py:125-130, moderation.py:157-162, moderation.py:281-288, moderation.py:319-324).
11. **`warns` ve `modlogs` zaman damgasını dizgi varsayar.** `timestamp[:10]` (moderation.py:494) ve `timestamp[:16]` (moderation.py:785) dilimleri, DB'nin zaman damgasını metin olarak döndürdüğüne güvenir; `None`/sayısal değerler patlar ve dosyada koruma yoktur.
12. **`clearwarn` silme sorgusu sunucu koşulsuzdur.** Varlık kontrolü `guild_id` ile yapılır ama DELETE yalnızca `warn_id` koşuludur (moderation.py:508-522). `warn_id` tekil anahtar varsayılıyorsa sorun yoktur; dosyada bu varsayım belgelenmez.
13. **`nuke` atomik değildir.** Klon → sil → konumu ayarla sırası arada hata olursa yarım kanal durumu bırakır; `try/except` yoktur (moderation.py:739-741).
14. **`_log` önce dispatch, sonra DB yazar.** DB yazımı başarısız olursa `mod_action` olayı çoktan yayınlanmış olur; tutarsızlık dosyada telafi edilmez (moderation.py:74-82). `_log`, `ctx.guild.id` ve `ctx.author.id` varsayar (moderation.py:77-78); DM ctx bu satırlarda patlar.
15. **`MemberSelect` bilinmeyen eyleme yanıt vermez.** `kick`/`ban`/`softban`/`timeout` dışındaki eylem değerinde callback sessizce döner ve etkileşim yanıtlanmaz (moderation.py:1091-1102).
16. **`Permissions` yetki komutunda sessiz başarılar.** `yetki_kaldir`, rol listede yoksa bile UPDATE + başarı mesajı gönderir (permissions.py:74-82); `panel_yetki_sil`, kayıt yoksa bile başarı embed'i gönderir (permissions.py:184-192); `yetki_ekle` çakışmada `is_enabled`'i koruması komut kapalıyken rol eklemenin komutu açmayacağı anlamına gelir (permissions.py:50-54).
17. **`komut_kapat`/`komut_ac` UPSERT asimetrisi.** INSERT dalı `allowed_roles` yazar ama ON CONFLICT dalı yazmaz; yani `komut-ac` mevcut rolleri silmez, yalnızca `is_enabled=1` yapar (permissions.py:143-146). Yeni satırdaki `'[]'` varsayılanı ile mevcut satır davranışı farklıdır.
18. **Kullanılmayan import.** `permissions.py`'de `kumiho_app_check` import edilir ancak hiç kullanılmaz (permissions.py:2); slash komutları bunun yerine `@kumiho_check("owner")` kullanır (permissions.py:25, permissions.py:114, permissions.py:135).

### 12. Bilinmeyenler (dosya dışı)

- `@kumiho_check("owner")` dizgesinin hangi rollere/üyelere izin verdiği `core/checks.py` içindedir; bu dosyada yalnızca dekoratörün varlığı doğrulanabilir (moderation.py:17, permissions.py:2).
- `evaluate_kumiho_permissions(interaction, "modpanel", "owner")` çağrısının `modpanel` anahtarının anlamı ve reddettiği durumlarda ürettiği yan etkiler `core/checks.py`'dedir (moderation.py:55).
- `bot.db` metotları (`log_admin_event`, `fetch_admin_events`, `log_db_event`, `execute`, `fetchone`, `fetchall`) ve `warns`/`command_permissions`/`panel_access_controls` tablolarının şemaları bu iki dosyada tanımlı değildir (moderation.py:76-82, permissions.py:50-54, permissions.py:167-171).
- `dispatch("mod_action", ...)` olayını dinleyenin kim olduğu bu iki dosyada yoktur (moderation.py:74).

---

## 05 — Administration: Kurulum (`setup.py`), Kanal Log Ayarları (`settings.py`), DB Log Ayarları (`db_settings.py`)

> Kapsam: `Commands/administration/setup.py` (1523 satır), `Commands/administration/settings.py` (216 satır), `Commands/administration/db_settings.py` (322 satır), `Commands/administration/__init__.py` (6 satır). Bu parça yalnızca bu dört dosyayı belgeler; başka dosyalara atıflar yalnızca "kim çağırır" bilgisi için verilir. Tüm iddialar `dosya:satır` biçimindedir. Kod değiştirilmemiştir.
>
> Satır sayıları `wc -l` ile doğrulanmıştır: `setup.py:1523`, `settings.py:216`, `db_settings.py:322`, `__init__.py:6` (toplam 2067).

### 1. Genel mimari

| Dosya | Cog / sınıf | Dışa açık komut kökü | Yükleme (`setup(bot)`) |
|---|---|---|---|
| `setup.py` | `SetupSystem` (`setup.py:1499`) | `setup` (`setup.py:1509`) | `setup.py:1522-1523` |
| `settings.py` | `Settings` (`settings.py:10`) | `log` grubu (`settings.py:26`) | `settings.py:215-216` |
| `db_settings.py` | `DBSettings` (`db_settings.py:9`) | `db` grubu (`db_settings.py:20`), `dblog` (`db_settings.py:278`) | `db_settings.py:321-322` |
| `__init__.py` | — (sınıf/fonksiyon yok) | — | — |

- Üç cog da aynı kategori meta verisini taşır: sınıf düzeyi `category = "Yönetim ve Ayarlar"`, `category_emoji = "⚙️"` (`setup.py:1500-1501`, `settings.py:11-12`, `db_settings.py:10-11`) ve `__init__` içinde örnek düzeyi olarak tekrarlanır (`setup.py:1504-1505`, `settings.py:16-17`, `db_settings.py:15-16`); `self.bot = bot` ataması üçünde de vardır (`setup.py:1506`, `settings.py:18`, `db_settings.py:17`). Kategori, `main.py:98-99` tarafında cog yardım gruplaması için okunur.
- Yükleme: `main.py:508-514` `Commands/administration/` dizinindeki dosyaları `Commands.administration.<modül>` uzantısı olarak yükler; her modülün `setup(bot)` fonksiyonu cog'u ekler (`setup.py:1522`, `settings.py:215`, `db_settings.py:321`).
- `settings.py` ile `db_settings.py` aynı 23 şalter kolonu üzerinde çalışır ve birbirini senkronize etmeye çalışır: `settings.py:67-73` (`_toggle_log` içinde `db_log_settings`), `db_settings.py:130-135` (`_toggle_db_log` içinde `log_settings`). Kolon listesinin kanonik tanımı `LOG_CATEGORIES` içindedir (`setup.py:10-20`).
- `setup.py` bir komut cog'undan çok bir **View/Modal kurulum sihirbazı**dır: tek prefix komutu `f.setup` (`setup.py:1509-1519`) bir `SetupMainView` gönderir; geri kalan her şey `discord.ui` callback'leridir (sınıf envanteri §7).

#### 1.1 Yetki modeli (kritik özet)

- **Yalnızca `f.setup` yetkilidir**: `@kumiho_check("owner")` dekoratörü `setup.py:1510` satırındadır. `core/checks.py:100-110` (`kumiho_check`), `core/checks.py:20` (`evaluate_kumiho_permissions`) fonksiyonuna devreder; bot sahibi her zaman geçer (`core/checks.py:44-45`), sunucu sahibi geçer (`core/checks.py:49`), `command_permissions` tablosundaki özel rol kaydı varsa o rol zorunludur (`core/checks.py:56-88` civarı; kayıt satırı `core/checks.py:56`), yönetici (administrator) geçer (`core/checks.py:52`, `core/checks.py:89`), hiçbiri yoksa `"owner"` varsayılanı reddeder (`core/checks.py:93`).
- **`f.log`, `f.db`, `f.dblog` ve alt komutlarında yetki dekoratörü yoktur**: `settings.py` ve `db_settings.py` dosyalarında `kumiho_check` importu veya `@commands.check` kullanılmaz (`settings.py:2-6` yalnızca `logging`, `discord`, `commands`, `EmbedBuilder` import eder; `db_settings.py:2-4` yalnızca `logging`, `discord`, `commands`). Sonuç: bu komutları **sunucudaki herkes** çağırabilir (bkz. Risk R1, §11).
- **View/Modal callback'lerinde de yetki kontrolü yoktur**: `setup.py` içindeki hiçbir `callback`, `quick_setup`, `save_setup`, `reset_*` veya `on_submit` metodu `interaction.user` izin kontrolü yapmaz (örn. `setup.py:147`, `setup.py:291`, `setup.py:323`, `setup.py:486`). Panel mesajını görebilen herkes düğmeleri kullanabilir (bkz. Risk R2).

#### 1.2 Veritabanı tabloları ve dosyaları

| Hedef | Kullanıldığı yerler |
|---|---|
| `log_settings` (guild başına 1 satır; kanal kolonları + `*_on` şalterleri) | `settings.py:23-24`, `settings.py:52-53`, `settings.py:64-65`; `setup.py:58`, `setup.py:64`, `setup.py:80`, `setup.py:120-122`, `setup.py:176-191`, `setup.py:210`; `db_settings.py:132-133` |
| `db_log_settings` (dashboard arşiv şalterleri) | `db_settings.py:23-24`, `db_settings.py:127-128`; senkron: `settings.py:69-70`, `setup.py:60`, `setup.py:82`, `setup.py:195-196`; silme: `setup.py:211` |
| `db_event_logs` (kayıt arşivi; okuma) | `db_settings.py:294`, `db_settings.py:297` |
| `ticket_settings` (`category_id`, `log_channel_id`, `support_role_id`, `panel_title`, `panel_desc`) | `setup.py:293-295`, `setup.py:312-314`, `setup.py:326`, `setup.py:338` |
| `private_voice_hubs` (`hub_id`, `category_id`) | `setup.py:404-405`, `setup.py:421-422`, `setup.py:434` |
| `level_settings`, `level_rewards`, `level_multipliers`, `level_ignores`, `levels` | `setup.py:494-497`, `setup.py:542-545`, `setup.py:607-608`, `setup.py:617`, `setup.py:627`, `setup.py:663-670`, `setup.py:686-689`, `setup.py:701-703`, `setup.py:725-727` |
| `custom_forms`, `form_questions` | `setup.py:808-822`, `setup.py:829`, `setup.py:1019-1022`, `setup.py:1039` |
| `web_actions` (`action_type="summon_form"`, `status="pending"`) | `setup.py:865-868` |
| `suggestion_config` | `setup.py:1100-1103`, `setup.py:1118-1121`, `setup.py:1133` |
| `Data/automod.json` (DB değil, JSON dosyası) | `setup.py:1156`, `setup.py:1172`, `setup.py:1249`, `setup.py:1279`, `setup.py:1303` |

SQL'in büyük kısmı parametrelidir; ancak kolon adı dinamik üretildiği için f-string kullanılır (örn. `settings.py:53`, `settings.py:65`, `setup.py:58`, `db_settings.py:128`). Kolon adları her zaman kod içi sabit listelerden geldiği için enjeksiyon yüzeyi pratikte yoktur; ayrıntı Risk R6 (§11).

---

### 2. `Commands/administration/__init__.py` (6 satır)

Dosya bütünüyle okundu; içeriği `from __future__ import annotations` (`__init__.py:1`) ve paket docstring'idir (`__init__.py:2-6`). Sınıf veya fonksiyon içermez; dışa aktarım (`__all__`) yoktur. Tek işlevi, `Commands.administration` paketini import edilebilir bir paket olarak işaretlemektir; cog yüklemesini `main.py:508-514` ayrıca `load_extension(f"Commands.administration.{module}")` ile yapar.

---

### 3. `settings.py` — Kanal (Discord embed) log ayarları

Sınıf: `Settings(commands.Cog)` (`settings.py:10`), docstring "Sunucu ayarları ve sistem yapılandırmaları." (`settings.py:13`). Modül düzeyi: `log = logging.getLogger(__name__)` (`settings.py:8`), kullanılmayan `EmbedBuilder` importu (`settings.py:6`).

#### 3.1 Fonksiyon envanteri

| Fonksiyon | Satır | Ne yapar | Kim çağırır | Parametreler → Dönüş |
|---|---|---|---|---|
| `Settings.__init__(self, bot)` | `settings.py:15-18` | Kategori meta verisini ve `self.bot`'u ayarlar | `setup(bot)` (`settings.py:215-216`) | `bot: commands.Bot` → `None` |
| `Settings.get_log_settings(self, guild_id)` | `settings.py:21-24` | `INSERT OR IGNORE` ile satırı garanti eder, sonra `SELECT *` döndürür | **Bu dosyada çağıran yok**; başka cog'lar kendi sürümlerini tanımlar (örn. `Events/messages.py:16`) | `guild_id: int` → `log_settings` satırı (`sqlite3.Row`/`dict` benzeri) |
| `Settings.log(self, ctx)` | `settings.py:27-35` | `f.log` kökü: `LogSetupView`'li kurulum embed'i gönderir | Discord komut çağrısı (`f.log`) | `ctx` → `None` (`ctx.send` yan etkisi) |
| `Settings.log_set(self, ctx, log_type, channel)` | `settings.py:39-55` | `f.log set <tür> <#kanal>`: tür→kolon eşlemesiyle kanal kaydeder | `f.log set ...` | `log_type: str`, `channel: discord.TextChannel` → `None` |
| `Settings._toggle_log(self, ctx, column_name, state, log_name)` | `settings.py:57-76` | Şalter yazma çekirdeği (§3.3) | Tüm `log_*` alt komutları | `column_name: str`, `state: str`, `log_name: str` → `None` |
| Her `log_<grup>` / `log_<grup>_<olay>` metodu | `settings.py:80-213` | Tek satırlık sarmalayıcılar (§3.4 tablosu) | İlgili `f.log ...` çağrısı | `ctx`, (`state: str` yalnız alt komutlarda) → `None` |
| `setup(bot)` | `settings.py:215-216` | `bot.add_cog(Settings(bot))` | `main.py:514` | `bot` → `None` |

#### 3.2 Komut ağacı: `f.log`

```
f.log                                   settings.py:26-35   (invoke_without_command=True)
├── f.log set <tür> <#kanal>           settings.py:38-55
├── f.log text    delete|edit  <on|off> settings.py:79-89
├── f.log voice   join|switch|stream <on|off>  settings.py:92-106
├── f.log mod     role|channel|msg <on|off>    settings.py:109-123
├── f.log server  update|emoji|role|perm <on|off> settings.py:126-144
├── f.log warn    add|remove <on|off>  settings.py:147-157
├── f.log ticket  create|close <on|off> settings.py:160-170
├── f.log app     create|accept|reject <on|off> settings.py:173-187
├── f.log invite  create|use <on|off>  settings.py:190-200
└── f.log role    add|remove <on|off>  settings.py:203-213
```

- **Kök komut `log`** (`settings.py:26-35`): `invoke_without_command=True` olduğu için alt komutsuz çağrıda embed + `LogSetupView(self.bot)` gönderilir (`settings.py:29-35`). `LogSetupView` fonksiyon içi (late) import edilir (`settings.py:29`) — bu, `setup.py` ile olası döngüsel importu önler. Docstring yanlışlıkla "Kullanım: `f.log`" der (`settings.py:28`).
- **Grup kökleri** (`log_text` vb., örn. `settings.py:80-81`): alt komut verilmezse kullanım metnini düz metin olarak gönderir; DB'ye dokunmaz.
- **`log set`** (`settings.py:38-55`): `types` sözlüğü dokuz Türkçe türü kolonlara eşler: `mesaj→msg_channel`, `ses→ses_channel`, `uyari→uyari_channel`, `ticket→ticket_channel`, `mod→mod_channel`, `basvuru→basvuru_channel`, `davet→davet_channel`, `sunucu→sunucu_channel`, `rol→rol_channel` (`settings.py:41-45`). `log_type.lower()` sonrası bilinmeyen türde erken dönüş + geçerli liste mesajı (`settings.py:46-49`). Akış: satır garanti (`settings.py:52`) → `UPDATE log_settings SET <kolon>=?` (`settings.py:53`) → onay mesajı (`settings.py:55`). **Yetki kontrolü yoktur** (§1.1). `channel` parametresi `discord.TextChannel` converter ile çözülür (`settings.py:39`); kategori/ses kanalı geçilemez.
- **`get_log_settings`** (`settings.py:21-24`): `guild_id`, SQL'de `str(guild_id)` olarak bağlanır (`settings.py:23-24`). Dönüş, `fetchone` sonucudur; satır yoksa `INSERT OR IGNORE` sonrası ikinci sorgu satırı bulur. Dosyada çağıranı yoktur; API yüzeyi olarak kalmıştır.

#### 3.3 `_toggle_log` çekirdeği (`settings.py:57-76`)

1. `state.lower()`; `["on","off"]` dışında ise hata mesajı + erken dönüş (`settings.py:58-60`).
2. `val = 1 if on else 0` (`settings.py:61`).
3. `log_settings` satırını garanti edip kolonu günceller (`settings.py:64-65`) — **bu adım try/except dışındadır; hata yayılır**.
4. `db_log_settings`'e aynı güncellemeyi dener; `try/except Exception: pass` ile hatayı yutar (`settings.py:68-73`). Yorum: "Sütun henüz `db_log_settings`'de yoksa ... göz ardı edebiliriz" (`settings.py:72`).
5. `✅ <log_name> kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı/kapatıldı**.` gönderir (`settings.py:75-76`). **`db_log_settings` güncellemesi başarısız olsa bile mesaj "senkronize olarak" der** (Risk R4).

#### 3.4 Alt komut tablosu (23 şalter)

Her satır: grup kökü (yalnız kullanım metni) + olaya ait komut; hepsi `_toggle_log(ctx, kolon, state, görünen_ad)` çağırır. Parametre: `state: str` (`on|off`, `settings.py:58` doğrulanır).

| Komut | Satır | Kolon | Görünen ad |
|---|---|---|---|
| `f.log text delete` | `settings.py:83-85` | `msg_delete_on` | Silinen mesaj |
| `f.log text edit` | `settings.py:87-89` | `msg_edit_on` | Düzenlenen mesaj |
| `f.log voice join` | `settings.py:96-98` | `ses_join_on` | Sese giriş/çıkış |
| `f.log voice switch` | `settings.py:100-102` | `ses_switch_on` | Kanal değiştirme |
| `f.log voice stream` | `settings.py:104-106` | `ses_stream_on` | Kamera/Yayın |
| `f.log mod role` | `settings.py:113-115` | `mod_role_on` | Yetkili rol verme/alma |
| `f.log mod channel` | `settings.py:117-119` | `mod_channel_on` | Yetkili kanal oluşturma/silme |
| `f.log mod msg` | `settings.py:121-123` | `mod_msg_on` | Yetkili başkasının mesajını silme |
| `f.log server update` | `settings.py:130-132` | `srv_update_on` | Sunucu ayar |
| `f.log server emoji` | `settings.py:134-136` | `srv_emoji_on` | Emoji ekleme/çıkarma |
| `f.log server role` | `settings.py:138-140` | `srv_role_on` | Sunucuda yeni rol oluşturma/silme |
| `f.log server perm` | `settings.py:142-144` | `srv_perm_on` | Kanal izinleri güncelleme |
| `f.log warn add` | `settings.py:151-153` | `warn_add_on` | Uyarı ekleme |
| `f.log warn remove` | `settings.py:155-157` | `warn_remove_on` | Uyarı silme |
| `f.log ticket create` | `settings.py:164-166` | `ticket_create_on` | Ticket oluşturma |
| `f.log ticket close` | `settings.py:168-170` | `ticket_close_on` | Ticket kapatma |
| `f.log app create` | `settings.py:177-179` | `app_create_on` | Başvuru oluşturma |
| `f.log app accept` | `settings.py:181-183` | `app_accept_on` | Başvuru kabul |
| `f.log app reject` | `settings.py:185-187` | `app_reject_on` | Başvuru red |
| `f.log invite create` | `settings.py:194-196` | `invite_create_on` | Davet oluşturma |
| `f.log invite use` | `settings.py:198-200` | `invite_use_on` | Davet kullanma |
| `f.log role add` | `settings.py:207-209` | `role_add_on` | Rol verilme |
| `f.log role remove` | `settings.py:211-213` | `role_remove_on` | Rol alınma |

Grup köklerinin satırları: `text` `settings.py:79-81`, `voice` `settings.py:92-94`, `mod` `settings.py:109-111`, `server` `settings.py:126-128`, `warn` `settings.py:147-149`, `ticket` `settings.py:160-162`, `app` `settings.py:173-175`, `invite` `settings.py:190-192`, `role` `settings.py:203-205`.

---

### 4. `db_settings.py` — DB (dashboard) log ayarları ve `dblog`

Sınıf: `DBSettings(commands.Cog)` (`db_settings.py:9`). `settings.py` ile birebir aynı 23 şalter komutunu `f.db` altında sunar; farkı birincil tablonun `db_log_settings` olması ve ek olarak panel + `dblog` sorgu komutunun bulunmasıdır.

#### 4.1 Fonksiyon envanteri

| Fonksiyon | Satır | Ne yapar | Kim çağırır | Parametreler → Dönüş |
|---|---|---|---|---|
| `DBSettings.__init__(self, bot)` | `db_settings.py:14-17` | Kategori + `self.bot` | `setup(bot)` (`db_settings.py:321-322`) | `bot` → `None` |
| `DBSettings.db(self, ctx)` | `db_settings.py:21-118` | `f.db` paneli: tüm şalter durumlarını embed olarak gösterir | `f.db` | `ctx` → `None` |
| iç fonksiyon `sw(col)` | `db_settings.py:27-28` | `🟢 Açık` / `🔴 Kapalı` metni üretir | `db` metodu içindeki alanlar | `col: str` → `str` |
| `DBSettings._toggle_db_log(self, ctx, column_name, state, log_name)` | `db_settings.py:121-138` | Şalter yazma çekirdeği (§4.3) | Tüm `db_*` alt komutları | bkz. §4.3 → `None` |
| `db_<grup>` / `db_<grup>_<olay>` | `db_settings.py:142-275` | `settings.py` ile aynı 23 sarmalayıcı | `f.db ...` | `ctx`, `state: str` → `None` |
| `DBSettings.dblog(self, ctx, event_type=None, user=None, limit=10)` | `db_settings.py:279-319` | `db_event_logs` kayıtlarını listeler (§4.4) | `f.dblog` | bkz. §4.4 → `None` |
| `setup(bot)` | `db_settings.py:321-322` | Cog kaydı | `main.py:514` | `bot` → `None` |

#### 4.2 `f.db` paneli (`db_settings.py:21-118`)

Akış: `db_log_settings` satırı garanti edilir (`db_settings.py:23`), `SELECT *` çekilir ve `dict(row)`'a çevrilir (`db_settings.py:24-25`). İç `sw(col)` yardımcısı `row.get(col, 0)` üzerinden durum metni üretir (`db_settings.py:27-28`) — **kolon tabloda yoksa `🔴 Kapalı` gösterir, hata vermez**. Embed alanları: Mesaj (`db_settings.py:43-47`), Ses (`db_settings.py:48-57`), Moderatör (`db_settings.py:58-66`), Sunucu (`db_settings.py:67-76`), Uyarı & Ticket (`db_settings.py:77-86`), Başvuru & Davet & Rol (`db_settings.py:87-97`), Komut Referansı (`db_settings.py:98-116`). Footer: "Discord embed logları için: f.log | Sistem: DB Arşiv Log" (`db_settings.py:117`).

Dikkat: Ses alanında `ses_camera_on` kolonu da gösterilir (`db_settings.py:54`) ama bu kolon için ne `f.db` ne `f.log` altında açma/kapama komutu tanımlıdır (dosyalarda geçen tek `ses_camera_on` burasıdır) — panelde sürekli `🔴 Kapalı` görünecek ölü bir göstergedir (Risk R7).

#### 4.3 `_toggle_db_log` çekirdeği (`db_settings.py:121-138`)

`settings.py:57-76` ile simetriktir, birincil hedef ters çevrilmiştir:

1. `state` doğrulama (`db_settings.py:122-124`), `val` hesabı (`db_settings.py:125`).
2. Birincil: `db_log_settings` güncelleme — try/except **dışında** (`db_settings.py:127-128`).
3. İkincil senkron: `log_settings` güncelleme `try/except Exception: pass` içinde (`db_settings.py:131-135`).
4. Onay mesajı yine "senkronize olarak" ifadesiyle gönderilir (`db_settings.py:137-138`).

Alt komutların kolon/görünen-ad eşlemesi `settings.py` tablosunun aynısıdır; satırlar: `text` grubu `db_settings.py:141-151`, `voice` `db_settings.py:154-168`, `mod` `db_settings.py:171-185`, `server` `db_settings.py:188-206`, `warn` `db_settings.py:209-219`, `ticket` `db_settings.py:222-232`, `app` `db_settings.py:235-249`, `invite` `db_settings.py:252-262`, `role` `db_settings.py:265-275`. Örn. `db_text_delete` → `_toggle_db_log(ctx, "msg_delete_on", state, "Silinen mesaj")` (`db_settings.py:146-147`).

#### 4.4 `f.dblog [tür] [@kullanıcı] [limit]` (`db_settings.py:278-319`)

- İmzası: `dblog(ctx, event_type: str = None, user: discord.Member = None, limit: int = 10)` (`db_settings.py:279`).
- `event_type` yoksa 23 geçerli türü listeler (`db_settings.py:282-291`). Tür listesi sabit geçerli değerleri doğrular gibi görünse de **kullanıcı girdisi doğrulanmaz**; yalnızca sorguda parametre olarak bağlanır (`db_settings.py:294-298`) — enjeksiyon olmaz ama bilinmeyen tür boş sonuç verir.
- Sorgu: kullanıcı verilmişse `user_id` filtresi eklenir (`db_settings.py:293-295`), yoksa eklenmez (`db_settings.py:296-298`). Sıralama `timestamp DESC LIMIT ?` (`db_settings.py:294`).
- Sonuç yoksa `❌ Bu kritere uygun log bulunamadı.` (`db_settings.py:302-303`).
- Embed inşası: her satır için `log_id/user_id/details/timestamp` alınır (`db_settings.py:310`), kullanıcı mention'ı `<@{u_id}>` (`db_settings.py:311`), `details` 800 karakterde kesilir (`db_settings.py:314-315`). **`details` `None` ise `len(details)` `TypeError` fırlatır ve komut hata yoluna düşer** (Risk R8). `limit` üst sınırı yoktur; Discord embed alan sınırları (25 alan) aşılırsa API hatası oluşur (Risk R8). Dönüş: `ctx.send(embed=...)` (`db_settings.py:319`).

---

### 5. `setup.py` — Kurulum sihirbazının giriş noktası

#### 5.1 Modül düzeyi sabitler ve importlar

- Importlar: `discord`, `commands`, `logging`, `asyncio`, `kumiho_check` (`setup.py:2-6`); `log = logging.getLogger(__name__)` (`setup.py:8`).
- `LOG_CATEGORIES` (`setup.py:10-20`): 9 kategori anahtarı (`text`, `voice`, `mod`, `server`, `warn`, `ticket`, `app`, `invite`, `role`); her biri `title`, `channel_col`, `toggles` (kolon→etiket) içerir. 23 şalterin tamamı burada tanımlıdır (örn. `text`: `msg_delete_on`, `msg_edit_on`, `setup.py:11`). Bu sözlük; `LogToggleView` buton üretimi (`setup.py:37-47`), `LogDetailedSettingsDropdown.callback` kanal kolonu çözümü (`setup.py:127`) tarafından okunur. Dışarıdan değiştirilmez.

#### 5.2 `SetupSystem` cog'u ve `f.setup` komutu

| Öğe | Satır |
|---|---|
| `class SetupSystem(commands.Cog)` | `setup.py:1499` |
| `SetupSystem.__init__` | `setup.py:1503-1506` |
| `setup_cmd` (`@commands.command(name="setup")` + `@kumiho_check("owner")`) | `setup.py:1509-1519` |
| modül `setup(bot)` | `setup.py:1522-1523` |

`setup_cmd(self, ctx)` akışı (`setup.py:1511-1519`): yetki dekoratörü engellerse komut çalışmaz (§1.1); aksi hâlde tek argümansız kurulum menüsü embed'i + `SetupMainView(self.bot)` gönderilir. Parametre almaz, dönüşü `None`'dır (yan etki `ctx.send`). Çağıran: Discord prefix çağrısı `f.setup`; ayrıca `f.log` panelindeki "Ana Menüye Dön" yolu aynı View'e döner (`setup.py:221-227`).

#### 5.3 Ana menü: `SetupMainView` → `SetupDropdown` (`setup.py:1398-1496`)

- `SetupMainView.__init__(bot)` (`setup.py:1493-1496`): `timeout=None` View; tek öğe `SetupDropdown(bot)`.
- `SetupDropdown.__init__(bot)` (`setup.py:1399-1412`): 9 seçenek — `log`, `ticket`, `voice`, `level`, `app`, `suggestion`, `automod`, `forum`, `giveaway` (`setup.py:1401-1409`).
- `SetupDropdown.callback(interaction)` (`setup.py:1414-1489`): seçilen değere göre ilgili `*SetupView`'e `edit_message` ile geçer. Eşlemeler: `log→LogSetupView` (`setup.py:1417-1423`), `ticket→TicketSetupView` (`setup.py:1424-1431`), `voice→VoiceSetupView` (`setup.py:1432-1439`), `level→LevelSetupView` (`setup.py:1440-1447`), `suggestion→SuggestionSetupView` (`setup.py:1456-1463`), `automod→AutoModSetupView` (`setup.py:1464-1471`), `forum→ForumSetupView` (`setup.py:1472-1479`), `giveaway→GiveawaySetupView` (`setup.py:1480-1487`).
- **Bilinen kusur**: seçenek değeri `"app"` iken (`setup.py:1405`) dal kontrolü `elif sys_type == "form"` biçimindedir (`setup.py:1448`); `"app"` hiçbir dala girmez ve `else` yoluna düşer: "Bu modül (app) henüz yüklenmedi!" ephemeral mesajı (`setup.py:1488-1489`). Yani ana menüden Başvuru/Form sihirbazına **ulaşılamaz**; `FormSetupView`'e yalnızca `Commands/forms.py:574` üzerinden (form komut içinden) ve sınıfın kendi iç akışından erişilir (Risk R3, §11).

---

### 6. Setup sihirbazı akışı (adım adım)

```
[1] f.setup  (owner yetkisi, setup.py:1510)
      └─ SetupMainView + SetupDropdown                       setup.py:1492-1496, 1398-1412
[2] Kullanıcı sistem seçer → SetupDropdown.callback          setup.py:1414-1489
      ├─ log       → LogSetupView                            setup.py:140-227
      ├─ ticket    → TicketSetupView                         setup.py:271-353
      ├─ voice     → VoiceSetupView                          setup.py:384-440
      ├─ level     → LevelSetupView                          setup.py:642-745
      ├─ app       → (ulaşılamaz; "form" dalı uyumsuz)       setup.py:1405 vs 1448  ⚠
      ├─ suggestion→ SuggestionSetupView                     setup.py:1081-1140
      ├─ automod   → AutoModSetupView                        setup.py:1224-1317
      ├─ forum     → ForumSetupView                          setup.py:1320-1338
      └─ giveaway  → GiveawaySetupView                       setup.py:1359-1377
[3] Sistem View'i içinde üç yol: Hızlı Kurulum / Özel (Kaydet) / Sıfırla
[4] (Form'a özel) Adım 1→2→3→4 çok aşamalı sihirbaz         setup.py:982-1064
```

Ortak desen (hemen her `*SetupView`'de aynıdır): tek seçimli `ChannelSelect`/`RoleSelect` öğeleri üst sınıfa alan yazar (`self.channel_id` vb.), `update_save_button` üçü de dolunca Kaydet düğmesini etkinleştirir, "✨ Hızlı Kurulum" düğmesi kanal/kategori oluşturup DB'ye yazar, "🗑️" düğmesi DB satırını siler. Her alt sistem aşağıda belgelenmiştir.

#### 6.1 Log sistemi (`setup.py:22-227`)

- **`LogSetupView(bot)`** (`setup.py:140-144`): `timeout=None`; tek öğe `LogDetailedSettingsDropdown(bot)`. Çağıranlar: `SetupDropdown.callback` (`setup.py:1423`), `f.log` kökü (`settings.py:29-35`), `LogToggleView.back_callback` geri dönüşü (`setup.py:91-97`).
- **`LogSetupView.quick_setup`** (`setup.py:146-205`, "✨ Hızlı Kurulum"): `guild.create_category("Kumiho Loglar")` (`setup.py:152`) → `@everyone` (`guild.default_role`) için `view_channel=False` (`setup.py:154`) → 9 kanal oluşturulur (`setup.py:157-173`, her kanal arası `asyncio.sleep(0.5)` rate-limit koruması, `setup.py:173`) → ID'ler `log_settings`'e yazılır (`setup.py:176-179`) → 23 şalter `1` yapılır ve her biri için ayrıca `db_log_settings` senkronu denenir (`setup.py:181-198`; hata `log.warning` ile yutulur, `setup.py:197-198`) → başarı embed'i, `view=None` (`setup.py:200-205`). Parametre: `interaction`, `button` (discord.py enjekte eder); dönüş `None`.
- **`LogSetupView.reset_settings`** (`setup.py:207-218`, "🗑️ Fabrika Ayarları"): `log_settings` ve `db_log_settings` satırlarını siler (`setup.py:210-211`); **Discord kanal/kategorisi silinmez**. View kaldırılır (`setup.py:218`).
- **`LogSetupView.back_button`** (`setup.py:220-227`): `SetupMainView`'e döner.
- **`LogDetailedSettingsDropdown(bot)`** (`setup.py:100-136`): 9 seçenek (`setup.py:102-112`), placeholder "⚙️ Hangi log şalterini yönetmek istersiniz?" (`setup.py:113`). `callback` (`setup.py:116-136`): `defer` → `log_settings` satırını çeker; yoksa oluşturur (`setup.py:120-123`) → `LogToggleView(bot, val, dict(row))` kurar (`setup.py:125`) → aktif kanal metniyle embed düzenler (`setup.py:127-136`).
- **`LogToggleView(bot, category_key, current_row)`** (`setup.py:22-51`): `ChannelSelect` (text, row 0, `setup.py:29-35`) + kategorinin her şalteri için bir düğme (row 1, `custom_id=col_name`, durum etiketli, `setup.py:37-47`) + "🔙 Log Paneline Dön" (row 4, `setup.py:49-51`). `timeout=None` (`setup.py:24`) — restart sonrası eski mesaj düğmeleri çalışmaz (Risk R5).
  - `channel_callback` (`setup.py:53-74`): seçili kanal ID'sini `log_settings.<channel_col>`'a yazar (`setup.py:55-58`); `db_log_settings` senkronu try/except + `log.warning` (`setup.py:59-62`); satırı yeniden çekip yeni View kurar, embed'deki "Aktif Kanal" satırını günceller (`setup.py:64-74`).
  - `make_callback(button, col_name, state)` (`setup.py:76-89`): iç içe `callback` üretir; yeni durumu yazar (`setup.py:79-80`), senkronu dener (`setup.py:81-84`), View'i tazeler (`setup.py:86-88`). `state` yakalama anındaki değerdir; eşzamanlı tıklamalarda yarış olabilir (Risk R9).
  - `back_callback` (`setup.py:91-97`): `LogSetupView`'e döner.

#### 6.2 Ticket sistemi (`setup.py:230-353`)

- Seçim öğeleri: `TicketCategorySelect(parent_view)` (`setup.py:230-241`, category kanalları), `TicketLogSelect(parent_view)` (`setup.py:244-255`, text kanalları), `TicketSupportRoleSelect(parent_view)` (`setup.py:258-268`, rol). Üçü de callback'te `parent_view` alanını doldurup `update_save_button` çağırır (`setup.py:240-241`, `setup.py:254-255`, `setup.py:267-268`).
- **`TicketSetupView(bot)`** (`setup.py:271-281`): `category_id`, `log_channel_id`, `support_role_id` ilk değerleri `None` (`setup.py:275-277`); üç öğeyi ekler.
- `update_save_button(interaction)` (`setup.py:283-288`): üçü doluysa Kaydet'i etkinleştirip `success` yapar; her durumda `edit_message(view=self)`.
- `save_setup` (`setup.py:290-301`): `ticket_settings` satırını garanti edip üç kolonu yazar (`setup.py:293-295`).
- `quick_setup` (`setup.py:303-321`): "🎫 Ticket Sistemi" kategorisi + `@everyone` gizli (`setup.py:308-309`), `📁・ticket-log` kanalı (`setup.py:310`), DB'ye **yalnızca** `category_id` ve `log_channel_id` yazılır — `support_role_id` yazılmaz (`setup.py:312-314`) (Risk R10).
- `reset_setup` (`setup.py:323-332`): `ticket_settings` satırını siler; mesaj Discord kanallarının silinmediğini söyler (`setup.py:329`).
- `send_panel` (`setup.py:334-353`, "📩 Destek Paneli Gönder"): `ticket_settings.panel_title/panel_desc` okur, yoksa varsayılanlar (`setup.py:338-340`); `Commands.tickets.TicketOpenView`'i `Tickets` cog'u üzerinden kurup **bulunduğu kanala** gönderir (`setup.py:347-351`); cog yoksa hata mesajı (`setup.py:352-353`). Çağıran: kendi düğmesi. Not: bu yol `support_role_id`'nin doluluğunu kontrol etmez.

#### 6.3 Özel ses odaları (`setup.py:356-440`)

- `VoiceHubSelect(parent_view)` (`setup.py:356-367`, voice kanalı), `VoiceCategorySelect(parent_view)` (`setup.py:370-381`, category) → `hub_id`/`category_id` doldurur.
- `VoiceSetupView(bot)` (`setup.py:384-392`); `update_save_button` iki alan dolunca Kaydet'i açar (`setup.py:394-399`).
- `save_setup` (`setup.py:401-411`): `INSERT OR REPLACE INTO private_voice_hubs` (`setup.py:404-405`).
- `quick_setup` (`setup.py:413-429`): "🎙️ Özel Odalar" kategorisi + "➕ Oda Oluştur" voice kanalı (`setup.py:418-419`) → aynı tabloya yazılır (`setup.py:421-422`). **Kategori izinleri değiştirilmez** (log/ticket hızlı kurulumlarındaki `@everyone` gizlemenin burada karşılığı yoktur, `setup.py:418-422`).
- `reset_setup` (`setup.py:431-440`): `private_voice_hubs` satırını siler; mevcut özel odalar/kanallar silinmez.

#### 6.4 Seviye (leveling) sistemi (`setup.py:443-762`)

- Seçim öğeleri: `LevelNotificationSelect(parent_view)` (`setup.py:443-454`, text; `channel_id`), `LevelIgnoreSelect(parent_view)` (`setup.py:457-468`, text+category, 1–10 seçim; `ignored_channels` listesi).
- `XPUserSelect(bot)` (`setup.py:630-640`): üye seçimi; seçim `discord.Member` değilse ephemeral hata (`setup.py:637-640`), ise `XPManageModal` açar (`setup.py:638`).
- **`XPManageModal(bot, target_user)`** (`setup.py:569-588`): iki `TextInput` — `amount` (max 10, `setup.py:575-580`) ve `operation` (`setup.py:581-586`). `on_submit` (`setup.py:590-628`): `amount_str.isdigit()` ve `>0` kontrolü (`setup.py:594-595`); işlem kümesi `["ekle","cikar","çıkar","sil"]` (`setup.py:597-598`) — `çıkar`/`sil` girdileri de kabul edilir ama `else` dalına düşer. İç `_get_xp_needed(lvl) = 100*lvl² + 100` (`setup.py:604-605`). `levels` satırı garanti edilir (`setup.py:607`), profil çekilir (`setup.py:608-610`); ekleme dalında seviye aşımı döngüsü (`setup.py:612-617`), çıkarma dalında aşağı düşme döngüsü seviye 0'da durur (`setup.py:619-627`). Mesajlar ephemeral'dir (`setup.py:618`, `setup.py:628`). Çağıran: `XPUserSelect.callback` (`setup.py:638`).
- **Rol ödülü**: `RewardRoleSelect(bot)` (`setup.py:501-508`, rol seçimi) → `LevelRewardModal(bot, role)` (`setup.py:473-498`): `level_input` zorunlu; `on_submit` pozitif `int` doğrular (`setup.py:486-492`), `level_rewards`'a `ON CONFLICT(guild_id, level) DO UPDATE` ile yazar (`setup.py:494-497`). Taşıyıcı: `RewardRoleSelectView(bot, parent_view)` (`setup.py:511-519`) — "Geri Dön" `parent_view`'e döner (`setup.py:518-519`).
- **XP çarpanı**: `MultiplierRoleSelect(bot)` (`setup.py:549-556`) → `LevelMultiplierModal(bot, role)` (`setup.py:521-546`): virgül noktaya çevrilip `float` doğrulanır (`setup.py:534-540`), `level_multipliers`'a upsert (`setup.py:542-545`). Taşıyıcı `MultiplierRoleSelectView(bot, parent_view)` (`setup.py:559-567`).
- `LevelSetupView(bot)` (`setup.py:642-651`): üç seçim öğesini ekler. `update_save_button` yalnızca `channel_id` doluysa Kaydet'i açar (`setup.py:653-658`) — ignore listesi opsiyoneldir.
  - `save_setup` (`setup.py:660-677`): `level_settings` upsert (`setup.py:663-666`); `ignored_channels` doluysa önce eski kayıtları silip yeniden ekler (`setup.py:667-670`) — boş liste gönderilirse eski ignore kayıtları **silinmez**.
  - `quick_setup` (`setup.py:679-696`): `🎉・seviye-atlama` kanalı (`setup.py:684`) + `level_settings` upsert (`setup.py:686-689`).
  - `reset_setup` (`setup.py:698-710`): `level_settings`, `level_rewards`, `level_ignores` silinir (`setup.py:701-703`); mesaj üye XP'lerinin silinmediğini söyler (`setup.py:707`). **`level_multipliers` silinmez** — sıfırlama eksiktir (Risk R11).
  - `btn_reward` (`setup.py:714-716`) → `RewardRoleSelectView`; `btn_mult` (`setup.py:718-720`) → `MultiplierRoleSelectView`; `btn_view_settings` (`setup.py:722-745`): ignore/reward/multiplier sorgularını (üçü `setup.py:725-727`) embed'e döküp ephemeral gönderir (`setup.py:744-745`).
- `LevelDetailedSettingsDropdown(bot)` (`setup.py:747-762`): tek seçenek `web` (`setup.py:750`); callback yalnızca "Web Dashboard'a gidin" embed'i gösterip View'i kaldırır (`setup.py:755-762`). (Bu sınıf `LevelSetupView`'e **eklenmez**; `LevelSetupView.__init__` eklemeleri `setup.py:649-651` ile sınırlıdır — ölü kod, Risk R12.)

#### 6.5 Form (başvuru) sihirbazı — adım adım (`setup.py:765-1064`)

Durum taşıyıcısı `FormWizardState(guild_id)` (`setup.py:765-775`): `form_id`, `title`, `form_type` (varsayılan 1), `channel_id`, `action_target`, `auto_approve` (0), `roles` ([]), `questions` ([]).

```
Adım 0  FormSetupView                                  setup.py:1004-1046
          ├─ ✨ Hızlı Kurulum (düğme)                  setup.py:1010-1029
          ├─ 🛠️ Özel Form Oluştur (düğme)              setup.py:1031-1034
          ├─ 🗑️ Fabrika Ayarlarına Dön (düğme)          setup.py:1036-1046
          └─ FormDetailedSettingsDropdown (web)         setup.py:1049-1064
Adım 1  FormInitModal.on_submit                        setup.py:982-1002
          → FormWizardState üretir; form_id boşlukları
            "-" olur ve küçük harfe çevrilir            setup.py:993-995
Adım 2  FormTypeSelectView.select_callback             setup.py:957-980
          tip: 1=Normal Başvuru, 2=Rol Seçimli,
               4=Otomatik Yayın (İtiraf)               setup.py:963-967
Adım 3  FormStep3View                                  setup.py:878-955
          her tipte: log kanalı seçimi                 setup.py:888-894
          tip 4: + yayın kanalı, + oto-onay düğmesi    setup.py:896-909
          tip 2: + rol seçimi (1-25), + oto-rol düğ.   setup.py:911-923
          ➡️ Devam: Soruları Belirle (row 4)           setup.py:925-927
Adım 4  FormQuestionsModal.on_submit                   setup.py:777-838
          → custom_forms + form_questions yazımı,
            tip 2'de roller action_target'a JSON       setup.py:828-829
Son     FormSummonView.summon_callback                 setup.py:840-876
          → web_actions'a "summon_form"/"pending" kaydı setup.py:865-868
```

- **`FormSetupView(bot)`** (`setup.py:1004-1008`): `FormDetailedSettingsDropdown` ekler.
  - `quick_setup` (`setup.py:1010-1029`): "📋 Başvurular" kategorisi + `gizli-başvuru-log` kanalı (`setup.py:1015-1016`); `custom_forms`'a sabit `form_id="yetkili-alim-1"`, başlık "Yetkili Alım Formu", `form_type=1`, `auto_approve=1` yazar (`setup.py:1018-1022`) — **her tıklamada aynı form ezilir** (sorgu `INSERT OR REPLACE`).
  - `custom_form_setup` (`setup.py:1031-1034`): `FormInitModal` açar.
  - `reset_setup` (`setup.py:1036-1046`): yalnızca `custom_forms` silinir (`setup.py:1039`); `form_questions` satırları yetim kalır (Risk R13).
- **`FormInitModal(bot)`** (`setup.py:982-1002`): `form_id` (max 50) + `title_input` (max 100) alanları (`setup.py:986-990`). `on_submit` (`setup.py:992-1002`): `FormWizardState(str(guild.id))` kurar, `form_id.value.replace(" ", "-").lower()` uygular (`setup.py:994`); ephemeral mesajla `FormTypeSelectView` gönderir (`setup.py:1002`). **Boşluk dışı karakterler veya boş ID doğrulanmaz** (Risk R14).
- **`FormTypeSelectView(state, bot)`** (`setup.py:957-970`, `timeout=300`): üç seçenek (`setup.py:963-967`). `select_callback` (`setup.py:972-980`): `state.form_type = int(...)` ve `FormStep3View`'e geçiş.
- **`FormStep3View(state, bot)`** (`setup.py:878-955`, `timeout=300`): `update_components()` (`setup.py:885-927`) tipe göre öğeleri yeniden kurar: her zaman log kanalı ChannelSelect (row 0); tip 4 ise yayın kanalı (row 1) + oto-onay düğmesi (row 3); tip 2 ise RoleSelect 1–25 (row 1) + oto-rol düğmesi (row 3); her hâlükârda "➡️ Devam" düğmesi (row 4). Callback'ler: `log_channel_callback` (`setup.py:929-931`), `pub_channel_callback` (`setup.py:933-935`), `role_callback` (`setup.py:937-939`) — üçü de yalnız `defer()` + durum alanına yazma; `toggle_auto_approve` (`setup.py:941-944`) bileşeni yeniden kurup `edit_message` eder.
- **`next_step`** (`setup.py:946-955`): kontroller sırayla — log kanalı zorunlu (`setup.py:947-948`), tip 4'te yayın kanalı (`setup.py:949-950`), tip 2'de ≥1 rol (`setup.py:951-952`) — geçemezse ephemeral hata; geçerse `FormQuestionsModal` açılır.
- **`FormQuestionsModal(state, bot)`** (`setup.py:777-838`): `q1` zorunlu, `q2..q5` isteğe bağlı, hepsi max 100 (`setup.py:783-792`). `on_submit` (`setup.py:794-838`): boş isteğe bağlı soruları atar (`setup.py:796-800`); `custom_forms` upsert (`setup.py:808-817`); eski `form_questions` silinip yenileri eklenir (`setup.py:820-822`) — **bu iki yazma tek transaction değildir**; tip 2'de roller `roles_json` olarak `action_target`'a yazılır (`setup.py:828-829`, yorumlar da bu tasarım kararını belgeler: `setup.py:824-827`); başarılıysa `FormSummonView` gösterilir (`setup.py:831-836`); `except Exception as e` ham hatayı kullanıcıya (ephemeral) döndürür (`setup.py:837-838`).
- **`FormSummonView(form_id, title, bot)`** (`setup.py:840-876`, `timeout=120`): metin kanalı seçimi (`setup.py:847-853`). `summon_callback` (`setup.py:855-876`): `uuid4` action_id (`setup.py:861`), payload `{"form_id", "target_channel_id"}` JSON (`setup.py:862`), `web_actions`'a `summon_form`/`pending` kaydı (`setup.py:865-868`); hata durumunda `edit_original_response(content=f"❌ Hata oluştu: {e}")` — **ephemeral değildir**, hata herkese görünür (`setup.py:875-876`).
- `FormDetailedSettingsDropdown(bot)` (`setup.py:1049-1064`): tek `web` seçeneği; callback dashboard embed'i gösterip View'i kaldırır. Erişim: ana menüden ulaşılamadığı için (§5.3) sihirbaz pratikte `Commands/forms.py:574`'teki `FormSetupView` ithalatıyla açılır.

#### 6.6 Öneri sistemi (`setup.py:1067-1140`)

- `SuggestionChannelSelect(parent_view)` (`setup.py:1067-1078`): text kanalı → `parent_view.channel_id`.
- `SuggestionSetupView(bot)` (`setup.py:1081-1087`); `update_save_button` kanal seçilince Kaydet'i açar (`setup.py:1089-1094`).
- `save_setup` (`setup.py:1096-1109`): `channel_id` varsa `suggestion_config` upsert (`setup.py:1100-1103`); yoksa hiçbir şey yapmadan sessizce biter (düğme disabled olduğu için pratikte ulaşılmaz).
- `quick_setup` (`setup.py:1111-1128`): `💡・öneriler` kanalı (`setup.py:1116`) + upsert (`setup.py:1118-1121`).
- `reset_setup` (`setup.py:1130-1140`): `suggestion_config` satırını siler; kanal silinmez.

#### 6.7 Otomoderasyon (`setup.py:1143-1317`) — DB yerine JSON dosyası

- `AutoModDetailedSettingsDropdown(bot)` (`setup.py:1143-1195`): seçenekler `profanity`/`link`/`spam` (`setup.py:1146-1148`). `_update_automod_status(guild_id, key, status)` (`setup.py:1153-1163`): `Path("Data/automod.json")` okur/yazar (`setup.py:1156-1163`) — **göreli yol, CWD'ye bağlıdır** (Risk R15). `callback` (`setup.py:1165-1195`): seçimi anahtara çevirir (`profanity→antiprofanity`, `link→antilink`, `spam→antispam`, `setup.py:1177-1179`), mevcut durumu tersine çevirir (`setup.py:1181-1186`), dosyaya yazar, embed ile bildirip View'i kaldırır (`setup.py:1188-1195`). Yani bu "detaylı ayar" bir aç/kapat şalteridir, kalıcı ayar paneli değildir.
- `AutoModLogSelect(parent_view)` (`setup.py:1198-1209`, text kanalı, opsiyonel) ve `AutoModWhitelistRoleSelect(parent_view)` (`setup.py:1211-1221`, rol).
- `AutoModSetupView(bot)` (`setup.py:1224-1233`); `update_save_button` iki alandan biri dolunca açılır (`setup.py:1235-1240`).
  - `save_setup` (`setup.py:1242-1270`): `log_channels[guild_id]` ve `ignored_roles[guild_id]` JSON'a yazılır (`setup.py:1252-1257`).
  - `quick_setup` ("✨ Max Güvenlik", `setup.py:1272-1294`): üç koruma anahtarını `True` yapar (`setup.py:1282-1287`).
  - `reset_setup` (`setup.py:1296-1317`): beş anahtardan bu guild'in kayıtlarını siler (`setup.py:1306-1310`).
- Çağıranlar: ana menü (`setup.py:1470`) ve `Commands/automod.py:229`.

#### 6.8 Forum ve Çekiliş (`setup.py:1320-1395`)

- `ForumSetupView(bot)` (`setup.py:1320-1324`): `ForumDetailedSettingsDropdown` ekler. `quick_setup` (`setup.py:1326-1338`): `💬・sunucu-forumu` forum kanalı oluşturur (`setup.py:1331`); **DB'ye hiçbir şey yazılmaz** — kanal ID'si saklanmaz. Çağıranlar: ana menü (`setup.py:1478`), `Commands/forums.py:26`.
- `ForumDetailedSettingsDropdown(bot)` (`setup.py:1341-1356`): tek `web` seçeneği, dashboard embed'i (`setup.py:1349-1356`).
- `GiveawaySetupView(bot)` (`setup.py:1359-1363`): `GiveawayDetailedSettingsDropdown` ekler. `quick_setup` (`setup.py:1365-1377`): `🎉・çekilişler` metin kanalı (`setup.py:1370`); yine DB yazımı yoktur; mesaj `f.giveaway` komutlarını işaret eder (`setup.py:1374`). Çağıranlar: ana menü (`setup.py:1486`), `Commands/giveaways.py:133`.
- `GiveawayDetailedSettingsDropdown(bot)` (`setup.py:1380-1395`): tek `web` seçeneği, dashboard embed'i.

---

### 7. View / Modal / Select envanteri (43 sınıf, `setup.py`)

| Sınıf | Satır | Tür | Timeout | Kurucu / çağıran |
|---|---|---|---|---|
| `LogToggleView` | `setup.py:22` | View | `None` (`setup.py:24`) | `LogDetailedSettingsDropdown.callback` `setup.py:125`; kendi callback'leri `setup.py:65`, `setup.py:87` |
| `LogDetailedSettingsDropdown` | `setup.py:100` | Select | — (View içinde) | `LogSetupView` `setup.py:144` |
| `LogSetupView` | `setup.py:140` | View | `None` (`setup.py:142`) | `SetupDropdown` `setup.py:1423`; `settings.py:35`; `setup.py:97` |
| `TicketCategorySelect` | `setup.py:230` | ChannelSelect | — | `TicketSetupView` `setup.py:279` |
| `TicketLogSelect` | `setup.py:244` | ChannelSelect | — | `TicketSetupView` `setup.py:280` |
| `TicketSupportRoleSelect` | `setup.py:258` | RoleSelect | — | `TicketSetupView` `setup.py:281` |
| `TicketSetupView` | `setup.py:271` | View | `None` (`setup.py:273`) | `setup.py:1431`; `Commands/tickets.py:552` |
| `VoiceHubSelect` | `setup.py:356` | ChannelSelect | — | `VoiceSetupView` `setup.py:391` |
| `VoiceCategorySelect` | `setup.py:370` | ChannelSelect | — | `VoiceSetupView` `setup.py:392` |
| `VoiceSetupView` | `setup.py:384` | View | `None` (`setup.py:386`) | `setup.py:1439`; `Commands/private_voice.py:452` |
| `LevelNotificationSelect` | `setup.py:443` | ChannelSelect | — | `LevelSetupView` `setup.py:649` |
| `LevelIgnoreSelect` | `setup.py:457` | ChannelSelect (1–10) | — | `LevelSetupView` `setup.py:650` |
| `LevelRewardModal` | `setup.py:473` | Modal | — | `RewardRoleSelect.callback` `setup.py:508` |
| `RewardRoleSelect` | `setup.py:501` | RoleSelect | — | `RewardRoleSelectView` `setup.py:514` |
| `RewardRoleSelectView` | `setup.py:511` | View | `None` (`setup.py:513`) | `LevelSetupView.btn_reward` `setup.py:716` |
| `LevelMultiplierModal` | `setup.py:521` | Modal | — | `MultiplierRoleSelect.callback` `setup.py:556` |
| `MultiplierRoleSelect` | `setup.py:549` | RoleSelect | — | `MultiplierRoleSelectView` `setup.py:562` |
| `MultiplierRoleSelectView` | `setup.py:559` | View | `None` (`setup.py:561`) | `LevelSetupView.btn_mult` `setup.py:720` |
| `XPManageModal` | `setup.py:569` | Modal | — | `XPUserSelect.callback` `setup.py:638` |
| `XPUserSelect` | `setup.py:630` | UserSelect | — | `LevelSetupView` `setup.py:651` |
| `LevelSetupView` | `setup.py:642` | View | `None` (`setup.py:644`) | `setup.py:1447`; `Commands/leveling.py:767` |
| `LevelDetailedSettingsDropdown` | `setup.py:747` | Select | — | **Hiçbir View'e eklenmez** (`setup.py:649-651`) ⚠ |
| `FormWizardState` | `setup.py:765` | durum sınıfı (UI değil) | — | `FormInitModal.on_submit` `setup.py:993` |
| `FormQuestionsModal` | `setup.py:777` | Modal | — | `FormStep3View.next_step` `setup.py:954` |
| `FormSummonView` | `setup.py:840` | View | 120 sn (`setup.py:842`) | `FormQuestionsModal.on_submit` `setup.py:836` |
| `FormStep3View` | `setup.py:878` | View | 300 sn (`setup.py:880`) | `FormTypeSelectView.select_callback` `setup.py:980` |
| `FormTypeSelectView` | `setup.py:957` | View | 300 sn (`setup.py:959`) | `FormInitModal.on_submit` `setup.py:1002` |
| `FormInitModal` | `setup.py:982` | Modal | — | `FormSetupView.custom_form_setup` `setup.py:1033-1034` |
| `FormSetupView` | `setup.py:1004` | View | `None` (`setup.py:1006`) | `Commands/forms.py:574` (ana menüden ulaşılamaz, §5.3) |
| `FormDetailedSettingsDropdown` | `setup.py:1049` | Select | — | `FormSetupView` `setup.py:1008` |
| `SuggestionChannelSelect` | `setup.py:1067` | ChannelSelect | — | `SuggestionSetupView` `setup.py:1087` |
| `SuggestionSetupView` | `setup.py:1081` | View | `None` (`setup.py:1083`) | `setup.py:1463`; `Commands/suggestions.py:41` |
| `AutoModDetailedSettingsDropdown` | `setup.py:1143` | Select | — | `AutoModSetupView` `setup.py:1233`; ayrıca metodu `setup.py:1153` |
| `AutoModLogSelect` | `setup.py:1198` | ChannelSelect | — | `AutoModSetupView` `setup.py:1231` |
| `AutoModWhitelistRoleSelect` | `setup.py:1211` | RoleSelect | — | `AutoModSetupView` `setup.py:1232` |
| `AutoModSetupView` | `setup.py:1224` | View | `None` (`setup.py:1226`) | `setup.py:1471`; `Commands/automod.py:229` |
| `ForumSetupView` | `setup.py:1320` | View | `None` (`setup.py:1322`) | `setup.py:1479`; `Commands/forums.py:26` |
| `ForumDetailedSettingsDropdown` | `setup.py:1341` | Select | — | `ForumSetupView` `setup.py:1324` |
| `GiveawaySetupView` | `setup.py:1359` | View | `None` (`setup.py:1361`) | `setup.py:1487`; `Commands/giveaways.py:133` |
| `GiveawayDetailedSettingsDropdown` | `setup.py:1380` | Select | — | `GiveawaySetupView` `setup.py:1363` |
| `SetupDropdown` | `setup.py:1398` | Select | — | `SetupMainView` `setup.py:1496` |
| `SetupMainView` | `setup.py:1492` | View | `None` (`setup.py:1494`) | `setup_cmd` `setup.py:1518`; geri dönüş `setup.py:227` |
| `SetupSystem` | `setup.py:1499` | Cog | — | `setup(bot)` `setup.py:1523` |

Notlar:
- Zaman aşımlı tek View'ler form sihirbazındakilerdir (`FormSummonView` 120 sn, `FormStep3View`/`FormTypeSelectView` 300 sn; `setup.py:842`, `setup.py:880`, `setup.py:959`). Geri kalan tüm View'ler `timeout=None`'dır — mesajlar sonsuza dek "çalışıyor" görünür ama bot restart'ında `bot.add_view` kaydı olmadığı için eski düğmeler işlevsiz kalır (Risk R5).
- `parent_view` desenli seçim öğeleri (`Ticket*Select`, `Voice*Select`, `Level*Select`, `SuggestionChannelSelect`, `AutoMod*Select`) kendileri `callback`'te durumu ebeveyne yazar ve `update_save_button` çağırır; örn. `setup.py:239-241`, `setup.py:365-367`, `setup.py:452-454`, `setup.py:1076-1078`, `setup.py:1207-1209`.
- `update_save_button` uygulamaları düğmeyi etikete göre bulur ve bulamazsa `IndexError` fırlatır: `[c for c in self.children if ...label == "💾 Kaydet"][0]` — `setup.py:284`, `setup.py:395`, `setup.py:654`, `setup.py:1090`, `setup.py:1236`.

---

### 8. Hata yolları

| # | Yol | Davranış | Referans |
|---|---|---|---|
| E1 | `f.log set` bilinmeyen tür | Erken dönüş, geçerli tür listesi mesajı | `settings.py:47-49` |
| E2 | `state ∉ {on, off}` (her iki `_toggle_*`) | Erken dönüş, hata mesajı; DB'ye dokunulmaz | `settings.py:59-60`; `db_settings.py:123-124` |
| E3 | `f.dblog` türsüz çağrı | Tür listesi + kullanım mesajı | `db_settings.py:281-291` |
| E4 | `f.dblog` boş sonuç | "log bulunamadı" mesajı | `db_settings.py:302-303` |
| E5 | İkincil tablo senkron hatası | Sessizce yutulur (`settings.py`) / yutulur (`db_settings.py`); `setup.py` tarafında `log.warning` | `settings.py:71-73`; `db_settings.py:134-135`; `setup.py:61-62`, `setup.py:83-84`, `setup.py:197-198` |
| E6 | Modal sayısal doğrulama (seviye/çarpan/XP) | Ephemeral düzeltme mesajı, DB yazılmaz | `setup.py:491-492`, `setup.py:539-540`, `setup.py:594-598` |
| E7 | XP üyesi sunucu üyesi değil | Ephemeral hata | `setup.py:639-640` |
| E8 | Form Adım 3 eksik seçimleri | Ephemeral hata, sihirbazda kalınır | `setup.py:947-952` |
| E9 | Form kaydı DB hatası | Ham hata metni ephemeral gösterilir | `setup.py:837-838` |
| E10 | Summon kaydı DB hatası | Ham hata metni **herkese açık** gösterilir | `setup.py:875-876` |
| E11 | Tickets cog yokken panel gönderme | "Tickets modülü yüklenmemiş!" | `setup.py:352-353` |
| E12 | Ana menüde bilinmeyen sistem değeri | "henüz yüklenmedi" ephemeral mesajı (app kusuru bunu tetikler) | `setup.py:1488-1489` |
| E13 | Birincil tablo yazım hatası (`_toggle_*` adım 3, kanal callback'i, `save_setup`'lar) | **Yakalanmaz**; discord.py komut/interaction hata yoluna düşer, kullanıcıya genel hata gider | `settings.py:64-65` (try dışı); `setup.py:58`, `setup.py:293-295` |
| E14 | Hızlı kurulumda kanal oluşturma hatası (yetki/rate-limit) | Yarım kalmış kategori/kanallar + `log_settings`'e hiç yazılmamış olabilir; geri alma yoktur (kanal oluşturma DB yazımından önce gelir) | `setup.py:152-179`, `setup.py:308-314`, `setup.py:1015-1022` |

---

### 9. Fonksiyon sayımı

AST ile sayım (`ast.walk`, iç içe fonksiyonlar dahil): `setup.py` 118 fonksiyon + 43 sınıf; `settings.py` 38 fonksiyon + 1 sınıf; `db_settings.py` 38 fonksiyon (iç `sw` dahil, `db_settings.py:27`) + 1 sınıf; `__init__.py` 0. Toplam **194 fonksiyon, 45 sınıf**. İç içe fonksiyonlar: `LogToggleView.make_callback` içindeki `callback` (`setup.py:77`), `XPManageModal.on_submit` içindeki `_get_xp_needed` (`setup.py:604`), `DBSettings.db` içindeki `sw` (`db_settings.py:27`).

---

### 10. Tekrar eden desenler (bakım notu)

- Şalter kısayolları üç kez kopyalanmıştır: `settings.py` (`f.log`), `db_settings.py` (`f.db`) ve `setup.py` View callback'leri (`setup.py:80-88`, `setup.py:181-198`). Kolon adları üç dosyada da elle yazılır; yeni şalter eklemek üç yeri birden değiştirmeyi gerektirir (bkz. `LOG_CATEGORIES`, `setup.py:10-20`).
- Her `*SetupView` aynı üç düğme kalıbını tekrarlar: Kaydet (başlangıçta disabled), Hızlı Kurulum, 🗑️ sıfırla. `update_save_button` mantığı beş sınıfta kopyadır (`setup.py:283`, `setup.py:394`, `setup.py:653`, `setup.py:1089`, `setup.py:1235`).

---

### 11. Riskler

- **R1 — `f.log` / `f.db` / `f.dblog` yetkisizdir.** Bu komutlarda `@kumiho_check` veya izin dekoratörü yoktur (`settings.py:2-6`, `db_settings.py:2-4`); herhangi bir üye log şalterlerini açıp kapatabilir, log kanallarını değiştirebilir (`settings.py:53`) ve DB arşivini okuyabilir (`db_settings.py:294-298`). Tek yetkili yol `f.setup`'tır (`setup.py:1510`).
- **R2 — View düğmelerinde etkileşim yetkisi yoktur.** Panel mesajını görebilen herkes Hızlı Kurulum, Kaydet ve özellikle **Fabrika Ayarları/sıfırla** düğmelerini kullanabilir (`setup.py:208`, `setup.py:324`, `setup.py:432`, `setup.py:699`, `setup.py:1037`, `setup.py:1131`, `setup.py:1297`); hiçbir callback `interaction.user` kontrolü yapmaz. Bu, R1'den bağımsız ikinci bir yetki açığıdır.
- **R3 — Ana menüden form sihirbazına gidilemez.** Seçenek değeri `"app"` (`setup.py:1405`), dal koşulu `"form"` (`setup.py:1448`); sonuç E12 yolu (`setup.py:1488-1489`). Form kurulumu fiilen yalnızca `Commands/forms.py:574` girişinden erişilebilir hâldedir.
- **R4 — Senkron başarısızken "senkronize" mesajı.** İkincil tablo güncellemesi yutulurken onay mesajı tam senkron iddia eder (`settings.py:71-76`, `db_settings.py:134-138`); `log_settings` ile `db_log_settings` sessizce ayrışabilir.
- **R5 — `timeout=None` View'ler restart'ta ölür.** Neredeyse tüm View'ler süresiz tanımlıdır (örn. `setup.py:24`, `setup.py:142`, `setup.py:273`); bot yeniden başlayınca eski mesajlardaki düğmeler/seçimler yanıt vermez — kalıcılık kaydı (`bot.add_view`) hiçbir yerde yoktur. Form View'leri güvenli taraftadır (süreli, `setup.py:842`, `setup.py:880`, `setup.py:959`).
- **R6 — F-string kolon adları.** SQL kolonları `f"...SET {col}=?..."` biçiminde gömülür (`settings.py:53`, `setup.py:58`, `db_settings.py:128`). Kolonlar kod içi sabitlerden geldiği için enjekte edilemez; ancak gelecekte kullanıcı girdisi kolona dönüşürse açık doğar. Değerler her zaman parametre bağlıdır.
- **R7 — Ölü gösterge `ses_camera_on`.** Panelde gösterilir (`db_settings.py:54`) ama hiçbir komut/View bu kolonu yazmaz; kullanıcı kapatamayacağı bir "Kapalı" görür.
- **R8 — `dblog` sağlamlık sorunları.** `details=None` ise `len()` çökmesi (`db_settings.py:314-315`); `limit` sınırsız ve negatif değer de geçirilebilir (`db_settings.py:279`, `db_settings.py:294`); 25'ten fazla kayıt embed alan sınırını aşıp API hatasına yol açar (`db_settings.py:309-317`).
- **R9 — Şalter yarışı.** `make_callback`, yakalama anındaki `state`'i kullanır (`setup.py:46`, `setup.py:79`); iki eşzamanlı tıklama aynı eski değeri çevirip son yazanın kazanmasına (toggle'ın etkisizleşmesine) yol açabilir. Benzer biçimde `FormStep3View.toggle_auto_approve` durumu örnek üzerinde çevirir (`setup.py:942`).
- **R10 — Ticket hızlı kurulum yazım eksikliği.** `support_role_id` yazılmadığı için panel/izin akışları rol bekleyen tarafında eksik çalışabilir (`setup.py:312-314`; tam kurulum yolu yazar: `setup.py:294-295`).
- **R11 — Seviye sıfırlama eksik.** `level_multipliers` silinmez (`setup.py:701-703`); ayrıca ignore listesi boş kaydedilirse eski kayıtlar kalır (`setup.py:667-670` koşulu).
- **R12 — Ölü kod.** `LevelDetailedSettingsDropdown` tanımlı ama hiçbir View'e eklenmez (`setup.py:747`, karşılaştır: `setup.py:649-651`); `settings.py:6` `EmbedBuilder` importu ve `settings.py:8`/`db_settings.py:7`/`setup.py:8` logger değişkenleri (setup'ta gerçekten `log.warning` için kullanılır, `setup.py:62`) — settings/db_settings tarafında logger hiç kullanılmaz.
- **R13 — Yetim form soruları.** Form sıfırlama `form_questions`'i temizlemez (`setup.py:1039`); `FormQuestionsModal` yazımı da iki ayrı `execute` ile atomik değildir (`setup.py:820-822`).
- **R14 — Form ID doğrulamasız.** Yalnızca boşluk→`-` ve küçük harfe çevirme vardır (`setup.py:994`); boş/geçersiz ID, çakışan upsert ile sessizce üzerine yazılır (`setup.py:812`).
- **R15 — AutoMod JSON yolu CWD'ye bağımlı.** `Path("Data/automod.json")` dört yerde görelidir (`setup.py:1156`, `setup.py:1172`, `setup.py:1249`, `setup.py:1279`, `setup.py:1303`); bot farklı dizinden başlatılırsa farklı dosyaya yazılır/oluşur. Dosya okuma/yazma hataları callback'lerde yakalanmaz.
- **R16 — Hızlı kurulum tekrarı.** Hiçbir hızlı kurulum mevcut kategori/kanal varlığı denetimi yapmaz; tekrar tıklamak ikinci kategori ve dokuz kanal daha oluşturur (`setup.py:152`, `setup.py:170-173`) ve DB ID'lerini yenileriyle değiştirir — eski kanallar sahipsiz kalır.
- **R17 — Gizlilik tutarsızlığı.** Log/Ticket hızlı kurulumu `@everyone`'a kategoriyi gizler (`setup.py:154`, `setup.py:309`) ama Voice (`setup.py:418-419`), Form (`setup.py:1015-1016`) ve Level (`setup.py:684`) hızlı kurulumları gizlemez; "gizli-başvuru-log" adı (`setup.py:1016`) izin tarafından desteklenmez.
- **R18 — Hata mesajı sızıntısı.** Form kaydı ve summon hataları ham istisna metnini gösterir (`setup.py:838`, `setup.py:876`); summon mesajı ephemeral bile değildir.

---

### Destek Biletleri — `Commands/tickets.py`

> Kapsam: Bu parça yalnızca `Commands/tickets.py` dosyasını belgeler. Satır referansları `Commands/tickets.py:<satır>` biçimindedir. Dosya dışındaki `bot.db` şeması/`fetchone`/`fetchall`/`execute`/`log_db_event` uygulaması, `core.checks.kumiho_check` tanımı, bot prefix'i ve `Commands.administration.setup.TicketSetupView` bu dosyada tanımlı değildir; bu parçada o davranışlar hakkında çıkarım yapılmaz (`Commands/tickets.py:8`, `Commands/tickets.py:149-160`, `Commands/tickets.py:552`, `Commands/tickets.py:681-682`).

#### Mimari rol

- Bu modül, dosya başlığına göre sunucu bazlı, veritabanı entegreli ve modal tabanlı modern destek bileti (ticket) sistemidir (`Commands/tickets.py:2-6`).
- Dosyada 5 sınıf vardır: `TicketReasonModal`, `TicketCloseView`, `TicketConfirmCloseView`, `TicketOpenView` ve cog olan `Tickets(commands.Cog)` (`Commands/tickets.py:83`, `Commands/tickets.py:183`, `Commands/tickets.py:299`, `Commands/tickets.py:406`, `Commands/tickets.py:481`).
- Dosyada 21 fonksiyon/metot tanımı vardır (5 `__init__` dahil); aşağıda hepsi kapsanmıştır (`Commands/tickets.py:21`, `Commands/tickets.py:92`, `Commands/tickets.py:102`, `Commands/tickets.py:184`, `Commands/tickets.py:194`, `Commands/tickets.py:288`, `Commands/tickets.py:300`, `Commands/tickets.py:309`, `Commands/tickets.py:400`, `Commands/tickets.py:407`, `Commands/tickets.py:417`, `Commands/tickets.py:488`, `Commands/tickets.py:494`, `Commands/tickets.py:497`, `Commands/tickets.py:501`, `Commands/tickets.py:545`, `Commands/tickets.py:550`, `Commands/tickets.py:562`, `Commands/tickets.py:580`, `Commands/tickets.py:632`, `Commands/tickets.py:681`).
- Modülün yükleme noktası `setup(bot)` fonksiyonudur ve `Tickets(bot)` cog'unu ekler (`Commands/tickets.py:681-682`).
- `Tickets` cog'unun kategori adı ve emojisi sınıf niteliklerinde `Destek ve İletişim` / `🎫` olarak verilir ve `__init__` içinde tekrar atanır (`Commands/tickets.py:481-491`).
- `Tickets.__init__` yalnızca kategori/emoji ve `self.bot` atar; `cleanup_task` başlatma `cog_load` içinde, iptali `cog_unload` içindedir (`Commands/tickets.py:488-498`).
- Tüm DB erişimi bu dosyada `self.bot.db` / `self.cog.bot.db` üzerinden yapılır; örn. `fetchone`, `fetchall`, `execute` ve koşullu `log_db_event` çağrıları (`Commands/tickets.py:108`, `Commands/tickets.py:116`, `Commands/tickets.py:144-147`, `Commands/tickets.py:149-160`, `Commands/tickets.py:505`, `Commands/tickets.py:521`).
- Dosyada `@commands.Cog.listener` ile işaretli bir listener yoktur; olay temelli girişler `discord.ui` button callback'leri, modal `on_submit`, komutlar ve `tasks.loop` temizlik görevidir (`Commands/tickets.py:102`, `Commands/tickets.py:189-196`, `Commands/tickets.py:282-290`, `Commands/tickets.py:304-311`, `Commands/tickets.py:395-402`, `Commands/tickets.py:411-419`, `Commands/tickets.py:500-501`).
- Üç ana View (`TicketCloseView`, `TicketConfirmCloseView`, `TicketOpenView`) `timeout=None` ile kalıcı olacak şekilde kurulur (`Commands/tickets.py:184-185`, `Commands/tickets.py:300-301`, `Commands/tickets.py:407-408`).
- Bu dosyada kalıcı View'ların `bot.add_view(...)` ile yeniden kaydına dair çağrı yoktur; tek kayıt `bot.add_cog(Tickets(bot))` satırındadır (`Commands/tickets.py:681-682`).

#### DB tabloları ve başvurulan sütunlar

Şema bu dosyada tanımlanmaz; aşağıdaki sütunlar yalnızca bu dosyadaki SQL cümlelerinden ve satır erişimlerinden okunur:

| Tablo | Sütunlar (dosyadan okunan) | Referans |
|---|---|---|
| `ticket_settings` | `guild_id`, `ticket_counter`, `category_id`, `support_role_id`, `support_user_ids`, `admin_role_id`, `log_channel_id`, `panel_title`, `panel_desc` | `Commands/tickets.py:116`, `Commands/tickets.py:210`, `Commands/tickets.py:349`, `Commands/tickets.py:423`, `Commands/tickets.py:427`, `Commands/tickets.py:431`, `Commands/tickets.py:447`, `Commands/tickets.py:460`, `Commands/tickets.py:475`, `Commands/tickets.py:565-568`, `Commands/tickets.py:595`, `Commands/tickets.py:647` |
| `active_tickets` | `ticket_id`, `guild_id`, `channel_id`, `owner_id`, `reason`, `status`, `claimed_by` | `Commands/tickets.py:108`, `Commands/tickets.py:144-147`, `Commands/tickets.py:203`, `Commands/tickets.py:207`, `Commands/tickets.py:260`, `Commands/tickets.py:318`, `Commands/tickets.py:325-326`, `Commands/tickets.py:373`, `Commands/tickets.py:505`, `Commands/tickets.py:521`, `Commands/tickets.py:589-590`, `Commands/tickets.py:641-642` |

- `ticket_settings.support_role_id`, `support_user_ids` ve `admin_role_id` değerleri bu dosyada hem JSON listesi hem de tek değer olabilecek şekilde ayrıştırılır; listede olmayan değer `guild.get_role(int(...))` ile tek rol olarak çözülür (`Commands/tickets.py:216-242`, `Commands/tickets.py:430-473`, `Commands/tickets.py:598-620`, `Commands/tickets.py:650-672`).
- `active_tickets.status` değeri açılışta `'open'` yazılır, kapanış onayında `'closed'` güncellenir ve temizlik görevi bu iki değeri ayrıca sorgular (`Commands/tickets.py:144-147`, `Commands/tickets.py:372-373`, `Commands/tickets.py:505`, `Commands/tickets.py:521`).
- `active_tickets.claimed_by` sahiplenmede tıklayan yetkilinin ID'si ile yazılır ve ikinci sahiplenme denemesinde dolu olup olmadığı kontrol edilir (`Commands/tickets.py:207-208`, `Commands/tickets.py:260`).

#### Her sınıf/fonksiyon: ne yapar, kim çağırır, parametreler/dönüş

"Kim çağırır" sütununda yalnızca bu dosyada görünen çağıranlar listelenir; discord.py yaşam döngüsüne ait çağıranlar bu dosyada açıkça görünmez.

| Fonksiyon | Ne yapar / parametreler / dönüş | Kim çağırır | Ref |
|---|---|---|---|
| `generate_html_transcript(channel, bot) -> str` (async) | Kanalın son 1000 mesajını `history(limit=1000, oldest_first=True)` ile okuyup tek HTML metni üretir; görsel ekler base64 `data:` URI'sine gömülür, diğer ekler bağlantı olarak yazılır; `bot` parametresi gövde içinde kullanılmaz; hata durumunda kısmi HTML döndürür | `TicketConfirmCloseView.confirm_close` | `Commands/tickets.py:21`, `Commands/tickets.py:46-80`, `Commands/tickets.py:320` |
| `TicketReasonModal.__init__(cog, guild, category, support_roles, support_users, admin_roles, ticket_counter)` | Modal alanlarını ve bileti açmak için gereken cog, guild, kategori, destek rolleri/kullanıcıları, admin rolleri ve sayaç değerini öznitelik olarak saklar | `TicketOpenView.open_ticket` | `Commands/tickets.py:92-100`, `Commands/tickets.py:477-478` |
| `TicketReasonModal.on_submit(interaction: discord.Interaction)` (async) | Önce `defer(ephemeral=True)` yapar; kullanıcının açık bilet sayısı 3'e ulaştıysa reddeder; sayaç+1 ile `ticket_id` üretip sayaç satırını günceller; kanal izinlerini kurup metin kanalı oluşturur; `active_tickets`'e `INSERT` yapar; varsa `log_db_event("ticket_create", ...)` yazar; kullanıcıya onay ve kanala `TicketCloseView` gömülü embed gönderir; kanal oluşturma hatasında hata mesajıyla döner | Discord modal gönderimi (kullanıcı formu gönderdiğinde) | `Commands/tickets.py:102-180` |
| `TicketCloseView.__init__(cog: "Tickets", ticket_id: str = None) -> None` | `timeout=None` ile View kurar; `cog` ve isteğe bağlı `ticket_id` saklar | `TicketReasonModal.on_submit` (`TicketCloseView(self.cog, ticket_id)`) | `Commands/tickets.py:184-187`, `Commands/tickets.py:179-180` |
| `TicketCloseView.claim_ticket(interaction, button) -> None` (async, button callback) | `defer()` yapar; bileti `channel_id` ile bulur, yoksa/dolu `claimed_by` varsa reddeder; destek kullanıcısı/rolü veya `administrator` ise destek rollerinin/kullanıcılarının kanal izinlerini `None` yapar, tıklayana izin verir; `claimed_by` günceller; `log_db_event("ticket_claim", setting_key="ticket_create_on", ...)` yazar; butonu `Sahiplenildi` yapıp devre dışı bırakır ve kanala duyuru gönderir | "🙋‍♂️ Sahiplen" butonu (`custom_id="claim_ticket_btn"`) | `Commands/tickets.py:189-280` |
| `TicketCloseView.close_ticket(interaction, button) -> None` (async, button callback) | Yetki kontrolü yapmadan yalnızca `TicketConfirmCloseView(self.cog)` ile "kapatmak istediğinize emin misiniz?" mesajını `ephemeral=False` gönderir | "Ticketi Kapat" butonu (`custom_id="close_ticket_btn"`) | `Commands/tickets.py:282-296` |
| `TicketConfirmCloseView.__init__(cog: "Tickets") -> None` | `timeout=None` ile View kurar; yalnızca `cog` saklar, `ticket_id` almaz | `TicketCloseView.close_ticket` | `Commands/tickets.py:300-302`, `Commands/tickets.py:291-296` |
| `TicketConfirmCloseView.confirm_close(interaction, button) -> None` (async, button callback) | `defer()` yapar; transcript üretir; sahibi DB kaydı veya kanal `topic`'indeki sayısal ID'den bulur; sahibe DM ile transcript göndermeyi dener; `log_channel_id` varsa log kanalına transcript gönderir; DB'de `status='closed'` yapar; `log_db_event("ticket_close", setting_key="ticket_close_on", ...)` yazar; 5 saniye bekleyip kanalı silmeyi dener | "Evet, Kapat" butonu (`custom_id="confirm_close_btn"`) | `Commands/tickets.py:304-393` |
| `TicketConfirmCloseView.cancel_close(interaction, button) -> None` (async, button callback) | Yalnızca etkileşim mesajını siler | "İptal" butonu (`custom_id="cancel_close_btn"`) | `Commands/tickets.py:395-403` |
| `TicketOpenView.__init__(cog: "Tickets") -> None` | `timeout=None` ile View kurar; yalnızca `cog` saklar | `Tickets.ticket_setup` | `Commands/tickets.py:407-409`, `Commands/tickets.py:575-576` |
| `TicketOpenView.open_ticket(interaction, button) -> None` (async, button callback) | `ticket_settings` satırı yoksa ephemeral hata gönderir; kategori, destek rolleri/kullanıcıları ve admin rollerini DB'den çözümleyip `TicketReasonModal` kurar ve `send_modal` ile gösterir | "Ticket Aç" butonu (`custom_id="open_ticket_btn"`) | `Commands/tickets.py:411-478` |
| `Tickets.__init__(bot: commands.Bot) -> None` | Kategori/emoji özniteliklerini ve `self.bot`u atar | Modül `setup(bot)` | `Commands/tickets.py:488-491`, `Commands/tickets.py:681-682` |
| `Tickets.cog_load() -> None` (async) | `cleanup_task.start()` çağırır | discord.py cog yaşam döngüsü | `Commands/tickets.py:494-495` |
| `Tickets.cog_unload() -> None` | `cleanup_task.cancel()` çağırır | discord.py cog yaşam döngüsü | `Commands/tickets.py:497-498` |
| `Tickets.cleanup_task()` (async, `@tasks.loop(minutes=30)`) | Önce `status='closed'` kayıtların kanallarını silmeye çalışıp DB satırlarını siler; sonra `status='open'` kayıtlar için kanal yoksa `fetch_channel` ile doğrulayıp gerçekten yoksa DB satırını siler; genel hatayı `log.error` ile yutar | `cog_load` tarafından başlatılan zamanlayıcı döngüsü | `Commands/tickets.py:500-542` |
| `Tickets.before_cleanup()` (async) | `await self.bot.wait_until_ready()` bekler | `cleanup_task.before_loop` kancası | `Commands/tickets.py:544-546` |
| `Tickets.ticket_group(ctx: commands.Context) -> None` (async, komut grubu) | `ticket` grubunun `invoke_without_command=True` gövdesidir; `Commands.administration.setup.TicketSetupView`'i gecikmeli import edip embed + view ile kurulum mesajı gönderir; DB okumaz | `{prefix}ticket` (alt komutsuz) | `Commands/tickets.py:548-558` |
| `Tickets.ticket_setup(ctx: commands.Context) -> None` (async, komut) | `panel_title`/`panel_desc` için `ticket_settings` satırını okur, yoksa varsayılan başlık/açıklama kullanır; embed + `TicketOpenView(self)` gönderir | `{prefix}ticket setup` | `Commands/tickets.py:560-576` |
| `Tickets.ticket_add(ctx, member: discord.Member = None) -> None` (async, komut) | Üye verilmemişse kullanım mesajı, kanal adı `ticket-` ile başlamıyorsa hata gönderir; sahibi DB/`topic`'ten, yetkiyi sahip/admin (`administrator` veya `manage_channels`)/destek üzerinden denetler; `member`e kanal izinleri verip onay gönderir | `{prefix}ticket add <@user>` | `Commands/tickets.py:578-628` |
| `Tickets.ticket_remove(ctx, member: discord.Member = None) -> None` (async, komut) | `ticket_add` ile aynı ön kontroller ve yetki denetimini yapar; hedef üyenin kanal izinlerini `overwrite=None` ile kaldırıp onay gönderir | `{prefix}ticket remove <@user>` | `Commands/tickets.py:630-678` |
| `setup(bot: commands.Bot) -> None` (async) | `await bot.add_cog(Tickets(bot))` yapar | discord.py extension yükleyici | `Commands/tickets.py:681-682` |

##### Modal alanı

- `TicketReasonModal.reason`, etiketi `Lütfen iletişime geçme sebebinizi belirtin`, stili paragraf olan, zorunlu ve `max_length=1000` bir `TextInput`'tur (`Commands/tickets.py:83-90`).
- Modalın başlığı sınıf dekorasyonunda `Destek Talebi Aç` olarak verilir (`Commands/tickets.py:83`).

#### Her komut: adı / kullanımı / akışı / parametreler / permissions / DB

| Komut | Kullanım | Akış | Parametreler | Permissions | DB |
|---|---|---|---|---|---|
| `ticket` (grup, alt komutsuz) | `{prefix}ticket` (`Commands/tickets.py:548-551`) | `TicketSetupView` import edilir, kurulum embed'i + view o kanala gönderilir (`Commands/tickets.py:552-558`) | Yalnızca `ctx` (`Commands/tickets.py:550`) | `@kumiho_check("owner")` (`Commands/tickets.py:549`) | DB okuma/yazma yok (`Commands/tickets.py:550-558`) |
| `ticket setup` | Docstring gövdesinde `{prefix}setup` yazar; gerçek kayıt grup adı `ticket` + komut adı `setup` biçimindedir (`Commands/tickets.py:548`, `Commands/tickets.py:560-563`) | `panel_title`/`panel_desc` DB'den okunur, yoksa varsayılanlar seçilir; embed + `TicketOpenView` gönderilir (`Commands/tickets.py:564-576`) | Yalnızca `ctx` (`Commands/tickets.py:562`) | `@kumiho_check("owner")` (`Commands/tickets.py:561`) | `ticket_settings` SELECT: `panel_title, panel_desc` (`Commands/tickets.py:565`) |
| `ticket add` | `{prefix}ticket add <@user>` (`Commands/tickets.py:583-585`) | Üye yoksa kullanım, kanal adı `ticket-` ile başlamıyorsa reddedilir; sahip DB/`topic`'ten bulunur; sahip/admin/destek denetlenir; hedefe izin verilip onay gönderilir (`Commands/tickets.py:584-628`) | `ctx`, `member: discord.Member = None` (`Commands/tickets.py:580-582`) | Dekoratör `@kumiho_check("owner")` (`Commands/tickets.py:579`); ek olarak fonksiyon içi sahip veya `administrator`/`manage_channels` veya destek kullanıcısı/rolü (`Commands/tickets.py:592-593`, `Commands/tickets.py:595-623`) | `active_tickets.owner_id` SELECT (`Commands/tickets.py:589`); `ticket_settings.support_role_id, support_user_ids` SELECT (`Commands/tickets.py:595`) |
| `ticket remove` | `{prefix}ticket remove <@user>` (`Commands/tickets.py:635-637`) | `ticket add` ile aynı ön kontroller ve yetki denetimi; hedef üyenin kanal izni `None` yapılır (`Commands/tickets.py:636-678`) | `ctx`, `member: discord.Member = None` (`Commands/tickets.py:632-634`) | Dekoratör `@kumiho_check("owner")` (`Commands/tickets.py:631`); ek olarak fonksiyon içi sahip veya `administrator`/`manage_channels` veya destek kullanıcısı/rolü (`Commands/tickets.py:644-645`, `Commands/tickets.py:647-675`) | `active_tickets.owner_id` SELECT (`Commands/tickets.py:641`); `ticket_settings.support_role_id, support_user_ids` SELECT (`Commands/tickets.py:647`) |

- `kumiho_check` bu dosyada `core.checks`ten import edilir ve tanımı bu dosyada yoktur; bu dosyadan yalnızca her komutta `"owner"` argümanıyla uygulandığı görülür (`Commands/tickets.py:8`, `Commands/tickets.py:549`, `Commands/tickets.py:561`, `Commands/tickets.py:579`, `Commands/tickets.py:631`).
- `ticket` grubu `invoke_without_command=True` tanımlıdır; alt komutsuz çağrı gövdeyi çalıştırır (`Commands/tickets.py:548-550`).

#### Ticket açma akışı

1. Panel mesajındaki "Ticket Aç" butonu `TicketOpenView.open_ticket` callback'ini çağırır (`Commands/tickets.py:411-419`).
2. Callback `ticket_settings` satırını `guild_id` ile çeker; satır yoksa ephemeral hata ile döner (`Commands/tickets.py:423-425`).
3. Kategori ID'si `guild.get_channel(int(category_id))` ile çözülür; ID boşsa kategori `None` olur (`Commands/tickets.py:427-428`).
4. `support_role_id` JSON listesi ise her rol, değilse tek rol çözülür; çözümleme hatasında ham değer tek rol olarak yeniden çözülür (`Commands/tickets.py:430-444`).
5. `support_user_ids` JSON listesi ise her üye `guild.get_member(int(u_id))` ile çözülür; hatada liste boş bırakılır (`Commands/tickets.py:446-456`).
6. `admin_role_id` de `support_role_id` ile aynı liste/tek-değer mantığıyla çözülür (`Commands/tickets.py:458-473`).
7. `ticket_counter` satırdan alınır (`None` ise 0'a düşülür) ve `TicketReasonModal(self.cog, guild, category, support_roles, support_users, admin_roles, ticket_counter)` `send_modal` ile gösterilir (`Commands/tickets.py:475-478`).
8. Kullanıcı formu gönderdiğinde `TicketReasonModal.on_submit` `defer(ephemeral=True)` yapar (`Commands/tickets.py:102-104`).
9. Kullanıcının `status='open'` bilet sayısı sorgulanır; sayı 3 veya üstüyse ephemeral hata ile dönülür (`Commands/tickets.py:108-110`).
10. `ticket_num = ticket_counter + 1` ve `ticket_id = f"{ticket_num:03d}-{user.name}"` üretilir (`Commands/tickets.py:112-113`).
11. `ticket_settings.ticket_counter` yeni numarayla güncellenir (`Commands/tickets.py:115-116`).
12. Kanal izinleri kurulur: `@everyone` (`guild.default_role`) için `view_channel=False`; sahibi, botun kendisi, her destek rolü, her destek kullanıcısı ve her admin rolü için `view_channel=True, send_messages=True, read_message_history=True` (`Commands/tickets.py:118-131`).
13. `guild.create_text_channel(name=ticket_id, category=self.category, overwrites=overwrites, topic=str(user.id), reason=...)` denenir; hata olursa kullanıcıya hata bildirimiyle dönülür (`Commands/tickets.py:133-142`).
14. Kanal başarıyla açılırsa `active_tickets`'e `(ticket_id, guild_id, channel_id, owner_id, reason=self.reason.value, status='open')` satırı eklenir (`Commands/tickets.py:144-147`).
15. `bot` üzerinde `db` varsa `log_db_event(event_type="ticket_create", setting_key="ticket_create_on", ...)` yazılır (`Commands/tickets.py:149-160`).
16. Kullanıcıya kanala mention içeren ephemeral onay gönderilir (`Commands/tickets.py:162`).
17. Destek rol/kullanıcı mention'ları birleştirilir; boşsa metin `Yetkililer` olur (`Commands/tickets.py:164-166`).
18. Kanala sahibi mention'layan, sebep metnini içeren embed ve `TicketCloseView(self.cog, ticket_id)` gönderilir (`Commands/tickets.py:168-180`).

#### Ticket sahiplenme akışı

1. "🙋‍♂️ Sahiplen" butonu `TicketCloseView.claim_ticket` callback'ini çağırır (`Commands/tickets.py:189-196`).
2. Callback `defer()` yapar, bileti `channel_id` ile çeker; kayıt yoksa ephemeral hata gönderir (`Commands/tickets.py:197-205`).
3. `claimed_by` doluysa ikinci sahiplenme reddedilir ve ilk sahiplenenin mention'ı gösterilir (`Commands/tickets.py:207-208`).
4. `support_user_ids` ve `support_role_id`, `ticket_settings` satırından JSON liste/tek-değer mantığıyla çözülür; JSON hataları `pass` ile yutulur, rol hatasında ham değer tek rol olarak yeniden çözülür (`Commands/tickets.py:210-242`).
5. `is_admin`, etkileşim kullanıcısının `guild_permissions.administrator` yetkisidir (`Commands/tickets.py:244`).
6. Kullanıcı destek de admin de değilse ephemeral hata ile dönülür (`Commands/tickets.py:246-247`).
7. Destek rollerinin ve destek kullanıcılarının kanal izinleri `overwrite=None` ile kaldırılır (`Commands/tickets.py:249-255`).
8. Sahiplenen kullanıcıya `view_channel/send_messages/read_message_history=True` izinleri verilir (`Commands/tickets.py:257`).
9. `active_tickets.claimed_by`, tıklayanın ID'siyle güncellenir (`Commands/tickets.py:259-260`).
10. `db` varsa `log_db_event(event_type="ticket_claim", setting_key="ticket_create_on", ...)` yazılır; kod yorumu bu anahtarın kolaylık için yeniden kullanıldığını söyler (`Commands/tickets.py:262-273`).
11. Buton `disabled=True`, stili `secondary` ve etiketi `Sahiplenildi` yapılır; mevcut mesaj `view=self` ile güncellenir (`Commands/tickets.py:275-278`).
12. Kanala sahiplenme duyurusu gönderilir (`Commands/tickets.py:280`).

#### Ticket kapatma ve transcript akışı

1. "Ticketi Kapat" butonu `TicketCloseView.close_ticket` callback'ini çağırır (`Commands/tickets.py:282-290`).
2. Callback, `TicketConfirmCloseView(self.cog)` ile onay mesajını kanalda herkese görünür biçimde (`ephemeral=False`) gönderir (`Commands/tickets.py:291-296`).
3. "İptal" butonu `TicketConfirmCloseView.cancel_close` callback'inde yalnızca etkileşim mesajını siler (`Commands/tickets.py:395-403`).
4. "Evet, Kapat" butonu `confirm_close` callback'ini çağırır, callback `defer()` yapar (`Commands/tickets.py:304-312`).
5. Aktif bilet kaydı `channel_id` ile çekilir (`Commands/tickets.py:318`).
6. `generate_html_transcript(channel, self.cog.bot)` ile transcript HTML'i üretilir (`Commands/tickets.py:320`).
7. Sahip, önce DB kaydındaki `owner_id`, yoksa kanal `topic` sayısal ise o değer üzerinden bulunur; `ticket_id` ise DB'deki değer, o da yoksa kanal adıdır (`Commands/tickets.py:322-330`).
8. Sahip üye bulunursa DM'e kırmızı embed ve `transcript-{ticket_id}.html` dosyası gönderilmeye çalışılır; hata yutulur (`Commands/tickets.py:332-346`).
9. `ticket_settings.log_channel_id` varsa log kanalı bulunur ve aynı transcript dosyası embed ile gönderilir; hata yutulur (`Commands/tickets.py:349-369`).
10. Bilet kaydı varsa `status='closed'` güncellenir (`Commands/tickets.py:371-373`).
11. `db` varsa `log_db_event(event_type="ticket_close", setting_key="ticket_close_on", ...)` yazılır (`Commands/tickets.py:375-386`).
12. Kanala "5 saniye içinde siliniyor" mesajı gönderilir, `asyncio.sleep(5)` beklenir ve kanal silinmeye çalışılır; silme hatası yutulur (`Commands/tickets.py:388-393`).

##### Transcript üretimi (`generate_html_transcript`)

- Şablon başlığında kanal adı `<title>` ve `<h2>` içinde ham yazılır (`Commands/tickets.py:23-44`).
- İletiler `channel.history(limit=1000, oldest_first=True)` ile en eskiden yeniye alınır (`Commands/tickets.py:46-47`).
- Her iletide zaman `%Y-%m-%d %H:%M:%S` biçiminde, içerik `clean_content` üzerinden ve satır sonları `<br>` ile yazılır (`Commands/tickets.py:48-49`).
- Görsel ekler (`content_type` `image/` ile başlıyorsa) `a.read()` ile okunup base64 `data:` URI'sine gömülür; okuma hatasında indirilemedi bağlantısı yazılır (`Commands/tickets.py:53-60`).
- Görsel olmayan eklerde dosya adı ve URL bağlantı olarak yazılır (`Commands/tickets.py:61-62`).
- Mesaj gövdesi avatar URL'si, yazarın `display_name`'i, zaman ve metin ile şablona eklenir (`Commands/tickets.py:64-75`).
- Geçmiş okuma döngüsünün tamamını saran `try/except Exception: pass` vardır; hata olursa o noktaya kadarki kısmi HTML `</body></html>` eklenerek döndürülür (`Commands/tickets.py:46`, `Commands/tickets.py:76-80`).

#### View / Modal / button callback'leri ve listener'lar

| Öğe | Tür / `custom_id` | Bağlandığı akış | Ref |
|---|---|---|---|
| `TicketReasonModal.reason` | `TextInput` (paragraf, zorunlu, max 1000) | Açılış sebebini toplar; değeri DB `reason` sütununa ve açma embed'ine yazılır | `Commands/tickets.py:83-90`, `Commands/tickets.py:146`, `Commands/tickets.py:173` |
| `TicketReasonModal.on_submit` | Modal submit | Ticket limit kontrolü, sayaç, kanal oluşturma, DB insert, log ve karşılama mesajı | `Commands/tickets.py:102-180` |
| `TicketCloseView.claim_ticket` | Button, `claim_ticket_btn`, primary | Sahiplenme: yetki kontrolü, izinlerin destekten alınıp sahiplenene verilmesi, DB `claimed_by` | `Commands/tickets.py:189-280` |
| `TicketCloseView.close_ticket` | Button, `close_ticket_btn`, danger (`🔒`) | Yalnızca onay View'ını gönderir; kapatmayı kendisi yapmaz | `Commands/tickets.py:282-296` |
| `TicketConfirmCloseView.confirm_close` | Button, `confirm_close_btn`, danger | Transcript + DM + log kanalı + DB `closed` + kanal silme | `Commands/tickets.py:304-393` |
| `TicketConfirmCloseView.cancel_close` | Button, `cancel_close_btn`, secondary | Onay mesajını siler | `Commands/tickets.py:395-403` |
| `TicketOpenView.open_ticket` | Button, `open_ticket_btn`, blurple (`🎟️`) | Ayarları okuyup `TicketReasonModal` gösterir | `Commands/tickets.py:411-478` |
| `Tickets.cleanup_task` | `tasks.loop(minutes=30)` (listener değil) | Kapalı ve hayalet açık bilet kanallarını/DB satırlarını temizler | `Commands/tickets.py:500-542` |
| `Tickets.before_cleanup` | `cleanup_task.before_loop` kancası | `wait_until_ready()` bekler | `Commands/tickets.py:544-546` |

- Dosyada `@commands.Cog.listener` yoktur; bu yüzden bu dosyadan görülen olay dinleyicisi yalnızca yukarıdaki callback'ler ve zamanlanmış temizlik görevidir (`Commands/tickets.py:102`, `Commands/tickets.py:189-196`, `Commands/tickets.py:500-501`, `Commands/tickets.py:544-546`).

#### Temizlik görevi (`cleanup_task`) akışı

1. Görev `cog_load` içinde `cleanup_task.start()` ile başlar, `cog_unload` içinde `cancel()` edilir (`Commands/tickets.py:494-498`).
2. Döngü öncesi `before_cleanup`, bot hazır olana kadar bekler (`Commands/tickets.py:544-546`).
3. Görev 30 dakikada bir çalışır (`Commands/tickets.py:500-501`).
4. Kapalı biletler `status='closed'` ile çekilir; guild ve kanal bulunursa kanal `Cleanup of ghost ticket channel` gerekçesiyle silinmeye çalışılır (`Commands/tickets.py:504-514`).
5. Kanal silme `discord.NotFound` ise yutulur, diğer hatalar `log.error` ile yazılır (`Commands/tickets.py:510-516`).
6. Kapalı bilet satırı, guild/kanal bulunup bulunmadığına bakılmadan döngü sonunda DB'den silinir (`Commands/tickets.py:517-518`).
7. Açık biletler çekilir; guild bulunursa ve kanal önbellekte yoksa `guild.fetch_channel` ile doğrulanır (`Commands/tickets.py:521-529`).
8. `fetch_channel` `discord.NotFound` verirse kanal gerçekten yok sayılır ve DB satırı silinir, bilgi logu yazılır (`Commands/tickets.py:528-539`).
9. `fetch_channel` `discord.Forbidden` verirse veya başka bir hata oluşursa kanal var sayılır ve satır silinmez (`Commands/tickets.py:532-535`).
10. Döngünün tamamını saran genel `except Exception` hatayı `log.error` ile yutar (`Commands/tickets.py:503`, `Commands/tickets.py:541-542`).

#### Hata yolları

- Açılışta `ticket_settings` satırı yoksa `TicketOpenView.open_ticket` ephemeral hata gönderip modal göstermez (`Commands/tickets.py:423-425`).
- Açılışta kullanıcının 3 veya daha fazla açık bileti varsa `on_submit` sayaç güncellemeden önce ephemeral hata ile döner (`Commands/tickets.py:108-110`).
- Kanal oluşturma (`create_text_channel`) hata verirse kullanıcıya hata metni gönderilir; bu noktada sayaç zaten güncellenmiş, `active_tickets` satırı ise henüz eklenmemiştir (`Commands/tickets.py:112-116`, `Commands/tickets.py:133-142`, `Commands/tickets.py:144-147`).
- Sahiplenmede bilet DB'de yoksa ephemeral hata gönderilir (`Commands/tickets.py:203-205`).
- Sahiplenmede `claimed_by` doluysa ikinci sahiplenme reddedilir (`Commands/tickets.py:207-208`).
- Sahiplenmede JSON ayrıştırma hataları destek kullanıcı listesinde `pass` ile, destek rol listesinde ham değerin tek rol sayılmasıyla karşılanır (`Commands/tickets.py:216-242`).
- Sahiplenmede yetki yoksa ephemeral hata gönderilir (`Commands/tickets.py:244-247`).
- Açılışta destek rol çözümlemesinde JSON hatası ham değerin tek rol olarak çözülmesine düşer; destek kullanıcı ve admin rol çözümlemelerindeki hata yolları farklılık gösterir (`Commands/tickets.py:432-456`, `Commands/tickets.py:461-473`).
- Kapatmada sahibe DM gönderme hatası yutulur (`Commands/tickets.py:334-346`).
- Kapatmada log kanalına gönderme hatası yutulur (`Commands/tickets.py:352-369`).
- Kapatmada kanal silme hatası yutulur (`Commands/tickets.py:390-393`).
- Transcript geçmiş okumada genel hata yutulur ve kısmi HTML döndürülür (`Commands/tickets.py:46`, `Commands/tickets.py:76-80`).
- Transcript görsel ek okumada hata olursa base64 gömme yerine indirilemedi bağlantısı yazılır (`Commands/tickets.py:54-60`).
- `ticket add` / `ticket remove` komutlarında üye verilmezse kullanım mesajı gönderilir (`Commands/tickets.py:584-585`, `Commands/tickets.py:636-637`).
- `ticket add` / `ticket remove` komutları kanal adı `ticket-` ile başlamıyorsa reddedilir (`Commands/tickets.py:586-587`, `Commands/tickets.py:638-639`).
- `ticket add` / `ticket remove` komutlarında sahip/admin/destek olmayan yazar reddedilir (`Commands/tickets.py:622-623`, `Commands/tickets.py:674-675`).
- Temizlik görevinde kanal silme `NotFound` dışında hatalanırsa `log.error` yazılır; görevin genel hatası da `log.error` ile yutulur (`Commands/tickets.py:510-516`, `Commands/tickets.py:541-542`).
- Temizlik görevinde açık biletin kanalı `Forbidden` veya genel hatayla doğrulanamazsa var sayılır ve satır korunur (`Commands/tickets.py:528-538`).

#### Riskler

Aşağıdakiler koddan çıkan, bu dosyadaki kanıt satırlarına bağlı risklerdir:

1. **Kapatma butonlarında yetki kontrolü yoktur.** `close_ticket` yalnızca onay View'ını gönderir, `confirm_close` ise tıklayanın sahip/destek/admin olup olmadığını denetlemez; kanalı görebilen herhangi bir tıklama bileti kapatıp kanalı sildirebilir (`Commands/tickets.py:288-296`, `Commands/tickets.py:309-393`).
2. **`ticket add`/`ticket remove` kanal adı koşulu, açılan kanal adıyla uyuşmuyor olabilir.** Açılan kanal adı `{sıra:03d}-{kullanıcı adı}` biçiminde üretilir, oysa komutlar kanal adının `ticket-` ile başlamasını ister; kanal yeniden adlandırılmadıkça komutlar bu koşulda reddedilir (`Commands/tickets.py:112-113`, `Commands/tickets.py:134-135`, `Commands/tickets.py:586-587`, `Commands/tickets.py:638-639`).
3. **Sayaç yarış durumu ve boşluk riski vardır.** Sayaç, modal açılışında okunan anlık değerden türetilir ve kanal oluşturulmadan önce yazılır; eşzamanlı iki açılış aynı numarayı alabilir, kanal oluşturma hatasında numara tüketilmiş olur (`Commands/tickets.py:112-116`, `Commands/tickets.py:141-142`, `Commands/tickets.py:475-478`).
4. **Kanal açıldıktan sonraki DB insert'i korunmasızdır.** Kanal oluşturma `try` içindeyken sonraki `active_tickets` INSERT'i aynı `try` içinde değildir; insert hata verirse kanala karşılık DB kaydı oluşmayabilir (`Commands/tickets.py:133-147`).
5. **Transcript HTML'i kaçışsız üretim riski taşır.** Kanal adı, `display_name`, `clean_content`, dosya adı ve URL şablona kaçış yapılmadan gömülür; bu değerler HTML/JS içerebilir (`Commands/tickets.py:28`, `Commands/tickets.py:42`, `Commands/tickets.py:49`, `Commands/tickets.py:58`, `Commands/tickets.py:62`, `Commands/tickets.py:69-72`).
6. **Transcript bellek/boyut riski taşır.** Son 1000 ileti okunur ve her görsel ek `await a.read()` ile belleğe alınıp base64 metne çevrilir; büyük/görsel ağırlıklı geçmişler transcript boyutunu büyütebilir (`Commands/tickets.py:47`, `Commands/tickets.py:54-58`).
7. **`ticket_id` saklansa da sahiplenme akışında kullanılmaz.** `TicketCloseView.ticket_id` saklanır ancak `claim_ticket` kaydı `channel_id` ile bulur; yanlış/karmaşık mesaj bağlamında kimlik kanal kaydına bağlıdır (`Commands/tickets.py:184-187`, `Commands/tickets.py:203`, `Commands/tickets.py:260`).
8. **Sahiplenmede admin rolleri izin temizliğine dahil değildir.** Temizlik yalnızca destek rollerini ve destek kullanıcılarını `None` yapar; açılışta izin verilen admin rolleri için benzer temizlik yoktur (`Commands/tickets.py:124-131`, `Commands/tickets.py:249-255`).
9. **Sahiplenmede görünen metin ile izin sonucu aynı olmayabilir.** Duyuru metni "sadece bilet sahibi, işlemi üstlenen yetkili ve üst düzey yöneticiler" görebilir der, ancak kod admin rollerinin izinlerini sıfırlamaz (`Commands/tickets.py:249-257`, `Commands/tickets.py:280`).
10. **`ticket remove` hedef için rol ayrımı yapmaz.** Kod, çıkarılacak üyenin sahibi, botu veya kendini (`ctx.author`) koruyup korumadığını denetlemez; izin kaldırma doğrudan `overwrite=None` ile yapılır (`Commands/tickets.py:677-678`).
11. **DM/log transcript gönderimi sessizce başarısız olabilir.** Sahip DM'i ve log kanalı gönderimi hatalarında kullanıcıya/loga geri bildirim yok, akış DB kapatma ve kanal silmeye devam eder (`Commands/tickets.py:334-369`, `Commands/tickets.py:371-393`).
12. **Kanal silme sessizce başarısız olursa DB durumu ile kanal durumu ayrışabilir.** DB önce `closed` yapılır, silme hatası yutulur; düzeltme, sonraki temizlik döngüsünün kapalı kaydı tekrar bulmasına bağlıdır (`Commands/tickets.py:371-393`, `Commands/tickets.py:504-518`).
13. **`ticket_setup` docstring'i yanlış kullanım göstergesi içerir.** Docstring `{prefix}setup` derken kayıt, `ticket` grubu altındaki `setup` komutudur (`Commands/tickets.py:548`, `Commands/tickets.py:560-563`).
14. **Komut dekoratörü ile fonksiyon içi yetki denetimi çakışabilir.** Her komutta `@kumiho_check("owner")` bulunurken `ticket_add`/`ticket_remove` ayrıca sahip/admin/destek denetimi yapar; `"owner"` kapısının genişliği bu dosyadan görülemez (`Commands/tickets.py:8`, `Commands/tickets.py:579`, `Commands/tickets.py:592-593`, `Commands/tickets.py:622-623`, `Commands/tickets.py:631`, `Commands/tickets.py:644-645`, `Commands/tickets.py:674-675`).
15. **Kalıcı View'ların bot yeniden başladığında kaydı bu dosyada yoktur.** View'lar `timeout=None` kurulur ve `custom_id`'ler kalıcı butonlara işaret eder, ancak bu dosyada `bot.add_view` çağrısı yoktur; kayıt başka dosyada yapılmıyorsa eski mesaj butonları karşılıksız kalabilir (`Commands/tickets.py:184-185`, `Commands/tickets.py:189-193`, `Commands/tickets.py:282-287`, `Commands/tickets.py:304-308`, `Commands/tickets.py:395-399`, `Commands/tickets.py:407-416`, `Commands/tickets.py:681-682`).
16. **JSON rol/kullanıcı ayrıştırması üç yerde yinelenir ve hata davranışları farklıdır.** Aynı liste/tek-değer çözümlemesi sahiplenmede ve açılışta ayrı ayrı yazılır; hatada bir yol ham değeri tek rol sayarken diğeri boş liste bırakır (`Commands/tickets.py:216-242`, `Commands/tickets.py:430-473`).
17. **`topic` yedeği kimlik kaynağı olarak zayıftır.** DB kaydı yoksa sahip ID'si kanal `topic`'inin tamamı sayıysa kabul edilir; `topic` elle değiştirilirse sahip çözümlemesi değişir (`Commands/tickets.py:138`, `Commands/tickets.py:327-328`, `Commands/tickets.py:590`, `Commands/tickets.py:642`).

---

### Formlar ve Başvurular — `Commands/forms.py`

> Kapsam: Bu parça yalnızca `Commands/forms.py` dosyasını belgeler. Satır referansları `Commands/forms.py:<satır>` biçimindedir. Dosya dışındaki `core.checks.kumiho_check` / `kumiho_app_check` tanımları, `bot.db` şeması ve `fetchone`/`fetchall`/`execute`/`executemany`/`log_db_event` uygulaması, prefix, `Commands.administration.setup.FormSetupView` ve `Commands.tickets.TicketCloseView` bu dosyada tanımlı değildir; bu parçada o davranışlar hakkında çıkarım yapılmaz (`Commands/forms.py:2`, `Commands/forms.py:574`, `Commands/forms.py:206`, `Commands/forms.py:423`).

#### Mimari rol

- Bu modül, sunucu bazlı özel formların oluşturulmasını, tetik mesajıyla doldurulmasını, oto/manuel onay akışını, rol başvurularını ve zamanlanmış itiraf yayınını yönetir (`Commands/forms.py:650-730`, `Commands/forms.py:537-543`, `Commands/forms.py:331-420`).
- Dosyada 10 sınıf vardır: `ReasonModal`, `FormAdminSettingsView`, `AdminReviewView`, `DynamicFormModal`, `DynamicFormRoleSelect`, `PublishModeView`, `DynamicFormTriggerButton`, `FormTriggerViewSelect`, `FormTriggerViewButton` ve cog olan `FormsCog(commands.Cog)` (`Commands/forms.py:17`, `Commands/forms.py:110`, `Commands/forms.py:124`, `Commands/forms.py:257`, `Commands/forms.py:438`, `Commands/forms.py:485`, `Commands/forms.py:511`, `Commands/forms.py:546`, `Commands/forms.py:551`, `Commands/forms.py:560`).
- Dosyada 36 fonksiyon/metot tanımı vardır (10 `__init__` ve modül düzeyi `setup` dahil); aşağıda hepsi kapsanmıştır (`Commands/forms.py:18`, `Commands/forms.py:35`, `Commands/forms.py:111`, `Commands/forms.py:116`, `Commands/forms.py:125`, `Commands/forms.py:129`, `Commands/forms.py:140`, `Commands/forms.py:152`, `Commands/forms.py:164`, `Commands/forms.py:222`, `Commands/forms.py:229`, `Commands/forms.py:258`, `Commands/forms.py:279`, `Commands/forms.py:439`, `Commands/forms.py:457`, `Commands/forms.py:479`, `Commands/forms.py:486`, `Commands/forms.py:493`, `Commands/forms.py:498`, `Commands/forms.py:503`, `Commands/forms.py:507`, `Commands/forms.py:512`, `Commands/forms.py:524`, `Commands/forms.py:537`, `Commands/forms.py:547`, `Commands/forms.py:552`, `Commands/forms.py:563`, `Commands/forms.py:572`, `Commands/forms.py:582`, `Commands/forms.py:586`, `Commands/forms.py:590`, `Commands/forms.py:657`, `Commands/forms.py:732`, `Commands/forms.py:748`, `Commands/forms.py:766`, `Commands/forms.py:814`).
- Modülün yükleme noktası `setup(bot)` fonksiyonudur ve `FormsCog(bot)` cog'unu ekler (`Commands/forms.py:814-815`).
- `FormsCog` kategori adı ve emojisi sınıf niteliklerinde `Başvuru ve Formlar` / `📝` olarak verilir ve `__init__` içinde aynı değerler örnek niteliği olarak tekrar atanır (`Commands/forms.py:561-566`).
- `FormsCog.__init__` yalnızca kategori/emoji ve `self.bot` atar ve `web_actions_loop.start()` çağırır (`Commands/forms.py:563-567`).
- Form türleri bu dosyada üç değerle temsil edilir: `1` normal/sadece log, `2` rol seçimli form, `4` otomatik yayın (itiraf vb.); `3` değeri tanımlı değildir (`Commands/forms.py:652-656`).
- Dosya düzeyinde tek paylaşılan durum, kullanıcı başına son gönderim zamanını tutan bellek içi `_form_cooldowns` sözlüğüdür (`Commands/forms.py:11`).
- `import re` dosyanın ortasında, `DynamicFormRoleSelect` sınıfından hemen önce yeniden yapılır (`Commands/forms.py:436-438`); ayrıca fonksiyon içlerinde de yerel `import re` vardır (`Commands/forms.py:230`, `Commands/forms.py:689`).
- Bu dosyada `@commands.Cog.listener` ile işaretli bir listener yoktur; olay temelli girişler `discord.ui` button/select/modal callback'leri, prefix ve slash komutları, `DynamicItem.from_custom_id` yeniden kurulumları ve `tasks.loop` görevidir (`Commands/forms.py:115-116`, `Commands/forms.py:139-140`, `Commands/forms.py:279`, `Commands/forms.py:456-457`, `Commands/forms.py:523-524`, `Commands/forms.py:589-590`).

#### DB tabloları ve başvurulan sütunlar

Şema bu dosyada tanımlanmaz; aşağıdaki sütunlar yalnızca bu dosyadaki SQL cümlelerinden ve satır erişimlerinden okunur:

| Tablo | Sütunlar (dosyadan okunan) | Referans |
|---|---|---|
| `custom_forms` | `form_id`, `guild_id`, `title`, `channel_id`, `form_type`, `action_target`, ayrıca okunan `auto_approve` | `Commands/forms.py:679`, `Commands/forms.py:707-710`, `Commands/forms.py:239`, `Commands/forms.py:331`, `Commands/forms.py:383` |
| `form_questions` | `form_id`, `guild_id`, `question_text` | `Commands/forms.py:713-714`, `Commands/forms.py:465`, `Commands/forms.py:532`, `Commands/forms.py:614`, `Commands/forms.py:785` |
| `form_roles` | `form_id`, `guild_id`, `role_id` | `Commands/forms.py:717-719`, `Commands/forms.py:468`, `Commands/forms.py:624`, `Commands/forms.py:795` |
| `form_admin_roles` | `guild_id`, `role_id` | `Commands/forms.py:119`, `Commands/forms.py:132` |
| `ticket_settings` | `guild_id`, `ticket_counter` | `Commands/forms.py:192-198` |
| `pending_offline_forms` | `guild_id`, `submitter_id`, `channel_id`, `embed_json`, `publish_mode`, `publish_at` | `Commands/forms.py:376-379` |
| `web_actions` | `action_id`, `guild_id`, `status`, `action_type`, `payload` | `Commands/forms.py:593-600`, `Commands/forms.py:646` |

- `custom_forms.auto_approve` bu dosyada hiçbir `INSERT`/`UPDATE` ile yazılmaz; yalnızca `DynamicFormModal.on_submit` içinde `.get("auto_approve", 1) == 1` karşılaştırmasıyla okunur (`Commands/forms.py:331`, `Commands/forms.py:383`, `Commands/forms.py:707-710`).
- Gönderilen form yanıtları için bu dosyada ayrı bir cevap tablosuna `INSERT` yapılmaz; yanıtlar log kanalına embed mesajı olarak gönderilir ve `log_db_event(event_type="app_create", ...)` ile metin olarak kaydedilir (`Commands/forms.py:418-420`, `Commands/forms.py:422-433`).
- `log_db_event` çağrısında `details.username` alanına kullanıcı adı yerine kullanıcı ID'si yazılır ve `details.text` alanı soru-cevap metnini taşır (`Commands/forms.py:427-431`).
- `pending_offline_forms` satırları bu dosyada yalnızca yazılır; bu dosyada bu tabloyu okuyup yayınlayan bir döngü yoktur (`Commands/forms.py:367-379`, `Commands/forms.py:589-648`).

#### Her sınıf/fonksiyon: ne yapar, kim çağırır, parametreler/dönüş

"Kim çağırır" sütununda yalnızca bu dosyada görünen çağıranlar listelenir; discord.py yaşam döngüsüne ait çağıranlar (buton tıklaması, modal gönderimi, cog yükleme) bu dosyada açıkça yazılmaz.

| Fonksiyon | Ne yapar / parametreler / dönüş | Kim çağırır | Ref |
|---|---|---|---|
| `ReasonModal.__init__(action: str, submitter_id: int, original_message: discord.Message, form_data: dict, selected_role_id: str = None, bot=None)` | Başlığı `action == 'approve'` ise `Onay`, değilse `Red` önekli modal kurar; `action`, `submitter_id`, `original_message`, `form_data`, `selected_role_id`, `bot` özniteliklerini saklar; zorunlu olmayan, paragraf stilli `Sebep (Opsiyonel)` `TextInput` ekler; dönüş: yeni modal örneği | `AdminReviewView.approve_button`, `AdminReviewView.reject_button` | `Commands/forms.py:18-33`, `Commands/forms.py:148`, `Commands/forms.py:160` |
| `ReasonModal.on_submit(interaction: discord.Interaction)` (async) | `defer()` yapar; sebep metnini okur (boşsa `Belirtilmedi`); orijinal mesajın ilk embed'ini alır; `approve` ise yeşil karar + isteğe bağlı rol verme (`form_type == 2`) ve isteğe bağlı itiraf yayınını (`form_type == 4`) dener, değilse kırmızı ret kararı kurar; embed'e `Karar` ve `Sebep` alanları ekleyip mesajı `view=None` ile düzenler; başvurana DM ile kararı ve sebebi göndermeyi dener; dönüş: `None` | Discord modal gönderimi (kullanıcı `ReasonModal`'ı gönderdiğinde) | `Commands/forms.py:35-107` |
| `FormAdminSettingsView.__init__(bot)` | `timeout=300` ile View kurar; yalnızca `bot` saklar | `AdminReviewView.settings_button` | `Commands/forms.py:110-113`, `Commands/forms.py:226` |
| `FormAdminSettingsView.select_role(interaction, select: discord.ui.RoleSelect)` (async, select callback) | `defer(ephemeral=True)` yapar; seçilen ilk rolü `form_admin_roles` tablosuna `INSERT OR REPLACE` ile guild anahtarıyla yazar; orijinal ephemeral yanıta rolün mention'ını içeren onay metnini düzenler; dönüş: `None` | `RoleSelect` menüsünde seçim yapıldığında | `Commands/forms.py:115-120` |
| `AdminReviewView.__init__(bot)` | `timeout=None` ile kalıcı View kurar; yalnızca `bot` saklar | `DynamicFormModal.on_submit` (manuel onay dalı) | `Commands/forms.py:124-127`, `Commands/forms.py:419` |
| `AdminReviewView._check_permissions(interaction) -> bool` (async) | Kullanıcı `administrator` ise `True`; değilse `form_admin_roles` satırındaki tek rolü okur ve kullanıcının rollerinde o ID varsa `True`; aksi hâlde `False` döner | `approve_button`, `reject_button`, `ticket_button` | `Commands/forms.py:129-137`, `Commands/forms.py:141`, `Commands/forms.py:153`, `Commands/forms.py:165` |
| `AdminReviewView.approve_button(interaction, button)` (async, button callback, `form_approve_adv`) | Yetki yoksa ephemeral ret; `_parse_state` ile durumu çözer, `form_data` yoksa ephemeral hata; `ReasonModal("approve", ..., publish_mode=publish_mode)` kurup `send_modal` ile gösterir; dönüş: `None` | "Onayla" butonu tıklaması | `Commands/forms.py:139-149` |
| `AdminReviewView.reject_button(interaction, button)` (async, button callback, `form_reject_adv`) | Yetki yoksa ephemeral ret; `_parse_state` ile durumu çözer, `form_data` yoksa ephemeral hata; `ReasonModal("reject", ...)` kurup `send_modal` ile gösterir; dönüş: `None` | "Reddet" butonu tıklaması | `Commands/forms.py:151-161` |
| `AdminReviewView.ticket_button(interaction, button)` (async, button callback, `form_ticket_adv`) | Yetki yoksa ephemeral ret; durumu çözer; `defer(ephemeral=True)` yapar; başvuran sunucuda yoksa followup hata; `TICKETLAR` kategorisini bulur/yoksa oluşturur; `ticket_settings.ticket_counter` okuyup artırır; izinleri kurarak metin kanalı oluşturur; mümkünse `TicketCloseView` ekleyip orijinal embed ile kanala mesaj gönderir; butonu devre dışı bırakır; ephemeral onay gönderir; dönüş: `None` | "🎫 Ticket Aç" butonu tıklaması | `Commands/forms.py:163-219` |
| `AdminReviewView.settings_button(interaction, button)` (async, button callback, `form_settings_adv`) | Yalnızca `administrator` ise `FormAdminSettingsView(bot)` ile rol seçim mesajını ephemeral gönderir; değilse ephemeral ret; dönüş: `None` | "⚙️ Ayarlar" butonu tıklaması | `Commands/forms.py:221-227` |
| `AdminReviewView._parse_state(interaction) -> tuple` (async) | Mesaj embed'inden başvurana ID'sini ilk `(<rakamlar>)` eşleşmesinden, `form_id`'yi footer'daki `Form ID: ...` ifadesinden regex ile çözer; `custom_forms` satırını çeker; satır yoksa 3 elemanlı `(submitter_id, None, None)`; `form_type == 2` ise seçilen rol ID'sini description'daki ilk `<@&...>` mention'ından çözer; footer'daki `Mode: ...` ifadesini `publish_mode` olarak çözer (yoksa `"now"`); başarıda 4 elemanlı `(submitter_id, form_data, selected_role_id, publish_mode)` döner | `approve_button`, `reject_button`, `ticket_button` | `Commands/forms.py:229-254` |
| `DynamicFormModal.__init__(form_data: dict, questions: list, bot_db, bot, selected_role_id: str = None, publish_mode: str = "now")` | Modal başlığını `form_data["title"]` yapar; parametreleri öznitelik olarak saklar; her soru için etiketi ilk 45 karaktere kırpılmış, paragraf stilli, zorunlu, `max_length=1000` bir `TextInput` oluşturup ekler; dönüş: yeni modal örneği | `DynamicFormRoleSelect.callback`, `PublishModeView.btn_now`, `btn_offline`, `btn_random`, `DynamicFormTriggerButton.callback` | `Commands/forms.py:258-277`, `Commands/forms.py:481-482`, `Commands/forms.py:493-505`, `Commands/forms.py:542` |
| `DynamicFormModal.on_submit(interaction: discord.Interaction)` (async) | 20 saniyelik bellek içi kullanıcı cooldown'ını denetler; yanıtları embed alanlarına dönüştürür; form türüne göre oto-onay itiraf yayını (`4`), oto-onay rol verme (`2`) veya manuel inceleme dalına gider; her durumda `log_db_event("app_create", ...)` yazar; dönüş: `None` | Discord modal gönderimi (kullanıcı formu gönderdiğinde) | `Commands/forms.py:279-433` |
| `DynamicFormRoleSelect.__init__(form_id: str, form_data: dict, questions: list, roles: list[discord.Role], bot)` | Verilen rollerden `SelectOption` listesi kurar (etiket rol adı, değer rol ID'si); `discord.ui.Select`'i `custom_id=f"select_form_{form_id}"` ile kurup `DynamicItem` olarak sarar; dönüş: yeni örnek | `from_custom_id` (sınıf içi), `FormTriggerViewSelect.__init__` | `Commands/forms.py:439-454`, `Commands/forms.py:477`, `Commands/forms.py:549` |
| `DynamicFormRoleSelect.from_custom_id(interaction, item, match)` (async, classmethod) | `match['id']` ile formu ve soruları DB'den çeker; `form_roles` satırlarını guild rollerine çözümler; form yoksa veya geçerli rol kalmadıysa `None`; aksi hâlde `cls(form_id, form_data, qs, roles, bot)` örneği döner | discord.py (kalıcı `DynamicItem` yeniden kurulumu; `custom_id` şablonu `select_form_...`) | `Commands/forms.py:456-477` |
| `DynamicFormRoleSelect.callback(interaction)` (async) | Seçilen ilk değeri `selected_role_id` yapıp `DynamicFormModal(..., selected_role_id=...)` kurar ve `send_modal` ile gösterir; dönüş: `None` | Rol seçim menüsünde seçim yapıldığında | `Commands/forms.py:479-482` |
| `PublishModeView.__init__(form_data: dict, questions: list, bot)` | `timeout=300` ile View kurar; `form_data`, `questions`, `bot` saklar | `DynamicFormTriggerButton.callback` (`form_type == 4` dalı) | `Commands/forms.py:485-490`, `Commands/forms.py:538-540` |
| `PublishModeView.btn_now(interaction, button)` (async, button callback, `pub_now`) | `publish_mode="now"` ile `DynamicFormModal` kurup gösterir; dönüş: `None` | "Hemen Paylaş" butonu tıklaması | `Commands/forms.py:492-495` |
| `PublishModeView.btn_offline(interaction, button)` (async, button callback, `pub_offline`) | `publish_mode="offline"` ile `DynamicFormModal` kurup gösterir; dönüş: `None` | "Çevrimdışı Olunca" butonu tıklaması | `Commands/forms.py:497-500` |
| `PublishModeView.btn_random(interaction, button)` (async, button callback, `pub_random`) | `publish_mode="random"` ile `DynamicFormModal` kurup gösterir; dönüş: `None` | "1 Saat İçinde Rastgele" butonu tıklaması | `Commands/forms.py:502-505` |
| `PublishModeView.callback(interaction)` (async) | Gövde `pass`'tir; View'a bağlı bir callback olarak kullanılmaz; dönüş: `None` | Bu dosyada çağıran yoktur | `Commands/forms.py:507-508` |
| `DynamicFormTriggerButton.__init__(form_id: str, form_data: dict, questions: list, bot)` | `form_type == 4` ise etiketi `İtiraf Et`, değilse `Formu Doldur` olan, `custom_id=f"trigger_btn_{form_id}"` birincil stilli `Button` kurup `DynamicItem` olarak sarar; dönüş: yeni örnek | `from_custom_id` (sınıf içi), `FormTriggerViewButton.__init__` | `Commands/forms.py:511-521`, `Commands/forms.py:535`, `Commands/forms.py:554` |
| `DynamicFormTriggerButton.from_custom_id(interaction, item, match)` (async, classmethod) | `match['id']` ile formu ve soruları DB'den çeker; form yoksa `None`; aksi hâlde `cls(form_id, form_data, qs, bot)` örneği döner | discord.py (kalıcı `DynamicItem` yeniden kurulumu; `custom_id` şablonu `trigger_btn_...`) | `Commands/forms.py:523-535` |
| `DynamicFormTriggerButton.callback(interaction)` (async) | `form_type == 4` ise `PublishModeView` ile ephemeral yayın-zamanı seçim mesajı; değilse doğrudan `DynamicFormModal`; dönüş: `None` | "Formu Doldur" / "İtiraf Et" butonu tıklaması | `Commands/forms.py:537-543` |
| `FormTriggerViewSelect.__init__(form_data: dict, questions: list, roles: list[discord.Role], bot)` | `timeout=None` ile View kurar ve tek `DynamicFormRoleSelect` öğesini ekler | `web_actions_loop`, `form_mesaji_gonder` (ikisi de `form_type == 2` dalı) | `Commands/forms.py:546-549`, `Commands/forms.py:634`, `Commands/forms.py:804` |
| `FormTriggerViewButton.__init__(form_data: dict, questions: list, bot)` | `timeout=None` ile View kurar ve tek `DynamicFormTriggerButton` öğesini ekler | `web_actions_loop`, `form_mesaji_gonder` (diğer türler), `form_olustur` (`bot.add_view` kaydı, türler 1 ve 4) | `Commands/forms.py:551-554`, `Commands/forms.py:636`, `Commands/forms.py:727-728`, `Commands/forms.py:806` |
| `FormsCog.__init__(bot)` | Kategori/emoji özniteliklerini ve `self.bot`u atar; `web_actions_loop.start()` çağırır | Modül `setup(bot)` | `Commands/forms.py:563-567`, `Commands/forms.py:814-815` |
| `FormsCog.form_group(ctx: commands.Context)` (async, prefix komut grubu) | `Commands.administration.setup.FormSetupView`'i gecikmeli import eder; kurulum embed'i + view ile `ctx.send` yapar; dönüş: `None` | `{prefix}form` (argümansız) | `Commands/forms.py:570-580` |
| `FormsCog.cog_load()` (async) | `web_actions_loop` çalışmıyorsa başlatır; dönüş: `None` | discord.py cog yaşam döngüsü | `Commands/forms.py:582-584` |
| `FormsCog.cog_unload()` | `web_actions_loop.cancel()` çağırır; dönüş: `None` | discord.py cog yaşam döngüsü | `Commands/forms.py:586-587` |
| `FormsCog.web_actions_loop()` (async, `@tasks.loop(seconds=5, reconnect=True)`) | `web_actions` tablosunda `status='pending'` ve `action_type='summon_form'` eylemlerini çeker; her eylem için payload'dan `form_id`/`target_channel_id` okur, guild/kanal/formu çözer ve tetik embed + view gönderir; işlenen her eylemi `status='completed'` yapar; dönüş: `None` | `__init__` ve `cog_load` tarafından başlatılan zamanlayıcı döngüsü | `Commands/forms.py:589-648` |
| `FormsCog.form_olustur(interaction, form_id, baslik, form_turu, soru_1, hedef_kanal=None, soru_2=None, soru_3=None, soru_4=None, soru_5=None, hedef_roller=None, yayin_kanali=None)` (async, slash komut) | Soruları toplar; aynı `form_id` varlığını, tür 2 için rol ID listesini (en fazla 5), tür 1/2 için hedef kanalı, tür 4 için yayın kanalını doğrular; `custom_forms`/`form_questions`/`form_roles` satırlarını yazar; türler 1 ve 4 için `bot.add_view(FormTriggerViewButton(...))` kaydeder; ephemeral onay gönderir; dönüş: `None` | `/form_olustur` slash komutu | `Commands/forms.py:650-730` |
| `FormsCog.form_id_autocompletion(interaction, current: str) -> list[Choice[str]]` (async) | DM'de boş liste; guild'in formlarını çeker; `"{form_id} - {title}"` metni `current` ile eşleşenleri (büyük/küçük harf duyarsız) 100 karaktere kırparak `Choice` listesine çevirir; en fazla 25 öğe döner | `form_sil` ve `form_mesaji_gonder` komutlarının `@app_commands.autocomplete(form_id=...)` kancası | `Commands/forms.py:732-743`, `Commands/forms.py:747`, `Commands/forms.py:765` |
| `FormsCog.form_sil(interaction, form_id: str)` (async, slash komut) | Form yoksa ephemeral hata; varsa yalnızca `custom_forms` satırını siler ve ephemeral onay gönderir; dönüş: `None` | `/form_sil` slash komutu | `Commands/forms.py:745-761` |
| `FormsCog.form_mesaji_gonder(interaction, form_id: str)` (async, slash komut) | Formu ve soruları çeker; tür 2 için rolleri çözer (geçerli rol yoksa ephemeral hata); türüne göre `FormTriggerViewSelect`/`FormTriggerViewButton` kurar; etkileşimin bulunduğu kanal forum ise thread oluşturur, değilse kanala embed+view gönderir; ephemeral onay gönderir; dönüş: `None` | `/form_mesaji_gonder` slash komutu | `Commands/forms.py:763-812` |
| `setup(bot)` (async) | `await bot.add_cog(FormsCog(bot))` yapar; dönüş: `None` | discord.py extension yükleyici | `Commands/forms.py:814-815` |

#### Her komut: adı / kullanımı / akışı / parametreler / permissions / DB

| Komut | Kullanım | Akış | Parametreler | Permissions | DB |
|---|---|---|---|---|---|
| `form` (grup, `basvuru`/`app` alias, alt komutsuz) | `{prefix}form` (`Commands/forms.py:570-573`) | `FormSetupView` gecikmeli import edilir; kurulum embed'i + view aynı kanala gönderilir (`Commands/forms.py:574-580`) | Yalnızca `ctx` (`Commands/forms.py:572`) | `@kumiho_check(default_access="owner")` (`Commands/forms.py:571`) | DB okuma/yazma yok (`Commands/forms.py:572-580`) |
| `form_olustur` | `/form_olustur` (`Commands/forms.py:650`) | Sorular toplanır; mevcut `form_id` reddedilir; tür doğrulamaları yapılır; üç tabloya yazılır; tür 1/4 için kalıcı view kaydedilir; ephemeral onay gönderilir (`Commands/forms.py:673-730`) | `form_id: str`, `baslik: str`, `form_turu: Choice[int]` yalnızca 1/2/4 değerleriyle, `soru_1: str` zorunlu, `hedef_kanal: TextChannel = None`, `soru_2`..`soru_5: str = None`, `hedef_roller: str = None`, `yayin_kanali: TextChannel = None` (`Commands/forms.py:652-671`) | `@kumiho_app_check("owner")` (`Commands/forms.py:651`) | `custom_forms` SELECT+INSERT (`Commands/forms.py:679`, `Commands/forms.py:707-710`); `form_questions` `executemany` INSERT (`Commands/forms.py:713-714`); `form_roles` `executemany` INSERT yalnız tür 2 (`Commands/forms.py:717-719`) |
| `form_sil` | `/form_sil <form_id>` docstring'i bu kullanımı yazar (`Commands/forms.py:753`) | Varlık kontrolü; yalnızca `custom_forms` satırı silinir; ephemeral onay gönderilir (`Commands/forms.py:756-761`) | `form_id: str` (autocomplete ile) (`Commands/forms.py:747-748`) | `@kumiho_app_check("owner")` (`Commands/forms.py:746`); docstring ayrıca "Server Owner or Administrator" yazar ancak bu dosyada görünen dekoratör argümanı yalnızca `"owner"`dır (`Commands/forms.py:749-755`) | `custom_forms` SELECT + DELETE (`Commands/forms.py:756-760`) |
| `form_mesaji_gonder` | `/form_mesaji_gonder <form_id>` docstring'i bu kullanımı yazar (`Commands/forms.py:771`) | Form+soru çekilir; tür 2 ise roller çözümlenir, geçerli rol yoksa gönderilmeden ephemeral hata; uygun View ile tetik mesajı etkileşim kanalına (ya da forumda thread'e) gönderilir; ephemeral onay (`Commands/forms.py:774-812`) | `form_id: str` (autocomplete ile) (`Commands/forms.py:765-766`) | `@kumiho_app_check("owner")` (`Commands/forms.py:764`); docstring ayrıca "Server Owner or Administrator" yazar ancak dekoratör argümanı yalnızca `"owner"`dır (`Commands/forms.py:767-773`) | `custom_forms` SELECT (`Commands/forms.py:774-777`); `form_questions` SELECT (`Commands/forms.py:785`); `form_roles` SELECT yalnız tür 2 (`Commands/forms.py:795`) |

- `kumiho_check` ve `kumiho_app_check` bu dosyada `core.checks`ten import edilir ve tanımları bu dosyada yoktur; bu dosyadan yalnızca her komutta `"owner"` argümanıyla (form grubunda `default_access="owner"` olarak) uygulandıkları görülür (`Commands/forms.py:2`, `Commands/forms.py:571`, `Commands/forms.py:651`, `Commands/forms.py:746`, `Commands/forms.py:764`).
- `form_olustur` içinde fonksiyon içi ek bir Discord yetki denetimi yoktur; denetim yalnızca yukarıdaki dekoratörlerden okunur (`Commands/forms.py:650-730`).
- `form_olustur`'da `baslik` değeri 45 karaktere kırpılarak hem DB'ye hem yerel `form_data` sözlüğüne yazılır; soru metinleri için uzunluk doğrulaması yoktur (`Commands/forms.py:709`, `Commands/forms.py:713-714`, `Commands/forms.py:723-725`).
- `form_olustur` tür 2 için `hedef_roller` içinden tüm rakam dizilerini regex ile çıkarır, varlık denetimi ve tekilleştirme yapmaz, 5'ten fazlaysa reddeder (`Commands/forms.py:686-694`).

#### Form oluşturma akışı

1. Kullanıcı `/form_olustur` komutunu çağırır; `form_turu` yalnızca `1`, `2` veya `4` olabilir (`Commands/forms.py:650-671`).
2. Komut, boş olmayan `soru_2`..`soru_5` değerlerini soru listesine ekler (`Commands/forms.py:673-677`).
3. Aynı `form_id` ve guild ile kayıt varsa ephemeral hata ile dönülür (`Commands/forms.py:679-681`).
4. Tür 2 ise `hedef_roller` zorunludur, içinden rol ID'leri çıkarılır ve en fazla 5 ID kabul edilir (`Commands/forms.py:686-694`).
5. Tür 1 veya 2 ise `hedef_kanal` zorunludur; tür 4 ise `yayin_kanali` zorunludur ve `action_target` olarak yayın kanalının ID'si saklanır (`Commands/forms.py:696-702`).
6. `hedef_kanal` yoksa `channel_id` değeri `"0"` olarak yazılır (tür 4'te log kanalı yok anlamına gelir) (`Commands/forms.py:704`).
7. `custom_forms` satırı, ardından `form_questions` satırları, tür 2 ise `form_roles` satırları yazılır (`Commands/forms.py:707-719`).
8. Tür 1 ve 4 için `bot.add_view(FormTriggerViewButton(...))` ile tetik butonu kalıcı olarak kaydedilir; tür 2 için bu çağrı yapılmaz, seçim menüsü `DynamicItem` şablonu üzerinden yeniden kurulur (`Commands/forms.py:721-728`, `Commands/forms.py:438`, `Commands/forms.py:456-477`).
9. Kullanıcıya formu göndermek için `/form_mesaji_gonder` kullanması söylenir (`Commands/forms.py:730`).

#### Tetik mesajı gönderme akışı (komut ve web eylemi)

1. `/form_mesaji_gonder <form_id>` formu ve soruları DB'den çeker; form yoksa ephemeral hata ile döner (`Commands/forms.py:774-781`).
2. Tür 2 ise `form_roles` satırları guild rollerine çözülür; geçerli rol kalmadıysa mesaj gönderilmeden ephemeral hata (`Commands/forms.py:794-803`).
3. Tür 2'de `FormTriggerViewSelect`, diğer türlerde `FormTriggerViewButton` kurulur (`Commands/forms.py:788-806`).
4. Etkileşim kanalı `ForumChannel` ise başlık adıyla thread oluşturulur, değilse kanala embed+view gönderilir ve command ephemeral onay ile biter (`Commands/forms.py:808-812`).
5. Web panelinden gelen tetikleme ayrı bir yoldur: `web_actions_loop` her 5 saniyede `status='pending'` ve `action_type='summon_form'` eylemlerini çeker (`Commands/forms.py:589-593`).
6. Eylem payload'ından `form_id` ve `target_channel_id` okunur, guild ve kanal çözülür; guild veya kanal yoksa eylem atlanır (`Commands/forms.py:598-608`).
7. Form bulunursa sorular çekilir, tür 2 ise roller çözülür (rol yoksa kanala uyarı mesajı gider), uygun View kurulur ve kanal forum ise thread, değilse mesaj gönderilir (`Commands/forms.py:610-641`).
8. İşlenen her eylem, başarılı olsa da olmasa da `finally` bloğunda `status='completed'` yapılır (`Commands/forms.py:644-646`).

#### Form doldurma akışı (tetikten modala)

1. Normal türde (1) ve rol seçimli olmayan diğer türlerde kullanıcı "Formu Doldur" butonuna tıklar; `DynamicFormTriggerButton.callback` doğrudan `DynamicFormModal` açar (`Commands/forms.py:511-521`, `Commands/forms.py:541-543`).
2. İtiraf türünde (4) butonun etiketi "İtiraf Et" olur ve tıklama önce `PublishModeView` ile ephemeral yayın-zamanı seçimi sorar (`Commands/forms.py:517-521`, `Commands/forms.py:538-540`).
3. Yayın-zamanı butonları `DynamicFormModal`'ı sırasıyla `publish_mode="now"`, `"offline"` veya `"random"` ile açar (`Commands/forms.py:492-505`).
4. Rol seçimli türde (2) kullanıcı önce `DynamicFormRoleSelect` menüsünden rol seçer; `callback` seçimi `selected_role_id` olarak `DynamicFormModal`'a geçirir (`Commands/forms.py:479-482`).
5. `DynamicFormModal.__init__` her soru için paragraf stilli, zorunlu, `max_length=1000` bir `TextInput` oluşturur; soru etiketi 45 karaktere kırpılır (`Commands/forms.py:268-277`).
6. Kalıcı buton/seçim öğeleri bot yeniden başlatıldığında `from_custom_id` ile DB'den yeniden kurulur; form yoksa veya (tür 2'de) geçerli rol kalmadıysa `None` döner (`Commands/forms.py:456-477`, `Commands/forms.py:523-535`).

#### Form gönderme ve okuma akışı (`DynamicFormModal.on_submit`)

1. Gönderimde kullanıcı başına 20 saniyelik cooldown denetlenir; süre dolmadıysa kalan saniye ephemeral mesajla bildirilir ve `_form_cooldowns[user_id]` yalnızca cooldown geçildiyse güncellenir (`Commands/forms.py:279-288`).
2. Log hedef kanalı `form_data["channel_id"]` üzerinden çözülür; yanıt embed'inin description'ına gönderen mention+ID ve seçilmiş rol (varsa) yazılır, her soru-cevap bir embed alanı olur, footer'a `Form ID: ... • tarih` yazılır (`Commands/forms.py:290-310`).
3. Soru-cevap metni `answers_text` olarak düz metne de dökülür ve tür etiketine göre `log_text` kurulur (`Commands/forms.py:315-329`).
4. Tür 4 ve `auto_approve == 1` ise kullanıcıya; moda göre "çevrimdışı bekliyor", "rastgele zaman bekliyor" veya "otomatik onaylandı ve paylaşıldı" ephemeral yanıtı verilir (`Commands/forms.py:331-343`).
5. Tür 4 oto-onayında yayın kanalı varsa: mod `now` ise yayın embed'i "İtiraf Et" butonuyla hemen gönderilir; değilse embed JSON'a çevrilip `pending_offline_forms` tablosuna yazılır, `random` modda `publish_at` 60-3600 saniye sonraya hesaplanır (`Commands/forms.py:345-379`).
6. Tür 4 oto-onayında log kanalı varsa `AdminReviewView` eklenmeden, yalnızca otomasyon logu mesajı gönderilir (`Commands/forms.py:381-382`).
7. Tür 2 ve `auto_approve == 1` ise seçilmiş rol kullanıcıya verilmeye çalışılır; başarıda kullanıcıya rol onayı ve log kanalına log, hatada kırmızı hata embed'i ve hata logu gönderilir (`Commands/forms.py:383-406`).
8. Tür 2 oto-onay akışında rol seçilmemişse veya rol sunucuda bulunamıyorsa kullanıcıya ephemeral bilgi ve (varsa) log kanalına hata logu gider (`Commands/forms.py:407-412`).
9. Diğer durumlarda (manuel onay) kullanıcıya "admin onayı bekliyor" ephemeral yanıtı verilir ve log kanalı varsa yanıt embed'i `AdminReviewView` ile gönderilir (`Commands/forms.py:413-420`).
10. Son olarak `hasattr(self.bot, "db")` ise tüm türlerde `log_db_event(event_type="app_create", details={username: <kullanıcı ID>, text: log_text})` yazılır (`Commands/forms.py:422-433`).
11. Bu dosyada gönderilmiş yanıtları listeleyen/sorgulayan bir komut yoktur; okuma, log kanalındaki embed mesajı ve `log_db_event` metni üzerinden yapılır, ayrıca admin inceleme durumu o embed'in description/footer metni geri ayrıştırılarak okunur (`Commands/forms.py:229-254`).

#### Admin inceleme akışı (View/Modal/callback'ler)

1. Manuel onay dalında log kanalına `AdminReviewView(bot=self.bot)` ile embed gönderilir; View `timeout=None` olduğundan kalıcıdır (`Commands/forms.py:124-127`, `Commands/forms.py:418-420`).
2. "Onayla"/"Reddet" butonları `_check_permissions` ile yetki denetler: guild `administrator` izni veya `form_admin_roles` tablosundaki tek rol yeterlidir (`Commands/forms.py:129-137`, `Commands/forms.py:141-149`, `Commands/forms.py:153-161`).
3. Butonlar `_parse_state` ile embed'den başvurana ID'si, form ID'si, seçilmiş rol ve yayın modunu geri çözer; bu değerler yanıt embed'inin yazıldığı biçimden regex ile okunur (`Commands/forms.py:229-254`, `Commands/forms.py:297-310`).
4. Onay/red `ReasonModal` açar; modalda opsiyonel sebep alanı vardır (`Commands/forms.py:27-33`, `Commands/forms.py:148-149`, `Commands/forms.py:160-161`).
5. `ReasonModal.on_submit` onayı yeşil, reddi kırmızı işaretler; onayda tür 2 ise rol vermeyi, tür 4 ise `action_target` kanalına itiraf yayınını dener; her hâlde embed'e `Karar` ve `Sebep` alanları ekler ve mesajı butonlar olmadan düzenler (`Commands/forms.py:35-98`).
6. Karar sonrası başvurana sebep içeren DM gönderilmesi denenir; `Forbidden` yutulur (`Commands/forms.py:100-107`).
7. "🎫 Ticket Aç" butonu aynı yetki denetiminden sonra `TICKETLAR` kategorisi altında başvuran ve tıklayan için izinli kanal açar, sayaç değeri `ticket_settings`'ten okunup artırılır, kanal mesajında orijinal embed yeniden kullanılır ve buton devre dışı bırakılır (`Commands/forms.py:163-219`).
8. Ticket kanalı mesajında mümkünse `Commands.tickets.TicketCloseView` eklenir; cog bulunamazsa veya import `ImportError` verirse view `None` kalır (`Commands/forms.py:205-212`).
9. "⚙️ Ayarlar" butonu yalnızca guild `administrator` kullanıcıya `FormAdminSettingsView` ephemeral mesajı gönderir; rol seçim callback'i `form_admin_roles` satırını yazar (`Commands/forms.py:221-227`, `Commands/forms.py:115-120`).

#### Hata yolları

| Durum | Davranış | Ref |
|---|---|---|
| `form_olustur`'da aynı `form_id` zaten varsa | Ephemeral hata, yazma yapılmaz | `Commands/forms.py:679-681` |
| Tür 2'de `hedef_roller` boş/rakamsız/5'ten fazla | Ephemeral hata ile reddedilir | `Commands/forms.py:686-694` |
| Tür 1/2'de `hedef_kanal` yok; tür 4'te `yayin_kanali` yok | Ephemeral hata ile reddedilir | `Commands/forms.py:696-702` |
| `form_sil` / `form_mesaji_gonder`'da form yoksa | Ephemeral "bulunamadı" hatası | `Commands/forms.py:756-758`, `Commands/forms.py:779-780` |
| Tür 2 tetik mesajında DB'deki roller sunucuda yoksa | Komut yolunda ephemeral hata; web yolunda kanala uyarı mesajı | `Commands/forms.py:794-803`, `Commands/forms.py:624-632` |
| Kullanıcı 20 saniye içinde tekrar form gönderirse | Ephemeral cooldown mesajı, gönderim işlenmez | `Commands/forms.py:284-286` |
| Tür 2 oto-onayında rol verilemezse | Embed'e hata alanı, kullanıcıya kırmızı hata embed'i, log kanalına hata logu | `Commands/forms.py:400-406` |
| Tür 2 oto-onayında rol seçilmemiş / rol sunucuda yok | Ephemeral bilgi ve (varsa) hata logu; rol verilmez | `Commands/forms.py:407-412` |
| Manuel onayda log kanalı çözümlenemezse | Kullanıcıya "onay bekliyor" denir ancak `AdminReviewView` mesajı hiçbir kanala gönderilmez; yalnızca `log_db_event` yazılır | `Commands/forms.py:413-433` |
| Admin butonlarında yetki yoksa | Ephemeral ret mesajı | `Commands/forms.py:141-142`, `Commands/forms.py:153-154`, `Commands/forms.py:165-166` |
| Admin butonlarında `form_data` bulunamazsa | Ephemeral "veritabanında bulunamadı" (ayrıca bkz. riskler: 3-tuple dönüşü 4'lü unpack ile çakışır) | `Commands/forms.py:144-146`, `Commands/forms.py:239-241` |
| Ticket açmada başvuran sunucudan ayrılmışsa | Ephemeral followup hata | `Commands/forms.py:172-175` |
| Ticket açmada kategori/kanal oluşturulamazsa | Ephemeral followup hata; sayaç çoktan artırılmış olabilir | `Commands/forms.py:177-182`, `Commands/forms.py:190-198`, `Commands/forms.py:218-219` |
| Onayda rol verme / itiraf yayınlama başarısızsa | Embed'e `Sistem` hata alanı yazılır ancak karar DM'i yine de "onaylandı" başlığıyla gider | `Commands/forms.py:54-58`, `Commands/forms.py:83-87`, `Commands/forms.py:100-107` |
| Başvurana DM gönderilemezse (`Forbidden`) | Sessizce yutulur | `Commands/forms.py:104-107` |
| Web eyleminde guild/kanal yoksa veya form bulunamazsa | Eylem atlanır ya da sessizce geçilir; sonunda `completed` işaretlenir | `Commands/forms.py:602-611`, `Commands/forms.py:644-646` |
| Web eylemi işlenirken beklenmedik hata | Hata `print` ile yazılır ve eylem yine `completed` işaretlenir | `Commands/forms.py:642-646` |
| Web döngüsünün tamamında hata | Dış `except` hatayı yutar (`pass`); döngü 5 saniye sonra yeniden dener | `Commands/forms.py:647-648` |
| `DynamicItem.from_custom_id` form/rol bulamazsa | `None` döner; bu dosyada kullanıcıya geri bildirim yolu yoktur | `Commands/forms.py:461-462`, `Commands/forms.py:474-475`, `Commands/forms.py:528-529` |

#### Riskler

- **Onay modalı imza uyumsuzluğu:** `AdminReviewView.approve_button`, `ReasonModal`'a `publish_mode=publish_mode` argümanıyla kurmaya çalışır; ancak `ReasonModal.__init__` bu parametreyi tanımlamaz, dolayısıyla onay butonu modalı açarken `TypeError` üretmesi beklenir (`Commands/forms.py:18`, `Commands/forms.py:148`).
- **`_parse_state` dönüş uzunluğu uyumsuzluğu:** Form satırı bulunamadığında `_parse_state` 3 elemanlı tuple dönerken üç buton callback'i de 4 elemanlı unpack yapar; "form bulunamadı" yolu ephemeral mesaja ulaşmadan `ValueError` üretir (`Commands/forms.py:144`, `Commands/forms.py:156`, `Commands/forms.py:168`, `Commands/forms.py:241`, `Commands/forms.py:254`).
- **Embed metnine bağımlı durum aktarımı:** Başvurana, form ID'si, rol ve yayın modu DB yanıt kaydından değil mesaj embed'inin description/footer metninden regex ile geri okunur; embed düzenlenirse veya metin biçimi değişirse durum yanlış çözümlenir (`Commands/forms.py:229-254`).
- **`form_sil` yetim kayıtlar bırakır:** Silme yalnızca `custom_forms` satırını etkiler; `form_questions`, `form_roles` ve `pending_offline_forms` kayıtları ile kanallardaki eski tetik mesajları temizlenmez ve bu mesajların öğeleri yeniden kurulumda `None` döner (`Commands/forms.py:760-761`, `Commands/forms.py:461-475`, `Commands/forms.py:528-529`).
- **`form_id` biçimi doğrulanmaz:** Oluşturmada yalnızca benzersizlik denetlenir; ancak kalıcı öğe şablonları `trigger_btn_` ve `select_form_` sonrası yalnızca `[a-zA-Z0-9_-]` kabul eder, bu karakterler dışındaki ID'li formların butonları yeniden kurulamaz (`Commands/forms.py:438`, `Commands/forms.py:511`, `Commands/forms.py:679-681`).
- **Web eylemi kaybı:** `web_actions_loop`, hata ve atlama hâllerinde bile eylemi `completed` işaretler; başarısız tetikleme yeniden denenmez (`Commands/forms.py:642-646`).
- **Web eylemi döngü kırılması:** `action_id` ataması iç `try` dışında yapılır; bu alanda hata olursa dış `except` tüm partiyi yutar ve sonraki bekleyen eylemler o turda işlenmez (`Commands/forms.py:593-597`, `Commands/forms.py:647-648`).
- **Sayaç yarışı ve boşluk:** Ticket numarası oku-artır-yaz biçimine dayanır ve kanal oluşturma başarısız olsa bile artırılmış sayaç geri alınmaz; numara atlamaları oluşur (`Commands/forms.py:190-201`, `Commands/forms.py:218-219`).
- **Cooldown bellek içi ve guild'ler arası:** `_form_cooldowns` süreç içinde tutulur, bot yeniden başlayınca sıfırlanır ve guild ayrımı yapmaz; ayrıca yalnızca gönderimde denetlenir, modal açma denetlenmez (`Commands/forms.py:11`, `Commands/forms.py:279-288`).
- **Tür 4 oto-onay yanıt sırası:** Kullanıcıya yayın onayı, yayın kanalının varlığı denetlenmeden önce gönderilir; yayın kanalı yoksa kullanıcı yayınlanmış sanır (`Commands/forms.py:332-366`).
- **Tür 4 `now` yayınında korumasız gönderim:** Oto-onay dalındaki `publish_channel.send` çağrısı `try` içinde değildir; hata olursa hedef log ve `log_db_event` yazımı atlanabilir (`Commands/forms.py:359-366`, `Commands/forms.py:381-382`, `Commands/forms.py:422-433`).
- **Soru sayısı/length doğrulaması yokluğu:** `form_olustur` en fazla 5 soru parametresine sahipken modal, DB'den gelen tüm soruları (0 dahil) öğeye çevirmeye çalışır ve soru metinleri kırpılmadan embed alanı adı yapılır (`Commands/forms.py:657-677`, `Commands/forms.py:268-277`, `Commands/forms.py:304-307`).
- **Ayarlar seçiminde yetki tekrarı yok:** `FormAdminSettingsView.select_role`, tıklayanın hâlâ `administrator` olduğunu yeniden denetlemez; denetim yalnızca ayarlar butonunda yapılmıştır ve View 300 saniye timeout'a sahiptir (`Commands/forms.py:111-120`, `Commands/forms.py:221-227`).
- **Zamanlanmış yayın bu dosyada tamamlanmaz:** `offline` ve `random` modları yalnızca `pending_offline_forms` tablosuna yazar; bu dosyada zamanlama/abonelik yayınlayıcısı yoktur, yayın sorumluluğu dosya dışındadır (`Commands/forms.py:332-379`).
- **`auto_approve` bu dosyadan kontrol edilemez:** Okunan `auto_approve` değeri hiçbir komutta yazılmaz; değer şemanın varsayılanına (ve DB tipine) bağımlıdır, karşılaştırma tam olarak `== 1` ile yapılır (`Commands/forms.py:331`, `Commands/forms.py:383`, `Commands/forms.py:707-710`).
- **Başlangıç döngüsü hazırlık beklemez:** `FormsCog.__init__` ve `cog_load` döngüyü başlatır ancak bu dosyada `wait_until_ready` bekleyen bir `before_loop` yoktur; guild/kanal çözümlenemeyen ilk tur eylemleri `completed` işaretlenerek kaybedilebilir (`Commands/forms.py:563-567`, `Commands/forms.py:582-587`, `Commands/forms.py:589-608`, `Commands/forms.py:644-646`).

---

### Özel Ses Odaları — `Commands/private_voice.py`

> Kapsam: Bu parça yalnızca `Commands/private_voice.py` dosyasını belgeler. Satır referansları `Commands/private_voice.py:<satır>` biçimindedir. Dosya dışındaki `bot.db` şeması/`fetchone`/`fetchall`/`execute`/`log_db_event` uygulaması, `core.checks.kumiho_check` tanımı, bot prefix'i ve `Commands.administration.setup.VoiceSetupView` bu dosyada tanımlı değildir; bu parçada o davranışlar hakkında çıkarım yapılmaz (`Commands/private_voice.py:6`, `Commands/private_voice.py:452`, `Commands/private_voice.py:484`, `Commands/private_voice.py:529`).

#### Mimari rol

- Bu modül bir `commands.Cog` olan `PrivateVoice` ile Discord ses kanalı hub'ına giren üyeye özel oda açma, oda panelinden yönetme, log kanalına "master embed" zaman çizelgesi yazma ve boş odaları temizleme görevlerini üstlenir (`Commands/private_voice.py:334`, `Commands/private_voice.py:598-667`, `Commands/private_voice.py:709-734`).
- Dosyada 10 sınıf vardır: `AdminActionView`, `AdminVoicePanelView`, `RenameModal`, `LimitModal`, `MemberKickSelect`, `MemberTransferSelect`, `WhitelistSelect`, `BanlistSelect`, `PrivateVoiceView` ve `PrivateVoice(commands.Cog)` (`Commands/private_voice.py:15`, `Commands/private_voice.py:30`, `Commands/private_voice.py:66`, `Commands/private_voice.py:104`, `Commands/private_voice.py:135`, `Commands/private_voice.py:150`, `Commands/private_voice.py:171`, `Commands/private_voice.py:186`, `Commands/private_voice.py:211`, `Commands/private_voice.py:334`).
- Dosyada 36 fonksiyon/metot tanımı vardır (10 `__init__` dahil); aşağıda hepsi kapsanmıştır (`Commands/private_voice.py:16`, `Commands/private_voice.py:21`, `Commands/private_voice.py:31`, `Commands/private_voice.py:35`, `Commands/private_voice.py:75`, `Commands/private_voice.py:113`, `Commands/private_voice.py:136`, `Commands/private_voice.py:141`, `Commands/private_voice.py:151`, `Commands/private_voice.py:155`, `Commands/private_voice.py:172`, `Commands/private_voice.py:175`, `Commands/private_voice.py:187`, `Commands/private_voice.py:190`, `Commands/private_voice.py:212`, `Commands/private_voice.py:217`, `Commands/private_voice.py:225`, `Commands/private_voice.py:257`, `Commands/private_voice.py:289`, `Commands/private_voice.py:293`, `Commands/private_voice.py:297`, `Commands/private_voice.py:314`, `Commands/private_voice.py:324`, `Commands/private_voice.py:338`, `Commands/private_voice.py:346`, `Commands/private_voice.py:349`, `Commands/private_voice.py:352`, `Commands/private_voice.py:361`, `Commands/private_voice.py:397`, `Commands/private_voice.py:445`, `Commands/private_voice.py:450`, `Commands/private_voice.py:460`, `Commands/private_voice.py:486`, `Commands/private_voice.py:522`, `Commands/private_voice.py:532`, `Commands/private_voice.py:771`).
- Modülün yükleme noktası `setup(bot)` fonksiyonudur ve `PrivateVoice(bot)` cog'unu ekler (`Commands/private_voice.py:771-772`).
- `PrivateVoice` cog'unun kategori adı ve emojisi sınıf niteliklerinde `Özel Ses Odaları` / `🎙️` olarak verilir ve `__init__` içinde aynı değerlerle tekrar atanır (`Commands/private_voice.py:334-340`).
- `PrivateVoice.__init__` temizlik döngüsünü hemen başlatır ve üyeye özgü oda oluşum kilidi kümesini kurar; `cog_load` boştur, `cog_unload` döngüyü iptal eder (`Commands/private_voice.py:338-350`).
- Tüm DB erişimi bu dosyada `bot.db` / `self.bot.db` / `interaction.client.db` üzerinden yapılır; `fetchone`, `fetchall`, `execute` ve `log_db_event` çağrıları bu yollarla görülür (`Commands/private_voice.py:39`, `Commands/private_voice.py:94`, `Commands/private_voice.py:353`, `Commands/private_voice.py:368`, `Commands/private_voice.py:401`, `Commands/private_voice.py:422`).
- Modül düzeyi durum: `_rename_history`, kanal ID'sine göre `time.monotonic()` zaman damgalarını tutan rename cooldown sözlüğüdür (`Commands/private_voice.py:12-13`); dosya logger'ı `Commands.private_voice` adıyla kurulur (`Commands/private_voice.py:8`).
- Bu dosyada kalıcı View'ların `bot.add_view(...)` ile yeniden kaydına dair çağrı yoktur; tek kayıt `bot.add_cog(PrivateVoice(bot))` satırındadır (`Commands/private_voice.py:771-772`). View'lar `timeout=None` ile kurulsa da (`Commands/private_voice.py:17`, `Commands/private_voice.py:32`, `Commands/private_voice.py:213`) yeniden kayıt bu dosyadan görünmez.

#### DB tabloları ve başvurulan sütunlar

Şema bu dosyada tanımlanmaz; aşağıdaki sütunlar yalnızca bu dosyadaki SQL cümlelerinden ve satır erişimlerinden okunur:

| Tablo | Sütunlar (dosyadan okunan) | Referans |
|---|---|---|
| `private_voice_rooms` | `channel_id`, `owner_id`, `log_message_id`, `live_data` | `Commands/private_voice.py:39`, `Commands/private_voice.py:160`, `Commands/private_voice.py:218`, `Commands/private_voice.py:371`, `Commands/private_voice.py:401`, `Commands/private_voice.py:484`, `Commands/private_voice.py:535`, `Commands/private_voice.py:549`, `Commands/private_voice.py:586`, `Commands/private_voice.py:607`, `Commands/private_voice.py:669`, `Commands/private_voice.py:689`, `Commands/private_voice.py:706` |
| `private_voice_settings` | `user_id`, `room_name`, `user_limit`, `bitrate`, `is_locked`, `is_hidden` | `Commands/private_voice.py:94`, `Commands/private_voice.py:124`, `Commands/private_voice.py:244`, `Commands/private_voice.py:276`, `Commands/private_voice.py:309`, `Commands/private_voice.py:622`, `Commands/private_voice.py:631-635` |
| `private_voice_hubs` | `guild_id`, `category_id`, `hub_id` | `Commands/private_voice.py:422`, `Commands/private_voice.py:592-597` |
| `log_settings` | `guild_id`, `oda_channel`, `oda_create_on`, `oda_delete_on`, `oda_update_on` | `Commands/private_voice.py:353`, `Commands/private_voice.py:368`, `Commands/private_voice.py:529`, `Commands/private_voice.py:576` |

- `private_voice_settings` satırları kullanıcı bazlıdır: rename `room_name`, limit `user_limit`, kilit `is_locked`, gizlilik `is_hidden` ve bitrate `bitrate` sütunlarını ayrı ayrı `ON CONFLICT(user_id) DO UPDATE` ile upsert eder (`Commands/private_voice.py:94`, `Commands/private_voice.py:124`, `Commands/private_voice.py:244`, `Commands/private_voice.py:276`, `Commands/private_voice.py:309`).
- Oda oluşturulurken bu ayar satırı `SELECT *` ile okunur; sözlük değilse sütunlar konuma göre çözülür: `room_name` indeks 1, `user_limit` indeks 2, `bitrate` indeks 3, `is_locked` indeks 4, `is_hidden` indeks 5 (`Commands/private_voice.py:622`, `Commands/private_voice.py:631-635`).
- `log_settings` okuması `get_log_settings` içinden yapılır; `oda_delete_on` bu dosyada yalnızca SELECT listesinde görülür, oda silme dalı `log_db_event(..., "oda_delete", "oda_delete_on", ...)` anahtarını geçirir (`Commands/private_voice.py:353`, `Commands/private_voice.py:576`).
- `private_voice_rooms.live_data` yalnızca `update_live_data` içinden JSON olarak yazılır; bu dosyada bu fonksiyonun çağıranı yoktur (`Commands/private_voice.py:460-484`).

#### Her sınıf/fonksiyon: ne yapar, kim çağırır, parametreler/dönüş

"Kim çağırır" sütununda yalnızca bu dosyada görünen çağıranlar listelenir; discord.py yaşam döngüsüne ait çağıranlar bu dosyada açıkça görünmez.

| Fonksiyon | Ne yapar / parametreler / dönüş | Kim çağırır | Ref |
|---|---|---|---|
| `AdminActionView.__init__(channel_id: int)` | `timeout=None` ile View kurar; `self.channel_id` saklar | `AdminVoicePanelView.open_panel` (`AdminActionView(channel.id)`) | `Commands/private_voice.py:15-18`, `Commands/private_voice.py:63-64` |
| `AdminActionView.force_delete(interaction, button)` (async, button callback) | `ephemeral=True` defer yapar; `guild.get_channel(self.channel_id)` bulursa kanalı reason ile siler ve followup onay gönderir, bulamazsa "zaten silinmiş" gönderir; fonksiyon içinde ayrıca kullanıcı yetki denetimi yoktur | "Odayı Zorla Sil" butonu (bu dosyada `custom_id` verilmez) | `Commands/private_voice.py:20-28` |
| `AdminVoicePanelView.__init__()` | `timeout=None` ile View kurar | Oda oluşturmada master embed (`AdminVoicePanelView()`) ve `append_master_embed_timeline` | `Commands/private_voice.py:30-32`, `Commands/private_voice.py:513`, `Commands/private_voice.py:688` |
| `AdminVoicePanelView.open_panel(interaction, button)` (async, button callback) | `manage_channels` yoksa ephemeral reddeder; `log_message_id = interaction.message.id` ile oda satırını çeker, yoksa DB hatası gönderir; kanal yoksa mevcut değil mesajı gönderir; üyelerin video/stream/mute/deaf durumlarını ve kanal kişi limiti/bitrate değerlerini embed'e yazar; ephemeral analiz mesajına `AdminActionView(channel.id)` ekler | "📊 Oda Durumunu Çek" butonu (`custom_id="admin_voice_panel_btn"`) | `Commands/private_voice.py:34-64` |
| `RenameModal.on_submit(interaction)` (async) | Kanal bazlı 600 saniyelik pencerede en fazla 2 rename kaydı denetler; limit doluysa kalan süreyi ephemeral gönderir; aksi halde kaydı ekler, `interaction.channel.edit(name=...)` yapar, `private_voice_settings.room_name` upsert eder, ephemeral onay gönderir ve cog varsa `log_oda_update` çağırır; `discord.HTTPException` durumunda kaydı geri alıp hata gönderir | Discord modal gönderimi; modal `PrivateVoiceView.rename_room` içinden açılır | `Commands/private_voice.py:75-102`, `Commands/private_voice.py:288-290` |
| `LimitModal.on_submit(interaction)` (async) | Değeri `int` yapıp 0-99 aralığını denetler, geçersizse ephemeral hata gönderir; `defer(ephemeral=True)` sonrası `channel.edit(user_limit=limit)` yapar, `private_voice_settings.user_limit` upsert eder, followup gönderir ve cog varsa `log_oda_update` çağırır; genel hatada 429 ise API limiti mesajı, değilse warning log + genel hata gönderir | Discord modal gönderimi; modal `PrivateVoiceView.limit_room` içinden açılır | `Commands/private_voice.py:113-133`, `Commands/private_voice.py:292-294` |
| `MemberKickSelect.__init__(members)` | Üyelerden ilk 25'i için `SelectOption(label=display_name, value=str(id))` üretir; placeholder ve `custom_id="pv_kick_select"` verir | `PrivateVoiceView.kick_member` | `Commands/private_voice.py:135-138`, `Commands/private_voice.py:313-321` |
| `MemberKickSelect.callback(interaction)` (async) | `self.values[0]` ile üye ID'sini alır; üye guild'de ve etkileşim kanalındaysa `member.move_to(None)` yapıp ephemeral onay gönderir, değilse "odada bulunamadı" gönderir | Seçim menüsü gönderimi | `Commands/private_voice.py:141-148` |
| `MemberTransferSelect.__init__(members)` | Üyelerden ilk 25'i için option üretir; placeholder ve `custom_id="pv_transfer_select"` verir | `PrivateVoiceView.transfer_room` | `Commands/private_voice.py:150-153`, `Commands/private_voice.py:323-331` |
| `MemberTransferSelect.callback(interaction)` (async) | Yeni sahibi `self.values[0]` ile çözer; önce DB'de `owner_id` günceller; eski sahibin kanal overwrite'ından `connect` ve `view_channel` alanlarını `None` yapıp izinleri uygular; yeni sahip varsa ona `connect=True, view_channel=True` verir; ephemeral devir mesajı gönderir | Seçim menüsü gönderimi | `Commands/private_voice.py:155-169` |
| `WhitelistSelect.__init__()` | `UserSelect` kurar: placeholder, `min_values=1`, `max_values=10`, `row=3`, `custom_id="pv_whitelist"` | `PrivateVoiceView.__init__` | `Commands/private_voice.py:171-173`, `Commands/private_voice.py:212-215` |
| `WhitelistSelect.callback(interaction)` (async) | Kanal overwrite'larının kopyasını alır; seçili her kullanıcı için `connect=True, view_channel=True` yazar; tek `channel.edit(overwrites=...)` ile toplu uygular; ephemeral onay gönderir | Kullanıcı seçim menüsü gönderimi | `Commands/private_voice.py:175-184` |
| `BanlistSelect.__init__()` | `UserSelect` kurar: placeholder, `min_values=1`, `max_values=10`, `row=4`, `custom_id="pv_banlist"` | `PrivateVoiceView.__init__` | `Commands/private_voice.py:186-188`, `Commands/private_voice.py:212-215` |
| `BanlistSelect.callback(interaction)` (async) | Kanal overwrite'larının kopyasına seçili her kullanıcı için `connect=False, view_channel=False` yazar; tek `channel.edit(overwrites=...)` yapar; `discord.Member` olup kanaldaki kullanıcıları tek tek `move_to(None)` ile çıkarmaya çalışır ve hataları yutar; ephemeral onay gönderir | Kullanıcı seçim menüsü gönderimi | `Commands/private_voice.py:190-208` |
| `PrivateVoiceView.__init__()` | `timeout=None` ile View kurar; `WhitelistSelect` ve `BanlistSelect` ekler; butonlar decorator ile tanımlanır | Oda oluşturma sonrası kontrol paneli gönderimi | `Commands/private_voice.py:211-215`, `Commands/private_voice.py:710-732` |
| `PrivateVoiceView.interaction_check(interaction) -> bool` (async) | `private_voice_rooms.owner_id` satırını etkileşim kanalıyla çeker; satırdaki sahibi tıklayan kullanıcıysa `True` döner; değilse ephemeral "yönetme yetkiniz yok" gönderip `False` döner | Panel View'ının etkileşim denetimi (dosyada View metodu olarak tanımlı) | `Commands/private_voice.py:217-222` |
| `PrivateVoiceView.lock_room(interaction, button)` (async, button callback) | `defer()` yapar; `@everyone` overwrite'ında `connect == False` ise kilidi açar (`connect=None`, buton danger/"Odayı Kilitle"), değilse kilitler (`connect=False`, buton success/"Kilidi Aç"); kanala uygular, orijinal yanıtı günceller, ephemeral followup gönderir; DB'ye `is_locked` upsert eder ve `log_oda_update` çağırır; hatada 429'a özel mesaj veya genel hata gönderir | "Odayı Kilitle" butonu (`custom_id="pv_lock"`, row 0) | `Commands/private_voice.py:224-254` |
| `PrivateVoiceView.hide_room(interaction, button)` (async, button callback) | `lock_room` ile aynı desende `@everyone` overwrite'ında `view_channel` alanını toggle eder; gizliyse gösterir (`None`, secondary/"Odayı Gizle"), değilse gizler (`False`, success/"Odayı Göster"); DB'ye `is_hidden` upsert eder ve `log_oda_update` çağırır; hatada 429'a özel veya genel hata gönderir | "Odayı Gizle" butonu (`custom_id="pv_hide"`, row 0) | `Commands/private_voice.py:256-286` |
| `PrivateVoiceView.rename_room(interaction, button)` (async, button callback) | Doğrudan `send_modal(RenameModal())` yapar | "İsim Değiştir" butonu (`custom_id="pv_rename"`, row 1) | `Commands/private_voice.py:288-290` |
| `PrivateVoiceView.limit_room(interaction, button)` (async, button callback) | Doğrudan `send_modal(LimitModal())` yapar | "Kişi Limiti" butonu (`custom_id="pv_limit"`, row 1) | `Commands/private_voice.py:292-294` |
| `PrivateVoiceView.bitrate_room(interaction, button)` (async, button callback) | `defer()` yapar; mevcut bitrate'e 32000 ekler, `guild.bitrate_limit` aşılırsa 64000'e sarar; `channel.edit(bitrate=...)` yapar, buton etiketi ve orijinal yanıtı günceller, ephemeral followup gönderir; DB'ye `bitrate` upsert eder ve `log_oda_update` çağırır | "Ses Kalitesi (64kbps)" butonu (`custom_id="pv_bitrate"`, row 1) | `Commands/private_voice.py:296-311` |
| `PrivateVoiceView.kick_member(interaction, button)` (async, button callback) | Kendisi dışındaki kanal üyelerini toplar; yoksa ephemeral "çıkarılacak üye yok" gönderir; varsa geçici `discord.ui.View` içine `MemberKickSelect` ekleyip ephemeral soru gönderir | "Üye Çıkar" butonu (`custom_id="pv_kick"`, row 2) | `Commands/private_voice.py:313-321` |
| `PrivateVoiceView.transfer_room(interaction, button)` (async, button callback) | Kendisi dışındaki kanal üyelerini toplar; yoksa ephemeral "devredecek üye yok" gönderir; varsa geçici View içine `MemberTransferSelect` ekleyip ephemeral soru gönderir | "Odayı Devret" butonu (`custom_id="pv_transfer"`, row 2) | `Commands/private_voice.py:323-331` |
| `PrivateVoice.__init__(bot)` | `category`/`category_emoji` niteliklerini, `self.bot`u atar; `cleanup_empty_rooms.start()` çağırır; `self.creation_locks = set()` kurar | Modül `setup(bot)` | `Commands/private_voice.py:338-343`, `Commands/private_voice.py:771-772` |
| `PrivateVoice.cog_load()` (async) | Boş gövde (`pass`) | discord.py cog yaşam döngüsü | `Commands/private_voice.py:346-347` |
| `PrivateVoice.cog_unload()` | `cleanup_empty_rooms.cancel()` çağırır | discord.py cog yaşam döngüsü | `Commands/private_voice.py:349-350` |
| `PrivateVoice.get_log_settings(guild) -> tuple[TextChannel \| None, dict \| None]` (async) | `log_settings` satırını `guild_id` ile çeker; satır yoksa veya `oda_channel` boşsa `(None, None)` döner; kanalı `guild.get_channel` veya `guild.fetch_channel` ile çözer; `NotFound`/`Forbidden`/`HTTPException` durumunda `(None, None)` döner | `log_oda_update`, `cleanup_empty_rooms`, `append_master_embed_timeline`, `on_voice_state_update` | `Commands/private_voice.py:352-359`, `Commands/private_voice.py:362`, `Commands/private_voice.py:411`, `Commands/private_voice.py:434`, `Commands/private_voice.py:493`, `Commands/private_voice.py:672`, `Commands/private_voice.py:757` |
| `PrivateVoice.log_oda_update(interaction, action: str)` (async) | Önce log ayarlarını çeker; `bot.db.log_db_event(..., "oda_update", "oda_update_on", ...)` yazar; log kanalı ve `oda_update_on` varsa master embed'in 0. alanına zaman damgalı `action` satırı ekleyip son 10 satırı tutarak mesajı düzenler; `NotFound` yutulur, diğer hatalar `log.error` ile yazılır | `RenameModal.on_submit`, `LimitModal.on_submit`, `lock_room`, `hide_room`, `bitrate_room` | `Commands/private_voice.py:361-394`, `Commands/private_voice.py:97`, `Commands/private_voice.py:127`, `Commands/private_voice.py:245-246`, `Commands/private_voice.py:277-278`, `Commands/private_voice.py:310-311` |
| `PrivateVoice.cleanup_empty_rooms()` (async, `@tasks.loop(minutes=5)`) | `bot.db` yoksa döner; DB'deki odaları denetler: kanal varsa ve boşsa siler + satırı siler, kanal yoksa satırı siler; sonra hub kategorilerinde DB'ye kayıtlı olmayan boş yetim kanalları siler; `Forbidden` durumunda log kanalına kritik uyarı gönderir; dış hatayı `log.error` ile yutar | `__init__` içinde `start()` ile başlatılan zamanlayıcı | `Commands/private_voice.py:342`, `Commands/private_voice.py:396-442` |
| `PrivateVoice.before_cleanup()` (async) | `await self.bot.wait_until_ready()` bekler | `cleanup_empty_rooms.before_loop` kancası | `Commands/private_voice.py:444-446` |
| `PrivateVoice.oda_kurulum(ctx)` (async, komut) | `Commands.administration.setup.VoiceSetupView`'i gecikmeli import eder; kurulum açıklama embed'i + `VoiceSetupView(self.bot)` ile `ctx.send` yapar; DB okuma/yazma yoktur | `{prefix}oda-kurulum` veya `{prefix}oda` | `Commands/private_voice.py:448-458` |
| `PrivateVoice.update_live_data(channel_id: int)` (async) | Kanal yoksa döner; `m.voice` durumu olan üyelerin ID/isim/avatar/video/stream/mute/deaf verisini toplar; `user_limit`, `bitrate`, `members` içeren JSON'u `private_voice_rooms.live_data` alanına yazar | Bu dosyada çağıranı yoktur | `Commands/private_voice.py:460-484` |
| `PrivateVoice.append_master_embed_timeline(channel_id: int, action_type: str, text: str)` (async) | Odanın `log_message_id` satırını, kanalı ve log kanalını çözer; `action_type == "settings"` ise 0. alanı, değilse 1. alanı seçer; zaman damgalı `text` satırını ekleyip son 10 satırı tutar; `delete` ise embed rengini kırmızı yapıp View'ı kaldırır, değilse `AdminVoicePanelView` ekler; mesajı düzenler; `NotFound`/`Forbidden`/`HTTPException`/`IndexError` yutulur | `on_voice_state_update` içindeki çıkış, giriş, kamera/yayın ve silme dalları | `Commands/private_voice.py:486-520`, `Commands/private_voice.py:539-544`, `Commands/private_voice.py:556-565`, `Commands/private_voice.py:589` |
| `PrivateVoice.log_participant_event(guild_id: int, user, channel_id: int, action_text: str)` (async) | `username`, `avatar_url`, `text` içeren `db_details` kurar; `bot.db.log_db_event(guild_id, "oda_participant", "oda_update_on", str(user.id), ...)` yazar | `on_voice_state_update` içindeki katılımcı hareket dalları | `Commands/private_voice.py:522-529`, `Commands/private_voice.py:540`, `Commands/private_voice.py:544`, `Commands/private_voice.py:557`, `Commands/private_voice.py:590` |
| `PrivateVoice.on_voice_state_update(member, before, after)` (async, listener) | Aynı kanal içi kamera/yayın değişimini loglar ve döner; çıkışta son kişi çıktıysa odayı siler; giriş/katılımı loglar; hub'a girişte mevcut odaya taşıma veya yeni oda oluşturma akışını çalıştırır; `finally` ile üyelik kilidini kaldırır | discord.py `on_voice_state_update` olayı (`@commands.Cog.listener()`) | `Commands/private_voice.py:531-769` |
| `setup(bot)` (async) | `await bot.add_cog(PrivateVoice(bot))` yapar | discord.py extension yükleyici | `Commands/private_voice.py:771-772` |

##### Modal ve seçim bileşenleri

- `RenameModal` başlığı `Oda İsmini Değiştir` olarak sınıf dekorasyonunda verilir; `name_input` etiketi `Yeni Oda İsmi`, stili kısa metin, placeholder'ı `Örn: Sohbet Odası`, zorunlu ve `max_length=100` olan bir `TextInput`tur (`Commands/private_voice.py:66-73`).
- `RenameModal.on_submit`, aynı kanalda 10 dakika pencerede 2 rename sonrası kalan süreyi dakika/saniye olarak hesaplayıp ephemeral reddeder; pencere dışı kayıtlar her gönderimde filtrelenir (`Commands/private_voice.py:77-91`).
- `LimitModal` başlığı `Oda Kişi Limiti` olarak verilir; `limit_input` etiketi `Kişi Limiti (0-99)`, placeholder'ı `Sınırsız için 0 yazın`, zorunlu ve `max_length=2` olan bir `TextInput`tur (`Commands/private_voice.py:104-111`).
- `MemberKickSelect` ve `MemberTransferSelect` üyeleri ilk 25 ile sınırlar; bu sınır `discord.ui.Select` option üst sınırıyla aynı satırda uygulanır (`Commands/private_voice.py:137`, `Commands/private_voice.py:152`).
- `WhitelistSelect` ve `BanlistSelect` toplu overwrite güncellemesini tek `channel.edit(overwrites=...)` çağrısıyla yapar; yorum satırı bunu rate limit koruması olarak açıklar (`Commands/private_voice.py:175-184`, `Commands/private_voice.py:190-202`).

#### Her komut: adı / kullanımı / akışı / parametreler / permissions / DB

| Komut | Kullanım | Akış | Parametreler | Permissions | DB |
|---|---|---|---|---|---|
| `oda-kurulum` (alias `oda`) | `{prefix}oda-kurulum` veya `{prefix}oda`; docstring gövdesinde kullanım `{prefix}oda` olarak yazar (`Commands/private_voice.py:448-451`) | `VoiceSetupView` gecikmeli import edilir; kurulum embed'i + view ile `ctx.send` yapılır (`Commands/private_voice.py:452-458`) | Yalnızca `ctx` (`Commands/private_voice.py:450`) | `@kumiho_check(default_access="owner")` (`Commands/private_voice.py:449`); `kumiho_check` bu dosyada `core.checks`ten import edilir (`Commands/private_voice.py:6`) | DB okuma/yazma yok (`Commands/private_voice.py:450-458`) |

- Bu dosyada tanımlı tek prefix komutu `oda-kurulum` komutudur; oda yönetimi komutla değil, ses kanalına gönderilen `PrivateVoiceView` buton/seçim/modal etkileşimleriyle yapılır (`Commands/private_voice.py:448-458`, `Commands/private_voice.py:211-331`).
- `oda_kurulum` kurulumun kendisini bu dosyada yapmaz; mesajı `Commands.administration.setup.VoiceSetupView(self.bot)` ile göndermekle sınırlıdır (`Commands/private_voice.py:452-458`).

#### Ses odası oluştur / taşı / kilitle akışı

##### 1. Aynı kanalda kalma dalı

1. `before.channel` ve `after.channel` aynı kanalı gösteriyorsa listener yalnızca kamera (`self_video`) ve ekran yayını (`self_stream`) farklarını denetler (`Commands/private_voice.py:534-544`).
2. Kamera değiştiyse master embed katılımcı alanına `📹/📵` satırı eklenir ve `log_participant_event` çağrılır (`Commands/private_voice.py:537-540`).
3. Yayın değiştiyse master embed katılımcı alanına `📺/🚫` satırı eklenir ve `log_participant_event` çağrılır (`Commands/private_voice.py:541-544`).
4. Bu dal her durumda `return` ile biter; aynı kanal içindeki mute/deaf değişimleri bu dalda loglanmaz ve `update_live_data` çağrılmaz (`Commands/private_voice.py:534-545`, `Commands/private_voice.py:460-484`).

##### 2. Odadan çıkış ve boş oda silme

1. `before.channel` varsa oda satırı `owner_id` ile çekilir; satır yoksa çıkış bloğu atlanır (`Commands/private_voice.py:548-550`).
2. Ayrılan üye hariç kanaldaki üyeler hesaplanır (`Commands/private_voice.py:551`).
3. Üye gerçekten ayrıldıysa (sonraki kanal yok veya farklıysa) katılımcı alanına `🚪 ... odadan ayrıldı.` satırı eklenir ve `log_participant_event` çağrılır (`Commands/private_voice.py:554-557`).
4. Kanalda kimse kalmadıysa önce `delete` tipinde timeline satırı yazılır, sonra kanal `Oda boşaldı` reason ile silinir ve `private_voice_rooms` satırı silinir (`Commands/private_voice.py:559-568`).
5. Silme sonrası `log_db_event(..., "oda_delete", "oda_delete_on", ...)` ile dashboard logu yazılır (`Commands/private_voice.py:570-576`).
6. Kanal zaten yoksa (`NotFound`) satır silinir; Discord HTTP hatasında yalnızca warning loglanır ve satır bu dal içinde silinmez (`Commands/private_voice.py:577-580`).

##### 3. Mevcut odaya giriş logu

1. `after.channel` varsa ve önceki kanal farklıysa giriş yapılan kanalın oda satırı `owner_id` ile çekilir (`Commands/private_voice.py:583-586`).
2. Satır varsa ve sahibi giren üye değilse odaya katılım master embed'e ve `log_participant_event`e yazılır; sahip yazılmaz, böylece kurucunun girişi iki kez loglanmaz (`Commands/private_voice.py:585-590`).

##### 4. Hub'a giriş: mevcut oda veya yeni oda

1. Üyenin girdiği kanal, `private_voice_hubs` tablosundaki `hub_id` ile karşılaştırılır; eşleşme yoksa oluşturma bloğu çalışmaz (`Commands/private_voice.py:592-598`).
2. Üye kilidi (`creation_locks`) kontrol edilir: üye kümedeyse listener döner, değilse üye eklenir; kilit her çıkış yolunda `finally` ile kaldırılır (`Commands/private_voice.py:338-343`, `Commands/private_voice.py:599-603`, `Commands/private_voice.py:768-769`).
3. Üyenin zaten kaydı varsa mevcut oda bulunur ve üye odaya taşınır; taşıma hatası yutulur ve yine `return` edilir, yeni oda açılmaz (`Commands/private_voice.py:607-616`).
4. Kayıtlı oda Discord'da yoksa kaydı silinir ve oluşturma akışı sürer (`Commands/private_voice.py:609-619`).
5. Kullanıcı ayarları çekilir; varsayılanlar `{display_name}'in Odası`, sınırsız limit `0`, bitrate `64000`, kilit ve gizlilik `False` olarak başlar (`Commands/private_voice.py:621-628`).
6. Ayar satırı varsa üstteki varsayılanlar `room_name`, `user_limit`, `bitrate`, `is_locked`, `is_hidden` ile değiştirilir (`Commands/private_voice.py:630-635`).
7. Kategori overwrite'ları taban alınır; kategori yoksa boş sözlük kullanılır (`Commands/private_voice.py:638-641`).
8. Botun kendisi (`guild.me`) ve oda sahibi için `view_channel=True, connect=True` overwrite'ları yazılır (`Commands/private_voice.py:643-651`).
9. Kayıtlı ayara göre `@everyone` overwrite'ında kilit `connect=False`, gizlilik `view_channel=False` olarak yazılır (`Commands/private_voice.py:653-658`).
10. Ses kanalı `name`, `category`, `user_limit`, `min(bitrate, guild.bitrate_limit)`, `overwrites` ve reason ile oluşturulur (`Commands/private_voice.py:660-667`).
11. `private_voice_rooms` satırı `(channel_id, owner_id)` ile eklenir (`Commands/private_voice.py:669`).
12. Log ayarı etkinse yeşil master embed gönderilir: iki timeline alanı (`Oda Ayarları Geçmişi`, `Katılımcı Hareketleri`) başlangıç satırlarıyla kurulur, footer'a oda ID'si yazılır, mesaj `AdminVoicePanelView()` ile gönderilir ve gelen mesaj ID'si `log_message_id` olarak yazılır (`Commands/private_voice.py:671-691`).
13. Kurucu yeni odaya taşınır; `Forbidden` durumunda uyarı loglanır ve log kanalına yetki uyarısı gönderilmeye çalışılır, oda ve satır bırakılır; genel hatada uyarı loglanır, yeni kanal ve satır anında silinir ve fonksiyon dönülür (`Commands/private_voice.py:693-707`).
14. Panel kurulur: `pv_bitrate` buton etiketi gerçek bitrate ile güncellenir; kayıtlı kilit/gizlilik açıksa ilgili butonlar success stili ve açma/gösterme etiketleriyle kurulur (`Commands/private_voice.py:709-721`).
15. `🎛️ Oda Kontrol Paneli` embed'i 0.5 saniye gecikme sonrası yeni kanalın metin sohbetine `PrivateVoiceView()` ile gönderilir; gönderim hatası `log.error` ile yutulur (`Commands/private_voice.py:723-734`).

##### 5. Taşıma yolları

- Kurulum taşıması: Hub'dan yeni oda açılışında kurucu `member.move_to(new_channel)` ile taşınır; hub'daki eski oda varsa `member.move_to(old_room)` ile taşınır (`Commands/private_voice.py:693-694`, `Commands/private_voice.py:612-613`).
- Hub'dan çıkarma: Kategori doldu (HTTP 400, code 50024) veya kanal oluşturma yetkisi yok (403) durumunda kullanıcı `member.move_to(None)` ile hub'dan çıkarılmaya çalışılır (`Commands/private_voice.py:736-756`).
- Üye çıkarma: `MemberKickSelect.callback`, seçilen üyeyi `move_to(None)` ile odadan çıkarır (`Commands/private_voice.py:141-148`).
- Devretme taşıması değildir: transfer yalnızca DB sahibi ve kanal overwrite'larını günceller, üye taşıması yapmaz (`Commands/private_voice.py:155-169`).
- Banlist taşıması: `BanlistSelect.callback`, kanaldaki yasaklı üyeleri `move_to(None)` ile çıkarır (`Commands/private_voice.py:199-207`).

##### 6. Kilitleme / gizleme / bitrate akışı

1. Panel etkileşimleri önce `PrivateVoiceView.interaction_check`ten geçer: DB'deki `owner_id` tıklayan kullanıcı değilse hiçbir buton/seçim gövdesi bu dosyadaki akışa girmez ve ephemeral red gönderilir (`Commands/private_voice.py:217-222`).
2. Kilitleme durumu DB'den okunmaz; `@everyone` overwrite'ının güncel `connect` değerine göre toggle edilir: `False` ise açılır, aksi halde kilitlenir (`Commands/private_voice.py:228-243`).
3. Gizleme durumu da `@everyone` overwrite'ının `view_channel` değerine göre toggle edilir: `False` ise gösterilir, aksi halde gizlenir (`Commands/private_voice.py:260-275`).
4. Discord izni uygulandıktan sonra sonuç `private_voice_settings` satırına `is_locked` / `is_hidden` olarak upsert edilir ve `log_oda_update` çağrılır (`Commands/private_voice.py:234-246`, `Commands/private_voice.py:266-278`).
5. Bitrate tıklamada mevcut değere 32000 eklenir; guild limiti aşılırsa değer 64000'e sarılır, kanal güncellenir, buton etiketi ve DB ayarı yazılır (`Commands/private_voice.py:298-311`).
6. Sonraki oda açılışında kayıtlı `is_locked` ve `is_hidden` değerleri yeni kanalın `@everyone` overwrite'larına ve panel buton etiket/stillerine yansıtılır (`Commands/private_voice.py:653-658`, `Commands/private_voice.py:716-721`).

#### Listener'lar

- Tek listener, `PrivateVoice.on_voice_state_update(member, before, after)` metodudur ve `@commands.Cog.listener()` ile işaretlidir (`Commands/private_voice.py:531-532`).
- Listener parametreleri tür işaretsizdir: `member`, `before`, `after` doğrudan nesne nitelikleriyle kullanılır (`Commands/private_voice.py:532`, `Commands/private_voice.py:534`).
- Aynı kanal dalı erken `return` eder; bu nedenle aynı kanal kamera/yayın değişimi çıkış/giriş/hub kontrollerine düşmez (`Commands/private_voice.py:534-545`).
- Çıkış dalı ve giriş/hub dalı aynı olay çağrısında ardışık çalışır: önce ayrılma/boş oda silme, sonra katılma/yeni oda oluşturma denetlenir (`Commands/private_voice.py:547-580`, `Commands/private_voice.py:582-769`).
- Hub eşleşmesi debug amaçlı üç `log.info` satırı üretir (giriş kanalı/guild, kategori/hub ID eşleşmesi, kilit durumu) (`Commands/private_voice.py:593`, `Commands/private_voice.py:597`, `Commands/private_voice.py:600`).

#### View / button / modal / select callback'leri

| Bileşen | Tür / konum etiketi | callback | Görev özeti | Ref |
|---|---|---|---|---|
| `AdminActionView.force_delete` | Button "Odayı Zorla Sil" (danger, 🗑️) | `force_delete` | Kanalı zorla siler veya zaten silinmiş bildirimi gönderir | `Commands/private_voice.py:20-28` |
| `AdminVoicePanelView.open_panel` | Button "📊 Oda Durumunu Çek" (primary, `custom_id="admin_voice_panel_btn"`) | `open_panel` | Yetki denetimi sonrası ephemeral oda analizi + zorla sil butonu gönderir | `Commands/private_voice.py:34-64` |
| `PrivateVoiceView.lock_room` | Button "Odayı Kilitle" (danger, 🔒, row 0, `custom_id="pv_lock"`) | `lock_room` | `@everyone` connect toggle; DB `is_locked` upsert; log | `Commands/private_voice.py:224-254` |
| `PrivateVoiceView.hide_room` | Button "Odayı Gizle" (secondary, 👻, row 0, `custom_id="pv_hide"`) | `hide_room` | `@everyone` view_channel toggle; DB `is_hidden` upsert; log | `Commands/private_voice.py:256-286` |
| `PrivateVoiceView.rename_room` | Button "İsim Değiştir" (primary, ✏️, row 1, `custom_id="pv_rename"`) | `rename_room` | `RenameModal` açar | `Commands/private_voice.py:288-290` |
| `PrivateVoiceView.limit_room` | Button "Kişi Limiti" (secondary, 👥, row 1, `custom_id="pv_limit"`) | `limit_room` | `LimitModal` açar | `Commands/private_voice.py:292-294` |
| `PrivateVoiceView.bitrate_room` | Button "Ses Kalitesi (64kbps)" (secondary, 📊, row 1, `custom_id="pv_bitrate"`) | `bitrate_room` | Bitrate'i bir basamak artırır/sarar; DB `bitrate` upsert; log | `Commands/private_voice.py:296-311` |
| `PrivateVoiceView.kick_member` | Button "Üye Çıkar" (danger, 👢, row 2, `custom_id="pv_kick"`) | `kick_member` | Ephemeral `MemberKickSelect` sorusu gönderir | `Commands/private_voice.py:313-321` |
| `PrivateVoiceView.transfer_room` | Button "Odayı Devret" (primary, 👑, row 2, `custom_id="pv_transfer"`) | `transfer_room` | Ephemeral `MemberTransferSelect` sorusu gönderir | `Commands/private_voice.py:323-331` |
| `MemberKickSelect.callback` | Select (`custom_id="pv_kick_select"`) | `callback` | Seçili üyeyi kanaldan çıkarır | `Commands/private_voice.py:135-148` |
| `MemberTransferSelect.callback` | Select (`custom_id="pv_transfer_select"`) | `callback` | DB sahibi + overwrite devri yapar | `Commands/private_voice.py:150-169` |
| `WhitelistSelect.callback` | UserSelect (row 3, `custom_id="pv_whitelist"`) | `callback` | Seçililere connect/view izni verir | `Commands/private_voice.py:171-184` |
| `BanlistSelect.callback` | UserSelect (row 4, `custom_id="pv_banlist"`) | `callback` | Seçililerin connect/view iznini kapatır, kanaldakileri çıkarır | `Commands/private_voice.py:186-208` |
| `RenameModal.on_submit` | Modal `Oda İsmini Değiştir` | `on_submit` | Cooldown denetimi + rename + DB `room_name` upsert + log | `Commands/private_voice.py:66-102` |
| `LimitModal.on_submit` | Modal `Oda Kişi Limiti` | `on_submit` | 0-99 denetimi + limit edit + DB `user_limit` upsert + log | `Commands/private_voice.py:104-133` |

- `PrivateVoiceView` mesajı yalnızca oda oluşturulurken yeni kanalın metin sohbetine gönderilir; panel oluşturma anında bitrate/kilit/gizlilik etiketleri kayıtlı ayarlarla hizalanır (`Commands/private_voice.py:709-732`).
- Kick ve transfer için açılan geçici View'lar `discord.ui.View()` ile timeout argümanı verilmeden kurulur; bileşenler ephemeral mesajla gönderilir (`Commands/private_voice.py:319-321`, `Commands/private_voice.py:329-331`).
- Panel butonlarının `custom_id` değerleri sabittir ve oda oluşturmadaki etiket hizalaması da bu ID'lere göre `child.custom_id` karşılaştırmasıyla yapılır (`Commands/private_voice.py:714-721`).

#### Master embed ve log akışı

- Oda oluşumunda log kanalı ve `oda_create_on` açıksa master embed gönderilir ve mesaj ID'si odaya yazılır; bu mesaj aynı zamanda `AdminVoicePanelView` butonunu taşır (`Commands/private_voice.py:672-691`).
- Ayar değişikliklerinde (rename, limit, kilit, gizlilik, bitrate) `log_oda_update` çağrılır; bu fonksiyon önce `log_db_event(..., "oda_update", "oda_update_on", ...)` yazar, sonra master embed'in 0. alanına (`Oda Ayarları Geçmişi`) zaman damgalı satır ekler (`Commands/private_voice.py:361-390`).
- Katılımcı hareketlerinde (kamera, yayın, giriş, çıkış) `append_master_embed_timeline(..., "participants", ...)` 1. alanı (`Katılımcı Hareketleri`) günceller ve ayrıca `log_participant_event` ile `oda_participant` DB olayı yazar (`Commands/private_voice.py:501-511`, `Commands/private_voice.py:522-529`).
- Oda silinmesinde `append_master_embed_timeline(..., "delete", ...)` embed rengini kırmızı yapar ve View'ı kaldırır; aynı anda `oda_delete` DB olayı yazılır (`Commands/private_voice.py:514-518`, `Commands/private_voice.py:565-576`).
- Her iki timeline alanında da son 10 satır tutulur; saat dilimi gösterimi Discord `<t:...:t>` zaman damgasıyla yazılır (`Commands/private_voice.py:382-389`, `Commands/private_voice.py:505-511`).

#### Hata yolları

| Senaryo | Davranış | Ref |
|---|---|---|
| Admin panel: `manage_channels` yok | Ephemeral red mesajı; DB sorgusu yapılmaz | `Commands/private_voice.py:36-37` |
| Admin panel: log mesajından oda bulunamaz | Ephemeral "Veritabanı kaydı bulunamadı" mesajı | `Commands/private_voice.py:39-41` |
| Admin panel: kanal Discord'da yok | Ephemeral "oda artık mevcut değil" mesajı | `Commands/private_voice.py:43-45` |
| Zorla sil: kanal yok | Ephemeral "Oda zaten silinmiş" mesajı; kanal silme hatası bu fonksiyonda yakalanmaz | `Commands/private_voice.py:23-28` |
| Rename cooldown dolu | Kalan süreyle ephemeral red; kanal düzenlenmez, DB yazılmaz | `Commands/private_voice.py:82-89` |
| Rename: `discord.HTTPException` | Cooldown kaydı geri alınır, ephemeral hata gönderilir | `Commands/private_voice.py:98-102` |
| Limit modal: geçersiz sayı | 0-99 aralığı dışı değerde ephemeral hata; kanal düzenlenmez | `Commands/private_voice.py:114-119` |
| Limit modal: genel hata / 429 | 429 ise API limiti mesajı, değilse warning log + genel hata mesajı (followup) | `Commands/private_voice.py:128-133` |
| Kick: üye odada yok | Ephemeral "Üye odada bulunamadı" mesajı | `Commands/private_voice.py:143-148` |
| Kick/transfer: çıkarılacak/devredilecek üye yok | Buton callback'i ephemeral bilgi mesajıyla döner, seçim menüsü açılmaz | `Commands/private_voice.py:315-317`, `Commands/private_voice.py:325-327` |
| Panel (sahip değil): `interaction_check` | Ephemeral "Bu odayı yönetme yetkiniz yok!" ve `False` dönüş | `Commands/private_voice.py:217-222` |
| Kilit/gizle: genel hata | 429 ise bekleme mesajı, değilse tip/ad içeren hata; `is_done` durumuna göre response veya followup kullanılır | `Commands/private_voice.py:247-254`, `Commands/private_voice.py:279-286` |
| Bitrate: hata | `bitrate_room` içinde try/except yoktur; `channel.edit` hatası fonksiyondan dışarı çıkar | `Commands/private_voice.py:297-311` |
| Log ayarları: kanal bulunamaz/erişilemez | `(None, None)` döner; timeline/log yolları sessizce/koşullu atlanır | `Commands/private_voice.py:352-359` |
| Master embed: mesaj yok / alan yetersiz | `log_oda_update` erken döner veya `append_master_embed_timeline` sessizce döner | `Commands/private_voice.py:371-377`, `Commands/private_voice.py:487-499` |
| Master embed: `NotFound` | `log_oda_update` yutar; zaman çizelgesi fonksiyonu `NotFound`/`Forbidden`/`HTTPException`/`IndexError` grubunu yutar | `Commands/private_voice.py:391-394`, `Commands/private_voice.py:519-520` |
| Temizlik: `Forbidden` | Log kanalına kritik yetki uyarısı göndermeye çalışır; ikinci gönderim hatası yutulur | `Commands/private_voice.py:410-415`, `Commands/private_voice.py:433-438` |
| Temizlik: genel hata | İlk aşamada sessizce yutulur; yetim aşamasında warning loglanır; dış hata `log.error` ile yutulur | `Commands/private_voice.py:416-417`, `Commands/private_voice.py:439-442` |
| Boş oda silme (listener): `NotFound` | DB satırı silinir | `Commands/private_voice.py:577-578` |
| Boş oda silme (listener): `HTTPException` | Warning loglanır; satır bu dalda silinmez | `Commands/private_voice.py:579-580` |
| Eski odaya taşıma hatası | Hata yutulur ve yine yeni oda açılmadan dönülür | `Commands/private_voice.py:612-616` |
| Kanal oluşturma: kategori dolu (400/50024) | Warning + kullanıcıya DM (Forbidden yutulur) + `move_to(None)` ile hub'dan çıkarma | `Commands/private_voice.py:736-746` |
| Kanal oluşturma: yetki yok (403/Forbidden) | Warning + kullanıcıya DM + hub'dan çıkarma + log kanalına kritik uyarı | `Commands/private_voice.py:747-762` |
| Kanal oluşturma: diğer HTTP hatası | `log.error` ile yazılır; kullanıcıya mesaj gönderilmez | `Commands/private_voice.py:763-764` |
| Kanal oluşturma: genel hata | `log.error` ile yazılır | `Commands/private_voice.py:765-766` |
| Kurucu taşınamadı: `Forbidden` | Warning + log kanalına yetki uyarısı; oda/satır bırakılır | `Commands/private_voice.py:693-701` |
| Kurucu taşınamadı: genel hata | Warning + yeni kanal ve satır silinir + dönülür, panel gönderilmez | `Commands/private_voice.py:702-707` |
| Master embed gönderilemedi | Hata `log.error` ile yazılır; oda akışı sürer | `Commands/private_voice.py:687-691` |
| Kontrol paneli gönderilemedi | Hata `log.error` ile yazılır | `Commands/private_voice.py:731-734` |

#### Riskler ve dikkat noktaları

- `AdminActionView.force_delete` içinde yetki denetimi yoktur; koruma yalnızca panelin `manage_channels` denetiminden geçerek ephemeral mesajla gönderilmesine dayanır (`Commands/private_voice.py:20-28`, `Commands/private_voice.py:36-37`, `Commands/private_voice.py:63-64`).
- `MemberTransferSelect.callback` önce DB'de `owner_id`yi günceller, sonra yeni sahibin varlığını denetler; sahip `None` ise devir mesajı yine gönderilir ve yeni sahibe izin verilmez (`Commands/private_voice.py:157-169`).
- Transfer, eski sahibin ayar satırını (`private_voice_settings`) taşımaz veya silmez; kayıtlı oda adı/limit/bitrate/kilit/gizlilik kullanıcı bazlı kaldığı için yeni sahip kendi ayarlarıyla, eski sahip kendi ayarlarıyla sonraki odalarına devam eder (`Commands/private_voice.py:160`, `Commands/private_voice.py:622-635`).
- Whitelist ve banlist yalnızca kanal overwrite'larına yazılır; `private_voice_settings` bu izinleri saklamaz, bu nedenle oda yeniden kurulduğunda bu listeler yeni kanala otomatik taşınmaz (`Commands/private_voice.py:175-208`, `Commands/private_voice.py:621-667`).
- Kilit/gizlilik durumu DB'den okunmak yerine `@everyone` overwrite'ından çıkarılır; Discord izni uygulandıktan sonra DB yazımı başarısız olursa hata mesajı gösterilir ancak Discord durumu değişmiş kalır ve sonraki açılış kayıtlı eski ayarları uygular (`Commands/private_voice.py:228-246`, `Commands/private_voice.py:653-658`).
- `bitrate_room` try/except içermez ve guild limiti aşıldığında sabit 64000'e sarar; guild bitrate limiti 64000'den düşükse bu değer `channel.edit`te hata üretebilir ve callback yakalanmadan çıkar (`Commands/private_voice.py:297-311`).
- Rename cooldown bellekteki `_rename_history` sözlüğündedir; bot yeniden başlarsa sayaç sıfırlanır ve limit yalnızca kanal başına, süreç ömrü boyunca uygulanır (`Commands/private_voice.py:12-13`, `Commands/private_voice.py:77-91`).
- Rename'de yalnızca `discord.HTTPException` yakalanır; kanal düzenleme sonrası DB yazımı hata verirse kanal adı değişmiş kalır, cooldown kaydı geri alınmaz ve hata callback dışına çıkar (`Commands/private_voice.py:92-102`).
- `creation_locks` üye ID'si bazlı tek bir kümedir; aynı üyenin eşzamanlı ikinci hub girişi guild ayrımı yapılmadan engellenir ve kilit yalnızca `finally` ile kaldırıldığında serbest kalır (`Commands/private_voice.py:343`, `Commands/private_voice.py:601-603`, `Commands/private_voice.py:768-769`).
- Temizlik görevi `__init__` içinde başlatılır; hazır olmadan çalışması `before_loop` içindeki `wait_until_ready` ile ertelenir, ancak `cog_load` boş olduğu için yeniden yükleme davranışını bu dosyadan doğrulamak mümkün değildir (`Commands/private_voice.py:338-347`, `Commands/private_voice.py:444-446`).
- Temizliğin ikinci aşaması, hub kategorisindeki hub dışı tüm boş kanalları "yetim" sayıp siler; aynı kategoriye başka amaçla konmuş boş bir kanal bu kapsamda silinebilir (`Commands/private_voice.py:421-432`).
- `Forbidden` durumunda temizlik her 5 dakikada log kanalına aynı kritik uyarıyı tekrar göndermeye çalışır; bot yetkisi düzeltilene kadar bu döngü sürer (`Commands/private_voice.py:396`, `Commands/private_voice.py:411-415`, `Commands/private_voice.py:434-438`).
- `update_live_data` bu dosyada hiç çağrılmaz; aynı kanal içindeki mute/deaf değişimleri de listener'da loglanmaz, bu nedenle `live_data` alanı bu dosyanın akışıyla güncel tutulmaz (`Commands/private_voice.py:460-484`, `Commands/private_voice.py:534-545`).
- Ayar satırı `SELECT *` ile konuma göre çözülür; tablo sütun sırası değişirse `room_name`/`user_limit`/`bitrate`/`is_locked`/`is_hidden` yanlış okunur (`Commands/private_voice.py:622`, `Commands/private_voice.py:631-635`).
- `MemberKickSelect` ve `MemberTransferSelect` callback'leri `self.values[0]` varsayar; boş seçim bu dosyada ayrıca denetlenmez (`Commands/private_voice.py:142`, `Commands/private_voice.py:156`).
- `log_oda_update`, master embed güncellenemese bile önce `log_db_event` yazar; embed tarafındaki `NotFound` ve genel hatalar sessiz/geç kaydedildiği için DB olayı ile master embed zaman çizelgesi birbirinden ayrışabilir (`Commands/private_voice.py:361-394`).

---

## 09 — Giveaways, Suggestions ve Forums

Bu bölüm üç dosyayı kapsar: çekilişler için `Commands/giveaways.py` (295 satır), öneriler için `Commands/suggestions.py` (210 satır) ve forum komutları için `Commands/forums.py` (102 satır) (`Commands/giveaways.py:1-9`, `Commands/suggestions.py:1-8`, `Commands/forums.py:1-14`). Tüm iddialar ilgili dosya ve satır aralığıyla referanslanır; bir dosyanın içinde tanımlı olmayan yardımcıların (`json_load`, `json_save`, `parse_duration`, `kumiho_check`, `kumiho_app_check`) davranışı bu bölümde tanımlanmaz, yalnızca kullanım yerleri belgelenir (`Commands/giveaways.py:11-20`, `Commands/suggestions.py:10-16`, `Commands/forums.py:5`).

Genel tablo:

| Dosya | Ana sınıf | Depolama | Komut sayısı | Cooldown tanımlı mı? |
|---|---|---|---|---|
| `Commands/giveaways.py` | `Giveaways` (`Commands/giveaways.py:34-39`) | `Data/giveaways.json` (`Commands/giveaways.py:24`) | 5 (`giveaway`, `start`, `end`, `reroll`, `list`) | Hayır |
| `Commands/suggestions.py` | `Suggestions` (`Commands/suggestions.py:20-25`) | SQLite `USER-DB.db`; tablolar `suggestions`, `suggestion_config` (`Commands/suggestions.py:7`) | 5 (`suggest`, `channel`, `approve`, `deny`, `consider`) | Evet; yalnızca `suggest` üzerinde |
| `Commands/forums.py` | `Forums` (`Commands/forums.py:9-14`) | Yok | 4 (`forum`, `forum_olustur`, `forum_mesaj`, `forum_sil`) | Hayır |

Üç dosyanın hiçbirinde bu dosyalarda tanımlanmış bir `discord.ui.View` alt sınıfı veya `@commands.Cog.listener` bulunmaz; kurulum ekranları başka modüllerden gecikmeli (lazy) import edilir (`Commands/giveaways.py:133`, `Commands/suggestions.py:41`, `Commands/forums.py:26`). Arka plan işi olarak yalnızca çekilişlerdeki `tasks.loop` vardır (`Commands/giveaways.py:51-53`).

---

### Commands/giveaways.py

#### Genel bakış

- Dosya başlığı sistemi “sunucu bazlı, arka planda çalışan otomatik çekiliş sistemi” olarak tanımlar ve verinin `Data/giveaways.json` içinde kaldığını söyler (`Commands/giveaways.py:2-9`).
- Kalıcı yol sabiti `DB_FILE = Path("Data/giveaways.json")` olarak tanımlanır (`Commands/giveaways.py:24`).
- `Giveaways`, `commands.Cog` alt sınıfıdır ve sınıf düzeyi `category = "Genel Araçlar"`, `category_emoji = "🎉"` alanlarına sahiptir (`Commands/giveaways.py:34-39`); aynı iki alan `__init__` içinde örnek öznitelikleri olarak yeniden atanır (`Commands/giveaways.py:41-44`).
- `logging`, `random`, `time` ve `Path` standart modüllerden; `discord`, `commands`, `tasks` Discord tarafındandır (`Commands/giveaways.py:12-20`). `log` logger'ı modül düzeyinde oluşturulur (`Commands/giveaways.py:22`), ancak bu dosya içinde `log.*` çağrısı bulunmaz.

#### Sınıflar ve fonksiyonlar

| Fonksiyon | Satır | Kim çağırır? | Dönüşü |
|---|---|---|---|
| `_load()` | `Commands/giveaways.py:27-31` | Döngü ve komutlar (aşağıda) | `dict` |
| `Giveaways.__init__(bot)` | `Commands/giveaways.py:41-45` | `setup()` (`Commands/giveaways.py:294-295`) | `None` |
| `Giveaways.cog_unload()` | `Commands/giveaways.py:48-49` | Cog kaldırıldığında framework | `None` |
| `Giveaways.check_active_giveaways()` | `Commands/giveaways.py:51-72` | `tasks.loop(seconds=10.0)`; `__init__` başlatır (`Commands/giveaways.py:45`) | `None` |
| `Giveaways._end_giveaway(gw, data)` | `Commands/giveaways.py:74-125` | Döngü (`Commands/giveaways.py:66`) ve `giveaway_end` (`Commands/giveaways.py:215`) | `None` |
| `Giveaways.giveaway_group(ctx)` | `Commands/giveaways.py:129-139` | Kullanıcı: `giveaway` grup komutu | `None` (mesaj gönderir) |
| `Giveaways.giveaway_start(ctx, duration, prize)` | `Commands/giveaways.py:141-195` | Kullanıcı: `giveaway start` | `None` (mesaj gönderir) |
| `Giveaways.giveaway_end(ctx, message_id)` | `Commands/giveaways.py:197-218` | Kullanıcı: `giveaway end` | `None` (mesaj gönderir) |
| `Giveaways.giveaway_reroll(ctx, message_id)` | `Commands/giveaways.py:220-263` | Kullanıcı: `giveaway reroll` | `None` (mesaj gönderir) |
| `Giveaways.giveaway_list(ctx)` | `Commands/giveaways.py:265-291` | Kullanıcı: `giveaway list` | `None` (mesaj gönderir) |
| `setup(bot)` | `Commands/giveaways.py:294-295` | Bot extension yükleyicisi | `None` (awaitable fonksiyon) |

##### `_load()` — `Commands/giveaways.py:27-31`

- Ne yapar: `json_load(DB_FILE)` sonucunu okur; eksikse `data.setdefault("active", [])` ve `data.setdefault("history", [])` ile iki listeyi varsayılanlar (`Commands/giveaways.py:27-31`).
- Parametre: almaz (`Commands/giveaways.py:27`). Dönüş: sözlük (`Commands/giveaways.py:31`).
- Kim çağırır: arka plan döngüsü (`Commands/giveaways.py:54`), `giveaway_start` (`Commands/giveaways.py:179`), `giveaway_end` (`Commands/giveaways.py:206`), `giveaway_reroll` (`Commands/giveaways.py:229`) ve `giveaway_list` (`Commands/giveaways.py:268`).
- `json_load` dışarıda tanımlıdır; dosya bulunmazsa veya bozuksa ne döndüğü bu dosyadan anlaşılmaz (`Commands/giveaways.py:20-28`).

##### `Giveaways.__init__` ve `cog_unload` — `Commands/giveaways.py:41-49`

- `__init__(self, bot: commands.Bot)` kategoriyi/emoji'yi yeniden atar, `self.bot = bot` kaydeder ve `self.check_active_giveaways.start()` ile 10 saniyelik döngüyü hemen başlatır (`Commands/giveaways.py:41-45`).
- `cog_unload(self)` yalnızca `self.check_active_giveaways.cancel()` çağırır (`Commands/giveaways.py:48-49`); açık bir JSON yazma veya söktürme (flush) yapmaz.
- Parametre/dönüş: ikisi de parametresiz (self hariç) çalışır ve açık dönüş vermez (`Commands/giveaways.py:41-49`).

##### `check_active_giveaways` (arka plan döngüsü) — `Commands/giveaways.py:51-72`

- Ne yapar: `@tasks.loop(seconds=10.0)` ile her 10 saniyede bir çalışır; önce `await self.bot.wait_until_ready()` bekler (`Commands/giveaways.py:51-54`). Veriyi `_load()` ile okur, `active` listesi boşsa döner (`Commands/giveaways.py:54-57`).
- Akış: `now = time.time()` alır (`Commands/giveaways.py:59`); süresi dolan (`now >= gw["end_time"]`) her çekiliş için `changed = True` işaretleyip `_end_giveaway(gw, data)` çağırır, dolmayanları `updated_active` listesine ekler (`Commands/giveaways.py:63-68`). Değişiklik varsa `data["active"] = updated_active` yazar ve `json_save(DB_FILE, data)` ile kaydeder (`Commands/giveaways.py:70-72`).
- Parametre/dönüş: kullanıcı parametresi yoktur; dönüş değeri yoktur (`Commands/giveaways.py:52`).
- Hata yolu: döngünün kendisinde `try/except` yoktur; `_end_giveaway` içindeki genel `except Exception: return` durumu dışında bir hata döngüyü yukarı fırlatır (`Commands/giveaways.py:88-89`).

##### `_end_giveaway(gw, data)` — `Commands/giveaways.py:74-125`

- Parametreler: `gw: dict` (tek çekiliş kaydı), `data: dict` (tüm JSON verisi); ikisi de zorunludur (`Commands/giveaways.py:74`). Dönüş açıkça yoktur (`Commands/giveaways.py:74-125`).
- Akış: `guild_id` ile guild (`Commands/giveaways.py:75`), `channel_id` ile kanal bulunur (`Commands/giveaways.py:79`). Guild yoksa kayıt `data["history"]`'ye eklenip dönülür (`Commands/giveaways.py:76-78`); kanal yoksa da aynı yapılır (`Commands/giveaways.py:80-82`). Mesaj `channel.fetch_message(gw["message_id"])` ile çekilir (`Commands/giveaways.py:83-84`); `discord.NotFound` olursa kayıt geçmişe eklenip dönülür (`Commands/giveaways.py:85-87`), başka bir `Exception` olursa kayıt geçmişe **eklenmeden** dönülür (`Commands/giveaways.py:88-89`).
- Katılımcılar mesajdaki `🎉` reaksiyonundan alınır: `discord.utils.get(msg.reactions, emoji="🎉")` (`Commands/giveaways.py:91`). Reaksiyon yoksa katılımcısız embed ile mesaj düzenlenir, kanala bildirim atılır, kayıt geçmişe eklenir (`Commands/giveaways.py:98-102`). Reaksiyon var ama bot olmayan kullanıcı listesi boşsa aynı katılımcısız yol izlenir (`Commands/giveaways.py:104-109`).
- Kazananlar: `winners_count = gw.get("winners_count", 1)` okunur, `random.sample(users, min(len(users), winners_count))` ile benzersiz örnekleme yapılır (`Commands/giveaways.py:111-113`). Biten embed'i kırmızıdır; ödül ve kazanan mention'ları yazılır (`Commands/giveaways.py:115-120`). Kazananlara kanal mesajı atılır (`Commands/giveaways.py:121-123`). `gw["winners"] = [w.id for w in winners]` yazılır ve kayıt geçmişe eklenir (`Commands/giveaways.py:124-125`).
- Kim çağırır: süresi dolan çekiliş için döngü (`Commands/giveaways.py:66`) ve el ile bitirme için `giveaway_end` (`Commands/giveaways.py:215`).

#### Komutlar

##### `giveaway` (grup) — `Commands/giveaways.py:129-139`

- Ad/kullanım: grup adı `giveaway`, takma adlar `gway` ve `cekilis`; alt komut verilmezse grup callback'i çalışır (`invoke_without_command=True`) (`Commands/giveaways.py:129-132`). Kullanım: `{prefix}giveaway`.
- Permissions: `@kumiho_check("owner")` vardır (`Commands/giveaways.py:130`); `kumiho_check`'in `"owner"` değerinin anlamı bu dosyada tanımlı değildir.
- Cooldown: tanımlanmamıştır (`Commands/giveaways.py:129-131`).
- Akış: `Commands.administration.setup` içinden `GiveawaySetupView` gecikmeli import edilir (`Commands/giveaways.py:133`), blurple bir kurulum embed'i bu view ile gönderilir (`Commands/giveaways.py:134-139`).
- DB: okuma/yazma yoktur (`Commands/giveaways.py:131-139`).

##### `giveaway start` — `Commands/giveaways.py:141-195`

- Ad/kullanım: `giveaway start` alt komutu (`Commands/giveaways.py:141-149`). Kullanım: `{prefix}giveaway start <duration> <prize>`.
- Parametreler: `duration: str = None`, `prize: str = None` (keyword-only) (`Commands/giveaways.py:143-145`). İkisi eksikse kullanım mesajı gönderilir (`Commands/giveaways.py:150-153`).
- Permissions: `@kumiho_check("owner")` (`Commands/giveaways.py:142`). Cooldown: yok (`Commands/giveaways.py:141-145`).
- Akış: `secs = parse_duration(duration)`; `secs <= 0` ise geçersiz süre mesajı (`Commands/giveaways.py:155-159`). `end_time = time.time() + secs` hesaplanır ve Discord göreli zaman biçimine çevrilir (`Commands/giveaways.py:161-164`). Yeşil “NEW GIVEAWAY!” embed'i ödül, bitiş ve ev sahibi (host) mention'ı ile gönderilir; mesaja `🎉` reaksiyonu eklenir (`Commands/giveaways.py:166-177`). Kayıt `guild_id`, `channel_id`, `message_id`, `end_time`, `prize` ve sabit `winners_count: 1` ile `active`'e eklenir ve JSON'a kaydedilir (`Commands/giveaways.py:179-190`). Son olarak çağıran mesaj silinmeye çalışılır; hata yutulur (`Commands/giveaways.py:192-195`).
- DB: `Data/giveaways.json`'a yazar (`Commands/giveaways.py:24`, `Commands/giveaways.py:190`).
- Dönüş: `None` (`Commands/giveaways.py:143-145`).

##### `giveaway end` — `Commands/giveaways.py:197-218`

- Ad/kullanım: `giveaway end <message_id>` (`Commands/giveaways.py:197-202`). Parametre: `message_id: int = None` (`Commands/giveaways.py:199-201`); eksikse kullanım mesajı (`Commands/giveaways.py:203-204`).
- Permissions: `@kumiho_check("owner")` (`Commands/giveaways.py:198`). Cooldown: yok.
- Akış: `active` içinde `message_id` eşleşmesi aranır; bulunamazsa hata mesajı (`Commands/giveaways.py:206-212`). Hedefin `end_time`'ı `time.time()` yapılır, `_end_giveaway(target, data)` çağrılır, hedef `active`'ten çıkarılır, JSON kaydedilir ve onay mesajı atılır (`Commands/giveaways.py:214-218`).
- DB: okur ve yazar (`Commands/giveaways.py:206`, `Commands/giveaways.py:217`).

##### `giveaway reroll` — `Commands/giveaways.py:220-263`

- Ad/kullanım: `giveaway reroll <message_id>` (`Commands/giveaways.py:220-225`). Parametre: `message_id: int = None` (`Commands/giveaways.py:222-224`); eksikse kullanım mesajı (`Commands/giveaways.py:226-227`).
- Permissions: `@kumiho_check("owner")` (`Commands/giveaways.py:221`). Cooldown: yok.
- Akış: kayıt hâlâ `active`'deyse hata ve `end` önerisi (`Commands/giveaways.py:229-234`). Kayıt `history`'de aranır; yoksa hata (`Commands/giveaways.py:236-240`). Kanal `ctx.guild` üzerinden bulunur; yoksa hata (`Commands/giveaways.py:242-244`). Mesaj çekilir; herhangi bir hata “mesaj bulunamadı” sayılır (`Commands/giveaways.py:246-249`). `🎉` reaksiyonu yoksa hata (`Commands/giveaways.py:251-253`); bot olmayan katılımcı yoksa hata (`Commands/giveaways.py:255-257`). Yeni kazanan `random.choice(users)` ile seçilir ve kanala duyurulur (`Commands/giveaways.py:259-263`).
- DB: yalnızca okur (`Commands/giveaways.py:229`); yeni kazanan geçmişe veya embed'e yazılmaz (`Commands/giveaways.py:259-263`).

##### `giveaway list` — `Commands/giveaways.py:265-291`

- Ad/kullanım: `giveaway list` (`Commands/giveaways.py:265-267`). Parametre: yok (`Commands/giveaways.py:266`).
- Permissions: bu komutta `@kumiho_check(...)` satırı yoktur (`Commands/giveaways.py:265-266`); diğer `giveaway` komutlarındaki owner kontrolü burada tanımlı değildir.
- Cooldown: yok.
- Akış: `_load()` sonrası yalnızca `ctx.guild.id` ile eşleşen aktif kayıtlar filtrelenir (`Commands/giveaways.py:268-271`); yoksa hata mesajı (`Commands/giveaways.py:273-274`). Her kayıt için kanal mention'ı (kanal yoksa ham ID), göreli bitiş zamanı ve mesaj ID'si yeşil embed'e yazılır (`Commands/giveaways.py:276-291`).
- DB: okuma yapar, yazma yapmaz (`Commands/giveaways.py:268`).

#### View / listener / hata yolları / riskler

- View: bu dosyada View sınıfı tanımlanmaz; `GiveawaySetupView(self.bot)` başka modülden import edilip `ctx.send(..., view=...)` ile gönderilir (`Commands/giveaways.py:133-139`).
- Listener: olay dinleyicisi (listener) yoktur; tekrarlı iş `tasks.loop` ile yapılır (`Commands/giveaways.py:51-53`) ve `cog_unload`'da iptal edilir (`Commands/giveaways.py:48-49`).
- Hata yolları özeti: guild/kanal yokluğu geçmişe kayıtla sonuçlanır (`Commands/giveaways.py:76-82`); `NotFound` geçmişe kayıtla sonuçlanır (`Commands/giveaways.py:85-87`); diğer fetch hataları kaydı geçmişe almadan döner (`Commands/giveaways.py:88-89`). Katılımcı yokluğu hem reaksiyon yoksa hem bot-dışı kullanıcı yoksa aynı katılımcısız embed yolunu izler (`Commands/giveaways.py:98-109`).
- Risk 1 — genel hata durumunda kayıt kaybı: `_end_giveaway` genel `Exception`'da geçmişe eklemeden döner (`Commands/giveaways.py:88-89`); döngü çağıranı süresi dolan kaydı `updated_active`'e almadığı için kayıt `active`'ten de düşer ve `json_save` ile kalıcı olarak silinir (`Commands/giveaways.py:63-72`, `Commands/giveaways.py:88-89`).
- Risk 2 — eşzamanlı okuma/yazma yarışı: döngü, `start`, `end` ve `reroll` ayrı ayrı `_load()` yapıp tüm dosyayı `json_save` ile yazar (`Commands/giveaways.py:54`, `Commands/giveaways.py:179-190`, `Commands/giveaways.py:206-217`); bu dosyada kilit veya atomik yazma yoktur.
- Risk 3 — `reroll` önceki kazananı tekrar seçebilir: seçim `random.choice(users)` olup geçmiş kazananlar elenmez ve tek kazanan seçilir; oysa bitirme yolu `winners_count` destekler (`Commands/giveaways.py:111-112`, `Commands/giveaways.py:259`).
- Risk 4 — `start` tek kazanan sabitler: yeni kayıt `winners_count: 1` ile oluşturulur, komut parametresi yoktur (`Commands/giveaways.py:180-188`).
- Risk 5 — DM varsayımı: `start`, `reroll` ve `list` `ctx.guild.id` / `ctx.guild.get_channel(...)` kullanır; guild yoksa bu dosyada koruma yoktur (`Commands/giveaways.py:182`, `Commands/giveaways.py:242`, `Commands/giveaways.py:270`).
- Risk 6 — kullanılmayan importlar: `kumiho_app_check` import edilir ama bu dosyada kullanılmaz (`Commands/giveaways.py:11`); `log` da kullanılmaz (`Commands/giveaways.py:22`).

#### `setup(bot)` — `Commands/giveaways.py:294-295`

- `async def setup(bot)` yalnızca `await bot.add_cog(Giveaways(bot))` çağırır (`Commands/giveaways.py:294-295`). Parametre: `bot`; dönüş açık değildir.

---

### Commands/suggestions.py

#### Genel bakış

- Dosya başlığı sistemi “sunucu bazlı öneri kartı, oylama ve inceleme sistemi” olarak tanımlar ve verinin SQLite `USER-DB.db` içindeki `suggestions` ve `suggestion_config` tablolarında olduğunu söyler (`Commands/suggestions.py:2-8`).
- `Suggestions`, `commands.Cog` alt sınıfıdır; sınıf ve örnek düzeyinde `category = "Genel Araçlar"`, `category_emoji = "💡"` vardır (`Commands/suggestions.py:20-30`).
- Importlar: `asyncio`, `logging`, `discord`, `commands` ve `core.checks` içinden `kumiho_check`, `kumiho_app_check` (`Commands/suggestions.py:10-16`). `asyncio` ve `kumiho_app_check` bu dosyada kullanılmaz (`Commands/suggestions.py:10-11`).
- Dosyada listener yoktur; oylar yalnızca mesajdaki 👍/👎 reaksiyonlarıyla temsil edilir (`Commands/suggestions.py:83-86`).

#### Sınıflar ve fonksiyonlar

| Fonksiyon | Satır | Kim çağırır? | Dönüşü |
|---|---|---|---|
| `Suggestions.__init__(bot)` | `Commands/suggestions.py:27-30` | `setup()` (`Commands/suggestions.py:209-210`) | `None` |
| `Suggestions.suggest(ctx, text)` | `Commands/suggestions.py:33-100` | Kullanıcı: `suggest` grubu | `None` (mesaj gönderir) |
| `Suggestions.suggest_channel(ctx, channel)` | `Commands/suggestions.py:102-115` | Kullanıcı: `suggest channel` | `None` (mesaj gönderir) |
| `Suggestions._update_status(...)` | `Commands/suggestions.py:117-165` | `approve`/`deny`/`consider` (`Commands/suggestions.py:175-177`, `187-189`, `199-206`) | `None` (mesaj gönderir) |
| `Suggestions.suggest_approve(...)` | `Commands/suggestions.py:167-177` | Kullanıcı: `suggest approve` | `None` |
| `Suggestions.suggest_deny(...)` | `Commands/suggestions.py:179-189` | Kullanıcı: `suggest deny` | `None` |
| `Suggestions.suggest_consider(...)` | `Commands/suggestions.py:191-206` | Kullanıcı: `suggest consider` | `None` |
| `setup(bot)` | `Commands/suggestions.py:209-210` | Bot extension yükleyicisi | `None` (awaitable fonksiyon) |

##### `Suggestions.__init__` — `Commands/suggestions.py:27-30`

- Yalnızca kategori/emoji özniteliklerini ve `self.bot = bot` atamasını yapar; arka plan görevi başlatmaz (`Commands/suggestions.py:27-30`).

##### `suggest(ctx, text)` — `Commands/suggestions.py:33-100`

- Parametreler: `ctx: commands.Context`, `text: str = None` (keyword-only) (`Commands/suggestions.py:35`). Dönüş açık değildir; her yol bir mesajla biter (`Commands/suggestions.py:39-100`).
- Metin yoksa: yazar `manage_guild` yetkisine sahipse kurulum view'i gönderilir, değilse kullanım mesajı (`Commands/suggestions.py:39-48`).
- Metin varsa: `g_id = str(ctx.guild.id)` oluşturulur (`Commands/suggestions.py:50`); `suggestion_config`'ten `channel_id` okunur (`Commands/suggestions.py:52`); satır veya kanal yoksa hata mesajı (`Commands/suggestions.py:53-61`).
- Kayıt: `suggestions` tablosuna `(guild_id, author_id, text, status="pending", reason="")` eklenir (`Commands/suggestions.py:63-66`). Kimlik, aynı guild+yazar için `ORDER BY suggestion_id DESC LIMIT 1` sorgusuyla geri okunur (`Commands/suggestions.py:68-72`).
- Kart: sarı embed; başlık `Suggestion #<id>`, yazar adı/avatarı, “Pending Review” durumu ve footer'da oy bilgi metni (`Commands/suggestions.py:74-81`). Mesaj kanala gönderilir, 👍 ve 👎 reaksiyonları eklenir (`Commands/suggestions.py:83-86`). Gönderim hatasında log yazılır ve kullanıcıya hata mesajı döner (`Commands/suggestions.py:87-89`).
- Sonuç: `message_id` veritabanına yazılır (`Commands/suggestions.py:91`), çağıran mesaj silinmeye çalışılır (`Commands/suggestions.py:93-96`), başarı mesajı 5 saniye sonra silinecek şekilde atılır (`Commands/suggestions.py:97-100`).

##### `suggest_channel(ctx, channel)` — `Commands/suggestions.py:102-115`

- Parametreler: `ctx`, `channel: discord.TextChannel = None` (`Commands/suggestions.py:104-106`). Kanal yoksa kullanım mesajı (`Commands/suggestions.py:108-109`).
- İşlem: `INSERT OR REPLACE INTO suggestion_config` ile guild'in kanalını yazar, onay mesajı atar (`Commands/suggestions.py:111-115`).

##### `_update_status(ctx, suggestion_id, status, color, status_text, reason)` — `Commands/suggestions.py:117-165`

- Parametreler: `ctx`, `suggestion_id: int`, `status: str`, `color: discord.Color`, `status_text: str`, `reason: str` (`Commands/suggestions.py:117-125`). Dönüş açık değildir.
- Akış: öneri `suggestions`'tan okunur (`Commands/suggestions.py:128`); yoksa hata (`Commands/suggestions.py:129-130`). Pano kanalı `suggestion_config`'ten bulunur (`Commands/suggestions.py:132-134`); kanal yoksa hata (`Commands/suggestions.py:135-136`). Orijinal mesaj çekilir; hata olursa kullanıcıya hata döner (`Commands/suggestions.py:138-141`). Veritabanı `status`/`reason` ile güncellenir (`Commands/suggestions.py:143`).
- Embed: yazar guild üyesi ise adı/avatarı, değilse `ID: <author_id>` kullanılır (`Commands/suggestions.py:145-157`). Durum alanı yazılır; `reason` varsa “Staff Feedback” alanı eklenir (`Commands/suggestions.py:158-160`). Mesaj `msg.edit(embed=embed)` ile güncellenir ve onay mesajı atılır (`Commands/suggestions.py:162-165`).
- Kim çağırır: üç inceleme komutu; her biri kendi status/color/status_text değerini geçirir (`Commands/suggestions.py:175-177`, `Commands/suggestions.py:187-189`, `Commands/suggestions.py:199-206`).

##### `suggest_approve` / `suggest_deny` / `suggest_consider` — `Commands/suggestions.py:167-206`

- Üçü de aynı imzayı kullanır: `suggestion_id: int = None`, `reason: str = ""` (keyword-only) (`Commands/suggestions.py:170`, `Commands/suggestions.py:182`, `Commands/suggestions.py:194`). `suggestion_id is None` ise kullanım mesajı (`Commands/suggestions.py:173-174`, `Commands/suggestions.py:185-186`, `Commands/suggestions.py:197-198`).
- `approve`: `_update_status(..., "approved", Color.green(), "✅ Approved", reason)` (`Commands/suggestions.py:175-177`).
- `deny`: `_update_status(..., "denied", Color.red(), "❌ Denied", reason)` (`Commands/suggestions.py:187-189`).
- `consider`: `_update_status(..., "considered", Color.blue(), "🔵 In Consideration", reason)` (`Commands/suggestions.py:199-206`).

#### Komutlar

##### `suggest` (grup) — `Commands/suggestions.py:33-100`

- Ad/kullanım: grup adı `suggest`, `invoke_without_command=True`; kullanım `{prefix}suggest <text>` (`Commands/suggestions.py:33-38`).
- Parametreler: `text: str = None` keyword-only (`Commands/suggestions.py:35`).
- Permissions: grup callback'inde `kumiho_check` yoktur (`Commands/suggestions.py:33-35`); bu dosyadaki tek yetki dallanması, metinsiz çağrıda `manage_guild` ile kurulum view'ini gösterme koşuludur (`Commands/suggestions.py:40-47`).
- Cooldown: `@commands.cooldown(1, 5.0, commands.BucketType.user)` — kullanıcı başına 5 saniyede 1 çağrı (`Commands/suggestions.py:34`). Bu dekoratör yalnızca grup callback'i üzerindedir; alt komut satırlarında ayrı cooldown yoktur (`Commands/suggestions.py:102-104`).
- Akış: metinsiz çağrı yetkiye göre view/kullanım mesajına ayrılır (`Commands/suggestions.py:39-48`); metinli çağrı kanal yapılandırmasını, DB kaydını, kart gönderimini ve `message_id` güncellemesini izler (`Commands/suggestions.py:50-100`).
- DB: `suggestion_config` okuma (`Commands/suggestions.py:52`); `suggestions` insert (`Commands/suggestions.py:63-66`), kimlik seçimi (`Commands/suggestions.py:68-72`), `message_id` update (`Commands/suggestions.py:91`).

##### `suggest channel` — `Commands/suggestions.py:102-115`

- Ad/kullanım: `suggest channel <#channel>` (`Commands/suggestions.py:102-109`). Parametre: `channel: discord.TextChannel = None` (`Commands/suggestions.py:104-106`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:103`). Cooldown: yok (`Commands/suggestions.py:102-105`).
- Akış/DB: `INSERT OR REPLACE INTO suggestion_config (guild_id, channel_id)` yazar ve onay gönderir (`Commands/suggestions.py:111-115`). Dönüş `None`'dır (`Commands/suggestions.py:104-106`).

##### `suggest approve` — `Commands/suggestions.py:167-177`

- Ad/kullanım: `suggest approve <id> [reason]` (`Commands/suggestions.py:167-172`). Parametreler: `suggestion_id: int = None`, `reason: str = ""` (`Commands/suggestions.py:170`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:168`). Cooldown: yok.
- Akış: kimlik yoksa kullanım mesajı; varsa `_update_status` ile `approved`/yeşil/“✅ Approved” (`Commands/suggestions.py:173-177`). DB güncellemesi `_update_status` içindeki `UPDATE suggestions SET status=?, reason=?` sorgusudur (`Commands/suggestions.py:143`).

##### `suggest deny` — `Commands/suggestions.py:179-189`

- Ad/kullanım: `suggest deny <id> [reason]` (`Commands/suggestions.py:179-184`). Parametreler `approve` ile aynıdır (`Commands/suggestions.py:182`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:180`). Cooldown: yok.
- Akış: `_update_status(..., "denied", Color.red(), "❌ Denied", reason)` (`Commands/suggestions.py:185-189`).

##### `suggest consider` — `Commands/suggestions.py:191-206`

- Ad/kullanım: `suggest consider <id> [reason]` (`Commands/suggestions.py:191-196`). Parametreler aynıdır (`Commands/suggestions.py:194`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:192`). Cooldown: yok.
- Akış: `_update_status(..., "considered", Color.blue(), "🔵 In Consideration", reason)` (`Commands/suggestions.py:197-206`).

#### View / listener / hata yolları / riskler

- View: `SuggestionSetupView(self.bot)` `Commands.administration.setup` içinden gecikmeli import edilir; yalnızca `manage_guild` dallanmasında gönderilir (`Commands/suggestions.py:40-47`).
- Listener: yoktur; oylama sayımı bu dosyada yapılmaz, yalnızca 👍/👎 reaksiyonları eklenir (`Commands/suggestions.py:83-86`).
- Hata yolları: yapılandırılmış kanal satırı yoksa (`Commands/suggestions.py:52-56`) veya kanal bulunamazsa (`Commands/suggestions.py:59-61`) öneri kaydedilmeden hata döner. Kart gönderimi/reaksiyon hatasında log + hata mesajı olur (`Commands/suggestions.py:87-89`). `_update_status`'ta öneri yoksa (`Commands/suggestions.py:128-130`), kanal yoksa (`Commands/suggestions.py:132-136`) veya mesaj çekilemezse (`Commands/suggestions.py:138-141`) dönüş yapılır.
- Risk 1 — kimlik geri okuma yarışı: insert sonrası kimlik “aynı guild+yazar, en son satır” sorgusuyla alınır (`Commands/suggestions.py:63-72`); aynı yazarın eşzamanlı iki gönderimi birbirinin kimliğini alabilir. Alternatif olan `lastrowid` bu dosyada kullanılmaz.
- Risk 2 — DB kaydı, Discord gönderiminden önce: satır `pending` olarak insert edilir (`Commands/suggestions.py:63-66`), gönderim başarısız olursa satır `message_id`'siz kalır ve kullanıcıya hata döner (`Commands/suggestions.py:87-89`); temizlik yoktur.
- Risk 3 — durum güncellemesi mesaj düzenlemesinden önce: `_update_status` önce DB'yi günceller (`Commands/suggestions.py:143`), sonra `msg.edit` yapar (`Commands/suggestions.py:162`); edit başarısız olursa DB ile mesaj ayrışır. Ayrıca durum geçişi kısıtlanmaz; dosyada önceki status kontrolü yoktur (`Commands/suggestions.py:128-143`).
- Risk 4 — `message_id` None olabilir: `_update_status`, `int(sg["message_id"])` ile mesaj çeker (`Commands/suggestions.py:139`); Risk 2'deki kayıtta bu dönüşüm hata üretir ve genel `except Exception` bunu “mesaj bulunamadı” olarak kullanıcıya yansıtır (`Commands/suggestions.py:138-141`).
- Risk 5 — yetki tutarsızlığı: kurulum view'i `manage_guild` ile açılırken (`Commands/suggestions.py:40`) kanal ve inceleme komutları owner kontrolü kullanır (`Commands/suggestions.py:103`, `Commands/suggestions.py:168`, `Commands/suggestions.py:180`, `Commands/suggestions.py:192`).
- Risk 6 — doğrulama eksikliği: öneri metni uzunluğu, `reason` uzunluğu ve boşluk denetimi bu dosyada yoktur (`Commands/suggestions.py:35`, `Commands/suggestions.py:170`). Bildirim (öneri sahibine DM) bu dosyada gönderilmez (`Commands/suggestions.py:162-165`).

#### `setup(bot)` — `Commands/suggestions.py:209-210`

- `await bot.add_cog(Suggestions(bot))` çağırır (`Commands/suggestions.py:209-210`).

---

### Commands/forums.py

#### Genel bakış

- Dosya başlığı forum yönetimi için prefix komutlarını tanımlar (`Commands/forums.py:12-14`); `<style>` benzeri ek açıklama yoktur (`Commands/forums.py:1-7`).
- `Forums`, `commands.Cog` alt sınıfıdır; sınıf ve örnek düzeyinde `category = "Yönetim ve Ayarlar"`, `category_emoji = "⚙️"` vardır (`Commands/forums.py:9-19`).
- Depolama yoktur; üç komut da Discord API çağrılarına dayanır (`Commands/forums.py:34-99`). Cooldown hiçbir komutta tanımlı değildir (`Commands/forums.py:22-36`).
- Importlar: `logging`, `discord`, `commands`, `core.checks` içinden yalnızca `kumiho_check` (`Commands/forums.py:1-7`). `log` logger'ı oluşturulur ve hata yollarında kullanılır (`Commands/forums.py:7`, `Commands/forums.py:53`, `Commands/forums.py:76`, `Commands/forums.py:98`).

#### Sınıflar ve fonksiyonlar

| Fonksiyon | Satır | Kim çağırır? | Dönüşü |
|---|---|---|---|
| `Forums.__init__(bot)` | `Commands/forums.py:16-19` | `setup()` (`Commands/forums.py:101-102`) | `None` |
| `Forums.forum_group(ctx)` | `Commands/forums.py:22-32` | Kullanıcı: `forum` grubu | `None` (mesaj gönderir) |
| `Forums.forum_olustur(ctx, *, isim)` | `Commands/forums.py:34-54` | Kullanıcı: `forum_olustur` | `None` (mesaj gönderir) |
| `Forums.forum_mesaj(ctx, forum, baslik, *, icerik)` | `Commands/forums.py:56-77` | Kullanıcı: `forum_mesaj` | `None` (mesaj gönderir) |
| `Forums.forum_sil(ctx, forum)` | `Commands/forums.py:79-99` | Kullanıcı: `forum_sil` | `None` (mesaj gönderir) |
| `setup(bot)` | `Commands/forums.py:101-102` | Bot extension yükleyicisi | `None` (awaitable fonksiyon) |

##### `Forums.__init__` — `Commands/forums.py:16-19`

- Parametre yalnızca `bot` (tip bildirimi yoktur); kategori/emoji ve `self.bot` atar (`Commands/forums.py:16-19`).

##### `forum_group(ctx)` — `Commands/forums.py:22-32`

- Parametre: `ctx: commands.Context` (`Commands/forums.py:24`). Dönüş açık değildir.
- Akış: `Commands.administration.setup` içinden `ForumSetupView` gecikmeli import edilir (`Commands/forums.py:26`); forum sistemi açıklama embed'i bu view ile gönderilir (`Commands/forums.py:27-32`).

##### `forum_olustur(ctx, *, isim)` — `Commands/forums.py:34-54`

- Parametreler: `ctx` (tipsiz) ve keyword-only `isim: str` (`Commands/forums.py:36`). Dönüş açık değildir.
- Akış: `ctx.guild.create_forum_channel(name=isim)` çağrılır; başarı embed'inde `forum_channel.mention` yazılır (`Commands/forums.py:43-49`).
- Hata yolları: `discord.Forbidden` ayrı mesajla karşılanır (`Commands/forums.py:50-51`); genel `Exception` loglanır ve genel hata mesajı gönderilir (`Commands/forums.py:52-54`).

##### `forum_mesaj(ctx, forum, baslik, *, icerik)` — `Commands/forums.py:56-77`

- Parametreler: `forum: discord.ForumChannel`, `baslik: str`, keyword-only `icerik: str` (`Commands/forums.py:58`). Dönüş açık değildir.
- Akış: `forum.create_thread(name=baslik, content=icerik)` çağrılır; dönüşteki `thread_with_message.thread.mention` başarı embed'inde kullanılır (`Commands/forums.py:65-72`).
- Hata yolları: `Forbidden` (`Commands/forums.py:73-74`) ve genel `Exception` loglu genel hata (`Commands/forums.py:75-77`).

##### `forum_sil(ctx, forum)` — `Commands/forums.py:79-99`

- Parametreler: `forum: discord.ForumChannel` (`Commands/forums.py:81`). Dönüş açık değildir.
- Akış: `await forum.delete()` çağrılır; başarı embed'inde `forum.name` yazılır (`Commands/forums.py:88-94`).
- Hata yolları: `Forbidden` (`Commands/forums.py:95-96`) ve genel `Exception` loglu genel hata (`Commands/forums.py:97-99`).

#### Komutlar

##### `forum` (grup) — `Commands/forums.py:22-32`

- Ad/kullanım: grup adı `forum`, alt komutsuz çağrı grup callback'ini çalıştırır (`Commands/forums.py:22-25`). Kullanım: `{prefix}forum`.
- Parametre: yalnızca `ctx` (`Commands/forums.py:24`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:23`). Cooldown: yok (`Commands/forums.py:22-24`).
- Akış: kurulum embed'i + `ForumSetupView(self.bot)` gönderilir (`Commands/forums.py:26-32`). DB: yoktur.

##### `forum_olustur` — `Commands/forums.py:34-54`

- Ad/kullanım: `forum_olustur`, takma adlar `forumkur`, `createforum` (`Commands/forums.py:34-40`). Kullanım: `{prefix}forum_olustur <name>`.
- Parametreler: `isim: str` keyword-only (`Commands/forums.py:36`); dosya içinde eksik/boş isim denetimi yoktur, zorunluluk komut imzasından gelir (`Commands/forums.py:36`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:35`); docstring ayrıca “Server Owner or Administrator” der (`Commands/forums.py:40`) — bu metin ile decorator argümanı farklı katmanlardandır ve `kumiho_check("owner")`'ın tam karşılığı bu dosyada tanımlı değildir.
- Cooldown: yok (`Commands/forums.py:34-36`). DB: yok.
- Akış/hata: `create_forum_channel` → başarı embed'i (`Commands/forums.py:43-49`); `Forbidden` mesajı (`Commands/forums.py:50-51`); genel hata log+mesaj (`Commands/forums.py:52-54`).

##### `forum_mesaj` — `Commands/forums.py:56-77`

- Ad/kullanım: `forum_mesaj`, takma adlar `forum_post`, `forumpost` (`Commands/forums.py:56-62`). Kullanım: `{prefix}forum_mesaj <#forum-channel> "Title" <Content>`.
- Parametreler: `forum: discord.ForumChannel`, `baslik: str`, `icerik: str` (keyword-only) (`Commands/forums.py:58`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:57`); docstring “Server Owner or Administrator” der (`Commands/forums.py:62`). Cooldown: yok. DB: yok.
- Akış: `create_thread(name=baslik, content=icerik)` → thread mention'lı başarı embed'i (`Commands/forums.py:65-72`). Hatalar: `Forbidden` (`Commands/forums.py:73-74`), genel `Exception` (`Commands/forums.py:75-77`).

##### `forum_sil` — `Commands/forums.py:79-99`

- Ad/kullanım: `forum_sil`, takma adlar `forumkapat`, `deleteforum` (`Commands/forums.py:79-85`). Kullanım: `{prefix}forum_sil <#forum-channel>`.
- Parametre: `forum: discord.ForumChannel` (`Commands/forums.py:81`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:80`); docstring “Server Owner or Administrator” der (`Commands/forums.py:85`). Cooldown: yok. DB: yok.
- Akış: `forum.delete()` → isimli onay embed'i (`Commands/forums.py:88-94`). Hatalar: `Forbidden` (`Commands/forums.py:95-96`), genel `Exception` (`Commands/forums.py:97-99`).

#### View / listener / hata yolları / riskler

- View: bu dosyada View sınıfı tanımlanmaz; `ForumSetupView(self.bot)` dış modülden import edilip gönderilir (`Commands/forums.py:26-32`).
- Listener: yoktur (`Commands/forums.py:9-102`).
- Hata yolları ortak deseni izler: önce `discord.Forbidden` için öznitelik mesajı, sonra genel `Exception` için `log.error` + genel hata mesajı (`Commands/forums.py:50-54`, `Commands/forums.py:73-77`, `Commands/forums.py:95-99`). Argüman dönüştürme hataları (ör. forum kanalı bulunamazsa) bu dosyada yakalanmaz.
- Risk 1 — silme onaysız ve geri alınamaz: `forum_sil`, onay istemeden `await forum.delete()` çağırır (`Commands/forums.py:88`).
- Risk 2 — guild varsayımı: `forum_olustur` doğrudan `ctx.guild.create_forum_channel(...)` kullanır; guild kontrolü yoktur (`Commands/forums.py:43`).
- Risk 3 — girdi doğrulaması yokluğu: isim, başlık ve içerik için uzunluk/boşluk denetimi yoktur; hatalar Discord API'sına veya genel `except` yoluna bırakılır (`Commands/forums.py:36`, `Commands/forums.py:58`, `Commands/forums.py:52-54`).
- Risk 4 — docstring/decorator uyumsuzluğu: üç komutun docstring'i “Server Owner or Administrator” derken decorator yalnızca `@kumiho_check("owner")` belirtir (`Commands/forums.py:35-40`, `Commands/forums.py:57-62`, `Commands/forums.py:80-85`).

#### `setup(bot)` — `Commands/forums.py:101-102`

- `await bot.add_cog(Forums(bot))` çağırır (`Commands/forums.py:101-102`).

---

### Çapraz notlar

- Üç dosyada da birincil yetki kapısı `@kumiho_check("owner")` dekoratörüdür: çekilişte dört komutta (`Commands/giveaways.py:130`, `Commands/giveaways.py:142`, `Commands/giveaways.py:198`, `Commands/giveaways.py:221`), önerilerde dört alt komutta (`Commands/suggestions.py:103`, `Commands/suggestions.py:168`, `Commands/suggestions.py:180`, `Commands/suggestions.py:192`) ve forumların tamamında (`Commands/forums.py:23`, `Commands/forums.py:35`, `Commands/forums.py:57`, `Commands/forums.py:80`) vardır; istisnalar `giveaway list` (`Commands/giveaways.py:265-266`) ve ana `suggest` callback'idir (`Commands/suggestions.py:33-35`).
- Tek cooldown `suggest` üzerindedir: kullanıcı başına 5 saniyede 1 (`Commands/suggestions.py:34`); diğer 13 komutta bu dosyalarda cooldown satırı yoktur.
- Kurulum View'ları üç dosyada da gecikmeli import edilir: `GiveawaySetupView` (`Commands/giveaways.py:133`), `SuggestionSetupView` (`Commands/suggestions.py:41`), `ForumSetupView` (`Commands/forums.py:26`).
- Veri katmanları farklıdır: çekilişler JSON dosyası kullanır (`Commands/giveaways.py:24`), öneriler SQLite tabloları kullanır (`Commands/suggestions.py:63-66`, `Commands/suggestions.py:111-114`), forumlar kalıcı veri yazmaz (`Commands/forums.py:34-99`).

---

## Bölüm 10 — AutoMod ve Genel Yardımcılar (`Commands/automod.py`, `Commands/utils.py`)

> Kapsam notu: Bu bölüm yalnızca `Commands/automod.py` (369 satır) ve `Commands/utils.py`
> (319 satır) dosyalarındaki koddan yazılmıştır. Bu iki dosyanın dışındaki davranışlar
> (ör. `core.checks.kumiho_check` iç kontrolünün tam anlamı, `core.utils.json_load/json_save`
> iç implementasyonu, `Commands.administration.setup.AutoModSetupView` görünümü) bu
> dosyalardan **doğrulanamaz**; ilgili yerlerde "bu dosyada tanımlı değil" diye açıkça
> işaretlenmiştir. Kod değiştirilmemiştir.

---

### 1. Dosyaların amacı ve mimari özet

#### 1.1 `Commands/automod.py` — sunucu bazlı otomatik moderasyon

- Dosya başlığı amacı şöyle özetler: "Sunucu bazlı otomatik moderasyon: antilink,
  antispam, antiprofanity" (`Commands/automod.py:5`).
- Kalıcı yapılandırma SQL'de değil, `Data/automod.json` dosyasında tutulur
  (`Commands/automod.py:7-8`); sabit yol `DB_FILE = Path("Data/automod.json")` olarak
  tanımlıdır (`Commands/automod.py:26`).
- Spam geçmişi kalıcı değildir; bellekteki `self.spam_history` sözlüğünde tutulur ve
  bot restart'ında sıfırlanır (`Commands/automod.py:9`, `Commands/automod.py:48`).
- Mimari tek bir Discord.py Cog sınıfından ibarettir: `AutoMod(commands.Cog)`
  (`Commands/automod.py:37`). Cog, bir `on_message` listener'ı ile dört filtreyi
  (antispam → antilink → antiprofanity → antizalgo) sırayla uygular
  (`Commands/automod.py:95-221`).
- Ayar komutları (`automod` komut grubu ve alt komutları) aynı Cog içinde tanımlıdır
  (`Commands/automod.py:225-365`); `automod`'un kendisinin çağrılması, kurulum
  görünümünü (`AutoModSetupView`) gösterir (`Commands/automod.py:229-235`).
- Kayıt (ext yükleme) fonksiyonu `setup(bot)` Cog'u ekler
  (`Commands/automod.py:368-369`).

#### 1.2 `Commands/utils.py` — genel bilgi/araç komutları

- Tek Cog: `Utils(commands.Cog)` (`Commands/utils.py:25`), kategorisi "Genel Araçlar",
  emojisi 🔧 (`Commands/utils.py:26-27`, ayrıca `__init__` içinde tekrar atanır:
  `Commands/utils.py:33-34`).
- Altı komut içerir: `ping` (`Commands/utils.py:39-51`), `owners`
  (`Commands/utils.py:53-65`), `banner` (`Commands/utils.py:67-84`), `avatar`
  (`Commands/utils.py:86-109`), `about` (`Commands/utils.py:111-224`) ve `userinfo`
  (`Commands/utils.py:226-298`).
- Veritabanı kullanmaz; tek dış yapılandırma kaynağı, modül yüklenirken okunan
  `OWNER_ID` ortam değişkenidir (`Commands/utils.py:15-17`).
- Cog'a özel hata yakalayıcısı `cog_command_error` tüm komut hatalarını karşılar
  (`Commands/utils.py:300-315`).
- Kayıt fonksiyonu `setup(bot)` Cog'u ekler (`Commands/utils.py:318-319`).

#### 1.3 Ortak desenler

- İki dosya da `from __future__ import annotations` kullanır
  (`Commands/automod.py:1`, `Commands/utils.py:1`) ve kendi modül logger'ını tanımlar:
  `log = logging.getLogger(__name__)` (`Commands/automod.py:24`, `Commands/utils.py:13`).
- `automod.py`'de logger yalnızca tanımlı olup bu dosyada hiç kullanılmaz
  (`Commands/automod.py:24`); `utils.py`'de ise `about` ve `cog_command_error`
  içinde kullanılır (`Commands/utils.py:189`, `Commands/utils.py:314`).

---

### 2. `Commands/automod.py` — ayrıntılı inceleme

#### 2.1 Modül düzeyi sabitler ve yardımcı fonksiyon

| Öğe | Satır | Açıklama |
|---|---|---|
| `DB_FILE` | `Commands/automod.py:26` | `Path("Data/automod.json")` — tüm ayarların JSON yolu |
| `_DEFAULT` | `Commands/automod.py:27` | Varsayılan şema lambda'sı: `antilink`, `antispam`, `antiprofanity`, `whitelist`, `log_channels`, `ignored_roles` anahtarlarını boş sözlüklerle döndürür |
| `_load()` | `Commands/automod.py:30-34` | JSON'u okuyup eksik anahtarları tamamlar |

- `_load()` parametresizdir, `dict` döndürür (`Commands/automod.py:30`). Önce
  `json_load(DB_FILE)` ile dosyayı okur (`Commands/automod.py:31`), sonra
  `("antilink", "antispam", "antiprofanity", "antizalgo", "whitelist", "log_channels",
  "ignored_roles")` anahtarlarından eksik olanları `setdefault(key, {})` ile ekler
  (`Commands/automod.py:32-33`).
- Önemli tutarsızlık: `_DEFAULT` lambda'sında `antizalgo` yoktur
  (`Commands/automod.py:27`) ama `_load()` bu anahtarı ekler
  (`Commands/automod.py:32`). Ayrıca `_DEFAULT` bu dosya içinde **hiç çağrılmaz**
  (tanımlandığı satır dışında referansı yoktur) — yani işlevsiz/ölü kod adayıdır.
- Import'lar: `kumiho_check` ve `kumiho_app_check` `core.checks`'ten alınır
  (`Commands/automod.py:12`); ancak dosyada yalnızca `kumiho_check` kullanılır,
  `kumiho_app_check` referansı yoktur. `json_load`/`json_save` `core.utils`'tandır
  (`Commands/automod.py:22`). Bu iki yardımcı fonksiyonun iç davranışı (örn. dosya
  yoksa ne döndürdüğü, yazmanın atomik olup olmadığı) **bu dosyadan doğrulanamaz**.

#### 2.2 `AutoMod` sınıfı — alanlar ve kurulum

- Sınıf öznitelikleri: `category = "Moderasyon"`, `category_emoji = "🛡️"`
  (`Commands/automod.py:38-39`); sınıf docstring'i İngilizce tek satırdır
  (`Commands/automod.py:40-42`).
- `__init__(self, bot: commands.Bot) -> None` (`Commands/automod.py:44`):
  - `category`/`category_emoji` sınıf özniteliklerini örnek özniteliği olarak tekrar
    atar (`Commands/automod.py:45-46`).
  - `self.bot = bot` kaydeder (`Commands/automod.py:47`).
  - `self.spam_history: dict[str, dict[str, list[float]]]` — sunucu id → kullanıcı id →
    mesaj zaman damgaları (float) (`Commands/automod.py:48`).
  - `self.invite_regex` — Discord davet desenleri
    (`discord.gg`, `discord.com/invite`, `discordapp.com/invite`) + `IGNORECASE`
    (`Commands/automod.py:50-53`).
  - `self.link_regex` — `https?://<host>.<tld≥2>` deseni + `IGNORECASE`
    (`Commands/automod.py:54-56`).
  - `self.bad_words` — sabit 7 öğelik İngilizce liste:
    `fuck, shit, bitch, bastard, asshole, cunt, dick` (`Commands/automod.py:57-59`).
- `__init__`'te per-desene derleme ve sabit liste dışında başka hazırlık yoktur; DB
  okuması burada yapılmaz (okuma her mesajda `_load()` ile yapılır,
  `Commands/automod.py:103`).

#### 2.3 Yaşam döngüsü: `cog_load` / `cog_unload` / temizlik görevi

- `cog_load` (`Commands/automod.py:61-62`): `cleanup_spam_history` görevini başlatır.
- `cog_unload` (`Commands/automod.py:64-65`): aynı görevi iptal eder.
- `cleanup_spam_history` (`Commands/automod.py:67-76`):
  - `@tasks.loop(minutes=5)` ile 5 dakikada bir çalışır (`Commands/automod.py:67`).
  - `now = time.time()` alır (`Commands/automod.py:69`).
  - Her sunucu/kullanıcı için 4 saniyeden eski zaman damgalarını süzer
    (`Commands/automod.py:72`), boşalan kullanıcı kayıtlarını siler
    (`Commands/automod.py:73-74`), sonra boşalan sunucu kayıtlarını siler
    (`Commands/automod.py:75-76`).
  - Parametre/dönüş: parametresiz coroutine, değer döndürmez
    (`Commands/automod.py:68`). Çağıran: yalnızca `tasks.loop` zamanlayıcısı ve
    `cog_load` (`Commands/automod.py:62`).

#### 2.4 `on_message_edit` listener'ı

- `@commands.Cog.listener()` ile kayıtlıdır (`Commands/automod.py:78`).
- İmza: `on_message_edit(self, before, after)` (`Commands/automod.py:79`).
- Akış: içerik değişmediyse (`before.content == after.content`) erken döner
  (`Commands/automod.py:80-81`); değiştiyse aynı filtre zincirini düzenlenmiş mesaj
  üzerinde çalıştırmak için `await self.on_message(after)` çağırır
  (`Commands/automod.py:82`). Yani düzenleme de yeni mesaj gibi filtrelenir; antispam
  sayacı da düzenleme üzerine işler (bkz. §2.6).

#### 2.5 `_send_log` — moderasyon kayıt kanalı

- İmza: `_send_log(self, guild, data, embed)` (`Commands/automod.py:84`).
- Akış: `guild.id`'yi string'e çevirir (`Commands/automod.py:85`); `data["log_channels"]`
  içinde bu sunucu varsa kanal id'sini okur (`Commands/automod.py:86-87`),
  `guild.get_channel(int(channel_id))` ile **önbellekten** kanal çözer
  (`Commands/automod.py:88`), bulursa embed gönderir (`Commands/automod.py:91`).
- Gönderim hataları yutulur (`except Exception: pass`,
  `Commands/automod.py:90-93`). Kanal bulunamazsa da sessizce hiçbir şey yapmaz
  (`Commands/automod.py:89`).
- Bu dosyada `log_channels`'ı **yazan** hiçbir komut yoktur; yalnızca okunur
  (`Commands/automod.py:86-87`). Ayarı başka bir yerden (örn. kurulum görünümü)
  yazılıyor olabilir — bu dosyadan doğrulanamaz.

#### 2.6 `on_message` — ana filtre zinciri

İmza: `on_message(self, message: discord.Message) -> None`
(`Commands/automod.py:96`), `@commands.Cog.listener()`
(`Commands/automod.py:95`). Çağıranlar: Discord olay sistemi ve
`on_message_edit` (`Commands/automod.py:82`).

**Ortak ön adımlar:**

1. Bot yazar veya DM (`message.guild` yok) ise erken dönüş
   (`Commands/automod.py:97-98`).
2. `manage_messages` yetkisine sahip yazar (staff) muaf tutulur
   (`Commands/automod.py:100-101`).
3. Her mesajda `_load()` ile JSON yeniden okunur (`Commands/automod.py:103`);
   `g_id`/`u_id` string id'lere çevrilir (`Commands/automod.py:104-105`).
4. `ignored_roles` kontrolü: sunucu için tanımlı görmezden gelinen rol, yazarın
   rollerinden biriyle eşleşirse mesaj tamamen atlanır (`Commands/automod.py:107-111`).
   Bu dosyada `ignored_roles`'ı yazan komut yoktur (yalnızca okunur).

**1) Antispam** (`Commands/automod.py:113-143`):

- `data["antispam"].get(g_id, False)` açıksa çalışır (`Commands/automod.py:114`).
- Zaman damgası eklenip 4 saniyeden eskiler budanır
  (`Commands/automod.py:115-120`).
- Sayaç ≥ 5 ise: mesaj silinir (`Commands/automod.py:122-125`),
  yazar 10 dakika timeout yer (`Commands/automod.py:127-129`), kanala uyarı mesajı
  atılır (`Commands/automod.py:130-132`) ve `_send_log` ile kayıt embed'i gönderilir
  (`Commands/automod.py:133-138`).
- Timeout/gönderim bloğu hata verirse yedek yol: kanala "please stop spamming!"
  mesajı atılır (`Commands/automod.py:139-142`).
- Her durumda `return` ile zincir sonlandırılır (`Commands/automod.py:143`).
- Not: tetiklenme sonrası geçmiş temizlenmez; sonraki mesajlarda sayaç hâlâ ≥5
  olacağından her mesajda silme+timeout tekrar denenir (4 saniyelik pencere dolana dek).

**2) Antilink** (`Commands/automod.py:145-180`):

- Açık ise içerikte `link_regex` veya `invite_regex` aranır (`Commands/automod.py:146-148`).
- Whitelist mantığı yalnızca **normal linklerde** işler: davet deseni eşleşmişse
  whitelist hiç değerlendirilmez (`Commands/automod.py:150-151`); eşleşmemişse ilk
  link eşleşmesinin domain kısmı (`http(s)://` sökülüp `/` öncesi, küçük harf)
  çıkarılır (`Commands/automod.py:152-160`) ve whitelist öğelerinden biri domain
  içinde **substring** olarak geçerse mesaj muaf olur
  (`Commands/automod.py:161-164`). Yani eşleştirme tam domain değil alt-dizge eşleşmesidir.
- Muaf değilse: mesaj silinir, 5 saniye görünen uyarı atılır
  (`Commands/automod.py:167-171`), log embed'i (içerik dahil) gönderilir
  (`Commands/automod.py:172-177`).
- Tüm blok `try/except Exception: pass` içindedir; hata olsa bile `return` çalışır
  (`Commands/automod.py:166-180`).

**3) Antiprofanity** (`Commands/automod.py:182-202`):

- Açık ise içerik küçük harfe çevrilir ve `[\W_]+` silinerek "temiz" sürüm üretilir
  (`Commands/automod.py:184-185`).
- `bad_words` listesindeki ilk eşleşen kelime (temiz içerik içinde substring) aranır
  (`Commands/automod.py:186`); bulunursa silme + 5 saniyelik uyarı + log embed'i
  (yakalanan kelime dahil) (`Commands/automod.py:188-199`) ve `return`
  (`Commands/automod.py:202`).
- Harf/rakam dışı karakterlerin tamamen silinmesi sebebiyle (örn. `f.u.c.k` → `fuck`)
  boşluklu/ayrılmış yazımlar da yakalanır; tersine masum alt dizgeler de eşleşebilir
  (bkz. Riskler).

**4) Antizalgo** (`Commands/automod.py:204-221`):

- `data.get("antizalgo", {}).get(g_id, False)` açıksa, ardışık 4+ birleştirici
  diakritik karakter (`[\u0300-\u036f]{4,}`) aranır (`Commands/automod.py:205-206`).
- Bulunursa silme + uyarı + log (`Commands/automod.py:208-218`) ve `return`
  (`Commands/automod.py:221`).

Zincir sırası kesindir: antispam tetiklenirse antilink/profanity denenmez, vb.
(her dal kendi `return`'ü ile biter: `Commands/automod.py:143`, `:180`, `:202`, `:221`).

#### 2.7 Komutlar (`automod` grubu ve alt komutları)

Tüm komutlar `@kumiho_check("owner")` ile korunur
(`Commands/automod.py:226`, `:249`, `:264`, `:279`, `:294`, `:309`, `:321`, `:345`).
Komut docstring'lerinde yetki "Server Owner or Administrator" olarak yazsa da
(`Commands/automod.py:228`, `:256`) dekoratör argümanı yalnızca `"owner"`'dır;
`kumiho_check("owner")`'ın tam mantığı `core/checks.py`'dedir ve **bu dosyalardan
doğrulanamaz**. Hiçbirinde cooldown veya alias yoktur.

##### `automod_group` — ana grup (`Commands/automod.py:225-235`)

- `@commands.group(name="automod", invoke_without_command=True)`
  (`Commands/automod.py:225`): alt komutsuz çağrı bunu çalıştırır.
- Çağıran: kullanıcı komutu. Parametre: yalnızca `ctx`.
- Akış: `Commands.administration.setup` içinden `AutoModSetupView`'i **fonksiyon içi
  import** ile alır (`Commands/automod.py:229`), kurulum embed'i + bu view ile yanıt
  gönderir (`Commands/automod.py:230-235`). View'ın kendisi bu dosya dışında tanımlıdır.

##### `_toggle(ctx, key, action)` — ortak yardımcı (`Commands/automod.py:237-246`)

- Komut değildir; aşağıdaki dört `automod <modül>` komutu tarafından çağırılır.
- Parametreler: `ctx`, JSON anahtarı (`key`), kullanıcı girdisi (`action`).
- Akış: `action` `enable`/`disable` değilse kullanım embed'i döndürür
  (`Commands/automod.py:238-239`); değilse `_load()` → `data[key][guild_id] = state`
  → `json_save(DB_FILE, data)` (`Commands/automod.py:240-243`), sonra "Aktif"/"Devre
  Dışı" durumunu bildiren embed gönderir (`Commands/automod.py:244-246`).
- `ctx.guild` varsayılır (`Commands/automod.py:242`); DM'den çağrılırsa
  `AttributeError` üretir (koruma yoktur).

##### Alt komutlar: antilink / antispam / antiprofanity / antizalgo

| Komut | Satır | `_toggle` anahtarı | Parametre |
|---|---|---|---|
| `automod antilink [action]` (`automod_antilink`) | `Commands/automod.py:248-261` | `"antilink"` (`:261`) | `action: str = None` |
| `automod antispam [action]` (`automod_antispam`) | `Commands/automod.py:263-276` | `"antispam"` (`:276`) | `action: str = None` |
| `automod antiprofanity [action]` (`automod_antiprofanity`) | `Commands/automod.py:278-291` | `"antiprofanity"` (`:291`) | `action: str = None` |
| `automod antizalgo [action]` (`automod_antizalgo`) | `Commands/automod.py:293-306` | `"antizalgo"` (`:306`) | `action: str = None` |

Ortak akış (dördünde de aynı): `action` yoksa kullanım embed'i
(`Commands/automod.py:259-260` vb.), varsa `_toggle(...)` çağrısı
(`Commands/automod.py:261` vb.). Kullanım: `{prefix}automod antilink enable`
(`Commands/automod.py:255`, `:257`).

##### `whitelist_group` — alt grup (`Commands/automod.py:308-318`)

- `@automod_group.group(name="whitelist", invoke_without_command=True)`
  (`Commands/automod.py:308`).
- Alt komutsuz çağrı kullanım embed'i gönderir (`Commands/automod.py:318`);
  örnek domain `google.com` verilir (`Commands/automod.py:318`).

##### `whitelist_add` (`Commands/automod.py:320-342`)

- Komut: `automod whitelist add [domain]` (`Commands/automod.py:320-322`).
- Akış: domain yoksa kullanım embed'i (`Commands/automod.py:331-332`); varsa
  küçük harf + trim uygulanır (`Commands/automod.py:335`), sunucu listesi
  `setdefault` ile açılır (`Commands/automod.py:336`), yoksa eklenip `json_save`
  (`Commands/automod.py:338-340`), varsa "Zaten Mevcut" hatası
  (`Commands/automod.py:341-342`).

##### `whitelist_remove` (`Commands/automod.py:344-365`)

- Komut: `automod whitelist remove [domain]` (`Commands/automod.py:344-346`).
- Akış: domain yoksa kullanım embed'i (`Commands/automod.py:355-356`); varsa
  küçük harf + trim (`Commands/automod.py:359`), listede varsa çıkarılır + kesin
  `json_save` (`Commands/automod.py:360-363`), yoksa "Bulunamadı" hatası
  (`Commands/automod.py:364-365`).

#### 2.8 Veri modeli (`Data/automod.json`)

- Şema: `{ "antilink": {guild_id: bool}, "antispam": {...}, "antiprofanity": {...},
  "antizalgo": {...}, "whitelist": {guild_id: [domain, ...]}, "log_channels":
  {guild_id: channel_id}, "ignored_roles": {guild_id: role_id} }` — anahtar kümesi
  `_load()`'dan gelir (`Commands/automod.py:32`), varsayılan şema `_DEFAULT`'tandır
  (`Commands/automod.py:27`).
- Okuma: her `on_message`'da bir kez (`Commands/automod.py:103`) ve her ayar
  komutunda bir kez (`Commands/automod.py:240`, `:333`, `:357`).
- Yazma: yalnızca `_toggle` (`Commands/automod.py:243`), `whitelist_add`
  (`Commands/automod.py:339`) ve `whitelist_remove` (`Commands/automod.py:362`)
  `json_save(DB_FILE, data)` çağırır. Dosyanın tamamı her seferinde yeniden yazılır.
- `log_channels` ve `ignored_roles` bu dosyada hiç yazılmaz (bkz. §2.5, §2.6);
  değerleri yalnızca `_send_log` (`Commands/automod.py:86-87`) ve `on_message`
  (`Commands/automod.py:108-110`) okur.

#### 2.9 `automod.py` — veri akışı özeti

```
Discord mesajı ──► on_message (staff/bot/DM muafiyeti)
                  │
                  ├─ ignored_roles? ──evet──► dur
                  ├─ antispam? (4 sn'de ≥5) ──► sil + 10dk timeout + log → dur
                  ├─ antilink? (+whitelist substring kontrolü) ──► sil + log → dur
                  ├─ antiprofanity? ──► sil + log → dur
                  └─ antizalgo? ──► sil + log → dur
on_message_edit ──┘ (içerik değişmişse aynı zinciri yeniden çalıştırır)
```

---

### 3. `Commands/utils.py` — ayrıntılı inceleme

#### 3.1 Modül düzeyi

- `_OWNER_IDS` (`Commands/utils.py:15-17`): `OWNER_ID` ortam değişkeni modül
  yüklenirken virgülle bölünüp strip edilir; ID'ler **string** tutulur, `int`'e çevrim
  yalnızca `owners` komutu içinde yapılır (`Commands/utils.py:61`). Ortam değişkeni
  çalışma sırasında değişirse liste güncellenmez (modül yüklemede sabitlenir).
- `_KUMIHO_BANNER` (`Commands/utils.py:19-22`): sabit CDN banner URL'si; `ping`
  embed'inde görsel olarak kullanılır (`Commands/utils.py:50`).
- Import'lar: `discord`, `psutil`, `asyncio`, `json`, `platform`, `os`, `time`
  (`Commands/utils.py:2-11`). `json` (`Commands/utils.py:10`) dosyada kullanılmaz.

#### 3.2 `Utils` sınıfı ve `__init__`

- `__init__(self, bot)` (`Commands/utils.py:32`): `category`/`category_emoji`
  tekrar atanır (`Commands/utils.py:33-34`), `self.bot = bot`
  (`Commands/utils.py:35`), `self.bot_start_time = time.time()` — `about` komutundaki
  uptime hesabının başlangıcıdır (`Commands/utils.py:36`,
  `Commands/utils.py:116`).
- Tip ipucu yoktur (parametrelerde annotation yok; `Commands/utils.py:32`).

#### 3.3 `ping` (`Commands/utils.py:39-51`)

- `@commands.command()` (`Commands/utils.py:39`), alias yok.
- Cooldown: `@commands.cooldown(1, 5.0, commands.BucketType.user)` — kullanıcı başına
  5 saniyede 1 (`Commands/utils.py:40`).
- Akış: `round(self.bot.latency * 1000)` ms gecikmeyi embed'e yazar
  (`Commands/utils.py:45-49`), banner görselini ekler (`Commands/utils.py:50`),
  gönderir (`Commands/utils.py:51`).

#### 3.4 `owners` (`Commands/utils.py:53-65`)

- Komut adı `owners`, alias `["owner"]` (`Commands/utils.py:53`).
- Cooldown: 1/5 sn, kullanıcı bazlı (`Commands/utils.py:54`).
- Akış: `_OWNER_IDS` içindeki her ID için `ctx.bot.get_user(int(user_id))` ile
  **önbellekten** kullanıcı çeker (`Commands/utils.py:60-62`); bulunamazsa
  `Unknown User (<id>)` yazılır (`Commands/utils.py:62`). Liste boşsa
  "No owners found." (`Commands/utils.py:63-64`); değilse virgüllü isim listesi
  gönderilir (`Commands/utils.py:65`).
- Not: `get_user` yalnızca botun önbelleğindeki kullanıcılardır; fetch yapmaz —
  botla aynı sunucuda olmamış sahip "Unknown User" görünür (kodda fetch yoktur,
  `Commands/utils.py:61`).

#### 3.5 `banner` (`Commands/utils.py:67-84`)

- `@commands.command()` (`Commands/utils.py:67`), alias yok.
- Cooldown: 1/5 sn kullanıcı bazlı (`Commands/utils.py:68`).
- Parametre: `member: discord.Member = None` (`Commands/utils.py:69`);
  verilmezse `ctx.author` kullanılır (`Commands/utils.py:71`).
- Akış: `await self.bot.fetch_user(member.id)` ile tam kullanıcı çekilir
  (`Commands/utils.py:72`) — bu bir API çağrısıdır ve etrafında `try/except` yoktur.
  `user.banner` varsa format (animasyonluysa `gif`, değilse `png`) seçilip embed'e
  link + görsel konur (`Commands/utils.py:73-82`); yoksa "No banner found."
  (`Commands/utils.py:83-84`).

#### 3.6 `avatar` (`Commands/utils.py:86-109`)

- Komut adı `avatar`, alias'lar `["pfp", "profile picture"]`
  (`Commands/utils.py:86-88`). Boşluklu alias `profile picture`, Discord.py'nin
  tek-token komut ayrıştırmasıyla normalde eşleşmez (alias yalnızca içeride saklanır;
  çağrı biçimi yine de boşluk içerdiğinden tetiklenmesi beklenmez).
- Cooldown: 1/5 sn kullanıcı bazlı (`Commands/utils.py:89`).
- Parametre: `member: discord.Member = None` → varsayılan yazar
  (`Commands/utils.py:90`, `:92`).
- Akış: `member.display_avatar` (sunucu avatarı dahil görünen) ve `member.avatar`
  (global) alınır (`Commands/utils.py:94-95`); global URL, avatar yoksa görünenle
  aynı olur (`Commands/utils.py:101`); embed'e her iki link ve **görünen** avatar
  görseli konur (`Commands/utils.py:97-109`).

#### 3.7 `about` (`Commands/utils.py:111-224`)

- Komut adı `about`, alias'lar `["botinfo", "stats"]` (`Commands/utils.py:111`).
- Cooldown: 1/5 sn kullanıcı bazlı (`Commands/utils.py:112`).
- Parametresizdir (`Commands/utils.py:113`).
- Akış:
  1. Uptime: `time.time() - self.bot_start_time` saniyesi gün/saat/dk/sn'ye bölünür
     (`Commands/utils.py:116-121`).
  2. Süreç istatistiği (PM2 uygulamaları): `psutil.process_iter(['cmdline'])` ile tüm
     süreçler taranır (`Commands/utils.py:124-131`); komut satırında
     `main.py`+`python` → "Kumiho-Bot", `uvicorn`+`main:app` → "Kumiho-API",
     `processcontainerfork`+`node` veya `vite` → "Kumiho-Dashboard" eşlenir
     (`Commands/utils.py:140-145`). İlk geçişte `cpu_percent(interval=None)` +
     RSS MB toplanır (`Commands/utils.py:150-153`).
  3. `await asyncio.sleep(0.5)` sonra **ikinci tam tarama** yapılır
     (`Commands/utils.py:158-181`); bu sefer CPU değeri toplanmaz, **üzerine yazılır**
     (`Commands/utils.py:177-179`) — ilk geçişteki toplam atılır.
  4. Satırlar `• **İsim**: \`%x.x\` CPU | \`%y.y\` MB RAM` biçiminde birleştirilir
     (`Commands/utils.py:183-187`).
  5. Herhangi bir hata olursa loglanıp istatistik alanı boş bırakılır
     (`Commands/utils.py:188-190`).
  6. Embed alanları: kütüphane sürümü (`Commands/utils.py:197-199`), Python sürümü
     (`:200-202`), OS (`:203`), PM2 istatistiği veya yoksa host CPU/RAM yüzdesi
     fallback'i (`:205-209`), uptime (`:210`), sunucu sayısı (`:211-213`), toplam
     üye sayısı (`:214-218`), ping (`:219-223`), bot avatarı thumbnail
     (`:196`), gönderim (`:224`).

#### 3.8 `userinfo` (`Commands/utils.py:226-298`)

- Komut adı `userinfo`, alias'lar `["ui", "whois"]` (`Commands/utils.py:226`).
- Cooldown: 1/5 sn kullanıcı bazlı (`Commands/utils.py:227`).
- Parametre: `member: discord.Member = None` → varsayılan yazar
  (`Commands/utils.py:228`, `:230`).
- Akış:
  - Avatar URL'si, isim, ID (`Commands/utils.py:232-234`).
  - Durum emojileri sözlüğü (`online/idle/dnd/offline`) ve `member.status`
    eşleşmesi (`Commands/utils.py:236-243`); bilinmeyen durumda offline varsayılır.
  - Aktivite adı (`member.activity.name` veya "None") duruma eklenir
    (`Commands/utils.py:244-245`).
  - Hesap oluşturma ve sunucuya katılma zamanları Discord zaman biçimiyle
    (`<t:...:F>` + `<t:...:R>`) basılır; `joined_at` yoksa "N/A"
    (`Commands/utils.py:247-252`).
  - Anahtar yetkiler: `administrator, manage_guild, manage_roles, manage_channels,
    kick_members, ban_members` kontrol edilip etiket listesine çevrilir
    (`Commands/utils.py:254-267`); hiçbiri yoksa "Standard Member".
  - Roller: `reversed(member.roles[1:])` — `@everyone` ([0]) atlanır, ters sırada
    mention listesi (`Commands/utils.py:269-270`).
  - Renk: üye rengi 0 ise blurple (`Commands/utils.py:272`).
  - Embed alanları ve gönderim (`Commands/utils.py:274-298`).

#### 3.9 `cog_command_error` (`Commands/utils.py:300-315`)

- İmza: `cog_command_error(self, ctx, error)` (`Commands/utils.py:300`); Discord.py
  bu Cog'un komut hatalarını buraya yönlendirir.
- Dallanmalar:
  - `MissingPermissions` → "You do not have permission to use this command."
    (`Commands/utils.py:302-304`).
  - `BotMissingPermissions` → "I do not have permission to do that."
    (`Commands/utils.py:305-307`).
  - `CommandOnCooldown` → kalan süre (`error.retry_after`, 1 ondalık) ile mesaj
    (`Commands/utils.py:308-312`).
  - Diğer her şey: `log.exception(...)` ile tam traceback loglanır ve kullanıcıya
    genel hata mesajı gönderilir (`Commands/utils.py:314-315`).
- Bu dosyadaki komutlarda permission check dekoratörü yoktur; ilk iki dal bu Cog'da
  fiilen yalnızca başka dekoratör/discord tarafı kontrol üretirse çalışır.

#### 3.10 `utils.py` — veri akışı özeti

- Kalıcı veri yoktur. Girdi kaynakları: Discord bağlamı (`ctx`, `member`),
  `bot.latency` (`Commands/utils.py:47`, `:221`), `bot.guilds` (`:212`, `:216`),
  `psutil` süreç taraması (`:131`, `:160`), ortam değişkeni `_OWNER_IDS`
  (`:15-17`, `:60`). Çıktı: yalnızca embed/metin mesajları.

---

### 4. Komut matrisi

#### `automod.py`

| Komut | Alias | Cooldown | Yetki kontrolü | Satır |
|---|---|---|---|---|
| `automod` (grup) | — | — | `@kumiho_check("owner")` | `Commands/automod.py:225-226` |
| `automod antilink` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:248-249` |
| `automod antispam` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:263-264` |
| `automod antiprofanity` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:278-279` |
| `automod antizalgo` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:293-294` |
| `automod whitelist` (grup) | — | — | `@kumiho_check("owner")` | `Commands/automod.py:308-309` |
| `automod whitelist add` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:320-321` |
| `automod whitelist remove` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:344-345` |

#### `utils.py`

| Komut | Alias | Cooldown | Yetki kontrolü | Satır |
|---|---|---|---|---|
| `ping` | — | 1/5 sn kullanıcı | yok | `Commands/utils.py:39-40` |
| `owners` | `owner` | 1/5 sn kullanıcı | yok | `Commands/utils.py:53-54` |
| `banner` | — | 1/5 sn kullanıcı | yok | `Commands/utils.py:67-68` |
| `avatar` | `pfp`, `profile picture` | 1/5 sn kullanıcı | yok | `Commands/utils.py:86-89` |
| `about` | `botinfo`, `stats` | 1/5 sn kullanıcı | yok | `Commands/utils.py:111-112` |
| `userinfo` | `ui`, `whois` | 1/5 sn kullanıcı | yok | `Commands/utils.py:226-227` |

---

### 5. Riskler ve bilinen zayıflıklar

#### `automod.py`

1. **Her mesajda disk okuma** — `on_message` her çağrıda `_load()` ile JSON'u
   diskten okur (`Commands/automod.py:103`); yoğun sunucularda G/Ç yükü ve gecikme
   yaratır, ayrıca okuma sırasında yazma yapılırsa tutarsız anlık görüntü görülebilir.
   `json_save` tüm dosyayı üzerine yazar (`Commands/automod.py:243`, `:339`, `:362`);
   eşzamanlı iki ayar komutu birbirinin değişikliğini ezebilir (kilit/atomic write
   bu dosyada yoktur).
2. **Whitelist substring zaafı** — domain kontrolü `wd in domain` alt-dizge
   eşleşmesidir (`Commands/automod.py:162`): `google.com` whitelist'teyken
   `evilgoogle.com` veya `google.com.evil.com` gibi domainler de muaf olur.
   Ayrıca davet linkleri whitelist'ten **hiç** muaf olamaz
   (`Commands/automod.py:151`) — tasarım tercihi, ama belgelenmemiş davranış.
3. **Antiprofanity yanlış pozitifleri** — temiz içerikte substring araması
   (`Commands/automod.py:185-186`), kötü kelimeyi alt-dizge olarak içeren masum
   kelimeleri de yakalar (ör. liste kelimesi `dick` içeren sözcükler). Liste yalnızca
   7 sabit İngilizce sözcükten ibarettir (`Commands/automod.py:57-59`); Türkçe küfür
   kapsamı yoktur.
4. **Antispam tetik sonrası geçmiş temizlenmez** — eşik aşıldıktan sonra her yeni
   mesaj, 4 saniyelik pencere boşalmadan silme+timeout döngüsünü tekrarlar
   (`Commands/automod.py:121-143`); ayrıca düzenleme de spam sayacını artırır
   (`Commands/automod.py:82` → `:117`).
5. **`ctx.guild` varsayımı** — `_toggle` (`Commands/automod.py:242`) ve whitelist
   komutları (`Commands/automod.py:334`, `:358`) DM bağlamında `None` üzerinde
   işlem yapar; bu kullanımda `AttributeError` ile `cog_command_error`'a (başka
   Cog'larda varsa) düşer — bu dosyada kendi hata yakalayıcısı yoktur.
6. **Sessiz hata yutma** — log gönderimi (`Commands/automod.py:92-93`), antilink
   (`:178-179`), profanity (`:200-201`) ve zalgo (`:219-220`) bloklarındaki tüm
   hatalar `pass` ile yutulur; moderasyon eylemi başarısız olsa bile kullanıcıya
   geri bildirim yok, log da yok. Antispam bunu kısmen telafi eder
   (`Commands/automod.py:139-142`).
7. **Link deseni darlığı** — `link_regex` yalnızca `http(s)://` ile başlayan ve
   `.` + ≥2 harf TLD içeren adresleri yakalar (`Commands/automod.py:54-56`);
   çıplak `discord.gg/...` dışındaki çıplak domainler (`site.com` gibi) yakalanmaz.
8. **Yarım yazılı yapılandırma şeması** — `log_channels` ve `ignored_roles` yalnızca
   okunur; yazan komut bu dosyada olmadığı için ayarlar yalnızca dışarıdan (kurulum
   görünümü vb.) yazılabiliyorsa anlamlıdır. `_DEFAULT`'taki `antizalgo` eksikliği ve
   `_DEFAULT`'un hiç kullanılmaması şema yönetiminin dağınık olduğunu gösterir
   (`Commands/automod.py:27`, `:32`).
9. **`_load` bozuk JSON davranışı belirsiz** — `json_load`'un hata davranışı bu
   dosyadan görülemez; `_load` çevresinde `try/except` yoktur
   (`Commands/automod.py:30-34`), bozuk dosya her mesajda exception zinciri yaratabilir.
10. **Oturum kaybında spam geçmişi sıfırlanır** — bilinçli tasarım
    (`Commands/automod.py:9`) ama restart, spam yapanı anında affeder; temizlik
    görevi 5 dakikada bir çalıştığı için boş kayıtlar arada büyüyebilir
    (`Commands/automod.py:67-76`).

#### `utils.py`

1. **`banner`'da korumasız API çağrısı** — `fetch_user` etrafında hata yakalama yok
   (`Commands/utils.py:72`); kullanıcı bulunamazsa/rate-limit olursa exception
   `cog_command_error`'a düşer (`Commands/utils.py:314-315`).
2. **`owners` önbellek sınırı** — `get_user` yalnızca önbellek kullanıcısında isabet
   eder (`Commands/utils.py:61`); ortak sunucuda olmayan sahip için "Unknown User"
   basılır. Ayrıca `_OWNER_IDS` modül yükleme anında donar (`Commands/utils.py:15-17`);
   ID değişikliği restart gerektirir, bozuk/boş env sessizce boş liste üretir
   ve komut "No owners found." der (`Commands/utils.py:63-64`).
3. **`about` CPU ölçüm kusuru** — ikinci tarama CPU'yu `+=` yerine `=` ile ezer
   (`Commands/utils.py:179`), ilk taramanın toplamı kaybolur; ayrıca iki tarama
   farklı `psutil` process nesneleri olabileceğinden `cpu_percent(interval=None)`
   karşılaştırması süreç başına tutarsız olabilir. RAM yalnızca ilk geçişten gelir
   (`Commands/utils.py:151`), CPU ikinci geçişten — ikisi farklı anların ölçümüdür.
   Komut ayrıca en az 0,5 sn bloke eder (`Commands/utils.py:158`) ve tüm süreç
   tablosunu iki kez tarar (`:131`, `:160`) — cooldown bunu kısmen dengeler.
4. **`about` fallback'inde gizlilik** — PM2 eşleşmesi bulunamazsa host CPU/RAM
   yüzdeleri herkese açık embed'e basılır (`Commands/utils.py:208-209`); sunucu
   bilgisi sızıntısı olarak değerlendirilebilir. Komutun yetki kontrolü yoktur.
5. **`userinfo` DM riski** — `ctx.author` DM'de `Member` değildir; varsayılan
   parametre dalı (`Commands/utils.py:230`) `joined_at`/`guild_permissions`/
   `roles` erişiminde (`Commands/utils.py:248-269`) `AttributeError` üretebilir.
   Aynı risk `avatar`/`banner` için de geçerli (`Commands/utils.py:71`, `:92`)
   ama bu ikisi yalnızca avatar/banner alanları kullandığı için DM'de genelde çalışır.
6. **`avatar` boşluklu alias** — `"profile picture"` alias'ı tek-token ayrıştırmayla
   çağrılamaz (`Commands/utils.py:87`); ölü alias adayıdır.
7. **`about` thumbnail varsayımı** — `self.bot.user.display_avatar.url`
   (`Commands/utils.py:196`), bot cached değilse `None` erişimi üretir.
8. **`cog_command_error` geniş yakalama** — bilinmeyen tüm hatalar kullanıcıya genel
   mesaj + log ile kapanır (`Commands/utils.py:314-315`); cooldown mesajındaki
   `error.retry_after` biçimi (`:310`) Discord.py sürümüne bağımlıdır.

---

### 6. Geliştirici notları (değişiklik yaparken)

- Yeni filtre eklerken sıra önemlidir: dallar `on_message` içinde erken `return`
  ile biter (`Commands/automod.py:143`, `:180`, `:202`, `:221`); yeni filtre zincirin
  sonuna eklenmeli ve kendi `return`'üne sahip olmalıdır.
- Yeni ayar anahtarı eklerken `_load()`'daki anahtar listesine
  (`Commands/automod.py:32`) mutlaka eklenmelidir; `_DEFAULT` (`:27`) halihazırda
  `antizalgo`'yu içermediği için tek kaynak olarak kullanılmamalıdır.
- Ayar yazan her yeni komut `_toggle` desenini izlemeli: `_load` → değiştir →
  `json_save(DB_FILE, data)` (`Commands/automod.py:240-243`) ve `@kumiho_check("owner")`
  (`Commands/automod.py:249` vb.).
- `Utils`'a yeni komut eklerken desen: `@commands.command(...)` +
  `@commands.cooldown(1, 5, commands.BucketType.user)`
  (`Commands/utils.py:40`, `:89`, `:112:, `:227`); hata mesajları otomatik olarak
  `cog_command_error`'dan geçer (`Commands/utils.py:300-315`).
- Spam zaman penceresi (4 sn / 5 mesaj) iki yerde tanımlıdır:
  `on_message` (`Commands/automod.py:119`, `:121`) ve temizlik görevi
  (`Commands/automod.py:72`) — biri değiştirilirken diğeri de güncellenmelidir.

---

## 11 — Owner, NSFW, RoleSync ve administration paketi

Bu bölüm yalnızca şu dört dosyanın tam içeriğine dayanır: `Commands/owner.py` (219 satır), `Commands/nsfw.py` (84 satır), `Commands/role_sync.py` (70 satır) ve `Commands/administration/__init__.py` (6 satır). Bu dosyaların dışında tanımlanan yardımcıların (ör. veritabanı sınıfı, `Economy` cog'u, `core.checks.kumiho_check`) iç davranışı burada doğrulanmaz; yalnızca bu dosyalardaki çağrı biçimleri ve koşulları belgelenir.

### 1. `Commands/owner.py`

#### 1.1 Modül amacı ve genel tanımlar

- Modül docstring'i dosyayı "Premium developer / sunucu sahibi komut paketi" olarak tanımlar; ban sisteminin JSON yerine SQL tabloları (`bot_bans`, `eco_bans`) kullandığını ve ekonomi coin işlemlerinin `Economy` cog'u üzerinden yapıldığını belirtir (`Commands/owner.py:2-12`).
- Bağımlılıklar: `logging`/`os` (`Commands/owner.py:14-15`), `discord` ve `discord.ext.commands` (`Commands/owner.py:17-18`); modül logger'ı `log = logging.getLogger(__name__)` (`Commands/owner.py:20`).
- `_EXTRA_ADMINS = os.getenv("EXTRA_ADMIN_IDS", "")` — ortam değişkeni modül yüklenirken bir kez okunur (`Commands/owner.py:22`).
- `_ALLOWED_IDS: frozenset[int]` — virgülle ayrılmış, yalnızca `isdigit()` olan parçalar `int`'e çevrilerek donmuş kümeye alınır; rakam olmayan parçalar sessizce elenir (`Commands/owner.py:23`). Bu küme yalnızca `cog_check` tarafından kullanılır (`Commands/owner.py:46`).

#### 1.2 `Owner` sınıfı

- `class Owner(commands.Cog)` (`Commands/owner.py:26`); sınıf nitelikleri `category = "Yönetim ve Ayarlar"` ve `category_emoji = "⚙️"` (`Commands/owner.py:27-28`), sınıf docstring'i "Premium developer and server owner command suite." (`Commands/owner.py:29-31`).
- `__init__(self, bot: commands.Bot)` (`Commands/owner.py:33-36`): aynı `category`/`category_emoji` değerlerini örnek niteliği olarak yeniden yazar ve `self.bot = bot` atar; başka durum tutmaz.
- `db` property (`Commands/owner.py:39-41`): her erişimde `self.bot.db` döner; bu cog'daki tüm veritabanı çağrıları bu property üzerinden yapılır.

##### 1.2.1 `cog_check(ctx)` — yetki kapısı (`Commands/owner.py:45-59`)

- Amaç: `Owner` cog'undaki tüm komutlardan önce çalışır (dosya içi yorumu: "Auth check", `Commands/owner.py:43`).
- Kabul koşulları, sırasıyla:
  1. `ctx.author.id in _ALLOWED_IDS` ise `True` döner (`Commands/owner.py:46-47`).
  2. `OWNER_ID` ortam değişkeni her çağrıda yeniden okunur, virgülle bölünüp boşlar atılır; yazar kimliği dizge olarak bu listede varsa `True` döner (`Commands/owner.py:49-51`). Not: bu yol `_ALLOWED_IDS`'ten farklı olarak modül yükleme anına değil, çağrı anına bağlıdır.
  3. `await self.bot.is_owner(ctx.author)` `True` ise kabul eder; bu çağrıdaki her istisna yutulur (`except Exception: pass`) ve kontrol sonraki adıma düşer (`Commands/owner.py:53-57`).
- Hiçbiri tutmazsa `commands.NotOwner("❌ Only authorized bot owners can use this command suite.")` fırlatılır (`Commands/owner.py:59`); `False` dönülmez.

##### 1.2.2 `_resolve_user(ctx, target)` — kullanıcı çözümleyici (`Commands/owner.py:63-79`)

- İmza: `async def _resolve_user(self, ctx, target: str) -> tuple[str | None, str]`; docstring'i "Resolves mention, ID or username to (user_id_str, display_str)." (`Commands/owner.py:63-64`).
- Akış:
  - `target` boş/falsy ise `(None, "")` döner (`Commands/owner.py:65-66`).
  - Mention temizliği: `target.replace("<@", "").replace(">", "").replace("!", "")` uygulanıp `.strip()` yapılır (`Commands/owner.py:67`).
  - Temizlenmiş değer rakam ise `await self.bot.fetch_user(int(cleaned))` denenir; başarılıysa `(cleaned, u.mention)`, istisna durumunda `(cleaned, "User (ID: {cleaned})")` döner (`Commands/owner.py:68-73`). Yani fetch başarısız olsa bile kimlik geçerli sayılır.
  - Rakam değilse ve `ctx.guild` varsa, `target.lower()`; üye adının veya görünen adının küçük harfine tam eşit olan ilk üye için `(str(m.id), m.mention)` döner (`Commands/owner.py:74-78`). Kısmi eşleşme yapılmaz.
  - Eşleşme yoksa `(None, "")` döner (`Commands/owner.py:79`).
- Çağıranlar (dosya içi): `givemoney` (`Commands/owner.py:89`), `takemoney` (`Commands/owner.py:115`), `ecoban` (`Commands/owner.py:137`), `ecounban` (`Commands/owner.py:153`), `botban` (`Commands/owner.py:167`), `botunban` (`Commands/owner.py:183`).

#### 1.3 Ekonomi komutları

Ortak desen: önce parametre doğrulaması, sonra `_resolve_user`, çözüm yoksa kullanıcıya hata mesajı; tüm komutlar `cog_check` (`Commands/owner.py:45-59`) kapsamındadır.

##### 1.3.1 `givemoney` (`Commands/owner.py:83-107`)

- Kayıt: `@commands.command(name="givemoney", aliases=["ecogive", "mint"])` (`Commands/owner.py:83`).
- İmza: `givemoney(ctx, target: str = None, amount: int = None)` (`Commands/owner.py:84`). Kullanım: `{prefix}givemoney <@user/ID/username> <amount>` (`Commands/owner.py:85`, `Commands/owner.py:87`).
- Doğrulama: `target` yoksa, `amount is None` ise veya `amount <= 0` ise kullanım mesajı gönderilir (`Commands/owner.py:86-87`).
- Akış/DB: Hedef çözülür (`Commands/owner.py:89-91`). `self.bot.get_cog("Economy")` bulunur ve doluysa `await eco_cog.add_wallet(ctx.guild.id, int(user_id), amount)` çağrılır (`Commands/owner.py:93-95`). Cog yoksa yedek yol: `INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)` ardından `UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?` çalıştırılır (`Commands/owner.py:97-104`).
- Sonuç: `log.info("givemoney: %s coins → user %s by %s", ...)` (`Commands/owner.py:106`) ve "✅ Added `amount` coins to mention's wallet." mesajı (`Commands/owner.py:107`).
- Not: `ctx.guild` için `None` koruyucusu yoktur; `ctx.guild.id` erişimi DM bağlamında hata üretir (`Commands/owner.py:95`, `Commands/owner.py:99`, `Commands/owner.py:103`).

##### 1.3.2 `takemoney` (`Commands/owner.py:109-128`)

- Kayıt: `@commands.command(name="takemoney", aliases=["ecotake"])` (`Commands/owner.py:109`).
- İmza/doğrulama: `takemoney(ctx, target: str = None, amount: int = None)` (`Commands/owner.py:110`); `givemoney` ile aynı kullanım ve `amount <= 0` kontrolü (`Commands/owner.py:111-113`).
- Akış/DB: Hedef çözülür (`Commands/owner.py:115-117`). `Economy` cog'u denenmez; her zaman doğrudan DB: `INSERT OR IGNORE INTO economy ...` (`Commands/owner.py:119-122`) ve `UPDATE economy SET wallet=MAX(0, wallet-?) WHERE user_id=? AND guild_id=?` (`Commands/owner.py:123-126`). `MAX(0, ...)` sayesinde bakiye negatife düşmez.
- Sonuç: `log.info("takemoney: %s coins ← user %s by %s", ...)` (`Commands/owner.py:127`) ve "✅ Removed up to `amount` coins ..." mesajı (`Commands/owner.py:128`); "up to" ifadesi bakiye yetersizken kısmen düşüldüğünü yansıtır.

#### 1.4 Ban komutları (SQL)

Ortak desen: `@commands.command(name=..., aliases=[...])`, parametre `*, target: str = None` (kalan tüm metin tek dizge), `target` yoksa kullanım mesajı, hedef çözülemezse hata mesajı; ardından `_ensure_ban_tables()` ve tek satırlık bir DB yazması. Dört komut da `_resolve_user` + `_ensure_ban_tables` çağırır.

##### 1.4.1 `ecoban` (`Commands/owner.py:132-146`)

- Kayıt: `name="ecoban", aliases=["economyban"]` (`Commands/owner.py:132`). Kullanım: `{prefix}ecoban <@user/ID/username>` (`Commands/owner.py:134-136`).
- DB: `INSERT OR IGNORE INTO eco_bans (user_id) VALUES (?)` (`Commands/owner.py:142-144`); tekrar banlama yinelenen anahtar hatası üretmez.
- Sonuç: log (`Commands/owner.py:145`) ve "✅ Banned {mention} from the economy system." (`Commands/owner.py:146`).

##### 1.4.2 `ecounban` (`Commands/owner.py:148-160`)

- Kayıt: `name="ecounban", aliases=["economyunban"]` (`Commands/owner.py:148`). Kullanım: `{prefix}ecounban <@user/ID/username>` (`Commands/owner.py:150-152`).
- DB: `DELETE FROM eco_bans WHERE user_id=?` (`Commands/owner.py:158`); satır yoksa da sessizce başarılı sayılır.
- Sonuç: log (`Commands/owner.py:159`) ve "✅ Unbanned {mention} from the economy system." (`Commands/owner.py:160`).

##### 1.4.3 `botban` (`Commands/owner.py:162-176`)

- Kayıt: `name="botban", aliases=["banbot"]` (`Commands/owner.py:162`). Kullanım: `{prefix}botban <@user/ID/username>` (`Commands/owner.py:164-166`).
- DB: `INSERT OR IGNORE INTO bot_bans (user_id) VALUES (?)` (`Commands/owner.py:172-174`).
- Sonuç: log (`Commands/owner.py:175`) ve "✅ Banned {mention} from the bot." (`Commands/owner.py:176`).

##### 1.4.4 `botunban` (`Commands/owner.py:178-190`)

- Kayıt: `name="botunban", aliases=["unbanbot"]` (`Commands/owner.py:178`). Kullanım: `{prefix}botunban <@user/ID/username>` (`Commands/owner.py:180-182`).
- DB: `DELETE FROM bot_bans WHERE user_id=?` (`Commands/owner.py:188`).
- Sonuç: log (`Commands/owner.py:189`) ve "✅ Unbanned {mention} from the bot." (`Commands/owner.py:190`).
- Not: Bu dört komut yalnızca yasak tablosunu yazar/siler; bu dosyalarda yasakların başka komutlarda denetlendiğine dair kod yoktur (denetim başka dosyada olabilir, burada doğrulanmaz).

##### 1.4.5 `_ensure_ban_tables()` (`Commands/owner.py:206-215`)

- Amaç (dosya içi bölüm başlığı: "Ban table initializer", `Commands/owner.py:192`): `CREATE TABLE IF NOT EXISTS bot_bans (user_id TEXT PRIMARY KEY)` ve `CREATE TABLE IF NOT EXISTS eco_bans (user_id TEXT PRIMARY KEY)` betiğini `self.db.user_db.executescript(...)` ile çalıştırır, ardından `await self.db.user_db.commit()` çağırır (`Commands/owner.py:207-215`). Dikkat: diğer DB çağrıları `self.db.execute` üzerinden giderken burada doğrudan `self.db.user_db` kullanılır.
- Çağıranlar: `ecoban` (`Commands/owner.py:141`), `ecounban` (`Commands/owner.py:157`), `botban` (`Commands/owner.py:171`), `botunban` (`Commands/owner.py:187`). Komut olarak kayıtlı değildir; yalnızca ban komutlarının içinden çağrılır.

#### 1.5 `sync` komutu — `sync_tree` (`Commands/owner.py:194-204`)

- Kayıt: `@commands.command(name="sync")` (`Commands/owner.py:194`); fonksiyon adı `sync_tree` (`Commands/owner.py:195`). Parametre yok; kullanım `{prefix}sync` (`Commands/owner.py:196`).
- Akış: `ctx.bot.tree.copy_global_to(guild=ctx.guild)` ile global komutlar geçerli sunucuya kopyalanır, ardından `await ctx.bot.tree.sync(guild=ctx.guild)` yalnızca bu sunucuya senkronize eder; sayı ile "✅ N adet slash (/) komutu bu sunucu ile senkronize edildi. (Anında geçerli)" mesajı gönderilir (`Commands/owner.py:197-201`).
- Hata yolu: her istisna `log.exception("Sync failed")` ile kaydedilir ve "❌ Senkronizasyon hatası. Lütfen tekrar deneyin." gönderilir (`Commands/owner.py:202-204`).
- Not: Docstring "current guild or globally" dese de kod yalnızca `guild=ctx.guild` ile senkronize eder; global senkron çağrısı yoktur (`Commands/owner.py:196`, `Commands/owner.py:199-200`).

#### 1.6 `setup` (`Commands/owner.py:218-219`)

- `async def setup(bot: commands.Bot)`: `await bot.add_cog(Owner(bot))` — cog'u bota kaydeder. Bu dosya içinde `setup`'ı çağıran yoktur; çağıran, botun extension yükleme mekanizmasıdır (bu dört dosyanın kapsamı dışındadır).

### 2. `Commands/nsfw.py`

#### 2.1 Modül amacı ve sabit liste

- Modül docstring'i: "Premium \"yetişkin içerik\" modülü — hepsi troll yanıtları verir." (`Commands/nsfw.py:2-6`). Yani bu modül gerçek içerik üretmez; tüm komutlar alaycı/troll yanıtı döner.
- Bağımlılıklar: `logging`, `random`, `discord`, `discord.ext.commands` (`Commands/nsfw.py:8-11`); logger `Commands/nsfw.py:13`.
- `HORNY_DONKEY_QUOTES` (`Commands/nsfw.py:16-25`): 8 İngilizce dizgeden oluşan sabit liste; her komut yanıtı `random.choice(HORNY_DONKEY_QUOTES)` ile bu listeden seçilir.

#### 2.2 `Nsfw` sınıfı

- `class Nsfw(commands.Cog)` (`Commands/nsfw.py:28`); sınıf nitelikleri `category = "Eğlence ve Araçlar"`, `category_emoji = "🔞"` (`Commands/nsfw.py:29-30`); sınıf docstring'i "Access premium uncensored 18+ adult content and mature feeds." (`Commands/nsfw.py:31-33`) — gerçek davranışla (§2.1) çelişen, pazarlama amaçlı bir metindir.
- `__init__(self, bot)` (`Commands/nsfw.py:35-38`): kategori niteliklerini örnekte yineler ve `self.bot = bot` atar.
- Bu cog'da `cog_check` yoktur; yetki denetimi yalnızca her komuttaki cooldown'dır (aşağıda). Kanalın NSFW olma zorunluluğu, yaş veya rol denetimi bu dosyada yoktur.

##### 2.2.1 `cog_command_error(ctx, error)` (`Commands/nsfw.py:41-46`)

- Hata `commands.CommandOnCooldown` ise "❌ Cooldown active! Please wait **{retry_after:.1f}s**." gönderilir (`Commands/nsfw.py:42-43`).
- Diğer hatalarda `log.exception("Nsfw command error in %s", ctx.command, exc_info=error)` kaydedilir ve genel "❌ An error occurred. Please try again later." gönderilir (`Commands/nsfw.py:44-46`).

#### 2.3 Komut grubu ve alt komutlar

Beş komutun beşi de parametresizdir, DB erişimi yoktur ve özdeş gövdeye sahiptir: `await ctx.send(random.choice(HORNY_DONKEY_QUOTES))`. Her birinde `@commands.cooldown(1, 5.0, commands.BucketType.user)` — kullanıcı başına 5 saniyede 1 çağrı — vardır.

| Komut | Kayıt | Kullanım (docstring) | Gövde |
|---|---|---|---|
| `nsfw` (grup) | `@commands.group(name="nsfw", invoke_without_command=True)` + cooldown (`Commands/nsfw.py:48-49`) | `{prefix}nsfw` (`Commands/nsfw.py:51-53`) | Rastgele trol alıntısı (`Commands/nsfw.py:54`) |
| `nsfw bdsm` | `@nsfw_group.command(name="bdsm")` + cooldown (`Commands/nsfw.py:56-57`) | `{prefix}nsfw bdsm` (`Commands/nsfw.py:59-61`) | Aynı (`Commands/nsfw.py:62`) |
| `nsfw hentai` | `@nsfw_group.command(name="hentai")` + cooldown (`Commands/nsfw.py:64-65`) | `{prefix}nsfw hentai` (`Commands/nsfw.py:67`) | Aynı (`Commands/nsfw.py:68`) |
| `nsfw feet` | `@nsfw_group.command(name="feet")` + cooldown (`Commands/nsfw.py:70-71`) | `{prefix}nsfw feet` (`Commands/nsfw.py:73`) | Aynı (`Commands/nsfw.py:74`) |
| `nsfw rule34` | `@nsfw_group.command(name="rule34")` + cooldown (`Commands/nsfw.py:76-77`) | `{prefix}nsfw rule34` (`Commands/nsfw.py:79`) | Aynı (`Commands/nsfw.py:80`) |

- Fonksiyon adları: `nsfw_group` (`Commands/nsfw.py:50`), `nsfw_bdsm` (`Commands/nsfw.py:58`), `nsfw_hentai` (`Commands/nsfw.py:66`), `nsfw_feet` (`Commands/nsfw.py:72`), `nsfw_rule34` (`Commands/nsfw.py:78`); hepsinin imzası `(self, ctx: commands.Context) -> None` ve argüman almaz.
- `invoke_without_command=True` sayesinde çıplak `nsfw` grup gövdesini çalıştırır (`Commands/nsfw.py:48`, satır içi açıklaması: "NSFW commands group.", `Commands/nsfw.py:51`).

#### 2.4 `setup` (`Commands/nsfw.py:83-84`)

- `async def setup(bot)`: `await bot.add_cog(Nsfw(bot))`. Dosya içinde çağıranı yoktur; çağırma, extension yükleme mekanizmasındandır.

### 3. `Commands/role_sync.py`

#### 3.1 Modül ve sınıf

- Bağımlılıklar: `logging`, `discord`, `discord.ext.commands` ve `from core.checks import kumiho_check` (`Commands/role_sync.py:2-5`); logger `Commands/role_sync.py:7`. `kumiho_check`'in tanımı bu dosyalarda yoktur; yalnızca içe aktarımı ve kullanımı belgelenir.
- `class RoleSync(commands.Cog)` (`Commands/role_sync.py:9`); nitelikler `category = "Yönetim ve Ayarlar"`, `category_emoji = "⚙️"` (`Commands/role_sync.py:10-11`), sınıf docstring'i "Rol Senkronizasyonu" (`Commands/role_sync.py:12`).
- `__init__(self, bot)` (`Commands/role_sync.py:14-17`): kategori niteliklerini yineler, `self.bot = bot` atar. `cog_check` veya hata işleyici yoktur.

#### 3.2 `sync_roles` komutu (`Commands/role_sync.py:20-67`)

- Kayıt: `@commands.command(name="sync_roles", aliases=["rol_senkronize", "rolesync"])` (`Commands/role_sync.py:20`), hemen altında `@kumiho_check("owner")` (`Commands/role_sync.py:21`). Parametre almaz; kullanım `{prefix}sync_roles` (`Commands/role_sync.py:23-25`). Yetki, bu cog'a özel bir `cog_check` yerine dekoratördeki `"owner"` denetimine dayanır; denetimin iç mantığı bu dosyalarda tanımlı değildir.
- Akış:
  1. Bilgi mesajı: `msg = await ctx.send("🔄 Üye rolleri taranıyor, ...")` (`Commands/role_sync.py:26`); ileride `msg.edit(...)` ile güncellenir.
  2. Durum değişkenleri: `events = []`, `guild = ctx.guild`, `member_count = 0`, `role_count = 0` (`Commands/role_sync.py:28-31`).
  3. Şalter (kill-switch) denetimi (`Commands/role_sync.py:33-39`): `self.bot`'ta `db` varsa `SELECT * FROM db_log_settings WHERE guild_id=?` (parametre `str(guild.id)`) sorgulanır (`Commands/role_sync.py:34-35`). Satır varsa ve `dict(db_row).get("mod_role_on") == 0` ise bilgi mesajı "❌ Rol logları (mod_role_on) veritabanında kapalı! ..." olarak düzenlenir ve fonksiyon `return` ile durur (`Commands/role_sync.py:37-39`). Satır yoksa veya değer `0` değilse işlem sürer. Yorum satırı `role_add_on`'dan da söz eder (`Commands/role_sync.py:36`) ancak kodda yalnızca `mod_role_on` denetlenir.
  4. Üye döngüsü (`Commands/role_sync.py:41-62`): `guild.members` gezilir; bot üyeler atlanır (`Commands/role_sync.py:42`). Kullanıcının rolleri `@everyone` hariç tutulur: `[r for r in member.roles if r.id != guild.id]` (`Commands/role_sync.py:45`); rolü kalmayan üye atlanır (`Commands/role_sync.py:46`). Geçen üye için `member_count += 1` (`Commands/role_sync.py:48`) ve (varsa) `await self.bot.db.update_user_cache(str(member.id), member.name, member.display_avatar.url)` çağrılır (`Commands/role_sync.py:49-50`). Her rol için (varsa) `await self.bot.db.update_role_cache(str(guild.id), str(role.id), role.name)` (`Commands/role_sync.py:53-54`), `events` listesine `(str(guild.id), str(member.id), str(role.id), role.name)` demeti eklenir (`Commands/role_sync.py:56-61`) ve `role_count += 1` yapılır (`Commands/role_sync.py:62`).
  5. Toplu yazma (`Commands/role_sync.py:64-65`): `events` boş değilse, botta `db` varsa ve `db.sync_user_roles_bulk` niteliği varsa `await self.bot.db.sync_user_roles_bulk(str(guild.id), events)` çağrılır. Bu yöntemin tanımı bu dosyalarda yoktur.
  6. Sonuç mesajı: `msg.edit(content="✅ Başarıyla **{member_count}** üyede toplam **{role_count}** rol senkronize edildi. (Web UI barları oluşturuldu.)")` (`Commands/role_sync.py:67`).
- DB özeti: okuma `db_log_settings` (`Commands/role_sync.py:35`); yazmalar `update_user_cache` (`Commands/role_sync.py:50`), `update_role_cache` (`Commands/role_sync.py:54`), `sync_user_roles_bulk` (`Commands/role_sync.py:65`) üzerinden. Tüm DB çağrıları `hasattr(self.bot, "db")` koruyucusuyla sarılıdır; ancak `ctx.guild` için koruma yoktur — DM'de `guild.id`/`guild.members` erişimi hata üretir (`Commands/role_sync.py:35`, `Commands/role_sync.py:41`).
- Kim çağırır: komut olarak kullanıcı (dekoratör kapısından geçerek, `Commands/role_sync.py:20-22`); dosya içinde başka çağıran yoktur.

#### 3.3 `setup` (`Commands/role_sync.py:69-70`)

- `async def setup(bot)`: `await bot.add_cog(RoleSync(bot))`. Dosya içinde çağıranı yoktur.

### 4. `Commands/administration/__init__.py`

- Dosya yalnızca `from __future__ import annotations` (`Commands/administration/__init__.py:1`) ve dört satırlık modül docstring'inden oluşur: "Commands/administration/__init__.py / Administration alt paketi." (`Commands/administration/__init__.py:2-6`).
- Sınıf, fonksiyon, komut, içe aktarım (kendi alt modülleri dahil) veya `__all__` tanımı yoktur; yani bu dosya yalnızca paketi işaretler, hiçbir şeyi dışa aktarmaz. Bu dört dosya kapsamında `administration` alt paketindeki başka modüller belgelenmez.

### 5. Kapsam özeti

- `Owner` cog'u: 1 kapı (`cog_check`), 1 yardımcı çözümleyici, 1 tablo başlatıcı, 6 komut (`givemoney`, `takemoney`, `ecoban`, `ecounban`, `botban`, `botunban`) ve 1 senkron komutu (`sync`) + `setup` (`Commands/owner.py:218-219`).
- `Nsfw` cog'u: 1 grup + 4 alt komut, hepsi parametresiz trol yanıtı; 1 hata işleyici + `setup` (`Commands/nsfw.py:83-84`).
- `RoleSync` cog'u: 1 komut (`sync_roles`), `kumiho_check("owner")` denetimli + `setup` (`Commands/role_sync.py:69-70`).
- `administration/__init__.py`: yalnızca paket docstring'i; tanımlı öğe yok (`Commands/administration/__init__.py:1-6`).
- Her üç cog'da da `setup(bot)` fonksiyonu cog'u bota ekler; bu fonksiyonların çağıranı (extension yükleyici) bu dört dosyanın hiçbirinde tanımlı değildir ve burada doğrulanmaz.

---

## 14. Sık yapılan değişiklikler için adım adım rehber

### 14.1 Yeni bir prefix komutu eklemek

1. Hedef cog dosyasını seç (`Commands/<dosya>.py`); komutu cog sınıfının içine, benzer komutların yanına ekle. Örnek kalıp: cooldown + denetim dekoratörleri birlikte kullanılır (örn. `Commands/fun.py`, `Commands/economy.py` içindeki `commands.command(...), kumiho_check('public'), commands.cooldown(...)` satırları).
2. İmza yaz: `async def <ad>(self, ctx: commands.Context, ...)`; parametre türlerini discord.py dönüştürücülerine bırak (örn. `member: discord.Member`), serbest metin gerekiyorsa `*, sebep: str` kullan.
3. Yetkiyi belirle: herkese açık `kumiho_check('public')`, yalnızca yetkiliye `kumiho_check('owner')`. Bot yetkisi gerekiyorsa `@commands.bot_has_permissions(...)` ekle (örn. `Commands/administration/moderation.py` içindeki kick/ban satırları).
4. Kalıcı veri gerekiyorsa DB erişimini `bot.db` üzerinden yap (§3'te ekonomi, §4'te leveling tabloları). Yeni tablo gerekiyorsa dosyanın `_ensure_*` kalıbını izle ve şemayı Bölüm 3/4'e güncelle.
5. Yanıtı embed olarak gönder; uzun metinlerde `EmbedBuilder` kalıbını izle.
6. Test: ilgili test dosyasını çalıştır (örn. `tests/test_discord_ux.py`, `tests/test_load_cogs_cwd.py`) ve botu `f.` önekiyle yerel ortamda dene. Yeni dosya ekledinse `load_cogs` otomatik yükler (`main.py:497-502`) — modül adının `_` ile başlamadığından emin ol.

### 14.2 Yeni slash (uygulama) komutu eklemek

1. Cog sınıfına `@app_commands.command(name=..., description=...)` ile metot ekle; örnekler `Commands/administration/permissions.py` (`komut-kapat`/`komut-ac`) ve `Commands/forms.py` (`form_olustur`, `form_sil`, `form_mesaji_gonder`) içindedir.
2. Denetimi `kumiho_app_check(...)` ile işaretle (`core/checks.py:112`).
3. Parametre tamamlama gerekiyorsa `autocomplete` bağla (örn. form kimliği, `Commands/forms.py` içindeki `form_id_autocompletion`).
4. Komut ağacını senkronize etmek bot sahibinin `f.sync` komutuyla olur (`Commands/owner.py`, `sync_tree`); bu dokümantasyon kapsamında çalıştırılmaz.

### 14.3 Var olan bir komutun davranışını değiştirmek

1. Komutun bölümündeki satır aralığını bul; çağıranları (butonlar, başka komutlar, `main.py` kayıtları) kontrol et.
2. DB şeması değişiyorsa önce göç kalıbını (§3/§4 `_ensure`, `Commands/leveling.py` `_ensure_level_tables`) uygula; eski satırları bozmadan yeni kolonu varsayılanla ekle.
3. Kullanıcıya görünen metin/buton etiketi değişiyorsa `custom_id`'yi değiştirme — eski mesajlardaki butonlar buna bağlıdır (§1, `main.py:446-471`).
4. İlgili testi çalıştır ve değişikliği bu kılavuzun ilgili bölümüne işle.

### 14.4 Kurulum (setup) akışına alan eklemek

1. Özelliğin `*SetupView` sınıfını bul (`Commands/administration/setup.py`): ticket Ayr. §8, ses §10, seviye §4, form §9, öneri/çekiliş/forum §11, automod §12.
2. Alanı view'e (select/modal) ve kaydeden `*_setup`/`save` callback'ine ekle; hızlı kurulum ile fabrika sıfırlama butonlarının da aynı alanı işlediğini doğrula.
3. Ayarın okunduğu yeri bulup (genelde cog'un `__init__`/`cog_load` veya her komutta DB okuması) yeni alanı varsayılanıyla oku.

### 14.5 Butonlu panel eklemek / değiştirmek

1. `discord.ui.View` sınıfı yaz, her etkileşime kararlı (sabit) `custom_id` ver; özel_id'ler §8-§10'da listelenmiştir.
2. Bot yeniden başlasa da çalışması gerekiyorsa `main.py` `setup_hook` içine `self.add_view(...)` kaydı ekle ve §1'deki listeyi güncelle.
3. `interaction_check` ile yalnızca oda/panel sahibinin tıklamasına izin ver (örn. `PrivateVoiceView`, `Commands/private_voice.py`).

## 15. Bilinen riskler (özet)

Ayrıntılar her bölümün kendi "Riskler" alt başlığındadır; özet:

- **main.py kayıtlarına bağımlılık:** `setup_hook` içindeki `add_view` kayıtlarından ([Bölüm 1](#1-mimari-özet)) biri eksikse, bot yeniden başladıktan sonra eski panel butonları çalışmaz; `custom_id` değişikliği aynı etkiyi doğurur.
- **JSON tabanlı özellikler:** `automod` (bölüm 12) her mesajda JSON dosyası okur; eşzamanlı yazma ve whitelist eşleştirmesi riskleri bölümde belgelenmiştir. `giveaways`/`suggestions` da JSON yardımcılarına dayanır (bölüm 11).
- **Sessiz hata yutma:** Birçok cog, DB/Discord hatalarını `try/except` ile yutar; komut "yanıt vermiyor" gibi görünürse ilgili bölümdeki hata yollarına bak.
- **Eski/yinelenen komut adları:** `Commands/moderation.py` legacy dosyası yüklenmiyor (`main.py:494`); yeni dosya eklerken modül adı çakışmalarına dikkat et.
- **Yetki varsayıları:** `kumiho_check('public')` işaretli komutlar sunucu genelinde herkese açıktır; yeni komutta erişim seviyesini bilinçli seç (§14.1 adım 3).
- **Zamanlanmış işler:** `tasks.loop` döngüleri (boş oda temizliği, spam geçmişi, çekiliş bitişi, form yayın kuyruğu) ilgili bölümlerde listelenmiştir; saat dilimi ve DB yazım sıklığı buralarda doğrulanabilir.

## 16. Kapsama ve doğrulama notu

- Bu kılavuz, `Commands/` altındaki 20 dosyanın tamamını (11.375 satır) kapsar; her sınıf/metot/komut kendi bölümünde amacı, kullanımı, parametreleri ve akışıyla anlatılır.
- Yazım sırasında parçalar ayrı ayrı üretilip bir tam-kapsam denetiminden geçirilmiştir: parçalardaki `*.py:<satır>` referanslarının tamamı (3.720 benzersiz referans) dosya/satır aralığı açısından çözülmüş, bozuk referans bulunmamıştır; sınıf/fonksiyon sayıları AST sayımıyla doğrulanmıştır.
- Kod değiştirilmemiştir. Push/deploy/SSH yapılmamıştır.
