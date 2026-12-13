# Kullanıcı yüzey anlık görüntüsü

Bu dosya, botu ilk kez gören bir kullanıcının karşılaşacağı metinlerin tamamını içerir: yardım menüsü, adım adım tur, tüm komutlar, panel girişleri, örnek hata mesajları ve dil seçimi akışı. Örnek sunucu: kanallar #genel, #duyurular, #mod-log; roller Kurucu, Moderatör, Üye. Bot kullanıcı adı örneği: Kumiho. Aşağıdaki sayfalar sunucu kurucusu gözünden render edildi; komut listesinde herkesin görebileceği tüm komutlar yer alır.

## 1. Yardım menüsü

### Açılış paneli ve menü kontrolleri
**❓ Interactive Help Center ❓**
Welcome! Use the selection box menu below to seamlessly flip through available toolsets and modules.

**Quick Navigation:**
Skip this menu entirely at any time using explicitly: `f.help [command]`
**Kontroller:**
- Select a category to view commands...
  - ⚙️ Yönetim ve Ayarlar — 19 commands in Yönetim ve Ayarlar.
  - 🔨 Moderasyon — 27 commands in Moderasyon.
  - 🛡️ Yetkilendirme — 5 commands in Yetkilendirme.
  - 💰 Gelişim ve Ekonomi — 16 commands in Gelişim ve Ekonomi.
  - 📝 Başvuru ve Formlar — 5 commands in Başvuru ve Formlar.
  - 🎮 Eğlence ve Araçlar — 38 commands in Eğlence ve Araçlar.
  - 🎉 Genel Araçlar — 11 commands in Genel Araçlar.
  - 🎙️ Özel Ses Odaları — 1 commands in Özel Ses Odaları.
  - 🎫 Destek ve İletişim — 1 commands in Destek ve İletişim.
  - 📜 General — 1 commands in General.
- ⬅️ Prev [disabled]
- Page 1/1 [disabled]
- ➡️ Next [disabled]
- 🤖 Sunucuna Ekle (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
### Kategori sayfaları
#### Yönetim ve Ayarlar — Sayfa 1
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar commands.**

**Command List:**
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.db`: Veritabanı log sistemi paneli. Web dashboard için kayıt şalterlerinin durumunu gösterir.
- `f.dblog`: db_event_logs son kayıtlarını listeler.
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
*Use f.help [command] for precise argument rules.*
#### Yönetim ve Ayarlar — Sayfa 2
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar commands.**

**Command List:**
- `f.forum`: Forum kanallarını oluşturur ve yönetir
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
*Use f.help [command] for precise argument rules.*
#### Yönetim ve Ayarlar — Sayfa 3
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar commands.**

**Command List:**
- `f.[language|dil]`: Open the language panel (ephemeral).
- `f.log`: Log sistemi kurulum panelini açar.
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.setup`: Sunucu kurulum ve yonetim panelini acar.
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[sync_roles|rol_senkronize|rolesync]`: Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).
*Use f.help [command] for precise argument rules.*
#### Yönetim ve Ayarlar — Sayfa 4
**⚙️ Yönetim ve Ayarlar ⚙️**
**Yönetim ve Ayarlar commands.**

**Command List:**
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
*Use f.help [command] for precise argument rules.*
#### Moderasyon — Sayfa 1
**🔨 Moderasyon 🔨**
**Moderasyon commands.**

**Command List:**
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.ban`: Bir üyeyi sunucudan kalıcı olarak banlar
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Kanal komutlarini yonetir (olustur, sil, nuke, slowmode)
*Use f.help [command] for precise argument rules.*
#### Moderasyon — Sayfa 2
**🔨 Moderasyon 🔨**
**Moderasyon commands.**

**Command List:**
- `f.kayit`: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)
- `f.kick`: Bir üyeyi sunucudan atar (kick)
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Butonlu moderatör kontrol panelini açar
- `f.nuke`: Kanalı klonlayıp eski kanalı silerek sıfırlar
- `f.purge`: Kanaldan belirtilen sayıda mesajı toplu olarak siler
*Use f.help [command] for precise argument rules.*
#### Moderasyon — Sayfa 3
**🔨 Moderasyon 🔨**
**Moderasyon commands.**

**Command List:**
- `f.ses`: Ses kanali komutlarini yonetir (mute, deafen, move vb.)
- `f.[slowmode|yavasmod|slow]`: Kanalın yavaş mod (slowmode) süresini ayarlar
- `f.softban`: Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
- `f.timeout`: Bir üyeyi belirtilen süre boyunca susturur
- `f.unban`: Banlı bir kullanıcının sunucu banını kaldırır
- `f.untimeout`: Bir üyenin susturmasını (timeout) kaldırır
*Use f.help [command] for precise argument rules.*
#### Moderasyon — Sayfa 4
**🔨 Moderasyon 🔨**
**Moderasyon commands.**

**Command List:**
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
*Use f.help [command] for precise argument rules.*
#### Moderasyon — Sayfa 5
**🔨 Moderasyon 🔨**
**Moderasyon commands.**

**Command List:**
- `f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
*Use f.help [command] for precise argument rules.*
#### Yetkilendirme — Sayfa 1
**🛡️ Yetkilendirme 🛡️**
**Yetkilendirme commands.**

**Command List:**
- `f.[category-permissions|kategori-izinleri]`: Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- `f.[command-disable|komut-kapat]`: Belirtilen komutu sunucu genelinde kapatır. (prefix)
- `f.[command-enable|komut-ac]`: Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- `f.[panel-permission|panel-yetki]`: Web paneli erişim yetkilerini yönetin (prefix)
- `f.[yetki|permission]`: Komut ve panel yetkilerini yönetin
*Use f.help [command] for precise argument rules.*
#### Gelişim ve Ekonomi — Sayfa 1
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi commands.**

**Command List:**
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.daily`: Günlük ödülünüzü alır.
- `f.earn`: Küçük işler ve toplama ile coin kazanma komutları.
- `f.[econpanel|marketpanel|pazar]`: Butonlu ekonomi panelini açar (eşya al/sat).
- `f.farm`: Sanal tarlanızı yönetir.
- `f.gamble`: Yazı tura ile bahis oynar.
*Use f.help [command] for precise argument rules.*
#### Gelişim ve Ekonomi — Sayfa 2
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi commands.**

**Command List:**
- `f.[inventory|inv]`: Envanterinizi gösterir.
- `f.leaderboard`: Sunucunun en zengin üyelerini listeler.
- `f.level`: Open the setup panel for admins; the member rank panel for regular members.
- `f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları listeler.
- `f.[pay|give]`: Başka bir üyeye para gönderir.
- `f.perk`: Satın alınan ekonomik ayrıcalıkları yönetir.
*Use f.help [command] for precise argument rules.*
#### Gelişim ve Ekonomi — Sayfa 3
**💰 Gelişim ve Ekonomi 💰**
**Gelişim ve Ekonomi commands.**

**Command List:**
- `f.rank`: Shows a member's level card.
- `f.social`: Sosyal ekonomi komutları: soygun ve evlilik.
- `f.[wallet|balance|bal]`: Cüzdan ve banka bakiyesini gösterir.
- `f.work`: Çalışarak para kazanır.
*Use f.help [command] for precise argument rules.*
#### Başvuru ve Formlar — Sayfa 1
**📝 Başvuru ve Formlar 📝**
**Başvuru ve Formlar commands.**

**Command List:**
- `f.[form|basvuru|app]`: Opens the form system setup panel.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 1
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.8ball`: Ask the magic 8ball a question.
- `f.bite`: Bite someone.
- `f.blush`: Blush.
- `f.boop`: Boop someone.
- `f.[cat|meow]`: Get a random cat picture.
- `f.[choose|choice]`: Let the bot choose between options.
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 2
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.[coinflip|cf]`: Flip a coin.
- `f.cry`: Cry.
- `f.cuddle`: Cuddle with someone.
- `f.dance`: Dance.
- `f.[dog|woof]`: Get a random dog picture.
- `f.fact`: Get a random interesting fact.
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 3
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.[funpanel|eglencepanel]`: Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- `f.highfive`: High-five someone.
- `f.[howaustic|howautistic]`: Measure how autistic someone is.
- `f.howgay`: Measure how gay someone is.
- `f.hug`: Hug someone.
- `f.iq`: Measure someone's IQ.
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 4
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.joke`: Get a random joke.
- `f.kiss`: Kiss someone.
- `f.laugh`: Laugh.
- `f.lick`: Lick someone.
- `f.love`: Measures the love between two users.
- `f.meme`: Get a random meme from Reddit.
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 5
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.mock`: Mock a user's message.
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- `f.pat`: Pat someone.
- `f.poke`: Poke someone.
- `f.punch`: Punch someone.
- `f.[rage|ragebait|rb]`: Gives ragebait points to a user.
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 6
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.[roll|dice]`: Roll a dice.
- `f.rps`: Play Rock Paper Scissors.
- `f.say`: Make the bot say something.
- `f.slap`: Slap someone.
- `f.tickle`: Tickle someone.
- `f.trivia`: Play a trivia question.
*Use f.help [command] for precise argument rules.*
#### Eğlence ve Araçlar — Sayfa 7
**🎮 Eğlence ve Araçlar 🎮**
**Eğlence ve Araçlar commands.**

**Command List:**
- `f.wave`: Wave at someone.
- `f.yeet`: Yeet someone.
*Use f.help [command] for precise argument rules.*
#### Genel Araçlar — Sayfa 1
**🎉 Genel Araçlar 🎉**
**Genel Araçlar commands.**

**Command List:**
- `f.[about|botinfo|stats]`: Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `f.[avatar|pfp|profile picture]`: Bir kullanıcının avatarını gösterir
- `f.banner`: Bir kullanıcının profil banner görselini gösterir
- `f.[giveaway|gway|cekilis]`: Çekilişleri başlatır ve yönetir
- `f.[giveawaypanel|cekilispanel]`: Çekiliş başlatma panelini açar (buton -> form -> onay).
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
*Use f.help [command] for precise argument rules.*
#### Genel Araçlar — Sayfa 2
**🎉 Genel Araçlar 🎉**
**Genel Araçlar commands.**

**Command List:**
- `f.owners`: Botun sahiplerini listeler
- `f.ping`: Botun yanıt gecikmesini ölçer.
- `f.[suggest|oneri]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları
- `f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için butonlu hızlı yardım turunu açar.
- `f.[userinfo|ui|whois]`: Bir kullanıcı hakkında ayrıntılı bilgi gösterir
*Use f.help [command] for precise argument rules.*
#### Özel Ses Odaları — Sayfa 1
**🎙️ Özel Ses Odaları 🎙️**
**Özel Ses Odaları commands.**

**Command List:**
- `f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system.
*Use f.help [command] for precise argument rules.*
#### Destek ve İletişim — Sayfa 1
**🎫 Destek ve İletişim 🎫**
**Destek ve İletişim commands.**

