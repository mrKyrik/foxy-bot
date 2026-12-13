from __future__ import annotations
"""
Commands/economy.py
-------------------
Comprehensive Discord economy system — fully SQLite/Oracle backed.

Data layer:
  • economy        table -> wallet, bank, cooldowns, padlock
  • inventory      table -> inventory items
  • economy_extras table -> marriage, farming, custom title, master_crown timer

Interface:
  • Primary: grouped slash commands (hybrid) — descriptions, embed, defer, autocomplete
  • Backward compatible: the same leaves stay reachable via the `f.` prefix
    under their group paths, with old aliases carried over
"""

from core.checks import CommandNotAllowed, kumiho_check
from core.embeds import economy as economy_embed
from core.embeds import error, info, neutral, success, warning
from core.i18n import normalize_locale
from core.i18n import plural as _plural
from core.i18n import t
from core.i18n_store import resolve_locale as _store_resolve_locale
from core.responses import defer, respond

import asyncio
import inspect
import logging
import random
import time

import discord
from discord import app_commands
from discord.ext import commands

log = logging.getLogger(__name__)


def _fmt_num(value, locale=None) -> str:
    """Format a number with a localized thousands separator (tr='.', en=',')."""
    loc = normalize_locale(locale)
    sep = "." if loc == "tr" else ","
    try:
        number = int(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{number:,}".replace(",", sep)


async def _resolve_locale_for(obj, bot=None) -> str:
    """Resolve locale user > guild > en; absent/fake DB keeps legacy 'tr'."""
    interaction = obj if isinstance(obj, discord.Interaction) else getattr(obj, "interaction", None)
    bot_obj = (
        getattr(obj, "bot", None)
        or getattr(obj, "client", None)
        or (getattr(interaction, "client", None) if interaction is not None else None)
        or bot
    )
    db = getattr(bot_obj, "db", None) if bot_obj is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    user = getattr(obj, "user", None) or getattr(obj, "author", None)
    if interaction is not None:
        user = getattr(interaction, "user", None) or user
    guild = getattr(obj, "guild", None)
    if interaction is not None:
        guild = getattr(interaction, "guild", None) or guild
    try:
        return await _store_resolve_locale(
            db,
            user_id=getattr(user, "id", None),
            guild_id=getattr(guild, "id", None) if guild is not None else None,
            interaction=interaction,
        )
    except Exception:
        log.exception("economy: locale resolution failed; falling back to 'tr'")
        return "tr"


def _set_child_label(view, callback_name: str, label: str) -> None:
    """Override a decorated button's label for the panel locale."""
    for child in view.children:
        cb = getattr(child, "callback", None)
        inner = getattr(cb, "callback", cb)
        if getattr(inner, "__name__", None) == callback_name:
            child.label = label
            return

# ── Product Lists ─────────────────────────────────────────────────────────────

SHOP_ITEMS: dict[str, dict] = {
    "fishing_rod":   {"name": "Fishing Rod 🎣",        "price": 500,    "desc_key": "economy.shop_desc_fishing_rod"},
    "hunting_rifle": {"name": "Hunting Rifle 🎯",       "price": 1000,   "desc_key": "economy.shop_desc_hunting_rifle"},
    "pickaxe":       {"name": "Steel Pickaxe ⛏️",      "price": 2000,   "desc_key": "economy.shop_desc_pickaxe"},
    "lucky_gem":     {"name": "Lucky Gem 💎",           "price": 2500,   "desc_key": "economy.shop_desc_lucky_gem"},
    "padlock":       {"name": "Shield Padlock 🔒",      "price": 1500,   "desc_key": "economy.shop_desc_padlock"},
    "bank_card":     {"name": "Gold Bank Card 💳",      "price": 3000,   "desc_key": "economy.shop_desc_bank_card"},
    "clover":        {"name": "Four-Leaf Clover 🍀",    "price": 800,    "desc_key": "economy.shop_desc_clover"},
    "scratch_card":  {"name": "Scratch Card 🎟️",       "price": 200,    "desc_key": "economy.shop_desc_scratch_card"},
    "wheat_seeds":   {"name": "Wheat Seeds 🌾",         "price": 50,     "desc_key": "economy.shop_desc_wheat_seeds"},
    "carrot_seeds":  {"name": "Carrot Seeds 🥕",        "price": 100,    "desc_key": "economy.shop_desc_carrot_seeds"},
    "melon_seeds":   {"name": "Melon Seeds 🍈",         "price": 200,    "desc_key": "economy.shop_desc_melon_seeds"},
    "ring":          {"name": "Engagement Ring 💍",     "price": 50000,  "desc_key": "economy.shop_desc_ring"},
    "chat_color":    {"name": "Custom Color Perk 🎨",   "price": 50000,  "desc_key": "economy.shop_desc_chat_color"},
    "custom_title":  {"name": "Custom Title Perk 🏷️",  "price": 100000, "desc_key": "economy.shop_desc_custom_title"},
    "master_crown":  {"name": "Master's Crown 👑",      "price": 250000, "desc_key": "economy.shop_desc_master_crown"},
}

NON_STACKABLE = {
    "fishing_rod", "hunting_rifle", "pickaxe", "lucky_gem",
    "chat_color", "custom_title", "master_crown", "bank_card",
}

SELLABLE_ITEMS: dict[str, dict] = {
    "fishing_rod":   {"name": "Fishing Rod 🎣",        "value": 250},
    "hunting_rifle": {"name": "Hunting Rifle 🎯",       "value": 500},
    "pickaxe":       {"name": "Steel Pickaxe ⛏️",      "value": 1000},
    "lucky_gem":     {"name": "Lucky Gem 💎",           "value": 1250},
    "padlock":       {"name": "Shield Padlock 🔒",      "value": 750},
    "bank_card":     {"name": "Gold Bank Card 💳",      "value": 1500},
    "clover":        {"name": "Four-Leaf Clover 🍀",    "value": 400},
    "scratch_card":  {"name": "Scratch Card 🎟️",       "value": 100},
    "wheat_seeds":   {"name": "Wheat Seeds 🌾",         "value": 25},
    "carrot_seeds":  {"name": "Carrot Seeds 🥕",        "value": 50},
    "melon_seeds":   {"name": "Melon Seeds 🍈",         "value": 100},
    "ring":          {"name": "Engagement Ring 💍",     "value": 25000},
    "chat_color":    {"name": "Custom Color Perk 🎨",   "value": 25000},
    "custom_title":  {"name": "Custom Title Perk 🏷️",  "value": 50000},
    "master_crown":  {"name": "Master's Crown 👑",      "value": 125000},
    "common_fish":   {"name": "Common Fish 🐟",         "value": 50},
    "salmon":        {"name": "Salmon 🐠",              "value": 120},
    "golden_bass":   {"name": "Golden Bass 🐡",         "value": 450},
    "junk_boot":     {"name": "Junk Boot 👢",           "value": 10},
    "rabbit":        {"name": "Rabbit 🐇",              "value": 70},
    "deer":          {"name": "Deer 🦌",                "value": 180},
    "wild_boar":     {"name": "Wild Boar 🐗",           "value": 450},
    "golden_dragon": {"name": "Golden Dragon 🐉",       "value": 1500},
    "coal":          {"name": "Coal Ore 🪨",            "value": 40},
    "iron":          {"name": "Iron Ore 🪙",            "value": 90},
    "gold":          {"name": "Gold Ore 🪙",            "value": 200},
    "diamond":       {"name": "Diamond Gems 💎",        "value": 500},
    "emerald":       {"name": "Emerald Gems 💚",        "value": 1000},
    "wheat":         {"name": "Grown Wheat 🌾",         "value": 150},
    "carrot":        {"name": "Sweet Carrot 🥕",        "value": 300},
    "melon":         {"name": "Juicy Melon 🍈",         "value": 600},
}

CROP_GROW_TIMES = {"wheat": 300, "carrot": 600, "melon": 1200}
CROP_KEYS = ("wheat", "carrot", "melon")


def _crop_label(crop: str, locale=None) -> str:
    return t(f"economy.crop_{crop}", locale)

AMOUNT_SUGGESTIONS = ("all", "half", "100", "500", "1000", "5000")
BET_SUGGESTIONS = ("all", "half", "100", "500", "1000", "2500")

# Personal data / panel responses stay hidden; game and earnings announcements stay public.
EPHEMERAL_COMMANDS = {
    "perk", "perk color", "perk title",
    "wallet", "wallet deposit", "wallet withdraw", "wallet profile", "wallet cooldowns",
    "market buy", "market sell",
    "inventory", "inventory use",
    "earn", "gamble", "social",
    "pay",

    "farm", "farm plant", "farm water", "farm status", "farm harvest",
}


# ── Autocomplete callbacks ────────────────────────────────────────────────

async def _ac_amount(interaction: discord.Interaction, current: str):
    current = (current or "").lower()
    return [
        app_commands.Choice(name=value, value=value)
        for value in AMOUNT_SUGGESTIONS
        if current in value
    ][:25]


async def _ac_bet(interaction: discord.Interaction, current: str):
    current = (current or "").lower()
    return [
        app_commands.Choice(name=value, value=value)
        for value in BET_SUGGESTIONS
        if current in value
    ][:25]


async def _ac_shop_item(interaction: discord.Interaction, current: str):
    loc = await _resolve_locale_for(interaction)
    current = (current or "").lower()
    matches = []
    for key, item in SHOP_ITEMS.items():
        if current in key.lower() or current in item["name"].lower():
            matches.append(
                app_commands.Choice(
                    name=t("economy.shop_choice_price", loc, name=item["name"], price=_fmt_num(item["price"], loc)), value=key
                )
            )
    return matches[:25]


async def _ac_sell_item(interaction: discord.Interaction, current: str):
    cog = interaction.client.get_cog("Economy")
    if cog is None or interaction.guild_id is None:
        return []
    inventory = await cog.get_inventory(interaction.guild_id, interaction.user.id)
    current = (current or "").lower()
    matches = []
    for key, quantity in inventory.items():
        item = SELLABLE_ITEMS.get(key)
        if not item or quantity <= 0:
            continue
        if current in key.lower() or current in item["name"].lower():
            matches.append(
                app_commands.Choice(name=f"{item['name']} (x{quantity})", value=key)
            )
    return matches[:25]


async def _ac_usable_item(interaction: discord.Interaction, current: str):
    current = (current or "").lower()
    labels = {"padlock": "Shield Padlock 🔒", "scratch_card": "Scratch Card 🎟️"}
    return [
        app_commands.Choice(name=label, value=key)
        for key, label in labels.items()
        if current in key.lower() or current in label.lower()
    ]


async def _ac_crop(interaction: discord.Interaction, current: str):
    loc = await _resolve_locale_for(interaction)
    current = (current or "").lower()
    return [
        app_commands.Choice(name=_crop_label(key, loc), value=key)
        for key in CROP_KEYS
        if current in key.lower() or current in _crop_label(key, loc).lower()
    ]


async def _ac_roulette(interaction: discord.Interaction, current: str):
    current = (current or "").lower()
    options = ["red", "black", "green"] + [str(number) for number in range(37)]
    return [
        app_commands.Choice(name=value, value=value)
        for value in options
        if current in value
    ][:25]


def _fmt_cd(seconds: float, locale=None) -> str:
    loc = normalize_locale(locale)
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    parts = []
    if loc == "tr":
        if h:
            parts.append(f"{h}s")
        if m or h:
            parts.append(f"{m}dk")
        parts.append(f"{s}sn")
    else:
        if h:
            parts.append(f"{h}h")
        if m or h:
            parts.append(f"{m}m")
        parts.append(f"{s}s")
    return " ".join(parts)


# ── Economy panel (UX-D): Select -> (modal) -> confirmation ──────────────────

async def _send_view_error(interaction, locale) -> None:
    """FIX-R2-A2: send a single ephemeral generic-error embed.

    Because callbacks defer(ephemeral=True), discord.py's default
    on_error behavior (log only) left the user with no message at all.
    Raw error text NEVER reaches the user; only the existing
    errors.unexpected_* keys are used. When sending the reply also
    fails, the secondary error is logged and swallowed (no second
    error message is shown to the user).
    """
    embed = error(t("errors.unexpected_title", locale), t("errors.unexpected_body", locale))
    try:
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)
    except Exception:
        log.exception("economy panel: could not send the generic error message")


