# Kullanıcı yüzey anlık görüntüsü

Bu dosya, botu ilk kez gören bir kullanıcının karşılaşacağı metinlerin tamamını içerir: yardım menüsü, adım adım tur, tüm komutlar, panel girişleri, örnek hata mesajları ve dil seçimi akışı. Örnek sunucu: kanallar #genel, #duyurular, #mod-log; roller Kurucu, Moderatör, Üye. Bot kullanıcı adı örneği: Kumiho. Aşağıdaki sayfalar sunucu kurucusu gözünden render edildi; komut listesinde herkesin görebileceği tüm komutlar yer alır.

## 1. Yardım menüsü

### Açılış paneli ve menü kontrolleri
**❓ Etkileşimli Yardım Merkezi ❓**
Hoş geldin! Kullanılabilir araç setlerini ve modülleri aşağıdaki seçim menüsünden rahatça gezebilirsin.

**Hızlı Gezinme:**
Bu menüyü istediğin zaman tamamen atlayabilirsin: `f.help [command]`

Komutlar üç yolla çalışır: `f.tur`, `/tur` veya `@Kumiho tur`.
**Kontroller:**
- Komutları görmek için bir kategori seç...
  - ⚙️ Yönetim ve Ayarlar — Yönetim ve Ayarlar kategorisinde 19 komut.
  - 🔨 Moderasyon — Moderasyon kategorisinde 33 komut.
  - 🛡️ Yetkilendirme — Yetkilendirme kategorisinde 5 komut.
  - 📊 Genel Araçlar — Genel Araçlar kategorisinde 17 komut.
  - 💰 Gelişim ve Ekonomi — Gelişim ve Ekonomi kategorisinde 18 komut.
  - 🔀 Otomasyon ve Akışlar — Otomasyon ve Akışlar kategorisinde 1 komut.
  - 📝 Başvuru ve Formlar — Başvuru ve Formlar kategorisinde 5 komut.
  - 🎮 Eğlence ve Araçlar — Eğlence ve Araçlar kategorisinde 39 komut.
  - 🎙️ Özel Ses Odaları — Özel Ses Odaları kategorisinde 1 komut.
  - 🎫 Destek ve İletişim — Destek ve İletişim kategorisinde 1 komut.
  - 📜 General — General kategorisinde 1 komut.
- ⬅️ Önceki [disabled]
- Sayfa 1/1 [disabled]
- ➡️ Sonraki [disabled]
- 🤖 Sunucuna Ekle (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
- 🌐 Web Panelini Aç (https://admin-foxy.duckdns.org)
### Kategori sayfaları
#### Yönetim ve Ayarlar — Sayfa 1
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.[botban|banbot] [target]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot] [target]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.db `: Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- `f.dblog [event_type] [user] [limit=10]`: db_event_logs son kayıtlarını listeler.
- `f.[ecoban|economyban] [target]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban] [target]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yönetim ve Ayarlar — Sayfa 2
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.forum `: Forum kanallarını oluşturur ve yönetir
- `f.[forum_create|forum_olustur|forumkur|createforum] <isim>`: Yeni bir forum kanalı oluşturur (prefix kısayolu).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>`: Forum kanalını siler (prefix kısayolu).
- `f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>`: Forum kanalında yeni gönderi açar (prefix kısayolu).
- `f.[forumpanel|forum_panel|forumpaneli] `: Forum silme panelini açar: kanal seç, adıyla onayla, sil.
- `f.[givemoney|ecogive|mint] [target] [amount]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yönetim ve Ayarlar — Sayfa 3
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.[language|dil] `: Dil panelini açar (yalnızca size görünür).
- `f.log `: Log sistemi kurulum panelini açar. Kanallar ve anahtarlar web panelinde de var.
- `f.owner `: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.setup `: Sunucu kurulum ve yönetim panelini açar. Birçok ayar web panelinde de var.
- `f.sync `: Slash komutlarını bu sunucuya senkronize eder.
- `f.[sync_roles|rol_senkronize|rolesync] `: Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yönetim ve Ayarlar — Sayfa 4
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.[takemoney|ecotake] [target] [amount]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 1
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.anti-nuke `: Anti-nuke panik kilidi: tehlikeli aksiyon patlamasında otomatik kilit, durum ve eşikler.
- `f.automod `: Otomatik moderasyon filtrelerini yönetir.
- `f.ban [user] [reason]`: Bir üyeyi sunucudan kalıcı olarak banlar
- `f.clearwarn <warn_id>`: `/kayit uyari-sil` için eski prefix takma adı (aynı işlev).
- `f.create_channel <channel_name>`: `/kanal olustur` için eski prefix takma adı (aynı işlev).
- `f.delete_channel <channel>`: `/kanal sil` için eski prefix takma adı (aynı işlev).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 2
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.joingate `: Yeni üyeleri katılımda denetler: hesap yaşı, avatar, isim desenleri ve ani artışlar.
- `f.kanal `: Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- `f.kayit `: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- `f.kick [user] [reason]`: Bir üyeyi sunucudan atar (kick)
- `f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]`: `/kayit liste` için eski prefix takma adı (aynı işlev).
- `f.[modpanel|mod_panel] `: Butonlu moderatör kontrol panelini açar
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 3
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.nuke [channel]`: Kanalı klonlayıp eski kanalı silerek sıfırlar
- `f.panic-lock `: Bu sunucuyu hemen panik kilitler (yalnızca sahibi).
- `f.panic-unlock `: Panik kilidini kaldırır (yalnızca sahibi).
- `f.purge [amount]`: Kanaldan belirtilen sayıda mesajı toplu olarak siler
- `f.restore `: Silinen rolleri, kategorileri ve kanalları anlık görüntüden yeniden oluşturur (yalnızca sahibi).
- `f.ses `: Ses kanali komutlarini yonetir (mute, deafen, move vb.)
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 4
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.[slowmode|yavasmod|slow] [seconds=0] [channel]`: Kanalın yavaş mod (slowmode) süresini ayarlar
- `f.snapshot `: Bu sunucunun yapısının kurtarma görüntüsünü saklar (yalnızca sahibi).
- `f.softban [user] [days=7] [reason]`: Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- `f.timeout [user] [minutes] [reason]`: Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- `f.unban <user_id> [reason]`: Banlı bir kullanıcının sunucu banını kaldırır
- `f.untimeout [user] [reason]`: Bir üyenin susturmasını (timeout) kaldırır
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 5
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.vdeafen <user> [reason]`: `/ses deafen` için eski prefix takma adı (aynı işlev).
- `f.vdisconnect <user> [reason]`: `/ses disconnect` için eski prefix takma adı (aynı işlev).
- `f.vmove <user> <channel> [reason]`: `/ses move` için eski prefix takma adı (aynı işlev).
- `f.vmute <user> [reason]`: `/ses mute` için eski prefix takma adı (aynı işlev).
- `f.vundeafen <user> [reason]`: `/ses undeafen` için eski prefix takma adı (aynı işlev).
- `f.vunmute <user> [reason]`: `/ses unmute` için eski prefix takma adı (aynı işlev).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 6
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.warn <user> [reason]`: Bir üyeye uyarı verir ve veritabanına kaydeder
- `f.[warns|warnlist] [user]`: `/kayit uyarilar` için eski prefix takma adı (aynı işlev).
- `f.whitelistpanel `: Beyaz liste alan adlarını panelden yönetir (buton/modal/select).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yetkilendirme — Sayfa 1
**🛡️ Yetkilendirme 🛡️**
**Yetkilendirme komutları.**

**Komut Listesi:**
- `f.[category-permissions|kategori-izinleri] `: Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- `f.[command-disable|komut-kapat] <komut_adi>`: Belirtilen komutu sunucu genelinde kapatır. (prefix)
- `f.[command-enable|komut-ac] <komut_adi>`: Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- `f.[panel-permission|panel-yetki] `: Web paneli erişim yetkilerini yönetin (prefix)
- `f.[yetki|permission] `: Komut ve panel yetkilerini yönetin
*Kesin argüman kuralları için f.help [command] kullan.*
#### Genel Araçlar — Sayfa 1
**📊 Genel Araçlar 📊**
**Genel Araçlar komutları.**

**Komut Listesi:**
- `f.[about|botinfo|stats] `: Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `f.analytics `: Community analytics and activity roles.
- `f.[avatar|pfp|profile picture] [member]`: Bir kullanıcının avatarını gösterir
- `f.banner [member]`: Bir kullanıcının profil banner görselini gösterir
- `f.[giveaway|gway|cekilis] `: Çekilişleri başlatır ve yönetir
- `f.[giveawaypanel|cekilispanel] `: Çekiliş başlatma panelini açar (buton -> form -> onay).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Genel Araçlar — Sayfa 2
**📊 Genel Araçlar 📊**
**Genel Araçlar komutları.**

**Komut Listesi:**
- `f.[oneripanel|suggestpanel] `: Bekleyen önerileri seçim menüsünden listeleyip onaylama, reddetme veya değerlendirme paneli açar.
- `f.owners `: Botun sahiplerini listeler
- `f.ozelkomut `: Statik yanıt tetikleyicileri tanımlar (yalnızca önek, asla slash komutu olmaz); ekle, sil ve liste ile yönet. Değişkenler: {user} (üye etiketi), {username} (görünen ad), {server} (sunucu adı), {channel} (kanal etiketi), {args} (tetikleyiciden sonra yazılanlar). Bilinmeyen yer tutucular aynen kalır.
- `f.panel `: Web paneli (dashboard) adresini gösterir.
- `f.ping `: Botun yanıt gecikmesini ölçer.
- `f.[poll|anket] [text]`: Düğmeyle oy kullanılan anket: soru | seçenek1 | seçenek2 (başta isteğe bağlı süre).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Genel Araçlar — Sayfa 3
**📊 Genel Araçlar 📊**
**Genel Araçlar komutları.**

**Komut Listesi:**
- `f.starboard `: Starboard settings (Manage Server).
- `f.[suggest|oneri] [text]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.
- `f.[tur|yardim-panel|rehber|baslangic] `: Yeni üyeler için butonlu hızlı yardım turunu açar.
- `f.[userinfo|ui|whois] [member]`: Bir kullanıcı hakkında ayrıntılı bilgi gösterir
- `f.voiceroles `: Sese bağlı roller: sabit bir ses kanalını bir role eşler; üyeler içerideyken rolü alır.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Gelişim ve Ekonomi — Sayfa 1
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi komutları.**

**Komut Listesi:**
- `f.[carpanpanel|multiplierpanel|carpan_panel] `: XP çarpanı kaldırma panelini açar (rol yazmak yerine Select).
- `f.daily `: Günlük ödülünüzü alır.
- `f.earn `: Küçük işler ve toplama ile coin kazanma komutları.
- `f.[econpanel|marketpanel|pazar] `: Butonlu ekonomi panelini açar (eşya al/sat).
- `f.farm `: Sanal tarlanızı yönetir.
- `f.gamble `: Yazı tura ile bahis oynar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Gelişim ve Ekonomi — Sayfa 2
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi komutları.**

**Komut Listesi:**
- `f.[inventory|inv] [kullanici]`: Envanterinizi gösterir.
- `f.invite `: Davet liderlik tablosunu ve davet sayınızı gösterir.
- `f.leaderboard `: XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- `f.level `: Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- `f.[market|shop|store] `: Ekonomi mağazasındaki eşyaları listeler.
- `f.[pay|give] [kullanici] [miktar]`: Başka bir üyeye para gönderir.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Gelişim ve Ekonomi — Sayfa 3
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi komutları.**

**Komut Listesi:**
- `f.perk `: Satın alınan ekonomik ayrıcalıkları yönetir.
- `f.rank [member]`: Bir üyenin seviye kartını gösterir.
- `f.rep [member]`: Reputation: give +rep to helpful members.
- `f.social `: Sosyal ekonomi komutları: soygun ve evlilik.
- `f.[wallet|balance|bal] [kullanici]`: Cüzdan ve banka bakiyesini gösterir.
- `f.work `: Çalışarak para kazanır.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Otomasyon ve Akışlar — Sayfa 1
**🔀 Otomasyon ve Akışlar 🔀**
**Otomasyon ve Akışlar komutları.**

**Komut Listesi:**
- `f.[akıs|akis|akış|flow|flows] [rest]`: Mantık akışları: olay -> koşul -> eylem otomasyonları. send_message metni için şablon değişkenleri: {user} {user.id} {user.name} {server.name} (her olay); {channel} (level_up, voice_join, voice_leave); {role} (yalnızca bu kuralın yapılandırılmış grant/revoke rolü); {level} (yalnızca level_up); {duration} (yalnızca voice_leave, dakika). Sağlanmayan değişkenler boş görünür; mesaj gönderimleri @everyone/@here veya herhangi bir rol/kullanıcıyı asla ping'lemez. Faz-3: message_created olayı ve content_exact=, content_prefix=, content_contains=, content_word= koşulları (bot sahibi anahtarı FLOW_CONTENT_TRIGGERS_ENABLED); zincirleme FLOW_CHAINING_ENABLED, invoke FLOW_INVOKE_ENABLED ile açılır. actor_is=<kullanıcı> yalnızca o kullanıcı için çalışır (kural başına en fazla 3). Boolean koşulları (tercih edilen yazım): alternatifleri group=any ile group=end arasına alın ve bir koşulu not_<key>= ile olumsuzlayın (NOT örneği: `f.akıs ekle <ad> | on=level_up | not_has_role=@Muted | action=send_message text=merhaba`); OR örneği: `f.akıs ekle <ad> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Rol`. Kabul edilen alternatif yazımlar: any_of=<koşul>;<koşul> (kısa yolu or=), !<key>=, lacks_role= (not_has_role= tercih edilir). min_level= (level_at_least) bir geçiş testidir, durum koşulu değildir: yalnızca eşik değerine ulaşıldığında ateşlenir (min_level=10 için 9->10), zaten eşikte veya üzerindeyken değil. Burst/ses süresi: msg_burst=<sayı>[/<pencere>] örn. msg_burst=20/3m (varsayılanlar count=20 window=180s; FLOW_BURST_CONDITIONS_ENABLED gerekir); voice_minutes_at_least=<dakika> (yalnızca voice_leave; FLOW_VOICE_TIME_CONDITIONS_ENABLED gerekir).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Başvuru ve Formlar — Sayfa 1
**📝 Başvuru ve Formlar 📝**
**Başvuru ve Formlar komutları.**

**Komut Listesi:**
- `f.[form|basvuru|app] `: Form sisteminin kurulum panelini açar.
- `f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`: Yeni bir özel form oluşturur (metin kısayolu)
- `f.[form_delete|form_sil] <form_id>`: Bir formu ve sorularını veritabanından siler (metin kısayolu)
- `f.[form_send_message|form_mesaji_gonder] <form_id>`: Form tetik mesajını bu kanala gönderir (metin kısayolu)
- `f.[formpanel|form_panel] `: Form silme panelini açar (Select ile seç, ID yazmadan).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 1
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.8ball [question]`: Sihirli 8 topuna soru sorar.
- `f.bite [member]`: Birini ısırır.
- `f.blush [member]`: Utanır.
- `f.boop [member]`: Birinin burnuna dokunur.
- `f.[cat|meow] `: Rastgele bir kedi fotoğrafı getirir.
- `f.[choose|choice] [choices]`: Botun seçenekler arasından seçmesini sağlar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 2
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.[coinflip|cf] `: Yazı tura atar.
- `f.cry [member]`: Ağlar.
- `f.cuddle [member]`: Birine sokulur.
- `f.dance [member]`: Dans eder.
- `f.[dog|woof] `: Rastgele bir köpek fotoğrafı getirir.
- `f.fact `: Rastgele ilginç bir bilgi verir.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 3
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.[funpanel|eglencepanel] `: Eğlence panelini açar: eylem+üye seçimi, 8-ball ve zar modalları.
- `f.highfive [member]`: Birine çak yapar.
- `f.[howaustic|howautistic] [user]`: Birinin otizm ölçümünü yapar.
- `f.howgay [user]`: Birinin 'gay' ölçümünü yapar.
- `f.hug [member]`: Birine sarılır.
- `f.iq [member]`: Birinin IQ'sunu ölçer.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 4
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.joke `: Rastgele bir şaka yapar.
- `f.kiss [member]`: Birini öper.
- `f.laugh [member]`: Güler.
- `f.lick [member]`: Birini yalar.
- `f.love [user] [user2]`: İki kullanıcı arasındaki sevgiyi ölçer.
- `f.meme `: Reddit'ten rastgele bir meme getirir.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 5
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.mock [message]`: Bir kullanıcının mesajıyla dalga geçer.
- `f.nsfw `: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- `f.pat [member]`: Birini okşar.
- `f.poke [member]`: Birini dürter.
- `f.punch [member]`: Birine yumruk atar.
- `f.quote [link]`: Yanıtlanan mesajı şık bir söz kartına dönüştürür.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 6
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.[rage|ragebait|rb] [member] [amount=5]`: Kullanıcıya ragebait puanı verir.
- `f.[roll|dice] [sides=6]`: Zar atar.
- `f.rps [choice]`: Taş-kağıt-makas oynar.
- `f.say [target] [message]`: Bota bir şey söyletir.
- `f.slap [member] [reason]`: Birine tokat atar.
- `f.tickle [member]`: Birini gıdıklar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 7
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.trivia `: Bilgi yarışması sorusu sorar.
- `f.wave [member]`: Birine el sallar.
- `f.yeet [member]`: Birini fırlatır.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Özel Ses Odaları — Sayfa 1
**🎙️ Özel Ses Odaları 🎙️**
**Özel Ses Odaları komutları.**

**Komut Listesi:**
- `f.[room-setup|oda|oda-kurulum] `: Özel ses odası sistemini kurar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Destek ve İletişim — Sayfa 1
**🎫 Destek ve İletişim 🎫**
**Destek ve İletişim komutları.**

**Komut Listesi:**
- `f.[ticket|bilet] `: Destek bileti kurulum panelini açar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### General — Sayfa 1
**📜 General 📜**
**General komutları.**

**Komut Listesi:**
- `f.[help|h] [command]`: Yardım panelini açar.
*Kesin argüman kuralları için f.help [command] kullan.*
### Kategori detay sayfaları
**📊 Genel Araçlar 📊**
*Kategori açıklaması belirtilmemiş.*
- `f.analytics `: Community analytics and activity roles.

**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.anti-nuke `: Anti-nuke panik kilidi: tehlikeli aksiyon patlamasında otomatik kilit, durum ve eşikler.
- `f.panic-lock `: Bu sunucuyu hemen panik kilitler (yalnızca sahibi).
- `f.panic-unlock `: Panik kilidini kaldırır (yalnızca sahibi).


**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod `: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel `: Beyaz liste alan adlarını panelden yönetir (buton/modal/select).

**⌨️ Genel Araçlar ⌨️**
*Kategori açıklaması belirtilmemiş.*
- `f.ozelkomut `: Statik yanıt tetikleyicileri tanımlar (yalnızca önek, asla slash komutu olmaz); ekle, sil ve liste ile yönet. Değişkenler: {user} (üye etiketi), {username} (görünen ad), {server} (sunucu adı), {channel} (kanal etiketi), {args} (tetikleyiciden sonra yazılanlar). Bilinmeyen yer tutucular aynen kalır.

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.db `: Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- `f.dblog [event_type] [user] [limit=10]`: db_event_logs son kayıtlarını listeler.

**💰 Gelişim ve Ekonomi 💰**
**Persistent economy game: wallet, bank, inventory, gambling, farm and perks.**
- `f.daily `: Günlük ödülünüzü alır.
- `f.earn `: Küçük işler ve toplama ile coin kazanma komutları.
- `f.[econpanel|marketpanel|pazar] `: Butonlu ekonomi panelini açar (eşya al/sat).
- `f.farm `: Sanal tarlanızı yönetir.
- `f.gamble `: Yazı tura ile bahis oynar.
- `f.[inventory|inv] [kullanici]`: Envanterinizi gösterir.
- `f.[market|shop|store] `: Ekonomi mağazasındaki eşyaları listeler.
- `f.[pay|give] [kullanici] [miktar]`: Başka bir üyeye para gönderir.
- `f.perk `: Satın alınan ekonomik ayrıcalıkları yönetir.
- `f.social `: Sosyal ekonomi komutları: soygun ve evlilik.
- `f.[wallet|balance|bal] [kullanici]`: Cüzdan ve banka bakiyesini gösterir.
- `f.work `: Çalışarak para kazanır.

**🔀 Otomasyon ve Akışlar 🔀**
**Logic flows: rule management commands and the live executor.**
- `f.[akıs|akis|akış|flow|flows] [rest]`: Mantık akışları: olay -> koşul -> eylem otomasyonları. send_message metni için şablon değişkenleri: {user} {user.id} {user.name} {server.name} (her olay); {channel} (level_up, voice_join, voice_leave); {role} (yalnızca bu kuralın yapılandırılmış grant/revoke rolü); {level} (yalnızca level_up); {duration} (yalnızca voice_leave, dakika). Sağlanmayan değişkenler boş görünür; mesaj gönderimleri @everyone/@here veya herhangi bir rol/kullanıcıyı asla ping'lemez. Faz-3: message_created olayı ve content_exact=, content_prefix=, content_contains=, content_word= koşulları (bot sahibi anahtarı FLOW_CONTENT_TRIGGERS_ENABLED); zincirleme FLOW_CHAINING_ENABLED, invoke FLOW_INVOKE_ENABLED ile açılır. actor_is=<kullanıcı> yalnızca o kullanıcı için çalışır (kural başına en fazla 3). Boolean koşulları (tercih edilen yazım): alternatifleri group=any ile group=end arasına alın ve bir koşulu not_<key>= ile olumsuzlayın (NOT örneği: `f.akıs ekle <ad> | on=level_up | not_has_role=@Muted | action=send_message text=merhaba`); OR örneği: `f.akıs ekle <ad> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Rol`. Kabul edilen alternatif yazımlar: any_of=<koşul>;<koşul> (kısa yolu or=), !<key>=, lacks_role= (not_has_role= tercih edilir). min_level= (level_at_least) bir geçiş testidir, durum koşulu değildir: yalnızca eşik değerine ulaşıldığında ateşlenir (min_level=10 için 9->10), zaten eşikte veya üzerindeyken değil. Burst/ses süresi: msg_burst=<sayı>[/<pencere>] örn. msg_burst=20/3m (varsayılanlar count=20 window=180s; FLOW_BURST_CONDITIONS_ENABLED gerekir); voice_minutes_at_least=<dakika> (yalnızca voice_leave; FLOW_VOICE_TIME_CONDITIONS_ENABLED gerekir).

**📝 Başvuru ve Formlar 📝**
*Kategori açıklaması belirtilmemiş.*
- `f.[form|basvuru|app] `: Form sisteminin kurulum panelini açar.
- `f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`: Yeni bir özel form oluşturur (metin kısayolu)
- `f.[form_delete|form_sil] <form_id>`: Bir formu ve sorularını veritabanından siler (metin kısayolu)
- `f.[form_send_message|form_mesaji_gonder] <form_id>`: Form tetik mesajını bu kanala gönderir (metin kısayolu)
- `f.[formpanel|form_panel] `: Form silme panelini açar (Select ile seç, ID yazmadan).

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.forum `: Forum kanallarını oluşturur ve yönetir
- `f.[forum_create|forum_olustur|forumkur|createforum] <isim>`: Yeni bir forum kanalı oluşturur (prefix kısayolu).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>`: Forum kanalını siler (prefix kısayolu).
- `f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>`: Forum kanalında yeni gönderi açar (prefix kısayolu).
- `f.[forumpanel|forum_panel|forumpaneli] `: Forum silme panelini açar: kanal seç, adıyla onayla, sil.

**🎮 Eğlence ve Araçlar 🎮**
*Kategori açıklaması belirtilmemiş.*
- `f.8ball [question]`: Sihirli 8 topuna soru sorar.
- `f.bite [member]`: Birini ısırır.
- `f.blush [member]`: Utanır.
- `f.boop [member]`: Birinin burnuna dokunur.
- `f.[cat|meow] `: Rastgele bir kedi fotoğrafı getirir.
- `f.[choose|choice] [choices]`: Botun seçenekler arasından seçmesini sağlar.
- `f.[coinflip|cf] `: Yazı tura atar.
- `f.cry [member]`: Ağlar.
- `f.cuddle [member]`: Birine sokulur.
- `f.dance [member]`: Dans eder.
- `f.[dog|woof] `: Rastgele bir köpek fotoğrafı getirir.
- `f.fact `: Rastgele ilginç bir bilgi verir.
- `f.[funpanel|eglencepanel] `: Eğlence panelini açar: eylem+üye seçimi, 8-ball ve zar modalları.
- `f.highfive [member]`: Birine çak yapar.
- `f.[howaustic|howautistic] [user]`: Birinin otizm ölçümünü yapar.
- `f.howgay [user]`: Birinin 'gay' ölçümünü yapar.
- `f.hug [member]`: Birine sarılır.
- `f.iq [member]`: Birinin IQ'sunu ölçer.
- `f.joke `: Rastgele bir şaka yapar.
- `f.kiss [member]`: Birini öper.
- `f.laugh [member]`: Güler.
- `f.lick [member]`: Birini yalar.
- `f.love [user] [user2]`: İki kullanıcı arasındaki sevgiyi ölçer.
- `f.meme `: Reddit'ten rastgele bir meme getirir.
- `f.mock [message]`: Bir kullanıcının mesajıyla dalga geçer.
- `f.pat [member]`: Birini okşar.
- `f.poke [member]`: Birini dürter.
- `f.punch [member]`: Birine yumruk atar.
- `f.quote [link]`: Yanıtlanan mesajı şık bir söz kartına dönüştürür.
- `f.[rage|ragebait|rb] [member] [amount=5]`: Kullanıcıya ragebait puanı verir.
- `f.[roll|dice] [sides=6]`: Zar atar.
- `f.rps [choice]`: Taş-kağıt-makas oynar.
- `f.say [target] [message]`: Bota bir şey söyletir.
- `f.slap [member] [reason]`: Birine tokat atar.
- `f.tickle [member]`: Birini gıdıklar.
- `f.trivia `: Bilgi yarışması sorusu sorar.
- `f.wave [member]`: Birine el sallar.
- `f.yeet [member]`: Birini fırlatır.

**🎉 Genel Araçlar 🎉**
*Kategori açıklaması belirtilmemiş.*
- `f.[giveaway|gway|cekilis] `: Çekilişleri başlatır ve yönetir
- `f.[giveawaypanel|cekilispanel] `: Çekiliş başlatma panelini açar (buton -> form -> onay).


**⭐ Gelişim ve Ekonomi ⭐**
**Invite leaderboard and invite achievement role rewards.**
- `f.invite `: Davet liderlik tablosunu ve davet sayınızı gösterir.

**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.joingate `: Yeni üyeleri katılımda denetler: hesap yaşı, avatar, isim desenleri ve ani artışlar.

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[language|dil] `: Dil panelini açar (yalnızca size görünür).

**⭐ Gelişim ve Ekonomi ⭐**
*Kategori açıklaması belirtilmemiş.*
- `f.[carpanpanel|multiplierpanel|carpan_panel] `: XP çarpanı kaldırma panelini açar (rol yazmak yerine Select).
- `f.leaderboard `: XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- `f.level `: Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- `f.rank [member]`: Bir üyenin seviye kartını gösterir.



**🔨 Moderasyon 🔨**
**Server moderation commands. Every action is logged to the database.**
- `f.ban [user] [reason]`: Bir üyeyi sunucudan kalıcı olarak banlar
- `f.clearwarn <warn_id>`: `/kayit uyari-sil` için eski prefix takma adı (aynı işlev).
- `f.create_channel <channel_name>`: `/kanal olustur` için eski prefix takma adı (aynı işlev).
- `f.delete_channel <channel>`: `/kanal sil` için eski prefix takma adı (aynı işlev).
- `f.kanal `: Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- `f.kayit `: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- `f.kick [user] [reason]`: Bir üyeyi sunucudan atar (kick)
- `f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]`: `/kayit liste` için eski prefix takma adı (aynı işlev).
- `f.[modpanel|mod_panel] `: Butonlu moderatör kontrol panelini açar
- `f.nuke [channel]`: Kanalı klonlayıp eski kanalı silerek sıfırlar
- `f.purge [amount]`: Kanaldan belirtilen sayıda mesajı toplu olarak siler
- `f.ses `: Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- `f.[slowmode|yavasmod|slow] [seconds=0] [channel]`: Kanalın yavaş mod (slowmode) süresini ayarlar
- `f.softban [user] [days=7] [reason]`: Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- `f.timeout [user] [minutes] [reason]`: Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- `f.unban <user_id> [reason]`: Banlı bir kullanıcının sunucu banını kaldırır
- `f.untimeout [user] [reason]`: Bir üyenin susturmasını (timeout) kaldırır
- `f.vdeafen <user> [reason]`: `/ses deafen` için eski prefix takma adı (aynı işlev).
- `f.vdisconnect <user> [reason]`: `/ses disconnect` için eski prefix takma adı (aynı işlev).
- `f.vmove <user> <channel> [reason]`: `/ses move` için eski prefix takma adı (aynı işlev).
- `f.vmute <user> [reason]`: `/ses mute` için eski prefix takma adı (aynı işlev).
- `f.vundeafen <user> [reason]`: `/ses undeafen` için eski prefix takma adı (aynı işlev).
- `f.vunmute <user> [reason]`: `/ses unmute` için eski prefix takma adı (aynı işlev).
- `f.warn <user> [reason]`: Bir üyeye uyarı verir ve veritabanına kaydeder
- `f.[warns|warnlist] [user]`: `/kayit uyarilar` için eski prefix takma adı (aynı işlev).


**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw `: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir


**🧭 Genel Araçlar 🧭**
**Button help tour (f.tur / /tur).**
- `f.panel `: Web paneli (dashboard) adresini gösterir.
- `f.[tur|yardim-panel|rehber|baslangic] `: Yeni üyeler için butonlu hızlı yardım turunu açar.


**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot] [target]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot] [target]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban] [target]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban] [target]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint] [target] [amount]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner `: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync `: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake] [target] [amount]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).

