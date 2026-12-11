from __future__ import annotations

"""
core/embeds.py
--------------
Durum embed'leri için tek giriş noktası (docs/slash-migration/PLAN.md §3.2–3.4).

Renk, footer, timestamp ve emoji kararları burada verilir; komut gövdelerinde
``discord.Embed(...)`` veya ``discord.Color.*`` kullanılmaz.
"""

import discord

from core.embed import EmbedBuilder

# ── Palet (§3.3) ─────────────────────────────────────────────────────────────
SUCCESS_COLOR = 0x2ECC71
ERROR_COLOR = 0xE74C3C
WARNING_COLOR = 0xE67E22
INFO_COLOR = 0x5865F2
NEUTRAL_COLOR = 0x95A5A6
ECONOMY_COLOR = 0xF1C40F


def _build(
    emoji: str,
    title: str,
    description: str | None,
    color: int,
    *,
    fields=(),
    command: str | None = None,
    footer: str | None = None,
    thumbnail: str | None = None,
    image: str | None = None,
    author: discord.abc.User | None = None,
) -> discord.Embed:
    builder = EmbedBuilder(
        title=f"{emoji} {title}".strip(),
        description=description,
        color=discord.Color(color),
    )
    for field in fields:
        name, value = field[0], field[1]
        inline = bool(field[2]) if len(field) > 2 else False
        builder.add_field(name, value, inline=inline)
    if author is not None:
        builder.set_author(
            name=getattr(author, "display_name", str(author)),
            icon_url=getattr(getattr(author, "display_avatar", None), "url", None),
        )
    if thumbnail:
        builder.set_thumbnail(thumbnail)
    if image:
        builder.set_image(image)
    builder.set_footer(footer or (f"Kumiho • /{command}" if command else "Kumiho"))
    builder.set_timestamp()
    return builder.build()


def success(title: str, description: str | None = None, **kwargs) -> discord.Embed:
    return _build("✅", title, description, SUCCESS_COLOR, **kwargs)


def error(title: str, description: str | None = None, **kwargs) -> discord.Embed:
    return _build("❌", title, description, ERROR_COLOR, **kwargs)


def warning(title: str, description: str | None = None, **kwargs) -> discord.Embed:
    return _build("⚠️", title, description, WARNING_COLOR, **kwargs)


def info(title: str, description: str | None = None, **kwargs) -> discord.Embed:
    return _build("ℹ️", title, description, INFO_COLOR, **kwargs)


def neutral(title: str, description: str | None = None, **kwargs) -> discord.Embed:
    return _build("•", title, description, NEUTRAL_COLOR, **kwargs)


def economy(title: str, description: str | None = None, **kwargs) -> discord.Embed:
    return _build("💰", title, description, ECONOMY_COLOR, **kwargs)
