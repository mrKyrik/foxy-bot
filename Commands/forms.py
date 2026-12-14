from __future__ import annotations
from core.checks import kumiho_check, kumiho_app_check, evaluate_kumiho_permissions
from core.embed import (
    bot_thumbnail,
    error_embed,
    panel_denial_text,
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

from core.i18n import DEFAULT_LOCALE, normalize_locale
from core.i18n import plural as _plural
from core.i18n import t as _t

_form_cooldowns: dict[int, float] = {}


def _loc_or_default(locale) -> str:
    """Component locale: explicit value normalized, else the legacy Turkish default."""
    return normalize_locale(locale) if locale else "tr"


def _interaction_ids(interaction):
    """Best-effort (user_id, guild_id) from an interaction; non-scalar values dropped."""
    user = getattr(interaction, "user", None)
    user_id = getattr(user, "id", None) if user is not None else None
    if not isinstance(user_id, (int, str)):
        user_id = None
    guild_id = getattr(interaction, "guild_id", None)
    if not isinstance(guild_id, (int, str)):
        guild = getattr(interaction, "guild", None)
        guild_id = getattr(guild, "id", None) if guild is not None else None
    if not isinstance(guild_id, (int, str)):
        guild_id = None
    return user_id, guild_id


async def _resolve_loc(db, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale once per handler.

    Chain: stored user preference > guild default > "tr" (legacy
    default, matching core/embed.py and core/command_errors.py).
    resolve_locale returns "en" both for an explicit en choice and
    for "nothing stored"; peek at the stored rows to tell them
    apart so unset users keep Turkish. Never raises.
    """
    if db is None:
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        loc = await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("forms: locale resolution failed; falling back to tr")
        return "tr"
    if loc != DEFAULT_LOCALE:
        return loc
    try:
        get_user_locale = getattr(db, "get_user_locale", None)
        if user_id is not None and get_user_locale is not None:
            entry = await get_user_locale(str(user_id))
            if entry:
                return normalize_locale(entry[0] if not isinstance(entry, str) else entry)
        get_guild_locale = getattr(db, "get_guild_locale", None)
        if guild_id is not None and get_guild_locale is not None:
            stored = await get_guild_locale(str(guild_id))
            if isinstance(stored, str) and stored:
                return normalize_locale(stored)
    except Exception:
        pass
    return "tr"


async def _resolve_loc_for_interaction(interaction, db=None) -> str:
    user_id, guild_id = _interaction_ids(interaction)
    if db is None:
        db = getattr(getattr(interaction, "client", None), "db", None)
    return await _resolve_loc(db, user_id=user_id, guild_id=guild_id, interaction=interaction)


async def _resolve_loc_for_ctx(ctx) -> str:
    db = getattr(getattr(ctx, "bot", None), "db", None)
    author = getattr(ctx, "author", None)
    user_id = getattr(author, "id", None)
    if not isinstance(user_id, (int, str)):
        user_id = None
    guild = getattr(ctx, "guild", None)
    guild_id = getattr(guild, "id", None) if guild is not None else None
    if not isinstance(guild_id, (int, str)):
        guild_id = None
    interaction = getattr(ctx, "interaction", None)
    return await _resolve_loc(
        db, user_id=user_id, guild_id=guild_id, interaction=interaction
    )


def _set_labels(view, labels_by_custom_id) -> None:
    """Re-label decorator buttons by custom_id (decorators run at import time)."""
    for child in view.children:
        label = labels_by_custom_id.get(getattr(child, "custom_id", None))
        if label:
            child.label = label


# ---------------------------------------------------------
# APPEALS (ready-made appeal form template + case link)
# ---------------------------------------------------------

APPEAL_FORM_ID = "appeal-1"
_APPEAL_QUESTION_KEYS = ("q_case", "q_reason", "q_evidence", "q_when", "q_extra")


def is_appeal_form(form_data) -> bool:
    """An appeal form is marked by the template form_id convention.

    Forms installed from the appeal template (panel button or
    ``/form sablon``) carry a form_id starting with ``appeal``; any
    other form keeps the plain application behavior. Renaming the
    template form's ID opts it out of case linking.
    """
    if not form_data:
        return False
    return str(form_data.get("form_id", "")).startswith("appeal")


def appeal_template(loc) -> dict:
    """The ready-made appeal form definition for one locale.

    Question 1 asks for the appealed case number (``#<warn_id>``);
    the remaining questions collect the reason and the evidence.
    """
    loc = _loc_or_default(loc)
    return {
        "form_id": APPEAL_FORM_ID,
        "title": _t("forms.appeal.title", loc)[:45],
        "questions": [
            {"question_text": _t(f"forms.appeal.{key}", loc)}
            for key in _APPEAL_QUESTION_KEYS
        ],
    }


def extract_case_ref(answer):
    """Pull a warn case reference out of a free-text appeal answer.

    Accepts ``#12`` anywhere in the text, or a bare number as the
    whole answer. Returns None when no reference is present.
    """
    if not answer:
        return None
    import re as _re

    match = _re.search(r"#(\d+)", str(answer)) or _re.fullmatch(
        r"\s*#?(\d{1,10})\s*", str(answer)
    )
    if not match:
        return None
    return int(match.group(1))


def _row_get(row, key, default=None):
    """Read a DB row value by key whether it is a dict or a Row."""
    if row is None:
        return default
    try:
        value = row[key]
    except Exception:
        value = getattr(row, key, default)
    return default if value is None else value


async def lookup_appeal_case(db, guild_id, user_id, answer):
    """Link an appeal submission to the warned case it appeals.

    Returns ``(case_id, row, status)`` where status is one of
    ``found`` / ``not_found`` / ``mismatch`` / ``no_ref``. A case
    only counts as found when the warn record belongs to the
    submitter; lookup failures degrade to ``not_found`` so an
    appeal is never blocked by the linkage check.
    """
    case_id = extract_case_ref(answer)
    if case_id is None:
        return None, None, "no_ref"
    if db is None:
        return case_id, None, "not_found"
    try:
        row = await db.fetchone(
            "SELECT warn_id, user_id, mod_id, reason, timestamp FROM warns "
            "WHERE warn_id=? AND guild_id=?",
            case_id,
            str(guild_id),
        )
    except Exception:
        log.exception("Appeal case lookup failed (case_id=%s guild_id=%s)", case_id, guild_id)
        return case_id, None, "not_found"
    if row is None:
        return case_id, None, "not_found"
    if str(_row_get(row, "user_id")) != str(user_id):
        return case_id, None, "mismatch"
    return case_id, row, "found"


async def resolve_dm_recipient(client, guild, user_id):
    """Best-effort DM recipient lookup, mirroring the suggestion DM path.

    Chain: client cache, guild member cache, member fetch, then a
    user fetch. The fetch steps matter for appeals because the
    submitter may be banned (member fetch fails by design) or
    simply uncached. Every step is guarded; returns None when the
    user cannot be resolved at all.
    """
    if client is None or user_id is None:
        return None
    try:
        cached = client.get_user(user_id)
    except Exception:
        cached = None
    if cached is not None:
        return cached
    if guild is not None:
        try:
            member = guild.get_member(user_id)
        except Exception:
            member = None
        if member is not None:
            return member
        fetch_member = getattr(guild, "fetch_member", None)
        if callable(fetch_member):
            try:
                return await fetch_member(user_id)
            except Exception:
                pass
    fetch_user = getattr(client, "fetch_user", None)
    if callable(fetch_user):
        try:
            return await fetch_user(user_id)
        except Exception:
            pass
    return None

# ---------------------------------------------------------
# UI COMPONENTS
# ---------------------------------------------------------

class ReasonModal(discord.ui.Modal):
    def __init__(self, action: str, submitter_id: int, original_message: discord.Message, form_data: dict, selected_role_id: str = None, bot=None, publish_mode: str = "now", locale=None):
        self.locale = _loc_or_default(locale)
        self.publish_mode = publish_mode
        title_key = (
            "forms.reason_modal.approve_title"
            if action == "approve"
            else "forms.reason_modal.reject_title"
        )
        super().__init__(title=_t(title_key, self.locale))
        self.action = action
        self.submitter_id = submitter_id
        self.original_message = original_message
        self.form_data = form_data
        self.selected_role_id = selected_role_id
        self.bot = bot

        self.reason_input = discord.ui.TextInput(
            label=_t("forms.reason_modal.reason_label", self.locale),
            style=discord.TextStyle.paragraph,
            required=False,
            placeholder=_t("forms.reason_modal.reason_placeholder", self.locale),
        )
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        loc = self.locale

        reason = self.reason_input.value or _t("forms.reason_modal.not_specified", loc)
        embed = self.original_message.embeds[0]

        if self.action == "approve":
            decision = _t(
                "forms.reason_modal.approved", loc, user=interaction.user.mention
            )
            decision_color = discord.Color.green()
            dm_title = _t(
                "forms.reason_modal.dm_approved_title",
                loc,
                title=self.form_data["title"],
            )
            
            form_type = self.form_data.get("form_type", 1)
                
            guild = interaction.guild
            user = guild.get_member(self.submitter_id) if guild else None

            if form_type == 2 and user and self.selected_role_id:
                role = guild.get_role(int(self.selected_role_id))
                if role:
                    try:
                        await user.add_roles(
                            role,
                            reason=_t("forms.audit_role_approved_reason", loc),
                        )
                        embed.add_field(
                            name=_t("forms.reason_modal.system_field", loc),
                            value=_t(
                                "forms.reason_modal.role_granted_body",
                                loc,
                                role=role.mention,
                            ),
                            inline=False,
                        )
                    except Exception:
                        log.exception("Role could not be granted on form approval")
                        embed.add_field(
                            name=_t("forms.reason_modal.system_field", loc),
                            value=_t("forms.role_grant_failed_body", loc),
                            inline=False,
                        )
                        
            if form_type == 4:
                publish_channel_id = self.form_data.get("action_target")
                if publish_channel_id:
                    pub_channel = interaction.client.get_channel(int(publish_channel_id))
                    if pub_channel:
                        answers = []
                        # Skip skeleton fields in the current locale and
                        # in legacy Turkish (older messages predate i18n).
                        skip_fields = {
                            _t("forms.reason_modal.decision_field", loc),
                            _t("forms.reason_modal.reason_field", loc),
                            _t("forms.reason_modal.system_field", loc),
                            "Karar",
                            "Sebep",
                            "Sistem",
                        }
                        for field in embed.fields:
                            if field.name not in skip_fields:
                                answers.append(field.value)
                        content = "\n\n".join(answers)
                        
                        pub_embed = discord.Embed(
                            description=_t(
                                "forms.confession_published_description",
                                loc,
                                title=self.form_data["title"],
                                content=content,
                            ),
                            color=discord.Color.purple(),
                        )
                        
                        pub_view = discord.ui.View()
                        pub_view.add_item(discord.ui.Button(
                            label=_t("forms.confess_button", loc),
                            style=discord.ButtonStyle.primary,
                            custom_id=f"trigger_btn_{self.form_data['form_id']}"
                        ))

                        try:
                            await pub_channel.send(embed=pub_embed, view=pub_view)
                            embed.add_field(
                                name=_t("forms.reason_modal.system_field", loc),
                                value=_t(
                                    "forms.reason_modal.published_in_channel_body",
                                    loc,
                                    channel=pub_channel.mention,
                                ),
                                inline=False,
                            )
                        except Exception:
                            log.exception("Form publishing failed")
                            embed.add_field(
                                name=_t("forms.reason_modal.system_field", loc),
                                value=_t(
                                    "forms.reason_modal.publish_failed_body", loc
                                ),
                                inline=False,
                            )

        else:
            decision = _t(
                "forms.reason_modal.rejected", loc, user=interaction.user.mention
            )
            decision_color = discord.Color.red()
            dm_title = _t(
                "forms.reason_modal.dm_rejected_title",
                loc,
                title=self.form_data["title"],
            )

        embed.color = decision_color
        embed.add_field(
            name=_t("forms.reason_modal.decision_field", loc),
            value=decision,
            inline=False,
        )
        embed.add_field(
            name=_t("forms.reason_modal.reason_field", loc),
            value=reason,
            inline=False,
        )

        await self.original_message.edit(embed=embed, view=None)

        # Decision DM follows the suggestion-author pattern: the
        # decision is already applied above, so a failed DM (closed
        # DMs, unreachable or banned submitter) must never break it.
        dm_user = await resolve_dm_recipient(
            interaction.client, interaction.guild, self.submitter_id
        )
        if dm_user:
            dm_embed = discord.Embed(title=dm_title, color=decision_color)
            dm_embed.add_field(
                name=_t("forms.reason_modal.reason_field", loc),
                value=reason,
                inline=False,
            )
            try:
                await dm_user.send(embed=dm_embed)
            except discord.Forbidden:
                log.warning("form DM could not be sent, DMs may be closed (submitter_id=%s)", self.submitter_id)
            except Exception:
                log.warning("form DM could not be sent (submitter_id=%s)", self.submitter_id)


class FormAdminSettingsView(discord.ui.View):
    def __init__(self, bot, locale=None):
        super().__init__(timeout=300)
        self.bot = bot
        self.locale = _loc_or_default(locale)
        for child in self.children:
            if isinstance(child, discord.ui.RoleSelect):
                child.placeholder = _t(
                    "forms.admin_settings.select_role_placeholder", self.locale
                )

    @discord.ui.select(cls=discord.ui.RoleSelect, placeholder="Select the form approver role", min_values=1, max_values=1)
    async def select_role(self, interaction: discord.Interaction, select: discord.ui.RoleSelect):
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc_for_interaction(
            interaction, db=getattr(self.bot, "db", None)
        )
        role = select.values[0]
        await self.bot.db.execute("INSERT OR REPLACE INTO form_admin_roles (guild_id, role_id) VALUES (?, ?)", str(interaction.guild_id), str(role.id))
        await interaction.edit_original_response(content=_t("forms.admin_settings.role_granted_content", loc, role=role.mention))



class AdminReviewView(discord.ui.View):
    def __init__(self, bot, locale=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.locale = _loc_or_default(locale)
        _set_labels(
            self,
            {
                "form_approve_adv": _t("forms.review.approve_button", self.locale),
                "form_reject_adv": _t("forms.review.reject_button", self.locale),
                "form_ticket_adv": _t("forms.review.ticket_button", self.locale),
                "form_settings_adv": _t("forms.review.settings_button", self.locale),
            },
        )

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
        loc = await _resolve_loc_for_interaction(
            interaction, db=getattr(self.bot, "db", None)
        )
        if not await self._check_permissions(interaction):
            return await interaction.response.send_message(panel_denial_text("forms.review.no_permission_body", loc, required_key="errors.panel_required_form_admin_role"), ephemeral=True)
            
        submitter_id, form_data, selected_role_id, publish_mode = await self._parse_state(interaction)
        if not form_data:
            return await interaction.response.send_message(_t("forms.review.form_not_found_body", loc), ephemeral=True)
            
        modal = ReasonModal("approve", submitter_id, interaction.message, form_data, selected_role_id, self.bot, publish_mode=publish_mode, locale=loc)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Reddet", style=discord.ButtonStyle.danger, custom_id="form_reject_adv")
    async def reject_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _resolve_loc_for_interaction(
            interaction, db=getattr(self.bot, "db", None)
        )
        if not await self._check_permissions(interaction):
            return await interaction.response.send_message(panel_denial_text("forms.review.no_permission_body", loc, required_key="errors.panel_required_form_admin_role"), ephemeral=True)
            
        submitter_id, form_data, selected_role_id, _ = await self._parse_state(interaction)
        if not form_data:
            return await interaction.response.send_message(_t("forms.review.form_not_found_body", loc), ephemeral=True)
            
        modal = ReasonModal("reject", submitter_id, interaction.message, form_data, selected_role_id, self.bot, locale=loc)
        await interaction.response.send_modal(modal)
        
    @discord.ui.button(label="🎫 Open Ticket", style=discord.ButtonStyle.secondary, custom_id="form_ticket_adv")
    async def ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _resolve_loc_for_interaction(
            interaction, db=getattr(self.bot, "db", None)
        )
        if not await self._check_permissions(interaction):
            return await interaction.response.send_message(panel_denial_text("forms.review.no_permission_body", loc, required_key="errors.panel_required_form_admin_role"), ephemeral=True)
            
        submitter_id, form_data, _, _ = await self._parse_state(interaction)
            
        await interaction.response.defer(ephemeral=True)
        
        guild = interaction.guild
        submitter = guild.get_member(submitter_id)
        if not submitter:
            return await interaction.followup.send(_t("forms.review.submitter_gone_body", loc), ephemeral=True)
            
        category = discord.utils.get(guild.categories, name="TICKETLAR")
        if not category:
            try:
                category = await guild.create_category("TICKETLAR")
            except Exception:
                log.exception("Ticket category could not be created")
                return await interaction.followup.send(_t("forms.review.category_create_failed_body", loc), ephemeral=True)
                
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            submitter: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        try:
            # Fetch and increment the ticket counter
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

            await ticket_channel.send(_t("forms.review.ticket_channel_intro", loc, submitter=submitter.mention, reviewer=interaction.user.mention), embed=embed, view=close_view)
            
            button.disabled = True
            await interaction.message.edit(view=self)
            
            await interaction.followup.send(_t("forms.review.ticket_opened_body", loc, channel=ticket_channel.mention), ephemeral=True)
        except Exception:
            log.exception("Form ticket channel could not be opened")
            await interaction.followup.send(_t("forms.review.channel_open_failed_body", loc), ephemeral=True)

    @discord.ui.button(label="⚙️ Ayarlar", style=discord.ButtonStyle.secondary, custom_id="form_settings_adv")
    async def settings_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _resolve_loc_for_interaction(
            interaction, db=getattr(self.bot, "db", None)
        )
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message(_t("forms.review.admin_only_body", loc), ephemeral=True)
        
        view = FormAdminSettingsView(self.bot, locale=loc)
        await interaction.response.send_message(_t("forms.review.select_role_prompt", loc), view=view, ephemeral=True)

    async def _parse_state(self, interaction: discord.Interaction):
        import re
        embed = interaction.message.embeds[0]
        
        submitter_match = re.search(r'\((\d+)\)', embed.description)
        submitter_id = int(submitter_match.group(1)) if submitter_match else 0
        
        form_id_match = re.search(r'Form ID: (\S+)', embed.footer.text)
        form_id = form_id_match.group(1) if form_id_match else None
        
        form_data_row = await self.bot.db.fetchone("SELECT * FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, str(interaction.guild_id))
        if not form_data_row:
            return submitter_id, None, None, "now"
            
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
    def __init__(self, form_data: dict, questions: list, bot_db, bot, selected_role_id: str = None, publish_mode: str = "now", locale=None):
        self.locale = _loc_or_default(locale)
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
        loc = self.locale
        user_id = interaction.user.id
        now = time.time()
        last_submit = _form_cooldowns.get(user_id, 0.0)

        if now - last_submit < 20.0:
            remaining = int(20.0 - (now - last_submit))
            return await interaction.response.send_message(_plural("forms.cooldown_wait", remaining, loc), ephemeral=True)
            
        _form_cooldowns[user_id] = now
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        target_channel = interaction.client.get_channel(int(self.form_data["channel_id"]))
        
        embed = discord.Embed(
            title=_t("forms.submission.title_new_response", loc),
            color=discord.Color.blue(),
        )
        embed.description = _t(
            "forms.submission.description",
            loc,
            user=interaction.user.mention,
            user_id=interaction.user.id,
            title=self.form_data["title"],
        )
        
        if self.selected_role_id:
            role = guild.get_role(int(self.selected_role_id))
            if role:
                embed.description += _t(
                    "forms.submission.selected_role_line", loc, role=role.mention
                )
        
        for i, q in enumerate(self.questions):
            question = q["question_text"]
            answer = self.inputs[i].value
            embed.add_field(name=question, value=answer, inline=False)
            
        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        embed.set_footer(text=f"Form ID: {self.form_data['form_id']} • {now}")

        user_embed = embed.copy()
        form_type = self.form_data.get("form_type", 1)

        # Build detailed log text for DB
        answers_text = ""
        for i, q in enumerate(self.questions):
            answers_text += f"\n**{q['question_text']}**\n{self.inputs[i].value}\n"
        
        emoji = "📝"
        form_name = _t("forms.submission.log_name_application", loc)
        if form_type == 4:
            emoji = "🕵️"
            form_name = _t("forms.submission.log_name_confession", loc)
        elif form_type == 2:
            emoji = "🛡️"
            form_name = _t("forms.submission.log_name_role_application", loc)

        log_text = _t(
            "forms.submission.log_text",
            loc,
            emoji=emoji,
            name=form_name,
            title=self.form_data["title"],
            answers=answers_text,
        )

        appeal_case_id = None
        if form_type == 4 and self.form_data.get("auto_approve", 1) == 1:
            if self.publish_mode == "offline":
                user_embed.title = _t("forms.confession.received_offline_title", loc)
                user_embed.color = discord.Color.orange()
                await interaction.followup.send(_t("forms.confession.saved_offline_body", loc), embed=user_embed, ephemeral=True)
            elif self.publish_mode == "random":
                user_embed.title = _t("forms.confession.received_random_title", loc)
                user_embed.color = discord.Color.orange()
                await interaction.followup.send(_t("forms.confession.saved_random_body", loc), embed=user_embed, ephemeral=True)
            else:
                user_embed.title = _t("forms.confession.auto_approved_title", loc)
                user_embed.color = discord.Color.green()
                await interaction.followup.send(_t("forms.confession.auto_approved_body", loc), embed=user_embed, ephemeral=True)
            
            publish_channel_id = self.form_data.get("action_target")
            if publish_channel_id:
                publish_channel = interaction.client.get_channel(int(publish_channel_id))
                if publish_channel:
                    answers = [inp.value for inp in self.inputs]
                    content = "\n\n".join(answers)
                    
                    publish_embed = discord.Embed(
                        description=_t(
                            "forms.confession_published_description",
                            loc,
                            title=self.form_data["title"],
                            content=content,
                        ),
                        color=discord.Color.purple(),
                    )
                    now_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
                    publish_embed.set_footer(text=f"Form ID: {self.form_data['form_id']} • {now_str}")
                    
                    if self.publish_mode == "now":
                        pub_view = discord.ui.View()
                        pub_view.add_item(discord.ui.Button(
                            label=_t("forms.confess_button", loc),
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
                await target_channel.send(_t("forms.confession.log_auto_approved", loc, mode=self.publish_mode), embed=embed)
        elif form_type == 2 and self.form_data.get("auto_approve", 1) == 1:
            if self.selected_role_id:
                role = guild.get_role(int(self.selected_role_id))
                if role:
                    try:
                        await interaction.user.add_roles(role, reason=_t("forms.audit_role_auto_approved_reason", loc))
                        embed.add_field(name=_t("forms.reason_modal.system_field", loc), value=_t("forms.role_auto.granted_field_body", loc, role=role.mention), inline=False)

                        user_embed.title = _t("forms.role_auto.approved_title", loc)
                        user_embed.color = discord.Color.green()
                        user_embed.add_field(name=_t("forms.reason_modal.system_field", loc), value=_t("forms.role_auto.granted_user_body", loc, role=role.name), inline=False)

                        await interaction.followup.send(_t("forms.role_auto.approved_body", loc), embed=user_embed, ephemeral=True)

                        if target_channel:
                            await target_channel.send(_t("forms.role_auto.log_approved", loc), embed=embed)
                            
                    except Exception:
                        log.exception("Role could not be granted during auto-approval")
                        embed.add_field(name=_t("forms.reason_modal.system_error_field", loc), value=_t("forms.role_grant_failed_body", loc), inline=False)
                        user_embed.title = _t("forms.role_auto.grant_error_title", loc)
                        user_embed.color = discord.Color.red()
                        await interaction.followup.send(_t("forms.role_auto.grant_error_body", loc), embed=user_embed, ephemeral=True)
                        if target_channel:
                            await target_channel.send(_t("forms.role_auto.log_grant_error", loc), embed=embed)
                else:
                    await interaction.followup.send(_t("forms.role_auto.role_not_found_body", loc), ephemeral=True)
                    if target_channel:
                        await target_channel.send(_t("forms.role_auto.log_role_not_found", loc), embed=embed)
            else:
                await interaction.followup.send(_t("forms.role_auto.no_role_selected_body", loc), ephemeral=True)
        else:
            # Appeal forms link to the warned case named in the first
            # answer, so staff see the record being appealed next to
            # the appeal itself in the review channel.
            if is_appeal_form(self.form_data):
                case_db = self.bot_db or getattr(self.bot, "db", None)
                first_answer = self.inputs[0].value if self.inputs else ""
                appeal_case_id, case_row, case_status = await lookup_appeal_case(
                    case_db, guild.id, interaction.user.id, first_answer
                )
                if case_status == "found":
                    case_body = _t(
                        "forms.appeal.case_found_body",
                        loc,
                        id=appeal_case_id,
                        reason=_row_get(case_row, "reason", "—"),
                        mod=f"<@{_row_get(case_row, 'mod_id', '?')}>",
                        date=str(_row_get(case_row, "timestamp", ""))[:10],
                    )
                elif case_status == "mismatch":
                    case_body = _t("forms.appeal.case_mismatch_body", loc)
                    appeal_case_id = None
                else:
                    case_body = _t("forms.appeal.case_not_found_body", loc)
                    appeal_case_id = None
                embed.add_field(
                    name=_t("forms.appeal.case_field", loc),
                    value=case_body,
                    inline=False,
                )

            user_embed.title = _t("forms.submission.received_pending_title", loc)
            user_embed.color = discord.Color.orange()
            await interaction.followup.send(_t("forms.submission.received_pending_body", loc), embed=user_embed, ephemeral=True)
            
            if target_channel:
                view = AdminReviewView(bot=self.bot)
                await target_channel.send(embed=embed, view=view)

        if hasattr(self.bot, "db"):
            log_details = {
                "username": str(interaction.user.id),
                "text": log_text,
            }
            if appeal_case_id is not None:
                log_details["appeal_case_id"] = appeal_case_id
            await self.bot.db.log_db_event(
                guild_id=guild.id,
                event_type="app_create",
                setting_key=None,
                user_id=str(interaction.user.id),
                details=log_details,
                channel_id=str(interaction.channel_id) if interaction.channel_id else (str(target_channel.id) if target_channel else None)
            )


import re

class DynamicFormRoleSelect(discord.ui.DynamicItem[discord.ui.Select], template=r'select_form_(?P<id>[a-zA-Z0-9_-]+)'):
    def __init__(self, form_id: str, form_data: dict, questions: list, roles: list[discord.Role], bot, locale=None):
        self.form_id = form_id
        self.form_data = form_data
        self.questions = questions
        self.bot = bot
        self.locale = _loc_or_default(locale)
        options = [
            discord.SelectOption(label=r.name, value=str(r.id), description=_t("forms.role_select.option_description", self.locale))
            for r in roles
        ]
        super().__init__(discord.ui.Select(
            placeholder=_t("forms.role_select.placeholder", self.locale), 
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

        loc = await _resolve_loc_for_interaction(interaction)
        return cls(form_id, form_data, qs, roles, bot, locale=loc)

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        selected_role_id = self.item.values[0]
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, selected_role_id=selected_role_id, locale=loc)
        await interaction.response.send_modal(modal)


class PublishModeView(discord.ui.View):
    def __init__(self, form_data: dict, questions: list, bot, locale=None):
        super().__init__(timeout=300)
        self.form_data = form_data
        self.questions = questions
        self.bot = bot
        self.locale = _loc_or_default(locale)
        _set_labels(
            self,
            {
                "pub_now": _t("forms.publish_mode.now_button", self.locale),
                "pub_offline": _t("forms.publish_mode.offline_button", self.locale),
                "pub_random": _t("forms.publish_mode.random_button", self.locale),
            },
        )

    @discord.ui.button(label="Publish Now", style=discord.ButtonStyle.primary, custom_id="pub_now")
    async def btn_now(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, publish_mode="now", locale=loc)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="When Offline", style=discord.ButtonStyle.secondary, custom_id="pub_offline")
    async def btn_offline(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, publish_mode="offline", locale=loc)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Random Within 1 Hour", style=discord.ButtonStyle.secondary, custom_id="pub_random")
    async def btn_random(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, publish_mode="random", locale=loc)
        await interaction.response.send_modal(modal)

    async def callback(self, interaction: discord.Interaction):
        pass  # Not used directly on View


class DynamicFormTriggerButton(discord.ui.DynamicItem[discord.ui.Button], template=r'trigger_btn_(?P<id>[a-zA-Z0-9_-]+)'):
    def __init__(self, form_id: str, form_data: dict, questions: list, bot, locale=None):
        self.form_id = form_id
        self.form_data = form_data
        self.questions = questions
        self.bot = bot
        self.locale = _loc_or_default(locale)
        button_key = (
            "forms.confess_button"
            if form_data.get("form_type") == 4
            else "forms.trigger.fill_button"
        )
        super().__init__(discord.ui.Button(
            label=_t(button_key, self.locale),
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

        loc = await _resolve_loc_for_interaction(interaction)
        return cls(form_id, form_data, qs, bot, locale=loc)

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        if self.form_data.get("form_type") == 4:
            view = PublishModeView(self.form_data, self.questions, self.bot, locale=loc)
            await interaction.response.send_message(_t("forms.trigger.confession_when_prompt", loc), view=view, ephemeral=True)
        else:
            modal = DynamicFormModal(self.form_data, self.questions, self.bot.db, self.bot, locale=loc)
            await interaction.response.send_modal(modal)


class FormTriggerViewSelect(discord.ui.View):
    def __init__(self, form_data: dict, questions: list, roles: list[discord.Role], bot, locale=None):
        super().__init__(timeout=None)
        self.add_item(DynamicFormRoleSelect(str(form_data['form_id']), form_data, questions, roles, bot, locale=locale))

class FormTriggerViewButton(discord.ui.View):
    def __init__(self, form_data: dict, questions: list, bot, locale=None):
        super().__init__(timeout=None)
        self.add_item(DynamicFormTriggerButton(str(form_data['form_id']), form_data, questions, bot, locale=locale))

# ---------------------------------------------------------
# Form deletion panel (UX-M): prefix-only f.formpanel entry.
# Flow: panel button -> form Select -> confirmation view -> existing DELETE.
# No new hybrid/slash node; no schema/DB change.
# ---------------------------------------------------------

async def _can_delete_form(interaction: discord.Interaction) -> bool:
    """Re-checks the `form_sil` owner permission at confirmation time."""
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
    """Confirmation for deleting the selected form. Non-owner interactions are rejected."""

    def __init__(self, bot, owner_id: int, guild_id: str, form_id: str, title: str = "", locale=None):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self.form_id = form_id
        self.title = title
        self.locale = _loc_or_default(locale)
        _set_labels(
            self,
            {
                "form_delete_confirm": _t("forms.delete.confirm_button", self.locale),
                "form_delete_cancel": _t("forms.delete.cancel_button", self.locale),
            },
        )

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

    @discord.ui.button(label="Evet, Sil", emoji="🗑️", style=discord.ButtonStyle.danger, row=0, custom_id="form_delete_confirm")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        thumb = bot_thumbnail(self.bot)
        if not await _can_delete_form(interaction):
            await interaction.followup.send(embed=error_embed(
                _t("forms.delete.unauthorized_title", loc),
                panel_denial_text("forms.delete.unauthorized_body", loc, required_key="errors.panel_required_admin_role"),
                thumbnail_url=thumb,
            ), ephemeral=True)
            await self._finish(interaction)
            return
        existing = await self.bot.db.fetchone(
            "SELECT form_id, title FROM custom_forms WHERE form_id=? AND guild_id=?",
            self.form_id, self.guild_id,
        )
        if not existing:
            await interaction.followup.send(embed=error_embed(
                _t("forms.delete.not_found_title", loc),
                _t("forms.delete.not_found_body", loc, form_id=self.form_id),
                thumbnail_url=thumb,
            ), ephemeral=True)
            await self._finish(interaction)
            return
        # Same DELETE path as form_sil (custom_forms row only).
        await self.bot.db.execute("DELETE FROM custom_forms WHERE form_id=? AND guild_id=?", self.form_id, self.guild_id)
        await interaction.followup.send(embed=success_embed(
            _t("forms.delete.deleted_title", loc),
            _t("forms.delete.deleted_body", loc, form_id=self.form_id),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
            fields=[(_t("forms.field_form", loc), f"`{self.form_id}` — {_form_row_value(existing, 'title')}", False)],
        ), ephemeral=True)
        await self._finish(interaction)

    @discord.ui.button(label="Cancel", emoji="↩️", style=discord.ButtonStyle.secondary, row=0, custom_id="form_delete_cancel")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        await interaction.followup.send(embed=standard_embed(
            title=_t("forms.delete.cancelled_title", loc),
            description=_t("forms.delete.cancelled_body", loc, form_id=self.form_id),
            color=discord.Color.greyple(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=_t("forms.footer", loc),
        ), ephemeral=True)
        await self._finish(interaction)


class _FormDeleteSelect(discord.ui.Select):
    def __init__(self, bot, owner_id: int, guild_id: str, rows, locale=None):
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self.locale = _loc_or_default(locale)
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
            placeholder=_t("forms.delete.select_placeholder", self.locale),
            min_values=1,
            max_values=1,
            options=options or [discord.SelectOption(label=_t("forms.delete.no_forms_option", self.locale), value="__none__")],
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        form_id = self.values[0] if self.values else None
        if not form_id or form_id == "__none__" or form_id not in self._titles:
            await interaction.followup.send(embed=error_embed(
                _t("forms.delete.no_selection_title", loc),
                _t("forms.delete.no_selection_body", loc),
                thumbnail_url=bot_thumbnail(self.bot),
            ), ephemeral=True)
            return
        title = self._titles[form_id]
        view = self.view
        await interaction.followup.send(embed=standard_embed(
            title=_t("forms.delete.confirm_title", loc),
            description=_t("forms.delete.confirm_body", loc, form_id=form_id, title=title),
            color=discord.Color.red(),
            thumbnail_url=bot_thumbnail(self.bot),
            footer=_t("forms.footer", loc),
        ), ephemeral=True, view=FormDeleteConfirmView(self.bot, self.owner_id, self.guild_id, form_id, title, locale=loc))
        if view is not None:
            view.stop()


class FormDeleteSelectView(discord.ui.View):
    """Lets the user pick a registered form via Select (no ID typing)."""

    def __init__(self, bot, owner_id: int, guild_id: str, rows, locale=None):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = str(guild_id)
        self.locale = _loc_or_default(locale)
        self.add_item(_FormDeleteSelect(bot, owner_id, guild_id, rows, locale=self.locale))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id


class FormDeletePanelView(discord.ui.View):
    """`f.formpanel` entry panel: button -> Select -> confirmation -> delete."""

    def __init__(self, bot, owner_id: int, locale=None):
        super().__init__(timeout=180)
        self.bot = bot
        self.owner_id = owner_id
        self.locale = _loc_or_default(locale)
        _set_labels(
            self, {"form_panel_delete": _t("forms.delete.panel_button", self.locale)}
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Form Sil", emoji="🗑️", style=discord.ButtonStyle.danger, row=0, custom_id="form_panel_delete")
    async def btn_delete_form(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _resolve_loc_for_interaction(interaction, db=getattr(self.bot, "db", None))
        thumb = bot_thumbnail(self.bot)
        if not interaction.guild:
            await interaction.followup.send(embed=error_embed(
                _t("forms.delete.guild_only_title", loc),
                _t("forms.delete.guild_only_body", loc),
                thumbnail_url=thumb,
            ), ephemeral=True)
            return
        rows = await self.bot.db.fetchall(
            "SELECT form_id, title FROM custom_forms WHERE guild_id=? ORDER BY form_id",
            str(interaction.guild.id),
        )
        if not rows:
            await interaction.followup.send(embed=error_embed(
                _t("forms.delete.not_found_title", loc),
                _t("forms.delete.no_forms_body", loc),
                thumbnail_url=thumb,
            ), ephemeral=True)
            return
        await interaction.followup.send(embed=standard_embed(
            title=_t("forms.delete.select_title", loc),
            description=_t("forms.delete.select_body", loc),
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
        ), ephemeral=True, view=FormDeleteSelectView(self.bot, self.owner_id, str(interaction.guild.id), rows, locale=loc))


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
        description="Sets up and manages the custom form system",
    )
    @kumiho_check(default_access="owner")
    async def form_group(self, ctx: commands.Context):
        """Opens the form system setup panel.

**Usage:** `{prefix}form` • `/form`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        from Commands.administration.setup import FormSetupView
        embed = standard_embed(
            title=_t("forms.setup.title", loc),
            description=_t("forms.setup.body", loc),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_t("forms.footer", loc),
            fields=[
                (_t("forms.setup.field_create", loc), "`/form olustur`", True),
                (_t("forms.setup.field_delete", loc), "`/form sil`", True),
                (_t("forms.setup.field_send", loc), "`/form mesaj`", True),
                (_t("forms.appeal.field_template", loc), "`/form sablon`", True),
            ],
        )
        await ctx.send(embed=embed, view=FormSetupView(self.bot, loc=loc))

    async def cog_load(self):
        if not self.web_actions_loop.is_running():
            self.web_actions_loop.start()

    async def cog_unload(self):
        self.web_actions_loop.cancel()

    @tasks.loop(seconds=5, reconnect=True)
    async def web_actions_loop(self):
        try:
            # Fetch pending summon_form actions only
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
                        
                        loc = await _resolve_loc(self.bot.db, guild_id=guild_id)
                        embed = discord.Embed(
                            title=form_data["title"],
                            description=_t("forms.trigger.intro_body", loc),
                            color=discord.Color.blurple()
                        )
                        
                        if form_type == 2:
                            roles_db = await self.bot.db.fetchall("SELECT role_id FROM form_roles WHERE form_id=? AND guild_id=?", form_id, guild_id)
                            roles = []
                            for r_db in roles_db:
                                r = guild.get_role(int(r_db["role_id"]))
                                if r: roles.append(r)
                            
                            if not roles:
                                await channel.send(_t("forms.web_action.roles_missing_warning", loc, title=form_data['title']))
                                continue
                                
                            view = FormTriggerViewSelect(form_data, qs, roles, self.bot, locale=loc)
                        else:
                            view = FormTriggerViewButton(form_data, qs, self.bot, locale=loc)
                        
                        if isinstance(channel, discord.ForumChannel):
                            await channel.create_thread(name=form_data["title"], embed=embed, view=view)
                        else:
                            await channel.send(embed=embed, view=view)
                except Exception:
                    log.exception("Web action error")
                finally:
                    # Mark as processed
                    await self.bot.db.execute("UPDATE web_actions SET status='completed' WHERE action_id=?", action_id)
        except Exception:
            log.exception("Web action loop error")

    @form_group.command(
        name="olustur",
        aliases=["create"],
        description="Creates a new custom form (log, role application, or confession form)",
    )
    @kumiho_check("owner")
    @app_commands.describe(
        form_id=app_commands.locale_str("forms.create.param_form_id"),
        baslik=app_commands.locale_str("forms.create.param_baslik"),
        form_turu=app_commands.locale_str("forms.create.param_form_turu"),
        soru_1=app_commands.locale_str("forms.create.param_soru_1"),
        soru_2=app_commands.locale_str("forms.create.param_soru_2"),
        soru_3=app_commands.locale_str("forms.create.param_soru_3"),
        soru_4=app_commands.locale_str("forms.create.param_soru_4"),
        soru_5=app_commands.locale_str("forms.create.param_soru_5"),
        hedef_kanal=app_commands.locale_str("forms.create.param_hedef_kanal"),
        hedef_roller=app_commands.locale_str("forms.create.param_hedef_roller"),
        yayin_kanali=app_commands.locale_str("forms.create.param_yayin_kanali"),
    )
    @app_commands.choices(form_turu=[
        app_commands.Choice(name=app_commands.locale_str("forms.create.type_log_only"), value=1),
        app_commands.Choice(name=app_commands.locale_str("forms.create.type_role"), value=2),
        app_commands.Choice(name=app_commands.locale_str("forms.create.type_auto_publish"), value=4),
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
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        question_list = [{"question_text": soru_1}]
        if soru_2: question_list.append({"question_text": soru_2})
        if soru_3: question_list.append({"question_text": soru_3})
        if soru_4: question_list.append({"question_text": soru_4})
        if soru_5: question_list.append({"question_text": soru_5})

        existing = await self.bot.db.fetchone("SELECT form_id FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, g_id)
        if existing:
            return await ctx.send(embed=error_embed(
                _t("forms.create.already_exists_title", loc),
                _t("forms.create.already_exists_body", loc, form_id=form_id),
                thumbnail_url=thumb,
            ))
            
        r_ids = []
        action_target = None
        
        if form_turu.value == 2:
            if not hedef_roller:
                return await ctx.send(embed=usage_embed(
                    f"/form olustur ... hedef_roller:<rol_id,rol_id>",

                    description=_t("forms.create.roles_required_body", loc),
                    thumbnail_url=thumb,
                    locale=loc,
                ))
            r_ids = re.findall(r'\d+', hedef_roller)
            if not r_ids:
                return await ctx.send(embed=error_embed(
                    _t("forms.create.invalid_role_id_title", loc),
                    _t("forms.create.invalid_role_id_body", loc),
                    thumbnail_url=thumb,
                ))
            if len(r_ids) > 5:
                return await ctx.send(embed=error_embed(
                    _t("forms.create.too_many_roles_title", loc),
                    _t("forms.create.too_many_roles_body", loc),
                    thumbnail_url=thumb,
                ))
            
        if form_turu.value in [1, 2] and not hedef_kanal:
            return await ctx.send(embed=usage_embed(
                "/form olustur ... hedef_kanal:#kanal",
                description=_t("forms.create.target_channel_required_body", loc),
                thumbnail_url=thumb,
                locale=loc,
            ))
            
        if form_turu.value == 4:
            if not yayin_kanali:
                return await ctx.send(embed=usage_embed(
                    "/form olustur ... yayin_kanali:#kanal",
                    description=_t("forms.create.publish_channel_required_body", loc),
                    thumbnail_url=thumb,
                    locale=loc,
                ))
            action_target = str(yayin_kanali.id)

        channel_id_str = str(hedef_kanal.id) if hedef_kanal else "0"

        # 1. Insert the form record
        await self.bot.db.execute(
            "INSERT INTO custom_forms (form_id, guild_id, title, channel_id, form_type, action_target) VALUES (?, ?, ?, ?, ?, ?)",
            form_id, g_id, baslik[:45], channel_id_str, form_turu.value, action_target
        )
        
        # 2. Insert the questions
        q_data = [(form_id, g_id, q["question_text"]) for q in question_list]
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
            self.bot.add_view(FormTriggerViewButton(form_data, question_list, self.bot, locale=loc))

        await ctx.send(embed=success_embed(
            _t("forms.create.success_title", loc),
            _t("forms.create.success_body", loc, title=baslik),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
            fields=[
                (_t("forms.field_form_id", loc), f"`{form_id}`", True),
                (_t("forms.create.field_form_type", loc), form_turu.name, True),
                (_t("forms.field_question_count", loc), str(len(question_list)), True),
                (_t("forms.create.field_target_channel", loc), hedef_kanal.mention if hedef_kanal else "—", True),
                (_t("forms.create.field_publish_channel", loc), yayin_kanali.mention if yayin_kanali else "—", True),
            ],
        ))

    @form_group.command(
        name="sil",
        aliases=["delete"],
        description="Deletes a form and its questions from the database",
    )
    @kumiho_check("owner")
    @app_commands.describe(form_id=app_commands.locale_str("forms.create.param_form_id_delete"))
    async def form_sil(self, ctx: commands.Context, form_id: str):
        """Deletes a form from the database.

**Usage:** `/form sil form_id:<id>` • `{prefix}form sil <id>` • `{prefix}form_delete <id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        existing = await self.bot.db.fetchone("SELECT form_id, title FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, g_id)
        if not existing:
            return await ctx.send(embed=error_embed(
                _t("forms.delete.not_found_title", loc),
                _t("forms.delete.not_found_body", loc, form_id=form_id),
                thumbnail_url=thumb,
            ))

        await self.bot.db.execute("DELETE FROM custom_forms WHERE form_id=? AND guild_id=?", form_id, g_id)
        await ctx.send(embed=success_embed(
            _t("forms.delete.deleted_title", loc),
            _t("forms.delete.deleted_body", loc, form_id=form_id),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
            fields=[(_t("forms.field_form", loc), f"`{form_id}` — {existing['title']}", False)],
        ))

    @commands.command(name="formpanel", aliases=["form_panel"])
    @kumiho_check("owner")
    async def form_panel(self, ctx: commands.Context):
        """Opens the form deletion panel (pick via Select, no ID typing).

**Usage:** `{prefix}formpanel`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not ctx.guild:
            return await ctx.send(embed=error_embed(
                _t("forms.delete.guild_only_title", loc),
                _t("forms.delete.guild_only_body", loc),
                thumbnail_url=thumb,
            ), ephemeral=True)
        await ctx.send(embed=standard_embed(
            title=_t("forms.delete.panel_title", loc),
            description=_t("forms.delete.panel_body", loc),
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
        ), view=FormDeletePanelView(self.bot, ctx.author.id, locale=loc), ephemeral=True)

    @form_group.command(
        name="mesaj",
        aliases=["send_message"],
        description="Posts the form button/menu in this channel so users can fill it out",

    )
    @kumiho_check("owner")
    @app_commands.describe(form_id=app_commands.locale_str("forms.create.param_form_id_post"))
    async def form_mesaji_gonder(self, ctx: commands.Context, form_id: str):
        """Posts the form trigger message to the channel.

**Usage:** `/form mesaj form_id:<id>` • `{prefix}form mesaj <id>` • `{prefix}form_send_message <id>`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)
        form_data_row = await self.bot.db.fetchone(
            "SELECT * FROM custom_forms WHERE form_id = ? AND guild_id = ?",
            form_id, g_id
        )

        if not form_data_row:
            return await ctx.send(embed=error_embed(
                _t("forms.send.not_found_title", loc),
                _t("forms.send.not_found_body", loc),
                thumbnail_url=thumb,
            ))
            
        form_data = dict(form_data_row)
        form_type = form_data.get("form_type", 1)
        
        questions = await self.bot.db.fetchall("SELECT question_text FROM form_questions WHERE form_id=? AND guild_id=?", form_id, g_id)
        qs = [dict(q) for q in questions]
        
        embed = standard_embed(
            title=form_data["title"],
            description=_t("forms.trigger.intro_body", loc),
            color=discord.Color.blurple(),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
            fields=[(_t("forms.field_question_count", loc), str(len(qs)), True), (_t("forms.field_form_id", loc), f"`{form_id}`", True)],
        )
        
        if form_type == 2:
            roles_db = await self.bot.db.fetchall("SELECT role_id FROM form_roles WHERE form_id=? AND guild_id=?", form_id, g_id)
            roles = []
            for r_db in roles_db:
                r = ctx.guild.get_role(int(r_db["role_id"]))
                if r: roles.append(r)
                
            if not roles:
                return await ctx.send(embed=error_embed(
                    _t("forms.send.role_not_found_title", loc),
                    _t("forms.send.role_not_found_body", loc),
                    thumbnail_url=thumb,
                ))

            view = FormTriggerViewSelect(form_data, qs, roles, self.bot, locale=loc)
        else:
            view = FormTriggerViewButton(form_data, qs, self.bot, locale=loc)
        
        if isinstance(ctx.channel, discord.ForumChannel):
            thread = await ctx.channel.create_thread(name=form_data["title"], embed=embed, view=view)
            target = getattr(thread, "thread", thread)
            target_text = f"<#{target.id}>"
        else:
            await ctx.channel.send(embed=embed, view=view)
            target_text = ctx.channel.mention

        await ctx.send(embed=success_embed(
            _t("forms.send.success_title", loc),
            _t("forms.send.success_body", loc, form_id=form_id, target=target_text),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
            fields=[(_t("forms.field_form", loc), form_data["title"], True), (_t("forms.send.field_channel", loc), target_text, True)],
        ))


    @form_group.command(
        name="sablon",
        aliases=["template"],
        description="Installs the ready-made punishment appeal form in one step",
    )
    @kumiho_check("owner")
    async def form_sablon(self, ctx: commands.Context):
        """Installs the ready-made appeal form (case number, reason, evidence questions).

        Creates the appeals category, the staff review log channel and
        the ``appeal-1`` form, then posts the form button in the log
        channel. Appeals always go through staff review (approve /
        reject buttons, decision DM to the author).

**Usage:** `/form sablon` • `{prefix}form sablon`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not ctx.guild:
            return await ctx.send(embed=error_embed(
                _t("forms.delete.guild_only_title", loc),
                _t("forms.delete.guild_only_body", loc),
                thumbnail_url=thumb,
            ), ephemeral=True)
        g_id = str(ctx.guild.id)
        template = appeal_template(loc)

        existing = await self.bot.db.fetchone(
            "SELECT form_id FROM custom_forms WHERE form_id=? AND guild_id=?",
            template["form_id"], g_id,
        )
        if existing:
            return await ctx.send(embed=error_embed(
                _t("forms.create.already_exists_title", loc),
                _t("forms.appeal.template_exists_body", loc),
                thumbnail_url=thumb,
            ))

        try:
            category = await ctx.guild.create_category(
                _t("forms.appeal.category_name", loc), reason="Appeal form template setup"
            )
            log_channel = await ctx.guild.create_text_channel(
                name=_t("forms.appeal.log_channel_name", loc), category=category
            )
        except Exception:
            log.exception("Appeal template channels could not be created")
            return await ctx.send(embed=error_embed(
                _t("forms.appeal.template_failed_title", loc),
                _t("forms.review.category_create_failed_body", loc),
                thumbnail_url=thumb,
            ))

        await self.bot.db.execute(
            "INSERT INTO custom_forms (form_id, guild_id, title, channel_id, form_type, auto_approve) VALUES (?, ?, ?, ?, ?, ?)",
            template["form_id"], g_id, template["title"], str(log_channel.id), 1, 0,
        )
        await self.bot.db.executemany(
            "INSERT INTO form_questions (form_id, guild_id, question_text) VALUES (?, ?, ?)",
            [(template["form_id"], g_id, q["question_text"]) for q in template["questions"]],
        )

        form_data = {
            "form_id": template["form_id"], "guild_id": g_id,
            "title": template["title"], "channel_id": str(log_channel.id),
            "form_type": 1, "action_target": None, "auto_approve": 0,
        }
        view = FormTriggerViewButton(form_data, template["questions"], self.bot, locale=loc)
        self.bot.add_view(view)
        await log_channel.send(
            embed=standard_embed(
                title=template["title"],
                description=_t("forms.trigger.intro_body", loc),
                color=discord.Color.blurple(),
                thumbnail_url=thumb,
                footer=_t("forms.footer", loc),
            ),
            view=view,
        )

        await ctx.send(embed=success_embed(
            _t("forms.appeal.template_created_title", loc),
            _t("forms.appeal.template_created_body", loc, channel=log_channel.mention),
            thumbnail_url=thumb,
            footer=_t("forms.footer", loc),
            fields=[
                (_t("forms.field_form_id", loc), f"`{template['form_id']}`", True),
                (_t("forms.field_question_count", loc), str(len(template["questions"])), True),
                (_t("forms.create.field_target_channel", loc), log_channel.mention, True),
            ],
        ))


    # ── Prefix-only shortcuts (never added to slash; same bodies as /form subcommands) ──

    @commands.hybrid_command(
        name="form_create",
        aliases=["form_olustur"],
        with_app_command=False,
        description=app_commands.locale_str("cmd.form_create.help"),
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
        description=app_commands.locale_str("cmd.form_delete.help"),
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
        description=app_commands.locale_str("cmd.form_send_message.help"),
    )
    @kumiho_check("owner")
    async def form_send_message(self, ctx: commands.Context, form_id: str):
        """Posts the form trigger message to the channel (prefix shortcut).

**Usage:** `{prefix}form_send_message <id>` • `/form mesaj form_id:<id>`"""
        await FormsCog.form_mesaji_gonder.callback(self, ctx, form_id)


# ---------------------------------------------------------------------------
# Autocompletes (bound after the class definition for hybrid commands)
# ---------------------------------------------------------------------------

async def _form_id_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Suggests registered forms for the form ID parameter."""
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
