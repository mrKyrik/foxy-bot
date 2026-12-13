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
import os
import sys
import threading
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

import fixtures as fx  # noqa: E402  (sibling harness fakes)
from fakes import CaptureDest, FakeDMChannel, FakeInteraction, FakeMessage, capture_send  # noqa: E402

SUPPORTED_LOCALES = ("tr", "en", "de", "fr")
BOT_NAME = "Kumiho"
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

# Persona uye'si bu komutlarda gercek yetki-hatasi embed'i alir.
_PRIVILEGED = {
    "ban", "kick", "softban", "unban", "timeout", "warn", "purge", "nuke",
    "slowmode", "modpanel", "setup", "modlogs",
}
_PRIVILEGED_PERMS = {
    "ban": "ban_members", "kick": "kick_members", "softban": "ban_members",
    "unban": "ban_members", "timeout": "moderate_members",
    "warn": "moderate_members", "purge": "manage_messages",
    "nuke": "manage_channels", "slowmode": "manage_channels",
    "modpanel": "moderate_members", "setup": "administrator",
    "modlogs": "moderate_members",
}
# Callback'i gercekten surulen cekirdek komutlar (argumansiz calisirlar).
_REAL_CALLBACKS = {
    "ping", "tur", "modpanel", "setup", "language", "dil", "help",
}


def _norm_locale(locale) -> str:
    loc = str(locale or "tr").lower()
    return loc if loc in SUPPORTED_LOCALES else "tr"


def _style_name(style) -> str:
    name = getattr(style, "name", None) or str(style)
    return name.rsplit(".", 1)[-1].lower()


