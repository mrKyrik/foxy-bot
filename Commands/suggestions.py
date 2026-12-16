from __future__ import annotations
"""
Commands/suggestions.py
------------------------
Server-scoped suggestion cards, voting and review system.

Storage: SQLite USER-DB.db (suggestions, suggestion_config)

Commands work both as slash (`/suggest ...`) and prefix (`f.suggest ...`);
the prefix form is kept for backward compatibility.
"""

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
    usage_embed,
)
from core.i18n import normalize_locale, t
from core.suggestion_votes import OUTCOME_COUNTED, OUTCOME_REJECTED, OUTCOME_REMOVED, emoji_choice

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
        log.exception("suggest: locale resolution failed; continuing in tr")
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


def _localize_buttons(view, loc: str, labels: dict[str, str]) -> None:
    """Set button labels by custom_id (decorator labels are English placeholders)."""
    for child in view.children:
        if isinstance(child, discord.ui.Button) and child.custom_id in labels:
            child.label = t(labels[child.custom_id], loc)


def _row_get(row, key, default=None):
    """Read ``key`` from a DB row (dict-like or sqlite Row), tolerating absence."""
    if row is None:
        return default
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        return getattr(row, key, default)


def _mention_of(user, fallback_id) -> str:
    """Return a string mention for embed fields, falling back to ``<@id>``."""
    mention = getattr(user, "mention", None)
    if isinstance(mention, str) and mention:
        return mention
    return f"<@{fallback_id}>" if fallback_id else "—"


def _vote_count_line(loc: str, votes) -> str:
    """Render the persistent (yes, no) counters as one localized line."""
    yes_count, no_count = votes or (0, 0)
    return t("suggestions.vote_count_line", loc, yes=yes_count, no=no_count)


