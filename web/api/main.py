from __future__ import annotations
import copy
import os
import asyncio

import json
import logging
import urllib.request
import urllib.error
import base64
import jwt
import re
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Depends, UploadFile, File, Form
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import aiohttp
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StrictInt, model_validator
import time
import uuid
import io
from pathlib import Path

logger = logging.getLogger(__name__)
try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None
    ImageOps = None
from typing import Optional, List, Union, Dict, Any
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

class PrivateVoiceSettingsUpdate(BaseModel):
    room_name: Optional[str] = None
    user_limit: Optional[int] = None
    bitrate: Optional[int] = None
    is_locked: Optional[bool] = None
    is_hidden: Optional[bool] = None

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Startup/shutdown: the legacy handler bodies are kept verbatim.
    # shared_db / get_db_connection are defined in this module after
    # the app; bodies look up globals at call time, so that is fine.
    try:
        await shared_db.init()
        print("Oracle DB connection pool successfully initialized for Web API.")
        # Add the soft-delete column when missing (idempotent; the bot does it too, the race is harmless)
        try:
            _conn = await get_db_connection()
            if _conn:
                try:
                    _c = _conn.cursor()
                    await _c.execute("ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)")
                except Exception:
                    pass
                try:
                    await _c.execute("ALTER TABLE channel_cache ADD (channel_type NUMBER(2))")
                except Exception:
                    pass
                finally:
                    await _conn.close()
        except Exception:
            pass
    except Exception as e:
        print(f"Oracle DB connection pool initialization error: {e}")
    try:
        yield
    finally:
        try:
            await shared_db.close()
            print("Oracle DB connection pool closed.")
        except Exception as e:
            print(f"Oracle DB connection pool close error: {e}")


app = FastAPI(title="Kumiho Log Dashboard API", lifespan=lifespan)

# Allowed origins
# To block localhost in prod, set CORS_ORIGINS to a comma-separated set,
# e.g. CORS_ORIGINS=https://kyrik.duckdns.org
# When the env var is unset/empty, the default list below is used as-is
# (backward-compatible behavior preserved).
DEFAULT_CORS_ORIGINS = [
    "https://kyrik.duckdns.org",
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000"
]


def parse_cors_origins(raw: Optional[str] = None) -> List[str]:
    """Convert the CORS_ORIGINS value to an origin list.

    raw=None reads the environment variable. A value that is empty or
    only commas+whitespace counts as "not set" and returns the default
    list. Empty items are dropped; duplicates are removed keeping order.
    """
    if raw is None:
        raw = os.getenv("CORS_ORIGINS")
    if raw is None or not raw.strip():
        return list(DEFAULT_CORS_ORIGINS)
    parsed: List[str] = []
    for origin in raw.split(","):
        origin = origin.strip()
        if origin and origin not in parsed:
            parsed.append(origin)
    return parsed or list(DEFAULT_CORS_ORIGINS)


# .env may also contain CORS_ORIGINS, so load it before origin resolution
# (the load_dotenv call below is idempotent; with override=False, real
# environment variables always take precedence).
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env"))

origins = parse_cors_origins()

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.responses import JSONResponse

RATE_LIMIT = 40 # 40 requests max (SettingsPage mounts ~15 parallel GETs)
RATE_LIMIT_PERIOD = 2 # per 2 seconds

# Paths that never consume rate-limit budget: CORS preflight is handled
# separately below, and these public/health/docs endpoints are cheap,
# unauthenticated probes (e.g. the dashboard login page polls
# /api/global_stats before any user session exists).
RATE_LIMIT_EXEMPT_PATHS = frozenset({
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/global_stats",
})

ip_request_counts = {}


def _trust_proxy_headers() -> bool:
    """Whether to believe X-Forwarded-For / X-Real-IP.

    Off by default: those headers are client-spoofable unless a trusted
    reverse proxy strips/sets them. Deployment behind such a proxy must
    opt in explicitly via TRUST_PROXY_HEADERS=1 (code-only; .env/deploy
    config is intentionally not touched here).
    """
    return os.getenv("TRUST_PROXY_HEADERS", "").strip().lower() in ("1", "true", "yes", "on")


def _client_ip(request: Request) -> str:
    if _trust_proxy_headers():
        forwarded_for = request.headers.get("x-forwarded-for", "")
        if forwarded_for:
            first_hop = forwarded_for.split(",")[0].strip()
            if first_hop:
                return first_hop
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            return real_ip
    return request.client.host if request.client else "unknown"


def _is_rate_limit_exempt(request: Request) -> bool:
    if request.method == "OPTIONS":
        return True
    return request.url.path in RATE_LIMIT_EXEMPT_PATHS


def _evict_expired(now: float) -> None:
    """Drop timestamps older than the window and delete emptied IP keys.

    Without this, ip_request_counts grows by one key per distinct IP for
    the life of the process (only the requesting IP was ever pruned).
    Called on every counted request, so stale keys disappear promptly
    without needing a background task.
    """
    expired_ips = []
    for ip, timestamps in ip_request_counts.items():
        fresh = [t for t in timestamps if now - t < RATE_LIMIT_PERIOD]
        if fresh:
            if len(fresh) != len(timestamps):
                ip_request_counts[ip] = fresh
        else:
            expired_ips.append(ip)
    for ip in expired_ips:
        del ip_request_counts[ip]


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if _is_rate_limit_exempt(request):
        return await call_next(request)

    now = time.time()
    _evict_expired(now)

    client_ip = _client_ip(request)
    ip_request_counts.setdefault(client_ip, [])

    if len(ip_request_counts[client_ip]) >= RATE_LIMIT:
        return JSONResponse(status_code=429, content={"detail": "Too many requests (rate limit). Please wait a short while and try again."})

    ip_request_counts[client_ip].append(now)

    response = await call_next(request)
    return response

# Database paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
import sys
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

load_dotenv(os.path.join(BASE_DIR, ".env"))
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
DISCORD_REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI")
JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is not set in environment variables!")

REFRESH_TOKEN_TTL = timedelta(days=7)

# --- Kalici web_sessions oturum deposu (P1-6 takip, sema onayli) ---
# Discord access/refresh tokenlari web_sessions tablosunda AES-256-GCM ile
# sifreli saklanir (anahtar: env TOKEN_ENCRYPTION_KEY, base64 32 bayt; HKDF yok).
# Tablo yoksa / anahtar yoksa / DB baglantisi yoksa bellek kasasina DUSULUR
# (fallback): canli kirilma yasak, restart/IP degisimi oturumu dusurur ama
# giris akisi calismaya devam eder. Legacy claim okumasi KALDIRILDI (keskin
# cookie-only gecis): eski claim'li refresh tokenlar 401 alir, yeniden giris.
REFRESH_COOKIE_NAME = "kumiho_refresh"
REFRESH_COOKIE_PATH = "/api/auth"
REFRESH_CSRF_HEADER = "X-Kumiho-Refresh"

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.exceptions import InvalidTag
except ImportError:  # requirements'a eklendi; yoksa da bellek fallback calisir
    AESGCM = None
    InvalidTag = Exception

_enc_key_warned = False


def _get_encryption_key():
    global _enc_key_warned
    if AESGCM is None:
        return None
    raw = os.getenv("TOKEN_ENCRYPTION_KEY")
    if not raw:
        return None
    try:
        key = base64.b64decode(raw, validate=True)
    except Exception:
        key = b""
    if len(key) != 32:
        if not _enc_key_warned:
            _enc_key_warned = True
            logger.warning("TOKEN_ENCRYPTION_KEY gecersiz (base64 32 bayt bekleniyor); web_sessions bellek fallback'te.")
        return None
    return key


def _encrypt_token(plain):
    key = _get_encryption_key()
    if key is None or plain is None:
        return None
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plain.encode("utf-8"), None)
    return "v1:" + base64.b64encode(nonce + ct).decode("ascii")


def _decrypt_token(enc):
    key = _get_encryption_key()
    if key is None or not enc or not str(enc).startswith("v1:"):
        return None
    try:
        raw = base64.b64decode(str(enc)[3:], validate=True)
        return AESGCM(key).decrypt(raw[:12], raw[12:], None).decode("utf-8")
    except Exception:
        logger.warning("web_sessions token sifresi cozulemedi (yanlis anahtar/bozuk kayit).")
        return None


def _as_aware(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _oracle_ts(dt):
    # Oracle TIMESTAMP naive bekler; UTC olarak yaz, naive oku (as_aware geri sarar).
    return _as_aware(dt).replace(tzinfo=None)


# Bellek fallback kasasi (tablo/anahtar yokken P1-6 davranisi).
_discord_token_store: Dict[str, tuple] = {}  # sid -> (discord_access_token, session_exp)
_memory_sessions: Dict[str, dict] = {}  # sid -> {user_id, access_token, discord_refresh_token, access_expires_at, expires_at}


def _prune_discord_token_store(now=None):
    now = now or datetime.now(timezone.utc)
    expired = [sid for sid, (_, exp) in _discord_token_store.items() if exp <= now]
    for sid in expired:
        del _discord_token_store[sid]


def _store_discord_token(sid, discord_token, expires_at):
    _prune_discord_token_store(expires_at - REFRESH_TOKEN_TTL)
    _discord_token_store[sid] = (discord_token, expires_at)


def _get_discord_token(sid):
    entry = _discord_token_store.get(sid)
    if not entry:
        return None
    token, exp = entry
    if exp <= datetime.now(timezone.utc):
        del _discord_token_store[sid]
        return None
    return token


def _memory_put(sid, user_id, access_token, discord_refresh_token, access_expires_at, session_expires_at):
    _store_discord_token(sid, access_token, session_expires_at)
    _memory_sessions[sid] = {
        "user_id": user_id,
        "access_token": access_token,
        "discord_refresh_token": discord_refresh_token,
        "access_expires_at": _as_aware(access_expires_at),
        "expires_at": _as_aware(session_expires_at),
    }


def _memory_forget(sid):
    _discord_token_store.pop(sid, None)
    _memory_sessions.pop(sid, None)


def _memory_load(sid):
    sess = _memory_sessions.get(sid)
    if not sess:
        return None
    if sess["expires_at"] <= datetime.now(timezone.utc):
        _memory_forget(sid)
        return None
    return {**sess, "source": "memory", "refresh_token_enc": None}


async def _persist_web_session(sid, user_id, access_token, discord_refresh_token, access_expires_at, session_expires_at):
    """Oturumu yazar: DB (sifreli MERGE) mumkunse, degilse bellek fallback. True=DB."""
    key_available = _get_encryption_key() is not None
    if key_available:
        try:
            async with await get_db_connection() as conn:
                if conn and conn.conn:
                    c = conn.cursor()
                    await c.execute(
                        "INSERT INTO web_sessions (sid, user_id, access_token_enc, refresh_token_enc, "
                        "access_expires_at, expires_at, last_refreshed_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT (sid) DO UPDATE SET user_id = excluded.user_id, "
                        "access_token_enc = excluded.access_token_enc, "
                        "refresh_token_enc = excluded.refresh_token_enc, "
                        "access_expires_at = excluded.access_expires_at, "
                        "expires_at = excluded.expires_at, last_refreshed_at = excluded.last_refreshed_at",
                        (sid, str(user_id), _encrypt_token(access_token),
                         _encrypt_token(discord_refresh_token) if discord_refresh_token else None,
                         _oracle_ts(access_expires_at), _oracle_ts(session_expires_at), _oracle_ts(session_expires_at)),
                    )
                    await conn.commit()
                    await c.close()
                    return True
        except Exception as e:
            logger.warning("web_sessions yazilamadi (tablo yok?), bellek fallback: %s", e)
    _memory_put(sid, user_id, access_token, discord_refresh_token, access_expires_at, session_expires_at)
    return False


async def _load_web_session(sid):
    """sid oturumunu dondurur {user_id, access_token, discord_refresh_token,
    access_expires_at, expires_at, source, refresh_token_enc} veya None."""
    if not sid:
        return None
    if _get_encryption_key() is not None:
        try:
            async with await get_db_connection() as conn:
                if conn and conn.conn:
                    row = await conn.fetchone(
                        "SELECT sid, user_id, access_token_enc, refresh_token_enc, "
                        "access_expires_at, expires_at FROM web_sessions WHERE sid = ?",
                        (sid,),
                    )
                    if row:
                        expires_at = _as_aware(row["expires_at"])
                        if expires_at and expires_at <= datetime.now(timezone.utc):
                            return None
                        return {
                            "user_id": str(row["user_id"]),
                            "access_token": _decrypt_token(row["access_token_enc"]),
                            "discord_refresh_token": _decrypt_token(row["refresh_token_enc"]),
                            "access_expires_at": _as_aware(row["access_expires_at"]),
                            "expires_at": expires_at,
                            "source": "db",
                            "refresh_token_enc": row["refresh_token_enc"],
                        }
        except Exception as e:
            logger.warning("web_sessions okunamadi, bellek fallback deneniyor: %s", e)
    return _memory_load(sid)


async def _update_web_session_tokens(sid, sess, access_token, discord_refresh_token, access_expires_at, session_expires_at):
    """Discord refresh sonrasi tokenlari yazar. DB'de kosullu UPDATE (rotation
    yarisi korumasi): satir degismisse False doner, cagiran yeniden okur."""
    if sess and sess.get("source") == "db":
        try:
            async with await get_db_connection() as conn:
                if conn and conn.conn:
                    c = conn.cursor()
                    await c.execute(
                        "UPDATE web_sessions SET access_token_enc = ?, refresh_token_enc = ?, "
                        "access_expires_at = ?, expires_at = ?, last_refreshed_at = ? "
                        "WHERE sid = ? AND refresh_token_enc = ?",
                        (_encrypt_token(access_token),
                         _encrypt_token(discord_refresh_token) if discord_refresh_token else None,
                         _oracle_ts(access_expires_at), _oracle_ts(session_expires_at),
                         _oracle_ts(session_expires_at), sid, sess.get("refresh_token_enc")),
                    )
                    updated = c.rowcount
                    await conn.commit()
                    await c.close()
                    return updated > 0
        except Exception as e:
            logger.warning("web_sessions kosullu guncelleme basarisiz, bellek fallback: %s", e)
    if sid in _memory_sessions:
        _memory_put(sid, _memory_sessions[sid]["user_id"], access_token,
                    discord_refresh_token, access_expires_at, session_expires_at)
        return True
    return False


async def _touch_web_session(sid, sess, session_expires_at):
    """Basarili refresh'te oturum suresini uzat (expires_at = yeni JWT exp)."""
    now = datetime.now(timezone.utc)
    if sess and sess.get("source") == "db":
        try:
            async with await get_db_connection() as conn:
                if conn and conn.conn:
                    c = conn.cursor()
                    await c.execute(
                        "UPDATE web_sessions SET expires_at = ?, last_refreshed_at = ? WHERE sid = ?",
                        (_oracle_ts(session_expires_at), _oracle_ts(now), sid),
                    )
                    await conn.commit()
                    await c.close()
                    return
        except Exception as e:
            logger.warning("web_sessions sure uzatma basarisiz: %s", e)
    if sid in _memory_sessions:
        _memory_sessions[sid]["expires_at"] = _as_aware(session_expires_at)
        _store_discord_token(sid, _memory_sessions[sid]["access_token"], session_expires_at)


async def _delete_web_session(sid):
    _memory_forget(sid)
    if not sid or _get_encryption_key() is None:
        return
    try:
        async with await get_db_connection() as conn:
            if conn and conn.conn:
                c = conn.cursor()
                await c.execute("DELETE FROM web_sessions WHERE sid = ?", (sid,))
                await conn.commit()
                await c.close()
    except Exception as e:
        logger.warning("web_sessions silinemedi: %s", e)


def _issue_refresh_token(user_id, sid=None, exp=None):
    """Discord tokeni payload'a yazmayan refresh JWT uretir (yalnizca sid tasir)."""
    sid = sid or uuid.uuid4().hex
    exp = exp or (datetime.now(timezone.utc) + REFRESH_TOKEN_TTL)
    payload = {"type": "refresh", "user_id": user_id, "sid": sid, "exp": exp}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _set_refresh_cookie(response, refresh_jwt, max_age=604800):
    response.set_cookie(
        REFRESH_COOKIE_NAME, refresh_jwt, httponly=True, secure=True,
        samesite="lax", path=REFRESH_COOKIE_PATH, max_age=max_age,
    )


def _clear_refresh_cookie(response):
    response.set_cookie(
        REFRESH_COOKIE_NAME, "", httponly=True, secure=True,
        samesite="lax", path=REFRESH_COOKIE_PATH, max_age=0,
    )


def _require_refresh_csrf_header(request: Request):
    if request.headers.get(REFRESH_CSRF_HEADER) != "1":
        raise HTTPException(status_code=403, detail="CSRF header missing.")


def _decode_refresh_cookie(request: Request):
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Session not found.")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Refresh token is invalid or expired.")
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type.")
    return payload


security = HTTPBearer()

async def verify_token(creds: HTTPAuthorizationCredentials = Depends(security)):
    token = creds.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Login session is invalid or expired.")
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type.")
    return payload

# Bound for the DB work behind the stats/permission chain
# (verify_guild_access + GET /api/stats/{guild_id}). That chain makes no
# Discord REST calls; its unbounded awaits are the Oracle pool acquire and
# cursor executes, so a hung DB must degrade (fail-safe 'read' / zeroed
# stats) within this budget instead of pinning the request — and with it
# the dashboard's "Checking your permission..." state — forever. Kept
# below the dashboard's 10s fetch timeout so the endpoint answers first.
STATS_PERMISSION_DB_TIMEOUT_SECONDS = 4.0


async def verify_guild_access(guild_id: str, payload: dict = Depends(verify_token)):
    allowed_guilds = payload.get("allowed_guilds", [])
    if guild_id not in allowed_guilds:
        logger.warning("403 ERROR PREVENTED: requested_guild=%s, allowed_guilds=%s", guild_id, allowed_guilds)
        raise HTTPException(status_code=403, detail="You do not have permission to manage this server.")
    
    owned_guilds = payload.get("owned_guilds", [])
    user_id = payload.get("user_id")
    
    if guild_id in owned_guilds:
        payload["guild_permission"] = "owner"
    else:
        # Check panel_access_controls using user_id and user_current_roles
        async def _resolve_permission():
            async with await get_db_connection() as conn:
                if conn and conn.conn:
                    try:
                        c = conn.cursor()

                        # 1. Check user_id explicitly
                        await c.execute("SELECT permission_level FROM panel_access_controls WHERE guild_id = ? AND target_id = ? AND target_type = 'user'", (guild_id, user_id))
                        user_perm = await c.fetchone()

                        # 2. Check roles
                        await c.execute("SELECT role_id FROM user_current_roles WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
                        user_roles = [r["role_id"] for r in await c.fetchall()]

                        role_perm_level = None
                        if user_roles:
                            placeholders = ",".join("?" * len(user_roles))
                            query = f"SELECT permission_level FROM panel_access_controls WHERE guild_id = ? AND target_type = 'role' AND target_id IN ({placeholders})"
                            await c.execute(query, [guild_id] + user_roles)
                            role_perms = [row["permission_level"] for row in await c.fetchall()]
                            if "write" in role_perms:
                                role_perm_level = "write"
                            elif "read" in role_perms:
                                role_perm_level = "read"

                        # Resolve highest permission across user+role rows: write > read
                        # (flow13-panelperm C4: a user 'read' row no longer silently
                        # shadows a role 'write' row; previously the elif made the
                        # user row win outright regardless of level).
                        final_perm = "read" # Default to read
                        candidate_levels = []
                        if user_perm:
                            candidate_levels.append(user_perm["permission_level"])
                        if role_perm_level:
                            candidate_levels.append(role_perm_level)
                        if "write" in candidate_levels:
                            final_perm = "write"
                        elif candidate_levels:
                            final_perm = candidate_levels[0]

                        payload["guild_permission"] = final_perm
                    except Exception as e:
                        print(f"Error checking panel_access_controls: {e}")
                        payload["guild_permission"] = "read"
                else:
                    payload["guild_permission"] = "read" # Fallback

        try:
            await asyncio.wait_for(_resolve_permission(), timeout=STATS_PERMISSION_DB_TIMEOUT_SECONDS)
        except Exception:
            # Hung DB acquire/query: same fail-safe read as the DB-error fallback.
            payload["guild_permission"] = "read"
    return payload

async def verify_write_access(payload: dict = Depends(verify_guild_access)):
    if payload.get("guild_permission") not in ["write", "owner"]:
        raise HTTPException(status_code=403, detail="You do not have write permission to perform this action.")
    return payload

async def verify_owner_access(payload: dict = Depends(verify_guild_access)):
    if payload.get("guild_permission") != "owner":
        raise HTTPException(status_code=403, detail="Server Owner permission is required for this action.")
    return payload

# Channel-column whitelist — fixed list for security
CHANNEL_COLUMNS = [
    "msg_channel", "ses_channel", "mod_channel", "uyari_channel",
    "ticket_channel", "basvuru_channel", "davet_channel", "sunucu_channel", "rol_channel", "oda_channel"
]

TOGGLE_COLUMNS = [
    "msg_delete_on", "msg_edit_on", "ses_join_on", "ses_switch_on", "ses_stream_on", "ses_camera_on",
    "mod_role_on", "mod_channel_on", "mod_msg_on",
    "srv_update_on", "srv_emoji_on", "srv_role_on", "srv_perm_on",
    "warn_add_on", "warn_remove_on", "ticket_create_on", "ticket_close_on",
    "app_create_on", "app_accept_on", "app_reject_on", "invite_create_on", "invite_use_on",
    "role_add_on", "role_remove_on", "oda_create_on", "oda_delete_on", "oda_update_on",
    "member_avatar_on", "member_nick_on", "thread_state_on"
]


# Oracle DB settings
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_DSN = os.getenv("DB_DSN")
WALLET_DIR = os.path.join(BASE_DIR, "core", "wallet")

LIMIT_1_RE = re.compile(r'(?i)\bLIMIT\s+1\b')
LIMIT_N_RE = re.compile(r'(?i)\bLIMIT\s+(\d+)\b')
LIMIT_PARAM_RE = re.compile(r'(?i)\bLIMIT\s+\?\b')
INSERT_IGNORE_RE = re.compile(r'(?is)INSERT\s+OR\s+IGNORE\s+INTO\s+(.*?)(?:;|\s*$)')


from core.database import Database, DBRow, log_row_insert_sql
shared_db = Database()


class AsyncOracleCursor:
    def __init__(self, cursor):
        self.cursor = cursor
        self._owner: Any = None

    @property
    def description(self):
        return self.cursor.description if self.cursor else None

    @property
    def rowcount(self):
        return self.cursor.rowcount if self.cursor else 0

    async def execute(self, query, params=()):
        """Execute a query against the underlying Oracle cursor.

        Contract for callers (all queries handled by the web API layer):

        * Input must be SQLite dialect: positional ``?`` placeholders,
          ``LIMIT n`` / ``LIMIT ?``, a bare ``level`` column, and upserts
          written as ``INSERT INTO t (cols) VALUES (...) ON CONFLICT
          (targets) DO UPDATE SET ...`` using ``excluded.col``. Do not
          write Oracle-native ``:1`` binds or ``MERGE`` statements here.
        * The query is *always* passed through
          ``shared_db._translate_query`` before execution, with no
          dialect detection or opt-out: ``?`` outside literals/comments
          becomes ``:1, :2, ...`` in order, ``LIMIT`` becomes
          ``FETCH FIRST``, bare ``level`` becomes ``"LEVEL"``, and the
          ``ON CONFLICT`` form above becomes an Oracle ``MERGE``.
          ``?``/``level`` inside string literals or comments are left
          untouched and do not consume a bind number.
        * ``ON CONFLICT`` precondition: every conflict-target column --
          and every ``excluded.col`` referenced in the ``SET`` clause --
          must appear in the ``INSERT`` column list. The generated
          ``MERGE ... USING`` clause only aliases the inserted columns
          (``s.col``), so a target outside that list yields an undefined
          ``s.col`` reference at Oracle runtime. Only the
          ``ON CONFLICT (targets) DO UPDATE SET ...`` form with an
          explicit column list is translated; other upsert spellings
          (e.g. ``DO NOTHING``) are not rewritten.
        * ``params`` may be a list or a tuple; a list is converted to a
          tuple before execution. Bind order must match the ``?``
          placeholders outside literals, left to right.
        * Errors propagate to the caller unchanged (and
          ``RuntimeError`` is raised if no cursor is available). The
          failure is logged with the exception message only -- the
          query text and parameter values are never added to the log
          record, so callers must not rely on them appearing there.

        Returns ``self`` so calls can be chained with fetch methods.
        """
        if not self.cursor:
            raise RuntimeError("Oracle cursor is not available.")
        if isinstance(params, list):
            params = tuple(params)
        
        query = shared_db._translate_query(query)
        try:
            await self.cursor.execute(query, params)
        except Exception as e:
            logging.getLogger(__name__).error("Oracle Execution Error: %s", e)
            raise e
        return self

    async def fetchone(self):
        if not self.cursor:
            return None
        try:
            row = await self.cursor.fetchone()
            if not row: return None
            cols = [d[0].lower() for d in self.cursor.description] if self.cursor.description else []
            return DBRow(cols, row)
        except Exception as e:
            print(f"Fetchone error: {e}")
            return None

    async def fetchall(self):
        if not self.cursor:
            return []
        try:
            rows = await self.cursor.fetchall()
            if not rows: return []
            cols = [d[0].lower() for d in self.cursor.description] if self.cursor.description else []
            return [DBRow(cols, row) for row in rows]
        except Exception as e:
            print(f"Fetchall error: {e}")
            return []

    async def close(self):
        cursor, self.cursor = self.cursor, None
        owner = self._owner
        if owner is not None:
            try:
                owner._open_cursors.remove(self)
            except ValueError:
                pass
        if cursor:
            try:
                await cursor.close()
            except Exception as e:
                print(f"Oracle cursor close error: {e}")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

class AsyncOracleConnection:
    def __init__(self, conn, pool):
        self.conn = conn
        self.pool = pool
        self._open_cursors = []
            
    def cursor(self):
        if not self.conn:
            return None
        cur = AsyncOracleCursor(self.conn.cursor())
        cur._owner = self
        self._open_cursors.append(cur)
        return cur
        
    async def commit(self):
        if self.conn:
            await self.conn.commit()

    async def execute(self, query, params=()):
        c = self.cursor()
        if not c:
            raise RuntimeError("Database connection not available")
        try:
            await c.execute(query, params)
            return c
        except Exception:
            await c.close()
            raise

    async def fetchone(self, query, params=()):
        c = self.cursor()
        if not c:
            return None
        try:
            await c.execute(query, params)
            return await c.fetchone()
        finally:
            await c.close()

    async def fetchall(self, query, params=()):
        c = self.cursor()
        if not c:
            return []
        try:
            await c.execute(query, params)
            return await c.fetchall()
        finally:
            await c.close()
            
    async def close(self):
        # First clear this connection's open cursors
        for c in list(self._open_cursors):
            try:
                await c.close()
            except Exception as e:
                print(f"Oracle cursor close error (connection cleanup): {e}")
        self._open_cursors.clear()

        # Return the connection to the pool; try rollback first so uncommitted
        # work does not return dirty to the pool (no-op when committed).
        if self.conn and self.pool:
            try:
                await self.conn.rollback()
            except Exception as e:
                print(f"Oracle rollback before pool release error: {e}")
            try:
                await self.pool.release(self.conn)
            except Exception as e:
                print(f"Oracle pool release error: {e}")
            self.conn = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

async def get_db_connection():
    try:
        # The pool object may exist but be closed; ask its real state (prevents DPY-1002).
        # Schema DDL runs only at startup; never attempted on the request path.
        if not shared_db.is_pool_open():
            await shared_db.init(ensure_schema=False)
        conn = await shared_db.pool.acquire()
        return AsyncOracleConnection(conn, shared_db.pool)
    except Exception as e:
        print(f"Oracle Connection Acquire Error: {e}")
        return AsyncOracleConnection(None, None)

# Voice-room setup channel names, resolved from the guild's stored locale.
# The names live in locales/<locale>.json under setup.voice (the same keys the
# bot's quick setup uses) so this module holds no per-language copies; English
# is the fallback whenever the locale row or the locale file cannot be read.
VOICE_SETUP_NAMES_CACHE: Dict[str, Dict[str, str]] = {}
_VOICE_SETUP_NAMES_FALLBACK = {
    "category_name": "\U0001F399\uFE0F Private Rooms",
    "hub_channel_name": "\u2795 Create Room",
}


def _voice_setup_names_for_locale(locale: str) -> Dict[str, str]:
    """Load setup.voice channel names for a locale from locales/<locale>.json (cached)."""
    if locale in VOICE_SETUP_NAMES_CACHE:
        return VOICE_SETUP_NAMES_CACHE[locale]
    names = dict(_VOICE_SETUP_NAMES_FALLBACK)
    try:
        path = Path(__file__).resolve().parents[2] / "locales" / f"{locale}.json"
        voice = json.loads(path.read_text(encoding="utf-8"))["setup"]["voice"]
        names = {
            "category_name": voice["category_name"],
            "hub_channel_name": voice["hub_channel_name"],
        }
    except Exception:
        names = dict(_VOICE_SETUP_NAMES_FALLBACK)
    VOICE_SETUP_NAMES_CACHE[locale] = names
    return names


async def _resolve_voice_setup_names(guild_id: str) -> Dict[str, str]:
    """Resolve created channel names from the guild's stored locale; English on any failure."""
    locale = None
    conn = None
    try:
        conn = await get_db_connection()
        if conn:
            locale = await _read_guild_language(conn.cursor(), guild_id)
    except Exception:
        locale = None
    finally:
        if conn:
            try:
                await conn.close()
            except Exception:
                pass
    if locale not in SUPPORTED_GUILD_LANGUAGES:
        locale = "en"
    return _voice_setup_names_for_locale(locale)


@app.post("/api/settings/oda-kurulum/{guild_id}")
async def setup_private_voice(guild_id: str, _: dict = Depends(verify_write_access)):
    headers = {
        "Authorization": f"Bot {DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    voice_names = await _resolve_voice_setup_names(guild_id)

    # 1. Create the category
    res_cat = requests.post(
        f"https://discord.com/api/v10/guilds/{guild_id}/channels",
        headers=headers,
        json={"name": voice_names["category_name"], "type": 4}, # 4 is category
        timeout=5
    )
    if res_cat.status_code != 201:
        raise HTTPException(status_code=400, detail="The category could not be created. Check the bot's permissions.")
    cat_data = res_cat.json()
    category_id = cat_data["id"]
    
    # 2. Create the hub channel
    res_vc = requests.post(
        f"https://discord.com/api/v10/guilds/{guild_id}/channels",
        headers=headers,
        json={"name": voice_names["hub_channel_name"], "type": 2, "parent_id": category_id},
        timeout=5
    )
    if res_vc.status_code != 201:
        raise HTTPException(status_code=400, detail="The voice channel could not be created.")
    vc_data = res_vc.json()
    hub_id = vc_data["id"]
    
    # 3. DB'ye kaydet
    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute(
                "INSERT INTO private_voice_hubs (guild_id, hub_id, category_id) VALUES (?, ?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET hub_id=excluded.hub_id, category_id=excluded.category_id",
                (guild_id, str(hub_id), str(category_id))
            )
            await user_conn.commit()
        finally:
            await user_conn.close()
            
    return {"status": "success", "hub_id": hub_id, "category_id": category_id}

@app.delete("/api/settings/oda-kurulum/{guild_id}")
async def delete_private_voice(guild_id: str, _: dict = Depends(verify_write_access)):
    # 1) Fetch the existing DB rows so the Discord channels can be deleted too
    user_conn = await get_db_connection()
    hub_id = None
    category_id = None
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute("SELECT hub_id, category_id FROM private_voice_hubs WHERE guild_id = ?", (guild_id,))
            row = await c.fetchone()
            if row:
                hub_id, category_id = row["hub_id"], row["category_id"]
            await c.execute("DELETE FROM private_voice_hubs WHERE guild_id = ?", (guild_id,))
            await user_conn.commit()
        finally:
            await user_conn.close()
            
    # 2) Delete the channels via the Discord API (when present)
    headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
    try:
        if hub_id:
            requests.delete(f"https://discord.com/api/v10/channels/{hub_id}", headers=headers, timeout=5)
        if category_id:
            requests.delete(f"https://discord.com/api/v10/channels/{category_id}", headers=headers, timeout=5)
    except Exception as e:
        print(f"Error while deleting channels via Discord: {e}")
        
    return {"status": "success"}

# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Global & Multi-Guild (V2) - OAuth2
# ---------------------------------------------------------------------------

import requests

async def fetch_kumiho_db_data():
    conn = None
    try:
        conn = await get_db_connection()
        if not conn or not conn.conn: return set(), {}
        cur = conn.cursor()
        await cur.execute("SELECT guild_id FROM log_settings")
        kumiho_guilds = {str(row["guild_id"]) for row in await cur.fetchall()}
        
        await cur.execute("SELECT guild_id, role_id FROM role_permissions")
        mod_roles = {}
        for row in await cur.fetchall():
            g_id = str(row["guild_id"])
            r_id = str(row["role_id"])
            if g_id not in mod_roles:
                mod_roles[g_id] = set()
            mod_roles[g_id].add(r_id)
        return kumiho_guilds, mod_roles
    except Exception as e:
        print(f"DB Error fetching permissions: {e}")
        return set(), {}
    finally:
        if conn is not None:
            await conn.close()


async def resolve_allowed_guilds(session, user_info, user_guilds):
    """Guilds to list in the panel: only guilds the bot is a member of.

    The bot's guild list is fetched with the bot token; when that fails,
    the DB log_settings guild list is used. When neither is available
    (DB + bot unreachable), no filter is applied to avoid locking the
    panel out. The bot owner also sees bot guilds they are not a member of.
    """
    OWNER_ID = os.getenv("OWNER_ID")
    is_bot_owner = str(user_info["id"]) == str(OWNER_ID)
    bot_token = os.getenv("DISCORD_TOKEN")

    kumiho_guilds, mod_roles = await fetch_kumiho_db_data()

    bot_guilds = {}
    if bot_token:
        try:
            headers_bot = {"Authorization": f"Bot {bot_token}"}
            async with session.get("https://discord.com/api/v10/users/@me/guilds", headers=headers_bot, timeout=10) as res_bot_guilds:
                if res_bot_guilds.status == 200:
                    bot_guilds = {str(g["id"]): g for g in await res_bot_guilds.json()}
        except Exception as e:
            print(f"Bot guilds fetch error: {e}")

    eligible = set(bot_guilds) if bot_guilds else (kumiho_guilds or None)

    candidates = {str(g["id"]): g for g in user_guilds}
    if is_bot_owner:
        for gid, g in bot_guilds.items():
            candidates.setdefault(gid, g)

    allowed_guilds = []
    owned_guilds = []
    formatted_guilds = []
    for g_id, g in candidates.items():
        if eligible is not None and g_id not in eligible:
            continue
        perms = int(g.get("permissions", 0))
        is_owner = g.get("owner", False)
        has_access = False
        if is_bot_owner or is_owner or (perms & 0x20) == 0x20 or (perms & 0x8) == 0x8:
            has_access = True
        elif g_id in mod_roles and bot_token:
            try:
                member_url = f"https://discord.com/api/v10/guilds/{g_id}/members/{user_info['id']}"
                headers_bot = {"Authorization": f"Bot {bot_token}"}
                async with session.get(member_url, headers=headers_bot, timeout=5) as m_res:
                    if m_res.status == 200:
                        member_data = await m_res.json()
                        user_roles = set(member_data.get("roles", []))
                        if user_roles.intersection(mod_roles[g_id]):
                            has_access = True
            except Exception as e:
                print(f"Error fetching member roles for {g_id}: {e}")
        if has_access:
            allowed_guilds.append(g_id)
            if is_owner or is_bot_owner:
                owned_guilds.append(g_id)
            icon_url = f"https://cdn.discordapp.com/icons/{g_id}/{g['icon']}.png" if g.get("icon") else None
            formatted_guilds.append({"id": g_id, "name": g["name"], "icon": icon_url})
    return allowed_guilds, owned_guilds, formatted_guilds


@app.post("/api/auth/discord/callback")
async def discord_callback(request: Request):
    data = await request.json()
    code = data.get("code")
    redirect_uri = data.get("redirect_uri") or DISCORD_REDIRECT_URI
    code_verifier = data.get("code_verifier")
    
    if not code:
        raise HTTPException(status_code=400, detail="Code is missing.")
        
    token_url = "https://discord.com/api/oauth2/token"
    token_data = {
        "client_id": DISCORD_CLIENT_ID,
        "client_secret": DISCORD_CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri
    }
    if code_verifier:
        token_data["code_verifier"] = code_verifier
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "DiscordBot (https://github.com/kumiho, 1.0)"
    }
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(token_url, data=token_data, headers=headers, timeout=10) as res:
                if res.status != 200:
                    err_text = await res.text()
                    logger.error("Discord token hatasi status=%s body=%s", res.status, err_text)
                    raise HTTPException(status_code=400, detail="Discord authorization error. Please try again.")
                auth_response = await res.json()
        except HTTPException:
            raise
        except Exception:
            logger.exception("Discord yetkilendirme hatasi (Baglanti)")
            raise HTTPException(status_code=400, detail="Discord authorization error. Please try again.")
            
        access_token = auth_response.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Access token could not be obtained.")
            
        headers_auth = {
            "Authorization": f"Bearer {access_token}",
            "User-Agent": "DiscordBot (https://github.com/kumiho, 1.0)"
        }
        
        # Get User Info
        try:
            async with session.get("https://discord.com/api/v10/users/@me", headers=headers_auth, timeout=10) as res_user:
                if res_user.status != 200:
                    raise HTTPException(status_code=400, detail="User information could not be obtained.")
                user_info = await res_user.json()
        except Exception:
            raise HTTPException(status_code=400, detail="User information could not be obtained (connection error).")
            
        # Get User Guilds
        try:
            async with session.get("https://discord.com/api/v10/users/@me/guilds", headers=headers_auth, timeout=10) as res_guilds:
                if res_guilds.status != 200:
                    raise HTTPException(status_code=400, detail="Server information could not be obtained.")
                guilds_data = await res_guilds.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Server information could not be obtained.")
            
        allowed_guilds, owned_guilds, formatted_guilds = await resolve_allowed_guilds(session, user_info, guilds_data)
        
        # Generate local JWTs
        access_payload = {
            "type": "access",
            "user_id": user_info["id"],
            "username": user_info.get("username"),
            "allowed_guilds": allowed_guilds,
            "owned_guilds": owned_guilds,
            "guilds_data": formatted_guilds,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=15)
        }
        local_token = jwt.encode(access_payload, JWT_SECRET, algorithm="HS256")
        # Discord refresh_token/expires_in saklanir (web_sessions, sifreli; yoksa bellek fallback).
        now = datetime.now(timezone.utc)
        sid = uuid.uuid4().hex
        session_exp = now + REFRESH_TOKEN_TTL
        access_exp = now + timedelta(seconds=int(auth_response.get("expires_in") or 604800))
        await _persist_web_session(
            sid, user_info["id"], access_token,
            auth_response.get("refresh_token"), access_exp, session_exp,
        )
        local_refresh = _issue_refresh_token(user_info["id"], sid=sid, exp=session_exp)

        response = JSONResponse({"status": "success", "token": local_token, "user": user_info})
        _set_refresh_cookie(response, local_refresh)
        return response

