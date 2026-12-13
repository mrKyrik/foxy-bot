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
- `f.timeout`: Times a member out for the given duration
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
- `f.leaderboard`: Lists the richest members of the server.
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
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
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
**📜 [internal detail hidden] 📜**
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

**📜 [internal detail hidden] 📜**
**Manages invite tracking and keeps the invite log (davet_channel).**

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[language|dil]`: Open the language panel (ephemeral).

**⭐ Growth & Economy ⭐**
*No category description specified.*
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard`: Lists the richest members of the server.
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
- `f.timeout`: Times a member out for the given duration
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

**📜 [internal detail hidden] 📜**
**Captures manual (right-click) moderation actions from the audit log and logs them.**

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response

**📜 [internal detail hidden] 📜**
*No category description specified.*

**🧭 General Tools 🧭**
**Button help tour (f.tur / /tur).**
- `f.[tur|yardim-panel|rehber|baslangic]`: Opens the button help tour for new members.

**📜 [internal detail hidden] 📜**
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

**📜 [internal detail hidden] 📜**
**Captures server and moderator events and forwards them to log channels.**

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.log`: Opens the log system setup panel.

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.setup`: Opens the server setup and management panel.

**💡 General Tools 💡**
*No category description specified.*
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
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

**📜 [internal detail hidden] 📜**
**Logs voice join/leave/channel-switch events and computes durations.**

### Group pages
**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

**🔨 BAN 🔨**
Ban group entry point.

Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
prefix: bare `f.ban <@member> [reason]` keeps working by
delegating to the ban leaf with the same parameters.

**Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`
- Base Group Signature: ```json
f.ban```
- Available Subcommands: `ban ban` - Permanently ban a member from the server
`ban softban` - Bans a member, deletes their recent messages, then instantly unbans
`ban unban` - Removes a banned user's server ban

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**🛡️ CATEGORY-PERMISSIONS 🛡️**
Category permission management entry point: list the sub-commands.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
TR alias: `f.kategori-izinleri senkronize <kategori>` •
`f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri]```
- Available Subcommands: `category-permissions set-role` - Applies a role's visibility overwrite to the category and all channels under it.
`category-permissions sync` - Syncs slash commands to this server.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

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
`db warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 EARN 💰**
Earns coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn```
- Available Subcommands: `earn beg` - Earns a small amount of money by begging.
`earn crime` - Earns money by committing a high-risk crime.
`earn fish` - Catches fish and adds them to your inventory.
`earn hunt` - Hunts and adds game to your inventory.
`earn mine` - Mines and adds ore to your inventory.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 FARM 💰**
Manages your virtual farm.
- Base Group Signature: ```json
f.farm```
- Available Subcommands: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**📝 FORM 📝**
Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`
- Base Group Signature: ```json
f.[form|basvuru|app]```
- Available Subcommands: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Creates a new text channel in the server
`form sil` - Permanently deletes the given text channel

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ FORUM ⚙️**
Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`
- Base Group Signature: ```json
f.forum```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 GAMBLE 💰**
Betting games: slots, roulette, blackjack and more.
- Base Group Signature: ```json
f.gamble```
- Available Subcommands: `gamble blackjack` - Plays blackjack.
`gamble gamble` - Plays heads-or-tails with a bet.
`gamble highlow` - Plays the high-low card game.
`gamble roulette` - Plays roulette.
`gamble scratch` - Opens a scratch card.
`gamble slots` - Plays the slot machine with a bet.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**🎉 GIVEAWAY 🎉**
Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`
- Base Group Signature: ```json
f.[giveaway|gway|cekilis]```
- Available Subcommands: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Picks a new winner for a finished giveaway.
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

**🔨 KANAL 🔨**
Channel group entry point: list sub-commands.

**Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`
- Base Group Signature: ```json
f.kanal```
- Available Subcommands: `kanal nuke` - Resets a channel by cloning it and deleting the old one
`kanal olustur` - Creates a new text channel in the server
`kanal sil` - Permanently deletes the given text channel
`kanal slowmode` - Sets the channel slowmode delay

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**🔨 KAYIT 🔨**
Records group entry point: list sub-commands.

**Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`
- Base Group Signature: ```json
f.kayit```
- Available Subcommands: `kayit liste` - Lists the server's moderation action history
`kayit uyari-sil` - Deletes a single warning record from the system
`kayit uyarilar` - Lists a member's warning records

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⭐ LEADERBOARD ⭐**
Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`
- Base Group Signature: ```json
f.leaderboard```
- Available Subcommands: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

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
`log warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 MARKET 💰**
Lists items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store]```
- Available Subcommands: `market buy` - Buys an item from the shop.
`market sell` - Sells an item from your inventory.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response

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

**💰 PERK 💰**
Manages purchased economy perks.
- Base Group Signature: ```json
f.perk```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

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

**🔨 SES 🔨**
Voice group entry point: list sub-commands.

**Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
• `/ses mute user:@member reason:reason`
- Base Group Signature: ```json
f.ses```
- Available Subcommands: `ses deafen` - Deafens a member in a voice channel
`ses disconnect` - Disconnects a member from their voice channel
`ses move` - Moves a member to another voice channel
`ses mute` - Mutes a member in a voice channel
`ses undeafen` - Removes a member's voice deafen
`ses unmute` - Removes a member's voice mute

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ SETUP ⚙️**
Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`
- Base Group Signature: ```json
f.setup```
- Available Subcommands: `setup sync-roles` - Syncs member roles with the database.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social```
- Available Subcommands: `social divorce` - Ends your marriage.
`social marry` - Proposes marriage to a member.
`social rob` - Attempts to rob another member.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💡 SUGGEST 💡**
Submits a suggestion to the server (prefix) or opens the setup panel.

With text, the suggestion is submitted. Bare `/suggest` (no text) opens the
setup panel for admins (Manage Server) and shows the usage hint to members.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>` • `/suggest` (panel/usage, no text)
- Base Group Signature: ```json
f.[suggest|oneri]```
- Available Subcommands: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest send` - Submits a new suggestion to the server.

- Shortcut Aliases: `oneri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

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

**🔨 TIMEOUT 🔨**
Timeout group entry point.

Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
working by delegating to the timeout leaf.

**Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
- Base Group Signature: ```json
f.timeout```
- Available Subcommands: `timeout timeout` - Times a member out for the given duration
`timeout untimeout` - Removes a member's timeout

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**💰 WALLET 💰**
Shows wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal]```
- Available Subcommands: `wallet cooldowns` - Shows your economy cooldowns.
`wallet deposit` - Deposits money from your wallet to your bank.
`wallet leaderboard` - Lists the richest members of the server.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Withdraws money from your bank to your wallet.

- Shortcut Aliases: `balance` `bal`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

**🛡️ YETKI 🛡️**
Permission group entry point: list the sub-commands.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases.
- Base Group Signature: ```json
f.[yetki|permission]```
- Available Subcommands: `yetki komut-ac` - Re-enables a disabled command server-wide.
`yetki komut-kapat` - Disables a command server-wide.
`yetki liste` - Lists the server's moderation action history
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
- ↩️ Categories
### Try-it demo step: 🔧
**▶️ Try Example: 🔧 General**
You can type like this:
```
/ping
```
This example only shows you the bot's latency; it sends nothing to anyone.
- 🏓 Bot latency (live): `unmeasured`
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
Earn XP by talking, climb the leaderboard.
- `/rank`: Your own level card and XP status.
- `/leaderboard`: The server's XP leaderboard.
- `/level`: Button rank panel; edit your own card.
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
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

**🎮 8ball 🎮**
Ask the magic 8ball a question.

**Usage:** `{prefix}8ball`
- Syntax Format: ```
f.8ball```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/8ball <soru>`

