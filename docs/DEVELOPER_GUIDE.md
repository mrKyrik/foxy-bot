# 🦊 Kumiho Bot & Web Dashboard — Geliştirici Yönergesi ve Yol Haritası

Bu belge, **Kumiho Discord Bot**, **Oracle Cloud Autonomous Database**, **FastAPI Web API** ve **React Dashboard** ekosistemine yeni bir komut veya fonksiyon ekleneceğinde takip edilmesi gereken **uçtan uca (end-to-end) standart çalışma yönergesidir**.

Tüm geliştirmelerin sürdürülebilir, güvenli, test edilebilir ve dokümante edilmiş olması için bu yönergedeki adımların sırasıyla takip edilmesi zorunludur.

---

## 🏛️ 1. Mimari Genel Bakış

Kumiho projesi 4 ana katmandan oluşur:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           KUMIHO EKOSİSTEMİ                             │
├───────────────────┬───────────────────┬─────────────────────────────────┤
│ 1. Discord Bot    │ 2. Web API        │ 3. Web Dashboard                │
│    (discord.py)   │    (FastAPI)      │    (React + Vite + TailwindCSS) │
├───────────────────┴───────────────────┴─────────────────────────────────┤
│                  4. Oracle Cloud Autonomous Database                    │
│                     (Thin Mode + Connection Pool)                       │
└─────────────────────────────────────────────────────────────────────────┘
```

- **Discord Bot (`Commands/`, `core/`, `main.py`)**: Discord kullanıcı etkileşimlerini `f.` prefix'i ve zengin Embed/UI bileşenleri ile yönetir, olayları işler ve Oracle DB'ye loglar.
- **Web API (`web/api/main.py`)**: Dashboard ile veritabanı arasındaki REST API köprüsüdür; yetki kontrollerini ve veri alışverişini sağlar.
- **Web Dashboard (`web/dashboard/`)**: Sunucu yöneticilerinin komut yetkilerini, logları ve formları yönettiği web arayüzüdür.
- **Oracle DB (`core/database.py`)**: Canlı verilerin saklandığı Oracle Autonomous Cloud Veritabanıdır (Thin Mode). Sık sorgulanan kanal, rol ve kullanıcı bilgileri önbellek tablolarında senkronize edilir.

---

## 🗺️ 2. Standart Geliştirme Yaşam Döngüsü (8 Aşama)

Bir komut veya özellik geliştirilirken aşağıdaki **8 aşamalı yaşam döngüsü** eksiksiz tamamlanmalıdır:

```
[1. Tasarım & Cog] ➔ [2. Yetkilendirme] ➔ [3. Docstring & Embed] ➔ [4. Oracle DB & DDL]
       │
       ▼
