# User surface snapshot

This file contains everything a first-time user of the bot would see: the help menu, the step-by-step tour, every command, panel entries, sample error messages, and the language selection flow. Example server: channels #genel, #duyurular, #mod-log; roles Kurucu, Moderatör, Üye. Example bot user name: Kumiho. The pages below were rendered from the server founder's point of view; the command list includes every command a user can see.

## 1. Help menu

### Landing panel and menu controls
**❓ Interactive Help Center ❓**
Welcome! Use the selection box menu below to seamlessly flip through available toolsets and modules.

**Quick Navigation:**
Skip this menu entirely at any time using explicitly: `f.help [command]`
**Controls:**
- Select a category to view commands...
  - ⚙️ Management & Settings — 19 commands in Management & Settings.
  - 🔨 Moderation — 27 commands in Moderation.
  - 🛡️ Permissions — 5 commands in Permissions.
  - 💰 Growth & Economy — 16 commands in Growth & Economy.
  - 📝 Applications & Forms — 5 commands in Applications & Forms.
  - 🎮 Fun & Tools — 38 commands in Fun & Tools.
  - 🎉 General Tools — 11 commands in General Tools.
  - 🎙️ Private Voice Rooms — 1 commands in Private Voice Rooms.
  - 🎫 Destek ve İletişim — 1 commands in Destek ve İletişim.
  - 📜 General — 1 commands in General.
- ⬅️ Prev [disabled]
- Page 1/1 [disabled]
- ➡️ Next [disabled]
- 🤖 Add to your server (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
### Category pages
#### Management & Settings — Page 1
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.db`: Shows the database & dashboard log switches.
- `f.dblog`: Lists recent db_event_logs records.
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Management & Settings — Page 2
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.forum`: Creates and manages forum channels
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Management & Settings — Page 3
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.[language|dil]`: Open the language panel (ephemeral).
- `f.log`: Opens the log system setup panel.
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.setup`: Opens the server setup and management panel.
- `f.sync`: Syncs slash commands to this server.
- `f.[sync_roles|rol_senkronize|rolesync]`: Syncs user roles with the database (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Management & Settings — Page 4
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 1
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.automod`: Manages the auto-moderation filters.
- `f.ban`: Permanently ban a member from the server
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Manages channel commands (create, delete, nuke, slowmode)
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 2
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.kayit`: Manages record commands (list, warnings, delete-warning)
- `f.kick`: Kick a member from the server
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Opens the button moderator control panel
- `f.nuke`: Resets a channel by cloning it and deleting the old one
- `f.purge`: Bulk-deletes the given number of messages from the channel
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 3
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.ses`: Manages voice channel commands (mute, deafen, move, etc.)
- `f.[slowmode|yavasmod|slow]`: Sets the channel slowmode delay
- `f.softban`: Bans a member, deletes their recent messages, then instantly unbans
- `f.timeout`: Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- `f.unban`: Removes a banned user's server ban
- `f.untimeout`: Removes a member's timeout
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 4
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 5
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.warn`: Warns a member and records it in the database
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
*Use f.help [command] for precise argument rules.*
#### Permissions — Page 1
**🛡️ Permissions 🛡️**
**Permissions commands.**

**Command List:**
- `f.[category-permissions|kategori-izinleri]`: Syncs a category's permission overwrites to its channels / sets a role's visibility.
- `f.[command-disable|komut-kapat]`: Disables a command server-wide. (prefix)
- `f.[command-enable|komut-ac]`: Re-enables a disabled command server-wide. (prefix)
- `f.[panel-permission|panel-yetki]`: Manages web panel access permissions (prefix).
- `f.[yetki|permission]`: Manages command and panel permissions.
*Use f.help [command] for precise argument rules.*
#### Growth & Economy — Page 1
**💰 Growth & Economy 💰**
**Growth & Economy commands.**

**Command List:**
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.daily`: Claims your daily reward.
- `f.earn`: Commands to earn coins with small jobs and gathering.
- `f.[econpanel|marketpanel|pazar]`: Opens the button economy panel (buy/sell items).
- `f.farm`: Manages your virtual farm.
- `f.gamble`: Plays heads-or-tails with a bet.
*Use f.help [command] for precise argument rules.*
#### Growth & Economy — Page 2
**💰 Growth & Economy 💰**
**Growth & Economy commands.**

**Command List:**
- `f.[inventory|inv]`: Shows your inventory.
- `f.leaderboard`: Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- `f.level`: Open the setup panel for admins; the member rank panel for regular members.
- `f.[market|shop|store]`: Lists the items in the economy shop.
- `f.[pay|give]`: Sends money to another member.
- `f.perk`: Manages your purchased economy perks.
*Use f.help [command] for precise argument rules.*
#### Growth & Economy — Page 3
**💰 Growth & Economy 💰**
**Growth & Economy commands.**

**Command List:**
- `f.rank`: Shows a member's level card.
- `f.social`: Social economy commands: robbery and marriage.
- `f.[wallet|balance|bal]`: Shows your wallet and bank balance.
- `f.work`: Earns money by working.
*Use f.help [command] for precise argument rules.*
#### Applications & Forms — Page 1
**📝 Applications & Forms 📝**
**Applications & Forms commands.**

**Command List:**
- `f.[form|basvuru|app]`: Opens the form system setup panel.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 1
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.8ball`: Ask the magic 8ball a question.
- `f.bite`: Bite someone.
- `f.blush`: Blush.
- `f.boop`: Boop someone.
- `f.[cat|meow]`: Get a random cat picture.
- `f.[choose|choice]`: Let the bot choose between options.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 2
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.[coinflip|cf]`: Flip a coin.
- `f.cry`: Cry.
- `f.cuddle`: Cuddle with someone.
- `f.dance`: Dance.
- `f.[dog|woof]`: Get a random dog picture.
- `f.fact`: Get a random interesting fact.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 3
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.[funpanel|eglencepanel]`: Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- `f.highfive`: High-five someone.
- `f.[howaustic|howautistic]`: Measure how autistic someone is.
- `f.howgay`: Measure how gay someone is.
- `f.hug`: Hug someone.
- `f.iq`: Measure someone's IQ.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 4
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.joke`: Get a random joke.
- `f.kiss`: Kiss someone.
- `f.laugh`: Laugh.
- `f.lick`: Lick someone.
- `f.love`: Measures the love between two users.
- `f.meme`: Get a random meme from Reddit.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 5
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.mock`: Mock a user's message.
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- `f.pat`: Pat someone.
- `f.poke`: Poke someone.
- `f.punch`: Punch someone.
- `f.[rage|ragebait|rb]`: Gives ragebait points to a user.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 6
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.[roll|dice]`: Roll a dice.
- `f.rps`: Play Rock Paper Scissors.
- `f.say`: Make the bot say something.
- `f.slap`: Slap someone.
- `f.tickle`: Tickle someone.
- `f.trivia`: Play a trivia question.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 7
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.wave`: Wave at someone.
- `f.yeet`: Yeet someone.
*Use f.help [command] for precise argument rules.*
#### General Tools — Page 1
**🎉 General Tools 🎉**
**General Tools commands.**

**Command List:**
- `f.[about|botinfo|stats]`: Shows the bot's version, latency and system usage info.
- `f.[avatar|pfp|profile picture]`: Shows a user's avatar.
- `f.banner`: Shows a user's profile banner image.
- `f.[giveaway|gway|cekilis]`: Starts and manages giveaways.
- `f.[giveawaypanel|cekilispanel]`: Opens the giveaway start panel.
- `f.[oneripanel|suggestpanel]`: Opens a panel to list pending suggestions in a select menu and approve, reject or consider them.
*Use f.help [command] for precise argument rules.*
#### General Tools — Page 2
**🎉 General Tools 🎉**
**General Tools commands.**

**Command List:**
- `f.owners`: Lists the bot owners.
- `f.ping`: Measures the bot's response latency.
- `f.[suggest|oneri]`: Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.
- `f.[tur|yardim-panel|rehber|baslangic]`: Opens the button help tour for new members.
- `f.[userinfo|ui|whois]`: Shows detailed information about a user.
*Use f.help [command] for precise argument rules.*
#### Private Voice Rooms — Page 1
**🎙️ Private Voice Rooms 🎙️**
**Private Voice Rooms commands.**

**Command List:**
- `f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system.
*Use f.help [command] for precise argument rules.*
#### Destek ve İletişim — Page 1
**🎫 Destek ve İletişim 🎫**
**Destek ve İletişim commands.**

**Command List:**
- `f.[ticket|bilet]`: Opens the support ticket setup panel.
*Use f.help [command] for precise argument rules.*
#### General — Page 1
**📜 General 📜**
**General commands.**

**Command List:**
- `f.[help|h]`: Opens the help panel.
*Use f.help [command] for precise argument rules.*
### Category detail pages
**📜 ApplicationEvents 📜**
**Captures application outcomes (tag changes) in forum channels and posts them to the application log channel.**

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.db`: Shows the database & dashboard log switches.
- `f.dblog`: Lists recent db_event_logs records.

**💰 Growth & Economy 💰**
**Persistent economy game: wallet, bank, inventory, gambling, farm and perks.**
- `f.daily`: Claims your daily reward.
- `f.earn`: Commands to earn coins with small jobs and gathering.
- `f.[econpanel|marketpanel|pazar]`: Opens the button economy panel (buy/sell items).
- `f.farm`: Manages your virtual farm.
- `f.gamble`: Plays heads-or-tails with a bet.
- `f.[inventory|inv]`: Shows your inventory.
- `f.[market|shop|store]`: Lists the items in the economy shop.
- `f.[pay|give]`: Sends money to another member.
- `f.perk`: Manages your purchased economy perks.
- `f.social`: Social economy commands: robbery and marriage.
- `f.[wallet|balance|bal]`: Shows your wallet and bank balance.
- `f.work`: Earns money by working.

**📝 Applications & Forms 📝**
*No category description specified.*
- `f.[form|basvuru|app]`: Opens the form system setup panel.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.forum`: Creates and manages forum channels
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.

**🎮 Fun & Tools 🎮**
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

**🎉 General Tools 🎉**
*No category description specified.*
- `f.[giveaway|gway|cekilis]`: Starts and manages giveaways.
- `f.[giveawaypanel|cekilispanel]`: Opens the giveaway start panel.

**📜 InviteEvents 📜**
**Manages invite tracking and keeps the invite log (davet_channel).**

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[language|dil]`: Open the language panel (ephemeral).

**⭐ Growth & Economy ⭐**
*No category description specified.*
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard`: Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- `f.level`: Open the setup panel for admins; the member rank panel for regular members.
- `f.rank`: Shows a member's level card.

**📜 Members 📜**
**Member leave/join events and role management.**

**📜 Messages 📜**
**Captures and logs message deletion and edit events.**

**🔨 Moderation 🔨**
**Server moderation commands. Every action is logged to the database.**
- `f.ban`: Permanently ban a member from the server
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Manages channel commands (create, delete, nuke, slowmode)
- `f.kayit`: Manages record commands (list, warnings, delete-warning)
- `f.kick`: Kick a member from the server
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Opens the button moderator control panel
- `f.nuke`: Resets a channel by cloning it and deleting the old one
- `f.purge`: Bulk-deletes the given number of messages from the channel
- `f.ses`: Manages voice channel commands (mute, deafen, move, etc.)
- `f.[slowmode|yavasmod|slow]`: Sets the channel slowmode delay
- `f.softban`: Bans a member, deletes their recent messages, then instantly unbans
- `f.timeout`: Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- `f.unban`: Removes a banned user's server ban
- `f.untimeout`: Removes a member's timeout
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
- `f.warn`: Warns a member and records it in the database
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).

**📜 ModerationEvents 📜**
**Captures manual (right-click) moderation actions from the audit log and logs them.**

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response

**📜 OfflineForms 📜**
*No category description specified.*

**🧭 General Tools 🧭**
**Button help tour (f.tur / /tur).**
- `f.[tur|yardim-panel|rehber|baslangic]`: Opens the button help tour for new members.

**📜 OnboardingEvents 📜**
**Yeni üye karşılama olayları.**

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.sync`: Syncs slash commands to this server.
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).

**🛡️ Permissions 🛡️**
*No category description specified.*
- `f.[category-permissions|kategori-izinleri]`: Syncs a category's permission overwrites to its channels / sets a role's visibility.
- `f.[command-disable|komut-kapat]`: Disables a command server-wide. (prefix)
- `f.[command-enable|komut-ac]`: Re-enables a disabled command server-wide. (prefix)
- `f.[panel-permission|panel-yetki]`: Manages web panel access permissions (prefix).
- `f.[yetki|permission]`: Manages command and panel permissions.

**🎙️ Private Voice Rooms 🎙️**
*No category description specified.*
- `f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system.

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[sync_roles|rol_senkronize|rolesync]`: Syncs user roles with the database (legacy prefix path).

**📜 ServerEvents 📜**
**Captures server and moderator events and forwards them to log channels.**

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.log`: Opens the log system setup panel.

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.setup`: Opens the server setup and management panel.

**💡 General Tools 💡**
*No category description specified.*
- `f.[oneripanel|suggestpanel]`: Opens a panel to list pending suggestions in a select menu and approve, reject or consider them.
- `f.[suggest|oneri]`: Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.

**🎫 Destek ve İletişim 🎫**
*No category description specified.*
- `f.[ticket|bilet]`: Opens the support ticket setup panel.

**🔧 General Tools 🔧**
*No category description specified.*
- `f.[about|botinfo|stats]`: Shows the bot's version, latency and system usage info.
- `f.[avatar|pfp|profile picture]`: Shows a user's avatar.
- `f.banner`: Shows a user's profile banner image.
- `f.owners`: Lists the bot owners.
- `f.ping`: Measures the bot's response latency.
- `f.[userinfo|ui|whois]`: Shows detailed information about a user.

**📜 VoiceEvents 📜**
**Logs voice join/leave/channel-switch events and computes durations.**

### Group pages
#### `f.automod`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

#### `f.ban`
**🔨 BAN 🔨**
Permanently ban a member from the server
- Base Group Signature: ```json
f.ban```
- Available Subcommands: `ban ban` - Permanently ban a member from the server
`ban softban` - Bans a member, deletes their recent messages, then instantly unbans
`ban unban` - Removes a banned user's server ban

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Syncs a category's permission overwrites to its channels / sets a role's visibility.
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri]```
- Available Subcommands: `category-permissions set-role` - Applies a role's visibility overwrite to the category and all channels under it.
`category-permissions sync` - Syncs slash commands to this server.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db`
**⚙️ DB ⚙️**
Shows the database & dashboard log switches.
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
`db warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.earn`
**💰 EARN 💰**
Commands to earn coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn```
- Available Subcommands: `earn beg` - Earns a small amount of money by begging.
`earn crime` - Earns money by committing a high-risk crime.
`earn fish` - Catches fish and adds them to your inventory.
`earn hunt` - Hunts and adds game to your inventory.
`earn mine` - Mines and adds ore to your inventory.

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
- Base Group Signature: ```json
f.[form|basvuru|app]```
- Available Subcommands: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Creates a new custom form (log, role application, or confession form).
`form sil` - Permanently deletes the given text channel

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Creates and manages forum channels
- Base Group Signature: ```json
f.forum```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.gamble`
**💰 GAMBLE 💰**
Plays heads-or-tails with a bet.
- Base Group Signature: ```json
f.gamble```
- Available Subcommands: `gamble blackjack` - Plays blackjack.
`gamble gamble` - Plays heads-or-tails with a bet.
`gamble highlow` - Plays the high-low card game.
`gamble roulette` - Plays roulette.
`gamble scratch` - Opens a scratch card.
`gamble slots` - Plays the slot machine with a bet.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Starts and manages giveaways.
- Base Group Signature: ```json
f.[giveaway|gway|cekilis]```
- Available Subcommands: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Picks a new winner for a finished giveaway.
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
Manages channel commands (create, delete, nuke, slowmode)
- Base Group Signature: ```json
f.kanal```
- Available Subcommands: `kanal nuke` - Resets a channel by cloning it and deleting the old one
`kanal olustur` - Creates a new text channel in the server
`kanal sil` - Permanently deletes the given text channel
`kanal slowmode` - Sets the channel slowmode delay

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Manages record commands (list, warnings, delete-warning)
- Base Group Signature: ```json
f.kayit```
- Available Subcommands: `kayit liste` - Lists the server's moderation action history.
`kayit uyari-sil` - Deletes a single warning record from the system
`kayit uyarilar` - Lists a member's warning records

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- Base Group Signature: ```json
f.leaderboard```
- Available Subcommands: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.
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
`level rank_color` - Changes your rank theme color.
`level remove` - Manually removes XP from a member.
`level reward_add` - Defines a role reward for a level.
`level reward_list` - Lists the defined level role rewards.
`level reward_remove` - Removes a level's role reward.
`level xp_rate_set` - Set the per-message XP range for the server.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log`
**⚙️ LOG ⚙️**
Opens the log system setup panel.
- Base Group Signature: ```json
f.log```
- Available Subcommands: `log app` - No description.
`log invite` - No description.
`log mod` - No description.
`log role` - No description.
`log server` - No description.
`log set` - Sets the channel for a log type.
`log text` - No description.
`log ticket` - No description.
`log voice` - No description.
`log warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.market`
**💰 MARKET 💰**
Lists the items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store]```
- Available Subcommands: `market buy` - Buys an item from the shop.
`market sell` - Sells an item from your inventory.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.nsfw`
**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response

#### `f.owner`
**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.sync`: Syncs slash commands to this server.
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Manages web panel access permissions (prefix).
- Base Group Signature: ```json
f.[panel-permission|panel-yetki]```
- Available Subcommands: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Shortcut Aliases: `panel-yetki`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.perk`
**💰 PERK 💰**
Manages your purchased economy perks.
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
`rage set` - Sets the channel for the specified log type (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).

- Shortcut Aliases: `ragebait` `rb`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ses`
**🔨 SES 🔨**
Manages voice channel commands (mute, deafen, move, etc.)
- Base Group Signature: ```json
f.ses```
- Available Subcommands: `ses deafen` - Deafens a member in a voice channel
`ses disconnect` - Disconnects a member from their voice channel
`ses move` - Moves a member to another voice channel
`ses mute` - Mutes a member in a voice channel
`ses undeafen` - Removes a member's voice deafen
`ses unmute` - Removes a member's voice mute

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Opens the server setup and management panel.
- Base Group Signature: ```json
f.setup```
- Available Subcommands: `setup sync-roles` - Syncs member roles with the database.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social```
- Available Subcommands: `social divorce` - Ends your marriage.
`social marry` - Proposes marriage to a member.
`social rob` - Attempts to rob another member.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.suggest`
**💡 SUGGEST 💡**
Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.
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
`ticket setup` - Opens the server setup and management panel.

