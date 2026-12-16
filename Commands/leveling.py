from __future__ import annotations
"""
Commands/leveling.py
--------------------
Server XP/level system — fully SQLite-backed.

Data layer:
  • levels table → user_id, guild_id, xp, level, message_count
  • level_rewards table → guild_id, level, role_id     (USER-DB.db)
  • level_ignores table → guild_id, channel_id         (USER-DB.db)
  • level_settings table → guild_id, level_channel_id, min_xp, max_xp

If Pillow is not installed, the rank command returns a text embed.
"""

from core.checks import kumiho_check, evaluate_kumiho_permissions
from core.embed import EmbedBuilder, panel_denial_text
from core import i18n_store
from core.i18n import normalize_locale, t
import io
import re
import logging
import platform
import os
import random
import time
import asyncio
import uuid

import discord
from discord import app_commands
from discord.ext import commands, tasks


log = logging.getLogger(__name__)

# Web writes (PUT /api/level-settings) and setup-panel writes land in
# the DB without touching this cog's cache, so the per-guild settings
# cache (level_settings/level_ignores/level_multipliers) is re-read
# from the DB at most once per guild per TTL window on the XP path
# (the rewards cache is refreshed at grant time, which is rare enough
# there; settings are read on nearly every message, hence the TTL).
LEVEL_SETTINGS_CACHE_TTL_SECONDS = 60.0


# ── Locale helpers (i18n) ───────────────────────────────────────────────────────
# User-visible texts come from locales/*.json via core.i18n.t(). Resolution goes
# through core.i18n_store (user > guild > en); legacy/test DBs without the i18n
# store methods (no get_user_locale) keep the pre-i18n Turkish default.


def _fmt_num(value, loc: str) -> str:
    """Locale thousands separator: en `1,234`, tr `1.234`."""
    text = f"{int(value):,}"
    return text.replace(",", ".") if normalize_locale(loc) == "tr" else text


def _db_of(obj, interaction=None):
    """Best-effort DB handle from a cog/view/modal/interaction."""
    candidates = [obj, getattr(obj, "bot", None)]
    if interaction is not None:
        candidates += [getattr(interaction, "client", None), getattr(interaction, "bot", None)]
    for cand in candidates:
        if cand is None:
            continue
        db = getattr(cand, "db", None)
        if db is not None:
            return db
    return None


async def _resolve_loc(db, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy DBs without the i18n store keep tr."""
    if db is None or not hasattr(db, "get_user_locale"):
        return "tr"
    try:
        return await i18n_store.resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("leveling: locale resolution failed; continuing in tr")
        return "tr"


async def _interaction_loc(owner, interaction) -> str:
    """Resolve the locale for a view/modal callback interaction."""
    db = _db_of(owner, interaction)
    user = getattr(interaction, "user", None) or getattr(interaction, "author", None)
    guild = getattr(interaction, "guild", None)
    return await _resolve_loc(
        db,
        user_id=getattr(user, "id", None),
        guild_id=getattr(guild, "id", None),
        interaction=interaction,
    )


# ── Shared slash/embed helpers ──────────────────────────────────────────────────
# All command responses use one visual language: EmbedBuilder + status color +
# "Kumiho • /command" footer + timestamp. _level_send bridges the followup path
# after defer(ephemeral=...) with ctx.send on the prefix path.

def _level_embed(emoji: str, color: discord.Color, title: str, description: str, command: str) -> discord.Embed:
    return (
        EmbedBuilder(title=f"{emoji} {title}", description=description, color=color)
        .set_footer(f"Kumiho • {command}")
        .set_timestamp()
        .build()
    )


def _ok(title: str, description: str, command: str) -> discord.Embed:
    return _level_embed("✅", discord.Color.green(), title, description, command)


def _err(title: str, description: str, command: str) -> discord.Embed:
    return _level_embed("❌", discord.Color.red(), title, description, command)


def _info(title: str, description: str, command: str) -> discord.Embed:
    return _level_embed("ℹ️", discord.Color.blurple(), title, description, command)


def _role_above_bot(guild, role) -> bool:
    """True when the bot cannot grant ``role`` (role at/above bot's top role).

    Mirrors the moderation hierarchy check (``me.top_role.position <= target``):
    Discord only lets the bot assign roles below its highest role. Unknown
    hierarchy (no ``guild.me``/``top_role``/``position``, e.g. test fixtures)
    returns False so the save is not blocked on missing data.
    """
    bot_pos = getattr(getattr(guild, "me", None), "top_role", None)
    bot_pos = getattr(bot_pos, "position", None)
    role_pos = getattr(role, "position", None)
    if bot_pos is None or role_pos is None:
        return False
    return role_pos >= bot_pos


def _neutral(title: str, description: str, command: str) -> discord.Embed:
    return _level_embed("•", discord.Color.greyple(), title, description, command)


async def _level_send(ctx: commands.Context, ephemeral: bool = False, **kwargs):
    """Send after defer: followup on the slash path, ctx.send on the prefix path. `ephemeral` is dropped on the prefix path."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
    _PILLOW = True
except ImportError:
    _PILLOW = False


def _get_xp_needed(level: int) -> int:
    return 100 * (level ** 2) + 100


def _row_get(row, key: str, default=None):
    """Read ``key`` from a DBRow/dict row (or attribute row); default when absent."""
    if row is None:
        return default
    try:
        value = row.get(key, default) if hasattr(row, "get") else getattr(row, key, default)
    except Exception:
        return default
    return default if value is None and default is not None else value


def format_voice_duration(minutes: int, loc: str = "tr") -> str:
    """Format cumulative voice minutes as a localized ``Xd Xh Xm`` / ``Xh Xm`` string."""
    total = max(int(minutes or 0), 0)
    if total >= 1440:
        return t(
            "leveling.rank.voice_value_days", loc,
            days=_fmt_num(total // 1440, loc),
            hours=_fmt_num((total % 1440) // 60, loc),
            minutes=_fmt_num(total % 60, loc),
        )
    return t(
        "leveling.rank.voice_value", loc,
        hours=_fmt_num(total // 60, loc),
        minutes=_fmt_num(total % 60, loc),
    )


def resolve_top_entries(guild, rows, loc: str = "tr", self_user_id=None) -> list:
    """Resolve top-N `levels` rows to embed-ready entries (rank, name, level, xp).

    Names come from ``guild.get_member`` (the leaderboard's existing source);
    unknown members keep the localized unknown-member label with their raw ID.
    """
    entries = []
    for idx, row in enumerate(rows or [], start=1):
        raw_id = _row_get(row, "user_id")
        try:
            user_id_int = int(raw_id)
        except (TypeError, ValueError):
            user_id_int = None
        member = None
        if guild is not None and user_id_int is not None:
            try:
                member = guild.get_member(user_id_int)
            except Exception:
                member = None
        name = (
            member.display_name
            if member is not None
            else t("leveling.card.unknown_member", loc, user_id=raw_id)
        )
        entries.append({
            "rank": idx,
            "name": name,
            "level": int(_row_get(row, "level", 0) or 0),
            "xp": int(_row_get(row, "xp", 0) or 0),
            "is_self": user_id_int is not None and str(user_id_int) == str(self_user_id or ""),
        })
    return entries


def build_rank_embed(member, xp: int, level: int, rank_pos: int, *, voice_minutes: int = 0,
                     message_count: int = 0, top_entries=None, loc: str = "tr",
                     image_filename: str | None = None) -> discord.Embed:
    """Shared rank-card embed: level/rank/XP fields + voice time, messages, top-5.

    Used by the `/rank` hybrid command (slash and prefix share the callback)
    and mirrors the panel's XP embed. When ``image_filename`` is given the
    generated card PNG is shown inside this embed via ``attachment://``.
    """
    needed = _get_xp_needed(level)
    builder = (
        EmbedBuilder(title=t("leveling.rank.card_title", loc, name=member.display_name), color=discord.Color.blue())
        .set_thumbnail(member.display_avatar.url)
        .add_field(name=t("leveling.rank.field_level", loc), value=f"`{_fmt_num(level, loc)}`", inline=True)
        .add_field(name=t("leveling.rank.field_rank", loc), value=f"`#{_fmt_num(rank_pos, loc)}`", inline=True)
        .add_field(name=t("leveling.rank.field_xp", loc), value=t("leveling.rank.xp_value", loc, xp=_fmt_num(xp, loc), needed=_fmt_num(needed, loc), remaining=_fmt_num(max(needed - xp, 0), loc)), inline=False)
        .add_field(name=t("leveling.rank.field_voice", loc), value=format_voice_duration(voice_minutes, loc), inline=True)
        .add_field(name=t("leveling.rank.field_messages", loc), value=f"`{_fmt_num(message_count, loc)}`", inline=True)
    )
    if top_entries is not None:
        if top_entries:
            lines = []
            for entry in top_entries:
                line = t(
                    "leveling.rank.top5_line", loc,
                    rank=_fmt_num(entry["rank"], loc), name=entry["name"],
                    level=_fmt_num(entry["level"], loc), xp=_fmt_num(entry["xp"], loc),
                )
                lines.append(f"**{line}**" if entry.get("is_self") else line)
            top_value = "\n".join(lines)
        else:
            top_value = t("leveling.rank.top5_empty", loc)
        builder.add_field(name=t("leveling.rank.field_top5", loc), value=top_value, inline=False)
    if image_filename:
        builder.set_image(f"attachment://{image_filename}")
    return builder.set_footer("Kumiho • /rank").set_timestamp().build()


# ── Panel pure helpers (modal input parsing + XP arithmetic) ───────────────────
# The loops of the old `level add` / `level remove` commands moved here verbatim;
# both the commands and the panel use them (no behaviour change).

def compute_xp_after(xp: int, level: int, delta: int) -> tuple[int, int]:
    """Add/remove XP arithmetic: (new_xp, new_level)."""
    new_xp = xp + delta
    new_level = level
    if delta > 0:
        while new_xp >= _get_xp_needed(new_level):
            new_xp -= _get_xp_needed(new_level)
            new_level += 1
    elif delta < 0:
        while new_xp < 0:
            if new_level == 0:
                new_xp = 0
                break
            new_level -= 1
            new_xp += _get_xp_needed(new_level)
    return new_xp, new_level


_HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def parse_hex_color(raw: str) -> str | None:
    """Validate `#RGB`/`#RRGGBB`; return the normalized value, or None."""
    if not raw:
        return None
    raw = raw.strip()
    return raw if _HEX_RE.match(raw) else None


def _parse_snowflake_ref(raw: str) -> int | None:
    """Extract a snowflake from `<@&123>`, `<@!123>`, `<@123>` or a plain ID string."""
    if not raw:
        return None
    m = re.search(r"<[@!&]+(\d+)>", raw.strip())
    if m:
        return int(m.group(1))
    digits = re.sub(r"\D", "", raw.strip())
    return int(digits) if digits and digits == raw.strip() else None


def parse_role_ref(raw: str, guild: discord.Guild) -> discord.Role | None:
    """Resolve a role from modal text: mention/ID or the exact role name."""
    if not raw or guild is None:
        return None
    role_id = _parse_snowflake_ref(raw)
    if role_id is not None:
        return guild.get_role(role_id)
    name = raw.strip().lstrip("@")
    for role in guild.roles:
        if role.name == name:
            return role
    return None


def parse_member_ref(raw: str, guild: discord.Guild) -> discord.Member | None:
    """Resolve a member from modal text: mention/ID."""
    if not raw or guild is None:
        return None
    user_id = _parse_snowflake_ref(raw)
    if user_id is None:
        return None
    return guild.get_member(user_id)

def _generate_levelup_card_sync(member_name: str, avatar_bytes: bytes, new_level: int, user_id: str, loc: str = "tr") -> io.BytesIO:
    if not _PILLOW:
        return None

    width, height = 800, 250
    bg_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "foxy-bg")
    bg_path = os.path.join(bg_dir, f"{user_id}.png")
    if os.path.exists(bg_path):
        try:
            card = Image.open(bg_path).convert("RGBA")
            if card.size != (width, height):
                card = ImageOps.fit(card, (width, height), method=Image.Resampling.LANCZOS)
        except Exception:
            card = Image.new("RGBA", (width, height), (15, 23, 42, 255))
    else:
        card = Image.new("RGBA", (width, height), (15, 23, 42, 255))

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 150))
    card = Image.alpha_composite(card, overlay)
    draw = ImageDraw.Draw(card)

    av_size = 180
    if avatar_bytes:
        av_img = Image.open(io.BytesIO(avatar_bytes)).resize((av_size, av_size), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        av_img = Image.new("RGBA", (av_size, av_size), (0, 200, 255, 255))

    mask = Image.new("L", (av_size, av_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, av_size, av_size), fill=255)
    ax, ay = 35, (height - av_size) // 2
    card.paste(av_img, (ax, ay), mask)
    draw.ellipse((ax - 3, ay - 3, ax + av_size + 3, ay + av_size + 3), outline=(16, 185, 129, 255), width=6)

    try:
        font_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Data", "fonts")
        font_title = ImageFont.truetype(os.path.join(font_dir, "Roboto-Black.ttf"), 65)
        font_sub = ImageFont.truetype(os.path.join(font_dir, "Roboto-Bold.ttf"), 40)
    except Exception as e:
        log.error(f"Font load error: {e}")
        font_title = font_sub = ImageFont.load_default()

    draw.text((250, 60), "LEVEL UP!", fill=(16, 185, 129), font=font_title)
    draw.text((250, 140), t("leveling.card.level_reached", loc, name=member_name, level=_fmt_num(new_level, loc)), fill=(255, 255, 255), font=font_sub)

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    buf.seek(0)
    return buf

def _generate_leaderboard_image_sync(lb_data: list, guild_name: str, lb_type: str, loc: str = "tr") -> io.BytesIO:
    if not _PILLOW:
        return None

    width = 800
    row_height = 70
    padding = 20
    header_height = 80
    height = header_height + (len(lb_data) * row_height) + padding

    # Modern dark grey background
    card = Image.new("RGBA", (width, height), (24, 24, 27, 255))
    draw = ImageDraw.Draw(card)

    try:
        if platform.system() == "Windows":
            font_title = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 38)
            font_rank = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)
            font_name = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)
            font_level = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 18)
            font_small = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 16)
        else:
            font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
            font_rank = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            font_name = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
            font_level = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font_title = font_rank = font_name = font_level = font_small = ImageFont.load_default()

    title_key = "leveling.card.lb_title_xp" if lb_type == "xp" else "leveling.card.lb_title_voice"
    title_text = t(title_key, loc, guild=guild_name)
    draw.text((width//2, header_height // 2), title_text, fill=(255, 255, 255), font=font_title, anchor="mm")

    y_offset = header_height
    for idx, row in enumerate(lb_data):
        rank = row["rank"]

        def _hex_to_rgb(h, fallback=(180, 180, 180)):
            if not h: return fallback
            h = h.lstrip('#')
            try:
                return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (255,)
            except Exception:
                return fallback

        # Determine colors from profile or fallback to standard gray
        custom_bar_color = _hex_to_rgb(row.get("bar_color"), (180, 180, 180, 255))
        custom_name_color = _hex_to_rgb(row.get("name_color"), (255, 255, 255, 255))

        # Draw background alternating row (modern light grey)
        if idx % 2 == 1:
            draw.rectangle([10, y_offset, width - 10, y_offset + row_height], fill=(39, 39, 42, 255))

        # Rank Text
        draw.text((40, y_offset + row_height // 2), f"#{rank}", fill=custom_bar_color, font=font_rank, anchor="mm")

        # Avatar
        av_size = 46
        ax, ay = 75, y_offset + (row_height - av_size) // 2

        if row.get("avatar_bytes"):
            try:
                av_img = Image.open(io.BytesIO(row["avatar_bytes"])).resize((av_size, av_size), Image.Resampling.LANCZOS).convert("RGBA")
            except Exception:
                av_img = Image.new("RGBA", (av_size, av_size), (0, 200, 255, 255))
        else:
            av_img = Image.new("RGBA", (av_size, av_size), (0, 200, 255, 255))

        mask = Image.new("L", (av_size, av_size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, av_size, av_size), fill=255)
        card.paste(av_img, (ax, ay), mask)

        # Progress Bar dimensions
        bar_x = 135
        bar_w = width - bar_x - 30
        bar_h = 8
        bar_y = y_offset + 52

        # Name (Above bar, left aligned)
        draw.text((bar_x, bar_y - 6), str(row["name"]), fill=custom_name_color, font=font_name, anchor="ld")

        # Level & XP (Above bar, right aligned)
        if "level" in row:
            draw.text((bar_x + bar_w, bar_y - 25), f"Lvl {row['level']}", fill=(255, 255, 255), font=font_level, anchor="rd")
            draw.text((bar_x + bar_w, bar_y - 6), row["progress_text"], fill=custom_bar_color, font=font_small, anchor="rd")
        else:
            draw.text((bar_x + bar_w, bar_y - 25), t("leveling.card.hours", loc, hours=row.get('voice_hrs', '0')), fill=(255, 255, 255), font=font_level, anchor="rd")
            draw.text((bar_x + bar_w, bar_y - 6), row["progress_text"], fill=custom_bar_color, font=font_small, anchor="rd")

        # Draw Progress Bar
        draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], radius=4, fill=(63, 63, 70, 255))

        if row.get("ratio", 0) > 0:
            fill_w = int(bar_w * min(row["ratio"], 1.0))
            if fill_w > 0:
                draw.rounded_rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + bar_h], radius=4, fill=custom_bar_color)

        y_offset += row_height

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    buf.seek(0)
    return buf

