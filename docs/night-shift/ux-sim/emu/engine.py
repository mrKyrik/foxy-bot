"""UX emulator engine: real bot renders behind a session API.

The bot's own render paths are executed (MyHelp, HelpTourView,
ModPanelView, SetupMainView, LanguagePanelView, error embeds) against
fake members/channels from the sibling ``fixtures.py`` and a FakeDB.
No Discord connection, no token use: the bot object is only ever used
as a cog/command registry (``load_cogs`` + callbacks), never logged in.
"""

from __future__ import annotations

import asyncio
import inspect
import math
import os
import re
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

# --- repo layout -----------------------------------------------------------
EMU_DIR = os.path.dirname(os.path.abspath(__file__))
UXSIM_DIR = os.path.dirname(EMU_DIR)
REPO_ROOT = os.path.abspath(os.path.join(UXSIM_DIR, "..", "..", ".."))
for _p in (REPO_ROOT, UXSIM_DIR, EMU_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("TOKEN", "emu-local-not-a-real-token")
os.environ.setdefault("JWT_SECRET", "emu-local-not-a-real-secret-0123456789abcd")
# The emulator simulates a deployment where the bot owner has enabled
# logic flows (FLOW-UX-PERSONA2): without this, core.flows'
# global_kill_switch_active() defaults every flow test to
# denied_ceiling (kill_switch_global) and the whole Phase-2 lifecycle
# is unobservable in the sandbox. The kill-switch-off state stays
# covered by unit tests that patch the env explicitly.
os.environ.setdefault("FLOW_ENABLED", "1")

import fixtures as fx  # noqa: E402  (sibling harness fakes)
from fakes import FakeDMChannel, FakeInteraction, FakeMessage, EmuContext, InboundMessage, _TypingCM, capture_send, make_capture_send  # noqa: E402

SUPPORTED_LOCALES = ("tr", "en", "de", "fr")
BOT_NAME = "Kumiho"
BOT_MEMBER_ID = fx.BOT_MEMBER_ID
BOT_MENTION = f"<@{BOT_MEMBER_ID}>"
# FIX-R7-HE (H-R7-4): typed bot mention at message start, both the
# plain (<@id>) and nickname (<@!id>) forms a real Discord client sends.
_TYPED_BOT_MENTION_RE = re.compile(r"^<@!?(\d+)>")
DM_CHANNEL_ID = "dm"
DM_CHANNEL_NAME = "DM — Kumiho"

_PERSONA_MEMBERS = {
    "kurucu": "kurucu", "owner": "kurucu", "mayasem": "kurucu", "founder": "kurucu",
    "moderatör": "moderator", "moderator": "moderator", "mod": "moderator", "deniz": "moderator",
    "uye": "uye", "üye": "uye", "member": "uye", "alex": "uye",
    "mert": "uye2",
    # Canli persona id'leri (EVALUATION-EMU EMU-05): p1 uye, p2 kurucu
    # (owner_id eslesmeli), p3 moderator, p4 administrator sablonu,
    # p5 manage_guild/manage_channels etkinlik sablonu.
    "p1": "uye", "p2": "kurucu", "p3": "moderator",
    "p4": "yonetici", "p5": "etkinlik",
}

def _norm_locale(locale) -> str:
    loc = str(locale or "tr").lower()
    return loc if loc in SUPPORTED_LOCALES else "tr"


# EMU-HB2: actor_role aliases -> (canonical role, persona_id _make_server
# understands). Unknown roles are refused at session creation — never
# silently fallen back (P3 probed actor_role=moderator|admin and got
# the default member alex with no signal).
_ACTOR_ROLE_PERSONAS = {
    "kurucu": ("kurucu", "kurucu"), "owner": ("kurucu", "kurucu"),
    "founder": ("kurucu", "kurucu"), "mayasem": ("kurucu", "kurucu"),
    "p2": ("kurucu", "kurucu"),
    "moderator": ("moderator", "moderator"), "moderatör": ("moderator", "moderator"),
    "moderatör": ("moderator", "moderator"), "mod": ("moderator", "moderator"),
    "deniz": ("moderator", "moderator"), "p3": ("moderator", "moderator"),
    "uye": ("uye", "uye"), "üye": ("uye", "uye"), "member": ("uye", "uye"),
    "alex": ("uye", "uye"), "p1": ("uye", "uye"),
    "uye2": ("uye2", "mert"), "mert": ("uye2", "mert"),
    "yonetici": ("yonetici", "p4"), "yönetici": ("yonetici", "p4"),
    "admin": ("yonetici", "p4"), "administrator": ("yonetici", "p4"),
    "p4": ("yonetici", "p4"),
    "etkinlik": ("etkinlik", "p5"), "p5": ("etkinlik", "p5"),
}


def _resolve_actor_role(actor_role):
    """Map an actor_role alias to (canonical, persona_id) or refuse."""
    if actor_role is None:
        return None, None
    key = str(actor_role).strip().lower()
    if key not in _ACTOR_ROLE_PERSONAS:
        raise ValueError(
            f"unknown actor_role: {actor_role!r}; supported roles: "
            "kurucu, moderator, uye, uye2, yonetici, etkinlik "
            "(aliases: owner, admin, member, mod)"
        )
    return _ACTOR_ROLE_PERSONAS[key]


def _style_name(style) -> str:
    name = getattr(style, "name", None) or str(style)
    return name.rsplit(".", 1)[-1].lower()


class Session:
    def __init__(self, session_id, persona_id, locale, server, member, db=None,
                 actor_role=None):
        self.session_id = session_id
        self.persona_id = persona_id
        # EMU-HB2: canonical applied actor_role (None = persona default).
        self.actor_role = actor_role
        # EMU-HB2: structured result of the last act (ok/reason/type);
        # refusals set _act_refusal while the act runs.
        self._last_act = {"ok": True, "reason": None, "type": None}
        self._act_refusal = None
        self.locale = locale
        self.server = server
        self.member = member
        # FIX-R6-HB (H6): each session owns its FakeDB; the engine
        # swaps it onto the shared bot at act time (see
        # _activate_session), so concurrent sessions never wipe or
        # leak into each other's tables/locale dicts.
        self.db = db
        # FIX-R6-HC (H8): explicit seed opt-ins requested for this
        # session (defaults off; create_session overwrites them).
        self.moderator_grant = False
        self.automod_grant = False
        self.giveaway_grant = False
        self.suggest_channel = False
        self.hidden_channel = False
        self.forum_channel = False
        self.messages = []          # STATE mesajlari (dict)
        # control_id -> [entry dicts]: a control id (tur:next) can live on
        # several messages/views at once; entries are message-bound so a
        # retired (stopped/disabled) panel never shadows the live one.
        self.controls = {}
        self._control_seq = 0
        self.modals = {}            # modal_id -> modal nesnesi
        self.transcript = []        # markdown satirlari
        self.dm_channel = FakeDMChannel(recipient=member)
        self._active_channel_id = None  # yalniz DM/guild-kanal act'lerinde set
        self._clock = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
        self._msg_seq = 0

    def tick(self) -> str:
        self._clock += timedelta(seconds=1)
        return self._clock.isoformat()

    def advance(self, seconds) -> str:
        """Move the virtual clock forward (advance_time act, FIX-R3-H2).

        Same clock drives STATE timestamps (`tick`) and, while an act
        runs, the `time.time()` source discord.py cooldowns read — so
        advancing here makes a stated "wait N seconds" actually elapse
        inside the session instead of only on the wall clock.
        """
        self._clock += timedelta(seconds=float(seconds))
        return self._clock.isoformat()

    @property
    def guild_dict(self):
        g = self.server.guild
        return {
            "name": g.name,
            "channels": [
                # FIX-R6-HC (H8): report each channel's real seeded type
                # (text/category/forum/...) plus its parent category and
                # hidden flag, instead of labelling everything "text".
                {"id": str(c.id), "name": c.name, "topic": getattr(c, "topic", "") or "",
                 "type": (_style_name(c.type) if getattr(c, "type", None) is not None
                          else "text"),
                 "guild_id": str(g.id),
                 "category_id": (str(c.category.id)
                                 if getattr(c, "category", None) else None),
                 "hidden": bool(getattr(c, "hidden", False))}
                for c in g.channels
            ] + [{
                "id": DM_CHANNEL_ID, "name": DM_CHANNEL_NAME, "topic": "",
                "type": "dm", "guild_id": None,
                "category_id": None, "hidden": False,
            }],
            "roles": [{"id": str(r.id), "name": r.name} for r in g.roles],
        }

    def state(self):
        # FLOW12-EMUSTATE: a tick/cog send that fired since the last
        # act (outside any capture window) appears in STATE on the
        # next read, exactly like an act-sent message.
        _mirror_uncaptured_sends(self)
        return {
            "session_id": self.session_id,
            "actor_role": self.actor_role,
            "guild": self.guild_dict,
            "bot": {"id": str(BOT_MEMBER_ID), "name": BOT_NAME,
                    "mention": BOT_MENTION},
            "messages": list(self.messages),
            "modals": {
                mid: _modal_definition(entry[0] if isinstance(entry, tuple) else entry)
                for mid, entry in self.modals.items()
            },
            "hint": self._hint(),
        }

    def _hint(self):
        if self.modals:
            return "modal_submit bekleniyor: " + ", ".join(sorted(self.modals))
        return "f.help, f.tur, f.ping, f.modpanel deneyin"


# ---------------------------------------------------------------------------
# Bot singleton (tek seferlik cog yuklemesi, loop'lu idare)
# ---------------------------------------------------------------------------
class _BotHandle:
    def __init__(self):
        self.lock = threading.Lock()
        self.loop = None
        self.main = None
        self.bot = None
        # Session whose FakeDB/cooldowns/locale caches are currently
        # installed on the shared bot (H6 swap point).
        self.active_session_id = None

    def run(self, coro):
        with self.lock:
            if self.loop is None:
                self.loop = asyncio.new_event_loop()
            return self.loop.run_until_complete(coro)

    async def _load(self):
        import main as main_module

        bot = main_module.bot
        bot.db = fx.FakeDB(locale="tr")
        fx.pin_fake_latency(bot)
        # FLOW12-EMUTICK: the emu bot never logs in, so discord.py's
        # Client._ready stays MISSING and Client.wait_until_ready()
        # raises RuntimeError("Client has not been properly
        # initialised"). tasks.Loop re-raises non-valid exceptions,
        # so every cog tick loop starting at load (giveaways, polls,
        # ...) died permanently on its first iteration and
        # bot-mediated drains (web giveaway start/cancel) never ran
        # in emu (flow12-emu-scenarios §9). The emu bot is ready by
        # construction (user/guild/caches are seeded fakes below,
        # never a gateway), so install a set ready-event BEFORE
        # load_cogs() starts the loops: the real wait_until_ready()
        # then returns immediately and the loops survive. Harness
        # only -- on a live bot login() creates/sets _ready itself.
        try:
            if not bot.is_ready():
                _ready = asyncio.Event()
                _ready.set()
                bot._ready = _ready
        except Exception:
            pass
        await main_module.load_cogs()
        # EMU-HB2: pin the polls JSON store to the emu fixture file so
        # seeded/live poll records resolve identically regardless of
        # the server process cwd (the product path is cwd-relative).
        try:
            from pathlib import Path as _Path

            import Commands.polls as _polls_mod

            _polls_mod.DB_FILE = _Path(EMU_DIR) / "Data" / "polls.json"
        except Exception:
            pass
        # dispatch() self.loop kullanir; baglanmis botta loop login'de
        # dolar, emulatore handle loop'unu bagla.
        try:
            bot.loop = asyncio.get_running_loop()
        except Exception:
            pass
        # Botsahibi persona yok: gercek is_owner, bos owner_ids ile
        # application_info() (network) yoluna duser; dolu ama hicbir
        # persona'ya uymayan kume ayni False cevabini agsiz verir.
        try:
            bot.owner_ids = {0}
        except Exception:
            pass
        # get_context `origin.author.id == self.user.id` kontrolu yapar;
        # baglanmis botta self.user bot uyedir. Sahte karsiligini bagla
        # (is_owner mock'u YOK: gercek yontem persona id'lerini degerlendirir).
        try:
            bot._connection.user = SimpleNamespace(
                id=fx.BOT_MEMBER_ID, bot=True, name=fx.BOT_USER_NAME,
                display_name=fx.BOT_USER_NAME,
                mention=f"<@{fx.BOT_MEMBER_ID}>",
            )
        except Exception:
            pass
        self.main = main_module
        self.bot = bot

    def ensure(self):
        if self.bot is None:
            self.run(self._load())
        return self.bot


_HANDLE = _BotHandle()



def _reset_cooldowns(bot) -> None:
    """Oturum izolasyonu: cooldown kovalarini tek botta paylasilir.

    Gercek dispatch cooldown'lari kosar (orn. ping 5sn/kullanici); her
    emulator oturumu ayri bir evren oldugu icin kova onbellekleri acilista
    sifirlanir. Oturum icindeki tekrarlar gercek cooldown'a takilir.
    """
    try:
        cmds = list(bot.walk_commands())
    except Exception:
        return
    for cmd in cmds:
        cache = getattr(getattr(cmd, "_buckets", None), "_cache", None)
        if isinstance(cache, dict):
            cache.clear()


@contextmanager
def _session_clock_time(session: Session):
    """While an act runs, `time.time()` reads the session virtual clock.

    Belt-and-braces for any cooldown/time source that falls back to
    `time.time()` (`Cooldown.get_tokens/get_retry_after/
    update_rate_limit` when called without an explicit `current`).
    The PRIMARY discord.py 2.7.1 seam is different: `_prepare_cooldowns`
    derives "now" from `ctx.message.created_at`, stamped from the same
    session clock in `_run_real_dispatch`. Binding both sources to
    `session._clock` (FIX-R3-H2/R3-05) makes cooldown windows elapse
    on the same clock as STATE timestamps: per-message `tick()`s and
    explicit `advance_time` acts both count. Acts are serialized by
    `_BotHandle.lock`/`run_until_complete`, so no concurrent act
    observes another session's clock; the real function is always
    restored. `datetime.now()` is NOT patched (documented limitation;
    product paths that stamp wall-clock datetimes keep doing so).
    """
    real_time = time.time

    def _virtual_time() -> float:
        return session._clock.timestamp()

    time.time = _virtual_time  # type: ignore[assignment]
    try:
        yield
    finally:
        time.time = real_time


def _activate_session(session: Session) -> None:
    """Install the session's isolation surface on the shared bot (H6).

    The bot singleton is shared by every session (one cog registry),
    so per-session isolation is achieved by swapping, at act time:
    the session's own FakeDB onto ``bot.db`` (product code reads
    ``self.bot.db`` dynamically), plus — only when the active
    session actually changes — a cooldown-bucket reset and an i18n
    cache clear, the two other pieces of cross-session mutable
    state. Acts are serialized by ``_BotHandle.lock``, so the swap
    is never observed mid-act by another session.
    """
    bot = _HANDLE.bot
    if bot is None:
        return
    db = getattr(session, "db", None)
    if db is not None and getattr(bot, "db", None) is not db:
        bot.db = db
    if _HANDLE.active_session_id != session.session_id:
        _reset_cooldowns(bot)
        _clear_locale_caches()
        # FIX-R7-H1: the shared real bot's guild cache never holds
        # the emu guild, so bot.get_guild(id) returned None and
        # giveaway _end_giveaway silently skipped the winner
        # announcement. Bind the active session's guild into
        # get_guild (other ids fall through to the real lookup).
        guild = getattr(getattr(session, "server", None), "guild", None)
        if guild is not None and getattr(bot, "_emu_active_guild", None) is not guild:
            orig = getattr(_HANDLE, "_orig_get_guild", None)
            if orig is None:
                try:
                    orig = bot.get_guild
                except Exception:
                    orig = None
                _HANDLE._orig_get_guild = orig

            def _emu_get_guild(guild_id=None, _guild=guild, _orig=orig):
                if guild_id == _guild.id:
                    return _guild
                return _orig(guild_id) if _orig is not None else None

            bot.get_guild = _emu_get_guild
            bot._emu_active_guild = guild
        _HANDLE.active_session_id = session.session_id


def _session_db(session: Session):
    """The session's own FakeDB (placeholder bot DB before H6 wiring)."""
    return getattr(session, "db", None) or getattr(_HANDLE.bot, "db", None)


def _clear_locale_caches():
    try:
        import core.i18n_store as store

        for name in ("_user_locale_cache", "_guild_locale_cache"):
            cache = getattr(store, name, None)
            if isinstance(cache, dict):
                cache.clear()
    except Exception:
        pass


def _set_session_locale(session: Session) -> None:
    """Seed FakeDB + i18n caches from the session locale (opening only).

    Called once at session creation. Per-act reseeding used to wipe
    preferences the user changed mid-session (EMU-17: pick English in
    the language panel, next f.ping still Turkish).
    """
    bot = _HANDLE.bot
    db = _session_db(session)
    if db is not None:
        db.locale = session.locale
        try:
            db.users[str(session.member.id)] = (session.locale, "explicit")
        except Exception:
            pass
    _clear_locale_caches()


def _sync_session_locale(session: Session) -> None:
    """Adopt a preference changed mid-session (never reset to the seed).

    Reads the persisted user (else guild) preference from FakeDB; when
    it differs from the session locale, updates the session mirror and
    clears i18n caches so product resolvers see the new language.
    In-session panel choices therefore survive across acts.
    """
    bot = _HANDLE.bot
    db = _session_db(session)
    if db is None:
        return
    pref = None
    try:
        entry = db.users.get(str(session.member.id))
        if entry:
            pref = entry[0]
        elif session.server is not None:
            pref = db.guilds.get(str(session.server.guild.id))
    except Exception:
        pref = None
    if not pref:
        return
    pref = _norm_locale(pref)
    if pref != session.locale:
        session.locale = pref
        _clear_locale_caches()


def _make_server(persona_id: str, *, include_hidden: bool = False,
                 include_forum: bool = False):
    # FIX-R6-HC (H8): the fixture seed now carries the category and the
    # ticket channel itself; hidden/forum channels are added only when
    # the session explicitly opts in.
    server = fx.make_example_server(include_hidden=include_hidden,
                                    include_forum=include_forum)

    guild = server.guild
    # FIX-R3-H1 (R3-02): get_member_named now lives on FakeGuild itself
    # (fixtures.py) and also resolves <@id> / bare-id tokens; the former
    # engine-side name-only shim is gone — persona members appended
    # below are found dynamically through guild.members.
    # Context.bot_permissions reads channel.type; seeded channels carry
    # their real type from FakeChannel.__init__, so only fill a missing
    # one — never overwrite category/forum types with text (H8).
    import discord as _discord

    for _ch in guild.channels:
        if getattr(_ch, "type", None) is None:
            _ch.type = _discord.ChannelType.text
    for _m in guild.members:
        # FIX-R6-HB (H5): discord.py Member.guild is always set; the
        # lifecycle listeners dispatched at session creation and by
        # edit/voice/reaction acts read member.guild unguarded.
        _m.guild = guild
        # FIX-R3-H1: the bot member carries no fixture role, but
        # can_moderate's bot-hierarchy check compares
        # guild.me.top_role.position against the target — an integration
        # role above every fixture role is the faithful stand-in (the
        # old rol_uye fallback failed that check for plain members).
        _m.top_role = _m.roles[0] if _m.roles else server.rol_kurucu
    server.guild = guild
    # FIX-R6-HB (H5): the invite listener awaits guild.invites() on
    # member_join; an empty invite list is the faithful stand-in for a
    # freshly created server (no cached invites to compare against).
    if not hasattr(guild, "invites"):
        async def _empty_invites(*_args, **_kwargs):
            return []

        guild.invites = _empty_invites

    key = _PERSONA_MEMBERS.get(str(persona_id or "").lower(), "uye")
    if key in ("yonetici", "etkinlik"):
        # fixtures sablonlarinda karsiligi olmayan iki persona: uye
        # sablonunun uzerine yalniz yetki bayraklari + kendi rolu eklenir.
        import discord

        if key == "yonetici":
            rol = fx.FakeRole(4005, "Yönetici", position=90)
            # S24 (flow3 persona report): live Discord expands the
            # administrator flag into every guild permission, but
            # discord.Permissions(administrator=True) does not set the
            # individual bits -- manage_guild gates (e.g. flow commands)
            # then denied this persona. Permissions.all() is the
            # faithful live-Discord stand-in (same as kurucu/bot below).
            perms = discord.Permissions.all()
            member = fx.FakeMember(1005, "admin", [rol], perms)
            member.top_role = rol
        else:
            rol = fx.FakeRole(4006, "Etkinlik", position=40)
            perms = discord.Permissions(
                send_messages=True, view_channel=True, connect=True,
                read_message_history=True, manage_guild=True,
                manage_channels=True,
            )
            member = fx.FakeMember(1006, "etkinlik", [rol], perms)
            member.top_role = rol
        server.guild.roles.append(rol)
        server.guild.members.append(member)
        member.guild = guild
        setattr(server, key, member)
        setattr(server, f"rol_{key}", rol)
        return server, member
    member = getattr(server, key)
    if str(persona_id or "").lower() not in _PERSONA_MEMBERS and persona_id:
        # Bilinmeyen persona id'si: uye sablonuyla, kendi gorunen adiyla.
        member = fx.FakeMember(member.id, str(persona_id), member.roles,
                                 member.guild_permissions)
        member.guild = guild
        member.top_role = member.roles[0] if member.roles else server.rol_kurucu
        server.guild.members = [
            member if m.id == member.id else m for m in server.guild.members
        ]
    return server, member


# ---------------------------------------------------------------------------
# Render: discord Embed/View -> STATE dict'leri, deterministik kontrol id'leri
# ---------------------------------------------------------------------------
def _callback_name(child) -> str:
    cb = getattr(child, "callback", None)
    # discord.ui sarmalayicisi (_ItemCallback): gercek fonksiyon .callback'te
    inner = getattr(cb, "callback", cb)
    return getattr(inner, "__name__", "") or getattr(cb, "__name__", "") or ""


def _control_id(session: Session, view, child, index: int) -> str:
    import discord

    cls = type(view).__name__
    custom_id = getattr(child, "custom_id", None)
    cb_name = _callback_name(child)

    if cls == "HelpPagesView":
        if isinstance(child, discord.ui.Select):
            return "help:category"
        if child is getattr(view, "prev_btn", None):
            return "help:prev"
        if child is getattr(view, "next_btn", None):
            return "help:next"
        if child is getattr(view, "page_btn", None):
            return "help:page"
        return f"help:btn:{index}"
    if cls == "HelpTourView":
        # Buton sirasi onboarding.CATEGORIES ile ayni (link butonu sonda).
        cats = []
        try:
            import core.onboarding as ob

            cats = [c["key"] for c in ob.CATEGORIES]
        except Exception:
            cats = []
        if isinstance(child, discord.ui.Button) and getattr(child, "url", None):
            return "tur:invite"
        btn_idx = [c for c in view.children
                   if isinstance(c, discord.ui.Button) and not getattr(c, "url", None)].index(child) \
            if child in view.children else index
        if 0 <= btn_idx < len(cats):
            return f"tur:category:{cats[btn_idx]}"
        return f"tur:btn:{index}"
    if cls == "CategoryActionView":
        return {"_try_demo": "tur:try", "_advance": "tur:next",
                "_back": "tur:back"}.get(cb_name, f"tur:cat:{index}")
    if cls == "ModPanelView":
        for attr in ("btn_kick", "btn_ban", "btn_softban", "btn_mute", "btn_unban",
                     "btn_purge", "btn_nuke", "btn_lock", "btn_slowmode",
                     "btn_warn", "btn_history"):
            if child is getattr(view, attr, None):
                return f"modpanel:{attr[4:]}"
        token = cb_name[4:] if cb_name.startswith("btn_") else cb_name
        return f"modpanel:{token or index}"
    if cls == "MemberSelectView":
        return "modpanel:member_select"
    if cls == "LanguagePanelView":
        return custom_id or f"language:btn:{index}"
    if cls == "ModConfirmView":
        action = getattr(view, "action", "") or "action"
        if child is getattr(view, "btn_confirm", None):
            return f"modconfirm:{action}:confirm"
        if child is getattr(view, "btn_cancel", None):
            return f"modconfirm:{action}:cancel"
        return f"modconfirm:{action}:{index}"
    if cls == "ConfirmView":
        return f"confirm:{cb_name or index}"
    if cls == "SetupMainView":
        return "setup:menu"
    if cls.endswith("View") and custom_id and not _is_random_id(custom_id):
        return custom_id
    slug = cls.replace("View", "").lower() or "view"
    # Generic discord.py callback objects all share __name__ "callback";
    # index keeps sibling selects (e.g. ticket Channel/Role selects)
    # individually addressable instead of colliding on one id.
    token = cb_name if cb_name and cb_name != "callback" else index
    return f"{slug}:{token}"


def _is_random_id(custom_id) -> bool:
    return (isinstance(custom_id, str) and len(custom_id) == 32
            and all(c in "0123456789abcdef" for c in custom_id))


def _emoji_text(emoji) -> str:
    if emoji is None:
        return ""
    name = getattr(emoji, "name", None)
    return str(name) if name else str(emoji)


def _native_select_options(session: Session, child):
    """Options for Discord-native selects from the fake guild.

    User/Member selects list fake members; Channel selects list fake
    channels (respecting channel_types when the fake guild has such
    channels, falling back to all channels); Role selects list roles.
    """
    import discord

    guild = session.server.guild
    tname = type(child).__name__
    if tname in ("UserSelect", "MemberSelect"):
        return [
            {"label": m.display_name, "value": str(m.id),
             "description": "", "emoji": ""}
            for m in guild.members if not m.bot
        ]
    if isinstance(child, discord.ui.ChannelSelect):
        channels = list(guild.channels)
        wanted = getattr(child, "channel_types", None) or []
        filtered = [c for c in channels
                    if any(getattr(c, "type", None) == t for t in wanted)]
        # The fake guild only has text channels; a category/voice select
        # would render empty in Discord if the guild truly had none of
        # that type. Fall back to every channel so the panel stays
        # operable (documented harness limitation, README).
        pool = filtered or channels
        return [
            {"label": c.name, "value": str(c.id), "description": "", "emoji": ""}
            for c in pool
        ]
    if isinstance(child, discord.ui.RoleSelect):
        return [
            {"label": r.name, "value": str(r.id), "description": "", "emoji": ""}
            for r in guild.roles
        ]
    return []


def _register_control(session: Session, cid, view, child, kind,
                      message_id=None):
    session._control_seq += 1
    entry = {
        "view": view, "child": child, "kind": kind,
        "channel_id": getattr(session, "_active_channel_id", None),
        "message_id": message_id, "seq": session._control_seq,
    }
    session.controls.setdefault(cid, []).append(entry)
    return entry


def _view_controls(session: Session, view, message_id=None):
    """Render buttons/selects and register message-bound control entries.

    Returns (buttons, selects, entries); entries get their message_id
    bound by the caller once the STATE message exists. Options carry
    label/value/description/emoji passthrough (EMU-12 price lines live
    in description); native selects are filled from the fake guild.
    """
    buttons, selects, entries = [], [], []
    if view is None:
        return buttons, selects, entries
    import discord

    for idx, child in enumerate(getattr(view, "children", []) or []):
        # EMU-HB2: DynamicItem[Button/Select] children (the form trigger
        # buttons) wrap the real component as ``.item`` — render and
        # id the inner component, but register the wrapper so its
        # callback dispatches like discord.py does.
        target = child
        if isinstance(child, discord.ui.DynamicItem):
            target = getattr(child, "item", None) or child
        cid = _control_id(session, view, target, idx)
        is_select = isinstance(target, discord.ui.Select) or \
            type(child).__name__.endswith(("Select", "DynamicSelect")) or \
            (hasattr(target, "options") and not isinstance(target, discord.ui.Button))
        if is_select:
            options = [
                {"label": o.label, "value": o.value,
                 "description": getattr(o, "description", "") or "",
                 "emoji": _emoji_text(getattr(o, "emoji", None))}
                for o in (getattr(target, "options", None) or [])
            ]
            if not options:
                options = _native_select_options(session, target)
            selects.append({
                "id": cid,
                "placeholder": getattr(target, "placeholder", "") or "",
                "options": options,
            })
            entries.append(_register_control(
                session, cid, view, child, "select", message_id))
        elif isinstance(target, discord.ui.Button):
            buttons.append({
                "id": cid,
                "label": target.label or "",
                "style": _style_name(target.style),
                "disabled": bool(target.disabled),
            })
            entries.append(_register_control(
                session, cid, view, child, "button", message_id))
    return buttons, selects, entries


def _bind_entries(entries, message_id):
    for entry in entries:
        entry["message_id"] = message_id


def _embed_dict(session: Session, embed, view, attach_controls=False,
                ephemeral=False):
    """Render one embed to its STATE dict.

    ``ephemeral`` mirrors the output-level flag (interaction response
    visibility): an ephemeral reply's embed carries ``ephemeral: true``
    in STATE alongside the message-level marker, so a reader scanning
    embeds alone can tell a user-only reply from a public panel (H7).
    """
    buttons, selects, entries = [], [], []
    if attach_controls:
        buttons, selects, entries = _view_controls(session, view)
    footer = embed.footer.text if getattr(embed, "footer", None) else None
    return {
        "title": embed.title or "",
        "description": embed.description or "",
        "fields": [
            {"name": f.name or "", "value": f.value or ""}
            for f in (embed.fields or [])
        ],
        "footer": footer or "",
        "buttons": buttons,
        "selects": selects,
        "ephemeral": bool(ephemeral),
    }, entries


def _modal_fields(modal):
    """Field list for a modal: label + the key a submit must use.

    The key (custom_id when present, else label, else index) is what
    ``modal_submit`` values are matched against, and it is exposed in
    STATE both on the modal message embed and in state["modals"] so a
    persona never has to guess the field name (EMU-11).
    """
    try:
        children = list(modal.walk_children())
    except Exception:
        children = list(getattr(modal, "children", []) or [])
    fields = []
    for i, child in enumerate(children):
        target = getattr(child, "component", child)  # discord.py Label wrap
        label = (getattr(child, "label", "") or getattr(target, "label", "")
                 or "")
        custom_id = (getattr(child, "custom_id", None)
                     or getattr(target, "custom_id", None))
        key = custom_id or label or str(i)
        placeholder = (getattr(target, "placeholder", "") or "") \
            if hasattr(target, "placeholder") else ""
        fields.append({
            "key": key, "label": label, "custom_id": custom_id or "",
            "index": i, "placeholder": placeholder or "",
            "name": label, "value": placeholder or "",
        })
    return fields


def _modal_definition(modal):
    return {
        "title": getattr(modal, "title", "") or "",
        "fields": _modal_fields(modal),
    }


def _modal_id_for(session: Session, modal) -> str:
    slug = type(modal).__name__.lower().replace("modal", "")
    mid = f"modal:{slug}"
    session.modals[mid] = (modal, getattr(session, "_active_channel_id", None))
    return mid


def _outputs_to_messages(session: Session, outputs, *, replace_last=False):
    """Captured outputs'u STATE mesajlarina cevirir; ozet dondurur.

    Message-bound edit targeting (HE-2, EMU-08): an edit output carries
    the STATE message id of ``interaction.message`` (FakeMessage
    ``state_message_id``) and lands on exactly that message — never on
    "the last message". Ephemeral outputs always land on their own
    ephemeral message and never overwrite the main panel message;
    later ephemeral edits in the same act target that ephemeral
    message. Only when no target is known does the legacy fallback
    apply (pre-act last message, for replace_last acts).
    """
    summaries = []
    pre_last = session.messages[-1] if (replace_last and session.messages) else None
    by_id = {m["id"]: m for m in session.messages}
    ephemeral_msg = None
    for out in outputs:
        modal = out.get("modal")
        if modal is not None:
            mid = _modal_id_for(session, modal)
            fields = _modal_fields(modal)
            embeds = [{
                "title": getattr(modal, "title", "") or "",
                "description": "",
                "fields": fields, "footer": "",
                "buttons": [], "selects": [],
                "ephemeral": False,
            }]
            msg = _bot_message(session, "modal", embeds)
            session.messages.append(msg)
            by_id[msg["id"]] = msg
            summaries.append(f"modal acildi ({mid}): {embeds[0]['title']}")
            continue

        embeds_in = out.get("embeds") or ([out.get("embed")] if out.get("embed") else [])
        view = out.get("view")
        embeds, entries = [], []
        for i, emb in enumerate(embeds_in):
            if emb is None:
                continue
            emb_dict, emb_entries = _embed_dict(
                session, emb, view, attach_controls=(i == 0),
                ephemeral=bool(out.get("ephemeral")))
            embeds.append(emb_dict)
            entries.extend(emb_entries)
        if not embeds:
            emb_dict, emb_entries = _embed_dict(
                session, _empty_embed(), view, attach_controls=True,
                ephemeral=bool(out.get("ephemeral")))
            embeds = [emb_dict]
            entries.extend(emb_entries)
            if out.get("content"):
                embeds[0]["description"] = str(out["content"])
            elif out.get("file") is not None:
                # File-only send (e.g. rank card PNG): the emulator cannot
                # render pixels, but the attachment must be visible in
                # STATE instead of a blank message.
                fname = getattr(out["file"], "filename", None) or "file"
                embeds[0]["description"] = f"[attachment: {fname}]"
        elif out.get("content") and not any(e["description"] for e in embeds):
            embeds[0]["description"] = str(out["content"])

        target = None
        if out.get("kind") == "edit":
            target = by_id.get(out.get("target_message_id") or "")
            if target is None and out.get("ephemeral") and ephemeral_msg is not None:
                target = ephemeral_msg
            if target is None and not out.get("ephemeral"):
                target = pre_last
        if out.get("kind") == "edit" and target is not None:
            if embeds_in:
                target["embeds"] = embeds
            elif view is not None and target["embeds"]:
                # Yalniz view edit'i (eski paneli oldurme): embed korunur,
                # kontroller disabled halleriyle yeniden render edilir.
                buttons, selects, view_entries = _view_controls(session, view)
                entries.extend(view_entries)
                target["embeds"][0]["buttons"] = buttons
                target["embeds"][0]["selects"] = selects
            if out.get("content"):
                target["content"] = str(out["content"])
            _bind_entries(entries, target["id"])
            summaries.append("mesaj guncellendi: " + _embed_title(target["embeds"]))
        else:
            # FIX-R7-HE (H-R7-6): a directed capture (member DM, log
            # channel, ...) renders under its DESTINATION channel, not
            # the act's active channel; its controls register there too.
            dest_tag = _dest_channel_tag(session, out)
            msg = _bot_message(session, out.get("content") or "", embeds,
                               dest_tag=dest_tag or None)
            if out.get("ephemeral"):
                msg["ephemeral"] = True
                ephemeral_msg = msg
            # FIX-R7-H1: bind the captured FakeMessage to the STATE
            # row it rendered as. Edits through the fetched fake
            # (suggest status card, giveaway end) target this row,
            # and the reaction act mirrors onto this same object.
            sent = out.get("sent_message")
            if sent is not None:
                sent.state_message_id = msg["id"]
                by_state = getattr(session, "_capture_by_state", None)
                if by_state is None:
                    by_state = {}
                    session._capture_by_state = by_state
                by_state[msg["id"]] = sent
            _bind_entries(entries, msg["id"])
            if dest_tag:
                for entry in entries:
                    entry["channel_id"] = dest_tag["channel_id"]
            session.messages.append(msg)
            by_id[msg["id"]] = msg
            summaries.append("bot: " + _embed_title(embeds))
    return summaries


def _mirror_uncaptured_sends(session: Session):
    """FLOW12-EMUSTATE: render tick/cog sends into STATE (emu §11).

    Act-time sends are captured by ``_install_capture`` and rendered
    by ``_outputs_to_messages`` with a STATE row bound to the sent
    fake (``state_message_id`` + ``session._capture_by_state``).
    Background cog ticks (the 10 s giveaway/poll loops draining web
    requests while acts pump the bot loop) run outside that capture
    window, so their ``fixtures.FakeChannel.send`` announcements
    landed only in the channel's ``_sent_messages`` registry: no
    STATE row existed, a later reaction act on the real message id
    was refused (``bilinmeyen mesaj: 9701``), and winner-draw
    seeding was impossible in emu.

    This sweep renders every still-unbound registry message through
    the exact act-sent path (``_outputs_to_messages`` with the send's
    destination channel tag), producing the identical STATE record
    shape and the same fake<->row binding — so the reaction act's
    mirror writes onto the one ``FakeSentMessage`` object product
    code fetches back (single-store ``FakeReaction._users``). It is
    idempotent: bound messages (act-sent, seeded examples, already
    mirrored) are skipped by object identity / ``state_message_id``.
    Returns the render summaries (unused by callers that only need
    STATE caught up).
    """
    guild = getattr(getattr(session, "server", None), "guild", None)
    channels = list(getattr(guild, "channels", []) or [])
    channels.append(session.dm_channel)
    by_state = getattr(session, "_capture_by_state", None) or {}
    bound_objs = {id(obj) for obj in by_state.values()}
    bound_state_ids = {m["id"] for m in session.messages}
    summaries = []
    seen_channels = set()
    seen_objs = set(bound_objs)
    for ch in channels:
        if id(ch) in seen_channels:
            continue
        seen_channels.add(id(ch))
        for cand in list(getattr(ch, "_sent_messages", []) or []):
            if id(cand) in seen_objs:
                continue
            seen_objs.add(id(cand))
            state_id = getattr(cand, "state_message_id", None)
            if state_id is not None and state_id in bound_state_ids:
                continue
            if getattr(cand, "deleted", False):
                continue
            out = {
                "kind": "send",
                "content": getattr(cand, "content", "") or "",
                "embed": getattr(cand, "embed", None),
                "embeds": getattr(cand, "embeds", None) or None,
                "view": getattr(cand, "view", None),
                "modal": None,
                "file": getattr(cand, "file", None),
                "message_id": getattr(cand, "id", None),
                "sent_message": cand,
                "dest_channel_id": str(getattr(ch, "id", "")),
                "dest_channel_name": getattr(ch, "name", "") or "",
            }
            summaries.extend(_outputs_to_messages(session, [out]))
            bound_state_ids = {m["id"] for m in session.messages}
    return summaries


def _empty_embed():
    import discord

    return discord.Embed(title="", description="")


def _embed_title(embeds) -> str:
    return (embeds[0]["title"] or embeds[0]["description"] or "(bos)")[:80]


def _channel_tag(session: Session):
    """Aktif kanal DM/ozel guild kanali ise mesaj etiketi; varsayilanda {}.

    Varsayilan (channel_id'siz) guild davranisi birebir korunur: mesajlara
    hicbir kanal alani eklenmez.
    """
    cid = getattr(session, "_active_channel_id", None)
    if cid is None:
        return {}
    if str(cid) == DM_CHANNEL_ID:
        return {"channel_id": DM_CHANNEL_ID, "channel_name": DM_CHANNEL_NAME}
    ch = next((c for c in session.server.guild.channels
               if str(c.id) == str(cid)), None)
    if ch is None:
        return {}
    return {"channel_id": str(ch.id), "channel_name": ch.name}


def _dest_channel_tag(session: Session, out):
    """Directed-send destination tag for one captured output (H-R7-6).

    Returns the STATE channel tag when the capture's destination
    (`dest_channel_id`, stamped by `_dest_tagged_send`) differs from
    the act's effective channel — the explicitly active channel, or
    the default general channel for channel-less acts. Otherwise {}
    so the legacy shape is preserved exactly: default acts stay
    tag-free, explicit-channel acts keep their active-channel tag from
    `_channel_tag`, and untagged captures (ctx/interaction sends in
    the act channel) inherit as before.
    """
    dest = out.get("dest_channel_id") if isinstance(out, dict) else None
    if not dest:
        return {}
    active = getattr(session, "_active_channel_id", None)
    if active is None:
        genel = getattr(session.server, "kanal_genel", None)
        active = str(genel.id) if genel is not None else None
    if active is not None and str(dest) == str(active):
        return {}
    return {"channel_id": str(dest),
            "channel_name": out.get("dest_channel_name") or ""}


def _bot_message(session: Session, content, embeds, dest_tag=None):
    session._msg_seq += 1
    msg = {
        "id": f"m{session._msg_seq}",
        "author": {"name": BOT_NAME, "bot": True},
        "content": str(content or ""),
        "embeds": embeds,
        "timestamp": session.tick(),
    }
    msg.update(dest_tag if dest_tag else _channel_tag(session))
    return msg


def _user_message(session: Session, content):
    session._msg_seq += 1
    msg = {
        "id": f"m{session._msg_seq}",
        "author": {"name": session.member.display_name, "bot": False},
        "content": content,
        "embeds": [],
        "timestamp": session.tick(),
    }
    msg.update(_channel_tag(session))
    return msg


# ---------------------------------------------------------------------------
# ctx kurulumu (snapshot.make_ctx deseni + reply/defer)
# ---------------------------------------------------------------------------
def _guild_channel(session: Session, channel_id):
    if channel_id is None:
        return None
    return next((c for c in session.server.guild.channels
                 if str(c.id) == str(channel_id)), None)


def _resolve_channel(session: Session, channel_id):
    """channel_id -> ("dm", fake) | ("guild", fake) | None (bilinmeyen)."""
    if str(channel_id) == DM_CHANNEL_ID:
        return ("dm", session.dm_channel)
    ch = _guild_channel(session, channel_id)
    return ("guild", ch) if ch is not None else None


def _interaction_context(session: Session, channel_id):
    """(guild, channel): DM'de (None, FakeDMChannel), guild'de mevcut."""
    if channel_id is not None and str(channel_id) == DM_CHANNEL_ID:
        return None, session.dm_channel
    ch = _guild_channel(session, channel_id)
    return session.server.guild, (ch or session.server.kanal_genel)


def _make_ctx(session: Session, outputs, command=None):
    import discord

    bot = _HANDLE.bot
    member = session.member
    guild, channel = _interaction_context(
        session, getattr(session, "_active_channel_id", None))
    ctx = SimpleNamespace(
        bot=bot,
        guild=guild,
        author=member,
        channel=channel,
        clean_prefix="f.",
        prefix="f.",
        interaction=None,
        command=command,
        send=capture_send(outputs, channel=channel, guild=guild),
        reply=capture_send(outputs, channel=channel, guild=guild),
        defer=AsyncMock(return_value=None),
        bot_permissions=discord.Permissions.all(),
        permissions=member.guild_permissions,
        guild_permissions=member.guild_permissions,
    )
    ctx._session = session
    return ctx


async def _noop(*args, **kwargs):
    return None


def _dest_tagged_send(outputs, raw_send, channel_id, channel_name):
    """Wrap a capture send so every output it appends carries its destination.

    FIX-R7-HE (H-R7-6): a member ``send`` is a DM and a channel ``send``
    lands in that channel, whatever channel the act is running in — the
    destination must survive into STATE rendering instead of every
    capture inheriting the act's active channel. The tag rides on the
    output dict (`dest_channel_id/name`); rendering decides whether it
    differs from the act's effective channel (see
    `_dest_channel_tag`) so legacy tag-free shapes are preserved.
    """

    async def _send(content=None, *args, **kwargs):
        before = len(outputs)
        result = await raw_send(content, *args, **kwargs)
        for out in outputs[before:]:
            out.setdefault("dest_channel_id", channel_id)
            out.setdefault("dest_channel_name", channel_name)
        return result

    return _send


class _PatchedChannels(list):
    """List of capture-patched channels carrying the guild unwrap state."""

    _emu_guild_state = None


def _install_capture(session: Session, outputs):
    """Act boyunca tum sahte kanal/uye send'lerini outputs'a yonlendir.

    FIX-R7-H1: each patched send is bound to its destination
    channel (members -> the session DM channel, bot-authored), so
    captured sends register in that channel's ``_sent_messages``
    and stay fetchable by the id product code stored, across acts.

    EMU-HB2: guild channel creators are wrapped too, so a channel
    created mid-act (setup quick-setup, the appeal template log
    channel, private-voice rooms) is capture-patched the moment it
    exists — its first panel post renders into this act's STATE
    instead of vanishing. The wrapped names ride on the returned
    channels list for _restore_capture.
    """
    patched_channels, patched_members = _PatchedChannels(), []
    seen = set()
    bot_member = getattr(session.server.guild, "me", None)

    def _patch_channel(ch):
        if id(ch) in seen:
            return
        seen.add(id(ch))
        raw_send = make_capture_send(
            outputs, sent_log=getattr(ch, "sent", None), channel=ch,
            author=bot_member)
        ch.send = _dest_tagged_send(
            outputs, raw_send, str(getattr(ch, "id", "")), getattr(ch, "name", ""))
        ch.typing = lambda: _TypingCM()
        ch.trigger_typing = _noop
        patched_channels.append(ch)

    for ch in list(session.server.guild.channels) + [session.dm_channel]:
        _patch_channel(ch)
    guild = getattr(session.server, "guild", None)
    guild_state = {}
    if guild is not None:
        for _name in ("create_text_channel", "create_voice_channel",
                      "create_category"):
            _orig = getattr(guild, _name, None)
            if _orig is None:
                continue

            def _make_wrapper(orig=_orig):
                async def _create(*args, **kwargs):
                    created = await orig(*args, **kwargs)
                    if created is not None:
                        _patch_channel(created)
                    return created

                return _create

            try:
                setattr(guild, _name, _make_wrapper())
                guild_state[_name] = _orig
            except Exception:
                guild_state.pop(_name, None)
    try:
        patched_channels._emu_guild_state = (guild, guild_state)
    except Exception:
        pass
    for m in [session.member, *session.server.guild.members]:
        if id(m) in seen:
            continue
        seen.add(id(m))
        # FIX-R7-HE (H-R7-6): Member.send is always a DM, never the
        # act's guild channel. (FIX-R7-H1: still register in the DM channel.)
        raw_send = make_capture_send(
            outputs, channel=session.dm_channel, author=bot_member)
        m.send = _dest_tagged_send(
            outputs, raw_send, DM_CHANNEL_ID, DM_CHANNEL_NAME)
        patched_members.append(m)
    return patched_channels, patched_members


def _restore_capture(patched_channels, patched_members):
    for ch in patched_channels:
        for attr in ("send", "typing", "trigger_typing"):
            ch.__dict__.pop(attr, None)
    for m in patched_members:
        m.__dict__.pop("send", None)
    # EMU-HB2: unwrap the guild creators wrapped by _install_capture
    # (recorded on the channels list, so the 2-tuple shape callers
    # unpack is unchanged).
    guild_state = getattr(patched_channels, "_emu_guild_state", None)
    if guild_state:
        guild, names = guild_state
        if guild is not None:
            for name in names:
                guild.__dict__.pop(name, None)


@contextmanager
def _capture(session: Session, outputs):
    """Install capture for one act leg and restore it afterwards (EMU-HB2)."""
    patched = _install_capture(session, outputs)
    try:
        yield patched
    finally:
        _restore_capture(*patched)


async def _drain_dispatched(before):
    """Bot.invoke bazi hata yollarini (orn. bilinmeyen komut) event dispatch
    ile zamanlar; bu act'te dogan gorevlerin ciktilarini topla."""
    me = asyncio.current_task()
    for _ in range(5):
        pending = [task for task in asyncio.all_tasks()
                   if task is not me and task not in before and not task.done()]
        if not pending:
            break
        await asyncio.wait(pending, timeout=0.5)


async def _dispatch_event(session: Session, outputs, event_name: str, *args):
    """Fire one real bot lifecycle event with sends captured (H5).

    ``bot.dispatch`` schedules every registered listener (cog
    listeners + the bot's own ``on_*``) as tasks on the handle loop;
    capture is installed around the dispatch and the spawned tasks
    are drained into the same outputs list, exactly like a command
    act. A raising listener is discord.py's own event-runner path
    (logged there), never an act crash — the remaining listeners
    still run, as on a real gateway event.
    """
    before = set(asyncio.all_tasks())
    patched_channels, patched_members = _install_capture(session, outputs)
    try:
        _HANDLE.bot.dispatch(event_name, *args)
        await _drain_dispatched(before)
    finally:
        _restore_capture(patched_channels, patched_members)


def _fake_message(session: Session, outputs, content, *, channel_id=None,
                  author=None, message_id=None):
    """InboundMessage copy for lifecycle before/after pairs (H5).

    Stamped with the session virtual clock like a real dispatch
    message; ``id`` mirrors the STATE message number when known so
    jump URLs and log footers carry the STATE-visible id.
    """
    guild, channel = _interaction_context(session, channel_id)
    msg = InboundMessage(content=content, author=author or session.member,
                         channel=channel, guild=guild, outputs=outputs)
    msg.created_at = session._clock
    if message_id is not None:
        digits = "".join(ch for ch in str(message_id) if ch.isdigit())
        if digits:
            msg.id = int(digits)
    return msg


async def _dispatch_messages_on_message(session: Session, outputs, msg):
    """Run the real ``Messages.on_message`` cog listener for one chat act.

    Harness seam (FLOW5-EMU-MESSAGE, persona-p3 BLOCKED-HARNESS): the
    emulator's command path (``_run_real_dispatch``) reproduces only
    ``main.on_message``'s body (ban check + get_context/invoke), so
    cog ``on_message`` listeners never ran for emu chat acts and
    ``message_created`` flow rules (emitted only by
    ``Events/messages.py`` ``Messages.on_message``) were dead live in
    the emulator. This calls that real listener directly — the full
    ``bot.dispatch("message", ...)`` path is deliberately NOT used:
    it would also run ``main.on_message`` with the stock Context
    class (losing EmuContext capture) and double-process commands.

    Semantics stay in the product listener, untouched: guild-only,
    bot-author skip, and the ``FLOW_CONTENT_TRIGGERS_ENABLED``
    feature gate all live there (and again in ``emit_flow_event``),
    so a DM act, a bot-authored message, or the feature env off is a
    silent no-op here exactly as live. Capture must already be
    installed by the caller (both call sites run under
    ``_install_capture``), so flow ``send_message`` actions land in
    the act outputs like any other send. The listener itself never
    raises into the host (its own try/except logs); a failure here
    is swallowed for the same reason discord.py isolates listener
    tasks — the remaining act (command processing) still runs.
    """
    bot = _HANDLE.bot
    if bot is None:
        return
    try:
        cog = bot.get_cog("Messages")
    except Exception:
        cog = None
    callback = getattr(cog, "on_message", None) if cog is not None else None
    if callback is None:
        return
    try:
        result = callback(msg)
        if inspect.isawaitable(result):
            await result
    except Exception:
        pass


async def _run_real_dispatch(session: Session, outputs, content: str,
                               *, reference=None, mentions=None,
                               notify_messages_listener: bool = False):
    """Gercek yol: main.on_message -> bot.process_commands (get_context+invoke).

    Check zinciri, grup/alt-komut yonlendirmesi ve discord.py converter'lari
    (Member/Channel/int donusumleri, keyword-only/opsiyonel parametreler)
    aynen kosar; persona yetkisi fixture uyesinden gelir, sentetik yetki
    yolu yoktur (EVALUATION-EMU EMU-06/10).
    """
    guild, channel = _interaction_context(
        session, getattr(session, "_active_channel_id", None))
    msg = InboundMessage(content=content, author=session.member,
                         channel=channel, guild=guild, outputs=outputs,
                         reference=reference, mentions=mentions)
    # FIX-R3-H2: discord.py 2.7.1 `_prepare_cooldowns` reads the
    # cooldown "now" from `ctx.message.created_at` (NOT time.time()),
    # and InboundMessage hardcodes that to the session-start instant —
    # every retry therefore saw elapsed=0 and a full-window
    # retry_after forever. Stamp the message with the session virtual
    # clock (same clock as STATE timestamps) at the dispatch seam.
    msg.created_at = session._clock
    msg.edited_at = None
    # FIX-R7-HF (H-R7-3): record the dispatched inbound message on
    # its channel so purge()/history() read the same object (author,
    # content, id) the product saw — the purge mod-log sample
    # exclusion by invoking-message id then matches. Channels
    # without a recorder (the DM stand-in) are skipped.
    _record = getattr(channel, "record_message", None)
    if callable(_record):
        _record(msg)
    before = set(asyncio.all_tasks())
    patched_channels, patched_members = _install_capture(session, outputs)
    try:
        # main.on_message govdesi (ban kontrolu + process_commands), tek
        # farkla: get_context yakalayici Context sinifiyla cagrilir
        # (process_commands = get_context + invoke; bkz. fakes.EmuContext).
        # FLOW5-EMU-MESSAGE: real chat acts (message/mention, not the
        # synthetic slash path) also run the Messages cog listener,
        # exactly as discord.py dispatch would alongside
        # main.on_message. Fired before the ban check: the ban gate
        # lives only in main.on_message, and the listener's own
        # guild/bot/feature guards decide whether it emits.
        if notify_messages_listener:
            await _dispatch_messages_on_message(session, outputs, msg)
        banned_fn = getattr(_HANDLE.main, "_is_bot_banned", None)
        if banned_fn is not None and await banned_fn(_HANDLE.bot, session.member.id):
            return True
        ctx = await _HANDLE.bot.get_context(msg, cls=EmuContext)
        await _HANDLE.bot.invoke(ctx)
        await _drain_dispatched(before)
    finally:
        _restore_capture(patched_channels, patched_members)
    return True


def _stub_embed(session: Session, name: str, cmd):
    """Locale metinli basari stub'i: metin locales/*.json'dan gelir.

    Anahtar sirasi: cmd.<name>.help -> parent'li varyantlar -> komutun
    gercek short_doc'u (kod docstring'i). Uydurma metin yok.
    """
    import discord
    from core.i18n import has_key, t

    loc = session.locale
    description = ""
    for key in (f"cmd.{name}.help", f"cmd.{name.replace('_', '-')}.help"):
        if has_key(key, "en") or has_key(key, "tr"):
            description = t(key, loc)
            break
    if not description and cmd is not None:
        description = (getattr(cmd, "short_doc", "") or "").strip()
    title = t("utils.ping.title", loc) if name == "ping" else ""
    if not title and cmd is not None:
        title = getattr(cmd, "name", name)
    embed = discord.Embed(title=title or name, description=description,
                          color=discord.Color.blurple())
    return embed


def _error_output(session: Session, outputs, cmd, error):
    """Gercek on_command_error yolu: build_error_message embed'i output olarak."""
    from core.command_errors import build_error_message

    ctx = _make_ctx(session, outputs, command=cmd)
    embed, view, _kind = build_error_message(
        ctx, error, locale=session.locale)
    return {"kind": "send", "content": None, "embed": embed,
            "embeds": None, "view": view, "modal": None}


def _refuse(session: Session, reason: str) -> str:
    """Mark the running act refused (EMU-HB2) and return its summary text.

    The summary keeps the exact wording handlers used before (transcript
    pins stay valid); the refusal also lands in ``session._last_act`` so
    the HTTP envelope can answer ok:false with this reason instead of
    silently reporting success for an act that never ran.
    """
    session._act_refusal = reason
    return reason


async def _handle_message(session: Session, content: str, channel_id=None,
                          reply_to=None):
    """Mesaj turu: channel_id yoksa varsayilan guild kanali (birebir eski
    davranis); "dm" ise ctx guild=None + DM fake channel ile calisir.

    DM'de gercek kod ne yapiyorsa o gorunur: handler icindeki hatalar
    gizlenmez (bkz. _handle_message_inner DM dallari). ``reply_to``
    (STATE mesaj id'si) mesajin reply meta'sini tasir.
    """
    resolved = None
    if channel_id is not None:
        resolved = _resolve_channel(session, channel_id)
        if resolved is None:
            session._active_channel_id = None
            session.messages.append(_user_message(session, content))
            return _refuse(session, f"bilinmeyen kanal: {channel_id}")
        kind, _ch = resolved
        session._active_channel_id = DM_CHANNEL_ID if kind == "dm" else str(_ch.id)
    else:
        session._active_channel_id = None
    try:
        return await _handle_message_inner(session, content, reply_to=reply_to)
    finally:
        session._active_channel_id = None


def _reply_reference(reply_to):
    """reply_to (STATE id "mN" ya da sayi) -> InboundMessage.reference."""
    if reply_to is None:
        return None
    text = str(reply_to)
    digits = "".join(ch for ch in text if ch.isdigit())
    return SimpleNamespace(
        message_id=int(digits) if digits else 0,
        state_message_id=text, resolved=None, channel_id=None, guild_id=None)


async def _dispatch_and_render(session: Session, outputs, content: str,
                                 *, reference=None, mentions=None,
                                 silent_note=None,
                                 notify_messages_listener: bool = False):
    """Real dispatch + output rendering shared by message/slash/mention."""
    body = content[2:].strip() if content.startswith("f.") else content.strip()
    name = body.split()[0].lower() if body.split() else ""
    bot = _HANDLE.bot
    cmd = bot.get_command(name) if bot is not None else None

    escaped = None
    try:
        await _run_real_dispatch(session, outputs, content,
                                 reference=reference, mentions=mentions,
                                 notify_messages_listener=notify_messages_listener)
    except Exception as exc:
        # Dispatch oncesi kacis (hibrit/sarmal hatasi): urunun merkezi hata
        # yolu yine de denenir; hata gizlenmez, ozete tipiyle yazilir.
        escaped = exc
        try:
            # Gercek handler'lar (cog_command_error / on_command_error) zaten
            # cikti urettiyse ikinci embed EKLEME (cift hata artefakti olur);
            # yalniz dispatch oncesi escapesiz-cikti durumunda yedek yol basiliyor.
            if not outputs:
                outputs.append(_error_output(session, outputs, cmd, exc))
        except Exception:
            pass

    if outputs:
        summaries = _outputs_to_messages(session, outputs)
        note = "gercek dispatch (process_commands)"
        if escaped is not None:
            note += f"; kacis hatasi: {type(escaped).__name__}: {escaped}"
        return f"{note}; " + "; ".join(summaries)

    if escaped is not None:
        # Gercekten kosulamayan tek yol: locale metinli stub, transcript'te
        # STUB olarak isaretli (suslu maskeleme yok).
        embed = _stub_embed(session, name, cmd)
        outputs.append({"kind": "send", "content": None, "embed": embed,
                        "embeds": None, "view": None, "modal": None})
        summaries = _outputs_to_messages(session, outputs)
        return (f"STUB (isaretli): gercek dispatch kosulamadi "
                f"({type(escaped).__name__}: {escaped}); " + "; ".join(summaries))

    # Komut gercekten kostu ama urun ciktisi yok: sessizlik gercek davranistir.
    if silent_note:
        return silent_note
    return "gercek dispatch (process_commands) sessiz: urun ciktisi yok"


async def _handle_message_inner(session: Session, content: str, *,
                                reply_to=None, mentions=None,
                                dispatch_anyway=False, silent_note=None):
    outputs: list = []
    # FIX-R7-HE (H-R7-4): a typed bot mention at the start of the
    # message (`<@BOT_ID>` / `<@!BOT_ID>`) is the same message on real
    # Discord as the mention act — the product prefix is
    # `when_mentioned_or("f.")`, so discord.py builds the mention list
    # from the content itself. Route it through the identical
    # `_dispatch_and_render` path with `mentions=[bot_member]` instead
    # of the plain-message short-circuit below; a mention of any other
    # user (or a mention mid-text) stays a plain message.
    typed_bot_mention = False
    if mentions is None and not content.startswith("f."):
        match = _TYPED_BOT_MENTION_RE.match(content)
        if match and int(match.group(1)) == int(BOT_MEMBER_ID):
            typed_bot_mention = True
            bot_member = (getattr(session.server, "bot_uye", None)
                          or session.server.guild.me)
            mentions = [bot_member] if bot_member else None
    if not content.startswith("f.") and not dispatch_anyway \
            and not typed_bot_mention:
        msg = _user_message(session, content)
        if reply_to is not None:
            msg["reply_to"] = str(reply_to)
        session.messages.append(msg)
        # FIX-R7-HF (H-R7-3): plain acts never reach dispatch, so
        # record a contentful stand-in on the active guild channel
        # for purge()/history() (DM stand-in has no recorder).
        _guild, _ch = _interaction_context(
            session, getattr(session, "_active_channel_id", None))
        _record_inbound = getattr(_ch, "record_inbound", None)
        if callable(_record_inbound):
            _record_inbound(content, session.member,
                            created_at=session._clock)
        # FLOW5-EMU-MESSAGE: a plain chat act is still a real gateway
        # message — Messages.on_message listeners (message_created
        # flow emission) must fire even though no command dispatches.
        # The listener's own guards keep DM acts and the
        # feature-off default silent, so this is a no-op unless a
        # content rule is live. Flow sends render into STATE like
        # any other captured output.
        plain_outputs: list = []
        plain_msg = _fake_message(
            session, plain_outputs, content,
            channel_id=getattr(session, "_active_channel_id", None))
        _before = set(asyncio.all_tasks())
        patched = _install_capture(session, plain_outputs)
        try:
            await _dispatch_messages_on_message(
                session, plain_outputs, plain_msg)
            await _drain_dispatched(_before)
        finally:
            _restore_capture(*patched)
        if plain_outputs:
            summaries = _outputs_to_messages(session, plain_outputs)
            return ("duz mesaj (bot yaniti yok); "
                    "on_message listener: " + "; ".join(summaries))
        return "duz mesaj (bot yaniti yok)"

    msg = _user_message(session, content)
    if reply_to is not None:
        msg["reply_to"] = str(reply_to)
    session.messages.append(msg)
    if content.startswith("f.") and not content[2:].strip().split():
        return "bos prefix"
    if typed_bot_mention and not silent_note:
        # Bare typed mention: same note the mention act carries.
        silent_note = ("bot mention with no command word: "
                       "no prefix matched, nothing dispatched")
    return await _dispatch_and_render(
        session, outputs, content,
        reference=_reply_reference(reply_to), mentions=mentions,
        silent_note=silent_note, notify_messages_listener=True)


async def _handle_slash(session: Session, payload: dict):
    """Slash interaction act: hybrid command invoked as ``/command``.

    The emulator has no gateway interaction state, so the slash call
    rides the same real dispatch the prefix path uses (hybrid commands
    share checks/converters in the product); the STATE user message
    keeps the ``/name args`` form and the transcript says slash.
    ``options`` values append after any positional args in ``content``.
    """
    raw = str(payload.get("content") or payload.get("command")
              or payload.get("name") or "").strip().lstrip("/")
    options = payload.get("options") or {}
    parts = raw.split()
    if not parts and not options:
        return _refuse(session, "bos slash interaction")
    opt_tokens = [str(v) for v in options.values()] if isinstance(options, dict) \
        else [str(v) for v in options]
    tokens = parts + opt_tokens
    display = "/" + " ".join(tokens)
    synthetic = "f." + " ".join(tokens)
    session.messages.append(_user_message(session, display))
    summary = await _dispatch_and_render(session, [], synthetic)
    return f"slash interaction ({display}): {summary}"


async def _handle_mention(session: Session, payload: dict):
    """Bot-mention act: ``<@bot_id> f.help`` as a real Discord user types it.

    Goes through the real get_context: the product prefix is
    `when_mentioned_or("f.")` (DEC-D1), so the mention form dispatches
    like a real Discord mention. A bare mention with no command word
    matches no prefix and dispatches to nothing.
    """
    text = str(payload.get("content") or payload.get("text") or "").strip()
    if text.startswith("<@"):
        full = text
    else:
        full = f"{BOT_MENTION} {text}".strip()
    bot_member = getattr(session.server, "bot_uye", None) or session.server.guild.me
    session.messages.append(_user_message(session, full))
    summary = await _dispatch_and_render(
        session, [], full, mentions=[bot_member] if bot_member else None,
        silent_note=("bot mention with no command word: "
                     "no prefix matched, nothing dispatched"),
        notify_messages_listener=True)
    return f"mention act ({full}): {summary}"


async def _handle_edit(session: Session, payload: dict):
    """Message-edit act (H5): STATE rewrite + real on_message_edit.

    The no-re-dispatch pin is preserved: editing a command message
    never re-runs the command (the product has no process_commands
    on edit, main.py on_message). What changed is the listener leg:
    before/after message copies are dispatched through the real bot
    event path, so edit log listeners (Events/messages.py) and the
    automod edit listener run exactly as on a gateway edit — a
    configured log listener therefore lands its #mod-log row in
    STATE, and its DB row in the session FakeDB.
    """
    content = str(payload.get("content") or "")
    mid = payload.get("message_id")
    target = None
    if mid is not None:
        target = next((m for m in session.messages
                       if m["id"] == str(mid) and not m["author"]["bot"]), None)
    old_content = (target or {}).get("content") or ""
    channel_id = (target or {}).get("channel_id")
    outputs: list = []
    before_msg = _fake_message(session, outputs, old_content,
                               channel_id=channel_id,
                               message_id=(target or {}).get("id", mid))
    after_msg = _fake_message(session, outputs, content,
                              channel_id=channel_id,
                              message_id=(target or {}).get("id", mid))
    after_msg.edited_at = session._clock
    if target is not None:
        target["content"] = content
        target["edited"] = True
        target["timestamp"] = session.tick()
        state_note = f"mesaj edit: {mid}"
    else:
        msg = _user_message(session, content)
        msg["edited"] = True
        session.messages.append(msg)
        state_note = "mesaj edit (yeni mesaj)"
    session._active_channel_id = channel_id
    try:
        await _dispatch_event(session, outputs, "message_edit",
                              before_msg, after_msg)
    finally:
        session._active_channel_id = None
    summaries = _outputs_to_messages(session, outputs)
    note = (f"{state_note} (urun=no-op: komut tekrar kosulmadi; "
            f"on_message_edit listener'lari tetiklendi)")
    return note + ("; " + "; ".join(summaries) if summaries else "")


def _voice_state(channel):
    """VoiceState stand-in carrying every field listeners read (H5)."""
    return SimpleNamespace(
        channel=channel, afk=False, mute=False, deaf=False,
        self_mute=False, self_deaf=False, self_stream=False,
        self_video=False, suppress=False, request_to_speak_timestamp=None)


async def _handle_voice(session: Session, payload: dict, *, join: bool):
    """voice_join / voice_leave act: real on_voice_state_update.

    Payload: {"type": "voice_join"|"voice_leave", "channel_id": "..."}.
    The fixture guild has no voice channels; the named fake channel
    stands in (its members list is the room occupancy the private
    voice listener reads). ``member.voice`` is mirrored so product
    code reading the member's current voice state sees the move.
    """
    channel_id = payload.get("channel_id") or payload.get("channel")
    channel = _guild_channel(session, channel_id) if channel_id else None
    if channel is None and channel_id is not None:
        return _refuse(session, f"voice act reddedildi: bilinmeyen kanal: {channel_id}")
    if channel is None:
        channel = session.server.kanal_genel
        channel_id = str(channel.id)
    before = _voice_state(None if join else channel)
    after = _voice_state(channel if join else None)
    session.member.voice = after
    # EMU-HB2: keep the channel occupancy list the real listeners read
    # (channel.members) in step with the act — private_voice decides
    # empty-room deletion and ownership transfer from it.
    try:
        _occupants = channel._fake_members
    except Exception:
        _occupants = None
        try:
            channel._fake_members = _occupants = []
        except Exception:
            pass
    if _occupants is not None:
        _occupants[:] = [m for m in _occupants
                         if getattr(m, "id", None) != session.member.id]
        if join:
            _occupants.append(session.member)
    outputs: list = []
    session._active_channel_id = str(channel_id)
    try:
        await _dispatch_event(session, outputs, "voice_state_update",
                              session.member, before, after)
    finally:
        session._active_channel_id = None
    summaries = _outputs_to_messages(session, outputs)
    verb = "voice_join" if join else "voice_leave"
    note = f"{verb} kanal={channel_id} (on_voice_state_update tetiklendi)"
    return note + ("; " + "; ".join(summaries) if summaries else "")


async def _handle_delete(session: Session, payload: dict):
    """delete act (EMU-HB2): the member deletes their own STATE message.

    Payload: {"type": "delete"|"message_delete", "message_id": "mN"}.
    The message leaves STATE and the real ``on_message_delete``
    listeners fire with a fake carrying its content/author/channel —
    exactly the gateway path a self-delete takes (the delete-log leg
    P3 could not exercise). Unknown or bot-authored ids are refused.
    """
    mid = payload.get("message_id") or payload.get("message") or payload.get("id")
    if mid is None:
        return _refuse(session, "delete reddedildi: message_id gerekli")
    target = next((m for m in session.messages
                   if m["id"] == str(mid) and not m["author"]["bot"]), None)
    if target is None:
        return _refuse(session, f"delete reddedildi: bilinmeyen mesaj: {mid}")
    content = target.get("content") or ""
    channel_id = target.get("channel_id")
    session.messages.remove(target)
    outputs: list = []
    msg = _fake_message(session, outputs, content, channel_id=channel_id,
                        message_id=target["id"])
    session._active_channel_id = channel_id
    try:
        await _dispatch_event(session, outputs, "message_delete", msg)
    finally:
        session._active_channel_id = None
    summaries = _outputs_to_messages(session, outputs)
    note = f"mesaj silindi: {mid} (on_message_delete tetiklendi)"
    return note + ("; " + "; ".join(summaries) if summaries else "")


def _state_message_by_real_id(session: Session, mid):
    """STATE row bound to a sent fake with numeric id ``mid``, or None.

    FLOW12-EMUSTATE (emu §11): a persona holding the real message id
    (e.g. the giveaway record's ``message_id: 9701`` for a tick-created
    announcement) targets the announcement by that id, exactly as
    attempted in the round-3 session act. Resolution goes through
    the same fake<->row binding act-sent messages use
    (``_capture_by_state``), falling back to the channels'
    ``_sent_messages`` registries' ``state_message_id`` stamps.
    """
    try:
        wanted = int(str(mid))
    except (TypeError, ValueError):
        return None
    by_state = getattr(session, "_capture_by_state", None) or {}
    for state_id, sent in by_state.items():
        if getattr(sent, "id", None) == wanted:
            return next(
                (m for m in session.messages if m["id"] == str(state_id)),
                None)
    channels = list(session.server.guild.channels) + [session.dm_channel]
    for ch in channels:
        for cand in getattr(ch, "_sent_messages", []) or []:
            if getattr(cand, "id", None) != wanted:
                continue
            state_id = getattr(cand, "state_message_id", None)
            if state_id is None:
                return None
            return next(
                (m for m in session.messages if m["id"] == str(state_id)),
                None)
    return None


async def _handle_reaction(session: Session, payload: dict):
    """reaction act: record on the STATE message + real reaction events.

    Payload: {"type": "reaction", "message_id": "mN", "emoji": "..."}.
    The reaction lands on the target message's ``reactions`` list in
    STATE and both gateway events fire (raw_reaction_add, then
    reaction_add) with the session member as the reacting user, so
    any product reaction listener runs on the real dispatch path.
    """
    emoji = str(payload.get("emoji") or payload.get("reaction") or "")
    mid = payload.get("message_id")
    # FLOW12-EMUSTATE: a tick-created announcement must be mirrored
    # before target resolution, and may be addressed by its real
    # (numeric) message id as well as its STATE id.
    _mirror_uncaptured_sends(session)
    target = next((m for m in session.messages if m["id"] == str(mid)), None)
    if target is None and mid is not None:
        target = _state_message_by_real_id(session, mid)
    if not emoji:
        return _refuse(session, "reaction reddedildi: emoji bos")
    if target is None:
        return _refuse(session, f"reaction reddedildi: bilinmeyen mesaj: {mid}")
    reactions = target.setdefault("reactions", [])
    reactions.append({"emoji": emoji,
                      "user": session.member.display_name,
                      "user_id": str(session.member.id)})
    # FIX-R7-H1: mirror the vote onto the captured FakeMessage that
    # rendered as this STATE row, so product read-backs
    # (reaction.users() on the fetched giveaway/suggest message)
    # see the entrant/voter — STATE-only recording left every
    # participant list empty. Fallback: scan channel registries
    # for a bound fake if the render-time map missed it.
    sent = getattr(session, "_capture_by_state", {}).get(str(target["id"]))
    if sent is None:
        channels = list(session.server.guild.channels) + [session.dm_channel]
        for ch in channels:
            for cand in getattr(ch, "_sent_messages", []) or []:
                if getattr(cand, "state_message_id", None) == target["id"]:
                    sent = cand
                    break
            if sent is not None:
                break
    if sent is not None:
        await sent.add_reaction(emoji, user=session.member)
    channel_id = target.get("channel_id")
    guild, channel = _interaction_context(session, channel_id)
    author = session.member
    if target["author"].get("bot"):
        author = getattr(session.server, "bot_uye", None) or session.server.guild.me
    msg = _fake_message(session, [], target.get("content") or "",
                        channel_id=channel_id, author=author,
                        message_id=target["id"])
    reaction = SimpleNamespace(emoji=emoji, message=msg, channel=channel,
                               guild=guild, count=len(reactions),
                               me=False)
    raw_payload = SimpleNamespace(
        emoji=emoji, user_id=session.member.id, message_id=msg.id,
        channel_id=getattr(channel, "id", None),
        guild_id=getattr(guild, "id", None) if guild else None,
        member=session.member)
    outputs: list = []
    session._active_channel_id = channel_id
    try:
        await _dispatch_event(session, outputs, "raw_reaction_add",
                              raw_payload)
        await _dispatch_event(session, outputs, "reaction_add",
                              reaction, session.member)
    finally:
        session._active_channel_id = None
    summaries = _outputs_to_messages(session, outputs)
    note = (f"reaction {emoji!r} -> {target['id']} "
            f"(on_reaction_add tetiklendi)")
    return note + ("; " + "; ".join(summaries) if summaries else "")


def _handle_advance_time(session: Session, payload: dict):
    """advance_time act: move the session virtual clock forward.

    Payload: {"type": "advance_time", "seconds": N} (aliases:
    "time_advance"; seconds may also arrive as "delta_seconds"/
    "delta"). No STATE message is created — this is a harness clock
    act, logged in the transcript like any other act. Non-positive or
    non-numeric values are refused without moving the clock (moving
    backwards would make cooldown retry_after exceed its window).
    """
    raw = None
    for key in ("seconds", "delta_seconds", "delta", "amount"):
        if payload.get(key) is not None:
            raw = payload.get(key)
            break
    try:
        seconds = float(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return _refuse(session, f"advance_time reddedildi: gecersiz sure {raw!r}")
    if not math.isfinite(seconds) or seconds <= 0:
        return _refuse(session, f"advance_time reddedildi: sure pozitif olmali ({raw!r})")
    return f"sanal saat ilerletildi: +{seconds:g}sn -> {session.advance(seconds)}"


# ---------------------------------------------------------------------------
# Etkilesimler (buton/select/modal)
# ---------------------------------------------------------------------------
async def _invoke_child(child, interaction):
    cb = child.callback
    try:
        result = cb(interaction)
    except TypeError:
        result = cb(interaction, child)
    if inspect.isawaitable(result):
        await result


def _entry_is_live(entry) -> bool:
    """Discord refuses stopped views and disabled children; so do we."""
    view, child = entry["view"], entry["child"]
    is_stopped = getattr(view, "is_stopped", None)
    if callable(is_stopped) and is_stopped():
        return False
    return not bool(getattr(child, "disabled", False))


def _resolve_control(session: Session, cid: str, kind: str, message_id=None):
    """Resolve a control entry: message-bound, stopped/disabled refused.

    Returns (entry, None) or (None, refusal_summary). With message_id,
    only the entry bound to that message is considered (and refused if
    its view stopped / child disabled — Discord behaviour). Without,
    the newest live entry wins; a retired panel's entries never shadow
    a live one (the EMU-08 tour loop).
    """
    entries = [e for e in session.controls.get(cid, []) if e["kind"] == kind]
    if message_id is not None:
        bound = [e for e in entries
                 if str(e.get("message_id")) == str(message_id)]
        if not bound:
            return None, f"bilinmeyen {kind} (mesaj eslesmedi): {cid}@{message_id}"
        entry = bound[-1]
        if not _entry_is_live(entry):
            return None, (f"stopped/disabled {kind} cagrilmadi: {cid} "
                          f"(mesaj {message_id})")
        return entry, None
    if not entries:
        return None, f"bilinmeyen {kind}: {cid}"
    live = [e for e in entries if _entry_is_live(e)]
    if not live:
        return None, f"stopped/disabled {kind} cagrilmadi: {cid}"
    return live[-1], None


def _bound_sent_message_id(session: Session, entry):
    """Numeric id of the captured sent message bound to this control.

    Product vote handlers key their records by the id returned from
    ``channel.send`` at creation time; the interaction message must
    carry that same id or ``_find_active`` reports a live poll as
    closed. Falls back to a freshly allocated capture id when the
    STATE row has no bound sent message (GAPFIX-1).
    """
    by_state = getattr(session, "_capture_by_state", None) or {}
    sent = by_state.get(entry.get("message_id"))
    if sent is not None and getattr(sent, "id", None) is not None:
        return sent.id
    return 99001  # FakeMessage's historical default id


def _interaction_for(session: Session, entry, outputs, data):
    guild, channel = _interaction_context(session, entry["channel_id"])
    # FIX-R3-H1 (R3-01): populate the interaction message to
    # InboundMessage depth from session/entry — product confirm paths
    # run bot.get_context(interaction.message), which reads
    # content/author/channel/guild/_state. Content mirrors the bound
    # STATE message (embed-only bot messages carry ""), mentions are
    # the fake members that content mentions.
    state_msg = next(
        (m for m in session.messages
         if str(m.get("id")) == str(entry.get("message_id"))), None)
    content = (state_msg or {}).get("content") or ""
    mentions = []
    if content and guild is not None:
        import re as _re

        for _mid in _re.findall(r"<@!?(\d+)>", str(content)):
            _member = guild.get_member(int(_mid))
            if _member is not None:
                mentions.append(_member)
    # EMU-HB2: when this STATE row was rendered from a captured send,
    # carry that send's real message id on the interaction message —
    # product handlers look records up by interaction.message.id
    # (poll votes/reaction reads), and the synthetic default id made
    # every such lookup miss ("Bu anket kapalı" on live polls).
    _bound_sent = getattr(session, "_capture_by_state", {}).get(
        str(entry.get("message_id")))
    return FakeInteraction(
        user=session.member, guild=guild, channel=channel,
        bot=_HANDLE.bot, locale=session.locale, outputs=outputs, data=data,
        message=FakeMessage(
            outputs, state_message_id=entry.get("message_id"),
            message_id=_bound_sent_message_id(session, entry),
            content=content, author=session.member, channel=channel,
            guild=guild, mentions=mentions),
    )


async def _handle_button(session: Session, button_id: str, message_id=None):
    entry, refusal = _resolve_control(session, button_id, "button", message_id)
    if entry is None:
        return _refuse(session, refusal)
    view, child = entry["view"], entry["child"]
    session._active_channel_id = entry["channel_id"]
    outputs: list = []
    interaction = _interaction_for(
        session, entry, outputs, {"custom_id": button_id})
    # EMU-HB2: capture runs around interaction acts too — setup flows
    # post panels via interaction.channel.send from button callbacks,
    # which previously bypassed STATE entirely.
    with _capture(session, outputs):
        check = getattr(view, "interaction_check", None)
        if check is not None:
            try:
                ok = await check(interaction)
            except Exception:
                ok = True
            if ok is False and outputs:
                return "; ".join(_outputs_to_messages(session, outputs))
        await _invoke_child(child, interaction)
    return "; ".join(_outputs_to_messages(session, outputs, replace_last=True)) or "buton islendidi (cikti yok)"


async def _handle_select(session: Session, select_id: str, values, message_id=None):
    entry, refusal = _resolve_control(session, select_id, "select", message_id)
    if entry is None:
        return _refuse(session, refusal)
    view, child = entry["view"], entry["child"]
    session._active_channel_id = entry["channel_id"]
    outputs: list = []
    interaction = _interaction_for(
        session, entry, outputs,
        {"custom_id": select_id, "values": list(values or [])})
    with _capture(session, outputs):
        check = getattr(view, "interaction_check", None)
        if check is not None:
            try:
                ok = await check(interaction)
            except Exception:
                ok = True
            if ok is False and outputs:
                return "; ".join(_outputs_to_messages(session, outputs))
        # discord.py dispatch sirasinda Select.values'i doldurur; biz de ayni.
        # UserSelect'te degerler discord.Member nesneleridir (tests/ deseni:
        # MagicMock(spec=discord.Member) fake uyeyle doldurulur).
        # ChannelSelect/RoleSelect degerleri de gercekte nesnedir
        # (setup.py callback'leri self.values[0].id okur) — fake guild
        # nesneleriyle cozeriz.
        resolved = list(values or [])
        import discord as _discord

        tname = type(child).__name__
        if tname in ("UserSelect", "MemberSelect"):
            resolved = []
            for v in (values or []):
                m = session.server.guild.get_member(int(v)) if str(v).isdigit() else None
                if m is not None:
                    mock = MagicMock(spec=_discord.Member)
                    mock.id = m.id
                    mock.name = m.name
                    mock.display_name = m.display_name
                    mock.mention = m.mention
                    mock.guild = session.server.guild
                    mock.roles = m.roles
                    mock.guild_permissions = m.guild_permissions
                    mock.bot = False
                    # FIX-R3-H1: can_moderate compares top_role.position;
                    # a spec-only MagicMock returns a MagicMock there and
                    # the int comparison dies (panel warn confirm failed).
                    mock.top_role = (
                        getattr(m, "top_role", None)
                        or (m.roles[0] if m.roles else session.server.rol_uye))
                    mock.is_timed_out = lambda: False
                    resolved.append(mock)
        elif isinstance(child, _discord.ui.ChannelSelect):
            resolved = []
            for v in (values or []):
                ch = (session.server.guild.get_channel(int(v))
                      if str(v).isdigit() else None)
                resolved.append(ch if ch is not None else v)
        elif isinstance(child, _discord.ui.RoleSelect):
            resolved = []
            for v in (values or []):
                role = (session.server.guild.get_role(int(v))
                        if str(v).isdigit() else None)
                resolved.append(role if role is not None else v)
        try:
            child._values = resolved
        except Exception:
            pass
        await _invoke_child(child, interaction)
    return "; ".join(_outputs_to_messages(session, outputs, replace_last=True)) or "select islendi (cikti yok)"


async def _handle_modal(session: Session, modal_id: str, values: dict):
    entry = session.modals.get(modal_id)
    if entry is None:
        return _refuse(session, f"bilinmeyen modal: {modal_id}")
    session.modals.pop(modal_id, None)
    if isinstance(entry, tuple):
        modal, chan_id = entry
    else:  # eski kayit bicimi (savunma)
        modal, chan_id = entry, None
    session._active_channel_id = chan_id
    guild, channel = _interaction_context(session, chan_id)
    values = values or {}
    try:
        children = list(modal.walk_children())
    except Exception:
        children = list(getattr(modal, "children", []) or [])
    for i, child in enumerate(children):
        target = getattr(child, "component", child)  # discord.py Label sarmali
        if not hasattr(target, "value") and not hasattr(target, "_value"):
            continue
        candidates = [getattr(child, "custom_id", None)
                      or getattr(target, "custom_id", None),
                      getattr(child, "label", None)
                      or getattr(target, "label", None),
                      str(i)]
        val = None
        for cand in candidates:
            if cand is not None and cand in values:
                val = values[cand]
                break
        if val is None and "*" in values:
            val = values["*"]
        if val is None:
            continue
        try:
            target.value = val
        except Exception:
            target._value = val
    outputs: list = []
    interaction = FakeInteraction(
        user=session.member, guild=guild,
        channel=channel, bot=_HANDLE.bot,
        locale=session.locale, outputs=outputs,
        data={"custom_id": modal_id, "components": []},
    )
    on_submit = getattr(modal, "on_submit", None)
    if on_submit is not None:
        with _capture(session, outputs):
            await on_submit(interaction)
    return "; ".join(_outputs_to_messages(session, outputs)) or "modal islendi (cikti yok)"


# ---------------------------------------------------------------------------
# EMU-HB2 seeded examples: one open poll + one starboard post in STATE
# ---------------------------------------------------------------------------
def _seeded_poll_record(session: Session):
    """Upsert the seeded open poll into the polls JSON store (idempotent)."""
    import Commands.polls as polls_mod

    created_at = fx.EXAMPLE_POLL_CREATED_AT
    record = {
        "guild_id": session.server.guild.id,
        "channel_id": fx.EXAMPLE_POLL_CHANNEL_ID,
        "message_id": fx.EXAMPLE_POLL_MESSAGE_ID,
        "author_id": fx.EXAMPLE_POLL_AUTHOR_ID,
        "question": fx.EXAMPLE_POLL_QUESTION,
        "options": list(fx.EXAMPLE_POLL_OPTIONS),
        "votes": {},
        "created_at": created_at,
        "end_time": created_at + 7 * 24 * 3600,
        "duration_secs": 7 * 24 * 3600,
        "locale": session.locale,
        "status": "active",
    }
    data = polls_mod._load()
    data["active"] = [
        r for r in data.get("active", [])
        if not (r.get("message_id") == record["message_id"]
                and r.get("guild_id") == record["guild_id"])
    ] + [record]
    data.setdefault("history", [])
    polls_mod.json_save(polls_mod.DB_FILE, data)
    return record


def _render_seeded_examples(session: Session):
    """Render the seeded poll + starboard post into the session STATE.

    Both rows are built by the real product embed builders and bound
    to captured fakes carrying the fixture message ids, so product
    lookups by message id (poll vote, starboard sync) find them and
    the buttons are clickable acts. Failures are logged, never hidden:
    a session without its seeded examples must say so in the log.
    """
    import logging

    from fakes import _register_sent

    bot = _HANDLE.bot
    guild = session.server.guild
    bot_member = getattr(guild, "me", None)
    # Seeded open poll in #genel (2001).
    try:
        import Commands.polls as polls_mod

        record = _seeded_poll_record(session)
        embed = polls_mod.build_poll_embed(bot, record, session.locale, state="live")
        view = polls_mod.PollView(
            bot, options=list(record["options"]), locale=session.locale)
        channel = session.server.kanal_genel
        sent = FakeMessage(
            [], message_id=fx.EXAMPLE_POLL_MESSAGE_ID, content="",
            author=bot_member, channel=channel, guild=guild)
        sent.embed = embed
        sent.embeds = [embed]
        _register_sent(channel, sent)
        session._active_channel_id = str(channel.id)
        _outputs_to_messages(session, [{
            "kind": "send", "content": None, "embed": embed, "embeds": None,
            "view": view, "modal": None, "file": None,
            "message_id": sent.id, "sent_message": sent}])
    except Exception:
        logging.getLogger(__name__).exception(
            "emu: seeded poll render failed (session=%s)", session.session_id)
    finally:
        session._active_channel_id = None
    # Seeded starboard post in #duyurular (2002).
    try:
        from Commands.starboard import build_starboard_embed

        origin_author = getattr(session.server, "uye2", None) or session.member
        original = _fake_message(
            session, [], fx.STARBOARD_EXAMPLE_CONTENT,
            channel_id=str(fx.STARBOARD_ORIGIN_CHANNEL_ID),
            author=origin_author, message_id=fx.STARBOARD_MESSAGE_ID)
        embed = build_starboard_embed(
            original, fx.STARBOARD_STAR_COUNT, session.locale)
        channel = session.server.kanal_duyurular
        sent = FakeMessage(
            [], message_id=fx.STARBOARD_POST_MESSAGE_ID, content="",
            author=bot_member, channel=channel, guild=guild)
        sent.embed = embed
        sent.embeds = [embed]
        _register_sent(channel, sent)
        session._active_channel_id = str(channel.id)
        _outputs_to_messages(session, [{
            "kind": "send", "content": None, "embed": embed, "embeds": None,
            "view": None, "modal": None, "file": None,
            "message_id": sent.id, "sent_message": sent}])
    except Exception:
        logging.getLogger(__name__).exception(
            "emu: seeded starboard render failed (session=%s)", session.session_id)
    finally:
        session._active_channel_id = None


# ---------------------------------------------------------------------------
# Emulator facade
# ---------------------------------------------------------------------------
class Emulator:
    def __init__(self):
        self.sessions: dict[str, Session] = {}
        self._seq = 0
        self._lock = threading.Lock()

    def create_session(self, persona_id: str, locale: str, *,
                       moderator_grant: bool = False,
                       automod_grant: bool = False,
                       giveaway_grant: bool = False,
                       suggest_channel: bool = False,
                       hidden_channel: bool = False,
                       forum_channel: bool = False,
                       actor_role=None) -> Session:
        # EMU-HB2: an explicit actor_role selects the acting member;
        # unknown roles raise before anything is created (no silent
        # fallback to the default member).
        canonical_role, role_persona = _resolve_actor_role(actor_role)
        _HANDLE.ensure()
        _reset_cooldowns(_HANDLE.bot)
        # FIX-R6-HB (H6): every session owns a fresh FakeDB instead of
        # resetting the shared one. Creating a second session no
        # longer wipes the first session's tables/locale dicts, so
        # concurrent persona runs on one server stay isolated; the
        # engine swaps the active session's DB onto the bot per act
        # (_activate_session). Refusing a second live session was
        # rejected: there is no close-session intent in the protocol
        # and in-process callers legitimately hold several sessions.
        locale_norm = _norm_locale(locale)
        db = fx.FakeDB(locale=locale_norm)
        with self._lock:
            self._seq += 1
            sid = f"emu-{self._seq}"
        server, member = _make_server(role_persona or (persona_id or "uye"),
                                      include_hidden=hidden_channel,
                                      include_forum=forum_channel)
        session = Session(sid, persona_id or "uye", locale_norm, server,
                          member, db=db, actor_role=canonical_role)
        # FIX-R6-HC (H8): record the explicit seed opt-ins on the
        # session so scenarios/tests can assert which universe was
        # requested (defaults stay off for automod/hidden/forum).
        session.moderator_grant = bool(moderator_grant)
        session.automod_grant = bool(automod_grant)
        session.giveaway_grant = bool(giveaway_grant)
        session.suggest_channel = bool(suggest_channel)
        session.hidden_channel = bool(hidden_channel)
        session.forum_channel = bool(forum_channel)
        self.sessions[sid] = session
        _activate_session(session)
        # FIX-R2-B2 (R2-03): the fixture guild already granted the
        # Moderator role (4002) the moderation commands through the
        # product's panel path -- a command_permissions seed, NOT
        # administrator (which would open every owner gate, checks.py
        # :181-182, and break the persona).
        # FIX-R8-H1: that seed is now opt-in. The DEFAULT session is
        # the ungranted-moderator baseline (p3 gets the real denial),
        # so grant causality is observable; moderator_grant=True
        # opens the granted universe explicitly, mirroring
        # automod_grant/giveaway_grant.
        # FIX-R6-HC (H8): automod_grant=True is the only way the
        # automod root joins the seed — an explicit scenario request,
        # never the default; the seeded example ticket row is part of
        # every session's fixture universe.
        if moderator_grant:
            _HANDLE.run(fx.seed_moderator_special_role_grants(
                session.db, automod_grant=automod_grant))
        elif automod_grant:
            _HANDLE.run(fx.seed_moderator_automod_grant(session.db))
        # FIX-R7-HF (H-R7-2/H-R7-5): opt-in persona seeds — the event
        # role giveaway grant and the suggestion board channel join
        # the universe only on explicit scenario request (defaults
        # off, so ungranted-denial pins stay honest).
        if giveaway_grant:
            _HANDLE.run(fx.seed_event_role_grant(session.db))
        if suggest_channel:
            _HANDLE.run(fx.seed_suggestion_channel(session.db))
        _HANDLE.run(fx.seed_example_ticket(session.db))
        # EMU-HB2 (P1): seeded starboard settings+entry join every
        # session's fixture universe, like the example ticket row.
        _HANDLE.run(fx.seed_example_starboard(session.db))
        _set_session_locale(session)  # seed only at opening (EMU-17)
        # FIX-R6-HB (H5): opening a session IS the persona joining the
        # server, so the real on_member_join listeners fire here: the
        # welcome leg (DM-first, Events/onboarding.py) lands in STATE
        # as the session's first bot message, alongside role-restore
        # and invite listeners on the same dispatch path.
        async def _join():
            outputs = []
            session._active_channel_id = DM_CHANNEL_ID
            try:
                await _dispatch_event(session, outputs, "member_join",
                                      session.member)
                # Render before the DM context resets so the welcome
                # message carries its dm channel tag in STATE.
                return _outputs_to_messages(session, outputs)
            finally:
                session._active_channel_id = None

        with _session_clock_time(session):
            join_summaries = _HANDLE.run(_join())
        # EMU-HB2 (P1): the seeded open poll + starboard post render
        # right after the welcome DM so every session opens with a
        # findable poll and starboard example in STATE.
        _render_seeded_examples(session)
        join_note = ("on_member_join dispatched"
                     + ("; " + "; ".join(join_summaries) if join_summaries
                        else " (no listener output)"))
        self._log(session, "session acildi",
                  f"persona={session.persona_id} locale={session.locale}; "
                  f"{join_note}")
        return session

    def get_session(self, session_id: str) -> Session | None:
        return self.sessions.get(session_id)

    def act(self, session: Session, payload: dict) -> Session:
        _HANDLE.ensure()
        _activate_session(session)  # H6: swap in this session's DB/caches
        _sync_session_locale(session)  # adopt mid-session changes; no reseed
        atype = payload.get("type")
        started = session.tick()
        session._act_refusal = None
        # FLOW12-EMUSTATE: mirror tick/cog sends that landed between
        # acts before this act resolves any target (a reaction act on
        # a tick-created announcement must find its STATE row).
        _mirror_uncaptured_sends(session)

        async def _run():
            if atype == "message":
                return await _handle_message(session, str(payload.get("content") or ""),
                                             channel_id=payload.get("channel_id"),
                                             reply_to=payload.get("reply_to"))
            if atype == "slash":
                return await _handle_slash(session, payload)
            if atype == "mention":
                return await _handle_mention(session, payload)
            if atype in ("edit", "message_edit"):
                return await _handle_edit(session, payload)
            if atype in ("delete", "message_delete"):
                return await _handle_delete(session, payload)
            if atype in ("voice_join", "voice_leave"):
                return await _handle_voice(session, payload,
                                           join=atype == "voice_join")
            if atype == "reaction":
                return await _handle_reaction(session, payload)
            if atype in ("advance_time", "time_advance"):
                return _handle_advance_time(session, payload)
            if atype == "button":
                return await _handle_button(session, str(payload.get("button_id") or ""),
                                            message_id=payload.get("message_id"))
            if atype == "select":
                return await _handle_select(session, str(payload.get("select_id") or ""),
                                            payload.get("values") or [],
                                            message_id=payload.get("message_id"))
            if atype == "modal_submit":
                return await _handle_modal(session, str(payload.get("modal_id") or ""),
                                            payload.get("values") or {})
            # EMU-HB2: unknown acts are refused loudly (ok:false +
            # reason via _last_act) instead of silently passing as
            # ok:true with zero effect (P3 friction 5).
            return _refuse(session, (
                f"bilinmeyen eylem turu: {atype!r} (unknown act type); "
                "supported types: message, slash, mention, edit, "
                "message_edit, delete, message_delete, voice_join, "
                "voice_leave, reaction, advance_time, time_advance, "
                "button, select, modal_submit"))

        # FIX-R3-H2: cooldowns read the session virtual clock during
        # the whole act (message/slash/mention dispatch AND button/
        # modal paths that re-dispatch internally); STATE timestamps
        # tick the same clock outside this patch.
        with _session_clock_time(session):
            summary = _HANDLE.run(_run())
        # FLOW12-EMUSTATE: a cog tick may have fired during this act
        # outside the capture window (after dispatch restored the
        # channel sends); mirror its sends before STATE is read back.
        _mirror_uncaptured_sends(session)
        session._last_act = {
            "ok": session._act_refusal is None,
            "reason": session._act_refusal,
            "type": atype,
        }
        session._act_refusal = None
        chan_note = f" kanal={payload.get('channel_id')}" if payload.get("channel_id") else ""
        self._log(session, f"{atype}{chan_note} @ {started}", summary)
        return session

    @staticmethod
    def _log(session: Session, action: str, summary: str):
        session.transcript.append(f"- **{session.tick()}** `{action}` -> {summary}")

    def transcript(self, session: Session) -> str:
        lines = [
            f"# Emulator transcript — {session.session_id}",
            "",
            f"- Persona: `{session.persona_id}` ({session.member.display_name})",
            f"- Dil: `{session.locale}`",
            f"- Sunucu: {session.guild_dict['name']}",
            "",
            "## Turlar",
            "",
            *session.transcript,
            "",
            "## Mesajlar",
            "",
        ]
        for m in session.messages:
            who = m["author"]["name"] + (" (bot)" if m["author"]["bot"] else "")
            lines.append(f"- `{m['timestamp']}` **{who}**: {m['content'] or _embed_title(m['embeds'])}")
        return "\n".join(lines) + "\n"


EMULATOR = Emulator()
