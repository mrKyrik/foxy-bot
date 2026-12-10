# STATE — Kumiho projesi gece vardiyası durumu

**Son güncelleme:** 2026-12-11 00:28 (UTC+03:00)
**Dal:** `night/bug-scan`
**Bu vardiyada kod değişikliği yapılmadı.**
**Detaylı rapor:** [`docs/night-shift/analysis-2026-12-11.md`](docs/night-shift/analysis-2026-12-11.md)

---

## Nerede kaldık

Repo genelinde TODO/FIXME/HACK + bariz bug taraması tamamlandı. Kod tabanında işaretlenmiş TODO/FIXME/HACK **yok**; bulguların tamamı davranış analizinden çıktı (SQL dönüşüm testi, `pytest --collect-only`, git izleme denetimi, `compileall`).

**Doğrulanan temiz alanlar:** sözdizimi (compileall temiz), hardcoded secret yok, `eval/exec/shell=True/pickle` yok, SQL injection yüzeyi yok (dinamik parçalar whitelist), frontend'de `dangerouslySetInnerHTML` yok.

---

## Açık işler (öncelik sırası)

| # | Önem | Sorun | Yer | Durum |
|---|---|---|---|---|
| 1 | P0 | Oracle wallet arşivi git'te izleniyor (`Wallet_kumihodb.zip` → `cwallet.sso`, `ewallet.p12`, `tnsnames.ora`) | repo kökü | **AÇIK** — insan onayı gerekli (geçmiş temizliği + credential rotate) |
| 2 | P0 | `CREATE TABLE IF NOT EXISTS` Oracle'da çalışmıyor → komut registry bloğu her açılışta sessizce düşüyor | `main.py:578` | AÇIK |
| 3 | P0 | Rate limit proxy arkasında global + `ip_request_counts` sınırsız büyüyor | `web/api/main.py:56-78` | AÇIK |
| 4 | P0 | `verify_token` token tipini kontrol etmiyor → refresh token access olarak geçerli | `web/api/main.py:100-106` | AÇIK |
| 5 | P0 | `datetime.utcnow()` API tarafında duruyor (VUL-017 kapanışı eksik) | `web/api/main.py:621,627,677,685` | AÇIK |
| 6 | P1 | Kanal silmede hard-delete, soft-delete politikasını bozuyor (log isimleri kaybolur) | `main.py:626-632` vs `Events/server.py:75` | AÇIK |
| 7 | P1 | `on_ready` her reconnect'te tam senkronizasyon + owner DM + registry wipe | `main.py:526-607` | AÇIK |
| 8 | P1 | Cog yükleme CWD'ye bağımlı (`os.listdir("./Commands")`) | `main.py:486,499,513` | AÇIK |
| 9 | P1 | API DB wrapper hataları yutuyor, cursor sızdırıyor, 200+boş veri dönebiliyor | `web/api/main.py:257-373` | AÇIK |
| 10 | P1 | `checks.py` fail-open (DB hatasında admin kapatılmış komutu çalıştırır) | `core/checks.py:80-89` | AÇIK |
| 11 | P1 | Refresh token içinde 7 günlük Discord access token + localStorage | `web/api/main.py:623-628`, `web/dashboard/src/config.js` | AÇIK |
| 12 | P2 | CI'da test/lint kapısı yok; testler JWT_SECRET yokluğunda collect edilemiyor | `.github/workflows/`, `tests/` | AÇIK |
| 13 | P2 | Kökte 16 tek seferlik betik + `fix_bugs.py` içinde mutlak Windows yolu | repo kökü | AÇIK |
| 14 | P2 | `_translate_query` string literal içindeki `level`/`?` ifadelerini bozabilir | `core/database.py:210,214` | AÇIK (bugün tetiklenmiyor) |
| 15 | P2 | CORS dev origin'leri prod'da açık, hardcoded | `web/api/main.py:38-52` | AÇIK |
| 16 | P2 | `ecosystem.config.js`: mutlak interpreter, NODE_ENV=development, dashboard `vite dev` ile servis | `ecosystem.config.js` | AÇIK |
| 17 | P2 | `DBRow.__iter__` değer döndürüyor (dict sözleşmesi bozuk) | `core/database.py:38-39` | AÇIK |
| 18 | P2 | `@app.on_event` deprecated (lifespan'a geçiş) | `web/api/main.py:202,223` | AÇIK |
| 19 | P2 | Deploy workflow'ları: `npm install`, `appleboy/scp-action@master`, `main`+`fresh-main` | `.github/workflows/` | AÇIK |
| 20 | P2 | SQLite kalıntısı ölü kod (`MAIN_DB_PATH`, `init_db`) | `web/api/main.py:86,375` | AÇIK |
| 21 | P3 | Debug `print`'ler PII/SQL parametresi logluyor | `web/api/main.py:253,611` | AÇIK |
| 22 | P3 | Ölü dallar, `helper.py`, `needs.txt`, `.gitignore` karmaşası | `main.py:699,709`, kök | AÇIK |

**Kapalı:** yok (bkz. yukarıdaki not: bu dalda kod değişikliği yapılmadı).

---

## Sonraki vardiya için öneri

1. P0-2 (registry bloğu) ve P1-6 (hard-delete) tek dosyalık, düşük riskli düzeltmeler — ilk iş olarak uygun.
2. P0-1 insan kararı gerektiriyor: wallet rotate + `git filter-repo` geçmiş temizliği. Otomatik yapılmamalı.
3. P0-3/P0-4 API sertleştirmesi tek PR'da toplanabilir (auth + middleware).
4. P2-1 (CI test kapısı) sonraki tüm düzeltmelerin güvencesi olduğu için erken yapılmalı.

---

## Notlar / kısıtlar

- `.env` ve Oracle erişimi bu ortamda yok; testler bu yüzden yalnızca collect aşamasında doğrulanabildi.
- `.agents/AGENTS.md` kuralları: raporlar Tarih+Saat ile başlar, SSH izinsiz kullanılmaz, SQLite kullanılmaz, slash komut yok. P0-1 bu yüzden SSH/credential işlemi içeriyor → onay bekliyor.
