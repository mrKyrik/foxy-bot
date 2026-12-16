# User surface snapshot

This file contains everything a first-time user of the bot would see: the help menu, the step-by-step tour, every command, panel entries, sample error messages, and the language selection flow. Example server: channels #genel, #duyurular, #mod-log; roles Kurucu, Moderatör, Üye. Example bot user name: Kumiho. The pages below were rendered from the server founder's point of view; the command list includes every command a user can see.

## 1. Help menu

### Landing panel and menu controls
**❓ Interactive Help Center ❓**
Welcome! Use the selection box menu below to seamlessly flip through available toolsets and modules.

**Quick Navigation:**
Skip this menu entirely at any time using explicitly: `f.help [command]`

Commands work three ways: `f.tur`, `/tur`, or `@Kumiho tur`.
**Controls:**
- Select a category to view commands...
  - ⚙️ Management & Settings — 19 commands in Management & Settings.
  - 🔨 Moderation — 33 commands in Moderation.
  - 🛡️ Permissions — 5 commands in Permissions.
  - 📊 General Tools — 17 commands in General Tools.
  - 💰 Growth & Economy — 18 commands in Growth & Economy.
  - 🔀 Automation & Flows — 1 commands in Automation & Flows.
  - 📝 Applications & Forms — 5 commands in Applications & Forms.
  - 🎮 Fun & Tools — 39 commands in Fun & Tools.
  - 🎙️ Private Voice Rooms — 1 commands in Private Voice Rooms.
  - 🎫 Support & Contact — 1 commands in Support & Contact.
  - 📜 General — 1 commands in General.
