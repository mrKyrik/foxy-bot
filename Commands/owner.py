from __future__ import annotations
"""
Commands/owner.py
-----------------
Bot-owner command suite.

Ban state lives in SQL tables instead of JSON files:
  * bot_bans   -> global bot bans
  * eco_bans   -> economy bans

Economy coin operations go through the Economy cog when available.

Slash grouping (FINAL5-G6): the `/givemoney`, `/takemoney`, `/ecoban`,
`/ecounban`, `/botban` and `/botunban` top-level slots merge into one
hybrid group `/owner` with leaves `eco-give`, `eco-take`, `ban` and
`intent-summary` (GAP-G15-P0 Phase 0 counters). `/sync` stays top-level
on purpose. No guild-admin permission check is added here: the bot-owner
`cog_check` below remains the only gate. Legacy flat prefix names
keep working via prefix-only shims (no slash slot consumed).
"""

import inspect
import logging
import os
import typing

import discord
from discord import app_commands
from discord.app_commands import locale_str
from discord.ext import commands

from core.embed import error_embed, standard_embed, success_embed, usage_embed
from core.i18n import plural, t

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
        log.exception("owner: locale resolution failed; continuing in tr")
        return "tr"

_EXTRA_ADMINS = os.getenv("EXTRA_ADMIN_IDS", "")
_ALLOWED_IDS: frozenset[int] = frozenset(int(i.strip()) for i in _EXTRA_ADMINS.split(",") if i.strip().isdigit())


def _drop_utils_owner_alias() -> None:
    """Remove the `owner` prefix alias from Utils' `owners` command.

    FINAL5-G6: the `/owner` group takes the `owner` name. Utils loads
    after this cog and its `owners` command carries aliases=["owner"],
    which would raise CommandRegistrationError and take the whole Utils
    cog (ping/about/avatar/banner/userinfo/owners) down with it. Dropping
    that single alias keeps `f.owners` and `/owners` untouched; bare
    `f.owner` now opens the owner group instead.

    Note: the extension loader re-execs utils.py fresh, so this strip
    covers direct import/add_cog paths; main.load_cogs retries the
    Utils extension the same way for the loader path.
    """
    try:
        from Commands.utils import Utils as _UtilsCog

        owners_cmd = _UtilsCog.owners
        aliases = list(getattr(owners_cmd, "aliases", []) or [])
        if "owner" in aliases:
            owners_cmd.aliases = [a for a in aliases if a != "owner"]
            # Command.copy() rebuilds from __original_kwargs__, so clean both.
            orig_kwargs = getattr(owners_cmd, "__original_kwargs__", None)
            if isinstance(orig_kwargs, dict) and orig_kwargs.get("aliases"):
                orig_kwargs["aliases"] = [a for a in orig_kwargs["aliases"] if a != "owner"]
            log.info("Removed colliding 'owner' alias from Utils.owners (superseded by /owner group).")
    except Exception:
        log.warning("Could not pre-clean Utils.owners alias; Utils cog load may fail.", exc_info=True)


_drop_utils_owner_alias()


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Send after defer: followup on slash (visibility preserved), ctx.send on prefix."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


