# Discord İçi Bot Kullanımı — Verimlilik ve Anlaşılabilirlik Araştırması

**Tarih + Saat:** 2026-12-11 09:16 (Asia/Istanbul)
**Branch:** `night/discord-ux` (main'e merge yok, push yok)
**Kapsam:** `Commands/`, `Events/`, `core/embed.py`, interaktif paneller (buton/select/modal), `f.` prefix komut akışları.

## Yöntem

1. Üç paralel sub-agent ile dilim dilim envanter: (A) `Commands/administration/*`, `automod`, `tickets`, `giveaways`, `forms`, `suggestions`, `forums`; (B) `economy`, `leveling`, `fun`, `nsfw`, `utils`, `owner`, `private_voice`, `role_sync`; (C) `core/*`, `main.py`, `Events/*`.
2. Her bulgu ana oturumda dosya:satır ile yeniden doğrulandı; uygulanacak düzeltmeler için komut kaydı / çağıran / string-dispatch etki analizi ayrıca grep ile çıkarıldı.
3. Kurallar korundu: yeni slash komut eklenmedi, `f.` prefix + mevcut yardımcılar kullanıldı, interaction callback'lerinde ilk satır `defer()` deseni uygulandı. (Not: Kod tabanında önceden var olan slash/app-command'lar — örn. form ve yetki komutları — bu görevde silinmedi; yeni slash eklenmedi.)

## Komut/panel yüzeyi (özet)

| Alan | Tipik akış (adım) | Hata davranışı (genel) | Not |
|---|---|---|---|
| `f.setup` panel ağacı | dropdown → alt panel → kaydet (2+) | Kayıt butonları seçim tamamlanmadan disabled (iyi desen); reset'lerde onay yok | Wizard adımları uzun ama başlıklı |
| Mod prefix (`kick/ban/timeout/purge/...`) + `f.modpanel` | 1 adım / panel 2–3 adım | Kırmızı hata embed'leri; bazı API hataları ham `{e}` ile kullanıcıya gidiyor | Nuke/Lock tek tık, onaysız |
| Ticket paneli | buton → modal sebep (2) → kapatma onayı (3) | Max 3 aktif bilet; modalde defer yoktu (düzeltildi) | Kapatma onayı herkese açık + yetki kontrolsüz (bkz. bulgu 7) |
| Formlar (`f.form` + wizard) | setup wizard 5 adım / parametreli komut 1 adım | Parametre bazlı ephemeral doğrulama en iyi örneklerden | Adım 3'te seçim geri bildirimi yok (bulgu 8) |
| Ekonomi (`f.highlow`, `f.blackjack`, ...) | 1 adım + `wait_for` mesaj cevabı | Blackjack timeout'ta otomatik stand; **highlow'da bahis yanıyordu (düzeltildi)** | `marry` teklifi timeout'ta yüzüğü koruyor (iyi desen) |
| Eğlence tepki komutları (`f.slap/hug/...`) | argümansızsa select paneli (2 adım) | Seçim callback'inde defer yoktu (düzeltildi); timeout'ta ölü select kalıyordu (düzeltildi) | `trivia` timeout davranışı model örnek |
| Leveling leaderboard | sayfalı view, 180 sn | Butonlar timeout'ta ölü kalıyordu (düzeltildi) | `find_me` ephemeral hata iyi |
| Private voice panelleri | kalıcı buton/select/modal (2 adım) | Birkaç callback defer'sızdı (düzeltildi); limit modalı 429'da yanlış gerekçe söylüyordu (düzeltildi) | Lock/hide desenleri model örnek |
| Öneri/çekiliş/forum/automod prefix komutları | 1 adım | Kullanım embed'leri tutarlı; dil tutarsızlığı var (bulgu 11) | Forum silme onaysız |
| Events log embed'leri | otomatik | EmbedBuilder fiilen kullanılmıyor, 23 doğrudan `discord.Embed` (bulgu 12) | Sessiz yutulan hatalar yaygın (bulgu 13) |

