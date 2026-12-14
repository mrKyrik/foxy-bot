from __future__ import annotations
import discord
from discord.ext import commands, tasks
import inspect
import logging
import asyncio
from discord import app_commands
from core import i18n_store
from core.checks import kumiho_app_check, kumiho_check
from core.embed import bot_thumbnail, panel_denial_text, standard_embed
from core.i18n import plural, t

log = logging.getLogger("Commands.private_voice")

import time

# {channel_id: [timestamp1, timestamp2]} - rename cooldown tracker
_rename_history: dict[int, list[float]] = {}

# Button spam protection: panel actions (lock/hide/bitrate) from the same
# user on the same channel must be at least this far apart. A double-click
# used to toggle twice and burn Discord API quota.
_PV_ACTION_COOLDOWN = 2.0
_pv_action_ts: dict[tuple[int, int], float] = {}


def _pv_action_on_cooldown(channel_id: int, user_id: int) -> bool:
    """True means the action must be blocked now (timestamp not updated)."""
    now = time.monotonic()
    key = (channel_id, user_id)
    last = _pv_action_ts.get(key)
    if last is not None and now - last < _PV_ACTION_COOLDOWN:
        return True
    _pv_action_ts[key] = now
    if len(_pv_action_ts) > 512:  # memory bound: drop expired entries
        for k in [k for k, t in _pv_action_ts.items()
                  if now - t >= _PV_ACTION_COOLDOWN]:
            del _pv_action_ts[k]
    return False

_PRIVATE_VOICE_COLOR = discord.Color(0x009688)