**🔧 about 🔧**
Get information about the bot.

**Usage:** `{prefix}about`
- Syntax Format: ```
f.[about|botinfo|stats]```
- Shortcut Aliases: `botinfo` `stats`
*Parameters Notation: <required_argument> | [optional_argument]*

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antilink [action]`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antiprofanity [action]`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antispam [action]`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod antizalgo [action]`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod whitelist`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod whitelist add [domain]`

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod`: Manages the auto-moderation filters.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash usage: `/automod whitelist remove [domain]`

**🔧 avatar 🔧**
View a user's avatar.

**Usage:** `{prefix}avatar [@user]`
- Syntax Format: ```
f.[avatar|pfp|profile picture]```
- Shortcut Aliases: `pfp` `profile picture`
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 BAN 🔨**
Ban group entry point.

Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
prefix: bare `f.ban <@member> [reason]` keeps working by
delegating to the ban leaf with the same parameters.

**Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`
- Base Group Signature: ```json
f.ban```
- Available Subcommands: `ban ban` - Permanently ban a member from the server
`ban softban` - Bans a member, deletes their recent messages, then instantly unbans
`ban unban` - Removes a banned user's server ban

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ban`

**🔨 ban 🔨**
Ban a member from the server.

**Usage:** `{prefix}ban ban <@member> [reason]` • `/ban ban user:@member reason:reason`
Legacy prefix `f.ban <@member> [reason]` also works (group callback delegates here).
- Syntax Format: ```
f.ban```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban ban [user] [reason]`

**🔨 softban 🔨**
Ban a member, delete their recent messages, then instantly unban.

**Usage:** `{prefix}ban softban <@member> [days] [reason]` • `/ban softban user:@member days:7 reason:reason`
Legacy prefix `f.softban` kept via prefix-only shim below.
- Syntax Format: ```
f.softban```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban softban [user] [days] [reason]`

**🔨 unban 🔨**
Remove a member's ban.

**Usage:** `{prefix}ban unban <user_id> [reason]` • `/ban unban user_id:123456789 reason:reason`
Legacy prefix `f.unban` kept via prefix-only shim below.
- Syntax Format: ```
f.unban```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban unban <user_id> [reason]`

**🔧 banner 🔧**
View a user's banner.

**Usage:** `{prefix}banner [@user]`
- Syntax Format: ```
f.banner```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 bite 🎮**
Bite someone.

**Usage:** `{prefix}bite`
- Syntax Format: ```
f.bite```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 blush 🎮**
Blush.

**Usage:** `{prefix}blush`
- Syntax Format: ```
f.blush```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 boop 🎮**
Boop someone.

**Usage:** `{prefix}boop`
- Syntax Format: ```
f.boop```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ botban ⚙️**
Ban a user from using the bot (legacy prefix path).

**Usage:** `{prefix}botban <@user/ID/username>` • `/owner ban target:<user> system:bot action:ban`
- Syntax Format: ```
f.[botban|banbot]```
- Shortcut Aliases: `banbot`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ botunban ⚙️**
Remove a user's bot ban (legacy prefix path).

**Usage:** `{prefix}botunban <@user/ID/username>` • `/owner ban target:<user> system:bot action:unban`
- Syntax Format: ```
f.[botunban|unbanbot]```
- Shortcut Aliases: `unbanbot`
*Parameters Notation: <required_argument> | [optional_argument]*

**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`
- Syntax Format: ```
f.[carpanpanel|multiplierpanel|carpan_panel]```
- Shortcut Aliases: `multiplierpanel` `carpan_panel`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 cat 🎮**
Get a random cat picture.

**Usage:** `{prefix}cat`
- Syntax Format: ```
f.[cat|meow]```
- Shortcut Aliases: `meow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/cat`

**🛡️ CATEGORY-PERMISSIONS 🛡️**
Category permission management entry point: list the sub-commands.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
TR alias: `f.kategori-izinleri senkronize <kategori>` •
`f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri]```
- Available Subcommands: `category-permissions set-role` - Applies a role's visibility overwrite to the category and all channels under it.
`category-permissions sync` - Syncs slash commands to this server.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/category-permissions`

**🛡️ set-role 🛡️**
Set a role's view_channel overwrite on a category and all its channels.

**Usage:** `{prefix}category-permissions set-role <kategori> <@rol> ac|kapat` •
`/category-permissions set-role kategori:<kategori> rol:<rol> gorunum:ac`
TR alias: `f.kategori-izinleri rol-ayarla <kategori> <@rol> kapat`.
- Syntax Format: ```
f.[set-role|rol-ayarla|set_role]```
- Shortcut Aliases: `rol-ayarla` `set_role`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/category-permissions set-role <kategori> <rol> <gorunum>`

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
- Slash usage: `/category-permissions sync <kategori>`

**🎮 choose 🎮**
Let the bot choose between options.

**Usage:** `{prefix}choose`
- Syntax Format: ```
f.[choose|choice]```
- Shortcut Aliases: `choice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/choose <secenekler>`

**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- Syntax Format: ```
f.clearwarn```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 coinflip 🎮**
Flip a coin.

**Usage:** `{prefix}coinflip`
- Syntax Format: ```
f.[coinflip|cf]```
- Shortcut Aliases: `cf`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/coinflip`

**🛡️ command-disable 🛡️**
Prefix (EN) alias for `/yetki komut-kapat`; legacy `f.komut-kapat` kept.
- Syntax Format: ```
f.[command-disable|komut-kapat]```
- Shortcut Aliases: `komut-kapat`
*Parameters Notation: <required_argument> | [optional_argument]*

**🛡️ command-enable 🛡️**
Prefix (EN) alias for `/yetki komut-ac`; legacy `f.komut-ac` kept.
- Syntax Format: ```
f.[command-enable|komut-ac]```
- Shortcut Aliases: `komut-ac`
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).
- Syntax Format: ```
f.create_channel```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 cry 🎮**
Cry.

**Usage:** `{prefix}cry`
- Syntax Format: ```
f.cry```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 cuddle 🎮**
Cuddle with someone.

**Usage:** `{prefix}cuddle`
- Syntax Format: ```
f.cuddle```
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 daily 💰**
Claims your daily reward.
- Syntax Format: ```
f.daily```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/daily`

**🎮 dance 🎮**
Dance.

**Usage:** `{prefix}dance`
- Syntax Format: ```
f.dance```
*Parameters Notation: <required_argument> | [optional_argument]*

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
`db warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ APP ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.app```
- Available Subcommands: `app accept` - No description.
`app create` - No description.
`app reject` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ accept ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.accept```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ reject ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.reject```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ INVITE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.invite```
- Available Subcommands: `invite create` - No description.
`invite use` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ use ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.use```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ MOD ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.mod```
- Available Subcommands: `mod channel` - No description.
`mod msg` - No description.
`mod role` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ channel ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.channel```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ msg ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.msg```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ ROLE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.role```
- Available Subcommands: `role add` - No description.
`role remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ SERVER ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.server```
- Available Subcommands: `server emoji` - No description.
`server perm` - No description.
`server role` - No description.
`server update` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ emoji ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.emoji```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ perm ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.perm```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ update ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.update```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ TEXT ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.text```
- Available Subcommands: `text delete` - No description.
`text edit` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ delete ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.delete```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ edit ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.edit```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ TICKET ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.ticket```
- Available Subcommands: `ticket close` - No description.
`ticket create` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ close ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.close```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ VOICE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.voice```
- Available Subcommands: `voice join` - No description.
`voice stream` - No description.
`voice switch` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ join ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.join```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ stream ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.stream```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ switch ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.switch```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ WARN ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.warn```
- Available Subcommands: `warn add` - No description.
`warn remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ dblog ⚙️**
Lists recent db_event_logs records. Usage: `{prefix}dblog <type> [@user] [limit]`
- Syntax Format: ```
f.dblog```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).
- Syntax Format: ```
f.delete_channel```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 dog 🎮**
Get a random dog picture.

**Usage:** `{prefix}dog`
- Syntax Format: ```
f.[dog|woof]```
- Shortcut Aliases: `woof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/dog`

**💰 EARN 💰**
Earns coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn```
- Available Subcommands: `earn beg` - Earns a small amount of money by begging.
`earn crime` - Earns money by committing a high-risk crime.
`earn fish` - Catches fish and adds them to your inventory.
`earn hunt` - Hunts and adds game to your inventory.
`earn mine` - Mines and adds ore to your inventory.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/earn`

**💰 beg 💰**
Earns a small amount by begging.
- Syntax Format: ```
f.beg```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn beg`