- Shortcut Aliases: `bilet`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- Base Group Signature: ```json
f.timeout```
- Available Subcommands: `timeout timeout` - Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
`timeout untimeout` - Removes a member's timeout

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.wallet`
**💰 WALLET 💰**
Shows your wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal]```
- Available Subcommands: `wallet cooldowns` - Shows your economy cooldowns.
`wallet deposit` - Deposits money from your wallet to your bank.
`wallet leaderboard` - Lists the richest members of the server.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Withdraws money from your bank to your wallet.

- Shortcut Aliases: `balance` `bal`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Manages command and panel permissions.
- Base Group Signature: ```json
f.[yetki|permission]```
- Available Subcommands: `yetki komut-ac` - Re-enables a disabled command server-wide.
`yetki komut-kapat` - Disables a command server-wide.
`yetki liste` - Lists this server's custom command permissions.
`yetki panel-ekle` - Grants web panel access to a role or member.
`yetki panel-liste` - Lists people and roles with web panel access.
`yetki panel-sil` - Removes a role or member's web panel access.
`yetki rol-ekle` - Grants a role permission to use a command.
`yetki rol-kaldir` - Removes a role's permission for a command.

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*


## 2. Tour: step by step

### Welcome message for a new member
**🎉 Welcome to Example Community, alex!**
I'm **Kumiho** 🤖 I'm here to help you manage the community, have fun and level up.

👇 **Pick a category** — let me show you the commands for you. Then you can look at a safe example with the **Try Example** button.

🔒 Don't worry: only **you** see the answers when you press the buttons; nothing is written to the channel.

Tip: just type `/` and pick the command name; no long typing needed.
*Answers are only visible to you • Kumiho Tour*
### Tour landing panel
**🧭 Welcome to Kumiho — Quick Tour**
No need to worry: pick a category from the buttons below, see what the commands do, then look at a safe example with **Try Example**.

🔒 All answers in this panel are visible **only to you** (ephemeral). Nothing breaks even if you press the wrong button; you can return anytime with **↩️ Categories**.

