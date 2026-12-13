# UX LOOP — Persona Döngü Protokolü

Son teslim: **2026-12-14 12:00** (yarın öğlen). Yönetici: ana oturum (Hermes, manager).
Watchdog YOK — döngüyü yönetici dalga dalga sürer (izleyici + STATE). Her turda kanıt zorunlu: skorlar ve bulgu sınıfları dosyada.

## Tur (cycle) tanımı

1. **Snapshot yenile** — fix'ler local main'e merge edilince `docs/night-shift/ux-sim/snapshot.py` tekrar koşulur, SURFACE-*.md'ler güncellenir (manager commit, local main).
2. **Persona turu (Round N)** — 5 kör persona (kaynak kodu okumak yasak, yalnızca SURFACE-<locale>.md + PERSONAS.md + kendi önceki raporu) görevleri tekrar koşar. Her persona kendi görev setinden + 2 yeni varyasyon görevi üretir. Çıktı: `persona-pX-report-r<N>.md` + RUBRIC puanı + önceki turla karşılaştırma.
3. **Değerlendirici** — kaynak erişimli kart her bulguyu doğrular: (A) gerçek kusur / (B) persona yanılgısı / (C) snapshot artefaktı; şiddet 1-3; dosya-gruplu FIXLIST.
4. **Fix turu** — FIXLIST maddeleri dosya-disjoint kartlara bölünür, paralel koşulur, yönetici entegrasyon dalına/main'e (local) merge eder, tam test yeşili kapısı.
5. **Skor tablosu** — bu dosyaya tur başına persona yüzdeleri işlenir; trend yönetici raporuna girer.

## Bitiş koşulları

