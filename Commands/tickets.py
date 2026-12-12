from __future__ import annotations
"""
Commands/tickets.py
--------------------
Server-scoped, database-backed, modal-based modern support ticket system.
"""

from core.checks import kumiho_check
from core.i18n import normalize_locale, t
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
import asyncio
import inspect
import io
import json
import logging
import base64

import discord
from discord import app_commands
from discord.app_commands.translator import locale_str
from discord.ext import commands, tasks

log = logging.getLogger(__name__)


def _loc(locale=None) -> str:
    """Normalize an explicit locale; unset preserves the legacy Turkish default."""
    return normalize_locale(locale) if locale else "tr"


async def _resolve_loc(db, interaction=None, user_id=None, guild_id=None) -> str:
    """Resolve the effective locale once per handler; fall back to ``tr``.

    DBs without the async locale API (legacy/mocked surfaces) skip
    resolution entirely so pre-i18n behavior is preserved.
    """
    if db is None or not inspect.iscoroutinefunction(getattr(db, "get_user_locale", None)):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        uid = user_id if user_id is not None else getattr(getattr(interaction, "user", None), "id", None)
        gid = guild_id
        if gid is None and interaction is not None:
            gid = getattr(getattr(interaction, "guild", None), "id", None) or getattr(interaction, "guild_id", None)
        return await resolve_locale(db, user_id=uid, guild_id=gid, interaction=interaction)
    except Exception as exc:
        log.warning("ticket locale resolution failed; continuing in tr: %s", exc)
        return "tr"


def _set_button_labels(view, labels: dict) -> None:
    """Apply localized button labels by custom_id (labels are fixed at build time)."""
    for child in view.children:
        label = labels.get(getattr(child, "custom_id", None))
        if label is not None:
            child.label = label


def _col(row, name, default=None):
    """Safely read a column from a row-like object (default when missing)."""
    if row is None:
        return default
    try:
        return row[name]
    except (KeyError, IndexError, TypeError):
        return default


def _parse_id_list(raw) -> list[str]:
    """Convert a field stored as a JSON list or a single ID into an ID list."""
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        parsed = raw
    if isinstance(parsed, list):
        return [str(item) for item in parsed]
    return [str(parsed)]


async def ticket_close_authorized(interaction, db) -> bool:
    """Ticket close authorization: ticket owner, claiming staff, support
    role/users, or administrators. Fail-closed (False) on DB errors."""
    user = getattr(interaction, "user", None)
    guild = getattr(interaction, "guild", None)
    channel = getattr(interaction, "channel", None)
    if user is None or guild is None or channel is None or db is None:
        return False
    if getattr(user.guild_permissions, "administrator", False):
        return True
    try:
        active = await db.fetchone(
            "SELECT * FROM active_tickets WHERE channel_id=?", str(channel.id)
        )
        owner_id = _col(active, "owner_id")
        claimed_by = _col(active, "claimed_by")
        if owner_id is None and getattr(channel, "topic", None) and str(channel.topic).isdigit():
            owner_id = channel.topic
        if str(user.id) in {str(v) for v in (owner_id, claimed_by) if v is not None}:
            return True
        settings = await db.fetchone(
            "SELECT * FROM ticket_settings WHERE guild_id=?", str(guild.id)
        )
        if settings:
            if str(user.id) in _parse_id_list(_col(settings, "support_user_ids")):
                return True
            support_roles = set(_parse_id_list(_col(settings, "support_role_id")))
            user_roles = {str(r.id) for r in (getattr(user, "roles", None) or [])}
            return bool(support_roles & user_roles)
    except Exception:
        log.warning("ticket_close_authorized query failed; access denied", exc_info=True)
        return False
    return False


def _ticket_view_db(view, interaction):
    cog = getattr(view, "cog", None)
    bot = getattr(cog, "bot", None) if cog is not None else None
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        db = getattr(getattr(interaction, "client", None), "db", None)
    return db