class Session:
    def __init__(self, session_id, persona_id, locale, server, member):
        self.session_id = session_id
        self.persona_id = persona_id
        self.locale = locale
        self.server = server
        self.member = member
        self.messages = []          # STATE mesajlari (dict)
        self.controls = {}          # control_id -> (view, child, kind)
        self.modals = {}            # modal_id -> modal nesnesi
        self.transcript = []        # markdown satirlari
        self.dm_channel = FakeDMChannel(recipient=member)
        self._active_channel_id = None  # yalniz DM/guild-kanal act'lerinde set
        self._clock = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
        self._msg_seq = 0

    def tick(self) -> str:
        self._clock += timedelta(seconds=1)
        return self._clock.isoformat()

    @property
    def guild_dict(self):
        g = self.server.guild
        return {
            "name": g.name,
            "channels": [
                {"id": str(c.id), "name": c.name, "topic": getattr(c, "topic", "") or "",
                 "type": "text", "guild_id": str(g.id)}
                for c in g.channels
            ] + [{
                "id": DM_CHANNEL_ID, "name": DM_CHANNEL_NAME, "topic": "",
                "type": "dm", "guild_id": None,
            }],
            "roles": [{"id": str(r.id), "name": r.name} for r in g.roles],
        }

    def state(self):
        return {
            "session_id": self.session_id,
            "guild": self.guild_dict,
            "messages": list(self.messages),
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
        bot.is_owner = AsyncMock(return_value=True)
        await main_module.load_cogs()
        self.main = main_module
        self.bot = bot

    def ensure(self):
        if self.bot is None:
            self.run(self._load())
        return self.bot


_HANDLE = _BotHandle()


def _set_session_locale(session: Session) -> None:
    """FakeDB + i18n cache'lerini oturum diline cek (snapshot deseni)."""
    bot = _HANDLE.bot
    db = getattr(bot, "db", None)
    if db is not None:
        db.locale = session.locale
        try:
            db.users[str(session.member.id)] = (session.locale, "explicit")
        except Exception:
            pass
    try:
        import core.i18n_store as store

        for name in ("_user_locale_cache", "_guild_locale_cache"):
            cache = getattr(store, name, None)
            if isinstance(cache, dict):
                cache.clear()
    except Exception:
        pass


def _make_server(persona_id: str):
    server = fx.make_example_server()
    # Emulator evreni: fixtures'in 3 kanalina #ticketler eklenir.
    ticketler = fx.FakeChannel(2004, "ticketler", guild=server.guild)
    server.guild.channels.append(ticketler)
    server.kanal_ticketler = ticketler
    server.kanallar.append(ticketler)

    key = _PERSONA_MEMBERS.get(str(persona_id or "").lower(), "uye")
    if key in ("yonetici", "etkinlik"):
        # fixtures sablonlarinda karsiligi olmayan iki persona: uye
        # sablonunun uzerine yalniz yetki bayraklari + kendi rolu eklenir.
        import discord

        if key == "yonetici":
            rol = fx.FakeRole(4005, "Yönetici")
            perms = discord.Permissions(
                send_messages=True, view_channel=True, connect=True,
                read_message_history=True, administrator=True,
            )
            member = fx.FakeMember(1005, "admin", [rol], perms)
        else:
            rol = fx.FakeRole(4006, "Etkinlik")
            perms = discord.Permissions(
                send_messages=True, view_channel=True, connect=True,
                read_message_history=True, manage_guild=True,
                manage_channels=True,
            )
            member = fx.FakeMember(1006, "etkinlik", [rol], perms)
        server.guild.roles.append(rol)
        server.guild.members.append(member)
        setattr(server, key, member)
        setattr(server, f"rol_{key}", rol)
        return server, member
    member = getattr(server, key)
    if str(persona_id or "").lower() not in _PERSONA_MEMBERS and persona_id:
        # Bilinmeyen persona id'si: uye sablonuyla, kendi gorunen adiyla.
        member = fx.FakeMember(member.id, str(persona_id), member.roles,
                                 member.guild_permissions)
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
    return f"{slug}:{cb_name or index}"


def _is_random_id(custom_id) -> bool:
    return (isinstance(custom_id, str) and len(custom_id) == 32
            and all(c in "0123456789abcdef" for c in custom_id))


def _view_controls(session: Session, view):
    buttons, selects = [], []
    if view is None:
        return buttons, selects
    import discord

    for idx, child in enumerate(getattr(view, "children", []) or []):
        cid = _control_id(session, view, child, idx)
        is_select = isinstance(child, discord.ui.Select) or \
            type(child).__name__.endswith(("Select", "DynamicSelect")) or \
            (hasattr(child, "options") and not isinstance(child, discord.ui.Button))
        if is_select:
            options = [
                {"label": o.label, "value": o.value}
                for o in (getattr(child, "options", None) or [])
            ]
            if not options and type(child).__name__ in ("UserSelect", "MemberSelect"):
                # Gercek Discord UI kullanici listesini doldurur; emulator
                # sahte uyelerle ayni secimi sunar.
                options = [
                    {"label": m.display_name, "value": str(m.id)}
                    for m in session.server.guild.members if not m.bot
                ]
            selects.append({
                "id": cid,
                "placeholder": getattr(child, "placeholder", "") or "",
                "options": options,
            })
            session.controls[cid] = (view, child, "select",
                                     getattr(session, "_active_channel_id", None))
        elif isinstance(child, discord.ui.Button):
            buttons.append({
                "id": cid,
                "label": child.label or "",
                "style": _style_name(child.style),
                "disabled": bool(child.disabled),
            })
            session.controls[cid] = (view, child, "button",
                                     getattr(session, "_active_channel_id", None))
    return buttons, selects


def _embed_dict(session: Session, embed, view, attach_controls=False):
    buttons, selects = ([], [])
    if attach_controls:
        buttons, selects = _view_controls(session, view)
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
    }


def _modal_id_for(session: Session, modal) -> str:
    slug = type(modal).__name__.lower().replace("modal", "")
    mid = f"modal:{slug}"
    session.modals[mid] = (modal, getattr(session, "_active_channel_id", None))
    return mid


