from __future__ import annotations
from core.checks import kumiho_check, kumiho_app_check, evaluate_kumiho_permissions
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
import discord
from discord.ext import commands, tasks
from discord import app_commands
import datetime
import json
import time
import random
import logging

log = logging.getLogger(__name__)

_form_cooldowns: dict[int, float] = {}

# ---------------------------------------------------------
# UI COMPONENTS
# ---------------------------------------------------------

class ReasonModal(discord.ui.Modal):
    def __init__(self, action: str, submitter_id: int, original_message: discord.Message, form_data: dict, selected_role_id: str = None, bot=None):
        super().__init__(title=f"{'Onay' if action == 'approve' else 'Red'} Sebebi")
        self.action = action
        self.submitter_id = submitter_id
        self.original_message = original_message
        self.form_data = form_data
        self.selected_role_id = selected_role_id
        self.bot = bot

        self.reason_input = discord.ui.TextInput(
            label="Sebep (Opsiyonel)",
            style=discord.TextStyle.paragraph,
            required=False,
            placeholder="Bir sebep belirtmek isterseniz buraya yazın..."
        )
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        reason = self.reason_input.value or "Belirtilmedi"
        embed = self.original_message.embeds[0]
        
        if self.action == "approve":
            karar = f"✅ Onaylandı • {interaction.user.mention}"
            renk = discord.Color.green()
            dm_baslik = f"🎉 Form Başvurunuz Onaylandı: {self.form_data['title']}"
            
            form_type = self.form_data.get("form_type", 1)
                
            guild = interaction.guild
            user = guild.get_member(self.submitter_id) if guild else None

            if form_type == 2 and user and self.selected_role_id:
                role = guild.get_role(int(self.selected_role_id))
                if role:
                    try:
                        await user.add_roles(role, reason="Form Onaylandı")
                        embed.add_field(name="Sistem", value=f"{role.mention} rolü verildi.", inline=False)
                    except Exception:
                        log.exception("Form onayinda rol verilemedi")
                        embed.add_field(name="Sistem", value="Rol verilemedi. Lütfen daha sonra tekrar deneyin.", inline=False)
                        
            if form_type == 4:
                publish_channel_id = self.form_data.get("action_target")
                if publish_channel_id:
                    pub_channel = interaction.client.get_channel(int(publish_channel_id))
                    if pub_channel:
                        answers = []
                        for field in embed.fields:
                            if field.name not in ["Karar", "Sebep", "Sistem"]:
                                answers.append(field.value)
                        content = "\n\n".join(answers)
                        
                        pub_embed = discord.Embed(
                            description=f"📢 **{self.form_data['title']} ile bir itiraf!**\n\n{content}",
                            color=discord.Color.purple()
                        )
                        
                        pub_view = discord.ui.View()
                        pub_view.add_item(discord.ui.Button(
                            label="İtiraf Et",
                            style=discord.ButtonStyle.primary,
                            custom_id=f"trigger_btn_{self.form_data['form_id']}"
                        ))

                        try:
                            await pub_channel.send(embed=pub_embed, view=pub_view)
                            embed.add_field(name="Sistem", value=f"İçerik {pub_channel.mention} kanalında yayınlandı.", inline=False)
                        except Exception:
                            log.exception("Form yayinlama basarisiz")
                            embed.add_field(name="Sistem", value="Yayınlama başarısız. Lütfen daha sonra tekrar deneyin.", inline=False)

        else:
            karar = f"❌ Reddedildi • {interaction.user.mention}"
            renk = discord.Color.red()
            dm_baslik = f"😔 Form Başvurunuz Reddedildi: {self.form_data['title']}"

        embed.color = renk
        embed.add_field(name="Karar", value=karar, inline=False)
        embed.add_field(name="Sebep", value=reason, inline=False)

        await self.original_message.edit(embed=embed, view=None)

        dm_user = interaction.client.get_user(self.submitter_id)
        if dm_user:
            dm_embed = discord.Embed(title=dm_baslik, color=renk)
            dm_embed.add_field(name="Sebep", value=reason, inline=False)
            try:
                await dm_user.send(embed=dm_embed)
            except discord.Forbidden:
                log.warning("Form DM'i gonderilemedi, DM kapali olabilir (submitter_id=%s)", self.submitter_id)


class FormAdminSettingsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    @discord.ui.select(cls=discord.ui.RoleSelect, placeholder="Form Onay Yetkilisi Rolünü Seçin", min_values=1, max_values=1)
    async def select_role(self, interaction: discord.Interaction, select: discord.ui.RoleSelect):
        await interaction.response.defer(ephemeral=True)
        role = select.values[0]
        await self.bot.db.execute("INSERT OR REPLACE INTO form_admin_roles (guild_id, role_id) VALUES (?, ?)", str(interaction.guild_id), str(role.id))
        await interaction.edit_original_response(content=f"✅ Form yönetici yetkisi {role.mention} rolüne verildi. Artık bu role sahip olanlar formları onaylayıp reddedebilecek.")