**Command List:**
- `f.[ticket|bilet]`: Opens the support ticket setup panel.
*Use f.help [command] for precise argument rules.*
#### General — Sayfa 1
**📜 General 📜**
**General commands.**

**Command List:**
- `f.[help|h]`: Yardım panelini açar.
*Use f.help [command] for precise argument rules.*
### Kategori detay sayfaları
**📜 ApplicationEvents 📜**
**Captures application outcomes (tag changes) in forum channels and posts them to the application log channel.**

**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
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
*No category description specified.*
- `f.[form|basvuru|app]`: Opens the form system setup panel.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.forum`: Forum kanallarını oluşturur ve yönetir
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.

**🎮 Eğlence ve Araçlar 🎮**
*No category description specified.*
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
*No category description specified.*
- `f.[giveaway|gway|cekilis]`: Çekilişleri başlatır ve yönetir
- `f.[giveawaypanel|cekilispanel]`: Çekiliş başlatma panelini açar (buton -> form -> onay).

**📜 InviteEvents 📜**
**Manages invite tracking and keeps the invite log (davet_channel).**

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[language|dil]`: Open the language panel (ephemeral).

**⭐ Gelişim ve Ekonomi ⭐**
*No category description specified.*
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard`: Sunucunun en zengin üyelerini listeler.
- `f.level`: Open the setup panel for admins; the member rank panel for regular members.
- `f.rank`: Shows a member's level card.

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
- `f.timeout`: Bir üyeyi belirtilen süre boyunca susturur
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
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir

**📜 OfflineForms 📜**
*No category description specified.*

**🧭 Genel Araçlar 🧭**
**Button help tour (f.tur / /tur).**
- `f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için butonlu hızlı yardım turunu açar.

**📜 OnboardingEvents 📜**
**Yeni üye karşılama olayları.**

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).

**🛡️ Yetkilendirme 🛡️**
*No category description specified.*
- `f.[category-permissions|kategori-izinleri]`: Kategorinin izin overwrite'larını kanallarına kopyalar / rolün görünürlüğünü ayarlar.
- `f.[command-disable|komut-kapat]`: Belirtilen komutu sunucu genelinde kapatır. (prefix)
- `f.[command-enable|komut-ac]`: Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)
- `f.[panel-permission|panel-yetki]`: Web paneli erişim yetkilerini yönetin (prefix)
- `f.[yetki|permission]`: Komut ve panel yetkilerini yönetin

**🎙️ Özel Ses Odaları 🎙️**
*No category description specified.*
- `f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system.

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[sync_roles|rol_senkronize|rolesync]`: Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).

**📜 ServerEvents 📜**
**Captures server and moderator events and forwards them to log channels.**

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.log`: Log sistemi kurulum panelini açar.

**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.setup`: Sunucu kurulum ve yonetim panelini acar.

**💡 Genel Araçlar 💡**
*No category description specified.*
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
- `f.[suggest|oneri]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları

**🎫 Destek ve İletişim 🎫**
*No category description specified.*
- `f.[ticket|bilet]`: Opens the support ticket setup panel.

**🔧 Genel Araçlar 🔧**
*No category description specified.*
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
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

#### `f.ban`
**🔨 BAN 🔨**
Ban group entry point.

Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
prefix: bare `f.ban <@member> [reason]` keeps working by
delegating to the ban leaf with the same parameters.

**Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`
- Base Group Signature: ```json
f.ban```
- Available Subcommands: `ban ban` - Bir üyeyi sunucudan kalıcı olarak banlar
`ban softban` - Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
`ban unban` - Banlı bir kullanıcının sunucu banını kaldırır

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Category permission management entry point: list the sub-commands.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
TR alias: `f.kategori-izinleri senkronize <kategori>` •
`f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri]```
- Available Subcommands: `category-permissions set-role` - Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
`category-permissions sync` - Slash komutlarını bu sunucuya senkronize eder.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db`
**⚙️ DB ⚙️**
Database log system panel. Shows the record switch states for the web dashboard.
- Base Group Signature: ```json
f.db```
- Available Subcommands: `db app` - No description.
`db invite` - No description.
`db mod` - No description.
`db role` - No description.
`db server` - No description.
`db text` - No description.
`db ticket` - No description.
`db voice` - No description.
`db warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.earn`
**💰 EARN 💰**
Earns coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn```
- Available Subcommands: `earn beg` - Dilenerek az miktarda para kazanır.
`earn crime` - Yüksek riskli bir suç işleyerek para kazanır.
`earn fish` - Balık tutarak envantere ürün ekler.
`earn hunt` - Avlanarak envantere ürün ekler.
`earn mine` - Madencilik yaparak envantere maden ekler.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.farm`
**💰 FARM 💰**
Manages your virtual farm.
- Base Group Signature: ```json
f.farm```
- Available Subcommands: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`
- Base Group Signature: ```json
f.[form|basvuru|app]```
- Available Subcommands: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Sunucuda yeni bir metin kanalı oluşturur
`form sil` - Belirtilen metin kanalını kalıcı olarak siler

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`
- Base Group Signature: ```json
f.forum```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.gamble`
**💰 GAMBLE 💰**
Betting games: slots, roulette, blackjack and more.
- Base Group Signature: ```json
f.gamble```
- Available Subcommands: `gamble blackjack` - Blackjack oynar.
`gamble gamble` - Yazı tura ile bahis oynar.
`gamble highlow` - Yüksek-düşük kart oyunu oynar.
`gamble roulette` - Rulet oynar.
`gamble scratch` - Kazı kazan kartı açar.
`gamble slots` - Slot makinesinde bahis oynar.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`
- Base Group Signature: ```json
f.[giveaway|gway|cekilis]```
- Available Subcommands: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Bitmiş bir çekiliş için yeniden kazanan seçer
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.kanal`
**🔨 KANAL 🔨**
Channel group entry point: list sub-commands.

**Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`
- Base Group Signature: ```json
f.kanal```
- Available Subcommands: `kanal nuke` - Kanalı klonlayıp eski kanalı silerek sıfırlar
`kanal olustur` - Sunucuda yeni bir metin kanalı oluşturur
`kanal sil` - Belirtilen metin kanalını kalıcı olarak siler
`kanal slowmode` - Kanalın yavaş mod (slowmode) süresini ayarlar

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Records group entry point: list sub-commands.

**Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`
- Base Group Signature: ```json
f.kayit```
- Available Subcommands: `kayit liste` - Sunucunun moderasyon işlem geçmişini listeler
`kayit uyari-sil` - Tek bir uyarı kaydını sistemden siler
`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`
- Base Group Signature: ```json
f.leaderboard```
- Available Subcommands: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.

**Usage:** `{prefix}level` • `/level`
- Base Group Signature: ```json
f.level```
- Available Subcommands: `level add` - Manually adds XP to a member.
`level channel_remove` - Disable the level-up announcement channel.
`level channel_set` - Set the level-up announcement channel.
`level ignore_add` - Exempts a channel from XP gain.
`level ignore_remove` - Removes a channel's XP exemption.
`level multiplier_add` - Adds an XP multiplier to a role.
`level multiplier_list` - Lists the defined XP multipliers.
`level multiplier_remove` - Removes a role's XP multiplier.
`level rank_bg` - Creates a temporary link to change your rank background on the web.
`level rank_color` - Changes your rank theme color. E.g.: #FF0000
`level remove` - Manually removes XP from a member.
`level reward_add` - Defines a role reward for a level.
`level reward_list` - Lists the defined level role rewards.
`level reward_remove` - Removes a level's role reward.
`level xp_rate_set` - Set the per-message XP range for the server.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log`
**⚙️ LOG ⚙️**
Safely performs the log operation. Usage: `f.log`
- Base Group Signature: ```json
f.log```
- Available Subcommands: `log app` - No description.
`log invite` - No description.
`log mod` - No description.
`log role` - No description.
`log server` - No description.
`log set` - Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
`log text` - No description.
`log ticket` - No description.
`log voice` - No description.
`log warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.market`
**💰 MARKET 💰**
Lists items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store]```
- Available Subcommands: `market buy` - Mağazadan bir eşya satın alır.
`market sell` - Envanterdeki bir eşyayı satar.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.nsfw`
**🔞 Eğlence ve Araçlar 🔞**
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir

#### `f.owner`
**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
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
Prefix (EN) panel-permission group; legacy `f.panel-yetki ...` kept as alias.

**Usage:** `{prefix}panel-permission add|remove|list ...`
- Base Group Signature: ```json
f.[panel-permission|panel-yetki]```
- Available Subcommands: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Shortcut Aliases: `panel-yetki`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.perk`
**💰 PERK 💰**
Manages purchased economy perks.
- Base Group Signature: ```json
f.perk```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Base Group Signature: ```json
f.[rage|ragebait|rb]```
- Available Subcommands: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`

- Shortcut Aliases: `ragebait` `rb`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ses`
**🔨 SES 🔨**
Voice group entry point: list sub-commands.

**Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
• `/ses mute user:@member reason:reason`
- Base Group Signature: ```json
f.ses```
- Available Subcommands: `ses deafen` - Bir üyeyi ses kanalında sağırlaştırır
`ses disconnect` - Bir üyeyi bulunduğu ses kanalından çıkarır
`ses move` - Bir üyeyi başka bir ses kanalına taşır
`ses mute` - Bir üyeyi ses kanalında susturur
`ses undeafen` - Bir üyenin ses kanalı sağırlaştırmasını kaldırır
`ses unmute` - Bir üyenin ses kanalı susturmasını kaldırır

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`
- Base Group Signature: ```json
f.setup```
- Available Subcommands: `setup sync-roles` - Kullanici rollerini veritabaniyla senkronize eder.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social```
- Available Subcommands: `social divorce` - Evliliğinizi sonlandırır.
`social marry` - Bir üyeye evlenme teklifi eder.
`social rob` - Başka bir üyeyi soymaya çalışır.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.suggest`
**💡 SUGGEST 💡**
Submits a suggestion to the server (prefix) or opens the setup panel.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>`
- Base Group Signature: ```json
f.[suggest|oneri]```
- Available Subcommands: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest send` - Submits a new suggestion to the server.

- Shortcut Aliases: `oneri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Base Group Signature: ```json
f.[ticket|bilet]```
- Available Subcommands: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Sunucu kurulum ve yonetim panelini acar.

- Shortcut Aliases: `bilet`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Timeout group entry point.

Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
working by delegating to the timeout leaf.

**Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
- Base Group Signature: ```json
f.timeout```
- Available Subcommands: `timeout timeout` - Bir üyeyi belirtilen süre boyunca susturur
`timeout untimeout` - Bir üyenin susturmasını (timeout) kaldırır

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.wallet`
**💰 WALLET 💰**
Shows wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal]```
- Available Subcommands: `wallet cooldowns` - Ekonomi bekleme sürelerinizi gösterir.
`wallet deposit` - Parayı cüzdandan bankaya yatırır.
`wallet leaderboard` - Sunucunun en zengin üyelerini listeler.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Parayı bankadan cüzdana çeker.

