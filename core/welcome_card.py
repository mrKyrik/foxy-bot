"""Image welcome/goodbye cards (flow16-welcomecard-bot).

Renderer mirrors the rank-card imaging stack in ``Commands/leveling.py``
(``_render_rank_card_sync``): Pillow, ``Data/fonts/Roboto-*.ttf`` fonts
(Turkish/Latin-extended coverage), ``ImageOps.fit`` cover-crop, circular
avatar mask with a ring, dark overlay behind the text, and avatar bytes
fetched by the caller via ``display_avatar.replace(...).read()``.

Storage contract (shared seam with the sibling upload cards):

- Directory ``Data/welcome_cards/`` in the repo working tree.
- Background file named ``bg-<guild_id>.<uploaded-extension>``.
- Sidecar JSON with the same base name (``bg-<guild_id>.json``) holding
  four nullable keys: ``welcome_enabled``, ``goodbye_enabled``,
  ``welcome_phrase``, ``goodbye_phrase`` (null phrase = locale default).
  Written/loaded through the atomic ``core.utils.json_save``/``json_load``
  helpers.

Card mode for a direction is active only when a background file exists
*and* that direction's ``*_enabled`` flag is explicitly true.
"""

from __future__ import annotations

import io
import logging
import os
from collections import OrderedDict
from pathlib import Path

from core.i18n import normalize_locale
from core.i18n import t as _t
from core.utils import json_load, json_save

log = logging.getLogger(__name__)

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    _PILLOW = True
except ImportError:  # pragma: no cover - Pillow ships with the rank card
    _PILLOW = False

CARD_WIDTH = 1200
CARD_HEIGHT = 480
# Sane guard rails: never decode/render an unbounded canvas.
MAX_CARD_DIMENSION = 2048
MAX_SOURCE_DIMENSION = 4096
MIN_CARD_WIDTH = 320
MIN_CARD_HEIGHT = 160

_REPO_ROOT = Path(__file__).resolve().parent.parent
_FONT_DIR = _REPO_ROOT / "Data" / "fonts"

_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")

# Bounded LRU of cover-cropped base backgrounds: (path, mtime_ns, size,
# width, height) -> Image. Keyed by file mtime, so a replaced background
# never serves a stale crop.
_BG_CACHE_MAX = 16
_BG_CACHE: "OrderedDict[tuple, object]" = OrderedDict()  # values are PIL Images


# ---------------------------------------------------------------------------
# Storage contract
# ---------------------------------------------------------------------------

def welcome_cards_dir(base_dir=None) -> Path:
    """``Data/welcome_cards/`` under *base_dir* (repo root by default).

    ``WELCOME_CARDS_DIR`` (absolute or repo-relative) overrides the
    directory for tests/ops; the default is exactly the contract path.
    """
    if base_dir is None:
        override = os.environ.get("WELCOME_CARDS_DIR", "").strip()
        if override:
            path = Path(override)
            return path if path.is_absolute() else _REPO_ROOT / path
        root = _REPO_ROOT
    else:
        root = Path(base_dir)
    return root / "Data" / "welcome_cards"


def sidecar_path(guild_id, base_dir=None) -> Path:
    return welcome_cards_dir(base_dir) / f"bg-{guild_id}.json"


def find_background(guild_id, base_dir=None) -> Path | None:
    """The uploaded background for *guild_id*, or None.

    Any image extension counts (the uploaded extension is preserved);
    the sidecar ``.json`` never does.
    """
    directory = welcome_cards_dir(base_dir)
    prefix = f"bg-{guild_id}."
    try:
        candidates = sorted(
            p
            for p in directory.iterdir()
            if p.is_file()
            and p.name.lower().startswith(prefix)
            and p.suffix.lower() in _IMAGE_EXTENSIONS
        )
    except (OSError, FileNotFoundError):
        return None
    return candidates[0] if candidates else None


def load_card_config(guild_id, base_dir=None) -> dict:
    """Normalized sidecar config: four nullable keys, missing file = all null."""
    raw = json_load(sidecar_path(guild_id, base_dir)) or {}
    config = {
        "welcome_enabled": raw.get("welcome_enabled"),
        "goodbye_enabled": raw.get("goodbye_enabled"),
        "welcome_phrase": raw.get("welcome_phrase"),
        "goodbye_phrase": raw.get("goodbye_phrase"),
    }
    for key in ("welcome_phrase", "goodbye_phrase"):
        value = config[key]
        if value is not None and not str(value).strip():
            config[key] = None
    return {**config, "welcome_phrase": (str(config["welcome_phrase"]) if config["welcome_phrase"] is not None else None),
            "goodbye_phrase": (str(config["goodbye_phrase"]) if config["goodbye_phrase"] is not None else None)}


