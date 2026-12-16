"""Welcome/goodbye card background API tests (flow16-welcomecard-web).

Endpoints under /api/settings/welcome/{guild}/card:
POST+DELETE+GET background, PUT card settings. Storage is the shared
seam Data/welcome_cards/<guild>.<ext> + same-name JSON sidecar
(welcome_enabled/goodbye_enabled/welcome_phrase/goodbye_phrase), here
redirected to a temp dir via _welcome_card_dir. Pattern mirrors
tests/test_settings_welcome_api.py (real JWT + fake auth connection).
"""

import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import jwt
from PIL import Image

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."


def _make_token(*, allowed_guilds=(), owned_guilds=()) -> str:
    payload = {
        "type": "access",
        "user_id": "111222333444555666",
        "allowed_guilds": list(allowed_guilds),
        "owned_guilds": list(owned_guilds),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers() -> dict:
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])
    return {"Authorization": f"Bearer {token}"}


def _member_headers() -> dict:
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


def _norm(sql) -> str:
    return " ".join(str(sql).lower().split())


class _FakeAuthCursor:
    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        lowered = _norm(sql)
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"
        elif "from user_current_roles" in lowered:
            self._kind = "roles"
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        else:
            self._kind = "other"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": r} for r in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        return []


class _FakeAuthConn:
    def __init__(self, *, user_permission=None, user_roles=(), role_permissions=()):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.conn = object()

    def cursor(self):
        return _FakeAuthCursor(self)

    async def close(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


class _FakeSharedDb:
    def __init__(self, rows=None):
        self.rows = dict(rows or {})

    async def get_welcome_settings(self, guild_id):
        return self.rows.get(str(guild_id))

    async def set_welcome_settings(self, guild_id, channel_id=None, message=None):
        channel_value = str(channel_id) if channel_id not in (None, "") else None
        text = str(message).strip() if message is not None else ""
        self.rows[str(guild_id)] = (channel_value, text if text else None)

    async def execute(self, sql, *params):
        if _norm(sql).startswith("delete from welcome_settings"):
            self.rows.pop(str(params[0]), None)


def _image_bytes(fmt="PNG", size=(64, 32), color=(20, 40, 80)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, fmt)
    return buf.getvalue()


class TestWelcomeCardAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")
        self._tmpdir = tempfile.TemporaryDirectory()
        self.card_dir = Path(self._tmpdir.name)

    async def asyncTearDown(self):
        await self.client.aclose()
        self._tmpdir.cleanup()

    def _patch_all(self, shared_db=None, auth_db=None):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "shared_db", shared_db or _FakeSharedDb()),
            patch.object(api_main, "_ensure_shared_db_pool", AsyncMock(return_value=None)),
            patch.object(api_main, "_welcome_card_dir", lambda: self.card_dir),
        )

    def _sidecar(self):
        return json.loads((self.card_dir / f"bg-{GUILD_ID}.json").read_text(encoding="utf-8"))

    async def _upload(self, headers, content, content_type="image/png", filename="bg.png"):
        return await self.client.post(
            f"/api/settings/welcome/{GUILD_ID}/card/background",
            headers=headers,
            files={"file": (filename, content, content_type)},
        )

    async def _put_card(self, headers, body):
        return await self.client.put(
            f"/api/settings/welcome/{GUILD_ID}/card", json=body, headers=headers)

    async def _get_welcome(self, headers):
        return await self.client.get(
            f"/api/settings/welcome/{GUILD_ID}", headers=headers)

    async def _preview(self, headers):
        return await self.client.get(
            f"/api/settings/welcome/{GUILD_ID}/card/background", headers=headers)

    async def test_upload_happy_path_stores_file_and_sidecar(self):
        p1, p2, p3, p4 = self._patch_all()
        png = _image_bytes("PNG")
        with p1, p2, p3, p4:
            res = await self._upload(_owner_headers(), png)
        self.assertEqual(res.status_code, 200)
        card = res.json()["card"]
        self.assertTrue(card["has_background"])
        self.assertEqual(card["background_media_type"], "image/png")
        self.assertFalse(card["welcome_enabled"])
        self.assertFalse(card["goodbye_enabled"])
        stored = self.card_dir / f"bg-{GUILD_ID}.png"
        self.assertTrue(stored.is_file())
        self.assertEqual(stored.read_bytes(), png)
        self.assertEqual(self._sidecar(), {
            "welcome_enabled": False, "goodbye_enabled": False,
            "welcome_phrase": "", "goodbye_phrase": "",
        })

    async def test_card_settings_roundtrip_and_preview(self):
        p1, p2, p3, p4 = self._patch_all()
        png = _image_bytes("PNG")
        with p1, p2, p3, p4:
            await self._upload(_owner_headers(), png)
            put_res = await self._put_card(_owner_headers(), {
                "welcome_enabled": True, "goodbye_enabled": False,
                "welcome_phrase": "Hos geldin!", "goodbye_phrase": "Gule gule!"})
            get_res = await self._get_welcome(_owner_headers())
            preview = await self._preview(_owner_headers())
        self.assertEqual(put_res.status_code, 200)
        card = put_res.json()["card"]
        self.assertTrue(card["welcome_enabled"])
        self.assertEqual(card["welcome_phrase"], "Hos geldin!")
        self.assertEqual(card["goodbye_phrase"], "Gule gule!")
        self.assertEqual(get_res.json()["card"], card)
        self.assertEqual(self._sidecar()["welcome_phrase"], "Hos geldin!")
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.headers["content-type"], "image/png")
        self.assertEqual(preview.content, png)

    async def test_upload_replaces_extension_and_preserves_flags(self):
        p1, p2, p3, p4 = self._patch_all()
        with p1, p2, p3, p4:
            await self._upload(_owner_headers(), _image_bytes("PNG"))
            await self._put_card(_owner_headers(), {"welcome_enabled": True})
            jpg = _image_bytes("JPEG")
            res = await self._upload(
                _owner_headers(), jpg, content_type="image/jpeg", filename="bg.jpg")
        self.assertEqual(res.status_code, 200)
        self.assertTrue((self.card_dir / f"bg-{GUILD_ID}.jpg").is_file())
        self.assertFalse((self.card_dir / f"bg-{GUILD_ID}.png").exists())
        self.assertTrue(self._sidecar()["welcome_enabled"])  # preserved

    async def test_non_image_rejected(self):
        p1, p2, p3, p4 = self._patch_all()
        with p1, p2, p3, p4:
            res = await self._upload(
                _owner_headers(), b"not an image", content_type="text/plain",
                filename="bg.txt")
            gif_res = await self._upload(
                _owner_headers(), b"GIF89a" + b"\x00" * 32,
                content_type="image/gif", filename="bg.gif")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(gif_res.status_code, 400)
        self.assertFalse((self.card_dir / f"bg-{GUILD_ID}.png").exists())

    async def test_oversize_rejected(self):
        p1, p2, p3, p4 = self._patch_all()
        big = b"\x89PNG\r\n\x1a\n" + b"\x00" * (5 * 1024 * 1024)
        with p1, p2, p3, p4:
            res = await self._upload(_owner_headers(), big)
        self.assertEqual(res.status_code, 413)
        self.assertFalse((self.card_dir / f"bg-{GUILD_ID}.png").exists())

    async def test_read_only_denied_on_writes(self):
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3, p4 = self._patch_all(auth_db=auth)
        with p1, p2, p3, p4:
            up = await self._upload(_member_headers(), _image_bytes("PNG"))
            put_res = await self._put_card(_member_headers(), {"welcome_phrase": "x"})
            dele = await self.client.delete(
                f"/api/settings/welcome/{GUILD_ID}/card/background",
                headers=_member_headers())
        for res in (up, put_res, dele):
            self.assertEqual(res.status_code, 403)
            self.assertEqual(res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertEqual(list(self.card_dir.iterdir()), [])

    async def test_delete_removes_background_and_turns_card_off(self):
        p1, p2, p3, p4 = self._patch_all()
        with p1, p2, p3, p4:
            await self._upload(_owner_headers(), _image_bytes("PNG"))
            await self._put_card(_owner_headers(), {
                "welcome_enabled": True, "goodbye_enabled": True,
                "welcome_phrase": "keep me"})
            dele = await self.client.delete(
                f"/api/settings/welcome/{GUILD_ID}/card/background",
                headers=_owner_headers())
            preview = await self._preview(_owner_headers())
        self.assertEqual(dele.status_code, 200)
        self.assertFalse(dele.json()["card"]["has_background"])
        self.assertFalse((self.card_dir / f"bg-{GUILD_ID}.png").exists())
        sidecar = self._sidecar()
        self.assertFalse(sidecar["welcome_enabled"])
        self.assertFalse(sidecar["goodbye_enabled"])
        self.assertEqual(sidecar["welcome_phrase"], "keep me")  # phrases kept
        self.assertEqual(preview.status_code, 404)
        self.assertIn("detail", preview.json())  # JSON, not a bare 404 page

    async def test_preview_404_json_when_none(self):
        p1, p2, p3, p4 = self._patch_all()
        with p1, p2, p3, p4:
            res = await self._preview(_owner_headers())
        self.assertEqual(res.status_code, 404)
        self.assertIn("detail", res.json())

    async def test_enable_without_background_rejected(self):
        p1, p2, p3, p4 = self._patch_all()
        with p1, p2, p3, p4:
            res = await self._put_card(_owner_headers(), {"welcome_enabled": True})
        self.assertEqual(res.status_code, 400)
        self.assertFalse((self.card_dir / f"bg-{GUILD_ID}.json").exists())

    async def test_overlong_phrase_rejected(self):
        p1, p2, p3, p4 = self._patch_all()
        with p1, p2, p3, p4:
            await self._upload(_owner_headers(), _image_bytes("PNG"))
            res = await self._put_card(
                _owner_headers(), {"welcome_phrase": "a" * 1001})
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
