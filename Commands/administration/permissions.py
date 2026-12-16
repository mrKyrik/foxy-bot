from __future__ import annotations

"""
Commands/administration/permissions.py
--------------------------------------
Command and web-panel permission management.

Surfaces (FINAL5-G1 grouping):
- Slash (single top-level slot): `/yetki rol-ekle|rol-kaldir|liste|
  komut-kapat|komut-ac|panel-ekle|panel-sil|panel-liste`. The slash
  group names are the INDEX plan names and are intentionally
  independent of the prefix rename below.
- Prefix (English primary names): `f.permission add|remove|list`,
  `f.command-disable`, `f.command-enable`,
  `f.panel-permission add|remove|list`.
- Category permissions (CATPERM): hybrid group `category-permissions`
  (TR alias `kategori-izinleri`) with `sync` (alias senkronize) and
  `set-role` (alias rol-ayarla); slash `/category-permissions sync|set-role`.
- Legacy Turkish names stay forever as aliases: `f.yetki ekle|kaldir|
  listele`, `f.komut-kapat`, `f.komut-ac`, `f.panel-yetki ekle|sil|
  listele`, plus `f.permission command-disable` style paths.

Permission rows are stored in `command_permissions.command_name`
(root qualified name, see core/checks.py); migrating existing rows to
the new roots is the integration card's job (old->new list recorded in
docs/night-shift/WALKTHROUGH.md).
"""

import asyncio
import inspect
import json
import logging

import discord
from discord import app_commands
from discord.ext import commands

from core.checks import check_panel_owner_access, kumiho_check, panel_owner_only_check
from core.embed import EmbedBuilder
from core.i18n import normalize_locale, t
from discord.app_commands import locale_str

log = logging.getLogger(__name__)

def _canonical_command_name(bot, komut_adi):
    """Canonicalize a free-text command name to its permission key (root command).

    core/checks authorizes every subcommand by its root key
    (``level reward`` -> ``level``); storing a row under a qualified
    name would silently never match. Looks up the qualified name in
    the prefix tree first, then the top-level name in the slash tree.
    Returns None when not found.
    """
    cmd = bot.get_command(komut_adi)
    if cmd is not None:
        root = getattr(cmd, "root_parent", None) or cmd
        return getattr(root, "qualified_name", None) or getattr(cmd, "name", None)
    app_cmd = discord.utils.get(bot.tree.get_commands(), name=komut_adi)
    if app_cmd is not None:
        return app_cmd.name
    return None


def _display_command_name(komut_adi):
    """Safely render user input in messages (strip backtick/newline, cap length)."""
    cleaned = str(komut_adi).replace("`", "'").replace("\r", " ").replace("\n", " ")
    return cleaned[:100]


_PANEL_LEVELS = {"read": "perm.level_read", "write": "perm.level_write"}


async def _resolve_ctx_loc(ctx, bot=None) -> str:
    """Resolve the effective locale for a command context.

    Fake/legacy DBs without a coroutine ``get_user_locale`` keep the
    legacy ``tr`` surface (same rule as main._resolve_ctx_locale).
    """
    bot = bot if bot is not None else getattr(ctx, "bot", None)
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        interaction = getattr(ctx, "interaction", None)
        return await resolve_locale(
            db,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=interaction,
        )
    except Exception:
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Send after defer: followup on slash, ctx.send on prefix (automod pattern)."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


# --- Category permissions (CATPERM): sync + role visibility ----------------

_VISIBILITY_TRUE = {"ac", "aç", "true", "1", "view", "open", "goster", "göster"}
_VISIBILITY_FALSE = {"kapat", "false", "0", "hide", "close", "gizle"}


def _parse_visibility(value):
    """Map a visibility token (ac/kapat, also EN synonyms) to True/False/None."""
    if isinstance(value, bool):
        return value
    token = str(getattr(value, "value", value) or "").strip().lower()
    if token in _VISIBILITY_TRUE:
        return True
    if token in _VISIBILITY_FALSE:
        return False
    return None


def _is_category_channel(channel) -> bool:
    """True for a real CategoryChannel (structural fallback for test fakes)."""
    if isinstance(channel, discord.CategoryChannel):
        return True
    return isinstance(getattr(channel, "channels", None), (list, tuple))


