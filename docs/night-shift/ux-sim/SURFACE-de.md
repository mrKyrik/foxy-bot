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
- `f.[language|dil]`: Öffnet das Sprach-Panel (nur für dich sichtbar).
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
- `f.timeout`: Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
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
- `f.leaderboard`: Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- `f.level`: Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- `f.[market|shop|store]`: Listet die Gegenstände im Wirtschafts-Shop auf.
- `f.[pay|give]`: Sendet Geld an ein anderes Mitglied.
- `f.perk`: Verwaltet deine gekauften Wirtschafts-Vorteile.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 3
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.rank`: Zeigt die Level-Karte eines Mitglieds.
- `f.social`: Soziale Wirtschafts-Befehle: Raub und Heirat.
- `f.[wallet|balance|bal]`: Zeigt dein Brieftaschen- und Bankguthaben.
- `f.work`: Verdient Geld durch Arbeit.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Bewerbungen & Formulare — Seite 1
**📝 Bewerbungen & Formulare 📝**
**Bewerbungen & Formulare Befehle.**

**Befehlsliste:**
- `f.[form|basvuru|app]`: Öffnet das Einrichtungs-Panel für das Formular-System.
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
- `f.[oneripanel|suggestpanel]`: Öffnet ein Panel, das ausstehende Vorschläge in einem Auswahlmenü auflistet und sie genehmigen, ablehnen oder prüfen lässt.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Allgemeine Tools — Seite 2
**🎉 Allgemeine Tools 🎉**
**Allgemeine Tools Befehle.**

**Befehlsliste:**
- `f.owners`: Listet die Bot-Besitzer auf.
- `f.ping`: Misst die Antwortlatenz des Bots.
- `f.[suggest|oneri]`: Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.
- `f.[tur|yardim-panel|rehber|baslangic]`: Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.
- `f.[userinfo|ui|whois]`: Zeigt detaillierte Informationen zu einem Benutzer.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Private Voice-Räume — Seite 1
**🎙️ Private Voice-Räume 🎙️**
**Private Voice-Räume Befehle.**

**Befehlsliste:**
- `f.[room-setup|oda|oda-kurulum]`: Richtet das System für private Sprachräume ein.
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
- `f.[form|basvuru|app]`: Öffnet das Einrichtungs-Panel für das Formular-System.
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
- `f.[language|dil]`: Öffnet das Sprach-Panel (nur für dich sichtbar).

**⭐ Wachstum & Wirtschaft ⭐**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[carpanpanel|multiplierpanel|carpan_panel]`: Opens the XP multiplier removal panel (Select instead of typing a role).
- `f.leaderboard`: Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- `f.level`: Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- `f.rank`: Zeigt die Level-Karte eines Mitglieds.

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
- `f.timeout`: Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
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
- `f.[room-setup|oda|oda-kurulum]`: Richtet das System für private Sprachräume ein.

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
- `f.[oneripanel|suggestpanel]`: Öffnet ein Panel, das ausstehende Vorschläge in einem Auswahlmenü auflistet und sie genehmigen, ablehnen oder prüfen lässt.
- `f.[suggest|oneri]`: Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.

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
Bannt ein Mitglied dauerhaft vom Server
- Basissignatur der Gruppe: ```json
f.ban```
- Verfügbare Unterbefehle: `ban ban` - Bannt ein Mitglied dauerhaft vom Server
`ban softban` - Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
`ban unban` - Hebt die Sperre eines gebannten Benutzers auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- Basissignatur der Gruppe: ```json
f.[category-permissions|kategori-izinleri]```
- Verfügbare Unterbefehle: `category-permissions set-role` - Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
`category-permissions sync` - Synchronisiert die Slash-Befehle mit diesem Server.

- Kurzform-Aliase: `kategori-izinleri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db`
**⚙️ DB ⚙️**
Zeigt die Datenbank- & Dashboard-Log-Schalter.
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
Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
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
Verwaltet deine virtuelle Farm.
- Basissignatur der Gruppe: ```json
f.farm```
- Verfügbare Unterbefehle: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.form`
**📝 FORM 📝**
Öffnet das Einrichtungs-Panel für das Formular-System.
- Basissignatur der Gruppe: ```json
f.[form|basvuru|app]```
- Verfügbare Unterbefehle: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Erstellt ein neues benutzerdefiniertes Formular (Protokoll-, Rollenbewerbungs- oder Beichtformular).
`form sil` - Löscht den angegebenen Textkanal dauerhaft

- Kurzform-Aliase: `basvuru` `app`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Erstellt und verwaltet Forumskanäle
- Basissignatur der Gruppe: ```json
f.forum```
- Verfügbare Unterbefehle: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.gamble`
**💰 GAMBLE 💰**
Spielt Kopf oder Zahl mit einem Einsatz.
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
Startet und verwaltet Gewinnspiele.
- Basissignatur der Gruppe: ```json
f.[giveaway|gway|cekilis]```
- Verfügbare Unterbefehle: `giveaway end` - Beendet ein aktives Gewinnspiel vorzeitig.
`giveaway list` - Listet die aktiven Gewinnspiele auf diesem Server auf.
`giveaway reroll` - Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
`giveaway start` - Startet ein Gewinnspiel im aktuellen Kanal.

- Kurzform-Aliase: `gway` `cekilis`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.inventory`
**💰 INVENTORY 💰**
Zeigt dein Inventar.
- Basissignatur der Gruppe: ```json
f.[inventory|inv]```
- Verfügbare Unterbefehle: `inventory use` - Uses a usable item from inventory.

- Kurzform-Aliase: `inv`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.kanal`
**🔨 KANAL 🔨**
Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- Basissignatur der Gruppe: ```json
f.kanal```
- Verfügbare Unterbefehle: `kanal nuke` - Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
`kanal olustur` - Erstellt einen neuen Textkanal auf dem Server
`kanal sil` - Löscht den angegebenen Textkanal dauerhaft
`kanal slowmode` - Stellt die Slowmode-Verzögerung des Kanals ein

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- Basissignatur der Gruppe: ```json
f.kayit```
- Verfügbare Unterbefehle: `kayit liste` - Listet den Verlauf der Moderationsaktionen des Servers.
`kayit uyari-sil` - Löscht einen einzelnen Verwarnungseintrag aus dem System
`kayit uyarilar` - Listet die Verwarnungen eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- Basissignatur der Gruppe: ```json
f.leaderboard```
- Verfügbare Unterbefehle: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.level`
**⭐ LEVEL ⭐**
Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- Basissignatur der Gruppe: ```json
f.level```
- Verfügbare Unterbefehle: `level add` - Manually adds XP to a member.
`level channel_remove` - Deaktiviert den Kanal für Level-Up-Ankündigungen.
`level channel_set` - Legt den Kanal für Level-Up-Ankündigungen fest.
`level ignore_add` - Nimmt einen Kanal von XP-Gewinn aus.
`level ignore_remove` - Entfernt die XP-Ausnahme eines Kanals.
`level multiplier_add` - Fügt einer Rolle einen XP-Multiplikator hinzu.
`level multiplier_list` - Listet die definierten XP-Multiplikatoren auf.
`level multiplier_remove` - Entfernt den XP-Multiplikator einer Rolle.
`level rank_bg` - Erstellt einen temporären Link, um den Hintergrund deiner Rang-Karte auf der Website zu ändern.
`level rank_color` - Ändert die Themenfarbe deiner Rang-Karte.
`level remove` - Manually removes XP from a member.
`level reward_add` - Definiert eine Rollen-Belohnung für ein Level.
`level reward_list` - Listet die definierten Rollen-Belohnungen für Level auf.
`level reward_remove` - Entfernt die Rollen-Belohnung eines Levels.
`level xp_rate_set` - Legt den XP-Bereich pro Nachricht für den Server fest.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log`
**⚙️ LOG ⚙️**
Öffnet das Panel zur Einrichtung des Log-Systems.
- Basissignatur der Gruppe: ```json
f.log```
- Verfügbare Unterbefehle: `log app` - Keine Beschreibung.
`log invite` - Keine Beschreibung.
`log mod` - Keine Beschreibung.
`log role` - Keine Beschreibung.
`log server` - Keine Beschreibung.
`log set` - Legt den Kanal für einen Log-Typ fest.
`log text` - Keine Beschreibung.
`log ticket` - Keine Beschreibung.
`log voice` - Keine Beschreibung.
`log warn` - Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.market`
**💰 MARKET 💰**
Listet die Gegenstände im Wirtschafts-Shop auf.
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
Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- Basissignatur der Gruppe: ```json
f.[panel-permission|panel-yetki]```
- Verfügbare Unterbefehle: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Kurzform-Aliase: `panel-yetki`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.perk`
**💰 PERK 💰**
Verwaltet deine gekauften Wirtschafts-Vorteile.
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
`rage set` - Legt den Kanal für den angegebenen Log-Typ fest (Typen: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).

- Kurzform-Aliase: `ragebait` `rb`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ses`
**🔨 SES 🔨**
Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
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
Öffnet das Panel für die Server-Einrichtung und -Verwaltung.
- Basissignatur der Gruppe: ```json
f.setup```
- Verfügbare Unterbefehle: `setup sync-roles` - Synchronisiert die Mitgliederrollen mit der Datenbank.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.social`
**💰 SOCIAL 💰**
Soziale Wirtschafts-Befehle: Raub und Heirat.
- Basissignatur der Gruppe: ```json
f.social```
- Verfügbare Unterbefehle: `social divorce` - Beendet deine Ehe.
`social marry` - Macht einem Mitglied einen Heiratsantrag.
`social rob` - Versucht, ein anderes Mitglied auszurauben.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.suggest`
**💡 SUGGEST 💡**
Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.
- Basissignatur der Gruppe: ```json
f.[suggest|oneri]```
- Verfügbare Unterbefehle: `suggest approve` - Genehmigt einen Vorschlag.
`suggest channel` - Legt den Kanal für Vorschläge des Servers fest.
`suggest consider` - Nimmt einen Vorschlag zur Prüfung an.
`suggest deny` - Lehnt einen Vorschlag ab.
`suggest send` - Reicht einen neuen Vorschlag auf dem Server ein.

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
Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- Basissignatur der Gruppe: ```json
f.timeout```
- Verfügbare Unterbefehle: `timeout timeout` - Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
`timeout untimeout` - Hebt die Auszeit eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.wallet`
**💰 WALLET 💰**
Zeigt dein Brieftaschen- und Bankguthaben.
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
Verwaltet Befehls- und Panel-Berechtigungen.
- Basissignatur der Gruppe: ```json
f.[yetki|permission]```
- Verfügbare Unterbefehle: `yetki komut-ac` - Aktiviert einen deaktivierten Befehl serverweit wieder.
`yetki komut-kapat` - Deaktiviert einen Befehl serverweit.
`yetki liste` - Listet die benutzerdefinierten Berechtigungen des Servers für Befehle auf.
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
- ➡️ Weiter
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
- ➡️ Weiter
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
- ➡️ Weiter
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
Verdiene XP durchs Reden und steige in der Rangliste auf. XP sind Punkte, die du beim Chatten sammelst; sammle XP, um aufzusteigen.
- `/rank`: Deine eigene Level-Karte und dein XP-Status.
- `/leaderboard xp`: Die XP-Rangliste des Servers.
- `/level`: Button-Rang-Panel; bearbeite deine eigene Karte.
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ➡️ Weiter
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
- ➡️ Weiter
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
- 🎉 Tour beenden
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
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/8ball <soru>`
- **Beispielergebnis (statische Fixture):**
  - **🎱 8-Ball**
  - - Die Kugel sagt: Ja.

#### `f.about`
**🔧 about 🔧**
Zeigt Version, Latenz und Systemauslastungs-Informationen des Bots.
- Syntaxformat: ```
f.[about|botinfo|stats]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `botinfo` `stats`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🤖 Kumiho**
  - - Versions- und Systeminfo angezeigt.