[5. Web Panel]     ➔ [6. Interaction & UI] ➔ [7. Test & Doğrulama] ➔ [8. Rapor & Git]
```

---

### 📌 Aşama 1: Komut Tasarımı ve Kategori Standardı

Varsayılan komut arayüzü klasik prefix'tir (`f.`, bkz. `main.py`: `Bot(command_prefix="f.", ...)`); `f.help` ayrı bir Cog komutu değil, `main.py` içindeki özel `MyHelp` yardım sınıfıdır. Yeni komutlar prefix ile yazılır. **İstisnalar (mevcut kod):** `Commands/administration/permissions.py` tamamen slash komutlarından oluşur (`/yetki`, `/komut-kapat`, `/komut-ac`, `/panel-yetki`) ve `Commands/forms.py` karma yapıdadır (`f.form` prefix grubu + `/form_olustur`, `/form_sil`, `/form_mesaji_gonder` slash komutları). Slash komutu eklerken bu iki dosyadaki deseni izleyin; genel kuralı yeni prefix komutlarına uygulamayın.

Yeni eklenecek komutun amacına uygun dosya ve kategori birebir eşleşmelidir:

| Dizin / Dosya | Kategori (`category`) | Kategori Emojisi (`category_emoji`) | Komut ve Özellik Türleri |
|---|---|---|---|
| `Commands/administration/moderation.py` | `Moderasyon` | 🔨 | `f.kick`, `f.ban`, `f.unban`, `f.softban`, `f.timeout`/`f.untimeout`, `f.purge`, `f.slowmode`, `f.warn`/`f.warns`/`f.clearwarn`, sesli moderasyon (`f.vmute`…`f.vmove`), `f.create_channel`/`f.delete_channel`/`f.nuke`, `f.modlogs`, `f.modpanel` |
| `Commands/automod.py` | `Moderasyon` | 🛡️ | `f.automod` grubu: `antilink`, `antispam`, `antiprofanity`, `antizalgo`, `whitelist add/remove` talimatları |
| `Commands/administration/setup.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.setup` hızlı kurulum sihirbazı (`SetupMainView` ve alt panel görünümleri) |
| `Commands/administration/settings.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.log` grubu: `set` + `text`/`voice`/`mod`/`server`/`warn`/`ticket`/`app`/`invite`/`role` alt grupları |
| `Commands/administration/db_settings.py`| `Yönetim ve Ayarlar` | ⚙️ | `f.db` grubu (`f.log` ile aynı alt grup ağacı) + `f.dblog` |
| `Commands/owner.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.givemoney`, `f.takemoney`, `f.ecoban`, `f.ecounban`, `f.botban`, `f.botunban`, `f.sync` — yetki `@kumiho_check` ile değil Cog `cog_check` ile sağlanır |
| `Commands/role_sync.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.sync_roles` |
| `Commands/forums.py` | `Yönetim ve Ayarlar` | ⚙️ | `f.forum` grubu: `forum_olustur`, `forum_mesaj`, `forum_sil` |
| `Commands/administration/permissions.py`| `Yetkilendirme` | 🛡️ | **Prefix komutu yok** — slash: `/yetki ekle/kaldir/listele`, `/komut-kapat`, `/komut-ac`, `/panel-yetki ekle/sil/listele` |
| `Commands/economy.py` | `Gelişim ve Ekonomi` | 💰 | `f.balance` (`bal`/`wallet`), `f.deposit`, `f.withdraw`, `f.daily`, `f.work`, üretim (`fish`/`hunt`/`mine`/`farm`), `f.shop`/`buy`/`sell`, oyunlar, `f.pay`, `f.profile`, `f.leaderboard`, `f.perk` grubu |
| `Commands/leveling.py` | `Gelişim ve Ekonomi` | ⭐ | `f.rank`, `f.level` grubu (ödül/çarpan/yoksay/kanal/xp-oran/rank_bg/rank_color, `add`/`remove` XP), `f.leaderboard_xp`, `f.leaderboard_voice` |
| `Commands/tickets.py` | `Destek ve İletişim` | 🎫 | `f.ticket` grubu: `setup`, `add`, `remove` |
| `Commands/forms.py` | `Başvuru ve Formlar` | 📝 | `f.form` prefix grubu + slash `/form_olustur`, `/form_sil`, `/form_mesaji_gonder` |
| `Commands/private_voice.py` | `Özel Ses Odaları` | 🎙️ | `f.oda-kurulum` (geçici özel ses odası paneli kurulumu) |
| `Commands/fun.py` | `Eğlence ve Araçlar` | 🎮 | Mini oyunlar ve eğlence komutları, `f.rage` grubu; `f.say` owner yetkili |
| `Commands/nsfw.py` | `Eğlence ve Araçlar` | 🔞 | `f.nsfw` grubu: `bdsm`, `hentai`, `feet`, `rule34` |
| `Commands/utils.py` | `Genel Araçlar` | 🔧 | `f.ping`, `f.owners`, `f.banner`, `f.avatar`, `f.about`, `f.userinfo` (sunucu-bilgisi komutu yoktur) |
| `Commands/suggestions.py` | `Genel Araçlar` | 💡 | `f.suggest` grubu: `channel`, `approve`, `deny`, `consider` |
| `Commands/giveaways.py` | `Genel Araçlar` | 🎉 | `f.giveaway` grubu: `start`, `end`, `reroll`, `list` |

#### Cog Tanımlama Standardı
```python
class Moderation(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🔨"

    def __init__(self, bot):
        self.bot = bot
```

---

### 📌 Aşama 2: Merkezi Yetkilendirme (`core.checks`)

Her komut, Web Panel ile senkronize çalışan `@kumiho_check` dekoratörü ile korunmalıdır:

```python
from core.checks import kumiho_check

@commands.command()  # komut adı fonksiyon adından gelir: f.warn
@kumiho_check("owner")  # 'owner' veya 'public' (parametre adı: default_access)
async def warn(self, ctx, member: discord.Member, *, reason: str = "Belirtilmedi"):
    ...
```

- **`default_access="public"`**: Tüm kullanıcıların çalıştırabileceği genel komutlar (Örn: `f.rank`, `f.help`, `f.daily`).
- **`default_access="owner"`**: Varsayılan olarak yalnızca Yöneticilerin ve Sunucu Sahibinin çalıştırabileceği yönetim komutları (Örn: `f.ban`, `f.setup`, `f.modpanel`).
- **Slash komutları**: `app_commands` ile tanımlanan komutlarda prefix dekoratörü yerine `from core.checks import kumiho_app_check` ve `@kumiho_app_check("owner")` kullanılır (bkz. `Commands/forms.py`). Not: `Commands/administration/permissions.py` slash komutlarında istisna olarak `@kumiho_check` kullanır.
- **İstisnalar**: `Commands/owner.py` yetkisini Cog `cog_check` ile sağlar; `Commands/leveling.py` içindeki `f.level add`/`remove` (XP) komutları `@commands.has_permissions(administrator=True)` kullanır. Yeni komutlarda varsayılan `@kumiho_check` desenini izleyin.
- **Web Panel Uyumluluğu**: Sunucu sahibi veya admin panelden (`CommandManagementPage`) bir role özel izin verirse veya komutu tamamen kapatırsa (`is_enabled = 0`), `@kumiho_check` otomatik olarak veritabanını okur ve bu kuralı uygular.

---

### 📌 Aşama 3: Docstring ve Özel Embed Tasarım Standardı (`EmbedBuilder`)

1. **Docstring Standardı**: İnteraktif `f.help` menüsü ve Web API komut registry'si için zorunludur.
2. **Özel Embed Standardı**: Her fonksiyon ve komut, düz metin yerine `core.embed.EmbedBuilder` kullanılarak şık ve tutarlı bir Discord Embed'i ile yanıt vermelidir.

#### Örnek Docstring ve Embed Kullanımı:
```python
from core.embed import EmbedBuilder

@commands.command(name="balance", aliases=["bal", "wallet"])
@kumiho_check("public")
async def balance(self, ctx, member: discord.Member = None):
    """
    Kullanıcının cüzdan ve banka bakiyesini gösterir.

    Kullanım:
      f.balance [@Kullanıcı]
      f.bal

    Örnekler:
      f.balance
      f.bal @Ahmet
    """
    target = member or ctx.author
    # ... bakiye sorgusu ...
    
    # Not: EmbedBuilder.__init__ yalnızca title/description/color alır;
    # timestamp için set_timestamp() zincirlenir (bkz. core/embed.py).
    embed = EmbedBuilder(
        title=f"💰 {target.display_name} — Bakiye Bilgisi",
        description="Aşağıda güncel hesap bakiyeniz yer almaktadır.",
        color=discord.Color.gold(),
    ).set_timestamp(ctx.message.created_at)
    embed.add_field(name="💵 Cüzdan", value="`1,500 🪙`", inline=True)
    embed.add_field(name="🏦 Banka", value="`10,000 🪙`", inline=True)
    embed.set_footer(text=f"Sorgulayan: {ctx.author}", icon_url=ctx.author.display_avatar.url)
    
    await ctx.send(embed=embed.build())
```

---

### 📌 Aşama 4: Oracle DB, DDL ve Loglama Standardı

1. **Oracle Thin Mode**: Tüm sorgular `core.database.Database` (`self.bot.db`) üzerinden yürütülür.
2. **Sorgu Kuralları**:
   - Parametreler `?` bağlayıcısı ile verilir.
   - Sayfalama için `FETCH FIRST N ROWS ONLY` kullanılır.
   - `level` sütunu `"LEVEL"` olarak tırnaklanır.
3. **Yeni Tablo ve Şema Değişiklikleri (DDL)**:
   - Yeni bir tablo gerekiyorsa `core/database.py` veya `on_ready` içinde Oracle uyumlu DDL formatında (`NUMBER GENERATED BY DEFAULT AS IDENTITY`, `VARCHAR2`, `TIMESTAMP`) tanımlanmalıdır.
4. **Loglama (`log_admin_event` & `log_db_event`)**:
   - Yönetim eylemleri: `await self.bot.db.log_admin_event(guild_id, admin_id, action_type, target_id, reason)`
   - Genel olaylar: `await self.bot.db.log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id)`

---

### 📌 Aşama 5: Web Panel & Registry Senkronizasyonu

Bot başladığında (`main.py on_ready`), prefix komutlarını otomatik olarak `bot_commands_registry` tablosuna kaydeder (`bot.walk_commands()`; slash/`app_commands` komutları bu yürüyüşe girmez):
- **`command_name`**: Komut adı (Örn: `balance`)
- **`category`**: Cog kategorisi (Örn: `Gelişim ve Ekonomi`)
- **`description`**: İlk satır docstring açıklaması
- **`default_access`**: `public` veya `owner`

Bu sayede Web Dashboard üzerindeki **"Komut Yönetimi"** sayfası otomatik olarak güncellenir.

---

### 📌 Aşama 6: Discord UI Etkileşimleri (Interaction Timeout & Rate Limit)

> [!IMPORTANT]
> **3 Saniye Kuralı (Defer First)**: Discord API, buton, menü veya modal yanıtlarında 3 saniye içinde yanıt alınamazsa `Interaction Failed` hatası verir.
> Veritabanı sorgusu veya API çağrısı içeren tüm etkileşim callback'lerinin **ilk satırında** `await interaction.response.defer(ephemeral=True/False)` çalıştırılmalıdır!

```python
class MyCustomButton(discord.ui.Button):
    async def callback(self, interaction: discord.Interaction):
        # 1. HEMEN ZAMAN AŞIMINI ENGELLE
        await interaction.response.defer(ephemeral=True)

        # 2. Asenkron DB veya API işlemini yap
        data = await self.view.bot.db.fetchone("SELECT * FROM ...", str(interaction.guild_id))

        # 3. Sonucu gönder veya mesajı güncelle
        await interaction.edit_original_response(content="✅ İşlem başarıyla tamamlandı.")
