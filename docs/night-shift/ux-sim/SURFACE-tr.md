# Kullanıcı yüzey anlık görüntüsü

Bu dosya, botu ilk kez gören bir kullanıcının karşılaşacağı metinlerin tamamını içerir: yardım menüsü, adım adım tur, tüm komutlar, panel girişleri, örnek hata mesajları ve dil seçimi akışı. Örnek sunucu: kanallar #genel, #duyurular, #mod-log; roller Kurucu, Moderatör, Üye. Bot kullanıcı adı örneği: Kumiho. Aşağıdaki sayfalar sunucu kurucusu gözünden render edildi; komut listesinde herkesin görebileceği tüm komutlar yer alır.

## 1. Yardım menüsü

### Açılış paneli ve menü kontrolleri
**❓ Etkileşimli Yardım Merkezi ❓**
Hoş geldin! Kullanılabilir araç setlerini ve modülleri aşağıdaki seçim menüsünden rahatça gezebilirsin.

**Hızlı Gezinme:**
Bu menüyü istediğin zaman tamamen atlayabilirsin: `f.help [command]`
**Kontroller:**
- Komutları görmek için bir kategori seç...
  - ⚙️ Yönetim ve Ayarlar — Yönetim ve Ayarlar kategorisinde 19 komut.
  - 🔨 Moderasyon — Moderasyon kategorisinde 27 komut.
  - 🛡️ Yetkilendirme — Yetkilendirme kategorisinde 5 komut.
  - 💰 Gelişim ve Ekonomi — Gelişim ve Ekonomi kategorisinde 16 komut.
  - 📝 Başvuru ve Formlar — Başvuru ve Formlar kategorisinde 5 komut.
  - 🎮 Eğlence ve Araçlar — Eğlence ve Araçlar kategorisinde 38 komut.
  - 🎉 Genel Araçlar — Genel Araçlar kategorisinde 11 komut.
  - 🎙️ Özel Ses Odaları — Özel Ses Odaları kategorisinde 1 komut.
  - 🎫 Destek ve İletişim — Destek ve İletişim kategorisinde 1 komut.
  - 📜 General — General kategorisinde 1 komut.
- ⬅️ Önceki [disabled]
- Sayfa 1/1 [disabled]
- ➡️ Sonraki [disabled]
- 🤖 Sunucuna Ekle (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
### Kategori sayfaları
#### Yönetim ve Ayarlar — Sayfa 1
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.db`: Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- `f.dblog`: db_event_logs son kayıtlarını listeler.
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yönetim ve Ayarlar — Sayfa 2
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.forum`: Forum kanallarını oluşturur ve yönetir
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yönetim ve Ayarlar — Sayfa 3
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.[language|dil]`: Dil panelini açar (yalnızca size görünür).
- `f.log`: Log sistemi kurulum panelini açar.
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.setup`: Sunucu kurulum ve yonetim panelini acar.
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[sync_roles|rol_senkronize|rolesync]`: Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yönetim ve Ayarlar — Sayfa 4
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar komutları.**

**Komut Listesi:**
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 1
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.ban`: Bir üyeyi sunucudan kalıcı olarak banlar
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 2
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.kayit`: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- `f.kick`: Bir üyeyi sunucudan atar (kick)
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Butonlu moderatör kontrol panelini açar
- `f.nuke`: Kanalı klonlayıp eski kanalı silerek sıfırlar
- `f.purge`: Kanaldan belirtilen sayıda mesajı toplu olarak siler
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 3
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.ses`: Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- `f.[slowmode|yavasmod|slow]`: Kanalın yavaş mod (slowmode) süresini ayarlar
- `f.softban`: Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- `f.timeout`: Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- `f.unban`: Banlı bir kullanıcının sunucu banını kaldırır
- `f.untimeout`: Bir üyenin susturmasını (timeout) kaldırır
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 4
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Moderasyon — Sayfa 5
**🔨 Moderasyon 🔨**
**Moderasyon komutları.**

**Komut Listesi:**
- `f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Yetkilendirme — Sayfa 1
**🛡️ Yetkilendirme 🛡️**
**Yetkilendirme komutları.**

**Komut Listesi:**
- `f.[category-permissions|kategori-izinleri]`: Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- `f.[command-disable|komut-kapat]`: Belirtilen komutu sunucu genelinde kapatır. (prefix)
- `f.[command-enable|komut-ac]`: Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- `f.[panel-permission|panel-yetki]`: Web paneli erişim yetkilerini yönetin (prefix)
- `f.[yetki|permission]`: Komut ve panel yetkilerini yönetin
*Kesin argüman kuralları için f.help [command] kullan.*
#### Gelişim ve Ekonomi — Sayfa 1
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi komutları.**

**Komut Listesi:**
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.daily`: Günlük ödülünüzü alır.
- `f.earn`: Küçük işler ve toplama ile coin kazanma komutları.
- `f.[econpanel|marketpanel|pazar]`: Butonlu ekonomi panelini açar (eşya al/sat).
- `f.farm`: Sanal tarlanızı yönetir.
- `f.gamble`: Yazı tura ile bahis oynar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Gelişim ve Ekonomi — Sayfa 2
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi komutları.**

**Komut Listesi:**
- `f.[inventory|inv]`: Envanterinizi gösterir.
- `f.leaderboard`: XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- `f.level`: Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- `f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları listeler.
- `f.[pay|give]`: Başka bir üyeye para gönderir.
- `f.perk`: Satın alınan ekonomik ayrıcalıkları yönetir.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Gelişim ve Ekonomi — Sayfa 3
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi komutları.**

**Komut Listesi:**
- `f.rank`: Bir üyenin seviye kartını gösterir.
- `f.social`: Sosyal ekonomi komutları: soygun ve evlilik.
- `f.[wallet|balance|bal]`: Cüzdan ve banka bakiyesini gösterir.
- `f.work`: Çalışarak para kazanır.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Başvuru ve Formlar — Sayfa 1
**📝 Başvuru ve Formlar 📝**
**Başvuru ve Formlar komutları.**

**Komut Listesi:**
- `f.[form|basvuru|app]`: Form sisteminin kurulum panelini açar.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 1
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.8ball`: Ask the magic 8ball a question.
- `f.bite`: Bite someone.
- `f.blush`: Blush.
- `f.boop`: Boop someone.
- `f.[cat|meow]`: Get a random cat picture.
- `f.[choose|choice]`: Let the bot choose between options.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 2
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.[coinflip|cf]`: Flip a coin.
- `f.cry`: Cry.
- `f.cuddle`: Cuddle with someone.
- `f.dance`: Dance.
- `f.[dog|woof]`: Get a random dog picture.
- `f.fact`: Get a random interesting fact.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 3
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.[funpanel|eglencepanel]`: Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- `f.highfive`: High-five someone.
- `f.[howaustic|howautistic]`: Measure how autistic someone is.
- `f.howgay`: Measure how gay someone is.
- `f.hug`: Hug someone.
- `f.iq`: Measure someone's IQ.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 4
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.joke`: Get a random joke.
- `f.kiss`: Kiss someone.
- `f.laugh`: Laugh.
- `f.lick`: Lick someone.
- `f.love`: Measures the love between two users.
- `f.meme`: Get a random meme from Reddit.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 5
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.mock`: Mock a user's message.
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- `f.pat`: Pat someone.
- `f.poke`: Poke someone.
- `f.punch`: Punch someone.
- `f.[rage|ragebait|rb]`: Gives ragebait points to a user.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 6
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.[roll|dice]`: Roll a dice.
- `f.rps`: Play Rock Paper Scissors.
- `f.say`: Make the bot say something.
- `f.slap`: Slap someone.
- `f.tickle`: Tickle someone.
- `f.trivia`: Play a trivia question.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Eğlence ve Araçlar — Sayfa 7
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar komutları.**

**Komut Listesi:**
- `f.wave`: Wave at someone.
- `f.yeet`: Yeet someone.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Genel Araçlar — Sayfa 1
**🎉 Genel Araçlar 🎉**
**Genel Araçlar komutları.**

**Komut Listesi:**
- `f.[about|botinfo|stats]`: Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `f.[avatar|pfp|profile picture]`: Bir kullanıcının avatarını gösterir
- `f.banner`: Bir kullanıcının profil banner görselini gösterir
- `f.[giveaway|gway|cekilis]`: Çekilişleri başlatır ve yönetir
- `f.[giveawaypanel|cekilispanel]`: Çekiliş başlatma panelini açar (buton -> form -> onay).
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri seçim menüsünden listeleyip onaylama, reddetme veya değerlendirme paneli açar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Genel Araçlar — Sayfa 2
**🎉 Genel Araçlar 🎉**
**Genel Araçlar komutları.**

**Komut Listesi:**
- `f.owners`: Botun sahiplerini listeler
- `f.ping`: Botun yanıt gecikmesini ölçer.
- `f.[suggest|oneri]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.
- `f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için butonlu hızlı yardım turunu açar.
- `f.[userinfo|ui|whois]`: Bir kullanıcı hakkında ayrıntılı bilgi gösterir
*Kesin argüman kuralları için f.help [command] kullan.*
#### Özel Ses Odaları — Sayfa 1
**🎙️ Özel Ses Odaları 🎙️**
**Özel Ses Odaları komutları.**

**Komut Listesi:**
- `f.[room-setup|oda|oda-kurulum]`: Özel ses odası sistemini kurar.
*Kesin argüman kuralları için f.help [command] kullan.*
#### Destek ve İletişim — Sayfa 1
**🎫 Destek ve İletişim 🎫**
**Destek ve İletişim komutları.**

**Komut Listesi:**
- `f.[ticket|bilet]`: Opens the support ticket setup panel.
*Kesin argüman kuralları için f.help [command] kullan.*
#### General — Sayfa 1
**📜 General 📜**
**General komutları.**

**Komut Listesi:**
- `f.[help|h]`: Yardım panelini açar.
*Kesin argüman kuralları için f.help [command] kullan.*
### Kategori detay sayfaları
**📜 ApplicationEvents 📜**
**Captures application outcomes (tag changes) in forum channels and posts them to the application log channel.**

**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.db`: Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- `f.dblog`: db_event_logs son kayıtlarını listeler.

**💰 Gelişim ve Ekonomi 💰**
**Persistent economy game: wallet, bank, inventory, gambling, farm and perks.**
- `f.daily`: Günlük ödülünüzü alır.
- `f.earn`: Küçük işler ve toplama ile coin kazanma komutları.
- `f.[econpanel|marketpanel|pazar]`: Butonlu ekonomi panelini açar (eşya al/sat).
- `f.farm`: Sanal tarlanızı yönetir.
- `f.gamble`: Yazı tura ile bahis oynar.
- `f.[inventory|inv]`: Envanterinizi gösterir.
- `f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları listeler.
- `f.[pay|give]`: Başka bir üyeye para gönderir.
- `f.perk`: Satın alınan ekonomik ayrıcalıkları yönetir.
- `f.social`: Sosyal ekonomi komutları: soygun ve evlilik.
- `f.[wallet|balance|bal]`: Cüzdan ve banka bakiyesini gösterir.
- `f.work`: Çalışarak para kazanır.

**📝 Başvuru ve Formlar 📝**
*Kategori açıklaması belirtilmemiş.*
- `f.[form|basvuru|app]`: Form sisteminin kurulum panelini açar.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.forum`: Forum kanallarını oluşturur ve yönetir
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.

**🎮 Eğlence ve Araçlar 🎮**
*Kategori açıklaması belirtilmemiş.*
- `f.8ball`: Ask the magic 8ball a question.
- `f.bite`: Bite someone.
- `f.blush`: Blush.
- `f.boop`: Boop someone.
- `f.[cat|meow]`: Get a random cat picture.
- `f.[choose|choice]`: Let the bot choose between options.
- `f.[coinflip|cf]`: Flip a coin.
- `f.cry`: Cry.
- `f.cuddle`: Cuddle with someone.
- `f.dance`: Dance.
- `f.[dog|woof]`: Get a random dog picture.
- `f.fact`: Get a random interesting fact.
- `f.[funpanel|eglencepanel]`: Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- `f.highfive`: High-five someone.
- `f.[howaustic|howautistic]`: Measure how autistic someone is.
- `f.howgay`: Measure how gay someone is.
- `f.hug`: Hug someone.
- `f.iq`: Measure someone's IQ.
- `f.joke`: Get a random joke.
- `f.kiss`: Kiss someone.
- `f.laugh`: Laugh.
- `f.lick`: Lick someone.
- `f.love`: Measures the love between two users.
- `f.meme`: Get a random meme from Reddit.
- `f.mock`: Mock a user's message.
- `f.pat`: Pat someone.
- `f.poke`: Poke someone.
- `f.punch`: Punch someone.
- `f.[rage|ragebait|rb]`: Gives ragebait points to a user.
- `f.[roll|dice]`: Roll a dice.
- `f.rps`: Play Rock Paper Scissors.
- `f.say`: Make the bot say something.
- `f.slap`: Slap someone.
- `f.tickle`: Tickle someone.
- `f.trivia`: Play a trivia question.
- `f.wave`: Wave at someone.
- `f.yeet`: Yeet someone.

**🎉 Genel Araçlar 🎉**
*Kategori açıklaması belirtilmemiş.*
- `f.[giveaway|gway|cekilis]`: Çekilişleri başlatır ve yönetir
- `f.[giveawaypanel|cekilispanel]`: Çekiliş başlatma panelini açar (buton -> form -> onay).

**📜 InviteEvents 📜**
**Manages invite tracking and keeps the invite log (davet_channel).**

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[language|dil]`: Dil panelini açar (yalnızca size görünür).

**⭐ Gelişim ve Ekonomi ⭐**
*Kategori açıklaması belirtilmemiş.*
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard`: XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- `f.level`: Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- `f.rank`: Bir üyenin seviye kartını gösterir.

**📜 Members 📜**
**Member leave/join events and role management.**

**📜 Messages 📜**
**Captures and logs message deletion and edit events.**

**🔨 Moderasyon 🔨**
**Server moderation commands. Every action is logged to the database.**
- `f.ban`: Bir üyeyi sunucudan kalıcı olarak banlar
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- `f.kayit`: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- `f.kick`: Bir üyeyi sunucudan atar (kick)
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Butonlu moderatör kontrol panelini açar
- `f.nuke`: Kanalı klonlayıp eski kanalı silerek sıfırlar
- `f.purge`: Kanaldan belirtilen sayıda mesajı toplu olarak siler
- `f.ses`: Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- `f.[slowmode|yavasmod|slow]`: Kanalın yavaş mod (slowmode) süresini ayarlar
- `f.softban`: Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- `f.timeout`: Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- `f.unban`: Banlı bir kullanıcının sunucu banını kaldırır
- `f.untimeout`: Bir üyenin susturmasını (timeout) kaldırır
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
- `f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).

**📜 ModerationEvents 📜**
**Captures manual (right-click) moderation actions from the audit log and logs them.**

**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir

**📜 OfflineForms 📜**
*Kategori açıklaması belirtilmemiş.*

**🧭 Genel Araçlar 🧭**
**Button help tour (f.tur / /tur).**
- `f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için butonlu hızlı yardım turunu açar.

**📜 OnboardingEvents 📜**
**Yeni üye karşılama olayları.**

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).

