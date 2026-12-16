"""Reply-to-quote cards (famous-author style, flow17).

A ``quote`` card renders one replied-to message as an elegant
famous-author quote picture: near-black background, the author's
avatar as a large rounded-rectangle portrait crop on the right, the
message text in serif with curly quotation marks at left-centre, and
a signature at bottom-left (dash + display name, then @username in
smaller muted caps).

Avatar handling mirrors ``core/welcome_card.py``: callers may pass raw
``avatar_bytes`` and/or an ``avatar_url``; a failed fetch/decode falls
back to a generated initial disc so the card always renders.

Font loading mirrors welcome_card/rank: try repo fonts in
``Data/fonts`` first, then system serif candidates (DejaVu Serif,
Liberation Serif, Georgia/Times), then Roboto from ``Data/fonts``.
"""

from __future__ import annotations

import hashlib
import io
import logging
from pathlib import Path

log = logging.getLogger(__name__)

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    _PILLOW = True
except ImportError:  # pragma: no cover - Pillow ships with the rank card
    _PILLOW = False

CARD_WIDTH = 1200
CARD_HEIGHT = 675

# Hard cap on the quoted text: messages longer than this are truncated
# with an ellipsis before wrapping, so layout always stays bounded.
MAX_QUOTE_CHARS = 600

_REPO_ROOT = Path(__file__).resolve().parent.parent
_FONT_DIR = _REPO_ROOT / "Data" / "fonts"

_SERIF_CANDIDATES = (
    _FONT_DIR / "DejaVuSerif.ttf",
    _FONT_DIR / "LiberationSerif-Regular.ttf",
    _FONT_DIR / "LiberationSerif.ttf",
    _FONT_DIR / "Georgia.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"),
    Path(r"C:\Windows\Fonts\georgia.ttf"),
    Path(r"C:\Windows\Fonts\times.ttf"),
)
_SERIF_ITALIC_CANDIDATES = (
    _FONT_DIR / "DejaVuSerif-Italic.ttf",
    _FONT_DIR / "LiberationSerif-Italic.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"),
    Path(r"C:\Windows\Fonts\georgiai.ttf"),
    Path(r"C:\Windows\Fonts\timesi.ttf"),
)
_SANS_CANDIDATES = (
    _FONT_DIR / "Roboto-Bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path(r"C:\Windows\Fonts\segoeuib.ttf"),
)


def _load_first(candidates, size: int):
    for candidate in candidates:
        try:
            return ImageFont.truetype(str(candidate), size)
        except Exception:
            continue
    return None


def _font_size(font, fallback: int) -> int:
    return int(getattr(font, "size", fallback) or fallback)


def _load_serif(size: int, italic: bool = False):
    font = None
    if italic:
        font = _load_first(_SERIF_ITALIC_CANDIDATES, size)
    if font is None:
        font = _load_first(_SERIF_CANDIDATES, size)
    if font is None:
        font = _load_first(_SANS_CANDIDATES, size)
    if font is None:
        font = _load_first((_FONT_DIR / "Roboto-Medium.ttf",), size)
    return font if font is not None else ImageFont.load_default()


def _load_sans(size: int):
    font = _load_first(_SANS_CANDIDATES, size)
    if font is None:
        font = _load_first((_FONT_DIR / "Roboto-Medium.ttf",), size)
    return font if font is not None else _load_serif(size)


def _text_width(draw, text: str, font) -> float:
    try:
        return float(draw.textlength(text, font=font))
    except Exception:
        return float(len(text) * 8)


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


def truncate_quote_text(text: str, cap: int = MAX_QUOTE_CHARS) -> str:
    """Hard cap: truncate beyond *cap* chars with an ellipsis."""
    cleaned = " ".join(str(text or "").split())
    if len(cleaned) > cap:
        cleaned = cleaned[: cap - 1].rstrip() + "…"
    return cleaned


def _wrap(draw, text: str, font, max_width: float) -> list[str]:
    words = str(text).split()
    if not words:
        return []
    lines: list[str] = []
    current = ""
    for word in words:
        # Break a single word longer than the whole line by characters.
        while _text_width(draw, word, font) > max_width and len(word) > 1:
            cut = 1
            while cut < len(word) and _text_width(draw, word[: cut + 1], font) <= max_width:
                cut += 1
            chunk, word = word[:cut], word[cut:]
            lines.append(f"{current} {chunk}".strip())
            current = ""
        trial = f"{current} {word}".strip()
        if current and _text_width(draw, trial, font) > max_width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return [_truncate(draw, line, font, max_width) if _text_width(draw, line, font) > max_width else line for line in lines]


def _open_portrait(avatar_bytes, avatar_url, size):
    """Cover-cropped portrait image, or None (caller draws initial disc)."""
    raw = bytes(avatar_bytes) if isinstance(avatar_bytes, (bytes, bytearray)) else None
    if raw is None and avatar_url:
        try:
            import urllib.request

            with urllib.request.urlopen(str(avatar_url), timeout=10) as response:
                raw = response.read()
        except Exception as exc:
            log.warning("quote card: avatar download failed: %s", exc)
            raw = None
    if raw:
        try:
            with Image.open(io.BytesIO(raw)) as opened:
                opened.thumbnail((4096, 4096), Image.Resampling.LANCZOS)
                return ImageOps.fit(opened.convert("RGBA"), size, method=Image.Resampling.LANCZOS)
        except Exception as exc:
            log.warning("quote card: avatar decode failed: %s", exc)
    return None


