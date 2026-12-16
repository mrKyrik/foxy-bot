"""
main.py
-------
Azalea Discord Bot — Main entry point

Startup order:
  1. Set up the logging system (core.logger)
  2. Initialize the databases (core.database)
  3. Load the cogs
  4. Start the bot

Anti-crash:
  Three-layer crash protection via the asyncio event-loop exception
  handler, sys.excepthook and threading.excepthook.
"""

import asyncio
import difflib
import logging
import os
import sys
import threading
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from dotenv import load_dotenv

# Repo root — cog discovery is based on this directory, not the CWD (launching from another directory)
BASE_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Environment variables
# ---------------------------------------------------------------------------
load_dotenv()

TOKEN = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN env variable is not set! Please configure it in .env")
STATUS = os.getenv("STATUS", "f.help")
MY_TWITCH = os.getenv("MY_TWITCH_ACCOUNT", "")
OWNER_IDS_RAW = os.getenv("OWNER_ID", "")
# K-01: global slash sync at startup (disable with 0/false/no, on by default)
AUTO_SYNC_SLASH_COMMANDS = os.getenv("AUTO_SYNC_SLASH_COMMANDS", "1").strip().lower() not in ("0", "false", "no", "off", "")

# ---------------------------------------------------------------------------
# Core infrastructure
# ---------------------------------------------------------------------------
from core.logger import setup_logging
from core.database import Database
from core.onboarding import INVITE_URL, PANEL_URL
from core.i18n import SUPPORTED_LOCALES, has_key, normalize_locale
from core.i18n import t as _t
from core.i18n_store import resolve_locale as _store_resolve_locale

setup_logging()
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Discord intents
# ---------------------------------------------------------------------------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.presences = True
intents.voice_states = True
intents.invites = True

# ---------------------------------------------------------------------------
# Help system — interactive dropdown menu
# ---------------------------------------------------------------------------

_HELP_CATEGORY_KEYS = {
    "Diğer": "help.category_misc",
    "Genel": "help.category_general",
    "Genel Araçlar": "help.category_genel_araclar",
    "Yönetim ve Ayarlar": "help.category_yonetim_ayarlar",
    "Moderasyon": "help.category_moderasyon",
    "Yetkilendirme": "help.category_yetkilendirme",
    "Gelişim ve Ekonomi": "help.category_gelisim_ekonomi",
    "Başvuru ve Formlar": "help.category_basvuru_formlar",
    "Destek ve İletişim": "help.category_destek",
    "Eğlence ve Araçlar": "help.category_eglence_araclar",
    "Özel Ses Odaları": "help.category_ozel_ses",
    "Otomasyon ve Akışlar": "help.category_otomasyon_akis",
}


def _help_category_name(raw, locale=None):
    """Cog kategori adini katalog anahtariyla yerellestir; bilinmeyen aynen."""
    key = _HELP_CATEGORY_KEYS.get(raw)
    if key and (has_key(key, "en") or has_key(key, "tr")):
        return _t(key, locale)
    return raw


def _cmd_parent_name(command):
    """Komutun immediate parent grubunun adi (yoksa None).

    ext.commands dugumlerinde ``.parent`` grup komutudur; app_commands
    ``Command``'larinda da ``.parent`` (Group ya da None) vardir.
    Sahte/test nesnelerinde attributelar yoksa None doner.
    """
    parent = getattr(command, "parent", None)
    if parent is None:
        return None
    return getattr(parent, "name", None) or None


def _cmd_grandparent_name(command):
    """Komutun parent'inin parent'i (iki seviye ust grup adi; yoksa None).

    Ornegin `log mod role` toggles'inda parent=`mod`, grandparent=`log`.
    Sahte/test nesnelerinde attributelar yoksa None doner.
    """
    parent = getattr(command, "parent", None)
    if parent is None:
        return None
    grandparent = getattr(parent, "parent", None)
    if grandparent is None:
        return None
    return getattr(grandparent, "name", None) or None


def _qualified_cmd_name(command):
    """Tam nitelikli komut yolu (`log mod channel`); sahte nesnede parent zincirinden turetilir."""
    qualified = getattr(command, "qualified_name", None)
    if qualified:
        return qualified
    parts = []
    node = command
    while node is not None and getattr(node, "name", None):
        parts.append(node.name)
        node = getattr(node, "parent", None)
    return " ".join(reversed(parts))


def _command_bot(command):
    """Komut nesnesinden bot'a ulasma (cog/binding/_state zinciri); yoksa None."""
    node = command
    seen = set()
    while node is not None and id(node) not in seen:
        seen.add(id(node))
        bot = getattr(node, "bot", None)
        if bot is not None:
            return bot
        cog = getattr(node, "cog", None)
        if cog is not None:
            bot = getattr(cog, "bot", None)
            if bot is not None:
                return bot
        binding = getattr(node, "binding", None)
        if binding is not None:
            bot = getattr(binding, "bot", None)
            if bot is not None:
                return bot
        state = getattr(node, "_state", None)
        if state is not None:
            bot = getattr(state, "client", None) or getattr(state, "bot", None)
            if bot is not None:
                return bot
        node = getattr(node, "parent", None)
    return None


def _leaf_qualified_paths(bot):
    """{leaf_adi: {nitelikli_yollar}} — prefix + slash kayitlarindan (unique'lenir)."""
    paths = {}
    found = []

    def _collect(cmds):
        for cmd in cmds or []:
            found.append(cmd)

    try:
        walker = getattr(bot, "walk_commands", None)
        if callable(walker):
            _collect(list(walker()))
        if not found:
            stack = list(getattr(bot, "commands", None) or [])
            while stack:
                node = stack.pop(0)
                found.append(node)
                stack.extend(getattr(node, "commands", None) or [])
        tree = getattr(bot, "tree", None)
        tree_walker = getattr(tree, "walk_commands", None) if tree is not None else None
        if callable(tree_walker):
            _collect(list(tree_walker()))
    except Exception:
        return {}
    for cmd in found:
        name = getattr(cmd, "name", None)
        if not isinstance(name, str) or not name:
            continue
        qualified = getattr(cmd, "qualified_name", None) or name
        if not isinstance(qualified, str) or not qualified:
            qualified = name
        paths.setdefault(name, set()).add(qualified)
    return paths


def _bare_help_should_skip(command, name, parent_name):
    """UX-R4FIX1 kok onlem: parent'li komutta bare `cmd.{name}.help` adayi,
    leaf adi birden cok nitelikli yolda geciyorsa atlanir.

    Ornek: `form sil` icin bare `cmd.sil.help` aslinda `kanal sil`'in
    anahtari; parent'li anahtar yokken bare baska komutun ozetini basar.
    Istisnalar (bare korunur): komutun kendi description'i bare anahtara
    isaret ediyorsa (kanal sil deseni), leaf tekilse (wallet deposit
    deseni; 81 komut yalniz bare ile yerellesiyor) ya da bot kaydi
    bulunamiyorsa (sahte/test nesneleri — eski davranis).
    """
    if not parent_name or not name or isinstance(command, str):
        return False
    bare_key = f"cmd.{name}.help"
    desc = getattr(command, "description", None)
    desc_message = getattr(desc, "message", desc) if desc is not None else None
    if desc_message == bare_key:
        return False
    bot = _command_bot(command)
    if bot is None:
        return False
    return len(_leaf_qualified_paths(bot).get(name, set())) >= 2


def _cmd_help_key_candidates(name, parent_name=None, grandparent_name=None,
                             skip_bare=False, suffix="help"):
    """Child first: cmd.{grandparent}-{parent}-{name}.<suffix>, then parented
    (cmd.{parent}.{name}.<suffix> / cmd.{parent}-{name}.<suffix>), bare last.

    Grandparented candidate is tried first so nodes like `log warn` do not
    fall to bare `cmd.warn.help` and print another command's summary, and
    `log mod role` vs `db mod role` do not land on the same parented key.
    `skip_bare` applies only when a parent exists (see
    _bare_help_should_skip). The translator passes suffix="desc" to look up
    the short slash-description sibling of each help key in the same order.
    """
    if grandparent_name and parent_name and name:
        yield f"cmd.{grandparent_name}-{parent_name}-{name}.{suffix}"
    if parent_name and name:
        yield f"cmd.{parent_name}.{name}.{suffix}"
        yield f"cmd.{parent_name}-{name}.{suffix}"
    if name and not (parent_name and skip_bare):
        yield f"cmd.{name}.{suffix}"


def _localized_cmd_help(command, locale=None):
    """Localized cmd help summary; None when no key exists (caller falls back to the docstring)."""
    name = getattr(command, "name", None)
    if not name and not isinstance(command, str):
        return None
    if isinstance(command, str):
        name, parent_name, grandparent_name = command, None, None
    else:
        parent_name = _cmd_parent_name(command)
        grandparent_name = _cmd_grandparent_name(command)
    skip_bare = (
        not isinstance(command, str)
        and _bare_help_should_skip(command, name, parent_name)
    )
    for key in _cmd_help_key_candidates(name, parent_name, grandparent_name,
                                        skip_bare=skip_bare):
        if has_key(key, "en") or has_key(key, "tr") or has_key(key, "de"):
            return _t(key, locale)
    return None


def _cmd_help_summary(command, locale=None, fallback_key="help.no_description"):
    """Summary: the parented or bare cmd.*.help key when present, else short_doc / fallback."""
    localized = _localized_cmd_help(command, locale)
    if localized:
        return localized
    return getattr(command, "short_doc", None) or _t(fallback_key, locale)