#### `f.automod`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod antilink`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antilink [action]`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod antilink` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod antiprofanity`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antiprofanity [action]`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod antiprofanity` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod antispam`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antispam [action]`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod antispam` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod antizalgo`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod antizalgo [action]`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod antizalgo` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod whitelist`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod whitelist`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod whitelist` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod whitelist add`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod whitelist add [domain]`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod whitelist add` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.automod whitelist remove`
**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod`: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel`: Manages whitelist domains from a panel (button/modal/select).
- Slash-Verwendung: `/automod whitelist remove [domain]`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `automod whitelist remove` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.avatar`
**🔧 avatar 🔧**
Zeigt das Profilbild eines Benutzers.
- Syntaxformat: ```
f.[avatar|pfp|profile picture]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `pfp` `profile picture`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🖼️ Avatar**
  - - alex' Avatar wurde angezeigt.

#### `f.ban`
**🔨 BAN 🔨**
Bannt ein Mitglied dauerhaft vom Server
- Basissignatur der Gruppe: ```json
f.ban```
- Verfügbare Unterbefehle: `ban ban` - Bannt ein Mitglied dauerhaft vom Server
`ban softban` - Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
`ban unban` - Hebt die Sperre eines gebannten Benutzers auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ban`
- **Beispielergebnis (statische Fixture):**
  - **🔨 Mitglied gebannt**
  - - alex wurde vom Server gebannt. Grund: Beispielgrund

#### `f.ban ban`
**🔨 ban 🔨**
Bannt ein Mitglied dauerhaft vom Server
- Syntaxformat: ```
f.ban```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban ban [user] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🔨 Mitglied gebannt**
  - - alex wurde vom Server gebannt. Grund: Beispielgrund

#### `f.ban softban`
**🔨 softban 🔨**
Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
- Syntaxformat: ```
f.softban```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban softban [user] [days] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🔨 Mitglied gebannt**
  - - alex wurde vom Server gebannt. Grund: Beispielgrund

#### `f.ban unban`
**🔨 unban 🔨**
Hebt die Sperre eines gebannten Benutzers auf
- Syntaxformat: ```
f.unban```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban unban <user_id> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🔨 Mitglied gebannt**
  - - alex wurde vom Server gebannt. Grund: Beispielgrund

#### `f.banner`
**🔧 banner 🔧**
Zeigt das Profilbanner-Bild eines Benutzers.
- Syntaxformat: ```
f.banner```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `banner` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.bite`
**🎮 bite 🎮**
Bite someone.

**Usage:** `{prefix}bite`
- Syntaxformat: ```
f.bite```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `bite` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.blush`
**🎮 blush 🎮**
Blush.

**Usage:** `{prefix}blush`
- Syntaxformat: ```
f.blush```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `blush` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.boop`
**🎮 boop 🎮**
Boop someone.

