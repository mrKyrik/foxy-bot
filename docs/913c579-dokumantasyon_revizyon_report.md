# Geliştirme Raporu: Kumiho Bot Kapsamlı Dokümantasyon ve Mimari Revizyonu

**Tarih ve Saat:** 16 Ekim 2026, 01:05:00 (+03:00)  
**Commit Referansı:** `913c579`  
**Kapsam:** Dokümantasyon Portalı (Docusaurus) Kapsamlı Revizyonu, Eksik Modüllerin Eklenmesi, Kod Tabanı Kesitleri, Algoritma Analizleri, DiscordEmbed Görsel Önizlemeleri, BotSimulator Entegrasyonu, GitHub Atıf Bağlantıları ve Çalıştırılabilir Kod Örnekleri

---

## 1. Genel Bakış ve Problem Tanımı
Mevcut dokümantasyon portalındaki (`web/docs/docs`) birçok sayfa boş veya yüzeysel şablonlardan ibaretti (`2-yonetim/genel.md`, `4-seviye/genel.md`, `7-nsfw/genel.md` gibi dosyalar boştu; `Commands/forums.py`, `Commands/role_sync.py` ve `Commands/utils.py` modülleri hiç belgelenmemişti). Ayrıca `DiscordEmbed` bileşeni 16 farklı dosyada import edilmiş fakat sayfa içeriğinde hiç çağrılmamış, botun kullanıcılara gönderdiği zengin Discord Embed tasarımları görselleştirilmemişti.

Kullanıcı gereksinimleri (`/plan /goal/boost`) doğrultusunda:
1. Tüm dokümantasyon baştan sona incelendi ve doğrudan gerçek kod tabanından (`Commands/`, `core/`, `main.py`) alınan doğrulanmış kesitlerle donatıldı.
2. Kodun arka planda nasıl çalıştığı (Oracle DB Thin Mode asenkron havuzu, `_translate_query` motoru, 4 saniyelik kayan zaman pencereli sliding window antispam, 6 aşamalı `can_moderate` rol hiyerarşisi, kuadratik seviye eğrisi, kümülatif XP boost çarpanları, geçici ses kanalı durum makinesi, Base64 gömülü HTML transkript motoru) ayrıntılı biçimde açıklandı.
3. Salt metin veya kod yerine, **kodun embed kısmının yanında algoritması** açıklandı ve tüm anahtar özellikler için `<DiscordEmbed>` bileşenleri yerleştirilerek görsel çıktı modellendi.
4. `3-ekonomi/temel.mdx` ve `6-eglence/oyunlar.mdx` sayfalarına canlı komut testi yapılabilmesi için interaktif `<BotSimulator>` senaryoları eklendi.
5. Eksik olan tüm modüller (`Commands/utils.py`, `Commands/role_sync.py`, `Commands/forums.py`) için bağımsız `.mdx` sayfaları oluşturuldu.
6. Doğrudan dosya yolları verildi ve tıklandığında GitHub deposunun ilgili kod satırlarına ışınlayan 111 adet derin bağlantı (`https://github.com/mrKyrik/foxy-bot/blob/main/...#L...`) eklendi ve tüm satır sınırları doğrulandı.
7. Yeni başlayan geliştiricilerin doğrudan kopyala-yapıştır ile kendi botlarında çalıştırabilecekleri bağımsız, eksiksiz Python Cog kodları her bölüme yerleştirildi.

---

## 2. Revize Edilen ve Eklenen Dokümantasyon Dosyaları