def _outputs_to_messages(session: Session, outputs, *, replace_last=False):
    """Captured outputs'u STATE mesajlarina cevirir; ozet dondurur.

    Edit ciktiqlari, bu turdan ONCE var olan son mesaji hedefler
    (edit_original_response da, turdaki "eski paneli oldur" edit'i de
    ayni mantik): tur icinde append edilen yeni mesajlar ezilmez.
    """
    summaries = []
    edit_target = session.messages[-1] if (replace_last and session.messages) else None
    for out in outputs:
        modal = out.get("modal")
        if modal is not None:
            mid = _modal_id_for(session, modal)
            fields = []
            for child in getattr(modal, "children", []) or []:
                fields.append({"name": getattr(child, "label", "") or "",
                               "value": getattr(child, "placeholder", "") or ""})
            embeds = [{
                "title": getattr(modal, "title", "") or "",
                "description": "",
                "fields": fields, "footer": "",
                "buttons": [], "selects": [],
            }]
            msg = _bot_message(session, "modal", embeds)
            session.messages.append(msg)
            summaries.append(f"modal acildi ({mid}): {embeds[0]['title']}")
            continue

        embeds_in = out.get("embeds") or ([out.get("embed")] if out.get("embed") else [])
        view = out.get("view")
        embeds = []
        for i, emb in enumerate(embeds_in):
            if emb is None:
                continue
            embeds.append(_embed_dict(session, emb, view, attach_controls=(i == 0)))
        if not embeds:
            embeds = [_embed_dict(session, _empty_embed(), view, attach_controls=True)]
            if out.get("content"):
                embeds[0]["description"] = str(out["content"])
        elif out.get("content") and not any(e["description"] for e in embeds):
            embeds[0]["description"] = str(out["content"])

        if out.get("kind") == "edit" and edit_target is not None:
            if embeds_in:
                edit_target["embeds"] = embeds
            elif view is not None and edit_target["embeds"]:
                # Yalniz view edit'i (eski paneli oldurme): embed korunur,
                # kontroller disabled halleriyle yeniden render edilir.
                buttons, selects = _view_controls(session, view)
                edit_target["embeds"][0]["buttons"] = buttons
                edit_target["embeds"][0]["selects"] = selects
            if out.get("content"):
                edit_target["content"] = str(out["content"])
            summaries.append("mesaj guncellendi: " + _embed_title(edit_target["embeds"]))
        else:
            msg = _bot_message(session, out.get("content") or "", embeds)
            session.messages.append(msg)
            summaries.append("bot: " + _embed_title(embeds))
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


def _bot_message(session: Session, content, embeds):
    session._msg_seq += 1
    msg = {
        "id": f"m{session._msg_seq}",
        "author": {"name": BOT_NAME, "bot": True},
        "content": str(content or ""),
        "embeds": embeds,
        "timestamp": session.tick(),
    }
    msg.update(_channel_tag(session))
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
        send=capture_send(outputs),
        reply=capture_send(outputs),
        defer=AsyncMock(return_value=None),
        bot_permissions=discord.Permissions.all(),
        permissions=member.guild_permissions,
        guild_permissions=member.guild_permissions,
    )
    ctx._session = session
    return ctx


def _convert_args(session: Session, tokens):
    """Ham token'lari uye/rol/int nesnelerine cevir (converter yerine)."""
    out = []
    guild = session.server.guild
    for tok in tokens:
        t = tok.strip()
        if t.startswith("<@") and t.endswith(">"):
            uid = t[2:-1].lstrip("!")
            m = guild.get_member(int(uid)) if uid.isdigit() else None
            out.append(m or t)
        elif t.startswith("<@&") and t.endswith(">"):
            rid = t[3:-1]
            out.append(guild.get_role(int(rid)) if rid.isdigit() else t)
        elif t.startswith("<#") and t.endswith(">"):
            cid = t[2:-1]
            out.append(guild.get_channel(int(cid)) if cid.isdigit() else t)
        elif t.lstrip("-").isdigit():
            out.append(int(t))
        else:
            member = next((m for m in guild.members if m.name == t), None)
            out.append(member or t)
    return out