**💰 crime 💰**
Commits a risky crime to earn money.
- Syntax Format: ```
f.crime```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn crime`

**💰 fish 💰**
Goes fishing and adds the catch to inventory.
- Syntax Format: ```
f.fish```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn fish`

**💰 hunt 💰**
Hunts and adds game to inventory.
- Syntax Format: ```
f.hunt```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn hunt`

**💰 mine 💰**
Mines and adds ore to inventory.
- Syntax Format: ```
f.mine```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn mine`

**⚙️ ecoban ⚙️**
Ban a user from the economy system (legacy prefix path).

**Usage:** `{prefix}ecoban <@user/ID/username>` • `/owner ban target:<user> system:eco action:ban`
- Syntax Format: ```
f.[ecoban|economyban]```
- Shortcut Aliases: `economyban`
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 econpanel 💰**
Opens the button economy panel (buy/sell items).

Prefix-only: no new hybrid node is added because of the 100 global slash limit.
- Syntax Format: ```
f.[econpanel|marketpanel|pazar]```
- Shortcut Aliases: `marketpanel` `pazar`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ ecounban ⚙️**
Remove a user's economy ban (legacy prefix path).

**Usage:** `{prefix}ecounban <@user/ID/username>` • `/owner ban target:<user> system:eco action:unban`
- Syntax Format: ```
f.[ecounban|economyunban]```
- Shortcut Aliases: `economyunban`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 fact 🎮**
Get a random interesting fact.

**Usage:** `{prefix}fact`
- Syntax Format: ```
f.fact```
*Parameters Notation: <required_argument> | [optional_argument]*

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

**💰 harvest 💰**
Harvests ripe crops.

Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
- Syntax Format: ```
f.harvest```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm harvest`

**💰 plant 💰**
Plants seeds in your farm.

Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
- Syntax Format: ```
f.plant```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm plant [urun]`

**💰 status 💰**
Shows your farm status.

Usage: `/farm status` (prefix: `{prefix}farm status`)
- Syntax Format: ```
f.status```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm status`

**💰 water 💰**
Waters your farm.

Usage: `/farm water` (prefix: `{prefix}farm water`)
- Syntax Format: ```
f.water```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm water`

**📝 FORM 📝**
Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`
- Base Group Signature: ```json
f.[form|basvuru|app]```
- Available Subcommands: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Creates a new text channel in the server
`form sil` - Permanently deletes the given text channel

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/form`

**📝 mesaj 📝**
Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`
- Syntax Format: ```
f.[mesaj|send_message]```
- Shortcut Aliases: `send_message`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form mesaj <form_id>`

**📝 olustur 📝**
Creates a new custom form.

**Usage:** `/form olustur form_id:<id> baslik:<title> form_turu:<type> soru_1:<question>` • `{prefix}form olustur` • `{prefix}form_create`
- Syntax Format: ```
f.[olustur|create]```
- Shortcut Aliases: `create`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`

**📝 sil 📝**
Deletes a form from the database.

**Usage:** `/form sil form_id:<id>` • `{prefix}form sil <id>` • `{prefix}form_delete <id>`
- Syntax Format: ```
f.[sil|delete]```
- Shortcut Aliases: `delete`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form sil <form_id>`

**📝 form_create 📝**
Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`
- Syntax Format: ```
f.[form_create|form_olustur]```
- Shortcut Aliases: `form_olustur`
*Parameters Notation: <required_argument> | [optional_argument]*

**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`
- Syntax Format: ```
f.[form_delete|form_sil]```
- Shortcut Aliases: `form_sil`
*Parameters Notation: <required_argument> | [optional_argument]*

**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`
- Syntax Format: ```
f.[form_send_message|form_mesaji_gonder]```
- Shortcut Aliases: `form_mesaji_gonder`
*Parameters Notation: <required_argument> | [optional_argument]*

**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`
- Syntax Format: ```
f.[formpanel|form_panel]```
- Shortcut Aliases: `form_panel`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ FORUM ⚙️**
Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`
- Base Group Signature: ```json
f.forum```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/forum`

**⚙️ create ⚙️**
Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[create|olustur]```
- Shortcut Aliases: `olustur`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum create <isim>`

**⚙️ delete ⚙️**
Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[delete|sil]```
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum delete <forum>`

**⚙️ post ⚙️**
Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[post|mesaj]```
- Shortcut Aliases: `mesaj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum post <forum> <baslik> <icerik>`

**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_create|forum_olustur|forumkur|createforum]```
- Shortcut Aliases: `forum_olustur` `forumkur` `createforum`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum]```
- Shortcut Aliases: `forum_sil` `forumkapat` `deleteforum`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forum_post|forum_mesaj|forumpost]```
- Shortcut Aliases: `forum_mesaj` `forumpost`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator
- Syntax Format: ```
f.[forumpanel|forum_panel|forumpaneli]```
- Shortcut Aliases: `forum_panel` `forumpaneli`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).

Prefix-only: no new hybrid node is added because of the 100 global slash limit.
- Syntax Format: ```
f.[funpanel|eglencepanel]```
- Shortcut Aliases: `eglencepanel`
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 GAMBLE 💰**
Betting games: slots, roulette, blackjack and more.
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

**💰 blackjack 💰**
Plays blackjack.
- Syntax Format: ```
f.[blackjack|bj]```
- Shortcut Aliases: `bj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble blackjack [bahis]`

**💰 gamble 💰**
Plays heads-or-tails with a bet.
- Syntax Format: ```
f.[gamble|cfg]```
- Shortcut Aliases: `cfg`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble gamble [secim] [bahis]`

**💰 highlow 💰**
Plays the high-low card game.
- Syntax Format: ```
f.[highlow|hl]```
- Shortcut Aliases: `hl`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble highlow [bahis]`

**💰 roulette 💰**
Plays roulette.
- Syntax Format: ```
f.roulette```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble roulette [tahmin] [bahis]`

**💰 scratch 💰**
Opens a scratch card.
- Syntax Format: ```
f.scratch```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble scratch`

**💰 slots 💰**
Plays the slot machine with a bet.
- Syntax Format: ```
f.slots```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble slots [bahis]`

**🎉 GIVEAWAY 🎉**
Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`
- Base Group Signature: ```json
f.[giveaway|gway|cekilis]```
- Available Subcommands: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Picks a new winner for a finished giveaway.
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/giveaway`

**🎉 end 🎉**
Ends an active giveaway early.

The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`
- Syntax Format: ```
f.end```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway end <message_id>`

**🎉 list 🎉**
Lists the active giveaways on this server.

**Usage:** `{prefix}giveaway list` • `/giveaway list`
- Syntax Format: ```
f.list```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway list`