def _render_rank_card_sync(member, guild_id: str, xp: int, level: int, rank_pos: int, avatar_bytes, global_prof, loc: str = "tr", voice_minutes: int = 0, message_count: int = 0) -> io.BytesIO:
    """Rank card rendering (sync) — extracted verbatim from the `rank` command."""
    needed = _get_xp_needed(level)
    # bar_color: XP bar + level text (fallback to old color_hex)
    bar_hex = (
        (global_prof["bar_color"] if global_prof and global_prof["bar_color"] else None)
        or (global_prof["color_hex"] if global_prof and global_prof["color_hex"] else None)
        or "#10B981"
    )
    border_hex = (global_prof["border_color"] if global_prof and global_prof["border_color"] else "#00C8FF")
    bwidth = int(global_prof["border_width"] if global_prof and global_prof["border_width"] else 6)
    ov_opacity = int(global_prof["overlay_opacity"] if global_prof and global_prof["overlay_opacity"] else 60)
    name_hex = (global_prof["name_color"] if global_prof and global_prof["name_color"] else "#FFFFFF")
    blur_amount = int(global_prof["blur_amount"] if global_prof and global_prof["blur_amount"] else 0)

    def _hex_to_rgb(h, fallback=(16, 185, 129)):
        try:
            c = h.lstrip("#")
            return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
        except Exception:
            return fallback

    primary_color = _hex_to_rgb(bar_hex)
    border_color = _hex_to_rgb(border_hex, (0, 200, 255))
    name_color = _hex_to_rgb(name_hex, (255, 255, 255))

    width, height = 900, 250

    # Load Background
    bg_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "foxy-bg")
    bg_path = os.path.join(bg_dir, f"{member.id}.png")
    if os.path.exists(bg_path):
        try:
            card = Image.open(bg_path).convert("RGBA")
            if card.size != (width, height):
                card = ImageOps.fit(card, (width, height), method=Image.Resampling.LANCZOS)
            if blur_amount > 0:
                card = card.filter(ImageFilter.GaussianBlur(radius=blur_amount))
        except Exception as e:
            log.error(f"Failed to load banner for {member.id}: {e}")
            card = Image.new("RGBA", (width, height), (15, 23, 42, 255))
    else:
        card = Image.new("RGBA", (width, height), (15, 23, 42, 255))

    draw = ImageDraw.Draw(card)

    # Dark overlay
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, int(ov_opacity * 2.55)))
    card = Image.alpha_composite(card, overlay)
    draw = ImageDraw.Draw(card)

    # Avatar
    av_size = 180
    if avatar_bytes:
        av_img = Image.open(io.BytesIO(avatar_bytes)).resize(
            (av_size, av_size), Image.Resampling.LANCZOS
        ).convert("RGBA")
    else:
        av_img = Image.new("RGBA", (av_size, av_size), (0, 200, 255, 255))

    mask = Image.new("L", (av_size, av_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, av_size, av_size), fill=255)
    ax, ay = 35, (height - av_size) // 2
    card.paste(av_img, (ax, ay), mask)
    draw.ellipse(
        (ax - bwidth - 1, ay - bwidth - 1, ax + av_size + bwidth + 1, ay + av_size + bwidth + 1),
        outline=(*border_color, 255), width=bwidth,
    )

    # Fonts
    try:
        font_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Data", "fonts")
        font_name = ImageFont.truetype(os.path.join(font_dir, "Roboto-Bold.ttf"), 57)
        font_lvl = ImageFont.truetype(os.path.join(font_dir, "Roboto-Bold.ttf"), 45)
        font_xp = ImageFont.truetype(os.path.join(font_dir, "Roboto-Medium.ttf"), 24)
    except Exception as e:
        log.error(f"Font load error: {e}")
        font_name = font_lvl = font_xp = ImageFont.load_default()

    draw.text((250, 40), member.display_name, fill=(*name_color, 255), font=font_name)
    draw.text((width - 60, 40), f"Lvl {level}  |  #{rank_pos}", fill=(*primary_color, 255), font=font_lvl, anchor="ra")

    bar_x, bar_y = 250, 150
    bar_w, bar_h = 600, 30
    draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], radius=15, fill=(30, 41, 59, 200))

    ratio = xp / needed if needed > 0 else 0
    ratio = min(max(ratio, 0.0), 1.0)
    fill_w = int(bar_w * ratio)

    if fill_w > 0:
        draw.rounded_rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + bar_h], radius=15, fill=(*primary_color, 255))

    draw.text((bar_x + bar_w, bar_y - 30), f"{xp} / {needed} XP", fill=(200, 200, 200), font=font_xp, anchor="ra")

    # Progress percent (left of the XP numbers) + voice/message line under the bar.
    percent = int(ratio * 100)
    draw.text((bar_x, bar_y - 30), t("leveling.card.progress_percent", loc, percent=_fmt_num(percent, loc)), fill=(200, 200, 200), font=font_xp, anchor="la")
    if voice_minutes or message_count:
        draw.text(
            (bar_x, bar_y + bar_h + 14),
            t("leveling.card.voice_messages_line", loc, voice=format_voice_duration(voice_minutes, loc).strip("`"), messages=_fmt_num(message_count, loc)),
            fill=(200, 200, 200), font=font_xp, anchor="la",
        )

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    buf.seek(0)
    return buf


