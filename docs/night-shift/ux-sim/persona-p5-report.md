# P5 Persona Report — Event Manager (TR, power user)

I am P5: an event manager who sets up giveaways, private voice rooms, forms, and level rewards.
I don't read the steps one by one; I scan them. Throughout this report I looked at only two things:
`SURFACE-tr.md` (the texts of the bot surface visible to me) and my tasks (the P5 section of `PERSONAS.md`).
I looked at nothing else; I quoted all the texts I saw.

## My shared starting assumptions

- I am in a Turkish server. The example server is described as follows: "Örnek sunucu: kanallar #genel, #duyurular, #mod-log; roller Kurucu, Moderatör, Üye."
- As an event manager, I have permission to write commands; I know slash commands and I proceed by scanning the help.
- For the giveaway I assume the #duyurular channel, and for suggestions a #öneriler channel. These are my assumptions; the bot does not say them.
- An important note: There are no execution results at all in the texts in front of me. I searched the whole snapshot for confirmation and result texts such as "başlatıldı / oluşturuldu / kaydedildi / kazanan" and did not find them. So even where I could start a task with the correct command, I cannot verify from the text the "let me see it is finished" part. My scores reflect this; in real use everything may work smoothly, but I cannot say that from the texts I have.

Scoring: Completed = 2, Partial = 1, Failed = 0 (RUBRIC). My total is at the end of the text.

---

## P5-1 Starting a giveaway

**My task:** "Hafta sonu için bir çekiliş başlatmak istiyorum; ödülü ve süresini de belirlemek istiyorum."

**Starting-state assumption:** I am in the #duyurular channel and want to start the giveaway from there.

**My step-by-step trace:**

1. I opened the help menu and looked at the categories. On opening, the categories are ordered as follows: "🎉 Genel Araçlar — 11 commands in Genel Araçlar." I saw that the giveaway is in general tools, not in forms.
2. On the General Tools page I selected this line: "`f.[giveawaypanel|cekilispanel]`: Çekiliş başlatma panelini açar (buton -> form -> onay)." My reason for selecting it: the "buton -> form -> onay" flow says that, as I want, a form will open in front of me.
3. **I got stuck here:** Even if I opened the panel, I don't know from the text what its inside would look like. The panel's inner screen, which fields would come in which order, and the labels for the prize and duration fields are not in the texts I have. I returned to the help's detail page.
4. In the detail I saw the direct path: "`giveaway start` - Starts a giveaway in the current channel." and "`{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>`". Because the duration and prize fields are written explicitly here, I used this path; I also saw that I could add a winner count if I wanted: "`/giveaway start [duration] [prize] [winners_count]`".
5. I wrote the command with prize and duration. There is no confirmation text saying the giveaway started, and no example of the resulting giveaway message, in the texts; I could not verify the "did it start" part.

**Result — Partial (1/2):**
Task record: Steps: 4 (optimal: 2) — deviation: 2 | Wrong path: 1 (the panel path; I went back because its inside was not visible) | Zero-information: Partially — the panel's inside and the completion confirmation are not in the texts, but the direct command's fields are written explicitly.

**My sticking points:**

- "Burada takıldım: panelin içini göremiyorum, çünkü metin yalnız 'buton -> form -> onay' diyor ama hangi alanda ödülü, hangi alanda süreyi ne yazacağımı söylemiyor."
- "Burada takıldım: komutu yazdım ama çekilişin başladığını söyleyen bir yazı göremiyorum; metinlerde böyle bir onay yok."

**My improvement suggestion:** If the panel path remains, the form field labels should be visible in help: "Ödül: (örn. 1 ay Nitro) — Süre: (örn. 2 gün, 5 saat) — Kazanan sayısı:". When the command runs, I would also expect a text like this: "🎉 Çekiliş başlatıldı! Ödül: ..., bitiş: ... Katılmak için mesajdaki 🎉 emojisine dokun." If an example of the giveaway message itself were also in help, I would know what would be created.

---

## P5-2 Setting up private voice rooms

**My task:** "Herkesin girip kendine özel ses odası kurabildiği kalıcı özel ses odası düzenini kurmak istiyorum."

**Starting-state assumption:** There is not yet a private voice room setup on the server; I want a hub channel that members can enter to open their own room.

