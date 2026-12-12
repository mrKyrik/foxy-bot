# Oracle Wallet Rotate + Uzak Tarih Temizliği — Çalıştırma Sırası (P0-1)

> Tarih: 2026-12-12 · Kart: t_26a9a717 (ACIL P0-1)
> **Bu doküman kullanıcı içindir. Sıra önemlidir: ÖNCE rotate, SONRA uzak tarih rewrite.**
> Push/deploy/force-push bu kart kapsamında YAPILMADI ve yapılmayacak; aşağıdaki
> remote adımları kullanıcının açık onayıyla, bu dokümandaki sırayla uygulanır.

## 0. Durum özeti — neden rotate şart

- `Wallet_kumihodb.zip` (Oracle wallet arşivi) ve `core/wallet/*` içeriği
  2026-07-22'de `4ea3147` commit'iyle git geçmişine girdi; sonradan untrack/
  silinse de **GitHub'daki geçmişte hâlâ duruyor**.
- 2026-12-12'de YEREL klondaki tüm tarih `git filter-repo` ile kalıcı temizlendi
  (186 branch, wallet log boş, fsck temiz, testler yeşil — kanıt WALKTHROUGH'da).
- **GitHub (remote) geçmişi hâlâ wallet'lı.** Rotate yapılmadan o geçmişi
  silmek tek başına yetmez: geçmişe erişmiş olabilecek herkes eski wallet
  şifresiyle DB'ye bağlanabilir. Bu yüzden eski wallet + DB şifresi
  "sızdırılmış" sayılır ve **ikisi de değiştirilmeden uzak tarih temizliği
  güvenli sayılmaz**.
- Yerel klonda remote'lar kaldırıldı (`origin`, `foxy-bot` →
  `https://github.com/mrKyrik/foxy-bot.git`). Remote yeniden eklenip
  **fetch yapılmadan** (eski tarih geri gelir) bu dokümandaki adım 5 uygulanır.

## 1. Hazırlık (kullanıcı)

1. Oracle Cloud (OCI) konsoluna DB admin hesabıyla giriş yapabildiğini doğrula.
2. Sunucudaki güncel `core/wallet/` kopyasını **sunucu dışına** güvenli yedekle
   (örn. şifreli arşiv). Bu yedek, rotate sırasında bir şey ters giderse geri
   dönüş yoludur; repo'ya asla koyma.
3. Bağlantı değişkenlerini not et (kod gerçeği): `core/database.py`
   `KUMIHO_WALLET_DIR` (yoksa `core/wallet/`), `DB_USER`, `DB_PASSWORD`,
   `DB_DSN`; `web/api/main.py` de `core/wallet/` kullanır. Yeni wallet
   indirirken `tnsnames.ora` içindeki servis adı (DSN) değişebilir — yeni
   zip'teki `tnsnames.ora` ile sunucudaki `.env` içindeki `DB_DSN`'i karşılaştır.

## 2. Wallet yenileme (kullanıcı — OCI konsolu)

1. Autonomous Database detayında **Download wallet** ile yeni wallet'ı indir
   (güçlü, benzersiz bir wallet şifresi belirle; bu şifre DB kullanıcı
   şifresinden ayrıdır).
2. Eski wallet'ı devre dışı bırakma seçeneği sunuluyorsa kullan; en azından
   eski wallet şifresi artık geçerli olmayacak şekilde yenile.
3. İndirilen zip'i aç: `cwallet.sso`, `ewallet.p12`, `keystore.jks`,
   `truststore.jks`, `tnsnames.ora`, `sqlnet.ora`, `ojdbc.properties` gelmeli.
   Zip'in kendisini repo'ya/sunucuda çalışma ağacına KOYMA; içeriğini
   `core/wallet/` altına çıkar (adım 4).

## 3. DB kullanıcı şifresi rotate (kullanıcı — OCI konsolu)

1. Uygulamanın kullandığı DB kullanıcısının şifresini değiştir
   (`DB_USER` hangisiyse; admin kullanıcısı da dahil — eskisi sızdırılmış sayılır).
2. Yeni şifreyi sunucudaki `.env`'e işle: `DB_PASSWORD`. (Bu kart `.env`'e
   dokunmadı; dokunmak da yasak kapsamında — rotate'i kullanıcı yapar.)
3. Servis adı değiştiyse `DB_DSN`'i yeni `tnsnames.ora`'daki servis adıyla güncelle.

## 4. Sunucuda wallet güncelleme + pm2 restart (kullanıcı / onaylı oturum)

Sıra aynen:

