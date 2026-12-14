"""Stdlib HTTP server for the UX emulator (127.0.0.1:8799).

Contract:
  POST /api/session            {"persona_id","locale"} -> {"session_id","state"}
  GET  /api/session/{id}/state -> STATE
  POST /api/session/{id}/act   {"type": ...} -> {"ok": true, "state": STATE}
  GET  /api/session/{id}/transcript -> markdown
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

EMU_DIR = os.path.dirname(os.path.abspath(__file__))
if EMU_DIR not in sys.path:
    sys.path.insert(0, EMU_DIR)

from engine import EMULATOR  # noqa: E402


class EmuHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):  # sessiz
        pass

    # -- helpers -----------------------------------------------------------
    def _send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, code, text):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/markdown; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, code, text):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _session_id(self, parts):
        # parts: ["api", "session", "{id}", ...]
        return parts[2] if len(parts) > 2 else None

    # -- routes ------------------------------------------------------------
    def do_GET(self):
        parts = [p for p in self.path.split("/") if p]
        if parts == []:
            index = os.path.join(EMU_DIR, "index.html")
            if os.path.isfile(index):
                with open(index, encoding="utf-8") as fh:
                    return self._send_html(200, fh.read())
            return self._send_json(404, {"ok": False, "error": "index_missing"})
        if parts[:2] == ["api", "session"] and len(parts) == 4:
            sid, tail = parts[2], parts[3]
            session = EMULATOR.get_session(sid)
            if session is None:
                return self._send_json(404, {"ok": False, "error": "session_not_found"})
            if tail == "state":
                return self._send_json(200, session.state())
            if tail == "transcript":
                return self._send_text(200, EMULATOR.transcript(session))
        if parts == ["health"]:
            return self._send_json(200, {"ok": True})
        return self._send_json(404, {"ok": False, "error": "not_found"})

    def do_POST(self):
        parts = [p for p in self.path.split("/") if p]
        if parts == ["api", "session"]:
            body = self._read_json()
            # FIX-R6-HB (H6): each session owns its own FakeDB (the
            # engine swaps it onto the shared bot per act), so a
            # second concurrent session is accepted and stays
            # isolated instead of wiping the first — no refusal here.
            # EMU-R8-P5: forward the opt-in seed flags when the body
            # carries them (engine defaults otherwise — every seed
            # flag defaults off since FIX-R8-H1, moderator_grant
            # included), so HTTP persona sessions can request e.g.
            # giveaway_grant+suggest_channel or moderator_grant in
            # one go.
            # EMU-HB2: actor_role is forwarded when present; an
            # unknown role is refused with 400 + reason (the engine
            # raises ValueError) — never silently fallen back.
            _actor_role = body.get("actor_role")
            try:
                session = EMULATOR.create_session(
                    body.get("persona_id") or "uye", body.get("locale") or "tr",
                    moderator_grant=bool(body.get("moderator_grant", False)),
                    automod_grant=bool(body.get("automod_grant", False)),
                    giveaway_grant=bool(body.get("giveaway_grant", False)),
                    suggest_channel=bool(body.get("suggest_channel", False)),
                    hidden_channel=bool(body.get("hidden_channel", False)),
                    forum_channel=bool(body.get("forum_channel", False)),
                    actor_role=_actor_role)
            except ValueError as exc:
                return self._send_json(400, {
                    "ok": False, "error": "invalid_actor_role",
                    "reason": str(exc)})
            return self._send_json(200, {
                "session_id": session.session_id,
                "state": session.state(),
            })
        if parts[:2] == ["api", "session"] and len(parts) == 4 and parts[3] == "act":
            session = EMULATOR.get_session(parts[2])
            if session is None:
                return self._send_json(404, {"ok": False, "error": "session_not_found"})
            body = self._read_json()
            try:
                EMULATOR.act(session, body)
            except Exception as exc:  # callback hatasi oturumu dusurmez
                EMULATOR._log(session, "act hatasi", repr(exc))
                # EMU-HB2: a crashed act refuses loudly instead of
                # reporting ok:true (P3 friction 5).
                return self._send_json(200, {
                    "ok": False, "reason": f"act failed: {exc!r}",
                    "state": session.state()})
            # EMU-HB2: refused acts (unknown type, unknown target, ...)
            # answer ok:false + reason from the engine's _last_act.
            last = getattr(session, "_last_act", None) or {}
            if last.get("ok") is False:
                return self._send_json(200, {
                    "ok": False, "reason": last.get("reason"),
                    "state": session.state()})
            return self._send_json(200, {"ok": True, "state": session.state()})
        return self._send_json(404, {"ok": False, "error": "not_found"})


def make_server(host="127.0.0.1", port=8799):
    return ThreadingHTTPServer((host, port), EmuHandler)


def main():
    port = int(os.environ.get("EMU_PORT") or 8799)
    server = make_server("127.0.0.1", port)
    print(f"emu server http://127.0.0.1:{port} adresinde dinliyor")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
