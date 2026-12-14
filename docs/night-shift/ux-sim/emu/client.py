"""UX emulator (EMU) ajan surucu istemcisi — stdlib urllib tabanli.

Sabit protokol (sunucu: stdlib http.server, 127.0.0.1:8799, JSON):

- POST /api/session  {"persona_id": "...", "locale": "tr|en|de|fr"}
      -> {"session_id": "...", "state": STATE}
- GET  /api/session/{id}/state -> STATE
- POST /api/session/{id}/act
     {"type":"message","content":"f.help"} |
     {"type":"message","content":"f.help","channel_id":"dm"} |
     {"type":"message","content":"f.ping","reply_to":"m3"} |
     {"type":"slash","command":"ping"} |
     {"type":"slash","content":"/pay alex 10"} |
     {"type":"slash","command":"pay","options":{"member":"alex","amount":10}} |
     {"type":"mention","content":"f.help"} |
     {"type":"edit","message_id":"m1","content":"f.ping"} |
     {"type":"button","button_id":"..."} |
      {"type":"select","select_id":"...","values":["..."]} |
      {"type":"modal_submit","modal_id":"...","values":{...}}
      -> {"ok": true, "state": STATE_FULL}
- GET  /api/session/{id}/transcript -> markdown metin

STATE: {"session_id", "guild": {"name", "channels":[{"id","name","topic",
"type","guild_id"}], "roles":[...]}, "bot": {"id","name","mention"},
"modals": {modal_id: {"title", "fields":[{"key","label","custom_id",
"index","placeholder"}]}}, "messages":[{"id","author":{"name","bot"},
"content","embeds":[...], "timestamp"}], "hint": "..." (opsiyonel)}

Akt tipleri (HE-2): ``slash`` hybrid komutu ``/`` formuyla calistirir
(STATE kullanici mesajinda ve transkriptte slash olarak gorunur);
``mention`` ``<@bot_id> f.help`` yazar — urun prefix'i yalniz ``f.``
oldugu icin bugun sessizlik gercek davranistir (state["bot"]["mention"]
bot mention'ini verir); ``edit`` mesaj duzenlemedir ve urunde oldugu
gibi komutu tekrar calistirmaz (no-op pini). Mesaj act'ine
``reply_to`` (STATE mesaj id'si) verilirse kullanici mesajinda
``reply_to`` meta'si tasinir. Bekleyen modal tanimlari
``state["modals"]`` icinde alan anahtarlariyla (key/custom_id/label/
index) gorunur; ``modal_submit`` values bu anahtarlarla eslesir.

Kanallar listesinin sonunda her zaman bir DM kanali bulunur:
{"id": "dm", "name": "DM — Kumiho", "type": "dm", "guild_id": null}.
DM'de uretilen mesajlar "channel_id": "dm" etiketi tasir; guild
mesajlarinda bu alan yoktur. ``act_message(..., channel_id="dm")``
DM baglaminda calistirir: ctx.guild=None olur ve gercek kontroller
(guild_only, cog_check) + gercek hata embed'leri gorunur — kusurlar
gizlenmez (FIX-EMU-A2 sonrasi: f.help DM'de spam'siz yardim merkezi,
f.daily DM'de tek "Sunucu Gerekli" embed'i).

Buton/select id'leri tur-kararli deterministiktir ("tur:next",
"modpanel:warn", "help:page:2"); ayni id ayni kontrolu temsil eder.

Kullanim (ajan dongusu): bkz. ayni dizindeki README.md.

Transport noktalari: testler canli sunucusuz calisabilsin diye
``EmuClient(transport=...)`` enjekte edilebilir; varsayilan transport
``urllib.request`` kullanir. Transport imzasi:
``transport(method, url, body_bytes_or_None, headers) -> (status, body_bytes)``
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

DEFAULT_BASE_URL = "http://127.0.0.1:8799"
DEFAULT_TIMEOUT = 10.0
SUPPORTED_LOCALES = ("tr", "en", "de", "fr")

# transport(method, url, body, headers) -> (status, body_bytes)
Transport = Callable[[str, str, Optional[bytes], dict], tuple]


class EmuError(RuntimeError):
    """Sunucu hata yaniti (HTTP hata kodu veya bozuk/hatali JSON)."""

    def __init__(self, message: str, *, status: Optional[int] = None, detail: Any = None):
        super().__init__(message)
        self.status = status
        self.detail = detail


def _urllib_transport(method: str, url: str, body: Optional[bytes], headers: dict,
                      timeout: float = DEFAULT_TIMEOUT) -> tuple:
    """Varsayilan transport: urllib.request. HTTP hatasi istisna yapilmaz;
    (status, body) olarak dondurulur ki istemci tek yerden hata uretsin."""
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (yerel emu sunucusu)
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except urllib.error.URLError as exc:
        raise EmuError(f"Emulator sunucusuna ulasilamadi ({url}): {exc.reason}") from exc


@dataclass
class EmuSession:
    """create_session() donusu: kimlik + son bilinen durum."""

    session_id: str
    state: dict = field(default_factory=dict)
    client: Optional["EmuClient"] = field(default=None, repr=False)

    def __str__(self) -> str:  # ajan loglarinda oturumu tek satirda gormek icin
        return self.session_id


def _session_id_of(session: Any) -> str:
    """session argumani: str id | EmuSession | {"session_id": ...} | obj(attr)."""
    if isinstance(session, str):
        if not session:
            raise ValueError("session_id bos olamaz")
        return session
    if isinstance(session, EmuSession):
        return session.session_id
    if isinstance(session, dict):
        sid = session.get("session_id")
        if sid:
            return str(sid)
        raise ValueError("session dict'inde 'session_id' yok")
    sid = getattr(session, "session_id", None)
    if sid:
        return str(sid)
    raise ValueError(f"session_id cozulemedi: {type(session).__name__}")


class EmuClient:
    """EMU sunucusuna tek istemci. base_url / timeout / transport enjekte edilebilir."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = DEFAULT_TIMEOUT,
                 transport: Optional[Transport] = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._transport = transport

    # -- dusuk seviye ---------------------------------------------------
    def _call(self, method: str, path: str, payload: Optional[dict] = None) -> tuple:
        body = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        url = self.base_url + path
        if self._transport is not None:
            status, raw = self._transport(method, url, body, dict(headers))
        else:
            status, raw = _urllib_transport(method, url, body, headers, timeout=self.timeout)
        return status, raw or b""

    @staticmethod
    def _decode(status: int, raw: bytes, *, method: str, path: str) -> Any:
        text = raw.decode("utf-8", errors="replace")
        if not (200 <= status < 300):
            detail: Any = text.strip()
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = None
            if isinstance(parsed, dict):
                detail = parsed.get("detail", parsed.get("error", detail))
            raise EmuError(f"{method} {path} -> HTTP {status}: {detail}",
                           status=status, detail=detail)
        try:
            return json.loads(text)
        except ValueError as exc:
            raise EmuError(f"{method} {path} -> HTTP {status} ama JSON degil: {text[:120]!r}",
                           status=status, detail=text) from exc

    def _json(self, method: str, path: str, payload: Optional[dict] = None) -> Any:
        status, raw = self._call(method, path, payload)
        return self._decode(status, raw, method=method, path=path)

    @staticmethod
    def _session_path(session: Any, suffix: str) -> str:
        sid = urllib.parse.quote(_session_id_of(session), safe="")
        return f"/api/session/{sid}/{suffix}"

    def _remember(self, session: Any, state: Any) -> None:
        if isinstance(session, EmuSession) and isinstance(state, dict):
            session.state = state

    # -- sozlesme --------------------------------------------------------
    def create_session(self, persona_id: str, locale: str = "tr", *,
                       moderator_grant=None, automod_grant=None,
                       giveaway_grant=None, suggest_channel=None,
                       hidden_channel=None, forum_channel=None,
                       actor_role=None) -> EmuSession:
        """POST /api/session -> EmuSession(session_id, state).

        EMU-R8-P5: the opt-in seed flags mirror the engine's
        ``create_session`` kwargs. A flag left as ``None`` is omitted
        from the body (legacy shape, engine defaults apply); a flag
        passed explicitly is forwarded as a bool.

        EMU-HB2: ``actor_role`` (kurucu/moderator/uye/uye2/yonetici/
        etkinlik) selects the acting member; an unknown role is
        refused by the server (EmuError), never silently fallen back.
        """
        if locale not in SUPPORTED_LOCALES:
            raise ValueError(
                f"locale {locale!r} desteklenmiyor; beklenen: {'|'.join(SUPPORTED_LOCALES)}")
        if not persona_id:
            raise ValueError("persona_id bos olamaz")
        body: dict = {"persona_id": persona_id, "locale": locale}
        for _key, _val in (
                ("moderator_grant", moderator_grant),
                ("automod_grant", automod_grant),
                ("giveaway_grant", giveaway_grant),
                ("suggest_channel", suggest_channel),
                ("hidden_channel", hidden_channel),
                ("forum_channel", forum_channel),
                ("actor_role", actor_role)):
            if _val is not None:
                body[_key] = _val if _key == "actor_role" else bool(_val)
        data = self._json("POST", "/api/session", body)
        if not isinstance(data, dict) or not data.get("session_id"):
            raise EmuError(f"create_session yaniti gecersiz: {data!r}")
        state = data.get("state") or {}
        session = EmuSession(session_id=str(data["session_id"]),
                             state=state if isinstance(state, dict) else {},
                             client=self)
        return session

    def state(self, session: Any) -> dict:
        """GET /api/session/{id}/state -> STATE (dict)."""
        result = self._json("GET", self._session_path(session, "state"))
        self._remember(session, result)
        return result

    # state() adi modul duzeyinde de ayni; sinif ici kisayol:
    get_state = state

    def _act(self, session: Any, payload: dict) -> dict:
        """POST /api/session/{id}/act -> STATE_FULL (zarf acilir)."""
        data = self._json("POST", self._session_path(session, "act"), payload)
        if not isinstance(data, dict) or "state" not in data:
            raise EmuError(f"act yaniti gecersiz (state yok): {data!r}")
        if data.get("ok") is False:
            raise EmuError(f"act reddedildi: {data!r}")
        state = data["state"]
        self._remember(session, state)
        return state

    def act_message(self, session: Any, text: str, channel_id: Optional[str] = None,
                    reply_to: Optional[str] = None) -> dict:
        """Kullanicinin kanal(lar)a mesaj yazmasi: {"type":"message","content":text}.

        ``channel_id="dm"`` DM baglaminda calistirir (ctx guild=None);
        verilmezse varsayilan guild kanali (payload'a alan eklenmez).
        ``reply_to`` (STATE mesaj id'si) reply meta'sini tasir.
        """
        payload: dict = {"type": "message", "content": text}
        if channel_id is not None:
            payload["channel_id"] = channel_id
        if reply_to is not None:
            payload["reply_to"] = reply_to
        return self._act(session, payload)

    def act_slash(self, session: Any, command: str, options: Optional[dict] = None) -> dict:
        """Slash interaction: {"type":"slash","command":...,"options":{...}}.

        ``command`` "/pay alex 10" formunda da verilebilir; options
        degerleri arguman olarak eklenir.
        """
        payload: dict = {"type": "slash", "command": command}
        if options:
            payload["options"] = dict(options)
        return self._act(session, payload)

    def act_mention(self, session: Any, text: str) -> dict:
        """Bot mention ile mesaj: {"type":"mention","content":...}.

        STATE'teki bot mention'i (<@id>) otomatik on eklenir; metin
        zaten mention ile basliyorsa oldugu gibi gider.
        """
        return self._act(session, {"type": "mention", "content": text})

    def act_edit(self, session: Any, content: str, message_id: Optional[str] = None) -> dict:
        """Mesaj duzenleme: {"type":"edit","content":...} (urun=no-op pini:
        edit komutu tekrar calistirmaz). message_id verilirse o kullanici
        mesajinin icerigi guncellenir."""
        payload: dict = {"type": "edit", "content": content}
        if message_id is not None:
            payload["message_id"] = message_id
        return self._act(session, payload)

    def act_button(self, session: Any, button_id: str) -> dict:
        """Butona tiklama: {"type":"button","button_id":...}."""
        return self._act(session, {"type": "button", "button_id": button_id})

    def act_select(self, session: Any, select_id: str, values) -> dict:
        """Select secimi: {"type":"select","select_id":...,"values":[...]}."""
        return self._act(session, {"type": "select", "select_id": select_id,
                                    "values": list(values)})

    def act_modal(self, session: Any, modal_id: str, values: dict) -> dict:
        """Modal gonderimi: {"type":"modal_submit","modal_id":...,"values":{...}}."""
        return self._act(session, {"type": "modal_submit", "modal_id": modal_id,
                                    "values": dict(values)})

    def act_voice_join(self, session: Any, channel_id=None) -> dict:
        """Voice join: {"type":"voice_join","channel_id":...} (EMU-HB2).

        Drives the real on_voice_state_update path (voice-role grants,
        private-voice room creation). ``channel_id`` omitted joins the
        default fixture channel.
        """
        payload: dict = {"type": "voice_join"}
        if channel_id is not None:
            payload["channel_id"] = channel_id
        return self._act(session, payload)

    def act_voice_leave(self, session: Any, channel_id=None) -> dict:
        """Voice leave: {"type":"voice_leave","channel_id":...} (EMU-HB2)."""
        payload: dict = {"type": "voice_leave"}
        if channel_id is not None:
            payload["channel_id"] = channel_id
        return self._act(session, payload)

    def act_delete(self, session: Any, message_id: str) -> dict:
        """Mesaj silme: {"type":"delete","message_id":...} (EMU-HB2).

        The member deletes their own STATE message; the real
        on_message_delete listeners fire.
        """
        return self._act(session, {"type": "delete",
                                    "message_id": message_id})

    # sozlesme disi ama okunabilir alias
    act_modal_submit = act_modal

    def transcript(self, session: Any) -> str:
        """GET /api/session/{id}/transcript -> markdown metin (tur tur kayit)."""
        status, raw = self._call("GET", self._session_path(session, "transcript"))
        text = raw.decode("utf-8", errors="replace")
        if not (200 <= status < 300):
            raise EmuError(f"GET transcript -> HTTP {status}: {text.strip()[:200]}",
                           status=status, detail=text.strip())
        return text


