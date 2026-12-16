# Momentaufnahme der Benutzeroberfläche

Diese Datei enthält alles, was ein Erstnutzer des Bots sieht: das Hilfemenü, die Tour Schritt für Schritt, jeden Befehl, die Panel-Einstiege, Beispiel-Fehlermeldungen und den Ablauf der Sprachauswahl. Beispielserver: Kanäle #genel, #duyurular, #mod-log; Rollen Kurucu, Moderatör, Üye. Beispielname des Bot-Benutzers: Kumiho. Die folgenden Seiten wurden aus der Sicht des Servergründers gerendert; die Befehlsliste enthält jeden Befehl, den ein Nutzer sehen kann.

## 1. Hilfemenü

### Startpanel und Menüsteuerung
**❓ Interaktives Hilfe-Center ❓**
Willkommen! Nutze das Auswahlmenü unten, um nahtlos durch die verfügbaren Toolsets und Module zu blättern.

**Schnellnavigation:**
Überspringe dieses Menü jederzeit vollständig mit: `f.help [command]`

Befehle funktionieren auf drei Arten: `f.tur`, `/tur` oder `@Kumiho tur`.
**Steuerung:**
- Wähle eine Kategorie, um Befehle anzusehen...
  - ⚙️ Verwaltung & Einstellungen — 19 Befehle in Verwaltung & Einstellungen.
  - 🔨 Moderation — 33 Befehle in Moderation.
  - 🛡️ Berechtigungen — 5 Befehle in Berechtigungen.
  - 📊 Allgemeine Tools — 17 Befehle in Allgemeine Tools.
  - 💰 Wachstum & Wirtschaft — 18 Befehle in Wachstum & Wirtschaft.
  - 🔀 Automatisierung & Flows — 1 Befehle in Automatisierung & Flows.
  - 📝 Bewerbungen & Formulare — 5 Befehle in Bewerbungen & Formulare.
  - 🎮 Spaß & Tools — 39 Befehle in Spaß & Tools.
  - 🎙️ Private Voice-Räume — 1 Befehle in Private Voice-Räume.
  - 🎫 Support & Kontakt — 1 Befehle in Support & Kontakt.
  - 📜 General — 1 Befehle in General.
- ⬅️ Zurück [disabled]
- Seite 1/1 [disabled]
- ➡️ Weiter [disabled]
- 🤖 Zu deinem Server hinzufügen (https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands)
- 🌐 Web-Panel öffnen (https://admin-foxy.duckdns.org)
### Kategorieseiten
#### Verwaltung & Einstellungen — Seite 1
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.[botban|banbot] [target]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot] [target]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.db `: Zeigt die Datenbank- & Dashboard-Log-Schalter.
- `f.dblog [event_type] [user] [limit=10]`: Listet die neuesten db_event_logs-Einträge auf.
- `f.[ecoban|economyban] [target]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban] [target]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Verwaltung & Einstellungen — Seite 2
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.forum `: Erstellt und verwaltet Forumskanäle
- `f.[forum_create|forum_olustur|forumkur|createforum] <isim>`: Erstellt einen neuen Forum-Kanal (Prefix-Verknüpfung).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>`: Löscht einen Forum-Kanal (Prefix-Verknüpfung).
- `f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>`: Öffnet einen neuen Beitrag in einem Forum-Kanal (Prefix-Verknüpfung).
- `f.[forumpanel|forum_panel|forumpaneli] `: Öffnet das Panel zum Löschen von Foren: Kanal wählen, per Name bestätigen, löschen.
- `f.[givemoney|ecogive|mint] [target] [amount]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Verwaltung & Einstellungen — Seite 3
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.[language|dil] `: Öffnet das Sprach-Panel (nur für dich sichtbar).
- `f.log `: Öffnet das Log-System-Panel. Kanäle & Schalter gibt es auch im Web-Panel.
- `f.owner `: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.setup `: Öffnet die Server-Einrichtung. Viele Einstellungen gibt es auch im Web-Panel.
- `f.sync `: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[sync_roles|rol_senkronize|rolesync] `: Synchronisiert die Benutzerrollen mit der Datenbank (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Verwaltung & Einstellungen — Seite 4
**⚙️ Verwaltung & Einstellungen ⚙️**
**Verwaltung & Einstellungen Befehle.**

**Befehlsliste:**
- `f.[takemoney|ecotake] [target] [amount]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 1
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.anti-nuke `: Anti-Nuke-Paniksperre: Auto-Sperre bei Aktions-Bursts, Status, Schwellen.
- `f.automod `: Verwaltet die Auto-Moderations-Filter.
- `f.ban [user] [reason]`: Bannt ein Mitglied dauerhaft vom Server
- `f.clearwarn <warn_id>`: Legacy-Prefix-Alias für `/kayit uyari-sil` (gleiche Funktion).
- `f.create_channel <channel_name>`: Legacy-Prefix-Alias für `/kanal olustur` (gleiche Funktion).
- `f.delete_channel <channel>`: Legacy-Prefix-Alias für `/kanal sil` (gleiche Funktion).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 2
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.joingate `: Prüft neue Mitglieder beim Beitritt: Kontoalter, Avatar, Namensmuster und Beitritts-Spikes.
- `f.kanal `: Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- `f.kayit `: Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- `f.kick [user] [reason]`: Wirft ein Mitglied vom Server
- `f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]`: Legacy-Prefix-Alias für `/kayit liste` (gleiche Funktion).
- `f.[modpanel|mod_panel] `: Öffnet das Moderator-Steuerungspanel mit Schaltflächen
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 3
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.nuke [channel]`: Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
- `f.panic-lock `: Sperrt diesen Server sofort panik (nur Besitzer).
- `f.panic-unlock `: Hebt die Panik-Sperre auf (nur Besitzer).
- `f.purge [amount]`: Löscht massenhaft die angegebene Anzahl von Nachrichten aus dem Kanal
- `f.restore `: Erstellt gelöschte Rollen, Kategorien und Kanäle aus dem Snapshot neu (nur Serverinhaber).
- `f.ses `: Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 4
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.[slowmode|yavasmod|slow] [seconds=0] [channel]`: Stellt die Slowmode-Verzögerung des Kanals ein
- `f.snapshot `: Speichert ein Wiederherstellungsbild der Serverstruktur (nur Serverinhaber).
- `f.softban [user] [days=7] [reason]`: Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
- `f.timeout [user] [minutes] [reason]`: Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- `f.unban <user_id> [reason]`: Hebt die Sperre eines gebannten Benutzers auf
- `f.untimeout [user] [reason]`: Hebt die Auszeit eines Mitglieds auf
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 5
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.vdeafen <user> [reason]`: Legacy-Prefix-Alias für `/ses deafen` (gleiche Funktion).
- `f.vdisconnect <user> [reason]`: Legacy-Prefix-Alias für `/ses disconnect` (gleiche Funktion).
- `f.vmove <user> <channel> [reason]`: Legacy-Prefix-Alias für `/ses move` (gleiche Funktion).
- `f.vmute <user> [reason]`: Legacy-Prefix-Alias für `/ses mute` (gleiche Funktion).
- `f.vundeafen <user> [reason]`: Legacy-Prefix-Alias für `/ses undeafen` (gleiche Funktion).
- `f.vunmute <user> [reason]`: Legacy-Prefix-Alias für `/ses unmute` (gleiche Funktion).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Moderation — Seite 6
**🔨 Moderation 🔨**
**Moderation Befehle.**

**Befehlsliste:**
- `f.warn <user> [reason]`: Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- `f.[warns|warnlist] [user]`: Legacy-Prefix-Alias für `/kayit uyarilar` (gleiche Funktion).
- `f.whitelistpanel `: Verwaltet Whitelist-Domains über ein Panel (Button/Modal/Select).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Berechtigungen — Seite 1
**🛡️ Berechtigungen 🛡️**
**Berechtigungen Befehle.**

**Befehlsliste:**
- `f.[category-permissions|kategori-izinleri] `: Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- `f.[command-disable|komut-kapat] <komut_adi>`: Deaktiviert einen Befehl serverweit. (prefix)
- `f.[command-enable|komut-ac] <komut_adi>`: Aktiviert einen deaktivierten Befehl serverweit wieder. (prefix)
- `f.[panel-permission|panel-yetki] `: Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- `f.[yetki|permission] `: Verwaltet Befehls- und Panel-Berechtigungen.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Allgemeine Tools — Seite 1
**📊 Allgemeine Tools 📊**
**Allgemeine Tools Befehle.**

**Befehlsliste:**
- `f.[about|botinfo|stats] `: Zeigt Version, Latenz und Systemauslastungs-Informationen des Bots.
- `f.analytics `: Community analytics and activity roles.
- `f.[avatar|pfp|profile picture] [member]`: Zeigt das Profilbild eines Benutzers.
- `f.banner [member]`: Zeigt das Profilbanner-Bild eines Benutzers.
- `f.[giveaway|gway|cekilis] `: Startet und verwaltet Gewinnspiele.
- `f.[giveawaypanel|cekilispanel] `: Öffnet das Panel zum Starten eines Gewinnspiels.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Allgemeine Tools — Seite 2
**📊 Allgemeine Tools 📊**
**Allgemeine Tools Befehle.**

**Befehlsliste:**
- `f.[oneripanel|suggestpanel] `: Öffnet ein Panel, das ausstehende Vorschläge in einem Auswahlmenü auflistet und sie genehmigen, ablehnen oder prüfen lässt.
- `f.owners `: Listet die Bot-Besitzer auf.
- `f.ozelkomut `: Definiert statische Antwort-Auslöser (nur Präfix, niemals Slash-Befehle); verwalte sie mit ekle, sil und liste. Variablen: {user} (Mitgliedserwähnung), {username} (Anzeigename), {server} (Servername), {channel} (Kanalerwähnung), {args} (was nach dem Auslöser getippt wird). Unbekannte Platzhalter bleiben wörtlich.
- `f.panel `: Zeigt die Web-Panel-(Dashboard-)Adresse.
- `f.ping `: Misst die Antwortlatenz des Bots.
- `f.[poll|anket] [text]`: Abstimmung per Schaltfläche: Frage | Option1 | Option2 (optionale Dauer davor).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Allgemeine Tools — Seite 3
**📊 Allgemeine Tools 📊**
**Allgemeine Tools Befehle.**

**Befehlsliste:**
- `f.starboard `: Starboard settings (Manage Server).
- `f.[suggest|oneri] [text]`: Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.
- `f.[tur|yardim-panel|rehber|baslangic] `: Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.
- `f.[userinfo|ui|whois] [member]`: Zeigt detaillierte Informationen zu einem Benutzer.
- `f.voiceroles `: Sprachgebundene Rollen: ordne einem festen Sprachkanal eine Rolle zu; Mitglieder erhalten sie im Kanal.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 1
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.[carpanpanel|multiplierpanel|carpan_panel] `: Öffnet das Panel zum Entfernen des XP-Multiplikators (Select statt Rolle tippen).
- `f.daily `: Holt deine Tagesbelohnung ab.
- `f.earn `: Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
- `f.[econpanel|marketpanel|pazar] `: Öffnet das Wirtschafts-Panel mit Schaltflächen (Gegenstände kaufen/verkaufen).
- `f.farm `: Verwaltet deine virtuelle Farm.
- `f.gamble `: Spielt Kopf oder Zahl mit einem Einsatz.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 2
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.[inventory|inv] [kullanici]`: Zeigt dein Inventar.
- `f.invite `: Zeigt die Einladungs-Bestenliste und deine Einladungszahl.
- `f.leaderboard `: Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- `f.level `: Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- `f.[market|shop|store] `: Listet die Gegenstände im Wirtschafts-Shop auf.
- `f.[pay|give] [kullanici] [miktar]`: Sendet Geld an ein anderes Mitglied.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Wachstum & Wirtschaft — Seite 3
**💰 Wachstum & Wirtschaft 💰**
**Wachstum & Wirtschaft Befehle.**

**Befehlsliste:**
- `f.perk `: Verwaltet deine gekauften Wirtschafts-Vorteile.
- `f.rank [member]`: Zeigt die Level-Karte eines Mitglieds.
- `f.rep [member]`: Reputation: give +rep to helpful members.
- `f.social `: Soziale Wirtschafts-Befehle: Raub und Heirat.
- `f.[wallet|balance|bal] [kullanici]`: Zeigt dein Brieftaschen- und Bankguthaben.
- `f.work `: Verdient Geld durch Arbeit.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Automatisierung & Flows — Seite 1
**🔀 Automatisierung & Flows 🔀**
**Automatisierung & Flows Befehle.**

**Befehlsliste:**
- `f.[akıs|akis|akış|flow|flows] [rest]`: Logische Flows: Ereignis -> Bedingung -> Aktion-Automatisierungen. Template-Variablen für send_message-Text: {user} {user.id} {user.name} {server.name} (jedes Ereignis); {channel} (level_up, voice_join, voice_leave); {role} (nur die konfigurierte Grant-/Revoke-Rolle dieser Regel); {level} (nur level_up); {duration} (nur voice_leave, Minuten). Nicht angegebene Variablen werden leer gerendert; Nachrichten pingen nie @everyone/@here oder eine Rolle/einen Nutzer an. Phase-3: das message_created-Ereignis und die Bedingungen content_exact=, content_prefix=, content_contains=, content_word= (Bot-Besitzer-Schalter FLOW_CONTENT_TRIGGERS_ENABLED); Chaining per FLOW_CHAINING_ENABLED, Invoke per FLOW_INVOKE_ENABLED. actor_is=<Nutzer> wird nur für diesen Nutzer ausgelöst (max. 3 pro Regel). Boolesche Bedingungen (kanonisch): Gruppieren Sie Alternativen zwischen group=any und group=end und negieren Sie eine Bedingung mit not_<key>= (NOT-Beispiel: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hallo`); OR-Beispiel: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Akzeptierte Aliase: any_of=<Bedingung>;<Bedingung> (Alias or=), !<key>=, lacks_role= (not_has_role= wird bevorzugt). min_level= (level_at_least) ist ein Crossing-Test, kein Zustandsprädikat: Es wird nur beim Erreichen der Schwelle ausgelöst (9->10 für min_level=10), nicht wann immer die Stufe schon erreicht oder überschritten ist. Burst/Sprachzeit: msg_burst=<Anzahl>[/<Zeitfenster>], z. B. msg_burst=20/3m (Standard count=20 window=180s; braucht FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<Minuten> (nur voice_leave; braucht FLOW_VOICE_TIME_CONDITIONS_ENABLED).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Bewerbungen & Formulare — Seite 1
**📝 Bewerbungen & Formulare 📝**
**Bewerbungen & Formulare Befehle.**

**Befehlsliste:**
- `f.[form|basvuru|app] `: Öffnet das Einrichtungs-Panel für das Formular-System.
- `f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`: Erstellt ein neues benutzerdefiniertes Formular (Textkürzel)
- `f.[form_delete|form_sil] <form_id>`: Löscht ein Formular und seine Fragen aus der Datenbank (Textkürzel)
- `f.[form_send_message|form_mesaji_gonder] <form_id>`: Veröffentlicht das Formular in diesem Kanal, damit Nutzer es ausfüllen können (Textkürzel)
- `f.[formpanel|form_panel] `: Öffnet das Panel zum Löschen von Formularen (Auswahl per Select, ohne ID-Eingabe).
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 1
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.8ball [question]`: Fragt die magische 8-Kugel.
- `f.bite [member]`: Beißt jemanden.
- `f.blush [member]`: Errötet.
- `f.boop [member]`: Tippt jemandem auf die Nase.
- `f.[cat|meow] `: Holt ein zufälliges Katzenbild.
- `f.[choose|choice] [choices]`: Lässt den Bot zwischen Optionen wählen.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 2
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.[coinflip|cf] `: Wirft eine Münze.
- `f.cry [member]`: Weint.
- `f.cuddle [member]`: Kuschelt mit jemandem.
- `f.dance [member]`: Tanzt.
- `f.[dog|woof] `: Holt ein zufälliges Hundebild.
- `f.fact `: Zeigt einen zufälligen interessanten Fakt.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 3
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.[funpanel|eglencepanel] `: Öffnet das Spaß-Panel: Aktion+Mitglied-Auswahl, 8-Ball- und Würfel-Modals.
- `f.highfive [member]`: Gibt jemandem ein High Five.
- `f.[howaustic|howautistic] [user]`: Misst, wie autistisch jemand ist.
- `f.howgay [user]`: Misst, wie schwul jemand ist.
- `f.hug [member]`: Umarms jemanden.
- `f.iq [member]`: Misst den IQ von jemandem.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 4
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.joke `: Erzählt einen zufälligen Witz.
- `f.kiss [member]`: Küsst jemanden.
- `f.laugh [member]`: Lacht.
- `f.lick [member]`: Leckt jemanden ab.
- `f.love [user] [user2]`: Misst die Liebe zwischen zwei Nutzern.
- `f.meme `: Holt ein zufälliges Meme von Reddit.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 5
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.mock [message]`: Macht sich über eine Nachricht lustig.
- `f.nsfw `: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- `f.pat [member]`: Tätschelt jemanden.
- `f.poke [member]`: Stupst jemanden an.
- `f.punch [member]`: Schlägt jemanden.
- `f.quote [link]`: Verwandelt eine beantwortete Nachricht in eine elegante Zitatkarte.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 6
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.[rage|ragebait|rb] [member] [amount=5]`: Gibt einem Nutzer Ragebait-Punkte.
- `f.[roll|dice] [sides=6]`: Würfelt.
- `f.rps [choice]`: Spielt Schere-Stein-Papier.
- `f.say [target] [message]`: Lässt den Bot etwas sagen.
- `f.slap [member] [reason]`: Ohrfeigt jemanden.
- `f.tickle [member]`: Kitzelt jemanden.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Spaß & Tools — Seite 7
**🎮 Spaß & Tools 🎮**
**Spaß & Tools Befehle.**

**Befehlsliste:**
- `f.trivia `: Stellt eine Quizfrage.
- `f.wave [member]`: Winkt jemandem.
- `f.yeet [member]`: Wirft jemanden.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Private Voice-Räume — Seite 1
**🎙️ Private Voice-Räume 🎙️**
**Private Voice-Räume Befehle.**

**Befehlsliste:**
- `f.[room-setup|oda|oda-kurulum] `: Richtet das System für private Sprachräume ein.
*Nutze f.help [command] für genaue Argumentregeln.*
#### Support & Kontakt — Seite 1
**🎫 Support & Kontakt 🎫**
**Support & Kontakt Befehle.**

**Befehlsliste:**
- `f.[ticket|bilet] `: Öffnet das Panel zur Einrichtung von Support-Tickets.
*Nutze f.help [command] für genaue Argumentregeln.*
#### General — Seite 1
**📜 General 📜**
**General Befehle.**

**Befehlsliste:**
- `f.[help|h] [command]`: Öffnet das Hilfe-Panel.
*Nutze f.help [command] für genaue Argumentregeln.*
### Detailseiten der Kategorien
**📊 Allgemeine Tools 📊**
*Keine Kategorie-Beschreibung angegeben.*
- `f.analytics `: Community analytics and activity roles.

**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.anti-nuke `: Anti-Nuke-Paniksperre: Auto-Sperre bei Aktions-Bursts, Status, Schwellen.
- `f.panic-lock `: Sperrt diesen Server sofort panik (nur Besitzer).
- `f.panic-unlock `: Hebt die Panik-Sperre auf (nur Besitzer).


**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.automod `: Verwaltet die Auto-Moderations-Filter.
- `f.whitelistpanel `: Verwaltet Whitelist-Domains über ein Panel (Button/Modal/Select).

**⌨️ Allgemeine Tools ⌨️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.ozelkomut `: Definiert statische Antwort-Auslöser (nur Präfix, niemals Slash-Befehle); verwalte sie mit ekle, sil und liste. Variablen: {user} (Mitgliedserwähnung), {username} (Anzeigename), {server} (Servername), {channel} (Kanalerwähnung), {args} (was nach dem Auslöser getippt wird). Unbekannte Platzhalter bleiben wörtlich.

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.db `: Zeigt die Datenbank- & Dashboard-Log-Schalter.
- `f.dblog [event_type] [user] [limit=10]`: Listet die neuesten db_event_logs-Einträge auf.

**💰 Wachstum & Wirtschaft 💰**
**Persistent economy game: wallet, bank, inventory, gambling, farm and perks.**
- `f.daily `: Holt deine Tagesbelohnung ab.
- `f.earn `: Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
- `f.[econpanel|marketpanel|pazar] `: Öffnet das Wirtschafts-Panel mit Schaltflächen (Gegenstände kaufen/verkaufen).
- `f.farm `: Verwaltet deine virtuelle Farm.
- `f.gamble `: Spielt Kopf oder Zahl mit einem Einsatz.
- `f.[inventory|inv] [kullanici]`: Zeigt dein Inventar.
- `f.[market|shop|store] `: Listet die Gegenstände im Wirtschafts-Shop auf.
- `f.[pay|give] [kullanici] [miktar]`: Sendet Geld an ein anderes Mitglied.
- `f.perk `: Verwaltet deine gekauften Wirtschafts-Vorteile.
- `f.social `: Soziale Wirtschafts-Befehle: Raub und Heirat.
- `f.[wallet|balance|bal] [kullanici]`: Zeigt dein Brieftaschen- und Bankguthaben.
- `f.work `: Verdient Geld durch Arbeit.

**🔀 Automatisierung & Flows 🔀**
**Logic flows: rule management commands and the live executor.**
- `f.[akıs|akis|akış|flow|flows] [rest]`: Logische Flows: Ereignis -> Bedingung -> Aktion-Automatisierungen. Template-Variablen für send_message-Text: {user} {user.id} {user.name} {server.name} (jedes Ereignis); {channel} (level_up, voice_join, voice_leave); {role} (nur die konfigurierte Grant-/Revoke-Rolle dieser Regel); {level} (nur level_up); {duration} (nur voice_leave, Minuten). Nicht angegebene Variablen werden leer gerendert; Nachrichten pingen nie @everyone/@here oder eine Rolle/einen Nutzer an. Phase-3: das message_created-Ereignis und die Bedingungen content_exact=, content_prefix=, content_contains=, content_word= (Bot-Besitzer-Schalter FLOW_CONTENT_TRIGGERS_ENABLED); Chaining per FLOW_CHAINING_ENABLED, Invoke per FLOW_INVOKE_ENABLED. actor_is=<Nutzer> wird nur für diesen Nutzer ausgelöst (max. 3 pro Regel). Boolesche Bedingungen (kanonisch): Gruppieren Sie Alternativen zwischen group=any und group=end und negieren Sie eine Bedingung mit not_<key>= (NOT-Beispiel: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hallo`); OR-Beispiel: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Akzeptierte Aliase: any_of=<Bedingung>;<Bedingung> (Alias or=), !<key>=, lacks_role= (not_has_role= wird bevorzugt). min_level= (level_at_least) ist ein Crossing-Test, kein Zustandsprädikat: Es wird nur beim Erreichen der Schwelle ausgelöst (9->10 für min_level=10), nicht wann immer die Stufe schon erreicht oder überschritten ist. Burst/Sprachzeit: msg_burst=<Anzahl>[/<Zeitfenster>], z. B. msg_burst=20/3m (Standard count=20 window=180s; braucht FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<Minuten> (nur voice_leave; braucht FLOW_VOICE_TIME_CONDITIONS_ENABLED).

**📝 Bewerbungen & Formulare 📝**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[form|basvuru|app] `: Öffnet das Einrichtungs-Panel für das Formular-System.
- `f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]`: Erstellt ein neues benutzerdefiniertes Formular (Textkürzel)
- `f.[form_delete|form_sil] <form_id>`: Löscht ein Formular und seine Fragen aus der Datenbank (Textkürzel)
- `f.[form_send_message|form_mesaji_gonder] <form_id>`: Veröffentlicht das Formular in diesem Kanal, damit Nutzer es ausfüllen können (Textkürzel)
- `f.[formpanel|form_panel] `: Öffnet das Panel zum Löschen von Formularen (Auswahl per Select, ohne ID-Eingabe).

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.forum `: Erstellt und verwaltet Forumskanäle
- `f.[forum_create|forum_olustur|forumkur|createforum] <isim>`: Erstellt einen neuen Forum-Kanal (Prefix-Verknüpfung).
- `f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>`: Löscht einen Forum-Kanal (Prefix-Verknüpfung).
- `f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>`: Öffnet einen neuen Beitrag in einem Forum-Kanal (Prefix-Verknüpfung).
- `f.[forumpanel|forum_panel|forumpaneli] `: Öffnet das Panel zum Löschen von Foren: Kanal wählen, per Name bestätigen, löschen.

**🎮 Spaß & Tools 🎮**
*Keine Kategorie-Beschreibung angegeben.*
- `f.8ball [question]`: Fragt die magische 8-Kugel.
- `f.bite [member]`: Beißt jemanden.
- `f.blush [member]`: Errötet.
- `f.boop [member]`: Tippt jemandem auf die Nase.
- `f.[cat|meow] `: Holt ein zufälliges Katzenbild.
- `f.[choose|choice] [choices]`: Lässt den Bot zwischen Optionen wählen.
- `f.[coinflip|cf] `: Wirft eine Münze.
- `f.cry [member]`: Weint.
- `f.cuddle [member]`: Kuschelt mit jemandem.
- `f.dance [member]`: Tanzt.
- `f.[dog|woof] `: Holt ein zufälliges Hundebild.
- `f.fact `: Zeigt einen zufälligen interessanten Fakt.
- `f.[funpanel|eglencepanel] `: Öffnet das Spaß-Panel: Aktion+Mitglied-Auswahl, 8-Ball- und Würfel-Modals.
- `f.highfive [member]`: Gibt jemandem ein High Five.
- `f.[howaustic|howautistic] [user]`: Misst, wie autistisch jemand ist.
- `f.howgay [user]`: Misst, wie schwul jemand ist.
- `f.hug [member]`: Umarms jemanden.
- `f.iq [member]`: Misst den IQ von jemandem.
- `f.joke `: Erzählt einen zufälligen Witz.
- `f.kiss [member]`: Küsst jemanden.
- `f.laugh [member]`: Lacht.
- `f.lick [member]`: Leckt jemanden ab.
- `f.love [user] [user2]`: Misst die Liebe zwischen zwei Nutzern.
- `f.meme `: Holt ein zufälliges Meme von Reddit.
- `f.mock [message]`: Macht sich über eine Nachricht lustig.
- `f.pat [member]`: Tätschelt jemanden.
- `f.poke [member]`: Stupst jemanden an.
- `f.punch [member]`: Schlägt jemanden.
- `f.quote [link]`: Verwandelt eine beantwortete Nachricht in eine elegante Zitatkarte.
- `f.[rage|ragebait|rb] [member] [amount=5]`: Gibt einem Nutzer Ragebait-Punkte.
- `f.[roll|dice] [sides=6]`: Würfelt.
- `f.rps [choice]`: Spielt Schere-Stein-Papier.
- `f.say [target] [message]`: Lässt den Bot etwas sagen.
- `f.slap [member] [reason]`: Ohrfeigt jemanden.
- `f.tickle [member]`: Kitzelt jemanden.
- `f.trivia `: Stellt eine Quizfrage.
- `f.wave [member]`: Winkt jemandem.
- `f.yeet [member]`: Wirft jemanden.

**🎉 Allgemeine Tools 🎉**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[giveaway|gway|cekilis] `: Startet und verwaltet Gewinnspiele.
- `f.[giveawaypanel|cekilispanel] `: Öffnet das Panel zum Starten eines Gewinnspiels.


**⭐ Wachstum & Wirtschaft ⭐**
**Invite leaderboard and invite achievement role rewards.**
- `f.invite `: Zeigt die Einladungs-Bestenliste und deine Einladungszahl.

**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.joingate `: Prüft neue Mitglieder beim Beitritt: Kontoalter, Avatar, Namensmuster und Beitritts-Spikes.

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[language|dil] `: Öffnet das Sprach-Panel (nur für dich sichtbar).

**⭐ Wachstum & Wirtschaft ⭐**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[carpanpanel|multiplierpanel|carpan_panel] `: Öffnet das Panel zum Entfernen des XP-Multiplikators (Select statt Rolle tippen).
- `f.leaderboard `: Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- `f.level `: Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- `f.rank [member]`: Zeigt die Level-Karte eines Mitglieds.



**🔨 Moderation 🔨**
**Server moderation commands. Every action is logged to the database.**
- `f.ban [user] [reason]`: Bannt ein Mitglied dauerhaft vom Server
- `f.clearwarn <warn_id>`: Legacy-Prefix-Alias für `/kayit uyari-sil` (gleiche Funktion).
- `f.create_channel <channel_name>`: Legacy-Prefix-Alias für `/kanal olustur` (gleiche Funktion).
- `f.delete_channel <channel>`: Legacy-Prefix-Alias für `/kanal sil` (gleiche Funktion).
- `f.kanal `: Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- `f.kayit `: Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- `f.kick [user] [reason]`: Wirft ein Mitglied vom Server
- `f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]`: Legacy-Prefix-Alias für `/kayit liste` (gleiche Funktion).
- `f.[modpanel|mod_panel] `: Öffnet das Moderator-Steuerungspanel mit Schaltflächen
- `f.nuke [channel]`: Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
- `f.purge [amount]`: Löscht massenhaft die angegebene Anzahl von Nachrichten aus dem Kanal
- `f.ses `: Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
- `f.[slowmode|yavasmod|slow] [seconds=0] [channel]`: Stellt die Slowmode-Verzögerung des Kanals ein
- `f.softban [user] [days=7] [reason]`: Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
- `f.timeout [user] [minutes] [reason]`: Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- `f.unban <user_id> [reason]`: Hebt die Sperre eines gebannten Benutzers auf
- `f.untimeout [user] [reason]`: Hebt die Auszeit eines Mitglieds auf
- `f.vdeafen <user> [reason]`: Legacy-Prefix-Alias für `/ses deafen` (gleiche Funktion).
- `f.vdisconnect <user> [reason]`: Legacy-Prefix-Alias für `/ses disconnect` (gleiche Funktion).
- `f.vmove <user> <channel> [reason]`: Legacy-Prefix-Alias für `/ses move` (gleiche Funktion).
- `f.vmute <user> [reason]`: Legacy-Prefix-Alias für `/ses mute` (gleiche Funktion).
- `f.vundeafen <user> [reason]`: Legacy-Prefix-Alias für `/ses undeafen` (gleiche Funktion).
- `f.vunmute <user> [reason]`: Legacy-Prefix-Alias für `/ses unmute` (gleiche Funktion).
- `f.warn <user> [reason]`: Verwarnt ein Mitglied und zeichnet es in der Datenbank auf
- `f.[warns|warnlist] [user]`: Legacy-Prefix-Alias für `/kayit uyarilar` (gleiche Funktion).


