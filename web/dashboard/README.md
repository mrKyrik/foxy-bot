# 🌐 Kumiho Bot - Web Dashboard

Kumiho Bot için geliştirilmiş modern, reaktif ve kurumsal yönetim paneli. Bu web arayüzü, sunucu yöneticilerinin Discord botunu tarayıcı üzerinden kolayca yapılandırmasına, komut izinlerini dinamik olarak yönetmesine ve sunucu olaylarını 10 farklı denetim günlüğü (audit log) üzerinden anlık olarak izlemesine olanak tanır.

---

## 🏛️ Mimari ve Teknoloji Yığını

- **Çekirdek:** React 19 + Vite
- **Yönlendirme (Routing):** React Router v7 (`react-router-dom`)
- **Stil & Animasyon:** Saf CSS modülleri, Framer Motion (`framer-motion`), modern Fluent/Microsoft esintili koyu & açık tema tasarımı
- **İkon Seti:** Lucide React (`lucide-react`)
- **Görsel İşleme:** Cropper.js & `react-cropper` (Banner ve avatar kırpma motoru)
- **Kimlik Doğrulama:** Discord OAuth2 Akışı (`LoginPage.jsx`, `CallbackPage.jsx`)
- **Durum Yönetimi (State):** React Context API (`GuildContext.jsx`)
- **API İletişimi:** Axios istemcisi ile Python FastAPI backend uç noktalarına asenkron REST çağrıları

---

## 📂 Sayfa ve Modül Yapısı

```
web/dashboard/src/
├── components/
│   ├── Navbar.jsx          # Sunucu seçici ve kullanıcı profil menüsü
│   ├── Sidebar.jsx         # 10 log kategorisi ve yönetim sayfaları menüsü
│   └── UserAvatar.jsx      # Discord CDN ve varsayılan avatar fallback bileşeni
├── pages/
│   ├── LoginPage.jsx               # Discord OAuth2 giriş yönlendirme sayfası
│   ├── CallbackPage.jsx            # OAuth2 token takas ve oturum başlatma
│   ├── OverviewPage.jsx            # Canlı sunucu istatistikleri ve olay akışı
│   ├── SettingsPage.jsx            # Prefix, log kanalları ve sistem şalterleri
│   ├── CommandManagementPage.jsx   # Komut bazlı rol ve kanal izin matrisi
│   ├── FormManagementPage.jsx      # Dinamik başvuru/itiraf formu oluşturucu
│   ├── PanelAuthPage.jsx           # Panel erişim kontrolleri ve yetki seviyeleri
│   ├── BannerUpload.jsx            # Özel sunucu banner kırpma ve yükleme
│   └── [Logs]
│       ├── MessageLogPage.jsx      # Silinen ve düzenlenen mesaj logları
│       ├── VoiceLogPage.jsx        # Ses kanalına giriş, çıkış, yayın ve kamera logları
│       ├── ModLogPage.jsx          # Ban, kick, timeout, purge, nuke logları
│       ├── RoleLogPage.jsx         # Üye rol ekleme, çıkarma ve senkronizasyon
│       ├── ServerLogPage.jsx       # Sunucu ayar, emoji ve kanal değişiklikleri
│       ├── InviteLogPage.jsx       # Davet linki oluşturma ve kullanım logları
│       ├── TicketLogPage.jsx       # Destek biletleri açılış ve kapanış kayıtları
│       ├── WarnLogPage.jsx         # Resmi kullanıcı uyarı ve ihtar geçmişi
│       ├── OdaLogPage.jsx          # Geçici özel ses odaları yaşam döngüsü
│       └── AppLogPage.jsx          # Form ve başvuru onay/red kayıtları
```

---

## 🚀 Yerel Geliştirme Ortamı Kurulumu

### 1. Gereksinimler
- Node.js 20.x veya üstü
- npm veya pnpm / yarn

### 2. Bağımlılıkları Yükleme
```bash
cd web/dashboard
npm install
```

### 3. Çevre Değişkenleri (.env)
Proje kökünde `.env` veya `.env.local` oluşturun:
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_DISCORD_CLIENT_ID=1505199750855659570
VITE_DISCORD_REDIRECT_URI=http://localhost:5173/callback
```

### 4. Geliştirme Sunucusunu Başlatma
```bash
npm run dev
```
Uygulama varsayılan olarak `http://localhost:5173` adresinde çalışmaya başlayacaktır.

---

## 🔒 Kimlik Doğrulama & İzin Hiyerarşisi

1. **OAuth2 Flow:** Kullanıcı `f.dashboard` veya web arayüzündeki butona tıkladığında Discord OAuth2 sayfasına yönlendirilir (`identify`, `guilds` kapsamları istenir).
2. **Guild Yönetim Kontrolü:** Yalnızca kullanıcının `Administrator` veya `Manage Guild` yetkisine sahip olduğu sunucular seçim menüsünde aktif hale gelir.
3. **Panel Access Controls:** Botun Oracle DB üzerinde tuttuğu `panel_access_controls` tablosu kontrol edilerek kullanıcının sadece Okuma (`read`) veya Düzenleme (`write`) yetkisi sınırlandırılabilir.

---

## 📦 Üretim Derlemesi (Production Build)

```bash
npm run build
```
Derlenen statik dosyalar `dist/` klasörüne aktarılır ve Nginx / Caddy / Cloudflare Pages üzerinde sunulmaya hazırdır.
*(Not: Uzak sunucuda doğrudan build çalıştırmayınız; derlemeyi yerel ortamda veya CI/CD boru hattında gerçekleştiriniz.)*