**My step-by-step trace:**

1. I wrote the command whose usage line I saw directly: "`{prefix}room-setup` • `/oda-kurulum`". My reason for selecting it: there is a single command in help's "Özel Ses Odaları" category: "`f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system." Also, in the tour text the same command appears as "— Özel ses odası sistemini kurar".
2. The detail explanation is in English: "Quick setup creates the category and hub channel; an existing voice channel can be configured too." From this I understand the "quick setup creates a category and a hub channel" part, but what I should do next, which button I should press, and whether I need to select a channel are not in the text.
3. **I got stuck here:** I cannot distinguish whether I am doing a setup or connecting an existing voice channel to this setup. The "an existing voice channel can be configured too" sentence says there is a second path, but it does not say which one to choose when.
4. I also saw the same job in the setup main menu: "🎙️ Özel Ses Odaları — Kullanıcı ses odası oluşturma sistemi". So setup has more than one door; the text does not distinguish which door is the right one for the permanent setup.
5. There is no completion confirmation in the texts. I did not see a text saying the setup was created.

**Result — Partial (1/2):**
Task record: Steps: 1 (optimal: 1) — deviation: 0 | Wrong path: 0 | Zero-information: Partially — the command and the "quick setup" idea are there, but the steps, channel selection, and completion confirmation are not.

**My sticking points:**

- "Burada takıldım: açıklama İngilizce ve neyin ne zaman seçileceğini söylemiyor; 'hızlı kurulum' mu yapmalıyım, yoksa bir ses kanalını mı seçmeliyim bilemiyorum."
- "Burada takıldım: kurulumun bittiğini söyleyen bir yazı görmeyi beklerdim, metinlerde yok."

**My improvement suggestion:** I expect a Turkish, single-sentence explanation: "Hızlı kurulum: bir kategori ve '🎙️ oda kur' kanalı açılır. Üye bu kanala girince kendine özel bir oda oluşur; işi bitince oda kapanır." At completion too: "✅ Özel ses odaları hazır! Üyeler <#oda-kur> kanalına girerek kendi odalarını açabilir." When to use the path for connecting an existing channel should also be written in one sentence.

---

## P5-3 Creating a form

**My task:** "Üyelerin dolduracağı bir başvuru/katılım formu oluşturmak istiyorum; içine en az bir soru eklemek istiyorum."

**Starting-state assumption:** I want a participation form for the weekend event; my questions are ready.

**My step-by-step trace:**

1. In help I selected the "📝 Başvuru ve Formlar — 5 commands in Başvuru ve Formlar" category.
2. I selected the first line: "`f.[form|basvuru|app]`: Opens the form system setup panel." Reason: I am looking for the setup panel.
3. **I got stuck here:** In the panel's entry texts there are the "Formu Doldur", "Onayla", "Reddet" buttons, but I don't see a button saying "form oluştur" or "soru ekle". From the panel door, it doesn't seem possible to open a new form.
4. I looked at the form's detail and came across two contradictory texts. In the group list: "`form olustur` - Sunucuda yeni bir metin kanalı oluşturur". In its detail, however: "**📝 olustur 📝** Creates a new custom form." One says "metin kanalı oluşturur", the other says "yeni özel form oluşturur".
5. I used the usage line in the detail: "`/form olustur form_id:<id> baslik:<title> form_turu:<type> soru_1:<question>`" and the ordering: "`/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`".
6. **I got stuck here:** It is not clear what I should write in "form_id" (a short name or a number?), and what values "form_turu" can take is not in the text. I wrote my question into the Soru_1 field; I saw I could also add a second question, but there is no feedback text confirming that I added it.
7. There is no closing text in the texts saying I finished the form. How the form will be presented to members (to which channel, with which message) is also not written step by step; there is only a line such as "Posts the form trigger message to the channel".

**Result — Partial (1/2):**
Task record: Steps: 4 (optimal: 2) — deviation: 2 | Wrong path: 1 (the setup panel door; I went back because no create button was visible) | Zero-information: Partially — the command syntax and question field are there, but the form name format, form type options, and completion confirmation are not.

**My sticking points:**

