"""Welcome-card one-time-token upload tests (flow16-welcomecard-token).

Mirror of the rank background flow, inverted per contract: token minted
by the web API (POST /api/settings/welcome/{guild}/card-token,
write-gated) and consumed from Discord (/setup welcome-card token +
image attachment) via the shared core.welcome_card helpers.

Covers: mint->Discord-command happy path (file + sidecar, existing
sidecar flags preserved), wrong guild, expired, replay, non-image and
oversize rejected without consuming, dimension cap, permission denial,
read-only mint denial, and API-minted token consumable through the
shared consumption helper directly. Fake ctx/cog + stateful fake DB;
no live Discord/DB/network.
"""

import io
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import discord  # noqa: E402
import httpx  # noqa: E402
import jwt  # noqa: E402
from discord.ext import commands  # noqa: E402
from PIL import Image  # noqa: E402

import dbtools  # noqa: E402,F401  (sets JWT_SECRET default before web.api.main)
from Commands.administration.setup import SetupSystem  # noqa: E402
from core import welcome_card as wc  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111000111000111000"
USER_ID = "111222333444555666"


def _norm(sql):
    return " ".join(str(sql).lower().split())


class FakeTokenDb:
    """Stateful stand-in for Database's execute/fetchone over
    welcome_card_tokens (plus None for unrelated lookups such as
    command_permissions during the permission check)."""

    def __init__(self):
        self.tokens = {}  # token_value -> row dict
        self.executed = []

    async def execute(self, sql, *params):
        self.executed.append((str(sql), params))
        norm = _norm(sql)
        if norm.startswith("create table welcome_card_tokens"):
            return SimpleNamespace(rowcount=-1)
        if norm.startswith("delete from welcome_card_tokens") and "expires_at_epoch <" in norm:
            now, guild_id, minted_by = params[0], params[1], params[2]
            doomed = [t for t, r in self.tokens.items()
                      if r["expires_at_epoch"] < now
                      or (r["guild_id"] == guild_id and r["minted_by_user_id"] == minted_by)]
            for t in doomed:
                del self.tokens[t]
            return SimpleNamespace(rowcount=len(doomed))
        if norm.startswith("insert into welcome_card_tokens"):
            token, guild_id, minted_by, expires_at = params
            self.tokens[token] = {
                "token_value": token, "guild_id": guild_id,
                "minted_by_user_id": minted_by, "expires_at_epoch": expires_at,
            }
            return SimpleNamespace(rowcount=1)
        if norm.startswith("delete from welcome_card_tokens") and "and guild_id = ?" in norm:
            token, guild_id = params
            row = self.tokens.get(token)
            if row is not None and row["guild_id"] == guild_id:
                del self.tokens[token]
                return SimpleNamespace(rowcount=1)
            return SimpleNamespace(rowcount=0)
        if norm.startswith("delete from welcome_card_tokens"):
            token = params[0]
            if token in self.tokens:
                del self.tokens[token]
                return SimpleNamespace(rowcount=1)
            return SimpleNamespace(rowcount=0)
        return SimpleNamespace(rowcount=0)

    async def fetchone(self, sql, *params):
        norm = _norm(sql)
        if "from welcome_card_tokens" in norm:
            row = self.tokens.get(params[0])
            return dict(row) if row else None
        return None


def _png_bytes(size=(16, 16)):
    buf = io.BytesIO()
    Image.new("RGB", size, (16, 120, 80)).save(buf, "PNG")
    return buf.getvalue()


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


