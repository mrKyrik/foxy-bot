# Nihai Yol Haritası — İngilizce Kod Tabanı + Çok Dilli Bot (i18n)

Tarih: 2026-12-12 · Kaynaklar: I18N-1..5 araştırma belgeleri (bu klasör) + slash gruplama planı (../slash-grouping/INDEX.md)
Durum: PLAN — kod değişikliği yok. Kararlar kullanıcı onayına sunulur.

## 0. Kararlar (kullanıcı talimatları)

1. **Kod tabanı tamamen İngilizce'ye geçecek** (yorumlar, docstring'ler, log mesajları): ajanlar/modeller İngilizce kodda daha güçlü akıl yürütür. Kullanıcıya görünen metinler bu kapsamda DEĞİL — onlar i18n sözlüklerine taşınır (TR + EN + eklenecek diller).
2. **Komut adları İngilizce** kalır (prefix + slash). Açıklamalar ve yanıtlar kullanıcının dilinde.
3. Dil çözüm zinciri: **kullanıcı tercihi > sunucu varsayılanı > İngilizce**.
4. Sıralama: **önce FINAL-5 gruplama**, sonra i18n çekirdek + cog göçü (I18N-5 §5 kararı: gruplamasız yapılırsa iş iki kez yapılır).

## 1. Mimari (I18N-1 sentezi)

- `core/i18n.py`: tek giriş noktası. `t(key, locale, **params)` + TTL cache; eksik anahtar TR'ye, o da yoksa anahtarın kendisine düşer (bot asla çökmez).
- `locales/tr.json`, `locales/en.json`: tüm kullanıcı metinleri anahtarlarla. Anahtarlar İngilizce ve alan bazlı (`modpanel.purge.confirm`).
- DB (şema onayı gerekir): kullanıcı tercihi `user_lang_pref(user_id PK, lang, source, locale_prompt_seen_at, updated_at)`; sunucu varsayılanı `guild_settings(guild_id PK, language)` (yoksa `_ensure_*` deseniyle). Idempotent DDL scripti insan/DBA koşar; tablo yokken bot çalışmaya devam eder.
- Locale çözümleme: slash'ta `interaction.locale` → destekleniyorsa ilk temasta aday olarak kayıt önerisi; prefix'te kayıtlı tercih; yoksa guild varsayılanı; yoksa EN.
- Slash açıklamaları: `description_localizations` ile TR+EN (Discord istemci dilinde gösterir). Adlar yerelleştirilmez (I18N-2: prefix/slash tutarlılığı).

## 2. Kullanıcı deneyimi — dil seçimi (I18N-3 sentezi)

İlke: **komut adı her dilde aynı, bot kullanıcının dilini konuşur.**

1. **İlk slash temasında:** tercihi olmayan kullanıcıya yanıt sonrası tek tıklı ephemeral öneri ("Discord dilin Türkçe — bot da Türkçe konuşsun mu?"). Kabul = kayıt; ret = bir daha sorma.
2. **Turda (`f.tur`):** tercihi olmayana iki dilli seçim kapısı; tercihi olana gösterilmez.
3. **Kanonik yol `/language`:** butonlu, ephemeral, yalnızca sahibine; "kendi dilin", "sıfırla", yetkiliyse "sunucu varsayılanı" seçenekleri. Cooldown yok.
4. **Değişiklik güvenliği:** iki dilli teyit + Geri Al butonu; dil adları her dilde kendi dilinde (endonym) görünür.
5. **Öğretme:** yardım/tur her komutu Türkçe açıklama + İngilizce ad çiftiyle gösterir; prefix yazım-hatası önerisi kullanıcının dilinde konuşur.

## 3. Admin — sunucu varsayılan dili (I18N-4 sentezi)

- `/setup` paneline "Sunucu Dili" kategorisi (yalnızca adminler değiştirir; panel zaten sahiplik korumalı).
- Ziyaretçi kullanıcı: kendi kaydı varsa o, yoksa sunucu dili.
- Dil değişimi audit log'a yazılır; fabrika reset'i dili sıfırlamaz (ayrı buton).
- Web panelden dil ayarı Faz 3 sonrası opsiyonel.

## 4. Prefix komutlarının İngilizce'ye geçişi (I18N-2 sentezi)