**🛡️ Yetkilendirme 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.[category-permissions|kategori-izinleri] `: Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- `f.[command-disable|komut-kapat] <komut_adi>`: Belirtilen komutu sunucu genelinde kapatır. (prefix)
- `f.[command-enable|komut-ac] <komut_adi>`: Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- `f.[panel-permission|panel-yetki] `: Web paneli erişim yetkilerini yönetin (prefix)
- `f.[yetki|permission] `: Komut ve panel yetkilerini yönetin

**📊 Genel Araçlar 📊**
*Kategori açıklaması belirtilmemiş.*
- `f.[poll|anket] [text]`: Düğmeyle oy kullanılan anket: soru | seçenek1 | seçenek2 (başta isteğe bağlı süre).

**🎙️ Özel Ses Odaları 🎙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[room-setup|oda|oda-kurulum] `: Özel ses odası sistemini kurar.

**🏅 Gelişim ve Ekonomi 🏅**
*Kategori açıklaması belirtilmemiş.*
- `f.rep [member]`: Reputation: give +rep to helpful members.


**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[sync_roles|rol_senkronize|rolesync] `: Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).


**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.restore `: Silinen rolleri, kategorileri ve kanalları anlık görüntüden yeniden oluşturur (yalnızca sahibi).
- `f.snapshot `: Bu sunucunun yapısının kurtarma görüntüsünü saklar (yalnızca sahibi).

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.log `: Log sistemi kurulum panelini açar. Kanallar ve anahtarlar web panelinde de var.

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.setup `: Sunucu kurulum ve yönetim panelini açar. Birçok ayar web panelinde de var.

**⭐ Genel Araçlar ⭐**
*Kategori açıklaması belirtilmemiş.*
- `f.starboard `: Starboard settings (Manage Server).

**💡 Genel Araçlar 💡**
*Kategori açıklaması belirtilmemiş.*
- `f.[oneripanel|suggestpanel] `: Bekleyen önerileri seçim menüsünden listeleyip onaylama, reddetme veya değerlendirme paneli açar.
- `f.[suggest|oneri] [text]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.

**🎫 Destek ve İletişim 🎫**
*Kategori açıklaması belirtilmemiş.*
- `f.[ticket|bilet] `: Destek bileti kurulum panelini açar.

**🔧 Genel Araçlar 🔧**
*Kategori açıklaması belirtilmemiş.*
- `f.[about|botinfo|stats] `: Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `f.[avatar|pfp|profile picture] [member]`: Bir kullanıcının avatarını gösterir
- `f.banner [member]`: Bir kullanıcının profil banner görselini gösterir
- `f.owners `: Botun sahiplerini listeler
- `f.ping `: Botun yanıt gecikmesini ölçer.
- `f.[userinfo|ui|whois] [member]`: Bir kullanıcı hakkında ayrıntılı bilgi gösterir


**🎧 Genel Araçlar 🎧**
*Kategori açıklaması belirtilmemiş.*
- `f.voiceroles `: Sese bağlı roller: sabit bir ses kanalını bir role eşler; üyeler içerideyken rolü alır.

### Grup sayfaları
#### `f.akıs`
**🔀 AKIS 🔀**
Mantık akışları: olay -> koşul -> eylem otomasyonları. send_message metni için şablon değişkenleri: {user} {user.id} {user.name} {server.name} (her olay); {channel} (level_up, voice_join, voice_leave); {role} (yalnızca bu kuralın yapılandırılmış grant/revoke rolü); {level} (yalnızca level_up); {duration} (yalnızca voice_leave, dakika). Sağlanmayan değişkenler boş görünür; mesaj gönderimleri @everyone/@here veya herhangi bir rol/kullanıcıyı asla ping'lemez. Faz-3: message_created olayı ve content_exact=, content_prefix=, content_contains=, content_word= koşulları (bot sahibi anahtarı FLOW_CONTENT_TRIGGERS_ENABLED); zincirleme FLOW_CHAINING_ENABLED, invoke FLOW_INVOKE_ENABLED ile açılır. actor_is=<kullanıcı> yalnızca o kullanıcı için çalışır (kural başına en fazla 3). Boolean koşulları (tercih edilen yazım): alternatifleri group=any ile group=end arasına alın ve bir koşulu not_<key>= ile olumsuzlayın (NOT örneği: `f.akıs ekle <ad> | on=level_up | not_has_role=@Muted | action=send_message text=merhaba`); OR örneği: `f.akıs ekle <ad> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Rol`. Kabul edilen alternatif yazımlar: any_of=<koşul>;<koşul> (kısa yolu or=), !<key>=, lacks_role= (not_has_role= tercih edilir). min_level= (level_at_least) bir geçiş testidir, durum koşulu değildir: yalnızca eşik değerine ulaşıldığında ateşlenir (min_level=10 için 9->10), zaten eşikte veya üzerindeyken değil. Burst/ses süresi: msg_burst=<sayı>[/<pencere>] örn. msg_burst=20/3m (varsayılanlar count=20 window=180s; FLOW_BURST_CONDITIONS_ENABLED gerekir); voice_minutes_at_least=<dakika> (yalnızca voice_leave; FLOW_VOICE_TIME_CONDITIONS_ENABLED gerekir).
- Grup Temel İmzası: ```json
f.[akıs|akis|akış|flow|flows] [rest]```
- Kullanılabilir Alt Komutlar: `akıs disable` - Bir akış kuralını devre dışı bırakır (korunur, asla ateşlenmez).
`akıs ekle` - Taslak kural oluşturur: f.akıs ekle <ad> | on=... | action=...
`akıs enable` - Test edilmiş kuralı etkinleştirir (anlık tavan + grafik yeniden denetimi).
`akıs invoke` - Per-guild invoke_command grants: grant / list / revoke.
`akıs istatistik` - Kural başına sayaçları gösterir: f.akıs istatistik [kural].
`akıs liste` - Bu sunucudaki akış kurallarını listeler.
`akıs sil` - Bir akış kuralını adıyla siler.
`akıs son` - Son akış çalıştırmalarını gösterir: f.akıs son [N] [kural].
`akıs templates` - List the preset templates usable via ``ekle ... from=...``.
`akıs test` - Bir kuralı sahte olayla dener (Discord'da değişiklik yapmaz).

- Kısayol Takma Adları: `akis` `akış` `flow` `flows`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.analytics`
**📊 ANALYTICS 📊**
Show the busiest channels. Usage: `{prefix}analytics`
- Grup Temel İmzası: ```json
f.analytics ```
- Kullanılabilir Alt Komutlar: `analytics activity` - Show the activity-role configuration.
`analytics activity-clear` - Clear the activity-role configuration.
`analytics activity-disable` - Turn activity roles off.
`analytics activity-enable` - Turn activity roles on.
`analytics activity-set-active` - Set the active-member role and window.
`analytics activity-set-inactive` - Set the inactive-member role and window.
`analytics activity-sync` - Reconcile activity roles now.
`analytics channels` - Show the busiest channels by message count.
`analytics member` - Show one member's level, balance and channel split.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.anti-nuke`
**🛡️ ANTI-NUKE 🛡️**
Anti-nuke panik kilidi: tehlikeli aksiyon patlamasında otomatik kilit, durum ve eşikler.
- Grup Temel İmzası: ```json
f.anti-nuke ```
- Kullanılabilir Alt Komutlar: `anti-nuke disable` - Otomatik anti-nuke kilidini kapatır.
`anti-nuke enable` - Otomatik anti-nuke kilidini açar.
`anti-nuke mode` - Panik kilidinin ne yapacağını seçer (aksiyon durdur veya Yönetici yetkisini geri al).
`anti-nuke status` - Bu sunucunun anti-nuke panik kilidi ayarlarını gösterir.
`anti-nuke thresholds` - Tespit penceresi ve aksiyon bazlı eşikleri ayarlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.automod`
**🛡️ AUTOMOD 🛡️**
Otomatik moderasyon filtrelerini yönetir.
- Grup Temel İmzası: ```json
f.automod ```
- Kullanılabilir Alt Komutlar: `automod anticaps` - Büyük harf filtresini açar veya kapatır.
`automod antiduplicate` - Tekrar mesaj filtresini açar veya kapatır.
`automod antilink` - Anti-link filtresini açar veya kapatır.
`automod antimention` - Bahsetme sınırı filtresini açar veya kapatır.
`automod antiprofanity` - Küfür filtresini açar veya kapatır.
`automod antispam` - Anti-spam filtresini açar veya kapatır.
`automod antizalgo` - Zalgo (bozuk karakter) filtresini açar veya kapatır.
`automod exemptchannel` - Exempts (or un-exempts) a channel from one filter.
`automod exemptrole` - Exempts (or un-exempts) a role from one filter.
`automod ladder` - AutoMod ceza merdiveni tablosunu gösterir.
`automod punishment` - Bir AutoMod filtresinin cezasını ayarlar veya gösterir.
`automod whitelist` - Bağlantı beyaz listesini yönetir.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.ban`
**🔨 BAN 🔨**
Bir üyeyi sunucudan kalıcı olarak banlar
- Grup Temel İmzası: ```json
f.ban [user] [reason]```
- Kullanılabilir Alt Komutlar: `ban ban` - Bir üyeyi sunucudan kalıcı olarak banlar
`ban softban` - Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
`ban unban` - Banlı bir kullanıcının sunucu banını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- Grup Temel İmzası: ```json
f.[category-permissions|kategori-izinleri] ```
- Kullanılabilir Alt Komutlar: `category-permissions set-role` - Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
`category-permissions sync` - Kategorinin izin overwrite'larını kategoriye ve altındaki tüm kanallara kopyalar.

- Kısayol Takma Adları: `kategori-izinleri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db`
**⚙️ DB ⚙️**
Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- Grup Temel İmzası: ```json
f.db ```
- Kullanılabilir Alt Komutlar: `db app` - Veritabanı kaydı için başvuru logları şalterlerini aç/kapat (alt komutlar: accept/create/reject).
`db invite` - Veritabanı kaydı için davet logları şalterlerini aç/kapat (alt komutlar: create/use).
`db mod` - Veritabanı kaydı için moderasyon logları şalterlerini aç/kapat (alt komutlar: channel/msg/role).
`db role` - Veritabanı kaydı için rol logları şalterlerini aç/kapat (alt komutlar: add/remove).
`db server` - Veritabanı kaydı için sunucu logları şalterlerini aç/kapat (alt komutlar: emoji/perm/role/update).
`db text` - Veritabanı kaydı için mesaj logları şalterlerini aç/kapat (alt komutlar: delete/edit).
`db ticket` - Veritabanı kaydı için ticket logları şalterlerini aç/kapat (alt komutlar: close/create).
`db voice` - Veritabanı kaydı için ses logları şalterlerini aç/kapat (alt komutlar: join/stream/switch).
`db warn` - Veritabanı kaydı için uyarı logları şalterlerini aç/kapat (alt komutlar: add/remove).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.earn`
**💰 EARN 💰**
Küçük işler ve toplama ile coin kazanma komutları.
- Grup Temel İmzası: ```json
f.earn ```
- Kullanılabilir Alt Komutlar: `earn beg` - Dilenerek az miktarda para kazanır.
`earn crime` - Yüksek riskli bir suç işleyerek para kazanır.
`earn fish` - Balık tutarak envantere ürün ekler.
`earn hunt` - Avlanarak envantere ürün ekler.
`earn mine` - Madencilik yaparak envantere maden ekler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.farm`
**💰 FARM 💰**
Sanal tarlanızı yönetir.
- Grup Temel İmzası: ```json
f.farm ```
- Kullanılabilir Alt Komutlar: `farm harvest` - Olgunlaşmış ürünleri hasat eder.
`farm plant` - Çiftliğine tohum eker.
`farm status` - Çiftlik durumunu gösterir.
`farm water` - Çiftliğini sular.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.form`
**📝 FORM 📝**
Form sisteminin kurulum panelini açar.
- Grup Temel İmzası: ```json
f.[form|basvuru|app] ```
- Kullanılabilir Alt Komutlar: `form mesaj` - Form tetik mesajını bu kanala gönderir
`form olustur` - Yeni bir özel form oluşturur (kayıt, rol başvurusu veya itiraf formu).
`form sablon` - Installs the ready-made appeal form (case number, reason, evidence questions).
`form sil` - Bir formu ve sorularını veritabanından siler

- Kısayol Takma Adları: `basvuru` `app`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Forum kanallarını oluşturur ve yönetir
- Grup Temel İmzası: ```json
f.forum ```
- Kullanılabilir Alt Komutlar: `forum create` - Yeni bir forum kanalı oluşturur.
`forum delete` - Forum kanalını siler.
`forum post` - Forum kanalında yeni gönderi açar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.gamble`
**💰 GAMBLE 💰**
Yazı tura ile bahis oynar.
- Grup Temel İmzası: ```json
f.gamble ```
- Kullanılabilir Alt Komutlar: `gamble blackjack` - Blackjack oynar.
`gamble gamble` - Yazı tura ile bahis oynar.
`gamble highlow` - Yüksek-düşük kart oyunu oynar.
`gamble roulette` - Rulet oynar.
`gamble scratch` - Kazı kazan kartı açar.
`gamble slots` - Slot makinesinde bahis oynar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Çekilişleri başlatır ve yönetir
- Grup Temel İmzası: ```json
f.[giveaway|gway|cekilis] ```
- Kullanılabilir Alt Komutlar: `giveaway edit` - Edits an active giveaway before it ends.
`giveaway end` - Ends an active giveaway early.
`giveaway list` - Bu sunucudaki aktif çekilişleri listeler.
`giveaway reroll` - Bitmiş bir çekiliş için yeniden kazanan seçer
`giveaway start` - Aktif kanalda çekiliş başlatır.

- Kısayol Takma Adları: `gway` `cekilis`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.inventory`
**💰 INVENTORY 💰**
Envanterinizi gösterir.
- Grup Temel İmzası: ```json
f.[inventory|inv] [kullanici]```
- Kullanılabilir Alt Komutlar: `inventory use` - Envanterdeki kullanılabilir öğeyi kullanır.

- Kısayol Takma Adları: `inv`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.invite`
**⭐ INVITE ⭐**
Davet liderlik tablosunu ve davet sayınızı gösterir.
- Grup Temel İmzası: ```json
f.invite ```
- Kullanılabilir Alt Komutlar: `invite count` - Bir üyenin geçerli davet sayısını gösterir.
`invite leaderboard` - En çok üyeyi kimin davet ettiğini gösterir.
`invite reward_add` - Bir davet eşiğinde başarı rol ödülü tanımlar.
`invite reward_list` - Davet başarı rol ödüllerini listeler.
`invite reward_remove` - Bir davet başarı rol ödülünü kaldırır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.joingate`
**🛡️ JOINGATE 🛡️**
Yeni üyeleri katılımda denetler: hesap yaşı, avatar, isim desenleri ve ani artışlar.
- Grup Temel İmzası: ```json
f.joingate ```
- Kullanılabilir Alt Komutlar: `joingate action` - Engellenen katılımların bekletilip bekletilmeyeceğini ya da atılacağını seçer.
`joingate age` - Katılımlar için en küçük hesap yaşını ayarlar.
`joingate avatar` - Varsayılan avatar filtresini açar ya da kapatır.
`joingate disable` - Bu sunucu için katılım kapısını kapatır.
`joingate enable` - Bu sunucu için katılım kapısını açar.
`joingate holdrole` - Bekletilen üyelere verilen karantina rolünü ayarlar.
`joingate holds` - Katılım kapısı tarafından bekletilen üyeleri listeler.
`joingate pattern` - Engellenen isim desenlerini ekler, kaldırır ya da listeler.
`joingate release` - Bekletilen bir üyeyi katılım kapısından serbest bırakır.
`joingate spike` - Ani artış korumasını açar ya da kapatır ve ayarlar.
`joingate status` - Geçerli katılım kapısı ayarlarını gösterir.
`joingate verify` - Yeni üyelerin kapı kanalında bir doğrulama butonuna basmasını sağlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.kanal`
**🔨 KANAL 🔨**
Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- Grup Temel İmzası: ```json
f.kanal ```
- Kullanılabilir Alt Komutlar: `kanal nuke` - Kanalı klonlayıp eski kanalı silerek sıfırlar
`kanal olustur` - Sunucuda yeni bir metin kanalı oluşturur
`kanal sil` - Belirtilen metin kanalını kalıcı olarak siler
`kanal slowmode` - Kanalın yavaş mod (slowmode) süresini ayarlar

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- Grup Temel İmzası: ```json
f.kayit ```
- Kullanılabilir Alt Komutlar: `kayit liste` - Sunucunun moderasyon işlem geçmişini listeler.
`kayit uyari-sil` - Tek bir uyarı kaydını sistemden siler
`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- Grup Temel İmzası: ```json
f.leaderboard ```
- Kullanılabilir Alt Komutlar: `leaderboard voice` - Ses süresi liderlik tablosunu gösterir.
`leaderboard xp` - XP liderlik tablosunu gösterir.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.level`
**⭐ LEVEL ⭐**
Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- Grup Temel İmzası: ```json
f.level ```
- Kullanılabilir Alt Komutlar: `level add` - Bir üyeye manuel XP ekler.
`level channel_remove` - Seviye atlama duyurularını kapatır.
`level channel_set` - Seviye atlama duyuruları için kanal ayarlar.
`level ignore_add` - Bir kanalı XP kazanımından muaf tutar.
`level ignore_remove` - Bir kanalın XP muafiyetini kaldırır.
`level multiplier_add` - Bir role XP çarpanı ekler.
`level multiplier_list` - Tanımlı XP çarpanlarını listeler.
`level multiplier_remove` - Bir rolün XP çarpanını kaldırır.
`level rank_bg` - Rank kartı arka planını web üzerinden değiştirmek için geçici bağlantı oluşturur.
`level rank_color` - Rank kartı tema rengini değiştirir.
`level remove` - Bir üyeden manuel XP siler.
`level reward_add` - Bir seviye için rol ödülü tanımlar.
`level reward_list` - Tanımlı seviye rol ödüllerini listeler.
`level reward_remove` - Bir seviyenin rol ödülünü kaldırır.
`level xp_rate_set` - Sunucunun mesaj başına XP aralığını ayarlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log`
**⚙️ LOG ⚙️**
Log sistemi kurulum panelini açar. Kanallar ve anahtarlar web panelinde de var.
- Grup Temel İmzası: ```json
f.log ```
- Kullanılabilir Alt Komutlar: `log app` - Başvuru logları şalterlerini aç/kapat (alt komutlar: accept/create/reject).
`log invite` - Davet logları şalterlerini aç/kapat (alt komutlar: create/use).
`log mod` - Moderasyon logları şalterlerini aç/kapat (alt komutlar: channel/msg/role).
`log oda` - Oda logları şalterlerini aç/kapat (alt komutlar: create/delete/update).
`log role` - Rol logları şalterlerini aç/kapat (alt komutlar: add/remove).
`log server` - Sunucu logları şalterlerini aç/kapat (alt komutlar: emoji/perm/role/update).
`log set` - Bir log türü için kanal ayarlar (türler: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
`log text` - Mesaj logları şalterlerini aç/kapat (alt komutlar: delete/edit).
`log ticket` - Ticket logları şalterlerini aç/kapat (alt komutlar: close/create).
`log voice` - Ses logları şalterlerini aç/kapat (alt komutlar: camera/join/stream/switch).
`log warn` - Uyarı logları şalterlerini aç/kapat (alt komutlar: add/remove).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.market`
**💰 MARKET 💰**
Ekonomi mağazasındaki eşyaları listeler.
- Grup Temel İmzası: ```json
f.[market|shop|store] ```
- Kullanılabilir Alt Komutlar: `market buy` - Mağazadan bir eşya satın alır.
`market sell` - Envanterdeki bir eşyayı satar.

- Kısayol Takma Adları: `shop` `store`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.nsfw`
**🔞 NSFW 🔞**
18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Grup Temel İmzası: ```json
f.nsfw ```
- Kullanılabilir Alt Komutlar: `nsfw bdsm` - BDSM kategorisini ister (şaka yanıtı döner)
`nsfw feet` - Ayak kategorisini ister (şaka yanıtı döner)
`nsfw hentai` - Hentai kategorisini ister (şaka yanıtı döner)
`nsfw rule34` - Rule34 araması yapar (şaka yanıtı döner)

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.owner`
**⚙️ OWNER ⚙️**
Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- Grup Temel İmzası: ```json
f.owner ```
- Kullanılabilir Alt Komutlar: `owner ban` - Ekonomi veya bot sisteminde kullanıcıyı yasaklar/yasağı kaldırır.
`owner eco-give` - Bir kullanıcıya ekonomi bakiyesi ekler.
`owner eco-take` - Bir kullanıcıdan ekonomi bakiyesi düşer.
`owner intent-summary` - Faz 0'ın saydığı en çok kaçırılan amaçları gösterir (yalnızca sahipler).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.ozelkomut`
**⌨️ OZELKOMUT ⌨️**
Statik yanıt tetikleyicileri tanımlar (yalnızca önek, asla slash komutu olmaz); ekle, sil ve liste ile yönet. Değişkenler: {user} (üye etiketi), {username} (görünen ad), {server} (sunucu adı), {channel} (kanal etiketi), {args} (tetikleyiciden sonra yazılanlar). Bilinmeyen yer tutucular aynen kalır.
- Grup Temel İmzası: ```json
f.ozelkomut ```
- Kullanılabilir Alt Komutlar: `ozelkomut ekle` - Bir önek tetikleyici kelimesi için statik yanıt tanımlar.
`ozelkomut liste` - Bu sunucuda tanımlı statik yanıt tetikleyicilerini listeler.
`ozelkomut sil` - Bu sunucudaki statik yanıt tetikleyicisini siler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Web paneli erişim yetkilerini yönetin (prefix)
- Grup Temel İmzası: ```json
f.[panel-permission|panel-yetki] ```
- Kullanılabilir Alt Komutlar: `panel-permission add` - `/yetki panel-ekle` için İngilizce prefix takma adı (eski `f.panel-yetki ekle` de çalışır).
`panel-permission list` - `/yetki panel-liste` için İngilizce prefix takma adı (eski `f.panel-yetki listele` de çalışır).
`panel-permission remove` - `/yetki panel-sil` için İngilizce prefix takma adı (eski `f.panel-yetki sil` de çalışır).

- Kısayol Takma Adları: `panel-yetki`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.perk`
**💰 PERK 💰**
Satın alınan ekonomik ayrıcalıkları yönetir.
- Grup Temel İmzası: ```json
f.perk ```
- Kullanılabilir Alt Komutlar: `perk color` - En üst rolünün rengini değiştirir.
`perk title` - Bakiye başlığını özelleştirir.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.poll`
**📊 POLL 📊**
Düğmeyle oy kullanılan anket: soru | seçenek1 | seçenek2 (başta isteğe bağlı süre).
- Grup Temel İmzası: ```json
f.[poll|anket] [text]```
- Kullanılabilir Alt Komutlar: `poll end` - Aktif bir anketi erken bitirir veya iptal eder (açan kişi ya da yöneticiler).
`poll list` - Bu sunucudaki aktif anketleri listeler.