async def _discord_refresh_grant(discord_refresh_token):
    """Discord refresh_token grant'i -> (access, refresh, expires_in) veya None."""
    token_data = {
        "client_id": DISCORD_CLIENT_ID,
        "client_secret": DISCORD_CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": discord_refresh_token,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "DiscordBot (https://github.com/kumiho, 1.0)"
    }
    async with aiohttp.ClientSession() as session:
        async with session.post("https://discord.com/api/oauth2/token", data=token_data, headers=headers, timeout=10) as res:
            if res.status != 200:
                logger.warning("Discord refresh grant reddedildi status=%s", res.status)
                return None
            data = await res.json()
    if not data.get("access_token"):
        return None
    return data["access_token"], data.get("refresh_token"), int(data.get("expires_in") or 604800)


@app.post("/api/auth/refresh")
async def refresh_token_endpoint(request: Request):
    _require_refresh_csrf_header(request)
    payload = _decode_refresh_cookie(request)
    sid = payload.get("sid")
    try:
        sess = await _load_web_session(sid)
        if not sess or str(sess.get("user_id")) != str(payload.get("user_id")):
            raise HTTPException(status_code=401, detail="Session not found.")
        discord_token = sess.get("access_token")
        now = datetime.now(timezone.utc)
        access_exp = sess.get("access_expires_at")
        if access_exp is None or access_exp <= now + timedelta(seconds=60):
            # Access token doldu/yaklasiyor: sakli Discord refresh_token ile yenile.
            if not sess.get("discord_refresh_token"):
                raise HTTPException(status_code=401, detail="Discord session has expired.")
            granted = await _discord_refresh_grant(sess["discord_refresh_token"])
            if not granted:
                raise HTTPException(status_code=401, detail="Discord session has expired.")
            new_access, new_refresh, expires_in = granted
            new_access_exp = now + timedelta(seconds=expires_in)
            updated = await _update_web_session_tokens(
                sid, sess, new_access, new_refresh or sess["discord_refresh_token"],
                new_access_exp, now + REFRESH_TOKEN_TTL,
            )
            if not updated:
                # Rotation yarisini baska istek kazandi: guncel satiri yeniden oku.
                sess = await _load_web_session(sid)
                if not sess or not sess.get("access_token"):
                    raise HTTPException(status_code=401, detail="Discord session has expired.")
                discord_token = sess["access_token"]
                if sess.get("access_expires_at") and sess["access_expires_at"] <= now + timedelta(seconds=60):
                    raise HTTPException(status_code=401, detail="Discord session has expired.")
            else:
                discord_token = new_access
                sess = {**sess, "access_token": new_access,
                        "discord_refresh_token": new_refresh or sess["discord_refresh_token"],
                        "access_expires_at": new_access_exp}
        if not discord_token:
            raise HTTPException(status_code=401, detail="Discord token missing.")

        headers_auth = {
            "Authorization": f"Bearer {discord_token}",
            "User-Agent": "DiscordBot (https://github.com/kumiho, 1.0)"
        }

        async with aiohttp.ClientSession() as session:
            # User info
            async with session.get("https://discord.com/api/v10/users/@me", headers=headers_auth, timeout=10) as res_user:
                if res_user.status != 200:
                    raise HTTPException(status_code=401, detail="Discord session has expired.")
                user_info = await res_user.json()

            # Sunucu Bilgisi
            async with session.get("https://discord.com/api/v10/users/@me/guilds", headers=headers_auth, timeout=10) as res_guilds:
                if res_guilds.status != 200:
                    raise HTTPException(status_code=401, detail="Discord servers could not be obtained.")
                guilds_data = await res_guilds.json()

            allowed_guilds, owned_guilds, formatted_guilds = await resolve_allowed_guilds(session, user_info, guilds_data)

        # Yeni tokenlar
        access_payload = {
            "type": "access",
            "user_id": user_info["id"],
            "username": user_info.get("username"),
            "allowed_guilds": allowed_guilds,
            "owned_guilds": owned_guilds,
            "guilds_data": formatted_guilds,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=15)
        }

        # Refresh JWT ayni sid ile yenilenir (suresi uzar); Discord tokeni
        # payload'a yazilmaz, yalnizca HttpOnly cookie ile doner.
        local_token = jwt.encode(access_payload, JWT_SECRET, algorithm="HS256")
        session_exp = datetime.now(timezone.utc) + REFRESH_TOKEN_TTL
        local_refresh = _issue_refresh_token(user_info["id"], sid=sid, exp=session_exp)
        await _touch_web_session(sid, sess, session_exp)

        response = JSONResponse({"status": "success", "token": local_token, "user": user_info})
        _set_refresh_cookie(response, local_refresh)
        return response
    except HTTPException:
        raise
    except Exception:
        logger.exception("Refresh token dogrulama hatasi")
        raise HTTPException(status_code=401, detail="Refresh token is invalid or expired.")


@app.post("/api/auth/logout")
async def logout_endpoint(request: Request):
    _require_refresh_csrf_header(request)
    try:
        payload = _decode_refresh_cookie(request)
        await _delete_web_session(payload.get("sid"))
    except HTTPException:
        pass  # Cookie bozuk/yoksa da temizle; logout idempotent.
    response = JSONResponse({"status": "success"})
    _clear_refresh_cookie(response)
    return response


@app.get("/api/global_stats")
async def get_global_stats():
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return {"total_guilds": 0, "total_users": 0}
            
        cursor = conn.cursor()
        try:
            await cursor.execute("SELECT COUNT(DISTINCT guild_id) as c FROM channel_cache")
            row = await cursor.fetchone()
            guilds_in_db = row["c"] if row else 0
        except Exception as e:
            logger.error(f"Error fetching guilds_in_db: {e}", exc_info=True)
            guilds_in_db = 0
        
        try:
            await cursor.execute("SELECT COUNT(*) as c FROM user_cache")
            row = await cursor.fetchone()
            total_users = row["c"] if row else 0
        except Exception as e:
            logger.error(f"Error fetching total_users: {e}", exc_info=True)
            total_users = 0
            
        return {"total_guilds": guilds_in_db, "total_users": total_users}

@app.get("/api/guilds")
async def get_guilds(payload: dict = Depends(verify_token)):
    # Return the guilds the user is authorized for, straight from the JWT
    return {"guilds": payload.get("guilds_data", [])}

@app.get("/api/stats/{guild_id}")
async def get_guild_stats(guild_id: str, payload: dict = Depends(verify_guild_access)):
    guild_permission = payload.get("guild_permission", "read")
    total_logs = 0
    total_warns = 0
    total_admin_actions = 0
    recent_logs = []
    top_channels = []

    try:
        conn = await asyncio.wait_for(get_db_connection(), timeout=STATS_PERMISSION_DB_TIMEOUT_SECONDS)
    except Exception:
        logger.warning("stats: no Oracle connection (acquire timed out)")
        conn = None
    if not conn or not getattr(conn, "conn", None):
        logger.warning("stats: no Oracle connection")
        return {
            "total_logs": 0,
            "total_warns": 0,
            "total_admin_actions": 0,
            "recent_logs": [],
            "top_channels": [],
            "guild_permission": guild_permission,
        }

    async def _run_queries():
        nonlocal total_logs, total_warns, total_admin_actions, recent_logs, top_channels
        c = conn.cursor()

        # Note: a named bind (:1) is used; same connection path as the logs endpoint.
        await c.execute("SELECT COUNT(*) as c FROM db_event_logs WHERE guild_id = :1", (guild_id,))
        row = await c.fetchone()
        total_event_logs = row["c"] if row else 0

        await c.execute("SELECT COUNT(*) as c FROM admin_events WHERE guild_id = :1", (guild_id,))
        row = await c.fetchone()
        total_admin_actions = row["c"] if row else 0

        total_logs = total_event_logs + total_admin_actions

        await c.execute("SELECT COUNT(*) as c FROM warns WHERE guild_id = :1", (guild_id,))
        row = await c.fetchone()
        total_warns = row["c"] if row else 0

        # Community analytics (G17): busiest channels by counted
        # messages. Wrapped on its own so an older database without
        # channel_message_stats yet degrades to an empty list instead
        # of failing the whole stats payload.
        top_channels = []
        try:
            await c.execute(
                "SELECT channel_id, SUM(message_count) AS total "
                "FROM channel_message_stats WHERE guild_id = :1 "
                "GROUP BY channel_id ORDER BY total DESC FETCH FIRST 5 ROWS ONLY",
                (guild_id,),
            )
            for r in await c.fetchall():
                r_dict = dict(r)
                top_channels.append(
                    {
                        "channel_id": str(r_dict.get("channel_id", "")),
                        "total": int(r_dict.get("total") or 0),
                    }
                )
        except Exception as channels_exc:
            logger.warning(f"stats: top_channels unavailable: {channels_exc}")

        union_query = """
            SELECT * FROM (
                SELECT
                    e.log_id as id,
                    'general' as source,
                    e.event_type,
                    e.user_id,
                    e.details,
                    NVL(TO_CHAR(e.timestamp, 'YYYY-MM-DD" "HH24:MI:SS"Z"'), TO_CHAR(SYSTIMESTAMP, 'YYYY-MM-DD" "HH24:MI:SS"Z"')) as timestamp,
                    e.timestamp as raw_ts,
                    u.username,
                    u.avatar_url
                FROM db_event_logs e
                LEFT JOIN user_cache u ON e.user_id = u.user_id
                WHERE e.guild_id = :1

                UNION ALL

                SELECT
                    e.event_id as id,
                    'admin' as source,
                    e.action_type as event_type,
                    e.admin_id as user_id,
                    e.reason as details,
                    NVL(TO_CHAR(e.timestamp, 'YYYY-MM-DD" "HH24:MI:SS"Z"'), TO_CHAR(SYSTIMESTAMP, 'YYYY-MM-DD" "HH24:MI:SS"Z"')) as timestamp,
                    e.timestamp as raw_ts,
                    u.username,
                    u.avatar_url
                FROM admin_events e
                LEFT JOIN user_cache u ON e.admin_id = u.user_id
                WHERE e.guild_id = :2
            )
            ORDER BY raw_ts DESC NULLS LAST
            FETCH FIRST 6 ROWS ONLY
        """
        await c.execute(union_query, (guild_id, guild_id))
        raw_rows = await c.fetchall()
        for r in raw_rows:
            r_dict = dict(r)
            if "raw_ts" in r_dict:
                del r_dict["raw_ts"]
            if r_dict.get("details"):
                try:
                    d_obj = json.loads(r_dict["details"])
                    if not r_dict.get("username") and isinstance(d_obj, dict) and "username" in d_obj:
                        r_dict["username"] = d_obj["username"]
                    if not r_dict.get("avatar_url") and isinstance(d_obj, dict) and "avatar_url" in d_obj:
                        r_dict["avatar_url"] = d_obj["avatar_url"]
                    if isinstance(d_obj, dict) and "text" in d_obj:
                        r_dict["details_text"] = d_obj["text"]
                except Exception:
                    pass
            recent_logs.append(r_dict)

    try:
        await asyncio.wait_for(_run_queries(), timeout=STATS_PERMISSION_DB_TIMEOUT_SECONDS)
    except Exception as e:
        logger.error(f"Error in get_guild_stats: {e}", exc_info=True)
    finally:
        try:
            await asyncio.wait_for(conn.close(), timeout=STATS_PERMISSION_DB_TIMEOUT_SECONDS)
        except Exception:
            pass

    return {
        "total_logs": total_logs,
        "total_warns": total_warns,
        "total_admin_actions": total_admin_actions,
        "recent_logs": recent_logs,
        "top_channels": top_channels,
        "guild_permission": guild_permission,
    }


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------