For a detailed list, `f.help` is also there.
*Answers are only visible to you • Kumiho Tour*
**Controls:**
- 🔧 General
- 🎮 Fun
- 💰 Economy
- 📈 Leveling
- 🎫 Tickets
- 🛡️ Moderation
- 🤖 Add to your server (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
### Category step: 🔧
**🔧 General Commands🔧**
Safe information about the bot's status and your own profile.
- `/ping`: Bot response latency — harmless, try it right away.
- `/about`: The bot's version and status.
- `/avatar`: See your own avatar enlarged.
- `/userinfo`: Your join date and roles.
- `/owners`: Who are the bot owners?
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- ➡️ Next
- ↩️ Categories
### Try-it demo step: 🔧
**▶️ Try Example: 🔧 General**
You can type like this:
```
/ping
```
This example only shows you the bot's latency; it sends nothing to anyone.
- 🏓 Bot latency (live): `42 ms`
- Status: 🟢 Online
*This preview is only visible to you • Kumiho Tour*
### Category step: 🎮
**🎮 Fun Commands🎮**
Ask questions, get fortunes, see memes — all for fun.
- `/8ball`: Fortune answers to yes/no questions.
- `/trivia`: A trivia question.
- `/joke`: A random joke.
- `/meme`: See a random meme.
- `/dog`: A random dog photo.
- `/cat`: A random cat photo.
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- ➡️ Next
- ↩️ Categories
### Try-it demo step: 🎮
**▶️ Try Example: 🎮 Fun**
You can type like this:
```
/8ball yarın hava güzel mi?
```
Try it by writing your own question; the answer comes from the bot's fortune list, harmless to you.
*This preview is only visible to you • Kumiho Tour*
### Category step: 💰
**💰 Economy Commands💰**
Earn virtual money, see your balance. Not real money.
- `/daily`: Claim your daily reward.
- `/wallet`: See your own balance (you can look at others' too).
- `/work`: Work and earn virtual money.
- `/profile`: Your economy profile and statistics.
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- ➡️ Next
- ↩️ Categories
### Try-it demo step: 💰
**▶️ Try Example: 💰 Economy**
You can type like this:
```
/wallet
```
The balance query only shows information; it spends no money.
*This preview is only visible to you • Kumiho Tour*
### Category step: 📈
**📈 Leveling Commands📈**
Earn XP by talking and climb the leaderboard. XP is points you collect as you chat; gather XP to level up.
- `/rank`: Your own level card and XP status.
- `/leaderboard xp`: The server's XP leaderboard.
- `/level`: Button rank panel; edit your own card.
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- ➡️ Next
- ↩️ Categories
### Try-it demo step: 📈
**▶️ Try Example: 📈 Leveling**
You can type like this:
```
/rank
```
The rank query only shows information; your XP does not change.
*This preview is only visible to you • Kumiho Tour*
### Category step: 🎫
**🎫 Tickets Commands🎫**
You can open a support ticket to get help.
- `/ticket`: Ticket system info: how to open a ticket, who helps.
- `/ticket setup`: Sends the ticket panel to the channel for admins (permission required).
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- ➡️ Next
- ↩️ Categories
### Try-it demo step: 🎫
**▶️ Try Example: 🎫 Tickets**
You can type like this:
```
/ticket
```
This command only shows information. Tickets are opened with the button on the panel.
*This preview is only visible to you • Kumiho Tour*
### Category step: 🛡️
**🛡️ Moderation Commands🛡️**
Only authorized members use this; if you don't have permission the bot will say so, don't worry.
- `f.modpanel`: Button moderation panel (permission required).
- `/kick`: Remove a member from the server (permission required).
- `/ban`: Ban a member (permission required).
- `/purge`: Bulk-delete messages (permission required).
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- 🎉 Finish Tour
- ↩️ Categories
### Try-it demo step: 🛡️
**▶️ Try Example: 🛡️ Moderation**
You can type like this:
```
f.modpanel
```
Opening the panel alone affects nobody; actions go through separate confirmation steps.
*This preview is only visible to you • Kumiho Tour*

## 3. All commands (prefix + slash)

Each command is shown exactly as on its help page: name, description, syntax, and shortcuts when present. A slash usage line is added when the command also exists as a slash command.

#### `f.8ball`
**🎮 8ball 🎮**
Ask the magic 8ball a question.

**Usage:** `{prefix}8ball`
- Syntax Format: ```
f.8ball```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/8ball <soru>`
- **Example result (static fixture):**
  - **🎱 8-ball**
  - - The ball says: Yes.

#### `f.about`
**🔧 about 🔧**
Shows the bot's version, latency and system usage info.
- Syntax Format: ```
f.[about|botinfo|stats]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `botinfo` `stats`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🤖 Kumiho**
  - - Version and system info shown.

#### `f.automod`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod` ran successfully and its result was shown.

#### `f.automod antilink`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antilink [action]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod antilink` ran successfully and its result was shown.

#### `f.automod antiprofanity`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antiprofanity [action]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod antiprofanity` ran successfully and its result was shown.

#### `f.automod antispam`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antispam [action]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod antispam` ran successfully and its result was shown.

#### `f.automod antizalgo`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antizalgo [action]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod antizalgo` ran successfully and its result was shown.

#### `f.automod whitelist`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod whitelist`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod whitelist` ran successfully and its result was shown.

#### `f.automod whitelist add`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod whitelist add [domain]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod whitelist add` ran successfully and its result was shown.

#### `f.automod whitelist remove`
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod whitelist remove [domain]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `automod whitelist remove` ran successfully and its result was shown.

#### `f.avatar`
**🔧 avatar 🔧**
Shows a user's avatar.
- Syntax Format: ```
f.[avatar|pfp|profile picture]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `pfp` `profile picture`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🖼️ Avatar**
  - - alex's avatar was shown.

#### `f.ban`
**🔨 BAN 🔨**
Permanently ban a member from the server
- Base Group Signature: ```json
f.ban```
- Available Subcommands: `ban ban` - Permanently ban a member from the server
`ban softban` - Bans a member, deletes their recent messages, then instantly unbans
`ban unban` - Removes a banned user's server ban

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ban`
- **Example result (static fixture):**
  - **🔨 Member banned**
  - - alex was banned from the server. Reason: example reason

#### `f.ban ban`
**🔨 ban 🔨**
Permanently ban a member from the server
- Syntax Format: ```
f.ban```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban ban [user] [reason]`
- **Example result (static fixture):**
  - **🔨 Member banned**
  - - alex was banned from the server. Reason: example reason

#### `f.ban softban`
**🔨 softban 🔨**
Bans a member, deletes their recent messages, then instantly unbans
- Syntax Format: ```
f.softban```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban softban [user] [days] [reason]`
- **Example result (static fixture):**
  - **🔨 Member banned**
  - - alex was banned from the server. Reason: example reason

#### `f.ban unban`
**🔨 unban 🔨**
Removes a banned user's server ban
- Syntax Format: ```
f.unban```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban unban <user_id> [reason]`
- **Example result (static fixture):**
  - **🔨 Member banned**
  - - alex was banned from the server. Reason: example reason

#### `f.banner`
**🔧 banner 🔧**
Shows a user's profile banner image.
- Syntax Format: ```
f.banner```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `banner` ran successfully and its result was shown.

#### `f.bite`
**🎮 bite 🎮**
Bite someone.

**Usage:** `{prefix}bite`
- Syntax Format: ```
f.bite```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `bite` ran; a fun result was shown.

#### `f.blush`
**🎮 blush 🎮**
Blush.

**Usage:** `{prefix}blush`
- Syntax Format: ```
f.blush```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `blush` ran; a fun result was shown.

#### `f.boop`
**🎮 boop 🎮**
Boop someone.

**Usage:** `{prefix}boop`
- Syntax Format: ```
f.boop```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `boop` ran; a fun result was shown.

#### `f.botban`
**⚙️ botban ⚙️**
Bans a user from using the bot (legacy prefix path).
- Syntax Format: ```
f.[botban|banbot]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `banbot`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `botban` ran successfully and its result was shown.

#### `f.botunban`
**⚙️ botunban ⚙️**
Removes a user's bot ban (legacy prefix path).
- Syntax Format: ```
f.[botunban|unbanbot]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `unbanbot`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `botunban` ran successfully and its result was shown.

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`
- Syntax Format: ```
f.[carpanpanel|multiplierpanel|carpan_panel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `multiplierpanel` `carpan_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⭐ Level**
  - - `carpanpanel` completed; XP and level info updated.

#### `f.cat`
**🎮 cat 🎮**
Get a random cat picture.

**Usage:** `{prefix}cat`
- Syntax Format: ```
f.[cat|meow]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `meow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/cat`
- **Example result (static fixture):**
  - **🐱 Cat**
  - - A random cat image was sent.

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Syncs a category's permission overwrites to its channels / sets a role's visibility.
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri]```
- Available Subcommands: `category-permissions set-role` - Applies a role's visibility overwrite to the category and all channels under it.
`category-permissions sync` - Syncs slash commands to this server.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/category-permissions`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `category-permissions` was applied and logged to #mod-log.

#### `f.category-permissions set-role`
**🛡️ set-role 🛡️**
Applies a role's visibility overwrite to the category and all channels under it.
- Syntax Format: ```
f.[set-role|rol-ayarla|set_role]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `rol-ayarla` `set_role`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/category-permissions set-role <kategori> <rol> <gorunum>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `category-permissions set-role` was applied and logged to #mod-log.

#### `f.category-permissions sync`
**🛡️ sync 🛡️**
Syncs slash commands to this server.
- Syntax Format: ```
f.[sync|senkronize|senkron]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `senkronize` `senkron`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/category-permissions sync <kategori>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `category-permissions sync` was applied and logged to #mod-log.

#### `f.choose`
**🎮 choose 🎮**
Let the bot choose between options.

**Usage:** `{prefix}choose`
- Syntax Format: ```
f.[choose|choice]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `choice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/choose <secenekler>`
- **Example result (static fixture):**
  - **🎲 Choice**
  - - Chosen: pizza

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- Syntax Format: ```
f.clearwarn```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Warnings cleared**
  - - alex's warnings were deleted.

#### `f.coinflip`
**🎮 coinflip 🎮**
Flip a coin.

**Usage:** `{prefix}coinflip`
- Syntax Format: ```
f.[coinflip|cf]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `cf`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/coinflip`
- **Example result (static fixture):**
  - **🪙 Coin flip**
  - - Result: Heads

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Disables a command server-wide. (prefix)
- Syntax Format: ```
f.[command-disable|komut-kapat]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `komut-kapat`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `command-disable` was applied and logged to #mod-log.

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Re-enables a disabled command server-wide. (prefix)
- Syntax Format: ```
f.[command-enable|komut-ac]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `komut-ac`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `command-enable` was applied and logged to #mod-log.

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).
- Syntax Format: ```
f.create_channel```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `create_channel` was applied and logged to #mod-log.

#### `f.cry`
**🎮 cry 🎮**
Cry.

**Usage:** `{prefix}cry`
- Syntax Format: ```
f.cry```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `cry` ran; a fun result was shown.

#### `f.cuddle`
**🎮 cuddle 🎮**
Cuddle with someone.

**Usage:** `{prefix}cuddle`
- Syntax Format: ```
f.cuddle```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `cuddle` ran; a fun result was shown.

#### `f.daily`
**💰 daily 💰**
Claims your daily reward.
- Syntax Format: ```
f.daily```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/daily`
- **Example result (static fixture):**
  - **🎁 Daily reward**
  - - **+500** coins added to your account. Come back tomorrow!

#### `f.dance`
**🎮 dance 🎮**
Dance.

**Usage:** `{prefix}dance`
- Syntax Format: ```
f.dance```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `dance` ran; a fun result was shown.

#### `f.db`
**⚙️ DB ⚙️**
Shows the database & dashboard log switches.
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
`db warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db` was applied and logged to #mod-log.

#### `f.db app`
**⚙️ APP ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.app```
- Available Subcommands: `app accept` - No description.
`app create` - No description.
`app reject` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db app` was applied and logged to #mod-log.

#### `f.db app accept`
**⚙️ accept ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.accept```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db app accept` was applied and logged to #mod-log.

#### `f.db app create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db app create` was applied and logged to #mod-log.

#### `f.db app reject`
**⚙️ reject ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.reject```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db app reject` was applied and logged to #mod-log.

#### `f.db invite`
**⚙️ INVITE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.invite```
- Available Subcommands: `invite create` - No description.
`invite use` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db invite` was applied and logged to #mod-log.

#### `f.db invite create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db invite create` was applied and logged to #mod-log.

#### `f.db invite use`
**⚙️ use ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.use```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db invite use` was applied and logged to #mod-log.

#### `f.db mod`
**⚙️ MOD ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.mod```
- Available Subcommands: `mod channel` - No description.
`mod msg` - No description.
`mod role` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db mod` was applied and logged to #mod-log.

#### `f.db mod channel`
**⚙️ channel ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.channel```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db mod channel` was applied and logged to #mod-log.

#### `f.db mod msg`
**⚙️ msg ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.msg```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db mod msg` was applied and logged to #mod-log.

#### `f.db mod role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db mod role` was applied and logged to #mod-log.

#### `f.db role`
**⚙️ ROLE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.role```
- Available Subcommands: `role add` - No description.
`role remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db role` was applied and logged to #mod-log.

#### `f.db role add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db role add` was applied and logged to #mod-log.

#### `f.db role remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db role remove` was applied and logged to #mod-log.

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
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db server` was applied and logged to #mod-log.

#### `f.db server emoji`
**⚙️ emoji ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.emoji```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db server emoji` was applied and logged to #mod-log.

#### `f.db server perm`
**⚙️ perm ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.perm```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db server perm` was applied and logged to #mod-log.

#### `f.db server role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db server role` was applied and logged to #mod-log.

#### `f.db server update`
**⚙️ update ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.update```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db server update` was applied and logged to #mod-log.

#### `f.db text`
**⚙️ TEXT ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.text```
- Available Subcommands: `text delete` - No description.
`text edit` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db text` was applied and logged to #mod-log.

#### `f.db text delete`
**⚙️ delete ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.delete```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db text delete` was applied and logged to #mod-log.

#### `f.db text edit`
**⚙️ edit ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.edit```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db text edit` was applied and logged to #mod-log.

#### `f.db ticket`
**⚙️ TICKET ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.ticket```
- Available Subcommands: `ticket close` - No description.
`ticket create` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db ticket` was applied and logged to #mod-log.

#### `f.db ticket close`
**⚙️ close ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.close```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db ticket close` was applied and logged to #mod-log.

#### `f.db ticket create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db ticket create` was applied and logged to #mod-log.

#### `f.db voice`
**⚙️ VOICE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.voice```
- Available Subcommands: `voice join` - No description.
`voice stream` - No description.
`voice switch` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db voice` was applied and logged to #mod-log.

#### `f.db voice join`
**⚙️ join ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.join```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db voice join` was applied and logged to #mod-log.

#### `f.db voice stream`
**⚙️ stream ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.stream```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db voice stream` was applied and logged to #mod-log.

#### `f.db voice switch`
**⚙️ switch ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.switch```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db voice switch` was applied and logged to #mod-log.

#### `f.db warn`
**⚙️ WARN ⚙️**
Warns a member and records it in the database
- Base Group Signature: ```json
f.warn```
- Available Subcommands: `warn add` - No description.
`warn remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db warn` was applied and logged to #mod-log.

#### `f.db warn add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db warn add` was applied and logged to #mod-log.

#### `f.db warn remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db warn remove` was applied and logged to #mod-log.

#### `f.dblog`
**⚙️ dblog ⚙️**
Lists recent db_event_logs records.
- Syntax Format: ```
f.dblog```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `dblog` was applied and logged to #mod-log.

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).
- Syntax Format: ```
f.delete_channel```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `delete_channel` was applied and logged to #mod-log.

#### `f.dog`
**🎮 dog 🎮**
Get a random dog picture.

**Usage:** `{prefix}dog`
- Syntax Format: ```
f.[dog|woof]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `woof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/dog`
- **Example result (static fixture):**
  - **🐶 Dog**
  - - A random dog image was sent.

#### `f.earn`
**💰 EARN 💰**
Commands to earn coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn```
- Available Subcommands: `earn beg` - Earns a small amount of money by begging.
`earn crime` - Earns money by committing a high-risk crime.
`earn fish` - Catches fish and adds them to your inventory.
`earn hunt` - Hunts and adds game to your inventory.
`earn mine` - Mines and adds ore to your inventory.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/earn`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn` completed; your balance was updated.

#### `f.earn beg`
**💰 beg 💰**
Earns a small amount of money by begging.
- Syntax Format: ```
f.beg```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn beg`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn beg` completed; your balance was updated.

#### `f.earn crime`
**💰 crime 💰**
Earns money by committing a high-risk crime.
- Syntax Format: ```
f.crime```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn crime`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn crime` completed; your balance was updated.

#### `f.earn fish`
**💰 fish 💰**
Catches fish and adds them to your inventory.
- Syntax Format: ```
f.fish```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn fish`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn fish` completed; your balance was updated.

#### `f.earn hunt`
**💰 hunt 💰**
Hunts and adds game to your inventory.
- Syntax Format: ```
f.hunt```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn hunt`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn hunt` completed; your balance was updated.

#### `f.earn mine`
**💰 mine 💰**
Mines and adds ore to your inventory.
- Syntax Format: ```
f.mine```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn mine`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn mine` completed; your balance was updated.

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Bans a user from the economy system (legacy prefix path).
- Syntax Format: ```
f.[ecoban|economyban]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `economyban`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `ecoban` ran successfully and its result was shown.

#### `f.econpanel`
**💰 econpanel 💰**
Opens the button economy panel (buy/sell items).
- Syntax Format: ```
f.[econpanel|marketpanel|pazar]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `marketpanel` `pazar`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **💰 Economy**
  - - `econpanel` completed; your balance was updated.

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Removes a user's economy ban (legacy prefix path).
- Syntax Format: ```
f.[ecounban|economyunban]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `economyunban`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `ecounban` ran successfully and its result was shown.

#### `f.fact`
**🎮 fact 🎮**
Get a random interesting fact.

**Usage:** `{prefix}fact`
- Syntax Format: ```
f.fact```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📚 Fact**
  - - A random fact was sent.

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
- Slash usage: `/farm`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `farm` completed; your balance was updated.

#### `f.farm harvest`
**💰 harvest 💰**
Harvests ripe crops.

Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
- Syntax Format: ```
f.harvest```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm harvest`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `farm harvest` completed; your balance was updated.

#### `f.farm plant`
**💰 plant 💰**
Plants seeds in your farm.

Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
- Syntax Format: ```
f.plant```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm plant [urun]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `farm plant` completed; your balance was updated.

#### `f.farm status`
**💰 status 💰**
Shows your farm status.

Usage: `/farm status` (prefix: `{prefix}farm status`)
- Syntax Format: ```
f.status```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm status`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `farm status` completed; your balance was updated.

#### `f.farm water`
**💰 water 💰**
Waters your farm.

Usage: `/farm water` (prefix: `{prefix}farm water`)
- Syntax Format: ```
f.water```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm water`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `farm water` completed; your balance was updated.

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.
- Base Group Signature: ```json
f.[form|basvuru|app]```
- Available Subcommands: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Creates a new custom form (log, role application, or confession form).
`form sil` - Permanently deletes the given text channel

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/form`
- **Example result (static fixture):**
  - **📋 Application**
  - - `form` completed; application status updated.

#### `f.form mesaj`
**📝 mesaj 📝**
Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`
- Syntax Format: ```
f.[mesaj|send_message]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `send_message`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form mesaj <form_id>`
- **Example result (static fixture):**
  - **📋 Application**
  - - `form mesaj` completed; application status updated.

#### `f.form olustur`
**📝 olustur 📝**
Creates a new custom form (log, role application, or confession form).
- Syntax Format: ```
f.[olustur|create]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `create`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`
- **Example result (static fixture):**
  - **📋 Application**
  - - `form olustur` completed; application status updated.

#### `f.form sil`
**📝 sil 📝**
Permanently deletes the given text channel
- Syntax Format: ```
f.[sil|delete]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `delete`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form sil <form_id>`
- **Example result (static fixture):**
  - **📋 Application**
  - - `form sil` completed; application status updated.

#### `f.form_create`
**📝 form_create 📝**
Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`
- Syntax Format: ```
f.[form_create|form_olustur]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `form_olustur`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📋 Application**
  - - `form_create` completed; application status updated.

#### `f.form_delete`
**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`
- Syntax Format: ```
f.[form_delete|form_sil]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `form_sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📋 Application**
  - - `form_delete` completed; application status updated.

#### `f.form_send_message`
**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`
- Syntax Format: ```
f.[form_send_message|form_mesaji_gonder]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `form_mesaji_gonder`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📋 Application**
  - - `form_send_message` completed; application status updated.

#### `f.formpanel`
**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`
- Syntax Format: ```
f.[formpanel|form_panel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `form_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📋 Application**
  - - `formpanel` completed; application status updated.

#### `f.forum`
**⚙️ FORUM ⚙️**
Creates and manages forum channels
- Base Group Signature: ```json
f.forum```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/forum`
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum` ran successfully and its result was shown.

#### `f.forum create`
**⚙️ create ⚙️**
Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[create|olustur]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `olustur`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum create <isim>`
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum create` ran successfully and its result was shown.

#### `f.forum delete`
**⚙️ delete ⚙️**
Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[delete|sil]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum delete <forum>`
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum delete` ran successfully and its result was shown.

#### `f.forum post`
**⚙️ post ⚙️**
Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[post|mesaj]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `mesaj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum post <forum> <baslik> <icerik>`
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum post` ran successfully and its result was shown.

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_create|forum_olustur|forumkur|createforum]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `forum_olustur` `forumkur` `createforum`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum_create` ran successfully and its result was shown.

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `forum_sil` `forumkapat` `deleteforum`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum_delete` ran successfully and its result was shown.

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_post|forum_mesaj|forumpost]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `forum_mesaj` `forumpost`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `forum_post` ran successfully and its result was shown.

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forumpanel|forum_panel|forumpaneli]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `forum_panel` `forumpaneli`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `forumpanel` ran successfully and its result was shown.

