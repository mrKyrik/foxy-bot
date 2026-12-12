"""Commands/role_sync.py — member-role cache sync.

The sync body lives in :func:`run_role_sync` so both entry points share
it: the legacy flat prefix command `f.sync_roles` (kept here as a
prefix-only shim; primary name already English, `rol_senkronize` alias
kept) and the `/setup sync-roles` slash leaf in
``Commands/administration/setup.py`` (FINAL5-G6).
"""

from __future__ import annotations
import inspect
import logging
import discord
from discord.ext import commands
from core.checks import kumiho_check
from core.embed import EmbedBuilder
from core.i18n import t

log = logging.getLogger(__name__)


async def _resolve_loc(ctx: commands.Context) -> str:
    """Resolve the display locale for ``ctx``.

    Legacy behaviour is preserved for fake/stub DB objects (no async
    ``get_user_locale``): those keep returning ``"tr"`` instead of
    falling through to the ``en`` default.
    """
    db = getattr(getattr(ctx, "bot", None), "db", None)
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None) if getattr(ctx, "guild", None) else None,
            interaction=getattr(ctx, "interaction", None),
        )
    except Exception:
        log.exception("role_sync: locale resolution failed; continuing in tr")
        return "tr"


def _sync_embed(emoji: str, color: discord.Color, title: str, description: str, loc: str = "tr") -> discord.Embed:
    return (
        EmbedBuilder(title=f"{emoji} {title}", description=description, color=color)
        .set_footer(t("role_sync.footer", loc))
        .set_timestamp()
        .build()
    )


async def run_role_sync(ctx: commands.Context) -> None:
    """Sync member roles into the DB cache (shared leaf body)."""
    await ctx.defer(ephemeral=True)
    loc = await _resolve_loc(ctx)

    interaction = getattr(ctx, "interaction", None)
    progress_msg = None

    async def _show(embed: discord.Embed) -> None:
        nonlocal progress_msg
        if interaction is not None:
            await interaction.edit_original_response(embed=embed)
        elif progress_msg is None:
            progress_msg = await ctx.send(embed=embed)
        else:
            await progress_msg.edit(embed=embed)

    await _show(_sync_embed(
        "🔄", discord.Color.blurple(), t("role_sync.progress_title", loc),
        t("role_sync.progress_body", loc),
        loc,
    ))

    events = []
    guild = ctx.guild
    member_count = 0
    role_count = 0

    # Switch check: do not sync while role logs are off (mod_role_on == 0).
    if hasattr(ctx.bot, "db"):
        db_row = await ctx.bot.db.fetchone("SELECT * FROM db_log_settings WHERE guild_id=?", str(guild.id))
        # When the switch is off we do not log, so stop here.
        if db_row and dict(db_row).get("mod_role_on") == 0:
            await _show(_sync_embed(
                "❌", discord.Color.red(), t("role_sync.logs_off_title", loc),
                t("role_sync.logs_off_body", loc),
                loc,
            ))
            return

    for member in guild.members:
        if member.bot: continue

        # Member roles, excluding the @everyone role.
        roles = [r for r in member.roles if r.id != guild.id]
        if not roles: continue

        member_count += 1
        if hasattr(ctx.bot, "db"):
            await ctx.bot.db.update_user_cache(str(member.id), member.name, member.display_avatar.url)

        for role in roles:
            if hasattr(ctx.bot, "db"):
                await ctx.bot.db.update_role_cache(str(guild.id), str(role.id), role.name)

            events.append((
                str(guild.id),
                str(member.id),
                str(role.id),
                role.name
            ))
            role_count += 1

    if events and hasattr(ctx.bot, "db") and hasattr(ctx.bot.db, "sync_user_roles_bulk"):
        await ctx.bot.db.sync_user_roles_bulk(str(guild.id), events)

    await _show(_sync_embed(
        "✅", discord.Color.green(), t("role_sync.done_title", loc),
        t("role_sync.done_body", loc, members=member_count, roles=role_count),
        loc,
    ))


class RoleSync(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """Role synchronization (legacy prefix entry point)."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot

    @commands.command(name="sync_roles", aliases=["rol_senkronize", "rolesync"], description="Kullanıcı rollerini veritabanıyla senkronize eder (eski prefix yolu).")
    @kumiho_check("owner")
    async def sync_roles(self, ctx: commands.Context) -> None:
        """Sync member roles with the database (legacy prefix path).

**Usage:** `{prefix}sync_roles` • `/setup sync-roles`"""
        await run_role_sync(ctx)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RoleSync(bot))
