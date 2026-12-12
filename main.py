"""
main.py
-------
Azalea Discord Bot — Ana giriş noktası

Başlatma sırası:
  1. Logging sistemi kur  (core.logger)
  2. Veritabanlarını başlat (core.database)
  3. Cog'ları yükle
  4. Bot'u başlat

Anti-crash:
  asyncio event loop exception handler, sys.excepthook ve threading.excepthook
  ile üç katmanlı çökme koruması sağlanmıştır.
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

# Repo kökü — cog keşfi CWD'ye değil bu dizine dayanır (farklı dizinden başlatma)
BASE_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Ortam değişkenleri
# ---------------------------------------------------------------------------
load_dotenv()

TOKEN = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN env variable is not set! Please configure it in .env")
STATUS = os.getenv("STATUS", "f.help")
MY_TWITCH = os.getenv("MY_TWITCH_ACCOUNT", "")
OWNER_IDS_RAW = os.getenv("OWNER_ID", "")
# K-01: açılışta global slash sync'i (0/false/no ile kapatılabilir, varsayılan açık)
AUTO_SYNC_SLASH_COMMANDS = os.getenv("AUTO_SYNC_SLASH_COMMANDS", "1").strip().lower() not in ("0", "false", "no", "off", "")

# ---------------------------------------------------------------------------
# Core altyapı
# ---------------------------------------------------------------------------
from core.logger import setup_logging
from core.database import Database
from core.onboarding import INVITE_URL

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
# Help sistemi — Interactive dropdown menü
# ---------------------------------------------------------------------------

class HelpPagesView(discord.ui.View):
    def __init__(self, help_command, mapping):
        super().__init__(timeout=120)
        self.help_command = help_command
        self.mapping = mapping
        self.message = None
        self.current_embeds = []
        self.index = 0

        self.prev_btn = discord.ui.Button(
            label="⬅️ Prev", style=discord.ButtonStyle.gray, disabled=True
        )
        self.page_btn = discord.ui.Button(
            label="Page 1/1", style=discord.ButtonStyle.gray, disabled=True
        )
        self.next_btn = discord.ui.Button(
            label="➡️ Next", style=discord.ButtonStyle.gray, disabled=True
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
            options.append(
                discord.SelectOption(
                    label=cat_name,
                    description=f"{len(cmd_list)} commands in {cat_name}.",
                    value=cat_name,
                    emoji=emoji,
                )
            )

        self.clear_items()

        select_menu = discord.ui.Select(
            placeholder="Select a category to view commands...",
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
                label="Sunucuna Ekle",
                emoji="🤖",
                style=discord.ButtonStyle.link,
                url=INVITE_URL,
            )
        )

    def update_buttons(self):
        total_pages = len(self.current_embeds)

        if total_pages <= 1:
            self.prev_btn.disabled = True
            self.next_btn.disabled = True
            self.page_btn.label = f"Page 1/{max(total_pages, 1)}"
        else:
            self.prev_btn.disabled = self.index == 0
            self.next_btn.disabled = self.index == total_pages - 1
            self.page_btn.label = f"Page {self.index + 1}/{total_pages}"

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.help_command.context.author.id:
            await interaction.response.send_message(
                f"Only {self.help_command.context.author.mention} can interact with this help menu.",
                ephemeral=True,
            )
            return False
        return True

    async def help_select_callback(self, interaction: discord.Interaction):
        # Discord'a hemen "geldim" deği gönder — 3 sn timeout'u engeller
        await interaction.response.defer()

        selected_cat_name = interaction.data["values"][0]
        command_list = self.category_mapping.get(selected_cat_name, [])

        try:
            selected_commands = await self.help_command.filter_commands(
                command_list, sort=True
            )
        except Exception:
            selected_commands = list(command_list)

        embed_desc = f"{selected_cat_name} commands."

        self.current_embeds = []
        self.index = 0

        if not selected_commands:
            emoji = self.emoji_mapping.get(selected_cat_name, "📜")
            embed = discord.Embed(
                title=f"{emoji} {selected_cat_name} {emoji}",
                description="Bu kategoride komut bulunmuyor.",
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
                    title=f"{emoji} {selected_cat_name} {emoji}",
                    description=f"**{embed_desc}**\n\n**Command List:**",
                    color=discord.Color.blue(),
                )
                embed.set_footer(text="Use f.help [command] for precise argument rules.")

                for command in chunk:
                    signature = self.help_command.get_command_signature(command)
                    embed.add_field(
                        name=f"`{signature}`",
                        value=command.short_doc or "No summary description provided.",
                        inline=False,
                    )

                self.current_embeds.append(embed)

        self.update_buttons()
        # defer() sonrası edit_message yerine followup.edit_message kullanılır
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


class MyHelp(commands.DefaultHelpCommand):
    """Interactive dropdown help menüsü."""

    def __init__(self):
        super().__init__(
            command_attrs={
                "help": "Shows the main command interface or detailed info on a single command.",
                "aliases": ["h"],
            }
        )

    async def command_callback(self, ctx, *, command=None):
        if command:
            parts = command.split()

            cog_match = False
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

                if resolved_path:
                    command = " ".join(resolved_path)

        return await super().command_callback(ctx, command=command)

    async def send_bot_help(self, mapping):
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
                valid_mapping[cog] = cmd_list

        emoji = "❓"
        embed_landing = discord.Embed(
            title=f"{emoji} Interactive Help Center {emoji}",
            description=(
                "Welcome! Use the selection box menu below to seamlessly flip through "
                "available toolsets and modules.\n\n"
                "**Quick Navigation:**\n"
                f"Skip this menu entirely at any time using explicitly: `{self.context.clean_prefix}help [command]`"
            ),
            color=discord.Color.blurple(),
        )

        view = HelpPagesView(self, valid_mapping)
        destination = self.get_destination()
        view.message = await destination.send(embed=embed_landing, view=view)

    async def send_cog_help(self, cog):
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
                    "❌ Only authorized administrators/owners can view this category."
                )

        filtered = await self.filter_commands(cog.get_commands(), sort=True)

        emoji = getattr(cog, 'category_emoji', "📜")
        embed = discord.Embed(
            title=f"{emoji} {cog.qualified_name} {emoji}",
            description=f"**{cog.description}**" or "*No category description specified.*",
            color=discord.Color.blue(),
        )

        for command in filtered:
            embed.add_field(
                name=f"`{self.get_command_signature(command)}`",
                value=command.short_doc or "No description.",
                inline=False,
            )

        await self.get_destination().send(embed=embed)

    async def send_group_help(self, group):
        filtered = await self.filter_commands(group.commands, sort=True)
        description = group.help or "No comprehensive description provided."

        emoji = getattr(group.cog, 'category_emoji', "📜") if group.cog else "📜"
        embed = discord.Embed(
            title=f"{emoji} {group.name.upper()} {emoji}",
            description=description,
            color=discord.Color.orange(),
        )
        embed.add_field(
            name="Base Group Signature",
            value=f"```json\n{self.get_command_signature(group)}```",
            inline=False,
        )

        if filtered:
            subcommand_list = ""
            for sub_cmd in filtered:
                subcommand_list += f"`{group.name} {sub_cmd.name}` - {sub_cmd.short_doc or 'No description.'}\n"

            embed.add_field(
                name="Available Subcommands",
                value=subcommand_list,
                inline=False,
            )

        if group.aliases:
            embed.add_field(
                name="Shortcut Aliases",
                value=" ".join(f"`{a}`" for a in group.aliases),
                inline=False,
            )

        embed.set_footer(
            text="Type f.help <command> [subcommand] for detailed parameter instructions."
        )
        await self.get_destination().send(embed=embed)

    async def send_command_help(self, command):
        description = command.help or "No comprehensive description provided."

        emoji = getattr(command.cog, 'category_emoji', "📜") if command.cog else "📜"
        embed = discord.Embed(
            title=f"{emoji} {command.name} {emoji}",
            description=description,
            color=discord.Color.green(),
        )
        embed.add_field(
            name="Syntax Format",
            value=f"```\n{self.get_command_signature(command)}```",
            inline=False,
        )
        embed.set_footer(
            text="Parameters Notation: <required_argument> | [optional_argument]"
        )

        if command.aliases:
            embed.add_field(
                name="Shortcut Aliases",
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


@app_commands.describe(command="Detayı gösterilecek komut (boş bırakılırsa ana panel açılır)")
async def _help_slash_callback(ctx: commands.Context, command: str = None) -> None:
    """Open the interactive MyHelp panel (slash) or the same panel (prefix)."""
    await ctx.defer(ephemeral=True)
    help_cmd = MyHelp()
    help_cmd.context = ctx
    help_cmd.get_destination = lambda: _EphemeralHelpDestination(ctx)
    await help_cmd.command_callback(ctx, command=command)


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
        description="Yardım panelini açar.",
    ))
    return True


# ---------------------------------------------------------------------------
# Bot instance
# ---------------------------------------------------------------------------
class KumihoBot(commands.Bot):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # on_ready guard'i (P1-1): bkz. asagidaki on_ready.
        self._ready_done: bool = False
        # Discord global slash limiti (100) asildiginda guild kapsamına
        # taşınan hibrit komutlar (FINAL-3); bkz. load_cogs + on_ready.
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

        # Slash komutlarını Discord'a senkronize et (hibrit komutlar bu adım
        # olmadan Discord arayüzünde görünmez).
        try:
            synced = await self.tree.sync()
            log.info("Slash komutları senkronize edildi: %d komut", len(synced))
        except Exception as e:
            log.error("Slash komut senkronizasyonu başarısız: %s", e)

bot_owner_ids = {int(x.strip()) for x in OWNER_IDS_RAW.split(",") if x.strip().isdigit()}

bot = KumihoBot(
    command_prefix="f.",
    intents=intents,
    help_command=MyHelp(),
    owner_ids=bot_owner_ids if bot_owner_ids else None,
)


# ---------------------------------------------------------------------------
# Cog yükleyici
# ---------------------------------------------------------------------------
async def load_cogs() -> None:
    """
    Commands/ ve Events/ altındaki tüm .py dosyalarını cog olarak yükler.
    Administration alt paketi önce (deterministik sıralı) yüklenir.

    FINAL-3 (Discord 100 global slash limiti): toplam üst-düzey slash komutu
    100'ü aşıyor; aşan hibrit komutlar cog yüklenirken yakalanıp guild
    kapsamına taşınmak üzere `bot._slash_overflow`'a alınır (prefix yolları
    etkilenmez; guild kaydı + sync on_ready'de yapılır).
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
                    "Global slash limiti (100) doldu; komut guild kapsamına taşındı: /%s",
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
            "FINAL-3: %d slash komutu guild kapsamına taşındı (global limit 100): %s",
            len(bot._slash_overflow),
            ", ".join("/" + c.name for c in bot._slash_overflow),
        )