def _validate_category(channel, locale="tr"):
    """Return a localized error message when `channel` is not a category, else None."""
    if channel is None:
        return t("perm.category_required", locale)
    if not _is_category_channel(channel):
        return t("perm.not_a_category", locale)
    return None


def _category_channels(category):
    """Channels under a category as a list ([] when absent/empty)."""
    return list(getattr(category, "channels", None) or [])


def _category_overwrites(category):
    """Category permission overwrites as a {target: overwrite} dict copy."""
    overwrites = getattr(category, "overwrites", None) or {}
    try:
        return dict(overwrites)
    except (TypeError, ValueError):
        return {}


def _copy_overwrite(overwrite):
    """Copy a PermissionOverwrite (True/False/None per flag preserved).

    This discord.py version has no ``to_dict()`` on PermissionOverwrite, so
    rebuild from ``Permissions.VALID_FLAGS``. Dict / duck-typed inputs are
    tolerated for test fakes.
    """
    if isinstance(overwrite, dict):
        values = {k: v for k, v in overwrite.items() if k in discord.Permissions.VALID_FLAGS}
        return discord.PermissionOverwrite(**values)
    values = {}
    for flag in discord.Permissions.VALID_FLAGS:
        if hasattr(overwrite, flag):
            values[flag] = getattr(overwrite, flag)
    if isinstance(overwrite, discord.PermissionOverwrite) or values:
        return discord.PermissionOverwrite(**values)
    return overwrite


def _channel_label(channel) -> str:
    name = getattr(channel, "name", None)
    if name:
        return f"#{name}"
    ch_id = getattr(channel, "id", None)
    return f"<#{ch_id}>" if ch_id is not None else str(channel)


async def _maybe_await(result):
    if inspect.isawaitable(result):
        return await result
    return result


async def _apply_overwrites_to_channels(category, *, delay: float = 0.5,
                                        on_progress=None, sleep=None):
    """Copy the category's overwrites onto every channel under it.

    Pure application logic (no command/context): per channel, per target,
    ``channel.set_permissions(target, overwrite=<copy>)``. Waits ``delay``
    seconds BETWEEN channels. A failing channel is collected and iteration
    continues. ``on_progress(done, total, channel)`` is awaited/called after
    each channel when given. Returns ``(applied_count, failures)`` where
    failures is a list of ``(label, error)`` tuples.
    """
    sleep = sleep or asyncio.sleep
    overwrites = list(_category_overwrites(category).items())
    channels = _category_channels(category)
    total = len(channels)
    applied = 0
    failures = []
    for index, channel in enumerate(channels):
        if index > 0:
            await sleep(delay)
        try:
            for target, overwrite in overwrites:
                await channel.set_permissions(target, overwrite=_copy_overwrite(overwrite))
            applied += 1
        except Exception as exc:  # per-channel: collect, never abort the run
            failures.append((_channel_label(channel), str(exc)))
        if on_progress is not None:
            await _maybe_await(on_progress(index + 1, total, channel))
    return applied, failures


async def _apply_role_visibility(category, role, view, *, delay: float = 0.5,
                                 on_progress=None, sleep=None):
    """Set ``view_channel=view`` for ``role`` on category + all its channels."""
    sleep = sleep or asyncio.sleep
    targets = [category, *_category_channels(category)]
    total = len(targets)
    applied = 0
    failures = []
    for index, target in enumerate(targets):
        if index > 0:
            await sleep(delay)
        try:
            await target.set_permissions(role, view_channel=view)
            applied += 1
        except Exception as exc:  # per-target: collect, never abort the run
            failures.append((_channel_label(target), str(exc)))
        if on_progress is not None:
            await _maybe_await(on_progress(index + 1, total, target))
    return applied, failures