```

- **Throttling (Rate Limit Önleme)**: Toplu kanal/rol oluşturma işlemlerinde (`f.setup` gibi) her Discord API isteği arasına `await asyncio.sleep(0.5)` eklenmelidir.

---

### 📌 Aşama 7: Test ve Doğrulama Protokolü

Kod tamamlandıktan sonra testler çalıştırılmadan commit atılamaz.

1. **Test Paketi ve Sözdizimi**:
   - `tests/` altında pytest paketi vardır: `python -m pytest tests/ -q`. Testler canlı ortam ister (`.env` içinde `JWT_SECRET`, `core/wallet/` altında Oracle wallet); bunlar yoksa fixture'lar kurulumda hata verir — bu, kod hatası değil ortam eksikliğidir.
   - Değişiklik sonrası en azından sözdizimi denetlenir: `python -m py_compile <degisen_dosyalar>`.
2. **Veritabanı Entegrasyon Testi**:
   - Oracle Cloud veritabanı ile sorgunun doğru çalıştığı teyit edilir.
3. **Web API Testi**:
   - `uvicorn web.api.main:app` ile API endpoint'lerinin doğru yanıt döndüğü kontrol edilir.

---

### 📌 Aşama 8: Raporlama ve Git Standartları

> [!IMPORTANT]
> **Raporlama Standardı**:
> 1. Rapor dosya adı en son commit hash'i ile oluşturulur: `docs/<commit_hash>-<özellik_adı>_report.md`
> 2. Rapor metninin başında **kesinlikle Tarih ve Saat** bilgisi yer almalıdır.

#### Zorunlu Rapor Şablonu:
```markdown
# 📋 Geliştirme ve Test Raporu — Commit `<commit_hash>`