class Owner(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """
    Premium developer and server owner command suite.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot


    @property
    def db(self):
        return self.bot.db

    # ── Auth check ────────────────────────────────────────────────────────────

    async def cog_check(self, ctx: commands.Context) -> bool:
        if ctx.author.id in _ALLOWED_IDS:
            return True

        owner_env = [o.strip() for o in (os.getenv("OWNER_ID") or "").split(",") if o.strip()]
        if str(ctx.author.id) in owner_env:
            return True

        try:
            if await self.bot.is_owner(ctx.author):
                return True
        except Exception:
            log.exception("Owner cog_check: is_owner() check failed, access denied")

        loc = await _resolve_loc(ctx)
        # On the slash path, report the denial as an ephemeral embed (keeps the channel clean).
        if getattr(ctx, "interaction", None) is not None:
            await ctx.interaction.response.send_message(
                embed=error_embed(
                    t("owner.only_owner_title", loc),
                    t("owner.only_owner_body", loc),
                    footer=t("owner.only_owner_footer", loc),
                ),
                ephemeral=True,
            )
            return False

        raise commands.NotOwner(t("owner.only_owner_body", loc))

    # ── User resolver ─────────────────────────────────────────────────────────

    async def _resolve_user(self, ctx: commands.Context, target: str, loc: str = "tr") -> tuple[str | None, str]:
        """Resolves mention, ID or username to (user_id_str, display_str)."""
        if not target:
            return None, ""
        cleaned = target.replace("<@", "").replace(">", "").replace("!", "").strip()
        if cleaned.isdigit():
            try:
                u = await self.bot.fetch_user(int(cleaned))
                return cleaned, u.mention
            except Exception:
                return cleaned, t("owner.unresolved_user", loc, user_id=cleaned)
        if ctx.guild:
            t_lower = target.lower()
            for m in ctx.guild.members:
                if t_lower in (m.name.lower(), m.display_name.lower()):
                    return str(m.id), m.mention
        return None, ""

    async def _resolve_target(
        self, ctx: commands.Context, target: typing.Any, loc: str = "tr"
    ) -> tuple[str | None, str]:
        """Resolve a slash-picked Member/User or a legacy prefix string."""
        if isinstance(target, (discord.Member, discord.User)):
            return str(target.id), target.mention
        return await self._resolve_user(ctx, str(target) if target is not None else "", loc)

    async def _eco_upsert(self, user_id: str, guild_id: str) -> None:
        await self.db.execute(
            "INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)",
            user_id, guild_id,
        )

    # ── Owner group and economy admin leaves ────────────────────────────────

    @commands.hybrid_group(
        name="owner",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.owner.help"),
    )
    @commands.guild_only()
    async def owner_group(self, ctx: commands.Context) -> None:
        """Owner group entry point.

        Slash: pick a sub-command (`/owner eco-give|eco-take|ban|intent-summary`).
        Bare invocation shows the available sub-commands.

        **Usage:** `{prefix}owner` • `/owner eco-give|eco-take|ban|intent-summary`
        Legacy flat prefix names (`f.givemoney`, `f.ecoban`, ...) keep
        working via the prefix-only shims below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(ctx)
        await _send(ctx, embed=usage_embed(
            "/owner eco-give|eco-take|ban|intent-summary",
            description=t("owner.usage_body", loc),
            locale=loc,
        ))

    @owner_group.command(
        name="eco-give",
        aliases=["ecogive", "mint"],
        description=app_commands.locale_str("cmd.eco-give.help"),
    )
    @commands.guild_only()
    @app_commands.describe(
        target=locale_str("owner.param_target"),
        amount=locale_str("owner.eco_give.amount_param"),
    )
    async def eco_give(
        self,
        ctx: commands.Context,
        target: typing.Optional[discord.Member] = None,
        amount: typing.Optional[int] = None,
    ) -> None:
        """Add economy balance to a user.

**Usage:** `{prefix}owner eco-give <@user> <amount>` • `/owner eco-give target:<user> amount:<amount>`
Legacy prefix `f.givemoney` also works (prefix-only shim below)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(ctx)
        if not target or amount is None or amount <= 0:
            return await _send(ctx, embed=usage_embed(
                t("owner.eco_give.usage", loc),
                description=t("owner.eco_give.usage_body", loc),
                locale=loc,
            ))

        user_id, mention = await self._resolve_target(ctx, target, loc)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                t("owner.user_not_found_title", loc),
                t("owner.user_not_found_body", loc),
                footer="Kumiho • /owner eco-give",
            ))

        eco_cog = self.bot.get_cog("Economy")
        if eco_cog:
            await eco_cog.add_wallet(ctx.guild.id, int(user_id), amount)
        else:
            await self._eco_upsert(user_id, str(ctx.guild.id))
            await self.db.execute(
                "UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?",
                amount, user_id, str(ctx.guild.id),
            )

        log.info("owner eco-give: %s coins -> user %s by %s", amount, user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            t("owner.eco_give.added_title", loc),
            t("owner.eco_give.added_body", loc, mention=mention, amount=f"{amount:,}"),
            discord.Color.green(),
            footer="Kumiho • /owner eco-give",
            fields=[
                (t("owner.field_subject_user", loc), mention, True),
                (t("owner.field_amount", loc), t("owner.eco_give.amount_value", loc, amount=f"{amount:,}"), True),
                (t("owner.field_authority", loc), ctx.author.mention, True),
            ],
        ))

    @owner_group.command(
        name="eco-take",
        aliases=["ecotake"],
        description=app_commands.locale_str("cmd.eco-take.help"),
    )
    @commands.guild_only()
    @app_commands.describe(
        target=locale_str("owner.param_target"),
        amount=locale_str("owner.eco_take.amount_param"),
    )
    async def eco_take(
        self,
        ctx: commands.Context,
        target: typing.Optional[discord.Member] = None,
        amount: typing.Optional[int] = None,
    ) -> None:
        """Remove economy balance from a user.

**Usage:** `{prefix}owner eco-take <@user> <amount>` • `/owner eco-take target:<user> amount:<amount>`
Legacy prefix `f.takemoney` also works (prefix-only shim below)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(ctx)
        if not target or amount is None or amount <= 0:
            return await _send(ctx, embed=usage_embed(
                t("owner.eco_take.usage", loc),
                description=t("owner.eco_take.usage_body", loc),
                locale=loc,
            ))

        user_id, mention = await self._resolve_target(ctx, target, loc)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                t("owner.user_not_found_title", loc),
                t("owner.user_not_found_body", loc),
                footer="Kumiho • /owner eco-take",
            ))

        await self._eco_upsert(user_id, str(ctx.guild.id))
        await self.db.execute(
            "UPDATE economy SET wallet=MAX(0, wallet-?) WHERE user_id=? AND guild_id=?",
            amount, user_id, str(ctx.guild.id),
        )
        log.info("owner eco-take: %s coins <- user %s by %s", amount, user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            t("owner.eco_take.deducted_title", loc),
            t("owner.eco_take.deducted_body", loc, mention=mention, amount=f"{amount:,}"),
            discord.Color.orange(),
            footer="Kumiho • /owner eco-take",
            fields=[
                (t("owner.field_subject_user", loc), mention, True),
                (t("owner.field_amount", loc), t("owner.eco_take.amount_at_most_value", loc, amount=f"{amount:,}"), True),
                (t("owner.field_authority", loc), ctx.author.mention, True),
            ],
        ))

    # ── Bot-wide ban leaves (merged: eco/bot x ban/unban) ───────────────────

    @owner_group.command(
        name="ban",
        description=app_commands.locale_str("cmd.owner-ban.help"),
    )
    @commands.guild_only()
    @app_commands.describe(
        target=locale_str("owner.param_target"),
        system=locale_str("owner.ban.system_param"),
        action=locale_str("owner.ban.action_param"),
    )
    @app_commands.choices(
        system=[
            app_commands.Choice(name="eco", value="eco"),
            app_commands.Choice(name="bot", value="bot"),
        ],
        action=[
            app_commands.Choice(name="ban", value="ban"),
            app_commands.Choice(name="unban", value="unban"),
        ],
    )
    async def owner_ban(
        self,
        ctx: commands.Context,
        target: typing.Optional[discord.Member] = None,
        system: str = "eco",
        action: str = "ban",
    ) -> None:
        """Ban or unban a user in the eco or bot system.

**Usage:** `{prefix}owner ban <@user> [eco|bot] [ban|unban]` • `/owner ban target:<user> system:<eco|bot> action:<ban|unban>`
Legacy prefixes `f.ecoban`, `f.ecounban`, `f.botban`, `f.botunban` also work (shims below)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(ctx)
        if not target or system not in ("eco", "bot") or action not in ("ban", "unban"):
            return await _send(ctx, embed=usage_embed(
                t("owner.ban.usage", loc),
                description=t("owner.ban.usage_body", loc),
                locale=loc,
            ))
        user_id, mention = await self._resolve_target(ctx, target, loc)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                t("owner.user_not_found_title", loc),
                t("owner.ban.user_not_found_body", loc),
                footer="Kumiho • /owner ban",
            ))

        await self._ensure_ban_tables()
        table = "eco_bans" if system == "eco" else "bot_bans"
        system_label = t("owner.ban.system_eco", loc) if system == "eco" else t("owner.ban.system_bot", loc)
        if action == "ban":
            await self.db.execute(
                f"INSERT OR IGNORE INTO {table} (user_id) VALUES (?)", user_id
            )
            title = t("owner.ban.title_banned", loc, system=system_label)
            description = t(
                "owner.ban.banned_eco" if system == "eco" else "owner.ban.banned_bot",
                loc, mention=mention,
            )
            color = discord.Color.red()
        else:
            await self.db.execute(f"DELETE FROM {table} WHERE user_id=?", user_id)
            title = t("owner.ban.title_unbanned", loc, system=system_label)
            description = t(
                "owner.ban.unbanned_eco" if system == "eco" else "owner.ban.unbanned_bot",
                loc, mention=mention,
            )
            color = discord.Color.green()
        log.info("owner ban: system=%s action=%s user %s by %s", system, action, user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            title,
            description,
            color,
            footer="Kumiho • /owner ban",
            fields=[
                (t("owner.field_subject_user", loc), mention, True),
                (t("owner.field_system", loc), f"`{system}`", True),
                (t("owner.field_authority", loc), ctx.author.mention, True),
            ],
        ))

    # ── Legacy prefix-only shims (no slash slot consumed) ───────────────────

    @commands.command(
        name="givemoney",
        aliases=["ecogive", "mint"],
        description="Adds economy balance to a user (legacy prefix path).",
    )
    @commands.guild_only()
    async def givemoney(
        self, ctx: commands.Context, target: str = None, amount: int = None
    ) -> None:
        """Add economy balance to a user (legacy prefix path).

