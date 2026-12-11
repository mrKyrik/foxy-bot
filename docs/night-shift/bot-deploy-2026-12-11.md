# BOT DEPLOY Walkthrough — 2026-12-11

Kart: `t_dc7b6d93` (BOT DEPLOY: sunucuda bot kodunu güncelle + pm2 restart + komut doğrulama)
Yerel dal/commit: `night/bot-deploy` @ `8a3d73c` (push yok) + bu belge ayrı commit.
Sunucu: `ubuntu@144.24.243.224:/home/ubuntu/prc/foxy`

## Sorun (kullanıcı canlı testi)

- `f.rankpanel` → "Komut bulunamadı"
- `f.history` → "Komut bulunamadı"

Kök neden: sunucu `HEAD=e669bc6`, `origin/main` (`29a9585`) gerisinde 169 commit.
Bot kodu GH Actions ile deploy olmuyor (sadece dashboard); manuel pull + restart gerekir.

## Etki analizi (ileriye dönük pull)

- Sunucuda tracked yerel değişiklikler: `permissions.py`, `forms.py`, `private_voice.py`,
  `core/database.py`, `update_oracle.py`, `web/api/main.py`, `package-lock.json` + log/db runtime dosyaları.
  Tümü upstream'de de değişmiş.
- Bu yüzden pull öncesi yedek alındı (aşağıda), kod dosyaları `git stash`'e alındı
  (stash mesajı: `bot-deploy-2026-12-11 prepull backup`), runtime dosyaları checkout ile temizlendi,
  canlı `kumiho.db` yedekten geri yüklendi. Eski yerel kod değişiklikleri **uygulanmadı** —
  upstream sürümler esas alındı (yerel farklar yedekte duruyor, gerekirse tek tek taşınabilir).

## Sunucu yedeği

`~/deploy-backups/bot-deploy-2026-12-11/`

- `local-code-changes.patch` (7946 satır) — pull öncesi tracked kod diff'i
- `files/<yol>` — 7 dosyanın pull öncesi kopyaları
- `kumiho.db.prepull` — canlı DB kopyası
- `git-status-prepull.txt`

## Yapılanlar

1. SSH ile sunucuda `git fetch` → HEAD `e669bc6`, origin/main `29a9585`, 169 commit geri.
2. Yedek alındı (yukarıda).
3. `pm2 stop Kumiho-Bot Kumiho-API` → runtime dosyaları temizlendi → kod stash →
   `git pull origin main` → **HEAD = origin/main = `29a95855f73e4...`** (eşit).
4. Canlı `kumiho.db` yedekten geri yüklendi.
5. Yerel kod değişiklikleri (bu kart):
   - `Commands/administration/moderation.py` — `modlogs` komutuna `modlog` alias'ı
     (`aliases=["history", "modlog"]`, docstring'e alias satırı, `f.help` aliasları otomatik listeler).
   - `f.warns` argümansızken ham "Eksik arguman" hatası yerine üye seçici panel açar
     (`MemberSelectView("warns", ...)`, kick/ban deseni; ortak `_warns_embed` yardımcısı).
   - Yeni test: `tests/test_warns_panel_modlog_alias.py` (6 test).
6. Değişen iki dosya `scp` ile sunucu çalışma ağacına uygulandı (HEAD aynı kaldı;
   working tree'de yalnızca `moderation.py` diff'i var). Push yapılmadığı için pull ile
   gelemezlerdi; canlıya alma bu yolla yapıldı.
7. `pm2 restart` (Bot + API; ecosystem restart'ı Dashboard'ı da yeniden başlattı — bkz. NOT).

## Karşılaşılan sorunlar ve düzeltmeler (canlı doğrulama sırasında)

### 1) Oracle wallet silinmişti → bot crash-loop

İlk restart'ta bot `DPY-4026: core/wallet/tnsnames.ora missing` ile ANTICRASH döngüsüne girdi.
Neden: `4d3a46e` ("removed Oracle wallet files from Git tracking") wallet dosyalarını repodan
kaldırmış; pull, tracked dosyaları çalışma ağacından sildi. Düzeltme:

```bash
git archive e669bc6 core/wallet | tar -x   # index'e dokunmadan, dosyalar geri geldi
```

`core/wallet/` artık `.gitignore`'da → sonraki pull'lar silmeyecek. **Taze clone'da wallet yok**;
yeni ortam kurulumunda wallet dosyalarının ayrıca yerleştirilmesi gerekir (bu belge kanıtı).

### 2) Dashboard vite crash-loop (`@tailwindcss/vite` yok)

Ecosystem restart'ı Dashboard'ı da restart edince yeni `vite.config.js` eski `node_modules`
ile uyuşmadı. Düzeltme: `pm2 stop Kumiho-Dashboard` → `web/dashboard` altında `npm install` →
restart. Sonuç: HTTP 200, restart sayacı sabit.

## Doğrulama (kanıt)

| Kontrol | Sonuç |
|---|---|
| Sunucu HEAD == origin/main | `29a95855f73e4d2328651bbb17cdbd78bcbbbeb5` (ikisi de) |
| Yerel testler | `tests.test_warns_panel_modlog_alias` + modpanel/defer/docstring/rank-panel subset: 40 OK; tam suite: **132 test OK (1 skipped)** |
| Sunucu testleri | `tests.test_warns_panel_modlog_alias`: 6/6 OK (venv python) |
| pm2 | Kumiho-Bot online (↺20'de sabit), Kumiho-API online, Kumiho-Dashboard online (↺66'da sabit, HTTP 200), API `/docs` 200 |
| Bot açılış logu | "Oracle Autonomous DB bağlantı havuzu başarıyla oluşturuldu!" → "Bot hazır: foxy" → "Sunucu sayısı: 2" → "Web API komut registry güncellendi." |
| Canlı registry (Oracle `bot_commands_registry`, botun `walk_commands()` çıktısı) | 236 komut; `rankpanel` ✓, `modlogs` ✓, `warns` ✓ (`history`/`modlog` alias — kanonik isimle tek kayıt; alias çözümlemesi sunucu testleriyle doğrulandı) |

Bot logunda açılışta tek ERROR: `[Commands.private_voice] Boş oda temizliği sırasında hata:
invalid literal for int(): 'channel123'` — canlı DB'deki eski satırdan kaynaklanan, bu kart
öncesi var olan bir veri sorunu; bot açılışını etkilemiyor. Kapsam dışı, not edildi.

## Kullanıcı testi (Discord'a komut yazılmadı)

Bot canlı ve hazır. Şu komutların kullanıcı tarafından test edilmesi bekleniyor:

- `f.rankpanel` — panel açılmalı
- `f.history` — mod log açılmalı (alias)
- `f.modlog` — yeni alias, açılmalı
- `f.warns` (argümansız) — üye seçici panel açılmalı; üye seçince uyarı listesi gelmeli
- `f.help modlog` — alias görünürlüğü

## Sonraki pull için uyarı

Sunucu çalışma ağacında kartın patch'i var (`M Commands/administration/moderation.py`).
Bu dal `main`'e push/merge edildikten sonra sunucuda pull öncesi:

```bash
git checkout -- Commands/administration/moderation.py   # içerik main'de zaten var
git pull origin main
```

Ayrıca `core/wallet/*` dosyaları sunucuda duruyor (gitignore'lu); silinmemeli.