Genel tarama: `wait_for` yalnızca ekonomi/fun oyunlarında (timeout davranışı blackjack/trivia/marry'de doğru, highlow'da yanlıştı); panel akışları `discord.ui.View` timeout'una dayanıyor. `asyncio.sleep` kullanımları: ticket kapatma geri sayımı (5 sn, amaçlı), setup kanal oluşturma arası (0,5 sn, rate-limit — meşru), oyun animasyonları (amaçlı). Gereksiz kullanıcı beklemesi bulunamadı.

## Bulgular (öncelik sırasıyla)

Her bulguda **etki** notu vardır. "Uygulandı" işaretli olanlar bu branch'te commit'lendi; diğerleri bilinçli olarak sonraki işe bırakıldı (gerekçesiyle).

### 1. Ticket modalında defer yok — 3 saniye penceresi aşılabilir
- **etki: yuksek** — `Commands/tickets.py` `TicketReasonModal.on_submit`: DB sorgusu + sayaç güncellemesi + `create_text_channel` sonrası ilk yanıt veriliyordu; yavaş API'de "interaction failed" ve sayaç atlaması riski.
- **Durum: Uygulandı.** İlk satıra `defer(ephemeral=True)`, yanıtlar `followup.send`'e taşındı (commit `751444e`). Etki analizi: modal yalnızca `tickets.py:476`'da `send_modal` ile açılıyor; string dispatch yok.

### 2. High-Low oyununda timeout'ta bahis yanıyor
- **etki: yuksek** — `Commands/economy.py` `highlow`: bahis başta düşülüyor, 20 sn içinde cevap gelmezse kullanıcı parasını kaybediyordu. Aynı dosyadaki blackjack timeout'ta oyunu bitiriyor, marry teklifi timeout'ta yüzüğü koruyor — highlow tutarsızdı.
- **Durum: Uygulandı.** Timeout dalında bahis `add_wallet` ile iade ediliyor, embed "bet was refunded" diyor (commit `f9f0d54`). Etki analizi: `add_wallet` mevcut ortak yardımcı (win dalında da kullanılıyor); komut kaydı/dispatch değişmedi.

### 3. Defer'sız/geç interaction callback'leri (private_voice, fun)
- **etki: yuksek** — `Commands/private_voice.py`: `force_delete` kanal silmeden önce, `bitrate_room` kanal düzenlemeden önce yanıt vermiyordu; `LimitModal.on_submit` de kanal edit'i öncesi yanıtsızdı. `Commands/fun.py` `FunMemberSelectView.select_user`: GIF isteği (5 sn timeout) 3 sn interaction penceresini aşabiliyordu.
- **Durum: Uygulandı.** Üç callback de ilk satırda `defer(...)` + `followup.send`/`edit_original_response`; select'te sahiplik/üye kontrolleri defer sonrası followup ile veriliyor (commitler `59b0c69`, `3149a9e`). Çağıran analizi: `FunMemberSelectView` yalnızca aynı dosyada iki noktadan (`slap`, `_send_reaction`) kuruluyor; byte-for-byte davranış (mesaj silme + `ctx.send` tabanlı callback) korundu.

### 4. `timeout=None` paneller restart'a dayanıksız; timeout'lu view'larda `on_timeout` yok
- **etki: yuksek** — Ticket paneli/kapat-sahiplen, form review ve setup panelleri kalıcı (`timeout=None`) tanımlı ama cog yüklenirken `bot.add_view` ile yeniden kaydedilmiyor; restart sonrası eski mesaj butonları sessizce ölür. Öte yandan 60/120/180/300 sn'lik view'ların hiçbiri `on_timeout` tanımlamıyor: select/butonlar görünür kalıyor, tıklayan kullanıcı hatayla karşılaşıyor.
- **Durum: Kısmen uygulandı.** `FunMemberSelectView` (60 sn) ve `LeaderboardView` (180 sn) için `on_timeout` eklendi: kontroller disable edilip mesaj güncelleniyor (commitler `3149a9e`, `98bd878`). **Kalan iş:** kalıcı paneller için `cog_load`'da `add_view` kaydı ve diğer wizard view'larına `on_timeout` — her panelin kurulum noktasını tek tek doğrulamak gerektiğinden bu dilimde yapılmadı.