**Usage:** `{prefix}givemoney <@user/ID/username> <amount>` • `/owner eco-give target:<user> amount:<amount>`"""
        await self.eco_give.callback(self, ctx, target, amount)

    @commands.command(
        name="takemoney",
        aliases=["ecotake"],
        description="Removes economy balance from a user (legacy prefix path).",
    )
    @commands.guild_only()
    async def takemoney(
        self, ctx: commands.Context, target: str = None, amount: int = None
    ) -> None:
        """Remove economy balance from a user (legacy prefix path).

**Usage:** `{prefix}takemoney <@user/ID/username> <amount>` • `/owner eco-take target:<user> amount:<amount>`"""
        await self.eco_take.callback(self, ctx, target, amount)

    @commands.command(
        name="ecoban",
        aliases=["economyban"],
        description="Bans a user from the economy system (legacy prefix path).",
    )
    @commands.guild_only()
    async def ecoban(self, ctx: commands.Context, target: str = None) -> None:
        """Ban a user from the economy system (legacy prefix path).

**Usage:** `{prefix}ecoban <@user/ID/username>` • `/owner ban target:<user> system:eco action:ban`"""
        await self.owner_ban.callback(self, ctx, target, "eco", "ban")

    @commands.command(
        name="ecounban",
        aliases=["economyunban"],
        description="Removes a user's economy ban (legacy prefix path).",
    )
    @commands.guild_only()
    async def ecounban(self, ctx: commands.Context, target: str = None) -> None:
        """Remove a user's economy ban (legacy prefix path).