**Tarih ve Saat:** 2026-09-07 14:15:00 UTC+3  
**Modül / Kapsam:** `Commands/economy.py`, `core/database.py`  
**Geliştirici / Rol:** Antigravity Assistant  
**Durum:** Başarılı / Test Edildi ✅

---

## 🎯 1. Amaç ve Kapsam
Yapılan geliştirmenin veya düzeltilen hatanın özeti.

---

## 🛠️ 2. Yapılan Değişiklikler
- `Commands/...`: Değişiklik detayı.
- `docs/...`: Rapor eklendi.

---

## 🧪 3. Yapılan Testler ve Çıktılar
- **Test 1:** Yerel DB ve syntax kontrolü -> PASSED
- **Test 2:** Embed ve yetkilendirme doğrulaması -> PASSED

---

## ✅ 4. Doğrulama Kontrol Listesi
- [x] Docstring ve Help açıklamaları yazıldı.
- [x] `@kumiho_check` ile yetkilendirildi.
- [x] `EmbedBuilder` ile özel embed tasarlandı.
- [x] Oracle DB sorguları optimize edildi.
- [x] Etkileşimlerde `defer()` kuralı uygulandı.
- [x] Rapor kesin tarih-saat ile dokümante edildi.
```

---

## 📋 3. Geliştirici Kontrol Listesi (Checklist)

Her geliştirmede bu listeyi onaylayın:

- [ ] **1. Kategori & Cog**: Komut doğru dosyaya ve standart `category` altına eklendi mi?
- [ ] **2. Docstring**: Kısa özet, Kullanım ve Parametreler yazıldı mı?
- [ ] **3. Yetki**: `@kumiho_check(default_access="...")` eklendi mi?
- [ ] **4. Embed**: `EmbedBuilder` ile zenginleştirilmiş embed tasarlandı mı?
- [ ] **5. Oracle DB**: Sorgularda `FETCH FIRST`, `"LEVEL"`, ve `?` bağlayıcıları doğru mu?
- [ ] **6. UI & Defer**: Buton/SelectMenu işlemlerinde `await interaction.response.defer()` kullanıldı mı?
- [ ] **7. ModPanel**: Admin komutuysa `f.modpanel` içine buton ve modal eklendi mi?
- [ ] **8. Web Panel**: Web dashboard logları ve `CommandManagementPage` matrisi kontrol edildi mi?
- [ ] **9. Dokümantasyon**: `web/docs/docs/` altında gerçek kod, algoritma ve `<DiscordEmbed>` ile sayfa eklendi mi?
- [ ] **10. Test**: `python -m pytest tests/` (ortam değişkenleri/wallet varken) ve `py_compile` denetimi geçti mi?
- [ ] **11. Rapor**: `docs/<commit_hash>-..._report.md` dosyası tarih-saat ile oluşturuldu mu?
- [ ] **12. Git Güvenliği**: VPS'e izinsiz bağlanılmadı, sunucuda `npm run build` çalıştırılmadı.

---

## 🛠️ 4. Uçtan Uca 5 Aşamalı Standart Komut Ekleme Protokolü

Kumiho Bot'a eklenecek her yeni komut (özellikle yönetim/moderasyon komutları) için aşağıdaki 5 aşama zorunlu olarak uygulanır:

### 1. Algoritma ve Çekirdek Kodlama
- Varsayılan olarak `f.` prefix'i ile tanımlanır. Slash komutları yalnızca `Commands/administration/permissions.py` ve `Commands/forms.py` deseninde kullanılır (bkz. Aşama 1).
- `core.checks` ile yetkilendirilir (`@kumiho_check("owner")` veya `@kumiho_check("public")`; slash için `@kumiho_app_check(...)`). `core/checks.py` yalnızca `owner`/`public` değerlerini tanır — `"admin"` geçerli bir değer değildir.
- `can_moderate` hiyerarşi kalkanı çalıştırılır.
- Toplu işlemlerde `asyncio.sleep(0.5 - 1.0)` rate limit koruması konur.
- Oracle DB `bot.db.log_admin_event` ile işlem atomik loglanır.

### 2. Zengin Embed Tasarımı (`EmbedBuilder`)
- Ham metin yerine `core.embed.EmbedBuilder` kullanılır.
- Renk semantiği (`EmbedBuilder(color=...)`): başarı için `discord.Color.green()`, panel için `discord.Color.blurple()` (EmbedBuilder varsayılanı), hata için `discord.Color.red()`, uyarı için `discord.Color.orange()`.
- Kullanıcı, yetkili, sebep ve timestamp alanları doldurulur.

### 3. İnteraktif Modpanel Entegrasyonu (`f.modpanel`)
- Admin komutları `ModPanelView` içerisine `discord.ui.Button` ve gerektiğinde `Modal` olarak eklenir.
- **3-Saniye Kuralı:** Veritabanı veya API işlemi öncesinde ilk satırda `await interaction.response.defer(ephemeral=True)` çağrılır.

### 4. Web Dashboard & REST API Entegrasyonu
- `web/api/main.py` ve `CommandManagementPage.jsx` ile komutun web'den açılıp kapatılması sağlanır.
- `ModLogPage.jsx` içerisine yeni eylem türü (badge/filter) tanımlanır.

### 5. Docusaurus Dokümantasyon Portalı (`web/docs/docs/`)
- `web/docs/docs/<kategori>/<sayfa>.mdx` altında sayfa açılır veya güncellenir.
- Gerçek kod kesiti, arka plan algoritması, `<DiscordEmbed>` bileşeni ve GitHub derin bağlantısı (`https://github.com/mrKyrik/foxy-bot/blob/main/...#L...`) eklenir.
- Yeni başlayanlar için kopyala-yapıştır çalıştırılabilir Cog şablonu verilir.