**🎉 reroll 🎉**
Picks a new winner for a finished giveaway.

**Usage:** `{prefix}giveaway reroll <message_id>` • `/giveaway reroll message_id:<id>`
- Syntax Format: ```
f.reroll```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway reroll [message_id]`

**🎉 start 🎉**
Starts a giveaway in the current channel.

**Usage:** `{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>`
- Syntax Format: ```
f.start```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway start [duration] [prize] [winners_count]`

**🎉 giveawaypanel 🎉**
Opens the giveaway start panel (button -> form -> confirm).

**Usage:** `{prefix}giveawaypanel`
- Syntax Format: ```
f.[giveawaypanel|cekilispanel]```
- Shortcut Aliases: `cekilispanel`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ givemoney ⚙️**
Add economy balance to a user (legacy prefix path).

**Usage:** `{prefix}givemoney <@user/ID/username> <amount>` • `/owner eco-give target:<user> amount:<amount>`
- Syntax Format: ```
f.[givemoney|ecogive|mint]```
- Shortcut Aliases: `ecogive` `mint`
*Parameters Notation: <required_argument> | [optional_argument]*

**📜 help 📜**
Open the interactive [internal detail hidden] panel (slash) or the same panel (prefix).
- Syntax Format: ```
f.[help|h]```
- Shortcut Aliases: `h`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/help [command]`

**🎮 highfive 🎮**
High-five someone.

**Usage:** `{prefix}highfive`
- Syntax Format: ```
f.highfive```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 howaustic 🎮**
Measure how autistic someone is.

**Usage:** `{prefix}howaustic`
- Syntax Format: ```
f.[howaustic|howautistic]```
- Shortcut Aliases: `howautistic`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 howgay 🎮**
Measure how gay someone is.

**Usage:** `{prefix}howgay`
- Syntax Format: ```
f.howgay```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 hug 🎮**
Hug someone.

**Usage:** `{prefix}hug`
- Syntax Format: ```
f.hug```
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/inventory`

**💰 use 💰**
Uses a usable item from inventory.
- Syntax Format: ```
f.use```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/inventory use [esya]`

**🎮 iq 🎮**
Measure someone's IQ.

**Usage:** `{prefix}iq`
- Syntax Format: ```
f.iq```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 joke 🎮**
Get a random joke.

**Usage:** `{prefix}joke`
- Syntax Format: ```
f.joke```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 KANAL 🔨**
Channel group entry point: list sub-commands.

**Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`
- Base Group Signature: ```json
f.kanal```
- Available Subcommands: `kanal nuke` - Resets a channel by cloning it and deleting the old one
`kanal olustur` - Creates a new text channel in the server
`kanal sil` - Permanently deletes the given text channel
`kanal slowmode` - Sets the channel slowmode delay

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/kanal`

**🔨 nuke 🔨**
Reset a channel (clone + delete the old channel).

**Usage:** `{prefix}kanal nuke [#channel]` • `/kanal nuke channel:#channel`
Legacy prefix `f.nuke` kept via prefix-only shim below.
- Syntax Format: ```
f.nuke```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal nuke [channel]`

**🔨 olustur 🔨**
Create a new text channel in the server.

**Usage:** `{prefix}kanal olustur <channel-name>` • `/kanal olustur channel_name:announcements`
Legacy prefix `f.create_channel` kept via prefix-only shim below.
- Syntax Format: ```
f.[olustur|create_channel]```
- Shortcut Aliases: `create_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal olustur <channel_name>`

**🔨 sil 🔨**
Delete a text channel.

**Usage:** `{prefix}kanal sil <#channel>` • `/kanal sil channel:#channel`
Legacy prefix `f.delete_channel` kept via prefix-only shim below.
- Syntax Format: ```
f.[sil|delete_channel]```
- Shortcut Aliases: `delete_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal sil <channel>`

**🔨 slowmode 🔨**
Set the channel slowmode delay.

**Usage:** `{prefix}kanal slowmode <seconds/off> [#channel]` • `/kanal slowmode seconds:10 channel:#channel`
Legacy prefix `f.slowmode` kept via prefix-only shim below.
- Syntax Format: ```
f.[slowmode|yavasmod|slow]```
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal slowmode [seconds] [channel]`

**🔨 KAYIT 🔨**
Records group entry point: list sub-commands.

**Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`
- Base Group Signature: ```json
f.kayit```
- Available Subcommands: `kayit liste` - Lists the server's moderation action history
`kayit uyari-sil` - Deletes a single warning record from the system
`kayit uyarilar` - Lists a member's warning records

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/kayit`

**🔨 liste 🔨**
Show the server's moderation action history.

**Usage:** `{prefix}kayit liste [@member] [limit]` • `/kayit liste user:@member limit:10`
Legacy prefix `f.modlogs` (aliases `f.modlog`, `f.history`) kept via shim below.
- Syntax Format: ```
f.[liste|modlogs|history|modlog]```
- Shortcut Aliases: `modlogs` `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit liste [user] [limit]`

**🔨 uyari-sil 🔨**
Delete a warning record.

**Usage:** `{prefix}kayit uyari-sil <warn_id>` • `/kayit uyari-sil warn_id:12`
Legacy prefix `f.clearwarn` kept via prefix-only shim below.
- Syntax Format: ```
f.[uyari-sil|clearwarn]```
- Shortcut Aliases: `clearwarn`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit uyari-sil <warn_id>`

**🔨 uyarilar 🔨**
List a member's warnings.

**Usage:** `{prefix}kayit uyarilar [@member]` • `/kayit uyarilar user:@member`
Legacy prefix `f.warns` kept via prefix-only shim below.
- Syntax Format: ```
f.[uyarilar|warns|warnlist]```
- Shortcut Aliases: `warns` `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit uyarilar [user]`

**🔨 kick 🔨**
Kick a user from the server.

**Usage:** `{prefix}kick <@member> [reason]` • `/kick user:@member reason:reason`
- Syntax Format: ```
f.kick```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kick [user] [reason]`

**🎮 kiss 🎮**
Kiss someone.

**Usage:** `{prefix}kiss`
- Syntax Format: ```
f.kiss```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[language|dil]`: Open the language panel (ephemeral).
- Slash usage: `/language`

**🎮 laugh 🎮**
Laugh.

**Usage:** `{prefix}laugh`
- Syntax Format: ```
f.laugh```
*Parameters Notation: <required_argument> | [optional_argument]*

**⭐ LEADERBOARD ⭐**
Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`
- Base Group Signature: ```json
f.leaderboard```
- Available Subcommands: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/leaderboard`

**⭐ voice ⭐**
Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`
- Syntax Format: ```
f.voice```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/leaderboard voice`

**⭐ xp ⭐**
Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`
- Syntax Format: ```
f.xp```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/leaderboard xp`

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
- Slash usage: `/level`

**⭐ add ⭐**
Manually adds XP to a member.

**Usage:** `{prefix}level add @kullanıcı <miktar>` • `/level add üye:<@kullanıcı> miktar:<miktar>`
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level add <member> <amount>`

**⭐ channel_remove ⭐**
Disable the level-up announcement channel.

**Usage:** `{prefix}level channel_remove` • `/level channel_remove`
- Syntax Format: ```
f.channel_remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level channel_remove`

**⭐ channel_set ⭐**
Set the level-up announcement channel.

**Usage:** `{prefix}level channel_set <#kanal>` • `/level channel_set kanal:<#kanal>`
- Syntax Format: ```
f.channel_set```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level channel_set <channel>`

**⭐ ignore_add ⭐**
Exempts a channel from XP gain.

**Usage:** `{prefix}level ignore_add [<#kanal>]` • `/level ignore_add [kanal:<#kanal>]`
- Syntax Format: ```
f.[ignore_add|ignore]```
- Shortcut Aliases: `ignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level ignore_add [channel]`

**⭐ ignore_remove ⭐**
Removes a channel's XP exemption.

**Usage:** `{prefix}level ignore_remove [<#kanal>]` • `/level ignore_remove [kanal:<#kanal>]`
- Syntax Format: ```
f.[ignore_remove|unignore]```
- Shortcut Aliases: `unignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level ignore_remove [channel]`

**⭐ multiplier_add ⭐**
Adds an XP multiplier to a role.

**Usage:** `{prefix}level multiplier_add <@rol> <çarpan>` • `/level multiplier_add rol:<@rol> çarpan:<çarpan>`
- Syntax Format: ```
f.multiplier_add```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_add <role> <multiplier>`

**⭐ multiplier_list ⭐**
Lists the defined XP multipliers.

**Usage:** `{prefix}level multiplier_list` • `/level multiplier_list`
- Syntax Format: ```
f.multiplier_list```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_list`

**⭐ multiplier_remove ⭐**
Removes a role's XP multiplier.

**Usage:** `{prefix}level multiplier_remove <@rol>` • `/level multiplier_remove rol:<@rol>`
- Syntax Format: ```
f.multiplier_remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_remove <role>`

**⭐ rank_bg ⭐**
Creates a temporary link to change your rank background on the web.

**Usage:** `{prefix}level rank_bg` • `/level rank_bg`
- Syntax Format: ```
f.rank_bg```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level rank_bg`

**⭐ rank_color ⭐**
Changes your rank theme color. E.g.: #FF0000

**Usage:** `{prefix}level rank_color <hex_kodu>` • `/level rank_color hex_code:<hex_kodu>`
- Syntax Format: ```
f.rank_color```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level rank_color <hex_code>`

**⭐ remove ⭐**
Manually removes XP from a member.

**Usage:** `{prefix}level remove @kullanıcı <miktar>` • `/level remove üye:<@kullanıcı> miktar:<miktar>`
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level remove <member> <amount>`

**⭐ reward_add ⭐**
Defines a role reward for a level.

**Usage:** `{prefix}level reward_add <seviye> <@rol>` • `/level reward_add seviye:<seviye> rol:<@rol>`
- Syntax Format: ```
f.[reward_add|add_reward|reward]```
- Shortcut Aliases: `add_reward` `reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_add [level] [role]`

**⭐ reward_list ⭐**
Lists the defined level role rewards.

**Usage:** `{prefix}level reward_list` • `/level reward_list`
- Syntax Format: ```
f.[reward_list|rewards]```
- Shortcut Aliases: `rewards`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_list`

**⭐ reward_remove ⭐**
Removes a level's role reward.

**Usage:** `{prefix}level reward_remove <seviye>` • `/level reward_remove seviye:<seviye>`
- Syntax Format: ```
f.[reward_remove|remove_reward]```
- Shortcut Aliases: `remove_reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_remove [level]`

**⭐ xp_rate_set ⭐**
Set the per-message XP range for the server.

**Usage:** `{prefix}level xp_rate_set <min> <max>` • `/level xp_rate_set min_xp:<min> max_xp:<max>`
- Syntax Format: ```
f.xp_rate_set```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level xp_rate_set <min_xp> <max_xp>`

**🎮 lick 🎮**
Lick someone.

**Usage:** `{prefix}lick`
- Syntax Format: ```
f.lick```
*Parameters Notation: <required_argument> | [optional_argument]*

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
`log warn` - Warns a member and records it in the database

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ APP ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.app```
- Available Subcommands: `app accept` - No description.
`app create` - No description.
`app reject` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ accept ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.accept```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ reject ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.reject```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ INVITE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.invite```
- Available Subcommands: `invite create` - No description.
`invite use` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ use ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.use```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ MOD ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.mod```
- Available Subcommands: `mod channel` - No description.
`mod msg` - No description.
`mod role` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ channel ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.channel```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ msg ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.msg```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ ROLE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.role```
- Available Subcommands: `role add` - No description.
`role remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ SERVER ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.server```
- Available Subcommands: `server emoji` - No description.
`server perm` - No description.
`server role` - No description.
`server update` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ emoji ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.emoji```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ perm ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.perm```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ role ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.role```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ update ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.update```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ set ⚙️**
Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
- Syntax Format: ```
f.set```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ TEXT ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.text```
- Available Subcommands: `text delete` - No description.
`text edit` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ delete ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.delete```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ edit ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.edit```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ TICKET ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.ticket```
- Available Subcommands: `ticket close` - No description.
`ticket create` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ close ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.close```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ create ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.create```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ VOICE ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.voice```
- Available Subcommands: `voice join` - No description.
`voice stream` - No description.
`voice switch` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ join ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.join```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ stream ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.stream```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ switch ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.switch```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ WARN ⚙️**
No comprehensive description provided.
- Base Group Signature: ```json
f.warn```
- Available Subcommands: `warn add` - No description.
`warn remove` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

**⚙️ add ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ remove ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 love 🎮**
Measures the love between two users.
Usage: `{prefix}love <user> [user2]`
- Syntax Format: ```
f.love```
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 MARKET 💰**
Lists items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store]```
- Available Subcommands: `market buy` - Buys an item from the shop.
`market sell` - Sells an item from your inventory.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/market`

**💰 buy 💰**
Buys an item from the shop.
- Syntax Format: ```
f.buy```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/market buy [esya]`

**💰 sell 💰**
Sells an item from inventory.
- Syntax Format: ```
f.sell```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/market sell [esya] [adet]`

**🎮 meme 🎮**
Get a random meme from Reddit.

**Usage:** `{prefix}meme`
- Syntax Format: ```
f.meme```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/meme`

**🎮 mock 🎮**
Mock a user's message.

**Usage:** `{prefix}mock`
- Syntax Format: ```
f.mock```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).
- Syntax Format: ```
f.[modlogs|history|modlog]```
- Shortcut Aliases: `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 modpanel 🔨**
Opens the moderator control panel.

**Usage:** `{prefix}modpanel` • `/modpanel`
- Syntax Format: ```
f.[modpanel|mod_panel]```
- Shortcut Aliases: `mod_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/modpanel`

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw`

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw bdsm`

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw feet`

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw hentai`

**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw`: Groups the 18+ content commands; all return a joke response
- Slash usage: `/nsfw rule34`

**🔨 nuke 🔨**
Legacy prefix alias for `/kanal nuke` (same leaf body).
- Syntax Format: ```
f.nuke```
*Parameters Notation: <required_argument> | [optional_argument]*

**💡 oneripanel 💡**
Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
- Syntax Format: ```
f.[oneripanel|suggestpanel]```
- Shortcut Aliases: `suggestpanel`
*Parameters Notation: <required_argument> | [optional_argument]*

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

**🔧 owners 🔧**
List the bot owners.

**Usage:** `{prefix}owners`
- Syntax Format: ```
f.owners```
*Parameters Notation: <required_argument> | [optional_argument]*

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

**🛡️ add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
- Syntax Format: ```
f.[add|ekle]```
- Shortcut Aliases: `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*

**🛡️ list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
- Syntax Format: ```
f.[list|listele]```
- Shortcut Aliases: `listele`
*Parameters Notation: <required_argument> | [optional_argument]*

**🛡️ remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.
- Syntax Format: ```
f.[remove|sil]```
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 pat 🎮**
Pat someone.

**Usage:** `{prefix}pat`
- Syntax Format: ```
f.pat```
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 pay 💰**
Sends money to another member.
- Syntax Format: ```
f.[pay|give]```
- Shortcut Aliases: `give`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/pay [kullanici] [miktar]`

**💰 PERK 💰**
Manages purchased economy perks.
- Base Group Signature: ```json
f.perk```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/perk`

**💰 color 💰**
Changes the color of your top role.

Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
- Syntax Format: ```
f.color```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/perk color [renk]`

**💰 title 💰**
Customizes your balance title.

Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
- Syntax Format: ```
f.title```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/perk title [baslik]`

**🔧 ping 🔧**
Check the bot's latency.

**Usage:** `{prefix}ping`
- Syntax Format: ```
f.ping```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ping`

**🎮 poke 🎮**
Poke someone.

**Usage:** `{prefix}poke`
- Syntax Format: ```
f.poke```
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 punch 🎮**
Punch someone.

**Usage:** `{prefix}punch`
- Syntax Format: ```
f.punch```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 purge 🔨**
Bulk-deletes messages in the channel.

**Usage:** `{prefix}purge [amount]` • `/purge amount:25`
- Syntax Format: ```
f.purge```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/purge [amount]`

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
- Slash usage: `/rage`

**🎮 add 🎮**
Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
- Syntax Format: ```
f.[add|ver]```
- Shortcut Aliases: `ver`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage add <uye> [miktar]`

**🎮 list 🎮**
List the configured items.

**Usage:** `{prefix}list`
- Syntax Format: ```
f.list```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage list`

**🎮 remove 🎮**
Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage remove <uye> <miktar>`

**🎮 set 🎮**
Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`
- Syntax Format: ```
f.set```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage set <uye> <miktar>`

**⭐ rank ⭐**
Shows a member's level card.

**Usage:** `{prefix}rank [@member]` • `/rank [@member]`
- Syntax Format: ```
f.rank```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rank [member]`

**🎮 roll 🎮**
Roll a dice.

**Usage:** `{prefix}roll`
- Syntax Format: ```
f.[roll|dice]```
- Shortcut Aliases: `dice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/roll [yuz]`

**🎙️ room-setup 🎙️**
Set up the private voice room system.

Quick setup creates the category and hub channel; an existing voice channel can be configured too.

**Usage:** `{prefix}room-setup` • `/oda-kurulum`
- Syntax Format: ```
f.[room-setup|oda|oda-kurulum]```
- Shortcut Aliases: `oda` `oda-kurulum`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 rps 🎮**
Play Rock Paper Scissors.

**Usage:** `{prefix}rps`
- Syntax Format: ```
f.rps```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rps <secim>`

**🎮 say 🎮**
Make the bot say something.

**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`
- Syntax Format: ```
f.say```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/say <mesaj> [hedef]`

**🔨 SES 🔨**
Voice group entry point: list sub-commands.

**Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
• `/ses mute user:@member reason:reason`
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

**🔨 deafen 🔨**
Deafen a member in a voice channel.

**Usage:** `{prefix}ses deafen <@member> [reason]` • `/ses deafen user:@member reason:reason`
Legacy prefix `f.vdeafen` kept via prefix-only shim below.
- Syntax Format: ```
f.[deafen|vdeafen]```
- Shortcut Aliases: `vdeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses deafen <user> [reason]`

**🔨 disconnect 🔨**
Disconnect a member from their voice channel.

**Usage:** `{prefix}ses disconnect <@member> [reason]` • `/ses disconnect user:@member reason:reason`
Legacy prefix `f.vdisconnect` kept via prefix-only shim below.
- Syntax Format: ```
f.[disconnect|vdisconnect]```
- Shortcut Aliases: `vdisconnect`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses disconnect <user> [reason]`

**🔨 move 🔨**
Move a member to another voice channel.

**Usage:** `{prefix}ses move <@member> <#voice-channel> [reason]` • `/ses move user:@member channel:voice reason:reason`
Legacy prefix `f.vmove` kept via prefix-only shim below.
- Syntax Format: ```
f.[move|vmove]```
- Shortcut Aliases: `vmove`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses move <user> <channel> [reason]`

**🔨 mute 🔨**
Mute a member in a voice channel.

**Usage:** `{prefix}ses mute <@member> [reason]` • `/ses mute user:@member reason:reason`
Legacy prefix `f.vmute` kept via prefix-only shim below.
- Syntax Format: ```
f.[mute|vmute]```
- Shortcut Aliases: `vmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses mute <user> [reason]`

**🔨 undeafen 🔨**
Undeafen a member in a voice channel.

**Usage:** `{prefix}ses undeafen <@member> [reason]` • `/ses undeafen user:@member reason:reason`
Legacy prefix `f.vundeafen` kept via prefix-only shim below.
- Syntax Format: ```
f.[undeafen|vundeafen]```
- Shortcut Aliases: `vundeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses undeafen <user> [reason]`

**🔨 unmute 🔨**
Unmute a member in a voice channel.

**Usage:** `{prefix}ses unmute <@member> [reason]` • `/ses unmute user:@member reason:reason`
Legacy prefix `f.vunmute` kept via prefix-only shim below.
- Syntax Format: ```
f.[unmute|vunmute]```
- Shortcut Aliases: `vunmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses unmute <user> [reason]`

**⚙️ SETUP ⚙️**
Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`
- Base Group Signature: ```json
f.setup```
- Available Subcommands: `setup sync-roles` - Syncs member roles with the database.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/setup`

**⚙️ sync-roles ⚙️**
Sync member roles with the database.

**Usage:** `{prefix}setup sync-roles` • `/setup sync-roles`
Legacy prefix `f.sync_roles` also works (prefix-only shim in [internal detail hidden]).
- Syntax Format: ```
f.sync-roles```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/setup sync-roles`

**🎮 slap 🎮**
Slap someone.

**Usage:** `{prefix}slap`
- Syntax Format: ```
f.slap```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 slowmode 🔨**
Legacy prefix alias for `/kanal slowmode` (same leaf body).
- Syntax Format: ```
f.[slowmode|yavasmod|slow]```
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social```
- Available Subcommands: `social divorce` - Ends your marriage.
`social marry` - Proposes marriage to a member.
`social rob` - Attempts to rob another member.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/social`

**💰 divorce 💰**
Ends your marriage.
- Syntax Format: ```
f.divorce```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social divorce`

**💰 marry 💰**
Proposes marriage to a member.
- Syntax Format: ```
f.marry```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social marry [kullanici]`

**💰 rob 💰**
Attempts to rob another member.
- Syntax Format: ```
f.[rob|steal]```
- Shortcut Aliases: `steal`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social rob [kullanici]`

**🔨 softban 🔨**
Legacy prefix alias for `/ban softban` (same leaf body).
- Syntax Format: ```
f.softban```
*Parameters Notation: <required_argument> | [optional_argument]*

**💡 SUGGEST 💡**
Submits a suggestion to the server (prefix) or opens the setup panel.

With text, the suggestion is submitted. Bare `/suggest` (no text) opens the
setup panel for admins (Manage Server) and shows the usage hint to members.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>` • `/suggest` (panel/usage, no text)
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

**💡 approve 💡**
Approves a suggestion.

**Usage:** `{prefix}suggest approve <id> [reason]` • `/suggest approve suggestion_id:<id> reason:<note>`
- Syntax Format: ```
f.approve```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest approve [suggestion_id] [reason]`

**💡 channel 💡**
Sets the server's suggestion channel.

**Usage:** `{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`
- Syntax Format: ```
f.channel```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest channel [channel]`

**💡 consider 💡**
Takes a suggestion under consideration.

**Usage:** `{prefix}suggest consider <id> [reason]` • `/suggest consider suggestion_id:<id> reason:<note>`
- Syntax Format: ```
f.consider```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest consider [suggestion_id] [reason]`

**💡 deny 💡**
Rejects a suggestion.

**Usage:** `{prefix}suggest deny <id> [reason]` • `/suggest deny suggestion_id:<id> reason:<note>`
- Syntax Format: ```
f.deny```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest deny [suggestion_id] [reason]`

**💡 send 💡**
Submits a new suggestion to the server.

**Usage:** `/suggest send metin:<your suggestion>` • `{prefix}suggest <your suggestion>` • `{prefix}suggest gonder <your suggestion>`
- Syntax Format: ```
f.[send|gonder]```
- Shortcut Aliases: `gonder`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest send <metin>`

**⚙️ sync ⚙️**
Syncs slash commands to this server.

**Usage:** `{prefix}sync` • `/sync`
- Syntax Format: ```
f.sync```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/sync`

**⚙️ sync_roles ⚙️**
Sync member roles with the database (legacy prefix path).

**Usage:** `{prefix}sync_roles` • `/setup sync-roles`
- Syntax Format: ```
f.[sync_roles|rol_senkronize|rolesync]```
- Shortcut Aliases: `rol_senkronize` `rolesync`
*Parameters Notation: <required_argument> | [optional_argument]*

**⚙️ takemoney ⚙️**
Remove economy balance from a user (legacy prefix path).

**Usage:** `{prefix}takemoney <@user/ID/username> <amount>` • `/owner eco-take target:<user> amount:<amount>`
- Syntax Format: ```
f.[takemoney|ecotake]```
- Shortcut Aliases: `ecotake`
*Parameters Notation: <required_argument> | [optional_argument]*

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

**🎫 add 🎫**
Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`
- Syntax Format: ```
f.add```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket add [member]`

**🎫 remove 🎫**
Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`
- Syntax Format: ```
f.remove```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket remove [member]`

**🎫 setup 🎫**
Sends the support panel to the current channel.

**Usage:** `{prefix}ticket setup` • `/ticket setup`
- Syntax Format: ```
f.setup```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket setup`

**🎮 tickle 🎮**
Tickle someone.

**Usage:** `{prefix}tickle`
- Syntax Format: ```
f.tickle```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 TIMEOUT 🔨**
Timeout group entry point.

Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
working by delegating to the timeout leaf.

**Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
- Base Group Signature: ```json
f.timeout```
- Available Subcommands: `timeout timeout` - Times a member out for the given duration
`timeout untimeout` - Removes a member's timeout

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/timeout`

**🔨 timeout 🔨**
Timeout a member for the given duration.

**Usage:** `{prefix}timeout timeout <@member> <minutes> [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
Legacy prefix `f.timeout <@member> [minutes] [reason]` also works (group callback).
- Syntax Format: ```
f.timeout```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/timeout timeout [user] [minutes] [reason]`

**🔨 untimeout 🔨**
Remove a member's timeout.

**Usage:** `{prefix}timeout untimeout <@member> [reason]` • `/timeout untimeout user:@member reason:reason`
Legacy prefix `f.untimeout` kept via prefix-only shim below.
- Syntax Format: ```
f.untimeout```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/timeout untimeout [user] [reason]`

**🎮 trivia 🎮**
Play a trivia question.

**Usage:** `{prefix}trivia`
- Syntax Format: ```
f.trivia```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/trivia`

**🧭 tur 🧭**
Button help tour for new members: pick a category, try an example.

**Usage:** `{prefix}tur` • `/tur`

Responses are visible only to you; a wrong button breaks nothing.
For the full list use `{prefix}help` or `/help`.
- Syntax Format: ```
f.[tur|yardim-panel|rehber|baslangic]```
- Shortcut Aliases: `yardim-panel` `rehber` `baslangic`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/tur`

**🔨 unban 🔨**
Legacy prefix alias for `/ban unban` (same leaf body).
- Syntax Format: ```
f.unban```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 untimeout 🔨**
Legacy prefix alias for `/timeout untimeout` (same leaf body).
- Syntax Format: ```
f.untimeout```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔧 userinfo 🔧**
View detailed information about a user.

**Usage:** `{prefix}userinfo [@user]`
- Syntax Format: ```
f.[userinfo|ui|whois]```
- Shortcut Aliases: `ui` `whois`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/userinfo [uye]`

**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).
- Syntax Format: ```
f.vdeafen```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).
- Syntax Format: ```
f.vdisconnect```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).
- Syntax Format: ```
f.vmove```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).
- Syntax Format: ```
f.vmute```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).
- Syntax Format: ```
f.vundeafen```
*Parameters Notation: <required_argument> | [optional_argument]*