**🛡️ Yetkilendirme 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.[category-permissions|kategori-izinleri]`: Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- `f.[command-disable|komut-kapat]`: Belirtilen komutu sunucu genelinde kapatır. (prefix)
- `f.[command-enable|komut-ac]`: Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- `f.[panel-permission|panel-yetki]`: Web paneli erişim yetkilerini yönetin (prefix)
- `f.[yetki|permission]`: Komut ve panel yetkilerini yönetin

**🎙️ Özel Ses Odaları 🎙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[room-setup|oda|oda-kurulum]`: Özel ses odası sistemini kurar.

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[sync_roles|rol_senkronize|rolesync]`: Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).

**📜 ServerEvents 📜**
**Captures server and moderator events and forwards them to log channels.**

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.log`: Log sistemi kurulum panelini açar.

**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.setup`: Sunucu kurulum ve yonetim panelini acar.

**💡 Genel Araçlar 💡**
*Kategori açıklaması belirtilmemiş.*
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri seçim menüsünden listeleyip onaylama, reddetme veya değerlendirme paneli açar.
- `f.[suggest|oneri]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.

**🎫 Destek ve İletişim 🎫**
*Kategori açıklaması belirtilmemiş.*
- `f.[ticket|bilet]`: Opens the support ticket setup panel.

**🔧 Genel Araçlar 🔧**
*Kategori açıklaması belirtilmemiş.*
- `f.[about|botinfo|stats]`: Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `f.[avatar|pfp|profile picture]`: Bir kullanıcının avatarını gösterir
- `f.banner`: Bir kullanıcının profil banner görselini gösterir
- `f.owners`: Botun sahiplerini listeler
- `f.ping`: Botun yanıt gecikmesini ölçer.
- `f.[userinfo|ui|whois]`: Bir kullanıcı hakkında ayrıntılı bilgi gösterir

**📜 VoiceEvents 📜**
**Logs voice join/leave/channel-switch events and computes durations.**

### Grup sayfaları
#### `f.automod`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

#### `f.ban`
**🔨 BAN 🔨**
Bir üyeyi sunucudan kalıcı olarak banlar
- Grup Temel İmzası: ```json
f.ban```
- Kullanılabilir Alt Komutlar: `ban ban` - Bir üyeyi sunucudan kalıcı olarak banlar
`ban softban` - Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
`ban unban` - Banlı bir kullanıcının sunucu banını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- Grup Temel İmzası: ```json
f.[category-permissions|kategori-izinleri]```
- Kullanılabilir Alt Komutlar: `category-permissions set-role` - Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
`category-permissions sync` - Slash komutlarını bu sunucuya senkronize eder.

- Kısayol Takma Adları: `kategori-izinleri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.db`
**⚙️ DB ⚙️**
Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- Grup Temel İmzası: ```json
f.db```
- Kullanılabilir Alt Komutlar: `db app` - Açıklama yok.
`db invite` - Açıklama yok.
`db mod` - Açıklama yok.
`db role` - Açıklama yok.
`db server` - Açıklama yok.
`db text` - Açıklama yok.
`db ticket` - Açıklama yok.
`db voice` - Açıklama yok.
`db warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.earn`
**💰 EARN 💰**
Küçük işler ve toplama ile coin kazanma komutları.
- Grup Temel İmzası: ```json
f.earn```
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
f.farm```
- Kullanılabilir Alt Komutlar: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.form`
**📝 FORM 📝**
Form sisteminin kurulum panelini açar.
- Grup Temel İmzası: ```json
f.[form|basvuru|app]```
- Kullanılabilir Alt Komutlar: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Yeni bir özel form oluşturur (kayıt, rol başvurusu veya itiraf formu).
`form sil` - Belirtilen metin kanalını kalıcı olarak siler

- Kısayol Takma Adları: `basvuru` `app`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Forum kanallarını oluşturur ve yönetir
- Grup Temel İmzası: ```json
f.forum```
- Kullanılabilir Alt Komutlar: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.gamble`
**💰 GAMBLE 💰**
Yazı tura ile bahis oynar.
- Grup Temel İmzası: ```json
f.gamble```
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
f.[giveaway|gway|cekilis]```
- Kullanılabilir Alt Komutlar: `giveaway end` - Aktif bir çekilişi erken bitirir.
`giveaway list` - Bu sunucudaki aktif çekilişleri listeler.
`giveaway reroll` - Bitmiş bir çekiliş için yeniden kazanan seçer
`giveaway start` - Aktif kanalda çekiliş başlatır.

- Kısayol Takma Adları: `gway` `cekilis`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.inventory`
**💰 INVENTORY 💰**
Envanterinizi gösterir.
- Grup Temel İmzası: ```json
f.[inventory|inv]```
- Kullanılabilir Alt Komutlar: `inventory use` - Uses a usable item from inventory.

- Kısayol Takma Adları: `inv`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.kanal`
**🔨 KANAL 🔨**
Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- Grup Temel İmzası: ```json
f.kanal```
- Kullanılabilir Alt Komutlar: `kanal nuke` - Kanalı klonlayıp eski kanalı silerek sıfırlar
`kanal olustur` - Sunucuda yeni bir metin kanalı oluşturur
`kanal sil` - Belirtilen metin kanalını kalıcı olarak siler
`kanal slowmode` - Kanalın yavaş mod (slowmode) süresini ayarlar

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- Grup Temel İmzası: ```json
f.kayit```
- Kullanılabilir Alt Komutlar: `kayit liste` - Sunucunun moderasyon işlem geçmişini listeler.
`kayit uyari-sil` - Tek bir uyarı kaydını sistemden siler
`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- Grup Temel İmzası: ```json
f.leaderboard```
- Kullanılabilir Alt Komutlar: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.level`
**⭐ LEVEL ⭐**
Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- Grup Temel İmzası: ```json
f.level```
- Kullanılabilir Alt Komutlar: `level add` - Manually adds XP to a member.
`level channel_remove` - Seviye atlama duyurularını kapatır.
`level channel_set` - Seviye atlama duyuruları için kanal ayarlar.
`level ignore_add` - Bir kanalı XP kazanımından muaf tutar.
`level ignore_remove` - Bir kanalın XP muafiyetini kaldırır.
`level multiplier_add` - Bir role XP çarpanı ekler.
`level multiplier_list` - Tanımlı XP çarpanlarını listeler.
`level multiplier_remove` - Bir rolün XP çarpanını kaldırır.
`level rank_bg` - Rank kartı arka planını web üzerinden değiştirmek için geçici bağlantı oluşturur.
`level rank_color` - Rank kartı tema rengini değiştirir.
`level remove` - Manually removes XP from a member.
`level reward_add` - Bir seviye için rol ödülü tanımlar.
`level reward_list` - Tanımlı seviye rol ödüllerini listeler.
`level reward_remove` - Bir seviyenin rol ödülünü kaldırır.
`level xp_rate_set` - Sunucunun mesaj başına XP aralığını ayarlar.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.log`
**⚙️ LOG ⚙️**
Log sistemi kurulum panelini açar.
- Grup Temel İmzası: ```json
f.log```
- Kullanılabilir Alt Komutlar: `log app` - Açıklama yok.
`log invite` - Açıklama yok.
`log mod` - Açıklama yok.
`log role` - Açıklama yok.
`log server` - Açıklama yok.
`log set` - Bir log türü için kanal ayarlar.
`log text` - Açıklama yok.
`log ticket` - Açıklama yok.
`log voice` - Açıklama yok.
`log warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.market`
**💰 MARKET 💰**
Ekonomi mağazasındaki eşyaları listeler.
- Grup Temel İmzası: ```json
f.[market|shop|store]```
- Kullanılabilir Alt Komutlar: `market buy` - Mağazadan bir eşya satın alır.
`market sell` - Envanterdeki bir eşyayı satar.

- Kısayol Takma Adları: `shop` `store`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.nsfw`
**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir

#### `f.owner`
**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Web paneli erişim yetkilerini yönetin (prefix)
- Grup Temel İmzası: ```json
f.[panel-permission|panel-yetki]```
- Kullanılabilir Alt Komutlar: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Kısayol Takma Adları: `panel-yetki`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.perk`
**💰 PERK 💰**
Satın alınan ekonomik ayrıcalıkları yönetir.
- Grup Temel İmzası: ```json
f.perk```
- Kullanılabilir Alt Komutlar: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Grup Temel İmzası: ```json
f.[rage|ragebait|rb]```
- Kullanılabilir Alt Komutlar: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Belirtilen log türünün kanalını ayarlar (türler: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).

- Kısayol Takma Adları: `ragebait` `rb`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.ses`
**🔨 SES 🔨**
Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- Grup Temel İmzası: ```json
f.ses```
- Kullanılabilir Alt Komutlar: `ses deafen` - Bir üyeyi ses kanalında sağırlaştırır
`ses disconnect` - Bir üyeyi bulunduğu ses kanalından çıkarır
`ses move` - Bir üyeyi başka bir ses kanalına taşır
`ses mute` - Bir üyeyi ses kanalında susturur
`ses undeafen` - Bir üyenin ses kanalı sağırlaştırmasını kaldırır
`ses unmute` - Bir üyenin ses kanalı susturmasını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Sunucu kurulum ve yonetim panelini acar.
- Grup Temel İmzası: ```json
f.setup```
- Kullanılabilir Alt Komutlar: `setup sync-roles` - Kullanici rollerini veritabaniyla senkronize eder.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.social`
**💰 SOCIAL 💰**
Sosyal ekonomi komutları: soygun ve evlilik.
- Grup Temel İmzası: ```json
f.social```
- Kullanılabilir Alt Komutlar: `social divorce` - Evliliğinizi sonlandırır.
`social marry` - Bir üyeye evlenme teklifi eder.
`social rob` - Başka bir üyeyi soymaya çalışır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.suggest`
**💡 SUGGEST 💡**
Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.
- Grup Temel İmzası: ```json
f.[suggest|oneri]```
- Kullanılabilir Alt Komutlar: `suggest approve` - Bir öneriyi onaylar.
`suggest channel` - Önerilerin gönderileceği kanalı ayarlar.
`suggest consider` - Bir öneriyi değerlendirmeye alır.
`suggest deny` - Bir öneriyi reddeder.
`suggest send` - Sunucuya yeni bir öneri gönderir.

- Kısayol Takma Adları: `oneri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Grup Temel İmzası: ```json
f.[ticket|bilet]```
- Kullanılabilir Alt Komutlar: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Sunucu kurulum ve yonetim panelini acar.

- Kısayol Takma Adları: `bilet`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- Grup Temel İmzası: ```json
f.timeout```
- Kullanılabilir Alt Komutlar: `timeout timeout` - Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
`timeout untimeout` - Bir üyenin susturmasını (timeout) kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.wallet`
**💰 WALLET 💰**
Cüzdan ve banka bakiyesini gösterir.
- Grup Temel İmzası: ```json
f.[wallet|balance|bal]```
- Kullanılabilir Alt Komutlar: `wallet cooldowns` - Ekonomi bekleme sürelerinizi gösterir.
`wallet deposit` - Parayı cüzdandan bankaya yatırır.
`wallet leaderboard` - Sunucunun en zengin üyelerini listeler.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Parayı bankadan cüzdana çeker.

- Kısayol Takma Adları: `balance` `bal`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Komut ve panel yetkilerini yönetin
- Grup Temel İmzası: ```json
f.[yetki|permission]```
- Kullanılabilir Alt Komutlar: `yetki komut-ac` - Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
`yetki komut-kapat` - Belirtilen komutu sunucu genelinde kapatır.
`yetki liste` - Sunucunun özel komut izinlerini listeler.
`yetki panel-ekle` - Belirli bir role veya üyeye web panel yetkisi tanımlar.
`yetki panel-liste` - Web panel yetkisi olan kişi ve rolleri listeler.
`yetki panel-sil` - Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
`yetki rol-ekle` - Bir komutu kullanabilmesi için belirli bir role yetki verir
`yetki rol-kaldir` - Bir komutun yetkisini belirli bir rolden alır

