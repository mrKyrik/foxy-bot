# Persona P4 — English Admin: my walkthrough, step by step

I am an English-speaking admin setting up a new server from scratch. Everything I
see — setup, panels, errors — has to speak English. If I see Turkish anywhere,
that is a failure I should report, not something I should have to work around.

I only used the English texts I was given. Where a text did not tell me what to
do next, I say so and mark my guess as a guess.

**My scores:** P4-1 Partial (1/2) · P4-2 Failed (0/2) · P4-3 Partial (1/2) ·
P4-4 Completed (2/2) · P4-5 Partial (1/2) · P4-6 Partial (1/2) ·
P4-7 Completed (2/2). Total: 8 out of 14.

---

## P4-1 — Make sure the bot speaks English on this server

**Starting point I assumed:** The bot was just added to my server. I do not know
what language it thinks this server uses, and I do not know yet whether the
language choice is for the whole server or only for me.

**What I did, step by step:**

1. I opened the language panel with `/language`. The help list describes it as:
   "`f.[language|dil]`: Open the language panel (ephemeral)."
2. I read the panel. Its heading is in two languages at once:
   "**🌐 Dilin / Your language**"
3. The line under it tells me the current state:
   "Şu an: **English** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**"
   The English half says my preference and the server default are both English.
4. The buttons are "Türkçe", "English ✅ [disabled]", "Sıfırla / Reset" — and,
   because I am an admin, two more: "Sunucu: Türkçe" and
   "Sunucu: English ✅ [disabled]". The English buttons already look chosen,
   so I did not need to press anything. I took that as confirmation enough.

**Stuck point (marked):** I got stuck for a moment here — the panel says
"Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours."
because the first half of every line is Turkish, I had to read only the second
half each time, and I could not tell at first glance which "English" button was
mine and which was the server's — the difference is one Turkish word,
"Sunucu:". I worked it out from the line in step 3, but an English-only panel
would have shown me the current language in English only, with no second
language to skip over.

**Result: Partial (1/2).** I reached the panel and could verify English was
already selected, for me and for the server. But the panel itself is not in
English only, and nothing in the texts I was shown is a confirmation message
written in English after a choice — the panel *is* the whole feedback.
Language check with no outside knowledge: **Yes** — the current state is
visible on the panel. Steps: 1 (shortest way: 1). Wrong turns: 0.

**What I expected to see:** A panel that opens as one language only — mine —
for example: "**🌐 Your language**", "Right now: **English** (your preference)
· Server default: **English**", with buttons "Turkish", "English ✅",
"Reset", "Server: Turkish", "Server: English ✅". After I pick a language I
expected one short line back, like "Language set to English. Everything will
now appear in English." I never saw a line like that in the texts given to me.

---

## P4-2 — Set up the bot on this server from scratch, all in English

**Starting point I assumed:** A brand-new server, nothing configured yet. I
want to go through the whole setup and finish it, with every step in English.

**What I did, step by step:**

1. I opened the setup menu with `/setup`. The help list says:
   "`f.setup`: Opens the server setup and management panel."
2. The setup menu opened: "**⚙️ Kumiho System Setup Menu**" —
   "Please select the system you want to configure from the menu below."
   Most rows are in English: "📝 Log System — Log channels and toggle
   settings", "🎫 Ticket System — Support ticket system settings", and so on.
3. One row is in two languages: "🌐 Dil / Language — Sunucu varsayılan dili /
   Server default language". The first half of that row is Turkish.
4. Another row does not read like something meant for a user at all:
   "🛡️ [internal detail hidden] — Profanity, spam and link filters".
   I do not know what system I would be choosing there.
5. I then looked at the ticket setup texts I was given. The description is in
   English — "Click the **Send Ticket Menu** button to send the panel where
   users can open support requests to this channel." — but the buttons under
   it are in Turkish: "💾 Kaydet", "✨ Hızlı Kurulum",
   "📩 Destek Paneli Gönder". I cannot tell what "Kaydet" does from the text
   alone; my guess would be "Save", but that is a guess.
6. I searched the texts I was given for what a finished setup looks like —
   a "done" message at the end. I did not find one. For most systems in the
   setup menu I was shown only the menu itself, not the steps after choosing
   a row, and no closing "setup complete" text in any language.