def _jwt(*, allowed=(GUILD_ID,), owned=()):
    payload = {
        "type": "access", "user_id": USER_ID,
        "allowed_guilds": list(allowed), "owned_guilds": list(owned),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _headers(**kw):
    return {"Authorization": f"Bearer {_jwt(**kw)}"}


def _callback(cog):
    for cmd in cog.__cog_commands__:
        if cmd.qualified_name == "setup welcome-card":
            return cmd.callback
    raise AssertionError("setup welcome-card not found in cog commands")


def _sent_embed(ctx):
    embeds = []
    for call in ctx.send.call_args_list:
        embed = call.kwargs.get("embed")
        if isinstance(embed, discord.Embed):
            embeds.append(embed)
    return embeds[-1] if embeds else None


class WelcomeCardTokenTestBase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base_dir = self._tmp.name
        self.cards_dir = os.path.join(self.base_dir, "Data", "welcome_cards")
        patcher = patch.object(wc, "welcome_cards_dir", lambda base_dir=None: self.cards_dir)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.db = FakeTokenDb()

    def image_path(self, guild_id=GUILD_ID, ext=".png"):
        return os.path.join(self.cards_dir, f"bg-{guild_id}{ext}")

    def sidecar(self, guild_id=GUILD_ID):
        with open(os.path.join(self.cards_dir, f"bg-{guild_id}.json"), encoding="utf-8") as f:
            return json.load(f)


class TestMintEndpoint(WelcomeCardTokenTestBase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()

    def _patch_web(self, auth_db=None):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "shared_db", self.db),
            patch.object(api_main, "_ensure_shared_db_pool", AsyncMock(return_value=None)),
        )

    async def test_owner_mint_returns_token_and_expiry(self):
        transport = httpx.ASGITransport(app=app)
        before = int(time.time())
        p1, p2, p3 = self._patch_web()
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with p1, p2, p3:
                res = await client.post(
                    f"/api/settings/welcome/{GUILD_ID}/card-token",
                    headers=_headers(owned=(GUILD_ID,)))
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        token = body["token"]
        self.assertTrue(token)
        self.assertGreaterEqual(body["expires_at"], before + 900)
        self.assertLessEqual(body["expires_at"], int(time.time()) + 900)
        self.assertIn(token, self.db.tokens)
        self.assertEqual(self.db.tokens[token]["guild_id"], GUILD_ID)
        self.assertEqual(self.db.tokens[token]["minted_by_user_id"], USER_ID)

    async def test_read_only_member_mint_forbidden(self):
        transport = httpx.ASGITransport(app=app)
        p1, p2, p3 = self._patch_web(_FakeAuthConn(user_permission="read"))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with p1, p2, p3:
                res = await client.post(
                    f"/api/settings/welcome/{GUILD_ID}/card-token",
                    headers=_headers(owned=()))
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.db.tokens, {})

    async def test_api_minted_token_consumable_via_shared_helper(self):
        # Mint through the real endpoint (fake shared_db), then consume
        # through the shared Discord-path helper with the same store.
        transport = httpx.ASGITransport(app=app)
        p1, p2, p3 = self._patch_web()
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with p1, p2, p3:
                res = await client.post(
                    f"/api/settings/welcome/{GUILD_ID}/card-token",
                    headers=_headers(owned=(GUILD_ID,)))
        self.assertEqual(res.status_code, 200, res.text)
        token = res.json()["token"]
        content = _png_bytes()
        result = await wc.consume_welcome_card_upload(
            self.db, token=token, guild_id=GUILD_ID, content=content,
            filename="card.png", base_dir=self.base_dir)
        self.assertEqual(result["status"], "ok")
        with open(self.image_path(), "rb") as f:
            self.assertEqual(f.read(), content)
        sidecar = self.sidecar()
        self.assertIs(sidecar["welcome_enabled"], True)   # first-upload default
        self.assertIs(sidecar["goodbye_enabled"], False)
        # Replay through the helper: rejected, token already burned.
        replay = await wc.consume_welcome_card_upload(
            self.db, token=token, guild_id=GUILD_ID, content=content,
            filename="card.png", base_dir=self.base_dir)
        self.assertEqual(replay["status"], "invalid_token")


