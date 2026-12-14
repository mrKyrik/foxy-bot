# My P3 report — I tried it as a moderator

I am a moderator who moderates every day. I want to open the panel, do the action, and see the result; I do not want to get lost in between. I tried to work through the seven tasks below one by one, looking at the screen texts in front of me. I did not assume I knew anything that does not appear in the texts; where I got stuck, I proceeded by guessing and clearly marked where I guessed.

For each task I wrote my result using one of three words: **Completed** (I reached the outcome in the measure), **Partial** (I walked part of the way but could not verify the final image in the measure from the texts), **Failed** (I could not find the way).

My summary: 2 completed, 4 partial, 1 failed.

---

## P3-1 Giving a warning

**Starting assumption:** I have the moderator role, I can open the panel. In front of me is a member who broke the rules; I know their name and my reason for warning them, and I want to write a text.

**My step-by-step trace:**

1. First I opened the moderation panel. The panel says: "Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler onay aşamasından geçer." Below that, the actions are listed: "Üye İşlemleri: Kick • Ban • Softban • Mute/Unmute • Unban" and Channel Actions: "Purge • Nuke • Lock/Unlock • Slowmode".
2. I looked at the buttons: "👢 Kick", "🔨 Ban", "🧹 Softban", "⏱️ Mute/Unmute", "✅ Unban", "🧹 Purge", "☢️ Nuke", "🔒 Lock / Unlock", "⏳ Slowmode". **There is no warning button.** No warning step where I will write my reason appears in this panel.
3. Then I searched the command list for "warning". In the list I found the row "`f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder" — it looked exactly like the job I wanted.
4. I went to the help page for the warning command. There is nothing there about how to write the member and the reason. The page only has this: "No comprehensive description provided." and "`warn add` - No description." In other words, the command's name exists, its description does not, and there is no place to write the member and the reason.

**Result: Failed.** Measure: "Selected the warning action from the moderation panel, entered the target member and the reason, and saw the confirmation message showing that the warning was given." There is no warning action in the panel; in the command path, neither the way to write the member/reason nor the result message appears in the texts. Both doors were closed.

**Stuck points:**

- Here I got stuck: I searched for a warning button in the panel because the panel's own text says "yapmak istediğiniz işlemi aşağıdaki butonlardan seçin" but warning is not among the listed actions.
- Here I got stuck: I trusted the row "`f.warn`: Bir üyeye uyarı verir ve veritabanına kaydeder" and went to the help page because at the bottom of the list page it says "*Use f.help [command] for precise argument rules.*" (help for exact usage) but on the warning page, instead of rules, it says "No description."

I proceeded by guessing as far as here: I saw the short rows on the command list pages and understood that a warning can be given, but I could not guess how to write it; I did not try an invented spelling because I do not want to send a warning to the wrong member.

**My suggested improvement:** There should be a "⚠️ Give Warning" button in the panel; when pressed, a box should show "Member" and "Reason (required)" fields. The result message should also look like this: "✅ Warning given: @member — Reason: ... To see the warning in history: `/kayit uyarilar`". On the warning command's help page too, how to write the member and the reason should be written in a single line.

---

## P3-2 Viewing warning history

**Starting assumption:** I am curious whether the same member has been warned before. I can tag the member.

**My step-by-step trace:**

1. First I searched the panel for a button for history. The panel buttons are again Kick, Ban, Softban, Mute/Unmute, Unban, Purge, Nuke, Lock/Unlock, Slowmode — there is no button that looks at history.
2. In the command list I saw the row "`f.kayit`: Kayit komutlarini yonetir (liste, uyarilar, uyari-sil)" and looked at the record page. There it says "`kayit uyarilar` - Bir üyenin uyarı kayıtlarını listeler"; exactly what I was looking for.
3. On the warnings page the usage is given in a single line: "`/kayit uyarilar user:@member`". From here I understood that I would select the member and run the command.