**Stuck point (marked):** I got stuck here — the menu tells me "Please select
the system you want to configure from the menu below", but after that promise
the texts stop: I cannot see the steps for choosing a channel or saving, and
I found no last screen that says the setup is finished. I also hit Turkish
text in the middle of an otherwise English menu ("Dil / Language", and the
Turkish ticket buttons), so even the steps I *could* see were not all in
English.

**Result: Failed (0/2).** Starting the setup worked, but I could not finish
it from the texts given to me, I never saw a completion message in English,
and Turkish text appears inside the setup flow itself. For this task,
"all in English, start to finish" *is* the goal, so a flow with Turkish rows
and no visible finish does not meet it. Language check with no outside
knowledge: **No** — finishing and confirming the setup needs steps and a
closing message that are not in the texts I was given. Steps: 2 (opened the
menu, picked through rows). Wrong turns: 1 (followed the ticket row into
buttons I could not read).

**What I expected to see:** Every row of the setup menu in English only,
including "🌐 Language — Server default language" and a real name for the
profanity/spam row instead of "[internal detail hidden]". The ticket setup
buttons in English: "💾 Save", "✨ Quick Setup", "📩 Send Support Panel".
And after I finish each system — and at the very end of the whole setup — one
plain line such as "✅ Setup complete. You can change anything later by
running /setup again." I saw nothing like that.

---

## P4-3 — Find out which commands exist, in English

**Starting point I assumed:** The bot is in my server and I have not used it
before. I want the full list of what it can do, in English.

**What I did, step by step:**

1. I opened the help. It opens with "**❓ Interactive Help Center ❓**" and
   "Welcome! Use the selection box menu below to seamlessly flip through
   available toolsets and modules."
2. I read the category list. Most names are English: "⚙️ Management &
   Settings", "🔨 Moderation", "💰 Growth & Economy", and so on. One is not:
   "🎫 Destek ve İletişim — 1 commands in Destek ve İletişim." Its page
   heading repeats the Turkish name: "**🎫 Destek ve İletişim 🎫**".
3. I opened "⚙️ Management & Settings". The page is in English — for example
   "`f.log`: Opens the log system setup panel." and
   "`f.[language|dil]`: Open the language panel (ephemeral)."
4. I opened "🔨 Moderation" as well. It is in English too, for example:
   "`f.warn`: Warns a member and records it in the database".
5. While scanning another category page I found one fully Turkish line among
   English ones:
   "`f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip
   onaylama/reddetme/değerlendirme paneli açar"
   I cannot read what that command does.

**Stuck point (marked):** I hesitated on the help front page — the text says
"Use the selection box menu below", and in that list one category name is
Turkish while everything around it is English, and on a later page one
description is a full Turkish sentence. Because my requirement is "check the
labels, not just the prose", I had to treat the help as *mostly* English, not
English throughout.

**Result: Partial (1/2).** I reached the help and opened category lists whose
labels are all in English (Management & Settings, Moderation), so the core of
the task worked. But the help front page itself shows a Turkish category
name, and one command description in the list is entirely in Turkish, so the
help as presented is not fully in English. Language check with no outside
knowledge: **Yes**. Steps: 2 (open help, open a category). Wrong turns: 0.

**What I expected to see:** The missing category named in English, like the
others — "🎫 Support & Contact — 1 command in Support & Contact" — and every
description in the list in English, for example: "`f.[suggestpanel]`:
Opens a panel listing pending suggestions so staff can approve, reject or
review them." One Turkish sentence in an English list is exactly the kind of
thing I was told to report.

---

## P4-4 — Make a simple mistake and read the error

**Starting point I assumed:** I am signed in as a normal admin, about to try
commands for the first time. I deliberately type something wrong, and I also
look at what a permission error and a "too fast" error say.

**What I did, step by step:**

1. For an unknown command, the error I was shown reads:
   "**❌ Command not found**" —
   "The command you are looking for was not found. Check your spelling and
   try again. Type `f.help` for correct usage." There is also a "❓ Help"
   button.
2. For a missing permission, the error reads:
   "**❌ Permission denied**" —
   "To use this command you need the following permission(s): `kick_members`.
   Type `f.help kick` for correct usage." Again with a "❓ Help" button.
3. The "used too often" error reads: "**⏳ Please wait a moment**" —
   "You need to wait ****37 seconds**** before using this command again.
   Type `f.help kick` for correct usage."