#### `f.funpanel`
**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- Syntax Format: ```
f.[funpanel|eglencepanel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `eglencepanel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `funpanel` ran; a fun result was shown.

#### `f.gamble`
**💰 GAMBLE 💰**
Plays heads-or-tails with a bet.
- Base Group Signature: ```json
f.gamble```
- Available Subcommands: `gamble blackjack` - Plays blackjack.
`gamble gamble` - Plays heads-or-tails with a bet.
`gamble highlow` - Plays the high-low card game.
`gamble roulette` - Plays roulette.
`gamble scratch` - Opens a scratch card.
`gamble slots` - Plays the slot machine with a bet.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/gamble`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble` completed; your balance was updated.

#### `f.gamble blackjack`
**💰 blackjack 💰**
Plays blackjack.
- Syntax Format: ```
f.[blackjack|bj]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `bj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble blackjack [bahis]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble blackjack` completed; your balance was updated.

#### `f.gamble gamble`
**💰 gamble 💰**
Plays heads-or-tails with a bet.
- Syntax Format: ```
f.[gamble|cfg]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `cfg`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble gamble [secim] [bahis]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble gamble` completed; your balance was updated.

#### `f.gamble highlow`
**💰 highlow 💰**
Plays the high-low card game.
- Syntax Format: ```
f.[highlow|hl]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `hl`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble highlow [bahis]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble highlow` completed; your balance was updated.

#### `f.gamble roulette`
**💰 roulette 💰**
Plays roulette.
- Syntax Format: ```
f.roulette```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble roulette [tahmin] [bahis]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble roulette` completed; your balance was updated.

#### `f.gamble scratch`
**💰 scratch 💰**
Opens a scratch card.
- Syntax Format: ```
f.scratch```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble scratch`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble scratch` completed; your balance was updated.

#### `f.gamble slots`
**💰 slots 💰**
Plays the slot machine with a bet.
- Syntax Format: ```
f.slots```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble slots [bahis]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `gamble slots` completed; your balance was updated.

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Starts and manages giveaways.
- Base Group Signature: ```json
f.[giveaway|gway|cekilis]```
- Available Subcommands: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Picks a new winner for a finished giveaway.
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/giveaway`
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - Giveaway started; react to enter.

#### `f.giveaway end`
**🎉 end 🎉**
Ends an active giveaway early.
- Syntax Format: ```
f.end```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway end <message_id>`
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - Giveaway started; react to enter.

#### `f.giveaway list`
**🎉 list 🎉**
Lists the active giveaways on this server.
- Syntax Format: ```
f.list```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway list`
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - Giveaway started; react to enter.

#### `f.giveaway reroll`
**🎉 reroll 🎉**
Picks a new winner for a finished giveaway.
- Syntax Format: ```
f.reroll```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway reroll [message_id]`
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - Giveaway started; react to enter.