- Shortcut Aliases: `balance` `bal`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Permission group entry point: list the sub-commands.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases.
- Base Group Signature: ```json
f.[yetki|permission]```
- Available Subcommands: `yetki komut-ac` - Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
`yetki komut-kapat` - Belirtilen komutu sunucu genelinde kapatır.
`yetki liste` - Sunucunun moderasyon işlem geçmişini listeler
`yetki panel-ekle` - Belirli bir role veya üyeye web panel yetkisi tanımlar.
`yetki panel-liste` - Web panel yetkisi olan kişi ve rolleri listeler.
`yetki panel-sil` - Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
`yetki rol-ekle` - Bir komutu kullanabilmesi için belirli bir role yetki verir
`yetki rol-kaldir` - Bir komutun yetkisini belirli bir rolden alır

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*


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
Konuşarak XP kazan, liderlik tablosunda yüksel.
- `/rank`: Kendi seviye kartın ve XP durumun.
- `/leaderboard`: Sunucunun XP liderlik tablosu.
- `/level`: Butonlu rank paneli; kendi kartını düzenle.
*Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu*
**Kontroller:**
- ▶️ Örnekle Dene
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
- Syntax Format: ```
f.8ball```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/8ball <soru>`

#### `f.about`
**🔧 about 🔧**
Get information about the bot.

**Usage:** `{prefix}about`
- Syntax Format: ```
f.[about|botinfo|stats]```
- Shortcut Aliases: `botinfo` `stats`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.automod`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod`

#### `f.automod antilink`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antilink [action]`

#### `f.automod antiprofanity`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antiprofanity [action]`

#### `f.automod antispam`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antispam [action]`

#### `f.automod antizalgo`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod antizalgo [action]`

#### `f.automod whitelist`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod whitelist`

#### `f.automod whitelist add`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod whitelist add [domain]`

#### `f.automod whitelist remove`
**🛡️ Moderasyon 🛡️**
*No category description specified.*
- `f.automod`: Otomatik moderasyon filtrelerini yönetir.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Eğik çizgili kullanım: `/automod whitelist remove [domain]`

#### `f.avatar`
**🔧 avatar 🔧**
View a user's avatar.

**Usage:** `{prefix}avatar [@user]`
- Syntax Format: ```
f.[avatar|pfp|profile picture]```
- Shortcut Aliases: `pfp` `profile picture`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.ban`
**🔨 BAN 🔨**
Ban group entry point.

Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
prefix: bare `f.ban <@member> [reason]` keeps working by
delegating to the ban leaf with the same parameters.

**Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`
- Base Group Signature: ```json
f.ban```
- Available Subcommands: `ban ban` - Bir üyeyi sunucudan kalıcı olarak banlar
`ban softban` - Üyeyi banlayıp son mesajlarını siler, banı hemen kaldırır
`ban unban` - Banlı bir kullanıcının sunucu banını kaldırır

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/ban`

#### `f.ban ban`
**🔨 ban 🔨**
Ban a member from the server.

**Usage:** `{prefix}ban ban <@member> [reason]` • `/ban ban user:@member reason:reason`
Legacy prefix `f.ban <@member> [reason]` also works (group callback delegates here).
- Syntax Format: ```
f.ban```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban ban [user] [reason]`

#### `f.ban softban`
**🔨 softban 🔨**
Ban a member, delete their recent messages, then instantly unban.

**Usage:** `{prefix}ban softban <@member> [days] [reason]` • `/ban softban user:@member days:7 reason:reason`
Legacy prefix `f.softban` kept via prefix-only shim below.
- Syntax Format: ```
f.softban```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban softban [user] [days] [reason]`

#### `f.ban unban`
**🔨 unban 🔨**
Remove a member's ban.

**Usage:** `{prefix}ban unban <user_id> [reason]` • `/ban unban user_id:123456789 reason:reason`
Legacy prefix `f.unban` kept via prefix-only shim below.
- Syntax Format: ```
f.unban```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ban unban <user_id> [reason]`

#### `f.banner`
**🔧 banner 🔧**
View a user's banner.

**Usage:** `{prefix}banner [@user]`
- Syntax Format: ```
f.banner```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.bite`
**🎮 bite 🎮**
Bite someone.

**Usage:** `{prefix}bite`
- Syntax Format: ```
f.bite```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.blush`
**🎮 blush 🎮**
Blush.

**Usage:** `{prefix}blush`
- Syntax Format: ```
f.blush```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.boop`
**🎮 boop 🎮**
Boop someone.

**Usage:** `{prefix}boop`
- Syntax Format: ```
f.boop```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.botban`
**⚙️ botban ⚙️**
Ban a user from using the bot (legacy prefix path).

**Usage:** `{prefix}botban <@user/ID/username>` • `/owner ban target:<user> system:bot action:ban`
- Syntax Format: ```
f.[botban|banbot]```
- Shortcut Aliases: `banbot`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.botunban`
**⚙️ botunban ⚙️**
Remove a user's bot ban (legacy prefix path).

**Usage:** `{prefix}botunban <@user/ID/username>` • `/owner ban target:<user> system:bot action:unban`
- Syntax Format: ```
f.[botunban|unbanbot]```
- Shortcut Aliases: `unbanbot`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`
- Syntax Format: ```
f.[carpanpanel|multiplierpanel|carpan_panel]```
- Shortcut Aliases: `multiplierpanel` `carpan_panel`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.cat`
**🎮 cat 🎮**
Get a random cat picture.

**Usage:** `{prefix}cat`
- Syntax Format: ```
f.[cat|meow]```
- Shortcut Aliases: `meow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/cat`

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Category permission management entry point: list the sub-commands.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
TR alias: `f.kategori-izinleri senkronize <kategori>` •
`f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri]```
- Available Subcommands: `category-permissions set-role` - Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular
`category-permissions sync` - Slash komutlarını bu sunucuya senkronize eder.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/category-permissions`

#### `f.category-permissions set-role`
**🛡️ set-role 🛡️**
Set a role's view_channel overwrite on a category and all its channels.

**Usage:** `{prefix}category-permissions set-role <kategori> <@rol> ac|kapat` •
`/category-permissions set-role kategori:<kategori> rol:<rol> gorunum:ac`
TR alias: `f.kategori-izinleri rol-ayarla <kategori> <@rol> kapat`.
- Syntax Format: ```
f.[set-role|rol-ayarla|set_role]```
- Shortcut Aliases: `rol-ayarla` `set_role`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/category-permissions set-role <kategori> <rol> <gorunum>`

#### `f.category-permissions sync`
**🛡️ sync 🛡️**
Copy a category's permission overwrites to all channels under it.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`/category-permissions sync kategori:<kategori>`
TR alias: `f.kategori-izinleri senkronize <kategori>`. Nothing changes
until the ephemeral confirmation is approved.
- Syntax Format: ```
f.[sync|senkronize|senkron]```
- Shortcut Aliases: `senkronize` `senkron`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/category-permissions sync <kategori>`

#### `f.choose`
**🎮 choose 🎮**
Let the bot choose between options.

**Usage:** `{prefix}choose`
- Syntax Format: ```
f.[choose|choice]```
- Shortcut Aliases: `choice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/choose <secenekler>`

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- Syntax Format: ```
f.clearwarn```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.coinflip`
**🎮 coinflip 🎮**
Flip a coin.

**Usage:** `{prefix}coinflip`
- Syntax Format: ```
f.[coinflip|cf]```
- Shortcut Aliases: `cf`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/coinflip`

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Prefix (EN) alias for `/yetki komut-kapat`; legacy `f.komut-kapat` kept.
- Syntax Format: ```
f.[command-disable|komut-kapat]```
- Shortcut Aliases: `komut-kapat`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Prefix (EN) alias for `/yetki komut-ac`; legacy `f.komut-ac` kept.
- Syntax Format: ```
f.[command-enable|komut-ac]```
- Shortcut Aliases: `komut-ac`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).
- Syntax Format: ```
f.create_channel```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.cry`
**🎮 cry 🎮**
Cry.

**Usage:** `{prefix}cry`
- Syntax Format: ```
f.cry```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.cuddle`
**🎮 cuddle 🎮**
Cuddle with someone.

**Usage:** `{prefix}cuddle`
- Syntax Format: ```
f.cuddle```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.daily`
**💰 daily 💰**
Claims your daily reward.
- Syntax Format: ```
f.daily```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/daily`

#### `f.dance`
**🎮 dance 🎮**
Dance.

**Usage:** `{prefix}dance`
- Syntax Format: ```
f.dance```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db`
**⚙️ DB ⚙️**
Database log system panel. Shows the record switch states for the web dashboard.
- Base Group Signature: ```json
f.db```
- Available Subcommands: `db app` - No description.
`db invite` - No description.
`db mod` - No description.
`db role` - No description.
`db server` - No description.
`db text` - No description.
`db ticket` - No description.
`db voice` - No description.
`db warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db app`
**⚙️ APP ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.app```
- Available Subcommands: `app accept` - No description.
`app create` - No description.
`app reject` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db app accept`
**⚙️ accept ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.accept```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db app create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db app reject`
**⚙️ reject ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.reject```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db invite`
**⚙️ INVITE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.invite```
- Available Subcommands: `invite create` - No description.
`invite use` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db invite create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db invite use`
**⚙️ use ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.use```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod`
**⚙️ MOD ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.mod```
- Available Subcommands: `mod channel` - No description.
`mod msg` - No description.
`mod role` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db mod channel`
**⚙️ channel ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.channel```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod msg`
**⚙️ msg ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.msg```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db role`
**⚙️ ROLE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.role```
- Available Subcommands: `role add` - No description.
`role remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db role add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db role remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server`
**⚙️ SERVER ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.server```
- Available Subcommands: `server emoji` - No description.
`server perm` - No description.
`server role` - No description.
`server update` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db server emoji`
**⚙️ emoji ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.emoji```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server perm`
**⚙️ perm ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.perm```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server update`
**⚙️ update ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.update```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db text`
**⚙️ TEXT ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.text```
- Available Subcommands: `text delete` - No description.
`text edit` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db text delete`
**⚙️ delete ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.delete```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db text edit`
**⚙️ edit ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.edit```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db ticket`
**⚙️ TICKET ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.ticket```
- Available Subcommands: `ticket close` - No description.
`ticket create` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db ticket close`
**⚙️ close ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.close```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db ticket create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db voice`
**⚙️ VOICE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.voice```
- Available Subcommands: `voice join` - No description.
`voice stream` - No description.
`voice switch` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db voice join`
**⚙️ join ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.join```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db voice stream`
**⚙️ stream ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.stream```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db voice switch`
**⚙️ switch ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.switch```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db warn`
**⚙️ WARN ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.warn```
- Available Subcommands: `warn add` - No description.
`warn remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db warn add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db warn remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.dblog`
**⚙️ dblog ⚙️**
Lists recent db_event_logs records. Usage: `{prefix}dblog <type> [@user] [limit]`
- Syntax Format: ```
f.dblog```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).
- Syntax Format: ```
f.delete_channel```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.dog`
**🎮 dog 🎮**
Get a random dog picture.

