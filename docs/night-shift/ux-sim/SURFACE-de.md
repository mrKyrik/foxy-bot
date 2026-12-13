# Momentaufnahme der Benutzeroberfläche

Diese Datei enthält alles, was ein Erstnutzer des Bots sieht: das Hilfemenü, die Tour Schritt für Schritt, jeden Befehl, die Panel-Einstiege, Beispiel-Fehlermeldungen und den Ablauf der Sprachauswahl. Beispielserver: Kanäle #genel, #duyurular, #mod-log; Rollen Kurucu, Moderatör, Üye. Beispielname des Bot-Benutzers: Kumiho. Die folgenden Seiten wurden aus der Sicht des Servergründers gerendert; die Befehlsliste enthält jeden Befehl, den ein Nutzer sehen kann.

## 1. Hilfemenü

### Startpanel und Menüsteuerung
**❓ Interaktives Hilfe-Center ❓**
Willkommen! Nutze das Auswahlmenü unten, um nahtlos durch die verfügbaren Toolsets und Module zu blättern.

**Schnellnavigation:**
Überspringe dieses Menü jederzeit vollständig mit: `f.help [command]`
**Steuerung:**
- Wähle eine Kategorie, um Befehle anzusehen...
  - ⚙️ Verwaltung & Einstellungen — 19 Befehle in Verwaltung & Einstellungen.
  - 🔨 Moderation — 27 Befehle in Moderation.
  - 🛡️ Berechtigungen — 5 Befehle in Berechtigungen.
  - 💰 Wachstum & Wirtschaft — 16 Befehle in Wachstum & Wirtschaft.
  - 📝 Bewerbungen & Formulare — 5 Befehle in Bewerbungen & Formulare.
  - 🎮 Spaß & Tools — 38 Befehle in Spaß & Tools.
  - 🎉 Allgemeine Tools — 11 Befehle in Allgemeine Tools.
  - 🎙️ Private Voice-Räume — 1 Befehle in Private Voice-Räume.
  - 🎫 Destek ve İletişim — 1 Befehle in Destek ve İletişim.
  - 📜 General — 1 Befehle in General.