1. Sunucuda projede: eski `core/wallet/` → güvenli yedek klasörüne taşı
   (silmeden önce adım 1.2'deki yedek sunucu dışında olsun).
2. Yeni wallet içeriğini `core/wallet/` altına çıkar; izinler:
   dizin `700`, dosyalar `600`, sahip = uygulamayı çalıştıran kullanıcı.
3. `.env`: `DB_PASSWORD` (ve gerekirse `DB_DSN`) güncel; `KUMIHO_WALLET_DIR`
   tanımlıysa yeni yolu gösterdiğini doğrula.
4. pm2 restart (sıra: önce API sonra bot, ya da durdur-başlat):
   `pm2 restart Kumiho-API Kumiho-Bot` (`Kumiho-Dashboard` wallet kullanmaz,
   gerekmez).
5. Doğrulama (hepsi geçmeden adıma geçme):
   - `pm2 logs Kumiho-Bot` / `pm2 logs Kumiho-API`: Oracle bağlantı hatası
     (ORA-, wallet, TNS hataları) YOK; "Oracle havuz OK" benzeri hazır mesajı var.
   - Panel/API canlı yanıtı (örn. `https://kyrik.duckdns.org/` 200) ve bot
     komutlarından biri çalışıyor.
   - Yanlışsa: adım 1.2'deki yedeği geri koy + `.env` eski değerler +
     `pm2 restart Kumiho-API Kumiho-Bot` ile geri dön, hatayı not et.

## 5. Uzak (remote) tarih rewrite — AYRI ADIM, rotate onayından sonra

> **ÖN KOŞUL: Adım 2+3+4 tamamlandı ve doğrulandı.** Bu adım force-push
> içerir; otonom kartlar bunu YAPMAZ. Kullanıcı onayı veya kullanıcının
> bizzat çalıştırması gerekir.

1. Yerel klonda: `git remote add origin https://github.com/mrKyrik/foxy-bot.git`
   — **fetch ÇALIŞTIRMA** (eski wallet'lı tarih yerel objelere geri döner).
2. Yeni tarih zaten yerelde hazır (2026-12-12 rewrite'ı). Uzak branch'leri
   yeni tarihle ez: her branch için force push
   (örn. `git push --force origin main` ve korunacak diğer branch'ler;
   `--mirror` yerine tek tek, yanlışlıkla silmeyi önlemek için).
   Uzakta olup yerelde silinmiş eski branch'ler varsa ayrıca silinir.
3. GitHub'da: Settings → eski branch/PR referansları kalmadı mı kontrol et;
   eski commit'lere URL ile erişilemediğini doğrula
   (`git log --all -- '*Wallet*'` uzakta da boş olmalı — yeni klondan kontrol).
   GitHub unreachable objeleri bir süre tutabilir; gerekirse GitHub
   Support'a purge talebi aç.
4. **Tüm klonları senkrona al:** sunucudaki klon ve diğer makinelerdeki
   klonlar eski tarihi içeriyor. Her klonda temiz yol: yeni klon al veya
   `git fetch origin` + `git reset --hard origin/main` + eski yerel
   branch'leri sil + `git reflog expire --expire=now --all && git gc --prune=now`.
   Aksi halde eski klondan yapılacak bir push wallet'ı geri getirir.

## 6. Yerel yedeklerin imhası (rotate + remote rewrite sonrası)

- `<scratch>/wallet-purge/kumiho-pre-purge.git` (rollback aynası) **içinde
  eski wallet var**. Adım 5 doğrulandıktan SONRA silinir; ondan önce silme
  (geri dönüş yolu). Scratch 24 saatlik idle budamaya tabi olabilir — rotate
  gecikirse yedeğin hâlâ durduğunu kontrol et.
- Aynı şekilde `<scratch>/wallet-purge/kumiho-rewritten.git` artık gerekmez;
  kalması zararsız ama envanterde tut.
- commit-map: `<scratch>/wallet-purge/commit-map.txt` (eski→yeni commit
  eşlemesi, FINAL-4'ün unmerged branch'leri yeni tarihe taşıması için).
  `ref-map.txt` de aynı klasörde.

## 7. Kapanış kontrolleri

- [ ] Yeni wallet sunucuda, eski wallet yedeği sunucu dışında şifreli.
- [ ] DB şifresi ve wallet şifresi değişti, `.env` güncel.
- [ ] pm2 Bot+API hatasız, panel/bot canlı doğrulandı.
- [ ] Remote force-push tamam, uzakta `*Wallet*` log boş.
- [ ] Sunucu + diğer klonlar yeni tarihte senkron.
- [ ] Pre-purge yedek aynası silindi.
- [ ] Repo görünürlüğü (private/public) ve erişim listesi gözden geçirildi;
      geçmişte wallet'a erişmiş olabilecek hesaplar için ayrıca değerlendirme.
