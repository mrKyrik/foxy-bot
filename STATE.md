# STATE — Repo Sağlık Durumu

Son güncelleme: **2026-12-11 00:36 (UTC+03)** · Dal: `night/health-check` · Dayanak commit: `d101629`

## 1. Test Durumu (özet)

| Komut | Sonuç |
|---|---|
| `python -m pytest tests/ -q` | **10 passed** (4.3 s) |
| `python -m unittest discover -s tests` | **10 passed / OK** |
| `python tests/test_api_endpoints.py` (doğrudan) | **4 test OK** |
| `python tests/test_backend_oracle.py` (doğrudan) | **6 test OK** |
| DB erişimi yokken (`DB_DSN` geçersiz) | API testleri **geçer**, Oracle testleri **net sebeple skip** |

Testler canlı Oracle Autonomous DB'ye karşı çalışır (thin mode, `tcps`/1522 EZConnect + TNS alias). Bağlantı için iki şey gerekir: `.env` (`DB_USER`/`DB_PASSWORD`/`DB_DSN`) ve `core/wallet/` içinde en az `tnsnames.ora` + `ewallet.pem` (cüzdan yolu `KUMIHO_WALLET_DIR` ile dışarıdan verilebilir). Bunlar yoksa Oracle testleri **skip** edilir, API testleri çalışmaya devam eder. Testler **salt-okunur**: `Database.init(ensure_schema=False)` sayesinde DDL (`ALTER TABLE ... ADD deleted_at`) test yolunda çalışmaz.

## 2. Bulunan Kök Nedenler ve Yapılan Düzeltmeler

### 2.1 `DPY-1002: connection pool is not open` — havuz durumu yalan söylüyordu (KÖK NEDEN)

Belirti: `pytest tests/` çalıştırıldığında `test_api_endpoints.py` sınıfı geçiyor, ardından `test_backend_oracle.py` içindeki 4 test `DPY-1002` / `AssertionError: unexpectedly None` ile patlıyordu. Dosyalar tek tek çalıştırıldığında ise hepsi geçiyordu.

Kök neden: `Database.close()` havuzu kapatıyor ama `self.pool` alanını temizlemiyordu. `shared_db` tek bir global nesne olduğu için, ilk test sınıfının `tearDownClass`'ı havuzu kapatıyor; ikinci sınıf `if not shared_db.pool` kontrolünde *kapalı ama truthy* havuz nesnesini görüp yeniden başlatmıyor, sonuçta kapatılmış havuza `acquire()` ediliyordu.

Düzeltme (`core/database.py`):
- `close()`: havuzu kapatmadan önce `self.pool = None`, `self._pool_open = False`.
- `init()`: artık **idempotent** — havuz açıksa hemen döner, kapalıysa/başarısızsa temizden yeniden kurar; hata durumunda `pool` ve `_pool_open` sıfırlanır.
- `is_pool_open()` eklendi. Not: `oracledb`'in `pool.opened` alanı "havuz açık mı" değil, **açık bağlantı sayısıdır**; bu yüzden durum `_pool_open` bayrağıyla tutuluyor (ilk denemede `pool.opened` kullanılmıştı, yanlış sonuç verdi).
- `init(ensure_schema=True)` parametresi: testler `False` geçerek şemaya dokunmaz.

Aynı hata uygulama kodunda da vardı: `web/api/main.py::get_db_connection` `if not shared_db.pool` kontrolü yüzünden kapatılmış havuza istek atabiliyordu (shutdown sonrası / başarısız init sonrası her istek `DPY-1002` üretirdi). `is_pool_open()` kontrolüne çevrildi; istek yolunda DDL denenmiyor (`ensure_schema=False`), şema DDL'i yalnızca startup'ta.

### 2.2 Testler `.env` olmadan toplanamıyordu

