# UX Senaryo Seti — 25 Senaryo (emu turları için)

Toplam: **5 salakça/kenar + 5 yönetim + 15 günlük = 25.**
Her senaryoda persona sıfır bilgiyle başlar; bilinen tek şey `f.help` ve `f.tur`'dur.
Senaryo sonunda persona, **ne olmasını beklediğini** de yazar (beklenen davranış kanıtı).

## A) Salakça / kenar durumlar (S1–S5)

| ID | Senaryo | Persona | Ölçülen |
|---|---|---|---|
| S1 | Kullanıcı botla **DM'den** konuşmaya çalışır: `f.help` yazar | P1 | DM'de guild-only hatası **kaç kez** basılıyor? Beklenen: tek mesaj + "Sunucuna ekle" davet butonu |
| S2 | DM'de `f.tur`, `f.ping`, `f.daily` dener | P1/P4 | Hangi komutlar sessiz, hangisi hata spamlıyor, hangisi DM'de çalışıyor? |
| S3 | Bilinmeyen/yazım hatalı komutlar: `f.blabla`, `f.hepl`, `f.rankk` | P1 | Öneri ("bunu mu demek istediniz") çıkıyor mu, doğru komuta yönlendiriyor mu? |
| S4 | Botu etiketleyip soru yazar ("merhaba bot nasılsın"), prefixsiz komut dener | P1 | Sessizlik mi, yardımcı cevap mı, spam mi? |
| S5 | Mesajı düzenleyip (edit) komutu düzeltir / alıntılayarak (reply) komut gönderir | P3/P5 | Edit'te komut tekrar çalışır mı (çift işlem riski)? Reply bağlamı botu şaşırtır mı? |

## B) Yönetim olayları (Y1–Y5)

| ID | Senaryo | Persona | Ölçülen |
|---|---|---|---|
| Y1 | Admin, belirli bir mesajdan **sonraki 20 mesajı** silmek ister (kaç mesaj olduğunu bilmiyor) | P3 | "O mesajdan itibaren sil" yolu var mı, purge paneli miktarı nasıl bulduruyor? |
| Y2 | Moderatör uyarı verir, yanlış verdiğini fark edip **Geri Al** dener; sonra üyenin uyarı geçmişini görür | P3 | Warn undo akışı gerçekten kapanıyor mu? |
| Y3 | Sunucu sahibi log sistemini hızlı kurulumla kurar, sonra bir log kanalını değiştirir | P2 | Kurulum kapanışı, kanal değiştirme yolu, "kaydedildi" onayı |
| Y4 | Yetkisiz üye moderasyon panelini açmaya çalışır | P2/P4 | Hata mesajı doğru yola (yetkili kim, ne yapmalı) yönlendiriyor mu? |
| Y5 | Yönetici bir üyenin **tüm kayıtlarını** (uyarılar + işlem geçmişi, "bu hafta" dahil) tek yerden görmek ister | P3 | Kayıt listesi, dönem filtresi, boş durum metni |

## C) Günlük hayat (G1–G15)

| ID | Senaryo | Persona | Ölçülen |
|---|---|---|---|
| G1 | Yeni üye turu baştan sona bitirir | P1 | Tur akışı tıkanıyor mu, "sonraki/bitir" anlaşılıyor mu? |
| G2 | Arkadaşının **level atlama kartını** görür; kendisininki gibi kişisel kartı olmadığını fark edip kendi rank kartını bulur, düzenler (renk/isim) | P1 | Keşif yolu: kartı nerede buldu, düzenleme panelini nasıl açtı? |
| G3 | İlk parasını kazanır: daily alır, bakiyeye bakar, dükkândan eşya alır | P1/P5 | Ekonomi giriş akışı, bakiye/kredi ayrımı, satın alma onayı |
| G4 | Arkadaşına para gönderir (`/pay`); yanlış miktarda hata alıp düzeltir | P1 | Hata mesajı düzeltmeyi gösteriyor mu, onay adımı var mı? |
| G5 | İlk kez **ses odası oluşturur** ve tüm özelliklerini dener: kilitleme, isim, kullanıcı davet/çıkarma, sahiplik | P5 | Oda kurulum paneli keşfi, özelliklerin bulunabilirliği |
| G6 | Çekilişe katılır (tepki bırakır), çekiliş bitince kazanan duyurusunu görür | P5 | Katılım yolu, sonuç mesajının anlaşılırlığı |
| G7 | Destek bileti açar, cevap bekler, ticket'ı kapatır | P2/P5 | Ticket paneli keşfi, kapatma akışı |
| G8 | Başvuru formu doldurur, sonucunu (onay/red) görür | P1/P5 | Form modalı alan rehberliği, sonuç bildirimi |
| G9 | Öneri sunar, önerisinin durumunu (onay/kabul/red) takip eder | P5 | Öneri akışı, durum sorgulama yolu |
| G10 | `avatar`/`banner`/`userinfo` ile profil ve üye bilgisine bakar | P1 | Komut keşfi (yardım listesinde bulma), çıktı anlaşılırlığı |
| G11 | Eğlence komutlarıyla oyun oynar: zar, taş-kağıt-makas (arkadaşla), trivia | P1/P5 | Oyun akışları, hata yönetimi (eksik argüman) |
| G12 | Dilini değiştirir: `/language` TR → EN → TR; her adımda cevabın dili değişiyor mu doğrular | P4/P2 | Dil seçimi akışı, teyit dili, geri alma |
| G13 | Yanlış komut yazar, öneriyi izleyip doğru komutu bulur (yazım hatası kurtarma) | P1 | S3'ün başarılı hâli: öneriden hedefe kaç adım? |
| G14 | Ses kanalında vakit geçirir, XP kazanır, **seviye ödül rolünün geldiğini** görür | P5 | XP kazanım bildirimi, ödül rolünün fark edilmesi |
| G15 | Kendi istatistiklerini karşılaştırır: ekonomi profili + XP ve ses liderlik tabloları | P1 | `leaderboard xp` / `voice` ayrımının bulunabilirliği |

## Persona eşlemesi (öneri)

- **P1 Acemi Üye:** G1, G2, G10, G13, S1, S3, S4
- **P2 Sunucu Sahibi:** Y3, Y4, G7, G12
- **P3 Moderatör:** Y1, Y2, Y5, S5
- **P4 English Admin:** G12 (EN akışı), Y4 (EN varyasyon), G1 (EN tur)
- **P5 Etkinlik Yöneticisi:** G3–G9, G14, S5

Toplam koşulacak iş: 25 senaryo; her persona ~7 senaryo üstlenir, çakışanlar (G12) bilinçli iki dilden koşulur.