class TestDiscordCommand(WelcomeCardTokenTestBase):
    def setUp(self):
        super().setUp()
        self.bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        self.bot.db = self.db
        self.cog = SetupSystem(self.bot)
        self.cb = _callback(self.cog)

    def _attachment(self, content, filename="card.png"):
        return SimpleNamespace(filename=filename, read=AsyncMock(return_value=content))

    def _ctx(self, *, guild_id=GUILD_ID, administrator=True, attachment=None):
        ctx = SimpleNamespace()
        ctx.interaction = None
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock()
        ctx.bot = self.bot
        ctx.locale = "en"
        ctx.author = SimpleNamespace(
            id=424242,
            guild_permissions=SimpleNamespace(administrator=administrator),
            roles=[],
        )
        ctx.guild = SimpleNamespace(id=int(guild_id), owner_id=987654321)
        ctx.message = SimpleNamespace(attachments=[attachment] if attachment else [])
        return ctx

    async def _mint(self, guild_id=GUILD_ID, **kw):
        token, _exp = await wc.create_welcome_card_token(
            self.db, guild_id, minted_by_user_id=str(USER_ID), **kw)
        return token

    async def test_happy_path_stores_file_and_preserves_sidecar(self):
        # Pre-existing sidecar flags/phrases must survive the upload.
        os.makedirs(self.cards_dir, exist_ok=True)
        with open(os.path.join(self.cards_dir, f"bg-{GUILD_ID}.json"), "w", encoding="utf-8") as f:
            json.dump({"welcome_enabled": False, "goodbye_enabled": True,
                       "welcome_phrase": "Hos geldin!", "goodbye_phrase": "Gule gule!"}, f)
        token = await self._mint()
        content = _png_bytes()
        ctx = self._ctx(attachment=self._attachment(content))
        await self.cb(self.cog, ctx, token, self._attachment(content))
        embed = _sent_embed(ctx)
        self.assertIsNotNone(embed)
        self.assertEqual(embed.title, "Card Background Saved")
        with open(self.image_path(), "rb") as f:
            self.assertEqual(f.read(), content)
        sidecar = self.sidecar()
        self.assertIs(sidecar["welcome_enabled"], False)  # preserved, not defaulted
        self.assertIs(sidecar["goodbye_enabled"], True)
        self.assertEqual(sidecar["welcome_phrase"], "Hos geldin!")
        self.assertNotIn(token, self.db.tokens)  # consumed

    async def test_wrong_guild_rejected_without_consuming(self):
        token = await self._mint()
        ctx = self._ctx(guild_id=OTHER_GUILD_ID, attachment=self._attachment(_png_bytes()))
        await self.cb(self.cog, ctx, token, self._attachment(_png_bytes()))
        embed = _sent_embed(ctx)
        self.assertEqual(embed.title, "Wrong Server")
        self.assertIn(token, self.db.tokens)
        self.assertFalse(os.path.exists(self.image_path(OTHER_GUILD_ID)))

    async def test_expired_rejected(self):
        token = await self._mint(now=int(time.time()) - 2000)
        ctx = self._ctx(attachment=self._attachment(_png_bytes()))
        await self.cb(self.cog, ctx, token, self._attachment(_png_bytes()))
        embed = _sent_embed(ctx)
        self.assertEqual(embed.title, "Token Expired")
        self.assertNotIn(token, self.db.tokens)  # expired row cleaned up
        self.assertFalse(os.path.exists(self.image_path()))

    async def test_replay_rejected(self):
        token = await self._mint()
        ctx1 = self._ctx()
        await self.cb(self.cog, ctx1, token, self._attachment(_png_bytes()))
        self.assertEqual(_sent_embed(ctx1).title, "Card Background Saved")
        ctx2 = self._ctx()
        await self.cb(self.cog, ctx2, token, self._attachment(_png_bytes()))
        self.assertEqual(_sent_embed(ctx2).title, "Token Invalid")

    async def test_non_image_rejected_without_consuming(self):
        token = await self._mint()
        bad = b"NOT_AN_IMAGE" + b"x" * 64
        ctx = self._ctx()
        await self.cb(self.cog, ctx, token, self._attachment(bad, "card.png"))
        self.assertEqual(_sent_embed(ctx).title, "Invalid Image")
        self.assertIn(token, self.db.tokens)
        # Token still usable with a real image afterwards.
        good = _png_bytes()
        ctx2 = self._ctx()
        await self.cb(self.cog, ctx2, token, self._attachment(good))
        self.assertEqual(_sent_embed(ctx2).title, "Card Background Saved")

    async def test_oversize_rejected_without_consuming(self):
        token = await self._mint()
        big = b"\x89PNG\r\n\x1a\n" + b"\0" * (wc.MAX_IMAGE_BYTES + 1 - 8)
        self.assertEqual(len(big), wc.MAX_IMAGE_BYTES + 1)
        ctx = self._ctx()
        await self.cb(self.cog, ctx, token, self._attachment(big))
        self.assertEqual(_sent_embed(ctx).title, "Image Too Large")
        self.assertIn(token, self.db.tokens)
        self.assertFalse(os.path.exists(self.image_path()))

    async def test_oversize_dimensions_rejected_without_consuming(self):
        token = await self._mint()
        ctx = self._ctx()
        await self.cb(self.cog, ctx, token, self._attachment(_png_bytes((4001, 1))))
        self.assertEqual(_sent_embed(ctx).title, "Image Too Big")
        self.assertIn(token, self.db.tokens)

    async def test_permission_denial(self):
        token = await self._mint()
        ctx = self._ctx(administrator=False)
        await self.cb(self.cog, ctx, token, self._attachment(_png_bytes()))
        embed = _sent_embed(ctx)
        self.assertEqual(embed.title, "Permission Denied")
        self.assertIn(token, self.db.tokens)
        self.assertFalse(os.path.exists(self.image_path()))

    async def test_prefix_attachment_from_message(self):
        # No slash Attachment argument: fall back to ctx.message.attachments.
        token = await self._mint()
        content = _png_bytes()
        ctx = self._ctx(attachment=self._attachment(content))
        await self.cb(self.cog, ctx, token)
        self.assertEqual(_sent_embed(ctx).title, "Card Background Saved")
        self.assertTrue(os.path.exists(self.image_path()))


if __name__ == "__main__":
    unittest.main()