- ⬅️ Zurück [disabled]
- Seite 1/1 [disabled]
- ➡️ Weiter [disabled]
- 🤖 Zu deinem Server hinzufügen (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
### Kategorieseiten
#### Verwaltung & Einstellungen — Seite 1
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.db`: Zeigt die Datenbank- & Dashboard-Log-Schalter.
- `f.dblog`: Listet die neuesten db_event_logs-Einträge auf.
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Verwaltung & Einstellungen — Seite 2
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.forum`: Erstellt und verwaltet Forumskanäle
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Verwaltung & Einstellungen — Seite 3
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.[language|dil]`: Open the language panel (ephemeral).
- `f.log`: Öffnet das Panel zur Einrichtung des Log-Systems.
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.setup`: Öffnet das Panel für die Server-Einrichtung und -Verwaltung.
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[sync_roles|rol_senkronize|rolesync]`: Synchronisiert die Benutzerrollen mit der Datenbank (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Verwaltung & Einstellungen — Seite 4
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 1
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.ban`: Bannt ein Mitglied dauerhaft vom Server
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 2
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.kayit`: Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- `f.kick`: Wirft ein Mitglied vom Server
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Öffnet das Moderator-Steuerungspanel mit Schaltflächen
- `f.nuke`: Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
- `f.purge`: Löscht massenhaft die angegebene Anzahl von Nachrichten aus dem Kanal
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 3
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.ses`: Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
- `f.[slowmode|yavasmod|slow]`: Stellt die Slowmode-Verzögerung des Kanals ein
- `f.softban`: Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
- `f.timeout`: Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit
- `f.unban`: Hebt die Sperre eines gebannten Benutzers auf
- `f.untimeout`: Hebt die Auszeit eines Mitglieds auf
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 4
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 5
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.warn`: Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Berechtigungen — Seite 1
**🛡️ Berechtigungen 🛡️**
**Berechtigungen Befehle.**

**Befehlsliste:**
- `f.[category-permissions|kategori-izinleri]`: Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- `f.[command-disable|komut-kapat]`: Deaktiviert einen Befehl serverweit. (prefix)
- `f.[command-enable|komut-ac]`: Aktiviert einen deaktivierten Befehl serverweit wieder. (prefix)
- `f.[panel-permission|panel-yetki]`: Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- `f.[yetki|permission]`: Verwaltet Befehls- und Panel-Berechtigungen.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 1
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.daily`: Holt deine Tagesbelohnung ab.
- `f.earn`: Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
- `f.[econpanel|marketpanel|pazar]`: Öffnet das Wirtschafts-Panel mit Schaltflächen (Gegenstände kaufen/verkaufen).
- `f.farm`: Verwaltet deine virtuelle Farm.
- `f.gamble`: Spielt Kopf oder Zahl mit einem Einsatz.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 2
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.[inventory|inv]`: Zeigt dein Inventar.
- `f.leaderboard`: Listet die reichsten Mitglieder des Servers auf.
- `f.level`: Open the setup panel for admins; the member rank panel for regular members.
- `f.[market|shop|store]`: Listet die Gegenstände im Wirtschafts-Shop auf.
- `f.[pay|give]`: Sendet Geld an ein anderes Mitglied.
- `f.perk`: Verwaltet deine gekauften Wirtschafts-Vorteile.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 3
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.rank`: Shows a member's level card.
- `f.social`: Soziale Wirtschafts-Befehle: Raub und Heirat.
- `f.[wallet|balance|bal]`: Zeigt dein Brieftaschen- und Bankguthaben.
- `f.work`: Verdient Geld durch Arbeit.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Bewerbungen & Formulare — Seite 1
**📝 Bewerbungen & Formulare 📝**
**Bewerbungen & Formulare Befehle.**

**Befehlsliste:**
- `f.[form|basvuru|app]`: Opens the form system setup panel.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 1
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.8ball`: Ask the magic 8ball a question.
- `f.bite`: Bite someone.
- `f.blush`: Blush.
- `f.boop`: Boop someone.
- `f.[cat|meow]`: Get a random cat picture.
- `f.[choose|choice]`: Let the bot choose between options.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 2
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.[coinflip|cf]`: Flip a coin.
- `f.cry`: Cry.
- `f.cuddle`: Cuddle with someone.
- `f.dance`: Dance.
- `f.[dog|woof]`: Get a random dog picture.
- `f.fact`: Get a random interesting fact.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 3
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.[funpanel|eglencepanel]`: Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- `f.highfive`: High-five someone.
- `f.[howaustic|howautistic]`: Measure how autistic someone is.
- `f.howgay`: Measure how gay someone is.
- `f.hug`: Hug someone.
- `f.iq`: Measure someone's IQ.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 4
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.joke`: Get a random joke.
- `f.kiss`: Kiss someone.
- `f.laugh`: Laugh.
- `f.lick`: Lick someone.
- `f.love`: Measures the love between two users.
- `f.meme`: Get a random meme from Reddit.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 5
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.mock`: Mock a user's message.
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- `f.pat`: Pat someone.
- `f.poke`: Poke someone.
- `f.punch`: Punch someone.
- `f.[rage|ragebait|rb]`: Gives ragebait points to a user.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 6
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.[roll|dice]`: Roll a dice.
- `f.rps`: Play Rock Paper Scissors.
- `f.say`: Make the bot say something.
- `f.slap`: Slap someone.
- `f.tickle`: Tickle someone.
- `f.trivia`: Play a trivia question.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 7
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.wave`: Wave at someone.
- `f.yeet`: Yeet someone.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Allgemeine Tools — Seite 1
**🎉 Allgemeine Tools 🎉**
**Allgemeine Tools Befehle.**

**Befehlsliste:**
- `f.[about|botinfo|stats]`: Zeigt Version, Latenz und Systemauslastungs-Informationen des Bots.
- `f.[avatar|pfp|profile picture]`: Zeigt das Profilbild eines Benutzers.
- `f.banner`: Zeigt das Profilbanner-Bild eines Benutzers.
- `f.[giveaway|gway|cekilis]`: Startet und verwaltet Gewinnspiele.
- `f.[giveawaypanel|cekilispanel]`: Öffnet das Panel zum Starten eines Gewinnspiels.
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
*Nutze f.help [command] für genaue Argumentregeln.*
#### Allgemeine Tools — Seite 2
**🎉 Allgemeine Tools 🎉**
**Allgemeine Tools Befehle.**

**Befehlsliste:**
- `f.owners`: Listet die Bot-Besitzer auf.
- `f.ping`: Misst die Antwortlatenz des Bots.
- `f.[suggest|oneri]`: Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen
- `f.[tur|yardim-panel|rehber|baslangic]`: Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.
- `f.[userinfo|ui|whois]`: Zeigt detaillierte Informationen zu einem Benutzer.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Private Voice-Räume — Seite 1
**🎙️ Private Voice-Räume 🎙️**
**Private Voice-Räume Befehle.**

**Befehlsliste:**
- `f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Destek ve İletişim — Seite 1
**🎫 Destek ve İletişim 🎫**
**Destek ve İletişim Befehle.**

**Befehlsliste:**
- `f.[ticket|bilet]`: Opens the support ticket setup panel.
*Nutze f.help [command] für genaue Argumentregeln.*
#### General — Seite 1
**📜 General 📜**
**General Befehle.**

**Befehlsliste:**
- `f.[help|h]`: Öffnet das Hilfe-Panel.
*Nutze f.help [command] für genaue Argumentregeln.*
### Detailseiten der Kategorien
**📜 ApplicationEvents 📜**
**Captures application outcomes (tag changes) in forum channels and posts them to the application log channel.**

**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.db`: Zeigt die Datenbank- & Dashboard-Log-Schalter.
- `f.dblog`: Listet die neuesten db_event_logs-Einträge auf.

**💰 Wachstum & Wirtschaft 💰**
**Persistent economy game: wallet, bank, inventory, gambling, farm and perks.**
- `f.daily`: Holt deine Tagesbelohnung ab.
- `f.earn`: Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
- `f.[econpanel|marketpanel|pazar]`: Öffnet das Wirtschafts-Panel mit Schaltflächen (Gegenstände kaufen/verkaufen).
- `f.farm`: Verwaltet deine virtuelle Farm.
- `f.gamble`: Spielt Kopf oder Zahl mit einem Einsatz.
- `f.[inventory|inv]`: Zeigt dein Inventar.
- `f.[market|shop|store]`: Listet die Gegenstände im Wirtschafts-Shop auf.
- `f.[pay|give]`: Sendet Geld an ein anderes Mitglied.
- `f.perk`: Verwaltet deine gekauften Wirtschafts-Vorteile.
- `f.social`: Soziale Wirtschafts-Befehle: Raub und Heirat.
- `f.[wallet|balance|bal]`: Zeigt dein Brieftaschen- und Bankguthaben.
- `f.work`: Verdient Geld durch Arbeit.

**📝 Bewerbungen & Formulare 📝**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[form|basvuru|app]`: Opens the form system setup panel.
- `f.[form_create|form_olustur]`: Creates a new custom form (prefix shortcut).
- `f.[form_delete|form_sil]`: Deletes a form from the database (prefix shortcut).
- `f.[form_send_message|form_mesaji_gonder]`: Posts the form trigger message to the channel (prefix shortcut).
- `f.[formpanel|form_panel]`: Opens the form deletion panel (pick via Select, no ID typing).

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.forum`: Erstellt und verwaltet Forumskanäle
- `f.[forum_create|forum_olustur|forumkur|createforum]`: Creates a new forum channel (prefix shortcut).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum]`: Deletes a forum channel (prefix shortcut).
- `f.[forum_post|forum_mesaj|forumpost]`: Opens a new post in a forum channel (prefix shortcut).
- `f.[forumpanel|forum_panel|forumpaneli]`: Opens the forum delete panel: pick a channel, confirm by name, delete.

**🎮 Spaß & Tools 🎮**
*Keine Kategorie-Beschreibung angegeben.*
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

**🎉 Allgemeine Tools 🎉**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[giveaway|gway|cekilis]`: Startet und verwaltet Gewinnspiele.
- `f.[giveawaypanel|cekilispanel]`: Öffnet das Panel zum Starten eines Gewinnspiels.

**📜 InviteEvents 📜**
**Manages invite tracking and keeps the invite log (davet_channel).**

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[language|dil]`: Open the language panel (ephemeral).

**⭐ Wachstum & Wirtschaft ⭐**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard`: Listet die reichsten Mitglieder des Servers auf.
- `f.level`: Open the setup panel for admins; the member rank panel for regular members.
- `f.rank`: Shows a member's level card.

**📜 Members 📜**
**Member leave/join events and role management.**

**📜 Messages 📜**
**Captures and logs message deletion and edit events.**

**🔨 Moderation 🔨**
**Server moderation commands. Every action is logged to the database.**
- `f.ban`: Bannt ein Mitglied dauerhaft vom Server
- `f.clearwarn`: Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- `f.create_channel`: Legacy prefix alias for `/kanal olustur` (same leaf body).
- `f.delete_channel`: Legacy prefix alias for `/kanal sil` (same leaf body).
- `f.kanal`: Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- `f.kayit`: Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- `f.kick`: Wirft ein Mitglied vom Server
- `f.[modlogs|history|modlog]`: Legacy prefix alias for `/kayit liste` (same leaf body).
- `f.[modpanel|mod_panel]`: Öffnet das Moderator-Steuerungspanel mit Schaltflächen
- `f.nuke`: Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
- `f.purge`: Löscht massenhaft die angegebene Anzahl von Nachrichten aus dem Kanal
- `f.ses`: Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
- `f.[slowmode|yavasmod|slow]`: Stellt die Slowmode-Verzögerung des Kanals ein
- `f.softban`: Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
- `f.timeout`: Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit
- `f.unban`: Hebt die Sperre eines gebannten Benutzers auf
- `f.untimeout`: Hebt die Auszeit eines Mitglieds auf
- `f.vdeafen`: Legacy prefix alias for `/ses deafen` (same leaf body).
- `f.vdisconnect`: Legacy prefix alias for `/ses disconnect` (same leaf body).
- `f.vmove`: Legacy prefix alias for `/ses move` (same leaf body).
- `f.vmute`: Legacy prefix alias for `/ses mute` (same leaf body).
- `f.vundeafen`: Legacy prefix alias for `/ses undeafen` (same leaf body).
- `f.vunmute`: Legacy prefix alias for `/ses unmute` (same leaf body).
- `f.warn`: Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- `f.[warns|warnlist]`: Legacy prefix alias for `/kayit uyarilar` (same leaf body).

**📜 ModerationEvents 📜**
**Captures manual (right-click) moderation actions from the audit log and logs them.**

**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück

**📜 OfflineForms 📜**
*Keine Kategorie-Beschreibung angegeben.*

**🧭 Allgemeine Tools 🧭**
**Button help tour (f.tur / /tur).**
- `f.[tur|yardim-panel|rehber|baslangic]`: Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.

**📜 OnboardingEvents 📜**
**Yeni üye karşılama olayları.**

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).

**🛡️ Berechtigungen 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[category-permissions|kategori-izinleri]`: Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- `f.[command-disable|komut-kapat]`: Deaktiviert einen Befehl serverweit. (prefix)
- `f.[command-enable|komut-ac]`: Aktiviert einen deaktivierten Befehl serverweit wieder. (prefix)
- `f.[panel-permission|panel-yetki]`: Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- `f.[yetki|permission]`: Verwaltet Befehls- und Panel-Berechtigungen.

**🎙️ Private Voice-Räume 🎙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[room-setup|oda|oda-kurulum]`: Set up the private voice room system.

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[sync_roles|rol_senkronize|rolesync]`: Synchronisiert die Benutzerrollen mit der Datenbank (Legacy-Prefix-Weg).

**📜 ServerEvents 📜**
**Captures server and moderator events and forwards them to log channels.**

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.log`: Öffnet das Panel zur Einrichtung des Log-Systems.

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.setup`: Öffnet das Panel für die Server-Einrichtung und -Verwaltung.

**💡 Allgemeine Tools 💡**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[oneripanel|suggestpanel]`: Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
- `f.[suggest|oneri]`: Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen

**🎫 Destek ve İletişim 🎫**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[ticket|bilet]`: Opens the support ticket setup panel.

**🔧 Allgemeine Tools 🔧**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[about|botinfo|stats]`: Zeigt Version, Latenz und Systemauslastungs-Informationen des Bots.
- `f.[avatar|pfp|profile picture]`: Zeigt das Profilbild eines Benutzers.
- `f.banner`: Zeigt das Profilbanner-Bild eines Benutzers.
- `f.owners`: Listet die Bot-Besitzer auf.
- `f.ping`: Misst die Antwortlatenz des Bots.
- `f.[userinfo|ui|whois]`: Zeigt detaillierte Informationen zu einem Benutzer.

**📜 VoiceEvents 📜**
**Logs voice join/leave/channel-switch events and computes durations.**

### Gruppenseiten
#### `f.automod`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).

#### `f.ban`
**🔨 BAN 🔨**
Ban group entry point.

Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
prefix: bare `f.ban <@member> [reason]` keeps working by
delegating to the ban leaf with the same parameters.

**Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`
- Basissignatur der Gruppe: ```json
f.ban```
- Verfügbare Unterbefehle: `ban ban` - Bannt ein Mitglied dauerhaft vom Server
`ban softban` - Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
`ban unban` - Hebt die Sperre eines gebannten Benutzers auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Category permission management entry point: list the sub-commands.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
TR alias: `f.kategori-izinleri senkronize <kategori>` •
`f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`
- Basissignatur der Gruppe: ```json
f.[category-permissions|kategori-izinleri]```
- Verfügbare Unterbefehle: `category-permissions set-role` - Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
`category-permissions sync` - Synchronisiert die Slash-Befehle mit diesem Server.

- Kurzform-Aliase: `kategori-izinleri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db`
**⚙️ DB ⚙️**
Database log system panel. Shows the record switch states for the web dashboard.
- Basissignatur der Gruppe: ```json
f.db```
- Verfügbare Unterbefehle: `db app` - Keine Beschreibung.
`db invite` - Keine Beschreibung.
`db mod` - Keine Beschreibung.
`db role` - Keine Beschreibung.
`db server` - Keine Beschreibung.
`db text` - Keine Beschreibung.
`db ticket` - Keine Beschreibung.
`db voice` - Keine Beschreibung.
`db warn` - Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.earn`
**💰 EARN 💰**
Earns coins with small jobs and gathering.
- Basissignatur der Gruppe: ```json
f.earn```
- Verfügbare Unterbefehle: `earn beg` - Verdient durch Betteln einen kleinen Betrag.
`earn crime` - Verdient Geld durch ein risikoreiches Verbrechen.
`earn fish` - Fängt Fische und fügt sie deinem Inventar hinzu.
`earn hunt` - Jagt und fügt die Beute deinem Inventar hinzu.
`earn mine` - Baut Erz ab und fügt es deinem Inventar hinzu.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.farm`
**💰 FARM 💰**
Manages your virtual farm.
- Basissignatur der Gruppe: ```json
f.farm```
- Verfügbare Unterbefehle: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`
- Basissignatur der Gruppe: ```json
f.[form|basvuru|app]```
- Verfügbare Unterbefehle: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Erstellt einen neuen Textkanal auf dem Server
`form sil` - Löscht den angegebenen Textkanal dauerhaft

- Kurzform-Aliase: `basvuru` `app`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`
- Basissignatur der Gruppe: ```json
f.forum```
- Verfügbare Unterbefehle: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.gamble`
**💰 GAMBLE 💰**
Betting games: slots, roulette, blackjack and more.
- Basissignatur der Gruppe: ```json
f.gamble```
- Verfügbare Unterbefehle: `gamble blackjack` - Spielt Blackjack.
`gamble gamble` - Spielt Kopf oder Zahl mit einem Einsatz.
`gamble highlow` - Spielt das Kartenhöher-oder-tiefer-Spiel.
`gamble roulette` - Spielt Roulette.
`gamble scratch` - Öffnet eine Rubbelkarte.
`gamble slots` - Spielt den Spielautomaten mit einem Einsatz.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`
- Basissignatur der Gruppe: ```json
f.[giveaway|gway|cekilis]```
- Verfügbare Unterbefehle: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
`giveaway start` - Starts a giveaway in the current channel.

- Kurzform-Aliase: `gway` `cekilis`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Basissignatur der Gruppe: ```json
f.[inventory|inv]```
- Verfügbare Unterbefehle: `inventory use` - Uses a usable item from inventory.

- Kurzform-Aliase: `inv`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.kanal`
**🔨 KANAL 🔨**
Channel group entry point: list sub-commands.

**Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`
- Basissignatur der Gruppe: ```json
f.kanal```
- Verfügbare Unterbefehle: `kanal nuke` - Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
`kanal olustur` - Erstellt einen neuen Textkanal auf dem Server
`kanal sil` - Löscht den angegebenen Textkanal dauerhaft
`kanal slowmode` - Stellt die Slowmode-Verzögerung des Kanals ein

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Records group entry point: list sub-commands.

**Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`
- Basissignatur der Gruppe: ```json
f.kayit```
- Verfügbare Unterbefehle: `kayit liste` - Listet den Verlauf der Moderationsaktionen des Servers
`kayit uyari-sil` - Löscht einen einzelnen Verwarnungseintrag aus dem System
`kayit uyarilar` - Listet die Verwarnungen eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`
- Basissignatur der Gruppe: ```json
f.leaderboard```
- Verfügbare Unterbefehle: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.

**Usage:** `{prefix}level` • `/level`
- Basissignatur der Gruppe: ```json
f.level```
- Verfügbare Unterbefehle: `level add` - Manually adds XP to a member.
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

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log`
**⚙️ LOG ⚙️**
Safely performs the log operation. Usage: `f.log`
- Basissignatur der Gruppe: ```json
f.log```
- Verfügbare Unterbefehle: `log app` - Keine Beschreibung.
`log invite` - Keine Beschreibung.
`log mod` - Keine Beschreibung.
`log role` - Keine Beschreibung.
`log server` - Keine Beschreibung.
`log set` - Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
`log text` - Keine Beschreibung.
`log ticket` - Keine Beschreibung.
`log voice` - Keine Beschreibung.
`log warn` - Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.market`
**💰 MARKET 💰**
Lists items in the economy shop.
- Basissignatur der Gruppe: ```json
f.[market|shop|store]```
- Verfügbare Unterbefehle: `market buy` - Kauft einen Gegenstand im Shop.
`market sell` - Verkauft einen Gegenstand aus deinem Inventar.

- Kurzform-Aliase: `shop` `store`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.nsfw`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück

#### `f.owner`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Prefix (EN) panel-permission group; legacy `f.panel-yetki ...` kept as alias.

**Usage:** `{prefix}panel-permission add|remove|list ...`
- Basissignatur der Gruppe: ```json
f.[panel-permission|panel-yetki]```
- Verfügbare Unterbefehle: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Kurzform-Aliase: `panel-yetki`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.perk`
**💰 PERK 💰**
Manages purchased economy perks.
- Basissignatur der Gruppe: ```json
f.perk```
- Verfügbare Unterbefehle: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Basissignatur der Gruppe: ```json
f.[rage|ragebait|rb]```
- Verfügbare Unterbefehle: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`

- Kurzform-Aliase: `ragebait` `rb`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ses`
**🔨 SES 🔨**
Voice group entry point: list sub-commands.

**Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
• `/ses mute user:@member reason:reason`
- Basissignatur der Gruppe: ```json
f.ses```
- Verfügbare Unterbefehle: `ses deafen` - Stellt ein Mitglied in einem Sprachkanal taub
`ses disconnect` - Trennt ein Mitglied von seinem Sprachkanal
`ses move` - Verschiebt ein Mitglied in einen anderen Sprachkanal
`ses mute` - Stellt ein Mitglied in einem Sprachkanal stumm
`ses undeafen` - Hebt die Taubstellung eines Mitglieds im Sprachkanal auf
`ses unmute` - Hebt die Stummschaltung eines Mitglieds im Sprachkanal auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`
- Basissignatur der Gruppe: ```json
f.setup```
- Verfügbare Unterbefehle: `setup sync-roles` - Synchronisiert die Mitgliederrollen mit der Datenbank.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Basissignatur der Gruppe: ```json
f.social```
- Verfügbare Unterbefehle: `social divorce` - Beendet deine Ehe.
`social marry` - Macht einem Mitglied einen Heiratsantrag.
`social rob` - Versucht, ein anderes Mitglied auszurauben.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.suggest`
**💡 SUGGEST 💡**
Submits a suggestion to the server (prefix) or opens the setup panel.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>`
- Basissignatur der Gruppe: ```json
f.[suggest|oneri]```
- Verfügbare Unterbefehle: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest send` - Submits a new suggestion to the server.

- Kurzform-Aliase: `oneri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Basissignatur der Gruppe: ```json
f.[ticket|bilet]```
- Verfügbare Unterbefehle: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Öffnet das Panel für die Server-Einrichtung und -Verwaltung.

- Kurzform-Aliase: `bilet`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Timeout group entry point.

Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
working by delegating to the timeout leaf.

**Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
- Basissignatur der Gruppe: ```json
f.timeout```
- Verfügbare Unterbefehle: `timeout timeout` - Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit
`timeout untimeout` - Hebt die Auszeit eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.wallet`
**💰 WALLET 💰**
Shows wallet and bank balance.
- Basissignatur der Gruppe: ```json
f.[wallet|balance|bal]```
- Verfügbare Unterbefehle: `wallet cooldowns` - Zeigt deine Wirtschaft-Abklingzeiten.
`wallet deposit` - Zahlt Geld von deiner Brieftasche auf dein Bankkonto ein.
`wallet leaderboard` - Listet die reichsten Mitglieder des Servers auf.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Hebt Geld von deinem Bankkonto in deine Brieftasche ab.

- Kurzform-Aliase: `balance` `bal`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Permission group entry point: list the sub-commands.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases.
- Basissignatur der Gruppe: ```json
f.[yetki|permission]```
- Verfügbare Unterbefehle: `yetki komut-ac` - Aktiviert einen deaktivierten Befehl serverweit wieder.
`yetki komut-kapat` - Deaktiviert einen Befehl serverweit.
`yetki liste` - Listet den Verlauf der Moderationsaktionen des Servers
`yetki panel-ekle` - Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel.
`yetki panel-liste` - Listet Personen und Rollen mit Zugriff aufs Webpanel auf.
`yetki panel-sil` - Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.
`yetki rol-ekle` - Gewährt einer Rolle die Berechtigung, einen Befehl zu verwenden.
`yetki rol-kaldir` - Entzieht einer Rolle die Berechtigung für einen Befehl.

- Kurzform-Aliase: `permission`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*


## 2. Tour: Schritt für Schritt

### Willkommensnachricht für ein neues Mitglied
**🎉 Willkommen auf Example Community, alex!**
Ich bin **Kumiho** 🤖 Ich bin da, um dir zu helfen, die Community zu verwalten, Spaß zu haben und aufzusteigen.

👇 **Wähle eine Kategorie** — ich zeige dir die Befehle für dich. Dann kannst du dir mit dem Button **Beispiel ausprobieren** ein sicheres Beispiel ansehen.

🔒 Keine Sorge: Nur **du** siehst die Antworten, wenn du die Buttons drückst; nichts wird in den Kanal geschrieben.

Tipp: Tippe einfach `/` und wähle den Befehlsnamen; langes Tippen ist nicht nötig.
*Antworten sind nur für dich sichtbar • Kumiho Tour*
### Startpanel der Tour
**🧭 Willkommen bei Kumiho — Kurze Tour**
Keine Sorge: Wähle eine Kategorie aus den Buttons unten, sieh dir an, was die Befehle tun, und schaue dir dann mit **Beispiel ausprobieren** ein sicheres Beispiel an.

🔒 Alle Antworten in diesem Panel sind **nur für dich** sichtbar (ephemer). Nichts geht kaputt, selbst wenn du den falschen Button drückst; du kannst jederzeit mit **↩️ Kategorien** zurückkehren.

Eine ausführliche Liste findest du auch mit `f.help`.
*Antworten sind nur für dich sichtbar • Kumiho Tour*
**Steuerung:**
- 🔧 Allgemeines
- 🎮 Spaß
- 💰 Wirtschaft
- 📈 Leveling
- 🎫 Tickets
- 🛡️ Moderation
- 🤖 Zu deinem Server hinzufügen (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
### Kategorieschritt: 🔧
**🔧 Allgemeines Befehle🔧**
Sichere Informationen zum Status des Bots und zu deinem eigenen Profil.
- `/ping`: Antwortlatenz des Bots — harmlos, probiere es gleich aus.
- `/about`: Version und Status des Bots.
- `/avatar`: Sieh dir deinen eigenen Avatar vergrößert an.
- `/userinfo`: Dein Beitrittsdatum und deine Rollen.
- `/owners`: Wer sind die Bot-Besitzer?
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 🔧
**▶️ Beispiel ausprobieren: 🔧 Allgemeines**
Du kannst so schreiben:
```
/ping
```
Dieses Beispiel zeigt dir nur die Latenz des Bots; an niemanden wird etwas gesendet.
- 🏓 Bot-Latenz (live): `42 ms`
- Status: 🟢 Online
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*
### Kategorieschritt: 🎮
**🎮 Spaß Befehle🎮**
Stelle Fragen, lass dir die Zukunft sagen, sieh dir Memes an — alles zum Spaß.
- `/8ball`: Zukunftsantworten auf Ja/Nein-Fragen.
- `/trivia`: Eine Quizfrage.
- `/joke`: Ein zufälliger Witz.
- `/meme`: Sieh dir ein zufälliges Meme an.
- `/dog`: Ein zufälliges Hundefoto.
- `/cat`: Ein zufälliges Katzenfoto.
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 🎮
**▶️ Beispiel ausprobieren: 🎮 Spaß**
Du kannst so schreiben:
```
/8ball yarın hava güzel mi?
```
Probiere es aus, indem du deine eigene Frage schreibst; die Antwort kommt aus der Zukunftsliste des Bots und ist für dich harmlos.
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*
### Kategorieschritt: 💰
**💰 Wirtschaft Befehle💰**
Verdiene virtuelles Geld und sieh dir dein Guthaben an. Kein echtes Geld.
- `/daily`: Fordere deine tägliche Belohnung ab.
- `/wallet`: Sieh dir dein eigenes Guthaben an (du kannst auch das anderer ansehen).
- `/work`: Arbeite und verdiene virtuelles Geld.
- `/profile`: Dein Wirtschaftsprofil und deine Statistiken.
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 💰
**▶️ Beispiel ausprobieren: 💰 Wirtschaft**
Du kannst so schreiben:
```
/wallet
```
Die Guthaben-Abfrage zeigt nur Informationen an; sie gibt kein Geld aus.
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*
### Kategorieschritt: 📈
**📈 Leveling Befehle📈**
Verdiene XP durchs Reden und steige in der Rangliste auf.
- `/rank`: Deine eigene Level-Karte und dein XP-Status.
- `/leaderboard`: Die XP-Rangliste des Servers.
- `/level`: Button-Rang-Panel; bearbeite deine eigene Karte.
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 📈
**▶️ Beispiel ausprobieren: 📈 Leveling**
Du kannst so schreiben:
```
/rank
```
Die Rang-Abfrage zeigt nur Informationen an; deine XP bleiben unverändert.
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*
### Kategorieschritt: 🎫
**🎫 Tickets Befehle🎫**
Du kannst ein Support-Ticket öffnen, um Hilfe zu bekommen.
- `/ticket`: Infos zum Ticket-System: So öffnest du ein Ticket, wer hilft.
- `/ticket setup`: Sendet das Ticket-Panel für Admins in den Kanal (Berechtigung erforderlich).
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 🎫
**▶️ Beispiel ausprobieren: 🎫 Tickets**
Du kannst so schreiben:
```
/ticket
```
Dieser Befehl zeigt nur Informationen. Tickets werden mit dem Button im Panel geöffnet.
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*
### Kategorieschritt: 🛡️
**🛡️ Moderation Befehle🛡️**
Nur berechtigte Mitglieder nutzen dies; wenn du keine Berechtigung hast, sagt dir der Bot Bescheid — keine Sorge.
- `f.modpanel`: Button-Moderations-Panel (Berechtigung erforderlich).
- `/kick`: Entferne ein Mitglied vom Server (Berechtigung erforderlich).
- `/ban`: Banne ein Mitglied (Berechtigung erforderlich).
- `/purge`: Nachrichten in Masse löschen (Berechtigung erforderlich).
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 🛡️
**▶️ Beispiel ausprobieren: 🛡️ Moderation**
Du kannst so schreiben:
```
f.modpanel
```
Allein das Öffnen des Panels betrifft niemanden; Aktionen laufen über separate Bestätigungsschritte.
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*

## 3. Alle Befehle (Präfix + Slash)

Jeder Befehl wird genau so gezeigt wie auf seiner Hilfeseite: Name, Beschreibung, Syntax und ggf. Tastenkürzel. Eine Slash-Verwendungszeile wird ergänzt, wenn der Befehl auch als Slash-Befehl existiert.

#### `f.8ball`
**🎮 8ball 🎮**
Ask the magic 8ball a question.

**Usage:** `{prefix}8ball`
- Syntaxformat: ```
f.8ball```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/8ball <soru>`

#### `f.about`
**🔧 about 🔧**
Get information about the bot.

**Usage:** `{prefix}about`
- Syntaxformat: ```
f.[about|botinfo|stats]```
- Kurzform-Aliase: `botinfo` `stats`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.automod`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod`

#### `f.automod antilink`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antilink [action]`

#### `f.automod antiprofanity`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antiprofanity [action]`

#### `f.automod antispam`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antispam [action]`

#### `f.automod antizalgo`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antizalgo [action]`

#### `f.automod whitelist`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod whitelist`

#### `f.automod whitelist add`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod whitelist add [domain]`

#### `f.automod whitelist remove`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod whitelist remove [domain]`

#### `f.avatar`
**🔧 avatar 🔧**
View a user's avatar.

**Usage:** `{prefix}avatar [@user]`
- Syntaxformat: ```
f.[avatar|pfp|profile picture]```
- Kurzform-Aliase: `pfp` `profile picture`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.ban`
**🔨 BAN 🔨**
Ban group entry point.

Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
prefix: bare `f.ban <@member> [reason]` keeps working by
delegating to the ban leaf with the same parameters.

**Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`
- Basissignatur der Gruppe: ```json
f.ban```
- Verfügbare Unterbefehle: `ban ban` - Bannt ein Mitglied dauerhaft vom Server
`ban softban` - Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
`ban unban` - Hebt die Sperre eines gebannten Benutzers auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ban`

#### `f.ban ban`
**🔨 ban 🔨**
Ban a member from the server.

**Usage:** `{prefix}ban ban <@member> [reason]` • `/ban ban user:@member reason:reason`
Legacy prefix `f.ban <@member> [reason]` also works (group callback delegates here).
- Syntaxformat: ```
f.ban```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban ban [user] [reason]`

#### `f.ban softban`
**🔨 softban 🔨**
Ban a member, delete their recent messages, then instantly unban.

**Usage:** `{prefix}ban softban <@member> [days] [reason]` • `/ban softban user:@member days:7 reason:reason`
Legacy prefix `f.softban` kept via prefix-only shim below.
- Syntaxformat: ```
f.softban```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban softban [user] [days] [reason]`

#### `f.ban unban`
**🔨 unban 🔨**
Remove a member's ban.

**Usage:** `{prefix}ban unban <user_id> [reason]` • `/ban unban user_id:123456789 reason:reason`
Legacy prefix `f.unban` kept via prefix-only shim below.
- Syntaxformat: ```
f.unban```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban unban <user_id> [reason]`

#### `f.banner`
**🔧 banner 🔧**
View a user's banner.

**Usage:** `{prefix}banner [@user]`
- Syntaxformat: ```
f.banner```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.bite`
**🎮 bite 🎮**
Bite someone.

**Usage:** `{prefix}bite`
- Syntaxformat: ```
f.bite```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.blush`
**🎮 blush 🎮**
Blush.

**Usage:** `{prefix}blush`
- Syntaxformat: ```
f.blush```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.boop`
**🎮 boop 🎮**
Boop someone.

**Usage:** `{prefix}boop`
- Syntaxformat: ```
f.boop```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.botban`
**⚙️ botban ⚙️**
Ban a user from using the bot (legacy prefix path).

**Usage:** `{prefix}botban <@user/ID/username>` • `/owner ban target:<user> system:bot action:ban`
- Syntaxformat: ```
f.[botban|banbot]```
- Kurzform-Aliase: `banbot`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.botunban`
**⚙️ botunban ⚙️**
Remove a user's bot ban (legacy prefix path).

**Usage:** `{prefix}botunban <@user/ID/username>` • `/owner ban target:<user> system:bot action:unban`
- Syntaxformat: ```
f.[botunban|unbanbot]```
- Kurzform-Aliase: `unbanbot`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`
- Syntaxformat: ```
f.[carpanpanel|multiplierpanel|carpan_panel]```
- Kurzform-Aliase: `multiplierpanel` `carpan_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.cat`
**🎮 cat 🎮**
Get a random cat picture.

**Usage:** `{prefix}cat`
- Syntaxformat: ```
f.[cat|meow]```
- Kurzform-Aliase: `meow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/cat`

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Category permission management entry point: list the sub-commands.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
TR alias: `f.kategori-izinleri senkronize <kategori>` •
`f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`
- Basissignatur der Gruppe: ```json
f.[category-permissions|kategori-izinleri]```
- Verfügbare Unterbefehle: `category-permissions set-role` - Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
`category-permissions sync` - Synchronisiert die Slash-Befehle mit diesem Server.

- Kurzform-Aliase: `kategori-izinleri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/category-permissions`

#### `f.category-permissions set-role`
**🛡️ set-role 🛡️**
Set a role's view_channel overwrite on a category and all its channels.

**Usage:** `{prefix}category-permissions set-role <kategori> <@rol> ac|kapat` •
`/category-permissions set-role kategori:<kategori> rol:<rol> gorunum:ac`
TR alias: `f.kategori-izinleri rol-ayarla <kategori> <@rol> kapat`.
- Syntaxformat: ```
f.[set-role|rol-ayarla|set_role]```
- Kurzform-Aliase: `rol-ayarla` `set_role`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/category-permissions set-role <kategori> <rol> <gorunum>`

#### `f.category-permissions sync`
**🛡️ sync 🛡️**
Copy a category's permission overwrites to all channels under it.

**Usage:** `{prefix}category-permissions sync <kategori>` •
`/category-permissions sync kategori:<kategori>`
TR alias: `f.kategori-izinleri senkronize <kategori>`. Nothing changes
until the ephemeral confirmation is approved.
- Syntaxformat: ```
f.[sync|senkronize|senkron]```
- Kurzform-Aliase: `senkronize` `senkron`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/category-permissions sync <kategori>`

#### `f.choose`
**🎮 choose 🎮**
Let the bot choose between options.

**Usage:** `{prefix}choose`
- Syntaxformat: ```
f.[choose|choice]```
- Kurzform-Aliase: `choice`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/choose <secenekler>`

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- Syntaxformat: ```
f.clearwarn```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.coinflip`
**🎮 coinflip 🎮**
Flip a coin.

**Usage:** `{prefix}coinflip`
- Syntaxformat: ```
f.[coinflip|cf]```
- Kurzform-Aliase: `cf`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/coinflip`

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Prefix (EN) alias for `/yetki komut-kapat`; legacy `f.komut-kapat` kept.
- Syntaxformat: ```
f.[command-disable|komut-kapat]```
- Kurzform-Aliase: `komut-kapat`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Prefix (EN) alias for `/yetki komut-ac`; legacy `f.komut-ac` kept.
- Syntaxformat: ```
f.[command-enable|komut-ac]```
- Kurzform-Aliase: `komut-ac`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).
- Syntaxformat: ```
f.create_channel```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.cry`
**🎮 cry 🎮**
Cry.

**Usage:** `{prefix}cry`
- Syntaxformat: ```
f.cry```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.cuddle`
**🎮 cuddle 🎮**
Cuddle with someone.

**Usage:** `{prefix}cuddle`
- Syntaxformat: ```
f.cuddle```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.daily`
**💰 daily 💰**
Claims your daily reward.
- Syntaxformat: ```
f.daily```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/daily`

#### `f.dance`
**🎮 dance 🎮**
Dance.

**Usage:** `{prefix}dance`
- Syntaxformat: ```
f.dance```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db`
**⚙️ DB ⚙️**
Database log system panel. Shows the record switch states for the web dashboard.
- Basissignatur der Gruppe: ```json
f.db```
- Verfügbare Unterbefehle: `db app` - Keine Beschreibung.
`db invite` - Keine Beschreibung.
`db mod` - Keine Beschreibung.
`db role` - Keine Beschreibung.
`db server` - Keine Beschreibung.
`db text` - Keine Beschreibung.
`db ticket` - Keine Beschreibung.
`db voice` - Keine Beschreibung.
`db warn` - Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db app`
**⚙️ APP ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.app```
- Verfügbare Unterbefehle: `app accept` - Keine Beschreibung.
`app create` - Keine Beschreibung.
`app reject` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db app accept`
**⚙️ accept ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.accept```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db app create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db app reject`
**⚙️ reject ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.reject```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db invite`
**⚙️ INVITE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.invite```
- Verfügbare Unterbefehle: `invite create` - Keine Beschreibung.
`invite use` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db invite create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db invite use`
**⚙️ use ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.use```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod`
**⚙️ MOD ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.mod```
- Verfügbare Unterbefehle: `mod channel` - Keine Beschreibung.
`mod msg` - Keine Beschreibung.
`mod role` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db mod channel`
**⚙️ channel ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.channel```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod msg`
**⚙️ msg ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.msg```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db role`
**⚙️ ROLE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.role```
- Verfügbare Unterbefehle: `role add` - Keine Beschreibung.
`role remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db role add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db role remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server`
**⚙️ SERVER ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.server```
- Verfügbare Unterbefehle: `server emoji` - Keine Beschreibung.
`server perm` - Keine Beschreibung.
`server role` - Keine Beschreibung.
`server update` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db server emoji`
**⚙️ emoji ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.emoji```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server perm`
**⚙️ perm ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.perm```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server update`
**⚙️ update ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.update```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db text`
**⚙️ TEXT ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.text```
- Verfügbare Unterbefehle: `text delete` - Keine Beschreibung.
`text edit` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db text delete`
**⚙️ delete ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.delete```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db text edit`
**⚙️ edit ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.edit```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db ticket`
**⚙️ TICKET ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.ticket```
- Verfügbare Unterbefehle: `ticket close` - Keine Beschreibung.
`ticket create` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db ticket close`
**⚙️ close ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.close```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db ticket create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db voice`
**⚙️ VOICE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.voice```
- Verfügbare Unterbefehle: `voice join` - Keine Beschreibung.
`voice stream` - Keine Beschreibung.
`voice switch` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db voice join`
**⚙️ join ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.join```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db voice stream`
**⚙️ stream ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.stream```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db voice switch`
**⚙️ switch ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.switch```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db warn`
**⚙️ WARN ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.warn```
- Verfügbare Unterbefehle: `warn add` - Keine Beschreibung.
`warn remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db warn add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db warn remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.dblog`
**⚙️ dblog ⚙️**
Lists recent db_event_logs records. Usage: `{prefix}dblog <type> [@user] [limit]`
- Syntaxformat: ```
f.dblog```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).
- Syntaxformat: ```
f.delete_channel```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.dog`
**🎮 dog 🎮**
Get a random dog picture.

**Usage:** `{prefix}dog`
- Syntaxformat: ```
f.[dog|woof]```
- Kurzform-Aliase: `woof`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/dog`

#### `f.earn`
**💰 EARN 💰**
Earns coins with small jobs and gathering.
- Basissignatur der Gruppe: ```json
f.earn```
- Verfügbare Unterbefehle: `earn beg` - Verdient durch Betteln einen kleinen Betrag.
`earn crime` - Verdient Geld durch ein risikoreiches Verbrechen.
`earn fish` - Fängt Fische und fügt sie deinem Inventar hinzu.
`earn hunt` - Jagt und fügt die Beute deinem Inventar hinzu.
`earn mine` - Baut Erz ab und fügt es deinem Inventar hinzu.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/earn`

#### `f.earn beg`
**💰 beg 💰**
Earns a small amount by begging.
- Syntaxformat: ```
f.beg```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn beg`

#### `f.earn crime`
**💰 crime 💰**
Commits a risky crime to earn money.
- Syntaxformat: ```
f.crime```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn crime`

#### `f.earn fish`
**💰 fish 💰**
Goes fishing and adds the catch to inventory.
- Syntaxformat: ```
f.fish```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn fish`

#### `f.earn hunt`
**💰 hunt 💰**
Hunts and adds game to inventory.
- Syntaxformat: ```
f.hunt```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn hunt`

#### `f.earn mine`
**💰 mine 💰**
Mines and adds ore to inventory.
- Syntaxformat: ```
f.mine```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn mine`

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Ban a user from the economy system (legacy prefix path).

**Usage:** `{prefix}ecoban <@user/ID/username>` • `/owner ban target:<user> system:eco action:ban`
- Syntaxformat: ```
f.[ecoban|economyban]```
- Kurzform-Aliase: `economyban`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.econpanel`
**💰 econpanel 💰**
Opens the button economy panel (buy/sell items).

Prefix-only: no new hybrid node is added because of the 100 global slash limit.
- Syntaxformat: ```
f.[econpanel|marketpanel|pazar]```
- Kurzform-Aliase: `marketpanel` `pazar`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Remove a user's economy ban (legacy prefix path).

**Usage:** `{prefix}ecounban <@user/ID/username>` • `/owner ban target:<user> system:eco action:unban`
- Syntaxformat: ```
f.[ecounban|economyunban]```
- Kurzform-Aliase: `economyunban`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.fact`
**🎮 fact 🎮**
Get a random interesting fact.

**Usage:** `{prefix}fact`
- Syntaxformat: ```
f.fact```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.farm`
**💰 FARM 💰**
Manages your virtual farm.
- Basissignatur der Gruppe: ```json
f.farm```
- Verfügbare Unterbefehle: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/farm`

#### `f.farm harvest`
**💰 harvest 💰**
Harvests ripe crops.

Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
- Syntaxformat: ```
f.harvest```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm harvest`

#### `f.farm plant`
**💰 plant 💰**
Plants seeds in your farm.

Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
- Syntaxformat: ```
f.plant```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm plant [urun]`

#### `f.farm status`
**💰 status 💰**
Shows your farm status.

Usage: `/farm status` (prefix: `{prefix}farm status`)
- Syntaxformat: ```
f.status```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm status`

#### `f.farm water`
**💰 water 💰**
Waters your farm.

Usage: `/farm water` (prefix: `{prefix}farm water`)
- Syntaxformat: ```
f.water```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm water`

#### `f.form`
**📝 FORM 📝**
Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`
- Basissignatur der Gruppe: ```json
f.[form|basvuru|app]```
- Verfügbare Unterbefehle: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Erstellt einen neuen Textkanal auf dem Server
`form sil` - Löscht den angegebenen Textkanal dauerhaft

- Kurzform-Aliase: `basvuru` `app`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/form`

#### `f.form mesaj`
**📝 mesaj 📝**
Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`
- Syntaxformat: ```
f.[mesaj|send_message]```
- Kurzform-Aliase: `send_message`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form mesaj <form_id>`

#### `f.form olustur`
**📝 olustur 📝**
Creates a new custom form.

**Usage:** `/form olustur form_id:<id> baslik:<title> form_turu:<type> soru_1:<question>` • `{prefix}form olustur` • `{prefix}form_create`
- Syntaxformat: ```
f.[olustur|create]```
- Kurzform-Aliase: `create`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`

#### `f.form sil`
**📝 sil 📝**
Deletes a form from the database.

**Usage:** `/form sil form_id:<id>` • `{prefix}form sil <id>` • `{prefix}form_delete <id>`
- Syntaxformat: ```
f.[sil|delete]```
- Kurzform-Aliase: `delete`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form sil <form_id>`

#### `f.form_create`
**📝 form_create 📝**
Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`
- Syntaxformat: ```
f.[form_create|form_olustur]```
- Kurzform-Aliase: `form_olustur`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.form_delete`
**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`
- Syntaxformat: ```
f.[form_delete|form_sil]```
- Kurzform-Aliase: `form_sil`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.form_send_message`
**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`
- Syntaxformat: ```
f.[form_send_message|form_mesaji_gonder]```
- Kurzform-Aliase: `form_mesaji_gonder`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.formpanel`
**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`
- Syntaxformat: ```
f.[formpanel|form_panel]```
- Kurzform-Aliase: `form_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.forum`
**⚙️ FORUM ⚙️**
Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`
- Basissignatur der Gruppe: ```json
f.forum```
- Verfügbare Unterbefehle: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/forum`

#### `f.forum create`
**⚙️ create ⚙️**
Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[create|olustur]```
- Kurzform-Aliase: `olustur`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum create <isim>`

#### `f.forum delete`
**⚙️ delete ⚙️**
Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[delete|sil]```
- Kurzform-Aliase: `sil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum delete <forum>`

#### `f.forum post`
**⚙️ post ⚙️**
Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[post|mesaj]```
- Kurzform-Aliase: `mesaj`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum post <forum> <baslik> <icerik>`

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forum_create|forum_olustur|forumkur|createforum]```
- Kurzform-Aliase: `forum_olustur` `forumkur` `createforum`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum]```
- Kurzform-Aliase: `forum_sil` `forumkapat` `deleteforum`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forum_post|forum_mesaj|forumpost]```
- Kurzform-Aliase: `forum_mesaj` `forumpost`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forumpanel|forum_panel|forumpaneli]```
- Kurzform-Aliase: `forum_panel` `forumpaneli`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.funpanel`
**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).