def save_card_config(guild_id, config: dict, base_dir=None) -> dict:
    """Persist *config* through the atomic ``core.utils.json_save`` helper.

    Only the four contract keys are written (nulls preserved); unknown
    keys are dropped so sibling upload cards share exactly this shape.
    """
    normalized = {
        "welcome_enabled": config.get("welcome_enabled"),
        "goodbye_enabled": config.get("goodbye_enabled"),
        "welcome_phrase": config.get("welcome_phrase"),
        "goodbye_phrase": config.get("goodbye_phrase"),
    }
    json_save(sidecar_path(guild_id, base_dir), normalized)
    return normalized


def card_active(config: dict | None, background, direction: str) -> bool:
    """Presence of a background plus the enabled flag activates card mode."""
    if not config or background is None:
        return False
    if direction == "welcome":
        return config.get("welcome_enabled") is True
    if direction == "goodbye":
        return config.get("goodbye_enabled") is True
    return False


# ---------------------------------------------------------------------------
# Background cache (bounded LRU, keyed by mtime)
# ---------------------------------------------------------------------------

def _cover_background(image, size) -> object:
    """Downscale oversize sources, then cover-crop to *size* (rank-card style)."""
    width, height = size
    image = image.copy()
    # Guard rail: shrink a huge upload before the cover-crop so memory
    # stays bounded regardless of the uploaded canvas.
    image.thumbnail((MAX_SOURCE_DIMENSION, MAX_SOURCE_DIMENSION), Image.Resampling.LANCZOS)
    if image.size != (width, height):
        image = ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS)
    return image.convert("RGBA")


def get_cached_background(path, size=(CARD_WIDTH, CARD_HEIGHT)):
    """Cover-cropped base background for *path*, LRU-cached by mtime/size."""
    path = Path(path)
    stat = path.stat()
    key = (str(path.resolve()), stat.st_mtime_ns, stat.st_size, size)
    cached = _BG_CACHE.get(key)
    if cached is not None:
        _BG_CACHE.move_to_end(key)
        return cached.copy()
    with Image.open(path) as opened:
        base = _cover_background(opened, size)
    _BG_CACHE[key] = base
    _BG_CACHE.move_to_end(key)
    while len(_BG_CACHE) > _BG_CACHE_MAX:
        _BG_CACHE.popitem(last=False)
    return base.copy()


def clear_background_cache() -> None:
    _BG_CACHE.clear()


# ---------------------------------------------------------------------------
# Fonts / text helpers (mirror Commands/leveling.py rank card)
# ---------------------------------------------------------------------------

def _load_font(filename: str, size: int):
    try:
        return ImageFont.truetype(str(_FONT_DIR / filename), size)
    except Exception:
        # Same system fallbacks as the leveling leaderboard card, then
        # Pillow's bundled font; Data/fonts Roboto covers Turkish glyphs,
        # and these fallbacks keep Latin-extended coverage on bare hosts.
        for candidate in (
            r"C:\Windows\Fonts\segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                continue
        return ImageFont.load_default()


def _text_width(draw, text: str, font) -> float:
    try:
        return float(draw.textlength(text, font=font))
    except Exception:
        return float(len(text) * 8)


def _fit_font(draw, text: str, filename: str, start_size: int, max_width: float, min_size: int = 18):
    size = start_size
    while size > min_size and _text_width(draw, text, _load_font(filename, size)) > max_width:
        size -= 4
    return _load_font(filename, size)


def _truncate(draw, text: str, font, max_width: float) -> str:
    if _text_width(draw, text, font) <= max_width:
        return text
    ellipsis = "…"
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if _text_width(draw, text[:mid] + ellipsis, font) <= max_width:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo].rstrip() + ellipsis


def _wrap(draw, text: str, font, max_width: float, max_lines: int = 2) -> list[str]:
    words = str(text).split()
    if not words:
        return []
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if current and _text_width(draw, trial, font) > max_width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = _truncate(draw, lines[-1], font, max_width)
    return [_truncate(draw, line, font, max_width) for line in lines]


def _shadow_text(draw, xy, text, font, fill):
    x, y = xy
    draw.text((x + 3, y + 3), text, fill=(0, 0, 0, 200), font=font)
    draw.text((x, y), text, fill=fill, font=font)


def _fill(text: str, **params) -> str:
    out = str(text)
    for key, value in params.items():
        out = out.replace("{" + key + "}", str(value))
    return out


# ---------------------------------------------------------------------------
# Renderer
# ---------------------------------------------------------------------------

def _clamp_size(width, height) -> tuple[int, int]:
    width = int(width or CARD_WIDTH)
    height = int(height or CARD_HEIGHT)
    width = max(MIN_CARD_WIDTH, min(width, MAX_CARD_DIMENSION))
    height = max(MIN_CARD_HEIGHT, min(height, MAX_CARD_DIMENSION))
    return width, height


def _open_background(background, size):
    if background is None:
        return Image.new("RGBA", size, (15, 23, 42, 255))
    if isinstance(background, (bytes, bytearray)):
        with Image.open(io.BytesIO(bytes(background))) as opened:
            return _cover_background(opened, size)
    path = Path(background)
    return get_cached_background(path, size)