**Usage:** `{prefix}ecounban <@user/ID/username>` • `/owner ban target:<user> system:eco action:unban`"""
        await self.owner_ban.callback(self, ctx, target, "eco", "unban")

    @commands.command(
        name="botban",
        aliases=["banbot"],
        description="Bans a user from using the bot (legacy prefix path).",
    )
    @commands.guild_only()
    async def botban(self, ctx: commands.Context, target: str = None) -> None:
        """Ban a user from using the bot (legacy prefix path).

**Usage:** `{prefix}botban <@user/ID/username>` • `/owner ban target:<user> system:bot action:ban`"""
        await self.owner_ban.callback(self, ctx, target, "bot", "ban")

    @commands.command(
        name="botunban",
        aliases=["unbanbot"],
        description="Removes a user's bot ban (legacy prefix path).",
    )
    @commands.guild_only()
    async def botunban(self, ctx: commands.Context, target: str = None) -> None:
        """Remove a user's bot ban (legacy prefix path).

**Usage:** `{prefix}botunban <@user/ID/username>` • `/owner ban target:<user> system:bot action:unban`"""
        await self.owner_ban.callback(self, ctx, target, "bot", "unban")

    # ── AI Phase 0 intent-gap summary ─────────────────────────────────────────

    @owner_group.command(
        name="intent-summary",
        description=app_commands.locale_str("cmd.intent-summary.help"),
    )
    @commands.guild_only()
    async def intent_summary(self, ctx: commands.Context) -> None:
        """Show the top missed intents counted by Phase 0 (owner only).

        The Owner cog_check above is the gate: non-owners never reach
        this body. Only normalized tokens/catalog names are shown.