**Result: Partial.** Measure: "Reached the history viewing surface, selected the member, and confirmed that they saw the list of history records." I reached the surface and found where to write the member; but the list screen itself — a list if there are records, a "no record" text if there are none — does not appear in the texts in front of me. So I cannot say "I saw the history", I can only say "I found the command that will open the history and the place to write the member".

**Stuck points:**

- Here I got stuck: in the usage line the member is written in square brackets as "[@member]" because the text does not say "is it optional, and if I leave it blank whose history will come up?" I proceeded by writing the member, but I did not know what leaving it blank would do.
- Here I got stuck: the description on the warnings page stands in English as "List a member's warnings." because the group description at the top of the page is Turkish ("Bir üyenin uyarı kayıtlarını listeler") but the page's own title is in English. Both say the same job; still, seeing two languages on the same screen made me pause for a moment, wondering whether I was on the wrong page.

My guess: if I write the member and run the command, the history list will come up; but I could not know from the texts how the list will look, or what it will say for a member with no warnings at all.

**My suggested improvement:** When there is no record, the screen should clearly say: "This member has no warning records." If there are any, each row in the list should show the date, the reason, and who gave the warning. Next to the member field, "(required)" should also be written, so that there is no ambiguity with square brackets.

---

## P3-3 Following the guidance in a permission error

**Starting assumption:** I will try an action I do not have permission for (for example, kicking someone) and I will get an error. I want to read the error and follow what I need to do.

**My step-by-step trace:**

1. I tried an action I do not have permission for and this screen appeared in front of me: "**❌ Yetki reddedildi** — Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: `kick_members`. Doğru kullanım için `f.help kick` yazabilirsiniz." Below that there is also a "❓ Yardım" button.
2. I did not retry without reading the error; I did exactly what was written: I requested help (I typed `f.help kick` / pressed the Help button).
3. I reached the help surface. In other words, I reached the destination the error pointed to.

**Result: Completed.** Measure: "Followed the redirection in the error message exactly and reached the recommended destination surface." I read the guidance and reached the recommended place (help). But let me be honest: the place I reached did not solve my job, it only tells me what the command does. The stuck point below is important precisely for this reason.

**Stuck points:**

- Here I got stuck: the error says the "`kick_members`" permission is required because the text does not tell me who has this permission, that I do not have it, and how I would get it. The permission name tells me nothing; the answer to the question "who has this permission?" is not on the screen.
- Here I got stuck: on a similar error screen it says "Bu komutu kullanmak için Web Panel üzerinden atanan özel role sahip değilsiniz." because the same error appeared in front of me in two separate forms, but in both cases the same last line is there: "Doğru kullanım için `f.help kick` yazabilirsiniz." In other words, whatever situation I am in, the only recommended step is to request help. Who I should ask for the permission from, and which role is required, is written nowhere.

I have no guess in this task; I did exactly what the error said and I arrived. But the main place I needed to reach (where I could get the permission and do the job) is not in the texts.

**My suggested improvement:** The error text should look like this: "❌ This action requires the Moderator role. If you do not have the role, ask the server owner or your administrator to promote you. To see what the command does, `f.help kick`." In the case where a special role is required, there should also be a line naming the role and who grants it.

---

## P3-4 Opening the panel the shortest way

**Starting assumption:** I have just opened a session, no screen is open. I want to open the panel directly, without going through the help list.

**My step-by-step trace:**

1. I remembered the panel's entry line and typed it directly: "`/modpanel`". I saw this spelling in the panel's help line: "**Usage:** `{prefix}modpanel` • `/modpanel`" and below it "Eğik çizgili kullanım: `/modpanel`". On the list page it also said "`f.[modpanel|mod_panel]`: Butonlu moderatör kontrol panelini açar".
2. In a single step the panel opened; its title is "**🛡️ Moderatör Kontrol Paneli**" and below it "Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin."

**Result: Completed.** Measure: "Typed the panel's entry command directly without going through the help/command list and opened the panel." In a total of 1 step, I opened it without looking at the list at all. This was the most comfortable experience in this task.

**Stuck point:**