#### `f.giveaway start`
**🎉 start 🎉**
Starts a giveaway in the current channel.
- Syntax Format: ```
f.start```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway start [duration] [prize] [winners_count]`
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - Giveaway started; react to enter.

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Opens the giveaway start panel.
- Syntax Format: ```
f.[giveawaypanel|cekilispanel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `cekilispanel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - `giveawaypanel` completed.

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Adds economy balance to a user (legacy prefix path).
- Syntax Format: ```
f.[givemoney|ecogive|mint]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `ecogive` `mint`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `givemoney` ran successfully and its result was shown.

#### `f.help`
**📜 help 📜**
Opens the help panel.
- Syntax Format: ```
f.[help|h]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `h`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/help [command]`
- **Example result (static fixture):**
  - **❓ Help**
  - - Command list and category selection opened.

#### `f.highfive`
**🎮 highfive 🎮**
High-five someone.

**Usage:** `{prefix}highfive`
- Syntax Format: ```
f.highfive```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `highfive` ran; a fun result was shown.

#### `f.howaustic`
**🎮 howaustic 🎮**
Measure how autistic someone is.

**Usage:** `{prefix}howaustic`
- Syntax Format: ```
f.[howaustic|howautistic]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `howautistic`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `howaustic` ran; a fun result was shown.

#### `f.howgay`
**🎮 howgay 🎮**
Measure how gay someone is.

**Usage:** `{prefix}howgay`
- Syntax Format: ```
f.howgay```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `howgay` ran; a fun result was shown.

#### `f.hug`
**🎮 hug 🎮**
Hug someone.

**Usage:** `{prefix}hug`
- Syntax Format: ```
f.hug```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `hug` ran; a fun result was shown.

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/inventory`
- **Example result (static fixture):**
  - **🎒 Inventory**
  - - 🗡️ Iron Sword x1

#### `f.inventory use`
**💰 use 💰**
Uses a usable item from inventory.
- Syntax Format: ```
f.use```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/inventory use [esya]`
- **Example result (static fixture):**
  - **🎒 Inventory**
  - - 🗡️ Iron Sword x1

#### `f.iq`
**🎮 iq 🎮**
Measure someone's IQ.

**Usage:** `{prefix}iq`
- Syntax Format: ```
f.iq```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `iq` ran; a fun result was shown.

#### `f.joke`
**🎮 joke 🎮**
Get a random joke.

**Usage:** `{prefix}joke`
- Syntax Format: ```
f.joke```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **😄 Joke**
  - - A random joke was sent.

#### `f.kanal`
**🔨 KANAL 🔨**
Manages channel commands (create, delete, nuke, slowmode)
- Base Group Signature: ```json
f.kanal```
- Available Subcommands: `kanal nuke` - Resets a channel by cloning it and deleting the old one
`kanal olustur` - Creates a new text channel in the server
`kanal sil` - Permanently deletes the given text channel
`kanal slowmode` - Sets the channel slowmode delay

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/kanal`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `kanal` was applied and logged to #mod-log.

#### `f.kanal nuke`
**🔨 nuke 🔨**
Resets a channel by cloning it and deleting the old one
- Syntax Format: ```
f.nuke```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal nuke [channel]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `kanal nuke` was applied and logged to #mod-log.

#### `f.kanal olustur`
**🔨 olustur 🔨**
Creates a new text channel in the server
- Syntax Format: ```
f.[olustur|create_channel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `create_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal olustur <channel_name>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `kanal olustur` was applied and logged to #mod-log.

#### `f.kanal sil`
**🔨 sil 🔨**
Permanently deletes the given text channel
- Syntax Format: ```
f.[sil|delete_channel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `delete_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal sil <channel>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `kanal sil` was applied and logged to #mod-log.

#### `f.kanal slowmode`
**🔨 slowmode 🔨**
Sets the channel slowmode delay
- Syntax Format: ```
f.[slowmode|yavasmod|slow]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal slowmode [seconds] [channel]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `kanal slowmode` was applied and logged to #mod-log.

#### `f.kayit`
**🔨 KAYIT 🔨**
Manages record commands (list, warnings, delete-warning)
- Base Group Signature: ```json
f.kayit```
- Available Subcommands: `kayit liste` - Lists the server's moderation action history.
`kayit uyari-sil` - Deletes a single warning record from the system
`kayit uyarilar` - Lists a member's warning records

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/kayit`
- **Example result (static fixture):**
  - **📝 Registration**
  - - Member registration created.

#### `f.kayit liste`
**🔨 liste 🔨**
Lists the server's moderation action history.
- Syntax Format: ```
f.[liste|modlogs|history|modlog]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `modlogs` `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit liste [user] [limit]`
- **Example result (static fixture):**
  - **📝 Registration**
  - - Member registration created.

#### `f.kayit uyari-sil`
**🔨 uyari-sil 🔨**
Deletes a single warning record from the system
- Syntax Format: ```
f.[uyari-sil|clearwarn]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `clearwarn`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit uyari-sil <warn_id>`
- **Example result (static fixture):**
  - **📝 Registration**
  - - Member registration created.

#### `f.kayit uyarilar`
**🔨 uyarilar 🔨**
Lists a member's warning records
- Syntax Format: ```
f.[uyarilar|warns|warnlist]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `warns` `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit uyarilar [user]`
- **Example result (static fixture):**
  - **📝 Registration**
  - - Member registration created.

#### `f.kick`
**🔨 kick 🔨**
Kick a member from the server
- Syntax Format: ```
f.kick```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kick [user] [reason]`
- **Example result (static fixture):**
  - **👢 Member kicked**
  - - alex was kicked from the server. Reason: example reason

#### `f.kiss`
**🎮 kiss 🎮**
Kiss someone.

**Usage:** `{prefix}kiss`
- Syntax Format: ```
f.kiss```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `kiss` ran; a fun result was shown.

#### `f.language`
**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[language|dil]`: Open the language panel (ephemeral).
- Slash usage: `/language`
- **Example result (static fixture):**
  - **🌐 Language**
  - - Your language preference was saved.

#### `f.laugh`
**🎮 laugh 🎮**
Laugh.

**Usage:** `{prefix}laugh`
- Syntax Format: ```
f.laugh```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `laugh` ran; a fun result was shown.

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- Base Group Signature: ```json
f.leaderboard```
- Available Subcommands: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/leaderboard`
- **Example result (static fixture):**
  - **🏆 Leaderboard**
  - - Richest members listed.

#### `f.leaderboard voice`
**⭐ voice ⭐**
Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`
- Syntax Format: ```
f.voice```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/leaderboard voice`
- **Example result (static fixture):**
  - **🏆 Leaderboard**
  - - Richest members listed.

#### `f.leaderboard xp`
**⭐ xp ⭐**
Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`
- Syntax Format: ```
f.xp```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/leaderboard xp`
- **Example result (static fixture):**
  - **🏆 Leaderboard**
  - - Richest members listed.

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.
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
`level rank_color` - Changes your rank theme color.
`level remove` - Manually removes XP from a member.
`level reward_add` - Defines a role reward for a level.
`level reward_list` - Lists the defined level role rewards.
`level reward_remove` - Removes a level's role reward.
`level xp_rate_set` - Set the per-message XP range for the server.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/level`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level add`
**⭐ add ⭐**
Manually adds XP to a member.

**Usage:** `{prefix}level add @kullanıcı <miktar>` • `/level add üye:<@kullanıcı> miktar:<miktar>`
- Syntax Format: ```
f.add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level add <member> <amount>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level channel_remove`
**⭐ channel_remove ⭐**
Disable the level-up announcement channel.
- Syntax Format: ```
f.channel_remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level channel_remove`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level channel_set`
**⭐ channel_set ⭐**
Set the level-up announcement channel.
- Syntax Format: ```
f.channel_set```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level channel_set <channel>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level ignore_add`
**⭐ ignore_add ⭐**
Exempts a channel from XP gain.
- Syntax Format: ```
f.[ignore_add|ignore]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `ignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level ignore_add [channel]`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level ignore_remove`
**⭐ ignore_remove ⭐**
Removes a channel's XP exemption.
- Syntax Format: ```
f.[ignore_remove|unignore]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `unignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level ignore_remove [channel]`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level multiplier_add`
**⭐ multiplier_add ⭐**
Adds an XP multiplier to a role.
- Syntax Format: ```
f.multiplier_add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_add <role> <multiplier>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level multiplier_list`
**⭐ multiplier_list ⭐**
Lists the defined XP multipliers.
- Syntax Format: ```
f.multiplier_list```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_list`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level multiplier_remove`
**⭐ multiplier_remove ⭐**
Removes a role's XP multiplier.
- Syntax Format: ```
f.multiplier_remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_remove <role>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level rank_bg`
**⭐ rank_bg ⭐**
Creates a temporary link to change your rank background on the web.
- Syntax Format: ```
f.rank_bg```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level rank_bg`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level rank_color`
**⭐ rank_color ⭐**
Changes your rank theme color.
- Syntax Format: ```
f.rank_color```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level rank_color <hex_code>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level remove`
**⭐ remove ⭐**
Manually removes XP from a member.

**Usage:** `{prefix}level remove @kullanıcı <miktar>` • `/level remove üye:<@kullanıcı> miktar:<miktar>`
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level remove <member> <amount>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level reward_add`
**⭐ reward_add ⭐**
Defines a role reward for a level.
- Syntax Format: ```
f.[reward_add|add_reward|reward]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `add_reward` `reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_add [level] [role]`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level reward_list`
**⭐ reward_list ⭐**
Lists the defined level role rewards.
- Syntax Format: ```
f.[reward_list|rewards]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `rewards`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_list`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level reward_remove`
**⭐ reward_remove ⭐**
Removes a level's role reward.
- Syntax Format: ```
f.[reward_remove|remove_reward]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `remove_reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_remove [level]`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level xp_rate_set`
**⭐ xp_rate_set ⭐**
Set the per-message XP range for the server.
- Syntax Format: ```
f.xp_rate_set```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level xp_rate_set <min_xp> <max_xp>`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.lick`
**🎮 lick 🎮**
Lick someone.

**Usage:** `{prefix}lick`
- Syntax Format: ```
f.lick```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `lick` ran; a fun result was shown.

#### `f.log`
**⚙️ LOG ⚙️**
Opens the log system setup panel.
- Base Group Signature: ```json
f.log```
- Available Subcommands: `log app` - No description.
`log invite` - No description.
`log mod` - No description.
`log role` - No description.
`log server` - No description.
`log set` - Sets the channel for a log type.
`log text` - No description.
`log ticket` - No description.
`log voice` - No description.
`log warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log` was applied and logged to #mod-log.

#### `f.log app`
**⚙️ APP ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.app```
- Available Subcommands: `app accept` - No description.
`app create` - No description.
`app reject` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log app` was applied and logged to #mod-log.

#### `f.log app accept`
**⚙️ accept ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.accept```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log app accept` was applied and logged to #mod-log.

#### `f.log app create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log app create` was applied and logged to #mod-log.

#### `f.log app reject`
**⚙️ reject ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.reject```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log app reject` was applied and logged to #mod-log.

#### `f.log invite`
**⚙️ INVITE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.invite```
- Available Subcommands: `invite create` - No description.
`invite use` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log invite` was applied and logged to #mod-log.

#### `f.log invite create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log invite create` was applied and logged to #mod-log.

#### `f.log invite use`
**⚙️ use ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.use```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log invite use` was applied and logged to #mod-log.

#### `f.log mod`
**⚙️ MOD ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.mod```
- Available Subcommands: `mod channel` - No description.
`mod msg` - No description.
`mod role` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log mod` was applied and logged to #mod-log.

#### `f.log mod channel`
**⚙️ channel ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.channel```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log mod channel` was applied and logged to #mod-log.

#### `f.log mod msg`
**⚙️ msg ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.msg```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log mod msg` was applied and logged to #mod-log.

#### `f.log mod role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log mod role` was applied and logged to #mod-log.

#### `f.log role`
**⚙️ ROLE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.role```
- Available Subcommands: `role add` - No description.
`role remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log role` was applied and logged to #mod-log.

#### `f.log role add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log role add` was applied and logged to #mod-log.

#### `f.log role remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log role remove` was applied and logged to #mod-log.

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
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log server` was applied and logged to #mod-log.

#### `f.log server emoji`
**⚙️ emoji ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.emoji```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log server emoji` was applied and logged to #mod-log.

#### `f.log server perm`
**⚙️ perm ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.perm```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log server perm` was applied and logged to #mod-log.

#### `f.log server role`
**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log server role` was applied and logged to #mod-log.

#### `f.log server update`
**⚙️ update ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.update```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log server update` was applied and logged to #mod-log.

#### `f.log set`
**⚙️ set ⚙️**
Sets the channel for a log type.
- Syntax Format: ```
f.set```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log set` was applied and logged to #mod-log.

#### `f.log text`
**⚙️ TEXT ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.text```
- Available Subcommands: `text delete` - No description.
`text edit` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log text` was applied and logged to #mod-log.

#### `f.log text delete`
**⚙️ delete ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.delete```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log text delete` was applied and logged to #mod-log.

#### `f.log text edit`
**⚙️ edit ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.edit```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log text edit` was applied and logged to #mod-log.

#### `f.log ticket`
**⚙️ TICKET ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.ticket```
- Available Subcommands: `ticket close` - No description.
`ticket create` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log ticket` was applied and logged to #mod-log.

#### `f.log ticket close`
**⚙️ close ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.close```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log ticket close` was applied and logged to #mod-log.

#### `f.log ticket create`
**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log ticket create` was applied and logged to #mod-log.

#### `f.log voice`
**⚙️ VOICE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.voice```
- Available Subcommands: `voice join` - No description.
`voice stream` - No description.
`voice switch` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log voice` was applied and logged to #mod-log.

#### `f.log voice join`
**⚙️ join ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.join```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log voice join` was applied and logged to #mod-log.

#### `f.log voice stream`
**⚙️ stream ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.stream```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log voice stream` was applied and logged to #mod-log.

#### `f.log voice switch`
**⚙️ switch ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.switch```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log voice switch` was applied and logged to #mod-log.

#### `f.log warn`
**⚙️ WARN ⚙️**
Warns a member and records it in the database
- Base Group Signature: ```json
f.warn```
- Available Subcommands: `warn add` - No description.
`warn remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log warn` was applied and logged to #mod-log.

#### `f.log warn add`
**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log warn add` was applied and logged to #mod-log.

#### `f.log warn remove`
**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log warn remove` was applied and logged to #mod-log.

#### `f.love`
**🎮 love 🎮**
Measures the love between two users.
Usage: `{prefix}love <user> [user2]`
- Syntax Format: ```
f.love```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `love` ran; a fun result was shown.

#### `f.market`
**💰 MARKET 💰**
Lists the items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store]```
- Available Subcommands: `market buy` - Buys an item from the shop.
`market sell` - Sells an item from your inventory.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/market`
- **Example result (static fixture):**
  - **🛒 Market**
  - - Item list shown; use the panel to buy.

#### `f.market buy`
**💰 buy 💰**
Buys an item from the shop.
- Syntax Format: ```
f.buy```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/market buy [esya]`
- **Example result (static fixture):**
  - **🛒 Market**
  - - Item list shown; use the panel to buy.

#### `f.market sell`
**💰 sell 💰**
Sells an item from your inventory.
- Syntax Format: ```
f.sell```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/market sell [esya] [adet]`
- **Example result (static fixture):**
  - **🛒 Market**
  - - Item list shown; use the panel to buy.

#### `f.meme`
**🎮 meme 🎮**
Get a random meme from Reddit.

**Usage:** `{prefix}meme`
- Syntax Format: ```
f.meme```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/meme`
- **Example result (static fixture):**
  - **😂 Meme**
  - - A random meme was sent.

#### `f.mock`
**🎮 mock 🎮**
Mock a user's message.

**Usage:** `{prefix}mock`
- Syntax Format: ```
f.mock```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `mock` ran; a fun result was shown.

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).
- Syntax Format: ```
f.[modlogs|history|modlog]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📜 Moderation records**
  - - Recent actions listed (kick/ban/warn).

#### `f.modpanel`
**🔨 modpanel 🔨**
Opens the button moderator control panel
- Syntax Format: ```
f.[modpanel|mod_panel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `mod_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/modpanel`
- **Example result (static fixture):**
  - **🛡️ Moderator Control Panel**
  - - Button panel opened; actions pass through member selection and confirmation.

#### `f.nsfw`
**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw`
- **Example result (static fixture):**
  - **✅ Done**
  - - `nsfw` ran successfully and its result was shown.

#### `f.nsfw bdsm`
**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw bdsm`
- **Example result (static fixture):**
  - **✅ Done**
  - - `nsfw bdsm` ran successfully and its result was shown.

#### `f.nsfw feet`
**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw feet`
- **Example result (static fixture):**
  - **✅ Done**
  - - `nsfw feet` ran successfully and its result was shown.

#### `f.nsfw hentai`
**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw hentai`
- **Example result (static fixture):**
  - **✅ Done**
  - - `nsfw hentai` ran successfully and its result was shown.

#### `f.nsfw rule34`
**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw rule34`
- **Example result (static fixture):**
  - **✅ Done**
  - - `nsfw rule34` ran successfully and its result was shown.

#### `f.nuke`
**🔨 nuke 🔨**
Resets a channel by cloning it and deleting the old one
- Syntax Format: ```
f.nuke```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **☢️ Channel recreated**
  - - The #genel channel was deleted and recreated.

#### `f.oneripanel`
**💡 oneripanel 💡**
Opens a panel to list pending suggestions in a select menu and approve, reject or consider them.
- Syntax Format: ```
f.[oneripanel|suggestpanel]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `suggestpanel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `oneripanel` ran successfully and its result was shown.

#### `f.owner`
**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.sync`: Syncs slash commands to this server.
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).
- Slash usage: `/owner`
- **Example result (static fixture):**
  - **✅ Done**
  - - `owner` ran successfully and its result was shown.

