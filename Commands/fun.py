from __future__ import annotations
"""
Commands/fun.py
---------------
Fun commands: reaction GIFs, games, stats, polls, etc.

The trivia reward is wired into the economy system over SQL.
All user-visible text goes through core.i18n catalogs (locales/*.json);
Turkish source strings are kept only as catalog values, never inline
(except the deliberate plain-string template list in slash_slap, which
is format-pinned by tests/test_slash_slap_output.py).
"""

from core.checks import kumiho_check, kumiho_app_check
import asyncio
import inspect
import html
import io
import logging
import os
import random
import re
import time
from json import load
from pathlib import Path

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from core.embed import EmbedBuilder
from core.i18n import t as _t
from core.quote_card import render_quote_card

log = logging.getLogger(__name__)



ANSWERS_FILE = Path("Data/answers.json")
RAGE_FILE = Path("Data/ragepoints.json")

# Shared embed standard for slash responses (title/color/footer/timestamp).
# Footer text lives in the catalog: fun.footer.


def build_fun_embed(
    title: str | None,
    description: str,
    color: discord.Color,
    user: discord.abc.User | None = None,
    image_url: str | None = None,
    loc: str = "tr",
) -> discord.Embed:
    """Build the standard embed for fun slash commands."""
    builder = EmbedBuilder(title=title, description=description, color=color)
    if image_url:
        builder.set_image(image_url)
    footer_text = _t("fun.footer", loc)
    footer = footer_text if user is None else f"{footer_text} • {user.display_name}"
    return builder.set_footer(footer).set_timestamp().build()


