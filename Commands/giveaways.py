from __future__ import annotations
"""
Commands/giveaways.py
---------------------
Server-scoped, background automated giveaway system.

Storage: Data/giveaways.json
(giveaway data stays in JSON - it is instant, ephemeral data)

Commands run both as slash (`/giveaway ...`) and prefix (`f.giveaway ...`);
the prefix form is kept for backward compatibility.
"""

from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.i18n import normalize_locale, plural, t
from discord.app_commands import locale_str
from core.embed import (
    bot_thumbnail,
    error_embed,
    panel_denial_text,
    standard_embed,
    success_embed,
    usage_embed,
)
import logging
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.utils import json_load, json_save, parse_duration

log = logging.getLogger(__name__)

DB_FILE = Path("Data/giveaways.json")

FOOTER = "Kumiho • Giveaway System"  # legacy default; localized via giveaway.footer


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fake DBs keep 'tr' (main rule)."""
    import inspect as _inspect

    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not _inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


async def _ctx_loc(ctx) -> str:
    interaction = getattr(ctx, "interaction", None)
    bot = getattr(ctx, "bot", None)
    if bot is None and interaction is not None:
        bot = getattr(interaction, "client", None)
    return await _resolve_loc(
        bot,
        user_id=getattr(getattr(ctx, "author", None), "id", None),
        guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        interaction=interaction,
    )


def _load() -> dict:
    data = json_load(DB_FILE)
    data.setdefault("active", [])
    data.setdefault("history", [])
    return data


def _format_relative_ts(ts) -> str:
    """Turn an epoch into `discord.utils.format_dt(..., style="R")` output.

    (The installed discord.py version has no `utils.utcfromtimestamp`.)
    """
    return discord.utils.format_dt(
        datetime.fromtimestamp(ts, tz=timezone.utc), style="R"
    )


# ── Panel (UX-L) helpers ──────────────────────────────────────────────────
# Panel flow: button -> single modal (duration + prize) -> confirm -> run.
# The typed (`f.giveaway start <duration> <prize>`) path is kept; both use
# the same `_create_giveaway` helper.

_PANEL_DURATION_RE = re.compile(r"(?:\d+\s*[smhd]?\s*)+", re.IGNORECASE)
_PANEL_DURATION_TOKEN_RE = re.compile(r"(?P<value>\d+)\s*(?P<unit>[smhd]?)", re.IGNORECASE)


def parse_panel_duration(text: str | None) -> int | None:
    """Convert modal duration text to seconds; None when invalid.

    Unlike the typed path, the whole text must be consumed: "abc", "10x",
    "0m", "" are politely rejected (the user gets the modal again).
    No unit means minutes (same as `parse_duration`).
    """
    if not text or not text.strip():
        return None
    stripped = text.strip().lower()
    if not _PANEL_DURATION_RE.fullmatch(stripped):
        return None
    secs = sum(
        int(m.group("value")) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group("unit") or "m"]
        for m in _PANEL_DURATION_TOKEN_RE.finditer(stripped)
    )
    return secs if secs > 0 else None


def format_panel_duration(secs: int, locale: str = "tr") -> str:
    """Format seconds readably for the confirm embed (e.g. "1d 2h 30m")."""
    loc = normalize_locale(locale)
    units = (
        ("d", "h", "m", "s") if loc == "en" else ("g", "sa", "dk", "sn")
    )
    parts = []
    days, rem = divmod(int(secs), 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    if days:
        parts.append(f"{days}{units[0]}")
    if hours:
        parts.append(f"{hours}{units[1]}")
    if minutes:
        parts.append(f"{minutes}{units[2]}")
    if seconds:
        parts.append(f"{seconds}{units[3]}")
    return " ".join(parts) or f"0{units[3]}"


async def _panel_can_start(interaction: discord.Interaction) -> bool:
    """Re-check permission at every panel step (the `owner` gate of the typed path).

    Permission denial/DB error silently returns False - the caller shows a
    polite error; the panel flow never runs without permission.
    """
    if interaction.guild is None:
        return False
    try:
        return bool(
            await evaluate_kumiho_permissions(interaction, "giveaway", "owner")
        )
    except Exception:
        return False


async def _create_giveaway(bot, channel, guild_id, author, secs, prize, winners_count=1, loc=None):
    """Send the giveaway announcement, add the 🎉 reaction and write the record.

    Shared by the typed and panel paths; the record schema
    (`Data/giveaways.json` active entry) is identical on both paths.
    Returns: (message, end_time)
    """
    if loc is None:
        loc = await _resolve_loc(bot, guild_id=guild_id)
    end_time = time.time() + secs
    end_time_dt = _format_relative_ts(end_time)
    embed = standard_embed(
        title=t("giveaway.create_title", loc),
        description=t("giveaway.create_body", loc, prize=prize, ends=end_time_dt, count=int(winners_count)),
        color=discord.Color.green(),
        thumbnail_url=bot_thumbnail(bot),
        footer=t("giveaway.create_footer_host", loc, footer=t("giveaway.footer", loc), author=author),
        fields=[
            (t("giveaway.field_duration", loc), t("giveaway.duration_mins", loc, mins=secs // 60), True),
            (t("giveaway.field_host", loc), author.mention, True),
            (t("giveaway.field_prize", loc), prize, True),
        ],
    )
    msg = await channel.send(embed=embed)
    await msg.add_reaction("🎉")

    data = _load()
    data["active"].append(
        {
            "guild_id": guild_id,
            "channel_id": channel.id,
            "message_id": msg.id,
            "end_time": end_time,
            "prize": prize,
            "winners_count": int(winners_count),
        }
    )
    json_save(DB_FILE, data)
    return msg, end_time


class Giveaways(commands.Cog):
    category = "Genel Araçlar"
    category_emoji = "🎉"
    """
    State-of-the-art server-scoped background task-loop automated giveaways system.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Genel Araçlar"
        self.category_emoji = "🎉"
        self.bot = bot
        self.check_active_giveaways.start()


    def cog_unload(self) -> None:
        self.check_active_giveaways.cancel()

    @tasks.loop(seconds=10.0)
    async def check_active_giveaways(self) -> None:
        await self.bot.wait_until_ready()
        data = _load()
        active_list = data.get("active", [])
        if not active_list:
            return

        now = time.time()
        updated_active = []
        changed = False

        for gw in active_list:
            if now >= gw["end_time"]:
                changed = True
                await self._end_giveaway(gw, data)
            else:
                updated_active.append(gw)

        if changed:
            data["active"] = updated_active
            json_save(DB_FILE, data)

    async def _end_giveaway(self, gw: dict, data: dict) -> None:
        loc = await _resolve_loc(self.bot, guild_id=gw.get("guild_id"))
        footer = t("giveaway.footer", loc)
        guild = self.bot.get_guild(gw["guild_id"])
        if not guild:
            data["history"].append(gw)
            return
        channel = guild.get_channel(gw["channel_id"])
        if not channel:
            data["history"].append(gw)
            return
        try:
            msg = await channel.fetch_message(gw["message_id"])
        except discord.NotFound:
            data["history"].append(gw)
            return
        except Exception:
            log.exception(
                "_end_giveaway: giveaway message could not be fetched, "
                "moving record to history (message_id=%s, prize=%r)",
                gw.get("message_id"),
                gw.get("prize"),
            )
            data["history"].append(gw)
            return

        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        no_entry_embed = standard_embed(
            title=t("giveaway.ended_title", loc),
            description=t("giveaway.ended_no_entry_body", loc, prize=gw['prize']),
            color=discord.Color.red(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=footer,
        )

        if not reaction:
            await msg.edit(embed=no_entry_embed)
            await channel.send(t("giveaway.ended_no_entry_msg", loc, prize=gw['prize']))
            data["history"].append(gw)
            return

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            await msg.edit(embed=no_entry_embed)
            await channel.send(t("giveaway.ended_no_entry_msg", loc, prize=gw['prize']))
            data["history"].append(gw)
            return

        winners_count = gw.get("winners_count", 1)
        winners = random.sample(users, min(len(users), winners_count))
        mentions = ", ".join(w.mention for w in winners)

        embed_ended = standard_embed(
            title=t("giveaway.ended_title", loc),
            description=t("giveaway.ended_body", loc, prize=gw['prize'], winners=mentions),
            color=discord.Color.green(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=footer,
            fields=[(t("giveaway.field_entrants", loc), str(len(users)), True)],
        )
        await msg.edit(embed=embed_ended)
        await channel.send(
            t("giveaway.ended_win_msg", loc, winners=mentions, prize=gw['prize'])
        )
        gw["winners"] = [w.id for w in winners]
        data["history"].append(gw)

    # ── Commands ─────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="giveaway",
        aliases=["gway", "cekilis"],
        invoke_without_command=True,
        description="Starts and manages giveaways",
    )
    @kumiho_check("owner")
    async def giveaway_group(self, ctx: commands.Context) -> None:
        """Opens the giveaway system setup menu.

**Usage:** `{prefix}giveaway` • `/giveaway`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        from Commands.administration.setup import GiveawaySetupView
        embed = standard_embed(
            title=t("giveaway.group_title", loc),
            description=t("giveaway.group_body", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("giveaway.footer", loc),
            fields=[
                (t("giveaway.field_start_cmd", loc), "`/giveaway start` • `f.giveaway start`", True),
                (t("giveaway.field_early_end", loc), "`/giveaway end`", True),
                (t("giveaway.field_reroll", loc), "`/giveaway reroll`", True),
                (t("giveaway.field_active_list", loc), "`/giveaway list`", True),
            ],
        )
        # Panel button + the existing setup view's items (channel setup kept).
        view = GiveawayStartPanelView(
            self.bot, owner_id=ctx.author.id, channel=ctx.channel, locale=loc
        )
        for item in GiveawaySetupView(self.bot, loc=loc).children:
            view.add_item(item)
        await ctx.send(embed=embed, view=view)

    @giveaway_group.command(
        name="start",
        description="Starts a new giveaway in the current channel",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        duration=locale_str("giveaway.param_duration"),
        prize=locale_str("giveaway.param_prize"),
        winners_count=locale_str("giveaway.param_winners"),
    )
    async def giveaway_start(
        self,
        ctx: commands.Context,
        duration: str = None,
        *,
        prize: str = None,
        winners_count: app_commands.Range[int, 1, 20] = 1,
    ) -> None:
        """Starts a giveaway in the current channel.

**Usage:** `{prefix}giveaway start <duration> <prize>` • `/giveaway start duration:<10m> prize:<Prize>`
"""
        thumb = bot_thumbnail(ctx.bot)
        if not duration or not prize:
            # No-arg usage: no-typing panel (button -> modal -> confirm).
            # The typed alternative stays in the embed text.
            await ctx.defer(ephemeral=True)
            loc = await _ctx_loc(ctx)
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.start_usage_line", loc, prefix=ctx.prefix),
                    description=t("giveaway.start_noargs_body", loc),
                    thumbnail_url=thumb,
                    locale=loc,
                ),
                view=GiveawayStartPanelView(
                    self.bot, owner_id=ctx.author.id, channel=ctx.channel, locale=loc
                ),
            )

        secs = parse_duration(duration)
        if secs <= 0:
            await ctx.defer(ephemeral=True)
            loc = await _ctx_loc(ctx)
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.invalid_duration_title", loc),
                    t("giveaway.invalid_duration_body", loc),
                    thumbnail_url=thumb,
                )
            )

        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        msg, end_time = await _create_giveaway(
            ctx.bot, ctx.channel, ctx.guild.id, ctx.author, secs, prize, winners_count, loc=loc
        )
        end_time_dt = _format_relative_ts(end_time)

        # Clean up the command message on the prefix path (no-op on slash).
        if ctx.interaction is None:
            try:
                await ctx.message.delete()
            except Exception:
                pass

        await ctx.send(
            embed=success_embed(
                t("giveaway.started_title", loc),
                t("giveaway.started_body", loc, prize=prize, ends=end_time_dt),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[
                    (t("giveaway.field_channel", loc), ctx.channel.mention, True),
                    (t("giveaway.field_message_id", loc), f"`{msg.id}`", True),
                    (t("giveaway.field_winner_singular", loc), str(int(winners_count)), True),
                ],
            )
        )

    @giveaway_group.command(
        name="end",
        description="Ends an active giveaway early",
    )
    @kumiho_check("owner")
    @app_commands.describe(message_id=locale_str("giveaway.param_message_id_end"))
    async def giveaway_end(
        self, ctx: commands.Context, message_id: int
    ) -> None:
        """Ends an active giveaway early.

The message ID is required — copy it from the start confirmation's
'Message ID' field or from `/giveaway list`.

**Usage:** `{prefix}giveaway end <message_id>` • `/giveaway end message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.end_usage_line", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        data = _load()
        target = next(
            (gw for gw in data["active"] if gw["message_id"] == message_id), None
        )

        if not target:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.end_not_found_title", loc),
                    t("giveaway.end_not_found_body", loc, message_id=message_id),
                    thumbnail_url=thumb,
                )
            )

        target["end_time"] = time.time()
        await self._end_giveaway(target, data)
        data["active"].remove(target)
        json_save(DB_FILE, data)
        await ctx.send(
            embed=success_embed(
                t("giveaway.end_done_title", loc),
                t("giveaway.end_done_body", loc, message_id=message_id),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[(t("giveaway.field_prize", loc), target.get("prize", "—"), True)],
            )
        )

    @giveaway_group.command(
        name="reroll",
        description="Picks a new winner for a finished giveaway",
    )
    @kumiho_check("owner")
    @app_commands.describe(message_id=locale_str("giveaway.param_message_id_reroll"))
    async def giveaway_reroll(
        self, ctx: commands.Context, message_id: int = None
    ) -> None:
        """Picks a new winner for a finished giveaway.

**Usage:** `{prefix}giveaway reroll <message_id>` • `/giveaway reroll message_id:<id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not message_id:
            return await ctx.send(
                embed=usage_embed(
                    t("giveaway.reroll_usage_line", loc, prefix=ctx.prefix), thumbnail_url=thumb, locale=loc
                )
            )

        data = _load()
        # Check still active
        if any(gw["message_id"] == message_id for gw in data["active"]):
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reroll_still_active_title", loc),
                    t("giveaway.reroll_still_active_body", loc),
                    thumbnail_url=thumb,
                )
            )

        target = next(
            (gw for gw in data["history"] if gw["message_id"] == message_id), None
        )
        if not target:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reroll_not_found_title", loc),
                    t("giveaway.reroll_not_found_body", loc, message_id=message_id),
                    thumbnail_url=thumb,
                )
            )

        channel = ctx.guild.get_channel(target["channel_id"])
        if not channel:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.channel_not_found_title", loc),
                    t("giveaway.channel_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        try:
            msg = await channel.fetch_message(target["message_id"])
        except Exception:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.message_not_found_title", loc),
                    t("giveaway.message_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        if not reaction:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.reaction_not_found_title", loc),
                    t("giveaway.reaction_not_found_body", loc),
                    thumbnail_url=thumb,
                )
            )

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            return await ctx.send(
                embed=error_embed(
                    t("giveaway.no_entrants_title", loc),
                    t("giveaway.no_entrants_body", loc),
                    thumbnail_url=thumb,
                )
            )

        new_winner = random.choice(users)
        await channel.send(
            t("giveaway.reroll_msg", loc, prize=target['prize'], winner=new_winner.mention)
        )
        await ctx.send(
            embed=success_embed(
                t("giveaway.reroll_done_title", loc),
                t("giveaway.reroll_done_body", loc, prize=target['prize'], winner=new_winner.mention),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=[
                    (t("giveaway.field_prize", loc), target["prize"], True),
                    (t("giveaway.field_winner_singular", loc), new_winner.mention, True),
                    (t("giveaway.field_channel", loc), channel.mention, True),
                ],
            )
        )

    @giveaway_group.command(
        name="list",
        description="Lists the active giveaways on this server",
    )
    async def giveaway_list(self, ctx: commands.Context) -> None:
        """Lists the active giveaways on this server.

**Usage:** `{prefix}giveaway list` • `/giveaway list`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        thumb = bot_thumbnail(ctx.bot)
        data = _load()
        guild_active = [
            gw for gw in data["active"] if gw["guild_id"] == ctx.guild.id
        ]

        if not guild_active:
            return await ctx.send(
                embed=standard_embed(
                    t("giveaway.list_none_title", loc),
                    t("giveaway.list_none_body", loc),
                    discord.Color.orange(),
                    thumbnail_url=thumb,
                    footer=t("giveaway.footer", loc),
                    fields=[(t("giveaway.field_new_giveaway", loc), "`/giveaway start`", False)],
                )
            )

        fields = []
        for idx, gw in enumerate(guild_active, 1):
            chan = ctx.guild.get_channel(gw["channel_id"])
            chan_mention = chan.mention if chan else f"ID: {gw['channel_id']}"
            time_dt = _format_relative_ts(gw["end_time"])
            fields.append((
                f"#{idx} • {gw['prize']}",
                t("giveaway.list_entry_body", loc, channel=chan_mention, ends=time_dt, message_id=gw['message_id'], count=gw.get('winners_count', 1)),
                False,
            ))

        await ctx.send(
            embed=standard_embed(
                t("giveaway.list_title", loc),
                plural("giveaway.list_count", len(guild_active), loc),
                discord.Color.green(),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", loc),
                fields=fields[:25],
            )
        )

    @commands.command(name="giveawaypanel", aliases=["cekilispanel"])
    @kumiho_check("owner")
    async def giveaway_panel(self, ctx: commands.Context) -> None:
        """Opens the giveaway start panel (button -> form -> confirm).

