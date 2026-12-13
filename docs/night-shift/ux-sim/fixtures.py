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


def capture_send(store):
    """ctx.send yerine gecen gonderme yakalayici (store'a kwargs ekler)."""

    async def _send(*args, **kwargs):
        kwargs.setdefault("_args", args)
        store.append(kwargs)
        return SimpleNamespace(id=4242)

    return _send


__all__ = [
    "BOT_USER_NAME",
    "FakeChannel",
    "FakeDB",
    "FakeGuild",
    "FakeMember",
    "FakeRole",
    "capture_send",
    "make_example_server",
]