def _initial_disc(width, height, label: str):
    disc = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(disc)
    draw.rounded_rectangle((0, 0, width, height), radius=24, fill=(28, 28, 34, 255))
    digest = int(hashlib.md5(label.encode("utf-8", "ignore")).hexdigest()[:6], 16)
    color = (90 + digest % 90, 70 + (digest >> 8) % 90, 110 + (digest >> 16) % 90, 255)
    radius = min(width, height) // 3
    cx, cy = width // 2, height // 2
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)
    initial = (label.strip()[:1] or "?").upper()
    font = _load_serif(radius, italic=False)
    draw.text((cx, cy), initial, font=font, fill=(255, 255, 255, 255), anchor="mm")
    return disc


def _background(width: int, height: int):
    """Near-black vertical gradient with a soft vignette."""
    top = (24, 24, 28)
    bottom = (8, 8, 10)
    img = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        frac = y / max(1, height - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * frac) for i in range(3)) + (255,)
        draw.line([(0, y), (width, y)], fill=color)
    # Vignette: transparent centre fading to dark at the corners/edges.
    mask = Image.new("L", (width, height), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((-width // 4, -height // 3, width + width // 4, height + height // 3), fill=255)
    dark = Image.new("RGBA", (width, height), (0, 0, 0, 130))
    img = Image.composite(img, Image.alpha_composite(img, dark), mask)
    return img.convert("RGBA")


def render_quote_card(
    *,
    quote_text: str,
    display_name: str = "",
    username: str = "",
    avatar_bytes=None,
    avatar_url=None,
    width: int = CARD_WIDTH,
    height: int = CARD_HEIGHT,
) -> bytes:
    """Render one 1200x675 quote PNG and return its bytes.

    ``avatar_bytes``/``avatar_url`` mirror welcome_card: either may be
    supplied; on any fetch/decode failure an initial disc is drawn in
    the portrait area instead. Text beyond ``MAX_QUOTE_CHARS`` is
    truncated with an ellipsis (see :func:`truncate_quote_text`).
    """
    if not _PILLOW:
        raise RuntimeError("Pillow is required to render quote cards")
    width = max(320, min(int(width or CARD_WIDTH), 2048))
    height = max(160, min(int(height or CARD_HEIGHT), 2048))

    name = " ".join(str(display_name or "").split()) or " ".join(str(username or "").split()) or "Unknown"
    uname = " ".join(str(username or "").split()) or name

    card = _background(width, height)
    draw = ImageDraw.Draw(card)

    # Portrait: large rounded-rectangle crop on the right, soft shadow/border.
    margin = 48
    portrait_w = max(180, width // 3 - 16)
    portrait_h = height - margin * 2
    px = width - margin - portrait_w
    py = margin
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((px + 10, py + 12, px + portrait_w + 10, py + portrait_h + 12), radius=24, fill=(0, 0, 0, 140))
    card = Image.alpha_composite(card, shadow)
    portrait = _open_portrait(avatar_bytes, avatar_url, (portrait_w, portrait_h))
    if portrait is None:
        portrait = _initial_disc(portrait_w, portrait_h, name)
    mask = Image.new("L", (portrait_w, portrait_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, portrait_w, portrait_h), radius=24, fill=255)
    card.paste(portrait, (px, py), mask)
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((px, py, px + portrait_w, py + portrait_h), radius=24, outline=(255, 255, 255, 70), width=2)

    # Quote: serif, curly quotes, wrapped and auto-shrunk to fit.
    text_x = 72
    max_text_w = max(160.0, float(px - text_x - 48))
    body = truncate_quote_text(quote_text)
    if len(body) > 1 and body[0] in "“\"'‘" and body[-1] in "”\"'’":
        body = body[1:-1].strip()
    quoted = f"“{body}”" if body else "“”"

    top_y = 120
    bottom_limit = height - 160
    chosen_font = _load_serif(24)
    chosen_lines: list[str] = []
    size = 56
    while size >= 24:
        font = _load_serif(size)
        lines = _wrap(draw, quoted, font, max_text_w)
        line_h = int(_font_size(font, size) * 1.35)
        if len(lines) * line_h <= bottom_limit - top_y or size == 24:
            chosen_font, chosen_lines = font, lines
            if len(lines) * line_h <= bottom_limit - top_y:
                break
            # Minimum size still too tall: cap line count with ellipsis.
            max_lines = max(1, (bottom_limit - top_y) // max(1, line_h))
            chosen_lines = lines[:max_lines]
            if lines[max_lines - 1:] and len(lines) > max_lines:
                chosen_lines[-1] = _truncate(draw, chosen_lines[-1] + " …", chosen_font, max_text_w)
            break
        size -= 4

    total_h = len(chosen_lines) * int(_font_size(chosen_font, 40) * 1.35)
    y = top_y + max(0, (bottom_limit - top_y - total_h) // 2)
    for line in chosen_lines:
        draw.text((text_x, y), line, font=chosen_font, fill=(240, 238, 232, 255))
        y += int(_font_size(chosen_font, 40) * 1.35)

    # Attribution bottom-left: dash + display name, then @username muted caps.
    attr_font = _load_serif(34, italic=True)
    small_font = _load_sans(24)
    attr_y = height - 118
    draw.text((text_x, attr_y), _truncate(draw, f"— {name}", attr_font, max_text_w), font=attr_font, fill=(220, 218, 210, 255))
    draw.text(
        (text_x, attr_y + 46),
        _truncate(draw, f"@{uname}".upper(), small_font, max_text_w),
        font=small_font,
        fill=(150, 150, 155, 255),
    )

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()