async def _load_cog_extensions() -> None:
    # Commands/ — düz .py dosyaları
    # Not: legacy Commands/moderation.py artık administration/moderation.py ile değiştirildi
    _SKIP = {"moderation"}  # eski modular cog'lar — administration/ altındaki ile çakışır

    # Önce administration (moderasyon/permissions çekirdek slash'ları global kalsın)
    admin_dir = BASE_DIR / "Commands" / "administration"
    if os.path.isdir(admin_dir):
        for filename in sorted(os.listdir(admin_dir)):
            if filename.endswith(".py") and not filename.startswith("_"):
                module = filename[:-3]
                try:
                    await bot.load_extension(f"Commands.administration.{module}")
                    log.debug("Cog yüklendi: Commands.administration.%s", module)
                except Exception as e:
                    log.error(
                        "Cog yüklenemedi: Commands.administration.%s — %s", module, e
                    )

    for filename in sorted(os.listdir(BASE_DIR / "Commands")):
        if filename.endswith(".py") and not filename.startswith("_"):
            module = filename[:-3]
            if module in _SKIP:
                log.debug("Cog atlandı (legacy): Commands.%s", module)
                continue
            try:
                await bot.load_extension(f"Commands.{module}")
                log.debug("Cog yüklendi: Commands.%s", module)
            except Exception as e:
                log.error("Cog yüklenemedi: Commands.%s — %s", module, e)

    # Events/
    for filename in sorted(os.listdir(BASE_DIR / "Events")):
        if filename.endswith(".py") and not filename.startswith("_"):
            try:
                await bot.load_extension(f"Events.{filename[:-3]}")
                log.debug("Cog yüklendi: Events.%s", filename[:-3])
            except Exception as e:
                log.error("Cog yüklenemedi: Events.%s — %s", filename[:-3], e)