`.env` (gitignore'lu) olmayan bir klonda `pytest` koleksiyon aşamasında ölüyordu: `web/api/main.py` import anında `RuntimeError: JWT_SECRET is not set in environment variables!`.

Düzeltme: `tests/conftest.py` ve `tests/dbtools.py` içinde **yalnızca testler için geçerli, açıkça sahte** bir `JWT_SECRET` varsayılanı (`os.environ.setdefault`) — gerçek sır okunmuyor/yazılmıyor. Varsayılan `dbtools` içinde de olduğu için testler pytest olmadan da (`python tests/test_x.py`) çalışır.

### 2.3 Oracle testleri DB yokken "başarısız" görünüyordu

`tests/dbtools.py::ensure_pool(require=...)`:
- `require=True` (canlı DB entegrasyon testleri): bağlantı kurulamazsa `SkipTest` ile sınıf atlanır, mesajda gerçek sebep yazar.
- `require=False` (API testleri): endpoint'ler zaten DB yokken `0`/boş dönüyor, testler şekil ve yetki kontrolüne devam eder.

Doğrulandı: geçersiz DSN ile `GET /api/global_stats` → `200 {"total_guilds": 0, "total_users": 0}`, Oracle sınıfı skip.

### 2.4 `test_06` süre eşiği ağ gecikmesini ölçüyordu

Ölçüm, havuzun ilk sorgusundaki TLS/ağ el sıkışmasını da kapsıyordu (uzak bulut DB'de 1.0 s eşiği flaky). Bir ısınma sorgusu eklendi, ölçüm `time.perf_counter()` ile yapılıyor ve eşik 2.0 s (indexsiz tam tarama bu tabloda bunun çok üzerinde).

### 2.5 `.gitignore` deliği: `tests/` altındaki önbellek dosyaları takibe açıktı

`test_*.py` + `!tests/**` kombinasyonu `tests/__pycache__/*.pyc` dosyalarını "ignore edilmemiş" hale getiriyordu (yanlışlıkla commitlenebilirdi). `!tests/**` sonrasına `__pycache__/` ve `*.py[cod]` tekrar eklendi.

Ayrıca `requirements-dev.txt` eklendi (`pytest`, `httpx`) — testler artık [`requirements.txt`](requirements.txt) + dev dosyasıyla yeniden üretilebilir.

## 3. Bilinen Riskler / Açık Konular

1. **Testler canlı (prod) Oracle'a bağlanıyor.** Sorgular salt-okunur olsa da testlerin ayrı bir şema/kullanıcı ile çalıştırılması tercih edilir. Şu an `d101629` tablosundaki gerçek verilere karşı doğrulama yapılıyor (ör. `channel_cache` 171 satır).
2. **Testlerin çoğu `unittest` + tek global event loop** kullanıyor; `pytest-asyncio` yok. Yeni testler eklenirken bu desen korunmalı, aksi halde havuz bağlama (loop binding) hataları geri gelir.
3. **DB düşükken istek başına yeniden bağlanma denemesi:** `get_db_connection` her istekte havuzu açmayı dener (mevcut davranış korundu). Bağlantı yoksa her istek DNS/TCP timeout maliyeti öder; bir "retry cooldown" eklenmesi ileride düşünülebilir.
4. `web/api/main.py` hâlâ `@app.on_event` (deprecated, FastAPI ≥0.100) kullanıyor; davranış doğru, sadece uyarı üretiyor.
5. `tests/test_backend_oracle.py` içinde kullanılmayan `Database` importu ve `datetime` importu var (zararsız).

## 4. Testleri Çalıştırma

```bash
# bağımlılıklar
pip install -r requirements.txt -r requirements-dev.txt

# tercih edilen
python -m pytest tests/ -q

# pytest olmadan
python -m unittest discover -s tests

# canlı DB'ye erişim yoksa: API testleri geçer, Oracle testleri skip edilir
```


## 2026-12-12 — voice print->logger (t_532631cf)

web/api/main.py delete/kick voice handlerlarindaki 3 print logger.exception oldu (donusler ayni); yeni tests/test_voice_error_logging.py; 17 ilgili test gecti. Bkz. docs/night-shift/WALKTHROUGH.md 2026-12-12 06:34 bolumu.