Prefix-only: no new hybrid node is added because of the 100 global slash limit.
- Syntaxformat: ```
f.[funpanel|eglencepanel]```
- Kurzform-Aliase: `eglencepanel`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.gamble`
**💰 GAMBLE 💰**
Betting games: slots, roulette, blackjack and more.
- Basissignatur der Gruppe: ```json
f.gamble```
- Verfügbare Unterbefehle: `gamble blackjack` - Spielt Blackjack.
`gamble gamble` - Spielt Kopf oder Zahl mit einem Einsatz.
`gamble highlow` - Spielt das Kartenhöher-oder-tiefer-Spiel.
`gamble roulette` - Spielt Roulette.
`gamble scratch` - Öffnet eine Rubbelkarte.
`gamble slots` - Spielt den Spielautomaten mit einem Einsatz.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/gamble`

#### `f.gamble blackjack`
**💰 blackjack 💰**
Plays blackjack.
- Syntaxformat: ```
f.[blackjack|bj]```
- Kurzform-Aliase: `bj`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble blackjack [bahis]`

#### `f.gamble gamble`
**💰 gamble 💰**
Plays heads-or-tails with a bet.
- Syntaxformat: ```
f.[gamble|cfg]```
- Kurzform-Aliase: `cfg`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble gamble [secim] [bahis]`