**Usage:** `{prefix}giveawaypanel`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        embed = standard_embed(
            title=t("giveaway.panel_title_cmd", loc),
            description=t("giveaway.panel_body_cmd", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=t("giveaway.footer", loc),
            fields=[(t("giveaway.field_channel", loc), ctx.channel.mention, True)],
        )
        await ctx.send(
            embed=embed,
            view=GiveawayStartPanelView(
                self.bot, owner_id=ctx.author.id, channel=ctx.channel, locale=loc
            ),
        )


# ---------------------------------------------------------------------------
# Panel flow (UX-L): button -> modal (duration + prize in one form) -> confirm
# ---------------------------------------------------------------------------
# Permission is checked in two layers at every step: (1) non-owners are
# rejected by `interaction_check`, (2) every handler re-evaluates the
# command's `owner` gate via `_panel_can_start` (role/command-disabled
# settings may have changed). On modal-opening buttons the first response
# must be `send_modal` (Discord rule); in all other handlers the first
# line is `defer(ephemeral=True)`.


async def _open_start_modal(interaction: discord.Interaction, bot, owner_id: int, channel, locale="tr") -> None:
    """Re-check permission and open the duration+prize modal."""
    loc = normalize_locale(locale)
    if interaction.user.id != owner_id:
        return await interaction.response.send_message(
            embed=error_embed(
                t("giveaway.unauthorized_title", loc),
                t("giveaway.unauthorized_open_body", loc),
                thumbnail_url=bot_thumbnail(bot),
            ),
            ephemeral=True,
        )
    if not await _panel_can_start(interaction):
        return await interaction.response.send_message(
            embed=error_embed(
                t("giveaway.unauthorized_title", loc),
                panel_denial_text("giveaway.unauthorized_start_body", loc, required_key="errors.panel_required_admin_role"),
                thumbnail_url=bot_thumbnail(bot),
            ),
            ephemeral=True,
        )
    await interaction.response.send_modal(
        GiveawayStartModal(bot, owner_id=owner_id, channel=channel or interaction.channel, locale=loc)
    )


class GiveawayStartModal(discord.ui.Modal, title="🎉 Start Giveaway"):
    duration_input = discord.ui.TextInput(
        label="Duration",
        placeholder="E.g.: 10m, 2h, 30s, 1d (a bare number means minutes)",
        required=True,
        max_length=20,
    )
    prize_input = discord.ui.TextInput(
        label="Prize",
        placeholder="E.g.: Nitro, 1000 points...",
        required=True,
        max_length=100,
    )

    def __init__(self, bot, owner_id: int, channel=None, locale="tr"):
        self.locale = normalize_locale(locale)
        super().__init__(title=t("giveaway.modal_title", self.locale))
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.duration_input.label = t("giveaway.modal_duration_label", self.locale)
        self.duration_input.placeholder = t("giveaway.modal_duration_placeholder", self.locale)
        self.prize_input.label = t("giveaway.modal_prize_label", self.locale)
        self.prize_input.placeholder = t("giveaway.modal_prize_placeholder", self.locale)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if interaction.user.id != self.owner_id or not await _panel_can_start(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    t("giveaway.unauthorized_title", self.locale),
                    panel_denial_text("giveaway.unauthorized_start_body", self.locale, required_key="errors.panel_required_admin_role"),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        prize = self.prize_input.value.strip()
        secs = parse_panel_duration(self.duration_input.value)
        if secs is None or not prize:
            # Polite error + reopen the modal (the same form opens again).
            return await interaction.followup.send(
                embed=error_embed(
                    t("giveaway.invalid_duration_title", self.locale),
                    t("giveaway.modal_invalid_body", self.locale),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
                view=GiveawayRetryView(self.bot, owner_id=self.owner_id, channel=self.channel or interaction.channel, locale=self.locale),
            )
        end_time_dt = _format_relative_ts(time.time() + secs)
        channel = self.channel or interaction.channel
        embed = standard_embed(
            title=t("giveaway.confirm_title", self.locale),
            description=t("giveaway.confirm_body", self.locale, prize=prize, duration=format_panel_duration(secs, self.locale), ends=end_time_dt, channel=channel.mention),
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer=t("giveaway.footer", self.locale),
        )
        await interaction.followup.send(
            embed=embed,
            ephemeral=True,
            view=GiveawayConfirmView(
                self.bot,
                owner_id=self.owner_id,
                channel=channel,
                secs=secs,
                prize=prize,
                winners_count=1,
                locale=self.locale,
            ),
        )


class GiveawayStartPanelView(discord.ui.View):
    """Single-button start panel: button -> modal."""

    def __init__(self, bot, owner_id: int, channel=None, locale="tr"):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.locale = normalize_locale(locale)
        self.btn_start.label = t("giveaway.btn_start", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🎉 Start Giveaway", style=discord.ButtonStyle.success, emoji="🎉")
    async def btn_start(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await _open_start_modal(interaction, self.bot, self.owner_id, self.channel, locale=self.locale)


class GiveawayRetryView(discord.ui.View):
    """Single button after an invalid duration: reopens the form."""

    def __init__(self, bot, owner_id: int, channel=None, locale="tr"):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.locale = normalize_locale(locale)
        self.btn_retry.label = t("giveaway.btn_retry", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="🔁 Try Again", style=discord.ButtonStyle.primary, emoji="🔁")
    async def btn_retry(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await _open_start_modal(interaction, self.bot, self.owner_id, self.channel, locale=self.locale)


class GiveawayConfirmView(discord.ui.View):
    """Post-modal confirm: Confirm -> real giveaway, Cancel -> nothing is written."""

    def __init__(self, bot, owner_id: int, channel, secs: int, prize: str, winners_count: int = 1, locale="tr"):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.channel = channel
        self.secs = secs
        self.prize = prize
        self.winners_count = winners_count
        self._finished = False
        self.locale = normalize_locale(locale)
        self.btn_confirm.label = t("giveaway.btn_confirm", self.locale)
        self.btn_cancel.label = t("giveaway.btn_cancel", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def _deny(self, interaction: discord.Interaction) -> None:
        await interaction.followup.send(
            embed=error_embed(
                t("giveaway.unauthorized_title", self.locale),
                panel_denial_text("giveaway.unauthorized_start_body", self.locale, required_key="errors.panel_required_admin_role"),
                thumbnail_url=bot_thumbnail(self.bot),
            ),
            ephemeral=True,
        )

    @discord.ui.button(label="✅ Confirm & Start", style=discord.ButtonStyle.success, emoji="✅")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if self._finished:
            return await interaction.followup.send(
                embed=error_embed(
                    t("giveaway.already_done_title", self.locale),
                    t("giveaway.already_done_body", self.locale),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        if interaction.user.id != self.owner_id or not await _panel_can_start(interaction):
            return await self._deny(interaction)
        self._finished = True
        for child in self.children:
            child.disabled = True
        msg, end_time = await _create_giveaway(
            self.bot,
            self.channel,
            interaction.guild.id,
            interaction.user,
            self.secs,
            self.prize,
            self.winners_count,
            loc=self.locale,
        )
        end_time_dt = _format_relative_ts(end_time)
        await interaction.edit_original_response(
            embed=success_embed(
                t("giveaway.started_title", self.locale),
                t("giveaway.started_body", self.locale, prize=self.prize, ends=end_time_dt),
                thumbnail_url=thumb,
                footer=t("giveaway.footer", self.locale),
                fields=[
                    (t("giveaway.field_channel", self.locale), self.channel.mention, True),
                    (t("giveaway.field_message_id", self.locale), f"`{msg.id}`", True),
                    (t("giveaway.field_winner_singular", self.locale), str(int(self.winners_count)), True),
                ],
            ),
            view=self,
        )

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.danger, emoji="❌")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await self._deny(interaction)
        self._finished = True
        for child in self.children:
            child.disabled = True
        await interaction.edit_original_response(
            embed=standard_embed(
                t("giveaway.cancelled_title", self.locale),
                t("giveaway.cancelled_body", self.locale),
                color=discord.Color.orange(),
                thumbnail_url=bot_thumbnail(self.bot),
                footer=t("giveaway.footer", self.locale),
            ),
            view=self,
        )


# ---------------------------------------------------------------------------
# Autocompletes (bound to hybrid commands after the class definition)
# ---------------------------------------------------------------------------

async def _active_giveaway_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Suggest active giveaway message IDs."""
    data = _load()
    choices: list[app_commands.Choice[int]] = []
    for gw in data.get("active", []):
        if gw.get("guild_id") != interaction.guild_id:
            continue
        prize = str(gw.get('prize', '?')).replace("\n", " ").replace("\r", " ")
        label = f"{prize} • {gw['message_id']}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=int(gw["message_id"])))
    return choices[:25]


async def _history_giveaway_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Suggest past (finished) giveaway message IDs."""
    data = _load()
    choices: list[app_commands.Choice[int]] = []
    for gw in reversed(data.get("history", [])):
        if gw.get("guild_id") != interaction.guild_id:
            continue
        prize = str(gw.get('prize', '?')).replace("\n", " ").replace("\r", " ")
        label = f"{prize} • {gw['message_id']}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=int(gw["message_id"])))
    return choices[:25]


Giveaways.giveaway_end.autocomplete("message_id")(_active_giveaway_autocomplete)
Giveaways.giveaway_reroll.autocomplete("message_id")(_history_giveaway_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Giveaways(bot))
