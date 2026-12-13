# UX Senaryo Seti-2 — 20 Yeni Senaryo (EMU R6 turları için)

Önceki 25 senaryonun (SCENARIOS-25.md) **dışında** kalan yüzeyler ve R1–R5'te doğrulanamadan kalan bacaklar.
Dağılım: **5 salakça/kenar (N1–N5) + 5 yönetim (N6–N10) + 10 günlük (N11–N20)**.
Her senaryoda persona sıfır bilgiyle başlar (tek bildikleri `f.help`/`f.tur`); yoksa özellikleri "yokluğunu kanıtlayarak" raporlar.
Senaryo sonunda "NE OLMASINI BEKLERDIM" bölümü zorunlu.

## A) Salakça / kenar durumlar (N1–N5)

| ID | Senaryo | Persona | Ölçülen |
|---|---|---|---|
| N1 | Kullanıcı sohbet ortasında botu etiketleyip soru sorar ("@Kumiho bugün etkinlik var mı?") | P1 | Kanal içi mention sessizliği (S4'ün DM olmayan hâli); doğal konuşma denemesi yanıtsız mı kalıyor? |
| N2 | Yazım varyasyonları: `F.HELP`, `f .help`, çift boşluk, tire/alt çizgi farkı (`f.wall-et`?) | P1 | Parser toleransı; hangileri çalışıyor, hangileri sessiz/hatalı? |
| N3 | Aynı komutu üst üste spamleme: `f.ping` ×10; cooldown'lı komutta (`f.daily`) ard arda deneme | P4 | Cooldown mesajının dili/içeriği, spam koruması, sayımın düşmesi |
| N4 | Yetkisiz/gizli kanalda ve forum başlığında komut deneme | P4 | Gizli kanalda bot davranışı (sessizlik mi sızıntı mı?), thread içi bağlam |
| N5 | Bot mesajına ve kendi mesajına tepki bırakma | P1 | Tepki etkileşimi var mı (oylama/kaldırma dışında), sessiz ölü uç mu? |

## B) Yönetim olayları (N6–N10)

| ID | Senaryo | Persona | Ölçülen |
|---|---|---|---|
| N6 | Sahip, moderatör rolünü **panelden** özel yetkili yapar; sonra moderatör purge'ü gerçekten açabildiğini doğrular | P2 | Grant akışının kendisi (R3'te fixture seed'i baypas edilmişti — gerçek akış ilk kez) |
| N7 | Moderatör, üye mesajı düzenleyince/silince mod-log kanalındaki kaydı inceler | P3 | Edit/delete log içeriği: eski/yeni metin, kanal, kim — yeterli mi? |
| N8 | AutoMod filtresini açan yönetici gözünden: üye yasaklı içerik/link gönderir → mesaj silinir, log düşer, moderatör görür | P3 | AutoMod uçtan uca (filtre kurulumu + tetiklenme + log) |
| N9 | Yönetici bir komutu sunucuda devre dışı bırakır; üye dener; sonra tekrar açar | P2 | Disable mesajının anlaşılırlığı (kim kapattı, nasıl açılır ipucu veriyor mu?) |
| N10 | Yönetici, log kategorisindeki tüm kanallara tek komutla admin-only izin uygular; üye gözünden kanalların gizlendiğini doğrular | P2 | Kategori toplu izin akışı (kullanıcının eski isteği) |

## C) Günlük hayat (N11–N20)

| ID | Senaryo | Persona | Ölçülen |
|---|---|---|---|
| N11 | Etkinlik yöneticisi oda kurar, misafir üye girer; sahip kilitler, birini çıkarır — misafir gözünden deneyim | P5 | Misafir tarafı: "çıkarıldın" mesajı var mı, kilit davranışı anlaşılıyor mu? |
| N12 | Oda sahibi odadan ayrılır — sahiplik misafire geçer mi, oda kapanır mı? | P2 | Oda sahipliği devri/kapanış davranışı |
| N13 | Kullanıcı dilini **DE**'ye, sonra **FR**'ye çevirir; tur + rank + hata mesajı o dilde mi doğrular | P4 | **R2'de kodda var denen ama canlı tıklanmamış boşluk** — DE/FR butonları ve yanıt dili |
| N14 | Yalnızca slash kullanan üye: `/help`, `/rank`, `/wallet` — hiç prefix yazmadan | P4 | Slash-only keşif (autocomplete yokken), ephemeral görünürlük |
| N15 | Destek bileti: kullanıcı ikinci kişiyi bilete ekler; moderatör bileti sahiplenir (claim) | P3 | Ticket add-user + claim akışları (staff tarafı) |
| N16 | Çekiliş bitmeden düzenleme / sonuç sonrası reroll (yeniden çekiliş) | P5 | Reroll akışı var mı, kazanan duyurusu güncelleniyor mu? |
| N17 | Kullanıcı envanterindeki eşyayı kullanmayı dener (kullanım komutu/butonu var mı?) | P5 | Eşya kullanım yüzeyi — yokluğu da bulgu |
| N18 | Öneriye oy verir (buton/tepki), öneri sahibi durum değişimini (kabul/red) görür | P5 | Suggest oylama + durum bildirimi |
| N19 | Yeni üye sunucuya katılır: karşılama mesajı/DM, oto-rol, tur önerisi — ilk 2 dakika | P1 | Join akışı (karşılama var mı, nereye bakacağı söyleniyor mu?) |
| N20 | İki sunucuda üye: A'da kullanıcı tercihi TR, B'de sunucu varsayılanı EN — zincir doğrulanır mı? | P3 | Dil çözüm zinciri: kullanıcı tercihi > sunucu varsayılanı > EN kanıtı |

## Persona eşlemesi

- **P1 Acemi Üye:** N1, N2, N5, N19
- **P2 Sunucu Sahibi:** N6, N9, N10, N12
- **P3 Moderatör:** N7, N8, N15, N20
- **P4 English Admin:** N3, N4, N13, N14
- **P5 Etkinlik Yöneticisi:** N11, N16, N17, N18

Her persona 4 senaryo üstlenir; raporlar `emu-runs/persona-pX-report-r6.md`.