- Kısayol Takma Adları: `permission`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*


## 2. Tur: adım adım

### Yeni üyeye karşılama mesajı
**🎉 Example Community sunucusuna hoş geldin, alex!**
Ben **Kumiho** 🤖 Topluluğu yönetmek, eğlenmek ve seviye atlamak için buradayım.

👇 **Bir kategori seç** — sana uygun komutları göstereyim. Sonra **Örnekle Dene** butonuyla güvenli bir örneğe bakabilirsin.

🔒 Merak etme: butonlara bastığında verdiğim yanıtları **yalnızca sen** görürsün, kanala bir şey yazılmaz.

İpucu: `/` yazıp komut adını seçmen yeterli; uzun yazı yazmana gerek yok.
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
### Kategori adımı: 🔧
**🔧 Genel Komutları🔧**
Botun durumu ve kendi profilin hakkında güvenli bilgiler.
- `/ping`: Botun yanıt gecikmesi — zararsız, hemen dene.
- `/about`: Botun sürümü ve çalışma durumu.
- `/avatar`: Kendi avatarını büyütülmüş gör.
- `/userinfo`: Kendi katılım tarihin ve rollerın.
- `/owners`: Bot sahipleri kimler?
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
- `f.modpanel`: Butonlu moderasyon paneli (yetki gerekir).
- `/kick`: Üyeyi sunucudan atmak (yetki gerekir).
- `/ban`: Üyeyi yasaklamak (yetki gerekir).
- `/purge`: Mesajları toplu silmek (yetki gerekir).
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

## 3. Tüm komutlar (önek + eğik çizgi)

Her komut için yardım sayfasında gösterilen metnin aynısı verilmiştir: ad, açıklama, sözdizimi ve varsa kısayollar. Eğik çizgili kullanım satırı, komutun eğik çizgili hâli varsa eklenir.

#### `f.8ball`
**🎮 8ball 🎮**
Ask the magic 8ball a question.

**Usage:** `{prefix}8ball`
- Sözdizimi Biçimi: ```
f.8ball```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/8ball <soru>`
- **Örnek sonuç (statik fixture):**
  - **🎱 8-ball**
  - - Topun cevabı: Evet.

#### `f.about`
**🔧 about 🔧**
Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- Sözdizimi Biçimi: ```
f.[about|botinfo|stats]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `botinfo` `stats`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🤖 Kumiho**
  - - Sürüm ve sistem bilgisi gösterildi.

#### `f.automod`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod antilink`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antilink [action]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod antilink` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod antiprofanity`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antiprofanity [action]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod antiprofanity` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod antispam`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antispam [action]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod antispam` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod antizalgo`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antizalgo [action]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod antizalgo` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod whitelist`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod whitelist`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod whitelist` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod whitelist add`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod whitelist add [domain]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod whitelist add` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.automod whitelist remove`
**🛡️ Moderasyon 🛡️**
*Kategori açıklaması belirtilmemiş.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod whitelist remove [domain]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `automod whitelist remove` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.avatar`
**🔧 avatar 🔧**
Bir kullanıcının avatarını gösterir
- Sözdizimi Biçimi: ```
f.[avatar|pfp|profile picture]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `pfp` `profile picture`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🖼️ Avatar**
  - - alex kullanıcısının avatarı gösterildi.

#### `f.ban`
**🔨 BAN 🔨**
Bir üyeyi sunucudan kalıcı olarak banlar
- Grup Temel İmzası: ```json
f.ban```
- Kullanılabilir Alt Komutlar: `ban ban` - Bir üyeyi sunucudan kalıcı olarak banlar
`ban softban` - Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
`ban unban` - Banlı bir kullanıcının sunucu banını kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/ban`
- **Örnek sonuç (statik fixture):**
  - **🔨 Üye yasaklandı**
  - - alex sunucudan yasaklandı. Sebep: örnek sebep

#### `f.ban ban`
**🔨 ban 🔨**
Bir üyeyi sunucudan kalıcı olarak banlar
- Sözdizimi Biçimi: ```
f.ban```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban ban [user] [reason]`
- **Örnek sonuç (statik fixture):**
  - **🔨 Üye yasaklandı**
  - - alex sunucudan yasaklandı. Sebep: örnek sebep

#### `f.ban softban`
**🔨 softban 🔨**
Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- Sözdizimi Biçimi: ```
f.softban```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban softban [user] [days] [reason]`
- **Örnek sonuç (statik fixture):**
  - **🔨 Üye yasaklandı**
  - - alex sunucudan yasaklandı. Sebep: örnek sebep

#### `f.ban unban`
**🔨 unban 🔨**
Banlı bir kullanıcının sunucu banını kaldırır
- Sözdizimi Biçimi: ```
f.unban```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban unban <user_id> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🔨 Üye yasaklandı**
  - - alex sunucudan yasaklandı. Sebep: örnek sebep

#### `f.banner`
**🔧 banner 🔧**
Bir kullanıcının profil banner görselini gösterir
- Sözdizimi Biçimi: ```
f.banner```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `banner` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.bite`
**🎮 bite 🎮**
Bite someone.

**Usage:** `{prefix}bite`
- Sözdizimi Biçimi: ```
f.bite```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `bite` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.blush`
**🎮 blush 🎮**
Blush.

**Usage:** `{prefix}blush`
- Sözdizimi Biçimi: ```
f.blush```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `blush` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.boop`
**🎮 boop 🎮**
Boop someone.