### 5. Wizard/panel timeout'larında sessiz ölüm
- **etki: orta** — Mod paneli üye seçimi (120 sn), form summon (120 sn), form wizard adımları (300 sn): süre dolunca seçim ekranı kalıyor, kullanıcı baştan başlaması gerektiğini bilmiyor.
- **Durum: Kalan iş** (bulgu 4 ile birlikte). Önerilen desen: `on_timeout`'ta mesajı düzenleyip "süre doldu, `f.setup` ile yeniden başlatın" demek.

### 6. Mod panelinde defer, `get_context` sonrasında
- **etki: orta** — `Commands/administration/moderation.py`: Nuke/Lock butonları ve üye seçim timeout-kaldırma dalı, bir API çağrısı olan `bot.get_context(...)`'i defer'dan önce yapıyor.
- **Durum: Kalan iş.** Küçük ve güvenli bir dönüşüm; düzeltme dilimine alınmadı çünkü panel akışının tamamı (modal desenleri doğru sırada olan örneklerle birlikte) ayrıca gözden geçirilmelidir.

### 7. Ticket kapatma onayında yetki kontrolü yok; onay herkese açık
- **etki: orta** — `close_ticket`: kanalı görebilen herkes onay istemini açabiliyor (sahiplenmedeki kontrol burada yok), onay mesajı ephemeral değil. 5 sn'lik geri sayımda iptal edilemiyor; silme hatası `except: pass` ile sessiz.
- **Durum: Kalan iş.** Öneri: ephemeral onay + sahiplenmedeki yetki kontrolünün aynısı + hata durumunda kanalda görünür mesaj.

### 8. Form wizard adım 3'te seçim geri bildirimi yok
- **etki: orta** — Kanal seçimleri kaydedilip sessizce `defer()` yapılıyor; kullanıcı hangi kanalın seçildiğini görmüyor, eksik seçim ancak "Devam"da anlaşılıyor (hata metinleri iyi ama geç).
- **Durum: Kalan iş.** Öneri: callback'te embed'e `**Log Kanalı:** <#...>` satırı ekleyip `edit_original_response`.

### 9. Onaysız yıkıcı işlemler
- **etki: orta** — Mod paneli Nuke, `f.forum_sil`, setup reset butonları tek tıkla/komutla çalışıyor; ticket kapatmadaki onay view'ı deseni mevcutken buralarda yok.
- **Durum: Kalan iş.** Davranış değişikliği (kullanıcı alışkanlığı) gerektirdiğinden onay deseni ayrıca tasarlanmalı.

### 10. Prefix toggle komutlarında tutarsız hata yolu + sessiz senkron
- **etki: orta** — `settings.py`/`db_settings.py` alt komutları argümansız çağrılınca dosya-içi kullanım mesajı yerine global handler'a düşüyor; iki ağaç arası senkron yazma `except: pass` ile yutuluyor (kullanıcı "açıldı" görürken DB sessizce başarısız olabilir).
- **Durum: Kalan iş.**

