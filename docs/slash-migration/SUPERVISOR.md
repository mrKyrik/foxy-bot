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
### Otomatik durum — 2026-12-11 16:06 Türkiye Standart Saati

- **Dal / denetim anındaki HEAD:** `night/slash-audit` @ `c51cfc7` · kirli dosya: 1
- **Envanter:** slash 5 komut + 6 alt komut + 2 grup · prefix 109 komut + 41 alt komut (13 grup)
- **Denetim ilerlemesi:** 0/15 madde kapali
- **Acik maddeler:** P0-1, P0-2, P1-1, P1-2, P1-3, P1-4, P1-5, P2-1, P2-2, P2-3, P2-4, P2-5, P2-6, P2-7, P2-8
- **Acik bulgu:** 15 (P0:2 P1:5 P2:8)

| ID | Öncelik | Durum | Bulgu | Ölçüm |
|---|---|---|---|---|
| KIRIK | P0 | ✅ kapalı | Syntax hatasi (komut dosyasi parse edilemiyor) | yok |
| P0-1 | P0 | ❌ açık | Slash komutlarda prefix check (kumiho_check) — yetki denetimi olu | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+2) |
| P0-2 | P0 | ❌ açık | Acilista tree.sync() yok (slash komutlar bayat kalabilir) | main.py setup_hook/on_ready icinde tree.sync() yok; yalniz f.sync |
| P1-1 | P1 | ❌ açık | defer yok / yanit oncesi ag cagrisi (3 sn riski) | defer yok: 11/11; riskli yol: /form_mesaji_gonder |
| P1-2 | P1 | ❌ açık | guild_only yok (DM'de hatali davranis) | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+5) |
| P1-3 | P1 | ❌ açık | Parametre aciklamasi (app_commands.describe) eksik | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+5) |
| P1-4 | P1 | ❌ açık | Izin anahtari leaf name (qualified_name kullanilmiyor) | core/checks.py interaction.command.name kullaniyor; /yetki ekle ve /panel-yetki ekle cakisir |
| P1-5 | P1 | ❌ açık | Genel app command hatasinda kullaniciya yanit yok | main.py on_app_command_error yalniz log yaziyor |
| P2-1 | P2 | ❌ açık | Yanit bicimi tutarsiz (embed / duz metin) | embed: 7 · duz metin: 4 |
| P2-2 | P2 | ❌ açık | Yonetici mutasyonlari public (ephemeral degil) | /yetki ekle, /yetki kaldir, /komut-kapat, /komut-ac, /panel-yetki ekle, /panel-yetki sil |
| P2-3 | P2 | ❌ açık | Isim/docstring kurali (hyphen-underscore, {prefix} kullanimi) | hyphen: /komut-kapat, /komut-ac; doc'ta {prefix}: /yetki ekle, /yetki kaldir, /yetki listele, /form_olustur |
| P2-4 | P2 | ❌ açık | Grup duzeyinde default_permissions yok | 2/2 grup izinsiz |
| P2-5 | P2 | ❌ açık | Prefix/slash cift bakim riski (envanter farki) | prefix 109+41 · slash 5+6 |
| P2-6 | P2 | ❌ açık | Slash regresyon testi yok | app_commands gecen test dosyasi: 0 |
| P2-7 | P2 | ❌ açık | Slash komutlarda cooldown yok | /yetki ekle, /yetki kaldir, /yetki listele, /komut-kapat, /komut-ac, /panel-yetki ekle (+5) |
| P2-8 | P2 | ❌ açık | Yerellestirme (locale) yok | name_localizations/description_localizations yok (TR-only) |

- **Değişim (önceki çalışmaya göre):** değişiklik yok

_Son çalışma: 2026-12-11 16:06 Türkiye Standart Saati · supervisor v1.0 · salt-okunur_
<!-- SUPERVISOR:OTOMATIK:BITIS -->