**Usage:** `{prefix}boop`
- Sözdizimi Biçimi: ```
f.boop```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `boop` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.botban`
**⚙️ botban ⚙️**
Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[botban|banbot]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `banbot`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `botban` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.botunban`
**⚙️ botunban ⚙️**
Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[botunban|unbanbot]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `unbanbot`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `botunban` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`
- Sözdizimi Biçimi: ```
f.[carpanpanel|multiplierpanel|carpan_panel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `multiplierpanel` `carpan_panel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye**
  - - `carpanpanel` tamamlandı; XP ve seviye bilgisi güncellendi.

#### `f.cat`
**🎮 cat 🎮**
Get a random cat picture.

**Usage:** `{prefix}cat`
- Sözdizimi Biçimi: ```
f.[cat|meow]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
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
f.[category-permissions|kategori-izinleri]```
- Kullanılabilir Alt Komutlar: `category-permissions set-role` - Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
`category-permissions sync` - Slash komutlarını bu sunucuya senkronize eder.

- Kısayol Takma Adları: `kategori-izinleri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/category-permissions`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `category-permissions` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.category-permissions set-role`
**🛡️ set-role 🛡️**
Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
- Sözdizimi Biçimi: ```
f.[set-role|rol-ayarla|set_role]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `rol-ayarla` `set_role`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/category-permissions set-role <kategori> <rol> <gorunum>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `category-permissions set-role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.category-permissions sync`
**🛡️ sync 🛡️**
Slash komutlarını bu sunucuya senkronize eder.
- Sözdizimi Biçimi: ```
f.[sync|senkronize|senkron]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `senkronize` `senkron`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/category-permissions sync <kategori>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `category-permissions sync` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.choose`
**🎮 choose 🎮**
Let the bot choose between options.

**Usage:** `{prefix}choose`
- Sözdizimi Biçimi: ```
f.[choose|choice]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `choice`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/choose <secenekler>`
- **Örnek sonuç (statik fixture):**
  - **🎲 Seçim**
  - - Seçildi: pizza

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- Sözdizimi Biçimi: ```
f.clearwarn```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Uyarılar temizlendi**
  - - alex'in uyarıları silindi.

#### `f.coinflip`
**🎮 coinflip 🎮**
Flip a coin.

**Usage:** `{prefix}coinflip`
- Sözdizimi Biçimi: ```
f.[coinflip|cf]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `cf`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/coinflip`
- **Örnek sonuç (statik fixture):**
  - **🪙 Yazı tura**
  - - Sonuç: Yazı

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Belirtilen komutu sunucu genelinde kapatır. (prefix)
- Sözdizimi Biçimi: ```
f.[command-disable|komut-kapat]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `komut-kapat`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `command-disable` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- Sözdizimi Biçimi: ```
f.[command-enable|komut-ac]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `komut-ac`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `command-enable` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).
- Sözdizimi Biçimi: ```
f.create_channel```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `create_channel` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.cry`
**🎮 cry 🎮**
Cry.

**Usage:** `{prefix}cry`
- Sözdizimi Biçimi: ```
f.cry```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `cry` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.cuddle`
**🎮 cuddle 🎮**
Cuddle with someone.

**Usage:** `{prefix}cuddle`
- Sözdizimi Biçimi: ```
f.cuddle```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `cuddle` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.daily`
**💰 daily 💰**
Günlük ödülünüzü alır.
- Sözdizimi Biçimi: ```
f.daily```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/daily`
- **Örnek sonuç (statik fixture):**
  - **🎁 Günlük ödül**
  - - **+500** coin hesabınıza eklendi. Yarın tekrar gelin!

#### `f.dance`
**🎮 dance 🎮**
Dance.

**Usage:** `{prefix}dance`
- Sözdizimi Biçimi: ```
f.dance```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `dance` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.db`
**⚙️ DB ⚙️**
Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- Grup Temel İmzası: ```json
f.db```
- Kullanılabilir Alt Komutlar: `db app` - Açıklama yok.
`db invite` - Açıklama yok.
`db mod` - Açıklama yok.
`db role` - Açıklama yok.
`db server` - Açıklama yok.
`db text` - Açıklama yok.
`db ticket` - Açıklama yok.
`db voice` - Açıklama yok.
`db warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db app`
**⚙️ APP ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.app```
- Kullanılabilir Alt Komutlar: `app accept` - Açıklama yok.
`app create` - Açıklama yok.
`app reject` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db app` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db app accept`
**⚙️ accept ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.accept```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db app accept` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db app create`
**⚙️ create ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.create```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db app create` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db app reject`
**⚙️ reject ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.reject```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db app reject` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db invite`
**⚙️ INVITE ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.invite```
- Kullanılabilir Alt Komutlar: `invite create` - Açıklama yok.
`invite use` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db invite` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db invite create`
**⚙️ create ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.create```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db invite create` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db invite use`
**⚙️ use ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.use```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db invite use` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db mod`
**⚙️ MOD ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.mod```
- Kullanılabilir Alt Komutlar: `mod channel` - Açıklama yok.
`mod msg` - Açıklama yok.
`mod role` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db mod` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db mod channel`
**⚙️ channel ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.channel```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db mod channel` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db mod msg`
**⚙️ msg ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.msg```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db mod msg` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db mod role`
**⚙️ role ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.role```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db mod role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db role`
**⚙️ ROLE ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.role```
- Kullanılabilir Alt Komutlar: `role add` - Açıklama yok.
`role remove` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db role add`
**⚙️ add ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db role add` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db role remove`
**⚙️ remove ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db role remove` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db server`
**⚙️ SERVER ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.server```
- Kullanılabilir Alt Komutlar: `server emoji` - Açıklama yok.
`server perm` - Açıklama yok.
`server role` - Açıklama yok.
`server update` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db server` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db server emoji`
**⚙️ emoji ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.emoji```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db server emoji` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db server perm`
**⚙️ perm ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.perm```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db server perm` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db server role`
**⚙️ role ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.role```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db server role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db server update`
**⚙️ update ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.update```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db server update` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db text`
**⚙️ TEXT ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.text```
- Kullanılabilir Alt Komutlar: `text delete` - Açıklama yok.
`text edit` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db text` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db text delete`
**⚙️ delete ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.delete```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db text delete` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db text edit`
**⚙️ edit ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.edit```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db text edit` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db ticket`
**⚙️ TICKET ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.ticket```
- Kullanılabilir Alt Komutlar: `ticket close` - Açıklama yok.
`ticket create` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db ticket` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db ticket close`
**⚙️ close ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.close```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db ticket close` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db ticket create`
**⚙️ create ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.create```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db ticket create` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db voice`
**⚙️ VOICE ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.voice```
- Kullanılabilir Alt Komutlar: `voice join` - Açıklama yok.
`voice stream` - Açıklama yok.
`voice switch` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db voice` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db voice join`
**⚙️ join ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.join```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db voice join` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db voice stream`
**⚙️ stream ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.stream```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db voice stream` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db voice switch`
**⚙️ switch ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.switch```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db voice switch` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db warn`
**⚙️ WARN ⚙️**
Bir üyeye uyarı verir ve veritabanına kaydeder
- Grup Temel İmzası: ```json
f.warn```
- Kullanılabilir Alt Komutlar: `warn add` - Açıklama yok.
`warn remove` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db warn` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db warn add`
**⚙️ add ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db warn add` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.db warn remove`
**⚙️ remove ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `db warn remove` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.dblog`
**⚙️ dblog ⚙️**
db_event_logs son kayıtlarını listeler.
- Sözdizimi Biçimi: ```
f.dblog```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `dblog` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).
- Sözdizimi Biçimi: ```
f.delete_channel```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `delete_channel` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.dog`
**🎮 dog 🎮**
Get a random dog picture.

**Usage:** `{prefix}dog`
- Sözdizimi Biçimi: ```
f.[dog|woof]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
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
f.earn```
- Kullanılabilir Alt Komutlar: `earn beg` - Dilenerek az miktarda para kazanır.
`earn crime` - Yüksek riskli bir suç işleyerek para kazanır.
`earn fish` - Balık tutarak envantere ürün ekler.
`earn hunt` - Avlanarak envantere ürün ekler.
`earn mine` - Madencilik yaparak envantere maden ekler.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/earn`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn` tamamlandı, bakiyeniz güncellendi.

#### `f.earn beg`
**💰 beg 💰**
Dilenerek az miktarda para kazanır.
- Sözdizimi Biçimi: ```
f.beg```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn beg`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn beg` tamamlandı, bakiyeniz güncellendi.

#### `f.earn crime`
**💰 crime 💰**
Yüksek riskli bir suç işleyerek para kazanır.
- Sözdizimi Biçimi: ```
f.crime```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn crime`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn crime` tamamlandı, bakiyeniz güncellendi.

#### `f.earn fish`
**💰 fish 💰**
Balık tutarak envantere ürün ekler.
- Sözdizimi Biçimi: ```
f.fish```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn fish`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn fish` tamamlandı, bakiyeniz güncellendi.

#### `f.earn hunt`
**💰 hunt 💰**
Avlanarak envantere ürün ekler.
- Sözdizimi Biçimi: ```
f.hunt```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn hunt`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn hunt` tamamlandı, bakiyeniz güncellendi.

#### `f.earn mine`
**💰 mine 💰**
Madencilik yaparak envantere maden ekler.
- Sözdizimi Biçimi: ```
f.mine```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn mine`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `earn mine` tamamlandı, bakiyeniz güncellendi.

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[ecoban|economyban]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `economyban`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `ecoban` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.econpanel`
**💰 econpanel 💰**
Butonlu ekonomi panelini açar (eşya al/sat).
- Sözdizimi Biçimi: ```
f.[econpanel|marketpanel|pazar]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `marketpanel` `pazar`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `econpanel` tamamlandı, bakiyeniz güncellendi.

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[ecounban|economyunban]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `economyunban`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `ecounban` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.fact`
**🎮 fact 🎮**
Get a random interesting fact.

**Usage:** `{prefix}fact`
- Sözdizimi Biçimi: ```
f.fact```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📚 Bilgi**
  - - Rastgele bir bilgi gönderildi.

#### `f.farm`
**💰 FARM 💰**
Sanal tarlanızı yönetir.
- Grup Temel İmzası: ```json
f.farm```
- Kullanılabilir Alt Komutlar: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/farm`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `farm` tamamlandı, bakiyeniz güncellendi.

#### `f.farm harvest`
**💰 harvest 💰**
Harvests ripe crops.

Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
- Sözdizimi Biçimi: ```
f.harvest```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm harvest`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `farm harvest` tamamlandı, bakiyeniz güncellendi.

#### `f.farm plant`
**💰 plant 💰**
Plants seeds in your farm.

Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
- Sözdizimi Biçimi: ```
f.plant```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm plant [urun]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `farm plant` tamamlandı, bakiyeniz güncellendi.

#### `f.farm status`
**💰 status 💰**
Shows your farm status.

Usage: `/farm status` (prefix: `{prefix}farm status`)
- Sözdizimi Biçimi: ```
f.status```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm status`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `farm status` tamamlandı, bakiyeniz güncellendi.

#### `f.farm water`
**💰 water 💰**
Waters your farm.

Usage: `/farm water` (prefix: `{prefix}farm water`)
- Sözdizimi Biçimi: ```
f.water```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm water`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `farm water` tamamlandı, bakiyeniz güncellendi.

#### `f.form`
**📝 FORM 📝**
Form sisteminin kurulum panelini açar.
- Grup Temel İmzası: ```json
f.[form|basvuru|app]```
- Kullanılabilir Alt Komutlar: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Yeni bir özel form oluşturur (kayıt, rol başvurusu veya itiraf formu).
`form sil` - Belirtilen metin kanalını kalıcı olarak siler

- Kısayol Takma Adları: `basvuru` `app`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/form`
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form` tamamlandı; başvuru durumu güncellendi.

#### `f.form mesaj`
**📝 mesaj 📝**
Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`
- Sözdizimi Biçimi: ```
f.[mesaj|send_message]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `send_message`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form mesaj <form_id>`
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form mesaj` tamamlandı; başvuru durumu güncellendi.

#### `f.form olustur`
**📝 olustur 📝**
Yeni bir özel form oluşturur (kayıt, rol başvurusu veya itiraf formu).
- Sözdizimi Biçimi: ```
f.[olustur|create]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `create`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form olustur` tamamlandı; başvuru durumu güncellendi.

#### `f.form sil`
**📝 sil 📝**
Belirtilen metin kanalını kalıcı olarak siler
- Sözdizimi Biçimi: ```
f.[sil|delete]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `delete`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form sil <form_id>`
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form sil` tamamlandı; başvuru durumu güncellendi.

#### `f.form_create`
**📝 form_create 📝**
Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`
- Sözdizimi Biçimi: ```
f.[form_create|form_olustur]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `form_olustur`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form_create` tamamlandı; başvuru durumu güncellendi.

#### `f.form_delete`
**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`
- Sözdizimi Biçimi: ```
f.[form_delete|form_sil]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `form_sil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form_delete` tamamlandı; başvuru durumu güncellendi.

#### `f.form_send_message`
**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`
- Sözdizimi Biçimi: ```
f.[form_send_message|form_mesaji_gonder]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `form_mesaji_gonder`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `form_send_message` tamamlandı; başvuru durumu güncellendi.

#### `f.formpanel`
**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`
- Sözdizimi Biçimi: ```
f.[formpanel|form_panel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `form_panel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📋 Başvuru**
  - - `formpanel` tamamlandı; başvuru durumu güncellendi.

#### `f.forum`
**⚙️ FORUM ⚙️**
Forum kanallarını oluşturur ve yönetir
- Grup Temel İmzası: ```json
f.forum```
- Kullanılabilir Alt Komutlar: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/forum`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forum create`
**⚙️ create ⚙️**
Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[create|olustur]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `olustur`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum create <isim>`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum create` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forum delete`
**⚙️ delete ⚙️**
Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[delete|sil]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `sil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum delete <forum>`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum delete` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forum post`
**⚙️ post ⚙️**
Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[post|mesaj]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `mesaj`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum post <forum> <baslik> <icerik>`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum post` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[forum_create|forum_olustur|forumkur|createforum]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `forum_olustur` `forumkur` `createforum`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum_create` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `forum_sil` `forumkapat` `deleteforum`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum_delete` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[forum_post|forum_mesaj|forumpost]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `forum_mesaj` `forumpost`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forum_post` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator
- Sözdizimi Biçimi: ```
f.[forumpanel|forum_panel|forumpaneli]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `forum_panel` `forumpaneli`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `forumpanel` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.funpanel`
**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- Sözdizimi Biçimi: ```
f.[funpanel|eglencepanel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `eglencepanel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `funpanel` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.gamble`
**💰 GAMBLE 💰**
Yazı tura ile bahis oynar.
- Grup Temel İmzası: ```json
f.gamble```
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
  - - `gamble` tamamlandı, bakiyeniz güncellendi.

#### `f.gamble blackjack`
**💰 blackjack 💰**
Blackjack oynar.
- Sözdizimi Biçimi: ```
f.[blackjack|bj]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `bj`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble blackjack [bahis]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble blackjack` tamamlandı, bakiyeniz güncellendi.

#### `f.gamble gamble`
**💰 gamble 💰**
Yazı tura ile bahis oynar.
- Sözdizimi Biçimi: ```
f.[gamble|cfg]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `cfg`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble gamble [secim] [bahis]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble gamble` tamamlandı, bakiyeniz güncellendi.

#### `f.gamble highlow`
**💰 highlow 💰**
Yüksek-düşük kart oyunu oynar.
- Sözdizimi Biçimi: ```
f.[highlow|hl]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `hl`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble highlow [bahis]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble highlow` tamamlandı, bakiyeniz güncellendi.

#### `f.gamble roulette`
**💰 roulette 💰**
Rulet oynar.
- Sözdizimi Biçimi: ```
f.roulette```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble roulette [tahmin] [bahis]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble roulette` tamamlandı, bakiyeniz güncellendi.

#### `f.gamble scratch`
**💰 scratch 💰**
Kazı kazan kartı açar.
- Sözdizimi Biçimi: ```
f.scratch```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble scratch`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble scratch` tamamlandı, bakiyeniz güncellendi.

#### `f.gamble slots`
**💰 slots 💰**
Slot makinesinde bahis oynar.
- Sözdizimi Biçimi: ```
f.slots```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble slots [bahis]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `gamble slots` tamamlandı, bakiyeniz güncellendi.

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Çekilişleri başlatır ve yönetir
- Grup Temel İmzası: ```json
f.[giveaway|gway|cekilis]```
- Kullanılabilir Alt Komutlar: `giveaway end` - Aktif bir çekilişi erken bitirir.
`giveaway list` - Bu sunucudaki aktif çekilişleri listeler.
`giveaway reroll` - Bitmiş bir çekiliş için yeniden kazanan seçer
`giveaway start` - Aktif kanalda çekiliş başlatır.

- Kısayol Takma Adları: `gway` `cekilis`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/giveaway`
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Çekiliş başlatıldı; katılım için tepki bırakın.

#### `f.giveaway end`
**🎉 end 🎉**
Aktif bir çekilişi erken bitirir.
- Sözdizimi Biçimi: ```
f.end```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway end <message_id>`
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Çekiliş başlatıldı; katılım için tepki bırakın.

#### `f.giveaway list`
**🎉 list 🎉**
Bu sunucudaki aktif çekilişleri listeler.
- Sözdizimi Biçimi: ```
f.list```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway list`
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Çekiliş başlatıldı; katılım için tepki bırakın.

#### `f.giveaway reroll`
**🎉 reroll 🎉**
Bitmiş bir çekiliş için yeniden kazanan seçer
- Sözdizimi Biçimi: ```
f.reroll```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway reroll [message_id]`
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Çekiliş başlatıldı; katılım için tepki bırakın.

#### `f.giveaway start`
**🎉 start 🎉**
Aktif kanalda çekiliş başlatır.
- Sözdizimi Biçimi: ```
f.start```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway start [duration] [prize] [winners_count]`
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - Çekiliş başlatıldı; katılım için tepki bırakın.

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Çekiliş başlatma panelini açar (buton -> form -> onay).
- Sözdizimi Biçimi: ```
f.[giveawaypanel|cekilispanel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `cekilispanel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎉 Çekiliş**
  - - `giveawaypanel` tamamlandı.

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[givemoney|ecogive|mint]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `ecogive` `mint`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `givemoney` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.help`
**📜 help 📜**
Yardım panelini açar.
- Sözdizimi Biçimi: ```
f.[help|h]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `h`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/help [command]`
- **Örnek sonuç (statik fixture):**
  - **❓ Yardım**
  - - Komut listesi ve kategori secimi acildi.

#### `f.highfive`
**🎮 highfive 🎮**
High-five someone.

**Usage:** `{prefix}highfive`
- Sözdizimi Biçimi: ```
f.highfive```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `highfive` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.howaustic`
**🎮 howaustic 🎮**
Measure how autistic someone is.

**Usage:** `{prefix}howaustic`
- Sözdizimi Biçimi: ```
f.[howaustic|howautistic]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `howautistic`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `howaustic` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.howgay`
**🎮 howgay 🎮**
Measure how gay someone is.

**Usage:** `{prefix}howgay`
- Sözdizimi Biçimi: ```
f.howgay```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `howgay` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.hug`
**🎮 hug 🎮**
Hug someone.

**Usage:** `{prefix}hug`
- Sözdizimi Biçimi: ```
f.hug```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `hug` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.inventory`
**💰 INVENTORY 💰**
Envanterinizi gösterir.
- Grup Temel İmzası: ```json
f.[inventory|inv]```
- Kullanılabilir Alt Komutlar: `inventory use` - Uses a usable item from inventory.

- Kısayol Takma Adları: `inv`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/inventory`
- **Örnek sonuç (statik fixture):**
  - **🎒 Envanter**
  - - 🗡️ Demir Kılıç x1

#### `f.inventory use`
**💰 use 💰**
Uses a usable item from inventory.
- Sözdizimi Biçimi: ```
f.use```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/inventory use [esya]`
- **Örnek sonuç (statik fixture):**
  - **🎒 Envanter**
  - - 🗡️ Demir Kılıç x1

#### `f.iq`
**🎮 iq 🎮**
Measure someone's IQ.

**Usage:** `{prefix}iq`
- Sözdizimi Biçimi: ```
f.iq```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `iq` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.joke`
**🎮 joke 🎮**
Get a random joke.

**Usage:** `{prefix}joke`
- Sözdizimi Biçimi: ```
f.joke```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **😄 Şaka**
  - - Rastgele bir şaka gönderildi.

#### `f.kanal`
**🔨 KANAL 🔨**
Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
- Grup Temel İmzası: ```json
f.kanal```
- Kullanılabilir Alt Komutlar: `kanal nuke` - Kanalı klonlayıp eski kanalı silerek sıfırlar
`kanal olustur` - Sunucuda yeni bir metin kanalı oluşturur
`kanal sil` - Belirtilen metin kanalını kalıcı olarak siler
`kanal slowmode` - Kanalın yavaş mod (slowmode) süresini ayarlar

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/kanal`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `kanal` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.kanal nuke`
**🔨 nuke 🔨**
Kanalı klonlayıp eski kanalı silerek sıfırlar
- Sözdizimi Biçimi: ```
f.nuke```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal nuke [channel]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `kanal nuke` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.kanal olustur`
**🔨 olustur 🔨**
Sunucuda yeni bir metin kanalı oluşturur
- Sözdizimi Biçimi: ```
f.[olustur|create_channel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `create_channel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal olustur <channel_name>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `kanal olustur` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.kanal sil`
**🔨 sil 🔨**
Belirtilen metin kanalını kalıcı olarak siler
- Sözdizimi Biçimi: ```
f.[sil|delete_channel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `delete_channel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal sil <channel>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `kanal sil` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.kanal slowmode`
**🔨 slowmode 🔨**
Kanalın yavaş mod (slowmode) süresini ayarlar
- Sözdizimi Biçimi: ```
f.[slowmode|yavasmod|slow]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `yavasmod` `slow`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal slowmode [seconds] [channel]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `kanal slowmode` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.kayit`
**🔨 KAYIT 🔨**
Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- Grup Temel İmzası: ```json
f.kayit```
- Kullanılabilir Alt Komutlar: `kayit liste` - Sunucunun moderasyon işlem geçmişini listeler.
`kayit uyari-sil` - Tek bir uyarı kaydını sistemden siler
`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/kayit`
- **Örnek sonuç (statik fixture):**
  - **📝 Kayıt**
  - - Üye kaydı oluşturuldu.

#### `f.kayit liste`
**🔨 liste 🔨**
Sunucunun moderasyon işlem geçmişini listeler.
- Sözdizimi Biçimi: ```
f.[liste|modlogs|history|modlog]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `modlogs` `history` `modlog`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit liste [user] [limit]`
- **Örnek sonuç (statik fixture):**
  - **📝 Kayıt**
  - - Üye kaydı oluşturuldu.

#### `f.kayit uyari-sil`
**🔨 uyari-sil 🔨**
Tek bir uyarı kaydını sistemden siler
- Sözdizimi Biçimi: ```
f.[uyari-sil|clearwarn]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `clearwarn`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit uyari-sil <warn_id>`
- **Örnek sonuç (statik fixture):**
  - **📝 Kayıt**
  - - Üye kaydı oluşturuldu.

#### `f.kayit uyarilar`
**🔨 uyarilar 🔨**
Bir üyenin uyarı kayıtlarını listeler
- Sözdizimi Biçimi: ```
f.[uyarilar|warns|warnlist]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `warns` `warnlist`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit uyarilar [user]`
- **Örnek sonuç (statik fixture):**
  - **📝 Kayıt**
  - - Üye kaydı oluşturuldu.

#### `f.kick`
**🔨 kick 🔨**
Bir üyeyi sunucudan atar (kick)
- Sözdizimi Biçimi: ```
f.kick```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kick [user] [reason]`
- **Örnek sonuç (statik fixture):**
  - **👢 Üye uzaklaştırıldı**
  - - alex sunucudan uzaklaştırıldı. Sebep: örnek sebep

#### `f.kiss`
**🎮 kiss 🎮**
Kiss someone.

**Usage:** `{prefix}kiss`
- Sözdizimi Biçimi: ```
f.kiss```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `kiss` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.language`
**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[language|dil]`: Dil panelini açar (yalnızca size görünür).
- Eğik çizgili kullanım: `/language`
- **Örnek sonuç (statik fixture):**
  - **🌐 Dil**
  - - Dil tercihiniz kaydedildi.

#### `f.laugh`
**🎮 laugh 🎮**
Laugh.

**Usage:** `{prefix}laugh`
- Sözdizimi Biçimi: ```
f.laugh```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `laugh` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
XP ve ses süresi liderlik tablolarını gösterir: /leaderboard xp veya /leaderboard voice
- Grup Temel İmzası: ```json
f.leaderboard```
- Kullanılabilir Alt Komutlar: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/leaderboard`
- **Örnek sonuç (statik fixture):**
  - **🏆 Liderlik tablosu**
  - - En zengin üyeler listelendi.

#### `f.leaderboard voice`
**⭐ voice ⭐**
Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`
- Sözdizimi Biçimi: ```
f.voice```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/leaderboard voice`
- **Örnek sonuç (statik fixture):**
  - **🏆 Liderlik tablosu**
  - - En zengin üyeler listelendi.

#### `f.leaderboard xp`
**⭐ xp ⭐**
Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`
- Sözdizimi Biçimi: ```
f.xp```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/leaderboard xp`
- **Örnek sonuç (statik fixture):**
  - **🏆 Liderlik tablosu**
  - - En zengin üyeler listelendi.

#### `f.level`
**⭐ LEVEL ⭐**
Yöneticiler için kurulum panelini, üyeler için seviye kartı panelini açar.
- Grup Temel İmzası: ```json
f.level```
- Kullanılabilir Alt Komutlar: `level add` - Manually adds XP to a member.
`level channel_remove` - Seviye atlama duyurularını kapatır.
`level channel_set` - Seviye atlama duyuruları için kanal ayarlar.
`level ignore_add` - Bir kanalı XP kazanımından muaf tutar.
`level ignore_remove` - Bir kanalın XP muafiyetini kaldırır.
`level multiplier_add` - Bir role XP çarpanı ekler.
`level multiplier_list` - Tanımlı XP çarpanlarını listeler.
`level multiplier_remove` - Bir rolün XP çarpanını kaldırır.
`level rank_bg` - Rank kartı arka planını web üzerinden değiştirmek için geçici bağlantı oluşturur.
`level rank_color` - Rank kartı tema rengini değiştirir.
`level remove` - Manually removes XP from a member.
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
**⭐ add ⭐**
Manually adds XP to a member.

**Usage:** `{prefix}level add @kullanıcı <miktar>` • `/level add üye:<@kullanıcı> miktar:<miktar>`
- Sözdizimi Biçimi: ```
f.add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level add <member> <amount>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level channel_remove`
**⭐ channel_remove ⭐**
Seviye atlama duyurularını kapatır.
- Sözdizimi Biçimi: ```
f.channel_remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level channel_remove`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level channel_set`
**⭐ channel_set ⭐**
Seviye atlama duyuruları için kanal ayarlar.
- Sözdizimi Biçimi: ```
f.channel_set```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level channel_set <channel>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level ignore_add`
**⭐ ignore_add ⭐**
Bir kanalı XP kazanımından muaf tutar.
- Sözdizimi Biçimi: ```
f.[ignore_add|ignore]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `ignore`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level ignore_add [channel]`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level ignore_remove`
**⭐ ignore_remove ⭐**
Bir kanalın XP muafiyetini kaldırır.
- Sözdizimi Biçimi: ```
f.[ignore_remove|unignore]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `unignore`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level ignore_remove [channel]`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level multiplier_add`
**⭐ multiplier_add ⭐**
Bir role XP çarpanı ekler.
- Sözdizimi Biçimi: ```
f.multiplier_add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_add <role> <multiplier>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level multiplier_list`
**⭐ multiplier_list ⭐**
Tanımlı XP çarpanlarını listeler.
- Sözdizimi Biçimi: ```
f.multiplier_list```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_list`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level multiplier_remove`
**⭐ multiplier_remove ⭐**
Bir rolün XP çarpanını kaldırır.
- Sözdizimi Biçimi: ```
f.multiplier_remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_remove <role>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level rank_bg`
**⭐ rank_bg ⭐**
Rank kartı arka planını web üzerinden değiştirmek için geçici bağlantı oluşturur.
- Sözdizimi Biçimi: ```
f.rank_bg```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level rank_bg`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level rank_color`
**⭐ rank_color ⭐**
Rank kartı tema rengini değiştirir.
- Sözdizimi Biçimi: ```
f.rank_color```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level rank_color <hex_code>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level remove`
**⭐ remove ⭐**
Manually removes XP from a member.

**Usage:** `{prefix}level remove @kullanıcı <miktar>` • `/level remove üye:<@kullanıcı> miktar:<miktar>`
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level remove <member> <amount>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level reward_add`
**⭐ reward_add ⭐**
Bir seviye için rol ödülü tanımlar.
- Sözdizimi Biçimi: ```
f.[reward_add|add_reward|reward]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `add_reward` `reward`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_add [level] [role]`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level reward_list`
**⭐ reward_list ⭐**
Tanımlı seviye rol ödüllerini listeler.
- Sözdizimi Biçimi: ```
f.[reward_list|rewards]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `rewards`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_list`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level reward_remove`
**⭐ reward_remove ⭐**
Bir seviyenin rol ödülünü kaldırır.
- Sözdizimi Biçimi: ```
f.[reward_remove|remove_reward]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `remove_reward`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_remove [level]`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.level xp_rate_set`
**⭐ xp_rate_set ⭐**
Sunucunun mesaj başına XP aralığını ayarlar.
- Sözdizimi Biçimi: ```
f.xp_rate_set```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level xp_rate_set <min_xp> <max_xp>`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye sistemi**
  - - Seviye ayarları gösterildi.

#### `f.lick`
**🎮 lick 🎮**
Lick someone.

**Usage:** `{prefix}lick`
- Sözdizimi Biçimi: ```
f.lick```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `lick` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.log`
**⚙️ LOG ⚙️**
Log sistemi kurulum panelini açar.
- Grup Temel İmzası: ```json
f.log```
- Kullanılabilir Alt Komutlar: `log app` - Açıklama yok.
`log invite` - Açıklama yok.
`log mod` - Açıklama yok.
`log role` - Açıklama yok.
`log server` - Açıklama yok.
`log set` - Bir log türü için kanal ayarlar.
`log text` - Açıklama yok.
`log ticket` - Açıklama yok.
`log voice` - Açıklama yok.
`log warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log app`
**⚙️ APP ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.app```
- Kullanılabilir Alt Komutlar: `app accept` - Açıklama yok.
`app create` - Açıklama yok.
`app reject` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log app` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log app accept`
**⚙️ accept ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.accept```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log app accept` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log app create`
**⚙️ create ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.create```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log app create` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log app reject`
**⚙️ reject ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.reject```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log app reject` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log invite`
**⚙️ INVITE ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.invite```
- Kullanılabilir Alt Komutlar: `invite create` - Açıklama yok.
`invite use` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log invite` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log invite create`
**⚙️ create ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.create```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log invite create` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log invite use`
**⚙️ use ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.use```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log invite use` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log mod`
**⚙️ MOD ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.mod```
- Kullanılabilir Alt Komutlar: `mod channel` - Açıklama yok.
`mod msg` - Açıklama yok.
`mod role` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log mod` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log mod channel`
**⚙️ channel ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.channel```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log mod channel` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log mod msg`
**⚙️ msg ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.msg```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log mod msg` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log mod role`
**⚙️ role ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.role```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log mod role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log role`
**⚙️ ROLE ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.role```
- Kullanılabilir Alt Komutlar: `role add` - Açıklama yok.
`role remove` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log role add`
**⚙️ add ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log role add` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log role remove`
**⚙️ remove ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log role remove` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log server`
**⚙️ SERVER ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.server```
- Kullanılabilir Alt Komutlar: `server emoji` - Açıklama yok.
`server perm` - Açıklama yok.
`server role` - Açıklama yok.
`server update` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log server` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log server emoji`
**⚙️ emoji ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.emoji```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log server emoji` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log server perm`
**⚙️ perm ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.perm```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log server perm` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log server role`
**⚙️ role ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.role```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log server role` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log server update`
**⚙️ update ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.update```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log server update` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log set`
**⚙️ set ⚙️**
Bir log türü için kanal ayarlar.
- Sözdizimi Biçimi: ```
f.set```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log set` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log text`
**⚙️ TEXT ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.text```
- Kullanılabilir Alt Komutlar: `text delete` - Açıklama yok.
`text edit` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log text` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log text delete`
**⚙️ delete ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.delete```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log text delete` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log text edit`
**⚙️ edit ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.edit```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log text edit` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log ticket`
**⚙️ TICKET ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.ticket```
- Kullanılabilir Alt Komutlar: `ticket close` - Açıklama yok.
`ticket create` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log ticket` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log ticket close`
**⚙️ close ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.close```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log ticket close` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log ticket create`
**⚙️ create ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.create```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log ticket create` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log voice`
**⚙️ VOICE ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Grup Temel İmzası: ```json
f.voice```
- Kullanılabilir Alt Komutlar: `voice join` - Açıklama yok.
`voice stream` - Açıklama yok.
`voice switch` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log voice` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log voice join`
**⚙️ join ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.join```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log voice join` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log voice stream`
**⚙️ stream ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.stream```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log voice stream` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log voice switch`
**⚙️ switch ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.switch```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log voice switch` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log warn`
**⚙️ WARN ⚙️**
Bir üyeye uyarı verir ve veritabanına kaydeder
- Grup Temel İmzası: ```json
f.warn```
- Kullanılabilir Alt Komutlar: `warn add` - Açıklama yok.
`warn remove` - Açıklama yok.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log warn` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log warn add`
**⚙️ add ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log warn add` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.log warn remove`
**⚙️ remove ⚙️**
Kapsamlı bir açıklama belirtilmemiş.
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `log warn remove` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.love`
**🎮 love 🎮**
Measures the love between two users.
Usage: `{prefix}love <user> [user2]`
- Sözdizimi Biçimi: ```
f.love```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `love` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.market`
**💰 MARKET 💰**
Ekonomi mağazasındaki eşyaları listeler.
- Grup Temel İmzası: ```json
f.[market|shop|store]```
- Kullanılabilir Alt Komutlar: `market buy` - Mağazadan bir eşya satın alır.
`market sell` - Envanterdeki bir eşyayı satar.

- Kısayol Takma Adları: `shop` `store`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/market`
- **Örnek sonuç (statik fixture):**
  - **🛒 Market**
  - - Eşya listesi gösterildi; satın almak için paneli kullanın.

#### `f.market buy`
**💰 buy 💰**
Mağazadan bir eşya satın alır.
- Sözdizimi Biçimi: ```
f.buy```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/market buy [esya]`
- **Örnek sonuç (statik fixture):**
  - **🛒 Market**
  - - Eşya listesi gösterildi; satın almak için paneli kullanın.

#### `f.market sell`
**💰 sell 💰**
Envanterdeki bir eşyayı satar.
- Sözdizimi Biçimi: ```
f.sell```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/market sell [esya] [adet]`
- **Örnek sonuç (statik fixture):**
  - **🛒 Market**
  - - Eşya listesi gösterildi; satın almak için paneli kullanın.

#### `f.meme`
**🎮 meme 🎮**
Get a random meme from Reddit.

**Usage:** `{prefix}meme`
- Sözdizimi Biçimi: ```
f.meme```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/meme`
- **Örnek sonuç (statik fixture):**
  - **😂 Meme**
  - - Rastgele bir meme gönderildi.

#### `f.mock`
**🎮 mock 🎮**
Mock a user's message.

**Usage:** `{prefix}mock`
- Sözdizimi Biçimi: ```
f.mock```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `mock` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).
- Sözdizimi Biçimi: ```
f.[modlogs|history|modlog]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `history` `modlog`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **📜 Moderasyon kayıtları**
  - - Son işlemler listelendi (kick/ban/warn).

#### `f.modpanel`
**🔨 modpanel 🔨**
Butonlu moderatör kontrol panelini açar
- Sözdizimi Biçimi: ```
f.[modpanel|mod_panel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `mod_panel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/modpanel`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderatör Kontrol Paneli**
  - - Butonlu panel açıldı; işlem üye seçimi ve onaydan geçer.

#### `f.nsfw`
**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `nsfw` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.nsfw bdsm`
**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw bdsm`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `nsfw bdsm` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.nsfw feet`
**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw feet`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `nsfw feet` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.nsfw hentai`
**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw hentai`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `nsfw hentai` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.nsfw rule34`
**🔞 Eğlence ve Araçlar 🔞**
*Kategori açıklaması belirtilmemiş.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw rule34`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `nsfw rule34` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.nuke`
**🔨 nuke 🔨**
Kanalı klonlayıp eski kanalı silerek sıfırlar
- Sözdizimi Biçimi: ```
f.nuke```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **☢️ Kanal yenilendi**
  - - #genel kanalı silinip yeniden oluşturuldu.

#### `f.oneripanel`
**💡 oneripanel 💡**
Bekleyen önerileri seçim menüsünden listeleyip onaylama, reddetme veya değerlendirme paneli açar.
- Sözdizimi Biçimi: ```
f.[oneripanel|suggestpanel]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `suggestpanel`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `oneripanel` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.owner`
**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `owner` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.owner ban`
**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner ban [target] [system] [action]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `owner ban` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.owner eco-give`
**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner eco-give [target] [amount]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `owner eco-give` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.owner eco-take`
**⚙️ Yönetim ve Ayarlar ⚙️**
*Kategori açıklaması belirtilmemiş.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner eco-take [target] [amount]`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `owner eco-take` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.owners`
**🔧 owners 🔧**
Botun sahiplerini listeler
- Sözdizimi Biçimi: ```
f.owners```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `owners` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Web paneli erişim yetkilerini yönetin (prefix)
- Grup Temel İmzası: ```json
f.[panel-permission|panel-yetki]```
- Kullanılabilir Alt Komutlar: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Kısayol Takma Adları: `panel-yetki`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `panel-permission` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.panel-permission add`
**🛡️ add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
- Sözdizimi Biçimi: ```
f.[add|ekle]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `ekle`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `panel-permission add` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.panel-permission list`
**🛡️ list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
- Sözdizimi Biçimi: ```
f.[list|listele]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `listele`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `panel-permission list` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.panel-permission remove`
**🛡️ remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.
- Sözdizimi Biçimi: ```
f.[remove|sil]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `sil`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `panel-permission remove` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.pat`
**🎮 pat 🎮**
Pat someone.

**Usage:** `{prefix}pat`
- Sözdizimi Biçimi: ```
f.pat```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `pat` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.pay`
**💰 pay 💰**
Başka bir üyeye para gönderir.
- Sözdizimi Biçimi: ```
f.[pay|give]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `give`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/pay [kullanici] [miktar]`
- **Örnek sonuç (statik fixture):**
  - **💸 Ödeme gönderildi**
  - - Belirtilen miktar karşı tarafa aktarıldı.

#### `f.perk`
**💰 PERK 💰**
Satın alınan ekonomik ayrıcalıkları yönetir.
- Grup Temel İmzası: ```json
f.perk```
- Kullanılabilir Alt Komutlar: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/perk`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `perk` tamamlandı, bakiyeniz güncellendi.

#### `f.perk color`
**💰 color 💰**
Changes the color of your top role.

Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
- Sözdizimi Biçimi: ```
f.color```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/perk color [renk]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `perk color` tamamlandı, bakiyeniz güncellendi.

#### `f.perk title`
**💰 title 💰**
Customizes your balance title.

Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
- Sözdizimi Biçimi: ```
f.title```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/perk title [baslik]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `perk title` tamamlandı, bakiyeniz güncellendi.

#### `f.ping`
**🔧 ping 🔧**
Botun yanıt gecikmesini ölçer.
- Sözdizimi Biçimi: ```
f.ping```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ping`
- **Örnek sonuç (statik fixture):**
  - **🏓 Pong!**
  - - Bot gecikmesi: `42 ms`

#### `f.poke`
**🎮 poke 🎮**
Poke someone.

**Usage:** `{prefix}poke`
- Sözdizimi Biçimi: ```
f.poke```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `poke` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.punch`
**🎮 punch 🎮**
Punch someone.

**Usage:** `{prefix}punch`
- Sözdizimi Biçimi: ```
f.punch```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `punch` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.purge`
**🔨 purge 🔨**
Kanaldan belirtilen sayıda mesajı toplu olarak siler
- Sözdizimi Biçimi: ```
f.purge```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/purge [amount]`
- **Örnek sonuç (statik fixture):**
  - **🧹 Temizlik tamamlandı**
  - - #genel kanalında 25 mesaj silindi.

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Grup Temel İmzası: ```json
f.[rage|ragebait|rb]```
- Kullanılabilir Alt Komutlar: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Belirtilen log türünün kanalını ayarlar (türler: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).

- Kısayol Takma Adları: `ragebait` `rb`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/rage`
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `rage` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.rage add`
**🎮 add 🎮**
Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
- Sözdizimi Biçimi: ```
f.[add|ver]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `ver`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage add <uye> [miktar]`
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `rage add` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.rage list`
**🎮 list 🎮**
List the configured items.

**Usage:** `{prefix}list`
- Sözdizimi Biçimi: ```
f.list```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage list`
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `rage list` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.rage remove`
**🎮 remove 🎮**
Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage remove <uye> <miktar>`
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `rage remove` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.rage set`
**🎮 set 🎮**
Belirtilen log türünün kanalını ayarlar (türler: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
- Sözdizimi Biçimi: ```
f.set```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage set <uye> <miktar>`
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `rage set` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.rank`
**⭐ rank ⭐**
Bir üyenin seviye kartını gösterir.
- Sözdizimi Biçimi: ```
f.rank```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rank [member]`
- **Örnek sonuç (statik fixture):**
  - **⭐ Seviye kartı**
  - - alex — Seviye 4, XP 320/500

#### `f.roll`
**🎮 roll 🎮**
Roll a dice.

**Usage:** `{prefix}roll`
- Sözdizimi Biçimi: ```
f.[roll|dice]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `dice`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/roll [yuz]`
- **Örnek sonuç (statik fixture):**
  - **🎲 Zar**
  - - **42** geldi.

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Özel ses odası sistemini kurar.
- Sözdizimi Biçimi: ```
f.[room-setup|oda|oda-kurulum]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `oda` `oda-kurulum`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎙️ Ses**
  - - `room-setup` uygulandı; ses odası durumu güncellendi.

#### `f.rps`
**🎮 rps 🎮**
Play Rock Paper Scissors.

**Usage:** `{prefix}rps`
- Sözdizimi Biçimi: ```
f.rps```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rps <secim>`
- **Örnek sonuç (statik fixture):**
  - **✂️ Taş kâğıt makas**
  - - Kazandınız!

#### `f.say`
**🎮 say 🎮**
Make the bot say something.

**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`
- Sözdizimi Biçimi: ```
f.say```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/say <mesaj> [hedef]`
- **Örnek sonuç (statik fixture):**
  - **💬 Mesaj**
  - - Metniniz kanala gönderildi.

#### `f.ses`
**🔨 SES 🔨**
Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- Grup Temel İmzası: ```json
f.ses```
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
  - - `ses` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.ses deafen`
**🔨 deafen 🔨**
Bir üyeyi ses kanalında sağırlaştırır
- Sözdizimi Biçimi: ```
f.[deafen|vdeafen]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `vdeafen`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses deafen <user> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses deafen` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.ses disconnect`
**🔨 disconnect 🔨**
Bir üyeyi bulunduğu ses kanalından çıkarır
- Sözdizimi Biçimi: ```
f.[disconnect|vdisconnect]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `vdisconnect`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses disconnect <user> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses disconnect` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.ses move`
**🔨 move 🔨**
Bir üyeyi başka bir ses kanalına taşır
- Sözdizimi Biçimi: ```
f.[move|vmove]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `vmove`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses move <user> <channel> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses move` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.ses mute`
**🔨 mute 🔨**
Bir üyeyi ses kanalında susturur
- Sözdizimi Biçimi: ```
f.[mute|vmute]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `vmute`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses mute <user> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses mute` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.ses undeafen`
**🔨 undeafen 🔨**
Bir üyenin ses kanalı sağırlaştırmasını kaldırır
- Sözdizimi Biçimi: ```
f.[undeafen|vundeafen]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `vundeafen`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses undeafen <user> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses undeafen` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.ses unmute`
**🔨 unmute 🔨**
Bir üyenin ses kanalı susturmasını kaldırır
- Sözdizimi Biçimi: ```
f.[unmute|vunmute]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `vunmute`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses unmute <user> [reason]`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `ses unmute` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.setup`
**⚙️ SETUP ⚙️**
Sunucu kurulum ve yonetim panelini acar.
- Grup Temel İmzası: ```json
f.setup```
- Kullanılabilir Alt Komutlar: `setup sync-roles` - Kullanici rollerini veritabaniyla senkronize eder.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/setup`
- **Örnek sonuç (statik fixture):**
  - **⚙️ Kumiho Sistem Kurulum Menüsü**
  - - Bir sistem seçip ayarlarına geçebilirsiniz.

#### `f.setup sync-roles`
**⚙️ sync-roles ⚙️**
Kullanici rollerini veritabaniyla senkronize eder.
- Sözdizimi Biçimi: ```
f.sync-roles```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/setup sync-roles`
- **Örnek sonuç (statik fixture):**
  - **⚙️ Kumiho Sistem Kurulum Menüsü**
  - - Bir sistem seçip ayarlarına geçebilirsiniz.

#### `f.slap`
**🎮 slap 🎮**
Slap someone.

**Usage:** `{prefix}slap`
- Sözdizimi Biçimi: ```
f.slap```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `slap` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.slowmode`
**🔨 slowmode 🔨**
Kanalın yavaş mod (slowmode) süresini ayarlar
- Sözdizimi Biçimi: ```
f.[slowmode|yavasmod|slow]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `yavasmod` `slow`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⏳ Yavaş mod açıldı**
  - - #genel kanalında mesaj aralığı 5 saniye oldu.

#### `f.social`
**💰 SOCIAL 💰**
Sosyal ekonomi komutları: soygun ve evlilik.
- Grup Temel İmzası: ```json
f.social```
- Kullanılabilir Alt Komutlar: `social divorce` - Evliliğinizi sonlandırır.
`social marry` - Bir üyeye evlenme teklifi eder.
`social rob` - Başka bir üyeyi soymaya çalışır.

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/social`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `social` tamamlandı, bakiyeniz güncellendi.

#### `f.social divorce`
**💰 divorce 💰**
Evliliğinizi sonlandırır.
- Sözdizimi Biçimi: ```
f.divorce```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social divorce`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `social divorce` tamamlandı, bakiyeniz güncellendi.

#### `f.social marry`
**💰 marry 💰**
Bir üyeye evlenme teklifi eder.
- Sözdizimi Biçimi: ```
f.marry```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social marry [kullanici]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `social marry` tamamlandı, bakiyeniz güncellendi.

#### `f.social rob`
**💰 rob 💰**
Başka bir üyeyi soymaya çalışır.
- Sözdizimi Biçimi: ```
f.[rob|steal]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `steal`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social rob [kullanici]`
- **Örnek sonuç (statik fixture):**
  - **💰 Ekonomi**
  - - `social rob` tamamlandı, bakiyeniz güncellendi.

#### `f.softban`
**🔨 softban 🔨**
Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- Sözdizimi Biçimi: ```
f.softban```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🧹 Üye yumuşak yasaklandı**
  - - alex yasaklandı ve son mesajları silindi.

#### `f.suggest`
**💡 SUGGEST 💡**
Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları. Metinle yazarsan önerin gönderilir; metinsiz `/suggest` yöneticiysen kurulum panelini, üyesen kullanım bilgisini açar.
- Grup Temel İmzası: ```json
f.[suggest|oneri]```
- Kullanılabilir Alt Komutlar: `suggest approve` - Bir öneriyi onaylar.
`suggest channel` - Önerilerin gönderileceği kanalı ayarlar.
`suggest consider` - Bir öneriyi değerlendirmeye alır.
`suggest deny` - Bir öneriyi reddeder.
`suggest send` - Sunucuya yeni bir öneri gönderir.

- Kısayol Takma Adları: `oneri`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/suggest`
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.suggest approve`
**💡 approve 💡**
Bir öneriyi onaylar.
- Sözdizimi Biçimi: ```
f.approve```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest approve [suggestion_id] [reason]`
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.suggest channel`
**💡 channel 💡**
Önerilerin gönderileceği kanalı ayarlar.
- Sözdizimi Biçimi: ```
f.channel```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest channel [channel]`
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.suggest consider`
**💡 consider 💡**
Bir öneriyi değerlendirmeye alır.
- Sözdizimi Biçimi: ```
f.consider```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest consider [suggestion_id] [reason]`
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.suggest deny`
**💡 deny 💡**
Bir öneriyi reddeder.
- Sözdizimi Biçimi: ```
f.deny```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest deny [suggestion_id] [reason]`
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.suggest send`
**💡 send 💡**
Sunucuya yeni bir öneri gönderir.
- Sözdizimi Biçimi: ```
f.[send|gonder]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `gonder`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest send <metin>`
- **Örnek sonuç (statik fixture):**
  - **💡 Öneri**
  - - Öneriniz öneri kanalında paylaşıldı.

#### `f.sync`
**⚙️ sync ⚙️**
Slash komutlarını bu sunucuya senkronize eder.
- Sözdizimi Biçimi: ```
f.sync```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/sync`
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `sync` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[sync_roles|rol_senkronize|rolesync]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `rol_senkronize` `rolesync`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `sync_roles` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Sözdizimi Biçimi: ```
f.[takemoney|ecotake]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `ecotake`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `takemoney` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Grup Temel İmzası: ```json
f.[ticket|bilet]```
- Kullanılabilir Alt Komutlar: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Sunucu kurulum ve yonetim panelini acar.

- Kısayol Takma Adları: `bilet`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/ticket`
- **Örnek sonuç (statik fixture):**
  - **🎫 Destek bileti**
  - - Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak.

#### `f.ticket add`
**🎫 add 🎫**
Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`
- Sözdizimi Biçimi: ```
f.add```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket add [member]`
- **Örnek sonuç (statik fixture):**
  - **🎫 Destek bileti**
  - - Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak.

#### `f.ticket remove`
**🎫 remove 🎫**
Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`
- Sözdizimi Biçimi: ```
f.remove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket remove [member]`
- **Örnek sonuç (statik fixture):**
  - **🎫 Destek bileti**
  - - Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak.

#### `f.ticket setup`
**🎫 setup 🎫**
Sunucu kurulum ve yonetim panelini acar.
- Sözdizimi Biçimi: ```
f.setup```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket setup`
- **Örnek sonuç (statik fixture):**
  - **🎫 Destek bileti**
  - - Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak.

#### `f.tickle`
**🎮 tickle 🎮**
Tickle someone.

**Usage:** `{prefix}tickle`
- Sözdizimi Biçimi: ```
f.tickle```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `tickle` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- Grup Temel İmzası: ```json
f.timeout```
- Kullanılabilir Alt Komutlar: `timeout timeout` - Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
`timeout untimeout` - Bir üyenin susturmasını (timeout) kaldırır

*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/timeout`
- **Örnek sonuç (statik fixture):**
  - **⏱️ Üyeye zaman aşımı uygulandı**
  - - alex 10 dakika susturuldu. Sebep: örnek sebep

#### `f.timeout timeout`
**🔨 timeout 🔨**
Bir üyeyi belirtilen süre boyunca susturur Panel: `1d2h30m` bileşik · Komut: yalnız dakika.
- Sözdizimi Biçimi: ```
f.timeout```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/timeout timeout [user] [minutes] [reason]`
- **Örnek sonuç (statik fixture):**
  - **⏱️ Üyeye zaman aşımı uygulandı**
  - - alex 10 dakika susturuldu. Sebep: örnek sebep

#### `f.timeout untimeout`
**🔨 untimeout 🔨**
Bir üyenin susturmasını (timeout) kaldırır
- Sözdizimi Biçimi: ```
f.untimeout```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/timeout untimeout [user] [reason]`
- **Örnek sonuç (statik fixture):**
  - **⏱️ Üyeye zaman aşımı uygulandı**
  - - alex 10 dakika susturuldu. Sebep: örnek sebep

#### `f.trivia`
**🎮 trivia 🎮**
Play a trivia question.

**Usage:** `{prefix}trivia`
- Sözdizimi Biçimi: ```
f.trivia```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/trivia`
- **Örnek sonuç (statik fixture):**
  - **❓ Bilgi yarışması**
  - - Doğru cevap! **+50** coin

#### `f.tur`
**🧭 tur 🧭**
Yeni üyeler için butonlu hızlı yardım turunu açar.
- Sözdizimi Biçimi: ```
f.[tur|yardim-panel|rehber|baslangic]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `yardim-panel` `rehber` `baslangic`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/tur`
- **Örnek sonuç (statik fixture):**
  - **🧭 Tur**
  - - Adım adım tur başlatıldı.

#### `f.unban`
**🔨 unban 🔨**
Banlı bir kullanıcının sunucu banını kaldırır
- Sözdizimi Biçimi: ```
f.unban```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Yasak kaldırıldı**
  - - alex artık sunucuya tekrar katılabilir.

#### `f.untimeout`
**🔨 untimeout 🔨**
Bir üyenin susturmasını (timeout) kaldırır
- Sözdizimi Biçimi: ```
f.untimeout```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⏱️ Zaman aşımı kaldırıldı**
  - - alex tekrar konuşabilir.

#### `f.userinfo`
**🔧 userinfo 🔧**
Bir kullanıcı hakkında ayrıntılı bilgi gösterir
- Sözdizimi Biçimi: ```
f.[userinfo|ui|whois]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `ui` `whois`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/userinfo [uye]`
- **Örnek sonuç (statik fixture):**
  - **👤 Kullanıcı bilgisi**
  - - alex — katıldı: örnek tarih, roller: Üye

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).
- Sözdizimi Biçimi: ```
f.vdeafen```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vdeafen` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).
- Sözdizimi Biçimi: ```
f.vdisconnect```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vdisconnect` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.vmove`
**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).
- Sözdizimi Biçimi: ```
f.vmove```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vmove` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.vmute`
**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).
- Sözdizimi Biçimi: ```
f.vmute```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vmute` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).
- Sözdizimi Biçimi: ```
f.vundeafen```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vundeafen` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).
- Sözdizimi Biçimi: ```
f.vunmute```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `vunmute` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.wallet`
**💰 WALLET 💰**
Cüzdan ve banka bakiyesini gösterir.
- Grup Temel İmzası: ```json
f.[wallet|balance|bal]```
- Kullanılabilir Alt Komutlar: `wallet cooldowns` - Ekonomi bekleme sürelerinizi gösterir.
`wallet deposit` - Parayı cüzdandan bankaya yatırır.
`wallet leaderboard` - Sunucunun en zengin üyelerini listeler.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Parayı bankadan cüzdana çeker.

- Kısayol Takma Adları: `balance` `bal`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/wallet`
- **Örnek sonuç (statik fixture):**
  - **💰 Cüzdan**
  - - Bakiye: **1.250** coin

#### `f.wallet cooldowns`
**💰 cooldowns 💰**
Ekonomi bekleme sürelerinizi gösterir.
- Sözdizimi Biçimi: ```
f.[cooldowns|cd]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `cd`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet cooldowns`
- **Örnek sonuç (statik fixture):**
  - **💰 Cüzdan**
  - - Bakiye: **1.250** coin

#### `f.wallet deposit`
**💰 deposit 💰**
Parayı cüzdandan bankaya yatırır.
- Sözdizimi Biçimi: ```
f.[deposit|dep]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `dep`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet deposit [miktar]`
- **Örnek sonuç (statik fixture):**
  - **💰 Cüzdan**
  - - Bakiye: **1.250** coin

#### `f.wallet leaderboard`
**💰 leaderboard 💰**
Sunucunun en zengin üyelerini listeler.
- Sözdizimi Biçimi: ```
f.[leaderboard|lb|richest]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `lb` `richest`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet leaderboard`
- **Örnek sonuç (statik fixture):**
  - **💰 Cüzdan**
  - - Bakiye: **1.250** coin

#### `f.wallet profile`
**💰 profile 💰**
Shows your economy profile.
- Sözdizimi Biçimi: ```
f.[profile|prof]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `prof`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet profile [kullanici]`
- **Örnek sonuç (statik fixture):**
  - **💰 Cüzdan**
  - - Bakiye: **1.250** coin

#### `f.wallet withdraw`
**💰 withdraw 💰**
Parayı bankadan cüzdana çeker.
- Sözdizimi Biçimi: ```
f.[withdraw|with]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `with`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet withdraw [miktar]`
- **Örnek sonuç (statik fixture):**
  - **💰 Cüzdan**
  - - Bakiye: **1.250** coin

#### `f.warn`
**🔨 warn 🔨**
Bir üyeye uyarı verir ve veritabanına kaydeder
- Sözdizimi Biçimi: ```
f.warn```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/warn <user> [reason]`
- **Örnek sonuç (statik fixture):**
  - **⚠️ Uyarı verildi**
  - - alex uyarıldı. Toplam uyarı: 1. Sebep: örnek sebep

#### `f.warns`
**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- Sözdizimi Biçimi: ```
f.[warns|warnlist]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `warnlist`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **⚠️ Uyarılar**
  - - alex: 1 uyarı (örnek sebep)

#### `f.wave`
**🎮 wave 🎮**
Wave at someone.

**Usage:** `{prefix}wave`
- Sözdizimi Biçimi: ```
f.wave```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `wave` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`
- Sözdizimi Biçimi: ```
f.whitelistpanel```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **✅ Tamamlandı**
  - - `whitelistpanel` başarıyla çalıştırıldı ve sonucu gösterildi.

#### `f.work`
**💰 work 💰**
Çalışarak para kazanır.
- Sözdizimi Biçimi: ```
f.work```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/work`
- **Örnek sonuç (statik fixture):**
  - **💼 Çalışma tamamlandı**
  - - Mesainizden **+120** coin kazandınız.

#### `f.yeet`
**🎮 yeet 🎮**
Yeet someone.

**Usage:** `{prefix}yeet`
- Sözdizimi Biçimi: ```
f.yeet```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- **Örnek sonuç (statik fixture):**
  - **🎮 Sonuç**
  - - `yeet` çalıştırıldı; eğlenceli çıktı gösterildi.

#### `f.yetki`
**🛡️ YETKI 🛡️**
Komut ve panel yetkilerini yönetin
- Grup Temel İmzası: ```json
f.[yetki|permission]```
- Kullanılabilir Alt Komutlar: `yetki komut-ac` - Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
`yetki komut-kapat` - Belirtilen komutu sunucu genelinde kapatır.
`yetki liste` - Sunucunun özel komut izinlerini listeler.
`yetki panel-ekle` - Belirli bir role veya üyeye web panel yetkisi tanımlar.
`yetki panel-liste` - Web panel yetkisi olan kişi ve rolleri listeler.
`yetki panel-sil` - Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
`yetki rol-ekle` - Bir komutu kullanabilmesi için belirli bir role yetki verir
`yetki rol-kaldir` - Bir komutun yetkisini belirli bir rolden alır

- Kısayol Takma Adları: `permission`
*Ayrıntılı parametre yönergeleri için f.help <command> [subcommand] yaz.*
- Eğik çizgili kullanım: `/yetki`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki komut-ac`
**🛡️ komut-ac 🛡️**
Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
- Sözdizimi Biçimi: ```
f.[komut-ac|command-enable]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `command-enable`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki komut-ac <komut_adi>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki komut-ac` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki komut-kapat`
**🛡️ komut-kapat 🛡️**
Belirtilen komutu sunucu genelinde kapatır.
- Sözdizimi Biçimi: ```
f.[komut-kapat|command-disable]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `command-disable`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki komut-kapat <komut_adi>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki komut-kapat` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki liste`
**🛡️ liste 🛡️**
Sunucunun özel komut izinlerini listeler.
- Sözdizimi Biçimi: ```
f.[liste|list|listele]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `list` `listele`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki liste`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki liste` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki panel-ekle`
**🛡️ panel-ekle 🛡️**
Belirli bir role veya üyeye web panel yetkisi tanımlar.
- Sözdizimi Biçimi: ```
f.panel-ekle```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-ekle <hedef> <seviye>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki panel-ekle` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki panel-liste`
**🛡️ panel-liste 🛡️**
Web panel yetkisi olan kişi ve rolleri listeler.
- Sözdizimi Biçimi: ```
f.panel-liste```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-liste`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki panel-liste` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki panel-sil`
**🛡️ panel-sil 🛡️**
Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
- Sözdizimi Biçimi: ```
f.panel-sil```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-sil <hedef>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki panel-sil` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki rol-ekle`
**🛡️ rol-ekle 🛡️**
Bir komutu kullanabilmesi için belirli bir role yetki verir
- Sözdizimi Biçimi: ```
f.[rol-ekle|add|ekle]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `add` `ekle`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki rol-ekle <komut_adi> <rol>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki rol-ekle` işlemi uygulandı ve #mod-log kanalına kaydedildi.

#### `f.yetki rol-kaldir`
**🛡️ rol-kaldir 🛡️**
Bir komutun yetkisini belirli bir rolden alır
- Sözdizimi Biçimi: ```
f.[rol-kaldir|remove|kaldir]```
<> zorunlu, [] isteğe bağlı; boş bırakınca seçim/kullanım paneli açılır
- Kısayol Takma Adları: `remove` `kaldir`
*Parametre Gösterimi: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki rol-kaldir <komut_adi> <rol>`
- **Örnek sonuç (statik fixture):**
  - **🛡️ Moderasyon**
  - - `yetki rol-kaldir` işlemi uygulandı ve #mod-log kanalına kaydedildi.

### Eğik çizgi grupları (önek karşılığı başka adla olabilir)
- `/bot` — Bot bilgisi: hakkında ve sahiplerini listeleme
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `bot` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/bot about` — Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `bot about` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/bot owners` — Botun sahiplerini listeler
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `bot owners` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim` — Sosyal etkileşim eylemleri: tokat, sarılma, dans ve benzeri
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim bite [uye]` — Bir üyeyi şakayla ısırır
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim bite` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim blush [uye]` — Kızarır (isteğe bağlı olarak bir üye yüzünden)
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim blush` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim boop [uye]` — Bir üyenin burnuna şakayla dokunur
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim boop` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim cry [uye]` — Ağlar (isteğe bağlı olarak bir üye yüzünden)
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim cry` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim cuddle [uye]` — Bir üyeyle kucaklaşır
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim cuddle` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim dance [uye]` — Dans eder (isteğe bağlı olarak bir üyeyle)
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim dance` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim highfive [uye]` — Bir üyeyle çak bir beşlik yapar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim highfive` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim hug [uye]` — Bir üyeye sarılır
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim hug` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim kiss [uye]` — Bir üyeyi öper
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim kiss` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim laugh [uye]` — Kahkaha atar (isteğe bağlı olarak bir üyeye)
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim laugh` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim lick [uye]` — Bir üyeyi şakayla yalar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim lick` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim pat [uye]` — Bir üyenin kafasını okşar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim pat` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim poke [uye]` — Bir üyeyi şakayla dürtükler
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim poke` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim punch [uye]` — Bir üyeye şakayla yumruk atar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim punch` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim slap [uye] [sebep]` — Bir üyeye şakayla tokat atar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim slap` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim tickle [uye]` — Bir üyeyi şakayla gıdıklar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim tickle` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim wave [uye]` — Bir üyeye el sallar
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim wave` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/etkilesim yeet [uye]` — Bir üyeyi şakayla uzaya fırlatır
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `etkilesim yeet` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/oda-kurulum` — Özel ses odası sistemini kurar.
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `oda-kurulum` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/olcu` — Şaka ölçüm komutları: gay, otizm, IQ ve aşk oranı ölçer
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `olcu` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/olcu howaustic [uye]` — Bir kişinin otizm oranını şakayla ölçer
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `olcu howaustic` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/olcu howgay [uye]` — Bir kişinin eşcinsellik oranını şakayla ölçer
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `olcu howgay` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/olcu iq [uye]` — Bir kişinin IQ değerini günlük olarak şakayla ölçer
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `olcu iq` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/olcu love <uye> [uye2]` — İki kişi arasındaki aşk oranını ölçer
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `olcu love` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/profil` — Profil görselleri: avatar ve banner resmi
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `profil` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/profil avatar [uye]` — Bir kullanıcının avatarını gösterir
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `profil avatar` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/profil banner [uye]` — Bir kullanıcının profil banner görselini gösterir
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `profil banner` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/rastgele` — Rastgele içerik komutları: şaka, ilginç bilgi ve alay yazısı
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `rastgele` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/rastgele fact` — Rastgele ilginç bir bilgi gönderir
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `rastgele fact` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/rastgele joke` — Rastgele bir şaka getirir
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `rastgele joke` başarıyla çalıştırıldı ve sonucu gösterildi.
- `/rastgele mock <mesaj>` — Yazdığın metni alaycı büyük-küçük harfe çevirir
  - **Örnek sonuç (statik fixture):** **✅ Tamamlandı**
  - **Örnek sonuç (statik fixture):** - `rastgele mock` başarıyla çalıştırıldı ve sonucu gösterildi.


## 4. Panel girişleri

### Moderasyon paneli girişi
**🛡️ Moderatör Kontrol Paneli**
Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler onay aşamasından geçer.
- Üye İşlemleri: At • Yasakla • Softban • Sustur/Susturmayı Kaldır • Yasağı Kaldır • Uyar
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

#### Moderasyon paneli iç akışları (üye seçimi, formlar, onay)
**kick**
- İşlem yapılacak üyeyi seçin...
**ban**
- İşlem yapılacak üyeyi seçin...
**softban**
- İşlem yapılacak üyeyi seçin...
**timeout**
- İşlem yapılacak üyeyi seçin...
**Kick - alex**
- Sebep — Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)
**Ban - alex**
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
- ✅ Onayla
- ❌ Vazgeç

### Sunucu kurulum ana menüsü
**⚙️ Kumiho Sistem Kurulum Menüsü**
Lütfen aşağıdaki menüden yapılandırmak istediğiniz sistemi seçin.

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

#### Kurulum alt görünümleri
**📝 Log Sistemi**
**📝 Log Sistemi Kurulumu**
**Hızlı Kurulum** ile tüm kanalları otomatik açabilir veya **Detaylı Ayarlar** menüsünden tekli şalterleri yönetebilirsiniz.
**Kontroller:**
- ⚙️ Hangi log şalterini yönetmek istersiniz?
  - 📝 Mesaj Log — Silinen ve düzenlenen mesaj logları
  - 🎙️ Ses Log — Odaya giriş, çıkış ve yayın logları
  - 🛡️ Moderasyon Log — Yetkili işlemleri logları
  - ⚙️ Sunucu Log — Rol, izin ve sunucu ayar logları
  - ⚠️ Uyarı Log — Uyarı ekleme/kaldırma logları
  - 🎫 Ticket Log — Destek talebi açma/kapatma logları
  - 📋 Başvuru Log — Form onaylama/reddetme logları
  - 💌 Davet Log — Davet oluşturma/kullanma logları
  - 🎭 Rol Log — Kullanıcı rol alma/verme logları
- ✨ Hızlı Kurulum
- 🗑️ Fabrika Ayarları
- 🔙 Ana Menüye Dön
**🎫 Ticket Sistemi**
**🎫 Ticket Sistemi Kurulumu**
Destek talepleri sistemini kurabilirsiniz.
**Kontroller:**
- 📁 Biletlerin Açılacağı Kategoriyi Seç
- 📝 Ticket Log Kanalını Seç
- 🛡️ Yetkili (Destek) Rolünü Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
- 📩 Destek Paneli Gönder
**🎙️ Özel Ses Odaları**
**🎙️ Özel Ses Odaları Kurulumu**
Kullanıcıların kendi ses odalarını oluşturabileceği sistemi kurabilirsiniz.
- Hızlı Kurulum: Kategori ve `➕ Oda Oluştur` hub kanalı otomatik oluşturulur.
- Mevcut Kanal: Hazır bir ses kanalını hub olarak seçebilirsiniz.
**Kontroller:**
- 🎙️ Oda Oluşturma (Hub) Kanalı Seç
- 📁 Odaların Açılacağı Kategoriyi Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
**📈 Seviye Sistemi**
**📈 Seviye Sistemi Kurulumu**
XP ve seviye atlama duyuru sistemini kurabilirsiniz.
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
**📋 Başvuru Sistemi**
**📋 Başvuru Sistemi Kurulumu**
Yetkili alım ve destek başvuru formlarını kurabilirsiniz.
**Kontroller:**
- ⚙️ Detaylı Ayarlar (Form)...
  - 🌐 Web Dashboard Ayarları — Gelişmiş ayarlar web panelindedir
- ✨ Hızlı Kurulum
- 🛠️ Özel Form Oluştur
- 🗑️ Fabrika Ayarlarına Dön
**💡 Öneri Sistemi**
**💡 Öneri Sistemi Kurulumu**
Üyelerin fikirlerini belirteceği öneri kanalını kurabilirsiniz.
**Kontroller:**
- 💡 Önerilerin Atılacağı Kanalı Seç
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
**🛡️ Otomoderasyon**
**🛡️ Otomoderasyon Sistemi Kurulumu**
Spam, küfür ve reklam korumalarını yapılandırabilirsiniz.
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
**💬 Forum Sistemleri**
**💬 Forum Sistemi Kurulumu**
Sunucu forumunu (Soru-Cevap vb.) tek tuşla kurabilirsiniz.
**Kontroller:**
- ⚙️ Detaylı Ayarlar (Forum)...
  - 🌐 Web Dashboard Ayarları — Gelişmiş ayarlar web panelindedir
- ✨ Hızlı Kurulum
**🎉 Çekiliş Sistemi**
**🎉 Çekiliş Sistemi Kurulumu**
Çekiliş kanalı ve altyapısını kurabilirsiniz.
**Kontroller:**
- ⚙️ Detaylı Ayarlar (Çekiliş)...
  - 🌐 Web Dashboard Ayarları — Gelişmiş ayarlar web panelindedir
- ✨ Hızlı Kurulum
**🌐 Dil**
**🌐 Dil**
Sunucunun varsayılan dilini seçin. Tercihi olmayan üyeler bu dili görür; tercihleri olanlar kendi dilini korur.

**Aktif dil:** Türkçe (`tr`)

Not: Fabrika ayarları (reset) sunucu dilini **silmez**; dil ayrı `guild_preferences` tablosunda saklanır ve resetten etkilenmez. Üyeler kendi dillerini `/language` ile seçebilir.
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
**Kontroller:**
- 👋 Karşılama Kanalı Seç
- ✏️ Metni Düzenle
- 🤖 Otomatik Kanal
- 💾 Kaydet [disabled]
- 🗑️

### Ekonomi paneli girişi
**ℹ️ Ekonomi Paneli**
Eşya almak için **Satın Al**, satmak için **Eşya Sat** butonuna basın; eşya seçimi, adedi ve onay adımı panelden yapılır.
*Kumiho • /econpanel*
**Kontroller:**
- 🛒 Satın Al
- 🪙 Eşya Sat
- 💰 Bakiye
- 🎒 Envanter

### Destek bileti bilgi paneli
**🎫 Ticket Sistemi Kurulumu**
**Destek Paneli Gönder** butonuna tıklayarak kullanıcıların destek talebi açabileceği paneli mevcut kanala gönderebilirsiniz.

Kategori, yetkili rolleri ve log kanalını aşağıdaki panelden veya **Web Dashboard** üzerinden yapılandırabilirsiniz.
- Kurulum Paneli: `/ticket` • `f.ticket`
- Destek Paneli Gönder: `/ticket setup` • `f.ticket setup`
- Bilete Üye Ekle / Çıkar: `/ticket add|remove`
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
- ❓ Yardım

### Yetki yetersizken
**❌ Yetki reddedildi**
Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: `Üyeleri Yasakla`.
Bu yetki genellikle bir rolde bulunur; sende olması gerektiğini düşünüyorsan sunucu yöneticisinden isteyebilirsin.
Doğru kullanım için `f.help ban` yazabilirsiniz.
**Kontroller:**
- ❓ Yardım

### Özel rol gerekirken
**❌ Yetki reddedildi**
Bu komutu kullanmak için Web Panel üzerinden atanan özel role sahip değilsiniz. Sende olması gerektiğini düşünüyorsan sunucu yöneticisinden isteyebilirsin.
Doğru kullanım için `f.help timeout` yazabilirsiniz.
**Kontroller:**
- ❓ Yardım

### Gerekli argüman eksikken
**❌ Eksik bilgi**
`user` bilgisi eksik. Komutu doğru şekilde doldurup tekrar deneyin.

**Örnek kullanım:** `f.warn <user> [reason]`
Doğru kullanım için `f.help warn` yazabilirsiniz.
**Kontroller:**
- ❓ Yardım

### Çok sık kullanıldığında (bekleme süresi)
**⏳ Biraz bekleyin**
Bu komutu tekrar kullanabilmek için **37 saniye** beklemelisiniz.
Doğru kullanım için `f.help daily` yazabilirsiniz.
**Kontroller:**
- ❓ Yardım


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
- Sıfırla

### Kişisel dil paneli (yönetici gözünden)
**🌐 Dilin**
Şu an: **Türkçe** (tercihin) · Sunucu varsayılanı: **English**

Bir dil seç veya kendi tercihini sıfırla.
**Kontroller:**
- Türkçe ✅ [disabled]
- English
- Sıfırla
- Sunucu: Türkçe
- Sunucu: English ✅ [disabled]

Seçimden sonra tur, seçilen dilde açılır (bkz. bölüm 2).
