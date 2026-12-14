"""EMU client tests (EMU-PROTOCOL): contract with a mock transport + human format.

Scope (docs/night-shift/ux-sim/emu/client.py):
- POST /api/session (persona_id/locale body, session_id+state envelope)
- GET  /api/session/{id}/state
- POST /api/session/{id}/act: message/button/select/modal_submit bodies,
  the {"ok","state"} envelope is unwrapped and EmuSession.state is updated
- GET  /api/session/{id}/transcript -> markdown text
- Errors: HTTP 4xx/5xx -> EmuError(status, detail); broken JSON -> EmuError;
  an ok=false act response -> EmuError; an invalid locale -> ValueError without a request
- session argument: EmuSession | str | {"session_id": ...}; id URL-quoting
- format_state_human / print_state_human: channel/roles/hint, bot marker,
  embed title+fields+footer, button id+label+disabled, select
  id+placeholder+options, tolerance for missing fields, channel grouping
- The default transport's urllib path (urlopen monkeypatch, no network)

No connection is made to a live server.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
_CLIENT_PATH = _REPO_ROOT / "docs" / "night-shift" / "ux-sim" / "emu" / "client.py"

_spec = importlib.util.spec_from_file_location("emu_client", _CLIENT_PATH)
emu = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("emu_client", emu)
_spec.loader.exec_module(emu)

EmuClient = emu.EmuClient
EmuError = emu.EmuError


def _sample_state(session_id="s1", **over):
    state = {
        "session_id": session_id,
        "guild": {
            "name": "Örnek Sunucu",
            "channels": [
                {"id": "1001", "name": "genel", "topic": "Herkese açık"},
                {"id": "1002", "name": "yardim", "topic": ""},
            ],
            "roles": [{"id": "r1", "name": "Kurucu"}, {"id": "r2", "name": "Üye"}],
        },
        "messages": [
            {
                "id": "m1",
                "author": {"name": "alice", "bot": False},
                "content": "f.help",
                "embeds": [],
                "timestamp": "2026-12-13 12:00",
            },
            {
                "id": "m2",
                "author": {"name": "Kumiho", "bot": True},
                "content": "",
                "embeds": [{
                    "title": "Yardım",
                    "description": "Komutlar",
                    "fields": [{"name": "Kategori", "value": "Genel"}],
                    "footer": "sayfa 1/2",
                    "buttons": [
                        {"id": "help:page:1", "label": "Komutlar",
                         "style": "primary", "disabled": False},
                        {"id": "help:page:2", "label": "Sonraki",
                         "style": "primary", "disabled": True},
                    ],
                    "selects": [{
                        "id": "lang:pick", "placeholder": "Dil seç",
                        "options": [{"label": "Türkçe", "value": "tr"},
                                    {"label": "English", "value": "en"}],
                    }],
                }],
                "timestamp": "2026-12-13 12:01",
            },
        ],
        "hint": "Sayfa değiştirmek için buton kullan.",
    }
    state.update(over)
    return state


def _json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


class FakeTransport:
    """Mock that imitates the contract: (method, path) -> handler; records requests."""

    def __init__(self):
        self.calls = []  # [(method, url, body_bytes|None, headers)]
        self.routes = {}

    def add(self, method, path, status, body):
        self.routes[(method, path)] = (status, body)
        return self

    def __call__(self, method, url, body, headers):
        self.calls.append((method, url, body, headers))
        path = url[len("http://emu.test"):] if url.startswith("http://emu.test") else url
        if (method, path) in self.routes:
            status, obj = self.routes[(method, path)]
            return status, obj if isinstance(obj, bytes) else _json_bytes(obj)
        return 404, _json_bytes({"detail": "not found"})

    def last_body(self):
        _m, _u, body, _h = self.calls[-1]
        return json.loads(body.decode("utf-8")) if body else None


def _client_with_session(state=None):
    """Client that successfully mocks create_session and returns an EmuSession."""
    fake = FakeTransport()
    initial = state if state is not None else _sample_state()
    fake.add("POST", "/api/session", 200,
             {"session_id": initial["session_id"], "state": initial})
    client = EmuClient(base_url="http://emu.test", transport=fake)
    session = client.create_session("p1", "tr")
    return client, fake, session, initial


class TestCreateSession(unittest.TestCase):
    def test_posts_persona_and_locale_and_returns_session(self):
        _client, fake, session, initial = _client_with_session()
        method, url, _body, headers = fake.calls[0]
        self.assertEqual(method, "POST")
        self.assertTrue(url.endswith("/api/session"))
        self.assertEqual(fake.last_body(), {"persona_id": "p1", "locale": "tr"})
        self.assertIn("application/json", headers["Content-Type"])
        self.assertEqual(session.session_id, initial["session_id"])
        self.assertEqual(session.state, initial)

    def test_default_locale_is_tr(self):
        fake = FakeTransport().add(
            "POST", "/api/session", 200,
            {"session_id": "x", "state": _sample_state("x")})
        EmuClient("http://emu.test", transport=fake).create_session("p2")
        self.assertEqual(fake.last_body()["locale"], "tr")

    def test_seed_flags_forwarded_only_when_given(self):
        # EMU-R8-P5: the opt-in session seeds (giveaway_grant /
        # suggest_channel and friends) must survive the HTTP client;
        # omitted flags keep the legacy exact body shape.
        fake = FakeTransport().add(
            "POST", "/api/session", 200,
            {"session_id": "x", "state": _sample_state("x")})
        EmuClient("http://emu.test", transport=fake).create_session(
            "p5", "tr", giveaway_grant=True, suggest_channel=True)
        self.assertEqual(fake.last_body(), {
            "persona_id": "p5", "locale": "tr",
            "giveaway_grant": True, "suggest_channel": True})

    def test_invalid_locale_raises_without_request(self):
        fake = FakeTransport()
        client = EmuClient("http://emu.test", transport=fake)
        with self.assertRaises(ValueError):
            client.create_session("p1", "xx")
        self.assertEqual(fake.calls, [])

    def test_missing_session_id_in_response_is_error(self):
        fake = FakeTransport().add("POST", "/api/session", 200, {"state": {}})
        with self.assertRaises(EmuError):
            EmuClient("http://emu.test", transport=fake).create_session("p1")

    def test_http_error_carries_status_and_detail(self):
        fake = FakeTransport().add("POST", "/api/session", 400,
                                   {"detail": "unknown_persona"})
        with self.assertRaises(EmuError) as ctx:
            EmuClient("http://emu.test", transport=fake).create_session("yok")
        self.assertEqual(ctx.exception.status, 400)
        self.assertEqual(ctx.exception.detail, "unknown_persona")


class TestStateAndActs(unittest.TestCase):
    def test_state_gets_and_remembers(self):
        client, fake, session, initial = _client_with_session()
        fresh = _sample_state(session_id="s1", hint="taze")
        fake.add("GET", "/api/session/s1/state", 200, fresh)
        got = client.state(session)
        self.assertEqual(got, fresh)
        self.assertEqual(session.state, fresh)
        method = fake.calls[-1][0]
        self.assertEqual(method, "GET")

    def test_act_message_body_and_unwrap(self):
        client, fake, session, _ = _client_with_session()
        after = _sample_state(session_id="s1", hint="sonra")
        fake.add("POST", "/api/session/s1/act", 200, {"ok": True, "state": after})
        got = emu.act_message(session, "f.help")  # via session.client
        self.assertEqual(fake.last_body(), {"type": "message", "content": "f.help"})
        self.assertEqual(got, after)
        self.assertEqual(session.state, after)

    def test_act_button_body(self):
        client, fake, session, _ = _client_with_session()
        fake.add("POST", "/api/session/s1/act", 200,
                 {"ok": True, "state": _sample_state(session_id="s1")})
        client.act_button(session, "help:page:2")
        self.assertEqual(fake.last_body(),
                         {"type": "button", "button_id": "help:page:2"})

    def test_act_select_body(self):
        client, fake, session, _ = _client_with_session()
        fake.add("POST", "/api/session/s1/act", 200,
                 {"ok": True, "state": _sample_state(session_id="s1")})
        emu.act_select(session, "lang:pick", ["de"])
        self.assertEqual(fake.last_body(),
                         {"type": "select", "select_id": "lang:pick", "values": ["de"]})

    def test_act_modal_body(self):
        client, fake, session, _ = _client_with_session()
        fake.add("POST", "/api/session/s1/act", 200,
                 {"ok": True, "state": _sample_state(session_id="s1")})
        client.act_modal(session, "mod:warn", {"reason": "spam"})
        self.assertEqual(fake.last_body(),
                         {"type": "modal_submit", "modal_id": "mod:warn",
                          "values": {"reason": "spam"}})

    def test_act_ok_false_is_error(self):
        client, fake, session, _ = _client_with_session()
        fake.add("POST", "/api/session/s1/act", 200,
                 {"ok": False, "state": {}})
        with self.assertRaises(EmuError):
            client.act_button(session, "yok:id")

    def test_act_missing_state_is_error(self):
        client, fake, session, _ = _client_with_session()
        fake.add("POST", "/api/session/s1/act", 200, {"ok": True})
        with self.assertRaises(EmuError):
            client.act_message(session, "f.help")

    def test_act_unknown_session_404(self):
        fake = FakeTransport()
        client = EmuClient("http://emu.test", transport=fake)
        with self.assertRaises(EmuError) as ctx:
            client.act_message("olmayan", "f.help")
        self.assertEqual(ctx.exception.status, 404)


class TestTranscript(unittest.TestCase):
    def test_transcript_returns_markdown_text(self):
        client, fake, session, _ = _client_with_session()
        fake.add("GET", "/api/session/s1/transcript", 200,
                 "# Tur 1\n- mesaj: f.help\n".encode("utf-8"))
        text = emu.transcript(session)
        self.assertEqual(text, "# Tur 1\n- mesaj: f.help\n")
        self.assertEqual(fake.calls[-1][0], "GET")

    def test_transcript_http_error(self):
        client, fake, session, _ = _client_with_session()
        with self.assertRaises(EmuError) as ctx:
            client.transcript(session)
        self.assertEqual(ctx.exception.status, 404)


class TestSessionArgForms(unittest.TestCase):
    def test_string_and_dict_session_accepted(self):
        fake = FakeTransport()
        fake.add("GET", "/api/session/s9/state", 200, _sample_state("s9"))
        client = EmuClient("http://emu.test", transport=fake)
        self.assertEqual(client.state("s9")["session_id"], "s9")
        self.assertEqual(client.state({"session_id": "s9"})["session_id"], "s9")

    def test_session_id_url_quoted(self):
        fake = FakeTransport()
        fake.add("GET", "/api/session/a%20b%2Fc/state", 200, _sample_state("a b/c"))
        client = EmuClient("http://emu.test", transport=fake)
        client.state("a b/c")
        self.assertIn("a%20b%2Fc", fake.calls[-1][1])

    def test_bad_session_raises_value_error(self):
        client = EmuClient("http://emu.test", transport=FakeTransport())
        with self.assertRaises(ValueError):
            client.state({})
        with self.assertRaises(ValueError):
            client.state("")


class TestErrorsAndTransport(unittest.TestCase):
    def test_non_json_success_body_is_error(self):
        fake = FakeTransport().add("GET", "/api/session/s1/state", 200, b"<html>no</html>")
        client = EmuClient("http://emu.test", transport=fake)
        with self.assertRaises(EmuError) as ctx:
            client.state("s1")
        self.assertEqual(ctx.exception.status, 200)

    def test_default_transport_uses_urllib(self):
        captured = {}

        class _Resp:
            status = 200

            def read(self):
                return _json_bytes(_sample_state("s1"))

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["data"] = req.data
            captured["timeout"] = timeout
            return _Resp()

        client = EmuClient("http://127.0.0.1:8799", timeout=3)
        with patch.object(emu.urllib.request, "urlopen", fake_urlopen):
            got = client.state("s1")
        self.assertEqual(got["session_id"], "s1")
        self.assertEqual(captured["method"], "GET")
        self.assertEqual(captured["url"], "http://127.0.0.1:8799/api/session/s1/state")
        self.assertEqual(captured["timeout"], 3)


class TestHumanFormat(unittest.TestCase):
    def test_full_state(self):
        text = emu.format_state_human(_sample_state())
        self.assertIn("Sunucu: Örnek Sunucu", text)
        self.assertIn("#genel (id=1001) — Herkese açık", text)
        self.assertIn("Roller: Kurucu, Üye", text)
        self.assertIn("Not: Sayfa değiştirmek için buton kullan.", text)
        self.assertIn("alice: f.help", text)
        self.assertNotIn("alice (bot)", text)
        self.assertIn("Kumiho (bot):", text)
        self.assertIn('Embed baslik: "Yardım"', text)
        self.assertIn("Embed aciklama: Komutlar", text)
        self.assertIn("Alan: Kategori = Genel", text)
        self.assertIn("Embed altbilgi: sayfa 1/2", text)
        self.assertIn('buton id="help:page:1" etiket="Komutlar"', text)
        self.assertIn('buton id="help:page:2" etiket="Sonraki"', text)
        self.assertIn("[disabled]", text)
        self.assertIn('select id="lang:pick"', text)
        self.assertIn('placeholder="Dil seç"', text)
        self.assertIn("Türkçe=tr", text)
        self.assertIn("English=en", text)
        self.assertIn("[2026-12-13 12:01]", text)

    def test_print_state_human_writes_and_returns(self):
        buf = io.StringIO()
        returned = emu.print_state_human(_sample_state(), file=buf)
        self.assertEqual(buf.getvalue().strip(), returned.strip())
        self.assertIn("Sunucu:", returned)

    def test_empty_and_partial_state_tolerated(self):
        self.assertIn("Mesaj yok.", emu.format_state_human(None))
        self.assertIn("Mesaj yok.", emu.format_state_human({}))
        partial = {"guild": {"name": "X"}, "messages": [{"author": {"name": "a"}}]}
        text = emu.format_state_human(partial)
        self.assertIn("Sunucu: X", text)
        self.assertIn("a:", text)

    def test_channel_grouping_when_channel_name_present(self):
        state = _sample_state()
        state["messages"] = [
            {"id": "1", "author": {"name": "Kumiho", "bot": True},
             "content": "selam #genel", "embeds": [], "channel_name": "genel"},
            {"id": "2", "author": {"name": "Kumiho", "bot": True},
             "content": "selam #yardim", "embeds": [], "channel_name": "yardim"},
            {"id": "3", "author": {"name": "bob", "bot": False},
             "content": "kanalsiz", "embeds": []},
        ]
        text = emu.format_state_human(state)
        self.assertIn("Kanal: #genel", text)
        self.assertIn("Kanal: #yardim", text)
        self.assertIn("Mesajlar:", text)
        self.assertLess(text.index("Kanal: #genel"), text.index("selam #genel"))
        self.assertLess(text.index("selam #genel"), text.index("Kanal: #yardim"))

    def test_module_level_functions_with_explicit_client(self):
        fake = FakeTransport()
        fake.add("POST", "/api/session", 200,
                 {"session_id": "s7", "state": _sample_state("s7")})
        client = EmuClient("http://emu.test", transport=fake)
        session = emu.create_session("p9", "de", client=client)
        self.assertEqual(session.session_id, "s7")
        self.assertEqual(fake.last_body(), {"persona_id": "p9", "locale": "de"})
        fake.add("GET", "/api/session/s7/state", 200, _sample_state("s7"))
        self.assertEqual(emu.state("s7", client=client)["session_id"], "s7")

    def test_hb2_actor_role_forwarded_and_voice_delete_helpers(self):
        # EMU-HB2: actor_role must reach the server (never silently
        # dropped client-side) and voice/delete acts need client helpers.
        fake = FakeTransport()
        fake.add("POST", "/api/session", 200,
                 {"session_id": "s8", "state": _sample_state("s8")})
        client = EmuClient("http://emu.test", transport=fake)
        session = client.create_session("p1", "tr", actor_role="moderator")
        self.assertEqual(fake.last_body().get("actor_role"), "moderator")
        fake.add("POST", "/api/session/s8/act", 200,
                 {"ok": True, "state": _sample_state("s8")})
        client.act_voice_join(session, "2001")
        self.assertEqual(fake.last_body(),
                         {"type": "voice_join", "channel_id": "2001"})
        client.act_delete(session, "m3")
        self.assertEqual(fake.last_body(),
                         {"type": "delete", "message_id": "m3"})


if __name__ == "__main__":
    unittest.main()