**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).
- Syntax Format: ```
f.vunmute```
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 WALLET 💰**
Shows wallet and bank balance.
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

**💰 cooldowns 💰**
Shows your economy cooldowns.
- Syntax Format: ```
f.[cooldowns|cd]```
- Shortcut Aliases: `cd`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet cooldowns`

**💰 deposit 💰**
Deposits money from wallet to bank.
- Syntax Format: ```
f.[deposit|dep]```
- Shortcut Aliases: `dep`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet deposit [miktar]`

**💰 leaderboard 💰**
Lists the richest members of the server.
- Syntax Format: ```
f.[leaderboard|lb|richest]```
- Shortcut Aliases: `lb` `richest`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet leaderboard`

**💰 profile 💰**
Shows your economy profile.
- Syntax Format: ```
f.[profile|prof]```
- Shortcut Aliases: `prof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet profile [kullanici]`

**💰 withdraw 💰**
Withdraws money from bank to wallet.
- Syntax Format: ```
f.[withdraw|with]```
- Shortcut Aliases: `with`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet withdraw [miktar]`

**🔨 warn 🔨**
Warn a user and record it in the database.

**Usage:** `{prefix}warn <@member> [reason]` • `/warn user:@member reason:reason`
- Syntax Format: ```
f.warn```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/warn <user> [reason]`

**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- Syntax Format: ```
f.[warns|warnlist]```
- Shortcut Aliases: `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*