#### `f.gamble highlow`
**💰 highlow 💰**
Plays the high-low card game.
- Syntaxformat: ```
f.[highlow|hl]```
- Kurzform-Aliase: `hl`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble highlow [bahis]`

#### `f.gamble roulette`
**💰 roulette 💰**
Plays roulette.
- Syntaxformat: ```
f.roulette```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble roulette [tahmin] [bahis]`

#### `f.gamble scratch`
**💰 scratch 💰**
Opens a scratch card.
- Syntaxformat: ```
f.scratch```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble scratch`

#### `f.gamble slots`
**💰 slots 💰**
Plays the slot machine with a bet.
- Syntaxformat: ```
f.slots```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble slots [bahis]`

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`
- Basissignatur der Gruppe: ```json
f.[giveaway|gway|cekilis]```
- Verfügbare Unterbefehle: `giveaway end` - Ends an active giveaway early.
`giveaway list` - Lists the active giveaways on this server.
`giveaway reroll` - Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
`giveaway start` - Starts a giveaway in the current channel.

- Kurzform-Aliase: `gway` `cekilis`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/giveaway`

#### `f.giveaway end`
**🎉 end 🎉**
Ends an active giveaway early.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`
- Syntaxformat: ```
f.end```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway end [message_id]`

#### `f.giveaway list`
**🎉 list 🎉**
Lists the active giveaways on this server.