async def _resolve_fun_locale(bot, *, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale for a fun surface.

    Mirrors main._resolve_ctx_locale / onboarding: without a real async
    DB (unit-test fakes, bot not up yet) the legacy behaviour is kept
    ("tr"); with a real DB the chain lives in core.i18n_store
    (user > guild > en; slash passes the interaction for auto-record).
    """
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("fun: locale resolution failed; falling back to tr")
        return "tr"


MESSAGE_LINK_RE = re.compile(
    r"^https?://(?:www\.)?(?:discord|discordapp)\.com/channels/(\d+)/(\d+)/(\d+)/?$"
)


def parse_message_link(link) -> tuple[int, int, int] | None:
    """Parse a Discord message jump-link into (guild, channel, message) ids."""
    if not link:
        return None
    match = MESSAGE_LINK_RE.match(str(link).strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def is_system_message(message) -> bool:
    """True for non-default/reply Discord system messages (joins, pins, ...)."""
    msg_type = getattr(message, "type", None)
    if msg_type is None:
        return False
    name = getattr(msg_type, "name", None) or str(msg_type).rsplit(".", 1)[-1]
    return str(name).strip().lower() not in {"default", "reply", "0", "19"}


async def fetch_quote_avatar(author) -> tuple[bytes | None, str | None]:
    """Return (avatar_bytes, avatar_url); both None means renderer draws a disc."""
    asset = getattr(author, "display_avatar", None) or getattr(author, "avatar", None)
    if asset is None:
        return None, None
    replace = getattr(asset, "replace", None)
    if callable(replace):
        try:
            return await replace(format="png", size=512).read(), None
        except Exception as exc:
            log.warning("quote: avatar fetch failed, renderer will draw initial disc: %s", exc)
            return None, None
    url = getattr(asset, "url", None)
    if url:
        return None, str(url)
    if isinstance(asset, str) and asset:
        return None, asset
    return None, None


class FunMemberSelectView(discord.ui.View):
    def __init__(self, action: str, cog: commands.Cog, ctx: commands.Context, reason: str = None, loc: str = "tr"):
        super().__init__(timeout=60)
        self.action = action
        self.cog = cog
        self.ctx = ctx
        self.reason = reason
        self.loc = loc
        self.message = None
        for child in self.children:
            if isinstance(child, discord.ui.UserSelect):
                child.placeholder = _t("fun.select.placeholder", loc)

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass

    @discord.ui.select(
        cls=discord.ui.UserSelect,
        min_values=1,
        max_values=1,
    )
    async def select_user(self, interaction: discord.Interaction, select: discord.ui.UserSelect):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.ctx.author.id:
            return await interaction.followup.send(_t("fun.select.only_owner", self.loc), ephemeral=True)

        user = select.values[0]
        if not isinstance(user, discord.Member):
            user = self.ctx.guild.get_member(user.id)
            if not user:
                return await interaction.followup.send(_t("fun.select.only_members", self.loc), ephemeral=True)

        await interaction.message.delete()

        if self.action == "slap":
            await self.cog.slap.callback(self.cog, self.ctx, member=user, reason=self.reason)
        else:
            method = getattr(self.cog, self.action, None)
            if method:
                await method.callback(self.cog, self.ctx, member=user)
            else:
                await interaction.channel.send(_t("fun.select.unknown_action", self.loc, action=self.action))


# ── UX-D fun panel: action+member select, 8ball/dice modals ──────────────────

REACTION_ACTIONS = (
    "hug", "pat", "kiss", "cuddle", "bite", "punch", "poke", "lick",
    "boop", "tickle", "wave", "highfive", "slap", "cry", "laugh",
    "blush", "yeet", "dance",
)


class EightBallModal(discord.ui.Modal):
    def __init__(self, cog, ctx: commands.Context, loc: str = "tr") -> None:
        super().__init__(title=_t("fun.modal.8ball_title", loc))
        self.cog = cog
        self.ctx = ctx
        self.loc = loc
        self.question = discord.ui.TextInput(
            label=_t("fun.modal.8ball_question_label", loc),
            required=True,
            max_length=500,
            placeholder=_t("fun.modal.8ball_question_placeholder", loc),
        )
        self.add_item(self.question)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.ctx.author.id:
            return await interaction.followup.send(_t("fun.modal.owner_only", self.loc), ephemeral=True)
        await interaction.followup.send(_t("fun.modal.rolling_8ball", self.loc), ephemeral=True)
        await self.cog._8ball.callback(self.cog, self.ctx, question=self.question.value.strip())


class DiceModal(discord.ui.Modal):
    def __init__(self, cog, ctx: commands.Context, loc: str = "tr") -> None:
        super().__init__(title=_t("fun.modal.dice_title", loc))
        self.cog = cog
        self.ctx = ctx
        self.loc = loc
        self.sides = discord.ui.TextInput(
            label=_t("fun.modal.dice_sides_label", loc),
            required=True,
            default="6",
            max_length=6,
        )
        self.add_item(self.sides)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.ctx.author.id:
            return await interaction.followup.send(_t("fun.modal.owner_only", self.loc), ephemeral=True)
        try:
            sides = int(self.sides.value.strip())
        except ValueError:
            sides = 0
        if sides < 2:
            return await interaction.followup.send(_t("fun.modal.dice_min_sides", self.loc), ephemeral=True)
        await interaction.followup.send(_t("fun.modal.rolling_dice", self.loc), ephemeral=True)
        await self.cog.roll.callback(self.cog, self.ctx, sides=sides)


class FunPanelView(discord.ui.View):
    """Reaction action + member select in one panel; Apply calls the existing command callback."""

    def __init__(self, cog, ctx: commands.Context, loc: str = "tr") -> None:
        super().__init__(timeout=180)
        self.cog = cog
        self.ctx = ctx
        self.loc = loc
        self.owner_id = ctx.author.id
        self.action: str | None = None
        self.member = None
        self.message = None

        self.action_select = discord.ui.Select(
            placeholder=_t("fun.panel.action_placeholder", loc),
            min_values=1, max_values=1,
            options=[
                discord.SelectOption(label=_t(f"fun.action.{a}", loc), value=a) for a in REACTION_ACTIONS
            ],
        )
        self.action_select.callback = self._on_action
        self.add_item(self.action_select)

        self.user_select = discord.ui.UserSelect(
            placeholder=_t("fun.panel.user_placeholder", loc), min_values=1, max_values=1
        )
        self.user_select.callback = self._on_user
        self.add_item(self.user_select)
        # Localize decorator-button labels (custom_id-keyed, order-independent).
        _labels = {
            "fun_apply": "fun.panel.apply_button",
            "fun_8ball": "fun.panel.button8_label",
            "fun_dice": "fun.panel.dice_button",
            "fun_coinflip": "fun.panel.coinflip_button",
        }
        for child in self.children:
            if isinstance(child, discord.ui.Button) and child.custom_id in _labels:
                child.label = _t(_labels[child.custom_id], loc)

    async def on_timeout(self) -> None:
        for child in self.children:
            child.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(_t("fun.panel.only_owner", self.loc), ephemeral=True)
            return False
        return True

    async def _on_action(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        self.action = self.action_select.values[0]
        await interaction.followup.send(_t("fun.panel.action_chosen", self.loc, action=self.action), ephemeral=True)

    async def _on_user(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        user = self.user_select.values[0]
        if not isinstance(user, discord.Member):
            user = interaction.guild.get_member(user.id) if interaction.guild else None
        if user is None:
            return await interaction.followup.send(_t("fun.select.only_members", self.loc), ephemeral=True)
        self.member = user
        await interaction.followup.send(_t("fun.panel.member_chosen", self.loc, name=user.display_name), ephemeral=True)

    @discord.ui.button(label="Apply", emoji="🚀", style=discord.ButtonStyle.success, custom_id="fun_apply")
    async def btn_apply(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if not self.action or self.member is None:
            return await interaction.followup.send(_t("fun.panel.need_action_member", self.loc), ephemeral=True)
        try:
            await interaction.message.delete()
        except discord.HTTPException:
            pass
        if self.action == "slap":
            await self.cog.slap.callback(self.cog, self.ctx, member=self.member, reason=None)
        else:
            method = getattr(self.cog, self.action, None)
            if method is None:
                return await interaction.followup.send(_t("fun.select.unknown_action", self.loc, action=self.action), ephemeral=True)
            await method.callback(self.cog, self.ctx, member=self.member)

    @discord.ui.button(label="8-Ball", emoji="🎱", style=discord.ButtonStyle.primary, custom_id="fun_8ball")
    async def btn_8ball(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(EightBallModal(self.cog, self.ctx, loc=self.loc))

    @discord.ui.button(label="Dice", emoji="🎲", style=discord.ButtonStyle.secondary, custom_id="fun_dice")
    async def btn_dice(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(DiceModal(self.cog, self.ctx, loc=self.loc))

    @discord.ui.button(label="Coin Flip", emoji="🪙", style=discord.ButtonStyle.secondary, custom_id="fun_coinflip")
    async def btn_coinflip(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        await self.cog.coinflip.callback(self.cog, self.ctx)


class Fun(commands.Cog):
    category = "Eğlence ve Araçlar"
    category_emoji = "🎮"
    """
    Fun commands for the bot.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Eğlence ve Araçlar"
        self.category_emoji = "🎮"
        self.bot = bot
        try:

            with open(ANSWERS_FILE, "r", encoding="utf-8") as f:
                self.answers: list[str] = load(f)
        except (FileNotFoundError, OSError) as exc:
            self.answers = ["Yes", "No", "Maybe", "Ask again later"]
            log.warning("answers.json could not be read (%s); using default 8ball answers.", exc)

    async def _loc_ctx(self, ctx: commands.Context) -> str:
        """Resolve the locale for a prefix-command surface."""
        return await _resolve_fun_locale(
            self.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None,
        )

    async def _loc_interaction(self, interaction: discord.Interaction) -> str:
        """Resolve the locale for a slash surface (enables auto-record)."""
        guild = getattr(interaction, "guild", None)
        return await _resolve_fun_locale(
            self.bot,
            user_id=getattr(getattr(interaction, "user", None), "id", None),
            guild_id=getattr(guild, "id", None) if guild is not None else None,
            interaction=interaction,
        )

    # No cog_command_error override: rendering is central
    # (main.on_command_error); a cog handler would duplicate the embed.

    # ──────────────────────────────────────────────────────────────────────
    # GIF Helper
    # ──────────────────────────────────────────────────────────────────────

    async def get_reaction_gif(self, action: str) -> str:
        """Fetches an anime SFW action GIF. Falls back to a static Giphy URL."""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/115.0.0.0 Safari/537.36"
            )
        }
        fallbacks = {
            "kiss":     "https://media.giphy.com/media/Fq1umVPXBYu0o/giphy.gif",
            "cuddle":   "https://media.giphy.com/media/lrr9MREL673Tq/giphy.gif",
            "bite":     "https://media.giphy.com/media/129a5KUtuxQH28/giphy.gif",
            "punch":    "https://media.giphy.com/media/11Heubawyp81hC/giphy.gif",
            "poke":     "https://media.giphy.com/media/yC7rxoBy2QZoc/giphy.gif",
            "lick":     "https://media.giphy.com/media/105t3CVCQkBJ1C/giphy.gif",
            "boop":     "https://media.giphy.com/media/10g47xRjTIGxQ4/giphy.gif",
            "tickle":   "https://media.giphy.com/media/U3BWiPeOAzfXi/giphy.gif",
            "wave":     "https://media.giphy.com/media/V8E0wV5D1fSSY/giphy.gif",
            "highfive": "https://media.giphy.com/media/1108D2tVa1dxUA/giphy.gif",
            "cry":      "https://media.giphy.com/media/8YutMatqkTfSE/giphy.gif",
            "laugh":    "https://media.giphy.com/media/132Z1K2h0G3yN2/giphy.gif",
            "blush":    "https://media.giphy.com/media/wW95fEq09hOI8/giphy.gif",
            "yeet":     "https://media.giphy.com/media/5PhDdJQd2yG1MvHzJ6/giphy.gif",
            "dance":    "https://media.giphy.com/media/143v0Z4767T15u/giphy.gif",
            "slap":     "https://media.giphy.com/media/Zau0yrl17uzdK/giphy.gif",
            "hug":      "https://media.giphy.com/media/du4D0b0HWgxG5lLLuk/giphy.gif",
            "pat":      "https://media.giphy.com/media/N0gIaUggWTCBW/giphy.gif",
        }

        if action in ("lick", "boop"):
            url = f"https://api.otakugifs.xyz/gif?reaction={action}"
        elif action == "hug":
            url = "https://nekos.best/api/v2/hug"
        else:
            url = f"https://nekos.best/api/v2/{action}"

        try:
            async with aiohttp.ClientSession(headers=headers) as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if action in ("lick", "boop"):
                            return data.get("url") or fallbacks.get(action, "")
                        results = data.get("results", [])
                        if results:
                            return results[0].get("url") or fallbacks.get(action, "")
        except Exception:
            pass
        return fallbacks.get(action, "https://media.giphy.com/media/V8E0wV5D1fSSY/giphy.gif")

    # ──────────────────────────────────────────────────────────────────────
    # Text Commands
    # ──────────────────────────────────────────────────────────────────────
    @commands.command(name="8ball")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def _8ball(self, ctx: commands.Context, *, question: str = None) -> None:
        """Ask the magic 8ball a question.\n\n**Usage:** `{prefix}8ball`"""
        loc = await self._loc_ctx(ctx)
        if question is None:
            return await ctx.send(_t("fun.eightball.usage", loc, prefix=ctx.prefix))
        answer = random.choice(self.answers)
        embed = discord.Embed(title=_t("fun.eightball.title", loc), color=discord.Color.blurple())
        embed.add_field(name=_t("fun.eightball.question_label", loc), value=question, inline=False)
        embed.add_field(name=_t("fun.eightball.answer_label", loc), value=answer, inline=False)
        embed.set_footer(text=_t("fun.eightball.footer_asked_by", loc, name=ctx.author.display_name))
        await ctx.send(embed=embed)
    @commands.command()
    @kumiho_check("owner")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def say(self, ctx: commands.Context, target: str = None, *, message: str = None) -> None:
        """Make the bot say something.\n\n**Usage:** `{prefix}say <message>` or `{prefix}say @user <message>`"""
        loc = await self._loc_ctx(ctx)
        if target is None:
            return await ctx.send(_t("fun.say.usage", loc, prefix=ctx.prefix))

        user = None
        try:
            user = await commands.MemberConverter().convert(ctx, target)
        except Exception:
            user = None

        owners_env = [o.strip() for o in os.getenv("OWNER_ID", "").split(",") if o.strip()]
        is_bot_owner = str(ctx.author.id) in owners_env or await ctx.bot.is_owner(ctx.author)
        is_admin = bool(ctx.guild and (ctx.author.id == ctx.guild.owner_id or ctx.author.guild_permissions.administrator))
        is_authorized = is_bot_owner or is_admin

        if user is not None and is_authorized and message:
            try:
                await ctx.message.delete()
            except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                pass

            avatar_bytes = None
            try:
                # Discord webhooks require PNG/JPEG/GIF avatars (WebP yields 415)
                avatar_bytes = await user.display_avatar.replace(format="png", size=256).read()
            except Exception as e:
                log.warning("Webhook avatar could not be read: %s", e)
                avatar_bytes = None

            try:
                webhook = await ctx.channel.create_webhook(
                    name=user.display_name,
                    avatar=avatar_bytes,
                    reason=f"Say command by {ctx.author}"
                )
                try:
                    await webhook.send(message)
                finally:
                    await webhook.delete()
            except discord.Forbidden:
                # Without webhook permission, send as the bot directly
                await ctx.send(f"**{user.display_name}**: {message}")
            except Exception as e:
                log.error("Webhook send failed: %s", e)
                await ctx.send(f"**{user.display_name}**: {message}")
        else:
            full_msg = f"{target} {message or ''}".strip()
            try:
                await ctx.message.delete()
            except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                pass
            await ctx.send(full_msg)
    @commands.command()

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def joke(self, ctx: commands.Context) -> None:
        """Get a random joke.\n\n**Usage:** `{prefix}joke`"""
        url = "https://v2.jokeapi.dev/joke/Any?safe-mode"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                resp.raise_for_status()
                data = await resp.json()
                if data.get("type") == "single":
                    await ctx.send(data["joke"])
                else:
                    await ctx.send(f"{data['setup']}\n\n*...{data['delivery']}*")
    @commands.command()

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def mock(self, ctx: commands.Context, *, message: str = None) -> None:
        """Mock a user's message.\n\n**Usage:** `{prefix}mock`"""
        if message is None and not ctx.message.reference:
            loc = await self._loc_ctx(ctx)
            return await ctx.send(_t("fun.mock.usage", loc, prefix=ctx.prefix))
        if ctx.message.reference:
            ref = await ctx.channel.fetch_message(ctx.message.reference.message_id)
            message = ref.content
        mocked = "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(message))
        await ctx.reply(mocked, mention_author=False)

    @commands.hybrid_command(name="quote", description=app_commands.locale_str("cmd.quote.help"))
    @commands.guild_only()
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @kumiho_check("public")
    @app_commands.describe(link=app_commands.locale_str("fun.quote.param_link"))
    async def quote(self, ctx: commands.Context, link: str | None = None) -> None:
        """Quote a replied-to message as an elegant card.

**Usage:** `{prefix}quote` (reply first) or `/quote link:<message link>`
"""
        interaction = getattr(ctx, "interaction", None)
        is_slash = interaction is not None
        if is_slash:
            try:
                await ctx.defer(ephemeral=False)
            except Exception:
                pass
            loc = await self._loc_interaction(interaction)
        else:
            loc = await self._loc_ctx(ctx)

        async def _error(key: str):
            text = _t(key, loc)
            if is_slash:
                try:
                    return await ctx.send(text, ephemeral=True)
                except TypeError:
                    pass
            return await ctx.send(text)

        target = None
        if link:
            parsed = parse_message_link(link)
            if parsed is None:
                return await _error("fun.quote.invalid_link")
            link_guild_id, channel_id, message_id = parsed
            guild = getattr(ctx, "guild", None) or getattr(interaction, "guild", None)
            if guild is None or str(link_guild_id) != str(getattr(guild, "id", "")):
                return await _error("fun.quote.wrong_guild")
            channel = None
            get_channel = getattr(guild, "get_channel", None)
            if callable(get_channel):
                channel = get_channel(channel_id)
            if channel is None:
                bot_get = getattr(getattr(ctx, "bot", None), "get_channel", None) or getattr(
                    getattr(self, "bot", None), "get_channel", None
                )
                if callable(bot_get):
                    channel = bot_get(channel_id)
            if channel is None or not hasattr(channel, "fetch_message"):
                return await _error("fun.quote.invalid_link")
            try:
                target = await channel.fetch_message(message_id)
            except Exception:
                return await _error("fun.quote.invalid_link")
        elif is_slash:
            return await _error("fun.quote.link_required")
        else:
            ref = getattr(getattr(ctx, "message", None), "reference", None)
            if ref is None or getattr(ref, "message_id", None) is None:
                return await _error("fun.quote.no_reply")
            resolved = getattr(ref, "resolved", None)
            if resolved is not None and hasattr(resolved, "content") and hasattr(resolved, "author"):
                target = resolved
            else:
                try:
                    target = await ctx.channel.fetch_message(ref.message_id)
                except Exception:
                    return await _error("fun.quote.not_found")

        if target is None:
            return await _error("fun.quote.not_found")
        if is_system_message(target):
            return await _error("fun.quote.system")
        content = str(getattr(target, "content", "") or "").strip()
        if not content:
            return await _error("fun.quote.empty")

        author = getattr(target, "author", None)
        avatar_bytes, avatar_url = await fetch_quote_avatar(author)
        try:
            png = await asyncio.to_thread(
                render_quote_card,
                quote_text=content,
                display_name=getattr(author, "display_name", "") or getattr(author, "name", "") or "",
                username=getattr(author, "name", "") or "",
                avatar_bytes=avatar_bytes,
                avatar_url=avatar_url,
            )
        except Exception:
            log.exception("quote: card render failed")
            return await _error("fun.quote.failed")

        filename = f"quote-{getattr(target, 'id', '') or 'card'}.png"
        file = discord.File(io.BytesIO(png), filename=filename)
        if is_slash:
            return await ctx.send(file=file)
        return await ctx.send(file=file, reference=target, mention_author=False)

    @commands.command()

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def love(
        self,
        ctx: commands.Context,
        user: discord.Member = None,
        user2: discord.Member = None,
    ) -> None:
        """
        Measures the love between two users.
        Usage: `{prefix}love <user> [user2]`
        """
        loc = await self._loc_ctx(ctx)
        if user is None:
            return await ctx.send(_t("fun.love.usage", loc, prefix=ctx.prefix))
        if user2 is None:
            user2 = ctx.author

        lovers: dict[int, int | tuple] = {
            1323079941964959825: (797045576218837022, 1510308477472346262),
            764446193358077972: 832680878035304508,
            456823546228768769: 771826919334477866,
            1005651182301229196: 1326646655801622661,
        }

        is_lover_match = False
        if user.id != user2.id:
            for key, value in lovers.items():
                if isinstance(value, tuple):
                    if (
                        (user.id == key and user2.id in value)
                        or (user2.id == key and user.id in value)
                        or (user.id in value and user2.id in value)
                    ):
                        is_lover_match = True
                        break
                else:
                    if (user.id == key and user2.id == value) or (
                        user.id == value and user2.id == key
                    ):
                        is_lover_match = True
                        break

        if user.id == user2.id or is_lover_match:
            pct = 100
        else:
            pct = random.randint(0, 100)

        if pct >= 90:
            color, verdict_key = discord.Color.dark_red(), "fun.love.verdict_perfect"
        elif pct >= 60:
            color, verdict_key = discord.Color.red(), "fun.love.verdict_inlove"
        elif pct >= 30:
            color, verdict_key = discord.Color.orange(), "fun.love.verdict_spark"
        else:
            color, verdict_key = discord.Color.dark_gray(), "fun.love.verdict_no"

        embed = discord.Embed(
            title=_t("fun.love.title", loc),
            description=_t("fun.love.description", loc, user=user.mention, user2=user2.mention),
            color=color,
        )
        embed.add_field(name=_t("fun.love.percentage_label", loc), value=f"**{pct}%** ❤️", inline=False)
        embed.add_field(name=_t("fun.love.verdict_label", loc), value=_t(verdict_key, loc), inline=False)
        await ctx.send(embed=embed)

        if user.id == user2.id:
            await ctx.send(_t("fun.love.self_note", loc))
        elif pct == 100:
            await ctx.send(_t("fun.love.marry_note", loc))

    # ── Rage Points ────────────────────────────────────────────────────────

    @commands.group(name="rage", aliases=["ragebait", "rb"], invoke_without_command=True)
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def rage_group(
        self, ctx: commands.Context, member: discord.Member = None, *, amount: int = 5
    ) -> None:
        """
        Gives ragebait points to a user.
        Usage: `{prefix}rage @user [amount]`
        """
        loc = await self._loc_ctx(ctx)
        if member is None:
            return await ctx.send(_t("fun.rage.usage_group", loc, prefix=ctx.prefix))

        await self._add_rage_points(ctx, member, amount)

    async def _add_rage_points(self, ctx: commands.Context, member: discord.Member, amount: int) -> None:
        """Add ragebait points to a member (shared by the rage group body and rage add)."""
        g_id, u_id = str(ctx.guild.id), str(member.id)
        row = await self.bot.db.fetchone("SELECT points FROM ragepoints WHERE guild_id=? AND user_id=?", g_id, u_id)
        current = row["points"] if row else 0
        new_total = current + amount

        await self.bot.db.execute(
            "INSERT OR REPLACE INTO ragepoints (guild_id, user_id, points) VALUES (?, ?, ?)",
            g_id, u_id, new_total
        )

        loc = await self._loc_ctx(ctx)
        await ctx.send(
            _t("fun.rage.added", loc, amount=amount, member=member.mention, total=new_total)
        )

    @rage_group.command(name="add", aliases=["ver"])
    async def rage_add(
        self, ctx: commands.Context, member: discord.Member = None, *, amount: int = 5
    ) -> None:
        """Adds ragebait points to a user. Usage: `{prefix}rage add @user [amount]`"""
        loc = await self._loc_ctx(ctx)
        if member is None:
            return await ctx.send(_t("fun.rage.usage_add", loc, prefix=ctx.prefix))
        await self._add_rage_points(ctx, member, amount)

    @rage_group.command(name="list")
    async def rage_list(self, ctx: commands.Context) -> None:
        """List the configured items.\n\n**Usage:** `{prefix}list`"""
        g_id = str(ctx.guild.id)
        rows = await self.bot.db.fetchall("SELECT user_id, points FROM ragepoints WHERE guild_id=? ORDER BY points DESC LIMIT 10", g_id)

        loc = await self._loc_ctx(ctx)
        if not rows:
            return await ctx.send(_t("fun.rage.empty", loc))

        embed = discord.Embed(
            title=_t("fun.rage.leaderboard_title", loc, guild=ctx.guild.name), color=discord.Color.red()
        )
        desc = ""
        for idx, row in enumerate(rows, 1):
            uid = str(row["user_id"])
            pts = row["points"]
            m = ctx.guild.get_member(int(uid))
            name = m.mention if m else _t("fun.rage.unknown_member", loc, uid=uid)
            desc += _t("fun.rage.entry", loc, idx=idx, name=name, pts=pts)
        embed.description = desc
        await ctx.send(embed=embed)

    @rage_group.command(name="remove")
    async def rage_remove(
        self, ctx: commands.Context, member: discord.Member = None, amount: int = None
    ) -> None:
        """Removes rage points from a user. Usage: `{prefix}rage remove @user <amount>`"""
        loc = await self._loc_ctx(ctx)
        if member is None or amount is None:
            return await ctx.send(_t("fun.rage.usage_remove", loc, prefix=ctx.prefix))
        g_id, u_id = str(ctx.guild.id), str(member.id)

        row = await self.bot.db.fetchone("SELECT points FROM ragepoints WHERE guild_id=? AND user_id=?", g_id, u_id)
        if not row:
            return await ctx.send(_t("fun.rage.no_points_user", loc, member=member.mention))

        current = row["points"]
        new_total = max(0, current - amount)

        await self.bot.db.execute(
            "UPDATE ragepoints SET points=? WHERE guild_id=? AND user_id=?",
            new_total, g_id, u_id
        )

        await ctx.send(
            _t("fun.rage.removed", loc, amount=amount, member=member.mention, total=new_total)
        )

    @rage_group.command(name="set")
    async def rage_set(
        self, ctx: commands.Context, member: discord.Member = None, amount: int = None
    ) -> None:
        """Sets a user's rage points. Usage: `{prefix}rage set @user <amount>`"""
        loc = await self._loc_ctx(ctx)
        if member is None or amount is None:
            return await ctx.send(_t("fun.rage.usage_set", loc, prefix=ctx.prefix))
        g_id, u_id = str(ctx.guild.id), str(member.id)

        await self.bot.db.execute(
            "INSERT OR REPLACE INTO ragepoints (guild_id, user_id, points) VALUES (?, ?, ?)",
            g_id, u_id, amount
        )
        await ctx.send(_t("fun.rage.set_msg", loc, member=member.mention, amount=amount))

    # ── Fun Meters ─────────────────────────────────────────────────────────
    @commands.command(name="howgay")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def howgay(self, ctx: commands.Context, user: discord.Member = None) -> None:
        """Measure how gay someone is.\n\n**Usage:** `{prefix}howgay`"""
        loc = await self._loc_ctx(ctx)
        user = user or ctx.author
        pct = random.randint(0, 100)
        embed = discord.Embed(
            title=_t("fun.howgay.title", loc),
            description=_t("fun.howgay.description", loc, user=user.mention),
            color=discord.Color.from_rgb(
                random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)
            ),
        )
        verdict = _t(
            "fun.howgay.verdict_queen" if pct >= 90
            else "fun.howgay.verdict_pretty" if pct >= 60
            else "fun.howgay.verdict_fruity" if pct >= 30
            else "fun.howgay.verdict_straight",
            loc,
        )
        embed.add_field(name=_t("fun.howgay.percentage_label", loc), value=f"**{pct}%**", inline=False)
        embed.add_field(name=_t("fun.meter.verdict_label", loc), value=verdict, inline=False)
        embed.set_footer(text=_t("fun.meter.measured_by", loc, name=ctx.author.display_name))
        await ctx.send(embed=embed)
    @commands.command(name="howaustic", aliases=["howautistic"])

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def howaustic(self, ctx: commands.Context, user: discord.Member = None) -> None:
        """Measure how autistic someone is.\n\n**Usage:** `{prefix}howaustic`"""
        loc = await self._loc_ctx(ctx)
        user = user or ctx.author
        pct = random.randint(0, 100)
        embed = discord.Embed(
            title=_t("fun.howaustic.title", loc),
            description=_t("fun.howaustic.description", loc, user=user.mention),
            color=discord.Color.from_rgb(
                random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)
            ),
        )
        verdict = _t(
            "fun.howaustic.verdict_max" if pct >= 90
            else "fun.howaustic.verdict_hyper" if pct >= 60
            else "fun.howaustic.verdict_acoustic" if pct >= 30
            else "fun.howaustic.verdict_neuro",
            loc,
        )
        embed.add_field(name=_t("fun.howaustic.percentage_label", loc), value=f"**{pct}%**", inline=False)
        embed.add_field(name=_t("fun.meter.verdict_label", loc), value=verdict, inline=False)
        embed.set_footer(text=_t("fun.meter.measured_by", loc, name=ctx.author.display_name))
        await ctx.send(embed=embed)
    @commands.command(name="iq")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def iq(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Measure someone's IQ.\n\n**Usage:** `{prefix}iq`"""
        loc = await self._loc_ctx(ctx)
        member = member or ctx.author
        random.seed(member.id + int(time.time() // 86400))
        iq_val = random.randint(50, 150)
        random.seed()
        verdict = _t(
            "fun.iq.verdict_low" if iq_val < 80
            else "fun.iq.verdict_below" if iq_val < 100
            else "fun.iq.verdict_avg" if iq_val < 120
            else "fun.iq.verdict_smart" if iq_val < 135
            else "fun.iq.verdict_genius",
            loc,
        )
        embed = discord.Embed(
            title=_t("fun.iq.title", loc),
            description=_t(
                "fun.iq.description", loc,
                name=member.display_name, iq=iq_val, verdict=verdict,
            ),
            color=discord.Color.from_rgb(150, 0, 255),
        )
        await ctx.send(embed=embed)

    # ── Games ──────────────────────────────────────────────────────────────
    @commands.command(name="meme")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def meme(self, ctx: commands.Context) -> None:
        """Get a random meme from Reddit.\n\n**Usage:** `{prefix}meme`"""
        loc = await self._loc_ctx(ctx)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get("https://meme-api.com/gimme", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status != 200:
                        return await ctx.send(_t("fun.meme.fetch_failed", loc))
                    data = await resp.json()
            embed = discord.Embed(
                title=data.get("title", _t("fun.meme.default_title", loc)),
                url=data.get("postLink"),
                color=discord.Color.from_rgb(
                    random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)
                ),
            )
            embed.set_image(url=data.get("url"))
            embed.set_footer(text=f"👍 {data.get('ups', 0)} | r/{data.get('subreddit')}")
            await ctx.send(embed=embed)
        except Exception:
            log.exception("Meme fetch failed")
            await ctx.send(_t("fun.meme.fetch_failed", loc))
    @commands.command(name="cat", aliases=["meow"])

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def cat(self, ctx: commands.Context) -> None:
        """Get a random cat picture.\n\n**Usage:** `{prefix}cat`"""
        loc = await self._loc_ctx(ctx)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://api.thecatapi.com/v1/images/search",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status != 200:
                        return await ctx.send(_t("fun.cat.fetch_failed", loc))
                    data = await resp.json()
            embed = discord.Embed(
                title=_t("fun.cat.title", loc),
                color=discord.Color.from_rgb(
                    random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)
                ),
            )
            embed.set_image(url=data[0]["url"])
            embed.set_footer(text=_t("fun.cat.powered_by", loc))
            await ctx.send(embed=embed)
        except Exception:
            log.exception("Cat fetch failed")
            await ctx.send(_t("fun.cat.fetch_failed", loc))
    @commands.command(name="dog", aliases=["woof"])

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def dog(self, ctx: commands.Context) -> None:
        """Get a random dog picture.\n\n**Usage:** `{prefix}dog`"""
        loc = await self._loc_ctx(ctx)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://dog.ceo/api/breeds/image/random",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status != 200:
                        return await ctx.send(_t("fun.dog.fetch_failed", loc))
                    data = await resp.json()
            embed = discord.Embed(
                title=_t("fun.dog.title", loc),
                color=discord.Color.from_rgb(
                    random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)
                ),
            )
            embed.set_image(url=data["message"])
            embed.set_footer(text=_t("fun.dog.powered_by", loc))
            await ctx.send(embed=embed)
        except Exception:
            log.exception("Dog fetch failed")
            await ctx.send(_t("fun.dog.fetch_failed", loc))
    @commands.command(name="coinflip", aliases=["cf"])

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def coinflip(self, ctx: commands.Context) -> None:
        """Flip a coin.\n\n**Usage:** `{prefix}coinflip`"""
        loc = await self._loc_ctx(ctx)
        result = _t(random.choice(["fun.coinflip.heads", "fun.coinflip.tails"]), loc)
        embed = discord.Embed(
            title=_t("fun.coinflip.title", loc),
            description=_t("fun.coinflip.description", loc, result=result),
            color=discord.Color.gold(),
        )
        embed.set_footer(text=_t("fun.coinflip.footer_flipped_by", loc, name=ctx.author.display_name))
        await ctx.send(embed=embed)
    @commands.command(name="roll", aliases=["dice"])

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def roll(self, ctx: commands.Context, sides: int = 6) -> None:
        """Roll a dice.\n\n**Usage:** `{prefix}roll`"""
        loc = await self._loc_ctx(ctx)
        if sides < 2:
            return await ctx.send(_t("fun.roll.min_sides", loc))
        result = random.randint(1, sides)
        embed = discord.Embed(
            title=_t("fun.roll.title", loc),
            description=_t("fun.roll.description", loc, sides=sides, result=result),
            color=discord.Color.from_rgb(0, 200, 255),
        )
        embed.set_footer(text=_t("fun.roll.footer_rolled_by", loc, name=ctx.author.display_name))
        await ctx.send(embed=embed)
    @commands.command(name="rps")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def rps(self, ctx: commands.Context, choice: str = None) -> None:
        """Play Rock Paper Scissors.\n\n**Usage:** `{prefix}rps`"""
        loc = await self._loc_ctx(ctx)
        if not choice:
            return await ctx.send(_t("fun.rps.usage", loc, prefix=ctx.prefix))
        options = ["rock", "paper", "scissors"]
        user_choice = choice.strip().lower()
        if user_choice not in options:
            return await ctx.send(_t("fun.rps.invalid_choice", loc))
        bot_choice = random.choice(options)
        emoji_map = {"rock": _t("fun.rps.rock", loc), "paper": _t("fun.rps.paper", loc), "scissors": _t("fun.rps.scissors", loc)}
        if user_choice == bot_choice:
            result_key, color = "fun.rps.tie", discord.Color.orange()
        elif (user_choice == "rock" and bot_choice == "scissors") or \
             (user_choice == "paper" and bot_choice == "rock") or \
             (user_choice == "scissors" and bot_choice == "paper"):
            result_key, color = "fun.rps.win", discord.Color.green()
        else:
            result_key, color = "fun.rps.lose", discord.Color.red()
        embed = discord.Embed(
            title=_t("fun.rps.title", loc),
            description=_t(
                "fun.rps.description", loc,
                result=_t(result_key, loc),
                user=emoji_map[user_choice], bot=emoji_map[bot_choice],
            ),
            color=color,
        )
        embed.set_footer(text=_t("fun.rps.footer_played_with", loc, name=ctx.author.display_name))
        await ctx.send(embed=embed)
    @commands.command(name="choose", aliases=["choice"])

    @kumiho_check("public")
    @commands.cooldown(1, 3.0, commands.BucketType.user)
    async def choose(self, ctx: commands.Context, *, choices: str = None) -> None:
        """Let the bot choose between options.\n\n**Usage:** `{prefix}choose`"""
        loc = await self._loc_ctx(ctx)
        if not choices:
            return await ctx.send(_t("fun.choose.usage", loc, prefix=ctx.prefix))
        options = [c.strip() for c in choices.split(",") if c.strip()]
        if len(options) < 2:
            return await ctx.send(_t("fun.choose.too_few", loc))
        await ctx.send(_t("fun.choose.chosen", loc, choice=random.choice(options)))
    @commands.command(name="fact")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def fact(self, ctx: commands.Context) -> None:
        """Get a random interesting fact.\n\n**Usage:** `{prefix}fact`"""
        loc = await self._loc_ctx(ctx)
        fallbacks = [
            _t("fun.fact.fallback_1", loc),
            _t("fun.fact.fallback_2", loc),
            _t("fun.fact.fallback_3", loc),
            _t("fun.fact.fallback_4", loc),
            _t("fun.fact.fallback_5", loc),
        ]
        fact_text = None
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        fact_text = data.get("text")
        except Exception:
            pass
        if not fact_text:
            fact_text = random.choice(fallbacks)
        embed = discord.Embed(
            title=_t("fun.fact.title", loc), description=fact_text,
            color=discord.Color.from_rgb(0, 200, 255),
        )
        await ctx.send(embed=embed)
    @commands.command(name="trivia")

    @kumiho_check("public")
    @commands.cooldown(1, 10.0, commands.BucketType.user)
    async def trivia(self, ctx: commands.Context) -> None:
        """Play a trivia question.\n\n**Usage:** `{prefix}trivia`"""
        loc = await self._loc_ctx(ctx)
        fallback_questions = [
            {"question": _t("fun.trivia.fallback_q1", loc), "correct_answer": _t("fun.trivia.fallback_q1_correct", loc),
             "incorrect_answers": [_t("fun.trivia.fallback_q1_wrong1", loc), _t("fun.trivia.fallback_q1_wrong2", loc), _t("fun.trivia.fallback_q1_wrong3", loc)]},
            {"question": _t("fun.trivia.fallback_q2", loc), "correct_answer": _t("fun.trivia.fallback_q2_correct", loc),
             "incorrect_answers": [_t("fun.trivia.fallback_q2_wrong1", loc), _t("fun.trivia.fallback_q2_wrong2", loc), _t("fun.trivia.fallback_q2_wrong3", loc)]},
            {"question": _t("fun.trivia.fallback_q3", loc), "correct_answer": _t("fun.trivia.fallback_q3_correct", loc),
             "incorrect_answers": [_t("fun.trivia.fallback_q3_wrong1", loc), _t("fun.trivia.fallback_q3_wrong2", loc), _t("fun.trivia.fallback_q3_wrong3", loc)]},
        ]

        q_data = None
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://opentdb.com/api.php?amount=1&type=multiple",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status == 200:
                        res = await resp.json()
                        if res.get("response_code") == 0:
                            q_data = res["results"][0]
        except Exception:
            pass

        if not q_data:
            q_data = random.choice(fallback_questions)

        question = html.unescape(q_data["question"])
        correct = html.unescape(q_data["correct_answer"])
        incorrects = [html.unescape(a) for a in q_data["incorrect_answers"]]

        options = incorrects + [correct]
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(correct)]
        letter_map = {i: c for i, c in enumerate("ABCD")}

        desc = f"**{question}**\n\n"
        for idx, opt in enumerate(options):
            desc += f"**{letter_map[idx]}** — {opt}\n"

        embed = discord.Embed(
            title=_t("fun.trivia.title", loc), description=desc, color=discord.Color.blue()
        )
        embed.set_footer(text=_t("fun.trivia.footer_hint", loc))
        msg = await ctx.send(embed=embed)

        def check(m: discord.Message) -> bool:
            return (
                m.author.id == ctx.author.id
                and m.channel.id == ctx.channel.id
                and m.content.upper() in ("A", "B", "C", "D")
            )

        try:
            answer_msg = await self.bot.wait_for("message", check=check, timeout=15.0)
            user_ans = answer_msg.content.upper()

            if user_ans == correct_letter:
                # Award 100 coins via Economy cog (SQL path)
                eco_cog = self.bot.get_cog("Economy")
                if eco_cog:
                    try:
                        await eco_cog.add_wallet(ctx.guild.id, ctx.author.id, 100)
                    except Exception as exc:
                        log.warning("Trivia coin award failed: %s", exc)

                embed.color = discord.Color.green()
                embed.description = _t(
                    "fun.trivia.correct", loc, letter=correct_letter, answer=correct
                )
            else:
                embed.color = discord.Color.red()
                embed.description = _t(
                    "fun.trivia.incorrect", loc, letter=correct_letter, answer=correct
                )

        except asyncio.TimeoutError:
            embed.color = discord.Color.red()
            embed.description = _t(
                "fun.trivia.timeout", loc, letter=correct_letter, answer=correct
            )

        await msg.edit(embed=embed)

    @commands.command(name="funpanel", aliases=["eglencepanel"])
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def funpanel(self, ctx: commands.Context) -> None:
        """Opens the fun panel: action+member select, 8-ball and dice modals (UX-D)."""
        # Prefix-only: no new hybrid node is added because of the 100 global slash limit.
        loc = await self._loc_ctx(ctx)
        view = FunPanelView(self, ctx, loc=loc)
        embed = discord.Embed(
            title=_t("fun.panel.title", loc),
            description=_t("fun.panel.description", loc),
            color=discord.Color.from_rgb(255, 150, 0),
        )
        view.message = await ctx.send(embed=embed, view=view)

    # ── Reaction GIF Commands ─────────────────────────────────────────────

    def _reaction_embed(self, desc: str, color: tuple) -> discord.Embed:
        return discord.Embed(
            description=desc, color=discord.Color.from_rgb(*color)
        )
    @commands.command(name="slap")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def slap(self, ctx: commands.Context, member: discord.Member = None, *, reason: str = None) -> None:
        """Slap someone.\n\n**Usage:** `{prefix}slap`"""
        loc = await self._loc_ctx(ctx)
        if not member:
            embed = discord.Embed(
                title=_t("fun.slap.prompt_title", loc),
                description=_t("fun.slap.prompt_desc", loc),
                color=discord.Color.from_rgb(255, 100, 0)
            )
            view = FunMemberSelectView("slap", self, ctx, reason=reason, loc=loc)
            view.message = await ctx.send(embed=embed, view=view)
            return view.message
        msgs = [
            _t("fun.slap.msg_1", loc, author=ctx.author.display_name, target=member.mention),
            _t("fun.slap.msg_2", loc, author=ctx.author.display_name, target=member.mention),
            _t("fun.slap.msg_3", loc, author=ctx.author.display_name, target=member.mention),
            _t("fun.slap.msg_4", loc, author=ctx.author.display_name, target=member.mention),
            _t("fun.slap.msg_5", loc, author=ctx.author.display_name, target=member.mention),
        ]
        reason_text = _t("fun.reaction.reason_line", loc, reason=reason) if reason else ""
        gif = await self.get_reaction_gif("slap")
        embed = self._reaction_embed(
            f"{random.choice(msgs)}{reason_text}", (255, 100, 0)
        )
        embed.set_image(url=gif)
        await ctx.send(embed=embed)

    async def _send_reaction(self, ctx, action, member, self_key, other_key, color):
        loc = await self._loc_ctx(ctx)
        if not member:
            embed = discord.Embed(
                title=_t("fun.reaction.prompt_title", loc),
                description=_t("fun.reaction.prompt_desc", loc, action=action),
                color=discord.Color.from_rgb(*color)
            )
            view = FunMemberSelectView(action, self, ctx, loc=loc)
            view.message = await ctx.send(embed=embed, view=view)
            return view.message
        gif = await self.get_reaction_gif(action)
        msg_key = self_key if member.id == ctx.author.id else other_key
        msg = _t(msg_key, loc, author=ctx.author.display_name, target=member.mention)
        embed = self._reaction_embed(msg, color)
        embed.set_image(url=gif)
        await ctx.send(embed=embed)
    @commands.command(name="hug")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def hug(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Hug someone.\n\n**Usage:** `{prefix}hug`"""
        await self._send_reaction(ctx, "hug", member,
            "fun.reaction.hug.self",
            "fun.reaction.hug.other",
            (255, 100, 203))
    @commands.command(name="pat")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def pat(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Pat someone.\n\n**Usage:** `{prefix}pat`"""
        await self._send_reaction(ctx, "pat", member,
            "fun.reaction.pat.self",
            "fun.reaction.pat.other",
            (255, 203, 100))
    @commands.command(name="kiss")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def kiss(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Kiss someone.\n\n**Usage:** `{prefix}kiss`"""
        await self._send_reaction(ctx, "kiss", member,
            "fun.reaction.kiss.self",
            "fun.reaction.kiss.other",
            (255, 100, 203))
    @commands.command(name="cuddle")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def cuddle(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Cuddle with someone.\n\n**Usage:** `{prefix}cuddle`"""
        await self._send_reaction(ctx, "cuddle", member,
            "fun.reaction.cuddle.self",
            "fun.reaction.cuddle.other",
            (255, 150, 150))
    @commands.command(name="bite")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def bite(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Bite someone.\n\n**Usage:** `{prefix}bite`"""
        await self._send_reaction(ctx, "bite", member,
            "fun.reaction.bite.self",
            "fun.reaction.bite.other",
            (200, 50, 50))
    @commands.command(name="punch")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def punch(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Punch someone.\n\n**Usage:** `{prefix}punch`"""
        await self._send_reaction(ctx, "punch", member,
            "fun.reaction.punch.self",
            "fun.reaction.punch.other",
            (180, 50, 50))
    @commands.command(name="poke")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def poke(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Poke someone.\n\n**Usage:** `{prefix}poke`"""
        await self._send_reaction(ctx, "poke", member,
            "fun.reaction.poke.self",
            "fun.reaction.poke.other",
            (150, 200, 255))
    @commands.command(name="lick")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def lick(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Lick someone.\n\n**Usage:** `{prefix}lick`"""
        await self._send_reaction(ctx, "lick", member,
            "fun.reaction.lick.self",
            "fun.reaction.lick.other",
            (255, 100, 150))
    @commands.command(name="boop")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def boop(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Boop someone.\n\n**Usage:** `{prefix}boop`"""
        await self._send_reaction(ctx, "boop", member,
            "fun.reaction.boop.self",
            "fun.reaction.boop.other",
            (255, 180, 180))
    @commands.command(name="tickle")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def tickle(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Tickle someone.\n\n**Usage:** `{prefix}tickle`"""
        await self._send_reaction(ctx, "tickle", member,
            "fun.reaction.tickle.self",
            "fun.reaction.tickle.other",
            (255, 220, 100))
    @commands.command(name="wave")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def wave(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Wave at someone.\n\n**Usage:** `{prefix}wave`"""
        await self._send_reaction(ctx, "wave", member,
            "fun.reaction.wave.self",
            "fun.reaction.wave.other",
            (100, 255, 150))
    @commands.command(name="highfive")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def highfive(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """High-five someone.\n\n**Usage:** `{prefix}highfive`"""
        await self._send_reaction(ctx, "highfive", member,
            "fun.reaction.highfive.self",
            "fun.reaction.highfive.other",
            (255, 200, 100))
    @commands.command(name="cry")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def cry(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Cry.\n\n**Usage:** `{prefix}cry`"""
        loc = await self._loc_ctx(ctx)
        gif = await self.get_reaction_gif("cry")
        if not member or member.id == ctx.author.id:
            desc = _t("fun.reaction.cry.self", loc, author=ctx.author.display_name, target="")
        else:
            desc = _t("fun.reaction.cry.other", loc, author=ctx.author.display_name, target=member.mention)
        embed = self._reaction_embed(desc, (100, 180, 255))
        embed.set_image(url=gif)
        await ctx.send(embed=embed)
    @commands.command(name="laugh")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def laugh(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Laugh.\n\n**Usage:** `{prefix}laugh`"""
        loc = await self._loc_ctx(ctx)
        gif = await self.get_reaction_gif("laugh")
        if not member or member.id == ctx.author.id:
            desc = _t("fun.reaction.laugh.self", loc, author=ctx.author.display_name, target="")
        else:
            desc = _t("fun.reaction.laugh.other", loc, author=ctx.author.display_name, target=member.mention)
        embed = self._reaction_embed(desc, (255, 230, 100))
        embed.set_image(url=gif)
        await ctx.send(embed=embed)
    @commands.command(name="blush")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def blush(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Blush.\n\n**Usage:** `{prefix}blush`"""
        loc = await self._loc_ctx(ctx)
        gif = await self.get_reaction_gif("blush")
        if not member or member.id == ctx.author.id:
            desc = _t("fun.reaction.blush.self", loc, author=ctx.author.display_name, target="")
        else:
            desc = _t("fun.reaction.blush.other", loc, author=ctx.author.display_name, target=member.mention)
        embed = self._reaction_embed(desc, (255, 100, 150))
        embed.set_image(url=gif)
        await ctx.send(embed=embed)
    @commands.command(name="yeet")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def yeet(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Yeet someone.\n\n**Usage:** `{prefix}yeet`"""
        loc = await self._loc_ctx(ctx)
        if not member:
            return await ctx.send(_t("fun.reaction.yeet.usage", loc, prefix=ctx.prefix))
        gif = await self.get_reaction_gif("yeet")
        if member.id == ctx.author.id:
            desc = _t("fun.reaction.yeet.self", loc, author=ctx.author.display_name, target=member.mention)
        else:
            desc = _t("fun.reaction.yeet.other", loc, author=ctx.author.display_name, target=member.mention)
        embed = self._reaction_embed(desc, (255, 80, 80))
        embed.set_image(url=gif)
        await ctx.send(embed=embed)
    @commands.command(name="dance")

    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def dance(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Dance.\n\n**Usage:** `{prefix}dance`"""
        loc = await self._loc_ctx(ctx)
        gif = await self.get_reaction_gif("dance")
        if not member or member.id == ctx.author.id:
            desc = _t("fun.reaction.dance.self", loc, author=ctx.author.display_name, target="")
        else:
            desc = _t("fun.reaction.dance.other", loc, author=ctx.author.display_name, target=member.mention)
        embed = self._reaction_embed(desc, (200, 100, 255))
        embed.set_image(url=gif)
        await ctx.send(embed=embed)


    # ──────────────────────────────────────────────────────────────────────
    # Slash commands — prefix commands are kept for backwards compatibility.
    # Grouped under /etkilesim, /olcu, /rastgele and /rage to save global slots (43 -> 19).
    etkilesim_slash = app_commands.Group(name="etkilesim", description="fun.slashdesc.group_etkilesim")
    olcu_slash = app_commands.Group(name="olcu", description="fun.slashdesc.group_olcu")
    rastgele_slash = app_commands.Group(name="rastgele", description="fun.slashdesc.group_rastgele")
    # ──────────────────────────────────────────────────────────────────────

    async def _slash_usage(self, interaction: discord.Interaction, usage: str, title_key: str = "fun.slash.missing_param_title") -> None:
        loc = await self._loc_interaction(interaction)
        embed = build_fun_embed(_t(title_key, loc), _t("fun.slash.usage_line", loc, usage=usage), discord.Color.orange(), interaction.user, loc=loc)
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def _slash_reaction(
        self,
        interaction: discord.Interaction,
        action: str,
        member: discord.Member | None,
        color: tuple[int, int, int],
        self_key: str,
        other_key: str,
    ) -> None:
        loc = await self._loc_interaction(interaction)
        if member is None:
            await self._slash_usage(interaction, _t("fun.slash.usage_reaction", loc, action=action), title_key="fun.reaction.prompt_title")
            return
        gif = await self.get_reaction_gif(action)
        desc_key = self_key if member.id == interaction.user.id else other_key
        desc = _t(desc_key, loc, author=interaction.user.display_name, target=member.mention)
        embed = build_fun_embed(
            None, desc, discord.Color.from_rgb(*color), interaction.user, image_url=gif, loc=loc
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="8ball", description="fun.slashdesc.eightball")
    @app_commands.describe(soru="fun.slashdesc.param_eightball_soru")
    @kumiho_app_check("public")
    async def slash_8ball(self, interaction: discord.Interaction, soru: str) -> None:
        """Magic 8-ball slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        answer = random.choice(self.answers)
        embed = build_fun_embed(
            _t("fun.eightball.title", loc),
            _t("fun.eightball.description", loc, question=soru, answer=answer),
            discord.Color.blurple(),
            interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="say", description="fun.slashdesc.say")
    @app_commands.describe(mesaj="fun.slashdesc.param_say_mesaj", hedef="fun.slashdesc.param_say_hedef")
    @kumiho_app_check("owner")
    async def slash_say(
        self,
        interaction: discord.Interaction,
        mesaj: str,
        hedef: discord.Member | None = None,
    ) -> None:
        """Authorized say slash command."""
        await interaction.response.defer(ephemeral=True)
        loc = await self._loc_interaction(interaction)
        channel = interaction.channel
        if channel is None:
            embed = build_fun_embed(
                _t("fun.say.channel_required_title", loc),
                _t("fun.say.channel_required_body", loc),
                discord.Color.red(),
                interaction.user,
            loc=loc)
            return await interaction.followup.send(embed=embed, ephemeral=True)

        if hedef is not None:
            avatar_bytes = None
            try:
                avatar_bytes = await hedef.display_avatar.replace(format="png", size=256).read()
            except Exception as e:
                log.warning("Slash say: avatar could not be read: %s", e)
            try:
                webhook = await channel.create_webhook(
                    name=hedef.display_name,
                    avatar=avatar_bytes,
                    reason=f"/say by {interaction.user}",
                )
                try:
                    await webhook.send(mesaj)
                finally:
                    await webhook.delete()
            except discord.Forbidden:
                await channel.send(f"**{hedef.display_name}**: {mesaj}")
            except Exception as e:
                log.error("Slash say webhook failed: %s", e)
                await channel.send(f"**{hedef.display_name}**: {mesaj}")
        else:
            await channel.send(mesaj)

        embed = build_fun_embed(
            _t("fun.say.sent_title", loc),
            _t("fun.say.sent_body", loc, channel=getattr(channel, "name", None) or _t("fun.say.default_channel", loc)),
            discord.Color.green(),
            interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed, ephemeral=True)

    @rastgele_slash.command(name="joke", description="fun.slashdesc.joke")
    @kumiho_app_check("public")
    async def slash_joke(self, interaction: discord.Interaction) -> None:
        """Random joke slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        url = "https://v2.jokeapi.dev/joke/Any?safe-mode"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    resp.raise_for_status()
                    data = await resp.json()
            if data.get("type") == "single":
                text = data["joke"]
            else:
                text = f"{data['setup']}\n\n*...{data['delivery']}*"
        except Exception:
            log.exception("Slash joke fetch failed")
            return await interaction.followup.send(
                _t("fun.joke.fetch_failed", loc), ephemeral=True
            )
        embed = build_fun_embed(_t("fun.joke.title", loc), text, discord.Color.gold(), interaction.user, loc=loc)
        await interaction.followup.send(embed=embed)

    @rastgele_slash.command(name="mock", description="fun.slashdesc.mock")
    @app_commands.describe(mesaj="fun.slashdesc.param_mock_mesaj")
    @kumiho_app_check("public")
    async def slash_mock(self, interaction: discord.Interaction, mesaj: str) -> None:
        """Mock-text slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        mocked = "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(mesaj))
        embed = build_fun_embed(_t("fun.mock.title", loc), mocked, discord.Color.dark_teal(), interaction.user, loc=loc)
        await interaction.followup.send(embed=embed)

    @olcu_slash.command(name="love", description="fun.slashdesc.love")
    @app_commands.describe(uye="fun.slashdesc.param_love_uye", uye2="fun.slashdesc.param_love_uye2")
    @kumiho_app_check("public")
    async def slash_love(
        self,
        interaction: discord.Interaction,
        uye: discord.Member,
        uye2: discord.Member | None = None,
    ) -> None:
        """Love meter slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        user2 = uye2 or interaction.user
        lovers: dict[int, int | tuple] = {
            1323079941964959825: (797045576218837022, 1510308477472346262),
            764446193358077972: 832680878035304508,
            456823546228768769: 771826919334477866,
            1005651182301229196: 1326646655801622661,
        }

        is_lover_match = False
        if uye.id != user2.id:
            for key, value in lovers.items():
                if isinstance(value, tuple):
                    if (
                        (uye.id == key and user2.id in value)
                        or (user2.id == key and uye.id in value)
                        or (uye.id in value and user2.id in value)
                    ):
                        is_lover_match = True
                        break
                else:
                    if (uye.id == key and user2.id == value) or (
                        uye.id == value and user2.id == key
                    ):
                        is_lover_match = True
                        break

        pct = 100 if (uye.id == user2.id or is_lover_match) else random.randint(0, 100)
        if pct >= 90:
            color, verdict_key = discord.Color.dark_red(), "fun.love.verdict_perfect"
        elif pct >= 60:
            color, verdict_key = discord.Color.red(), "fun.love.verdict_inlove"
        elif pct >= 30:
            color, verdict_key = discord.Color.orange(), "fun.love.verdict_spark"
        else:
            color, verdict_key = discord.Color.dark_gray(), "fun.love.verdict_no"

        builder = (
            EmbedBuilder(
                title=_t("fun.love.title", loc),
                description=_t("fun.love.description", loc, user=uye.mention, user2=user2.mention),
                color=color,
            )
            .add_field(name=_t("fun.love.percentage_label", loc), value=f"**{pct}%**", inline=True)
            .add_field(name=_t("fun.love.verdict_label", loc), value=_t(verdict_key, loc), inline=True)
        )
        if uye.id == user2.id:
            builder.add_field(name=_t("fun.love.note_label", loc), value=_t("fun.love.self_note", loc), inline=False)
        elif pct == 100:
            builder.add_field(name=_t("fun.love.note_label", loc), value=_t("fun.love.marry_note", loc), inline=False)
        embed = builder.set_footer(f"{_t('fun.footer', loc)} • {interaction.user.display_name}").set_timestamp().build()
        await interaction.followup.send(embed=embed)

    rage_slash = app_commands.Group(name="rage", description="fun.slashdesc.group_rage")

    @rage_slash.command(name="add", description="fun.slashdesc.rageadd")
    @app_commands.describe(uye="fun.slashdesc.param_rageadd_uye", miktar="fun.slashdesc.param_rageadd_miktar")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_rage_ver(
        self,
        interaction: discord.Interaction,
        uye: discord.Member,
        miktar: app_commands.Range[int, 1, 100000] = 5,
    ) -> None:
        """Rage points add slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        g_id, u_id = str(interaction.guild.id), str(uye.id)
        row = await self.bot.db.fetchone(
            "SELECT points FROM ragepoints WHERE guild_id=? AND user_id=?", g_id, u_id
        )
        current = row["points"] if row else 0
        new_total = current + miktar
        await self.bot.db.execute(
            "INSERT OR REPLACE INTO ragepoints (guild_id, user_id, points) VALUES (?, ?, ?)",
            g_id, u_id, new_total,
        )
        embed = build_fun_embed(
            _t("fun.rage.added_title", loc),
            _t("fun.rage.added_short", loc, member=uye.mention, amount=miktar),
            discord.Color.red(),
            interaction.user,
        loc=loc)
        embed.add_field(name=_t("fun.rage.total_label", loc), value=f"`{new_total} pts`", inline=True)
        await interaction.followup.send(embed=embed)

    @rage_slash.command(name="list", description="fun.slashdesc.rageboard")
    @kumiho_app_check("public")
    @app_commands.guild_only()
    async def slash_rage_list(self, interaction: discord.Interaction) -> None:
        """Rage leaderboard slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        g_id = str(interaction.guild.id)
        rows = await self.bot.db.fetchall(
            "SELECT user_id, points FROM ragepoints WHERE guild_id=? ORDER BY points DESC LIMIT 10",
            g_id,
        )
        if not rows:
            return await interaction.followup.send(
                embed=build_fun_embed(
                    _t("fun.rage.leaderboard_title_slash", loc),
                    _t("fun.rage.empty_slash", loc),
                    discord.Color.red(),
                    interaction.user,
                loc=loc)
            )
        desc = ""
        for idx, row in enumerate(rows, 1):
            uid = str(row["user_id"])
            pts = row["points"]
            m = interaction.guild.get_member(int(uid))
            name = m.mention if m else _t("fun.rage.unknown_member", loc, uid=uid)
            desc += _t("fun.rage.entry", loc, idx=idx, name=name, pts=pts)
        embed = build_fun_embed(
            _t("fun.rage.leaderboard_guild_title", loc, guild=interaction.guild.name), desc, discord.Color.red(), interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @rage_slash.command(name="remove", description="fun.slashdesc.rageremove")
    @app_commands.describe(uye="fun.slashdesc.param_rageremove_uye", miktar="fun.slashdesc.param_rageremove_miktar")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_rage_remove(
        self,
        interaction: discord.Interaction,
        uye: discord.Member,
        miktar: app_commands.Range[int, 1, 100000],
    ) -> None:
        """Rage points remove slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        g_id, u_id = str(interaction.guild.id), str(uye.id)
        row = await self.bot.db.fetchone(
            "SELECT points FROM ragepoints WHERE guild_id=? AND user_id=?", g_id, u_id
        )
        if not row:
            return await interaction.followup.send(
                embed=build_fun_embed(
                    _t("fun.rage.no_record_title", loc),
                    _t("fun.rage.no_points_user", loc, member=uye.mention),
                    discord.Color.orange(),
                    interaction.user,
                loc=loc),
                ephemeral=True,
            )
        new_total = max(0, row["points"] - miktar)
        await self.bot.db.execute(
            "UPDATE ragepoints SET points=? WHERE guild_id=? AND user_id=?",
            new_total, g_id, u_id,
        )
        embed = build_fun_embed(
            _t("fun.rage.removed_title", loc),
            _t("fun.rage.removed_short", loc, member=uye.mention, amount=miktar),
            discord.Color.orange(),
            interaction.user,
        loc=loc)
        embed.add_field(name=_t("fun.rage.total_label", loc), value=f"`{new_total} pts`", inline=True)
        await interaction.followup.send(embed=embed)

    @rage_slash.command(name="set", description="fun.slashdesc.rageset")
    @app_commands.describe(uye="fun.slashdesc.param_rageset_uye", miktar="fun.slashdesc.param_rageset_miktar")
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_rage_set(
        self,
        interaction: discord.Interaction,
        uye: discord.Member,
        miktar: app_commands.Range[int, 0, 100000],
    ) -> None:
        """Rage points set slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        g_id, u_id = str(interaction.guild.id), str(uye.id)
        await self.bot.db.execute(
            "INSERT OR REPLACE INTO ragepoints (guild_id, user_id, points) VALUES (?, ?, ?)",
            g_id, u_id, miktar,
        )
        embed = build_fun_embed(
            _t("fun.rage.set_title", loc),
            _t("fun.rage.set_msg", loc, member=uye.mention, amount=miktar),
            discord.Color.blurple(),
            interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @olcu_slash.command(name="howgay", description="fun.slashdesc.howgay")
    @app_commands.describe(uye="fun.slashdesc.param_member_optional")
    @kumiho_app_check("public")
    async def slash_howgay(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Gay meter slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        user = uye or interaction.user
        pct = random.randint(0, 100)
        verdict = _t(
            "fun.howgay.verdict_queen" if pct >= 90
            else "fun.howgay.verdict_pretty" if pct >= 60
            else "fun.howgay.verdict_fruity" if pct >= 30
            else "fun.howgay.verdict_straight",
            loc,
        )
        embed = build_fun_embed(
            _t("fun.howgay.title", loc),
            _t("fun.howgay.description", loc, user=getattr(user, "mention", user)),
            discord.Color.from_rgb(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
            interaction.user,
        loc=loc)
        embed.add_field(name=_t("fun.howgay.percentage_label", loc), value=f"**{pct}%**", inline=True)
        embed.add_field(name=_t("fun.meter.verdict_label", loc), value=verdict, inline=True)
        await interaction.followup.send(embed=embed)

    @olcu_slash.command(name="howaustic", description="fun.slashdesc.howaustic")
    @app_commands.describe(uye="fun.slashdesc.param_member_optional")
    @kumiho_app_check("public")
    async def slash_howaustic(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """Autism meter slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        user = uye or interaction.user
        pct = random.randint(0, 100)
        verdict = _t(
            "fun.howaustic.verdict_max" if pct >= 90
            else "fun.howaustic.verdict_hyper" if pct >= 60
            else "fun.howaustic.verdict_acoustic" if pct >= 30
            else "fun.howaustic.verdict_neuro",
            loc,
        )
        embed = build_fun_embed(
            _t("fun.howaustic.title", loc),
            _t("fun.howaustic.description", loc, user=getattr(user, "mention", user)),
            discord.Color.from_rgb(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
            interaction.user,
        loc=loc)
        embed.add_field(name=_t("fun.howaustic.percentage_label", loc), value=f"**{pct}%**", inline=True)
        embed.add_field(name=_t("fun.meter.verdict_label", loc), value=verdict, inline=True)
        await interaction.followup.send(embed=embed)

    @olcu_slash.command(name="iq", description="fun.slashdesc.iq")
    @app_commands.describe(uye="fun.slashdesc.param_member_optional")
    @kumiho_app_check("public")
    async def slash_iq(
        self, interaction: discord.Interaction, uye: discord.Member | None = None
    ) -> None:
        """IQ meter slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        member = uye or interaction.user
        random.seed(member.id + int(time.time() // 86400))
        iq_val = random.randint(50, 150)
        random.seed()
        verdict = _t(
            "fun.iq.verdict_low" if iq_val < 80
            else "fun.iq.verdict_below" if iq_val < 100
            else "fun.iq.verdict_avg" if iq_val < 120
            else "fun.iq.verdict_smart" if iq_val < 135
            else "fun.iq.verdict_genius",
            loc,
        )
        embed = build_fun_embed(
            _t("fun.iq.title", loc),
            _t("fun.iq.slash_description", loc, name=member.display_name),
            discord.Color.from_rgb(150, 0, 255),
            interaction.user,
        loc=loc)
        embed.add_field(name=_t("fun.iq.result_label", loc), value=f"**{iq_val} IQ**", inline=True)
        embed.add_field(name=_t("fun.meter.verdict_label", loc), value=verdict, inline=False)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="meme", description="fun.slashdesc.meme")
    @kumiho_app_check("public")
    async def slash_meme(self, interaction: discord.Interaction) -> None:
        """Meme slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get("https://meme-api.com/gimme", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status != 200:
                        return await interaction.followup.send(
                            _t("fun.meme.fetch_failed", loc), ephemeral=True
                        )
                    data = await resp.json()
            embed = EmbedBuilder(
                title=data.get("title", _t("fun.meme.default_title", loc)),
                color=discord.Color.from_rgb(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
            ).set_image(data.get("url"))
            if data.get("postLink"):
                embed.embed.url = data.get("postLink")
            built = (
                embed.set_footer(f"{_t('fun.footer', loc)} • 👍 {data.get('ups', 0)} | r/{data.get('subreddit')}")
                .set_timestamp()
                .build()
            )
            await interaction.followup.send(embed=built)
        except Exception:
            log.exception("Slash meme fetch failed")
            await interaction.followup.send(_t("fun.meme.fetch_failed", loc), ephemeral=True)

    @app_commands.command(name="cat", description="fun.slashdesc.cat")
    @kumiho_app_check("public")
    async def slash_cat(self, interaction: discord.Interaction) -> None:
        """Cat photo slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://api.thecatapi.com/v1/images/search",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status != 200:
                        return await interaction.followup.send(_t("fun.cat.fetch_failed", loc), ephemeral=True)
                    data = await resp.json()
            embed = build_fun_embed(
                _t("fun.cat.title", loc),
                _t("fun.cat.description", loc),
                discord.Color.from_rgb(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
                interaction.user,
                image_url=data[0]["url"],
            loc=loc)
            await interaction.followup.send(embed=embed)
        except Exception:
            log.exception("Slash cat fetch failed")
            await interaction.followup.send(_t("fun.cat.fetch_failed", loc), ephemeral=True)

    @app_commands.command(name="dog", description="fun.slashdesc.dog")
    @kumiho_app_check("public")
    async def slash_dog(self, interaction: discord.Interaction) -> None:
        """Dog photo slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://dog.ceo/api/breeds/image/random",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status != 200:
                        return await interaction.followup.send(_t("fun.dog.fetch_failed", loc), ephemeral=True)
                    data = await resp.json()
            embed = build_fun_embed(
                _t("fun.dog.title", loc),
                _t("fun.dog.description", loc),
                discord.Color.from_rgb(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
                interaction.user,
                image_url=data["message"],
            loc=loc)
            await interaction.followup.send(embed=embed)
        except Exception:
            log.exception("Slash dog fetch failed")
            await interaction.followup.send(_t("fun.dog.fetch_failed", loc), ephemeral=True)

    @app_commands.command(name="coinflip", description="fun.slashdesc.coinflip")
    @kumiho_app_check("public")
    async def slash_coinflip(self, interaction: discord.Interaction) -> None:
        """Coin flip slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        result = _t(random.choice(["fun.coinflip.heads", "fun.coinflip.tails"]), loc)
        embed = build_fun_embed(
            _t("fun.coinflip.title", loc), _t("fun.coinflip.description", loc, result=result), discord.Color.gold(), interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="roll", description="fun.slashdesc.roll")
    @app_commands.describe(yuz="fun.slashdesc.param_roll_yuz")
    @kumiho_app_check("public")
    async def slash_roll(
        self,
        interaction: discord.Interaction,
        yuz: app_commands.Range[int, 2, 1000] = 6,
    ) -> None:
        """Dice roll slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        result = random.randint(1, yuz)
        embed = build_fun_embed(
            _t("fun.roll.title", loc),
            _t("fun.roll.description", loc, sides=yuz, result=result),
            discord.Color.from_rgb(0, 200, 255),
            interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rps", description="fun.slashdesc.rps")
    @app_commands.describe(secim="fun.slashdesc.param_rps_secim")
    @app_commands.choices(secim=[
        app_commands.Choice(name=app_commands.locale_str("fun.rps.rock"), value="rock"),
        app_commands.Choice(name=app_commands.locale_str("fun.rps.paper"), value="paper"),
        app_commands.Choice(name=app_commands.locale_str("fun.rps.scissors"), value="scissors"),
    ])
    @kumiho_app_check("public")
    async def slash_rps(
        self, interaction: discord.Interaction, secim: app_commands.Choice[str]
    ) -> None:
        """Rock paper scissors slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        options = ["rock", "paper", "scissors"]
        user_choice = secim.value
        bot_choice = random.choice(options)
        emoji_map = {"rock": _t("fun.rps.rock", loc), "paper": _t("fun.rps.paper", loc), "scissors": _t("fun.rps.scissors", loc)}
        if user_choice == bot_choice:
            result_key, color = "fun.rps.tie", discord.Color.orange()
        elif (user_choice == "rock" and bot_choice == "scissors") or \
             (user_choice == "paper" and bot_choice == "rock") or \
             (user_choice == "scissors" and bot_choice == "paper"):
            result_key, color = "fun.rps.win", discord.Color.green()
        else:
            result_key, color = "fun.rps.lose", discord.Color.red()
        embed = build_fun_embed(
            _t("fun.rps.title", loc),
            _t("fun.rps.description", loc, result=_t(result_key, loc), user=emoji_map[user_choice], bot=emoji_map[bot_choice]),
            color,
            interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="choose", description="fun.slashdesc.choose")
    @app_commands.describe(secenekler="fun.slashdesc.param_choose_secenekler")
    @kumiho_app_check("public")
    async def slash_choose(self, interaction: discord.Interaction, secenekler: str) -> None:
        """Choice slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        options = [c.strip() for c in secenekler.split(",") if c.strip()]
        if len(options) < 2:
            return await self._slash_usage(
                interaction, _t("fun.slash.usage_choose_example", loc), title_key="fun.slash.insufficient_options"
            )
        chosen = random.choice(options)
        embed = build_fun_embed(
            _t("fun.choose.title", loc),
            _t("fun.choose.description", loc, options=", ".join(options), choice=chosen),
            discord.Color.teal(),
            interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @rastgele_slash.command(name="fact", description="fun.slashdesc.fact")
    @kumiho_app_check("public")
    async def slash_fact(self, interaction: discord.Interaction) -> None:
        """Random fact slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        fallbacks = [
            _t("fun.fact.fallback_1", loc),
            _t("fun.fact.fallback_2", loc),
            _t("fun.fact.fallback_3", loc),
            _t("fun.fact.fallback_4", loc),
            _t("fun.fact.fallback_5", loc),
        ]
        fact_text = None
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        fact_text = data.get("text")
        except Exception:
            log.exception("Slash fact fetch failed")
        if not fact_text:
            fact_text = random.choice(fallbacks)
        embed = build_fun_embed(
            _t("fun.fact.title", loc), fact_text, discord.Color.from_rgb(0, 200, 255), interaction.user,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="trivia", description="fun.slashdesc.trivia")
    @kumiho_app_check("public")
    @app_commands.guild_only()
    async def slash_trivia(self, interaction: discord.Interaction) -> None:
        """Trivia slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        fallback_questions = [
            {"question": _t("fun.trivia.fallback_q1", loc), "correct_answer": _t("fun.trivia.fallback_q1_correct", loc),
             "incorrect_answers": [_t("fun.trivia.fallback_q1_wrong1", loc), _t("fun.trivia.fallback_q1_wrong2", loc), _t("fun.trivia.fallback_q1_wrong3", loc)]},
            {"question": _t("fun.trivia.fallback_q2", loc), "correct_answer": _t("fun.trivia.fallback_q2_correct", loc),
             "incorrect_answers": [_t("fun.trivia.fallback_q2_wrong1", loc), _t("fun.trivia.fallback_q2_wrong2", loc), _t("fun.trivia.fallback_q2_wrong3", loc)]},
            {"question": _t("fun.trivia.fallback_q3", loc), "correct_answer": _t("fun.trivia.fallback_q3_correct", loc),
             "incorrect_answers": [_t("fun.trivia.fallback_q3_wrong1", loc), _t("fun.trivia.fallback_q3_wrong2", loc), _t("fun.trivia.fallback_q3_wrong3", loc)]},
        ]

        q_data = None
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://opentdb.com/api.php?amount=1&type=multiple",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status == 200:
                        res = await resp.json()
                        if res.get("response_code") == 0:
                            q_data = res["results"][0]
        except Exception:
            log.exception("Slash trivia fetch failed")

        if not q_data:
            q_data = random.choice(fallback_questions)

        question = html.unescape(q_data["question"])
        correct = html.unescape(q_data["correct_answer"])
        incorrects = [html.unescape(a) for a in q_data["incorrect_answers"]]
        options = incorrects + [correct]
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(correct)]

        desc = f"**{question}**\n\n"
        for idx, opt in enumerate(options):
            desc += f"**{'ABCD'[idx]}** — {opt}\n"

        embed = build_fun_embed(_t("fun.trivia.title", loc), desc, discord.Color.blue(), interaction.user, loc=loc)
        embed.set_footer(text=_t("fun.trivia.footer_hint", loc))
        msg = await interaction.followup.send(embed=embed, wait=True)

        def check(m: discord.Message) -> bool:
            return (
                m.author.id == interaction.user.id
                and m.channel.id == interaction.channel.id
                and m.content.upper() in ("A", "B", "C", "D")
            )

        try:
            answer_msg = await self.bot.wait_for("message", check=check, timeout=15.0)
            user_ans = answer_msg.content.upper()
            if user_ans == correct_letter:
                eco_cog = self.bot.get_cog("Economy")
                if eco_cog:
                    try:
                        await eco_cog.add_wallet(interaction.guild.id, interaction.user.id, 100)
                    except Exception as exc:
                        log.warning("Trivia coin award failed: %s", exc)
                embed.color = discord.Color.green()
                embed.description = _t(
                    "fun.trivia.correct", loc, letter=correct_letter, answer=correct
                )
            else:
                embed.color = discord.Color.red()
                embed.description = _t(
                    "fun.trivia.incorrect", loc, letter=correct_letter, answer=correct
                )
        except asyncio.TimeoutError:
            embed.color = discord.Color.red()
            embed.description = _t(
                "fun.trivia.timeout", loc, letter=correct_letter, answer=correct
            )

        await msg.edit(embed=embed)

    @etkilesim_slash.command(name="slap", description="fun.slashdesc.slap")
    @app_commands.describe(uye="fun.slashdesc.param_slap_uye", sebep="fun.slashdesc.param_slap_sebep")
    @kumiho_app_check("public")
    async def slash_slap(
        self,
        interaction: discord.Interaction,
        uye: discord.Member | None = None,
        sebep: str | None = None,
    ) -> None:
        """Slap slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        if uye is None:
            return await self._slash_usage(interaction, _t("fun.slash.usage_slap", loc), title_key="fun.slap.prompt_title")
        # Plain-string TR templates stay (F541 pin in test_slash_slap_output);
        # non-TR locales override through the catalog, placeholders passed through.
        msgs = [
            "**{author}**, **{target}** kişisine dev kokulu ıslak alabalıkla tokat attı! 🐟",
            "**{author}**, **{target}** kişisine gıcırdayan lastik tavukla tokat attı! 🐔",
            "**{author}**, **{target}** kişisine öyle sert vurdu ki Madagaskar'a uçtu! 🌍",
            "**{author}**, **{target}** kişisine efsanevi adalet ters tokadı attı! 🫲",
            "**{author}**, **{target}** kişisinin suratına kremalı turta fırlattı! 🎂",
        ]
        if loc != "tr":
            msgs = [
                _t("fun.slap.msg_1", loc, author="{author}", target="{target}"),
                _t("fun.slap.msg_2", loc, author="{author}", target="{target}"),
                _t("fun.slap.msg_3", loc, author="{author}", target="{target}"),
                _t("fun.slap.msg_4", loc, author="{author}", target="{target}"),
                _t("fun.slap.msg_5", loc, author="{author}", target="{target}"),
            ]
        gif = await self.get_reaction_gif("slap")
        desc = random.choice(msgs).format(author=interaction.user.display_name, target=uye.mention)
        if sebep:
            desc += _t("fun.reaction.reason_line", loc, reason=sebep)
        embed = build_fun_embed(
            _t("fun.slap.title", loc), desc, discord.Color.from_rgb(255, 100, 0), interaction.user, image_url=gif,
        loc=loc)
        await interaction.followup.send(embed=embed)

    @etkilesim_slash.command(name="hug", description="fun.slashdesc.hug")
    @app_commands.describe(uye="fun.slashdesc.param_hug_uye")
    @kumiho_app_check("public")
    async def slash_hug(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Hug slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "hug", uye, (255, 100, 203),
            "fun.reaction.hug.self",
            "fun.reaction.hug.other",
        )

    @etkilesim_slash.command(name="pat", description="fun.slashdesc.pat")
    @app_commands.describe(uye="fun.slashdesc.param_pat_uye")
    @kumiho_app_check("public")
    async def slash_pat(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Pat slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "pat", uye, (255, 203, 100),
            "fun.reaction.pat.self",
            "fun.reaction.pat.other",
        )

    @etkilesim_slash.command(name="kiss", description="fun.slashdesc.kiss")
    @app_commands.describe(uye="fun.slashdesc.param_kiss_uye")
    @kumiho_app_check("public")
    async def slash_kiss(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Kiss slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "kiss", uye, (255, 100, 203),
            "fun.reaction.kiss.self",
            "fun.reaction.kiss.other",
        )

    @etkilesim_slash.command(name="cuddle", description="fun.slashdesc.cuddle")
    @app_commands.describe(uye="fun.slashdesc.param_cuddle_uye")
    @kumiho_app_check("public")
    async def slash_cuddle(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Cuddle slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "cuddle", uye, (255, 150, 150),
            "fun.reaction.cuddle.self",
            "fun.reaction.cuddle.other",
        )

    @etkilesim_slash.command(name="bite", description="fun.slashdesc.bite")
    @app_commands.describe(uye="fun.slashdesc.param_bite_uye")
    @kumiho_app_check("public")
    async def slash_bite(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Bite slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "bite", uye, (200, 50, 50),
            "fun.reaction.bite.self",
            "fun.reaction.bite.other",
        )

    @etkilesim_slash.command(name="punch", description="fun.slashdesc.punch")
    @app_commands.describe(uye="fun.slashdesc.param_punch_uye")
    @kumiho_app_check("public")
    async def slash_punch(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Punch slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "punch", uye, (180, 50, 50),
            "fun.reaction.punch.self",
            "fun.reaction.punch.other",
        )

    @etkilesim_slash.command(name="poke", description="fun.slashdesc.poke")
    @app_commands.describe(uye="fun.slashdesc.param_poke_uye")
    @kumiho_app_check("public")
    async def slash_poke(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Poke slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "poke", uye, (150, 200, 255),
            "fun.reaction.poke.self",
            "fun.reaction.poke.other",
        )

    @etkilesim_slash.command(name="lick", description="fun.slashdesc.lick")
    @app_commands.describe(uye="fun.slashdesc.param_lick_uye")
    @kumiho_app_check("public")
    async def slash_lick(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Lick slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "lick", uye, (255, 100, 150),
            "fun.reaction.lick.self",
            "fun.reaction.lick.other",
        )

    @etkilesim_slash.command(name="boop", description="fun.slashdesc.boop")
    @app_commands.describe(uye="fun.slashdesc.param_boop_uye")
    @kumiho_app_check("public")
    async def slash_boop(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Boop slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "boop", uye, (255, 180, 180),
            "fun.reaction.boop.self",
            "fun.reaction.boop.other",
        )

    @etkilesim_slash.command(name="tickle", description="fun.slashdesc.tickle")
    @app_commands.describe(uye="fun.slashdesc.param_tickle_uye")
    @kumiho_app_check("public")
    async def slash_tickle(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Tickle slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "tickle", uye, (255, 220, 100),
            "fun.reaction.tickle.self",
            "fun.reaction.tickle.other",
        )

    @etkilesim_slash.command(name="wave", description="fun.slashdesc.wave")
    @app_commands.describe(uye="fun.slashdesc.param_wave_uye")
    @kumiho_app_check("public")
    async def slash_wave(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Wave slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "wave", uye, (100, 255, 150),
            "fun.reaction.wave.self",
            "fun.reaction.wave.other",
        )

    @etkilesim_slash.command(name="highfive", description="fun.slashdesc.highfive")
    @app_commands.describe(uye="fun.slashdesc.param_highfive_uye")
    @kumiho_app_check("public")
    async def slash_highfive(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """High-five slash command."""
        await interaction.response.defer()
        await self._slash_reaction(
            interaction, "highfive", uye, (255, 200, 100),
            "fun.reaction.highfive.self",
            "fun.reaction.highfive.other",
        )

    @etkilesim_slash.command(name="cry", description="fun.slashdesc.cry")
    @app_commands.describe(uye="fun.slashdesc.param_cry_uye")
    @kumiho_app_check("public")
    async def slash_cry(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Cry slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        gif = await self.get_reaction_gif("cry")
        if uye is None or uye.id == interaction.user.id:
            desc = _t("fun.reaction.cry.self", loc, author=interaction.user.display_name, target="")
        else:
            desc = _t("fun.reaction.cry.other", loc, author=interaction.user.display_name, target=uye.mention)
        embed = build_fun_embed(None, desc, discord.Color.from_rgb(100, 180, 255), interaction.user, image_url=gif, loc=loc)
        await interaction.followup.send(embed=embed)

    @etkilesim_slash.command(name="laugh", description="fun.slashdesc.laugh")
    @app_commands.describe(uye="fun.slashdesc.param_laugh_uye")
    @kumiho_app_check("public")
    async def slash_laugh(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Laugh slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        gif = await self.get_reaction_gif("laugh")
        if uye is None or uye.id == interaction.user.id:
            desc = _t("fun.reaction.laugh.self", loc, author=interaction.user.display_name, target="")
        else:
            desc = _t("fun.reaction.laugh.other", loc, author=interaction.user.display_name, target=uye.mention)
        embed = build_fun_embed(None, desc, discord.Color.from_rgb(255, 230, 100), interaction.user, image_url=gif, loc=loc)
        await interaction.followup.send(embed=embed)

    @etkilesim_slash.command(name="blush", description="fun.slashdesc.blush")
    @app_commands.describe(uye="fun.slashdesc.param_blush_uye")
    @kumiho_app_check("public")
    async def slash_blush(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Blush slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        gif = await self.get_reaction_gif("blush")
        if uye is None or uye.id == interaction.user.id:
            desc = _t("fun.reaction.blush.self", loc, author=interaction.user.display_name, target="")
        else:
            desc = _t("fun.reaction.blush.other", loc, author=interaction.user.display_name, target=uye.mention)
        embed = build_fun_embed(None, desc, discord.Color.from_rgb(255, 100, 150), interaction.user, image_url=gif, loc=loc)
        await interaction.followup.send(embed=embed)

    @etkilesim_slash.command(name="yeet", description="fun.slashdesc.yeet")
    @app_commands.describe(uye="fun.slashdesc.param_yeet_uye")
    @kumiho_app_check("public")
    async def slash_yeet(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Yeet slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        if uye is None:
            return await self._slash_usage(interaction, _t("fun.slash.usage_yeet", loc))
        gif = await self.get_reaction_gif("yeet")
        if uye.id == interaction.user.id:
            desc = _t("fun.reaction.yeet.self", loc, author=interaction.user.display_name, target=uye.mention)
        else:
            desc = _t("fun.reaction.yeet.other", loc, author=interaction.user.display_name, target=uye.mention)
        embed = build_fun_embed(None, desc, discord.Color.from_rgb(255, 80, 80), interaction.user, image_url=gif, loc=loc)
        await interaction.followup.send(embed=embed)

    @etkilesim_slash.command(name="dance", description="fun.slashdesc.dance")
    @app_commands.describe(uye="fun.slashdesc.param_dance_uye")
    @kumiho_app_check("public")
    async def slash_dance(self, interaction: discord.Interaction, uye: discord.Member | None = None) -> None:
        """Dance slash command."""
        await interaction.response.defer()
        loc = await self._loc_interaction(interaction)
        gif = await self.get_reaction_gif("dance")
        if uye is None or uye.id == interaction.user.id:
            desc = _t("fun.reaction.dance.self", loc, author=interaction.user.display_name, target="")
        else:
            desc = _t("fun.reaction.dance.other", loc, author=interaction.user.display_name, target=uye.mention)
        embed = build_fun_embed(None, desc, discord.Color.from_rgb(200, 100, 255), interaction.user, image_url=gif, loc=loc)
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