# ---------------------------------------------------------------------------
# Komut calistirma
# ---------------------------------------------------------------------------
async def _run_help(session: Session, outputs, arg: str | None):
    main_mod = _HANDLE.main
    ctx = _make_ctx(session, outputs)
    help_cmd = main_mod.MyHelp()
    help_cmd.context = ctx
    help_cmd.get_destination = lambda: CaptureDest(outputs)
    await help_cmd.command_callback(ctx, command=arg or None)


async def _run_command_callback(session: Session, outputs, name: str, args):
    """Gercek cog callback'ini ham cevrilmis argumanlarla cagirir."""
    bot = _HANDLE.bot
    cmd = bot.get_command(name)
    if cmd is None:
        return False
    cog = getattr(cmd, "cog", None) or bot.cogs.get(
        getattr(cmd, "cog_name", "") or "")
    callback = getattr(cmd, "callback", None)
    if cog is None or callback is None:
        return False
    ctx = _make_ctx(session, outputs, command=cmd)
    converted = _convert_args(session, args)
    try:
        await callback(cog, ctx, *converted)
    except TypeError:
        await callback(cog, ctx)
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


async def _run_dm_checks(session: Session, cmd, outputs):
    """DM'de gercek dispatch kontrollerini kos (guild_only, kumiho_check,
    cog_check...). Ilk hata/ret exception olarak doner; basarida None.

    Guild yolunda kontroller bilincli atlanir (mevcut davranis birebir);
    DM'de ise guild_only gibi kontroller callback'ten ONCE calisir — yoksa
    callback govdesi ``ctx.guild`` erisiminde patlar ya da stub ile maskelenir.
    """
    from discord.ext import commands as _commands

    ctx = _make_ctx(session, outputs, command=cmd)
    try:
        cog = getattr(cmd, "cog", None)
        cog_check = getattr(cog, "cog_check", None) if cog is not None else None
        if cog_check is not None:
            res = cog_check(ctx)
            if inspect.isawaitable(res):
                res = await res
            if res is False:
                raise _commands.CheckFailure("cog_check reddi")
        for pred in list(getattr(cmd, "checks", []) or []):
            res = pred(ctx)
            if inspect.isawaitable(res):
                res = await res
            if res is False:
                raise _commands.CheckFailure("komut kontrolu reddi")
    except Exception as err:
        return err
    return None


def _error_output(session: Session, outputs, cmd, error):
    """Gercek on_command_error yolu: build_error_message embed'i output olarak."""
    from core.command_errors import build_error_message

    ctx = _make_ctx(session, outputs, command=cmd)
    embed, view, _kind = build_error_message(
        ctx, error, locale=session.locale)
    return {"kind": "send", "content": None, "embed": embed,
            "embeds": None, "view": view, "modal": None}


async def _handle_message(session: Session, content: str, channel_id=None):
    """Mesaj turu: channel_id yoksa varsayilan guild kanali (birebir eski
    davranis); "dm" ise ctx guild=None + DM fake channel ile calisir.

    DM'de gercek kod ne yapiyorsa o gorunur: handler icindeki hatalar
    gizlenmez (bkz. _handle_message_inner DM dallari).
    """
    resolved = None
    if channel_id is not None:
        resolved = _resolve_channel(session, channel_id)
        if resolved is None:
            session._active_channel_id = None
            session.messages.append(_user_message(session, content))
            return f"bilinmeyen kanal: {channel_id}"
        kind, _ch = resolved
        session._active_channel_id = DM_CHANNEL_ID if kind == "dm" else str(_ch.id)
    else:
        session._active_channel_id = None
    try:
        return await _handle_message_inner(session, content)
    finally:
        session._active_channel_id = None