**🔞 Spaß & Tools 🔞**
*Keine Kategorie-Beschreibung angegeben.*
- `f.nsfw `: Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück


**🧭 Allgemeine Tools 🧭**
**Button help tour (f.tur / /tur).**
- `f.panel `: Zeigt die Web-Panel-(Dashboard-)Adresse.
- `f.[tur|yardim-panel|rehber|baslangic] `: Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.


**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[botban|banbot] [target]`: Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- `f.[botunban|unbanbot] [target]`: Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[ecoban|economyban] [target]`: Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- `f.[ecounban|economyunban] [target]`: Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- `f.[givemoney|ecogive|mint] [target] [amount]`: Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- `f.owner `: Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- `f.sync `: Synchronisiert die Slash-Befehle mit diesem Server.
- `f.[takemoney|ecotake] [target] [amount]`: Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).

**🛡️ Berechtigungen 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[category-permissions|kategori-izinleri] `: Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- `f.[command-disable|komut-kapat] <komut_adi>`: Deaktiviert einen Befehl serverweit. (prefix)
- `f.[command-enable|komut-ac] <komut_adi>`: Aktiviert einen deaktivierten Befehl serverweit wieder. (prefix)
- `f.[panel-permission|panel-yetki] `: Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- `f.[yetki|permission] `: Verwaltet Befehls- und Panel-Berechtigungen.

**📊 Allgemeine Tools 📊**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[poll|anket] [text]`: Abstimmung per Schaltfläche: Frage | Option1 | Option2 (optionale Dauer davor).

**🎙️ Private Voice-Räume 🎙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[room-setup|oda|oda-kurulum] `: Richtet das System für private Sprachräume ein.

**🏅 Wachstum & Wirtschaft 🏅**
*Keine Kategorie-Beschreibung angegeben.*
- `f.rep [member]`: Reputation: give +rep to helpful members.


**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[sync_roles|rol_senkronize|rolesync] `: Synchronisiert die Benutzerrollen mit der Datenbank (Legacy-Prefix-Weg).


**🛡️ Moderation 🛡️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.restore `: Erstellt gelöschte Rollen, Kategorien und Kanäle aus dem Snapshot neu (nur Serverinhaber).
- `f.snapshot `: Speichert ein Wiederherstellungsbild der Serverstruktur (nur Serverinhaber).

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.log `: Öffnet das Log-System-Panel. Kanäle & Schalter gibt es auch im Web-Panel.

**⚙️ Verwaltung & Einstellungen ⚙️**
*Keine Kategorie-Beschreibung angegeben.*
- `f.setup `: Öffnet die Server-Einrichtung. Viele Einstellungen gibt es auch im Web-Panel.

**⭐ Allgemeine Tools ⭐**
*Keine Kategorie-Beschreibung angegeben.*
- `f.starboard `: Starboard settings (Manage Server).

**💡 Allgemeine Tools 💡**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[oneripanel|suggestpanel] `: Öffnet ein Panel, das ausstehende Vorschläge in einem Auswahlmenü auflistet und sie genehmigen, ablehnen oder prüfen lässt.
- `f.[suggest|oneri] [text]`: Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.

**🎫 Support & Kontakt 🎫**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[ticket|bilet] `: Öffnet das Panel zur Einrichtung von Support-Tickets.

**🔧 Allgemeine Tools 🔧**
*Keine Kategorie-Beschreibung angegeben.*
- `f.[about|botinfo|stats] `: Zeigt Version, Latenz und Systemauslastungs-Informationen des Bots.
- `f.[avatar|pfp|profile picture] [member]`: Zeigt das Profilbild eines Benutzers.
- `f.banner [member]`: Zeigt das Profilbanner-Bild eines Benutzers.
- `f.owners `: Listet die Bot-Besitzer auf.
- `f.ping `: Misst die Antwortlatenz des Bots.
- `f.[userinfo|ui|whois] [member]`: Zeigt detaillierte Informationen zu einem Benutzer.


**🎧 Allgemeine Tools 🎧**
*Keine Kategorie-Beschreibung angegeben.*
- `f.voiceroles `: Sprachgebundene Rollen: ordne einem festen Sprachkanal eine Rolle zu; Mitglieder erhalten sie im Kanal.

