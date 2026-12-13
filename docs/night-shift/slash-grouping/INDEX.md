# Slash Komut Gruplama — Ana Plan (Nihai)

Tarih: 2026-12-12 · Durum: ONAYLANDI (GRUP-1..6 + kullanıcı düzeltmeleri), uygulama FINAL-5 hattında yapılacak.

## Toplam

| Alan | Önce | Sonra |
|---|---|---|
| Moderasyon + AutoMod + permissions | 27 | 11 |
| Ekonomi + giveaway | 31 | 12 |
| Leveling + özel ses | 6 | 4 |
| Fun + NSFW + utils | 43 | 19 |
| Ticket + form + forum + öneri | 7 | 4 |
| Owner + setup + rol + help/tur | 8 | 5 |
| **Toplam üst-düzey slash slotu** | **122** | **55** |

Kazanım: −67 slot. Guild'e taşan 22 komut globale dönebilir; 45 slot boşluk kalır.

## Kullanıcı düzeltmeleri (nihai plana işlendi)

1. `/ceza` önerisi kalktı: `/ban` grubu (ban, unban, softban) + `/timeout` grubu (timeout, untimeout). Moderasyon 27→11.
2. `/help` ve `/tur` slash'a açıldı (+2 slot): mevcut yardım paneli ve f.tur (Commands/onboarding.py) slash karşılıklarıyla.
3. Reddedilen öneriler: prefix alias yaşatma (kapsam dışı bırakıldı), /etkilesimden doğrudan komut bırakma (reddedildi).

## Tasarım ilkesi

- SIK eylemler doğrudan parametre doldurmayla çalışır (panel turu yok).
- NADIR ayarlar tek kök altında panel/embed ile açılır.
- Hiçbir yaprak komut silinmez; üst kökler birleşir.

## Belgeler

- moderasyon-automod.md — GRUP-1
- ekonomi-giveaway.md — GRUP-2
- leveling-ses.md — GRUP-3
- fun-nsfw-utils.md — GRUP-4
- ticket-form-forum-oneri.md — GRUP-5
- owner-setup-rol.md — GRUP-6