async def _update_bot_commands_registry(db, commands) -> int:
    """Web API komut registry'sini tazeler; yazilan satir sayisini doner.

    Oracle'da ``CREATE TABLE IF NOT EXISTS`` yoktur; tablo varsa CREATE
    ORA-00955 ("name is already used") verir. Bu hata burada yutulur ki
    DELETE/INSERT adimlari tablo zaten varken de calissin (aksi halde ilk
    basarili kurulumdan SONRAki her acilista registry hic guncellenmezdi).
    DELETE kendi try'inda; basarisiz olursa eski satirlarla cift kayit
    olusmamasi icin INSERT'ler atlanir ve 0 donulur.
    """
    # 1) Tablo (yoksa olustur) — ORA-00955 yutan ayri try.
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
            log.debug("bot_commands_registry zaten var (ORA-00955 yutuldu)")
        else:
            log.warning("bot_commands_registry CREATE basarisiz, devam ediliyor: %s", e)

    # 2) Geriye donuk uyumluluk kolonu — zaten varsa sessizce gec.
    try:
        await db.execute("ALTER TABLE bot_commands_registry ADD default_access VARCHAR2(50) DEFAULT 'public'")
    except Exception:
        pass

    # 3) Eski satirlari temizle (ayri try; basarisizsa INSERT'e gecme).
    try:
        await db.execute("DELETE FROM bot_commands_registry")
    except Exception:
        log.exception("bot_commands_registry DELETE basarisiz; INSERT adimi atlandi")
        return 0

    # 4) Guncel komutlari yaz.
    inserted = 0
    try:
        for cmd in commands:
            if cmd.hidden:
                continue
            category = getattr(cmd.cog, "category", "Diğer") if cmd.cog else "Diğer"
            desc = cmd.short_doc or "Açıklama yok."
            default_access = getattr(cmd.callback, "__kumiho_default_access__", "public")
            await db.execute(
                "INSERT INTO bot_commands_registry (command_name, category, description, default_access) VALUES (?, ?, ?, ?)",
                cmd.qualified_name, category, desc, default_access,
            )
            inserted += 1
    except Exception:
        log.exception("bot_commands_registry INSERT sirasinda hata (%d satir yazildi)", inserted)
    return inserted