# ---------------------------------------------------------------------------
# Modul-duzeyi kolaylik: ayni imzalar, varsayilan istemciye baglanir.
# Ozellestirme: EmuClient(base_url=...) yaratip `client=` ile verin,
# ya da session'in kendi client'ini kullanmasini saglayin (create_session
# dondurusu bunu yapar).
# ---------------------------------------------------------------------------

_default_client: Optional[EmuClient] = None


def _resolve_client(session: Any = None, client: Optional[EmuClient] = None) -> EmuClient:
    if client is not None:
        return client
    if isinstance(session, EmuSession) and session.client is not None:
        return session.client
    global _default_client
    if _default_client is None:
        _default_client = EmuClient()
    return _default_client


def create_session(persona_id: str, locale: str = "tr", *,
                   client: Optional[EmuClient] = None,
                   base_url: str = DEFAULT_BASE_URL,
                   moderator_grant=None, automod_grant=None,
                   giveaway_grant=None, suggest_channel=None,
                   hidden_channel=None, forum_channel=None,
                   actor_role=None) -> EmuSession:
    resolved = client
    if resolved is None and base_url != DEFAULT_BASE_URL:
        resolved = EmuClient(base_url)
    return _resolve_client(client=resolved).create_session(
        persona_id, locale,
        moderator_grant=moderator_grant, automod_grant=automod_grant,
        giveaway_grant=giveaway_grant, suggest_channel=suggest_channel,
        hidden_channel=hidden_channel, forum_channel=forum_channel,
        actor_role=actor_role)