def _open_avatar(avatar_bytes, avatar_url, size: int):
    raw = bytes(avatar_bytes) if isinstance(avatar_bytes, (bytes, bytearray)) else None
    if raw is None and avatar_url:
        try:
            import urllib.request

            with urllib.request.urlopen(str(avatar_url), timeout=10) as response:
                raw = response.read()
        except Exception as exc:  # placeholder circle below; card still renders
            log.warning("welcome card: avatar download failed: %s", exc)
            raw = None
    if raw:
        try:
            with Image.open(io.BytesIO(raw)) as opened:
                return ImageOps.fit(opened.convert("RGBA"), (size, size), method=Image.Resampling.LANCZOS)
        except Exception as exc:
            log.warning("welcome card: avatar decode failed: %s", exc)
    return Image.new("RGBA", (size, size), (0, 200, 255, 255))


def render_welcome_card(
    *,
    background=None,
    avatar_bytes=None,
    avatar_url=None,
    display_name: str = "",
    guild_name: str = "",
    user_id="",
    member_count=0,
    greeting_phrase=None,
    direction: str = "welcome",
    locale: str = "tr",
    width: int = CARD_WIDTH,
    height: int = CARD_HEIGHT,
) -> bytes:
    """Render one welcome/goodbye PNG card and return its bytes.

    ``background`` may be raw bytes or a path (path loads go through the
    mtime-keyed LRU cache); ``avatar_bytes``/``avatar_url`` likewise.
    A null/blank ``greeting_phrase`` uses the localized direction label.
    Label lines (greeting is the direction line; user-id and member-count
    templates) come from ``events.welcome_card.*``/``events.goodbye_card.*``
    locale keys.
    """
    if not _PILLOW:
        raise RuntimeError("Pillow is required to render welcome cards")
    if direction not in ("welcome", "goodbye"):
        raise ValueError(f"direction must be 'welcome' or 'goodbye', got {direction!r}")
    loc = normalize_locale(locale) if locale else "tr"
    width, height = _clamp_size(width, height)

    card = _open_background(background, (width, height))

    # Scrim: full dark overlay (rank-card style) plus a stronger rounded
    # panel behind the text block so any background stays readable.
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 120))
    card = Image.alpha_composite(card, overlay)
    draw = ImageDraw.Draw(card)

    av_size = max(120, min(220, height // 2 - 40))
    ax, ay = 48, (height - av_size) // 2
    avatar = _open_avatar(avatar_bytes, avatar_url, av_size)
    mask = Image.new("L", (av_size, av_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, av_size, av_size), fill=255)
    card.paste(avatar, (ax, ay), mask)
    ring = 6
    draw.ellipse(
        (ax - ring - 1, ay - ring - 1, ax + av_size + ring + 1, ay + av_size + ring + 1),
        outline=(255, 255, 255, 255),
        width=ring,
    )

    text_x = ax + av_size + 56
    max_text_w = max(120.0, width - text_x - 48)
    panel_x1 = max(8, text_x - 24)
    panel = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    panel_draw = ImageDraw.Draw(panel)
    panel_draw.rounded_rectangle(
        [panel_x1, 36, width - 24, height - 36], radius=28, fill=(0, 0, 0, 110)
    )
    card = Image.alpha_composite(card, panel)
    draw = ImageDraw.Draw(card)

    name = str(display_name or "").strip() or str(user_id or "")
    prefix = "events.welcome_card" if direction == "welcome" else "events.goodbye_card"

    phrase = str(greeting_phrase).strip() if greeting_phrase is not None else ""
    if phrase:
        greeting = _fill(phrase, member=name, user=name, username=name, guild=guild_name, mention=name)
    else:
        greeting = _t(f"{prefix}.greeting", loc)

    font_greet = _fit_font(draw, greeting, "Roboto-Black.ttf", 62, max_text_w)
    font_name = _fit_font(draw, name, "Roboto-Bold.ttf", 46, max_text_w)
    font_small = _load_font("Roboto-Medium.ttf", 32)

    y = 64
    for line in _wrap(draw, greeting, font_greet, max_text_w, max_lines=2):
        _shadow_text(draw, (text_x, y), line, font_greet, (255, 255, 255, 255))
        y += int(font_greet.size * 1.25) if hasattr(font_greet, "size") else 76
    y += 10
    _shadow_text(draw, (text_x, y), _truncate(draw, name, font_name, max_text_w), font_name, (255, 255, 255, 255))
    y += (int(font_name.size * 1.3) if hasattr(font_name, "size") else 56) + 14

    user_line = _t(f"{prefix}.user_id", loc, user_id=user_id, id=user_id)
    count_line = _t(f"{prefix}.member_count", loc, count=member_count, member_count=member_count)
    for line in (user_line, count_line):
        _shadow_text(draw, (text_x, y), _truncate(draw, line, font_small, max_text_w), font_small, (220, 220, 220, 255))
        y += 46
        if y > height - 60:
            break

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()


# Backwards-friendly alias for sibling cards.
render_card = render_welcome_card