- ⬅️ Prev [disabled]
- Page 1/1 [disabled]
- ➡️ Next [disabled]
- 🤖 Add to your server (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
- 🌐 Open Web Panel (https://admin-foxy.duckdns.org)
### Category pages
#### Management & Settings — Page 1
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.[botban|banbot] [target]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot] [target]`: Removes a user's bot ban (legacy prefix path).
- `f.db `: Shows the database & dashboard log switches.
- `f.dblog [event_type] [user] [limit=10]`: Lists recent db_event_logs records.
- `f.[ecoban|economyban] [target]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban] [target]`: Removes a user's economy ban (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Management & Settings — Page 2
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.forum `: Creates and manages forum channels
- `f.[forum_create|forum_olustur|forumkur|createforum] <isim>`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli] `: Opens the forum delete panel: pick a channel, confirm by name, delete.
- `f.[givemoney|ecogive|mint] [target] [amount]`: Adds economy balance to a user (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Management & Settings — Page 3
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.[language|dil] `: Open the language panel (ephemeral).
- `f.log `: Opens the log system setup panel. Channels & switches are also in the web panel.
- `f.owner `: Bot owner admin commands (economy balance, bans).
- `f.setup `: Opens the server setup and management panel. Many settings are also in the web panel.
- `f.sync `: Syncs slash commands to this server.
- `f.[sync_roles|rol_senkronize|rolesync] `: Syncs user roles with the database (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Management & Settings — Page 4
**⚙️ Management & Settings ⚙️**
**Management & Settings commands.**

**Command List:**
- `f.[takemoney|ecotake] [target] [amount]`: Removes economy balance from a user (legacy prefix path).
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 1
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.anti-nuke `: Anti-nuke panic lock: automatic lock on dangerous-action bursts, plus status and thresholds.
- `f.automod `: Manages the auto-moderation filters.
- `f.ban [user] [reason]`: Permanently ban a member from the server
- `f.clearwarn <warn_id>`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel <channel_name>`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel <channel>`: Legacy prefix alias for `/kanal sil` (same leaf body).
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 2
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.joingate `: Checks new members at join: account age, avatar, name patterns and join spikes.
- `f.kanal `: Manages channel commands (create, delete, nuke, slowmode)
- `f.kayit `: Manages record commands (list, warnings, delete-warning)
- `f.kick [user] [reason]`: Kick a member from the server
- `f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel] `: Opens the button moderator control panel
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 3
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.nuke [channel]`: Resets a channel by cloning it and deleting the old one
- `f.panic-lock `: Immediately panic-locks this server (owner only).
- `f.panic-unlock `: Releases the panic lock (owner only).
- `f.purge [amount]`: Bulk-deletes the given number of messages from the channel
- `f.restore `: Recreates deleted roles, categories and channels from the snapshot (owner only).
- `f.ses `: Manages voice channel commands (mute, deafen, move, etc.)
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 4
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.[slowmode|yavasmod|slow] [seconds=0] [channel]`: Sets the channel slowmode delay
- `f.snapshot `: Stores a recovery image of this server's structure (owner only).
- `f.softban [user] [days=7] [reason]`: Bans a member, deletes their recent messages, then instantly unbans
- `f.timeout [user] [minutes] [reason]`: Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- `f.unban <user_id> [reason]`: Removes a banned user's server ban
- `f.untimeout [user] [reason]`: Removes a member's timeout
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 5
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.vdeafen <user> [reason]`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect <user> [reason]`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove <user> <channel> [reason]`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute <user> [reason]`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen <user> [reason]`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute <user> [reason]`: Legacy prefix alias for `/ses unmute` (same leaf body).
*Use f.help [command] for precise argument rules.*
#### Moderation — Page 6
**🔨 Moderation 🔨**
**Moderation commands.**

**Command List:**
- `f.warn <user> [reason]`: Warns a member and records it in the database
- `f.[warns|warnlist] [user]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- `f.whitelistpanel `: Manages whitelist domains from a panel (button/modal/select).
*Use f.help [command] for precise argument rules.*
#### Permissions — Page 1
**🛡️ Permissions 🛡️**
**Permissions commands.**

**Command List:**
- `f.[category-permissions|kategori-izinleri] `: Syncs a category's permission overwrites to its channels / sets a role's visibility.
- `f.[command-disable|komut-kapat] <komut_adi>`: Disables a command server-wide. (prefix)
- `f.[command-enable|komut-ac] <komut_adi>`: Re-enables a disabled command server-wide. (prefix)
- `f.[panel-permission|panel-yetki] `: Manages web panel access permissions (prefix).
- `f.[yetki|permission] `: Manages command and panel permissions.
*Use f.help [command] for precise argument rules.*
#### General Tools — Page 1
**📊 General Tools 📊**
**General Tools commands.**

**Command List:**
- `f.[about|botinfo|stats] `: Shows the bot's version, latency and system usage info.
- `f.analytics `: Community analytics and activity roles.
- `f.[avatar|pfp|profile picture] [member]`: Shows a user's avatar.
- `f.banner [member]`: Shows a user's profile banner image.
- `f.[giveaway|gway|cekilis] `: Starts and manages giveaways.
- `f.[giveawaypanel|cekilispanel] `: Opens the giveaway start panel.
*Use f.help [command] for precise argument rules.*
#### General Tools — Page 2
**📊 General Tools 📊**
**General Tools commands.**

**Command List:**
- `f.[oneripanel|suggestpanel] `: Opens a panel to list pending suggestions in a select menu and approve, reject or consider them.
- `f.owners `: Lists the bot owners.
- `f.ozelkomut `: Defines static reply triggers (prefix-only, never slash commands); manage them with ekle, sil and liste. Variables: {user} (member mention), {username} (display name), {server} (server name), {channel} (channel mention), {args} (what is typed after the trigger). Unknown placeholders stay literal.
- `f.panel `: Shows the web panel (dashboard) address.
- `f.ping `: Measures the bot's response latency.
- `f.[poll|anket] [text]`: Button-voting poll: question | option1 | option2 (optional leading duration).
*Use f.help [command] for precise argument rules.*
#### General Tools — Page 3
**📊 General Tools 📊**
**General Tools commands.**

**Command List:**
- `f.starboard `: Starboard settings (Manage Server).
- `f.[suggest|oneri] [text]`: Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.
- `f.[tur|yardim-panel|rehber|baslangic] `: Opens the button help tour for new members.
- `f.[userinfo|ui|whois] [member]`: Shows detailed information about a user.
- `f.voiceroles `: Voice-linked roles: map a static voice channel to a role; members receive it while inside.
*Use f.help [command] for precise argument rules.*
#### Growth & Economy — Page 1
**💰 Growth & Economy 💰**
**Growth & Economy commands.**

**Command List:**
- `f.[carpanpanel|multiplierpanel|carpan_panel] `: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.daily `: Claims your daily reward.
- `f.earn `: Commands to earn coins with small jobs and gathering.
- `f.[econpanel|marketpanel|pazar] `: Opens the button economy panel (buy/sell items).
- `f.farm `: Manages your virtual farm.
- `f.gamble `: Plays heads-or-tails with a bet.
*Use f.help [command] for precise argument rules.*
#### Growth & Economy — Page 2
**💰 Growth & Economy 💰**
**Growth & Economy commands.**

**Command List:**
- `f.[inventory|inv] [kullanici]`: Shows your inventory.
- `f.invite `: Shows the invite leaderboard and your invite count.
- `f.leaderboard `: Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- `f.level `: Open the setup panel for admins; the member rank panel for regular members.
- `f.[market|shop|store] `: Lists the items in the economy shop.
- `f.[pay|give] [kullanici] [miktar]`: Sends money to another member.
*Use f.help [command] for precise argument rules.*
#### Growth & Economy — Page 3
**💰 Growth & Economy 💰**
**Growth & Economy commands.**

**Command List:**
- `f.perk `: Manages your purchased economy perks.
- `f.rank [member]`: Shows a member's level card.
- `f.rep [member]`: Reputation: give +rep to helpful members.
- `f.social `: Social economy commands: robbery and marriage.
- `f.[wallet|balance|bal] [kullanici]`: Shows your wallet and bank balance.
- `f.work `: Earns money by working.
*Use f.help [command] for precise argument rules.*
#### Automation & Flows — Page 1
**🔀 Automation & Flows 🔀**
**Automation & Flows commands.**

**Command List:**
- `f.[akıs|akis|akış|flow|flows] [rest]`: Logic flows: event -> condition -> action automations. Template variables for send_message text: {user} {user.id} {user.name} {server.name} (every event); {channel} (level_up, voice_join, voice_leave); {role} (only this rule's configured grant/revoke role); {level} (level_up only); {duration} (voice_leave only, minutes). Unprovided variables render empty; message sends never ping @everyone/@here or any role/user. Phase-3: the message_created event and content_exact=, content_prefix=, content_contains=, content_word= conditions (bot-owner switch FLOW_CONTENT_TRIGGERS_ENABLED); chaining via FLOW_CHAINING_ENABLED, invoke via FLOW_INVOKE_ENABLED. actor_is=<user> fires only for that user (max 3 per rule). Boolean conditions (canonical): group alternatives between group=any and group=end, and negate one condition with not_<key>= (NOT example: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hi`); OR example: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Accepted aliases only: any_of=<condition>;<condition> (alias or=), !<key>=, lacks_role= (prefer not_has_role=). min_level= (level_at_least) is a crossing test, not a state predicate: it fires only when a member reaches the threshold (9->10 for min_level=10), not whenever already at or above it. Burst/voice-time: msg_burst=<count>[/<window>] e.g. msg_burst=20/3m (defaults count=20 window=180s; needs FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<minutes> (voice_leave only; needs FLOW_VOICE_TIME_CONDITIONS_ENABLED).
*Use f.help [command] for precise argument rules.*
#### Applications & Forms — Page 1
**📝 Applications & Forms 📝**
**Applications & Forms commands.**

**Command List:**
- `f.[form|basvuru|app] `: Opens the form system setup panel.
- `f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`: Creates a new custom form (prefix shortcut)
- `f.[form_delete|form_sil] <form_id>`: Deletes a form from the database (prefix shortcut)
- `f.[form_send_message|form_mesaji_gonder] <form_id>`: Posts the form trigger message to the channel (prefix shortcut)
- `f.[formpanel|form_panel] `: Opens the form deletion panel (pick via Select, no ID typing).
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 1
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.8ball [question]`: Ask the magic 8ball a question.
- `f.bite [member]`: Bite someone.
- `f.blush [member]`: Blush.
- `f.boop [member]`: Boop someone.
- `f.[cat|meow] `: Get a random cat picture.
- `f.[choose|choice] [choices]`: Let the bot choose between options.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 2
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.[coinflip|cf] `: Flip a coin.
- `f.cry [member]`: Cry.
- `f.cuddle [member]`: Cuddle with someone.
- `f.dance [member]`: Dance.
- `f.[dog|woof] `: Get a random dog picture.
- `f.fact `: Get a random interesting fact.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 3
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.[funpanel|eglencepanel] `: Opens the fun panel: action+member select, 8-ball and dice modals.
- `f.highfive [member]`: High-five someone.
- `f.[howaustic|howautistic] [user]`: Measure how autistic someone is.
- `f.howgay [user]`: Measure how gay someone is.
- `f.hug [member]`: Hug someone.
- `f.iq [member]`: Measure someone's IQ.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 4
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.joke `: Get a random joke.
- `f.kiss [member]`: Kiss someone.
- `f.laugh [member]`: Laugh.
- `f.lick [member]`: Lick someone.
- `f.love [user] [user2]`: Measures the love between two users.
- `f.meme `: Get a random meme from Reddit.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 5
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.mock [message]`: Mock a user's message.
- `f.nsfw `: Groups the 18+ content commands; all return a joke response
- `f.pat [member]`: Pat someone.
- `f.poke [member]`: Poke someone.
- `f.punch [member]`: Punch someone.
- `f.quote [link]`: Turns a replied-to message into an elegant quote card.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 6
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.[rage|ragebait|rb] [member] [amount=5]`: Gives ragebait points to a user.
- `f.[roll|dice] [sides=6]`: Roll a dice.
- `f.rps [choice]`: Play Rock Paper Scissors.
- `f.say [target] [message]`: Make the bot say something.
- `f.slap [member] [reason]`: Slap someone.
- `f.tickle [member]`: Tickle someone.
*Use f.help [command] for precise argument rules.*
#### Fun & Tools — Page 7
**🎮 Fun & Tools 🎮**
**Fun & Tools commands.**

**Command List:**
- `f.trivia `: Play a trivia question.
- `f.wave [member]`: Wave at someone.
- `f.yeet [member]`: Yeet someone.
*Use f.help [command] for precise argument rules.*
#### Private Voice Rooms — Page 1
**🎙️ Private Voice Rooms 🎙️**
**Private Voice Rooms commands.**

**Command List:**
- `f.[room-setup|oda|oda-kurulum] `: Set up the private voice room system.
*Use f.help [command] for precise argument rules.*
#### Support & Contact — Page 1
**🎫 Support & Contact 🎫**
**Support & Contact commands.**

**Command List:**
- `f.[ticket|bilet] `: Opens the support ticket setup panel.
*Use f.help [command] for precise argument rules.*
#### General — Page 1
**📜 General 📜**
**General commands.**

**Command List:**
- `f.[help|h] [command]`: Opens the help panel.
*Use f.help [command] for precise argument rules.*
### Category detail pages
**📊 General Tools 📊**
*No category description specified.*
- `f.analytics `: Community analytics and activity roles.

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.anti-nuke `: Anti-nuke panic lock: automatic lock on dangerous-action bursts, plus status and thresholds.
- `f.panic-lock `: Immediately panic-locks this server (owner only).
- `f.panic-unlock `: Releases the panic lock (owner only).


**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.automod `: Manages the auto-moderation filters.
- `f.whitelistpanel `: Manages whitelist domains from a panel (button/modal/select).

**⌨️ General Tools ⌨️**
*No category description specified.*
- `f.ozelkomut `: Defines static reply triggers (prefix-only, never slash commands); manage them with ekle, sil and liste. Variables: {user} (member mention), {username} (display name), {server} (server name), {channel} (channel mention), {args} (what is typed after the trigger). Unknown placeholders stay literal.

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.db `: Shows the database & dashboard log switches.
- `f.dblog [event_type] [user] [limit=10]`: Lists recent db_event_logs records.

**💰 Growth & Economy 💰**
**Persistent economy game: wallet, bank, inventory, gambling, farm and perks.**
- `f.daily `: Claims your daily reward.
- `f.earn `: Commands to earn coins with small jobs and gathering.
- `f.[econpanel|marketpanel|pazar] `: Opens the button economy panel (buy/sell items).
- `f.farm `: Manages your virtual farm.
- `f.gamble `: Plays heads-or-tails with a bet.
- `f.[inventory|inv] [kullanici]`: Shows your inventory.
- `f.[market|shop|store] `: Lists the items in the economy shop.
- `f.[pay|give] [kullanici] [miktar]`: Sends money to another member.
- `f.perk `: Manages your purchased economy perks.
- `f.social `: Social economy commands: robbery and marriage.
- `f.[wallet|balance|bal] [kullanici]`: Shows your wallet and bank balance.
- `f.work `: Earns money by working.

**🔀 Automation & Flows 🔀**
**Logic flows: rule management commands and the live executor.**
- `f.[akıs|akis|akış|flow|flows] [rest]`: Logic flows: event -> condition -> action automations. Template variables for send_message text: {user} {user.id} {user.name} {server.name} (every event); {channel} (level_up, voice_join, voice_leave); {role} (only this rule's configured grant/revoke role); {level} (level_up only); {duration} (voice_leave only, minutes). Unprovided variables render empty; message sends never ping @everyone/@here or any role/user. Phase-3: the message_created event and content_exact=, content_prefix=, content_contains=, content_word= conditions (bot-owner switch FLOW_CONTENT_TRIGGERS_ENABLED); chaining via FLOW_CHAINING_ENABLED, invoke via FLOW_INVOKE_ENABLED. actor_is=<user> fires only for that user (max 3 per rule). Boolean conditions (canonical): group alternatives between group=any and group=end, and negate one condition with not_<key>= (NOT example: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hi`); OR example: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Accepted aliases only: any_of=<condition>;<condition> (alias or=), !<key>=, lacks_role= (prefer not_has_role=). min_level= (level_at_least) is a crossing test, not a state predicate: it fires only when a member reaches the threshold (9->10 for min_level=10), not whenever already at or above it. Burst/voice-time: msg_burst=<count>[/<window>] e.g. msg_burst=20/3m (defaults count=20 window=180s; needs FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<minutes> (voice_leave only; needs FLOW_VOICE_TIME_CONDITIONS_ENABLED).

**📝 Applications & Forms 📝**
*No category description specified.*
- `f.[form|basvuru|app] `: Opens the form system setup panel.
- `f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`: Creates a new custom form (prefix shortcut)
- `f.[form_delete|form_sil] <form_id>`: Deletes a form from the database (prefix shortcut)
- `f.[form_send_message|form_mesaji_gonder] <form_id>`: Posts the form trigger message to the channel (prefix shortcut)
- `f.[formpanel|form_panel] `: Opens the form deletion panel (pick via Select, no ID typing).

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.forum `: Creates and manages forum channels
- `f.[forum_create|forum_olustur|forumkur|createforum] <isim>`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli] `: Opens the forum delete panel: pick a channel, confirm by name, delete.

**🎮 Fun & Tools 🎮**
*No category description specified.*
- `f.8ball [question]`: Ask the magic 8ball a question.
- `f.bite [member]`: Bite someone.
- `f.blush [member]`: Blush.
- `f.boop [member]`: Boop someone.
- `f.[cat|meow] `: Get a random cat picture.
- `f.[choose|choice] [choices]`: Let the bot choose between options.
- `f.[coinflip|cf] `: Flip a coin.
- `f.cry [member]`: Cry.
- `f.cuddle [member]`: Cuddle with someone.
- `f.dance [member]`: Dance.
- `f.[dog|woof] `: Get a random dog picture.
- `f.fact `: Get a random interesting fact.
- `f.[funpanel|eglencepanel] `: Opens the fun panel: action+member select, 8-ball and dice modals.
- `f.highfive [member]`: High-five someone.
- `f.[howaustic|howautistic] [user]`: Measure how autistic someone is.
- `f.howgay [user]`: Measure how gay someone is.
- `f.hug [member]`: Hug someone.
- `f.iq [member]`: Measure someone's IQ.
- `f.joke `: Get a random joke.
- `f.kiss [member]`: Kiss someone.
- `f.laugh [member]`: Laugh.
- `f.lick [member]`: Lick someone.
- `f.love [user] [user2]`: Measures the love between two users.
- `f.meme `: Get a random meme from Reddit.
- `f.mock [message]`: Mock a user's message.
- `f.pat [member]`: Pat someone.
- `f.poke [member]`: Poke someone.
- `f.punch [member]`: Punch someone.
- `f.quote [link]`: Turns a replied-to message into an elegant quote card.
- `f.[rage|ragebait|rb] [member] [amount=5]`: Gives ragebait points to a user.
- `f.[roll|dice] [sides=6]`: Roll a dice.
- `f.rps [choice]`: Play Rock Paper Scissors.
- `f.say [target] [message]`: Make the bot say something.
- `f.slap [member] [reason]`: Slap someone.
- `f.tickle [member]`: Tickle someone.
- `f.trivia `: Play a trivia question.
- `f.wave [member]`: Wave at someone.
- `f.yeet [member]`: Yeet someone.

**🎉 General Tools 🎉**
*No category description specified.*
- `f.[giveaway|gway|cekilis] `: Starts and manages giveaways.
- `f.[giveawaypanel|cekilispanel] `: Opens the giveaway start panel.


**⭐ Growth & Economy ⭐**
**Invite leaderboard and invite achievement role rewards.**
- `f.invite `: Shows the invite leaderboard and your invite count.

**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.joingate `: Checks new members at join: account age, avatar, name patterns and join spikes.

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[language|dil] `: Open the language panel (ephemeral).

**⭐ Growth & Economy ⭐**
*No category description specified.*
- `f.[carpanpanel|multiplierpanel|carpan_panel] `: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard `: Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- `f.level `: Open the setup panel for admins; the member rank panel for regular members.
- `f.rank [member]`: Shows a member's level card.



**🔨 Moderation 🔨**
**Server moderation commands. Every action is logged to the database.**
- `f.ban [user] [reason]`: Permanently ban a member from the server
- `f.clearwarn <warn_id>`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel <channel_name>`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel <channel>`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal `: Manages channel commands (create, delete, nuke, slowmode)
- `f.kayit `: Manages record commands (list, warnings, delete-warning)
- `f.kick [user] [reason]`: Kick a member from the server
- `f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel] `: Opens the button moderator control panel
- `f.nuke [channel]`: Resets a channel by cloning it and deleting the old one
- `f.purge [amount]`: Bulk-deletes the given number of messages from the channel
- `f.ses `: Manages voice channel commands (mute, deafen, move, etc.)
- `f.[slowmode|yavasmod|slow] [seconds=0] [channel]`: Sets the channel slowmode delay
- `f.softban [user] [days=7] [reason]`: Bans a member, deletes their recent messages, then instantly unbans
- `f.timeout [user] [minutes] [reason]`: Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- `f.unban <user_id> [reason]`: Removes a banned user's server ban
- `f.untimeout [user] [reason]`: Removes a member's timeout
- `f.vdeafen <user> [reason]`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect <user> [reason]`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove <user> <channel> [reason]`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute <user> [reason]`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen <user> [reason]`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute <user> [reason]`: Legacy prefix alias for `/ses unmute` (same leaf body).
- `f.warn <user> [reason]`: Warns a member and records it in the database
- `f.[warns|warnlist] [user]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).


**🔞 Fun & Tools 🔞**
*No category description specified.*
- `f.nsfw `: Groups the 18+ content commands; all return a joke response


**🧭 General Tools 🧭**
**Button help tour (f.tur / /tur).**
- `f.panel `: Shows the web panel (dashboard) address.
- `f.[tur|yardim-panel|rehber|baslangic] `: Opens the button help tour for new members.


**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[botban|banbot] [target]`: Bans a user from using the bot (legacy prefix path).
- `f.[botunban|unbanbot] [target]`: Removes a user's bot ban (legacy prefix path).
- `f.[ecoban|economyban] [target]`: Bans a user from the economy system (legacy prefix path).
- `f.[ecounban|economyunban] [target]`: Removes a user's economy ban (legacy prefix path).
- `f.[givemoney|ecogive|mint] [target] [amount]`: Adds economy balance to a user (legacy prefix path).
- `f.owner `: Bot owner admin commands (economy balance, bans).
- `f.sync `: Syncs slash commands to this server.
- `f.[takemoney|ecotake] [target] [amount]`: Removes economy balance from a user (legacy prefix path).

**🛡️ Permissions 🛡️**
*No category description specified.*
- `f.[category-permissions|kategori-izinleri] `: Syncs a category's permission overwrites to its channels / sets a role's visibility.
- `f.[command-disable|komut-kapat] <komut_adi>`: Disables a command server-wide. (prefix)
- `f.[command-enable|komut-ac] <komut_adi>`: Re-enables a disabled command server-wide. (prefix)
- `f.[panel-permission|panel-yetki] `: Manages web panel access permissions (prefix).
- `f.[yetki|permission] `: Manages command and panel permissions.

**📊 General Tools 📊**
*No category description specified.*
- `f.[poll|anket] [text]`: Button-voting poll: question | option1 | option2 (optional leading duration).

**🎙️ Private Voice Rooms 🎙️**
*No category description specified.*
- `f.[room-setup|oda|oda-kurulum] `: Set up the private voice room system.

**🏅 Growth & Economy 🏅**
*No category description specified.*
- `f.rep [member]`: Reputation: give +rep to helpful members.


**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.[sync_roles|rol_senkronize|rolesync] `: Syncs user roles with the database (legacy prefix path).


**🛡️ Moderation 🛡️**
*No category description specified.*
- `f.restore `: Recreates deleted roles, categories and channels from the snapshot (owner only).
- `f.snapshot `: Stores a recovery image of this server's structure (owner only).

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.log `: Opens the log system setup panel. Channels & switches are also in the web panel.

**⚙️ Management & Settings ⚙️**
*No category description specified.*
- `f.setup `: Opens the server setup and management panel. Many settings are also in the web panel.

**⭐ General Tools ⭐**
*No category description specified.*
- `f.starboard `: Starboard settings (Manage Server).

**💡 General Tools 💡**
*No category description specified.*
- `f.[oneripanel|suggestpanel] `: Opens a panel to list pending suggestions in a select menu and approve, reject or consider them.
- `f.[suggest|oneri] [text]`: Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.

**🎫 Support & Contact 🎫**
*No category description specified.*
- `f.[ticket|bilet] `: Opens the support ticket setup panel.

**🔧 General Tools 🔧**
*No category description specified.*
- `f.[about|botinfo|stats] `: Shows the bot's version, latency and system usage info.
- `f.[avatar|pfp|profile picture] [member]`: Shows a user's avatar.
- `f.banner [member]`: Shows a user's profile banner image.
- `f.owners `: Lists the bot owners.
- `f.ping `: Measures the bot's response latency.
- `f.[userinfo|ui|whois] [member]`: Shows detailed information about a user.


**🎧 General Tools 🎧**
*No category description specified.*
- `f.voiceroles `: Voice-linked roles: map a static voice channel to a role; members receive it while inside.

### Group pages
#### `f.akıs`
**🔀 AKIS 🔀**
Logic flows: event -> condition -> action automations. Template variables for send_message text: {user} {user.id} {user.name} {server.name} (every event); {channel} (level_up, voice_join, voice_leave); {role} (only this rule's configured grant/revoke role); {level} (level_up only); {duration} (voice_leave only, minutes). Unprovided variables render empty; message sends never ping @everyone/@here or any role/user. Phase-3: the message_created event and content_exact=, content_prefix=, content_contains=, content_word= conditions (bot-owner switch FLOW_CONTENT_TRIGGERS_ENABLED); chaining via FLOW_CHAINING_ENABLED, invoke via FLOW_INVOKE_ENABLED. actor_is=<user> fires only for that user (max 3 per rule). Boolean conditions (canonical): group alternatives between group=any and group=end, and negate one condition with not_<key>= (NOT example: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hi`); OR example: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Accepted aliases only: any_of=<condition>;<condition> (alias or=), !<key>=, lacks_role= (prefer not_has_role=). min_level= (level_at_least) is a crossing test, not a state predicate: it fires only when a member reaches the threshold (9->10 for min_level=10), not whenever already at or above it. Burst/voice-time: msg_burst=<count>[/<window>] e.g. msg_burst=20/3m (defaults count=20 window=180s; needs FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<minutes> (voice_leave only; needs FLOW_VOICE_TIME_CONDITIONS_ENABLED).
- Base Group Signature: ```json
f.[akıs|akis|akış|flow|flows] [rest]```
- Available Subcommands: `akıs disable` - Disable a flow rule (preserved, never fires).
`akıs ekle` - Create a draft rule: f.akıs ekle <name> | on=... | action=...
`akıs enable` - Enable a tested rule (snapshot ceiling + graph re-check).
`akıs invoke` - Per-guild invoke_command grants: grant / list / revoke.
`akıs istatistik` - Show per-rule counters: f.akıs istatistik [rule].
`akıs liste` - List this guild's flow rules.
`akıs sil` - Delete a flow rule by name.
`akıs son` - Show recent flow runs: f.akıs son [N] [rule].
`akıs templates` - List the preset templates usable via ``ekle ... from=...``.
`akıs test` - Dry-run a rule with a synthetic event (no Discord change).

- Shortcut Aliases: `akis` `akış` `flow` `flows`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.analytics`
**📊 ANALYTICS 📊**
Show the busiest channels. Usage: `{prefix}analytics`
- Base Group Signature: ```json
f.analytics ```
- Available Subcommands: `analytics activity` - Show the activity-role configuration.
`analytics activity-clear` - Clear the activity-role configuration.
`analytics activity-disable` - Turn activity roles off.
`analytics activity-enable` - Turn activity roles on.
`analytics activity-set-active` - Set the active-member role and window.
`analytics activity-set-inactive` - Set the inactive-member role and window.
`analytics activity-sync` - Reconcile activity roles now.
`analytics channels` - Show the busiest channels by message count.
`analytics member` - Show one member's level, balance and channel split.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.anti-nuke`
**🛡️ ANTI-NUKE 🛡️**
Anti-nuke panic lock: automatic lock on dangerous-action bursts, plus status and thresholds.
- Base Group Signature: ```json
f.anti-nuke ```
- Available Subcommands: `anti-nuke disable` - Turns automatic anti-nuke locking off.
`anti-nuke enable` - Turns automatic anti-nuke locking on.
`anti-nuke mode` - Chooses what a panic lock does (stop actions or strip Administrator).
`anti-nuke status` - Shows the anti-nuke panic-lock settings for this server.
`anti-nuke thresholds` - Tunes the detection window and per-action thresholds.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.automod`
**🛡️ AUTOMOD 🛡️**
Manages the auto-moderation filters.
- Base Group Signature: ```json
f.automod ```
- Available Subcommands: `automod anticaps` - Toggles the caps-ratio filter on or off.
`automod antiduplicate` - Toggles the duplicate-message filter on or off.
`automod antilink` - Toggles the anti-link filter on or off.
`automod antimention` - Toggles the mention-rate filter on or off.
`automod antiprofanity` - Toggles the profanity filter on or off.
`automod antispam` - Toggles the anti-spam filter on or off.
`automod antizalgo` - Toggles the zalgo (corrupted-character) filter on or off.
`automod exemptchannel` - Exempts (or un-exempts) a channel from one filter.
`automod exemptrole` - Exempts (or un-exempts) a role from one filter.
`automod ladder` - Shows the AutoMod punishment ladder table.
`automod punishment` - Sets or shows the punishment applied by one AutoMod filter.
`automod whitelist` - Manages the link whitelist.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ban`
**🔨 BAN 🔨**
Permanently ban a member from the server
- Base Group Signature: ```json
f.ban [user] [reason]```
- Available Subcommands: `ban ban` - Permanently ban a member from the server
`ban softban` - Bans a member, deletes their recent messages, then instantly unbans
`ban unban` - Removes a banned user's server ban

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Syncs a category's permission overwrites to its channels / sets a role's visibility.
- Base Group Signature: ```json
f.[category-permissions|kategori-izinleri] ```
- Available Subcommands: `category-permissions set-role` - Applies a role's visibility overwrite to the category and all channels under it.
`category-permissions sync` - Copy a category's permission overwrites to all channels under it.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db`
**⚙️ DB ⚙️**
Shows the database & dashboard log switches.
- Base Group Signature: ```json
f.db ```
- Available Subcommands: `db app` - Database recording toggle for the application logs switches (subcommands: accept/create/reject).
`db invite` - Database recording toggle for the invite logs switches (subcommands: create/use).
`db mod` - Database recording toggle for the moderator logs switches (subcommands: channel/msg/role).
`db role` - Database recording toggle for the role logs switches (subcommands: add/remove).
`db server` - Database recording toggle for the server logs switches (subcommands: emoji/perm/role/update).
`db text` - Database recording toggle for the message logs switches (subcommands: delete/edit).
`db ticket` - Database recording toggle for the ticket logs switches (subcommands: close/create).
`db voice` - Database recording toggle for the voice logs switches (subcommands: join/stream/switch).
`db warn` - Database recording toggle for the warning logs switches (subcommands: add/remove).

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.earn`
**💰 EARN 💰**
Commands to earn coins with small jobs and gathering.
- Base Group Signature: ```json
f.earn ```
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
f.farm ```
- Available Subcommands: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.
- Base Group Signature: ```json
f.[form|basvuru|app] ```
- Available Subcommands: `form mesaj` - Posts the form button/menu in this channel so users can fill it out
`form olustur` - Creates a new custom form (log, role application, or confession form).
`form sablon` - Installs the ready-made appeal form (case number, reason, evidence questions).
`form sil` - Deletes a form and its questions from the database

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Creates and manages forum channels
- Base Group Signature: ```json
f.forum ```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.gamble`
**💰 GAMBLE 💰**
Plays heads-or-tails with a bet.
- Base Group Signature: ```json
f.gamble ```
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
f.[giveaway|gway|cekilis] ```
- Available Subcommands: `giveaway edit` - Edits an active giveaway before it ends.
`giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Picks a new winner for a finished giveaway.
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv] [kullanici]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.invite`
**⭐ INVITE ⭐**
Shows the invite leaderboard and your invite count.
- Base Group Signature: ```json
f.invite ```
- Available Subcommands: `invite count` - Shows how many counted invites a member has.
`invite leaderboard` - Shows who invited the most members.
`invite reward_add` - Defines an achievement role reward at an invite threshold.
`invite reward_list` - Lists the invite achievement role rewards.
`invite reward_remove` - Removes an invite achievement role reward.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.joingate`
**🛡️ JOINGATE 🛡️**
Checks new members at join: account age, avatar, name patterns and join spikes.
- Base Group Signature: ```json
f.joingate ```
- Available Subcommands: `joingate action` - Chooses whether blocked joins are held or kicked.
`joingate age` - Sets the minimum account age for joins.
`joingate avatar` - Turns the default-avatar filter on or off.
`joingate disable` - Turns the join gate off for this server.
`joingate enable` - Turns the join gate on for this server.
`joingate holdrole` - Sets the quarantine role given to held members.
`joingate holds` - Lists the members currently held by the join gate.
`joingate pattern` - Adds, removes or lists blocked name patterns.
`joingate release` - Releases a held member from the join gate.
`joingate spike` - Turns join-spike protection on or off and tunes it.
`joingate status` - Shows the current join gate settings.
`joingate verify` - Makes new members press a verify button in the gate channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.kanal`
**🔨 KANAL 🔨**
Manages channel commands (create, delete, nuke, slowmode)
- Base Group Signature: ```json
f.kanal ```
- Available Subcommands: `kanal nuke` - Resets a channel by cloning it and deleting the old one
`kanal olustur` - Creates a new text channel in the server
`kanal sil` - Permanently deletes the given text channel
`kanal slowmode` - Sets the channel slowmode delay

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Manages record commands (list, warnings, delete-warning)
- Base Group Signature: ```json
f.kayit ```
- Available Subcommands: `kayit liste` - Lists the server's moderation action history.
`kayit uyari-sil` - Deletes a single warning record from the system
`kayit uyarilar` - Lists a member's warning records

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- Base Group Signature: ```json
f.leaderboard ```
- Available Subcommands: `leaderboard voice` - Shows the voice-time leaderboard.
`leaderboard xp` - Shows the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.
- Base Group Signature: ```json
f.level ```
- Available Subcommands: `level add` - Manually adds XP to a member.
`level channel_remove` - Turns off level-up announcements.
`level channel_set` - Sets the channel for level-up announcements.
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
`level xp_rate_set` - Sets the server's per-message XP range.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log`
**⚙️ LOG ⚙️**
Opens the log system setup panel. Channels & switches are also in the web panel.
- Base Group Signature: ```json
f.log ```
- Available Subcommands: `log app` - Toggle for the application logs switches (subcommands: accept/create/reject).
`log invite` - Toggle for the invite logs switches (subcommands: create/use).
`log mod` - Toggle for the moderator logs switches (subcommands: channel/msg/role).
`log oda` - Toggle for the room logs switches (subcommands: create/delete/update).
`log role` - Toggle for the role logs switches (subcommands: add/remove).
`log server` - Toggle for the server logs switches (subcommands: emoji/perm/role/update).
`log set` - Sets the channel for a log type (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
`log text` - Toggle for the message logs switches (subcommands: delete/edit).
`log ticket` - Toggle for the ticket logs switches (subcommands: close/create).
`log voice` - Toggle for the voice logs switches (subcommands: camera/join/stream/switch).
`log warn` - Toggle for the warning logs switches (subcommands: add/remove).

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.market`
**💰 MARKET 💰**
Lists the items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store] ```
- Available Subcommands: `market buy` - Buys an item from the shop.
`market sell` - Sells an item from your inventory.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.nsfw`
**🔞 NSFW 🔞**
Groups the 18+ content commands; all return a joke response
- Base Group Signature: ```json
f.nsfw ```
- Available Subcommands: `nsfw bdsm` - Requests the BDSM category (returns a joke response)
`nsfw feet` - Requests the feet category (returns a joke response)
`nsfw hentai` - Requests the hentai category (returns a joke response)
`nsfw rule34` - Searches rule34 (returns a joke response)

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.owner`
**⚙️ OWNER ⚙️**
Bot owner admin commands (economy balance, bans).
- Base Group Signature: ```json
f.owner ```
- Available Subcommands: `owner ban` - Ban or unban a user in the eco or bot system.
`owner eco-give` - Adds economy balance to a user.
`owner eco-take` - Removes economy balance from a user.
`owner intent-summary` - Shows the top missed intents counted by Phase 0 (owners only).

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ozelkomut`
**⌨️ OZELKOMUT ⌨️**
Defines static reply triggers (prefix-only, never slash commands); manage them with ekle, sil and liste. Variables: {user} (member mention), {username} (display name), {server} (server name), {channel} (channel mention), {args} (what is typed after the trigger). Unknown placeholders stay literal.
- Base Group Signature: ```json
f.ozelkomut ```
- Available Subcommands: `ozelkomut ekle` - Defines a static reply for a prefix trigger word.
`ozelkomut liste` - Lists the static reply triggers defined on this server.
`ozelkomut sil` - Deletes a static reply trigger from this server.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Manages web panel access permissions (prefix).
- Base Group Signature: ```json
f.[panel-permission|panel-yetki] ```
- Available Subcommands: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Shortcut Aliases: `panel-yetki`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.perk`
**💰 PERK 💰**
Manages your purchased economy perks.
- Base Group Signature: ```json
f.perk ```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.poll`
**📊 POLL 📊**
Button-voting poll: question | option1 | option2 (optional leading duration).
- Base Group Signature: ```json
f.[poll|anket] [text]```
- Available Subcommands: `poll end` - Ends or cancels an active poll early (creator or moderators).
`poll list` - Lists the active polls on this server.

- Shortcut Aliases: `anket`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
- Base Group Signature: ```json
f.[rage|ragebait|rb] [member] [amount=5]```
- Available Subcommands: `rage add` - Adds ragebait points to a user.
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user.
`rage set` - Sets a member's rage points to the specified value.

- Shortcut Aliases: `ragebait` `rb`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.rep`
**🏅 REP 🏅**
Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`
- Base Group Signature: ```json
f.rep [member]```
- Available Subcommands: `rep count` - Show a member's rep total.
`rep leaderboard` - Show the rep leaderboard.
`rep reward_add` - Set a rep threshold role reward (Manage Server).
`rep reward_list` - List rep threshold role rewards (Manage Server).
`rep reward_remove` - Remove a rep threshold role reward (Manage Server).

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ses`
**🔨 SES 🔨**
Manages voice channel commands (mute, deafen, move, etc.)
- Base Group Signature: ```json
f.ses ```
- Available Subcommands: `ses deafen` - Deafens a member in a voice channel
`ses disconnect` - Disconnects a member from their voice channel
`ses move` - Moves a member to another voice channel
`ses mute` - Mutes a member in a voice channel
`ses undeafen` - Removes a member's voice deafen
`ses unmute` - Removes a member's voice mute

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Opens the server setup and management panel. Many settings are also in the web panel.
- Base Group Signature: ```json
f.setup ```
- Available Subcommands: `setup sync-roles` - Syncs member roles with the database.
`setup welcome-card` - Uploads the welcome/goodbye card background using a one-time token from the web panel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social ```
- Available Subcommands: `social divorce` - Ends your marriage.
`social marry` - Proposes marriage to a member.
`social rob` - Attempts to rob another member.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.starboard`
**⭐ STARBOARD ⭐**
Show the starboard settings. Usage: `{prefix}starboard`
- Base Group Signature: ```json
f.starboard ```
- Available Subcommands: `starboard channel` - Set the starboard channel.
`starboard disable` - Disable the starboard.
`starboard threshold` - Set the ⭐ threshold.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.suggest`
**💡 SUGGEST 💡**
Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.
- Base Group Signature: ```json
f.[suggest|oneri] [text]```
- Available Subcommands: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest logchannel` - Sets the suggestion decision log channel
`suggest send` - Submits a new suggestion to the server.

- Shortcut Aliases: `oneri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.
- Base Group Signature: ```json
f.[ticket|bilet] ```
- Available Subcommands: `ticket add` - Adds a member to the ticket.
`ticket autoclose` - Sets inactivity auto-close for open tickets (0 hours disables).
`ticket history` - Lists the most recently closed tickets from the archive.
`ticket preform` - Binds a forms-engine form as the ticket opening questions.
`ticket rating` - Enables or disables the closing satisfaction rating DM.
`ticket reminder` - Sets the stale-ticket reminder threshold in hours (0 disables).
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Sends the support panel (the message with the Open Ticket button) to this channel

- Shortcut Aliases: `bilet`
*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- Base Group Signature: ```json
f.timeout [user] [minutes] [reason]```
- Available Subcommands: `timeout timeout` - Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
`timeout untimeout` - Removes a member's timeout

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.voiceroles`
**🎧 VOICEROLES 🎧**
Voice-linked roles: map a static voice channel to a role; members receive it while inside.
- Base Group Signature: ```json
f.voiceroles ```
- Available Subcommands: `voiceroles add` - Maps a voice channel to a role granted on join.
`voiceroles disable` - Turns voice roles off for this server.
`voiceroles enable` - Turns voice roles on for this server.
`voiceroles remove` - Removes a channel-to-role mapping.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.wallet`
**💰 WALLET 💰**
Shows your wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal] [kullanici]```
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
f.[yetki|permission] ```
- Available Subcommands: `yetki komut-ac` - Re-enables a disabled command server-wide.
`yetki komut-kapat` - Disables a command server-wide.
`yetki liste` - Lists this server's custom command permissions.
`yetki panel-ekle` - Grants web panel access to a role or member (not bot command permission; use role-add for that).
`yetki panel-liste` - Lists people and roles with web panel access.
`yetki panel-sil` - Removes a role or member's web panel access.
`yetki rol-ekle` - Grants a role permission to use bot commands (not web panel access; use panel-add for that).
`yetki rol-kaldir` - Removes a role's permission for a command.

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*


## 2. Tour: step by step

### Welcome message for a new member
**🎉 Welcome to Example Community, alex!**
I'm **Kumiho** 🤖 I'm here to help you manage the community, have fun and level up.

👇 **Pick a category** — let me show you the commands for you. Then you can look at a safe example with the **Try Example** button.

🔒 Don't worry: only **you** see the answers when you press the buttons; nothing is written to the channel.

Tip: every command works three ways — `f.tur`, `/tur`, or `@Kumiho tur`; pick whichever suits you.

**First steps:** Reopen this tour anytime with `/tur`, see every command with `f.help`, and change the bot's language with `/language`. Use the invite button to add Kumiho to another server too.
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
- 🌐 Open Web Panel (https://admin-foxy.duckdns.org)
### Category step: 🔧
**🔧 General Commands🔧**
Safe information about the bot's status and your own profile.
- `/ping`: Bot response latency — harmless, try it right away.
- `/about`: The bot's version and status.
- `/avatar`: See your own avatar enlarged.
- `/userinfo`: Your join date and roles.
- `/owners`: Who are the bot owners?
- `/oda-kurulum`: Admins set up private voice rooms with this command; every member then joins the create-a-room voice channel to get a personal room with an owner-only control panel.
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
- `/giveaway`: Admins start giveaways with this command; everyone else enters by reacting with 🎉 to the giveaway message. An administrator can let an event role start giveaways with `f.permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).
*You can look at a safe example with Try Example • Kumiho Tour*
**Controls:**
- ▶️ Try Example
- ➡️ Next
- ↩️ Categories
### Try-it demo step: 🎮
**▶️ Try Example: 🎮 Fun**
You can type like this:
```
/8ball will the weather be nice tomorrow?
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
- `f.modpanel`: Button-based moderation panel; see recent actions via its History button (permission required).
- `f.kick`: Remove a member from the server (permission required).
- `f.ban`: Ban a member (permission required).
- `f.purge`: Bulk-delete messages (permission required).
- `f.warn`: Warns a member; undo a mistaken warn with Undo (permission required).
- `f.modlogs`: Shows moderation history; filter by period (last 7/30 days or all) (permission required).
- `f.flow`: Logic flows: admins automate an event -> condition -> action (Manage Server permission required).
- `f.automod`: Automatic filters (anti-link, anti-spam, profanity and zalgo) plus a whitelist, toggled from one panel or with subcommands (permission required).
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
### Tour completion
**🎉 Tour complete!**
That's the tour for now. Type `/` and try the commands yourself; if you get stuck, check `f.help`. You can always come back to a category from the tour.

Web panel where you can manage server settings from your browser: https://admin-foxy.duckdns.org
*Answers are only visible to you • Kumiho Tour*
### Unmeasured-latency branch (offline example)
**▶️ Try Example: 🔧 General**
You can type like this:
```
/ping
```
This example only shows you the bot's latency; it sends nothing to anyone.

⚪ Latency could not be measured: the bot may be offline or not connected yet. Try again in a few seconds; if this persists, let the server owner know.
- 🏓 Bot latency (live): `unmeasured`
- Status: ⚪ Unmeasured
*This preview is only visible to you • Kumiho Tour*

## 3. All commands (prefix + slash)

Each command is shown exactly as on its help page: name, description, syntax, and shortcuts when present. A slash usage line is added when the command also exists as a slash command.

#### `f.8ball`
**🎮 8ball 🎮**
Ask the magic 8ball a question.
- Syntax Format: ```
f.8ball [question]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/8ball <soru>`
  - `soru`: The question you will ask the 8-ball
- **Example result (static fixture):**
  - **🎱 8-ball**
  - - The ball says: Yes.

#### `f.about`
**🔧 about 🔧**
Shows the bot's version, latency and system usage info.
- Syntax Format: ```
f.[about|botinfo|stats] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `botinfo` `stats`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🤖 Kumiho**
  - - Version and system info shown.

#### `f.akıs`
**🔀 AKIS 🔀**
Logic flows: event -> condition -> action automations. Template variables for send_message text: {user} {user.id} {user.name} {server.name} (every event); {channel} (level_up, voice_join, voice_leave); {role} (only this rule's configured grant/revoke role); {level} (level_up only); {duration} (voice_leave only, minutes). Unprovided variables render empty; message sends never ping @everyone/@here or any role/user. Phase-3: the message_created event and content_exact=, content_prefix=, content_contains=, content_word= conditions (bot-owner switch FLOW_CONTENT_TRIGGERS_ENABLED); chaining via FLOW_CHAINING_ENABLED, invoke via FLOW_INVOKE_ENABLED. actor_is=<user> fires only for that user (max 3 per rule). Boolean conditions (canonical): group alternatives between group=any and group=end, and negate one condition with not_<key>= (NOT example: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hi`); OR example: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Accepted aliases only: any_of=<condition>;<condition> (alias or=), !<key>=, lacks_role= (prefer not_has_role=). min_level= (level_at_least) is a crossing test, not a state predicate: it fires only when a member reaches the threshold (9->10 for min_level=10), not whenever already at or above it. Burst/voice-time: msg_burst=<count>[/<window>] e.g. msg_burst=20/3m (defaults count=20 window=180s; needs FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<minutes> (voice_leave only; needs FLOW_VOICE_TIME_CONDITIONS_ENABLED).
- Base Group Signature: ```json
f.[akıs|akis|akış|flow|flows] [rest]```
- Available Subcommands: `akıs disable` - Disable a flow rule (preserved, never fires).
`akıs ekle` - Create a draft rule: f.akıs ekle <name> | on=... | action=...
`akıs enable` - Enable a tested rule (snapshot ceiling + graph re-check).
`akıs invoke` - Per-guild invoke_command grants: grant / list / revoke.
`akıs istatistik` - Show per-rule counters: f.akıs istatistik [rule].
`akıs liste` - List this guild's flow rules.
`akıs sil` - Delete a flow rule by name.
`akıs son` - Show recent flow runs: f.akıs son [N] [rule].
`akıs templates` - List the preset templates usable via ``ekle ... from=...``.
`akıs test` - Dry-run a rule with a synthetic event (no Discord change).

- Shortcut Aliases: `akis` `akış` `flow` `flows`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **✅ Result**
  - - `akıs` ran; the result was shown.

#### `f.akıs disable`
**🔀 akıs disable 🔀**
Disable a flow rule (preserved, never fires).
- Syntax Format: ```
f.akıs [disable|kapat|pasif] [name]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `kapat` `pasif`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs ekle`
**🔀 akıs ekle 🔀**
Create a draft rule: f.akıs ekle <name> | on=... | action=...
- Syntax Format: ```
f.akıs [ekle|add|create|kur] [rest]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `add` `create` `kur`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs enable`
**🔀 akıs enable 🔀**
Enable a tested rule (snapshot ceiling + graph re-check).
- Syntax Format: ```
f.akıs [enable|ac|etkinlestir] [rest]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ac` `etkinlestir`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs invoke`
**🔀 AKIS INVOKE 🔀**
Per-guild invoke_command grants: grant / list / revoke.
- Base Group Signature: ```json
f.akıs invoke ```
- Available Subcommands: `akıs invoke grant` - Grant one registered invoke key for this guild (owner only).
`akıs invoke list` - List this guild's invoke_command grants.
`akıs invoke revoke` - Revoke one guild invoke grant (managers; narrows access only).

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.akıs invoke grant`
**🔀 akıs invoke grant 🔀**
Grant one registered invoke key for this guild (owner only).
- Syntax Format: ```
f.akıs invoke [grant|allow|ver] [rest]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `allow` `ver`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs invoke list`
**🔀 akıs invoke list 🔀**
List this guild's invoke_command grants.
- Syntax Format: ```
f.akıs invoke [list|liste|ls] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `liste` `ls`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs invoke revoke`
**🔀 akıs invoke revoke 🔀**
Revoke one guild invoke grant (managers; narrows access only).
- Syntax Format: ```
f.akıs invoke [revoke|remove|iptal] [rest]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `remove` `iptal`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs istatistik`
**🔀 akıs istatistik 🔀**
Show per-rule counters: f.akıs istatistik [rule].
- Syntax Format: ```
f.akıs [istatistik|stats|counters|sayac] [name]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `stats` `counters` `sayac`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs liste`
**🔀 akıs liste 🔀**
List this guild's flow rules.
- Syntax Format: ```
f.akıs [liste|list] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `list`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs sil`
**🔀 akıs sil 🔀**
Delete a flow rule by name.
- Syntax Format: ```
f.akıs [sil|delete|remove] [name]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `delete` `remove`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs son`
**🔀 akıs son 🔀**
Show recent flow runs: f.akıs son [N] [rule].
- Syntax Format: ```
f.akıs [son|recent|executions|gecmis] [rest]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `recent` `executions` `gecmis`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs templates`
**🔀 akıs templates 🔀**
List the preset templates usable via ``ekle ... from=...``.
- Syntax Format: ```
f.akıs [templates|template|preset|presets|hazir|sablon|şablon] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `template` `preset` `presets` `hazir` `sablon` `şablon`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.akıs test`
**🔀 akıs test 🔀**
Dry-run a rule with a synthetic event (no Discord change).
- Syntax Format: ```
f.akıs [test|dryrun|deneme] [name]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `dryrun` `deneme`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.analytics`
**📊 ANALYTICS 📊**
Show the busiest channels. Usage: `{prefix}analytics`
- Base Group Signature: ```json
f.analytics ```
- Available Subcommands: `analytics activity` - Show the activity-role configuration.
`analytics activity-clear` - Clear the activity-role configuration.
`analytics activity-disable` - Turn activity roles off.
`analytics activity-enable` - Turn activity roles on.
`analytics activity-set-active` - Set the active-member role and window.
`analytics activity-set-inactive` - Set the inactive-member role and window.
`analytics activity-sync` - Reconcile activity roles now.
`analytics channels` - Show the busiest channels by message count.
`analytics member` - Show one member's level, balance and channel split.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/analytics`
- **Example result (static fixture):**
  - **✅ Result**
  - - `analytics` ran; the result was shown.

#### `f.analytics activity`
**📊 analytics activity 📊**
Usage: `{prefix}analytics activity`
- Syntax Format: ```
f.analytics activity ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity`

#### `f.analytics activity-clear`
**📊 analytics activity-clear 📊**
Usage: `{prefix}analytics activity-clear`
- Syntax Format: ```
f.analytics activity-clear ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity-clear`

#### `f.analytics activity-disable`
**📊 analytics activity-disable 📊**
Usage: `{prefix}analytics activity-disable`
- Syntax Format: ```
f.analytics activity-disable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity-disable`

#### `f.analytics activity-enable`
**📊 analytics activity-enable 📊**
Usage: `{prefix}analytics activity-enable`
- Syntax Format: ```
f.analytics activity-enable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity-enable`

#### `f.analytics activity-set-active`
**📊 analytics activity-set-active 📊**
Usage: `{prefix}analytics activity-set-active <@role> [days] [min]`
- Syntax Format: ```
f.analytics activity-set-active <role> [days=30] [min_messages=1]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity-set-active <role> [days] [min_messages]` (empty → panel/usage opens)
  - `role`: …
  - `days`: …
  - `min_messages`: …

#### `f.analytics activity-set-inactive`
**📊 analytics activity-set-inactive 📊**
Usage: `{prefix}analytics activity-set-inactive <@role> [days]`
- Syntax Format: ```
f.analytics activity-set-inactive <role> [days=30]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity-set-inactive <role> [days]` (empty → panel/usage opens)
  - `role`: …
  - `days`: …

#### `f.analytics activity-sync`
**📊 analytics activity-sync 📊**
Usage: `{prefix}analytics activity-sync`
- Syntax Format: ```
f.analytics activity-sync ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics activity-sync`

#### `f.analytics channels`
**📊 analytics channels 📊**
Usage: `{prefix}analytics channels [limit]`
- Syntax Format: ```
f.analytics channels [limit=10]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics channels [limit]` (empty → panel/usage opens)
  - `limit`: …

#### `f.analytics member`
**📊 analytics member 📊**
Usage: `{prefix}analytics member [@user]`
- Syntax Format: ```
f.analytics member [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/analytics member [member]` (empty → panel/usage opens)
  - `member`: …

#### `f.anti-nuke`
**🛡️ ANTI-NUKE 🛡️**
Anti-nuke panic lock: automatic lock on dangerous-action bursts, plus status and thresholds.
- Base Group Signature: ```json
f.anti-nuke ```
- Available Subcommands: `anti-nuke disable` - Turns automatic anti-nuke locking off.
`anti-nuke enable` - Turns automatic anti-nuke locking on.
`anti-nuke mode` - Chooses what a panic lock does (stop actions or strip Administrator).
`anti-nuke status` - Shows the anti-nuke panic-lock settings for this server.
`anti-nuke thresholds` - Tunes the detection window and per-action thresholds.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/anti-nuke`
- **Example result (static fixture):**
  - **✅ Result**
  - - `anti-nuke` ran; the result was shown.

#### `f.anti-nuke disable`
**🛡️ anti-nuke disable 🛡️**
Turns automatic anti-nuke locking off.
- Syntax Format: ```
f.anti-nuke disable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/anti-nuke disable`

#### `f.anti-nuke enable`
**🛡️ anti-nuke enable 🛡️**
Turns automatic anti-nuke locking on.
- Syntax Format: ```
f.anti-nuke enable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/anti-nuke enable`

#### `f.anti-nuke mode`
**🛡️ anti-nuke mode 🛡️**
Chooses what a panic lock does (stop actions or strip Administrator).
- Syntax Format: ```
f.anti-nuke mode [mode]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/anti-nuke mode [mode: Stop moderation actions|Strip Administrator permission]` (empty → panel/usage opens)
  - `mode`: What a panic lock does

#### `f.anti-nuke status`
**🛡️ anti-nuke status 🛡️**
Shows the anti-nuke panic-lock settings for this server.
- Syntax Format: ```
f.anti-nuke status ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/anti-nuke status`

#### `f.anti-nuke thresholds`
**🛡️ anti-nuke thresholds 🛡️**
Tunes the detection window and per-action thresholds.
- Syntax Format: ```
f.anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]` (empty → panel/usage opens)
  - `window`: Detection window in seconds
  - `ban`: Ban threshold in the window (0 turns bans off)
  - `kick`: Kick threshold in the window (0 turns kicks off)
  - `role`: Role-change threshold in the window (0 turns it off)
  - `channel_delete`: Channel-deletion threshold in the window (0 turns it off)

#### `f.automod`
**🛡️ AUTOMOD 🛡️**
Manages the auto-moderation filters.
- Base Group Signature: ```json
f.automod ```
- Available Subcommands: `automod anticaps` - Toggles the caps-ratio filter on or off.
`automod antiduplicate` - Toggles the duplicate-message filter on or off.
`automod antilink` - Toggles the anti-link filter on or off.
`automod antimention` - Toggles the mention-rate filter on or off.
`automod antiprofanity` - Toggles the profanity filter on or off.
`automod antispam` - Toggles the anti-spam filter on or off.
`automod antizalgo` - Toggles the zalgo (corrupted-character) filter on or off.
`automod exemptchannel` - Exempts (or un-exempts) a channel from one filter.
`automod exemptrole` - Exempts (or un-exempts) a role from one filter.
`automod ladder` - Shows the AutoMod punishment ladder table.
`automod punishment` - Sets or shows the punishment applied by one AutoMod filter.
`automod whitelist` - Manages the link whitelist.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/automod`
- **Example result (static fixture):**
  - **✅ Result**
  - - `automod` ran; the result was shown.

#### `f.automod anticaps`
**🛡️ automod anticaps 🛡️**
Toggles the caps-ratio filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod anticaps [action] [threshold] [timeout_minutes]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod anticaps [action: Enable|Disable] [threshold] [timeout_minutes]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable
  - `threshold`: Maximum allowed value for this filter
  - `timeout_minutes`: Optional timeout in minutes after a violation (0 = no timeout)

#### `f.automod antiduplicate`
**🛡️ automod antiduplicate 🛡️**
Toggles the duplicate-message filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod antiduplicate [action] [threshold] [timeout_minutes]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod antiduplicate [action: Enable|Disable] [threshold] [timeout_minutes]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable
  - `threshold`: Maximum allowed value for this filter
  - `timeout_minutes`: Optional timeout in minutes after a violation (0 = no timeout)

#### `f.automod antilink`
**🛡️ automod antilink 🛡️**
Toggles the anti-link filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod antilink [action]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod antilink [action: Enable|Disable]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable

#### `f.automod antimention`
**🛡️ automod antimention 🛡️**
Toggles the mention-rate filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod antimention [action] [threshold] [timeout_minutes]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod antimention [action: Enable|Disable] [threshold] [timeout_minutes]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable
  - `threshold`: Maximum allowed value for this filter
  - `timeout_minutes`: Optional timeout in minutes after a violation (0 = no timeout)

#### `f.automod antiprofanity`
**🛡️ automod antiprofanity 🛡️**
Toggles the profanity filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod antiprofanity [action]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod antiprofanity [action: Enable|Disable]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable

#### `f.automod antispam`
**🛡️ automod antispam 🛡️**
Toggles the anti-spam filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod antispam [action]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod antispam [action: Enable|Disable]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable

#### `f.automod antizalgo`
**🛡️ automod antizalgo 🛡️**
Toggles the zalgo (corrupted-character) filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod antizalgo [action]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod antizalgo [action: Enable|Disable]` (empty → panel/usage opens)
  - `action`: Filter state: Enable or Disable

#### `f.automod exemptchannel`
**🛡️ automod exemptchannel 🛡️**
Exempts (or un-exempts) a channel from one filter.

**Usage:** `{prefix}automod exemptchannel <filter> <add|remove> <#channel>` • `/automod exemptchannel rule:<filter> mode:<add|remove> channel:<#channel>`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod exemptchannel [rule] [mode=add] [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod exemptchannel [rule] [mode] [channel]` (empty → panel/usage opens)
  - `rule`: Filter name: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `mode`: Mode: add or remove
  - `channel`: Channel to exempt from this filter

#### `f.automod exemptrole`
**🛡️ automod exemptrole 🛡️**
Exempts (or un-exempts) a role from one filter.

**Usage:** `{prefix}automod exemptrole <filter> <add|remove> <@role>` • `/automod exemptrole rule:<filter> mode:<add|remove> role:<@role>`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod exemptrole [rule] [mode=add] [role]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod exemptrole [rule] [mode] [role]` (empty → panel/usage opens)
  - `rule`: Filter name: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `mode`: Mode: add or remove
  - `role`: Role to exempt from this filter

#### `f.automod ladder`
**🛡️ AUTOMOD LADDER 🛡️**
Shows the AutoMod punishment ladder table.
- Base Group Signature: ```json
f.automod ladder ```
- Available Subcommands: `automod ladder add` - Adds a punishment ladder step for an AutoMod filter.
`automod ladder remove` - Removes a punishment ladder step.
`automod ladder reset` - Resets a member's AutoMod violation counter for a filter.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/automod ladder`

#### `f.automod ladder add`
**🛡️ automod ladder add 🛡️**
Adds a punishment ladder step for an AutoMod filter.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod ladder add [rule] [count] [action] [timeout_minutes]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod ladder add [rule] [count] [action] [timeout_minutes]` (empty → panel/usage opens)
  - `rule`: Filter name: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `count`: Violation count at which this step applies
  - `action`: Punishment: delete, warn, timeout or kick
  - `timeout_minutes`: Optional timeout in minutes after a violation (0 = no timeout)

#### `f.automod ladder remove`
**🛡️ automod ladder remove 🛡️**
Removes a punishment ladder step.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod ladder remove [rule] [count]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod ladder remove [rule] [count]` (empty → panel/usage opens)
  - `rule`: Filter name: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `count`: Violation count at which this step applies

#### `f.automod ladder reset`
**🛡️ automod ladder reset 🛡️**
Resets a member's AutoMod violation counter for a filter.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod ladder reset [rule] [user]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod ladder reset [rule] [user]` (empty → panel/usage opens)
  - `rule`: Filter name: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `user`: Member whose counter is reset

#### `f.automod punishment`
**🛡️ automod punishment 🛡️**
Sets or shows the punishment applied by one AutoMod filter.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod punishment [rule] [action] [timeout_minutes]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod punishment [rule] [action] [timeout_minutes]` (empty → panel/usage opens)
  - `rule`: Filter name: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `action`: Punishment: delete, warn, timeout or kick
  - `timeout_minutes`: Optional timeout in minutes after a violation (0 = no timeout)

#### `f.automod whitelist`
**🛡️ AUTOMOD WHITELIST 🛡️**
Manages the link whitelist.
- Base Group Signature: ```json
f.automod whitelist ```
- Available Subcommands: `automod whitelist add` - Adds a domain to the whitelist.
`automod whitelist remove` - Removes a domain from the whitelist.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/automod whitelist`

#### `f.automod whitelist add`
**🛡️ automod whitelist add 🛡️**
Adds a domain to the whitelist.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod whitelist add [domain]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod whitelist add [domain]` (empty → panel/usage opens)
  - `domain`: Domain to allow (e.g. google.com)

#### `f.automod whitelist remove`
**🛡️ automod whitelist remove 🛡️**
Removes a domain from the whitelist.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.automod whitelist remove [domain]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/automod whitelist remove [domain]` (empty → panel/usage opens)
  - `domain`: Domain to remove (e.g. google.com)

#### `f.avatar`
**🔧 avatar 🔧**
Shows a user's avatar.
- Syntax Format: ```
f.[avatar|pfp|profile picture] [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `pfp` `profile picture`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🖼️ Avatar**
  - - alex's avatar was shown.

#### `f.ban`
**🔨 BAN 🔨**
Permanently ban a member from the server
- Base Group Signature: ```json
f.ban [user] [reason]```
- Available Subcommands: `ban ban` - Permanently ban a member from the server
`ban softban` - Bans a member, deletes their recent messages, then instantly unbans
`ban unban` - Removes a banned user's server ban

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ban [user] [reason]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **🔨 Member banned**
  - - alex was banned from the server. Reason: example reason

#### `f.ban ban`
**🔨 ban ban 🔨**
Permanently ban a member from the server

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ban ban [user] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban ban [user] [reason]` (empty → panel/usage opens)
  - `user`: Member to ban (opens a selection panel if left empty)
  - `reason`: Reason for the action; written to the audit log

#### `f.ban softban`
**🔨 ban softban 🔨**
Bans a member, deletes their recent messages, then instantly unbans

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ban softban [user] [days=7] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban softban [user] [days] [reason]` (empty → panel/usage opens)
  - `user`: Member to softban (opens a selection panel if left empty)
  - `days`: Recent message days to delete (1-7, default 7)
  - `reason`: Reason for the action; written to the audit log

#### `f.ban unban`
**🔨 ban unban 🔨**
Removes a banned user's server ban

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ban unban <user_id> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ban unban <user_id> [reason]` (empty → panel/usage opens)
  - `user_id`: Discord ID of the user whose ban will be removed
  - `reason`: Reason for the action; written to the audit log

#### `f.banner`
**🔧 banner 🔧**
Shows a user's profile banner image.
- Syntax Format: ```
f.banner [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `banner` ran; the result was shown.

#### `f.bite`
**🎮 bite 🎮**
Bite someone.
- Syntax Format: ```
f.bite [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `bite` ran; the result was shown.

#### `f.blush`
**🎮 blush 🎮**
Blush.
- Syntax Format: ```
f.blush [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `blush` ran; the result was shown.

#### `f.boop`
**🎮 boop 🎮**
Boop someone.
- Syntax Format: ```
f.boop [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `boop` ran; the result was shown.

#### `f.botban`
**⚙️ botban ⚙️**
Bans a user from using the bot (legacy prefix path).
- Syntax Format: ```
f.[botban|banbot] [target]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `banbot`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `botban` ran; the result was shown.

#### `f.botunban`
**⚙️ botunban ⚙️**
Removes a user's bot ban (legacy prefix path).
- Syntax Format: ```
f.[botunban|unbanbot] [target]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `unbanbot`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `botunban` ran; the result was shown.

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[carpanpanel|multiplierpanel|carpan_panel] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `multiplierpanel` `carpan_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⭐ Level**
  - - `carpanpanel` ran; the result was shown.

#### `f.cat`
**🎮 cat 🎮**
Get a random cat picture.
- Syntax Format: ```
f.[cat|meow] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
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
f.[category-permissions|kategori-izinleri] ```
- Available Subcommands: `category-permissions set-role` - Applies a role's visibility overwrite to the category and all channels under it.
`category-permissions sync` - Copy a category's permission overwrites to all channels under it.

- Shortcut Aliases: `kategori-izinleri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/category-permissions`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `category-permissions` ran; the result was shown.

#### `f.category-permissions set-role`
**🛡️ category-permissions set-role 🛡️**
Applies a role's visibility overwrite to the category and all channels under it.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.category-permissions [set-role|rol-ayarla|set_role] <kategori> <rol> <gorunum>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `rol-ayarla` `set_role`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/category-permissions set-role <kategori> <rol> <gorunum: show|hide>`
  - `kategori`: Category the visibility will be applied to
  - `rol`: Role whose visibility will be set
  - `gorunum`: ac (True) or kapat (False)

#### `f.category-permissions sync`
**🛡️ category-permissions sync 🛡️**
Copy a category's permission overwrites to all channels under it.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.category-permissions [sync|senkronize|senkron] <kategori>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `senkronize` `senkron`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/category-permissions sync <kategori>`
  - `kategori`: Category whose permissions will be copied

#### `f.choose`
**🎮 choose 🎮**
Let the bot choose between options.
- Syntax Format: ```
f.[choose|choice] [choices]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `choice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/choose <secenekler>`
  - `secenekler`: At least 2 comma-separated options
- **Example result (static fixture):**
  - **🎲 Choice**
  - - Chosen: pizza

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.clearwarn <warn_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Warnings cleared**
  - - alex's warnings were deleted.

#### `f.coinflip`
**🎮 coinflip 🎮**
Flip a coin.
- Syntax Format: ```
f.[coinflip|cf] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `cf`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/coinflip`
- **Example result (static fixture):**
  - **🪙 Coin flip**
  - - Result: Heads

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Disables a command server-wide. (prefix)

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[command-disable|komut-kapat] <komut_adi>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `komut-kapat`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `command-disable` ran; the result was shown.

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Re-enables a disabled command server-wide. (prefix)

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[command-enable|komut-ac] <komut_adi>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `komut-ac`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `command-enable` ran; the result was shown.

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.create_channel <channel_name>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `create_channel` ran; the result was shown.

#### `f.cry`
**🎮 cry 🎮**
Cry.
- Syntax Format: ```
f.cry [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `cry` ran; the result was shown.

#### `f.cuddle`
**🎮 cuddle 🎮**
Cuddle with someone.
- Syntax Format: ```
f.cuddle [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `cuddle` ran; the result was shown.

#### `f.daily`
**💰 daily 💰**
Claims your daily reward.
- Syntax Format: ```
f.daily ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/daily`
- **Example result (static fixture):**
  - **🎁 Daily Reward Claimed**
  - - **500 coin** earned! Come back tomorrow for your next reward.

#### `f.dance`
**🎮 dance 🎮**
Dance.
- Syntax Format: ```
f.dance [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `dance` ran; the result was shown.

#### `f.db`
**⚙️ DB ⚙️**
Shows the database & dashboard log switches.
- Base Group Signature: ```json
f.db ```
- Available Subcommands: `db app` - Database recording toggle for the application logs switches (subcommands: accept/create/reject).
`db invite` - Database recording toggle for the invite logs switches (subcommands: create/use).
`db mod` - Database recording toggle for the moderator logs switches (subcommands: channel/msg/role).
`db role` - Database recording toggle for the role logs switches (subcommands: add/remove).
`db server` - Database recording toggle for the server logs switches (subcommands: emoji/perm/role/update).
`db text` - Database recording toggle for the message logs switches (subcommands: delete/edit).
`db ticket` - Database recording toggle for the ticket logs switches (subcommands: close/create).
`db voice` - Database recording toggle for the voice logs switches (subcommands: join/stream/switch).
`db warn` - Database recording toggle for the warning logs switches (subcommands: add/remove).

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `db` ran; the result was shown.

#### `f.db app`
**⚙️ DB APP ⚙️**
Database recording toggle for the application logs switches (subcommands: accept/create/reject).
- Base Group Signature: ```json
f.db app ```
- Available Subcommands: `db app accept` - Application accepted switch — turn on/off. Accepted values: `on`/`off`.
`db app create` - Application created switch — turn on/off. Accepted values: `on`/`off`.
`db app reject` - Application rejected switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db app accept`
**⚙️ db app accept ⚙️**
Application accepted switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db app accept <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db app create`
**⚙️ db app create ⚙️**
Application created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db app create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db app reject`
**⚙️ db app reject ⚙️**
Application rejected switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db app reject <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db invite`
**⚙️ DB INVITE ⚙️**
Database recording toggle for the invite logs switches (subcommands: create/use).
- Base Group Signature: ```json
f.db invite ```
- Available Subcommands: `db invite create` - Invite created switch — turn on/off. Accepted values: `on`/`off`.
`db invite use` - Invite used switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db invite create`
**⚙️ db invite create ⚙️**
Invite created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db invite create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db invite use`
**⚙️ db invite use ⚙️**
Invite used switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db invite use <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod`
**⚙️ DB MOD ⚙️**
Database recording toggle for the moderator logs switches (subcommands: channel/msg/role).
- Base Group Signature: ```json
f.db mod ```
- Available Subcommands: `db mod avatar` - No description.
`db mod channel` - Staff channel create/delete switch — turn on/off. Accepted values: `on`/`off`.
`db mod msg` - Staff deleting someone else's message switch — turn on/off. Accepted values: `on`/`off`.
`db mod nick` - No description.
`db mod role` - Staff role grant/remove switch — turn on/off. Accepted values: `on`/`off`.
`db mod thread` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db mod avatar`
**⚙️ db mod avatar ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.db mod avatar <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod channel`
**⚙️ db mod channel ⚙️**
Staff channel create/delete switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db mod channel <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod msg`
**⚙️ db mod msg ⚙️**
Staff deleting someone else's message switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db mod msg <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod nick`
**⚙️ db mod nick ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.db mod nick <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod role`
**⚙️ db mod role ⚙️**
Staff role grant/remove switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db mod role <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db mod thread`
**⚙️ db mod thread ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.db mod thread <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db role`
**⚙️ DB ROLE ⚙️**
Database recording toggle for the role logs switches (subcommands: add/remove).
- Base Group Signature: ```json
f.db role ```
- Available Subcommands: `db role add` - Role granted switch — turn on/off. Accepted values: `on`/`off`.
`db role remove` - Role removed switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db role add`
**⚙️ db role add ⚙️**
Role granted switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db role add <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db role remove`
**⚙️ db role remove ⚙️**
Role removed switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db role remove <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server`
**⚙️ DB SERVER ⚙️**
Database recording toggle for the server logs switches (subcommands: emoji/perm/role/update).
- Base Group Signature: ```json
f.db server ```
- Available Subcommands: `db server emoji` - Emoji add/remove switch — turn on/off. Accepted values: `on`/`off`.
`db server perm` - Channel permission updates switch — turn on/off. Accepted values: `on`/`off`.
`db server role` - Server role create/delete switch — turn on/off. Accepted values: `on`/`off`.
`db server update` - Server settings switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db server emoji`
**⚙️ db server emoji ⚙️**
Emoji add/remove switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db server emoji <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server perm`
**⚙️ db server perm ⚙️**
Channel permission updates switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db server perm <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server role`
**⚙️ db server role ⚙️**
Server role create/delete switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db server role <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db server update`
**⚙️ db server update ⚙️**
Server settings switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db server update <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db text`
**⚙️ DB TEXT ⚙️**
Database recording toggle for the message logs switches (subcommands: delete/edit).
- Base Group Signature: ```json
f.db text ```
- Available Subcommands: `db text delete` - Deleted message switch — turn on/off. Accepted values: `on`/`off`.
`db text edit` - Edited message switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db text delete`
**⚙️ db text delete ⚙️**
Deleted message switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db text delete <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db text edit`
**⚙️ db text edit ⚙️**
Edited message switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db text edit <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db ticket`
**⚙️ DB TICKET ⚙️**
Database recording toggle for the ticket logs switches (subcommands: close/create).
- Base Group Signature: ```json
f.db ticket ```
- Available Subcommands: `db ticket close` - Ticket closed switch — turn on/off. Accepted values: `on`/`off`.
`db ticket create` - Ticket created switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db ticket close`
**⚙️ db ticket close ⚙️**
Ticket closed switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db ticket close <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db ticket create`
**⚙️ db ticket create ⚙️**
Ticket created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db ticket create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db voice`
**⚙️ DB VOICE ⚙️**
Database recording toggle for the voice logs switches (subcommands: join/stream/switch).
- Base Group Signature: ```json
f.db voice ```
- Available Subcommands: `db voice join` - Voice join/leave switch — turn on/off. Accepted values: `on`/`off`.
`db voice stream` - Stream switch — turn on/off. Accepted values: `on`/`off`.
`db voice switch` - Channel switch switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db voice join`
**⚙️ db voice join ⚙️**
Voice join/leave switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db voice join <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db voice stream`
**⚙️ db voice stream ⚙️**
Stream switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db voice stream <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db voice switch`
**⚙️ db voice switch ⚙️**
Channel switch switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db voice switch <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db warn`
**⚙️ DB WARN ⚙️**
Database recording toggle for the warning logs switches (subcommands: add/remove).
- Base Group Signature: ```json
f.db warn ```
- Available Subcommands: `db warn add` - Warn added switch — turn on/off. Accepted values: `on`/`off`.
`db warn remove` - Warn removed switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.db warn add`
**⚙️ db warn add ⚙️**
Warn added switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db warn add <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.db warn remove`
**⚙️ db warn remove ⚙️**
Warn removed switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.db warn remove <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.dblog`
**⚙️ dblog ⚙️**
Lists recent db_event_logs records.
- Syntax Format: ```
f.dblog [event_type] [user] [limit=10]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `dblog` ran; the result was shown.

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.delete_channel <channel>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `delete_channel` ran; the result was shown.

#### `f.dog`
**🎮 dog 🎮**
Get a random dog picture.
- Syntax Format: ```
f.[dog|woof] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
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
f.earn ```
- Available Subcommands: `earn beg` - Earns a small amount of money by begging.
`earn crime` - Earns money by committing a high-risk crime.
`earn fish` - Catches fish and adds them to your inventory.
`earn hunt` - Hunts and adds game to your inventory.
`earn mine` - Mines and adds ore to your inventory.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/earn`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `earn` ran; the result was shown.

#### `f.earn beg`
**💰 earn beg 💰**
Earns a small amount of money by begging.
- Syntax Format: ```
f.earn beg ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn beg`

#### `f.earn crime`
**💰 earn crime 💰**
Earns money by committing a high-risk crime.
- Syntax Format: ```
f.earn crime ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn crime`

#### `f.earn fish`
**💰 earn fish 💰**
Catches fish and adds them to your inventory.
- Syntax Format: ```
f.earn fish ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn fish`

#### `f.earn hunt`
**💰 earn hunt 💰**
Hunts and adds game to your inventory.
- Syntax Format: ```
f.earn hunt ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn hunt`

#### `f.earn mine`
**💰 earn mine 💰**
Mines and adds ore to your inventory.
- Syntax Format: ```
f.earn mine ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/earn mine`

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Bans a user from the economy system (legacy prefix path).
- Syntax Format: ```
f.[ecoban|economyban] [target]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `economyban`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `ecoban` ran; the result was shown.

#### `f.econpanel`
**💰 econpanel 💰**
Opens the button economy panel (buy/sell items).
- Syntax Format: ```
f.[econpanel|marketpanel|pazar] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `marketpanel` `pazar`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **💰 Economy**
  - - `econpanel` ran; the result was shown.

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Removes a user's economy ban (legacy prefix path).
- Syntax Format: ```
f.[ecounban|economyunban] [target]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `economyunban`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `ecounban` ran; the result was shown.

#### `f.fact`
**🎮 fact 🎮**
Get a random interesting fact.
- Syntax Format: ```
f.fact ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📚 Fact**
  - - A random fact was sent.

#### `f.farm`
**💰 FARM 💰**
Manages your virtual farm.
- Base Group Signature: ```json
f.farm ```
- Available Subcommands: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/farm`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `farm` ran; the result was shown.

#### `f.farm harvest`
**💰 farm harvest 💰**
Harvests ripe crops.
- Syntax Format: ```
f.farm harvest ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm harvest`

#### `f.farm plant`
**💰 farm plant 💰**
Plants seeds in your farm.
- Syntax Format: ```
f.farm plant [urun]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm plant [urun]` (empty → panel/usage opens)
  - `urun`: Crop to plant: wheat, carrot or melon

#### `f.farm status`
**💰 farm status 💰**
Shows your farm status.
- Syntax Format: ```
f.farm status ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm status`

#### `f.farm water`
**💰 farm water 💰**
Waters your farm.
- Syntax Format: ```
f.farm water ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/farm water`

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.
- Base Group Signature: ```json
f.[form|basvuru|app] ```
- Available Subcommands: `form mesaj` - Posts the form button/menu in this channel so users can fill it out
`form olustur` - Creates a new custom form (log, role application, or confession form).
`form sablon` - Installs the ready-made appeal form (case number, reason, evidence questions).
`form sil` - Deletes a form and its questions from the database

- Shortcut Aliases: `basvuru` `app`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/form`
- **Example result (static fixture):**
  - **📋 Application**
  - - `form` ran; the result was shown.

#### `f.form mesaj`
**📝 form mesaj 📝**
Posts the form button/menu in this channel so users can fill it out

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.form [mesaj|send_message] <form_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `send_message`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form mesaj <form_id>`
  - `form_id`: ID of the form to post (suggestions appear while typing)
- **Example result (static fixture):**
  - **✅ Form Message Sent**
  - - The button for the form with ID `mod-1` was sent to the <#2002> channel.
  - - Form: Moderator Application Form
  - - Channel: <#2002>

#### `f.form olustur`
**📝 form olustur 📝**
Creates a new custom form (log, role application, or confession form).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.form [olustur|create] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `create`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form olustur <form_id> <baslik> <form_turu: Normal / Log Only|Role Selection Form|Auto-Publish (Confession, etc.)> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]` (empty → panel/usage opens)
  - `form_id`: Unique ID of the form (e.g. confession, signup)
  - `baslik`: Title shown on the form panel
  - `form_turu`: Form type: log only, role selection, or auto-publish
  - `soru_1`: Question 1 of the form (required)
  - `hedef_kanal`: Channel applications/logs go to (required for log and role forms)
  - `soru_2`: Question 2 of the form (optional)
  - `soru_3`: Question 3 of the form (optional)
  - `soru_4`: Question 4 of the form (optional)
  - `soru_5`: Question 5 of the form (optional)
  - `hedef_roller`: Role IDs for a role-selection form (comma-separated, at most 5; e.g. 123456789012345678)
  - `yayin_kanali`: Publish channel for an auto-publish form
- **Example result (static fixture):**
  - **✅ Form Created**
  - - The form **Moderator Application Form** was created successfully. Use `/form mesaj` to post the form.
  - - Form ID: `mod-1`
  - - Question Count: 3
  - - Target Channel: <#2003>
  - - Publish Channel: <#2002>

#### `f.form sablon`
**📝 form sablon 📝**
Installs the ready-made appeal form (case number, reason, evidence questions).

        Creates the appeals category, the staff review log channel and
        the ``appeal-1`` form, then posts the form button in the log
        channel. Appeals always go through staff review (approve /
        reject buttons, decision DM to the author).

**Usage:** `/form sablon` • `{prefix}form sablon`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.form [sablon|template] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `template`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form sablon`

#### `f.form sil`
**📝 form sil 📝**
Deletes a form and its questions from the database

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.form [sil|delete] <form_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `delete`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/form sil <form_id>`
  - `form_id`: ID of the form to delete (suggestions appear while typing)
- **Example result (static fixture):**
  - **🗑️ Form Deleted**
  - - The form with ID `mod-1` was removed from the database.
  - - Form: `mod-1` — Moderator Application Form

#### `f.form_create`
**📝 form_create 📝**
Creates a new custom form (prefix shortcut)

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `form_olustur`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Form Created**
  - - The form **Moderator Application Form** was created successfully. Use `/form mesaj` to post the form.
  - - Form ID: `mod-1`
  - - Question Count: 3
  - - Target Channel: <#2003>
  - - Publish Channel: <#2002>

#### `f.form_delete`
**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut)

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[form_delete|form_sil] <form_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `form_sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🗑️ Form Deleted**
  - - The form with ID `mod-1` was removed from the database.
  - - Form: `mod-1` — Moderator Application Form

#### `f.form_send_message`
**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut)

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[form_send_message|form_mesaji_gonder] <form_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `form_mesaji_gonder`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Form Message Sent**
  - - The button for the form with ID `mod-1` was sent to the <#2002> channel.
  - - Form: Moderator Application Form
  - - Channel: <#2002>

#### `f.formpanel`
**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[formpanel|form_panel] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `form_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📋 Application**
  - - `formpanel` ran; the result was shown.

#### `f.forum`
**⚙️ FORUM ⚙️**
Creates and manages forum channels
- Base Group Signature: ```json
f.forum ```
- Available Subcommands: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/forum`
- **Example result (static fixture):**
  - **✅ Result**
  - - `forum` ran; the result was shown.

#### `f.forum create`
**⚙️ forum create ⚙️**
Creates a new forum channel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.forum [create|olustur] <isim>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `olustur`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum create <isim>`
  - `isim`: Name of the forum channel to create

#### `f.forum delete`
**⚙️ forum delete ⚙️**
Deletes a forum channel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.forum [delete|sil] <forum>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum delete <forum>`
  - `forum`: Forum channel to delete

#### `f.forum post`
**⚙️ forum post ⚙️**
Opens a new post in a forum channel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.forum [post|mesaj] <forum> <baslik> <icerik>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `mesaj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/forum post <forum> <baslik> <icerik>`
  - `forum`: Forum channel the post will open in
  - `baslik`: Title of the post
  - `icerik`: First message content of the post

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[forum_create|forum_olustur|forumkur|createforum] <isim>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `forum_olustur` `forumkur` `createforum`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `forum_create` ran; the result was shown.

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `forum_sil` `forumkapat` `deleteforum`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `forum_delete` ran; the result was shown.

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `forum_mesaj` `forumpost`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `forum_post` ran; the result was shown.

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[forumpanel|forum_panel|forumpaneli] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `forum_panel` `forumpaneli`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `forumpanel` ran; the result was shown.

#### `f.funpanel`
**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals.
- Syntax Format: ```
f.[funpanel|eglencepanel] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `eglencepanel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `funpanel` ran; the result was shown.

#### `f.gamble`
**💰 GAMBLE 💰**
Plays heads-or-tails with a bet.
- Base Group Signature: ```json
f.gamble ```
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
  - - `gamble` ran; the result was shown.

#### `f.gamble blackjack`
**💰 gamble blackjack 💰**
Plays blackjack.
- Syntax Format: ```
f.gamble [blackjack|bj] [bahis]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `bj`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble blackjack [bahis]` (empty → panel/usage opens)
  - `bahis`: Bet amount: number, all or half

#### `f.gamble gamble`
**💰 gamble gamble 💰**
Plays heads-or-tails with a bet.
- Syntax Format: ```
f.gamble [gamble|cfg] [secim] [bahis]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `cfg`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble gamble [secim: Heads|Tails] [bahis]` (empty → panel/usage opens)
  - `secim`: Your guess: heads or tails
  - `bahis`: Bet amount: number, all or half

#### `f.gamble highlow`
**💰 gamble highlow 💰**
Plays the high-low card game.
- Syntax Format: ```
f.gamble [highlow|hl] [bahis]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `hl`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble highlow [bahis]` (empty → panel/usage opens)
  - `bahis`: Bet amount: number, all or half

#### `f.gamble roulette`
**💰 gamble roulette 💰**
Plays roulette.
- Syntax Format: ```
f.gamble roulette [tahmin] [bahis]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble roulette [tahmin] [bahis]` (empty → panel/usage opens)
  - `tahmin`: Guess: red, black, green or a number 0-36
  - `bahis`: Bet amount: number, all or half

#### `f.gamble scratch`
**💰 gamble scratch 💰**
Opens a scratch card.
- Syntax Format: ```
f.gamble scratch ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble scratch`

#### `f.gamble slots`
**💰 gamble slots 💰**
Plays the slot machine with a bet.
- Syntax Format: ```
f.gamble slots [bahis]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/gamble slots [bahis]` (empty → panel/usage opens)
  - `bahis`: Bet amount: number, all or half

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Starts and manages giveaways.
- Base Group Signature: ```json
f.[giveaway|gway|cekilis] ```
- Available Subcommands: `giveaway edit` - Edits an active giveaway before it ends.
`giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Picks a new winner for a finished giveaway.
`giveaway start` - Starts a giveaway in the current channel.

- Shortcut Aliases: `gway` `cekilis`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/giveaway`
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - Giveaway started; react to enter.

#### `f.giveaway edit`
**🎉 giveaway edit 🎉**
Edits an active giveaway before it ends.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`. At least one of duration,
winners_count or prize must be given. `duration` is the new TOTAL
duration measured from when the giveaway was created, not from now;
if that total has already elapsed the edit is rejected and nothing
changes. A finished giveaway cannot be edited.

**Usage:** `{prefix}giveaway edit <message_id> [duration] [winners_count] [prize]` • `/giveaway edit message_id:<id> duration:<1h> prize:<Prize>`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.giveaway edit <message_id> [duration] [winners_count] [prize_type] [prize_amount] [prize]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway edit <message_id> [duration] [winners_count] [prize_type: Text only|Coins|XP] [prize_amount] [prize]` (empty → panel/usage opens)
  - `message_id`: Required. Message ID from the start confirmation or /giveaway list (suggestions appear while typing)
  - `duration`: Giveaway duration (e.g. 30s, 15m, 2h, 1d)
  - `winners_count`: How many winners to pick (default 1)
  - `prize_type`: Prize type: text only, or coins/XP paid to each winner
  - `prize_amount`: Coin or XP amount paid to each winner (only with type coins/xp)
  - `prize`: Prize to give away

#### `f.giveaway end`
**🎉 giveaway end 🎉**
Ends an active giveaway early.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.giveaway end <message_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway end <message_id>`
  - `message_id`: Required. Message ID from the start confirmation or /giveaway list (suggestions appear while typing)
- **Example result (static fixture):**
  - **🎊 GIVEAWAY ENDED**
  - **Prize:** **Nitro**
  - **Winner(s):** <@1003>
  - - Entrants: 12
  - 🎉 Congratulations <@1003>! You won the **Nitro** giveaway!

#### `f.giveaway list`
**🎉 giveaway list 🎉**
Lists the active giveaways on this server.
- Syntax Format: ```
f.giveaway list ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway list`
- **Example result (static fixture):**
  - **🎊 Active Server Giveaways**
  - - Channel: <#2001>
  - - Ends: example date
  - - `Message ID: 88001`
  - - Winners: 1

#### `f.giveaway reroll`
**🎉 giveaway reroll 🎉**
Picks a new winner for a finished giveaway.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.giveaway reroll [message_id]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway reroll [message_id]` (empty → panel/usage opens)
  - `message_id`: ID of the giveaway message to reroll (past giveaways appear while typing)
- **Example result (static fixture):**
  - **🎉 New Winner**
  - - New winner for **Nitro**: <@1003>.

#### `f.giveaway start`
**🎉 giveaway start 🎉**
Starts a giveaway in the current channel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.giveaway start [duration] [prize] [winners_count=1] [prize_type=text] [prize_amount=0]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/giveaway start [duration] [prize] [winners_count] [prize_type: Text only|Coins|XP] [prize_amount]` (empty → panel/usage opens)
  - `duration`: Giveaway duration (e.g. 30s, 15m, 2h, 1d)
  - `prize`: Prize to give away
  - `winners_count`: How many winners to pick (default 1)
  - `prize_type`: Prize type: text only, or coins/XP paid to each winner
  - `prize_amount`: Coin or XP amount paid to each winner (only with type coins/xp)
- **Example result (static fixture):**
  - **🎉 Giveaway**
  - - React with 🎉 to enter!
  - - **Prize:** **Nitro**
  - - **Ends:** example date
  - - **Winners:** **1**

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Opens the giveaway start panel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[giveawaypanel|cekilispanel] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `cekilispanel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎉 Start Giveaway**
  - - Click the button below, enter the duration and prize in the form, confirm, and the giveaway starts. You don't need to type a command or duration format.
  - - Channel: <#2001>

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Adds economy balance to a user (legacy prefix path).
- Syntax Format: ```
f.[givemoney|ecogive|mint] [target] [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ecogive` `mint`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `givemoney` ran; the result was shown.

#### `f.help`
**📜 help 📜**
Opens the help panel.
- Syntax Format: ```
f.[help|h] [command]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `h`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/help [command]` (empty → panel/usage opens)
  - `command`: Command to show details for (leave empty to open the main panel)
- **Example result (static fixture):**
  - **❓ Help**
  - - Command list and category selection opened.

#### `f.highfive`
**🎮 highfive 🎮**
High-five someone.
- Syntax Format: ```
f.highfive [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `highfive` ran; the result was shown.

#### `f.howaustic`
**🎮 howaustic 🎮**
Measure how autistic someone is.
- Syntax Format: ```
f.[howaustic|howautistic] [user]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `howautistic`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `howaustic` ran; the result was shown.

#### `f.howgay`
**🎮 howgay 🎮**
Measure how gay someone is.
- Syntax Format: ```
f.howgay [user]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `howgay` ran; the result was shown.

#### `f.hug`
**🎮 hug 🎮**
Hug someone.
- Syntax Format: ```
f.hug [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `hug` ran; the result was shown.

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Base Group Signature: ```json
f.[inventory|inv] [kullanici]```
- Available Subcommands: `inventory use` - Uses a usable item from inventory.

- Shortcut Aliases: `inv`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/inventory [kullanici]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **🎒 Inventory**
  - - 🗡️ Iron Sword x1

#### `f.inventory use`
**💰 inventory use 💰**
Uses a usable item from inventory.
- Syntax Format: ```
f.inventory use [esya]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/inventory use [esya]` (empty → panel/usage opens)
  - `esya`: Item to use: padlock or scratch_card

#### `f.invite`
**⭐ INVITE ⭐**
Shows the invite leaderboard and your invite count.
- Base Group Signature: ```json
f.invite ```
- Available Subcommands: `invite count` - Shows how many counted invites a member has.
`invite leaderboard` - Shows who invited the most members.
`invite reward_add` - Defines an achievement role reward at an invite threshold.
`invite reward_list` - Lists the invite achievement role rewards.
`invite reward_remove` - Removes an invite achievement role reward.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/invite`
- **Example result (static fixture):**
  - **✅ Result**
  - - `invite` ran; the result was shown.

#### `f.invite count`
**⭐ invite count ⭐**
Shows how many counted invites a member has.
- Syntax Format: ```
f.invite count [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/invite count [member]` (empty → panel/usage opens)
  - `member`: Member to check (defaults to you)

#### `f.invite leaderboard`
**⭐ invite leaderboard ⭐**
Shows who invited the most members.
- Syntax Format: ```
f.invite leaderboard ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/invite leaderboard`

#### `f.invite reward_add`
**⭐ invite reward_add ⭐**
Defines an achievement role reward at an invite threshold.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.invite reward_add [threshold] [role]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/invite reward_add [threshold] [role]` (empty → panel/usage opens)
  - `threshold`: Minimum counted invites required
  - `role`: Role granted at this threshold

#### `f.invite reward_list`
**⭐ invite reward_list ⭐**
Lists the invite achievement role rewards.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.invite [reward_list|rewards] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `rewards`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/invite reward_list`

#### `f.invite reward_remove`
**⭐ invite reward_remove ⭐**
Removes an invite achievement role reward.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.invite reward_remove [threshold]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/invite reward_remove [threshold]` (empty → panel/usage opens)
  - `threshold`: Invite threshold to remove

#### `f.iq`
**🎮 iq 🎮**
Measure someone's IQ.
- Syntax Format: ```
f.iq [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `iq` ran; the result was shown.

#### `f.joingate`
**🛡️ JOINGATE 🛡️**
Checks new members at join: account age, avatar, name patterns and join spikes.
- Base Group Signature: ```json
f.joingate ```
- Available Subcommands: `joingate action` - Chooses whether blocked joins are held or kicked.
`joingate age` - Sets the minimum account age for joins.
`joingate avatar` - Turns the default-avatar filter on or off.
`joingate disable` - Turns the join gate off for this server.
`joingate enable` - Turns the join gate on for this server.
`joingate holdrole` - Sets the quarantine role given to held members.
`joingate holds` - Lists the members currently held by the join gate.
`joingate pattern` - Adds, removes or lists blocked name patterns.
`joingate release` - Releases a held member from the join gate.
`joingate spike` - Turns join-spike protection on or off and tunes it.
`joingate status` - Shows the current join gate settings.
`joingate verify` - Makes new members press a verify button in the gate channel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/joingate`
- **Example result (static fixture):**
  - **✅ Result**
  - - `joingate` ran; the result was shown.

#### `f.joingate action`
**🛡️ joingate action 🛡️**
Chooses whether blocked joins are held or kicked.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate action [value]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate action [value: held for moderator review|kicked from the server]` (empty → panel/usage opens)
  - `value`: What happens to a blocked join: hold or kick

#### `f.joingate age`
**🛡️ joingate age 🛡️**
Sets the minimum account age for joins.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate age <days>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate age <days>`
  - `days`: Minimum account age in days (0 turns the filter off)

#### `f.joingate avatar`
**🛡️ joingate avatar 🛡️**
Turns the default-avatar filter on or off.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate avatar [action]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate avatar [action: Enable|Disable]` (empty → panel/usage opens)
  - `action`: Enable or disable the filter

#### `f.joingate disable`
**🛡️ joingate disable 🛡️**
Turns the join gate off for this server.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate disable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate disable`

#### `f.joingate enable`
**🛡️ joingate enable 🛡️**
Turns the join gate on for this server.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate enable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate enable`

#### `f.joingate holdrole`
**🛡️ joingate holdrole 🛡️**
Sets the quarantine role given to held members.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate holdrole [role]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate holdrole [role]` (empty → panel/usage opens)
  - `role`: The held member to release

#### `f.joingate holds`
**🛡️ joingate holds 🛡️**
Lists the members currently held by the join gate.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate holds ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate holds`

#### `f.joingate pattern`
**🛡️ joingate pattern 🛡️**
Adds, removes or lists blocked name patterns.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate pattern [action] [pattern]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate pattern [action: Add pattern|Remove pattern|List patterns] [pattern]` (empty → panel/usage opens)
  - `action`: Add, remove or list name patterns
  - `pattern`: Name pattern to add or remove

#### `f.joingate release`
**🛡️ joingate release 🛡️**
Releases a held member from the join gate.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate release [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate release [member]` (empty → panel/usage opens)
  - `member`: The held member to release

#### `f.joingate spike`
**🛡️ joingate spike 🛡️**
Turns join-spike protection on or off and tunes it.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate spike [action] [threshold] [window] [pause]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate spike [action: Enable|Disable] [threshold] [window] [pause]` (empty → panel/usage opens)
  - `action`: Enable or disable the filter
  - `threshold`: Joins inside the window that trigger a pause
  - `window`: Spike window in seconds
  - `pause`: Pause duration in seconds

#### `f.joingate status`
**🛡️ joingate status 🛡️**
Shows the current join gate settings.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate status ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate status`

#### `f.joingate verify`
**🛡️ joingate verify 🛡️**
Makes new members press a verify button in the gate channel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.joingate verify [action] [channel] [role] [hold_seconds] [remind_seconds]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/joingate verify [action: Enable|Disable] [channel] [role] [hold_seconds] [remind_seconds]` (empty → panel/usage opens)
  - `action`: Enable or disable the filter
  - `channel`: Gate channel where the verify button is posted
  - `role`: Role granted after verification
  - `hold_seconds`: Seconds a new member may wait before verification expires (0 = never)
  - `remind_seconds`: Seconds after joining to send the single reminder DM (0 = no reminder)

#### `f.joke`
**🎮 joke 🎮**
Get a random joke.
- Syntax Format: ```
f.joke ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **😄 Joke**
  - - A random joke was sent.

#### `f.kanal`
**🔨 KANAL 🔨**
Manages channel commands (create, delete, nuke, slowmode)
- Base Group Signature: ```json
f.kanal ```
- Available Subcommands: `kanal nuke` - Resets a channel by cloning it and deleting the old one
`kanal olustur` - Creates a new text channel in the server
`kanal sil` - Permanently deletes the given text channel
`kanal slowmode` - Sets the channel slowmode delay

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/kanal`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `kanal` ran; the result was shown.

#### `f.kanal nuke`
**🔨 kanal nuke 🔨**
Resets a channel by cloning it and deleting the old one

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kanal nuke [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal nuke [channel]` (empty → panel/usage opens)
  - `channel`: Channel to reset (this channel if left empty)

#### `f.kanal olustur`
**🔨 kanal olustur 🔨**
Creates a new text channel in the server

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kanal [olustur|create_channel] <channel_name>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `create_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal olustur <channel_name>`
  - `channel_name`: Name of the text channel to create

#### `f.kanal sil`
**🔨 kanal sil 🔨**
Permanently deletes the given text channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kanal [sil|delete_channel] <channel>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `delete_channel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal sil <channel>`
  - `channel`: Text channel to delete

#### `f.kanal slowmode`
**🔨 kanal slowmode 🔨**
Sets the channel slowmode delay

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kanal [slowmode|yavasmod|slow] [seconds=0] [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kanal slowmode [seconds] [channel]` (empty → panel/usage opens)
  - `seconds`: Delay in seconds or 'off'
  - `channel`: Channel to apply the setting to (this channel if left empty)

#### `f.kayit`
**🔨 KAYIT 🔨**
Manages record commands (list, warnings, delete-warning)
- Base Group Signature: ```json
f.kayit ```
- Available Subcommands: `kayit liste` - Lists the server's moderation action history.
`kayit uyari-sil` - Deletes a single warning record from the system
`kayit uyarilar` - Lists a member's warning records

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/kayit`
- **Example result (static fixture):**
  - **📝 Registration**
  - - Moderation records group; use `kayit liste` for history and `kayit uyarilar` for warnings.

#### `f.kayit liste`
**🔨 kayit liste 🔨**
Lists the server's moderation action history.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kayit [liste|modlogs|history|modlog] [user] [limit=10] [donem=hepsi]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `modlogs` `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit liste [user] [limit] [donem: 7g|30g|hepsi]` (empty → panel/usage opens)
  - `user`: Only show records belonging to this member
  - `limit`: Number of records to show (at most 25)
  - `donem`: Period filter: 7g, 30g or hepsi (all)
- **Example result (static fixture):**
  - **📜 Mod Log — alex**
  - - **warn** • 2026-12-01 12:00
  - - › Moderator: deniz • Target: <@1003>
  - - › Reason: example reason
  - - Empty state: No records found.

#### `f.kayit uyari-sil`
**🔨 kayit uyari-sil 🔨**
Deletes a single warning record from the system

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kayit [uyari-sil|clearwarn] <warn_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `clearwarn`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit uyari-sil <warn_id>`
  - `warn_id`: ID of the warning to delete (#ID from the `/kayit uyarilar` output)

#### `f.kayit uyarilar`
**🔨 kayit uyarilar 🔨**
Lists a member's warning records

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kayit [uyarilar|warns|warnlist] [user]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `warns` `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kayit uyarilar [user]` (empty → panel/usage opens)
  - `user`: Member whose warnings will be listed (opens a selection panel if left empty)
- **Example result (static fixture):**
  - **📋 alex — Warnings (1 total)**
  - - **#7** — example reason
  - - › Moderator: deniz • 2026-12-01
  - - Empty state: This user has no warnings.

#### `f.kick`
**🔨 kick 🔨**
Kick a member from the server

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.kick [user] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/kick [user] [reason]` (empty → panel/usage opens)
  - `user`: Member to kick from the server (opens a selection panel if left empty)
  - `reason`: Reason for the action; written to the audit log
- **Example result (static fixture):**
  - **👢 Member kicked**
  - - alex was kicked from the server. Reason: example reason

#### `f.kiss`
**🎮 kiss 🎮**
Kiss someone.
- Syntax Format: ```
f.kiss [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `kiss` ran; the result was shown.

#### `f.language`
**⚙️ language ⚙️**
Open the language panel (ephemeral).
- Syntax Format: ```
f.[language|dil] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `dil`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/language`
- **Example result (static fixture):**
  - **🌐 Language**
  - - Your language preference was saved.

#### `f.laugh`
**🎮 laugh 🎮**
Laugh.
- Syntax Format: ```
f.laugh [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `laugh` ran; the result was shown.

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Shows the XP and voice-time leaderboards: /leaderboard xp or /leaderboard voice
- Base Group Signature: ```json
f.leaderboard ```
- Available Subcommands: `leaderboard voice` - Shows the voice-time leaderboard.
`leaderboard xp` - Shows the XP leaderboard.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/leaderboard`
- **Example result (static fixture):**
  - **🏆 Leaderboard**
  - - Usage: `/leaderboard xp` or `/leaderboard voice`

#### `f.leaderboard voice`
**⭐ leaderboard voice ⭐**
Shows the voice-time leaderboard.
- Syntax Format: ```
f.leaderboard voice ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/leaderboard voice`
- **Example result (static fixture):**
  - **🏆 Voice Time Leaderboard**
  - - **#1** deniz — `12h 30m`
  - - **#2** alex — `9h 15m`
  - - **#3** mayasem — `7h 05m`

#### `f.leaderboard xp`
**⭐ leaderboard xp ⭐**
Shows the XP leaderboard.
- Syntax Format: ```
f.leaderboard xp ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/leaderboard xp`
- **Example result (static fixture):**
  - **🏆 XP Leaderboard**
  - - **#1** mayasem — `1,250 XP`
  - - **#2** alex — `980 XP`
  - - **#3** deniz — `640 XP`

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.
- Base Group Signature: ```json
f.level ```
- Available Subcommands: `level add` - Manually adds XP to a member.
`level channel_remove` - Turns off level-up announcements.
`level channel_set` - Sets the channel for level-up announcements.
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
`level xp_rate_set` - Sets the server's per-message XP range.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/level`
- **Example result (static fixture):**
  - **⭐ Level system**
  - - Level settings shown.

#### `f.level add`
**⭐ level add ⭐**
Manually adds XP to a member.

🔒 Only server administrators can use this command.
- Syntax Format: ```
f.level add <member> <amount>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level add <member> <amount>`
  - `member`: Member to add XP to
  - `amount`: Amount of XP to add (greater than 0)

#### `f.level channel_remove`
**⭐ level channel_remove ⭐**
Turns off level-up announcements.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level channel_remove ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level channel_remove`

#### `f.level channel_set`
**⭐ level channel_set ⭐**
Sets the channel for level-up announcements.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level channel_set <channel>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level channel_set <channel>`
  - `channel`: Channel where level-up messages will be sent

#### `f.level ignore_add`
**⭐ level ignore_add ⭐**
Exempts a channel from XP gain.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level [ignore_add|ignore] [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level ignore_add [channel]` (empty → panel/usage opens)
  - `channel`: Channel to exempt from XP gain (empty = this channel)

#### `f.level ignore_remove`
**⭐ level ignore_remove ⭐**
Removes a channel's XP exemption.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level [ignore_remove|unignore] [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `unignore`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level ignore_remove [channel]` (empty → panel/usage opens)
  - `channel`: Channel whose XP exemption will be removed (empty = this channel)

#### `f.level multiplier_add`
**⭐ level multiplier_add ⭐**
Adds an XP multiplier to a role.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level multiplier_add <role> <multiplier>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_add <role> <multiplier>`
  - `role`: Role the multiplier applies to
  - `multiplier`: XP multiplier (greater than 0, e.g. 1.5)

#### `f.level multiplier_list`
**⭐ level multiplier_list ⭐**
Lists the defined XP multipliers.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level multiplier_list ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_list`

#### `f.level multiplier_remove`
**⭐ level multiplier_remove ⭐**
Removes a role's XP multiplier.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level multiplier_remove <role>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level multiplier_remove <role>`
  - `role`: Role whose multiplier will be removed

#### `f.level rank_bg`
**⭐ level rank_bg ⭐**
Creates a temporary link to change your rank background on the web.
- Syntax Format: ```
f.level rank_bg ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level rank_bg`

#### `f.level rank_color`
**⭐ level rank_color ⭐**
Changes your rank theme color.
- Syntax Format: ```
f.level rank_color <hex_code>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level rank_color <hex_code>`
  - `hex_code`: Theme color HEX code (e.g. #FF5733 or #F53)

#### `f.level remove`
**⭐ level remove ⭐**
Manually removes XP from a member.

🔒 Only server administrators can use this command.
- Syntax Format: ```
f.level remove <member> <amount>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level remove <member> <amount>`
  - `member`: Member to remove XP from
  - `amount`: Amount of XP to remove (greater than 0)

#### `f.level reward_add`
**⭐ level reward_add ⭐**
Defines a role reward for a level.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level [reward_add|add_reward|reward] [level] [role]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `add_reward` `reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_add [level] [role]` (empty → panel/usage opens)
  - `level`: Level at which the reward is granted
  - `role`: Role granted at this level
- **Example result (static fixture):**
  - **Role Reward Set**
  - - The reward for level **10** was set to <@&4003>.

#### `f.level reward_list`
**⭐ level reward_list ⭐**
Lists the defined level role rewards.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level [reward_list|rewards] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `rewards`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_list`
- **Example result (static fixture):**
  - **Level Role Rewards**
  - - • **Level 10** ➡️ <@&4003>
  - - • **Level 20** ➡️ <@&4002>

#### `f.level reward_remove`
**⭐ level reward_remove ⭐**
Removes a level's role reward.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level [reward_remove|remove_reward] [level]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `remove_reward`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level reward_remove [level]` (empty → panel/usage opens)
  - `level`: Level whose reward will be removed
- **Example result (static fixture):**
  - **Role Reward Removed**
  - - The role reward defined for level **10** was deleted.

#### `f.level xp_rate_set`
**⭐ level xp_rate_set ⭐**
Sets the server's per-message XP range.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.level xp_rate_set <min_xp> <max_xp>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/level xp_rate_set <min_xp> <max_xp>`
  - `min_xp`: Minimum XP earned per message
  - `max_xp`: Maximum XP earned per message

#### `f.lick`
**🎮 lick 🎮**
Lick someone.
- Syntax Format: ```
f.lick [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `lick` ran; the result was shown.

#### `f.log`
**⚙️ LOG ⚙️**
Opens the log system setup panel. Channels & switches are also in the web panel.
- Base Group Signature: ```json
f.log ```
- Available Subcommands: `log app` - Toggle for the application logs switches (subcommands: accept/create/reject).
`log invite` - Toggle for the invite logs switches (subcommands: create/use).
`log mod` - Toggle for the moderator logs switches (subcommands: channel/msg/role).
`log oda` - Toggle for the room logs switches (subcommands: create/delete/update).
`log role` - Toggle for the role logs switches (subcommands: add/remove).
`log server` - Toggle for the server logs switches (subcommands: emoji/perm/role/update).
`log set` - Sets the channel for a log type (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
`log text` - Toggle for the message logs switches (subcommands: delete/edit).
`log ticket` - Toggle for the ticket logs switches (subcommands: close/create).
`log voice` - Toggle for the voice logs switches (subcommands: camera/join/stream/switch).
`log warn` - Toggle for the warning logs switches (subcommands: add/remove).

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `log` ran; the result was shown.

#### `f.log app`
**⚙️ LOG APP ⚙️**
Toggle for the application logs switches (subcommands: accept/create/reject).
- Base Group Signature: ```json
f.log app ```
- Available Subcommands: `log app accept` - Application accepted switch — turn on/off. Accepted values: `on`/`off`.
`log app create` - Application created switch — turn on/off. Accepted values: `on`/`off`.
`log app reject` - Application rejected switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log app accept`
**⚙️ log app accept ⚙️**
Application accepted switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log app accept <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log app create`
**⚙️ log app create ⚙️**
Application created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log app create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log app reject`
**⚙️ log app reject ⚙️**
Application rejected switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log app reject <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log invite`
**⚙️ LOG INVITE ⚙️**
Toggle for the invite logs switches (subcommands: create/use).
- Base Group Signature: ```json
f.log invite ```
- Available Subcommands: `log invite create` - Invite created switch — turn on/off. Accepted values: `on`/`off`.
`log invite use` - Invite used switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log invite create`
**⚙️ log invite create ⚙️**
Invite created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log invite create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log invite use`
**⚙️ log invite use ⚙️**
Invite used switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log invite use <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod`
**⚙️ LOG MOD ⚙️**
Toggle for the moderator logs switches (subcommands: channel/msg/role).
- Base Group Signature: ```json
f.log mod ```
- Available Subcommands: `log mod avatar` - No description.
`log mod channel` - Staff channel create/delete switch — turn on/off. Accepted values: `on`/`off`.
`log mod msg` - Staff deleting someone else's message switch — turn on/off. Accepted values: `on`/`off`.
`log mod nick` - No description.
`log mod role` - Staff role grant/remove switch — turn on/off. Accepted values: `on`/`off`.
`log mod thread` - No description.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log mod avatar`
**⚙️ log mod avatar ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.log mod avatar <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod channel`
**⚙️ log mod channel ⚙️**
Staff channel create/delete switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log mod channel <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod msg`
**⚙️ log mod msg ⚙️**
Staff deleting someone else's message switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log mod msg <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod nick`
**⚙️ log mod nick ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.log mod nick <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod role`
**⚙️ log mod role ⚙️**
Staff role grant/remove switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log mod role <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log mod thread`
**⚙️ log mod thread ⚙️**
No comprehensive description provided.
- Syntax Format: ```
f.log mod thread <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log oda`
**⚙️ LOG ODA ⚙️**
Toggle for the room logs switches (subcommands: create/delete/update).
- Base Group Signature: ```json
f.log oda ```
- Available Subcommands: `log oda create` - Room created switch — turn on/off. Accepted values: `on`/`off`.
`log oda delete` - Room deleted switch — turn on/off. Accepted values: `on`/`off`.
`log oda update` - Room updated switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log oda create`
**⚙️ log oda create ⚙️**
Room created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log oda create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log oda delete`
**⚙️ log oda delete ⚙️**
Room deleted switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log oda delete <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log oda update`
**⚙️ log oda update ⚙️**
Room updated switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log oda update <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log role`
**⚙️ LOG ROLE ⚙️**
Toggle for the role logs switches (subcommands: add/remove).
- Base Group Signature: ```json
f.log role ```
- Available Subcommands: `log role add` - Role granted switch — turn on/off. Accepted values: `on`/`off`.
`log role remove` - Role removed switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log role add`
**⚙️ log role add ⚙️**
Role granted switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log role add <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log role remove`
**⚙️ log role remove ⚙️**
Role removed switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log role remove <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server`
**⚙️ LOG SERVER ⚙️**
Toggle for the server logs switches (subcommands: emoji/perm/role/update).
- Base Group Signature: ```json
f.log server ```
- Available Subcommands: `log server emoji` - Emoji add/remove switch — turn on/off. Accepted values: `on`/`off`.
`log server perm` - Channel permission updates switch — turn on/off. Accepted values: `on`/`off`.
`log server role` - Server role create/delete switch — turn on/off. Accepted values: `on`/`off`.
`log server update` - Server settings switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log server emoji`
**⚙️ log server emoji ⚙️**
Emoji add/remove switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log server emoji <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server perm`
**⚙️ log server perm ⚙️**
Channel permission updates switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log server perm <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server role`
**⚙️ log server role ⚙️**
Server role create/delete switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log server role <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log server update`
**⚙️ log server update ⚙️**
Server settings switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log server update <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log set`
**⚙️ log set ⚙️**
Sets the channel for a log type (types: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
- Syntax Format: ```
f.log set <log_type> <channel>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - ✅ **Mod Log** channel successfully set to <#2003>.
  - - Type: mod (Mod) → Channel: #mod-log

#### `f.log text`
**⚙️ LOG TEXT ⚙️**
Toggle for the message logs switches (subcommands: delete/edit).
- Base Group Signature: ```json
f.log text ```
- Available Subcommands: `log text delete` - Deleted message switch — turn on/off. Accepted values: `on`/`off`.
`log text edit` - Edited message switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log text delete`
**⚙️ log text delete ⚙️**
Deleted message switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log text delete <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log text edit`
**⚙️ log text edit ⚙️**
Edited message switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log text edit <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log ticket`
**⚙️ LOG TICKET ⚙️**
Toggle for the ticket logs switches (subcommands: close/create).
- Base Group Signature: ```json
f.log ticket ```
- Available Subcommands: `log ticket close` - Ticket closed switch — turn on/off. Accepted values: `on`/`off`.
`log ticket create` - Ticket created switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log ticket close`
**⚙️ log ticket close ⚙️**
Ticket closed switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log ticket close <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log ticket create`
**⚙️ log ticket create ⚙️**
Ticket created switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log ticket create <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice`
**⚙️ LOG VOICE ⚙️**
Toggle for the voice logs switches (subcommands: camera/join/stream/switch).
- Base Group Signature: ```json
f.log voice ```
- Available Subcommands: `log voice camera` - Camera switch — turn on/off. Accepted values: `on`/`off`.
`log voice join` - Voice join/leave switch — turn on/off. Accepted values: `on`/`off`.
`log voice stream` - Stream switch — turn on/off. Accepted values: `on`/`off`.
`log voice switch` - Channel switch switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log voice camera`
**⚙️ log voice camera ⚙️**
Camera switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log voice camera <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice join`
**⚙️ log voice join ⚙️**
Voice join/leave switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log voice join <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice stream`
**⚙️ log voice stream ⚙️**
Stream switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log voice stream <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log voice switch`
**⚙️ log voice switch ⚙️**
Channel switch switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log voice switch <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log warn`
**⚙️ LOG WARN ⚙️**
Toggle for the warning logs switches (subcommands: add/remove).
- Base Group Signature: ```json
f.log warn ```
- Available Subcommands: `log warn add` - Warn added switch — turn on/off. Accepted values: `on`/`off`.
`log warn remove` - Warn removed switch — turn on/off. Accepted values: `on`/`off`.

*Type f.help <command> [subcommand] for detailed parameter instructions.*

#### `f.log warn add`
**⚙️ log warn add ⚙️**
Warn added switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log warn add <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.log warn remove`
**⚙️ log warn remove ⚙️**
Warn removed switch — turn on/off. Accepted values: `on`/`off`.
- Syntax Format: ```
f.log warn remove <state>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.love`
**🎮 love 🎮**
Measures the love between two users.
- Syntax Format: ```
f.love [user] [user2]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `love` ran; the result was shown.

#### `f.market`
**💰 MARKET 💰**
Lists the items in the economy shop.
- Base Group Signature: ```json
f.[market|shop|store] ```
- Available Subcommands: `market buy` - Buys an item from the shop.
`market sell` - Sells an item from your inventory.

- Shortcut Aliases: `shop` `store`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/market`
- **Example result (static fixture):**
  - **🛒 Server Shop**
  - - Buy gear, shields, perks and more.
  - - Fishing Rod 🎣 — 500 coins (`ID: fishing_rod`)
  - - Steel Pickaxe ⛏️ — 2,000 coins (`ID: pickaxe`)
  - - Gold Bank Card 💳 — 3.000 coins (`ID: bank_card`)

#### `f.market buy`
**💰 market buy 💰**
Buys an item from the shop.
- Syntax Format: ```
f.market buy [esya]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/market buy [esya]` (empty → panel/usage opens)
  - `esya`: Item to buy (ID from the market list; e.g. fishing_rod)
- **Example result (static fixture):**
  - **🛒 Purchase Complete**
  - - **Fishing Rod 🎣** purchased.
  - - 🪙 Wallet: `750` coins

#### `f.market sell`
**💰 market sell 💰**
Sells an item from your inventory.
- Syntax Format: ```
f.market sell [esya] [adet=1]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/market sell [esya] [adet]` (empty → panel/usage opens)
  - `esya`: Item to sell
  - `adet`: Quantity to sell: number or all

#### `f.meme`
**🎮 meme 🎮**
Get a random meme from Reddit.
- Syntax Format: ```
f.meme ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/meme`
- **Example result (static fixture):**
  - **😂 Meme**
  - - A random meme was sent.

#### `f.mock`
**🎮 mock 🎮**
Mock a user's message.
- Syntax Format: ```
f.mock [message]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `mock` ran; the result was shown.

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `history` `modlog`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📜 Mod Log — alex**
  - - **warn** • 2026-12-01 12:00
  - - › Moderator: deniz • Target: <@1003>
  - - › Reason: example reason
  - - Empty state: No records found.

#### `f.modpanel`
**🔨 modpanel 🔨**
Opens the button moderator control panel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[modpanel|mod_panel] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `mod_panel`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/modpanel`
- **Example result (static fixture):**
  - **🛡️ Moderator Control Panel**
  - - Button panel opened; actions pass through member selection and confirmation.

#### `f.nsfw`
**🔞 NSFW 🔞**
Groups the 18+ content commands; all return a joke response
- Base Group Signature: ```json
f.nsfw ```
- Available Subcommands: `nsfw bdsm` - Requests the BDSM category (returns a joke response)
`nsfw feet` - Requests the feet category (returns a joke response)
`nsfw hentai` - Requests the hentai category (returns a joke response)
`nsfw rule34` - Searches rule34 (returns a joke response)

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/nsfw`
- **Example result (static fixture):**
  - **✅ Result**
  - - `nsfw` ran; the result was shown.

#### `f.nsfw bdsm`
**🔞 nsfw bdsm 🔞**
Requests the BDSM category (returns a joke response)
- Syntax Format: ```
f.nsfw bdsm ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/nsfw bdsm`

#### `f.nsfw feet`
**🔞 nsfw feet 🔞**
Requests the feet category (returns a joke response)
- Syntax Format: ```
f.nsfw feet ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/nsfw feet`

#### `f.nsfw hentai`
**🔞 nsfw hentai 🔞**
Requests the hentai category (returns a joke response)
- Syntax Format: ```
f.nsfw hentai ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/nsfw hentai`

#### `f.nsfw rule34`
**🔞 nsfw rule34 🔞**
Searches rule34 (returns a joke response)
- Syntax Format: ```
f.nsfw rule34 ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/nsfw rule34`

#### `f.nuke`
**🔨 nuke 🔨**
Resets a channel by cloning it and deleting the old one

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.nuke [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **☢️ Channel recreated**
  - - The #genel channel was deleted and recreated.

#### `f.oneripanel`
**💡 oneripanel 💡**
Opens a panel to list pending suggestions in a select menu and approve, reject or consider them.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[oneripanel|suggestpanel] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `suggestpanel`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `oneripanel` ran; the result was shown.

#### `f.owner`
**⚙️ OWNER ⚙️**
Bot owner admin commands (economy balance, bans).
- Base Group Signature: ```json
f.owner ```
- Available Subcommands: `owner ban` - Ban or unban a user in the eco or bot system.
`owner eco-give` - Adds economy balance to a user.
`owner eco-take` - Removes economy balance from a user.
`owner intent-summary` - Shows the top missed intents counted by Phase 0 (owners only).

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/owner`
- **Example result (static fixture):**
  - **✅ Result**
  - - `owner` ran; the result was shown.

#### `f.owner ban`
**⚙️ owner ban ⚙️**
Ban or unban a user in the eco or bot system.
- Syntax Format: ```
f.owner ban [target] [system=eco] [action=ban]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/owner ban [target] [system: eco|bot] [action: ban|unban]` (empty → panel/usage opens)
  - `target`: Target user (pick from the server)
  - `system`: Ban system: eco or bot
  - `action`: ban or unban

#### `f.owner eco-give`
**⚙️ owner eco-give ⚙️**
Adds economy balance to a user.
- Syntax Format: ```
f.owner [eco-give|ecogive|mint] [target] [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ecogive` `mint`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/owner eco-give [target] [amount]` (empty → panel/usage opens)
  - `target`: Target user (pick from the server)
  - `amount`: Amount to add (whole number greater than 0)

#### `f.owner eco-take`
**⚙️ owner eco-take ⚙️**
Removes economy balance from a user.
- Syntax Format: ```
f.owner [eco-take|ecotake] [target] [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ecotake`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/owner eco-take [target] [amount]` (empty → panel/usage opens)
  - `target`: Target user (pick from the server)
  - `amount`: Amount to remove (whole number greater than 0)

#### `f.owner intent-summary`
**⚙️ owner intent-summary ⚙️**
Shows the top missed intents counted by Phase 0 (owners only).
- Syntax Format: ```
f.owner intent-summary ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/owner intent-summary`

#### `f.owners`
**🔧 owners 🔧**
Lists the bot owners.
- Syntax Format: ```
f.owners ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `owners` ran; the result was shown.

#### `f.ozelkomut`
**⌨️ OZELKOMUT ⌨️**
Defines static reply triggers (prefix-only, never slash commands); manage them with ekle, sil and liste. Variables: {user} (member mention), {username} (display name), {server} (server name), {channel} (channel mention), {args} (what is typed after the trigger). Unknown placeholders stay literal.
- Base Group Signature: ```json
f.ozelkomut ```
- Available Subcommands: `ozelkomut ekle` - Defines a static reply for a prefix trigger word.
`ozelkomut liste` - Lists the static reply triggers defined on this server.
`ozelkomut sil` - Deletes a static reply trigger from this server.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ozelkomut`
- **Example result (static fixture):**
  - **✅ Result**
  - - `ozelkomut` ran; the result was shown.

#### `f.ozelkomut ekle`
**⌨️ ozelkomut ekle ⌨️**
Defines a static reply for a prefix trigger word.
- Syntax Format: ```
f.ozelkomut ekle <trigger> [rest]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ozelkomut ekle <trigger> [rest]` (empty → panel/usage opens)
  - `trigger`: …
  - `rest`: …

#### `f.ozelkomut liste`
**⌨️ ozelkomut liste ⌨️**
Lists the static reply triggers defined on this server.
- Syntax Format: ```
f.ozelkomut liste ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ozelkomut liste`

#### `f.ozelkomut sil`
**⌨️ ozelkomut sil ⌨️**
Deletes a static reply trigger from this server.
- Syntax Format: ```
f.ozelkomut sil <trigger>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ozelkomut sil <trigger>`
  - `trigger`: …

#### `f.panel`
**🧭 panel 🧭**
Shows the web panel (dashboard) address.
- Syntax Format: ```
f.panel ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/panel`
- **Example result (static fixture):**
  - **✅ Result**
  - - `panel` ran; the result was shown.

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Manages web panel access permissions (prefix).
- Base Group Signature: ```json
f.[panel-permission|panel-yetki] ```
- Available Subcommands: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Shortcut Aliases: `panel-yetki`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `panel-permission` ran; the result was shown.

#### `f.panel-permission add`
**🛡️ panel-permission add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.panel-permission [add|ekle] <hedef> [seviye=read]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission list`
**🛡️ panel-permission list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.panel-permission [list|listele] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `listele`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission remove`
**🛡️ panel-permission remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.panel-permission [remove|sil] <hedef>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `sil`
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.panic-lock`
**🛡️ panic-lock 🛡️**
Immediately panic-locks this server (owner only).
- Syntax Format: ```
f.panic-lock ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/panic-lock`
- **Example result (static fixture):**
  - **✅ Result**
  - - `panic-lock` ran; the result was shown.

#### `f.panic-unlock`
**🛡️ panic-unlock 🛡️**
Releases the panic lock (owner only).
- Syntax Format: ```
f.panic-unlock ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/panic-unlock`
- **Example result (static fixture):**
  - **✅ Result**
  - - `panic-unlock` ran; the result was shown.

#### `f.pat`
**🎮 pat 🎮**
Pat someone.
- Syntax Format: ```
f.pat [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `pat` ran; the result was shown.

#### `f.pay`
**💰 pay 💰**
Sends money to another member.
- Syntax Format: ```
f.[pay|give] [kullanici] [miktar]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `give`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/pay [kullanici] [miktar]` (empty → panel/usage opens)
  - `kullanici`: Member to send money to
  - `miktar`: Amount of coin to send
- **Example result (static fixture):**
  - **💸 Payment sent**
  - - The amount was transferred to the other user.

#### `f.perk`
**💰 PERK 💰**
Manages your purchased economy perks.
- Base Group Signature: ```json
f.perk ```
- Available Subcommands: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/perk`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `perk` ran; the result was shown.

#### `f.perk color`
**💰 perk color 💰**
Changes the color of your top role.
- Syntax Format: ```
f.perk color [renk]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/perk color [renk]` (empty → panel/usage opens)
  - `renk`: New color, e.g. #ff0000

#### `f.perk title`
**💰 perk title 💰**
Customizes your balance title.
- Syntax Format: ```
f.perk title [baslik]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/perk title [baslik]` (empty → panel/usage opens)
  - `baslik`: Title shown on the balance embed (max 50 characters)

#### `f.ping`
**🔧 ping 🔧**
Measures the bot's response latency.
- Syntax Format: ```
f.ping ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ping`
- **Example result (static fixture):**
  - **🏓 Pong!**
  - - Bot latency: `42 ms`

#### `f.poke`
**🎮 poke 🎮**
Poke someone.
- Syntax Format: ```
f.poke [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `poke` ran; the result was shown.

#### `f.poll`
**📊 POLL 📊**
Button-voting poll: question | option1 | option2 (optional leading duration).
- Base Group Signature: ```json
f.[poll|anket] [text]```
- Available Subcommands: `poll end` - Ends or cancels an active poll early (creator or moderators).
`poll list` - Lists the active polls on this server.

- Shortcut Aliases: `anket`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/poll [text]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **✅ Result**
  - - `poll` ran; the result was shown.

#### `f.poll end`
**📊 poll end 📊**
Ends or cancels an active poll early (creator or moderators).
- Syntax Format: ```
f.poll end [message_id]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/poll end [message_id]` (empty → panel/usage opens)
  - `message_id`: Message ID of the poll to end

#### `f.poll list`
**📊 poll list 📊**
Lists the active polls on this server.
- Syntax Format: ```
f.poll list ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/poll list`

#### `f.punch`
**🎮 punch 🎮**
Punch someone.
- Syntax Format: ```
f.punch [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `punch` ran; the result was shown.

#### `f.purge`
**🔨 purge 🔨**
Bulk-deletes the given number of messages from the channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.purge [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/purge [amount]` (empty → panel/usage opens)
  - `amount`: Number of messages to delete (1-500; opens a panel if left empty)
- **Example result (static fixture):**
  - **🧹 Cleanup complete**
  - - 25 messages were deleted in #genel.

#### `f.quote`
**🎮 quote 🎮**
Turns a replied-to message into an elegant quote card.
- Syntax Format: ```
f.quote [link]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/quote [link]` (empty → panel/usage opens)
  - `link`: Link to the message to quote (optional)
- **Example result (static fixture):**
  - **🎮 Result**
  - - `quote` ran; the result was shown.

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
- Base Group Signature: ```json
f.[rage|ragebait|rb] [member] [amount=5]```
- Available Subcommands: `rage add` - Adds ragebait points to a user.
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user.
`rage set` - Sets a member's rage points to the specified value.

- Shortcut Aliases: `ragebait` `rb`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/rage [member] [amount]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **🎮 Result**
  - - `rage` ran; the result was shown.

#### `f.rage add`
**🎮 rage add 🎮**
Adds ragebait points to a user.
- Syntax Format: ```
f.rage [add|ver] [member] [amount=5]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ver`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage add <uye> [miktar]` (empty → panel/usage opens)
  - `uye`: Member receiving points
  - `miktar`: Points to add, default 5

#### `f.rage list`
**🎮 rage list 🎮**
List the configured items.
- Syntax Format: ```
f.rage list ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage list`

#### `f.rage remove`
**🎮 rage remove 🎮**
Removes rage points from a user.
- Syntax Format: ```
f.rage remove [member] [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage remove <uye> <miktar>`
  - `uye`: Member losing points
  - `miktar`: Points to remove

#### `f.rage set`
**🎮 rage set 🎮**
Sets a member's rage points to the specified value.
- Syntax Format: ```
f.rage set [member] [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rage set <uye> <miktar>`
  - `uye`: Member whose points are set
  - `miktar`: The new point value

#### `f.rank`
**⭐ rank ⭐**
Shows a member's level card.
- Syntax Format: ```
f.rank [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rank [member]` (empty → panel/usage opens)
  - `member`: Member whose level card to show (empty = you)
- **Example result (static fixture):**
  - **⭐ Level card**
  - - alex — Level 4
  - - XP Progress: `320 / 500 XP — 180 left`

#### `f.rep`
**🏅 REP 🏅**
Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`
- Base Group Signature: ```json
f.rep [member]```
- Available Subcommands: `rep count` - Show a member's rep total.
`rep leaderboard` - Show the rep leaderboard.
`rep reward_add` - Set a rep threshold role reward (Manage Server).
`rep reward_list` - List rep threshold role rewards (Manage Server).
`rep reward_remove` - Remove a rep threshold role reward (Manage Server).

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/rep [member]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **✅ Result**
  - - `rep` ran; the result was shown.

#### `f.rep count`
**🏅 rep count 🏅**
Show a member's rep total. Usage: `{prefix}rep count [@member]`
- Syntax Format: ```
f.rep count [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rep count [member]` (empty → panel/usage opens)
  - `member`: …

#### `f.rep leaderboard`
**🏅 rep leaderboard 🏅**
Show the rep leaderboard. Usage: `{prefix}rep leaderboard`
- Syntax Format: ```
f.rep leaderboard ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rep leaderboard`

#### `f.rep reward_add`
**🏅 rep reward_add 🏅**
Set a rep threshold role reward. Usage: `{prefix}rep reward_add <threshold> <@role>`
- Syntax Format: ```
f.rep reward_add [threshold] [role]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rep reward_add [threshold] [role]` (empty → panel/usage opens)
  - `threshold`: …
  - `role`: …

#### `f.rep reward_list`
**🏅 rep reward_list 🏅**
List the rep threshold role rewards. Usage: `{prefix}rep reward_list`
- Syntax Format: ```
f.rep reward_list ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rep reward_list`

#### `f.rep reward_remove`
**🏅 rep reward_remove 🏅**
Remove a rep threshold role reward. Usage: `{prefix}rep reward_remove <threshold>`
- Syntax Format: ```
f.rep reward_remove [threshold]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rep reward_remove [threshold]` (empty → panel/usage opens)
  - `threshold`: …

#### `f.restore`
**🛡️ restore 🛡️**
Recreates deleted roles, categories and channels from the snapshot (owner only).
- Syntax Format: ```
f.restore ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/restore`
- **Example result (static fixture):**
  - **✅ Result**
  - - `restore` ran; the result was shown.

#### `f.roll`
**🎮 roll 🎮**
Roll a dice.
- Syntax Format: ```
f.[roll|dice] [sides=6]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `dice`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/roll [yuz]` (empty → panel/usage opens)
  - `yuz`: Number of dice sides, at least 2 (default 6)
- **Example result (static fixture):**
  - **🎲 Roll**
  - - Rolled **42**.

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Set up the private voice room system.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[room-setup|oda|oda-kurulum] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `oda` `oda-kurulum`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎙️ Private Voice Room Setup**
  - - Use **Quick Setup** to create the required category and channel instantly.
  - - To configure an existing voice channel, use the **Set Existing Channel** button.
  - - Quick Setup: The category and the `➕ Create Room` hub channel are created automatically.
  - - Existing Channel: You can select a ready voice channel as the hub.
  - - ✅ Custom setup complete!

#### `f.rps`
**🎮 rps 🎮**
Play Rock Paper Scissors.
- Syntax Format: ```
f.rps [choice]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/rps <secim: Rock 🪨|Paper 📄|Scissors ✂️>`
  - `secim`: Your choice
- **Example result (static fixture):**
  - **✂️ Rock paper scissors**
  - - You won!

#### `f.say`
**🎮 say 🎮**
Make the bot say something.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.say [target] [message]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/say <mesaj> [hedef]` (empty → panel/usage opens)
  - `mesaj`: The message text to send
  - `hedef`: Sends the message with this member's name and avatar
- **Example result (static fixture):**
  - **💬 Message**
  - - Your text was posted to the channel.

#### `f.ses`
**🔨 SES 🔨**
Manages voice channel commands (mute, deafen, move, etc.)
- Base Group Signature: ```json
f.ses ```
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
  - - `ses` ran; the result was shown.

#### `f.ses deafen`
**🔨 ses deafen 🔨**
Deafens a member in a voice channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ses [deafen|vdeafen] <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `vdeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses deafen <user> [reason]` (empty → panel/usage opens)
  - `user`: Member to deafen
  - `reason`: Reason for the action; written to the audit log

#### `f.ses disconnect`
**🔨 ses disconnect 🔨**
Disconnects a member from their voice channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ses [disconnect|vdisconnect] <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `vdisconnect`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses disconnect <user> [reason]` (empty → panel/usage opens)
  - `user`: Member to disconnect from the voice channel
  - `reason`: Reason for the action; written to the audit log

#### `f.ses move`
**🔨 ses move 🔨**
Moves a member to another voice channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ses [move|vmove] <user> <channel> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `vmove`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses move <user> <channel> [reason]` (empty → panel/usage opens)
  - `user`: Member to move
  - `channel`: Target voice channel
  - `reason`: Reason for the action; written to the audit log

#### `f.ses mute`
**🔨 ses mute 🔨**
Mutes a member in a voice channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ses [mute|vmute] <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `vmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses mute <user> [reason]` (empty → panel/usage opens)
  - `user`: Member to mute in the voice channel
  - `reason`: Reason for the action; written to the audit log

#### `f.ses undeafen`
**🔨 ses undeafen 🔨**
Removes a member's voice deafen

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ses [undeafen|vundeafen] <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `vundeafen`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses undeafen <user> [reason]` (empty → panel/usage opens)
  - `user`: Member whose deafen will be removed
  - `reason`: Reason for the action; written to the audit log

#### `f.ses unmute`
**🔨 ses unmute 🔨**
Removes a member's voice mute

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ses [unmute|vunmute] <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `vunmute`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ses unmute <user> [reason]` (empty → panel/usage opens)
  - `user`: Member whose voice mute will be removed
  - `reason`: Reason for the action; written to the audit log

#### `f.setup`
**⚙️ SETUP ⚙️**
Opens the server setup and management panel. Many settings are also in the web panel.
- Base Group Signature: ```json
f.setup ```
- Available Subcommands: `setup sync-roles` - Syncs member roles with the database.
`setup welcome-card` - Uploads the welcome/goodbye card background using a one-time token from the web panel.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/setup`
- **Example result (static fixture):**
  - **⚙️ Kumiho System Setup Menu**
  - - Pick a system to open its settings.

#### `f.setup sync-roles`
**⚙️ setup sync-roles ⚙️**
Syncs member roles with the database.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.setup sync-roles ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/setup sync-roles`

#### `f.setup welcome-card`
**⚙️ setup welcome-card ⚙️**
Uploads the welcome/goodbye card background using a one-time token from the web panel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.setup welcome-card <token> [image (upload a file)]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/setup welcome-card <token> [image]` (empty → panel/usage opens)
  - `token`: One-time token minted in the web panel (Settings -> Welcome)
  - `image`: Background image (PNG, JPG, WEBP or GIF, up to 5MB)

#### `f.slap`
**🎮 slap 🎮**
Slap someone.
- Syntax Format: ```
f.slap [member] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `slap` ran; the result was shown.

#### `f.slowmode`
**🔨 slowmode 🔨**
Sets the channel slowmode delay

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[slowmode|yavasmod|slow] [seconds=0] [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `yavasmod` `slow`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⏳ Slowmode enabled**
  - - Message interval in #genel is now 5 seconds.

#### `f.snapshot`
**🛡️ snapshot 🛡️**
Stores a recovery image of this server's structure (owner only).
- Syntax Format: ```
f.snapshot ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/snapshot`
- **Example result (static fixture):**
  - **✅ Result**
  - - `snapshot` ran; the result was shown.

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Base Group Signature: ```json
f.social ```
- Available Subcommands: `social divorce` - Ends your marriage.
`social marry` - Proposes marriage to a member.
`social rob` - Attempts to rob another member.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/social`
- **Example result (static fixture):**
  - **💰 Economy**
  - - `social` ran; the result was shown.

#### `f.social divorce`
**💰 social divorce 💰**
Ends your marriage.
- Syntax Format: ```
f.social divorce ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social divorce`

#### `f.social marry`
**💰 social marry 💰**
Proposes marriage to a member.
- Syntax Format: ```
f.social marry [kullanici]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social marry [kullanici]` (empty → panel/usage opens)
  - `kullanici`: Member to propose to

#### `f.social rob`
**💰 social rob 💰**
Attempts to rob another member.
- Syntax Format: ```
f.social [rob|steal] [kullanici]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `steal`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/social rob [kullanici]` (empty → panel/usage opens)
  - `kullanici`: Member to rob

#### `f.softban`
**🔨 softban 🔨**
Bans a member, deletes their recent messages, then instantly unbans

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.softban [user] [days=7] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🧹 Member soft-banned**
  - - alex was banned and their recent messages were deleted.

#### `f.starboard`
**⭐ STARBOARD ⭐**
Show the starboard settings. Usage: `{prefix}starboard`
- Base Group Signature: ```json
f.starboard ```
- Available Subcommands: `starboard channel` - Set the starboard channel.
`starboard disable` - Disable the starboard.
`starboard threshold` - Set the ⭐ threshold.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/starboard`
- **Example result (static fixture):**
  - **✅ Result**
  - - `starboard` ran; the result was shown.

#### `f.starboard channel`
**⭐ starboard channel ⭐**
Set the starboard channel. Usage: `{prefix}starboard channel <#channel>`
- Syntax Format: ```
f.starboard channel <channel>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/starboard channel <channel>`
  - `channel`: …

#### `f.starboard disable`
**⭐ starboard disable ⭐**
Disable the starboard. Usage: `{prefix}starboard disable`
- Syntax Format: ```
f.starboard disable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/starboard disable`

#### `f.starboard threshold`
**⭐ starboard threshold ⭐**
Set the ⭐ threshold. Usage: `{prefix}starboard threshold <count>`
- Syntax Format: ```
f.starboard threshold <threshold>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/starboard threshold <threshold>`
  - `threshold`: …

#### `f.suggest`
**💡 SUGGEST 💡**
Suggestion system: panel, channel setup and suggestion review commands. With text it submits your suggestion; bare `/suggest` opens the setup panel for admins and the usage hint for members.
- Base Group Signature: ```json
f.[suggest|oneri] [text]```
- Available Subcommands: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest logchannel` - Sets the suggestion decision log channel
`suggest send` - Submits a new suggestion to the server.

- Shortcut Aliases: `oneri`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/suggest [text]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **💡 Suggestion**
  - - Your suggestion was posted in the suggestion channel.

#### `f.suggest approve`
**💡 suggest approve 💡**
Approves a suggestion.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.suggest approve [suggestion_id] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest approve [suggestion_id] [reason]` (empty → panel/usage opens)
  - `suggestion_id`: Number of the suggestion to approve (suggestions appear as you type)
  - `reason`: Staff note shown to the suggestion owner (optional)
- **Example result (static fixture):**
  - ✅ **Suggestion Status Updated**
  - - Suggestion #1 is now marked as **✅ Approved**.

#### `f.suggest channel`
**💡 suggest channel 💡**
Sets the server's suggestion channel.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.suggest channel [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest channel [channel]` (empty → panel/usage opens)
  - `channel`: Text channel to use as the suggestion board
- **Example result (static fixture):**
  - ✅ **Suggestion Channel Set**
  - - The suggestion board is now the <#2001> channel.
  - - Channel: <#2001>

#### `f.suggest consider`
**💡 suggest consider 💡**
Takes a suggestion under consideration.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.suggest consider [suggestion_id] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest consider [suggestion_id] [reason]` (empty → panel/usage opens)
  - `suggestion_id`: Number of the suggestion to take under consideration
  - `reason`: Note shown to the suggestion owner (optional)
- **Example result (static fixture):**
  - ✅ **Suggestion Status Updated**
  - - Suggestion #1 is now marked as **🔵 Under Consideration**.

#### `f.suggest deny`
**💡 suggest deny 💡**
Rejects a suggestion.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.suggest deny [suggestion_id] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest deny [suggestion_id] [reason]` (empty → panel/usage opens)
  - `suggestion_id`: Number of the suggestion to reject (suggestions appear as you type)
  - `reason`: Rejection reason shown to the suggestion owner (optional)
- **Example result (static fixture):**
  - ✅ **Suggestion Status Updated**
  - - Suggestion #1 is now marked as **❌ Rejected**.

#### `f.suggest logchannel`
**💡 suggest logchannel 💡**
Sets the suggestion decision log channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.suggest logchannel [channel]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest logchannel [channel]` (empty → panel/usage opens)
  - `channel`: Text channel that receives decision records

#### `f.suggest send`
**💡 suggest send 💡**
Submits a new suggestion to the server.
- Syntax Format: ```
f.suggest [send|gonder] <metin>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `gonder`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/suggest send <metin>`
  - `metin`: Suggestion text
- **Example result (static fixture):**
  - **✅ Your Suggestion Was Sent**
  - - Suggestion #1 was published in the <#2001> channel. You can vote with 👍 / 👎.

#### `f.sync`
**⚙️ sync ⚙️**
Syncs slash commands to this server.
- Syntax Format: ```
f.sync ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/sync`
- **Example result (static fixture):**
  - **✅ Result**
  - - `sync` ran; the result was shown.

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Syncs user roles with the database (legacy prefix path).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[sync_roles|rol_senkronize|rolesync] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `rol_senkronize` `rolesync`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `sync_roles` ran; the result was shown.

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Removes economy balance from a user (legacy prefix path).
- Syntax Format: ```
f.[takemoney|ecotake] [target] [amount]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ecotake`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Result**
  - - `takemoney` ran; the result was shown.

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.
- Base Group Signature: ```json
f.[ticket|bilet] ```
- Available Subcommands: `ticket add` - Adds a member to the ticket.
`ticket autoclose` - Sets inactivity auto-close for open tickets (0 hours disables).
`ticket history` - Lists the most recently closed tickets from the archive.
`ticket preform` - Binds a forms-engine form as the ticket opening questions.
`ticket rating` - Enables or disables the closing satisfaction rating DM.
`ticket reminder` - Sets the stale-ticket reminder threshold in hours (0 disables).
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Sends the support panel (the message with the Open Ticket button) to this channel

- Shortcut Aliases: `bilet`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/ticket`
- **Example result (static fixture):**
  - **🎫 Support ticket**
  - - Your ticket was created; the team will reply soon.

#### `f.ticket add`
**🎫 ticket add 🎫**
Adds a member to the ticket.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket add [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket add [member]` (empty → panel/usage opens)
  - `member`: The server member to add to the ticket

#### `f.ticket autoclose`
**🎫 ticket autoclose 🎫**
Sets inactivity auto-close for open tickets (0 hours disables).

A ticket idle for ``hours`` gets one warning; if it stays
idle for ``hours + grace_hours`` it is auto-closed and
archived.

**Usage:** `{prefix}ticket autoclose <hours> [grace_hours]` • `/ticket autoclose hours:72 grace_hours:24`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket autoclose <hours> [grace_hours=24]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket autoclose <hours> [grace_hours]` (empty → panel/usage opens)
  - `hours`: Inactive hours before the one-time warning (0 disables auto-close)
  - `grace_hours`: Grace hours after the warning before the ticket is closed

#### `f.ticket history`
**🎫 ticket history 🎫**
Lists the most recently closed tickets from the archive.

**Usage:** `{prefix}ticket history [limit]` • `/ticket history limit:10`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket history [limit=10]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket history [limit]` (empty → panel/usage opens)
  - `limit`: How many recent tickets to list

#### `f.ticket preform`
**🎫 ticket preform 🎫**
Binds a forms-engine form as the ticket opening questions.

The form runs before the reason modal for new tickets in
the guild's ticket category. `off` clears the binding.

**Usage:** `{prefix}ticket preform <form_id|off>` • `/ticket preform form_id:onboarding`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket preform <form_id>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket preform <form_id>`
  - `form_id`: Form ID to show before opening a ticket (off clears it)

#### `f.ticket rating`
**🎫 ticket rating 🎫**
Enables or disables the closing satisfaction rating DM.

**Usage:** `{prefix}ticket rating on|off` • `/ticket rating status:on`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket rating <status>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket rating <status: On|Off>`
  - `status`: Whether the rating DM is enabled

#### `f.ticket reminder`
**🎫 ticket reminder 🎫**
Sets the stale-ticket reminder threshold in hours (0 disables).

**Usage:** `{prefix}ticket reminder <hours>` • `/ticket reminder hours:72`

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket reminder <hours>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket reminder <hours>`
  - `hours`: Hours before the one-time reminder (0 disables it)

#### `f.ticket remove`
**🎫 ticket remove 🎫**
Removes a member from the ticket.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket remove [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket remove [member]` (empty → panel/usage opens)
  - `member`: The server member to remove from the ticket

#### `f.ticket setup`
**🎫 ticket setup 🎫**
Sends the support panel (the message with the Open Ticket button) to this channel

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.ticket setup ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/ticket setup`

#### `f.tickle`
**🎮 tickle 🎮**
Tickle someone.
- Syntax Format: ```
f.tickle [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `tickle` ran; the result was shown.

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
- Base Group Signature: ```json
f.timeout [user] [minutes] [reason]```
- Available Subcommands: `timeout timeout` - Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.
`timeout untimeout` - Removes a member's timeout

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/timeout [user] [minutes] [reason]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **⏱️ Member timed out**
  - - alex was muted for 10 minutes. Reason: example reason

#### `f.timeout timeout`
**🔨 timeout timeout 🔨**
Times a member out for the given duration Panel: composite `1d2h30m` · Command: minutes only.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.timeout timeout [user] [minutes] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/timeout timeout [user] [minutes] [reason]` (empty → panel/usage opens)
  - `user`: Member to mute (opens a selection panel if left empty)
  - `minutes`: Timeout duration in minutes (at most 40320)
  - `reason`: Reason for the action; written to the audit log
- **Example result (static fixture):**
  - **⏱️ Member timed out**
  - - alex was muted for 10 minutes. Reason: example reason

#### `f.timeout untimeout`
**🔨 timeout untimeout 🔨**
Removes a member's timeout

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.timeout untimeout [user] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/timeout untimeout [user] [reason]` (empty → panel/usage opens)
  - `user`: Member whose timeout will be removed (opens a selection panel if left empty)
  - `reason`: Reason for the action; written to the audit log
- **Example result (static fixture):**
  - **⏱️ Timeout removed**
  - - alex can speak again.

#### `f.trivia`
**🎮 trivia 🎮**
Play a trivia question.
- Syntax Format: ```
f.trivia ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/trivia`
- **Example result (static fixture):**
  - **❓ Trivia**
  - - Correct answer! **+50** coins

#### `f.tur`
**🧭 tur 🧭**
Opens the button help tour for new members.
- Syntax Format: ```
f.[tur|yardim-panel|rehber|baslangic] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `yardim-panel` `rehber` `baslangic`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/tur`
- **Example result (static fixture):**
  - **✅ Result**
  - - `tur` ran; the result was shown.

#### `f.unban`
**🔨 unban 🔨**
Removes a banned user's server ban

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.unban <user_id> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **✅ Ban removed**
  - - alex can join the server again.

#### `f.untimeout`
**🔨 untimeout 🔨**
Removes a member's timeout

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.untimeout [user] [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **⏱️ Timeout removed**
  - - alex can speak again.

#### `f.userinfo`
**🔧 userinfo 🔧**
Shows detailed information about a user.
- Syntax Format: ```
f.[userinfo|ui|whois] [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `ui` `whois`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/userinfo [uye]` (empty → panel/usage opens)
  - `uye`: Member whose info to show (leave empty for yourself)
- **Example result (static fixture):**
  - **👤 User info**
  - - alex — joined: example date, roles: Member

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.vdeafen <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vdeafen` ran; the result was shown.

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.vdisconnect <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vdisconnect` ran; the result was shown.

#### `f.vmove`
**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.vmove <user> <channel> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vmove` ran; the result was shown.

#### `f.vmute`
**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.vmute <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vmute` ran; the result was shown.

#### `f.voiceroles`
**🎧 VOICEROLES 🎧**
Voice-linked roles: map a static voice channel to a role; members receive it while inside.
- Base Group Signature: ```json
f.voiceroles ```
- Available Subcommands: `voiceroles add` - Maps a voice channel to a role granted on join.
`voiceroles disable` - Turns voice roles off for this server.
`voiceroles enable` - Turns voice roles on for this server.
`voiceroles remove` - Removes a channel-to-role mapping.

*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/voiceroles`
- **Example result (static fixture):**
  - **🎙️ Voice**
  - - `voiceroles` ran; the result was shown.

#### `f.voiceroles add`
**🎧 voiceroles add 🎧**
Maps a voice channel to a role granted on join.
- Syntax Format: ```
f.voiceroles add <channel> <role>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/voiceroles add <channel> <role>`
  - `channel`: …
  - `role`: …

#### `f.voiceroles disable`
**🎧 voiceroles disable 🎧**
Turns voice roles off for this server.
- Syntax Format: ```
f.voiceroles disable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/voiceroles disable`

#### `f.voiceroles enable`
**🎧 voiceroles enable 🎧**
Turns voice roles on for this server.
- Syntax Format: ```
f.voiceroles enable ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/voiceroles enable`

#### `f.voiceroles remove`
**🎧 voiceroles remove 🎧**
Removes a channel-to-role mapping.
- Syntax Format: ```
f.voiceroles remove <channel> <role>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/voiceroles remove <channel> <role>`
  - `channel`: …
  - `role`: …

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.vundeafen <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vundeafen` ran; the result was shown.

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.vunmute <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `vunmute` ran; the result was shown.

#### `f.wallet`
**💰 WALLET 💰**
Shows your wallet and bank balance.
- Base Group Signature: ```json
f.[wallet|balance|bal] [kullanici]```
- Available Subcommands: `wallet cooldowns` - Shows your economy cooldowns.
`wallet deposit` - Deposits money from your wallet to your bank.
`wallet leaderboard` - Lists the richest members of the server.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Withdraws money from your bank to your wallet.

- Shortcut Aliases: `balance` `bal`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/wallet [kullanici]` (empty → panel/usage opens)
- **Example result (static fixture):**
  - **💰 alex Balance**
  - - 🪙 Wallet: `1,250` coins
  - - 🏦 Bank: `750` coins
  - - 💰 Total: `2,000` coins

#### `f.wallet cooldowns`
**💰 wallet cooldowns 💰**
Shows your economy cooldowns.
- Syntax Format: ```
f.wallet [cooldowns|cd] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `cd`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet cooldowns`

#### `f.wallet deposit`
**💰 wallet deposit 💰**
Deposits money from your wallet to your bank.
- Syntax Format: ```
f.wallet [deposit|dep] [miktar]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `dep`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet deposit [miktar]` (empty → panel/usage opens)
  - `miktar`: Amount to deposit: number, all or half
- **Example result (static fixture):**
  - **💰 Money Deposited**
  - - **500 coins** was deposited into your bank.
  - - 🏦 Bank: `1,250` coins
  - - 🪙 Wallet: `750` coins

#### `f.wallet leaderboard`
**💰 wallet leaderboard 💰**
Lists the richest members of the server.
- Syntax Format: ```
f.wallet [leaderboard|lb|richest] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `lb` `richest`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet leaderboard`
- **Example result (static fixture):**
  - **🏆 Server Wealth Ranking**
  - - **#1** mayasem — `12,500` coins
  - - **#2** alex — `2,000` coins
  - - **#3** deniz — `900` coins

#### `f.wallet profile`
**💰 wallet profile 💰**
Shows your economy profile.
- Syntax Format: ```
f.wallet [profile|prof] [kullanici]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `prof`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet profile [kullanici]` (empty → panel/usage opens)
  - `kullanici`: Member whose profile to show (leave empty for yourself)

#### `f.wallet withdraw`
**💰 wallet withdraw 💰**
Withdraws money from your bank to your wallet.
- Syntax Format: ```
f.wallet [withdraw|with] [miktar]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `with`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/wallet withdraw [miktar]` (empty → panel/usage opens)
  - `miktar`: Amount to withdraw: number, all or half

#### `f.warn`
**🔨 warn 🔨**
Warns a member and records it in the database

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.warn <user> [reason]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/warn <user> [reason]` (empty → panel/usage opens)
  - `user`: Member to warn
  - `reason`: Warning reason; written to the record
- **Example result (static fixture):**
  - **⚠️ Warning issued**
  - - alex was warned. Total warnings: 1. Reason: example reason

#### `f.warns`
**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.[warns|warnlist] [user]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `warnlist`
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **📋 alex — Warnings (1 total)**
  - - **#7** — example reason
  - - › Moderator: deniz • 2026-12-01
  - - Empty state: This user has no warnings.

#### `f.wave`
**🎮 wave 🎮**
Wave at someone.
- Syntax Format: ```
f.wave [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `wave` ran; the result was shown.

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.whitelistpanel ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*

#### `f.work`
**💰 work 💰**
Earns money by working.
- Syntax Format: ```
f.work ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/work`
- **Example result (static fixture):**
  - **💼 Work complete**
  - - You earned **+120** coins from your shift.

#### `f.yeet`
**🎮 yeet 🎮**
Yeet someone.
- Syntax Format: ```
f.yeet [member]```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- **Example result (static fixture):**
  - **🎮 Result**
  - - `yeet` ran; the result was shown.

#### `f.yetki`
**🛡️ YETKI 🛡️**
Manages command and panel permissions.
- Base Group Signature: ```json
f.[yetki|permission] ```
- Available Subcommands: `yetki komut-ac` - Re-enables a disabled command server-wide.
`yetki komut-kapat` - Disables a command server-wide.
`yetki liste` - Lists this server's custom command permissions.
`yetki panel-ekle` - Grants web panel access to a role or member (not bot command permission; use role-add for that).
`yetki panel-liste` - Lists people and roles with web panel access.
`yetki panel-sil` - Removes a role or member's web panel access.
`yetki rol-ekle` - Grants a role permission to use bot commands (not web panel access; use panel-add for that).
`yetki rol-kaldir` - Removes a role's permission for a command.

- Shortcut Aliases: `permission`
*Type f.help <command> [subcommand] for detailed parameter instructions.*
- Slash usage: `/yetki`
- **Example result (static fixture):**
  - **🛡️ Moderation**
  - - `yetki` ran; the result was shown.

#### `f.yetki komut-ac`
**🛡️ yetki komut-ac 🛡️**
Re-enables a disabled command server-wide.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki [komut-ac|command-enable] <komut_adi>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `command-enable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki komut-ac <komut_adi>`
  - `komut_adi`: Name of the command to enable

#### `f.yetki komut-kapat`
**🛡️ yetki komut-kapat 🛡️**
Disables a command server-wide.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki [komut-kapat|command-disable] <komut_adi>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `command-disable`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki komut-kapat <komut_adi>`
  - `komut_adi`: Name of the command to disable

#### `f.yetki liste`
**🛡️ yetki liste 🛡️**
Lists this server's custom command permissions.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki [liste|list|listele] ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `list` `listele`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki liste`
- **Example result (static fixture):**
  - **🛡️ Custom Command Permissions**
  - - `ban`: <@&4002>
  - - Empty state: There are no custom command permissions configured for this server.

#### `f.yetki panel-ekle`
**🛡️ yetki panel-ekle 🛡️**
Grants web panel access to a role or member (not bot command permission; use role-add for that).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki panel-ekle <hedef> <seviye>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-ekle <hedef> <seviye: Read|Write>`
  - `hedef`: Role or member to grant panel access
  - `seviye`: Panel access level: Read or Write

#### `f.yetki panel-liste`
**🛡️ yetki panel-liste 🛡️**
Lists people and roles with web panel access.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki panel-liste ```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-liste`

#### `f.yetki panel-sil`
**🛡️ yetki panel-sil 🛡️**
Removes a role or member's web panel access.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki panel-sil <hedef>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki panel-sil <hedef>`
  - `hedef`: Role or member whose panel access will be removed

#### `f.yetki rol-ekle`
**🛡️ yetki rol-ekle 🛡️**
Grants a role permission to use bot commands (not web panel access; use panel-add for that).

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki [rol-ekle|add|ekle] <komut_adi> <rol>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `add` `ekle`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki rol-ekle <komut_adi> <rol>`
  - `komut_adi`: Name of the command to grant access to
  - `rol`: Role that will be granted access

#### `f.yetki rol-kaldir`
**🛡️ yetki rol-kaldir 🛡️**
Removes a role's permission for a command.

🔒 Only server administrators, the server owner, the bot owner, or roles specially granted for this command can use this command.
- Syntax Format: ```
f.yetki [rol-kaldir|remove|kaldir] <komut_adi> <rol>```
<> required, [] optional; on some commands bracketed fields are required in practice, and leaving them empty shows the usage info
- Shortcut Aliases: `remove` `kaldir`
*Parameters Notation: <required_argument> | [optional_argument]*
- Slash usage: `/yetki rol-kaldir <komut_adi> <rol>`
  - `komut_adi`: Name of the command whose permission will be removed
  - `rol`: Role whose access will be removed

### Slash groups (prefix counterpart may use another name)
- `/bot` — Bot info: about the bot and listing its owners
  - **Example result (static fixture):** **✅ Result**
  - **Example result (static fixture):** - `bot` ran; the result was shown.
- `/bot about` — Shows the bot's version, latency and system usage info.
- `/bot owners` — Lists the bot owners.
- `/etkilesim` — Social interaction actions: slap, hug, dance and more
  - **Example result (static fixture):** **✅ Result**
  - **Example result (static fixture):** - `etkilesim` ran; the result was shown.
- `/etkilesim bite [uye]` (empty → panel/usage opens) — Jokingly bites a member
  - `uye`: Member to bite
- `/etkilesim blush [uye]` (empty → panel/usage opens) — Blushes (optionally because of a member)
  - `uye`: Member blushed because of (optional)
- `/etkilesim boop [uye]` (empty → panel/usage opens) — Jokingly boops a member's nose
  - `uye`: Member whose nose will be booped
- `/etkilesim cry [uye]` (empty → panel/usage opens) — Cries (optionally because of a member)
  - `uye`: Member cried because of (optional)
- `/etkilesim cuddle [uye]` (empty → panel/usage opens) — Cuddles with a member
  - `uye`: Member to cuddle
- `/etkilesim dance [uye]` (empty → panel/usage opens) — Dances (optionally with a member)
  - `uye`: Member dancing with (optional)
- `/etkilesim highfive [uye]` (empty → panel/usage opens) — High-fives a member
  - `uye`: Member to high-five
- `/etkilesim hug [uye]` (empty → panel/usage opens) — Hugs a member
  - `uye`: Member to hug
- `/etkilesim kiss [uye]` (empty → panel/usage opens) — Kisses a member
  - `uye`: Member to kiss
- `/etkilesim laugh [uye]` (empty → panel/usage opens) — Laughs (optionally at a member)
  - `uye`: Member laughed at (optional)
- `/etkilesim lick [uye]` (empty → panel/usage opens) — Jokingly licks a member
  - `uye`: Member to lick
- `/etkilesim pat [uye]` (empty → panel/usage opens) — Pats a member's head
  - `uye`: Member whose head will be patted
- `/etkilesim poke [uye]` (empty → panel/usage opens) — Jokingly pokes a member
  - `uye`: Member to poke
- `/etkilesim punch [uye]` (empty → panel/usage opens) — Jokingly punches a member
  - `uye`: Member to punch
- `/etkilesim slap [uye] [sebep]` (empty → panel/usage opens) — Jokingly slaps a member
  - `uye`: Member to slap
  - `sebep`: Optional reason
- `/etkilesim tickle [uye]` (empty → panel/usage opens) — Jokingly tickles a member
  - `uye`: Member to tickle
- `/etkilesim wave [uye]` (empty → panel/usage opens) — Waves at a member
  - `uye`: Member to wave at
- `/etkilesim yeet [uye]` (empty → panel/usage opens) — Jokingly yeets a member into space
  - `uye`: Member to yeet
- `/oda-kurulum` — Sets up the private voice room system.
  - **Example result (static fixture):** **🎙️ Private Voice Room Setup**
  - **Example result (static fixture):** - Use **Quick Setup** to create the required category and channel instantly.
  - **Example result (static fixture):** - To configure an existing voice channel, use the **Set Existing Channel** button.
  - **Example result (static fixture):** - Quick Setup: The category and the `➕ Create Room` hub channel are created automatically.
  - **Example result (static fixture):** - Existing Channel: You can select a ready voice channel as the hub.
  - **Example result (static fixture):** - ✅ Custom setup complete!
- `/olcu` — Joke meter commands: gay, autism, IQ and love rate
  - **Example result (static fixture):** **✅ Result**
  - **Example result (static fixture):** - `olcu` ran; the result was shown.
- `/olcu howaustic [uye]` (empty → panel/usage opens) — Jokingly measures a person's autism rate
  - `uye`: Member to measure (you, if left empty)
- `/olcu howgay [uye]` (empty → panel/usage opens) — Jokingly measures a person's gay rate
  - `uye`: Member to measure (you, if left empty)
- `/olcu iq [uye]` (empty → panel/usage opens) — Jokingly measures a person's IQ daily
  - `uye`: Member to measure (you, if left empty)
- `/olcu love <uye> [uye2]` (empty → panel/usage opens) — Measures the love between two people
  - `uye`: First person whose love is measured
  - `uye2`: Second person (you, if left empty)
- `/profil` — Profile images: avatar and banner
  - **Example result (static fixture):** **✅ Result**
  - **Example result (static fixture):** - `profil` ran; the result was shown.
- `/profil avatar [uye]` (empty → panel/usage opens) — Shows a user's avatar.
  - `uye`: Member whose avatar to show (leave empty for yourself)
- `/profil banner [uye]` (empty → panel/usage opens) — Shows a user's profile banner image.
  - `uye`: Member whose banner to show (leave empty for yourself)
- `/rastgele` — Random content commands: joke, interesting fact and mock text
  - **Example result (static fixture):** **✅ Result**
  - **Example result (static fixture):** - `rastgele` ran; the result was shown.
- `/rastgele fact` — Sends a random interesting fact
- `/rastgele joke` — Fetches a random joke
- `/rastgele mock <mesaj>` — Turns your text into mocking alternating case
  - `mesaj`: The text to mock


## 4. Panel entries

### Moderation panel entry
**🛡️ Moderator Control Panel**
Please choose the action you want from the buttons below. Destructive actions go through a confirmation step.
- Member Actions: Kick • Ban • Softban • Mute/Unmute • Unban • Warn • History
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
- 📜 History

#### Moderation panel inner flows (member select, forms, confirmation)
**kick**
- Select the member to act on...
**ban**
- Select the member to act on...
**softban**
- Select the member to act on...
**timeout**
- Select the member to act on...
**untimeout**
- Select the member to act on...
**warn**
- Select the member to act on...
**Kick - alex**
- Reason — Why are you taking this action? (Optional)
**Ban - alex**
- Reason — Why are you taking this action? (Optional)
**Softban - alex**
- Reason — Why are you taking this action? (Optional)
**Warn - alex**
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
**kick**
**⚠️ Action Confirmation**
**<@1003> will be kicked from the server (Reason: example reason)**

⚠️ This action **cannot be undone**. If you're not sure, press Cancel.
- ✅ Confirm
- ❌ Cancel
**ban**
**⚠️ Action Confirmation**
**<@1003> will be banned from the server (Reason: example reason)**

If you confirm, you'll get an **Undo** option after the action.
- ✅ Confirm
- ❌ Cancel
**softban**
**⚠️ Action Confirmation**
**<@1003> will be softbanned (Reason: example reason)**

⚠️ This action **cannot be undone**. If you're not sure, press Cancel.
- ✅ Confirm
- ❌ Cancel
**warn**
**⚠️ Action Confirmation**
**<@1003> — `warn` action (Reason: example reason)**

⚠️ This action **cannot be undone**. If you're not sure, press Cancel.
- ✅ Confirm
- ❌ Cancel
**timeout**
**⚠️ Action Confirmation**
**<@1003> will be muted for 10 minutes (Reason: example reason)**

If you confirm, you'll get an **Undo** option after the action.
- ✅ Confirm
- ❌ Cancel
**untimeout**
**⚠️ Action Confirmation**
**<@1003> — their timeout will be removed**

This action may not be undoable. Do you confirm?
- ✅ Confirm
- ❌ Cancel
**purge**
**⚠️ Action Confirmation**
**<#2001>: 25 messages will be bulk-deleted**

⚠️ This action **cannot be undone**. If you're not sure, press Cancel.
- ✅ Confirm
- ❌ Cancel
**unban**
**⚠️ Action Confirmation**
**The ban of <@1003> will be removed (Reason: example reason)**

This action may not be undoable. Do you confirm?
- ✅ Confirm
- ❌ Cancel
**nuke**
**⚠️ Action Confirmation**
**<#2001> will be reset (nuke)**

⚠️ This action **cannot be undone**. If you're not sure, press Cancel.
- ✅ Confirm
- ❌ Cancel
**undo**
**🔨 User Banned**
<@1003> was banned from the server.
**Reason:** example reason
If that was a mistake, you can remove the ban with **Undo** below.
- ↩️ Undo
- ✖️ Close
**timeout undo**
**⏱️ User Timed Out**
<@1003> was muted for **10 minutes**.
**Reason:** example reason
If that was a mistake, you can remove the timeout with **Undo** below.
- ↩️ Undo
- ✖️ Close

### Server setup main menu
**⚙️ Kumiho System Setup Menu**
Please select the system you want to configure from the menu below.

Many of these settings are also in the web panel (Settings under the log system): log channels & switches, welcome, server language, tickets, private voice rooms, forms, panel access (/auth) and flows (/flows).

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
  - 🔑 Permissions — Special command permissions for roles
  - 🎭 Role Menus — Self-service role panels and the join auto-role
  - ✅ Join Verification — Verify button, gate channel and wait time
- 🌐 Open Web Panel (https://admin-foxy.duckdns.org)

#### Setup sub-views
**📝 Log System**
**📝 Log System Setup**
**Quick Setup** creates all channels automatically, or use **Detailed Settings** to manage individual toggles.

Many of these settings are also in the web panel (Settings under the log system): log channels & switches, welcome, server language, tickets, private voice rooms, forms, panel access (/auth) and flows (/flows).
**Controls:**
- ⚙️ Which log toggle do you want to manage?
  - 📝 Message Log — Deleted and edited message logs
  - 🎙️ Voice Log — Room join, leave and stream logs
  - 🛡️ Moderation Log — Staff action logs
  - ⚙️ Server Log — Role, permission and server setting logs
  - ⚠️ Warning Log — Warning add/remove logs
  - 🎫 Ticket Log — Support ticket open/close logs
  - 📋 Application Log — Form application approve/reject logs
  - 💌 Invite Log — Invite create/use logs. Members joining (by invite or without one) are written here
  - 🎭 Role Log — Member role give/take logs. When a member leaves the server, their departure and roles are written here
- ✨ Quick Setup
- 🗑️ Factory Reset
- 🔙 Back to Main Menu
**After-save example**
**📝 Log System**
✅ Quick setup complete! All emoji log channels were created successfully and every log toggle was turned on.
**🎫 Ticket System**
**🎫 Ticket System Setup**
Set up the support ticket system.

💾 Save starts out disabled; it activates once you make your selections above.
**Controls:**
- 📁 Select the category tickets will open in
- 📝 Select the Ticket Log Channel
- 🛡️ Select the Support Role
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
- 📩 Send Support Panel
**After-save example**
**🎫 Ticket System**
✅ Custom setup complete!

**Category:** <#2002>
**Log Channel:** <#2003>
**Support Role:** <@&4002>
**🎙️ Private Voice Rooms**
**🎙️ Private Voice Rooms Setup**
Set up the system where users can create their own voice rooms.

💾 Save starts out disabled; it activates once you make your selections above.
- Quick Setup: The category and the `➕ Create Room` hub channel are created automatically.
- Existing Channel: You can select a ready voice channel as the hub.
**Controls:**
- 🎙️ Select the Room Hub Channel
- 📁 Select the category rooms will open in
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
**After-save example**
**🎙️ Private Voice Rooms**
✅ Custom setup complete!

**Hub Channel:** <#2001>
**Category:** <#2002>
**📈 Level System**
**📈 Level System Setup**
Set up the XP and level-up announcement system.

💾 Save starts out disabled; it activates once you make your selections above.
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
- 🔁 Reward Mode
**After-save example**
**📈 Leveling System**
✅ Custom setup complete!

**Notification Channel:** <#2001>
**Blocked Channel Count:** 0
*(Visit the Web Panel to manage role rewards)*
**📋 Application System**
**📋 Application System Setup**
Set up staff application and support forms.
**Controls:**
- ⚙️ Detailed Settings (Form)...
  - 🌐 Web Dashboard Settings — Advanced settings are in the web panel
- ✨ Quick Setup
- 🛠️ Create Custom Form
- 🗑️ Back to Factory Settings
**After-save example**
**📋 Application (Form) System**
✅ Quick setup complete!

Log channel where applications will land: <#2001>. The staff application form was activated.
**💡 Suggestion System**
**💡 Suggestion System Setup**
Set up the suggestion channel where members can share their ideas.

💾 Save starts out disabled; it activates once you make your selections above.
**Controls:**
- 💡 Select the channel suggestions will go to
- 💾 Save [disabled]
- ✨ Quick Setup
- 🗑️
**After-save example**
**💡 Suggestion System**
✅ Custom setup complete!
Suggestions will be sent to the <#2001> channel.
**🛡️ AutoMod**
**🛡️ AutoMod System Setup**
Configure spam, profanity and advertising protections.

💾 Save starts out disabled; it activates once you make your selections above.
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
**After-save example**
**🛡️ AutoMod System**
✅ Custom setup complete!
**Log Channel:** <#2003>
**Whitelist Role:** <@&4002>
**💬 Forum Systems**
**💬 Forum System Setup**
Set up the server forum (Q&A etc.) with one click.
**Controls:**
- ⚙️ Detailed Settings (Forum)...
  - 🌐 Web Dashboard Settings — Advanced settings are in the web panel
- ✨ Quick Setup
**After-save example**
**💬 Forum Systems**
✅ Quick setup complete!

Forum channel created: <#2001>. Your members can now open topics (posts) here.
**🎉 Giveaway System**
**🎉 Giveaway System Setup**
Set up the giveaway channel and infrastructure.
**Controls:**
- ⚙️ Detailed Settings (Giveaway)...
  - 🌐 Web Dashboard Settings — Advanced settings are in the web panel
- ✨ Quick Setup
**After-save example**
**🎉 Giveaway System**
✅ Quick setup complete!

The <#2001> channel was created for giveaways. Use the `f.giveaway` commands to start a giveaway.
**🌐 Language**
**🌐 Language**
Pick the server default language. Members without a preference will see this language; those with a preference keep their own.

**Active language:** English (`en`)

Note: factory reset does not delete the server language; it is stored in its own `guild_preferences` table. Members can pick their own language with `/language`.

Many of these settings are also in the web panel (Settings under the log system): log channels & switches, welcome, server language, tickets, private voice rooms, forms, panel access (/auth) and flows (/flows).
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

💾 Save starts out disabled; it activates once you make your selections above.
**Controls:**
- 👋 Select Welcome Channel
- ✏️ Edit Text
- 🤖 Automatic Channel
- ✏️ Custom texts
- 💾 Save [disabled]
- 🗑️
**Welcome Text**
- Custom welcome text — Leave empty to use the default text. You can use the member, guild and mention placeholders.
**After-save example**
**Welcome Saved**
✅ Welcome setting saved.
**🔑 Permissions**
**🔑 Command Permissions**
Grant a role permission to use a command here: pick the role, pick the command, and press Save. This writes the same command permission the `permission add` command writes; it does not grant web-panel access, which stays under `panel-permission add`.

**Special Command Permissions**
No special command permission has been granted yet.

💾 Save starts out disabled; it activates once you make your selections above.
**Controls:**
- 🎭 Select a Role
- 🔑 Select a Command
  - /purge
  - /modpanel
  - /warn
  - /kick
  - /ban
  - /timeout
  - /kayit
  - /giveaway
  - /ticket
  - /automod
  - /form
  - /forum
  - /level
  - /setup
  - /8ball
  - /analytics
  - /anti-nuke
  - /bot
  - /cat
  - /category-permissions
  - /choose
  - /coinflip
  - /daily
  - /dog
  - /earn
- 💾 Save [disabled]
- 🔙 Back to Main Menu
**🎭 Role Menus**
**🎭 Role Menus & Auto-Role Setup**
Publish a panel where members pick their own roles from a dropdown or buttons, and optionally grant one role automatically to everyone who joins.

**Roles members can pick:** No roles selected yet. Pick at least one role above before publishing.

**Panel channel:** This channel (where you opened the panel)

**Panel style:** Dropdown menu

**Join auto-role:** None (auto-role is off)
**Controls:**
- ① Roles members can pick (up to 25)...
- ② Panel channel (leave empty for this channel)...
- ③ Panel style...
  - 📋 Dropdown menu
  - 🔘 Toggle buttons (max 5 roles)
- Join auto-role (leave empty for none)...
- 🚀 Publish Panel
- 👋 Save Auto-Role
- ↩️ 🔙 Back to Main Menu
**✅ Join Verification**
**Join verification**
Choose the gate channel, the verified role and the wait time, then press Save. Members who pass the join gate filters must press the verify button in that channel before the time runs out.

Gate channel: No channel selected yet

Verified role: No role (the button only clears the pending state)

Verification expires after: 86400 seconds
**Controls:**
- Select the gate channel
- Select the verified role
- How long may members wait to verify?
  - 1 hour
  - 6 hours
  - 24 hours
  - 3 days
  - Never expires
- 💾 Save
- ↩️ 🔙 Back to Main Menu
**Status summary — after saving**
**⚙️ Kumiho System Setup Menu**
Please select the system you want to configure from the menu below.

📊 System Status

- Log System: ✅ Installed
- Ticket System: ✅ Installed
- Private Voice Rooms: ✅ Installed
- Level System: ✅ Installed
- Application System: ✅ Installed
- Suggestion System: ✅ Installed
- AutoMod: ✅ Installed
- Forum Systems: ✅ Installed
- Giveaway System: ✅ Installed
- Language: ✅ Installed
- Welcome: ✅ Installed

### Economy panel entry
**ℹ️ Economy Panel**
Press **Buy** to buy an item and **Sell Item** to sell one; item selection, quantity and confirmation all happen in the panel.
*Kumiho • /econpanel*
**Controls:**
- 🛒 Buy
- 🪙 Sell Item
- 💰 Balance
- 🎒 Inventory

#### Economy panel inner flow (Buy item list, confirmation)
🛒 Choose an item from the shop:
- Select an item…
  - Fishing Rod 🎣 — 500 coin
  - Hunting Rifle 🎯 — 1,000 coin
  - Steel Pickaxe ⛏️ — 2,000 coin
  - Lucky Gem 💎 — 2,500 coin
  - Shield Padlock 🔒 — 1,500 coin
  - Gold Bank Card 💳 — 3,000 coin
  - Four-Leaf Clover 🍀 — 800 coin
  - Scratch Card 🎟️ — 200 coin
  - Wheat Seeds 🌾 — 50 coin
  - Carrot Seeds 🥕 — 100 coin
  - Melon Seeds 🍈 — 200 coin
  - Engagement Ring 💍 — 50,000 coin
  - Custom Color Perk 🎨 — 50,000 coin
  - Custom Title Perk 🏷️ — 100,000 coin
  - Master's Crown 👑 — 250,000 coin
**Purchase Confirmation**
**Fishing Rod 🎣** will be bought for `500` coin.
Confirm?
- ✅ Confirm
- ❌ Cancel

### Giveaway panel entry
**🎉 Start Giveaway**
Click the button below, enter the duration and prize in the form, confirm, and the giveaway starts. You don't need to type a command or duration format.
- Channel: <#2002>
*Kumiho • Giveaway System*
**Controls:**
- 🎉 Start Giveaway

#### Giveaway panel inner flow (start form, confirmation)
- 🎉 Start Giveaway
**🎉 Start Giveaway**
- Duration — E.g.: 10m, 2h, 30s, 1d (a bare number means minutes)
- Prize — E.g.: Nitro, 1000 points...
- Coin/XP prize (optional) — Optional: coins:500 or xp:250
- ✅ Confirm & Start
- ❌ Cancel

### Support ticket info panel
**🎫 Ticket System Setup**
Click the **Send Support Panel** button to send the panel where users can open support requests to this channel.

Configure the category, staff roles, and log channel from this panel or via the **Web Dashboard**.

💾 Save starts out disabled; it activates once you make your selections above.
- Setup Panel: `/ticket` • `f.ticket`
- Send Support Panel: `/ticket setup` • `f.ticket setup`
- Add / Remove Member: `/ticket add|remove`
- Claim Ticket: Support staff can claim a ticket with the Claim button on the ticket panel.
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
- ❓ Example usage

### When permission is missing
**❌ Permission denied**
To use this command you need the following permission(s): `Ban Members`.
This permission usually belongs to a role — if you think you should have it, ask a server administrator.
Type `f.help ban` for correct usage.
**Controls:**
- ❓ Example usage

### When a special role is required
**❌ Permission denied**
You do not have the special role assigned via the Web Panel required to use this command. If you think you should have it, ask a server administrator.
Type `f.help timeout` for correct usage.
**Controls:**
- ❓ Example usage

### When a required argument is missing
**❌ Missing information**
The `user` information is missing. Fill in the command correctly and try again.

**Example usage:** `f.warn <user> [reason]`
Type `f.help warn` for correct usage.
**Controls:**
- ❓ Example usage

### When used too often (cooldown)
**⏳ Please wait a moment**
You need to wait **720 minutes** before using this command again.
Type `f.help daily` for correct usage.
**Controls:**
- ❓ Example usage

### When the role is at or above the bot (reward cannot be saved)
**❌ Role Above the Bot**
<@&4004> is at or above my top role, so I can't grant it — the reward was not saved. Pick a lower role.
*Kumiho • /level reward_add*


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
- Deutsch
- Français
- Español
- Reset

### Personal language panel (admin view)
**🌐 Your language**
Currently: **English** (your preference) · Server default: **English**

Pick a language or reset yours.
**Controls:**
- Türkçe
- English ✅ [disabled]
- Deutsch
- Français
- Español
- Reset
- Server: Türkçe
- Server: English ✅ [disabled]
- Server: Deutsch
- Server: Français
- Server: Español

After the choice, the tour opens in the selected language (see section 2).