**🎮 wave 🎮**
Wave at someone.

**Usage:** `{prefix}wave`
- Syntax Format: ```
f.wave```
*Parameters Notation: <required_argument> | [optional_argument]*

**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`
- Syntax Format: ```
f.whitelistpanel```
*Parameters Notation: <required_argument> | [optional_argument]*

**💰 work 💰**
Earns money by working.
- Syntax Format: ```
f.work```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/work`

**🎮 yeet 🎮**
Yeet someone.

**Usage:** `{prefix}yeet`
- Syntax Format: ```
f.yeet```
*Parameters Notation: <required_argument> | [optional_argument]*

**🛡️ YETKI 🛡️**
Permission group entry point: list the sub-commands.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases.
- Base Group Signature: ```json
f.[yetki|permission]```
- Available Subcommands: `yetki komut-ac` - Re-enables a disabled command server-wide.
`yetki komut-kapat` - Disables a command server-wide.
`yetki liste` - Lists the server's moderation action history
`yetki panel-ekle` - Grants web panel access to a role or member.
`yetki panel-liste` - Lists people and roles with web panel access.
`yetki panel-sil` - Removes a role or member's web panel access.
`yetki rol-ekle` - Grants a role permission to use a command.
`yetki rol-kaldir` - Removes a role's permission for a command.

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/yetki`

**🛡️ komut-ac 🛡️**
Re-enable a command server-wide.

**Usage:** `{prefix}command-enable <komut>` • `/yetki komut-ac komut_adi:<komut>`
Legacy prefix `f.komut-ac` kept as alias (top-level shim below).
- Syntax Format: ```
f.[komut-ac|command-enable]```
- Shortcut Aliases: `command-enable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki komut-ac <komut_adi>`

**🛡️ komut-kapat 🛡️**
Disable a command server-wide.

**Usage:** `{prefix}command-disable <komut>` • `/yetki komut-kapat komut_adi:<komut>`
Legacy prefix `f.komut-kapat` kept as alias (top-level shim below).
- Syntax Format: ```
f.[komut-kapat|command-disable]```
- Shortcut Aliases: `command-disable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki komut-kapat <komut_adi>`

**🛡️ liste 🛡️**
List this server's custom command permissions.

**Usage:** `{prefix}permission list` • `/yetki liste`
Legacy prefix `f.yetki listele` kept as alias.
- Syntax Format: ```
f.[liste|list|listele]```
- Shortcut Aliases: `list` `listele`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki liste`