- **Zaman:** 14 Ara 12:00 — o noktada döngü durur, entegrasyon + tam test yapılır, ship kapısı (merge zaten main'de local; push+deploy) kullanıcıya sunulur.
- **Kalite:** Bir turda şiddet-1/2 gerçek kusur (A) çıkmazsa döngü erken biter (çakma tur üretme: yeni görev varyasyonları o noktada uydurma olur).
- **Bütçe:** Günlük 4M output; turlar arası yönetici tüketimi izler, sınır yakınsa dalga başlangıcı ertelenir (reset gece yarısı).

## Skor tablosu

| Tur | P1 Acemi | P2 Sahibi | P3 Moderatör | P4 English | P5 Etkinlik | Not |
|---|---|---|---|---|---|---|
| R1 | çoğunlukla kısmi | %57 (2T/3K/2B) | kısmi ağırlıklı | karışık-dil sızıntıları | %43 | ilk ölçüm, snapshot artefaktları dahil |

## Turlar

- **R1 (tamam):** SIM1 harness + SIM2 görevler → 5 persona → raporlar local main'de.
- **R1-EVAL (running):** UX-EVAL t_e58b88fa — bulgu doğrulama + FIXLIST.
- **R2 (hazır, kapıda):** 5 persona Round-2 kartları blocked; fix'ler main'e girip snapshot yenilenince bırakılacak.
- **R1 fix entegrasyonu:** F1-F12 (11 kart) local main'e merge edildi; key-merge sirasinda ezilen anahtarlar (help.* TR, cmd.leaderboard.help, setup.language.*, tour.category_seviye_intro, ticket.setup_description, errors.permission_denied_body, cmd.suggest.help, giveaway.param_message_id_end) kaynak dallardan geri yuklendi (yonetici). Snapshot v2 uretildi (TR 179KB). Tam test: 1547 passed / 0 failed. EN=DE=2827 anahtar birebir.
- **R2 degerlendirme (EVALUATION-R2):** R1 regresyon 8 DUZELDI / 3 KISMEN (F4 log-db kapsami, F10 kategori haritasi, F11 kuyruk) / 1 BOSLUK (kategori haritasi). A sev-1=0, A sev-2=2 (E2-1 log/db "Açıklama yok" 39 yol; E2-2 uye giris/cikis etiketi) -> erken bitis kriteri KARSILANMADI, dongu suruyor. Fixture yanlis-eslemeler + panel icleri C (artefakt) cikti: warn formu/purge onayi/giveawaypanel kodda var.
- **R2 fix dalgasi (running):** F1-R2 log/db anahtarlari, F3-R2 kategori haritasi, F4+F5+F6-R2 kucuk demet, Harness v3. Sonra: entegrasyon + snapshot v3 regen + R3 personalar.
- **R2 fix entegrasyonu:** F1-R2..F6-R2 + Harness v3 local main'e merge edildi. Kabul kaniti: SURFACE'lerde "Açıklama yok."/"No description." = 0; EN kategori basligi TR sizintisi yok. Tam test 1562 passed / 0 failed. EN=DE=2893 birebir. Snapshot v3 regen commit'lendi.
- **R3 skorlari (persona raporlari):** P1: tekrar gorevlerin cogunlugu tamamlandi (P1-1/P1-3/P1-7 tam; basarisiz yok, kalanlar ikincil kriter eksikleri). P2: iki gorev Basarisiz->Tamamlandi. P3: tekrar gorevleri 4/10 -> 5/10 -> **9/10** (genel 13/14 %93). P4: 3/8 -> 4/8 -> **7/8**. P5: 6/14 (%43) -> 6/14 -> **13/14 (%93)**.
- **R3 entegrasyonu:** 5 rapor local main'e merge edildi (sadece walkthrough/state union). EVAL-R3 running: R2 fix regresyonu + erken-bitis karari (A sev1/sev2 sayimi).
- **EVAL-R3 karari:** ERKEN BITIS YOK — A sev1=0, A sev2=3 (E3-1 imza kirpilmasi: kok neden DefaultHelpCommand show_parameter_descriptions, canli repro ile dogrulandi; E3-2 rage set bare cmd.set.help cakismasi; E3-3 leveling odul rolunde hiyerarsi denetimi yoklugu + sessiz grant hatasi). R2 regresyon: F1/F3/F4/F5/F6 DUZELDI, F2 KISMEN kalan (kategori haritasi -> F3-R2'deydi, bu turda kapatiliyor). Panel icleri + onaylarin cogu C artefakti cikti (kodda var). R3 fix dalgasi (5 kart running): imza, bare-fallback+parent anahtarlari, hiyerarsi denetimi, kucuk demet, harness v4. Sonra: entegrasyon + snapshot v4 + R4 persona (erken-bitis olcumu).
- **R3 fix entegrasyonu:** F1-R3..F4-R3 + Harness v4 local main'e merge edildi. Kabul kanitlari: SURFACE'de "f.log mod channel <state>" tam imzasi; `rage set` sayfasi dogru metin; tam test 1581 passed/0 failed; EN=DE=2905 birebir. Snapshot v4 regen commit'lendi (TR 210KB).
- **R4 skorlari:** P1: 8/14 -> 9/14 -> 12/14 -> **13/14** (basarisiz yok). P2: iki gorev uc turda Tamamlandi'ya cikti; kalanlar kismi (log kanal secimi rehberi, sorumlu-yap yolu, cevrimdisi durumu). P3: tekrar kumesi R3 9/10; R4'te P3-7 yine 1/2 kismi, varyasyonlarla 4/6. P4: tekrar kumesi 2/6 -> 3/6 -> 5/6 -> **5/6** (sabitlendi). P5: 6/14 -> 6/14 -> 13/14 -> **14/14 (%100)** ana gorevler.
- **EVAL-R4 karari:** ERKEN BITIS YOK — A sev1=0, A sev2=2 (E4-1 form sil bare cmd.sil.help cakismasi, kok neden main.py:150-154 bare adayinin parent varken de denenmesi; E4-2 leveling describe sabit TR stringler :935/:982/:1037/:1065). R3 regresyon: F1/F3(urun)/F4 DUZELDI, F2+norpun KISMEN. Hiyerarsi uyarisi + panel icleri urunde VAR (C artefakti). R4 fix dalgasi (4 kart running): form anahtarlari+bare sertlestirme, leveling describe, kucuk demet+durum+hub, harness v5. Sonra: entegrasyon + snapshot v5 + R5 persona (son olcum) + EVAL-R5 kapanis karari.
- **R4 fix entegrasyonu:** F1-R4..F4-R4 + Harness v5 local main'e merge edildi. Kanit: SURFACE-tr `form sil` dogru ozet; SURFACE-en leveling TR describe sizintisi 0; tam test 1581 passed/0 failed; EN=DE=2922 birebir. Snapshot v5 regen commit'lendi.
- **R5 skorlari (son olcum):** P1: 13/14 sabit (basarisiz yok; kalanlar pay onayi/daily zaman fixture celiskisi/alex tekduzeligi). P2: log-adim/rol-etiketleri/hiyerarsi dali/yetki-iki-yol/cevrimdisi celiskisi kapandi; kalanlar daraldi. P3: tekrar kumesi puan ayni (P3-7 kismi suruyor: tarih filtresi yok, Geri Al vaadi, panelde gecmis butonu yok). P4: tekrar kumesi 5/6 sabit; R4 fix'leri (imza, rage set, describe EN, hiyerarsi dali, hub adi) dogrulandi. P5: ana gorevler **14/14 %100 korundu**; kalan: suggest kapanis fixture'lari, room-setup kapanis satiri, reward_add on-uyari.
- **KAPANIS (EVALUATION-R5):** A sev1=0, A sev2=0 -> DONGU KAPANDI. Kalan A sev3=2 backlog'a alindi (log salter <state> degerleri; Kaydet [disabled] ipucu). R5 sonuclari: P1 13/14, P3 cekirdek zincir saglam, P4 5/6 tekrar kumesi sabit, P5 %100. R1->R5 trendi LOOP tablosunda; tum raporlar docs/night-shift/ux-sim/ altinda.
- **NEXT dalgasi entegrasyonu (local main):** NEXT-A1/A2/B/SWEEP + C1(yeni kart) + FR-CORE + 7 FR ceviri merge edildi (fr key-merge leaf-conflict=0). Tam test 1619 passed + 1 FR gecis-testi manager tarafindan guncellendi (fr artik tam katalog: "Oui") -> i18n_core 64 passed. Parite: EN=DE=2944 birebir; FR 2900 (NEXT'in ekledigi 44 anahtar eksik -> FR-SYNC karti t_90b2d987 running). DASH-SCOPE plani: DASHBOARD-I18N-PLAN.md (35KB; envanter: 38/46 dosya TR, i18next yok; oneri bolum 4-5'te).
- **FR-SYNC entegrasyonu:** Eksik 44 anahtar cevrildi; EN=DE=FR=2944 birebir, placeholder uyumsuzlugu 0. Tam test 1620 passed/0 failed. Dort dilde tam parite (TR 2933, cogul tek-form farki).