async def _handle_message_inner(session: Session, content: str):
    outputs: list = []
    summary = ""
    if not content.startswith("f."):
        session.messages.append(_user_message(session, content))
        summary = "duz mesaj (bot yaniti yok)"
        return summary

    session.messages.append(_user_message(session, content))
    body = content[2:].strip()
    tokens = body.split()
    if not tokens:
        summary = "bos prefix"
        return summary
    name, args = tokens[0].lower(), tokens[1:]
    bot = _HANDLE.bot
    cmd = bot.get_command(name)
    is_privileged_persona = session.member.id == fx.UYE_ID
    is_dm = str(getattr(session, "_active_channel_id", None)) == DM_CHANNEL_ID

    if cmd is None and name not in ("help", "h"):
        from core.command_errors import build_error_message
        from discord.ext import commands as _commands

        ctx = _make_ctx(session, outputs)
        embed, view, _kind = build_error_message(
            ctx, _commands.CommandNotFound(name), locale=session.locale)
        out = {"kind": "send", "content": None, "embed": embed,
               "embeds": None, "view": view, "modal": None}
        summaries = _outputs_to_messages(session, [out])
        return "; ".join(summaries)

    if is_privileged_persona and name in _PRIVILEGED:
        from core.command_errors import build_error_message
        from discord.ext import commands as _commands

        ctx = _make_ctx(session, outputs, command=cmd)
        embed, view, _kind = build_error_message(
            ctx, _commands.MissingPermissions([_PRIVILEGED_PERMS[name]]),
            locale=session.locale)
        out = {"kind": "send", "content": None, "embed": embed,
               "embeds": None, "view": view, "modal": None}
        return "; ".join(_outputs_to_messages(session, [out]))

    if name in ("help", "h"):
        await _run_help(session, outputs, args[0] if args else None)
        return "; ".join(_outputs_to_messages(session, outputs))

    if is_dm and cmd is not None:
        # DM'de gercek kontroller once: guild_only/kumiho reddi callback
        # govdesine hic girmeden gercek hata embed'iyle gorunur (stub yok).
        check_err = await _run_dm_checks(session, cmd, outputs)
        if check_err is not None:
            outputs.append(_error_output(session, outputs, cmd, check_err))
            return "; ".join(_outputs_to_messages(session, outputs)) + \
                f" (DM kontrol hatasi: {type(check_err).__name__})"

    ran = False
    dm_error = False
    if name in _REAL_CALLBACKS or True:
        try:
            ran = await _run_command_callback(session, outputs, name, args)
        except TypeError:
            ran = False
        except Exception as exc:
            ran = bool(outputs)
            if is_dm:
                # Gercek bot: CommandInvokeError -> on_command_error embed'i.
                # Stub'la maskeleme; hata oldugu gibi gorunur.
                outputs.append(_error_output(session, outputs, cmd, exc))
                dm_error = True

    if dm_error:
        summary = "DM komut hatasi (gercek hata embed'i)"

    if not outputs and is_dm and ran:
        # Callback gercekten kostu ama DM'de sessiz kaldi: gercek davranis
        # sessizliktir, stub embed'le maskelenmez.
        summary = "DM'de sessiz komut (gercek cikti yok)"
    elif not outputs:
        # Gercek callback kosulamadi: locale metinli stub embed (uydurma yok).
        embed = _stub_embed(session, name, cmd)
        outputs.append({"kind": "send", "content": None, "embed": embed,
                        "embeds": None, "view": None, "modal": None})
        summary = "stub embed (locale metni)"
    else:
        summary = "komut calisti"
    summaries = _outputs_to_messages(session, outputs)
    return f"{summary}; " + "; ".join(summaries)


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