**🛡️ panel-ekle 🛡️**
Grant a role/member web-panel access.

**Usage:** `{prefix}panel-permission add <hedef> <read|write>` • `/yetki panel-ekle hedef:<hedef> seviye:<seviye>`
- Syntax Format: ```
f.panel-ekle```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-ekle <hedef> <seviye>`

**🛡️ panel-liste 🛡️**
List web-panel permission holders.

**Usage:** `{prefix}panel-permission list` • `/yetki panel-liste`
- Syntax Format: ```
f.panel-liste```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-liste`

**🛡️ panel-sil 🛡️**
Remove a role/member's web-panel access.

**Usage:** `{prefix}panel-permission remove <hedef>` • `/yetki panel-sil hedef:<hedef>`
- Syntax Format: ```
f.panel-sil```
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-sil <hedef>`

**🛡️ rol-ekle 🛡️**
Grant a role permission to use a command.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy prefix `f.yetki ekle ...` kept as alias.
- Syntax Format: ```
f.[rol-ekle|add|ekle]```
- Shortcut Aliases: `add` `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki rol-ekle <komut_adi> <rol>`

**🛡️ rol-kaldir 🛡️**
Remove a role's permission for a command.

**Usage:** `{prefix}permission remove <komut> <@rol>` • `/yetki rol-kaldir komut_adi:<komut> rol:<rol>`
Legacy prefix `f.yetki kaldir ...` kept as alias.
- Syntax Format: ```
f.[rol-kaldir|remove|kaldir]```
- Shortcut Aliases: `remove` `kaldir`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki rol-kaldir <komut_adi> <rol>`

