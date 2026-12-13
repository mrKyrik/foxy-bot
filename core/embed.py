from __future__ import annotations
"""
core/embed.py
-------------
Builder pattern for rich Discord embeds.

Every cog imports this class; instead of using discord.Embed directly,
this wrapper gives a consistent look and easy timestamp/footer handling.

Usage:
    from core.embed import EmbedBuilder
    embed = (
        EmbedBuilder(title="Success", description="The user was banned.", color=discord.Color.green())
        .set_footer("Azalea Bot")
        .set_timestamp()
        .build()
    )
    await ctx.send(embed=embed)
"""

import datetime
import discord

from core.i18n import has_key
from core.i18n import t as _t


class EmbedBuilder:
    """discord.Embed builder with a fluent (chained) API."""

    def __init__(
        self,
        title: str | None = None,
        description: str | None = None,
        color: discord.Color = discord.Color.blurple(),
    ) -> None:
        self.embed = discord.Embed(
            title=title,
            description=description,
            color=color,
        )

    # ------------------------------------------------------------------
    # Fluent setters
    # ------------------------------------------------------------------

    def set_author(
        self,
        name: str,
        icon_url: str | None = None,
        url: str | None = None,
    ) -> "EmbedBuilder":
        self.embed.set_author(name=name, icon_url=icon_url, url=url)
        return self

    def set_thumbnail(self, url: str) -> "EmbedBuilder":
        self.embed.set_thumbnail(url=url)
        return self

    def set_image(self, url: str) -> "EmbedBuilder":
        self.embed.set_image(url=url)
        return self

    def set_footer(
        self, text: str, icon_url: str | None = None
    ) -> "EmbedBuilder":
        self.embed.set_footer(text=text, icon_url=icon_url)
        return self

    def add_field(
        self, name: str, value: str, inline: bool = False
    ) -> "EmbedBuilder":
        self.embed.add_field(name=name, value=value, inline=inline)
        return self

    def set_timestamp(
        self, dt: datetime.datetime | None = None
    ) -> "EmbedBuilder":
        """
        Add a timestamp to the embed.
        Uses the current UTC time when dt is not given.
        """
        self.embed.timestamp = dt or datetime.datetime.now(datetime.timezone.utc)
        return self

    def set_color(self, color: discord.Color) -> "EmbedBuilder":
        self.embed.color = color
        return self

    # ------------------------------------------------------------------
    # Terminal
    # ------------------------------------------------------------------

    def build(self) -> discord.Embed:
        """Return the finished discord.Embed object."""
        return self.embed


# ---------------------------------------------------------------------------
# Shared embed standard (slash migration)
# ---------------------------------------------------------------------------
# Every slash command uses the same visual language: title, description,
# color, bot avatar (thumbnail), "Kumiho" footer, and UTC timestamp.

BOT_NAME = "Kumiho"


def bot_thumbnail(bot: object) -> str | None:
    """URL of the bot avatar (None when not ready yet)."""
    user = getattr(bot, "user", None)
    if user is None:
        return None
    avatar = getattr(user, "display_avatar", None)
    return getattr(avatar, "url", None)


def standard_embed(
    title: str,
    description: str | None = None,
    color: discord.Color | None = None,
    *,
    thumbnail_url: str | None = None,
    footer: str | None = None,
    fields: list[tuple[str, str, bool]] | None = None,
) -> discord.Embed:
    """
    Build the standard embed for command responses.

    Args:
        title: Embed title (including emoji).
        description: Body text.
        color: Embed color (default blurple).
        thumbnail_url: Small image at the top right (usually the bot avatar).
        footer: Footer text (default "Kumiho").
        fields: Fields as [(name, value, inline), ...].

    Returns:
        discord.Embed: Ready embed with footer + timestamp added.
    """
    builder = EmbedBuilder(
        title=title,
        description=description,
        color=color or discord.Color.blurple(),
    )
    for name, value, inline in fields or []:
        builder.add_field(name, value, inline=inline)
    if thumbnail_url:
        builder.set_thumbnail(thumbnail_url)
    builder.set_footer(footer or BOT_NAME).set_timestamp()
    return builder.build()


def success_embed(
    title: str,
    description: str | None = None,
    *,
    thumbnail_url: str | None = None,
    footer: str | None = None,
    fields: list[tuple[str, str, bool]] | None = None,
) -> discord.Embed:
    """Embed in the green (success) standard."""
    return standard_embed(
        title,
        description,
        discord.Color.green(),
        thumbnail_url=thumbnail_url,
        footer=footer,
        fields=fields,
    )


def error_embed(
    title: str,
    description: str | None = None,
    *,
    thumbnail_url: str | None = None,
    footer: str | None = None,
) -> discord.Embed:
    """Embed in the red (error) standard."""
    return standard_embed(
        title,
        description,
        discord.Color.red(),
        thumbnail_url=thumbnail_url,
        footer=footer,
    )


def usage_embed(
    usage: str,
    *,
    description: str | None = None,
    thumbnail_url: str | None = None,
    locale: str | None = "tr",
) -> discord.Embed:
    """Usage-help embed for missing/invalid parameters.

    ``locale`` is the caller's resolved language; the ``tr`` default
    preserves the behavior of legacy callers (cog bodies that do not
    pass a locale yet).
    """
    loc = locale or "tr"
    return standard_embed(
        _t("embed.usage_title", loc),
        description or _t("embed.usage_body", loc),
        discord.Color.orange(),
        thumbnail_url=thumbnail_url,
        footer=_t("embed.usage_footer", loc, bot=BOT_NAME),
        fields=[(_t("embed.usage_command_field", loc), f"`{usage}`", False)],
    )


def _panel_permission_label(permission: str, locale: str) -> str:
    """Convert a Discord permission flag to a label, same path as `command_errors`."""
    key = f"errors.permissions.{permission}"
    if has_key(key, locale) or has_key(key, "en"):
        return f"`{_t(key, locale)}`"
    return f"`{str(permission).replace('_', ' ').title()}`"


def panel_denial_text(
    headline_key: str,
    locale: str | None = None,
    *,
    permission: str | None = None,
    required_key: str | None = None,
) -> str:
    """Panel permission-denial text (FIX-EMU-A4): instead of a bare
    headline, the required permission/role name plus a line on whom
    to ask.

    Lines: headline key, ``errors.panel_required`` (label: localized
    ``required_key`` text, else the ``permission`` Discord flag label,
    else the generic permission name), and the same
    ``errors.missing_permissions_hint`` line as the command gate.
    """
    loc = locale or "tr"
    if required_key:
        label = _t(required_key, loc)
    elif permission:
        label = _panel_permission_label(permission, loc)
    else:
        label = _t("errors.generic_permissions", loc)
    lines = [_t(headline_key, loc), _t("errors.panel_required", loc, permission=label)]
    hint_key = "errors.missing_permissions_hint"
    if has_key(hint_key, loc) or has_key(hint_key, "en"):
        lines.append(_t(hint_key, loc))
    return "\n".join(lines)