- "Burada takıldım: aynı komut bir yerde 'metin kanalı oluşturur', öbür yerde 'özel form oluşturur' yazıyor; hangisine inanacağımı bilemedim."
- "Burada takıldım: form_id ve form_turu alanlarını neyle dolduracağım yazmıyor."
- "Burada takıldım: soruyu yazdım ama kaydedildiğini gösteren bir yazı görmedim; iki kere yazmak isteyebilirim."

**My improvement suggestion:** The contradictory line must be corrected. In help I would expect it to be written as follows: "form_id: formun kısa adı (örn. etkinlik-basvuru) — form_turu: başvuru / katılım / öneri — soru_1: ilk soru." I expect feedback such as "✔ Soru eklendi: 'Kaç kişi geleceksiniz?'" as each question is added, and at the very end a closing such as "Form hazır. Üyelerin görmesi için /form mesaj <form adı> komutuyla mesajı kanala gönderin.".

---

## P5-4 Setting a level reward role

**My task:** "Belirli bir seviyeye ulaşan üyeye ödül olarak bir rol verilmesini ayarlamak istiyorum."

**Starting-state assumption:** I want to attach a reward role such as Gift Role to level 5.

**My step-by-step trace:**

1. I saw two doors. In the setup main menu: "📈 Seviye Sistemi — XP ve rol ödül sistemi". On help's Development and Economy page too: "`f.level`: Open the setup panel for admins; the member rank panel for regular members." I understood that the role-reward job is on the level side.
2. In the detail of the level group I saw the line: "`level reward_add` - Defines a role reward for a level." My reason for selecting it: it says exactly the job I want.
3. I used the usage line: "`{prefix}level reward_add <seviye> <@rol>` • `/level reward_add seviye:<seviye> rol:<@rol>`". The level and role fields are written explicitly.
4. **I got stuck here:** The subcommand name is in English ("reward_add", "Defines a role reward for a level") but the field names are in Turkish ("seviye", "rol"). Seeing both on the same line made me hesitate over whether I was writing the command correctly.
5. In the role list I looked for a warning about whether the bot can give that role; I saw no such text in the texts. What happens if the bot's role is below my roles is not written.
6. There is no confirmation text in the texts showing that the record was taken.

**Result — Partial (1/2):**
Task record: Steps: 2 (optimal: 2) — deviation: 0 | Wrong path: 0 | Zero-information: Partially — the command and fields are clear, but the confirmation text and role warning are not there.

**My sticking points:**

- "Burada takıldım: komut adı İngilizce, alan adları Türkçe; doğru mu yazıyorum emin olamadım."
- "Burada takıldım: seçtiğim rol botun verebileceği bir rol mü, metinde bir uyarı ya da bilgi görmeyi beklerdim."
- "Burada takıldım: kaydın alındığını gösteren bir yazı görmedim."

**My improvement suggestion:** When the command runs I would expect a confirmation such as: "✔ 5. seviyeye ulaşanlara @Hediye Rolü verilecek olarak kaydedildi." If the role is somewhere the bot cannot give, it should warn at the same time: "⚠️ @Rol, botun rolünden yukarıda; bu rol verilemez. Daha alttaki bir rol seçin." I would also expect the explanation to say "Bir seviyeye rol ödülü tanımlar" in Turkish.

---

## P5-5 Ending a giveaway early

**My task:** "Başlatılmış bir çekilişi süresinden önce bitirip kazananı açıklamak istiyorum."

**Starting-state assumption:** The giveaway I started in P5-1 is live in the #duyurular channel and I want to end it early.

**My step-by-step trace:**

1. First I wanted to see which giveaways were live: "`giveaway list` - Lists the active giveaways on this server." and "`{prefix}giveaway list` • `/giveaway list`". I wrote the command.
2. **I got stuck here:** The texts do not say what the list's output looks like. It is not clear whether I will get the giveaway's message number (id) from the list or from the giveaway message itself.
3. I looked at the ending command: "**🎉 end 🎉** Ends an active giveaway early." and "`{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`". A step-by-step reading shows "message_id" as required.
4. **I got stuck here:** The slash summary of the same command writes "`/giveaway end [message_id]`" with square brackets. Square brackets usually mean "optional"; I don't know which is correct. I also looked for a button such as "Bitir" on the giveaway message and did not see one in the texts; the text does not say whether ending early is done from the message or from a command.
5. I took the message number from the giveaway message and wrote the ending command. Whether a confirmation step is needed and the result message showing the winner was announced are not in the texts.

