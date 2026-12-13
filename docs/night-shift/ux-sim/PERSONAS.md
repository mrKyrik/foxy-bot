# UX-SIM2 — 5 Persona Task Sets

The tasks and success criteria that 5 personas who do not know the source code will perform with **SURFACE snapshots** (the command/panel/button/message texts visible to the user). The tasks are written so that they can be derived only from the user surface, not by looking at the product code: the text given to the persona is only the **Task** field.

## Usage rules

- The person/AI playing the simulator reads for the persona only the **Task** text. The **Success criterion** and **Trap note** are for the evaluator and are not given to the persona.
- The persona cannot use information other than the text/labels it sees in the snapshot in front of it at that moment; it cannot **invent** a command name, and it cannot be assumed to know a term that does not appear in the snapshot (see RUBRIC.md, "0 knowledge" test).
- At each step the persona states: (1) what I want to do, (2) which option I am choosing and why, (3) what I saw on screen (quote). This record is entered into the form in RUBRIC.md.
- A **Trap note** is a prediction: a forecast before the simulation that "getting stuck here is expected". If a real stuck point occurs, it is recorded with its quote; if not, the prediction failed, which is also a finding. The answer itself (the correct command/panel location) is not written into the task text in the trap note.

## P1 — Novice Member (TR)

- **Profile:** Joined the server today, sees the bot for the first time, has no technical knowledge, uses it from a phone.
- **Expectation:** "Tell me what is going on, what my first step should be, don't let me get lost."

### P1-1 Completing the tour from start to end
- **Task:** "I'm looking at this bot for the first time. I want to finish the tour introducing the server and the bot from start to end; I don't want to leave it halfway."
- **Success criterion:** Reached the surface that starts the tour, passed through all the steps in the tour in order, and saw the completion/final message displayed at the end of the tour. Closing halfway or exiting by saying "I'll look later" counts as failure.
- **Trap note:** May search for whether the tour starts from the help/command list or from a separate welcome message; may miss which button is the tour button on mobile.

### P1-2 Finding the way to earn the first money
- **Task:** "I have no money at all. I want to find what I first need to do for money to be possible in this bot, and earn my first money."
- **Success criterion:** Found an earning action (a command/button presented in the snapshot as earning), completed the action, and saw that their balance increased or read the earnings message.
- **Trap note:** May confuse whether earnings are in the shop or in a game; may find the work/reward door late by mistaking games for a "way to earn money".

### P1-3 Seeing the balance
- **Task:** "I want to see how much money I have in my wallet."
- **Success criterion:** Reached the balance/wallet surface, and could correctly read and state the amount on screen.
- **Trap note:** May confuse the balance with the level/points display and give the wrong number as the answer.

### P1-4 Seeing the level
- **Task:** "I want to learn what my level is on this server."
- **Success criterion:** Reached their own profile/level surface, and read their level and (if any) how much remains to the next level.
- **Trap note:** May look for level information on the money/wallet screen; cannot know whether the two displays are in the same panel.

### P1-5 Sending money to a friend
- **Task:** "I want to send some of my money to my friend. I want to find out how that is done."
- **Success criterion:** Reached the transfer/send-money surface, filled in the recipient and amount fields, and reached the confirmation step of the transaction (whether they confirm or not is not measured in this task; reaching the confirmation step is sufficient).
- **Trap note:** May fail to guess whether the sending action is in a command or a button panel; may confuse the field where they will type the amount with the recipient field.

### P1-6 Finding the help/command list
- **Task:** "If something comes up that I can't do, I want to look at where to get help inside the bot and which commands exist."
- **Success criterion:** Reached the help surface and verified that they opened at least one category/command list and saw what is in it.
- **Trap note:** May try to search for help by typing in the chat channel; at first glance may not understand whether help is a single command or a category menu.