**Usage:** `{prefix}dog`
- Syntax Format: ```
f.[dog|woof]```
- Shortcut Aliases: `woof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/dog`

#### `f.earn`
**💰 EARN 💰**
Earns coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn```
- Available Subcommands: `earn beg` - Dilenerek az miktarda para kazanır.
`earn crime` - Yüksek riskli bir suç işleyerek para kazanır.
`earn fish` - Balık tutarak envantere ürün ekler.
`earn hunt` - Avlanarak envantere ürün ekler.
`earn mine` - Madencilik yaparak envantere maden ekler.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/earn`

#### `f.earn beg`
**💰 beg 💰**
Earns a small amount by begging.
- Syntax Format: ```
f.beg```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn beg`

#### `f.earn crime`
**💰 crime 💰**
Commits a risky crime to earn money.
- Syntax Format: ```
f.crime```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn crime`

#### `f.earn fish`
**💰 fish 💰**
Goes fishing and adds the catch to inventory.
- Syntax Format: ```
f.fish```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn fish`

#### `f.earn hunt`
**💰 hunt 💰**
Hunts and adds game to inventory.
- Syntax Format: ```
f.hunt```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn hunt`

#### `f.earn mine`
**💰 mine 💰**
Mines and adds ore to inventory.
- Syntax Format: ```
f.mine```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/earn mine`

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Ban a user from the economy system (legacy prefix path).

**Usage:** `{prefix}ecoban <@user/ID/username>` • `/owner ban target:<user> system:eco action:ban`
- Syntax Format: ```
f.[ecoban|economyban]```
- Shortcut Aliases: `economyban`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.econpanel`
**💰 econpanel 💰**
Opens the button economy panel (buy/sell items).

Prefix-only: no new hybrid node is added because of the 100 global slash limit.
- Syntax Format: ```
f.[econpanel|marketpanel|pazar]```
- Shortcut Aliases: `marketpanel` `pazar`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Remove a user's economy ban (legacy prefix path).

**Usage:** `{prefix}ecounban <@user/ID/username>` • `/owner ban target:<user> system:eco action:unban`
- Syntax Format: ```
f.[ecounban|economyunban]```
- Shortcut Aliases: `economyunban`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.fact`
**🎮 fact 🎮**
Get a random interesting fact.

**Usage:** `{prefix}fact`
- Syntax Format: ```
f.fact```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.farm`
**💰 FARM 💰**
Manages your virtual farm.
- Base Group Signature: ```json
f.farm```
- Available Subcommands: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/farm`

#### `f.farm harvest`
**💰 harvest 💰**
Harvests ripe crops.

Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
- Syntax Format: ```
f.harvest```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm harvest`

#### `f.farm plant`
**💰 plant 💰**
Plants seeds in your farm.

Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
- Syntax Format: ```
f.plant```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm plant [urun]`

#### `f.farm status`
**💰 status 💰**
Shows your farm status.

Usage: `/farm status` (prefix: `{prefix}farm status`)
- Syntax Format: ```
f.status```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm status`

#### `f.farm water`
**💰 water 💰**
Waters your farm.

Usage: `/farm water` (prefix: `{prefix}farm water`)
- Syntax Format: ```
f.water```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/farm water`

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`
- Base Group Signature: ```json
f.[form|basvuru|app]```
- Available Subcommands: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Sunucuda yeni bir metin kanalı oluşturur
`form sil` - Belirtilen metin kanalını kalıcı olarak siler

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/form`

#### `f.form mesaj`
**📝 mesaj 📝**
Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`
- Syntax Format: ```
f.[mesaj|send_message]```
- Shortcut Aliases: `send_message`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form mesaj <form_id>`

#### `f.form olustur`
**📝 olustur 📝**
Creates a new custom form.

**Usage:** `/form olustur form_id:<id> baslik:<title> form_turu:<type> soru_1:<question>` • `{prefix}form olustur` • `{prefix}form_create`
- Syntax Format: ```
f.[olustur|create]```
- Shortcut Aliases: `create`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`

#### `f.form sil`
**📝 sil 📝**
Deletes a form from the database.

**Usage:** `/form sil form_id:<id>` • `{prefix}form sil <id>` • `{prefix}form_delete <id>`
- Syntax Format: ```
f.[sil|delete]```
- Shortcut Aliases: `delete`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/form sil <form_id>`

#### `f.form_create`
**📝 form_create 📝**
Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`
- Syntax Format: ```
f.[form_create|form_olustur]```
- Shortcut Aliases: `form_olustur`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.form_delete`
**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`
- Syntax Format: ```
f.[form_delete|form_sil]```
- Shortcut Aliases: `form_sil`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.form_send_message`
**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`
- Syntax Format: ```
f.[form_send_message|form_mesaji_gonder]```
- Shortcut Aliases: `form_mesaji_gonder`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.formpanel`
**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`
- Syntax Format: ```
f.[formpanel|form_panel]```
- Shortcut Aliases: `form_panel`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.forum`
**⚙️ FORUM ⚙️**
Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`
- Base Group Signature: ```json
f.forum```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/forum`

#### `f.forum create`
**⚙️ create ⚙️**
Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[create|olustur]```
- Shortcut Aliases: `olustur`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum create <isim>`

#### `f.forum delete`
**⚙️ delete ⚙️**
Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[delete|sil]```
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum delete <forum>`

#### `f.forum post`
**⚙️ post ⚙️**
Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[post|mesaj]```
- Shortcut Aliases: `mesaj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/forum post <forum> <baslik> <icerik>`

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_create|forum_olustur|forumkur|createforum]```
- Shortcut Aliases: `forum_olustur` `forumkur` `createforum`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum]```
- Shortcut Aliases: `forum_sil` `forumkapat` `deleteforum`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_post|forum_mesaj|forumpost]```
- Shortcut Aliases: `forum_mesaj` `forumpost`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forumpanel|forum_panel|forumpaneli]```
- Shortcut Aliases: `forum_panel` `forumpaneli`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.funpanel`
**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).

Prefix-only: no new hybrid node is added because of the 100 global slash limit.
- Syntax Format: ```
f.[funpanel|eglencepanel]```
- Shortcut Aliases: `eglencepanel`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.gamble`
**💰 GAMBLE 💰**
Betting games: slots, roulette, blackjack and more.
- Base Group Signature: ```json
f.gamble```
- Available Subcommands: `gamble blackjack` - Blackjack oynar.
`gamble gamble` - Yazı tura ile bahis oynar.
`gamble highlow` - Yüksek-düşük kart oyunu oynar.
`gamble roulette` - Rulet oynar.
`gamble scratch` - Kazı kazan kartı açar.
`gamble slots` - Slot makinesinde bahis oynar.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/gamble`

#### `f.gamble blackjack`
**💰 blackjack 💰**
Plays blackjack.
- Syntax Format: ```
f.[blackjack|bj]```
- Shortcut Aliases: `bj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble blackjack [bahis]`

#### `f.gamble gamble`
**💰 gamble 💰**
Plays heads-or-tails with a bet.
- Syntax Format: ```
f.[gamble|cfg]```
- Shortcut Aliases: `cfg`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble gamble [secim] [bahis]`

#### `f.gamble highlow`
**💰 highlow 💰**
Plays the high-low card game.
- Syntax Format: ```
f.[highlow|hl]```
- Shortcut Aliases: `hl`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble highlow [bahis]`

#### `f.gamble roulette`
**💰 roulette 💰**
Plays roulette.
- Syntax Format: ```
f.roulette```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble roulette [tahmin] [bahis]`

#### `f.gamble scratch`
**💰 scratch 💰**
Opens a scratch card.
- Syntax Format: ```
f.scratch```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble scratch`

#### `f.gamble slots`
**💰 slots 💰**
Plays the slot machine with a bet.
- Syntax Format: ```
f.slots```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/gamble slots [bahis]`

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`
- Base Group Signature: ```json
f.[giveaway|gway|cekilis]```
- Available Subcommands: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Bitmiş bir çekiliş için yeniden kazanan seçer
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/giveaway`

#### `f.giveaway end`
**🎉 end 🎉**
Ends an active giveaway early.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`
- Syntax Format: ```
f.end```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway end [message_id]`

#### `f.giveaway list`
**🎉 list 🎉**
Lists the active giveaways on this server.

**Usage:** `{prefix}giveaway list` • `/giveaway list`
- Syntax Format: ```
f.list```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway list`

#### `f.giveaway reroll`
**🎉 reroll 🎉**
Picks a new winner for a finished giveaway.

**Usage:** `{prefix}giveaway reroll <message_id>` • `/giveaway reroll message_id:<id>`
- Syntax Format: ```
f.reroll```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway reroll [message_id]`

#### `f.giveaway start`
**🎉 start 🎉**
Starts a giveaway in the current channel.

**Usage:** `{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>`
- Syntax Format: ```
f.start```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/giveaway start [duration] [prize] [winners_count]`

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Opens the giveaway start panel (button -> form -> confirm).

**Usage:** `{prefix}giveawaypanel`
- Syntax Format: ```
f.[giveawaypanel|cekilispanel]```
- Shortcut Aliases: `cekilispanel`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Add economy balance to a user (legacy prefix path).

**Usage:** `{prefix}givemoney <@user/ID/username> <amount>` • `/owner eco-give target:<user> amount:<amount>`
- Syntax Format: ```
f.[givemoney|ecogive|mint]```
- Shortcut Aliases: `ecogive` `mint`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.help`
**📜 help 📜**
Open the interactive MyHelp panel (slash) or the same panel (prefix).
- Syntax Format: ```
f.[help|h]```
- Shortcut Aliases: `h`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/help [command]`

#### `f.highfive`
**🎮 highfive 🎮**
High-five someone.

**Usage:** `{prefix}highfive`
- Syntax Format: ```
f.highfive```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.howaustic`
**🎮 howaustic 🎮**
Measure how autistic someone is.

**Usage:** `{prefix}howaustic`
- Syntax Format: ```
f.[howaustic|howautistic]```
- Shortcut Aliases: `howautistic`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.howgay`
**🎮 howgay 🎮**
Measure how gay someone is.

**Usage:** `{prefix}howgay`
- Syntax Format: ```
f.howgay```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.hug`
**🎮 hug 🎮**
Hug someone.

**Usage:** `{prefix}hug`
- Syntax Format: ```
f.hug```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/inventory`

#### `f.inventory use`
**💰 use 💰**
Uses a usable item from inventory.
- Syntax Format: ```
f.use```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/inventory use [esya]`

#### `f.iq`
**🎮 iq 🎮**
Measure someone's IQ.

**Usage:** `{prefix}iq`
- Syntax Format: ```
f.iq```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.joke`
**🎮 joke 🎮**
Get a random joke.

**Usage:** `{prefix}joke`
- Syntax Format: ```
f.joke```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.kanal`
**🔨 KANAL 🔨**
Channel group entry point: list sub-commands.

**Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`
- Base Group Signature: ```json
f.kanal```
- Available Subcommands: `kanal nuke` - Kanalı klonlayıp eski kanalı silerek sıfırlar
`kanal olustur` - Sunucuda yeni bir metin kanalı oluşturur
`kanal sil` - Belirtilen metin kanalını kalıcı olarak siler
`kanal slowmode` - Kanalın yavaş mod (slowmode) süresini ayarlar

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/kanal`

#### `f.kanal nuke`
**🔨 nuke 🔨**
Reset a channel (clone + delete the old channel).

**Usage:** `{prefix}kanal nuke [#channel]` • `/kanal nuke channel:#channel`
Legacy prefix `f.nuke` kept via prefix-only shim below.
- Syntax Format: ```
f.nuke```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal nuke [channel]`

#### `f.kanal olustur`
**🔨 olustur 🔨**
Create a new text channel in the server.

**Usage:** `{prefix}kanal olustur <channel-name>` • `/kanal olustur channel_name:announcements`
Legacy prefix `f.create_channel` kept via prefix-only shim below.
- Syntax Format: ```
f.[olustur|create_channel]```
- Shortcut Aliases: `create_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal olustur <channel_name>`

#### `f.kanal sil`
**🔨 sil 🔨**
Delete a text channel.

**Usage:** `{prefix}kanal sil <#channel>` • `/kanal sil channel:#channel`
Legacy prefix `f.delete_channel` kept via prefix-only shim below.
- Syntax Format: ```
f.[sil|delete_channel]```
- Shortcut Aliases: `delete_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal sil <channel>`

#### `f.kanal slowmode`
**🔨 slowmode 🔨**
Set the channel slowmode delay.

**Usage:** `{prefix}kanal slowmode <seconds/off> [#channel]` • `/kanal slowmode seconds:10 channel:#channel`
Legacy prefix `f.slowmode` kept via prefix-only shim below.
- Syntax Format: ```
f.[slowmode|yavasmod|slow]```
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kanal slowmode [seconds] [channel]`

#### `f.kayit`
**🔨 KAYIT 🔨**
Records group entry point: list sub-commands.

**Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`
- Base Group Signature: ```json
f.kayit```
- Available Subcommands: `kayit liste` - Sunucunun moderasyon işlem geçmişini listeler
`kayit uyari-sil` - Tek bir uyarı kaydını sistemden siler
`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/kayit`

#### `f.kayit liste`
**🔨 liste 🔨**
Show the server's moderation action history.

**Usage:** `{prefix}kayit liste [@member] [limit]` • `/kayit liste user:@member limit:10`
Legacy prefix `f.modlogs` (aliases `f.modlog`, `f.history`) kept via shim below.
- Syntax Format: ```
f.[liste|modlogs|history|modlog]```
- Shortcut Aliases: `modlogs` `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit liste [user] [limit]`

#### `f.kayit uyari-sil`
**🔨 uyari-sil 🔨**
Delete a warning record.

**Usage:** `{prefix}kayit uyari-sil <warn_id>` • `/kayit uyari-sil warn_id:12`
Legacy prefix `f.clearwarn` kept via prefix-only shim below.
- Syntax Format: ```
f.[uyari-sil|clearwarn]```
- Shortcut Aliases: `clearwarn`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit uyari-sil <warn_id>`

#### `f.kayit uyarilar`
**🔨 uyarilar 🔨**
List a member's warnings.

**Usage:** `{prefix}kayit uyarilar [@member]` • `/kayit uyarilar user:@member`
Legacy prefix `f.warns` kept via prefix-only shim below.
- Syntax Format: ```
f.[uyarilar|warns|warnlist]```
- Shortcut Aliases: `warns` `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kayit uyarilar [user]`

#### `f.kick`
**🔨 kick 🔨**
Kick a user from the server.

**Usage:** `{prefix}kick <@member> [reason]` • `/kick user:@member reason:reason`
- Syntax Format: ```
f.kick```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/kick [user] [reason]`

#### `f.kiss`
**🎮 kiss 🎮**
Kiss someone.

**Usage:** `{prefix}kiss`
- Syntax Format: ```
f.kiss```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.language`
**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[language|dil]`: Open the language panel (ephemeral).
- Eğik çizgili kullanım: `/language`

#### `f.laugh`
**🎮 laugh 🎮**
Laugh.

**Usage:** `{prefix}laugh`
- Syntax Format: ```
f.laugh```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`
- Base Group Signature: ```json
f.leaderboard```
- Available Subcommands: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/leaderboard`

#### `f.leaderboard voice`
**⭐ voice ⭐**
Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`
- Syntax Format: ```
f.voice```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/leaderboard voice`

#### `f.leaderboard xp`
**⭐ xp ⭐**
Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`
- Syntax Format: ```
f.xp```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/leaderboard xp`

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.

**Usage:** `{prefix}level` • `/level`
- Base Group Signature: ```json
f.level```
- Available Subcommands: `level add` - Manually adds XP to a member.
`level channel_remove` - Disable the level-up announcement channel.
`level channel_set` - Set the level-up announcement channel.
`level ignore_add` - Exempts a channel from XP gain.
`level ignore_remove` - Removes a channel's XP exemption.
`level multiplier_add` - Adds an XP multiplier to a role.
`level multiplier_list` - Lists the defined XP multipliers.
`level multiplier_remove` - Removes a role's XP multiplier.
`level rank_bg` - Creates a temporary link to change your rank background on the web.
`level rank_color` - Changes your rank theme color. E.g.: #FF0000
`level remove` - Manually removes XP from a member.
`level reward_add` - Defines a role reward for a level.
`level reward_list` - Lists the defined level role rewards.
`level reward_remove` - Removes a level's role reward.
`level xp_rate_set` - Set the per-message XP range for the server.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/level`

#### `f.level add`
**⭐ add ⭐**
Manually adds XP to a member.

**Usage:** `{prefix}level add @kullanıcı <miktar>` • `/level add üye:<@kullanıcı> miktar:<miktar>`
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level add <member> <amount>`

#### `f.level channel_remove`
**⭐ channel_remove ⭐**
Disable the level-up announcement channel.

**Usage:** `{prefix}level channel_remove` • `/level channel_remove`
- Syntax Format: ```
f.channel_remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level channel_remove`

#### `f.level channel_set`
**⭐ channel_set ⭐**
Set the level-up announcement channel.

**Usage:** `{prefix}level channel_set <#kanal>` • `/level channel_set kanal:<#kanal>`
- Syntax Format: ```
f.channel_set```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level channel_set <channel>`

#### `f.level ignore_add`
**⭐ ignore_add ⭐**
Exempts a channel from XP gain.

**Usage:** `{prefix}level ignore_add [<#kanal>]` • `/level ignore_add [kanal:<#kanal>]`
- Syntax Format: ```
f.[ignore_add|ignore]```
- Shortcut Aliases: `ignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level ignore_add [channel]`

#### `f.level ignore_remove`
**⭐ ignore_remove ⭐**
Removes a channel's XP exemption.

**Usage:** `{prefix}level ignore_remove [<#kanal>]` • `/level ignore_remove [kanal:<#kanal>]`
- Syntax Format: ```
f.[ignore_remove|unignore]```
- Shortcut Aliases: `unignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level ignore_remove [channel]`

#### `f.level multiplier_add`
**⭐ multiplier_add ⭐**
Adds an XP multiplier to a role.

**Usage:** `{prefix}level multiplier_add <@rol> <çarpan>` • `/level multiplier_add rol:<@rol> çarpan:<çarpan>`
- Syntax Format: ```
f.multiplier_add```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_add <role> <multiplier>`

#### `f.level multiplier_list`
**⭐ multiplier_list ⭐**
Lists the defined XP multipliers.

**Usage:** `{prefix}level multiplier_list` • `/level multiplier_list`
- Syntax Format: ```
f.multiplier_list```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_list`

#### `f.level multiplier_remove`
**⭐ multiplier_remove ⭐**
Removes a role's XP multiplier.

**Usage:** `{prefix}level multiplier_remove <@rol>` • `/level multiplier_remove rol:<@rol>`
- Syntax Format: ```
f.multiplier_remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level multiplier_remove <role>`

#### `f.level rank_bg`
**⭐ rank_bg ⭐**
Creates a temporary link to change your rank background on the web.

**Usage:** `{prefix}level rank_bg` • `/level rank_bg`
- Syntax Format: ```
f.rank_bg```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level rank_bg`

#### `f.level rank_color`
**⭐ rank_color ⭐**
Changes your rank theme color. E.g.: #FF0000

**Usage:** `{prefix}level rank_color <hex_kodu>` • `/level rank_color hex_code:<hex_kodu>`
- Syntax Format: ```
f.rank_color```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level rank_color <hex_code>`

#### `f.level remove`
**⭐ remove ⭐**
Manually removes XP from a member.

**Usage:** `{prefix}level remove @kullanıcı <miktar>` • `/level remove üye:<@kullanıcı> miktar:<miktar>`
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level remove <member> <amount>`

#### `f.level reward_add`
**⭐ reward_add ⭐**
Defines a role reward for a level.

**Usage:** `{prefix}level reward_add <seviye> <@rol>` • `/level reward_add seviye:<seviye> rol:<@rol>`
- Syntax Format: ```
f.[reward_add|add_reward|reward]```
- Shortcut Aliases: `add_reward` `reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_add [level] [role]`

#### `f.level reward_list`
**⭐ reward_list ⭐**
Lists the defined level role rewards.

**Usage:** `{prefix}level reward_list` • `/level reward_list`
- Syntax Format: ```
f.[reward_list|rewards]```
- Shortcut Aliases: `rewards`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_list`

#### `f.level reward_remove`
**⭐ reward_remove ⭐**
Removes a level's role reward.

**Usage:** `{prefix}level reward_remove <seviye>` • `/level reward_remove seviye:<seviye>`
- Syntax Format: ```
f.[reward_remove|remove_reward]```
- Shortcut Aliases: `remove_reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level reward_remove [level]`

#### `f.level xp_rate_set`
**⭐ xp_rate_set ⭐**
Set the per-message XP range for the server.

**Usage:** `{prefix}level xp_rate_set <min> <max>` • `/level xp_rate_set min_xp:<min> max_xp:<max>`
- Syntax Format: ```
f.xp_rate_set```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/level xp_rate_set <min_xp> <max_xp>`

#### `f.lick`
**🎮 lick 🎮**
Lick someone.

**Usage:** `{prefix}lick`
- Syntax Format: ```
f.lick```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log`
**⚙️ LOG ⚙️**
Safely performs the log operation. Usage: `f.log`
- Base Group Signature: ```json
f.log```
- Available Subcommands: `log app` - No description.
`log invite` - No description.
`log mod` - No description.
`log role` - No description.
`log server` - No description.
`log set` - Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
`log text` - No description.
`log ticket` - No description.
`log voice` - No description.
`log warn` - Bir üyeye uyarı verir ve veritabanına kaydeder

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log app`
**⚙️ APP ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.app```
- Available Subcommands: `app accept` - No description.
`app create` - No description.
`app reject` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log app accept`
**⚙️ accept ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.accept```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log app create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log app reject`
**⚙️ reject ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.reject```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log invite`
**⚙️ INVITE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.invite```
- Available Subcommands: `invite create` - No description.
`invite use` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log invite create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log invite use`
**⚙️ use ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.use```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod`
**⚙️ MOD ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.mod```
- Available Subcommands: `mod channel` - No description.
`mod msg` - No description.
`mod role` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log mod channel`
**⚙️ channel ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.channel```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod msg`
**⚙️ msg ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.msg```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log role`
**⚙️ ROLE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.role```
- Available Subcommands: `role add` - No description.
`role remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log role add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log role remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server`
**⚙️ SERVER ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.server```
- Available Subcommands: `server emoji` - No description.
`server perm` - No description.
`server role` - No description.
`server update` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log server emoji`
**⚙️ emoji ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.emoji```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server perm`
**⚙️ perm ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.perm```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server update`
**⚙️ update ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.update```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log set`
**⚙️ set ⚙️**
Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
- Syntax Format: ```
f.set```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log text`
**⚙️ TEXT ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.text```
- Available Subcommands: `text delete` - No description.
`text edit` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log text delete`
**⚙️ delete ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.delete```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log text edit`
**⚙️ edit ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.edit```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log ticket`
**⚙️ TICKET ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.ticket```
- Available Subcommands: `ticket close` - No description.
`ticket create` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log ticket close`
**⚙️ close ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.close```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log ticket create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice`
**⚙️ VOICE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.voice```
- Available Subcommands: `voice join` - No description.
`voice stream` - No description.
`voice switch` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log voice join`
**⚙️ join ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.join```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice stream`
**⚙️ stream ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.stream```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice switch`
**⚙️ switch ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.switch```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log warn`
**⚙️ WARN ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.warn```
- Available Subcommands: `warn add` - No description.
`warn remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log warn add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log warn remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.love`
**🎮 love 🎮**
Measures the love between two users.
Usage: `{prefix}love <user> [user2]`
- Syntax Format: ```
f.love```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.market`
**💰 MARKET 💰**
Lists items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store]```
- Available Subcommands: `market buy` - Mağazadan bir eşya satın alır.
`market sell` - Envanterdeki bir eşyayı satar.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/market`

#### `f.market buy`
**💰 buy 💰**
Buys an item from the shop.
- Syntax Format: ```
f.buy```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/market buy [esya]`

#### `f.market sell`
**💰 sell 💰**
Sells an item from inventory.
- Syntax Format: ```
f.sell```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/market sell [esya] [adet]`

#### `f.meme`
**🎮 meme 🎮**
Get a random meme from Reddit.

**Usage:** `{prefix}meme`
- Syntax Format: ```
f.meme```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/meme`

#### `f.mock`
**🎮 mock 🎮**
Mock a user's message.

**Usage:** `{prefix}mock`
- Syntax Format: ```
f.mock```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).
- Syntax Format: ```
f.[modlogs|history|modlog]```
- Shortcut Aliases: `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.modpanel`
**🔨 modpanel 🔨**
Opens the moderator control panel.

