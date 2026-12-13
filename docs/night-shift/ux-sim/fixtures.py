"""Sahte Discord fixture'lari (UX-SIM1 snapshot ureteci).

Gercek Discord baglantisi YOK: bu nesneler yalniz botun kendi render
yollarina (embed/view/link kuran fonksiyonlara) girdi saglar; gorunur
metinler her zaman gercek koddan render edilir. Sunucu geneldir:
kanallar #genel / #duyurular / #mod-log, roller Kurucu / Moderator /
Uye, ornek bot kullanici adi "Kumiho".
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

GUILD_ID = 3001
GUILD_NAME = "Example Community"

BOT_USER_NAME = "Kumiho"  # ornek bot kullanici adi (fixture)

KURUCU_ID = 1001
MOD_ID = 1002
UYE_ID = 1003
BOT_MEMBER_ID = 1009


async def _noop(*args, **kwargs):
    return None


class FakeDB:
    """Locale dagitimi + sessiz tablolar icin mini sahte DB.

    get_user_locale/get_guild_locale, snapshot'in locale'i degistirebilmesi
    icin `locale` alanindan okur. Bilinmeyen tum coroutine'ler None doner
    (ornegin ticket_settings fetchone'i -> None, panel varsayilani renderi).
    """

    def __init__(self, locale="tr"):
        self.locale = locale
        self.users = {}
        self.guilds = {}

    async def get_user_locale(self, user_id):
        if str(user_id) in self.users:
            return self.users[str(user_id)]
        return (self.locale, "explicit")

    async def get_guild_locale(self, guild_id):
        if str(guild_id) in self.guilds:
            return self.guilds[str(guild_id)]
        return self.locale

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.users[str(user_id)] = (locale, source)

    async def set_guild_locale(self, guild_id, locale):
        self.guilds[str(guild_id)] = locale

    async def fetchone(self, query, *args):
        return None

    async def fetchall(self, query, *args):
        return []

    async def execute(self, query, *args):
        return None

    async def mark_locale_prompt_seen(self, *args):
        return None

    def __getattr__(self, name):
        # Bilinmeyen DB yuzeyi: sessiz no-op coroutine (render kirilmaz).
        return _noop


class FakeRole:
    def __init__(self, role_id, name):
        self.id = role_id
        self.name = name
        self.mention = f"<@&{role_id}>"

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeRole {self.name}>"


class FakeMember:
    def __init__(self, user_id, name, roles, guild_permissions, bot=False):
        self.id = user_id
        self.name = name
        self.display_name = name
        self.mention = f"<@{user_id}>"
        self.roles = list(roles)
        self.guild_permissions = guild_permissions
        self.bot = bot
        self.display_avatar = SimpleNamespace(
            url=f"https://example.invalid/avatar-{user_id}.png"
        )
        self.avatar = self.display_avatar


class FakeChannel:
    def __init__(self, channel_id, name, guild=None):
        self.id = channel_id
        self.name = name
        self.mention = f"<#{channel_id}>"
        self.guild = guild
        self.sent = []  # (args, kwargs) kaydi

    async def send(self, *args, **kwargs):
        self.sent.append((args, kwargs))
        return SimpleNamespace(id=7700 + self.id)

    def permissions_for(self, member):
        import discord

        return discord.Permissions.all()


class FakeGuild:
    def __init__(self, guild_id, name, owner_id, roles, channels, members):
        self.id = guild_id
        self.name = name
        self.owner_id = owner_id
        self.roles = list(roles)
        self.channels = list(channels)
        self.members = list(members)
        self.me = next((m for m in members if m.bot), None)
        self._by_id = {item.id: item for item in (*roles, *channels, *members)}

    def get_member(self, user_id):
        return next((m for m in self.members if m.id == user_id), None)

    def get_role(self, role_id):
        return next((r for r in self.roles if r.id == role_id), None)

    def get_channel(self, channel_id):
        return next((c for c in self.channels if c.id == channel_id), None)


def make_example_server():
    """Generic ornek sunucu: 3 kanal, 3 tasarim rolu, 4 uye (bot dahil)."""
    import discord

    rol_kurucu = FakeRole(4001, "Kurucu")
    rol_mod = FakeRole(4002, "Moderatör")
    rol_uye = FakeRole(4003, "Üye")

    uye_perms = discord.Permissions(
        send_messages=True, view_channel=True, connect=True, read_message_history=True
    )
    mod_perms = discord.Permissions(
        send_messages=True,
        view_channel=True,
        connect=True,
        read_message_history=True,
        kick_members=True,
        ban_members=True,
        manage_messages=True,
        moderate_members=True,
    )

    kurucu = FakeMember(
        KURUCU_ID, "mayasem", [rol_kurucu], discord.Permissions.all()
    )
    moderator = FakeMember(MOD_ID, "deniz", [rol_mod], mod_perms)
    uye = FakeMember(UYE_ID, "alex", [rol_uye], uye_perms)
    bot_uye = FakeMember(
        BOT_MEMBER_ID, BOT_USER_NAME, [], discord.Permissions.all(), bot=True
    )

    kanal_genel = FakeChannel(2001, "genel")
    kanal_duyurular = FakeChannel(2002, "duyurular")
    kanal_mod_log = FakeChannel(2003, "mod-log")
    kanallar = [kanal_genel, kanal_duyurular, kanal_mod_log]

    guild = FakeGuild(
        GUILD_ID,
        GUILD_NAME,
        owner_id=KURUCU_ID,
        roles=[rol_kurucu, rol_mod, rol_uye],
        channels=kanallar,
        members=[kurucu, moderator, uye, bot_uye],
    )
    for kanal in kanallar:
        kanal.guild = guild

    return SimpleNamespace(
        guild=guild,
        kanallar=kanallar,
        kanal_genel=kanal_genel,
        kanal_duyurular=kanal_duyurular,
        kanal_mod_log=kanal_mod_log,
        roller=[rol_kurucu, rol_mod, rol_uye],
        rol_kurucu=rol_kurucu,
        rol_mod=rol_mod,
        rol_uye=rol_uye,
        kurucu=kurucu,
        moderator=moderator,
        uye=uye,
        bot_uye=bot_uye,
    )


FAKE_LATENCY_SECONDS = 0.042


def pin_fake_latency(bot):
    """Sahte botun latency'sini sonlu sabitle (Harness v2 notu 5).

    Baglanmamis botta `bot.latency` nan/inf doner; tur demo embed'i bunu
    "olculemiyor" diye basar. Snapshot subprocess'inde bot sinifina sonlu
    degerli property takilir (canli bot etkilenmez). Basarisiz olursa
    sessizce gecilir.
    """
    try:
        type(bot).latency = property(lambda self: FAKE_LATENCY_SECONDS)
    except Exception:  # pragma: no cover - savunma
        pass
    return bot


# ---------------------------------------------------------------------------
# Statik SONUC embed fixture'lari (Harness v2 notu 3).
#
# Her komutun yardim sayfasina eklenen "ornek sonuc" bolumu bu tablodan
# beslenir. Satirlar fixture sunucusuyla (alex/deniz/mayasem uyeleri,
# #genel/#duyurular/#mod-log kanallari) yazilmis ornek basarili cikti
# metinleridir; gercek render'in yerini tutmaz, persona'nin "sonuc
# ekrani nasil gorunur" sorusunu yanitlar. Tam-adi eslesmeyen alt
# komutlar cog kategorisine gore yerellesik sablona duser.
# ---------------------------------------------------------------------------

RESULT_EXAMPLES = {
    "tr": {
        "ping": ["**🏓 Pong!**", "- Bot gecikmesi: `42 ms`"],
        "help": ["**❓ Yardım**", "- Komut listesi ve kategori secimi acildi."],
        "kick": ["**👢 Üye uzaklaştırıldı**", "- alex sunucudan uzaklaştırıldı. Sebep: örnek sebep"],
        "ban": ["**🔨 Üye yasaklandı**", "- alex sunucudan yasaklandı. Sebep: örnek sebep"],
        "softban": ["**🧹 Üye yumuşak yasaklandı**", "- alex yasaklandı ve son mesajları silindi."],
        "unban": ["**✅ Yasak kaldırıldı**", "- alex artık sunucuya tekrar katılabilir."],
        "timeout": ["**⏱️ Üyeye zaman aşımı uygulandı**", "- alex 10 dakika susturuldu. Sebep: örnek sebep"],
        "untimeout": ["**⏱️ Zaman aşımı kaldırıldı**", "- alex tekrar konuşabilir."],
        "warn": ["**⚠️ Uyarı verildi**", "- alex uyarıldı. Toplam uyarı: 1. Sebep: örnek sebep"],
        "warns": ["**⚠️ Uyarılar**", "- alex: 1 uyarı (örnek sebep)"],
        "clearwarn": ["**✅ Uyarılar temizlendi**", "- alex'in uyarıları silindi."],
        "purge": ["**🧹 Temizlik tamamlandı**", "- #genel kanalında 25 mesaj silindi."],
        "nuke": ["**☢️ Kanal yenilendi**", "- #genel kanalı silinip yeniden oluşturuldu."],
        "slowmode": ["**⏳ Yavaş mod açıldı**", "- #genel kanalında mesaj aralığı 5 saniye oldu."],
        "modpanel": ["**🛡️ Moderatör Kontrol Paneli**", "- Butonlu panel açıldı; işlem üye seçimi ve onaydan geçer."],
        "modlogs": ["**📜 Moderasyon kayıtları**", "- Son işlemler listelendi (kick/ban/warn)."],
        "setup": ["**⚙️ Kumiho Sistem Kurulum Menüsü**", "- Bir sistem seçip ayarlarına geçebilirsiniz."],
        "language": ["**🌐 Dil**", "- Dil tercihiniz kaydedildi."],
        "tur": ["**🧭 Tur**", "- Adım adım tur başlatıldı."],
        "daily": ["**🎁 Günlük ödül**", "- **+500** coin hesabınıza eklendi. Yarın tekrar gelin!"],
        "wallet": ["**💰 Cüzdan**", "- Bakiye: **1.250** coin"],
        "inventory": ["**🎒 Envanter**", "- 🗡️ Demir Kılıç x1"],
        "market": ["**🛒 Market**", "- Eşya listesi gösterildi; satın almak için paneli kullanın."],
        "pay": ["**💸 Ödeme gönderildi**", "- Belirtilen miktar karşı tarafa aktarıldı."],
        "work": ["**💼 Çalışma tamamlandı**", "- Mesainizden **+120** coin kazandınız."],
        "leaderboard": ["**🏆 Liderlik tablosu**", "- En zengin üyeler listelendi."],
        "rank": ["**⭐ Seviye kartı**", "- alex — Seviye 4, XP 320/500"],
        "level": ["**⭐ Seviye sistemi**", "- Seviye ayarları gösterildi."],
        "avatar": ["**🖼️ Avatar**", "- alex kullanıcısının avatarı gösterildi."],
        "userinfo": ["**👤 Kullanıcı bilgisi**", "- alex — katıldı: örnek tarih, roller: Üye"],
        "about": ["**🤖 Kumiho**", "- Sürüm ve sistem bilgisi gösterildi."],
        "suggest": ["**💡 Öneri**", "- Öneriniz öneri kanalında paylaşıldı."],
        "ticket": ["**🎫 Destek bileti**", "- Biletiniz oluşturuldu; ekip en kısa sürede dönüş yapacak."],
        "giveaway": ["**🎉 Çekiliş**", "- Çekiliş başlatıldı; katılım için tepki bırakın."],
        "say": ["**💬 Mesaj**", "- Metniniz kanala gönderildi."],
        "8ball": ["**🎱 8-ball**", "- Topun cevabı: Evet."],
        "coinflip": ["**🪙 Yazı tura**", "- Sonuç: Yazı"],
        "rps": ["**✂️ Taş kâğıt makas**", "- Kazandınız!"],
        "trivia": ["**❓ Bilgi yarışması**", "- Doğru cevap! **+50** coin"],
        "cat": ["**🐱 Kedi**", "- Rastgele bir kedi görseli gönderildi."],
        "dog": ["**🐶 Köpek**", "- Rastgele bir köpek görseli gönderildi."],
        "meme": ["**😂 Meme**", "- Rastgele bir meme gönderildi."],
        "joke": ["**😄 Şaka**", "- Rastgele bir şaka gönderildi."],
        "fact": ["**📚 Bilgi**", "- Rastgele bir bilgi gönderildi."],
        "choose": ["**🎲 Seçim**", "- Seçildi: pizza"],
        "roll": ["**🎲 Zar**", "- **42** geldi."],
        "kayit": ["**📝 Kayıt**", "- Üye kaydı oluşturuldu."],
    },
    "en": {
        "ping": ["**🏓 Pong!**", "- Bot latency: `42 ms`"],
        "help": ["**❓ Help**", "- Command list and category selection opened."],
        "kick": ["**👢 Member kicked**", "- alex was kicked from the server. Reason: example reason"],
        "ban": ["**🔨 Member banned**", "- alex was banned from the server. Reason: example reason"],
        "softban": ["**🧹 Member soft-banned**", "- alex was banned and their recent messages were deleted."],
        "unban": ["**✅ Ban removed**", "- alex can join the server again."],
        "timeout": ["**⏱️ Member timed out**", "- alex was muted for 10 minutes. Reason: example reason"],
        "untimeout": ["**⏱️ Timeout removed**", "- alex can speak again."],
        "warn": ["**⚠️ Warning issued**", "- alex was warned. Total warnings: 1. Reason: example reason"],
        "warns": ["**⚠️ Warnings**", "- alex: 1 warning (example reason)"],
        "clearwarn": ["**✅ Warnings cleared**", "- alex's warnings were deleted."],
        "purge": ["**🧹 Cleanup complete**", "- 25 messages were deleted in #genel."],
        "nuke": ["**☢️ Channel recreated**", "- The #genel channel was deleted and recreated."],
        "slowmode": ["**⏳ Slowmode enabled**", "- Message interval in #genel is now 5 seconds."],
        "modpanel": ["**🛡️ Moderator Control Panel**", "- Button panel opened; actions pass through member selection and confirmation."],
        "modlogs": ["**📜 Moderation records**", "- Recent actions listed (kick/ban/warn)."],
        "setup": ["**⚙️ Kumiho System Setup Menu**", "- Pick a system to open its settings."],
        "language": ["**🌐 Language**", "- Your language preference was saved."],
        "tour": ["**🧭 Tour**", "- The step-by-step tour started."],
        "daily": ["**🎁 Daily reward**", "- **+500** coins added to your account. Come back tomorrow!"],
        "wallet": ["**💰 Wallet**", "- Balance: **1,250** coins"],
        "inventory": ["**🎒 Inventory**", "- 🗡️ Iron Sword x1"],
        "market": ["**🛒 Market**", "- Item list shown; use the panel to buy."],
        "pay": ["**💸 Payment sent**", "- The amount was transferred to the other user."],
        "work": ["**💼 Work complete**", "- You earned **+120** coins from your shift."],
        "leaderboard": ["**🏆 Leaderboard**", "- Richest members listed."],
        "rank": ["**⭐ Level card**", "- alex — Level 4, XP 320/500"],
        "level": ["**⭐ Level system**", "- Level settings shown."],
        "avatar": ["**🖼️ Avatar**", "- alex's avatar was shown."],
        "userinfo": ["**👤 User info**", "- alex — joined: example date, roles: Member"],
        "about": ["**🤖 Kumiho**", "- Version and system info shown."],
        "suggest": ["**💡 Suggestion**", "- Your suggestion was posted in the suggestion channel."],
        "ticket": ["**🎫 Support ticket**", "- Your ticket was created; the team will reply soon."],
        "giveaway": ["**🎉 Giveaway**", "- Giveaway started; react to enter."],
        "say": ["**💬 Message**", "- Your text was posted to the channel."],
        "8ball": ["**🎱 8-ball**", "- The ball says: Yes."],
        "coinflip": ["**🪙 Coin flip**", "- Result: Heads"],
        "rps": ["**✂️ Rock paper scissors**", "- You won!"],
        "trivia": ["**❓ Trivia**", "- Correct answer! **+50** coins"],
        "cat": ["**🐱 Cat**", "- A random cat image was sent."],
        "dog": ["**🐶 Dog**", "- A random dog image was sent."],
        "meme": ["**😂 Meme**", "- A random meme was sent."],
        "joke": ["**😄 Joke**", "- A random joke was sent."],
        "fact": ["**📚 Fact**", "- A random fact was sent."],
        "choose": ["**🎲 Choice**", "- Chosen: pizza"],
        "roll": ["**🎲 Roll**", "- Rolled **42**."],
        "kayit": ["**📝 Registration**", "- Member registration created."],
    },
    "de": {
        "ping": ["**🏓 Pong!**", "- Bot-Latenz: `42 ms`"],
        "help": ["**❓ Hilfe**", "- Befehlsliste und Kategorieauswahl geöffnet."],
        "kick": ["**👢 Mitglied gekickt**", "- alex wurde vom Server gekickt. Grund: Beispielgrund"],
        "ban": ["**🔨 Mitglied gebannt**", "- alex wurde vom Server gebannt. Grund: Beispielgrund"],
        "softban": ["**🧹 Mitglied soft-gebannt**", "- alex wurde gebannt und seine letzten Nachrichten gelöscht."],
        "unban": ["**✅ Bann aufgehoben**", "- alex kann dem Server wieder beitreten."],
        "timeout": ["**⏱️ Mitglied stummgeschaltet**", "- alex wurde für 10 Minuten stummgeschaltet. Grund: Beispielgrund"],
        "untimeout": ["**⏱️ Stummschaltung aufgehoben**", "- alex kann wieder schreiben."],
        "warn": ["**⚠️ Verwarnung erteilt**", "- alex wurde verwarnt. Verwarnungen gesamt: 1. Grund: Beispielgrund"],
        "warns": ["**⚠️ Verwarnungen**", "- alex: 1 Verwarnung (Beispielgrund)"],
        "clearwarn": ["**✅ Verwarnungen gelöscht**", "- alex' Verwarnungen wurden gelöscht."],
        "purge": ["**🧹 Aufräumen fertig**", "- 25 Nachrichten wurden in #genel gelöscht."],
        "nuke": ["**☢️ Kanal neu erstellt**", "- Der Kanal #genel wurde gelöscht und neu erstellt."],
        "slowmode": ["**⏳ Langsamer Modus an**", "- Nachrichtenintervall in #genel jetzt 5 Sekunden."],
        "modpanel": ["**🛡️ Moderator-Kontrollpanel**", "- Button-Panel geöffnet; Aktionen laufen über Mitgliederauswahl und Bestätigung."],
        "modlogs": ["**📜 Moderationsprotokoll**", "- Aktuelle Aktionen gelistet (Kick/Bann/Verwarnung)."],
        "setup": ["**⚙️ Kumiho System-Einrichtungsmenü**", "- Wählen Sie ein System, um seine Einstellungen zu öffnen."],
        "language": ["**🌐 Sprache**", "- Ihre Spracheinstellung wurde gespeichert."],
        "tour": ["**🧭 Tour**", "- Die Schritt-für-Schritt-Tour wurde gestartet."],
        "daily": ["**🎁 Tagesbonus**", "- **+500** Münzen gutgeschrieben. Kommen Sie morgen wieder!"],
        "wallet": ["**💰 Geldbörse**", "- Kontostand: **1.250** Münzen"],
        "inventory": ["**🎒 Inventar**", "- 🗡️ Eisenschwert x1"],
        "market": ["**🛒 Markt**", "- Artikelliste angezeigt; Kauf über das Panel."],
        "pay": ["**💸 Zahlung gesendet**", "- Der Betrag wurde an den anderen Nutzer überwiesen."],
        "work": ["**💼 Arbeit erledigt**", "- Sie haben **+120** Münzen verdient."],
        "leaderboard": ["**🏆 Rangliste**", "- Die reichsten Mitglieder werden gelistet."],
        "rank": ["**⭐ Level-Karte**", "- alex — Level 4, XP 320/500"],
        "level": ["**⭐ Level-System**", "- Level-Einstellungen angezeigt."],
        "avatar": ["**🖼️ Avatar**", "- alex' Avatar wurde angezeigt."],
        "userinfo": ["**👤 Nutzerinfo**", "- alex — beigetreten: Beispieldatum, Rollen: Mitglied"],
        "about": ["**🤖 Kumiho**", "- Versions- und Systeminfo angezeigt."],
        "suggest": ["**💡 Vorschlag**", "- Ihr Vorschlag wurde im Vorschlagskanal gepostet."],
        "ticket": ["**🎫 Support-Ticket**", "- Ihr Ticket wurde erstellt; das Team antwortet bald."],
        "giveaway": ["**🎉 Verlosung**", "- Verlosung gestartet; reagieren Sie zur Teilnahme."],
        "say": ["**💬 Nachricht**", "- Ihr Text wurde in den Kanal gepostet."],
        "8ball": ["**🎱 8-Ball**", "- Die Kugel sagt: Ja."],
        "coinflip": ["**🪙 Münzwurf**", "- Ergebnis: Kopf"],
        "rps": ["**✂️ Schere Stein Papier**", "- Sie haben gewonnen!"],
        "trivia": ["**❓ Quiz**", "- Richtige Antwort! **+50** Münzen"],
        "cat": ["**🐱 Katze**", "- Ein zufälliges Katzenbild wurde gesendet."],
        "dog": ["**🐶 Hund**", "- Ein zufälliges Hundebild wurde gesendet."],
        "meme": ["**😂 Meme**", "- Ein zufälliges Meme wurde gesendet."],
        "joke": ["**😄 Witz**", "- Ein zufälliger Witz wurde gesendet."],
        "fact": ["**📚 Fakt**", "- Ein zufälliger Fakt wurde gesendet."],
        "choose": ["**🎲 Auswahl**", "- Gewählt: Pizza"],
        "roll": ["**🎲 Würfel**", "- **42** gewürfelt."],
        "kayit": ["**📝 Registrierung**", "- Mitgliederregistrierung erstellt."],
    },
}

# Cog kategorisine gore yerellesik sonuc sablonlari ({cmd} = nitelikli ad).
RESULT_TEMPLATES = {
    "tr": {
        "fun": ["**🎮 Sonuç**", "- `{cmd}` çalıştırıldı; eğlenceli çıktı gösterildi."],
        "economy": ["**💰 Ekonomi**", "- `{cmd}` tamamlandı, bakiyeniz güncellendi."],
        "moderation": ["**🛡️ Moderasyon**", "- `{cmd}` işlemi uygulandı ve #mod-log kanalına kaydedildi."],
        "setup": ["**⚙️ Kurulum**", "- `{cmd}` ayarı kaydedildi."],
        "ticket": ["**🎫 Destek**", "- `{cmd}` tamamlandı; ekip bilgilendirildi."],
        "level": ["**⭐ Seviye**", "- `{cmd}` tamamlandı; XP ve seviye bilgisi güncellendi."],
        "form": ["**📋 Başvuru**", "- `{cmd}` tamamlandı; başvuru durumu güncellendi."],
        "giveaway": ["**🎉 Çekiliş**", "- `{cmd}` tamamlandı."],
        "voice": ["**🎙️ Ses**", "- `{cmd}` uygulandı; ses odası durumu güncellendi."],
        "generic": ["**✅ Tamamlandı**", "- `{cmd}` başarıyla çalıştırıldı ve sonucu gösterildi."],
    },
    "en": {
        "fun": ["**🎮 Result**", "- `{cmd}` ran; a fun result was shown."],
        "economy": ["**💰 Economy**", "- `{cmd}` completed; your balance was updated."],
        "moderation": ["**🛡️ Moderation**", "- `{cmd}` was applied and logged to #mod-log."],
        "setup": ["**⚙️ Setup**", "- The `{cmd}` setting was saved."],
        "ticket": ["**🎫 Support**", "- `{cmd}` completed; the team was notified."],
        "level": ["**⭐ Level**", "- `{cmd}` completed; XP and level info updated."],
        "form": ["**📋 Application**", "- `{cmd}` completed; application status updated."],
        "giveaway": ["**🎉 Giveaway**", "- `{cmd}` completed."],
        "voice": ["**🎙️ Voice**", "- `{cmd}` applied; voice room state updated."],
        "generic": ["**✅ Done**", "- `{cmd}` ran successfully and its result was shown."],
    },
    "de": {
        "fun": ["**🎮 Ergebnis**", "- `{cmd}` wurde ausgeführt; ein lustiges Ergebnis wurde gezeigt."],
        "economy": ["**💰 Wirtschaft**", "- `{cmd}` abgeschlossen; Ihr Guthaben wurde aktualisiert."],
        "moderation": ["**🛡️ Moderation**", "- `{cmd}` wurde angewendet und in #mod-log protokolliert."],
        "setup": ["**⚙️ Einrichtung**", "- Die Einstellung `{cmd}` wurde gespeichert."],
        "ticket": ["**🎫 Support**", "- `{cmd}` abgeschlossen; das Team wurde informiert."],
        "level": ["**⭐ Level**", "- `{cmd}` abgeschlossen; XP- und Levelinfo aktualisiert."],
        "form": ["**📋 Bewerbung**", "- `{cmd}` abgeschlossen; Bewerbungsstatus aktualisiert."],
        "giveaway": ["**🎉 Verlosung**", "- `{cmd}` abgeschlossen."],
        "voice": ["**🎙️ Sprache**", "- `{cmd}` angewendet; Raumstatus aktualisiert."],
        "generic": ["**✅ Fertig**", "- `{cmd}` wurde erfolgreich ausgeführt und das Ergebnis angezeigt."],
    },
}

_COG_TEMPLATE_HINTS = (
    ("fun", ("fun",)),
    ("economy", ("econom", "wallet", "market", "farm", "gamble")),
    ("moderation", ("moderat", "settings", "permissions", "categorypermission")),
    ("setup", ("setup", "language")),
    ("ticket", ("ticket",)),
    ("level", ("level",)),
    ("form", ("form",)),
    ("giveaway", ("giveaway",)),
    ("voice", ("voice",)),
)


def result_example(locale, qualified_name, cog_name=None):
    """Komut icin statik ornek sonuc satirlari (fixture).

    Eslesme sirasi: tam nitelikli ad -> ust-duzey ad -> cog sablonu ->
    genel sablon. Her zaman en az 2 satir doner.
    """
    examples = RESULT_EXAMPLES.get(locale) or RESULT_EXAMPLES["en"]
    templates = RESULT_TEMPLATES.get(locale) or RESULT_TEMPLATES["en"]
    lines = examples.get(qualified_name)
    if lines is None:
        lines = examples.get(qualified_name.split(" ")[0])
    if lines is not None:
        return list(lines)
    cog_l = (cog_name or "").lower()
    for kind, hints in _COG_TEMPLATE_HINTS:
        if any(h in cog_l for h in hints):
            return [row.format(cmd=qualified_name) for row in templates[kind]]
    return [row.format(cmd=qualified_name) for row in templates["generic"]]


def capture_send(store):
    """ctx.send yerine gecen gonderme yakalayici (store'a kwargs ekler)."""

    async def _send(*args, **kwargs):
        kwargs.setdefault("_args", args)
        store.append(kwargs)
        return SimpleNamespace(id=4242)

    return _send


__all__ = [
    "BOT_USER_NAME",
    "FAKE_LATENCY_SECONDS",
    "RESULT_EXAMPLES",
    "RESULT_TEMPLATES",
    "FakeChannel",
    "FakeDB",
    "FakeGuild",
    "FakeMember",
    "FakeRole",
    "capture_send",
    "make_example_server",
    "pin_fake_latency",
    "result_example",
]