### Slash groups (prefix counterpart may use another name)
- `/bot` — Bot info: about the bot and listing its owners
- `/bot about` — Shows the bot's version, latency and system usage info.
- `/bot owners` — Lists the bot owners.
- `/etkilesim` — Social interaction actions: slap, hug, dance and more
- `/etkilesim bite [uye]` — Jokingly bites a member
- `/etkilesim blush [uye]` — Blushes (optionally because of a member)
- `/etkilesim boop [uye]` — Jokingly boops a member's nose
- `/etkilesim cry [uye]` — Cries (optionally because of a member)
- `/etkilesim cuddle [uye]` — Cuddles with a member
- `/etkilesim dance [uye]` — Dances (optionally with a member)
- `/etkilesim highfive [uye]` — High-fives a member
- `/etkilesim hug [uye]` — Hugs a member
- `/etkilesim kiss [uye]` — Kisses a member
- `/etkilesim laugh [uye]` — Laughs (optionally at a member)
- `/etkilesim lick [uye]` — Jokingly licks a member
- `/etkilesim pat [uye]` — Pats a member's head
- `/etkilesim poke [uye]` — Jokingly pokes a member
- `/etkilesim punch [uye]` — Jokingly punches a member
- `/etkilesim slap [uye] [sebep]` — Jokingly slaps a member
- `/etkilesim tickle [uye]` — Jokingly tickles a member
- `/etkilesim wave [uye]` — Waves at a member
- `/etkilesim yeet [uye]` — Jokingly yeets a member into space
- `/oda-kurulum` — Özel ses odası sistemini kurar.
- `/olcu` — Joke meter commands: gay, autism, IQ and love rate
- `/olcu howaustic [uye]` — Jokingly measures a person's autism rate
- `/olcu howgay [uye]` — Jokingly measures a person's gay rate
- `/olcu iq [uye]` — Jokingly measures a person's IQ daily
- `/olcu love <uye> [uye2]` — Measures the love between two people
- `/profil` — Profile images: avatar and banner
- `/profil avatar [uye]` — Shows a user's avatar.
- `/profil banner [uye]` — Shows a user's profile banner image.
- `/rastgele` — Random content commands: joke, interesting fact and mock text
- `/rastgele fact` — Sends a random interesting fact
- `/rastgele joke` — Fetches a random joke
- `/rastgele mock <mesaj>` — Turns your text into mocking alternating case


## 4. Panel entries

### Moderation panel entry
**🛡️ Moderator Control Panel**
Please choose the action you want from the buttons below. Destructive actions go through a confirmation step.
- Member Actions: Kick • Ban • Softban • Mute/Unmute • Unban
- Channel Actions: Purge • Nuke • Lock/Unlock • Slowmode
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
- [internal detail hidden]: ⬜ Not installed
- Forum Systems: ⬜ Not installed
- Giveaway System: ⬜ Not installed
- Dil / Language: ✅ Installed
**Controls:**
- 🛠️ Select a System...
  - 📝 Log System — Log channels and toggle settings
  - 🎫 Ticket System — Support ticket system settings
  - 🎙️ Private Voice Rooms — User voice room creation system
  - 📈 Level System — XP and role reward system
  - 📋 Application System — Form and staff application system
  - 💡 Suggestion System — Suggestion intake and voting system
  - 🛡️ [internal detail hidden] — Profanity, spam and link filters
  - 💬 Forum Systems — Server forum setup
  - 🎉 Giveaway System — Giveaway manager settings
  - 🌐 Dil / Language — Sunucu varsayılan dili / Server default language
  - 👋 Welcome — New member welcome text and channel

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
Click the **Send Ticket Menu** button to send the panel where users can open support requests to this channel.

Configure the category, staff roles, and log channel from this panel or via the **Web Dashboard**.
- Setup Panel: `/ticket` • `f.ticket`
- Send Support Panel: `/ticket setup` • `f.ticket setup`
- Add / Remove Member: `/ticket add|remove`
*Kumiho • Support & Communication*
**Controls:**
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
- 📩 Destek Paneli Gönder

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
To use this command you need the following permission(s): `Kick Members`.
This permission usually belongs to a role — if you think you should have it, ask a server administrator.
Type `f.help kick` for correct usage.
**Controls:**
- ❓ Help

### When a special role is required
**❌ Permission denied**
You do not have the special role assigned via the Web Panel required to use this command.
Type `f.help kick` for correct usage.
**Controls:**
- ❓ Help

### When used too often (cooldown)
**⏳ Please wait a moment**
You need to wait ****37 seconds**** before using this command again.
Type `f.help kick` for correct usage.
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
**🌐 Dilin / Your language**
Şu an: **English** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**

Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours.
**Controls:**
- Türkçe
- English ✅ [disabled]
- Sıfırla / Reset

### Personal language panel (admin view)
**🌐 Dilin / Your language**
Şu an: **English** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**

Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours.
**Controls:**
- Türkçe
- English ✅ [disabled]
- Sıfırla / Reset
- Sunucu: Türkçe
- Sunucu: English ✅ [disabled]

After the choice, the tour opens in the selected language (see section 2).
