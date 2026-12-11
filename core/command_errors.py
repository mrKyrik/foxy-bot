"""core/command_errors.py — Merkezî komut hata formatlayıcısı (UX-B).

Kural: kullanıcıya asla ham exception/traceback metni (`str(error)`)
gösterilmez. Her hata; Türkçe nazik açıklama + (biliniyorsa) örnek
kullanım + ❓ Yardım butonu içeren bir embed'e çevrilir. Ham hata
yalnızca çağıranın log'una gider.

Kullanım:
    from core.command_errors import build_error_message, unwrap_error
    embed, view, kind = build_error_message(ctx, error)
    await ctx.send(embed=embed, view=view)
"""
from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core.checks import CommandDisabled, CommandNotAllowed

__all__ = [
    "unwrap_error",
    "is_db_error",
    "format_retry_after",
    "usage_example",
    "classify_error",
    "build_error_message",
    "HelpButtonView",
    "EXPECTED_KINDS",
]

# Kullanıcı hatası sayılan türler: çağıran bunları log.exception ile değil,
# en fazla warning ile kaydetmeli; kullanıcıya embed gider.
EXPECTED_KINDS = {
    "not_found",
    "disabled",
    "not_allowed",
    "not_owner",
    "cooldown",
    "missing_permissions",
    "bot_missing_permissions",
    "member_not_found",
    "missing_argument",
    "bad_argument",
    "check_failure",
    "forbidden",
}

_DB_MODULES = {"oracledb", "sqlite3", "cx_Oracle", "asyncpg", "aiosqlite", "aiomysql"}
_DB_TYPE_NAMES = {"DatabaseError", "OperationalError", "InterfaceError"}


def unwrap_error(error):
    """CommandInvokeError (prefix + app_commands) zincirini çözer."""
    seen = set()
    while isinstance(
        error, (commands.CommandInvokeError, app_commands.CommandInvokeError)
    ):
        original = getattr(error, "original", None)
        if original is None or id(error) in seen:
            break
        seen.add(id(error))
        error = original
    return error


def is_db_error(error) -> bool:
    """Hata bir veritabanı erişim hatası mı? (modül/sınıf adına göre, mesaja bakmadan)"""
    err = unwrap_error(error)
    module = (type(err).__module__ or "").split(".")[0]
    if module in _DB_MODULES:
        return True
    return type(err).__name__ in _DB_TYPE_NAMES and module != "builtins"


def format_retry_after(seconds) -> str:
    try:
        total = int(round(float(seconds)))
    except (TypeError, ValueError):
        return "birkaç saniye"
    if total < 1:
        return "1 saniyeden az"
    if total < 60:
        return f"**{total} saniye**"
    minutes, secs = divmod(total, 60)
    if secs:
        return f"**{minutes} dakika {secs} saniye**"
    return f"**{minutes} dakika**"


class HelpButtonView(discord.ui.View):
    """❓ Yardım butonu: tıklanınca örnek kullanım/kullanım ipucunu ephemeral gösterir."""

    def __init__(self, help_text: str, timeout: float = 60, owner_id=None):
        super().__init__(timeout=timeout)
        self.help_text = help_text
        self.owner_id = owner_id
        self._stop_on_click = True

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: yalnizca hatayi alan kullanici yardimi acabilir; aksi halde
        # herkese acik prefix hata embed'inde ucuncu kisi butona basip
        # view'i stop() edebiliyordu (UX-A "Dene" deseniyle ayni).
        if self.owner_id is None:
            return True
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "❌ Bu yardımı yalnızca hatayı alan kişi kullanabilir.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="❓ Yardım", style=discord.ButtonStyle.secondary)
    async def _help_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.response.is_done():
                await interaction.followup.send(self.help_text, ephemeral=True)
            else:
                await interaction.response.send_message(self.help_text, ephemeral=True)
        except discord.HTTPException:
            pass
        self.stop()


def _command_of(ctx):
    """ctx (Context veya Interaction) üzerinden komut nesnesini al."""
    if ctx is None:
        return None
    cmd = getattr(ctx, "command", None)
    return cmd