**Usage:** `{prefix}giveaway list` • `/giveaway list`
- Syntaxformat: ```
f.list```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway list`

#### `f.giveaway reroll`
**🎉 reroll 🎉**
Picks a new winner for a finished giveaway.

**Usage:** `{prefix}giveaway reroll <message_id>` • `/giveaway reroll message_id:<id>`
- Syntaxformat: ```
f.reroll```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway reroll [message_id]`

#### `f.giveaway start`
**🎉 start 🎉**
Starts a giveaway in the current channel.

**Usage:** `{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>`
- Syntaxformat: ```
f.start```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway start [duration] [prize] [winners_count]`

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Opens the giveaway start panel (button -> form -> confirm).

**Usage:** `{prefix}giveawaypanel`
- Syntaxformat: ```
f.[giveawaypanel|cekilispanel]```
- Kurzform-Aliase: `cekilispanel`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Add economy balance to a user (legacy prefix path).

**Usage:** `{prefix}givemoney <@user/ID/username> <amount>` • `/owner eco-give target:<user> amount:<amount>`
- Syntaxformat: ```
f.[givemoney|ecogive|mint]```
- Kurzform-Aliase: `ecogive` `mint`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.help`
**📜 help 📜**
Open the interactive MyHelp panel (slash) or the same panel (prefix).
- Syntaxformat: ```
f.[help|h]```
- Kurzform-Aliase: `h`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/help [command]`

#### `f.highfive`
**🎮 highfive 🎮**
High-five someone.

**Usage:** `{prefix}highfive`
- Syntaxformat: ```
f.highfive```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.howaustic`
**🎮 howaustic 🎮**
Measure how autistic someone is.

**Usage:** `{prefix}howaustic`
- Syntaxformat: ```
f.[howaustic|howautistic]```
- Kurzform-Aliase: `howautistic`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.howgay`
**🎮 howgay 🎮**
Measure how gay someone is.

**Usage:** `{prefix}howgay`
- Syntaxformat: ```
f.howgay```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.hug`
**🎮 hug 🎮**
Hug someone.

**Usage:** `{prefix}hug`
- Syntaxformat: ```
f.hug```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.inventory`
**💰 INVENTORY 💰**
Shows your inventory.
- Basissignatur der Gruppe: ```json
f.[inventory|inv]```
- Verfügbare Unterbefehle: `inventory use` - Uses a usable item from inventory.

- Kurzform-Aliase: `inv`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/inventory`

#### `f.inventory use`
**💰 use 💰**
Uses a usable item from inventory.
- Syntaxformat: ```
f.use```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/inventory use [esya]`

#### `f.iq`
**🎮 iq 🎮**
Measure someone's IQ.

**Usage:** `{prefix}iq`
- Syntaxformat: ```
f.iq```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.joke`
**🎮 joke 🎮**
Get a random joke.