- I had a small hesitation but did not get stuck: the same command is written in three forms — "`{prefix}modpanel`", "`f.modpanel`", "`/modpanel`" — because the texts show the prefixed and slashed spellings side by side. I did not even think about which one to write; I chose the slashed line because in the example in the tour it says "Şöyle yazabilirsin: `f.modpanel`" but on the command page the slashed usage is also given separately as "`/modpanel`". Both spellings seem to work; I chose the slashed one.

**My suggested improvement:** For this small confusion I would not change anything; but if desired, a single line on the command page would be enough: "To open the panel, type `/modpanel` (if you are writing with a prefix: `f.modpanel`)."

---

## P3-5 Bulk message deletion

**Starting assumption:** I want to delete the last messages cluttering a channel in bulk. I want to choose how many messages will be deleted, and I also want to see a confirmation before deleting.

**My step-by-step trace:**

1. I opened the panel; among the channel actions I saw the "🧹 Purge" button. The panel's top text says "Yıkıcı işlemler onay aşamasından geçer."; this is a promise that I will see a confirmation before the deletion action.
2. I also looked at the command page: "**Usage:** `{prefix}purge [amount]` • `/purge amount:25`" and the short description "Kanaldan belirtilen sayıda mesajı toplu olarak siler". In other words, the place to write the number is the "amount" field; 25 is given as the example.
3. I wrote the number 25; but the confirmation screen that will appear in front of me after writing — the place where I will confirm how many messages will be deleted — does not appear in the texts. I have nothing besides the general promise at the panel's entry.

**Result: Partial.** Measure: "Selected the bulk deletion action, determined the number to be deleted, and reached the confirmation step before the action; if there was a restriction such as a number limit, they said they had read it in the text." I selected the action and determined the number; I have no text proving that I reached the confirmation step, nor did I read a number limit anywhere (I do not know whether there is one or not).

**Stuck points:**

- Here I got stuck: in the usage line the number is written in square brackets as "[amount]" because the text does not say how many messages will be deleted if I do not write a number. I wrote 25 like in the example, but there is no answer to the question "what happens if I do not write it?"
- Here I got stuck: I waited for a confirmation step because the panel says "Yıkıcı işlemler onay aşamasından geçer" but the text of the confirmation screen specific to bulk deletion is not in the texts in front of me. I did not know whether there is a confirmation screen, or whether I see how many messages will be deleted there.

My guess: when I write the number and send it, a confirmation will come; but without seeing the confirmation text I cannot say "I reached the confirmation", so I proceeded here with a guess.

**My suggested improvement:** The confirmation screen should say: "The last 25 messages in this channel will be deleted. Are you sure? [Yes, delete] [Cancel]" and next to the number field the limit should be written clearly: "Write a number between 1–100." That writing a number is required should also be clear with "(required)" instead of square brackets.

---

## P3-6 Applying mute / timeout

**Starting assumption:** I want to keep a member from speaking for a while. I want to determine the duration myself, in minutes.

**My step-by-step trace:**

1. In the panel I selected the "⏱️ Mute/Unmute" button because in the panel's action list it says "Üye İşlemleri: Kick • Ban • Softban • Mute/Unmute • Unban". But the text of the screen where I will write the duration in the continuation of the panel is not in the texts in front of me; it ends at the panel entry.
2. I looked at the command path. On the list page there is the row "`f.timeout`: Bir üyeyi belirtilen süre boyunca susturur". On the command page the usage is given like this: "`/timeout timeout user:@member minutes:10 reason:reason`" and below it "`{prefix}timeout timeout <@member> <minutes> [reason]`".
3. From here I understood that the field where I will write the duration is "minutes" and that 10 is given as an example. I wrote the duration in minutes.

**Result: Partial.** Measure: "Selected the mute/timeout action, determined the duration, and saw the message showing that it had been applied." I found the action and understood the field where I will write the duration; but the result message showing that it was applied does not appear in the texts, and the steps to proceed from the panel are not visible either. So I could not verify that the job was finished.

