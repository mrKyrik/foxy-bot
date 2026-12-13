# P2 — Server Owner simulation report

I'm P2: I just set up the server, I'm not a technical person, and I'm looking at it from the desktop.
I only had the texts the bot shows to users in front of me. I didn't open source code,
and I'm not writing as if I had seen something I didn't see in the snapshot. Where I got stuck,
if I guessed, I marked that clearly.

My general starting assumption (for all tasks): The bot is on my server, and I'm looking at it
for the first time as the server owner. The start of the texts says this:

> "Aşağıdaki sayfalar sunucu kurucusu gözünden render edildi; komut listesinde
> herkesin görebileceği tüm komutlar yer alır."

## P2-1 Setting up my server with the bot

- **Starting-state assumption:** The bot is on the server; I have never done the setup.
- **My step-by-step trace:**
  1. I looked at the help menu. The heading "**❓ Interactive Help Center ❓**" and
     underneath "*Welcome! Use the selection box menu below to seamlessly flip
     through available toolsets and modules.*" is written. I thought I had selected Turkish,
     but the first screen was in English; I still chose the
     "⚙️ Yönetim ve Ayarlar — 19 commands in Yönetim ve Ayarlar" line from the menu
     because I thought setup was related to settings.
  2. On page 3 I saw this: "`f.setup`: Sunucu kurulum ve yonetim panelini
     acar." I selected it. On the command page it also says "**Usage:** `{prefix}setup` •
     `/setup`".
  3. I reached the panel entry: "**⚙️ Kumiho Sistem Kurulum Menüsü**" and
     "*Lütfen aşağıdaki menüden yapılandırmak istediğiniz sistemi seçin.*"
     In the menu, under "🛠️ Bir Sistem Seçin..." there are ten systems: Log, Ticket,
     Custom Voice Rooms, Level, Application, Suggestion, Automoderation, Forum, Giveaway,
     Language.
- **Where I got stuck:** I got stuck here, because the text says "*yapılandırmak istediğiniz
  sistemi seçin*" but it never shows me in what order, in how many steps I will proceed,
  which step I am on, and in the end a message saying "*kurulum bitti*". In the texts in front of me
  there are no sub-panels, no "next/finish" steps
  and no closing message. My guess was: I will go through each system one by one.
  But I could not see a final screen where I could say
  "I finished everything, my server is set up".
- **Result: Partial.** Criterion (P2-1 success criterion): "Kurulumu başlatan yüzeye
  ulaştı, akıştaki soru/adımları cevapladı ve kurulumun bittiğini söyleyen
  kapanış mesajını gördü." I reached the starting surface; from the text I cannot say that I
  answered the steps and saw the closing.
- **Improvement I want:** The desired flow in the setup main menu:
  "**⚙️ Sunucu Kurulumu — Adım 1/3: Önce kayıtların gideceği kanalı seçin.**
  [Kanal seç] [Sonraki adım] ... **✅ Kurulum tamamlandı.** Log kanalı:
  #mod-log · Karşılama: açık · Sonra değiştirmek istersen **/setup** ile
  bu menüye geri dönebilirsin."

## P2-2 A log channel for seeing who joins and leaves and deleted messages

- **Starting-state assumption:** I am in the setup main menu; the log channel
  has never been set.