async def _fetch_vote_counts(db, guild_id, suggestion_id) -> tuple[int, int]:
    """Read persistent vote counters, tolerating partial DB doubles.

    Legacy test doubles expose no coroutine ``get_suggestion_vote_counts``
    accessor; those keep the old 0/0 display instead of consuming their
    stubbed ``fetchone`` side effects (same inertness convention as the
    starboard/voice-role listeners).
    """
    getter = getattr(db, "get_suggestion_vote_counts", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return (0, 0)
    try:
        counts = await getter(guild_id, suggestion_id)
    except Exception:
        log.warning(
            "Suggestion vote counts could not be read (guild_id=%s suggestion_id=%s)",
            guild_id,
            suggestion_id,
        )
        return (0, 0)
    try:
        yes_count, no_count = counts
    except (TypeError, ValueError):
        return (0, 0)
    return (max(0, int(yes_count or 0)), max(0, int(no_count or 0)))


def _suggestion_embed(
    suggestion_id: int,
    text: str,
    author: discord.abc.User | None,
    *,
    status_text: str | None = None,
    reason: str = "",
    color: discord.Color | None = None,
    footer: str | None = None,
    locale: str | None = None,
    votes=None,
) -> discord.Embed:
    """Suggestion card embed (shared by board and status updates)."""
    loc = normalize_locale(locale) if locale else _LEGACY_DEFAULT_LOCALE
    if status_text is None:
        status_text = t("suggestions.status_pending", loc)
    if footer is None:
        footer = t("suggestions.footer", loc)
    fields = [(t("suggestions.field_status", loc), status_text, False)]
    if reason:
        fields.append((t("suggestions.field_staff_note", loc), reason, False))
    # With persistent counters the vote field shows the live tally; the
    # static hint line stays for callers that pass no counters.
    vote_value = _vote_count_line(loc, votes) if votes is not None else t("suggestions.card_vote_line", loc)
    fields.append((t("suggestions.field_vote", loc), vote_value, False))

    embed = standard_embed(
        title=t("suggestions.card_title", loc, id=suggestion_id),
        description=text,
        color=color or discord.Color.yellow(),
        thumbnail_url=author.display_avatar.url if author and author.display_avatar else None,
        footer=footer,
        fields=fields,
    )
    if author is not None:
        embed.set_author(name=author.name, icon_url=author.display_avatar.url if author.display_avatar else None)
    return embed


# Panel action -> _update_status (status, color, status locale key) mapping.
# Same values as suggest_approve / suggest_deny / suggest_consider.
_SUGGESTION_STATUS_ACTIONS = {
    "approve": ("approved", discord.Color.green(), "suggestions.status_approved"),
    "deny": ("denied", discord.Color.red(), "suggestions.status_denied"),
    "consider": ("considered", discord.Color.blue(), "suggestions.status_considered"),
}

# DB status -> display status locale key (used when rewriting the card).
_SUGGESTION_STATUS_KEYS = {
    "approved": "suggestions.status_approved",
    "denied": "suggestions.status_denied",
    "considered": "suggestions.status_considered",
    "pending": "suggestions.status_pending",
}


class SuggestionReasonModal(discord.ui.Modal, title="Suggestion Note"):
    """Optional staff-note modal opened from a panel button."""

    def __init__(self, panel: "SuggestionReviewPanel", action: str, panel_message=None, locale: str | None = None):
        loc = normalize_locale(locale) if locale else getattr(panel, "locale", _LEGACY_DEFAULT_LOCALE)
        self.locale = loc
        titles = {
            "approve": "suggestions.modal_title_approve",
            "deny": "suggestions.modal_title_deny",
            "consider": "suggestions.modal_title_consider",
        }
        super().__init__(title=t(titles.get(action, "suggestions.modal_title"), loc))
        self.reason = discord.ui.TextInput(
            label=t("suggestions.modal_reason_label", loc),
            style=discord.TextStyle.paragraph,
            placeholder=t("suggestions.modal_placeholder", loc),
            required=False,
            max_length=300,
        )
        self.add_item(self.reason)
        self.panel = panel
        self.action = action
        self.panel_message = panel_message

    async def on_submit(self, interaction: discord.Interaction) -> None:
        loc = self.locale
        await interaction.response.defer(ephemeral=True)
        panel = self.panel
        if interaction.user.id != panel.owner_id:
            return await interaction.followup.send(
                t("suggestions.panel_owner_only", loc), ephemeral=True
            )
        if not await panel.cog._can_use_suggest_panel(interaction):
            return await interaction.followup.send(
                panel_denial_text("suggestions.panel_permission_denied", loc, required_key="errors.panel_required_admin_role"), ephemeral=True
            )
        mapping = _SUGGESTION_STATUS_ACTIONS.get(self.action)
        if mapping is None or panel.selected_id is None:
            return await interaction.followup.send(
                t("suggestions.panel_select_first", loc), ephemeral=True
            )
        message = self.panel_message or interaction.message
        if message is None:
            return await interaction.followup.send(
                t("suggestions.modal_missing_panel", loc),
                ephemeral=True,
            )
        reason = (self.reason.value or "").strip()
        status, color, status_key = mapping
        ctx = await panel.cog._panel_ctx(interaction, message)
        ctx.locale = loc
        await panel.cog._update_status(
            ctx, panel.selected_id, status, color, t(status_key, loc), reason
        )
        for item in panel.children:
            item.disabled = True
        panel.stop()
        try:
            await interaction.edit_original_response(view=panel)
        except Exception as exc:  # panel message may have been deleted
            log.debug("Suggestion panel could not be closed: %s", exc)


class SuggestionReviewSelect(discord.ui.Select):
    """Lists pending suggestions by their real suggestion_id value."""

    def __init__(self, panel: "SuggestionReviewPanel", rows):
        self.panel = panel
        options = []
        for row in list(rows)[:25]:
            sid = int(row["suggestion_id"])
            text = str(row["text"]).replace("\n", " ")
            options.append(
                discord.SelectOption(
                    label=f"#{sid} • {text}"[:100], value=str(sid)
                )
            )
        super().__init__(
            placeholder=t("suggestions.panel_select_placeholder", panel.locale),
            options=options,
            custom_id="suggest_review_select",
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        loc = self.panel.locale
        panel = self.panel
        if interaction.user.id != panel.owner_id:
            return await interaction.response.send_message(
                t("suggestions.panel_owner_only", loc), ephemeral=True
            )
        if not await panel.cog._can_use_suggest_panel(interaction):
            return await interaction.response.send_message(
                panel_denial_text("suggestions.panel_permission_denied", loc, required_key="errors.panel_required_admin_role"), ephemeral=True
            )
        await interaction.response.defer(ephemeral=True)
        panel.selected_id = int(self.values[0])
        panel.panel_message = interaction.message
        for item in panel.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = False
        await interaction.edit_original_response(view=panel)


class SuggestionReviewPanel(discord.ui.View):
    """Review panel for pending suggestions without typing an ID (f.oneripanel)."""

    def __init__(self, cog, owner_id: int, rows, locale: str | None = None):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.locale = normalize_locale(locale) if locale else _LEGACY_DEFAULT_LOCALE
        self.selected_id: int | None = None
        self.panel_message = None
        self.add_item(SuggestionReviewSelect(self, rows))
        _localize_buttons(self, self.locale, {
            "suggest_approve_btn": "suggestions.button_approve",
            "suggest_deny_btn": "suggestions.button_deny",
            "suggest_consider_btn": "suggestions.button_consider",
        })

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                t("suggestions.panel_owner_only", self.locale), ephemeral=True
            )
            return False
        return True

    async def _open_reason_modal(
        self, interaction: discord.Interaction, action: str
    ) -> None:
        # The modal must be the first response: permission and selection
        # checks run BEFORE send_modal.
        loc = self.locale
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message(
                t("suggestions.panel_owner_only", loc), ephemeral=True
            )
        if self.selected_id is None:
            return await interaction.response.send_message(
                t("suggestions.panel_select_first_above", loc), ephemeral=True
            )
        if not await self.cog._can_use_suggest_panel(interaction):
            return await interaction.response.send_message(
                panel_denial_text("suggestions.panel_permission_denied", loc, required_key="errors.panel_required_admin_role"), ephemeral=True
            )
        await interaction.response.send_modal(
            SuggestionReasonModal(self, action, panel_message=interaction.message, locale=loc)
        )

    @discord.ui.button(
        label="✅ Onayla", custom_id="suggest_approve_btn", style=discord.ButtonStyle.success, disabled=True
    )
    async def btn_approve(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self._open_reason_modal(interaction, "approve")

    @discord.ui.button(
        label="❌ Reddet", custom_id="suggest_deny_btn", style=discord.ButtonStyle.danger, disabled=True
    )
    async def btn_deny(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self._open_reason_modal(interaction, "deny")

    @discord.ui.button(
        label="🔵 Consider", custom_id="suggest_consider_btn", style=discord.ButtonStyle.primary, disabled=True
    )
    async def btn_consider(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self._open_reason_modal(interaction, "consider")


class Suggestions(commands.Cog):
    category = "Genel Araçlar"
    category_emoji = "💡"
    """
    State-of-the-art server-scoped suggestion cards voting and reviewing system.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Genel Araçlar"
        self.category_emoji = "💡"
        self.bot = bot


    @commands.hybrid_group(
        name="suggest",
        aliases=["oneri"],
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.suggest.help"),
    )
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def suggest(self, ctx: commands.Context, *, text: str = None) -> None:
        """Submits a suggestion to the server (prefix) or opens the setup panel.

With text, the suggestion is submitted. Bare `/suggest` (no text) opens the
setup panel for admins (Manage Server) and shows the usage hint to members.

**Usage:** `{prefix}suggest <suggestion text>` • `/suggest send metin:<suggestion text>` • `/suggest` (panel/usage, no text)"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)

        if not text:
            if ctx.author.guild_permissions.manage_guild:
                from Commands.administration.setup import SuggestionSetupView, with_save_hint
                embed = standard_embed(
                    title=t("suggestions.setup_title", loc),
                    description=t("suggestions.setup_body", loc),
                    color=discord.Color.blurple(),
                    thumbnail_url=thumb,
                    footer=t("suggestions.footer", loc),
                )
                return await ctx.send(embed=with_save_hint(embed, loc), view=SuggestionSetupView(self.bot, loc=loc))
            await ctx.defer(ephemeral=True)
            return await ctx.send(
                embed=usage_embed(
                    t("suggestions.usage_send", loc, prefix=ctx.prefix),
                    description=t("suggestions.usage_send_description", loc),
                    thumbnail_url=thumb,
                    locale=loc,
                )
            )

        await self._submit_suggestion(ctx, text)

    @suggest.command(name="send", aliases=["gonder"], description="Submits a new suggestion to the server")
    @app_commands.describe(metin=app_commands.locale_str("suggestions.param_metin"))
    async def suggest_gonder(self, ctx: commands.Context, *, metin: str) -> None:
        """Submits a new suggestion to the server.

**Usage:** `/suggest send metin:<your suggestion>` • `{prefix}suggest <your suggestion>` • `{prefix}suggest gonder <your suggestion>`"""
        await ctx.defer(ephemeral=True)
        await self._submit_suggestion(ctx, metin)

    async def _submit_suggestion(self, ctx: commands.Context, text: str) -> None:
        """Creates the suggestion record, posts it to the board and notifies the user (caller defers).

**Usage:** `/suggest send metin:<suggestion>` • `{prefix}suggest <suggestion>`"""
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        g_id = str(ctx.guild.id)

        row = await self.bot.db.fetchone("SELECT channel_id FROM suggestion_config WHERE guild_id=?", g_id)
        if not row or not row["channel_id"]:
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.channel_not_set_title", loc),
                    t("suggestions.channel_not_set_body", loc, prefix=ctx.prefix),
                    thumbnail_url=thumb,
                )
            )

        chan_id = int(row["channel_id"])
        chan = ctx.guild.get_channel(chan_id)
        if not chan:
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.channel_not_found_title", loc),
                    t("suggestions.channel_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        await self.bot.db.execute(
            "INSERT INTO suggestions (guild_id, author_id, text, status, reason) VALUES (?, ?, ?, ?, ?)",
            g_id, str(ctx.author.id), text, "pending", ""
        )

        s_id_row = await self.bot.db.fetchone(
            "SELECT suggestion_id FROM suggestions WHERE guild_id=? AND author_id=? ORDER BY suggestion_id DESC LIMIT 1",
            g_id, str(ctx.author.id)
        )
        s_id = s_id_row["suggestion_id"]

        embed = _suggestion_embed(s_id, text, ctx.author, locale=loc, votes=(0, 0))
        embed.set_footer(text=t("suggestions.card_footer", loc))

        try:
            msg = await chan.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
        except Exception as e:
            log.error("Suggestion could not be sent: %s", e)
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.send_failed_title", loc),
                    t("suggestions.send_failed_body", loc),
                    thumbnail_url=thumb,
                )
            )

        await self.bot.db.execute("UPDATE suggestions SET message_id=? WHERE suggestion_id=?", str(msg.id), s_id)

        # On the prefix path, delete the invoking message (no-op on slash).
        if ctx.interaction is None:
            try:
                await ctx.message.delete()
            except Exception:
                pass

        await ctx.send(
            embed=success_embed(
                t("suggestions.submit_success_title", loc),
                t("suggestions.submit_success_body", loc, id=s_id, mention=chan.mention),
                thumbnail_url=thumb,
                footer=t("suggestions.footer", loc),
                fields=[
                    (t("suggestions.field_suggestion_no", loc), f"#{s_id}", True),
                    (t("suggestions.field_channel", loc), chan.mention, True),
                    (t("suggestions.field_status", loc), t("suggestions.status_pending", loc), True),
                ],
            )
        )

    # -- persistent vote counting (raw reactions) -------------------------

    async def _handle_vote_reaction(self, payload, event_kind: str) -> None:
        """Apply one raw 👍/👎 reaction event to the persistent counters.

        Mirrors the starboard raw-reaction precedent: DM payloads and
        non-vote emoji are skipped, and partial DB doubles without the
        coroutine vote accessors stay inert. The bot's own seeded
        reactions never count. Only ``pending`` suggestions accept vote
        changes, so the tally shown at decision time (card, author DM,
        decision log) is frozen afterwards by construction.
        """
        guild_id = getattr(payload, "guild_id", None)
        if guild_id is None:
            return  # DM reactions never reach a guild suggestion board.
        choice = emoji_choice(getattr(payload, "emoji", None))
        if choice is None:
            return
        user_id = getattr(payload, "user_id", None)
        member = getattr(payload, "member", None)
        if user_id is None and member is not None:
            user_id = getattr(member, "id", None)
        if user_id is None:
            return
        if getattr(member, "bot", False):
            return
        bot_user_id = getattr(getattr(self.bot, "user", None), "id", None)
        if bot_user_id is not None and int(user_id) == int(bot_user_id):
            return  # the seeded 👍/👎 on the card are not votes
        db = getattr(self.bot, "db", None)
        accessor = getattr(db, "cast_suggestion_vote" if event_kind == "add" else "remove_suggestion_vote", None)
        if accessor is None or not inspect.iscoroutinefunction(accessor):
            return  # partial DB double: voting stays inert
        message_id = getattr(payload, "message_id", None)
        if message_id is None:
            return
        try:
            row = await db.fetchone(
                "SELECT suggestion_id, status, text, author_id, reason FROM suggestions "
                "WHERE guild_id=? AND message_id=?",
                str(guild_id), str(message_id),
            )
        except Exception:
            log.warning(
                "Suggestion vote lookup failed (guild_id=%s message_id=%s)",
                guild_id, message_id,
            )
            return
        if not row:
            return  # not a suggestion card
        if (_row_get(row, "status") or "pending") != "pending":
            return  # decided suggestions keep their frozen tally
        suggestion_id = int(_row_get(row, "suggestion_id"))
        try:
            outcome, yes_count, no_count = await accessor(guild_id, suggestion_id, user_id, choice)
        except Exception:
            log.warning(
                "Suggestion vote could not be recorded (guild_id=%s suggestion_id=%s user_id=%s)",
                guild_id, suggestion_id, user_id,
            )
            return
        votes = (int(yes_count or 0), int(no_count or 0))
        if outcome == OUTCOME_REJECTED:
            await self._remove_rejected_reaction(payload, member, guild_id, user_id)
            return
        if outcome not in (OUTCOME_COUNTED, OUTCOME_REMOVED):
            return  # already / ignored: counters unchanged, no card edit
        await self._refresh_suggestion_card(payload, row, suggestion_id, votes)

    async def _remove_rejected_reaction(self, payload, member, guild_id, user_id) -> None:
        """Drop a second, opposite vote reaction so the refusal is visible."""
        try:
            channel = self.bot.get_channel(payload.channel_id)
            if channel is None:
                channel = await self.bot.fetch_channel(payload.channel_id)
            message = await channel.fetch_message(payload.message_id)
            target = member
            if target is None:
                guild = getattr(channel, "guild", None) or getattr(message, "guild", None)
                get_member = getattr(guild, "get_member", None) if guild is not None else None
                target = get_member(user_id) if callable(get_member) else None
            if target is None:
                return
            remove = getattr(message, "remove_reaction", None)
            if callable(remove):
                await remove(payload.emoji, target)
        except Exception:
            log.debug(
                "Rejected suggestion vote reaction could not be removed (guild_id=%s user_id=%s)",
                guild_id, user_id,
            )

    async def _refresh_suggestion_card(self, payload, row, suggestion_id: int, votes) -> None:
        """Rewrite the board card embed with the new live counters."""
        try:
            channel = self.bot.get_channel(payload.channel_id)
            if channel is None:
                channel = await self.bot.fetch_channel(payload.channel_id)
            message = await channel.fetch_message(payload.message_id)
        except Exception:
            log.debug(
                "Suggestion card could not be fetched for vote refresh (message_id=%s)",
                getattr(payload, "message_id", None),
            )
            return
        guild = getattr(message, "guild", None) or getattr(channel, "guild", None)
        loc = await _resolve_loc(self.bot, guild_id=getattr(payload, "guild_id", None))
        author = None
        author_id = _row_get(row, "author_id")
        if guild is not None and author_id:
            get_member = getattr(guild, "get_member", None)
            author = get_member(int(author_id)) if callable(get_member) else None
            if author is None:
                fetch_member = getattr(guild, "fetch_member", None)
                if callable(fetch_member):
                    try:
                        author = await fetch_member(int(author_id))
                    except Exception:
                        author = None
        status = _row_get(row, "status") or "pending"
        status_key = _SUGGESTION_STATUS_KEYS.get(status)
        embed = _suggestion_embed(
            suggestion_id,
            _row_get(row, "text") or "",
            author,
            status_text=t(status_key, loc) if status_key else str(status),
            reason=_row_get(row, "reason") or "",
            locale=loc,
            votes=votes,
        )
        embed.set_footer(text=t("suggestions.card_footer", loc))
        try:
            await message.edit(embed=embed)
        except Exception:
            log.warning(
                "Suggestion card vote refresh failed (suggestion_id=%s message_id=%s)",
                suggestion_id,
                getattr(payload, "message_id", None),
            )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload) -> None:
        """Count a 👍/👎 vote added to a suggestion card."""
        await self._handle_vote_reaction(payload, "add")

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload) -> None:
        """Withdraw a 👍/👎 vote removed from a suggestion card."""
        await self._handle_vote_reaction(payload, "remove")

    @suggest.command(name="channel", description=app_commands.locale_str("cmd.suggest-channel.help"))
    @kumiho_check("owner")
    @app_commands.describe(channel=app_commands.locale_str("suggestions.param_channel"))
    async def suggest_channel(
        self, ctx: commands.Context, channel: discord.TextChannel = None
    ) -> None:
        """Sets the server's suggestion channel.

**Usage:** `{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        if not channel:
            return await ctx.send(
                embed=usage_embed(
                    t("suggestions.usage_channel", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        await self.bot.db.execute(
            "INSERT INTO suggestion_config (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
            str(ctx.guild.id), str(channel.id)
        )
        await ctx.send(
            embed=success_embed(
                t("suggestions.channel_set_title", loc),
                t("suggestions.channel_set_body", loc, mention=channel.mention),
                thumbnail_url=thumb,
                footer=t("suggestions.footer", loc),
                fields=[(t("suggestions.field_channel", loc), channel.mention, True), (t("suggestions.field_server", loc), ctx.guild.name, True)],
            )
        )

    @suggest.command(name="logchannel", description=app_commands.locale_str("cmd.suggest-logchannel.help"))
    @kumiho_check("owner")
    @app_commands.describe(channel=app_commands.locale_str("suggestions.param_log_channel"))
    async def suggest_logchannel(
        self, ctx: commands.Context, channel: discord.TextChannel = None
    ) -> None:
        """Sets the channel that receives suggestion decision records.