#### `f.owner ban`
**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.sync`: Syncs slash commands to this server.
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).
- Slash usage: `/owner ban [target] [system] [action]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `owner ban` ran successfully and its result was shown.

#### `f.owner eco-give`
**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.sync`: Syncs slash commands to this server.
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).
- Slash usage: `/owner eco-give [target] [amount]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `owner eco-give` ran successfully and its result was shown.

#### `f.owner eco-take`
**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint]`: Adds economy balance to a user (legacy prefix path).
- `f.owner`: Bot owner admin commands (economy balance, bans).
- `f.sync`: Syncs slash commands to this server.
- `f.[takemoney|ecotake]`: Removes economy balance from a user (legacy prefix path).
- Slash usage: `/owner eco-take [target] [amount]`
- **Example result (static fixture):**
  - **✅ Done**
  - - `owner eco-take` ran successfully and its result was shown.

#### `f.owners`
**🔧 owners 🔧**
Lists the bot owners.
- Syntax Format: ```
f.owners```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `owners` ran successfully and its result was shown.

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Manages web panel access permissions (prefix).
- Base Group Signature: ```json
f.[panel-permission|panel-yetki]```
- Available Subcommands: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Shortcut Aliases: `panel-yetki`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `panel-permission` was applied and logged to #mod-log.

#### `f.panel-permission add`
**🛡️ add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
- Syntax Format: ```
f.[add|ekle]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `panel-permission add` was applied and logged to #mod-log.

#### `f.panel-permission list`
**🛡️ list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
- Syntax Format: ```
f.[list|listele]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `listele`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `panel-permission list` was applied and logged to #mod-log.

#### `f.panel-permission remove`
**🛡️ remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.
- Syntax Format: ```
f.[remove|sil]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `panel-permission remove` was applied and logged to #mod-log.

#### `f.pat`
**🎮 pat 🎮**
Pat someone.

**Usage:** `{prefix}pat`
- Syntax Format: ```
f.pat```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `pat` ran; a fun result was shown.

#### `f.pay`
**💰 pay 💰**
Sends money to another member.
- Syntax Format: ```
f.[pay|give]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `give`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/pay [kullanici] [miktar]`
- **Example result (static fixture):**
  - **💸 Payment sent**
  - - The amount was transferred to the other user.

#### `f.perk`
**💰 PERK 💰**
Manages your purchased economy perks.
- Base Group Signature: ```json
f.perk```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/perk`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `perk` completed; your balance was updated.

#### `f.perk color`
**💰 color 💰**
Changes the color of your top role.

Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
- Syntax Format: ```
f.color```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/perk color [renk]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `perk color` completed; your balance was updated.

#### `f.perk title`
**💰 title 💰**
Customizes your balance title.

Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
- Syntax Format: ```
f.title```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/perk title [baslik]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `perk title` completed; your balance was updated.

#### `f.ping`
**🔧 ping 🔧**
Measures the bot's response latency.
- Syntax Format: ```
f.ping```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ping`
- **Example result (static fixture):**
  - **🏓 Pong!**
  - - Bot latency: `42 ms`

#### `f.poke`
**🎮 poke 🎮**
Poke someone.

**Usage:** `{prefix}poke`
- Syntax Format: ```
f.poke```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `poke` ran; a fun result was shown.

#### `f.punch`
**🎮 punch 🎮**
Punch someone.

**Usage:** `{prefix}punch`
- Syntax Format: ```
f.punch```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `punch` ran; a fun result was shown.

#### `f.purge`
**🔨 purge 🔨**
Bulk-deletes the given number of messages from the channel
- Syntax Format: ```
f.purge```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/purge [amount]`
- **Example result (static fixture):**
  - **🧹 Cleanup complete**
  - - 25 messages were deleted in #genel.

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Base Group Signature: ```json
f.[rage|ragebait|rb]```
- Available Subcommands: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Sets the channel for the specified log type (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).

- Shortcut Aliases: `ragebait` `rb`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/rage`
- **Example result (static fixture):**
  - **🎮 Result**
  - - `rage` ran; a fun result was shown.

#### `f.rage add`
**🎮 add 🎮**
Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
- Syntax Format: ```
f.[add|ver]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `ver`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage add <uye> [miktar]`
- **Example result (static fixture):**
  - **🎮 Result**
  - - `rage add` ran; a fun result was shown.

#### `f.rage list`
**🎮 list 🎮**
List the configured items.

**Usage:** `{prefix}list`
- Syntax Format: ```
f.list```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage list`
- **Example result (static fixture):**
  - **🎮 Result**
  - - `rage list` ran; a fun result was shown.

#### `f.rage remove`
**🎮 remove 🎮**
Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage remove <uye> <miktar>`
- **Example result (static fixture):**
  - **🎮 Result**
  - - `rage remove` ran; a fun result was shown.

#### `f.rage set`
**🎮 set 🎮**
Sets the channel for the specified log type (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
- Syntax Format: ```
f.set```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage set <uye> <miktar>`
- **Example result (static fixture):**
  - **🎮 Result**
  - - `rage set` ran; a fun result was shown.

#### `f.rank`
**⭐ rank ⭐**
Shows a member's level card.
- Syntax Format: ```
f.rank```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rank [member]`
- **Example result (static fixture):**
  - **⭐ Level card**
  - - alex — Level 4, XP 320/500

#### `f.roll`
**🎮 roll 🎮**
Roll a dice.

**Usage:** `{prefix}roll`
- Syntax Format: ```
f.[roll|dice]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `dice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/roll [yuz]`
- **Example result (static fixture):**
  - **🎲 Roll**
  - - Rolled **42**.

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Set up the private voice room system.
- Syntax Format: ```
f.[room-setup|oda|oda-kurulum]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `oda` `oda-kurulum`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎙️ Voice**
  - - `room-setup` applied; voice room state updated.

#### `f.rps`
**🎮 rps 🎮**
Play Rock Paper Scissors.

**Usage:** `{prefix}rps`
- Syntax Format: ```
f.rps```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rps <secim>`
- **Example result (static fixture):**
  - **✂️ Rock paper scissors**
  - - You won!

#### `f.say`
**🎮 say 🎮**
Make the bot say something.

**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`
- Syntax Format: ```
f.say```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/say <mesaj> [hedef]`
- **Example result (static fixture):**
  - **💬 Message**
  - - Your text was posted to the channel.

#### `f.ses`
**🔨 SES 🔨**
Manages voice channel commands (mute, deafen, move, etc.)
- Base Group Signature: ```json
f.ses```
- Available Subcommands: `ses deafen` - Deafens a member in a voice channel
`ses disconnect` - Disconnects a member from their voice channel
`ses move` - Moves a member to another voice channel
`ses mute` - Mutes a member in a voice channel
`ses undeafen` - Removes a member's voice deafen
`ses unmute` - Removes a member's voice mute

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ses`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses` was applied and logged to #mod-log.

#### `f.ses deafen`
**🔨 deafen 🔨**
Deafens a member in a voice channel
- Syntax Format: ```
f.[deafen|vdeafen]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `vdeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses deafen <user> [reason]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses deafen` was applied and logged to #mod-log.

#### `f.ses disconnect`
**🔨 disconnect 🔨**
Disconnects a member from their voice channel
- Syntax Format: ```
f.[disconnect|vdisconnect]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `vdisconnect`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses disconnect <user> [reason]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses disconnect` was applied and logged to #mod-log.

#### `f.ses move`
**🔨 move 🔨**
Moves a member to another voice channel
- Syntax Format: ```
f.[move|vmove]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `vmove`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses move <user> <channel> [reason]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses move` was applied and logged to #mod-log.

#### `f.ses mute`
**🔨 mute 🔨**
Mutes a member in a voice channel
- Syntax Format: ```
f.[mute|vmute]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `vmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses mute <user> [reason]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses mute` was applied and logged to #mod-log.

#### `f.ses undeafen`
**🔨 undeafen 🔨**
Removes a member's voice deafen
- Syntax Format: ```
f.[undeafen|vundeafen]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `vundeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses undeafen <user> [reason]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses undeafen` was applied and logged to #mod-log.

#### `f.ses unmute`
**🔨 unmute 🔨**
Removes a member's voice mute
- Syntax Format: ```
f.[unmute|vunmute]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `vunmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses unmute <user> [reason]`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `ses unmute` was applied and logged to #mod-log.

#### `f.setup`
**⚙️ SETUP ⚙️**
Opens the server setup and management panel.
- Base Group Signature: ```json
f.setup```
- Available Subcommands: `setup sync-roles` - Syncs member roles with the database.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/setup`
- **Example result (static fixture):**
  - **⚙️ Kumiho System Setup Menu**
  - - Pick a system to open its settings.

#### `f.setup sync-roles`
**⚙️ sync-roles ⚙️**
Syncs member roles with the database.
- Syntax Format: ```
f.sync-roles```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/setup sync-roles`
- **Example result (static fixture):**
  - **⚙️ Kumiho System Setup Menu**
  - - Pick a system to open its settings.

#### `f.slap`
**🎮 slap 🎮**
Slap someone.

**Usage:** `{prefix}slap`
- Syntax Format: ```
f.slap```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `slap` ran; a fun result was shown.

#### `f.slowmode`
**🔨 slowmode 🔨**
Sets the channel slowmode delay
- Syntax Format: ```
f.[slowmode|yavasmod|slow]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⏳ Slowmode enabled**
  - - Message interval in #genel is now 5 seconds.

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social```
- Available Subcommands: `social divorce` - Ends your marriage.
`social marry` - Proposes marriage to a member.
`social rob` - Attempts to rob another member.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/social`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `social` completed; your balance was updated.

#### `f.social divorce`
**💰 divorce 💰**
Ends your marriage.
- Syntax Format: ```
f.divorce```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social divorce`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `social divorce` completed; your balance was updated.

#### `f.social marry`
**💰 marry 💰**
Proposes marriage to a member.
- Syntax Format: ```
f.marry```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social marry [kullanici]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `social marry` completed; your balance was updated.

#### `f.social rob`
**💰 rob 💰**
Attempts to rob another member.
- Syntax Format: ```
f.[rob|steal]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `steal`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social rob [kullanici]`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `social rob` completed; your balance was updated.

#### `f.softban`
**🔨 softban 🔨**
Bans a member, deletes their recent messages, then instantly unbans
- Syntax Format: ```
f.softban```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🧹 Member soft-banned**
  - - alex was banned and their recent messages were deleted.

#### `f.suggest`
**💡 SUGGEST 💡**
Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.
- Base Group Signature: ```json
f.[suggest|oneri]```
- Available Subcommands: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest send` - Submits a new suggestion to the server.

- Shortcut Aliases: `oneri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/suggest`
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.suggest approve`
**💡 approve 💡**
Approves a suggestion.
- Syntax Format: ```
f.approve```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest approve [suggestion_id] [reason]`
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.suggest channel`
**💡 channel 💡**
Sets the server's suggestion channel.
- Syntax Format: ```
f.channel```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest channel [channel]`
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.suggest consider`
**💡 consider 💡**
Takes a suggestion under consideration.
- Syntax Format: ```
f.consider```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest consider [suggestion_id] [reason]`
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.suggest deny`
**💡 deny 💡**
Rejects a suggestion.
- Syntax Format: ```
f.deny```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest deny [suggestion_id] [reason]`
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.suggest send`
**💡 send 💡**
Submits a new suggestion to the server.
- Syntax Format: ```
f.[send|gonder]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `gonder`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest send <metin>`
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.sync`
**⚙️ sync ⚙️**
Syncs slash commands to this server.
- Syntax Format: ```
f.sync```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/sync`
- **Example result (static fixture):**
  - **✅ Done**
  - - `sync` ran successfully and its result was shown.

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Syncs user roles with the database (legacy prefix path).
- Syntax Format: ```
f.[sync_roles|rol_senkronize|rolesync]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `rol_senkronize` `rolesync`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `sync_roles` ran successfully and its result was shown.

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Removes economy balance from a user (legacy prefix path).
- Syntax Format: ```
f.[takemoney|ecotake]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `ecotake`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `takemoney` ran successfully and its result was shown.

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Base Group Signature: ```json
f.[ticket|bilet]```
- Available Subcommands: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Opens the server setup and management panel.

- Shortcut Aliases: `bilet`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ticket`
- **Example result (static fixture):**
  - **🎫 Support ticket**
  - - Your ticket was created; the team will reply soon.

#### `f.ticket add`
**🎫 add 🎫**
Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`
- Syntax Format: ```
f.add```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket add [member]`
- **Example result (static fixture):**
  - **🎫 Support ticket**
  - - Your ticket was created; the team will reply soon.

#### `f.ticket remove`
**🎫 remove 🎫**
Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`
- Syntax Format: ```
f.remove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket remove [member]`
- **Example result (static fixture):**
  - **🎫 Support ticket**
  - - Your ticket was created; the team will reply soon.

#### `f.ticket setup`
**🎫 setup 🎫**
Opens the server setup and management panel.
- Syntax Format: ```
f.setup```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket setup`
- **Example result (static fixture):**
  - **🎫 Support ticket**
  - - Your ticket was created; the team will reply soon.

#### `f.tickle`
**🎮 tickle 🎮**
Tickle someone.

**Usage:** `{prefix}tickle`
- Syntax Format: ```
f.tickle```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `tickle` ran; a fun result was shown.

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- Base Group Signature: ```json
f.timeout```
- Available Subcommands: `timeout timeout` - Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
`timeout untimeout` - Removes a member's timeout

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/timeout`
- **Example result (static fixture):**
  - **⏱️ Member timed out**
  - - alex was muted for 10 minutes. Reason: example reason

#### `f.timeout timeout`
**🔨 timeout 🔨**
Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- Syntax Format: ```
f.timeout```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/timeout timeout [user] [minutes] [reason]`
- **Example result (static fixture):**
  - **⏱️ Member timed out**
  - - alex was muted for 10 minutes. Reason: example reason

#### `f.timeout untimeout`
**🔨 untimeout 🔨**
Removes a member's timeout
- Syntax Format: ```
f.untimeout```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/timeout untimeout [user] [reason]`
- **Example result (static fixture):**
  - **⏱️ Member timed out**
  - - alex was muted for 10 minutes. Reason: example reason

#### `f.trivia`
**🎮 trivia 🎮**
Play a trivia question.

**Usage:** `{prefix}trivia`
- Syntax Format: ```
f.trivia```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/trivia`
- **Example result (static fixture):**
  - **❓ Trivia**
  - - Correct answer! **+50** coins

#### `f.tur`
**🧭 tur 🧭**
Opens the button help tour for new members.
- Syntax Format: ```
f.[tur|yardim-panel|rehber|baslangic]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `yardim-panel` `rehber` `baslangic`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/tur`
- **Example result (static fixture):**
  - **✅ Done**
  - - `tur` ran successfully and its result was shown.

#### `f.unban`
**🔨 unban 🔨**
Removes a banned user's server ban
- Syntax Format: ```
f.unban```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Ban removed**
  - - alex can join the server again.

#### `f.untimeout`
**🔨 untimeout 🔨**
Removes a member's timeout
- Syntax Format: ```
f.untimeout```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⏱️ Timeout removed**
  - - alex can speak again.

#### `f.userinfo`
**🔧 userinfo 🔧**
Shows detailed information about a user.
- Syntax Format: ```
f.[userinfo|ui|whois]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `ui` `whois`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/userinfo [uye]`
- **Example result (static fixture):**
  - **👤 User info**
  - - alex — joined: example date, roles: Member

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).
- Syntax Format: ```
f.vdeafen```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vdeafen` was applied and logged to #mod-log.

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).
- Syntax Format: ```
f.vdisconnect```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vdisconnect` was applied and logged to #mod-log.