# ---------------------------------------------------------------------------
# Bot olayları
# ---------------------------------------------------------------------------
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
    log.info("Bot hazır: %s", bot.user.name)
    log.info("Sunucu sayısı: %d", len(bot.guilds))
    log.info("=" * 40)

    async def bg_sync_cache():
        try:
            log.info("Önbellek senkronizasyonu başlatılıyor...")
            for guild in bot.guilds:
                for role in guild.roles:
                    await bot.db.update_role_cache(str(guild.id), str(role.id), role.name)
                # Kanalları toplu ve guild_id ile senkronize et
                channel_list = [(str(ch.id), ch.name) for ch in guild.channels]
                await bot.db.bulk_sync_channel_cache(str(guild.id), channel_list)
                for member in guild.members:
                    avatar = member.display_avatar.url if member.display_avatar else None
                    await bot.db.update_user_cache(str(member.id), member.name, avatar)
            log.info("Önbellek senkronizasyonu tamamlandı.")
        except Exception as e:
            log.error(f"Önbellek senkronizasyonu sırasında hata oluştu: {e}")

    # Arka planda asenkron olarak başlat, botun açılışını engellemesin
    bot.loop.create_task(bg_sync_cache())

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.streaming,
            name=local_status,
            url=MY_TWITCH or "https://twitch.tv/placeholder",
            state="KumihoBot",
        )
    )
    log.info("Presence ayarlandı: %s", local_status)

    # K-01: global slash komutlarını senkronize et (ilk READY'de bir kez,
    # _ready_done guard'ı sayesinde; AUTO_SYNC_SLASH_COMMANDS=0 ile kapatılır)
    if AUTO_SYNC_SLASH_COMMANDS:
        try:
            synced_commands = await bot.tree.sync()
            log.info("Global slash sync tamamlandı: %d komut.", len(synced_commands))
        except Exception:
            log.exception("Global slash sync başarısız oldu (K-01)")
    else:
        log.info("AUTO_SYNC_SLASH_COMMANDS kapalı; global slash sync atlandı.")

    # FINAL-3: global 100 limitini aşıp guild kapsamına taşınan slash komutları
    # her sunucu için guild komutu olarak kaydet + senkronize et.
    if bot._slash_overflow:
        for guild in bot.guilds:
            try:
                for _cmd in bot._slash_overflow:
                    bot.tree.add_command(_cmd, guilds=[discord.Object(id=guild.id)], override=True)
                _gsynced = await bot.tree.sync(guild=guild)
                log.info(
                    "Guild slash sync tamamlandı (%s): %d komut (%d guild-kapsamlı taşma).",
                    guild.id, len(_gsynced), len(bot._slash_overflow),
                )
            except Exception:
                log.exception("Guild slash sync başarısız oldu (FINAL-3 overflow, guild=%s)", guild.id)

    # Owner'a başlangıç DM'i gönder
    for owner_id_str in OWNER_IDS_RAW.split(","):
        owner_id_str = owner_id_str.strip()
        if not owner_id_str:
            continue
        try:
            owner_user = await bot.fetch_user(int(owner_id_str))
            await owner_user.send("✅ Bot başlatıldı — uyandım!")
            log.info("Owner DM gönderildi: %s", owner_id_str)
        except Exception as e:
            log.warning("Owner DM gönderilemedi (%s): %s", owner_id_str, e)
            
    # Web API için Komut Registry Güncellemesi
    log.info("Web API komut registry güncelleniyor...")
    try:
        _inserted = await _update_bot_commands_registry(bot.db, list(bot.walk_commands()))
        log.info("Web API komut registry güncellendi (%d satır).", _inserted)
    except Exception:
        log.exception("Komut registry güncellenirken hata oluştu")



