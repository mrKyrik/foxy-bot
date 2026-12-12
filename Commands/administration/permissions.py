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

from core.checks import kumiho_check
from core.embed import EmbedBuilder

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


_PANEL_LEVELS = {"read": "Okuma (Read)", "write": "Yazma/Düzenleme (Write)"}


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


def _validate_category(channel):
    """Return a Turkish error message when `channel` is not a category, else None."""
    if channel is None:
        return "Bir kategori seçmelisiniz."
    if not _is_category_channel(channel):
        return "Seçtiğiniz kanal bir kategori değil. Lütfen bir kategori seçin."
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

    def __init__(self, owner_id, category, on_confirm=None, timeout=120) -> None:
        super().__init__(timeout=timeout)
        self.owner_id = owner_id
        self.category = category
        self.on_confirm = on_confirm
        self.confirmed = False
        self._done = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "❌ Bu onayı yalnızca komutu çalıştıran kişi kullanabilir.", ephemeral=True)
            return False
        return True

    def _disable_children(self) -> None:
        for child in self.children:
            child.disabled = True

    @discord.ui.button(label="✅ Evet, senkronize et", style=discord.ButtonStyle.danger)
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send("Bu onay zaten kullanıldı.", ephemeral=True)
        self._done = True
        self.confirmed = True
        self.stop()
        self._disable_children()
        if self.on_confirm is not None:
            await self.on_confirm(interaction)

    @discord.ui.button(label="❌ Vazgeç", style=discord.ButtonStyle.secondary)
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send("Bu onay zaten kullanıldı.", ephemeral=True)
        self._done = True
        self.confirmed = False
        self.stop()
        self._disable_children()
        try:
            message = getattr(interaction, "message", None)
            if message is not None:
                await message.edit(
                    content="↩️ Senkronizasyon iptal edildi; hiçbir kanalda değişiklik yapılmadı.",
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

    async def _panel_grant(self, ctx: commands.Context, hedef, level_value: str) -> None:
        """Shared body for the panel-permission grant leaves (slash + prefix)."""
        level_value = (level_value or "").lower()
        if level_value not in _PANEL_LEVELS:
            return await _send(ctx, embed=EmbedBuilder(
                title="❌ Hata",
                description="Geçersiz seviye. `read` veya `write` kullanın.",
                color=discord.Color.red(),
            ).build())
        hedef_id = str(hedef.id)
        hedef_type = "role" if isinstance(hedef, discord.Role) else "user"

        await self.bot.db.execute('''INSERT INTO panel_access_controls (guild_id, target_id, target_type, permission_level)
                     VALUES (?, ?, ?, ?)
                     ON CONFLICT(guild_id, target_id)
                     DO UPDATE SET permission_level = excluded.permission_level, target_type = excluded.target_type''',
                  str(ctx.guild.id), hedef_id, hedef_type, level_value)

        embed = EmbedBuilder(
            title="🛡️ Panel Yetkisi Verildi",
            description=f"{hedef.mention} için web paneli yetkisi tanımlandı.\n**Seviye:** `{_PANEL_LEVELS[level_value]}`",
            color=discord.Color.green(),
        ).build()
        await _send(ctx, embed=embed)

    @commands.hybrid_group(
        name="yetki",
        aliases=["permission"],
        invoke_without_command=True,
        description="Komut ve panel yetkilerini yönetin",
    )
    @kumiho_check("owner")
    async def yetki_group(self, ctx: commands.Context) -> None:
        """Permission group entry point: list the sub-commands.

        **Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
        Legacy Turkish prefix names (`f.yetki ekle ...`) stay as aliases."""
        await ctx.defer(ephemeral=True)
        embed = EmbedBuilder(
            title="🛡️ Yetki Yönetimi",
            description=(
                "Komut yetkileri: `/yetki rol-ekle`, `/yetki rol-kaldir`, `/yetki liste`, "
                "`/yetki komut-kapat`, `/yetki komut-ac`\n"
                "Panel yetkileri: `/yetki panel-ekle`, `/yetki panel-sil`, `/yetki panel-liste`\n"
                "Prefix (EN): `f.permission add|remove|list`, `f.command-disable|enable`, "
                "`f.panel-permission add|remove|list`"
            ),
            color=discord.Color.blue(),
        ).build()
        await _send(ctx, embed=embed)

    @yetki_group.command(
        name="rol-ekle",
        aliases=["add", "ekle"],
        description="Bir komutu kullanabilmesi için belirli bir role yetki verir",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        komut_adi="Yetki verilecek komutun adı",
        rol="Yetki verilecek rol",
    )
    async def yetki_ekle(self, ctx: commands.Context, komut_adi: str, rol: discord.Role):
        """Grant a role permission to use a command.

        **Usage:** `{prefix}permission add <komut> <@rol>` • `/yetki rol-ekle komut_adi:<komut> rol:<rol>`
        Legacy prefix `f.yetki ekle ...` kept as alias."""
        await ctx.defer(ephemeral=True)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await _send(ctx, embed=EmbedBuilder(title="❌ Hata", description=f"`{_display_command_name(komut_adi)}` adında bir komut bulunamadı.", color=discord.Color.red()).build())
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

        await _send(ctx, embed=EmbedBuilder(title="✅ Yetki Verildi", description=f"`{komut_adi}` komutu artık {rol.mention} rolü tarafından kullanılabilir.", color=discord.Color.green()).build())

    @yetki_group.command(
        name="rol-kaldir",
        aliases=["remove", "kaldir"],
        description="Bir komutun yetkisini belirli bir rolden alır",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        komut_adi="Yetkisi kaldırılacak komutun adı",
        rol="Yetkisi kaldırılacak rol",
    )
    async def yetki_kaldir(self, ctx: commands.Context, komut_adi: str, rol: discord.Role):
        """Remove a role's permission for a command.

        **Usage:** `{prefix}permission remove <komut> <@rol>` • `/yetki rol-kaldir komut_adi:<komut> rol:<rol>`
        Legacy prefix `f.yetki kaldir ...` kept as alias."""
        await ctx.defer(ephemeral=True)
        # No existence check: fall back to the raw input when no canonical
        # root exists (legacy qualified-name rows still findable).
        komut_adi = _canonical_command_name(self.bot, komut_adi) or komut_adi
        row = await self.bot.db.fetchone("SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(ctx.guild.id), komut_adi)


        if not row or not row[0]:
            return await _send(ctx, embed=EmbedBuilder(title="❌ Hata", description="Bu komut için atanmış özel bir rol bulunamadı.", color=discord.Color.red()).build())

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

        await _send(ctx, embed=EmbedBuilder(title="✅ Yetki Kaldırıldı", description=f"`{komut_adi}` komutu için {rol.mention} yetkisi kaldırıldı.", color=discord.Color.green()).build())

    @yetki_group.command(
        name="liste",
        aliases=["list", "listele"],
        description="Sunucudaki özelleştirilmiş komut yetkilerini listeler",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def yetki_listele(self, ctx: commands.Context):
        """List this server's custom command permissions.

        **Usage:** `{prefix}permission list` • `/yetki liste`
        Legacy prefix `f.yetki listele` kept as alias."""
        await ctx.defer(ephemeral=True)
        rows = await self.bot.db.fetchall("SELECT command_name, allowed_roles FROM command_permissions WHERE guild_id = ?", str(ctx.guild.id))

        if not rows:
            return await _send(ctx, content="ℹ️ Bu sunucu için ayarlanmış özel bir komut yetkisi bulunmuyor.")

        embed = EmbedBuilder(title="🛡️ Özel Komut Yetkileri", color=discord.Color.blue()).build()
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
            return await _send(ctx, content="ℹ️ Bu sunucu için ayarlanmış özel bir komut yetkisi bulunmuyor.")

        await _send(ctx, embed=embed)

    @yetki_group.command(
        name="komut-kapat",
        aliases=["command-disable"],
        description="Belirtilen komutu sunucu genelinde kapatır.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(komut_adi="Kapatılacak komutun adı")
    async def komut_kapat(self, ctx: commands.Context, komut_adi: str):
        """Disable a command server-wide.

        **Usage:** `{prefix}command-disable <komut>` • `/yetki komut-kapat komut_adi:<komut>`
        Legacy prefix `f.komut-kapat` kept as alias (top-level shim below)."""
        await ctx.defer(ephemeral=True)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await _send(ctx, content=f"❌ `{_display_command_name(komut_adi)}` adında bir komut bulunamadı.")
        komut_adi = canonical


        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 0, '[]')
                            ON CONFLICT(guild_id, command_name)
                            DO UPDATE SET is_enabled=0''', str(ctx.guild.id), komut_adi)

        await _send(ctx, embed=EmbedBuilder(
            title="🚫 Komut Kapatıldı",
            description=f"`{komut_adi}` komutu sunucu genelinde tamamen devre dışı bırakıldı.",
            color=discord.Color.red(),
        ).build())

    @yetki_group.command(
        name="komut-ac",
        aliases=["command-enable"],
        description="Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(komut_adi="Açılacak komutun adı")
    async def komut_ac(self, ctx: commands.Context, komut_adi: str):
        """Re-enable a command server-wide.

        **Usage:** `{prefix}command-enable <komut>` • `/yetki komut-ac komut_adi:<komut>`
        Legacy prefix `f.komut-ac` kept as alias (top-level shim below)."""
        await ctx.defer(ephemeral=True)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await _send(ctx, content=f"❌ `{_display_command_name(komut_adi)}` adında bir komut bulunamadı.")
        komut_adi = canonical


        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 1, '[]')
                            ON CONFLICT(guild_id, command_name)
                            DO UPDATE SET is_enabled=1''', str(ctx.guild.id), komut_adi)

        await _send(ctx, embed=EmbedBuilder(
            title="✅ Komut Açıldı",
            description=f"`{komut_adi}` komutu sunucu genelinde tekrar aktif edildi.",
            color=discord.Color.green(),
        ).build())

    @yetki_group.command(
        name="panel-ekle",
        description="Belirli bir role veya üyeye web panel yetkisi tanımlar.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.choices(seviye=[
        app_commands.Choice(name="Okuma (Read)", value="read"),
        app_commands.Choice(name="Yazma/Düzenleme (Write)", value="write"),
    ])
    @app_commands.describe(
        hedef="Panel yetkisi verilecek rol veya üye",
        seviye="Panel erişim seviyesi: Okuma veya Yazma/Düzenleme",
    )
    async def panel_yetki_ekle(self, ctx: commands.Context, hedef: discord.Role | discord.Member | discord.User, seviye: app_commands.Choice[str]):
        """Grant a role/member web-panel access.

        **Usage:** `{prefix}panel-permission add <hedef> <read|write>` • `/yetki panel-ekle hedef:<hedef> seviye:<seviye>`"""
        await ctx.defer(ephemeral=True)
        await self._panel_grant(ctx, hedef, seviye.value)

    @yetki_group.command(
        name="panel-sil",
        description="Belirli bir rolün veya üyenin web panel yetkisini kaldırır.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(hedef="Panel yetkisi kaldırılacak rol veya üye")
    async def panel_yetki_sil(self, ctx: commands.Context, hedef: discord.Role | discord.Member | discord.User):
        """Remove a role/member's web-panel access.

        **Usage:** `{prefix}panel-permission remove <hedef>` • `/yetki panel-sil hedef:<hedef>`"""
        await ctx.defer(ephemeral=True)
        await self.bot.db.execute("DELETE FROM panel_access_controls WHERE guild_id = ? AND target_id = ?",
                                  str(ctx.guild.id), str(hedef.id))

        embed = EmbedBuilder(
            title="🗑️ Panel Yetkisi Kaldırıldı",
            description=f"{hedef.mention} için web paneli yetkisi başarıyla silindi.",
            color=discord.Color.red(),
        ).build()
        await _send(ctx, embed=embed)

    @yetki_group.command(
        name="panel-liste",
        description="Web panel yetkisi olan kişi ve rolleri listeler.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def panel_yetki_listele(self, ctx: commands.Context):
        """List web-panel permission holders.

        **Usage:** `{prefix}panel-permission list` • `/yetki panel-liste`"""
        await ctx.defer(ephemeral=True)
        rows = await self.bot.db.fetchall("SELECT target_id, target_type, permission_level FROM panel_access_controls WHERE guild_id = ?", str(ctx.guild.id))
        if not rows:
            return await _send(ctx, embed=EmbedBuilder(
                title="🛡️ Panel Yetkileri",
                description="ℹ️ Bu sunucu için ayarlanmış özel bir web paneli yetkisi bulunmuyor.",
                color=discord.Color.blue(),
            ).build())

        embed = EmbedBuilder(title="🛡️ Web Paneli Yetkileri", color=discord.Color.blue()).build()
        for row in rows:
            target_id, target_type, perm_level = row["target_id"], row["target_type"], row["permission_level"]
            mention = f"<@&{target_id}>" if target_type == "role" else f"<@{target_id}>"
            embed.add_field(name=f"Yetki: {perm_level.capitalize()}", value=mention, inline=False)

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
        embed = EmbedBuilder(
            title="🛡️ Kategori İzinleri",
            description=(
                "`/category-permissions sync <kategori>`: kategorinin izinlerini altındaki "
                "tüm kanallara kopyalar (onaylı).\\n"
                "`/category-permissions set-role <kategori> <rol> ac|kapat`: rolün "
                "görünürlüğünü kategoriye ve alt kanalların hepsine uygular.\\n"
                "TR alias: `/kategori-izinleri senkronize|rol-ayarla` (prefix)."
            ),
            color=discord.Color.blue(),
        ).build()
        await _send(ctx, embed=embed)

    @category_permissions_group.command(
        name="sync",
        aliases=["senkronize", "senkron"],
        description="Kategorinin izin overwrite'larını altındaki tüm kanallara kopyalar (onaylı)",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(kategori="İzinleri kopyalanacak kategori")
    async def category_sync(self, ctx: commands.Context, kategori: discord.CategoryChannel):
        """Copy a category's permission overwrites to all channels under it.

        **Usage:** `{prefix}category-permissions sync <kategori>` •
        `/category-permissions sync kategori:<kategori>`
        TR alias: `f.kategori-izinleri senkronize <kategori>`. Nothing changes
        until the ephemeral confirmation is approved."""
        await ctx.defer(ephemeral=True)
        error = _validate_category(kategori)
        if error:
            return await _send(ctx, embed=EmbedBuilder(
                title="❌ Hata", description=error, color=discord.Color.red()).build())
        channels = _category_channels(kategori)
        if not channels:
            return await _send(ctx, embed=EmbedBuilder(
                title="ℹ️ Bilgi",
                description=f"{_channel_label(kategori)} kategorisinin altında kanal bulunmuyor; senkronize edilecek bir şey yok.",
                color=discord.Color.blue()).build())

        async def _run_sync(interaction):
            message = getattr(interaction, "message", None)

            async def _progress(done, total, _channel):
                if message is not None:
                    try:
                        await message.edit(
                            content=f"⏳ Kategori izinleri senkronize ediliyor... **{done}/{total}** kanal işlendi.",
                            view=None,
                        )
                    except discord.HTTPException:
                        pass

            applied, failures = await _apply_overwrites_to_channels(
                kategori, on_progress=_progress)
            lines = [f"✅ **{applied}/{len(channels)}** kanal senkronize edildi."]
            if failures:
                lines.append("\\n⚠️ Şu kanallara uygulanamadı:")
                lines.extend(f"• {label} — `{err}`" for label, err in failures)
            if message is not None:
                try:
                    await message.edit(content="\\n".join(lines), view=None)
                    return
                except discord.HTTPException:
                    pass
            await interaction.followup.send("\\n".join(lines), ephemeral=True)

        view = CategorySyncConfirmView(ctx.author.id, kategori, on_confirm=_run_sync)
        await _send(ctx, content=(
            f"⚠️ **#{getattr(kategori, 'name', 'kategori')}** kategorisinin izinleri altındaki "
            f"**{len(channels)} kanala** kopyalanacak. Kanala özel izinler kategorininkilerle "
            f"değişecek. Emin misiniz?"
        ), view=view)

    @category_permissions_group.command(
        name="set-role",
        aliases=["rol-ayarla", "set_role"],
        description="Rolün görünürlük overwrite'ını kategoriye ve altındaki tüm kanallara uygular",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.choices(gorunum=[
        app_commands.Choice(name="aç", value="ac"),
        app_commands.Choice(name="kapat", value="kapat"),
    ])
    @app_commands.describe(
        kategori="Görünürlüğün uygulanacağı kategori",
        rol="Görünürlüğü ayarlanacak rol",
        gorunum="ac (True) veya kapat (False)",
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
        error = _validate_category(kategori)
        if error:
            return await _send(ctx, embed=EmbedBuilder(
                title="❌ Hata", description=error, color=discord.Color.red()).build())
        view_value = _parse_visibility(gorunum)
        if view_value is None:
            return await _send(ctx, embed=EmbedBuilder(
                title="❌ Hata",
                description="Geçersiz görünüm. `ac` (True) veya `kapat` (False) kullanın.",
                color=discord.Color.red()).build())

        channels = _category_channels(kategori)
        total = 1 + len(channels)
        message = await _send(ctx, content=f"⏳ Kategoriye ve {len(channels)} kanala uygulanıyor...")

        async def _progress(done, _total, _target):
            if message is not None:
                try:
                    await message.edit(content=f"⏳ Uygulanıyor... **{done}/{total}** işlendi.")
                except discord.HTTPException:
                    pass

        applied, failures = await _apply_role_visibility(
            kategori, rol, view_value, on_progress=_progress)
        state = "açıldı" if view_value else "kapatıldı"
        lines = [
            f"✅ {rol.mention} rolü için görünürlük **{state}** "
            f"({applied}/{total} hedef: kategori + {len(channels)} kanal)."
        ]
        if failures:
            lines.append("\\n⚠️ Şu hedeflere uygulanamadı:")
            lines.extend(f"• {label} — `{err}`" for label, err in failures)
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
        description="Belirtilen komutu sunucu genelinde kapatır. (prefix)",
    )
    @kumiho_check("owner")
    async def command_disable_prefix(self, ctx: commands.Context, komut_adi: str):
        """Prefix (EN) alias for `/yetki komut-kapat`; legacy `f.komut-kapat` kept."""
        await self.komut_kapat(ctx, komut_adi)

    @commands.command(
        name="command-enable",
        aliases=["komut-ac"],
        description="Kapatılmış bir komutu sunucu genelinde tekrar aktif eder. (prefix)",
    )
    @kumiho_check("owner")
    async def command_enable_prefix(self, ctx: commands.Context, komut_adi: str):
        """Prefix (EN) alias for `/yetki komut-ac`; legacy `f.komut-ac` kept."""
        await self.komut_ac(ctx, komut_adi)

    @commands.group(
        name="panel-permission",
        aliases=["panel-yetki"],
        invoke_without_command=True,
        description="Web paneli erişim yetkilerini yönetin (prefix)",
    )
    @kumiho_check("owner")
    async def panel_permission_group(self, ctx: commands.Context):
        """Prefix (EN) panel-permission group; legacy `f.panel-yetki ...` kept as alias.

        **Usage:** `{prefix}panel-permission add|remove|list ...`"""
        await ctx.defer(ephemeral=True)
        await _send(ctx, embed=EmbedBuilder(
            title="🛡️ Panel Yetkileri",
            description="Alt komutlar: `add`, `remove`, `list` (örn. `f.panel-permission add @rol read`).",
            color=discord.Color.blue(),
        ).build())

    @panel_permission_group.command(name="add", aliases=["ekle"], description="Belirli bir role veya üyeye web panel yetkisi tanımlar. (prefix)")
    @kumiho_check("owner")
    async def panel_permission_add_prefix(
        self,
        ctx: commands.Context,
        hedef: discord.Role | discord.Member | discord.User,
        seviye: str = "read",
    ):
        """Prefix (EN) alias for `/yetki panel-ekle`; legacy `f.panel-yetki ekle` kept."""
        await self._panel_grant(ctx, hedef, seviye)

    @panel_permission_group.command(name="remove", aliases=["sil"], description="Belirli bir rolün veya üyenin web panel yetkisini kaldırır. (prefix)")
    @kumiho_check("owner")
    async def panel_permission_remove_prefix(
        self,
        ctx: commands.Context,
        hedef: discord.Role | discord.Member | discord.User,
    ):
        """Prefix (EN) alias for `/yetki panel-sil`; legacy `f.panel-yetki sil` kept."""
        await self.panel_yetki_sil(ctx, hedef)

    @panel_permission_group.command(name="list", aliases=["listele"], description="Web panel yetkisi olan kişi ve rolleri listeler. (prefix)")
    @kumiho_check("owner")
    async def panel_permission_list_prefix(self, ctx: commands.Context):
        """Prefix (EN) alias for `/yetki panel-liste`; legacy `f.panel-yetki listele` kept."""
        await self.panel_yetki_listele(ctx)


async def setup(bot):
    await bot.add_cog(Permissions(bot))