- Kısayol Takma Adları: `anket`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.rage`
**🎮 RAGE 🎮**
Kullanıcıya ragebait puanı verir.
- Grup Temel İmzası: ```json
f.[rage|ragebait|rb] [member] [amount=5]```
- Kullanılabilir Alt Komutlar: `rage add` - Kullanıcıya ragebait puanı ekler.
`rage list` - Yapılandırılmış öğeleri listeler.
`rage remove` - Kullanıcının ragebait puanını çıkarır.
`rage set` - Bir üyenin rage puanını belirtilen değere ayarlar.

- Kısayol Takma Adları: `ragebait` `rb`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.rep`
**🏅 REP 🏅**
Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`
- Grup Temel İmzası: ```json
f.rep [member]```
- Kullanılabilir Alt Komutlar: `rep count` - Show a member's rep total.
`rep leaderboard` - Show the rep leaderboard.
`rep reward_add` - Set a rep threshold role reward (Manage Server).
`rep reward_list` - List rep threshold role rewards (Manage Server).
`rep reward_remove` - Remove a rep threshold role reward (Manage Server).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.ses`
**🔨 SES 🔨**
Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- Grup Temel İmzası: ```json
f.ses ```
- Kullanılabilir Alt Komutlar: `ses deafen` - Bir üyeyi ses kanalında sağırlaştırır
`ses disconnect` - Bir üyeyi bulunduğu ses kanalından çıkarır
`ses move` - Bir üyeyi başka bir ses kanalına taşır
`ses mute` - Bir üyeyi ses kanalında susturur
`ses undeafen` - Bir üyenin ses kanalı sağırlaştırmasını kaldırır
`ses unmute` - Bir üyenin ses kanalı susturmasını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Sunucu kurulum ve yönetim panelini açar. Birçok ayar web panelinde de var.
- Grup Temel İmzası: ```json
f.setup ```
- Kullanılabilir Alt Komutlar: `setup sync-roles` - Kullanıcı rollerini veritabanıyla senkronize eder.
`setup welcome-card` - Web panelden alınan tek kullanımlık token ile karşılama/veda kartı arka planını yükler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.social`
**💰 SOCIAL 💰**
Sosyal ekonomi komutları: soygun ve evlilik.
- Grup Temel İmzası: ```json
f.social ```
- Kullanılabilir Alt Komutlar: `social divorce` - Evliliğinizi sonlandırır.
`social marry` - Bir üyeye evlenme teklifi eder.
`social rob` - Başka bir üyeyi soymaya çalışır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.starboard`
**⭐ STARBOARD ⭐**
Show the starboard settings. Usage: `{prefix}starboard`
- Grup Temel İmzası: ```json
f.starboard ```
- Kullanılabilir Alt Komutlar: `starboard channel` - Set the starboard channel.
`starboard disable` - Disable the starboard.
`starboard threshold` - Set the ⭐ threshold.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.suggest`
**💡 SUGGEST 💡**
Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.
- Grup Temel İmzası: ```json
f.[suggest|oneri] [text]```
- Kullanılabilir Alt Komutlar: `suggest approve` - Bir öneriyi onaylar.
`suggest channel` - Önerilerin gönderileceği kanalı ayarlar.
`suggest consider` - Bir öneriyi değerlendirmeye alır.
`suggest deny` - Bir öneriyi reddeder.
`suggest logchannel` - Öneri karar kayıt kanalını ayarlar
`suggest send` - Sunucuya yeni bir öneri gönderir.

- Kısayol Takma Adları: `oneri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.ticket`
**🎫 TICKET 🎫**
Destek bileti kurulum panelini açar.
- Grup Temel İmzası: ```json
f.[ticket|bilet] ```
- Kullanılabilir Alt Komutlar: `ticket add` - Bilete üye ekler.
`ticket autoclose` - Sets inactivity auto-close for open tickets (0 hours disables).
`ticket history` - Lists the most recently closed tickets from the archive.
`ticket preform` - Binds a forms-engine form as the ticket opening questions.
`ticket rating` - Enables or disables the closing satisfaction rating DM.
`ticket reminder` - Sets the stale-ticket reminder threshold in hours (0 disables).
`ticket remove` - Biletten üyeyi çıkarır.
`ticket setup` - Destek panelini (Ticket Aç butonlu mesajı) bu kanala gönderir

- Kısayol Takma Adları: `bilet`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- Grup Temel İmzası: ```json
f.timeout [user] [minutes] [reason]```
- Kullanılabilir Alt Komutlar: `timeout timeout` - Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
`timeout untimeout` - Bir üyenin susturmasını (timeout) kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.voiceroles`
**🎧 VOICEROLES 🎧**
Sese bağlı roller: sabit bir ses kanalını bir role eşler; üyeler içerideyken rolü alır.
- Grup Temel İmzası: ```json
f.voiceroles ```
- Kullanılabilir Alt Komutlar: `voiceroles add` - Bir ses kanalını, girişte verilen bir role eşler.
`voiceroles disable` - Bu sunucuda ses rollerini kapatır.
`voiceroles enable` - Bu sunucuda ses rollerini açar.
`voiceroles remove` - Bir kanal-rol eşlemesini kaldırır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.wallet`
**💰 WALLET 💰**
Cüzdan ve banka bakiyesini gösterir.
- Grup Temel İmzası: ```json
f.[wallet|balance|bal] [kullanici]```
- Kullanılabilir Alt Komutlar: `wallet cooldowns` - Ekonomi bekleme sürelerinizi gösterir.
`wallet deposit` - Parayı cüzdandan bankaya yatırır.
`wallet leaderboard` - Sunucunun en zengin üyelerini listeler.
`wallet profile` - Ekonomi profilinizi gösterir.
`wallet withdraw` - Parayı bankadan cüzdana çeker.

- Kısayol Takma Adları: `balance` `bal`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Komut ve panel yetkilerini yönetin
- Grup Temel İmzası: ```json
f.[yetki|permission] ```
- Kullanılabilir Alt Komutlar: `yetki komut-ac` - Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
`yetki komut-kapat` - Belirtilen komutu sunucu genelinde kapatır.
`yetki liste` - Sunucunun özel komut izinlerini listeler.
`yetki panel-ekle` - Belirli bir role veya üyeye web paneli yetkisi tanımlar (bot komut yetkisi değildir; komutlar için rol-ekle).
`yetki panel-liste` - Web panel yetkisi olan kişi ve rolleri listeler.
`yetki panel-sil` - Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
`yetki rol-ekle` - Bir role bot komutlarını kullanma yetkisi verir (web paneli yetkisi değildir; panel için panel-ekle)
`yetki rol-kaldir` - Bir komutun yetkisini belirli bir rolden alır

- Kısayol Takma Adları: `permission`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*


## 2. Tur: adım adım

### Yeni üyeye karşılama mesajı
**🎉 Example Community sunucusuna hoş geldin, alex!**
Ben **Kumiho** 🤖 Topluluğu yönetmek, eğlenmek ve seviye atlamak için buradayım.

👇 **Bir kategori seç** — sana uygun komutları göstereyim. Sonra **Örnekle Dene** butonuyla güvenli bir örneğe bakabilirsin.

🔒 Merak etme: butonlara bastığında verdiğim yanıtları **yalnızca sen** görürsün, kanala bir şey yazılmaz.

İpucu: her komut üç yolla çalışır — `f.tur`, `/tur` veya `@Kumiho tur`; hangisi kolaysa onu seç.

**İlk adımlar:** Bu turu istediğin an `/tur` ile tekrar açabilir, tüm komutları `f.help` ile görebilir ve botun dilini `/language` ile değiştirebilirsin. Davet butonuyla Kumiho'yu başka bir sunucuya da ekleyebilirsin.
*Yanıtlar yalnızca sana görünür • Kumiho Turu*
### Tur açılış paneli
**🧭 Kumiho'ya Hoş Geldin — Hızlı Tur**
Korkmana gerek yok: aşağıdaki butonlardan bir kategori seç, komutların ne işe yaradığını gör, sonra **Örnekle Dene** ile güvenli bir örneğe bak.

🔒 Bu paneldeki tüm yanıtlar **yalnızca sana** görünür (ephemeral). Yanlış butona bassan bile bir şey bozulmaz; istediğin an **↩️ Kategoriler** ile geri dönebilirsin.

Daha ayrıntılı liste istersen `f.help` komutu da duruyor.
*Yanıtlar yalnızca sana görünür • Kumiho Turu*
**Kontroller:**
- 🔧 Genel
- 🎮 Eğlence
- 💰 Ekonomi
- 📈 Seviye
- 🎫 Bilet
- 🛡️ Moderasyon
- 🤖 Sunucuna Ekle (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
- 🌐 Web Panelini Aç (https://admin-foxy.duckdns.org)
### Kategori adımı: 🔧
**🔧 Genel Komutları🔧**
Botun durumu ve kendi profilin hakkında güvenli bilgiler.
- `/ping`: Botun yanıt gecikmesi — zararsız, hemen dene.
- `/about`: Botun sürümü ve çalışma durumu.
- `/avatar`: Kendi avatarını büyütülmüş gör.
- `/userinfo`: Kendi katılım tarihin ve rollerın.
- `/owners`: Bot sahipleri kimler?
- `/oda-kurulum`: Yöneticiler özel ses odalarını bu komutla kurar; her üye sonrasında oda oluşturma ses kanalına girerek yalnızca sahibinin kullanabildiği bir kontrol paneline sahip kişisel bir oda alır.
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
- ➡️ Sonraki
- ↩️ Kategorilere Dön
### Örnekle dene adımı: 🔧
**▶️ Örnekle Dene: 🔧 Genel**
Şöyle yazabilirsin:
```
/ping
```
Bu örnek yalnızca sana botun gecikmesini gösterir; kimseye bir şey göndermez.
- 🏓 Bot gecikmesi (canlı): `42 ms`
- Durum: 🟢 Çevrimiçi
*Bu önizleme yalnızca sana görünür • Kumiho Turu*
### Kategori adımı: 🎮
**🎮 Eğlence Komutları🎮**
Soru sor, fal baktır, meme gör — hepsi eğlencelik.
- `/8ball`: Evet/hayır sorularına fal yanıtı.
- `/trivia`: Bilgi yarışması sorusu.
- `/joke`: Rastgele bir şaka.
- `/meme`: Rastgele meme görseli.
- `/dog`: Rastgele köpek fotoğrafı.
- `/cat`: Rastgele kedi fotoğrafı.
- `/giveaway`: Yöneticiler çekilişi bu komutla başlatır; diğer herkes çekiliş mesajına 🎉 tepkisi vererek katılır. Bir yönetici, etkinlik rolüne `f.permission add giveaway <rol>` yetkisini vererek çekiliş başlatmasını sağlayabilir (bu komut yetkisi web paneli `panel-permission` yetkisinden ayrıdır).
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
- ➡️ Sonraki
- ↩️ Kategorilere Dön
### Örnekle dene adımı: 🎮
**▶️ Örnekle Dene: 🎮 Eğlence**
Şöyle yazabilirsin:
```
/8ball yarın hava güzel mi?
```
Kendi sorunu yazarak dene; yanıt botun fal listesinden gelir, sana zararı yok.
*Bu önizleme yalnızca sana görünür • Kumiho Turu*
### Kategori adımı: 💰
**💰 Ekonomi Komutları💰**
Sanal para kazan, bakiyeni gör. Gerçek para değil.
- `/daily`: Günlük ödülünü al.
- `/wallet`: Kendi bakiyeni gör (başkasınınkine de bakabilirsin).
- `/work`: Çalışıp sanal para kazan.
- `/profile`: Ekonomi profilin ve istatistiklerin.
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
- ➡️ Sonraki
- ↩️ Kategorilere Dön
### Örnekle dene adımı: 💰
**▶️ Örnekle Dene: 💰 Ekonomi**
Şöyle yazabilirsin:
```
/wallet
```
Bakiye sorgusu yalnızca bilgi gösterir; para harcamaz.
*Bu önizleme yalnızca sana görünür • Kumiho Turu*
### Kategori adımı: 📈
**📈 Seviye Komutları📈**
Konuşarak XP kazan, liderlik tablosunda yüksel. XP, sohbet ettikçe biriken puandır; seviye atlamak için XP toplarsın.
- `/rank`: Kendi seviye kartın ve XP durumun.
- `/leaderboard xp`: Sunucunun XP liderlik tablosu.
- `/level`: Butonlu rank paneli; kendi kartını düzenle.
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
- ➡️ Sonraki
- ↩️ Kategorilere Dön
### Örnekle dene adımı: 📈
**▶️ Örnekle Dene: 📈 Seviye**
Şöyle yazabilirsin:
```
/rank
```
Rank sorgusu yalnızca bilgi gösterir; XP'n değişmez.
*Bu önizleme yalnızca sana görünür • Kumiho Turu*
### Kategori adımı: 🎫
**🎫 Bilet Komutları🎫**
Yardım almak için destek bileti açabilirsin.
- `/ticket`: Bilet sistemi bilgisi: nasıl bilet açılır, kimler yardımcı olur.
- `/ticket setup`: Yöneticiler için bilet panelini kanala gönderir (yetki gerekir).
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
- ➡️ Sonraki
- ↩️ Kategorilere Dön
### Örnekle dene adımı: 🎫
**▶️ Örnekle Dene: 🎫 Bilet**
Şöyle yazabilirsin:
```
/ticket
```
Bu komut yalnızca bilgi gösterir. Bilet paneldeki butona basılarak açılır.
*Bu önizleme yalnızca sana görünür • Kumiho Turu*
### Kategori adımı: 🛡️
**🛡️ Moderasyon Komutları🛡️**
Yalnızca yetkili üyeler kullanır; yetkin yoksa bot sana 'yetkin yok' der, korkma.
- `f.modpanel`: Butonlu moderasyon paneli; Geçmiş butonundan son işlemlere bak (yetki gerekir).
- `f.kick`: Üyeyi sunucudan atmak (yetki gerekir).
- `f.ban`: Üyeyi yasaklamak (yetki gerekir).
- `f.purge`: Mesajları toplu silmek (yetki gerekir).
- `f.warn`: Üyeyi uyarır; yanlışsa Geri Al ile geri alınır (yetki gerekir).
- `f.modlogs`: Moderasyon geçmişini gösterir; dönem filtresiyle son 7/30 günü veya tümünü seç (yetki gerekir).
- `f.flow`: Mantık akışları: yöneticiler olay -> koşul -> eylem otomasyonu kurar (Sunucuyu Yönet izni gerekir).
- `f.automod`: Otomatik filtreler (bağlantı engelleme, spam engelleme, küfür ve zalgo) ile izin listesi tek panelden veya alt komutlarla açılır kapatılır (yetki gerekir).
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
- 🎉 Turu Bitir
- ↩️ Kategorilere Dön
### Örnekle dene adımı: 🛡️
**▶️ Örnekle Dene: 🛡️ Moderasyon**
Şöyle yazabilirsin:
```
f.modpanel
```
Paneli açmak tek başına kimseyi etkilemez; işlemler ayrı onay adımlarından geçer.
*Bu önizleme yalnızca sana görünür • Kumiho Turu*
### Tur kapanışı
**🎉 Tur tamam!**
Tur burada bitti. Artık `/` yazıp komutları kendin dene; takıldığın yerde `f.help` yardımına bakabilirsin. İstediğin kategoriye turdan da dönebilirsin.

Tarayıcıdan sunucu ayarlarını yönetebileceğin web paneli: https://admin-foxy.duckdns.org
*Yanıtlar yalnızca sana görünür • Kumiho Turu*
### Ölçülemeyen gecikme dalı (çevrimdışı örnek)
**▶️ Örnekle Dene: 🔧 Genel**
Şöyle yazabilirsin:
```
/ping
```
Bu örnek yalnızca sana botun gecikmesini gösterir; kimseye bir şey göndermez.

⚪ Gecikme ölçülemiyor: bot çevrimdışı olabilir veya bağlantı henüz kurulmamıştır. Birkaç saniye sonra tekrar deneyin; düzelmezse sunucu sahibine haber verin.
- 🏓 Bot gecikmesi (canlı): `ölçülemiyor`
- Durum: ⚪ Ölçülemiyor
*Bu önizleme yalnızca sana görünür • Kumiho Turu*

## 3. Tüm komutlar (önek + eğik çizgi)

Her komut için yardım sayfasında gösterilen metnin aynısı verilmiştir: ad, açıklama, sözdizimi ve varsa kısayollar. Eğik çizgili kullanım satırı, komutun eğik çizgili hâli varsa eklenir.

#### `f.8ball`
**🎮 8ball 🎮**
Sihirli 8 topuna soru sorar.
- Sözdizimi Biçimi: ```
f.8ball [question]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/8ball <soru>`
  - `soru`: 8-topa soracağın soru
- **Örnek sonuç (statik fixture):**
  - **🎱 8-ball**
  - - Topun cevabı: Evet.

#### `f.about`
**🔧 about 🔧**
Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- Sözdizimi Biçimi: ```
f.[about|botinfo|stats] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `botinfo` `stats`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🤖 Kumiho**
  - - Sürüm ve sistem bilgisi gösterildi.