#### `f.vmove`
**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).
- Syntax Format: ```
f.vmove```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vmove` was applied and logged to #mod-log.

#### `f.vmute`
**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).
- Syntax Format: ```
f.vmute```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vmute` was applied and logged to #mod-log.

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).
- Syntax Format: ```
f.vundeafen```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vundeafen` was applied and logged to #mod-log.

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).
- Syntax Format: ```
f.vunmute```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vunmute` was applied and logged to #mod-log.

#### `f.wallet`
**💰 WALLET 💰**
Shows your wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal]```
- Available Subcommands: `wallet cooldowns` - Shows your economy cooldowns.
`wallet deposit` - Deposits money from your wallet to your bank.
`wallet leaderboard` - Lists the richest members of the server.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Withdraws money from your bank to your wallet.

- Shortcut Aliases: `balance` `bal`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/wallet`
- **Example result (static fixture):**
  - **💰 Wallet**
  - - Balance: **1,250** coins

#### `f.wallet cooldowns`
**💰 cooldowns 💰**
Shows your economy cooldowns.
- Syntax Format: ```
f.[cooldowns|cd]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `cd`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet cooldowns`
- **Example result (static fixture):**
  - **💰 Wallet**
  - - Balance: **1,250** coins

#### `f.wallet deposit`
**💰 deposit 💰**
Deposits money from your wallet to your bank.
- Syntax Format: ```
f.[deposit|dep]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `dep`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet deposit [miktar]`
- **Example result (static fixture):**
  - **💰 Wallet**
  - - Balance: **1,250** coins

#### `f.wallet leaderboard`
**💰 leaderboard 💰**
Lists the richest members of the server.
- Syntax Format: ```
f.[leaderboard|lb|richest]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `lb` `richest`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet leaderboard`
- **Example result (static fixture):**
  - **💰 Wallet**
  - - Balance: **1,250** coins

#### `f.wallet profile`
**💰 profile 💰**
Shows your economy profile.
- Syntax Format: ```
f.[profile|prof]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `prof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet profile [kullanici]`
- **Example result (static fixture):**
  - **💰 Wallet**
  - - Balance: **1,250** coins

#### `f.wallet withdraw`
**💰 withdraw 💰**
Withdraws money from your bank to your wallet.
- Syntax Format: ```
f.[withdraw|with]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `with`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet withdraw [miktar]`
- **Example result (static fixture):**
  - **💰 Wallet**
  - - Balance: **1,250** coins

#### `f.warn`
**🔨 warn 🔨**
Warns a member and records it in the database
- Syntax Format: ```
f.warn```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/warn <user> [reason]`
- **Example result (static fixture):**
  - **⚠️ Warning issued**
  - - alex was warned. Total warnings: 1. Reason: example reason

#### `f.warns`
**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- Syntax Format: ```
f.[warns|warnlist]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⚠️ Warnings**
  - - alex: 1 warning (example reason)

#### `f.wave`
**🎮 wave 🎮**
Wave at someone.

**Usage:** `{prefix}wave`
- Syntax Format: ```
f.wave```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `wave` ran; a fun result was shown.

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`
- Syntax Format: ```
f.whitelistpanel```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Done**
  - - `whitelistpanel` ran successfully and its result was shown.

#### `f.work`
**💰 work 💰**
Earns money by working.
- Syntax Format: ```
f.work```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/work`
- **Example result (static fixture):**
  - **💼 Work complete**
  - - You earned **+120** coins from your shift.

#### `f.yeet`
**🎮 yeet 🎮**
Yeet someone.

**Usage:** `{prefix}yeet`
- Syntax Format: ```
f.yeet```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `yeet` ran; a fun result was shown.

#### `f.yetki`
**🛡️ YETKI 🛡️**
Manages command and panel permissions.
- Base Group Signature: ```json
f.[yetki|permission]```
- Available Subcommands: `yetki komut-ac` - Re-enables a disabled command server-wide.
`yetki komut-kapat` - Disables a command server-wide.
`yetki liste` - Lists this server's custom command permissions.
`yetki panel-ekle` - Grants web panel access to a role or member.
`yetki panel-liste` - Lists people and roles with web panel access.
`yetki panel-sil` - Removes a role or member's web panel access.
`yetki rol-ekle` - Grants a role permission to use a command.
`yetki rol-kaldir` - Removes a role's permission for a command.

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/yetki`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki` was applied and logged to #mod-log.

#### `f.yetki komut-ac`
**🛡️ komut-ac 🛡️**
Re-enables a disabled command server-wide.
- Syntax Format: ```
f.[komut-ac|command-enable]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `command-enable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki komut-ac <komut_adi>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki komut-ac` was applied and logged to #mod-log.

#### `f.yetki komut-kapat`
**🛡️ komut-kapat 🛡️**
Disables a command server-wide.
- Syntax Format: ```
f.[komut-kapat|command-disable]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `command-disable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki komut-kapat <komut_adi>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki komut-kapat` was applied and logged to #mod-log.

#### `f.yetki liste`
**🛡️ liste 🛡️**
Lists this server's custom command permissions.
- Syntax Format: ```
f.[liste|list|listele]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `list` `listele`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki liste`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki liste` was applied and logged to #mod-log.

#### `f.yetki panel-ekle`
**🛡️ panel-ekle 🛡️**
Grants web panel access to a role or member.
- Syntax Format: ```
f.panel-ekle```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-ekle <hedef> <seviye>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki panel-ekle` was applied and logged to #mod-log.

#### `f.yetki panel-liste`
**🛡️ panel-liste 🛡️**
Lists people and roles with web panel access.
- Syntax Format: ```
f.panel-liste```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-liste`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki panel-liste` was applied and logged to #mod-log.

#### `f.yetki panel-sil`
**🛡️ panel-sil 🛡️**
Removes a role or member's web panel access.
- Syntax Format: ```
f.panel-sil```
<> required, [] optional; leaving it empty opens a picker/usage panel
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-sil <hedef>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki panel-sil` was applied and logged to #mod-log.

