# Kumiho — Çalıştırma ve Bakım Geliştirici Rehberi

**Tarih ve Saat:** 2026-12-11 12:10 (Asia/Istanbul, +03:00)  
**Kapsam:** Kurulum, `.env`, PM2, sunucu/deploy akışı, GitHub secret'ları, sorun giderme, git dalları + kodun dosya dosya açıklaması  
**Yöntem:** Bu belge yalnızca bu checkout'taki kod dosyaları doğrudan okunarak yazılmıştır; her teknik iddia `dosya:satır` ile doğrulanabilir. Kod değiştirilmedi. Push/deploy/SSH yapılmadı, gerçek `.env` okunmadı.  
**Temel alındığı HEAD:** `night/doc-isletme` dalı, `29a9585` civarı (aşağıdaki dal envanteri bu daldan alınmıştır).

> ⚠️ **Önemli düzeltmeler (kodda doğrulandı):**
> 1. Repo kökünde örnek dosya adı `.example-env`'dir (`.env.example` **değil**); `README.md:52`'deki `cp .env.example .env` adımı bu yüzden çalışmaz. Bkz. §3.3.
> 2. Bu checkout'ta `.github/workflows/` altında **yalnız 3 workflow** vardır: `deploy-dashboard.yml`, `deploy-docs.yml`, `deploy-landing.yml`. `ci.yml` bu dalda **yoktur**.
> 3. Bot ve API için otomatik deploy workflow'u **yoktur**; yalnızca statik web çıktıları (dashboard/docs/landing build) SCP ile sunucuya gider. Bkz. §5.

---

## İçindekiler

