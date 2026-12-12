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
- Legacy Turkish names stay forever as aliases: `f.yetki ekle|kaldir|
  listele`, `f.komut-kapat`, `f.komut-ac`, `f.panel-yetki ekle|sil|
  listele`, plus `f.permission command-disable` style paths.

Permission rows are stored in `command_permissions.command_name`
(root qualified name, see core/checks.py); migrating existing rows to
the new roots is the integration card's job (old->new list recorded in
docs/night-shift/WALKTHROUGH.md).
"""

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
