from __future__ import annotations
from core.checks import kumiho_app_check
from core.embed import EmbedBuilder
import discord
from discord.ext import commands
from discord import app_commands
import json
import logging

log = logging.getLogger(__name__)


def _canonical_command_name(bot, komut_adi):
    """Serbest metin komut adını yetki anahtarına (kök komut) kanonikleştirir.

    core/checks tüm alt komutları kök anahtarla denetler
    (``level reward`` → ``level``); kullanıcı alt komut adını yazarsa
    satırın nitelikli adla yazılması sessizce etkisiz kalırdı.
    Prefix ağacında önce nitelikli ad, sonra slash ağacında üst düzey ad
    aranır. Bulunamazsa None döner.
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
    """Kullanıcı girdisini hata/bilgi mesajında güvenle göster.

    Backtick/newline kırpılır (code-span/markdown kırılması ve satır
    enjeksiyonu engellenir), uzunluk sınırlanır. Bahsetme (mention)
    code-span içinde etkisizdir.
    """
    cleaned = str(komut_adi).replace("`", "'").replace("\r", " ").replace("\n", " ")
    return cleaned[:100]


class Permissions(commands.Cog):
    category = "Yetkilendirme"
    category_emoji = "🛡️"
    """Komut yetkilerini Discord üzerinden yönetmenizi sağlayan sistem."""
    def __init__(self, bot):
        self.category = "Yetkilendirme"
        self.category_emoji = "🛡️"
        self.bot = bot


    yetki_group = app_commands.Group(name="yetki", description="Komut yetkilerini yönetin")

    @yetki_group.command(name="ekle", description="Bir komutu kullanabilmesi için belirli bir role yetki verir")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    @app_commands.describe(
        komut_adi="Yetki verilecek komutun adı",
        rol="Yetki verilecek rol",
    )
    async def yetki_ekle(self, interaction: discord.Interaction, komut_adi: str, rol: discord.Role):
        await interaction.response.defer(ephemeral=True)
        # Sadece komut var mı diye basit bir kontrol (Prefix veya Slash)
        """Execute the yetki_ekle command.\n\n**Usage:** `{prefix}yetki_ekle`"""
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await interaction.followup.send(embed=EmbedBuilder(title="❌ Hata", description=f"`{_display_command_name(komut_adi)}` adında bir komut bulunamadı.", color=discord.Color.red()).build(), ephemeral=True)
        komut_adi = canonical
        row = await self.bot.db.fetchone("SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(interaction.guild.id), komut_adi)
            
        allowed_roles = []
        if row and row[0]:
            try:
                allowed_roles = json.loads(row[0])
            except (json.JSONDecodeError, TypeError) as e:
                log.warning("Bozuk allowed_roles JSON'u (yetki ekle), [] fallback kullanılıyor: %s", e)
                pass
                
        if str(rol.id) not in allowed_roles:
            allowed_roles.append(str(rol.id))
            
        roles_json = json.dumps(allowed_roles)
        
        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 1, ?)
                            ON CONFLICT(guild_id, command_name) 
                            DO UPDATE SET allowed_roles=excluded.allowed_roles''',
                         str(interaction.guild.id), komut_adi, roles_json)
            
        await interaction.followup.send(embed=EmbedBuilder(title="✅ Yetki Verildi", description=f"`{komut_adi}` komutu artık {rol.mention} rolü tarafından kullanılabilir.", color=discord.Color.green()).build())

    @yetki_group.command(name="kaldir", description="Bir komutun yetkisini belirli bir rolden alır")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    @app_commands.describe(
        komut_adi="Yetkisi kaldırılacak komutun adı",
        rol="Yetkisi kaldırılacak rol",
    )
    async def yetki_kaldir(self, interaction: discord.Interaction, komut_adi: str, rol: discord.Role):
        await interaction.response.defer(ephemeral=True)
        """Execute the yetki_kaldir command.\n\n**Usage:** `{prefix}yetki_kaldir`"""
        # Varlik denetimi yok: kanonik kok ad yoksa ham girdiyle bak
        # (eski nitelikli-adli satirlar da bulunabilsin).
        komut_adi = _canonical_command_name(self.bot, komut_adi) or komut_adi
        row = await self.bot.db.fetchone("SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(interaction.guild.id), komut_adi)
            
        if not row or not row[0]:
            return await interaction.followup.send(embed=EmbedBuilder(title="❌ Hata", description="Bu komut için atanmış özel bir rol bulunamadı.", color=discord.Color.red()).build(), ephemeral=True)
            
        try:
            allowed_roles = json.loads(row[0])
        except (json.JSONDecodeError, TypeError) as e:
            log.warning("Bozuk allowed_roles JSON'u (yetki kaldir), [] fallback kullaniliyor: %s", e)
            allowed_roles = []
            
        if str(rol.id) in allowed_roles:
            allowed_roles.remove(str(rol.id))
            
        roles_json = json.dumps(allowed_roles)
        
        await self.bot.db.execute("UPDATE command_permissions SET allowed_roles = ? WHERE guild_id = ? AND command_name = ?", 
                         roles_json, str(interaction.guild.id), komut_adi)
            
        await interaction.followup.send(embed=EmbedBuilder(title="✅ Yetki Kaldırıldı", description=f"`{komut_adi}` komutu için {rol.mention} yetkisi kaldırıldı.", color=discord.Color.green()).build())
        
    @yetki_group.command(name="listele", description="Sunucudaki özelleştirilmiş komut yetkilerini listeler")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    async def yetki_listele(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        """Execute the yetki_listele command.\n\n**Usage:** `{prefix}yetki_listele`"""
        rows = await self.bot.db.fetchall("SELECT command_name, allowed_roles FROM command_permissions WHERE guild_id = ?", str(interaction.guild.id))
                
        if not rows:
            return await interaction.followup.send("ℹ️ Bu sunucu için ayarlanmış özel bir komut yetkisi bulunmuyor.")
            
        embed = discord.Embed(title="🛡️ Özel Komut Yetkileri", color=discord.Color.blue())
        for row in rows:
            cmd_name, roles_str = row["command_name"], row["allowed_roles"]
            if not roles_str or roles_str == '[]':
                continue
            try:
                role_ids = json.loads(roles_str)
                roles_mentions = [f"<@&{r_id}>" for r_id in role_ids]
                embed.add_field(name=f"/{cmd_name}", value=", ".join(roles_mentions), inline=False)
            except (json.JSONDecodeError, TypeError) as e:
                log.warning("Bozuk allowed_roles JSON'u (yetki listele), satir atlaniyor: %s", e)
                pass
                
        if not embed.fields:
            return await interaction.followup.send("ℹ️ Bu sunucu için ayarlanmış özel bir komut yetkisi bulunmuyor.")
            
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="komut-kapat", description="Belirtilen komutu sunucu genelinde kapatır.")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    @app_commands.describe(komut_adi="Kapatılacak komutun adı")
    async def komut_kapat(self, interaction: discord.Interaction, komut_adi: str):
        await interaction.response.defer(ephemeral=True)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await interaction.followup.send(f"❌ `{_display_command_name(komut_adi)}` adında bir komut bulunamadı.", ephemeral=True)
        komut_adi = canonical
        
        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 0, '[]')
                            ON CONFLICT(guild_id, command_name) 
                            DO UPDATE SET is_enabled=0''', str(interaction.guild.id), komut_adi)
        
        await interaction.followup.send(embed=discord.Embed(
            title="🚫 Komut Kapatıldı",
            description=f"`{komut_adi}` komutu sunucu genelinde tamamen devre dışı bırakıldı.",
            color=discord.Color.red()
        ))

    @app_commands.command(name="komut-ac", description="Kapatılmış bir komutu sunucu genelinde tekrar aktif eder.")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    @app_commands.describe(komut_adi="Açılacak komutun adı")
    async def komut_ac(self, interaction: discord.Interaction, komut_adi: str):
        await interaction.response.defer(ephemeral=True)
        canonical = _canonical_command_name(self.bot, komut_adi)
        if canonical is None:
            return await interaction.followup.send(f"❌ `{_display_command_name(komut_adi)}` adında bir komut bulunamadı.", ephemeral=True)
        komut_adi = canonical
                
        await self.bot.db.execute('''INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
                            VALUES (?, ?, 1, '[]')
                            ON CONFLICT(guild_id, command_name) 
                            DO UPDATE SET is_enabled=1''', str(interaction.guild.id), komut_adi)
        
        await interaction.followup.send(embed=discord.Embed(
            title="✅ Komut Açıldı",
            description=f"`{komut_adi}` komutu sunucu genelinde tekrar aktif edildi.",
            color=discord.Color.green()
        ))

    panel_yetki_group = app_commands.Group(name="panel-yetki", description="Web paneli erişim yetkilerini yönetin")

    @panel_yetki_group.command(name="ekle", description="Belirli bir role veya üyeye web panel yetkisi tanımlar.")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    @app_commands.choices(seviye=[
        app_commands.Choice(name="Okuma (Read)", value="read"),
        app_commands.Choice(name="Yazma/Düzenleme (Write)", value="write")
    ])
    @app_commands.describe(
        hedef="Panel yetkisi verilecek rol veya üye",
        seviye="Panel erişim seviyesi: Okuma veya Yazma/Düzenleme",
    )
    async def panel_yetki_ekle(self, interaction: discord.Interaction, hedef: discord.Role | discord.Member | discord.User, seviye: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)
        hedef_id = str(hedef.id)
        hedef_type = "role" if isinstance(hedef, discord.Role) else "user"
        
        await self.bot.db.execute('''INSERT INTO panel_access_controls (guild_id, target_id, target_type, permission_level)
                     VALUES (?, ?, ?, ?)
                     ON CONFLICT(guild_id, target_id)
                     DO UPDATE SET permission_level = excluded.permission_level, target_type = excluded.target_type''',
                  str(interaction.guild.id), hedef_id, hedef_type, seviye.value)
                  
        embed = discord.Embed(
            title="🛡️ Panel Yetkisi Verildi",
            description=f"{hedef.mention} için web paneli yetkisi tanımlandı.\n**Seviye:** `{seviye.name}`",
            color=discord.Color.green()
        )
        await interaction.followup.send(embed=embed)

    @panel_yetki_group.command(name="sil", description="Belirli bir rolün veya üyenin web panel yetkisini kaldırır.")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    @app_commands.describe(hedef="Panel yetkisi kaldırılacak rol veya üye")
    async def panel_yetki_sil(self, interaction: discord.Interaction, hedef: discord.Role | discord.Member | discord.User):
        await interaction.response.defer(ephemeral=True)
        await self.bot.db.execute("DELETE FROM panel_access_controls WHERE guild_id = ? AND target_id = ?", 
                                  str(interaction.guild.id), str(hedef.id))
        
        embed = discord.Embed(
            title="🗑️ Panel Yetkisi Kaldırıldı",
            description=f"{hedef.mention} için web paneli yetkisi başarıyla silindi.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

    @panel_yetki_group.command(name="listele", description="Web panel yetkisi olan kişi ve rolleri listeler.")
    @app_commands.default_permissions(administrator=True)
    @kumiho_app_check("owner")
    async def panel_yetki_listele(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        rows = await self.bot.db.fetchall("SELECT target_id, target_type, permission_level FROM panel_access_controls WHERE guild_id = ?", str(interaction.guild.id))
        if not rows:
            return await interaction.followup.send(embed=discord.Embed(
                title="🛡️ Panel Yetkileri",
                description="ℹ️ Bu sunucu için ayarlanmış özel bir web paneli yetkisi bulunmuyor.",
                color=discord.Color.blue()
            ))
            
        embed = discord.Embed(title="🛡️ Web Paneli Yetkileri", color=discord.Color.blue())
        for row in rows:
            target_id, target_type, perm_level = row["target_id"], row["target_type"], row["permission_level"]
            mention = f"<@&{target_id}>" if target_type == "role" else f"<@{target_id}>"
            embed.add_field(name=f"Yetki: {perm_level.capitalize()}", value=mention, inline=False)
            
        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Permissions(bot))
