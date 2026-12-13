# P1 — New Member Report

I'm P1: I joined the server today, I'm seeing the bot for the first time, and I do everything
from my phone. I need someone to explain to me "what happened, what my first step is, so I don't get lost".

**How did I look?** Using only the on-screen texts in front of me
(`SURFACE-tr.md`) and my own tasks (`PERSONAS.md` P1 section), I walked
step by step as if I were a real user. I did not see inside the bot, and I
did not actually open Discord either. I did not invent a result that was not in the
screen texts; where I could not see, I wrote "I got stuck here" and marked
where I proceeded by guessing. That is why many tasks stayed "partial":
I found the door, but the screen text showing the result of the work was not in front of me.

Summary: **1 task completed, 6 tasks partial, 0 tasks failed.**

---

## P1-1 Completing the Run from start to finish

**My starting assumption:** I have just joined the server, and I assume a welcome
message has arrived for me.

**Step by step:**

1. First, a language choice appeared in front of me: "Önce dilini seç / Pick your
   language first:", below it the buttons "Türkçe / English / Geç/Skip" and
   "(Şimdilik geç — sonra /language ile değiştirebilirsin...)". I pressed the Turkish
   button.
2. The welcome message said: "👇 **Bir kategori seç** — sana
   uygun komutları göstereyim. Sonra **Örnekle Dene** butonuyla güvenli
   bir örneğe bakabilirsin." and "Merak etme: butonlara bastığında
   verdiğim yanıtları yalnızca sen görürsün, kanala bir şey yazılmaz."
   This reassured me, and I pressed on.
3. At the opening of the Run, the buttons were: "🔧 Genel / 🎮 Eğlence / 💰 Ekonomi /
   📈 Seviye / 🎫 Bilet / 🛡️ Moderasyon". Below that it also said "Daha ayrıntılı
   liste istersen `f.help` komutu da duruyor".
4. I went into each category in turn. For example, in the 💰 Economy step:
   "Sanal para kazan, bakiyeni gör. Gerçek para değil." and in the list
   "`/daily`: Günlük ödülünü al", "`/wallet`: Kendi bakiyeni gör",
   "`/work`: Çalışıp sanal para kazan" were written. Buttons: "▶️ Örnekle
   Dene" and "↩️ Kategorilere Dön".