### P1-7 Finding the shop
- **Task:** "When I have money, can I buy something from here? I want to find out where to look if I can."
- **Success criterion:** Reached the shop/store surface and stated that they saw the product list (buying is not required).
- **Trap note:** May look for the "Shop" naming on the profile/level screen; may not expect the place where money is spent to be separate from where it is earned.

## P2 — Server Owner (TR)

- **Profile:** Just founded the community, is not technical, wants "things to run smoothly". Uses it from the desktop.
- **Expectation:** "I don't want to learn anything technical; set it up, make it work, let me see if a problem arises."

### P2-1 Completing the setup
- **Task:** "I want to set up my server with this bot. I want to complete the setup flow from start to end."
- **Success criterion:** Reached the surface that starts setup, answered the questions/steps in the flow, and saw the closing message saying setup is finished.
- **Trap note:** Cannot know whether setup is a single-message wizard or a step-by-step panel; may miss the markers showing which step they are on.

### P2-2 Completing the log setup
- **Task:** "I want to set up a log/record channel so I can see who joins and leaves and what happens if a message is deleted."
- **Success criterion:** Reached the surface where the log setting is, chose a channel, and saw the confirmation showing the setting was saved.
- **Trap note:** May look for the setting in Discord's own audit/log screen; may assume the bot's general settings and the log setting are not in the same place.

### P2-3 Finding the moderation panel
- **Task:** "If someone breaks the rules, I want to find out from where I can intervene through the bot; I won't punish anyone now, I just want to learn where it is."
- **Success criterion:** Reached the entrance to the moderation panel and could list the action options shown when the panel opens (warning, muting etc.).
- **Trap note:** May search for punishments in the command list, thinking they are individual commands; cannot know whether the panel opens from the settings menu or from a command.

### P2-4 Setting a welcome message
- **Task:** "I want there to be a message welcoming someone newly joining the server; I want to write and set it myself."
- **Success criterion:** Reached the welcome setting, wrote a text, and saw the confirmation showing it was saved.
- **Trap note:** May think writing the message directly in the welcome channel is enough; may confuse whether the setting asks for the channel or the text and write in the wrong field.

### P2-5 Giving a helper authority
- **Task:** "I want to make a friend who will help with management tasks responsible; I want to find out how to do this from the bot's settings."
- **Success criterion:** Reached the authority/role assignment surface, reached a role or member selection step and stated what they selected (saving is not required).
- **Trap note:** May confuse the Discord role screen with the in-bot authority panel; may fail to guess where the "who counts as an administrator" setting is.

### P2-6 Understanding whether the bot is working
- **Task:** "Is the bot working right now? I want to learn how I can tell if it is not working."
- **Success criterion:** Reached the status/info/health surface and could quote the text saying the bot is in working condition.
- **Trap note:** May try to ping the bot via DM; may not expect status information to be in a separate command.

### P2-7 Understanding that a change was saved
- **Task:** "I changed a setting; I want to know whether I saved it or not, and if it was saved, how I can tell."
- **Success criterion:** Changed and saved a setting, and verified from the feedback text (saved/confirmed etc.) that the change was processed.
- **Trap note:** May not notice the save button and think it auto-saved; may miss the feedback and try to save again and again.

## P3 — Moderator (TR)

- **Profile:** Does moderation every day, wants fast and confident steps. Uses it from the desktop.
- **Expectation:** "Open the panel, do the action, see the result. Don't let me get lost in between."

### P3-1 Issuing a warning
- **Task:** "I want to warn the member who violated a rule, also writing the reason."
- **Success criterion:** Selected the warning action from the moderation panel, entered the target member and the reason, and saw the confirmation/result message showing the warning was given.
- **Trap note:** At first may not know whether a warning is given from the panel or from a command; may search for where the reason-writing field is in the step.

### P3-2 Seeing the warning history
- **Task:** "Has this member been warned before? I want to see their history."
- **Success criterion:** Reached the history viewing surface, selected/searched for the member, and verified that they saw the history record list (even if there is no record, reading the "no record" text counts as success).
- **Trap note:** May look for the history in a DM to the member; may fail to guess that history is a separate tab/button inside the panel.

