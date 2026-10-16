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
- **Oracle DB (`core/database.py`)**: Canlı verilerin (46+ tablo) saklandığı Oracle Autonomous Cloud Veritabanıdır (Thin Mode). Sık sorgulanan kanal, rol ve kullanıcı bilgileri önbellek tablolarında senkronize edilir.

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

Slash (`/`) komutları **kullanılmaz**. Tüm komutlar klasik prefix (`f.`) ve interaktif Discord UI bileşenleri (Button, Select Menu, Modal) ile tasarlanmalıdır.

Yeni eklenecek komutun amacına uygun dosya ve kategori birebir eşleşmelidir:

| Dizin / Dosya | Kategori (`category`) | Kategori Emojisi (`category_emoji`) | Komut ve Özellik Türleri |
|---|---|---|---|
| `Commands/administration/moderation.py` | `Moderasyon` | 🔨 | Ban, Kick, Mute, Warn, Purge, ModPanel |
| `Commands/automod.py` | `Moderasyon` | 🛡️ | Reklam engelleme, caps filtresi, spam koruma |
| `Commands/administration/setup.py` | `Yönetim ve Ayarlar` | ⚙️ | Otomatik hızlı kurulum sihirbazı |
| `Commands/administration/settings.py` | `Yönetim ve Ayarlar` | ⚙️ | Sunucu log kanal ayarları |
| `Commands/administration/db_settings.py`| `Yönetim ve Ayarlar` | ⚙️ | DB log şalter ayarları |
| `Commands/owner.py` | `Yönetim ve Ayarlar` | ⚙️ | Bot sahibi bakım ve yönetim komutları |
| `Commands/role_sync.py` | `Yönetim ve Ayarlar` | ⚙️ | Rol senkronizasyon araçları |
| `Commands/forums.py` | `Yönetim ve Ayarlar` | ⚙️ | Forum oluşturma ve yetki ayarları |
| `Commands/administration/permissions.py`| `Yetkilendirme` | 🛡️ | Komut izinleri ve rol atamaları |
| `Commands/economy.py` | `Gelişim ve Ekonomi` | 💰 | Bakiye, transfer, günlük ödül, oyunlar |
| `Commands/leveling.py` | `Gelişim ve Ekonomi` | ⭐ | XP, rank kartı, seviye rolleri |
| `Commands/tickets.py` | `Destek ve İletişim` | 🎫 | Destek talebi (ticket) açma/yönetme |
| `Commands/forms.py` | `Başvuru ve Formlar` | 📝 | Özel form oluşturma ve yanıtlama |
| `Commands/private_voice.py` | `Özel Ses Odaları` | 🎙️ | Geçici özel ses kanalları yönetimi |
| `Commands/fun.py` | `Eğlence ve Araçlar` | 🎮 | Mini oyunlar, eğlence komutları |
| `Commands/nsfw.py` | `Eğlence ve Araçlar` | 🔞 | Yaş kısıtlamalı içerikler |
| `Commands/utils.py` | `Genel Araçlar` | 🔧 | Sunucu bilgisi, kullanıcı profili, avatar |
| `Commands/suggestions.py` | `Genel Araçlar` | 💡 | Sunucu öneri sistemi |
| `Commands/giveaways.py` | `Genel Araçlar` | 🎉 | Çekiliş oluşturma ve yönetimi |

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

@commands.command(name="uyar", aliases=["warn"])
@kumiho_check(default_access="owner")  # 'owner' veya 'public'
async def warn_command(self, ctx, member: discord.Member, *, reason: str = "Sebep belirtilmedi"):
    ...
```

- **`default_access="public"`**: Tüm kullanıcıların çalıştırabileceği genel komutlar (Örn: `f.rank`, `f.help`, `f.daily`).
- **`default_access="owner"`**: Varsayılan olarak yalnızca Yöneticilerin ve Sunucu Sahibinin çalıştırabileceği yönetim komutları (Örn: `f.ban`, `f.setup`, `f.modpanel`).
- **Web Panel Uyumluluğu**: Sunucu sahibi veya admin panelden (`CommandManagementPage`) bir role özel izin verirse veya komutu tamamen kapatırsa (`is_enabled = 0`), `@kumiho_check` otomatik olarak veritabanını okur ve bu kuralı uygular.

---

### 📌 Aşama 3: Docstring ve Özel Embed Tasarım Standardı (`EmbedBuilder`)

1. **Docstring Standardı**: İnteraktif `f.help` menüsü ve Web API komut registry'si için zorunludur.
2. **Özel Embed Standardı**: Her fonksiyon ve komut, düz metin yerine `core.embed.EmbedBuilder` kullanılarak şık ve tutarlı bir Discord Embed'i ile yanıt vermelidir.

#### Örnek Docstring ve Embed Kullanımı:
```python
from core.embed import EmbedBuilder

@commands.command(name="bakiye", aliases=["bal", "wallet"])
@kumiho_check(default_access="public")
async def balance_command(self, ctx, member: discord.Member = None):
    """
    Kullanıcının cüzdan ve banka bakiyesini gösterir.

    Kullanım:
      f.bakiye [@Kullanıcı]
      f.bal

    Örnekler:
      f.bakiye
      f.bal @Ahmet
    """
    target = member or ctx.author
    # ... bakiye sorgusu ...
    
    embed = EmbedBuilder(
        title=f"💰 {target.display_name} — Bakiye Bilgisi",
        description="Aşağıda güncel hesap bakiyeniz yer almaktadır.",
        color=discord.Color.gold(),
        timestamp=ctx.message.created_at
    )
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

Bot başladığında (`main.py on_ready`), tüm komutları otomatik olarak `BOT_COMMANDS_REGISTRY` tablosuna kaydeder:
- **`command_name`**: Komut adı (Örn: `bakiye`)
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

1. **Yerel WSL Ortamında Test**:
   - Python sözdizimi, importlar ve mantık testleri doğrulanır.
   - `python -c "import oracledb; from core.database import Database; print('OK')"`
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
- [ ] **10. Test**: WSL ortamında testler başarıyla çalıştı mı?
- [ ] **11. Rapor**: `docs/<commit_hash>-..._report.md` dosyası tarih-saat ile oluşturuldu mu?
- [ ] **12. Git Güvenliği**: VPS'e izinsiz bağlanılmadı, sunucuda `npm run build` çalıştırılmadı.

---

## 🛠️ 4. Uçtan Uca 5 Aşamalı Standart Komut Ekleme Protokolü

Kumiho Bot'a eklenecek her yeni komut (özellikle yönetim/moderasyon komutları) için aşağıdaki 5 aşama zorunlu olarak uygulanır:

### 1. Algoritma ve Çekirdek Kodlama
- `f.` prefix'i ile tanımlanır (Slash komutları yasaktır).
- `core.checks` ile yetkilendirilir (`@kumiho_check("admin")` vb.).
- `can_moderate` hiyerarşi kalkanı çalıştırılır.
- Toplu işlemlerde `asyncio.sleep(0.5 - 1.0)` rate limit koruması konur.
- Oracle DB `bot.db.log_admin_event` ile işlem atomik loglanır.

### 2. Zengin Embed Tasarımı (`EmbedBuilder`)
- Ham metin yerine `core.embed.EmbedBuilder` kullanılır.
- Başarı: `#2ECC71` (Yeşil), Panel: `#5865F2` (Blurple), Hata: `#E74C3C` (Kırmızı), Uyarı: `#E67E22` (Turuncu).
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