- **My step-by-step trace:**
  1. In the setup menu I saw the "📝 Log Sistemi — Log kanalları ve şalter ayarları"
     line; I selected it. In the help list there was also a line describing the same job:
     "`f.log`: Log sistemi kurulum panelini açar."
  2. When I looked at the command page I saw two different descriptions. One is in English:
     "*Safely performs the log operation. Usage: `f.log`*". Underneath, most of the
     sub-options say "*No description.*". **I proceeded by guessing:**
     I selected the only described line among the undescribed ones:
     "`log set` - Sets the channel for a log type. Usage:
     `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket,
     mod, basvuru, davet, sunucu, rol)".
  3. Because my task was "who joins and leaves and what happens if a message is deleted", I tried
     to match from the text which type to choose: for message deletion
     "mesaj", for coming and going whether "sunucu" or "davet", I was not sure.
- **Where I got stuck:**
  - I got stuck here: "*Safely performs the log operation*" what does that mean,
    I could not understand from here; moreover most options say "*No description.*".
  - I got stuck here: in the "*types: mesaj, ses, uyari, ticket, mod, basvuru, davet,
    sunucu, rol*" list, which word I will write
    for "who joined/left" is not clear. For the wanted behaviour I would expect the plain equivalent for each type
    ("server join/leave", "deleted messages").
  - I got stuck here: In the ticket panel it says "*Kategori, yetkili rolleri ve log
    kanalı **Web Dashboard** üzerinden yapılandırılır.*". So for the log,
    in one place this panel, in another place the web side — which one I should go to
    I did not know.
  - After choosing the channel, a confirmation text saying "kaydedildi"
    I could not see in the texts in front of me.
- **Result: Partial.** Criterion (P2-2 success criterion): "Log/günlük ayarının olduğu
  yüzeye ulaştı, bir kanal seçti ve ayarın kaydedildiğini gösteren onayı
  gördü." I reached the surface and the channel-selection syntax; I did not see a text I could quote
  for the saved confirmation, so for the last part of the criterion
  I cannot say "done".
- **Improvement I want:** The plain name and result of the option should be like this:
  "**📝 Günlük kanalı — Sunucuya giriş/çıkışlar, silinen mesajlar ve
  moderasyon işlemleri buraya yazılır.** [Kanal seç: #mod-log] **✅ Kaydedildi.**
  Giriş/çıkış ve silinen mesaj kayıtları artık #mod-log kanalına gidecek."
  Whether I need to write the single channel separately for each type should also be written
  in one sentence on this screen.

## P2-3 If someone breaks the rules, where do I intervene through the bot

- **Starting-state assumption:** I will not punish anyone, I just
  want to learn where the panel is and what is in it.
- **My step-by-step trace:**
  1. From the help menu I selected the "🔨 Moderasyon — 27 commands in Moderasyon"
     category. On page 2 I saw this: "`f.[modpanel|mod_panel]`:
     Butonlu moderatör kontrol panelini açar". On the tour screen it also says "`f.modpanel`:
     Butonlu moderasyon paneli (yetki gerekir)." I understood that the panel
     would open from here.
  2. I reached the panel entry: "**🛡️ Moderatör Kontrol Paneli**" and "*Lütfen
     yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler
     onay aşamasından geçer.*" The buttons: "👢 Kick", "🔨 Ban", "🧹 Softban",
     "⏱️ Mute/Unmute", "✅ Unban", "🧹 Purge", "☢️ Nuke", "🔒 Lock / Unlock",
     "⏳ Slowmode". Underneath it also says "*Kumiho • /modpanel*".
- **Where I got stuck:** I got stuck here: In the panel text "Üye İşlemleri: Kick •
  Ban • Softban • Mute/Unmute • Unban" are listed; I could not see a warn button.
  Elsewhere in the bot there is a "`f.warn`: Bir üyeye uyarı verir ve
  veritabanına kaydeder" line, but whether warn is in the panel
  I could not understand from the panel text. Since my task was only to learn where it is, I
  was able to proceed.
- **Result: Completed.** Criterion (P2-3 success criterion): "Moderasyon panelinin
  girişine ulaştı ve panel açıldığında görünen eylem seçeneklerini
  (uyarma, susturma vb.) listelebildi." I reached the panel entry and above
  I was able to list the button list one by one; I also saw mute. The warn
  button not being in the panel remains as a separate shortcoming.
- **Improvement I want:** Warn should also be put at the head of the member actions in the panel:
  "Üye İşlemleri: **⚠️ Uyar** • Kick • Ban • Softban • …" and
  at the very top of the panel "*Kimi, neden cezalandırıyorsan burada seç; yıkıcı
  işlemler önce onayını ister.*" should be written.

## P2-4 A welcome message for a newcomer to the server, written by me

- **Starting-state assumption:** For someone new to my server I want a welcome text
  that I will write myself.
- **My step-by-step trace:**
  1. First I looked at the setup menu. In the menu there are Log, Ticket, Custom Voice Rooms,
     Level, Application, Suggestion, Automoderation, Forum, Giveaway and Language;
     there is no line saying welcome.
  2. Then I searched the help lists for "karşılama". The only thing I found was the bot's
     own ready-made message: "**🎉 Example Community sunucusuna hoş geldin,
     alex!**" and "*Ben **Kumiho** 🤖 Topluluğu yönetmek, eğlenmek ve seviye
     atlamak için buradayım.*" This is the bot's own tour message; it is not a text
     I wrote.
  3. In one place I saw the "*[iç ayrıntı gizlendi] — **Yeni üye karşılama olayları.**"*
     line but at the start of the line there is no command/panel name; it says the
     inside is hidden. **I could not proceed by guessing**, because which button or
     command to press is not in the text.
- **Where I got stuck:** I got stuck here: The text says "*Yeni üye karşılama olayları*"
  but there is no line showing where I would set this, where I would write the text, and which
  channel it would go to. When I saw the ready-made welcome message I thought
  "would it be enough if I also wrote such a message to the channel?" but I could not see a text confirming this.
- **Result: Failed.** Criterion (P2-4 success criterion): "Karşılama/hoş geldin
  ayarına ulaştı, bir metin yazdı ve kaydettiğini gösteren onayı gördü."
  I could not reach the settings surface, and I never saw the text-writing and confirmation steps.
- **Improvement I want:** A line should be added to the setup menu:
  "💬 Karşılama Mesajı — Yeni üyeye gidecek karşılama metni ve kanalı".
  And when opened: "**Sunucuya yeni gelen üyeye şu mesaj gidecek:** [metin alanı:
  Hoş geldin! Kuralları #kurallar kanalından okuyabilirsin.] **Gideceği
  kanal:** #genel [Değiştir] **✅ Kaydedildi.** Yeni üye katıldığında bu
  mesaj gönderilecek."

## P2-5 Making a friend who will help with management responsible

- **Starting-state assumption:** My friend is in the server as a member; I want to give them
  a responsibility where they can help with management; saving
  is not required in this task.
- **My step-by-step trace:**
  1. From the help menu I opened the "🛡️ Yetkilendirme — 5 commands in Yetkilendirme"
     category. In the list I saw "`f.[yetki|permission]`: Komut ve panel
     yetkilerini yönetin" and "`f.[panel-permission|panel-yetki]`: Web paneli
     erişim yetkilerini yönetin" lines.
  2. On the detail page I read the sub-options: "`yetki rol-ekle` - Bir komutu
     kullanabilmesi için belirli bir role yetki verir" and its usage
     "`/yetki rol-ekle komut_adi:<komut> rol:<rol>`". Also "`yetki
     panel-ekle` - Belirli bir role veya üyeye web panel yetkisi tanımlar"
     and its usage "`/yetki panel-ekle hedef:<hedef> seviye:<seviye>`" are there.
  3. **I proceeded by guessing:** When I said "make him responsible", what came to mind was
     general assistant-admin; but the text shows two separate paths.
     I did not know whether to choose per-command role permission or web panel permission.
     Assuming I had reached the role-selection step, what I will say is:
     "Moderatör" role.
- **Where I got stuck:** I got stuck here: The text says "*Bir komutu kullanabilmesi için
  belirli bir role yetki verir*"; that is, permission is given per command.
  I could not find a ready-made choice like "responsible/helper" where I could give my friend all of management at once.
  Which is the right path I could not understand from the text.
- **Result: Partial.** Criterion (P2-5 success criterion): "Yetki/rol atama yüzeyine
  ulaştı, bir rol veya üye seçimi adımına geldi ve ne seçtiğini söyledi
  (kaydetme şart değil)." I reached the permission surfaces and inferred the role-selection step
  from the syntax in the text; but I chose the general "making-responsible" path
  by guessing, so I cannot say complete.
- **Improvement I want:** A plain choice should be put at the head of the permission screen:
  "**Arkadaşın bu sunucuda ne yapacak?** ○ Moderasyona yardım edecek
  (uyarma, mesaj silme) ○ Sadece web panelini kullanacak [Üye seç] **✅
  Kaydedildi.** Moderatör rolü artık uyarma ve mesaj silme yetkisine sahip."

## P2-6 Is the bot currently working, how do I tell if it is not working

- **Starting-state assumption:** The bot is on the server; I have not queried its status.
- **My step-by-step trace:**
  1. In the general step in the tour I saw this: "*Botun durumu ve kendi profilin
     hakkında güvenli bilgiler. - `/ping`: Botun yanıt gecikmesi — zararsız,
     hemen dene. - `/about`: Botun sürümü ve çalışma durumu.*"
  2. The same ones are also in the help list: "`f.[about|botinfo|stats]`: Botun
     sürüm, gecikme ve sistem kullanım bilgilerini gösterir" and
     "`f.ping`: Botun yanıt gecikmesini ölçer."
  3. In the "Örnekle Dene" preview in the tour I saw the status line:
     "- Durum: 🟢 Çevrimiçi".
- **Where I got stuck:** I got stuck a little here: In the same preview, in the top line
  "- 🏓 Bot gecikmesi (canlı): `ölçülemiyor`" is written. If the bot is online,
  why the latency cannot be measured, I did not understand; still, because the status line was clear,
  I was able to give my answer.
- **Result: Completed.** Criterion (P2-6 success criterion): "Durum/bilgi/sağlık
  yüzeyine ulaştı ve botun çalışır durumda olduğunu söyleyen metni
  alıntılayabildi." My quote: "Durum: 🟢 Çevrimiçi". Also
  I found the information that the path showing the working status is `/about`.
- **Improvement I want:** Since this information exists, it should always be visible in a single sentence on a single screen: "**🤖 Kumiho çalışıyor.** Durum: 🟢 Çevrimiçi · Son
  yanıt: 42 ms · Çalışmıyorsa bu ekranda **🔴 Çevrimdışı** görürsün."
  Intermediate lines like "Ölçülemiyor" weaken this trust.

## P2-7 I changed a setting; did I save it or not, how do I tell

- **Starting-state assumption:** I changed a setting (e.g. the log channel);
  whether I saved it, I am not sure.
- **My step-by-step trace:**
  1. In all the texts in front of me I searched for a confirmation saying "kaydedildi". The only
     "Kaydet" line I found was in the ticket panel: "- 💾 Kaydet [disabled]" —
     that is, it was disabled and belonged to another system.
  2. Among my findings, the only text that looked like a confirmation was the
     sending of the ticket panel: "**✅ Destek Paneli Gönderildi**" and "*Panel <#2002>
     kanalına gönderildi. Kullanıcılar artık buton üzerinden bilet
     açabilir.*" This is not a confirmation of the setting I changed; it is the result of
     another job.
  3. In the texts of the places I had just used, like the log setting, there was
     no line saying what I would see after the change. **By guessing:**
     I thought "something will appear when I press the Save button" but what would come out
     I cannot say from the text.
- **Where I got stuck:** I got stuck here: The texts show the "*Kaydet*" button once
  and in its disabled state; a feedback text saying "*kaydedildi*" and saying what was saved
  I did not see. So after changing and saving a setting,
  other than looking again and again asking "did it work or not"
  I have no way left.
- **Result: Failed.** Criterion (P2-7 success criterion): "Bir ayarı değiştirip
  kaydetti ve geri bildirim metninden (kaydedildi/onaylandı vb.)
  değişikliğin işlendiğini doğruladı." In the snapshot I never came across the text of this feedback;
  I cannot verify.
- **Improvement I want:** Every save should end with the same sentence pattern and
  the summary of the save should stay on screen: "**✅ Kaydedildi.** Günlük kanalı artık
  #mod-log. [Ayarı görüntüle] [Geri al] — kaydetmezsen eski ayar geçerli,
  kaybetme korkusu yaşamazsın." Above the button there should also be a "Kaydedilmedi — değişiklik
  bekliyor" warning.

## Common points where I got stuck overall

- **Screens that do not say it is finished:** On the setup and log side I could not see a "tamamlandı /
  kaydedildi" text (P2-1, P2-2, P2-7). For me the most important
  sentence is the sentence saying the job is finished; it is not there.
- **Headings left in English:** The help opening, the log/group descriptions and
  many option explanations came in English or in the "*No description.*" state
  (e.g. "*Welcome! Use the selection box menu below…*", "*Safely
  performs the log operation.*"). As a server owner, from the first screen
  I sometimes found the sentence that would come to my help by guessing.
- **Invisible lines:** "*[iç ayrıntı gizlendi]*" lines hide the name of some places
  (e.g. welcome). In such places the path closes completely
  (P2-4).
- **Texts that show two paths but do not make me choose:** In permission and log settings
  there are two separate doors (command/panel, in-bot/web side); which one is right for my
  job the text does not say (P2-2, P2-5).

## Summary table

| Task | Result | Shortest reason |
|---|---|---|
| P2-1 Setup | Partial | I reached the main menu; there are no steps and no closing message |
| P2-2 Log channel | Partial | I found the syntax I chose; there is no type selection and no confirmation text |
| P2-3 Moderation panel | Completed | I listed the panel entry and buttons from the text |
| P2-4 Welcome message | Failed | The settings surface is not in the texts in front of me |
| P2-5 Permission for a helper | Partial | The surfaces exist but the "making-responsible" path requires guessing |
| P2-6 Is the bot working | Completed | I was able to quote the "Durum: 🟢 Çevrimiçi" line |
| P2-7 Was it saved | Failed | "Kaydedildi" feedback is not in the texts |