class Leveling(commands.Cog):
    category = "Gelişim ve Ekonomi"
    category_emoji = "⭐"
    """
    State-of-the-art server-scoped leveling cog with Pillow rank card rendering.
    Optimized with RAM caching and O(log N) rank counting.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Gelişim ve Ekonomi"
        self.category_emoji = "⭐"
        self.bot = bot

        # In-memory cooldown: user_id_str -> last_xp_time
        self._xp_cd: dict[str, float] = {}

        # Voice tracking: user_id -> (guild_id, join_time)
        self.voice_sessions: dict[int, tuple[int, float]] = {}

        # RAM Caches
        self.ignored_channels: set[str] = set() # "guild_id:channel_id"
        self.level_rewards: dict[str, dict[int, int]] = {} # guild_id -> {level: role_id}
        self.level_settings: dict[str, dict] = {} # guild_id -> {"channel_id": int, "min_xp": int, "max_xp": int}
        self.level_multipliers: dict[str, dict[int, float]] = {} # guild_id -> {role_id: multiplier}
        self._level_settings_refreshed_at: dict[str, float] = {} # guild_id -> last DB refresh epoch

    async def cog_load(self):
        self.cleanup_xp_cd.start()
        self.sync_voice_times.start()
        # Initial Cache Load
        await self._ensure_level_tables()
        await self._load_caches()

    async def cog_unload(self):
        self.cleanup_xp_cd.cancel()
        self.sync_voice_times.cancel()

    @tasks.loop(minutes=10)
    async def cleanup_xp_cd(self):
        now = time.time()
        for k in list(self._xp_cd.keys()):
            if now - self._xp_cd[k] > 60:
                del self._xp_cd[k]

    @property
    def db(self):
        return self.bot.db

    async def _ctx_loc(self, ctx, user_id=None, guild_id=None) -> str:
        """Resolve the effective locale for a command context (call after defer)."""
        if user_id is None:
            user_id = getattr(getattr(ctx, "author", None), "id", None)
        if guild_id is None:
            guild = getattr(ctx, "guild", None)
            guild_id = getattr(guild, "id", None)
        return await _resolve_loc(
            getattr(self.bot, "db", None),
            user_id=user_id,
            guild_id=guild_id,
            interaction=getattr(ctx, "interaction", None),
        )

    # ── DB & Cache Helpers ────────────────────────────────────────────────────────────

    async def _ensure_level_tables(self) -> None:
        pass

    async def _load_caches(self):
        # Ignores
        ignores = await self.db.fetchall("SELECT guild_id, channel_id FROM level_ignores")
        self.ignored_channels = {f"{r['guild_id']}:{r['channel_id']}" for r in ignores}

        # Rewards
        rewards = await self.db.fetchall("SELECT guild_id, level, role_id FROM level_rewards")
        self.level_rewards.clear()
        for r in rewards:
            gid = r["guild_id"]
            if gid not in self.level_rewards:
                self.level_rewards[gid] = {}
            self.level_rewards[gid][r["level"]] = int(r["role_id"])

        # Settings
        settings = await self.db.fetchall("SELECT guild_id, level_channel_id, min_xp, max_xp FROM level_settings")
        self.level_settings.clear()
        for r in settings:
            self.level_settings[r["guild_id"]] = {
                "channel_id": int(r["level_channel_id"]) if r["level_channel_id"] else None,
                "min_xp": r["min_xp"],
                "max_xp": r["max_xp"]
            }

        # Multipliers
        multipliers = await self.db.fetchall("SELECT guild_id, role_id, multiplier FROM level_multipliers")
        self.level_multipliers.clear()
        for r in multipliers:
            gid = r["guild_id"]
            if gid not in self.level_multipliers:
                self.level_multipliers[gid] = {}
            self.level_multipliers[gid][int(r["role_id"])] = float(r["multiplier"])

        # The full load above is fresh as of now; stamp the TTL cache so
        # the per-guild refresh does not re-read right away.
        stamps = getattr(self, "_level_settings_refreshed_at", None)
        if stamps is None:
            stamps = self._level_settings_refreshed_at = {}
        _now = time.time()
        for _gid in set(self.level_settings) | set(self.level_multipliers) | {
            entry.split(":", 1)[0] for entry in self.ignored_channels
        }:
            stamps[_gid] = _now

    async def _refresh_level_guild_cache(self, guild_id_str: str) -> None:
        """Re-read one guild's leveling settings caches from the DB (TTL-guarded).

        Web/setup-panel writes bypass this cog's in-memory caches, so
        ``level_settings``/``level_ignores``/``level_multipliers`` for
        the guild are refreshed here at most once per
        LEVEL_SETTINGS_CACHE_TTL_SECONDS. DBs without
        ``get_level_settings`` keep the cache-only behaviour; a failed
        read keeps the stale cache (and the stamp, so a broken DB is
        not retried on every message).
        """
        stamps = getattr(self, "_level_settings_refreshed_at", None)
        if stamps is None:
            stamps = self._level_settings_refreshed_at = {}
        now = time.time()
        if now - stamps.get(guild_id_str, 0.0) < LEVEL_SETTINGS_CACHE_TTL_SECONDS:
            return
        stamps[guild_id_str] = now
        _get = getattr(self.db, "get_level_settings", None)
        if _get is None:
            return
        try:
            settings = await _get(guild_id_str)
        except Exception:
            log.warning(
                "level settings cache refresh failed: guild_id=%s",
                guild_id_str, exc_info=True,
            )
            return
        if not settings:
            return
        channel_id = settings.get("channel_id")
        try:
            channel_val = int(channel_id) if channel_id else None
        except (TypeError, ValueError):
            channel_val = None
        self.level_settings[guild_id_str] = {
            "channel_id": channel_val,
            "min_xp": settings.get("min_xp"),
            "max_xp": settings.get("max_xp"),
        }
        prefix = f"{guild_id_str}:"
        self.ignored_channels = {
            entry for entry in self.ignored_channels if not entry.startswith(prefix)
        } | {f"{prefix}{c}" for c in settings.get("ignored_channel_ids") or []}
        multipliers: dict[int, float] = {}
        for item in settings.get("multipliers") or []:
            if isinstance(item, dict):
                role_id, value = item.get("role_id"), item.get("multiplier")
            else:
                try:
                    role_id, value = item[0], item[1]
                except (KeyError, IndexError, TypeError):
                    continue
            try:
                multipliers[int(role_id)] = float(value)
            except (TypeError, ValueError):
                continue
        if multipliers:
            self.level_multipliers[guild_id_str] = multipliers
        else:
            self.level_multipliers.pop(guild_id_str, None)

    def _get_setting(self, guild_id: str, key: str, default):
        if guild_id in self.level_settings and key in self.level_settings[guild_id]:
            val = self.level_settings[guild_id][key]
            if val is not None:
                return val
        return default

    async def _apply_xp_delta(self, guild_id: str, user_id: str, delta: int) -> tuple[int, int] | None:
        """Manually add/remove XP — the old `level add`/`level remove` semantics.

        delta>0: creates the profile when missing. delta<0: returns None when
        missing. Returns: (new_xp, new_level).
        """
        if delta > 0:
            await self.db.execute(
                "INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)",
                user_id, guild_id,
            )
        profile = await self.db.fetchone(
            "SELECT xp, level FROM levels WHERE user_id = ? AND guild_id = ?", user_id, guild_id
        )
        if not profile:
            return None
        new_xp, new_level = compute_xp_after(profile["xp"], profile["level"], delta)
        await self.db.execute(
            "UPDATE levels SET xp = ?, level = ? WHERE user_id = ? AND guild_id = ?",
            new_xp, new_level, user_id, guild_id,
        )
        return new_xp, new_level

    async def _fetch_rank_data(self, user_id: str, guild_id: str) -> tuple[int, int, int]:
        """(xp, level, rank_pos) — the `rank` command UPSERT + O(log N) rank query."""
        await self.db.execute(
            "INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)",
            user_id, guild_id,
        )
        profile = await self.db.fetchone(
            "SELECT xp, level FROM levels WHERE user_id = ? AND guild_id = ?",
            user_id, guild_id,
        )
        xp, level = profile["xp"], profile["level"]
        rank_row = await self.db.fetchone(
            "SELECT COUNT(*) as rank FROM levels WHERE guild_id = ? AND (level > ? OR (level = ? AND xp > ?))",
            guild_id, level, level, xp,
        )
        return xp, level, rank_row["rank"] + 1

    async def _fetch_rank_extras(self, user_id: str, guild_id: str) -> dict:
        """Extra rank-embed stats from existing `levels` columns (no schema change).

        Returns total voice minutes, message count and the guild's top-5 rows
        (level desc, xp desc). DBs/fakes missing a column degrade to
        zeros/empty instead of breaking `/rank` — the card still renders.
        """
        extras = {"voice_minutes": 0, "message_count": 0, "top": []}
        try:
            row = await self.db.fetchone(
                "SELECT voice_time, message_count FROM levels WHERE user_id = ? AND guild_id = ?",
                user_id, guild_id,
            )
            if row:
                extras["voice_minutes"] = int(_row_get(row, "voice_time", 0) or 0)
                extras["message_count"] = int(_row_get(row, "message_count", 0) or 0)
        except Exception:
            log.warning("rank extras: voice/message lookup failed for user_id=%s guild_id=%s", user_id, guild_id, exc_info=True)
        try:
            rows = await self.db.fetchall(
                "SELECT user_id, level, xp FROM levels WHERE guild_id = ? ORDER BY level DESC, xp DESC LIMIT 5",
                guild_id,
            )
            extras["top"] = list(rows or [])
        except Exception:
            log.warning("rank extras: top-5 lookup failed for guild_id=%s", guild_id, exc_info=True)
        return extras

    async def _set_rank_color(self, user_id: str, hex_code: str) -> None:
        await self.db.execute(
            "INSERT INTO global_profiles (user_id, color_hex) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET color_hex=excluded.color_hex",
            user_id, hex_code,
        )

    async def _create_rank_bg_token(self, user_id: str) -> str:
        """The old `level rank_bg` token SQL (including expired/old token cleanup)."""
        token = str(uuid.uuid4())
        expires_at = int(time.time()) + 900  # 15 mins
        await self.db.execute(
            "DELETE FROM upload_tokens WHERE expires_at < :1 OR user_id = :2",
            int(time.time()), user_id,
        )
        await self.db.execute(
            "INSERT INTO upload_tokens (token, user_id, expires_at) VALUES (:1, :2, :3)",
            token, user_id, expires_at,
        )
        return token

    async def _render_rank_card(self, member, guild_id: str, xp: int, level: int, rank_pos: int, voice_minutes: int = 0, message_count: int = 0, loc: str = "tr"):
        """Rank card PNG BytesIO. None without Pillow (caller uses the embed fallback)."""
        if not _PILLOW:
            return None
        global_prof = await self.db.fetchone(
            "SELECT color_hex, bar_color, border_color, border_width, overlay_opacity, name_color, blur_amount FROM global_profiles WHERE user_id = ?",
            str(member.id),
        )
        avatar_bytes = None
        try:
            avatar_bytes = await member.display_avatar.replace(size=256, static_format="png").read()
        except Exception:
            pass
        return await asyncio.to_thread(
            _render_rank_card_sync, member, guild_id, xp, level, rank_pos, avatar_bytes, global_prof, loc, voice_minutes, message_count
        )

    async def add_xp(self, member: discord.Member, xp_gain: int, is_voice: bool = False, voice_minutes: int = 0, fallback_channel: discord.TextChannel = None) -> None:
        user_id_str = str(member.id)
        guild_id_str = str(member.guild.id)

        # TTL-guarded refresh (no-op on the message path right after
        # on_message's own refresh; covers voice/manual XP adds).
        await self._refresh_level_guild_cache(guild_id_str)

        # Apply Role Multipliers (Stacking) if not applied before
        total_multiplier = 1.0
        if guild_id_str in self.level_multipliers and hasattr(member, "roles"):
            for role in member.roles:
                if role.id in self.level_multipliers[guild_id_str]:
                    total_multiplier *= self.level_multipliers[guild_id_str][role.id]

        xp_gain = int(xp_gain * total_multiplier)

        # To avoid extra queries, first insert if not exists
        await self.db.execute(
            "INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)",
            user_id_str, guild_id_str
        )

        if is_voice:
            await self.db.execute(
                "UPDATE levels SET xp = xp + ?, voice_time = voice_time + ? WHERE user_id = ? AND guild_id = ?",
                xp_gain, voice_minutes, user_id_str, guild_id_str
            )
        else:
            await self.db.execute(
                "UPDATE levels SET xp = xp + ?, message_count = message_count + 1 WHERE user_id = ? AND guild_id = ?",
                xp_gain, user_id_str, guild_id_str
            )

        profile = await self.db.fetchone(
            "SELECT xp, level FROM levels WHERE user_id = ? AND guild_id = ?",
            user_id_str, guild_id_str
        )
        if not profile: return

        new_xp = profile["xp"]
        level = profile["level"]
        needed = _get_xp_needed(level)

        if new_xp >= needed:
            # Level up!
            new_level = level + 1
            leftover_xp = new_xp - needed

            await self.db.execute(
                "UPDATE levels SET xp = ?, level = ? WHERE user_id = ? AND guild_id = ?",
                leftover_xp, new_level, user_id_str, guild_id_str
            )

            # Logic flows: emit level_up next to the level write (never
            # breaks leveling; the flow cog swallows its own errors).
            try:
                from Commands.flows import emit_flow_event

                await emit_flow_event(
                    self.bot, "level_up", member.guild, member,
                    fallback_channel, level=new_level, old_level=level,
                )
            except Exception:
                log.exception("flows: level_up emission failed (leveling unaffected)")

            channel_id = self._get_setting(guild_id_str, "channel_id", None)
            target_channel = None
            if channel_id:
                target_channel = member.guild.get_channel(channel_id)

            if not target_channel and not is_voice and fallback_channel:
                target_channel = fallback_channel

            if target_channel:
                loc = await _resolve_loc(self.db, user_id=member.id, guild_id=member.guild.id)
                try:
                    # Generate Image
                    avatar_bytes = None
                    try:
                        avatar_bytes = await member.display_avatar.replace(size=256, static_format="png").read()
                    except Exception:
                        pass

                    buf = await asyncio.to_thread(
                        _generate_levelup_card_sync,
                        member.display_name,
                        avatar_bytes,
                        new_level,
                        str(member.id),
                        loc,
                    )

                    if buf:
                        await target_channel.send(
                            content=t("leveling.levelup.announced", loc, mention=member.mention, level=_fmt_num(new_level, loc)),
                            file=discord.File(buf, filename="levelup.png")
                        )
                    else:
                        # Fallback if Pillow is disabled
                        embed = discord.Embed(
                            title=t("leveling.levelup.embed_title", loc),
                            description=t("leveling.levelup.embed_body", loc, mention=member.mention, level=_fmt_num(new_level, loc)),
                            color=discord.Color.green(),
                        )
                        await target_channel.send(content=member.mention, embed=embed)
                except Exception as e:
                    log.error(f"Level up message failed: {e}")

            # Web (PUT /api/level-rewards) and setup-panel writes land in
            # the DB without touching this cog's cache, so refresh this
            # guild's rewards on level-up (rare) before granting. DBs
            # without get_level_rewards keep the cache-only behaviour.
            _get_level_rewards = getattr(self.db, "get_level_rewards", None)
            if _get_level_rewards is not None:
                try:
                    _rows = await _get_level_rewards(guild_id_str)
                    self.level_rewards[guild_id_str] = {
                        int(lvl): int(rid) for lvl, rid in (_rows or [])
                    }
                except Exception:
                    log.warning(
                        "level reward cache refresh failed: guild_id=%s",
                        guild_id_str, exc_info=True,
                    )

            # Per-guild reward mode (web PUT /api/level-rewards `mode`,
            # Discord setup toggle): 'stack' (historical: roles
            # accumulate) or 'sequential' (only the current rank's role
            # stays). Grant is rare, so read it directly here like the
            # rewards refresh above; DBs without the accessor, a failed
            # read, or an unknown value all fall back to 'stack'.
            # Level-down/revoke has no hook here: sequential only
            # reconciles at the next level-up grant.
            _reward_mode = "stack"
            _get_reward_mode = getattr(self.db, "get_level_reward_mode", None)
            if _get_reward_mode is not None:
                try:
                    _mode_value = await _get_reward_mode(guild_id_str)
                    if _mode_value in ("stack", "sequential"):
                        _reward_mode = _mode_value
                except Exception:
                    log.warning(
                        "level reward mode read failed: guild_id=%s",
                        guild_id_str, exc_info=True,
                    )

            if guild_id_str in self.level_rewards and new_level in self.level_rewards[guild_id_str]:
                role_id = self.level_rewards[guild_id_str][new_level]
                role = member.guild.get_role(role_id)
                if role:
                    _granted = False
                    try:
                        await member.add_roles(role, reason="Level role reward")
                        _granted = True
                    except Exception:
                        log.warning(
                            "level reward role failed: guild_id=%s member_id=%s role_id=%s",
                            guild_id_str, user_id_str, role_id, exc_info=True,
                        )
                        # Visible trace: the failure must not stay log-only.
                        _notify_ch = target_channel or fallback_channel
                        if _notify_ch:
                            try:
                                _grant_loc = await _resolve_loc(
                                    self.db, user_id=member.id, guild_id=member.guild.id
                                )
                                await _notify_ch.send(t(
                                    "leveling.reward.grant_failed_msg", _grant_loc,
                                    member=member.mention, role=role.mention,
                                ))
                            except Exception:
                                log.exception(
                                    "level reward grant failure notice failed: guild_id=%s member_id=%s role_id=%s",
                                    guild_id_str, user_id_str, role_id,
                                )
                    # Sequential: only after the new role actually
                    # landed (a failed grant keeps the previous role).
                    # Removes only this guild's OTHER reward roles the
                    # member holds -- never unrelated roles.
                    if _granted and _reward_mode == "sequential":
                        await self._remove_other_level_reward_roles(
                            member,
                            set(self.level_rewards[guild_id_str].values()),
                            role_id,
                        )

    async def _remove_other_level_reward_roles(self, member, reward_role_ids, keep_role_id) -> list:
        """Sequential mode: drop the member's other level-reward roles.

        Only roles in ``reward_role_ids`` (this guild's reward set,
        minus the just-granted ``keep_role_id``) that the member
        currently holds are touched. @everyone (id == guild id),
        managed roles, and roles at/above the bot's top role are
        skipped (the same hierarchy guard as the save paths); a
        removal failure is logged and skipped, never raised -- the
        member then simply keeps both roles until a later grant.
        Returns the removed role ids.
        """
        removed = []
        guild_id = getattr(getattr(member, "guild", None), "id", None)
        for held in list(getattr(member, "roles", None) or []):
            held_id = getattr(held, "id", None)
            if held_id is None or held_id == keep_role_id:
                continue
            if held_id not in reward_role_ids:
                continue
            if guild_id is not None and held_id == guild_id:
                continue
            if getattr(held, "managed", False):
                continue
            if _role_above_bot(member.guild, held):
                log.warning(
                    "level reward sequential removal skipped (role at/above bot): guild_id=%s member_id=%s role_id=%s",
                    guild_id, getattr(member, "id", None), held_id,
                )
                continue
            try:
                await member.remove_roles(held, reason="Level role reward (sequential)")
                removed.append(held_id)
            except Exception:
                log.warning(
                    "level reward sequential removal failed: guild_id=%s member_id=%s role_id=%s",
                    guild_id, getattr(member, "id", None), held_id, exc_info=True,
                )
        return removed

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return

        guild_id_str = str(message.guild.id)

        # Pick up web/setup-panel settings writes (TTL-guarded) before
        # the ignored-channel check reads the cache.
        await self._refresh_level_guild_cache(guild_id_str)

        if f"{guild_id_str}:{message.channel.id}" in self.ignored_channels:
            return

        u_key = f"{guild_id_str}:{message.author.id}"
        now = time.time()
        if now - self._xp_cd.get(u_key, 0.0) < 60:
            return
        self._xp_cd[u_key] = now

        min_xp = self._get_setting(guild_id_str, "min_xp", 15)
        max_xp = self._get_setting(guild_id_str, "max_xp", 25)
        if max_xp < min_xp: max_xp = min_xp
        base_xp = random.randint(min_xp, max_xp)

        # Use helper. Helper handles multiplier.
        await self.add_xp(message.author, base_xp, is_voice=False, fallback_channel=message.channel)

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState) -> None:
        if member.bot or not member.guild:
            return

        # Is user eligible for voice XP?
        # Must not be AFK channel. If deafened, must be streaming/video.
        def is_eligible(vs: discord.VoiceState) -> bool:
            if not vs.channel or vs.afk:
                return False
            if vs.self_deaf or vs.deaf:
                if not (vs.self_stream or vs.self_video):
                    return False
            return True

        before_elig = is_eligible(before)
        after_elig = is_eligible(after)

        if after_elig and not before_elig:
            # Started session
            self.voice_sessions[member.id] = (member.guild.id, time.time())
        elif before_elig and not after_elig:
            # Ended session
            session = self.voice_sessions.pop(member.id, None)
            if session:
                guild_id, start_time = session
                duration_mins = int((time.time() - start_time) / 60)
                if duration_mins > 0:
                    # 1 min = 1 XP
                    await self.add_xp(member, duration_mins, is_voice=True, voice_minutes=duration_mins)

    @tasks.loop(minutes=60)
    async def sync_voice_times(self) -> None:
        """Saves current voice sessions periodically without ending them."""
        now = time.time()
        for member_id, session in list(self.voice_sessions.items()):
            guild_id, start_time = session
            duration_mins = int((now - start_time) / 60)
            if duration_mins > 0:
                guild = self.bot.get_guild(guild_id)
                if guild:
                    member = guild.get_member(member_id)
                    if member:
                        await self.add_xp(member, duration_mins, is_voice=True, voice_minutes=duration_mins)
                        # Reset start time
                        self.voice_sessions[member_id] = (guild_id, now)


    # ── Rank Card ─────────────────────────────────────────────────────────────

    @commands.hybrid_command(name="rank", description=app_commands.locale_str("cmd.rank.help"))
    @commands.guild_only()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @kumiho_check("public")
    @app_commands.describe(member=app_commands.locale_str("leveling.rank.param_member"))
    async def rank(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Shows a member's level card.

**Usage:** `{prefix}rank [@member]` • `/rank [@member]`"""
        await ctx.defer(ephemeral=False)
        loc = await self._ctx_loc(ctx)
        member = member or ctx.author
        if member.bot:
            _usage = t("leveling.rank.usage_line", loc,
                       prefix="/" if ctx.interaction is not None else (getattr(ctx, "prefix", None) or "f."))
            return await _level_send(ctx, ephemeral=False, embed=_err(
                t("leveling.rank.bot_title", loc),
                t("leveling.rank.bot_body", loc) + f"\n\n{_usage}",
                "/rank",
            ))

        xp, level, rank_pos = await self._fetch_rank_data(str(member.id), str(ctx.guild.id))
        extras = await self._fetch_rank_extras(str(member.id), str(ctx.guild.id))
        top_entries = resolve_top_entries(ctx.guild, extras["top"], loc, self_user_id=member.id)

        buf = await self._render_rank_card(
            member, str(ctx.guild.id), xp, level, rank_pos,
            voice_minutes=extras["voice_minutes"], message_count=extras["message_count"], loc=loc,
        )
        filename = f"rank-{member.id}.png"
        embed = build_rank_embed(
            member, xp, level, rank_pos,
            voice_minutes=extras["voice_minutes"], message_count=extras["message_count"],
            top_entries=top_entries, loc=loc,
            image_filename=filename if buf is not None else None,
        )
        if buf is None:
            return await _level_send(ctx, ephemeral=False, embed=embed)

        await _level_send(ctx, ephemeral=False, embed=embed, file=discord.File(buf, filename=filename))

    # ── Level Settings ────────────────────────────────────────────────────────

    @commands.hybrid_group(name="level", invoke_without_command=True, description=app_commands.locale_str("cmd.level.help"))
    @commands.guild_only()
    async def level_group(self, ctx: commands.Context) -> None:
        """Open the setup panel for admins; the member rank panel for regular members.

**Usage:** `{prefix}level` • `/level`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        is_admin = bool(ctx.author.guild_permissions.administrator)
        if not is_admin:
            embed = (
                EmbedBuilder(
                    title=t("leveling.panel.member_title", loc),
                    description=t("leveling.panel.member_body", loc),
                    color=discord.Color.blurple(),
                )
                .set_footer(t("leveling.panel.member_footer", loc))
                .set_timestamp()
                .build()
            )
            return await _level_send(ctx, ephemeral=True, embed=embed, view=RankPanelView(self, ctx.author.id, is_admin, loc=loc))
        from Commands.administration.setup import LevelSetupView, with_save_hint
        embed = (
            EmbedBuilder(
                title=t("leveling.panel.admin_title", loc),
                description=t("leveling.panel.admin_body", loc),
                color=discord.Color.blurple(),
            )
            .set_footer("Kumiho • /level")
            .set_timestamp()
            .build()
        )
        await _level_send(ctx, ephemeral=True, embed=with_save_hint(embed, loc), view=LevelSetupView(self.bot, loc=loc))

    # REWARDS
    @level_group.command(name="reward_add", aliases=["add_reward", "reward"], description=app_commands.locale_str("cmd.level-reward_add.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        level=app_commands.locale_str("leveling.reward.param_level"),
        role=app_commands.locale_str("leveling.reward.param_role"),
    )
    async def level_reward_add(
        self, ctx: commands.Context, level: int = None, role: discord.Role = None
    ) -> None:
        """Defines a role reward for a level.