- Envanter: 299 komut tanımı tarandı. Slash adları çoğunlukla İngilizce; Türkçe prefix adları İngilizce karşılıklara taşınacak.
- Eski Türkçe prefix adları: geçiş duyurusu + bir süre alias (süre kararı kullanıcıda).
- Açıklamalar prefix'te de kullanıcının dilinde; komut adı herkeste aynı İngilizce.

## 5. Fazlar ve kartlar

| Faz | İş | Kart tahmini | Kapı |
|---|---|---|---|
| 0 | FINAL-5 slash gruplama uygulama (122→55 slot; /ban, /timeout, /help, /tur dahil) | mevcut GRUP zinciri | — |
| 1 | i18n çekirdek: `core/i18n.py`, `locales/tr.json`+`en.json` iskeleti, DB metotları+`_ensure` tablolar, TTL cache, birim testler | 1 kart, ~3-5 sa | Şema onayı (insan DDL koşar) |
| 2 | Yüzeyler: `/language` + guild varsayılanı + otomatik kayıt hook'u; hata çekirdeği + embed helper göçü; `/help` + tur göçü | 2-3 kart, ~5-8 sa | Faz 1 |
| 3 | Cog cog göç: **yorumlar İngilizce'ye + kullanıcı metinleri anahtarlara** (aynı kartta, dosya başına) | ~11-12 kart, 3'er paralel, ~15-25 sa | Faz 1 + FINAL-5 |
| 4 | Çeviriler: EN tam sözlük; ek diller dil başına 1-2 kart (~15-18k kelime/dil); prefix adları EN geçişi + alias duyurusu | dil başına 4-8 sa | İlgili extraction bittikçe |
| 5 | Kapanış: dil matrisi smoke testleri (TR/EN + embed taşma kontrolü), FINAL merge, push, deploy, duyuru güncellemesi | 2 kart, ~4-6 sa | Tümü |

Toplam i18n kısmı: ~16-20 kart, ~30-50 subagent-saati + çeviri gözden geçirme; takvim ~3-5 gece dalgası.

Kod-İngilizcesi standardı Faz 1 ile yürürlüğe girer: yeni kodun yorumları İngilizce; Faz 3 kartları dosyayı hem İngilizceleştirir hem anahtarlara taşır (çift iş yok).

## 6. Paralellik ve güvenlik

- Dosya-disjoint kuralı: her cog kartı yalnız kendi dosyasına dokunur; çekirdek (Faz 1) bitmeden cog kartları başlamaz.
- Her kart: etki analizi + test (çeviri bütünlüğü: her dilde her anahtar var mı) + walkthrough.
- Güvenlik: dil değeri sabit listeden seçilir, SQL'e parametre gider; `locale_prompt_seen_at` bayrağı spam'i önler.
- Embed taşma riski: uzun dillerde (DE/FR) alan limitleri — Faz 5 matrisinde bilerek uzun çevirilerle test.

## 7. Kullanıcı kararları bekleyenler

1. Şema onayı: `user_lang_pref` + `guild_settings` tabloları (DDL scriptini sen koşacaksın) — web_sessions ile aynı desen.
2. Varsayılan dil: zincir sonu İngilizce mi, Türkçe mi? (Öneri: EN)
3. Eski Türkçe prefix adlarının alias süresi (süresiz / sürüm boyunca / hemen kaldır).
4. Hedef diller: EN ile başla, sonra hangileri? (DE/FR/ES önerilir)
5. FINAL-5 gruplama uygulama kartlarını şimdi açayım mı? (Faz 0 kapısı)

## 8. Kaynak belgeler

- 01-mimari.md — çekirdek, şema, enjeksiyon noktaları, fallback/test stratejisi
- 02-prefix-ingilizce.md — 299 tanım envanteri, fazlar, fayda/zarar tartısı
- 03-ux-dil-secimi.md — dil seçimi akışları, örnek öğretme tablosu, riskler
- 04-admin-sunucu-dili.md — guild varsayılanı şeması, audit, reset etkileşimi, performans
- 05-goc-plani.md — metin envanteri, kart listesi, süre tahmini, FINAL-5 sıralaması
- ../slash-grouping/INDEX.md — 122→55 gruplama planı