class AdminReviewView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def _check_permissions(self, interaction: discord.Interaction) -> bool:
        if interaction.user.guild_permissions.administrator:
            return True
        role_data = await self.bot.db.fetchone("SELECT role_id FROM form_admin_roles WHERE guild_id=?", str(interaction.guild_id))
        if role_data:
            role_id = int(role_data[0])
            if any(r.id == role_id for r in interaction.user.roles):
                return True
        return False

    @discord.ui.button(label="Onayla", style=discord.ButtonStyle.success, custom_id="form_approve_adv")
    async def approve_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_permissions(interaction):
            return await interaction.response.send_message("Bunu yapmaya yetkiniz yok.", ephemeral=True)
            
        submitter_id, form_data, selected_role_id, publish_mode = await self._parse_state(interaction)
        if not form_data:
            return await interaction.response.send_message("Form veritabanında bulunamadı.", ephemeral=True)
            
        modal = ReasonModal("approve", submitter_id, interaction.message, form_data, selected_role_id, self.bot, publish_mode=publish_mode)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Reddet", style=discord.ButtonStyle.danger, custom_id="form_reject_adv")
    async def reject_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_permissions(interaction):
            return await interaction.response.send_message("Bunu yapmaya yetkiniz yok.", ephemeral=True)
            
        submitter_id, form_data, selected_role_id, _ = await self._parse_state(interaction)
        if not form_data:
            return await interaction.response.send_message("Form veritabanında bulunamadı.", ephemeral=True)
            
        modal = ReasonModal("reject", submitter_id, interaction.message, form_data, selected_role_id, self.bot)
        await interaction.response.send_modal(modal)
        
    @discord.ui.button(label="🎫 Ticket Aç", style=discord.ButtonStyle.secondary, custom_id="form_ticket_adv")
    async def ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_permissions(interaction):
            return await interaction.response.send_message("Bunu yapmaya yetkiniz yok.", ephemeral=True)
            
        submitter_id, form_data, _, _ = await self._parse_state(interaction)
            
        await interaction.response.defer(ephemeral=True)
        
        guild = interaction.guild
        submitter = guild.get_member(submitter_id)
        if not submitter:
            return await interaction.followup.send("Başvuran kullanıcı artık sunucuda değil.", ephemeral=True)
            
        category = discord.utils.get(guild.categories, name="TICKETLAR")
        if not category:
            try:
                category = await guild.create_category("TICKETLAR")
            except Exception:
                log.exception("Ticket kategorisi olusturulamadi")
                return await interaction.followup.send("Kategori oluşturulamadı. Lütfen daha sonra tekrar deneyin.", ephemeral=True)
                
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            submitter: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        try:
            # Ticket sayacını al ve artır
            ticket_settings = await self.bot.db.fetchone("SELECT ticket_counter FROM ticket_settings WHERE guild_id=?", str(guild.id))
            ticket_num = (ticket_settings[0] if ticket_settings else 0) + 1
            
            if ticket_settings is None:
                await self.bot.db.execute("INSERT INTO ticket_settings (guild_id, ticket_counter) VALUES (?, 1)", str(guild.id))
            else:
                await self.bot.db.execute("UPDATE ticket_settings SET ticket_counter=? WHERE guild_id=?", ticket_num, str(guild.id))
                
            channel_name = f"{ticket_num:03d}-{submitter.name}"
            ticket_channel = await guild.create_text_channel(channel_name, category=category, overwrites=overwrites)
            
            embed = interaction.message.embeds[0]
            
            try:
                from Commands.tickets import TicketCloseView
                tickets_cog = self.bot.get_cog("Tickets")
                close_view = TicketCloseView(tickets_cog, submitter.id) if tickets_cog else None
            except ImportError:
                close_view = None

            await ticket_channel.send(f"{submitter.mention} | {interaction.user.mention}\nForm başvurusu hakkında görüşme kanalı:", embed=embed, view=close_view)
            
            button.disabled = True
            await interaction.message.edit(view=self)
            
            await interaction.followup.send(f"✅ Ticket kanalı açıldı: {ticket_channel.mention}", ephemeral=True)
        except Exception:
            log.exception("Form ticket kanali acilamadi")
            await interaction.followup.send("❌ Kanal açılamadı. Lütfen daha sonra tekrar deneyin.", ephemeral=True)

    @discord.ui.button(label="⚙️ Ayarlar", style=discord.ButtonStyle.secondary, custom_id="form_settings_adv")
    async def settings_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("Sadece sunucu yöneticileri ayarları değiştirebilir.", ephemeral=True)
        
        view = FormAdminSettingsView(self.bot)
        await interaction.response.send_message("Lütfen form işlemlerini yapabilecek (onayla, reddet, ticket aç) yetkili rolünü seçin:", view=view, ephemeral=True)

    async def _parse_state(self, interaction: discord.Interaction):
        import re
        embed = interaction.message.embeds[0]
        
        submitter_match = re.search(r'\((\d+)\)', embed.description)
        submitter_id = int(submitter_match.group(1)) if submitter_match else 0
        
        form_id_match = re.search(r'Form ID: (\S+)', embed.footer.text)
        form_id = form_id_match.group(1) if form_id_match else None
        
        form_data_row = await self.bot.db.fetchone("SELECT * FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        if not form_data_row:
            return submitter_id, None, None
            
        form_data = dict(form_data_row)
        
        selected_role_id = None
        if form_data.get("form_type") == 2:
            role_match = re.search(r'<@&(\d+)>', embed.description)
            if role_match:
                selected_role_id = role_match.group(1)
                
        mode_match = re.search(r'Mode: (\S+)', embed.footer.text)
        publish_mode = mode_match.group(1) if mode_match else "now"
                
        return submitter_id, form_data, selected_role_id, publish_mode


class DynamicFormModal(discord.ui.Modal):
    def __init__(self, form_data: dict, questions: list, bot_db, bot, selected_role_id: str = None, publish_mode: str = "now"):
        super().__init__(title=form_data["title"])
        self.form_data = form_data
        self.questions = questions
        self.bot_db = bot_db
        self.bot = bot
        self.selected_role_id = selected_role_id
        self.publish_mode = publish_mode
        self.inputs = []

        for q in questions:
            label = q["question_text"][:45]
            inp = discord.ui.TextInput(
                label=label,
                style=discord.TextStyle.paragraph,
                required=True,
                max_length=1000
            )
            self.inputs.append(inp)
            self.add_item(inp)

    async def on_submit(self, interaction: discord.Interaction):
        user_id = interaction.user.id
        now = time.time()
        last_submit = _form_cooldowns.get(user_id, 0.0)
        
        if now - last_submit < 20.0:
            remaining = int(20.0 - (now - last_submit))
            return await interaction.response.send_message(f"⏳ Çok hızlı işlem yapıyorsunuz! Lütfen yeni bir form göndermek için **{remaining} saniye** bekleyin.", ephemeral=True)
            
        _form_cooldowns[user_id] = now
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        target_channel = interaction.client.get_channel(int(self.form_data["channel_id"]))
        
        embed = discord.Embed(
            title="Yeni Form Yanıtı",
            color=discord.Color.blue()
        )
        embed.description = f"**Gönderen:** {interaction.user.mention} ({interaction.user.id})\n**Form:** {self.form_data['title']}"
        
        if self.selected_role_id:
            role = guild.get_role(int(self.selected_role_id))
            if role:
                embed.description += f"\n**Seçilen Rol:** {role.mention}"
        
        for i, q in enumerate(self.questions):
            soru = q["question_text"]
            cevap = self.inputs[i].value
            embed.add_field(name=soru, value=cevap, inline=False)
            
        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        embed.set_footer(text=f"Form ID: {self.form_data['form_id']} • {now}")

        user_embed = embed.copy()
        form_type = self.form_data.get("form_type", 1)

        # Build detailed log text for DB
        answers_text = ""
        for i, q in enumerate(self.questions):
            answers_text += f"\n**{q['question_text']}**\n{self.inputs[i].value}\n"
        
        emoji = "📝"
        form_isim = "Başvuru Yapıldı"
        if form_type == 4:
            emoji = "🕵️"
            form_isim = "İtiraf Gönderildi"
        elif form_type == 2:
            emoji = "🛡️"
            form_isim = "Rol Başvurusu Yapıldı"
            
        log_text = f"{emoji} {form_isim}\n**Form:** {self.form_data['title']}\n{answers_text}"

        if form_type == 4 and self.form_data.get("auto_approve", 1) == 1:
            if self.publish_mode == "offline":
                user_embed.title = "Kumiho - İtirafınız Alındı (Çevrimdışı Bekliyor)"
                user_embed.color = discord.Color.orange()
                await interaction.followup.send("İtirafınız kaydedildi. Siz Discord'da çevrimdışı olduğunuzda otomatik olarak paylaşılacaktır.", embed=user_embed, ephemeral=True)
            elif self.publish_mode == "random":
                user_embed.title = "Kumiho - İtirafınız Alındı (Rastgele Zaman Bekliyor)"
                user_embed.color = discord.Color.orange()
                await interaction.followup.send("İtirafınız kaydedildi. Önümüzdeki 1 saat içinde rastgele bir zamanda paylaşılacaktır.", embed=user_embed, ephemeral=True)
            else:
                user_embed.title = "Kumiho Oto-Onay - Yanıtınız Alındı ve Yayınlandı"
                user_embed.color = discord.Color.green()
                await interaction.followup.send("İtirafınız otomatik olarak onaylandı ve paylaşıldı!", embed=user_embed, ephemeral=True)
            
            publish_channel_id = self.form_data.get("action_target")
            if publish_channel_id:
                publish_channel = interaction.client.get_channel(int(publish_channel_id))
                if publish_channel:
                    answers = [inp.value for inp in self.inputs]
                    content = "\n\n".join(answers)
                    
                    publish_embed = discord.Embed(
                        description=f"📢 **{self.form_data['title']} ile bir itiraf!**\n\n{content}",
                        color=discord.Color.purple()
                    )
                    now_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
                    publish_embed.set_footer(text=f"Form ID: {self.form_data['form_id']} • {now_str}")
                    
                    if self.publish_mode == "now":
                        pub_view = discord.ui.View()
                        pub_view.add_item(discord.ui.Button(
                            label="İtiraf Et",
                            style=discord.ButtonStyle.primary,
                            custom_id=f"trigger_btn_{self.form_data['form_id']}"
                        ))
                        await publish_channel.send(embed=publish_embed, view=pub_view)
                    else:
                        embed_dict = publish_embed.to_dict()
                        embed_json = json.dumps(embed_dict)
                        
                        publish_at = None
                        if self.publish_mode == "random":
                            delay_seconds = random.randint(60, 3600)
                            publish_at = time.time() + delay_seconds
                            
                        await self.bot_db.execute(
                            "INSERT INTO pending_offline_forms (guild_id, submitter_id, channel_id, embed_json, publish_mode, publish_at) VALUES (?, ?, ?, ?, ?, ?)",
                            str(guild.id), str(interaction.user.id), str(publish_channel_id), embed_json, self.publish_mode, publish_at
                        )
                        
            if target_channel:
                await target_channel.send(f"✅ Otomatik onaylanan form logu (Mod: {self.publish_mode}):", embed=embed)
        elif form_type == 2 and self.form_data.get("auto_approve", 1) == 1:
            if self.selected_role_id:
                role = guild.get_role(int(self.selected_role_id))
                if role:
                    try:
                        await interaction.user.add_roles(role, reason="Form Otomatik Onaylandı")
                        embed.add_field(name="Sistem", value=f"{role.mention} rolü başarıyla verildi (Oto Onay).", inline=False)
                        
                        user_embed.title = "Kumiho - Rol Başvurunuz Onaylandı"
                        user_embed.color = discord.Color.green()
                        user_embed.add_field(name="Sistem", value=f"{role.name} rolü hesabınıza tanımlandı.", inline=False)
                        
                        await interaction.followup.send("Başvurunuz otomatik onaylandı ve rolünüz verildi!", embed=user_embed, ephemeral=True)
                        
                        if target_channel:
                            await target_channel.send("✅ Otomatik onaylanan rol formu logu:", embed=embed)
                            
                    except Exception:
                        log.exception("Oto onayda rol verilemedi")
                        embed.add_field(name="Sistem Hata", value="Rol verilemedi. Lütfen daha sonra tekrar deneyin.", inline=False)
                        user_embed.title = "Kumiho - Rol Verilirken Hata Oluştu"
                        user_embed.color = discord.Color.red()
                        await interaction.followup.send("Başvurunuz alındı fakat rol verilirken hata oluştu. Lütfen daha sonra tekrar deneyin.", embed=user_embed, ephemeral=True)
                        if target_channel:
                            await target_channel.send("❌ Oto onay sırasında rol verme hatası:", embed=embed)
                else:
                    await interaction.followup.send("Başvurunuz alındı ancak seçilen rol sunucuda bulunamadı.", ephemeral=True)
                    if target_channel:
                        await target_channel.send("❌ Oto onay başarısız: Rol bulunamadı.", embed=embed)
            else:
                await interaction.followup.send("Başvurunuz alındı ancak rol seçilmemiş.", ephemeral=True)
        else:
            user_embed.title = "Yanıtınız Alındı - Admin Onayı Bekliyor"
            user_embed.color = discord.Color.orange()
            await interaction.followup.send("Form başarıyla gönderildi! Admin onayından sonra işleme alınacaktır.", embed=user_embed, ephemeral=True)
            
            if target_channel:
                view = AdminReviewView(bot=self.bot)
                await target_channel.send(embed=embed, view=view)

        if hasattr(self.bot, "db"):
            await self.bot.db.log_db_event(
                guild_id=guild.id,
                event_type="app_create",
                setting_key=None,
                user_id=str(interaction.user.id),
                details={
                    "username": str(interaction.user.id),
                    "text": log_text
                },
                channel_id=str(interaction.channel_id) if interaction.channel_id else (str(target_channel.id) if target_channel else None)
            )


import re

class DynamicFormRoleSelect(discord.ui.DynamicItem[discord.ui.Select], template=r'select_form_(?P<id>[a-zA-Z0-9_-]+)'):
    def __init__(self, form_id: str, form_data: dict, questions: list, roles: list[discord.Role], bot):
        self.form_id = form_id
        self.form_data = form_data
        self.questions = questions
        self.bot = bot
        options = [
            discord.SelectOption(label=r.name, value=str(r.id), description="Bu role başvurmak için seçin")
            for r in roles
        ]
        super().__init__(discord.ui.Select(
            placeholder="Başvuracağınız Rolü Seçin...", 
            min_values=1, 
            max_values=1, 
            options=options, 
            custom_id=f"select_form_{form_id}"
        ))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Item, match: re.Match[str], /):
        form_id = match['id']
        bot = interaction.client
        form_data_row = await bot.db.fetchone("SELECT * FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        if not form_data_row:
            return None
        form_data = dict(form_data_row)
        
        questions = await bot.db.fetchall("SELECT question_text FROM form_questions WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        qs = [dict(q) for q in questions]
        
        roles_db = await bot.db.fetchall("SELECT role_id FROM form_roles WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        roles = []
        for r_db in roles_db:
            r = interaction.guild.get_role(int(r_db["role_id"]))
            if r: roles.append(r)
            
        if not roles:
            return None
            
        return cls(form_id, form_data, qs, roles, bot)

    async def callback(self, interaction: discord.Interaction):
        selected_role_id = self.item.values[0]
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, selected_role_id=selected_role_id)
        await interaction.response.send_modal(modal)


class PublishModeView(discord.ui.View):
    def __init__(self, form_data: dict, questions: list, bot):
        super().__init__(timeout=300)
        self.form_data = form_data
        self.questions = questions
        self.bot = bot

    @discord.ui.button(label="Hemen Paylaş", style=discord.ButtonStyle.primary, custom_id="pub_now")
    async def btn_now(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, publish_mode="now")
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Çevrimdışı Olunca", style=discord.ButtonStyle.secondary, custom_id="pub_offline")
    async def btn_offline(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, publish_mode="offline")
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="1 Saat İçinde Rastgele", style=discord.ButtonStyle.secondary, custom_id="pub_random")
    async def btn_random(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, publish_mode="random")
        await interaction.response.send_modal(modal)

    async def callback(self, interaction: discord.Interaction):
        pass # Not used directly on View


class DynamicFormTriggerButton(discord.ui.DynamicItem[discord.ui.Button], template=r'trigger_btn_(?P<id>[a-zA-Z0-9_-]+)'):
    def __init__(self, form_id: str, form_data: dict, questions: list, bot):
        self.form_id = form_id
        self.form_data = form_data
        self.questions = questions
        self.bot = bot
        super().__init__(discord.ui.Button(
            label="İtiraf Et" if form_data.get("form_type") == 4 else "Formu Doldur",
            style=discord.ButtonStyle.primary,
            custom_id=f"trigger_btn_{form_id}"
        ))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Item, match: re.Match[str], /):
        form_id = match['id']
        bot = interaction.client
        form_data_row = await bot.db.fetchone("SELECT * FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        if not form_data_row:
            return None
        form_data = dict(form_data_row)
        
        questions = await bot.db.fetchall("SELECT question_text FROM form_questions WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        qs = [dict(q) for q in questions]
        
        return cls(form_id, form_data, qs, bot)

    async def callback(self, interaction: discord.Interaction):
        if self.form_data.get("form_type") == 4:
            view = PublishModeView(self.form_data, self.questions, self.bot)
            await interaction.response.send_message("İtirafınız ne zaman paylaşılsın? Bir seçenek belirleyin, ardından itiraf formunuz açılacaktır.", view=view, ephemeral=True)
        else:
            modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot)
            await interaction.response.send_modal(modal)


class FormTriggerViewSelect(discord.ui.View):
    def __init__(self, form_data: dict, questions: list, roles: list[discord.Role], bot):
        super().__init__(timeout=None)
        self.add_item(DynamicFormRoleSelect(str(form_data['form_id']), form_data, questions, roles, bot))

class FormTriggerViewButton(discord.ui.View):
    def __init__(self, form_data: dict, questions: list, bot):
        super().__init__(timeout=None)
        self.add_item(DynamicFormTriggerButton(str(form_data['form_id']), form_data, questions, bot))

# ---------------------------------------------------------
# Form silme paneli (UX-M): prefix-only f.formpanel girişi.
# Akış: panel butonu -> form Select -> onay View -> mevcut DELETE.
# Yeni hybrid/slash düğümü yok; şema/DB değişikliği yok.
# ---------------------------------------------------------

async def _can_delete_form(interaction: discord.Interaction) -> bool:
    """Onay anında `form_sil` ile aynı owner yetkisini yeniden denetler."""
    if not getattr(interaction, "guild", None):
        return False
    try:
        return bool(await evaluate_kumiho_permissions(interaction, "form_sil", "owner"))
    except Exception:
        return False


def _form_row_value(row, key):
    try:
        return row[key]
    except Exception:
        return getattr(row, key, None)


class FormDeleteConfirmView(discord.ui.View):
    """Seçilen formu silme onayı. Sahip-dışı etkileşim reddedilir."""

    def __init__(self, bot, owner_id: int, guild_id: str, form_id: str, title: str = ""):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self.form_id = form_id
        self.title = title

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    def _disable_all(self):
        for child in self.children:
            child.disabled = True

    async def _finish(self, interaction: discord.Interaction):
        self._disable_all()
        message = getattr(interaction, "message", None)
        if message is not None:
            try:
                await message.edit(view=self)
            except Exception:
                pass
        self.stop()

    @discord.ui.button(label="Evet, Sil", emoji="🗑️", style=discord.ButtonStyle.danger, row=0)
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if not await _can_delete_form(interaction):
            await interaction.followup.send(embed=error_embed(
                "❌ Yetkisiz",
                "Bu formu silme yetkiniz yok.",
                thumbnail_url=thumb,
            ), ephemeral=True)
            await self._finish(interaction)
            return
        mevcut = await self.bot.db.fetchone(
            "SELECT form_id, title FROM custom_forms WHERE form_id=? AND guild_id=?",
            self.form_id, self.guild_id,
        )
        if not mevcut:
            await interaction.followup.send(embed=error_embed(
                "❌ Form Bulunamadı",
                f"`{self.form_id}` ID'li bir form bu sunucuda kayıtlı değil.",
                thumbnail_url=thumb,
            ), ephemeral=True)
            await self._finish(interaction)
            return
        # form_sil ile aynı DELETE yolu (yalnızca custom_forms satırı).
        await self.bot.db.execute("DELETE FROM custom_forms WHERE form_id=? AND guild_id=?", self.form_id, self.guild_id)
        await interaction.followup.send(embed=success_embed(
            "🗑️ Form Silindi",
            f"`{self.form_id}` ID'li form veritabanından kaldırıldı.",
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
            fields=[("Form", f"`{self.form_id}` — {_form_row_value(mevcut, 'title')}", False)],
        ), ephemeral=True)
        await self._finish(interaction)

    @discord.ui.button(label="Vazgeç", emoji="↩️", style=discord.ButtonStyle.secondary, row=0)
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(embed=standard_embed(
            title="↩️ Silme İptal Edildi",
            description=f"`{self.form_id}` ID'li form silinmedi.",
            color=discord.Color.greyple(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer="Kumiho • Başvuru ve Formlar",
        ), ephemeral=True)
        await self._finish(interaction)


class _FormDeleteSelect(discord.ui.Select):
    def __init__(self, bot, owner_id: int, guild_id: str, rows):
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self._titles = {}
        options = []
        for row in rows[:25]:
            form_id = str(_form_row_value(row, "form_id") or "")
            title = str(_form_row_value(row, "title") or form_id)
            if not form_id:
                continue
            self._titles[form_id] = title
            options.append(discord.SelectOption(
                label=f"{form_id} - {title}"[:100],
                value=form_id[:100],
                description=title[:100],
            ))
        super().__init__(
            placeholder="Silinecek formu seçin…",
            min_values=1,
            max_values=1,
            options=options or [discord.SelectOption(label="Form yok", value="__none__")],
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        form_id = self.values[0] if self.values else None
        if not form_id or form_id == "__none__" or form_id not in self._titles:
            await interaction.followup.send(embed=error_embed(
                "❌ Form Seçilmedi",
                "Silmek için bir form seçmelisiniz.",
                thumbnail_url=bot_thumbnail(self.bot),
            ), ephemeral=True)
            return
        title = self._titles[form_id]
        view = self.view
        await interaction.followup.send(embed=standard_embed(
            title="🗑️ Form Silme Onayı",
            description=f"`{form_id}` — **{title}**\n\nBu form veritabanından silinecek. Emin misiniz?",
            color=discord.Color.red(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer="Kumiho • Başvuru ve Formlar",
        ), ephemeral=True, view=FormDeleteConfirmView(self.bot, self.owner_id, self.guild_id, form_id, title))
        if view is not None:
            view.stop()


class FormDeleteSelectView(discord.ui.View):
    """Kayıtlı formları Select ile seçtirir (ID yazma yok)."""

    def __init__(self, bot, owner_id: int, guild_id: str, rows):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self.add_item(_FormDeleteSelect(bot, owner_id, guild_id, rows))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id


class FormDeletePanelView(discord.ui.View):
    """`f.formpanel` giriş paneli: buton -> Select -> onay -> sil."""

    def __init__(self, bot, owner_id: int):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Form Sil", emoji="🗑️", style=discord.ButtonStyle.danger, row=0)
    async def btn_delete_form(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(self.bot)
        if not interaction.guild:
            await interaction.followup.send(embed=error_embed(
                "❌ Sunucuda Kullanılmalı",
                "Form silme paneli yalnızca sunucularda kullanılabilir.",
                thumbnail_url=thumb,
            ), ephemeral=True)
            return
        rows = await self.bot.db.fetchall(
            "SELECT form_id, title FROM custom_forms WHERE guild_id=? ORDER BY form_id",
            str(interaction.guild.id),
        )
        if not rows:
            await interaction.followup.send(embed=error_embed(
                "❌ Form Bulunamadı",
                "Bu sunucuda silinecek kayıtlı form yok.",
                thumbnail_url=thumb,
            ), ephemeral=True)
            return
        await interaction.followup.send(embed=standard_embed(
            title="🗑️ Form Seç",
            description="Silmek istediğiniz formu listeden seçin. ID yazmanız gerekmez.",
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
        ), ephemeral=True, view=FormDeleteSelectView(self.bot, self.owner_id, str(interaction.guild.id), rows))


# ---------------------------------------------------------
# COG
# ---------------------------------------------------------

class FormsCog(commands.Cog):
    category = "Başvuru ve Formlar"
    category_emoji = "📝"
    def __init__(self, bot):
        self.category = "Başvuru ve Formlar"
        self.category_emoji = "📝"
        self.bot = bot
        self.web_actions_loop.start()


    @commands.hybrid_group(
        name="form",
        aliases=["basvuru", "app"],
        invoke_without_command=True,
        description="Özel form sistemini kurar ve yönetir",
    )
    @kumiho_check(default_access="owner")
    async def form_group(self, ctx: commands.Context):
        """Form sistemi kurulum panelini açar.

**Kullanım:** `{prefix}form` • `/form`"""
        await ctx.defer(ephemeral=True)
        from Commands.administration.setup import FormSetupView
        embed = standard_embed(
            title="📝 Özel Form Sistemi",
            description=(
                "Sunucunuz için özel formlar oluşturun ve başvuruları kolayca toplayın.\n\n"
                "**Özel Form Oluştur** butonuna tıklayarak sihirbazı başlatabilirsiniz."
            ),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • Başvuru ve Formlar",
            fields=[
                ("Form Oluştur (slash)", "`/form olustur`", True),
                ("Form Sil (slash)", "`/form sil`", True),
                ("Form Paneli Gönder (slash)", "`/form mesaj`", True),
            ],
        )
        await ctx.send(embed=embed, view=FormSetupView(self.bot))

    async def cog_load(self):
        if not self.web_actions_loop.is_running():
            self.web_actions_loop.start()

    async def cog_unload(self):
        self.web_actions_loop.cancel()

    @tasks.loop(seconds=5, reconnect=True)
    async def web_actions_loop(self):
        try:
            # Sadece summon_form eylemlerini çek
            actions = await self.bot.db.fetchall("SELECT * FROM web_actions WHERE status='pending' AND action_type='summon_form'")
            for action in actions:
                guild_id = action['guild_id']
                action_id = action['action_id']
                try:
                    payload = json.loads(action['payload'])
                    form_id = payload['form_id']
                    target_channel_id = payload['target_channel_id']
                    
                    guild = self.bot.get_guild(int(guild_id))
                    if not guild:
                        continue
                        
                    channel = guild.get_channel(int(target_channel_id))
                    if not channel:
                        continue
                    
                    form_data_row = await self.bot.db.fetchone("SELECT * FROM custom_forms WHERE form_id = ? AND guild_id = ?", form_id, guild_id)
                    if form_data_row:
                        form_data = dict(form_data_row)
                        form_type = form_data.get("form_type", 1)
                        questions = await self.bot.db.fetchall("SELECT question_text FROM form_questions WHERE form_id=? AND guild_id=?", form_id, guild_id)
                        qs = [dict(q) for q in questions]
                        
                        embed = discord.Embed(
                            title=form_data["title"],
                            description="Lütfen aşağıdaki arayüzü kullanarak form/başvuru işleminizi başlatın.",
                            color=discord.Color.blurple()
                        )
                        
                        if form_type == 2:
                            roles_db = await self.bot.db.fetchall("SELECT role_id FROM form_roles WHERE form_id=? AND guild_id=?", form_id, guild_id)
                            roles = []
                            for r_db in roles_db:
                                r = guild.get_role(int(r_db["role_id"]))
                                if r: roles.append(r)
                            
                            if not roles:
                                await channel.send(f"⚠️ **Sistem Uyarı**: `{form_data['title']}` formu için seçilen roller sunucuda bulunamadığı için form oluşturulamadı. Lütfen paneli kontrol edin.")
                                continue
                                
                            view = FormTriggerViewSelect(form_data, qs, roles, self.bot)
                        else:
                            view = FormTriggerViewButton(form_data, qs, self.bot)
                        
                        if isinstance(channel, discord.ForumChannel):
                            await channel.create_thread(name=form_data["title"], embed=embed, view=view)
                        else:
                            await channel.send(embed=embed, view=view)
                except Exception:
                    log.exception("Web Action hatasi")
                finally:
                    # İşlendi olarak işaretle
                    await self.bot.db.execute("UPDATE web_actions SET status='completed' WHERE action_id=?", action_id)
        except Exception:
            log.exception("Web Action loop hatasi")

    @form_group.command(
        name="olustur",
        aliases=["create"],
        description="Creates a new custom form (log, role application, or confession form)",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        form_id="Formun benzersiz kimliği (ör. itiraf, kayit)",
        baslik="Formun panelde görünecek başlığı",
        form_turu="Form türü: sadece log, rol seçimli veya otomatik yayın",
        soru_1="Formdaki 1. soru (zorunlu)",
        soru_2="Formdaki 2. soru (opsiyonel)",
        soru_3="Formdaki 3. soru (opsiyonel)",
        soru_4="Formdaki 4. soru (opsiyonel)",
        soru_5="Formdaki 5. soru (opsiyonel)",
        hedef_kanal="Başvuruların/logların gideceği kanal (log ve rol formları için zorunlu)",
        hedef_roller="Rol seçimli form için rol ID'leri (virgülle, en fazla 5)",
        yayin_kanali="Otomatik yayın formu için yayın kanalı",
    )
    @app_commands.choices(form_turu=[
        app_commands.Choice(name="Normal / Sadece Log", value=1),
        app_commands.Choice(name="Rol Seçimli Form", value=2),
        app_commands.Choice(name="Otomatik Yayın (İtiraf vb.)", value=4),
    ])
    async def form_olustur(
        self,
        ctx: commands.Context,
        form_id: str,
        baslik: str,
        form_turu: app_commands.Choice[int],
        soru_1: str,
        hedef_kanal: discord.TextChannel = None,
        soru_2: str = None,
        soru_3: str = None,
        soru_4: str = None,
        soru_5: str = None,
        hedef_roller: str = None,
        yayin_kanali: discord.TextChannel = None,
    ):
        """Creates a new custom form.

**Usage:** `/form olustur form_id:<id> baslik:<title> form_turu:<type> soru_1:<question>` • `{prefix}form olustur` • `{prefix}form_create`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        sorular = [{"question_text": soru_1}]
        if soru_2: sorular.append({"question_text": soru_2})
        if soru_3: sorular.append({"question_text": soru_3})
        if soru_4: sorular.append({"question_text": soru_4})
        if soru_5: sorular.append({"question_text": soru_5})
        
        mevcut = await self.bot.db.fetchone("SELECT form_id FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, g_id)
        if mevcut:
            return await ctx.send(embed=error_embed(
                "❌ Form Zaten Var",
                f"`{form_id}` ID'sine sahip bir form zaten mevcut. Lütfen farklı bir ID seçin.",
                thumbnail_url=thumb,
            ))
            
        r_ids = []
        action_target = None
        
        if form_turu.value == 2:
            if not hedef_roller:
                return await ctx.send(embed=usage_embed(
                    f"/form olustur ... hedef_roller:<rol_id,rol_id>",

                    description="Rol seçimli form için `hedef_roller` parametresine rol ID'lerini virgülle girmelisiniz.",
                    thumbnail_url=thumb,
                ))
            r_ids = re.findall(r'\d+', hedef_roller)
            if not r_ids:
                return await ctx.send(embed=error_embed(
                    "❌ Geçersiz Rol ID",
                    "Geçerli bir rol ID bulunamadı. Lütfen sayısal ID'leri girin.",
                    thumbnail_url=thumb,
                ))
            if len(r_ids) > 5:
                return await ctx.send(embed=error_embed(
                    "❌ Çok Fazla Rol",
                    "En fazla 5 rol ID'si belirtebilirsiniz.",
                    thumbnail_url=thumb,
                ))
            
        if form_turu.value in [1, 2] and not hedef_kanal:
            return await ctx.send(embed=usage_embed(
                "/form olustur ... hedef_kanal:#kanal",
                description="Normal başvuru ve rol formları için bir hedef/log kanalı seçmek zorunludur.",
                thumbnail_url=thumb,
            ))
            
        if form_turu.value == 4:
            if not yayin_kanali:
                return await ctx.send(embed=usage_embed(
                    "/form olustur ... yayin_kanali:#kanal",
                    description="Otomatik yayın formu için `yayin_kanali` belirtmelisiniz.",
                    thumbnail_url=thumb,
                ))
            action_target = str(yayin_kanali.id)

        channel_id_str = str(hedef_kanal.id) if hedef_kanal else "0"

        # 1. Insert the form record
        await self.bot.db.execute(
            "INSERT INTO custom_forms (form_id, guild_id, title, channel_id, form_type, action_target) VALUES (?, ?, ?, ?, ?, ?)",
            form_id, g_id, baslik[:45], channel_id_str, form_turu.value, action_target
        )
        
        # 2. Insert the questions
        q_data = [(form_id, g_id, q["question_text"]) for q in sorular]
        await self.bot.db.executemany("INSERT INTO form_questions (form_id, guild_id, question_text) VALUES (?, ?, ?)", q_data)
        
        # 3. Insert the roles
        if form_turu.value == 2 and r_ids:
            r_data = [(form_id, g_id, rid) for rid in r_ids]
            await self.bot.db.executemany("INSERT INTO form_roles (form_id, guild_id, role_id) VALUES (?, ?, ?)", r_data)
        
        # Register the trigger view
        form_data = {
            "form_id": form_id, "guild_id": g_id, "title": baslik[:45],
            "channel_id": channel_id_str, "form_type": form_turu.value, "action_target": action_target
        }
        
        if form_turu.value in [1, 4]:
            self.bot.add_view(FormTriggerViewButton(form_data, sorular, self.bot))
        
        await ctx.send(embed=success_embed(
            "✅ Form Oluşturuldu",
            f"**{baslik}** formu başarıyla oluşturuldu. Formu göndermek için `/form mesaj` komutunu kullanın.",
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
            fields=[
                ("Form ID", f"`{form_id}`", True),
                ("Form Türü", form_turu.name, True),
                ("Soru Sayısı", str(len(sorular)), True),
                ("Hedef Kanal", hedef_kanal.mention if hedef_kanal else "—", True),
                ("Yayın Kanalı", yayin_kanali.mention if yayin_kanali else "—", True),
            ],
        ))

    @form_group.command(
        name="sil",
        aliases=["delete"],
        description="Deletes a form and its questions from the database",
    )
    @kumiho_check("owner")
    @app_commands.describe(form_id="ID of the form to delete (suggestions appear while typing)")
    async def form_sil(self, ctx: commands.Context, form_id: str):
        """Deletes a form from the database.

**Usage:** `/form sil form_id:<id>` • `{prefix}form sil <id>` • `{prefix}form_delete <id>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        mevcut = await self.bot.db.fetchone("SELECT form_id, title FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, g_id)
        if not mevcut:
            return await ctx.send(embed=error_embed(
                "❌ Form Bulunamadı",
                f"`{form_id}` ID'li bir form bu sunucuda kayıtlı değil.",
                thumbnail_url=thumb,
            ))

        await self.bot.db.execute("DELETE FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, g_id)
        await ctx.send(embed=success_embed(
            "🗑️ Form Silindi",
            f"`{form_id}` ID'li form veritabanından kaldırıldı.",
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
            fields=[("Form", f"`{form_id}` — {mevcut['title']}", False)],
        ))

    @commands.command(name="formpanel", aliases=["form_panel"])
    @kumiho_check("owner")
    async def form_panel(self, ctx: commands.Context):
        """Form silme panelini açar (ID yazmadan Select ile seçim).

**Kullanım:** `{prefix}formpanel`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if not ctx.guild:
            return await ctx.send(embed=error_embed(
                "❌ Sunucuda Kullanılmalı",
                "Form silme paneli yalnızca sunucularda kullanılabilir.",
                thumbnail_url=thumb,
            ), ephemeral=True)
        await ctx.send(embed=standard_embed(
            title="🗑️ Form Silme Paneli",
            description="Silmek istediğiniz formu seçmek için aşağıdaki butona tıklayın. Form ID yazmanız gerekmez.",
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
        ), view=FormDeletePanelView(self.bot, ctx.author.id), ephemeral=True)

    @form_group.command(
        name="mesaj",
        aliases=["send_message"],
        description="Posts the form button/menu in this channel so users can fill it out",

    )
    @kumiho_check("owner")
    @app_commands.describe(form_id="ID of the form to post (suggestions appear while typing)")
    async def form_mesaji_gonder(self, ctx: commands.Context, form_id: str):
        """Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        form_data_row = await self.bot.db.fetchone(
            "SELECT * FROM custom_forms WHERE form_id = ? AND guild_id = ?",
            form_id, g_id
        )
        
        if not form_data_row:
            return await ctx.send(embed=error_embed(
                "❌ Form Bulunamadı",
                "Böyle bir form bulunamadı. Önce `/form olustur` ile form oluşturun.",
                thumbnail_url=thumb,
            ))
            
        form_data = dict(form_data_row)
        form_type = form_data.get("form_type", 1)
        
        questions = await self.bot.db.fetchall("SELECT question_text FROM form_questions WHERE form_id=? AND guild_id=?", form_id, g_id)
        qs = [dict(q) for q in questions]
        
        embed = standard_embed(
            title=form_data["title"],
            description="Lütfen aşağıdaki arayüzü kullanarak form/başvuru işleminizi başlatın.",
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
            fields=[("Soru Sayısı", str(len(qs)), True), ("Form ID", f"`{form_id}`", True)],
        )
        
        if form_type == 2:
            roles_db = await self.bot.db.fetchall("SELECT role_id FROM form_roles WHERE form_id=? AND guild_id=?", form_id, g_id)
            roles = []
            for r_db in roles_db:
                r = ctx.guild.get_role(int(r_db["role_id"]))
                if r: roles.append(r)
                
            if not roles:
                return await ctx.send(embed=error_embed(
                    "❌ Rol Bulunamadı",
                    "Formda belirtilen roller sunucuda bulunamadı. Paneli kontrol edin.",
                    thumbnail_url=thumb,
                ))
                
            view = FormTriggerViewSelect(form_data, qs, roles, self.bot)
        else:
            view = FormTriggerViewButton(form_data, qs, self.bot)
        
        if isinstance(ctx.channel, discord.ForumChannel):
            thread = await ctx.channel.create_thread(name=form_data["title"], embed=embed, view=view)
            hedef = getattr(thread, "thread", thread)
            hedef_text = f"<#{hedef.id}>"
        else:
            await ctx.channel.send(embed=embed, view=view)
            hedef_text = ctx.channel.mention

        await ctx.send(embed=success_embed(
            "✅ Form Mesajı Gönderildi",
            f"`{form_id}` ID'li formun butonu {hedef_text} kanalına gönderildi.",
            thumbnail_url=thumb,
            footer="Kumiho • Başvuru ve Formlar",
            fields=[("Form", form_data["title"], True), ("Kanal", hedef_text, True)],
        ))


    # ── Prefix-only shortcuts (never added to slash; same bodies as /form subcommands) ──

    @commands.hybrid_command(
        name="form_create",
        aliases=["form_olustur"],
        with_app_command=False,
        description="Creates a new custom form (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def form_create(
        self,
        ctx: commands.Context,
        form_id: str,
        baslik: str,
        form_turu: app_commands.Choice[int],
        soru_1: str,
        hedef_kanal: discord.TextChannel = None,
        soru_2: str = None,
        soru_3: str = None,
        soru_4: str = None,
        soru_5: str = None,
        hedef_roller: str = None,
        yayin_kanali: discord.TextChannel = None,
    ):
        """Creates a new custom form (prefix shortcut).

**Usage:** `{prefix}form_create <form_id> <title> <type> <question_1>` • `/form olustur ...`"""
        await FormsCog.form_olustur.callback(
            self, ctx, form_id, baslik, form_turu, soru_1,
            hedef_kanal, soru_2, soru_3, soru_4, soru_5, hedef_roller, yayin_kanali,
        )

    @commands.hybrid_command(
        name="form_delete",
        aliases=["form_sil"],
        with_app_command=False,
        description="Deletes a form from the database (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def form_delete(self, ctx: commands.Context, form_id: str):
        """Deletes a form from the database (prefix shortcut).

**Usage:** `{prefix}form_delete <id>` • `/form sil form_id:<id>`"""
        await FormsCog.form_sil.callback(self, ctx, form_id)

    @commands.hybrid_command(
        name="form_send_message",
        aliases=["form_mesaji_gonder"],
        with_app_command=False,
        description="Posts the form trigger message to the channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def form_send_message(self, ctx: commands.Context, form_id: str):
        """Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`"""
        await FormsCog.form_mesaji_gonder.callback(self, ctx, form_id)


# ---------------------------------------------------------------------------
# Autocomplete'ler (hibrit komutlara sınıf tanımından sonra bağlanır)
# ---------------------------------------------------------------------------

async def _form_id_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Form ID parametresi için kayıtlı formları öner."""
    if not interaction.guild_id:
        return []
    forms = await interaction.client.db.fetchall(
        "SELECT form_id, title FROM custom_forms WHERE guild_id=?", str(interaction.guild_id)
    )
    choices = []
    for f in forms:
        f_id = f["form_id"]
        f_title = f["title"]
        match_str = f"{f_id} - {f_title}".replace("\n", " ").replace("\r", " ")
        if current.lower() in match_str.lower():
            choices.append(app_commands.Choice(name=match_str[:100], value=f_id))
    return choices[:25]


FormsCog.form_sil.autocomplete("form_id")(_form_id_autocomplete)
FormsCog.form_mesaji_gonder.autocomplete("form_id")(_form_id_autocomplete)


async def setup(bot):
    await bot.add_cog(FormsCog(bot))
