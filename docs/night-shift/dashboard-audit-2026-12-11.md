# Dashboard Eksiklik Denetimi — 2026-12-11 09:02 (TSS)

Kapsam: `web/dashboard` (React+Vite) + panelin kullandığı `web/api/main.py` uçları.
Yöntem: 3 paralel read-only sub-agent (sayfa/rota/buton, API sözleşmesi, a11y/DESIGN/responsive)
+ ana oturumda doğrudan doğrulama. Baz durum: `npm ci` sonrası **build PASS** (29.9s),
**lint FAIL — 114 problem (104 error, 10 warning)**.

## P1 — Çalışmayan akışlar

1. **SettingsPage oda şalterleri çöküyor.** `pages/SettingsPage.jsx:551` tanımsız
   `handleToggle` çağırıyor (lint `no-undef`); aynı blokta `:541` `settings[id] === 1`
   kontrolü de yanlış — API (`main.py:1270` GET) `"on"/"off"` döndürür, diğer blok
   (`:625`) doğru kullanır. Tıklama → ReferenceError + şalter hep kapalı görünür.
2. **"Form Yönetimine Git" ölü buton.** `SettingsPage.jsx:752` `/dashboard/forms`'a gidiyor;
   öyle route yok (`App.jsx:41` `/forms`), catch-all `/`'a (Overview) atar.
3. **RoomAdminPanel hardcoded base URL.** `components/RoomAdminPanel.jsx:15,38,57`
   `http://localhost:8000/api/voice_rooms/...` — localhost dışında / `:3001`'de çalışan
   API'de kırılır; axios refresh interceptor'ını da bypass eder. Yol+metot backend'le uyumlu.
4. **BannerUpload env tuzağı.** `pages/BannerUpload.jsx:7` `VITE_API_URL` (fallback
   `https://kyrik.duckdns.org/api`); `.env.example:2` bu değişkeni `/api`'siz
   `http://localhost:8000` veriyor → `POST /upload-banner` → 404. Ayrıca herkesin
   kullandığı `VITE_API_BASE_URL`'den farklı isim.
5. **Takılı kalan "yükleniyor".** `SettingsPage.jsx:184-186` `setLoading(true)` sonrası
   `if(!activeGuildId) return` — `finally` hiç çalışmaz. Aynı desen
   `OverviewPage.jsx:50-62` (`fetchStats` erken return, `finally` bypass).

## P2 — Yanlış yönlendirme / boş durum / sessiz hata

6. **Overview aktivite satırları yanlış log sayfasına gidiyor.**
   `OverviewPage.jsx:91-102`: `srv_*` → `/logs/rol` (doğrusu `/logs/sunucu`,
   bkz. `ServerLogPage.jsx:28`); `warn_*` dalı yok, `/logs/ses`'e düşer
   (doğrusu `/logs/uyari`, bkz. `WarnLogPage.jsx:21`).
7. **`/logs` ve bilinmeyen alt yol boş içerik.** `LogSystemLayout.jsx:184-195`'te index/`*`
   route yok → üst bar + sidebar var, içerik boş.
8. **Callback `/login`'e gidiyor** (`CallbackPage.jsx:62`) — route yok; yalnızca
   unauth catch-all (`App.jsx:29`) LoginPage gösterdiği için "çalışıyor" görünür.
   `.env.example:5` de `VITE_DISCORD_REDIRECT_URI=.../login` diyor; gerçek callback
   `/auth/callback` (`App.jsx:28`).
9. **Yükleniyor/hata/boş üçlüsü eksik (DESIGN.md "Durumlar").**
   `LogSystemLayout.jsx:155` hata console-only → hata, boş durumla aynı görünür;
   `FormManagementPage.jsx:50` fetch hatası "Henüz Form Yok" boş durumuna düşer;
   `OverviewPage` fetch hatasında `stats=null` → sonsuz "Defter açılıyor…".
10. **Sessiz kayıt hataları.** `SettingsPage:302-314,317-332`, `CommandManagementPage`
    kaydetme catch'leri console-only (UI eski haline döner, kullanıcı bilgilendirilmez);
    `RoomSettingsModal:62` aynı + boş oda adı validasyonu yok (`:54-60`);
    `PanelAuthPage:182` boş seçim sessiz no-op.
11. **Ölü kod.** `components/SettingsModal.jsx` hiç import edilmiyor (yerine routed
    `SettingsPage` var). `components/charts/**` (74 dosya) vendored kütüphane; yalnızca
    `tooltip/tooltip-content.tsx` erişilebilir, kalan 72 dosya ölü.
12. **Erişilebilirlik — klavye/SR ile temel görevler tamamlanamıyor.**
    Tıklanabilir div/span'lerde `tabIndex`/`role`/`onKeyDown` app kodunda sıfır:
    `SettingsPage:141,33,57,355`, `CommandManagementPage:476,511,543`,
    `EventCheckboxFilter:27` (tüm log sayfaları), `GlobalTagSelector:69`,
    `FormManagementPage:312`, `OdaLogPage:252` vb. Modallarda Escape/focus-trap/
    `role="dialog"` yok: `RoomSettingsModal:72`, `UserLookPanel:154`,
    `FormManagementPage:241,377`. İkon-only butonlarda erişilebilir ad yok (title-only
    ya da hiçbiri): `RoomSettingsModal:100`, `UserLookPanel:257,278`,
    `FormManagementPage:245,353` vb. Inline `outline:'none'` stylesheet'teki
    `:focus-visible` kuralını (`index.css:131`) eziyor.