def _is_interaction(ctx) -> bool:
    return isinstance(ctx, discord.Interaction)


def usage_example(ctx, command=None) -> str | None:
    """Komut için örnek kullanım metni (örn. '`f.kick <member> [reason]`').

    Üretilemezse None döner; çağıran `f.help` ipucuna düşer.
    """
    cmd = command if command is not None else _command_of(ctx)
    if cmd is None:
        return None
    qname = (
        getattr(cmd, "qualified_name", None)
        or getattr(cmd, "name", None)
        or getattr(cmd, "root_parent", None)
    )
    if hasattr(qname, "qualified_name"):
        qname = qname.qualified_name
    if not qname:
        return None

    prefix = "/" if _is_interaction(ctx) else (getattr(ctx, "prefix", None) or "f.")
    parts = []
    params = getattr(cmd, "params", None)
    if isinstance(params, dict):
        for pname, param in params.items():
            required = bool(getattr(param, "required", True))
            parts.append(f"<{pname}>" if required else f"[{pname}]")
    else:
        for param in getattr(cmd, "parameters", []) or []:
            pname = getattr(param, "name", None)
            if not pname:
                continue
            required = bool(getattr(param, "required", True))
            parts.append(f"<{pname}>" if required else f"[{pname}]")
    suffix = (" " + " ".join(parts)) if parts else ""
    return f"`{prefix}{qname}{suffix}`"


def _help_hint(ctx, command=None) -> str:
    cmd = command if command is not None else _command_of(ctx)
    qname = None
    if cmd is not None:
        qname = getattr(cmd, "qualified_name", None) or getattr(cmd, "name", None)
    prefix = "/" if _is_interaction(ctx) else (getattr(ctx, "prefix", None) or "f.")
    if _is_interaction(ctx):
        return "Doğru kullanım için komutun Discord menüsündeki açıklamasına bakabilirsiniz."
    if qname:
        return f"Doğru kullanım için `{prefix}help {qname}` yazabilirsiniz."
    return f"Doğru kullanım için `{prefix}help` yazabilirsiniz."