async def generate_html_transcript(channel, bot, locale=None):
    loc = _loc(locale)
    # A simple but clean HTML template
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>{t("ticket.transcript_doc_title", loc, channel=channel.name)}</title>
        <style>
            body {{ background-color: #36393f; color: #dcddde; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 20px; }}
            .message {{ display: flex; margin-bottom: 20px; }}
            .avatar {{ width: 40px; height: 40px; border-radius: 50%; margin-right: 15px; object-fit: cover; }}
            .content {{ display: flex; flex-direction: column; }}
            .header {{ display: flex; align-items: baseline; }}
            .username {{ font-weight: 600; color: #fff; margin-right: 10px; font-size: 1.1em; }}
            .timestamp {{ font-size: 0.8em; color: #72767d; }}
            .text {{ margin-top: 5px; line-height: 1.4; word-wrap: break-word; }}
            .attachment {{ margin-top: 5px; max-width: 400px; border-radius: 5px; }}
        </style>
    </head>
    <body>
        <h2>{t("ticket.transcript_heading", loc, channel=channel.name)}</h2>
        <hr style="border: 1px solid #42464D; margin-bottom: 20px;">
    """
    
    try:
        async for m in channel.history(limit=1000, oldest_first=True):
            msg_time = m.created_at.strftime("%Y-%m-%d %H:%M:%S")
            content = m.clean_content.replace('\n', '<br>')
            avatar_url = m.author.display_avatar.url if m.author.display_avatar else "https://cdn.discordapp.com/embed/avatars/0.png"
            
            attachments_html = ""
            for a in m.attachments:
                if a.content_type and a.content_type.startswith("image/"):
                    try:
                        img_bytes = await a.read()
                        b64 = base64.b64encode(img_bytes).decode('utf-8')
                        attachments_html += f'<br><img src="data:{a.content_type};base64,{b64}" class="attachment">'
                    except Exception:
                        attachments_html += f'<br><a href="{a.url}" style="color: #00aff4;">[{t("ticket.transcript_image_failed", loc)}]</a>'
                else:
                    attachments_html += f'<br><a href="{a.url}" style="color: #00aff4;">{t("ticket.transcript_attachment", loc, filename=a.filename)}</a>'
            
            html += f"""
            <div class="message">
                <img src="{avatar_url}" class="avatar">
                <div class="content">
                    <div class="header">
                        <span class="username">{m.author.display_name}</span>
                        <span class="timestamp">{msg_time}</span>
                    </div>
                    <div class="text">{content}{attachments_html}</div>
                </div>
            </div>
            """
    except Exception:
        log.exception("Could not read transcript channel history (channel=%s)", getattr(channel, "id", "?"))

    html += "</body></html>"
    return html


class TicketReasonModal(discord.ui.Modal, title='Destek Talebi Aç'):
    reason = discord.ui.TextInput(
        label='Lütfen iletişime geçme sebebinizi belirtin',
        style=discord.TextStyle.paragraph,
        placeholder='Örn: Üyeliğim hakkında bir sorun yaşıyorum...',
        required=True,
        max_length=1000
    )

    def __init__(self, cog, guild, category, support_roles, support_users, admin_roles, ticket_counter):
        super().__init__()
        self.cog = cog
        self.guild = guild
        self.category = category
        self.support_roles = support_roles
        self.support_users = support_users
        self.admin_roles = admin_roles
        self.ticket_counter = ticket_counter

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        user = interaction.user
        g_id = str(self.guild.id)
        
        # Check active tickets
        active = await self.cog.bot.db.fetchall("SELECT ticket_id FROM active_tickets WHERE guild_id=? AND owner_id=? AND status='open'", g_id, str(user.id))
        if len(active) >= 3:
            return await interaction.followup.send("❌ Aynı anda en fazla 3 aktif bilet açabilirsiniz.", ephemeral=True)
            
        ticket_num = self.ticket_counter + 1
        ticket_id = f"{ticket_num:03d}-{user.name}"
        
        # Update counter
        await self.cog.bot.db.execute("UPDATE ticket_settings SET ticket_counter=? WHERE guild_id=?", ticket_num, g_id)
        
        overwrites = {
            self.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            self.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }

        for role in self.support_roles:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            
        for member in self.support_users:
            overwrites[member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            
        for role in self.admin_roles:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        try:
            ticket_channel = await self.guild.create_text_channel(
                name=ticket_id,
                category=self.category,
                overwrites=overwrites,
                topic=str(user.id), # keeping user ID in topic as fallback
                reason=f"Ticket opened by {user.name}"
            )
        except Exception as e:
            log.exception("Ticket kanalı oluşturulamadı (guild=%s, user=%s)", g_id, user.id)
            return await interaction.followup.send("❌ Kanal oluşturulurken bir hata oluştu. Lütfen daha sonra tekrar deneyin.", ephemeral=True)

        await self.cog.bot.db.execute(
            "INSERT INTO active_tickets (ticket_id, guild_id, channel_id, owner_id, reason, status) VALUES (?, ?, ?, ?, ?, ?)",
            ticket_id, g_id, str(ticket_channel.id), str(user.id), self.reason.value, 'open'
        )

        if hasattr(self.cog.bot, "db"):
            await self.cog.bot.db.log_db_event(
                guild_id=g_id,
                event_type="ticket_create",
                setting_key="ticket_create_on",
                user_id=str(user.id),
                details={
                    "username": str(user.id),
                    "text": f"Bilet Açıldı\nKategori: {self.category.name if self.category else 'Yok'}\nSebep: {self.reason.value}"
                },
                channel_id=str(ticket_channel.id)
            )

        await interaction.followup.send(f"✅ Biletiniz başarıyla açıldı: {ticket_channel.mention}", ephemeral=True)

        mentions = " ".join([r.mention for r in self.support_roles] + [m.mention for m in self.support_users])
        if not mentions:
            mentions = "Yetkililer"
            
        embed = standard_embed(
            title=f"🎟️ Destek Talebi: {ticket_id}",
            description=(
                f"Merhaba {user.mention}, destek sistemine hoş geldiniz!\n"
                f"Yetkili ekibimiz ({mentions}) en kısa sürede sizinle ilgilenecektir.\n\n"
                f"**Belirtilen Sebep:**\n```{self.reason.value}```\n\n"
                "Talebiniz çözüme ulaştığında aşağıdaki butonu kullanarak kapatabilirsiniz."
            ),
            color=discord.Color.blue(),
            thumbnail_url=user.display_avatar.url if user.display_avatar else None,
            footer="Sadece yetkililer ve bilet sahibi bu kanalı görebilir.",
        )
        close_view = TicketCloseView(self.cog, ticket_id)
        await ticket_channel.send(content=f"{user.mention}", embed=embed, view=close_view)


# ── UX-D bilet üye yönetimi: buton -> UserSelect -> onay ─────────────────────

class TicketMemberConfirmView(discord.ui.View):
    """Üye ekle/çıkar onayı; onay anında yetki yeniden doğrulanır."""

    def __init__(self, cog, owner_id: int, action: str, member_id: int) -> None:
        super().__init__(timeout=120)
        self.cog = cog
        self.owner_id = owner_id
        self.action = action  # "add" | "remove"
        self.member_id = member_id
        self._done = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Bu onayı yalnızca işlemi başlatan kişi kullanabilir.", ephemeral=True)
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

    @discord.ui.button(label="Onayla", emoji="✅", style=discord.ButtonStyle.success, custom_id="ticket_member_confirm_btn")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send("Bu onay zaten kullanıldı.", ephemeral=True)
        cog = self.cog or interaction.client.get_cog("Tickets")
        if cog is None or interaction.guild is None or interaction.channel is None:
            return await interaction.followup.send("❌ Bilet paneli bulunamadı.", ephemeral=True)
        if not await cog._can_manage_ticket(interaction.guild, interaction.channel, interaction.user):
            return await interaction.followup.send("❌ Yetki yok: bilet sahibi veya yetkili olmalısınız.", ephemeral=True)
        member = interaction.guild.get_member(self.member_id)
        if member is None:
            return await interaction.followup.send("❌ Üye bu sunucuda bulunamadı.", ephemeral=True)
        # UX-I: yetki dogrulamasindan sonra, yurutmeden ONCE sahiplen; ikinci
        # eszamanli tiklama (veya Vazgec yarisi) ayni onayi tekrar calistiramaz.
        if self._done:
            return await interaction.followup.send("Bu onay zaten kullanıldı.", ephemeral=True)
        self._done = True
        if self.action == "add":
            await interaction.channel.set_permissions(member, view_channel=True, send_messages=True, read_message_history=True)
            text = f"✅ {member.mention} bilete eklendi."
        else:
            await interaction.channel.set_permissions(member, overwrite=None)
            text = f"✅ {member.mention} biletten çıkarıldı."
        await self._finish(interaction, text)

    @discord.ui.button(label="Vazgeç", emoji="❌", style=discord.ButtonStyle.danger, custom_id="ticket_member_cancel_btn")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._done:
            return await interaction.followup.send("Bu onay zaten kullanıldı.", ephemeral=True)
        await self._finish(interaction, "↩️ İşlem iptal edildi; hiçbir değişiklik yapılmadı.")


class TicketMemberSelectView(discord.ui.View):
    """Eklenecek/çıkarılacak üyeyi UserSelect ile seçtirir."""

    def __init__(self, cog, owner_id: int, action: str) -> None:
        super().__init__(timeout=120)
        self.cog = cog
        self.owner_id = owner_id
        self.action = action
        self.user_select = discord.ui.UserSelect(placeholder="Üye seçin…", min_values=1, max_values=1)
        self.user_select.callback = self._on_select
        self.add_item(self.user_select)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Bu menüyü yalnızca işlemi başlatan kişi kullanabilir.", ephemeral=True)
            return False
        return True

    async def _on_select(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        member = self.user_select.values[0]
        verb = "eklenecek" if self.action == "add" else "çıkarılacak"
        view = TicketMemberConfirmView(self.cog, self.owner_id, self.action, member.id)
        await interaction.followup.send(
            f"👤 **{member.display_name}** bilete {verb}. Onaylıyor musunuz?",
            view=view, ephemeral=True,
        )


class TicketCloseView(discord.ui.View):
    def __init__(self, cog: "Tickets", ticket_id: str = None) -> None:
        super().__init__(timeout=None)
        self.cog = cog
        self.ticket_id = ticket_id

    @discord.ui.button(
        label="🙋‍♂️ Sahiplen",
        style=discord.ButtonStyle.primary,
        custom_id="claim_ticket_btn",
    )
    async def claim_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await interaction.response.defer()
        channel = interaction.channel
        guild = interaction.guild
        g_id = str(guild.id)
        
        # Check if already claimed
        active = await self.cog.bot.db.fetchone("SELECT * FROM active_tickets WHERE channel_id=?", str(channel.id))
        if not active:
            return await interaction.followup.send("❌ Bilet veritabanında bulunamadı.", ephemeral=True)
        
        if active["claimed_by"]:
            return await interaction.followup.send(f"❌ Bu bilet zaten <@{active['claimed_by']}> tarafından sahiplenilmiş.", ephemeral=True)

        settings = await self.cog.bot.db.fetchone("SELECT support_role_id, support_user_ids FROM ticket_settings WHERE guild_id=?", g_id)
        
        is_support = False
        support_roles_list = []
        support_users_list = []
        if settings:
            if "support_user_ids" in settings.keys() and settings["support_user_ids"]:
                try:
                    import json
                    parsed_u = json.loads(settings["support_user_ids"])
                    if isinstance(parsed_u, list):
                        support_users_list = parsed_u
                        if str(interaction.user.id) in parsed_u:
                            is_support = True
                except Exception: pass
            if "support_role_id" in settings.keys() and settings["support_role_id"]:
                try:
                    import json
                    parsed_r = json.loads(settings["support_role_id"])
                    if isinstance(parsed_r, list):
                        support_roles_list = parsed_r
                        for r_id in parsed_r:
                            role = guild.get_role(int(r_id))
                            if role and role in interaction.user.roles:
                                is_support = True
                    else:
                        support_roles_list = [settings["support_role_id"]]
                        role = guild.get_role(int(settings["support_role_id"]))
                        if role and role in interaction.user.roles: is_support = True
                except Exception:
                    support_roles_list = [settings["support_role_id"]]
                    role = guild.get_role(int(settings["support_role_id"]))
                    if role and role in interaction.user.roles: is_support = True
        
        is_admin = interaction.user.guild_permissions.administrator
        
        if not (is_support or is_admin):
            return await interaction.followup.send("❌ Bu bileti sahiplenme yetkiniz yok.", ephemeral=True)
            
        # İzinleri güncelle: Destek rollerinin ve kullanıcıların odadaki yetkisini sıfırla
        for r_id in support_roles_list:
            role = guild.get_role(int(r_id))
            if role: await channel.set_permissions(role, overwrite=None)
        for u_id in support_users_list:
            user_obj = guild.get_member(int(u_id))
            if user_obj: await channel.set_permissions(user_obj, overwrite=None)
            
        await channel.set_permissions(interaction.user, view_channel=True, send_messages=True, read_message_history=True)
        
        # DB güncelle
        await self.cog.bot.db.execute("UPDATE active_tickets SET claimed_by=? WHERE ticket_id=? AND guild_id=?", str(interaction.user.id), active["ticket_id"], g_id)
        
        if hasattr(self.cog.bot, "db"):
            await self.cog.bot.db.log_db_event(
                guild_id=g_id,
                event_type="ticket_claim",
                setting_key="ticket_create_on", # Using ticket_create_on as the toggle for simplicity
                user_id=str(interaction.user.id),
                details={
                    "username": str(interaction.user.id),
                    "text": f"Bilet Sahiplenildi\nBilet ID: {active['ticket_id']}\nSahiplenen: {interaction.user.mention}"
                },
                channel_id=str(channel.id)
            )
        
        button.disabled = True
        button.style = discord.ButtonStyle.secondary
        button.label = "Sahiplenildi"
        await interaction.message.edit(view=self)
        
        await channel.send(f"🛡️ **Bu bilet {interaction.user.mention} tarafından sahiplenildi!**\nArtık sadece bilet sahibi, işlemi üstlenen yetkili ve üst düzey yöneticiler burayı görebilir.")

    @discord.ui.button(
        label="Ticketi Kapat",
        style=discord.ButtonStyle.danger,
        emoji="🔒",
        custom_id="close_ticket_btn",
    )
    async def close_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if not await ticket_close_authorized(interaction, _ticket_view_db(self, interaction)):
            return await interaction.response.send_message(
                "❌ Bu bileti kapatma yetkiniz yok.", ephemeral=True
            )
        confirm_view = TicketConfirmCloseView(self.cog)
        await interaction.response.send_message(
            "⚠️ Bu bileti kapatmak istediğinize emin misiniz?",
            view=confirm_view,
            ephemeral=True,
        )


    async def _open_member_select(self, interaction: discord.Interaction, action: str) -> None:
        cog = self.cog or interaction.client.get_cog("Tickets")
        if cog is None or interaction.guild is None or interaction.channel is None:
            return await interaction.response.send_message("❌ Bilet paneli bulunamadı.", ephemeral=True)
        if not await cog._can_manage_ticket(interaction.guild, interaction.channel, interaction.user):
            return await interaction.response.send_message("❌ Yetki yok: bilet sahibi veya yetkili olmalısınız.", ephemeral=True)
        view = TicketMemberSelectView(cog, interaction.user.id, action)
        await interaction.response.send_message("👤 Üye seçin:", view=view, ephemeral=True)

    @discord.ui.button(
        label="Üye Ekle",
        style=discord.ButtonStyle.secondary,
        emoji="👤",
        custom_id="add_member_ticket_btn",
    )
    async def add_member(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._open_member_select(interaction, "add")

    @discord.ui.button(
        label="Üye Çıkar",
        style=discord.ButtonStyle.secondary,
        emoji="🚪",
        custom_id="remove_member_ticket_btn",
    )
    async def remove_member(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._open_member_select(interaction, "remove")


class TicketConfirmCloseView(discord.ui.View):
    def __init__(self, cog: "Tickets") -> None:
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Evet, Kapat",
        style=discord.ButtonStyle.danger,
        custom_id="confirm_close_btn",
    )
    async def confirm_close(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if not await ticket_close_authorized(interaction, _ticket_view_db(self, interaction)):
            return await interaction.response.send_message(
                "❌ Bu bileti kapatma yetkiniz yok.", ephemeral=True
            )
        await interaction.response.defer()

        channel = interaction.channel
        guild = interaction.guild
        g_id = str(guild.id)
        
        active_ticket = await self.cog.bot.db.fetchone("SELECT * FROM active_tickets WHERE channel_id=?", str(channel.id))
        
        html_content = await generate_html_transcript(channel, self.cog.bot)
        
        owner_id = None
        ticket_id = channel.name
        if active_ticket:
            owner_id = int(active_ticket["owner_id"])
            ticket_id = active_ticket["ticket_id"]
        elif channel.topic and channel.topic.isdigit():
            owner_id = int(channel.topic)
            
        owner = guild.get_member(owner_id) if owner_id else None

        # DM Owner
        if owner:
            try:
                embed_dm = standard_embed(
                    title="🎫 Bilet Kapatıldı",
                    description=f"**{guild.name}** sunucusundaki `{ticket_id}` numaralı biletiniz kapatıldı. Görüşme kaydı ektedir.",
                    color=discord.Color.red(),
                    thumbnail_url=guild.icon.url if guild.icon else None,
                    footer="Kumiho • Destek ve İletişim",
                )
                transcript_file = discord.File(
                    io.BytesIO(html_content.encode("utf-8")), 
                    filename=f"transcript-{ticket_id}.html"
                )
                await owner.send(embed=embed_dm, file=transcript_file)
            except Exception:
                log.warning("Transcript DM gonderimi basarisiz (ticket_id=%s)", ticket_id, exc_info=True)

        # Log channel
        settings = await self.cog.bot.db.fetchone("SELECT log_channel_id FROM ticket_settings WHERE guild_id=?", g_id)
        if settings and settings["log_channel_id"]:
            log_chan = guild.get_channel(int(settings["log_channel_id"]))
            if log_chan:
                try:
                    embed_log = standard_embed(
                        title="📋 Ticket Transkript",
                        description=(
                            f"Bilet `{ticket_id}` kapatıldı.\n"
                            f"Açan Kişi: <@{owner_id}>\n"
                            f"Kapatan: {interaction.user.mention}"
                        ),
                        color=discord.Color.dark_gray(),
                        thumbnail_url=guild.icon.url if guild.icon else None,
                        footer="Kumiho • Destek Kayıtları",
                    )
                    transcript_file = discord.File(
                        io.BytesIO(html_content.encode("utf-8")), 
                        filename=f"transcript-{ticket_id}.html"
                    )
                    await log_chan.send(embed=embed_log, file=transcript_file)
                except Exception:
                    log.warning("Transcript log kanalina gonderimi basarisiz (ticket_id=%s log_chan=%s)", ticket_id, getattr(log_chan, "id", log_chan), exc_info=True)

        # Update DB status
        if active_ticket:
            await self.cog.bot.db.execute("UPDATE active_tickets SET status='closed' WHERE ticket_id=? AND guild_id=?", ticket_id, g_id)

        if hasattr(self.cog.bot, "db"):
            await self.cog.bot.db.log_db_event(
                guild_id=g_id,
                event_type="ticket_close",
                setting_key="ticket_close_on",
                user_id=str(interaction.user.id),
                details={
                    "username": str(interaction.user.id),
                    "text": f"Bilet Kapatıldı\nBilet ID: {ticket_id}\nAçan: <@{owner_id}>" if owner_id else f"Bilet Kapatıldı\nBilet ID: {ticket_id}"
                },
                channel_id=str(channel.id)
            )

        await channel.send("🔒 Kanal 5 saniye içinde siliniyor...")
        await asyncio.sleep(5)
        try:
            await channel.delete(reason=f"Ticket closed by {interaction.user.name}")
        except Exception:
            pass

    @discord.ui.button(
        label="İptal",
        style=discord.ButtonStyle.secondary,
        custom_id="cancel_close_btn",
    )
    async def cancel_close(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if not await ticket_close_authorized(interaction, _ticket_view_db(self, interaction)):
            return await interaction.response.send_message(
                "❌ Bu onayı kullanma yetkiniz yok.", ephemeral=True
            )
        await interaction.message.delete()


class TicketOpenView(discord.ui.View):
    def __init__(self, cog: "Tickets") -> None:
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Ticket Aç",
        style=discord.ButtonStyle.blurple,
        emoji="🎟️",
        custom_id="open_ticket_btn",
    )
    async def open_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        guild = interaction.guild
        g_id = str(guild.id)
        
        settings = await self.cog.bot.db.fetchone("SELECT * FROM ticket_settings WHERE guild_id=?", g_id)
        if not settings:
            return await interaction.response.send_message("❌ Ticket sistemi bu sunucuda henüz ayarlanmamış.", ephemeral=True)
            
        category_id = settings["category_id"]
        category = guild.get_channel(int(category_id)) if category_id else None
        
        support_roles = []
        if settings and settings["support_role_id"]:
            try:
                import json
                parsed = json.loads(settings["support_role_id"])
                if isinstance(parsed, list):
                    for r_id in parsed:
                        role = guild.get_role(int(r_id))
                        if role: support_roles.append(role)
                else:
                    role = guild.get_role(int(settings["support_role_id"]))
                    if role: support_roles.append(role)
            except Exception:
                role = guild.get_role(int(settings["support_role_id"]))
                if role: support_roles.append(role)

        support_users = []
        if "support_user_ids" in settings.keys() and settings["support_user_ids"]:
            try:
                import json
                parsed = json.loads(settings["support_user_ids"])
                if isinstance(parsed, list):
                    for u_id in parsed:
                        member = guild.get_member(int(u_id))
                        if member: support_users.append(member)
            except Exception:
                pass
        
        # Fetch admin roles
        admin_roles = []
        if settings and "admin_role_id" in settings.keys() and settings["admin_role_id"]:
            try:
                import json
                parsed = json.loads(settings["admin_role_id"])
                if isinstance(parsed, list):
                    for r_id in parsed:
                        role = guild.get_role(int(r_id))
                        if role: admin_roles.append(role)
                else:
                    role = guild.get_role(int(settings["admin_role_id"]))
                    if role: admin_roles.append(role)
            except Exception:
                role = guild.get_role(int(settings["admin_role_id"]))
                if role: admin_roles.append(role)
        
        ticket_counter = settings["ticket_counter"] or 0

        modal = TicketReasonModal(self.cog, guild, category, support_roles, support_users, admin_roles, ticket_counter)
        await interaction.response.send_modal(modal)


class Tickets(commands.Cog):
    category = "Destek ve İletişim"
    category_emoji = "🎫"
    """
    State-of-the-art server-scoped button ticket support system.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Destek ve İletişim"
        self.category_emoji = "🎫"
        self.bot = bot


    async def cog_load(self) -> None:
        self.cleanup_task.start()

    def cog_unload(self) -> None:
        self.cleanup_task.cancel()

    @tasks.loop(minutes=30)
    async def cleanup_task(self):
        # Hayalet odaları temizle
        try:
            # 1. Kapalı durumdaki biletlerin kanallarını ve kayıtlarını temizle
            closed_tickets = await self.bot.db.fetchall("SELECT channel_id, guild_id, ticket_id FROM active_tickets WHERE status='closed'")
            for t in closed_tickets:
                guild = self.bot.get_guild(int(t["guild_id"]))
                if guild:
                    chan = guild.get_channel(int(t["channel_id"]))
                    if chan:
                        try:
                            await chan.delete(reason="Cleanup of ghost ticket channel")
                        except discord.NotFound:
                            pass
                        except Exception as e:
                            log.error(f"Failed to delete ghost channel {chan.id}: {e}")
                # Remove from db to not check again
                await self.bot.db.execute("DELETE FROM active_tickets WHERE ticket_id=? AND guild_id=?", t["ticket_id"], t["guild_id"])
                
            # 2. Açık olup, Discord üzerinden manuel olarak (sağ tık -> sil) ile silinmiş biletleri DB'den temizle
            open_tickets = await self.bot.db.fetchall("SELECT channel_id, guild_id, ticket_id FROM active_tickets WHERE status='open'")
            for t in open_tickets:
                guild = self.bot.get_guild(int(t["guild_id"]))
                if guild:
                    chan = guild.get_channel(int(t["channel_id"]))
                    if chan is None:
                        # Fetch ile doğrula (önbellekte olmayabilir)
                        try:
                            chan_test = await guild.fetch_channel(int(t["channel_id"]))
                        except discord.NotFound:
                            chan_test = None
                        except discord.Forbidden:
                            chan_test = True # Yetki yoksa var sayalım
                        except Exception:
                            chan_test = True
                            
                        if chan_test is None:
                            await self.bot.db.execute("DELETE FROM active_tickets WHERE ticket_id=? AND guild_id=?", t["ticket_id"], t["guild_id"])
                            log.info(f"Manuel silinmiş Ghost Ticket temizlendi: {t['ticket_id']}")
                            
        except Exception as e:
            log.error(f"Ticket cleanup error: {e}")

    @cleanup_task.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    # ── Slash + prefix (hibrit) komutlar ─────────────────────────────────
    # Tek implementasyon hem `/ticket ...` hem `f.ticket ...` yolunu besler;
    # prefix kullanımı geriye dönük uyumluluk için korunmuştur.

    async def _member_is_staff(self, guild, member) -> bool:
        """Üye bilet ekibi (yönetici / destek rolü / destek kullanıcısı) mi?"""
        perms = member.guild_permissions
        if perms.administrator or perms.manage_channels:
            return True
        settings = await self.bot.db.fetchone(
            "SELECT support_role_id, support_user_ids FROM ticket_settings WHERE guild_id=?",
            str(guild.id),
        )
        if not settings:
            return False
        if str(member.id) in _parse_id_list(_col(settings, "support_user_ids")):
            return True
        member_roles = {str(r.id) for r in member.roles}
        return any(rid in member_roles for rid in _parse_id_list(_col(settings, "support_role_id")))

    async def _ticket_owner(self, channel) -> tuple[bool, int]:
        """(bilet kanalı mı, sahip id). DB kaydı yoksa topic'teki ID'ye düşer."""
        active_ticket = await self.bot.db.fetchone(
            "SELECT owner_id FROM active_tickets WHERE channel_id=?", str(channel.id)
        )
        if active_ticket is None and not (channel.name or "").startswith("ticket-"):
            return False, 0
        owner_id = 0
        if active_ticket is not None:
            owner_id = int(_col(active_ticket, "owner_id") or 0)
        elif channel.topic and channel.topic.isdigit():
            owner_id = int(channel.topic)
        return True, owner_id

    async def _can_manage_ticket(self, guild, channel, member) -> bool:
        """Bilet sahibi veya yetkili (ekip) üye yönetimi yapabilir; komut+panel ortak yolu."""
        # UX-I: once kanalın bilet kanali oldugunu dogrula. Komut yolu bunu
        # ayrica kontrol ediyordu ama panel yolu yalniz bu yardimciyi
        # kullaniyordu; support-role uye adi ticket-* ile baslayan herhangi
        # bir kanalda uye ekle/cikara onayi acabilirdi.
        is_ticket, owner_id = await self._ticket_owner(channel)
        if not is_ticket:
            return False
        return member.id == owner_id or await self._member_is_staff(guild, member)

    @commands.hybrid_group(
        name="ticket",
        aliases=["bilet"],
        invoke_without_command=True,
        description="Destek bileti sistemini kurar ve yönetir",
    )
    @kumiho_check("owner")
    async def ticket_group(self, ctx: commands.Context) -> None:
        """Destek bileti kurulum panelini açar.

**Kullanım:** `{prefix}ticket` • `/ticket`"""
        await ctx.defer(ephemeral=True)
        from Commands.administration.setup import TicketSetupView
        embed = standard_embed(
            title="🎫 Ticket Sistemi Kurulumu",
            description=(
                "**Ticket Menüsü Gönder** butonuna tıklayarak kullanıcıların destek "
                "talebi açabileceği paneli mevcut kanala gönderebilirsiniz.\n\n"
                "Kategori, yetkili rolleri ve log kanalı **Web Dashboard** üzerinden "
                "yapılandırılır."
            ),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • Destek ve İletişim",
            fields=[
                ("Kurulum Paneli", "`/ticket` • `f.ticket`", True),
                ("Destek Paneli Gönder", "`/ticket setup` • `f.ticket setup`", True),
                ("Bilete Üye Ekle / Çıkar", "`/ticket add|remove`", True),
            ],
        )
        await ctx.send(embed=embed, view=TicketSetupView(self.bot))

    @ticket_group.command(
        name="setup",
        description="Destek panelini (Ticket Aç butonlu mesajı) bu kanala gönderir",
    )
    @kumiho_check("owner")
    async def ticket_setup(self, ctx: commands.Context) -> None:
        """Destek panelini mevcut kanala gönderir.

**Kullanım:** `{prefix}ticket setup` • `/ticket setup`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        settings = await self.bot.db.fetchone(
            "SELECT panel_title, panel_desc FROM ticket_settings WHERE guild_id=?", g_id
        )

        title = _col(settings, "panel_title") or "🎟️ Destek Merkezi"
        desc = _col(settings, "panel_desc") or (
            "Sorunuz mu var? Destek ekibimizle iletişime geçmek için aşağıdaki "
            "**Ticket Aç** butonuna tıklayın."
        )

        panel = standard_embed(
            title=title,
            description=desc,
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer="Kumiho • Destek Merkezi",
            fields=[
                (
                    "Nasıl çalışır?",
                    "1️⃣ **Ticket Aç** butonuna tıklayın\n"
                    "2️⃣ Açılan formda talebinizin sebebini yazın\n"
                    "3️⃣ Size özel bir destek kanalı açılır",
                    False,
                )
            ],
        )
        await ctx.channel.send(embed=panel, view=TicketOpenView(self))
        await ctx.send(
            embed=success_embed(
                "✅ Destek Paneli Gönderildi",
                f"Panel {ctx.channel.mention} kanalına gönderildi. Kullanıcılar artık "
                "buton üzerinden bilet açabilir.",
                thumbnail_url=thumb,
                footer="Kumiho • Destek ve İletişim",
            )
        )

    @ticket_group.command(
        name="add",
        description="Bir üyeyi mevcut destek biletine ekler",
    )
    @kumiho_check("owner")
    @app_commands.describe(member="Bilete eklenecek sunucu üyesi")
    async def ticket_add(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Bilete üye ekler.

**Kullanım:** `{prefix}ticket add <@üye>` • `/ticket add member:@üye`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if member is None:
            return await ctx.send(
                embed=usage_embed(f"{ctx.prefix}ticket add <@üye>", thumbnail_url=thumb)
            )

        is_ticket, _ = await self._ticket_owner(ctx.channel)
        if not is_ticket:
            return await ctx.send(
                embed=error_embed(
                    "❌ Bilet Kanalı Değil",
                    "Bu komut sadece destek bilet kanallarında kullanılabilir.",
                    thumbnail_url=thumb,
                )
            )

        if not await self._can_manage_ticket(ctx.guild, ctx.channel, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    "❌ Yetki Yok",
                    "Bu işlemi yapabilmek için bilet sahibi veya yetkili olmalısınız.",
                    thumbnail_url=thumb,
                )
            )

        await ctx.channel.set_permissions(
            member, view_channel=True, send_messages=True, read_message_history=True
        )
        await ctx.send(
            embed=success_embed(
                "✅ Üye Bilete Eklendi",
                f"{member.mention} artık bu bileti görüntüleyebilir ve yazabilir.",
                thumbnail_url=member.display_avatar.url if member.display_avatar else thumb,
                footer="Kumiho • Destek ve İletişim",
                fields=[
                    ("Bilet Kanalı", ctx.channel.mention, True),
                    ("Ekleyen", ctx.author.mention, True),
                ],
            )
        )

    @ticket_group.command(
        name="remove",
        description="Bir üyeyi mevcut destek biletinden çıkarır",
    )
    @kumiho_check("owner")
    @app_commands.describe(member="Biletten çıkarılacak sunucu üyesi")
    async def ticket_remove(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Biletten üye çıkarır.

**Kullanım:** `{prefix}ticket remove <@üye>` • `/ticket remove member:@üye`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if member is None:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}ticket remove <@üye>", thumbnail_url=thumb
                )
            )

        is_ticket, _ = await self._ticket_owner(ctx.channel)
        if not is_ticket:
            return await ctx.send(
                embed=error_embed(
                    "❌ Bilet Kanalı Değil",
                    "Bu komut sadece destek bilet kanallarında kullanılabilir.",
                    thumbnail_url=thumb,
                )
            )

        if not await self._can_manage_ticket(ctx.guild, ctx.channel, ctx.author):
            return await ctx.send(
                embed=error_embed(
                    "❌ Yetki Yok",
                    "Bu işlemi yapabilmek için bilet sahibi veya yetkili olmalısınız.",
                    thumbnail_url=thumb,
                )
            )

        await ctx.channel.set_permissions(member, overwrite=None)
        await ctx.send(
            embed=success_embed(
                "✅ Üye Biletten Çıkarıldı",
                f"{member.mention} artık bu bilet kanalını göremeyecek.",
                thumbnail_url=member.display_avatar.url if member.display_avatar else thumb,
                footer="Kumiho • Destek ve İletişim",
                fields=[
                    ("Bilet Kanalı", ctx.channel.mention, True),
                    ("Çıkaran", ctx.author.mention, True),
                ],
            )
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))