13. **Etiketler programatik bağlı değil.** App kodunda `htmlFor`/`id` çifti sıfır;
    yanındaki `<label>`'a inputsuz formlar: `FormManagementPage:258-387`,
    `RoomSettingsModal:112-139`, `SettingsPage:448-715` vb.

## P3 — DESIGN.md / responsive / polish

14. **Radius 2px kuralı sistematik ihlal:** inline `16px/12px` her yerde
    (`SettingsPage:348,375`, `FormManagementPage:180-378`, `PanelAuthPage:248-355`);
    token doğru (`index.css:59-60`) ama inline style eziyor.
15. **Glass/glow/gradyan:** `backdropFilter: blur` (`RoomSettingsModal:78`,
    `FormManagementPage:241,377`), glow shadow'lar, body'de radial washes
    (`index.css:108-109`). `BannerUpload.jsx` tamamen sistem dışı (koyu `#070511`,
    mor gradyan, blur-20px cam) — DESIGN "Yapılmayacaklar" listesinin tamamı.
16. **Responsive:** sidebar 272px sabit, ≤640px'te 168px (`index.css:145,589,597`) —
    360px ekranda içerik ~190px kalır. `SettingsPage:346` 280px sabit yan menü +
    wrap yok; `BannerUpload:369` `1fr 370px` grid breakpointsiz.
17. **Kontrast:** koyu dropdown yüzeyleri açık temada (`SettingsPage:52` `#1e1e2e`,
    `GlobalTimePicker:80` `#1a1b1e`), `#e2e8f0` metin beyaz kartta (`UserLookPanel:314`).
18. **Küçük dokunma hedefleri** (4px padding ikon butonlar), **genel alt metinler**
    (`alt="avatar"`/`alt="User"`), `<a href>` tam sayfa yenilemeleri
    (`LogSidebar:54`, `OverviewPage:174`), yaygın `alert()/confirm()` UX'i.
19. **Lint borcu (baz):** 66× `no-unused-vars` (çoğu kullanılmayan `React` importu),
    10× `react-hooks/refs`, 9× `set-state-in-effect`, 6× `immutability`, 5× `purity`,
    3× `only-export-components`, 10 warning (`exhaustive-deps`).

## Temiz çıkanlar

- Sidebar linkleri ↔ route'lar bire bir eşleşiyor; handler'sız `<button>` yok.
- 53 frontend çağrısının geri kalanı (path+metot) backend'deki 42 route'la uyumlu;
  yetim backend route'u yok. (`/upload/:token`, `/auth/callback` link-siz ama bot/OAuth girişli — kasıtlı.)
- `:focus-visible` + `prefers-reduced-motion` taban kuralı var (`index.css:131,608`).

## Düzeltme planı (tek amaçlı commit'ler, `night/dashboard-audit`)

P1.1 oda şalteri · P1.2 forms yolu · P1.3 RoomAdminPanel base · P1.4 BannerUpload base
+ `.env.example` · P1.5 takılı loading (Settings+Overview ayrı commit) ·
P2.6 Overview yönlendirme · P2.7 `/logs` index redirect · P2.8 Callback `/` ·
P2.12 MotionToggle + EventCheckboxFilter klavye erişilebilirliği ·
lint temizliği (unused-vars grubu; hooks kurallarında desen düzeltmesi/gerekçeli disable).
Deferred (bu kartta yapılmadı, risk/genişlik nedeniyle): SettingsModal+charts ölü kod
silme onayı, §14-16 DESIGN/responsive toplu dönüşüm, modal focus-trap, etiket `htmlFor`
geçişi, `alert()` → inline hata göçü.

## Duzeltme durumu (ayni gun, branch night/dashboard-audit)

- P1.1-P1.5, P2.6-P2.8, P2.12 (toggle/chip klavye) tek amacli commit'lerle duzeltildi
  (8747eeb, c8adee4, 1e6dfc0, ec61c67, 583ca67, be5c915, dde4e3e, 4f1b083, dc066a5,
  bc63cc8, f3804e6, f6fba66).
- Lint: 104 error -> 0 error (10 exhaustive-deps warning kaldi). Iki grup commit:
  465c2d5 (unused temizligi), 3044c4a (hooks: fetch fn tasima + purity yakalama +
  desenlere gerekceli satirlik disable).
- Dogrulama: `npm run build` PASS (son kosuda 9.2s), `npm run lint` exit 0.
  Bundle taramasi: `localhost:8000` yok (0 eslesme), `/logs/sunucu` + `/logs/uyari`
  yonlendirmeleri mevcut, `/dashboard/forms` yok.
- Deferred (rapordaki plan): SettingsModal/charts olu kod silme onayi, DESIGN
  radius/glass toplu donusumu, modal focus-trap, htmlFor gecisi, alert->inline hata.