5. In each category I pressed "Örnekle Dene", looked at the example (for example,
   in Economy the "`/wallet`" example and the note "Bakiye sorgusu yalnızca bilgi
   gösterir; para harcamaz"), then went back with "Kategorilere Dön". I went through all
   6 categories this way.

**Result: partial.** My criterion was this: visit the surface that starts the Run, go through all
the steps in order, and see the completion/final
message shown at the end of the Run. I reached the starting surface and entered all
6 categories; but the steps look like a selectable list rather than "in order", and
I did not see a "you completed it" message at the end of the Run.

**Where I got stuck:** When I looked at the last 🛡️ Moderation example, in front of me
there were again only the "▶️ Örnekle Dene" and "↩️ Kategorilere Dön" buttons.
**Where I got stuck:** I could not tell whether the Run had ended or not, because
the text nowhere says "sonraki adım" or "turu bitir", and there is no closing message after the last
category. Also, if I had missed the welcome message, I would have had to search the Help list for where to start the Run;
there too, the Run sits as a small line on the second
page of the "Genel Araçlar" page:
"`f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için butonlu
hızlı yardım turunu açar."

**The flow I expected if it were better:** After each category, a "Next:
📈 Level ➡️" button, and in the last step a closing message like "🎉 You finished the Run! Now try typing /work to earn your first
money."

---

## P1-2 Finding the way to earn the first money

**My starting assumption:** I have no money at all, my wallet is empty.

**Step by step:**

1. In the Run's 💰 Economy step, the ways to earn were listed for me:
   "`/daily`: Günlük ödülünü al", "`/work`: Çalışıp sanal para kazan".
2. In Help, I entered the "💰 Gelişim ve Ekonomi" category. There too
   "`f.daily`: Günlük ödülünüzü alır." and "`f.work`: Çalışarak para
   kazanır." were written. To earn my money, I decided the first thing I would try was
   `/work` (working); `/daily` was my second candidate.
3. I guessed I should type and send `/work` (I am marking my guess:
   the welcome message said "`/` yazıp komut adını seçmen yeterli",
   so I thought I would do it this way).

**Result: partial.** My criterion: find an action that earns money, complete the action,
and see my Balance increase or read the earnings message.
I found the earning action; but I could not see the earnings message in the texts in front of me
— for `/work` and `/daily` there are only their names and one-sentence
descriptions, and no example showing what it will write after running them. So I cannot say "my money increased"; I did not invent it.

**Where I got stuck:**

- In the same list "`f.gamble`: Yazı tura ile bahis oynar" was also there;
  having no money, I paused for a moment over whether it was heads-or-tails or working.
- When I opened the "`f.earn`: Küçük işler ve toplama ile coin kazanma komutları" line,
  I saw sub-paths such as fishing/hunting/mining, and I confused whether these earned
  money or items. Their descriptions said
  "envantere ürün ekler", so they seemed not to be directly money.
- When I went to the pages that explain the commands one by one, the sentences switched to English:
  for `/daily` it said "Claims your daily reward.", for `/work`
  "Earns money by working." As a new member I had found them from the Turkish list,
  but when I went into the detail, the language changing slowed me down.

**The text I expected if it were better:** When I ran `/work`,
a message like "🛠️ You worked! You earned +150 coins. Your Balance: 150" and
below it a "💰 View my Balance" button.

---

## P1-3 Viewing the Balance

**My starting assumption:** I assume that in P1-2 I earned at least some money,
but I do not know the amount.

**Step by step:**

1. In the Run's 💰 Economy step it said "`/wallet`: Kendi bakiyeni gör
   (başkasınınkine de bakabilirsin)".
2. In Help I also saw the line "`f.[wallet|balance|bal]`: Cüzdan ve banka bakiyesini
   gösterir."
3. I chose to type and send `/wallet`; without being paranoid, I knew from the example in the Run that it was a query that only shows information:
   "Bakiye sorgusu yalnızca bilgi gösterir; para harcamaz."

**Result: partial.** My criterion: reach the Balance surface and be able to read the amount on the screen
correctly and state it. I found the way to the surface (from three separate places:
Run, Help list, the "💰 Bakiye" button in the economy panel), but
I could not see the Balance screen itself — that is, the example where the amount is written — in
the texts in front of me. I cannot state the amount; I did not invent it.

**Where I got stuck:** On the page that explains `/wallet` one by one, the description
was in English: "Shows wallet and bank balance." Below that, sub-commands such as
"cooldowns / deposit / withdraw / profile" were also listed; on my phone I had to think about which one was "show my Balance".
Also, because of the "`/profile`: Ekonomi profilin
ve istatistiklerin" line in the Run, I confused whether the Balance was in my profile or in my wallet.

**The text I expected if it were better:** On the Balance screen, clearly
"Your wallet: 150 coins · Your bank: 0 coins" written, and that page's heading
in Turkish.

---

## P1-4 Viewing the Level

**My starting assumption:** I have chatted a little on the server, and I am curious about my Level.

**Step by step:**

1. In the Run's 📈 Level step: "`/rank`: Kendi seviye kartın ve XP
   durumun.", "`/level`: Butonlu rank paneli; kendi kartını düzenle."
   were written. Because it said "Kendi seviye kartın", I chose `/rank`.
2. In Help I also saw the line "`f.rank`: Shows a member's level card."
3. At first glance I did not want to open `/level`, because in Help that line
   begins like this: "Open the setup panel for admins; the member rank
   panel for regular members." — that is, an English description with an authority/owner feel.
   As a member I got scared and turned to `/rank`.

**Result: partial.** My criterion: reach my own profile/Level surface and
read my Level and (if any) the amount remaining to the next Level. I found the way to the surface,
but I could not see an example of the Level card in front of me, that is, a text like "Level: 3,
40 XP to the next level".

**Where I got stuck:** I was seeing the "XP" abbreviation in the Run's sentence "Konuşarak XP kazan, liderlik tablosunda
yüksel" for the first time; the text does not explain what it means. I also
asked myself whether I had looked for Level information on the money screen — I could not tell from the texts
whether Balance and Level are in the same panel.

**The text I expected if it were better:** On the Level card, a clear line like "⭐ Your Level: 3 ·
To the next level: 40 XP remaining" and next to XP
a short explanation: "XP is the point you earn by chatting."

---

## P1-5 Sending money to my friend

**My starting assumption:** As in P1-2 and P1-3, I assume I have a little money
and I know my friend's name.

**Step by step:**

1. In Help, on the "💰 Gelişim ve Ekonomi" page, I saw the line
   "`f.[pay|give]`: Başka bir üyeye para gönderir."
2. On the page explaining the command, the slash form was written like this:
   "`/pay [kullanici] [miktar]`". From here, I guessed I would write the user first, then
   the amount (I am marking my guess: the text does not state the order in a sentence; only
   two fields in square brackets sit side by side).
3. I tried selecting my friend and typing 10 as the amount.

**Result: partial.** My criterion: reach the sending surface, fill in the recipient and amount
fields, and reach the confirmation step. I reached the command and the two fields;
but I could not see the confirmation step in the texts in front of me. Whether there is an "Onayla" button on the sending
screen, I could not tell from the texts — I only saw the word "Onayla" in form entries.

**Where I got stuck:**

- The square brackets in the "`/pay [kullanici] [miktar]`" line seemed to me like
  "both optional"; when sending money, both had to be required, but the text does not say that.
- The command's one-sentence description was in English: "Sends money to
  another member." I had found it from the Turkish line in the Help list, but when I went into the detail I paused again.
- In the same Help list, on the management page there was also a line like
  "`f.[givemoney|ecogive|mint]`" ("Bir
  kullanıcıya ekonomi bakiyesi ekler"). When "give" and "givemoney"
  came together, it was easy to confuse which was right for my friend; I worked out that the correct one was `/pay` from
  the sentence "Başka bir üyeye para gönderir" in the Help list.

**The flow I expected if it were better:** I expected a screen guiding me like "when you type /pay, first choose your friend,
then type the amount", and at the end
a clear confirmation step like "Send 10 coins to @yourfriend? [Send] [Cancel]".

---

## P1-6 Finding the Help/command list

**My starting assumption:** I have failed to do something, and I want to search for Help inside the bot;
typing plain text in the channel might also come to mind first.

**Step by step:**

1. First I thought of writing plain text in the channel; but there was an example text showing what happens if I write something wrong: "**❌ Komut
   bulunamadı** Aradığınız komut bulunamadı. Yazımınızı kontrol edip
   tekrar deneyin. Doğru kullanım için `f.help` yazabilirsiniz."
   Below that there was also a "❓ Yardım" button. This directed me to type `/help`.
2. I typed `/help` (I am marking my guess: in the welcome message in the Run it said "`/` yazıp komut adını seçmen yeterli", and at the opening of the Run it said "Daha ayrıntılı liste istersen `f.help` komutu da
   duruyor").
3. The Help panel opened. Its heading was in English: "❓ Interactive Help
   Center ❓" and below it "Welcome! Use the selection box menu below
   to seamlessly flip through available toolsets and modules."
   Right below that, the "`f.help [command]`" shortcut and the Turkish category
   list were standing: "⚙️ Yönetim ve Ayarlar", "🔨 Moderasyon",
   "💰 Gelişim ve Ekonomi" and so on.
4. I opened the "💰 Gelişim ve Ekonomi" category and saw what was inside: commands such as daily reward, jobs, Balance, Shop, sending money
   were listed page by page.

**Result: completed.** My criterion: reach the Help surface, open at least one
category/command list, and verify that I saw what was inside it.
I opened the category and saw the list.

**Where I got stuck:** Help starts in English on its first screen;
on my phone's small screen I could not immediately understand what "selection box menu" means.
In the category lines there were also English counters like "16 commands in Gelişim ve
Ekonomi". If the error message that appears when I typed the wrong command and the hint in the Run had not led me to the right door (`f.help`),
I might not have found at first glance where Help opens from.

**The text I expected if it were better:** At the start of Help,
a Turkish heading like "❓ Help Center — pick a category, look at the commands." and below it
a sentence like "To ask about an unknown command: /help command-name".

---

## P1-7 Finding the Shop

**My starting assumption:** When I have money, I wonder whether I can buy something;
buying is not required, I want to find the Shop.

**Step by step:**

1. In Help, on the "💰 Gelişim ve Ekonomi" page, I saw the line
   "`f.[market|shop|store]`: Ekonomi mağazasındaki eşyaları
   listeler."
2. On my phone I chose to type and send `/market`. On the command's page
   the slash form was written as "`/market`" and below it
   the sub-command "`market buy`: Mağazadan bir eşya satın alır" was there.
3. Alternatively, on the same page I also saw the line "`f.[econpanel|marketpanel|pazar]`:
   Butonlu ekonomi panelini açar (eşya al/sat)". The economy panel's intro text was in Turkish and I liked it: "Eşya
   almak için **Satın Al**, satmak için **Eşya Sat** butonuna basın;
   eşya seçimi, adedi ve onay adımı panelden yapılır." Buttons:
   "🛒 Satın Al / 🪙 Eşya Sat / 💰 Bakiye / 🎒 Envanter".
4. Of the two doors, I chose `/market` because on my phone I was used to typing with `/`;
   the panel's command seemed to be written as opening only via the old text route
   ("Prefix-only: no new hybrid node is added because
   of the 100 global slash limit.") — as a new member I could not understand this sentence, but it gave the impression of "not available with /".

**Result: partial.** My criterion: reach the Shop/store surface and be able to say I saw the product
list. I found the doors to the Shop; but
there was no screen text in front of me listing the products and prices,
so I cannot say I saw products.

**Where I got stuck:** There were many doors to the same place: market, shop,
store, econpanel, marketpanel, pazar. I worked out which one to type from the Help
list, but if on my phone I had typed the first word that came to mind, I might not have found it. Also, with no product list example, my question "what is sold in the Shop,
and for how much" went unanswered.

**The text I expected if it were better:** On the Shop screen,
a list titled "🛒 Shop — These can be bought with money: ..." listing the products and
prices, and below it the sentence "Tap an item to buy it."

---

## Sticking points repeated across all tasks

1. **The language changes when you go into detail.** Category lists are in Turkish, but
   the pages explaining the commands one by one mostly start with English
   sentences ("Claims your daily reward.", "Shows wallet
   and bank balance.", "Sends money to another member.", "Lists
   items in the economy shop."). As a new member, each time I had to reconsider "will this be useful for me".
2. **There are no examples of result screens.** The earnings message, Balance amount,
   Level card, product list, and sending confirmation step are not shown as examples in the
   texts in front of me. Even though I found the paths,
   I could not verify that I really finished the job; that is why most of the tasks above
   stayed "partial".
3. **Many names for the same job.** For the Shop: market/shop/store/pazar/
   econpanel; for Balance: wallet/balance/bal. On my phone, if I typed the first word that came to mind,
   I might not find the door.
4. **I could not tell at first glance what some buttons/sentences do:**
   the absence of "sonraki/bitir" in the Run, Help heading being in English,
   the "XP" abbreviation not being explained, and what the square brackets in the "`/pay [kullanici]
   [miktar]`" line mean.

The things that helped me most: the reassurance at the start of the Run, "Merak etme...
yalnızca sen görürsün", the error message directing me to `f.help` when I typed the wrong command, and the Help lists,
with their Turkish sentences, saying what things are for.
