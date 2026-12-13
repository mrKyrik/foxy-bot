from __future__ import annotations

import inspect
import logging

import discord
from discord import app_commands
from discord.ext import commands

from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    panel_denial_text,
    standard_embed,
    success_embed,
)
from core.i18n import normalize_locale, t

log = logging.getLogger(__name__)

# Resolve the effective locale once per command/panel entry point. The
# persisted store is only consulted when the bot DB actually exposes async
# locale getters (real DB); test doubles / partial stubs without them keep
# the legacy "tr" behaviour (same convention as onboarding.py and the
# usage_embed default).
_LEGACY_DEFAULT_LOCALE = "tr"


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    db = getattr(bot, "db", None) if bot is not None else None
    getter = getattr(db, "get_user_locale", None) or getattr(db, "get_guild_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return _LEGACY_DEFAULT_LOCALE
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("forum: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


async def _loc_for_ctx(ctx) -> str:
    preset = getattr(ctx, "locale", None)
    if isinstance(preset, str) and preset:
        return normalize_locale(preset)
    return await _resolve_loc(
        getattr(ctx, "bot", None),
        user_id=getattr(getattr(ctx, "author", None), "id", None),
        guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        interaction=getattr(ctx, "interaction", None),
    )


# ── Forum delete panel (UX-K: f.forumpanel, prefix-only) ───────────────────
# Permission is re-evaluated at every panel step (open/select/confirm) and
# fails closed on error. Nothing is deleted before confirmation.


async def _forum_panel_allowed(who) -> bool:
    """Re-evaluate permission at each panel step (fail-closed)."""
    try:
        return bool(await evaluate_kumiho_permissions(who, "forumpanel", "owner"))
    except Exception:
        return False


def _is_forum_in_guild(channel, guild) -> bool:
    """Is the selected channel a forum channel in this guild?"""
    if not isinstance(channel, discord.ForumChannel):
        return False
    ch_guild = getattr(channel, "guild", None)
    if guild is not None and ch_guild is not None:
        return getattr(ch_guild, "id", None) == getattr(guild, "id", None)
    return True


def _disable_children(view) -> None:
    for child in view.children:
        child.disabled = True


def _localize_buttons(view, loc: str, labels: dict[str, str]) -> None:
    """Set button labels by custom_id (decorator labels are English placeholders)."""
    for child in view.children:
        if isinstance(child, discord.ui.Button) and child.custom_id in labels:
            child.label = t(labels[child.custom_id], loc)


class _ForumPanelCtx:
    """ctx surface ``_delete_forum`` expects over an already-deferred interaction:
    ``defer`` was already done (interaction.defer first), ``send`` goes to the
    ephemeral followup."""

    def __init__(self, interaction):
        self.interaction = interaction
        self.bot = getattr(interaction, "client", None)
        self.guild = interaction.guild
        self.author = interaction.user
        # Locale travels with the confirm view; set explicitly by the caller.
        self.locale = _LEGACY_DEFAULT_LOCALE

    async def defer(self, *, ephemeral: bool = False) -> None:
        return None

    async def send(self, *, embed=None, view=None, **kwargs):
        return await self.interaction.followup.send(
            embed=embed, view=view, ephemeral=True,
        )


class ForumDeleteConfirmView(discord.ui.View):
    """Destructive-action confirmation by channel name: ✅ delete / ❌ cancel."""

    def __init__(self, cog, owner_id: int, forum, locale: str | None = None):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.forum = forum
        self.locale = normalize_locale(locale) if locale else _LEGACY_DEFAULT_LOCALE
        _localize_buttons(self, self.locale, {
            "forum_delete_confirm": "forums.confirm_button",
            "forum_delete_cancel": "forums.cancel_button",
        })

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def on_timeout(self) -> None:
        _disable_children(self)

    @discord.ui.button(label="🗑️ Yes, delete forum", custom_id="forum_delete_confirm", style=discord.ButtonStyle.danger)
    async def confirm_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = self.locale
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(
                embed=error_embed(
                    t("forums.error_permission_title", loc),
                    t("forums.owner_only_body", loc),
                    thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                ),
                ephemeral=True,
            )
        if not await _forum_panel_allowed(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    t("forums.error_permission_title", loc),
                    panel_denial_text("forums.panel_permission_body_revoked", loc, required_key="errors.panel_required_admin_role"),
                    thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                ),
                ephemeral=True,
            )
        if not _is_forum_in_guild(self.forum, interaction.guild):
            return await interaction.followup.send(
                embed=error_embed(
                    t("forums.invalid_channel_title", loc),
                    t("forums.invalid_channel_body", loc),
                    thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                ),
                ephemeral=True,
            )
        _disable_children(self)
        self.stop()
        ctx = _ForumPanelCtx(interaction)
        ctx.locale = loc
        await self.cog._delete_forum(ctx, self.forum)

    @discord.ui.button(label="❌ Cancel", custom_id="forum_delete_cancel", style=discord.ButtonStyle.secondary)
    async def cancel_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = self.locale
        await interaction.response.defer(ephemeral=True)
        _disable_children(self)
        self.stop()
        await interaction.followup.send(
            embed=standard_embed(
                title=t("forums.cancelled_title", loc),
                description=t("forums.cancel_body", loc),
                color=discord.Color.green(),
                thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                footer=t("forums.footer", loc),
            ),
            ephemeral=True,
        )


class _ForumDeleteSelect(discord.ui.ChannelSelect):
    def __init__(self, panel: "ForumDeletePanelView"):
        super().__init__(
            channel_types=[discord.ChannelType.forum],
            placeholder=t("forums.select_placeholder", panel.locale),
            min_values=1,
            max_values=1,
            row=0,
        )
        self.panel = panel

    async def callback(self, interaction: discord.Interaction):
        loc = self.panel.locale
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(getattr(interaction, "client", None))
        if interaction.user.id != self.panel.owner_id or not await _forum_panel_allowed(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    t("forums.error_permission_title", loc),
                    panel_denial_text("forums.panel_permission_body_revoked", loc, required_key="errors.panel_required_admin_role"),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        channel = self.values[0] if self.values else None
        if channel is None and interaction.guild is not None:
            try:
                raw = (interaction.data or {}).get("values", [])
                if raw:
                    channel = interaction.guild.get_channel(int(raw[0]))
            except Exception:
                channel = None
        if not _is_forum_in_guild(channel, interaction.guild):
            return await interaction.followup.send(
                embed=error_embed(
                    t("forums.invalid_channel_title", loc),
                    t("forums.invalid_channel_select_body", loc),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        _disable_children(self.panel)
        self.panel.stop()
        confirm = ForumDeleteConfirmView(self.panel.cog, self.panel.owner_id, channel, locale=loc)
        embed = standard_embed(
            title=t("forums.confirm_title", loc),
            description=t("forums.confirm_body", loc, name=channel.name, id=channel.id),
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer=t("forums.footer", loc),
        )
        await interaction.followup.send(embed=embed, view=confirm, ephemeral=True)


class ForumDeletePanelView(discord.ui.View):
    """Single-action forum delete panel: pick a channel first, then confirm."""

    def __init__(self, cog, owner_id: int, locale: str | None = None):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.locale = normalize_locale(locale) if locale else _LEGACY_DEFAULT_LOCALE
        self.add_item(_ForumDeleteSelect(self))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def on_timeout(self) -> None:
        _disable_children(self)


class Forums(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """
    Forum channel management commands.

    Every command works as both slash (`/forum create`, ...) and the legacy
    prefix form (`f.forum_create`, ...); prefix commands are kept verbatim
    for backward compatibility.
    """

    def __init__(self, bot):
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot

    # ── Shared implementation layer ───────────────────────────────────────────

    async def _create_forum(self, ctx: commands.Context, isim: str) -> None:
        """Creates a forum channel and reports the result with an embed.

**Usage:** `/forum create isim:<name>` • `{prefix}forum create <name>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        try:
            forum_channel = await ctx.guild.create_forum_channel(name=isim)
        except discord.Forbidden:
            return await ctx.send(embed=error_embed(
                t("forums.error_permission_title", loc),
                t("forums.create_forbidden_body", loc),
                thumbnail_url=thumb,
            ))
        except Exception as e:
            log.error("Forum creation failed: %s", e)
            return await ctx.send(embed=error_embed(
                t("forums.create_failed_title", loc),
                t("forums.error_unexpected_body", loc),
                thumbnail_url=thumb,
            ))

        await ctx.send(embed=success_embed(
            t("forums.created_title", loc),
            t("forums.created_body", loc, mention=forum_channel.mention),
            thumbnail_url=thumb,
            footer=t("forums.footer", loc),
            fields=[
                (t("forums.field_channel", loc), forum_channel.mention, True),
                (t("forums.field_channel_id", loc), f"`{forum_channel.id}`", True),
            ],
        ))

    async def _post_forum(
        self,
        ctx: commands.Context,
        forum: discord.ForumChannel,
        baslik: str,
        icerik: str,
    ) -> None:
        """Opens a new post in a forum channel.

**Usage:** `/forum post forum:#channel baslik:<title> icerik:<content>` • `{prefix}forum post <#channel> "Title" <content>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        try:
            thread_with_message = await forum.create_thread(name=baslik, content=icerik)
        except discord.Forbidden:
            return await ctx.send(embed=error_embed(
                t("forums.error_permission_title", loc),
                t("forums.post_forbidden_body", loc),
                thumbnail_url=thumb,
            ))
        except Exception as e:
            log.error("Forum post failed: %s", e)
            return await ctx.send(embed=error_embed(
                t("forums.post_failed_title", loc),
                t("forums.error_unexpected_body", loc),
                thumbnail_url=thumb,
            ))

        await ctx.send(embed=success_embed(
            t("forums.post_created_title", loc),
            t("forums.post_created_body", loc, mention=thread_with_message.thread.mention),
            thumbnail_url=thumb,
            footer=t("forums.footer", loc),
            fields=[
                (t("forums.field_forum", loc), forum.mention, True),
                (t("forums.field_title", loc), baslik, True),
            ],
        ))

    async def _delete_forum(self, ctx: commands.Context, forum: discord.ForumChannel) -> None:
        """Deletes a forum channel.

**Usage:** `/forum delete forum:#channel` • `{prefix}forum delete <#channel>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        channel_name = forum.name
        channel_id = forum.id
        try:
            await forum.delete()
        except discord.Forbidden:
            return await ctx.send(embed=error_embed(
                t("forums.error_permission_title", loc),
                t("forums.delete_forbidden_body", loc),
                thumbnail_url=thumb,
            ))
        except Exception as e:
            log.error("Forum deletion failed: %s", e)
            return await ctx.send(embed=error_embed(
                t("forums.delete_failed_title", loc),
                t("forums.error_unexpected_body", loc),
                thumbnail_url=thumb,
            ))

        await ctx.send(embed=success_embed(
            t("forums.deleted_title", loc),
            t("forums.deleted_body", loc, name=channel_name),
            thumbnail_url=thumb,
            footer=t("forums.footer", loc),
            fields=[(t("forums.field_channel_id", loc), f"`{channel_id}`", True)],
        ))

    # ── Slash + prefix commands ──────────────────────────────────────────

    @commands.hybrid_group(
        name="forum",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.forum.help"),
    )
    @kumiho_check("owner")
    async def forum_group(self, ctx: commands.Context):
        """Opens the forum system setup menu.

**Usage:** `{prefix}forum` • `/forum`"""
        await ctx.defer(ephemeral=True)
        loc = await _loc_for_ctx(ctx)
        from Commands.administration.setup import ForumSetupView
        embed = standard_embed(
            title=t("forums.setup_title", loc),
            description=t("forums.setup_body", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("forums.footer", loc),
            fields=[
                (t("forums.setup_field_create", loc), "`/forum create` • `f.forum create`", True),
                (t("forums.setup_field_post", loc), "`/forum post` • `f.forum post`", True),
                (t("forums.setup_field_delete", loc), "`/forum delete` • `f.forum delete`", True),
            ],
        )
        await ctx.send(embed=embed, view=ForumSetupView(self.bot, loc=loc))

    @forum_group.command(name="create", aliases=["olustur"], description="Creates a new forum channel")
    @kumiho_check("owner")
    @app_commands.describe(isim=app_commands.locale_str("forums.param_isim"))
    async def forum_olustur_sub(self, ctx: commands.Context, *, isim: str):
        """Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator"""
        await self._create_forum(ctx, isim)

    @forum_group.command(name="post", aliases=["mesaj"], description="Opens a new post in a forum channel")
    @kumiho_check("owner")
    @app_commands.describe(
        forum=app_commands.locale_str("forums.param_forum_post"),
        baslik=app_commands.locale_str("forums.param_baslik"),
        icerik=app_commands.locale_str("forums.param_icerik"),
    )
    async def forum_mesaj_sub(
        self,
        ctx: commands.Context,
        forum: discord.ForumChannel,
        baslik: str,
        *,
        icerik: str,
    ):
        """Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator"""
        await self._post_forum(ctx, forum, baslik, icerik)

    @forum_group.command(name="delete", aliases=["sil"], description="Deletes a forum channel")
    @kumiho_check("owner")
    @app_commands.describe(forum=app_commands.locale_str("forums.param_forum_delete"))
    async def forum_sil_sub(self, ctx: commands.Context, forum: discord.ForumChannel):
        """Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator"""
        await self._delete_forum(ctx, forum)

    # ── Backward-compatible prefix commands (never added to slash) ─────────

    @commands.hybrid_command(
        name="forum_create",
        aliases=["forum_olustur", "forumkur", "createforum"],
        with_app_command=False,
        description="Creates a new forum channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def forum_olustur(self, ctx, *, isim: str):
        """Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator"""
        await self._create_forum(ctx, isim)

    @commands.hybrid_command(
        name="forum_post",
        aliases=["forum_mesaj", "forumpost"],
        with_app_command=False,
        description="Opens a new post in a forum channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def forum_mesaj(self, ctx, forum: discord.ForumChannel, baslik: str, *, icerik: str):
        """Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator"""
        await self._post_forum(ctx, forum, baslik, icerik)

    @commands.hybrid_command(
        name="forum_delete",
        aliases=["forum_sil", "forumkapat", "deleteforum"],
        with_app_command=False,
        description="Deletes a forum channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def forum_sil(self, ctx, forum: discord.ForumChannel):
        """Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator"""
        await self._delete_forum(ctx, forum)

    # ── UX-K: single-action forum delete panel (prefix-only) ───────────────
    # Adds no slash node (plain commands.command); there is no mention typing.

    @commands.command(
        name="forumpanel",
        aliases=["forum_panel", "forumpaneli"],
        description="Opens the forum delete panel (prefix-only, no slash node)",
    )
    @commands.guild_only()
    @kumiho_check("owner")
    async def forum_panel(self, ctx):
        """Opens the forum delete panel: pick a channel, confirm by name, delete.

**Usage:** `{prefix}forumpanel`
**Required permission:** Server owner or administrator"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        if not await _forum_panel_allowed(ctx):
            return await ctx.send(embed=error_embed(
                t("forums.error_permission_title", loc),
                panel_denial_text("forums.panel_permission_body", loc, required_key="errors.panel_required_admin_role"),
                thumbnail_url=thumb,
            ))
        embed = standard_embed(
            title=t("forums.panel_title", loc),
            description=t("forums.panel_body", loc),
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer=t("forums.footer", loc),
        )
        await ctx.send(embed=embed, view=ForumDeletePanelView(self, ctx.author.id, locale=loc))


async def setup(bot):
    await bot.add_cog(Forums(bot))