1. [Mimari özet ve veri akış şeması](#1-mimari-özet-ve-veri-akış-şeması)
2. [Kurulum — adım adım walkthrough](#2-kurulum--adım-adım-walkthrough)
3. [`.env` anahtarları](#3-env-anahtarları)
4. [PM2 ile çalıştırma](#4-pm2-ile-çalıştırma)
5. [Sunucu (144.24.243.224) ve deploy akışı](#5-sunucu-14424243224-ve-deploy-akışı)
6. [Git dalları ve merge kuralları](#6-git-dalları-ve-merge-kuralları)
7. [Dosya dosya açıklama: Python bot](#7-dosya-dosya-açıklama-python-bot)
8. [Dosya dosya açıklama: Web API](#8-dosya-dosya-açıklama-web-api)
9. [Veri katmanı (Oracle)](#9-veri-katmanı-oracle)
10. [Dosya dosya açıklama: Frontend'ler](#10-dosya-dosya-açıklama-frontendler)
11. [Testler](#11-testler)
12. [Sık yapılan değişiklikler için adım adım rehber](#12-sık-yapılan-değişiklikler-için-adım-adım-rehber)
13. [Sorun giderme](#13-sorun-giderme)
14. [Bilinen riskler](#14-bilinen-riskler)
15. [Ek A — Tüm dosya kapsama envanteri](#ek-a--tüm-dosya-kapsama-envanteri)

---

## 1. Mimari özet ve veri akış şeması

Kumiho tek repoda dört çalıştırılabilir parçadan oluşur:

| Parça | Teknoloji | Giriş noktası | Port / çıktı |
|---|---|---|---|
| Discord botu | Python, `discord.py` | `main.py:818` (`main()`) | Discord gateway (dışarı açılan port yok) |
| Web API | Python, FastAPI + Uvicorn | `web/api/main.py:2243-2245` (`uvicorn.run("main:app", host="0.0.0.0", port=3001)`) | `3001` |
| Dashboard (panel) | React 19 + Vite | `web/dashboard/src/main.jsx:8-12` | Dev'de Vite (5173 varsayılanı örnek env'de geçer); prod'da statik `dist` |
| Docs sitesi / Landing | Docusaurus / React+Vite | `web/docs/docusaurus.config.js`, `web/landing/src/main.jsx:6-9` | Statik build çıktısı |

Ortak kalıcı veri katmanı **Oracle Autonomous Database**'dir; bot ve API aynı tabloları paylaşır. Bot tarafında tüm sorgular `core/database.py:162` `Database` sınıfının ince mod async havuzu üzerinden yürür (`.agents/AGENTS.md:11-12` kuralı da bunu zorunlu kılar). JSON dosyaları yalnızca üç alt sistemde yan kalıcılık olarak kullanılır: automod (`Commands/automod.py:26`), giveaway (`Commands/giveaways.py:24`), fun cevapları (`Commands/fun.py:30` civarı).

### 1.1 Metin veri akış şeması

```
Discord kullanıcı mesajı (f. prefix)
  │
  ├─► main.py:769 on_message ──► bot_bans SQL kontrolü (fail-open, bkz §14)
  │        └─► process_commands
  │              └─► Cog komutu (Commands/*)
  │                     ├─► core/checks.py:106 kumiho_check predicate
  │                     │     └─► evaluate_kumiho_permissions (core/checks.py:20)
  │                     │           └─► bot_commands_registry + command_permissions (DB)
  │                     └─► bot.db.execute/fetch* (core/database.py)
  │                           └─► SQLite-dialect SQL otomatik Oracle'a çevrilir
  │                           └─► Oracle Autonomous DB (thin pool, min 2 / max 20)
  └─► Events/* listener'ları (mesaj silme/düzenleme, üye, ses, davet, audit...)
        └─► log_settings / db_log_settings şalterleri + kanal ID'leri (DB)
              ├─► Discord log kanalına embed
              └─► db_event_logs / admin_events tabloları (panelde görünür)

Web paneli (dashboard)
  │
  ├─► Discord OAuth ──► POST /api/auth/discord/callback (web/api/main.py:729)
  │        └─► JWT access (15 dk) + refresh (7 gün); Discord token bellek kasasında (sid)
  ├─► REST istekleri: config.js:25-34 Authorization: Bearer <kumiho_token>
  │        └─► verify_token → verify_guild_access → verify_write/owner (web/api/main.py:290-358)
  ├─► Yazma işlemleri DB tablolarına ──► bot bunları periyodik döngülerle uygular:
  │        ├─► Commands/forms.py:590 web_actions_loop (5 sn)  — web form eylemleri
  │        └─► Commands/leveling.py:949 rank_bg / webhook yaşam döngüsü
  └─► Banner yükleme: tek kullanımlık upload_tokens (Commands/leveling.py:504 üretir,
       web/api/main.py:2118 tüketir)
```

### 1.2 Açılış akışı (bot)

`main.py:818` `main()` → `handle_crash` exception handler kurulur → `bot.db = Database()` → `bot.db.init()` (`core/database.py:181`, Oracle havuzu açılır) → `load_cogs()` (`main.py:487`: `Commands/`, `Commands/administration/`, `Events/` altındaki `_` ile başlamayan `*.py` dosyaları extension olarak yüklenir; hata yalnız loglanır, `_SKIP={"moderation"}` legacy istisnası `main.py:494`) → `bot.start(TOKEN)`; `finally` bloğunda `db.close()` (`main.py:826-832`).

`on_ready` (`main.py:535`) reconnect guard'ı (`_ready_done`) sonrası arka planda `bg_sync_cache()` ile tüm guild rol/kanal/üye cache'ini yazar, presence'i kurar, sahibe DM atar ve `bot_commands_registry`'yi komut ağacından yeniden yazar (`main.py:596-619`).

### 1.3 Kalıcı View kaydı (bot)

`KumihoBot.setup_hook()` (`main.py:446`) yalnızca şu kalıcı (`timeout=None`) buton/menü ailelerini kaydeder: ticket (`:449-452`), özel ses/AdminVoicePanel (`:458-460`), form (`AdminReviewView`, `DynamicFormTriggerButton`, `DynamicFormRoleSelect`, `:466-469`). `Commands/administration/setup.py` içindeki View'lerin çoğu kayıtlı **değildir** → restart sonrası eski setup mesajlarının butonları cevap vermez (§14, Risk 6).

---

## 2. Kurulum — adım adım walkthrough

### 2.1 Ön koşullar

- Python 3.12 (README ve workflow'lar bu sürümü esas alır; `requirements.txt` pinleri gevşek aralıklıdır).
- Node.js 20 (docs `package.json` motorunda `>=20`; deploy workflow'larında `node-version: '20'` — `deploy-dashboard.yml:24`).
- Oracle Autonomous DB erişimi + **wallet** (`core/wallet/` altına `Wallet_<db>.zip` içeriği; özellikle `tnsnames.ora` ve `ewallet.pem`) — `README.md:37,54-55`, `STATE.md:15`. Wallet ve `.env` olmadan bot/API **çalışmaz**.
- Bot tarafı başlatma her zaman **repo kökü** çalışma dizininden yapılmalıdır (göreli yollar: `Data/*.json`, `core/logger.py:20` log yolu `Data/discord.log`, fontlar `Data/fonts/`).

### 2.2 Bot + API (Python)

```bash
git clone https://github.com/mrKyrik/foxy-bot.git   # README.md:41-42
cd foxy-bot
python -m venv venv                                  # README.md:45 (Windows'ta venv\Scripts\activate)
source venv/bin/activate                             # veya: venv\Scripts\activate
pip install -r requirements.txt                      # README.md:49
pip install -r requirements-dev.txt                  # yalnızca test için, STATE.md:69
```

Sonra §3'teki tabloya göre kökte `.env` oluşturun (örnek dosya adı tuzağına dikkat: kökteki dosya `.example-env`'dir).

Geliştirme başlangıcı:

```bash
python main.py            # bot, README.md:58
cd web/api && python main.py   # API (main.py:2243-2245, 0.0.0.0:3001)
```

### 2.3 Dashboard / Landing / Docs (Node)

Her biri ayrı `package.json`'a sahiptir; kökten tek komut yoktur:

```bash
cd web/dashboard && npm ci && npm run dev     # panel (scripts: package.json:6-11)
cd web/landing   && npm ci && npm run dev     # landing (oxlint kullanır, eslint değil)
cd web/docs      && npm ci && npm run start   # Docusaurus (package.json:5-15)
```

Dashboard için `web/dashboard/.env.example`'i `.env` olarak kopyalayın (`VITE_API_BASE_URL`, `VITE_DISCORD_REDIRECT_URI` — bkz §3.2). Dev'de API tabanı `web/dashboard/src/config.js:19-22` gereği `http://<host>:3001/api` olur.

### 2.4 Testleri çalıştırma

```bash
pip install -r requirements.txt -r requirements-dev.txt   # STATE.md:69
python -m pytest tests/
```

Notlar:

- Test fixture'ları sahte `JWT_SECRET` yazar (`tests/conftest.py:18-20`) — gerçek `.env` olmadan toplama (collection) yine de yapılabilir; `.env` yoksa `RuntimeError: JWT_SECRET is not set` hatası **test hatası değil ortam eksikliğidir** (`STATE.md:33-37`, `docs/DEVELOPER_GUIDE.md:203`).
- Oracle testleri canlı prod DB'ye **salt-okunur** bağlanır (`tests/dbtools.py:28-52`, `ensure_schema=False`); DB kapalıyken bu testler skip eder, API testleri (`GET /api/global_stats → 200 {0,0}`) geçmeye devam eder (`STATE.md:13,41-45`).
- Commit öncesi test çalıştırmak zorunlu kuraldır (`.agents/AGENTS.md:25`).

---

## 3. `.env` anahtarları

> Bu bölümde yalnızca **kodun gerçekten okuduğu** anahtarlar listelenir. Gerçek değerler bu belgeye yazılmaz.

### 3.1 Python tarafı (`main.py`, `core/database.py`, `web/api/main.py`)

| Anahtar | Okunduğu yer | Varsayılan | Zorunluluk |
|---|---|---|---|
| `DISCORD_TOKEN` (ayrıca `TOKEN` fallback'i `main.py:37-39`) | `main.py:37`; API canlı endpoint'leri `web/api/main.py:222,676,1591,1606` | yok | Bot için **zorunlu**; yoksa `RuntimeError` |
| `JWT_SECRET` | `web/api/main.py:226,228-229` | yok | API için **zorunlu**; yoksa hard-fail `RuntimeError` |
| `DB_USER` / `DB_PASSWORD` / `DB_DSN` | `core/database.py:199-201` (ayrıca `web/api/main.py:380-382`'de okunup kullanılmayan okumalar var) | yok | Havuz açılışı için gerekli |
| `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` | `web/api/main.py:223-224,741-742` | yok | OAuth callback için gerekli |
| `DISCORD_REDIRECT_URI` | `web/api/main.py:225`, gövde değeri yoksa bu kullanılır (`:733`) | yok | OAuth için fiilen gerekli |
| `OWNER_ID` | `main.py:40-42`; `web/api/main.py:674`; `core/checks.py:18,44` | yok | Bot sahibi bypass'ı; yoksa karşılaştırma eşleşmez |
| `KUMIHO_WALLET_DIR` | `core/database.py:50` | `core/wallet` | Hayır |
| `CORS_ORIGINS` | `web/api/main.py:99` (`parse_cors_origins` `:91-107`) | 5 origin'lik liste (`:82-88`): prod duckdns + `localhost:5173/3000` | Hayır; boş/set'sizse varsayılan |
| `TRUST_PROXY_HEADERS` | `web/api/main.py:154` | `""` (kapalı) | Hayır; `1/true/yes/on` açık demektir |
| `STATUS`, `MY_TWITCH_ACCOUNT` | yalnızca `.example-env:3-4`'te görünür | — | İncelenen kod yollarında **okunmuyor** (presence `main.py:40-42` bu anahtarları okusa da kullanım doğrulanmadı) |
| `EXTRA_ADMIN_IDS` | `Commands/owner.py:22` | — | Bot sahibi yanına ek admin ID'leri (§7) |

`.env` yükleme: `web/api/main.py:113,221` (dotenv) ve `core/database.py:44-46,196-197`.

### 3.2 Dashboard (Vite) tarafı

| Anahtar | Okunduğu yer | Not |
|---|---|---|
| `VITE_API_BASE_URL` | `web/dashboard/src/config.js:19` | Örnek: `web/dashboard/.env.example:3` → `http://localhost:3001/api`; yoksa dev'de `http://<host>:3001/api`, prod'da same-origin `/api` (`config.js:19-22`) |
| `VITE_DISCORD_REDIRECT_URI` | `web/dashboard/src/pages/LoginPage.jsx:57` | Örnek: `.env.example:6`; yoksa `<origin>/auth/callback` |
| `VITE_DISCORD_CLIENT_ID` | `web/dashboard/src/pages/LoginPage.jsx:56` | Örnek dosyada **yok**; yoksa kod içinde gömülü yedek client id kullanılır |

### 3.3 Örnek dosyalar — bilinen eksikler

- Kök örnek dosya: **`.example-env`** (yalnızca `DISCORD_TOKEN`, `OWNER_ID`, `STATUS`, `MY_TWITCH_ACCOUNT`, yorumda `CORS_ORIGINS` — `.example-env:1-5`). `JWT_SECRET`, `DB_*`, `DISCORD_CLIENT_*`, `KUMIHO_WALLET_DIR`, `TRUST_PROXY_HEADERS` bu dosyada **yoktur**; `README.md:52`'deki `cp .env.example .env` bu yüzden başarısız olur. Yeni geliştirici `.env`'yi §3.1 tablosundan elle kurmalıdır.
- Dashboard örneği: `web/dashboard/.env.example:3,6` (yukarıdaki iki anahtar). `VITE_DISCORD_CLIENT_ID` örnekte yok.
- `.gitignore` `.env`, `*.pem`, wallet dosyalarını ve `*.ovpn`'i repo dışında tutar (`.gitignore:2,39-48,69`); geçmişe sızmış sırların temizliği **insan onayı** gerektirir, otomatik rotate/purge yapılmaz (`.gitignore:75-77`).

---

## 4. PM2 ile çalıştırma

Üretim süreci tanımı: `ecosystem.config.js:1-35`. Python yorumlayıcısı `BOT_PYTHON` env'i ile ezilebilir; varsayılan `/home/ubuntu/prc/foxy/venv/bin/python3` (`:1`). Üç uygulama, hepsi `watch: false`, `NODE_ENV: "production"`:

| Uygulama | Script / cwd | Kaynak |
|---|---|---|
| `Kumiho-Bot` | `main.py`, `cwd: "."` (repo kökü) | `ecosystem.config.js:5-14` |
| `Kumiho-API` | `main.py`, `cwd: "./web/api"` | `ecosystem.config.js:15-24` |
| `Kumiho-Dashboard` | `./node_modules/vite/bin/vite.js --host 0.0.0.0`, `cwd: "./web/dashboard"` | `ecosystem.config.js:25-34` |

```bash
pm2 start ecosystem.config.js
pm2 status && pm2 logs Kumiho-Bot
```

Kurallar (`.agents/AGENTS.md:8-9`):

- Başlatma/yönetim WSL üzerinden **PM2** ile yapılır; ham `node`/`python` süreçleri kullanılmaz.
- `README.md:60-63`'teki alternatif tekil komutlar (`pm2 start main.py --interpreter python3`, API ve `pm2 start npm -- run dev --prefix web/dashboard`) ecosystem tanımıyla birebir aynı değildir; üretimde ecosystem esas alınır.

**Dikkat:** Sunucuda **build yapılmaz**. `npm run build` sunucuda çalıştırılırsa `dist` izinleri bozulur ve `EACCES` çökmeleri oluşur (`.agents/AGENTS.md:5`). Build yalnızca CI'da yapılır (§5).

---

## 5. Sunucu (144.24.243.224) ve deploy akışı

### 5.1 Sunucu kimliği (kodda doğrulananlar)

- Sunucu IP'si: `144.24.243.224` (Ubuntu) — `.agents/AGENTS.md:33`; SSH örneği `ssh ubuntu@144.24.243.224` aynı dosyada `:4`.
- Deploy hedef dizini: `/home/ubuntu/prc/foxy` — üç workflow'da da `target` (`deploy-dashboard.yml:40` ve eşdeğer satırlar). Python venv varsayılan yolu da bu dizindedir (`ecosystem.config.js:1`).
- **Kural:** VPS'e kullanıcıdan o işlem için açık izin olmadan SSH/SCP yapılmaz (`.agents/AGENTS.md:4`). Bu belge için de SSH **yapılmadı**; sunucunun canlı durumu bu belgede doğrulanmamıştır.

### 5.2 Workflow'lar (bu checkout'ta mevcut 3 dosya)

Ortak desen (üç workflow'da da aynı):

| Adım | Değer | Kaynak (dashboard örneği) |
|---|---|---|
| Tetik | `push` → branch `main` veya `fresh-main` + ilgili path | `deploy-dashboard.yml:3-10` |
| Runner | `ubuntu-latest`, `timeout-minutes: 15` | `:14-15` |
| Build | Node 20 → `npm ci` → `npm run build` | `:20-31` |
| Teslim | `appleboy/scp-action@v1.0.0`, `overwrite: true`, hedef `/home/ubuntu/prc/foxy` | `:34-41` |

| Workflow | İzlediği path'ler | SCP kaynağı |
|---|---|---|
| `deploy-dashboard.yml` | `web/dashboard/**` + workflow'un kendisi | `web/dashboard/dist` (`:39`) |
| `deploy-docs.yml` | `web/docs/**` + workflow'un kendisi | `web/docs/build` (`:39`) |
| `deploy-landing.yml` | `web/landing/**` + workflow'un kendisi | `web/landing/dist` (`:39`) |

**Kapsam dışı (önemli):** Bot (`main.py`, `Commands/`, `Events/`, `core/`) ve API (`web/api/`) için workflow deploy'u **yoktur**. Bu değişiklikler sunucuya nasıl ulaştıysa (manuel/kullanıcı kontrollü akış) bu repodaki dosyalardan doğrulanamaz; bu belge o akış hakkında iddia üretmez.

### 5.3 GitHub secret'ları (yalnızca isimler)

Üç workflow'da da aynı üç secret kullanılır (`deploy-dashboard.yml:36-38`):

| Secret | Kullanıldığı yer | Anlamı |
|---|---|---|
| `VPS_IP` | `host:` | Hedef sunucu adresi (sayı değeri repoda yazmaz; sunucu bağlamı `.agents/AGENTS.md:33`) |
| `VPS_USER` | `username:` | SSH kullanıcısı |
| `VPS_SSH_KEY` | `key:` | SCP için private key |

Secret değerleri bu belgede **bulunmaz** ve bulunmamalıdır.

### 5.4 Deploy öncesi kontrol listesi (dosyalardan türetilmiş)

1. Değişikliğin yolu workflow'un `paths:` filtresiyle eşleşiyor mu? (örn. `web/dashboard/**`)
2. Hedef dal `main` veya `fresh-main` mi? Başka daldaki push deploy **tetiklemez**.
3. Yerelde ilgili testler çalıştı mı? (`.agents/AGENTS.md:25` — test çalışmadan commit kuralı)
4. Sunucuda build çalıştırmayın; build CI'da (§4).

---

## 6. Git dalları ve merge kuralları

### 6.1 Repoda yazılı olan kurallar (yalnız bunlar doğrulanabilir)

- **Deploy dalları:** Yalnızca `main` ve `fresh-main` push'ları deploy tetikler (workflow `branches:` listeleri). Bu fiilî bir dal kuralıdır; merge stratejisi değildir.
- **Test kapısı:** Commit öncesi ilgili testler çalıştırılmalıdır (`.agents/AGENTS.md:25`, `docs/DEVELOPER_GUIDE.md:200`).
- **Geriye dönük uyumluluk:** Zero breaking changes (`.agents/AGENTS.md:26`).
- **Rapor adlandırma:** `docs/<son_commit_hash>-<ozellik>_report.md`, başlıkta tarih-saat (`.agents/AGENTS.md:29-30`). Bu belgenin bulunduğu dal da (`night/doc-isletme`) bu geleneğin parçasıdır.
- **Uzaktan işlem yasağı:** İzinsiz SSH yok, sunucuda build yok (`.agents/AGENTS.md:4-5`).

### 6.2 Dal envanteri (bu checkout, `git branch -a` özeti)

- Ana hat: `main`, `fresh-main`, bu görevin dalı `night/doc-isletme`.
- Çalışma dalları deseni: `night/<konu>` (örn. `night/ci-gate`, `night/dashboard-inline-errors`, `night/webapi-error-leak-b`, `night/doc-bot-cekirdek`, `night/doc-veri-katmani`, `night/doc-web-api`, `night/doc-web-panel`, `night/doc-komutlar`) — gece vardiyası işleri bu desenle dal + kısa commit + rapor ile yürür.
- Diğerleri: `feature/db`, `analyze-project-architecture-documentation`, `document-gemini-feature-commands` ve worktree dalları (`kumiho/t_<id>-...`).
- Not: `STATE.md:3`'teki `night/health-check @ d101629` kaydı bu checkout'ta **güncel değildir** (eski durum notu); dal gerçekleri `git branch` çıktısından alınmalıdır.

### 6.3 Repoda **bulunmayan** kurallar (uydurma yok)

İncelenen dosyalarda (README, STATE, AGENTS, DEVELOPER_GUIDE, workflow'lar) biçimsel **PR/merge/branch-protection kuralı tanımlı değildir**: squash mı merge mi, kim onaylar, `main`'e doğrudan push serbest mi — hiçbiri yazılı değildir. Bu yüzden bu belgede merge kuralı **ilan edilmez**; yalnızca gözlenen fiilî desen (yukarıda) aktarılır. Yazılı merge kuralı istenirse ayrı bir onaylı görev gerekir.

---

## 7. Dosya dosya açıklama: Python bot

**Ortak desen (tüm cog'lar):** `async def __init__(self, bot)` → komutlar `@commands.command/group` + `@kumiho_check('public'|'owner')`, imza `(self, ctx, ...) -> None`; çağıran = discord.py dispatch → `core/checks.py:106` predicate. Her modülün sonunda `async def setup(bot)` bulunur; çağıran `main.py:487` `load_cogs`. **İstisnalar ayrıca işaretlenmiştir.**

### 7.1 `main.py` (838 satır)

Amaç: giriş noktası, help sistemi, bot olayları, anti-crash. Prefix `f.` (`main.py:477`); intent'ler message_content/members/presences/voice_states/invites (`:56-62`).

| Öğe | Ne yapar / parametreler-dönüş | Kim çağırır |
|---|---|---|
| `main()` `:818` | Exception handler kurar, DB'yi açar, cog'ları yükler, `bot.start(TOKEN)`; sonunda `db.close()` | `__main__` |
| `load_cogs()` `:487` | `Commands/`, `Commands/administration/`, `Events/` altındaki `*.py`'leri yükler; hatayı loglar, bot eksik cog ile devam eder (`:501-528`); `_SKIP={"moderation"}` (`:494`) | `main()` |
| `KumihoBot` `:440`, `setup_hook()` `:446` | Kalıcı View'leri kaydeder (§1.3) | discord.py |
| `HelpPagesView` `:68`, `MyHelp(DefaultHelpCommand)` `:247` | `f.help` sayfaları; owner kategorisi yetkisizinden gizlenir (`send_bot_help:289`); 120 sn timeout | discord.py `f.help` |
| `on_ready()` `:535` | Reconnect guard (`:540-543`); `bg_sync_cache()` `:552`; presence `:571`; owner DM `:582`; `bot_commands_registry` yeniden yazar `:596-619` | discord.py |
| `on_guild_join/channel_create/delete/update` `:629-663` | Kanal cache senkronu; silme soft-delete'dir (`:644`) | discord.py |
| `_handle_command_error` `:671`, `on_command_error` `:736`, `on_app_command_error` `:752` | Komut hata eşlemesi; `CheckFailure` log-only (`:729`) | discord.py |
| `on_message(message)` `:769` | Bot-ban SQL kontrolü; DB hatasında `pass` → **fail-open** (`:782-783`) | discord.py |
| `handle_crash/handle_sys_crash/handle_thread_crash` `:791-803` | Yalnızca loglar; otomatik kurtarma yok | event loop |

### 7.2 `core/` 

- **`core/__init__.py`** (2 satır): paket işareti, işlev yok.
- **`core/logger.py`**: `setup_logging(log_file="Data/discord.log", level=INFO)` (`:20`); idempotent (`_CONFIGURED` `:29`), dönen dosya 5MB×3 DEBUG + INFO konsol (`:48-71`), `discord.*` WARNING (`:75-77`). Çağıran: `main.py:50` (modül yüklenirken). Risk: yol göreli — CWD kök değilse log yanlış yere gider.
- **`core/checks.py`** (122): Merkezi yetki. `evaluate_kumiho_permissions(interaction_or_ctx, cmd_name, default_access) -> bool` (`:20`): DM kuralı (`:36`), bot sahibi (`OWNER_ID`) ve guild sahibi bypass (`:44-50`), DB `command_permissions.is_enabled/allowed_roles` JSON rol kontrolü (`:56-79`), admin bypass (`:89`), fallback owner-raise/public-True (`:93-98`); DB hatası **fail-closed** `CommandNotAllowed` (`:80-84`). Dekoratörler: `kumiho_check(default_access="public")` (`:100`, prefix; `__kumiho_default_access__` işaretler, registry bunu okur `:105`) ve `kumiho_app_check` (`:112`, slash). Her komutta 1 SQL sorgusu; bozuk `allowed_roles` JSON'u herkese red verir (`:70-72`).
- **`core/embed.py`** (93): `EmbedBuilder(title, description, color=blurple)` (`:25`) fluent API: `set_author/set_thumbnail/set_image/set_footer/add_field/set_timestamp/set_color` (`:44-85`, hepsi `self`), `build() -> discord.Embed` (`:91`). Çağıran: tüm cog'lar.
- **`core/utils.py`** (105): `json_load(file) -> dict` (`:24`, yok/bozuk → `{}`), `json_save(file, data)` (`:46`, atomik değil), `parse_duration(str) -> int` saniye (`:71`; `10m/2h30m/1d`, birimsiz = dakika), `CONFIRM_WORDS` (`:105`).

### 7.3 `Commands/administration/`

- **`moderation.py`** (1202): `Moderation` cog (`:31`). Yardımcılar: `_can_use_panel(interaction) -> bool` (`:47`, fail-closed), `_panel_ctx` (`:59`, sahte ctx), `_log(ctx, action_type, target_id, reason)` (`:65`; `bot.dispatch("mod_action", ...)` + `log_admin_event` `:74-82`), `can_moderate(ctx, user) -> bool` (`:84`). Komut deseni (hepsi owner + ilgili izin): `kick:122, ban:154, unban:186, softban:214, timeout:273, untimeout:316, purge:348, slowmode:377, warn:431, warns:470, clearwarn:506, vmute:541, vunmute:565, vdeafen:589, vundeafen:613, vdisconnect:637, vmove:663, create_channel:700, delete_channel:713, nuke:732, modlogs:757, modpanel:805`. Modül düzeyi: `parse_timeout_duration:815`, `parse_purge_amount:832`, `_show_confirm:841`; UI: `ModConfirmView:854, ReasonModal:928, TimeoutModal:956, PurgeModal:992, UnbanModal:1018, SlowmodeModal:1052, MemberSelect:1074, ModPanelView(timeout=None):1111` (buton/modal adımları `_can_use_panel` ile yeniden yetkilendirilir).
- **`settings.py`** (216): Discord log kanalları + şalterleri (`log_settings`). `get_log_settings(guild_id)` (`:21`), `log` grubu (`:27`), `log_set(ctx, log_type, channel)` (`:39`), `_toggle_log(ctx, column_name, state, log_name)` (`:57`; `log_settings` + `db_log_settings` senkron `:64-73`). Alt gruplar tek satır delege eder: `log_text/delete/edit:80-88`, `log_voice/join/switch/stream:93-105`, `log_mod/role/channel/msg:110-122`, `log_server/update/emoji/role/perm:127-143`, `log_warn/add/remove:148-156`, `log_ticket/create/close:161-169`, `log_app/create/accept/reject:174-186`, `log_invite/create/use:191-199`, `log_role/add/remove:204-212`. **Kritik istisna:** bu cog'da hiç `@kumiho_check`/`cog_check` yok (doğrulandı: grep boş) → herhangi bir üye log kanalını değiştirebilir/şalteri kapatabilir. Bkz §14 Risk 1.
- **`db_settings.py`** (322): Web-panel DB log şalterleri (`db_log_settings` + `db_event_logs`), `settings.py` ile simetrik desen: `db` grubu (`:21`), `_toggle_db_log(ctx, column_name, state, log_name)` (`:121`), alt gruplar `text/voice/mod/server/warn/ticket/app/invite/role` (`:142-274`), `dblog(ctx, event_type, user, limit)` (`:279`). **Aynı kritik istisna:** yetki kontrolü yok; herkes şalter çevirebilir ve `dblog` ile log geçmişini okuyabilir (`:20,278`).
- **`permissions.py`** (215): Slash yetki yönetimi (`command_permissions`, `panel_access_controls`). `yetki` grubu: `ekle(interaction, komut_adi, rol):26, kaldir:61, listele:87`; `komut-kapat:115, komut-ac:136`; `panel_yetki` grubu: `ekle(interaction, hedef, seviye):163, sil:183, listele:197`. **İstisna:** slash komutlarda `@kumiho_app_check` yerine prefix `@kumiho_check("owner")` kullanılmış (`:26` vb.) — app tarafında predicate'in `ctx.command` beklentisiyle çalışması doğrulanmalıdır. `@app_commands.default_permissions(administrator=True)` yalnızca Discord UI gizlemesidir, gerçek denetim değildir.
- **`setup.py`** (1523): `SetupSystem` (`:1499`) + `setup_cmd(ctx)` (`:1511`, owner) → `SetupMainView/SetupDropdown:1492,1398`. Dosyanın ~%95'i View/Select/Modal sınıflarıdır: log (`LogToggleView:22, LogDetailedSettingsDropdown:100, LogSetupView:140`; `LOG_CATEGORIES:9` kolon haritası), ticket (`TicketCategory/Log/SupportRoleSelect:230-258, TicketSetupView:271`), voice (`VoiceHub/CategorySelect:356,370, VoiceSetupView:384`), level (`LevelNotification/IgnoreSelect:443,457, LevelRewardModal:473, RewardRoleSelect/View:501,511, LevelMultiplierModal:521, MultiplierRoleSelect/View:549,559, XPManageModal:569, XPUserSelect:630, LevelSetupView:642, LevelDetailedSettingsDropdown:747`), form sihirbazı (`FormWizardState:765, FormQuestionsModal:777, FormSummonView:840, FormStep3View:878, FormTypeSelectView:957, FormInitModal:982, FormSetupView:1004, FormDetailedSettingsDropdown:1049`), automod (`AutoModDetailedSettingsDropdown:1143` — `Data/automod.json` okur/yazar `:1154-1163`), forum (`ForumSetupView:1320`), giveaway (`GiveawaySetupView:1359`). Ortak desen: `save_setup/quick_setup/reset_setup` butonları DB'ye yazar; kanal seçimi f-string kolonla (`:58,60,80-82`). Risk: `timeout=None` View'lerin çoğu `setup_hook`'ta kayıtlı değil → restart sonrası ölü butonlar; `quick_setup` toplu UPDATE'ler (`:179-196`) kısmi başarısızlıkta yarı-kurulum bırakır.
- **`__init__.py`** (6 satır): paket işareti.

### 7.4 `Commands/` (üst seviye)

- **`automod.py`** (369): `AutoMod` (`:37`), veri `Data/automod.json` (`:26`, göreli). `cog_load/unload:61,64`, `cleanup_spam_history` loop 5 dk (`:68`), `on_message_edit` (`:79`), `on_message` (`:96`; antilink/antispam/antiprofanity/antizalgo → sil + timeout `:123-208`; spam geçmişi bellekte `self.spam_history`; whitelist rol kontrolü). Komutlar owner: `automod_group:227, automod_antilink:250, _antispam:265, _antiprofanity:280, _antizalgo:295, whitelist_group:310, whitelist_add:322, whitelist_remove:346` (JSON'a yazar). Risk: JSON atomik değil; restart'ta spam geçmişi sıfırlanır; CWD bağımlı.
- **`economy.py`** (1489): `Economy` (`:102`), tablolar `economy/inventory/economy_extras/eco_bans`. Yardımcılar: `_get_lock(guild, user)` (`:117`, kullanıcı başına `asyncio.Lock`), `cog_before/after_invoke:122,126`, `_ensure_economy/_ensure_extras:137,144`, `get/set/add_* :150-203`, `cog_check(ctx)` (`:204`, **istisna:** her komutta eco-ban SQL kontrolü), `on_message` listener (`:224`, 3 sa cooldown'lu övgü). Komutlar çoğunlukla public: çekirdek `balance:318, deposit:338, withdraw:363, daily:390, work:413, beg:457, fish:482, hunt:516, mine:550`; dükkan `shop:587, buy:605, sell:634, inventory:664, use:685`; kumar `slots:718, gamble:782, roulette:828, blackjack:880, highlow:998, crime:1051, scratch:1091, rob:1111`; sosyal `pay:1178, marry:1201, divorce:1249, profile:1271, leaderboard:1305, cooldowns:1328`; alt sistemler `perk_group/color/title:259-317`, `farm_group/plant/water/status/harvest:1355-1456`. Risk: bakiyeyi değiştiren her komutta lock + transaction disiplini kritik; yarış = çift harcama.
- **`forms.py`** (815): `FormsCog` (`:560`) + UI (`ReasonModal:17, FormAdminSettingsView:110, AdminReviewView(timeout=None):124, DynamicFormModal:257, DynamicFormRoleSelect:438, PublishModeView:485, DynamicFormTriggerButton:511`). `web_actions_loop` 5 sn (`:590`) web panel eylemlerini uygular. Slash: `form_olustur:657, form_sil:748, form_mesaji_gonder:766` (`@kumiho_app_check('owner')`, autocomplete `:732`). Risk: modal state `custom_id` string'inden çözülür (`_parse_state:229`) — format değişirse butonlar sessizce ölür.
- **`forums.py`** (102): `Forums` (`:9`): `forum_group:24, forum_olustur(ctx, isim):36, forum_mesaj(ctx, forum, baslik, icerik):58, forum_sil(ctx, forum):81` (owner; `forum.delete()` `:88` geri alınmaz).
- **`fun.py`** (1023): `Fun` (`:81`). `get_reaction_gif(action)` (`:111`, dış API, 5 sn timeout `:149`). Eğlence komutları public + cooldown: `8ball:169, joke:239, mock:254, love:267, howgay:432, iq:482, meme:510, cat:535, dog:559, coinflip:583, roll:597, rps:613, choose:646, fact:658, trivia:690`; tepki GIF ailesi `slap:787 ... dance:1010` (hepsi `_send_reaction:813`'e delege). **İstisnalar:** `say(ctx, target, message):182` owner-only taklit; **rage ailesinde yetki yok** — `rage_group:339` yalnızca cooldown'lu, herkes `ragepoints` tablosuna yazabilir (`:365-430`). Dış API kesintisinde komutlar degrade olur, bot çökmez.
- **`giveaways.py`** (295): `Giveaways` (`:34`), veri `Data/giveaways.json` (`:24`). `check_active_giveaways` loop 10 sn (`:52`), `_end_giveaway(gw, data)` (`:74`). Owner komutları: `giveaway_group:131, start(ctx, duration, prize):143, end(ctx, message_id):199, reroll:222`; `list:266`'nın yetki işareti doğrulanmadı. Risk: dosya kilidi yok; loop her 10 sn'de tüm kayıtları tarar.
- **`leveling.py`** (1441): `Leveling` (`:366`) + Pillow üretim fonksiyonları (senkron; `asyncio.to_thread` ile çağrılır): `_get_xp_needed(level):41, compute_xp_after:49, parse_hex_color:70, _generate_levelup_card_sync:112, _generate_leaderboard_image_sync:161, _render_rank_card_sync:265`. Cog: `_ensure_level_tables/_load_caches:415,418` (ayarlar belleğe cache'lenir — DB elle değişirse restart gerekir), `_apply_xp_delta(guild_id, user_id, delta):458`, `_create_rank_bg_token(user_id) -> str` (`:504`, 15 dk UUID, `upload_tokens`), `add_xp(member, xp_gain, is_voice, voice_minutes, fallback_channel):535`, listener'lar `on_message:636, on_voice_state_update:660`, `sync_voice_times` loop 60 dk (`:691`). Komutlar: `rank(ctx, member):713`, `rankpanel:743` public; owner grubu `level_group:765, reward_*:778-824, multiplier_*:826-870, ignore_*:872-899, channel:900-925, xp_rate:927-947`; public istisnalar `rank_bg:949` (DM'e upload linki `:956` — dış bağımlılık), `rank_color:975`; `leaderboard_xp:989, leaderboard_voice:1008`; **istisna:** `add/remove XP:1026,1037` `@has_permissions(administrator)` kullanır — panelden komut kapatma bunları baypas edebilir. Risk: çift XP kaynağı (mesaj + ses oturumları + 60 dk sync) çift sayım denetimi gerektirir.
- **`nsfw.py`** (84): `Nsfw` (`:28`): `nsfw_group:50`, alt komutlar `bdsm:58, hentai:66, feet:72, rule34:78` — içerik yok, `HORNY_DONKEY_QUOTES:13` troll yanıtları. **İstisna:** `@kumiho_check` yok, yalnız cooldown; panelden kapatma bu cog'u etkilemez.
- **`owner.py`** (219): `Owner` (`:26`), **istisna:** kendi `cog_check(ctx)`'i (`:45`) — `EXTRA_ADMIN_IDS` (`:22`) ∪ `OWNER_ID` ∪ `bot.is_owner`; reddederse `NotOwner`. `_resolve_user(ctx, target) -> (id|None, display)` (`:63`). Komutlar: `givemoney:84, takemoney:110, ecoban:133, ecounban:149, botban:163, botunban:179` (`bot_bans` — `main.py:776` okur), `sync(ctx):195` (slash tree sync — global senkron rate-limit riski).
- **`private_voice.py`** (773): `PrivateVoice` (`:334`) + UI: `AdminActionView(timeout=None):15`, `AdminVoicePanelView(timeout=None):30`, `PrivateVoiceView(timeout=None):211` (kilit/gizle/yeniden adlandır/limit/bitrate/kick/transfer `:225-332`). Cog: `cleanup_empty_rooms` loop 5 dk (`:397`), `oda_kurulum(ctx):450` owner, `on_voice_state_update(member, before, after):532`. **Doğrulanan risk:** `AdminActionView.force_delete` (`:21-25`) içinde yetki kontrolü **yoktur** (yalnız `defer` + `channel.delete`) — butonun görüldüğü bağlam yetkiyi varsayar sayılır; bu kod yolu yetki denetimi yapmaz.
- **`role_sync.py`** (70): `RoleSync` (`:9`): tek komut `sync_roles(ctx):22` owner — tüm üyelerin rollerini cache tablolarına tam senkronlar. Risk: tam yeniden yazım yarıda kesilirse rol cache'i boşalır (§9).
- **`suggestions.py`** (210): `Suggestions` (`:20`): `suggest(ctx, text)` grup+komut (`:35`, public cooldown'lu), `suggest_channel(ctx, channel):104` owner, `_update_status(ctx, suggestion_id, status, color, status_text, reason):117`, `suggest_approve:169, suggest_deny:181, suggest_consider:193` owner.
- **`tickets.py`** (682): `generate_html_transcript(channel, bot) -> str` (`:21`, son 1000 mesaj, görseller base64 gömülür). UI: `TicketReasonModal:83, TicketCloseView(timeout=None):183, TicketConfirmCloseView:299, TicketOpenView:406`. `Tickets` cog (`:481`): `cleanup_task` loop 30 dk (`:501`), owner komutları `ticket_group:550, ticket_setup:562, ticket_add/remove:580,632`. Kalıcı View'ler `setup_hook`'a kayıtlıdır. **Doğrulanan risk:** transcript XSS — `channel.name`, `m.author.display_name`, mesaj içeriği `html.escape` olmadan HTML'e gömülür (`:27,61,72` çevresi; satırlar gözle doğrulandı).
- **`utils.py`** (319): `Utils` (`:25`): `ping:41, owners:55, banner:69, avatar:90, about:113, userinfo:228` — hepsi `@cooldown(1,5,user)`, `@kumiho_check` **yok** (herkese açık; `owners` sahip listesini ifşa eder `:55-65`, `about` psutil sistem bilgisini verir `:113`, `banner` `fetch_user` `:72` rate-limit maliyeti).

### 7.5 `Events/` (hepsi listener cog)

Ortak desen: `get_log_channel(guild) -> TextChannel|None` — DB'den kanal ID okur, `fetch_channel` fallback yapar; şalterler `log_settings` / `db_log_settings` tablolarından okunur.

| Dosya | Sınıf / ana listener'lar | Not |
|---|---|---|
| `applications.py` (90) | `ApplicationEvents:8`; `on_thread_update(before, after)` `:23` | Her thread update'de audit/DB — rate-limit gürültüsü |
| `invites.py` (121) | `InviteEvents:8`; `on_ready:31, on_guild_join:36, on_invite_create:40, on_invite_delete:47, on_member_join:54` | Davet cache'i bellekte (`:13`) — restart'ta boş, ilk katılımlarda yanlış atıf |
| `members.py` (298) | `Members:17`; `on_member_remove:45, on_member_join:103` (saved_roles geri yükleme), `on_member_update(before, after):148`, `on_member_ban:261, on_member_unban:279` | Join'de rol geri yükleme yetki yükseltme vektörüdür |
| `messages.py` (189) | `Messages:8`; `on_message_delete:31, on_message_edit:115, on_bulk_message_delete:166` | Audit cache'i (`_audit_cache:13`) temizlenmiyor; bulk delete flood riski |
| `moderation_events.py` (92) | `ModerationEvents:8`; `on_audit_log_entry_create(entry):26` | Elle yapılan işlemleri yakalar; bot komutlarıyla çift loglama ihtimali |
| `offline_forms.py` (102) | `OfflineForms:10`; `random_publish_loop` 30 sn (`:19`), `on_presence_update:38`, `_publish_form(row):55` | Loop + presence çift yayın yarışı |
| `server.py` (252) | `ServerEvents:8`; `on_guild_channel_create:51, _delete:75, _update:104, on_guild_role_create:147, _delete:165, on_guild_update:182, on_guild_emojis_update:211`, `_get_audit_user:39`, `_send_log:245` | `main.py:638-666` kanal cache olaylarıyla çift işleme (idempotent olduğu notu `main.py:650-651`) |
| `voice.py` (198) | `VoiceEvents:9`; `on_ready:17` (guard'lı oturum geri yükleme), `on_voice_state_update(member, before, after):69` | Oturum süreleri bellekte (`sessions:14`) — restart'ta kayıp; intent kapalıysa sessizce olay gelmez |

---

## 8. Dosya dosya açıklama: Web API

### 8.1 `web/api/main.py` (2245 satır)

Uygulama: `FastAPI(title="Kumiho Log Dashboard API", lifespan=lifespan)` (`:75`); açılışta `shared_db.init()` + `channel_cache.deleted_at` ALTER denemesi, kapanışta havuz kapatma (`:42-72`). Başlangıç: `uvicorn.run("main:app", host="0.0.0.0", port=3001)` (`:2243-2245`).

Temel yardımcılar/sınıflar: `parse_cors_origins` (`:91`), rate-limit yardımcıları (`:146-193`), Discord token kasası (`:243-285`), `AsyncOracleCursor` (`:395`), `AsyncOracleConnection` (`:466`), `get_db_connection` (`:543`), `fetch_kumiho_db_data` (`:640`), `resolve_allowed_guilds` (`:666`).

**Auth zinciri:** `HTTPBearer` (`:288`) → `verify_token` (`:290`; `type != "access"` ise 401 `:296-298`) → `verify_guild_access` (`:300`; yetki yoksa 403; owner → `owner`, değilse `panel_access_controls`'ta user→role sırasıyla `write > read`, hata/varsayılan `read` `:313-349`) → `verify_write_access` (`:353`) / `verify_owner_access` (`:358`).

- **JWT:** HS256; access token 15 dk (`:806,855`), payload `type,user_id,username,allowed_guilds,owned_guilds,guilds_data,exp`. Refresh 7 gün (`:231`), payload `type=refresh,user_id,sid,exp` — Discord tokenı payload'a **yazılmaz** (`:266-272`); `sid` ile sunucu belleğindeki `_discord_token_store`'da tutulur (`:240`) → **restart'ta oturumlar kaybolur**, tek-process varsayımı vardır.
- **OAuth:** callback kod→token değişimi (`:739-762`), PKCE `code_verifier` opsiyonel (`:747-748`); `resolve_allowed_guilds` (`:666`) botun ekli olduğu guild'lere filtreler; yetki yolları: bot sahibi / guild owner / `MANAGE_GUILD` (0x20) / `ADMINISTRATOR` (0x8) / mod rolü (`:706-719`).
- **CORS:** `CORSMiddleware` (`:117-123`), `allow_credentials=True`, methods/headers `*`; origin'ler `CORS_ORIGINS`'ten (§3.1). Boş/set'sizse varsayılan liste kopyası (`parse_cors_origins:91-107`).
- **Rate-limit:** 10 istek / 2 sn, IP başına (`:127-128`), middleware (`:196-213`) → 429. Muaf: OPTIONS + `/`, `/health`, `/docs`, `/redoc`, `/openapi.json`, `/api/global_stats` (`:134-141,170-173`). `X-Forwarded-For` varsayılan olarak **yok sayılır** (spoof koruması, `:146-167`); proxy arkasında doğru sayaç için `TRUST_PROXY_HEADERS=1` gerekir.
- **Banner upload:** JWT değil, tek kullanımlık form `token` (`upload_tokens`); atomik silme (`:2170-2174`), 5 MB sınırı (`:2178`), magic-byte PNG/JPEG/WEBP/GIF (`:2182-2193`), 10 MP / 4000 px sınırı (`:2197-2201`).

### 8.2 Endpoint envanteri (42 adet, hepsi `/api/*`)

| Grup | Endpoint'ler (@satır) | Yetki |
|---|---|---|
| Auth | `POST /api/auth/discord/callback` @729, `POST /api/auth/refresh` @816 | public |
| Genel | `GET /api/global_stats` @871 | public |
| Guild/liste | `GET /api/guilds` @896 | token |
| İstatistik/log | `GET /api/stats/{guild_id}` @901, `GET /api/users/{guild_id}/{user_id}/roles` @1013, `GET /api/logs/{guild_id}` @1026 | guild (read+) |
| Kanallar | `GET /api/channels/{guild_id}` @1182, `GET /api/discord-channels/{guild_id}` @1213 | guild |
| Özel ses | `GET /api/voice_rooms/{channel_id}` @1242, `DELETE ...` @1341, `POST .../kick/{user_id}` @1387 | token + gövdede oda sahibi kontrolü |
| Ses ayarları | `GET/PATCH /api/voice_settings/{user_id}` @1260/@1287 | token + kendi user_id |
| Oda kurulum | `POST/DELETE /api/settings/oda-kurulum/{guild_id}` @555/@602, `POST .../manual/...` @1443 | write |
| Ayarlar | `GET/POST /api/settings/{guild_id}` @1479/@1626, `POST /api/settings/tickets/{guild_id}` @1546, `POST /api/channel-setting/{guild_id}` @1663 | GET guild; POST'lar write |
| Discord listeleri | `GET /api/discord-roles/{guild_id}` @1589, `GET /api/discord-members/{guild_id}` @1604, `GET /api/roles/{guild_id}` @1916 | guild |
| Notlar | `GET /api/notes/{guild_id}/{user_id}` @1701; `POST /api/notes/{guild_id}` @1712, `DELETE /api/notes/{guild_id}/{note_id}` @1726 | GET guild; POST/DELETE write (+silmede ekleyen/owner) |
| Komutlar | `GET/POST /api/commands/{guild_id}` @1755/@1783, `POST .../category/...` @1974, `POST .../roles` @1993, `POST .../roles/remove` @2023 | GET guild; POST write |
| Formlar | `GET/POST /api/forms/{guild_id}` @1819/@1838, `PUT/DELETE /api/forms/{guild_id}/{form_id}` @1863/@1891, `POST .../summon` @1901 | GET guild; diğerleri write |
| Aksiyon/RBAC | `POST /api/actions/{guild_id}` @2060 (write); `GET/POST/DELETE /api/panel_auth/...` @2079/@2089/@2108 (owner) | write / owner |
| Banner | `POST /api/upload-banner` @2118 | tek kullanımlık token |

---

## 9. Veri katmanı (Oracle)

### 9.1 `core/database.py` (646 satır)

Amaç: Oracle thin-mode async havuzun üstünde SQLite-dialect SQL kabul eden ince sarmalayıcı. Tüm cog'lar ve API `bot.db` / `shared_db` üzerinden konuşur.

| Öğe | Açıklama |
|---|---|
| `DBRow(cols, vals)` `:7` | Case-insensitive dict + indeks erişimi (`__getitem__/get/__contains__` `:13-36`); `fetchone/fetchall` rowfactory'si |
| `_split_sql_segments` `:76`, `_apply_outside_literals` `:124`, `_code_only` `:132`, `_split_top_level_commas` `:139` | Literal/yorum içini çeviriden koruyan yardımcılar |
| `TABLE_PRIMARY_KEYS` `:52-74` | 22 tablo için PK haritası (MERGE üretiminde); **yeni tablo eklenince burası güncellenmeli** |
| `Database.init(ensure_schema=True)` `:181` | Pool min 2 / max 20 / inc 2, wallet `KUMIHO_WALLET_DIR` (`:50`) |
| `_translate_query(query) -> str` `:259` | `?` → `:1,:2`; `LIMIT n` → `FETCH FIRST`; `INSERT OR REPLACE/IGNORE` ve `ON CONFLICT` → MERGE; `level` → `"LEVEL"` (`:275-354`) |
| `execute/fetchone/fetchall/executemany` `:357-390` | Çekirdek API; `execute` commit'lidir |
| `log_admin_event` `:402`, `log_db_event` `:423`, `log_db_events_bulk` `:474` | Log yazımları; `log_db_event` `db_log_settings` şalterine + kanal adı snapshot'ına bakar (`:450-456`) |
| `update_user_cache` `:508`, `update_channel_cache` `:526`, `bulk_sync_channel_cache` `:544`, `mark_channel_deleted` `:565` | Cache senkronu; silme **soft-delete** (`deleted_at`) |
| `update_role_cache` `:574`, `sync_user_roles_bulk` `:583`, `add_user_role/remove_user_role/clear_user_roles` `:597-622` | `user_current_roles` senkronu |
| `fetch_admin_events` `:624` | Limit f-string ile gömülür (`:633,642`) — çağıran değeri asla kullanıcı girdisinden almamalı |

**Bilinen tuzaklar:**
- Regex çevirici kırılgandır: q-escape desteklenmez (`:85`); literal içindeki `LIMIT`/`level`/`?` desenleri korunur ama çeviri dışı ham Oracle SQL'i (MERGE/SYSTIMESTAMP) kullanan çağıranlar varsayımı bozar.
- PK haritasında olmayan tabloda MERGE fallback'i ilk kolonu kullanır (`:294`).
- `sync_user_roles_bulk` DELETE+INSERT atomiktir değildir (`:589-593`) — yarıda kesilirse rol cache'i boş kalır.
- `close()` havuzu `None`'a çeker (DPY-1002 koruması, `:242`); `init()` idempotent'tir, `is_pool_open()` `:226`.

### 9.2 Kanal adı kaybı dersi (geçmiş hata, kodda korunur)

Log satırları `channel_cache` JOIN'iyle çözülür; bu yüzden kanal satırları hard-delete **edilmez** (`deleted_at` soft-delete; kolon bot/API açılışında idempotent eklenir) ve log insert'inde kanal adı `details`'e snapshot olarak gömülür (`core/database.py:450-456`). Tarihsel isim kaybı bulk-sync DELETE'inden kaynaklanmıştır — yeni kod yazarken bu deseni bozmayın.

---

## 10. Dosya dosya açıklama: Frontend'ler

### 10.1 Dashboard — `web/dashboard/`

- **Giriş:** `index.html:27` → `/src/main.jsx`; başlık "Kumiho Panel" (`index.html:11`). `main.jsx:8-12`: `StrictMode > BrowserRouter > App`.
- **Routing (`src/App.jsx:22-50`):** `localStorage.kumiho_token` yoksa kimliksiz ağaç: `/upload/:token` → BannerUpload, `/auth/callback` → CallbackPage, `*` → LoginPage (`:27-29`). Varsa `GuildProvider` (`GuildContext.jsx:6,8`) altında ana ağaç: `/` MainLayout (index=Overview, `commands`, `forms`, `auth` `:39-44`); `/logs/*` → LogSystemLayout (`:47`); fallback `/` (`:50`). Log alt-route'ları (`layouts/LogSystemLayout.jsx:186-198`): varsayılan `ses`, ayrıca `mesaj, mod, sunucu, uyari, ticket, basvuru, davet, rol, oda, settings`.
- **Sayfalar (`src/pages/`, 18 JSX):** ana: `OverviewPage`, `CommandManagementPage`, `FormManagementPage`, `PanelAuthPage`, `SettingsPage`; auth/diğer: `LoginPage`, `CallbackPage`, `BannerUpload`; log (10): `Voice/Message/Mod/Server/Warn/Ticket/App/Invite/Role/OdaLogPage`.
- **Bileşenler (`src/components/*.jsx`, first-party 17):** `MainSidebar`, `LogSidebar`; log görselleştirme: `LogGanttChart` (kendi uygulaması; Bklit görsel dilini millisecond domain'de yeniden uygular `LogGanttChart.jsx:83-84`), `TimelineMinimap`, `TimelineZoomArea`, `LogPageLayout`, `TailMark`, `UserLookPanel`; genel: `DiscordMention`, `UserAvatar`, `DitherFox`, `EventCheckboxFilter`, `GlobalTagSelector`, `GlobalTimePicker`, `RoomAdminPanel`, `RoomSettingsModal`, `SettingsModal`.
- **Hook/context/utils:** `hooks/useLogFilter.js:4` (tek hook), `lib/utils.ts:4` `cn()`, `utils/time.js:1,13,21` (`parseTimestamp`, `formatTime`, `getPercent`), `utils/discord.js:11` `getDefaultDiscordAvatar`, `utils/channelLabel.js:4,7,19` + testi `channelLabel.test.mjs`.
- **API istemcisi (`src/config.js`):** `API_BASE_URL` (`:19-22`, §3.2); axios timeout 10 sn (`:14`); `Authorization: Bearer` interceptor'ı (`:25-34`); 401'de `/auth/refresh` ile tek seferlik retry, başarısız/403'te token temizle + `/`'e yönlendir (`:37-79`).
- **Vendored charts (`src/components/charts/`, ~75 dosya):** `@bklit` kaynaklarının gömülü kopyası (`src/bklit.css:1-6`, Tailwind v4 utilities-only + `@source "./components/charts"`). Entry point'ler: `gantt/index.ts:16` `GanttChart`, `tooltip/index.ts:1`, `patterns/index.ts:1-4` (@visx/pattern 4.0.0 portu, MIT; `LICENSE-visx-pattern` mevcut). First-party temas dar: log sayfaları yalnızca `charts/tooltip/tooltip-content`'ten `TooltipHeader` import eder (örn. `pages/MessageLogPage.jsx:5`); kütüphanenin geri kalanı doğrudan çağrılmaz — **bu dizini "düzeltme" amaçlı tek tek düzenlemek yerine olduğu gibi bırakın**.
- **Build:** `vite.config.js:11-16` `react() + tailwindcss()`, alias `@ → ./src`, `server.allowedHosts: true` (`:17-19`). Deps `package.json:12-41` (React 19, react-router-dom 7, axios, framer-motion, lucide-react, d3-*; dev: vite 5.4, tailwindcss 4, eslint 10).

### 10.2 Landing — `web/landing/`

Router yok. `index.html:34` → `src/main.jsx:6-9` → `App.jsx:34-55` tek sayfa akışı: Navbar → Hero → CommandTicker → Features → CommandsPreview → FAQ → Footer; aktif bölüm `IntersectionObserver` (`App.jsx:15-31`). 9 bileşen: `Navbar, Hero, Features, CommandsPreview, CommandTicker, TypedCommand, FAQ, Footer, ScrollProgress` — not: `TypedCommand` dizinde var ama `App.jsx:2-9` import listesinde **yoktur** (bileşen ağaçta kullanılmıyor). Build: yalnızca `react()` plugin (`vite.config.js:5-7`); lint **oxlint** (`package.json:6-11`), router/axios/tailwind yok.

### 10.3 Docs sitesi — `web/docs/`

Docusaurus 3.10.2 (`package.json:16-25`, Node ≥20 `:42-44`). Config: `docusaurus.config.js:6-22` title "Kumiho Bot", url `https://docs-foxy.duckdns.org`, tek locale `tr`; preset-classic, docs kökte (`routeBasePath: '/'` `:24-39`), blog kapalı; navbar panel + GitHub linkleri (`:63,68,86`). Sidebar autogenerated (`sidebars.js:19`, `dirName: '.'`) — **dizin yapısı sidebar'dır**, yeni sayfa = doğru klasöre `.mdx` dosyası. İçerik `docs/` altında 30 `.md/.mdx` + `intro.md`, 8 kategori (`1-baslangic` 3, `2-yonetim` 7, `3-ekonomi` 4, `4-seviye` 2, `5-ozel-sistemler` 5, `6-eglence` 2, `7-nsfw` 1, `8-web-dashboard` 5), her birinde `_category_.json`. `src/`: `pages/index.js:31` Home, `components/{BotSimulator, DiscordEmbed, HomepageFeatures}`, `css/custom.css`; `blog/{authors,tags}.yml` mevcut ama blog kapalı.

---

## 11. Testler

`tests/` altında 20 test dosyası + `conftest.py`/`dbtools.py` (~133 test metodu). Ortak kurulum: sahte test `JWT_SECRET` (`tests/conftest.py:18-20`, `tests/dbtools.py:22-23`); Oracle testleri `ensure_schema=False` ile canlıya salt-okunur (`tests/dbtools.py:28-52`).

| Grup | Dosyalar (sınıf @satır) |
|---|---|
| API + DB wrapper | `test_api_endpoints.py:17` (4), `test_api_db_wrapper.py:74` (5) |
| Oracle/SQLite çevirisi + DBRow | `test_backend_oracle.py:18` (7) + `TestTranslateQueryLiteralProtection:180` (10) |
| CORS / JWT / refresh / token tipi / rate-limit / hata sızıntısı | `test_cors_origins.py:52` (10), `test_jwt_exp_timezone.py:22` (3), `test_refresh_token_store.py:32` (6), `test_verify_token_type.py:37` (5), `test_rate_limit.py:20` (7), `test_webapi_error_leak.py:80` (7) |
| Kanal soft-delete / silinmiş kanal adı | `test_channel_soft_delete.py:33` (5), `test_deleted_channel_name.py:17` (6) |
| Fail-closed kontroller | `test_checks_fail_closed.py:33` (13), `test_voice_owner_fail_closed.py:40` (2) |
| Bot UX / panel / moderasyon | `test_discord_ux.py:37` (6), `test_modpanel_ux.py:71,146,218` (13), `test_moderation_defer_order.py:47` (1), `test_on_ready_guard.py:54` (1), `test_load_cogs_cwd.py:50` (2) |
| Rank panel / XP | `test_rank_panel.py:48` (17) |
| Komut docstring'leri | `test_command_docstrings.py:34,76,93` (3) |

Bağımlılıklar: `requirements.txt:1-27` (discord.py, python-dotenv, oracledb, aiohttp, Pillow, psutil, PyJWT, fastapi, uvicorn, requests, pydantic); dev: `requirements-dev.txt:1-4` (pytest, httpx).

---

## 12. Sık yapılan değişiklikler için adım adım rehber

### 12.1 Yeni bot komutu ekleme

1. Komutun cog'unu açın; imza deseni `(self, ctx, ...) -> None` ve modül sonunda `setup()` olduğunu doğrulayın.
2. Komutu `@commands.command(...)` + **bilinçli bir** `@kumiho_check('public'|'owner')` ile işaretleyin. Yeni komutu yetki işaretisiz bırakmayın (§7.4'teki `nsfw`/`utils` istisnaları desen değildir).
3. Yanıtı `core/embed.py:25` `EmbedBuilder` ile kurun; etkileşimli akışlarda önce `defer` kuralını izleyin (`.agents/AGENTS.md:21` — 3 saniye kuralı).
4. DB erişimi gerekiyorsa SQLite-dialect SQL yazın (`?` placeholder, `LIMIT`); çevirici §9'daki tuzaklara dikkat edin. Yeni tablo ekliyorsanız `TABLE_PRIMARY_KEYS`'e (`core/database.py:52`) satır ekleyin.
5. Docstring yazın — `tests/test_command_docstrings.py` gerçek imzayla uyumu denetler.
6. `load_cogs` otomatik yükler; ancak dosya adı `_` ile başlıyorsa atlanır.

### 12.2 Yeni API endpoint'i ekleme

1. `web/api/main.py`'de mevcut benzer handler'ı kopyalayın; yetki seviyesini seçin: public / token / guild-read / write / owner (§8.1 zinciri).
2. Hata yanıtlarında ham `str(e)` **döndürmeyin** (sistemik kural: jenerik mesaj; bkz. `test_webapi_error_leak.py`).
3. Dashboard'dan çağrılacaksa `web/dashboard/src/config.js` axios örneğini kullanın (§10.1); yeni sayfa gerekiyorsa routing §10.1'deki desene ekleniyor.

### 12.3 Yeni tablo / kolon ekleme

1. `core/database.py:52` `TABLE_PRIMARY_KEYS`'e tabloyu ekleyin (MERGE üretimi buna bağlı).
2. İdempotent kolon ekleme desenini izleyin (`_ensure_channel_cache_columns:230` örneği: açılışta var mı kontrolü + ALTER denemesi).
3. İndekslenebilir guild kanallarını ve soft-delete (`deleted_at`) desenini koruyun (§9.2).

### 12.4 Log kanalı davranışı değiştirme

1. Discord tarafı şalterler: `Commands/administration/settings.py` (`log_settings`) — **yetki boşluğu uyarısı §14 Risk 1**.
2. Panel DB log şalterleri: `Commands/administration/db_settings.py` (`db_log_settings`) — aynı uyarı.
3. Listener tarafı: ilgili `Events/*.py` dosyasındaki `get_log_channel`/`get_log_settings`.

### 12.5 Yeni `.env` anahtarı ekleme

1. `os.getenv` okumasını kodda yapın; §3.1'deki tabloya ekleyin (varsa).
2. `.example-env` ve `web/dashboard/.env.example`'i güncelleyin — ikisi de zaten eksik (§3.3); yeni anahtar eklerken örnek dosyaları da tamamlayın.
3. Zorunlu anahtar ise hard-fail (`RuntimeError`) desenini izleyin (`JWT_SECRET` örneği `web/api/main.py:226-229`); değilse güvenli varsayılan verin.

### 12.6 Deploy sonrası doğrulama

1. İlgili workflow'un Actions koşusu yeşil mi? Tetik dalı/path eşleşmesi §5.4.
2. Sunucu tarafında süreç durumu PM2 ile (§4) — SSH izni kullanıcı kuralına tabidir (`.agents/AGENTS.md:4`); izin yoksa doğrulama kullanıcıdan istenir.
3. Dashboard değiştiyse panelde giriş + ilgili sayfa smoke testi.

---

## 13. Sorun giderme

| Belirti | Olası kök neden (kod referansı) | İlk aksiyon |
|---|---|---|
| `DPY-1002: connection pool is not open` | Havuz kapatılmış ama `pool` temizlenmemiş (`STATE.md:19-31`) | `close()`'da `pool=None` ve idempotent `init()` desenini koruyun; `is_pool_open()` (`core/database.py:226`) ile kontrol edin |
| Test toplarken `RuntimeError: JWT_SECRET is not set` | `.env` yok; ortam eksikliği kod hatası değildir (`STATE.md:33-37`) | Fixture sahte varsayılanı (`tests/conftest.py:18-20`) zaten var; gerçek çalıştırmada §3.1 tablosuna göre `.env` kurun |
| Oracle testleri skip, API testleri geçiyor | DB kapalı ama API `global_stats` yine 200 döner (`STATE.md:13,41-45`) | Wallet/DSN kontrolü (§2.1); DB yokken beklenen davranıştır |
| `test_06` süre eşiği flaky | TLS/ağ el sıkışması ölçülüyor (`STATE.md:47-49`) | Isınma sorgusu + 2.0 sn eşiği desenini izleyin; eşik hatası kod hatası saymayın |
| Panelde 403 | Guild access reddi (`web/api/main.py:300`) veya CORS_ORIGINS uyumsuzluğu (`:91-107`) | Token payload'ındaki `allowed_guilds` + `CORS_ORIGINS` env'ini kontrol edin |
| Panelde 401 döngüsü | Refresh başarısız (`config.js:37-79`) veya `type != access` token (`:296-298`) | Refresh token süresi (7 gün) ve token kasası restart kaybını (§8.1) kontrol edin; kullanıcı yeniden giriş yapmalı |
| 429 hataları | 10 istek/2 sn IP limiti (`:127-128`); proxy arkasında sayaç IP'de takılır | `TRUST_PROXY_HEADERS=1` gerekip gerekmediğini kontrol edin (`:146-167`) |
| Bot sessizce çalışmıyor | `TOKEN`/`DISCORD_TOKEN` yok veya CWD yanlış (`Data/*.json` göreli yollar) | Repo kökünden çalıştırın; log yolu `Data/discord.log` (`core/logger.py:20`) |
| Restart sonrası eski butonlar ölü | View `setup_hook`'ta kayıtlı değil (§1.3, §7.3 setup.py) | Bilinen davranış; kalıcı mesajı yeniden gönderin ya da kayıt listesine ekleme görevi açın |
| Silinmiş kanal logda isimsiz | Soft-delete deseninin bozulması (§9.2) | `deleted_at` + `details` snapshot desenini koruyun; hard DELETE yapmayın |
| Sunucuda `EACCES` / `dist` çökmesi | Sunucuda manuel build (`.agents/AGENTS.md:5`) | Build'i sunucuda çalıştırmayın; yalnızca CI build + SCP (§5.2) |
| PM2 bot/API aynı anda başlayamıyor | `BOT_PYTHON` yanlış veya cwd farklı (`ecosystem.config.js:1,5-24`) | Venv yolunu ve `cwd` değerlerini §4 tablosuyla karşılaştırın |

---

## 14. Bilinen riskler

Öncelik sırasıyla; her madde bu checkout'ta kod okunarak doğrulanmıştır.

1. **Kritik — Yetki boşlukları (log ayarları):** `Commands/administration/settings.py` ve `db_settings.py`'da hiç `@kumiho_check`/`cog_check` yoktur (grep ile doğrulandı) → herhangi bir üye `f.log set/toggle` ile log kanalını değiştirebilir, logları kapatabilir ve `dblog` ile log geçmişini okuyabilir. Aynı sınıf: `Commands/fun.py` rage yazımı (`:339-430`, yalnız cooldown), `Commands/utils.py` ve `Commands/nsfw.py`'de panel kapatma bu cog'ları etkilemez. Düzeltme yönü: owner kontrolü eklemek (ayrı görev; bu belge kod değiştirmez).
2. **Yüksek — Transcript XSS:** `Commands/tickets.py:21-82` `generate_html_transcript`, kullanıcı adı/kanal adı/mesaj içeriğini `html.escape` olmadan HTML'e gömer. Transcript'i açan tarayıcıda script çalışabilir. Ayrıca `Commands/private_voice.py:21-25` `force_delete` hiçbir yetki kontrolü yapmaz.
3. **Yüksek — Yanlış dekoratör şüphesi:** `Commands/administration/permissions.py` slash komutlarında prefix `kumiho_check` kullanılmış (`:26` vb.); app tarafında çalışması ayrıca doğrulanmalıdır.
4. **Orta — Fail-open / fail-closed tutarsızlığı:** `main.py:782-783` bot-ban kontrolü DB hatasında içeri alır (fail-open); `core/checks.py:80-84` DB hatasında komutu reddeder (fail-closed). İkisi de bilinçliyse dokümante edilmelidir; şu an çelişki gibi görünür.
5. **Orta — Veri dayanıklılığı:** `Data/*.json` (automod, giveaway, fun) atomik değildir ve göreli yoldan yazılır → eşzamanlı yazma yarışı + CWD bağımlılığı. Oracle havuzu max 20 (`core/database.py:210`) çok sunuculu yükte darboğaz olabilir.
6. **Orta — Restart sonrası ölü butonlar:** `setup.py` View'lerinin çoğu `main.py:446` `setup_hook`'ta kayıtlı değildir; yalnızca ticket/private-voice/forms kayıtlıdır (§1.3). Eski setup/panel mesajları restart sonrası çalışmayabilir.
7. **Orta — DB çevirici kırılganlığı:** `core/database.py:259-355` regex çevirici; q-escape desteklenmez, PK haritası dışı tabloda fallback ilk kolondur (`:294`), `fetch_admin_events` limiti f-string'dir (`:633,642`). Yeni SQL yazarken §12.1 ve §12.3 adımlarını izleyin.
8. **Düşük-Orta — Yavaş açılış:** `main.py:552` `bg_sync_cache` üye başına sıralı await + `on_ready:611-619` registry DELETE/INSERT — büyük guild'de ilk READY uzun sürer; loglardan izlenmeli.
9. **Düşük — Dış bağımlılıklar:** fun API'leri (`fun.py:149-706`), rank_bg upload hostu (`leveling.py:956`), Twitch placeholder presence (`main.py:575`) — kesintide komutlar degrade olur, bot çökmez.
10. **Düşük — Log gizliliği:** mesaj içeriği ve rol değişimlerinin loglanması (`Events/messages.py`, `Events/members.py`, owner DM `main.py:582`) — log kanallarının yetki kapsamı operasyon kontrol listesine girmelidir.
11. **Orta — Testlerin canlı DB'ye bağlanması:** Oracle testleri prod DB'ye salt-okunur bağlanır (`tests/dbtools.py:28-52`); DB kapalıyken her istek reconnect dener (timeout maliyeti) ve deprecated `@app.on_event` deseni not edilmiştir (`STATE.md:59-63`).

---

## Ek A — Tüm dosya kapsama envanteri

Bu belgenin "tüm dosyalar kapsanmış" kabulü için repo envanteri gruplar halinde listelenir (satır satır değil; aynı desen paylaşan dosyalar tek satırda).

| Grup | Dosyalar | Bu belgede nerede |
|---|---|---|
| Kök giriş + config | `main.py`, `requirements.txt`, `requirements-dev.txt`, `ecosystem.config.js`, `.example-env`, `.gitignore`, `README.md`, `STATE.md`, `.agents/AGENTS.md`, `.openclaude/settings.local.json` | §2, §3, §4, §7.1 |
| Bot çekirdek | `core/{__init__,checks,database,embed,logger,utils}.py` | §7.2, §9 |
| Bot komutları | `Commands/*.py` (automod, economy, forms, forums, fun, giveaways, leveling, nsfw, owner, private_voice, role_sync, suggestions, tickets, utils) + `Commands/administration/{__init__,db_settings,moderation,permissions,settings,setup}.py` | §7.3-7.4 |
| Bot olayları | `Events/{applications,invites,members,messages,moderation_events,offline_forms,server,voice}.py` | §7.5 |
| Web API | `web/api/main.py`, `web/api/commands_list.json` | §8 |
| Dashboard | `web/dashboard/{package.json,vite.config.js,eslint.config.js,index.html,DESIGN.md,README.md,.env.example,.gitignore,skills-lock.json}`, `src/{main.jsx,App.jsx,config.js,GuildContext.jsx,index.css,bklit.css}`, `public/*`, `src/assets/*`, `src/pages/*` (18), `src/components/*` (17 first-party), `src/hooks/*`, `src/layouts/*`, `src/lib/utils.ts`, `src/utils/*` (+test), `src/components/charts/**` (vendored, ~75 dosya) | §10.1 |
| Landing | `web/landing/{package.json,vite.config.js,index.html,DESIGN.md,README.md,.oxlintrc.json}`, `src/{main.jsx,App.jsx,index.css,App.css}`, `src/components/*` (9), `src/assets/*`, `public/*` | §10.2 |
| Docs sitesi | `web/docs/{package.json,docusaurus.config.js,sidebars.js,README.md,VISION.md}`, `docs/**/*.mdx` (30 + intro, 8 kategori), `src/{pages,components,css}`, `blog/*.yml`, `static/*` | §10.3 |
| Deploy | `.github/workflows/{deploy-dashboard,deploy-docs,deploy-landing}.yml` | §5 |
| Testler | `tests/{conftest,dbtools}.py` + 20 `test_*.py` | §11 |
| Veri/varlıklar | `Data/fonts/*.ttf` (binary), `Data/transcripts/*.txt` (örnek çıktı), `Data/*.json` çalışma anında üretilir (repo'da yok) | §2.1, §7.4 |
| Tarihsel raporlar | `docs/*_report.md`, `docs/DEVELOPER_GUIDE.md`, `docs/Project_Report.md`, `docs/Setup_Optimization_Report.md`, `docs/night-shift/**` (raporlar + PDF) | Referans niteliğinde; bu belge onlardan bağımsız, koddur esas |

`package-lock.json` dosyaları (dashboard/landing/docs) üretilmiş kilit dosyalarıdır; içerik iddiası taşımazlar.

---

*Son doğrulama: 2026-12-11 12:10 — bu belge yazılırken kod değiştirilmedi, push/deploy/SSH yapılmadı.*