class CategorySyncConfirmView(discord.ui.View):
    """One-shot owner-only confirmation for category-permissions sync.

    Nothing is changed until the confirm button runs ``on_confirm``; cancel
    (or timeout) leaves every channel untouched. The first click claims the
    view (``_done`` set before awaiting ``on_confirm``) so a double-click
    cannot run the sync twice.
    """

    def __init__(self, owner_id, category, on_confirm=None, timeout=120, locale="tr") -> None:
        super().__init__(timeout=timeout)
        self.owner_id = owner_id
        self.category = category
        self.on_confirm = on_confirm
        self.confirmed = False
        self._done = False
        self.locale = normalize_locale(locale)
        self.btn_confirm.label = t("perm.cat_confirm_button", self.locale)
        self.btn_cancel.label = t("perm.cat_cancel_button", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                t("perm.cat_owner_only", self.locale), ephemeral=True)
            return False
        return True

    def _disable_children(self) -> None:
        for child in self.children:
            child.disabled = True

    @discord.ui.button(label="✅ Yes, sync now", style=discord.ButtonStyle.danger)
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send(t("perm.cat_already_used", self.locale), ephemeral=True)
        self._done = True
        self.confirmed = True
        self.stop()
        self._disable_children()
        if self.on_confirm is not None:
            await self.on_confirm(interaction)

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.secondary)
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send(t("perm.cat_already_used", self.locale), ephemeral=True)
        self._done = True
        self.confirmed = False
        self.stop()
        self._disable_children()
        try:
            message = getattr(interaction, "message", None)
            if message is not None:
                await message.edit(
                    content=t("perm.cat_cancelled", self.locale),
                    view=None,
                )
        except discord.HTTPException:
            pass