**Usage:** `{prefix}modpanel` • `/modpanel`
- Syntax Format: ```
f.[modpanel|mod_panel]```
- Shortcut Aliases: `mod_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/modpanel`

#### `f.nsfw`
**🔞 Eğlence ve Araçlar 🔞**
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw`

#### `f.nsfw bdsm`
**🔞 Eğlence ve Araçlar 🔞**
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw bdsm`

#### `f.nsfw feet`
**🔞 Eğlence ve Araçlar 🔞**
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw feet`

#### `f.nsfw hentai`
**🔞 Eğlence ve Araçlar 🔞**
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw hentai`

#### `f.nsfw rule34`
**🔞 Eğlence ve Araçlar 🔞**
*No category description specified.*
- `f.nsfw`: 18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir
- Eğik çizgili kullanım: `/nsfw rule34`

#### `f.nuke`
**🔨 nuke 🔨**
Legacy prefix alias for `/kanal nuke` (same leaf body).
- Syntax Format: ```
f.nuke```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.oneripanel`
**💡 oneripanel 💡**
Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
- Syntax Format: ```
f.[oneripanel|suggestpanel]```
- Shortcut Aliases: `suggestpanel`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.owner`
**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner`

#### `f.owner ban`
**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner ban [target] [system] [action]`

#### `f.owner eco-give`
**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner eco-give [target] [amount]`

#### `f.owner eco-take`
**⚙️ Yönetim ve Ayarlar ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Kullanıcıyı botu kullanmaktan yasaklar (eski prefix yolu).
- `f.[botunban|unbanbot]`: Kullanıcının bot yasağını kaldırır (eski prefix yolu).
- `f.[ecoban|economyban]`: Kullanıcıyı ekonomi sisteminden yasaklar (eski prefix yolu).
- `f.[ecounban|economyunban]`: Kullanıcının ekonomi yasağını kaldırır (eski prefix yolu).
- `f.[givemoney|ecogive|mint]`: Bir kullanıcıya ekonomi bakiyesi ekler (eski prefix yolu).
- `f.owner`: Bot sahibi yonetim komutlari (eko bakiye, yasaklar).
- `f.sync`: Slash komutlarını bu sunucuya senkronize eder.
- `f.[takemoney|ecotake]`: Bir kullanıcıdan ekonomi bakiyesi düşer (eski prefix yolu).
- Eğik çizgili kullanım: `/owner eco-take [target] [amount]`

#### `f.owners`
**🔧 owners 🔧**
List the bot owners.

**Usage:** `{prefix}owners`
- Syntax Format: ```
f.owners```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Prefix (EN) panel-permission group; legacy `f.panel-yetki ...` kept as alias.

**Usage:** `{prefix}panel-permission add|remove|list ...`
- Base Group Signature: ```json
f.[panel-permission|panel-yetki]```
- Available Subcommands: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Shortcut Aliases: `panel-yetki`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.panel-permission add`
**🛡️ add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
- Syntax Format: ```
f.[add|ekle]```
- Shortcut Aliases: `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission list`
**🛡️ list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
- Syntax Format: ```
f.[list|listele]```
- Shortcut Aliases: `listele`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission remove`
**🛡️ remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.
- Syntax Format: ```
f.[remove|sil]```
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.pat`
**🎮 pat 🎮**
Pat someone.

**Usage:** `{prefix}pat`
- Syntax Format: ```
f.pat```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.pay`
**💰 pay 💰**
Sends money to another member.
- Syntax Format: ```
f.[pay|give]```
- Shortcut Aliases: `give`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/pay [kullanici] [miktar]`

#### `f.perk`
**💰 PERK 💰**
Manages purchased economy perks.
- Base Group Signature: ```json
f.perk```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/perk`

#### `f.perk color`
**💰 color 💰**
Changes the color of your top role.

Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
- Syntax Format: ```
f.color```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/perk color [renk]`

#### `f.perk title`
**💰 title 💰**
Customizes your balance title.

Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
- Syntax Format: ```
f.title```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/perk title [baslik]`

#### `f.ping`
**🔧 ping 🔧**
Check the bot's latency.

**Usage:** `{prefix}ping`
- Syntax Format: ```
f.ping```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ping`

#### `f.poke`
**🎮 poke 🎮**
Poke someone.

**Usage:** `{prefix}poke`
- Syntax Format: ```
f.poke```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.punch`
**🎮 punch 🎮**
Punch someone.

**Usage:** `{prefix}punch`
- Syntax Format: ```
f.punch```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.purge`
**🔨 purge 🔨**
Bulk-deletes messages in the channel.

**Usage:** `{prefix}purge [amount]` • `/purge amount:25`
- Syntax Format: ```
f.purge```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/purge [amount]`

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Base Group Signature: ```json
f.[rage|ragebait|rb]```
- Available Subcommands: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`

- Shortcut Aliases: `ragebait` `rb`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/rage`

#### `f.rage add`
**🎮 add 🎮**
Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
- Syntax Format: ```
f.[add|ver]```
- Shortcut Aliases: `ver`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage add <uye> [miktar]`

#### `f.rage list`
**🎮 list 🎮**
List the configured items.

**Usage:** `{prefix}list`
- Syntax Format: ```
f.list```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage list`

#### `f.rage remove`
**🎮 remove 🎮**
Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage remove <uye> <miktar>`

#### `f.rage set`
**🎮 set 🎮**
Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`
- Syntax Format: ```
f.set```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rage set <uye> <miktar>`

#### `f.rank`
**⭐ rank ⭐**
Shows a member's level card.

**Usage:** `{prefix}rank [@üye]` • `/rank [@üye]`
- Syntax Format: ```
f.rank```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rank [member]`

#### `f.roll`
**🎮 roll 🎮**
Roll a dice.

**Usage:** `{prefix}roll`
- Syntax Format: ```
f.[roll|dice]```
- Shortcut Aliases: `dice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/roll [yuz]`

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Set up the private voice room system.

Quick setup creates the category and hub channel; an existing voice channel can be configured too.

**Usage:** `{prefix}room-setup` • `/oda-kurulum`
- Syntax Format: ```
f.[room-setup|oda|oda-kurulum]```
- Shortcut Aliases: `oda` `oda-kurulum`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.rps`
**🎮 rps 🎮**
Play Rock Paper Scissors.

**Usage:** `{prefix}rps`
- Syntax Format: ```
f.rps```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/rps <secim>`

#### `f.say`
**🎮 say 🎮**
Make the bot say something.

**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`
- Syntax Format: ```
f.say```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/say <mesaj> [hedef]`

#### `f.ses`
**🔨 SES 🔨**
Voice group entry point: list sub-commands.

**Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
• `/ses mute user:@member reason:reason`
- Base Group Signature: ```json
f.ses```
- Available Subcommands: `ses deafen` - Bir üyeyi ses kanalında sağırlaştırır
`ses disconnect` - Bir üyeyi bulunduğu ses kanalından çıkarır
`ses move` - Bir üyeyi başka bir ses kanalına taşır
`ses mute` - Bir üyeyi ses kanalında susturur
`ses undeafen` - Bir üyenin ses kanalı sağırlaştırmasını kaldırır
`ses unmute` - Bir üyenin ses kanalı susturmasını kaldırır

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/ses`

#### `f.ses deafen`
**🔨 deafen 🔨**
Deafen a member in a voice channel.

**Usage:** `{prefix}ses deafen <@member> [reason]` • `/ses deafen user:@member reason:reason`
Legacy prefix `f.vdeafen` kept via prefix-only shim below.
- Syntax Format: ```
f.[deafen|vdeafen]```
- Shortcut Aliases: `vdeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses deafen <user> [reason]`