def _parse_snowflake(value) -> int | None:
    """Return ``value`` as an int only if it is a plain Discord snowflake.

    DB id columns are stored as text, and a legacy/manual row can hold a
    non-numeric value (the live ``'channel123'`` poison row). Digits must
    never be extracted from such a string — ``'channel123'`` is not channel
    123 — so anything that is not a pure digit string (or an int) yields
    ``None`` and the caller treats the row as unresolvable dead state.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text and text.isascii() and text.isdigit():
            return int(text)
    return None


async def _pv_loc(db, user_id=None, guild_id=None) -> str:
    """Resolve the effective locale for a private-voice surface.

    Fake/missing DBs (no async ``get_user_locale``, e.g. MagicMock in
    tests) keep the legacy ``tr`` default instead of falling through to
    ``en``; the same guard pattern lives in ``main._resolve_ctx_locale``.
    Resolution failures also fall back to ``tr`` with a warning, matching
    the onboarding tour entry point.
    """
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        return await i18n_store.resolve_locale(
            db, user_id=user_id, guild_id=guild_id
        )
    except Exception:
        log.warning("private_voice: locale resolution failed; falling back to tr", exc_info=True)
        return "tr"


async def _pv_loc_for_interaction(interaction) -> str:
    """Resolve locale from an interaction without auto-record writes."""
    db = getattr(getattr(interaction, "client", None), "db", None)
    guild = getattr(interaction, "guild", None)
    return await _pv_loc(
        db,
        user_id=getattr(getattr(interaction, "user", None), "id", None),
        guild_id=getattr(guild, "id", None),
    )


def _pv_relabel(view, custom_id: str, label: str) -> None:
    """Set the label of the button with ``custom_id`` on ``view``."""
    for child in getattr(view, "children", []):
        if isinstance(child, discord.ui.Button) and child.custom_id == custom_id:
            child.label = label


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Post-defer reply: followup on slash (visibility preserved), ctx.send on prefix."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


async def _pv_is_room_owner(interaction: discord.Interaction) -> bool:
    """Re-verify room ownership from the DB (fail-closed: error/no row -> False)."""
    try:
        row = await interaction.client.db.fetchone(
            "SELECT owner_id FROM private_voice_rooms WHERE channel_id=?",
            str(interaction.channel.id),
        )
    except Exception:
        log.warning("private voice ownership query failed; access denied", exc_info=True)
        return False
    if not row:
        return False
    try:
        owner_id = row[0]
    except (KeyError, IndexError, TypeError):
        return False
    return str(owner_id) == str(interaction.user.id)


class AdminActionView(discord.ui.View):
    def __init__(self, channel_id: int, locale: str | None = None):
        super().__init__(timeout=None)
        self.channel_id = channel_id
        _pv_relabel(self, "pv_force_delete", t("voice.admin_force_delete", locale or "tr"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # The button that opened the panel needs the same permission; the
        # delete button is protected on its own as well.
        return bool(getattr(interaction.user.guild_permissions, "manage_channels", False))
        
    @discord.ui.button(label="Force Delete Room", style=discord.ButtonStyle.danger, emoji="🗑️", custom_id="pv_force_delete")
    async def force_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _pv_loc_for_interaction(interaction)
        if not await self.interaction_check(interaction):
            return await interaction.followup.send(panel_denial_text("voice.admin_no_permission", loc, permission="manage_channels"), ephemeral=True)
        channel = interaction.guild.get_channel(self.channel_id)
        if channel:
            await channel.delete(reason=t("voice.force_delete_reason", loc, user=interaction.user))
            await interaction.followup.send(t("voice.admin_deleted_success", loc), ephemeral=True)
        else:
            await interaction.followup.send(t("voice.admin_already_deleted", loc), ephemeral=True)

class AdminVoicePanelView(discord.ui.View):
    def __init__(self, locale: str | None = None):
        super().__init__(timeout=None)
        _pv_relabel(self, "admin_voice_panel_btn", t("voice.panel_bitrate_button", locale or "tr"))

    @discord.ui.button(label="📊 Fetch Room Status", style=discord.ButtonStyle.primary, custom_id="admin_voice_panel_btn")
    async def open_panel(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _pv_loc_for_interaction(interaction)
        if not interaction.user.guild_permissions.manage_channels:
            return await interaction.response.send_message(panel_denial_text("voice.panel_no_permission", loc, permission="manage_channels"), ephemeral=True)
            
        row = await interaction.client.db.fetchone("SELECT channel_id FROM private_voice_rooms WHERE log_message_id=?", str(interaction.message.id))
        if not row:
            return await interaction.response.send_message(t("voice.panel_db_not_found", loc), ephemeral=True)
            
        _room_channel_id = _parse_snowflake(row[0])
        channel = interaction.guild.get_channel(_room_channel_id) if _room_channel_id is not None else None
        if not channel:
            return await interaction.response.send_message(t("voice.panel_room_gone", loc), ephemeral=True)
            
        embed = discord.Embed(title=t("voice.panel_title", loc, name=channel.name), color=discord.Color.blue())
        members = channel.members
        m_list = []
        for m in members:
            status = []
            if m.voice:
                if m.voice.self_video: status.append("📹")
                if m.voice.self_stream: status.append("📺")
                if m.voice.self_mute: status.append("🔇")
                if m.voice.self_deaf: status.append("🎧")
            m_list.append(f"• {m.mention} {''.join(status)}")
            
        embed.add_field(name=t("voice.panel_member_count", loc), value=f"{len(members)} / {channel.user_limit if channel.user_limit > 0 else '∞'}", inline=True)
        embed.add_field(name=t("voice.panel_bitrate", loc), value=f"{channel.bitrate//1000} kbps", inline=True)
        embed.add_field(name=t("voice.panel_users_inside", loc), value="\n".join(m_list) if m_list else t("voice.panel_empty_room", loc), inline=False)
        
        view = AdminActionView(channel.id, locale=loc)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class RenameModal(discord.ui.Modal):
    def __init__(self, locale: str = "tr"):
        super().__init__(title=t("voice.rename_modal_title", locale))
        self.name_input = discord.ui.TextInput(
            label=t("voice.rename_input_label", locale),
            style=discord.TextStyle.short,
            placeholder=t("voice.rename_placeholder", locale),
            required=True,
            max_length=100
        )
        self.add_item(self.name_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _pv_loc_for_interaction(interaction)
        if not await _pv_is_room_owner(interaction):
            return await interaction.response.send_message(t("voice.not_owner", loc), ephemeral=True)
        channel_id = interaction.channel.id
        now = time.monotonic()
        window = 600  # 10 minutes
        history = _rename_history.get(channel_id, [])
        # Drop entries older than 10 minutes
        history = [t_ for t_ in history if now - t_ < window]
        if len(history) >= 2:
            remaining = int(window - (now - history[0]))
            mins, secs = divmod(remaining, 60)
            return await interaction.response.send_message(
                t("voice.rename_cooldown", loc, mins=mins, secs=secs),
                ephemeral=True
            )
        history.append(now)
        _rename_history[channel_id] = history
        try:
            await interaction.channel.edit(name=self.name_input.value)
            await interaction.client.db.execute("INSERT INTO private_voice_settings (user_id, room_name) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET room_name=excluded.room_name", str(interaction.user.id), self.name_input.value)
            await interaction.response.send_message(t("voice.rename_success", loc, name=self.name_input.value), ephemeral=True)
            cog = interaction.client.get_cog("PrivateVoice")
            if cog: await cog.log_oda_update(interaction, t("voice.log_rename", loc, name=self.name_input.value))
        except discord.HTTPException:
            # Roll back the cooldown entry because the operation failed
            history.pop()
            _rename_history[channel_id] = history
            await interaction.response.send_message(t("voice.action_failed_retry", loc), ephemeral=True)

class LimitModal(discord.ui.Modal):
    def __init__(self, locale: str = "tr"):
        super().__init__(title=t("voice.limit_modal_title", locale))
        self.limit_input = discord.ui.TextInput(
            label=t("voice.limit_input_label", locale),
            style=discord.TextStyle.short,
            placeholder=t("voice.limit_placeholder", locale),
            required=True,
            max_length=2
        )
        self.add_item(self.limit_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        loc = await _pv_loc_for_interaction(interaction)
        if not await _pv_is_room_owner(interaction):
            return await interaction.response.send_message(t("voice.not_owner", loc), ephemeral=True)
        try:
            limit = int(self.limit_input.value)
            if limit < 0 or limit > 99:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message(t("voice.limit_invalid", loc), ephemeral=True)
            
        try:
            await interaction.response.defer(ephemeral=True)
            await interaction.channel.edit(user_limit=limit)
            await interaction.client.db.execute("INSERT INTO private_voice_settings (user_id, user_limit) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET user_limit=excluded.user_limit", str(interaction.user.id), limit)
            await interaction.followup.send(t("voice.limit_set", loc, limit=limit) if limit > 0 else t("voice.limit_removed", loc), ephemeral=True)
            cog = interaction.client.get_cog("PrivateVoice")
            if cog: await cog.log_oda_update(interaction, t("voice.log_limit_set", loc, limit=limit) if limit > 0 else t("voice.log_limit_unlimited", loc))
        except Exception as e:
            if getattr(e, 'status', None) == 429:
                await interaction.followup.send(t("voice.api_rate_limited_retry", loc), ephemeral=True)
            else:
                log.warning("LimitModal: could not set room limit: %s", e)
                await interaction.followup.send(t("voice.limit_failed", loc), ephemeral=True)

class MemberKickSelect(discord.ui.Select):
    def __init__(self, members, locale: str = "tr"):
        options = [discord.SelectOption(label=m.display_name, value=str(m.id)) for m in members][:25]
        super().__init__(placeholder=t("voice.kick_placeholder", locale), options=options, custom_id="pv_kick_select")


    async def callback(self, interaction: discord.Interaction):
        loc = await _pv_loc_for_interaction(interaction)
        if not await _pv_is_room_owner(interaction):
            return await interaction.response.send_message(t("voice.not_owner", loc), ephemeral=True)
        member_id = int(self.values[0])
        member = interaction.guild.get_member(member_id)
        if member and member in interaction.channel.members:
            await member.move_to(None)
            await interaction.response.send_message(t("voice.kick_success", loc, mention=member.mention), ephemeral=True)
        else:
            await interaction.response.send_message(t("voice.member_not_found", loc), ephemeral=True)

class MemberTransferSelect(discord.ui.Select):
    def __init__(self, members, locale: str = "tr"):
        options = [discord.SelectOption(label=m.display_name, value=str(m.id)) for m in members][:25]
        super().__init__(placeholder=t("voice.transfer_placeholder", locale), options=options, custom_id="pv_transfer_select")


    async def callback(self, interaction: discord.Interaction):
        loc = await _pv_loc_for_interaction(interaction)
        if not await _pv_is_room_owner(interaction):
            return await interaction.response.send_message(t("voice.not_owner", loc), ephemeral=True)
        member_id = int(self.values[0])
        new_owner = interaction.guild.get_member(member_id)
        old_owner = interaction.user
        # Update the owner in the DB
        await interaction.client.db.execute("UPDATE private_voice_rooms SET owner_id=? WHERE channel_id=?", str(member_id), str(interaction.channel.id))
        # Downgrade the old owner's connect permission to the regular user level
        old_overwrite = interaction.channel.overwrites_for(old_owner)
        old_overwrite.connect = None
        old_overwrite.view_channel = None
        await interaction.channel.set_permissions(old_owner, overwrite=old_overwrite if old_overwrite.is_empty() is False else None)
        # Grant the new owner entry even while the room is locked
        if new_owner:
            await interaction.channel.set_permissions(new_owner, connect=True, view_channel=True)
        await interaction.response.send_message(t("voice.transfer_success", loc, user_id=member_id), ephemeral=True)

class WhitelistSelect(discord.ui.UserSelect):
    def __init__(self, locale: str = "tr"):
        super().__init__(placeholder=t("voice.whitelist_placeholder", locale), min_values=1, max_values=10, row=3, custom_id="pv_whitelist")

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _pv_loc_for_interaction(interaction)
        try:
            # Batch all permission updates into a single edit (bulk - rate limit protection)
            overwrites = dict(interaction.channel.overwrites)
            for user in self.values:
                ow = overwrites.get(user, discord.PermissionOverwrite())
                ow.connect = True
                ow.view_channel = True
                overwrites[user] = ow
            await interaction.channel.edit(overwrites=overwrites)
        except Exception:
            log.exception("WhitelistSelect: channel permissions could not be updated")
            await interaction.followup.send(t("voice.whitelist_failed", loc), ephemeral=True)
            return
        await interaction.followup.send(plural("voice.whitelist_success", len(self.values), loc), ephemeral=True)

class BanlistSelect(discord.ui.UserSelect):
    def __init__(self, locale: str = "tr"):
        super().__init__(placeholder=t("voice.banlist_placeholder", locale), min_values=1, max_values=10, row=4, custom_id="pv_banlist")

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _pv_loc_for_interaction(interaction)
        try:
            # Batch all permission updates into a single edit (bulk - rate limit protection)
            overwrites = dict(interaction.channel.overwrites)
            to_kick = []
            for user in self.values:
                ow = overwrites.get(user, discord.PermissionOverwrite())
                ow.connect = False
                ow.view_channel = False
                overwrites[user] = ow
                if isinstance(user, discord.Member) and user in interaction.channel.members:
                    to_kick.append(user)
            await interaction.channel.edit(overwrites=overwrites)
        except Exception:
            log.exception("BanlistSelect: channel permissions could not be updated")
            await interaction.followup.send(t("voice.banlist_failed", loc), ephemeral=True)
            return
        # Kick the banned users out
        for member in to_kick:
            try:
                await member.move_to(None)
            except Exception:
                pass
        await interaction.followup.send(plural("voice.banlist_success", len(self.values), loc), ephemeral=True)


class PrivateVoiceView(discord.ui.View):
    def __init__(self, locale: str | None = None):
        super().__init__(timeout=None)
        self.add_item(WhitelistSelect(locale=locale or "tr"))
        self.add_item(BanlistSelect(locale=locale or "tr"))
        _pv_loc = locale or "tr"
        _pv_relabel(self, "pv_lock", t("voice.lock_button", _pv_loc))
        _pv_relabel(self, "pv_hide", t("voice.hide_button", _pv_loc))
        _pv_relabel(self, "pv_rename", t("voice.rename_button", _pv_loc))
        _pv_relabel(self, "pv_limit", t("voice.limit_button", _pv_loc))
        _pv_relabel(self, "pv_bitrate", t("voice.bitrate_button_label", _pv_loc, kbps=64))
        _pv_relabel(self, "pv_kick", t("voice.kick_button", _pv_loc))
        _pv_relabel(self, "pv_transfer", t("voice.transfer_button", _pv_loc))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        loc = await _pv_loc_for_interaction(interaction)
        row = await interaction.client.db.fetchone("SELECT owner_id FROM private_voice_rooms WHERE channel_id=?", str(interaction.channel.id))
        if row and str(row[0]) == str(interaction.user.id):
            return True
        await interaction.response.send_message(t("voice.not_owner", loc), ephemeral=True)
        return False

    @discord.ui.button(label="Lock Room", style=discord.ButtonStyle.danger, emoji="🔒", row=0, custom_id="pv_lock")
    async def lock_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        loc = await _pv_loc_for_interaction(interaction)
        if _pv_action_on_cooldown(interaction.channel.id, interaction.user.id):
            return await interaction.followup.send(t("voice.cooldown_fast", loc), ephemeral=True)
        role = interaction.guild.default_role
        perms = interaction.channel.overwrites_for(role)
        try:
            if perms.connect == False:
                perms.connect = None
                button.style = discord.ButtonStyle.danger
                button.label = t("voice.lock_button", loc)
                await interaction.channel.set_permissions(role, overwrite=perms)
                await interaction.edit_original_response(view=self)
                await interaction.followup.send(t("voice.room_unlocked", loc), ephemeral=True)
            else:
                perms.connect = False
                button.style = discord.ButtonStyle.success
                button.label = t("voice.unlock_button", loc)
                await interaction.channel.set_permissions(role, overwrite=perms)
                await interaction.edit_original_response(view=self)
                await interaction.followup.send(t("voice.room_locked", loc), ephemeral=True)
            await interaction.client.db.execute("INSERT INTO private_voice_settings (user_id, is_locked) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET is_locked=excluded.is_locked", str(interaction.user.id), 1 if perms.connect == False else 0)
            cog = interaction.client.get_cog("PrivateVoice")
            if cog: await cog.log_oda_update(interaction, t("voice.log_room_locked", loc) if perms.connect == False else t("voice.log_room_unlocked", loc))
        except Exception as e:
            log.exception("Room lock could not be changed (channel %s)", getattr(interaction.channel, "id", None))
            if getattr(e, 'status', None) == 429:
                err_msg = t("voice.api_rate_limited_long", loc)
            else:
                err_msg = t("voice.generic_error", loc)
            if not interaction.response.is_done():
                await interaction.response.send_message(err_msg, ephemeral=True)
            else:
                await interaction.followup.send(err_msg, ephemeral=True)

    @discord.ui.button(label="Hide Room", style=discord.ButtonStyle.secondary, emoji="👻", row=0, custom_id="pv_hide")
    async def hide_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        loc = await _pv_loc_for_interaction(interaction)
        if _pv_action_on_cooldown(interaction.channel.id, interaction.user.id):
            return await interaction.followup.send(t("voice.cooldown_fast", loc), ephemeral=True)
        role = interaction.guild.default_role
        perms = interaction.channel.overwrites_for(role)
        try:
            if perms.view_channel == False:
                perms.view_channel = None
                button.style = discord.ButtonStyle.secondary
                button.label = t("voice.hide_button", loc)
                await interaction.channel.set_permissions(role, overwrite=perms)
                await interaction.edit_original_response(view=self)
                await interaction.followup.send(t("voice.room_visible", loc), ephemeral=True)
            else:
                perms.view_channel = False
                button.style = discord.ButtonStyle.success
                button.label = t("voice.show_button", loc)
                await interaction.channel.set_permissions(role, overwrite=perms)
                await interaction.edit_original_response(view=self)
                await interaction.followup.send(t("voice.room_hidden", loc), ephemeral=True)
            await interaction.client.db.execute("INSERT INTO private_voice_settings (user_id, is_hidden) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET is_hidden=excluded.is_hidden", str(interaction.user.id), 1 if perms.view_channel == False else 0)
            cog = interaction.client.get_cog("PrivateVoice")
            if cog: await cog.log_oda_update(interaction, t("voice.log_room_hidden", loc) if perms.view_channel == False else t("voice.log_room_shown", loc))
        except Exception as e:
            log.exception("Room visibility could not be changed (channel %s)", getattr(interaction.channel, "id", None))
            if getattr(e, 'status', None) == 429:
                err_msg = t("voice.api_rate_limited_long", loc)
            else:
                err_msg = t("voice.generic_error", loc)
            if not interaction.response.is_done():
                await interaction.response.send_message(err_msg, ephemeral=True)
            else:
                await interaction.followup.send(err_msg, ephemeral=True)

    @discord.ui.button(label="Change Name", style=discord.ButtonStyle.primary, emoji="✏️", row=1, custom_id="pv_rename")
    async def rename_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _pv_loc_for_interaction(interaction)
        await interaction.response.send_modal(RenameModal(locale=loc))

    @discord.ui.button(label="User Limit", style=discord.ButtonStyle.secondary, emoji="👥", row=1, custom_id="pv_limit")
    async def limit_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _pv_loc_for_interaction(interaction)
        await interaction.response.send_modal(LimitModal(locale=loc))

    @discord.ui.button(label="Ses Kalitesi (64kbps)", style=discord.ButtonStyle.secondary, emoji="📊", row=1, custom_id="pv_bitrate")
    async def bitrate_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        loc = await _pv_loc_for_interaction(interaction)
        if _pv_action_on_cooldown(interaction.channel.id, interaction.user.id):
            return await interaction.followup.send(t("voice.cooldown_fast", loc), ephemeral=True)
        current_bitrate = interaction.channel.bitrate
        max_bitrate = interaction.guild.bitrate_limit
        next_bitrate = current_bitrate + 32000
        if next_bitrate > max_bitrate:
            next_bitrate = 64000
            
        await interaction.channel.edit(bitrate=next_bitrate)
        button.label = t("voice.bitrate_button_label", loc, kbps=next_bitrate//1000)
        await interaction.edit_original_response(view=self)
        await interaction.followup.send(t("voice.bitrate_set", loc, kbps=next_bitrate//1000), ephemeral=True)
        await interaction.client.db.execute("INSERT INTO private_voice_settings (user_id, bitrate) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET bitrate=excluded.bitrate", str(interaction.user.id), next_bitrate)
        cog = interaction.client.get_cog("PrivateVoice")
        if cog: await cog.log_oda_update(interaction, t("voice.log_bitrate_changed", loc, kbps=next_bitrate//1000))

    @discord.ui.button(label="Kick Member", style=discord.ButtonStyle.danger, emoji="👢", row=2, custom_id="pv_kick")
    async def kick_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _pv_loc_for_interaction(interaction)
        members = [m for m in interaction.channel.members if m.id != interaction.user.id]
        if not members:
            return await interaction.response.send_message(t("voice.kick_no_members", loc), ephemeral=True)
            
        view = discord.ui.View()
        view.add_item(MemberKickSelect(members, locale=loc))
        await interaction.response.send_message(t("voice.kick_prompt", loc), view=view, ephemeral=True)

    @discord.ui.button(label="Transfer Room", style=discord.ButtonStyle.primary, emoji="👑", row=2, custom_id="pv_transfer")
    async def transfer_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _pv_loc_for_interaction(interaction)
        members = [m for m in interaction.channel.members if m.id != interaction.user.id]
        if not members:
            return await interaction.response.send_message(t("voice.transfer_no_members", loc), ephemeral=True)
            
        view = discord.ui.View()
        view.add_item(MemberTransferSelect(members, locale=loc))
        await interaction.response.send_message(t("voice.transfer_prompt", loc), view=view, ephemeral=True)


class PrivateVoice(commands.Cog):
    category = "Özel Ses Odaları"
    category_emoji = "🎙️"
    
    def __init__(self, bot):
        self.category = "Özel Ses Odaları"
        self.category_emoji = "🎙️"
        self.bot = bot
        self.cleanup_empty_rooms.start()
        self.creation_locks = set()


    async def cog_load(self):
        pass

    def cog_unload(self):
        self.cleanup_empty_rooms.cancel()

    async def get_log_settings(self, guild: discord.Guild) -> tuple[discord.TextChannel | None, dict | None]:
        row = await self.bot.db.fetchone("SELECT oda_channel, oda_create_on, oda_delete_on, oda_update_on FROM log_settings WHERE guild_id=?", str(guild.id))
        settings = dict(row) if row else None
        if not settings or not settings.get("oda_channel"): return None, None
        try: 
            channel = guild.get_channel(int(settings["oda_channel"])) or await guild.fetch_channel(int(settings["oda_channel"]))
            return channel, settings
        except (discord.NotFound, discord.Forbidden, discord.HTTPException): return None, None

    async def log_oda_update(self, interaction: discord.Interaction, action: str):
        loc = await _pv_loc_for_interaction(interaction)
        log_channel, settings = await self.get_log_settings(interaction.guild)
        db_details = {
            "username": interaction.user.name,
            "avatar_url": interaction.user.display_avatar.url if interaction.user.display_avatar else None,
            "text": t("voice.log_room_updated", loc, channel=interaction.channel.name, action=action)
        }
        await self.bot.db.log_db_event(interaction.guild.id, "oda_update", "oda_update_on", str(interaction.user.id), db_details, channel_id=str(interaction.channel.id))
        
        if log_channel and settings and settings.get("oda_update_on"):
            row = await self.bot.db.fetchone("SELECT log_message_id FROM private_voice_rooms WHERE channel_id=?", str(interaction.channel.id))
            if not row or not row[0]: return
            
            try:
                _log_msg_id = _parse_snowflake(row[0])
                if _log_msg_id is None: return
                msg = await log_channel.fetch_message(_log_msg_id)
                embed = msg.embeds[0] if msg.embeds else None
                if not embed or len(embed.fields) < 2: return
                
                # The settings-history field is first (index 0)
                history_field = embed.fields[0]
                lines = history_field.value.split("\n")
                t_str = f"<t:{int(discord.utils.utcnow().timestamp())}:t>"
                lines.append(f"`[{t_str}]` ⚙️ {action}")
                
                # Keep only the last 10 entries so the embed limit is not exceeded
                if len(lines) > 10:
                    lines = lines[-10:]
                
                embed.set_field_at(0, name=t("voice.history_field_name", loc), value="\n".join(lines), inline=False)
                await msg.edit(embed=embed)
            except discord.NotFound:
                pass
            except Exception as e:
                log.error(f"Master embed could not be updated (oda_update): {e}")

    @tasks.loop(minutes=5)
    async def cleanup_empty_rooms(self):
        if not hasattr(self.bot, 'db'): return
        try:
            # 1. Check rooms tracked in the DB
            rooms = await self.bot.db.fetchall("SELECT channel_id FROM private_voice_rooms")
            for row in rooms:
                try:
                    channel_id = _parse_snowflake(row[0])
                    if channel_id is None:
                        # Dead state: a non-snowflake id can never resolve to
                        # a Discord channel. Purge the row so one poison row
                        # (live: 'channel123') cannot abort every future
                        # sweep and repeat the error forever.
                        log.warning("private_voice cleanup: purging malformed room row channel_id=%r", row[0])
                        await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(row[0]))
                        continue
                    channel = self.bot.get_channel(channel_id)
                    if channel:
                        if len(channel.members) == 0:
                            try:
                                loc = await _pv_loc(self.bot.db, guild_id=channel.guild.id)
                                await channel.delete(reason=t("voice.cleanup_delete_reason", loc))
                                await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(channel_id))
                            except discord.Forbidden:
                                log_channel, _ = await self.get_log_settings(channel.guild)
                                if log_channel:
                                    try:
                                        loc = await _pv_loc(self.bot.db, guild_id=channel.guild.id)
                                        await log_channel.send(t("voice.cleanup_critical_perm", loc, channel=channel.name, id=channel.id))
                                    except (discord.NotFound, discord.Forbidden, discord.HTTPException): pass
                            except Exception:
                                pass
                    else:
                        await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(channel_id))
                except Exception as e:
                    log.warning(f"private_voice cleanup: room row {row[0]!r} skipped after error: {e}")
            
            # 2. Clean up orphan rooms (in the category but not in the DB)
            hubs = await self.bot.db.fetchall("SELECT category_id, hub_id, guild_id FROM private_voice_hubs")
            for row in hubs:
                try:
                    category_id = _parse_snowflake(row[0])
                    hub_id = _parse_snowflake(row[1])
                    if category_id is None or hub_id is None:
                        # Dead state (same poison-row class as the rooms
                        # table): a hub row whose ids are not snowflakes can
                        # never match a Discord channel. Purge it by guild
                        # so the orphan sweep proceeds for the valid hubs.
                        log.warning("private_voice cleanup: purging malformed hub row category_id=%r hub_id=%r guild_id=%r", row[0], row[1], row[2] if len(row) > 2 else None)
                        if len(row) > 2 and row[2] is not None:
                            await self.bot.db.execute("DELETE FROM private_voice_hubs WHERE guild_id=?", str(row[2]))
                        continue
                    category = self.bot.get_channel(category_id)
                    if category:
                        for channel in category.voice_channels:
                            if channel.id != hub_id:
                                if len(channel.members) == 0:
                                    try:
                                        loc = await _pv_loc(self.bot.db, guild_id=channel.guild.id)
                                        await channel.delete(reason=t("voice.cleanup_delete_reason_orphan", loc))
                                        await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(channel.id))
                                    except discord.Forbidden:
                                        log_channel, _ = await self.get_log_settings(channel.guild)
                                        if log_channel:
                                            try:
                                                loc = await _pv_loc(self.bot.db, guild_id=channel.guild.id)
                                                await log_channel.send(t("voice.cleanup_critical_orphan", loc, channel=channel.name, id=channel.id))
                                            except (discord.NotFound, discord.Forbidden, discord.HTTPException): pass
                                    except Exception as e:
                                        log.warning(f"Room could not be deleted: {e}")
                except Exception as e:
                    log.warning(f"private_voice cleanup: hub row skipped after error: {e}")
        except Exception as e:
            log.error(f"Error during empty-room cleanup: {e}")

    @cleanup_empty_rooms.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    async def _open_room_setup_panel(self, bot, send_coro, locale: str = "tr") -> None:
        """Open the VoiceSetupView panel (shared by the prefix and slash entry points)."""
        from Commands.administration.setup import VoiceSetupView, with_save_hint
        embed = standard_embed(
            t("voice.setup_title", locale),
            t("voice.setup_desc", locale),
            _PRIVATE_VOICE_COLOR,
            thumbnail_url=bot_thumbnail(bot),
            footer=t("voice.setup_footer", locale),
            fields=[
                (t("voice.setup_quick_field_name", locale), t("voice.setup_quick_field_value", locale), False),
                (t("voice.setup_existing_field_name", locale), t("voice.setup_existing_field_value", locale), False),
            ],
        )
        await send_coro(embed=with_save_hint(embed, locale), view=VoiceSetupView(bot, loc=locale))

    @commands.command(name="room-setup", aliases=["oda", "oda-kurulum"], description="Sets up the private voice room system.")
    @commands.guild_only()
    @kumiho_check(default_access="owner")
    async def oda_kurulum(self, ctx: commands.Context) -> None:
        """Set up the private voice room system.