**Stuck points:**

- Here I got stuck: I could not see the duration step in the panel because the texts in front of me end at the panel's entry screen, but what will appear when I press the "Mute/Unmute" button is not written. I left the panel path halfway.
- Here I got stuck: next to the duration field no unit is written because the example only says "`minutes:10`"; on the Turkish screen the field's name stayed in English. If I write 10, whether that is 10 minutes or 10 seconds, I had to infer from the example. Honestly, I proceeded because I could read the word "minutes"; a moderator who cannot read it could write a different number instead of a duration.
- Also, on the same screen three separate "mute" jobs stand side by side: the panel's "Mute/Unmute", "`f.timeout`: Bir üyeyi belirtilen süre boyunca susturur" in the command list, and "`f.vmute`: Legacy prefix alias for `/ses mute`" — muting in a voice channel. I had to distinguish which one is the timed mute from the short descriptions.

My guess: if I write the duration in minutes in the duration field on the command path, the mute will be applied; but because neither the unit label nor the result message is in the texts, I proceeded with a guess.

**My suggested improvement:** The duration field should look like this: "Duration (in minutes): [ 10 ]" and below it "Maximum 28 days." The result message too: "✅ @member was muted for 10 minutes. It opens automatically when the time expires; to open it earlier, `/timeout untimeout`."

---

## P3-7 Viewing the record of actions taken

**Starting assumption:** This week I want to see what was done in moderation; I want to see who was warned, kicked, and muted when, all in one place.

**My step-by-step trace:**

1. In the command list I searched for the row describing the records and found the row "`f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste`". On the record page it also says "`kayit liste` - Sunucunun moderasyon işlem geçmişini listeler".
2. I looked at the usage line: "`{prefix}kayit liste [@member] [limit]` • `/kayit liste user:@member limit:10`". From here I understood that I could also look at a specific member's record, and that I could also write a number limit.
3. Because it says "this week", I searched for a date range; in the texts there is no field with a date range, there is only a number limit (limit).

**Result: Partial.** Measure: "Reached the mod-log/record surface and confirmed that they saw the record list." I reached the surface and its command; but the record list itself and a way to narrow it down to "this week" do not appear in the texts. I could limit the last 10 records by number, I could not select this week.

**Stuck points:**

- Here I got stuck: finding the command was easy because the shortcuts "`f.[modlogs|history|modlog]`" are clearly written in the list; but there is no this-week filter because in the usage line there is only a member and a limit. I could not say "Bring this week's records"; I would have had to guess by increasing the limit number and filtering it myself.
- Here I got stuck: the same description appeared in two places in the list because the row "`yetki liste` - Sunucunun moderasyon işlem geçmişini listeler" also describes the same job. For seeing the records, I momentarily confused whether to write `kayit liste` or `yetki liste`; I chose the "`kayit liste`" row on the record page because the shortcuts (modlogs/history) are given there.

My guess: if I run the command, the past actions will be listed; but the list's contents, the dates, a "no record" text are not in the texts, so I made the verification by guessing.

**My suggested improvement:** At the head of the list screen it should say: "Last 10 moderation actions:" and in each row the date, who performed the action, the action, and the member should be visible. Also, in the "`/kayit liste`" command there should be a period option like 'this week', or at least a hint like "To see the last 50 records, write limit:50" should be given. The confusion from the same description in the `yetki liste` row should also be resolved; each command's description should describe its own job.

---

## My overall impression

Opening the panel and finding bulk deletion, muting, and history was easy; the command list pages showed me the way. I hesitated most in two places: Giving a warning (there is no button for it in the panel, the command's usage page is empty) and not knowing what to do when I got a permission error (the error text gives the permission name but does not say who has that permission and how I will ask for it). Also, the places that stayed in English in the screen texts caught my attention: "List a member's warnings.", "No description.", "minutes" in the duration field, the "Mute/Unmute" button in the panel. These did not prevent me from finishing the job, but each time they made me read twice.