**Usage:** `{prefix}level reward_add <level> <@role>` • `/level reward_add level:<level> role:<@role>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if level is None or not role:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.reward.missing_title", loc),
                t("leveling.reward.missing_body_add", loc),
                "/level reward_add",
            ))
        if level < 0:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.reward.invalid_level_title", loc),
                t("leveling.reward.invalid_level_body", loc),
                "/level reward_add",
            ))
        if _role_above_bot(ctx.guild, role):
            log.warning(
                "level reward role above bot, save rejected: guild_id=%s role_id=%s bot_top_position=%s role_position=%s",
                ctx.guild.id, role.id,
                getattr(getattr(ctx.guild.me, "top_role", None), "position", None),
                getattr(role, "position", None),
            )
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.reward.above_bot_title", loc),
                t("leveling.reward.above_bot_body", loc, role=role.mention),
                "/level reward_add",
            ))
        await self.db.execute(
            "INSERT OR REPLACE INTO level_rewards (guild_id, level, role_id) VALUES (?, ?, ?)",
            str(ctx.guild.id), level, str(role.id),
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.reward.added_title", loc),
            t("leveling.reward.added_body", loc, level=_fmt_num(level, loc), role=role.mention),
            "/level reward_add",
        ))

    @level_group.command(name="reward_remove", aliases=["remove_reward"], description=app_commands.locale_str("cmd.level-reward_remove.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(level=app_commands.locale_str("leveling.reward.param_level_remove"))
    async def level_reward_remove(self, ctx: commands.Context, level: int = None) -> None:
        """Removes a level's role reward.

**Usage:** `{prefix}level reward_remove <level>` • `/level reward_remove level:<level>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if level is None:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.reward.missing_title", loc),
                t("leveling.reward.missing_body_remove", loc),
                "/level reward_remove",
            ))
        await self.db.execute(
            "DELETE FROM level_rewards WHERE guild_id=? AND level=?",
            str(ctx.guild.id), level,
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.reward.removed_title", loc),
            t("leveling.reward.removed_body", loc, level=_fmt_num(level, loc)),
            "/level reward_remove",
        ))

    @level_group.command(name="reward_list", aliases=["rewards"], description=app_commands.locale_str("cmd.level-reward_list.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def level_reward_list(self, ctx: commands.Context) -> None:
        """Lists the defined level role rewards.

**Usage:** `{prefix}level reward_list` • `/level reward_list`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        rows = await self.db.fetchall(
            "SELECT level, role_id FROM level_rewards WHERE guild_id=? ORDER BY level ASC",
            str(ctx.guild.id),
        )
        if not rows:
            return await _level_send(ctx, ephemeral=True, embed=_neutral(
                t("leveling.reward.none_title", loc),
                t("leveling.reward.none_body", loc),
                "/level reward_list",
            ))
        desc = ""
        for row in rows:
            role = ctx.guild.get_role(int(row["role_id"]))
            role_text = role.mention if role else t("leveling.reward.id_text", loc, role_id=row['role_id'])
            desc += t("leveling.reward.list_row", loc, level=_fmt_num(row['level'], loc), role=role_text)
        embed = _info(t("leveling.reward.list_title", loc), desc, "/level reward_list")
        await _level_send(ctx, ephemeral=True, embed=embed)

    # MULTIPLIERS
    @level_group.command(name="multiplier_add", description=app_commands.locale_str("cmd.level-multiplier_add.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        role=app_commands.locale_str("leveling.multiplier.param_role"),
        multiplier=app_commands.locale_str("leveling.multiplier.param_multiplier"),
    )
    async def level_multiplier_add(self, ctx: commands.Context, role: discord.Role, multiplier: float):
        """Adds an XP multiplier to a role.

**Usage:** `{prefix}level multiplier_add <@role> <multiplier>` • `/level multiplier_add role:<@role> multiplier:<multiplier>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if multiplier <= 0:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.multiplier.invalid_title", loc),
                t("leveling.multiplier.invalid_body", loc),
                "/level multiplier_add",
            ))

        await self.db.execute(
            "INSERT INTO level_multipliers (guild_id, role_id, multiplier) VALUES (?, ?, ?) ON CONFLICT(guild_id, role_id) DO UPDATE SET multiplier=excluded.multiplier",
            str(ctx.guild.id), str(role.id), float(multiplier)
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.multiplier.set_title", loc),
            t("leveling.multiplier.set_body", loc, role=role.mention, multiplier=multiplier),
            "/level multiplier_add",
        ))

    @level_group.command(name="multiplier_remove", description=app_commands.locale_str("cmd.level-multiplier_remove.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(role=app_commands.locale_str("leveling.multiplier.param_role_remove"))
    async def level_multiplier_remove(self, ctx: commands.Context, role: discord.Role):
        """Removes a role's XP multiplier.

**Usage:** `{prefix}level multiplier_remove <@role>` • `/level multiplier_remove role:<@role>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        await self.db.execute(
            "DELETE FROM level_multipliers WHERE guild_id=? AND role_id=?",
            str(ctx.guild.id), str(role.id)
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.multiplier.removed_title", loc),
            t("leveling.multiplier.removed_body", loc, role=role.name),
            "/level multiplier_remove",
        ))

    @level_group.command(name="multiplier_list", description=app_commands.locale_str("cmd.level-multiplier_list.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def level_multiplier_list(self, ctx: commands.Context):
        """Lists the defined XP multipliers.

**Usage:** `{prefix}level multiplier_list` • `/level multiplier_list`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        rows = await self.db.fetchall(
            "SELECT role_id, multiplier FROM level_multipliers WHERE guild_id=? ORDER BY multiplier DESC",
            str(ctx.guild.id)
        )
        if not rows:
            return await _level_send(ctx, ephemeral=True, embed=_neutral(
                t("leveling.multiplier.none_title", loc),
                t("leveling.multiplier.none_body", loc),
                "/level multiplier_list",
            ))

        desc = ""
        for row in rows:
            role = ctx.guild.get_role(int(row["role_id"]))
            role_text = role.mention if role else t("leveling.reward.id_text", loc, role_id=row['role_id'])
            desc += t("leveling.multiplier.list_row", loc, role=role_text, multiplier=row['multiplier'])
        embed = _info(t("leveling.multiplier.list_title", loc), desc, "/level multiplier_list")
        await _level_send(ctx, ephemeral=True, embed=embed)

    @commands.command(name="carpanpanel", aliases=["multiplierpanel", "carpan_panel"])
    @kumiho_check("owner")
    async def level_multiplier_remove_panel(self, ctx: commands.Context) -> None:
        """Opens the XP multiplier removal panel (Select instead of typing a role).

**Usage:** `{prefix}carpanpanel`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if not ctx.guild:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.multiplier.server_only_title", loc),
                t("leveling.multiplier.server_only_body", loc),
                "/level multiplier_remove",
            ))
        await _level_send(ctx, ephemeral=True, embed=_info(
            t("leveling.multiplier.panel_title", loc),
            t("leveling.multiplier.panel_body", loc),
            "/level multiplier_remove",
        ), view=MultiplierRemovePanelView(self, ctx.author.id, loc=loc))

    # IGNORES
    @level_group.command(name="ignore_add", aliases=["ignore"], description=app_commands.locale_str("cmd.level-ignore_add.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(channel=app_commands.locale_str("leveling.ignore.param_channel_add"))
    async def level_ignore_add(
        self, ctx: commands.Context, channel: discord.TextChannel = None
    ) -> None:
        """Exempts a channel from XP gain.

**Usage:** `{prefix}level ignore_add [<#channel>]` • `/level ignore_add [channel:<#channel>]`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        channel = channel or ctx.channel
        await self.db.execute(
            "INSERT OR IGNORE INTO level_ignores (guild_id, channel_id) VALUES (?, ?)",
            str(ctx.guild.id), str(channel.id),
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.ignore.added_title", loc),
            t("leveling.ignore.added_body", loc, channel=channel.mention),
            "/level ignore_add",
        ))

    @level_group.command(name="ignore_remove", aliases=["unignore"], description=app_commands.locale_str("cmd.level-ignore_remove.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(channel=app_commands.locale_str("leveling.ignore.param_channel_remove"))
    async def level_ignore_remove(
        self, ctx: commands.Context, channel: discord.TextChannel = None
    ) -> None:
        """Removes a channel's XP exemption.

**Usage:** `{prefix}level ignore_remove [<#channel>]` • `/level ignore_remove [channel:<#channel>]`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        channel = channel or ctx.channel
        await self.db.execute(
            "DELETE FROM level_ignores WHERE guild_id=? AND channel_id=?",
            str(ctx.guild.id), str(channel.id),
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.ignore.removed_title", loc),
            t("leveling.ignore.removed_body", loc, channel=channel.mention),
            "/level ignore_remove",
        ))

    # CHANNEL & XP RATE SETTINGS
    @level_group.command(name="channel_set", description=app_commands.locale_str("cmd.level-channel_set.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(channel=app_commands.locale_str("leveling.channel.param_channel"))
    async def level_channel_set(self, ctx: commands.Context, channel: discord.TextChannel):
        """Set the level-up announcement channel.

**Usage:** `{prefix}level channel_set <#channel>` • `/level channel_set channel:<#channel>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        await self.db.execute(
            "INSERT INTO level_settings (guild_id, level_channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET level_channel_id=excluded.level_channel_id",
            str(ctx.guild.id), str(channel.id)
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.channel.set_title", loc),
            t("leveling.channel.set_body", loc, channel=channel.mention),
            "/level channel_set",
        ))

    @level_group.command(name="channel_remove", description=app_commands.locale_str("cmd.level-channel_remove.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def level_channel_remove(self, ctx: commands.Context):
        """Disable the level-up announcement channel.

**Usage:** `{prefix}level channel_remove` • `/level channel_remove`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        await self.db.execute(
            "UPDATE level_settings SET level_channel_id = NULL WHERE guild_id = ?",
            str(ctx.guild.id)
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.channel.removed_title", loc),
            t("leveling.channel.removed_body", loc),
            "/level channel_remove",
        ))

    @level_group.command(name="xp_rate_set", description=app_commands.locale_str("cmd.level-xp_rate_set.help"))
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(min_xp=app_commands.locale_str("leveling.xp_rate.param_min_xp"), max_xp=app_commands.locale_str("leveling.xp_rate.param_max_xp"))
    async def level_xp_rate_set(self, ctx: commands.Context, min_xp: int, max_xp: int):
        """Set the per-message XP range for the server.

**Usage:** `{prefix}level xp_rate_set <min> <max>` • `/level xp_rate_set min_xp:<min> max_xp:<max>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if min_xp < 0 or max_xp < min_xp:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.xp_rate.invalid_title", loc),
                t("leveling.xp_rate.invalid_body", loc),
                "/level xp_rate_set",
            ))

        await self.db.execute(
            "INSERT INTO level_settings (guild_id, min_xp, max_xp) VALUES (?, ?, ?) ON CONFLICT(guild_id) DO UPDATE SET min_xp=excluded.min_xp, max_xp=excluded.max_xp",
            str(ctx.guild.id), min_xp, max_xp
        )
        await self._load_caches()
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.xp_rate.set_title", loc),
            t("leveling.xp_rate.set_body", loc, min_xp=_fmt_num(min_xp, loc), max_xp=_fmt_num(max_xp, loc)),
            "/level xp_rate_set",
        ))

    # GLOBAL PROFILES (BANNERS & COLORS)
    @level_group.command(name="rank_bg", description=app_commands.locale_str("cmd.rank_bg.help"))
    @kumiho_check("public")
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def level_rank_bg(self, ctx: commands.Context):
        """Creates a temporary link to change your rank background on the web.

**Usage:** `{prefix}level rank_bg` • `/level rank_bg`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        try:
            token = await self._create_rank_bg_token(str(ctx.author.id))
        except Exception as e:
            log.error(f"Failed to generate upload token for {ctx.author.id}: {e}")
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.rank_bg.link_failed_title", loc),
                t("leveling.rank_bg.link_failed_body", loc),
                "/level rank_bg",
            ))

        link = f"https://kyrik.duckdns.org/upload/{token}"
        embed = _info(
            t("leveling.rank_bg.upload_title", loc),
            t("leveling.rank_bg.upload_body", loc),
            "/level rank_bg",
        )

        view = discord.ui.View()
        view.add_item(discord.ui.Button(label=t("leveling.rank_bg.choose_button", loc), url=link, emoji="🖼️"))

        try:
            await ctx.author.send(embed=embed, view=view)
            await _level_send(ctx, ephemeral=True, embed=_ok(
                t("leveling.rank_bg.link_sent_title", loc),
                t("leveling.rank_bg.link_sent_body", loc),
                "/level rank_bg",
            ))
        except discord.Forbidden:
            # DMs closed: NEVER drop the single-use upload link into the channel.
            # On the prefix path ephemeral is dropped, so the link would be
            # visible to everyone (a 60s delete_after does not take the token
            # back either). On slash the followup is ephemeral and only the
            # caller sees it.
            if getattr(ctx, "interaction", None) is not None:
                await _level_send(ctx, ephemeral=True, embed=embed, view=view)
            else:
                await _level_send(ctx, ephemeral=True, embed=_err(
                    t("leveling.rank_bg.dm_failed_title", loc),
                    t("leveling.rank_bg.dm_failed_body", loc),
                    "/level rank_bg",
                ))

    @level_group.command(name="rank_color", description=app_commands.locale_str("cmd.rank_color.help"))
    @kumiho_check("public")
    @app_commands.describe(hex_code=app_commands.locale_str("leveling.rank_color.param_hex_code"))
    async def level_rank_color(self, ctx: commands.Context, hex_code: str):
        """Changes your rank theme color. E.g.: #FF0000

**Usage:** `{prefix}level rank_color <hex_code>` • `/level rank_color hex_code:<hex_code>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        normalized = parse_hex_color(hex_code)
        if normalized is None:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.rank_color.invalid_title", loc),
                t("leveling.rank_color.invalid_body", loc),
                "/level rank_color",
            ))

        await self._set_rank_color(str(ctx.author.id), normalized)
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.rank_color.success_title", loc),
            t("leveling.rank_color.success_body", loc, hex=normalized),
            "/level rank_color",
        ))


    # ── XP Leaderboard ────────────────────────────────────────────────────────

    def _leaderboard_view(self, ctx: commands.Context, rows, lb_type: str, loc: str = "tr") -> "LeaderboardView":
        """Build the leaderboard view: followup on the slash path, ctx.send on the prefix path."""
        interaction = getattr(ctx, "interaction", None)
        if interaction is not None:
            return LeaderboardView(
                ctx, rows, lb_type=lb_type,
                sender=lambda **kw: interaction.followup.send(**{**kw, "ephemeral": False}),
                guild=ctx.guild, author_id=ctx.author.id, ephemeral=False, loc=loc,
            )
        return LeaderboardView(ctx, rows, lb_type=lb_type, loc=loc)

    @commands.hybrid_group(name="leaderboard", invoke_without_command=True, description=app_commands.locale_str("cmd.leaderboard.help"))
    @commands.guild_only()
    async def leaderboard_group(self, ctx: commands.Context) -> None:
        """Show usage for the leaderboard subcommands.

**Usage:** `{prefix}leaderboard xp` • `{prefix}leaderboard voice` • `/leaderboard xp` • `/leaderboard voice`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        await _level_send(ctx, ephemeral=True, embed=_info(
            t("leveling.leaderboard.usage_title", loc),
            t("leveling.leaderboard.usage_body", loc),
            "/leaderboard",
        ))

    @leaderboard_group.command(name="xp", description=app_commands.locale_str("cmd.leaderboard-xp.help"))
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @kumiho_check("public")
    async def lb_xp(self, ctx: commands.Context) -> None:
        """Show the XP leaderboard.

**Usage:** `{prefix}leaderboard xp` • `/leaderboard xp`"""
        await ctx.defer(ephemeral=False)
        loc = await self._ctx_loc(ctx)
        rows = await self.db.fetchall(
            """SELECT l.user_id, l.level, l.xp, p.name_color, COALESCE(p.bar_color, p.color_hex) AS bar_color
               FROM levels l
               LEFT JOIN global_profiles p ON l.user_id = p.user_id
               WHERE l.guild_id=?
               ORDER BY l.level DESC, l.xp DESC""",
            str(ctx.guild.id),
        )
        if not rows:
            return await _level_send(ctx, ephemeral=False, embed=_neutral(
                t("leveling.leaderboard.xp_empty_title", loc),
                t("leveling.leaderboard.xp_empty_body", loc),
                "/leaderboard xp",
            ))

        view = self._leaderboard_view(ctx, rows, lb_type="xp", loc=loc)
        await view.start()

    @leaderboard_group.command(name="voice", description=app_commands.locale_str("cmd.leaderboard-voice.help"))
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @kumiho_check("public")
    async def lb_vc(self, ctx: commands.Context) -> None:
        """Show the voice-time leaderboard.

**Usage:** `{prefix}leaderboard voice` • `/leaderboard voice`"""
        await ctx.defer(ephemeral=False)
        loc = await self._ctx_loc(ctx)
        rows = await self.db.fetchall(
            """SELECT l.user_id, l.voice_time, p.name_color, COALESCE(p.bar_color, p.color_hex) AS bar_color
               FROM levels l
               LEFT JOIN global_profiles p ON l.user_id = p.user_id
               WHERE l.guild_id=? AND l.voice_time > 0
               ORDER BY l.voice_time DESC""",
            str(ctx.guild.id),
        )
        if not rows:
            return await _level_send(ctx, ephemeral=False, embed=_neutral(
                t("leveling.leaderboard.voice_empty_title", loc),
                t("leveling.leaderboard.voice_empty_body", loc),
                "/leaderboard voice",
            ))

        view = self._leaderboard_view(ctx, rows, lb_type="voice", loc=loc)
        await view.start()

    @level_group.command(name="add", description=app_commands.locale_str("cmd.level-add.help"))
    @commands.has_permissions(administrator=True)
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(member=app_commands.locale_str("leveling.xp_add.param_member_add"), amount=app_commands.locale_str("leveling.xp_add.param_amount_add"))
    async def addxp_cmd(self, ctx: commands.Context, member: discord.Member, amount: int):
        """Manually adds XP to a member.

**Usage:** `{prefix}level add @member <amount>` • `/level add member:<@member> amount:<amount>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if amount <= 0:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.xp_add.invalid_amount_title", loc),
                t("leveling.xp_add.invalid_amount_body", loc),
                "/level add",
            ))

        result = await self._apply_xp_delta(str(ctx.guild.id), str(member.id), amount)
        new_xp, current_level = result
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.xp_add.add_title", loc),
            t("leveling.xp_add.add_body", loc, member=member.mention, amount=_fmt_num(amount, loc), level=_fmt_num(current_level, loc), xp=_fmt_num(new_xp, loc), needed=_fmt_num(_get_xp_needed(current_level), loc)),
            "/level add",
        ))

    @level_group.command(name="remove", description=app_commands.locale_str("cmd.level-remove.help"))
    @commands.has_permissions(administrator=True)
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(member=app_commands.locale_str("leveling.xp_add.param_member_remove"), amount=app_commands.locale_str("leveling.xp_add.param_amount_remove"))
    async def removexp_cmd(self, ctx: commands.Context, member: discord.Member, amount: int):
        """Manually removes XP from a member.

**Usage:** `{prefix}level remove @member <amount>` • `/level remove member:<@member> amount:<amount>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if amount <= 0:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.xp_add.invalid_amount_title", loc),
                t("leveling.xp_add.invalid_amount_body", loc),
                "/level remove",
            ))

        result = await self._apply_xp_delta(str(ctx.guild.id), str(member.id), -amount)
        if result is None:
            return await _level_send(ctx, ephemeral=True, embed=_err(
                t("leveling.xp_add.not_found_title", loc),
                t("leveling.xp_add.not_found_body", loc, member=member.mention),
                "/level remove",
            ))
        new_xp, current_level = result
        await _level_send(ctx, ephemeral=True, embed=_ok(
            t("leveling.xp_add.remove_title", loc),
            t("leveling.xp_add.remove_body", loc, member=member.mention, amount=_fmt_num(amount, loc), level=_fmt_num(current_level, loc), xp=_fmt_num(new_xp, loc), needed=_fmt_num(_get_xp_needed(current_level), loc)),
            "/level remove",
        ))

class LeaderboardView(discord.ui.View):
    def __init__(self, ctx: commands.Context, rows: list[dict], lb_type: str = "xp", per_page: int = 10, sender=None, guild=None, author_id=None, ephemeral: bool = False, loc: str = "tr"):
        # sender/guild/author_id: on the panel (interaction) path
        # interaction.followup.send is used instead of ctx.send; the old
        # command path is kept as-is.
        super().__init__(timeout=180)
        self.ctx = ctx
        self.rows = rows
        self.lb_type = lb_type
        self.per_page = per_page
        self.current_page = 0
        self.total_pages = max(1, (len(rows) - 1) // per_page + 1)
        self.message = None
        self._sender = sender
        self._guild = guild if guild is not None else ctx.guild
        self._author_id = author_id if author_id is not None else ctx.author.id
        self._ephemeral = ephemeral
        self._loc = normalize_locale(loc) if loc else "tr"
        self.find_me_btn.label = t("leveling.leaderboard.find_me_btn", self._loc)
        self.update_buttons()

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass
    async def _send(self, **kwargs):
        if self._sender is not None:
            return await self._sender(**kwargs)
        kwargs.pop("ephemeral", None)  # ctx.send does not accept ephemeral
        return await self.ctx.send(**kwargs)

    def update_buttons(self):
        self.prev_btn.disabled = self.current_page == 0
        self.next_btn.disabled = self.current_page == self.total_pages - 1

    async def get_page_content(self):
        start = self.current_page * self.per_page
        end = start + self.per_page
        page_rows = self.rows[start:end]

        lb_data = []
        for idx, row in enumerate(page_rows, start + 1):
            m = self._guild.get_member(int(row["user_id"]))
            name = m.display_name if m else t("leveling.card.unknown_member", self._loc, user_id=row['user_id'])

            avatar_bytes = None
            if m:
                try:
                    avatar_bytes = await m.display_avatar.replace(size=64, static_format="png").read()
                except Exception:
                    pass

            data_dict = {
                "rank": idx,
                "name": name,
                "avatar_bytes": avatar_bytes,
                "name_color": row.get("name_color"),
                "bar_color": row.get("bar_color")
            }

            if self.lb_type == "voice":
                mins = row.get("voice_time", 0)
                h = mins // 60
                data_dict["voice_hrs"] = str(h)
                data_dict["ratio"] = min(mins / 600, 1.0) # Arbitrary max scale for voice progress
                data_dict["progress_text"] = t("leveling.card.minutes_progress", self._loc, mins=_fmt_num(mins, self._loc))
            else:
                level = row.get("level", 0)
                xp = row.get("xp", 0)
                needed = _get_xp_needed(level)
                data_dict["level"] = level
                data_dict["ratio"] = xp / needed if needed > 0 else 0
                data_dict["progress_text"] = f"{_fmt_num(xp, self._loc)} / {_fmt_num(needed, self._loc)} XP"

            lb_data.append(data_dict)

        buf = await asyncio.to_thread(
            _generate_leaderboard_image_sync,
            lb_data,
            self._guild.name,
            self.lb_type,
            self._loc,
        )

        if buf:
            return discord.File(buf, filename="leaderboard.png")
        return None

    async def start(self):
        await self._send(content=t("leveling.leaderboard.loading", self._loc), delete_after=10)
        file = await self.get_page_content()
        if file:
            self.message = await self._send(
                content=t("leveling.leaderboard.page", self._loc, page=_fmt_num(self.current_page + 1, self._loc), total=_fmt_num(self.total_pages, self._loc)),
                file=file,
                view=self
            )
        else:
            await self._send(content=t("leveling.leaderboard.image_failed", self._loc), ephemeral=True)

    @discord.ui.button(emoji="⬅️", style=discord.ButtonStyle.primary, custom_id="prev")
    async def prev_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self._author_id:
            return await interaction.response.send_message(t("leveling.leaderboard.not_owner", self._loc), ephemeral=True)
        await interaction.response.defer(ephemeral=self._ephemeral)
        self.current_page -= 1
        self.update_buttons()
        file = await self.get_page_content()
        await interaction.edit_original_response(content=t("leveling.leaderboard.page", self._loc, page=_fmt_num(self.current_page + 1, self._loc), total=_fmt_num(self.total_pages, self._loc)), attachments=[file], view=self)

    @discord.ui.button(emoji="🔍", label="Beni Bul", style=discord.ButtonStyle.secondary, custom_id="find_me")
    async def find_me_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self._author_id:
            return await interaction.response.send_message(t("leveling.leaderboard.not_owner", self._loc), ephemeral=True)

        user_index = -1
        for idx, row in enumerate(self.rows):
            if int(row["user_id"]) == self._author_id:
                user_index = idx
                break

        if user_index == -1:
            return await interaction.response.send_message(t("leveling.leaderboard.not_ranked", self._loc), ephemeral=True)

        await interaction.response.defer(ephemeral=self._ephemeral)
        self.current_page = user_index // self.per_page
        self.update_buttons()
        file = await self.get_page_content()
        await interaction.edit_original_response(content=t("leveling.leaderboard.page", self._loc, page=_fmt_num(self.current_page + 1, self._loc), total=_fmt_num(self.total_pages, self._loc)), attachments=[file], view=self)

    @discord.ui.button(emoji="➡️", style=discord.ButtonStyle.primary, custom_id="next")
    async def next_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self._author_id:
            return await interaction.response.send_message(t("leveling.leaderboard.not_owner", self._loc), ephemeral=True)
        await interaction.response.defer(ephemeral=self._ephemeral)
        self.current_page += 1
        self.update_buttons()
        file = await self.get_page_content()
        await interaction.edit_original_response(content=t("leveling.leaderboard.page", self._loc, page=_fmt_num(self.current_page + 1, self._loc), total=_fmt_num(self.total_pages, self._loc)), attachments=[file], view=self)



class RankConfirmView(discord.ui.View):
    """Post-modal confirmation step: ✅ apply / ❌ cancel. Owner-only."""

    def __init__(self, owner_id: int, on_confirm, loc: str = "tr"):
        super().__init__(timeout=60)
        self.owner_id = owner_id
        self._on_confirm = on_confirm  # async callable(interaction) -> str (result text)
        self._loc = normalize_locale(loc) if loc else "tr"
        self.confirm_btn.label = t("leveling.modal.confirm_ok_btn", self._loc)
        self.cancel_btn.label = t("leveling.modal.confirm_cancel_btn", self._loc)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    def _finish(self):
        for child in self.children:
            child.disabled = True

    @discord.ui.button(label="✅ Onayla", style=discord.ButtonStyle.success)
    async def confirm_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        self._finish()
        result_text = await self._on_confirm(interaction)
        embed = EmbedBuilder(title=t("leveling.modal.confirm_applied_title", self._loc), description=result_text, color=discord.Color.green()).build()
        await interaction.followup.send(embed=embed, ephemeral=True, view=self)
        self.stop()

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.danger)
    async def cancel_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        self._finish()
        embed = EmbedBuilder(title=t("leveling.modal.confirm_cancel_title", self._loc), description=t("leveling.modal.confirm_cancel_body", self._loc), color=discord.Color.red()).build()
        await interaction.followup.send(embed=embed, ephemeral=True, view=self)
        self.stop()


class RankColorModal(discord.ui.Modal):
    def __init__(self, cog: "Leveling", loc: str = "tr"):
        self._loc = normalize_locale(loc) if loc else "tr"
        super().__init__(title=t("leveling.modal.color_title", self._loc))
        self.cog = cog
        self.hex_input = discord.ui.TextInput(
            label=t("leveling.modal.color_input_label", self._loc),
            placeholder=t("leveling.modal.color_input_placeholder", self._loc),
            required=True,
            max_length=7,
        )
        self.add_item(self.hex_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _interaction_loc(self.cog, interaction)
        hex_code = parse_hex_color(self.hex_input.value)
        if hex_code is None:
            return await interaction.response.send_message(
                t("leveling.modal.hex_invalid_msg", loc), ephemeral=True
            )
        await interaction.response.defer(ephemeral=True)
        await self.cog._set_rank_color(str(interaction.user.id), hex_code)
        embed = EmbedBuilder(
            title=t("leveling.modal.color_success_title", loc),
            description=t("leveling.modal.color_modal_body", loc, hex=hex_code),
            color=discord.Color.green(),
        ).build()
        await interaction.followup.send(embed=embed, ephemeral=True)


class RankRewardModal(discord.ui.Modal):
    def __init__(self, cog: "Leveling", loc: str = "tr"):
        self._loc = normalize_locale(loc) if loc else "tr"
        super().__init__(title=t("leveling.modal.reward_title", self._loc))
        self.cog = cog
        self.level_input = discord.ui.TextInput(
            label=t("leveling.modal.reward_level_label", self._loc),
            placeholder=t("leveling.modal.reward_level_placeholder", self._loc),
            required=True, max_length=6,
        )
        self.role_input = discord.ui.TextInput(
            label=t("leveling.modal.reward_role_label", self._loc),
            placeholder=t("leveling.modal.reward_role_placeholder", self._loc),
            required=True,
            max_length=100,
        )
        self.add_item(self.level_input)
        self.add_item(self.role_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _interaction_loc(self.cog, interaction)
        if not getattr(interaction.user.guild_permissions, "administrator", False):
            return await interaction.response.send_message(t("leveling.modal.admin_required_msg", loc), ephemeral=True)
        try:
            level = int(self.level_input.value.strip())
            if level < 0:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message(t("leveling.modal.reward_level_invalid", loc), ephemeral=True)
        role = parse_role_ref(self.role_input.value, interaction.guild)
        if role is None:
            return await interaction.response.send_message(t("leveling.modal.reward_role_not_found", loc), ephemeral=True)
        if _role_above_bot(interaction.guild, role):
            log.warning(
                "level reward role above bot, save rejected (modal): guild_id=%s role_id=%s bot_top_position=%s role_position=%s",
                interaction.guild.id, role.id,
                getattr(getattr(getattr(interaction.guild, "me", None), "top_role", None), "position", None),
                getattr(role, "position", None),
            )
            return await interaction.response.send_message(
                t("leveling.modal.reward_role_above_bot_msg", loc, role=role.mention), ephemeral=True
            )

        cog, guild_id = self.cog, str(interaction.guild.id)

        async def _do_confirm(_interaction):
            await cog.db.execute(
                "INSERT OR REPLACE INTO level_rewards (guild_id, level, role_id) VALUES (?, ?, ?)",
                guild_id, level, str(role.id),
            )
            await cog._load_caches()
            return t("leveling.modal.reward_set_result", loc, level=_fmt_num(level, loc), role=role.mention)

        await interaction.response.defer(ephemeral=True)
        embed = EmbedBuilder(
            title=t("leveling.modal.reward_confirm_title", loc),
            description=t("leveling.modal.reward_confirm_body", loc, level=_fmt_num(level, loc), role=role.mention),
            color=discord.Color.blurple(),
        ).build()
        await interaction.followup.send(embed=embed, ephemeral=True, view=RankConfirmView(interaction.user.id, _do_confirm, loc=loc))


class RankXpModal(discord.ui.Modal):
    def __init__(self, cog: "Leveling", mode: str, loc: str = "tr"):
        self._loc = normalize_locale(loc) if loc else "tr"
        title_key = "leveling.modal.xp_title_add" if mode == "add" else "leveling.modal.xp_remove_title"
        super().__init__(title=t(title_key, self._loc))
        self.cog = cog
        self.mode = mode
        self.user_input = discord.ui.TextInput(
            label=t("leveling.modal.xp_user_label", self._loc),
            placeholder=t("leveling.modal.xp_user_placeholder", self._loc),
            required=True,
            max_length=100,
        )
        self.amount_input = discord.ui.TextInput(
            label=t("leveling.modal.xp_amount_label", self._loc),
            placeholder=t("leveling.modal.xp_amount_placeholder", self._loc),
            required=True, max_length=12,
        )
        self.add_item(self.user_input)
        self.add_item(self.amount_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _interaction_loc(self.cog, interaction)
        if not getattr(interaction.user.guild_permissions, "administrator", False):
            return await interaction.response.send_message(t("leveling.modal.admin_required_msg", loc), ephemeral=True)
        member = parse_member_ref(self.user_input.value, interaction.guild)
        if member is None:
            return await interaction.response.send_message(t("leveling.modal.xp_user_not_found", loc), ephemeral=True)
        try:
            amount = int(self.amount_input.value.strip())
            if amount <= 0:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message(t("leveling.modal.xp_amount_invalid", loc), ephemeral=True)

        cog, guild_id = self.cog, str(interaction.guild.id)
        delta = amount if self.mode == "add" else -amount

        async def _do_confirm(_interaction):
            result = await cog._apply_xp_delta(guild_id, str(member.id), delta)
            if result is None:
                return t("leveling.modal.xp_no_xp_result", loc, member=member.mention)
            new_xp, new_level = result
            result_key = "leveling.modal.xp_added_result" if delta > 0 else "leveling.modal.xp_removed_result"
            return t(result_key, loc, member=member.mention, amount=_fmt_num(amount, loc), level=_fmt_num(new_level, loc), xp=_fmt_num(new_xp, loc), needed=_fmt_num(_get_xp_needed(new_level), loc))

        await interaction.response.defer(ephemeral=True)
        embed = EmbedBuilder(
            title=t("leveling.modal.xp_confirm_title_add" if delta > 0 else "leveling.modal.xp_confirm_title_remove", loc),
            description=t("leveling.modal.xp_confirm_body_add" if delta > 0 else "leveling.modal.xp_confirm_body_remove", loc, member=member.mention, amount=_fmt_num(amount, loc)),
            color=discord.Color.blurple(),
        ).build()
        await interaction.followup.send(embed=embed, ephemeral=True, view=RankConfirmView(interaction.user.id, _do_confirm, loc=loc))


class RankPanelView(discord.ui.View):
    """Button-focused rank panel. Non-owner interactions are rejected
    (interaction_check); buttons that open no modal defer(ephemeral=True)
    first, modal-opening buttons use send_modal."""

    def __init__(self, cog: "Leveling", owner_id: int, is_admin: bool, loc: str = "tr"):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.is_admin = is_admin
        self._loc = normalize_locale(loc) if loc else "tr"
        self.btn_card.label = t("leveling.panel.btn_card", self._loc)
        self.btn_xp.label = t("leveling.panel.btn_xp", self._loc)
        self.btn_lb.label = t("leveling.panel.btn_lb", self._loc)
        self.btn_color.label = t("leveling.panel.btn_color", self._loc)
        self.btn_bg.label = t("leveling.panel.btn_bg", self._loc)
        self.btn_reward.label = t("leveling.panel.btn_reward", self._loc)
        self.btn_xp_add.label = t("leveling.panel.btn_xp_add", self._loc)
        self.btn_xp_remove.label = t("leveling.panel.btn_xp_remove", self._loc)
        for btn in (self.btn_reward, self.btn_xp_add, self.btn_xp_remove):
            btn.disabled = not is_admin

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    def _xp_embed(self, member, xp: int, level: int, rank_pos: int, voice_minutes: int = 0, message_count: int = 0, top_entries=None) -> discord.Embed:
        builder = (
            EmbedBuilder(title=t("leveling.panel.xp_title", self._loc, name=member.display_name), color=discord.Color.blue())
            .set_thumbnail(member.display_avatar.url)
            .add_field(name=t("leveling.panel.field_level", self._loc), value=f"`{_fmt_num(level, self._loc)}`", inline=True)
            .add_field(name=t("leveling.panel.field_rank", self._loc), value=f"`#{_fmt_num(rank_pos, self._loc)}`", inline=True)
            .add_field(name=t("leveling.panel.field_xp_progress", self._loc), value=f"`{_fmt_num(xp, self._loc)} / {_fmt_num(_get_xp_needed(level), self._loc)} XP`", inline=False)
            .add_field(name=t("leveling.rank.field_voice", self._loc), value=format_voice_duration(voice_minutes, self._loc), inline=True)
            .add_field(name=t("leveling.rank.field_messages", self._loc), value=f"`{_fmt_num(message_count, self._loc)}`", inline=True)
        )
        if top_entries is not None:
            if top_entries:
                lines = []
                for entry in top_entries:
                    line = t(
                        "leveling.rank.top5_line", self._loc,
                        rank=_fmt_num(entry["rank"], self._loc), name=entry["name"],
                        level=_fmt_num(entry["level"], self._loc), xp=_fmt_num(entry["xp"], self._loc),
                    )
                    lines.append(f"**{line}**" if entry.get("is_self") else line)
                top_value = "\n".join(lines)
            else:
                top_value = t("leveling.rank.top5_empty", self._loc)
            builder.add_field(name=t("leveling.rank.field_top5", self._loc), value=top_value, inline=False)
        return builder.build()

    @discord.ui.button(label="My Rank Card", emoji="🎖️", style=discord.ButtonStyle.primary, row=0)
    async def btn_card(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        member = interaction.user
        xp, level, rank_pos = await self.cog._fetch_rank_data(str(member.id), str(interaction.guild.id))
        extras = await self.cog._fetch_rank_extras(str(member.id), str(interaction.guild.id))
        top_entries = resolve_top_entries(interaction.guild, extras["top"], self._loc, self_user_id=member.id)
        buf = await self.cog._render_rank_card(
            member, str(interaction.guild.id), xp, level, rank_pos,
            voice_minutes=extras["voice_minutes"], message_count=extras["message_count"], loc=self._loc,
        )
        embed = self._xp_embed(
            member, xp, level, rank_pos,
            voice_minutes=extras["voice_minutes"], message_count=extras["message_count"], top_entries=top_entries,
        )
        if buf is None:
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            filename = f"rank-{member.id}.png"
            embed.set_image(f"attachment://{filename}")
            await interaction.followup.send(embed=embed, file=discord.File(buf, filename=filename), ephemeral=True)

    @discord.ui.button(label="XP Durumum", emoji="📊", style=discord.ButtonStyle.secondary, row=0)
    async def btn_xp(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        member = interaction.user
        xp, level, rank_pos = await self.cog._fetch_rank_data(str(member.id), str(interaction.guild.id))
        extras = await self.cog._fetch_rank_extras(str(member.id), str(interaction.guild.id))
        top_entries = resolve_top_entries(interaction.guild, extras["top"], self._loc, self_user_id=member.id)
        await interaction.followup.send(embed=self._xp_embed(
            member, xp, level, rank_pos,
            voice_minutes=extras["voice_minutes"], message_count=extras["message_count"], top_entries=top_entries,
        ), ephemeral=True)

    @discord.ui.button(label="Liderlik Tablosu", emoji="🏆", style=discord.ButtonStyle.secondary, row=0)
    async def btn_lb(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        rows = await self.cog.db.fetchall(
            """SELECT l.user_id, l.level, l.xp, p.name_color, COALESCE(p.bar_color, p.color_hex) AS bar_color
               FROM levels l
               LEFT JOIN global_profiles p ON l.user_id = p.user_id
               WHERE l.guild_id=?
               ORDER BY l.level DESC, l.xp DESC""",
            str(interaction.guild.id),
        )
        if not rows:
            return await interaction.followup.send(t("leveling.panel.no_profiles", self._loc), ephemeral=True)
        view = LeaderboardView(
            None, rows, lb_type="xp",
            sender=lambda **kw: interaction.followup.send(**{**kw, "ephemeral": True}),
            guild=interaction.guild, author_id=interaction.user.id, ephemeral=True, loc=self._loc,
        )
        await view.start()

    @discord.ui.button(label="Change Color", emoji="🎨", style=discord.ButtonStyle.secondary, row=1)
    async def btn_color(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RankColorModal(self.cog, loc=self._loc))

    @discord.ui.button(label="Upload Background", emoji="🖼️", style=discord.ButtonStyle.secondary, row=1)
    async def btn_bg(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        try:
            token = await self.cog._create_rank_bg_token(str(interaction.user.id))
        except Exception as e:
            log.error(f"Failed to generate upload token for {interaction.user.id}: {e}")
            return await interaction.followup.send(t("leveling.rank_bg.error_generic", self._loc), ephemeral=True)
        link = f"https://kyrik.duckdns.org/upload/{token}"
        embed = EmbedBuilder(
            title="🖼️ " + t("leveling.rank_bg.upload_title", self._loc),
            description=t("leveling.rank_bg.upload_body", self._loc),
            color=discord.Color.blue(),
        ).build()
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label=t("leveling.rank_bg.choose_button", self._loc), url=link, emoji="🖼️"))
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label="Add Role Reward", emoji="🎁", style=discord.ButtonStyle.success, row=1)
    async def btn_reward(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RankRewardModal(self.cog, loc=self._loc))

    @discord.ui.button(label="XP Ekle", emoji="⚡", style=discord.ButtonStyle.success, row=2)
    async def btn_xp_add(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RankXpModal(self.cog, "add", loc=self._loc))

    @discord.ui.button(label="Remove XP", emoji="➖", style=discord.ButtonStyle.danger, row=2)
    async def btn_xp_remove(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RankXpModal(self.cog, "remove", loc=self._loc))


# ── XP Multiplier Removal Panel (UX-O) ──────────────────────────────────────────
# Prefix-only `carpanpanel` entry: button -> Select over defined multipliers ->
# confirmation -> the existing DELETE FROM level_multipliers path + _load_caches.
# No new slash node; RankPanelView stays untouched, these views are separate.

async def _can_remove_multiplier(interaction: discord.Interaction) -> bool:
    """Re-checks the same owner permission as `multiplier_remove` at confirm time."""
    if not getattr(interaction, "guild", None):
        return False
    try:
        return bool(await evaluate_kumiho_permissions(interaction, "level", "owner"))
    except Exception:
        return False


def _multiplier_row_value(row, key):
    try:
        return row[key]
    except Exception:
        return getattr(row, key, None)


def _multiplier_role_label(guild, role_id) -> str:
    role = guild.get_role(int(role_id)) if guild is not None else None
    return role.name if role is not None else f"ID: {role_id}"


class MultiplierRemoveConfirmView(discord.ui.View):
    """Confirmation for removing the selected multiplier. Non-owner interactions are rejected."""

    def __init__(self, cog: "Leveling", owner_id: int, guild_id: str,
                 role_id: str, role_label: str, multiplier=None, loc: str = "tr"):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self.role_id = str(role_id)
        self.role_label = role_label
        self.multiplier = multiplier
        self._loc = normalize_locale(loc) if loc else "tr"
        self.btn_confirm.label = t("leveling.remove_panel.btn_confirm_yes", self._loc)
        self.btn_cancel.label = t("leveling.remove_panel.btn_cancel", self._loc)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    def _disable_all(self):
        for child in self.children:
            child.disabled = True

    async def _finish(self):
        self._disable_all()
        self.stop()

    @discord.ui.button(label="Yes, Remove", emoji="🗑️", style=discord.ButtonStyle.danger, row=0)
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _interaction_loc(self.cog, interaction)
        if not await _can_remove_multiplier(interaction):
            await interaction.followup.send(embed=_err(
                t("leveling.remove_panel.unauthorized_title", loc),
                panel_denial_text("leveling.remove_panel.unauthorized_body", loc, required_key="errors.panel_required_admin_role"),
                "/level multiplier_remove",
            ), ephemeral=True)
            await self._finish()
            return
        existing = await self.cog.db.fetchone(
            "SELECT role_id, multiplier FROM level_multipliers WHERE guild_id=? AND role_id=?",
            self.guild_id, self.role_id,
        )
        if not existing:
            await interaction.followup.send(embed=_err(
                t("leveling.remove_panel.not_found_title", loc),
                t("leveling.remove_panel.not_found_body", loc, role=self.role_label),
                "/level multiplier_remove",
            ), ephemeral=True)
            await self._finish()
            return
        # Same DELETE path as level_multiplier_remove.
        await self.cog.db.execute(
            "DELETE FROM level_multipliers WHERE guild_id=? AND role_id=?",
            self.guild_id, self.role_id,
        )
        await self.cog._load_caches()
        await interaction.followup.send(embed=_ok(
            t("leveling.remove_panel.removed_title", loc),
            t("leveling.remove_panel.removed_body", loc, role=self.role_label),
            "/level multiplier_remove",
        ), ephemeral=True)
        await self._finish()

    @discord.ui.button(label="Cancel", emoji="↩️", style=discord.ButtonStyle.secondary, row=0)
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _interaction_loc(self.cog, interaction)
        await interaction.followup.send(embed=_neutral(
            t("leveling.remove_panel.cancel_title", loc),
            t("leveling.remove_panel.cancel_body", loc, role=self.role_label),
            "/level multiplier_remove",
        ), ephemeral=True)
        await self._finish()


class _MultiplierRemoveSelect(discord.ui.Select):
    def __init__(self, cog: "Leveling", owner_id: int, guild_id: str, rows, guild, loc: str = "tr"):
        self._loc = normalize_locale(loc) if loc else "tr"
        self.cog = cog
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self._options: dict[str, tuple[str, object]] = {}
        options = []
        for row in rows[:25]:
            role_id = str(_multiplier_row_value(row, "role_id") or "")
            if not role_id:
                continue
            label = _multiplier_role_label(guild, role_id)
            mult = _multiplier_row_value(row, "multiplier")
            self._options[role_id] = (label, mult)
            options.append(discord.SelectOption(
                label=label[:100],
                value=role_id[:100],
                description=f"{mult}x"[:100] if mult is not None else None,
            ))
        super().__init__(
            placeholder=t("leveling.remove_panel.select_placeholder", self._loc),
            min_values=1,
            max_values=1,
            options=options or [discord.SelectOption(label=t("leveling.remove_panel.select_none_label", self._loc), value="__none__")],
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _interaction_loc(self.cog, interaction)
        role_id = self.values[0] if self.values else None
        if not role_id or role_id == "__none__" or role_id not in self._options:
            await interaction.followup.send(embed=_err(
                t("leveling.remove_panel.select_none_title", loc),
                t("leveling.remove_panel.select_none_body", loc),
                "/level multiplier_remove",
            ), ephemeral=True)
            return
        label, mult = self._options[role_id]
        view = self.view
        await interaction.followup.send(embed=_err(
            t("leveling.remove_panel.confirm_title", loc),
            t("leveling.remove_panel.confirm_body", loc, role=label, multiplier=mult),
            "/level multiplier_remove",
        ), ephemeral=True, view=MultiplierRemoveConfirmView(
            self.cog, self.owner_id, self.guild_id, role_id, label, mult, loc=loc))
        if view is not None:
            view.stop()


class MultiplierRemoveSelectView(discord.ui.View):
    """Lets the user pick a recorded multiplier via Select (no role name/ID typing)."""

    def __init__(self, cog: "Leveling", owner_id: int, guild_id: str, rows, guild=None, loc: str = "tr"):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self._loc = normalize_locale(loc) if loc else "tr"
        self.add_item(_MultiplierRemoveSelect(cog, owner_id, guild_id, rows, guild, loc=self._loc))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id


class MultiplierRemovePanelView(discord.ui.View):
    """`carpanpanel` entry panel: button -> Select -> confirmation -> removal."""

    def __init__(self, cog: "Leveling", owner_id: int, loc: str = "tr"):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self._loc = normalize_locale(loc) if loc else "tr"
        self.btn_remove_multiplier.label = t("leveling.remove_panel.btn_remove", self._loc)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Remove Multiplier", emoji="🗑️", style=discord.ButtonStyle.danger, row=0)
    async def btn_remove_multiplier(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _interaction_loc(self.cog, interaction)
        if not interaction.guild:
            await interaction.followup.send(embed=_err(
                t("leveling.multiplier.server_only_title", loc),
                t("leveling.multiplier.server_only_body", loc),
                "/level multiplier_remove",
            ), ephemeral=True)
            return
        rows = await self.cog.db.fetchall(
            "SELECT role_id, multiplier FROM level_multipliers WHERE guild_id=? ORDER BY multiplier DESC",
            str(interaction.guild.id),
        )
        if not rows:
            await interaction.followup.send(embed=_neutral(
                t("leveling.remove_panel.not_found_title", loc),
                t("leveling.remove_panel.none_recorded_body", loc),
                "/level multiplier_remove",
            ), ephemeral=True)
            return
        description_key = "leveling.remove_panel.pick_body_many" if len(rows) > 25 else "leveling.remove_panel.pick_body"
        await interaction.followup.send(embed=_info(
            t("leveling.remove_panel.pick_title", loc),
            t(description_key, loc),
            "/level multiplier_remove",
        ), ephemeral=True, view=MultiplierRemoveSelectView(
            self.cog, self.owner_id, str(interaction.guild.id), rows, interaction.guild, loc=loc))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Leveling(bot))
