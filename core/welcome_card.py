"""core/welcome_card.py
---------------------
One-time-token welcome/goodbye card background upload (flow16).

Rank-background analog (see Commands/leveling.py ``_create_rank_bg_token``
and web ``POST /api/upload-banner``): a UUID bearer token, 15-minute TTL,
single-use atomic DELETE consumption, expired-token cleanup on mint and
on use. The rank store (``upload_tokens(token, user_id, expires_at)``) is
user-scoped with no guild and no purpose column, so it cannot carry a
guild-scoped welcome-card token without breaking the rank contract; this
module is the smallest parallel following the identical pattern:
``welcome_card_tokens(token_value, guild_id, minted_by_user_id,
expires_at_epoch, created_at)`` (no bare keyword-like column names).

Direction is inverted vs rank by contract: the token is minted by the
web API (``POST /api/settings/welcome/{guild_id}/card-token``, write-gated)
and consumed by the Discord command (``/setup welcome-card``) with an
image attachment. Consumption validates everything (exists, unexpired,
guild match, image caps) and burns the token atomically only on the
success path -- unlike the rank web endpoint, which deletes the token
before image validation. The task contract for this flow explicitly
requires failed image validation to leave the token reusable.

Storage seam (shared with the welcome-card rendering siblings):
``Data/welcome_cards/bg-<guild_id><ext>`` (uploaded extension preserved)
plus a same-stem JSON sidecar ``bg-<guild_id>.json`` holding
``welcome_enabled``, ``goodbye_enabled``, ``welcome_phrase`` and
``goodbye_phrase``, written via ``core.utils`` atomic JSON helpers.
"""

from __future__ import annotations

import io
import logging
import os
import time
import uuid

log = logging.getLogger(__name__)

TOKEN_TABLE = "welcome_card_tokens"
TOKEN_TTL_SECONDS = 900  # 15 mins, mirrors rank upload tokens

TOKEN_TABLE_DDL = (
    "CREATE TABLE welcome_card_tokens "
    "(token_value VARCHAR2(64) PRIMARY KEY, "
    "guild_id VARCHAR2(20) NOT NULL, "
    "minted_by_user_id VARCHAR2(20) NULL, "
    "expires_at_epoch NUMBER(20) NOT NULL, "
    "created_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)"
)

# Image caps mirror the rank web upload exactly (web/api/main.py
# upload_banner): 5MB, PNG/JPEG/WEBP/GIF magic bytes, 10 megapixels,
# at most 4000x4000 pixels.
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 10_000_000
MAX_IMAGE_DIMENSION = 4000

_ALLOWED_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")

SIDECAR_DEFAULTS = {
    "welcome_enabled": True,
    "goodbye_enabled": False,
    "welcome_phrase": "",
    "goodbye_phrase": "",
}


def _row_get(row, key, index=None):
    if row is None:
        return None
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        pass
    value = getattr(row, key, None)
    if value is not None:
        return value
    if index is not None:
        try:
            return row[index]
        except (KeyError, IndexError, TypeError):
            return None
    return None


def _valid_guild_id(guild_id) -> str:
    text = str(guild_id or "").strip()
    if not text.isdigit():
        raise ValueError(f"invalid guild_id: {guild_id!r}")
    return text


def welcome_cards_dir(base_dir=None) -> str:
    """``Data/welcome_cards`` under the repo root (parent of ``core/``)."""
    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(str(base_dir), "Data", "welcome_cards")


def card_image_filename(guild_id, ext: str) -> str:
    return f"bg-{_valid_guild_id(guild_id)}{ext}"


def card_sidecar_filename(guild_id) -> str:
    return f"bg-{_valid_guild_id(guild_id)}.json"


async def ensure_welcome_card_token_table(db) -> None:
    """Best-effort CREATE (startup ensure is the primary path; this covers
    a web process whose pool predates the table). Already-exists and any
    other error are logged and swallowed -- callers must not fail mint /
    consume just because the belt-and-braces CREATE raced startup."""
    if db is None:
        return
    try:
        await db.execute(TOKEN_TABLE_DDL)
    except Exception as e:
        msg = str(e)
        if "00955" in msg or "already exists" in msg.lower() or "already has" in msg.lower():
            pass
        else:
            log.warning("welcome_card_tokens ensure failed (continuing): %s", e)


async def create_welcome_card_token(db, guild_id, minted_by_user_id=None, *, now=None) -> tuple[str, int]:
    """Mint a one-time welcome-card upload token for ``guild_id``.

    Mirrors ``Leveling._create_rank_bg_token``: uuid4 token, now+900s
    expiry, and a pre-insert cleanup deleting expired tokens plus any
    live token minted by the same user for the same guild.
    Returns ``(token, expires_at_epoch)``.
    """
    guild_text = _valid_guild_id(guild_id)
    moment = int(time.time()) if now is None else int(now)
    token = str(uuid.uuid4())
    expires_at = moment + TOKEN_TTL_SECONDS
    await ensure_welcome_card_token_table(db)
    await db.execute(
        "DELETE FROM welcome_card_tokens "
        "WHERE expires_at_epoch < ? OR (guild_id = ? AND minted_by_user_id = ?)",
        moment, guild_text,
        str(minted_by_user_id) if minted_by_user_id is not None else None,
    )
    await db.execute(
        "INSERT INTO welcome_card_tokens "
        "(token_value, guild_id, minted_by_user_id, expires_at_epoch) VALUES (?, ?, ?, ?)",
        token, guild_text,
        str(minted_by_user_id) if minted_by_user_id is not None else None,
        expires_at,
    )
    return token, expires_at