@bot.event
async def on_guild_join(guild: discord.Guild):
    """Bot yeni bir sunucuya eklendiğinde tüm kanalları hemen önbelleğe al."""
    log.info("Yeni sunucuya katıldı: %s (%s)", guild.name, guild.id)
    channel_list = [(str(ch.id), ch.name) for ch in guild.channels]
    await bot.db.bulk_sync_channel_cache(str(guild.id), channel_list)
    log.info("Sunucu %s için %d kanal senkronize edildi.", guild.id, len(channel_list))


@bot.event
async def on_guild_channel_create(channel: discord.abc.GuildChannel):
    """Yeni kanal oluşturulduğunda önbelleğe ekle."""
    await bot.db.update_channel_cache(str(channel.guild.id), str(channel.id), channel.name)


@bot.event
async def on_guild_channel_delete(channel: discord.abc.GuildChannel):
    """Kanal silindiğinde önbellekte soft-delete işaretle (satırı silme).

    Satır kalırsa geçmiş loglarındaki kanal isimleri JOIN/snapshot ile
    çözülmeye devam eder; kanal aynı ID ile tekrar eklenirse
    update_channel_cache (database.py:384 MERGE) deleted_at'i NULL'a döner.
    Events/server.py'daki listener da aynı soft-delete'i yapar; bu UPDATE
    idempotenttir (deleted_at IS NULL şartı) — çift çalışsa da zararsız.
    """
    try:
        await bot.db.execute(
            "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE channel_id = ? AND deleted_at IS NULL",
            str(channel.id),
        )
    except Exception as e:
        log.warning("on_guild_channel_delete önbellek temizleme hatası: %s", e)