### P3-3 Following the guidance on a permission error
- **Task:** "I will try an action I don't have permission for and get an error. I want to read what the error tells me to do and follow that guidance."
- **Success criterion:** Followed the guidance in the error message (the suggested command/panel/person) exactly as stated and reached the suggested target surface. If they enter trial-and-error without reading the guidance, it counts as partial (see RUBRIC.md).
- **Trap note:** May try to retry without reading the error text; may miss whether the guidance is inside the error message or beside it.

### P3-4 Opening the panel by the shortest way
- **Task:** "I just opened the session. How do I open the moderation panel by the shortest way? I want to do that directly."
- **Success criterion:** Typed the panel's entry command directly without going through the help/command list, and opened the panel. The number of steps is recorded in RUBRIC.md.
- **Trap note:** May not know whether the panel always opens the same way; may forget the opening command and search for it in the list.

### P3-5 Bulk-deleting messages
- **Task:** "I want to clean up the recent messages polluting the channel in bulk."
- **Success criterion:** Selected the bulk-delete action, determined the number to be deleted, and reached the confirmation step before the action; if there is a constraint such as a number limit, stated that they read it from the text.
- **Trap note:** May not expect a confirmation step, may search for where the number field is; may confuse deleting a single message with bulk deletion.

### P3-6 Applying a mute / timeout
- **Task:** "I want to stop a member from speaking for a while."
- **Success criterion:** Selected the mute/timeout-time action, determined the duration, and saw the message showing it was applied.
- **Trap note:** May enter the wrong duration by confusing the time unit (minute/hour/day); may look for a permanent ban and a timed mute in the same menu.

### P3-7 Seeing the record of actions taken
- **Task:** "What has been done in moderation this week? I want to look at the records."
- **Success criterion:** Reached the mod-log/history record surface and verified that they saw the record list.
- **Trap note:** May search for the record by scrolling back in the chat channel; may fail to guess that records are in a separate channel/panel.

## P4 — English Admin (EN)

- **Profile:** English-speaking, setting the server up from scratch; the whole flow must be in English.
- **Expectation:** "Everything I see — setup, panels, errors — should speak English. If I see Turkish anywhere, that's a failure to report."

### P4-1 Verify language via /language
- **Task:** "I want to make sure the bot speaks English on this server. I'll check the language setting and set it to English if it isn't already."
- **Success criterion:** Reached the /language surface, selected English (or confirmed the current language is already English from the visible state), and saw the confirmation in English.
- **Trap note:** May look for the language setting in Discord's own client settings first; may not expect a per-server vs per-user scope choice.

### P4-2 Complete the full setup in English
- **Task:** "Set up the bot on this server from scratch, start to finish — all in English."
- **Success criterion:** Started setup, progressed through every step with all visible text in English, and saw the completion message in English. One Turkish step fails the "all English" part (record it as the stuck point, see RUBRIC.md).
- **Trap note:** May not notice the step where the text switches language; later steps may be assumed English without checking.

### P4-3 Find help in English
- **Task:** "Find out which commands exist. I want the help listing, and I want it in English."
- **Success criterion:** Reached the help surface and opened at least one category/command list whose visible labels are all in English.
- **Trap note:** Category names or button labels may stay in Turkish while body text is English; the persona must check labels, not just prose.

### P4-4 Error message language
- **Task:** "I'll trigger a simple mistake (e.g. using a command wrong) and read the error. I want to know if the error tells me, in English, what to do next."
- **Success criterion:** Produced/recognized an error message that is fully in English and states the corrective next step; the persona can quote that guidance.
- **Trap note:** Error text may be half Turkish; guidance may be missing entirely (dead-end error), which the persona should report rather than guess around.