class HelpPagesView(discord.ui.View):
    def __init__(self, help_command, mapping, locale=None):
        super().__init__(timeout=120)
        self.locale = normalize_locale(locale)
        self.help_command = help_command
        self.mapping = mapping
        self.message = None
        self.current_embeds = []
        self.index = 0

        self.prev_btn = discord.ui.Button(
            label=_t("help.prev", self.locale), style=discord.ButtonStyle.gray, disabled=True
        )
        self.page_btn = discord.ui.Button(
            label=_t("help.page", self.locale, current=1, total=1), style=discord.ButtonStyle.gray, disabled=True
        )
        self.next_btn = discord.ui.Button(
            label=_t("help.next", self.locale), style=discord.ButtonStyle.gray, disabled=True
        )

        self.prev_btn.callback = self.prev_page
        self.next_btn.callback = self.next_page

        self.build_dropdown()

    def build_dropdown(self):
        self.category_mapping = {}
        self.emoji_mapping = {}
        for cog, command_list in self.mapping.items():
            if not command_list:
                continue
            cat_name = getattr(cog, 'category', cog.qualified_name if cog else "General")
            cat_emoji = getattr(cog, 'category_emoji', "📜")
            
            if cat_name not in self.category_mapping:
                self.category_mapping[cat_name] = []
                self.emoji_mapping[cat_name] = cat_emoji
            
            for cmd in command_list:
                if cmd not in self.category_mapping[cat_name]:
                    self.category_mapping[cat_name].append(cmd)

        options = []
        for cat_name, cmd_list in self.category_mapping.items():
            emoji = self.emoji_mapping.get(cat_name, "📜")
            _label = _help_category_name(cat_name, self.locale)
            options.append(
                discord.SelectOption(
                    label=_label,
                    description=_t("help.category_option_description", self.locale, count=len(cmd_list), category=_label),
                    value=cat_name,
                    emoji=emoji,
                )
            )

        self.clear_items()

        select_menu = discord.ui.Select(
            placeholder=_t("help.select_placeholder", self.locale),
            min_values=1,
            max_values=1,
            options=options,
        )
        select_menu.callback = self.help_select_callback
        self.add_item(select_menu)

        self.add_item(self.prev_btn)
        self.add_item(self.page_btn)
        self.add_item(self.next_btn)
        self.add_item(
            discord.ui.Button(
                label=_t("help.invite_button", self.locale),
                emoji="🤖",
                style=discord.ButtonStyle.link,
                url=INVITE_URL,
            )
        )
        self.add_item(
            discord.ui.Button(
                label=_t("panel.button", self.locale),
                emoji="🌐",
                style=discord.ButtonStyle.link,
                url=PANEL_URL,
            )
        )

    def update_buttons(self):
        total_pages = len(self.current_embeds)

        if total_pages <= 1:
            self.prev_btn.disabled = True
            self.next_btn.disabled = True
            self.page_btn.label = _t("help.page", self.locale, current=1, total=max(total_pages, 1))
        else:
            self.prev_btn.disabled = self.index == 0
            self.next_btn.disabled = self.index == total_pages - 1
            self.page_btn.label = _t("help.page", self.locale, current=self.index + 1, total=total_pages)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.help_command.context.author.id:
            await interaction.response.send_message(
                _t("help.only_owner_can_interact", self.locale, mention=self.help_command.context.author.mention),
                ephemeral=True,
            )
            return False
        return True

    async def help_select_callback(self, interaction: discord.Interaction):
        # Send Discord an immediate "I am here" defer — prevents the 3s timeout
        await interaction.response.defer()

        selected_cat_name = interaction.data["values"][0]
        command_list = self.category_mapping.get(selected_cat_name, [])

        try:
            selected_commands = await self.help_command.filter_commands(
                command_list, sort=True
            )
        except Exception:
            selected_commands = list(command_list)

        _cat_label = _help_category_name(selected_cat_name, self.locale)

        self.current_embeds = []
        self.index = 0

        if not selected_commands:
            emoji = self.emoji_mapping.get(selected_cat_name, "📜")
            embed = discord.Embed(
                title=f"{emoji} {_cat_label} {emoji}",
                description=_t("help.no_commands_in_category", self.locale),
                color=discord.Color.red(),
            )
            self.current_embeds.append(embed)
        else:
            chunks = [
                selected_commands[i : i + 6]
                for i in range(0, len(selected_commands), 6)
            ]

            for idx, chunk in enumerate(chunks):
                emoji = self.emoji_mapping.get(selected_cat_name, "📜")
                embed = discord.Embed(
                    title=f"{emoji} {_cat_label} {emoji}",
                    description=_t("help.category_commands_description", self.locale, category=_cat_label),
                    color=discord.Color.blue(),
                )
                embed.set_footer(text=_t("help.footer_hint", self.locale))

                for command in chunk:
                    signature = self.help_command.get_command_signature(command)
                    embed.add_field(
                        name=f"`{signature}`",
                        value=_cmd_help_summary(command, self.locale, fallback_key="help.no_summary"),
                        inline=False,
                    )

                self.current_embeds.append(embed)

        self.update_buttons()
        # After defer(), followup.edit_message is used instead of edit_message
        await interaction.edit_original_response(
            embed=self.current_embeds[self.index], view=self
        )

    async def prev_page(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.index > 0:
            self.index -= 1
        self.update_buttons()
        try:
            await interaction.edit_original_response(
                embed=self.current_embeds[self.index], view=self
            )
        except discord.HTTPException:
            pass

    async def next_page(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.index < len(self.current_embeds) - 1:
            self.index += 1
        self.update_buttons()
        try:
            await interaction.edit_original_response(
                embed=self.current_embeds[self.index], view=self
            )
        except discord.HTTPException:
            pass

    async def on_timeout(self):
        if self.message:
            try:
                await self.message.delete()
            except discord.HTTPException:
                pass


def _closure_values(check):
    """Cell contents of a check predicate (0-tuple for plain functions)."""
    values = []
    for cell in getattr(check, "__closure__", None) or ():
        try:
            values.append(cell.cell_contents)
        except Exception:
            continue
    return values


def _default_permissions_names(command):
    """Flag names set via ``@app_commands.default_permissions`` on a command.

    Sources, in order: the materialized app command, the callback
    attribute the decorator stamps on the plain function (hybrid
    commands only grow ``app_command`` once attached to a tree), and a
    direct ``default_permissions`` attribute. Fake/test objects expose
    none of these and simply yield ``[]``.
    """
    candidates = []
    app_command = getattr(command, "app_command", None)
    if app_command is not None:
        candidates.append(getattr(app_command, "default_permissions", None))
    callback = getattr(command, "callback", None)
    if callback is not None:
        candidates.append(
            getattr(callback, "__discord_app_commands_default_permissions__", None)
        )
    candidates.append(getattr(command, "default_permissions", None))
    for perms in candidates:
        if perms is None:
            continue
        value = getattr(perms, "value", None)
        if isinstance(value, int) and not isinstance(value, bool):
            if not value:
                continue
            try:
                return [name for name, allowed in discord.Permissions(value) if allowed]
            except Exception:
                continue
        if getattr(perms, "administrator", False) is True:
            return ["administrator"]
    return []


def _command_permission_line(command, locale=None):
    """Single permission line for the detail page, or None when open to all.

    Walks the command and its parent chain (discord.py runs parent
    checks too) detecting: ``kumiho_check("owner")``, user-facing
    ``has_permissions`` / ``has_role``, and app_commands
    ``default_permissions``. ``bot_has_permissions`` gates the BOT's own
    permissions, not the user's, and is deliberately not reported.
    """
    perm_names = []
    seen = set()
    current = command
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        callback = getattr(current, "callback", None)
        if getattr(callback, "__kumiho_default_access__", None) == "owner":
            return _t("help.permission_admin_or_owner", locale)
        for check in getattr(current, "checks", None) or ():
            qualname = getattr(check, "__qualname__", "") or ""
            if "kumiho_check" in qualname:
                if "owner" in _closure_values(check):
                    return _t("help.permission_admin_or_owner", locale)
                continue
            if qualname.startswith("has_permissions"):
                for value in _closure_values(check):
                    if isinstance(value, dict):
                        perm_names.extend(k for k, v in value.items() if v)
            elif qualname.startswith("has_role") or qualname.startswith("has_any_role"):
                for value in _closure_values(check):
                    if isinstance(value, (list, tuple)):
                        perm_names.extend(str(v) for v in value)
        for name in _default_permissions_names(current):
            if name not in perm_names:
                perm_names.append(name)
        current = getattr(current, "parent", None)
    if "administrator" in perm_names:
        return _t("help.permission_administrator_only", locale)
    if perm_names:
        return _t(
            "help.permission_required", locale,
            permissions=", ".join(dict.fromkeys(perm_names)),
        )
    return None


async def _record_help_metric(help_obj, kind, key) -> None:
    """Best-effort help hit/miss counter (GAP-G15-P0); never raises."""
    ctx = getattr(help_obj, "context", None)
    bot = getattr(ctx, "bot", None)
    if bot is None or not key:
        return
    from core.intent_metrics import record_intent_metric

    await record_intent_metric(bot, kind, key)


class MyHelp(commands.DefaultHelpCommand):
    """Interactive dropdown help menu."""

    def __init__(self):
        # UX-R3FIX1 (F1-R3/E3-1): show_parameter_descriptions acikken
        # DefaultHelpCommand.get_command_signature yalniz clean_prefix +
        # command.name doner; parent zinciri + parametreler duser
        # (`f.log mod channel` -> `f.channel`). False'da HelpCommand'in
        # imzasi kullanilir: tam parent zinciri + command.signature.
        super().__init__(
            show_parameter_descriptions=False,
            command_attrs={
                "help": "Shows the main command interface or detailed info on a single command.",
                "aliases": ["h"],
            }
        )

    async def command_callback(self, ctx, *, command=None):
        if command:
            parts = command.split()
            # Double-prefix strip: `f.help f.flow` / `/help /flow` must
            # resolve like `f.help flow` (persona S2) — drop a leading
            # clean_prefix / "f." / "/" from the first token only.
            if parts:
                _first = parts[0]
                _prefixes = []
                _cp = getattr(ctx, "clean_prefix", None) if ctx is not None else None
                if _cp:
                    _prefixes.append(str(_cp).strip())
                _prefixes.extend(("f.", "/"))
                for _pfx in _prefixes:
                    if _pfx and _first.startswith(_pfx) and len(_first) > len(_pfx):
                        _first = _first[len(_pfx):]
                        break
                parts[0] = _first
                command = " ".join(parts)

            cog_match = False
            # A real command/alias wins over a cog of the same name:
            # `f.help flows` must open the akis group page, not the
            # Flows cog page that shadows the `flows` alias.
            _get_command = getattr(ctx.bot, "get_command", None)
            if _get_command is None or _get_command(parts[0]) is None:
                for cog_name in ctx.bot.cogs:
                    if cog_name.lower() == parts[0].lower():
                        command = cog_name
                        cog_match = True
                        break

            if not cog_match:
                current_obj = ctx.bot
                resolved_path = []

                for part in parts:
                    if hasattr(current_obj, "get_command"):
                        target_cmd = current_obj.get_command(part)
                        if target_cmd:
                            current_obj = target_cmd
                            resolved_path.append(target_cmd.name)
                        else:
                            break
                    else:
                        break

                # FIX-EMU-A3: only a fully resolved walk is canonicalized
                # (aliases -> real names). An unresolved tail is passed
                # through untouched so discord.py's walk reaches
                # subcommand_not_found (localized) instead of silently
                # truncating to the parent page and dropping the typo.
                if resolved_path and len(resolved_path) == len(parts):
                    command = " ".join(resolved_path)

        return await super().command_callback(ctx, command=command)

    async def _locale(self):
        return await _resolve_ctx_locale(self.context)

    async def command_not_found(self, string, /) -> str:
        # GAP-G15-P0: count the miss (normalized first token only).
        from core.intent_metrics import normalize_help_query

        await _record_help_metric(self, "help_miss", normalize_help_query(string))
        # FIX-EMU-A3: discord.py's default is a fixed English string and
        # leaked into TR/DE/FR help sessions; render the catalog instead.
        return _t(
            "help.command_not_found", await self._locale(), command=string
        )

    async def subcommand_not_found(self, command, string, /) -> str:
        qualified = (
            getattr(command, "qualified_name", None)
            or getattr(command, "name", None)
            or str(command)
        )
        # GAP-G15-P0: count parent path + normalized subcommand token.
        from core.intent_metrics import help_hit_key, normalize_intent_token

        _sub = normalize_intent_token(string)
        _key = f"{help_hit_key(qualified)} {_sub}".strip() if _sub else None
        await _record_help_metric(self, "help_miss", _key)
        return _t(
            "help.subcommand_not_found", await self._locale(),
            command=qualified, subcommand=string,
        )

    async def send_bot_help(self, mapping):
        _loc = await self._locale()
        await _record_help_metric(self, "help_hit", "bot_help")
        valid_mapping = {}

        is_admin_or_owner = False
        ctx = self.context
        if ctx.guild:
            is_admin_or_owner = (
                ctx.author.guild_permissions.administrator
                or ctx.author.id == ctx.guild.owner_id
            )

        is_bot_owner = await ctx.bot.is_owner(ctx.author)
        owners_env = OWNER_IDS_RAW.split(",")
        if str(ctx.author.id) in [o.strip() for o in owners_env if o.strip()]:
            is_bot_owner = True

        has_owner_access = is_admin_or_owner or is_bot_owner

        for cog, cmd_list in mapping.items():
            filtered = await self.filter_commands(cmd_list)
            if filtered:
                cog_name = cog.qualified_name if cog else "General"
                if cog_name == "Owner" and not has_owner_access:
                    continue
                # Store the filtered list so the category option counts
                # match the commands the viewer can actually see (RC-4).
                valid_mapping[cog] = filtered

        emoji = "❓"
        embed_landing = discord.Embed(
            title=_t("help.title", _loc, emoji=emoji),
            description=_t("help.welcome_body", _loc, prefix=self.context.clean_prefix),
            color=discord.Color.blurple(),
        )

        view = HelpPagesView(self, valid_mapping, locale=_loc)
        destination = self.get_destination()
        view.message = await destination.send(embed=embed_landing, view=view)

    async def send_cog_help(self, cog):
        _loc = await self._locale()
        if cog.qualified_name == "Owner":
            is_admin_or_owner = False
            ctx = self.context
            if ctx.guild:
                is_admin_or_owner = (
                    ctx.author.guild_permissions.administrator
                    or ctx.author.id == ctx.guild.owner_id
                )

            is_bot_owner = await ctx.bot.is_owner(ctx.author)
            owners_env = OWNER_IDS_RAW.split(",")
            if str(ctx.author.id) in [o.strip() for o in owners_env if o.strip()]:
                is_bot_owner = True

            has_owner_access = is_admin_or_owner or is_bot_owner
            if not has_owner_access:
                return await self.get_destination().send(
                    _t("help.owner_only_category", await self._locale())
                )

        # GAP-G15-P0: the cog page resolved (past the owner gate above).
        from core.intent_metrics import help_hit_key

        await _record_help_metric(
            self, "help_hit", help_hit_key(getattr(cog, "qualified_name", None))
        )
        filtered = await self.filter_commands(cog.get_commands(), sort=True)

        # RC-4: no visible command left in this category (e.g. every
        # command is permission-gated for this viewer) — send a localized
        # not-available message instead of an empty category embed.
        if not filtered:
            _empty_cat_label = _help_category_name(
                getattr(cog, "category", None) or cog.qualified_name, _loc
            )
            return await self.get_destination().send(
                _t("help.category_not_available", _loc, category=_empty_cat_label)
            )

        emoji = getattr(cog, 'category_emoji', "📜")
        _cat_label = _help_category_name(getattr(cog, "category", None) or cog.qualified_name, _loc)
        embed = discord.Embed(
            title=f"{emoji} {_cat_label} {emoji}",
            description=f"**{cog.description}**" if cog.description else _t("help.no_category_description", _loc),
            color=discord.Color.blue(),
        )

        for command in filtered:
            embed.add_field(
                name=f"`{self.get_command_signature(command)}`",
                value=_cmd_help_summary(command, _loc),
                inline=False,
            )

        await self.get_destination().send(embed=embed)

    async def send_group_help(self, group):
        _loc = await self._locale()
        from core.intent_metrics import help_hit_key

        await _record_help_metric(
            self, "help_hit", help_hit_key(getattr(group, "qualified_name", None))
        )
        filtered = await self.filter_commands(group.commands, sort=True)
        # UX-FIX1/F2: once yerellestirilmis ozet; docstring yalniz anahtarsiz fallback.
        description = (
            _localized_cmd_help(group, _loc)
            or group.help
            or _t("help.group_no_description", _loc)
        )

        emoji = getattr(group.cog, 'category_emoji', "📜") if group.cog else "📜"
        embed = discord.Embed(
            title=f"{emoji} {_qualified_cmd_name(group).upper()} {emoji}",
            description=description,
            color=discord.Color.orange(),
        )
        embed.add_field(
            name=_t("help.group_signature", _loc),
            value=f"```json\n{self.get_command_signature(group)}```",
            inline=False,
        )

        if filtered:
            subcommand_list = ""
            for sub_cmd in filtered:
                subcommand_list += f"`{_qualified_cmd_name(sub_cmd)}` - {_cmd_help_summary(sub_cmd, _loc)}\n"

            embed.add_field(
                name=_t("help.available_subcommands", _loc),
                value=subcommand_list,
                inline=False,
            )

        if group.aliases:
            embed.add_field(
                name=_t("help.shortcut_aliases", _loc),
                value=" ".join(f"`{a}`" for a in group.aliases),
                inline=False,
            )

        embed.set_footer(text=_t("help.group_footer", _loc))
        await self.get_destination().send(embed=embed)

    async def send_command_help(self, command):
        _loc = await self._locale()
        from core.intent_metrics import help_hit_key

        await _record_help_metric(
            self, "help_hit", help_hit_key(getattr(command, "qualified_name", None))
        )
        # UX-FIX1/F2: once yerellestirilmis ozet (parent'li de denenir);
        # docstring yalniz anahtarsiz komutta fallback.
        description = (
            _localized_cmd_help(command, _loc)
            or command.help
            or _cmd_help_summary(command, _loc, fallback_key="help.group_no_description")
        )
        # FIX-EMU-A3: one-line permission note when the command is gated
        # (kumiho owner / has_permissions / default_permissions).
        _perm_line = _command_permission_line(command, _loc)
        if _perm_line:
            description = f"{description}\n\n{_perm_line}" if description else _perm_line

        emoji = getattr(command.cog, 'category_emoji', "📜") if command.cog else "📜"
        embed = discord.Embed(
            title=f"{emoji} {_qualified_cmd_name(command)} {emoji}",
            description=description,
            color=discord.Color.green(),
        )
        embed.add_field(
            name=_t("help.syntax_format", _loc),
            value=f"```\n{self.get_command_signature(command)}```\n{_t('help.syntax_legend', _loc)}",
            inline=False,
        )
        embed.set_footer(text=_t("help.command_footer", _loc))

        if command.aliases:
            embed.add_field(
                name=_t("help.shortcut_aliases", _loc),
                value=" ".join(f"`{a}`" for a in command.aliases),
                inline=False,
            )

        await self.get_destination().send(embed=embed)


# --- /help slash entry (FINAL5-G6) -------------------------------------------
# The built-in prefix help command cannot coexist with a hybrid `help`
# (CommandRegistrationError), so load_cogs replaces it with a cog-less
# hybrid command that drives the existing MyHelp panel flow unchanged.
# Cog-less keeps `help` in the General group of the help mapping, and
# registering inside load_cogs' overflow-wrapped window means /help
# competes for global slots exactly like every cog command.

class _EphemeralHelpDestination:
    """Help destination: ephemeral followup on slash, plain send on prefix."""

    def __init__(self, ctx: commands.Context):
        self.ctx = ctx

    async def send(self, content=None, **kwargs):
        if content is not None:
            kwargs["content"] = content
        interaction = getattr(self.ctx, "interaction", None)
        if interaction is not None:
            return await interaction.followup.send(ephemeral=True, **kwargs)
        return await self.ctx.send(**kwargs)


@app_commands.describe(command=app_commands.locale_str("help.param_command"))
async def _help_slash_callback(ctx: commands.Context, *, command: str = None) -> None:
    """Open the interactive MyHelp panel (slash) or the same panel (prefix)."""
    await ctx.defer(ephemeral=True)
    help_cmd = MyHelp()
    help_cmd.context = ctx
    help_cmd.get_destination = lambda: _EphemeralHelpDestination(ctx)
    # FIX-R2-A4: keyword-only (rest) so prefix `f.help kayit uyari-sil`
    # passes the full remainder; a positional str consumed only "kayit"
    # and the leaf token was dropped (group page instead of leaf detail).
    # Slash still exposes one `command` option (verified). Empty rest
    # (bare f.help) normalizes to None so the bot-help panel opens.
    normalized = (command or "").strip() or None
    await help_cmd.command_callback(ctx, command=normalized)


def register_help_slash_command(target_bot: commands.Bot) -> bool:
    """Replace the built-in prefix help command with hybrid /help. Idempotent."""
    existing = target_bot.get_command("help")
    if isinstance(existing, commands.HybridCommand):
        return False
    if existing is not None:
        target_bot.remove_command("help")
    target_bot.add_command(commands.HybridCommand(
        _help_slash_callback,
        name="help",
        aliases=["h"],
        description=app_commands.locale_str("cmd.help.help"),
    ))
    return True


# ---------------------------------------------------------------------------
# i18n helpers (I18N-S2): locale resolution + Discord Translator bridge
# ---------------------------------------------------------------------------

def _supported_locale_code(raw):
    """interaction.locale -> supported primary-language code; None when unsupported."""
    if raw is None:
        return None
    value = getattr(raw, "value", raw)
    code = str(value).strip().lower().replace("_", "-").split("-", 1)[0].strip()
    return code if code in SUPPORTED_LOCALES else None


async def _resolve_ctx_locale(ctx_or_interaction) -> str:
    """Resolve the effective locale from a Context/Interaction.

    Without a DB (unit-test fakes, bot not up yet) the legacy surface
    behavior is kept: "tr". With a DB the chain lives in i18n_store
    (user > guild > en; interaction auto-record attempt on slash).
    """
    obj = ctx_or_interaction
    interaction = obj if isinstance(obj, discord.Interaction) else getattr(obj, "interaction", None)
    bot_obj = getattr(obj, "bot", None) or getattr(obj, "client", None) or interaction and getattr(interaction, "client", None)
    db = getattr(bot_obj, "db", None) if bot_obj is not None else None
    if db is None:
        return "tr"
    # Fake/MagicMock db objects (auto-attr) do not behave like a real DB;
    # without an async get_user_locale the legacy "tr" is kept.
    import inspect as _inspect

    getter = getattr(db, "get_user_locale", None)
    if getter is None or not _inspect.iscoroutinefunction(getter):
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
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


_NAME_CONTEXTS = frozenset({"command_name", "group_name", "parameter_name", "choice_name"})


def _fit_slash_description(text: str) -> str:
    """Discord slash descriptions/localizations must be 1-100 chars.

    Locale help strings (cmd.*.help) can exceed that; Discord rejects the
    whole sync payload (50035) if any localization is too long, so every
    translated description is capped here. Help pages use the full strings.
    """
    if len(text) <= 100:
        return text
    return text[:97].rstrip() + "…"


def _slash_desc_candidates(message: str) -> list[str]:
    """Ordered catalog keys for a slash description string, short key first.

    A ``cmd.*.help`` key prefers its ``cmd.*.desc`` sibling (a complete
    sentence of at most 90 chars, written for every help key that exceeds
    Discord's 100-char slash limit in some locale). A parameter key
    (containing ``param``) prefers its ``<key>_desc`` sibling leaf, since
    the original parameter key is a plain string leaf and cannot gain a
    nested ``.desc`` child. Every other key is tried as-is only.
    """
    if message.endswith(".help"):
        return [message[:-len(".help")] + ".desc", message]
    if message.endswith(".desc"):
        return [message]
    if "param" in message:
        return [message + "_desc", message]
    return [message]


def _key_in_any_locale(key: str) -> bool:
    return any(has_key(key, loc) for loc in SUPPORTED_LOCALES)


class KumihoTranslator(app_commands.Translator):
    """discord.py Translator bridge: command NAMES are never translated.

    In name contexts the string is returned as-is. In description
    contexts, a dotted catalog key (e.g. "cmd.ping.help") or the
    command's `cmd.<name>.help` key is translated; otherwise None
    (Discord keeps the original text). Slash descriptions prefer the
    short `cmd.<name>.desc` sibling (see _slash_desc_candidates) so the
    100-char cap in _fit_slash_description is only a safety net, never
    the normal path.
    """

    async def translate(self, string, locale, context):
        message = getattr(string, "message", string)
        location = getattr(context, "location", None)
        loc_name = getattr(location, "name", None) or str(location)
        if loc_name in _NAME_CONTEXTS:
            return message
        # Dotted catalog key passed directly, e.g. locale_str("cmd.ping.help")
        if "." in message and all(part for part in message.split(".")):
            for candidate in _slash_desc_candidates(message):
                if _key_in_any_locale(candidate):
                    return _fit_slash_description(_t(candidate, locale))
        ctx_obj = getattr(context, "data", None)
        if ctx_obj is None:
            ctx_obj = getattr(context, "context", None)
        cmd_name = getattr(ctx_obj, "name", None)
        if cmd_name:
            # UX-FIX1/F1 + CONF-2: parented keys first
            # (cmd.{parent}.{name}.help / cmd.{parent}-{name}.help), else
            # the bare cmd.{name}.help. For each stem in that order the
            # short .desc sibling wins over .help, so a parented stem
            # never loses to a bare .desc of another command.
            parent_name = _cmd_parent_name(ctx_obj)
            grandparent_name = _cmd_grandparent_name(ctx_obj)
            skip_bare = _bare_help_should_skip(ctx_obj, cmd_name, parent_name)
            for key in _cmd_help_key_candidates(cmd_name, parent_name, grandparent_name,
                                                skip_bare=skip_bare):
                desc_key = key[:-len(".help")] + ".desc"
                for candidate in (desc_key, key):
                    if _key_in_any_locale(candidate):
                        return _fit_slash_description(_t(candidate, locale))
        return None


async def _attach_translator(tree, translator):
    """Translator'i surum-uyumlu yoldan baglar ve baglanan nesneyi doner.

    discord.py >= 2.0 (local + server: 2.7.1): ``CommandTree.translator``
    is a read-only property (no setter); the correct API is
    ``await tree.set_translator(...)``. On other/older tree surfaces, in
    order: ``add_translator`` (when present), plain attribute assignment
    (setter property / plain field), and finally the private
    ``_state._translator`` (2.7 layout) or ``_translator`` field. When
    none work, raises; the caller logs it as a real failure.
    """
    import inspect as _inspect

    async def _maybe_await(result):
        if _inspect.isawaitable(result):
            await result

    setter = getattr(tree, "set_translator", None)
    if callable(setter):
        try:
            await _maybe_await(setter(translator))
            return translator
        except (AttributeError, TypeError):
            pass  # signature mismatch: fall through to the alternatives below

    adder = getattr(tree, "add_translator", None)
    if callable(adder):
        try:
            await _maybe_await(adder(translator))
            return translator
        except (AttributeError, TypeError):
            pass

    try:
        tree.translator = translator
        return translator
    except (AttributeError, TypeError):
        pass

    state = getattr(tree, "_state", None)
    if state is not None and hasattr(state, "_translator"):
        state._translator = translator
        return translator
    if hasattr(tree, "_translator"):
        tree._translator = translator
        return translator
    raise AttributeError(
        "translator could not be attached: no set_translator/add_translator, "
        "translator is read-only and no private field found"
    )


# ---------------------------------------------------------------------------
# Bot instance
# ---------------------------------------------------------------------------
class KumihoBot(commands.Bot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # on_ready guard (P1-1): see on_ready below.
        self._ready_done: bool = False
        # Hybrid commands moved to guild scope when the Discord global
        # slash limit (100) is exceeded (FINAL-3); see load_cogs + on_ready.
        self._slash_overflow: list = []

    async def setup_hook(self) -> None:
        log.info("Running setup_hook to register persistent views...")
        try:
            from Commands.tickets import TicketOpenView, TicketCloseView, TicketConfirmCloseView
            self.add_view(TicketOpenView(None))
            self.add_view(TicketCloseView(None))
            self.add_view(TicketConfirmCloseView(None))
            log.info("Registered Ticket Views.")
        except Exception as e:
            log.error("Failed to register ticket views: %s", e)

        try:
            from Commands.private_voice import PrivateVoiceView, AdminVoicePanelView
            self.add_view(PrivateVoiceView())
            self.add_view(AdminVoicePanelView())
            log.info("Registered Private Voice Views.")
        except Exception as e:
            log.error("Failed to register private voice views: %s", e)
            
        try:
            from Commands.forms import AdminReviewView, DynamicFormTriggerButton, DynamicFormRoleSelect
            self.add_view(AdminReviewView(self))
            self.add_dynamic_items(DynamicFormTriggerButton)
            self.add_dynamic_items(DynamicFormRoleSelect)
            log.info("Registered Form Views & Dynamic Items.")
        except Exception as e:
            log.error("Failed to register form views: %s", e)

        try:
            from Commands.role_menus import RoleMenuButtonItem, RoleMenuSelectItem
            self.add_dynamic_items(RoleMenuSelectItem)
            self.add_dynamic_items(RoleMenuButtonItem)
            log.info("Registered Role Menu Dynamic Items.")
        except Exception as e:
            log.error("Failed to register role menu dynamic items: %s", e)

        # I18N-S2: the Translator is attached BEFORE sync (descriptions sync
        # localized; command names are never translated by the Translator).
        # discord.py's translator property has no setter; _attach_translator
        # uses the version-compatible path (set_translator etc.). The success
        # log is written only once attaching really completed; a failure is
        # logged as a real failure and sync continues without a translator
        # (legacy behavior).
        try:
            await _attach_translator(self.tree, KumihoTranslator())
            log.info("Translator attached (tree.set_translator).")
        except Exception as e:
            log.error("Translator could not be attached: %s", e)

        # Sync slash commands to Discord (hybrid commands are invisible in
        # the Discord UI without this step).
        try:
            synced = await self.tree.sync()
            log.info("Slash commands synced: %d commands", len(synced))
        except Exception as e:
            log.error("Slash command sync failed: %s", e)

bot_owner_ids = {int(x.strip()) for x in OWNER_IDS_RAW.split(",") if x.strip().isdigit()}


def _command_prefix(bot_inst, message):
    """Resolve command prefixes, mention forms first.

    The mention-plus-``f.`` variants (``"<@bot> f."``) must precede the
    plain mention variants (``"<@bot> "``): discord.py takes the first
    prefix that matches, so a plain mention first would parse
    ``"@bot f.help"`` as the (unknown) command ``"f.help"`` instead of
    ``"help"``. When the bot user is not known yet (before login),
    fall back to the plain ``"f."`` prefix instead of raising.
    """
    user = getattr(bot_inst, "user", None)
    if user is None:
        return ["f."]
    bot_id = user.id
    return [
        f"<@{bot_id}> f.",
        f"<@!{bot_id}> f.",
        f"<@{bot_id}> ",
        f"<@!{bot_id}> ",
        "f.",
    ]


bot = KumihoBot(
    # DEC-D1 + CONF-1: the bot also answers when mentioned ("@Kumiho ping"
    # and "@Kumiho f.ping"); the "f." prefix stays exactly as before.
    # Unknown mention commands fall through the existing
    # CommandNotFound error path.
    command_prefix=_command_prefix,
    intents=intents,
    help_command=MyHelp(),
    owner_ids=bot_owner_ids if bot_owner_ids else None,
)


# ---------------------------------------------------------------------------
# Cog loader
# ---------------------------------------------------------------------------
async def load_cogs() -> None:
    """
    Loads every .py file under Commands/ and Events/ as a cog.
    The Administration subpackage loads first (deterministic order).

    FINAL-3 (Discord 100 global slash limit): the total number of
    top-level slash commands exceeds 100; overflowing hybrid commands
    are caught while loading cogs and parked in `bot._slash_overflow`
    to be moved to guild scope (prefix paths are unaffected; guild
    registration + sync happens in on_ready).
    """
    _orig_tree_add = bot.tree.add_command

    def _add_to_global_or_overflow(command, *args, **kwargs):
        try:
            return _orig_tree_add(command, *args, **kwargs)
        except discord.app_commands.CommandLimitReached:
            root = getattr(command, "root_parent", None) or command
            if root not in bot._slash_overflow:
                bot._slash_overflow.append(root)
                log.warning(
                    "Global slash limit (100) reached; command moved to guild scope: /%s",
                    root.name,
                )
            return None

    bot.tree.add_command = _add_to_global_or_overflow
    try:
        # /help (FINAL5-G6): hybrid replacement for the built-in help
        # command, registered inside the overflow window on purpose.
        if register_help_slash_command(bot):
            log.info("Hybrid /help komutu kaydedildi (built-in help yerine).")
        await _load_cog_extensions()
        # FINAL5-G6 alias collision: the /owner group (above) takes the
        # `owner` name, but Utils.owners carries prefix alias "owner", so
        # the Utils extension fails with CommandRegistrationError. The
        # loader re-execs utils.py fresh, so an import-time strip cannot
        # help there; strip the one alias on a freshly imported module
        # and run its setup() directly (once, overflow window still on).
        if "Utils" not in bot.cogs:
            try:
                import importlib

                utils_module = importlib.import_module("Commands.utils")
                owners_cmd = utils_module.Utils.owners
                aliases = list(getattr(owners_cmd, "aliases", []) or [])
                if "owner" in aliases:
                    owners_cmd.aliases = [a for a in aliases if a != "owner"]
                    orig_kwargs = getattr(owners_cmd, "__original_kwargs__", None)
                    if isinstance(orig_kwargs, dict) and orig_kwargs.get("aliases"):
                        orig_kwargs["aliases"] = [a for a in orig_kwargs["aliases"] if a != "owner"]
                    await utils_module.setup(bot)
                    log.info("Utils cog loaded after removing colliding 'owner' alias (FINAL5-G6).")
            except Exception:
                log.exception("Utils cog alias-collision retry failed (FINAL5-G6)")
    finally:
        bot.tree.add_command = _orig_tree_add
    if bot._slash_overflow:
        log.warning(
            "FINAL-3: %d slash commands moved to guild scope (global limit 100): %s",
            len(bot._slash_overflow),
            ", ".join("/" + c.name for c in bot._slash_overflow),
        )


async def _load_cog_extensions() -> None:
    # Commands/ — flat .py files
    # Note: legacy Commands/moderation.py was replaced by administration/moderation.py
    _SKIP = {"moderation"}  # legacy modular cogs — would clash with administration/

    # Administration first (moderation/permissions core slashes stay global)
    admin_dir = BASE_DIR / "Commands" / "administration"
    if os.path.isdir(admin_dir):
        for filename in sorted(os.listdir(admin_dir)):
            if filename.endswith(".py") and not filename.startswith("_"):
                module = filename[:-3]
                try:
                    await bot.load_extension(f"Commands.administration.{module}")
                    log.debug("Cog loaded: Commands.administration.%s", module)
                except Exception as e:
                    log.error(
                        "Cog could not be loaded: Commands.administration.%s — %s", module, e
                    )

    for filename in sorted(os.listdir(BASE_DIR / "Commands")):
        if filename.endswith(".py") and not filename.startswith("_"):
            module = filename[:-3]
            if module in _SKIP:
                log.debug("Cog skipped (legacy): Commands.%s", module)
                continue
            try:
                await bot.load_extension(f"Commands.{module}")
                log.debug("Cog loaded: Commands.%s", module)
            except Exception as e:
                log.error("Cog could not be loaded: Commands.%s — %s", module, e)

    # Events/
    for filename in sorted(os.listdir(BASE_DIR / "Events")):
        if filename.endswith(".py") and not filename.startswith("_"):
            try:
                await bot.load_extension(f"Events.{filename[:-3]}")
                log.debug("Cog loaded: Events.%s", filename[:-3])
            except Exception as e:
                log.error("Cog could not be loaded: Events.%s — %s", filename[:-3], e)


async def _update_bot_commands_registry(db, commands) -> int:
    """Refresh the Web API command registry; return the number of rows written.

    Oracle has no ``CREATE TABLE IF NOT EXISTS``; when the table exists,
    CREATE raises ORA-00955 ("name is already used"). That error is
    swallowed here so the DELETE/INSERT steps still run when the table
    already exists (otherwise, after the first successful install, the
    registry would never update on later startups). DELETE has its own
    try; on failure the INSERTs are skipped and 0 is returned, so no
    duplicate rows appear next to the old ones.
    """
    # 1) Table (create when missing) — separate try swallowing ORA-00955.
    try:
        await db.execute("""CREATE TABLE IF NOT EXISTS bot_commands_registry (
            command_name VARCHAR2(255) PRIMARY KEY,
            category VARCHAR2(255),
            description VARCHAR2(4000),
            default_access VARCHAR2(50)
        )""")
    except Exception as e:
        msg = str(e)
        if "00955" in msg or "already exists" in msg.lower():
            log.debug("bot_commands_registry already exists (ORA-00955 swallowed)")
        else:
            log.warning("bot_commands_registry CREATE failed, continuing: %s", e)

    # 2) Backward-compatibility column — silently pass when already present.
    try:
        await db.execute("ALTER TABLE bot_commands_registry ADD default_access VARCHAR2(50) DEFAULT 'public'")
    except Exception:
        pass

    # 3) Clear old rows (separate try; on failure do not proceed to INSERT).
    try:
        await db.execute("DELETE FROM bot_commands_registry")
    except Exception:
        log.exception("bot_commands_registry DELETE failed; skipping the INSERT step")
        return 0

    # 4) Write the current commands.
    inserted = 0
    try:
        for cmd in commands:
            if cmd.hidden:
                continue
            _cat = getattr(cmd.cog, "category", None) if cmd.cog else None
            category = _cat if _cat else _t("help.category_misc", "tr")
            desc = cmd.short_doc or _t("help.no_description", "tr")
            default_access = getattr(cmd.callback, "__kumiho_default_access__", "public")
            await db.execute(
                "INSERT INTO bot_commands_registry (command_name, category, description, default_access) VALUES (?, ?, ?, ?)",
                cmd.qualified_name, category, desc, default_access,
            )
            inserted += 1
    except Exception:
        log.exception("Error during bot_commands_registry INSERT (%d rows written)", inserted)
    return inserted


# ---------------------------------------------------------------------------
# Bot events
# ---------------------------------------------------------------------------
def _channel_type_value(channel):
    """Discord channel type as int for channel_cache, or None when unknown."""
    ctype = getattr(channel, "type", None)
    value = getattr(ctype, "value", ctype)
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None
async def _ensure_log_settings_row(db, guild_id) -> None:
    """Best-effort ``db.ensure_log_settings_row`` (see core/database.py).

    Tolerates DB stand-ins without the method (older fakes) and sync
    return values; the real Database method itself swallows SQL errors.
    """
    import inspect

    ensure = getattr(db, "ensure_log_settings_row", None)
    if not callable(ensure):
        return
    result = ensure(str(guild_id))
    if inspect.isawaitable(result):
        await result


@bot.event
async def on_ready():
    # discord.py 2.x on_ready'i her READY/reconnect'te tetikler; agir
    # senkronizasyon (cache sync, owner DM, komut registry) ilk READY'de
    # bir kez yapilir, sonrakilerde DB yazimi/DM olmadan donulur.
    # Check+set arasinda await yok -> eszamanli READY yarisi olusmaz.
    if bot._ready_done:
        log.debug("on_ready tekrar tetiklendi (reconnect); senkronizasyon atlandi.")
        return
    bot._ready_done = True

    local_status = f"{STATUS} | in {len(bot.guilds)} servers"

    log.info("=" * 40)
    log.info("Bot ready: %s", bot.user.name)
    log.info("Guild count: %d", len(bot.guilds))
    log.info("=" * 40)

    async def bg_sync_cache():
        try:
            log.info("Starting cache synchronization...")
            for guild in bot.guilds:
                for role in guild.roles:
                    await bot.db.update_role_cache(str(guild.id), str(role.id), role.name)
                # Sync channels in bulk, scoped by guild_id
                channel_list = [(str(ch.id), ch.name, _channel_type_value(ch)) for ch in guild.channels]
                await bot.db.bulk_sync_channel_cache(str(guild.id), channel_list)
                # Heal guilds joined before this row existed: a guild with
                # no log_settings row is invisible in the web panel's
                # guild picker. Bare insert, schema defaults (see
                # Database.ensure_log_settings_row); idempotent.
                await _ensure_log_settings_row(bot.db, guild.id)
                for member in guild.members:
                    avatar = member.display_avatar.url if member.display_avatar else None
                    await bot.db.update_user_cache(str(member.id), member.name, avatar)
            log.info("Cache synchronization completed.")
        except Exception as e:
            log.error(f"Error during cache synchronization: {e}")

    # Start in the background asynchronously so startup is not blocked
    bot.loop.create_task(bg_sync_cache())

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.streaming,
            name=local_status,
            url=MY_TWITCH or "https://twitch.tv/placeholder",
            state="KumihoBot",
        )
    )
    log.info("Presence set: %s", local_status)

    # K-01: sync global slash commands (once, at the first READY,
    # thanks to the _ready_done guard; disable with AUTO_SYNC_SLASH_COMMANDS=0)
    if AUTO_SYNC_SLASH_COMMANDS:
        try:
            synced_commands = await bot.tree.sync()
            log.info("Global slash sync completed: %d commands.", len(synced_commands))
        except Exception:
            log.exception("Global slash sync failed (K-01)")
    else:
        log.info("AUTO_SYNC_SLASH_COMMANDS is off; skipping global slash sync.")

    # FINAL-3: register the slash commands pushed past the global 100
    # limit as guild commands per guild + sync them.
    if bot._slash_overflow:
        for guild in bot.guilds:
            try:
                for _cmd in bot._slash_overflow:
                    bot.tree.add_command(_cmd, guilds=[discord.Object(id=guild.id)], override=True)
                _gsynced = await bot.tree.sync(guild=guild)
                log.info(
                    "Guild slash sync completed (%s): %d commands (%d guild-scoped overflow).",
                    guild.id, len(_gsynced), len(bot._slash_overflow),
                )
            except Exception:
                log.exception("Guild slash sync failed (FINAL-3 overflow, guild=%s)", guild.id)

    # Send the startup DM to the owner
    for owner_id_str in OWNER_IDS_RAW.split(","):
        owner_id_str = owner_id_str.strip()
        if not owner_id_str:
            continue
        try:
            owner_user = await bot.fetch_user(int(owner_id_str))
            await owner_user.send("✅ Bot started — I'm awake!")
            log.info("Owner DM sent: %s", owner_id_str)
        except Exception as e:
            log.warning("Owner DM could not be sent (%s): %s", owner_id_str, e)
            
    # Command registry update for the Web API
    log.info("Updating the Web API command registry...")
    try:
        _inserted = await _update_bot_commands_registry(bot.db, list(bot.walk_commands()))
        log.info("Web API command registry updated (%d rows).", _inserted)
    except Exception:
        log.exception("Error while updating the command registry")



@bot.event
async def on_guild_join(guild: discord.Guild):
    """Cache all channels immediately when the bot joins a new guild.

    Also ensures the guild's ``log_settings`` row exists (bare insert,
    schema defaults — same row ``f.log``/``f.setup`` would create), so
    the new server shows up in the web panel guild picker right away
    instead of only after a log command runs there.
    """
    log.info("Joined a new guild: %s (%s)", guild.name, guild.id)
    channel_list = [(str(ch.id), ch.name, _channel_type_value(ch)) for ch in guild.channels]
    await bot.db.bulk_sync_channel_cache(str(guild.id), channel_list)
    log.info("Synced %d channels for guild %s.", len(channel_list), guild.id)
    await _ensure_log_settings_row(bot.db, guild.id)


@bot.event
async def on_guild_channel_create(channel: discord.abc.GuildChannel):
    """Add a channel to the cache when a new channel is created."""
    await bot.db.update_channel_cache(str(channel.guild.id), str(channel.id), channel.name, _channel_type_value(channel))


@bot.event
async def on_guild_channel_delete(channel: discord.abc.GuildChannel):
    """Soft-delete the cache row when a channel is deleted (never hard-delete).

    Keeping the row lets past log channel names keep resolving via
    JOIN/snapshot; if the channel is re-added with the same ID,
    update_channel_cache (database.py:384 MERGE) resets deleted_at to
    NULL. The listener in Events/server.py does the same soft-delete;
    this UPDATE is idempotent (deleted_at IS NULL guard) — running it
    twice is harmless.
    """
    try:
        await bot.db.execute(
            "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE channel_id = ? AND deleted_at IS NULL",
            str(channel.id),
        )
    except Exception as e:
        log.warning("on_guild_channel_delete cache-cleanup error: %s", e)


@bot.event
async def on_guild_channel_update(before: discord.abc.GuildChannel, after: discord.abc.GuildChannel):
    """Update the cache when a channel is renamed."""
    if before.name != after.name:
        await bot.db.update_channel_cache(str(after.guild.id), str(after.id), after.name, _channel_type_value(after))




def _find_command_suggestion(typed, candidates, *, cutoff=0.6):
    """Return the closest top-level command name for a typo (UX-A).

    Pure function: returns None when `typed` is empty/single-char or no
    candidate passes the `cutoff` threshold. Matching is
    case-insensitive; the return value is the candidate in its
    registered spelling (e.g. `help`).
    """
    if not typed or len(str(typed).strip()) < 2:
        return None
    typed_l = str(typed).strip().lower()
    mapping = {}
    for cand in candidates or []:
        if cand:
            mapping.setdefault(str(cand).lower(), cand)
    if not mapping:
        return None
    matches = difflib.get_close_matches(typed_l, list(mapping), n=1, cutoff=cutoff)
    return mapping[matches[0]] if matches else None


def _command_suggestion_candidates(bot_obj):
    """Oneri adaylari: gorunur ust-duzey komut adlari + aliaslari + help."""
    candidates = []
    seen = set()
    top_commands = list(getattr(bot_obj, "commands", None) or [])
    help_cmd = getattr(bot_obj, "help_command", None)
    if help_cmd is not None and all(cmd is not help_cmd for cmd in top_commands):
        top_commands.append(help_cmd)
    for cmd in top_commands:
        if getattr(cmd, "hidden", False):
            continue
        for name in [getattr(cmd, "name", None), *(getattr(cmd, "aliases", None) or [])]:
            if name and str(name).lower() not in seen:
                seen.add(str(name).lower())
                candidates.append(name)
    return candidates


async def _is_bot_banned(bot_obj, author_id) -> bool:
    """Bot-ban kontrolu (fail-open: DB erisilemezse False).

    on_message'daki kontrol buraya tasindi; Dene butonu da ayni kontrolden
    gecmek zorunda (t12). Davranis on_message icin aynen korunur.
    """
    db = getattr(bot_obj, "db", None)
    if not db or not getattr(db, "user_db", None):
        return False
    try:
        row = await db.fetchone(
            "SELECT 1 FROM bot_bans WHERE user_id=?",
            str(author_id),
        )
        return bool(row)
    except Exception:
        return False


class CommandSuggestionView(discord.ui.View):
    """`Did you mean this?` suggestion + single-use Try button (UX-A).

    Ownership: only the user who made the typo (author_id) may use the
    button; others are refused with an ephemeral message (the
    HelpPagesView pattern). Try represents the user's own message: the
    message content is temporarily corrected and handed to
    `process_commands`, so the check/cooldown/error flow works exactly
    like a real message. Content is restored in finally; the
    `clean_content` cache entry (slot) is dropped so it refreshes.
    """

    def __init__(self, bot_obj, message, author_id, corrected_content, suggestion=None, locale=None):
        super().__init__(timeout=30)
        self._locale = locale or "tr"
        if self.children:
            _btn = self.children[0]
            if getattr(_btn, "label", None) is not None:
                _btn.label = _t("help.suggestion_try", self._locale)
        self._bot = bot_obj
        self._message = message
        self.author_id = author_id
        self.corrected_content = corrected_content
        self.suggestion = suggestion
        self.message = None  # the suggestion (bot) message; set by the sender
        self._used = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                _t("help.suggestion_only_author", self._locale),
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label="Try", style=discord.ButtonStyle.success, emoji="▶️")
    async def try_again(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self._used:
            await interaction.response.send_message(
                _t("help.suggestion_already_used", self._locale),
                ephemeral=True,
            )
            return
        self._used = True
        button.disabled = True
        self.stop()
        # 3s rule: defer immediately, before heavy work (ephemeral response)
        await interaction.response.defer(ephemeral=True)

        suggestion_msg = self.message or getattr(interaction, "message", None)
        if suggestion_msg is not None:
            try:
                await suggestion_msg.delete()
            except discord.HTTPException:
                pass

        if self._message is None:
            await interaction.followup.send(
                _t("help.suggestion_original_not_found", self._locale),
                ephemeral=True,
            )
            return

        if await _is_bot_banned(self._bot, self.author_id):
            await interaction.followup.send(
                _t("help.suggestion_cannot_use", self._locale),
                ephemeral=True,
            )
            return

        original_content = self._message.content
        try:
            self._message.content = self.corrected_content
            try:
                del self._message._cs_clean_content
            except AttributeError:
                pass
            await self._bot.process_commands(self._message)
        except Exception:
            log.exception("The suggested command could not be run")
            try:
                await interaction.followup.send(
                    _t("help.suggestion_failed", self._locale),
                    ephemeral=True,
                )
            except Exception:
                pass
        finally:
            self._message.content = original_content
            try:
                del self._message._cs_clean_content
            except AttributeError:
                pass

    async def on_timeout(self):
        if self.message:
            try:
                await self.message.delete()
            except discord.HTTPException:
                pass


async def _send_command_suggestion(ctx, locale=None) -> bool:
    """CommandNotFound icin oneri embed'i gonderir; oneri yoksa False.

    NOT (ephemeral kisiti): saf prefix ctx'de `ephemeral=True` discord.py
    tarafindan yok sayilir; mesaj bu yuzden view timeout'unda (30 sn)
    silinir. Buton yanitlari gercekten ephemeral'dir.
    """
    message = getattr(ctx, "message", None)
    content = getattr(message, "content", "") or ""
    prefix = getattr(ctx, "prefix", None) or "f."
    typed = (getattr(ctx, "invoked_with", None) or "").strip()
    if not typed and content.startswith(prefix):
        rest = content[len(prefix):].strip()
        typed = rest.split()[0] if rest else ""
    if not typed:
        return False

    suggestion = _find_command_suggestion(
        typed, _command_suggestion_candidates(ctx.bot)
    )
    if not suggestion:
        return False

    remainder = ""
    if content.startswith(prefix):
        after_prefix = content[len(prefix):].lstrip()
        if after_prefix.lower().startswith(typed.lower()):
            remainder = after_prefix[len(typed):].strip()
    corrected_content = f"{prefix}{suggestion}"
    if remainder:
        corrected_content += f" {remainder}"

    from core.embed import EmbedBuilder

    _loc = locale or "tr"
    embed = EmbedBuilder(
        title=_t("errors.suggestion_title", _loc),
        description=_t("errors.suggestion_body", _loc, prefix=prefix, typed=typed, suggestion=suggestion),
        color=discord.Color.blurple(),
    ).set_footer(_t("errors.suggestion_footer", _loc, prefix=prefix)).build()

    view = CommandSuggestionView(
        ctx.bot, message, ctx.author.id, corrected_content, suggestion, locale=_loc
    )
    sent = await ctx.send(embed=embed, view=view)
    view.message = sent
    return True


async def _handle_command_error(ctx, error):
    # A cog handler may already have rendered a cog-specific message
    # (e.g. onboarding cooldown guidance sets ctx.error_already_rendered);
    # discord.py calls both cog_command_error and this handler, so never
    # render a second embed for the same error.
    if getattr(ctx, "error_already_rendered", False) is True:
        return
    _loc = await _resolve_ctx_locale(ctx)
    # UX-A (FINAL-4 merge): on CommandNotFound, try the typo suggestion
    # first; without a suggestion the legacy plain text is kept. All
    # other kinds go to the UX-B central formatter (core.command_errors).
    if isinstance(error, commands.CommandNotFound):
        # GAP-G15-P0: count the normalized token before any rendering.
        from core.intent_metrics import extract_unknown_token, record_intent_metric

        await record_intent_metric(
            getattr(ctx, "bot", None), "unknown_command", extract_unknown_token(ctx)
        )
        try:
            if await _send_command_suggestion(ctx, locale=_loc):
                return
        except discord.Forbidden:
            raise
        except Exception:
            log.exception("The command suggestion could not be sent")
        await ctx.send(_t("errors.command_not_found", _loc))
        return
    # UX-B: every error kind becomes a localized embed + ❓ help button
    # via core.command_errors; raw error text never reaches the user.
    # Unexpected/DB errors are logged with the full traceback; expected
    # user errors (cooldown, missing argument, permission...) are not
    # logged. CheckFailure now also sends the user a message
    # (it used to be silent).
    from core.command_errors import EXPECTED_KINDS, build_error_message

    embed, view, kind = build_error_message(ctx, error, locale=_loc)
    # GAP-G15-P0: invalid-argument repeats keyed by catalog command + kind.
    if kind in ("missing_argument", "bad_argument"):
        from core.intent_metrics import (
            invalid_argument_key,
            qualified_command_name,
            record_intent_metric,
        )

        await record_intent_metric(
            getattr(ctx, "bot", None),
            "invalid_argument",
            invalid_argument_key(
                qualified_command_name(getattr(ctx, "command", None)), kind
            ),
        )
    if kind in ("unexpected", "db_error"):
        log.error(
            "Command error [%s]: %s",
            getattr(ctx, "command", None),
            error,
            exc_info=(type(error), error, error.__traceback__),
        )
    elif kind == "check_failure":
        log.warning("Command permission error [%s]", getattr(ctx, "command", None))
    elif kind not in EXPECTED_KINDS:  # for kinds added later
        log.warning("Unknown command error kind [%s]: %s", kind, getattr(ctx, "command", None))
    await ctx.send(embed=embed, view=view)

@bot.event
async def on_command_error(ctx, error):
    import discord
    try:
        await _handle_command_error(ctx, error)
    except discord.Forbidden:
        try:
            _loc = await _resolve_ctx_locale(ctx)
            await ctx.author.send(
                _t("errors.dm_fallback_no_send_permission", _loc,
                   guild=ctx.guild.name, channel=ctx.channel.name)
            )
        except Exception:
            pass


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    # UX-B: same central formatter as the prefix path; raw error text
    # (the old f"❌ {error}") never reaches the user, the reply is an
    # ephemeral embed + ❓ help button. When a reply already went out,
    # the followup is used.
    from core.command_errors import build_error_message

    cmd_name = interaction.command.name if interaction.command else "unknown"
    _loc = await _resolve_ctx_locale(interaction)
    embed, view, kind = build_error_message(interaction, error, locale=_loc)
    # GAP-G15-P0: same privacy-safe counters on the slash path.
    if kind in ("missing_argument", "bad_argument"):
        from core.intent_metrics import (
            invalid_argument_key,
            qualified_command_name,
            record_intent_metric,
        )

        await record_intent_metric(
            getattr(interaction, "client", None),
            "invalid_argument",
            invalid_argument_key(
                qualified_command_name(getattr(interaction, "command", None)), kind
            ),
        )
    elif kind == "not_found" and cmd_name != "unknown":
        from core.intent_metrics import normalize_intent_token, record_intent_metric

        await record_intent_metric(
            getattr(interaction, "client", None),
            "unknown_command",
            normalize_intent_token(cmd_name),
        )
    if kind in ("unexpected", "db_error"):
        log.error(
            "Slash command error [%s]: %s",
            cmd_name,
            error,
            exc_info=(type(error), error, error.__traceback__),
        )
    elif kind == "check_failure":
        log.warning("Slash command permission error [%s]", cmd_name)
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        else:
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    except Exception:
        log.exception("The slash error message could not be sent [%s]", cmd_name)


# ---------------------------------------------------------------------------
# Auto-register first-contact prompt (I18N-S2 / 03-ux §1)
# The command reply is ALWAYS delivered in full first; this listener
# only fires a separate ephemeral followup prompt afterwards, when the
# conditions hold. NO silent auto-record: acceptance is saved with
# source='prompt'; declining stamps locale_prompt_seen_at and is
# never asked again.
# ---------------------------------------------------------------------------

_locale_prompt_dismissed: set = set()
_locale_prompt_shown: set = set()

_LANG_ENDONYM = {"tr": "Türkçe", "en": "English"}


async def _fetch_user_locale_entry(db, user_id):
    """Return (entry, prompt_seen); (None, False) on access errors."""
    entry = None
    prompt_seen = False
    try:
        entry = await db.get_user_locale(user_id)
    except Exception:
        entry = None
    try:
        row = await db.fetchone(
            "SELECT locale_prompt_seen_at FROM user_preferences WHERE user_id = ?",
            str(user_id),
        )
        if row is not None:
            try:
                prompt_seen = row["locale_prompt_seen_at"] is not None
            except (KeyError, IndexError, TypeError):
                prompt_seen = row[0] is not None
    except Exception:
        prompt_seen = False
    return entry, prompt_seen


async def _locale_prompt_candidate(db, user_id, interaction_locale, resolved_locale):
    """Prompt condition: no record + prompt unseen + supported locale
    differs from the resolved one. Returns the suggested language code
    when eligible, else None."""
    if db is None or user_id is None:
        return None
    if user_id in _locale_prompt_dismissed or user_id in _locale_prompt_shown:
        return None
    suggested = _supported_locale_code(interaction_locale)
    if suggested is None:
        return None
    if suggested == normalize_locale(resolved_locale):
        return None
    entry, prompt_seen = await _fetch_user_locale_entry(db, user_id)
    if entry is not None or prompt_seen:
        return None
    return suggested


class LocalePromptView(discord.ui.View):
    """One-click language prompt: accept saves with source='prompt', decline never asks again."""

    def __init__(self, owner_id, suggested_locale, db=None, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.owner_id = owner_id
        self.suggested_locale = suggested_locale
        self.prompt_db = db

        accept_btn = discord.ui.Button(
            label=_LANG_ENDONYM.get(suggested_locale, suggested_locale),
            style=discord.ButtonStyle.primary,
        )
        accept_btn.callback = self._accept
        decline_btn = discord.ui.Button(
            label=_t(f"locale_prompt.decline_{suggested_locale}", suggested_locale),
            style=discord.ButtonStyle.secondary,
        )
        decline_btn.callback = self._decline
        self.add_item(accept_btn)
        self.add_item(decline_btn)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                _t("help.only_owner_can_interact", self.suggested_locale,
                   mention=f"<@{self.owner_id}>"),
                ephemeral=True,
            )
            return False
        return True

    async def _accept(self, interaction: discord.Interaction) -> None:
        if self.prompt_db is not None:
            try:
                from core.i18n_store import set_user_locale as _store_set_user_locale

                await _store_set_user_locale(
                    self.prompt_db, self.owner_id, self.suggested_locale, "prompt"
                )
            except Exception:
                log.exception("locale prompt accept save failed")
        _locale_prompt_dismissed.add(self.owner_id)
        try:
            await interaction.response.edit_message(
                content=_t(
                    f"locale_prompt.accepted_{self.suggested_locale}",
                    self.suggested_locale,
                ),
                view=None,
            )
        except Exception:
            pass
        self.stop()

    async def _decline(self, interaction: discord.Interaction) -> None:
        _locale_prompt_dismissed.add(self.owner_id)
        if self.prompt_db is not None:
            try:
                from core.i18n_store import mark_locale_prompt_seen as _store_mark_seen

                await _store_mark_seen(self.prompt_db, self.owner_id)
            except Exception:
                log.exception("locale prompt decline marking failed")
        try:
            await interaction.response.edit_message(
                content=_t(
                    f"locale_prompt.declined_{self.suggested_locale}",
                    self.suggested_locale,
                ),
                view=None,
            )
        except Exception:
            pass
        self.stop()

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True


@bot.event
async def on_app_command_completion(interaction: discord.Interaction):
    # The command reply already went out; the prompt must not cut or delay it.
    try:
        db = getattr(bot, "db", None)
        if db is None:
            return
        user_id = getattr(interaction.user, "id", None)
        guild = getattr(interaction, "guild", None)
        guild_id = getattr(guild, "id", None) if guild is not None else getattr(interaction, "guild_id", None)
        # interaction is deliberately not passed: resolve's auto-record would bypass the prompt.
        resolved = await _store_resolve_locale(db, user_id=user_id, guild_id=guild_id)
        suggested = await _locale_prompt_candidate(
            db, user_id, getattr(interaction, "locale", None), resolved
        )
        if suggested is None:
            return
        _locale_prompt_shown.add(user_id)
        content = _t(
            f"locale_prompt.ask_{suggested}",
            suggested,
            resolved=_LANG_ENDONYM.get(resolved, resolved),
        )
        view = LocalePromptView(user_id, suggested, db=db)
        await interaction.followup.send(content, view=view, ephemeral=True)
    except Exception:
        log.exception("locale prompt listener failed (command reply unaffected)")


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Bot ban check — SQL (fail-open: _is_bot_banned, UX-A)
    if await _is_bot_banned(bot, message.author.id):
        return  # Completely ignore the banned user

    # Custom commands (GAP G14): a defined static-response trigger
    # is handled here, before process_commands, so it never reaches
    # the CommandNotFound suggestion path. Built-in commands always
    # win (the helper returns False for any name the bot resolves).
    if await _try_custom_command(bot, message):
        return

    await bot.process_commands(message)


async def _try_custom_command(bot, message) -> bool:
    """Handle one custom-command invocation; True when consumed.

    ``False`` means "not a custom command" (no trigger word, a
    built-in command name, no DB accessor, or no such definition)
    and the message flows into ``process_commands`` untouched.
    ``True`` means the message was a custom trigger: the response
    was sent, or it was silently denied (role gate / cooldown) —
    either way the CommandNotFound path must not see it.
    """
    import inspect as _inspect
    import time as _time

    from core.custom_commands import (
        CooldownTracker,
        cooldown_key,
        parse_invocation_with_args,
        render_response_text,
        role_allowed,
    )

    guild = getattr(message, "guild", None)
    if guild is None:
        return False
    author = getattr(message, "author", None)
    if author is None or getattr(author, "bot", False):
        return False
    bot_id = getattr(getattr(bot, "user", None), "id", None)
    parsed = parse_invocation_with_args(
        getattr(message, "content", "") or "", bot_id=bot_id
    )
    if parsed is None:
        return False
    trigger, invocation_args = parsed
    get_command = getattr(bot, "get_command", None)
    if callable(get_command) and get_command(trigger) is not None:
        return False  # built-ins (and their aliases) always win
    db = getattr(bot, "db", None)
    getter = getattr(db, "get_custom_command", None) if db is not None else None
    if getter is None or not _inspect.iscoroutinefunction(getter):
        return False  # inert without a real accessor (legacy fakes)
    try:
        record = await getter(guild.id, trigger)
    except Exception:
        log.exception(
            "custom command lookup failed (guild=%s trigger=%s)",
            getattr(guild, "id", None), trigger,
        )
        return False
    if not record:
        return False
    # Role gate: silent denial (no reply to spam with).
    member_role_ids = [
        getattr(role, "id", None) for role in (getattr(author, "roles", None) or ())
    ]
    is_owner = getattr(guild, "owner_id", None) is not None and str(
        getattr(guild, "owner_id")
    ) == str(getattr(author, "id", ""))
    if not role_allowed(
        record, member_role_ids=member_role_ids, is_guild_owner=is_owner
    ):
        log.debug(
            "custom command role-denied (guild=%s trigger=%s author=%s)",
            guild.id, trigger, getattr(author, "id", None),
        )
        return True
    # Cooldown (per member or per channel, memory-only state).
    tracker = getattr(bot, "_custom_command_cooldowns", None)
    if tracker is None:
        tracker = CooldownTracker()
        try:
            bot._custom_command_cooldowns = tracker
        except Exception:
            pass
    channel = getattr(message, "channel", None)
    key = cooldown_key(
        record, guild_id=guild.id,
        author_id=getattr(author, "id", None),
        channel_id=getattr(channel, "id", None),
    )
    allowed, _remaining = tracker.check(
        key, record.get("cooldown_seconds", 0), _time.monotonic()
    )
    if not allowed:
        return True  # silent cooldown denial
    # Template variables, substituted BEFORE sanitise_response (inside
    # render_response_text) so @everyone/@here arriving via a display
    # name or {args} is still neutralised; the 2000-char cap is then
    # applied to the substituted result. AllowedMentions below stays
    # all-off, so {user}/{channel} mention text never pings.
    author_mention = getattr(author, "mention", None) or (
        f"<@{author.id}>" if getattr(author, "id", None) is not None else ""
    )
    channel_mention = getattr(channel, "mention", None) or (
        f"#{getattr(channel, 'name', '')}" if getattr(channel, "name", None)
        else (f"<#{getattr(channel, 'id')}>" if getattr(channel, "id", None) is not None else "")
    )
    text = render_response_text(
        record.get("response_text", ""),
        user=author_mention,
        username=getattr(author, "display_name", None) or getattr(author, "name", "") or "",
        server=getattr(guild, "name", "") or "",
        channel=channel_mention,
        args=invocation_args,
    )
    if not text:
        return True
    mentions = discord.AllowedMentions(everyone=False, users=False, roles=False)
    try:
        if record.get("use_embed"):
            embed = discord.Embed(
                description=text, color=discord.Color.blurple()
            )
            await message.channel.send(embed=embed, allowed_mentions=mentions)
        else:
            await message.channel.send(text, allowed_mentions=mentions)
    except (discord.Forbidden, discord.HTTPException) as exc:
        log.warning(
            "custom command send failed (guild=%s trigger=%s): %s",
            getattr(guild, "id", None), trigger, exc,
        )
    return True


# ---------------------------------------------------------------------------
# Anti-crash hooks (three layers)
# ---------------------------------------------------------------------------
def handle_crash(loop, context):
    """asyncio event loop exception handler."""
    exception = context.get("exception")
    message = context.get("message", "Unhandled asyncio loop exception")
    log.critical("ANTICRASH (ASYNCIO): %s", message, exc_info=exception)


def handle_sys_crash(exctype, value, tb):
    """sys.excepthook — uncaught system exception."""
    log.critical("ANTICRASH (SYSTEM)", exc_info=(exctype, value, tb))


def handle_thread_crash(args):
    """threading.excepthook — thread exception."""
    log.critical(
        "ANTICRASH (THREAD)",
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )


sys.excepthook = handle_sys_crash
threading.excepthook = handle_thread_crash


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
async def main():
    loop = asyncio.get_running_loop()
    loop.set_exception_handler(handle_crash)

    # Initialize the database and attach it to the bot
    bot.db = Database()
    await bot.db.init()

    # FINAL5 permission-key migration: rename legacy command_permissions
    # root keys (old Turkish -> new) once, idempotently. The helper never
    # raises; the guard here keeps startup unblocked even if the import
    # or call itself fails.
    try:
        from core.checks import migrate_permission_keys

        _migrated = await migrate_permission_keys(bot.db)
        log.info("Permission-key migration done (%d rename pairs applied).", _migrated)
    except Exception:
        log.exception("Permission-key migration failed; startup continues")

    async with bot:
        try:
            await load_cogs()
            await bot.start(TOKEN)
        finally:
            if hasattr(bot, "db") and bot.db:
                await bot.db.close()


if __name__ == "__main__":
    asyncio.run(main())