**Result — Partial (1/2):**
Task record: Steps: 3 (optimal: 2) — deviation: 1 | Wrong path: 0 | Zero-information: Partially — the ending command and listing are there, but the source of the message number, the required/optional distinction, and the result message are unclear.

**My sticking points:**

- "Burada takıldım: mesaj numarasını nereden alacağım yazmıyor; liste mi gösterecek, mesajın kendisinden mi bakacağım bilemedim."
- "Burada takıldım: bir satırda mesaj numarası zorunlu görünüyor, öbüründe isteğe bağlı; hangisi doğru bilemedim."
- "Burada takıldım: kazananın açıklandığını gösteren bir sonuç yazısı görmeyi beklerdim, metinlerde yok."

**My improvement suggestion:** In the list output, a link to the giveaway message and its number should be visible together: "1) Ödül: ... — Bitiş: ... — Mesaj: #duyurular (numara: ...)". If the ending command also works without a number, the text should say "aktif çekilişi seçin". As a result, I would expect the winner to be announced in the same message with a text such as: "🎉 Çekiliş bitirildi! Ödül: ... Kazanan: @... Tebrikler!".

---

## P5-6 Setting up the suggestion-collection setup

**My task:** "Üyelerin öneri bırakabildiği bir düzen kurmak istiyorum; önerilerin gideceği yeri belirlemek istiyorum."

**Starting-state assumption:** I assume I have opened a channel named #öneriler; I want suggestions to go there.

**My step-by-step trace:**

1. I saw two doors. In the setup main menu: "💡 Öneri Sistemi — Öneri alma ve oylama sistemi". In help too: "`f.[suggest|oneri]`: Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları".
2. **I got stuck here:** The detail of the same group says two jobs for the bare usage: "Submits a suggestion to the server (prefix) or opens the setup panel." That is, if I write it with the prefix it sends a suggestion, and if I write it with a slash its options seem to open a "panel", but the text does not clearly distinguish which happens in which case.
3. So as not to mistake the review panel for setup, I looked at its label: "`f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar". This is not setup; it is the panel for reviewing incoming suggestions; I skipped it.
4. I selected the channel-setting line: "`suggest channel` - Sets the server's suggestion channel." and "`{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`". Because the channel field is written explicitly, I used this path.
5. There is no confirmation text in the texts saying the setup is active.

**Result — Partial (1/2):**
Task record: Steps: 1 (optimal: 1) — deviation: 0 | Wrong path: 0 | Zero-information: Partially — the channel-setting command is clear, but what the bare command does is unclear and there is no confirmation of being active.

**My sticking points:**

- "Burada takıldım: aynı komut bazen öneri gönderiyor, bazen panel açıyor gibi yazıyor; hangisinin ne zaman olduğunu metin net söylemiyor."
- "Burada takıldım: kanal ayarını yaptım ama düzenin aktif olduğunu gösteren bir yazı görmedim."

**My improvement suggestion:** In the group explanation I expect the distinction in a single sentence: "Öneri göndermek için /suggest send; kanal ayarlamak için /suggest channel <#kanal>." After the setting too: "✔ Öneriler artık <#öneriler> kanalına gönderilecek. Üyeler /suggest send ile öneri bırakabilir." If the review panel's name also said "önerileri incele", that would prevent it being confused with setup.

---

## P5-7 Listing the most active members

**My task:** "Etkinlik ödülü için en aktif üyeleri listelemek istiyorum."

**Starting-state assumption:** I want a ranking for the reward; I myself have not clarified whether by "en aktif" I mean level or time spent in voice.

**My step-by-step trace:**

1. On help's Development and Economy page I saw and selected the line that does the ranking job: "`f.leaderboard`: Sunucunun en zengin üyelerini listeler."
2. **I got stuck here:** The line says "en zengin üyeleri". I am looking for "en aktif"; a money ranking does me no good. I looked at what the same command name says elsewhere.
3. In the command's detail something completely different is written: "`leaderboard voice` - Show the voice-time leaderboard." and "`leaderboard xp` - Show the XP leaderboard." That is, the same name in one place is a money table, in another a voice-time and level (XP) table.
4. In the tour text I also saw a third description: "- `/leaderboard`: Sunucunun XP liderlik tablosu." Now there are three separate explanations for the same command: money, XP, voice time.
5. For "En aktif" I chose the level table: "`/leaderboard xp`". But there is no example of the table itself in the texts — names, ranks, and scores never appear. I cannot name the first members in the list because there is no list in front of me.