**Stuck point (marked):** Small hesitation here — the waiting-time error
still tells me to type "`f.help kick`", which made me wonder why it mentions
kick when I only waited too long. It did not block me: the first sentence
tells me exactly what to do (wait 37 seconds), so I could act on it.

**Result: Completed (2/2).** Every sample error is fully in English and every
one tells me the next step in plain words — check the spelling, look at the
help page, or wait the stated number of seconds. Dead-end errors (a message
that only says "error" and nothing more) did not occur in the texts I was
given. Language check with no outside knowledge: **Yes**. Steps: 1 (make the
mistake / read the matching error). Wrong turns: 0.

**What I expected to see:** This is what I expected, and it is what the texts
show. My only wish: the waiting-time error could name the command I actually
used instead of always saying `f.help kick` — for example "Type `f.help` for
correct usage" would be enough.

---

## P4-5 — Set up a logging channel in English

**Starting point I assumed:** Fresh server. I want moderation actions and
people joining/leaving recorded in one channel of my choice.

**What I did, step by step:**

1. From the help's Management & Settings page I found:
   "`f.log`: Opens the log system setup panel."
2. From `/setup` I also found the same door in English: "📝 Log System — Log
   channels and toggle settings".
3. I opened the detailed `f.log` page to learn how to choose a channel. It
   says: "Safely performs the log operation. Usage: `f.log`" — which does not
   tell me how a channel gets chosen. The list of sub-choices mostly says
   "No description." (for example "`log mod` - No description.").
4. One line does give the shape of the command:
   "`log set` - Sets the channel for a log type. Usage:
   `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket,
   mod, basvuru, davet, sunucu, rol)"
5. I wanted to set the moderation log. The word I need for the type is
   apparently "mod" — that one I can guess safely. But for message logs the
   list says "mesaj", for the server log "sunucu", for warnings "uyari" —
   Turkish words I would have to guess at: my guess for "mesaj" is "message",
   for "sunucu" is "server". Guessing is exactly what I was told not to need.
6. I looked for a "saved" message to confirm the channel was stored, in the
   log texts I was given. There is none — no line anywhere near the log
   instructions says what I would see after a successful save.

**Stuck point (marked):** I got stuck here — the one useful line says
"`log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru,
davet, sunucu, rol)", so to set a channel in English I first have to translate
the type names myself, and after doing it I have no text I can point to that
says "saved". The door to the log settings is labelled in English; what is
behind it mostly is not.

**Result: Partial (1/2).** I reached the log settings surface, its entry
labels are in English, and the command shape for choosing a channel is
visible. But choosing a channel requires Turkish type words with no English
beside them, most sub-choices have no description at all, and no saved
confirmation in English appears in the texts I was given — so I cannot verify
the save the way this task asks. Language check with no outside knowledge:
**Partially** — the missing piece is the English name of each log type (and
any confirmation wording). Steps: 3 (open setup, open the log page, try the
`<type> <#channel>` shape). Wrong turns: 1 (expected English type words such
as "message"; the list gives "mesaj").

**What I expected to see:** The type list in English — "(types: message,
voice, warning, ticket, moderation, application, invite, server, role)" —
and after setting one, a line like "✅ Moderation logs will now be posted to
#mod-log." I also expected each sub-choice to say what it does instead of
"No description."

---

## P4-6 — Find the moderation panel and warn a member, with a reason, in English

**Starting point I assumed:** A member is misbehaving in my new server. I
want to warn them once, with a reason written down, and I expect to find this
in the moderation panel.

**What I did, step by step:**

1. I opened the moderation panel with `/modpanel` (the help lists it as:
   "`f.[modpanel|mod_panel]`: Opens the button moderator control panel").
2. The panel opened in English: "**🛡️ Moderator Control Panel**" —
   "Please choose the action you want from the buttons below. Destructive
   actions go through a confirmation step."
3. I looked for a Warn button. The buttons are: "👢 Kick", "🔨 Ban",
   "🧹 Softban", "⏱️ Mute/Unmute", "✅ Unban", "🧹 Purge", "☢️ Nuke",
   "🔒 Lock / Unlock", "⏳ Slowmode". There is no Warn button. The text
   summary agrees: "Member Actions: Kick • Ban • Softban • Mute/Unmute •
   Unban" — no warning.

   **Stuck point (marked):** I got stuck here — the task says "find the
   moderation panel and warn", and the panel's own text promises "choose the
   action you want from the buttons below", but warning is simply not one of
   the actions offered. I had to leave the panel and look elsewhere.