**Usage:** `{prefix}owner intent-summary` • `/owner intent-summary`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(ctx)
        summary = {}
        getter = getattr(self.db, "get_intent_metric_summary", None)
        if getter is not None and inspect.iscoroutinefunction(getter):
            try:
                summary = await getter(20) or {}
            except Exception:
                log.exception("Intent metric summary failed; showing empty summary")
                summary = {}
        fields = []
        for kind, label_key in (
            ("unknown_command", "owner.intent_summary.label_unknown_command"),
            ("help_miss", "owner.intent_summary.label_help_miss"),
            ("invalid_argument", "owner.intent_summary.label_invalid_argument"),
            ("help_hit", "owner.intent_summary.label_help_hit"),
        ):
            rows = summary.get(kind) or []
            if rows:
                value = "\n".join(
                    t(
                        "owner.intent_summary.line_value",
                        loc,
                        intent=key,
                        count=count,
                    )
                    for key, count in rows
                )
            else:
                value = t("owner.intent_summary.body_empty", loc)
            fields.append((t(label_key, loc), value, False))
        await _send(ctx, embed=standard_embed(
            t("owner.intent_summary.title", loc),
            fields=fields,
            footer="Kumiho • /owner intent-summary",
        ))

    # ── Slash sync ────────────────────────────────────────────────────────────

    @commands.hybrid_command(name="sync", description=app_commands.locale_str("cmd.sync.help"))
    @commands.is_owner()
    @commands.guild_only()
    async def sync_tree(self, ctx: commands.Context) -> None:
        """Syncs slash commands to this server.

**Usage:** `{prefix}sync` • `/sync`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc(ctx)
        try:
            # Sync to this guild only, immediately (so it takes effect right away)
            before = len(ctx.bot.tree.get_commands())
            # FINAL-3: due to the global 100-command limit, guild-scoped
            # overflow commands are removed before copy_global_to and
            # re-added afterwards.
            _overflow = list(getattr(ctx.bot, "_slash_overflow", []) or [])
            for _cmd in _overflow:
                try:
                    ctx.bot.tree.remove_command(_cmd.name, guild=ctx.guild)
                except Exception:
                    pass
            ctx.bot.tree.copy_global_to(guild=ctx.guild)
            for _cmd in _overflow:
                try:
                    ctx.bot.tree.add_command(_cmd, guilds=[discord.Object(id=ctx.guild.id)], override=True)
                except Exception:
                    log.exception("Guild overflow command could not be re-added: /%s", _cmd.name)
            synced = await ctx.bot.tree.sync(guild=ctx.guild)
        except Exception:
            log.exception("Sync failed")
            return await _send(ctx, embed=error_embed(
                t("owner.sync.error_title", loc),
                t("owner.sync.error_body", loc),
                footer="Kumiho • /sync",
            ))

        await _send(ctx, embed=success_embed(
            t("owner.sync.success_title", loc),
            plural("owner.sync.success_body", len(synced), loc),
            footer="Kumiho • /sync",
            fields=[
                (t("owner.field_server", loc), f"`{ctx.guild.name}`", True),
                (t("owner.field_global_commands", loc), f"`{before}`", True),
                (t("owner.field_synced", loc), f"`{len(synced)}`", True),
            ],
        ))

    async def _ensure_ban_tables(self) -> None:
        await self.db.user_db.executescript("""
        CREATE TABLE IF NOT EXISTS bot_bans (
            user_id TEXT PRIMARY KEY
        );
        CREATE TABLE IF NOT EXISTS eco_bans (
            user_id TEXT PRIMARY KEY
        );
        """)
        await self.db.user_db.commit()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Owner(bot))