def _sniff_image_kind(content: bytes):
    """Magic-byte kind, mirroring upload_banner's checks."""
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"RIFF") and b"WEBP" in content[:16]:
        return ".webp"
    if content.startswith(b"GIF87a") or content.startswith(b"GIF89a"):
        return ".gif"
    return None


def validate_card_image(content: bytes):
    """Rank-mirrored caps. Returns ``(status, magic_ext)`` where status is
    ``"ok"``, ``"too_large"``, ``"invalid_image"`` or ``"image_too_big"``."""
    content = content or b""
    if len(content) > MAX_IMAGE_BYTES:
        return "too_large", None
    magic_ext = _sniff_image_kind(content)
    if magic_ext is None:
        return "invalid_image", None
    try:
        from PIL import Image
    except Exception:
        # Pillow missing (rank render path also degrades without it):
        # magic + size caps still applied above.
        return "ok", magic_ext
    try:
        Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
        with Image.open(io.BytesIO(content)) as img:
            if img.width > MAX_IMAGE_DIMENSION or img.height > MAX_IMAGE_DIMENSION:
                return "image_too_big", magic_ext
            img.load()  # force full decode, like rank's convert/save path
    except Exception as e:
        if "decompression bomb" in str(e).lower():
            return "image_too_big", magic_ext
        return "invalid_image", magic_ext
    return "ok", magic_ext


def _preserved_ext(filename, magic_ext) -> str:
    if filename:
        ext = os.path.splitext(str(filename))[1].lower()
        if ext in _ALLOWED_EXTS:
            return ext
    return magic_ext or ".png"


def store_welcome_card_image(guild_id, content: bytes, filename=None, *, base_dir=None) -> tuple[str, str]:
    """Atomically write the background image + JSON sidecar.

    Image: same-dir temp file + ``os.replace`` (uploaded extension
    preserved when it is an allowed image ext, else the magic-byte ext).
    Stale ``bg-<guild>.*`` images with other extensions are removed so
    readers globbing the stem never see two backgrounds. Sidecar:
    existing keys preserved; missing keys defaulted (``welcome_enabled``
    defaults True on first upload).
    """
    from core.utils import json_load, json_save

    guild_text = _valid_guild_id(guild_id)
    _status, magic_ext = validate_card_image(content)
    ext = _preserved_ext(filename, magic_ext)
    directory = welcome_cards_dir(base_dir)
    os.makedirs(directory, exist_ok=True)
    image_path = os.path.join(directory, card_image_filename(guild_text, ext))

    tmp_path = os.path.join(
        directory,
        f".{os.path.basename(image_path)}.tmp-{os.getpid()}-{uuid.uuid4().hex[:12]}",
    )
    try:
        with open(tmp_path, "wb") as fh:
            fh.write(content)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp_path, image_path)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    for name in os.listdir(directory):
        if name.startswith(f"bg-{guild_text}.") and name != os.path.basename(image_path) \
                and not name.lower().endswith(".json"):
            try:
                os.unlink(os.path.join(directory, name))
            except OSError:
                pass

    sidecar_path = os.path.join(directory, card_sidecar_filename(guild_text))
    sidecar = json_load(sidecar_path)
    for key, default in SIDECAR_DEFAULTS.items():
        sidecar.setdefault(key, default)
    json_save(sidecar_path, sidecar)
    return image_path, sidecar_path


async def consume_welcome_card_upload(db, *, token, guild_id, content: bytes,
                                      filename=None, base_dir=None, now=None) -> dict:
    """Shared consumption path (web-minted token -> Discord upload).

    Order (task contract, success-only burn): token exists -> guild
    matches -> unexpired -> image caps -> atomic burn -> store image +
    sidecar. Failed validation never burns the token, except that an
    expired token row is deleted as cleanup (mirroring rank).
    Returns ``{"status": ..., "image_path": ..., "sidecar_path": ...}``
    with status one of ``ok``, ``invalid_token``, ``wrong_guild``,
    ``expired``, ``too_large``, ``invalid_image``, ``image_too_big``.
    """
    guild_text = str(guild_id or "").strip()
    token_text = str(token or "").strip()
    moment = int(time.time()) if now is None else int(now)
    result = {"status": "invalid_token", "image_path": None, "sidecar_path": None}
    if not token_text or db is None:
        return result

    await ensure_welcome_card_token_table(db)
    row = await db.fetchone(
        "SELECT token_value, guild_id, minted_by_user_id, expires_at_epoch "
        "FROM welcome_card_tokens WHERE token_value = ?",
        token_text,
    )
    if row is None:
        return result

    if str(_row_get(row, "guild_id", 1) or "") != guild_text:
        result["status"] = "wrong_guild"
        return result

    expires_at = _row_get(row, "expires_at_epoch", 3)
    try:
        expires_at_int = int(expires_at)
    except (TypeError, ValueError):
        expires_at_int = 0
    if moment > expires_at_int:
        try:
            await db.execute(
                "DELETE FROM welcome_card_tokens WHERE token_value = ?",
                token_text,
            )
        except Exception:
            log.warning("expired welcome-card token cleanup failed", exc_info=True)
        result["status"] = "expired"
        return result

    status, _magic_ext = validate_card_image(content)
    if status != "ok":
        result["status"] = status
        return result

    burned = await db.execute(
        "DELETE FROM welcome_card_tokens WHERE token_value = ? AND guild_id = ?",
        token_text, guild_text,
    )
    if getattr(burned, "rowcount", 1) == 0:
        # Lost a concurrent consume race: replay.
        return result

    image_path, sidecar_path = store_welcome_card_image(
        guild_text, content, filename=filename, base_dir=base_dir)
    result.update(status="ok", image_path=image_path, sidecar_path=sidecar_path)
    return result