#### `f.ses disconnect`
**🔨 disconnect 🔨**
Disconnect a member from their voice channel.

**Usage:** `{prefix}ses disconnect <@member> [reason]` • `/ses disconnect user:@member reason:reason`
Legacy prefix `f.vdisconnect` kept via prefix-only shim below.
- Syntax Format: ```
f.[disconnect|vdisconnect]```
- Shortcut Aliases: `vdisconnect`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses disconnect <user> [reason]`

#### `f.ses move`
**🔨 move 🔨**
Move a member to another voice channel.

**Usage:** `{prefix}ses move <@member> <#voice-channel> [reason]` • `/ses move user:@member channel:voice reason:reason`
Legacy prefix `f.vmove` kept via prefix-only shim below.
- Syntax Format: ```
f.[move|vmove]```
- Shortcut Aliases: `vmove`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses move <user> <channel> [reason]`

#### `f.ses mute`
**🔨 mute 🔨**
Mute a member in a voice channel.

**Usage:** `{prefix}ses mute <@member> [reason]` • `/ses mute user:@member reason:reason`
Legacy prefix `f.vmute` kept via prefix-only shim below.
- Syntax Format: ```
f.[mute|vmute]```
- Shortcut Aliases: `vmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses mute <user> [reason]`

#### `f.ses undeafen`
**🔨 undeafen 🔨**
Undeafen a member in a voice channel.

**Usage:** `{prefix}ses undeafen <@member> [reason]` • `/ses undeafen user:@member reason:reason`
Legacy prefix `f.vundeafen` kept via prefix-only shim below.
- Syntax Format: ```
f.[undeafen|vundeafen]```
- Shortcut Aliases: `vundeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses undeafen <user> [reason]`

#### `f.ses unmute`
**🔨 unmute 🔨**
Unmute a member in a voice channel.

**Usage:** `{prefix}ses unmute <@member> [reason]` • `/ses unmute user:@member reason:reason`
Legacy prefix `f.vunmute` kept via prefix-only shim below.
- Syntax Format: ```
f.[unmute|vunmute]```
- Shortcut Aliases: `vunmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ses unmute <user> [reason]`

#### `f.setup`
**⚙️ SETUP ⚙️**
Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`
- Base Group Signature: ```json
f.setup```
- Available Subcommands: `setup sync-roles` - Kullanici rollerini veritabaniyla senkronize eder.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/setup`

#### `f.setup sync-roles`
**⚙️ sync-roles ⚙️**
Sync member roles with the database.

**Usage:** `{prefix}setup sync-roles` • `/setup sync-roles`
Legacy prefix `f.sync_roles` also works (prefix-only shim in Commands/role_sync.py).
- Syntax Format: ```
f.sync-roles```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/setup sync-roles`

#### `f.slap`
**🎮 slap 🎮**
Slap someone.

**Usage:** `{prefix}slap`
- Syntax Format: ```
f.slap```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.slowmode`
**🔨 slowmode 🔨**
Legacy prefix alias for `/kanal slowmode` (same leaf body).
- Syntax Format: ```
f.[slowmode|yavasmod|slow]```
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social```
- Available Subcommands: `social divorce` - Evliliğinizi sonlandırır.
`social marry` - Bir üyeye evlenme teklifi eder.
`social rob` - Başka bir üyeyi soymaya çalışır.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/social`

#### `f.social divorce`
**💰 divorce 💰**
Ends your marriage.
- Syntax Format: ```
f.divorce```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social divorce`

#### `f.social marry`
**💰 marry 💰**
Proposes marriage to a member.
- Syntax Format: ```
f.marry```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social marry [kullanici]`

#### `f.social rob`
**💰 rob 💰**
Attempts to rob another member.
- Syntax Format: ```
f.[rob|steal]```
- Shortcut Aliases: `steal`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/social rob [kullanici]`

#### `f.softban`
**🔨 softban 🔨**
Legacy prefix alias for `/ban softban` (same leaf body).
- Syntax Format: ```
f.softban```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.suggest`
**💡 SUGGEST 💡**
Submits a suggestion to the server (prefix) or opens the setup panel.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>`
- Base Group Signature: ```json
f.[suggest|oneri]```
- Available Subcommands: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest send` - Submits a new suggestion to the server.

- Shortcut Aliases: `oneri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/suggest`

#### `f.suggest approve`
**💡 approve 💡**
Approves a suggestion.

**Usage:** `{prefix}suggest approve <id> [reason]` • `/suggest approve suggestion_id:<id> reason:<note>`
- Syntax Format: ```
f.approve```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest approve [suggestion_id] [reason]`

#### `f.suggest channel`
**💡 channel 💡**
Sets the server's suggestion channel.

**Usage:** `{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`
- Syntax Format: ```
f.channel```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest channel [channel]`

#### `f.suggest consider`
**💡 consider 💡**
Takes a suggestion under consideration.

**Usage:** `{prefix}suggest consider <id> [reason]` • `/suggest consider suggestion_id:<id> reason:<note>`
- Syntax Format: ```
f.consider```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest consider [suggestion_id] [reason]`

#### `f.suggest deny`
**💡 deny 💡**
Rejects a suggestion.

**Usage:** `{prefix}suggest deny <id> [reason]` • `/suggest deny suggestion_id:<id> reason:<note>`
- Syntax Format: ```
f.deny```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest deny [suggestion_id] [reason]`

#### `f.suggest send`
**💡 send 💡**
Submits a new suggestion to the server.

**Usage:** `/suggest send metin:<your suggestion>` • `{prefix}suggest <your suggestion>` • `{prefix}suggest gonder <your suggestion>`
- Syntax Format: ```
f.[send|gonder]```
- Shortcut Aliases: `gonder`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/suggest send <metin>`

#### `f.sync`
**⚙️ sync ⚙️**
Syncs slash commands to this server.

**Usage:** `{prefix}sync` • `/sync`
- Syntax Format: ```
f.sync```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/sync`

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Sync member roles with the database (legacy prefix path).

**Usage:** `{prefix}sync_roles` • `/setup sync-roles`
- Syntax Format: ```
f.[sync_roles|rol_senkronize|rolesync]```
- Shortcut Aliases: `rol_senkronize` `rolesync`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Remove economy balance from a user (legacy prefix path).

**Usage:** `{prefix}takemoney <@user/ID/username> <amount>` • `/owner eco-take target:<user> amount:<amount>`
- Syntax Format: ```
f.[takemoney|ecotake]```
- Shortcut Aliases: `ecotake`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Base Group Signature: ```json
f.[ticket|bilet]```
- Available Subcommands: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Sunucu kurulum ve yonetim panelini acar.

- Shortcut Aliases: `bilet`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/ticket`

#### `f.ticket add`
**🎫 add 🎫**
Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket add [member]`

#### `f.ticket remove`
**🎫 remove 🎫**
Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket remove [member]`

#### `f.ticket setup`
**🎫 setup 🎫**
Sends the support panel to the current channel.

**Usage:** `{prefix}ticket setup` • `/ticket setup`
- Syntax Format: ```
f.setup```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/ticket setup`

#### `f.tickle`
**🎮 tickle 🎮**
Tickle someone.

**Usage:** `{prefix}tickle`
- Syntax Format: ```
f.tickle```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Timeout group entry point.

Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
working by delegating to the timeout leaf.

**Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
- Base Group Signature: ```json
f.timeout```
- Available Subcommands: `timeout timeout` - Bir üyeyi belirtilen süre boyunca susturur
`timeout untimeout` - Bir üyenin susturmasını (timeout) kaldırır

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/timeout`

#### `f.timeout timeout`
**🔨 timeout 🔨**
Timeout a member for the given duration.

**Usage:** `{prefix}timeout timeout <@member> <minutes> [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
Legacy prefix `f.timeout <@member> [minutes] [reason]` also works (group callback).
- Syntax Format: ```
f.timeout```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/timeout timeout [user] [minutes] [reason]`

#### `f.timeout untimeout`
**🔨 untimeout 🔨**
Remove a member's timeout.

**Usage:** `{prefix}timeout untimeout <@member> [reason]` • `/timeout untimeout user:@member reason:reason`
Legacy prefix `f.untimeout` kept via prefix-only shim below.
- Syntax Format: ```
f.untimeout```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/timeout untimeout [user] [reason]`

#### `f.trivia`
**🎮 trivia 🎮**
Play a trivia question.

**Usage:** `{prefix}trivia`
- Syntax Format: ```
f.trivia```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/trivia`

#### `f.tur`
**🧭 tur 🧭**
Button help tour for new members: pick a category, try an example.

**Usage:** `{prefix}tur` • `/tur`

Responses are visible only to you; a wrong button breaks nothing.
For the full list use `{prefix}help` or `/help`.
- Syntax Format: ```
f.[tur|yardim-panel|rehber|baslangic]```
- Shortcut Aliases: `yardim-panel` `rehber` `baslangic`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/tur`

#### `f.unban`
**🔨 unban 🔨**
Legacy prefix alias for `/ban unban` (same leaf body).
- Syntax Format: ```
f.unban```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.untimeout`
**🔨 untimeout 🔨**
Legacy prefix alias for `/timeout untimeout` (same leaf body).
- Syntax Format: ```
f.untimeout```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.userinfo`
**🔧 userinfo 🔧**
View detailed information about a user.

**Usage:** `{prefix}userinfo [@user]`
- Syntax Format: ```
f.[userinfo|ui|whois]```
- Shortcut Aliases: `ui` `whois`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/userinfo [uye]`

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).
- Syntax Format: ```
f.vdeafen```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).
- Syntax Format: ```
f.vdisconnect```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.vmove`
**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).
- Syntax Format: ```
f.vmove```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.vmute`
**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).
- Syntax Format: ```
f.vmute```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).
- Syntax Format: ```
f.vundeafen```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).
- Syntax Format: ```
f.vunmute```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.wallet`
**💰 WALLET 💰**
Shows wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal]```
- Available Subcommands: `wallet cooldowns` - Ekonomi bekleme sürelerinizi gösterir.
`wallet deposit` - Parayı cüzdandan bankaya yatırır.
`wallet leaderboard` - Sunucunun en zengin üyelerini listeler.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Parayı bankadan cüzdana çeker.

- Shortcut Aliases: `balance` `bal`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/wallet`

#### `f.wallet cooldowns`
**💰 cooldowns 💰**
Shows your economy cooldowns.
- Syntax Format: ```
f.[cooldowns|cd]```
- Shortcut Aliases: `cd`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet cooldowns`

#### `f.wallet deposit`
**💰 deposit 💰**
Deposits money from wallet to bank.
- Syntax Format: ```
f.[deposit|dep]```
- Shortcut Aliases: `dep`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet deposit [miktar]`

#### `f.wallet leaderboard`
**💰 leaderboard 💰**
Lists the richest members of the server.
- Syntax Format: ```
f.[leaderboard|lb|richest]```
- Shortcut Aliases: `lb` `richest`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet leaderboard`