#### `f.akıs`
**🔀 AKIS 🔀**
Mantık akışları: olay -> koşul -> eylem otomasyonları. send_message metni için şablon değişkenleri: {user} {user.id} {user.name} {server.name} (her olay); {channel} (level_up, voice_join, voice_leave); {role} (yalnızca bu kuralın yapılandırılmış grant/revoke rolü); {level} (yalnızca level_up); {duration} (yalnızca voice_leave, dakika). Sağlanmayan değişkenler boş görünür; mesaj gönderimleri @everyone/@here veya herhangi bir rol/kullanıcıyı asla ping'lemez. Faz-3: message_created olayı ve content_exact=, content_prefix=, content_contains=, content_word= koşulları (bot sahibi anahtarı FLOW_CONTENT_TRIGGERS_ENABLED); zincirleme FLOW_CHAINING_ENABLED, invoke FLOW_INVOKE_ENABLED ile açılır. actor_is=<kullanıcı> yalnızca o kullanıcı için çalışır (kural başına en fazla 3). Boolean koşulları (tercih edilen yazım): alternatifleri group=any ile group=end arasına alın ve bir koşulu not_<key>= ile olumsuzlayın (NOT örneği: `f.akıs ekle <ad> | on=level_up | not_has_role=@Muted | action=send_message text=merhaba`); OR örneği: `f.akıs ekle <ad> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Rol`. Kabul edilen alternatif yazımlar: any_of=<koşul>;<koşul> (kısa yolu or=), !<key>=, lacks_role= (not_has_role= tercih edilir). min_level= (level_at_least) bir geçiş testidir, durum koşulu değildir: yalnızca eşik değerine ulaşıldığında ateşlenir (min_level=10 için 9->10), zaten eşikte veya üzerindeyken değil. Burst/ses süresi: msg_burst=<sayı>[/<pencere>] örn. msg_burst=20/3m (varsayılanlar count=20 window=180s; FLOW_BURST_CONDITIONS_ENABLED gerekir); voice_minutes_at_least=<dakika> (yalnızca voice_leave; FLOW_VOICE_TIME_CONDITIONS_ENABLED gerekir).
- Grup Temel İmzası: ```json
f.[akıs|akis|akış|flow|flows] [rest]```
- Kullanılabilir Alt Komutlar: `akıs disable` - Bir akış kuralını devre dışı bırakır (korunur, asla ateşlenmez).
`akıs ekle` - Taslak kural oluşturur: f.akıs ekle <ad> | on=... | action=...
`akıs enable` - Test edilmiş kuralı etkinleştirir (anlık tavan + grafik yeniden denetimi).
`akıs invoke` - Per-guild invoke_command grants: grant / list / revoke.
`akıs istatistik` - Kural başına sayaçları gösterir: f.akıs istatistik [kural].
`akıs liste` - Bu sunucudaki akış kurallarını listeler.
`akıs sil` - Bir akış kuralını adıyla siler.
`akıs son` - Son akış çalıştırmalarını gösterir: f.akıs son [N] [kural].
`akıs templates` - List the preset templates usable via ``ekle ... from=...``.
`akıs test` - Bir kuralı sahte olayla dener (Discord'da değişiklik yapmaz).

- Kısayol Takma Adları: `akis` `akış` `flow` `flows`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `akıs` çalıştırıldı; sonuç gösterildi.

#### `f.akıs disable`
**🔀 akıs disable 🔀**
Bir akış kuralını devre dışı bırakır (korunur, asla ateşlenmez).
- Sözdizimi Biçimi: ```
f.akıs [disable|kapat|pasif] [name]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `kapat` `pasif`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs ekle`
**🔀 akıs ekle 🔀**
Taslak kural oluşturur: f.akıs ekle <ad> | on=... | action=...
- Sözdizimi Biçimi: ```
f.akıs [ekle|add|create|kur] [rest]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `add` `create` `kur`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs enable`
**🔀 akıs enable 🔀**
Test edilmiş kuralı etkinleştirir (anlık tavan + grafik yeniden denetimi).
- Sözdizimi Biçimi: ```
f.akıs [enable|ac|etkinlestir] [rest]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ac` `etkinlestir`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs invoke`
**🔀 AKIS INVOKE 🔀**
Per-guild invoke_command grants: grant / list / revoke.
- Grup Temel İmzası: ```json
f.akıs invoke ```
- Kullanılabilir Alt Komutlar: `akıs invoke grant` - Grant one registered invoke key for this guild (owner only).
`akıs invoke list` - List this guild's invoke_command grants.
`akıs invoke revoke` - Revoke one guild invoke grant (managers; narrows access only).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.akıs invoke grant`
**🔀 akıs invoke grant 🔀**
Grant one registered invoke key for this guild (owner only).
- Sözdizimi Biçimi: ```
f.akıs invoke [grant|allow|ver] [rest]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `allow` `ver`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs invoke list`
**🔀 akıs invoke list 🔀**
List this guild's invoke_command grants.
- Sözdizimi Biçimi: ```
f.akıs invoke [list|liste|ls] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `liste` `ls`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs invoke revoke`
**🔀 akıs invoke revoke 🔀**
Revoke one guild invoke grant (managers; narrows access only).
- Sözdizimi Biçimi: ```
f.akıs invoke [revoke|remove|iptal] [rest]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `remove` `iptal`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs istatistik`
**🔀 akıs istatistik 🔀**
Kural başına sayaçları gösterir: f.akıs istatistik [kural].
- Sözdizimi Biçimi: ```
f.akıs [istatistik|stats|counters|sayac] [name]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `stats` `counters` `sayac`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs liste`
**🔀 akıs liste 🔀**
Bu sunucudaki akış kurallarını listeler.
- Sözdizimi Biçimi: ```
f.akıs [liste|list] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `list`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs sil`
**🔀 akıs sil 🔀**
Bir akış kuralını adıyla siler.
- Sözdizimi Biçimi: ```
f.akıs [sil|delete|remove] [name]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `delete` `remove`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs son`
**🔀 akıs son 🔀**
Son akış çalıştırmalarını gösterir: f.akıs son [N] [kural].
- Sözdizimi Biçimi: ```
f.akıs [son|recent|executions|gecmis] [rest]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `recent` `executions` `gecmis`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs templates`
**🔀 akıs templates 🔀**
List the preset templates usable via ``ekle ... from=...``.
- Sözdizimi Biçimi: ```
f.akıs [templates|template|preset|presets|hazir|sablon|şablon] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `template` `preset` `presets` `hazir` `sablon` `şablon`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.akıs test`
**🔀 akıs test 🔀**
Bir kuralı sahte olayla dener (Discord'da değişiklik yapmaz).
- Sözdizimi Biçimi: ```
f.akıs [test|dryrun|deneme] [name]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `dryrun` `deneme`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.analytics`
**📊 ANALYTICS 📊**
Show the busiest channels. Usage: `{prefix}analytics`
- Grup Temel İmzası: ```json
f.analytics ```
- Kullanılabilir Alt Komutlar: `analytics activity` - Show the activity-role configuration.
`analytics activity-clear` - Clear the activity-role configuration.
`analytics activity-disable` - Turn activity roles off.
`analytics activity-enable` - Turn activity roles on.
`analytics activity-set-active` - Set the active-member role and window.
`analytics activity-set-inactive` - Set the inactive-member role and window.
`analytics activity-sync` - Reconcile activity roles now.
`analytics channels` - Show the busiest channels by message count.
`analytics member` - Show one member's level, balance and channel split.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/analytics`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `analytics` çalıştırıldı; sonuç gösterildi.

#### `f.analytics activity`
**📊 analytics activity 📊**
Usage: `{prefix}analytics activity`
- Sözdizimi Biçimi: ```
f.analytics activity ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity`

#### `f.analytics activity-clear`
**📊 analytics activity-clear 📊**
Usage: `{prefix}analytics activity-clear`
- Sözdizimi Biçimi: ```
f.analytics activity-clear ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity-clear`

#### `f.analytics activity-disable`
**📊 analytics activity-disable 📊**
Usage: `{prefix}analytics activity-disable`
- Sözdizimi Biçimi: ```
f.analytics activity-disable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity-disable`

#### `f.analytics activity-enable`
**📊 analytics activity-enable 📊**
Usage: `{prefix}analytics activity-enable`
- Sözdizimi Biçimi: ```
f.analytics activity-enable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity-enable`

#### `f.analytics activity-set-active`
**📊 analytics activity-set-active 📊**
Usage: `{prefix}analytics activity-set-active <@role> [days] [min]`
- Sözdizimi Biçimi: ```
f.analytics activity-set-active <role> [days=30] [min_messages=1]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity-set-active <role> [days] [min_messages]` (boş → panel/kullanım açılır)
  - `role`: …
  - `days`: …
  - `min_messages`: …

#### `f.analytics activity-set-inactive`
**📊 analytics activity-set-inactive 📊**
Usage: `{prefix}analytics activity-set-inactive <@role> [days]`
- Sözdizimi Biçimi: ```
f.analytics activity-set-inactive <role> [days=30]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity-set-inactive <role> [days]` (boş → panel/kullanım açılır)
  - `role`: …
  - `days`: …

#### `f.analytics activity-sync`
**📊 analytics activity-sync 📊**
Usage: `{prefix}analytics activity-sync`
- Sözdizimi Biçimi: ```
f.analytics activity-sync ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics activity-sync`

#### `f.analytics channels`
**📊 analytics channels 📊**
Usage: `{prefix}analytics channels [limit]`
- Sözdizimi Biçimi: ```
f.analytics channels [limit=10]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics channels [limit]` (boş → panel/kullanım açılır)
  - `limit`: …

#### `f.analytics member`
**📊 analytics member 📊**
Usage: `{prefix}analytics member [@user]`
- Sözdizimi Biçimi: ```
f.analytics member [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/analytics member [member]` (boş → panel/kullanım açılır)
  - `member`: …

#### `f.anti-nuke`
**🛡️ ANTI-NUKE 🛡️**
Anti-nuke panik kilidi: tehlikeli aksiyon patlamasında otomatik kilit, durum ve eşikler.
- Grup Temel İmzası: ```json
f.anti-nuke ```
- Kullanılabilir Alt Komutlar: `anti-nuke disable` - Otomatik anti-nuke kilidini kapatır.
`anti-nuke enable` - Otomatik anti-nuke kilidini açar.
`anti-nuke mode` - Panik kilidinin ne yapacağını seçer (aksiyon durdur veya Yönetici yetkisini geri al).
`anti-nuke status` - Bu sunucunun anti-nuke panik kilidi ayarlarını gösterir.
`anti-nuke thresholds` - Tespit penceresi ve aksiyon bazlı eşikleri ayarlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/anti-nuke`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `anti-nuke` çalıştırıldı; sonuç gösterildi.

#### `f.anti-nuke disable`
**🛡️ anti-nuke disable 🛡️**
Otomatik anti-nuke kilidini kapatır.
- Sözdizimi Biçimi: ```
f.anti-nuke disable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/anti-nuke disable`

#### `f.anti-nuke enable`
**🛡️ anti-nuke enable 🛡️**
Otomatik anti-nuke kilidini açar.
- Sözdizimi Biçimi: ```
f.anti-nuke enable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/anti-nuke enable`

#### `f.anti-nuke mode`
**🛡️ anti-nuke mode 🛡️**
Panik kilidinin ne yapacağını seçer (aksiyon durdur veya Yönetici yetkisini geri al).
- Sözdizimi Biçimi: ```
f.anti-nuke mode [mode]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/anti-nuke mode [mode: Moderasyon aksiyonlarını durdur|Yönetici yetkisini geri al]` (boş → panel/kullanım açılır)
  - `mode`: Panik kilidinin yapacağı şey

#### `f.anti-nuke status`
**🛡️ anti-nuke status 🛡️**
Bu sunucunun anti-nuke panik kilidi ayarlarını gösterir.
- Sözdizimi Biçimi: ```
f.anti-nuke status ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/anti-nuke status`

#### `f.anti-nuke thresholds`
**🛡️ anti-nuke thresholds 🛡️**
Tespit penceresi ve aksiyon bazlı eşikleri ayarlar.
- Sözdizimi Biçimi: ```
f.anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]` (boş → panel/kullanım açılır)
  - `window`: Tespit penceresi (saniye)
  - `ban`: Pencere içindeki ban eşiği (0 banları kapatır)
  - `kick`: Pencere içindeki atma eşiği (0 atmayı kapatır)
  - `role`: Pencere içindeki rol-değişikliği eşiği (0 kapatır)
  - `channel_delete`: Pencere içindeki kanal-silme eşiği (0 kapatır)

#### `f.automod`
**🛡️ AUTOMOD 🛡️**
Otomatik moderasyon filtrelerini yönetir.
- Grup Temel İmzası: ```json
f.automod ```
- Kullanılabilir Alt Komutlar: `automod anticaps` - Büyük harf filtresini açar veya kapatır.
`automod antiduplicate` - Tekrar mesaj filtresini açar veya kapatır.
`automod antilink` - Anti-link filtresini açar veya kapatır.
`automod antimention` - Bahsetme sınırı filtresini açar veya kapatır.
`automod antiprofanity` - Küfür filtresini açar veya kapatır.
`automod antispam` - Anti-spam filtresini açar veya kapatır.
`automod antizalgo` - Zalgo (bozuk karakter) filtresini açar veya kapatır.
`automod exemptchannel` - Exempts (or un-exempts) a channel from one filter.
`automod exemptrole` - Exempts (or un-exempts) a role from one filter.
`automod ladder` - AutoMod ceza merdiveni tablosunu gösterir.
`automod punishment` - Bir AutoMod filtresinin cezasını ayarlar veya gösterir.
`automod whitelist` - Bağlantı beyaz listesini yönetir.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/automod`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `automod` çalıştırıldı; sonuç gösterildi.

#### `f.automod anticaps`
**🛡️ automod anticaps 🛡️**
Büyük harf filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod anticaps [action] [threshold] [timeout_minutes]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod anticaps [action: Aç|Kapat] [threshold] [timeout_minutes]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat
  - `threshold`: Bu filtre için izin verilen en yüksek değer
  - `timeout_minutes`: İhlal sonrası isteğe bağlı zaman aşımı süresi (dakika, 0 = zaman aşımı yok)

#### `f.automod antiduplicate`
**🛡️ automod antiduplicate 🛡️**
Tekrar mesaj filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod antiduplicate [action] [threshold] [timeout_minutes]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod antiduplicate [action: Aç|Kapat] [threshold] [timeout_minutes]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat
  - `threshold`: Bu filtre için izin verilen en yüksek değer
  - `timeout_minutes`: İhlal sonrası isteğe bağlı zaman aşımı süresi (dakika, 0 = zaman aşımı yok)

#### `f.automod antilink`
**🛡️ automod antilink 🛡️**
Anti-link filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod antilink [action]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod antilink [action: Aç|Kapat]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat

#### `f.automod antimention`
**🛡️ automod antimention 🛡️**
Bahsetme sınırı filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod antimention [action] [threshold] [timeout_minutes]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod antimention [action: Aç|Kapat] [threshold] [timeout_minutes]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat
  - `threshold`: Bu filtre için izin verilen en yüksek değer
  - `timeout_minutes`: İhlal sonrası isteğe bağlı zaman aşımı süresi (dakika, 0 = zaman aşımı yok)

#### `f.automod antiprofanity`
**🛡️ automod antiprofanity 🛡️**
Küfür filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod antiprofanity [action]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod antiprofanity [action: Aç|Kapat]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat

#### `f.automod antispam`
**🛡️ automod antispam 🛡️**
Anti-spam filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod antispam [action]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod antispam [action: Aç|Kapat]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat

#### `f.automod antizalgo`
**🛡️ automod antizalgo 🛡️**
Zalgo (bozuk karakter) filtresini açar veya kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod antizalgo [action]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod antizalgo [action: Aç|Kapat]` (boş → panel/kullanım açılır)
  - `action`: Filtre durumu: Aç veya Kapat

#### `f.automod exemptchannel`
**🛡️ automod exemptchannel 🛡️**
Exempts (or un-exempts) a channel from one filter.

**Usage:** `{prefix}automod exemptchannel <filter> <add|remove> <#channel>` • `/automod exemptchannel rule:<filter> mode:<add|remove> channel:<#channel>`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod exemptchannel [rule] [mode=add] [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod exemptchannel [rule] [mode] [channel]` (boş → panel/kullanım açılır)
  - `rule`: Filtre adı: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `mode`: Mod: add (ekle) veya remove (kaldır)
  - `channel`: Bu filtreden muaf tutulacak kanal

#### `f.automod exemptrole`
**🛡️ automod exemptrole 🛡️**
Exempts (or un-exempts) a role from one filter.

**Usage:** `{prefix}automod exemptrole <filter> <add|remove> <@role>` • `/automod exemptrole rule:<filter> mode:<add|remove> role:<@role>`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod exemptrole [rule] [mode=add] [role]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod exemptrole [rule] [mode] [role]` (boş → panel/kullanım açılır)
  - `rule`: Filtre adı: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `mode`: Mod: add (ekle) veya remove (kaldır)
  - `role`: Bu filtreden muaf tutulacak rol

#### `f.automod ladder`
**🛡️ AUTOMOD LADDER 🛡️**
AutoMod ceza merdiveni tablosunu gösterir.
- Grup Temel İmzası: ```json
f.automod ladder ```
- Kullanılabilir Alt Komutlar: `automod ladder add` - Bir AutoMod filtresine ceza merdiveni basamağı ekler.
`automod ladder remove` - Bir ceza merdiveni basamağını kaldırır.
`automod ladder reset` - Bir üyenin bir filtredeki AutoMod ihlal sayacını sıfırlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/automod ladder`

#### `f.automod ladder add`
**🛡️ automod ladder add 🛡️**
Bir AutoMod filtresine ceza merdiveni basamağı ekler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod ladder add [rule] [count] [action] [timeout_minutes]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod ladder add [rule] [count] [action] [timeout_minutes]` (boş → panel/kullanım açılır)
  - `rule`: Filtre adı: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `count`: Bu basamağın uygulanacağı ihlal sayısı
  - `action`: Ceza: delete, warn, timeout veya kick
  - `timeout_minutes`: İhlal sonrası isteğe bağlı zaman aşımı süresi (dakika, 0 = zaman aşımı yok)

#### `f.automod ladder remove`
**🛡️ automod ladder remove 🛡️**
Bir ceza merdiveni basamağını kaldırır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod ladder remove [rule] [count]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod ladder remove [rule] [count]` (boş → panel/kullanım açılır)
  - `rule`: Filtre adı: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `count`: Bu basamağın uygulanacağı ihlal sayısı

#### `f.automod ladder reset`
**🛡️ automod ladder reset 🛡️**
Bir üyenin bir filtredeki AutoMod ihlal sayacını sıfırlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod ladder reset [rule] [user]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod ladder reset [rule] [user]` (boş → panel/kullanım açılır)
  - `rule`: Filtre adı: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `user`: Sayacı sıfırlanacak üye

#### `f.automod punishment`
**🛡️ automod punishment 🛡️**
Bir AutoMod filtresinin cezasını ayarlar veya gösterir.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod punishment [rule] [action] [timeout_minutes]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod punishment [rule] [action] [timeout_minutes]` (boş → panel/kullanım açılır)
  - `rule`: Filtre adı: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `action`: Ceza: delete, warn, timeout veya kick
  - `timeout_minutes`: İhlal sonrası isteğe bağlı zaman aşımı süresi (dakika, 0 = zaman aşımı yok)

#### `f.automod whitelist`
**🛡️ AUTOMOD WHITELIST 🛡️**
Bağlantı beyaz listesini yönetir.
- Grup Temel İmzası: ```json
f.automod whitelist ```
- Kullanılabilir Alt Komutlar: `automod whitelist add` - Beyaz listeye alan adı ekler.
`automod whitelist remove` - Beyaz listeden alan adını çıkarır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/automod whitelist`

#### `f.automod whitelist add`
**🛡️ automod whitelist add 🛡️**
Beyaz listeye alan adı ekler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod whitelist add [domain]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod whitelist add [domain]` (boş → panel/kullanım açılır)
  - `domain`: İzin verilecek alan adı (örn. google.com)

#### `f.automod whitelist remove`
**🛡️ automod whitelist remove 🛡️**
Beyaz listeden alan adını çıkarır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.automod whitelist remove [domain]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/automod whitelist remove [domain]` (boş → panel/kullanım açılır)
  - `domain`: Kaldırılacak alan adı (örn. google.com)

#### `f.avatar`
**🔧 avatar 🔧**
Bir kullanıcının avatarını gösterir
- Sözdizimi Biçimi: ```
f.[avatar|pfp|profile picture] [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `pfp` `profile picture`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🖼️ Avatar**
  - - alex kullanıcısının avatarı gösterildi.

#### `f.ban`
**🔨 BAN 🔨**
Bir üyeyi sunucudan kalıcı olarak banlar
- Grup Temel İmzası: ```json
f.ban [user] [reason]```
- Kullanılabilir Alt Komutlar: `ban ban` - Bir üyeyi sunucudan kalıcı olarak banlar
`ban softban` - Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
`ban unban` - Banlı bir kullanıcının sunucu banını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/ban [user] [reason]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **🔨 Üye yasaklandı**
  - - alex sunucudan yasaklandı. Sebep: örnek sebep

#### `f.ban ban`
**🔨 ban ban 🔨**
Bir üyeyi sunucudan kalıcı olarak banlar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ban ban [user] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban ban [user] [reason]` (boş → panel/kullanım açılır)
  - `user`: Sunucudan banlanacak üye (boş bırakılırsa seçim paneli açılır)
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ban softban`
**🔨 ban softban 🔨**
Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ban softban [user] [days=7] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban softban [user] [days] [reason]` (boş → panel/kullanım açılır)
  - `user`: Softban uygulanacak üye (boş bırakılırsa seçim paneli açılır)
  - `days`: Silinecek son mesaj gün sayısı (1-7, varsayılan 7)
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ban unban`
**🔨 ban unban 🔨**
Banlı bir kullanıcının sunucu banını kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ban unban <user_id> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban unban <user_id> [reason]` (boş → panel/kullanım açılır)
  - `user_id`: Banı kaldırılacak kullanıcının Discord ID'si
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.banner`
**🔧 banner 🔧**
Bir kullanıcının profil banner görselini gösterir
- Sözdizimi Biçimi: ```
f.banner [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `banner` çalıştırıldı; sonuç gösterildi.

#### `f.bite`
**🎮 bite 🎮**
Birini ısırır.
- Sözdizimi Biçimi: ```
f.bite [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `bite` çalıştırıldı; sonuç gösterildi.

#### `f.blush`
**🎮 blush 🎮**
Utanır.
- Sözdizimi Biçimi: ```
f.blush [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `blush` çalıştırıldı; sonuç gösterildi.

#### `f.boop`
**🎮 boop 🎮**
Birinin burnuna dokunur.
- Sözdizimi Biçimi: ```
f.boop [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `boop` çalıştırıldı; sonuç gösterildi.

#### `f.botban`
**⚙️ botban ⚙️**
Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[botban|banbot] [target]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `banbot`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `botban` çalıştırıldı; sonuç gösterildi.

#### `f.botunban`
**⚙️ botunban ⚙️**
Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[botunban|unbanbot] [target]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `unbanbot`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `botunban` çalıştırıldı; sonuç gösterildi.

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
XP çarpanı kaldırma panelini açar (rol yazmak yerine Select).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[carpanpanel|multiplierpanel|carpan_panel] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `multiplierpanel` `carpan_panel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye**
  - - `carpanpanel` çalıştırıldı; sonuç gösterildi.

#### `f.cat`
**🎮 cat 🎮**
Rastgele bir kedi fotoğrafı getirir.
- Sözdizimi Biçimi: ```
f.[cat|meow] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `meow`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/cat`
- **Örnek sonuç (statik fixture):**
  - **🐱 Kedi**
  - - Rastgele bir kedi görseli gönderildi.

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- Grup Temel İmzası: ```json
f.[category-permissions|kategori-izinleri] ```
- Kullanılabilir Alt Komutlar: `category-permissions set-role` - Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
`category-permissions sync` - Kategorinin izin overwrite'larını kategoriye ve altındaki tüm kanallara kopyalar.

- Kısayol Takma Adları: `kategori-izinleri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/category-permissions`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `category-permissions` çalıştırıldı; sonuç gösterildi.

#### `f.category-permissions set-role`
**🛡️ category-permissions set-role 🛡️**
Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.category-permissions [set-role|rol-ayarla|set_role] <kategori> <rol> <gorunum>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `rol-ayarla` `set_role`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/category-permissions set-role <kategori> <rol> <gorunum: aç|kapat>`
  - `kategori`: Görünürlüğün uygulanacağı kategori
  - `rol`: Görünürlüğü ayarlanacak rol
  - `gorunum`: ac (True) veya kapat (False)

#### `f.category-permissions sync`
**🛡️ category-permissions sync 🛡️**
Kategorinin izin overwrite'larını kategoriye ve altındaki tüm kanallara kopyalar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.category-permissions [sync|senkronize|senkron] <kategori>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `senkronize` `senkron`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/category-permissions sync <kategori>`
  - `kategori`: İzinleri kopyalanacak kategori

#### `f.choose`
**🎮 choose 🎮**
Botun seçenekler arasından seçmesini sağlar.
- Sözdizimi Biçimi: ```
f.[choose|choice] [choices]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `choice`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/choose <secenekler>`
  - `secenekler`: Virgülle ayrılmış en az 2 seçenek
- **Örnek sonuç (statik fixture):**
  - **🎲 Seçim**
  - - Seçildi: pizza

#### `f.clearwarn`
**🔨 clearwarn 🔨**
`/kayit uyari-sil` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.clearwarn <warn_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Uyarılar temizlendi**
  - - alex'in uyarıları silindi.

#### `f.coinflip`
**🎮 coinflip 🎮**
Yazı tura atar.
- Sözdizimi Biçimi: ```
f.[coinflip|cf] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `cf`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/coinflip`
- **Örnek sonuç (statik fixture):**
  - **🪙 Yazı tura**
  - - Sonuç: Yazı

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Belirtilen komutu sunucu genelinde kapatır. (prefix)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[command-disable|komut-kapat] <komut_adi>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `komut-kapat`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `command-disable` çalıştırıldı; sonuç gösterildi.

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[command-enable|komut-ac] <komut_adi>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `komut-ac`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `command-enable` çalıştırıldı; sonuç gösterildi.

#### `f.create_channel`
**🔨 create_channel 🔨**
`/kanal olustur` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.create_channel <channel_name>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `create_channel` çalıştırıldı; sonuç gösterildi.

#### `f.cry`
**🎮 cry 🎮**
Ağlar.
- Sözdizimi Biçimi: ```
f.cry [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `cry` çalıştırıldı; sonuç gösterildi.

#### `f.cuddle`
**🎮 cuddle 🎮**
Birine sokulur.
- Sözdizimi Biçimi: ```
f.cuddle [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `cuddle` çalıştırıldı; sonuç gösterildi.

#### `f.daily`
**💰 daily 💰**
Günlük ödülünüzü alır.
- Sözdizimi Biçimi: ```
f.daily ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/daily`
- **Örnek sonuç (statik fixture):**
  - **🎁 Günlük Ödül Alındı**
  - - **500 coin** kazandınız! Bir sonraki ödül için yarın tekrar uğrayın.

#### `f.dance`
**🎮 dance 🎮**
Dans eder.
- Sözdizimi Biçimi: ```
f.dance [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `dance` çalıştırıldı; sonuç gösterildi.

#### `f.db`
**⚙️ DB ⚙️**
Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- Grup Temel İmzası: ```json
f.db ```
- Kullanılabilir Alt Komutlar: `db app` - Veritabanı kaydı için başvuru logları şalterlerini aç/kapat (alt komutlar: accept/create/reject).
`db invite` - Veritabanı kaydı için davet logları şalterlerini aç/kapat (alt komutlar: create/use).
`db mod` - Veritabanı kaydı için moderasyon logları şalterlerini aç/kapat (alt komutlar: channel/msg/role).
`db role` - Veritabanı kaydı için rol logları şalterlerini aç/kapat (alt komutlar: add/remove).
`db server` - Veritabanı kaydı için sunucu logları şalterlerini aç/kapat (alt komutlar: emoji/perm/role/update).
`db text` - Veritabanı kaydı için mesaj logları şalterlerini aç/kapat (alt komutlar: delete/edit).
`db ticket` - Veritabanı kaydı için ticket logları şalterlerini aç/kapat (alt komutlar: close/create).
`db voice` - Veritabanı kaydı için ses logları şalterlerini aç/kapat (alt komutlar: join/stream/switch).
`db warn` - Veritabanı kaydı için uyarı logları şalterlerini aç/kapat (alt komutlar: add/remove).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db` çalıştırıldı; sonuç gösterildi.

#### `f.db app`
**⚙️ DB APP ⚙️**
Veritabanı kaydı için başvuru logları şalterlerini aç/kapat (alt komutlar: accept/create/reject).
- Grup Temel İmzası: ```json
f.db app ```
- Kullanılabilir Alt Komutlar: `db app accept` - Başvuru kabul şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db app create` - Başvuru oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db app reject` - Başvuru red şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db app accept`
**⚙️ db app accept ⚙️**
Başvuru kabul şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db app accept <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db app create`
**⚙️ db app create ⚙️**
Başvuru oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db app create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db app reject`
**⚙️ db app reject ⚙️**
Başvuru red şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db app reject <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db invite`
**⚙️ DB INVITE ⚙️**
Veritabanı kaydı için davet logları şalterlerini aç/kapat (alt komutlar: create/use).
- Grup Temel İmzası: ```json
f.db invite ```
- Kullanılabilir Alt Komutlar: `db invite create` - Davet oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db invite use` - Davet kullanma şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db invite create`
**⚙️ db invite create ⚙️**
Davet oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db invite create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db invite use`
**⚙️ db invite use ⚙️**
Davet kullanma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db invite use <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db mod`
**⚙️ DB MOD ⚙️**
Veritabanı kaydı için moderasyon logları şalterlerini aç/kapat (alt komutlar: channel/msg/role).
- Grup Temel İmzası: ```json
f.db mod ```
- Kullanılabilir Alt Komutlar: `db mod avatar` - Açıklama yok.
`db mod channel` - Yetkili kanal oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db mod msg` - Yetkili başkasının mesajını silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db mod nick` - Açıklama yok.
`db mod role` - Yetkili rol verme/alma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db mod thread` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db mod avatar`
**⚙️ db mod avatar ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.db mod avatar <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db mod channel`
**⚙️ db mod channel ⚙️**
Yetkili kanal oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db mod channel <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db mod msg`
**⚙️ db mod msg ⚙️**
Yetkili başkasının mesajını silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db mod msg <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db mod nick`
**⚙️ db mod nick ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.db mod nick <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db mod role`
**⚙️ db mod role ⚙️**
Yetkili rol verme/alma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db mod role <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db mod thread`
**⚙️ db mod thread ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.db mod thread <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db role`
**⚙️ DB ROLE ⚙️**
Veritabanı kaydı için rol logları şalterlerini aç/kapat (alt komutlar: add/remove).
- Grup Temel İmzası: ```json
f.db role ```
- Kullanılabilir Alt Komutlar: `db role add` - Rol verilme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db role remove` - Rol alınma şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db role add`
**⚙️ db role add ⚙️**
Rol verilme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db role add <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db role remove`
**⚙️ db role remove ⚙️**
Rol alınma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db role remove <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db server`
**⚙️ DB SERVER ⚙️**
Veritabanı kaydı için sunucu logları şalterlerini aç/kapat (alt komutlar: emoji/perm/role/update).
- Grup Temel İmzası: ```json
f.db server ```
- Kullanılabilir Alt Komutlar: `db server emoji` - Emoji ekleme/çıkarma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db server perm` - Kanal izinleri güncelleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db server role` - Sunucuda yeni rol oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db server update` - Sunucu ayar şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db server emoji`
**⚙️ db server emoji ⚙️**
Emoji ekleme/çıkarma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db server emoji <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db server perm`
**⚙️ db server perm ⚙️**
Kanal izinleri güncelleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db server perm <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db server role`
**⚙️ db server role ⚙️**
Sunucuda yeni rol oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db server role <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db server update`
**⚙️ db server update ⚙️**
Sunucu ayar şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db server update <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db text`
**⚙️ DB TEXT ⚙️**
Veritabanı kaydı için mesaj logları şalterlerini aç/kapat (alt komutlar: delete/edit).
- Grup Temel İmzası: ```json
f.db text ```
- Kullanılabilir Alt Komutlar: `db text delete` - Silinen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db text edit` - Düzenlenen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db text delete`
**⚙️ db text delete ⚙️**
Silinen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db text delete <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db text edit`
**⚙️ db text edit ⚙️**
Düzenlenen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db text edit <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db ticket`
**⚙️ DB TICKET ⚙️**
Veritabanı kaydı için ticket logları şalterlerini aç/kapat (alt komutlar: close/create).
- Grup Temel İmzası: ```json
f.db ticket ```
- Kullanılabilir Alt Komutlar: `db ticket close` - Ticket kapatma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db ticket create` - Ticket oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db ticket close`
**⚙️ db ticket close ⚙️**
Ticket kapatma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db ticket close <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db ticket create`
**⚙️ db ticket create ⚙️**
Ticket oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db ticket create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db voice`
**⚙️ DB VOICE ⚙️**
Veritabanı kaydı için ses logları şalterlerini aç/kapat (alt komutlar: join/stream/switch).
- Grup Temel İmzası: ```json
f.db voice ```
- Kullanılabilir Alt Komutlar: `db voice join` - Sese giriş/çıkış şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db voice stream` - Yayın şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db voice switch` - Kanal değiştirme şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db voice join`
**⚙️ db voice join ⚙️**
Sese giriş/çıkış şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db voice join <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db voice stream`
**⚙️ db voice stream ⚙️**
Yayın şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db voice stream <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db voice switch`
**⚙️ db voice switch ⚙️**
Kanal değiştirme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db voice switch <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db warn`
**⚙️ DB WARN ⚙️**
Veritabanı kaydı için uyarı logları şalterlerini aç/kapat (alt komutlar: add/remove).
- Grup Temel İmzası: ```json
f.db warn ```
- Kullanılabilir Alt Komutlar: `db warn add` - Uyarı ekleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`db warn remove` - Uyarı silme şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db warn add`
**⚙️ db warn add ⚙️**
Uyarı ekleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db warn add <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.db warn remove`
**⚙️ db warn remove ⚙️**
Uyarı silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.db warn remove <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.dblog`
**⚙️ dblog ⚙️**
db_event_logs son kayıtlarını listeler.
- Sözdizimi Biçimi: ```
f.dblog [event_type] [user] [limit=10]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `dblog` çalıştırıldı; sonuç gösterildi.

#### `f.delete_channel`
**🔨 delete_channel 🔨**
`/kanal sil` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.delete_channel <channel>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `delete_channel` çalıştırıldı; sonuç gösterildi.

#### `f.dog`
**🎮 dog 🎮**
Rastgele bir köpek fotoğrafı getirir.
- Sözdizimi Biçimi: ```
f.[dog|woof] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `woof`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/dog`
- **Örnek sonuç (statik fixture):**
  - **🐶 Köpek**
  - - Rastgele bir köpek görseli gönderildi.

#### `f.earn`
**💰 EARN 💰**
Küçük işler ve toplama ile coin kazanma komutları.
- Grup Temel İmzası: ```json
f.earn ```
- Kullanılabilir Alt Komutlar: `earn beg` - Dilenerek az miktarda para kazanır.
`earn crime` - Yüksek riskli bir suç işleyerek para kazanır.
`earn fish` - Balık tutarak envantere ürün ekler.
`earn hunt` - Avlanarak envantere ürün ekler.
`earn mine` - Madencilik yaparak envantere maden ekler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/earn`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn` çalıştırıldı; sonuç gösterildi.

#### `f.earn beg`
**💰 earn beg 💰**
Dilenerek az miktarda para kazanır.
- Sözdizimi Biçimi: ```
f.earn beg ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn beg`

#### `f.earn crime`
**💰 earn crime 💰**
Yüksek riskli bir suç işleyerek para kazanır.
- Sözdizimi Biçimi: ```
f.earn crime ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn crime`

#### `f.earn fish`
**💰 earn fish 💰**
Balık tutarak envantere ürün ekler.
- Sözdizimi Biçimi: ```
f.earn fish ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn fish`

#### `f.earn hunt`
**💰 earn hunt 💰**
Avlanarak envantere ürün ekler.
- Sözdizimi Biçimi: ```
f.earn hunt ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn hunt`

#### `f.earn mine`
**💰 earn mine 💰**
Madencilik yaparak envantere maden ekler.
- Sözdizimi Biçimi: ```
f.earn mine ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn mine`

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[ecoban|economyban] [target]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `economyban`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `ecoban` çalıştırıldı; sonuç gösterildi.

#### `f.econpanel`
**💰 econpanel 💰**
Butonlu ekonomi panelini açar (eşya al/sat).
- Sözdizimi Biçimi: ```
f.[econpanel|marketpanel|pazar] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `marketpanel` `pazar`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `econpanel` çalıştırıldı; sonuç gösterildi.

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[ecounban|economyunban] [target]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `economyunban`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `ecounban` çalıştırıldı; sonuç gösterildi.

#### `f.fact`
**🎮 fact 🎮**
Rastgele ilginç bir bilgi verir.
- Sözdizimi Biçimi: ```
f.fact ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📚 Bilgi**
  - - Rastgele bir bilgi gönderildi.

#### `f.farm`
**💰 FARM 💰**
Sanal tarlanızı yönetir.
- Grup Temel İmzası: ```json
f.farm ```
- Kullanılabilir Alt Komutlar: `farm harvest` - Olgunlaşmış ürünleri hasat eder.
`farm plant` - Çiftliğine tohum eker.
`farm status` - Çiftlik durumunu gösterir.
`farm water` - Çiftliğini sular.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/farm`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `farm` çalıştırıldı; sonuç gösterildi.

#### `f.farm harvest`
**💰 farm harvest 💰**
Olgunlaşmış ürünleri hasat eder.
- Sözdizimi Biçimi: ```
f.farm harvest ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm harvest`

#### `f.farm plant`
**💰 farm plant 💰**
Çiftliğine tohum eker.
- Sözdizimi Biçimi: ```
f.farm plant [urun]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm plant [urun]` (boş → panel/kullanım açılır)
  - `urun`: Ekilacak ürün: wheat, carrot veya melon

#### `f.farm status`
**💰 farm status 💰**
Çiftlik durumunu gösterir.
- Sözdizimi Biçimi: ```
f.farm status ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm status`

#### `f.farm water`
**💰 farm water 💰**
Çiftliğini sular.
- Sözdizimi Biçimi: ```
f.farm water ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm water`

#### `f.form`
**📝 FORM 📝**
Form sisteminin kurulum panelini açar.
- Grup Temel İmzası: ```json
f.[form|basvuru|app] ```
- Kullanılabilir Alt Komutlar: `form mesaj` - Form tetik mesajını bu kanala gönderir
`form olustur` - Yeni bir özel form oluşturur (kayıt, rol başvurusu veya itiraf formu).
`form sablon` - Installs the ready-made appeal form (case number, reason, evidence questions).
`form sil` - Bir formu ve sorularını veritabanından siler

- Kısayol Takma Adları: `basvuru` `app`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/form`
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form` çalıştırıldı; sonuç gösterildi.

#### `f.form mesaj`
**📝 form mesaj 📝**
Form tetik mesajını bu kanala gönderir

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.form [mesaj|send_message] <form_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `send_message`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form mesaj <form_id>`
  - `form_id`: Yayınlanacak formun ID'si (yazarken öneriler görünür)
- **Örnek sonuç (statik fixture):**
  - **✅ Form Mesajı Gönderildi**
  - - `mod-1` ID'li formun butonu <#2002> kanalına gönderildi.
  - - Form: Moderatör Alım Formu
  - - Kanal: <#2002>

#### `f.form olustur`
**📝 form olustur 📝**
Yeni bir özel form oluşturur (kayıt, rol başvurusu veya itiraf formu).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.form [olustur|create] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `create`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form olustur <form_id> <baslik> <form_turu: Normal / Yalnız Log|Rol Seçim Formu|Otomatik Yayın (İtiraf vb.)> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]` (boş → panel/kullanım açılır)
  - `form_id`: Formun benzersiz ID'si (ör. itiraf, kayit)
  - `baslik`: Form panelinde görünen başlık
  - `form_turu`: Form türü: yalnız log, rol seçimi veya otomatik yayın
  - `soru_1`: Formun 1. sorusu (zorunlu)
  - `hedef_kanal`: Başvuruların/logların gideceği kanal (log ve rol formları için zorunlu)
  - `soru_2`: Formun 2. sorusu (isteğe bağlı)
  - `soru_3`: Formun 3. sorusu (isteğe bağlı)
  - `soru_4`: Formun 4. sorusu (isteğe bağlı)
  - `soru_5`: Formun 5. sorusu (isteğe bağlı)
  - `hedef_roller`: Rol seçimi formu için rol ID'leri (virgülle ayrılmış, en fazla 5; ör. 123456789012345678)
  - `yayin_kanali`: Otomatik yayın formu için yayın kanalı
- **Örnek sonuç (statik fixture):**
  - **✅ Form Oluşturuldu**
  - - **Moderatör Alım Formu** formu başarıyla oluşturuldu. Formu göndermek için `/form mesaj` komutunu kullanın.
  - - Form ID: `mod-1`
  - - Soru Sayısı: 3
  - - Hedef Kanal: <#2003>
  - - Yayın Kanalı: <#2002>

#### `f.form sablon`
**📝 form sablon 📝**
Installs the ready-made appeal form (case number, reason, evidence questions).

        Creates the appeals category, the staff review log channel and
        the ``appeal-1`` form, then posts the form button in the log
        channel. Appeals always go through staff review (approve /
        reject buttons, decision DM to the author).

**Usage:** `/form sablon` • `{prefix}form sablon`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.form [sablon|template] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `template`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form sablon`

#### `f.form sil`
**📝 form sil 📝**
Bir formu ve sorularını veritabanından siler

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.form [sil|delete] <form_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `delete`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form sil <form_id>`
  - `form_id`: Silinecek formun ID'si (yazarken öneriler görünür)
- **Örnek sonuç (statik fixture):**
  - **🗑️ Form Silindi**
  - - `mod-1` ID'li form veritabanından kaldırıldı.
  - - Form: `mod-1` — Moderatör Alım Formu

#### `f.form_create`
**📝 form_create 📝**
Yeni bir özel form oluşturur (metin kısayolu)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `form_olustur`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Form Oluşturuldu**
  - - **Moderatör Alım Formu** formu başarıyla oluşturuldu. Formu göndermek için `/form mesaj` komutunu kullanın.
  - - Form ID: `mod-1`
  - - Soru Sayısı: 3
  - - Hedef Kanal: <#2003>
  - - Yayın Kanalı: <#2002>

#### `f.form_delete`
**📝 form_delete 📝**
Bir formu ve sorularını veritabanından siler (metin kısayolu)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[form_delete|form_sil] <form_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `form_sil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🗑️ Form Silindi**
  - - `mod-1` ID'li form veritabanından kaldırıldı.
  - - Form: `mod-1` — Moderatör Alım Formu

#### `f.form_send_message`
**📝 form_send_message 📝**
Form tetik mesajını bu kanala gönderir (metin kısayolu)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[form_send_message|form_mesaji_gonder] <form_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `form_mesaji_gonder`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Form Mesajı Gönderildi**
  - - `mod-1` ID'li formun butonu <#2002> kanalına gönderildi.
  - - Form: Moderatör Alım Formu
  - - Kanal: <#2002>

#### `f.formpanel`
**📝 formpanel 📝**
Form silme panelini açar (Select ile seç, ID yazmadan).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[formpanel|form_panel] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `form_panel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `formpanel` çalıştırıldı; sonuç gösterildi.

#### `f.forum`
**⚙️ FORUM ⚙️**
Forum kanallarını oluşturur ve yönetir
- Grup Temel İmzası: ```json
f.forum ```
- Kullanılabilir Alt Komutlar: `forum create` - Yeni bir forum kanalı oluşturur.
`forum delete` - Forum kanalını siler.
`forum post` - Forum kanalında yeni gönderi açar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/forum`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `forum` çalıştırıldı; sonuç gösterildi.

#### `f.forum create`
**⚙️ forum create ⚙️**
Yeni bir forum kanalı oluşturur.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.forum [create|olustur] <isim>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `olustur`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum create <isim>`
  - `isim`: Oluşturulacak forum kanalının adı

#### `f.forum delete`
**⚙️ forum delete ⚙️**
Forum kanalını siler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.forum [delete|sil] <forum>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `sil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum delete <forum>`
  - `forum`: Silinecek forum kanalı

#### `f.forum post`
**⚙️ forum post ⚙️**
Forum kanalında yeni gönderi açar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.forum [post|mesaj] <forum> <baslik> <icerik>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `mesaj`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum post <forum> <baslik> <icerik>`
  - `forum`: Gönderinin açılacağı forum kanalı
  - `baslik`: Gönderinin başlığı
  - `icerik`: Gönderinin ilk mesaj içeriği

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Yeni bir forum kanalı oluşturur (prefix kısayolu).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[forum_create|forum_olustur|forumkur|createforum] <isim>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `forum_olustur` `forumkur` `createforum`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `forum_create` çalıştırıldı; sonuç gösterildi.

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Forum kanalını siler (prefix kısayolu).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `forum_sil` `forumkapat` `deleteforum`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `forum_delete` çalıştırıldı; sonuç gösterildi.

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Forum kanalında yeni gönderi açar (prefix kısayolu).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `forum_mesaj` `forumpost`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `forum_post` çalıştırıldı; sonuç gösterildi.

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Forum silme panelini açar: kanal seç, adıyla onayla, sil.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[forumpanel|forum_panel|forumpaneli] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `forum_panel` `forumpaneli`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `forumpanel` çalıştırıldı; sonuç gösterildi.

#### `f.funpanel`
**🎮 funpanel 🎮**
Eğlence panelini açar: eylem+üye seçimi, 8-ball ve zar modalları.
- Sözdizimi Biçimi: ```
f.[funpanel|eglencepanel] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `eglencepanel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `funpanel` çalıştırıldı; sonuç gösterildi.

#### `f.gamble`
**💰 GAMBLE 💰**
Yazı tura ile bahis oynar.
- Grup Temel İmzası: ```json
f.gamble ```
- Kullanılabilir Alt Komutlar: `gamble blackjack` - Blackjack oynar.
`gamble gamble` - Yazı tura ile bahis oynar.
`gamble highlow` - Yüksek-düşük kart oyunu oynar.
`gamble roulette` - Rulet oynar.
`gamble scratch` - Kazı kazan kartı açar.
`gamble slots` - Slot makinesinde bahis oynar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/gamble`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble` çalıştırıldı; sonuç gösterildi.

#### `f.gamble blackjack`
**💰 gamble blackjack 💰**
Blackjack oynar.
- Sözdizimi Biçimi: ```
f.gamble [blackjack|bj] [bahis]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `bj`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble blackjack [bahis]` (boş → panel/kullanım açılır)
  - `bahis`: Bahis miktarı: sayı, all veya half

#### `f.gamble gamble`
**💰 gamble gamble 💰**
Yazı tura ile bahis oynar.
- Sözdizimi Biçimi: ```
f.gamble [gamble|cfg] [secim] [bahis]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `cfg`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble gamble [secim: Yazı|Tura] [bahis]` (boş → panel/kullanım açılır)
  - `secim`: Tahmininiz: heads (yazı) veya tails (tura)
  - `bahis`: Bahis miktarı: sayı, all veya half

#### `f.gamble highlow`
**💰 gamble highlow 💰**
Yüksek-düşük kart oyunu oynar.
- Sözdizimi Biçimi: ```
f.gamble [highlow|hl] [bahis]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `hl`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble highlow [bahis]` (boş → panel/kullanım açılır)
  - `bahis`: Bahis miktarı: sayı, all veya half

#### `f.gamble roulette`
**💰 gamble roulette 💰**
Rulet oynar.
- Sözdizimi Biçimi: ```
f.gamble roulette [tahmin] [bahis]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble roulette [tahmin] [bahis]` (boş → panel/kullanım açılır)
  - `tahmin`: Tahmin: red, black, green veya 0-36 arası sayı
  - `bahis`: Bahis miktarı: sayı, all veya half

#### `f.gamble scratch`
**💰 gamble scratch 💰**
Kazı kazan kartı açar.
- Sözdizimi Biçimi: ```
f.gamble scratch ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble scratch`

#### `f.gamble slots`
**💰 gamble slots 💰**
Slot makinesinde bahis oynar.
- Sözdizimi Biçimi: ```
f.gamble slots [bahis]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble slots [bahis]` (boş → panel/kullanım açılır)
  - `bahis`: Bahis miktarı: sayı, all veya half

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Çekilişleri başlatır ve yönetir
- Grup Temel İmzası: ```json
f.[giveaway|gway|cekilis] ```
- Kullanılabilir Alt Komutlar: `giveaway edit` - Edits an active giveaway before it ends.
`giveaway end` - Ends an active giveaway early.
`giveaway list` - Bu sunucudaki aktif çekilişleri listeler.
`giveaway reroll` - Bitmiş bir çekiliş için yeniden kazanan seçer
`giveaway start` - Aktif kanalda çekiliş başlatır.

- Kısayol Takma Adları: `gway` `cekilis`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/giveaway`
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Çekiliş başlatıldı; katılım için tepki bırakın.

#### `f.giveaway edit`
**🎉 giveaway edit 🎉**
Edits an active giveaway before it ends.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`. At least one of duration,
winners_count or prize must be given. `duration` is the new TOTAL
duration measured from when the giveaway was created, not from now;
if that total has already elapsed the edit is rejected and nothing
changes. A finished giveaway cannot be edited.

**Usage:** `{prefix}giveaway edit <message_id> [duration] [winners_count] [prize]` • `/giveaway edit message_id:<id> duration:<1h> prize:<Prize>`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.giveaway edit <message_id> [duration] [winners_count] [prize_type] [prize_amount] [prize]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway edit <message_id> [duration] [winners_count] [prize_type: Yalnızca metin|Coin|XP] [prize_amount] [prize]` (boş → panel/kullanım açılır)
  - `message_id`: Zorunlu. Başlatma onayından ya da /giveaway list'ten mesaj ID'si (yazarken öneriler görünür)
  - `duration`: Çekiliş süresi (örn. 30s, 15m, 2h, 1d)
  - `winners_count`: Kaç kazanan seçilecek (varsayılan 1)
  - `prize_type`: Ödül tipi: yalnızca metin veya her kazananı ödenecek coin/XP
  - `prize_amount`: Her kazananı ödenecek coin veya XP miktarı (yalnız coins/xp tipinde)
  - `prize`: Verilecek ödül

#### `f.giveaway end`
**🎉 giveaway end 🎉**
Ends an active giveaway early.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.giveaway end <message_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway end <message_id>`
  - `message_id`: Zorunlu. Mesaj ID başlatma onayından veya /giveaway list'ten alınır (yazarken öneriler görünür)
- **Örnek sonuç (statik fixture):**
  - **🎊 ÇEKİLİŞ SONA ERDİ**
  - - Ödül: **Nitro**
  - - Kazanan(lar): <@1003>
  - - Katılımcı Sayısı: 12
  - - 🎉 Tebrikler <@1003>! **Nitro** çekilişini kazandınız!

#### `f.giveaway list`
**🎉 giveaway list 🎉**
Bu sunucudaki aktif çekilişleri listeler.
- Sözdizimi Biçimi: ```
f.giveaway list ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway list`
- **Örnek sonuç (statik fixture):**
  - **🎊 Aktif Sunucu Çekilişleri**
  - - Kanal: <#2001>
  - - Bitiş: örnek tarih
  - - `Mesaj ID: 88001`
  - - Kazanan: 1

#### `f.giveaway reroll`
**🎉 giveaway reroll 🎉**
Bitmiş bir çekiliş için yeniden kazanan seçer

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.giveaway reroll [message_id]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway reroll [message_id]` (boş → panel/kullanım açılır)
  - `message_id`: Yeniden çekilecek çekiliş mesajının ID'si (yazarken geçmiş çekilişler gelir)
- **Örnek sonuç (statik fixture):**
  - **🎉 Yeni Kazanan**
  - - **Nitro** için yeni kazanan <@1003>.

#### `f.giveaway start`
**🎉 giveaway start 🎉**
Aktif kanalda çekiliş başlatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.giveaway start [duration] [prize] [winners_count=1] [prize_type=text] [prize_amount=0]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway start [duration] [prize] [winners_count] [prize_type: Yalnızca metin|Coin|XP] [prize_amount]` (boş → panel/kullanım açılır)
  - `duration`: Çekiliş süresi (örn. 30s, 15m, 2h, 1d)
  - `prize`: Verilecek ödül
  - `winners_count`: Kaç kazanan seçilecek (varsayılan 1)
  - `prize_type`: Ödül tipi: yalnızca metin veya her kazananı ödenecek coin/XP
  - `prize_amount`: Her kazananı ödenecek coin veya XP miktarı (yalnız coins/xp tipinde)
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Katılmak için 🎉 tepkisine basın!
  - - Ödül: **Nitro**
  - - Bitiş: örnek tarih
  - - Kazanan sayısı: **1**

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Çekiliş başlatma panelini açar (buton -> form -> onay).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[giveawaypanel|cekilispanel] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `cekilispanel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş Başlat**
  - - Aşağıdaki butona tıklayın, süre ve ödülü formda yazın, onayın ve çekiliş başlasın. Komut veya süre biçimi yazmanız gerekmez.
  - - Kanal: <#2001>

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[givemoney|ecogive|mint] [target] [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ecogive` `mint`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `givemoney` çalıştırıldı; sonuç gösterildi.

#### `f.help`
**📜 help 📜**
Yardım panelini açar.
- Sözdizimi Biçimi: ```
f.[help|h] [command]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `h`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/help [command]` (boş → panel/kullanım açılır)
  - `command`: Detayı gösterilecek komut (boş bırakılırsa ana panel açılır)
- **Örnek sonuç (statik fixture):**
  - **❓ Yardım**
  - - Komut listesi ve kategori secimi acildi.

#### `f.highfive`
**🎮 highfive 🎮**
Birine çak yapar.
- Sözdizimi Biçimi: ```
f.highfive [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `highfive` çalıştırıldı; sonuç gösterildi.

#### `f.howaustic`
**🎮 howaustic 🎮**
Birinin otizm ölçümünü yapar.
- Sözdizimi Biçimi: ```
f.[howaustic|howautistic] [user]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `howautistic`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `howaustic` çalıştırıldı; sonuç gösterildi.

#### `f.howgay`
**🎮 howgay 🎮**
Birinin 'gay' ölçümünü yapar.
- Sözdizimi Biçimi: ```
f.howgay [user]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `howgay` çalıştırıldı; sonuç gösterildi.

#### `f.hug`
**🎮 hug 🎮**
Birine sarılır.
- Sözdizimi Biçimi: ```
f.hug [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `hug` çalıştırıldı; sonuç gösterildi.

#### `f.inventory`
**💰 INVENTORY 💰**
Envanterinizi gösterir.
- Grup Temel İmzası: ```json
f.[inventory|inv] [kullanici]```
- Kullanılabilir Alt Komutlar: `inventory use` - Envanterdeki kullanılabilir öğeyi kullanır.

- Kısayol Takma Adları: `inv`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/inventory [kullanici]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **🎒 Envanter**
  - - 🗡️ Demir Kılıç x1

#### `f.inventory use`
**💰 inventory use 💰**
Envanterdeki kullanılabilir öğeyi kullanır.
- Sözdizimi Biçimi: ```
f.inventory use [esya]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/inventory use [esya]` (boş → panel/kullanım açılır)
  - `esya`: Kullanılacak eşya: padlock veya scratch_card

#### `f.invite`
**⭐ INVITE ⭐**
Davet liderlik tablosunu ve davet sayınızı gösterir.
- Grup Temel İmzası: ```json
f.invite ```
- Kullanılabilir Alt Komutlar: `invite count` - Bir üyenin geçerli davet sayısını gösterir.
`invite leaderboard` - En çok üyeyi kimin davet ettiğini gösterir.
`invite reward_add` - Bir davet eşiğinde başarı rol ödülü tanımlar.
`invite reward_list` - Davet başarı rol ödüllerini listeler.
`invite reward_remove` - Bir davet başarı rol ödülünü kaldırır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/invite`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `invite` çalıştırıldı; sonuç gösterildi.

#### `f.invite count`
**⭐ invite count ⭐**
Bir üyenin geçerli davet sayısını gösterir.
- Sözdizimi Biçimi: ```
f.invite count [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/invite count [member]` (boş → panel/kullanım açılır)
  - `member`: Sorgulanacak üye (varsayılan: siz)

#### `f.invite leaderboard`
**⭐ invite leaderboard ⭐**
En çok üyeyi kimin davet ettiğini gösterir.
- Sözdizimi Biçimi: ```
f.invite leaderboard ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/invite leaderboard`

#### `f.invite reward_add`
**⭐ invite reward_add ⭐**
Bir davet eşiğinde başarı rol ödülü tanımlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.invite reward_add [threshold] [role]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/invite reward_add [threshold] [role]` (boş → panel/kullanım açılır)
  - `threshold`: Gerekli en az geçerli davet sayısı
  - `role`: Bu eşikte verilecek rol

#### `f.invite reward_list`
**⭐ invite reward_list ⭐**
Davet başarı rol ödüllerini listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.invite [reward_list|rewards] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `rewards`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/invite reward_list`

#### `f.invite reward_remove`
**⭐ invite reward_remove ⭐**
Bir davet başarı rol ödülünü kaldırır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.invite reward_remove [threshold]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/invite reward_remove [threshold]` (boş → panel/kullanım açılır)
  - `threshold`: Kaldırılacak davet eşiği

#### `f.iq`
**🎮 iq 🎮**
Birinin IQ'sunu ölçer.
- Sözdizimi Biçimi: ```
f.iq [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `iq` çalıştırıldı; sonuç gösterildi.

#### `f.joingate`
**🛡️ JOINGATE 🛡️**
Yeni üyeleri katılımda denetler: hesap yaşı, avatar, isim desenleri ve ani artışlar.
- Grup Temel İmzası: ```json
f.joingate ```
- Kullanılabilir Alt Komutlar: `joingate action` - Engellenen katılımların bekletilip bekletilmeyeceğini ya da atılacağını seçer.
`joingate age` - Katılımlar için en küçük hesap yaşını ayarlar.
`joingate avatar` - Varsayılan avatar filtresini açar ya da kapatır.
`joingate disable` - Bu sunucu için katılım kapısını kapatır.
`joingate enable` - Bu sunucu için katılım kapısını açar.
`joingate holdrole` - Bekletilen üyelere verilen karantina rolünü ayarlar.
`joingate holds` - Katılım kapısı tarafından bekletilen üyeleri listeler.
`joingate pattern` - Engellenen isim desenlerini ekler, kaldırır ya da listeler.
`joingate release` - Bekletilen bir üyeyi katılım kapısından serbest bırakır.
`joingate spike` - Ani artış korumasını açar ya da kapatır ve ayarlar.
`joingate status` - Geçerli katılım kapısı ayarlarını gösterir.
`joingate verify` - Yeni üyelerin kapı kanalında bir doğrulama butonuna basmasını sağlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/joingate`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `joingate` çalıştırıldı; sonuç gösterildi.

#### `f.joingate action`
**🛡️ joingate action 🛡️**
Engellenen katılımların bekletilip bekletilmeyeceğini ya da atılacağını seçer.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate action [value]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate action [value: yetkililerin incelemesi için bekletiliyor|sunucudan atılıyor]` (boş → panel/kullanım açılır)
  - `value`: Engellenen katılımda ne olacağı: beklet ya da at

#### `f.joingate age`
**🛡️ joingate age 🛡️**
Katılımlar için en küçük hesap yaşını ayarlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate age <days>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate age <days>`
  - `days`: Gün cinsinden en küçük hesap yaşı (0 filtreyi kapatır)

#### `f.joingate avatar`
**🛡️ joingate avatar 🛡️**
Varsayılan avatar filtresini açar ya da kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate avatar [action]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate avatar [action: Aç|Kapat]` (boş → panel/kullanım açılır)
  - `action`: Filtreyi etkinleştirin ya da devre dışı bırakın

#### `f.joingate disable`
**🛡️ joingate disable 🛡️**
Bu sunucu için katılım kapısını kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate disable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate disable`

#### `f.joingate enable`
**🛡️ joingate enable 🛡️**
Bu sunucu için katılım kapısını açar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate enable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate enable`

#### `f.joingate holdrole`
**🛡️ joingate holdrole 🛡️**
Bekletilen üyelere verilen karantina rolünü ayarlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate holdrole [role]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate holdrole [role]` (boş → panel/kullanım açılır)
  - `role`: Serbest bırakılacak bekletilmiş üye

#### `f.joingate holds`
**🛡️ joingate holds 🛡️**
Katılım kapısı tarafından bekletilen üyeleri listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate holds ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate holds`

#### `f.joingate pattern`
**🛡️ joingate pattern 🛡️**
Engellenen isim desenlerini ekler, kaldırır ya da listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate pattern [action] [pattern]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate pattern [action: Desen ekle|Deseni kaldır|Desenleri listele] [pattern]` (boş → panel/kullanım açılır)
  - `action`: İsim desenlerini ekleyin, kaldırın ya da listeleyin
  - `pattern`: Eklenecek ya da kaldırılacak isim deseni

#### `f.joingate release`
**🛡️ joingate release 🛡️**
Bekletilen bir üyeyi katılım kapısından serbest bırakır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate release [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate release [member]` (boş → panel/kullanım açılır)
  - `member`: Serbest bırakılacak bekletilmiş üye

#### `f.joingate spike`
**🛡️ joingate spike 🛡️**
Ani artış korumasını açar ya da kapatır ve ayarlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate spike [action] [threshold] [window] [pause]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate spike [action: Aç|Kapat] [threshold] [window] [pause]` (boş → panel/kullanım açılır)
  - `action`: Filtreyi etkinleştirin ya da devre dışı bırakın
  - `threshold`: Duraklatmayı tetikleyen, pencere içindeki katılım sayısı
  - `window`: Ani artış penceresi (saniye)
  - `pause`: Duraklatma süresi (saniye)

#### `f.joingate status`
**🛡️ joingate status 🛡️**
Geçerli katılım kapısı ayarlarını gösterir.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate status ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate status`

#### `f.joingate verify`
**🛡️ joingate verify 🛡️**
Yeni üyelerin kapı kanalında bir doğrulama butonuna basmasını sağlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.joingate verify [action] [channel] [role] [hold_seconds] [remind_seconds]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/joingate verify [action: Aç|Kapat] [channel] [role] [hold_seconds] [remind_seconds]` (boş → panel/kullanım açılır)
  - `action`: Filtreyi etkinleştirin ya da devre dışı bırakın
  - `channel`: Doğrulama butonunun gönderileceği kapı kanalı
  - `role`: Doğrulama sonrası verilecek rol
  - `hold_seconds`: Yeni üyenin doğrulama süresi dolmadan bekleyebileceği saniye (0 = hiç)
  - `remind_seconds`: Katılımdan kaç saniye sonra tek hatırlatma DM’i gönderileceği (0 = yok)

#### `f.joke`
**🎮 joke 🎮**
Rastgele bir şaka yapar.
- Sözdizimi Biçimi: ```
f.joke ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **😄 Şaka**
  - - Rastgele bir şaka gönderildi.

#### `f.kanal`
**🔨 KANAL 🔨**
Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- Grup Temel İmzası: ```json
f.kanal ```
- Kullanılabilir Alt Komutlar: `kanal nuke` - Kanalı klonlayıp eski kanalı silerek sıfırlar
`kanal olustur` - Sunucuda yeni bir metin kanalı oluşturur
`kanal sil` - Belirtilen metin kanalını kalıcı olarak siler
`kanal slowmode` - Kanalın yavaş mod (slowmode) süresini ayarlar

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/kanal`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `kanal` çalıştırıldı; sonuç gösterildi.

#### `f.kanal nuke`
**🔨 kanal nuke 🔨**
Kanalı klonlayıp eski kanalı silerek sıfırlar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kanal nuke [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal nuke [channel]` (boş → panel/kullanım açılır)
  - `channel`: Sıfırlanacak kanal (boş bırakılırsa bu kanal)

#### `f.kanal olustur`
**🔨 kanal olustur 🔨**
Sunucuda yeni bir metin kanalı oluşturur

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kanal [olustur|create_channel] <channel_name>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `create_channel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal olustur <channel_name>`
  - `channel_name`: Oluşturulacak metin kanalının adı

#### `f.kanal sil`
**🔨 kanal sil 🔨**
Belirtilen metin kanalını kalıcı olarak siler

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kanal [sil|delete_channel] <channel>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `delete_channel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal sil <channel>`
  - `channel`: Silinecek metin kanalı

#### `f.kanal slowmode`
**🔨 kanal slowmode 🔨**
Kanalın yavaş mod (slowmode) süresini ayarlar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kanal [slowmode|yavasmod|slow] [seconds=0] [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `yavasmod` `slow`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal slowmode [seconds] [channel]` (boş → panel/kullanım açılır)
  - `seconds`: Bekleme süresi saniye cinsinden ya da 'off'
  - `channel`: Ayarın uygulanacağı kanal (boş bırakılırsa bu kanal)

#### `f.kayit`
**🔨 KAYIT 🔨**
Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- Grup Temel İmzası: ```json
f.kayit ```
- Kullanılabilir Alt Komutlar: `kayit liste` - Sunucunun moderasyon işlem geçmişini listeler.
`kayit uyari-sil` - Tek bir uyarı kaydını sistemden siler
`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/kayit`
- **Örnek sonuç (statik fixture):**
  - **📝 Kayıt**
  - - Moderasyon kayıtları grubu; geçmiş için `kayit liste`, uyarılar için `kayit uyarilar` kullanın.

#### `f.kayit liste`
**🔨 kayit liste 🔨**
Sunucunun moderasyon işlem geçmişini listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kayit [liste|modlogs|history|modlog] [user] [limit=10] [donem=hepsi]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `modlogs` `history` `modlog`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit liste [user] [limit] [donem: 7g|30g|hepsi]` (boş → panel/kullanım açılır)
  - `user`: Yalnızca bu üyeye ait kayıtları göster
  - `limit`: Gösterilecek kayıt sayısı (en fazla 25)
  - `donem`: Dönem filtresi: 7g, 30g veya hepsi
- **Örnek sonuç (statik fixture):**
  - **📜 Mod Log — alex**
  - - **warn** • 2026-12-01 12:00
  - - › Yetkili: deniz • Hedef: <@1003>
  - - › Sebep: örnek sebep
  - - Boş durum: Hiçbir kayıt bulunamadı.

#### `f.kayit uyari-sil`
**🔨 kayit uyari-sil 🔨**
Tek bir uyarı kaydını sistemden siler

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kayit [uyari-sil|clearwarn] <warn_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `clearwarn`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit uyari-sil <warn_id>`
  - `warn_id`: Silinecek uyarının numarası (`/kayit uyarilar` çıktısındaki #ID)

#### `f.kayit uyarilar`
**🔨 kayit uyarilar 🔨**
Bir üyenin uyarı kayıtlarını listeler

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kayit [uyarilar|warns|warnlist] [user]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `warns` `warnlist`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit uyarilar [user]` (boş → panel/kullanım açılır)
  - `user`: Uyarıları listelenecek üye (boş bırakılırsa seçim paneli açılır)
- **Örnek sonuç (statik fixture):**
  - **📋 alex — Uyarılar (1 toplam)**
  - - **#7** — örnek sebep
  - - › Yetkili: deniz • 2026-12-01
  - - Boş durum: Bu kullanıcının uyarısı yok.

#### `f.kick`
**🔨 kick 🔨**
Bir üyeyi sunucudan atar (kick)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.kick [user] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kick [user] [reason]` (boş → panel/kullanım açılır)
  - `user`: Sunucudan atılacak üye (boş bırakılırsa seçim paneli açılır)
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır
- **Örnek sonuç (statik fixture):**
  - **👢 Üye uzaklaştırıldı**
  - - alex sunucudan uzaklaştırıldı. Sebep: örnek sebep

#### `f.kiss`
**🎮 kiss 🎮**
Birini öper.
- Sözdizimi Biçimi: ```
f.kiss [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `kiss` çalıştırıldı; sonuç gösterildi.

#### `f.language`
**⚙️ language ⚙️**
Dil panelini açar (yalnızca size görünür).
- Sözdizimi Biçimi: ```
f.[language|dil] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `dil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/language`
- **Örnek sonuç (statik fixture):**
  - **🌐 Dil**
  - - Dil tercihiniz kaydedildi.

#### `f.laugh`
**🎮 laugh 🎮**
Güler.
- Sözdizimi Biçimi: ```
f.laugh [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `laugh` çalıştırıldı; sonuç gösterildi.

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- Grup Temel İmzası: ```json
f.leaderboard ```
- Kullanılabilir Alt Komutlar: `leaderboard voice` - Ses süresi liderlik tablosunu gösterir.
`leaderboard xp` - XP liderlik tablosunu gösterir.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/leaderboard`
- **Örnek sonuç (statik fixture):**
  - **🏆 Liderlik Tablosu**
  - - Kullanım: `/leaderboard xp` veya `/leaderboard voice`

#### `f.leaderboard voice`
**⭐ leaderboard voice ⭐**
Ses süresi liderlik tablosunu gösterir.
- Sözdizimi Biçimi: ```
f.leaderboard voice ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/leaderboard voice`
- **Örnek sonuç (statik fixture):**
  - **🏆 Ses Süresi Liderlik Tablosu**
  - - **#1** deniz — `12s 30dk`
  - - **#2** alex — `9s 15dk`
  - - **#3** mayasem — `7s 05dk`

#### `f.leaderboard xp`
**⭐ leaderboard xp ⭐**
XP liderlik tablosunu gösterir.
- Sözdizimi Biçimi: ```
f.leaderboard xp ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/leaderboard xp`
- **Örnek sonuç (statik fixture):**
  - **🏆 XP Liderlik Tablosu**
  - - **#1** mayasem — `1.250 XP`
  - - **#2** alex — `980 XP`
  - - **#3** deniz — `640 XP`

#### `f.level`
**⭐ LEVEL ⭐**
Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- Grup Temel İmzası: ```json
f.level ```
- Kullanılabilir Alt Komutlar: `level add` - Bir üyeye manuel XP ekler.
`level channel_remove` - Seviye atlama duyurularını kapatır.
`level channel_set` - Seviye atlama duyuruları için kanal ayarlar.
`level ignore_add` - Bir kanalı XP kazanımından muaf tutar.
`level ignore_remove` - Bir kanalın XP muafiyetini kaldırır.
`level multiplier_add` - Bir role XP çarpanı ekler.
`level multiplier_list` - Tanımlı XP çarpanlarını listeler.
`level multiplier_remove` - Bir rolün XP çarpanını kaldırır.
`level rank_bg` - Rank kartı arka planını web üzerinden değiştirmek için geçici bağlantı oluşturur.
`level rank_color` - Rank kartı tema rengini değiştirir.
`level remove` - Bir üyeden manuel XP siler.
`level reward_add` - Bir seviye için rol ödülü tanımlar.
`level reward_list` - Tanımlı seviye rol ödüllerini listeler.
`level reward_remove` - Bir seviyenin rol ödülünü kaldırır.
`level xp_rate_set` - Sunucunun mesaj başına XP aralığını ayarlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/level`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level add`
**⭐ level add ⭐**
Bir üyeye manuel XP ekler.

🔒 Bu komutu yalnızca sunucu yöneticileri kullanabilir.
- Sözdizimi Biçimi: ```
f.level add <member> <amount>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level add <member> <amount>`
  - `member`: XP eklenecek üye
  - `amount`: Eklenecek XP miktarı (0'dan büyük)

#### `f.level channel_remove`
**⭐ level channel_remove ⭐**
Seviye atlama duyurularını kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level channel_remove ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level channel_remove`

#### `f.level channel_set`
**⭐ level channel_set ⭐**
Seviye atlama duyuruları için kanal ayarlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level channel_set <channel>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level channel_set <channel>`
  - `channel`: Seviye atlama mesajlarının gönderileceği kanal

#### `f.level ignore_add`
**⭐ level ignore_add ⭐**
Bir kanalı XP kazanımından muaf tutar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level [ignore_add|ignore] [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ignore`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level ignore_add [channel]` (boş → panel/kullanım açılır)
  - `channel`: XP kazanımından muaf tutulacak kanal (boşsa bu kanal)

#### `f.level ignore_remove`
**⭐ level ignore_remove ⭐**
Bir kanalın XP muafiyetini kaldırır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level [ignore_remove|unignore] [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `unignore`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level ignore_remove [channel]` (boş → panel/kullanım açılır)
  - `channel`: XP muafiyeti kaldırılacak kanal (boşsa bu kanal)

#### `f.level multiplier_add`
**⭐ level multiplier_add ⭐**
Bir role XP çarpanı ekler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level multiplier_add <role> <multiplier>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_add <role> <multiplier>`
  - `role`: Çarpan uygulanacak rol
  - `multiplier`: XP çarpanı (0'dan büyük, örn. 1.5)

#### `f.level multiplier_list`
**⭐ level multiplier_list ⭐**
Tanımlı XP çarpanlarını listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level multiplier_list ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_list`

#### `f.level multiplier_remove`
**⭐ level multiplier_remove ⭐**
Bir rolün XP çarpanını kaldırır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level multiplier_remove <role>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_remove <role>`
  - `role`: Çarpanı kaldırılacak rol

#### `f.level rank_bg`
**⭐ level rank_bg ⭐**
Rank kartı arka planını web üzerinden değiştirmek için geçici bağlantı oluşturur.
- Sözdizimi Biçimi: ```
f.level rank_bg ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level rank_bg`

#### `f.level rank_color`
**⭐ level rank_color ⭐**
Rank kartı tema rengini değiştirir.
- Sözdizimi Biçimi: ```
f.level rank_color <hex_code>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level rank_color <hex_code>`
  - `hex_code`: Tema rengi HEX kodu (örn. #FF5733 veya #F53)

#### `f.level remove`
**⭐ level remove ⭐**
Bir üyeden manuel XP siler.

🔒 Bu komutu yalnızca sunucu yöneticileri kullanabilir.
- Sözdizimi Biçimi: ```
f.level remove <member> <amount>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level remove <member> <amount>`
  - `member`: XP silinecek üye
  - `amount`: Silinecek XP miktarı (0'dan büyük)

#### `f.level reward_add`
**⭐ level reward_add ⭐**
Bir seviye için rol ödülü tanımlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level [reward_add|add_reward|reward] [level] [role]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `add_reward` `reward`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_add [level] [role]` (boş → panel/kullanım açılır)
  - `level`: Ödülün verileceği seviye
  - `role`: Seviyede verilecek rol
- **Örnek sonuç (statik fixture):**
  - **Rol Ödülü Tanımlandı**
  - - Seviye **10** ödülü <@&4003> olarak ayarlandı.

#### `f.level reward_list`
**⭐ level reward_list ⭐**
Tanımlı seviye rol ödüllerini listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level [reward_list|rewards] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `rewards`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_list`
- **Örnek sonuç (statik fixture):**
  - **Seviye Rol Ödülleri**
  - - • **Seviye 10** ➡️ <@&4003>
  - - • **Seviye 20** ➡️ <@&4002>

#### `f.level reward_remove`
**⭐ level reward_remove ⭐**
Bir seviyenin rol ödülünü kaldırır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level [reward_remove|remove_reward] [level]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `remove_reward`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_remove [level]` (boş → panel/kullanım açılır)
  - `level`: Ödülü kaldırılacak seviye
- **Örnek sonuç (statik fixture):**
  - **Rol Ödülü Kaldırıldı**
  - - Seviye **10** için tanımlı rol ödülü silindi.

#### `f.level xp_rate_set`
**⭐ level xp_rate_set ⭐**
Sunucunun mesaj başına XP aralığını ayarlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.level xp_rate_set <min_xp> <max_xp>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level xp_rate_set <min_xp> <max_xp>`
  - `min_xp`: Mesaj başına en az kazanılacak XP
  - `max_xp`: Mesaj başına en çok kazanılacak XP

#### `f.lick`
**🎮 lick 🎮**
Birini yalar.
- Sözdizimi Biçimi: ```
f.lick [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `lick` çalıştırıldı; sonuç gösterildi.

#### `f.log`
**⚙️ LOG ⚙️**
Log sistemi kurulum panelini açar. Kanallar ve anahtarlar web panelinde de var.
- Grup Temel İmzası: ```json
f.log ```
- Kullanılabilir Alt Komutlar: `log app` - Başvuru logları şalterlerini aç/kapat (alt komutlar: accept/create/reject).
`log invite` - Davet logları şalterlerini aç/kapat (alt komutlar: create/use).
`log mod` - Moderasyon logları şalterlerini aç/kapat (alt komutlar: channel/msg/role).
`log oda` - Oda logları şalterlerini aç/kapat (alt komutlar: create/delete/update).
`log role` - Rol logları şalterlerini aç/kapat (alt komutlar: add/remove).
`log server` - Sunucu logları şalterlerini aç/kapat (alt komutlar: emoji/perm/role/update).
`log set` - Bir log türü için kanal ayarlar (türler: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
`log text` - Mesaj logları şalterlerini aç/kapat (alt komutlar: delete/edit).
`log ticket` - Ticket logları şalterlerini aç/kapat (alt komutlar: close/create).
`log voice` - Ses logları şalterlerini aç/kapat (alt komutlar: camera/join/stream/switch).
`log warn` - Uyarı logları şalterlerini aç/kapat (alt komutlar: add/remove).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log` çalıştırıldı; sonuç gösterildi.

#### `f.log app`
**⚙️ LOG APP ⚙️**
Başvuru logları şalterlerini aç/kapat (alt komutlar: accept/create/reject).
- Grup Temel İmzası: ```json
f.log app ```
- Kullanılabilir Alt Komutlar: `log app accept` - Başvuru kabul şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log app create` - Başvuru oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log app reject` - Başvuru red şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log app accept`
**⚙️ log app accept ⚙️**
Başvuru kabul şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log app accept <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log app create`
**⚙️ log app create ⚙️**
Başvuru oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log app create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log app reject`
**⚙️ log app reject ⚙️**
Başvuru red şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log app reject <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log invite`
**⚙️ LOG INVITE ⚙️**
Davet logları şalterlerini aç/kapat (alt komutlar: create/use).
- Grup Temel İmzası: ```json
f.log invite ```
- Kullanılabilir Alt Komutlar: `log invite create` - Davet oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log invite use` - Davet kullanma şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log invite create`
**⚙️ log invite create ⚙️**
Davet oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log invite create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log invite use`
**⚙️ log invite use ⚙️**
Davet kullanma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log invite use <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log mod`
**⚙️ LOG MOD ⚙️**
Moderasyon logları şalterlerini aç/kapat (alt komutlar: channel/msg/role).
- Grup Temel İmzası: ```json
f.log mod ```
- Kullanılabilir Alt Komutlar: `log mod avatar` - Açıklama yok.
`log mod channel` - Yetkili kanal oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log mod msg` - Yetkili başkasının mesajını silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log mod nick` - Açıklama yok.
`log mod role` - Yetkili rol verme/alma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log mod thread` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log mod avatar`
**⚙️ log mod avatar ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.log mod avatar <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log mod channel`
**⚙️ log mod channel ⚙️**
Yetkili kanal oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log mod channel <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log mod msg`
**⚙️ log mod msg ⚙️**
Yetkili başkasının mesajını silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log mod msg <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log mod nick`
**⚙️ log mod nick ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.log mod nick <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log mod role`
**⚙️ log mod role ⚙️**
Yetkili rol verme/alma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log mod role <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log mod thread`
**⚙️ log mod thread ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.log mod thread <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log oda`
**⚙️ LOG ODA ⚙️**
Oda logları şalterlerini aç/kapat (alt komutlar: create/delete/update).
- Grup Temel İmzası: ```json
f.log oda ```
- Kullanılabilir Alt Komutlar: `log oda create` - Oda oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log oda delete` - Oda silinme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log oda update` - Oda güncelleme şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log oda create`
**⚙️ log oda create ⚙️**
Oda oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log oda create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log oda delete`
**⚙️ log oda delete ⚙️**
Oda silinme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log oda delete <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log oda update`
**⚙️ log oda update ⚙️**
Oda güncelleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log oda update <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log role`
**⚙️ LOG ROLE ⚙️**
Rol logları şalterlerini aç/kapat (alt komutlar: add/remove).
- Grup Temel İmzası: ```json
f.log role ```
- Kullanılabilir Alt Komutlar: `log role add` - Rol verilme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log role remove` - Rol alınma şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log role add`
**⚙️ log role add ⚙️**
Rol verilme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log role add <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log role remove`
**⚙️ log role remove ⚙️**
Rol alınma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log role remove <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log server`
**⚙️ LOG SERVER ⚙️**
Sunucu logları şalterlerini aç/kapat (alt komutlar: emoji/perm/role/update).
- Grup Temel İmzası: ```json
f.log server ```
- Kullanılabilir Alt Komutlar: `log server emoji` - Emoji ekleme/çıkarma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log server perm` - Kanal izinleri güncelleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log server role` - Sunucuda yeni rol oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log server update` - Sunucu ayar şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log server emoji`
**⚙️ log server emoji ⚙️**
Emoji ekleme/çıkarma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log server emoji <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log server perm`
**⚙️ log server perm ⚙️**
Kanal izinleri güncelleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log server perm <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log server role`
**⚙️ log server role ⚙️**
Sunucuda yeni rol oluşturma/silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log server role <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log server update`
**⚙️ log server update ⚙️**
Sunucu ayar şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log server update <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log set`
**⚙️ log set ⚙️**
Bir log türü için kanal ayarlar (türler: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
- Sözdizimi Biçimi: ```
f.log set <log_type> <channel>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - ✅ **Mod Log** kanalı başarıyla <#2003> olarak ayarlandı.
  - - Tür: mod (Mod) → Kanal: #mod-log

#### `f.log text`
**⚙️ LOG TEXT ⚙️**
Mesaj logları şalterlerini aç/kapat (alt komutlar: delete/edit).
- Grup Temel İmzası: ```json
f.log text ```
- Kullanılabilir Alt Komutlar: `log text delete` - Silinen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log text edit` - Düzenlenen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log text delete`
**⚙️ log text delete ⚙️**
Silinen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log text delete <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log text edit`
**⚙️ log text edit ⚙️**
Düzenlenen mesaj şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log text edit <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log ticket`
**⚙️ LOG TICKET ⚙️**
Ticket logları şalterlerini aç/kapat (alt komutlar: close/create).
- Grup Temel İmzası: ```json
f.log ticket ```
- Kullanılabilir Alt Komutlar: `log ticket close` - Ticket kapatma şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log ticket create` - Ticket oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log ticket close`
**⚙️ log ticket close ⚙️**
Ticket kapatma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log ticket close <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log ticket create`
**⚙️ log ticket create ⚙️**
Ticket oluşturma şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log ticket create <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log voice`
**⚙️ LOG VOICE ⚙️**
Ses logları şalterlerini aç/kapat (alt komutlar: camera/join/stream/switch).
- Grup Temel İmzası: ```json
f.log voice ```
- Kullanılabilir Alt Komutlar: `log voice camera` - Kamera şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log voice join` - Sese giriş/çıkış şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log voice stream` - Yayın şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log voice switch` - Kanal değiştirme şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log voice camera`
**⚙️ log voice camera ⚙️**
Kamera şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log voice camera <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log voice join`
**⚙️ log voice join ⚙️**
Sese giriş/çıkış şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log voice join <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log voice stream`
**⚙️ log voice stream ⚙️**
Yayın şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log voice stream <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log voice switch`
**⚙️ log voice switch ⚙️**
Kanal değiştirme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log voice switch <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log warn`
**⚙️ LOG WARN ⚙️**
Uyarı logları şalterlerini aç/kapat (alt komutlar: add/remove).
- Grup Temel İmzası: ```json
f.log warn ```
- Kullanılabilir Alt Komutlar: `log warn add` - Uyarı ekleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
`log warn remove` - Uyarı silme şalterini aç/kapat. Kabul değeri: `on`/`off`.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log warn add`
**⚙️ log warn add ⚙️**
Uyarı ekleme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log warn add <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.log warn remove`
**⚙️ log warn remove ⚙️**
Uyarı silme şalterini aç/kapat. Kabul değeri: `on`/`off`.
- Sözdizimi Biçimi: ```
f.log warn remove <state>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.love`
**🎮 love 🎮**
İki kullanıcı arasındaki sevgiyi ölçer.
- Sözdizimi Biçimi: ```
f.love [user] [user2]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `love` çalıştırıldı; sonuç gösterildi.

#### `f.market`
**💰 MARKET 💰**
Ekonomi mağazasındaki eşyaları listeler.
- Grup Temel İmzası: ```json
f.[market|shop|store] ```
- Kullanılabilir Alt Komutlar: `market buy` - Mağazadan bir eşya satın alır.
`market sell` - Envanterdeki bir eşyayı satar.

- Kısayol Takma Adları: `shop` `store`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/market`
- **Örnek sonuç (statik fixture):**
  - **🛒 Sunucu Mağazası**
  - - Ekipman, kalkan, ayrıcalık ve daha fazlasını satın alın.
  - - Fishing Rod 🎣 — 500 coin (`ID: fishing_rod`)
  - - Steel Pickaxe ⛏️ — 2.000 coin (`ID: pickaxe`)
  - - Gold Bank Card 💳 — 3.000 coin (`ID: bank_card`)

#### `f.market buy`
**💰 market buy 💰**
Mağazadan bir eşya satın alır.
- Sözdizimi Biçimi: ```
f.market buy [esya]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/market buy [esya]` (boş → panel/kullanım açılır)
  - `esya`: Satın alınacak eşya (market listesindeki ID; ör. fishing_rod)
- **Örnek sonuç (statik fixture):**
  - **🛒 Satın Alma Tamamlandı**
  - - **Fishing Rod 🎣** satın alındı.
  - - 🪙 Cüzdan: `750` coin

#### `f.market sell`
**💰 market sell 💰**
Envanterdeki bir eşyayı satar.
- Sözdizimi Biçimi: ```
f.market sell [esya] [adet=1]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/market sell [esya] [adet]` (boş → panel/kullanım açılır)
  - `esya`: Satılacak eşya
  - `adet`: Satılacak adet: sayı veya all

#### `f.meme`
**🎮 meme 🎮**
Reddit'ten rastgele bir meme getirir.
- Sözdizimi Biçimi: ```
f.meme ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/meme`
- **Örnek sonuç (statik fixture):**
  - **😂 Meme**
  - - Rastgele bir meme gönderildi.

#### `f.mock`
**🎮 mock 🎮**
Bir kullanıcının mesajıyla dalga geçer.
- Sözdizimi Biçimi: ```
f.mock [message]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `mock` çalıştırıldı; sonuç gösterildi.

#### `f.modlogs`
**🔨 modlogs 🔨**
`/kayit liste` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `history` `modlog`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📜 Mod Log — alex**
  - - **warn** • 2026-12-01 12:00
  - - › Yetkili: deniz • Hedef: <@1003>
  - - › Sebep: örnek sebep
  - - Boş durum: Hiçbir kayıt bulunamadı.

#### `f.modpanel`
**🔨 modpanel 🔨**
Butonlu moderatör kontrol panelini açar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[modpanel|mod_panel] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `mod_panel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/modpanel`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderatör Kontrol Paneli**
  - - Butonlu panel açıldı; işlem üye seçimi ve onaydan geçer.

#### `f.nsfw`
**🔞 NSFW 🔞**
18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Grup Temel İmzası: ```json
f.nsfw ```
- Kullanılabilir Alt Komutlar: `nsfw bdsm` - BDSM kategorisini ister (şaka yanıtı döner)
`nsfw feet` - Ayak kategorisini ister (şaka yanıtı döner)
`nsfw hentai` - Hentai kategorisini ister (şaka yanıtı döner)
`nsfw rule34` - Rule34 araması yapar (şaka yanıtı döner)

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/nsfw`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `nsfw` çalıştırıldı; sonuç gösterildi.

#### `f.nsfw bdsm`
**🔞 nsfw bdsm 🔞**
BDSM kategorisini ister (şaka yanıtı döner)
- Sözdizimi Biçimi: ```
f.nsfw bdsm ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/nsfw bdsm`

#### `f.nsfw feet`
**🔞 nsfw feet 🔞**
Ayak kategorisini ister (şaka yanıtı döner)
- Sözdizimi Biçimi: ```
f.nsfw feet ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/nsfw feet`

#### `f.nsfw hentai`
**🔞 nsfw hentai 🔞**
Hentai kategorisini ister (şaka yanıtı döner)
- Sözdizimi Biçimi: ```
f.nsfw hentai ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/nsfw hentai`

#### `f.nsfw rule34`
**🔞 nsfw rule34 🔞**
Rule34 araması yapar (şaka yanıtı döner)
- Sözdizimi Biçimi: ```
f.nsfw rule34 ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/nsfw rule34`

#### `f.nuke`
**🔨 nuke 🔨**
Kanalı klonlayıp eski kanalı silerek sıfırlar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.nuke [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **☢️ Kanal yenilendi**
  - - #genel kanalı silinip yeniden oluşturuldu.

#### `f.oneripanel`
**💡 oneripanel 💡**
Bekleyen önerileri seçim menüsünden listeleyip onaylama, reddetme veya değerlendirme paneli açar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[oneripanel|suggestpanel] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `suggestpanel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `oneripanel` çalıştırıldı; sonuç gösterildi.

#### `f.owner`
**⚙️ OWNER ⚙️**
Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- Grup Temel İmzası: ```json
f.owner ```
- Kullanılabilir Alt Komutlar: `owner ban` - Ekonomi veya bot sisteminde kullanıcıyı yasaklar/yasağı kaldırır.
`owner eco-give` - Bir kullanıcıya ekonomi bakiyesi ekler.
`owner eco-take` - Bir kullanıcıdan ekonomi bakiyesi düşer.
`owner intent-summary` - Faz 0'ın saydığı en çok kaçırılan amaçları gösterir (yalnızca sahipler).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/owner`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `owner` çalıştırıldı; sonuç gösterildi.

#### `f.owner ban`
**⚙️ owner ban ⚙️**
Ekonomi veya bot sisteminde kullanıcıyı yasaklar/yasağı kaldırır.
- Sözdizimi Biçimi: ```
f.owner ban [target] [system=eco] [action=ban]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/owner ban [target] [system: eco|bot] [action: ban|unban]` (boş → panel/kullanım açılır)
  - `target`: Hedef kullanıcı (sunucudan seçin)
  - `system`: Yasak sistemi: eco veya bot
  - `action`: ban veya unban

#### `f.owner eco-give`
**⚙️ owner eco-give ⚙️**
Bir kullanıcıya ekonomi bakiyesi ekler.
- Sözdizimi Biçimi: ```
f.owner [eco-give|ecogive|mint] [target] [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ecogive` `mint`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/owner eco-give [target] [amount]` (boş → panel/kullanım açılır)
  - `target`: Hedef kullanıcı (sunucudan seçin)
  - `amount`: Eklenecek miktar (0'dan büyük tam sayı)

#### `f.owner eco-take`
**⚙️ owner eco-take ⚙️**
Bir kullanıcıdan ekonomi bakiyesi düşer.
- Sözdizimi Biçimi: ```
f.owner [eco-take|ecotake] [target] [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ecotake`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/owner eco-take [target] [amount]` (boş → panel/kullanım açılır)
  - `target`: Hedef kullanıcı (sunucudan seçin)
  - `amount`: Düşülecek miktar (0'dan büyük tam sayı)

#### `f.owner intent-summary`
**⚙️ owner intent-summary ⚙️**
Faz 0'ın saydığı en çok kaçırılan amaçları gösterir (yalnızca sahipler).
- Sözdizimi Biçimi: ```
f.owner intent-summary ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/owner intent-summary`

#### `f.owners`
**🔧 owners 🔧**
Botun sahiplerini listeler
- Sözdizimi Biçimi: ```
f.owners ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `owners` çalıştırıldı; sonuç gösterildi.

#### `f.ozelkomut`
**⌨️ OZELKOMUT ⌨️**
Statik yanıt tetikleyicileri tanımlar (yalnızca önek, asla slash komutu olmaz); ekle, sil ve liste ile yönet. Değişkenler: {user} (üye etiketi), {username} (görünen ad), {server} (sunucu adı), {channel} (kanal etiketi), {args} (tetikleyiciden sonra yazılanlar). Bilinmeyen yer tutucular aynen kalır.
- Grup Temel İmzası: ```json
f.ozelkomut ```
- Kullanılabilir Alt Komutlar: `ozelkomut ekle` - Bir önek tetikleyici kelimesi için statik yanıt tanımlar.
`ozelkomut liste` - Bu sunucuda tanımlı statik yanıt tetikleyicilerini listeler.
`ozelkomut sil` - Bu sunucudaki statik yanıt tetikleyicisini siler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/ozelkomut`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `ozelkomut` çalıştırıldı; sonuç gösterildi.

#### `f.ozelkomut ekle`
**⌨️ ozelkomut ekle ⌨️**
Bir önek tetikleyici kelimesi için statik yanıt tanımlar.
- Sözdizimi Biçimi: ```
f.ozelkomut ekle <trigger> [rest]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ozelkomut ekle <trigger> [rest]` (boş → panel/kullanım açılır)
  - `trigger`: …
  - `rest`: …

#### `f.ozelkomut liste`
**⌨️ ozelkomut liste ⌨️**
Bu sunucuda tanımlı statik yanıt tetikleyicilerini listeler.
- Sözdizimi Biçimi: ```
f.ozelkomut liste ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ozelkomut liste`

#### `f.ozelkomut sil`
**⌨️ ozelkomut sil ⌨️**
Bu sunucudaki statik yanıt tetikleyicisini siler.
- Sözdizimi Biçimi: ```
f.ozelkomut sil <trigger>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ozelkomut sil <trigger>`
  - `trigger`: …

#### `f.panel`
**🧭 panel 🧭**
Web paneli (dashboard) adresini gösterir.
- Sözdizimi Biçimi: ```
f.panel ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/panel`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `panel` çalıştırıldı; sonuç gösterildi.

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Web paneli erişim yetkilerini yönetin (prefix)
- Grup Temel İmzası: ```json
f.[panel-permission|panel-yetki] ```
- Kullanılabilir Alt Komutlar: `panel-permission add` - `/yetki panel-ekle` için İngilizce prefix takma adı (eski `f.panel-yetki ekle` de çalışır).
`panel-permission list` - `/yetki panel-liste` için İngilizce prefix takma adı (eski `f.panel-yetki listele` de çalışır).
`panel-permission remove` - `/yetki panel-sil` için İngilizce prefix takma adı (eski `f.panel-yetki sil` de çalışır).

- Kısayol Takma Adları: `panel-yetki`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `panel-permission` çalıştırıldı; sonuç gösterildi.

#### `f.panel-permission add`
**🛡️ panel-permission add 🛡️**
`/yetki panel-ekle` için İngilizce prefix takma adı (eski `f.panel-yetki ekle` de çalışır).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.panel-permission [add|ekle] <hedef> [seviye=read]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ekle`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.panel-permission list`
**🛡️ panel-permission list 🛡️**
`/yetki panel-liste` için İngilizce prefix takma adı (eski `f.panel-yetki listele` de çalışır).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.panel-permission [list|listele] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `listele`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.panel-permission remove`
**🛡️ panel-permission remove 🛡️**
`/yetki panel-sil` için İngilizce prefix takma adı (eski `f.panel-yetki sil` de çalışır).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.panel-permission [remove|sil] <hedef>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `sil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.panic-lock`
**🛡️ panic-lock 🛡️**
Bu sunucuyu hemen panik kilitler (yalnızca sahibi).
- Sözdizimi Biçimi: ```
f.panic-lock ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/panic-lock`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `panic-lock` çalıştırıldı; sonuç gösterildi.

#### `f.panic-unlock`
**🛡️ panic-unlock 🛡️**
Panik kilidini kaldırır (yalnızca sahibi).
- Sözdizimi Biçimi: ```
f.panic-unlock ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/panic-unlock`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `panic-unlock` çalıştırıldı; sonuç gösterildi.

#### `f.pat`
**🎮 pat 🎮**
Birini okşar.
- Sözdizimi Biçimi: ```
f.pat [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `pat` çalıştırıldı; sonuç gösterildi.

#### `f.pay`
**💰 pay 💰**
Başka bir üyeye para gönderir.
- Sözdizimi Biçimi: ```
f.[pay|give] [kullanici] [miktar]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `give`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/pay [kullanici] [miktar]` (boş → panel/kullanım açılır)
  - `kullanici`: Para gönderilecek üye
  - `miktar`: Gönderilecek coin miktarı
- **Örnek sonuç (statik fixture):**
  - **💸 Ödeme gönderildi**
  - - Belirtilen miktar karşı tarafa aktarıldı.

#### `f.perk`
**💰 PERK 💰**
Satın alınan ekonomik ayrıcalıkları yönetir.
- Grup Temel İmzası: ```json
f.perk ```
- Kullanılabilir Alt Komutlar: `perk color` - En üst rolünün rengini değiştirir.
`perk title` - Bakiye başlığını özelleştirir.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/perk`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `perk` çalıştırıldı; sonuç gösterildi.

#### `f.perk color`
**💰 perk color 💰**
En üst rolünün rengini değiştirir.
- Sözdizimi Biçimi: ```
f.perk color [renk]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/perk color [renk]` (boş → panel/kullanım açılır)
  - `renk`: Yeni renk, örnek: #ff0000

#### `f.perk title`
**💰 perk title 💰**
Bakiye başlığını özelleştirir.
- Sözdizimi Biçimi: ```
f.perk title [baslik]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/perk title [baslik]` (boş → panel/kullanım açılır)
  - `baslik`: Bakiye embed'inde görünecek başlık (en fazla 50 karakter)

#### `f.ping`
**🔧 ping 🔧**
Botun yanıt gecikmesini ölçer.
- Sözdizimi Biçimi: ```
f.ping ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ping`
- **Örnek sonuç (statik fixture):**
  - **🏓 Pong!**
  - - Bot gecikmesi: `42 ms`

#### `f.poke`
**🎮 poke 🎮**
Birini dürter.
- Sözdizimi Biçimi: ```
f.poke [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `poke` çalıştırıldı; sonuç gösterildi.

#### `f.poll`
**📊 POLL 📊**
Düğmeyle oy kullanılan anket: soru | seçenek1 | seçenek2 (başta isteğe bağlı süre).
- Grup Temel İmzası: ```json
f.[poll|anket] [text]```
- Kullanılabilir Alt Komutlar: `poll end` - Aktif bir anketi erken bitirir veya iptal eder (açan kişi ya da yöneticiler).
`poll list` - Bu sunucudaki aktif anketleri listeler.

- Kısayol Takma Adları: `anket`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/poll [text]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `poll` çalıştırıldı; sonuç gösterildi.

#### `f.poll end`
**📊 poll end 📊**
Aktif bir anketi erken bitirir veya iptal eder (açan kişi ya da yöneticiler).
- Sözdizimi Biçimi: ```
f.poll end [message_id]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/poll end [message_id]` (boş → panel/kullanım açılır)
  - `message_id`: Bitirilecek anketin mesaj ID'si

#### `f.poll list`
**📊 poll list 📊**
Bu sunucudaki aktif anketleri listeler.
- Sözdizimi Biçimi: ```
f.poll list ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/poll list`

#### `f.punch`
**🎮 punch 🎮**
Birine yumruk atar.
- Sözdizimi Biçimi: ```
f.punch [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `punch` çalıştırıldı; sonuç gösterildi.

#### `f.purge`
**🔨 purge 🔨**
Kanaldan belirtilen sayıda mesajı toplu olarak siler

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.purge [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/purge [amount]` (boş → panel/kullanım açılır)
  - `amount`: Silinecek mesaj sayısı (1-500; boş bırakılırsa panel açılır)
- **Örnek sonuç (statik fixture):**
  - **🧹 Temizlik tamamlandı**
  - - #genel kanalında 25 mesaj silindi.

#### `f.quote`
**🎮 quote 🎮**
Yanıtlanan mesajı şık bir söz kartına dönüştürür.
- Sözdizimi Biçimi: ```
f.quote [link]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/quote [link]` (boş → panel/kullanım açılır)
  - `link`: Alıntılanacak mesajın bağlantısı (isteğe bağlı)
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `quote` çalıştırıldı; sonuç gösterildi.

#### `f.rage`
**🎮 RAGE 🎮**
Kullanıcıya ragebait puanı verir.
- Grup Temel İmzası: ```json
f.[rage|ragebait|rb] [member] [amount=5]```
- Kullanılabilir Alt Komutlar: `rage add` - Kullanıcıya ragebait puanı ekler.
`rage list` - Yapılandırılmış öğeleri listeler.
`rage remove` - Kullanıcının ragebait puanını çıkarır.
`rage set` - Bir üyenin rage puanını belirtilen değere ayarlar.

- Kısayol Takma Adları: `ragebait` `rb`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/rage [member] [amount]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `rage` çalıştırıldı; sonuç gösterildi.

#### `f.rage add`
**🎮 rage add 🎮**
Kullanıcıya ragebait puanı ekler.
- Sözdizimi Biçimi: ```
f.rage [add|ver] [member] [amount=5]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ver`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage add <uye> [miktar]` (boş → panel/kullanım açılır)
  - `uye`: Puan eklenecek üye
  - `miktar`: Eklenecek puan, varsayılan 5

#### `f.rage list`
**🎮 rage list 🎮**
Yapılandırılmış öğeleri listeler.
- Sözdizimi Biçimi: ```
f.rage list ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage list`

#### `f.rage remove`
**🎮 rage remove 🎮**
Kullanıcının ragebait puanını çıkarır.
- Sözdizimi Biçimi: ```
f.rage remove [member] [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage remove <uye> <miktar>`
  - `uye`: Puanı düşürülecek üye
  - `miktar`: Düşürülecek puan

#### `f.rage set`
**🎮 rage set 🎮**
Bir üyenin rage puanını belirtilen değere ayarlar.
- Sözdizimi Biçimi: ```
f.rage set [member] [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage set <uye> <miktar>`
  - `uye`: Puanı ayarlanacak üye
  - `miktar`: Yeni puan değeri

#### `f.rank`
**⭐ rank ⭐**
Bir üyenin seviye kartını gösterir.
- Sözdizimi Biçimi: ```
f.rank [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rank [member]` (boş → panel/kullanım açılır)
  - `member`: Seviye kartı gösterilecek üye (boşsa siz)
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye kartı**
  - - alex — Seviye 4
  - - XP İlerlemesi: `320 / 500 XP — 180 kaldı`

#### `f.rep`
**🏅 REP 🏅**
Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`
- Grup Temel İmzası: ```json
f.rep [member]```
- Kullanılabilir Alt Komutlar: `rep count` - Show a member's rep total.
`rep leaderboard` - Show the rep leaderboard.
`rep reward_add` - Set a rep threshold role reward (Manage Server).
`rep reward_list` - List rep threshold role rewards (Manage Server).
`rep reward_remove` - Remove a rep threshold role reward (Manage Server).

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/rep [member]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `rep` çalıştırıldı; sonuç gösterildi.

#### `f.rep count`
**🏅 rep count 🏅**
Show a member's rep total. Usage: `{prefix}rep count [@member]`
- Sözdizimi Biçimi: ```
f.rep count [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rep count [member]` (boş → panel/kullanım açılır)
  - `member`: …

#### `f.rep leaderboard`
**🏅 rep leaderboard 🏅**
Show the rep leaderboard. Usage: `{prefix}rep leaderboard`
- Sözdizimi Biçimi: ```
f.rep leaderboard ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rep leaderboard`

#### `f.rep reward_add`
**🏅 rep reward_add 🏅**
Set a rep threshold role reward. Usage: `{prefix}rep reward_add <threshold> <@role>`
- Sözdizimi Biçimi: ```
f.rep reward_add [threshold] [role]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rep reward_add [threshold] [role]` (boş → panel/kullanım açılır)
  - `threshold`: …
  - `role`: …

#### `f.rep reward_list`
**🏅 rep reward_list 🏅**
List the rep threshold role rewards. Usage: `{prefix}rep reward_list`
- Sözdizimi Biçimi: ```
f.rep reward_list ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rep reward_list`

#### `f.rep reward_remove`
**🏅 rep reward_remove 🏅**
Remove a rep threshold role reward. Usage: `{prefix}rep reward_remove <threshold>`
- Sözdizimi Biçimi: ```
f.rep reward_remove [threshold]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rep reward_remove [threshold]` (boş → panel/kullanım açılır)
  - `threshold`: …

#### `f.restore`
**🛡️ restore 🛡️**
Silinen rolleri, kategorileri ve kanalları anlık görüntüden yeniden oluşturur (yalnızca sahibi).
- Sözdizimi Biçimi: ```
f.restore ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/restore`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `restore` çalıştırıldı; sonuç gösterildi.

#### `f.roll`
**🎮 roll 🎮**
Zar atar.
- Sözdizimi Biçimi: ```
f.[roll|dice] [sides=6]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `dice`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/roll [yuz]` (boş → panel/kullanım açılır)
  - `yuz`: Zarın yüz sayısı, en az 2 (varsayılan 6)
- **Örnek sonuç (statik fixture):**
  - **🎲 Zar**
  - - **42** geldi.

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Özel ses odası sistemini kurar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[room-setup|oda|oda-kurulum] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `oda` `oda-kurulum`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎙️ Özel Ses Odası Kurulumu**
  - - **Hızlı Kurulum** ile anında gerekli kategoriyi ve kanalı oluşturabilirsiniz.
  - - Var olan bir ses kanalını ayarlamak için **Mevcut Kanalı Ayarla** butonunu kullanabilirsiniz.
  - - Hızlı Kurulum: Kategori ve `➕ Oda Oluştur` hub kanalı otomatik oluşturulur.
  - - Mevcut Kanal: Hazır bir ses kanalını hub olarak seçebilirsiniz.
  - - ✅ Özel kurulum tamamlandı!

#### `f.rps`
**🎮 rps 🎮**
Taş-kağıt-makas oynar.
- Sözdizimi Biçimi: ```
f.rps [choice]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rps <secim: Taş 🪨|Kağıt 📄|Makas ✂️>`
  - `secim`: Senin seçimin
- **Örnek sonuç (statik fixture):**
  - **✂️ Taş kâğıt makas**
  - - Kazandınız!

#### `f.say`
**🎮 say 🎮**
Bota bir şey söyletir.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.say [target] [message]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/say <mesaj> [hedef]` (boş → panel/kullanım açılır)
  - `mesaj`: Gönderilecek mesaj metni
  - `hedef`: Mesajı bu üyenin adı ve avatarıyla gönderir
- **Örnek sonuç (statik fixture):**
  - **💬 Mesaj**
  - - Metniniz kanala gönderildi.

#### `f.ses`
**🔨 SES 🔨**
Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- Grup Temel İmzası: ```json
f.ses ```
- Kullanılabilir Alt Komutlar: `ses deafen` - Bir üyeyi ses kanalında sağırlaştırır
`ses disconnect` - Bir üyeyi bulunduğu ses kanalından çıkarır
`ses move` - Bir üyeyi başka bir ses kanalına taşır
`ses mute` - Bir üyeyi ses kanalında susturur
`ses undeafen` - Bir üyenin ses kanalı sağırlaştırmasını kaldırır
`ses unmute` - Bir üyenin ses kanalı susturmasını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/ses`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses` çalıştırıldı; sonuç gösterildi.

#### `f.ses deafen`
**🔨 ses deafen 🔨**
Bir üyeyi ses kanalında sağırlaştırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ses [deafen|vdeafen] <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `vdeafen`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses deafen <user> [reason]` (boş → panel/kullanım açılır)
  - `user`: Sağırlaştırılacak üye
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ses disconnect`
**🔨 ses disconnect 🔨**
Bir üyeyi bulunduğu ses kanalından çıkarır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ses [disconnect|vdisconnect] <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `vdisconnect`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses disconnect <user> [reason]` (boş → panel/kullanım açılır)
  - `user`: Ses kanalından çıkarılacak üye
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ses move`
**🔨 ses move 🔨**
Bir üyeyi başka bir ses kanalına taşır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ses [move|vmove] <user> <channel> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `vmove`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses move <user> <channel> [reason]` (boş → panel/kullanım açılır)
  - `user`: Taşınacak üye
  - `channel`: Hedef ses kanalı
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ses mute`
**🔨 ses mute 🔨**
Bir üyeyi ses kanalında susturur

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ses [mute|vmute] <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `vmute`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses mute <user> [reason]` (boş → panel/kullanım açılır)
  - `user`: Ses kanalında susturulacak üye
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ses undeafen`
**🔨 ses undeafen 🔨**
Bir üyenin ses kanalı sağırlaştırmasını kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ses [undeafen|vundeafen] <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `vundeafen`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses undeafen <user> [reason]` (boş → panel/kullanım açılır)
  - `user`: Sağırlaştırması kaldırılacak üye
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.ses unmute`
**🔨 ses unmute 🔨**
Bir üyenin ses kanalı susturmasını kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ses [unmute|vunmute] <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `vunmute`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses unmute <user> [reason]` (boş → panel/kullanım açılır)
  - `user`: Ses susturması kaldırılacak üye
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır

#### `f.setup`
**⚙️ SETUP ⚙️**
Sunucu kurulum ve yönetim panelini açar. Birçok ayar web panelinde de var.
- Grup Temel İmzası: ```json
f.setup ```
- Kullanılabilir Alt Komutlar: `setup sync-roles` - Kullanıcı rollerini veritabanıyla senkronize eder.
`setup welcome-card` - Web panelden alınan tek kullanımlık token ile karşılama/veda kartı arka planını yükler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/setup`
- **Örnek sonuç (statik fixture):**
  - **⚙️ Kumiho Sistem Kurulum Menüsü**
  - - Bir sistem seçip ayarlarına geçebilirsiniz.

#### `f.setup sync-roles`
**⚙️ setup sync-roles ⚙️**
Kullanıcı rollerini veritabanıyla senkronize eder.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.setup sync-roles ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/setup sync-roles`

#### `f.setup welcome-card`
**⚙️ setup welcome-card ⚙️**
Web panelden alınan tek kullanımlık token ile karşılama/veda kartı arka planını yükler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.setup welcome-card <token> [image (upload a file)]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/setup welcome-card <token> [image]` (boş → panel/kullanım açılır)
  - `token`: Web panelden (Ayarlar -> Karşılama) oluşturulan tek kullanımlık token
  - `image`: Arka plan görseli (PNG, JPG, WEBP veya GIF, en fazla 5MB)

#### `f.slap`
**🎮 slap 🎮**
Birine tokat atar.
- Sözdizimi Biçimi: ```
f.slap [member] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `slap` çalıştırıldı; sonuç gösterildi.

#### `f.slowmode`
**🔨 slowmode 🔨**
Kanalın yavaş mod (slowmode) süresini ayarlar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[slowmode|yavasmod|slow] [seconds=0] [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `yavasmod` `slow`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⏳ Yavaş mod açıldı**
  - - #genel kanalında mesaj aralığı 5 saniye oldu.

#### `f.snapshot`
**🛡️ snapshot 🛡️**
Bu sunucunun yapısının kurtarma görüntüsünü saklar (yalnızca sahibi).
- Sözdizimi Biçimi: ```
f.snapshot ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/snapshot`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `snapshot` çalıştırıldı; sonuç gösterildi.

#### `f.social`
**💰 SOCIAL 💰**
Sosyal ekonomi komutları: soygun ve evlilik.
- Grup Temel İmzası: ```json
f.social ```
- Kullanılabilir Alt Komutlar: `social divorce` - Evliliğinizi sonlandırır.
`social marry` - Bir üyeye evlenme teklifi eder.
`social rob` - Başka bir üyeyi soymaya çalışır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/social`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `social` çalıştırıldı; sonuç gösterildi.

#### `f.social divorce`
**💰 social divorce 💰**
Evliliğinizi sonlandırır.
- Sözdizimi Biçimi: ```
f.social divorce ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social divorce`

#### `f.social marry`
**💰 social marry 💰**
Bir üyeye evlenme teklifi eder.
- Sözdizimi Biçimi: ```
f.social marry [kullanici]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social marry [kullanici]` (boş → panel/kullanım açılır)
  - `kullanici`: Evlenme teklifi edilecek üye

#### `f.social rob`
**💰 social rob 💰**
Başka bir üyeyi soymaya çalışır.
- Sözdizimi Biçimi: ```
f.social [rob|steal] [kullanici]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `steal`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social rob [kullanici]` (boş → panel/kullanım açılır)
  - `kullanici`: Soyulacak üye

#### `f.softban`
**🔨 softban 🔨**
Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.softban [user] [days=7] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🧹 Üye yumuşak yasaklandı**
  - - alex yasaklandı ve son mesajları silindi.

#### `f.starboard`
**⭐ STARBOARD ⭐**
Show the starboard settings. Usage: `{prefix}starboard`
- Grup Temel İmzası: ```json
f.starboard ```
- Kullanılabilir Alt Komutlar: `starboard channel` - Set the starboard channel.
`starboard disable` - Disable the starboard.
`starboard threshold` - Set the ⭐ threshold.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/starboard`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `starboard` çalıştırıldı; sonuç gösterildi.

#### `f.starboard channel`
**⭐ starboard channel ⭐**
Set the starboard channel. Usage: `{prefix}starboard channel <#channel>`
- Sözdizimi Biçimi: ```
f.starboard channel <channel>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/starboard channel <channel>`
  - `channel`: …

#### `f.starboard disable`
**⭐ starboard disable ⭐**
Disable the starboard. Usage: `{prefix}starboard disable`
- Sözdizimi Biçimi: ```
f.starboard disable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/starboard disable`

#### `f.starboard threshold`
**⭐ starboard threshold ⭐**
Set the ⭐ threshold. Usage: `{prefix}starboard threshold <count>`
- Sözdizimi Biçimi: ```
f.starboard threshold <threshold>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/starboard threshold <threshold>`
  - `threshold`: …

#### `f.suggest`
**💡 SUGGEST 💡**
Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.
- Grup Temel İmzası: ```json
f.[suggest|oneri] [text]```
- Kullanılabilir Alt Komutlar: `suggest approve` - Bir öneriyi onaylar.
`suggest channel` - Önerilerin gönderileceği kanalı ayarlar.
`suggest consider` - Bir öneriyi değerlendirmeye alır.
`suggest deny` - Bir öneriyi reddeder.
`suggest logchannel` - Öneri karar kayıt kanalını ayarlar
`suggest send` - Sunucuya yeni bir öneri gönderir.

- Kısayol Takma Adları: `oneri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/suggest [text]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.suggest approve`
**💡 suggest approve 💡**
Bir öneriyi onaylar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.suggest approve [suggestion_id] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest approve [suggestion_id] [reason]` (boş → panel/kullanım açılır)
  - `suggestion_id`: Onaylanacak önerinin numarası (yazarken öneriler gelir)
  - `reason`: Öneri sahibine gösterilecek yetkili notu (opsiyonel)
- **Örnek sonuç (statik fixture):**
  - ✅ **Öneri Durumu Güncellendi**
  - - Öneri #1 artık **✅ Onaylandı** olarak işaretli.

#### `f.suggest channel`
**💡 suggest channel 💡**
Önerilerin gönderileceği kanalı ayarlar.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.suggest channel [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest channel [channel]` (boş → panel/kullanım açılır)
  - `channel`: Öneri panosu olarak kullanılacak metin kanalı
- **Örnek sonuç (statik fixture):**
  - ✅ **Öneri Kanalı Ayarlandı**
  - - Öneri panosu artık <#2001> kanalı.
  - - Kanal: <#2001>

#### `f.suggest consider`
**💡 suggest consider 💡**
Bir öneriyi değerlendirmeye alır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.suggest consider [suggestion_id] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest consider [suggestion_id] [reason]` (boş → panel/kullanım açılır)
  - `suggestion_id`: Değerlendirmeye alınacak önerinin numarası
  - `reason`: Öneri sahibine gösterilecek not (opsiyonel)
- **Örnek sonuç (statik fixture):**
  - ✅ **Öneri Durumu Güncellendi**
  - - Öneri #1 artık **🔵 Değerlendiriliyor** olarak işaretli.

#### `f.suggest deny`
**💡 suggest deny 💡**
Bir öneriyi reddeder.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.suggest deny [suggestion_id] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest deny [suggestion_id] [reason]` (boş → panel/kullanım açılır)
  - `suggestion_id`: Reddedilecek önerinin numarası (yazarken öneriler gelir)
  - `reason`: Öneri sahibine gösterilecek ret sebebi (opsiyonel)
- **Örnek sonuç (statik fixture):**
  - ✅ **Öneri Durumu Güncellendi**
  - - Öneri #1 artık **❌ Reddedildi** olarak işaretli.

#### `f.suggest logchannel`
**💡 suggest logchannel 💡**
Öneri karar kayıt kanalını ayarlar

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.suggest logchannel [channel]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest logchannel [channel]` (boş → panel/kullanım açılır)
  - `channel`: Karar kayıtlarının gönderileceği metin kanalı

#### `f.suggest send`
**💡 suggest send 💡**
Sunucuya yeni bir öneri gönderir.
- Sözdizimi Biçimi: ```
f.suggest [send|gonder] <metin>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `gonder`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest send <metin>`
  - `metin`: Öneri metni
- **Örnek sonuç (statik fixture):**
  - **✅ Öneriniz Gönderildi**
  - - Öneri #1 <#2001> kanalında yayınlandı. 👍 / 👎 ile oylayabilirsiniz.

#### `f.sync`
**⚙️ sync ⚙️**
Slash komutlarını bu sunucuya senkronize eder.
- Sözdizimi Biçimi: ```
f.sync ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/sync`
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `sync` çalıştırıldı; sonuç gösterildi.

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[sync_roles|rol_senkronize|rolesync] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `rol_senkronize` `rolesync`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `sync_roles` çalıştırıldı; sonuç gösterildi.

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[takemoney|ecotake] [target] [amount]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ecotake`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Sonuç**
  - - `takemoney` çalıştırıldı; sonuç gösterildi.

#### `f.ticket`
**🎫 TICKET 🎫**
Destek bileti kurulum panelini açar.
- Grup Temel İmzası: ```json
f.[ticket|bilet] ```
- Kullanılabilir Alt Komutlar: `ticket add` - Bilete üye ekler.
`ticket autoclose` - Sets inactivity auto-close for open tickets (0 hours disables).
`ticket history` - Lists the most recently closed tickets from the archive.
`ticket preform` - Binds a forms-engine form as the ticket opening questions.
`ticket rating` - Enables or disables the closing satisfaction rating DM.
`ticket reminder` - Sets the stale-ticket reminder threshold in hours (0 disables).
`ticket remove` - Biletten üyeyi çıkarır.
`ticket setup` - Destek panelini (Ticket Aç butonlu mesajı) bu kanala gönderir

- Kısayol Takma Adları: `bilet`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/ticket`
- **Örnek sonuç (statik fixture):**
  - **🎫 Destek bileti**
  - - Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak.

#### `f.ticket add`
**🎫 ticket add 🎫**
Bilete üye ekler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket add [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket add [member]` (boş → panel/kullanım açılır)
  - `member`: Bilete eklenecek sunucu üyesi

#### `f.ticket autoclose`
**🎫 ticket autoclose 🎫**
Sets inactivity auto-close for open tickets (0 hours disables).

A ticket idle for ``hours`` gets one warning; if it stays
idle for ``hours + grace_hours`` it is auto-closed and
archived.

**Usage:** `{prefix}ticket autoclose <hours> [grace_hours]` • `/ticket autoclose hours:72 grace_hours:24`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket autoclose <hours> [grace_hours=24]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket autoclose <hours> [grace_hours]` (boş → panel/kullanım açılır)
  - `hours`: Tek seferlik uyarıdan önceki hareketsizlik süresi, saat (0 otomatik kapatmayı kapatır)
  - `grace_hours`: Uyarıdan sonra bilet kapatılmadan önceki ek süre (saat)

#### `f.ticket history`
**🎫 ticket history 🎫**
Lists the most recently closed tickets from the archive.

**Usage:** `{prefix}ticket history [limit]` • `/ticket history limit:10`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket history [limit=10]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket history [limit]` (boş → panel/kullanım açılır)
  - `limit`: Listelenecek son bilet sayısı

#### `f.ticket preform`
**🎫 ticket preform 🎫**
Binds a forms-engine form as the ticket opening questions.

The form runs before the reason modal for new tickets in
the guild's ticket category. `off` clears the binding.

**Usage:** `{prefix}ticket preform <form_id|off>` • `/ticket preform form_id:onboarding`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket preform <form_id>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket preform <form_id>`
  - `form_id`: Bilet açılmadan önce gösterilecek form ID (off kaldırır)

#### `f.ticket rating`
**🎫 ticket rating 🎫**
Enables or disables the closing satisfaction rating DM.

**Usage:** `{prefix}ticket rating on|off` • `/ticket rating status:on`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket rating <status>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket rating <status: Açık|Kapalı>`
  - `status`: Oy DM'inin açık olup olmadığı

#### `f.ticket reminder`
**🎫 ticket reminder 🎫**
Sets the stale-ticket reminder threshold in hours (0 disables).

**Usage:** `{prefix}ticket reminder <hours>` • `/ticket reminder hours:72`

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket reminder <hours>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket reminder <hours>`
  - `hours`: Tek seferlik hatırlatmadan önceki saat (0 kapatır)

#### `f.ticket remove`
**🎫 ticket remove 🎫**
Biletten üyeyi çıkarır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket remove [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket remove [member]` (boş → panel/kullanım açılır)
  - `member`: Biletten çıkarılacak sunucu üyesi

#### `f.ticket setup`
**🎫 ticket setup 🎫**
Destek panelini (Ticket Aç butonlu mesajı) bu kanala gönderir

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.ticket setup ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket setup`

#### `f.tickle`
**🎮 tickle 🎮**
Birini gıdıklar.
- Sözdizimi Biçimi: ```
f.tickle [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `tickle` çalıştırıldı; sonuç gösterildi.

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- Grup Temel İmzası: ```json
f.timeout [user] [minutes] [reason]```
- Kullanılabilir Alt Komutlar: `timeout timeout` - Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
`timeout untimeout` - Bir üyenin susturmasını (timeout) kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/timeout [user] [minutes] [reason]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **⏱️ Üyeye zaman aşımı uygulandı**
  - - alex 10 dakika susturuldu. Sebep: örnek sebep

#### `f.timeout timeout`
**🔨 timeout timeout 🔨**
Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.timeout timeout [user] [minutes] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/timeout timeout [user] [minutes] [reason]` (boş → panel/kullanım açılır)
  - `user`: Susturulacak üye (boş bırakılırsa seçim paneli açılır)
  - `minutes`: Susturma süresi (dakika, en fazla 40320)
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır
- **Örnek sonuç (statik fixture):**
  - **⏱️ Üyeye zaman aşımı uygulandı**
  - - alex 10 dakika susturuldu. Sebep: örnek sebep

#### `f.timeout untimeout`
**🔨 timeout untimeout 🔨**
Bir üyenin susturmasını (timeout) kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.timeout untimeout [user] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/timeout untimeout [user] [reason]` (boş → panel/kullanım açılır)
  - `user`: Susturması kaldırılacak üye (boş bırakılırsa seçim paneli açılır)
  - `reason`: İşlem gerekçesi; denetim kaydına yazılır
- **Örnek sonuç (statik fixture):**
  - **⏱️ Zaman aşımı kaldırıldı**
  - - alex tekrar konuşabilir.

#### `f.trivia`
**🎮 trivia 🎮**
Bilgi yarışması sorusu sorar.
- Sözdizimi Biçimi: ```
f.trivia ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/trivia`
- **Örnek sonuç (statik fixture):**
  - **❓ Bilgi yarışması**
  - - Doğru cevap! **+50** coin

#### `f.tur`
**🧭 tur 🧭**
Yeni üyeler için butonlu hızlı yardım turunu açar.
- Sözdizimi Biçimi: ```
f.[tur|yardim-panel|rehber|baslangic] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `yardim-panel` `rehber` `baslangic`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/tur`
- **Örnek sonuç (statik fixture):**
  - **🧭 Tur**
  - - Adım adım tur başlatıldı.

#### `f.unban`
**🔨 unban 🔨**
Banlı bir kullanıcının sunucu banını kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.unban <user_id> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Yasak kaldırıldı**
  - - alex artık sunucuya tekrar katılabilir.

#### `f.untimeout`
**🔨 untimeout 🔨**
Bir üyenin susturmasını (timeout) kaldırır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.untimeout [user] [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⏱️ Zaman aşımı kaldırıldı**
  - - alex tekrar konuşabilir.

#### `f.userinfo`
**🔧 userinfo 🔧**
Bir kullanıcı hakkında ayrıntılı bilgi gösterir
- Sözdizimi Biçimi: ```
f.[userinfo|ui|whois] [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `ui` `whois`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/userinfo [uye]` (boş → panel/kullanım açılır)
  - `uye`: Bilgisi görüntülenecek üye (boş bırakılırsa sen)
- **Örnek sonuç (statik fixture):**
  - **👤 Kullanıcı bilgisi**
  - - alex — katıldı: örnek tarih, roller: Üye

#### `f.vdeafen`
**🔨 vdeafen 🔨**
`/ses deafen` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.vdeafen <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vdeafen` çalıştırıldı; sonuç gösterildi.

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
`/ses disconnect` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.vdisconnect <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vdisconnect` çalıştırıldı; sonuç gösterildi.

#### `f.vmove`
**🔨 vmove 🔨**
`/ses move` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.vmove <user> <channel> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vmove` çalıştırıldı; sonuç gösterildi.

#### `f.vmute`
**🔨 vmute 🔨**
`/ses mute` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.vmute <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vmute` çalıştırıldı; sonuç gösterildi.

#### `f.voiceroles`
**🎧 VOICEROLES 🎧**
Sese bağlı roller: sabit bir ses kanalını bir role eşler; üyeler içerideyken rolü alır.
- Grup Temel İmzası: ```json
f.voiceroles ```
- Kullanılabilir Alt Komutlar: `voiceroles add` - Bir ses kanalını, girişte verilen bir role eşler.
`voiceroles disable` - Bu sunucuda ses rollerini kapatır.
`voiceroles enable` - Bu sunucuda ses rollerini açar.
`voiceroles remove` - Bir kanal-rol eşlemesini kaldırır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/voiceroles`
- **Örnek sonuç (statik fixture):**
  - **🎙️ Ses**
  - - `voiceroles` çalıştırıldı; sonuç gösterildi.

#### `f.voiceroles add`
**🎧 voiceroles add 🎧**
Bir ses kanalını, girişte verilen bir role eşler.
- Sözdizimi Biçimi: ```
f.voiceroles add <channel> <role>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/voiceroles add <channel> <role>`
  - `channel`: …
  - `role`: …

#### `f.voiceroles disable`
**🎧 voiceroles disable 🎧**
Bu sunucuda ses rollerini kapatır.
- Sözdizimi Biçimi: ```
f.voiceroles disable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/voiceroles disable`

#### `f.voiceroles enable`
**🎧 voiceroles enable 🎧**
Bu sunucuda ses rollerini açar.
- Sözdizimi Biçimi: ```
f.voiceroles enable ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/voiceroles enable`

#### `f.voiceroles remove`
**🎧 voiceroles remove 🎧**
Bir kanal-rol eşlemesini kaldırır.
- Sözdizimi Biçimi: ```
f.voiceroles remove <channel> <role>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/voiceroles remove <channel> <role>`
  - `channel`: …
  - `role`: …

#### `f.vundeafen`
**🔨 vundeafen 🔨**
`/ses undeafen` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.vundeafen <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vundeafen` çalıştırıldı; sonuç gösterildi.

#### `f.vunmute`
**🔨 vunmute 🔨**
`/ses unmute` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.vunmute <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vunmute` çalıştırıldı; sonuç gösterildi.

#### `f.wallet`
**💰 WALLET 💰**
Cüzdan ve banka bakiyesini gösterir.
- Grup Temel İmzası: ```json
f.[wallet|balance|bal] [kullanici]```
- Kullanılabilir Alt Komutlar: `wallet cooldowns` - Ekonomi bekleme sürelerinizi gösterir.
`wallet deposit` - Parayı cüzdandan bankaya yatırır.
`wallet leaderboard` - Sunucunun en zengin üyelerini listeler.
`wallet profile` - Ekonomi profilinizi gösterir.
`wallet withdraw` - Parayı bankadan cüzdana çeker.

- Kısayol Takma Adları: `balance` `bal`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/wallet [kullanici]` (boş → panel/kullanım açılır)
- **Örnek sonuç (statik fixture):**
  - **💰 alex Bakiyesi**
  - - 🪙 Cüzdan: `1.250` coin
  - - 🏦 Banka: `750` coin
  - - 💰 Toplam: `2.000` coin

#### `f.wallet cooldowns`
**💰 wallet cooldowns 💰**
Ekonomi bekleme sürelerinizi gösterir.
- Sözdizimi Biçimi: ```
f.wallet [cooldowns|cd] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `cd`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet cooldowns`

#### `f.wallet deposit`
**💰 wallet deposit 💰**
Parayı cüzdandan bankaya yatırır.
- Sözdizimi Biçimi: ```
f.wallet [deposit|dep] [miktar]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `dep`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet deposit [miktar]` (boş → panel/kullanım açılır)
  - `miktar`: Yatırılacak miktar: sayı, all (tümü) veya half (yarısı)
- **Örnek sonuç (statik fixture):**
  - **💰 Para Yatırıldı**
  - - **500 coin** bankanıza yatırıldı.
  - - 🏦 Banka: `1.250` coin
  - - 🪙 Cüzdan: `750` coin

#### `f.wallet leaderboard`
**💰 wallet leaderboard 💰**
Sunucunun en zengin üyelerini listeler.
- Sözdizimi Biçimi: ```
f.wallet [leaderboard|lb|richest] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `lb` `richest`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet leaderboard`
- **Örnek sonuç (statik fixture):**
  - **🏆 Sunucu Zenginlik Sıralaması**
  - - **#1** mayasem — `12.500` coin
  - - **#2** alex — `2.000` coin
  - - **#3** deniz — `900` coin

#### `f.wallet profile`
**💰 wallet profile 💰**
Ekonomi profilinizi gösterir.
- Sözdizimi Biçimi: ```
f.wallet [profile|prof] [kullanici]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `prof`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet profile [kullanici]` (boş → panel/kullanım açılır)
  - `kullanici`: Profili görüntülenecek üye (boş bırakılırsa siz)

#### `f.wallet withdraw`
**💰 wallet withdraw 💰**
Parayı bankadan cüzdana çeker.
- Sözdizimi Biçimi: ```
f.wallet [withdraw|with] [miktar]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `with`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet withdraw [miktar]` (boş → panel/kullanım açılır)
  - `miktar`: Çekilecek miktar: sayı, all (tümü) veya half (yarısı)

#### `f.warn`
**🔨 warn 🔨**
Bir üyeye uyarı verir ve veritabanına kaydeder

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.warn <user> [reason]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/warn <user> [reason]` (boş → panel/kullanım açılır)
  - `user`: Uyarılacak üye
  - `reason`: Uyarı gerekçesi; kayda yazılır
- **Örnek sonuç (statik fixture):**
  - **⚠️ Uyarı verildi**
  - - alex uyarıldı. Toplam uyarı: 1. Sebep: örnek sebep

#### `f.warns`
**🔨 warns 🔨**
`/kayit uyarilar` için eski prefix takma adı (aynı işlev).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.[warns|warnlist] [user]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `warnlist`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📋 alex — Uyarılar (1 toplam)**
  - - **#7** — örnek sebep
  - - › Yetkili: deniz • 2026-12-01
  - - Boş durum: Bu kullanıcının uyarısı yok.

#### `f.wave`
**🎮 wave 🎮**
Birine el sallar.
- Sözdizimi Biçimi: ```
f.wave [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `wave` çalıştırıldı; sonuç gösterildi.

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Beyaz liste alan adlarını panelden yönetir (buton/modal/select).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.whitelistpanel ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*

#### `f.work`
**💰 work 💰**
Çalışarak para kazanır.
- Sözdizimi Biçimi: ```
f.work ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/work`
- **Örnek sonuç (statik fixture):**
  - **💼 Çalışma tamamlandı**
  - - Mesainizden **+120** coin kazandınız.

#### `f.yeet`
**🎮 yeet 🎮**
Birini fırlatır.
- Sözdizimi Biçimi: ```
f.yeet [member]```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `yeet` çalıştırıldı; sonuç gösterildi.

#### `f.yetki`
**🛡️ YETKI 🛡️**
Komut ve panel yetkilerini yönetin
- Grup Temel İmzası: ```json
f.[yetki|permission] ```
- Kullanılabilir Alt Komutlar: `yetki komut-ac` - Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
`yetki komut-kapat` - Belirtilen komutu sunucu genelinde kapatır.
`yetki liste` - Sunucunun özel komut izinlerini listeler.
`yetki panel-ekle` - Belirli bir role veya üyeye web paneli yetkisi tanımlar (bot komut yetkisi değildir; komutlar için rol-ekle).
`yetki panel-liste` - Web panel yetkisi olan kişi ve rolleri listeler.
`yetki panel-sil` - Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
`yetki rol-ekle` - Bir role bot komutlarını kullanma yetkisi verir (web paneli yetkisi değildir; panel için panel-ekle)
`yetki rol-kaldir` - Bir komutun yetkisini belirli bir rolden alır

- Kısayol Takma Adları: `permission`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/yetki`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki` çalıştırıldı; sonuç gösterildi.

#### `f.yetki komut-ac`
**🛡️ yetki komut-ac 🛡️**
Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki [komut-ac|command-enable] <komut_adi>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `command-enable`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki komut-ac <komut_adi>`
  - `komut_adi`: Açılacak komutun adı

#### `f.yetki komut-kapat`
**🛡️ yetki komut-kapat 🛡️**
Belirtilen komutu sunucu genelinde kapatır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki [komut-kapat|command-disable] <komut_adi>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `command-disable`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki komut-kapat <komut_adi>`
  - `komut_adi`: Kapatılacak komutun adı

#### `f.yetki liste`
**🛡️ yetki liste 🛡️**
Sunucunun özel komut izinlerini listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki [liste|list|listele] ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `list` `listele`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki liste`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Özel Komut Yetkileri**
  - - `ban`: <@&4002>
  - - Boş durum: Bu sunucu için ayarlanmış özel bir komut yetkisi bulunmuyor.

#### `f.yetki panel-ekle`
**🛡️ yetki panel-ekle 🛡️**
Belirli bir role veya üyeye web paneli yetkisi tanımlar (bot komut yetkisi değildir; komutlar için rol-ekle).

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki panel-ekle <hedef> <seviye>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-ekle <hedef> <seviye: Okuma (Read)|Yazma/Düzenleme (Write)>`
  - `hedef`: Panel yetkisi verilecek rol veya üye
  - `seviye`: Panel erişim seviyesi: Okuma veya Yazma/Düzenleme

#### `f.yetki panel-liste`
**🛡️ yetki panel-liste 🛡️**
Web panel yetkisi olan kişi ve rolleri listeler.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki panel-liste ```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-liste`

#### `f.yetki panel-sil`
**🛡️ yetki panel-sil 🛡️**
Belirli bir rolün veya üyenin web panel yetkisini kaldırır.

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki panel-sil <hedef>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-sil <hedef>`
  - `hedef`: Panel yetkisi kaldırılacak rol veya üye

#### `f.yetki rol-ekle`
**🛡️ yetki rol-ekle 🛡️**
Bir role bot komutlarını kullanma yetkisi verir (web paneli yetkisi değildir; panel için panel-ekle)

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki [rol-ekle|add|ekle] <komut_adi> <rol>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `add` `ekle`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki rol-ekle <komut_adi> <rol>`
  - `komut_adi`: Yetki verilecek komutun adı
  - `rol`: Yetki verilecek rol

#### `f.yetki rol-kaldir`
**🛡️ yetki rol-kaldir 🛡️**
Bir komutun yetkisini belirli bir rolden alır

🔒 Bu komutu yalnızca sunucu yöneticileri, sunucu sahibi, bot sahibi veya bu komut için özel yetki verilmiş roller kullanabilir.
- Sözdizimi Biçimi: ```
f.yetki [rol-kaldir|remove|kaldir] <komut_adi> <rol>```
<> zorunlu, [] isteğe bağlı; bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur, boş bırakılırsa komut kullanım bilgisini gösterir
- Kısayol Takma Adları: `remove` `kaldir`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki rol-kaldir <komut_adi> <rol>`
  - `komut_adi`: Yetkisi kaldırılacak komutun adı
  - `rol`: Yetkisi kaldırılacak rol

### Eğik çizgi grupları (önek karşılığı başka adla olabilir)
- `/bot` — Bot bilgisi: hakkında ve sahiplerini listeleme
  - **Örnek sonuç (statik fixture):** **✅ Sonuç**
  - **Örnek sonuç (statik fixture):** - `bot` çalıştırıldı; sonuç gösterildi.
- `/bot about` — Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `/bot owners` — Botun sahiplerini listeler
- `/etkilesim` — Sosyal etkileşim eylemleri: tokat, sarılma, dans ve benzeri
  - **Örnek sonuç (statik fixture):** **✅ Sonuç**
  - **Örnek sonuç (statik fixture):** - `etkilesim` çalıştırıldı; sonuç gösterildi.
- `/etkilesim bite [uye]` (boş → panel/kullanım açılır) — Bir üyeyi şakayla ısırır
  - `uye`: Isırılacak üye
- `/etkilesim blush [uye]` (boş → panel/kullanım açılır) — Kızarır (isteğe bağlı olarak bir üye yüzünden)
  - `uye`: Yüzünden kızarılan üye (isteğe bağlı)
- `/etkilesim boop [uye]` (boş → panel/kullanım açılır) — Bir üyenin burnuna şakayla dokunur
  - `uye`: Burnu dürtüklenecek üye
- `/etkilesim cry [uye]` (boş → panel/kullanım açılır) — Ağlar (isteğe bağlı olarak bir üye yüzünden)
  - `uye`: Yüzünden ağlanacak üye (isteğe bağlı)
- `/etkilesim cuddle [uye]` (boş → panel/kullanım açılır) — Bir üyeyle kucaklaşır
  - `uye`: Kucaklaşılacak üye
- `/etkilesim dance [uye]` (boş → panel/kullanım açılır) — Dans eder (isteğe bağlı olarak bir üyeyle)
  - `uye`: Birlikte dans edilecek üye (isteğe bağlı)
- `/etkilesim highfive [uye]` (boş → panel/kullanım açılır) — Bir üyeyle çak bir beşlik yapar
  - `uye`: Çak bir beşlik yapılacak üye
- `/etkilesim hug [uye]` (boş → panel/kullanım açılır) — Bir üyeye sarılır
  - `uye`: Sarılınacak üye
- `/etkilesim kiss [uye]` (boş → panel/kullanım açılır) — Bir üyeyi öper
  - `uye`: Öpülecek üye
- `/etkilesim laugh [uye]` (boş → panel/kullanım açılır) — Kahkaha atar (isteğe bağlı olarak bir üyeye)
  - `uye`: Kendisine gülünecek üye (isteğe bağlı)
- `/etkilesim lick [uye]` (boş → panel/kullanım açılır) — Bir üyeyi şakayla yalar
  - `uye`: Yalanacak üye
- `/etkilesim pat [uye]` (boş → panel/kullanım açılır) — Bir üyenin kafasını okşar
  - `uye`: Kafası okşanacak üye
- `/etkilesim poke [uye]` (boş → panel/kullanım açılır) — Bir üyeyi şakayla dürtükler
  - `uye`: Dürtüklenecek üye
- `/etkilesim punch [uye]` (boş → panel/kullanım açılır) — Bir üyeye şakayla yumruk atar
  - `uye`: Yumruk atılacak üye
- `/etkilesim slap [uye] [sebep]` (boş → panel/kullanım açılır) — Bir üyeye şakayla tokat atar
  - `uye`: Tokat atılacak üye
  - `sebep`: İsteğe bağlı sebep
- `/etkilesim tickle [uye]` (boş → panel/kullanım açılır) — Bir üyeyi şakayla gıdıklar
  - `uye`: Gıdıklanacak üye
- `/etkilesim wave [uye]` (boş → panel/kullanım açılır) — Bir üyeye el sallar
  - `uye`: El sallanacak üye
- `/etkilesim yeet [uye]` (boş → panel/kullanım açılır) — Bir üyeyi şakayla uzaya fırlatır
  - `uye`: Fırlatılacak üye
- `/oda-kurulum` — Özel ses odası sistemini kurar.
  - **Örnek sonuç (statik fixture):** **🎙️ Özel Ses Odası Kurulumu**
  - **Örnek sonuç (statik fixture):** - **Hızlı Kurulum** ile anında gerekli kategoriyi ve kanalı oluşturabilirsiniz.
  - **Örnek sonuç (statik fixture):** - Var olan bir ses kanalını ayarlamak için **Mevcut Kanalı Ayarla** butonunu kullanabilirsiniz.
  - **Örnek sonuç (statik fixture):** - Hızlı Kurulum: Kategori ve `➕ Oda Oluştur` hub kanalı otomatik oluşturulur.
  - **Örnek sonuç (statik fixture):** - Mevcut Kanal: Hazır bir ses kanalını hub olarak seçebilirsiniz.
  - **Örnek sonuç (statik fixture):** - ✅ Özel kurulum tamamlandı!
- `/olcu` — Şaka ölçüm komutları: gay, otizm, IQ ve aşk oranı ölçer
  - **Örnek sonuç (statik fixture):** **✅ Sonuç**
  - **Örnek sonuç (statik fixture):** - `olcu` çalıştırıldı; sonuç gösterildi.
- `/olcu howaustic [uye]` (boş → panel/kullanım açılır) — Bir kişinin otizm oranını şakayla ölçer
  - `uye`: Ölçülecek üye (boş bırakılırsa sen)
- `/olcu howgay [uye]` (boş → panel/kullanım açılır) — Bir kişinin eşcinsellik oranını şakayla ölçer
  - `uye`: Ölçülecek üye (boş bırakılırsa sen)
- `/olcu iq [uye]` (boş → panel/kullanım açılır) — Bir kişinin IQ değerini günlük olarak şakayla ölçer
  - `uye`: Ölçülecek üye (boş bırakılırsa sen)
- `/olcu love <uye> [uye2]` (boş → panel/kullanım açılır) — İki kişi arasındaki aşk oranını ölçer
  - `uye`: Aşkı ölçülecek ilk kişi
  - `uye2`: İkinci kişi (boş bırakılırsa sen olursun)
- `/profil` — Profil görselleri: avatar ve banner resmi
  - **Örnek sonuç (statik fixture):** **✅ Sonuç**
  - **Örnek sonuç (statik fixture):** - `profil` çalıştırıldı; sonuç gösterildi.
- `/profil avatar [uye]` (boş → panel/kullanım açılır) — Bir kullanıcının avatarını gösterir
  - `uye`: Avatarı görüntülenecek üye (boş bırakılırsa sen)
- `/profil banner [uye]` (boş → panel/kullanım açılır) — Bir kullanıcının profil banner görselini gösterir
  - `uye`: Banner'ı görüntülenecek üye (boş bırakılırsa sen)
- `/rastgele` — Rastgele içerik komutları: şaka, ilginç bilgi ve alay yazısı
  - **Örnek sonuç (statik fixture):** **✅ Sonuç**
  - **Örnek sonuç (statik fixture):** - `rastgele` çalıştırıldı; sonuç gösterildi.
- `/rastgele fact` — Rastgele ilginç bir bilgi gönderir
- `/rastgele joke` — Rastgele bir şaka getirir
- `/rastgele mock <mesaj>` — Yazdığın metni alaycı büyük-küçük harfe çevirir
  - `mesaj`: Alay edilecek metin


## 4. Panel girişleri

### Moderasyon paneli girişi
**🛡️ Moderatör Kontrol Paneli**
Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler onay aşamasından geçer.
- Üye İşlemleri: At • Yasakla • Softban • Sustur/Susturmayı Kaldır • Yasağı Kaldır • Uyar • Geçmiş
- Kanal İşlemleri: Temizle • Nuke • Kilitle/Kilidi Aç • Yavaş Mod
*Kumiho • /modpanel*
**Kontroller:**
- 👢 At
- 🔨 Yasakla
- 🧹 Softban
- ⏱️ Sustur/Susturmayı Kaldır
- ✅ Yasağı Kaldır
- 🧹 Temizle
- ☢️ Nuke
- 🔒 Kilitle/Kilidi Aç
- ⏳ Yavaş Mod
- ⚠️ Uyar
- 📜 Geçmiş

#### Moderasyon paneli iç akışları (üye seçimi, formlar, onay)
**kick**
- İşlem yapılacak üyeyi seçin...
**ban**
- İşlem yapılacak üyeyi seçin...
**softban**
- İşlem yapılacak üyeyi seçin...
**timeout**
- İşlem yapılacak üyeyi seçin...
**untimeout**
- İşlem yapılacak üyeyi seçin...
**warn**
- İşlem yapılacak üyeyi seçin...
**Atma - alex**
- Sebep — Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)
**Yasaklama - alex**
- Sebep — Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)
**Softban - alex**
- Sebep — Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)
**Uyarı - alex**
- Sebep — Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)
**Susturma (Mute)**
- Süre (w-d-h-m) — Örn: 1d 2h 30m
- Sebep — Neden susturuyorsunuz? (İsteğe bağlı)
**Ban Kaldır (Unban)**
- Kullanıcı ID — Banı kaldırılacak kullanıcının IDsi
- Sebep — Neden banı kaldırıyorsunuz? (İsteğe bağlı)
**Mesajları Temizle**
- Silinecek Mesaj Sayısı — 1-500 arası bir sayı
**Kanal Yavaş Modu**
- Bekleme Süresi (Saniye veya "off") — Örn: 5, 10, 60 veya off
**kick**
**⚠️ İşlem Onayı**
**<@1003> sunucudan atılacak (Sebep: örnek sebep)**

⚠️ Bu işlem **geri alınamaz**. Emin değilseniz Vazgeç'e basın.
- ✅ Onayla
- ❌ Vazgeç
**ban**
**⚠️ İşlem Onayı**
**<@1003> sunucudan banlanacak (Sebep: örnek sebep)**

Onaylarsanız işlem sonrası **Geri Al** seçeneği sunulacak.
- ✅ Onayla
- ❌ Vazgeç
**softban**
**⚠️ İşlem Onayı**
**<@1003> kullanıcısına softban uygulanacak (Sebep: örnek sebep)**

⚠️ Bu işlem **geri alınamaz**. Emin değilseniz Vazgeç'e basın.
- ✅ Onayla
- ❌ Vazgeç
**warn**
**⚠️ İşlem Onayı**
**<@1003> için `warn` işlemi (Sebep: örnek sebep)**

⚠️ Bu işlem **geri alınamaz**. Emin değilseniz Vazgeç'e basın.
- ✅ Onayla
- ❌ Vazgeç
**timeout**
**⚠️ İşlem Onayı**
**<@1003> 10 dakika susturulacak (Sebep: örnek sebep)**

Onaylarsanız işlem sonrası **Geri Al** seçeneği sunulacak.
- ✅ Onayla
- ❌ Vazgeç
**untimeout**
**⚠️ İşlem Onayı**
**<@1003> kullanıcısının susturması kaldırılacak**

Bu işlem geri alınamayabilir. Onaylıyor musunuz?
- ✅ Onayla
- ❌ Vazgeç
**purge**
**⚠️ İşlem Onayı**
**<#2001> kanalından 25 mesaj toplu silinecek**

⚠️ Bu işlem **geri alınamaz**. Emin değilseniz Vazgeç'e basın.
- ✅ Onayla
- ❌ Vazgeç
**unban**
**⚠️ İşlem Onayı**
**<@1003> kullanıcısının banı kaldırılacak (Sebep: örnek sebep)**

Bu işlem geri alınamayabilir. Onaylıyor musunuz?
- ✅ Onayla
- ❌ Vazgeç
**nuke**
**⚠️ İşlem Onayı**
**<#2001> kanalı sıfırlanacak (nuke)**

⚠️ Bu işlem **geri alınamaz**. Emin değilseniz Vazgeç'e basın.
- ✅ Onayla
- ❌ Vazgeç
**undo**
**🔨 Kullanıcı Banlandı**
<@1003> sunucudan banlandı.
**Sebep:** örnek sebep
Yanlışlık olduysa aşağıdaki **Geri Al** ile banı kaldırabilirsiniz.
- ↩️ Geri Al
- ✖️ Kapat
**timeout undo**
**⏱️ Kullanıcı Susturuldu**
<@1003> **10 dakika** susturuldu.
**Sebep:** örnek sebep
Yanlışlık olduysa aşağıdaki **Geri Al** ile susturmayı kaldırabilirsiniz.
- ↩️ Geri Al
- ✖️ Kapat

### Sunucu kurulum ana menüsü
**⚙️ Kumiho Sistem Kurulum Menüsü**
Lütfen aşağıdaki menüden yapılandırmak istediğiniz sistemi seçin.

Bu ayarlardan birçoğu web panelinde de var (log sistemi altındaki Ayarlar): log kanalları ve anahtarlar, karşılama, sunucu dili, ticketlar, özel ses odaları, formlar, panel yetkisi (/auth) ve akışlar (/flows).

📊 Sistem Durumu

- Log Sistemi: ⬜ Kurulu değil
- Ticket Sistemi: ⬜ Kurulu değil
- Özel Ses Odaları: ⬜ Kurulu değil
- Seviye Sistemi: ⬜ Kurulu değil
- Başvuru Sistemi: ⬜ Kurulu değil
- Öneri Sistemi: ⬜ Kurulu değil
- Otomoderasyon: ⬜ Kurulu değil
- Forum Sistemleri: ⬜ Kurulu değil
- Çekiliş Sistemi: ⬜ Kurulu değil
- Dil: ✅ Kurulu
- Karşılama: ⬜ Kurulu değil
**Kontroller:**
- 🛠️ Bir Sistem Seçin...
  - 📝 Log Sistemi — Log kanalları ve şalter ayarları
  - 🎫 Ticket Sistemi — Destek talebi sistemi ayarları
  - 🎙️ Özel Ses Odaları — Kullanıcı ses odası oluşturma sistemi
  - 📈 Seviye Sistemi — XP ve rol ödül sistemi
  - 📋 Başvuru Sistemi — Form ve yetkili başvuru sistemi
  - 💡 Öneri Sistemi — Öneri alma ve oylama sistemi
  - 🛡️ Otomoderasyon — Küfür, spam, link filtreleri
  - 💬 Forum Sistemleri — Sunucu forumları kurulumu
  - 🎉 Çekiliş Sistemi — Çekiliş yöneticisi ayarları
  - 🌐 Dil — Sunucu varsayılan dili
  - 👋 Karşılama — Yeni üye karşılama metni ve kanalı
  - 🔑 Yetkiler — Rollere özel komut yetkileri
  - 🎭 Rol Menüleri — Üyelerin kendi rollerini seçebileceği paneller ve katılım oto-rolü
  - ✅ Katılım Doğrulaması — Doğrulama butonu, kapı kanalı ve bekleme süresi
- 🌐 Web Panelini Aç (https://admin-foxy.duckdns.org)

#### Kurulum alt görünümleri
**📝 Log Sistemi**
**📝 Log Sistemi Kurulumu**
**Hızlı Kurulum** ile tüm kanalları otomatik açabilir veya **Detaylı Ayarlar** menüsünden tekli şalterleri yönetebilirsiniz.

Bu ayarlardan birçoğu web panelinde de var (log sistemi altındaki Ayarlar): log kanalları ve anahtarlar, karşılama, sunucu dili, ticketlar, özel ses odaları, formlar, panel yetkisi (/auth) ve akışlar (/flows).
**Kontroller:**
- ⚙️ Hangi log şalterini yönetmek istersiniz?
  - 📝 Mesaj Log — Silinen ve düzenlenen mesaj logları
  - 🎙️ Ses Log — Odaya giriş, çıkış ve yayın logları
  - 🛡️ Moderasyon Log — Yetkili işlemleri logları
  - ⚙️ Sunucu Log — Rol, izin ve sunucu ayar logları
  - ⚠️ Uyarı Log — Uyarı ekleme/kaldırma logları
  - 🎫 Ticket Log — Destek talebi açma/kapatma logları
  - 📋 Başvuru Log — Form onaylama/reddetme logları
  - 💌 Davet Log — Davet oluşturma/kullanma logları. Üyelerin katılımı (davetli veya davetsiz) buraya yazılır
  - 🎭 Rol Log — Kullanıcı rol alma/verme logları. Bir üye sunucudan ayrıldığında üyenin ayrılışı ve rolleri buraya yazılır
- ✨ Hızlı Kurulum
- 🗑️ Fabrika Ayarları
- 🔙 Ana Menüye Dön
**Kayıt sonrası örnek**
**📝 Log Sistemi**
✅ Hızlı kurulum tamamlandı! Tüm emojili log kanalları başarıyla oluşturuldu ve tüm log şalterleri açıldı.
**🎫 Ticket Sistemi**
**🎫 Ticket Sistemi Kurulumu**
Destek talepleri sistemini kurabilirsiniz.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
**Kontroller:**
- 📁 Biletlerin Açılacağı Kategoriyi Seç
- 📝 Ticket Log Kanalını Seç
- 🛡️ Yetkili (Destek) Rolünü Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
- 📩 Destek Paneli Gönder
**Kayıt sonrası örnek**
**🎫 Ticket Sistemi**
✅ Özel kurulum tamamlandı!

**Kategori:** <#2002>
**Log Kanalı:** <#2003>
**Yetkili Rolü:** <@&4002>
**🎙️ Özel Ses Odaları**
**🎙️ Özel Ses Odaları Kurulumu**
Kullanıcıların kendi ses odalarını oluşturabileceği sistemi kurabilirsiniz.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
- Hızlı Kurulum: Kategori ve `➕ Oda Oluştur` hub kanalı otomatik oluşturulur.
- Mevcut Kanal: Hazır bir ses kanalını hub olarak seçebilirsiniz.
**Kontroller:**
- 🎙️ Oda Oluşturma (Hub) Kanalı Seç
- 📁 Odaların Açılacağı Kategoriyi Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
**Kayıt sonrası örnek**
**🎙️ Özel Ses Odaları**
✅ Özel kurulum tamamlandı!

**Hub Kanalı:** <#2001>
**Kategori:** <#2002>
**📈 Seviye Sistemi**
**📈 Seviye Sistemi Kurulumu**
XP ve seviye atlama duyuru sistemini kurabilirsiniz.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
**Kontroller:**
- 📢 Seviye Atlama Bildirim Kanalını Seç
- 🚫 XP Kazanılmayacak Kanalları Seç (Opsiyonel)
- 🧑 XP Eklemek/Silmek için üye seçin...
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
- 🎁 Ödül Ekle
- ⚡ Çarpan Ekle
- 📊 Ayarları Görüntüle
- 🔁 Ödül Modu
**Kayıt sonrası örnek**
**📈 Seviye (Leveling) Sistemi**
✅ Özel kurulum tamamlandı!

**Bildirim Kanalı:** <#2001>
**Engellenen Kanal Sayısı:** 0
*(Rol ödüllerini yönetmek için Web Panelini ziyaret edebilirsiniz)*
**📋 Başvuru Sistemi**
**📋 Başvuru Sistemi Kurulumu**
Yetkili alım ve destek başvuru formlarını kurabilirsiniz.
**Kontroller:**
- ⚙️ Detaylı Ayarlar (Form)...
  - 🌐 Web Dashboard Ayarları — Gelişmiş ayarlar web panelindedir
- ✨ Hızlı Kurulum
- 🛠️ Özel Form Oluştur
- 🗑️ Fabrika Ayarlarına Dön
**Kayıt sonrası örnek**
**📋 Başvuru (Form) Sistemi**
✅ Hızlı kurulum tamamlandı!

Başvuruların düşeceği log kanalı: <#2001>. Yetkili başvuru formu aktif edildi.
**💡 Öneri Sistemi**
**💡 Öneri Sistemi Kurulumu**
Üyelerin fikirlerini belirteceği öneri kanalını kurabilirsiniz.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
**Kontroller:**
- 💡 Önerilerin Atılacağı Kanalı Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
**Kayıt sonrası örnek**
**💡 Öneri Sistemi**
✅ Özel kurulum tamamlandı!
Öneriler <#2001> kanalına gönderilecek.
**🛡️ Otomoderasyon**
**🛡️ Otomoderasyon Sistemi Kurulumu**
Spam, küfür ve reklam korumalarını yapılandırabilirsiniz.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
**Kontroller:**
- 📝 AutoMod Log Kanalını Seç (Opsiyonel)
- 🛡️ Beyaz Liste (Whitelist) Rolünü Seç
- ⚙️ Detaylı Ayarlar (OtoMod Aç/Kapat)...
  - 🤬 Küfür Koruması
  - 🔗 Link Koruması
  - 🛡️ Spam Koruması
- 💾 Kaydet [disabled]
- ✨ Max Güvenlik
- 🗑️
**Kayıt sonrası örnek**
**🛡️ Otomoderasyon Sistemi**
✅ Özel kurulum tamamlandı!
**Log Kanalı:** <#2003>
**Whitelist Rolü:** <@&4002>
**💬 Forum Sistemleri**
**💬 Forum Sistemi Kurulumu**
Sunucu forumunu (Soru-Cevap vb.) tek tuşla kurabilirsiniz.
**Kontroller:**
- ⚙️ Detaylı Ayarlar (Forum)...
  - 🌐 Web Dashboard Ayarları — Gelişmiş ayarlar web panelindedir
- ✨ Hızlı Kurulum
**Kayıt sonrası örnek**
**💬 Forum Sistemleri**
✅ Hızlı kurulum tamamlandı!

Forum kanalı oluşturuldu: <#2001>. Üyeleriniz artık burada konular (post) açabilir.
**🎉 Çekiliş Sistemi**
**🎉 Çekiliş Sistemi Kurulumu**
Çekiliş kanalı ve altyapısını kurabilirsiniz.
**Kontroller:**
- ⚙️ Detaylı Ayarlar (Çekiliş)...
  - 🌐 Web Dashboard Ayarları — Gelişmiş ayarlar web panelindedir
- ✨ Hızlı Kurulum
**Kayıt sonrası örnek**
**🎉 Çekiliş Sistemi**
✅ Hızlı kurulum tamamlandı!

Çekilişler için <#2001> kanalı oluşturuldu. Çekiliş başlatmak için `f.giveaway` komutlarını kullanabilirsiniz.
**🌐 Dil**
**🌐 Dil**
Sunucunun varsayılan dilini seçin. Tercihi olmayan üyeler bu dili görür; tercihleri olanlar kendi dilini korur.

**Aktif dil:** Türkçe (`tr`)

Not: Fabrika ayarları (reset) sunucu dilini **silmez**; dil ayrı `guild_preferences` tablosunda saklanır ve resetten etkilenmez. Üyeler kendi dillerini `/language` ile seçebilir.

Bu ayarlardan birçoğu web panelinde de var (log sistemi altındaki Ayarlar): log kanalları ve anahtarlar, karşılama, sunucu dili, ticketlar, özel ses odaları, formlar, panel yetkisi (/auth) ve akışlar (/flows).
**Kontroller:**
- 🌐 Sunucu dilini seç
  - 🇬🇧 English — Sunucu varsayılanı: English
  - 🇹🇷 Türkçe — Sunucu varsayılanı: Türkçe
- 🔙 Ana Menüye Dön
**👋 Karşılama**
**👋 Karşılama Ayarları**
Yeni üye karşılamasını ayarla. Ayarlı kanal varsa karşılama oraya gider; kanal yoksa DM denenir, olmazsa otomatik kanal seçilir.

Kanal: **Otomatik** (sistem kanalı / ilk uygun kanal)
Metin: **Varsayılan** sabit karşılama metni

İpucu: metinde member, guild ve mention yer tutucularını süslü parantezle kullanabilirsin (ör. {member}).

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
**Kontroller:**
- 👋 Karşılama Kanalı Seç
- ✏️ Metni Düzenle
- 🤖 Otomatik Kanal
- ✏️ Özel metinler
- 💾 Kaydet [disabled]
- 🗑️
**Karşılama Metni**
- Özel karşılama metni — Boş bırakırsan varsayılan metin kullanılır. member, guild ve mention yer tutucularını kullanabilirsin.
**Kayıt sonrası örnek**
**Karşılama Kaydedildi**
✅ Karşılama ayarı kaydedildi.
**🔑 Yetkiler**
**🔑 Komut Yetkileri**
Bir role komut kullanma yetkisi vermek için rolü seçip komutu seçerek Kaydet'e basın. Bu işlem, `permission add` komutunun yazdığı komut yetkisinin aynısını yazar; web paneli erişimi vermez, o yetki `panel-permission add` altında kalır.

**Özel Komut Yetkileri**
Henüz özel komut yetkisi verilmemiş.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
**Kontroller:**
- 🎭 Bir Rol Seçin
- 🔑 Bir Komut Seçin
  - /purge
  - /modpanel
  - /warn
  - /kick
  - /ban
  - /timeout
  - /kayit
  - /giveaway
  - /ticket
  - /automod
  - /form
  - /forum
  - /level
  - /setup
  - /8ball
  - /analytics
  - /anti-nuke
  - /bot
  - /cat
  - /category-permissions
  - /choose
  - /coinflip
  - /daily
  - /dog
  - /earn
- 💾 Kaydet [disabled]
- 🔙 Ana Menüye Dön
**🎭 Rol Menüleri**
**🎭 Rol Menüleri ve Oto-Rol Kurulumu**
Üyelerin kendi rollerini açılır menüden ya da düğmelerden seçebileceği bir panel yayımlayın ve isterseniz katılan herkese otomatik olarak tek bir rol verin.

**Üyelerin seçebileceği roller:** Henüz rol seçilmedi. Yayımlamadan önce yukarıdan en az bir rol seçin.

**Panel kanalı:** Bu kanal (paneli açtığınız kanal)

**Panel biçimi:** Açılır menü

**Katılım oto-rolü:** Yok (oto-rol kapalı)
**Kontroller:**
- ① Üyelerin seçebileceği roller (en fazla 25)...
- ② Panel kanalı (bu kanal için boş bırakın)...
- ③ Panel biçimi...
  - 📋 Açılır menü
  - 🔘 Değiştirme düğmeleri (en fazla 5 rol)
- Katılım oto-rolü (yoksa boş bırakın)...
- 🚀 Paneli Yayımla
- 👋 Oto-Rolü Kaydet
- ↩️ 🔙 Ana Menüye Dön
**✅ Katılım Doğrulaması**
**Katılım doğrulaması**
Kapı kanalını, doğrulanmış rolü ve bekleme süresini seçip Kaydet’e bas. Katılım kapısı filtrelerinden geçen üyeler süre dolmadan kapı kanalındaki doğrulama butonuna basmak zorunda.

Kapı kanalı: Henüz kanal seçilmedi

Doğrulanmış rolü: Rol yok (buton yalnızca bekleyen durumu temizler)

Doğrulama süresi şu kadar sonra doluyor: 86400 saniye
**Kontroller:**
- Kapı kanalını seç
- Doğrulanmış rolü seç
- Üyeler doğrulamak için ne kadar bekleyebilir?
  - 1 saat
  - 6 saat
  - 24 saat
  - 3 gün
  - Asla dolmuyor
- 💾 Kaydet
- ↩️ 🔙 Ana Menüye Dön
**Durum özeti — kayıt sonrası hâli**
**⚙️ Kumiho Sistem Kurulum Menüsü**
Lütfen aşağıdaki menüden yapılandırmak istediğiniz sistemi seçin.

📊 Sistem Durumu

- Log Sistemi: ✅ Kurulu
- Ticket Sistemi: ✅ Kurulu
- Özel Ses Odaları: ✅ Kurulu
- Seviye Sistemi: ✅ Kurulu
- Başvuru Sistemi: ✅ Kurulu
- Öneri Sistemi: ✅ Kurulu
- Otomoderasyon: ✅ Kurulu
- Forum Sistemleri: ✅ Kurulu
- Çekiliş Sistemi: ✅ Kurulu
- Dil: ✅ Kurulu
- Karşılama: ✅ Kurulu

### Ekonomi paneli girişi
**ℹ️ Ekonomi Paneli**
Eşya almak için **Satın Al**, satmak için **Eşya Sat** butonuna basın; eşya seçimi, adedi ve onay adımı panelden yapılır.
*Kumiho • /econpanel*
**Kontroller:**
- 🛒 Satın Al
- 🪙 Eşya Sat
- 💰 Bakiye
- 🎒 Envanter

#### Ekonomi paneli iç akışları (Satın Al ürün listesi, onay)
🛒 Mağazadan bir eşya seçin:
- Eşya seçin…
  - Fishing Rod 🎣 — 500 coin
  - Hunting Rifle 🎯 — 1.000 coin
  - Steel Pickaxe ⛏️ — 2.000 coin
  - Lucky Gem 💎 — 2.500 coin
  - Shield Padlock 🔒 — 1.500 coin
  - Gold Bank Card 💳 — 3.000 coin
  - Four-Leaf Clover 🍀 — 800 coin
  - Scratch Card 🎟️ — 200 coin
  - Wheat Seeds 🌾 — 50 coin
  - Carrot Seeds 🥕 — 100 coin
  - Melon Seeds 🍈 — 200 coin
  - Engagement Ring 💍 — 50.000 coin
  - Custom Color Perk 🎨 — 50.000 coin
  - Custom Title Perk 🏷️ — 100.000 coin
  - Master's Crown 👑 — 250.000 coin
**Satın Alma Onayı**
**Fishing Rod 🎣** — `500` coin karşılığında alınacak.
Onaylıyor musunuz?
- ✅ Onayla
- ❌ Vazgeç

### Çekiliş paneli girişi
**🎉 Çekiliş Başlat**
Aşağıdaki butona tıklayın, süre ve ödülü formda yazın, onayın ve çekiliş başlasın. Komut veya süre biçimi yazmanız gerekmez.
- Kanal: <#2002>
*Kumiho • Çekiliş Sistemi*
**Kontroller:**
- 🎉 Çekiliş Başlat

#### Çekiliş paneli iç akışları (başlatma formu, onay)
- 🎉 Çekiliş Başlat
**🎉 Çekiliş Başlat**
- Süre — Örn: 10m, 2h, 30s, 1d (birimsiz sayı dakika demektir)
- Ödül — Örn: Nitro, 1000 puan...
- Coin/XP ödülü (isteğe bağlı) — İsteğe bağlı: coins:500 veya xp:250
- ✅ Onayla ve Başlat
- ❌ Vazgeç

### Destek bileti bilgi paneli
**🎫 Ticket Sistemi Kurulumu**
**Destek Paneli Gönder** butonuna tıklayarak kullanıcıların destek talebi açabileceği paneli mevcut kanala gönderebilirsiniz.

Kategori, yetkili rolleri ve log kanalını aşağıdaki panelden veya **Web Dashboard** üzerinden yapılandırabilirsiniz.

💾 Kaydet ilk anda pasiftir; yukarıdan seçimlerinizi yapınca açılır.
- Kurulum Paneli: `/ticket` • `f.ticket`
- Destek Paneli Gönder: `/ticket setup` • `f.ticket setup`
- Bilete Üye Ekle / Çıkar: `/ticket add|remove`
- Bileti Sahiplen: Destek ekibi, bilet panelindeki Sahiplen butonuyla bileti üstlenebilir.
*Kumiho • Destek ve İletişim*
**Kontroller:**
- 📁 Biletlerin Açılacağı Kategoriyi Seç
- 📝 Ticket Log Kanalını Seç
- 🛡️ Yetkili (Destek) Rolünü Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
- 📩 Destek Paneli Gönder

### Destek bileti paneli girişi
**🎟️ Destek Merkezi**
Sorunuz mu var? Destek ekibimizle iletişime geçmek için aşağıdaki **Ticket Aç** butonuna tıklayın.
- Nasıl çalışır?: 1️⃣ **Ticket Aç** butonuna tıklayın
2️⃣ Açılan formda talebinizin sebebini yazın
3️⃣ Size özel bir destek kanalı açılır
*Kumiho • Destek Merkezi*
**Kontroller:**
- 🎟️ Ticket Aç
**✅ Destek Paneli Gönderildi**
Panel <#2002> kanalına gönderildi. Kullanıcılar artık buton üzerinden bilet açabilir.
*Kumiho • Destek ve İletişim*

### Başvuru formu girişleri
- Formu Doldur
- Onayla
- Reddet
- 🎫 Ticket Aç
- ⚙️ Ayarlar


## 5. Örnek hata mesajları

### Bilinmeyen komut yazıldığında
**❌ Komut bulunamadı**
Aradığınız komut bulunamadı. Yazımınızı kontrol edip tekrar deneyin.
Doğru kullanım için `f.help` yazabilirsiniz.
**Kontroller:**
- ❓ Örnek kullanım

### Yetki yetersizken
**❌ Yetki reddedildi**
Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: `Üyeleri Yasakla`.
Bu yetki genellikle bir rolde bulunur; sende olması gerektiğini düşünüyorsan sunucu yöneticisinden isteyebilirsin.
Doğru kullanım için `f.help ban` yazabilirsiniz.
**Kontroller:**
- ❓ Örnek kullanım

### Özel rol gerekirken
**❌ Yetki reddedildi**
Bu komutu kullanmak için Web Panel üzerinden atanan özel role sahip değilsiniz. Sende olması gerektiğini düşünüyorsan sunucu yöneticisinden isteyebilirsin.
Doğru kullanım için `f.help timeout` yazabilirsiniz.
**Kontroller:**
- ❓ Örnek kullanım

### Gerekli argüman eksikken
**❌ Eksik bilgi**
`user` bilgisi eksik. Komutu doğru şekilde doldurup tekrar deneyin.

**Örnek kullanım:** `f.warn <user> [reason]`
Doğru kullanım için `f.help warn` yazabilirsiniz.
**Kontroller:**
- ❓ Örnek kullanım

### Çok sık kullanıldığında (bekleme süresi)
**⏳ Biraz bekleyin**
Bu komutu tekrar kullanabilmek için **720 dakika** beklemelisiniz.
Doğru kullanım için `f.help daily` yazabilirsiniz.
**Kontroller:**
- ❓ Örnek kullanım

### Rol botun üstündeyken (ödül kaydedilemezken)
**❌ Rol Botun Üstünde**
<@&4004> rolü botun en üst rolünün üstünde (veya aynı seviyede); bot bu rolü veremediği için ödül kaydedilmedi. Daha alçak bir rol seç.
*Kumiho • /level reward_add*


## 6. Dil seçimi akışı

### Tur öncesi dil kapısı
**👋 Kumiho'ya hoş geldin! / 👋 Welcome to Kumiho!**
Önce dilini seç / Pick your language first:

(Şimdilik geç — sonra /language ile değiştirebilirsin. / Skip for now — you can change it later with /language.)
*Yanıtlar yalnızca sana görünür • Kumiho Turu*
**Kontroller:**
- Türkçe
- English
- Geç/Skip

### Kişisel dil paneli (üye gözünden)
**🌐 Dilin**
Şu an: **Türkçe** (tercihin) · Sunucu varsayılanı: **English**

Bir dil seç veya kendi tercihini sıfırla.
**Kontroller:**
- Türkçe ✅ [disabled]
- English
- Deutsch
- Français
- Español
- Sıfırla

### Kişisel dil paneli (yönetici gözünden)
**🌐 Dilin**
Şu an: **Türkçe** (tercihin) · Sunucu varsayılanı: **English**

Bir dil seç veya kendi tercihini sıfırla.
**Kontroller:**
- Türkçe ✅ [disabled]
- English
- Deutsch
- Français
- Español
- Sıfırla
- Sunucu: Türkçe
- Sunucu: English ✅ [disabled]
- Sunucu: Deutsch
- Sunucu: Français
- Sunucu: Español

Seçimden sonra tur, seçilen dilde açılır (bkz. bölüm 2).