def classify_error(ctx, error):
    """(kind, title, description) — description'a ham hata metni ASLA girmez."""
    err = unwrap_error(error)
    usage = usage_example(ctx)
    usage_line = f"\n\n**Örnek kullanım:** {usage}" if usage else ""
    hint_line = f"\n{_help_hint(ctx)}"

    # Sıra önemli: CommandDisabled/CommandNotAllowed, NotOwner, MissingPermissions
    # ve MemberNotFound CheckFailure/BadArgument alt sınıflarıdır.
    if isinstance(err, (commands.CommandNotFound, app_commands.CommandNotFound)):
        return (
            "not_found",
            "❌ Komut bulunamadı",
            "Aradığınız komut bulunamadı. Yazımınızı kontrol edip tekrar deneyin."
            + hint_line,
        )
    if isinstance(err, CommandDisabled):
        return (
            "disabled",
            "⛔ Komut devre dışı",
            "Bu komut bu sunucuda web panelinden kapatılmış. "
            "Gerekiyorsa sunucu yöneticisine bildirin." + hint_line,
        )
    if isinstance(err, CommandNotAllowed):
        return (
            "not_allowed",
            "❌ Yetki reddedildi",
            "Bu komutu kullanabilmek için gerekli yetkiye sahip değilsiniz. "
            "Yetki durumu sunucu yöneticisi veya web paneli üzerinden ayarlanır."
            + hint_line,
        )
    if isinstance(err, commands.NotOwner):
        return (
            "not_owner",
            "❌ Yetki reddedildi",
            "Bu komut yalnızca bot sahibi tarafından kullanılabilir." + hint_line,
        )
    if isinstance(
        err, (commands.CommandOnCooldown, app_commands.CommandOnCooldown)
    ):
        wait = format_retry_after(getattr(err, "retry_after", None))
        return (
            "cooldown",
            "⏳ Biraz bekleyin",
            f"Bu komutu tekrar kullanabilmek için **{wait}** beklemelisiniz." + hint_line,
        )
    if isinstance(
        err, (commands.BotMissingPermissions,)
    ):
        missing = ", ".join(
            f"`{p}`" for p in (getattr(err, "missing_permissions", None) or [])
        ) or "gerekli yetki(ler)"
        return (
            "bot_missing_permissions",
            "❌ Bot yetkisi eksik",
            f"Bu işlemi yapabilmem için şu yetki(ler) gerekiyor: {missing}. "
            "Yetkiyi sunucu ayarlarından verebilirsiniz." + hint_line,
        )
    if isinstance(
        err, (commands.MissingPermissions, app_commands.MissingPermissions)
    ):
        missing = ", ".join(
            f"`{p}`" for p in (getattr(err, "missing_permissions", None) or [])
        ) or "gerekli yetki(ler)"
        return (
            "missing_permissions",
            "❌ Yetki reddedildi",
            f"Bu komutu kullanabilmek için şu yetki(ler) gerekiyor: {missing}." + hint_line,
        )
    if isinstance(err, commands.MemberNotFound):
        return (
            "member_not_found",
            "❌ Üye bulunamadı",
            "Belirtilen kullanıcı bu sunucuda bulunamadı. "
            "Kullanıcıyı @etiket ile seçmeyi deneyin."
            + usage_line
            + hint_line,
        )
    if isinstance(err, commands.MissingRequiredArgument):
        param = getattr(err, "param", None)
        pname = getattr(param, "name", None) or (str(param) if param else "bir argüman")
        return (
            "missing_argument",
            "❌ Eksik bilgi",
            f"`{pname}` bilgisi eksik. Komutu doğru şekilde doldurup tekrar deneyin."
            + usage_line
            + hint_line,
        )
    if isinstance(err, commands.BadArgument):
        return (
            "bad_argument",
            "❌ Geçersiz bilgi",
            "Girdiğiniz değer bu komut için uygun değil. "
            "Değeri kontrol edip tekrar deneyin."
            + usage_line
            + hint_line,
        )
    if isinstance(err, discord.Forbidden):
        return (
            "forbidden",
            "❌ Yetkim yetersiz",
            "Bu kanalda mesaj gönderme veya embed kullanma yetkim yok. "
            "Lütfen durumu sunucu yöneticisine bildirin.",
        )
    if is_db_error(err):
        return (
            "db_error",
            "🛠️ Veritabanına ulaşılamıyor",
            "İşlem sırasında veritabanına şu an ulaşılamadı. "
            "Lütfen birkaç saniye sonra tekrar deneyin." + hint_line,
        )
    if isinstance(err, (commands.CheckFailure, app_commands.CheckFailure)):
        return (
            "check_failure",
            "❌ İşlem yapılamadı",
            "Bu komutu şu an kullanamıyorsunuz; gerekli koşul sağlanmadı. "
            "Yetkinizi ve komutun kullanım koşullarını kontrol edin." + hint_line,
        )
    return (
        "unexpected",
        "❌ Bir şeyler ters gitti",
        "Komut çalıştırılırken beklenmedik bir hata oluştu. "
        "Lütfen daha sonra tekrar deneyin. Sorun sürerse durumu "
        "sunucu yetkililerine bildirebilirsiniz." + hint_line,
    )


def build_error_message(ctx, error):
    """(embed, view, kind) üretir. embed'de ham hata metni bulunmaz."""
    kind, title, description = classify_error(ctx, error)
    color = discord.Color.orange() if kind in {"cooldown", "disabled", "db_error"} else discord.Color.red()
    embed = discord.Embed(title=title, description=description, color=color)
    usage = usage_example(ctx)
    if usage:
        help_text = (
            f"**Örnek kullanım:** {usage}\n\n{_help_hint(ctx)}\n\n"
            "Komut listesinin tamamı için `f.help` yazabilirsiniz."
        )
    else:
        help_text = _help_hint(ctx)
    # UX-I: Yardım butonu hatayı alan kişiye ait (Context.author / Interaction.user).
    _actor = getattr(ctx, "author", None) or getattr(ctx, "user", None)
    owner_id = getattr(_actor, "id", None)
    return embed, HelpButtonView(help_text, owner_id=owner_id), kind