4. In the help's Moderation pages I found: "`f.warn`: Warns a member and
   records it in the database".
5. The detailed warn page on its own is unhelpful — "No comprehensive
   description provided." with sub-choices "`warn add` - No description." —
   but the plain warn page gives the full shape:
   "**Usage:** `{prefix}warn <@member> [reason]` • `/warn user:@member
   reason:reason`" and "Warn a user and record it in the database."
   So the reason has a named place: I would type the member, then the reason.
6. I looked for what the result of a warning looks like in the texts I was
   given. No warning result message appears there — nothing I can quote
   back that says the warning was recorded, in English or otherwise.

**Result: Partial (1/2).** I opened the moderation panel and its labels are
in English, and I found the warning command and exactly where the reason
goes. But warning is not in the panel at all — the place this task sends me
first — and no result message in English is shown in the texts given to me,
so I cannot confirm the warning landed the way the task asks. Language check
with no outside knowledge: **Partially** — the command shape is present, but
only on the detailed page; the panel route is a dead end for warnings.
Steps: 3 (open panel, search help, use the warn shape). Wrong turns: 1
(the moderation panel, which offers every action except the one I needed).

**What I expected to see:** A "⚠️ Warn" button in the moderation panel
alongside Kick and Ban, opening a small form with fields "Member" and
"Reason", and afterwards a line like "⚠️ @alex has been warned. Reason:
Spamming in #genel". At minimum, the panel text "Please choose the action
you want from the buttons below" should match what the buttons actually
offer.

---

## P4-7 — How do members level up? Find where that is shown

**Starting point I assumed:** My server is new and members have started
chatting. Someone asks me "what level am I?", and I want to show them where
their level is displayed.

**What I did, step by step:**

1. I opened the tour landing panel: "**🧭 Welcome to Kumiho — Quick Tour**"
   with buttons "🔧 General", "🎮 Fun", "💰 Economy", "📈 Leveling",
   "🎫 Tickets", "🛡️ Moderation".
2. I pressed "📈 Leveling". It says: "**📈 Leveling Commands📈**" —
   "Earn XP by talking, climb the leaderboard." and lists:
   "`/rank`: Your own level card and XP status.",
   "`/leaderboard`: The server's XP leaderboard.",
   "`/level`: Button rank panel; edit your own card."
3. That already answers my question: members earn XP by talking, and `/rank`
   is where a member sees their own level card. The try-it example confirms:
   "The rank query only shows information; your XP does not change."
4. Cross-checking in the help: "`f.rank`: Shows a member's level card." and
   "`f.level`: Open the setup panel for admins; the member rank panel for
   regular members." — so as an admin, `/level` would open setup for me, not
   my rank card; `/rank` is the safe choice for showing a member's level.

**Stuck point (marked):** Only a small one — the help line for the rank card
shows the prefix form as "`{prefix}rank [@üye]`", with a Turkish word where
the member's name goes, while the slash form on the same page says
"`/rank [member]`". I used the slash form, so it did not block me, but the
Turkish parameter name is the kind of thing an English-only admin trips over.

**Result: Completed (2/2).** I reached the leveling surface in English and
can read back concrete facts: members earn XP by talking, `/rank` shows your
own level card and XP status, and `/leaderboard` shows the server ranking.
I did not confuse this with the wallet/economy surface — the tour keeps
"💰 Economy" and "📈 Leveling" as clearly separate buttons. Language check
with no outside knowledge: **Yes**. Steps: 1 (open the Leveling tour step and
read off `/rank`). Wrong turns: 0.

**What I expected to see:** What I saw. My only wish is that the prefix form
also said "[@member]" instead of "[@üye]", matching the slash form right
beside it.

---

## Closing note from me

The everyday surfaces I used most — the help pages, the tour, the moderation
panel, and every error message — speak English and tell me what to do next.
Where I failed or had to guess, it was never because a screen was missing; it
was because English text was mixed with Turkish (the language panel, the
setup menu's language row, a Turkish category in the help, Turkish log type
names, Turkish ticket buttons), because a promised action was absent (no
Warn button in the moderation panel), or because the texts simply stop
before the ending I was asked to verify (no "setup complete" message, no
"saved" confirmation for the log channel, no warning result message).