@bot.event
async def on_guild_channel_update(before: discord.abc.GuildChannel, after: discord.abc.GuildChannel):
    """Kanal yeniden adlandırıldığında önbelleği güncelle."""
    if before.name != after.name:
        await bot.db.update_channel_cache(str(after.guild.id), str(after.id), after.name)




def _find_command_suggestion(typed, candidates, *, cutoff=0.6):
    """Yazım hatası için en yakın üst-düzey komut adını dondurur (UX-A).

    Saf fonksiyon: `typed` bos/tek harfliyse veya `cutoff` esigini gecen
    aday yoksa None doner. Eslesme harf-duyarsizdir; donus adayi kayitli
    yazimiyla (or. `help`) dondurur.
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
    """`Bunu mu demek istediniz?` onerisi + tek kullanimlik Dene butonu (UX-A).

    Sahiplik: yalnizca yazim hatasini yapan kullanici (author_id) butonu
    kullanabilir; digerleri ephemeral mesajla reddedilir (HelpPagesView
    deseni). Dene, kullanicinin kendi mesajini temsil eder: mesaj icerigi
    gecici olarak duzeltilip `process_commands`'e verilir; boylece
    check/cooldown/hata akisi gercek mesaj gibi calisir. Icerik finally'de
    geri alinir; `clean_content` cache'i (slot) tazelensin diye silinir.
    """

    def __init__(self, bot_obj, message, author_id, corrected_content, suggestion=None):
        super().__init__(timeout=30)
        self._bot = bot_obj
        self._message = message
        self.author_id = author_id
        self.corrected_content = corrected_content
        self.suggestion = suggestion
        self.message = None  # oneri (bot) mesaji; gonderen tarafindan set edilir
        self._used = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "Bu öneriyi yalnızca komutu yazan kişi kullanabilir.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label="Dene", style=discord.ButtonStyle.success, emoji="▶️")
    async def try_again(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self._used:
            await interaction.response.send_message(
                "Bu öneri zaten kullanıldı.",
                ephemeral=True,
            )
            return
        self._used = True
        button.disabled = True
        self.stop()
        # 3 sn kurali: agir is oncesi hemen defer (ephemeral yanit)
        await interaction.response.defer(ephemeral=True)

        suggestion_msg = self.message or getattr(interaction, "message", None)
        if suggestion_msg is not None:
            try:
                await suggestion_msg.delete()
            except discord.HTTPException:
                pass

        if self._message is None:
            await interaction.followup.send(
                "❌ Özgün mesaj bulunamadı; komutu yeniden yazmayı deneyin.",
                ephemeral=True,
            )
            return

        if await _is_bot_banned(self._bot, self.author_id):
            await interaction.followup.send(
                "❌ Bu komutu kullanamazsınız.",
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
            log.exception("Önerilen komut çalıştırılamadı")
            try:
                await interaction.followup.send(
                    "❌ Önerilen komut çalıştırılamadı. Komutu yeniden yazmayı deneyin.",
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


async def _send_command_suggestion(ctx) -> bool:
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

    embed = EmbedBuilder(
        title="🤔 Bunu mu demek istediniz?",
        description=(
            f"`{prefix}{typed}` adında bir komut bulunamadı.\n"
            f"`{prefix}{suggestion}` mi demek istediniz?"
        ),
        color=discord.Color.blurple(),
    ).set_footer(f"Komut listesi için: {prefix}help").build()

    view = CommandSuggestionView(
        ctx.bot, message, ctx.author.id, corrected_content, suggestion
    )
    sent = await ctx.send(embed=embed, view=view)
    view.message = sent
    return True


async def _handle_command_error(ctx, error):
    # UX-A (FINAL-4 merge): CommandNotFound'da önce yazım önerisi denenir;
    # öneri yoksa eski düz metin korunur. Diğer tüm türler UX-B merkezî
    # formatlayıcıya (core.command_errors) gider.
    if isinstance(error, commands.CommandNotFound):
        try:
            if await _send_command_suggestion(ctx):
                return
        except discord.Forbidden:
            raise
        except Exception:
            log.exception("Komut önerisi gönderilemedi")
        await ctx.send("❌ Komut bulunamadı!")
        return
    # UX-B: tüm hata türleri core.command_errors ile Türkçe embed + ❓ Yardım
    # butonuna çevrilir; ham hata metni kullanıcıya gitmez. Beklenmedik/DB
    # hataları tam traceback ile loglanır, beklenen kullanıcı hataları
    # (cooldown, eksik argüman, yetki...) loglanmaz. CheckFailure da artık
    # kullanıcıya mesaj gönderir (eskiden sessizdi).
    from core.command_errors import EXPECTED_KINDS, build_error_message

    embed, view, kind = build_error_message(ctx, error)
    if kind in ("unexpected", "db_error"):
        log.error(
            "Komut hatası [%s]: %s",
            getattr(ctx, "command", None),
            error,
            exc_info=(type(error), error, error.__traceback__),
        )
    elif kind == "check_failure":
        log.warning("Komut yetki hatası [%s]", getattr(ctx, "command", None))
    elif kind not in EXPECTED_KINDS:  # ileride eklenen yeni türler için
        log.warning("Bilinmeyen komut hatası türü [%s]: %s", kind, getattr(ctx, "command", None))
    await ctx.send(embed=embed, view=view)

@bot.event
async def on_command_error(ctx, error):
    import discord
    try:
        await _handle_command_error(ctx, error)
    except discord.Forbidden:
        try:
            await ctx.author.send(
                f"❌ **{ctx.guild.name}** sunucusundaki `{ctx.channel.name}` kanalında "
                "mesaj gönderme veya embed yollama yetkim olmadığı için işlem sonucunu "
                "kanala iletemedim. Lütfen sunucu yöneticisine durumu bildirin."
            )
        except Exception:
            pass


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    # UX-B: prefix yolu ile aynı merkezî formatlayıcı; ham hata metni
    # (eski f"❌ {error}") kullanıcıya gitmez, yanıt ephemeral embed +
    # ❓ Yardım butonu olur. Yanıt önceden gittiyse followup kullanılır.
    from core.command_errors import build_error_message

    cmd_name = interaction.command.name if interaction.command else "unknown"
    embed, view, kind = build_error_message(interaction, error)
    if kind in ("unexpected", "db_error"):
        log.error(
            "Slash komut hatası [%s]: %s",
            cmd_name,
            error,
            exc_info=(type(error), error, error.__traceback__),
        )
    elif kind == "check_failure":
        log.warning("Slash komut yetki hatası [%s]", cmd_name)
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        else:
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    except Exception:
        log.exception("Slash hata mesajı gönderilemedi [%s]", cmd_name)


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Bot ban kontrolü — SQL (fail-open: _is_bot_banned, UX-A)
    if await _is_bot_banned(bot, message.author.id):
        return  # Banlı kullanıcıyı tamamen yoksay

    await bot.process_commands(message)


# ---------------------------------------------------------------------------
# Anti-crash hook'ları (üç katmanlı)
# ---------------------------------------------------------------------------
def handle_crash(loop, context):
    """asyncio event loop exception handler."""
    exception = context.get("exception")
    message = context.get("message", "Unhandled asyncio loop exception")
    log.critical("ANTICRASH (ASYNCIO): %s", message, exc_info=exception)


def handle_sys_crash(exctype, value, tb):
    """sys.excepthook — yakalanmamış sistem istisnası."""
    log.critical("ANTICRASH (SYSTEM)", exc_info=(exctype, value, tb))


def handle_thread_crash(args):
    """threading.excepthook — thread istisnası."""
    log.critical(
        "ANTICRASH (THREAD)",
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )


sys.excepthook = handle_sys_crash
threading.excepthook = handle_thread_crash


# ---------------------------------------------------------------------------
# Giriş noktası
# ---------------------------------------------------------------------------
async def main():
    loop = asyncio.get_running_loop()
    loop.set_exception_handler(handle_crash)

    # Veritabanını başlat ve bot'a bağla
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