**Usage:** `{prefix}suggest logchannel <#kanal>` • `/suggest logchannel channel:#kanal`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        if not channel:
            return await ctx.send(
                embed=usage_embed(
                    t("suggestions.usage_logchannel", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        await self.bot.db.execute(
            "INSERT INTO suggestion_config (guild_id, log_channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET log_channel_id=excluded.log_channel_id",
            str(ctx.guild.id), str(channel.id)
        )
        await ctx.send(
            embed=success_embed(
                t("suggestions.log_channel_set_title", loc),
                t("suggestions.log_channel_set_body", loc, mention=channel.mention),
                thumbnail_url=thumb,
                footer=t("suggestions.footer", loc),
                fields=[(t("suggestions.field_channel", loc), channel.mention, True), (t("suggestions.field_server", loc), ctx.guild.name, True)],
            )
        )

    async def _log_decision_to_channel(
        self,
        ctx: commands.Context,
        *,
        suggestion_id: int,
        text: str,
        author,
        author_id,
        old_display_status: str,
        display_status: str,
        reason: str,
        log_channel_id,
        loc: str,
        color: discord.Color,
        votes=None,
    ) -> None:
        """Best-effort decision record posted to the configured log channel.

        Silent skip when no log channel is configured (NULL / legacy row
        without the column) or when the channel cannot be resolved. Any
        send failure is swallowed (Forbidden at debug level, everything
        else as a warning) so it can never break the status update, which
        has already been applied to the database and board card.
        """
        if not log_channel_id:
            return
        try:
            log_chan = ctx.guild.get_channel(int(log_channel_id))
        except Exception:
            log_chan = None
        if log_chan is None:
            return
        fields = [
            (t("suggestions.field_suggestion_no", loc), f"#{suggestion_id}", True),
            (t("suggestions.field_author", loc), _mention_of(author, author_id), True),
            (t("suggestions.field_staff", loc), _mention_of(ctx.author, getattr(ctx.author, "id", None)), True),
            (t("suggestions.field_old_status", loc), old_display_status, True),
            (t("suggestions.field_new_status", loc), display_status, True),
        ]
        if votes is not None:
            fields.append((t("suggestions.field_votes", loc), _vote_count_line(loc, votes), True))
        if reason:
            fields.append((t("suggestions.field_staff_note", loc), reason, False))
        embed = standard_embed(
            title=t("suggestions.decision_log_title", loc, id=suggestion_id),
            description=(text or "")[:1024],
            color=color,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("suggestions.footer", loc),
            fields=fields,
        )
        try:
            await log_chan.send(embed=embed)
        except discord.Forbidden:
            log.debug(
                "Suggestion decision log could not be posted (forbidden; suggestion_id=%s log_channel_id=%s)",
                suggestion_id,
                log_channel_id,
            )
        except Exception:
            log.warning(
                "Suggestion decision log could not be posted (suggestion_id=%s log_channel_id=%s)",
                suggestion_id,
                log_channel_id,
            )

    async def _notify_author_of_status_change(
        self,
        ctx: commands.Context,
        author,
        suggestion_id: int,
        display_status: str,
        reason: str,
        loc: str,
        color: discord.Color,
        votes=None,
    ) -> None:
        """Best-effort DM telling the suggestion author the new status.

        Mirrors the other DM fallbacks in the codebase (e.g.
        ``Events/onboarding.py``): a closed DM channel or any other send
        failure is swallowed so it can never break the status update,
        which has already been applied to the database and board card.
        """
        if author is None:
            return
        send = getattr(author, "send", None)
        if not callable(send):
            return
        fields = [
            (t("suggestions.field_suggestion_no", loc), f"#{suggestion_id}", True),
            (t("suggestions.field_status", loc), display_status, True),
        ]
        if votes is not None:
            fields.append((t("suggestions.field_votes", loc), _vote_count_line(loc, votes), True))
        if reason:
            fields.append((t("suggestions.field_staff_note", loc), reason, False))
        embed = standard_embed(
            title=t("suggestions.author_dm_title", loc),
            description=t("suggestions.author_dm_body", loc, id=suggestion_id, status=display_status),
            color=color,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("suggestions.footer", loc),
            fields=fields,
        )
        try:
            await send(embed=embed)
        except discord.Forbidden:
            # The author has DMs closed; the status change is already
            # applied, so this stays silent by design.
            pass
        except Exception:
            log.warning(
                "Suggestion status DM could not be sent (suggestion_id=%s author_id=%s)",
                suggestion_id,
                getattr(author, "id", None),
            )

    async def _update_status(
        self,
        ctx: commands.Context,
        suggestion_id: int,
        status: str,
        color: discord.Color,
        status_text: str,
        reason: str,
    ) -> None:
        """Updates the suggestion status, rewrites the board card and notifies.

**Usage:** `/suggest approve|deny|consider suggestion_id:<id>` • `{prefix}suggest approve <id>`"""
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        status_key = _SUGGESTION_STATUS_KEYS.get(status)
        display_status = t(status_key, loc) if status_key else status_text
        g_id = str(ctx.guild.id)

        sg = await self.bot.db.fetchone("SELECT * FROM suggestions WHERE guild_id=? AND suggestion_id=?", g_id, suggestion_id)
        if not sg:
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.not_found_title", loc),
                    t("suggestions.not_found_body", loc, id=suggestion_id),
                    thumbnail_url=thumb,
                )
            )

        conf = await self.bot.db.fetchone("SELECT * FROM suggestion_config WHERE guild_id=?", g_id)
        chan_id = _row_get(conf, "channel_id")
        chan = ctx.guild.get_channel(int(chan_id)) if chan_id else None
        if not chan:
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.board_channel_not_found_title", loc),
                    t("suggestions.board_channel_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        try:
            msg = await chan.fetch_message(int(sg["message_id"]))
        except Exception:
            log.exception("Suggestion message could not be fetched (suggestion_id=%s)", suggestion_id)
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.message_unreachable_title", loc),
                    t("suggestions.message_unreachable_body", loc),
                    thumbnail_url=thumb,
                )
            )

        old_status = _row_get(sg, "status") or "pending"
        old_status_key = _SUGGESTION_STATUS_KEYS.get(old_status)
        old_display_status = t(old_status_key, loc) if old_status_key else str(old_status)
        log_channel_id = _row_get(conf, "log_channel_id")
        # Final tally frozen at decision time: the same counters go onto
        # the rewritten card, the author DM and the decision log.
        votes = await _fetch_vote_counts(self.bot.db, g_id, suggestion_id)

        await self.bot.db.execute("UPDATE suggestions SET status=?, reason=? WHERE suggestion_id=?", status, reason, suggestion_id)

        author_id = int(sg["author_id"])
        author = ctx.guild.get_member(author_id)
        if author is None:
            # The author may simply be uncached; one fetch attempt is worth
            # it so the status DM below can still reach them. Any failure
            # just leaves ``author`` as None and the DM is skipped.
            fetch_member = getattr(ctx.guild, "fetch_member", None)
            if callable(fetch_member):
                try:
                    author = await fetch_member(author_id)
                except Exception:
                    author = None

        embed = _suggestion_embed(
            suggestion_id,
            sg["text"],
            author,
            status_text=display_status,
            reason=reason,
            color=color,
            locale=loc,
            votes=votes,
        )
        embed.set_footer(text=t("suggestions.card_footer", loc))
        await msg.edit(embed=embed)

        await self._notify_author_of_status_change(
            ctx, author, suggestion_id, display_status, reason, loc, color, votes=votes
        )

        await self._log_decision_to_channel(
            ctx,
            suggestion_id=suggestion_id,
            text=sg["text"],
            author=author,
            author_id=author_id,
            old_display_status=old_display_status,
            display_status=display_status,
            reason=reason,
            log_channel_id=log_channel_id,
            loc=loc,
            color=color,
            votes=votes,
        )

        await ctx.send(
            embed=success_embed(
                t("suggestions.update_success_title", loc),
                t("suggestions.update_success_body", loc, id=suggestion_id, status=display_status),
                thumbnail_url=thumb,
                footer=t("suggestions.footer", loc),
                fields=[
                    (t("suggestions.field_suggestion_no", loc), f"#{suggestion_id}", True),
                    (t("suggestions.field_channel", loc), chan.mention, True),
                    (t("suggestions.field_staff", loc), ctx.author.mention, True),
                    (t("suggestions.field_note", loc), reason or "—", False),
                ],
            )
        )

    @suggest.command(name="approve", description=app_commands.locale_str("cmd.approve.help"))
    @kumiho_check("owner")
    @app_commands.describe(
        suggestion_id=app_commands.locale_str("suggestions.param_suggestion_id_approve"),
        reason=app_commands.locale_str("suggestions.param_reason_approve"),
    )
    async def suggest_approve(
        self, ctx: commands.Context, suggestion_id: int = None, *, reason: str = ""
    ) -> None:
        """Approves a suggestion.

**Usage:** `{prefix}suggest approve <id> [reason]` • `/suggest approve suggestion_id:<id> reason:<note>`"""
        await ctx.defer(ephemeral=True)
        loc = await _loc_for_ctx(ctx)
        if suggestion_id is None:
            return await ctx.send(
                embed=usage_embed(
                    t("suggestions.usage_approve", loc, prefix=ctx.prefix),
                    thumbnail_url=bot_thumbnail(ctx.bot),
                    locale=loc,
                )
            )
        await self._update_status(
            ctx, suggestion_id, "approved", discord.Color.green(), t("suggestions.status_approved", loc), reason
        )

    @suggest.command(name="deny", description=app_commands.locale_str("cmd.deny.help"))
    @kumiho_check("owner")
    @app_commands.describe(
        suggestion_id=app_commands.locale_str("suggestions.param_suggestion_id_deny"),
        reason=app_commands.locale_str("suggestions.param_reason_deny"),
    )
    async def suggest_deny(
        self, ctx: commands.Context, suggestion_id: int = None, *, reason: str = ""
    ) -> None:
        """Rejects a suggestion.

**Usage:** `{prefix}suggest deny <id> [reason]` • `/suggest deny suggestion_id:<id> reason:<note>`"""
        await ctx.defer(ephemeral=True)
        loc = await _loc_for_ctx(ctx)
        if suggestion_id is None:
            return await ctx.send(
                embed=usage_embed(
                    t("suggestions.usage_deny", loc, prefix=ctx.prefix),
                    thumbnail_url=bot_thumbnail(ctx.bot),
                    locale=loc,
                )
            )
        await self._update_status(
            ctx, suggestion_id, "denied", discord.Color.red(), t("suggestions.status_denied", loc), reason
        )

    @suggest.command(name="consider", description=app_commands.locale_str("cmd.consider.help"))
    @kumiho_check("owner")
    @app_commands.describe(
        suggestion_id=app_commands.locale_str("suggestions.param_suggestion_id_consider"),
        reason=app_commands.locale_str("suggestions.param_reason_consider"),
    )
    async def suggest_consider(
        self, ctx: commands.Context, suggestion_id: int = None, *, reason: str = ""
    ) -> None:
        """Takes a suggestion under consideration.

**Usage:** `{prefix}suggest consider <id> [reason]` • `/suggest consider suggestion_id:<id> reason:<note>`"""
        await ctx.defer(ephemeral=True)
        loc = await _loc_for_ctx(ctx)
        if suggestion_id is None:
            return await ctx.send(
                embed=usage_embed(
                    t("suggestions.usage_consider", loc, prefix=ctx.prefix),
                    thumbnail_url=bot_thumbnail(ctx.bot),
                    locale=loc,
                )
            )
        await self._update_status(
            ctx,
            suggestion_id,
            "considered",
            discord.Color.blue(),
            t("suggestions.status_considered", loc),
            reason,
        )

    async def _can_use_suggest_panel(self, interaction: discord.Interaction) -> bool:
        """Re-evaluates permission at every panel step.

        Cog methods called directly do not run @kumiho_check, so the
        select/button/modal steps use this helper; it fails closed
        (no permission) on error.
        """
        try:
            return bool(
                await evaluate_kumiho_permissions(interaction, "oneripanel", "owner")
            )
        except Exception:
            return False

    async def _panel_ctx(self, interaction: discord.Interaction, message=None):
        """Builds a fake ctx AFTER defer (get_context before defer is forbidden)."""
        ctx = await self.bot.get_context(message or interaction.message)
        ctx.author = interaction.user
        return ctx

    @commands.command(
        name="oneripanel",
        aliases=["suggestpanel"],
        help="Opens a panel listing pending suggestions in a select to approve/reject/consider them",
    )
    @kumiho_check("owner")
    @commands.cooldown(1, 10.0, commands.BucketType.user)
    async def oneripanel(self, ctx: commands.Context) -> None:
        """Opens the review panel for pending (undecided) suggestions (no ID typing).

**Usage:** `{prefix}oneripanel` — pick a suggestion from the list, press Approve/Reject/Consider."""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        loc = await _loc_for_ctx(ctx)
        if ctx.guild is None:
            return await ctx.send(
                embed=error_embed(
                    t("suggestions.panel_guild_required_title", loc),
                    t("suggestions.panel_guild_required_body", loc),
                    thumbnail_url=thumb,
                )
            )
        rows = await self.bot.db.fetchall(
            "SELECT suggestion_id, text FROM suggestions "
            "WHERE guild_id=? AND status='pending' "
            "ORDER BY suggestion_id DESC LIMIT 25",
            str(ctx.guild.id),
        )
        if not rows:
            return await ctx.send(
                embed=standard_embed(
                    title=t("suggestions.panel_no_pending_title", loc),
                    description=t("suggestions.panel_no_pending_body", loc),
                    color=discord.Color.blurple(),
                    thumbnail_url=thumb,
                    footer=t("suggestions.footer", loc),
                )
            )
        view = SuggestionReviewPanel(self, owner_id=ctx.author.id, rows=rows, locale=loc)
        await ctx.send(
            embed=standard_embed(
                title=t("suggestions.panel_title", loc),
                description=t("suggestions.panel_description", loc),
                color=discord.Color.blurple(),
                thumbnail_url=thumb,
                footer=t("suggestions.footer", loc),
            ),
            view=view,
        )


async def _suggestion_id_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Suggests the guild's suggestions for the suggestion-id parameter."""
    if not interaction.guild_id:
        return []
    rows = await interaction.client.db.fetchall(
        "SELECT suggestion_id, text, status FROM suggestions WHERE guild_id=? ORDER BY suggestion_id DESC LIMIT 50",
        str(interaction.guild_id),
    )
    choices: list[app_commands.Choice[int]] = []
    for row in rows:
        s_id = int(row["suggestion_id"])
        text = str(row["text"]).replace("\n", " ").replace("\r", " ")
        label = f"#{s_id} • {row['status']} • {text[:60]}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=s_id))
    return choices[:25]


for _cmd_name in ("suggest_approve", "suggest_deny", "suggest_consider"):
    getattr(Suggestions, _cmd_name).autocomplete("suggestion_id")(_suggestion_id_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Suggestions(bot))