Quick setup creates the category and hub channel; an existing voice channel can be configured too.

**Usage:** `{prefix}room-setup` • `/oda-kurulum`"""
        await ctx.defer(ephemeral=True)
        loc = await _pv_loc(ctx.bot.db if hasattr(ctx.bot, "db") else None, user_id=ctx.author.id, guild_id=getattr(ctx.guild, "id", None))
        await self._open_room_setup_panel(ctx.bot, lambda **kw: _send(ctx, **kw), locale=loc)

    @app_commands.command(name="oda-kurulum", description=app_commands.locale_str("cmd.oda-kurulum.help"))
    @app_commands.guild_only()
    @kumiho_app_check(default_access="owner")
    async def oda_kurulum_slash(self, interaction: discord.Interaction) -> None:
        """Set up the private voice room system.

Quick setup creates the category and hub channel; an existing voice channel can be configured too.

**Usage:** `{prefix}room-setup` • `/oda-kurulum`"""
        await interaction.response.defer(ephemeral=True)
        loc = await _pv_loc_for_interaction(interaction)
        await self._open_room_setup_panel(
            interaction.client,
            lambda **kw: interaction.followup.send(ephemeral=True, **kw),
            locale=loc,
        )

    async def update_live_data(self, channel_id: int):
        channel = self.bot.get_channel(channel_id)
        if not channel: return
        
        members_data = []
        for m in channel.members:
            if not m.voice: continue
            members_data.append({
                "id": str(m.id),
                "name": m.display_name,
                "avatar": m.display_avatar.url if m.display_avatar else None,
                "video": m.voice.self_video,
                "stream": m.voice.self_stream,
                "mute": m.voice.self_mute,
                "deaf": m.voice.self_deaf
            })
        
        live_info = {
            "user_limit": channel.user_limit,
            "bitrate": channel.bitrate,
            "members": members_data
        }
        
        import json
        await self.bot.db.execute("UPDATE private_voice_rooms SET live_data=? WHERE channel_id=?", json.dumps(live_info), str(channel_id))

    async def append_master_embed_timeline(self, channel_id: int, action_type: str, text: str):
        row = await self.bot.db.fetchone("SELECT log_message_id FROM private_voice_rooms WHERE channel_id=?", str(channel_id))
        if not row or not row[0]: return
        
        channel = self.bot.get_channel(channel_id)
        if not channel: return
        
        log_channel, settings = await self.get_log_settings(channel.guild)
        if not log_channel: return
        
        try:
            _log_msg_id = _parse_snowflake(row[0])
            if _log_msg_id is None: return
            msg = await log_channel.fetch_message(_log_msg_id)
            embed = msg.embeds[0] if msg.embeds else None
            if not embed or len(embed.fields) < 2: return
            
            field_idx = 0 if action_type == "settings" else 1
            field_name = embed.fields[field_idx].name
            lines = embed.fields[field_idx].value.split("\n")
            
            t_str = f"<t:{int(discord.utils.utcnow().timestamp())}:t>"
            lines.append(f"`[{t_str}]` {text}")
            
            if len(lines) > 10:
                lines = lines[-10:]
                
            embed.set_field_at(field_idx, name=field_name, value="\n".join(lines), inline=False)
            
            loc = await _pv_loc(getattr(self.bot, "db", None), guild_id=channel.guild.id)
            view = AdminVoicePanelView(locale=loc)
            if action_type == "delete":
                embed.color = discord.Color.red()
                view = None
                
            await msg.edit(embed=embed, view=view)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException, IndexError):
            pass

    async def log_participant_event(self, guild_id: int, user: discord.Member, channel_id: int, action_text: str):
        db_details = {
            "username": user.name,
            "avatar_url": user.display_avatar.url if user.display_avatar else None,
            "text": action_text
        }
        # Referencing the oda_update_on setting
        await self.bot.db.log_db_event(guild_id, "oda_participant", "oda_update_on", str(user.id), db_details, channel_id=str(channel_id))

    async def _transfer_ownership_on_owner_leave(self, departing, channel, remaining_members, loc) -> bool:
        """Transfer room ownership to the longest-present remaining member.

        Called when the room owner leaves and members remain. The panel
        check and ``_pv_is_room_owner`` trust the DB row, so reassigning
        ``owner_id`` lets the new owner operate the panel immediately.
        Candidates keep channel order (join order in discord.py); bots are
        skipped because they cannot operate the panel. Permission
        overwrites mirror the manual transfer: the departed owner is
        downgraded to a regular member and the new owner can always enter.
        """
        candidates = [m for m in remaining_members if not getattr(m, "bot", False)]
        if not candidates:
            return False
        new_owner = candidates[0]
        try:
            await self.bot.db.execute(
                "UPDATE private_voice_rooms SET owner_id=? WHERE channel_id=? AND owner_id=?",
                str(new_owner.id), str(channel.id), str(departing.id),
            )
        except Exception:
            log.warning(  # English log text
                "private_voice: ownership transfer for channel %s failed; "
                "room stays with the departed owner",
                getattr(channel, "id", None), exc_info=True,
            )
            return False
        try:
            old_overwrite = channel.overwrites_for(departing)
            old_overwrite.connect = None
            old_overwrite.view_channel = None
            is_empty = getattr(old_overwrite, "is_empty", lambda: False)
            await channel.set_permissions(
                departing, overwrite=None if is_empty() else old_overwrite
            )
        except Exception:
            log.warning(  # English log text
                "private_voice: could not downgrade departed owner overwrite "
                "in channel %s", getattr(channel, "id", None), exc_info=True,
            )
        try:
            await channel.set_permissions(new_owner, connect=True, view_channel=True)
        except Exception:
            log.warning(  # English log text
                "private_voice: could not grant new owner permissions in "
                "channel %s", getattr(channel, "id", None), exc_info=True,
            )
        await self.append_master_embed_timeline(
            channel.id, "participants",
            t("voice.tl_owner_transferred_timeline", loc, mention=new_owner.mention),
        )
        await self.log_participant_event(
            channel.guild.id, new_owner, channel.id,
            t("voice.tl_owner_transferred_action", loc),
        )
        try:
            await channel.send(t("voice.owner_transferred_notice", loc, mention=new_owner.mention))
        except Exception:
            log.warning(  # English log text
                "private_voice: ownership-transfer notice could not be sent "
                "in channel %s", getattr(channel, "id", None), exc_info=True,
            )
        return True

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        loc = await _pv_loc(
            getattr(self.bot, "db", None),
            user_id=getattr(member, "id", None),
            guild_id=getattr(getattr(member, "guild", None), "id", None),
        )
        # Same-room state changes (camera/stream toggling etc.)
        if before.channel and after.channel and before.channel.id == after.channel.id:
            row = await self.bot.db.fetchone("SELECT channel_id FROM private_voice_rooms WHERE channel_id=?", str(after.channel.id))
            if row:
                if before.self_video != after.self_video:
                    action = t("voice.tl_camera_on", loc) if after.self_video else t("voice.tl_camera_off", loc)
                    await self.append_master_embed_timeline(after.channel.id, "participants", f"{member.mention} {action}")
                    await self.log_participant_event(member.guild.id, member, after.channel.id, action)
                if before.self_stream != after.self_stream:
                    action = t("voice.tl_stream_on", loc) if after.self_stream else t("voice.tl_stream_off", loc)
                    await self.append_master_embed_timeline(after.channel.id, "participants", f"{member.mention} {action}")
                    await self.log_participant_event(member.guild.id, member, after.channel.id, action)
            return

        # 1. Leaving a room (empty-room deletion check)
        if before.channel:
            row = await self.bot.db.fetchone("SELECT owner_id FROM private_voice_rooms WHERE channel_id=?", str(before.channel.id))
            if row:
                members_in_channel = [m for m in before.channel.members if m.id != member.id]
                
                # Leave log
                if after.channel is None or after.channel.id != before.channel.id:
                    action = t("voice.tl_left_action", loc)
                    await self.append_master_embed_timeline(before.channel.id, "participants", t("voice.tl_left_timeline", loc, mention=member.mention))
                    await self.log_participant_event(member.guild.id, member, before.channel.id, action)
                
                if len(members_in_channel) == 0:
                    try:
                        channel_name = before.channel.name
                        channel_id_str = str(before.channel.id)
                        
                        await self.append_master_embed_timeline(before.channel.id, "delete", t("voice.tl_room_closed", loc))
                        
                        await before.channel.delete(reason=t("voice.room_delete_reason", loc))
                        await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", channel_id_str)
                        
                        # Classic log event (for the dashboard)
                        db_details = {
                            "username": member.name,
                            "avatar_url": member.display_avatar.url if member.display_avatar else None,
                            "text": t("voice.log_room_deleted", loc, channel=channel_name)
                        }
                        await self.bot.db.log_db_event(member.guild.id, "oda_delete", "oda_delete_on", str(member.id), db_details, channel_id=channel_id_str)
                    except discord.NotFound:
                        await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(before.channel.id))
                    except discord.HTTPException as e:
                        log.warning(f"Room could not be deleted (Discord error): {e}")
                else:
                    # Owner left while members remain: hand ownership to the
                    # longest-present remaining member so the room is never
                    # left with a departed owner and a dead panel (N12).
                    try:
                        current_owner_id = row["owner_id"] if isinstance(row, dict) else row[0]
                    except (KeyError, IndexError, TypeError):
                        current_owner_id = None
                    if current_owner_id is not None and str(current_owner_id) == str(member.id):
                        await self._transfer_ownership_on_owner_leave(
                            member, before.channel, members_in_channel, loc
                        )

        # 2. Joining a room (timeline entry and room creation)
        if after.channel:
            # Log joins to an existing room
            if before.channel is None or before.channel.id != after.channel.id:
                row = await self.bot.db.fetchone("SELECT owner_id FROM private_voice_rooms WHERE channel_id=?", str(after.channel.id))
                if row and str(row[0]) != str(member.id): # Avoid writing 'entered the room' twice for the creator
                    action = t("voice.tl_joined_action", loc)
                    await self.append_master_embed_timeline(after.channel.id, "participants", t("voice.tl_joined_timeline", loc, mention=member.mention))
                    await self.log_participant_event(member.guild.id, member, after.channel.id, action)
            
            hub_row = await self.bot.db.fetchone("SELECT category_id, hub_id FROM private_voice_hubs WHERE guild_id=?", str(member.guild.id))
            log.info(f"[PrivateVoice Debug] Join channel {after.channel.id} in guild {member.guild.id}. Hub row from DB: {hub_row}")
            if hub_row:
                category_id = hub_row.get("category_id") if isinstance(hub_row, dict) else hub_row[0]
                hub_id = hub_row.get("hub_id") if isinstance(hub_row, dict) else hub_row[1]
                log.info(f"[PrivateVoice Debug] category_id={category_id}, hub_id={hub_id}, after.channel.id={after.channel.id}. Match? {str(after.channel.id) == str(hub_id)}")
                if str(after.channel.id) == str(hub_id):
                    # Creation lock (spam protection)
                    log.info(f"[PrivateVoice Debug] Match found! Checking lock for member {member.id}. Lock set: {self.creation_locks}")
                    if member.id in self.creation_locks:
                        return
                    self.creation_locks.add(member.id)
                    
                    try:
                        # Check whether the user already has a room
                        old_room_row = await self.bot.db.fetchone("SELECT channel_id FROM private_voice_rooms WHERE owner_id=?", str(member.id))
                        if old_room_row:
                            _old_room_raw = old_room_row.get("channel_id") if isinstance(old_room_row, dict) else old_room_row[0]
                            old_room_id = _parse_snowflake(_old_room_raw)
                            if old_room_id is None:
                                # Poison row: purge it and fall through to
                                # normal room creation instead of crashing
                                # the join handler on int('channel123').
                                log.warning("private_voice: purging malformed old-room row channel_id=%r", _old_room_raw)
                                await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(_old_room_raw))
                                old_room = None
                            else:
                                old_room = member.guild.get_channel(old_room_id)
                            if old_room:
                                try:
                                    await member.move_to(old_room)
                                except Exception:
                                    pass
                                return  # Move the user to their old room and cancel creating a new one!
                            else:
                                # Room was deleted from Discord but stayed in the DB; clean it up
                                await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(old_room_id))
                                
                        # Fetch the user's saved settings
                        settings = await self.bot.db.fetchone("SELECT * FROM private_voice_settings WHERE user_id=?", str(member.id))
                        
                        room_name = t("voice.default_room_name", loc, name=member.display_name)
                        user_limit = 0
                        bitrate = 64000
                        is_locked = False
                        is_hidden = False
                        
                        if settings:
                            room_name = (settings.get("room_name") if isinstance(settings, dict) else settings[1]) or room_name
                            user_limit = (settings.get("user_limit") if isinstance(settings, dict) else settings[2]) or 0
                            bitrate = (settings.get("bitrate") if isinstance(settings, dict) else settings[3]) or 64000
                            is_locked = bool(settings.get("is_locked") if isinstance(settings, dict) else settings[4])
                            is_hidden = bool(settings.get("is_hidden") if isinstance(settings, dict) else settings[5])
                            
                        try:
                            _category_id = _parse_snowflake(category_id)
                            category = member.guild.get_channel(_category_id) if _category_id is not None else None
                            
                            # Take the category overwrites as the base so bot/role permissions are preserved
                            overwrites = dict(category.overwrites) if category else {}
                            
                            # Guarantee the permissions the bot needs (critical: not being blind to view_channel)
                            bot_ow = overwrites.get(member.guild.me, discord.PermissionOverwrite())
                            bot_ow.update(view_channel=True, connect=True)
                            overwrites[member.guild.me] = bot_ow

                            # Permissions for the room owner (member)
                            member_ow = overwrites.get(member, discord.PermissionOverwrite())
                            member_ow.update(view_channel=True, connect=True)
                            overwrites[member] = member_ow

                            # Apply @everyone restrictions if lock/hidden settings exist
                            if is_locked or is_hidden:
                                ev_ow = overwrites.get(member.guild.default_role, discord.PermissionOverwrite())
                                if is_locked: ev_ow.connect = False
                                if is_hidden: ev_ow.view_channel = False
                                overwrites[member.guild.default_role] = ev_ow

                            new_channel = await member.guild.create_voice_channel(
                                name=room_name,
                                category=category,
                                user_limit=user_limit,
                                bitrate=min(bitrate, member.guild.bitrate_limit),
                                overwrites=overwrites,
                                reason=t("voice.room_create_reason", loc)
                            )
                            
                            await self.bot.db.execute("INSERT INTO private_voice_rooms (channel_id, owner_id) VALUES (?, ?)", str(new_channel.id), str(member.id))
                            
                            # Log event & master embed
                            log_channel, log_set = await self.get_log_settings(member.guild)
                            if log_channel and log_set and log_set.get("oda_create_on"):
                                embed = discord.Embed(
                                    title=t("voice.master_title", loc, name=room_name),
                                    color=discord.Color.green(),
                                    timestamp=discord.utils.utcnow()
                                )
                                embed.set_author(name=member.display_name, icon_url=member.display_avatar.url if member.display_avatar else None)
                                
                                # Timelines
                                t_str = f"<t:{int(discord.utils.utcnow().timestamp())}:t>"
                                embed.add_field(name=t("voice.history_field_name", loc), value=f"`[{t_str}]` {t('voice.master_created', loc)}", inline=False)
                                embed.add_field(name=t("voice.participants_field_name", loc), value=f"`[{t_str}]` {t('voice.master_joined', loc)}", inline=False)
                                embed.set_footer(text=t("voice.room_id_footer", loc, id=new_channel.id))
                                
                                try: 
                                    msg = await log_channel.send(embed=embed, view=AdminVoicePanelView(locale=loc))
                                    await self.bot.db.execute("UPDATE private_voice_rooms SET log_message_id=? WHERE channel_id=?", str(msg.id), str(new_channel.id))
                                except Exception as e: 
                                    log.error(f"Master embed could not be sent: {e}")
                            
                            try:
                                await member.move_to(new_channel)
                            except discord.Forbidden:
                                log.warning(f"User could not be moved to the new room (missing 'Move Members' permission): Guild ID {member.guild.id}")
                                if log_channel:
                                    try:
                                        await log_channel.send(t("voice.warn_move_members", loc, mention=member.mention))
                                    except Exception:
                                        pass
                            except Exception as e:
                                log.warning(f"User could not be moved to the new room (isolated/disconnected): {e}")
                                # Clean up the ghost room right away!
                                await new_channel.delete(reason=t("voice.ghost_delete_reason", loc))
                                await self.bot.db.execute("DELETE FROM private_voice_rooms WHERE channel_id=?", str(new_channel.id))
                                return
                        
                            # Send the control panel
                            view = PrivateVoiceView(locale=loc)
                            
                            # Update the audio-quality / lock / hide buttons for the restored state
                            for child in view.children:
                                if isinstance(child, discord.ui.Button) and child.custom_id == "pv_bitrate":
                                    child.label = t("voice.bitrate_button_label", loc, kbps=new_channel.bitrate//1000)
                                elif isinstance(child, discord.ui.Button) and child.custom_id == "pv_lock" and is_locked:
                                    child.style = discord.ButtonStyle.success
                                    child.label = t("voice.unlock_button", loc)
                                elif isinstance(child, discord.ui.Button) and child.custom_id == "pv_hide" and is_hidden:
                                    child.style = discord.ButtonStyle.success
                                    child.label = t("voice.show_button", loc)

                            embed = discord.Embed(
                                title=t("voice.control_panel_title", loc),
                                description=t("voice.control_panel_desc", loc, mention=member.mention),
                                color=discord.Color.dark_theme()
                            )
                            
                            # Brief delay so the API text-channel infrastructure is ready
                            await asyncio.sleep(0.5)
                            try:
                                await new_channel.send(embed=embed, view=view)
                            except Exception as e:
                                log.error(f"Control panel could not be sent: {e}")
                            # Legacy settings blocks were moved into create_voice_channel.
                        except discord.HTTPException as e:
                            if e.status == 400 and e.code == 50024: # Cannot create channel, max limit
                                log.warning(f"Room category limit reached for guild: {member.guild.id}")
                                try:
                                    await member.send(t("voice.dm_category_full", loc))
                                except discord.Forbidden:
                                    pass
                                try:
                                    await member.move_to(None) # Leave the hub
                                except Exception:
                                    pass
                            elif getattr(e, "status", None) == 403 or isinstance(e, discord.Forbidden):
                                log.warning(f"No permission to create a channel in guild: {member.guild.id}")
                                try:
                                    await member.send(t("voice.dm_no_permission", loc))
                                except discord.Forbidden:
                                    pass
                                try:
                                    await member.move_to(None)
                                except Exception:
                                    pass
                                log_channel, settings = await self.get_log_settings(member.guild)
                                if log_channel and settings and settings.get("oda_create_on"):
                                    try:
                                        await log_channel.send(t("voice.create_perm_critical", loc, mention=member.mention))
                                    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                                        pass
                            else:
                                log.error(f"HTTP error while creating room: {e}")
                        except Exception as e:
                            log.error(f"Error while creating room: {e}")
                    
                    finally:
                        self.creation_locks.discard(member.id)

async def setup(bot):
    await bot.add_cog(PrivateVoice(bot))