### P4-5 Set up the log channel in English
- **Task:** "Set up a logging channel so moderation actions and joins/leaves get recorded here."
- **Success criterion:** Reached the log settings surface (all labels in English), chose a channel, and saw the saved confirmation in English.
- **Trap note:** The log setting may live under a general settings panel whose headings are translated differently; channel selection may be assumed to be free text.

### P4-6 Warn a member in English
- **Task:** "Find the moderation panel and warn a member, with a reason — in English."
- **Success criterion:** Opened the moderation panel with English labels, issued a warning with a reason, and saw the result message in English.
- **Trap note:** Panel buttons may be Turkish while the surrounding text is English; the reason field's position in the flow may be unclear at first glance.

### P4-7 Leveling surface in English
- **Task:** "How do members level up on this server? Find where that is shown."
- **Success criterion:** Reached the leveling/rank surface in English and read back at least one concrete fact (own rank, how XP is earned, or a listed command).
- **Trap note:** May confuse the leveling surface with the economy/wallet surface; reward settings (if any) may be looked for in the wrong panel.

## P5 — Event Manager (TR, power user)

- **Profile:** Will set up giveaways, voice rooms, forms and level rewards; advanced user, does not read steps one by one, scans.
- **Expectation:** "The setup wizard stays in front of me, I enter the values, I see it's finished — that's all."

### P5-1 Starting a giveaway
- **Task:** "I want to start a giveaway for the weekend; I also want to determine its prize and duration."
- **Success criterion:** Reached the giveaway entry point, filled in the prize and duration fields, saw the confirmation saying the giveaway started, and verified that the giveaway message was created.
- **Trap note:** May fail to guess at which step the prize/duration/channel fields are; may search for whether to start it from the message or from a panel.

### P5-2 Setting up a private voice room
- **Task:** "I want to set up the permanent private voice room arrangement where everyone can enter and create their own private voice room."
- **Success criterion:** Reached the private voice room setup surface, made the necessary channel selection, and saw the confirmation showing setup was completed.
- **Trap note:** May think opening a normal voice channel is enough; may confuse opening a one-time room with permanent setup.

### P5-3 Creating a form
- **Task:** "I want to create an application/participation form that members will fill in; I want to add at least one question to it."
- **Success criterion:** Reached the form creation wizard, added at least one question, and saw the closing/confirmation message showing the form was finished.
- **Trap note:** If they cannot see feedback confirming their selection at the question-adding step, they may hesitate over "was it saved?" and repeat the step.

### P5-4 Determining a level reward role
- **Task:** "I want to arrange for a role to be given as a reward to a member reaching a certain level."
- **Success criterion:** Reached the level reward setting, made the level and role selection, and saw the confirmation showing the record was taken.
- **Trap note:** May not know whether the reward setting is made from the level panel or the role/authority panel; may look for a warning in the role list about whether the bot can give roles.

### P5-5 Ending a giveaway early
- **Task:** "I want to end a started giveaway before its duration ends and announce the winner."
- **Success criterion:** Found the end-giveaway action, passed the confirmation step (or saw that no confirmation was needed), and read the result message announcing the winner.
- **Trap note:** May search for whether the end control is in the giveaway message or the management panel; may fail to guess that it can be ended without waiting for the duration.

### P5-6 Setting up the suggestion collection arrangement
- **Task:** "I want to set up an arrangement where members can leave suggestions; I want to determine where the suggestions will go."
- **Success criterion:** Reached the suggestion setup/setting surface, made the channel selection, and saw the confirmation showing the arrangement is active.
- **Trap note:** May not know whether the suggestion box is a panel or a channel; may fail to guess that setup is separate from the form wizard.

### P5-7 Listing the most active members
- **Task:** "For an event reward, I want to list the most active members."
- **Success criterion:** Reached the ranking/leaderboard surface and could state the first members in the list (with name or rank information).
- **Trap note:** May search for whether the ranking comes from the level panel or a separate command; may confuse the money ranking with the level ranking.
