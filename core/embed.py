from __future__ import annotations
"""
core/embed.py
-------------
Zengin Discord embed'leri oluşturmak için Builder pattern.

Tüm cog'lar bu sınıfı import eder; discord.Embed'i doğrudan kullanmak yerine
bu wrapper, tutarlı görünüm ve kolay timestamp/footer yönetimi sağlar.

Kullanım:
    from core.embed import EmbedBuilder
    embed = (
        EmbedBuilder(title="Başarılı", description="Kullanıcı banlandı.", color=discord.Color.green())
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
    """Zincirleme (fluent) API ile discord.Embed oluşturucu."""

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
        Embed'e zaman damgası ekle.
        dt verilmezse şu anki UTC zamanı kullanılır.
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
        """Tamamlanmış discord.Embed nesnesini döndür."""
        return self.embed


# ---------------------------------------------------------------------------
# Ortak embed standardı (slash göçü)
# ---------------------------------------------------------------------------
# Tüm slash komutları aynı görsel dili kullanır: başlık, açıklama, renk,
# bot avatarı (thumbnail), "Kumiho" footer'ı ve UTC zaman damgası.

BOT_NAME = "Kumiho"


def bot_thumbnail(bot: object) -> str | None:
    """Bot avatarının URL'i (hazır değilse None)."""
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
    Komut yanıtları için standart embed üret.

    Args:
        title: Embed başlığı (emoji ile birlikte).
        description: Gövde metni.
        color: Embed rengi (varsayılan blurple).
        thumbnail_url: Sağ üstteki küçük görsel (genelde bot avatarı).
        footer: Footer metni (varsayılan "Kumiho").
        fields: [(isim, değer, inline), ...] biçiminde alanlar.

    Returns:
        discord.Embed: footer + timestamp eklenmiş hazır embed.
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
    """Yeşil (başarı) standardında embed."""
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
    """Kırmızı (hata) standardında embed."""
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
    """Eksik/geçersiz parametre için kullanım yardımı embed'i.

    ``locale`` çağıranın çözümlenmiş dilidir; varsayılan ``tr`` eski
    çağıranların (henüz locale geçmeyen cog gövdeleri) davranışını korur.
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
    """Discord yetki bayrağını `command_errors` ile aynı yoldan etikete çevirir."""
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
    """Panel yetki reddi metni (FIX-EMU-A4): çıplak başlık yerine
    gereken yetki/rol adı + kime sorulacağı satırı.

    Satırlar: başlık anahtarı, ``errors.panel_required`` (etiket:
    ``required_key`` yerelleştirilmiş metni, yoksa ``permission`` Discord
    bayrağının etiketi, yoksa genel yetki adı) ve komut kapısıyla aynı
    ``errors.missing_permissions_hint`` ("yöneticiden iste") satırı.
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