#### `f.yetki rol-ekle`
**🛡️ rol-ekle 🛡️**
Grants a role permission to use a command.
- Syntax Format: ```
f.[rol-ekle|add|ekle]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `add` `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki rol-ekle <komut_adi> <rol>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki rol-ekle` was applied and logged to #mod-log.

#### `f.yetki rol-kaldir`
**🛡️ rol-kaldir 🛡️**
Removes a role's permission for a command.
- Syntax Format: ```
f.[rol-kaldir|remove|kaldir]```
<> required, [] optional; leaving it empty opens a picker/usage panel
- Shortcut Aliases: `remove` `kaldir`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki rol-kaldir <komut_adi> <rol>`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki rol-kaldir` was applied and logged to #mod-log.

### Slash groups (prefix counterpart may use another name)
- `/bot` — Bot info: about the bot and listing its owners
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `bot` ran successfully and its result was shown.
- `/bot about` — Shows the bot's version, latency and system usage info.
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `bot about` ran successfully and its result was shown.
- `/bot owners` — Lists the bot owners.
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `bot owners` ran successfully and its result was shown.
- `/etkilesim` — Social interaction actions: slap, hug, dance and more
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim` ran successfully and its result was shown.
- `/etkilesim bite [uye]` — Jokingly bites a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim bite` ran successfully and its result was shown.
- `/etkilesim blush [uye]` — Blushes (optionally because of a member)
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim blush` ran successfully and its result was shown.
- `/etkilesim boop [uye]` — Jokingly boops a member's nose
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim boop` ran successfully and its result was shown.
- `/etkilesim cry [uye]` — Cries (optionally because of a member)
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim cry` ran successfully and its result was shown.
- `/etkilesim cuddle [uye]` — Cuddles with a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim cuddle` ran successfully and its result was shown.
- `/etkilesim dance [uye]` — Dances (optionally with a member)
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim dance` ran successfully and its result was shown.
- `/etkilesim highfive [uye]` — High-fives a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim highfive` ran successfully and its result was shown.
- `/etkilesim hug [uye]` — Hugs a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim hug` ran successfully and its result was shown.
- `/etkilesim kiss [uye]` — Kisses a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim kiss` ran successfully and its result was shown.
- `/etkilesim laugh [uye]` — Laughs (optionally at a member)
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim laugh` ran successfully and its result was shown.
- `/etkilesim lick [uye]` — Jokingly licks a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim lick` ran successfully and its result was shown.
- `/etkilesim pat [uye]` — Pats a member's head
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim pat` ran successfully and its result was shown.
- `/etkilesim poke [uye]` — Jokingly pokes a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim poke` ran successfully and its result was shown.
- `/etkilesim punch [uye]` — Jokingly punches a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim punch` ran successfully and its result was shown.
- `/etkilesim slap [uye] [sebep]` — Jokingly slaps a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim slap` ran successfully and its result was shown.
- `/etkilesim tickle [uye]` — Jokingly tickles a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim tickle` ran successfully and its result was shown.
- `/etkilesim wave [uye]` — Waves at a member
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim wave` ran successfully and its result was shown.
- `/etkilesim yeet [uye]` — Jokingly yeets a member into space
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `etkilesim yeet` ran successfully and its result was shown.
- `/oda-kurulum` — Özel ses odası sistemini kurar.
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `oda-kurulum` ran successfully and its result was shown.
- `/olcu` — Joke meter commands: gay, autism, IQ and love rate
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `olcu` ran successfully and its result was shown.
- `/olcu howaustic [uye]` — Jokingly measures a person's autism rate
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `olcu howaustic` ran successfully and its result was shown.
- `/olcu howgay [uye]` — Jokingly measures a person's gay rate
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `olcu howgay` ran successfully and its result was shown.
- `/olcu iq [uye]` — Jokingly measures a person's IQ daily
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `olcu iq` ran successfully and its result was shown.
- `/olcu love <uye> [uye2]` — Measures the love between two people
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `olcu love` ran successfully and its result was shown.
- `/profil` — Profile images: avatar and banner
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `profil` ran successfully and its result was shown.
- `/profil avatar [uye]` — Shows a user's avatar.
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `profil avatar` ran successfully and its result was shown.
- `/profil banner [uye]` — Shows a user's profile banner image.
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `profil banner` ran successfully and its result was shown.
- `/rastgele` — Random content commands: joke, interesting fact and mock text
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `rastgele` ran successfully and its result was shown.
- `/rastgele fact` — Sends a random interesting fact
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `rastgele fact` ran successfully and its result was shown.
- `/rastgele joke` — Fetches a random joke
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `rastgele joke` ran successfully and its result was shown.
- `/rastgele mock <mesaj>` — Turns your text into mocking alternating case
  - **Example result (static fixture):** **✅ Done**
  - **Example result (static fixture):** - `rastgele mock` ran successfully and its result was shown.


## 4. Panel entries

### Moderation panel entry
**🛡️ Moderator Control Panel**
Please choose the action you want from the buttons below. Destructive actions go through a confirmation step.
- Member Actions: Kick • Ban • Softban • Mute/Unmute • Unban • Warn
- Channel Actions: Purge • Nuke • Lock / Unlock • Slowmode
*Kumiho • /modpanel*
**Controls:**
- 👢 Kick
- 🔨 Ban
- 🧹 Softban
- ⏱️ Mute/Unmute
- ✅ Unban
- 🧹 Purge
- ☢️ Nuke
- 🔒 Lock / Unlock
- ⏳ Slowmode
- ⚠️ Warn

#### Moderation panel inner flows (member select, forms, confirmation)
**kick**
- Select the member to act on...
**ban**
- Select the member to act on...
**softban**
- Select the member to act on...
**timeout**
- Select the member to act on...
**Kick - alex**
- Reason — Why are you taking this action? (Optional)
**Ban - alex**
- Reason — Why are you taking this action? (Optional)
**Timeout**
- Duration (w-d-h-m) — E.g. 1d 2h 30m
- Reason — Why are you muting? (Optional)
**Remove Ban (Unban)**
- User ID — ID of the user whose ban will be removed
- Reason — Why are you removing the ban? (Optional)
**Clear Messages**
- Number of Messages to Delete — A number between 1-500
**Channel Slowmode**
- Delay (Seconds or "off") — E.g. 5, 10, 60 or off
- ✅ Confirm
- ❌ Cancel

### Server setup main menu
**⚙️ Kumiho System Setup Menu**
Please select the system you want to configure from the menu below.

📊 System Status

- Log System: ⬜ Not installed
- Ticket System: ⬜ Not installed
- Private Voice Rooms: ⬜ Not installed
- Level System: ⬜ Not installed
- Application System: ⬜ Not installed
- Suggestion System: ⬜ Not installed
- AutoMod: ⬜ Not installed
- Forum Systems: ⬜ Not installed
- Giveaway System: ⬜ Not installed
- Language: ✅ Installed
- Welcome: ⬜ Not installed
**Controls:**
- 🛠️ Select a System...
  - 📝 Log System — Log channels and toggle settings
  - 🎫 Ticket System — Support ticket system settings
  - 🎙️ Private Voice Rooms — User voice room creation system
  - 📈 Level System — XP and role reward system
  - 📋 Application System — Form and staff application system
  - 💡 Suggestion System — Suggestion intake and voting system
  - 🛡️ AutoMod — Profanity, spam and link filters
  - 💬 Forum Systems — Server forum setup
  - 🎉 Giveaway System — Giveaway manager settings
  - 🌐 Language — Server default language
  - 👋 Welcome — New member welcome text and channel

#### Setup sub-views
**📝 Log System**
**📝 Log System Setup**
**Quick Setup** creates all channels automatically, or use **Detailed Settings** to manage individual toggles.
**Controls:**
- ⚙️ Which log toggle do you want to manage?
  - 📝 Message Log — Deleted and edited message logs
  - 🎙️ Voice Log — Room join, leave and stream logs
  - 🛡️ Moderation Log — Staff action logs
  - ⚙️ Server Log — Role, permission and server setting logs
  - ⚠️ Warning Log — Warning add/remove logs
  - 🎫 Ticket Log — Support ticket open/close logs
  - 📋 Application Log — Form application approve/reject logs
  - 💌 Invite Log — Invite create/use logs
  - 🎭 Role Log — Member role give/take logs
- ✨ Quick Setup
- 🗑️ Factory Reset
- 🔙 Back to Main Menu
**🎫 Ticket System**
**🎫 Ticket System Setup**
Set up the support ticket system.
**Controls:**
- 📁 Select the category tickets will open in
- 📝 Select the Ticket Log Channel
- 🛡️ Select the Support Role
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
- 📩 Send Support Panel
**🎙️ Private Voice Rooms**
**🎙️ Private Voice Rooms Setup**
Set up the system where users can create their own voice rooms.
- Quick Setup: The category and the `➕ Oda Oluştur` hub channel are created automatically.
- Existing Channel: You can select a ready voice channel as the hub.
**Controls:**
- 🎙️ Select the Room Hub Channel
- 📁 Select the category rooms will open in
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
**📈 Level System**
**📈 Level System Setup**
Set up the XP and level-up announcement system.
**Controls:**
- 📢 Select the Level-Up Notification Channel
- 🚫 Select channels that earn no XP (Optional)
- 🧑 Select a member to add/remove XP...
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
- 🎁 Add Reward
- ⚡ Add Multiplier
- 📊 View Settings
**📋 Application System**
**📋 Application System Setup**
Set up staff application and support forms.
**Controls:**
- ⚙️ Detailed Settings (Form)...
  - 🌐 Web Dashboard Settings — Advanced settings are in the web panel
- ✨ Quick Setup
- 🛠️ Create Custom Form
- 🗑️ Back to Factory Settings
**💡 Suggestion System**
**💡 Suggestion System Setup**
Set up the suggestion channel where members can share their ideas.
**Controls:**
- 💡 Select the channel suggestions will go to
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
**🛡️ AutoMod**
**🛡️ AutoMod System Setup**
Configure spam, profanity and advertising protections.
**Controls:**
- 📝 Select the AutoMod Log Channel (Optional)
- 🛡️ Select the Whitelist Role
- ⚙️ Detailed Settings (AutoMod On/Off)...
  - 🤬 Profanity Protection
  - 🔗 Link Protection
  - 🛡️ Spam Protection
- 💾 Save [disabled]
- ✨ Max Security
- 🗑️
**💬 Forum Systems**
**💬 Forum System Setup**
Set up the server forum (Q&A etc.) with one click.
**Controls:**
- ⚙️ Detailed Settings (Forum)...
  - 🌐 Web Dashboard Settings — Advanced settings are in the web panel
- ✨ Quick Setup
**🎉 Giveaway System**
**🎉 Giveaway System Setup**
Set up the giveaway channel and infrastructure.
**Controls:**
- ⚙️ Detailed Settings (Giveaway)...
  - 🌐 Web Dashboard Settings — Advanced settings are in the web panel
- ✨ Quick Setup
**🌐 Language**
**🌐 Language**
Pick the server default language. Members without a preference will see this language; those with a preference keep their own.

**Active language:** English (`en`)

Note: factory reset does not delete the server language; it is stored in its own `guild_preferences` table. Members can pick their own language with `/language`.
**Controls:**
- 🌐 Pick the server language
  - 🇬🇧 English — Server default: English
  - 🇹🇷 Türkçe — Server default: Turkish
- 🔙 Back to Main Menu
**👋 Welcome**
**👋 Welcome Settings**
Set up the new member welcome. If a channel is set, the welcome goes there; otherwise a DM is tried first, then an automatic channel.

Channel: **Automatic** (system channel / first suitable channel)
Text: **Default** fixed welcome text

Tip: you can use member, guild and mention placeholders in braces in the text (e.g. {member}).
**Controls:**
- 👋 Select Welcome Channel
- ✏️ Edit Text
- 🤖 Automatic Channel
- 💾 Save [disabled]
- 🗑️

### Economy panel entry
**ℹ️ Economy Panel**
Press **Buy** to buy an item and **Sell Item** to sell one; item selection, quantity and confirmation all happen in the panel.
*Kumiho • /econpanel*
**Controls:**
- 🛒 Buy
- 🪙 Sell Item
- 💰 Balance
- 🎒 Inventory

### Support ticket info panel
**🎫 Ticket System Setup**
Click the **Send Support Panel** button to send the panel where users can open support requests to this channel.

Configure the category, staff roles, and log channel from this panel or via the **Web Dashboard**.
- Setup Panel: `/ticket` • `f.ticket`
- Send Support Panel: `/ticket setup` • `f.ticket setup`
- Add / Remove Member: `/ticket add|remove`
*Kumiho • Support & Communication*
**Controls:**
- 📁 Select the category tickets will open in
- 📝 Select the Ticket Log Channel
- 🛡️ Select the Support Role
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
- 📩 Send Support Panel

### Support ticket panel entry
**🎟️ Support Center**
Have a question? Click the **Open Ticket** button below to contact our support team.
- How does it work?: 1️⃣ Click the **Open Ticket** button
2️⃣ Enter the reason for your request in the form that opens
3️⃣ A private support channel is created for you
*Kumiho • Support Center*
**Controls:**
- 🎟️ Open Ticket
**✅ Support Panel Sent**
The panel was sent to the <#2002> channel. Users can now open tickets via the button.
*Kumiho • Support & Communication*

### Application form entries
- Fill Out the Form
- Approve
- Reject
- 🎫 Open Ticket
- ⚙️ Settings


## 5. Sample error messages

### When an unknown command is typed
**❌ Command not found**
The command you are looking for was not found. Check your spelling and try again.
Type `f.help` for correct usage.
**Controls:**
- ❓ Help

### When permission is missing
**❌ Permission denied**
To use this command you need the following permission(s): `Ban Members`.
This permission usually belongs to a role — if you think you should have it, ask a server administrator.
Type `f.help ban` for correct usage.
**Controls:**
- ❓ Help

### When a special role is required
**❌ Permission denied**
You do not have the special role assigned via the Web Panel required to use this command. If you think you should have it, ask a server administrator.
Type `f.help timeout` for correct usage.
**Controls:**
- ❓ Help

### When a required argument is missing
**❌ Missing information**
The `user` information is missing. Fill in the command correctly and try again.

**Example usage:** `f.warn <user> [reason]`
Type `f.help warn` for correct usage.
**Controls:**
- ❓ Help

### When used too often (cooldown)
**⏳ Please wait a moment**
You need to wait **37 seconds** before using this command again.
Type `f.help daily` for correct usage.
**Controls:**
- ❓ Help


## 6. Language selection flow

### Language gate before the tour
**👋 Kumiho'ya hoş geldin! / 👋 Welcome to Kumiho!**
Önce dilini seç / Pick your language first:

(Şimdilik geç — sonra /language ile değiştirebilirsin. / Skip for now — you can change it later with /language.)
*Yanıtlar yalnızca sana görünür • Kumiho Turu*
**Controls:**
- Türkçe
- English
- Geç/Skip

### Personal language panel (member view)
**🌐 Your language**
Currently: **English** (your preference) · Server default: **English**

Pick a language or reset yours.
**Controls:**
- Türkçe
- English ✅ [disabled]
- Reset

### Personal language panel (admin view)
**🌐 Your language**
Currently: **English** (your preference) · Server default: **English**

Pick a language or reset yours.
**Controls:**
- Türkçe
- English ✅ [disabled]
- Reset
- Server: Türkçe
- Server: English ✅ [disabled]

After the choice, the tour opens in the selected language (see section 2).