| Dosya Yolu | Durum | İşlenen Temel Konular, Algoritmalar ve Bileşenler |
|:---|:---:|:---|
| `web/docs/docs/intro.md` | Yenilendi | Bot genel mimarisi, Discord Gateway, Sharding, Oracle DB asenkron havuzu, tüm modülleri kapsayan dosya atıf tablosu ve minimal çalıştırılabilir bot şablonu. |
| `web/docs/docs/1-baslangic/hakkinda.mdx` | Yenilendi | Oracle Autonomous DB Thin Mode seçilme gerekçesi, `_translate_query` dinamik SQL çeviricisi, MERGE INTO yapısı, asenkron havuz yönetim kodu ve `<DiscordEmbed>` mimari durumu. |
| `web/docs/docs/1-baslangic/kurulum.mdx` | Yenilendi | Privileged Gateway Intents, `.env` değişkenleri, WSL & PM2 çalıştırma yönergeleri, `f.setup` paneli ve `<DiscordEmbed>` kurulum görünümü. |
| `web/docs/docs/1-baslangic/araclar-ve-istatistik.mdx` | **Yeni Eklendi** | `Commands/utils.py` modülü: `f.ping` WebSocket gecikmesi, `f.about` ile `psutil` üzerinden PM2 süreçlerinin (Kumiho-Bot, Kumiho-API, Kumiho-Dashboard) asenkron CPU/RAM izlenmesi, `f.userinfo`, `f.avatar`, `<DiscordEmbed>` önizlemeleri ve bağımsız donanım takip Cog'u. |
| `web/docs/docs/2-yonetim/genel.mdx` | MDX'e Çevrildi | 6 aşamalı `can_moderate` hiyerarşi algoritması, çift katmanlı loglama (Discord Embed + Web Dashboard Timeline), `<DiscordEmbed>` mod log kartı ve güvenli moderasyon Cog'u. |
| `web/docs/docs/2-yonetim/ayarlar.mdx` | Yenilendi | `f.setup` modülü, `make_callback` çift yönlü senkron şalter algoritması, `quick_setup` kategori/kanal kurulumu, `<DiscordEmbed>` ve dinamik butonlu ayar Cog'u. |
| `web/docs/docs/2-yonetim/moderasyon.mdx` | Yenilendi | `ban`, `unban`, `timeout`, `warn`, `warns`, `clearwarn`, filtreli `purge` motoru, her ceza türü için `<DiscordEmbed>` görsel kartları ve bağımsız temizleme Cog'u. |
| `web/docs/docs/2-yonetim/automod.mdx` | Yeni Eklendi | 4 saniyelik kayan zaman penceresi (sliding window) antispam algoritması, `cleanup_spam_history` bellek temizleyicisi, regex antilink/invite filtreleri, `<DiscordEmbed>` ihlal uyarıları ve bağımsız antispam Cog'u. |
| `web/docs/docs/2-yonetim/rol-senkronizasyonu.mdx` | **Yeni Eklendi** | `Commands/role_sync.py` modülü: `f.sync_roles`, `db_log_settings` tablosundan `mod_role_on` şalter denetimi, `users_cache` ve `roles_cache` Oracle DB önbelleklemesi, `<DiscordEmbed>` senkronizasyon kartı ve bağımsız rol önbellek Cog'u. |
| `web/docs/docs/3-ekonomi/temel.mdx` | Yenilendi | Oracle DB atomik cüzdan/banka transfer sorguları, `f.balance`, `f.deposit`, `f.withdraw`, özel unvan perki, `<DiscordEmbed>` cüzdan/banka kartları, etkileşimli `<BotSimulator>` ve atomik banka Cog'u. |
| `web/docs/docs/3-ekonomi/2-kazanc.mdx` | Yenilendi | `f.daily`, `f.work` maaş ve eşya boost (`lucky_gem` +%25, `bank_card` +%15) çarpanları, ağırlıklı toplayıcılık ganimet tabloları (`f.mine`, `f.fish`, `f.hunt`), `f.farm` çiftçilik yaşam döngüsü, `<DiscordEmbed>` kazanç kartları ve ganimet Cog'u. |
| `web/docs/docs/3-ekonomi/3-harcama.mdx` | Yenilendi | Market kataloğu, tekil eşya (`NON_STACKABLE`) denetimi, satın alma doğrulama adımları, soygun önleyici `padlock` kalkanı, `<DiscordEmbed>` market/envanter kartları ve market Cog'u. |
| `web/docs/docs/3-ekonomi/4-sans-oyunlari.mdx` | Yenilendi | `slots` sembol ağırlıkları ve `clover` +%10 kazanç boostu, `blackjack` esnek As (11/1) indirgeme algoritması ve krupiye yapay zekası, `rob` kalkan ve ceza algoritması, `<DiscordEmbed>` jackpot/zafer kartları ve çalışan slot makinesi Cog'u. |
| `web/docs/docs/4-seviye/genel.mdx` | MDX'e Çevrildi | Kuadratik Seviye Formülü ($100 \times \text{level}^2 + 100$), Seviye Hedefleri (Goals), Rol Çarpanları / XP Boost kümülatif çarpımı, 60s anti-spam bekleme süresi, ses aktivitesi uygunluk (`is_eligible`) denetimi, `<DiscordEmbed>` seviye atlama tebriği ve seviye sistemi Cog'u. |
| `web/docs/docs/4-seviye/komutlar.mdx` | Yenilendi | `f.rank` Pillow görsel üretimi, `f.level rank_bg` web yükleme UUID tokeni ve GC temizlik sorgusu, `f.leaderboard` sayfalaması ve **"Beni Bul" (Find Me)** $O(1)$ sayfa atlama algoritması (`user_index // per_page`), `f.level multiplier` komutları, `<DiscordEmbed>` rank/boost kartları ve sayfalamalı liderlik Cog'u. |
| `web/docs/docs/5-ozel-sistemler/ozel-ses.mdx` | Yenilendi | Dinamik geçici ses odası 7 aşamalı yaşam döngüsü, kategori 50 kanal limiti güvencesi, 10 dakika / 2 isim değiştirme rate limit koruması (`_rename_history`), otomatik oda silinmesi, `<DiscordEmbed>` oda kontrol paneli ve geçici ses Cog'u. |
| `web/docs/docs/5-ozel-sistemler/destek.mdx` | Yenilendi | Ticket yaşam döngüsü, 3 aktif bilet sınırı, Base64 görselleri doğrudan gömen kalıcı HTML transkript motoru (`generate_html_transcript`), Hayalet Bilet Temizleyicisi (Ghost Cleaner), `<DiscordEmbed>` bilet panelleri ve modal bilet Cog'u. |
| `web/docs/docs/5-ozel-sistemler/formlar.mdx` | Yenilendi | 4 farklı form türü (Standart, Oto-Rol, Kayıt, İtiraf yayını), `ReasonModal` ile gerekçeli onay/red mekanizması, `<DiscordEmbed>` inceleme kartı ve çalışan başvuru Cog'u. |
| `web/docs/docs/5-ozel-sistemler/forum-kanallari.mdx` | **Yeni Eklendi** | `Commands/forums.py` modülü: `f.forum` kurulum menüsü (`ForumSetupView`), `f.forum_olustur` ile forum kanalı açma, `f.forum_mesaj` ile konu/thread başlatma, `<DiscordEmbed>` paneli ve bağımsız forum Cog'u. |
| `web/docs/docs/5-ozel-sistemler/cekilis-ve-oneriler.mdx` | Yeni Eklendi | 10 saniyelik görev döngülü çekiliş motoru (`@tasks.loop`), `parse_duration` süre ayrıştırıcısı, öneri oylama ve karar mekanizması, `<DiscordEmbed>` aktif çekiliş ve öneri kartları, bağımsız çekiliş Cog'u. |
| `web/docs/docs/6-eglence/etkilesim.mdx` | Yenilendi | Sosyal anime eylemleri, Nekos.best ve Otakugifs REST API entegrasyonu ve Giphy fallback'leri, `MemberSelectView` menüsü, `<DiscordEmbed>` etkileşim kartı ve reaksiyon Cog'u. |
| `web/docs/docs/6-eglence/oyunlar.mdx` | Yenilendi | 8ball yanıt havuzu, Taş-Kağıt-Makas kazanma matrisi, Trivia soru motoru, `<DiscordEmbed>` oyun kartları, etkileşimli `<BotSimulator>` ve mini oyunlar Cog'u. |
| `web/docs/docs/7-nsfw/genel.mdx` | MDX'e Çevrildi | Troll anti-NSFW felsefesi (`HORNY_DONKEY_QUOTES`), geliştiriciler için Discord ToS yaş sınırlı kanal kontrolü (`ctx.channel.is_nsfw()`), `<DiscordEmbed>` troll/güvenlik uyarıları ve güvenli yaş kapılı Cog örneği. |

---

## 3. Doğrulama ve Test Kaydı
- **JSX & MDX Etiket Dengesi Testi:** 22 MDX dosyasındaki tüm `<DiscordEmbed>` ve `<BotSimulator>` etiketleri Python ayrıştırıcı scripti ile denetlendi. Sıfır etiket dengesizliği (`Unbalanced tags: 0`) ve sıfır kullanılmayan import (`Unused imports: 0`) teyit edildi.
- **Yerel Markdown Bağlantı Doğrulaması:** 78 adet iç bağlantı taranarak 0 kırık bağlantı (`Broken local links: 0`) tespit edildi.
- **GitHub Link ve Satır Numarası Doğrulaması:** Dokümantasyondaki 111 adet GitHub kaynak kodu bağlantısı projedeki fiziksel dosyalar (`Commands/`, `core/`, `main.py`) ile çapraz eşleştirildi. Tüm dosya yolları ve satır sınırları (%100 başarıyla) doğrulandı.