class Permissions(commands.Cog):
    category = "Yetkilendirme"
    category_emoji = "🛡️"
    """Lets you manage command permissions through Discord."""

    def __init__(self, bot):
        self.category = "Yetkilendirme"
        self.category_emoji = "🛡️"
        self.bot = bot

    def _command_exists(self, name: str) -> bool:
        """True if `name` resolves to a top-level or sub command (any surface)."""
        if self.bot.get_command(name):
            return True
        stack = list(self.bot.tree.get_commands())
        while stack:
            cmd = stack.pop()
            if cmd.name == name:
                return True
            stack.extend(getattr(cmd, "commands", []))
        return False

    async def _panel_owner_denied(self, ctx, loc) -> None:
        """Audit-log and refuse a panel-permission attempt by a non-owner.

        Mirrors web ``verify_owner_access`` (flow13-panelperm C1): only the
        true guild owner or a bot owner may grant/revoke/list panel
        tiers — a guild Administrator passes ``kumiho_check("owner")``
        but must not pass here. The decorator check normally rejects
        first; this body guard also covers direct/prefix leaf calls.
        """
        actor_id = getattr(getattr(ctx, "author", None), "id", None)
        guild_id = getattr(getattr(ctx, "guild", None), "id", None)
        log.warning(
            "panel-permission DENIED (non-owner): actor=%s guild=%s command=%s",
            actor_id, guild_id, getattr(getattr(ctx, "command", None), "qualified_name", None),
        )
        await _send(ctx, embed=EmbedBuilder(
            title=t("perm.error_title", loc),
            description=t("perm.panel_owner_only", loc),
            color=discord.Color.red(),
        ).build())

    async def _panel_grant(self, ctx: commands.Context, hedef, level_value: str) -> None:
        """Shared body for the panel-permission grant leaves (slash + prefix)."""
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        if not check_panel_owner_access(ctx):
            return await self._panel_owner_denied(ctx, loc)
        level_value = (level_value or "").lower()
        if level_value not in _PANEL_LEVELS:
            return await _send(ctx, embed=EmbedBuilder(
                title=t("perm.error_title", loc),
                description=t("perm.panel_invalid_level", loc),
                color=discord.Color.red(),
            ).build())
        hedef_id = str(hedef.id)
        hedef_type = "role" if isinstance(hedef, discord.Role) else "user"

        await self.bot.db.execute('''INSERT INTO panel_access_controls (guild_id, target_id, target_type, permission_level)
                     VALUES (?, ?, ?, ?)
                     ON CONFLICT(guild_id, target_id)
                     DO UPDATE SET permission_level = excluded.permission_level, target_type = excluded.target_type''',
                  str(ctx.guild.id), hedef_id, hedef_type, level_value)
        log.info(
            "panel-permission grant audit: actor=%s guild=%s target=%s type=%s level=%s",
            getattr(getattr(ctx, "author", None), "id", None), ctx.guild.id,
            hedef_id, hedef_type, level_value,
        )

        embed = EmbedBuilder(
            title=t("perm.panel_granted_title", loc),
            description=t("perm.panel_granted_body", loc, target=hedef.mention, level=t(_PANEL_LEVELS[level_value], loc)),
            color=discord.Color.green(),
        ).build()
        await _send(ctx, embed=embed)

    @commands.hybrid_group(
        name="yetki",
        aliases=["permission"],
        invoke_without_command=True,
        description="Manage command and panel permissions",
    )
    @kumiho_check("owner")
    async def yetki_group(self, ctx: commands.Context) -> None:
        """Permission group entry point: list the sub-commands.

        **Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
        Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        embed = EmbedBuilder(
            title=t("perm.group_title", loc),
            description=t("perm.group_body", loc),
            color=discord.Color.blue(),
        ).build()
        await _send(ctx, embed=embed)

    @yetki_group.command(
        name="rol-ekle",
        aliases=["add", "ekle"],
        description="Grant a role permission to use a command",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        komut_adi=locale_str("perm.param_command_grant"),
        rol=locale_str("perm.param_role_grant"),
    )
    async def yetki_ekle(self, ctx: commands.Context, komut_adi: str, rol: discord.Role):
        """Grant a role permission to use a command.

        **Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
        Legacy prefix `f.yetki ekle ...` kept as alias."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await _send(ctx, embed=EmbedBuilder(title=t("perm.error_title", loc), description=t("perm.command_not_found", loc, command=_display_command_name(komut_adi)), color=discord.Color.red()).build())
        komut_adi = canonical

        row = await self.bot.db.fetchone("SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(ctx.guild.id), komut_adi)


        allowed_roles = []
        if row and row[0]:
            try:
                allowed_roles = json.loads(row[0])
            except (json.JSONDecodeError, TypeError) as e:
                log.warning("Corrupt allowed_roles JSON (permission add), falling back to []: %s", e)

        if str(rol.id) not in allowed_roles:
            allowed_roles.append(str(rol.id))

        roles_json = json.dumps(allowed_roles)

        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 1, ?)
                            ON CONFLICT(guild_id, command_name)
                            DO UPDATE SET allowed_roles=excluded.allowed_roles''',
                         str(ctx.guild.id), komut_adi, roles_json)

        await _send(ctx, embed=EmbedBuilder(title=t("perm.granted_title", loc), description=t("perm.granted_body", loc, command=komut_adi, role=rol.mention), color=discord.Color.green()).build())

    @yetki_group.command(
        name="rol-kaldir",
        aliases=["remove", "kaldir"],
        description="Remove a role's permission for a command",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        komut_adi=locale_str("perm.param_command_remove"),
        rol=locale_str("perm.param_role_remove"),
    )
    async def yetki_kaldir(self, ctx: commands.Context, komut_adi: str, rol: discord.Role):
        """Remove a role's permission for a command.

        **Usage:** `{prefix}permission remove <komut> <@rol>` • `/yetki rol-kaldir komut_adi:<komut> rol:<rol>`
        Legacy prefix `f.yetki kaldir ...` kept as alias."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        # No existence check: fall back to the raw input when no canonical
        # root exists (legacy qualified-name rows still findable).
        komut_adi = _canonical_command_name(self.bot, komut_adi) or komut_adi
        row = await self.bot.db.fetchone("SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(ctx.guild.id), komut_adi)


        if not row or not row[0]:
            return await _send(ctx, embed=EmbedBuilder(title=t("perm.error_title", loc), description=t("perm.no_special_role", loc), color=discord.Color.red()).build())

        try:
            allowed_roles = json.loads(row[0])
        except (json.JSONDecodeError, TypeError) as e:
            log.warning("Corrupt allowed_roles JSON (permission remove), falling back to []: %s", e)
            allowed_roles = []

        if str(rol.id) in allowed_roles:
            allowed_roles.remove(str(rol.id))

        roles_json = json.dumps(allowed_roles)

        await self.bot.db.execute("UPDATE command_permissions SET allowed_roles = ? WHERE guild_id = ? AND command_name = ?",
                         roles_json, str(ctx.guild.id), komut_adi)

        await _send(ctx, embed=EmbedBuilder(title=t("perm.revoked_title", loc), description=t("perm.revoked_body", loc, command=komut_adi, role=rol.mention), color=discord.Color.green()).build())

    @yetki_group.command(
        name="liste",
        aliases=["list", "listele"],
        description="List this server's custom command permissions",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def yetki_listele(self, ctx: commands.Context):
        """List this server's custom command permissions.

        **Usage:** `{prefix}permission list` • `/yetki liste`
        Legacy prefix `f.yetki listele` kept as alias."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        rows = await self.bot.db.fetchall("SELECT command_name, allowed_roles FROM command_permissions WHERE guild_id = ?", str(ctx.guild.id))

        if not rows:
            return await _send(ctx, content=t("perm.list_empty", loc))

        embed = EmbedBuilder(title=t("perm.list_title", loc), color=discord.Color.blue()).build()
        for row in rows:
            cmd_name, roles_str = row["command_name"], row["allowed_roles"]
            if not roles_str or roles_str == '[]':
                continue
            try:
                role_ids = json.loads(roles_str)
                roles_mentions = [f"<@&{r_id}>" for r_id in role_ids]
                embed.add_field(name=f"/{cmd_name}", value=", ".join(roles_mentions), inline=False)
            except (json.JSONDecodeError, TypeError) as e:
                log.warning("Corrupt allowed_roles JSON (permission list), skipping row: %s", e)

        if not embed.fields:
            return await _send(ctx, content=t("perm.list_empty", loc))

        await _send(ctx, embed=embed)

    @yetki_group.command(
        name="komut-kapat",
        aliases=["command-disable"],
        description="Disable a command server-wide.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(komut_adi=locale_str("perm.param_command_disable"))
    async def komut_kapat(self, ctx: commands.Context, komut_adi: str):
        """Disable a command server-wide.

        **Usage:** `{prefix}command-disable <komut>` • `/yetki komut-kapat komut_adi:<komut>`
        Legacy prefix `f.komut-kapat` kept as alias (top-level shim below)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await _send(ctx, content=t("perm.command_not_found_x", loc, command=_display_command_name(komut_adi)))
        komut_adi = canonical


        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 0, '[]')
                            ON CONFLICT(guild_id, command_name)
                            DO UPDATE SET is_enabled=0''', str(ctx.guild.id), komut_adi)

        await _send(ctx, embed=EmbedBuilder(
            title=t("perm.disabled_title", loc),
            description=t("perm.disabled_body", loc, command=komut_adi, actor=ctx.author.mention),
            color=discord.Color.red(),
        ).build())

    @yetki_group.command(
        name="komut-ac",
        aliases=["command-enable"],
        description="Re-enable a disabled command server-wide.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(komut_adi=locale_str("perm.param_command_enable"))
    async def komut_ac(self, ctx: commands.Context, komut_adi: str):
        """Re-enable a command server-wide.

        **Usage:** `{prefix}command-enable <komut>` • `/yetki komut-ac komut_adi:<komut>`
        Legacy prefix `f.komut-ac` kept as alias (top-level shim below)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await _send(ctx, content=t("perm.command_not_found_x", loc, command=_display_command_name(komut_adi)))
        komut_adi = canonical


        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 1, '[]')
                            ON CONFLICT(guild_id, command_name)
                            DO UPDATE SET is_enabled=1''', str(ctx.guild.id), komut_adi)

        await _send(ctx, embed=EmbedBuilder(
            title=t("perm.enabled_title", loc),
            description=t("perm.enabled_body", loc, command=komut_adi, actor=ctx.author.mention),
            color=discord.Color.green(),
        ).build())

    @yetki_group.command(
        name="panel-ekle",
        description="Grant web panel access to a role or member.",
    )
    @kumiho_check("owner")
    @panel_owner_only_check()
    @app_commands.default_permissions(administrator=True)
    @app_commands.choices(seviye=[
        app_commands.Choice(name=locale_str("perm.level_read"), value="read"),
        app_commands.Choice(name=locale_str("perm.level_write"), value="write"),
    ])
    @app_commands.describe(
        hedef=locale_str("perm.param_target_grant"),
        seviye=locale_str("perm.param_level"),
    )
    async def panel_yetki_ekle(self, ctx: commands.Context, hedef: discord.Role | discord.Member | discord.User, seviye: app_commands.Choice[str]):
        """Grant a role/member web-panel access.

        **Usage:** `{prefix}panel-permission add <hedef> <read|write>` • `/yetki panel-ekle hedef:<hedef> seviye:<seviye>`"""
        await ctx.defer(ephemeral=True)
        await self._panel_grant(ctx, hedef, seviye.value)

    @yetki_group.command(
        name="panel-sil",
        description="Remove a role or member's web panel access.",
    )
    @kumiho_check("owner")
    @panel_owner_only_check()
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(hedef=locale_str("perm.param_target_remove"))
    async def panel_yetki_sil(self, ctx: commands.Context, hedef: discord.Role | discord.Member | discord.User):
        """Remove a role/member's web-panel access.

        **Usage:** `{prefix}panel-permission remove <hedef>` • `/yetki panel-sil hedef:<hedef>`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        if not check_panel_owner_access(ctx):
            return await self._panel_owner_denied(ctx, loc)
        await self.bot.db.execute("DELETE FROM panel_access_controls WHERE guild_id = ? AND target_id = ?",
                                  str(ctx.guild.id), str(hedef.id))
        log.info(
            "panel-permission revoke audit: actor=%s guild=%s target=%s",
            getattr(getattr(ctx, "author", None), "id", None), ctx.guild.id, hedef.id,
        )

        embed = EmbedBuilder(
            title=t("perm.panel_removed_title", loc),
            description=t("perm.panel_removed_body", loc, target=hedef.mention),
            color=discord.Color.red(),
        ).build()
        await _send(ctx, embed=embed)

    @yetki_group.command(
        name="panel-liste",
        description="List people and roles with web panel access.",
    )
    @kumiho_check("owner")
    @panel_owner_only_check()
    @app_commands.default_permissions(administrator=True)
    async def panel_yetki_listele(self, ctx: commands.Context):
        """List web-panel permission holders.

        **Usage:** `{prefix}panel-permission list` • `/yetki panel-liste`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        if not check_panel_owner_access(ctx):
            return await self._panel_owner_denied(ctx, loc)
        rows = await self.bot.db.fetchall("SELECT target_id, target_type, permission_level FROM panel_access_controls WHERE guild_id = ?", str(ctx.guild.id))
        if not rows:
            return await _send(ctx, embed=EmbedBuilder(
                title=t("perm.panel_list_title", loc),
                description=t("perm.panel_none", loc),
                color=discord.Color.blue(),
            ).build())

        embed = EmbedBuilder(title=t("perm.panel_list_title_full", loc), color=discord.Color.blue()).build()
        for row in rows:
            target_id, target_type, perm_level = row["target_id"], row["target_type"], row["permission_level"]
            mention = f"<@&{target_id}>" if target_type == "role" else f"<@{target_id}>"
            embed.add_field(name=t("perm.panel_level_field", loc, level=perm_level.capitalize()), value=mention, inline=False)

        await _send(ctx, embed=embed)

    # --- Category permissions (CATPERM) ------------------------------------

    @commands.hybrid_group(
        name="category-permissions",
        aliases=["kategori-izinleri"],
        invoke_without_command=True,
        description="Sync a category's permission overwrites to its channels / set a role's visibility",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def category_permissions_group(self, ctx: commands.Context) -> None:
        """Category permission management entry point: list the sub-commands.

        **Usage:** `{prefix}category-permissions sync <kategori>` •
        `{prefix}category-permissions set-role <kategori> <@rol> ac|kapat`
        TR alias: `f.kategori-izinleri senkronize <kategori>` •
        `f.kategori-izinleri rol-ayarla <kategori> <@rol> ac`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        embed = EmbedBuilder(
            title=t("perm.cat_group_title", loc),
            description=t("perm.cat_group_body", loc),
            color=discord.Color.blue(),
        ).build()
        await _send(ctx, embed=embed)

    @category_permissions_group.command(
        name="sync",
        aliases=["senkronize", "senkron"],
        description="Copy a category's permission overwrites to all channels under it (confirmed)",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(kategori=locale_str("perm.param_category_sync"))
    async def category_sync(self, ctx: commands.Context, kategori: discord.CategoryChannel):
        """Copy a category's permission overwrites to all channels under it.

        **Usage:** `{prefix}category-permissions sync <kategori>` •
        `/category-permissions sync kategori:<kategori>`
        TR alias: `f.kategori-izinleri senkronize <kategori>`. Nothing changes
        until the ephemeral confirmation is approved."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        error = _validate_category(kategori, loc)
        if error:
            return await _send(ctx, embed=EmbedBuilder(
                title=t("perm.error_title", loc), description=error, color=discord.Color.red()).build())
        channels = _category_channels(kategori)
        if not channels:
            return await _send(ctx, embed=EmbedBuilder(
                title=t("perm.info_title", loc),
                description=t("perm.cat_no_channels", loc, category=_channel_label(kategori)),
                color=discord.Color.blue()).build())

        async def _run_sync(interaction):
            message = getattr(interaction, "message", None)

            async def _progress(done, total, _channel):
                if message is not None:
                    try:
                        await message.edit(
                            content=t("perm.cat_progress", loc, done=done, total=total),
                            view=None,
                        )
                    except discord.HTTPException:
                        pass

            applied, failures = await _apply_overwrites_to_channels(
                kategori, on_progress=_progress)
            lines = [t("perm.cat_done_line", loc, applied=applied, total=len(channels))]
            if failures:
                lines.append(t("perm.cat_failures_header", loc))
                lines.extend(t("perm.failure_line", loc, label=label, error=err) for label, err in failures)
            if message is not None:
                try:
                    await message.edit(content="\\n".join(lines), view=None)
                    return
                except discord.HTTPException:
                    pass
            await interaction.followup.send("\\n".join(lines), ephemeral=True)

        view = CategorySyncConfirmView(ctx.author.id, kategori, on_confirm=_run_sync, locale=loc)
        await _send(ctx, content=t(
            "perm.cat_confirm_content", loc,
            category=getattr(kategori, 'name', t("perm.cat_fallback_name", loc)),
            count=len(channels),
        ), view=view)

    @category_permissions_group.command(
        name="set-role",
        aliases=["rol-ayarla", "set_role"],
        description="Apply a role's visibility overwrite to the category and all channels under it",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.choices(gorunum=[
        app_commands.Choice(name=locale_str("perm.visibility_show"), value="ac"),
        app_commands.Choice(name=locale_str("perm.visibility_hide"), value="kapat"),
    ])
    @app_commands.describe(
        kategori=locale_str("perm.param_category_set"),
        rol=locale_str("perm.param_role_set"),
        gorunum=locale_str("perm.param_visibility"),
    )
    async def category_set_role(
        self,
        ctx: commands.Context,
        kategori: discord.CategoryChannel,
        rol: discord.Role,
        gorunum: app_commands.Choice[str],
    ):
        """Set a role's view_channel overwrite on a category and all its channels.

        **Usage:** `{prefix}category-permissions set-role <kategori> <@rol> ac|kapat` •
        `/category-permissions set-role kategori:<kategori> rol:<rol> gorunum:ac`
        TR alias: `f.kategori-izinleri rol-ayarla <kategori> <@rol> kapat`."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        error = _validate_category(kategori, loc)
        if error:
            return await _send(ctx, embed=EmbedBuilder(
                title=t("perm.error_title", loc), description=error, color=discord.Color.red()).build())
        view_value = _parse_visibility(gorunum)
        if view_value is None:
            return await _send(ctx, embed=EmbedBuilder(
                title=t("perm.error_title", loc),
                description=t("perm.cat_invalid_visibility", loc),
                color=discord.Color.red()).build())

        channels = _category_channels(kategori)
        total = 1 + len(channels)
        message = await _send(ctx, content=t("perm.cat_set_progress_initial", loc, count=len(channels)))

        async def _progress(done, _total, _target):
            if message is not None:
                try:
                    await message.edit(content=t("perm.cat_set_progress", loc, done=done, total=total))
                except discord.HTTPException:
                    pass

        applied, failures = await _apply_role_visibility(
            kategori, rol, view_value, on_progress=_progress)
        state = t("perm.cat_state_on", loc) if view_value else t("perm.cat_state_off", loc)
        lines = [
            t("perm.cat_set_done_line", loc, role=rol.mention, state=state, applied=applied, total=total, count=len(channels))
        ]
        if failures:
            lines.append(t("perm.cat_set_failures_header", loc))
            lines.extend(t("perm.failure_line", loc, label=label, error=err) for label, err in failures)
        text = "\\n".join(lines)
        if message is not None:
            try:
                await message.edit(content=text)
                return
            except discord.HTTPException:
                pass
        await _send(ctx, content=text)

    # --- Prefix-only EN shims (no slash slot; same leaf bodies) ---

    @commands.command(
        name="command-disable",
        aliases=["komut-kapat"],
        description="Disable a command server-wide. (prefix)",
    )
    @kumiho_check("owner")
    async def command_disable_prefix(self, ctx: commands.Context, komut_adi: str):
        """Prefix (EN) alias for `/yetki komut-kapat`; legacy `f.komut-kapat` kept."""
        await self.komut_kapat(ctx, komut_adi)

    @commands.command(
        name="command-enable",
        aliases=["komut-ac"],
        description="Re-enable a disabled command server-wide. (prefix)",
    )
    @kumiho_check("owner")
    async def command_enable_prefix(self, ctx: commands.Context, komut_adi: str):
        """Prefix (EN) alias for `/yetki komut-ac`; legacy `f.komut-ac` kept."""
        await self.komut_ac(ctx, komut_adi)

    @commands.group(
        name="panel-permission",
        aliases=["panel-yetki"],
        invoke_without_command=True,
        description="Manage web panel access permissions (prefix)",
    )
    @kumiho_check("owner")
    @panel_owner_only_check()
    async def panel_permission_group(self, ctx: commands.Context):
        """Prefix (EN) panel-permission group; legacy `f.panel-yetki ...` kept as alias.

The target is a plain role name (e.g. `{prefix}panel-permission add Moderators read`) or a real `<@&snowflake>` mention carrying an actual role ID — an `@rol` form without a real ID does not convert.

**Usage:** `{prefix}panel-permission add|remove|list ...`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_ctx_loc(ctx, bot=self.bot)
        await _send(ctx, embed=EmbedBuilder(
            title=t("perm.panel_list_title", loc),
            description=t("perm.panel_prefix_body", loc),
            color=discord.Color.blue(),
        ).build())

    @panel_permission_group.command(name="add", aliases=["ekle"], description="Grant web panel access to a role or member. (prefix)")
    @kumiho_check("owner")
    @panel_owner_only_check()
    async def panel_permission_add_prefix(
        self,
        ctx: commands.Context,
        hedef: discord.Role | discord.Member | discord.User,
        seviye: str = "read",
    ):
        """Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept."""
        await self._panel_grant(ctx, hedef, seviye)

    @panel_permission_group.command(name="remove", aliases=["sil"], description="Remove a role or member's web panel access. (prefix)")
    @kumiho_check("owner")
    @panel_owner_only_check()
    async def panel_permission_remove_prefix(
        self,
        ctx: commands.Context,
        hedef: discord.Role | discord.Member | discord.User,
    ):
        """Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept."""
        await self.panel_yetki_sil(ctx, hedef)

    @panel_permission_group.command(name="list", aliases=["listele"], description="List people and roles with web panel access. (prefix)")
    @kumiho_check("owner")
    @panel_owner_only_check()
    async def panel_permission_list_prefix(self, ctx: commands.Context):
        """Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept."""
        await self.panel_yetki_listele(ctx)


async def setup(bot):
    await bot.add_cog(Permissions(bot))