def state(session: Any, *, client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).state(session)


def act_message(session: Any, text: str, channel_id: Optional[str] = None,
                reply_to: Optional[str] = None, *,
                client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_message(
        session, text, channel_id=channel_id, reply_to=reply_to)


def act_slash(session: Any, command: str, options: Optional[dict] = None, *,
              client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_slash(session, command, options)


def act_mention(session: Any, text: str, *,
                client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_mention(session, text)


def act_edit(session: Any, content: str, message_id: Optional[str] = None, *,
             client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_edit(session, content, message_id)


def act_button(session: Any, button_id: str, *, client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_button(session, button_id)


def act_select(session: Any, select_id: str, values, *,
               client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_select(session, select_id, values)


def act_modal(session: Any, modal_id: str, values: dict, *,
              client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_modal(session, modal_id, values)


def act_voice_join(session: Any, channel_id=None, *,
                   client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_voice_join(session, channel_id)


def act_voice_leave(session: Any, channel_id=None, *,
                    client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_voice_leave(session, channel_id)


def act_delete(session: Any, message_id: str, *,
               client: Optional[EmuClient] = None) -> dict:
    return _resolve_client(session, client).act_delete(session, message_id)


def transcript(session: Any, *, client: Optional[EmuClient] = None) -> str:
    return _resolve_client(session, client).transcript(session)


# ---------------------------------------------------------------------------
# Insan (ajan) okunabilir ozet
# ---------------------------------------------------------------------------

def _fmt_button(btn: dict) -> str:
    label = btn.get("label") or ""
    disabled = " [disabled]" if btn.get("disabled") else ""
    style = f" style={btn['style']}" if btn.get("style") else ""
    return f'buton id="{btn.get("id", "")}" etiket="{label}"{style}{disabled}'


def _fmt_select(sel: dict) -> str:
    options = sel.get("options") or []

    def _opt(o):
        extra = ""
        if o.get("description"):
            extra += f" ({o['description']})"
        if o.get("emoji"):
            extra += f" [{o['emoji']}]"
        return f'{o.get("label", "")}={o.get("value", "")}{extra}'

    opts = ", ".join(_opt(o) for o in options if isinstance(o, dict))
    placeholder = sel.get("placeholder") or ""
    head = f'select id="{sel.get("id", "")}"'
    if placeholder:
        head += f' placeholder="{placeholder}"'
    return f"{head} secenekler: [{opts}]" if opts else head


def _fmt_embed(embed: dict, lines: list) -> None:
    title = embed.get("title") or ""
    if title:
        lines.append(f'  Embed baslik: "{title}"')
    desc = (embed.get("description") or "").strip()
    if desc:
        lines.append(f"  Embed aciklama: {desc}")
    for fld in embed.get("fields") or []:
        if isinstance(fld, dict) and (fld.get("name") or fld.get("value")):
            lines.append(f"  Alan: {fld.get('name', '')} = {fld.get('value', '')}")
    if embed.get("footer"):
        lines.append(f"  Embed altbilgi: {embed['footer']}")
    for btn in embed.get("buttons") or []:
        if isinstance(btn, dict):
            lines.append("  - " + _fmt_button(btn))
    for sel in embed.get("selects") or []:
        if isinstance(sel, dict):
            lines.append("  - " + _fmt_select(sel))


def format_state_human(state: Optional[dict]) -> str:
    """STATE dict'ini ajanin okuyacagi kompakt metne cevirir (saf fonksiyon).

    Eksik/None alanlara toleranslidir: sunucu STATE'in opsiyonel
    alanlarini bos birakirsa ozet yine anlamli cikar. Mesajda
    ``channel_name``/``channel_id`` varsa kanala gore gruplanir; yoksa
    tek "Mesajlar" grubu altinda listelenir.
    """
    state = state or {}
    lines: list = []

    guild = state.get("guild") or {}
    if guild.get("name"):
        lines.append(f"Sunucu: {guild['name']}")
    bot = state.get("bot") or {}
    if bot.get("mention"):
        lines.append(f"Bot: {bot.get('name', '')} (id={bot.get('id', '')}, "
                     f"mention={bot['mention']})")
    channels = guild.get("channels") or []
    if channels:
        lines.append("Kanallar:")
        for ch in channels:
            if not isinstance(ch, dict):
                continue
            topic = f" — {ch['topic']}" if ch.get("topic") else ""
            prefix = "" if ch.get("type") == "dm" else "#"
            lines.append(f"  {prefix}{ch.get('name', '')} (id={ch.get('id', '')}){topic}")
    roles = guild.get("roles") or []
    role_names = [r.get("name") if isinstance(r, dict) else str(r) for r in roles]
    role_names = [r for r in role_names if r]
    if role_names:
        lines.append("Roller: " + ", ".join(role_names))
    if state.get("hint"):
        lines.append(f"Not: {state['hint']}")

    messages = [m for m in (state.get("messages") or []) if isinstance(m, dict)]

    # kanal grubu: channel_name > channel_id > (tek grup)
    groups: list = []          # [(baslik, [msg...])]
    index: dict = {}
    for msg in messages:
        key = msg.get("channel_name") or msg.get("channel_id") or ""
        if key not in index:
            index[key] = len(groups)
            groups.append((key, []))
        groups[index[key]][1].append(msg)

    for key, group in groups:
        lines.append(f"Kanal: #{key}" if key else "Mesajlar:")
        for msg in group:
            author = msg.get("author") or {}
            name = author.get("name", "?") if isinstance(author, dict) else str(author)
            bot = " (bot)" if isinstance(author, dict) and author.get("bot") else ""
            ts = f"[{msg['timestamp']}] " if msg.get("timestamp") else ""
            content = (msg.get("content") or "").strip()
            lines.append(f"{ts}{name}{bot}: {content}" if content else f"{ts}{name}{bot}:")
            for embed in msg.get("embeds") or []:
                if isinstance(embed, dict):
                    _fmt_embed(embed, lines)
            # embed disi buton/select tasayan sunucular icin de tolerans
            for btn in msg.get("buttons") or []:
                if isinstance(btn, dict):
                    lines.append("  - " + _fmt_button(btn))
            for sel in msg.get("selects") or []:
                if isinstance(sel, dict):
                    lines.append("  - " + _fmt_select(sel))

    if not messages:
        lines.append("Mesaj yok.")
    return "\n".join(lines)


def print_state_human(state: Optional[dict], *, file=None) -> str:
    """format_state_human(state) metnini yazar ve ayni metni dondurur."""
    text = format_state_human(state)
    print(text, file=file or sys.stdout)
    return text


__all__ = [
    "DEFAULT_BASE_URL", "SUPPORTED_LOCALES", "EmuClient", "EmuError",
    "EmuSession", "create_session", "state", "act_message", "act_button",
    "act_select", "act_modal", "act_voice_join", "act_voice_leave",
    "act_delete", "act_slash", "act_mention", "act_edit",
    "transcript", "format_state_human",
    "print_state_human",
]