class EconConfirmView(discord.ui.View):
    """One-shot confirmation: ✅ executes, ❌ cancels. Panel owner only."""

    def __init__(self, cog, owner_id: int, action: str, item_key: str, adet: str = "1", loc: str = "tr") -> None:
        super().__init__(timeout=120)
        self.cog = cog
        self.owner_id = owner_id
        self.action = action  # "buy" | "sell"
        self.item_key = item_key
        # `adet` name kept: tests and callers pin it; do not rename.
        self.adet = str(adet)
        self.locale = normalize_locale(loc)
        self._done = False
        # FIX-R2-A2: True only once execute produced a result. Guards the
        # _done reset in on_error so a late delivery failure after a real
        # purchase/sale cannot reopen the one-shot claim (double charge).
        self._executed = False
        self._error_ix_id = None
        _set_child_label(self, "confirm", t("common.confirm", self.locale))
        _set_child_label(self, "cancel", t("economy.panel_cancel_button", self.locale))

    async def on_error(self, interaction: discord.Interaction, error_: Exception, item=None) -> None:
        log.error("economy confirm view error", exc_info=error_)
        if getattr(self, "_error_ix_id", None) == id(interaction):
            return
        self._error_ix_id = id(interaction)
        # FIX-R2-A2: the claim was taken before execute; if execute never
        # produced a result the user may retry this same confirmation.
        if not getattr(self, "_executed", False):
            self._done = False
        await _send_view_error(interaction, self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(t("economy.panel_only_owner_confirm", self.locale), ephemeral=True)
            return False
        return True

    async def _finish(self, interaction, text: str) -> None:
        self._done = True
        for child in self.children:
            child.disabled = True
        try:
            await interaction.message.edit(view=self)
        except discord.HTTPException:
            pass
        await interaction.followup.send(text, ephemeral=True)

    @discord.ui.button(label="Confirm", emoji="✅", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send(t("economy.panel_already_used", self.locale), ephemeral=True)
        if interaction.guild is None:
            return await interaction.followup.send(t("economy.panel_guild_only", self.locale), ephemeral=True)
        # UX-I: claim the confirmation BEFORE executing it. Setting the
        # flag in _finish let a simultaneous double-click run the action
        # twice (same pattern as ModUndoView).
        # FIX-R2-A2: the claim is released again if execute raises before
        # producing a result, so a retry is not stuck on "already used";
        # on_error applies the same reset. _executed (set only after a
        # result exists) keeps a completed purchase/sale claimed.
        self._done = True
        try:
            if self.action == "buy":
                code, data = await self.cog.execute_buy(interaction.guild.id, self.owner_id, self.item_key)
                if code == "ok":
                    text = t("economy.panel_buy_ok", self.locale, item=data["item"]["name"], price=_fmt_num(data["price"], self.locale))
                elif code == "owned":
                    text = t("economy.panel_buy_owned", self.locale, item=data["item"]["name"])
                elif code == "insufficient":
                    text = t("economy.panel_buy_insufficient", self.locale, price=_fmt_num(data["price"], self.locale), wallet=_fmt_num(data["wallet"], self.locale))
                else:
                    text = t("economy.panel_invalid_item", self.locale)
            else:
                code, data = await self.cog.execute_sell(interaction.guild.id, self.owner_id, self.item_key, self.adet)
                if code == "ok":
                    text = t("economy.panel_sell_ok", self.locale, quantity=data["quantity"], item=data["item"]["name"], earnings=_fmt_num(data["earnings"], self.locale))
                elif code in ("not_owned", "insufficient_qty"):
                    text = t("economy.panel_sell_not_enough", self.locale, item=data["item"]["name"])
                elif code == "bad_qty":
                    text = t("economy.panel_sell_bad_qty", self.locale, owned=data.get("owned", 0))
                else:
                    text = t("economy.panel_invalid_item", self.locale)
        except Exception:
            self._done = False
            raise
        self._executed = True
        await self._finish(interaction, text)

    @discord.ui.button(label="Cancel", emoji="❌", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send(t("economy.panel_already_used", self.locale), ephemeral=True)
        await self._finish(interaction, t("economy.panel_sell_cancelled", self.locale))


class SellQtyModal(discord.ui.Modal, title="Sale Quantity"):
    adet = discord.ui.TextInput(label="Quantity (number or all)", required=True, default="1", max_length=10)

    def __init__(self, cog, owner_id: int, item_key: str, loc: str = "tr") -> None:
        self.locale = normalize_locale(loc)
        super().__init__(title=t("economy.panel_sell_qty_title", self.locale))
        self.adet.label = t("economy.panel_sell_qty_label", self.locale)
        self.cog = cog
        self.owner_id = owner_id
        self.item_key = item_key

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id or interaction.guild is None:
            return await interaction.followup.send(t("economy.panel_only_owner_modal", self.locale), ephemeral=True)
        inv = await self.cog.get_inventory(interaction.guild.id, self.owner_id)
        owned = inv.get(self.item_key, 0)
        qty = self.cog._parse_amount(self.adet.value.strip(), owned)
        if qty is None or qty <= 0 or qty > owned:
            return await interaction.followup.send(t("economy.panel_sell_bad_qty", self.locale, owned=owned), ephemeral=True)
        item = SELLABLE_ITEMS[self.item_key]
        earnings = item["value"] * qty
        view = EconConfirmView(self.cog, self.owner_id, "sell", self.item_key, str(qty), loc=self.locale)
        await interaction.followup.send(
            embed=info(t("economy.panel_sell_confirm_title", self.locale), t("economy.panel_sell_confirm_body", self.locale, qty=qty, item=item["name"], earnings=_fmt_num(earnings, self.locale)), command="sell"),
            view=view, ephemeral=True,
        )


class EconItemSelectView(discord.ui.View):
    """Shop (buy) or inventory (sell) selection menu."""

    def __init__(self, cog, owner_id: int, guild_id: int, mode: str, options: list[discord.SelectOption], loc: str = "tr") -> None:
        super().__init__(timeout=120)
        self.cog, self.owner_id, self.guild_id, self.mode = cog, owner_id, guild_id, mode
        self.locale = normalize_locale(loc)
        self.select_menu = discord.ui.Select(
            placeholder=t("economy.panel_select_placeholder", self.locale), min_values=1, max_values=1, options=options,
        )
        self.select_menu.callback = self._on_select
        self.add_item(self.select_menu)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(t("economy.panel_only_owner_menu", self.locale), ephemeral=True)
            return False
        return True

    async def _on_select(self, interaction: discord.Interaction) -> None:
        key = self.select_menu.values[0]
        if self.mode == "sell":
            # The modal must be the first response: no defer, open it directly.
            await interaction.response.send_modal(SellQtyModal(self.cog, self.owner_id, key, loc=self.locale))
            return
        item = SHOP_ITEMS[key]
        view = EconConfirmView(self.cog, self.owner_id, "buy", key, loc=self.locale)
        await interaction.response.send_message(
            embed=info(t("economy.panel_buy_confirm_title", self.locale), t("economy.panel_buy_confirm_body", self.locale, item=item["name"], price=_fmt_num(item["price"], self.locale)), command="shop"),
            view=view, ephemeral=True,
        )


class EconPanelView(discord.ui.View):
    def __init__(self, cog, owner_id: int, guild_id: int, loc: str = "tr") -> None:
        super().__init__(timeout=180)
        self.cog, self.owner_id, self.guild_id = cog, owner_id, guild_id
        self.locale = normalize_locale(loc)
        self._error_ix_id = None
        _set_child_label(self, "btn_buy", t("economy.panel_buy_button", self.locale))
        _set_child_label(self, "btn_sell", t("economy.panel_sell_button", self.locale))
        _set_child_label(self, "btn_balance", t("economy.panel_balance_button", self.locale))
        _set_child_label(self, "btn_inventory", t("economy.panel_inventory_button", self.locale))

    async def on_error(self, interaction: discord.Interaction, error_: Exception, item=None) -> None:
        # FIX-R2-A2: one ephemeral generic error; the panel is NOT stopped
        # or disabled, so the next click works normally.
        log.error("economy panel view error", exc_info=error_)
        if getattr(self, "_error_ix_id", None) == id(interaction):
            return
        self._error_ix_id = id(interaction)
        await _send_view_error(interaction, self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(t("economy.panel_only_owner_panel", self.locale), ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Buy", emoji="🛒", style=discord.ButtonStyle.primary)
    async def btn_buy(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        options = [
            discord.SelectOption(label=f"{it['name'][:100]}", description=t("economy.shop_price_only", self.locale, price=_fmt_num(it["price"], self.locale)), value=k)
            for k, it in SHOP_ITEMS.items()
        ][:25]
        await interaction.followup.send(t("economy.panel_shop_choose", self.locale), view=EconItemSelectView(self.cog, self.owner_id, self.guild_id, "buy", options, loc=self.locale), ephemeral=True)

    @discord.ui.button(label="Sell Item", emoji="🪙", style=discord.ButtonStyle.secondary)
    async def btn_sell(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        inv = await self.cog.get_inventory(self.guild_id, self.owner_id)
        options = [
            discord.SelectOption(label=f"{SELLABLE_ITEMS[k]['name'][:80]}", description=t("economy.panel_sell_option_desc", self.locale, qty=q, value=_fmt_num(SELLABLE_ITEMS[k]["value"], self.locale)), value=k)
            for k, q in inv.items() if k in SELLABLE_ITEMS
        ][:25]
        if not options:
            return await interaction.followup.send(t("economy.panel_inventory_empty", self.locale), ephemeral=True)
        await interaction.followup.send(t("economy.panel_sell_choose", self.locale), view=EconItemSelectView(self.cog, self.owner_id, self.guild_id, "sell", options, loc=self.locale), ephemeral=True)

    @discord.ui.button(label="Balance", emoji="💰", style=discord.ButtonStyle.secondary)
    async def btn_balance(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        eco = await self.cog.get_economy(self.guild_id, self.owner_id)
        await interaction.followup.send(embed=info(t("economy.panel_balance_title", self.locale), t("economy.panel_balance_body", self.locale, wallet=_fmt_num(eco["wallet"], self.locale), bank=_fmt_num(eco["bank"], self.locale)), command="balance", author=interaction.user), ephemeral=True)

    @discord.ui.button(label="Inventory", emoji="🎒", style=discord.ButtonStyle.secondary)
    async def btn_inventory(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        inv = await self.cog.get_inventory(self.guild_id, self.owner_id)
        lines = [t("economy.panel_inventory_line", self.locale, item=SELLABLE_ITEMS[k]["name"], qty=q) for k, q in inv.items() if k in SELLABLE_ITEMS]
        await interaction.followup.send(embed=neutral(t("economy.panel_inventory_title", self.locale), "\n".join(lines) or t("economy.panel_inventory_empty_body", self.locale), command="inventory", author=interaction.user), ephemeral=True)


class Economy(commands.Cog, name="Economy"):
    """Persistent economy game: wallet, bank, inventory, gambling, farm and perks."""

    category = "Gelişim ve Ekonomi"
    category_emoji = "💰"

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._locks: dict[int, asyncio.Lock] = {}

    async def _loc(self, obj) -> str:
        """Resolve the effective locale for a ctx/interaction/message."""
        return await _resolve_locale_for(obj, bot=self.bot)

    def _get_lock(self, user_id: int) -> asyncio.Lock:
        if user_id not in self._locks:
            self._locks[user_id] = asyncio.Lock()
        return self._locks[user_id]

    def _release_lock(self, ctx: commands.Context) -> None:
        """Release the lock only if this context actually acquired it (idempotent)."""
        if not getattr(ctx, "_economy_lock_acquired", False):
            return
        ctx._economy_lock_acquired = False
        lock = self._get_lock(ctx.author.id)
        if lock.locked():
            lock.release()

    async def cog_before_invoke(self, ctx: commands.Context) -> None:
        # Defer BEFORE waiting on the lock: a long-running game lock
        # must not make the interaction miss its 3-second reply window.
        if ctx.interaction is not None:
            path = getattr(ctx.command, "qualified_name", "")
            await defer(ctx, ephemeral=path in EPHEMERAL_COMMANDS)
        lock = self._get_lock(ctx.author.id)
        await lock.acquire()
        ctx._economy_lock_acquired = True

    async def cog_after_invoke(self, ctx: commands.Context) -> None:
        self._release_lock(ctx)

    @property
    def db(self):
        return self.bot.db

    # -- SQL helper layer -------------------------------------------------------

    async def _ensure_economy(self, guild_id: int, user_id: int) -> None:
        """Create the default economy row if it does not exist."""
        await self.db.execute(
            "INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)",
            str(user_id), str(guild_id),
        )

    async def _ensure_extras(self, guild_id: int, user_id: int) -> None:
        await self.db.execute(
            "INSERT OR IGNORE INTO economy_extras (user_id, guild_id) VALUES (?, ?)",
            str(user_id), str(guild_id),
        )

    async def get_economy(self, guild_id: int, user_id: int):
        await self._ensure_economy(guild_id, user_id)
        return await self.db.fetchone(
            "SELECT * FROM economy WHERE user_id=? AND guild_id=?",
            str(user_id), str(guild_id),
        )

    async def get_extras(self, guild_id: int, user_id: int):
        await self._ensure_extras(guild_id, user_id)
        return await self.db.fetchone(
            "SELECT * FROM economy_extras WHERE user_id=? AND guild_id=?",
            str(user_id), str(guild_id),
        )

    async def get_inventory(self, guild_id: int, user_id: int) -> dict[str, int]:
        rows = await self.db.fetchall(
            "SELECT item_id, quantity FROM inventory WHERE user_id=? AND guild_id=?",
            str(user_id), str(guild_id),
        )
        return {r["item_id"]: r["quantity"] for r in rows if r["quantity"] > 0}

    async def set_inventory_item(self, guild_id: int, user_id: int, item_id: str, quantity: int) -> None:
        if quantity <= 0:
            await self.db.execute(
                "DELETE FROM inventory WHERE user_id=? AND guild_id=? AND item_id=?",
                str(user_id), str(guild_id), item_id,
            )
        else:
            await self.db.execute(
                """INSERT INTO inventory (user_id, guild_id, item_id, quantity)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(user_id, guild_id, item_id) DO UPDATE SET quantity=excluded.quantity""",
                str(user_id), str(guild_id), item_id, quantity,
            )

    async def add_inventory_item(self, guild_id: int, user_id: int, item_id: str, amount: int = 1) -> None:
        if amount <= 0:
            return
        await self.db.execute(
            """INSERT INTO inventory (user_id, guild_id, item_id, quantity)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, guild_id, item_id) DO UPDATE SET quantity=quantity + excluded.quantity""",
            str(user_id), str(guild_id), item_id, amount,
        )

    async def add_wallet(self, guild_id: int, user_id: int, amount: int) -> None:
        """Shared helper so other cogs (e.g. Fun.trivia) can award coins."""
        await self._ensure_economy(guild_id, user_id)
        await self.db.execute(
            "UPDATE economy SET wallet = wallet + ? WHERE user_id=? AND guild_id=?",
            amount, str(user_id), str(guild_id),
        )

    # -- Shared buy/sell helpers (command + panel use the same SQL path) ---------

    async def execute_buy(self, guild_id: int, user_id: int, esya: str) -> tuple[str, dict]:
        """Buy SQL. Returns (code, data); code: ok|invalid|owned|insufficient."""
        if not esya or esya not in SHOP_ITEMS:
            return "invalid", {}
        eco = await self.get_economy(guild_id, user_id)
        item = SHOP_ITEMS[esya]
        price = item["price"]
        inv = await self.get_inventory(guild_id, user_id)
        if esya in NON_STACKABLE and inv.get(esya, 0) > 0:
            return "owned", {"item": item, "price": price}
        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            price, str(user_id), str(guild_id), price,
        )
        if res.rowcount == 0:
            return "insufficient", {"item": item, "price": price, "wallet": eco["wallet"]}
        if esya in NON_STACKABLE:
            await self.set_inventory_item(guild_id, user_id, esya, 1)
        else:
            await self.add_inventory_item(guild_id, user_id, esya, 1)
        return "ok", {"item": item, "price": price, "wallet_before": eco["wallet"]}

    async def execute_sell(self, guild_id: int, user_id: int, esya: str, adet: str = "1") -> tuple[str, dict]:
        """Sell SQL. Returns (code, data); code: ok|invalid|not_owned|bad_qty|insufficient_qty."""
        if not esya or esya not in SELLABLE_ITEMS:
            return "invalid", {}
        inv = await self.get_inventory(guild_id, user_id)
        owned = inv.get(esya, 0)
        item = SELLABLE_ITEMS[esya]
        if owned <= 0:
            return "not_owned", {"item": item, "owned": owned}
        quantity = self._parse_amount(str(adet), owned)
        if quantity is None or quantity <= 0 or quantity > owned:
            return "bad_qty", {"item": item, "owned": owned}
        earnings = item["value"] * quantity
        res = await self.db.execute(
            "UPDATE inventory SET quantity=quantity-? WHERE user_id=? AND guild_id=? AND item_id=? AND quantity >= ?",
            quantity, str(user_id), str(guild_id), esya, quantity,
        )
        if res.rowcount == 0:
            return "insufficient_qty", {"item": item, "owned": owned}
        await self.add_wallet(guild_id, user_id, earnings)
        return "ok", {"item": item, "quantity": quantity, "earnings": earnings}

    # -- Ban / error handling ----------------------------------------------------

    async def cog_check(self, ctx: commands.Context) -> bool:
        # Side-effect-free gate (FIX-EMU-A2): never send from here.
        # Help's filter_commands runs can_run per command, and can_run
        # swallows CheckFailure -> False, so raising a keyed
        # CommandNotAllowed stays silent during filtering while a real
        # invocation renders exactly one definitive embed via the
        # central error formatter (keyed body + keyed title sibling).
        if ctx.guild is None:
            raise CommandNotAllowed(key="economy.cog_guild_required_body")

        row = await self.db.fetchone(
            "SELECT 1 FROM eco_bans WHERE user_id=?",
            str(ctx.author.id),
        )
        if row:
            raise CommandNotAllowed(key="economy.cog_banned_body")
        return True

    async def cog_command_error(self, ctx: commands.Context, exc: Exception) -> None:
        # Lock release only. User-facing rendering is central
        # (main.on_command_error): discord.py invokes BOTH this handler and
        # the bot handler, so responding here duplicates the embed.
        self._release_lock(ctx)


    # -- on_message (master_crown) -----------------------------------------------

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return

        inv = await self.get_inventory(message.guild.id, message.author.id)
        if inv.get("master_crown", 0) <= 0:
            return

        extras = await self.get_extras(message.guild.id, message.author.id)
        last_time = extras["last_message_time"] or 0.0
        now = time.time()

        if last_time > 0 and (now - last_time) >= 10800:
            loc = await self._loc(message)
            praise_keys = [f"economy.crown_praise_{i}" for i in range(1, 7)]
            praise = t(random.choice(praise_keys), loc, user=message.author.mention)
            try:
                await message.reply(praise)
            except Exception:
                pass

        await self.db.execute(
            "UPDATE economy_extras SET last_message_time=? WHERE user_id=? AND guild_id=?",
            now, str(message.author.id), str(message.guild.id),
        )

    # ── Perk Commands ─────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="perk",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.perk.help"),
    )
    @kumiho_check("public")
    async def perk_group(self, ctx: commands.Context) -> None:
        """Manages purchased economy perks."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        await respond(
            ctx,
            embed=info(
                t("economy.perk_center_title", loc),
                t("economy.perk_center_body", loc),
                fields=[
                    (t("economy.perk_center_color_field", loc), t("economy.perk_center_color_value", loc), False),
                    (t("economy.perk_center_title_field", loc), t("economy.perk_center_title_value", loc), False),
                ],
                command="perk",
            ),
            ephemeral=True,
        )

    @perk_group.command(name="color", description=app_commands.locale_str("cmd.perk-color.help"))
    @app_commands.describe(renk="economy.param_perk_color")
    @kumiho_check("public")
    async def perk_color(self, ctx: commands.Context, renk: str = None) -> None:
        """Changes the color of your top role.

        Usage: `/perk color renk:#ff0000` (prefix: `{prefix}perk color <hex>`)
        """
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not renk:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.perk_color_missing_usage", loc), command="perk color"),
                ephemeral=True,
            )
            return

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("chat_color", 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_perk_required", loc),
                    t("economy.perk_color_required_body", loc),
                    command="perk color",
                ),
                ephemeral=True,
            )
            return

        target_role = None
        for role in ctx.author.roles:
            if role != ctx.guild.default_role and role.position < ctx.guild.me.top_role.position:
                target_role = role
                break

        if not target_role:
            await respond(
                ctx,
                embed=error(
                    t("economy.perk_color_no_role_title", loc),
                    t("economy.perk_color_no_role_body", loc),
                    command="perk color",
                ),
                ephemeral=True,
            )
            return

        try:
            color = discord.Color(int(renk.replace("#", ""), 16))
        except ValueError:
            await respond(
                ctx,
                embed=error(t("economy.perk_color_invalid_title", loc), t("economy.perk_color_invalid_body", loc), command="perk color"),
                ephemeral=True,
            )
            return

        try:
            await target_role.edit(color=color, reason=f"Perk by {ctx.author}")
        except discord.Forbidden:
            await respond(
                ctx,
                embed=error(t("economy.perk_color_forbidden_title", loc), t("economy.perk_color_forbidden_body", loc), command="perk color"),
                ephemeral=True,
            )
            return

        await respond(
            ctx,
            embed=success(
                t("economy.perk_color_success_title", loc),
                t("economy.perk_color_success_body", loc, role=target_role.name, color=renk),
                command="perk color",
            ),
            ephemeral=True,
        )

    @perk_group.command(name="title", description=app_commands.locale_str("cmd.perk-title.help"))
    @app_commands.describe(baslik="economy.param_perk_title")
    @kumiho_check("public")
    async def perk_title(self, ctx: commands.Context, *, baslik: str = None) -> None:
        """Customizes your balance title.

        Usage: `/perk title baslik:<metin>` (prefix: `{prefix}perk title <text>`)
        """
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not baslik:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.perk_title_missing_usage", loc), command="perk title"),
                ephemeral=True,
            )
            return

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("custom_title", 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_perk_required", loc),
                    t("economy.perk_title_required_body", loc),
                    command="perk title",
                ),
                ephemeral=True,
            )
            return

        await self._ensure_extras(ctx.guild.id, ctx.author.id)
        await self.db.execute(
            "UPDATE economy_extras SET custom_title_text=? WHERE user_id=? AND guild_id=?",
            baslik[:50], str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.perk_title_success_title", loc),
                t("economy.perk_title_success_body", loc, title=baslik[:50]),
                command="perk title",
            ),
            ephemeral=True,
        )

    # ── Balance / Deposit / Withdraw ──────────────────────────────────────────

    @commands.hybrid_group(
        name="wallet",
        aliases=["balance", "bal"],
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.wallet.help"),
    )
    @app_commands.describe(kullanici="economy.param_wallet_user")
    @kumiho_check("public")
    async def wallet_group(self, ctx: commands.Context, kullanici: discord.Member = None) -> None:
        """Shows wallet and bank balance."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        kullanici = kullanici or ctx.author
        eco = await self.get_economy(ctx.guild.id, kullanici.id)
        extras = await self.get_extras(ctx.guild.id, kullanici.id)

        wallet, bank = eco["wallet"], eco["bank"]
        custom_title = extras["custom_title_text"]
        title = (
            f"{custom_title} — {kullanici.display_name}"
            if custom_title
            else t("economy.wallet_title", loc, name=kullanici.display_name)
        )

        await respond(
            ctx,
            embed=economy_embed(
                title,
                t("economy.wallet_summary_body", loc, mention=kullanici.mention),
                fields=[
                    (t("economy.field_wallet", loc), f"`{_fmt_num(wallet, loc)}` {t('economy.unit_coin', loc)}", True),
                    (t("economy.field_bank", loc), f"`{_fmt_num(bank, loc)}` {t('economy.unit_coin', loc)}", True),
                    (t("economy.field_total", loc), f"`{_fmt_num(wallet + bank, loc)}` {t('economy.unit_coin', loc)}", False),
                ],
                thumbnail=kullanici.display_avatar.url,
                author=kullanici,
                command="wallet",
            ),
            ephemeral=True,
        )

    @wallet_group.command(
        name="deposit",
        aliases=["dep"],
        description=app_commands.locale_str("cmd.deposit.help"),
    )
    @app_commands.describe(miktar="economy.param_deposit_amount")
    @app_commands.autocomplete(miktar=_ac_amount)
    @kumiho_check("public")
    async def deposit(self, ctx: commands.Context, miktar: str = None) -> None:
        """Deposits money from wallet to bank."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not miktar:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.deposit_missing_usage", loc), command="wallet deposit"),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        wallet = eco["wallet"]

        amount = self._parse_amount(miktar, wallet)
        if amount is None:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_amount", loc), t("economy.invalid_amount_body", loc), command="wallet deposit"),
                ephemeral=True,
            )
            return
        if amount <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_amount", loc), t("economy.deposit_amount_positive", loc), command="wallet deposit"),
                ephemeral=True,
            )
            return

        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-?, bank=bank+? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            amount, amount, str(ctx.author.id), str(ctx.guild.id), amount,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.deposit_insufficient_body", loc, wallet=_fmt_num(wallet, loc)),
                    command="wallet deposit",
                ),
                ephemeral=True,
            )
            return

        await respond(
            ctx,
            embed=success(
                t("economy.deposit_success_title", loc),
                t("economy.deposit_success_body", loc, amount=_fmt_num(amount, loc)),
                fields=[
                    (t("economy.field_bank", loc), f"`{_fmt_num(eco['bank'] + amount, loc)}` {t('economy.unit_coin', loc)}", True),
                    (t("economy.field_wallet", loc), f"`{_fmt_num(wallet - amount, loc)}` {t('economy.unit_coin', loc)}", True),
                ],
                command="wallet deposit",
            ),
            ephemeral=True,
        )

    @wallet_group.command(
        name="withdraw",
        aliases=["with"],
        description=app_commands.locale_str("cmd.withdraw.help"),
    )
    @app_commands.describe(miktar="economy.param_withdraw_amount")
    @app_commands.autocomplete(miktar=_ac_amount)
    @kumiho_check("public")
    async def withdraw(self, ctx: commands.Context, miktar: str = None) -> None:
        """Withdraws money from bank to wallet."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not miktar:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.withdraw_missing_usage", loc), command="wallet withdraw"),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        bank = eco["bank"]

        amount = self._parse_amount(miktar, bank)
        if amount is None:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_amount", loc), t("economy.invalid_amount_body", loc), command="wallet withdraw"),
                ephemeral=True,
            )
            return
        if amount <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_amount", loc), t("economy.withdraw_amount_positive", loc), command="wallet withdraw"),
                ephemeral=True,
            )
            return

        res = await self.db.execute(
            "UPDATE economy SET bank=bank-?, wallet=wallet+? WHERE user_id=? AND guild_id=? AND bank >= ?",
            amount, amount, str(ctx.author.id), str(ctx.guild.id), amount,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.withdraw_insufficient_body", loc, bank=_fmt_num(bank, loc)),
                    command="wallet withdraw",
                ),
                ephemeral=True,
            )
            return

        await respond(
            ctx,
            embed=success(
                t("economy.withdraw_success_title", loc),
                t("economy.withdraw_success_body", loc, amount=_fmt_num(amount, loc)),
                fields=[
                    (t("economy.field_wallet", loc), f"`{_fmt_num(eco['wallet'] + amount, loc)}` {t('economy.unit_coin', loc)}", True),
                    (t("economy.field_bank", loc), f"`{_fmt_num(bank - amount, loc)}` {t('economy.unit_coin', loc)}", True),
                ],
                command="wallet withdraw",
            ),
            ephemeral=True,
        )

    # ── Income Commands ───────────────────────────────────────────────────────

    @commands.hybrid_command(name="daily", description=app_commands.locale_str("cmd.daily.help"))
    @kumiho_check("public")
    async def daily(self, ctx: commands.Context) -> None:
        """Claims your daily reward."""
        await defer(ctx)
        loc = await self._loc(ctx)
        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        now = time.time()
        cd = eco["daily_cooldown"] or 0.0

        if now < cd:
            await respond(
                ctx,
                embed=warning(
                    t("economy.title_cooldown", loc),
                    t("economy.daily_cooldown_body", loc, time=_fmt_cd(cd - now, loc)),
                    command="daily",
                ),
                ephemeral=True,
            )
            return

        reward = random.randint(500, 1000)
        await self.db.execute(
            "UPDATE economy SET wallet=wallet+?, daily_cooldown=? WHERE user_id=? AND guild_id=?",
            reward, now + 86400, str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.daily_success_title", loc),
                t("economy.daily_success_body", loc, amount=_fmt_num(reward, loc)),
                fields=[(t("economy.field_wallet", loc), f"`{_fmt_num(eco['wallet'] + reward, loc)}` {t('economy.unit_coin', loc)}", True)],
                author=ctx.author,
                command="daily",
            ),
        )

    @commands.hybrid_command(name="work", description=app_commands.locale_str("cmd.work.help"))
    @kumiho_check("public")
    async def work(self, ctx: commands.Context) -> None:
        """Earns money by working."""
        await defer(ctx)
        loc = await self._loc(ctx)
        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        now = time.time()
        cd = eco["work_cooldown"] or 0.0

        if now < cd:
            await respond(
                ctx,
                embed=warning(
                    t("economy.title_cooldown", loc),
                    t("economy.work_cooldown_body", loc, time=_fmt_cd(cd - now, loc)),
                    command="work",
                ),
                ephemeral=True,
            )
            return

        jobs = [
            ("economy.work_job_1", 150, 300),
            ("economy.work_job_2", 200, 450),
            ("economy.work_job_3", 100, 200),
            ("economy.work_job_4", 250, 500),
            ("economy.work_job_5", 80, 180),
            ("economy.work_job_6", 300, 600),
            ("economy.work_job_7", 220, 480),
        ]
        job_key, mn, mx = random.choice(jobs)
        job_name = t(job_key, loc)
        payout = random.randint(mn, mx)

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        boost = ""
        if inv.get("lucky_gem", 0) > 0:
            payout = int(payout * 1.25)
            boost += t("economy.work_boost_gem", loc)
        if inv.get("bank_card", 0) > 0:
            payout = int(payout * 1.15)
            boost += t("economy.work_boost_card", loc)

        await self.db.execute(
            "UPDATE economy SET wallet=wallet+?, work_cooldown=? WHERE user_id=? AND guild_id=?",
            payout, now + 1800, str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.work_success_title", loc),
                t("economy.work_success_body", loc, job=job_name, amount=_fmt_num(payout, loc), boost=boost),
                fields=[(t("economy.field_wallet", loc), f"`{_fmt_num(eco['wallet'] + payout, loc)}` {t('economy.unit_coin', loc)}", True)],
                author=ctx.author,
                command="work",
            ),
        )

    @commands.hybrid_group(
        name="earn",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.earn.help"),
    )
    @kumiho_check("public")
    async def earn_group(self, ctx: commands.Context) -> None:
        """Earns coins with small jobs and gathering."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        await respond(
            ctx,
            embed=info(
                t("economy.earn_title", loc),
                t("economy.earn_body", loc),
                fields=[
                    (t("economy.earn_beg_field", loc), t("economy.earn_beg_value", loc), False),
                    (t("economy.earn_crime_field", loc), t("economy.earn_crime_value", loc), False),
                    (t("economy.earn_fish_field", loc), t("economy.earn_fish_value", loc), False),
                    (t("economy.earn_hunt_field", loc), t("economy.earn_hunt_value", loc), False),
                    (t("economy.earn_mine_field", loc), t("economy.earn_mine_value", loc), False),
                ],
                command="earn",
            ),
            ephemeral=True,
        )

    @earn_group.command(name="beg", description=app_commands.locale_str("cmd.beg.help"))
    @kumiho_check("public")
    @commands.cooldown(1, 30.0, commands.BucketType.user)
    async def beg(self, ctx: commands.Context) -> None:
        """Earns a small amount by begging."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if random.random() < 0.60:
            coins = random.randint(15, 80)
            await self.add_wallet(ctx.guild.id, ctx.author.id, coins)
            response_keys = [f"economy.beg_success_{i}" for i in range(1, 5)]
            text = t(random.choice(response_keys), loc, coins=_fmt_num(coins, loc))
            await respond(ctx, embed=success(t("economy.beg_success_title", loc), text, command="earn beg"))
        else:
            response_keys = [f"economy.beg_fail_{i}" for i in range(1, 5)]
            text = t(random.choice(response_keys), loc)
            await respond(ctx, embed=warning(t("economy.beg_fail_title", loc), text, command="earn beg"))

    # ── Gathering ─────────────────────────────────────────────────────────────

    @earn_group.command(name="fish", description=app_commands.locale_str("cmd.fish.help"))
    @kumiho_check("public")
    async def fish(self, ctx: commands.Context) -> None:
        """Goes fishing and adds the catch to inventory."""
        await defer(ctx)
        loc = await self._loc(ctx)
        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("fishing_rod", 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_item_required", loc),
                    t("economy.fish_item_required_body", loc),
                    command="earn fish",
                ),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        now = time.time()
        if now < (eco["fish_cooldown"] or 0.0):
            await respond(
                ctx,
                embed=warning(
                    t("economy.title_cooldown", loc),
                    t("economy.fish_cooldown_body", loc, time=_fmt_cd(eco["fish_cooldown"] - now, loc)),
                    command="earn fish",
                ),
                ephemeral=True,
            )
            return

        fish_types = [
            ("junk_boot", "Junk Boot 👢", 0.15),
            ("common_fish", "Common Fish 🐟", 0.55),
            ("salmon", "Salmon 🐠", 0.22),
            ("golden_bass", "Golden Bass 🐡", 0.08),
        ]
        key, name = self._weighted_choice(fish_types)

        await self.set_inventory_item(ctx.guild.id, ctx.author.id, key, inv.get(key, 0) + 1)
        await self.db.execute(
            "UPDATE economy SET fish_cooldown=? WHERE user_id=? AND guild_id=?",
            now + 120, str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.fish_success_title", loc),
                t("economy.fish_success_body", loc, name=name, key=key),
                author=ctx.author,
                command="earn fish",
            ),
        )

    @earn_group.command(name="hunt", description=app_commands.locale_str("cmd.hunt.help"))
    @kumiho_check("public")
    async def hunt(self, ctx: commands.Context) -> None:
        """Hunts and adds game to inventory."""
        await defer(ctx)
        loc = await self._loc(ctx)
        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("hunting_rifle", 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_item_required", loc),
                    t("economy.hunt_item_required_body", loc),
                    command="earn hunt",
                ),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        now = time.time()
        if now < (eco["hunt_cooldown"] or 0.0):
            await respond(
                ctx,
                embed=warning(
                    t("economy.title_cooldown", loc),
                    t("economy.hunt_cooldown_body", loc, time=_fmt_cd(eco["hunt_cooldown"] - now, loc)),
                    command="earn hunt",
                ),
                ephemeral=True,
            )
            return

        animals = [
            ("rabbit", "Rabbit 🐇", 0.50),
            ("deer", "Deer 🦌", 0.30),
            ("wild_boar", "Wild Boar 🐗", 0.17),
            ("golden_dragon", "Golden Dragon 🐉", 0.03),
        ]
        key, name = self._weighted_choice(animals)

        await self.set_inventory_item(ctx.guild.id, ctx.author.id, key, inv.get(key, 0) + 1)
        await self.db.execute(
            "UPDATE economy SET hunt_cooldown=? WHERE user_id=? AND guild_id=?",
            now + 180, str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.hunt_success_title", loc),
                t("economy.hunt_success_body", loc, name=name, key=key),
                author=ctx.author,
                command="earn hunt",
            ),
        )

    @earn_group.command(name="mine", description="Madencilik yaparak envantere maden ekler.")
    @kumiho_check("public")
    async def mine(self, ctx: commands.Context) -> None:
        """Mines and adds ore to inventory."""
        await defer(ctx)
        loc = await self._loc(ctx)
        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("pickaxe", 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_item_required", loc),
                    t("economy.mine_item_required_body", loc),
                    command="earn mine",
                ),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        now = time.time()
        if now < (eco["mine_cooldown"] or 0.0):
            await respond(
                ctx,
                embed=warning(
                    t("economy.title_cooldown", loc),
                    t("economy.mine_cooldown_body", loc, time=_fmt_cd(eco["mine_cooldown"] - now, loc)),
                    command="earn mine",
                ),
                ephemeral=True,
            )
            return

        ores = [
            ("coal", "Coal Ore 🪨", 0.45),
            ("iron", "Iron Ore 🪙", 0.30),
            ("gold", "Gold Ore 🪙", 0.15),
            ("diamond", "Diamond Gems 💎", 0.08),
            ("emerald", "Emerald Gems 💚", 0.02),
        ]
        key, name = self._weighted_choice(ores)

        await self.set_inventory_item(ctx.guild.id, ctx.author.id, key, inv.get(key, 0) + 1)
        await self.db.execute(
            "UPDATE economy SET mine_cooldown=? WHERE user_id=? AND guild_id=?",
            now + 180, str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.mine_success_title", loc),
                t("economy.mine_success_body", loc, name=name, key=key),
                author=ctx.author,
                command="earn mine",
            ),
        )

    # ── Shop / Inventory ──────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="market",
        aliases=["shop", "store"],
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.market.help"),
    )
    @kumiho_check("public")
    async def market_group(self, ctx: commands.Context) -> None:
        """Lists items in the economy shop."""
        await defer(ctx)
        loc = await self._loc(ctx)
        fields = [
            (
                t("economy.shop_choice_price", loc, name=item["name"], price=_fmt_num(item["price"], loc)),
                f"{t(item['desc_key'], loc)}\n`ID: {key}`",
                False,
            )
            for key, item in SHOP_ITEMS.items()
        ]
        await respond(
            ctx,
            embed=info(
                t("economy.market_title", loc),
                t("economy.market_body", loc),
                fields=fields,
                command="market",
                footer=t("economy.market_footer", loc),
            ),
        )

    @commands.command(name="econpanel", aliases=["marketpanel", "pazar"], description="Opens the button economy panel (buy/sell items).")
    @commands.guild_only()
    @kumiho_check("public")
    async def econpanel(self, ctx: commands.Context) -> None:
        """Opens the button economy panel (buy/sell items)."""
        # Prefix-only: no new hybrid node is added because of the 100 global slash limit.
        loc = await self._loc(ctx)
        view = EconPanelView(self, ctx.author.id, ctx.guild.id, loc=loc)
        await respond(
            ctx,
            embed=info(
                t("economy.econpanel_title", loc),
                t("economy.econpanel_body", loc),
                command="econpanel",
                author=ctx.author,
            ),
            view=view,
            ephemeral=True,
        )

    @market_group.command(name="buy", description=app_commands.locale_str("cmd.buy.help"))

    @app_commands.describe(esya="economy.param_buy_item")
    @app_commands.autocomplete(esya=_ac_shop_item)
    @kumiho_check("public")
    async def buy(self, ctx: commands.Context, esya: str = None) -> None:
        """Buys an item from the shop."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not esya or esya not in SHOP_ITEMS:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_item", loc),
                    t("economy.buy_invalid_body_market", loc),
                    command="market buy",
                ),
                ephemeral=True,
            )
            return

        code, data = await self.execute_buy(ctx.guild.id, ctx.author.id, esya)
        if code == "invalid":
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_item", loc),
                    t("economy.buy_invalid_body_shop", loc),
                    command="buy",
                ),
                ephemeral=True,
            )
            return
        item, price = data["item"], data["price"]
        if code == "owned":
            await respond(
                ctx,
                embed=warning(t("economy.buy_owned_title", loc), t("economy.buy_owned_body", loc, item=item["name"]), command="market buy"),
                ephemeral=True,
            )
            return
        if code == "insufficient":
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.buy_insufficient_body", loc, price=_fmt_num(price, loc), wallet=_fmt_num(data["wallet"], loc)),
                    command="market buy",

                ),
                ephemeral=True,
            )
            return
        eco_wallet = data["wallet_before"]

        await respond(
            ctx,
            embed=success(
                t("economy.buy_success_title", loc),
                t("economy.buy_success_body", loc, item=item["name"]),
                fields=[
                    (t("economy.field_paid", loc), f"`{_fmt_num(price, loc)}` {t('economy.unit_coin', loc)}", True),
                    (t("economy.field_remaining", loc), f"`{_fmt_num(eco_wallet - price, loc)}` {t('economy.unit_coin', loc)}", True),
                ],
                author=ctx.author,
                command="market buy",
            ),
            ephemeral=True,
        )

    @market_group.command(name="sell", description=app_commands.locale_str("cmd.sell.help"))
    @app_commands.describe(esya="economy.param_sell_item", adet="economy.param_sell_qty")
    @app_commands.autocomplete(esya=_ac_sell_item)
    @kumiho_check("public")
    async def sell(self, ctx: commands.Context, esya: str = None, adet: str = "1") -> None:
        """Sells an item from inventory."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not esya or esya not in SELLABLE_ITEMS:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_item", loc),
                    t("economy.sell_invalid_body", loc),
                    command="market sell",
                ),
                ephemeral=True,
            )
            return

        code, data = await self.execute_sell(ctx.guild.id, ctx.author.id, esya, adet)
        if code == "invalid":
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_item", loc),
                    t("economy.sell_invalid_body", loc),
                    command="sell",
                ),
                ephemeral=True,
            )
            return
        item, owned = data["item"], data.get("owned", 0)
        if code == "not_owned":
            await respond(
                ctx,
                embed=error(t("economy.title_no_item", loc), t("economy.sell_not_owned_body", loc, item=item["name"]), command="market sell"),
                ephemeral=True,
            )
            return
        if code == "bad_qty":
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_qty", loc),
                    t("economy.sell_bad_qty_body", loc, owned=owned),
                    command="market sell",
                ),
                ephemeral=True,
            )
            return
        if code == "insufficient_qty":
            await respond(
                ctx,
                embed=error(
                    t("economy.sell_insufficient_qty_title", loc),
                    t("economy.sell_insufficient_qty_body", loc, item=item["name"]),
                    command="market sell",
                ),
                ephemeral=True,
            )
            return
        quantity, earnings = data["quantity"], data["earnings"]
        await respond(
            ctx,
            embed=success(
                t("economy.sell_success_title", loc),
                t("economy.sell_success_body", loc, quantity=quantity, item=item["name"]),
                fields=[(t("economy.field_earnings", loc), f"`{_fmt_num(earnings, loc)}` {t('economy.unit_coin', loc)}", True)],
                author=ctx.author,
                command="market sell",
            ),
            ephemeral=True,
        )

    @commands.hybrid_group(
        name="inventory",
        aliases=["inv"],
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.inventory.help"),
    )
    @app_commands.describe(kullanici="economy.param_inventory_user")
    @kumiho_check("public")
    async def inventory_group(self, ctx: commands.Context, kullanici: discord.Member = None) -> None:
        """Shows your inventory."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        kullanici = kullanici or ctx.author
        inv = await self.get_inventory(ctx.guild.id, kullanici.id)

        lines = []
        for key, quantity in inv.items():
            item = SELLABLE_ITEMS.get(key)
            if item and quantity > 0:
                lines.append(t("economy.panel_inventory_line", loc, item=item["name"], qty=quantity))
        description = "\n".join(lines) or t("economy.inventory_empty_body", loc)

        await respond(
            ctx,
            embed=neutral(
                t("economy.inventory_title", loc, name=kullanici.display_name),
                description,
                thumbnail=kullanici.display_avatar.url,
                author=kullanici,
                command="inventory",
            ),
            ephemeral=True,
        )

    @inventory_group.command(name="use", description=app_commands.locale_str("cmd.inventory-use.help"))
    @app_commands.describe(esya="economy.param_use_item")
    @app_commands.autocomplete(esya=_ac_usable_item)
    @kumiho_check("public")
    async def use(self, ctx: commands.Context, esya: str = None) -> None:
        """Uses a usable item from inventory."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not esya:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.use_missing_usage", loc), command="inventory use"),
                ephemeral=True,
            )
            return

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get(esya, 0) <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_no_item", loc), t("economy.use_not_owned_body", loc, item=esya), command="inventory use"),
                ephemeral=True,
            )
            return

        if esya == "padlock":
            eco = await self.get_economy(ctx.guild.id, ctx.author.id)
            if eco["padlock_active"]:
                await respond(
                    ctx,
                    embed=warning(t("economy.use_padlock_active_title", loc), t("economy.use_padlock_active_body", loc), command="inventory use"),
                    ephemeral=True,
                )
                return
            await self.db.execute(
                "UPDATE economy SET padlock_active=1 WHERE user_id=? AND guild_id=?",
                str(ctx.author.id), str(ctx.guild.id),
            )
            await self.set_inventory_item(ctx.guild.id, ctx.author.id, "padlock", inv["padlock"] - 1)
            await respond(
                ctx,
                embed=success(
                    t("economy.use_padlock_success_title", loc),
                    t("economy.use_padlock_success_body", loc),
                    command="inventory use",
                ),
                ephemeral=True,
            )
            return

        if esya == "scratch_card":
            await self.set_inventory_item(ctx.guild.id, ctx.author.id, "scratch_card", inv["scratch_card"] - 1)
            payout, message = self._scratch_roll(loc)
            await self.add_wallet(ctx.guild.id, ctx.author.id, payout)
            if payout:
                embed = success(t("economy.scratch_title", loc), message, command="inventory use")
            else:
                embed = warning(t("economy.scratch_title", loc), message, command="inventory use")
            await respond(ctx, embed=embed, ephemeral=True)
            return

        await respond(
            ctx,
            embed=error(
                t("economy.use_unusable_title", loc),
                t("economy.use_unusable_body", loc, item=esya),
                command="inventory use",
            ),
            ephemeral=True,
        )

    # ── Gambling ──────────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="gamble",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.gamble.help"),
    )
    @kumiho_check("public")
    async def gamble_group(self, ctx: commands.Context) -> None:
        """Betting games: slots, roulette, blackjack and more."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        await respond(
            ctx,
            embed=info(
                t("economy.gamble_title", loc),
                t("economy.gamble_body", loc),
                fields=[
                    (t("economy.gamble_slots_field", loc), t("economy.gamble_slots_value", loc), False),
                    (t("economy.gamble_coinflip_field", loc), t("economy.gamble_coinflip_value", loc), False),
                    (t("economy.gamble_roulette_field", loc), t("economy.gamble_roulette_value", loc), False),
                    (t("economy.gamble_blackjack_field", loc), t("economy.gamble_blackjack_value", loc), False),
                    (t("economy.gamble_highlow_field", loc), t("economy.gamble_highlow_value", loc), False),
                    (t("economy.gamble_scratch_field", loc), t("economy.gamble_scratch_value", loc), False),
                ],
                command="gamble",
            ),
            ephemeral=True,
        )

    @gamble_group.command(name="slots", description="Slot makinesinde bahis oynar.")
    @app_commands.describe(bahis="economy.param_bet_amount")
    @app_commands.autocomplete(bahis=_ac_bet)
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def slots(self, ctx: commands.Context, bahis: str = None) -> None:
        """Plays the slot machine with a bet."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not bahis:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.slots_missing_usage", loc), command="gamble slots"),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        wallet = eco["wallet"]
        bet_amount = self._parse_amount(bahis, wallet)
        if bet_amount is None or bet_amount <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_bet", loc), t("economy.invalid_bet_body", loc), command="gamble slots"),
                ephemeral=True,
            )
            return

        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            bet_amount, str(ctx.author.id), str(ctx.guild.id), bet_amount,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.deposit_insufficient_body", loc, wallet=_fmt_num(wallet, loc)),
                    command="gamble slots",
                ),
                ephemeral=True,
            )
            return

        embed = info(
            t("economy.slots_title", loc),
            t("economy.slots_spinning", loc),
            command="gamble slots",
        )
        msg = await respond(ctx, embed=embed)
        await asyncio.sleep(0.7)

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        choices = (
            ["🍋", "🍒", "🍊", "🍇", "💎", "💎", "👑", "👑"]
            if inv.get("lucky_gem", 0) > 0
            else ["🍋", "🍒", "🍊", "🍇", "💎", "👑"]
        )
        s1, s2, s3 = random.choice(choices), random.choice(choices), random.choice(choices)

        for step, state in [
            (f"[ {s1} | 🔄 | 🔄 ]", t("economy.slots_reel_1", loc)),
            (f"[ {s1} | {s2} | 🔄 ]", t("economy.slots_reel_2", loc)),
        ]:
            embed.description = f"```\n{step}\n```\n{state}"
            await msg.edit(embed=embed)
            await asyncio.sleep(0.7)

        winnings = 0
        if s1 == s2 == s3:
            multiplier = 5 if s1 == "👑" else 4 if s1 == "💎" else 3
            winnings = bet_amount * multiplier
        elif s1 == s2 or s2 == s3 or s1 == s3:
            winnings = int(bet_amount * 1.5)

        if winnings > 0 and inv.get("clover", 0) > 0:
            winnings = int(winnings * 1.10)

        if winnings > 0:
            await self.db.execute(
                "UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?",
                winnings, str(ctx.author.id), str(ctx.guild.id),
            )

        spin = f"```\n[ {s1} | {s2} | {s3} ]\n```"
        if winnings > 0:
            embed = success(
                t("economy.title_won", loc),
                t("economy.slots_won_body", loc, spin=spin, amount=_fmt_num(winnings, loc)),
                command="gamble slots",
            )
        else:
            embed = error(
                t("economy.title_lost", loc),
                t("economy.slots_lost_body", loc, spin=spin, amount=_fmt_num(bet_amount, loc)),
                command="gamble slots",
            )
        await msg.edit(embed=embed)

    @gamble_group.command(name="gamble", aliases=["cfg"], description=app_commands.locale_str("cmd.gamble-gamble.help"))
    @app_commands.describe(
        secim="economy.param_coinflip_choice",
        bahis="economy.param_bet_amount",
    )
    @app_commands.choices(
        secim=[
            app_commands.Choice(name=app_commands.locale_str("economy.choice_heads"), value="heads"),
            app_commands.Choice(name=app_commands.locale_str("economy.choice_tails"), value="tails"),
        ]
    )
    @app_commands.autocomplete(bahis=_ac_bet)
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def gamble(self, ctx: commands.Context, secim: str = None, bahis: str = None) -> None:
        """Plays heads-or-tails with a bet."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not secim or not bahis:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_missing_param", loc),
                    t("economy.coinflip_missing_usage", loc),
                    command="gamble gamble",
                ),
                ephemeral=True,
            )
            return
        user_choice = secim.strip().lower()
        if user_choice not in ("heads", "tails"):
            await respond(
                ctx,
                embed=error(t("economy.coinflip_invalid_choice_title", loc), t("economy.coinflip_invalid_choice_body", loc), command="gamble gamble"),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        wallet = eco["wallet"]
        bet_amount = self._parse_amount(bahis, wallet)
        if bet_amount is None or bet_amount <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_bet", loc), t("economy.invalid_bet_body", loc), command="gamble gamble"),
                ephemeral=True,
            )
            return

        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            bet_amount, str(ctx.author.id), str(ctx.guild.id), bet_amount,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.deposit_insufficient_body", loc, wallet=_fmt_num(wallet, loc)),
                    command="gamble gamble",
                ),
                ephemeral=True,
            )
            return

        embed = info(t("economy.coinflip_title", loc), t("economy.coinflip_spinning", loc), command="gamble gamble")
        msg = await respond(ctx, embed=embed)
        await asyncio.sleep(1.0)

        flipped = random.choice(("heads", "tails"))
        if user_choice == flipped:
            winnings = bet_amount * 2
            await self.db.execute(
                "UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?",
                winnings, str(ctx.author.id), str(ctx.guild.id),
            )
            embed = success(
                t("economy.title_won", loc),
                t("economy.coinflip_won_body", loc, result=flipped, amount=_fmt_num(winnings, loc)),
                command="gamble gamble",
            )
        else:
            embed = error(
                t("economy.title_lost", loc),
                t("economy.coinflip_lost_body", loc, result=flipped, amount=_fmt_num(bet_amount, loc)),
                command="gamble gamble",
            )
        await msg.edit(embed=embed)

    @gamble_group.command(name="roulette", description="Rulet oynar.")
    @app_commands.describe(
        tahmin="economy.param_roulette_guess",
        bahis="economy.param_bet_amount",
    )
    @app_commands.autocomplete(tahmin=_ac_roulette, bahis=_ac_bet)
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def roulette(self, ctx: commands.Context, tahmin: str = None, bahis: str = None) -> None:
        """Plays roulette."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not tahmin or not bahis:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_missing_param", loc),
                    t("economy.roulette_missing_usage", loc),
                    command="gamble roulette",
                ),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        wallet = eco["wallet"]
        bet_amount = self._parse_amount(bahis, wallet)
        if bet_amount is None or bet_amount <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_bet", loc), t("economy.invalid_bet_body", loc), command="gamble roulette"),
                ephemeral=True,
            )
            return

        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            bet_amount, str(ctx.author.id), str(ctx.guild.id), bet_amount,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.deposit_insufficient_body", loc, wallet=_fmt_num(wallet, loc)),
                    command="gamble roulette",
                ),
                ephemeral=True,
            )
            return

        embed = info(t("economy.roulette_title", loc), t("economy.roulette_spinning", loc), command="gamble roulette")
        msg = await respond(ctx, embed=embed)
        await asyncio.sleep(1.0)

        roll = random.randint(0, 36)
        roll_color = "green" if roll == 0 else ("black" if roll % 2 == 0 else "red")
        tahmin = tahmin.strip().lower()

        win, multiplier = False, 0
        if tahmin == roll_color:
            win, multiplier = True, 3 if roll_color == "green" else 2
        elif tahmin.isdigit() and int(tahmin) == roll:
            win, multiplier = True, 35

        if win:
            winnings = bet_amount * multiplier
            await self.db.execute(
                "UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?",
                winnings, str(ctx.author.id), str(ctx.guild.id),
            )
            embed = success(
                t("economy.title_won", loc),
                t("economy.roulette_won_body", loc, color=roll_color.upper(), number=roll, amount=_fmt_num(winnings, loc)),
                command="gamble roulette",
            )
        else:
            embed = error(
                t("economy.title_lost", loc),
                t("economy.roulette_lost_body", loc, color=roll_color.upper(), number=roll, amount=_fmt_num(bet_amount, loc)),
                command="gamble roulette",
            )
        await msg.edit(embed=embed)

    @gamble_group.command(name="blackjack", aliases=["bj"], description="Blackjack oynar.")
    @app_commands.describe(bahis="economy.param_bet_amount")
    @app_commands.autocomplete(bahis=_ac_bet)
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def blackjack(self, ctx: commands.Context, bahis: str = None) -> None:
        """Plays blackjack."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not bahis:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_missing_param", loc),
                    t("economy.blackjack_missing_usage", loc),
                    command="gamble blackjack",
                ),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        wallet = eco["wallet"]
        bet_amount = self._parse_amount(bahis, wallet)
        if bet_amount is None or bet_amount <= 0:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_bet", loc), t("economy.invalid_bet_body", loc), command="gamble blackjack"),
                ephemeral=True,
            )
            return

        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            bet_amount, str(ctx.author.id), str(ctx.guild.id), bet_amount,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.deposit_insufficient_body", loc, wallet=_fmt_num(wallet, loc)),
                    command="gamble blackjack",
                ),
                ephemeral=True,
            )
            return

        suits = ["♠️", "♥️", "♦️", "♣️"]
        values = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]

        def make_deck():
            return [{"suit": suit, "val": value} for suit in suits for value in values]

        def get_value(hand):
            total, aces = 0, 0
            for card in hand:
                if card["val"] in ("J", "Q", "K"):
                    total += 10
                elif card["val"] == "A":
                    aces += 1
                    total += 11
                else:
                    total += int(card["val"])
            while total > 21 and aces:
                total -= 10
                aces -= 1
            return total

        def fmt(hand, hide=False):
            if hide:
                return f"`[ ? ]` ve `[ {hand[1]['val']}{hand[1]['suit']} ]`"
            return ", ".join(f"`[ {card['val']}{card['suit']} ]`" for card in hand)

        deck = make_deck()
        random.shuffle(deck)
        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]

        if get_value(player_hand) == 21:
            if get_value(dealer_hand) == 21:
                await self.add_wallet(ctx.guild.id, ctx.author.id, bet_amount)
                await respond(
                    ctx,
                    embed=warning(
                        t("economy.blackjack_draw_title", loc),
                        t("economy.blackjack_both_body", loc, amount=_fmt_num(bet_amount, loc)),
                        command="gamble blackjack",
                    ),
                )
                return
            winnings = int(bet_amount * 2.5)
            await self.add_wallet(ctx.guild.id, ctx.author.id, winnings)
            await respond(
                ctx,
                embed=success("Blackjack!", t("economy.blackjack_natural_body", loc, amount=_fmt_num(winnings, loc)), command="gamble blackjack"),
            )
            return

        embed = info(
            t("economy.blackjack_table_title", loc),
            fields=[
                (t("economy.field_your_hand", loc), t("economy.blackjack_hand_value", loc, hand=fmt(player_hand), value=get_value(player_hand)), False),
                (t("economy.field_dealer", loc), fmt(dealer_hand, True), False),
            ],
            command="gamble blackjack",
            footer=t("economy.blackjack_footer", loc),
        )
        msg = await respond(ctx, embed=embed)

        def check(message):
            return (
                message.author.id == ctx.author.id
                and message.channel.id == ctx.channel.id
                and message.content.lower() in ("hit", "h", "stand", "s")
            )

        playing = True
        while playing:
            try:
                answer = await self.bot.wait_for("message", check=check, timeout=30.0)
                if answer.content.lower() in ("hit", "h"):
                    if not deck:
                        deck = make_deck()
                        random.shuffle(deck)
                    player_hand.append(deck.pop())
                    player_value = get_value(player_hand)
                    if player_value > 21:
                        embed = error(
                            t("economy.blackjack_bust_title", loc),
                            t("economy.blackjack_bust_body", loc),
                            fields=[
                                (t("economy.field_your_hand", loc), t("economy.blackjack_hand_value", loc, hand=fmt(player_hand), value=player_value), False),
                                (t("economy.field_dealer", loc), t("economy.blackjack_hand_value", loc, hand=fmt(dealer_hand), value=get_value(dealer_hand)), False),
                            ],
                            command="gamble blackjack",
                        )
                        await msg.edit(embed=embed)
                        return
                    embed.set_field_at(
                        0,
                        name=t("economy.field_your_hand", loc),
                        value=t("economy.blackjack_hand_value", loc, hand=fmt(player_hand), value=player_value),
                        inline=False,
                    )
                    await msg.edit(embed=embed)
                else:
                    playing = False
            except asyncio.TimeoutError:
                playing = False
                await respond(
                    ctx,
                    embed=warning(
                        t("economy.title_timeout", loc),
                        t("economy.blackjack_timeout_body", loc),
                        command="gamble blackjack",
                    ),
                    ephemeral=True,
                )

        dealer_value = get_value(dealer_hand)
        while dealer_value < 17:
            if not deck:
                deck = make_deck()
                random.shuffle(deck)
            dealer_hand.append(deck.pop())
            dealer_value = get_value(dealer_hand)
        player_value = get_value(player_hand)

        if dealer_value > 21:
            winnings = bet_amount * 2
            await self.add_wallet(ctx.guild.id, ctx.author.id, winnings)
            result = success(t("economy.blackjack_dealer_bust_title", loc), t("economy.blackjack_natural_body", loc, amount=_fmt_num(winnings, loc)), command="gamble blackjack")
        elif player_value > dealer_value:
            winnings = bet_amount * 2
            await self.add_wallet(ctx.guild.id, ctx.author.id, winnings)
            result = success(t("economy.title_won", loc), t("economy.blackjack_natural_body", loc, amount=_fmt_num(winnings, loc)), command="gamble blackjack")
        elif player_value < dealer_value:
            result = error(
                t("economy.blackjack_dealer_won_title", loc),
                t("economy.blackjack_lost_body", loc, amount=_fmt_num(bet_amount, loc)),
                command="gamble blackjack",
            )
        else:
            await self.add_wallet(ctx.guild.id, ctx.author.id, bet_amount)
            result = warning(t("economy.blackjack_draw_title", loc), t("economy.blackjack_tie_body", loc), command="gamble blackjack")

        result.add_field(name=t("economy.field_your_hand", loc), value=t("economy.blackjack_hand_value", loc, hand=fmt(player_hand), value=player_value), inline=False)
        result.add_field(name=t("economy.field_dealer", loc), value=t("economy.blackjack_hand_value", loc, hand=fmt(dealer_hand), value=dealer_value), inline=False)
        await msg.edit(embed=result)

    @gamble_group.command(name="highlow", aliases=["hl"], description=app_commands.locale_str("cmd.highlow.help"))
    @app_commands.describe(bahis="economy.param_bet_amount")
    @app_commands.autocomplete(bahis=_ac_bet)
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def highlow(self, ctx: commands.Context, bahis: str = None) -> None:
        """Plays the high-low card game."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not bahis:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_missing_param", loc),
                    t("economy.highlow_missing_usage", loc),
                    command="gamble highlow",
                ),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        wallet = eco["wallet"]
        bet_amount = self._parse_amount(bahis, wallet)
        if bet_amount is None or bet_amount <= 0 or wallet < bet_amount:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_bet", loc),
                    t("economy.highlow_invalid_body", loc),
                    command="gamble highlow",
                ),
                ephemeral=True,
            )
            return

        await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=?",
            bet_amount, str(ctx.author.id), str(ctx.guild.id),
        )

        start = random.randint(10, 90)
        embed = info(
            t("economy.highlow_title", loc),
            t("economy.highlow_body", loc, number=start),
            command="gamble highlow",
        )
        msg = await respond(ctx, embed=embed)

        def check(message):
            return (
                message.author.id == ctx.author.id
                and message.channel.id == ctx.channel.id
                and message.content.lower() in ("higher", "h", "lower", "l")
            )

        try:
            guess_message = await self.bot.wait_for("message", check=check, timeout=20.0)
            guess = guess_message.content.lower()
            next_number = start
            while next_number == start:
                next_number = random.randint(1, 100)

            win = (
                (guess in ("higher", "h") and next_number > start)
                or (guess in ("lower", "l") and next_number < start)
            )
            if win:
                winnings = bet_amount * 2
                await self.add_wallet(ctx.guild.id, ctx.author.id, winnings)
                embed = success(
                    t("economy.highlow_won_title", loc),
                    t("economy.highlow_won_body", loc, number=next_number, amount=_fmt_num(winnings, loc)),
                    command="gamble highlow",
                )
            else:
                embed = error(
                    t("economy.highlow_lost_title", loc),
                    t("economy.highlow_lost_body", loc, number=next_number, amount=_fmt_num(bet_amount, loc)),
                    command="gamble highlow",
                )
        except asyncio.TimeoutError:
            # No guess within the window: the bet is refunded via add_wallet.
            await self.add_wallet(ctx.guild.id, ctx.author.id, bet_amount)
            embed = warning(
                t("economy.title_timeout", loc),
                t("economy.highlow_timeout_body", loc, amount=_fmt_num(bet_amount, loc)),
                command="gamble highlow",
            )

        await msg.edit(embed=embed)

    @earn_group.command(name="crime", description=app_commands.locale_str("cmd.crime.help"))
    @kumiho_check("public")
    @commands.cooldown(1, 2700, commands.BucketType.user)
    async def crime(self, ctx: commands.Context) -> None:
        """Commits a risky crime to earn money."""
        await defer(ctx)
        loc = await self._loc(ctx)
        crimes = [
            ("economy.crime_name_1", 400, 700),
            ("economy.crime_name_2", 500, 800),
            ("economy.crime_name_3", 600, 1000),
            ("economy.crime_name_4", 700, 1200),
        ]
        crime_key, mn, mx = random.choice(crimes)
        name = t(crime_key, loc)

        if random.random() < 0.60:
            payout = random.randint(mn, mx)
            inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
            if inv.get("lucky_gem", 0):
                payout = int(payout * 1.25)
            if inv.get("bank_card", 0):
                payout = int(payout * 1.15)
            await self.add_wallet(ctx.guild.id, ctx.author.id, payout)
            await respond(
                ctx,
                embed=success(
                    t("economy.crime_success_title", loc),
                    t("economy.crime_success_body", loc, crime=name, amount=_fmt_num(payout, loc)),
                    author=ctx.author,
                    command="earn crime",
                ),
            )
        else:
            eco = await self.get_economy(ctx.guild.id, ctx.author.id)
            fine = min(eco["wallet"], random.randint(200, 600))
            await self.db.execute(
                "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=?",
                fine, str(ctx.author.id), str(ctx.guild.id),
            )
            await respond(
                ctx,
                embed=error(
                    t("economy.crime_fail_title", loc),
                    t("economy.crime_fail_body", loc, amount=_fmt_num(fine, loc)),
                    command="earn crime",
                ),
            )

    @gamble_group.command(name="scratch", description=app_commands.locale_str("cmd.scratch.help"))
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def scratch(self, ctx: commands.Context) -> None:
        """Opens a scratch card."""
        await defer(ctx)
        loc = await self._loc(ctx)
        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("scratch_card", 0) <= 0:
            res = await self.db.execute(
                "UPDATE economy SET wallet=wallet-200 WHERE user_id=? AND guild_id=? AND wallet >= 200",
                str(ctx.author.id), str(ctx.guild.id),
            )
            if res.rowcount == 0:
                await respond(
                    ctx,
                    embed=error(
                        t("economy.title_item_required", loc),
                        t("economy.scratch_item_required_body", loc),
                        command="gamble scratch",
                    ),
                    ephemeral=True,
                )
                return

        payout, message = self._scratch_roll(loc)
        await self.add_wallet(ctx.guild.id, ctx.author.id, payout)
        if payout:
            embed = success(t("economy.scratch_title", loc), message, command="gamble scratch")
        else:
            embed = warning(t("economy.scratch_title", loc), message, command="gamble scratch")
        await respond(ctx, embed=embed)

    # ── Rob / Pay ─────────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="social",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.social.help"),
    )
    @kumiho_check("public")
    async def social_group(self, ctx: commands.Context) -> None:
        """Social economy commands: robbery and marriage."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        await respond(
            ctx,
            embed=info(
                t("economy.social_title", loc),
                t("economy.social_body", loc),
                fields=[
                    (t("economy.social_rob_field", loc), t("economy.social_rob_value", loc), False),
                    (t("economy.social_marry_field", loc), t("economy.social_marry_value", loc), False),
                    (t("economy.social_divorce_field", loc), t("economy.social_divorce_value", loc), False),
                ],
                command="social",
            ),
            ephemeral=True,
        )

    @social_group.command(name="rob", aliases=["steal"], description=app_commands.locale_str("cmd.rob.help"))
    @app_commands.describe(kullanici="economy.param_rob_user")
    @kumiho_check("public")
    @commands.cooldown(1, 10.0, commands.BucketType.user)
    async def rob(self, ctx: commands.Context, kullanici: discord.Member = None) -> None:
        """Attempts to rob another member."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not kullanici:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.rob_missing_usage", loc), command="social rob"),
                ephemeral=True,
            )
            return
        if kullanici.id == ctx.author.id:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_target", loc), t("economy.rob_invalid_self_body", loc), command="social rob"),
                ephemeral=True,
            )
            return
        if kullanici.bot:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_target", loc), t("economy.rob_invalid_bot_body", loc), command="social rob"),
                ephemeral=True,
            )
            return

        author_eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        target_eco = await self.get_economy(ctx.guild.id, kullanici.id)
        now = time.time()

        if now < (author_eco["rob_cooldown"] or 0.0):
            await respond(
                ctx,
                embed=warning(
                    t("economy.title_cooldown", loc),
                    t("economy.rob_cooldown_body", loc, time=_fmt_cd(author_eco["rob_cooldown"] - now, loc)),
                    command="social rob",
                ),
                ephemeral=True,
            )
            return
        if author_eco["wallet"] < 100:
            await respond(
                ctx,
                embed=error(t("economy.title_insufficient_balance", loc), t("economy.rob_insufficient_body", loc), command="social rob"),
                ephemeral=True,
            )
            return
        if target_eco["wallet"] < 100:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_target", loc),
                    t("economy.rob_poor_target_body", loc, target=kullanici.mention),
                    command="social rob",
                ),
                ephemeral=True,
            )
            return

        await self.db.execute(
            "UPDATE economy SET rob_cooldown=? WHERE user_id=? AND guild_id=?",
            now + 600, str(ctx.author.id), str(ctx.guild.id),
        )

        if target_eco["padlock_active"]:
            await self.db.execute(
                "UPDATE economy SET padlock_active=0 WHERE user_id=? AND guild_id=?",
                str(kullanici.id), str(ctx.guild.id),
            )
            fine = min(author_eco["wallet"], random.randint(100, 500))
            res = await self.db.execute(
                "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
                fine, str(ctx.author.id), str(ctx.guild.id), fine,
            )
            if res.rowcount > 0:
                await self.add_wallet(ctx.guild.id, kullanici.id, fine)
            await respond(
                ctx,
                embed=warning(
                    t("economy.rob_blocked_title", loc),
                    t("economy.rob_blocked_body", loc, target=kullanici.mention, amount=_fmt_num(fine, loc)),
                    command="social rob",
                ),
            )
            return

        if random.random() < 0.50:
            pct = random.randint(10, 40)
            stolen = max(50, int(target_eco["wallet"] * pct / 100))
            res = await self.db.execute(
                "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
                stolen, str(kullanici.id), str(ctx.guild.id), stolen,
            )
            if res.rowcount > 0:
                await self.add_wallet(ctx.guild.id, ctx.author.id, stolen)
                await respond(
                    ctx,
                    embed=success(
                        t("economy.rob_success_title", loc),
                        t("economy.rob_success_body", loc, target=kullanici.mention, amount=_fmt_num(stolen, loc)),
                        command="social rob",
                    ),
                )
            else:
                await respond(
                    ctx,
                    embed=neutral(
                        t("economy.rob_empty_title", loc),
                        t("economy.rob_empty_body", loc, target=kullanici.mention),
                        command="social rob",
                    ),
                )
        else:
            fine = max(100, int(author_eco["wallet"] * 0.10))
            res = await self.db.execute(
                "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
                fine, str(ctx.author.id), str(ctx.guild.id), fine,
            )
            if res.rowcount > 0:
                await self.add_wallet(ctx.guild.id, kullanici.id, fine)
            await respond(
                ctx,
                embed=error(
                    t("economy.rob_caught_title", loc),
                    t("economy.rob_caught_body", loc, amount=_fmt_num(fine, loc), target=kullanici.mention),
                    command="social rob",
                ),
            )

    @commands.hybrid_command(name="pay", aliases=["give"], description=app_commands.locale_str("cmd.pay.help"))
    @app_commands.describe(kullanici="economy.param_pay_user", miktar="economy.param_pay_amount")
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def pay(self, ctx: commands.Context, kullanici: discord.Member = None, miktar: int = None) -> None:
        """Sends money to another member."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not kullanici or miktar is None:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_missing_param", loc),
                    t("economy.pay_missing_usage", loc),
                    command="pay",
                ),
                ephemeral=True,
            )
            return
        if miktar <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_invalid_amount", loc),
                    t("economy.pay_invalid_amount_body", loc),
                    command="pay",
                ),
                ephemeral=True,
            )
            return
        if kullanici.id == ctx.author.id:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_target", loc), t("economy.pay_invalid_self_body", loc), command="pay"),
                ephemeral=True,
            )
            return
        if kullanici.bot:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_target", loc), t("economy.pay_invalid_bot_body", loc), command="pay"),
                ephemeral=True,
            )
            return

        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            miktar, str(ctx.author.id), str(ctx.guild.id), miktar,
        )
        if res.rowcount == 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.title_insufficient_balance", loc),
                    t("economy.pay_insufficient_body", loc, amount=_fmt_num(miktar, loc), wallet=_fmt_num(eco["wallet"], loc)),
                    command="pay",
                ),
                ephemeral=True,
            )
            return

        await self.add_wallet(ctx.guild.id, kullanici.id, miktar)
        await respond(
            ctx,
            embed=success(
                t("economy.pay_success_title", loc),
                t("economy.pay_success_body", loc, target=kullanici.mention, amount=_fmt_num(miktar, loc)),
                fields=[(t("economy.field_remaining", loc), f"`{_fmt_num(eco['wallet'] - miktar, loc)}` {t('economy.unit_coin', loc)}", True)],
                author=ctx.author,
                command="pay",
            ),
            ephemeral=True,
        )

    # ── Marriage ──────────────────────────────────────────────────────────────

    @social_group.command(name="marry", description=app_commands.locale_str("cmd.marry.help"))
    @app_commands.describe(kullanici="economy.param_marry_user")
    @kumiho_check("public")
    async def marry(self, ctx: commands.Context, kullanici: discord.Member = None) -> None:
        """Proposes marriage to a member."""
        await defer(ctx)
        loc = await self._loc(ctx)
        if not kullanici:
            await respond(
                ctx,
                embed=error(t("economy.title_missing_param", loc), t("economy.marry_missing_usage", loc), command="social marry"),
                ephemeral=True,
            )
            return
        if kullanici.id == ctx.author.id or kullanici.bot:
            await respond(
                ctx,
                embed=error(t("economy.title_invalid_target", loc), t("economy.marry_invalid_target_body", loc), command="social marry"),
                ephemeral=True,
            )
            return

        author_extras = await self.get_extras(ctx.guild.id, ctx.author.id)
        target_extras = await self.get_extras(ctx.guild.id, kullanici.id)

        if author_extras["married_to"]:
            await respond(
                ctx,
                embed=warning(
                    t("economy.marry_already_title", loc),
                    t("economy.marry_already_body", loc),
                    command="social marry",
                ),
                ephemeral=True,
            )
            return
        if target_extras["married_to"]:
            await respond(
                ctx,
                embed=warning(t("economy.marry_target_married_title", loc), t("economy.marry_target_married_body", loc, target=kullanici.mention), command="social marry"),
                ephemeral=True,
            )
            return

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        if inv.get("ring", 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.marry_ring_title", loc),
                    t("economy.marry_ring_body", loc),
                    command="social marry",
                ),
                ephemeral=True,
            )
            return

        await respond(
            ctx,
            embed=info(
                t("economy.marry_proposal_title", loc),
                t("economy.marry_proposal_body", loc, author=ctx.author.mention, target=kullanici.mention),
                command="social marry",
                footer=t("economy.marry_proposal_footer", loc),
            ),
        )

        def check(message):
            return (
                message.author.id == kullanici.id
                and message.channel.id == ctx.channel.id
                and message.content.lower() in ("yes", "no", "evet", "hayır", "hayir")
            )

        try:
            reply = await self.bot.wait_for("message", check=check, timeout=30.0)
            if reply.content.lower() in ("yes", "evet"):
                await self.db.execute(
                    "UPDATE economy_extras SET married_to=? WHERE user_id=? AND guild_id=?",
                    str(kullanici.id), str(ctx.author.id), str(ctx.guild.id),
                )
                await self.db.execute(
                    "UPDATE economy_extras SET married_to=? WHERE user_id=? AND guild_id=?",
                    str(ctx.author.id), str(kullanici.id), str(ctx.guild.id),
                )
                await self.set_inventory_item(ctx.guild.id, ctx.author.id, "ring", inv["ring"] - 1)
                await respond(
                    ctx,
                    embed=success(
                        t("economy.marry_accepted_title", loc),
                        t("economy.marry_accepted_body", loc, author=ctx.author.mention, target=kullanici.mention),
                        command="social marry",
                    ),
                )
            else:
                await respond(
                    ctx,
                    embed=neutral(
                        t("economy.marry_rejected_title", loc),
                        t("economy.marry_rejected_body", loc, target=kullanici.mention),
                        command="social marry",
                    ),
                )
        except asyncio.TimeoutError:
            await respond(
                ctx,
                embed=warning(t("economy.marry_timeout_title", loc), t("economy.marry_timeout_body", loc), command="social marry"),
            )

    @social_group.command(name="divorce", description=app_commands.locale_str("cmd.divorce.help"))
    @kumiho_check("public")
    async def divorce(self, ctx: commands.Context) -> None:
        """Ends your marriage."""
        await defer(ctx)
        loc = await self._loc(ctx)
        extras = await self.get_extras(ctx.guild.id, ctx.author.id)
        partner_id = extras["married_to"]
        if not partner_id:
            await respond(
                ctx,
                embed=error(t("economy.divorce_no_marriage_title", loc), t("economy.divorce_no_marriage_body", loc), command="social divorce"),
                ephemeral=True,
            )
            return

        await self.db.execute(
            "UPDATE economy_extras SET married_to=NULL WHERE user_id=? AND guild_id=?",
            str(ctx.author.id), str(ctx.guild.id),
        )
        await self.db.execute(
            "UPDATE economy_extras SET married_to=NULL WHERE user_id=? AND guild_id=?",
            partner_id, str(ctx.guild.id),
        )
        partner = ctx.guild.get_member(int(partner_id))
        partner_text = partner.mention if partner else f"ID: {partner_id}"
        await respond(
            ctx,
            embed=neutral(
                t("economy.divorce_success_title", loc),
                t("economy.divorce_success_body", loc, partner=partner_text),
                command="social divorce",
            ),
        )

    # ── Profile / Leaderboard / Cooldowns ─────────────────────────────────────

    @wallet_group.command(name="profile", aliases=["prof"], description=app_commands.locale_str("cmd.wallet-profile.help"))
    @app_commands.describe(kullanici="economy.param_profile_user")
    @kumiho_check("public")
    async def profile(self, ctx: commands.Context, kullanici: discord.Member = None) -> None:
        """Shows your economy profile."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        kullanici = kullanici or ctx.author
        eco = await self.get_economy(ctx.guild.id, kullanici.id)
        extras = await self.get_extras(ctx.guild.id, kullanici.id)
        inv = await self.get_inventory(ctx.guild.id, kullanici.id)

        title = extras["custom_title_text"] or t("economy.profile_title", loc, name=kullanici.display_name)
        fields = [
            (t("economy.field_wallet", loc), f"`{_fmt_num(eco['wallet'], loc)}`", True),
            (t("economy.field_bank", loc), f"`{_fmt_num(eco['bank'], loc)}`", True),
            (t("economy.field_net_worth", loc), f"`{_fmt_num(eco['wallet'] + eco['bank'], loc)}` {t('economy.unit_coin', loc)}", False),
        ]
        if extras["married_to"]:
            partner = ctx.guild.get_member(int(extras["married_to"]))
            fields.append((t("economy.field_spouse", loc), partner.mention if partner else extras["married_to"], True))
        else:
            fields.append((t("economy.field_relationship", loc), t("economy.field_single", loc), True))

        fields.append((t("economy.field_shield", loc), t("economy.field_active", loc) if eco["padlock_active"] else t("economy.field_none", loc), True))

        inventory_lines = [
            f"• {SELLABLE_ITEMS[key]['name']} x`{quantity}`"
            for key, quantity in inv.items()
            if quantity > 0 and key in SELLABLE_ITEMS
        ]
        fields.append((t("economy.field_bag", loc), "\n".join(inventory_lines) or t("economy.field_empty", loc), False))

        await respond(
            ctx,
            embed=economy_embed(
                title,
                t("economy.profile_body", loc, mention=kullanici.mention),
                fields=fields,
                thumbnail=kullanici.display_avatar.url,
                author=kullanici,
                command="wallet profile",
            ),
            ephemeral=True,
        )

    @wallet_group.command(
        name="leaderboard",
        aliases=["lb", "richest"],
        description=app_commands.locale_str("cmd.wallet-leaderboard.help"),
    )
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def leaderboard(self, ctx: commands.Context) -> None:
        """Lists the richest members of the server."""
        await defer(ctx)
        loc = await self._loc(ctx)
        rows = await self.db.fetchall(
            "SELECT user_id, wallet, bank FROM economy WHERE guild_id=? ORDER BY (wallet+bank) DESC LIMIT 10",
            str(ctx.guild.id),
        )
        if not rows:
            await respond(
                ctx,
                embed=neutral(
                    t("economy.leaderboard_empty_title", loc),
                        t("economy.leaderboard_empty_body", loc),
                    command="wallet leaderboard",
                ),
            )
            return

        lines = []
        for index, row in enumerate(rows, 1):
            member = ctx.guild.get_member(int(row["user_id"]))
            name = member.mention if member else f"ID: {row['user_id']}"
            net = row["wallet"] + row["bank"]
            lines.append(t("economy.leaderboard_line", loc, index=index, name=name, amount=_fmt_num(net, loc)))

        await respond(
            ctx,
            embed=economy_embed(
                t("economy.leaderboard_title", loc),
                "\n".join(lines),
                command="wallet leaderboard",
                thumbnail=ctx.guild.icon.url if ctx.guild.icon else None,
            ),
        )

    @wallet_group.command(
        name="cooldowns",
        aliases=["cd"],
        description=app_commands.locale_str("cmd.cooldowns.help"),
    )
    @kumiho_check("public")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def cooldowns(self, ctx: commands.Context) -> None:
        """Shows your economy cooldowns."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        eco = await self.get_economy(ctx.guild.id, ctx.author.id)
        now = time.time()
        timer_keys = [
            "economy.cooldown_label_daily",
            "economy.cooldown_label_work",
            "economy.cooldown_label_fish",
            "economy.cooldown_label_hunt",
            "economy.cooldown_label_mine",
            "economy.cooldown_label_rob",
        ]
        cooldown_values = [
            eco["daily_cooldown"] or 0.0,
            eco["work_cooldown"] or 0.0,
            eco["fish_cooldown"] or 0.0,
            eco["hunt_cooldown"] or 0.0,
            eco["mine_cooldown"] or 0.0,
            eco["rob_cooldown"] or 0.0,
        ]
        lines = []
        for label_key, cooldown in zip(timer_keys, cooldown_values):
            label = t(label_key, loc)
            if cooldown > now:
                lines.append(t("economy.cooldown_line_remaining", loc, label=label, time=_fmt_cd(cooldown - now, loc)))
            else:
                lines.append(t("economy.cooldown_line_ready", loc, label=label))

        await respond(
            ctx,
            embed=neutral(
                t("economy.cooldowns_title", loc),
                "\n".join(lines),
                thumbnail=ctx.author.display_avatar.url,
                author=ctx.author,
                command="wallet cooldowns",
            ),
            ephemeral=True,
        )

    # ── Farm ──────────────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="farm",
        invoke_without_command=True,
        description=app_commands.locale_str("cmd.farm.help"),
    )
    @kumiho_check("public")
    async def farm_group(self, ctx: commands.Context) -> None:
        """Manages your virtual farm."""
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        await respond(
            ctx,
            embed=info(
                t("economy.farm_title", loc),
                t("economy.farm_body", loc),
                fields=[
                    (t("economy.farm_plant_field", loc), t("economy.farm_plant_value", loc), False),
                    (t("economy.farm_water_field", loc), t("economy.farm_water_value", loc), False),
                    (t("economy.farm_status_field", loc), t("economy.farm_status_value", loc), False),
                    (t("economy.farm_harvest_field", loc), t("economy.farm_harvest_value", loc), False),
                ],
                command="farm",
            ),
            ephemeral=True,
        )

    @farm_group.command(name="plant", description="Tarlaya tohum eker.")
    @app_commands.describe(urun="economy.param_farm_crop")
    @app_commands.autocomplete(urun=_ac_crop)
    @kumiho_check("public")
    async def farm_plant(self, ctx: commands.Context, urun: str = None) -> None:
        """Plants seeds in your farm.

        Usage: `/farm plant urun:<wheat|carrot|melon>` (prefix: `{prefix}farm plant <wheat|carrot|melon>`)
        """
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        if not urun or urun.lower() not in CROP_GROW_TIMES:
            await respond(
                ctx,
                embed=error(
                    t("economy.farm_invalid_title", loc),
                    t("economy.farm_invalid_body", loc),
                    command="farm plant",
                ),
                ephemeral=True,
            )
            return
        urun = urun.lower()

        extras = await self.get_extras(ctx.guild.id, ctx.author.id)
        if extras["farm_crop"]:
            await respond(
                ctx,
                embed=warning(
                    t("economy.farm_full_title", loc),
                    t("economy.farm_full_body", loc),
                    command="farm plant",
                ),
                ephemeral=True,
            )
            return

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        seed_key = f"{urun}_seeds"
        if inv.get(seed_key, 0) <= 0:
            await respond(
                ctx,
                embed=error(
                    t("economy.farm_no_seed_title", loc),
                    t("economy.farm_no_seed_body", loc, crop=_crop_label(urun, loc)),
                    command="farm plant",
                ),
                ephemeral=True,
            )
            return

        await self.set_inventory_item(ctx.guild.id, ctx.author.id, seed_key, inv[seed_key] - 1)
        await self.db.execute(
            """UPDATE economy_extras
               SET farm_crop=?, farm_time=?, farm_watered=0
               WHERE user_id=? AND guild_id=?""",
            urun, time.time(), str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.farm_plant_success_title", loc),
                t("economy.farm_plant_success_body", loc, crop=_crop_label(urun, loc)),
                command="farm plant",
            ),
            ephemeral=True,
        )

    @farm_group.command(name="water", description=app_commands.locale_str("cmd.farm-water.help"))
    @kumiho_check("public")
    async def farm_water(self, ctx: commands.Context) -> None:
        """Waters your farm.

        Usage: `/farm water` (prefix: `{prefix}farm water`)
        """
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        extras = await self.get_extras(ctx.guild.id, ctx.author.id)
        if not extras["farm_crop"]:
            await respond(
                ctx,
                embed=error(t("economy.farm_empty_title", loc), t("economy.farm_water_empty_body", loc), command="farm water"),
                ephemeral=True,
            )
            return
        if extras["farm_watered"]:
            await respond(
                ctx,
                embed=warning(
                    t("economy.farm_watered_title", loc),
                    t("economy.farm_watered_body", loc),
                    command="farm water",
                ),
                ephemeral=True,
            )
            return

        grow_needed = CROP_GROW_TIMES[extras["farm_crop"]]
        new_farm_time = extras["farm_time"] - (grow_needed // 2)
        await self.db.execute(
            "UPDATE economy_extras SET farm_time=?, farm_watered=1 WHERE user_id=? AND guild_id=?",
            new_farm_time, str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.farm_water_success_title", loc),
                t("economy.farm_water_success_body", loc),
                command="farm water",
            ),
            ephemeral=True,
        )

    @farm_group.command(name="status", description=app_commands.locale_str("cmd.farm-status.help"))
    @kumiho_check("public")
    async def farm_status(self, ctx: commands.Context) -> None:
        """Shows your farm status.

        Usage: `/farm status` (prefix: `{prefix}farm status`)
        """
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        extras = await self.get_extras(ctx.guild.id, ctx.author.id)
        if not extras["farm_crop"]:
            await respond(
                ctx,
                embed=neutral(
                    t("economy.farm_empty_title", loc),
                    t("economy.farm_status_empty_body", loc),
                    command="farm status",
                ),
                ephemeral=True,
            )
            return

        crop = extras["farm_crop"]
        elapsed = time.time() - extras["farm_time"]
        grow_needed = CROP_GROW_TIMES[crop]

        if elapsed >= grow_needed:
            embed = success(
                t("economy.farm_status_title", loc),
                t("economy.farm_status_ready_body", loc, crop=_crop_label(crop, loc)),
                command="farm status",
            )
        else:
            remaining = grow_needed - elapsed
            water = t("economy.farm_watered_state", loc) if extras["farm_watered"] else t("economy.farm_dry_state", loc)
            embed = info(
                t("economy.farm_status_title", loc),
                t("economy.farm_status_growing_body", loc, crop=_crop_label(crop, loc), water=water, time=_fmt_cd(remaining, loc)),
                command="farm status",
            )

        await respond(ctx, embed=embed, ephemeral=True)

    @farm_group.command(name="harvest", description=app_commands.locale_str("cmd.farm-harvest.help"))
    @kumiho_check("public")
    async def farm_harvest(self, ctx: commands.Context) -> None:
        """Harvests ripe crops.

        Usage: `/farm harvest` (prefix: `{prefix}farm harvest`)
        """
        await defer(ctx, ephemeral=True)
        loc = await self._loc(ctx)
        extras = await self.get_extras(ctx.guild.id, ctx.author.id)
        if not extras["farm_crop"]:
            await respond(
                ctx,
                embed=error(t("economy.farm_empty_title", loc), t("economy.farm_harvest_empty_body", loc), command="farm harvest"),
                ephemeral=True,
            )
            return

        crop = extras["farm_crop"]
        elapsed = time.time() - extras["farm_time"]
        if elapsed < CROP_GROW_TIMES[crop]:
            remaining = CROP_GROW_TIMES[crop] - elapsed
            minutes, seconds = divmod(int(remaining), 60)
            await respond(
                ctx,
                embed=warning(
                    t("economy.farm_not_ripe_title", loc),
                    t("economy.farm_not_ripe_body", loc, crop=_crop_label(crop, loc), time=_fmt_cd(remaining, loc)),
                    command="farm harvest",
                ),
                ephemeral=True,
            )
            return

        inv = await self.get_inventory(ctx.guild.id, ctx.author.id)
        await self.set_inventory_item(ctx.guild.id, ctx.author.id, crop, inv.get(crop, 0) + 1)
        await self.db.execute(
            """UPDATE economy_extras
               SET farm_crop=NULL, farm_time=0.0, farm_watered=0
               WHERE user_id=? AND guild_id=?""",
            str(ctx.author.id), str(ctx.guild.id),
        )
        await respond(
            ctx,
            embed=success(
                t("economy.farm_harvest_success_title", loc),
                t("economy.farm_harvest_success_body", loc, crop=_crop_label(crop, loc), crop_key=crop),
                command="farm harvest",
            ),
            ephemeral=True,
        )

    # -- Static helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _parse_int(value: str) -> int | None:
        try:
            return int(str(value).replace(",", "").replace("_", "").strip())
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _parse_amount(value: str, available: int) -> int | None:
        """Parse ``all``, ``half``, ``1k`` and plain numbers (PLAN section 1.5)."""
        if value is None:
            return None
        text = str(value).strip().lower()
        if text in ("all", "tümü", "tum"):
            return int(available)
        if text in ("half", "yarısı", "yarisi", "yarim"):
            return int(available) // 2
        multiplier = 1
        if text.endswith("k"):
            multiplier = 1000
            text = text[:-1]
        parsed = Economy._parse_int(text)
        if parsed is None:
            return None
        return parsed * multiplier

    @staticmethod
    def _weighted_choice(items: list[tuple]) -> tuple[str, str]:
        roll = random.random()
        cumulative = 0.0
        key, name = items[0][0], items[0][1]
        for k, n, chance in items:
            cumulative += chance
            if roll <= cumulative:
                return k, n
        return key, name

    @staticmethod
    def _scratch_roll(locale="tr") -> tuple[int, str]:
        roll = random.random()
        if roll < 0.30:
            return 0, t("economy.scratch_roll_empty", locale)
        if roll < 0.70:
            payout = random.randint(100, 500)
            return payout, t("economy.scratch_roll_win", locale, amount=_fmt_num(payout, locale))
        if roll < 0.95:
            payout = random.randint(800, 2000)
            return payout, t("economy.scratch_roll_rare", locale, amount=_fmt_num(payout, locale))
        return 5000, t("economy.scratch_roll_jackpot", locale, amount=_fmt_num(5000, locale))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Economy(bot))