@app.get("/api/users/{guild_id}/{user_id}/roles")
async def get_user_current_roles(guild_id: str, user_id: str, _: dict = Depends(verify_guild_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return {"roles": []}
        cur = conn.cursor()
        await cur.execute(
            "SELECT role_id, role_name FROM user_current_roles WHERE guild_id=? AND user_id=?", 
            (guild_id, user_id)
        )
        roles = [dict(row) for row in await cur.fetchall()]
        return {"roles": roles}

@app.get("/api/logs/{guild_id}")
async def get_guild_logs(guild_id: str, limit: int = 2000, start_time: int = None, end_time: int = None, _: dict = Depends(verify_guild_access)):
    """
    Fetches one guild's logs from the db_event_logs and admin_events
    tables over a single optimized Oracle connection.
    """
    logs = []

    # Tarih filtresi
    date_filter_user = ""
    date_filter_admin = ""
    params_user = [guild_id]
    params_admin = [guild_id]

    if start_time and end_time:
        import datetime
        start_dt = datetime.datetime.fromtimestamp(start_time / 1000.0, tz=datetime.timezone.utc)
        end_dt = datetime.datetime.fromtimestamp(end_time / 1000.0, tz=datetime.timezone.utc)

        start_str = start_dt.strftime('%Y-%m-%d %H:%M:%S')
        end_str = end_dt.strftime('%Y-%m-%d %H:%M:%S')

        date_filter_user = "AND e.timestamp >= TO_TIMESTAMP(:2, 'YYYY-MM-DD HH24:MI:SS') AND e.timestamp <= TO_TIMESTAMP(:3, 'YYYY-MM-DD HH24:MI:SS')"
        date_filter_admin = "AND e.timestamp >= TO_TIMESTAMP(:2, 'YYYY-MM-DD HH24:MI:SS') AND e.timestamp <= TO_TIMESTAMP(:3, 'YYYY-MM-DD HH24:MI:SS')"

        params_user.extend([start_str, end_str])
        params_admin.extend([start_str, end_str])
        # Safe, smooth performance limit
        limit = min(limit if limit > 0 else 5000, 10000)
    else:
        limit = min(limit if limit > 0 else 2000, 5000)

    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return {"guild_id": guild_id, "logs": []}

        cursor = conn.cursor()

        # 1. db_event_logs
        try:
            query_user = f"""
            SELECT
                e.log_id as id,
                'general' as source,
                e.event_type,
                e.user_id,
                e.details,
                NVL(TO_CHAR(e.timestamp, 'YYYY-MM-DD"T"HH24:MI:SS"Z"'), TO_CHAR(SYSTIMESTAMP, 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) as timestamp,
                e.channel_id,
                u.username,
                u.avatar_url,
                c.channel_name,
                CASE WHEN c.channel_id IS NULL THEN 1 ELSE 0 END as channel_cache_missing,
                CASE WHEN c.channel_id IS NOT NULL AND c.deleted_at IS NOT NULL THEN 1 ELSE 0 END as channel_deleted,
                r.role_name
            FROM db_event_logs e
            LEFT JOIN user_cache u ON e.user_id = u.user_id
            LEFT JOIN channel_cache c ON e.channel_id = c.channel_id
            LEFT JOIN roles r ON e.channel_id = r.role_id AND e.guild_id = r.guild_id
            WHERE e.guild_id = :1 {date_filter_user}
            ORDER BY e.timestamp DESC NULLS LAST FETCH FIRST {limit} ROWS ONLY
            """
            try:
                await cursor.execute(query_user, tuple(params_user))
            except Exception:
                # deleted_at column not present yet (pre-deploy schema): fetch without the flag
                query_user_legacy = query_user.replace(
                    "CASE WHEN c.channel_id IS NOT NULL AND c.deleted_at IS NOT NULL THEN 1 ELSE 0 END as channel_deleted",
                    "0 as channel_deleted",
                )
                await cursor.execute(query_user_legacy, tuple(params_user))
            rows = await cursor.fetchall()
            import json
            for r in rows:
                r_dict = dict(r)
                try:
                    details_obj = json.loads(r_dict["details"])
                    r_dict["details_obj"] = details_obj
                    if "text" in details_obj:
                        r_dict["details"] = details_obj["text"]
                    if "role_id" in details_obj:
                        r_dict["role_id"] = details_obj["role_id"]
                    if "role_name" in details_obj:
                        r_dict["role_name"] = details_obj["role_name"]
                    # COALESCE(c.channel_name, details snapshot): when the cache row is
                    # missing (historical hard-delete), use the name embedded in the log.
                    if not r_dict.get("channel_name") and details_obj.get("channel_name"):
                        r_dict["channel_name"] = details_obj["channel_name"]
                        if r_dict.get("channel_id") and r_dict.get("channel_cache_missing"):
                            # Ad snapshot'tan geldi, cache'de satir yok -> silinmis say
                            # (satir var ama adi bos ise aktif sayilir, yanlis etiket yok)
                            r_dict["channel_deleted"] = 1
                except Exception:
                    r_dict["details_obj"] = None
                r_dict.pop("channel_cache_missing", None)
                r_dict["channel_deleted"] = int(r_dict.get("channel_deleted") or 0)
                logs.append(r_dict)
        except Exception as e:
            logger.error("db_event_logs read error: %s", e, exc_info=True)

        # 2. admin_events
        try:
            query_admin = f"""
            SELECT
                e.event_id as id,
                'admin' as source,
                e.action_type as event_type,
                e.admin_id as user_id,
                e.admin_id as admin_id,
                e.reason as details,
                NVL(TO_CHAR(e.timestamp, 'YYYY-MM-DD"T"HH24:MI:SS"Z"'), TO_CHAR(SYSTIMESTAMP, 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) as timestamp,
                e.target_id as channel_id,
                u.username,
                u.avatar_url,
                COALESCE(t_u.username, t_c.channel_name, t_r.role_name, e.target_id) as target_name,
                t_c.channel_name,
                CASE WHEN t_c.channel_id IS NOT NULL AND t_c.deleted_at IS NOT NULL THEN 1 ELSE 0 END as channel_deleted,
                NULL as role_name
            FROM admin_events e
            LEFT JOIN user_cache u ON e.admin_id = u.user_id
            LEFT JOIN user_cache t_u ON e.target_id = t_u.user_id
            LEFT JOIN channel_cache t_c ON e.target_id = t_c.channel_id
            LEFT JOIN roles t_r ON e.target_id = t_r.role_id AND t_r.guild_id = e.guild_id
            WHERE e.guild_id = :1 {date_filter_admin}
            ORDER BY e.timestamp DESC NULLS LAST FETCH FIRST {limit} ROWS ONLY
            """
            try:
                await cursor.execute(query_admin, tuple(params_admin))
            except Exception:
                # deleted_at column not present yet: fetch without the flag (the general-segment pattern)
                query_admin_legacy = query_admin.replace(
                    "CASE WHEN t_c.channel_id IS NOT NULL AND t_c.deleted_at IS NOT NULL THEN 1 ELSE 0 END as channel_deleted",
                    "0 as channel_deleted",
                )
                await cursor.execute(query_admin_legacy, tuple(params_admin))
            admin_logs = await cursor.fetchall()
            for al in admin_logs:
                al_dict = dict(al)
                target = al_dict.pop('target_name')
                reason = al_dict['details']
                al_dict["details"] = f"Target: {target} | Reason: {reason}"
                al_dict["details_obj"] = None
                al_dict["channel_deleted"] = int(al_dict.get("channel_deleted") or 0)
                logs.append(al_dict)
        except Exception as e:
            logger.error("admin_events read error: %s", e, exc_info=True)

    logs.sort(key=lambda x: x["timestamp"], reverse=True)
    return {"guild_id": guild_id, "logs": logs[:limit]}



# ---------------------------------------------------------------------------
# Channels  [NEW]
# ---------------------------------------------------------------------------

# Discord channel types that can receive the verification button message:
# 0 = text, 5 = announcement/news (mirrors get_discord_channels_live below).
# Voice (2), category (4), forum (15) and threads cannot host it -- picking
# one silently fail-opens every join (persona P24 F4). Unknown (None, legacy
# cache rows written before channel_type existed) is kept until the next
# bot resync stamps a type; known non-text types are excluded.
TEXT_CAPABLE_CHANNEL_TYPES = frozenset({0, 5})


def is_text_capable_channel_type(value) -> bool:
    if value is None or value == "":
        return True
    try:
        return int(value) in TEXT_CAPABLE_CHANNEL_TYPES
    except (TypeError, ValueError):
        return True


def _channel_row_dict(row) -> dict:
    if isinstance(row, dict):
        out = dict(row)
    elif isinstance(row, (tuple, list)):
        out = {"channel_id": row[0], "channel_name": row[1]}
        if len(row) > 2:
            out["channel_type"] = row[2]
    else:
        try:
            out = dict(row)
        except Exception:
            out = {}
            for key in ("channel_id", "channel_name", "channel_type"):
                try:
                    out[key] = row[key]
                except Exception:
                    pass
    out.setdefault("channel_type", None)
    return out


def filter_text_capable_channels(rows) -> list:
    return [r for r in (_channel_row_dict(row) for row in rows or ())
            if is_text_capable_channel_type(r.get("channel_type"))]


@app.get("/api/channels/{guild_id}")
async def get_channels(guild_id: str, _: dict = Depends(verify_guild_access)):
    """
    Returns all of a guild's channels from the channel_cache table.
    The DiscordSettings dropdown uses this list.
    Returns an empty list when the bot is offline or channels are not cached yet.
    """
    channels = []
    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()
            try:
                await c.execute(
                    "SELECT channel_id, channel_name, channel_type FROM channel_cache WHERE guild_id = ? AND deleted_at IS NULL ORDER BY channel_name ASC",
                    (guild_id,)
                )
            except Exception:
                # deleted_at/channel_type column not present yet (pre-deploy schema): fetch unfiltered
                await c.execute(
                    "SELECT channel_id, channel_name FROM channel_cache WHERE guild_id = ? ORDER BY channel_name ASC",
                    (guild_id,)
                )
            channels = await c.fetchall()
        except Exception:
            logger.exception("Channels could not be read guild_id=%s", guild_id)
        finally:
            await user_conn.close()
    normalized = [
        r for r in (_channel_row_dict(row) for row in channels)
        if r.get("channel_name") != "___hidden___"
    ]
    return {"guild_id": guild_id, "channels": normalized,
            "text_capable_channels": filter_text_capable_channels(normalized)}


@app.get("/api/discord-channels/{guild_id}")
def get_discord_channels_live(guild_id: str, _: dict = Depends(verify_guild_access)):
    """
    Fetches all live channels and categories via the Discord REST API.
    """
    if not DISCORD_TOKEN:
        return {"error": "DISCORD_TOKEN not found."}
    
    headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
    import requests
    try:
        res = requests.get(f"https://discord.com/api/v10/guilds/{guild_id}/channels", headers=headers, timeout=5)

        if res.status_code != 200:
            return {"error": f"Discord API Error: {res.status_code}"}

        channels = res.json()
        # Split by type: Type 4 = Category, Type 2 = Voice, Type 0 = Text, etc.
        categories = [{"id": c["id"], "name": c["name"]} for c in channels if c["type"] == 4]
        voice_channels = [{"id": c["id"], "name": c["name"], "parent_id": c.get("parent_id")} for c in channels if c["type"] == 2]
        text_channels = [{"channel_id": c["id"], "channel_name": c["name"], "parent_id": c.get("parent_id")} for c in channels if c["type"] == 0 or c["type"] == 5]
    except Exception:
        logger.exception("Discord kanallari alinamadi guild_id=%s", guild_id)
        return {"error": "Channels could not be obtained. Please try again later."}

    return {
        "guild_id": guild_id,
        "categories": categories,
        "voice_channels": voice_channels,
        "text_channels": text_channels,
        "channels": text_channels # for compatibility with old get_channels
    }

@app.get("/api/voice_rooms/{channel_id}")
async def get_voice_room_live(channel_id: str, _: dict = Depends(verify_token)):
    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute("SELECT live_data FROM private_voice_rooms WHERE channel_id = ?", (channel_id,))
            row = await c.fetchone()
            if row and row["live_data"]:
                return json.loads(row["live_data"])
            else:
                return {"error": "The room is not active or has been deleted."}
        except Exception:
            logger.exception("Voice room bilgisi alinamadi channel_id=%s", channel_id)
            return {"error": "Room information could not be obtained. Please try again later."}
        finally:
            await user_conn.close()
    return {"error": "DB_CONNECTION_FAILED"}

@app.get("/api/voice_settings/{user_id}")
async def get_user_voice_settings(user_id: str, payload: dict = Depends(verify_token)):
    if payload.get("user_id") != user_id:
        return {"error": "Unauthorized request."}
        
    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute("SELECT room_name, user_limit, bitrate, is_locked, is_hidden FROM private_voice_settings WHERE user_id = ?", (user_id,))
            row = await c.fetchone()
            if row:
                return {
                    "room_name": row["room_name"],
                    "user_limit": row["user_limit"],
                    "bitrate": row["bitrate"],
                    "is_locked": bool(row["is_locked"]),
                    "is_hidden": bool(row["is_hidden"])
                }
            else:
                return {"error": "Settings not found."}
        except Exception:
            logger.exception("Kullanici voice ayarlari alinamadi user_id=%s", user_id)
            return {"error": "Voice settings could not be obtained. Please try again later."}
        finally:
            await user_conn.close()
    return {"error": "DB_CONNECTION_FAILED"}

@app.patch("/api/voice_settings/{user_id}")
async def update_user_voice_settings(user_id: str, settings: PrivateVoiceSettingsUpdate, guild_id: Optional[str] = None, payload: dict = Depends(verify_token)):
    if payload.get("user_id") != user_id:
        return {"error": "Unauthorized request."}
        
    user_conn = await get_db_connection()
    if user_conn:
        try:
            admin_id = payload.get("user_id", "unknown") if payload else "unknown"
            c = user_conn.cursor()
            await c.execute("SELECT room_name, user_limit, bitrate, is_locked, is_hidden FROM private_voice_settings WHERE user_id = ?", (user_id,))
            row = await c.fetchone()
            
            rn = settings.room_name if settings.room_name is not None else (row["room_name"] if row else None)
            ul = settings.user_limit if settings.user_limit is not None else (row["user_limit"] if row else 0)
            br = settings.bitrate if settings.bitrate is not None else (row["bitrate"] if row else 64000)
            il = settings.is_locked if settings.is_locked is not None else (bool(row["is_locked"]) if row else False)
            ih = settings.is_hidden if settings.is_hidden is not None else (bool(row["is_hidden"]) if row else False)

            await c.execute("""
                INSERT INTO private_voice_settings (user_id, room_name, user_limit, bitrate, is_locked, is_hidden)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    room_name=excluded.room_name,
                    user_limit=excluded.user_limit,
                    bitrate=excluded.bitrate,
                    is_locked=excluded.is_locked,
                    is_hidden=excluded.is_hidden
            """, (user_id, rn, ul, br, 1 if il else 0, 1 if ih else 0))
            
            # LOGGING (sustainability)
            if guild_id and admin_id:
                details = f"Update from Admin Panel - Room's new settings: {rn}, Limit: {ul}, Bitrate: {br}, Locked: {il}, Hidden: {ih}"
                
                # Write to the Admin logs
                await c.execute("""
                    INSERT INTO admin_events (guild_id, admin_id, action_type, target_id, reason)
                    VALUES (?, ?, ?, ?, ?)
                """, (guild_id, admin_id, "UPDATE_VOICE_SETTINGS", user_id, details))
                
                # Write to the System logs (so it appears in the room timeline)
                await c.execute("""
                    INSERT INTO db_event_logs (guild_id, event_type, user_id, details)
                    VALUES (?, ?, ?, ?)
                """, (guild_id, "oda_update", user_id, details))
                
            await user_conn.commit()
            return {"success": True}
        except Exception:
            logger.exception("Kullanici voice ayarlari guncellenemedi user_id=%s", user_id)
            return {"error": "Voice settings could not be updated. Please try again later."}
        finally:
            await user_conn.close()
    return {"error": "DB_CONNECTION_FAILED"}

@app.delete("/api/voice_rooms/{channel_id}")
async def delete_voice_room_force(channel_id: str, payload: dict = Depends(verify_token)):
    req_user_id = payload.get("user_id")
    if not req_user_id:
        return {"error": "Unauthorized request."}
        
    user_conn = await get_db_connection()
    is_owner = False
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute("SELECT owner_id FROM private_voice_rooms WHERE channel_id = ?", (channel_id,))
            row = await c.fetchone()
            if row and row["owner_id"] == req_user_id:
                is_owner = True
        except Exception:
            logger.exception("Voice room silme sahiplik kontrolu hatasi channel_id=%s user_id=%s", channel_id, req_user_id)
        finally:
            await user_conn.close()
            
    if not is_owner:
        return {"error": "You do not have permission to delete this room."}

    if not DISCORD_TOKEN:
        return {"error": "DISCORD_TOKEN not found."}
    
    headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
    import requests
    res = requests.delete(f"https://discord.com/api/v10/channels/{channel_id}", headers=headers, timeout=5)
    
    if res.status_code == 200 or res.status_code == 204:
        # DB'den temizle
        user_conn = await get_db_connection()
        if user_conn:
            try:
                c = user_conn.cursor()
                await c.execute("DELETE FROM private_voice_rooms WHERE channel_id = ?", (channel_id,))
                await user_conn.commit()
            except Exception:
                logger.exception("Voice room DB temizleme hatasi channel_id=%s", channel_id)
            finally:
                await user_conn.close()
        return {"success": True, "message": "Room deleted successfully."}
    else:
        return {"error": f"Discord API Error: {res.status_code}"}

@app.post("/api/voice_rooms/{channel_id}/kick/{user_id}")
async def kick_voice_room_user(channel_id: str, user_id: str, payload: dict = Depends(verify_token)):
    req_user_id = payload.get("user_id")
    if not req_user_id:
        return {"error": "Unauthorized request."}
        
    user_conn = await get_db_connection()
    is_owner = False
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute("SELECT owner_id FROM private_voice_rooms WHERE channel_id = ?", (channel_id,))
            row = await c.fetchone()
            if row and row["owner_id"] == req_user_id:
                is_owner = True
        except Exception:
            logger.exception("Voice room atma sahiplik kontrolu hatasi channel_id=%s user_id=%s", channel_id, req_user_id)
        finally:
            await user_conn.close()
            
    if not is_owner:
        return {"error": "You do not have permission to kick users from this room."}

    if not DISCORD_TOKEN:
        return {"error": "DISCORD_TOKEN not found."}
    
    # Disconnecting a user from voice needs the guild, but in Discord we can
    # PATCH the user's voice state with channel_id = null; the endpoint is
    # PATCH /guilds/{guild.id}/members/{user.id}. Getting the channel_id
    # requires the guild. Since we know the room, we can pull the guild
    # from the channel_id:
    import requests
    headers = {"Authorization": f"Bot {DISCORD_TOKEN}", "Content-Type": "application/json"}
    res = requests.get(f"https://discord.com/api/v10/channels/{channel_id}", headers=headers, timeout=5)
    if res.status_code != 200:
        return {"error": "Channel not found."}
    
    guild_id = res.json().get("guild_id")
    if not guild_id:
        return {"error": "Guild id not found."}
        
    kick_res = requests.patch(f"https://discord.com/api/v10/guilds/{guild_id}/members/{user_id}", 
                              json={"channel_id": None}, headers=headers, timeout=5)
    
    if kick_res.status_code == 200 or kick_res.status_code == 204:
        return {"success": True, "message": "User kicked from the room successfully."}
    else:
        logger.error(
            "Voice kick hatasi status=%s body=%s guild_id=%s user_id=%s",
            kick_res.status_code, kick_res.text, guild_id, user_id,
        )
        return {"error": "The user could not be kicked from the room. Please try again later."}

class ManualVoiceSetup(BaseModel):
    category_id: str
    hub_id: str

@app.post("/api/settings/oda-kurulum/manual/{guild_id}")
async def setup_manual_private_voice(guild_id: str, data: ManualVoiceSetup, _: dict = Depends(verify_write_access)):
    """
    Registers an existing category + voice channel picked by the user as the Private Room System.
    """
    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()
            await c.execute(
                "INSERT INTO private_voice_hubs (guild_id, hub_id, category_id) VALUES (?, ?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET hub_id=excluded.hub_id, category_id=excluded.category_id",
                (guild_id, data.hub_id, data.category_id)
            )
            await user_conn.commit()
            return {"success": True, "message": "Room system configured successfully!"}
        except Exception:
            logger.exception("Oda sistemi manuel kurulumu basarisiz guild_id=%s", guild_id)
            return {"error": "The room system could not be configured. Please try again later."}
        finally:
            await user_conn.close()
    return {"error": "DB_CONNECTION_FAILED"}

# ---------------------------------------------------------------------------
# Settings — Toggles + Channels
# ---------------------------------------------------------------------------

class LogSettingsUpdate(BaseModel):
    setting_name: str
    state: str  # 'on' or 'off'


class ChannelSettingUpdate(BaseModel):
    column: str          # e.g. "msg_channel"
    channel_id: Optional[str] = None  # None -> clear the channel


# Sunucu dili (guild default_locale) — bot core/i18n.py SUPPORTED_LOCALES ile ayni.
SUPPORTED_GUILD_LANGUAGES = ("tr", "en", "de", "fr")


def _normalize_guild_language(raw) -> str | None:
    """core/i18n.py normalize deseninin GET tarafi: strip/lower + ilk parca.

    Whitelist indirgemesi YAPILMAZ (depoda 'es' varsa 'es' doner, plan 5.1);
    sadece bos/None -> None. Yazma whitelist'i ayri kontrol edilir.
    """
    if raw is None:
        return None
    code = str(raw).strip().lower()
    code = code.replace("_", "-").split("-", 1)[0].strip()
    return code or None


async def _read_guild_language(cursor, guild_id: str) -> str | None:
    """guild_preferences.default_locale okur; satir yoksa None.

    Hata firlatmaz varsayimi CAGIRANINDIR: tablo yoksa SQL hatasi yukari
    cikar, cagiran kendi try/blogunda None + log'a dondurur.
    """
    await cursor.execute(
        "SELECT default_locale FROM guild_preferences WHERE guild_id = ?",
        (guild_id,),
    )
    row = await cursor.fetchone()
    if row is None:
        return None
    try:
        value = row["default_locale"]
    except (KeyError, IndexError, TypeError):
        value = row[0]
    return _normalize_guild_language(value)


@app.get("/api/settings/{guild_id}")
async def get_log_settings(guild_id: str, _: dict = Depends(verify_guild_access)):
    """
    Returns one guild's toggles (db_log_settings) and Discord channel
    (log_settings) settings together.
    """
    settings = {}
    channels = {}
    language = None

    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()

            # 1) ON/OFF toggles — db_log_settings
            await c.execute("SELECT * FROM db_log_settings WHERE guild_id = ?", (guild_id,))
            row_db = await c.fetchone()
            if row_db:
                for tk in TOGGLE_COLUMNS:
                    val = row_db.get(tk)
                    settings[tk] = "off" if val == 0 else "on"
            else:
                # Absent row == canonical fresh-guild default (on);
                # created rows materialize the same 1s explicitly
                # (core.database.log_row_insert_sql).
                for tk in TOGGLE_COLUMNS:
                    settings[tk] = "on"

            # 2) Discord channel selections — log_settings
            await c.execute("SELECT * FROM log_settings WHERE guild_id = ?", (guild_id,))
            row_ls = await c.fetchone() or {}
            for ck in CHANNEL_COLUMNS:
                channels[ck] = row_ls.get(ck)  # None when no channel is selected

            # 3) Private Voice (Oda Sistemi) durumu
            await c.execute("SELECT hub_id, category_id FROM private_voice_hubs WHERE guild_id = ?", (guild_id,))
            pv_row = await c.fetchone()
            private_voice = {}
            if pv_row:
                private_voice = {"hub_id": pv_row["hub_id"], "category_id": pv_row["category_id"]}

        except Exception as e:
            logger.error("Settings read error: %s", e, exc_info=True)

        try:
            # 4) Ticket Settings
            await c.execute("SELECT * FROM ticket_settings WHERE guild_id = ?", (guild_id,))
            ticket_row = await c.fetchone()
            ticket_settings = {}
            if ticket_row:
                ticket_settings = dict(ticket_row)
        except Exception as e:
            logger.error("Ticket Settings read error: %s", e, exc_info=True)
            ticket_settings = {}

        try:
            # 5) Sunucu dili — guild_preferences (additive "language" alani).
            # Kendi try blogunda: tablo yoksa settings'in geri kalani olmez.
            language = await _read_guild_language(c, guild_id)
        except Exception as e:
            logger.warning("Sunucu dili okuma hatasi (guild=%s): %s", guild_id, e, exc_info=True)
            language = None

        finally:
            await user_conn.close()

    return {"guild_id": guild_id, "settings": settings, "channels": channels, "private_voice": private_voice, "ticket_settings": ticket_settings, "language": language}

class TicketSettingsUpdate(BaseModel):
    category_id: Optional[str] = None
    support_role_id: Optional[str] = None
    support_user_ids: Optional[str] = None
    admin_role_id: Optional[str] = None
    log_channel_id: Optional[str] = None
    panel_title: Optional[str] = None
    panel_desc: Optional[str] = None
    panel_channel_id: Optional[str] = None

@app.post("/api/settings/tickets/{guild_id}")
async def update_ticket_settings(guild_id: str, update: TicketSettingsUpdate, _: dict = Depends(verify_write_access)):
    user_conn = await get_db_connection()
    if not user_conn:
        raise HTTPException(status_code=500, detail="Could not connect to the database.")
    try:
        c = user_conn.cursor()

        # Ensure support_user_ids column exists
        try:
            await c.execute("ALTER TABLE ticket_settings ADD COLUMN support_user_ids TEXT DEFAULT '[]'")
        except Exception:
            pass  # Column might already exist

        await c.execute("SELECT * FROM ticket_settings WHERE guild_id = ?", (guild_id,))
        if await c.fetchone() is None:
            await c.execute("INSERT INTO ticket_settings (guild_id) VALUES (?)", (guild_id,))

        if update.category_id is not None:
            await c.execute("UPDATE ticket_settings SET category_id = ? WHERE guild_id = ?", (update.category_id, guild_id))
        if update.support_role_id is not None:
            await c.execute("UPDATE ticket_settings SET support_role_id = ? WHERE guild_id = ?", (update.support_role_id, guild_id))
        if update.support_user_ids is not None:
            await c.execute("UPDATE ticket_settings SET support_user_ids = ? WHERE guild_id = ?", (update.support_user_ids, guild_id))
        if update.admin_role_id is not None:
            await c.execute("UPDATE ticket_settings SET admin_role_id = ? WHERE guild_id = ?", (update.admin_role_id, guild_id))
        if update.log_channel_id is not None:
            await c.execute("UPDATE ticket_settings SET log_channel_id = ? WHERE guild_id = ?", (update.log_channel_id, guild_id))
        if update.panel_title is not None:
            await c.execute("UPDATE ticket_settings SET panel_title = ? WHERE guild_id = ?", (update.panel_title, guild_id))
        if update.panel_desc is not None:
            await c.execute("UPDATE ticket_settings SET panel_desc = ? WHERE guild_id = ?", (update.panel_desc, guild_id))
        if update.panel_channel_id is not None:
            await c.execute("UPDATE ticket_settings SET panel_channel_id = ? WHERE guild_id = ?", (update.panel_channel_id, guild_id))

        await user_conn.commit()
    except Exception as e:
        logger.error("Ticket settings update error: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Ticket settings could not be updated.")
    finally:
        await user_conn.close()
    return {"status": "ok"}


class LanguageUpdate(BaseModel):
    language: str


@app.get("/api/settings/language/{guild_id}")
async def get_guild_language(guild_id: str, _: dict = Depends(verify_guild_access)):
    """Sunucu dilini tek sozlesmeyle dondurur (plan 5.2 opsiyonel simetri)."""
    language = None
    user_conn = await get_db_connection()
    if user_conn:
        try:
            c = user_conn.cursor()
            try:
                language = await _read_guild_language(c, guild_id)
            except Exception as e:
                logger.warning("Sunucu dili okuma hatasi (guild=%s): %s", guild_id, e, exc_info=True)
                language = None
        finally:
            await user_conn.close()
    return {"guild_id": guild_id, "language": language,
            "supported": list(SUPPORTED_GUILD_LANGUAGES)}


@app.post("/api/settings/language/{guild_id}")
async def update_guild_language(guild_id: str, update: LanguageUpdate, payload: dict = Depends(verify_write_access)):
    """guild_preferences.default_locale yazar. Kolon adi istemciden ASLA alinmaz:
    govde yalniz `language` tasir, SQL'deki kolon sabit kodlanmistir."""
    code = _normalize_guild_language(update.language)
    if code not in SUPPORTED_GUILD_LANGUAGES:
        raise HTTPException(status_code=400, detail="invalid_language")

    user_conn = await get_db_connection()
    if not user_conn:
        raise HTTPException(status_code=500, detail="Could not connect to the database.")
    try:
        c = user_conn.cursor()
        try:
            old_language = await _read_guild_language(c, guild_id)
        except Exception as e:
            logger.warning("Sunucu dili eski deger okunamadi (guild=%s): %s", guild_id, e, exc_info=True)
            old_language = None
        await c.execute(
            "INSERT OR REPLACE INTO guild_preferences "
            "(guild_id, default_locale, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
            (guild_id, code),
        )
        await user_conn.commit()
        logger.info("Sunucu dili guncellendi: guild=%s actor=%s %s->%s",
                    guild_id, payload.get("user_id"), old_language, code)
        return {"status": "ok", "guild_id": guild_id, "language": code}
    except Exception as e:
        logger.error("Sunucu dili yazma hatasi: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Server language could not be saved.")
    finally:
        await user_conn.close()


@app.get("/api/discord-roles/{guild_id}")
def get_discord_roles(guild_id: str, _: dict = Depends(verify_guild_access)):
    DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
    if not DISCORD_TOKEN:
        return {"roles": []}
    try:
        headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
        res = requests.get(f"https://discord.com/api/v10/guilds/{guild_id}/roles", headers=headers, timeout=5)
        if res.status_code == 200:
            roles = res.json()
            return {"roles": [{"id": str(r["id"]), "name": r["name"], "color": r.get("color", 0),
                                "managed": bool(r.get("managed", False)),
                                "permissions": str(r.get("permissions", "0")),
                                "position": int(r.get("position") or 0)}
                               for r in roles if r["name"] != "@everyone" and str(r["id"]) != str(guild_id)]}
    except Exception:
        logger.error("Roles fetch error", exc_info=True)
    return {"roles": []}

# Discord members pagination (additive, flow15):
# - No new params -> legacy bare [{id, username, avatar}] list, single
#   upstream ?limit=1000 fetch, upstream order preserved (exact parity;
#   every dashboard consumer calls it this way and PanelAuthPage checks
#   Array.isArray on the result).
# - Any of q/limit/offset present -> envelope
#   {members, total, matched, limit, offset, q} where members items keep
#   the legacy {id, username, avatar} shape. limit defaults to 1000
#   (today's behaviour) with a hard max of 1000 per page (the Discord
#   per-request cap); offset defaults to 0. q is a case-insensitive
#   substring match over username and display name (global_name / nick).
#   Ordering is deterministic ((username casefold, numeric id)) so
#   successive offset pages neither duplicate nor skip members. In
#   paged mode the upstream list is walked with the `after` cursor
#   (bounded by DISCORD_MEMBERS_MAX_FETCH_PAGES) so members beyond the
#   first 1000 are reachable; total is the fetched (deduped) count and
#   matched is the count after q filtering, before paging.
DISCORD_MEMBERS_MAX_LIMIT = 1000  # hard max page size returned by this endpoint
DISCORD_MEMBERS_MAX_FETCH_PAGES = 10  # paged-mode upstream safety cap (10 x 1000)

@app.get("/api/discord-members/{guild_id}")
def get_discord_members(guild_id: str, q: Optional[str] = None,
                        limit: Optional[int] = None, offset: Optional[int] = None,
                        _: dict = Depends(verify_guild_access)):
    paged = q is not None or limit is not None or offset is not None
    if not paged:
        DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
        if not DISCORD_TOKEN:
            return []
        try:
            headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
            # max 1000 limit, requires GUILD_MEMBERS intent (which is True)
            res = requests.get(f"https://discord.com/api/v10/guilds/{guild_id}/members?limit=1000", headers=headers, timeout=5)
            if res.status_code == 200:
                members = res.json()
                # return simplified list
                return [{
                    "id": str(m["user"]["id"]),
                    "username": m["user"]["username"],
                    "avatar": m["user"].get("avatar")
                } for m in members]
        except Exception:
            logger.error("Members fetch error", exc_info=True)
        return []

    eff_limit = DISCORD_MEMBERS_MAX_LIMIT if limit is None else limit
    eff_offset = 0 if offset is None else offset
    if not 1 <= eff_limit <= DISCORD_MEMBERS_MAX_LIMIT:
        raise HTTPException(status_code=400, detail="Invalid limit (1..1000).")
    if eff_offset < 0:
        raise HTTPException(status_code=400, detail="Invalid offset (>= 0).")
    needle = str(q or "").strip().casefold()

    def _empty_envelope():
        return {"members": [], "total": 0, "matched": 0,
                "limit": eff_limit, "offset": eff_offset, "q": q or ""}

    DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
    if not DISCORD_TOKEN:
        return _empty_envelope()
    headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
    collected = []
    seen_ids = set()
    after = None
    try:
        for _page_no in range(DISCORD_MEMBERS_MAX_FETCH_PAGES):
            url = f"https://discord.com/api/v10/guilds/{guild_id}/members?limit=1000"
            if after is not None:
                url += f"&after={after}"
            res = requests.get(url, headers=headers, timeout=5)
            if res.status_code != 200:
                break
            raw = res.json() or []
            if not isinstance(raw, list) or not raw:
                break
            added = 0
            for m in raw:
                user = (m or {}).get("user") or {}
                uid = str(user.get("id") or "")
                if not uid or uid in seen_ids:
                    continue
                seen_ids.add(uid)
                added += 1
                collected.append({
                    "id": uid,
                    "username": user.get("username") or "",
                    "avatar": user.get("avatar"),
                    "_search": [user.get("username") or "",
                                user.get("global_name") or "",
                                (m or {}).get("nick") or ""],
                })
            if len(raw) < DISCORD_MEMBERS_MAX_LIMIT or added == 0:
                break
            last_user = (raw[-1] or {}).get("user") or {}
            new_after = str(last_user.get("id") or "")
            if not new_after or new_after == after:
                break  # cursor not advancing; never loop on a stale page
            after = new_after
    except Exception:
        logger.error("Members fetch error", exc_info=True)
        if not collected:
            return _empty_envelope()

    def _sort_key(member):
        uid = member["id"]
        return (member["username"].casefold(),
                (0, int(uid)) if uid.isdigit() else (1, uid))

    ordered = sorted(collected, key=_sort_key)
    if needle:
        filtered = [m for m in ordered
                    if any(needle in str(text).casefold() for text in m["_search"])]
    else:
        filtered = ordered
    page = filtered[eff_offset:eff_offset + eff_limit]
    return {
        "members": [{"id": m["id"], "username": m["username"], "avatar": m["avatar"]}
                    for m in page],
        "total": len(collected),
        "matched": len(filtered),
        "limit": eff_limit,
        "offset": eff_offset,
        "q": q or "",
    }


@app.post("/api/settings/{guild_id}")
async def update_log_setting(guild_id: str, update: LogSettingsUpdate, _: dict = Depends(verify_write_access)):
    """Update an ON/OFF toggle — writes to the db_log_settings table."""
    if update.setting_name not in TOGGLE_COLUMNS:
        raise HTTPException(status_code=400, detail="Invalid settings column.")

    user_conn = await get_db_connection()
    if not user_conn:
        raise HTTPException(status_code=500, detail="Could not connect to the database.")

    try:
        c = user_conn.cursor()
        val = 1 if update.state.lower() == "on" else 0
        
        # 1) db_log_settings (Web) — created rows carry the canonical
        # on-defaults (log_row_insert_sql); only the toggled column
        # is then overwritten with the requested state.
        await c.execute(log_row_insert_sql("db_log_settings"), (guild_id,))
        await c.execute(
            f"UPDATE db_log_settings SET {update.setting_name} = ? WHERE guild_id = ?",
            (val, guild_id)
        )
        
        # 2) log_settings (Discord Embed)
        await c.execute(log_row_insert_sql("log_settings"), (guild_id,))
        await c.execute(
            f"UPDATE log_settings SET {update.setting_name} = ? WHERE guild_id = ?",
            (val, guild_id)
        )
        
        await user_conn.commit()
        return {"status": "success", "setting": update.setting_name, "state": update.state}
    except Exception as e:
        logger.error("Settings write error: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Settings could not be saved.")
    finally:
        await user_conn.close()


@app.post("/api/channel-setting/{guild_id}")
async def update_channel_setting(guild_id: str, update: ChannelSettingUpdate, _: dict = Depends(verify_write_access)):
    """
    Updates the Discord log channel — writes to the log_settings table.
    channel_id = None clears the channel selection.
    """
    if update.column not in CHANNEL_COLUMNS:
        raise HTTPException(status_code=400, detail="Invalid channel column.")

    user_conn = await get_db_connection()
    if not user_conn:
        raise HTTPException(status_code=500, detail="Could not connect to the database.")

    try:
        c = user_conn.cursor()
        # Create the row when missing (with canonical on-defaults)
        await c.execute(log_row_insert_sql("log_settings"), (guild_id,))
        await c.execute(
            f"UPDATE log_settings SET {update.column} = ? WHERE guild_id = ?",
            (update.channel_id, guild_id)
        )
        await user_conn.commit()
        return {"status": "success", "column": update.column, "channel_id": update.channel_id}
    except Exception as e:
        logger.error("Channel write error: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Channel could not be saved.")
    finally:
        await user_conn.close()


# ---------------------------------------------------------------------------
# Admin Notes (V2)
# ---------------------------------------------------------------------------
class NoteCreate(BaseModel):
    user_id: str
    note: str
    added_by: str

@app.get("/api/notes/{guild_id}/{user_id}")
async def get_user_notes(guild_id: str, user_id: str, payload: dict = Depends(verify_guild_access)):
    async with await get_db_connection() as user_conn:
        if user_conn and user_conn.conn:
            c = user_conn.cursor()
            await c.execute("SELECT * FROM admin_notes WHERE user_id = ? AND guild_id IN (?, 'GLOBAL') ORDER BY created_at DESC", (user_id, guild_id))
            notes = await c.fetchall()
            is_owner = guild_id in payload.get("owned_guilds", [])
            return {"notes": notes, "current_admin_id": payload.get("user_id"), "is_owner": is_owner}
    return {"error": "DB_CONNECTION_FAILED"}

@app.post("/api/notes/{guild_id}")
async def add_admin_note(guild_id: str, note_data: dict, payload: dict = Depends(verify_write_access)):
    async with await get_db_connection() as user_conn:
        if user_conn and user_conn.conn:
            c = user_conn.cursor()
            admin_id = payload.get("user_id", "unknown")
            admin_name = payload.get("username", "Admin")
            
            await c.execute("INSERT INTO admin_notes (guild_id, user_id, note, added_by, admin_id) VALUES (?, ?, ?, ?, ?)", 
                      (guild_id, note_data['user_id'], note_data['note'], admin_name, admin_id))
            await user_conn.commit()
            return {"success": True}
    return {"error": "DB_CONNECTION_FAILED"}

@app.delete("/api/notes/{guild_id}/{note_id}")
async def delete_admin_note(guild_id: str, note_id: int, payload: dict = Depends(verify_write_access)):
    async with await get_db_connection() as user_conn:
        if user_conn and user_conn.conn:
            c = user_conn.cursor()
            admin_id = payload.get("user_id")
            
            await c.execute("SELECT admin_id FROM admin_notes WHERE id = ? AND guild_id = ?", (note_id, guild_id))
            row = await c.fetchone()
            if not row:
                return {"error": "Note not found."}
                
            is_owner = guild_id in payload.get("owned_guilds", [])
            if row["admin_id"] != admin_id and not is_owner:
                return {"error": "Only the author of this note or the server owner can delete it."}
            
            await c.execute("DELETE FROM admin_notes WHERE id = ? AND guild_id = ?", (note_id, guild_id))
            await user_conn.commit()
            return {"success": True}
    return {"error": "DB_CONNECTION_FAILED"}

# ---------------------------------------------------------------------------
# Command Permissions (V2)
# ---------------------------------------------------------------------------
class CommandPermUpdate(BaseModel):
    command_name: str
    is_enabled: int
    allowed_roles: Union[str, List[str]] # JSON array string veya string listesi

@app.get("/api/commands/{guild_id}")
async def get_commands(guild_id: str, _: dict = Depends(verify_guild_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return {"permissions": [], "categories": {}}
        c = conn.cursor()
        await c.execute("SELECT * FROM command_permissions WHERE guild_id = ?", (guild_id,))
        perms = await c.fetchall()

        # Read the command list from the DB (bot_commands_registry)
        categories = {}
        try:
            await c.execute("SELECT command_name, category, description, default_access FROM bot_commands_registry")
            registry_rows = await c.fetchall()
            for row in registry_rows:
                cat = row['category']
                if cat not in categories:
                    categories[cat] = []
                categories[cat].append({
                    "name": row['command_name'],
                    "desc": row['description'],
                    "default_access": row.get('default_access', 'public')
                })
        except Exception:
            categories = {}
            
        return {"permissions": perms, "categories": categories}

@app.post("/api/commands/{guild_id}")
async def update_command(guild_id: str, req: CommandPermUpdate, _: dict = Depends(verify_write_access)):
    roles_str = req.allowed_roles if isinstance(req.allowed_roles, str) else json.dumps(req.allowed_roles)
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        await c.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                     VALUES (?, ?, ?, ?)
                     ON CONFLICT(guild_id, command_name) 
                     DO UPDATE SET is_enabled=excluded.is_enabled, allowed_roles=excluded.allowed_roles''',
                  (guild_id, req.command_name, req.is_enabled, roles_str))
        await conn.commit()
        return {"status": "success"}

# ---------------------------------------------------------------------------
# Form Management (Application Toggles / Form UI)
# ---------------------------------------------------------------------------

class FormQuestion(BaseModel):
    question_text: str

class CustomFormCreate(BaseModel):
    form_id: str
    title: str
    channel_id: str
    form_type: int
    action_target: str = None
    auto_approve: int = 1
    questions: List[str] = []
    roles: List[str] = []

class SummonFormReq(BaseModel):
    target_channel_id: str

@app.get("/api/forms/{guild_id}")
async def get_forms(guild_id: str, _: dict = Depends(verify_guild_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return []
        c = conn.cursor()
        await c.execute("SELECT * FROM custom_forms WHERE guild_id = ?", (guild_id,))
        forms = await c.fetchall()
        
        for form in forms:
            await c.execute("SELECT question_text FROM form_questions WHERE guild_id = ? AND form_id = ?", (guild_id, form['form_id']))
            form['questions'] = [row['question_text'] for row in await c.fetchall()]
            
            if form['form_type'] == 2:
                await c.execute("SELECT role_id FROM form_roles WHERE guild_id = ? AND form_id = ?", (guild_id, form['form_id']))
                form['roles'] = [row['role_id'] for row in await c.fetchall()]
                
        return forms

@app.post("/api/forms/{guild_id}")
async def create_form(guild_id: str, form_data: CustomFormCreate, _: dict = Depends(verify_write_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        
        await c.execute("SELECT form_id FROM custom_forms WHERE guild_id = ? AND form_id = ?", (guild_id, form_data.form_id))
        if await c.fetchone():
            raise HTTPException(status_code=400, detail="This Form ID is already in use.")
            
        await c.execute('''INSERT INTO custom_forms (form_id, guild_id, title, channel_id, form_type, action_target, auto_approve)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''', 
                  (form_data.form_id, guild_id, form_data.title, form_data.channel_id, form_data.form_type, form_data.action_target, form_data.auto_approve))
                  
        for q in form_data.questions:
            await c.execute("INSERT INTO form_questions (form_id, guild_id, question_text) VALUES (?, ?, ?)", (form_data.form_id, guild_id, q))
            
        if form_data.form_type == 2 and form_data.roles:
            for r in form_data.roles:
                await c.execute("INSERT INTO form_roles (form_id, guild_id, role_id) VALUES (?, ?, ?)", (form_data.form_id, guild_id, r))
                
        await conn.commit()
        return {"status": "success", "form_id": form_data.form_id}

@app.put("/api/forms/{guild_id}/{form_id}")
async def update_form(guild_id: str, form_id: str, form_data: CustomFormCreate, _: dict = Depends(verify_write_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        
        await c.execute("SELECT form_id FROM custom_forms WHERE guild_id = ? AND form_id = ?", (guild_id, form_id))
        if not await c.fetchone():
            raise HTTPException(status_code=404, detail="Form not found.")
            
        await c.execute('''UPDATE custom_forms SET title = ?, channel_id = ?, form_type = ?, action_target = ?, auto_approve = ?
                     WHERE guild_id = ? AND form_id = ?''', 
                  (form_data.title, form_data.channel_id, form_data.form_type, form_data.action_target, form_data.auto_approve, guild_id, form_id))
                  
        await c.execute("DELETE FROM form_questions WHERE guild_id = ? AND form_id = ?", (guild_id, form_id))
        await c.execute("DELETE FROM form_roles WHERE guild_id = ? AND form_id = ?", (guild_id, form_id))
        
        for q in form_data.questions:
            await c.execute("INSERT INTO form_questions (form_id, guild_id, question_text) VALUES (?, ?, ?)", (form_id, guild_id, q))
            
        if form_data.form_type == 2 and form_data.roles:
            for r in form_data.roles:
                await c.execute("INSERT INTO form_roles (form_id, guild_id, role_id) VALUES (?, ?, ?)", (form_id, guild_id, r))
                
        await conn.commit()
        return {"status": "success", "form_id": form_id}

@app.delete("/api/forms/{guild_id}/{form_id}")
async def delete_form(guild_id: str, form_id: str, _: dict = Depends(verify_write_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        await c.execute("DELETE FROM custom_forms WHERE guild_id = ? AND form_id = ?", (guild_id, form_id))
        await conn.commit()
        return {"status": "success"}

# ---------------------------------------------------------------------------
# Custom Commands (GAP G14): static prefix replies defined per guild.
# Storage goes through the shared Database accessors (the bot creates
# the table via _ensure_custom_command_tables at startup, and the API
# lifespan init runs the same _ensure). Validation lives in
# core/custom_commands so the panel, the f.ozelkomut cog and the tests
# pin one behaviour. Triggers are prefix-only by design (never slash
# commands); the built-in collision check reads the commands_list
# snapshot, and the bot additionally refuses to shadow a live command
# at invocation time.
# ---------------------------------------------------------------------------

class CustomCommandCreate(BaseModel):
    trigger_name: str
    response_text: str
    use_embed: bool = False
    cooldown_seconds: int = 0
    cooldown_scope: str = "user"
    required_role_id: Optional[str] = None


def _builtin_command_names() -> set:
    """First-word command names from the commands_list snapshot.

    The snapshot has no ``help`` entry (the bot replaces the built-in
    help command at load time), so the always-reserved names are
    seeded explicitly.
    """
    names = {"help", "ozelkomut"}
    try:
        path = Path(__file__).resolve().parent / "commands_list.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for entries in data.values():
            if not isinstance(entries, list):
                continue
            for entry in entries:
                name = str(entry.get("name", "")).strip().lower()
                if name:
                    names.add(name)
                    names.add(name.split()[0])
    except Exception:
        pass
    return names


async def _ensure_shared_db_pool():
    """Open the shared pool once (lazy path mirrors get_db_connection)."""
    if not shared_db.is_pool_open():
        await shared_db.init(ensure_schema=False)


@app.get("/api/custom-commands/{guild_id}")
async def get_custom_commands(guild_id: str, _: dict = Depends(verify_guild_access)):
    from core.custom_commands import sanitise_response

    await _ensure_shared_db_pool()
    records = await shared_db.get_custom_commands(guild_id)
    for record in records:
        record["response_text"] = sanitise_response(record.get("response_text", ""))
    return {"commands": records}


@app.post("/api/custom-commands/{guild_id}")
async def create_custom_command(guild_id: str, req: CustomCommandCreate, _: dict = Depends(verify_write_access)):
    from core.custom_commands import (
        normalise_scope,
        validate_cooldown,
        validate_response,
        validate_trigger,
    )

    ok, word, reason = validate_trigger(req.trigger_name)
    if not ok:
        raise HTTPException(status_code=400, detail=f"Invalid trigger ({reason}).")
    if word in _builtin_command_names():
        raise HTTPException(status_code=400, detail="That trigger collides with a built-in bot command.")
    ok, reason = validate_response(req.response_text, use_embed=bool(req.use_embed))
    if not ok:
        raise HTTPException(status_code=400, detail=f"Invalid response ({reason}).")
    cooldown, ok = validate_cooldown(req.cooldown_seconds)
    if not ok:
        raise HTTPException(status_code=400, detail="Invalid cooldown seconds (0..86400).")
    role_id = (req.required_role_id or "").strip() or None
    if role_id is not None and (not role_id.isdigit() or role_id == str(guild_id)):
        raise HTTPException(status_code=400, detail="Invalid required role (a role id, or empty for everyone).")
    await _ensure_shared_db_pool()
    created = await shared_db.set_custom_command(
        guild_id, word, req.response_text, bool(req.use_embed), cooldown,
        normalise_scope(req.cooldown_scope), role_id, None,
    )
    record = await shared_db.get_custom_command(guild_id, word)
    return {"status": "success", "created": created, "command": record}


@app.delete("/api/custom-commands/{guild_id}/{trigger_name}")
async def delete_custom_command(guild_id: str, trigger_name: str, _: dict = Depends(verify_write_access)):
    from core.custom_commands import normalise_trigger

    word = normalise_trigger(trigger_name)
    await _ensure_shared_db_pool()
    removed = await shared_db.delete_custom_command(guild_id, word)
    if not removed:
        raise HTTPException(status_code=404, detail="Custom command not found.")
    return {"status": "success"}

# ---------------------------------------------------------------------------
# Logic flows (WEB-FLOW-API): guild rule CRUD + dry-run + enable/disable +
# kill-switch status + execution audit. Bot side stays authoritative:
# rules created here store created_by = the JWT user id, so the fire-time
# permission ceiling (bot ∩ rule-owner ∩ snapshot, RES-1 §4.1) binds the
# dashboard author exactly as a bot-command author — the dashboard only
# relocates the form, it never widens authority. Enable mirrors the bot
# enable command gate for gate (FIX-SEC-WEB H-2/M-7/W-3): real ceiling
# facts are loaded fresh from Discord REST, any load failure or empty
# owner snapshot fails closed with 503, the enabler must independently
# be a guild manager (guild owner for L2), and dry-runs only count when
# the real ceiling/target evaluation ran and passed.
# ---------------------------------------------------------------------------

class FlowActionIn(BaseModel):
    kind: str
    # FLOW6 send_embed (core night/flow6-embed @5c797700): mirrors the
    # core action params {title, template, color, footer, channel_id}
    # (template/channel_id below/above are the shared send fields).
    # Caps/colours stay in core validate_rule — title 256,
    # description (template) 4096, footer 2048, color via
    # core parse_embed_color palette name / #RRGGBB / 0xRRGGBB /
    # decimal / int — transport-only here (same rule as FlowConditionIn
    # leaves), so core is the sole authority and over-cap/bad-colour
    # payloads surface its 400 reason, never a web-invented 422.
    # INTEGRATION DEPENDENCY: this base's core has no send_embed kind
    # yet (sibling night/flow6-embed), so validate_rule rejects it
    # with its stable reason (400) until that slice merges; the same
    # payload then validates/stores with no web change.
    title: Optional[str] = None
    template: Optional[str] = None
    # StrictInt: core parse_embed_color rejects bools/floats; lax int
    # would silently coerce True -> 1.
    color: Optional[Union[str, StrictInt]] = None
    footer: Optional[str] = None
    channel_id: Optional[str] = None
    role_id: Optional[str] = None
    minutes: Optional[int] = None
    # FLOW-P3 3C invoke argv (validated by core.flows.validate_rule).
    flow_command_key: Optional[str] = None
    flow_args: Optional[Dict[str, Any]] = None


# FLOW-PHASE4 (design b89407c9, FLOW-PHASE4-DESIGN §2.1/§4.2/§6.2):
# a condition entry is either a leaf (today's shape) or a boolean
# group {"op": ..., "children": [...]}. INTEGRATION DEPENDENCY: this
# base's core.flows has no group/_validate_condition_node support and
# none of the Phase-4 leaf kinds below (msg_burst on night/flow6-burst,
# voice/stream minutes on night/flow6-voicetime, actor_is on
# night/flow6-actoris — all sibling branches, not on
# night/flow5-integration4). The web model therefore accepts these
# shapes permissively and passes them through _flow_rule_payload()
# unchanged to core.flows.validate_rule, which remains the sole
# authority: on this base it rejects groups/new kinds with the stable
# "bad_condition" reason (400), and once the core slices merge the
# same payloads validate and store with no web change. No shape here
# invents a core semantics — param spellings mirror the sibling core
# implementations (msg_burst{count,window_seconds},
# voice_minutes_at_least/stream_minutes_at_least{minutes}) and the
# design ({op,children} groups).
# Transport bound only (design §2.1 rule 2): at most 2 nested group
# levels; "not" wraps exactly one child. Leaf-count caps stay in core.
FLOW_CONDITION_MAX_GROUP_DEPTH = 2
_FLOW_CONDITION_OPS = frozenset({"and", "or", "not"})


def _flow_condition_group_depth(node) -> int:
    """Nested group levels at/below ``node`` (leaf = 0, group = 1+)."""
    if node is None or not getattr(node, "op", None):
        return 0
    return 1 + max(
        (_flow_condition_group_depth(c) for c in (node.children or [])), default=0)


class FlowConditionIn(BaseModel):
    # Leaf fields (kind required when op is absent).
    kind: Optional[str] = None
    level: Optional[int] = None
    role_id: Optional[str] = None
    channel_id: Optional[str] = None
    # Shipped core content leaves (content_* {literal}).
    literal: Optional[str] = None
    # Phase-4 leaves (see INTEGRATION DEPENDENCY above):
    #   msg_burst / message_velocity_at_least {count, window_seconds}
    #   voice_minutes_at_least / stream_minutes_at_least {minutes}
    #     (voice_minutes/stream_minutes accepted as aliases below)
    #   actor_is {actor_id} (event actor identity; core sibling shape)
    count: Optional[int] = None
    window_seconds: Optional[int] = None
    minutes: Optional[int] = None
    voice_minutes: Optional[int] = None
    stream_minutes: Optional[int] = None
    actor_id: Optional[str] = None
    # FLOW22 five new condition kinds (manager contract — exact param
    # shapes, no others): content_has_attachment {} /
    # content_length_at_least {min_chars} / hour_in_window
    # {start_hour, end_hour} / member_count_at_least {min_count} /
    # account_age_days_at_least {min_days}. Transport-only here;
    # ranges are enforced by _flow_validate_rule/_flow_rule22_leaf
    # (delegating to core once its kinds land), never by inventing a
    # stricter web model that would surface 422 instead of core's 400.
    min_chars: Optional[int] = None
    start_hour: Optional[int] = None
    end_hour: Optional[int] = None
    min_count: Optional[int] = None
    min_days: Optional[int] = None
    # Boolean group fields (design §2.1): {"op": "or", "children": [...]}
    op: Optional[str] = None
    children: Optional[List["FlowConditionIn"]] = Field(default=None, max_length=16)

    @model_validator(mode="after")
    def _check_leaf_or_group(self):
        op = str(self.op or "").strip().lower() or None
        self.op = op
        if op is not None:
            if op not in _FLOW_CONDITION_OPS:
                raise ValueError(f"unknown condition op: {op}")
            if self.kind:
                raise ValueError("boolean group must not carry a leaf kind")
            if not self.children:
                raise ValueError("boolean group requires non-empty children")
            if op == "not" and len(self.children) != 1:
                raise ValueError("not group requires exactly one child")
            if _flow_condition_group_depth(self) > FLOW_CONDITION_MAX_GROUP_DEPTH:
                raise ValueError(
                    f"condition group nesting exceeds depth "
                    f"{FLOW_CONDITION_MAX_GROUP_DEPTH}")
        else:
            if not str(self.kind or "").strip():
                raise ValueError("leaf condition requires a kind")
            if self.children:
                raise ValueError("leaf condition must not carry children")
        return self


class FlowRuleCreate(BaseModel):
    name: Optional[str] = ""
    # Optional when `preset` is given (the preset expansion supplies
    # event_type/actions server-side); _flow_resolve_rule_payload
    # rejects a body with neither via validate_rule (bad_event).
    event_type: Optional[str] = None
    conditions: List[FlowConditionIn] = []
    actions: List[FlowActionIn] = []
    cooldown_seconds: Optional[int] = 0
    # Additive preset quick-create: when set, the server expands the
    # named core preset with preset_params through
    # core.flows.expand_preset, re-validates, and lands the result as
    # a plain draft rule (no new stored shape, never auto-enabled).
    preset: Optional[str] = None
    preset_params: Optional[Dict[str, Any]] = None


class FlowDryRunReq(BaseModel):
    actor_id: Optional[str] = None
    channel_id: Optional[str] = None
    level: Optional[int] = None
    old_level: Optional[int] = None
    actor_role_ids: Optional[List[str]] = None
    values: Optional[Dict[str, Any]] = None


class FlowEnableReq(BaseModel):
    l0_bypass: bool = False
    # M-12: optional explicit L2 second-admin approval presented by
    # the enabler. When omitted, the endpoint mints the approval
    # from the authenticated enabler bound to the live content hash
    # (the enable act itself, by a second admin != author).
    l2_approver_id: Optional[str] = None
    l2_approved_version: Optional[str] = None


class FlowGraphNodeIn(BaseModel):
    id: str
    type: str
    kind: str
    params: Dict[str, Any] = {}
    position: Optional[Dict[str, Any]] = None


class FlowGraphEdgeIn(BaseModel):
    from_: str = Field(alias="from")
    to: str

    model_config = {"populate_by_name": True}


class FlowGraphIn(BaseModel):
    nodes: List[FlowGraphNodeIn]
    edges: List[FlowGraphEdgeIn] = []
    name: Optional[str] = None
    cooldown_seconds: Optional[int] = None

    model_config = {"populate_by_name": True}


class FlowGraphDryRunReq(BaseModel):
    graph: Optional[FlowGraphIn] = None
    actor_id: Optional[str] = None
    channel_id: Optional[str] = None
    level: Optional[int] = None
    old_level: Optional[int] = None
    actor_role_ids: Optional[List[str]] = None
    values: Optional[Dict[str, Any]] = None


def _flow_core():
    from core import flows as flow_core

    return flow_core


def _flow_guild_suspended(guild_id) -> bool:
    """Guild kill switch (layer 2, RES-1 §4.8): bot-owner env list.

    Mirrors ``Commands/flows._guild_suspended``; read live per request.
    """
    raw = os.getenv("FLOW_SUSPENDED_GUILDS", "")
    suspended = {part.strip() for part in str(raw).split(",") if part.strip()}
    return str(guild_id) in suspended


def _flow_switches(guild_id) -> dict:
    flow_core = _flow_core()
    global_off = flow_core.global_kill_switch_active()
    return {
        "flow_enabled": not global_off,
        "kill_switch_global": global_off,
        "guild_suspended": _flow_guild_suspended(guild_id),
        # FLOW-P3 3C per-feature switch (default off in core.flows).
        "invoke_enabled": not flow_core.invoke_kill_switch_active(),
    }


# ---------------------------------------------------------------------------
# FLOW22: five new condition kinds mirrored in the web graph API.
#
# Manager contract — param shapes exactly (no new kinds beyond these):
#   content_has_attachment        {}            (no params)
#   content_length_at_least       {min_chars}
#   hour_in_window                {start_hour, end_hour}
#   member_count_at_least         {min_count}
#   account_age_days_at_least     {min_days}
# INTEGRATION DEPENDENCY: this base's core.flows does not know these
# kinds yet (backend sibling night/flow22-corekinds). Following the
# established web pattern for sibling kinds (see FlowConditionIn
# above), delegation is the default: once core's CONDITION_KINDS
# carries a kind, every path below calls core validate_rule /
# validate_graph / graph_to_rule / dispatch_decisions unchanged and
# core ranges/semantics are sole authority. Until then, the bounded
# fallback in this block validates only these five kinds (ranges in
# _FLOW22_CONDITION_PARAMS, mirroring core's Discord-bound caps:
# content length is capped by Discord's 2000-char message limit, the
# mirror of core CONTENT_EXAMINE_MAX_CHARS) by sentinel-substituting
# them through core's own validators, and evaluates them fail-closed
# for dry-run dispatch — so acceptance is identical before and after
# the core slice merges, and the fallback becomes unreachable then.
# ---------------------------------------------------------------------------
_FLOW22_CONDITION_KINDS = (
    "content_has_attachment",
    "content_length_at_least",
    "hour_in_window",
    "member_count_at_least",
    "account_age_days_at_least",
)
_FLOW22_CONDITION_PARAMS = {
    "content_has_attachment": {},
    "content_length_at_least": {
        "min_chars": {"type": "int", "min": 1, "max": 2000, "required": True},
    },
    "hour_in_window": {
        "start_hour": {"type": "int", "min": 0, "max": 23, "required": True},
        "end_hour": {"type": "int", "min": 0, "max": 23, "required": True},
    },
    "member_count_at_least": {
        "min_count": {"type": "int", "min": 1, "max": None, "required": True},
    },
    "account_age_days_at_least": {
        "min_days": {"type": "int", "min": 0, "max": None, "required": True},
    },
}
# Sentinel level_at_least values standing in for FLOW22 leaves while
# they travel through a core that does not know them yet. Distinct
# per leaf so restoration is order-independent; a genuine user leaf
# at exactly one of these levels would be mistaken for a sentinel
# only on a payload that also carries FLOW22 kinds (pre-merge).
_FLOW22_SENTINEL_BASE = 987654321
# Dry-run context keys (top-level event keys, the voice_minutes
# pattern). The first key of each group is the primary spelling the
# synthetic event advertises; the rest are accepted fixture aliases
# so previews keep matching dispatch however the core slice spells
# its fact keys — extra keys on the preview-only dict are ignored
# by every consumer that does not read them.
_FLOW22_ATTACHMENT_KEYS = ("has_attachment", "_has_attachment",
                           "has_attachments", "attachments_present")
_FLOW22_ATTACHMENT_COUNT_KEYS = ("attachment_count", "attachments_count")
_FLOW22_CONTENT_LENGTH_KEYS = ("content_length", "message_content_length",
                               "message_length", "_content_length",
                               "content_len")
_FLOW22_UTC_HOUR_KEYS = ("event_hour_utc", "utc_hour", "hour_utc",
                         "event_hour", "current_hour_utc",
                         "hour_of_day_utc", "current_hour")
_FLOW22_MEMBER_COUNT_KEYS = ("member_count", "guild_member_count",
                             "server_member_count", "guild_size")
_FLOW22_ACCOUNT_AGE_KEYS = ("account_age_days", "actor_account_age_days",
                            "user_account_age_days")


def _flow22_missing_kinds(flow_core=None) -> tuple:
    """FLOW22 kinds the loaded core does not know yet ({} once merged)."""
    core = flow_core or _flow_core()
    known = set(getattr(core, "CONDITION_KINDS", ()) or ())
    return tuple(k for k in _FLOW22_CONDITION_KINDS if k not in known)


def _flow22_effective_condition_kinds(flow_core=None) -> list:
    """Core kinds plus any FLOW22 kinds not yet merged into core."""
    core = flow_core or _flow_core()
    kinds = [str(k) for k in (getattr(core, "CONDITION_KINDS", ()) or ())]
    for kind in _FLOW22_CONDITION_KINDS:
        if kind not in kinds:
            kinds.append(kind)
    return kinds


def _flow22_strict_int(value):
    """Mirror of core's strict-int coercion: no bools, no floats."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isascii():
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def _flow22_validate_leaf(raw):
    """Normalised FLOW22 leaf or None (fallback validator, see block).

    Strict keys: only the contract params for the kind (plus the
    ``not: True`` alias every core leaf may carry) — an unknown key,
    a missing param, a bool/float param, or an out-of-range value
    rejects, exactly the shapes core's _validate_leaf_condition
    rejects for its own kinds.
    """
    if not isinstance(raw, dict):
        return None
    kind = str(raw.get("kind") or "").strip()
    spec = _FLOW22_CONDITION_PARAMS.get(kind)
    if spec is None:
        return None
    if set(raw) - {"kind", "not"} - set(spec):
        return None
    if "not" in raw and raw.get("not") is not True:
        return None
    normalised = {"kind": kind}
    for param, rule in spec.items():
        value = _flow22_strict_int(raw.get(param))
        if value is None or value < rule["min"] \
                or (rule["max"] is not None and value > rule["max"]):
            return None
        normalised[param] = value
    if kind == "hour_in_window" \
            and normalised["start_hour"] == normalised["end_hour"]:
        # Core rejects the empty window at save (start == end).
        return None
    if raw.get("not") is True:
        normalised["not"] = True
    return normalised


def _flow22_tree_has_kind(node, kinds) -> bool:
    if isinstance(node, dict):
        if isinstance(node.get("kind"), str) and node["kind"] in kinds:
            return True
        return any(_flow22_tree_has_kind(v, kinds) for v in node.values())
    if isinstance(node, (list, tuple)):
        return any(_flow22_tree_has_kind(v, kinds) for v in node)
    return False


def _flow22_sentinel_leaf(normalised, sentinel_map) -> dict:
    sentinel = _FLOW22_SENTINEL_BASE + len(sentinel_map)
    sentinel_map[sentinel] = dict(normalised)
    leaf = {"kind": "level_at_least", "level": sentinel}
    if normalised.get("not") is True:
        leaf["not"] = True
    return leaf


def _flow22_substitute_entry(entry, missing, sentinel_map):
    """(ok, entry) with FLOW22 leaves sentinel-swapped; groups recurse."""
    if not isinstance(entry, dict):
        return True, entry
    kind = entry.get("kind")
    if kind in missing and "op" not in entry and "any_of" not in entry:
        normalised = _flow22_validate_leaf(entry)
        if normalised is None:
            return False, None
        return True, _flow22_sentinel_leaf(normalised, sentinel_map)
    for key in ("children", "any_of"):
        children = entry.get(key)
        if isinstance(children, (list, tuple)):
            swapped = []
            for child in children:
                ok, new_child = _flow22_substitute_entry(
                    child, missing, sentinel_map)
                if not ok:
                    return False, None
                swapped.append(new_child)
            entry = dict(entry)
            entry[key] = swapped
            return True, entry
    return True, entry


def _flow22_restore_entry(node, sentinel_map, *, strip_not):
    """Undo sentinel substitution in a core-normalised tree/graph."""
    if isinstance(node, dict):
        if (node.get("kind") == "level_at_least"
                and node.get("level") in sentinel_map):
            saved = dict(sentinel_map[node["level"]])
            if strip_not:
                # Core wraps a not-alias sentinel in a not group (or
                # it already sits in one); the restored leaf itself
                # must not carry a second negation.
                saved.pop("not", None)
            return saved
        return {k: _flow22_restore_entry(v, sentinel_map, strip_not=strip_not)
                for k, v in node.items()}
    if isinstance(node, (list, tuple)):
        return [_flow22_restore_entry(v, sentinel_map, strip_not=strip_not)
                for v in node]
    return node


def _flow22_message_context_violation(conditions, event_type) -> bool:
    """Content-context kinds ride message_created only (core rule,
    mirrored for the fallback so sentinel substitution through a
    pre-merge core — which knows no such restriction — cannot
    accept a shape merged core rejects)."""
    if str(event_type or "") == "message_created":
        return False
    return _flow22_tree_has_kind(
        conditions, {"content_has_attachment", "content_length_at_least"})


def _flow_validate_rule(data):
    """``core.validate_rule`` with the FLOW22 fallback (see block)."""
    flow_core = _flow_core()
    missing = set(_flow22_missing_kinds(flow_core))
    conditions = data.get("conditions") if isinstance(data, dict) else None
    if not missing or not _flow22_tree_has_kind(conditions, missing):
        return flow_core.validate_rule(data)
    if _flow22_message_context_violation(
            conditions, data.get("event_type")):
        return False, "bad_condition", None
    payload = copy.deepcopy(data)
    sentinel_map: dict = {}
    swapped = []
    for entry in payload.get("conditions") or ():
        ok, new_entry = _flow22_substitute_entry(entry, missing, sentinel_map)
        if not ok:
            return False, "bad_condition", None
        swapped.append(new_entry)
    payload["conditions"] = swapped
    ok, reason, normalised = flow_core.validate_rule(payload)
    if not ok:
        return ok, reason, normalised
    normalised = dict(normalised)
    normalised["conditions"] = [
        _flow22_restore_entry(c, sentinel_map, strip_not=True)
        for c in (normalised.get("conditions") or ())
    ]
    return True, "ok", normalised


def _flow22_substitute_graph(graph, missing):
    """(transformed_graph, sentinel_map) or (None, None) on a bad leaf."""
    if not isinstance(graph, dict):
        return None, None
    transformed = copy.deepcopy(graph)
    sentinel_map: dict = {}
    for node in transformed.get("nodes") or ():
        if not isinstance(node, dict) or node.get("type") != "condition":
            continue
        kind = node.get("kind")
        params = node.get("params")
        if kind in missing:
            if not isinstance(params, dict):
                return None, None
            normalised = _flow22_validate_leaf({"kind": kind, **params})
            if normalised is None:
                return None, None
            leaf = _flow22_sentinel_leaf(normalised, sentinel_map)
            node["kind"] = leaf["kind"]
            new_params = {"level": leaf["level"]}
            if leaf.get("not") is True:
                new_params["not"] = True
            node["params"] = new_params
        elif kind in ("or", "not", "any_of") and isinstance(params, dict):
            for key in ("children", "any_of"):
                children = params.get(key)
                if not isinstance(children, (list, tuple)):
                    continue
                swapped = []
                for child in children:
                    ok, new_child = _flow22_substitute_entry(
                        child, missing, sentinel_map)
                    if not ok:
                        return None, None
                    swapped.append(new_child)
                params[key] = swapped
    return transformed, sentinel_map


def _flow22_missing_in_graph(graph, missing) -> bool:
    if not isinstance(graph, dict):
        return False
    for node in graph.get("nodes") or ():
        if not isinstance(node, dict) or node.get("type") != "condition":
            continue
        if node.get("kind") in missing:
            return True
        params = node.get("params")
        if isinstance(params, dict) and _flow22_tree_has_kind(params, missing):
            return True
    return False


def _flow_validate_graph(graph):
    """``core.validate_graph`` with the FLOW22 fallback (see block)."""
    flow_core = _flow_core()
    missing = set(_flow22_missing_kinds(flow_core))
    if not missing or not _flow22_missing_in_graph(graph, missing):
        return flow_core.validate_graph(graph)
    transformed, sentinel_map = _flow22_substitute_graph(graph, missing)
    if transformed is None:
        return False, "bad_params", None
    ok, reason, chain = flow_core.validate_graph(transformed)
    if not ok:
        return ok, reason, chain
    restored = []
    for node in chain or ():
        node = dict(node)
        params = node.get("params") or {}
        if (node.get("kind") == "level_at_least"
                and isinstance(params, dict)
                and params.get("level") in sentinel_map):
            saved = sentinel_map[params["level"]]
            node["kind"] = saved["kind"]
            node["params"] = {k: v for k, v in saved.items() if k != "kind"}
        else:
            node["params"] = _flow22_restore_entry(
                params, sentinel_map, strip_not=False)
        restored.append(node)
    return True, "ok", restored


def _flow_graph_to_rule(graph, name=""):
    """``core.graph_to_rule`` with the FLOW22 fallback (see block)."""
    flow_core = _flow_core()
    missing = set(_flow22_missing_kinds(flow_core))
    if not missing or not _flow22_missing_in_graph(graph, missing):
        return flow_core.graph_to_rule(graph, name=name)
    transformed, sentinel_map = _flow22_substitute_graph(graph, missing)
    if transformed is None:
        return False, "bad_params", None
    _trigger_kind = next(
        (n.get("kind") for n in (graph.get("nodes") or ())
         if isinstance(n, dict) and n.get("type") == "trigger"), None)
    if _flow22_message_context_violation(
            [n.get("params") if n.get("kind") in ("or", "not", "any_of")
             else {"kind": n.get("kind")}
             for n in (graph.get("nodes") or ())
             if isinstance(n, dict) and n.get("type") == "condition"],
            _trigger_kind):
        return False, "bad_condition", None
    ok, reason, normalised = flow_core.graph_to_rule(transformed, name=name)
    if not ok:
        return ok, reason, normalised
    normalised = dict(normalised)
    normalised["conditions"] = [
        _flow22_restore_entry(c, sentinel_map, strip_not=True)
        for c in (normalised.get("conditions") or ())
    ]
    return True, "ok", normalised


def _flow22_fact_int(event, keys):
    """Fact lookup fail-closed: bools/non-numerics read as unavailable."""
    for key in keys:
        if key in event:
            value = event.get(key)
            if isinstance(value, bool):
                return None
            if isinstance(value, int):
                return value
            if isinstance(value, str) and value.strip().isascii():
                try:
                    return int(value.strip())
                except ValueError:
                    return None
            return None
    return None


def _flow22_leaf_matches(leaf, event) -> bool:
    """Fallback base match for one validated FLOW22 leaf (fail-closed).

    Mirrors core's content-leaf gates (message_created + guild) for
    the two content facts and core's missing/non-numeric/bool fact
    handling for the rest; hour windows are half-open [start, end)
    in UTC, wrapping past midnight when start > end.
    """
    kind = leaf.get("kind")
    if kind in ("content_has_attachment", "content_length_at_least"):
        if event.get("type") != "message_created" or not event.get("guild_id"):
            return False
        if event.get("is_command_invocation"):
            return False
    if kind == "content_has_attachment":
        for key in _FLOW22_ATTACHMENT_KEYS:
            if key in event:
                value = event.get(key)
                if isinstance(value, bool):
                    return value
                if isinstance(value, int):
                    return value > 0
                return False
        count = _flow22_fact_int(event, _FLOW22_ATTACHMENT_COUNT_KEYS)
        if count is not None:
            return count > 0
        attachments = event.get("attachments")
        if isinstance(attachments, (list, tuple, set)):
            return len(attachments) > 0
        return False
    if kind == "content_length_at_least":
        length = _flow22_fact_int(event, _FLOW22_CONTENT_LENGTH_KEYS)
        return length is not None and length >= int(leaf.get("min_chars") or 0)
    if kind == "hour_in_window":
        hour = _flow22_fact_int(event, _FLOW22_UTC_HOUR_KEYS)
        if hour is None or not (0 <= hour <= 23):
            return False
        start = int(leaf.get("start_hour"))
        end = int(leaf.get("end_hour"))
        if start < end:
            return start <= hour < end
        if start > end:
            return hour >= start or hour < end
        return False
    if kind == "member_count_at_least":
        count = _flow22_fact_int(event, _FLOW22_MEMBER_COUNT_KEYS)
        return count is not None and count >= int(leaf.get("min_count") or 0)
    if kind == "account_age_days_at_least":
        age = _flow22_fact_int(event, _FLOW22_ACCOUNT_AGE_KEYS)
        return age is not None and age >= int(leaf.get("min_days") or 0)
    return False


def _flow22_eval_entry(entry, event, flow_core, missing, depth=0):
    """Tri-state tree eval for the fallback (True/False/None=malformed).

    Subtrees without FLOW22 kinds delegate to core's own leaf check
    so genuine-kind semantics (shape poison included) stay core's;
    groups mirror core's depth/child-count malformed rules.
    """
    if not isinstance(entry, dict):
        return None
    max_depth = int(getattr(flow_core, "MAX_BOOL_GROUP_DEPTH", 2) or 2)
    if "any_of" in entry or "op" in entry:
        if "any_of" in entry:
            if set(entry) != {"any_of"}:
                return None
            op, children = "or", entry.get("any_of")
        else:
            if set(entry) != {"op", "children"}:
                return None
            op, children = entry.get("op"), entry.get("children")
            if op not in (getattr(flow_core, "BOOL_OPS", ("or", "not")) or ()):
                return None
        if depth + 1 > max_depth or not isinstance(children, (list, tuple)):
            return None
        if op == "not" and len(children) != 1:
            return None
        if op == "or" and len(children) < 2:
            return None
        results = [
            _flow22_eval_entry(c, event, flow_core, missing, depth + 1)
            for c in children
        ]
        if any(r is None for r in results):
            return None
        return (not results[0]) if op == "not" else any(results)
    kind = entry.get("kind")
    if kind in missing:
        leaf = _flow22_validate_leaf(entry)
        if leaf is None:
            return None
        base = _flow22_leaf_matches(leaf, event)
        return (not base) if leaf.get("not") is True else base
    shape_ok = getattr(flow_core, "_leaf_shape_ok", None)
    if callable(shape_ok) and not shape_ok(entry):
        return None
    if "not" in entry and entry.get("not") is not True:
        return None
    base_entry = {k: v for k, v in entry.items() if k != "not"}
    base = bool(flow_core.condition_matches(base_entry, event))
    return (not base) if entry.get("not") is True else base


def _flow22_conditions_match(conditions, event, flow_core, missing) -> bool:
    """Fallback ``conditions_match`` used only pre-merge (see block)."""
    if conditions is None:
        return True
    if not isinstance(conditions, (list, tuple)):
        return False
    max_leaves = int(getattr(flow_core, "MAX_LEAF_CONDITIONS_PER_RULE", 3) or 3)
    leaves = []

    def _collect(node):
        if isinstance(node, dict):
            if "any_of" in node:
                for c in node.get("any_of") or ():
                    _collect(c)
            elif "op" in node:
                for c in node.get("children") or ():
                    _collect(c)
            else:
                leaves.append(node)
        else:
            leaves.append(node)

    for entry in conditions:
        _collect(entry)
    if len(leaves) > max_leaves:
        return False
    return all(
        _flow22_eval_entry(entry, event, flow_core, missing) is True
        for entry in conditions
    )


def _flow22_dispatch_copy_conditions(conditions, event, missing):
    """Conditions copy core can dispatch: each FLOW22 leaf swapped for
    a role leaf whose base truth equals the fallback base truth."""
    actor_roles = {str(r) for r in (event.get("actor_role_ids") or ())}
    absent_role = next(
        (c for c in ("999888777666555444", "999888777666555445",
                     "999888777666555446") if c not in actor_roles),
        "999888777666555444")

    def _swap(entry):
        if not isinstance(entry, dict):
            return copy.deepcopy(entry)
        if entry.get("kind") in missing and "op" not in entry \
                and "any_of" not in entry:
            leaf = _flow22_validate_leaf(entry) or entry
            base = _flow22_leaf_matches(leaf, event)
            return {"kind": "actor_lacks_role" if base else "actor_has_role",
                    "role_id": absent_role}
        swapped = {}
        for key, value in entry.items():
            if key in ("children", "any_of") and isinstance(value, (list, tuple)):
                swapped[key] = [_swap(c) for c in value]
            else:
                swapped[key] = copy.deepcopy(value)
        return swapped

    return [_swap(c) for c in (conditions or ())]


def _flow_condition_payload(cond) -> dict:
    """Shape one condition (leaf or group) for ``validate_rule``.

    Groups serialise as the design's ``{"op", "children"}`` tree;
    leaves keep only their non-None params. Voice/stream duration
    leaves normalise their ``voice_minutes``/``stream_minutes``
    aliases onto the sibling core's ``minutes`` param (explicit
    ``minutes`` wins) so both spellings reach core in its shape.
    """
    if cond.op:
        return {
            "op": cond.op,
            "children": [_flow_condition_payload(c) for c in (cond.children or [])],
        }
    minutes = cond.minutes
    if minutes is None:
        kind = str(cond.kind or "")
        if "stream" in kind:
            minutes = cond.stream_minutes
        elif "voice" in kind:
            minutes = cond.voice_minutes
    return {k: v for k, v in (
        ("kind", cond.kind), ("level", cond.level),
        ("role_id", cond.role_id), ("channel_id", cond.channel_id),
        ("literal", cond.literal), ("count", cond.count),
        ("window_seconds", cond.window_seconds), ("minutes", minutes),
        ("actor_id", cond.actor_id),
        ("min_chars", cond.min_chars), ("start_hour", cond.start_hour),
        ("end_hour", cond.end_hour), ("min_count", cond.min_count),
        ("min_days", cond.min_days),
    ) if v is not None}


def _flow_action_payload(action) -> dict:
    """Shape one action for ``validate_rule``.

    Counterpart of ``_flow_condition_payload``: keeps only non-None
    params (a ``color`` of ``0`` — black — is kept, core normalises
    palette/hex colours at save). send_embed fields (title, template
    as description, color, footer) pass through unchanged; core
    validate_rule stays sole authority for caps/colour shape.
    """
    return {k: v for k, v in (
        ("kind", action.kind), ("title", action.title),
        ("template", action.template), ("color", action.color),
        ("footer", action.footer), ("channel_id", action.channel_id),
        ("role_id", action.role_id), ("minutes", action.minutes),
        ("flow_command_key", action.flow_command_key),
        ("flow_args", action.flow_args),
    ) if v is not None}


def _flow_rule_payload(req: FlowRuleCreate) -> dict:
    """Shape a request body for ``core.flows.validate_rule``."""
    return {
        "name": req.name or "",
        "event_type": req.event_type,
        "conditions": [
            _flow_condition_payload(c) for c in (req.conditions or [])
        ],
        "actions": [
            _flow_action_payload(a) for a in (req.actions or [])
        ],
    }


def _flow_cooldown(req: FlowRuleCreate) -> int:
    try:
        return max(0, min(86400, int(req.cooldown_seconds or 0)))
    except (TypeError, ValueError):
        return 0


def _flow_resolve_rule_payload(req: FlowRuleCreate):
    """(normalised, cooldown_seconds) for a create/update body.

    Preset quick-create: when ``preset`` is set, expansion is
    server-side through ``core.flows.expand_preset`` (the same
    authority the ``/akıs`` command path uses) and the expanded rule
    is re-run through ``validate_rule`` — expand_preset already
    validates, but the endpoint never trusts a second shape. Empty
    preset params are dropped so the preset defaults apply; a
    supplied ``event_type``/``actions`` alongside ``preset`` is
    ignored (the preset is authoritative). Raises 400 carrying the
    core reason token (an existing ``flows.<reason>`` locale key).
    """
    flow_core = _flow_core()
    if req.preset:
        params = {
            str(k): v for k, v in (req.preset_params or {}).items()
            if v is not None and not (isinstance(v, str) and not v.strip())
        }
        rule_name = str(req.name or "").strip() or None
        expanded, reason = flow_core.expand_preset(
            req.preset, params, rule_name=rule_name)
        if expanded is None:
            raise HTTPException(
                status_code=400, detail=f"Invalid preset ({reason}).")
        expanded_cooldown = expanded.get("cooldown_seconds")
        ok, reason, normalised = _flow_validate_rule(expanded)
        if not ok:
            raise HTTPException(
                status_code=400, detail=f"Invalid rule ({reason}).")
        cooldown = _flow_cooldown(req)
        if not cooldown and expanded_cooldown:
            try:
                cooldown = max(0, min(86400, int(expanded_cooldown)))
            except (TypeError, ValueError):
                cooldown = 0
        return normalised, cooldown
    ok, reason, normalised = _flow_validate_rule(_flow_rule_payload(req))
    if not ok:
        raise HTTPException(status_code=400, detail=f"Invalid rule ({reason}).")
    return normalised, _flow_cooldown(req)


async def _flow_rule_view(guild_id, record) -> dict:
    """Stored rule record plus its recorded dry-run count (enable gate)."""
    view = dict(record)
    try:
        view["dry_run_count"] = await shared_db.count_flow_dry_runs(
            str(guild_id), str(record.get("id") or ""),
            str(record.get("version") or ""),
        )
    except Exception:
        view["dry_run_count"] = 0
    return view


async def _flow_load_rule(guild_id, rule_id) -> dict:
    record = await shared_db.get_flow_rule(str(guild_id), str(rule_id))
    if record is None:
        raise HTTPException(status_code=404, detail="Flow rule not found.")
    return record


async def _flow_owner_snapshot(guild_id, user_id) -> list:
    """Enable-time owner role snapshot from the synced role list.

    The bot overwrites this with live member roles on its own enable
    path; the dashboard has no gateway, so ``user_current_roles`` (kept
    in sync by the bot) is the observable source here. Load failures
    raise ``_FlowCeilingUnavailable`` (callers fail closed with 503):
    returning ``[]`` on error let the snapshot-subset ceiling check
    pass vacuously for rules whose authority was never verified
    (H-2/M-7).
    """
    if not user_id:
        raise _FlowCeilingUnavailable("owner snapshot: missing owner id")
    try:
        async with await get_db_connection() as conn:
            if not conn or not conn.conn:
                raise _FlowCeilingUnavailable("owner snapshot: no db connection")
            c = conn.cursor()
            await c.execute(
                "SELECT role_id FROM user_current_roles WHERE guild_id = ? AND user_id = ?",
                (str(guild_id), str(user_id)),
            )
            rows = await c.fetchall()
            return [str(r["role_id"]) for r in rows or ()]
    except _FlowCeilingUnavailable:
        raise
    except Exception as exc:
        raise _FlowCeilingUnavailable(f"owner snapshot load failed: {exc}") from exc


def _flow_collect_leaves(entries, _negated=False):
    """(positive, negated) leaves of a condition tree for dry-run events.

    Mirrors Commands/flows.py ``_synthetic_event``: AND positions and
    an OR group's first member are targeted positively; leaves under
    a NOT (canonical op group or alias ``not: True``) are negated.
    """
    positive, negated = [], []

    def _walk(entry, neg):
        if not isinstance(entry, dict):
            return
        if "op" in entry or "any_of" in entry:
            op = entry.get("op") or "or"
            children = (entry.get("children") if "op" in entry
                        else entry.get("any_of")) or ()
            if op == "not":
                for child in children:
                    _walk(child, True)
            elif op == "or" and children:
                _walk(children[0], neg)
            return
        if neg or entry.get("not") is True:
            negated.append(entry)
        else:
            positive.append(entry)

    for _entry in entries or ():
        _walk(_entry, _negated)
    return positive, negated


def _flow_positive_leaves(entries):
    return _flow_collect_leaves(entries)[0]


def _flow_negated_leaves(entries):
    return _flow_collect_leaves(entries)[1]


# Placeholder snowflake for synthetic message_created previews (bot
# parity: the bot event carries ctx.message.id). Dry-run only.
_FLOW_SYNTHETIC_MESSAGE_ID = "1"


def _flow_synthetic_event(record, guild_id, caller_user_id, req) -> dict:
    """Dict-only mirror of the bot's ``_synthetic_event`` (Commands/flows.py).

    Defaults satisfy the rule's own conditions; request fixture fields
    override individual values for previewing other branches.
    """
    req = req or FlowDryRunReq()
    actor_id = str(req.actor_id or caller_user_id or "")
    level_value = 15
    old_level = 14
    channel_id = str(req.channel_id) if req.channel_id else None
    # FLOW6: walk the condition tree like the bot-side synthetic
    # event — target AND-position leaves and an OR group's first
    # member, never target NOT-wrapped leaves.
    _positive = _flow_positive_leaves(record.get("conditions") or ())
    _negated = _flow_negated_leaves(record.get("conditions") or ())
    for condition in _positive:
        if condition.get("kind") == "level_at_least":
            level_value = int(condition.get("level") or 15)
            old_level = level_value - 1
        elif condition.get("kind") == "channel_is" and condition.get("channel_id"):
            channel_id = str(condition["channel_id"])
        elif (condition.get("kind") == "actor_is" and not req.actor_id
              and condition.get("actor_id")):
            # Mirror _dry_run_member: the default preview actor is the
            # configured user so the event satisfies the rule's own
            # condition. An explicit req.actor_id fixture still wins
            # (previewing other branches stays possible), and a
            # tampered non-ASCII configured id never becomes the actor.
            configured = str(condition["actor_id"])
            if configured.isascii() and configured.isdigit() and len(configured) <= 32:
                actor_id = configured
    if req.level is not None:
        level_value = int(req.level)
    if req.old_level is not None:
        old_level = int(req.old_level)
    role_id = None
    for action in record.get("actions") or ():
        if action.get("role_id"):
            role_id = str(action["role_id"])
            break
    actor_role_ids = {str(r) for r in (req.actor_role_ids or ())}
    for condition in _positive:
        if condition.get("kind") == "actor_has_role":
            actor_role_ids.add(str(condition["role_id"]))
    for condition in _negated:
        if condition.get("kind") == "actor_has_role":
            actor_role_ids.discard(str(condition.get("role_id")))
    values = {
        "user_id": actor_id,
        "user_name": "",
        "server_name": "",
        "channel_id": channel_id,
        "channel_name": "",
        "role_id": role_id,
        "level": level_value,
    }
    if req.values:
        values.update({k: v for k, v in req.values.items() if v is not None})
    # Voice-time dry-run parity (mirror of Commands/flows.py
    # ``_synthetic_event``, persona-p4): synthesize cumulative totals
    # meeting each targeted voice/stream threshold (max wins), so a
    # voice_minutes_at_least rule can pass its prescribed
    # create -> test -> enable dry-run. An explicit req.values
    # fixture still wins for previewing other branches. Live events
    # are unaffected (this is a preview-only synthetic dict), and
    # core ``condition_matches`` stays fail-closed on missing /
    # non-numeric / bool totals.
    _voice_minutes = None
    _stream_minutes = None
    for condition in _positive:
        _kind = condition.get("kind")
        if _kind in ("voice_minutes_at_least", "stream_minutes_at_least"):
            try:
                _mins = int(condition.get("minutes") or 0)
            except (TypeError, ValueError):
                _mins = 0
            if _mins > 0:
                if _kind == "voice_minutes_at_least":
                    _voice_minutes = max(_voice_minutes or 0, _mins)
                else:
                    _stream_minutes = max(_stream_minutes or 0, _mins)
    if isinstance(req.values, dict):
        if req.values.get("voice_minutes") is not None:
            _voice_minutes = req.values.get("voice_minutes")
        if req.values.get("stream_minutes") is not None:
            _stream_minutes = req.values.get("stream_minutes")
    # Content dry-run parity (mirror of Commands/flows.py
    # ``_synthetic_event`` §4.4): build the ephemeral match view from
    # the rule's OWN positive content literals (admin-authored, joined
    # exactly like the bot), so content_contains/prefix/word/exact can
    # earn a web dry-run credit; negated and non-first OR leaves are
    # already excluded via ``_positive``. An explicit
    # ``_content_match_view`` in req.values still wins (previewing a
    # non-matching branch), mirroring the voice fixture override.
    # The view lives only on this preview dict — never persisted and
    # never executed on Discord.
    _content_view = None
    try:
        _content_kinds = _flow_core().CONTENT_CONDITION_KINDS
    except Exception:
        _content_kinds = frozenset({
            "content_exact", "content_prefix", "content_contains",
            "content_word"})
    _lits = [str(c.get("literal") or "") for c in _positive
             if c.get("kind") in _content_kinds and c.get("literal")]
    if _lits:
        _content_view = _lits[0] if len(_lits) == 1 else " ".join(_lits)
        try:
            _cap = int(_flow_core().CONTENT_EXAMINE_MAX_CHARS)
        except Exception:
            _cap = 2000
        _content_view = _content_view[:_cap]
    if isinstance(req.values, dict) and "_content_match_view" in req.values:
        _content_view = req.values.get("_content_match_view")
    # Synthetic message reference (bot parity): the bot event carries
    # the invoking message's id, and add_reaction refuses to preview
    # without a snowflake message_id (or ctx message_present). The
    # web has no Discord message to borrow, so synthesize a
    # placeholder snowflake for message_created previews — dry-run
    # only, nothing executes on Discord. An explicit values fixture
    # (``message_id``) wins for previewing other branches.
    _message_id = None
    if isinstance(req.values, dict) and req.values.get("message_id") is not None:
        _message_id = str(req.values.get("message_id"))
    elif record.get("event_type") == "message_created":
        _message_id = _FLOW_SYNTHETIC_MESSAGE_ID
    # FLOW22 dry-run parity (mirror of the voice/content synthesis
    # above): synthesize the facts the five new kinds read so a rule
    # using them can earn its prescribed create -> test -> enable
    # dry-run — attachment presence, content length, UTC hour,
    # member count, account age. Positive leaves are targeted (max
    # wins, hour takes the window start); negated / non-first-OR
    # leaves are not synthesized, exactly like voice totals. An
    # explicit req.values fixture (any accepted alias key) still
    # wins for previewing other branches, presence included (an
    # explicit None previews the fail-closed branch). Facts live
    # only on this preview dict under every accepted top-level key
    # spelling (see _FLOW22_*_KEYS) plus the primary keys in
    # ``values``; core stays the sole evaluator and fails closed
    # when a fact is unavailable.
    _attachment_present = None
    _content_length = None
    _utc_hour = None
    _member_count = None
    _account_age_days = None
    for condition in _positive:
        _kind = condition.get("kind")
        if _kind == "content_has_attachment":
            _attachment_present = True
        elif _kind == "content_length_at_least":
            _mins = _flow22_strict_int(condition.get("min_chars"))
            if _mins is not None and _mins > 0:
                _content_length = max(_content_length or 0, _mins)
        elif _kind == "hour_in_window" and _utc_hour is None:
            _start = _flow22_strict_int(condition.get("start_hour"))
            if _start is not None and 0 <= _start <= 23:
                _utc_hour = _start
        elif _kind == "member_count_at_least":
            _min_count = _flow22_strict_int(condition.get("min_count"))
            if _min_count is not None and _min_count > 0:
                _member_count = max(_member_count or 0, _min_count)
        elif _kind == "account_age_days_at_least":
            _min_days = _flow22_strict_int(condition.get("min_days"))
            if _min_days is not None and _min_days >= 0:
                _account_age_days = max(_account_age_days or 0, _min_days)
    if _content_length is not None and isinstance(_content_view, str) \
            and len(_content_view) > _content_length:
        _content_length = len(_content_view)

    # Negated leaves are falsified (corekinds parity): facts are set
    # so a NOT-wrapped leaf evaluates false and the preview earns its
    # prescribed pass, skipped when the same kind is also positive.
    _positive_kinds = {c.get("kind") for c in _positive}
    for condition in _negated:
        _kind = condition.get("kind")
        if _kind in _positive_kinds:
            continue
        if _kind == "content_has_attachment":
            _attachment_present = False
        elif _kind == "content_length_at_least":
            _content_length = 0
        elif _kind == "hour_in_window":
            _end = _flow22_strict_int(condition.get("end_hour"))
            if _end is not None and 0 <= _end <= 23:
                _utc_hour = _end
        elif _kind == "member_count_at_least":
            _member_count = 0
        elif _kind == "account_age_days_at_least":
            _need = _flow22_strict_int(condition.get("min_days"))
            _account_age_days = 0 if (_need or 0) > 0 else None

    def _flow22_fixture(keys):
        if isinstance(req.values, dict):
            for _key in keys:
                if _key in req.values:
                    return True, req.values.get(_key)
        return False, None

    _has_fixture, _value = _flow22_fixture(
        _FLOW22_ATTACHMENT_KEYS + _FLOW22_ATTACHMENT_COUNT_KEYS
        + ("attachments",))
    if _has_fixture:
        if isinstance(_value, bool):
            _attachment_present = _value
        elif isinstance(_value, int):
            _attachment_present = _value > 0
        elif isinstance(_value, (list, tuple, set)):
            _attachment_present = len(_value) > 0
        else:
            _attachment_present = None
    _has_fixture, _value = _flow22_fixture(_FLOW22_CONTENT_LENGTH_KEYS)
    if _has_fixture:
        _content_length = _value
    _has_fixture, _value = _flow22_fixture(_FLOW22_UTC_HOUR_KEYS)
    if _has_fixture:
        _utc_hour = _value
    _has_fixture, _value = _flow22_fixture(_FLOW22_MEMBER_COUNT_KEYS)
    if _has_fixture:
        _member_count = _value
    _has_fixture, _value = _flow22_fixture(_FLOW22_ACCOUNT_AGE_KEYS)
    if _has_fixture:
        _account_age_days = _value
    # An explicit event_timestamp fixture derives the UTC hour the
    # way core's hour reader does (timestamp wins over a synthesized
    # window start; an explicit hour-alias fixture above still loses
    # to it, matching the bot-side synthetic event).
    _event_timestamp = None
    if isinstance(req.values, dict) and req.values.get("event_timestamp") \
            is not None:
        _event_timestamp = req.values.get("event_timestamp")
        try:
            _moment = datetime.fromisoformat(str(_event_timestamp))
            if _moment.tzinfo is not None:
                _moment = _moment.astimezone(timezone.utc)
            _utc_hour = _moment.hour
        except (TypeError, ValueError):
            pass
    if _event_timestamp is None and isinstance(_utc_hour, int) \
            and not isinstance(_utc_hour, bool) and 0 <= _utc_hour <= 23:
        _event_timestamp = "2024-01-01T%02d:00:00+00:00" % _utc_hour
    if _attachment_present is None:
        _attachment_count = None
    else:
        _attachment_count = 1 if _attachment_present else 0
    values.update({
        "has_attachment": _attachment_present,
        "content_length": _content_length,
        "utc_hour": _utc_hour,
        "member_count": _member_count,
        "account_age_days": _account_age_days,
    })
    return {
        "type": record.get("event_type"),
        "guild_id": str(guild_id),
        "actor_id": actor_id or None,
        "actor_is_bot": False,
        "actor_role_ids": actor_role_ids,
        "channel_id": channel_id,
        "message_id": _message_id,
        "level": level_value,
        "old_level": old_level,
        "voice_minutes": _voice_minutes,
        "stream_minutes": _stream_minutes,
        # FLOW22 preview facts (synthesized/fixture values above):
        # every accepted top-level spelling carries the same fact so
        # dispatch reads the preview exactly as seeded.
        "has_attachment": _attachment_present,
        "_has_attachment": _attachment_present,
        "has_attachments": _attachment_present,
        "attachments_present": _attachment_present,
        "attachment_count": _attachment_count,
        "attachments_count": _attachment_count,
        "attachments": (None if _attachment_present is None
                        else [{}] if _attachment_present else []),
        "content_length": _content_length,
        "message_content_length": _content_length,
        "message_length": _content_length,
        "_content_length": _content_length,
        "content_len": _content_length,
        "utc_hour": _utc_hour,
        "event_hour_utc": _utc_hour,
        "event_hour": _utc_hour,
        "event_timestamp": _event_timestamp,
        "hour_utc": _utc_hour,
        "current_hour_utc": _utc_hour,
        "hour_of_day_utc": _utc_hour,
        "current_hour": _utc_hour,
        "member_count": _member_count,
        "guild_member_count": _member_count,
        "server_member_count": _member_count,
        "guild_size": _member_count,
        "account_age_days": _account_age_days,
        "actor_account_age_days": _account_age_days,
        "user_account_age_days": _account_age_days,
        "trace_id": f"test:{record.get('id')}",
        "depth": 0,
        "origin": "user",
        "_content_match_view": _content_view,
        "values": values,
    }


class _FlowCeilingUnavailable(Exception):
    """Ceiling facts could not be loaded; enable/dry-run fail closed (503)."""


# Discord permission bits -> flag names (same names the bot's
# ``_perm_flags`` collects; stable REST bitfield values).
_FLOW_PERMISSION_BITS = {
    0x2: "kick_members",
    0x4: "ban_members",
    0x8: "administrator",
    0x10: "manage_channels",
    0x20: "manage_guild",
    0x40: "add_reactions",
    0x400: "view_channel",
    0x800: "send_messages",
    0x4000: "embed_links",
    0x2000: "manage_messages",
    0x20000: "mention_everyone",
    0x8000000: "manage_nicknames",
    0x10000000: "manage_roles",
    0x20000000: "manage_webhooks",
    0x10000000000: "moderate_members",
}
_FLOW_ALL_PERMISSION_NAMES = frozenset(_FLOW_PERMISSION_BITS.values())


def _flow_perm_names(bits) -> set:
    try:
        bits = int(bits or 0)
    except (TypeError, ValueError):
        raise _FlowCeilingUnavailable("malformed permission bitfield")
    names = {name for bit, name in _FLOW_PERMISSION_BITS.items() if bits & bit}
    if "administrator" in names:
        # discord.py guild_permissions expands administrator (and guild
        # ownership) to every flag; mirror that so bot-side direct
        # membership checks in ceiling_denial behave identically.
        names |= _FLOW_ALL_PERMISSION_NAMES
    return names


def _flow_discord_get(path: str):
    """GET a Discord REST path with the bot token (same pattern as the
    role search endpoint). Any transport/HTTP failure raises
    ``_FlowCeilingUnavailable`` except a 404, returned as ``None`` so
    callers can record a loaded not-found fact (e.g. owner left)."""
    token = os.getenv("DISCORD_TOKEN") or DISCORD_TOKEN
    if not token:
        raise _FlowCeilingUnavailable("discord token unavailable")
    try:
        res = requests.get(
            f"https://discord.com/api/v10{path}",
            headers={"Authorization": f"Bot {token}"},
            timeout=5,
        )
    except Exception as exc:
        raise _FlowCeilingUnavailable(f"discord rest failed: {exc}") from exc
    if res.status_code == 404:
        return None
    if res.status_code != 200:
        raise _FlowCeilingUnavailable(
            f"discord rest {path} -> HTTP {res.status_code}")
    try:
        return res.json()
    except Exception as exc:
        raise _FlowCeilingUnavailable("discord rest returned invalid json") from exc


def _flow_member_facts(guild_id, user_id, roles_by_id, guild_owner_id) -> dict:
    """One member's REST facts: membership, roles, top position, perms.

    Permissions are the union of the @everyone role and the member's
    roles (guild-level, exactly what discord.py guild_permissions
    computes before channel overwrites); the guild owner expands to
    all flags, mirroring discord.py.
    """
    empty = {
        "is_member": False,
        "role_ids": set(),
        "top_position": None,
        "permissions": set(),
        "is_guild_owner": False,
    }
    if not user_id:
        return empty
    member = _flow_discord_get(f"/guilds/{guild_id}/members/{user_id}")
    if member is None:
        return empty
    role_ids = {str(r) for r in (member.get("roles") or ())}
    everyone = roles_by_id.get(str(guild_id)) or {"position": 0, "permissions": 0}
    bits = int(everyone.get("permissions") or 0)
    top = int(everyone.get("position") or 0)
    for role_id in role_ids:
        role = roles_by_id.get(role_id)
        if role is None:
            raise _FlowCeilingUnavailable(
                f"member role {role_id} missing from guild roles")
        bits |= int(role.get("permissions") or 0)
        top = max(top, int(role.get("position") or 0))
    is_owner = str(user_id) == str(guild_owner_id or "")
    perms = _flow_perm_names(bits)
    if is_owner:
        perms |= _FLOW_ALL_PERMISSION_NAMES
    return {
        "is_member": True,
        "role_ids": role_ids,
        "top_position": top,
        "permissions": perms,
        "is_guild_owner": is_owner,
    }


def _flow_ceiling_facts(guild_id, owner_id, actor_id=None) -> dict:
    """Load the freshest server-side ceiling facts for a flows rule.

    The synced DB carries no permission bitfields or role positions,
    so these facts come live from Discord REST with the bot token
    (guild owner, role positions/permissions, bot member, rule-owner
    member, and optionally the dry-run actor member). Raises
    ``_FlowCeilingUnavailable`` on any load failure — callers turn
    that into a fail-closed 503, never an empty/vacuous pass.
    """
    guild = _flow_discord_get(f"/guilds/{guild_id}")
    if guild is None:
        raise _FlowCeilingUnavailable("guild not found via discord rest")
    guild_owner_id = str(guild.get("owner_id") or "")
    raw_roles = _flow_discord_get(f"/guilds/{guild_id}/roles")
    if raw_roles is None or not isinstance(raw_roles, list):
        raise _FlowCeilingUnavailable("guild roles unavailable via discord rest")
    roles_by_id = {}
    for role in raw_roles:
        if not isinstance(role, dict) or not role.get("id"):
            raise _FlowCeilingUnavailable("malformed guild role in rest payload")
        roles_by_id[str(role["id"])] = {
            "position": int(role.get("position") or 0),
            "permissions": int(role.get("permissions") or 0),
        }
    # Channel existence is auxiliary (the bot re-checks send-channel
    # permissions at fire time); an unloadable channel list degrades
    # to "unknown" instead of failing the whole ceiling load.
    channel_ids = None
    try:
        raw_channels = _flow_discord_get(f"/guilds/{guild_id}/channels")
    except _FlowCeilingUnavailable:
        raw_channels = None
    if isinstance(raw_channels, list):
        channel_ids = {str(c["id"]) for c in raw_channels
                       if isinstance(c, dict) and c.get("id")}
    owner = _flow_member_facts(guild_id, owner_id, roles_by_id, guild_owner_id)
    bot = _flow_member_facts(guild_id, "@me", roles_by_id, guild_owner_id)
    actor = None
    if actor_id:
        actor = _flow_member_facts(guild_id, actor_id, roles_by_id, guild_owner_id)
    bot_owner_ids = {part.strip() for part in
                     str(os.getenv("OWNER_ID") or "").split(",") if part.strip()}
    return {
        "guild_owner_id": guild_owner_id,
        "roles_by_id": roles_by_id,
        "channel_ids": channel_ids,
        "bot_owner_ids": bot_owner_ids,
        "owner_is_member": owner["is_member"],
        "owner_is_guild_owner": owner["is_guild_owner"],
        "owner_top_position": owner["top_position"],
        "owner_role_ids": owner["role_ids"],
        "owner_permissions": owner["permissions"],
        "bot_top_position": bot["top_position"],
        "bot_permissions": bot["permissions"],
        "actor": actor,
        "actor_id": str(actor_id) if actor_id else None,
        "owner_id": str(owner_id) if owner_id else None,
    }


def _flow_facts_or_503(guild_id, owner_id, actor_id=None) -> dict:
    try:
        return _flow_ceiling_facts(guild_id, owner_id, actor_id=actor_id)
    except _FlowCeilingUnavailable:
        logger.warning("flows api: ceiling facts unavailable (guild=%s owner=%s)",
                       guild_id, owner_id)
        raise HTTPException(
            status_code=503,
            detail="Ceiling facts unavailable; flow enable/dry-run refused.")


def _flow_invoke_target_flags(facts, action, event=None):
    """(invoke_target_missing, invoke_channel_missing) from REST facts.

    Mirrors the cog's ``_build_invoke_ctx`` resolution as far as the
    web facts reach: an ``actor`` ref is missing only when actor facts
    were actually loaded and show a non-member (enable-time / default
    preview shape has no actor facts and is judged at fire time, like
    the target-hierarchy layer); a snowflake member ref that is
    neither the loaded actor nor the rule owner was never loaded here,
    so it fails closed. Channel refs degrade like ``send_message``
    above when the auxiliary channel list is unavailable; the cog
    re-proves the concrete output channel at fire time.
    """
    try:
        args, _reason = _flow_core().validate_invoke_args(
            action.get("flow_command_key"), action.get("flow_args"))
    except Exception:
        return False, False
    if args is None:
        # Bad argv is the dispatcher's/ceiling's verdict to report.
        return False, False
    facts = facts or {}
    actor = facts.get("actor")
    actor_id = facts.get("actor_id")
    # FLOW11 slowmode: the closed schema has no member ref, so there
    # is no member target to be missing (channel-only mutation).
    if "target_member_ref" not in args:
        target_missing = False
        target_ref = None
    else:
        target_ref = args.get("target_member_ref") or "actor"
    if target_ref is None:
        pass
    elif target_ref == "actor":
        target_missing = bool(actor is not None and not actor["is_member"])
    elif actor_id and str(target_ref) == str(actor_id):
        target_missing = bool(actor is None or not actor["is_member"])
    elif facts.get("owner_id") and str(target_ref) == str(facts["owner_id"]):
        target_missing = not bool(facts.get("owner_is_member"))
    else:
        target_missing = True
    channel_ids = facts.get("channel_ids")
    channel_ref = args.get("target_channel_ref") or "event"
    if channel_ref == "event":
        channel_id = (event or {}).get("channel_id") or action.get("channel_id")
        channel_missing = bool(
            channel_id and channel_ids is not None
            and str(channel_id) not in channel_ids)
    else:
        channel_missing = bool(
            channel_ids is not None and str(channel_ref) not in channel_ids)
    return target_missing, channel_missing


def _flow_ceiling_ctx(facts, record, action, event=None, invoke_facts=None) -> dict:
    """Plain-dict ceiling context mirroring the bot's ``_ceiling_ctx``.

    Built from the real REST facts above — no fictional positions or
    permissions. At enable time (no actor facts) the target-member
    keys carry the bot's member=None shape, so the hierarchy layer
    is judged at fire time, exactly like ``Commands/flows`` enable.
    Panic-lock stays neutral (``False``) at enable/dry-run time just
    as the bot enable path sets it: panic is a fire-time gate the
    bot re-checks live. Channel-overwrite facts are not observable
    here, so ``send_message`` channel permissions remain a fire-time
    bot check (``_send_ctx``); channel existence is real.

    ``invoke_command`` actions additionally carry the FLOW-P3 3C
    prefetched gate facts (``invoke_facts``, keyed
    ``(rule_id, flow_command_key)`` like the cog's ``_invoke_context``):
    the per-guild ``flow_command_allowlist`` grant and the
    owner-as-invoker gate. Absent facts stay False — the core
    four-gate evaluation then fails closed (``invoke_guild_denied`` /
    ``invoke_owner_lost``), never a vacuous pass. Bot permissions are
    the guild-level REST flags (the cog's enable-time shape);
    output-channel permissions are re-proven at fire time.
    """
    roles_by_id = facts.get("roles_by_id") or {}
    role_id = str(action.get("role_id")) if action.get("role_id") else None
    target_role = roles_by_id.get(role_id) if role_id else None
    actor = facts.get("actor")
    actor_id = facts.get("actor_id")
    channel_id = action.get("channel_id")
    if not channel_id and event:
        channel_id = event.get("channel_id")
    channel_missing = bool(
        action.get("kind") in ("send_message", "send_embed") and channel_id
        and facts.get("channel_ids") is not None
        and str(channel_id) not in facts["channel_ids"])
    ctx = {
        "guild_unavailable": False,
        "member_not_in_guild": bool(actor and not actor["is_member"]),
        "target_role_missing": bool(role_id) and target_role is None,
        "target_channel_missing": channel_missing,
        "owner_is_member": bool(facts.get("owner_is_member")),
        "owner_is_guild_owner": bool(facts.get("owner_is_guild_owner")),
        "target_member_present": actor is not None and bool(actor["is_member"]),
        "target_member_id": actor_id if actor and actor["is_member"] else None,
        "target_is_bot": False,
        "target_top_position": actor["top_position"] if actor else None,
        "target_member_top_position": actor["top_position"] if actor else None,
        "target_is_guild_owner": bool(actor and actor["is_guild_owner"]),
        "target_is_bot_owner": bool(
            actor_id and actor_id in (facts.get("bot_owner_ids") or set())),
        "owner_top_position": facts.get("owner_top_position"),
        "owner_role_ids": set(facts.get("owner_role_ids") or ()),
        "snapshot_owner_role_ids": {
            str(r) for r in (record.get("owner_role_ids_snapshot") or ())},
        "owner_permissions": set(facts.get("owner_permissions") or ()),
        "bot_top_position": facts.get("bot_top_position"),
        "bot_permissions": set(facts.get("bot_permissions") or ()),
        "target_role_position": (
            target_role["position"] if target_role else None),
        "target_role_permissions": (
            _flow_perm_names(target_role["permissions"]) if target_role else set()),
        "panic_locked": False,
    }
    if action.get("kind") == "invoke_command":
        gate = {}
        if invoke_facts:
            gate = invoke_facts.get(
                (str(record.get("id")), action.get("flow_command_key"))) or {}
        ctx["invoke_guild_granted"] = gate.get("invoke_guild_granted") is True
        ctx["invoke_owner_gate"] = gate.get("invoke_owner_gate") is True
        target_missing, channel_missing_inv = _flow_invoke_target_flags(
            facts, action, event)
        ctx["invoke_target_missing"] = bool(target_missing)
        ctx["invoke_channel_missing"] = bool(channel_missing_inv)
    return ctx


async def _flow_invoke_gate_facts(guild_id, record, facts) -> dict:
    """Prefetch invoke gate facts for one record, mirroring the cog.

    Returns ``{(rule_id, flow_command_key): {"invoke_guild_granted":
    bool, "invoke_owner_gate": bool}}`` for each invoke action. Two
    facts core cannot compute from REST facts alone: the per-guild
    grant (``flow_command_allowlist`` via
    ``shared_db.flow_command_granted``) and the owner-as-invoker gate
    (the manual command's kumiho gate via
    ``evaluate_kumiho_permissions_for_principal``, evaluated for the
    RULE OWNER with the live REST owner facts — roles, administrator
    flag, guild-owner id — never a synthesized ctx). Any failure —
    missing accessor/evaluator, DB error, owner not a member — leaves
    the fact False so core fails closed.
    """
    flow_core = _flow_core()
    out = {}
    facts = facts or {}
    owner_id = str(record.get("created_by") or facts.get("owner_id") or "")
    for action in record.get("actions") or ():
        if (action or {}).get("kind") != "invoke_command":
            continue
        key = action.get("flow_command_key")
        gate = {"invoke_guild_granted": False, "invoke_owner_gate": False}
        entry = flow_core.invoke_registry_entry(key)
        if entry is not None and owner_id:
            grantor = getattr(shared_db, "flow_command_granted", None)
            if grantor is not None:
                try:
                    gate["invoke_guild_granted"] = bool(
                        await grantor(str(guild_id), str(key)))
                except Exception:
                    logger.warning(
                        "flows api: invoke grant check failed (guild=%s key=%s)",
                        guild_id, key)
                    gate["invoke_guild_granted"] = False
            if facts.get("owner_is_member"):
                try:
                    from core.checks import (
                        evaluate_kumiho_permissions_for_principal,
                    )
                except Exception:
                    evaluate_kumiho_permissions_for_principal = None
                if evaluate_kumiho_permissions_for_principal is not None:
                    try:
                        await evaluate_kumiho_permissions_for_principal(
                            shared_db,
                            user_id=owner_id,
                            guild_id=str(guild_id),
                            guild_owner_id=facts.get("guild_owner_id"),
                            is_administrator=bool(
                                "administrator" in
                                (facts.get("owner_permissions") or set())),
                            user_role_ids=[
                                str(r) for r in
                                (facts.get("owner_role_ids") or ())],
                            cmd_name=entry["permission_key"],
                            default_access=entry["default_access"],
                        )
                        gate["invoke_owner_gate"] = True
                    except Exception:
                        gate["invoke_owner_gate"] = False
        out[(str(record.get("id")), key)] = gate
    return out


def _flow_record_has_invoke(record) -> bool:
    return any((a or {}).get("kind") == "invoke_command"
               for a in (record or {}).get("actions") or ())


def _flow_lazy_ctx_for(guild_id, record, actor_id, cache, invoke_facts=None):
    """``ctx_for`` callback loading real ceiling facts on first use.

    Lazy so kill-switch/state/condition short-circuits in the
    dispatcher never pay for REST facts they do not judge; a load
    failure raises ``_FlowCeilingUnavailable`` before any audit row
    is written, so no fictional dry-run can enter the enable gate.
    ``invoke_facts`` (prefetched async gate facts, see
    ``_flow_prepare_ctx_for``) pass through to the ctx builder.
    """

    def ctx_for(rule, action, ev):
        if "facts" not in cache:
            cache["facts"] = _flow_ceiling_facts(
                guild_id, record.get("created_by"), actor_id=actor_id)
        return _flow_ceiling_ctx(
            cache["facts"], rule, action, ev, invoke_facts=invoke_facts)

    return ctx_for


async def _flow_prepare_ctx_for(guild_id, record, actor_id, cache,
                                prefetch_invoke=True):
    """``ctx_for`` for a preview, with invoke gate facts prefetched.

    The owner-as-invoker gate reads the same REST owner facts the
    ceiling ctx is built from, so for invoke rules the facts load
    eagerly (failing closed 503 like the lazy path) and the async
    grant/gate prefetch runs before dispatch — the cog's
    ``_invoke_context`` shape. Callers pass ``prefetch_invoke=False``
    when a kill switch short-circuits the dispatcher before any
    ceiling judgment, preserving the lazy no-facts behavior there.
    """
    invoke_facts = {}
    if prefetch_invoke and _flow_record_has_invoke(record):
        cache["facts"] = _flow_facts_or_503(
            guild_id, record.get("created_by"), actor_id=actor_id)
        invoke_facts = await _flow_invoke_gate_facts(
            guild_id, record, cache["facts"])
    return _flow_lazy_ctx_for(
        guild_id, record, actor_id, cache, invoke_facts=invoke_facts)


def _flow_feature_off_message(switch):
    """English API wording naming the bot-owner switch to flip."""
    return (
        f"This feature is turned off by a bot-owner switch ({switch}): "
        f"ask the bot owner to set {switch}=1 (and restart) - "
        "testing/enabling again before that will keep failing the same way."
    )


def _flow_decision_views(flow_core, record, decisions):
    """Preview decision views; feature_off rows name their switch.

    Reason codes stay exactly as dispatched (audit parity); the
    switch lives only in the display fields added here.
    """
    views = []
    for decision in decisions or ():
        action = decision.get("action") or {}
        view = {
            "rule_id": decision.get("rule_id"),
            "action_kind": action.get("kind"),
            "action_tier": flow_core.action_tier(action),
            "outcome": decision.get("outcome"),
            "reason": decision.get("reason"),
            "dry_run": bool(decision.get("dry_run")),
            "rendered": decision.get("rendered"),
        }
        switch = flow_core.feature_off_switch_for_decision(
            decision, rule=record)
        if switch:
            view["feature_off_switch"] = switch
            view["message"] = _flow_feature_off_message(switch)
        views.append(view)
    return views


def _flow_preview_message(flow_core, record, decisions):
    """Top-level preview message naming the first off switch, or None."""
    switches = flow_core.feature_off_switches_for_decisions(
        decisions, rule=record)
    return _flow_feature_off_message(switches[0]) if switches else None


def _flow_dispatch_or_503(flow_core, event, eval_record, ctx_for, switches):
    # FLOW22 pre-merge fallback (see the FLOW22 block): when the
    # loaded core does not know a kind this rule carries, evaluate
    # the tree fail-closed here and dispatch a copy whose FLOW22
    # leaves carry the same base truth — core still owns ceiling,
    # limiter, rendering and audit shape. Once core merges the
    # kinds this branch is unreachable and dispatch is pure core.
    _missing = set(_flow22_missing_kinds(flow_core))
    if _missing and _flow22_tree_has_kind(
            eval_record.get("conditions"), _missing):
        if not _flow22_conditions_match(
                eval_record.get("conditions"), event, flow_core, _missing):
            return []
        eval_record = dict(eval_record)
        eval_record["conditions"] = _flow22_dispatch_copy_conditions(
            eval_record.get("conditions"), event, _missing)
    try:
        decisions, _visited = flow_core.dispatch_decisions(
            event, [eval_record], ctx_for=ctx_for,
            limiter=flow_core.FlowLimiter(), dry_run=True,
            global_off=switches["kill_switch_global"],
            guild_suspended=switches["guild_suspended"],
            panic_locked=False, daily_count=0,
            # FLOW-P3 3C per-feature switch, mirroring the cog: a
            # preview must not mint a dry-run credit while invoke is
            # off (missing switch entry fails closed).
            invoke_feature_off=not switches.get("invoke_enabled", False),
        )
    except _FlowCeilingUnavailable:
        logger.warning("flows api: dry-run ceiling facts unavailable (guild=%s)",
                       event.get("guild_id"))
        raise HTTPException(
            status_code=503,
            detail="Ceiling facts unavailable; flow dry-run refused.")
    return decisions



async def _flow_audit_decisions(guild_id, record, event, decisions):
    """Append one audit row per dry-run decision (bot ``_audit`` mirror)."""
    flow_core = _flow_core()
    for decision in decisions or ():
        action = decision.get("action") or {}
        rendered = decision.get("rendered")
        values = event.get("values") or {}
        try:
            await shared_db.record_flow_execution(str(guild_id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": decision.get("rule_id") or record.get("id"),
                "rule_version": record.get("version"),
                "trace_id": event.get("trace_id"),
                "depth": event.get("depth", 0),
                "trigger_type": event.get("type"),
                "trigger_actor_id": str(event["actor_id"]) if event.get("actor_id") else None,
                "rule_owner_id": record.get("created_by"),
                "action_kind": action.get("kind"),
                "flow_command_key": action.get("flow_command_key"),
                "action_tier": flow_core.action_tier(action),
                "target_member_id": str(event["actor_id"]) if event.get("actor_id") else None,
                "target_channel_id": (str(action["channel_id"]) if action.get("channel_id")
                                      else (str(event["channel_id"]) if event.get("channel_id") else None)),
                "target_role_id": action.get("role_id"),
                "outcome": decision.get("outcome") or "dry_run",
                "reason_code": decision.get("reason") or "",
                "rendered_preview_hash": flow_core.preview_hash(rendered) if rendered else None,
                "rendered_preview_len": len(rendered) if rendered else None,
                "target_name": (str(values.get("user_name") or "") or None),
            })
        except Exception:
            logger.exception("flows api: dry-run audit write failed (rule=%s)",
                             decision.get("rule_id"))


def _flow_graph_dict(req) -> dict:
    """Shape a request graph body for ``core.flows.validate_graph``."""
    nodes = []
    for node in req.nodes or ():
        entry = {"id": node.id, "type": node.type, "kind": node.kind,
                 "params": dict(node.params or {})}
        if node.position is not None:
            entry["position"] = dict(node.position)
        nodes.append(entry)
    return {"nodes": nodes,
            "edges": [{"from": e.from_, "to": e.to} for e in (req.edges or ())]}


def _flow_canonical_graph(chain) -> dict:
    """Rebuild the storable graph from a validated chain (positions filled)."""
    nodes = [{"id": n["id"], "type": n["type"], "kind": n["kind"],
              "params": dict(n["params"]), "position": dict(n["position"])}
             for n in chain]
    return {"nodes": nodes,
            "edges": [{"from": a["id"], "to": b["id"]}
                      for a, b in zip(nodes, nodes[1:])]}


async def _flow_stored_graph(guild_id, rule_id):
    getter = getattr(shared_db, "get_flow_graph", None)
    if getter is None:
        return None
    try:
        stored = await getter(str(guild_id), str(rule_id))
    except Exception:
        logger.exception("flows api: stored graph read failed (rule=%s)", rule_id)
        return None
    return stored if isinstance(stored, dict) else None


async def _flow_store_graph(guild_id, rule_id, graph) -> bool:
    setter = getattr(shared_db, "put_flow_graph", None)
    if setter is None:
        logger.warning("flows api: DB has no put_flow_graph; graph not stored")
        return False
    try:
        await setter(str(guild_id), str(rule_id), graph)
        return True
    except Exception:
        logger.exception("flows api: graph store failed (rule=%s)", rule_id)
        return False


def _flow_graph_for_record(record, stored):
    """Stored graph when it still converts to this exact rule version.

    A stored graph that no longer matches (rule edited through the
    plain PUT endpoint, corrupt JSON, older caps) is never served as
    truth — the generated graph from the rule is, because the rule
    row is the execution source of truth.
    """
    flow_core = _flow_core()
    if stored:
        ok, _reason, normalised = _flow_graph_to_rule(
            stored, name=record.get("name") or "")
        # M-8: rule_version also covers cooldown/created_by/guild/
        # snapshot, which the graph-normalised dict does not carry —
        # compare against the stored record's fields merged with the
        # graph's content, or every stored graph looks stale.
        candidate = dict(record)
        if ok:
            candidate.update({
                "event_type": normalised["event_type"],
                "conditions": normalised["conditions"],
                "actions": normalised["actions"],
                "name": normalised["name"],
            })
        if ok and flow_core.rule_version(candidate) == str(record.get("version") or ""):
            return stored, "stored"
    return flow_core.rule_to_graph(record), "generated"


def _flow_preset_param_default(name, param):
    """Optional-param default the server expansion applies when the
    param is left blank (core.flows constants are the authority).
    Localized text defaults stay per-locale dicts; the client picks
    its locale. None = no visible default (e.g. cooldown off)."""
    core = _flow_core()
    defaults = {
        "person-watch": {"text": core.PERSON_WATCH_DEFAULT_TEXT},
        "person-speak": {"emoji": core.PERSON_SPEAK_DEFAULT_EMOJI},
        "selam-reaction": {
            "emoji": core.SELAM_REACTION_DEFAULT_EMOJI,
            "content_contains": core.SELAM_REACTION_DEFAULT_LITERAL,
        },
        "level-swap": {"min_level": core.LEVEL_SWAP_DEFAULT_LEVEL},
        "welcome-voice": {"text": core.WELCOME_VOICE_DEFAULT_TEXT},
        "burst-alert": {
            "count": core.BURST_DEFAULT_COUNT,
            "window": core.BURST_DEFAULT_WINDOW_SECONDS,
            "title": core.BURST_ALERT_DEFAULT_TITLE,
            "text": core.BURST_ALERT_DEFAULT_TEXT,
            "color": core.BURST_ALERT_DEFAULT_COLOR,
        },
        "voice-vip": {"minutes": core.VOICE_VIP_DEFAULT_MINUTES},
    }
    return defaults.get(str(name), {}).get(param)


def _flow_preset_env_gate(name):
    """Bot-owner env gate a preset's condition needs at test/enable
    time (default off), or None. Draft creation never needs it; the
    dashboard surfaces it in the quick-create modal upfront."""
    core = _flow_core()
    if str(name) == "burst-alert":
        return {"switch": core.FLOW_SWITCH_BURST_CONDITIONS_ENABLED,
                "enabled": bool(core.burst_conditions_enabled())}
    if str(name) == "voice-vip":
        return {"switch": core.FLOW_SWITCH_VOICE_TIME_CONDITIONS_ENABLED,
                "enabled": bool(core.voice_time_conditions_enabled())}
    if str(name) in ("selam-reaction", "person-speak"):
        return {"switch": core.FLOW_SWITCH_CONTENT_TRIGGERS_ENABLED,
                "enabled": bool(core.content_triggers_enabled())}
    return None


def _flow_preset_view(name, entry) -> dict:
    """One preset row for the dashboard, built from the registry.

    The registry carries no prose, so descriptions are the API's own
    English copy (mirroring locales/*/flows.json preset_* lines);
    ``description_key`` lets the dashboard localise via its flows
    namespace instead. Params/required/aliases pass through as lists
    and dicts the client can render hints from.
    """
    params = [str(p) for p in (entry.get("params") or ())]
    required = [str(p) for p in (entry.get("required_params") or ())]
    return {
        "name": str(name),
        "description": _FLOW_PRESET_DESCRIPTIONS.get(
            str(name), "Preset flow template."),
        "description_key": f"flows.preset_{str(name).replace('-', '_')}",
        "event_type": entry.get("event_type"),
        "params": params,
        "required_params": required,
        "params_schema": {
            p: {"required": p in required,
                "default": _flow_preset_param_default(name, p)}
            for p in params
        },
        "env_gate": _flow_preset_env_gate(name),
        "aliases": {
            str(k): str(v)
            for k, v in (entry.get("aliases") or {}).items()
        },
    }


_FLOW_PRESET_DESCRIPTIONS = {
    "person-watch": "Sends a message when a specific person joins a voice channel.",
    "person-speak": "Reacts when a specific person sends a message.",
    "selam-reaction": "Reacts to messages containing a keyword in a channel.",
    "level-swap": "On level-up, removes the old role and grants the new one.",
    "welcome-voice": "Greets whoever joins a voice channel.",
    "burst-alert": "Sends an embed alert to a log channel when a member bursts messages.",
    "voice-vip": "Grants a role when a member leaves voice after enough minutes.",
}


def _flow_presets_payload(guild_id) -> dict:
    flow_core = _flow_core()
    registry = flow_core.PRESET_REGISTRY or {}
    # Registry order is declaration order (person-watch first);
    # keep the API listing stable and identical to that order.
    presets = [
        _flow_preset_view(name, entry)
        for name, entry in registry.items()
        if isinstance(entry, dict)
    ]
    return {
        "presets": presets,
        "count": len(presets),
        **_flow_switches(guild_id),
    }


# Declared BEFORE /api/flows/{guild_id} so "presets" is never captured
# as a guild id by the list route below. guild_id rides the query
# string (per the endpoint contract) and resolves through the same
# verify_guild_access dependency every other flows read uses — the
# ceiling for a static, read-only listing is guild access, not write.
@app.get("/api/flows/presets")
async def get_flow_presets(guild_id: str,
                           _: dict = Depends(verify_guild_access)):
    return _flow_presets_payload(guild_id)


@app.get("/api/flows/{guild_id}/presets")
async def get_flow_presets_for_guild(
        guild_id: str, _: dict = Depends(verify_guild_access)):
    """Alias following the /api/flows/{guild_id}/catalog shape."""
    return _flow_presets_payload(guild_id)


@app.get("/api/flows/{guild_id}/catalog")
async def get_flow_catalog(guild_id: str, _: dict = Depends(verify_guild_access)):
    flow_core = _flow_core()
    invoke_registry = {}
    for key, entry in (flow_core.INVOKE_REGISTRY or {}).items():
        # FLOW11: expose the bounded-int argv shape (slowmode
        # seconds) alongside the enum/default ref shape — int specs
        # carry type/min/max/required instead of enum/default.
        arg_schema = {}
        for arg, spec in (entry.get("arg_schema") or {}).items():
            if spec.get("type") == "int":
                arg_schema[arg] = {
                    "type": "int",
                    "min": spec.get("min"),
                    "max": spec.get("max"),
                    "required": bool(spec.get("required")),
                    "default": spec.get("default"),
                }
            else:
                arg_schema[arg] = {"enum": list(spec.get("enum", ())),
                                   "default": spec.get("default")}
        invoke_registry[key] = {
            "flow_command_key": entry.get("flow_command_key", key),
            "manual_command": entry.get("manual_command"),
            "tier": entry.get("tier")
                or flow_core.ACTION_TIERS.get("invoke_command"),
            "mutating": bool(entry.get("mutating")),
            "panic_blocked": bool(entry.get("panic_blocked")),
            "bot_permissions": sorted(entry.get("bot_permissions") or ()),
            "owner_permissions": sorted(entry.get("owner_permissions") or ()),
            "arg_schema": arg_schema,
        }
    return {
        "events": list(flow_core.EVENTS),
        "actions": [{"kind": kind, "tier": flow_core.ACTION_TIERS.get(kind)}
                    for kind in flow_core.ACTIONS],
        # FLOW22: union with the five contract kinds (no-ops once
        # core carries them) plus their advertised param schemas —
        # the catalog shape the dashboard editor consumes. Ranges
        # mirror the fallback table; once core merges its kinds,
        # core validation stays sole authority for acceptance.
        "condition_kinds": _flow22_effective_condition_kinds(flow_core),
        "condition_params": {
            kind: {param: dict(rule) for param, rule in spec.items()}
            for kind, spec in _FLOW22_CONDITION_PARAMS.items()
        },
        "template_vars": list(flow_core.TEMPLATE_VARS),
        "rule_states": list(flow_core.RULE_STATES),
        "invoke_keys": list(invoke_registry),
        "invoke_registry": invoke_registry,
        "limits": {
            "max_rules_per_guild": flow_core.MAX_RULES_PER_GUILD,
            "max_actions_per_rule": flow_core.MAX_ACTIONS_PER_RULE,
            "max_conditions_per_rule": flow_core.MAX_CONDITIONS_PER_RULE,
            "max_template_chars": flow_core.MAX_TEMPLATE_CHARS,
            "content_literal_max_chars": flow_core.CONTENT_LITERAL_MAX_CHARS,
            "timeout_max_minutes": flow_core.TIMEOUT_MAX_MINUTES,
            "slowmode_max_seconds": flow_core.SLOWMODE_MAX_SECONDS,
            "burst_max_count": flow_core.BURST_MAX_COUNT,
            "burst_max_window_seconds": flow_core.BURST_MAX_WINDOW_SECONDS,
            "voice_minutes_max": flow_core.VOICE_MINUTES_MAX,
            "stream_minutes_max": flow_core.STREAM_MINUTES_MAX,
            "embed_title_max_chars": flow_core.EMBED_TITLE_MAX_CHARS,
            "embed_description_max_chars": flow_core.EMBED_DESCRIPTION_MAX_CHARS,
            "embed_footer_max_chars": flow_core.EMBED_FOOTER_MAX_CHARS,
            "max_graph_nodes": flow_core.MAX_GRAPH_NODES,
            "max_graph_conditions": flow_core.GRAPH_MAX_CONDITIONS,
        },
        **_flow_switches(guild_id),
    }


@app.get("/api/flows/{guild_id}/status")
async def get_flow_status(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    records = await shared_db.get_flow_rules(str(guild_id))
    counts: Dict[str, int] = {}
    for record in records:
        state = str(record.get("state") or "draft")
        counts[state] = counts.get(state, 0) + 1
    return {
        "total": len(records),
        "counts_by_state": counts,
        **_flow_switches(guild_id),
    }


@app.get("/api/flows/{guild_id}/executions")
async def get_flow_executions(guild_id: str, limit: int = 50,
                              rule_id: Optional[str] = None,
                              _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    rows = await shared_db.get_flow_executions(
        str(guild_id), limit=limit, rule_id=rule_id)
    return {"executions": rows}


@app.get("/api/flows/{guild_id}")
async def list_flow_rules(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    records = await shared_db.get_flow_rules(str(guild_id))
    rules = [await _flow_rule_view(guild_id, record) for record in records]
    return {"rules": rules, **_flow_switches(guild_id)}


@app.get("/api/flows/{guild_id}/{rule_id}")
async def get_flow_rule(guild_id: str, rule_id: str,
                        _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    record = await _flow_load_rule(guild_id, rule_id)
    return {"rule": await _flow_rule_view(guild_id, record)}


@app.post("/api/flows/{guild_id}")
async def create_flow_rule(guild_id: str, req: FlowRuleCreate,
                           payload: dict = Depends(verify_write_access)):
    flow_core = _flow_core()
    normalised, cooldown_seconds = _flow_resolve_rule_payload(req)
    await _ensure_shared_db_pool()
    existing_count = await shared_db.count_flow_rules(str(guild_id))
    if existing_count >= flow_core.MAX_RULES_PER_GUILD:
        raise HTTPException(status_code=400, detail="Rule cap reached for this server.")
    # MOD-DEADLOCK (persona-p4): stamp the creator's synced roles
    # at CREATE via the same _flow_owner_snapshot the enable path
    # restamps from, so the dry-run ceiling's RT3-01 empty-snapshot
    # fail-close does not deadlock non-owner creators. Author-side
    # facts only: enable restamps fresh and re-evaluates the ceiling
    # live. An unavailable snapshot at create stores [] (still a
    # draft; dry-run/enable/live fail closed on it) rather than
    # refusing a create that grants no authority by itself.
    try:
        owner_role_ids_snapshot = await _flow_owner_snapshot(
            guild_id, str(payload.get("user_id") or "") or None)
    except _FlowCeilingUnavailable:
        owner_role_ids_snapshot = []
    record = {
        "id": uuid.uuid4().hex[:32],
        # M-8: guild_id is part of rule_version; stamp it at create
        # so the stored hash matches DB-reloaded records.
        "guild_id": str(guild_id),
        "name": normalised["name"],
        "event_type": normalised["event_type"],
        "conditions": normalised["conditions"],
        "actions": normalised["actions"],
        "state": "draft",
        "created_by": str(payload.get("user_id") or "") or None,
        "owner_role_ids_snapshot": owner_role_ids_snapshot,
        "tier": "",
        "version": "",
        "cooldown_seconds": cooldown_seconds,
    }
    record["tier"] = flow_core.rule_tier(record)
    record["version"] = flow_core.rule_version(record)
    siblings = await shared_db.get_flow_rules(str(guild_id))
    cycle = flow_core.find_cycle(siblings + [record])
    if cycle:
        raise HTTPException(status_code=400,
                            detail="Rule rejected: cycle detected "
                                   f"({' -> '.join(str(c) for c in cycle)}).")
    await shared_db.create_flow_rule(str(guild_id), record)
    return {"status": "success", "rule": await _flow_rule_view(guild_id, record)}


@app.put("/api/flows/{guild_id}/{rule_id}")
async def update_flow_rule(guild_id: str, rule_id: str, req: FlowRuleCreate,
                           payload: dict = Depends(verify_write_access)):
    flow_core = _flow_core()
    normalised, cooldown_seconds = _flow_resolve_rule_payload(req)
    await _ensure_shared_db_pool()
    existing = await _flow_load_rule(guild_id, rule_id)
    candidate = dict(existing)
    candidate.update({
        "name": normalised["name"],
        "event_type": normalised["event_type"],
        "conditions": normalised["conditions"],
        "actions": normalised["actions"],
        "cooldown_seconds": cooldown_seconds,
    })
    candidate["tier"] = flow_core.rule_tier(candidate)
    candidate["version"] = flow_core.rule_version(candidate)
    # Any edit to an enabled rule returns it to testing (§4.5): edits
    # never silently inherit a live state.
    candidate["state"] = flow_core.edited_rule_state(existing, candidate["version"])
    siblings = [r for r in await shared_db.get_flow_rules(str(guild_id))
                if str(r.get("id")) != str(rule_id)]
    cycle = flow_core.find_cycle(siblings + [candidate])
    if cycle:
        raise HTTPException(status_code=400,
                            detail="Rule rejected: cycle detected "
                                   f"({' -> '.join(str(c) for c in cycle)}).")
    await shared_db.update_flow_rule(str(guild_id), str(rule_id), candidate)
    return {"status": "success",
            "rule": await _flow_rule_view(guild_id, candidate)}


@app.delete("/api/flows/{guild_id}/{rule_id}")
async def delete_flow_rule(guild_id: str, rule_id: str,
                           _: dict = Depends(verify_write_access)):
    await _ensure_shared_db_pool()
    removed = await shared_db.delete_flow_rule(str(guild_id), str(rule_id))
    if not removed:
        raise HTTPException(status_code=404, detail="Flow rule not found.")
    return {"status": "success"}


@app.post("/api/flows/{guild_id}/{rule_id}/dry-run")
async def dry_run_flow_rule(guild_id: str, rule_id: str,
                            req: Optional[FlowDryRunReq] = None,
                            payload: dict = Depends(verify_write_access)):
    """Preview a rule against a synthetic event; executes nothing.

    Runs the bot dispatcher's dry-run path (conditions, templates,
    state/kill-switch checks, rate peek) with the REAL ceiling
    context loaded fresh from Discord REST (W-3): a ``dry_run``
    decision — and its audit row, which the enable gate counts —
    exists only when the live bot/owner/snapshot/target ceiling
    evaluation actually passed. If those facts cannot be loaded the
    request fails closed with 503 and nothing is audited, instead of
    the old fictional omnipotent preview context whose rows used to
    satisfy the enable gate unchecked. ``ceiling_verified`` reports
    whether real facts were loaded for this preview (false only when
    the dispatcher short-circuited before any ceiling judgment, e.g.
    kill-switch off or no rule matched). Panic-lock and channel
    overwrites stay fire-time bot checks (see ``_flow_ceiling_ctx``).
    """
    flow_core = _flow_core()
    await _ensure_shared_db_pool()
    record = await _flow_load_rule(guild_id, rule_id)
    switches = _flow_switches(guild_id)
    event = _flow_synthetic_event(record, guild_id, payload.get("user_id"), req)
    eval_record = dict(record)
    if eval_record.get("state") == "draft":
        eval_record["state"] = "testing"
    facts_cache = {}
    # Target-member facts only for an explicitly fixtured actor: the
    # caller-defaulted synthetic actor is a preview construct (the
    # bot substitutes a non-owner member the same way), so judging
    # target hierarchy/guild-owner guards against it would deny
    # every owner-authored preview. Owner/bot/role ceiling facts are
    # real either way; target-member guards re-judge at fire time.
    ctx_for = await _flow_prepare_ctx_for(
        guild_id, eval_record, getattr(req, "actor_id", None), facts_cache,
        prefetch_invoke=not (
            switches["kill_switch_global"] or switches["guild_suspended"]
            or not switches.get("invoke_enabled", False)))
    decisions = _flow_dispatch_or_503(
        flow_core, event, eval_record, ctx_for, switches)
    await _flow_audit_decisions(guild_id, record, event, decisions)
    # Mirror the bot: a successful dry-run moves a draft into testing.
    if record.get("state") == "draft" and any(
            d.get("outcome") == "dry_run" for d in decisions):
        promoted = dict(record)
        promoted["state"] = "testing"
        await shared_db.update_flow_rule(str(guild_id), str(rule_id), promoted)
        record = promoted
    view_decisions = _flow_decision_views(flow_core, eval_record, decisions)
    preview_message = _flow_preview_message(flow_core, eval_record, decisions)
    return {
        "status": "success",
        "dry_run": True,
        **({"message": preview_message} if preview_message else {}),
        "ceiling_verified": "facts" in facts_cache,
        "kill_switch_global": switches["kill_switch_global"],
        "guild_suspended": switches["guild_suspended"],
        "decisions": view_decisions,
        "rule": await _flow_rule_view(guild_id, record),
    }


@app.post("/api/flows/{guild_id}/{rule_id}/enable")
async def enable_flow_rule(guild_id: str, rule_id: str,
                           req: Optional[FlowEnableReq] = None,
                           payload: dict = Depends(verify_write_access)):
    """Enable a tested rule, mirroring the bot enable command gate for gate.

    Kill-switch first (§4.8): with the global ``FLOW_ENABLED`` switch
    off the API refuses outright. Then the bot's remaining enable
    gates, with facts loaded fresh from Discord REST (H-2): static
    cycle re-check, dry-run count for the current content version
    (``can_enable``; L0 audited bypass only), owner-role snapshot
    (load failure or empty snapshot fails closed with 503 — never a
    vacuous empty-list pass), enabler authority (the enabler must be
    a guild manager per live Discord facts — manage_guild or
    administrator — and the guild owner for L2; a panel-write level
    alone is not manager authority), and a per-action
    ``ceiling_denial`` pre-check over the candidate actions with the
    same context shape the bot builds at enable time. Only then is
    the rule stored enabled with the fresh snapshot. L2 rules also
    require a second-admin approval (M-12): approver != author,
    approver == authenticated enabler, hash-bound to the current
    rule content; consumed approvals are audited.
    """
    flow_core = _flow_core()
    switches = _flow_switches(guild_id)
    if switches["kill_switch_global"]:
        raise HTTPException(status_code=403, detail="kill_switch_global")
    await _ensure_shared_db_pool()
    record = await _flow_load_rule(guild_id, rule_id)
    siblings = await shared_db.get_flow_rules(str(guild_id))
    cycle = flow_core.find_cycle(siblings)
    if cycle:
        raise HTTPException(status_code=400,
                            detail="Rule rejected: cycle detected "
                                   f"({' -> '.join(str(c) for c in cycle)}).")
    dry_runs = await shared_db.count_flow_dry_runs(
        str(guild_id), str(record["id"]), str(record.get("version") or ""))
    candidate = dict(record)
    candidate.pop("_l0_bypass", None)
    # RT3-04: bypass is an explicit caller argument, never a flag
    # inside the (tamperable) rule dict.
    bypass = bool(req and req.l0_bypass) and flow_core.rule_tier(record) == "L0"
    # M-12: L2 (timeout/untimeout/invoke) enable needs a second-admin
    # approval — approver must differ from the rule author, must be
    # the authenticated enabler, and must be bound to the current
    # content hash. Explicit approval fields win when presented;
    # otherwise the approval is minted from the authenticated
    # enabler for the live rule content (single-use, audited below).
    enabler_id = str(payload.get("user_id") or "")
    l2_approval = None
    if flow_core.rule_tier(record) == "L2":
        l2_approval = {
            "approver_id": str(
                (req.l2_approver_id if req else None) or enabler_id),
            "rule_version": str(
                (req.l2_approved_version if req else None)
                or flow_core.rule_version(record)),
            "rule_id": str(record.get("id") or ""),
        }
    allowed, reason = flow_core.can_enable(
        candidate, dry_runs_for_version=dry_runs,
        enabler_id=enabler_id, approval=l2_approval,
        allow_l0_bypass=bypass)
    if not allowed:
        detail = f"Enable denied ({reason})."
        switch = flow_core.disabled_feature_switch_for_rule(record)
        if switch:
            detail += " " + _flow_feature_off_message(switch)
        raise HTTPException(status_code=400, detail=detail)
    candidate.pop("_l0_bypass", None)
    # Owner snapshot (synced roles): a load failure or an empty
    # snapshot means the owner's authority was never observed —
    # fail closed with 503 instead of storing an empty snapshot
    # whose subset check would pass vacuously at fire time.
    try:
        snapshot = await _flow_owner_snapshot(
            guild_id, record.get("created_by"))
    except _FlowCeilingUnavailable:
        logger.warning("flows api: owner snapshot unavailable on enable "
                       "(guild=%s rule=%s)", guild_id, rule_id)
        raise HTTPException(
            status_code=503,
            detail="Owner snapshot unavailable; flow enable refused.")
    if not snapshot:
        raise HTTPException(
            status_code=503,
            detail="Owner snapshot unavailable; flow enable refused.")
    # Real ceiling facts for the rule owner (fresh REST membership is
    # what the stored snapshot is subset-checked against).
    facts = _flow_facts_or_503(guild_id, record.get("created_by"))
    # Enabler authority, mirroring the bot's _require_manager: panel
    # write access (verify_write_access) is necessary but not
    # sufficient — the enabler must independently be a guild manager
    # on live Discord facts, and the guild owner for L2 rules.
    enabler_id = str(payload.get("user_id") or "")
    enabler_facts = _flow_facts_or_503(guild_id, enabler_id)
    tier = flow_core.rule_tier(record)
    enabler_is_owner = bool(
        enabler_id and enabler_facts.get("guild_owner_id") == enabler_id)
    enabler_perms = enabler_facts.get("owner_permissions") or set()
    enabler_is_manager = bool(
        enabler_facts.get("owner_is_member")
        and (enabler_is_owner or "manage_guild" in enabler_perms
             or "administrator" in enabler_perms))
    if tier == "L2" and not enabler_is_owner:
        raise HTTPException(status_code=403, detail="flow_enable_owner_only")
    if not enabler_is_manager:
        raise HTTPException(status_code=403, detail="flow_enable_manager_required")
    # Enable-time ceiling pre-check (RES-1 R4), same per-action loop
    # as the bot: panic is neutral here (fire-time gate). Invoke
    # actions additionally see the prefetched four-gate facts
    # (guild grant + owner-as-invoker) and are subset-checked against
    # the FRESH snapshot being stored, so a stale synced role the
    # owner no longer holds live fails closed here instead of
    # passing on a vacuous/old snapshot (RT3-01: the fresh snapshot
    # also lands on the candidate that will be persisted).
    invoke_facts = await _flow_invoke_gate_facts(guild_id, record, facts)
    candidate["owner_role_ids_snapshot"] = snapshot
    snapshot_record = dict(record)
    snapshot_record["owner_role_ids_snapshot"] = snapshot
    for action in record.get("actions") or ():
        ctx_record = (snapshot_record
                      if action.get("kind") == "invoke_command" else candidate)
        denial = flow_core.ceiling_denial(
            ctx_record, action,
            _flow_ceiling_ctx(facts, ctx_record, action,
                              invoke_facts=invoke_facts))
        if denial:
            detail = f"Enable denied ({denial})."
            switch = flow_core.feature_off_switch_name(
                action=action, reason=denial)
            if switch and flow_core.feature_switch_enabled(switch) is False:
                detail += " " + _flow_feature_off_message(switch)
            raise HTTPException(status_code=403, detail=detail)
    candidate["state"] = "enabled"
    # RT3-16 + M-12 + sec-delta F-1: write audits BEFORE the enabled
    # commit, fail-closed. The L0-bypass audit failure must refuse
    # the enable outright (503, in the bypass block below) rather
    # than leave the rule enabled with no audit row exactly when
    # the bypass matters; the L2 approval audit likewise refuses
    # (503) instead of being logged-and-swallowed after the commit.
    # A failure of the update below propagates after the audit rows,
    # which is fail-closed (rule never live).
    if l2_approval is not None:
        try:
            await shared_db.record_flow_execution(str(guild_id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": record.get("id"),
                "rule_version": l2_approval.get("rule_version"),
                "trigger_actor_id": l2_approval.get("approver_id"),
                "rule_owner_id": record.get("created_by"),
                "action_tier": "L2",
                "outcome": "executed",
                "reason_code": "l2_second_admin_approval",
            })
        except Exception:
            logger.exception("flows api: L2 approval audit failed")
            raise HTTPException(
                status_code=503,
                detail="Enable audit unavailable; flow enable refused.")
    if bypass:
        try:
            await shared_db.record_flow_execution(str(guild_id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": record.get("id"),
                "rule_version": record.get("version"),
                "rule_owner_id": record.get("created_by"),
                "outcome": "executed",
                "reason_code": "enabled_l0_bypass",
            })
        except Exception:
            logger.exception("flows api: enable-bypass audit failed")
            raise HTTPException(
                status_code=503,
                detail="Enable audit unavailable; flow enable refused.")
    await shared_db.update_flow_rule(str(guild_id), str(rule_id), candidate)
    return {"status": "success",
            "rule": await _flow_rule_view(guild_id, candidate)}


@app.post("/api/flows/{guild_id}/{rule_id}/disable")
async def disable_flow_rule(guild_id: str, rule_id: str,
                            _: dict = Depends(verify_write_access)):
    await _ensure_shared_db_pool()
    record = await _flow_load_rule(guild_id, rule_id)
    updated = dict(record)
    updated["state"] = "disabled"
    await shared_db.update_flow_rule(str(guild_id), str(rule_id), updated)
    return {"status": "success",
            "rule": await _flow_rule_view(guild_id, updated)}


@app.get("/api/flows/{guild_id}/{rule_id}/graph")
async def get_flow_graph(guild_id: str, rule_id: str,
                         _: dict = Depends(verify_guild_access)):
    """Node graph for one rule: stored layout when it still converts
    to the rule's current content version, else a generated layout
    from the rule (the rule row stays the source of truth)."""
    await _ensure_shared_db_pool()
    record = await _flow_load_rule(guild_id, rule_id)
    stored = await _flow_stored_graph(guild_id, rule_id)
    graph, source = _flow_graph_for_record(record, stored)
    return {"status": "success", "rule_id": str(rule_id), "source": source,
            "graph": graph, **_flow_switches(guild_id)}


@app.put("/api/flows/{guild_id}/{rule_id}/graph")
async def put_flow_graph(guild_id: str, rule_id: str, req: FlowGraphIn,
                         payload: dict = Depends(verify_write_access)):
    """Validate + store a graph and apply its converted rule content.

    Same write gate and lifecycle as the plain rule PUT: conversion
    runs validate_rule + the static cycle check, the rule owner and
    snapshot are untouched (dashboard edits never widen the §4.1
    ceiling), and editing an enabled rule returns it to testing. The
    canonical (positions-filled) graph is stored alongside the rule.
    """
    flow_core = _flow_core()
    await _ensure_shared_db_pool()
    existing = await _flow_load_rule(guild_id, rule_id)
    name = req.name if req.name is not None else (existing.get("name") or "")
    graph_dict = _flow_graph_dict(req)
    ok, reason, normalised = _flow_graph_to_rule(graph_dict, name=name)
    if not ok:
        raise HTTPException(status_code=400,
                            detail=f"Invalid graph ({reason}).")
    _ok, _reason, chain = _flow_validate_graph(graph_dict)
    candidate = dict(existing)
    candidate.update({
        "name": normalised["name"],
        "event_type": normalised["event_type"],
        "conditions": normalised["conditions"],
        "actions": normalised["actions"],
        "cooldown_seconds": (
            max(0, min(86400, int(req.cooldown_seconds)))
            if req.cooldown_seconds is not None
            else int(existing.get("cooldown_seconds") or 0)),
    })
    candidate["tier"] = flow_core.rule_tier(candidate)
    candidate["version"] = flow_core.rule_version(candidate)
    candidate["state"] = flow_core.edited_rule_state(existing, candidate["version"])
    siblings = [r for r in await shared_db.get_flow_rules(str(guild_id))
                if str(r.get("id")) != str(rule_id)]
    cycle = flow_core.find_cycle(siblings + [candidate])
    if cycle:
        raise HTTPException(status_code=400,
                            detail="Rule rejected: cycle detected "
                                   f"({' -> '.join(str(c) for c in cycle)}).")
    await shared_db.update_flow_rule(str(guild_id), str(rule_id), candidate)
    canonical = _flow_canonical_graph(chain)
    stored_ok = await _flow_store_graph(guild_id, rule_id, canonical)
    graph, source = _flow_graph_for_record(
        candidate, canonical if stored_ok else None)
    return {"status": "success", "source": source, "graph": graph,
            "rule": await _flow_rule_view(guild_id, candidate)}


@app.post("/api/flows/{guild_id}/graph/convert")
async def convert_flow_graph(guild_id: str, req: FlowGraphIn,
                             payload: dict = Depends(verify_write_access)):
    """Convert a graph into a new DRAFT rule (graph->rule).

    Runs the same validate_rule + cycle + per-guild cap path as rule
    creation; the new rule starts as a draft and still needs a dry-run
    before enable, exactly like a bot-created rule.
    """
    flow_core = _flow_core()
    graph_dict = _flow_graph_dict(req)
    ok, reason, normalised = _flow_graph_to_rule(
        graph_dict, name=req.name or "")
    if not ok:
        raise HTTPException(status_code=400,
                            detail=f"Invalid graph ({reason}).")
    _ok, _reason, chain = _flow_validate_graph(graph_dict)
    await _ensure_shared_db_pool()
    existing_count = await shared_db.count_flow_rules(str(guild_id))
    if existing_count >= flow_core.MAX_RULES_PER_GUILD:
        raise HTTPException(status_code=400, detail="Rule cap reached for this server.")
    # MOD-DEADLOCK: same create-time owner snapshot stamp as the
    # plain create endpoint (see create_flow_rule).
    try:
        owner_role_ids_snapshot = await _flow_owner_snapshot(
            guild_id, str(payload.get("user_id") or "") or None)
    except _FlowCeilingUnavailable:
        owner_role_ids_snapshot = []
    record = {
        "id": uuid.uuid4().hex[:32],
        # M-8: guild_id is part of rule_version; stamp it at create
        # so the stored hash matches DB-reloaded records.
        "guild_id": str(guild_id),
        "name": normalised["name"],
        "event_type": normalised["event_type"],
        "conditions": normalised["conditions"],
        "actions": normalised["actions"],
        "state": "draft",
        "created_by": str(payload.get("user_id") or "") or None,
        "owner_role_ids_snapshot": owner_role_ids_snapshot,
        "tier": "",
        "version": "",
        "cooldown_seconds": max(
            0, min(86400, int(req.cooldown_seconds or 0))),
    }
    record["tier"] = flow_core.rule_tier(record)
    record["version"] = flow_core.rule_version(record)
    siblings = await shared_db.get_flow_rules(str(guild_id))
    cycle = flow_core.find_cycle(siblings + [record])
    if cycle:
        raise HTTPException(status_code=400,
                            detail="Rule rejected: cycle detected "
                                   f"({' -> '.join(str(c) for c in cycle)}).")
    await shared_db.create_flow_rule(str(guild_id), record)
    canonical = _flow_canonical_graph(chain)
    stored_ok = await _flow_store_graph(guild_id, record["id"], canonical)
    graph, source = _flow_graph_for_record(
        record, canonical if stored_ok else None)
    return {"status": "success", "source": source, "graph": graph,
            "rule": await _flow_rule_view(guild_id, record)}


@app.post("/api/flows/{guild_id}/{rule_id}/graph/dry-run")
async def dry_run_flow_graph(guild_id: str, rule_id: str,
                             req: Optional[FlowGraphDryRunReq] = None,
                             payload: dict = Depends(verify_write_access)):
    """Dry-run a graph (supplied, else the stored/generated one).

    Converts in-memory only — nothing is persisted except the usual
    dry-run audit rows, bound to the CANDIDATE content version. So a
    graph dry-run credits the enable gate exactly when the same graph
    is later PUT (identical version hash), and never credits a
    different stored rule. Kill switches flow into the dispatcher;
    the ceiling runs on real REST facts like the plain dry-run
    (W-3): facts that cannot be loaded fail closed with 503 before
    any audit row is written, and ``ceiling_verified`` reports
    whether real facts were loaded for this preview.
    """
    flow_core = _flow_core()
    req = req or FlowGraphDryRunReq()
    await _ensure_shared_db_pool()
    record = await _flow_load_rule(guild_id, rule_id)
    candidate = dict(record)
    graph_applied = False
    if req.graph is not None:
        graph_dict = _flow_graph_dict(req.graph)
        ok, reason, normalised = _flow_graph_to_rule(
            graph_dict, name=record.get("name") or "")
        if not ok:
            raise HTTPException(status_code=400,
                                detail=f"Invalid graph ({reason}).")
        candidate.update({
            "event_type": normalised["event_type"],
            "conditions": normalised["conditions"],
            "actions": normalised["actions"],
        })
        candidate["tier"] = flow_core.rule_tier(candidate)
        candidate["version"] = flow_core.rule_version(candidate)
        graph_applied = candidate["version"] != (record.get("version") or "")
    fixture = FlowDryRunReq(
        actor_id=req.actor_id, channel_id=req.channel_id, level=req.level,
        old_level=req.old_level, actor_role_ids=req.actor_role_ids,
        values=req.values)
    switches = _flow_switches(guild_id)
    event = _flow_synthetic_event(candidate, guild_id, payload.get("user_id"), fixture)
    eval_record = dict(candidate)
    if eval_record.get("state") == "draft":
        eval_record["state"] = "testing"
    facts_cache = {}
    # Explicitly fixtured actor only (see the plain dry-run handler).
    ctx_for = await _flow_prepare_ctx_for(
        guild_id, eval_record, fixture.actor_id, facts_cache,
        prefetch_invoke=not (
            switches["kill_switch_global"] or switches["guild_suspended"]
            or not switches.get("invoke_enabled", False)))
    decisions = _flow_dispatch_or_503(
        flow_core, event, eval_record, ctx_for, switches)
    await _flow_audit_decisions(guild_id, candidate, event, decisions)
    # Promote only when the candidate IS the stored content (same
    # version): a preview of unsaved graph edits must not change the
    # stored rule's state.
    if (record.get("state") == "draft"
            and candidate.get("version") == (record.get("version") or "")
            and any(d.get("outcome") == "dry_run" for d in decisions)):
        promoted = dict(record)
        promoted["state"] = "testing"
        await shared_db.update_flow_rule(str(guild_id), str(rule_id), promoted)
        record = promoted
    view_decisions = _flow_decision_views(flow_core, eval_record, decisions)
    preview_message = _flow_preview_message(flow_core, eval_record, decisions)
    return {
        "status": "success",
        "dry_run": True,
        **({"message": preview_message} if preview_message else {}),
        "ceiling_verified": "facts" in facts_cache,
        "graph_applied": graph_applied,
        "candidate_version": candidate.get("version") or "",
        "kill_switch_global": switches["kill_switch_global"],
        "guild_suspended": switches["guild_suspended"],
        "decisions": view_decisions,
        "rule": await _flow_rule_view(guild_id, record),
    }


@app.post("/api/forms/{guild_id}/{form_id}/summon")
async def summon_form(guild_id: str, form_id: str, req: SummonFormReq, _: dict = Depends(verify_write_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        
        import json
        payload = json.dumps({"form_id": form_id, "target_channel_id": req.target_channel_id})
        await c.execute("INSERT INTO web_actions (guild_id, action_type, payload) VALUES (?, ?, ?)", 
                  (guild_id, "summon_form", payload))
                  
        await conn.commit()
        return {"status": "success", "message": "Form triggered."}

@app.get("/api/roles/{guild_id}")
async def search_roles(guild_id: str, q: Optional[str] = "", _: dict = Depends(verify_guild_access)):
    # 1. Prefer live roles straight from the Discord REST API
    if DISCORD_TOKEN:
        headers = {"Authorization": f"Bot {DISCORD_TOKEN}"}
        try:
            res = requests.get(f"https://discord.com/api/v10/guilds/{guild_id}/roles", headers=headers, timeout=5)
            if res.status_code == 200:
                raw_roles = res.json()
                filtered = []
                for r in raw_roles:
                    if r.get("name") == "@everyone":
                        continue
                    if q and q.lower() not in r.get("name", "").lower():
                        continue
                    filtered.append({
                        "role_id": str(r["id"]),
                        "role_name": r["name"],
                        "role_color": r.get("color", 0),
                        "id": str(r["id"]),
                        "name": r["name"],
                        "color": r.get("color", 0)
                    })
                return {"roles": filtered[:50]}
        except Exception:
            logger.error("Discord API roles could not be fetched", exc_info=True)

    # 2. Fall back to the DB table when the Discord API does not respond
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return {"roles": []}
        c = conn.cursor()
        query = "SELECT role_id, role_name FROM roles WHERE guild_id = ?"
        params = [guild_id]
        if q:
            query += " AND LOWER(role_name) LIKE ?"
            params.append(f"%{q.lower()}%")
        query += " LIMIT 50"
        try:
            await c.execute(query, params)
            rows = await c.fetchall()
            roles = [{
                "role_id": str(row["role_id"]),
                "role_name": row["role_name"],
                "role_color": 0,
                "id": str(row["role_id"]),
                "name": row["role_name"],
                "color": 0
            } for row in rows]
        except Exception:
            logger.error("DB roles fetch error", exc_info=True)
            roles = []
        return {"roles": roles}

class CategoryPermUpdate(BaseModel):
    commands: List[str]
    is_enabled: int

@app.post("/api/commands/category/{guild_id}")
async def update_category_commands(guild_id: str, req: CategoryPermUpdate, _: dict = Depends(verify_write_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        for cmd_name in req.commands:
            await c.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                         VALUES (?, ?, ?, '[]')
                         ON CONFLICT(guild_id, command_name) 
                         DO UPDATE SET is_enabled=excluded.is_enabled''',
                      (guild_id, cmd_name, req.is_enabled))
        await conn.commit()
        return {"status": "success"}

class CategoryRoleUpdate(BaseModel):
    commands: List[str]
    role_id: str

@app.post("/api/commands/category/{guild_id}/roles")
async def add_role_to_category(guild_id: str, req: CategoryRoleUpdate, _: dict = Depends(verify_write_access)):
    import json
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        for cmd_name in req.commands:
            await c.execute("SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", (guild_id, cmd_name))
            row = await c.fetchone()
            is_enabled = 1
            allowed_roles = []
            if row:
                is_enabled = row["is_enabled"]
                if row["allowed_roles"] and row["allowed_roles"] != "[]":
                    try:
                        allowed_roles = json.loads(row["allowed_roles"])
                    except Exception:
                        pass
            if req.role_id not in allowed_roles:
                allowed_roles.append(req.role_id)
                
            await c.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                         VALUES (?, ?, ?, ?)
                         ON CONFLICT(guild_id, command_name) 
                         DO UPDATE SET allowed_roles=excluded.allowed_roles''',
                      (guild_id, cmd_name, is_enabled, json.dumps(allowed_roles)))
        await conn.commit()
        return {"status": "success"}

@app.post("/api/commands/category/{guild_id}/roles/remove")
async def remove_role_from_category(guild_id: str, req: CategoryRoleUpdate, _: dict = Depends(verify_write_access)):
    import json
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        for cmd_name in req.commands:
            await c.execute("SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", (guild_id, cmd_name))
            row = await c.fetchone()
            
            if not row:
                continue
                
            allowed_roles = []
            if row["allowed_roles"] and row["allowed_roles"] != "[]":
                try:
                    allowed_roles = json.loads(row["allowed_roles"])
                except Exception:
                    pass
                    
            if req.role_id in allowed_roles:
                allowed_roles.remove(req.role_id)
                await c.execute("UPDATE command_permissions SET allowed_roles = ? WHERE guild_id = ? AND command_name = ?", 
                          (json.dumps(allowed_roles), guild_id, cmd_name))
                          
        await conn.commit()
        return {"status": "success"}

# ---------------------------------------------------------------------------
# Pending Actions (V2) - Moderasyon
# ---------------------------------------------------------------------------
class ActionCreate(BaseModel):
    target_user_id: str
    action_type: str # 'mute', 'ban', 'kick' vb.
    reason: str

@app.post("/api/actions/{guild_id}")
async def create_action(guild_id: str, req: ActionCreate, _: dict = Depends(verify_write_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        await c.execute('''INSERT INTO pending_actions (guild_id, target_user_id, action_type, reason)
                     VALUES (?, ?, ?, ?)''', 
                  (guild_id, req.target_user_id, req.action_type, req.reason))
        await conn.commit()
        return {"status": "success"}

# --- PANEL ACCESS PERMISSIONS / RBAC (grant/revoke of read/write tiers;
# not login authentication — entry is gated by the JWT allowed_guilds tier) ---

class PanelAuthUpdate(BaseModel):
    target_id: str
    target_type: str # 'user' or 'role'
    permission_level: str # 'read' or 'write'

@app.get("/api/panel_auth/{guild_id}")
async def get_panel_auth(guild_id: str, _: dict = Depends(verify_owner_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            return {"permissions": []}
        c = conn.cursor()
        await c.execute("SELECT target_id, target_type, permission_level FROM panel_access_controls WHERE guild_id = ?", (guild_id,))
        rows = await c.fetchall()
        return {"permissions": rows}

@app.post("/api/panel_auth/{guild_id}")
async def update_panel_auth(guild_id: str, req: PanelAuthUpdate, _: dict = Depends(verify_owner_access)):
    if req.permission_level not in ["read", "write"]:
        raise HTTPException(status_code=400, detail="Invalid permission level")
    if req.target_type not in ["user", "role"]:
        raise HTTPException(status_code=400, detail="Invalid target type")
        
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        await c.execute('''INSERT INTO panel_access_controls (guild_id, target_id, target_type, permission_level)
                     VALUES (?, ?, ?, ?)
                     ON CONFLICT(guild_id, target_id)
                     DO UPDATE SET permission_level = excluded.permission_level, target_type = excluded.target_type''',
                  (guild_id, req.target_id, req.target_type, req.permission_level))
        await conn.commit()
        return {"status": "success"}

@app.delete("/api/panel_auth/{guild_id}/{target_id}")
async def delete_panel_auth(guild_id: str, target_id: str, _: dict = Depends(verify_owner_access)):
    async with await get_db_connection() as conn:
        if not conn or not conn.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        c = conn.cursor()
        await c.execute("DELETE FROM panel_access_controls WHERE guild_id = ? AND target_id = ?", (guild_id, target_id))
        await conn.commit()
        return {"status": "success"}

@app.post("/api/upload-banner")
async def upload_banner(
    token: str = Form(...),
    file: UploadFile = File(...),
    bar_color: str = Form(default="#10B981"),
    border_color: str = Form(default="#00C8FF"),
    border_width: int = Form(default=6),
    overlay_opacity: int = Form(default=60),
    name_color: str = Form(default="#FFFFFF"),
    blur_amount: int = Form(default=0),
):
    if not Image:
        raise HTTPException(status_code=500, detail="Pillow not installed on server")

    # Clamp values
    border_width = max(2, min(16, border_width))
    overlay_opacity = max(0, min(85, overlay_opacity))
    blur_amount = max(0, min(20, blur_amount))

    # Validate hex colors
    import re as _re
    _hex_re = _re.compile(r'^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$')
    for col in (bar_color, border_color, name_color):
        if not _hex_re.match(col):
            raise HTTPException(status_code=422, detail=f"Invalid color code: {col}")

    async with await get_db_connection() as db:
        if not db or not db.conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        cursor = db.cursor()

        # Clean up expired tokens in background
        try:
            await cursor.execute("DELETE FROM upload_tokens WHERE expires_at < :1", (int(time.time()),))
            await db.commit()
        except Exception:
            pass

        await cursor.execute("SELECT user_id, expires_at FROM upload_tokens WHERE token = :1", (token,))
        row = await cursor.fetchone()

        if not row:
            raise HTTPException(status_code=401, detail="Invalid or already-used token.")

        user_id = row['user_id']
        expires_at = row['expires_at']

        if time.time() > expires_at:
            await cursor.execute("DELETE FROM upload_tokens WHERE token = :1", (token,))
            await db.commit()
            raise HTTPException(status_code=401, detail="Token has expired.")

        # Atomic delete
        await cursor.execute("DELETE FROM upload_tokens WHERE token = :1", (token,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=401, detail="Invalid or already-used token.")
        await db.commit()

        # Process image
        content = await file.read()
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File is too large (max 5MB).")

        # Magic byte validation (PNG, JPEG, WEBP, GIF)
        is_valid_image = False
        if content.startswith(b'\x89PNG\r\n\x1a\n'):
            is_valid_image = True
        elif content.startswith(b'\xff\xd8\xff'):
            is_valid_image = True
        elif content.startswith(b'RIFF') and b'WEBP' in content[:16]:
            is_valid_image = True
        elif content.startswith(b'GIF87a') or content.startswith(b'GIF89a'):
            is_valid_image = True

        if not is_valid_image:
            raise HTTPException(status_code=400, detail="Invalid file format. Only PNG, JPG, WEBP and GIF are accepted.")

        try:
            # Prevent Decompression Bombs (Limit to 10 Megapixels)
            Image.MAX_IMAGE_PIXELS = 10_000_000
            
            img = Image.open(io.BytesIO(content))
            if img.width > 4000 or img.height > 4000:
                raise HTTPException(status_code=400, detail="Image resolution is too high. You can upload at most 4000x4000 pixels.")
                
            img = img.convert("RGBA")
            img = ImageOps.fit(img, (900, 250), method=Image.Resampling.LANCZOS)
            
            # Apply blur before saving (bot reads raw file, blur baked in)
            if blur_amount > 0:
                from PIL import ImageFilter as _IF
                img = img.filter(_IF.GaussianBlur(radius=blur_amount))

            banner_dir = os.path.join(os.path.dirname(BASE_DIR), "foxy-bg")
            os.makedirs(banner_dir, exist_ok=True)
            bg_path = os.path.join(banner_dir, f"{user_id}.png")
            img.save(bg_path, "PNG", optimize=True)
        except HTTPException:
            raise
        except Exception:
            logger.exception("Banner resmi islenemedi user_id=%s", user_id)
            raise HTTPException(status_code=400, detail="The image could not be processed. Please upload a valid PNG, JPG, WEBP or GIF file.")

        # Save customization to global_profiles in Oracle
        await cursor.execute(
            """
            MERGE INTO global_profiles trg
            USING (SELECT :1 AS user_id, :2 AS bar_color, :3 AS border_color, :4 AS border_width, :5 AS overlay_opacity, :6 AS name_color, :7 AS blur_amount FROM dual) src
            ON (trg.user_id = src.user_id)
            WHEN MATCHED THEN UPDATE SET 
                trg.bar_color = src.bar_color, 
                trg.border_color = src.border_color, 
                trg.border_width = src.border_width, 
                trg.overlay_opacity = src.overlay_opacity, 
                trg.name_color = src.name_color,
                trg.blur_amount = src.blur_amount
            WHEN NOT MATCHED THEN INSERT (user_id, bar_color, border_color, border_width, overlay_opacity, name_color, blur_amount)
            VALUES (src.user_id, src.bar_color, src.border_color, src.border_width, src.overlay_opacity, src.name_color, src.blur_amount)
            """,
            (user_id, bar_color, border_color, border_width, overlay_opacity, name_color, blur_amount)
        )
        await db.commit()
        return {"status": "success", "message": "Rank card updated successfully."}




class StringOverrideUpdate(BaseModel):
    key: str
    text: str = ""


class AntiNukeSettingsUpdate(BaseModel):
    enabled: bool = True
    mode: str = "stop_actions"
    window_seconds: int = 60
    ban_threshold: int = 5
    kick_threshold: int = 5
    role_threshold: int = 10
    channel_delete_threshold: int = 3


class RepRewardCreate(BaseModel):
    min_rep: int
    role_id: str


class TicketDepthUpdate(BaseModel):
    rating_enabled: Optional[bool] = None
    reminder_hours: Optional[int] = None
    autoclose_hours: Optional[int] = None
    autoclose_grace_hours: Optional[int] = None


class SuggestionSettingsUpdate(BaseModel):
    channel_id: Optional[str] = None
    log_channel_id: Optional[str] = None


@app.get("/api/string-overrides/{guild_id}")
async def get_string_overrides(guild_id: str, _: dict = Depends(verify_guild_access)):
    from core.i18n import DEFAULT_LOCALE as BOT_DEFAULT_LOCALE
    from core.i18n import normalize_locale as _normalize_bot_locale
    from core.i18n import t as bot_t
    from core.string_overrides import OVERRIDABLE_KEYS

    await _ensure_shared_db_pool()
    overrides = await shared_db.get_guild_string_overrides(guild_id)
    # Current default text per key, resolved from the bot locale
    # catalog in the guild's language (falling back to the bot default
    # locale on any failure) so the panel can preview what blank text
    # falls back to instead of a bare "(default text)" placeholder.
    default_locale = BOT_DEFAULT_LOCALE
    conn = None
    try:
        conn = await get_db_connection()
        if conn:
            raw_locale = await _read_guild_language(conn.cursor(), guild_id)
            default_locale = _normalize_bot_locale(raw_locale) or BOT_DEFAULT_LOCALE
    except Exception as exc:
        logger.warning("string-overrides: guild language read failed (%s); using default locale", exc, exc_info=True)
        default_locale = BOT_DEFAULT_LOCALE
    finally:
        if conn:
            try:
                await conn.close()
            except Exception:
                pass
    keys = [
        {
            "key": key,
            "label_key": label,
            "text": (overrides or {}).get(key, ""),
            "default_text": bot_t(key, default_locale),
            "default_locale": default_locale,
        }
        for key, label in OVERRIDABLE_KEYS.items()
    ]
    return {"keys": keys, "overrides": overrides or {}, "default_locale": default_locale}

@app.post("/api/string-overrides/{guild_id}")
async def set_string_override(guild_id: str, req: StringOverrideUpdate, _: dict = Depends(verify_write_access)):
    from core.i18n_store import set_guild_string_override

    await _ensure_shared_db_pool()
    try:
        mapping = await set_guild_string_override(shared_db, guild_id, req.key, req.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "success", "overrides": mapping}

@app.delete("/api/string-overrides/{guild_id}/{key:path}")
async def delete_string_override(guild_id: str, key: str, _: dict = Depends(verify_write_access)):
    from core.i18n_store import delete_guild_string_override, get_guild_overrides

    await _ensure_shared_db_pool()
    try:
        await delete_guild_string_override(shared_db, guild_id, key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    mapping = await get_guild_overrides(shared_db, guild_id)
    return {"status": "success", "overrides": mapping}

def _anti_nuke_payload(settings) -> dict:
    return {
        "enabled": bool(settings.enabled),
        "mode": settings.mode,
        "window_seconds": int(settings.window_seconds),
        "ban_threshold": int(settings.ban_threshold),
        "kick_threshold": int(settings.kick_threshold),
        "role_threshold": int(settings.role_threshold),
        "channel_delete_threshold": int(settings.channel_delete_threshold),
        "locked": bool(settings.locked),
        "locked_at_epoch": float(settings.locked_at_epoch or 0),
        "locked_by": settings.locked_by or "",
    }

@app.get("/api/settings/anti-nuke/{guild_id}")
async def get_anti_nuke(guild_id: str, _: dict = Depends(verify_guild_access)):
    from core.anti_nuke import AntiNukeSettings

    await _ensure_shared_db_pool()
    settings = await shared_db.get_anti_nuke_settings(guild_id)
    if settings is None:
        settings = AntiNukeSettings(guild_id=str(guild_id))
    return _anti_nuke_payload(settings)

@app.post("/api/settings/anti-nuke/{guild_id}")
async def update_anti_nuke(guild_id: str, req: AntiNukeSettingsUpdate, _: dict = Depends(verify_owner_access)):
    from core.anti_nuke import MODES, AntiNukeSettings, validate_thresholds

    if req.mode not in MODES:
        raise HTTPException(status_code=400, detail=f"Invalid mode (expected one of {', '.join(MODES)}).")
    error = validate_thresholds(
        window_seconds=req.window_seconds, ban=req.ban_threshold,
        kick=req.kick_threshold, role=req.role_threshold,
        channel_delete=req.channel_delete_threshold,
    )
    if error is not None:
        raise HTTPException(status_code=400, detail=f"Invalid anti-nuke numbers ({error}).")
    await _ensure_shared_db_pool()
    existing = await shared_db.get_anti_nuke_settings(guild_id)
    if existing is None:
        existing = AntiNukeSettings(guild_id=str(guild_id))
    # Lock state is bot-owned (panic lock/unlock run on the live bot);
    # a settings save must never smuggle a lock change through.
    existing.enabled = bool(req.enabled)
    existing.mode = req.mode
    existing.window_seconds = int(req.window_seconds)
    existing.ban_threshold = int(req.ban_threshold)
    existing.kick_threshold = int(req.kick_threshold)
    existing.role_threshold = int(req.role_threshold)
    existing.channel_delete_threshold = int(req.channel_delete_threshold)
    await shared_db.set_anti_nuke_settings(guild_id, existing)
    return _anti_nuke_payload(existing)

@app.get("/api/analytics/{guild_id}")
async def get_analytics(guild_id: str, limit: int = 10, _: dict = Depends(verify_guild_access)):
    from core.analytics import clamp_top_limit, parse_channel_totals

    capped = clamp_top_limit(limit)
    await _ensure_shared_db_pool()
    top_channels = parse_channel_totals(await shared_db.get_top_channel_stats(guild_id))[:capped]
    top_members = []
    try:
        summaries = await shared_db.get_guild_activity_summaries(guild_id)
    except Exception:
        summaries = []
    rows = []
    for row in summaries or []:
        if isinstance(row, dict):
            rows.append({
                "user_id": str(row.get("user_id", "")),
                "total": int(row.get("total") or 0),
                "last_active": str(row["last_active"]) if row.get("last_active") is not None else None,
            })
    rows.sort(key=lambda r: (-r["total"], r["user_id"]))
    top_members = rows[:capped]
    return {"top_channels": top_channels, "top_members": top_members, "limit": capped}

@app.get("/api/rep-rewards/{guild_id}")
async def get_rep_rewards(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    rewards = await shared_db.get_rep_rewards(guild_id)
    return {"rewards": [{"min_rep": int(t), "role_id": str(r)} for t, r in rewards]}

@app.post("/api/rep-rewards/{guild_id}")
async def create_rep_reward(guild_id: str, req: RepRewardCreate, _: dict = Depends(verify_write_access)):
    role_id = (req.role_id or "").strip()
    if int(req.min_rep) < 1:
        raise HTTPException(status_code=400, detail="Threshold must be at least 1.")
    if not role_id.isdigit() or role_id == str(guild_id):
        raise HTTPException(status_code=400, detail="Invalid role (a role id other than @everyone).")
    await _ensure_shared_db_pool()
    await shared_db.set_rep_reward(guild_id, int(req.min_rep), role_id)
    rewards = await shared_db.get_rep_rewards(guild_id)
    return {"status": "success", "rewards": [{"min_rep": int(t), "role_id": str(r)} for t, r in rewards]}

@app.delete("/api/rep-rewards/{guild_id}/{min_rep}")
async def delete_rep_reward(guild_id: str, min_rep: int, _: dict = Depends(verify_write_access)):
    await _ensure_shared_db_pool()
    removed = await shared_db.remove_rep_reward(guild_id, int(min_rep))
    if not removed:
        raise HTTPException(status_code=404, detail="Rep reward not found.")
    rewards = await shared_db.get_rep_rewards(guild_id)
    return {"status": "success", "rewards": [{"min_rep": int(t), "role_id": str(r)} for t, r in rewards]}


class LevelRewardItem(BaseModel):
    level: int
    role_id: str


class LevelRewardsUpdate(BaseModel):
    rewards: List[LevelRewardItem] = []
    # Optional per-guild stack|sequential choice; omitted = keep current.
    # Plain str (not Literal) so an invalid value is our 400, not 422.
    mode: Optional[str] = None


def _fetch_guild_role_ids(guild_id: str):
    """Live guild role snowflakes via the bot token, or None when unavailable.

    None means "cannot check" (no token, Discord error, empty payload):
    callers then fall back to snowflake-shape validation only, matching
    the rep-rewards endpoint. A non-empty set must contain every role.
    """
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        return None
    try:
        headers = {"Authorization": f"Bot {token}"}
        res = requests.get(f"https://discord.com/api/v10/guilds/{guild_id}/roles", headers=headers, timeout=5)
        if res.status_code != 200:
            return None
        ids = {str(r["id"]) for r in res.json() if r.get("name") != "@everyone"}
        return ids or None
    except Exception:
        logger.error("Level rewards: guild roles fetch failed", exc_info=True)
        return None


def _validate_level_rewards(guild_id: str, items) -> list:
    """Validate a leveling-reward payload; return sorted (level, role_id) pairs.

    Levels must be unique int 1..100; role ids must be snowflakes other
    than @everyone (the guild id) and, where the live guild role payload
    is available, must exist in it.
    """
    pairs = []
    seen = set()
    for item in items or []:
        level = item.get("level") if isinstance(item, dict) else getattr(item, "level", None)
        role_id = item.get("role_id") if isinstance(item, dict) else getattr(item, "role_id", None)
        if type(level) is not int or not (1 <= level <= 100):
            raise HTTPException(status_code=400, detail="Level must be between 1 and 100.")
        if level in seen:
            raise HTTPException(status_code=400, detail=f"Duplicate level {level}.")
        seen.add(level)
        role_id = str(role_id or "").strip()
        if not role_id.isdigit() or not (17 <= len(role_id) <= 20) or role_id == str(guild_id):
            raise HTTPException(status_code=400, detail="Invalid role (a role snowflake other than @everyone).")
        pairs.append((level, role_id))
    if pairs:
        live_role_ids = _fetch_guild_role_ids(str(guild_id))
        if live_role_ids is not None:
            unknown = [role_id for _, role_id in pairs if role_id not in live_role_ids]
            if unknown:
                raise HTTPException(status_code=400, detail="Role does not exist in this guild.")
    pairs.sort(key=lambda p: p[0])
    return pairs


def _level_rewards_payload(guild_id: str, pairs, mode: str = "stack") -> dict:
    return {
        "guild_id": str(guild_id),
        "rewards": [{"level": int(level), "role_id": str(role_id)} for level, role_id in pairs],
        "mode": mode if mode in ("stack", "sequential") else "stack",
    }


async def _current_level_reward_mode(guild_id: str) -> str:
    """Stored reward mode, or 'stack' when unset/unavailable.

    DBs/fakes without ``get_level_reward_mode`` keep the historical
    stack behaviour (mirrors the bot grant-path fallback).
    """
    getter = getattr(shared_db, "get_level_reward_mode", None)
    if getter is None:
        return "stack"
    try:
        value = await getter(guild_id)
    except Exception:
        logger.error("Level rewards: mode read failed", exc_info=True)
        return "stack"
    return value if value in ("stack", "sequential") else "stack"


@app.get("/api/level-rewards/{guild_id}")
async def get_level_rewards(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    rewards = await shared_db.get_level_rewards(guild_id)
    mode = await _current_level_reward_mode(guild_id)
    return _level_rewards_payload(guild_id, rewards, mode)


@app.put("/api/level-rewards/{guild_id}")
async def replace_level_rewards_endpoint(guild_id: str, req: LevelRewardsUpdate, _: dict = Depends(verify_write_access)):
    # Validate mode before any write (invalid mode never touches rows).
    requested_mode = None
    if req.mode is not None:
        requested_mode = str(req.mode).strip().lower()
        if requested_mode not in ("stack", "sequential"):
            raise HTTPException(status_code=400, detail="Invalid mode (stack or sequential).")
    pairs = _validate_level_rewards(guild_id, req.rewards)
    await _ensure_shared_db_pool()
    rewards = await shared_db.replace_level_rewards(guild_id, pairs)
    mode = await _current_level_reward_mode(guild_id)
    if requested_mode is not None:
        setter = getattr(shared_db, "set_level_reward_mode", None)
        if setter is not None:
            mode = await setter(guild_id, requested_mode)
        else:
            mode = requested_mode
    return {"status": "success", **_level_rewards_payload(guild_id, rewards, mode)}

def _validate_hours(name: str, value) -> None:
    # Mirrors the cog bounds (Commands/tickets.py: 0 disables, 8760 max).
    if value is not None and not (0 <= int(value) <= 8760):
        raise HTTPException(status_code=400, detail=f"Invalid {name} (0..8760).")

@app.get("/api/settings/ticket-depth/{guild_id}")
async def get_ticket_depth(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    return await shared_db.get_ticket_depth_settings(guild_id)

@app.post("/api/settings/ticket-depth/{guild_id}")
async def update_ticket_depth(guild_id: str, req: TicketDepthUpdate, _: dict = Depends(verify_write_access)):
    _validate_hours("reminder_hours", req.reminder_hours)
    _validate_hours("autoclose_hours", req.autoclose_hours)
    _validate_hours("autoclose_grace_hours", req.autoclose_grace_hours)
    await _ensure_shared_db_pool()
    kwargs = {}
    if req.rating_enabled is not None:
        kwargs["rating_enabled"] = bool(req.rating_enabled)
    if req.reminder_hours is not None:
        kwargs["reminder_hours"] = int(req.reminder_hours)
    if req.autoclose_hours is not None:
        kwargs["autoclose_hours"] = int(req.autoclose_hours)
    if req.autoclose_grace_hours is not None:
        kwargs["autoclose_grace_hours"] = int(req.autoclose_grace_hours)
    await shared_db.set_ticket_depth_settings(guild_id, **kwargs)
    return await shared_db.get_ticket_depth_settings(guild_id)

def _valid_channel_or_none(guild_id: str, value, field: str):
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    mention = re.fullmatch(r"<#([0-9]+)>", text)
    if mention:
        return mention.group(1)
    if not text.isdigit():
        raise HTTPException(status_code=400, detail=f"Invalid {field} (a channel id, or empty to clear).")
    return text

@app.get("/api/settings/suggestions/{guild_id}")
async def get_suggestion_settings(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    row = await shared_db.fetchone(
        "SELECT channel_id, log_channel_id FROM suggestion_config WHERE guild_id = ?", str(guild_id))
    if row is None:
        return {"channel_id": None, "log_channel_id": None}

    def _get(r, key, idx):
        try:
            value = r[key]
        except (KeyError, IndexError, TypeError):
            try:
                value = r[idx]
            except (KeyError, IndexError, TypeError):
                return None
        return str(value) if value is not None else None

    return {"channel_id": _get(row, "channel_id", 0), "log_channel_id": _get(row, "log_channel_id", 1)}

# Single-column upserts (setup.py pattern): INSERT OR REPLACE would delete
# and re-insert the row, nulling the sibling column on SQLite. The
# ON CONFLICT form updates only the listed column on both SQLite and
# (via core/database.py translation) Oracle.
SUGGESTION_CHANNEL_UPSERT = (
    "INSERT INTO suggestion_config (guild_id, channel_id) VALUES (?, ?) "
    "ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id")
SUGGESTION_LOG_CHANNEL_UPSERT = (
    "INSERT INTO suggestion_config (guild_id, log_channel_id) VALUES (?, ?) "
    "ON CONFLICT(guild_id) DO UPDATE SET log_channel_id=excluded.log_channel_id")
# Discord types that can receive posts: 0=text, 5=announcement (matches
# GET /api/discord-channels text_channels).
SUGGESTION_TEXT_CHANNEL_TYPES = (0, 5)


def _fetch_guild_channel_types(guild_id: str):
    """Live guild channels as {id: discord_type} via the bot token, or
    None when unavailable (no token / Discord error / empty payload).
    Mirrors _fetch_guild_role_ids."""
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        return None
    try:
        headers = {"Authorization": f"Bot {token}"}
        res = requests.get(f"https://discord.com/api/v10/guilds/{guild_id}/channels", headers=headers, timeout=5)
        if res.status_code != 200:
            return None
        ids = {str(c["id"]): c.get("type") for c in res.json() if c.get("id")}
        return ids or None
    except Exception:
        logger.error("Suggestion settings: guild channels fetch failed", exc_info=True)
        return None


async def _known_suggestion_channels(guild_id: str):
    """Channels known for this guild as {id: type|None}, or None when
    unknown. Live fetch first (has types); falls back to channel_cache
    ids (no type info -> membership only). An empty/unreadable cache
    returns None and the request falls back to snowflake-shape checks
    only, like the giveaway/level-reward validators."""
    live = _fetch_guild_channel_types(str(guild_id))
    if live:
        return live
    cached = await _giveaway_known_channel_ids(str(guild_id))
    if cached:
        return {cid: None for cid in cached}
    return None


def _validate_suggestion_channel(guild_id: str, value, field: str, known):
    """Suggestion channel validation: empty clears; otherwise the value
    must be a snowflake (17-20 digits, != guild id, <#..> mention ok)
    and, when the guild's channels are known, exist there as a
    text/announcement channel."""
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    mention = re.fullmatch(r"<#([0-9]+)>", text)
    if mention:
        text = mention.group(1)
    if not text.isdigit() or not (17 <= len(text) <= 20) or text == str(guild_id):
        raise HTTPException(status_code=400, detail=f"Invalid {field} (a channel snowflake id, or empty to clear).")
    if known is not None:
        if text not in known:
            raise HTTPException(status_code=400, detail=f"Invalid {field}: channel does not exist in this guild (pick a channel from the list).")
        channel_type = known.get(text)
        if channel_type is not None and channel_type not in SUGGESTION_TEXT_CHANNEL_TYPES:
            raise HTTPException(status_code=400, detail=f"Invalid {field}: channel must be a text channel.")
    return text


@app.post("/api/settings/suggestions/{guild_id}")
async def update_suggestion_settings(guild_id: str, req: SuggestionSettingsUpdate, _: dict = Depends(verify_owner_access)):
    # Same statements the cog runs (Commands/suggestions.py); owner-only
    # to mirror kumiho_check("owner") on suggest channel/logchannel.
    # Both fields validate before any write, so a bad log id cannot
    # leave a half-applied board change behind.
    channel_supplied = req.channel_id is not None and str(req.channel_id).strip() != ""
    log_supplied = req.log_channel_id is not None and str(req.log_channel_id).strip() != ""
    known = None
    if (req.channel_id is not None or req.log_channel_id is not None) and (channel_supplied or log_supplied):
        known = await _known_suggestion_channels(guild_id)
    channel_id = log_channel_id = None
    if req.channel_id is not None:
        channel_id = _validate_suggestion_channel(guild_id, req.channel_id, "channel_id", known)
    if req.log_channel_id is not None:
        log_channel_id = _validate_suggestion_channel(guild_id, req.log_channel_id, "log_channel_id", known)
    await _ensure_shared_db_pool()
    if req.channel_id is not None:
        await shared_db.execute(SUGGESTION_CHANNEL_UPSERT, str(guild_id), channel_id)
    if req.log_channel_id is not None:
        await shared_db.execute(SUGGESTION_LOG_CHANNEL_UPSERT, str(guild_id), log_channel_id)
    return await get_suggestion_settings(guild_id, {})


# Join verification (Discord: f.setup -> Join Verification, JoinVerifySetupView).
# Same stored row the setup panel writes (join_gate_settings via
# core.join_gate fetch/save helpers), so a save here is visible in Discord
# and vice versa. Save semantics mirror the Discord panel exactly:
# verify_enabled follows channel presence; hold is one of the panel presets.
JOIN_VERIFY_HOLD_PRESETS = (3600, 21600, 86400, 259200, 0)


class JoinVerificationUpdate(BaseModel):
    # Master join-gate switch (join_gate_settings.enabled). verification_active()
    # requires it AND verify_enabled AND a channel, so a save that only sets the
    # channel/role/hold can otherwise silently admit everyone.
    enabled: Optional[bool] = None
    gate_enabled: Optional[bool] = None
    verify_enabled: Optional[bool] = None
    channel_id: Optional[str] = None
    verified_role_id: Optional[str] = None
    hold_seconds: Optional[int] = None


def _valid_role_or_none(value, field: str):
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    mention = re.fullmatch(r"<@&([0-9]+)>", text)
    if mention:
        return mention.group(1)
    if not text.isdigit():
        raise HTTPException(status_code=400, detail=f"Invalid {field} (a role id, or empty to clear).")
    return text


def _join_verification_payload(guild_id: str, settings) -> dict:
    # ``enabled``/``gate_enabled`` are the MASTER join-gate switch
    # (join_gate_settings.enabled); ``verify_enabled`` is the separate
    # verification-stage flag. (This payload previously reported
    # verify_enabled under ``enabled``; both are now returned explicitly
    # so the master gate can no longer be mistaken for verification.)
    from core.join_gate import verification_active

    gate_enabled = bool(getattr(settings, "enabled", False)) if settings else False
    verify_enabled = bool(getattr(settings, "verify_enabled", False)) if settings else False
    return {
        "guild_id": str(guild_id),
        "enabled": gate_enabled,
        "gate_enabled": gate_enabled,
        "verify_enabled": verify_enabled,
        "verification_active": verification_active(settings) if settings else False,
        "channel_id": (str(settings.verify_channel_id) if settings and settings.verify_channel_id else None),
        "verified_role_id": (str(settings.verified_role_id) if settings and settings.verified_role_id else None),
        "hold_seconds": int(getattr(settings, "verify_hold_seconds", 86400) or 0) if settings else 86400,
    }


@app.get("/api/settings/join-verification/{guild_id}")
async def get_join_verification_settings(guild_id: str, _: dict = Depends(verify_guild_access)):
    from core.join_gate import fetch_join_gate_settings

    await _ensure_shared_db_pool()
    settings = await fetch_join_gate_settings(shared_db, str(guild_id))
    return _join_verification_payload(guild_id, settings)


@app.post("/api/settings/join-verification/{guild_id}")
async def update_join_verification_settings(guild_id: str, req: JoinVerificationUpdate, _: dict = Depends(verify_write_access)):
    from core.join_gate import JoinGateSettings, fetch_join_gate_settings, save_join_gate_settings

    if req.hold_seconds is not None and int(req.hold_seconds) not in JOIN_VERIFY_HOLD_PRESETS:
        raise HTTPException(status_code=400, detail="invalid_hold_seconds")
    await _ensure_shared_db_pool()
    settings = await fetch_join_gate_settings(shared_db, str(guild_id))
    if settings is None:
        settings = JoinGateSettings(guild_id=str(guild_id))
    if req.channel_id is not None:
        settings.verify_channel_id = _valid_channel_or_none(guild_id, req.channel_id, "channel_id")
    if req.verified_role_id is not None:
        settings.verified_role_id = _valid_role_or_none(req.verified_role_id, "verified_role_id")
    if req.hold_seconds is not None:
        settings.verify_hold_seconds = int(req.hold_seconds)
    # Master gate (join_gate_settings.enabled): settable via enabled/gate_enabled.
    # Absent in the payload -> leave the stored master switch untouched.
    master = req.gate_enabled if req.gate_enabled is not None else req.enabled
    if master is not None:
        settings.enabled = bool(master)
    # Discord panel: verify_enabled follows the gate channel unless explicitly set.
    settings.verify_enabled = (
        bool(req.verify_enabled) if req.verify_enabled is not None
        else settings.verify_channel_id is not None
    )
    if not await save_join_gate_settings(shared_db, str(guild_id), settings):
        raise HTTPException(status_code=500, detail="Join verification settings could not be saved.")
    return _join_verification_payload(guild_id, settings)


class WelcomeSettingsUpdate(BaseModel):
    enabled: Optional[bool] = None
    channel_id: Optional[str] = None
    message: Optional[str] = None


class WelcomeCardSettingsUpdate(BaseModel):
    welcome_enabled: Optional[bool] = None
    goodbye_enabled: Optional[bool] = None
    welcome_phrase: Optional[str] = None
    goodbye_phrase: Optional[str] = None


# Welcome/goodbye card backgrounds (shared seam with the bot renderer):
# Data/welcome_cards/<guild_id>.<png|jpg|webp> is the background image and
# Data/welcome_cards/<guild_id>.json is the same-name sidecar holding
# welcome_enabled / goodbye_enabled / welcome_phrase / goodbye_phrase.
# This API reads and writes exactly that store -- never a second one.
# Validation mirrors the rank-background upload (/api/upload-banner):
# 5MB cap, magic-byte sniff, 4000x4000 and 10-megapixel caps (GIF is not
# accepted here; only png/jpg/webp). Phrase caps mirror the welcome
# message cap (1000 chars, above).
WELCOME_CARD_MAX_BYTES = 5 * 1024 * 1024
WELCOME_CARD_MAX_DIMENSION = 4000
WELCOME_CARD_MAX_PIXELS = 10_000_000
WELCOME_CARD_PHRASE_MAX = 1000
_WELCOME_CARD_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
_WELCOME_CARD_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
_WELCOME_CARD_CONTENT_TYPES = {
    "image/png": (".png", "image/png", "PNG"),
    "image/jpeg": (".jpg", "image/jpeg", "JPEG"),
    "image/jpg": (".jpg", "image/jpeg", "JPEG"),
    "image/webp": (".webp", "image/webp", "WEBP"),
}


def _welcome_card_dir() -> Path:
    override = os.getenv("WELCOME_CARD_DIR") or os.getenv("WELCOME_CARDS_DIR")
    if override:
        return Path(override)
    return Path(BASE_DIR) / "Data" / "welcome_cards"


def _welcome_card_guild_id(guild_id: str) -> str:
    # The guild id becomes a filename; keep it a plain snowflake so no
    # path traversal or separator can ever reach the filesystem.
    guild_str = str(guild_id)
    if not re.fullmatch(r"\d{1,20}", guild_str):
        raise HTTPException(status_code=400, detail="Invalid guild_id.")
    return guild_str


def _welcome_card_defaults() -> dict:
    return {
        "welcome_enabled": False,
        "goodbye_enabled": False,
        "welcome_phrase": "",
        "goodbye_phrase": "",
    }


def _read_welcome_card_sidecar(guild_id: str) -> dict:
    """Raw sidecar dict (unknown keys preserved on write), {} if absent."""
    path = _welcome_card_dir() / f"bg-{guild_id}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _normalized_welcome_card(sidecar: dict) -> dict:
    card = _welcome_card_defaults()
    for key in ("welcome_enabled", "goodbye_enabled"):
        if key in sidecar:
            card[key] = bool(sidecar[key])
    for key in ("welcome_phrase", "goodbye_phrase"):
        if key in sidecar and sidecar[key] is not None:
            card[key] = str(sidecar[key])
    return card


def _find_welcome_card_background(guild_id: str):
    directory = _welcome_card_dir()
    for ext in _WELCOME_CARD_EXTENSIONS:
        candidate = directory / f"bg-{guild_id}{ext}"
        if candidate.is_file():
            return candidate
    return None


def _welcome_card_payload(guild_id: str) -> dict:
    if not re.fullmatch(r"\d{1,20}", str(guild_id)):
        card = _welcome_card_defaults()
        card["has_background"] = False
        card["background_media_type"] = None
        return card
    background = _find_welcome_card_background(guild_id)
    card = _normalized_welcome_card(_read_welcome_card_sidecar(guild_id))
    card["has_background"] = background is not None
    card["background_media_type"] = (
        _WELCOME_CARD_MEDIA_TYPES.get(background.suffix.lower())
        if background is not None else None
    )
    return card


def _atomic_write_file(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp_path.write_bytes(content)
        os.replace(tmp_path, path)
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


def _write_welcome_card_sidecar(guild_id: str, card: dict) -> dict:
    # Preserve any keys this API does not own; the four card keys win.
    raw = _read_welcome_card_sidecar(guild_id)
    normalized = _normalized_welcome_card(card)
    raw.update(normalized)
    path = _welcome_card_dir() / f"bg-{guild_id}.json"
    _atomic_write_file(
        path, json.dumps(raw, ensure_ascii=False, indent=2).encode("utf-8"))
    return normalized


def _sniff_welcome_card_image(content: bytes, content_type) -> tuple:
    """(extension, media_type, PIL format) from magic bytes; the declared
    content-type must agree (png/jpg/webp only -- no GIF here)."""
    detected = None
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        detected = (".png", "image/png", "PNG")
    elif content.startswith(b"\xff\xd8\xff"):
        detected = (".jpg", "image/jpeg", "JPEG")
    elif content.startswith(b"RIFF") and b"WEBP" in content[:16]:
        detected = (".webp", "image/webp", "WEBP")
    if detected is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Only PNG, JPG and WEBP images are accepted.")
    declared = str(content_type or "").split(";")[0].strip().lower()
    expected = _WELCOME_CARD_CONTENT_TYPES.get(declared)
    if expected is None or expected[1] != detected[1]:
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Only PNG, JPG and WEBP images are accepted.")
    return detected


def _welcome_payload(guild_id: str, row) -> dict:
    # row is Database.get_welcome_settings' (channel_id, message) tuple or
    # None. There is no `enabled` column: a saved row (even both NULLs, the
    # "automatic channel + default text" choice) is the setup panel's
    # "installed" signal, so enabled mirrors row existence exactly.
    if row is None:
        channel_id, message = None, None
    elif isinstance(row, dict):
        channel_id = row.get("welcome_channel_id")
        message = row.get("welcome_message")
    else:
        channel_id = row[0] if len(row) > 0 else None
        message = row[1] if len(row) > 1 else None
    return {
        "guild_id": str(guild_id),
        "enabled": row is not None,
        "channel_id": str(channel_id) if channel_id else None,
        "message": str(message) if message else "",
        # Additive card block (welcome/goodbye card backgrounds + sidecar
        # flags/phrases from Data/welcome_cards/); older clients ignore it.
        "card": _welcome_card_payload(str(guild_id)),
    }


@app.get("/api/settings/welcome/{guild_id}")
async def get_welcome_settings_endpoint(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    row = await shared_db.get_welcome_settings(str(guild_id))
    return _welcome_payload(guild_id, row)


async def _known_welcome_channels(guild_id: str):
    """Channels known for this guild as {id: type|None}, or None.

    Reuses the suggestion-settings lookup: a live Discord fetch first
    (carries text/announcement types), falling back to channel_cache
    ids (existence only, no type). None means neither source answered
    (no token / empty or unreadable cache); callers then fall back to
    the digit/mention shape check only, rather than rejecting a real
    channel whose cache has not synced yet -- the bot stays the
    ultimate validator, exactly like suggestions/giveaways.
    """
    return await _known_suggestion_channels(str(guild_id))


def _validate_welcome_channel(channel_id, field: str, known):
    """Existence/type check for a welcome channel already shape-checked
    by _valid_channel_or_none. Unknown guild channels (known=None) pass
    through; known entries must exist in this guild and, when a type is
    known, be text (0) or announcement (5)."""
    if not channel_id or known is None:
        return channel_id
    if channel_id not in known:
        raise HTTPException(status_code=400, detail=f"Invalid {field}: channel does not exist in this guild (pick a channel from the list).")
    channel_type = known.get(channel_id)
    if channel_type is not None and channel_type not in SUGGESTION_TEXT_CHANNEL_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid {field}: channel must be a text channel.")
    return channel_id


@app.put("/api/settings/welcome/{guild_id}")
async def update_welcome_settings_endpoint(guild_id: str, req: WelcomeSettingsUpdate, _: dict = Depends(verify_write_access)):
    # Mirrors exactly what the bot reads (core.onboarding.fetch_welcome_settings
    # via Database.get/set_welcome_settings): welcome_channel_id +
    # welcome_message only, no new schema. enabled=False is the setup
    # panel's reset (DELETE the row -> automatic channel + default text);
    # empty channel/message with enabled on saves NULLs (bot defaults).
    message = (req.message or "").strip()
    if len(message) > 1000:  # welcome_message VARCHAR2(1000) / setup modal max
        raise HTTPException(status_code=400, detail="Invalid message (at most 1000 characters).")
    channel_id = _valid_channel_or_none(guild_id, req.channel_id, "channel_id")
    if req.enabled is not False and channel_id:
        # Validate before any write; the disable (DELETE) path discards
        # the channel, so it is not validated against guild channels.
        known = await _known_welcome_channels(str(guild_id))
        channel_id = _validate_welcome_channel(channel_id, "channel_id", known)
    await _ensure_shared_db_pool()
    if req.enabled is False:
        await shared_db.execute(
            "DELETE FROM welcome_settings WHERE guild_id=?", str(guild_id))
    else:
        await shared_db.set_welcome_settings(str(guild_id), channel_id, message or None)
    row = await shared_db.get_welcome_settings(str(guild_id))
    return _welcome_payload(guild_id, row)


@app.post("/api/settings/welcome/{guild_id}/card-token")
async def mint_welcome_card_token_endpoint(guild_id: str, payload: dict = Depends(verify_write_access)):
    # One-time-token mint for the Discord welcome/goodbye card background
    # upload (/setup welcome-card), mirroring the rank background token
    # (Commands/leveling.py _create_rank_bg_token: uuid4, 15-min TTL,
    # expired/same-minter cleanup before insert) but stored in the
    # guild-scoped welcome_card_tokens table (core.welcome_card) because
    # upload_tokens is user-scoped with no guild/purpose. Write-gated
    # like the welcome PUT above. The token is a bearer secret: it is
    # only returned here, to the write-authorized panel user, and is
    # consumed once from Discord inside the minted guild.
    from core.welcome_card import create_welcome_card_token

    await _ensure_shared_db_pool()
    minted_by = payload.get("user_id") if isinstance(payload, dict) else None
    try:
        token, expires_at = await create_welcome_card_token(
            shared_db, str(guild_id), minted_by)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid guild_id.")
    except Exception:
        logger.exception("welcome card token mint failed guild_id=%s", guild_id)
        raise HTTPException(status_code=500, detail="Could not create the upload token.")
    return {"token": token, "expires_at": expires_at}
@app.post("/api/settings/welcome/{guild_id}/card/background")
async def upload_welcome_card_background(
        guild_id: str, file: UploadFile = File(...),
        _: dict = Depends(verify_write_access)):
    guild_str = _welcome_card_guild_id(guild_id)
    if not Image:
        raise HTTPException(status_code=500, detail="Pillow not installed on server")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file.")
    if len(content) > WELCOME_CARD_MAX_BYTES:
        raise HTTPException(status_code=413, detail="File is too large (max 5MB).")
    ext, media_type, expected_format = _sniff_welcome_card_image(
        content, file.content_type)
    _prior_pixels = Image.MAX_IMAGE_PIXELS
    try:
        Image.MAX_IMAGE_PIXELS = WELCOME_CARD_MAX_PIXELS
        with Image.open(io.BytesIO(content)) as img:
            if (img.format or "").upper() != expected_format:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid file format. Only PNG, JPG and WEBP images are accepted.")
            if img.width > WELCOME_CARD_MAX_DIMENSION or img.height > WELCOME_CARD_MAX_DIMENSION:
                raise HTTPException(
                    status_code=400,
                    detail="Image resolution is too high. You can upload at most 4000x4000 pixels.")
            if img.width * img.height > WELCOME_CARD_MAX_PIXELS:
                raise HTTPException(
                    status_code=400,
                    detail="Image resolution is too high. You can upload at most 4000x4000 pixels.")
            img.verify()
    except HTTPException:
        raise
    except Exception:
        logger.exception("Welcome card background could not be processed guild_id=%s", guild_str)
        raise HTTPException(
            status_code=400,
            detail="The image could not be processed. Please upload a valid PNG, JPG or WEBP file.")
    finally:
        Image.MAX_IMAGE_PIXELS = _prior_pixels
    directory = _welcome_card_dir()
    destination = directory / f"bg-{guild_str}{ext}"
    _atomic_write_file(destination, content)
    # Replace any prior background stored under a different extension.
    for other_ext in _WELCOME_CARD_EXTENSIONS:
        if other_ext == ext:
            continue
        try:
            (directory / f"bg-{guild_str}{other_ext}").unlink(missing_ok=True)
        except Exception:
            pass
    # Sidecar defaults on first upload; existing flags/phrases preserved.
    _write_welcome_card_sidecar(
        guild_str, _normalized_welcome_card(_read_welcome_card_sidecar(guild_str)))
    return {"status": "success", "card": _welcome_card_payload(guild_str)}


@app.delete("/api/settings/welcome/{guild_id}/card/background")
async def delete_welcome_card_background(
        guild_id: str, _: dict = Depends(verify_write_access)):
    guild_str = _welcome_card_guild_id(guild_id)
    directory = _welcome_card_dir()
    for ext in _WELCOME_CARD_EXTENSIONS:
        try:
            (directory / f"bg-{guild_str}{ext}").unlink(missing_ok=True)
        except Exception:
            pass
    # Card mode off for both directions until a new background is uploaded;
    # phrases are kept so re-uploading restores the previous wording.
    card = _normalized_welcome_card(_read_welcome_card_sidecar(guild_str))
    card["welcome_enabled"] = False
    card["goodbye_enabled"] = False
    _write_welcome_card_sidecar(guild_str, card)
    return {"status": "success", "card": _welcome_card_payload(guild_str)}


@app.get("/api/settings/welcome/{guild_id}/card/background")
async def get_welcome_card_background(
        guild_id: str, _: dict = Depends(verify_guild_access)):
    guild_str = _welcome_card_guild_id(guild_id)
    background = _find_welcome_card_background(guild_str)
    if background is None:
        raise HTTPException(
            status_code=404, detail="No welcome card background for this server.")
    media_type = _WELCOME_CARD_MEDIA_TYPES.get(
        background.suffix.lower(), "application/octet-stream")
    return FileResponse(background, media_type=media_type)


@app.put("/api/settings/welcome/{guild_id}/card")
async def update_welcome_card_settings(
        guild_id: str, req: WelcomeCardSettingsUpdate,
        _: dict = Depends(verify_write_access)):
    guild_str = _welcome_card_guild_id(guild_id)
    card = _normalized_welcome_card(_read_welcome_card_sidecar(guild_str))
    if req.welcome_enabled is not None:
        card["welcome_enabled"] = bool(req.welcome_enabled)
    if req.goodbye_enabled is not None:
        card["goodbye_enabled"] = bool(req.goodbye_enabled)
    for field in ("welcome_phrase", "goodbye_phrase"):
        value = getattr(req, field)
        if value is not None:
            cleaned = str(value).strip()
            if len(cleaned) > WELCOME_CARD_PHRASE_MAX:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid {field} (at most {WELCOME_CARD_PHRASE_MAX} characters).")
            card[field] = cleaned
    if (card["welcome_enabled"] or card["goodbye_enabled"]) \
            and _find_welcome_card_background(guild_str) is None:
        raise HTTPException(
            status_code=400,
            detail="Upload a card background before enabling a card direction.")
    _write_welcome_card_sidecar(guild_str, card)
    return {"status": "success", "card": _welcome_card_payload(guild_str)}


# Join auto-role (Discord: f.setup -> Role Menu -> Save auto-role,
# RoleMenuSetupView.save_auto_callback; grant: Commands/role_menus
# on_member_join). Same stored row the setup panel writes
# (guild_auto_role via Database.set/get_guild_auto_role), so a save here
# is visible in Discord and vice versa. No new schema. PUT is a full
# replace of the single field: role_id empty/null clears it (the helper
# stores NULL = off, exactly like the panel with no role selected).
# Role existence/eligibility (managed, administrator, hierarchy) is not
# re-derived here -- /discord-roles carries no such fields, and the join
# listener re-checks role_ineligible_reason at grant time and skips
# (logging) ineligible roles, the same protection the panel relies on.
class AutoRoleUpdate(BaseModel):
    role_id: Optional[str] = None


def _auto_role_payload(guild_id: str, role_id) -> dict:
    return {
        "guild_id": str(guild_id),
        "enabled": role_id is not None,
        "role_id": str(role_id) if role_id else None,
    }


@app.get("/api/settings/auto-role/{guild_id}")
async def get_auto_role_settings(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    role_id = await shared_db.get_guild_auto_role(str(guild_id))
    return _auto_role_payload(guild_id, role_id)


@app.put("/api/settings/auto-role/{guild_id}")
async def update_auto_role_settings(guild_id: str, req: AutoRoleUpdate, _: dict = Depends(verify_write_access)):
    role_id = _valid_role_or_none(req.role_id, "role_id")
    await _ensure_shared_db_pool()
    await shared_db.set_guild_auto_role(str(guild_id), role_id)
    stored = await shared_db.get_guild_auto_role(str(guild_id))
    return _auto_role_payload(guild_id, stored)


# Role menus (Discord: f.setup -> Role Menu; Commands/role_menus.py
# publish_role_menu posts/edits the panel message). Read-only web
# mirror: the same role_menus + role_menu_roles rows the bot reads
# (Database.list_role_menus -> get_role_menu, canonical menu_mode
# column), returned exactly as stored. There is no name column.
# Publishing from the web is bot-mediated (queued request, gate
# default OFF) -- see the POST handler below the GET.
def _role_menu_payload(guild_id: str, menus) -> dict:
    items = []
    for menu in menus or []:
        if not isinstance(menu, dict):
            continue
        mode = str(menu.get("menu_mode") or menu.get("mode") or "select")
        items.append({
            "menu_id": str(menu["menu_id"]) if menu.get("menu_id") is not None else None,
            # role_menus stores no name column; surfaced as null rather
            # than inventing one. Panels are identified by menu_id.
            "name": str(menu["name"]) if menu.get("name") is not None else None,
            "mode": mode,
            "menu_mode": mode,
            "role_ids": [str(r) for r in menu.get("role_ids") or []],
            "message_id": str(menu["message_id"]) if menu.get("message_id") is not None else None,
            "channel_id": str(menu["channel_id"]) if menu.get("channel_id") is not None else None,
            "guild_id": str(menu.get("guild_id") or guild_id),
        })
    return {"guild_id": str(guild_id), "menus": items,
            "web_publish_enabled": _role_menu_web_publish_enabled()}


@app.get("/api/settings/role-menus/{guild_id}")
async def get_role_menus(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    menus = await shared_db.list_role_menus(str(guild_id))
    return _role_menu_payload(guild_id, menus)


# Bot-mediated web publish (FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED, default
# OFF, read via the shared core.utils helper so both processes use the
# same gate). The API never posts a Discord message itself: it writes
# {guild_id, channel_id, role_ids, mode, action: "publish",
# requested_by, requested_at} as one immutable file
# Data/role_menu_requests/req-<ts_ms>-<rand>.json (same-dir temp write
# + os.replace, like the giveaway queue) and the RoleMenus cog's
# 10-second drain loop re-validates role eligibility there and calls
# publish_role_menu. The bot is the ultimate validator (unknown
# guild/channel, cross-guild channel and ineligible roles are dropped
# at drain time), so the API only validates shape/bounds.
_ROLE_MENU_PUBLISH_MODES = ("select", "buttons")
_ROLE_MENU_PUBLISH_MAX_ROLES = 25
_ROLE_MENU_BUTTONS_MAX_ROLES = 5


class RoleMenuPublishRequest(BaseModel):
    channel_id: Union[str, int]
    role_ids: List[Union[str, int]]
    mode: Optional[str] = "select"


def _role_menu_web_publish_enabled() -> bool:
    from core.utils import role_menu_web_publish_enabled

    return role_menu_web_publish_enabled()


def _role_menu_requests_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "Data" / "role_menu_requests"


def _append_role_menu_request(record: dict) -> dict:
    """Queue one web role-menu publish as its own immutable file.

    Unique name (ms timestamp + random suffix) plus a same-dir temp
    write + os.replace, so concurrent API appends never collide and
    the bot either sees the whole record or nothing (same pattern as
    _append_giveaway_request).
    """
    directory = _role_menu_requests_dir()
    directory.mkdir(parents=True, exist_ok=True)
    name = f"req-{int(time.time() * 1000):013d}-{uuid.uuid4().hex[:12]}.json"
    final_path = directory / name
    tmp_path = directory / f".tmp-{os.getpid()}-{uuid.uuid4().hex}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=4, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, final_path)
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
    return record


def _role_menu_snowflake_or_none(value):
    """Snowflake-ish id check: digits only, positive, at most 20 chars."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        text = str(value)
    elif isinstance(value, str):
        text = value.strip()
    else:
        return None
    if not text.isdigit() or len(text) > 20 or int(text) <= 0:
        return None
    return text


@app.post("/api/settings/role-menus/{guild_id}/publish")
async def publish_role_menu_request(guild_id: str, req: RoleMenuPublishRequest,
                                    payload: dict = Depends(verify_write_access)):
    if not _role_menu_web_publish_enabled():
        raise HTTPException(status_code=503, detail="feature_disabled")

    channel_id = _role_menu_snowflake_or_none(req.channel_id)
    if channel_id is None:
        raise HTTPException(status_code=400, detail="invalid_channel_id")

    mode = str(req.mode or "").strip().lower()
    if mode not in _ROLE_MENU_PUBLISH_MODES:
        raise HTTPException(status_code=400, detail="invalid_mode")

    raw_role_ids = req.role_ids if isinstance(req.role_ids, list) else None
    if raw_role_ids is None or not (1 <= len(raw_role_ids) <= _ROLE_MENU_PUBLISH_MAX_ROLES):
        raise HTTPException(status_code=400, detail="invalid_role_ids")
    role_ids = []
    seen_role_ids = set()
    for raw in raw_role_ids:
        role_id = _role_menu_snowflake_or_none(raw)
        # role_id == guild_id would be the @everyone default role.
        if role_id is None or role_id == str(guild_id) or role_id in seen_role_ids:
            raise HTTPException(status_code=400, detail="invalid_role_ids")
        seen_role_ids.add(role_id)
        role_ids.append(role_id)
    if mode == "buttons" and len(role_ids) > _ROLE_MENU_BUTTONS_MAX_ROLES:
        raise HTTPException(status_code=400, detail="invalid_role_ids")

    record = {
        "guild_id": str(guild_id),
        "channel_id": channel_id,
        "role_ids": role_ids,
        "mode": mode,
        "action": "publish",
        "requested_by": str(payload.get("user_id") or ""),
        "requested_at": time.time(),
    }
    _append_role_menu_request(record)
    return {
        "guild_id": str(guild_id),
        "channel_id": channel_id,
        "role_ids": role_ids,
        "mode": mode,
        "action": "publish",
        "status": "publish_requested",
    }


class RoleMenuEditRequest(BaseModel):
    menu_id: Union[str, int]
    role_ids: List[Union[str, int]]
    mode: Optional[str] = "select"


@app.post("/api/settings/role-menus/{guild_id}/edit")
async def edit_role_menu_request(guild_id: str, req: RoleMenuEditRequest,
                                 payload: dict = Depends(verify_write_access)):
    """Queue an in-place edit of an existing panel (bot-mediated).

    Same gate/write-access/queue as publish. Roles and mode are
    editable; the channel is NOT carried in the request — the bot
    resolves channel/message from the stored menu row (moving a panel
    means delete + republish). The queue record is
    {guild_id, menu_id, role_ids, mode, action: "edit",
    requested_by, requested_at}; the bot drain resolves the menu by
    menu_id+guild, edits the message, then updates the DB row.
    """
    if not _role_menu_web_publish_enabled():
        raise HTTPException(status_code=503, detail="feature_disabled")

    menu_id = str(req.menu_id or "").strip()
    if not menu_id or len(menu_id) > 64 or not re.fullmatch(r"[A-Za-z0-9_-]+", menu_id):
        raise HTTPException(status_code=400, detail="invalid_menu_id")

    mode = str(req.mode or "").strip().lower()
    if mode not in _ROLE_MENU_PUBLISH_MODES:
        raise HTTPException(status_code=400, detail="invalid_mode")

    raw_role_ids = req.role_ids if isinstance(req.role_ids, list) else None
    if raw_role_ids is None or not (1 <= len(raw_role_ids) <= _ROLE_MENU_PUBLISH_MAX_ROLES):
        raise HTTPException(status_code=400, detail="invalid_role_ids")
    role_ids = []
    seen_role_ids = set()
    for raw in raw_role_ids:
        role_id = _role_menu_snowflake_or_none(raw)
        # role_id == guild_id would be the @everyone default role.
        if role_id is None or role_id == str(guild_id) or role_id in seen_role_ids:
            raise HTTPException(status_code=400, detail="invalid_role_ids")
        seen_role_ids.add(role_id)
        role_ids.append(role_id)
    if mode == "buttons" and len(role_ids) > _ROLE_MENU_BUTTONS_MAX_ROLES:
        raise HTTPException(status_code=400, detail="invalid_role_ids")

    record = {
        "guild_id": str(guild_id),
        "menu_id": menu_id,
        "role_ids": role_ids,
        "mode": mode,
        "action": "edit",
        "requested_by": str(payload.get("user_id") or ""),
        "requested_at": time.time(),
    }
    _append_role_menu_request(record)
    return {
        "guild_id": str(guild_id),
        "menu_id": menu_id,
        "role_ids": role_ids,
        "mode": mode,
        "action": "edit",
        "status": "edit_requested",
    }


# AutoMod (Discord: f.automod toggles/thresholds/punishment/exempt/ladder/
# whitelist + f.setup AutoMod log channel / whitelist role). There is no
# DB storage: the cog and the setup panel keep guild settings in
# Data/automod.json (Commands/automod.py _load/json_save(DB_FILE, ...);
# Commands/administration/setup.py AutoModSetupView). This endpoint uses
# the same file and the same core.automod_rules validators/clamps the
# Discord setters use -- no new schema and no invented fields. PUT is a
# partial update: only the supplied sections are written, every other
# stored section (notably the bot-owned ladder_counts, which the listener
# rewrites on every violation) is loaded and written back untouched.
AUTOMOD_DB_FILE = Path("Data/automod.json")
_AUTOMOD_SECTIONS = (
    "antilink", "antispam", "antiprofanity", "antizalgo", "antimention",
    "anticaps", "antiduplicate", "whitelist", "log_channels",
    "ignored_roles", "punishments", "ladders", "ladder_counts",
)
_AUTOMOD_DEPTH_RULES = ("antimention", "anticaps", "antiduplicate")


class AutoModRuleUpdate(BaseModel):
    enabled: Optional[bool] = None
    threshold: Optional[int] = None
    window: Optional[int] = None
    timeout_minutes: Optional[int] = None


class AutoModPunishmentUpdate(BaseModel):
    action: Optional[str] = None
    timeout_minutes: Optional[int] = None
    exempt_channels: Optional[List[str]] = None
    exempt_roles: Optional[List[str]] = None


class AutoModLadderStep(BaseModel):
    count: int
    action: str
    timeout_minutes: Optional[int] = 0


class AutoModSettingsUpdate(BaseModel):
    rules: Optional[Dict[str, AutoModRuleUpdate]] = None
    punishments: Optional[Dict[str, AutoModPunishmentUpdate]] = None
    ladders: Optional[Dict[str, List[AutoModLadderStep]]] = None
    whitelist: Optional[List[str]] = None
    log_channel_id: Optional[str] = None
    ignored_role_id: Optional[str] = None


def _automod_load() -> dict:
    from core.utils import json_load

    data = json_load(AUTOMOD_DB_FILE)
    for key in _AUTOMOD_SECTIONS:
        if not isinstance(data.get(key), dict):
            data[key] = {}
    return data


def _automod_bool_enabled(raw) -> bool:
    if isinstance(raw, dict):
        return bool(raw.get("enabled", True))
    return bool(raw)


def _automod_legacy_timeout(data: dict, gid: str, key: str) -> int:
    """Legacy (pre-punishment-section) timeout for one filter.

    Mirrors ``Commands/automod.py`` ``_punishment_for`` callers: antispam
    hard-codes 10 minutes, the GAP-B2 depth rules carry their own
    rule-level ``timeout_minutes``, every other filter had none.
    """
    from core.automod_rules import validate_rule_config

    if key == "antispam":
        return 10
    if key in _AUTOMOD_DEPTH_RULES:
        return int(validate_rule_config(data[key].get(gid), key)["timeout_minutes"])
    return 0


def _automod_effective_punishment(data: dict, gid: str, key: str) -> dict:
    """Punishment actually in force for one filter.

    A stored ``punishments`` entry wins; with none stored, the legacy
    timeout (when non-zero) becomes a timeout action, everything else
    stays a plain delete -- exactly the cog's ``_punishment_for``.
    """
    from core.automod_rules import validate_punishment_config

    stored = data["punishments"].get(gid, {})
    raw = stored.get(key) if isinstance(stored, dict) else None
    cfg = validate_punishment_config(raw)
    if raw is None:
        legacy = _automod_legacy_timeout(data, gid, key)
        if legacy:
            cfg["action"] = "timeout"
            cfg["timeout_minutes"] = legacy
            cfg = validate_punishment_config(cfg)
    return cfg


def _automod_payload(guild_id: str, data: dict) -> dict:
    from core.automod_rules import RULE_KEYS, validate_ladder, validate_rule_config

    gid = str(guild_id)
    rules = {}
    for key in RULE_KEYS:
        raw = data[key].get(gid)
        if key in _AUTOMOD_DEPTH_RULES:
            rules[key] = validate_rule_config(raw, key)
        else:
            rules[key] = {"enabled": _automod_bool_enabled(raw)}
    punishments = {}
    punishment_stored = {}
    ladders = {}
    for key in RULE_KEYS:
        stored = data["punishments"].get(gid, {})
        raw = stored.get(key) if isinstance(stored, dict) else None
        # Report the punishment actually in force (legacy-derived when
        # nothing is stored), not the bare stored default: otherwise the
        # dashboard shows "delete" for a filter that really times out.
        punishments[key] = _automod_effective_punishment(data, gid, key)
        punishment_stored[key] = raw is not None
        stored_ladders = data["ladders"].get(gid, {})
        ladders[key] = validate_ladder(
            stored_ladders.get(key) if isinstance(stored_ladders, dict) else None)
    whitelist = [str(d) for d in (data["whitelist"].get(gid, []) or [])]
    log_channel_id = data["log_channels"].get(gid)
    ignored_role_id = data["ignored_roles"].get(gid)
    return {
        "guild_id": gid,
        "rules": rules,
        "punishments": punishments,
        "punishment_stored": punishment_stored,
        "ladders": ladders,
        "whitelist": whitelist,
        "log_channel_id": str(log_channel_id) if log_channel_id else None,
        "ignored_role_id": str(ignored_role_id) if ignored_role_id else None,
    }


def _automod_id_list(values, field: str) -> list:
    out = []
    for value in values or []:
        text = str(value).strip()
        mention = re.fullmatch(r"<#[0-9]+>|<@&[0-9]+>", text)
        if mention:
            text = re.sub(r"[^0-9]", "", text)
        if not text.isdigit():
            raise HTTPException(status_code=400, detail=f"Invalid {field} entry (snowflake ids only).")
        out.append(text)
    return out


def _automod_whitelist(values) -> list:
    """Stored whitelist shape via the shared core normalizer.

    Same ``core.automod_rules`` normalizer the Discord slash/panel
    paths use, so both surfaces store identical entries; the first
    invalid value 400s with its original spelling in the detail.
    """
    from core.automod_rules import normalize_whitelist_domain

    out = []
    for value in values or []:
        text = normalize_whitelist_domain(value)
        if text is None:
            raise HTTPException(status_code=400, detail=f"Invalid whitelist domain: {value}")
        if text not in out:
            out.append(text)
    return out


@app.get("/api/settings/automod/{guild_id}")
async def get_automod_settings(guild_id: str, _: dict = Depends(verify_guild_access)):
    return _automod_payload(guild_id, _automod_load())


@app.put("/api/settings/automod/{guild_id}")
async def update_automod_settings(guild_id: str, req: AutoModSettingsUpdate, _: dict = Depends(verify_write_access)):
    from core.automod_rules import RULE_KEYS, normalize_action, validate_ladder, validate_punishment_config, validate_rule_config
    from core.utils import json_save

    gid = str(guild_id)
    data = _automod_load()
    # Dirty-detection snapshot, taken BEFORE any section of this request
    # is applied (rules included): a punishment submission that merely
    # echoes the punishment already in force -- stored, or legacy-derived
    # when nothing is stored -- must not materialize a stored entry.
    # Materializing delete/0 for antispam would silently kill its legacy
    # 10-minute timeout, and once stored, the entry shadows every legacy
    # source. Only a candidate that differs from this snapshot is written.
    effective_punishments = {
        key: _automod_effective_punishment(data, gid, key) for key in RULE_KEYS
    }
    if req.rules:
        for key, upd in req.rules.items():
            if key not in RULE_KEYS:
                raise HTTPException(status_code=400, detail=f"Unknown automod filter: {key}")
            if key in _AUTOMOD_DEPTH_RULES:
                cfg = validate_rule_config(data[key].get(gid), key)
                if upd.enabled is not None:
                    cfg["enabled"] = bool(upd.enabled)
                if upd.threshold is not None:
                    cfg["threshold"] = upd.threshold
                if upd.window is not None:
                    # Anticaps has no window: the engine checks a
                    # stateless per-message caps ratio and never reads
                    # cfg["window"] (kept only for stored-shape compat).
                    # Reject *changing* it with a clear error instead
                    # of silently storing a value nothing consumes;
                    # echoing the current value (what the dashboard
                    # does on every save) stays accepted.
                    if key == "anticaps" and upd.window != cfg["window"]:
                        raise HTTPException(status_code=400, detail="Filter anticaps has no window setting; caps are checked per message.")
                    cfg["window"] = upd.window
                if upd.timeout_minutes is not None:
                    cfg["timeout_minutes"] = upd.timeout_minutes
                data[key][gid] = validate_rule_config(cfg, key)
            else:
                if upd.threshold is not None or upd.window is not None or upd.timeout_minutes is not None:
                    raise HTTPException(status_code=400, detail=f"Filter {key} has no threshold/window/timeout setting.")
                if upd.enabled is not None:
                    data[key][gid] = bool(upd.enabled)
    if req.punishments:
        for key, upd in req.punishments.items():
            if key not in RULE_KEYS:
                raise HTTPException(status_code=400, detail=f"Unknown automod filter: {key}")
            base = effective_punishments[key]
            cfg = {
                "action": base["action"],
                "timeout_minutes": base["timeout_minutes"],
                "exempt_channels": list(base["exempt_channels"]),
                "exempt_roles": list(base["exempt_roles"]),
            }
            if upd.action is not None:
                canonical = normalize_action(upd.action)
                if canonical is None:
                    raise HTTPException(status_code=400, detail=f"Invalid punishment action for {key}.")
                cfg["action"] = canonical
            if upd.timeout_minutes is not None:
                cfg["timeout_minutes"] = upd.timeout_minutes
            if upd.exempt_channels is not None:
                cfg["exempt_channels"] = _automod_id_list(upd.exempt_channels, "exempt_channels")
            if upd.exempt_roles is not None:
                cfg["exempt_roles"] = _automod_id_list(upd.exempt_roles, "exempt_roles")
            candidate = validate_punishment_config(cfg)
            # Skip untouched sections entirely: writing the validated
            # candidate would materialize a punishment the user never
            # changed (see snapshot comment above). Validation above
            # still runs, so invalid submissions 400 exactly as before.
            if candidate != base:
                data["punishments"].setdefault(gid, {})[key] = candidate
    if req.ladders:
        for key, steps in req.ladders.items():
            if key not in RULE_KEYS:
                raise HTTPException(status_code=400, detail=f"Unknown automod filter: {key}")
            cleaned = []
            for step in steps or []:
                if normalize_action(step.action) is None:
                    raise HTTPException(status_code=400, detail=f"Invalid ladder action for {key}.")
                cleaned.append({
                    "count": step.count,
                    "action": normalize_action(step.action),
                    "timeout_minutes": step.timeout_minutes or 0,
                })
            data["ladders"].setdefault(gid, {})[key] = validate_ladder(cleaned)
    if req.whitelist is not None:
        data["whitelist"][gid] = _automod_whitelist(req.whitelist)
    if "log_channel_id" in req.model_fields_set:
        channel_id = _valid_channel_or_none(guild_id, req.log_channel_id, "log_channel_id")
        if channel_id is None:
            data["log_channels"].pop(gid, None)
        else:
            data["log_channels"][gid] = channel_id
    if "ignored_role_id" in req.model_fields_set:
        role_id = _valid_role_or_none(req.ignored_role_id, "ignored_role_id")
        if role_id is None:
            data["ignored_roles"].pop(gid, None)
        else:
            data["ignored_roles"][gid] = role_id
    json_save(AUTOMOD_DB_FILE, data)
    return _automod_payload(gid, _automod_load())
# Active giveaways (Discord: `/giveaway list`, Commands/giveaways.py).
# Storage is the bot's Data/giveaways.json ("active" entries the cog's
# 10-second loop ends) -- the same file setup._giveaway_status reads.
# The GET below is read-only. Ending/cancelling a giveaway needs the
# bot (fetch the announcement, read reactions, draw, pay coin/XP
# prizes, edit the embed in _end_giveaway), and mutating
# giveaways.json from the API process would race the bot loop's
# whole-file load/save -- so the gated POST cancel only writes one
# immutable per-request file under Data/giveaway_requests/ and the
# bot's loop drains (reads + unlinks) those files through the
# existing _end_giveaway path. No new schema.
def _giveaways_data_file() -> Path:
    # The API runs with cwd=web/api (ecosystem.config.js) while the bot
    # runs from the repo root, so anchor to this file, not the cwd.
    return Path(__file__).resolve().parents[2] / "Data" / "giveaways.json"


def _load_giveaways_data() -> dict:
    from core.utils import json_load

    data = json_load(_giveaways_data_file())
    if not isinstance(data, dict):
        return {}
    return data


# History is opt-in (?include_history=true, default false) so the
# original response shape stays byte-compatible for existing clients.
_GIVEAWAY_HISTORY_LIMIT = 20
_GIVEAWAY_WINNER_IDS_CAP = 20


def _float_or_none(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalized_giveaway(gw: dict) -> dict:
    """Shared active/history normalization (legacy records included)."""
    try:
        winners_count = int(gw.get("winners_count") or 1)
    except (TypeError, ValueError):
        winners_count = 1
    prize_type = str(gw.get("prize_type") or "text").lower()
    if prize_type not in ("text", "coins", "xp"):
        prize_type = "text"
    try:
        prize_amount = int(gw.get("prize_amount") or 0)
    except (TypeError, ValueError):
        prize_amount = 0
    if prize_type == "text":
        prize_amount = 0
    return {
        "message_id": str(gw["message_id"]),
        "channel_id": str(gw["channel_id"]) if gw.get("channel_id") else None,
        "prize": str(gw.get("prize") or ""),
        "prize_type": prize_type,
        "prize_amount": max(0, prize_amount),
        "winners_count": max(1, winners_count),
        "end_time": _float_or_none(gw.get("end_time")),
        "created_at": _float_or_none(gw.get("created_at")),
    }


def _giveaway_winner_ids(gw: dict) -> list:
    """Winner ids recorded on a history entry, capped and deduped.

    The cog stores the draw (plus any rerolls) in ``winners`` and paid
    coin/XP winners in ``paid_winners``; mirror past_winner_ids() in
    Commands/giveaways.py (union, draw order first) so an entry whose
    ``winners`` was never written still surfaces its paid winners.
    """
    seen = set()
    winner_ids = []
    for key in ("winners", "paid_winners"):
        raw = gw.get(key)
        if not isinstance(raw, (list, tuple)):
            continue
        for uid in raw:
            if uid is None:
                continue
            text = str(uid)
            if text in seen:
                continue
            seen.add(text)
            winner_ids.append(text)
            if len(winner_ids) >= _GIVEAWAY_WINNER_IDS_CAP:
                return winner_ids
    return winner_ids


def _normalized_history_entry(gw: dict) -> dict:
    entry = _normalized_giveaway(gw)
    ended_at = None
    for key in ("ended_at", "ended_time", "end_time"):
        ended_at = _float_or_none(gw.get(key))
        if ended_at is not None:
            break
    winner_ids = _giveaway_winner_ids(gw)
    entry["ended_at"] = ended_at
    entry["winner_ids"] = winner_ids
    # ``winners`` mirrors the capped id list (the stored field name);
    # exposed alongside winner_ids so either consumer shape works.
    entry["winners"] = winner_ids
    return entry


def _giveaways_payload(guild_id: str, data: dict, include_history: bool = False) -> dict:
    active = []
    for gw in data.get("active") or []:
        if not isinstance(gw, dict):
            continue
        if str(gw.get("guild_id")) != str(guild_id) or gw.get("message_id") is None:
            continue
        active.append(_normalized_giveaway(gw))
    active.sort(key=lambda g: (g["end_time"] is None, g["end_time"] or 0))
    payload = {"guild_id": str(guild_id), "active": active,
               "web_start_enabled": _giveaway_web_start_enabled()}
    if include_history:
        history = []
        for gw in data.get("history") or []:
            if not isinstance(gw, dict):
                continue
            if str(gw.get("guild_id")) != str(guild_id) or gw.get("message_id") is None:
                continue
            history.append(_normalized_history_entry(gw))
        # Latest first (most recently ended); undated entries last.
        history.sort(key=lambda g: (g["ended_at"] is None, -(g["ended_at"] or 0)))
        payload["history"] = history[:_GIVEAWAY_HISTORY_LIMIT]
    return payload


@app.get("/api/settings/giveaways/{guild_id}")
async def get_active_giveaways(guild_id: str, include_history: bool = False,
                               _: dict = Depends(verify_guild_access)):
    return _giveaways_payload(guild_id, _load_giveaways_data(),
                              include_history=include_history)


# Active polls (Discord: `/poll list`, Commands/polls.py).
# Storage is the bot's Data/polls.json ("active" entries the cog's
# 10-second loop finalizes on expiry) -- the same file the cog's
# poll list reads. File-based like giveaways, so mirror that read
# path: anchored file, guild filter, legacy normalization. Read-only:
# creating/voting/ending a poll needs the bot (post message, count
# button votes, edit embed + announce in _finalize_poll), and
# mutating polls.json from the API would race the bot loop, so there
# is deliberately no write route and no gate needed for the read.
def _polls_data_file() -> Path:
    # The API runs with cwd=web/api while the bot runs from the repo
    # root, so anchor to this file, not the cwd (like _giveaways_data_file).
    return Path(__file__).resolve().parents[2] / "Data" / "polls.json"


def _load_polls_data() -> dict:
    from core.utils import json_load

    data = json_load(_polls_data_file())
    if not isinstance(data, dict):
        return {}
    return data


def _normalized_poll(record: dict) -> dict:
    """Shared active-record normalization (legacy records included).

    Voter ids are never exposed: only the per-option counts the cog's
    compute_counts would produce (out-of-range votes ignored) and
    their total surface here.
    """
    raw_options = record.get("options")
    if isinstance(raw_options, (list, tuple)):
        options = [str(o) for o in raw_options]
    elif raw_options is None:
        options = []
    else:
        options = [str(raw_options)]
    votes = record.get("votes")
    counts = [0] * len(options)
    if isinstance(votes, dict):
        for value in votes.values():
            if isinstance(value, int) and not isinstance(value, bool) \
                    and 0 <= value < len(counts):
                counts[value] += 1
    return {
        "message_id": str(record["message_id"]),
        "channel_id": str(record["channel_id"]) if record.get("channel_id") else None,
        "question": str(record.get("question") or ""),
        "options": options,
        "vote_counts": counts,
        "total_votes": sum(counts),
        "end_time": _float_or_none(record.get("end_time")),
        "created_at": _float_or_none(record.get("created_at")),
    }


def _is_poll_live(record: dict, now: float) -> bool:
    """Mirror Commands/polls.py is_poll_live (poll list's read filter)."""
    if record.get("status", "active") != "active":
        return False
    end_time = _float_or_none(record.get("end_time"))
    return not (end_time is not None and now >= end_time)


def _polls_payload(guild_id: str, data: dict, now: float | None = None) -> dict:
    import time

    if now is None:
        now = time.time()
    active = []
    for record in data.get("active") or []:
        if not isinstance(record, dict):
            continue
        if str(record.get("guild_id")) != str(guild_id) or record.get("message_id") is None:
            continue
        if not _is_poll_live(record, now):
            continue
        active.append(_normalized_poll(record))
    active.sort(key=lambda p: (p["end_time"] is None, p["end_time"] or 0))
    return {"guild_id": str(guild_id), "active": active}


@app.get("/api/settings/polls/{guild_id}")
async def get_active_polls(guild_id: str,
                           _: dict = Depends(verify_guild_access)):
    return _polls_payload(guild_id, _load_polls_data())

class PollEndRequest(BaseModel):
    message_id: Union[str, int]


def _poll_web_end_enabled() -> bool:
    from core.utils import poll_web_end_enabled

    return poll_web_end_enabled()


def _poll_requests_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "Data" / "poll_requests"


def _queue_poll_end_request(record: dict) -> Path:
    req_dir = _poll_requests_dir()
    req_dir.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    tmp_path = req_dir / f".tmp-{token}"
    final_path = req_dir / f"req-{token}.json"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False)
        fh.flush()
    os.replace(tmp_path, final_path)
    return final_path


@app.post("/api/settings/polls/{guild_id}/end")
async def end_poll(guild_id: str, req: PollEndRequest,
                   payload: dict = Depends(verify_write_access)):
    if not _poll_web_end_enabled():
        raise HTTPException(status_code=503, detail="feature_disabled")
    message_id = str(req.message_id).strip()
    if not message_id.isdigit() or int(message_id) <= 0:
        raise HTTPException(status_code=400, detail="invalid_message_id")
    record = {
        "guild_id": str(guild_id),
        "message_id": message_id,
        "action": "end",
        "requested_by": str(payload.get("user_id") or ""),
        "requested_at": time.time(),
    }
    _queue_poll_end_request(record)
    return {
        "guild_id": str(guild_id),
        "message_id": message_id,
        "action": "end",
        "status": "end_requested",
    }



# Bot-mediated web cancel (FLOW_GIVEAWAY_WEB_CANCEL_ENABLED, default
# OFF, read via the shared core.utils helper so both processes use
# the same gate). The API never ends a giveaway itself: it writes
# {"guild_id", "message_id", "action": "cancel", "requested_by",
# "requested_at"} as one immutable file
# Data/giveaway_requests/req-<ts_ms>-<rand>.json and the bot cog's
# check_active_giveaways tick drains it through _end_giveaway.
# Per-request files replace the old whole-file
# Data/giveaway_requests.json queue: json_save is a plain in-place
# open("w") (no temp+rename) and whole-file load->modify->save in
# two processes loses appends that land between the other writer's
# load and save (proven deterministically in
# tests/test_giveaway_web_cancel_queue_race.py). A unique filename
# per request plus a same-dir temp write + os.replace needs no
# cross-process lock at all; the bot unlinks only the exact files
# it read, so an append during its drain is never removed.


class GiveawayCancelRequest(BaseModel):
    message_id: Union[str, int]


def _giveaway_web_cancel_enabled() -> bool:
    from core.utils import giveaway_web_cancel_enabled

    return giveaway_web_cancel_enabled()

def _giveaway_web_start_enabled() -> bool:
    from core.utils import giveaway_web_start_enabled

    return giveaway_web_start_enabled()

def _giveaway_web_reroll_enabled() -> bool:
    from core.utils import giveaway_web_reroll_enabled

    return giveaway_web_reroll_enabled()


def _giveaway_requests_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "Data" / "giveaway_requests"


def _append_giveaway_request(record: dict) -> dict:
    """Queue one web giveaway request as its own immutable file.

    Unique name (ms timestamp + random suffix) so concurrent API
    appends -- in this or any other process -- never collide or
    overwrite each other. The payload is written to a unique temp
    file in the same directory and os.replace()d into place, so
    the bot either sees the whole record or nothing (same-dir
    rename is atomic); json_save's in-place open("w") would expose
    a torn file to a concurrent reader.
    """
    directory = _giveaway_requests_dir()
    directory.mkdir(parents=True, exist_ok=True)
    name = f"req-{int(time.time() * 1000):013d}-{uuid.uuid4().hex[:12]}.json"
    final_path = directory / name
    tmp_path = directory / f".tmp-{os.getpid()}-{uuid.uuid4().hex}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=4, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, final_path)
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
    return record


def _append_giveaway_cancel_request(record: dict) -> dict:
    return _append_giveaway_request(record)


def _append_giveaway_reroll_request(record: dict) -> dict:
    return _append_giveaway_request(record)


@app.post("/api/settings/giveaways/{guild_id}/cancel")
async def cancel_giveaway(guild_id: str, req: GiveawayCancelRequest,
                          payload: dict = Depends(verify_write_access)):
    if not _giveaway_web_cancel_enabled():
        raise HTTPException(status_code=503, detail="feature_disabled")
    message_id = str(req.message_id).strip()
    if not message_id.isdigit() or int(message_id) <= 0:
        raise HTTPException(status_code=400, detail="invalid_message_id")
    record = {
        "guild_id": str(guild_id),
        "message_id": message_id,
        "action": "cancel",
        "requested_by": str(payload.get("user_id") or ""),
        "requested_at": time.time(),
    }
    _append_giveaway_cancel_request(record)
    return {
        "guild_id": str(guild_id),
        "message_id": message_id,
        "action": "cancel",
        "status": "cancel_requested",
    }


# Bot-mediated web reroll (FLOW_GIVEAWAY_WEB_REROLL_ENABLED, default
# OFF, same shared gate helper). A reroll operates on an ENDED
# giveaway: the API only queues {"guild_id", "message_id",
# "action": "reroll", ...} as a per-request file and the bot cog's
# tick drains it against the matching HISTORY record (fetching the
# announcement + reactions, drawing from the past-winner-excluding
# pool, paying a coin/XP prize once) -- the API never touches
# giveaways.json itself.

class GiveawayRerollRequest(BaseModel):
    message_id: Union[str, int]


@app.post("/api/settings/giveaways/{guild_id}/reroll")
async def reroll_giveaway(guild_id: str, req: GiveawayRerollRequest,
                          payload: dict = Depends(verify_write_access)):
    if not _giveaway_web_reroll_enabled():
        raise HTTPException(status_code=503, detail="feature_disabled")
    message_id = str(req.message_id).strip()
    if not message_id.isdigit() or int(message_id) <= 0:
        raise HTTPException(status_code=400, detail="invalid_message_id")
    record = {
        "guild_id": str(guild_id),
        "message_id": message_id,
        "action": "reroll",
        "requested_by": str(payload.get("user_id") or ""),
        "requested_at": time.time(),
    }
    _append_giveaway_reroll_request(record)
    return {
        "guild_id": str(guild_id),
        "message_id": message_id,
        "action": "reroll",
        "status": "reroll_requested",
    }


# Bot-mediated web start bounds, mirroring the Discord paths (panel modal
# prize max_length=100, slash winners_count Range[1, 20]) plus a one-week
# cap for the web duration in minutes. The bot re-validates all of these
# when draining, so a hand-edited queue entry cannot bypass them.
_GIVEAWAY_START_PRIZE_MAX_LEN = 100
_GIVEAWAY_START_WINNERS_RANGE = (1, 20)
_GIVEAWAY_START_DURATION_MINUTES_RANGE = (1, 10080)


class GiveawayStartRequest(BaseModel):
    channel_id: Union[str, int]
    prize: str
    winners_count: Optional[Union[int, str]] = None
    winners: Optional[Union[int, str]] = None
    duration_minutes: Union[int, str]


def _giveaway_start_int_or_none(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


async def _giveaway_known_channel_ids(guild_id: str):
    """Channel ids the API knows for this guild, or None when unknown.

    Best-effort ("where feasible"): reads the same channel_cache rows
    behind GET /api/channels/{guild_id}. An empty/unreadable cache
    returns None and the request is allowed through -- the bot stays
    the ultimate validator (it drops starts whose guild/channel it
    cannot resolve) rather than the web rejecting a real channel just
    because the cache has not been populated yet.
    """
    try:
        conn = await get_db_connection()
    except Exception:
        return None
    if conn is None:
        return None
    try:
        c = conn.cursor()
        await c.execute(
            "SELECT channel_id FROM channel_cache WHERE guild_id = ?",
            (str(guild_id),),
        )
        rows = await c.fetchall()
        ids = set()
        for row in rows or []:
            try:
                value = row["channel_id"]
            except Exception:
                try:
                    value = row[0]
                except Exception:
                    continue
            if value is not None:
                ids.add(str(value))
        return ids or None
    except Exception:
        logger.exception(
            "giveaway start: channel_cache lookup failed guild_id=%s", guild_id)
        return None
    finally:
        try:
            await conn.close()
        except Exception:
            pass


@app.post("/api/settings/giveaways/{guild_id}/start")
async def start_giveaway(guild_id: str, req: GiveawayStartRequest,
                         payload: dict = Depends(verify_write_access)):
    if not _giveaway_web_start_enabled():
        raise HTTPException(status_code=503, detail="feature_disabled")

    channel_id = str(req.channel_id).strip()
    if not channel_id.isdigit() or int(channel_id) <= 0:
        raise HTTPException(status_code=400, detail="invalid_channel_id")

    prize = str(req.prize or "").strip()
    if not (1 <= len(prize) <= _GIVEAWAY_START_PRIZE_MAX_LEN):
        raise HTTPException(status_code=400, detail="invalid_prize")

    raw_winners = (
        req.winners_count if req.winners_count is not None else req.winners)
    if raw_winners is None:
        winners_count = 1
    else:
        winners_count = _giveaway_start_int_or_none(raw_winners)
        if winners_count is None:
            raise HTTPException(status_code=400, detail="invalid_winners")
        if (
            req.winners_count is not None and req.winners is not None
            and _giveaway_start_int_or_none(req.winners) not in (None, winners_count)
        ):
            raise HTTPException(status_code=400, detail="invalid_winners")
    lo, hi = _GIVEAWAY_START_WINNERS_RANGE
    if not (lo <= winners_count <= hi):
        raise HTTPException(status_code=400, detail="invalid_winners")

    duration_minutes = _giveaway_start_int_or_none(req.duration_minutes)
    lo, hi = _GIVEAWAY_START_DURATION_MINUTES_RANGE
    if duration_minutes is None or not (lo <= duration_minutes <= hi):
        raise HTTPException(status_code=400, detail="invalid_duration")

    known_channels = await _giveaway_known_channel_ids(guild_id)
    if known_channels is not None and channel_id not in known_channels:
        raise HTTPException(status_code=400, detail="invalid_channel_id")

    record = {
        "guild_id": str(guild_id),
        "channel_id": channel_id,
        "prize": prize,
        "winners_count": winners_count,
        "duration_minutes": duration_minutes,
        "action": "start",
        "requested_by": str(payload.get("user_id") or ""),
        "requested_at": time.time(),
    }
    _append_giveaway_request(record)
    return {
        "guild_id": str(guild_id),
        "channel_id": channel_id,
        "prize": prize,
        "winners_count": winners_count,
        "duration_minutes": duration_minutes,
        "action": "start",
        "status": "start_requested",
    }
class GiveawayStartRequest(BaseModel):
    channel_id: Union[str, int]
    prize: str
    winners_count: Optional[Union[int, str]] = None
    winners: Optional[Union[int, str]] = None
    duration_minutes: Union[int, str]


def _giveaway_start_int_or_none(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


async def _giveaway_known_channel_ids(guild_id: str):
    """Channel ids the API knows for this guild, or None when unknown.

    Best-effort ("where feasible"): reads the same channel_cache rows
    behind GET /api/channels/{guild_id}. An empty/unreadable cache
    returns None and the request is allowed through -- the bot stays
    the ultimate validator (it drops starts whose guild/channel it
    cannot resolve) rather than the web rejecting a real channel just
    because the cache has not been populated yet.
    """
    try:
        conn = await get_db_connection()
    except Exception:
        return None
    if conn is None:
        return None
    try:
        c = conn.cursor()
        await c.execute(
            "SELECT channel_id FROM channel_cache WHERE guild_id = ?",
            (str(guild_id),),
        )
        rows = await c.fetchall()
        ids = set()
        for row in rows or []:
            try:
                value = row["channel_id"]
            except Exception:
                try:
                    value = row[0]
                except Exception:
                    continue
            if value is not None:
                ids.add(str(value))
        return ids or None
    except Exception:
        logger.exception(
            "giveaway start: channel_cache lookup failed guild_id=%s", guild_id)
        return None
    finally:
        try:
            await conn.close()
        except Exception:
            pass


# Leveling settings (Discord: f.setup -> Leveling, /level channel_set /
# channel_remove / xp_rate_set / ignore_add / ignore_remove /
# multiplier_add / multiplier_remove). Same three tables the Discord
# writers maintain (level_settings, level_ignores, level_multipliers
# via Database.get_level_settings/replace_level_settings), so a save
# here is visible in Discord and vice versa. No new schema. PUT is a
# full replace (like /api/level-rewards): omitted lists clear, a null
# channel clears the announcement channel, null min/max store NULL
# (the cog's 15/25 defaults). Validation mirrors Discord: xp must be
# >= 0 with max >= min; multipliers must be > 0 (Discord rejects <= 0)
# with duplicate/unknown roles rejected the same way rewards are.
class LevelMultiplierItem(BaseModel):
    role_id: str
    multiplier: float


class LevelSettingsUpdate(BaseModel):
    channel_id: Optional[str] = None
    min_xp: Optional[int] = None
    max_xp: Optional[int] = None
    ignored_channel_ids: List[str] = []
    multipliers: List[LevelMultiplierItem] = []


def _level_settings_payload(guild_id: str, settings) -> dict:
    settings = settings or {}
    multipliers = []
    for item in settings.get("multipliers") or []:
        if isinstance(item, dict):
            role_id, multiplier = item.get("role_id"), item.get("multiplier")
        else:
            role_id, multiplier = item[0], item[1]
        multipliers.append({"role_id": str(role_id), "multiplier": float(multiplier)})
    return {
        "guild_id": str(guild_id),
        "channel_id": str(settings["channel_id"]) if settings.get("channel_id") else None,
        "min_xp": int(settings["min_xp"]) if settings.get("min_xp") is not None else None,
        "max_xp": int(settings["max_xp"]) if settings.get("max_xp") is not None else None,
        "ignored_channel_ids": [str(c) for c in settings.get("ignored_channel_ids") or []],
        "multipliers": multipliers,
    }


@app.get("/api/level-settings/{guild_id}")
async def get_level_settings_endpoint(guild_id: str, _: dict = Depends(verify_guild_access)):
    await _ensure_shared_db_pool()
    settings = await shared_db.get_level_settings(str(guild_id))
    return _level_settings_payload(guild_id, settings)


@app.put("/api/level-settings/{guild_id}")
async def replace_level_settings_endpoint(guild_id: str, req: LevelSettingsUpdate, _: dict = Depends(verify_write_access)):
    # Validate everything before any write (rejected payloads never
    # reach replace_level_settings, like the rewards endpoint).
    channel_id = _valid_channel_or_none(guild_id, req.channel_id, "channel_id")
    for name, value in (("min_xp", req.min_xp), ("max_xp", req.max_xp)):
        if value is not None and (isinstance(value, bool) or type(value) is not int or value < 0):
            raise HTTPException(status_code=400, detail=f"Invalid {name} (an integer >= 0, or empty for the default).")
    # Null means the cog default (15/25); cross-check against the
    # effective range so max < min can never be stored (Discord rule).
    effective_min = req.min_xp if req.min_xp is not None else 15
    effective_max = req.max_xp if req.max_xp is not None else 25
    if effective_max < effective_min:
        raise HTTPException(status_code=400, detail="Invalid XP range (max must be >= min).")

    ignored_channel_ids = []
    seen_channels = set()
    for raw in req.ignored_channel_ids or []:
        channel = _valid_channel_or_none(guild_id, raw, "ignored_channel_ids")
        if channel is None or channel in seen_channels:
            if channel is None:
                raise HTTPException(status_code=400, detail="Invalid ignored_channel_ids (channel ids only).")
            continue
        seen_channels.add(channel)
        ignored_channel_ids.append(channel)

    multipliers = []
    seen_roles = set()
    for item in req.multipliers or []:
        role_id = str(item.role_id or "").strip()
        if not role_id.isdigit() or not (17 <= len(role_id) <= 20) or role_id == str(guild_id):
            raise HTTPException(status_code=400, detail="Invalid role (a role snowflake other than @everyone).")
        if role_id in seen_roles:
            raise HTTPException(status_code=400, detail=f"Duplicate multiplier role {role_id}.")
        seen_roles.add(role_id)
        multiplier = float(item.multiplier)
        if not (0 < multiplier < float("inf")):  # also rejects NaN/inf
            raise HTTPException(status_code=400, detail="Invalid multiplier (must be greater than 0).")
        multipliers.append((role_id, multiplier))
    if multipliers:
        live_role_ids = _fetch_guild_role_ids(str(guild_id))
        if live_role_ids is not None:
            unknown = [role_id for role_id, _ in multipliers if role_id not in live_role_ids]
            if unknown:
                raise HTTPException(status_code=400, detail="Role does not exist in this guild.")

    await _ensure_shared_db_pool()
    settings = await shared_db.replace_level_settings(
        str(guild_id), channel_id, req.min_xp, req.max_xp,
        ignored_channel_ids, multipliers,
    )
    return {"status": "success", **_level_settings_payload(guild_id, settings)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=3001)
