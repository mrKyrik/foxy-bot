# Slash Geçişi — Supervisor Durum Dosyası

Bu dosya **bağımsız supervisor** tarafından düzenli olarak güncellenir. Amaç: slash
geçişinin ilerlemesini, açık eksikleri ve kırık noktaları tek bakışta göstermek.
Aşağıdaki otomatik blok `<!-- SUPERVISOR:OTOMATIK:* -->` işaretleri arasında
`docs/slash-migration/supervisor_check.py` tarafından yeniden yazılır; bu blok
dışına elle not eklenebilir.

## Nasıl çalışır

| Bileşen | Yol | Görev |
|---|---|---|
| Denetleyici | `docs/slash-migration/supervisor_check.py` | Salt-okunur AST taraması: slash/prefix envanteri, yetki/defer/guild_only/describe/sync sinyalleri, rapor ilerlemesi |
| Durum dosyası | `docs/slash-migration/SUPERVISOR.md` | Bu dosya; otomatik blok her çalışmada tazelenir |
| Cron job | `kumiho-slash-supervisor` · `9ec01d014edd` (her 30 dk) | `%LOCALAPPDATA%\hermes\scripts\kumiho_slash_supervisor.py` sarmalayıcısı → denetleyiciyi çalıştırır; teslim: `local` (çıktı run history'de) |
| Makine durumu | `~/.hermes/state/kumiho-slash-supervisor/state.json` | Önceki çalışma özeti (değişim/delta hesabı) |

Manuel çalıştırma:

```bash
# yalnız özet
python docs/slash-migration/supervisor_check.py --repo .
# durum dosyasını da güncelle
python docs/slash-migration/supervisor_check.py --repo . --update
# makine-okunur çıktı
python docs/slash-migration/supervisor_check.py --repo . --json
```

Cron durumu:

```bash
hermes cron list | grep -A4 kumiho-slash-supervisor
hermes cron runs 9ec01d014edd              # son çalışmalar
hermes cron run 9ec01d014edd               # hemen çalıştır
```

Denetleyici **hiçbir üretim kodunu değiştirmez**, ağa çıkmaz; yalnız bu dosyadaki
otomatik bloğu ve `~/.hermes/state` altındaki kendi durumunu yazar. Dosya git'te
takipli değilse (dal henüz merge edilmediyse) çıktı
`~/.hermes/state/kumiho-slash-supervisor/SUPERVISOR.md` altına düşer.

## Elle notlar

- 2026-12-11: İlk bağımsız denetim tamamlandı; ayrıntılı bulgular ve öneriler
  [`audit-raporu.md`](audit-raporu.md) içinde (P0/P1/P2, öncelik sıralı).
- Supervisor, `audit-raporu.md` içindeki `- [ ]` / `- [x]` kutularını ilerleme
  göstergesi olarak okur. Bir madde kapatıldığında kutuyu `[x]` yapın; bir sonraki
  çalışma ilerlemeyi otomatik yansıtır.
- Bu görev kapsamında **kod değiştirilmedi**; yalnızca denetim, rapor ve izleme
  düzeni kuruldu.
- Dal ana dala merge edildikten sonra supervisor bu dosyayı çalışma ağacında
  günceller (commit etmez). `git status` sürekli kirli görünsün istenmiyorsa
  cron'u `--update` olmadan çalıştırın veya dosyayı `.git/info/exclude` içine alın;
  bu durumda çıktı `~/.hermes/state/.../SUPERVISOR.md` altında kalır.

<!-- SUPERVISOR:OTOMATIK:BASLANGIC -->
### Otomatik durum — 2026-12-12 18:05 Türkiye Standart Saati

- **Dal / denetim anındaki HEAD:** `night/wallet-history-purge` @ `ec321a4` · kirli dosya: 16
- **Envanter:** slash 43 komut + 14 alt komut + 4 grup · prefix 120 komut + 58 alt komut (18 grup)
- **Denetim ilerlemesi:** 0/15 madde kapali
- **Acik maddeler:** P0-1, P0-2, P1-1, P1-2, P1-3, P1-4, P1-5, P2-1, P2-2, P2-3, P2-4, P2-5, P2-6, P2-7, P2-8
- **Acik bulgu:** 9 (P0:0 P1:3 P2:6)

| ID | Öncelik | Durum | Bulgu | Ölçüm |
|---|---|---|---|---|
| KIRIK | P0 | ✅ kapalı | Syntax hatasi (komut dosyasi parse edilemiyor) | yok |
| P0-1 | P0 | ✅ kapalı | Slash komutlarda prefix check (kumiho_check) — yetki denetimi olu | yok |
| P0-2 | P0 | ✅ kapalı | Acilista tree.sync() yok (slash komutlar bayat kalabilir) | main.py'de tree.sync() bulundu |
| P1-1 | P1 | ✅ kapalı | defer yok / yanit oncesi ag cagrisi (3 sn riski) | defer yok: 0/57; riskli yol: /say |
| P1-2 | P1 | ❌ açık | guild_only yok (DM'de hatali davranis) | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+39) |
| P1-3 | P1 | ❌ açık | Parametre aciklamasi (app_commands.describe) eksik | /yetki listele, /panel-yetki listele, /joke, /rage listele, /meme, /cat (+11) |
| P1-4 | P1 | ❌ açık | Izin anahtari leaf name (qualified_name kullanilmiyor) | core/checks.py interaction.command.name kullaniyor; /yetki ekle ve /panel-yetki ekle cakisir |
| P1-5 | P1 | ✅ kapalı | Genel app command hatasinda kullaniciya yanit yok | generic dal yanitliyor |
| P2-1 | P2 | ❌ açık | Yanit bicimi tutarsiz (embed / duz metin) | embed: 6 · duz metin: 51 |
| P2-2 | P2 | ✅ kapalı | Yonetici mutasyonlari public (ephemeral degil) | yok |
| P2-3 | P2 | ❌ açık | Isim/docstring kurali (hyphen-underscore, {prefix} kullanimi) | hyphen: /komut-kapat, /komut-ac; doc'ta {prefix}: yok |
| P2-4 | P2 | ❌ açık | Grup duzeyinde default_permissions yok | 4/4 grup izinsiz |
| P2-5 | P2 | ❌ açık | Prefix/slash cift bakim riski (envanter farki) | prefix 120+58 · slash 43+14 |
| P2-6 | P2 | ✅ kapalı | Slash regresyon testi yok | app_commands gecen test dosyasi: 4 |
| P2-7 | P2 | ❌ açık | Slash komutlarda cooldown yok | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+51) |
| P2-8 | P2 | ❌ açık | Yerellestirme (locale) yok | name_localizations/description_localizations yok (TR-only) |

- **Değişim (önceki çalışmaya göre):** değişiklik yok

_Son çalışma: 2026-12-12 18:05 Türkiye Standart Saati · supervisor v1.0 · salt-okunur_
<!-- SUPERVISOR:OTOMATIK:BITIS -->