#### `f.wallet profile`
**💰 profile 💰**
Shows your economy profile.
- Syntax Format: ```
f.[profile|prof]```
- Shortcut Aliases: `prof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet profile [kullanici]`

#### `f.wallet withdraw`
**💰 withdraw 💰**
Withdraws money from bank to wallet.
- Syntax Format: ```
f.[withdraw|with]```
- Shortcut Aliases: `with`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/wallet withdraw [miktar]`

#### `f.warn`
**🔨 warn 🔨**
Warn a user and record it in the database.

**Usage:** `{prefix}warn <@member> [reason]` • `/warn user:@member reason:reason`
- Syntax Format: ```
f.warn```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/warn <user> [reason]`

#### `f.warns`
**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- Syntax Format: ```
f.[warns|warnlist]```
- Shortcut Aliases: `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.wave`
**🎮 wave 🎮**
Wave at someone.

**Usage:** `{prefix}wave`
- Syntax Format: ```
f.wave```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`
- Syntax Format: ```
f.whitelistpanel```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.work`
**💰 work 💰**
Earns money by working.
- Syntax Format: ```
f.work```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/work`

#### `f.yeet`
**🎮 yeet 🎮**
Yeet someone.

**Usage:** `{prefix}yeet`
- Syntax Format: ```
f.yeet```
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Permission group entry point: list the sub-commands.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases.
- Base Group Signature: ```json
f.[yetki|permission]```
- Available Subcommands: `yetki komut-ac` - Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.
`yetki komut-kapat` - Belirtilen komutu sunucu genelinde kapatır.
`yetki liste` - Sunucunun moderasyon işlem geçmişini listeler
`yetki panel-ekle` - Belirli bir role veya üyeye web panel yetkisi tanımlar.
`yetki panel-liste` - Web panel yetkisi olan kişi ve rolleri listeler.
`yetki panel-sil` - Belirli bir rolün veya üyenin web panel yetkisini kaldırır.
`yetki rol-ekle` - Bir komutu kullanabilmesi için belirli bir role yetki verir
`yetki rol-kaldir` - Bir komutun yetkisini belirli bir rolden alır

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Eğik çizgili kullanım: `/yetki`

#### `f.yetki komut-ac`
**🛡️ komut-ac 🛡️**
Re-enable a command server-wide.

**Usage:** `{prefix}command-enable <komut>` • `/yetki komut-ac komut_adi:<komut>`
Legacy prefix `f.komut-ac` kept as alias (top-level shim below).
- Syntax Format: ```
f.[komut-ac|command-enable]```
- Shortcut Aliases: `command-enable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki komut-ac <komut_adi>`

#### `f.yetki komut-kapat`
**🛡️ komut-kapat 🛡️**
Disable a command server-wide.

**Usage:** `{prefix}command-disable <komut>` • `/yetki komut-kapat komut_adi:<komut>`
Legacy prefix `f.komut-kapat` kept as alias (top-level shim below).
- Syntax Format: ```
f.[komut-kapat|command-disable]```
- Shortcut Aliases: `command-disable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki komut-kapat <komut_adi>`

#### `f.yetki liste`
**🛡️ liste 🛡️**
List this server's custom command permissions.

**Usage:** `{prefix}permission list` • `/yetki liste`
Legacy prefix `f.yetki listele` kept as alias.
- Syntax Format: ```
f.[liste|list|listele]```
- Shortcut Aliases: `list` `listele`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki liste`

#### `f.yetki panel-ekle`
**🛡️ panel-ekle 🛡️**
Grant a role/member web-panel access.

**Usage:** `{prefix}panel-permission add <hedef> <read|write>` • `/yetki panel-ekle hedef:<hedef> seviye:<seviye>`
- Syntax Format: ```
f.panel-ekle```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-ekle <hedef> <seviye>`

#### `f.yetki panel-liste`
**🛡️ panel-liste 🛡️**
List web-panel permission holders.

**Usage:** `{prefix}panel-permission list` • `/yetki panel-liste`
- Syntax Format: ```
f.panel-liste```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-liste`

#### `f.yetki panel-sil`
**🛡️ panel-sil 🛡️**
Remove a role/member's web-panel access.

**Usage:** `{prefix}panel-permission remove <hedef>` • `/yetki panel-sil hedef:<hedef>`
- Syntax Format: ```
f.panel-sil```
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki panel-sil <hedef>`

#### `f.yetki rol-ekle`
**🛡️ rol-ekle 🛡️**
Grant a role permission to use a command.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy prefix `f.yetki ekle ...` kept as alias.
- Syntax Format: ```
f.[rol-ekle|add|ekle]```
- Shortcut Aliases: `add` `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki rol-ekle <komut_adi> <rol>`

#### `f.yetki rol-kaldir`
**🛡️ rol-kaldir 🛡️**
Remove a role's permission for a command.

**Usage:** `{prefix}permission remove <komut> <@rol>` • `/yetki rol-kaldir komut_adi:<komut> rol:<rol>`
Legacy prefix `f.yetki kaldir ...` kept as alias.
- Syntax Format: ```
f.[rol-kaldir|remove|kaldir]```
- Shortcut Aliases: `remove` `kaldir`
*Parameters Notation: <required_argument> | [optional_argument]*
- Eğik çizgili kullanım: `/yetki rol-kaldir <komut_adi> <rol>`

### Eğik çizgi grupları (önek karşılığı başka adla olabilir)
- `/bot` — Bot bilgisi: hakkında ve sahiplerini listeleme
- `/bot about` — Botun sürüm, gecikme ve sistem kullanım bilgilerini gösterir
- `/bot owners` — Botun sahiplerini listeler
- `/etkilesim` — Sosyal etkileşim eylemleri: tokat, sarılma, dans ve benzeri
- `/etkilesim bite [uye]` — Bir üyeyi şakayla ısırır
- `/etkilesim blush [uye]` — Kızarır (isteğe bağlı olarak bir üye yüzünden)
- `/etkilesim boop [uye]` — Bir üyenin burnuna şakayla dokunur
- `/etkilesim cry [uye]` — Ağlar (isteğe bağlı olarak bir üye yüzünden)
- `/etkilesim cuddle [uye]` — Bir üyeyle kucaklaşır
- `/etkilesim dance [uye]` — Dans eder (isteğe bağlı olarak bir üyeyle)
- `/etkilesim highfive [uye]` — Bir üyeyle çak bir beşlik yapar
- `/etkilesim hug [uye]` — Bir üyeye sarılır
- `/etkilesim kiss [uye]` — Bir üyeyi öper
- `/etkilesim laugh [uye]` — Kahkaha atar (isteğe bağlı olarak bir üyeye)
- `/etkilesim lick [uye]` — Bir üyeyi şakayla yalar
- `/etkilesim pat [uye]` — Bir üyenin kafasını okşar
- `/etkilesim poke [uye]` — Bir üyeyi şakayla dürtükler
- `/etkilesim punch [uye]` — Bir üyeye şakayla yumruk atar
- `/etkilesim slap [uye] [sebep]` — Bir üyeye şakayla tokat atar
- `/etkilesim tickle [uye]` — Bir üyeyi şakayla gıdıklar
- `/etkilesim wave [uye]` — Bir üyeye el sallar
- `/etkilesim yeet [uye]` — Bir üyeyi şakayla uzaya fırlatır
- `/oda-kurulum` — Özel ses odası sistemini kurar.
- `/olcu` — Şaka ölçüm komutları: gay, otizm, IQ ve aşk oranı ölçer
- `/olcu howaustic [uye]` — Bir kişinin otizm oranını şakayla ölçer
- `/olcu howgay [uye]` — Bir kişinin eşcinsellik oranını şakayla ölçer
- `/olcu iq [uye]` — Bir kişinin IQ değerini günlük olarak şakayla ölçer
- `/olcu love <uye> [uye2]` — İki kişi arasındaki aşk oranını ölçer
- `/profil` — Profil görselleri: avatar ve banner resmi
- `/profil avatar [uye]` — Bir kullanıcının avatarını gösterir
- `/profil banner [uye]` — Bir kullanıcının profil banner görselini gösterir
- `/rastgele` — Rastgele içerik komutları: şaka, ilginç bilgi ve alay yazısı
- `/rastgele fact` — Rastgele ilginç bir bilgi gönderir
- `/rastgele joke` — Rastgele bir şaka getirir
- `/rastgele mock <mesaj>` — Yazdığın metni alaycı büyük-küçük harfe çevirir


## 4. Panel girişleri

### Moderasyon paneli girişi
**🛡️ Moderatör Kontrol Paneli**
Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler onay aşamasından geçer.
- Üye İşlemleri: Kick • Ban • Softban • Mute/Unmute • Unban
- Kanal İşlemleri: Purge • Nuke • Lock/Unlock • Slowmode
*Kumiho • /modpanel*
**Kontroller:**
- 👢 Kick
- 🔨 Ban
- 🧹 Softban
- ⏱️ Mute/Unmute
- ✅ Unban
- 🧹 Purge
- ☢️ Nuke
- 🔒 Lock / Unlock
- ⏳ Slowmode

### Sunucu kurulum ana menüsü
**⚙️ Kumiho Sistem Kurulum Menüsü**
Lütfen aşağıdaki menüden yapılandırmak istediğiniz sistemi seçin.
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
  - 🌐 Dil / Language — Sunucu varsayılan dili / Server default language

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
**Ticket Menüsü Gönder** butonuna tıklayarak kullanıcıların destek talebi açabileceği paneli mevcut kanala gönderebilirsiniz.

Kategori, yetkili rolleri ve log kanalı **Web Dashboard** üzerinden yapılandırılır.
- Kurulum Paneli: `/ticket` • `f.ticket`
- Destek Paneli Gönder: `/ticket setup` • `f.ticket setup`
- Bilete Üye Ekle / Çıkar: `/ticket add|remove`
*Kumiho • Destek ve İletişim*
**Kontroller:**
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
Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: `ban_members`.
Doğru kullanım için `f.help ban` yazabilirsiniz.
**Kontroller:**
- ❓ Yardım

### Özel rol gerekirken
**❌ Yetki reddedildi**
Bu komutu kullanmak için Web Panel üzerinden atanan özel role sahip değilsiniz.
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
Bu komutu tekrar kullanabilmek için ****37 saniye**** beklemelisiniz.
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
**🌐 Dilin / Your language**
Şu an: **Türkçe** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**

Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours.
**Kontroller:**
- Türkçe ✅ [disabled]
- English
- Sıfırla / Reset

### Kişisel dil paneli (yönetici gözünden)
**🌐 Dilin / Your language**
Şu an: **Türkçe** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**

Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours.
**Kontroller:**
- Türkçe ✅ [disabled]
- English
- Sıfırla / Reset
- Sunucu: Türkçe
- Sunucu: English ✅ [disabled]

Seçimden sonra tur, seçilen dilde açılır (bkz. bölüm 2).