**Usage:** `{prefix}boop`
- Syntaxformat: ```
f.boop```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `boop` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.botban`
**⚙️ botban ⚙️**
Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[botban|banbot]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `banbot`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `botban` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.botunban`
**⚙️ botunban ⚙️**
Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[botunban|unbanbot]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `unbanbot`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `botunban` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`
- Syntaxformat: ```
f.[carpanpanel|multiplierpanel|carpan_panel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `multiplierpanel` `carpan_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level**
  - - `carpanpanel` abgeschlossen; XP- und Levelinfo aktualisiert.

#### `f.cat`
**🎮 cat 🎮**
Get a random cat picture.

**Usage:** `{prefix}cat`
- Syntaxformat: ```
f.[cat|meow]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `meow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/cat`
- **Beispielergebnis (statische Fixture):**
  - **🐱 Katze**
  - - Ein zufälliges Katzenbild wurde gesendet.

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- Basissignatur der Gruppe: ```json
f.[category-permissions|kategori-izinleri]```
- Verfügbare Unterbefehle: `category-permissions set-role` - Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
`category-permissions sync` - Synchronisiert die Slash-Befehle mit diesem Server.

- Kurzform-Aliase: `kategori-izinleri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/category-permissions`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `category-permissions` wurde angewendet und in #mod-log protokolliert.

#### `f.category-permissions set-role`
**🛡️ set-role 🛡️**
Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
- Syntaxformat: ```
f.[set-role|rol-ayarla|set_role]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `rol-ayarla` `set_role`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/category-permissions set-role <kategori> <rol> <gorunum>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `category-permissions set-role` wurde angewendet und in #mod-log protokolliert.

#### `f.category-permissions sync`
**🛡️ sync 🛡️**
Synchronisiert die Slash-Befehle mit diesem Server.
- Syntaxformat: ```
f.[sync|senkronize|senkron]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `senkronize` `senkron`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/category-permissions sync <kategori>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `category-permissions sync` wurde angewendet und in #mod-log protokolliert.

#### `f.choose`
**🎮 choose 🎮**
Let the bot choose between options.

**Usage:** `{prefix}choose`
- Syntaxformat: ```
f.[choose|choice]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `choice`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/choose <secenekler>`
- **Beispielergebnis (statische Fixture):**
  - **🎲 Auswahl**
  - - Gewählt: Pizza

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy prefix alias for `/kayit uyari-sil` (same leaf body).
- Syntaxformat: ```
f.clearwarn```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Verwarnungen gelöscht**
  - - alex' Verwarnungen wurden gelöscht.

#### `f.coinflip`
**🎮 coinflip 🎮**
Flip a coin.

**Usage:** `{prefix}coinflip`
- Syntaxformat: ```
f.[coinflip|cf]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `cf`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/coinflip`
- **Beispielergebnis (statische Fixture):**
  - **🪙 Münzwurf**
  - - Ergebnis: Kopf

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Deaktiviert einen Befehl serverweit. (prefix)
- Syntaxformat: ```
f.[command-disable|komut-kapat]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `komut-kapat`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `command-disable` wurde angewendet und in #mod-log protokolliert.

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Aktiviert einen deaktivierten Befehl serverweit wieder. (prefix)
- Syntaxformat: ```
f.[command-enable|komut-ac]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `komut-ac`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `command-enable` wurde angewendet und in #mod-log protokolliert.

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy prefix alias for `/kanal olustur` (same leaf body).
- Syntaxformat: ```
f.create_channel```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `create_channel` wurde angewendet und in #mod-log protokolliert.

#### `f.cry`
**🎮 cry 🎮**
Cry.

**Usage:** `{prefix}cry`
- Syntaxformat: ```
f.cry```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `cry` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.cuddle`
**🎮 cuddle 🎮**
Cuddle with someone.

**Usage:** `{prefix}cuddle`
- Syntaxformat: ```
f.cuddle```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `cuddle` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.daily`
**💰 daily 💰**
Holt deine Tagesbelohnung ab.
- Syntaxformat: ```
f.daily```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/daily`
- **Beispielergebnis (statische Fixture):**
  - **🎁 Tagesbonus**
  - - **+500** Münzen gutgeschrieben. Kommen Sie morgen wieder!

#### `f.dance`
**🎮 dance 🎮**
Dance.

**Usage:** `{prefix}dance`
- Syntaxformat: ```
f.dance```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `dance` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.db`
**⚙️ DB ⚙️**
Zeigt die Datenbank- & Dashboard-Log-Schalter.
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
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db` wurde angewendet und in #mod-log protokolliert.

#### `f.db app`
**⚙️ APP ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.app```
- Verfügbare Unterbefehle: `app accept` - Keine Beschreibung.
`app create` - Keine Beschreibung.
`app reject` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db app` wurde angewendet und in #mod-log protokolliert.

#### `f.db app accept`
**⚙️ accept ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.accept```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db app accept` wurde angewendet und in #mod-log protokolliert.

#### `f.db app create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db app create` wurde angewendet und in #mod-log protokolliert.

#### `f.db app reject`
**⚙️ reject ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.reject```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db app reject` wurde angewendet und in #mod-log protokolliert.

#### `f.db invite`
**⚙️ INVITE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.invite```
- Verfügbare Unterbefehle: `invite create` - Keine Beschreibung.
`invite use` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db invite` wurde angewendet und in #mod-log protokolliert.

#### `f.db invite create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db invite create` wurde angewendet und in #mod-log protokolliert.

#### `f.db invite use`
**⚙️ use ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.use```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db invite use` wurde angewendet und in #mod-log protokolliert.

#### `f.db mod`
**⚙️ MOD ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.mod```
- Verfügbare Unterbefehle: `mod channel` - Keine Beschreibung.
`mod msg` - Keine Beschreibung.
`mod role` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db mod` wurde angewendet und in #mod-log protokolliert.

#### `f.db mod channel`
**⚙️ channel ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.channel```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db mod channel` wurde angewendet und in #mod-log protokolliert.

#### `f.db mod msg`
**⚙️ msg ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.msg```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db mod msg` wurde angewendet und in #mod-log protokolliert.

#### `f.db mod role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db mod role` wurde angewendet und in #mod-log protokolliert.

#### `f.db role`
**⚙️ ROLE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.role```
- Verfügbare Unterbefehle: `role add` - Keine Beschreibung.
`role remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db role` wurde angewendet und in #mod-log protokolliert.

#### `f.db role add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db role add` wurde angewendet und in #mod-log protokolliert.

#### `f.db role remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db role remove` wurde angewendet und in #mod-log protokolliert.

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
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db server` wurde angewendet und in #mod-log protokolliert.

#### `f.db server emoji`
**⚙️ emoji ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.emoji```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db server emoji` wurde angewendet und in #mod-log protokolliert.

#### `f.db server perm`
**⚙️ perm ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.perm```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db server perm` wurde angewendet und in #mod-log protokolliert.

#### `f.db server role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db server role` wurde angewendet und in #mod-log protokolliert.

#### `f.db server update`
**⚙️ update ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.update```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db server update` wurde angewendet und in #mod-log protokolliert.

#### `f.db text`
**⚙️ TEXT ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.text```
- Verfügbare Unterbefehle: `text delete` - Keine Beschreibung.
`text edit` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db text` wurde angewendet und in #mod-log protokolliert.

#### `f.db text delete`
**⚙️ delete ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.delete```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db text delete` wurde angewendet und in #mod-log protokolliert.

#### `f.db text edit`
**⚙️ edit ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.edit```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db text edit` wurde angewendet und in #mod-log protokolliert.

#### `f.db ticket`
**⚙️ TICKET ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.ticket```
- Verfügbare Unterbefehle: `ticket close` - Keine Beschreibung.
`ticket create` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db ticket` wurde angewendet und in #mod-log protokolliert.

#### `f.db ticket close`
**⚙️ close ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.close```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db ticket close` wurde angewendet und in #mod-log protokolliert.

#### `f.db ticket create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db ticket create` wurde angewendet und in #mod-log protokolliert.

#### `f.db voice`
**⚙️ VOICE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.voice```
- Verfügbare Unterbefehle: `voice join` - Keine Beschreibung.
`voice stream` - Keine Beschreibung.
`voice switch` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db voice` wurde angewendet und in #mod-log protokolliert.

#### `f.db voice join`
**⚙️ join ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.join```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db voice join` wurde angewendet und in #mod-log protokolliert.

#### `f.db voice stream`
**⚙️ stream ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.stream```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db voice stream` wurde angewendet und in #mod-log protokolliert.

#### `f.db voice switch`
**⚙️ switch ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.switch```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db voice switch` wurde angewendet und in #mod-log protokolliert.

#### `f.db warn`
**⚙️ WARN ⚙️**
Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- Basissignatur der Gruppe: ```json
f.warn```
- Verfügbare Unterbefehle: `warn add` - Keine Beschreibung.
`warn remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db warn` wurde angewendet und in #mod-log protokolliert.

#### `f.db warn add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db warn add` wurde angewendet und in #mod-log protokolliert.

#### `f.db warn remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db warn remove` wurde angewendet und in #mod-log protokolliert.

#### `f.dblog`
**⚙️ dblog ⚙️**
Listet die neuesten db_event_logs-Einträge auf.
- Syntaxformat: ```
f.dblog```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `dblog` wurde angewendet und in #mod-log protokolliert.

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy prefix alias for `/kanal sil` (same leaf body).
- Syntaxformat: ```
f.delete_channel```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `delete_channel` wurde angewendet und in #mod-log protokolliert.

#### `f.dog`
**🎮 dog 🎮**
Get a random dog picture.

**Usage:** `{prefix}dog`
- Syntaxformat: ```
f.[dog|woof]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `woof`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/dog`
- **Beispielergebnis (statische Fixture):**
  - **🐶 Hund**
  - - Ein zufälliges Hundebild wurde gesendet.

#### `f.earn`
**💰 EARN 💰**
Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
- Basissignatur der Gruppe: ```json
f.earn```
- Verfügbare Unterbefehle: `earn beg` - Verdient durch Betteln einen kleinen Betrag.
`earn crime` - Verdient Geld durch ein risikoreiches Verbrechen.
`earn fish` - Fängt Fische und fügt sie deinem Inventar hinzu.
`earn hunt` - Jagt und fügt die Beute deinem Inventar hinzu.
`earn mine` - Baut Erz ab und fügt es deinem Inventar hinzu.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/earn`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.earn beg`
**💰 beg 💰**
Verdient durch Betteln einen kleinen Betrag.
- Syntaxformat: ```
f.beg```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn beg`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn beg` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.earn crime`
**💰 crime 💰**
Verdient Geld durch ein risikoreiches Verbrechen.
- Syntaxformat: ```
f.crime```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn crime`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn crime` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.earn fish`
**💰 fish 💰**
Fängt Fische und fügt sie deinem Inventar hinzu.
- Syntaxformat: ```
f.fish```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn fish`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn fish` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.earn hunt`
**💰 hunt 💰**
Jagt und fügt die Beute deinem Inventar hinzu.
- Syntaxformat: ```
f.hunt```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn hunt`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn hunt` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.earn mine`
**💰 mine 💰**
Baut Erz ab und fügt es deinem Inventar hinzu.
- Syntaxformat: ```
f.mine```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn mine`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn mine` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[ecoban|economyban]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `economyban`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `ecoban` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.econpanel`
**💰 econpanel 💰**
Öffnet das Wirtschafts-Panel mit Schaltflächen (Gegenstände kaufen/verkaufen).
- Syntaxformat: ```
f.[econpanel|marketpanel|pazar]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `marketpanel` `pazar`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `econpanel` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[ecounban|economyunban]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `economyunban`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `ecounban` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.fact`
**🎮 fact 🎮**
Get a random interesting fact.

**Usage:** `{prefix}fact`
- Syntaxformat: ```
f.fact```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📚 Fakt**
  - - Ein zufälliger Fakt wurde gesendet.

#### `f.farm`
**💰 FARM 💰**
Verwaltet deine virtuelle Farm.
- Basissignatur der Gruppe: ```json
f.farm```
- Verfügbare Unterbefehle: `farm harvest` - Harvests ripe crops.
`farm plant` - Plants seeds in your farm.
`farm status` - Shows your farm status.
`farm water` - Waters your farm.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/farm`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `farm` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.farm harvest`
**💰 harvest 💰**
Harvests ripe crops.

Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
- Syntaxformat: ```
f.harvest```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm harvest`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `farm harvest` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.farm plant`
**💰 plant 💰**
Plants seeds in your farm.

Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
- Syntaxformat: ```
f.plant```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm plant [urun]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `farm plant` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.farm status`
**💰 status 💰**
Shows your farm status.

Usage: `/farm status` (prefix: `{prefix}farm status`)
- Syntaxformat: ```
f.status```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm status`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `farm status` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.farm water`
**💰 water 💰**
Waters your farm.

Usage: `/farm water` (prefix: `{prefix}farm water`)
- Syntaxformat: ```
f.water```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm water`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `farm water` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.form`
**📝 FORM 📝**
Öffnet das Einrichtungs-Panel für das Formular-System.
- Basissignatur der Gruppe: ```json
f.[form|basvuru|app]```
- Verfügbare Unterbefehle: `form mesaj` - Posts the form trigger message to the channel.
`form olustur` - Erstellt ein neues benutzerdefiniertes Formular (Protokoll-, Rollenbewerbungs- oder Beichtformular).
`form sil` - Löscht den angegebenen Textkanal dauerhaft

- Kurzform-Aliase: `basvuru` `app`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/form`
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.form mesaj`
**📝 mesaj 📝**
Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`
- Syntaxformat: ```
f.[mesaj|send_message]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `send_message`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form mesaj <form_id>`
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form mesaj` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.form olustur`
**📝 olustur 📝**
Erstellt ein neues benutzerdefiniertes Formular (Protokoll-, Rollenbewerbungs- oder Beichtformular).
- Syntaxformat: ```
f.[olustur|create]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `create`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form olustur <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form olustur` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.form sil`
**📝 sil 📝**
Löscht den angegebenen Textkanal dauerhaft
- Syntaxformat: ```
f.[sil|delete]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `delete`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form sil <form_id>`
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form sil` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.form_create`
**📝 form_create 📝**
Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`
- Syntaxformat: ```
f.[form_create|form_olustur]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `form_olustur`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form_create` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.form_delete`
**📝 form_delete 📝**
Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`
- Syntaxformat: ```
f.[form_delete|form_sil]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `form_sil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form_delete` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.form_send_message`
**📝 form_send_message 📝**
Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`
- Syntaxformat: ```
f.[form_send_message|form_mesaji_gonder]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `form_mesaji_gonder`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form_send_message` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.formpanel`
**📝 formpanel 📝**
Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`
- Syntaxformat: ```
f.[formpanel|form_panel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `form_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `formpanel` abgeschlossen; Bewerbungsstatus aktualisiert.

#### `f.forum`
**⚙️ FORUM ⚙️**
Erstellt und verwaltet Forumskanäle
- Basissignatur der Gruppe: ```json
f.forum```
- Verfügbare Unterbefehle: `forum create` - Creates a new forum channel.
`forum delete` - Deletes a forum channel.
`forum post` - Opens a new post in a forum channel.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/forum`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forum create`
**⚙️ create ⚙️**
Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[create|olustur]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `olustur`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum create <isim>`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum create` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forum delete`
**⚙️ delete ⚙️**
Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[delete|sil]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `sil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum delete <forum>`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum delete` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forum post`
**⚙️ post ⚙️**
Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[post|mesaj]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `mesaj`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum post <forum> <baslik> <icerik>`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum post` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forum_create|forum_olustur|forumkur|createforum]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `forum_olustur` `forumkur` `createforum`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum_create` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `forum_sil` `forumkapat` `deleteforum`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum_delete` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forum_post|forum_mesaj|forumpost]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `forum_mesaj` `forumpost`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forum_post` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator
- Syntaxformat: ```
f.[forumpanel|forum_panel|forumpaneli]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `forum_panel` `forumpaneli`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `forumpanel` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.funpanel`
**🎮 funpanel 🎮**
Opens the fun panel: action+member select, 8-ball and dice modals (UX-D).
- Syntaxformat: ```
f.[funpanel|eglencepanel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `eglencepanel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `funpanel` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.gamble`
**💰 GAMBLE 💰**
Spielt Kopf oder Zahl mit einem Einsatz.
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
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.gamble blackjack`
**💰 blackjack 💰**
Spielt Blackjack.
- Syntaxformat: ```
f.[blackjack|bj]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `bj`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble blackjack [bahis]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble blackjack` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.gamble gamble`
**💰 gamble 💰**
Spielt Kopf oder Zahl mit einem Einsatz.
- Syntaxformat: ```
f.[gamble|cfg]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `cfg`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble gamble [secim] [bahis]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble gamble` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.gamble highlow`
**💰 highlow 💰**
Spielt das Kartenhöher-oder-tiefer-Spiel.
- Syntaxformat: ```
f.[highlow|hl]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `hl`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble highlow [bahis]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble highlow` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.gamble roulette`
**💰 roulette 💰**
Spielt Roulette.
- Syntaxformat: ```
f.roulette```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble roulette [tahmin] [bahis]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble roulette` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.gamble scratch`
**💰 scratch 💰**
Öffnet eine Rubbelkarte.
- Syntaxformat: ```
f.scratch```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble scratch`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble scratch` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.gamble slots`
**💰 slots 💰**
Spielt den Spielautomaten mit einem Einsatz.
- Syntaxformat: ```
f.slots```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble slots [bahis]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `gamble slots` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Startet und verwaltet Gewinnspiele.
- Basissignatur der Gruppe: ```json
f.[giveaway|gway|cekilis]```
- Verfügbare Unterbefehle: `giveaway end` - Beendet ein aktives Gewinnspiel vorzeitig.
`giveaway list` - Listet die aktiven Gewinnspiele auf diesem Server auf.
`giveaway reroll` - Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
`giveaway start` - Startet ein Gewinnspiel im aktuellen Kanal.

- Kurzform-Aliase: `gway` `cekilis`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/giveaway`
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Verlosung gestartet; reagieren Sie zur Teilnahme.

#### `f.giveaway end`
**🎉 end 🎉**
Beendet ein aktives Gewinnspiel vorzeitig.
- Syntaxformat: ```
f.end```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway end <message_id>`
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Verlosung gestartet; reagieren Sie zur Teilnahme.

#### `f.giveaway list`
**🎉 list 🎉**
Listet die aktiven Gewinnspiele auf diesem Server auf.
- Syntaxformat: ```
f.list```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway list`
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Verlosung gestartet; reagieren Sie zur Teilnahme.

#### `f.giveaway reroll`
**🎉 reroll 🎉**
Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
- Syntaxformat: ```
f.reroll```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway reroll [message_id]`
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Verlosung gestartet; reagieren Sie zur Teilnahme.

#### `f.giveaway start`
**🎉 start 🎉**
Startet ein Gewinnspiel im aktuellen Kanal.
- Syntaxformat: ```
f.start```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway start [duration] [prize] [winners_count]`
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Verlosung gestartet; reagieren Sie zur Teilnahme.

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Öffnet das Panel zum Starten eines Gewinnspiels.
- Syntaxformat: ```
f.[giveawaypanel|cekilispanel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `cekilispanel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - `giveawaypanel` abgeschlossen.

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[givemoney|ecogive|mint]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `ecogive` `mint`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `givemoney` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.help`
**📜 help 📜**
Öffnet das Hilfe-Panel.
- Syntaxformat: ```
f.[help|h]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `h`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/help [command]`
- **Beispielergebnis (statische Fixture):**
  - **❓ Hilfe**
  - - Befehlsliste und Kategorieauswahl geöffnet.

#### `f.highfive`
**🎮 highfive 🎮**
High-five someone.

**Usage:** `{prefix}highfive`
- Syntaxformat: ```
f.highfive```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `highfive` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.howaustic`
**🎮 howaustic 🎮**
Measure how autistic someone is.

**Usage:** `{prefix}howaustic`
- Syntaxformat: ```
f.[howaustic|howautistic]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `howautistic`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `howaustic` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.howgay`
**🎮 howgay 🎮**
Measure how gay someone is.

**Usage:** `{prefix}howgay`
- Syntaxformat: ```
f.howgay```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `howgay` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.hug`
**🎮 hug 🎮**
Hug someone.

**Usage:** `{prefix}hug`
- Syntaxformat: ```
f.hug```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `hug` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.inventory`
**💰 INVENTORY 💰**
Zeigt dein Inventar.
- Basissignatur der Gruppe: ```json
f.[inventory|inv]```
- Verfügbare Unterbefehle: `inventory use` - Uses a usable item from inventory.

- Kurzform-Aliase: `inv`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/inventory`
- **Beispielergebnis (statische Fixture):**
  - **🎒 Inventar**
  - - 🗡️ Eisenschwert x1

#### `f.inventory use`
**💰 use 💰**
Uses a usable item from inventory.
- Syntaxformat: ```
f.use```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/inventory use [esya]`
- **Beispielergebnis (statische Fixture):**
  - **🎒 Inventar**
  - - 🗡️ Eisenschwert x1

#### `f.iq`
**🎮 iq 🎮**
Measure someone's IQ.

**Usage:** `{prefix}iq`
- Syntaxformat: ```
f.iq```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `iq` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.joke`
**🎮 joke 🎮**
Get a random joke.

**Usage:** `{prefix}joke`
- Syntaxformat: ```
f.joke```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **😄 Witz**
  - - Ein zufälliger Witz wurde gesendet.

#### `f.kanal`
**🔨 KANAL 🔨**
Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- Basissignatur der Gruppe: ```json
f.kanal```
- Verfügbare Unterbefehle: `kanal nuke` - Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
`kanal olustur` - Erstellt einen neuen Textkanal auf dem Server
`kanal sil` - Löscht den angegebenen Textkanal dauerhaft
`kanal slowmode` - Stellt die Slowmode-Verzögerung des Kanals ein

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/kanal`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `kanal` wurde angewendet und in #mod-log protokolliert.

#### `f.kanal nuke`
**🔨 nuke 🔨**
Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
- Syntaxformat: ```
f.nuke```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal nuke [channel]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `kanal nuke` wurde angewendet und in #mod-log protokolliert.

#### `f.kanal olustur`
**🔨 olustur 🔨**
Erstellt einen neuen Textkanal auf dem Server
- Syntaxformat: ```
f.[olustur|create_channel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `create_channel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal olustur <channel_name>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `kanal olustur` wurde angewendet und in #mod-log protokolliert.

#### `f.kanal sil`
**🔨 sil 🔨**
Löscht den angegebenen Textkanal dauerhaft
- Syntaxformat: ```
f.[sil|delete_channel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `delete_channel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal sil <channel>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `kanal sil` wurde angewendet und in #mod-log protokolliert.

#### `f.kanal slowmode`
**🔨 slowmode 🔨**
Stellt die Slowmode-Verzögerung des Kanals ein
- Syntaxformat: ```
f.[slowmode|yavasmod|slow]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `yavasmod` `slow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal slowmode [seconds] [channel]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `kanal slowmode` wurde angewendet und in #mod-log protokolliert.

#### `f.kayit`
**🔨 KAYIT 🔨**
Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- Basissignatur der Gruppe: ```json
f.kayit```
- Verfügbare Unterbefehle: `kayit liste` - Listet den Verlauf der Moderationsaktionen des Servers.
`kayit uyari-sil` - Löscht einen einzelnen Verwarnungseintrag aus dem System
`kayit uyarilar` - Listet die Verwarnungen eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/kayit`
- **Beispielergebnis (statische Fixture):**
  - **📝 Registrierung**
  - - Mitgliederregistrierung erstellt.

#### `f.kayit liste`
**🔨 liste 🔨**
Listet den Verlauf der Moderationsaktionen des Servers.
- Syntaxformat: ```
f.[liste|modlogs|history|modlog]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `modlogs` `history` `modlog`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit liste [user] [limit]`
- **Beispielergebnis (statische Fixture):**
  - **📝 Registrierung**
  - - Mitgliederregistrierung erstellt.

#### `f.kayit uyari-sil`
**🔨 uyari-sil 🔨**
Löscht einen einzelnen Verwarnungseintrag aus dem System
- Syntaxformat: ```
f.[uyari-sil|clearwarn]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `clearwarn`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit uyari-sil <warn_id>`
- **Beispielergebnis (statische Fixture):**
  - **📝 Registrierung**
  - - Mitgliederregistrierung erstellt.

#### `f.kayit uyarilar`
**🔨 uyarilar 🔨**
Listet die Verwarnungen eines Mitglieds auf
- Syntaxformat: ```
f.[uyarilar|warns|warnlist]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `warns` `warnlist`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit uyarilar [user]`
- **Beispielergebnis (statische Fixture):**
  - **📝 Registrierung**
  - - Mitgliederregistrierung erstellt.

#### `f.kick`
**🔨 kick 🔨**
Wirft ein Mitglied vom Server
- Syntaxformat: ```
f.kick```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kick [user] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **👢 Mitglied gekickt**
  - - alex wurde vom Server gekickt. Grund: Beispielgrund

#### `f.kiss`
**🎮 kiss 🎮**
Kiss someone.

**Usage:** `{prefix}kiss`
- Syntaxformat: ```
f.kiss```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `kiss` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.language`
**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[language|dil]`: Öffnet das Sprach-Panel (nur für dich sichtbar).
- Slash-Verwendung: `/language`
- **Beispielergebnis (statische Fixture):**
  - **🌐 Sprache**
  - - Ihre Spracheinstellung wurde gespeichert.

#### `f.laugh`
**🎮 laugh 🎮**
Laugh.

**Usage:** `{prefix}laugh`
- Syntaxformat: ```
f.laugh```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `laugh` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- Basissignatur der Gruppe: ```json
f.leaderboard```
- Verfügbare Unterbefehle: `leaderboard voice` - Show the voice-time leaderboard.
`leaderboard xp` - Show the XP leaderboard.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/leaderboard`
- **Beispielergebnis (statische Fixture):**
  - **🏆 Rangliste**
  - - Die reichsten Mitglieder werden gelistet.

#### `f.leaderboard voice`
**⭐ voice ⭐**
Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`
- Syntaxformat: ```
f.voice```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/leaderboard voice`
- **Beispielergebnis (statische Fixture):**
  - **🏆 Rangliste**
  - - Die reichsten Mitglieder werden gelistet.

#### `f.leaderboard xp`
**⭐ xp ⭐**
Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`
- Syntaxformat: ```
f.xp```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/leaderboard xp`
- **Beispielergebnis (statische Fixture):**
  - **🏆 Rangliste**
  - - Die reichsten Mitglieder werden gelistet.

#### `f.level`
**⭐ LEVEL ⭐**
Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- Basissignatur der Gruppe: ```json
f.level```
- Verfügbare Unterbefehle: `level add` - Manually adds XP to a member.
`level channel_remove` - Deaktiviert den Kanal für Level-Up-Ankündigungen.
`level channel_set` - Legt den Kanal für Level-Up-Ankündigungen fest.
`level ignore_add` - Nimmt einen Kanal von XP-Gewinn aus.
`level ignore_remove` - Entfernt die XP-Ausnahme eines Kanals.
`level multiplier_add` - Fügt einer Rolle einen XP-Multiplikator hinzu.
`level multiplier_list` - Listet die definierten XP-Multiplikatoren auf.
`level multiplier_remove` - Entfernt den XP-Multiplikator einer Rolle.
`level rank_bg` - Erstellt einen temporären Link, um den Hintergrund deiner Rang-Karte auf der Website zu ändern.
`level rank_color` - Ändert die Themenfarbe deiner Rang-Karte.
`level remove` - Manually removes XP from a member.
`level reward_add` - Definiert eine Rollen-Belohnung für ein Level.
`level reward_list` - Listet die definierten Rollen-Belohnungen für Level auf.
`level reward_remove` - Entfernt die Rollen-Belohnung eines Levels.
`level xp_rate_set` - Legt den XP-Bereich pro Nachricht für den Server fest.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/level`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level add`
**⭐ add ⭐**
Manually adds XP to a member.

**Usage:** `{prefix}level add @kullanıcı <miktar>` • `/level add üye:<@kullanıcı> miktar:<miktar>`
- Syntaxformat: ```
f.add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level add <member> <amount>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level channel_remove`
**⭐ channel_remove ⭐**
Deaktiviert den Kanal für Level-Up-Ankündigungen.
- Syntaxformat: ```
f.channel_remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level channel_remove`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level channel_set`
**⭐ channel_set ⭐**
Legt den Kanal für Level-Up-Ankündigungen fest.
- Syntaxformat: ```
f.channel_set```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level channel_set <channel>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level ignore_add`
**⭐ ignore_add ⭐**
Nimmt einen Kanal von XP-Gewinn aus.
- Syntaxformat: ```
f.[ignore_add|ignore]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `ignore`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level ignore_add [channel]`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level ignore_remove`
**⭐ ignore_remove ⭐**
Entfernt die XP-Ausnahme eines Kanals.
- Syntaxformat: ```
f.[ignore_remove|unignore]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `unignore`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level ignore_remove [channel]`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level multiplier_add`
**⭐ multiplier_add ⭐**
Fügt einer Rolle einen XP-Multiplikator hinzu.
- Syntaxformat: ```
f.multiplier_add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_add <role> <multiplier>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level multiplier_list`
**⭐ multiplier_list ⭐**
Listet die definierten XP-Multiplikatoren auf.
- Syntaxformat: ```
f.multiplier_list```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_list`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level multiplier_remove`
**⭐ multiplier_remove ⭐**
Entfernt den XP-Multiplikator einer Rolle.
- Syntaxformat: ```
f.multiplier_remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_remove <role>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level rank_bg`
**⭐ rank_bg ⭐**
Erstellt einen temporären Link, um den Hintergrund deiner Rang-Karte auf der Website zu ändern.
- Syntaxformat: ```
f.rank_bg```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level rank_bg`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level rank_color`
**⭐ rank_color ⭐**
Ändert die Themenfarbe deiner Rang-Karte.
- Syntaxformat: ```
f.rank_color```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level rank_color <hex_code>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level remove`
**⭐ remove ⭐**
Manually removes XP from a member.

**Usage:** `{prefix}level remove @kullanıcı <miktar>` • `/level remove üye:<@kullanıcı> miktar:<miktar>`
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level remove <member> <amount>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level reward_add`
**⭐ reward_add ⭐**
Definiert eine Rollen-Belohnung für ein Level.
- Syntaxformat: ```
f.[reward_add|add_reward|reward]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `add_reward` `reward`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_add [level] [role]`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level reward_list`
**⭐ reward_list ⭐**
Listet die definierten Rollen-Belohnungen für Level auf.
- Syntaxformat: ```
f.[reward_list|rewards]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `rewards`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_list`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level reward_remove`
**⭐ reward_remove ⭐**
Entfernt die Rollen-Belohnung eines Levels.
- Syntaxformat: ```
f.[reward_remove|remove_reward]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `remove_reward`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_remove [level]`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level xp_rate_set`
**⭐ xp_rate_set ⭐**
Legt den XP-Bereich pro Nachricht für den Server fest.
- Syntaxformat: ```
f.xp_rate_set```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level xp_rate_set <min_xp> <max_xp>`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.lick`
**🎮 lick 🎮**
Lick someone.

**Usage:** `{prefix}lick`
- Syntaxformat: ```
f.lick```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `lick` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.log`
**⚙️ LOG ⚙️**
Öffnet das Panel zur Einrichtung des Log-Systems.
- Basissignatur der Gruppe: ```json
f.log```
- Verfügbare Unterbefehle: `log app` - Keine Beschreibung.
`log invite` - Keine Beschreibung.
`log mod` - Keine Beschreibung.
`log role` - Keine Beschreibung.
`log server` - Keine Beschreibung.
`log set` - Legt den Kanal für einen Log-Typ fest.
`log text` - Keine Beschreibung.
`log ticket` - Keine Beschreibung.
`log voice` - Keine Beschreibung.
`log warn` - Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log` wurde angewendet und in #mod-log protokolliert.

#### `f.log app`
**⚙️ APP ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.app```
- Verfügbare Unterbefehle: `app accept` - Keine Beschreibung.
`app create` - Keine Beschreibung.
`app reject` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log app` wurde angewendet und in #mod-log protokolliert.

#### `f.log app accept`
**⚙️ accept ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.accept```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log app accept` wurde angewendet und in #mod-log protokolliert.

#### `f.log app create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log app create` wurde angewendet und in #mod-log protokolliert.

#### `f.log app reject`
**⚙️ reject ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.reject```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log app reject` wurde angewendet und in #mod-log protokolliert.

#### `f.log invite`
**⚙️ INVITE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.invite```
- Verfügbare Unterbefehle: `invite create` - Keine Beschreibung.
`invite use` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log invite` wurde angewendet und in #mod-log protokolliert.

#### `f.log invite create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log invite create` wurde angewendet und in #mod-log protokolliert.

#### `f.log invite use`
**⚙️ use ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.use```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log invite use` wurde angewendet und in #mod-log protokolliert.

#### `f.log mod`
**⚙️ MOD ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.mod```
- Verfügbare Unterbefehle: `mod channel` - Keine Beschreibung.
`mod msg` - Keine Beschreibung.
`mod role` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log mod` wurde angewendet und in #mod-log protokolliert.

#### `f.log mod channel`
**⚙️ channel ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.channel```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log mod channel` wurde angewendet und in #mod-log protokolliert.

#### `f.log mod msg`
**⚙️ msg ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.msg```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log mod msg` wurde angewendet und in #mod-log protokolliert.

#### `f.log mod role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log mod role` wurde angewendet und in #mod-log protokolliert.

#### `f.log role`
**⚙️ ROLE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.role```
- Verfügbare Unterbefehle: `role add` - Keine Beschreibung.
`role remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log role` wurde angewendet und in #mod-log protokolliert.

#### `f.log role add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log role add` wurde angewendet und in #mod-log protokolliert.

#### `f.log role remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log role remove` wurde angewendet und in #mod-log protokolliert.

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
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log server` wurde angewendet und in #mod-log protokolliert.

#### `f.log server emoji`
**⚙️ emoji ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.emoji```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log server emoji` wurde angewendet und in #mod-log protokolliert.

#### `f.log server perm`
**⚙️ perm ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.perm```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log server perm` wurde angewendet und in #mod-log protokolliert.

#### `f.log server role`
**⚙️ role ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.role```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log server role` wurde angewendet und in #mod-log protokolliert.

#### `f.log server update`
**⚙️ update ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.update```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log server update` wurde angewendet und in #mod-log protokolliert.

#### `f.log set`
**⚙️ set ⚙️**
Legt den Kanal für einen Log-Typ fest.
- Syntaxformat: ```
f.set```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log set` wurde angewendet und in #mod-log protokolliert.

#### `f.log text`
**⚙️ TEXT ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.text```
- Verfügbare Unterbefehle: `text delete` - Keine Beschreibung.
`text edit` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log text` wurde angewendet und in #mod-log protokolliert.

#### `f.log text delete`
**⚙️ delete ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.delete```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log text delete` wurde angewendet und in #mod-log protokolliert.

#### `f.log text edit`
**⚙️ edit ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.edit```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log text edit` wurde angewendet und in #mod-log protokolliert.

#### `f.log ticket`
**⚙️ TICKET ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.ticket```
- Verfügbare Unterbefehle: `ticket close` - Keine Beschreibung.
`ticket create` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log ticket` wurde angewendet und in #mod-log protokolliert.

#### `f.log ticket close`
**⚙️ close ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.close```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log ticket close` wurde angewendet und in #mod-log protokolliert.

#### `f.log ticket create`
**⚙️ create ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.create```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log ticket create` wurde angewendet und in #mod-log protokolliert.

#### `f.log voice`
**⚙️ VOICE ⚙️**
Keine umfassende Beschreibung vorhanden.
- Basissignatur der Gruppe: ```json
f.voice```
- Verfügbare Unterbefehle: `voice join` - Keine Beschreibung.
`voice stream` - Keine Beschreibung.
`voice switch` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log voice` wurde angewendet und in #mod-log protokolliert.

#### `f.log voice join`
**⚙️ join ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.join```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log voice join` wurde angewendet und in #mod-log protokolliert.

#### `f.log voice stream`
**⚙️ stream ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.stream```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log voice stream` wurde angewendet und in #mod-log protokolliert.

#### `f.log voice switch`
**⚙️ switch ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.switch```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log voice switch` wurde angewendet und in #mod-log protokolliert.

#### `f.log warn`
**⚙️ WARN ⚙️**
Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- Basissignatur der Gruppe: ```json
f.warn```
- Verfügbare Unterbefehle: `warn add` - Keine Beschreibung.
`warn remove` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log warn` wurde angewendet und in #mod-log protokolliert.

#### `f.log warn add`
**⚙️ add ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log warn add` wurde angewendet und in #mod-log protokolliert.

#### `f.log warn remove`
**⚙️ remove ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log warn remove` wurde angewendet und in #mod-log protokolliert.

#### `f.love`
**🎮 love 🎮**
Measures the love between two users.
Usage: `{prefix}love <user> [user2]`
- Syntaxformat: ```
f.love```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `love` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.market`
**💰 MARKET 💰**
Listet die Gegenstände im Wirtschafts-Shop auf.
- Basissignatur der Gruppe: ```json
f.[market|shop|store]```
- Verfügbare Unterbefehle: `market buy` - Kauft einen Gegenstand im Shop.
`market sell` - Verkauft einen Gegenstand aus deinem Inventar.

- Kurzform-Aliase: `shop` `store`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/market`
- **Beispielergebnis (statische Fixture):**
  - **🛒 Markt**
  - - Artikelliste angezeigt; Kauf über das Panel.

#### `f.market buy`
**💰 buy 💰**
Kauft einen Gegenstand im Shop.
- Syntaxformat: ```
f.buy```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/market buy [esya]`
- **Beispielergebnis (statische Fixture):**
  - **🛒 Markt**
  - - Artikelliste angezeigt; Kauf über das Panel.

#### `f.market sell`
**💰 sell 💰**
Verkauft einen Gegenstand aus deinem Inventar.
- Syntaxformat: ```
f.sell```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/market sell [esya] [adet]`
- **Beispielergebnis (statische Fixture):**
  - **🛒 Markt**
  - - Artikelliste angezeigt; Kauf über das Panel.

#### `f.meme`
**🎮 meme 🎮**
Get a random meme from Reddit.

**Usage:** `{prefix}meme`
- Syntaxformat: ```
f.meme```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/meme`
- **Beispielergebnis (statische Fixture):**
  - **😂 Meme**
  - - Ein zufälliges Meme wurde gesendet.

#### `f.mock`
**🎮 mock 🎮**
Mock a user's message.

**Usage:** `{prefix}mock`
- Syntaxformat: ```
f.mock```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `mock` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy prefix alias for `/kayit liste` (same leaf body).
- Syntaxformat: ```
f.[modlogs|history|modlog]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `history` `modlog`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📜 Moderationsprotokoll**
  - - Aktuelle Aktionen gelistet (Kick/Bann/Verwarnung).

#### `f.modpanel`
**🔨 modpanel 🔨**
Öffnet das Moderator-Steuerungspanel mit Schaltflächen
- Syntaxformat: ```
f.[modpanel|mod_panel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `mod_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/modpanel`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderator-Kontrollpanel**
  - - Button-Panel geöffnet; Aktionen laufen über Mitgliederauswahl und Bestätigung.

#### `f.nsfw`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `nsfw` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.nsfw bdsm`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw bdsm`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `nsfw bdsm` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.nsfw feet`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw feet`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `nsfw feet` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.nsfw hentai`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw hentai`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `nsfw hentai` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.nsfw rule34`
**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw`: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Slash-Verwendung: `/nsfw rule34`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `nsfw rule34` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.nuke`
**🔨 nuke 🔨**
Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
- Syntaxformat: ```
f.nuke```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **☢️ Kanal neu erstellt**
  - - Der Kanal #genel wurde gelöscht und neu erstellt.

#### `f.oneripanel`
**💡 oneripanel 💡**
Öffnet ein Panel, das ausstehende Vorschläge in einem Auswahlmenü auflistet und sie genehmigen, ablehnen oder prüfen lässt.
- Syntaxformat: ```
f.[oneripanel|suggestpanel]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `suggestpanel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `oneripanel` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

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
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `owner` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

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
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `owner ban` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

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
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `owner eco-give` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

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
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `owner eco-take` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.owners`
**🔧 owners 🔧**
Listet die Bot-Besitzer auf.
- Syntaxformat: ```
f.owners```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `owners` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- Basissignatur der Gruppe: ```json
f.[panel-permission|panel-yetki]```
- Verfügbare Unterbefehle: `panel-permission add` - Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
`panel-permission list` - Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
`panel-permission remove` - Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.

- Kurzform-Aliase: `panel-yetki`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `panel-permission` wurde angewendet und in #mod-log protokolliert.

#### `f.panel-permission add`
**🛡️ add 🛡️**
Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept.
- Syntaxformat: ```
f.[add|ekle]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `ekle`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `panel-permission add` wurde angewendet und in #mod-log protokolliert.

#### `f.panel-permission list`
**🛡️ list 🛡️**
Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept.
- Syntaxformat: ```
f.[list|listele]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `listele`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `panel-permission list` wurde angewendet und in #mod-log protokolliert.

#### `f.panel-permission remove`
**🛡️ remove 🛡️**
Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept.
- Syntaxformat: ```
f.[remove|sil]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `sil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `panel-permission remove` wurde angewendet und in #mod-log protokolliert.

#### `f.pat`
**🎮 pat 🎮**
Pat someone.

**Usage:** `{prefix}pat`
- Syntaxformat: ```
f.pat```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `pat` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.pay`
**💰 pay 💰**
Sendet Geld an ein anderes Mitglied.
- Syntaxformat: ```
f.[pay|give]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `give`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/pay [kullanici] [miktar]`
- **Beispielergebnis (statische Fixture):**
  - **💸 Zahlung gesendet**
  - - Der Betrag wurde an den anderen Nutzer überwiesen.

#### `f.perk`
**💰 PERK 💰**
Verwaltet deine gekauften Wirtschafts-Vorteile.
- Basissignatur der Gruppe: ```json
f.perk```
- Verfügbare Unterbefehle: `perk color` - Changes the color of your top role.
`perk title` - Customizes your balance title.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/perk`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `perk` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.perk color`
**💰 color 💰**
Changes the color of your top role.

Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
- Syntaxformat: ```
f.color```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/perk color [renk]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `perk color` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.perk title`
**💰 title 💰**
Customizes your balance title.

Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
- Syntaxformat: ```
f.title```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/perk title [baslik]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `perk title` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.ping`
**🔧 ping 🔧**
Misst die Antwortlatenz des Bots.
- Syntaxformat: ```
f.ping```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ping`
- **Beispielergebnis (statische Fixture):**
  - **🏓 Pong!**
  - - Bot-Latenz: `42 ms`

#### `f.poke`
**🎮 poke 🎮**
Poke someone.

**Usage:** `{prefix}poke`
- Syntaxformat: ```
f.poke```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `poke` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.punch`
**🎮 punch 🎮**
Punch someone.

**Usage:** `{prefix}punch`
- Syntaxformat: ```
f.punch```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `punch` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.purge`
**🔨 purge 🔨**
Löscht massenhaft die angegebene Anzahl von Nachrichten aus dem Kanal
- Syntaxformat: ```
f.purge```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/purge [amount]`
- **Beispielergebnis (statische Fixture):**
  - **🧹 Aufräumen fertig**
  - - 25 Nachrichten wurden in #genel gelöscht.

#### `f.rage`
**🎮 RAGE 🎮**
Gives ragebait points to a user.
Usage: `{prefix}rage @user [amount]`
- Basissignatur der Gruppe: ```json
f.[rage|ragebait|rb]```
- Verfügbare Unterbefehle: `rage add` - Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
`rage list` - List the configured items.
`rage remove` - Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
`rage set` - Legt den Kanal für den angegebenen Log-Typ fest (Typen: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).

- Kurzform-Aliase: `ragebait` `rb`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/rage`
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `rage` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.rage add`
**🎮 add 🎮**
Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`
- Syntaxformat: ```
f.[add|ver]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `ver`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage add <uye> [miktar]`
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `rage add` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.rage list`
**🎮 list 🎮**
List the configured items.

**Usage:** `{prefix}list`
- Syntaxformat: ```
f.list```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage list`
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `rage list` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.rage remove`
**🎮 remove 🎮**
Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage remove <uye> <miktar>`
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `rage remove` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.rage set`
**🎮 set 🎮**
Legt den Kanal für den angegebenen Log-Typ fest (Typen: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
- Syntaxformat: ```
f.set```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage set <uye> <miktar>`
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `rage set` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.rank`
**⭐ rank ⭐**
Zeigt die Level-Karte eines Mitglieds.
- Syntaxformat: ```
f.rank```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rank [member]`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-Karte**
  - - alex — Level 4, XP 320/500

#### `f.roll`
**🎮 roll 🎮**
Roll a dice.

**Usage:** `{prefix}roll`
- Syntaxformat: ```
f.[roll|dice]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `dice`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/roll [yuz]`
- **Beispielergebnis (statische Fixture):**
  - **🎲 Würfel**
  - - **42** gewürfelt.

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Richtet das System für private Sprachräume ein.
- Syntaxformat: ```
f.[room-setup|oda|oda-kurulum]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `oda` `oda-kurulum`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎙️ Sprache**
  - - `room-setup` angewendet; Raumstatus aktualisiert.

#### `f.rps`
**🎮 rps 🎮**
Play Rock Paper Scissors.

**Usage:** `{prefix}rps`
- Syntaxformat: ```
f.rps```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rps <secim>`
- **Beispielergebnis (statische Fixture):**
  - **✂️ Schere Stein Papier**
  - - Sie haben gewonnen!

#### `f.say`
**🎮 say 🎮**
Make the bot say something.

**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`
- Syntaxformat: ```
f.say```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/say <mesaj> [hedef]`
- **Beispielergebnis (statische Fixture):**
  - **💬 Nachricht**
  - - Ihr Text wurde in den Kanal gepostet.

#### `f.ses`
**🔨 SES 🔨**
Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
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
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses` wurde angewendet und in #mod-log protokolliert.

#### `f.ses deafen`
**🔨 deafen 🔨**
Stellt ein Mitglied in einem Sprachkanal taub
- Syntaxformat: ```
f.[deafen|vdeafen]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `vdeafen`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses deafen <user> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses deafen` wurde angewendet und in #mod-log protokolliert.

#### `f.ses disconnect`
**🔨 disconnect 🔨**
Trennt ein Mitglied von seinem Sprachkanal
- Syntaxformat: ```
f.[disconnect|vdisconnect]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `vdisconnect`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses disconnect <user> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses disconnect` wurde angewendet und in #mod-log protokolliert.

#### `f.ses move`
**🔨 move 🔨**
Verschiebt ein Mitglied in einen anderen Sprachkanal
- Syntaxformat: ```
f.[move|vmove]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `vmove`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses move <user> <channel> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses move` wurde angewendet und in #mod-log protokolliert.

#### `f.ses mute`
**🔨 mute 🔨**
Stellt ein Mitglied in einem Sprachkanal stumm
- Syntaxformat: ```
f.[mute|vmute]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `vmute`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses mute <user> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses mute` wurde angewendet und in #mod-log protokolliert.

#### `f.ses undeafen`
**🔨 undeafen 🔨**
Hebt die Taubstellung eines Mitglieds im Sprachkanal auf
- Syntaxformat: ```
f.[undeafen|vundeafen]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `vundeafen`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses undeafen <user> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses undeafen` wurde angewendet und in #mod-log protokolliert.

#### `f.ses unmute`
**🔨 unmute 🔨**
Hebt die Stummschaltung eines Mitglieds im Sprachkanal auf
- Syntaxformat: ```
f.[unmute|vunmute]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `vunmute`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses unmute <user> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `ses unmute` wurde angewendet und in #mod-log protokolliert.

#### `f.setup`
**⚙️ SETUP ⚙️**
Öffnet das Panel für die Server-Einrichtung und -Verwaltung.
- Basissignatur der Gruppe: ```json
f.setup```
- Verfügbare Unterbefehle: `setup sync-roles` - Synchronisiert die Mitgliederrollen mit der Datenbank.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/setup`
- **Beispielergebnis (statische Fixture):**
  - **⚙️ Kumiho System-Einrichtungsmenü**
  - - Wählen Sie ein System, um seine Einstellungen zu öffnen.

#### `f.setup sync-roles`
**⚙️ sync-roles ⚙️**
Synchronisiert die Mitgliederrollen mit der Datenbank.
- Syntaxformat: ```
f.sync-roles```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/setup sync-roles`
- **Beispielergebnis (statische Fixture):**
  - **⚙️ Kumiho System-Einrichtungsmenü**
  - - Wählen Sie ein System, um seine Einstellungen zu öffnen.

#### `f.slap`
**🎮 slap 🎮**
Slap someone.

**Usage:** `{prefix}slap`
- Syntaxformat: ```
f.slap```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `slap` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.slowmode`
**🔨 slowmode 🔨**
Stellt die Slowmode-Verzögerung des Kanals ein
- Syntaxformat: ```
f.[slowmode|yavasmod|slow]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `yavasmod` `slow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⏳ Langsamer Modus an**
  - - Nachrichtenintervall in #genel jetzt 5 Sekunden.

#### `f.social`
**💰 SOCIAL 💰**
Soziale Wirtschafts-Befehle: Raub und Heirat.
- Basissignatur der Gruppe: ```json
f.social```
- Verfügbare Unterbefehle: `social divorce` - Beendet deine Ehe.
`social marry` - Macht einem Mitglied einen Heiratsantrag.
`social rob` - Versucht, ein anderes Mitglied auszurauben.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/social`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `social` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.social divorce`
**💰 divorce 💰**
Beendet deine Ehe.
- Syntaxformat: ```
f.divorce```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social divorce`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `social divorce` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.social marry`
**💰 marry 💰**
Macht einem Mitglied einen Heiratsantrag.
- Syntaxformat: ```
f.marry```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social marry [kullanici]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `social marry` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.social rob`
**💰 rob 💰**
Versucht, ein anderes Mitglied auszurauben.
- Syntaxformat: ```
f.[rob|steal]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `steal`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social rob [kullanici]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `social rob` abgeschlossen; Ihr Guthaben wurde aktualisiert.

#### `f.softban`
**🔨 softban 🔨**
Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
- Syntaxformat: ```
f.softban```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🧹 Mitglied soft-gebannt**
  - - alex wurde gebannt und seine letzten Nachrichten gelöscht.

#### `f.suggest`
**💡 SUGGEST 💡**
Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.
- Basissignatur der Gruppe: ```json
f.[suggest|oneri]```
- Verfügbare Unterbefehle: `suggest approve` - Genehmigt einen Vorschlag.
`suggest channel` - Legt den Kanal für Vorschläge des Servers fest.
`suggest consider` - Nimmt einen Vorschlag zur Prüfung an.
`suggest deny` - Lehnt einen Vorschlag ab.
`suggest send` - Reicht einen neuen Vorschlag auf dem Server ein.

- Kurzform-Aliase: `oneri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/suggest`
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.suggest approve`
**💡 approve 💡**
Genehmigt einen Vorschlag.
- Syntaxformat: ```
f.approve```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest approve [suggestion_id] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.suggest channel`
**💡 channel 💡**
Legt den Kanal für Vorschläge des Servers fest.
- Syntaxformat: ```
f.channel```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest channel [channel]`
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.suggest consider`
**💡 consider 💡**
Nimmt einen Vorschlag zur Prüfung an.
- Syntaxformat: ```
f.consider```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest consider [suggestion_id] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.suggest deny`
**💡 deny 💡**
Lehnt einen Vorschlag ab.
- Syntaxformat: ```
f.deny```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest deny [suggestion_id] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.suggest send`
**💡 send 💡**
Reicht einen neuen Vorschlag auf dem Server ein.
- Syntaxformat: ```
f.[send|gonder]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `gonder`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest send <metin>`
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.sync`
**⚙️ sync ⚙️**
Synchronisiert die Slash-Befehle mit diesem Server.
- Syntaxformat: ```
f.sync```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/sync`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `sync` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Synchronisiert die Benutzerrollen mit der Datenbank (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[sync_roles|rol_senkronize|rolesync]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `rol_senkronize` `rolesync`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `sync_roles` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[takemoney|ecotake]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `ecotake`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `takemoney` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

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
- **Beispielergebnis (statische Fixture):**
  - **🎫 Support-Ticket**
  - - Ihr Ticket wurde erstellt; das Team antwortet bald.

#### `f.ticket add`
**🎫 add 🎫**
Adds a member to the ticket.

**Usage:** `{prefix}ticket add <@member>` • `/ticket add member:@member`
- Syntaxformat: ```
f.add```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket add [member]`
- **Beispielergebnis (statische Fixture):**
  - **🎫 Support-Ticket**
  - - Ihr Ticket wurde erstellt; das Team antwortet bald.

#### `f.ticket remove`
**🎫 remove 🎫**
Removes a member from the ticket.

**Usage:** `{prefix}ticket remove <@member>` • `/ticket remove member:@member`
- Syntaxformat: ```
f.remove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket remove [member]`
- **Beispielergebnis (statische Fixture):**
  - **🎫 Support-Ticket**
  - - Ihr Ticket wurde erstellt; das Team antwortet bald.

#### `f.ticket setup`
**🎫 setup 🎫**
Öffnet das Panel für die Server-Einrichtung und -Verwaltung.
- Syntaxformat: ```
f.setup```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket setup`
- **Beispielergebnis (statische Fixture):**
  - **🎫 Support-Ticket**
  - - Ihr Ticket wurde erstellt; das Team antwortet bald.

#### `f.tickle`
**🎮 tickle 🎮**
Tickle someone.

**Usage:** `{prefix}tickle`
- Syntaxformat: ```
f.tickle```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `tickle` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- Basissignatur der Gruppe: ```json
f.timeout```
- Verfügbare Unterbefehle: `timeout timeout` - Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
`timeout untimeout` - Hebt die Auszeit eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/timeout`
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Mitglied stummgeschaltet**
  - - alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund

#### `f.timeout timeout`
**🔨 timeout 🔨**
Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- Syntaxformat: ```
f.timeout```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/timeout timeout [user] [minutes] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Mitglied stummgeschaltet**
  - - alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund

#### `f.timeout untimeout`
**🔨 untimeout 🔨**
Hebt die Auszeit eines Mitglieds auf
- Syntaxformat: ```
f.untimeout```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/timeout untimeout [user] [reason]`
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Mitglied stummgeschaltet**
  - - alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund

#### `f.trivia`
**🎮 trivia 🎮**
Play a trivia question.

**Usage:** `{prefix}trivia`
- Syntaxformat: ```
f.trivia```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/trivia`
- **Beispielergebnis (statische Fixture):**
  - **❓ Quiz**
  - - Richtige Antwort! **+50** Münzen

#### `f.tur`
**🧭 tur 🧭**
Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.
- Syntaxformat: ```
f.[tur|yardim-panel|rehber|baslangic]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `yardim-panel` `rehber` `baslangic`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/tur`
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `tur` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.unban`
**🔨 unban 🔨**
Hebt die Sperre eines gebannten Benutzers auf
- Syntaxformat: ```
f.unban```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Bann aufgehoben**
  - - alex kann dem Server wieder beitreten.

#### `f.untimeout`
**🔨 untimeout 🔨**
Hebt die Auszeit eines Mitglieds auf
- Syntaxformat: ```
f.untimeout```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Stummschaltung aufgehoben**
  - - alex kann wieder schreiben.

#### `f.userinfo`
**🔧 userinfo 🔧**
Zeigt detaillierte Informationen zu einem Benutzer.
- Syntaxformat: ```
f.[userinfo|ui|whois]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `ui` `whois`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/userinfo [uye]`
- **Beispielergebnis (statische Fixture):**
  - **👤 Nutzerinfo**
  - - alex — beigetreten: Beispieldatum, Rollen: Mitglied

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy prefix alias for `/ses deafen` (same leaf body).
- Syntaxformat: ```
f.vdeafen```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vdeafen` wurde angewendet und in #mod-log protokolliert.

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy prefix alias for `/ses disconnect` (same leaf body).
- Syntaxformat: ```
f.vdisconnect```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vdisconnect` wurde angewendet und in #mod-log protokolliert.

#### `f.vmove`
**🔨 vmove 🔨**
Legacy prefix alias for `/ses move` (same leaf body).
- Syntaxformat: ```
f.vmove```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vmove` wurde angewendet und in #mod-log protokolliert.

#### `f.vmute`
**🔨 vmute 🔨**
Legacy prefix alias for `/ses mute` (same leaf body).
- Syntaxformat: ```
f.vmute```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vmute` wurde angewendet und in #mod-log protokolliert.

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy prefix alias for `/ses undeafen` (same leaf body).
- Syntaxformat: ```
f.vundeafen```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vundeafen` wurde angewendet und in #mod-log protokolliert.

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy prefix alias for `/ses unmute` (same leaf body).
- Syntaxformat: ```
f.vunmute```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vunmute` wurde angewendet und in #mod-log protokolliert.

#### `f.wallet`
**💰 WALLET 💰**
Zeigt dein Brieftaschen- und Bankguthaben.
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
- **Beispielergebnis (statische Fixture):**
  - **💰 Geldbörse**
  - - Kontostand: **1.250** Münzen

#### `f.wallet cooldowns`
**💰 cooldowns 💰**
Zeigt deine Wirtschaft-Abklingzeiten.
- Syntaxformat: ```
f.[cooldowns|cd]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `cd`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet cooldowns`
- **Beispielergebnis (statische Fixture):**
  - **💰 Geldbörse**
  - - Kontostand: **1.250** Münzen

#### `f.wallet deposit`
**💰 deposit 💰**
Zahlt Geld von deiner Brieftasche auf dein Bankkonto ein.
- Syntaxformat: ```
f.[deposit|dep]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `dep`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet deposit [miktar]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Geldbörse**
  - - Kontostand: **1.250** Münzen

#### `f.wallet leaderboard`
**💰 leaderboard 💰**
Listet die reichsten Mitglieder des Servers auf.
- Syntaxformat: ```
f.[leaderboard|lb|richest]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `lb` `richest`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet leaderboard`
- **Beispielergebnis (statische Fixture):**
  - **💰 Geldbörse**
  - - Kontostand: **1.250** Münzen

#### `f.wallet profile`
**💰 profile 💰**
Shows your economy profile.
- Syntaxformat: ```
f.[profile|prof]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `prof`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet profile [kullanici]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Geldbörse**
  - - Kontostand: **1.250** Münzen

#### `f.wallet withdraw`
**💰 withdraw 💰**
Hebt Geld von deinem Bankkonto in deine Brieftasche ab.
- Syntaxformat: ```
f.[withdraw|with]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `with`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet withdraw [miktar]`
- **Beispielergebnis (statische Fixture):**
  - **💰 Geldbörse**
  - - Kontostand: **1.250** Münzen

#### `f.warn`
**🔨 warn 🔨**
Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- Syntaxformat: ```
f.warn```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/warn <user> [reason]`
- **Beispielergebnis (statische Fixture):**
  - **⚠️ Verwarnung erteilt**
  - - alex wurde verwarnt. Verwarnungen gesamt: 1. Grund: Beispielgrund

#### `f.warns`
**🔨 warns 🔨**
Legacy prefix alias for `/kayit uyarilar` (same leaf body).
- Syntaxformat: ```
f.[warns|warnlist]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `warnlist`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⚠️ Verwarnungen**
  - - alex: 1 Verwarnung (Beispielgrund)

#### `f.wave`
**🎮 wave 🎮**
Wave at someone.

**Usage:** `{prefix}wave`
- Syntaxformat: ```
f.wave```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `wave` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`
- Syntaxformat: ```
f.whitelistpanel```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Fertig**
  - - `whitelistpanel` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.

#### `f.work`
**💰 work 💰**
Verdient Geld durch Arbeit.
- Syntaxformat: ```
f.work```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/work`
- **Beispielergebnis (statische Fixture):**
  - **💼 Arbeit erledigt**
  - - Sie haben **+120** Münzen verdient.

#### `f.yeet`
**🎮 yeet 🎮**
Yeet someone.

**Usage:** `{prefix}yeet`
- Syntaxformat: ```
f.yeet```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `yeet` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt.

#### `f.yetki`
**🛡️ YETKI 🛡️**
Verwaltet Befehls- und Panel-Berechtigungen.
- Basissignatur der Gruppe: ```json
f.[yetki|permission]```
- Verfügbare Unterbefehle: `yetki komut-ac` - Aktiviert einen deaktivierten Befehl serverweit wieder.
`yetki komut-kapat` - Deaktiviert einen Befehl serverweit.
`yetki liste` - Listet die benutzerdefinierten Berechtigungen des Servers für Befehle auf.
`yetki panel-ekle` - Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel.
`yetki panel-liste` - Listet Personen und Rollen mit Zugriff aufs Webpanel auf.
`yetki panel-sil` - Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.
`yetki rol-ekle` - Gewährt einer Rolle die Berechtigung, einen Befehl zu verwenden.
`yetki rol-kaldir` - Entzieht einer Rolle die Berechtigung für einen Befehl.

- Kurzform-Aliase: `permission`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/yetki`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki komut-ac`
**🛡️ komut-ac 🛡️**
Aktiviert einen deaktivierten Befehl serverweit wieder.
- Syntaxformat: ```
f.[komut-ac|command-enable]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `command-enable`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki komut-ac <komut_adi>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki komut-ac` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki komut-kapat`
**🛡️ komut-kapat 🛡️**
Deaktiviert einen Befehl serverweit.
- Syntaxformat: ```
f.[komut-kapat|command-disable]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `command-disable`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki komut-kapat <komut_adi>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki komut-kapat` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki liste`
**🛡️ liste 🛡️**
Listet die benutzerdefinierten Berechtigungen des Servers für Befehle auf.
- Syntaxformat: ```
f.[liste|list|listele]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `list` `listele`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki liste`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki liste` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki panel-ekle`
**🛡️ panel-ekle 🛡️**
Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel.
- Syntaxformat: ```
f.panel-ekle```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-ekle <hedef> <seviye>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki panel-ekle` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki panel-liste`
**🛡️ panel-liste 🛡️**
Listet Personen und Rollen mit Zugriff aufs Webpanel auf.
- Syntaxformat: ```
f.panel-liste```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-liste`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki panel-liste` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki panel-sil`
**🛡️ panel-sil 🛡️**
Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.
- Syntaxformat: ```
f.panel-sil```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-sil <hedef>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki panel-sil` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki rol-ekle`
**🛡️ rol-ekle 🛡️**
Gewährt einer Rolle die Berechtigung, einen Befehl zu verwenden.
- Syntaxformat: ```
f.[rol-ekle|add|ekle]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `add` `ekle`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki rol-ekle <komut_adi> <rol>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki rol-ekle` wurde angewendet und in #mod-log protokolliert.

#### `f.yetki rol-kaldir`
**🛡️ rol-kaldir 🛡️**
Entzieht einer Rolle die Berechtigung für einen Befehl.
- Syntaxformat: ```
f.[rol-kaldir|remove|kaldir]```
<> erforderlich, [] optional; leer lassen öffnet eine Auswahl/ein Nutzungs-Panel
- Kurzform-Aliase: `remove` `kaldir`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki rol-kaldir <komut_adi> <rol>`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki rol-kaldir` wurde angewendet und in #mod-log protokolliert.

### Slash-Gruppen (Präfix-Gegenstück kann anders heißen)
- `/bot` — Bot-Info: über den Bot und seine Besitzer auflisten
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `bot` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/bot about` — Zeigt Version, Latenz und Systemauslastung des Bots.
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `bot about` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/bot owners` — Listet die Bot-Besitzer auf.
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `bot owners` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim` — Soziale Interaktionsaktionen: Ohrfeige, Umarmen, Tanzen und mehr
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim bite [uye]` — Beißt scherzhaft ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim bite` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim blush [uye]` — Errötet (optional wegen eines Mitglieds)
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim blush` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim boop [uye]` — Boopt scherzhaft die Nase eines Mitglieds
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim boop` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim cry [uye]` — Weint (optional wegen eines Mitglieds)
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim cry` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim cuddle [uye]` — Kuschelt mit einem Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim cuddle` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim dance [uye]` — Tanzt (optional mit einem Mitglied)
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim dance` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim highfive [uye]` — Klatscht mit einem Mitglied ab
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim highfive` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim hug [uye]` — Umarmt ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim hug` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim kiss [uye]` — Küsst ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim kiss` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim laugh [uye]` — Lacht (optional über ein Mitglied)
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim laugh` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim lick [uye]` — Leckt scherzhaft ein Mitglied ab
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim lick` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim pat [uye]` — Streichelt den Kopf eines Mitglieds
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim pat` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim poke [uye]` — Stupst scherzhaft ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim poke` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim punch [uye]` — Schlägt scherzhaft ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim punch` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim slap [uye] [sebep]` — Ohrfeigt scherzhaft ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim slap` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim tickle [uye]` — Kitzelt scherzhaft ein Mitglied
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim tickle` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim wave [uye]` — Winkt einem Mitglied zu
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim wave` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/etkilesim yeet [uye]` — Wirft scherzhaft ein Mitglied in den Weltraum
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `etkilesim yeet` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/oda-kurulum` — Özel ses odası sistemini kurar.
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `oda-kurulum` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/olcu` — Spaß-Messbefehle: Schwulen-, Autismus-, IQ- und Liebes-Quote
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `olcu` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/olcu howaustic [uye]` — Misst scherzhaft die Autismus-Quote einer Person
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `olcu howaustic` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/olcu howgay [uye]` — Misst scherzhaft die Schwulen-Quote einer Person
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `olcu howgay` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/olcu iq [uye]` — Misst scherzhaft täglich den IQ einer Person
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `olcu iq` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/olcu love <uye> [uye2]` — Misst die Liebe zwischen zwei Personen
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `olcu love` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/profil` — Profilbilder: Avatar und Banner
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `profil` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/profil avatar [uye]` — Zeigt das Profilbild eines Benutzers.
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `profil avatar` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/profil banner [uye]` — Zeigt das Profilbanner-Bild eines Benutzers.
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `profil banner` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/rastgele` — Zufällige Inhalte: Witz, interessanter Fakt und Mock-Text
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `rastgele` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/rastgele fact` — Sendet einen zufälligen interessanten Fakt
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `rastgele fact` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/rastgele joke` — Ruft einen zufälligen Witz ab
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `rastgele joke` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.
- `/rastgele mock <mesaj>` — Verwandelt deinen Text in spöttische Wechselschreibung
  - **Beispielergebnis (statische Fixture):** **✅ Fertig**
  - **Beispielergebnis (statische Fixture):** - `rastgele mock` wurde erfolgreich ausgeführt und das Ergebnis angezeigt.


## 4. Panel-Einstiege

### Einstieg zum Moderationspanel
**🛡️ Moderator-Steuerungspanel**
Bitte wähle unten die gewünschte Aktion aus. Zerstörerische Aktionen durchlaufen einen Bestätigungsschritt.
- Mitgliederaktionen: Kicken • Sperren • Softban • Stumm/Stumm aufheben • Sperre aufheben • Verwarnen
- Kanalaktionen: Bereinigen • Nuke • Sperren/Entsperren • Slowmode
*Kumiho • /modpanel*
**Steuerung:**
- 👢 Kicken
- 🔨 Sperren
- 🧹 Softban
- ⏱️ Stumm/Stumm aufheben
- ✅ Sperre aufheben
- 🧹 Bereinigen
- ☢️ Nuke
- 🔒 Sperren/Entsperren
- ⏳ Slowmode
- ⚠️ Verwarnen

#### Innere Abläufe des Moderationspanels (Mitgliederauswahl, Formulare, Bestätigung)
**kick**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**ban**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**softban**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**timeout**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**Kick - alex**
- Grund — Warum führst du diese Aktion aus? (Optional)
**Ban - alex**
- Grund — Warum führst du diese Aktion aus? (Optional)
**Timeout**
- Dauer (w-d-h-m) — Z. B. 1d 2h 30m
- Grund — Warum versetzt du in Timeout? (Optional)
**Sperre aufheben (Unban)**
- Benutzer-ID — ID des Benutzers, dessen Sperre aufgehoben wird
- Grund — Warum hebst du die Sperre auf? (Optional)
**Nachrichten löschen**
- Anzahl der zu löschenden Nachrichten — Eine Zahl zwischen 1-500
**Slowmode für Kanal**
- Verzögerung (Sekunden oder "off") — Z. B. 5, 10, 60 oder off
- ✅ Bestätigen
- ❌ Abbrechen

### Hauptmenü der Server-Einrichtung
**⚙️ Kumiho System-Einrichtungsmenü**
Bitte wähle aus dem Menü unten das System, das du konfigurieren möchtest.

📊 Systemstatus

- Log-System: ⬜ Nicht installiert
- Ticket-System: ⬜ Nicht installiert
- Private Voice-Räume: ⬜ Nicht installiert
- Level-System: ⬜ Nicht installiert
- Bewerbungssystem: ⬜ Nicht installiert
- Vorschlagssystem: ⬜ Nicht installiert
- AutoMod: ⬜ Nicht installiert
- Forum-Systeme: ⬜ Nicht installiert
- Giveaway-System: ⬜ Nicht installiert
- Sprache: ✅ Installiert
- Begrüßung: ⬜ Nicht installiert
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
  - 👋 Begrüßung — Willkommenstext und -kanal für neue Mitglieder

#### Unteransichten der Einrichtung
**📝 Log-System**
**📝 Log-System einrichten**
**Schnelleinrichtung** erstellt alle Kanäle automatisch, oder verwalte mit **Detaileinstellungen** die einzelnen Schalter.
**Steuerung:**
- ⚙️ Welchen Log-Schalter möchtest du verwalten?
  - 📝 Nachrichten-Log — Logs zu gelöschten und bearbeiteten Nachrichten
  - 🎙️ Voice-Log — Logs zu Raumbeitritt, -austritt und Streams
  - 🛡️ Moderations-Log — Logs zu Mitarbeiteraktionen
  - ⚙️ Server-Log — Logs zu Rollen, Berechtigungen und Servereinstellungen
  - ⚠️ Verwarnungs-Log — Logs zum Hinzufügen/Entfernen von Verwarnungen
  - 🎫 Ticket-Log — Logs zum Öffnen/Schließen von Support-Tickets
  - 📋 Bewerbungs-Log — Logs zur Genehmigung/Ablehnung von Formularbewerbungen
  - 💌 Einladungs-Log — Logs zur Erstellung/Nutzung von Einladungen
  - 🎭 Rollen-Log — Logs zum Geben/Entfernen von Mitgliedsrollen
- ✨ Schnelleinrichtung
- 🗑️ Werkseinstellungen
- 🔙 Zurück zum Hauptmenü
**🎫 Ticket-System**
**🎫 Ticket-System einrichten**
Richte das Support-Ticket-System ein.
**Steuerung:**
- 📁 Wähle die Kategorie, in der Tickets geöffnet werden
- 📝 Ticket-Logkanal auswählen
- 🛡️ Support-Rolle auswählen
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
- 📩 Support-Panel senden
**🎙️ Private Voice-Räume**
**🎙️ Private Voice-Räume einrichten**
Richte das System ein, in dem Nutzer ihre eigenen Voice-Räume erstellen können.
- Schnelleinrichtung: Die Kategorie und der Hub-Kanal `➕ Oda Oluştur` werden automatisch erstellt.
- Vorhandener Kanal: Du kannst einen fertigen Voice-Kanal als Hub auswählen.
**Steuerung:**
- 🎙️ Raum-Hub-Kanal auswählen
- 📁 Wähle die Kategorie, in der Räume geöffnet werden
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
**📈 Level-System**
**📈 Level-System einrichten**
Richte das XP- und Level-Up-Ankündigungssystem ein.
**Steuerung:**
- 📢 Kanal für Level-Up-Benachrichtigungen auswählen
- 🚫 Kanäle auswählen, die keine XP geben (optional)
- 🧑 Mitglied zum Hinzufügen/Entfernen von XP auswählen...
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
- 🎁 Belohnung hinzufügen
- ⚡ Multiplikator hinzufügen
- 📊 Einstellungen anzeigen
**📋 Bewerbungssystem**
**📋 Bewerbungssystem einrichten**
Richte Mitarbeiter-Bewerbungs- und Supportformulare ein.
**Steuerung:**
- ⚙️ Detaileinstellungen (Formular)...
  - 🌐 Web-Dashboard-Einstellungen — Erweiterte Einstellungen findest du im Web-Panel
- ✨ Schnelleinrichtung
- 🛠️ Benutzerdefiniertes Formular erstellen
- 🗑️ Zurück zu den Werkseinstellungen
**💡 Vorschlagssystem**
**💡 Vorschlagssystem einrichten**
Richte den Vorschlagskanal ein, in dem Mitglieder ihre Ideen teilen können.
**Steuerung:**
- 💡 Wähle den Kanal, an den Vorschläge gesendet werden
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
**🛡️ AutoMod**
**🛡️ AutoMod-System einrichten**
Konfiguriere den Schutz vor Spam, Beleidigungen und Werbung.
**Steuerung:**
- 📝 AutoMod-Logkanal auswählen (optional)
- 🛡️ Whitelist-Rolle auswählen
- ⚙️ Detaileinstellungen (AutoMod Ein/Aus)...
  - 🤬 Schutz vor Beleidigungen
  - 🔗 Linkschutz
  - 🛡️ Spam-Schutz
- 💾 Speichern [disabled]
- ✨ Maximale Sicherheit
- 🗑️
**💬 Forum-Systeme**
**💬 Forum-System einrichten**
Richte das Server-Forum (Fragen & Antworten usw.) mit einem Klick ein.
**Steuerung:**
- ⚙️ Detaileinstellungen (Forum)...
  - 🌐 Web-Dashboard-Einstellungen — Erweiterte Einstellungen findest du im Web-Panel
- ✨ Schnelleinrichtung
**🎉 Giveaway-System**
**🎉 Giveaway-System einrichten**
Richte den Giveaway-Kanal und die zugehörige Infrastruktur ein.
**Steuerung:**
- ⚙️ Detaileinstellungen (Giveaway)...
  - 🌐 Web-Dashboard-Einstellungen — Erweiterte Einstellungen findest du im Web-Panel
- ✨ Schnelleinrichtung
**🌐 Sprache**
**🌐 Sprache**
Wähle die Standardsprache des Servers. Mitglieder ohne Präferenz sehen diese Sprache; wer eine Präferenz hat, behält seine eigene.

**Aktive Sprache:** de (`de`)

Hinweis: Die Werkseinstellungen (Reset) löschen die Server-Sprache **nicht**; die Sprache wird in einer eigenen Tabelle `guild_preferences` gespeichert und ist vom Reset nicht betroffen. Mitglieder können ihre eigene Sprache mit `/language` wählen.
**Steuerung:**
- 🌐 Server-Sprache auswählen
  - 🇬🇧 English — Server-Standard: Englisch
  - 🇹🇷 Türkçe — Server-Standard: Türkisch
- 🔙 Zurück zum Hauptmenü
**👋 Begrüßung**
**👋 Begrüßungseinstellungen**
Richte die Begrüßung für neue Mitglieder ein. Ist ein Kanal gesetzt, geht die Begrüßung dorthin; sonst wird zuerst eine DM versucht, dann ein automatischer Kanal.

Kanal: **Automatisch** (Systemkanal / erster geeigneter Kanal)
Text: **Standard** fester Begrüßungstext

Tipp: Du kannst member-, guild- und mention-Platzhalter in geschweiften Klammern im Text verwenden (z. B. {member}).
**Steuerung:**
- 👋 Begrüßungskanal wählen
- ✏️ Text bearbeiten
- 🤖 Automatischer Kanal
- 💾 Speichern [disabled]
- 🗑️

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
Klicke auf die Schaltfläche **Support-Panel senden**, um das Panel, über das Nutzer Support-Anfragen öffnen können, in diesen Kanal zu senden.

Konfiguriere Kategorie, Teamrollen und Log-Kanal über dieses Panel oder das **Web-Dashboard**.
- Panel einrichten: `/ticket` • `f.ticket`
- Support-Panel senden: `/ticket setup` • `f.ticket setup`
- Mitglied hinzufügen / entfernen: `/ticket add|remove`
*Kumiho • Support & Kommunikation*
**Steuerung:**
- 📁 Wähle die Kategorie, in der Tickets geöffnet werden
- 📝 Ticket-Logkanal auswählen
- 🛡️ Support-Rolle auswählen
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
- 📩 Support-Panel senden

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
Du benötigst folgende Berechtigung(en), um diesen Befehl zu verwenden: `Mitglieder bannen`.
Diese Berechtigung gehört meist zu einer Rolle — bitte einen Server-Administrator, wenn du sie haben solltest.
Gib `f.help ban` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Hilfe

### Wenn eine besondere Rolle nötig ist
**❌ Zugriff verweigert**
Du hast nicht die über das Webpanel zugewiesene Sonderrolle, die für die Verwendung dieses Befehls erforderlich ist. Bitte einen Server-Administrator, wenn du sie haben solltest.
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
Du musst **37 Sekunden** warten, bevor du diesen Befehl erneut verwenden kannst.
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
**🌐 Deine Sprache**
Aktuell: **de** (deine Präferenz) · Server-Standard: **English**

Wähle eine Sprache oder setze deine zurück.
**Steuerung:**
- Türkçe
- English
- Zurücksetzen

### Persönliches Sprachpanel (Adminsicht)
**🌐 Deine Sprache**
Aktuell: **de** (deine Präferenz) · Server-Standard: **English**

Wähle eine Sprache oder setze deine zurück.
**Steuerung:**
- Türkçe
- English
- Zurücksetzen
- Server: Türkçe
- Server: English ✅ [disabled]

Nach der Auswahl öffnet sich die Tour in der gewählten Sprache (siehe Abschnitt 2).