async def _handle_button(session: Session, button_id: str):
    entry = session.controls.get(button_id)
    if entry is None:
        return f"bilinmeyen buton: {button_id}"
    view, child, _kind, *_rest = entry
    chan_id = _rest[0] if _rest else None
    session._active_channel_id = chan_id
    guild, channel = _interaction_context(session, chan_id)
    outputs: list = []
    interaction = FakeInteraction(
        user=session.member, guild=guild,
        channel=channel, bot=_HANDLE.bot,
        locale=session.locale, outputs=outputs,
        data={"custom_id": button_id},
    )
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


async def _handle_select(session: Session, select_id: str, values):
    entry = session.controls.get(select_id)
    if entry is None:
        return f"bilinmeyen select: {select_id}"
    view, child, _kind, *_rest = entry
    chan_id = _rest[0] if _rest else None
    session._active_channel_id = chan_id
    guild, channel = _interaction_context(session, chan_id)
    outputs: list = []
    interaction = FakeInteraction(
        user=session.member, guild=guild,
        channel=channel, bot=_HANDLE.bot,
        locale=session.locale, outputs=outputs,
        data={"custom_id": select_id, "values": list(values or [])},
    )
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
    resolved = list(values or [])
    if type(child).__name__ in ("UserSelect", "MemberSelect"):
        resolved = []
        for v in (values or []):
            m = session.server.guild.get_member(int(v)) if str(v).isdigit() else None
            if m is not None:
                mock = MagicMock(spec=__import__("discord").Member)
                mock.id = m.id
                mock.name = m.name
                mock.display_name = m.display_name
                mock.mention = m.mention
                mock.guild = session.server.guild
                mock.roles = m.roles
                mock.guild_permissions = m.guild_permissions
                mock.bot = False
                mock.is_timed_out = lambda: False
                resolved.append(mock)
    try:
        child._values = resolved
    except Exception:
        pass
    await _invoke_child(child, interaction)
    return "; ".join(_outputs_to_messages(session, outputs, replace_last=True)) or "select islendi (cikti yok)"


async def _handle_modal(session: Session, modal_id: str, values: dict):
    entry = session.modals.get(modal_id)
    if entry is None:
        return f"bilinmeyen modal: {modal_id}"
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
        key = getattr(child, "custom_id", None) or getattr(child, "label", None)
        val = None
        if key in values:
            val = values[key]
        elif str(i) in values:
            val = values[str(i)]
        elif "*" in values:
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
        await on_submit(interaction)
    return "; ".join(_outputs_to_messages(session, outputs)) or "modal islendi (cikti yok)"


# ---------------------------------------------------------------------------
# Emulator facade
# ---------------------------------------------------------------------------
class Emulator:
    def __init__(self):
        self.sessions: dict[str, Session] = {}
        self._seq = 0
        self._lock = threading.Lock()

    def create_session(self, persona_id: str, locale: str) -> Session:
        _HANDLE.ensure()
        with self._lock:
            self._seq += 1
            sid = f"emu-{self._seq}"
        server, member = _make_server(persona_id or "uye")
        session = Session(sid, persona_id or "uye", _norm_locale(locale), server, member)
        self.sessions[sid] = session
        self._log(session, "session acildi", f"persona={session.persona_id} locale={session.locale}")
        return session

    def get_session(self, session_id: str) -> Session | None:
        return self.sessions.get(session_id)

    def act(self, session: Session, payload: dict) -> Session:
        _HANDLE.ensure()
        _set_session_locale(session)
        atype = payload.get("type")
        started = session.tick()

        async def _run():
            if atype == "message":
                return await _handle_message(session, str(payload.get("content") or ""),
                                             channel_id=payload.get("channel_id"))
            if atype == "button":
                return await _handle_button(session, str(payload.get("button_id") or ""))
            if atype == "select":
                return await _handle_select(session, str(payload.get("select_id") or ""),
                                            payload.get("values") or [])
            if atype == "modal_submit":
                return await _handle_modal(session, str(payload.get("modal_id") or ""),
                                            payload.get("values") or {})
            return f"bilinmeyen eylem turu: {atype}"

        summary = _HANDLE.run(_run())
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