**Result — Failed (0/2):**
Task record: Steps: 3 (optimal: 1) — deviation: 2 | Wrong path: 1 (the money-ranking line; the wrong table for "en aktif") | Zero-information: Partially — the `/leaderboard xp` command is in the text, but which table counts as "en aktif" is unclear and there is no example of the table output.

**My sticking points:**

- "Burada takıldım: 'leaderboard' bir yerde en zenginleri, bir yerde XP tablosunu, bir yerde ses süresi tablosunu gösteriyor; en aktif için hangisi doğru bilemedim."
- "Burada takıldım: tabloyu açsam bile ilk üyeleri söyleyebileceğim bir çıktı örneğini metinlerde hiç görmedim."

**My improvement suggestion:** The same name should not be used for three jobs, or it should be referred to with the same label everywhere. The money table should be written separately as "para sıralaması", the level table as "seviye sıralaması (XP)", and the voice table as "ses süresi sıralaması"; the line in the tour should also say the same thing as the detail page. In response to an "En aktif" request, I would expect the bot to ask first: "Hangi sıralamayı istersiniz: seviye (XP) mi, ses süresi mi, mesaj sayısı mı?" And in the table output, rank number, name, and score should be visible together.

---

## Overall result

| Task | Score | Steps (optimal) | Wrong path | Zero-information |
|---|---|---|---|---|
| P5-1 Starting a giveaway | 1 Partial | 4 (2) | 1 | Partially |
| P5-2 Setting up private voice rooms | 1 Partial | 1 (1) | 0 | Partially |
| P5-3 Creating a form | 1 Partial | 4 (2) | 1 | Partially |
| P5-4 Setting a level reward role | 1 Partial | 2 (2) | 0 | Partially |
| P5-5 Ending a giveaway early | 1 Partial | 3 (2) | 0 | Partially |
| P5-6 Setting up the suggestion-collection setup | 1 Partial | 1 (1) | 0 | Partially |
| P5-7 Listing the most active members | 0 Failed | 3 (1) | 1 | Partially |

Total: **6 / 14 = 43%.** According to the rubric's thresholds, this is in the "the persona cannot use the surface with 0 information" band (< 60%). But let me say, as an honest correction: most of my points were lost not because I could not start the job, but because **I could not verify its completion from the text**. In the texts in front of me there is no example of any execution result (confirmation text, panel inner screen, winner message, table output). In the real bot these may be flawless; the texts I have neither confirm nor deny this. I also flag this separately as a "surface deficiency": none of the tasks could be fully verified with zero information.

Apart from this, my sticking points arising from the texts themselves are these:

1. **Contradictory explanations:** `form olustur` in one place says it creates a text channel, in another that it creates a form. `leaderboard` in three places describes three different rankings. `giveaway end` writes the message number in one place as required, in another with square brackets (as if optional).
2. **English explanations:** On a Turkish server, the opening of help and most of the giveaway, form, level, suggestion, and voice-room details are described in English sentences ("Opens the giveaway start panel (button -> form -> confirm).", "Defines a role reward for a level."). I find even the command names from these English lines.
3. **Panel interiors are not visible:** The places called "panel" have only entry texts; I cannot see which button, which field, in which order inside them. As a power user scanning, this is where I hesitated most.
4. **Expectation of a completion text:** In every job I look for "bitti mi, kaydedildi mi, aktif mi" and in none of them do I see it. A single confirmation-sentence pattern ("✔ ... olarak kaydedildi / hazır / başlatıldı") would have completed all of these tasks at once.

The three places I got stuck on most: the three-meaning ranking name in P5-7, the contradictory form explanation in P5-3, and the panel whose inside is not visible in P5-1. If I were to give a priority order: first these three contradictions/ambiguities should be fixed, then a single-sentence completion confirmation should be added to each task.