**Usage:** `{prefix}joke`
- Syntaxformat: ```
f.joke```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.kanal`
**🔨 KANAL 🔨**
Channel group entry point: list sub-commands.

**Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`
- Basissignatur der Gruppe: ```json
f.kanal```
- Verfügbare Unterbefehle: `kanal nuke` - Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
`kanal olustur` - Erstellt einen neuen Textkanal auf dem Server
`kanal sil` - Löscht den angegebenen Textkanal dauerhaft
`kanal slowmode` - Stellt die Slowmode-Verzögerung des Kanals ein

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/kanal`

#### `f.kanal nuke`
**🔨 nuke 🔨**
Reset a channel (clone + delete the old channel).

**Usage:** `{prefix}kanal nuke [#channel]` • `/kanal nuke channel:#channel`
Legacy prefix `f.nuke` kept via prefix-only shim below.
- Syntaxformat: ```
f.nuke```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal nuke [channel]`

#### `f.kanal olustur`
**🔨 olustur 🔨**
Create a new text channel in the server.

**Usage:** `{prefix}kanal olustur <channel-name>` • `/kanal olustur channel_name:announcements`
Legacy prefix `f.create_channel` kept via prefix-only shim below.
- Syntaxformat: ```
f.[olustur|create_channel]```
- Kurzform-Aliase: `create_channel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal olustur <channel_name>`

#### `f.kanal sil`
**🔨 sil 🔨**
Delete a text channel.

**Usage:** `{prefix}kanal sil <#channel>` • `/kanal sil channel:#channel`
Legacy prefix `f.delete_channel` kept via prefix-only shim below.
- Syntaxformat: ```
f.[sil|delete_channel]```
- Kurzform-Aliase: `delete_channel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal sil <channel>`

#### `f.kanal slowmode`
**🔨 slowmode 🔨**
Set the channel slowmode delay.

**Usage:** `{prefix}kanal slowmode <seconds/off> [#channel]` • `/kanal slowmode seconds:10 channel:#channel`
Legacy prefix `f.slowmode` kept via prefix-only shim below.
- Syntaxformat: ```
f.[slowmode|yavasmod|slow]```
- Kurzform-Aliase: `yavasmod` `slow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal slowmode [seconds] [channel]`

#### `f.kayit`
**🔨 KAYIT 🔨**
Records group entry point: list sub-commands.

**Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`
- Basissignatur der Gruppe: ```json
f.kayit```
- Verfügbare Unterbefehle: `kayit liste` - Listet den Verlauf der Moderationsaktionen des Servers
`kayit uyari-sil` - Löscht einen einzelnen Verwarnungseintrag aus dem System
`kayit uyarilar` - Listet die Verwarnungen eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/kayit`

#### `f.kayit liste`
**🔨 liste 🔨**
Show the server's moderation action history.

**Usage:** `{prefix}kayit liste [@member] [limit]` • `/kayit liste user:@member limit:10`
Legacy prefix `f.modlogs` (aliases `f.modlog`, `f.history`) kept via shim below.
- Syntaxformat: ```
f.[liste|modlogs|history|modlog]```
- Kurzform-Aliase: `modlogs` `history` `modlog`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit liste [user] [limit]`

#### `f.kayit uyari-sil`
**🔨 uyari-sil 🔨**
Delete a warning record.

**Usage:** `{prefix}kayit uyari-sil <warn_id>` • `/kayit uyari-sil warn_id:12`
Legacy prefix `f.clearwarn` kept via prefix-only shim below.
- Syntaxformat: ```
f.[uyari-sil|clearwarn]```
- Kurzform-Aliase: `clearwarn`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit uyari-sil <warn_id>`

#### `f.kayit uyarilar`
**🔨 uyarilar 🔨**
List a member's warnings.

**Usage:** `{prefix}kayit uyarilar [@member]` • `/kayit uyarilar user:@member`
Legacy prefix `f.warns` kept via prefix-only shim below.
- Syntaxformat: ```
f.[uyarilar|warns|warnlist]```
- Kurzform-Aliase: `warns` `warnlist`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit uyarilar [user]`

#### `f.kick`
**🔨 kick 🔨**
Kick a user from the server.

**Usage:** `{prefix}kick <@member> [reason]` • `/kick user:@member reason:reason`
- Syntaxformat: ```
f.kick```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kick [user] [reason]`

#### `f.kiss`
**🎮 kiss 🎮**
Kiss someone.

**Usage:** `{prefix}kiss`
- Syntaxformat: ```
f.kiss```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.language`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[language|dil]`: Open the language panel (ephemeral).
- Slash-Verwendung: `/language`

#### `f.laugh`
**🎮 laugh 🎮**
Laugh.

**Usage:** `{prefix}laugh`
- Syntaxformat: ```
f.laugh```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`
- Basissignatur der Gruppe: ```json
f.leaderboard```
- Verfügbare Unterbefehle: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/leaderboard`

#### `f.leaderboard voice`
**⭐ voice ⭐**
Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`
- Syntaxformat: ```
f.voice```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/leaderboard voice`

#### `f.leaderboard xp`
**⭐ xp ⭐**
Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`
- Syntaxformat: ```
f.xp```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/leaderboard xp`

#### `f.level`
**⭐ LEVEL ⭐**
Open the setup panel for admins; the member rank panel for regular members.

**Usage:** `{prefix}level` • `/level`
- Basissignatur der Gruppe: ```json
f.level```
- Verfügbare Unterbefehle: `level add` - Manually adds XP to a member.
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

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/level`

#### `f.level add`
**⭐ add ⭐**
Manually adds XP to a member.

**Usage:** `{prefix}level add @kullanıcı <miktar>` • `/level add üye:<@kullanıcı> miktar:<miktar>`
- Syntaxformat: ```
f.add```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level add <member> <amount>`

#### `f.level channel_remove`
**⭐ channel_remove ⭐**
Disable the level-up announcement channel.

**Usage:** `{prefix}level channel_remove` • `/level channel_remove`
- Syntaxformat: ```
f.channel_remove```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level channel_remove`

#### `f.level channel_set`
**⭐ channel_set ⭐**
Set the level-up announcement channel.

**Usage:** `{prefix}level channel_set <#kanal>` • `/level channel_set kanal:<#kanal>`
- Syntaxformat: ```
f.channel_set```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level channel_set <channel>`

#### `f.level ignore_add`
**⭐ ignore_add ⭐**
Exempts a channel from XP gain.

**Usage:** `{prefix}level ignore_add [<#kanal>]` • `/level ignore_add [kanal:<#kanal>]`
- Syntaxformat: ```
f.[ignore_add|ignore]```
- Kurzform-Aliase: `ignore`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level ignore_add [channel]`

#### `f.level ignore_remove`
**⭐ ignore_remove ⭐**
Removes a channel's XP exemption.

**Usage:** `{prefix}level ignore_remove [<#kanal>]` • `/level ignore_remove [kanal:<#kanal>]`
- Syntaxformat: ```
f.[ignore_remove|unignore]```
- Kurzform-Aliase: `unignore`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level ignore_remove [channel]`

#### `f.level multiplier_add`
**⭐ multiplier_add ⭐**
Adds an XP multiplier to a role.

**Usage:** `{prefix}level multiplier_add <@rol> <çarpan>` • `/level multiplier_add rol:<@rol> çarpan:<çarpan>`
- Syntaxformat: ```
f.multiplier_add```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_add <role> <multiplier>`

#### `f.level multiplier_list`
**⭐ multiplier_list ⭐**
Lists the defined XP multipliers.

**Usage:** `{prefix}level multiplier_list` • `/level multiplier_list`
- Syntaxformat: ```
f.multiplier_list```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_list`

#### `f.level multiplier_remove`
**⭐ multiplier_remove ⭐**
Removes a role's XP multiplier.

**Usage:** `{prefix}level multiplier_remove <@rol>` • `/level multiplier_remove rol:<@rol>`
- Syntaxformat: ```
f.multiplier_remove```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_remove <role>`

#### `f.level rank_bg`
**⭐ rank_bg ⭐**
Creates a temporary link to change your rank background on the web.

**Usage:** `{prefix}level rank_bg` • `/level rank_bg`
- Syntaxformat: ```
f.rank_bg```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level rank_bg`

#### `f.level rank_color`
**⭐ rank_color ⭐**
Changes your rank theme color. E.g.: #FF0000

**Usage:** `{prefix}level rank_color <hex_kodu>` • `/level rank_color hex_code:<hex_kodu>`
- Syntaxformat: ```
f.rank_color```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level rank_color <hex_code>`

#### `f.level remove`
**⭐ remove ⭐**
Manually removes XP from a member.

**Usage:** `{prefix}level remove @kullanıcı <miktar>` • `/level remove üye:<@kullanıcı> miktar:<miktar>`
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level remove <member> <amount>`

#### `f.level reward_add`
**⭐ reward_add ⭐**
Defines a role reward for a level.

**Usage:** `{prefix}level reward_add <seviye> <@rol>` • `/level reward_add seviye:<seviye> rol:<@rol>`
- Syntaxformat: ```
f.[reward_add|add_reward|reward]```
- Kurzform-Aliase: `add_reward` `reward`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_add [level] [role]`

#### `f.level reward_list`
**⭐ reward_list ⭐**
Lists the defined level role rewards.

**Usage:** `{prefix}level reward_list` • `/level reward_list`
- Syntaxformat: ```
f.[reward_list|rewards]```
- Kurzform-Aliase: `rewards`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_list`

#### `f.level reward_remove`
**⭐ reward_remove ⭐**
Removes a level's role reward.

**Usage:** `{prefix}level reward_remove <seviye>` • `/level reward_remove seviye:<seviye>`
- Syntaxformat: ```
f.[reward_remove|remove_reward]```
- Kurzform-Aliase: `remove_reward`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_remove [level]`

#### `f.level xp_rate_set`
**⭐ xp_rate_set ⭐**
Set the per-message XP range for the server.

**Usage:** `{prefix}level xp_rate_set <min> <max>` • `/level xp_rate_set min_xp:<min> max_xp:<max>`
- Syntaxformat: ```
f.xp_rate_set```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level xp_rate_set <min_xp> <max_xp>`

#### `f.lick`
**🎮 lick 🎮**
Lick someone.

**Usage:** `{prefix}lick`
- Syntaxformat: ```
f.lick```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log`
**⚙️ LOG ⚙️**
Safely performs the log operation. Usage: `f.log`
- Basissignatur der Gruppe: ```json
f.log```
- Verfügbare Unterbefehle: `log app` - Keine Beschreibung.
`log invite` - Keine Beschreibung.
`log mod` - Keine Beschreibung.
`log role` - Keine Beschreibung.
`log server` - Keine Beschreibung.
`log set` - Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
`log text` - Keine Beschreibung.
`log ticket` - Keine Beschreibung.
`log voice` - Keine Beschreibung.
`log warn` - Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log app`
**⚙️ APP ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.app```
- Verfügbare Unterbefehle: `app accept` - Keine Beschreibung.
`app create` - Keine Beschreibung.
`app reject` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log app accept`
**⚙️ accept ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.accept```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log app create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log app reject`
**⚙️ reject ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.reject```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log invite`
**⚙️ INVITE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.invite```
- Verfügbare Unterbefehle: `invite create` - Keine Beschreibung.
`invite use` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log invite create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log invite use`
**⚙️ use ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.use```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod`
**⚙️ MOD ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.mod```
- Verfügbare Unterbefehle: `mod channel` - Keine Beschreibung.
`mod msg` - Keine Beschreibung.
`mod role` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log mod channel`
**⚙️ channel ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.channel```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod msg`
**⚙️ msg ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.msg```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log role`
**⚙️ ROLE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.role```
- Verfügbare Unterbefehle: `role add` - Keine Beschreibung.
`role remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log role add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log role remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server`
**⚙️ SERVER ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.server```
- Verfügbare Unterbefehle: `server emoji` - Keine Beschreibung.
`server perm` - Keine Beschreibung.
`server role` - Keine Beschreibung.
`server update` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log server emoji`
**⚙️ emoji ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.emoji```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server perm`
**⚙️ perm ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.perm```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server update`
**⚙️ update ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.update```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log set`
**⚙️ set ⚙️**
Sets the channel for a log type. Usage: `{prefix}log set <type> <#channel>` (types: mesaj, ses, uyari, ticket, mod, basvuru, davet, sunucu, rol)
- Syntaxformat: ```
f.set```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log text`
**⚙️ TEXT ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.text```
- Verfügbare Unterbefehle: `text delete` - Keine Beschreibung.
`text edit` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log text delete`
**⚙️ delete ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.delete```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log text edit`
**⚙️ edit ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.edit```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log ticket`
**⚙️ TICKET ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.ticket```
- Verfügbare Unterbefehle: `ticket close` - Keine Beschreibung.
`ticket create` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log ticket close`
**⚙️ close ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.close```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log ticket create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice`
**⚙️ VOICE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.voice```
- Verfügbare Unterbefehle: `voice join` - Keine Beschreibung.
`voice stream` - Keine Beschreibung.
`voice switch` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log voice join`
**⚙️ join ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.join```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice stream`
**⚙️ stream ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.stream```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice switch`
**⚙️ switch ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.switch```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log warn`
**⚙️ WARN ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.warn```
- Verfügbare Unterbefehle: `warn add` - Keine Beschreibung.
`warn remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log warn add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log warn remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.love`
**🎮 love 🎮**
Measures the love between two users.
Usage: `{prefix}love <user> [user2]`
- Syntaxformat: ```
f.love```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.market`
**💰 MARKET 💰**
Lists items in the economy shop.
- Basissignatur der Gruppe: ```json
f.[market|shop|store]```
- Verfügbare Unterbefehle: `market buy` - Kauft einen Gegenstand im Shop.
`market sell` - Verkauft einen Gegenstand aus deinem Inventar.

- Kurzform-Aliase: `shop` `store`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/market`

#### `f.market buy`
**💰 buy 💰**
Buys an item from the shop.
- Syntaxformat: ```
f.buy```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/market buy [esya]`

#### `f.market sell`
**💰 sell 💰**
Sells an item from inventory.
- Syntaxformat: ```
f.sell```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/market sell [esya] [adet]`

#### `f.meme`
**🎮 meme 🎮**
Get a random meme from Reddit.

**Usage:** `{prefix}meme`
- Syntaxformat: ```
f.meme```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/meme`

#### `f.mock`
**🎮 mock 🎮**
Mock a user's message.

**Usage:** `{prefix}mock`
- Syntaxformat: ```
f.mock```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).
- Syntaxformat: ```
f.[modlogs|history|modlog]```
- Kurzform-Aliase: `history` `modlog`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.modpanel`
**🔨 modpanel 🔨**
Opens the moderator control panel.

**Usage:** `{prefix}modpanel` • `/modpanel`
- Syntaxformat: ```
f.[modpanel|mod_panel]```
- Kurzform-Aliase: `mod_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/modpanel`

#### `f.nsfw`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw`

#### `f.nsfw bdsm`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw bdsm`

#### `f.nsfw feet`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw feet`

#### `f.nsfw hentai`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw hentai`

#### `f.nsfw rule34`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw rule34`

#### `f.nuke`
**🔨 nuke 🔨**
Legacy prefix alias for `/kanal nuke` (same leaf body).
- Syntaxformat: ```
f.nuke```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.oneripanel`
**💡 oneripanel 💡**
Bekleyen önerileri Select ile listeleyip onaylama/reddetme/değerlendirme paneli açar
- Syntaxformat: ```
f.[oneripanel|suggestpanel]```
- Kurzform-Aliase: `suggestpanel`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.owner`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
- Slash-Verwendung: `/owner`

#### `f.owner ban`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
- Slash-Verwendung: `/owner ban [target] [system] [action]`

#### `f.owner eco-give`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
- Slash-Verwendung: `/owner eco-give [target] [amount]`

#### `f.owner eco-take`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner`: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync`: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
- Slash-Verwendung: `/owner eco-take [target] [amount]`

#### `f.owners`
**🔧 owners 🔧**
List the bot owners.

**Usage:** `{prefix}owners`
- Syntaxformat: ```
f.owners```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Prefix (EN) panel-permission group; legacy `f.panel-yetki ...` kept as alias.

**Usage:** `{prefix}panel-permission add|remove|list ...`
- Basissignatur der Gruppe: ```json
f.[panel-permission|panel-yetki]```
- Verfügbare Unterbefehle: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Kurzform-Aliase: `panel-yetki`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.panel-permission add`
**🛡️ add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
- Syntaxformat: ```
f.[add|ekle]```
- Kurzform-Aliase: `ekle`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission list`
**🛡️ list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
- Syntaxformat: ```
f.[list|listele]```
- Kurzform-Aliase: `listele`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission remove`
**🛡️ remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.
- Syntaxformat: ```
f.[remove|sil]```
- Kurzform-Aliase: `sil`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.pat`
**🎮 pat 🎮**
Pat someone.

**Usage:** `{prefix}pat`
- Syntaxformat: ```
f.pat```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.pay`
**💰 pay 💰**
Sends money to another member.
- Syntaxformat: ```
f.[pay|give]```
- Kurzform-Aliase: `give`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/pay [kullanici] [miktar]`

#### `f.perk`
**💰 PERK 💰**
Manages purchased economy perks.
- Basissignatur der Gruppe: ```json
f.perk```
- Verfügbare Unterbefehle: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/perk`

#### `f.perk color`
**💰 color 💰**
Changes the color of your top role.

Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
- Syntaxformat: ```
f.color```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/perk color [renk]`

#### `f.perk title`
**💰 title 💰**
Customizes your balance title.

Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
- Syntaxformat: ```
f.title```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/perk title [baslik]`

#### `f.ping`
**🔧 ping 🔧**
Check the bot's latency.

**Usage:** `{prefix}ping`
- Syntaxformat: ```
f.ping```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ping`

#### `f.poke`
**🎮 poke 🎮**
Poke someone.

**Usage:** `{prefix}poke`
- Syntaxformat: ```
f.poke```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.punch`
**🎮 punch 🎮**
Punch someone.

**Usage:** `{prefix}punch`
- Syntaxformat: ```
f.punch```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.purge`
**🔨 purge 🔨**
Bulk-deletes messages in the channel.

**Usage:** `{prefix}purge [amount]` • `/purge amount:25`
- Syntaxformat: ```
f.purge```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/purge [amount]`

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Basissignatur der Gruppe: ```json
f.[rage|ragebait|rb]```
- Verfügbare Unterbefehle: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`

- Kurzform-Aliase: `ragebait` `rb`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/rage`

#### `f.rage add`
**🎮 add 🎮**
Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
- Syntaxformat: ```
f.[add|ver]```
- Kurzform-Aliase: `ver`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage add <uye> [miktar]`

#### `f.rage list`
**🎮 list 🎮**
List the configured items.

**Usage:** `{prefix}list`
- Syntaxformat: ```
f.list```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage list`

#### `f.rage remove`
**🎮 remove 🎮**
Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage remove <uye> <miktar>`

#### `f.rage set`
**🎮 set 🎮**
Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`
- Syntaxformat: ```
f.set```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage set <uye> <miktar>`

#### `f.rank`
**⭐ rank ⭐**
Shows a member's level card.

**Usage:** `{prefix}rank [@üye]` • `/rank [@üye]`
- Syntaxformat: ```
f.rank```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rank [member]`

#### `f.roll`
**🎮 roll 🎮**
Roll a dice.

**Usage:** `{prefix}roll`
- Syntaxformat: ```
f.[roll|dice]```
- Kurzform-Aliase: `dice`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/roll [yuz]`

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Set up the private voice room system.

Quick setup creates the category and hub channel; an existing voice channel can be configured too.

**Usage:** `{prefix}room-setup` • `/oda-kurulum`
- Syntaxformat: ```
f.[room-setup|oda|oda-kurulum]```
- Kurzform-Aliase: `oda` `oda-kurulum`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.rps`
**🎮 rps 🎮**
Play Rock Paper Scissors.

**Usage:** `{prefix}rps`
- Syntaxformat: ```
f.rps```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rps <secim>`

#### `f.say`
**🎮 say 🎮**
Make the bot say something.

**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`
- Syntaxformat: ```
f.say```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/say <mesaj> [hedef]`

#### `f.ses`
**🔨 SES 🔨**
Voice group entry point: list sub-commands.

**Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
• `/ses mute user:@member reason:reason`
- Basissignatur der Gruppe: ```json
f.ses```
- Verfügbare Unterbefehle: `ses deafen` - Stellt ein Mitglied in einem Sprachkanal taub
`ses disconnect` - Trennt ein Mitglied von seinem Sprachkanal
`ses move` - Verschiebt ein Mitglied in einen anderen Sprachkanal
`ses mute` - Stellt ein Mitglied in einem Sprachkanal stumm
`ses undeafen` - Hebt die Taubstellung eines Mitglieds im Sprachkanal auf
`ses unmute` - Hebt die Stummschaltung eines Mitglieds im Sprachkanal auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ses`

#### `f.ses deafen`
**🔨 deafen 🔨**
Deafen a member in a voice channel.

**Usage:** `{prefix}ses deafen <@member> [reason]` • `/ses deafen user:@member reason:reason`
Legacy prefix `f.vdeafen` kept via prefix-only shim below.
- Syntaxformat: ```
f.[deafen|vdeafen]```
- Kurzform-Aliase: `vdeafen`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses deafen <user> [reason]`

#### `f.ses disconnect`
**🔨 disconnect 🔨**
Disconnect a member from their voice channel.

**Usage:** `{prefix}ses disconnect <@member> [reason]` • `/ses disconnect user:@member reason:reason`
Legacy prefix `f.vdisconnect` kept via prefix-only shim below.
- Syntaxformat: ```
f.[disconnect|vdisconnect]```
- Kurzform-Aliase: `vdisconnect`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses disconnect <user> [reason]`

#### `f.ses move`
**🔨 move 🔨**
Move a member to another voice channel.

**Usage:** `{prefix}ses move <@member> <#voice-channel> [reason]` • `/ses move user:@member channel:voice reason:reason`
Legacy prefix `f.vmove` kept via prefix-only shim below.
- Syntaxformat: ```
f.[move|vmove]```
- Kurzform-Aliase: `vmove`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses move <user> <channel> [reason]`

#### `f.ses mute`
**🔨 mute 🔨**
Mute a member in a voice channel.

**Usage:** `{prefix}ses mute <@member> [reason]` • `/ses mute user:@member reason:reason`
Legacy prefix `f.vmute` kept via prefix-only shim below.
- Syntaxformat: ```
f.[mute|vmute]```
- Kurzform-Aliase: `vmute`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses mute <user> [reason]`

#### `f.ses undeafen`
**🔨 undeafen 🔨**
Undeafen a member in a voice channel.

**Usage:** `{prefix}ses undeafen <@member> [reason]` • `/ses undeafen user:@member reason:reason`
Legacy prefix `f.vundeafen` kept via prefix-only shim below.
- Syntaxformat: ```
f.[undeafen|vundeafen]```
- Kurzform-Aliase: `vundeafen`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses undeafen <user> [reason]`

#### `f.ses unmute`
**🔨 unmute 🔨**
Unmute a member in a voice channel.

**Usage:** `{prefix}ses unmute <@member> [reason]` • `/ses unmute user:@member reason:reason`
Legacy prefix `f.vunmute` kept via prefix-only shim below.
- Syntaxformat: ```
f.[unmute|vunmute]```
- Kurzform-Aliase: `vunmute`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses unmute <user> [reason]`

#### `f.setup`
**⚙️ SETUP ⚙️**
Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`
- Basissignatur der Gruppe: ```json
f.setup```
- Verfügbare Unterbefehle: `setup sync-roles` - Synchronisiert die Mitgliederrollen mit der Datenbank.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/setup`

#### `f.setup sync-roles`
**⚙️ sync-roles ⚙️**
Sync member roles with the database.

**Usage:** `{prefix}setup sync-roles` • `/setup sync-roles`
Legacy prefix `f.sync_roles` also works (prefix-only shim in Commands/role_sync.py).
- Syntaxformat: ```
f.sync-roles```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/setup sync-roles`

#### `f.slap`
**🎮 slap 🎮**
Slap someone.

**Usage:** `{prefix}slap`
- Syntaxformat: ```
f.slap```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.slowmode`
**🔨 slowmode 🔨**
Legacy prefix alias for `/kanal slowmode` (same leaf body).
- Syntaxformat: ```
f.[slowmode|yavasmod|slow]```
- Kurzform-Aliase: `yavasmod` `slow`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.social`
**💰 SOCIAL 💰**
Social economy commands: robbery and marriage.
- Basissignatur der Gruppe: ```json
f.social```
- Verfügbare Unterbefehle: `social divorce` - Beendet deine Ehe.
`social marry` - Macht einem Mitglied einen Heiratsantrag.
`social rob` - Versucht, ein anderes Mitglied auszurauben.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/social`

#### `f.social divorce`
**💰 divorce 💰**
Ends your marriage.
- Syntaxformat: ```
f.divorce```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social divorce`

#### `f.social marry`
**💰 marry 💰**
Proposes marriage to a member.
- Syntaxformat: ```
f.marry```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social marry [kullanici]`

#### `f.social rob`
**💰 rob 💰**
Attempts to rob another member.
- Syntaxformat: ```
f.[rob|steal]```
- Kurzform-Aliase: `steal`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social rob [kullanici]`

#### `f.softban`
**🔨 softban 🔨**
Legacy prefix alias for `/ban softban` (same leaf body).
- Syntaxformat: ```
f.softban```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.suggest`
**💡 SUGGEST 💡**
Submits a suggestion to the server (prefix) or opens the setup panel.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>`
- Basissignatur der Gruppe: ```json
f.[suggest|oneri]```
- Verfügbare Unterbefehle: `suggest approve` - Approves a suggestion.
`suggest channel` - Sets the server's suggestion channel.
`suggest consider` - Takes a suggestion under consideration.
`suggest deny` - Rejects a suggestion.
`suggest send` - Submits a new suggestion to the server.

- Kurzform-Aliase: `oneri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/suggest`

#### `f.suggest approve`
**💡 approve 💡**
Approves a suggestion.

**Usage:** `{prefix}suggest approve <id> [reason]` • `/suggest approve suggestion_id:<id> reason:<note>`
- Syntaxformat: ```
f.approve```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest approve [suggestion_id] [reason]`

#### `f.suggest channel`
**💡 channel 💡**
Sets the server's suggestion channel.

**Usage:** `{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`
- Syntaxformat: ```
f.channel```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest channel [channel]`

#### `f.suggest consider`
**💡 consider 💡**
Takes a suggestion under consideration.

**Usage:** `{prefix}suggest consider <id> [reason]` • `/suggest consider suggestion_id:<id> reason:<note>`
- Syntaxformat: ```
f.consider```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest consider [suggestion_id] [reason]`

#### `f.suggest deny`
**💡 deny 💡**
Rejects a suggestion.

**Usage:** `{prefix}suggest deny <id> [reason]` • `/suggest deny suggestion_id:<id> reason:<note>`
- Syntaxformat: ```
f.deny```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest deny [suggestion_id] [reason]`

#### `f.suggest send`
**💡 send 💡**
Submits a new suggestion to the server.

**Usage:** `/suggest send metin:<your suggestion>` • `{prefix}suggest <your suggestion>` • `{prefix}suggest gonder <your suggestion>`
- Syntaxformat: ```
f.[send|gonder]```
- Kurzform-Aliase: `gonder`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest send <metin>`

#### `f.sync`
**⚙️ sync ⚙️**
Syncs slash commands to this server.

**Usage:** `{prefix}sync` • `/sync`
- Syntaxformat: ```
f.sync```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/sync`

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Sync member roles with the database (legacy prefix path).

**Usage:** `{prefix}sync_roles` • `/setup sync-roles`
- Syntaxformat: ```
f.[sync_roles|rol_senkronize|rolesync]```
- Kurzform-Aliase: `rol_senkronize` `rolesync`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Remove economy balance from a user (legacy prefix path).

**Usage:** `{prefix}takemoney <@user/ID/username> <amount>` • `/owner eco-take target:<user> amount:<amount>`
- Syntaxformat: ```
f.[takemoney|ecotake]```
- Kurzform-Aliase: `ecotake`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.ticket`
**🎫 TICKET 🎫**
Opens the support ticket setup panel.

**Usage:** `{prefix}ticket` • `/ticket`
- Basissignatur der Gruppe: ```json
f.[ticket|bilet]```
- Verfügbare Unterbefehle: `ticket add` - Adds a member to the ticket.
`ticket remove` - Removes a member from the ticket.
`ticket setup` - Öffnet das Panel für die Server-Einrichtung und -Verwaltung.

- Kurzform-Aliase: `bilet`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ticket`

#### `f.ticket add`
**🎫 add 🎫**
Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`
- Syntaxformat: ```
f.add```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket add [member]`

#### `f.ticket remove`
**🎫 remove 🎫**
Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`
- Syntaxformat: ```
f.remove```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket remove [member]`

#### `f.ticket setup`
**🎫 setup 🎫**
Sends the support panel to the current channel.

**Usage:** `{prefix}ticket setup` • `/ticket setup`
- Syntaxformat: ```
f.setup```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket setup`

#### `f.tickle`
**🎮 tickle 🎮**
Tickle someone.

**Usage:** `{prefix}tickle`
- Syntaxformat: ```
f.tickle```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Timeout group entry point.

Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
working by delegating to the timeout leaf.

**Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
- Basissignatur der Gruppe: ```json
f.timeout```
- Verfügbare Unterbefehle: `timeout timeout` - Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit
`timeout untimeout` - Hebt die Auszeit eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/timeout`

#### `f.timeout timeout`
**🔨 timeout 🔨**
Timeout a member for the given duration.

**Usage:** `{prefix}timeout timeout <@member> <minutes> [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
Legacy prefix `f.timeout <@member> [minutes] [reason]` also works (group callback).
- Syntaxformat: ```
f.timeout```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/timeout timeout [user] [minutes] [reason]`

#### `f.timeout untimeout`
**🔨 untimeout 🔨**
Remove a member's timeout.

**Usage:** `{prefix}timeout untimeout <@member> [reason]` • `/timeout untimeout user:@member reason:reason`
Legacy prefix `f.untimeout` kept via prefix-only shim below.
- Syntaxformat: ```
f.untimeout```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/timeout untimeout [user] [reason]`

#### `f.trivia`
**🎮 trivia 🎮**
Play a trivia question.

**Usage:** `{prefix}trivia`
- Syntaxformat: ```
f.trivia```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/trivia`

#### `f.tur`
**🧭 tur 🧭**
Button help tour for new members: pick a category, try an example.

**Usage:** `{prefix}tur` • `/tur`

Responses are visible only to you; a wrong button breaks nothing.
For the full list use `{prefix}help` or `/help`.
- Syntaxformat: ```
f.[tur|yardim-panel|rehber|baslangic]```
- Kurzform-Aliase: `yardim-panel` `rehber` `baslangic`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/tur`

#### `f.unban`
**🔨 unban 🔨**
Legacy prefix alias for `/ban unban` (same leaf body).
- Syntaxformat: ```
f.unban```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.untimeout`
**🔨 untimeout 🔨**
Legacy prefix alias for `/timeout untimeout` (same leaf body).
- Syntaxformat: ```
f.untimeout```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.userinfo`
**🔧 userinfo 🔧**
View detailed information about a user.

**Usage:** `{prefix}userinfo [@user]`
- Syntaxformat: ```
f.[userinfo|ui|whois]```
- Kurzform-Aliase: `ui` `whois`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/userinfo [uye]`

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).
- Syntaxformat: ```
f.vdeafen```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).
- Syntaxformat: ```
f.vdisconnect```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.vmove`
**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).
- Syntaxformat: ```
f.vmove```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.vmute`
**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).
- Syntaxformat: ```
f.vmute```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).
- Syntaxformat: ```
f.vundeafen```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).
- Syntaxformat: ```
f.vunmute```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.wallet`
**💰 WALLET 💰**
Shows wallet and bank balance.
- Basissignatur der Gruppe: ```json
f.[wallet|balance|bal]```
- Verfügbare Unterbefehle: `wallet cooldowns` - Zeigt deine Wirtschaft-Abklingzeiten.
`wallet deposit` - Zahlt Geld von deiner Brieftasche auf dein Bankkonto ein.
`wallet leaderboard` - Listet die reichsten Mitglieder des Servers auf.
`wallet profile` - Shows your economy profile.
`wallet withdraw` - Hebt Geld von deinem Bankkonto in deine Brieftasche ab.

- Kurzform-Aliase: `balance` `bal`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/wallet`

#### `f.wallet cooldowns`
**💰 cooldowns 💰**
Shows your economy cooldowns.
- Syntaxformat: ```
f.[cooldowns|cd]```
- Kurzform-Aliase: `cd`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet cooldowns`

#### `f.wallet deposit`
**💰 deposit 💰**
Deposits money from wallet to bank.
- Syntaxformat: ```
f.[deposit|dep]```
- Kurzform-Aliase: `dep`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet deposit [miktar]`

#### `f.wallet leaderboard`
**💰 leaderboard 💰**
Lists the richest members of the server.
- Syntaxformat: ```
f.[leaderboard|lb|richest]```
- Kurzform-Aliase: `lb` `richest`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet leaderboard`

#### `f.wallet profile`
**💰 profile 💰**
Shows your economy profile.
- Syntaxformat: ```
f.[profile|prof]```
- Kurzform-Aliase: `prof`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet profile [kullanici]`

#### `f.wallet withdraw`
**💰 withdraw 💰**
Withdraws money from bank to wallet.
- Syntaxformat: ```
f.[withdraw|with]```
- Kurzform-Aliase: `with`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet withdraw [miktar]`

#### `f.warn`
**🔨 warn 🔨**
Warn a user and record it in the database.

**Usage:** `{prefix}warn <@member> [reason]` • `/warn user:@member reason:reason`
- Syntaxformat: ```
f.warn```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/warn <user> [reason]`

#### `f.warns`
**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- Syntaxformat: ```
f.[warns|warnlist]```
- Kurzform-Aliase: `warnlist`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.wave`
**🎮 wave 🎮**
Wave at someone.

**Usage:** `{prefix}wave`
- Syntaxformat: ```
f.wave```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`
- Syntaxformat: ```
f.whitelistpanel```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.work`
**💰 work 💰**
Earns money by working.
- Syntaxformat: ```
f.work```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/work`

#### `f.yeet`
**🎮 yeet 🎮**
Yeet someone.

**Usage:** `{prefix}yeet`
- Syntaxformat: ```
f.yeet```
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Permission group entry point: list the sub-commands.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases.
- Basissignatur der Gruppe: ```json
f.[yetki|permission]```
- Verfügbare Unterbefehle: `yetki komut-ac` - Aktiviert einen deaktivierten Befehl serverweit wieder.
`yetki komut-kapat` - Deaktiviert einen Befehl serverweit.
`yetki liste` - Listet den Verlauf der Moderationsaktionen des Servers
`yetki panel-ekle` - Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel.
`yetki panel-liste` - Listet Personen und Rollen mit Zugriff aufs Webpanel auf.
`yetki panel-sil` - Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.
`yetki rol-ekle` - Gewährt einer Rolle die Berechtigung, einen Befehl zu verwenden.
`yetki rol-kaldir` - Entzieht einer Rolle die Berechtigung für einen Befehl.

- Kurzform-Aliase: `permission`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/yetki`

#### `f.yetki komut-ac`
**🛡️ komut-ac 🛡️**
Re-enable a command server-wide.

**Usage:** `{prefix}command-enable <komut>` • `/yetki komut-ac komut_adi:<komut>`
Legacy prefix `f.komut-ac` kept as alias (top-level shim below).
- Syntaxformat: ```
f.[komut-ac|command-enable]```
- Kurzform-Aliase: `command-enable`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki komut-ac <komut_adi>`

#### `f.yetki komut-kapat`
**🛡️ komut-kapat 🛡️**
Disable a command server-wide.

**Usage:** `{prefix}command-disable <komut>` • `/yetki komut-kapat komut_adi:<komut>`
Legacy prefix `f.komut-kapat` kept as alias (top-level shim below).
- Syntaxformat: ```
f.[komut-kapat|command-disable]```
- Kurzform-Aliase: `command-disable`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki komut-kapat <komut_adi>`

#### `f.yetki liste`
**🛡️ liste 🛡️**
List this server's custom command permissions.

**Usage:** `{prefix}permission list` • `/yetki liste`
Legacy prefix `f.yetki listele` kept as alias.
- Syntaxformat: ```
f.[liste|list|listele]```
- Kurzform-Aliase: `list` `listele`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki liste`

#### `f.yetki panel-ekle`
**🛡️ panel-ekle 🛡️**
Grant a role/member web-panel access.

**Usage:** `{prefix}panel-permission add <hedef> <read|write>` • `/yetki panel-ekle hedef:<hedef> seviye:<seviye>`
- Syntaxformat: ```
f.panel-ekle```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-ekle <hedef> <seviye>`

#### `f.yetki panel-liste`
**🛡️ panel-liste 🛡️**
List web-panel permission holders.

**Usage:** `{prefix}panel-permission list` • `/yetki panel-liste`
- Syntaxformat: ```
f.panel-liste```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-liste`

#### `f.yetki panel-sil`
**🛡️ panel-sil 🛡️**
Remove a role/member's web-panel access.

**Usage:** `{prefix}panel-permission remove <hedef>` • `/yetki panel-sil hedef:<hedef>`
- Syntaxformat: ```
f.panel-sil```
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-sil <hedef>`

#### `f.yetki rol-ekle`
**🛡️ rol-ekle 🛡️**
Grant a role permission to use a command.

**Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
Legacy prefix `f.yetki ekle ...` kept as alias.
- Syntaxformat: ```
f.[rol-ekle|add|ekle]```
- Kurzform-Aliase: `add` `ekle`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki rol-ekle <komut_adi> <rol>`

#### `f.yetki rol-kaldir`
**🛡️ rol-kaldir 🛡️**
Remove a role's permission for a command.

**Usage:** `{prefix}permission remove <komut> <@rol>` • `/yetki rol-kaldir komut_adi:<komut> rol:<rol>`
Legacy prefix `f.yetki kaldir ...` kept as alias.
- Syntaxformat: ```
f.[rol-kaldir|remove|kaldir]```
- Kurzform-Aliase: `remove` `kaldir`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki rol-kaldir <komut_adi> <rol>`

### Slash-Gruppen (Präfix-Gegenstück kann anders heißen)
- `/bot` — Bot-Info: über den Bot und seine Besitzer auflisten
- `/bot about` — Zeigt Version, Latenz und Systemauslastung des Bots.
- `/bot owners` — Listet die Bot-Besitzer auf.
- `/etkilesim` — Soziale Interaktionsaktionen: Ohrfeige, Umarmen, Tanzen und mehr
- `/etkilesim bite [uye]` — Beißt scherzhaft ein Mitglied
- `/etkilesim blush [uye]` — Errötet (optional wegen eines Mitglieds)
- `/etkilesim boop [uye]` — Boopt scherzhaft die Nase eines Mitglieds
- `/etkilesim cry [uye]` — Weint (optional wegen eines Mitglieds)
- `/etkilesim cuddle [uye]` — Kuschelt mit einem Mitglied
- `/etkilesim dance [uye]` — Tanzt (optional mit einem Mitglied)
- `/etkilesim highfive [uye]` — Klatscht mit einem Mitglied ab
- `/etkilesim hug [uye]` — Umarmt ein Mitglied
- `/etkilesim kiss [uye]` — Küsst ein Mitglied
- `/etkilesim laugh [uye]` — Lacht (optional über ein Mitglied)
- `/etkilesim lick [uye]` — Leckt scherzhaft ein Mitglied ab
- `/etkilesim pat [uye]` — Streichelt den Kopf eines Mitglieds
- `/etkilesim poke [uye]` — Stupst scherzhaft ein Mitglied
- `/etkilesim punch [uye]` — Schlägt scherzhaft ein Mitglied
- `/etkilesim slap [uye] [sebep]` — Ohrfeigt scherzhaft ein Mitglied
- `/etkilesim tickle [uye]` — Kitzelt scherzhaft ein Mitglied
- `/etkilesim wave [uye]` — Winkt einem Mitglied zu
- `/etkilesim yeet [uye]` — Wirft scherzhaft ein Mitglied in den Weltraum
- `/oda-kurulum` — Özel ses odası sistemini kurar.
- `/olcu` — Spaß-Messbefehle: Schwulen-, Autismus-, IQ- und Liebes-Quote
- `/olcu howaustic [uye]` — Misst scherzhaft die Autismus-Quote einer Person
- `/olcu howgay [uye]` — Misst scherzhaft die Schwulen-Quote einer Person
- `/olcu iq [uye]` — Misst scherzhaft täglich den IQ einer Person
- `/olcu love <uye> [uye2]` — Misst die Liebe zwischen zwei Personen
- `/profil` — Profilbilder: Avatar und Banner
- `/profil avatar [uye]` — Zeigt das Profilbild eines Benutzers.
- `/profil banner [uye]` — Zeigt das Profilbanner-Bild eines Benutzers.
- `/rastgele` — Zufällige Inhalte: Witz, interessanter Fakt und Mock-Text
- `/rastgele fact` — Sendet einen zufälligen interessanten Fakt
- `/rastgele joke` — Ruft einen zufälligen Witz ab
- `/rastgele mock <mesaj>` — Verwandelt deinen Text in spöttische Wechselschreibung


## 4. Panel-Einstiege

### Einstieg zum Moderationspanel
**🛡️ Moderator-Steuerungspanel**
Bitte wähle unten die gewünschte Aktion aus. Zerstörerische Aktionen durchlaufen einen Bestätigungsschritt.
- Mitgliederaktionen: Kick • Ban • Softban • Mute/Unmute • Unban
- Kanalaktionen: Purge • Nuke • Lock/Unlock • Slowmode
*Kumiho • /modpanel*
**Steuerung:**
- 👢 Kick
- 🔨 Ban
- 🧹 Softban
- ⏱️ Mute/Unmute
- ✅ Unban
- 🧹 Purge
- ☢️ Nuke
- 🔒 Lock / Unlock
- ⏳ Slowmode

### Hauptmenü der Server-Einrichtung
**⚙️ Kumiho System-Einrichtungsmenü**
Bitte wähle aus dem Menü unten das System, das du konfigurieren möchtest.
**Steuerung:**
- 🛠️ Wähle ein System...
  - 📝 Log-System — Logkanäle und Schalter-Einstellungen
  - 🎫 Ticket-System — Einstellungen des Support-Ticket-Systems
  - 🎙️ Private Voice-Räume — System zur Erstellung von eigenen Voice-Räumen durch Nutzer
  - 📈 Level-System — XP- und Rollenbelohnungssystem
  - 📋 Bewerbungssystem — Formular- und Mitarbeiter-Bewerbungssystem
  - 💡 Vorschlagssystem — System zum Einreichen und Abstimmen von Vorschlägen
  - 🛡️ AutoMod — Filter für Beleidigungen, Spam und Links
  - 💬 Forum-Systeme — Server-Forum einrichten
  - 🎉 Giveaway-System — Einstellungen des Giveaway-Managers
  - 🌐 Sprache — Standardsprache des Servers

### Einstieg zum Wirtschaftspanel
**ℹ️ Wirtschafts-Panel**
Drücke auf **Kaufen**, um einen Gegenstand zu kaufen, und auf **Gegenstand verkaufen**, um einen zu verkaufen; Auswahl, Menge und Bestätigung laufen alle im Panel.
*Kumiho • /econpanel*
**Steuerung:**
- 🛒 Kaufen
- 🪙 Gegenstand verkaufen
- 💰 Guthaben
- 🎒 Inventar

### Info-Panel zu Support-Tickets
**🎫 Einrichtung des Ticket-Systems**
Klicke auf die Schaltfläche **Ticket-Menü senden**, um das Panel, über das Nutzer Support-Anfragen öffnen können, in diesen Kanal zu senden.

Konfiguriere Kategorie, Teamrollen und Log-Kanal über das **Web-Dashboard**.
- Panel einrichten: `/ticket` • `f.ticket`
- Support-Panel senden: `/ticket setup` • `f.ticket setup`
- Mitglied hinzufügen / entfernen: `/ticket add|remove`
*Kumiho • Support & Kommunikation*
**Steuerung:**
- 💾 Kaydet [disabled]
- ✨ Hızlı Kurulum
- 🗑️
- 📩 Destek Paneli Gönder

### Einstieg zum Support-Ticket-Panel
**🎟️ Support-Center**
Hast du eine Frage? Klicke auf die Schaltfläche **Ticket öffnen** unten, um unser Support-Team zu kontaktieren.
- Wie funktioniert das?: 1️⃣ Klicke auf die Schaltfläche **Ticket öffnen**
2️⃣ Gib den Grund für deine Anfrage in das sich öffnende Formular ein
3️⃣ Ein privater Support-Kanal wird für dich erstellt
*Kumiho • Support-Center*
**Steuerung:**
- 🎟️ Ticket öffnen
**✅ Support-Panel gesendet**
Das Panel wurde in den Kanal <#2002> gesendet. Nutzer können jetzt über die Schaltfläche Tickets öffnen.
*Kumiho • Support & Kommunikation*

### Einstiege zu Bewerbungsformularen
- Formular ausfüllen
- Genehmigen
- Ablehnen
- 🎫 Ticket öffnen
- ⚙️ Einstellungen


## 5. Beispiel-Fehlermeldungen

### Wenn ein unbekannter Befehl getippt wird
**❌ Befehl nicht gefunden**
Der gesuchte Befehl wurde nicht gefunden. Prüfe die Schreibweise und versuche es erneut.
Gib `f.help` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Hilfe

### Wenn die Berechtigung fehlt
**❌ Zugriff verweigert**
Du benötigst folgende Berechtigung(en), um diesen Befehl zu verwenden: `ban_members`.
Gib `f.help ban` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Hilfe

### Wenn eine besondere Rolle nötig ist
**❌ Zugriff verweigert**
Du hast nicht die über das Webpanel zugewiesene Sonderrolle, die für die Verwendung dieses Befehls erforderlich ist.
Gib `f.help timeout` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Hilfe

### Wenn ein erforderliches Argument fehlt
**❌ Fehlende Information**
Die Information `user` fehlt. Fülle den Befehl korrekt aus und versuche es erneut.

**Beispiel für die Verwendung:** `f.warn <user> [reason]`
Gib `f.help warn` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Hilfe

### Wenn zu oft verwendet (Wartezeit)
**⏳ Bitte einen Moment warten**
Du musst ****37 Sekunden**** warten, bevor du diesen Befehl erneut verwenden kannst.
Gib `f.help daily` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Hilfe


## 6. Ablauf der Sprachauswahl

### Sprachschranke vor der Tour
**👋 Kumiho'ya hoş geldin! / 👋 Welcome to Kumiho!**
Önce dilini seç / Pick your language first:

(Şimdilik geç — sonra /language ile değiştirebilirsin. / Skip for now — you can change it later with /language.)
*Yanıtlar yalnızca sana görünür • Kumiho Turu*
**Steuerung:**
- Türkçe
- English
- Geç/Skip

### Persönliches Sprachpanel (Mitgliedssicht)
**🌐 Dilin / Your language**
Şu an: **de** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**

Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours.
**Steuerung:**
- Türkçe
- English
- Sıfırla / Reset

### Persönliches Sprachpanel (Adminsicht)
**🌐 Dilin / Your language**
Şu an: **de** (tercihin / your preference) · Sunucu varsayılanı / Server default: **English**

Bir dil seç veya kendi tercihini sıfırla. / Pick a language or reset yours.
**Steuerung:**
- Türkçe
- English
- Sıfırla / Reset
- Sunucu: Türkçe
- Sunucu: English ✅ [disabled]

Nach der Auswahl öffnet sich die Tour in der gewählten Sprache (siehe Abschnitt 2).