### Gruppenseiten
#### `f.akıs`
**🔀 AKIS 🔀**
Logische Flows: Ereignis -> Bedingung -> Aktion-Automatisierungen. Template-Variablen für send_message-Text: {user} {user.id} {user.name} {server.name} (jedes Ereignis); {channel} (level_up, voice_join, voice_leave); {role} (nur die konfigurierte Grant-/Revoke-Rolle dieser Regel); {level} (nur level_up); {duration} (nur voice_leave, Minuten). Nicht angegebene Variablen werden leer gerendert; Nachrichten pingen nie @everyone/@here oder eine Rolle/einen Nutzer an. Phase-3: das message_created-Ereignis und die Bedingungen content_exact=, content_prefix=, content_contains=, content_word= (Bot-Besitzer-Schalter FLOW_CONTENT_TRIGGERS_ENABLED); Chaining per FLOW_CHAINING_ENABLED, Invoke per FLOW_INVOKE_ENABLED. actor_is=<Nutzer> wird nur für diesen Nutzer ausgelöst (max. 3 pro Regel). Boolesche Bedingungen (kanonisch): Gruppieren Sie Alternativen zwischen group=any und group=end und negieren Sie eine Bedingung mit not_<key>= (NOT-Beispiel: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hallo`); OR-Beispiel: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Akzeptierte Aliase: any_of=<Bedingung>;<Bedingung> (Alias or=), !<key>=, lacks_role= (not_has_role= wird bevorzugt). min_level= (level_at_least) ist ein Crossing-Test, kein Zustandsprädikat: Es wird nur beim Erreichen der Schwelle ausgelöst (9->10 für min_level=10), nicht wann immer die Stufe schon erreicht oder überschritten ist. Burst/Sprachzeit: msg_burst=<Anzahl>[/<Zeitfenster>], z. B. msg_burst=20/3m (Standard count=20 window=180s; braucht FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<Minuten> (nur voice_leave; braucht FLOW_VOICE_TIME_CONDITIONS_ENABLED).
- Basissignatur der Gruppe: ```json
f.[akıs|akis|akış|flow|flows] [rest]```
- Verfügbare Unterbefehle: `akıs disable` - Deaktiviert eine Flow-Regel (bleibt erhalten, wird nie ausgelöst).
`akıs ekle` - Entwurf erstellen: f.akıs ekle <name> | on=... | action=...
`akıs enable` - Aktiviert eine getestete Regel (Momentaufnahme-Obergrenze + Graph-Prüfung).
`akıs invoke` - Per-guild invoke_command grants: grant / list / revoke.
`akıs istatistik` - Zeigt Zähler pro Regel: f.akıs istatistik [Regel].
`akıs liste` - Listet die Flow-Regeln dieses Servers.
`akıs sil` - Löscht eine Flow-Regel mit Namen.
`akıs son` - Zeigt aktuelle Flow-Läufe: f.akıs son [N] [Regel].
`akıs templates` - List the preset templates usable via ``ekle ... from=...``.
`akıs test` - Führt einen Trockenlauf mit synthetischem Ereignis aus (keine Discord-Änderung).

- Kurzform-Aliase: `akis` `akış` `flow` `flows`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.analytics`
**📊 ANALYTICS 📊**
Show the busiest channels. Usage: `{prefix}analytics`
- Basissignatur der Gruppe: ```json
f.analytics ```
- Verfügbare Unterbefehle: `analytics activity` - Show the activity-role configuration.
`analytics activity-clear` - Clear the activity-role configuration.
`analytics activity-disable` - Turn activity roles off.
`analytics activity-enable` - Turn activity roles on.
`analytics activity-set-active` - Set the active-member role and window.
`analytics activity-set-inactive` - Set the inactive-member role and window.
`analytics activity-sync` - Reconcile activity roles now.
`analytics channels` - Show the busiest channels by message count.
`analytics member` - Show one member's level, balance and channel split.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.anti-nuke`
**🛡️ ANTI-NUKE 🛡️**
Anti-Nuke-Paniksperre: Auto-Sperre bei Aktions-Bursts, Status, Schwellen.
- Basissignatur der Gruppe: ```json
f.anti-nuke ```
- Verfügbare Unterbefehle: `anti-nuke disable` - Schaltet die automatische Anti-Nuke-Sperre aus.
`anti-nuke enable` - Schaltet die automatische Anti-Nuke-Sperre ein.
`anti-nuke mode` - Wählt, was eine Panik-Sperre tut (Aktionen stoppen oder Administrator entziehen).
`anti-nuke status` - Zeigt die Anti-Nuke-Paniksperren-Einstellungen für diesen Server.
`anti-nuke thresholds` - Stellt Erkennungsfenster und Schwellenwerte pro Aktion ein.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.automod`
**🛡️ AUTOMOD 🛡️**
Verwaltet die Auto-Moderations-Filter.
- Basissignatur der Gruppe: ```json
f.automod ```
- Verfügbare Unterbefehle: `automod anticaps` - Schaltet den Großschreibungs-Filter ein oder aus.
`automod antiduplicate` - Schaltet den Duplikat-Filter ein oder aus.
`automod antilink` - Schaltet den Anti-Link-Filter ein oder aus.
`automod antimention` - Schaltet den Filter für das Erwähnungslimit ein oder aus.
`automod antiprofanity` - Schaltet den Schimpfwort-Filter ein oder aus.
`automod antispam` - Schaltet den Anti-Spam-Filter ein oder aus.
`automod antizalgo` - Schaltet den Zalgo-Filter (verunstaltete Zeichen) ein oder aus.
`automod exemptchannel` - Exempts (or un-exempts) a channel from one filter.
`automod exemptrole` - Exempts (or un-exempts) a role from one filter.
`automod ladder` - Zeigt die AutoMod-Strafleitertabelle.
`automod punishment` - Setzt oder zeigt die Strafe eines AutoMod-Filters.
`automod whitelist` - Verwaltet die Link-Whitelist.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ban`
**🔨 BAN 🔨**
Bannt ein Mitglied dauerhaft vom Server
- Basissignatur der Gruppe: ```json
f.ban [user] [reason]```
- Verfügbare Unterbefehle: `ban ban` - Bannt ein Mitglied dauerhaft vom Server
`ban softban` - Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
`ban unban` - Hebt die Sperre eines gebannten Benutzers auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.category-permissions`
**🛡️ CATEGORY-PERMISSIONS 🛡️**
Synchronisiert die Berechtigungs-Überschreibungen einer Kategorie mit ihren Kanälen / legt die Sichtbarkeit einer Rolle fest.
- Basissignatur der Gruppe: ```json
f.[category-permissions|kategori-izinleri] ```
- Verfügbare Unterbefehle: `category-permissions set-role` - Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
`category-permissions sync` - Kopiert die Berechtigungsüberschreibungen einer Kategorie in die Kategorie und alle Kanäle darunter.

- Kurzform-Aliase: `kategori-izinleri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db`
**⚙️ DB ⚙️**
Zeigt die Datenbank- & Dashboard-Log-Schalter.
- Basissignatur der Gruppe: ```json
f.db ```
- Verfügbare Unterbefehle: `db app` - Datenbank-Schalter für Bewerbungs-Logs (Unterbefehle: accept/create/reject).
`db invite` - Datenbank-Schalter für Einladungs-Logs (Unterbefehle: create/use).
`db mod` - Datenbank-Schalter für Moderatoren-Logs (Unterbefehle: channel/msg/role).
`db role` - Datenbank-Schalter für Rollen-Logs (Unterbefehle: add/remove).
`db server` - Datenbank-Schalter für Server-Logs (Unterbefehle: emoji/perm/role/update).
`db text` - Datenbank-Schalter für Nachrichten-Logs (Unterbefehle: delete/edit).
`db ticket` - Datenbank-Schalter für Ticket-Logs (Unterbefehle: close/create).
`db voice` - Datenbank-Schalter für Voice-Logs (Unterbefehle: join/stream/switch).
`db warn` - Datenbank-Schalter für Verwarnungs-Logs (Unterbefehle: add/remove).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.earn`
**💰 EARN 💰**
Befehle, um mit kleinen Aufgaben und Sammeln Münzen zu verdienen.
- Basissignatur der Gruppe: ```json
f.earn ```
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
f.farm ```
- Verfügbare Unterbefehle: `farm harvest` - Erntet reife Pflanzen.
`farm plant` - Pflanzt Samen auf deiner Farm.
`farm status` - Zeigt den Status deiner Farm.
`farm water` - Bewässert deine Farm.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.form`
**📝 FORM 📝**
Öffnet das Einrichtungs-Panel für das Formular-System.
- Basissignatur der Gruppe: ```json
f.[form|basvuru|app] ```
- Verfügbare Unterbefehle: `form mesaj` - Veröffentlicht das Formular in diesem Kanal, damit Nutzer es ausfüllen können
`form olustur` - Erstellt ein neues benutzerdefiniertes Formular (Protokoll-, Rollenbewerbungs- oder Beichtformular).
`form sablon` - Installs the ready-made appeal form (case number, reason, evidence questions).
`form sil` - Löscht ein Formular und seine Fragen aus der Datenbank

- Kurzform-Aliase: `basvuru` `app`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.forum`
**⚙️ FORUM ⚙️**
Erstellt und verwaltet Forumskanäle
- Basissignatur der Gruppe: ```json
f.forum ```
- Verfügbare Unterbefehle: `forum create` - Erstellt einen neuen Forum-Kanal.
`forum delete` - Löscht einen Forum-Kanal.
`forum post` - Öffnet einen neuen Beitrag in einem Forum-Kanal.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.gamble`
**💰 GAMBLE 💰**
Spielt Kopf oder Zahl mit einem Einsatz.
- Basissignatur der Gruppe: ```json
f.gamble ```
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
f.[giveaway|gway|cekilis] ```
- Verfügbare Unterbefehle: `giveaway edit` - Edits an active giveaway before it ends.
`giveaway end` - Ends an active giveaway early.
`giveaway list` - Listet die aktiven Gewinnspiele auf diesem Server auf.
`giveaway reroll` - Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
`giveaway start` - Startet ein Gewinnspiel im aktuellen Kanal.

- Kurzform-Aliase: `gway` `cekilis`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.inventory`
**💰 INVENTORY 💰**
Zeigt dein Inventar.
- Basissignatur der Gruppe: ```json
f.[inventory|inv] [kullanici]```
- Verfügbare Unterbefehle: `inventory use` - Verwendet einen nutzbaren Gegenstand aus dem Inventar.

- Kurzform-Aliase: `inv`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.invite`
**⭐ INVITE ⭐**
Zeigt die Einladungs-Bestenliste und deine Einladungszahl.
- Basissignatur der Gruppe: ```json
f.invite ```
- Verfügbare Unterbefehle: `invite count` - Zeigt, wie viele gezählte Einladungen ein Mitglied hat.
`invite leaderboard` - Zeigt, wer die meisten Mitglieder eingeladen hat.
`invite reward_add` - Definiert eine Erfolgs-Rollenbelohnung bei einer Einladungsschwelle.
`invite reward_list` - Listet die Einladungs-Erfolgs-Rollenbelohnungen auf.
`invite reward_remove` - Entfernt eine Einladungs-Erfolgs-Rollenbelohnung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.joingate`
**🛡️ JOINGATE 🛡️**
Prüft neue Mitglieder beim Beitritt: Kontoalter, Avatar, Namensmuster und Beitritts-Spikes.
- Basissignatur der Gruppe: ```json
f.joingate ```
- Verfügbare Unterbefehle: `joingate action` - Wählt, ob blockierte Beitritte festgehalten oder gekickt werden.
`joingate age` - Legt das Mindest-Kontoalter für Beitritte fest.
`joingate avatar` - Schaltet den Standard-Avatar-Filter ein oder aus.
`joingate disable` - Schaltet das Beitritts-Gate für diesen Server aus.
`joingate enable` - Schaltet das Beitritts-Gate für diesen Server ein.
`joingate holdrole` - Legt die Quarantäne-Rolle für festgehaltene Mitglieder fest.
`joingate holds` - Listet die derzeit durch das Beitritts-Gate festgehaltenen Mitglieder.
`joingate pattern` - Fügt blockierte Namensmuster hinzu, entfernt sie oder zeigt sie an.
`joingate release` - Gibt ein festgehaltenes Mitglied aus dem Beitritts-Gate frei.
`joingate spike` - Schaltet den Beitritts-Spike-Schutz ein oder aus und stellt ihn ein.
`joingate status` - Zeigt die aktuellen Beitritts-Gate-Einstellungen.
`joingate verify` - Neue Mitglieder müssen einen Button im Tor-Kanal drücken.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.kanal`
**🔨 KANAL 🔨**
Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- Basissignatur der Gruppe: ```json
f.kanal ```
- Verfügbare Unterbefehle: `kanal nuke` - Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
`kanal olustur` - Erstellt einen neuen Textkanal auf dem Server
`kanal sil` - Löscht den angegebenen Textkanal dauerhaft
`kanal slowmode` - Stellt die Slowmode-Verzögerung des Kanals ein

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.kayit`
**🔨 KAYIT 🔨**
Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- Basissignatur der Gruppe: ```json
f.kayit ```
- Verfügbare Unterbefehle: `kayit liste` - Listet den Verlauf der Moderationsaktionen des Servers.
`kayit uyari-sil` - Löscht einen einzelnen Verwarnungseintrag aus dem System
`kayit uyarilar` - Listet die Verwarnungen eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- Basissignatur der Gruppe: ```json
f.leaderboard ```
- Verfügbare Unterbefehle: `leaderboard voice` - Zeigt die Sprachzeit-Bestenliste.
`leaderboard xp` - Zeigt die XP-Bestenliste.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.level`
**⭐ LEVEL ⭐**
Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- Basissignatur der Gruppe: ```json
f.level ```
- Verfügbare Unterbefehle: `level add` - Fügt einem Mitglied manuell XP hinzu.
`level channel_remove` - Schaltet Level-up-Ankündigungen ab.
`level channel_set` - Legt den Kanal für Level-up-Ankündigungen fest.
`level ignore_add` - Nimmt einen Kanal vom XP-Gewinn aus.
`level ignore_remove` - Hebt die XP-Ausnahme eines Kanals auf.
`level multiplier_add` - Fügt einer Rolle einen XP-Multiplikator hinzu.
`level multiplier_list` - Listet die definierten XP-Multiplikatoren.
`level multiplier_remove` - Entfernt den XP-Multiplikator einer Rolle.
`level rank_bg` - Erstellt einen temporären Link, um den Hintergrund deiner Rang-Karte auf der Website zu ändern.
`level rank_color` - Ändert die Themenfarbe deiner Rang-Karte.
`level remove` - Entfernt manuell XP von einem Mitglied.
`level reward_add` - Definiert eine Rollenbelohnung für ein Level.
`level reward_list` - Listet die definierten Level-Rollenbelohnungen.
`level reward_remove` - Entfernt die Rollenbelohnung eines Levels.
`level xp_rate_set` - Legt den XP-Bereich pro Nachricht für den Server fest.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log`
**⚙️ LOG ⚙️**
Öffnet das Log-System-Panel. Kanäle & Schalter gibt es auch im Web-Panel.
- Basissignatur der Gruppe: ```json
f.log ```
- Verfügbare Unterbefehle: `log app` - Schalter für Bewerbungs-Logs (Unterbefehle: accept/create/reject).
`log invite` - Schalter für Einladungs-Logs (Unterbefehle: create/use).
`log mod` - Schalter für Moderatoren-Logs (Unterbefehle: channel/msg/role).
`log oda` - Schalter für Raum-Logs (Unterbefehle: create/delete/update).
`log role` - Schalter für Rollen-Logs (Unterbefehle: add/remove).
`log server` - Schalter für Server-Logs (Unterbefehle: emoji/perm/role/update).
`log set` - Legt den Kanal für einen Log-Typ fest (Typen: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
`log text` - Schalter für Nachrichten-Logs (Unterbefehle: delete/edit).
`log ticket` - Schalter für Ticket-Logs (Unterbefehle: close/create).
`log voice` - Schalter für Voice-Logs (Unterbefehle: camera/join/stream/switch).
`log warn` - Schalter für Verwarnungs-Logs (Unterbefehle: add/remove).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.market`
**💰 MARKET 💰**
Listet die Gegenstände im Wirtschafts-Shop auf.
- Basissignatur der Gruppe: ```json
f.[market|shop|store] ```
- Verfügbare Unterbefehle: `market buy` - Kauft einen Gegenstand im Shop.
`market sell` - Verkauft einen Gegenstand aus deinem Inventar.

- Kurzform-Aliase: `shop` `store`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.nsfw`
**🔞 NSFW 🔞**
Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Basissignatur der Gruppe: ```json
f.nsfw ```
- Verfügbare Unterbefehle: `nsfw bdsm` - Fordert die Kategorie BDSM an (gibt eine scherzhafte Antwort zurück)
`nsfw feet` - Fordert die Kategorie Füße an (gibt eine scherzhafte Antwort zurück)
`nsfw hentai` - Fordert die Kategorie Hentai an (gibt eine scherzhafte Antwort zurück)
`nsfw rule34` - Sucht nach rule34 (gibt eine scherzhafte Antwort zurück)

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.owner`
**⚙️ OWNER ⚙️**
Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- Basissignatur der Gruppe: ```json
f.owner ```
- Verfügbare Unterbefehle: `owner ban` - Bant oder entbannt einen Nutzer im Economy- oder Bot-System.
`owner eco-give` - Fügt einem Benutzer Wirtschafts-Guthaben hinzu.
`owner eco-take` - Entfernt Wirtschafts-Guthaben von einem Benutzer.
`owner intent-summary` - Zeigt die häufigsten verpassten Absichten aus Phase 0 (nur Eigentümer).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ozelkomut`
**⌨️ OZELKOMUT ⌨️**
Definiert statische Antwort-Auslöser (nur Präfix, niemals Slash-Befehle); verwalte sie mit ekle, sil und liste. Variablen: {user} (Mitgliedserwähnung), {username} (Anzeigename), {server} (Servername), {channel} (Kanalerwähnung), {args} (was nach dem Auslöser getippt wird). Unbekannte Platzhalter bleiben wörtlich.
- Basissignatur der Gruppe: ```json
f.ozelkomut ```
- Verfügbare Unterbefehle: `ozelkomut ekle` - Definiert eine statische Antwort für ein Präfix-Auslösewort.
`ozelkomut liste` - Listet die auf diesem Server definierten statischen Antwort-Auslöser.
`ozelkomut sil` - Löscht einen statischen Antwort-Auslöser von diesem Server.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- Basissignatur der Gruppe: ```json
f.[panel-permission|panel-yetki] ```
- Verfügbare Unterbefehle: `panel-permission add` - Englischer Prefix-Alias für `/yetki panel-ekle`; altes `f.panel-yetki ekle` bleibt.
`panel-permission list` - Englischer Prefix-Alias für `/yetki panel-liste`; altes `f.panel-yetki listele` bleibt.
`panel-permission remove` - Englischer Prefix-Alias für `/yetki panel-sil`; altes `f.panel-yetki sil` bleibt.

- Kurzform-Aliase: `panel-yetki`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.perk`
**💰 PERK 💰**
Verwaltet deine gekauften Wirtschafts-Vorteile.
- Basissignatur der Gruppe: ```json
f.perk ```
- Verfügbare Unterbefehle: `perk color` - Ändert die Farbe deiner obersten Rolle.
`perk title` - Passt deinen Kontotitel an.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.poll`
**📊 POLL 📊**
Abstimmung per Schaltfläche: Frage | Option1 | Option2 (optionale Dauer davor).
- Basissignatur der Gruppe: ```json
f.[poll|anket] [text]```
- Verfügbare Unterbefehle: `poll end` - Beendet oder bricht eine aktive Umfrage frühzeitig ab (Ersteller oder Moderatoren).
`poll list` - Listet die aktiven Umfragen auf diesem Server.

- Kurzform-Aliase: `anket`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.rage`
**🎮 RAGE 🎮**
Gibt einem Nutzer Ragebait-Punkte.
- Basissignatur der Gruppe: ```json
f.[rage|ragebait|rb] [member] [amount=5]```
- Verfügbare Unterbefehle: `rage add` - Fügt einem Nutzer Ragebait-Punkte hinzu.
`rage list` - Listet die konfigurierten Elemente auf.
`rage remove` - Entfernt Ragebait-Punkte von einem Nutzer.
`rage set` - Setzt die Ragepunkte eines Mitglieds auf den angegebenen Wert.

- Kurzform-Aliase: `ragebait` `rb`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.rep`
**🏅 REP 🏅**
Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`
- Basissignatur der Gruppe: ```json
f.rep [member]```
- Verfügbare Unterbefehle: `rep count` - Show a member's rep total.
`rep leaderboard` - Show the rep leaderboard.
`rep reward_add` - Set a rep threshold role reward (Manage Server).
`rep reward_list` - List rep threshold role rewards (Manage Server).
`rep reward_remove` - Remove a rep threshold role reward (Manage Server).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ses`
**🔨 SES 🔨**
Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
- Basissignatur der Gruppe: ```json
f.ses ```
- Verfügbare Unterbefehle: `ses deafen` - Stellt ein Mitglied in einem Sprachkanal taub
`ses disconnect` - Trennt ein Mitglied von seinem Sprachkanal
`ses move` - Verschiebt ein Mitglied in einen anderen Sprachkanal
`ses mute` - Stellt ein Mitglied in einem Sprachkanal stumm
`ses undeafen` - Hebt die Taubstellung eines Mitglieds im Sprachkanal auf
`ses unmute` - Hebt die Stummschaltung eines Mitglieds im Sprachkanal auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.setup`
**⚙️ SETUP ⚙️**
Öffnet die Server-Einrichtung. Viele Einstellungen gibt es auch im Web-Panel.
- Basissignatur der Gruppe: ```json
f.setup ```
- Verfügbare Unterbefehle: `setup sync-roles` - Synchronisiert die Mitgliederrollen mit der Datenbank.
`setup welcome-card` - Lädt den Hintergrund der Willkommens-/Abschiedskarte mit einem Einmal-Token aus dem Webpanel hoch.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.social`
**💰 SOCIAL 💰**
Soziale Wirtschafts-Befehle: Raub und Heirat.
- Basissignatur der Gruppe: ```json
f.social ```
- Verfügbare Unterbefehle: `social divorce` - Beendet deine Ehe.
`social marry` - Macht einem Mitglied einen Heiratsantrag.
`social rob` - Versucht, ein anderes Mitglied auszurauben.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.starboard`
**⭐ STARBOARD ⭐**
Show the starboard settings. Usage: `{prefix}starboard`
- Basissignatur der Gruppe: ```json
f.starboard ```
- Verfügbare Unterbefehle: `starboard channel` - Set the starboard channel.
`starboard disable` - Disable the starboard.
`starboard threshold` - Set the ⭐ threshold.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.suggest`
**💡 SUGGEST 💡**
Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.
- Basissignatur der Gruppe: ```json
f.[suggest|oneri] [text]```
- Verfügbare Unterbefehle: `suggest approve` - Genehmigt einen Vorschlag.
`suggest channel` - Legt den Kanal für Vorschläge des Servers fest.
`suggest consider` - Nimmt einen Vorschlag zur Prüfung an.
`suggest deny` - Lehnt einen Vorschlag ab.
`suggest logchannel` - Legt den Protokollkanal für Vorschlagsentscheidungen fest
`suggest send` - Reicht einen neuen Vorschlag auf dem Server ein.

- Kurzform-Aliase: `oneri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.ticket`
**🎫 TICKET 🎫**
Öffnet das Panel zur Einrichtung von Support-Tickets.
- Basissignatur der Gruppe: ```json
f.[ticket|bilet] ```
- Verfügbare Unterbefehle: `ticket add` - Fügt ein Mitglied zum Ticket hinzu.
`ticket autoclose` - Sets inactivity auto-close for open tickets (0 hours disables).
`ticket history` - Lists the most recently closed tickets from the archive.
`ticket preform` - Binds a forms-engine form as the ticket opening questions.
`ticket rating` - Enables or disables the closing satisfaction rating DM.
`ticket reminder` - Sets the stale-ticket reminder threshold in hours (0 disables).
`ticket remove` - Entfernt ein Mitglied aus dem Ticket.
`ticket setup` - Sendet das Support-Panel (die Nachricht mit der Schaltfläche „Ticket öffnen“) in diesen Kanal

- Kurzform-Aliase: `bilet`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- Basissignatur der Gruppe: ```json
f.timeout [user] [minutes] [reason]```
- Verfügbare Unterbefehle: `timeout timeout` - Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
`timeout untimeout` - Hebt die Auszeit eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.voiceroles`
**🎧 VOICEROLES 🎧**
Sprachgebundene Rollen: ordne einem festen Sprachkanal eine Rolle zu; Mitglieder erhalten sie im Kanal.
- Basissignatur der Gruppe: ```json
f.voiceroles ```
- Verfügbare Unterbefehle: `voiceroles add` - Ordnet einen Sprachkanal einer Rolle zu, die beim Beitreten vergeben wird.
`voiceroles disable` - Deaktiviert Sprachrollen für diesen Server.
`voiceroles enable` - Aktiviert Sprachrollen für diesen Server.
`voiceroles remove` - Entfernt eine Kanal-zu-Rolle-Zuordnung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.wallet`
**💰 WALLET 💰**
Zeigt dein Brieftaschen- und Bankguthaben.
- Basissignatur der Gruppe: ```json
f.[wallet|balance|bal] [kullanici]```
- Verfügbare Unterbefehle: `wallet cooldowns` - Zeigt deine Wirtschaft-Abklingzeiten.
`wallet deposit` - Zahlt Geld von deiner Brieftasche auf dein Bankkonto ein.
`wallet leaderboard` - Listet die reichsten Mitglieder des Servers auf.
`wallet profile` - Zeigt dein Wirtschaftsprofil.
`wallet withdraw` - Hebt Geld von deinem Bankkonto in deine Brieftasche ab.

- Kurzform-Aliase: `balance` `bal`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.yetki`
**🛡️ YETKI 🛡️**
Verwaltet Befehls- und Panel-Berechtigungen.
- Basissignatur der Gruppe: ```json
f.[yetki|permission] ```
- Verfügbare Unterbefehle: `yetki komut-ac` - Aktiviert einen deaktivierten Befehl serverweit wieder.
`yetki komut-kapat` - Deaktiviert einen Befehl serverweit.
`yetki liste` - Listet die benutzerdefinierten Berechtigungen des Servers für Befehle auf.
`yetki panel-ekle` - Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel (keine Bot-Befehlsberechtigung; dafür Rolle hinzufügen).
`yetki panel-liste` - Listet Personen und Rollen mit Zugriff aufs Webpanel auf.
`yetki panel-sil` - Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.
`yetki rol-ekle` - Gewährt einer Rolle die Berechtigung, Bot-Befehle zu verwenden (kein Webpanel-Zugriff; dafür Panel hinzufügen).
`yetki rol-kaldir` - Entzieht einer Rolle die Berechtigung für einen Befehl.

- Kurzform-Aliase: `permission`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*


## 2. Tour: Schritt für Schritt

### Willkommensnachricht für ein neues Mitglied
**🎉 Willkommen auf Example Community, alex!**
Ich bin **Kumiho** 🤖 Ich bin da, um dir zu helfen, die Community zu verwalten, Spaß zu haben und aufzusteigen.

👇 **Wähle eine Kategorie** — ich zeige dir die Befehle für dich. Dann kannst du dir mit dem Button **Beispiel ausprobieren** ein sicheres Beispiel ansehen.

🔒 Keine Sorge: Nur **du** siehst die Antworten, wenn du die Buttons drückst; nichts wird in den Kanal geschrieben.

Tipp: Jeder Befehl funktioniert auf drei Arten — `f.tur`, `/tur` oder `@Kumiho tur`; wähle, was dir passt.

**Erste Schritte:** Öffne diese Tour jederzeit erneut mit `/tur`, sieh dir alle Befehle mit `f.help` an und wechsle die Sprache des Bots mit `/language`. Mit der Einladungs-Schaltfläche kannst du Kumiho auch zu einem anderen Server hinzufügen.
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
- 🌐 Web-Panel öffnen (https://admin-foxy.duckdns.org)
### Kategorieschritt: 🔧
**🔧 Allgemeines Befehle🔧**
Sichere Informationen zum Status des Bots und zu deinem eigenen Profil.
- `/ping`: Antwortlatenz des Bots — harmlos, probiere es gleich aus.
- `/about`: Version und Status des Bots.
- `/avatar`: Sieh dir deinen eigenen Avatar vergrößert an.
- `/userinfo`: Dein Beitrittsdatum und deine Rollen.
- `/owners`: Wer sind die Bot-Besitzer?
- `/oda-kurulum`: Admins richten private Sprachräume mit diesem Befehl ein; danach tritt jedes Mitglied dem Sprachkanal zum Erstellen eines Raums bei und erhält einen persönlichen Raum mit einem nur für den Besitzer nutzbaren Bedienfeld.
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
- `/giveaway`: Administratoren starten Gewinnspiele mit diesem Befehl; alle anderen nehmen teil, indem sie mit 🎉 auf die Gewinnspielnachricht reagieren. Ein Administrator kann einer Event-Rolle das Starten von Gewinnspielen mit `f.permission add giveaway <role>` erlauben (eine Befehlsberechtigung, getrennt von der Webpanel-Berechtigung `panel-permission`).
*Du kannst dir mit Beispiel ausprobieren ein sicheres Beispiel ansehen • Kumiho Tour*
**Steuerung:**
- ▶️ Beispiel ausprobieren
- ➡️ Weiter
- ↩️ Kategorien
### Demo-Schritt zum Ausprobieren: 🎮
**▶️ Beispiel ausprobieren: 🎮 Spaß**
Du kannst so schreiben:
```
/8ball wird das Wetter morgen schön?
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
- `f.modpanel`: Moderationspanel mit Schaltflächen; letzte Aktionen über die Schaltfläche Verlauf ansehen (Berechtigung erforderlich).
- `f.kick`: Entferne ein Mitglied vom Server (Berechtigung erforderlich).
- `f.ban`: Banne ein Mitglied (Berechtigung erforderlich).
- `f.purge`: Nachrichten in Masse löschen (Berechtigung erforderlich).
- `f.warn`: Verwarnt ein Mitglied; eine falsche Verwarnung wird mit Rückgängig zurückgenommen (Berechtigung erforderlich).
- `f.modlogs`: Zeigt den Moderationsverlauf; nach Zeitraum (letzte 7/30 Tage oder alle) filtern (Berechtigung erforderlich).
- `f.flow`: Logische Flows: Admins automatisieren Ereignis -> Bedingung -> Aktion (Berechtigung „Server verwalten“ nötig).
- `f.automod`: Automatische Filter (Anti-Link, Anti-Spam, Profanität und Zalgo) samt Whitelist werden über ein Panel oder Unterbefehle ein- und ausgeschaltet (Berechtigung erforderlich).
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
### Tour-Abschluss
**🎉 Tour fertig!**
Die Tour endet hier vorerst. Tippe jetzt `/` und probiere die Befehle selbst aus; wenn du nicht weiterkommst, schau in `f.help`. Du kannst jederzeit über die Tour zu einer Kategorie zurückkehren.

Web-Panel, in dem du Servereinstellungen im Browser verwalten kannst: https://admin-foxy.duckdns.org
*Antworten sind nur für dich sichtbar • Kumiho Tour*
### Zweig mit nicht gemessener Latenz (Offline-Beispiel)
**▶️ Beispiel ausprobieren: 🔧 Allgemeines**
Du kannst so schreiben:
```
/ping
```
Dieses Beispiel zeigt dir nur die Latenz des Bots; an niemanden wird etwas gesendet.

⚪ Die Latenz konnte nicht gemessen werden: Der Bot ist möglicherweise offline oder noch nicht verbunden. Versuche es in wenigen Sekunden erneut; hilft das nicht, informiere den Serverbesitzer.
- 🏓 Bot-Latenz (live): `nicht gemessen`
- Status: ⚪ Nicht gemessen
*Diese Vorschau ist nur für dich sichtbar • Kumiho Tour*

## 3. Alle Befehle (Präfix + Slash)

Jeder Befehl wird genau so gezeigt wie auf seiner Hilfeseite: Name, Beschreibung, Syntax und ggf. Tastenkürzel. Eine Slash-Verwendungszeile wird ergänzt, wenn der Befehl auch als Slash-Befehl existiert.

#### `f.8ball`
**🎮 8ball 🎮**
Fragt die magische 8-Kugel.
- Syntaxformat: ```
f.8ball [question]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/8ball <soru>`
  - `soru`: Die Frage an die 8-Ball
- **Beispielergebnis (statische Fixture):**
  - **🎱 8-Ball**
  - - Die Kugel sagt: Ja.

#### `f.about`
**🔧 about 🔧**
Zeigt Version, Latenz und Systemauslastungs-Informationen des Bots.
- Syntaxformat: ```
f.[about|botinfo|stats] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `botinfo` `stats`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🤖 Kumiho**
  - - Versions- und Systeminfo angezeigt.

#### `f.akıs`
**🔀 AKIS 🔀**
Logische Flows: Ereignis -> Bedingung -> Aktion-Automatisierungen. Template-Variablen für send_message-Text: {user} {user.id} {user.name} {server.name} (jedes Ereignis); {channel} (level_up, voice_join, voice_leave); {role} (nur die konfigurierte Grant-/Revoke-Rolle dieser Regel); {level} (nur level_up); {duration} (nur voice_leave, Minuten). Nicht angegebene Variablen werden leer gerendert; Nachrichten pingen nie @everyone/@here oder eine Rolle/einen Nutzer an. Phase-3: das message_created-Ereignis und die Bedingungen content_exact=, content_prefix=, content_contains=, content_word= (Bot-Besitzer-Schalter FLOW_CONTENT_TRIGGERS_ENABLED); Chaining per FLOW_CHAINING_ENABLED, Invoke per FLOW_INVOKE_ENABLED. actor_is=<Nutzer> wird nur für diesen Nutzer ausgelöst (max. 3 pro Regel). Boolesche Bedingungen (kanonisch): Gruppieren Sie Alternativen zwischen group=any und group=end und negieren Sie eine Bedingung mit not_<key>= (NOT-Beispiel: `f.akıs ekle <name> | on=level_up | not_has_role=@Muted | action=send_message text=hallo`); OR-Beispiel: `f.akıs ekle <name> | on=level_up | group=any | min_level=10 | has_role=@VIP | group=end | action=grant_role role=@Role`. Akzeptierte Aliase: any_of=<Bedingung>;<Bedingung> (Alias or=), !<key>=, lacks_role= (not_has_role= wird bevorzugt). min_level= (level_at_least) ist ein Crossing-Test, kein Zustandsprädikat: Es wird nur beim Erreichen der Schwelle ausgelöst (9->10 für min_level=10), nicht wann immer die Stufe schon erreicht oder überschritten ist. Burst/Sprachzeit: msg_burst=<Anzahl>[/<Zeitfenster>], z. B. msg_burst=20/3m (Standard count=20 window=180s; braucht FLOW_BURST_CONDITIONS_ENABLED); voice_minutes_at_least=<Minuten> (nur voice_leave; braucht FLOW_VOICE_TIME_CONDITIONS_ENABLED).
- Basissignatur der Gruppe: ```json
f.[akıs|akis|akış|flow|flows] [rest]```
- Verfügbare Unterbefehle: `akıs disable` - Deaktiviert eine Flow-Regel (bleibt erhalten, wird nie ausgelöst).
`akıs ekle` - Entwurf erstellen: f.akıs ekle <name> | on=... | action=...
`akıs enable` - Aktiviert eine getestete Regel (Momentaufnahme-Obergrenze + Graph-Prüfung).
`akıs invoke` - Per-guild invoke_command grants: grant / list / revoke.
`akıs istatistik` - Zeigt Zähler pro Regel: f.akıs istatistik [Regel].
`akıs liste` - Listet die Flow-Regeln dieses Servers.
`akıs sil` - Löscht eine Flow-Regel mit Namen.
`akıs son` - Zeigt aktuelle Flow-Läufe: f.akıs son [N] [Regel].
`akıs templates` - List the preset templates usable via ``ekle ... from=...``.
`akıs test` - Führt einen Trockenlauf mit synthetischem Ereignis aus (keine Discord-Änderung).

- Kurzform-Aliase: `akis` `akış` `flow` `flows`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `akıs` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.akıs disable`
**🔀 akıs disable 🔀**
Deaktiviert eine Flow-Regel (bleibt erhalten, wird nie ausgelöst).
- Syntaxformat: ```
f.akıs [disable|kapat|pasif] [name]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `kapat` `pasif`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs ekle`
**🔀 akıs ekle 🔀**
Entwurf erstellen: f.akıs ekle <name> | on=... | action=...
- Syntaxformat: ```
f.akıs [ekle|add|create|kur] [rest]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `add` `create` `kur`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs enable`
**🔀 akıs enable 🔀**
Aktiviert eine getestete Regel (Momentaufnahme-Obergrenze + Graph-Prüfung).
- Syntaxformat: ```
f.akıs [enable|ac|etkinlestir] [rest]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ac` `etkinlestir`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs invoke`
**🔀 AKIS INVOKE 🔀**
Per-guild invoke_command grants: grant / list / revoke.
- Basissignatur der Gruppe: ```json
f.akıs invoke ```
- Verfügbare Unterbefehle: `akıs invoke grant` - Grant one registered invoke key for this guild (owner only).
`akıs invoke list` - List this guild's invoke_command grants.
`akıs invoke revoke` - Revoke one guild invoke grant (managers; narrows access only).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.akıs invoke grant`
**🔀 akıs invoke grant 🔀**
Grant one registered invoke key for this guild (owner only).
- Syntaxformat: ```
f.akıs invoke [grant|allow|ver] [rest]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `allow` `ver`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs invoke list`
**🔀 akıs invoke list 🔀**
List this guild's invoke_command grants.
- Syntaxformat: ```
f.akıs invoke [list|liste|ls] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `liste` `ls`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs invoke revoke`
**🔀 akıs invoke revoke 🔀**
Revoke one guild invoke grant (managers; narrows access only).
- Syntaxformat: ```
f.akıs invoke [revoke|remove|iptal] [rest]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `remove` `iptal`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs istatistik`
**🔀 akıs istatistik 🔀**
Zeigt Zähler pro Regel: f.akıs istatistik [Regel].
- Syntaxformat: ```
f.akıs [istatistik|stats|counters|sayac] [name]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `stats` `counters` `sayac`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs liste`
**🔀 akıs liste 🔀**
Listet die Flow-Regeln dieses Servers.
- Syntaxformat: ```
f.akıs [liste|list] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `list`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs sil`
**🔀 akıs sil 🔀**
Löscht eine Flow-Regel mit Namen.
- Syntaxformat: ```
f.akıs [sil|delete|remove] [name]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `delete` `remove`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs son`
**🔀 akıs son 🔀**
Zeigt aktuelle Flow-Läufe: f.akıs son [N] [Regel].
- Syntaxformat: ```
f.akıs [son|recent|executions|gecmis] [rest]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `recent` `executions` `gecmis`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs templates`
**🔀 akıs templates 🔀**
List the preset templates usable via ``ekle ... from=...``.
- Syntaxformat: ```
f.akıs [templates|template|preset|presets|hazir|sablon|şablon] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `template` `preset` `presets` `hazir` `sablon` `şablon`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.akıs test`
**🔀 akıs test 🔀**
Führt einen Trockenlauf mit synthetischem Ereignis aus (keine Discord-Änderung).
- Syntaxformat: ```
f.akıs [test|dryrun|deneme] [name]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `dryrun` `deneme`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.analytics`
**📊 ANALYTICS 📊**
Show the busiest channels. Usage: `{prefix}analytics`
- Basissignatur der Gruppe: ```json
f.analytics ```
- Verfügbare Unterbefehle: `analytics activity` - Show the activity-role configuration.
`analytics activity-clear` - Clear the activity-role configuration.
`analytics activity-disable` - Turn activity roles off.
`analytics activity-enable` - Turn activity roles on.
`analytics activity-set-active` - Set the active-member role and window.
`analytics activity-set-inactive` - Set the inactive-member role and window.
`analytics activity-sync` - Reconcile activity roles now.
`analytics channels` - Show the busiest channels by message count.
`analytics member` - Show one member's level, balance and channel split.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/analytics`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `analytics` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.analytics activity`
**📊 analytics activity 📊**
Usage: `{prefix}analytics activity`
- Syntaxformat: ```
f.analytics activity ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity`

#### `f.analytics activity-clear`
**📊 analytics activity-clear 📊**
Usage: `{prefix}analytics activity-clear`
- Syntaxformat: ```
f.analytics activity-clear ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity-clear`

#### `f.analytics activity-disable`
**📊 analytics activity-disable 📊**
Usage: `{prefix}analytics activity-disable`
- Syntaxformat: ```
f.analytics activity-disable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity-disable`

#### `f.analytics activity-enable`
**📊 analytics activity-enable 📊**
Usage: `{prefix}analytics activity-enable`
- Syntaxformat: ```
f.analytics activity-enable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity-enable`

#### `f.analytics activity-set-active`
**📊 analytics activity-set-active 📊**
Usage: `{prefix}analytics activity-set-active <@role> [days] [min]`
- Syntaxformat: ```
f.analytics activity-set-active <role> [days=30] [min_messages=1]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity-set-active <role> [days] [min_messages]` (leer → Panel/Verwendung öffnet sich)
  - `role`: …
  - `days`: …
  - `min_messages`: …

#### `f.analytics activity-set-inactive`
**📊 analytics activity-set-inactive 📊**
Usage: `{prefix}analytics activity-set-inactive <@role> [days]`
- Syntaxformat: ```
f.analytics activity-set-inactive <role> [days=30]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity-set-inactive <role> [days]` (leer → Panel/Verwendung öffnet sich)
  - `role`: …
  - `days`: …

#### `f.analytics activity-sync`
**📊 analytics activity-sync 📊**
Usage: `{prefix}analytics activity-sync`
- Syntaxformat: ```
f.analytics activity-sync ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics activity-sync`

#### `f.analytics channels`
**📊 analytics channels 📊**
Usage: `{prefix}analytics channels [limit]`
- Syntaxformat: ```
f.analytics channels [limit=10]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics channels [limit]` (leer → Panel/Verwendung öffnet sich)
  - `limit`: …

#### `f.analytics member`
**📊 analytics member 📊**
Usage: `{prefix}analytics member [@user]`
- Syntaxformat: ```
f.analytics member [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/analytics member [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: …

#### `f.anti-nuke`
**🛡️ ANTI-NUKE 🛡️**
Anti-Nuke-Paniksperre: Auto-Sperre bei Aktions-Bursts, Status, Schwellen.
- Basissignatur der Gruppe: ```json
f.anti-nuke ```
- Verfügbare Unterbefehle: `anti-nuke disable` - Schaltet die automatische Anti-Nuke-Sperre aus.
`anti-nuke enable` - Schaltet die automatische Anti-Nuke-Sperre ein.
`anti-nuke mode` - Wählt, was eine Panik-Sperre tut (Aktionen stoppen oder Administrator entziehen).
`anti-nuke status` - Zeigt die Anti-Nuke-Paniksperren-Einstellungen für diesen Server.
`anti-nuke thresholds` - Stellt Erkennungsfenster und Schwellenwerte pro Aktion ein.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/anti-nuke`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `anti-nuke` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.anti-nuke disable`
**🛡️ anti-nuke disable 🛡️**
Schaltet die automatische Anti-Nuke-Sperre aus.
- Syntaxformat: ```
f.anti-nuke disable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/anti-nuke disable`

#### `f.anti-nuke enable`
**🛡️ anti-nuke enable 🛡️**
Schaltet die automatische Anti-Nuke-Sperre ein.
- Syntaxformat: ```
f.anti-nuke enable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/anti-nuke enable`

#### `f.anti-nuke mode`
**🛡️ anti-nuke mode 🛡️**
Wählt, was eine Panik-Sperre tut (Aktionen stoppen oder Administrator entziehen).
- Syntaxformat: ```
f.anti-nuke mode [mode]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/anti-nuke mode [mode: Moderationsaktionen stoppen|Administrator-Berechtigung entziehen]` (leer → Panel/Verwendung öffnet sich)
  - `mode`: Was eine Panik-Sperre tut

#### `f.anti-nuke status`
**🛡️ anti-nuke status 🛡️**
Zeigt die Anti-Nuke-Paniksperren-Einstellungen für diesen Server.
- Syntaxformat: ```
f.anti-nuke status ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/anti-nuke status`

#### `f.anti-nuke thresholds`
**🛡️ anti-nuke thresholds 🛡️**
Stellt Erkennungsfenster und Schwellenwerte pro Aktion ein.
- Syntaxformat: ```
f.anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]` (leer → Panel/Verwendung öffnet sich)
  - `window`: Erkennungsfenster in Sekunden
  - `ban`: Bann-Schwellenwert im Fenster (0 schaltet Banns aus)
  - `kick`: Kick-Schwellenwert im Fenster (0 schaltet Kicks aus)
  - `role`: Schwellenwert für Rollenänderungen im Fenster (0 schaltet aus)
  - `channel_delete`: Schwellenwert für Kanal-Löschungen im Fenster (0 schaltet aus)

#### `f.automod`
**🛡️ AUTOMOD 🛡️**
Verwaltet die Auto-Moderations-Filter.
- Basissignatur der Gruppe: ```json
f.automod ```
- Verfügbare Unterbefehle: `automod anticaps` - Schaltet den Großschreibungs-Filter ein oder aus.
`automod antiduplicate` - Schaltet den Duplikat-Filter ein oder aus.
`automod antilink` - Schaltet den Anti-Link-Filter ein oder aus.
`automod antimention` - Schaltet den Filter für das Erwähnungslimit ein oder aus.
`automod antiprofanity` - Schaltet den Schimpfwort-Filter ein oder aus.
`automod antispam` - Schaltet den Anti-Spam-Filter ein oder aus.
`automod antizalgo` - Schaltet den Zalgo-Filter (verunstaltete Zeichen) ein oder aus.
`automod exemptchannel` - Exempts (or un-exempts) a channel from one filter.
`automod exemptrole` - Exempts (or un-exempts) a role from one filter.
`automod ladder` - Zeigt die AutoMod-Strafleitertabelle.
`automod punishment` - Setzt oder zeigt die Strafe eines AutoMod-Filters.
`automod whitelist` - Verwaltet die Link-Whitelist.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/automod`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `automod` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.automod anticaps`
**🛡️ automod anticaps 🛡️**
Schaltet den Großschreibungs-Filter ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod anticaps [action] [threshold] [timeout_minutes]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod anticaps [action: Aktivieren|Deaktivieren] [threshold] [timeout_minutes]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren
  - `threshold`: Maximal erlaubter Wert für diesen Filter
  - `timeout_minutes`: Optionaler Timeout in Minuten nach einem Verstoß (0 = kein Timeout)

#### `f.automod antiduplicate`
**🛡️ automod antiduplicate 🛡️**
Schaltet den Duplikat-Filter ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod antiduplicate [action] [threshold] [timeout_minutes]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod antiduplicate [action: Aktivieren|Deaktivieren] [threshold] [timeout_minutes]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren
  - `threshold`: Maximal erlaubter Wert für diesen Filter
  - `timeout_minutes`: Optionaler Timeout in Minuten nach einem Verstoß (0 = kein Timeout)

#### `f.automod antilink`
**🛡️ automod antilink 🛡️**
Schaltet den Anti-Link-Filter ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod antilink [action]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod antilink [action: Aktivieren|Deaktivieren]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren

#### `f.automod antimention`
**🛡️ automod antimention 🛡️**
Schaltet den Filter für das Erwähnungslimit ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod antimention [action] [threshold] [timeout_minutes]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod antimention [action: Aktivieren|Deaktivieren] [threshold] [timeout_minutes]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren
  - `threshold`: Maximal erlaubter Wert für diesen Filter
  - `timeout_minutes`: Optionaler Timeout in Minuten nach einem Verstoß (0 = kein Timeout)

#### `f.automod antiprofanity`
**🛡️ automod antiprofanity 🛡️**
Schaltet den Schimpfwort-Filter ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod antiprofanity [action]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod antiprofanity [action: Aktivieren|Deaktivieren]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren

#### `f.automod antispam`
**🛡️ automod antispam 🛡️**
Schaltet den Anti-Spam-Filter ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod antispam [action]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod antispam [action: Aktivieren|Deaktivieren]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren

#### `f.automod antizalgo`
**🛡️ automod antizalgo 🛡️**
Schaltet den Zalgo-Filter (verunstaltete Zeichen) ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod antizalgo [action]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod antizalgo [action: Aktivieren|Deaktivieren]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Filterstatus: Aktivieren oder Deaktivieren

#### `f.automod exemptchannel`
**🛡️ automod exemptchannel 🛡️**
Exempts (or un-exempts) a channel from one filter.

**Usage:** `{prefix}automod exemptchannel <filter> <add|remove> <#channel>` • `/automod exemptchannel rule:<filter> mode:<add|remove> channel:<#channel>`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod exemptchannel [rule] [mode=add] [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod exemptchannel [rule] [mode] [channel]` (leer → Panel/Verwendung öffnet sich)
  - `rule`: Filtername: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `mode`: Modus: add oder remove
  - `channel`: Von diesem Filter auszunehmender Kanal

#### `f.automod exemptrole`
**🛡️ automod exemptrole 🛡️**
Exempts (or un-exempts) a role from one filter.

**Usage:** `{prefix}automod exemptrole <filter> <add|remove> <@role>` • `/automod exemptrole rule:<filter> mode:<add|remove> role:<@role>`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod exemptrole [rule] [mode=add] [role]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod exemptrole [rule] [mode] [role]` (leer → Panel/Verwendung öffnet sich)
  - `rule`: Filtername: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `mode`: Modus: add oder remove
  - `role`: Von diesem Filter auszunehmende Rolle

#### `f.automod ladder`
**🛡️ AUTOMOD LADDER 🛡️**
Zeigt die AutoMod-Strafleitertabelle.
- Basissignatur der Gruppe: ```json
f.automod ladder ```
- Verfügbare Unterbefehle: `automod ladder add` - Fügt einem AutoMod-Filter eine Strafleiterstufe hinzu.
`automod ladder remove` - Entfernt eine Strafleiterstufe.
`automod ladder reset` - Setzt den AutoMod-Verstoßzähler eines Mitglieds für einen Filter zurück.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/automod ladder`

#### `f.automod ladder add`
**🛡️ automod ladder add 🛡️**
Fügt einem AutoMod-Filter eine Strafleiterstufe hinzu.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod ladder add [rule] [count] [action] [timeout_minutes]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod ladder add [rule] [count] [action] [timeout_minutes]` (leer → Panel/Verwendung öffnet sich)
  - `rule`: Filtername: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `count`: Verstoßzahl, ab der diese Stufe gilt
  - `action`: Strafe: delete, warn, timeout oder kick
  - `timeout_minutes`: Optionaler Timeout in Minuten nach einem Verstoß (0 = kein Timeout)

#### `f.automod ladder remove`
**🛡️ automod ladder remove 🛡️**
Entfernt eine Strafleiterstufe.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod ladder remove [rule] [count]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod ladder remove [rule] [count]` (leer → Panel/Verwendung öffnet sich)
  - `rule`: Filtername: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `count`: Verstoßzahl, ab der diese Stufe gilt

#### `f.automod ladder reset`
**🛡️ automod ladder reset 🛡️**
Setzt den AutoMod-Verstoßzähler eines Mitglieds für einen Filter zurück.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod ladder reset [rule] [user]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod ladder reset [rule] [user]` (leer → Panel/Verwendung öffnet sich)
  - `rule`: Filtername: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `user`: Mitglied, dessen Zähler zurückgesetzt wird

#### `f.automod punishment`
**🛡️ automod punishment 🛡️**
Setzt oder zeigt die Strafe eines AutoMod-Filters.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod punishment [rule] [action] [timeout_minutes]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod punishment [rule] [action] [timeout_minutes]` (leer → Panel/Verwendung öffnet sich)
  - `rule`: Filtername: antispam, antimention, anticaps, antiduplicate, antilink, antiprofanity, antizalgo
  - `action`: Strafe: delete, warn, timeout oder kick
  - `timeout_minutes`: Optionaler Timeout in Minuten nach einem Verstoß (0 = kein Timeout)

#### `f.automod whitelist`
**🛡️ AUTOMOD WHITELIST 🛡️**
Verwaltet die Link-Whitelist.
- Basissignatur der Gruppe: ```json
f.automod whitelist ```
- Verfügbare Unterbefehle: `automod whitelist add` - Fügt eine Domain zur Whitelist hinzu.
`automod whitelist remove` - Entfernt eine Domain von der Whitelist.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/automod whitelist`

#### `f.automod whitelist add`
**🛡️ automod whitelist add 🛡️**
Fügt eine Domain zur Whitelist hinzu.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod whitelist add [domain]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod whitelist add [domain]` (leer → Panel/Verwendung öffnet sich)
  - `domain`: Domain, die erlaubt werden soll (z. B. google.com)

#### `f.automod whitelist remove`
**🛡️ automod whitelist remove 🛡️**
Entfernt eine Domain von der Whitelist.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.automod whitelist remove [domain]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/automod whitelist remove [domain]` (leer → Panel/Verwendung öffnet sich)
  - `domain`: Domain, die entfernt werden soll (z. B. google.com)

#### `f.avatar`
**🔧 avatar 🔧**
Zeigt das Profilbild eines Benutzers.
- Syntaxformat: ```
f.[avatar|pfp|profile picture] [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `pfp` `profile picture`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🖼️ Avatar**
  - - alex' Avatar wurde angezeigt.

#### `f.ban`
**🔨 BAN 🔨**
Bannt ein Mitglied dauerhaft vom Server
- Basissignatur der Gruppe: ```json
f.ban [user] [reason]```
- Verfügbare Unterbefehle: `ban ban` - Bannt ein Mitglied dauerhaft vom Server
`ban softban` - Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf
`ban unban` - Hebt die Sperre eines gebannten Benutzers auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ban [user] [reason]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **🔨 Mitglied gebannt**
  - - alex wurde vom Server gebannt. Grund: Beispielgrund

#### `f.ban ban`
**🔨 ban ban 🔨**
Bannt ein Mitglied dauerhaft vom Server

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ban ban [user] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban ban [user] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das gesperrt werden soll (öffnet ein Auswahlpanel, wenn es leer bleibt)
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ban softban`
**🔨 ban softban 🔨**
Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ban softban [user] [days=7] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban softban [user] [days] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das per Softban entfernt werden soll (öffnet ein Auswahlpanel, wenn leer)
  - `days`: Anzahl der letzten Nachrichtentage, die gelöscht werden sollen (1-7, Standard 7)
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ban unban`
**🔨 ban unban 🔨**
Hebt die Sperre eines gebannten Benutzers auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ban unban <user_id> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ban unban <user_id> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user_id`: Discord-ID des Benutzers, dessen Sperre entfernt wird
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.banner`
**🔧 banner 🔧**
Zeigt das Profilbanner-Bild eines Benutzers.
- Syntaxformat: ```
f.banner [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `banner` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.bite`
**🎮 bite 🎮**
Beißt jemanden.
- Syntaxformat: ```
f.bite [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `bite` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.blush`
**🎮 blush 🎮**
Errötet.
- Syntaxformat: ```
f.blush [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `blush` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.boop`
**🎮 boop 🎮**
Tippt jemandem auf die Nase.
- Syntaxformat: ```
f.boop [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `boop` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.botban`
**⚙️ botban ⚙️**
Sperrt einen Benutzer von der Verwendung des Bots (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[botban|banbot] [target]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `banbot`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `botban` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.botunban`
**⚙️ botunban ⚙️**
Hebt die Bot-Sperre eines Benutzers auf (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[botunban|unbanbot] [target]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `unbanbot`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `botunban` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.carpanpanel`
**⭐ carpanpanel ⭐**
Öffnet das Panel zum Entfernen des XP-Multiplikators (Select statt Rolle tippen).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[carpanpanel|multiplierpanel|carpan_panel] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `multiplierpanel` `carpan_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level**
  - - `carpanpanel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.cat`
**🎮 cat 🎮**
Holt ein zufälliges Katzenbild.
- Syntaxformat: ```
f.[cat|meow] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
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
f.[category-permissions|kategori-izinleri] ```
- Verfügbare Unterbefehle: `category-permissions set-role` - Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.
`category-permissions sync` - Kopiert die Berechtigungsüberschreibungen einer Kategorie in die Kategorie und alle Kanäle darunter.

- Kurzform-Aliase: `kategori-izinleri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/category-permissions`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `category-permissions` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.category-permissions set-role`
**🛡️ category-permissions set-role 🛡️**
Wendet die Sichtbarkeits-Überschreibung einer Rolle auf die Kategorie und alle Kanäle darunter an.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.category-permissions [set-role|rol-ayarla|set_role] <kategori> <rol> <gorunum>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `rol-ayarla` `set_role`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/category-permissions set-role <kategori> <rol> <gorunum: anzeigen|ausblenden>`
  - `kategori`: Kategorie, auf die die Sichtbarkeit angewendet wird
  - `rol`: Rolle, deren Sichtbarkeit festgelegt wird
  - `gorunum`: ac (True) oder kapat (False)

#### `f.category-permissions sync`
**🛡️ category-permissions sync 🛡️**
Kopiert die Berechtigungsüberschreibungen einer Kategorie in die Kategorie und alle Kanäle darunter.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.category-permissions [sync|senkronize|senkron] <kategori>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `senkronize` `senkron`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/category-permissions sync <kategori>`
  - `kategori`: Kategorie, deren Berechtigungen kopiert werden

#### `f.choose`
**🎮 choose 🎮**
Lässt den Bot zwischen Optionen wählen.
- Syntaxformat: ```
f.[choose|choice] [choices]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `choice`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/choose <secenekler>`
  - `secenekler`: Mindestens 2 durch Kommas getrennte Optionen
- **Beispielergebnis (statische Fixture):**
  - **🎲 Auswahl**
  - - Gewählt: Pizza

#### `f.clearwarn`
**🔨 clearwarn 🔨**
Legacy-Prefix-Alias für `/kayit uyari-sil` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.clearwarn <warn_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Verwarnungen gelöscht**
  - - alex' Verwarnungen wurden gelöscht.

#### `f.coinflip`
**🎮 coinflip 🎮**
Wirft eine Münze.
- Syntaxformat: ```
f.[coinflip|cf] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `cf`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/coinflip`
- **Beispielergebnis (statische Fixture):**
  - **🪙 Münzwurf**
  - - Ergebnis: Kopf

#### `f.command-disable`
**🛡️ command-disable 🛡️**
Deaktiviert einen Befehl serverweit. (prefix)

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[command-disable|komut-kapat] <komut_adi>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `komut-kapat`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `command-disable` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.command-enable`
**🛡️ command-enable 🛡️**
Aktiviert einen deaktivierten Befehl serverweit wieder. (prefix)

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[command-enable|komut-ac] <komut_adi>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `komut-ac`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `command-enable` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.create_channel`
**🔨 create_channel 🔨**
Legacy-Prefix-Alias für `/kanal olustur` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.create_channel <channel_name>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `create_channel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.cry`
**🎮 cry 🎮**
Weint.
- Syntaxformat: ```
f.cry [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `cry` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.cuddle`
**🎮 cuddle 🎮**
Kuschelt mit jemandem.
- Syntaxformat: ```
f.cuddle [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `cuddle` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.daily`
**💰 daily 💰**
Holt deine Tagesbelohnung ab.
- Syntaxformat: ```
f.daily ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/daily`
- **Beispielergebnis (statische Fixture):**
  - **🎁 Tagesbelohnung abgeholt**
  - - **500 Münzen** verdient! Komm morgen für deine nächste Belohnung wieder.

#### `f.dance`
**🎮 dance 🎮**
Tanzt.
- Syntaxformat: ```
f.dance [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `dance` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.db`
**⚙️ DB ⚙️**
Zeigt die Datenbank- & Dashboard-Log-Schalter.
- Basissignatur der Gruppe: ```json
f.db ```
- Verfügbare Unterbefehle: `db app` - Datenbank-Schalter für Bewerbungs-Logs (Unterbefehle: accept/create/reject).
`db invite` - Datenbank-Schalter für Einladungs-Logs (Unterbefehle: create/use).
`db mod` - Datenbank-Schalter für Moderatoren-Logs (Unterbefehle: channel/msg/role).
`db role` - Datenbank-Schalter für Rollen-Logs (Unterbefehle: add/remove).
`db server` - Datenbank-Schalter für Server-Logs (Unterbefehle: emoji/perm/role/update).
`db text` - Datenbank-Schalter für Nachrichten-Logs (Unterbefehle: delete/edit).
`db ticket` - Datenbank-Schalter für Ticket-Logs (Unterbefehle: close/create).
`db voice` - Datenbank-Schalter für Voice-Logs (Unterbefehle: join/stream/switch).
`db warn` - Datenbank-Schalter für Verwarnungs-Logs (Unterbefehle: add/remove).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `db` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.db app`
**⚙️ DB APP ⚙️**
Datenbank-Schalter für Bewerbungs-Logs (Unterbefehle: accept/create/reject).
- Basissignatur der Gruppe: ```json
f.db app ```
- Verfügbare Unterbefehle: `db app accept` - Bewerbung angenommen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db app create` - Bewerbung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db app reject` - Bewerbung abgelehnt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db app accept`
**⚙️ db app accept ⚙️**
Bewerbung angenommen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db app accept <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db app create`
**⚙️ db app create ⚙️**
Bewerbung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db app create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db app reject`
**⚙️ db app reject ⚙️**
Bewerbung abgelehnt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db app reject <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db invite`
**⚙️ DB INVITE ⚙️**
Datenbank-Schalter für Einladungs-Logs (Unterbefehle: create/use).
- Basissignatur der Gruppe: ```json
f.db invite ```
- Verfügbare Unterbefehle: `db invite create` - Einladung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db invite use` - Einladung verwendet: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db invite create`
**⚙️ db invite create ⚙️**
Einladung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db invite create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db invite use`
**⚙️ db invite use ⚙️**
Einladung verwendet: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db invite use <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod`
**⚙️ DB MOD ⚙️**
Datenbank-Schalter für Moderatoren-Logs (Unterbefehle: channel/msg/role).
- Basissignatur der Gruppe: ```json
f.db mod ```
- Verfügbare Unterbefehle: `db mod avatar` - Keine Beschreibung.
`db mod channel` - Team-Kanal erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db mod msg` - Team löscht die Nachricht einer anderen Person: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db mod nick` - Keine Beschreibung.
`db mod role` - Team vergibt/entfernt eine Rolle: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db mod thread` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db mod avatar`
**⚙️ db mod avatar ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.db mod avatar <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod channel`
**⚙️ db mod channel ⚙️**
Team-Kanal erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db mod channel <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod msg`
**⚙️ db mod msg ⚙️**
Team löscht die Nachricht einer anderen Person: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db mod msg <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod nick`
**⚙️ db mod nick ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.db mod nick <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod role`
**⚙️ db mod role ⚙️**
Team vergibt/entfernt eine Rolle: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db mod role <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db mod thread`
**⚙️ db mod thread ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.db mod thread <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db role`
**⚙️ DB ROLE ⚙️**
Datenbank-Schalter für Rollen-Logs (Unterbefehle: add/remove).
- Basissignatur der Gruppe: ```json
f.db role ```
- Verfügbare Unterbefehle: `db role add` - Rolle vergeben: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db role remove` - Rolle entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db role add`
**⚙️ db role add ⚙️**
Rolle vergeben: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db role add <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db role remove`
**⚙️ db role remove ⚙️**
Rolle entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db role remove <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server`
**⚙️ DB SERVER ⚙️**
Datenbank-Schalter für Server-Logs (Unterbefehle: emoji/perm/role/update).
- Basissignatur der Gruppe: ```json
f.db server ```
- Verfügbare Unterbefehle: `db server emoji` - Emoji hinzugefügt/entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db server perm` - Kanal-Berechtigungsänderungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db server role` - Server-Rolle erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db server update` - Server-Einstellungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db server emoji`
**⚙️ db server emoji ⚙️**
Emoji hinzugefügt/entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db server emoji <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server perm`
**⚙️ db server perm ⚙️**
Kanal-Berechtigungsänderungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db server perm <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server role`
**⚙️ db server role ⚙️**
Server-Rolle erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db server role <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db server update`
**⚙️ db server update ⚙️**
Server-Einstellungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db server update <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db text`
**⚙️ DB TEXT ⚙️**
Datenbank-Schalter für Nachrichten-Logs (Unterbefehle: delete/edit).
- Basissignatur der Gruppe: ```json
f.db text ```
- Verfügbare Unterbefehle: `db text delete` - Gelöschte Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db text edit` - Bearbeitete Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db text delete`
**⚙️ db text delete ⚙️**
Gelöschte Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db text delete <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db text edit`
**⚙️ db text edit ⚙️**
Bearbeitete Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db text edit <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db ticket`
**⚙️ DB TICKET ⚙️**
Datenbank-Schalter für Ticket-Logs (Unterbefehle: close/create).
- Basissignatur der Gruppe: ```json
f.db ticket ```
- Verfügbare Unterbefehle: `db ticket close` - Ticket geschlossen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db ticket create` - Ticket erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db ticket close`
**⚙️ db ticket close ⚙️**
Ticket geschlossen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db ticket close <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db ticket create`
**⚙️ db ticket create ⚙️**
Ticket erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db ticket create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db voice`
**⚙️ DB VOICE ⚙️**
Datenbank-Schalter für Voice-Logs (Unterbefehle: join/stream/switch).
- Basissignatur der Gruppe: ```json
f.db voice ```
- Verfügbare Unterbefehle: `db voice join` - Sprachkanal betreten/verlassen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db voice stream` - Stream: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db voice switch` - Kanal gewechselt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db voice join`
**⚙️ db voice join ⚙️**
Sprachkanal betreten/verlassen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db voice join <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db voice stream`
**⚙️ db voice stream ⚙️**
Stream: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db voice stream <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db voice switch`
**⚙️ db voice switch ⚙️**
Kanal gewechselt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db voice switch <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db warn`
**⚙️ DB WARN ⚙️**
Datenbank-Schalter für Verwarnungs-Logs (Unterbefehle: add/remove).
- Basissignatur der Gruppe: ```json
f.db warn ```
- Verfügbare Unterbefehle: `db warn add` - Verwarnung hinzugefügt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`db warn remove` - Verwarnung entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.db warn add`
**⚙️ db warn add ⚙️**
Verwarnung hinzugefügt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db warn add <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.db warn remove`
**⚙️ db warn remove ⚙️**
Verwarnung entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.db warn remove <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.dblog`
**⚙️ dblog ⚙️**
Listet die neuesten db_event_logs-Einträge auf.
- Syntaxformat: ```
f.dblog [event_type] [user] [limit=10]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `dblog` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.delete_channel`
**🔨 delete_channel 🔨**
Legacy-Prefix-Alias für `/kanal sil` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.delete_channel <channel>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `delete_channel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.dog`
**🎮 dog 🎮**
Holt ein zufälliges Hundebild.
- Syntaxformat: ```
f.[dog|woof] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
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
f.earn ```
- Verfügbare Unterbefehle: `earn beg` - Verdient durch Betteln einen kleinen Betrag.
`earn crime` - Verdient Geld durch ein risikoreiches Verbrechen.
`earn fish` - Fängt Fische und fügt sie deinem Inventar hinzu.
`earn hunt` - Jagt und fügt die Beute deinem Inventar hinzu.
`earn mine` - Baut Erz ab und fügt es deinem Inventar hinzu.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/earn`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `earn` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.earn beg`
**💰 earn beg 💰**
Verdient durch Betteln einen kleinen Betrag.
- Syntaxformat: ```
f.earn beg ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn beg`

#### `f.earn crime`
**💰 earn crime 💰**
Verdient Geld durch ein risikoreiches Verbrechen.
- Syntaxformat: ```
f.earn crime ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn crime`

#### `f.earn fish`
**💰 earn fish 💰**
Fängt Fische und fügt sie deinem Inventar hinzu.
- Syntaxformat: ```
f.earn fish ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn fish`

#### `f.earn hunt`
**💰 earn hunt 💰**
Jagt und fügt die Beute deinem Inventar hinzu.
- Syntaxformat: ```
f.earn hunt ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn hunt`

#### `f.earn mine`
**💰 earn mine 💰**
Baut Erz ab und fügt es deinem Inventar hinzu.
- Syntaxformat: ```
f.earn mine ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/earn mine`

#### `f.ecoban`
**⚙️ ecoban ⚙️**
Sperrt einen Benutzer aus dem Wirtschafts-System (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[ecoban|economyban] [target]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `economyban`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `ecoban` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.econpanel`
**💰 econpanel 💰**
Öffnet das Wirtschafts-Panel mit Schaltflächen (Gegenstände kaufen/verkaufen).
- Syntaxformat: ```
f.[econpanel|marketpanel|pazar] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `marketpanel` `pazar`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `econpanel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.ecounban`
**⚙️ ecounban ⚙️**
Hebt die Wirtschaftssperre eines Benutzers auf (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[ecounban|economyunban] [target]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `economyunban`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `ecounban` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.fact`
**🎮 fact 🎮**
Zeigt einen zufälligen interessanten Fakt.
- Syntaxformat: ```
f.fact ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📚 Fakt**
  - - Ein zufälliger Fakt wurde gesendet.

#### `f.farm`
**💰 FARM 💰**
Verwaltet deine virtuelle Farm.
- Basissignatur der Gruppe: ```json
f.farm ```
- Verfügbare Unterbefehle: `farm harvest` - Erntet reife Pflanzen.
`farm plant` - Pflanzt Samen auf deiner Farm.
`farm status` - Zeigt den Status deiner Farm.
`farm water` - Bewässert deine Farm.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/farm`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `farm` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.farm harvest`
**💰 farm harvest 💰**
Erntet reife Pflanzen.
- Syntaxformat: ```
f.farm harvest ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm harvest`

#### `f.farm plant`
**💰 farm plant 💰**
Pflanzt Samen auf deiner Farm.
- Syntaxformat: ```
f.farm plant [urun]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm plant [urun]` (leer → Panel/Verwendung öffnet sich)
  - `urun`: Zu pflanzende Pflanze: wheat, carrot oder melon

#### `f.farm status`
**💰 farm status 💰**
Zeigt den Status deiner Farm.
- Syntaxformat: ```
f.farm status ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm status`

#### `f.farm water`
**💰 farm water 💰**
Bewässert deine Farm.
- Syntaxformat: ```
f.farm water ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/farm water`

#### `f.form`
**📝 FORM 📝**
Öffnet das Einrichtungs-Panel für das Formular-System.
- Basissignatur der Gruppe: ```json
f.[form|basvuru|app] ```
- Verfügbare Unterbefehle: `form mesaj` - Veröffentlicht das Formular in diesem Kanal, damit Nutzer es ausfüllen können
`form olustur` - Erstellt ein neues benutzerdefiniertes Formular (Protokoll-, Rollenbewerbungs- oder Beichtformular).
`form sablon` - Installs the ready-made appeal form (case number, reason, evidence questions).
`form sil` - Löscht ein Formular und seine Fragen aus der Datenbank

- Kurzform-Aliase: `basvuru` `app`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/form`
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `form` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.form mesaj`
**📝 form mesaj 📝**
Veröffentlicht das Formular in diesem Kanal, damit Nutzer es ausfüllen können

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.form [mesaj|send_message] <form_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `send_message`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form mesaj <form_id>`
  - `form_id`: ID des zu veröffentlichenden Formulars (Vorschläge erscheinen beim Tippen)
- **Beispielergebnis (statische Fixture):**
  - **✅ Formular-Nachricht gesendet**
  - - Die Schaltfläche für das Formular mit der ID `mod-1` wurde an den Kanal <#2002> gesendet.
  - - Formular: Moderator-Bewerbungsformular
  - - Kanal: <#2002>

#### `f.form olustur`
**📝 form olustur 📝**
Erstellt ein neues benutzerdefiniertes Formular (Protokoll-, Rollenbewerbungs- oder Beichtformular).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.form [olustur|create] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `create`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form olustur <form_id> <baslik> <form_turu: Normal / Nur Protokoll|Rollenauswahl-Formular|Auto-Veröffentlichung (Beichte etc.)> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]` (leer → Panel/Verwendung öffnet sich)
  - `form_id`: Eindeutige ID des Formulars (z. B. beichte, anmeldung)
  - `baslik`: Titel, der im Formularpanel angezeigt wird
  - `form_turu`: Formulartyp: nur Protokoll, Rollenauswahl oder Auto-Veröffentlichung
  - `soru_1`: Frage 1 des Formulars (erforderlich)
  - `hedef_kanal`: Kanal für Bewerbungen/Logs (erforderlich für Protokoll- und Rollenformulare)
  - `soru_2`: Frage 2 des Formulars (optional)
  - `soru_3`: Frage 3 des Formulars (optional)
  - `soru_4`: Frage 4 des Formulars (optional)
  - `soru_5`: Frage 5 des Formulars (optional)
  - `hedef_roller`: Rollen-IDs für ein Rollenauswahl-Formular (kommagetrennt, höchstens 5; z. B. 123456789012345678)
  - `yayin_kanali`: Veröffentlichungskanal für ein Auto-Veröffentlichungs-Formular
- **Beispielergebnis (statische Fixture):**
  - **✅ Formular erstellt**
  - - Das Formular **Moderator-Bewerbungsformular** wurde erfolgreich erstellt. Verwende `/form mesaj`, um das Formular zu posten.
  - - Formular-ID: `mod-1`
  - - Anzahl der Fragen: 3
  - - Ziel-Kanal: <#2003>
  - - Veröffentlichungs-Kanal: <#2002>

#### `f.form sablon`
**📝 form sablon 📝**
Installs the ready-made appeal form (case number, reason, evidence questions).

        Creates the appeals category, the staff review log channel and
        the ``appeal-1`` form, then posts the form button in the log
        channel. Appeals always go through staff review (approve /
        reject buttons, decision DM to the author).

**Usage:** `/form sablon` • `{prefix}form sablon`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.form [sablon|template] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `template`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form sablon`

#### `f.form sil`
**📝 form sil 📝**
Löscht ein Formular und seine Fragen aus der Datenbank

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.form [sil|delete] <form_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `delete`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/form sil <form_id>`
  - `form_id`: ID des zu löschenden Formulars (Vorschläge erscheinen beim Tippen)
- **Beispielergebnis (statische Fixture):**
  - **🗑️ Formular gelöscht**
  - - Das Formular mit der ID `mod-1` wurde aus der Datenbank entfernt.
  - - Formular: `mod-1` — Moderator-Bewerbungsformular

#### `f.form_create`
**📝 form_create 📝**
Erstellt ein neues benutzerdefiniertes Formular (Textkürzel)

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[form_create|form_olustur] <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `form_olustur`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Formular erstellt**
  - - Das Formular **Moderator-Bewerbungsformular** wurde erfolgreich erstellt. Verwende `/form mesaj`, um das Formular zu posten.
  - - Formular-ID: `mod-1`
  - - Anzahl der Fragen: 3
  - - Ziel-Kanal: <#2003>
  - - Veröffentlichungs-Kanal: <#2002>

#### `f.form_delete`
**📝 form_delete 📝**
Löscht ein Formular und seine Fragen aus der Datenbank (Textkürzel)

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[form_delete|form_sil] <form_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `form_sil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🗑️ Formular gelöscht**
  - - Das Formular mit der ID `mod-1` wurde aus der Datenbank entfernt.
  - - Formular: `mod-1` — Moderator-Bewerbungsformular

#### `f.form_send_message`
**📝 form_send_message 📝**
Veröffentlicht das Formular in diesem Kanal, damit Nutzer es ausfüllen können (Textkürzel)

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[form_send_message|form_mesaji_gonder] <form_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `form_mesaji_gonder`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Formular-Nachricht gesendet**
  - - Die Schaltfläche für das Formular mit der ID `mod-1` wurde an den Kanal <#2002> gesendet.
  - - Formular: Moderator-Bewerbungsformular
  - - Kanal: <#2002>

#### `f.formpanel`
**📝 formpanel 📝**
Öffnet das Panel zum Löschen von Formularen (Auswahl per Select, ohne ID-Eingabe).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[formpanel|form_panel] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `form_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📋 Bewerbung**
  - - `formpanel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.forum`
**⚙️ FORUM ⚙️**
Erstellt und verwaltet Forumskanäle
- Basissignatur der Gruppe: ```json
f.forum ```
- Verfügbare Unterbefehle: `forum create` - Erstellt einen neuen Forum-Kanal.
`forum delete` - Löscht einen Forum-Kanal.
`forum post` - Öffnet einen neuen Beitrag in einem Forum-Kanal.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/forum`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `forum` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.forum create`
**⚙️ forum create ⚙️**
Erstellt einen neuen Forum-Kanal.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.forum [create|olustur] <isim>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `olustur`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum create <isim>`
  - `isim`: Name des zu erstellenden Forumskanals

#### `f.forum delete`
**⚙️ forum delete ⚙️**
Löscht einen Forum-Kanal.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.forum [delete|sil] <forum>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `sil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum delete <forum>`
  - `forum`: Zu löschender Forumskanal

#### `f.forum post`
**⚙️ forum post ⚙️**
Öffnet einen neuen Beitrag in einem Forum-Kanal.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.forum [post|mesaj] <forum> <baslik> <icerik>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `mesaj`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/forum post <forum> <baslik> <icerik>`
  - `forum`: Forumskanal, in dem der Beitrag eröffnet wird
  - `baslik`: Titel des Beitrags
  - `icerik`: Erster Nachrichteninhalt des Beitrags

#### `f.forum_create`
**⚙️ forum_create ⚙️**
Erstellt einen neuen Forum-Kanal (Prefix-Verknüpfung).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[forum_create|forum_olustur|forumkur|createforum] <isim>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `forum_olustur` `forumkur` `createforum`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `forum_create` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.forum_delete`
**⚙️ forum_delete ⚙️**
Löscht einen Forum-Kanal (Prefix-Verknüpfung).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[forum_delete|forum_sil|forumkapat|deleteforum] <forum>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `forum_sil` `forumkapat` `deleteforum`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `forum_delete` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.forum_post`
**⚙️ forum_post ⚙️**
Öffnet einen neuen Beitrag in einem Forum-Kanal (Prefix-Verknüpfung).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[forum_post|forum_mesaj|forumpost] <forum> <baslik> <icerik>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `forum_mesaj` `forumpost`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `forum_post` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.forumpanel`
**⚙️ forumpanel ⚙️**
Öffnet das Panel zum Löschen von Foren: Kanal wählen, per Name bestätigen, löschen.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[forumpanel|forum_panel|forumpaneli] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `forum_panel` `forumpaneli`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `forumpanel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.funpanel`
**🎮 funpanel 🎮**
Öffnet das Spaß-Panel: Aktion+Mitglied-Auswahl, 8-Ball- und Würfel-Modals.
- Syntaxformat: ```
f.[funpanel|eglencepanel] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `eglencepanel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `funpanel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.gamble`
**💰 GAMBLE 💰**
Spielt Kopf oder Zahl mit einem Einsatz.
- Basissignatur der Gruppe: ```json
f.gamble ```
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
  - - `gamble` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.gamble blackjack`
**💰 gamble blackjack 💰**
Spielt Blackjack.
- Syntaxformat: ```
f.gamble [blackjack|bj] [bahis]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `bj`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble blackjack [bahis]` (leer → Panel/Verwendung öffnet sich)
  - `bahis`: Einsatzbetrag: Zahl, all oder half

#### `f.gamble gamble`
**💰 gamble gamble 💰**
Spielt Kopf oder Zahl mit einem Einsatz.
- Syntaxformat: ```
f.gamble [gamble|cfg] [secim] [bahis]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `cfg`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble gamble [secim: Kopf|Zahl] [bahis]` (leer → Panel/Verwendung öffnet sich)
  - `secim`: Deine Vermutung: heads oder tails
  - `bahis`: Einsatzbetrag: Zahl, all oder half

#### `f.gamble highlow`
**💰 gamble highlow 💰**
Spielt das Kartenhöher-oder-tiefer-Spiel.
- Syntaxformat: ```
f.gamble [highlow|hl] [bahis]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `hl`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble highlow [bahis]` (leer → Panel/Verwendung öffnet sich)
  - `bahis`: Einsatzbetrag: Zahl, all oder half

#### `f.gamble roulette`
**💰 gamble roulette 💰**
Spielt Roulette.
- Syntaxformat: ```
f.gamble roulette [tahmin] [bahis]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble roulette [tahmin] [bahis]` (leer → Panel/Verwendung öffnet sich)
  - `tahmin`: Vermutung: red, black, green oder eine Zahl von 0-36
  - `bahis`: Einsatzbetrag: Zahl, all oder half

#### `f.gamble scratch`
**💰 gamble scratch 💰**
Öffnet eine Rubbelkarte.
- Syntaxformat: ```
f.gamble scratch ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble scratch`

#### `f.gamble slots`
**💰 gamble slots 💰**
Spielt den Spielautomaten mit einem Einsatz.
- Syntaxformat: ```
f.gamble slots [bahis]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/gamble slots [bahis]` (leer → Panel/Verwendung öffnet sich)
  - `bahis`: Einsatzbetrag: Zahl, all oder half

#### `f.giveaway`
**🎉 GIVEAWAY 🎉**
Startet und verwaltet Gewinnspiele.
- Basissignatur der Gruppe: ```json
f.[giveaway|gway|cekilis] ```
- Verfügbare Unterbefehle: `giveaway edit` - Edits an active giveaway before it ends.
`giveaway end` - Ends an active giveaway early.
`giveaway list` - Listet die aktiven Gewinnspiele auf diesem Server auf.
`giveaway reroll` - Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.
`giveaway start` - Startet ein Gewinnspiel im aktuellen Kanal.

- Kurzform-Aliase: `gway` `cekilis`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/giveaway`
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Verlosung gestartet; reagieren Sie zur Teilnahme.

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

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.giveaway edit <message_id> [duration] [winners_count] [prize_type] [prize_amount] [prize]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway edit <message_id> [duration] [winners_count] [prize_type: Nur Text|Coins|XP] [prize_amount] [prize]` (leer → Panel/Verwendung öffnet sich)
  - `message_id`: Erforderlich. ID aus der Startbestätigung oder /giveaway list (Vorschläge erscheinen beim Tippen)
  - `duration`: Dauer der Verlosung (z. B. 30s, 15m, 2h, 1d)
  - `winners_count`: Wie viele Gewinner ausgewählt werden sollen (Standard 1)
  - `prize_type`: Gewinnart: nur Text oder Coins/XP für jeden Gewinner
  - `prize_amount`: Coin- oder XP-Betrag für jeden Gewinner (nur bei coins/xp)
  - `prize`: Zu verlosender Gewinn

#### `f.giveaway end`
**🎉 giveaway end 🎉**
Ends an active giveaway early.

Requires administrator permission or a role granted with `{prefix}permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant).


The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.giveaway end <message_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway end <message_id>`
  - `message_id`: Erforderlich. ID aus Startbestätigung oder /giveaway list (Vorschläge beim Tippen)
- **Beispielergebnis (statische Fixture):**
  - **🎊 VERLOSUNG BEENDET**
  - **Gewinn:** **Nitro**
  - **Gewinner:** <@1003>
  - - Teilnehmer: 12
  - 🎉 Herzlichen Glückwunsch <@1003>! Du hast die Verlosung um **Nitro** gewonnen!

#### `f.giveaway list`
**🎉 giveaway list 🎉**
Listet die aktiven Gewinnspiele auf diesem Server auf.
- Syntaxformat: ```
f.giveaway list ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway list`
- **Beispielergebnis (statische Fixture):**
  - **🎊 Aktive Server-Verlosungen**
  - - Kanal: <#2001>
  - - Endet: Beispieldatum
  - - `Nachrichten-ID: 88001`
  - - Gewinner: 1

#### `f.giveaway reroll`
**🎉 giveaway reroll 🎉**
Wählt einen neuen Gewinner für ein beendetes Gewinnspiel.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.giveaway reroll [message_id]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway reroll [message_id]` (leer → Panel/Verwendung öffnet sich)
  - `message_id`: ID der neu auszulovenden Verlosungsnachricht (vergangene Verlosungen erscheinen beim Tippen)
- **Beispielergebnis (statische Fixture):**
  - **🎉 Neuer Gewinner**
  - - Neuer Gewinner für **Nitro**: <@1003>.

#### `f.giveaway start`
**🎉 giveaway start 🎉**
Startet ein Gewinnspiel im aktuellen Kanal.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.giveaway start [duration] [prize] [winners_count=1] [prize_type=text] [prize_amount=0]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/giveaway start [duration] [prize] [winners_count] [prize_type: Nur Text|Coins|XP] [prize_amount]` (leer → Panel/Verwendung öffnet sich)
  - `duration`: Dauer der Verlosung (z. B. 30s, 15m, 2h, 1d)
  - `prize`: Zu verlosender Gewinn
  - `winners_count`: Wie viele Gewinner ausgewählt werden sollen (Standard 1)
  - `prize_type`: Gewinnart: nur Text oder Coins/XP für jeden Gewinner
  - `prize_amount`: Coin- oder XP-Betrag für jeden Gewinner (nur bei coins/xp)
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung**
  - - Reagiere mit 🎉, um teilzunehmen!
  - - **Gewinn:** **Nitro**
  - - **Endet:** Beispieldatum
  - - **Gewinner:** **1**

#### `f.giveawaypanel`
**🎉 giveawaypanel 🎉**
Öffnet das Panel zum Starten eines Gewinnspiels.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[giveawaypanel|cekilispanel] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `cekilispanel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎉 Verlosung starten**
  - - Klicke auf die Schaltfläche unten, gib Dauer und Gewinn im Formular ein, bestätige, und die Verlosung startet. Du musst keinen Befehl oder ein Dauerformat eingeben.
  - - Kanal: <#2001>

#### `f.givemoney`
**⚙️ givemoney ⚙️**
Fügt einem Benutzer Wirtschafts-Guthaben hinzu (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[givemoney|ecogive|mint] [target] [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ecogive` `mint`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `givemoney` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.help`
**📜 help 📜**
Öffnet das Hilfe-Panel.
- Syntaxformat: ```
f.[help|h] [command]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `h`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/help [command]` (leer → Panel/Verwendung öffnet sich)
  - `command`: Befehl, zu dem Details angezeigt werden (leer lassen für das Hauptpanel)
- **Beispielergebnis (statische Fixture):**
  - **❓ Hilfe**
  - - Befehlsliste und Kategorieauswahl geöffnet.

#### `f.highfive`
**🎮 highfive 🎮**
Gibt jemandem ein High Five.
- Syntaxformat: ```
f.highfive [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `highfive` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.howaustic`
**🎮 howaustic 🎮**
Misst, wie autistisch jemand ist.
- Syntaxformat: ```
f.[howaustic|howautistic] [user]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `howautistic`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `howaustic` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.howgay`
**🎮 howgay 🎮**
Misst, wie schwul jemand ist.
- Syntaxformat: ```
f.howgay [user]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `howgay` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.hug`
**🎮 hug 🎮**
Umarms jemanden.
- Syntaxformat: ```
f.hug [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `hug` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.inventory`
**💰 INVENTORY 💰**
Zeigt dein Inventar.
- Basissignatur der Gruppe: ```json
f.[inventory|inv] [kullanici]```
- Verfügbare Unterbefehle: `inventory use` - Verwendet einen nutzbaren Gegenstand aus dem Inventar.

- Kurzform-Aliase: `inv`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/inventory [kullanici]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **🎒 Inventar**
  - - 🗡️ Eisenschwert x1

#### `f.inventory use`
**💰 inventory use 💰**
Verwendet einen nutzbaren Gegenstand aus dem Inventar.
- Syntaxformat: ```
f.inventory use [esya]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/inventory use [esya]` (leer → Panel/Verwendung öffnet sich)
  - `esya`: Zu verwendender Gegenstand: padlock oder scratch_card

#### `f.invite`
**⭐ INVITE ⭐**
Zeigt die Einladungs-Bestenliste und deine Einladungszahl.
- Basissignatur der Gruppe: ```json
f.invite ```
- Verfügbare Unterbefehle: `invite count` - Zeigt, wie viele gezählte Einladungen ein Mitglied hat.
`invite leaderboard` - Zeigt, wer die meisten Mitglieder eingeladen hat.
`invite reward_add` - Definiert eine Erfolgs-Rollenbelohnung bei einer Einladungsschwelle.
`invite reward_list` - Listet die Einladungs-Erfolgs-Rollenbelohnungen auf.
`invite reward_remove` - Entfernt eine Einladungs-Erfolgs-Rollenbelohnung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/invite`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `invite` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.invite count`
**⭐ invite count ⭐**
Zeigt, wie viele gezählte Einladungen ein Mitglied hat.
- Syntaxformat: ```
f.invite count [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/invite count [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: Zu prüfendes Mitglied (Standard: du)

#### `f.invite leaderboard`
**⭐ invite leaderboard ⭐**
Zeigt, wer die meisten Mitglieder eingeladen hat.
- Syntaxformat: ```
f.invite leaderboard ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/invite leaderboard`

#### `f.invite reward_add`
**⭐ invite reward_add ⭐**
Definiert eine Erfolgs-Rollenbelohnung bei einer Einladungsschwelle.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.invite reward_add [threshold] [role]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/invite reward_add [threshold] [role]` (leer → Panel/Verwendung öffnet sich)
  - `threshold`: Mindestzahl gezählter Einladungen
  - `role`: Rolle bei dieser Schwelle

#### `f.invite reward_list`
**⭐ invite reward_list ⭐**
Listet die Einladungs-Erfolgs-Rollenbelohnungen auf.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.invite [reward_list|rewards] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `rewards`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/invite reward_list`

#### `f.invite reward_remove`
**⭐ invite reward_remove ⭐**
Entfernt eine Einladungs-Erfolgs-Rollenbelohnung.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.invite reward_remove [threshold]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/invite reward_remove [threshold]` (leer → Panel/Verwendung öffnet sich)
  - `threshold`: Zu entfernende Einladungsschwelle

#### `f.iq`
**🎮 iq 🎮**
Misst den IQ von jemandem.
- Syntaxformat: ```
f.iq [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `iq` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.joingate`
**🛡️ JOINGATE 🛡️**
Prüft neue Mitglieder beim Beitritt: Kontoalter, Avatar, Namensmuster und Beitritts-Spikes.
- Basissignatur der Gruppe: ```json
f.joingate ```
- Verfügbare Unterbefehle: `joingate action` - Wählt, ob blockierte Beitritte festgehalten oder gekickt werden.
`joingate age` - Legt das Mindest-Kontoalter für Beitritte fest.
`joingate avatar` - Schaltet den Standard-Avatar-Filter ein oder aus.
`joingate disable` - Schaltet das Beitritts-Gate für diesen Server aus.
`joingate enable` - Schaltet das Beitritts-Gate für diesen Server ein.
`joingate holdrole` - Legt die Quarantäne-Rolle für festgehaltene Mitglieder fest.
`joingate holds` - Listet die derzeit durch das Beitritts-Gate festgehaltenen Mitglieder.
`joingate pattern` - Fügt blockierte Namensmuster hinzu, entfernt sie oder zeigt sie an.
`joingate release` - Gibt ein festgehaltenes Mitglied aus dem Beitritts-Gate frei.
`joingate spike` - Schaltet den Beitritts-Spike-Schutz ein oder aus und stellt ihn ein.
`joingate status` - Zeigt die aktuellen Beitritts-Gate-Einstellungen.
`joingate verify` - Neue Mitglieder müssen einen Button im Tor-Kanal drücken.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/joingate`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `joingate` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.joingate action`
**🛡️ joingate action 🛡️**
Wählt, ob blockierte Beitritte festgehalten oder gekickt werden.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate action [value]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate action [value: zur Prüfung festgehalten|vom Server gekickt]` (leer → Panel/Verwendung öffnet sich)
  - `value`: Was mit einem blockierten Beitritt passiert: festhalten oder kicken

#### `f.joingate age`
**🛡️ joingate age 🛡️**
Legt das Mindest-Kontoalter für Beitritte fest.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate age <days>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate age <days>`
  - `days`: Mindest-Kontoalter in Tagen (0 schaltet den Filter aus)

#### `f.joingate avatar`
**🛡️ joingate avatar 🛡️**
Schaltet den Standard-Avatar-Filter ein oder aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate avatar [action]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate avatar [action: Aktivieren|Deaktivieren]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Aktiviere oder deaktiviere den Filter

#### `f.joingate disable`
**🛡️ joingate disable 🛡️**
Schaltet das Beitritts-Gate für diesen Server aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate disable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate disable`

#### `f.joingate enable`
**🛡️ joingate enable 🛡️**
Schaltet das Beitritts-Gate für diesen Server ein.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate enable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate enable`

#### `f.joingate holdrole`
**🛡️ joingate holdrole 🛡️**
Legt die Quarantäne-Rolle für festgehaltene Mitglieder fest.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate holdrole [role]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate holdrole [role]` (leer → Panel/Verwendung öffnet sich)
  - `role`: Das freizugebende festgehaltene Mitglied

#### `f.joingate holds`
**🛡️ joingate holds 🛡️**
Listet die derzeit durch das Beitritts-Gate festgehaltenen Mitglieder.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate holds ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate holds`

#### `f.joingate pattern`
**🛡️ joingate pattern 🛡️**
Fügt blockierte Namensmuster hinzu, entfernt sie oder zeigt sie an.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate pattern [action] [pattern]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate pattern [action: Muster hinzufügen|Muster entfernen|Muster anzeigen] [pattern]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Namensmuster hinzufügen, entfernen oder anzeigen
  - `pattern`: Namepattern zum Hinzufügen oder Entfernen

#### `f.joingate release`
**🛡️ joingate release 🛡️**
Gibt ein festgehaltenes Mitglied aus dem Beitritts-Gate frei.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate release [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate release [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: Das freizugebende festgehaltene Mitglied

#### `f.joingate spike`
**🛡️ joingate spike 🛡️**
Schaltet den Beitritts-Spike-Schutz ein oder aus und stellt ihn ein.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate spike [action] [threshold] [window] [pause]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate spike [action: Aktivieren|Deaktivieren] [threshold] [window] [pause]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Aktiviere oder deaktiviere den Filter
  - `threshold`: Beitritte im Fenster, die eine Pause auslösen
  - `window`: Spike-Fenster in Sekunden
  - `pause`: Pausendauer in Sekunden

#### `f.joingate status`
**🛡️ joingate status 🛡️**
Zeigt die aktuellen Beitritts-Gate-Einstellungen.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate status ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate status`

#### `f.joingate verify`
**🛡️ joingate verify 🛡️**
Neue Mitglieder müssen einen Button im Tor-Kanal drücken.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.joingate verify [action] [channel] [role] [hold_seconds] [remind_seconds]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/joingate verify [action: Aktivieren|Deaktivieren] [channel] [role] [hold_seconds] [remind_seconds]` (leer → Panel/Verwendung öffnet sich)
  - `action`: Aktiviere oder deaktiviere den Filter
  - `channel`: Tor-Kanal, in dem der Button gepostet wird
  - `role`: Nach der Verifizierung verliehene Rolle
  - `hold_seconds`: Sekunden, die ein neues Mitglied vor dem Ablauf warten darf (0 = nie)
  - `remind_seconds`: Sekunden nach dem Beitritt für die einzige Erinnerungs-DM (0 = keine)

#### `f.joke`
**🎮 joke 🎮**
Erzählt einen zufälligen Witz.
- Syntaxformat: ```
f.joke ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **😄 Witz**
  - - Ein zufälliger Witz wurde gesendet.

#### `f.kanal`
**🔨 KANAL 🔨**
Verwaltet die Kanal-Befehle (erstellen, löschen, nuke, Slowmode)
- Basissignatur der Gruppe: ```json
f.kanal ```
- Verfügbare Unterbefehle: `kanal nuke` - Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird
`kanal olustur` - Erstellt einen neuen Textkanal auf dem Server
`kanal sil` - Löscht den angegebenen Textkanal dauerhaft
`kanal slowmode` - Stellt die Slowmode-Verzögerung des Kanals ein

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/kanal`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `kanal` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.kanal nuke`
**🔨 kanal nuke 🔨**
Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kanal nuke [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal nuke [channel]` (leer → Panel/Verwendung öffnet sich)
  - `channel`: Kanal, der zurückgesetzt werden soll (dieser Kanal, wenn leer)

#### `f.kanal olustur`
**🔨 kanal olustur 🔨**
Erstellt einen neuen Textkanal auf dem Server

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kanal [olustur|create_channel] <channel_name>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `create_channel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal olustur <channel_name>`
  - `channel_name`: Name des zu erstellenden Textkanals

#### `f.kanal sil`
**🔨 kanal sil 🔨**
Löscht den angegebenen Textkanal dauerhaft

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kanal [sil|delete_channel] <channel>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `delete_channel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal sil <channel>`
  - `channel`: Zu löschender Textkanal

#### `f.kanal slowmode`
**🔨 kanal slowmode 🔨**
Stellt die Slowmode-Verzögerung des Kanals ein

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kanal [slowmode|yavasmod|slow] [seconds=0] [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `yavasmod` `slow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kanal slowmode [seconds] [channel]` (leer → Panel/Verwendung öffnet sich)
  - `seconds`: Verzögerung in Sekunden oder 'off'
  - `channel`: Kanal, auf den die Einstellung angewendet wird (dieser Kanal, wenn leer)

#### `f.kayit`
**🔨 KAYIT 🔨**
Verwaltet die Eintrags-Befehle (Liste, Verwarnungen, Verwarnung löschen)
- Basissignatur der Gruppe: ```json
f.kayit ```
- Verfügbare Unterbefehle: `kayit liste` - Listet den Verlauf der Moderationsaktionen des Servers.
`kayit uyari-sil` - Löscht einen einzelnen Verwarnungseintrag aus dem System
`kayit uyarilar` - Listet die Verwarnungen eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/kayit`
- **Beispielergebnis (statische Fixture):**
  - **📝 Registrierung**
  - - Moderationsprotokoll-Gruppe; `kayit liste` für Verlauf und `kayit uyarilar` für Verwarnungen.

#### `f.kayit liste`
**🔨 kayit liste 🔨**
Listet den Verlauf der Moderationsaktionen des Servers.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kayit [liste|modlogs|history|modlog] [user] [limit=10] [donem=hepsi]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `modlogs` `history` `modlog`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit liste [user] [limit] [donem: 7g|30g|hepsi]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Nur Einträge dieses Mitglieds anzeigen
  - `limit`: Anzahl der anzuzeigenden Einträge (höchstens 25)
  - `donem`: Zeitraumfilter: 7g, 30g oder hepsi (alle)
- **Beispielergebnis (statische Fixture):**
  - **📜 Mod-Log — alex**
  - - **warn** • 2026-12-01 12:00
  - - › Moderator: deniz • Ziel: <@1003>
  - - › Grund: Beispielgrund
  - - Leerzustand: Keine Einträge gefunden.

#### `f.kayit uyari-sil`
**🔨 kayit uyari-sil 🔨**
Löscht einen einzelnen Verwarnungseintrag aus dem System

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kayit [uyari-sil|clearwarn] <warn_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `clearwarn`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit uyari-sil <warn_id>`
  - `warn_id`: ID der zu löschenden Warnung (#ID aus der Ausgabe von `/kayit uyarilar`)

#### `f.kayit uyarilar`
**🔨 kayit uyarilar 🔨**
Listet die Verwarnungen eines Mitglieds auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kayit [uyarilar|warns|warnlist] [user]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `warns` `warnlist`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kayit uyarilar [user]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, dessen Verwarnungen aufgelistet werden sollen (öffnet ein Auswahlpanel, wenn leer)
- **Beispielergebnis (statische Fixture):**
  - **📋 alex — Verwarnungen (1 gesamt)**
  - - **#7** — Beispielgrund
  - - › Moderator: deniz • 2026-12-01
  - - Leerzustand: Dieser Benutzer hat keine Verwarnungen.

#### `f.kick`
**🔨 kick 🔨**
Wirft ein Mitglied vom Server

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.kick [user] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/kick [user] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Vom Server zu kickendes Mitglied (öffnet ein Auswahlpanel, wenn es leer bleibt)
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben
- **Beispielergebnis (statische Fixture):**
  - **👢 Mitglied gekickt**
  - - alex wurde vom Server gekickt. Grund: Beispielgrund

#### `f.kiss`
**🎮 kiss 🎮**
Küsst jemanden.
- Syntaxformat: ```
f.kiss [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `kiss` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.language`
**⚙️ language ⚙️**
Öffnet das Sprach-Panel (nur für dich sichtbar).
- Syntaxformat: ```
f.[language|dil] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `dil`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/language`
- **Beispielergebnis (statische Fixture):**
  - **🌐 Sprache**
  - - Ihre Spracheinstellung wurde gespeichert.

#### `f.laugh`
**🎮 laugh 🎮**
Lacht.
- Syntaxformat: ```
f.laugh [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `laugh` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.leaderboard`
**⭐ LEADERBOARD ⭐**
Zeigt die XP- und Sprachzeit-Bestenlisten: /leaderboard xp oder /leaderboard voice
- Basissignatur der Gruppe: ```json
f.leaderboard ```
- Verfügbare Unterbefehle: `leaderboard voice` - Zeigt die Sprachzeit-Bestenliste.
`leaderboard xp` - Zeigt die XP-Bestenliste.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/leaderboard`
- **Beispielergebnis (statische Fixture):**
  - **🏆 Rangliste**
  - - Verwendung: `/leaderboard xp` oder `/leaderboard voice`

#### `f.leaderboard voice`
**⭐ leaderboard voice ⭐**
Zeigt die Sprachzeit-Bestenliste.
- Syntaxformat: ```
f.leaderboard voice ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/leaderboard voice`
- **Beispielergebnis (statische Fixture):**
  - **🏆 Rangliste der Sprachzeit**
  - - **#1** deniz — `12 Std. 30 Min.`
  - - **#2** alex — `9 Std. 15 Min.`
  - - **#3** mayasem — `7 Std. 05 Min.`

#### `f.leaderboard xp`
**⭐ leaderboard xp ⭐**
Zeigt die XP-Bestenliste.
- Syntaxformat: ```
f.leaderboard xp ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/leaderboard xp`
- **Beispielergebnis (statische Fixture):**
  - **🏆 XP-Rangliste**
  - - **#1** mayasem — `1.250 XP`
  - - **#2** alex — `980 XP`
  - - **#3** deniz — `640 XP`

#### `f.level`
**⭐ LEVEL ⭐**
Öffnet das Einrichtungs-Panel für Admins; das Rang-Panel für Mitglieder.
- Basissignatur der Gruppe: ```json
f.level ```
- Verfügbare Unterbefehle: `level add` - Fügt einem Mitglied manuell XP hinzu.
`level channel_remove` - Schaltet Level-up-Ankündigungen ab.
`level channel_set` - Legt den Kanal für Level-up-Ankündigungen fest.
`level ignore_add` - Nimmt einen Kanal vom XP-Gewinn aus.
`level ignore_remove` - Hebt die XP-Ausnahme eines Kanals auf.
`level multiplier_add` - Fügt einer Rolle einen XP-Multiplikator hinzu.
`level multiplier_list` - Listet die definierten XP-Multiplikatoren.
`level multiplier_remove` - Entfernt den XP-Multiplikator einer Rolle.
`level rank_bg` - Erstellt einen temporären Link, um den Hintergrund deiner Rang-Karte auf der Website zu ändern.
`level rank_color` - Ändert die Themenfarbe deiner Rang-Karte.
`level remove` - Entfernt manuell XP von einem Mitglied.
`level reward_add` - Definiert eine Rollenbelohnung für ein Level.
`level reward_list` - Listet die definierten Level-Rollenbelohnungen.
`level reward_remove` - Entfernt die Rollenbelohnung eines Levels.
`level xp_rate_set` - Legt den XP-Bereich pro Nachricht für den Server fest.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/level`
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-System**
  - - Level-Einstellungen angezeigt.

#### `f.level add`
**⭐ level add ⭐**
Fügt einem Mitglied manuell XP hinzu.

🔒 Nur Server-Administratoren können diesen Befehl verwenden.
- Syntaxformat: ```
f.level add <member> <amount>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level add <member> <amount>`
  - `member`: Mitglied, dem XP hinzugefügt wird
  - `amount`: Hinzuzufügende XP-Menge (größer als 0)

#### `f.level channel_remove`
**⭐ level channel_remove ⭐**
Schaltet Level-up-Ankündigungen ab.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level channel_remove ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level channel_remove`

#### `f.level channel_set`
**⭐ level channel_set ⭐**
Legt den Kanal für Level-up-Ankündigungen fest.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level channel_set <channel>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level channel_set <channel>`
  - `channel`: Kanal, in dem Level-up-Nachrichten gesendet werden

#### `f.level ignore_add`
**⭐ level ignore_add ⭐**
Nimmt einen Kanal vom XP-Gewinn aus.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level [ignore_add|ignore] [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ignore`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level ignore_add [channel]` (leer → Panel/Verwendung öffnet sich)
  - `channel`: Kanal, der vom XP-Gewinn ausgenommen wird (leer = dieser Kanal)

#### `f.level ignore_remove`
**⭐ level ignore_remove ⭐**
Hebt die XP-Ausnahme eines Kanals auf.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level [ignore_remove|unignore] [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `unignore`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level ignore_remove [channel]` (leer → Panel/Verwendung öffnet sich)
  - `channel`: Kanal, dessen XP-Ausnahme entfernt wird (leer = dieser Kanal)

#### `f.level multiplier_add`
**⭐ level multiplier_add ⭐**
Fügt einer Rolle einen XP-Multiplikator hinzu.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level multiplier_add <role> <multiplier>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_add <role> <multiplier>`
  - `role`: Rolle, für die der Multiplikator gilt
  - `multiplier`: XP-Multiplikator (größer als 0, z. B. 1.5)

#### `f.level multiplier_list`
**⭐ level multiplier_list ⭐**
Listet die definierten XP-Multiplikatoren.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level multiplier_list ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_list`

#### `f.level multiplier_remove`
**⭐ level multiplier_remove ⭐**
Entfernt den XP-Multiplikator einer Rolle.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level multiplier_remove <role>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level multiplier_remove <role>`
  - `role`: Rolle, deren Multiplikator entfernt wird

#### `f.level rank_bg`
**⭐ level rank_bg ⭐**
Erstellt einen temporären Link, um den Hintergrund deiner Rang-Karte auf der Website zu ändern.
- Syntaxformat: ```
f.level rank_bg ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level rank_bg`

#### `f.level rank_color`
**⭐ level rank_color ⭐**
Ändert die Themenfarbe deiner Rang-Karte.
- Syntaxformat: ```
f.level rank_color <hex_code>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level rank_color <hex_code>`
  - `hex_code`: HEX-Code der Themenfarbe (z. B. #FF5733 oder #F53)

#### `f.level remove`
**⭐ level remove ⭐**
Entfernt manuell XP von einem Mitglied.

🔒 Nur Server-Administratoren können diesen Befehl verwenden.
- Syntaxformat: ```
f.level remove <member> <amount>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level remove <member> <amount>`
  - `member`: Mitglied, von dem XP entfernt wird
  - `amount`: Zu entfernende XP-Menge (größer als 0)

#### `f.level reward_add`
**⭐ level reward_add ⭐**
Definiert eine Rollenbelohnung für ein Level.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level [reward_add|add_reward|reward] [level] [role]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `add_reward` `reward`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_add [level] [role]` (leer → Panel/Verwendung öffnet sich)
  - `level`: Level, auf dem die Belohnung vergeben wird
  - `role`: Rolle, die auf diesem Level vergeben wird
- **Beispielergebnis (statische Fixture):**
  - **Belohnungsrolle gesetzt**
  - - Die Belohnung für Level **10** wurde auf <@&4003> gesetzt.

#### `f.level reward_list`
**⭐ level reward_list ⭐**
Listet die definierten Level-Rollenbelohnungen.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level [reward_list|rewards] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `rewards`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_list`
- **Beispielergebnis (statische Fixture):**
  - **Level-Belohnungsrollen**
  - - • **Level 10** ➡️ <@&4003>
  - - • **Level 20** ➡️ <@&4002>

#### `f.level reward_remove`
**⭐ level reward_remove ⭐**
Entfernt die Rollenbelohnung eines Levels.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level [reward_remove|remove_reward] [level]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `remove_reward`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level reward_remove [level]` (leer → Panel/Verwendung öffnet sich)
  - `level`: Level, dessen Belohnung entfernt wird
- **Beispielergebnis (statische Fixture):**
  - **Belohnungsrolle entfernt**
  - - Die für Level **10** definierte Belohnungsrolle wurde gelöscht.

#### `f.level xp_rate_set`
**⭐ level xp_rate_set ⭐**
Legt den XP-Bereich pro Nachricht für den Server fest.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.level xp_rate_set <min_xp> <max_xp>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/level xp_rate_set <min_xp> <max_xp>`
  - `min_xp`: Mindest-XP pro Nachricht
  - `max_xp`: Maximal-XP pro Nachricht

#### `f.lick`
**🎮 lick 🎮**
Leckt jemanden ab.
- Syntaxformat: ```
f.lick [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `lick` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.log`
**⚙️ LOG ⚙️**
Öffnet das Log-System-Panel. Kanäle & Schalter gibt es auch im Web-Panel.
- Basissignatur der Gruppe: ```json
f.log ```
- Verfügbare Unterbefehle: `log app` - Schalter für Bewerbungs-Logs (Unterbefehle: accept/create/reject).
`log invite` - Schalter für Einladungs-Logs (Unterbefehle: create/use).
`log mod` - Schalter für Moderatoren-Logs (Unterbefehle: channel/msg/role).
`log oda` - Schalter für Raum-Logs (Unterbefehle: create/delete/update).
`log role` - Schalter für Rollen-Logs (Unterbefehle: add/remove).
`log server` - Schalter für Server-Logs (Unterbefehle: emoji/perm/role/update).
`log set` - Legt den Kanal für einen Log-Typ fest (Typen: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
`log text` - Schalter für Nachrichten-Logs (Unterbefehle: delete/edit).
`log ticket` - Schalter für Ticket-Logs (Unterbefehle: close/create).
`log voice` - Schalter für Voice-Logs (Unterbefehle: camera/join/stream/switch).
`log warn` - Schalter für Verwarnungs-Logs (Unterbefehle: add/remove).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `log` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.log app`
**⚙️ LOG APP ⚙️**
Schalter für Bewerbungs-Logs (Unterbefehle: accept/create/reject).
- Basissignatur der Gruppe: ```json
f.log app ```
- Verfügbare Unterbefehle: `log app accept` - Bewerbung angenommen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log app create` - Bewerbung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log app reject` - Bewerbung abgelehnt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log app accept`
**⚙️ log app accept ⚙️**
Bewerbung angenommen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log app accept <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log app create`
**⚙️ log app create ⚙️**
Bewerbung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log app create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log app reject`
**⚙️ log app reject ⚙️**
Bewerbung abgelehnt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log app reject <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log invite`
**⚙️ LOG INVITE ⚙️**
Schalter für Einladungs-Logs (Unterbefehle: create/use).
- Basissignatur der Gruppe: ```json
f.log invite ```
- Verfügbare Unterbefehle: `log invite create` - Einladung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log invite use` - Einladung verwendet: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log invite create`
**⚙️ log invite create ⚙️**
Einladung erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log invite create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log invite use`
**⚙️ log invite use ⚙️**
Einladung verwendet: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log invite use <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod`
**⚙️ LOG MOD ⚙️**
Schalter für Moderatoren-Logs (Unterbefehle: channel/msg/role).
- Basissignatur der Gruppe: ```json
f.log mod ```
- Verfügbare Unterbefehle: `log mod avatar` - Keine Beschreibung.
`log mod channel` - Team-Kanal erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log mod msg` - Team löscht die Nachricht einer anderen Person: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log mod nick` - Keine Beschreibung.
`log mod role` - Team vergibt/entfernt eine Rolle: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log mod thread` - Keine Beschreibung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log mod avatar`
**⚙️ log mod avatar ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.log mod avatar <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod channel`
**⚙️ log mod channel ⚙️**
Team-Kanal erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log mod channel <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod msg`
**⚙️ log mod msg ⚙️**
Team löscht die Nachricht einer anderen Person: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log mod msg <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod nick`
**⚙️ log mod nick ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.log mod nick <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod role`
**⚙️ log mod role ⚙️**
Team vergibt/entfernt eine Rolle: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log mod role <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log mod thread`
**⚙️ log mod thread ⚙️**
Keine umfassende Beschreibung vorhanden.
- Syntaxformat: ```
f.log mod thread <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log oda`
**⚙️ LOG ODA ⚙️**
Schalter für Raum-Logs (Unterbefehle: create/delete/update).
- Basissignatur der Gruppe: ```json
f.log oda ```
- Verfügbare Unterbefehle: `log oda create` - Raum erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log oda delete` - Raum gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log oda update` - Raum aktualisiert: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log oda create`
**⚙️ log oda create ⚙️**
Raum erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log oda create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log oda delete`
**⚙️ log oda delete ⚙️**
Raum gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log oda delete <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log oda update`
**⚙️ log oda update ⚙️**
Raum aktualisiert: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log oda update <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log role`
**⚙️ LOG ROLE ⚙️**
Schalter für Rollen-Logs (Unterbefehle: add/remove).
- Basissignatur der Gruppe: ```json
f.log role ```
- Verfügbare Unterbefehle: `log role add` - Rolle vergeben: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log role remove` - Rolle entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log role add`
**⚙️ log role add ⚙️**
Rolle vergeben: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log role add <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log role remove`
**⚙️ log role remove ⚙️**
Rolle entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log role remove <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server`
**⚙️ LOG SERVER ⚙️**
Schalter für Server-Logs (Unterbefehle: emoji/perm/role/update).
- Basissignatur der Gruppe: ```json
f.log server ```
- Verfügbare Unterbefehle: `log server emoji` - Emoji hinzugefügt/entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log server perm` - Kanal-Berechtigungsänderungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log server role` - Server-Rolle erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log server update` - Server-Einstellungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log server emoji`
**⚙️ log server emoji ⚙️**
Emoji hinzugefügt/entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log server emoji <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server perm`
**⚙️ log server perm ⚙️**
Kanal-Berechtigungsänderungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log server perm <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server role`
**⚙️ log server role ⚙️**
Server-Rolle erstellt/gelöscht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log server role <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log server update`
**⚙️ log server update ⚙️**
Server-Einstellungen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log server update <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log set`
**⚙️ log set ⚙️**
Legt den Kanal für einen Log-Typ fest (Typen: mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role).
- Syntaxformat: ```
f.log set <log_type> <channel>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - ✅ **Mod-Log**-Kanal erfolgreich auf <#2003> eingestellt.
  - - Typ: mod (Mod) → Kanal: #mod-log

#### `f.log text`
**⚙️ LOG TEXT ⚙️**
Schalter für Nachrichten-Logs (Unterbefehle: delete/edit).
- Basissignatur der Gruppe: ```json
f.log text ```
- Verfügbare Unterbefehle: `log text delete` - Gelöschte Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log text edit` - Bearbeitete Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log text delete`
**⚙️ log text delete ⚙️**
Gelöschte Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log text delete <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log text edit`
**⚙️ log text edit ⚙️**
Bearbeitete Nachricht: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log text edit <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log ticket`
**⚙️ LOG TICKET ⚙️**
Schalter für Ticket-Logs (Unterbefehle: close/create).
- Basissignatur der Gruppe: ```json
f.log ticket ```
- Verfügbare Unterbefehle: `log ticket close` - Ticket geschlossen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log ticket create` - Ticket erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log ticket close`
**⚙️ log ticket close ⚙️**
Ticket geschlossen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log ticket close <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log ticket create`
**⚙️ log ticket create ⚙️**
Ticket erstellt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log ticket create <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice`
**⚙️ LOG VOICE ⚙️**
Schalter für Voice-Logs (Unterbefehle: camera/join/stream/switch).
- Basissignatur der Gruppe: ```json
f.log voice ```
- Verfügbare Unterbefehle: `log voice camera` - Kamera: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log voice join` - Sprachkanal betreten/verlassen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log voice stream` - Stream: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log voice switch` - Kanal gewechselt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log voice camera`
**⚙️ log voice camera ⚙️**
Kamera: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log voice camera <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice join`
**⚙️ log voice join ⚙️**
Sprachkanal betreten/verlassen: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log voice join <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice stream`
**⚙️ log voice stream ⚙️**
Stream: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log voice stream <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log voice switch`
**⚙️ log voice switch ⚙️**
Kanal gewechselt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log voice switch <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log warn`
**⚙️ LOG WARN ⚙️**
Schalter für Verwarnungs-Logs (Unterbefehle: add/remove).
- Basissignatur der Gruppe: ```json
f.log warn ```
- Verfügbare Unterbefehle: `log warn add` - Verwarnung hinzugefügt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
`log warn remove` - Verwarnung entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*

#### `f.log warn add`
**⚙️ log warn add ⚙️**
Verwarnung hinzugefügt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log warn add <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.log warn remove`
**⚙️ log warn remove ⚙️**
Verwarnung entfernt: Schalter ein-/ausschalten. Akzeptierte Werte: `on`/`off`.
- Syntaxformat: ```
f.log warn remove <state>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.love`
**🎮 love 🎮**
Misst die Liebe zwischen zwei Nutzern.
- Syntaxformat: ```
f.love [user] [user2]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `love` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.market`
**💰 MARKET 💰**
Listet die Gegenstände im Wirtschafts-Shop auf.
- Basissignatur der Gruppe: ```json
f.[market|shop|store] ```
- Verfügbare Unterbefehle: `market buy` - Kauft einen Gegenstand im Shop.
`market sell` - Verkauft einen Gegenstand aus deinem Inventar.

- Kurzform-Aliase: `shop` `store`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/market`
- **Beispielergebnis (statische Fixture):**
  - **🛒 Server-Shop**
  - - Kaufe Ausrüstung, Schilde, Perks und mehr.
  - - Fishing Rod 🎣 — 500 Münzen (`ID: fishing_rod`)
  - - Steel Pickaxe ⛏️ — 2.000 Münzen (`ID: pickaxe`)
  - - Gold Bank Card 💳 — 3.000 Münzen (`ID: bank_card`)

#### `f.market buy`
**💰 market buy 💰**
Kauft einen Gegenstand im Shop.
- Syntaxformat: ```
f.market buy [esya]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/market buy [esya]` (leer → Panel/Verwendung öffnet sich)
  - `esya`: Zu kaufender Gegenstand (ID aus der Marktliste; z. B. fishing_rod)
- **Beispielergebnis (statische Fixture):**
  - **🛒 Kauf abgeschlossen**
  - - **Fishing Rod 🎣** gekauft.
  - - 🪙 Brieftasche: `750` Münzen

#### `f.market sell`
**💰 market sell 💰**
Verkauft einen Gegenstand aus deinem Inventar.
- Syntaxformat: ```
f.market sell [esya] [adet=1]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/market sell [esya] [adet]` (leer → Panel/Verwendung öffnet sich)
  - `esya`: Zu verkaufender Gegenstand
  - `adet`: Zu verkaufende Menge: Zahl oder all

#### `f.meme`
**🎮 meme 🎮**
Holt ein zufälliges Meme von Reddit.
- Syntaxformat: ```
f.meme ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/meme`
- **Beispielergebnis (statische Fixture):**
  - **😂 Meme**
  - - Ein zufälliges Meme wurde gesendet.

#### `f.mock`
**🎮 mock 🎮**
Macht sich über eine Nachricht lustig.
- Syntaxformat: ```
f.mock [message]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `mock` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.modlogs`
**🔨 modlogs 🔨**
Legacy-Prefix-Alias für `/kayit liste` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[modlogs|history|modlog] [user] [limit=10] [donem=hepsi]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `history` `modlog`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📜 Mod-Log — alex**
  - - **warn** • 2026-12-01 12:00
  - - › Moderator: deniz • Ziel: <@1003>
  - - › Grund: Beispielgrund
  - - Leerzustand: Keine Einträge gefunden.

#### `f.modpanel`
**🔨 modpanel 🔨**
Öffnet das Moderator-Steuerungspanel mit Schaltflächen

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[modpanel|mod_panel] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `mod_panel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/modpanel`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderator-Kontrollpanel**
  - - Button-Panel geöffnet; Aktionen laufen über Mitgliederauswahl und Bestätigung.

#### `f.nsfw`
**🔞 NSFW 🔞**
Gruppiert die 18+-Inhalts-Befehle; alle geben eine scherzhafte Antwort zurück
- Basissignatur der Gruppe: ```json
f.nsfw ```
- Verfügbare Unterbefehle: `nsfw bdsm` - Fordert die Kategorie BDSM an (gibt eine scherzhafte Antwort zurück)
`nsfw feet` - Fordert die Kategorie Füße an (gibt eine scherzhafte Antwort zurück)
`nsfw hentai` - Fordert die Kategorie Hentai an (gibt eine scherzhafte Antwort zurück)
`nsfw rule34` - Sucht nach rule34 (gibt eine scherzhafte Antwort zurück)

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/nsfw`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `nsfw` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.nsfw bdsm`
**🔞 nsfw bdsm 🔞**
Fordert die Kategorie BDSM an (gibt eine scherzhafte Antwort zurück)
- Syntaxformat: ```
f.nsfw bdsm ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/nsfw bdsm`

#### `f.nsfw feet`
**🔞 nsfw feet 🔞**
Fordert die Kategorie Füße an (gibt eine scherzhafte Antwort zurück)
- Syntaxformat: ```
f.nsfw feet ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/nsfw feet`

#### `f.nsfw hentai`
**🔞 nsfw hentai 🔞**
Fordert die Kategorie Hentai an (gibt eine scherzhafte Antwort zurück)
- Syntaxformat: ```
f.nsfw hentai ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/nsfw hentai`

#### `f.nsfw rule34`
**🔞 nsfw rule34 🔞**
Sucht nach rule34 (gibt eine scherzhafte Antwort zurück)
- Syntaxformat: ```
f.nsfw rule34 ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/nsfw rule34`

#### `f.nuke`
**🔨 nuke 🔨**
Setzt einen Kanal zurück, indem er geklont und der alte gelöscht wird

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.nuke [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **☢️ Kanal neu erstellt**
  - - Der Kanal #genel wurde gelöscht und neu erstellt.

#### `f.oneripanel`
**💡 oneripanel 💡**
Öffnet ein Panel, das ausstehende Vorschläge in einem Auswahlmenü auflistet und sie genehmigen, ablehnen oder prüfen lässt.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[oneripanel|suggestpanel] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `suggestpanel`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `oneripanel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.owner`
**⚙️ OWNER ⚙️**
Admin-Befehle des Bot-Besitzers (Wirtschafts-Guthaben, Sperren).
- Basissignatur der Gruppe: ```json
f.owner ```
- Verfügbare Unterbefehle: `owner ban` - Bant oder entbannt einen Nutzer im Economy- oder Bot-System.
`owner eco-give` - Fügt einem Benutzer Wirtschafts-Guthaben hinzu.
`owner eco-take` - Entfernt Wirtschafts-Guthaben von einem Benutzer.
`owner intent-summary` - Zeigt die häufigsten verpassten Absichten aus Phase 0 (nur Eigentümer).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/owner`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `owner` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.owner ban`
**⚙️ owner ban ⚙️**
Bant oder entbannt einen Nutzer im Economy- oder Bot-System.
- Syntaxformat: ```
f.owner ban [target] [system=eco] [action=ban]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/owner ban [target] [system: eco|bot] [action: ban|unban]` (leer → Panel/Verwendung öffnet sich)
  - `target`: Zielbenutzer (vom Server auswählen)
  - `system`: Ban-System: eco oder bot
  - `action`: ban oder unban

#### `f.owner eco-give`
**⚙️ owner eco-give ⚙️**
Fügt einem Benutzer Wirtschafts-Guthaben hinzu.
- Syntaxformat: ```
f.owner [eco-give|ecogive|mint] [target] [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ecogive` `mint`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/owner eco-give [target] [amount]` (leer → Panel/Verwendung öffnet sich)
  - `target`: Zielbenutzer (vom Server auswählen)
  - `amount`: Hinzuzufügender Betrag (ganze Zahl größer als 0)

#### `f.owner eco-take`
**⚙️ owner eco-take ⚙️**
Entfernt Wirtschafts-Guthaben von einem Benutzer.
- Syntaxformat: ```
f.owner [eco-take|ecotake] [target] [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ecotake`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/owner eco-take [target] [amount]` (leer → Panel/Verwendung öffnet sich)
  - `target`: Zielbenutzer (vom Server auswählen)
  - `amount`: Zu entfernender Betrag (ganze Zahl größer als 0)

#### `f.owner intent-summary`
**⚙️ owner intent-summary ⚙️**
Zeigt die häufigsten verpassten Absichten aus Phase 0 (nur Eigentümer).
- Syntaxformat: ```
f.owner intent-summary ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/owner intent-summary`

#### `f.owners`
**🔧 owners 🔧**
Listet die Bot-Besitzer auf.
- Syntaxformat: ```
f.owners ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `owners` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.ozelkomut`
**⌨️ OZELKOMUT ⌨️**
Definiert statische Antwort-Auslöser (nur Präfix, niemals Slash-Befehle); verwalte sie mit ekle, sil und liste. Variablen: {user} (Mitgliedserwähnung), {username} (Anzeigename), {server} (Servername), {channel} (Kanalerwähnung), {args} (was nach dem Auslöser getippt wird). Unbekannte Platzhalter bleiben wörtlich.
- Basissignatur der Gruppe: ```json
f.ozelkomut ```
- Verfügbare Unterbefehle: `ozelkomut ekle` - Definiert eine statische Antwort für ein Präfix-Auslösewort.
`ozelkomut liste` - Listet die auf diesem Server definierten statischen Antwort-Auslöser.
`ozelkomut sil` - Löscht einen statischen Antwort-Auslöser von diesem Server.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ozelkomut`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `ozelkomut` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.ozelkomut ekle`
**⌨️ ozelkomut ekle ⌨️**
Definiert eine statische Antwort für ein Präfix-Auslösewort.
- Syntaxformat: ```
f.ozelkomut ekle <trigger> [rest]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ozelkomut ekle <trigger> [rest]` (leer → Panel/Verwendung öffnet sich)
  - `trigger`: …
  - `rest`: …

#### `f.ozelkomut liste`
**⌨️ ozelkomut liste ⌨️**
Listet die auf diesem Server definierten statischen Antwort-Auslöser.
- Syntaxformat: ```
f.ozelkomut liste ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ozelkomut liste`

#### `f.ozelkomut sil`
**⌨️ ozelkomut sil ⌨️**
Löscht einen statischen Antwort-Auslöser von diesem Server.
- Syntaxformat: ```
f.ozelkomut sil <trigger>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ozelkomut sil <trigger>`
  - `trigger`: …

#### `f.panel`
**🧭 panel 🧭**
Zeigt die Web-Panel-(Dashboard-)Adresse.
- Syntaxformat: ```
f.panel ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/panel`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `panel` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.panel-permission`
**🛡️ PANEL-PERMISSION 🛡️**
Verwaltet die Zugriffsberechtigungen fürs Webpanel (prefix).
- Basissignatur der Gruppe: ```json
f.[panel-permission|panel-yetki] ```
- Verfügbare Unterbefehle: `panel-permission add` - Englischer Prefix-Alias für `/yetki panel-ekle`; altes `f.panel-yetki ekle` bleibt.
`panel-permission list` - Englischer Prefix-Alias für `/yetki panel-liste`; altes `f.panel-yetki listele` bleibt.
`panel-permission remove` - Englischer Prefix-Alias für `/yetki panel-sil`; altes `f.panel-yetki sil` bleibt.

- Kurzform-Aliase: `panel-yetki`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `panel-permission` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.panel-permission add`
**🛡️ panel-permission add 🛡️**
Englischer Prefix-Alias für `/yetki panel-ekle`; altes `f.panel-yetki ekle` bleibt.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.panel-permission [add|ekle] <hedef> [seviye=read]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ekle`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission list`
**🛡️ panel-permission list 🛡️**
Englischer Prefix-Alias für `/yetki panel-liste`; altes `f.panel-yetki listele` bleibt.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.panel-permission [list|listele] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `listele`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.panel-permission remove`
**🛡️ panel-permission remove 🛡️**
Englischer Prefix-Alias für `/yetki panel-sil`; altes `f.panel-yetki sil` bleibt.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.panel-permission [remove|sil] <hedef>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `sil`
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.panic-lock`
**🛡️ panic-lock 🛡️**
Sperrt diesen Server sofort panik (nur Besitzer).
- Syntaxformat: ```
f.panic-lock ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/panic-lock`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `panic-lock` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.panic-unlock`
**🛡️ panic-unlock 🛡️**
Hebt die Panik-Sperre auf (nur Besitzer).
- Syntaxformat: ```
f.panic-unlock ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/panic-unlock`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `panic-unlock` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.pat`
**🎮 pat 🎮**
Tätschelt jemanden.
- Syntaxformat: ```
f.pat [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `pat` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.pay`
**💰 pay 💰**
Sendet Geld an ein anderes Mitglied.
- Syntaxformat: ```
f.[pay|give] [kullanici] [miktar]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `give`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/pay [kullanici] [miktar]` (leer → Panel/Verwendung öffnet sich)
  - `kullanici`: Mitglied, an das Geld gesendet wird
  - `miktar`: Zu sendender Münzbetrag
- **Beispielergebnis (statische Fixture):**
  - **💸 Zahlung gesendet**
  - - Der Betrag wurde an den anderen Nutzer überwiesen.

#### `f.perk`
**💰 PERK 💰**
Verwaltet deine gekauften Wirtschafts-Vorteile.
- Basissignatur der Gruppe: ```json
f.perk ```
- Verfügbare Unterbefehle: `perk color` - Ändert die Farbe deiner obersten Rolle.
`perk title` - Passt deinen Kontotitel an.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/perk`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `perk` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.perk color`
**💰 perk color 💰**
Ändert die Farbe deiner obersten Rolle.
- Syntaxformat: ```
f.perk color [renk]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/perk color [renk]` (leer → Panel/Verwendung öffnet sich)
  - `renk`: Neue Farbe, z. B. #ff0000

#### `f.perk title`
**💰 perk title 💰**
Passt deinen Kontotitel an.
- Syntaxformat: ```
f.perk title [baslik]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/perk title [baslik]` (leer → Panel/Verwendung öffnet sich)
  - `baslik`: Titel, der auf dem Guthaben-Embed angezeigt wird (max. 50 Zeichen)

#### `f.ping`
**🔧 ping 🔧**
Misst die Antwortlatenz des Bots.
- Syntaxformat: ```
f.ping ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ping`
- **Beispielergebnis (statische Fixture):**
  - **🏓 Pong!**
  - - Bot-Latenz: `42 ms`

#### `f.poke`
**🎮 poke 🎮**
Stupst jemanden an.
- Syntaxformat: ```
f.poke [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `poke` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.poll`
**📊 POLL 📊**
Abstimmung per Schaltfläche: Frage | Option1 | Option2 (optionale Dauer davor).
- Basissignatur der Gruppe: ```json
f.[poll|anket] [text]```
- Verfügbare Unterbefehle: `poll end` - Beendet oder bricht eine aktive Umfrage frühzeitig ab (Ersteller oder Moderatoren).
`poll list` - Listet die aktiven Umfragen auf diesem Server.

- Kurzform-Aliase: `anket`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/poll [text]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `poll` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.poll end`
**📊 poll end 📊**
Beendet oder bricht eine aktive Umfrage frühzeitig ab (Ersteller oder Moderatoren).
- Syntaxformat: ```
f.poll end [message_id]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/poll end [message_id]` (leer → Panel/Verwendung öffnet sich)
  - `message_id`: Nachrichten-ID der zu beendenden Umfrage

#### `f.poll list`
**📊 poll list 📊**
Listet die aktiven Umfragen auf diesem Server.
- Syntaxformat: ```
f.poll list ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/poll list`

#### `f.punch`
**🎮 punch 🎮**
Schlägt jemanden.
- Syntaxformat: ```
f.punch [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `punch` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.purge`
**🔨 purge 🔨**
Löscht massenhaft die angegebene Anzahl von Nachrichten aus dem Kanal

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.purge [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/purge [amount]` (leer → Panel/Verwendung öffnet sich)
  - `amount`: Anzahl der zu löschenden Nachrichten (1-500; öffnet ein Panel, wenn leer)
- **Beispielergebnis (statische Fixture):**
  - **🧹 Aufräumen fertig**
  - - 25 Nachrichten wurden in #genel gelöscht.

#### `f.quote`
**🎮 quote 🎮**
Verwandelt eine beantwortete Nachricht in eine elegante Zitatkarte.
- Syntaxformat: ```
f.quote [link]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/quote [link]` (leer → Panel/Verwendung öffnet sich)
  - `link`: Link zur zu zitierenden Nachricht (optional)
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `quote` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.rage`
**🎮 RAGE 🎮**
Gibt einem Nutzer Ragebait-Punkte.
- Basissignatur der Gruppe: ```json
f.[rage|ragebait|rb] [member] [amount=5]```
- Verfügbare Unterbefehle: `rage add` - Fügt einem Nutzer Ragebait-Punkte hinzu.
`rage list` - Listet die konfigurierten Elemente auf.
`rage remove` - Entfernt Ragebait-Punkte von einem Nutzer.
`rage set` - Setzt die Ragepunkte eines Mitglieds auf den angegebenen Wert.

- Kurzform-Aliase: `ragebait` `rb`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/rage [member] [amount]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `rage` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.rage add`
**🎮 rage add 🎮**
Fügt einem Nutzer Ragebait-Punkte hinzu.
- Syntaxformat: ```
f.rage [add|ver] [member] [amount=5]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ver`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage add <uye> [miktar]` (leer → Panel/Verwendung öffnet sich)
  - `uye`: Mitglied, das Punkte erhält
  - `miktar`: Punkte, die hinzugefügt werden, Standard 5

#### `f.rage list`
**🎮 rage list 🎮**
Listet die konfigurierten Elemente auf.
- Syntaxformat: ```
f.rage list ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage list`

#### `f.rage remove`
**🎮 rage remove 🎮**
Entfernt Ragebait-Punkte von einem Nutzer.
- Syntaxformat: ```
f.rage remove [member] [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage remove <uye> <miktar>`
  - `uye`: Mitglied, das Punkte verliert
  - `miktar`: Punkte, die entfernt werden

#### `f.rage set`
**🎮 rage set 🎮**
Setzt die Ragepunkte eines Mitglieds auf den angegebenen Wert.
- Syntaxformat: ```
f.rage set [member] [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rage set <uye> <miktar>`
  - `uye`: Mitglied, dessen Punkte gesetzt werden
  - `miktar`: Der neue Punktewert

#### `f.rank`
**⭐ rank ⭐**
Zeigt die Level-Karte eines Mitglieds.
- Syntaxformat: ```
f.rank [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rank [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: Mitglied, dessen Levelkarte angezeigt wird (leer = du)
- **Beispielergebnis (statische Fixture):**
  - **⭐ Level-Karte**
  - - alex — Level 4
  - - XP-Fortschritt: `320 / 500 XP — 180 übrig`

#### `f.rep`
**🏅 REP 🏅**
Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`
- Basissignatur der Gruppe: ```json
f.rep [member]```
- Verfügbare Unterbefehle: `rep count` - Show a member's rep total.
`rep leaderboard` - Show the rep leaderboard.
`rep reward_add` - Set a rep threshold role reward (Manage Server).
`rep reward_list` - List rep threshold role rewards (Manage Server).
`rep reward_remove` - Remove a rep threshold role reward (Manage Server).

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/rep [member]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `rep` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.rep count`
**🏅 rep count 🏅**
Show a member's rep total. Usage: `{prefix}rep count [@member]`
- Syntaxformat: ```
f.rep count [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rep count [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: …

#### `f.rep leaderboard`
**🏅 rep leaderboard 🏅**
Show the rep leaderboard. Usage: `{prefix}rep leaderboard`
- Syntaxformat: ```
f.rep leaderboard ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rep leaderboard`

#### `f.rep reward_add`
**🏅 rep reward_add 🏅**
Set a rep threshold role reward. Usage: `{prefix}rep reward_add <threshold> <@role>`
- Syntaxformat: ```
f.rep reward_add [threshold] [role]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rep reward_add [threshold] [role]` (leer → Panel/Verwendung öffnet sich)
  - `threshold`: …
  - `role`: …

#### `f.rep reward_list`
**🏅 rep reward_list 🏅**
List the rep threshold role rewards. Usage: `{prefix}rep reward_list`
- Syntaxformat: ```
f.rep reward_list ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rep reward_list`

#### `f.rep reward_remove`
**🏅 rep reward_remove 🏅**
Remove a rep threshold role reward. Usage: `{prefix}rep reward_remove <threshold>`
- Syntaxformat: ```
f.rep reward_remove [threshold]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rep reward_remove [threshold]` (leer → Panel/Verwendung öffnet sich)
  - `threshold`: …

#### `f.restore`
**🛡️ restore 🛡️**
Erstellt gelöschte Rollen, Kategorien und Kanäle aus dem Snapshot neu (nur Serverinhaber).
- Syntaxformat: ```
f.restore ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/restore`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `restore` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.roll`
**🎮 roll 🎮**
Würfelt.
- Syntaxformat: ```
f.[roll|dice] [sides=6]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `dice`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/roll [yuz]` (leer → Panel/Verwendung öffnet sich)
  - `yuz`: Anzahl der Würfelseiten, mindestens 2 (Standard 6)
- **Beispielergebnis (statische Fixture):**
  - **🎲 Würfel**
  - - **42** gewürfelt.

#### `f.room-setup`
**🎙️ room-setup 🎙️**
Richtet das System für private Sprachräume ein.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[room-setup|oda|oda-kurulum] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `oda` `oda-kurulum`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎙️ Einrichtung privater Voice-Räume**
  - - Verwende **Schnelleinrichtung**, um die erforderliche Kategorie und den Kanal sofort zu erstellen.
  - - Um einen vorhandenen Voice-Kanal zu konfigurieren, verwende die Schaltfläche **Vorhandenen Kanal setzen**.
  - - Schnelleinrichtung: Die Kategorie und der Hub-Kanal `➕ Raum erstellen` werden automatisch erstellt.
  - - Vorhandener Kanal: Du kannst einen fertigen Voice-Kanal als Hub auswählen.
  - - ✅ Benutzerdefinierte Einrichtung abgeschlossen!

#### `f.rps`
**🎮 rps 🎮**
Spielt Schere-Stein-Papier.
- Syntaxformat: ```
f.rps [choice]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/rps <secim: Stein 🪨|Papier 📄|Schere ✂️>`
  - `secim`: Deine Wahl
- **Beispielergebnis (statische Fixture):**
  - **✂️ Schere Stein Papier**
  - - Sie haben gewonnen!

#### `f.say`
**🎮 say 🎮**
Lässt den Bot etwas sagen.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.say [target] [message]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/say <mesaj> [hedef]` (leer → Panel/Verwendung öffnet sich)
  - `mesaj`: Der Nachrichtentext, der gesendet wird
  - `hedef`: Sendet die Nachricht mit Name und Avatar dieses Mitglieds
- **Beispielergebnis (statische Fixture):**
  - **💬 Nachricht**
  - - Ihr Text wurde in den Kanal gepostet.

#### `f.ses`
**🔨 SES 🔨**
Verwaltet die Sprachkanal-Befehle (Stummschalten, Taubstellen, Verschieben usw.)
- Basissignatur der Gruppe: ```json
f.ses ```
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
  - - `ses` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.ses deafen`
**🔨 ses deafen 🔨**
Stellt ein Mitglied in einem Sprachkanal taub

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ses [deafen|vdeafen] <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `vdeafen`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses deafen <user> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das taub geschaltet werden soll
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ses disconnect`
**🔨 ses disconnect 🔨**
Trennt ein Mitglied von seinem Sprachkanal

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ses [disconnect|vdisconnect] <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `vdisconnect`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses disconnect <user> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das vom Sprachkanal getrennt werden soll
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ses move`
**🔨 ses move 🔨**
Verschiebt ein Mitglied in einen anderen Sprachkanal

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ses [move|vmove] <user> <channel> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `vmove`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses move <user> <channel> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das verschoben werden soll
  - `channel`: Zielsprachkanal
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ses mute`
**🔨 ses mute 🔨**
Stellt ein Mitglied in einem Sprachkanal stumm

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ses [mute|vmute] <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `vmute`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses mute <user> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das im Sprachkanal stumm geschaltet werden soll
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ses undeafen`
**🔨 ses undeafen 🔨**
Hebt die Taubstellung eines Mitglieds im Sprachkanal auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ses [undeafen|vundeafen] <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `vundeafen`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses undeafen <user> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, dessen Taubschaltung entfernt wird
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.ses unmute`
**🔨 ses unmute 🔨**
Hebt die Stummschaltung eines Mitglieds im Sprachkanal auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ses [unmute|vunmute] <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `vunmute`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ses unmute <user> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, dessen Stummschaltung im Sprachkanal entfernt wird
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben

#### `f.setup`
**⚙️ SETUP ⚙️**
Öffnet die Server-Einrichtung. Viele Einstellungen gibt es auch im Web-Panel.
- Basissignatur der Gruppe: ```json
f.setup ```
- Verfügbare Unterbefehle: `setup sync-roles` - Synchronisiert die Mitgliederrollen mit der Datenbank.
`setup welcome-card` - Lädt den Hintergrund der Willkommens-/Abschiedskarte mit einem Einmal-Token aus dem Webpanel hoch.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/setup`
- **Beispielergebnis (statische Fixture):**
  - **⚙️ Kumiho System-Einrichtungsmenü**
  - - Wählen Sie ein System, um seine Einstellungen zu öffnen.

#### `f.setup sync-roles`
**⚙️ setup sync-roles ⚙️**
Synchronisiert die Mitgliederrollen mit der Datenbank.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.setup sync-roles ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/setup sync-roles`

#### `f.setup welcome-card`
**⚙️ setup welcome-card ⚙️**
Lädt den Hintergrund der Willkommens-/Abschiedskarte mit einem Einmal-Token aus dem Webpanel hoch.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.setup welcome-card <token> [image (upload a file)]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/setup welcome-card <token> [image]` (leer → Panel/Verwendung öffnet sich)
  - `token`: Einmal-Token aus dem Webpanel (Einstellungen -> Willkommen)
  - `image`: Hintergrundbild (PNG, JPG, WEBP oder GIF, bis 5MB)

#### `f.slap`
**🎮 slap 🎮**
Ohrfeigt jemanden.
- Syntaxformat: ```
f.slap [member] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `slap` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.slowmode`
**🔨 slowmode 🔨**
Stellt die Slowmode-Verzögerung des Kanals ein

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[slowmode|yavasmod|slow] [seconds=0] [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `yavasmod` `slow`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⏳ Langsamer Modus an**
  - - Nachrichtenintervall in #genel jetzt 5 Sekunden.

#### `f.snapshot`
**🛡️ snapshot 🛡️**
Speichert ein Wiederherstellungsbild der Serverstruktur (nur Serverinhaber).
- Syntaxformat: ```
f.snapshot ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/snapshot`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `snapshot` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.social`
**💰 SOCIAL 💰**
Soziale Wirtschafts-Befehle: Raub und Heirat.
- Basissignatur der Gruppe: ```json
f.social ```
- Verfügbare Unterbefehle: `social divorce` - Beendet deine Ehe.
`social marry` - Macht einem Mitglied einen Heiratsantrag.
`social rob` - Versucht, ein anderes Mitglied auszurauben.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/social`
- **Beispielergebnis (statische Fixture):**
  - **💰 Wirtschaft**
  - - `social` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.social divorce`
**💰 social divorce 💰**
Beendet deine Ehe.
- Syntaxformat: ```
f.social divorce ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social divorce`

#### `f.social marry`
**💰 social marry 💰**
Macht einem Mitglied einen Heiratsantrag.
- Syntaxformat: ```
f.social marry [kullanici]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social marry [kullanici]` (leer → Panel/Verwendung öffnet sich)
  - `kullanici`: Mitglied, dem du einen Antrag machen willst

#### `f.social rob`
**💰 social rob 💰**
Versucht, ein anderes Mitglied auszurauben.
- Syntaxformat: ```
f.social [rob|steal] [kullanici]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `steal`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/social rob [kullanici]` (leer → Panel/Verwendung öffnet sich)
  - `kullanici`: Zu beraubendes Mitglied

#### `f.softban`
**🔨 softban 🔨**
Bannt ein Mitglied, löscht seine letzten Nachrichten und hebt die Sperre sofort wieder auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.softban [user] [days=7] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🧹 Mitglied soft-gebannt**
  - - alex wurde gebannt und seine letzten Nachrichten gelöscht.

#### `f.starboard`
**⭐ STARBOARD ⭐**
Show the starboard settings. Usage: `{prefix}starboard`
- Basissignatur der Gruppe: ```json
f.starboard ```
- Verfügbare Unterbefehle: `starboard channel` - Set the starboard channel.
`starboard disable` - Disable the starboard.
`starboard threshold` - Set the ⭐ threshold.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/starboard`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `starboard` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.starboard channel`
**⭐ starboard channel ⭐**
Set the starboard channel. Usage: `{prefix}starboard channel <#channel>`
- Syntaxformat: ```
f.starboard channel <channel>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/starboard channel <channel>`
  - `channel`: …

#### `f.starboard disable`
**⭐ starboard disable ⭐**
Disable the starboard. Usage: `{prefix}starboard disable`
- Syntaxformat: ```
f.starboard disable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/starboard disable`

#### `f.starboard threshold`
**⭐ starboard threshold ⭐**
Set the ⭐ threshold. Usage: `{prefix}starboard threshold <count>`
- Syntaxformat: ```
f.starboard threshold <threshold>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/starboard threshold <threshold>`
  - `threshold`: …

#### `f.suggest`
**💡 SUGGEST 💡**
Vorschlags-System: Panel, Kanal-Einrichtung und Befehle zur Prüfung von Vorschlägen. Mit Text sendet es deinen Vorschlag ab; `/suggest` ohne Text öffnet für Admins das Einrichtungs-Panel und für Mitglieder den Nutzungshinweis.
- Basissignatur der Gruppe: ```json
f.[suggest|oneri] [text]```
- Verfügbare Unterbefehle: `suggest approve` - Genehmigt einen Vorschlag.
`suggest channel` - Legt den Kanal für Vorschläge des Servers fest.
`suggest consider` - Nimmt einen Vorschlag zur Prüfung an.
`suggest deny` - Lehnt einen Vorschlag ab.
`suggest logchannel` - Legt den Protokollkanal für Vorschlagsentscheidungen fest
`suggest send` - Reicht einen neuen Vorschlag auf dem Server ein.

- Kurzform-Aliase: `oneri`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/suggest [text]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **💡 Vorschlag**
  - - Ihr Vorschlag wurde im Vorschlagskanal gepostet.

#### `f.suggest approve`
**💡 suggest approve 💡**
Genehmigt einen Vorschlag.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.suggest approve [suggestion_id] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest approve [suggestion_id] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `suggestion_id`: Nummer des zu genehmigenden Vorschlags (Vorschläge erscheinen beim Tippen)
  - `reason`: Den Vorschlaggebern gezeigte Moderatorennotiz (optional)
- **Beispielergebnis (statische Fixture):**
  - ✅ **Vorschlagsstatus aktualisiert**
  - - Vorschlag #1 ist jetzt als **✅ Genehmigt** markiert.

#### `f.suggest channel`
**💡 suggest channel 💡**
Legt den Kanal für Vorschläge des Servers fest.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.suggest channel [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest channel [channel]` (leer → Panel/Verwendung öffnet sich)
  - `channel`: Textkanal als Vorschlagsboard
- **Beispielergebnis (statische Fixture):**
  - ✅ **Vorschlags-Kanal festgelegt**
  - - Die Vorschlags-Tafel ist jetzt der Kanal <#2001>.
  - - Kanal: <#2001>

#### `f.suggest consider`
**💡 suggest consider 💡**
Nimmt einen Vorschlag zur Prüfung an.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.suggest consider [suggestion_id] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest consider [suggestion_id] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `suggestion_id`: Nummer des zu berücksichtigenden Vorschlags
  - `reason`: Dem Vorschlaggeber gezeigte Notiz (optional)
- **Beispielergebnis (statische Fixture):**
  - ✅ **Vorschlagsstatus aktualisiert**
  - - Vorschlag #1 ist jetzt als **🔵 Wird erwogen** markiert.

#### `f.suggest deny`
**💡 suggest deny 💡**
Lehnt einen Vorschlag ab.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.suggest deny [suggestion_id] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest deny [suggestion_id] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `suggestion_id`: Nummer des abzulehnenden Vorschlags (Vorschläge erscheinen beim Tippen)
  - `reason`: Dem Vorschlaggeber gezeigter Ablehnungsgrund (optional)
- **Beispielergebnis (statische Fixture):**
  - ✅ **Vorschlagsstatus aktualisiert**
  - - Vorschlag #1 ist jetzt als **❌ Abgelehnt** markiert.

#### `f.suggest logchannel`
**💡 suggest logchannel 💡**
Legt den Protokollkanal für Vorschlagsentscheidungen fest

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.suggest logchannel [channel]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest logchannel [channel]` (leer → Panel/Verwendung öffnet sich)
  - `channel`: Textkanal für Entscheidungsprotokolle

#### `f.suggest send`
**💡 suggest send 💡**
Reicht einen neuen Vorschlag auf dem Server ein.
- Syntaxformat: ```
f.suggest [send|gonder] <metin>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `gonder`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/suggest send <metin>`
  - `metin`: Vorschlagstext
- **Beispielergebnis (statische Fixture):**
  - **✅ Dein Vorschlag wurde gesendet**
  - - Vorschlag #1 wurde im Kanal <#2001> veröffentlicht. Du kannst mit 👍 / 👎 abstimmen.

#### `f.sync`
**⚙️ sync ⚙️**
Synchronisiert die Slash-Befehle mit diesem Server.
- Syntaxformat: ```
f.sync ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/sync`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `sync` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.sync_roles`
**⚙️ sync_roles ⚙️**
Synchronisiert die Benutzerrollen mit der Datenbank (Legacy-Prefix-Weg).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[sync_roles|rol_senkronize|rolesync] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `rol_senkronize` `rolesync`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `sync_roles` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.takemoney`
**⚙️ takemoney ⚙️**
Entfernt Wirtschafts-Guthaben von einem Benutzer (Legacy-Prefix-Weg).
- Syntaxformat: ```
f.[takemoney|ecotake] [target] [amount]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ecotake`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `takemoney` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.ticket`
**🎫 TICKET 🎫**
Öffnet das Panel zur Einrichtung von Support-Tickets.
- Basissignatur der Gruppe: ```json
f.[ticket|bilet] ```
- Verfügbare Unterbefehle: `ticket add` - Fügt ein Mitglied zum Ticket hinzu.
`ticket autoclose` - Sets inactivity auto-close for open tickets (0 hours disables).
`ticket history` - Lists the most recently closed tickets from the archive.
`ticket preform` - Binds a forms-engine form as the ticket opening questions.
`ticket rating` - Enables or disables the closing satisfaction rating DM.
`ticket reminder` - Sets the stale-ticket reminder threshold in hours (0 disables).
`ticket remove` - Entfernt ein Mitglied aus dem Ticket.
`ticket setup` - Sendet das Support-Panel (die Nachricht mit der Schaltfläche „Ticket öffnen“) in diesen Kanal

- Kurzform-Aliase: `bilet`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/ticket`
- **Beispielergebnis (statische Fixture):**
  - **🎫 Support-Ticket**
  - - Ihr Ticket wurde erstellt; das Team antwortet bald.

#### `f.ticket add`
**🎫 ticket add 🎫**
Fügt ein Mitglied zum Ticket hinzu.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket add [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket add [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: Das Servermitglied, das zum Ticket hinzugefügt werden soll

#### `f.ticket autoclose`
**🎫 ticket autoclose 🎫**
Sets inactivity auto-close for open tickets (0 hours disables).

A ticket idle for ``hours`` gets one warning; if it stays
idle for ``hours + grace_hours`` it is auto-closed and
archived.

**Usage:** `{prefix}ticket autoclose <hours> [grace_hours]` • `/ticket autoclose hours:72 grace_hours:24`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket autoclose <hours> [grace_hours=24]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket autoclose <hours> [grace_hours]` (leer → Panel/Verwendung öffnet sich)
  - `hours`: Stunden der Inaktivität vor der einmaligen Warnung (0 deaktiviert die automatische Schließung)
  - `grace_hours`: Nachfrist in Stunden nach der Warnung, bevor das Ticket geschlossen wird

#### `f.ticket history`
**🎫 ticket history 🎫**
Lists the most recently closed tickets from the archive.

**Usage:** `{prefix}ticket history [limit]` • `/ticket history limit:10`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket history [limit=10]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket history [limit]` (leer → Panel/Verwendung öffnet sich)
  - `limit`: Wie viele aktuelle Tickets aufgelistet werden

#### `f.ticket preform`
**🎫 ticket preform 🎫**
Binds a forms-engine form as the ticket opening questions.

The form runs before the reason modal for new tickets in
the guild's ticket category. `off` clears the binding.

**Usage:** `{prefix}ticket preform <form_id|off>` • `/ticket preform form_id:onboarding`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket preform <form_id>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket preform <form_id>`
  - `form_id`: Formular-ID, die vor dem Öffnen eines Tickets angezeigt wird (off entfernt sie)

#### `f.ticket rating`
**🎫 ticket rating 🎫**
Enables or disables the closing satisfaction rating DM.

**Usage:** `{prefix}ticket rating on|off` • `/ticket rating status:on`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket rating <status>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket rating <status: An|Aus>`
  - `status`: Ob die Bewertungs-DM aktiviert ist

#### `f.ticket reminder`
**🎫 ticket reminder 🎫**
Sets the stale-ticket reminder threshold in hours (0 disables).

**Usage:** `{prefix}ticket reminder <hours>` • `/ticket reminder hours:72`

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket reminder <hours>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket reminder <hours>`
  - `hours`: Stunden bis zur einmaligen Erinnerung (0 deaktiviert sie)

#### `f.ticket remove`
**🎫 ticket remove 🎫**
Entfernt ein Mitglied aus dem Ticket.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket remove [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket remove [member]` (leer → Panel/Verwendung öffnet sich)
  - `member`: Das Servermitglied, das aus dem Ticket entfernt werden soll

#### `f.ticket setup`
**🎫 ticket setup 🎫**
Sendet das Support-Panel (die Nachricht mit der Schaltfläche „Ticket öffnen“) in diesen Kanal

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.ticket setup ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/ticket setup`

#### `f.tickle`
**🎮 tickle 🎮**
Kitzelt jemanden.
- Syntaxformat: ```
f.tickle [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `tickle` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.timeout`
**🔨 TIMEOUT 🔨**
Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
- Basissignatur der Gruppe: ```json
f.timeout [user] [minutes] [reason]```
- Verfügbare Unterbefehle: `timeout timeout` - Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.
`timeout untimeout` - Hebt die Auszeit eines Mitglieds auf

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/timeout [user] [minutes] [reason]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Mitglied stummgeschaltet**
  - - alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund

#### `f.timeout timeout`
**🔨 timeout timeout 🔨**
Versetzt ein Mitglied für die angegebene Dauer in eine Auszeit Panel: zusammengesetzt `1d2h30m` · Befehl: nur Minuten.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.timeout timeout [user] [minutes] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/timeout timeout [user] [minutes] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, das stumm geschaltet werden soll (öffnet ein Auswahlpanel, wenn leer)
  - `minutes`: Dauer der Stummschaltung in Minuten (höchstens 40320)
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Mitglied stummgeschaltet**
  - - alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund

#### `f.timeout untimeout`
**🔨 timeout untimeout 🔨**
Hebt die Auszeit eines Mitglieds auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.timeout untimeout [user] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/timeout untimeout [user] [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Mitglied, dessen Stummschaltung entfernt wird (öffnet ein Auswahlpanel, wenn leer)
  - `reason`: Grund für die Maßnahme; wird ins Audit-Log geschrieben
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Stummschaltung aufgehoben**
  - - alex kann wieder schreiben.

#### `f.trivia`
**🎮 trivia 🎮**
Stellt eine Quizfrage.
- Syntaxformat: ```
f.trivia ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/trivia`
- **Beispielergebnis (statische Fixture):**
  - **❓ Quiz**
  - - Richtige Antwort! **+50** Münzen

#### `f.tur`
**🧭 tur 🧭**
Öffnet die geführte Hilfe-Tour mit Schaltflächen für neue Mitglieder.
- Syntaxformat: ```
f.[tur|yardim-panel|rehber|baslangic] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `yardim-panel` `rehber` `baslangic`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/tur`
- **Beispielergebnis (statische Fixture):**
  - **✅ Ergebnis**
  - - `tur` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.unban`
**🔨 unban 🔨**
Hebt die Sperre eines gebannten Benutzers auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.unban <user_id> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **✅ Bann aufgehoben**
  - - alex kann dem Server wieder beitreten.

#### `f.untimeout`
**🔨 untimeout 🔨**
Hebt die Auszeit eines Mitglieds auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.untimeout [user] [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **⏱️ Stummschaltung aufgehoben**
  - - alex kann wieder schreiben.

#### `f.userinfo`
**🔧 userinfo 🔧**
Zeigt detaillierte Informationen zu einem Benutzer.
- Syntaxformat: ```
f.[userinfo|ui|whois] [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `ui` `whois`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/userinfo [uye]` (leer → Panel/Verwendung öffnet sich)
  - `uye`: Mitglied, dessen Info angezeigt wird (leer lassen für dich selbst)
- **Beispielergebnis (statische Fixture):**
  - **👤 Nutzerinfo**
  - - alex — beigetreten: Beispieldatum, Rollen: Mitglied

#### `f.vdeafen`
**🔨 vdeafen 🔨**
Legacy-Prefix-Alias für `/ses deafen` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.vdeafen <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vdeafen` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.vdisconnect`
**🔨 vdisconnect 🔨**
Legacy-Prefix-Alias für `/ses disconnect` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.vdisconnect <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vdisconnect` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.vmove`
**🔨 vmove 🔨**
Legacy-Prefix-Alias für `/ses move` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.vmove <user> <channel> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vmove` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.vmute`
**🔨 vmute 🔨**
Legacy-Prefix-Alias für `/ses mute` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.vmute <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vmute` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.voiceroles`
**🎧 VOICEROLES 🎧**
Sprachgebundene Rollen: ordne einem festen Sprachkanal eine Rolle zu; Mitglieder erhalten sie im Kanal.
- Basissignatur der Gruppe: ```json
f.voiceroles ```
- Verfügbare Unterbefehle: `voiceroles add` - Ordnet einen Sprachkanal einer Rolle zu, die beim Beitreten vergeben wird.
`voiceroles disable` - Deaktiviert Sprachrollen für diesen Server.
`voiceroles enable` - Aktiviert Sprachrollen für diesen Server.
`voiceroles remove` - Entfernt eine Kanal-zu-Rolle-Zuordnung.

*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/voiceroles`
- **Beispielergebnis (statische Fixture):**
  - **🎙️ Sprache**
  - - `voiceroles` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.voiceroles add`
**🎧 voiceroles add 🎧**
Ordnet einen Sprachkanal einer Rolle zu, die beim Beitreten vergeben wird.
- Syntaxformat: ```
f.voiceroles add <channel> <role>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/voiceroles add <channel> <role>`
  - `channel`: …
  - `role`: …

#### `f.voiceroles disable`
**🎧 voiceroles disable 🎧**
Deaktiviert Sprachrollen für diesen Server.
- Syntaxformat: ```
f.voiceroles disable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/voiceroles disable`

#### `f.voiceroles enable`
**🎧 voiceroles enable 🎧**
Aktiviert Sprachrollen für diesen Server.
- Syntaxformat: ```
f.voiceroles enable ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/voiceroles enable`

#### `f.voiceroles remove`
**🎧 voiceroles remove 🎧**
Entfernt eine Kanal-zu-Rolle-Zuordnung.
- Syntaxformat: ```
f.voiceroles remove <channel> <role>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/voiceroles remove <channel> <role>`
  - `channel`: …
  - `role`: …

#### `f.vundeafen`
**🔨 vundeafen 🔨**
Legacy-Prefix-Alias für `/ses undeafen` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.vundeafen <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vundeafen` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.vunmute`
**🔨 vunmute 🔨**
Legacy-Prefix-Alias für `/ses unmute` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.vunmute <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `vunmute` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.wallet`
**💰 WALLET 💰**
Zeigt dein Brieftaschen- und Bankguthaben.
- Basissignatur der Gruppe: ```json
f.[wallet|balance|bal] [kullanici]```
- Verfügbare Unterbefehle: `wallet cooldowns` - Zeigt deine Wirtschaft-Abklingzeiten.
`wallet deposit` - Zahlt Geld von deiner Brieftasche auf dein Bankkonto ein.
`wallet leaderboard` - Listet die reichsten Mitglieder des Servers auf.
`wallet profile` - Zeigt dein Wirtschaftsprofil.
`wallet withdraw` - Hebt Geld von deinem Bankkonto in deine Brieftasche ab.

- Kurzform-Aliase: `balance` `bal`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/wallet [kullanici]` (leer → Panel/Verwendung öffnet sich)
- **Beispielergebnis (statische Fixture):**
  - **💰 Guthaben von alex**
  - - 🪙 Brieftasche: `1.250` Münzen
  - - 🏦 Bank: `750` Münzen
  - - 💰 Gesamt: `2.000` Münzen

#### `f.wallet cooldowns`
**💰 wallet cooldowns 💰**
Zeigt deine Wirtschaft-Abklingzeiten.
- Syntaxformat: ```
f.wallet [cooldowns|cd] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `cd`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet cooldowns`

#### `f.wallet deposit`
**💰 wallet deposit 💰**
Zahlt Geld von deiner Brieftasche auf dein Bankkonto ein.
- Syntaxformat: ```
f.wallet [deposit|dep] [miktar]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `dep`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet deposit [miktar]` (leer → Panel/Verwendung öffnet sich)
  - `miktar`: Einzahlungsbetrag: Zahl, all oder half
- **Beispielergebnis (statische Fixture):**
  - **💰 Geld eingezahlt**
  - - **500 Münzen** wurden auf deine Bank eingezahlt.
  - - 🏦 Bank: `1.250` Münzen
  - - 🪙 Brieftasche: `750` Münzen

#### `f.wallet leaderboard`
**💰 wallet leaderboard 💰**
Listet die reichsten Mitglieder des Servers auf.
- Syntaxformat: ```
f.wallet [leaderboard|lb|richest] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `lb` `richest`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet leaderboard`
- **Beispielergebnis (statische Fixture):**
  - **🏆 Server-Reichtumsrangliste**
  - - **#1** mayasem — `12.500` Münzen
  - - **#2** alex — `2.000` Münzen
  - - **#3** deniz — `900` Münzen

#### `f.wallet profile`
**💰 wallet profile 💰**
Zeigt dein Wirtschaftsprofil.
- Syntaxformat: ```
f.wallet [profile|prof] [kullanici]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `prof`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet profile [kullanici]` (leer → Panel/Verwendung öffnet sich)
  - `kullanici`: Mitglied, dessen Profil angezeigt wird (leer lassen für dich)

#### `f.wallet withdraw`
**💰 wallet withdraw 💰**
Hebt Geld von deinem Bankkonto in deine Brieftasche ab.
- Syntaxformat: ```
f.wallet [withdraw|with] [miktar]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `with`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/wallet withdraw [miktar]` (leer → Panel/Verwendung öffnet sich)
  - `miktar`: Abhebungsbetrag: Zahl, all oder half

#### `f.warn`
**🔨 warn 🔨**
Verwarnt ein Mitglied und zeichnet es in der Datenbank auf

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.warn <user> [reason]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/warn <user> [reason]` (leer → Panel/Verwendung öffnet sich)
  - `user`: Zu verwarnendes Mitglied
  - `reason`: Grund für die Verwarnung; wird zum Eintrag geschrieben
- **Beispielergebnis (statische Fixture):**
  - **⚠️ Verwarnung erteilt**
  - - alex wurde verwarnt. Verwarnungen gesamt: 1. Grund: Beispielgrund

#### `f.warns`
**🔨 warns 🔨**
Legacy-Prefix-Alias für `/kayit uyarilar` (gleiche Funktion).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.[warns|warnlist] [user]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `warnlist`
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **📋 alex — Verwarnungen (1 gesamt)**
  - - **#7** — Beispielgrund
  - - › Moderator: deniz • 2026-12-01
  - - Leerzustand: Dieser Benutzer hat keine Verwarnungen.

#### `f.wave`
**🎮 wave 🎮**
Winkt jemandem.
- Syntaxformat: ```
f.wave [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `wave` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.whitelistpanel`
**🛡️ whitelistpanel 🛡️**
Verwaltet Whitelist-Domains über ein Panel (Button/Modal/Select).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.whitelistpanel ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*

#### `f.work`
**💰 work 💰**
Verdient Geld durch Arbeit.
- Syntaxformat: ```
f.work ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/work`
- **Beispielergebnis (statische Fixture):**
  - **💼 Arbeit erledigt**
  - - Sie haben **+120** Münzen verdient.

#### `f.yeet`
**🎮 yeet 🎮**
Wirft jemanden.
- Syntaxformat: ```
f.yeet [member]```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- **Beispielergebnis (statische Fixture):**
  - **🎮 Ergebnis**
  - - `yeet` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.yetki`
**🛡️ YETKI 🛡️**
Verwaltet Befehls- und Panel-Berechtigungen.
- Basissignatur der Gruppe: ```json
f.[yetki|permission] ```
- Verfügbare Unterbefehle: `yetki komut-ac` - Aktiviert einen deaktivierten Befehl serverweit wieder.
`yetki komut-kapat` - Deaktiviert einen Befehl serverweit.
`yetki liste` - Listet die benutzerdefinierten Berechtigungen des Servers für Befehle auf.
`yetki panel-ekle` - Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel (keine Bot-Befehlsberechtigung; dafür Rolle hinzufügen).
`yetki panel-liste` - Listet Personen und Rollen mit Zugriff aufs Webpanel auf.
`yetki panel-sil` - Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.
`yetki rol-ekle` - Gewährt einer Rolle die Berechtigung, Bot-Befehle zu verwenden (kein Webpanel-Zugriff; dafür Panel hinzufügen).
`yetki rol-kaldir` - Entzieht einer Rolle die Berechtigung für einen Befehl.

- Kurzform-Aliase: `permission`
*Tippe f.help <command> [subcommand] für detaillierte Parameter-Anweisungen.*
- Slash-Verwendung: `/yetki`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Moderation**
  - - `yetki` wurde ausgeführt; das Ergebnis wurde gezeigt.

#### `f.yetki komut-ac`
**🛡️ yetki komut-ac 🛡️**
Aktiviert einen deaktivierten Befehl serverweit wieder.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki [komut-ac|command-enable] <komut_adi>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `command-enable`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki komut-ac <komut_adi>`
  - `komut_adi`: Name des zu aktivierenden Befehls

#### `f.yetki komut-kapat`
**🛡️ yetki komut-kapat 🛡️**
Deaktiviert einen Befehl serverweit.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki [komut-kapat|command-disable] <komut_adi>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `command-disable`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki komut-kapat <komut_adi>`
  - `komut_adi`: Name des zu deaktivierenden Befehls

#### `f.yetki liste`
**🛡️ yetki liste 🛡️**
Listet die benutzerdefinierten Berechtigungen des Servers für Befehle auf.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki [liste|list|listele] ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `list` `listele`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki liste`
- **Beispielergebnis (statische Fixture):**
  - **🛡️ Benutzerdefinierte Befehlsberechtigungen**
  - - `ban`: <@&4002>
  - - Leerzustand: Für diesen Server sind keine benutzerdefinierten Befehlsberechtigungen konfiguriert.

#### `f.yetki panel-ekle`
**🛡️ yetki panel-ekle 🛡️**
Gewährt einer Rolle oder einem Mitglied Zugriff aufs Webpanel (keine Bot-Befehlsberechtigung; dafür Rolle hinzufügen).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki panel-ekle <hedef> <seviye>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-ekle <hedef> <seviye: Lesen|Schreiben>`
  - `hedef`: Rolle oder Mitglied, dem der Panelzugriff erteilt wird
  - `seviye`: Zugriffsstufe für das Webpanel: Lesen oder Schreiben

#### `f.yetki panel-liste`
**🛡️ yetki panel-liste 🛡️**
Listet Personen und Rollen mit Zugriff aufs Webpanel auf.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki panel-liste ```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-liste`

#### `f.yetki panel-sil`
**🛡️ yetki panel-sil 🛡️**
Entzieht einer Rolle oder einem Mitglied den Zugriff aufs Webpanel.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki panel-sil <hedef>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki panel-sil <hedef>`
  - `hedef`: Rolle oder Mitglied, dem der Panelzugriff entfernt wird

#### `f.yetki rol-ekle`
**🛡️ yetki rol-ekle 🛡️**
Gewährt einer Rolle die Berechtigung, Bot-Befehle zu verwenden (kein Webpanel-Zugriff; dafür Panel hinzufügen).

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki [rol-ekle|add|ekle] <komut_adi> <rol>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `add` `ekle`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki rol-ekle <komut_adi> <rol>`
  - `komut_adi`: Name des Befehls, für den der Zugriff erteilt wird
  - `rol`: Rolle, der der Zugriff erteilt wird

#### `f.yetki rol-kaldir`
**🛡️ yetki rol-kaldir 🛡️**
Entzieht einer Rolle die Berechtigung für einen Befehl.

🔒 Nur Server-Administratoren, der Server-Besitzer, der Bot-Besitzer oder Rollen, denen diese Berechtigung speziell erteilt wurde, können diesen Befehl verwenden.
- Syntaxformat: ```
f.yetki [rol-kaldir|remove|kaldir] <komut_adi> <rol>```
<> erforderlich, [] optional; bei manchen Befehlen sind Felder in eckigen Klammern praktisch erforderlich, und leer lassen zeigt die Nutzung
- Kurzform-Aliase: `remove` `kaldir`
*Parameter-Notation: <required_argument> | [optional_argument]*
- Slash-Verwendung: `/yetki rol-kaldir <komut_adi> <rol>`
  - `komut_adi`: Name des Befehls, dessen Berechtigung entfernt wird
  - `rol`: Rolle, deren Zugriff entfernt wird

### Slash-Gruppen (Präfix-Gegenstück kann anders heißen)
- `/bot` — Bot-Info: über den Bot und seine Besitzer auflisten
  - **Beispielergebnis (statische Fixture):** **✅ Ergebnis**
  - **Beispielergebnis (statische Fixture):** - `bot` wurde ausgeführt; das Ergebnis wurde gezeigt.
- `/bot about` — Zeigt Version, Latenz und Systemauslastung des Bots.
- `/bot owners` — Listet die Bot-Besitzer auf.
- `/etkilesim` — Soziale Interaktionsaktionen: Ohrfeige, Umarmen, Tanzen und mehr
  - **Beispielergebnis (statische Fixture):** **✅ Ergebnis**
  - **Beispielergebnis (statische Fixture):** - `etkilesim` wurde ausgeführt; das Ergebnis wurde gezeigt.
- `/etkilesim bite [uye]` (leer → Panel/Verwendung öffnet sich) — Beißt scherzhaft ein Mitglied
  - `uye`: Mitglied, das gebissen wird
- `/etkilesim blush [uye]` (leer → Panel/Verwendung öffnet sich) — Errötet (optional wegen eines Mitglieds)
  - `uye`: Mitglied, wegen dem errötet wird (optional)
- `/etkilesim boop [uye]` (leer → Panel/Verwendung öffnet sich) — Boopt scherzhaft die Nase eines Mitglieds
  - `uye`: Mitglied, dessen Nase geboopt wird
- `/etkilesim cry [uye]` (leer → Panel/Verwendung öffnet sich) — Weint (optional wegen eines Mitglieds)
  - `uye`: Mitglied, wegen dem geweint wird (optional)
- `/etkilesim cuddle [uye]` (leer → Panel/Verwendung öffnet sich) — Kuschelt mit einem Mitglied
  - `uye`: Mitglied, mit dem gekuschelt wird
- `/etkilesim dance [uye]` (leer → Panel/Verwendung öffnet sich) — Tanzt (optional mit einem Mitglied)
  - `uye`: Mitglied, mit dem getanzt wird (optional)
- `/etkilesim highfive [uye]` (leer → Panel/Verwendung öffnet sich) — Klatscht mit einem Mitglied ab
  - `uye`: Mitglied, mit dem abgeklatscht wird
- `/etkilesim hug [uye]` (leer → Panel/Verwendung öffnet sich) — Umarmt ein Mitglied
  - `uye`: Mitglied, das umarmt wird
- `/etkilesim kiss [uye]` (leer → Panel/Verwendung öffnet sich) — Küsst ein Mitglied
  - `uye`: Mitglied, das geküsst wird
- `/etkilesim laugh [uye]` (leer → Panel/Verwendung öffnet sich) — Lacht (optional über ein Mitglied)
  - `uye`: Mitglied, über das gelacht wird (optional)
- `/etkilesim lick [uye]` (leer → Panel/Verwendung öffnet sich) — Leckt scherzhaft ein Mitglied ab
  - `uye`: Mitglied, das abgeleckt wird
- `/etkilesim pat [uye]` (leer → Panel/Verwendung öffnet sich) — Streichelt den Kopf eines Mitglieds
  - `uye`: Mitglied, dessen Kopf gestreichelt wird
- `/etkilesim poke [uye]` (leer → Panel/Verwendung öffnet sich) — Stupst scherzhaft ein Mitglied
  - `uye`: Mitglied, das gestupst wird
- `/etkilesim punch [uye]` (leer → Panel/Verwendung öffnet sich) — Schlägt scherzhaft ein Mitglied
  - `uye`: Mitglied, das geschlagen wird
- `/etkilesim slap [uye] [sebep]` (leer → Panel/Verwendung öffnet sich) — Ohrfeigt scherzhaft ein Mitglied
  - `uye`: Mitglied, das geohrfeigt wird
  - `sebep`: Optionaler Grund
- `/etkilesim tickle [uye]` (leer → Panel/Verwendung öffnet sich) — Kitzelt scherzhaft ein Mitglied
  - `uye`: Mitglied, das gekitzelt wird
- `/etkilesim wave [uye]` (leer → Panel/Verwendung öffnet sich) — Winkt einem Mitglied zu
  - `uye`: Mitglied, dem zugewinkt wird
- `/etkilesim yeet [uye]` (leer → Panel/Verwendung öffnet sich) — Wirft scherzhaft ein Mitglied in den Weltraum
  - `uye`: Mitglied, das weggeworfen wird
- `/oda-kurulum` — Richtet das System für private Sprachräume ein.
  - **Beispielergebnis (statische Fixture):** **🎙️ Einrichtung privater Voice-Räume**
  - **Beispielergebnis (statische Fixture):** - Verwende **Schnelleinrichtung**, um die erforderliche Kategorie und den Kanal sofort zu erstellen.
  - **Beispielergebnis (statische Fixture):** - Um einen vorhandenen Voice-Kanal zu konfigurieren, verwende die Schaltfläche **Vorhandenen Kanal setzen**.
  - **Beispielergebnis (statische Fixture):** - Schnelleinrichtung: Die Kategorie und der Hub-Kanal `➕ Raum erstellen` werden automatisch erstellt.
  - **Beispielergebnis (statische Fixture):** - Vorhandener Kanal: Du kannst einen fertigen Voice-Kanal als Hub auswählen.
  - **Beispielergebnis (statische Fixture):** - ✅ Benutzerdefinierte Einrichtung abgeschlossen!
- `/olcu` — Spaß-Messbefehle: Schwulen-, Autismus-, IQ- und Liebes-Quote
  - **Beispielergebnis (statische Fixture):** **✅ Ergebnis**
  - **Beispielergebnis (statische Fixture):** - `olcu` wurde ausgeführt; das Ergebnis wurde gezeigt.
- `/olcu howaustic [uye]` (leer → Panel/Verwendung öffnet sich) — Misst scherzhaft die Autismus-Quote einer Person
  - `uye`: Mitglied, das gemessen wird (du, wenn leer gelassen)
- `/olcu howgay [uye]` (leer → Panel/Verwendung öffnet sich) — Misst scherzhaft die Schwulen-Quote einer Person
  - `uye`: Mitglied, das gemessen wird (du, wenn leer gelassen)
- `/olcu iq [uye]` (leer → Panel/Verwendung öffnet sich) — Misst scherzhaft täglich den IQ einer Person
  - `uye`: Mitglied, das gemessen wird (du, wenn leer gelassen)
- `/olcu love <uye> [uye2]` (leer → Panel/Verwendung öffnet sich) — Misst die Liebe zwischen zwei Personen
  - `uye`: Erste Person, deren Liebe gemessen wird
  - `uye2`: Zweite Person (du, wenn leer gelassen)
- `/profil` — Profilbilder: Avatar und Banner
  - **Beispielergebnis (statische Fixture):** **✅ Ergebnis**
  - **Beispielergebnis (statische Fixture):** - `profil` wurde ausgeführt; das Ergebnis wurde gezeigt.
- `/profil avatar [uye]` (leer → Panel/Verwendung öffnet sich) — Zeigt das Profilbild eines Benutzers.
  - `uye`: Mitglied, dessen Avatar angezeigt wird (leer lassen für dich selbst)
- `/profil banner [uye]` (leer → Panel/Verwendung öffnet sich) — Zeigt das Profilbanner-Bild eines Benutzers.
  - `uye`: Mitglied, dessen Banner angezeigt wird (leer lassen für dich selbst)
- `/rastgele` — Zufällige Inhalte: Witz, interessanter Fakt und Mock-Text
  - **Beispielergebnis (statische Fixture):** **✅ Ergebnis**
  - **Beispielergebnis (statische Fixture):** - `rastgele` wurde ausgeführt; das Ergebnis wurde gezeigt.
- `/rastgele fact` — Sendet einen zufälligen interessanten Fakt
- `/rastgele joke` — Ruft einen zufälligen Witz ab
- `/rastgele mock <mesaj>` — Verwandelt deinen Text in spöttische Wechselschreibung
  - `mesaj`: Der Text, der gemockt wird


## 4. Panel-Einstiege

### Einstieg zum Moderationspanel
**🛡️ Moderator-Steuerungspanel**
Bitte wählen Sie unten die gewünschte Aktion aus. Zerstörerische Aktionen durchlaufen einen Bestätigungsschritt.
- Mitgliederaktionen: Kicken • Bannen • Softban • Timeout / Timeout aufheben • Sperre aufheben • Verwarnen • Verlauf
- Kanalaktionen: Bereinigen • Nuke • Sperren/Entsperren • Slowmode
*Kumiho • /modpanel*
**Steuerung:**
- 👢 Kicken
- 🔨 Bannen
- 🧹 Softban
- ⏱️ Timeout / Timeout aufheben
- ✅ Sperre aufheben
- 🧹 Bereinigen
- ☢️ Nuke
- 🔒 Sperren/Entsperren
- ⏳ Slowmode
- ⚠️ Verwarnen
- 📜 Verlauf

#### Innere Abläufe des Moderationspanels (Mitgliederauswahl, Formulare, Bestätigung)
**kick**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**ban**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**softban**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**timeout**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**untimeout**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**warn**
- Wähle das Mitglied aus, für das die Aktion ausgeführt werden soll...
**Kick - alex**
- Grund — Warum führst du diese Aktion aus? (Optional)
**Sperrung - alex**
- Grund — Warum führst du diese Aktion aus? (Optional)
**Softban - alex**
- Grund — Warum führst du diese Aktion aus? (Optional)
**Verwarnung - alex**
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
**kick**
**⚠️ Aktionsbestätigung**
**<@1003> wird vom Server gekickt (Grund: Beispielgrund)**

⚠️ Diese Aktion kann **nicht rückgängig gemacht werden**. Wenn du dir nicht sicher bist, drücke auf Abbrechen.
- ✅ Bestätigen
- ❌ Abbrechen
**ban**
**⚠️ Aktionsbestätigung**
**<@1003> wird vom Server gesperrt (Grund: Beispielgrund)**

Wenn du bestätigst, erhältst du nach der Aktion die Option **Rückgängig**.
- ✅ Bestätigen
- ❌ Abbrechen
**softban**
**⚠️ Aktionsbestätigung**
**<@1003> wird per Softban entfernt (Grund: Beispielgrund)**

⚠️ Diese Aktion kann **nicht rückgängig gemacht werden**. Wenn du dir nicht sicher bist, drücke auf Abbrechen.
- ✅ Bestätigen
- ❌ Abbrechen
**warn**
**⚠️ Aktionsbestätigung**
**<@1003> — Aktion `warn` (Grund: Beispielgrund)**

⚠️ Diese Aktion kann **nicht rückgängig gemacht werden**. Wenn du dir nicht sicher bist, drücke auf Abbrechen.
- ✅ Bestätigen
- ❌ Abbrechen
**timeout**
**⚠️ Aktionsbestätigung**
**<@1003> wird für 10 Minuten stumm geschaltet (Grund: Beispielgrund)**

Wenn du bestätigst, erhältst du nach der Aktion die Option **Rückgängig**.
- ✅ Bestätigen
- ❌ Abbrechen
**untimeout**
**⚠️ Aktionsbestätigung**
**<@1003> — die Stummschaltung wird entfernt**

Diese Aktion kann möglicherweise nicht rückgängig gemacht werden. Bestätigst du sie?
- ✅ Bestätigen
- ❌ Abbrechen
**purge**
**⚠️ Aktionsbestätigung**
**<#2001>: 25 Nachrichten werden massenweise gelöscht**

⚠️ Diese Aktion kann **nicht rückgängig gemacht werden**. Wenn du dir nicht sicher bist, drücke auf Abbrechen.
- ✅ Bestätigen
- ❌ Abbrechen
**unban**
**⚠️ Aktionsbestätigung**
**Die Sperre von <@1003> wird entfernt (Grund: Beispielgrund)**

Diese Aktion kann möglicherweise nicht rückgängig gemacht werden. Bestätigst du sie?
- ✅ Bestätigen
- ❌ Abbrechen
**nuke**
**⚠️ Aktionsbestätigung**
**<#2001> wird zurückgesetzt (nuke)**

⚠️ Diese Aktion kann **nicht rückgängig gemacht werden**. Wenn du dir nicht sicher bist, drücke auf Abbrechen.
- ✅ Bestätigen
- ❌ Abbrechen
**undo**
**🔨 Benutzer gesperrt**
<@1003> wurde vom Server gesperrt.
**Grund:** Beispielgrund
Falls dies ein Fehler war, kannst du die Sperre unten mit **Rückgängig** aufheben.
- ↩️ Rückgängig
- ✖️ Schließen
**timeout undo**
**⏱️ Benutzer stumm geschaltet**
<@1003> wurde für **10 Minuten** stumm geschaltet.
**Grund:** Beispielgrund
Falls das ein Fehler war, kannst du die Stummschaltung unten mit **Rückgängig** entfernen.
- ↩️ Rückgängig
- ✖️ Schließen

### Hauptmenü der Server-Einrichtung
**⚙️ Kumiho System-Einrichtungsmenü**
Bitte wähle aus dem Menü unten das System, das du konfigurieren möchtest.

Viele dieser Einstellungen gibt es auch im Web-Panel (Einstellungen unter dem Log-System): Log-Kanäle & Schalter, Begrüßung, Serversprache, Tickets, private Sprachräume, Formulare, Panel-Zugriff (/auth) und Flows (/flows).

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
  - 🔑 Berechtigungen — Spezielle Befehlsberechtigungen für Rollen
  - 🎭 Rollenmenüs — Selbstbedienungs-Rollenpanels und die Beitritts-Auto-Rolle
  - ✅ Beitritts-Verifizierung — Verifizierungs-Button, Tor-Kanal und Wartezeit
- 🌐 Web-Panel öffnen (https://admin-foxy.duckdns.org)

#### Unteransichten der Einrichtung
**📝 Log-System**
**📝 Log-System einrichten**
**Schnelleinrichtung** erstellt alle Kanäle automatisch, oder verwalten Sie mit **Detaileinstellungen** die einzelnen Schalter.

Viele dieser Einstellungen gibt es auch im Web-Panel (Einstellungen unter dem Log-System): Log-Kanäle & Schalter, Begrüßung, Serversprache, Tickets, private Sprachräume, Formulare, Panel-Zugriff (/auth) und Flows (/flows).
**Steuerung:**
- ⚙️ Welchen Log-Schalter möchtest du verwalten?
  - 📝 Nachrichten-Log — Logs zu gelöschten und bearbeiteten Nachrichten
  - 🎙️ Voice-Log — Logs zu Raumbeitritt, -austritt und Streams
  - 🛡️ Moderations-Log — Logs zu Mitarbeiteraktionen
  - ⚙️ Server-Log — Logs zu Rollen, Berechtigungen und Servereinstellungen
  - ⚠️ Verwarnungs-Log — Logs zum Hinzufügen/Entfernen von Verwarnungen
  - 🎫 Ticket-Log — Logs zum Öffnen/Schließen von Support-Tickets
  - 📋 Bewerbungs-Log — Logs zur Genehmigung/Ablehnung von Formularbewerbungen
  - 💌 Einladungs-Log — Einladungen erstellen/nutzen. Beitritte (mit oder ohne Einladung) werden hier eingetragen
  - 🎭 Rollen-Log — Rollen geben/entfernen. Wenn ein Mitglied den Server verlässt, werden sein Austritt und seine Rollen hier eingetragen
- ✨ Schnelleinrichtung
- 🗑️ Werkseinstellungen
- 🔙 Zurück zum Hauptmenü
**Beispiel nach dem Speichern**
**📝 Log-System**
✅ Schnelleinrichtung abgeschlossen! Alle emoji-Logkanäle wurden erfolgreich erstellt und jeder Log-Schalter wurde eingeschaltet.
**🎫 Ticket-System**
**🎫 Ticket-System einrichten**
Richte das Support-Ticket-System ein.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
**Steuerung:**
- 📁 Wähle die Kategorie, in der Tickets geöffnet werden
- 📝 Ticket-Logkanal auswählen
- 🛡️ Support-Rolle auswählen
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
- 📩 Support-Panel senden
**Beispiel nach dem Speichern**
**🎫 Ticket-System**
✅ Benutzerdefinierte Einrichtung abgeschlossen!

**Kategorie:** <#2002>
**Logkanal:** <#2003>
**Support-Rolle:** <@&4002>
**🎙️ Private Voice-Räume**
**🎙️ Private Voice-Räume einrichten**
Richte das System ein, in dem Nutzer ihre eigenen Voice-Räume erstellen können.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
- Schnelleinrichtung: Die Kategorie und der Hub-Kanal `➕ Raum erstellen` werden automatisch erstellt.
- Vorhandener Kanal: Du kannst einen fertigen Voice-Kanal als Hub auswählen.
**Steuerung:**
- 🎙️ Raum-Hub-Kanal auswählen
- 📁 Wähle die Kategorie, in der Räume geöffnet werden
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
**Beispiel nach dem Speichern**
**🎙️ Private Voice-Räume**
✅ Benutzerdefinierte Einrichtung abgeschlossen!

**Hub-Kanal:** <#2001>
**Kategorie:** <#2002>
**📈 Level-System**
**📈 Level-System einrichten**
Richte das XP- und Level-Up-Ankündigungssystem ein.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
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
- 🔁 Belohnungsmodus
**Beispiel nach dem Speichern**
**📈 Level-System**
✅ Benutzerdefinierte Einrichtung abgeschlossen!

**Benachrichtigungskanal:** <#2001>
**Anzahl blockierter Kanäle:** 0
*(Besuche das Web-Panel, um Rollenbelohnungen zu verwalten)*
**📋 Bewerbungssystem**
**📋 Bewerbungssystem einrichten**
Richte Mitarbeiter-Bewerbungs- und Supportformulare ein.
**Steuerung:**
- ⚙️ Detaileinstellungen (Formular)...
  - 🌐 Web-Dashboard-Einstellungen — Erweiterte Einstellungen findest du im Web-Panel
- ✨ Schnelleinrichtung
- 🛠️ Benutzerdefiniertes Formular erstellen
- 🗑️ Zurück zu den Werkseinstellungen
**Beispiel nach dem Speichern**
**📋 Bewerbungs- (Formular-)System**
✅ Schnelleinrichtung abgeschlossen!

Logkanal für Bewerbungen: <#2001>. Das Mitarbeiter-Bewerbungsformular wurde aktiviert.
**💡 Vorschlagssystem**
**💡 Vorschlagssystem einrichten**
Richte den Vorschlagskanal ein, in dem Mitglieder ihre Ideen teilen können.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
**Steuerung:**
- 💡 Wähle den Kanal, an den Vorschläge gesendet werden
- 💾 Speichern [disabled]
- ✨ Schnelleinrichtung
- 🗑️
**Beispiel nach dem Speichern**
**💡 Vorschlagssystem**
✅ Benutzerdefinierte Einrichtung abgeschlossen!
Vorschläge werden an den Kanal <#2001> gesendet.
**🛡️ AutoMod**
**🛡️ AutoMod-System einrichten**
Konfiguriere den Schutz vor Spam, Beleidigungen und Werbung.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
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
**Beispiel nach dem Speichern**
**🛡️ AutoMod-System**
✅ Benutzerdefinierte Einrichtung abgeschlossen!
**Logkanal:** <#2003>
**Whitelist-Rolle:** <@&4002>
**💬 Forum-Systeme**
**💬 Forum-System einrichten**
Richte das Server-Forum (Fragen & Antworten usw.) mit einem Klick ein.
**Steuerung:**
- ⚙️ Detaileinstellungen (Forum)...
  - 🌐 Web-Dashboard-Einstellungen — Erweiterte Einstellungen findest du im Web-Panel
- ✨ Schnelleinrichtung
**Beispiel nach dem Speichern**
**💬 Forum-Systeme**
✅ Schnelleinrichtung abgeschlossen!

Forumkanal erstellt: <#2001>. Deine Mitglieder können hier nun Themen (Beiträge) öffnen.
**🎉 Giveaway-System**
**🎉 Giveaway-System einrichten**
Richte den Giveaway-Kanal und die zugehörige Infrastruktur ein.
**Steuerung:**
- ⚙️ Detaileinstellungen (Giveaway)...
  - 🌐 Web-Dashboard-Einstellungen — Erweiterte Einstellungen findest du im Web-Panel
- ✨ Schnelleinrichtung
**Beispiel nach dem Speichern**
**🎉 Giveaway-System**
✅ Schnelleinrichtung abgeschlossen!

Der Kanal <#2001> wurde für Giveaways erstellt. Mit den Befehlen `f.giveaway` kannst du ein Giveaway starten.
**🌐 Sprache**
**🌐 Sprache**
Wähle die Standardsprache des Servers. Mitglieder ohne Präferenz sehen diese Sprache; wer eine Präferenz hat, behält seine eigene.

**Aktive Sprache:** de (`de`)

Hinweis: Die Werkseinstellungen (Reset) löschen die Server-Sprache **nicht**; die Sprache wird in einer eigenen Tabelle `guild_preferences` gespeichert und ist vom Reset nicht betroffen. Mitglieder können ihre eigene Sprache mit `/language` wählen.

Viele dieser Einstellungen gibt es auch im Web-Panel (Einstellungen unter dem Log-System): Log-Kanäle & Schalter, Begrüßung, Serversprache, Tickets, private Sprachräume, Formulare, Panel-Zugriff (/auth) und Flows (/flows).
**Steuerung:**
- 🌐 Server-Sprache auswählen
  - 🇬🇧 English — Server-Standard: Englisch
  - 🇹🇷 Türkçe — Server-Standard: Türkisch
- 🔙 Zurück zum Hauptmenü
**👋 Begrüßung**
**👋 Begrüßungseinstellungen**
Richten Sie die Begrüßung für neue Mitglieder ein. Ist ein Kanal gesetzt, geht die Begrüßung dorthin; sonst wird zuerst eine DM versucht, dann ein automatischer Kanal.

Kanal: **Automatisch** (Systemkanal / erster geeigneter Kanal)
Text: **Standard** fester Begrüßungstext

Tipp: Sie können member-, guild- und mention-Platzhalter in geschweiften Klammern im Text verwenden (z. B. {member}).

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
**Steuerung:**
- 👋 Begrüßungskanal wählen
- ✏️ Text bearbeiten
- 🤖 Automatischer Kanal
- ✏️ Eigene Texte
- 💾 Speichern [disabled]
- 🗑️
**Begrüßungstext**
- Eigener Begrüßungstext — Leer lassen für Standardtext. Sie können die member-, guild- und mention-Platzhalter verwenden.
**Beispiel nach dem Speichern**
**Begrüßung gespeichert**
✅ Begrüßungseinstellung gespeichert.
**🔑 Berechtigungen**
**🔑 Befehlsberechtigungen**
Gewähren Sie einer Rolle hier die Berechtigung, einen Befehl zu verwenden: Wählen Sie die Rolle, wählen Sie den Befehl und drücken Sie Speichern. Dies schreibt dieselbe Befehlsberechtigung wie der Befehl `permission add`; es gewährt keinen Zugriff auf das Web-Panel, der bleibt unter `panel-permission add`.

**Spezielle Befehlsberechtigungen**
Noch wurde keine spezielle Befehlsberechtigung gewährt.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
**Steuerung:**
- 🎭 Wählen Sie eine Rolle
- 🔑 Wählen Sie einen Befehl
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
- 💾 Speichern [disabled]
- 🔙 Zurück zum Hauptmenü
**🎭 Rollenmenüs**
**🎭 Rollenmenüs & Auto-Rollen-Einrichtung**
Veröffentliche ein Panel, in dem Mitglieder ihre Rollen aus einem Dropdown oder per Schaltflächen selbst wählen, und vergib optional beim Beitritt automatisch eine Rolle an alle.

**Rollen, die Mitglieder wählen können:** Noch keine Rollen ausgewählt. Wähle oben mindestens eine Rolle, bevor du veröffentlichst.

**Panel-Kanal:** Dieser Kanal (wo du das Panel geöffnet hast)

**Panel-Stil:** Dropdown-Menü

**Beitritts-Auto-Rolle:** Keine (Auto-Rolle ist aus)
**Steuerung:**
- ① Rollen, die Mitglieder wählen können (max. 25)...
- ② Panel-Kanal (leer für diesen Kanal)...
- ③ Panel-Stil...
  - 📋 Dropdown-Menü
  - 🔘 Umschalt-Schaltflächen (max. 5 Rollen)
- Beitritts-Auto-Rolle (leer für keine)...
- 🚀 Panel veröffentlichen
- 👋 Auto-Rolle speichern
- ↩️ 🔙 Zurück zum Hauptmenü
**✅ Beitritts-Verifizierung**
**Beitritts-Verifizierung**
Wählen Sie Tor-Kanal, verifizierte Rolle und Wartezeit und drücken Sie Speichern. Mitglieder, die die Beitrittsfilter passieren, müssen vor Ablauf den Button in diesem Kanal drücken.

Tor-Kanal: Noch kein Kanal gewählt

Verifizierte Rolle: Keine Rolle (der Button löscht nur den Wartestatus)

Verifizierung läuft ab nach: 86400 Sekunden
**Steuerung:**
- Tor-Kanal wählen
- Verifizierte Rolle wählen
- Wie lange dürfen Mitglieder warten?
  - 1 Stunde
  - 6 Stunden
  - 24 Stunden
  - 3 Tage
  - Läuft nie ab
- 💾 Speichern
- ↩️ 🔙 Zurück zum Hauptmenü
**Statusübersicht — nach dem Speichern**
**⚙️ Kumiho System-Einrichtungsmenü**
Bitte wähle aus dem Menü unten das System, das du konfigurieren möchtest.

📊 Systemstatus

- Log-System: ✅ Installiert
- Ticket-System: ✅ Installiert
- Private Voice-Räume: ✅ Installiert
- Level-System: ✅ Installiert
- Bewerbungssystem: ✅ Installiert
- Vorschlagssystem: ✅ Installiert
- AutoMod: ✅ Installiert
- Forum-Systeme: ✅ Installiert
- Giveaway-System: ✅ Installiert
- Sprache: ✅ Installiert
- Begrüßung: ✅ Installiert

### Einstieg zum Wirtschaftspanel
**ℹ️ Wirtschafts-Panel**
Drücke auf **Kaufen**, um einen Gegenstand zu kaufen, und auf **Gegenstand verkaufen**, um einen zu verkaufen; Auswahl, Menge und Bestätigung laufen alle im Panel.
*Kumiho • /econpanel*
**Steuerung:**
- 🛒 Kaufen
- 🪙 Gegenstand verkaufen
- 💰 Guthaben
- 🎒 Inventar

#### Innere Abläufe des Wirtschaftspanels (Kaufliste, Bestätigung)
🛒 Wähle einen Gegenstand aus dem Shop:
- Wähle einen Gegenstand…
  - Fishing Rod 🎣 — 500 Münzen
  - Hunting Rifle 🎯 — 1,000 Münzen
  - Steel Pickaxe ⛏️ — 2,000 Münzen
  - Lucky Gem 💎 — 2,500 Münzen
  - Shield Padlock 🔒 — 1,500 Münzen
  - Gold Bank Card 💳 — 3,000 Münzen
  - Four-Leaf Clover 🍀 — 800 Münzen
  - Scratch Card 🎟️ — 200 Münzen
  - Wheat Seeds 🌾 — 50 Münzen
  - Carrot Seeds 🥕 — 100 Münzen
  - Melon Seeds 🍈 — 200 Münzen
  - Engagement Ring 💍 — 50,000 Münzen
  - Custom Color Perk 🎨 — 50,000 Münzen
  - Custom Title Perk 🏷️ — 100,000 Münzen
  - Master's Crown 👑 — 250,000 Münzen
**Kaufbestätigung**
**Fishing Rod 🎣** wird für `500` Münzen gekauft.\nBestätigen?
- ✅ Bestätigen
- ❌ Abbrechen

### Einstieg zum Verlosungspanel
**🎉 Verlosung starten**
Klicke auf die Schaltfläche unten, gib Dauer und Gewinn im Formular ein, bestätige, und die Verlosung startet. Du musst keinen Befehl oder ein Dauerformat eingeben.
- Kanal: <#2002>
*Kumiho • Verlosungs-System*
**Steuerung:**
- 🎉 Verlosung starten

#### Innere Abläufe des Verlosungspanels (Startformular, Bestätigung)
- 🎉 Verlosung starten
**🎉 Verlosung starten**
- Dauer — Z. B.: 10m, 2h, 30s, 1d (eine reine Zahl bedeutet Minuten)
- Gewinn — Z. B.: Nitro, 1000 Punkte…
- Coin-/XP-Gewinn (optional) — Optional: coins:500 oder xp:250
- ✅ Bestätigen & Starten
- ❌ Abbrechen

### Info-Panel zu Support-Tickets
**🎫 Einrichtung des Ticket-Systems**
Klicke auf die Schaltfläche **Support-Panel senden**, um das Panel, über das Nutzer Support-Anfragen öffnen können, in diesen Kanal zu senden.

Konfiguriere Kategorie, Teamrollen und Log-Kanal über dieses Panel oder das **Web-Dashboard**.

💾 Speichern ist zunächst deaktiviert; es wird aktiviert, sobald du oben deine Auswahl triffst.
- Panel einrichten: `/ticket` • `f.ticket`
- Support-Panel senden: `/ticket setup` • `f.ticket setup`
- Mitglied hinzufügen / entfernen: `/ticket add|remove`
- Ticket übernehmen: Das Support-Team kann ein Ticket über die Schaltfläche Übernehmen im Ticket-Panel übernehmen.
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
- ❓ Beispielverwendung

### Wenn die Berechtigung fehlt
**❌ Zugriff verweigert**
Du benötigst folgende Berechtigung(en), um diesen Befehl zu verwenden: `Mitglieder bannen`.
Diese Berechtigung gehört meist zu einer Rolle — bitte einen Server-Administrator, wenn du sie haben solltest.
Gib `f.help ban` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Beispielverwendung

### Wenn eine besondere Rolle nötig ist
**❌ Zugriff verweigert**
Du hast nicht die über das Webpanel zugewiesene Sonderrolle, die für die Verwendung dieses Befehls erforderlich ist. Bitte einen Server-Administrator, wenn du sie haben solltest.
Gib `f.help timeout` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Beispielverwendung

### Wenn ein erforderliches Argument fehlt
**❌ Fehlende Information**
Die Information `user` fehlt. Fülle den Befehl korrekt aus und versuche es erneut.

**Beispiel für die Verwendung:** `f.warn <user> [reason]`
Gib `f.help warn` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Beispielverwendung

### Wenn zu oft verwendet (Wartezeit)
**⏳ Bitte einen Moment warten**
Du musst **720 Minuten** warten, bevor du diesen Befehl erneut verwenden kannst.
Gib `f.help daily` für die richtige Verwendung ein.
**Steuerung:**
- ❓ Beispielverwendung

### Wenn die Rolle auf oder über dem Bot liegt (Belohnung kann nicht gespeichert werden)
**❌ Rolle über dem Bot**
<@&4004> ist auf oder über meiner höchsten Rolle; ich kann sie nicht vergeben, daher wurde die Belohnung nicht gespeichert. Wähle eine niedrigere Rolle.
*Kumiho • /level reward_add*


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
Aktuell: **Deutsch** (deine Präferenz) · Server-Standard: **English**

Wähle eine Sprache oder setze deine zurück.
**Steuerung:**
- Türkçe
- English
- Deutsch ✅ [disabled]
- Français
- Español
- Zurücksetzen

### Persönliches Sprachpanel (Adminsicht)
**🌐 Deine Sprache**
Aktuell: **Deutsch** (deine Präferenz) · Server-Standard: **English**

Wähle eine Sprache oder setze deine zurück.
**Steuerung:**
- Türkçe
- English
- Deutsch ✅ [disabled]
- Français
- Español
- Zurücksetzen
- Server: Türkçe
- Server: English ✅ [disabled]
- Server: Deutsch
- Server: Français
- Server: Español

Nach der Auswahl öffnet sich die Tour in der gewählten Sprache (siehe Abschnitt 2).