### 11. Dil tutarsızlığı (TR/EN karışımı)
- **etki: orta** — Öneri ve çekiliş hata/başarı metinleri İngilizce (`suggestions.py`, `giveaways.py`; ayrıca `giveaway list` docstring'i yanlış kullanım veriyor: `{prefix}list`), AutoMod kullanıcı uyarıları İngilizce, forum docstring'leri İngilizce. Bonus: öneri metni sabit `f.` yazıyor, `ctx.prefix` kullanmıyor.
- **Durum: Kalan iş** (toplu metin çevirisi ayrı iş). Bu dilimde yalnızca docstring hatası taşıyan nsfw kullanımları düzeltildi (bulgu 14).

### 12. EmbedBuilder fiilen kullanılmıyor; görsel dil tutarsız
- **etki: orta** — `core/embed.py` docstring'i "tüm cog'lar bunu import eder" diyor ama `Events/*` içinde 0 kullanım, 23 doğrudan `discord.Embed`; `main.py` help embed'leri de Builder'sız. Builder timestamp/footer eklemediği için mesajlar arası görünüm farkı oluşuyor.
- **Durum: Kalan iş.** Öneri: Builder'a `success/error/log` hazır fabrika metotları + kademeli geçiş. Tek seferde tüm embed'leri değiştirmek regresyon riski taşıdığından bu dilimde dokunulmadı.

### 13. Hata mesajları yarı-merkezî; bazı hatalar kullanıcıya hiç ulaşmıyor
- **etki: orta** — `main.py` prefix/slash hata işleyicileri aynı kod tabanında farklı formatlar (düz metin / embed) üretiyor; `checks.py` özgül mesajları prefix'te genel metne çevriliyor; erişilemez ölü dal var; bilinmeyen hatalarda `CheckFailure`'da kullanıcıya mesaj gitmiyor, sadece log yazılıyor. Ayrıca `leveling`, `owner`, `private_voice`, `role_sync` cog'larında `cog_command_error` yok — argüman/izin hataları global handler'ın ham metnine düşüyor. Ham hata sızıntısı örnekleri: `economy.py`, `fun.py`, `utils.py`, `nsfw.py` ("An error occurred: {error}"), `private_voice` limit modalı.
- **Durum: Kalan iş** (limit modalındaki ham hata bu dilimde temizlendi, bulgu 3). Merkezî formatlayıcı + ölü dal temizliği ayrı, dikkatli iş.

### 14. Yanlış usage docstring'leri (help'ten komutu bulamama)
- **etki: dusuk** — `Commands/nsfw.py`: `hentai`/`feet`/`rule34` alt komutlarının docstring'leri `{prefix}hentai` yazıyordu; gerçek kullanım `{prefix}nsfw hentai`. Benzer yanlışlar leveling (`level_reward_add`), owner ve utils docstring'lerinde de var.
- **Durum: nsfw düzeltildi** (commit `a136442`). leveling/owner/utils docstring'leri kalan iş.

### 15. Limit modalında 429 mesajı yanlış gerekçe söylüyordu
- **etki: dusuk** — `LimitModal` 429'da "isimler en fazla 10 dakikada 2 kez değiştirilebilir" diyordu (bu, rename limiti; kişi limiti düzenlemesiyle ilgisiz) ve diğer hatalarda `type(e).__name__ - {e}`'yi kullanıcıya gösteriyordu.
- **Durum: Uygulandı.** 429'da "biraz bekleyip tekrar deneyin", diğerinde jenerik mesaj + `log.warning` (commit `59b0c69`).

### 16. Küçük tutarlılık notları
- **etki: dusuk** — `permissions.py` başarı mesajları herkese açık, hatalar ephemeral (tersi tutarlı olurdu); purge modalında aralık doğrulaması yok (sonuç yine de followup ile gidiyor); AutoMod spam uyarısında `delete_after` yok; `yetki` grubu komutlarını top-level isimle aradığı için alt komut adı verilirse "bulunamadı" diyor ve autocomplete yok; `utils.about` 0,5 sn'lik ölçümde ara mesaj yok (prefix komut, sorun değil); `role_sync` uzun taramada ilerleme güncellemesi yok (baş/son mesaj var, model desen).
- **Durum: Kalan iş** (rapor kaydı yeterli).

## Uygulanan düzeltmeler (bu branch)

| Commit | Değişiklik | Etki |
|---|---|---|
| `751444e` | `TicketReasonModal.on_submit` ilk satır defer + followup yanıtları | yuksek |
| `f9f0d54` | `f.highlow` timeout'ta bahis iadesi | yuksek |
| `59b0c69` | `private_voice`: `force_delete`/`bitrate_room`/`LimitModal` defer + limit hata metinleri temizliği | yuksek/dusuk |
| `3149a9e` | `fun`: member-select defer + 60 sn timeout'ta select disable | yuksek/orta |
| `98bd878` | `leveling`: leaderboard 180 sn timeout'ta buton disable | orta |
| `a136442` | `nsfw` docstring usage'ları `nsfw <alt>` olarak düzeltildi | dusuk |
| `b16d0ff` | `tests/test_discord_ux.py` regresyon testleri | — |

Her düzeltmede: öncesi/sonrası etki analizi (komut kaydı, çağıranlar, string dispatch grep'i), ilgili modül import smoke kontrolü, kırılma kanıtı olmadan devam edilmedi. Bilinen ortam notu: `Commands/tickets.py` tek başına import edilirse `discord.ext.tasks` öznitelik hatası veriyor (önceden var olan durum; `import discord.ext.tasks` sonrası sorunsuz — bu görev kapsamı dışı, test bunu açıkça yapıyor).

## Doğrulama

- `python -m pytest tests/test_discord_ux.py -q` → **6 passed** (AST defer-sırası, highlow iade dalı, `on_timeout` varlığı, nsfw usage metinleri, import smoke).
- Değiştirilen her modül (`tickets`, `economy`, `private_voice`, `fun`, `leveling`, `nsfw`) ayrıca `python -c "import ..."` ile smoke edildi.
- Mevcut `tests/test_api_endpoints.py` / `test_backend_oracle.py` bu değişikliklere dokunmuyor (web/api yüzeyi); çalıştırılmadı.

## Walkthrough

1. **Ticket açma:** Paneldeki butona bas → sebep modalı → gönder. Artık modal gönderildiği anda "düşünüyor" durumu görünür; kanal oluşumu sürerken pencere dolmaz. Kanal açılınca ephemeral onay mesajı + kanalda bilet embed'i gelir. 3 aktif bilete ulaşıldıysa aynı ephemeral hata mesajı (artık followup üzerinden) görünür.
2. **High-Low:** `f.highlow 100` → 20 sn içinde `higher`/`lower` yazılmazsa embed turuncu olur: "Timed out! Your 100 coins bet was refunded." ve bakiye 100 geri yazılır. Cevap verilirse önceki akış aynen (doğru tahmin 2×, yanlışta kayıp).
3. **Özel ses odası:** Panelde "Odayı Zorla Sil" → önce kısa "düşünüyor" durumu, sonra ephemeral sonuç. "Ses Kalitesi" → buton etiketi yeni kbps ile güncellenir (önceki panel mesajı düzenlenir). "Kişi Limiti" modalında geçersiz sayı hâlâ anında söylenir; geçerli sayıda işlem defer sonrası followup ile onaylanır; API limiti (429) artık isim değişikliğiyle karıştırılmaz, ham hata metni kullanıcıya gitmez (log'a yazılır).
4. **Tepki seçimi:** `f.slap` argümansız → üye seçimi. Seçim yapıldığında defer sonrası seçim menüsü silinir, GIF'li sonuç kanala basılır. 60 sn seçim yapılmazsa menü pasifleşir (tıklanamaz/dead select kalmaz).
5. **Leaderboard:** `f.leaderboard_xp` sayfaları 180 sn kullanılabilir; süre dolunca prev/next/bul butonları pasif görünür, yanlışlıkla tıklama hatası oluşmaz.

## Kalan iş önerisi (sırayla)

1. Kalıcı paneller için `cog_load` + `add_view` kaydı ve kalan wizard view'larına `on_timeout` (bulgu 4–5).
2. Mod paneli `get_context`/defer sırası + Nuke/Lock/forum_sil onay desenleri (bulgu 6, 9).
3. Ticket kapatma onayı ephemeral + yetki kontrolü (bulgu 7).
4. Merkezî hata formatlayıcısı: ham `{error}` sızıntılarını temizleme, `leveling`/`owner` cog'larına handler, ölü dal temizliği (bulgu 13).
5. EmbedBuilder fabrika metotları ve Events geçişi (bulgu 12); dil birliği çevirisi (bulgu 11).
