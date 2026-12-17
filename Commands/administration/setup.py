from __future__ import annotations
import discord
from discord import app_commands
from discord.ext import commands
import json
import logging
import asyncio
from core.checks import canonical_permission_key, evaluate_kumiho_permissions, kumiho_check
from core import i18n_store
from core.database import log_row_insert_sql
from core.embed import panel_denial_text
from core.i18n import SUPPORTED_LOCALES, normalize_locale, t
from core.onboarding import PANEL_URL

log = logging.getLogger(__name__)


def _initial_loc(loc) -> str:
    """Locale for a view/modal built in __init__ (no await possible there).

    Callers that have a live interaction resolve the real locale first and
    pass it in. Direct constructions without a resolved locale (other cogs
    not yet migrated, legacy callers) keep the pre-i18n Turkish default
    instead of flipping to English; supported-locale normalization still
    applies to whatever is passed.
    """
    return normalize_locale(loc) if loc else "tr"


async def _resolve_loc(bot, interaction) -> str:
    """Resolve the acting user's locale once (store chain, EN fallback).

    Works for both interactions and command contexts (user/author, guild,
    locale attributes are read defensively; DB failures fall through).

    Legacy shim: when the DB cannot answer locale queries at all (no
    ``get_user_locale`` — pre-i18n DBs / test fakes) and the interaction
    carries no usable locale, keep the pre-i18n Turkish behavior instead
    of silently flipping panels to English. A real DB always takes the
    store chain above; its own fallback is en.
    """
    db = getattr(bot, "db", None) if bot is not None else None
    user_id = getattr(getattr(interaction, "user", None), "id", None)
    if user_id is None:
        user_id = getattr(getattr(interaction, "author", None), "id", None)
    guild_id = getattr(getattr(interaction, "guild", None), "id", None)
    if db is not None and hasattr(db, "get_user_locale"):
        try:
            return await i18n_store.resolve_locale(
                db, user_id=user_id, guild_id=guild_id, interaction=interaction
            )
        except Exception:
            pass
    raw_locale = getattr(interaction, "locale", None)
    if isinstance(raw_locale, str) or isinstance(getattr(raw_locale, "value", None), str):
        return normalize_locale(raw_locale)
    return "tr"


async def _setup_interaction_allowed(interaction: discord.Interaction) -> bool:
    """Interaction permission for setup panels: administrators/guild
    owners pass directly; otherwise the `setup` command DB role check
    (evaluate_kumiho_permissions). Fail-closed (False) on error."""
    user = getattr(interaction, "user", None)
    guild = getattr(interaction, "guild", None)
    if user is None or guild is None:
        return False
    perms = getattr(user, "guild_permissions", None)
    if perms is not None and getattr(perms, "administrator", False):
        return True
    if getattr(user, "id", None) is not None and user.id == getattr(guild, "owner_id", None):
        return True
    try:
        return bool(await evaluate_kumiho_permissions(interaction, "setup", "owner"))
    except Exception:
        log.warning("setup panel permission check failed; access denied", exc_info=True)
        return False


async def _welcome_card_caller_allowed(ctx) -> bool:
    """Permission bar for ``/setup welcome-card``: the same setup-owner
    bar the welcome panel uses (administrator or guild owner pass
    directly, otherwise the ``setup``/``owner`` DB role check via
    ``evaluate_kumiho_permissions``). Fail-closed on any error. The
    decorator enforces it too; this in-body check keeps direct callback
    invocation (and prefix paths) behind the same bar."""
    author = getattr(ctx, "author", None)
    guild = getattr(ctx, "guild", None)
    if author is None or guild is None:
        return False
    perms = getattr(author, "guild_permissions", None)
    if perms is not None and getattr(perms, "administrator", False):
        return True
    if getattr(author, "id", None) is not None and author.id == getattr(guild, "owner_id", None):
        return True
    try:
        return bool(await evaluate_kumiho_permissions(ctx, "setup", "owner"))
    except Exception:
        log.warning("welcome-card permission check failed; access denied", exc_info=True)
        return False


async def _grant_admin_visibility(guild, category):
    """Grant admin visibility on ``category`` after closing it to @everyone.

    Grants ``view_channel=True`` on ``category`` to the bot's own member
    (``guild.me``) and to every role whose permissions include
    ``administrator``. The @everyone role itself is never granted (it was
    just closed). Channels under the category inherit these overwrites,
    so no per-channel overwrite is needed. Returns the list of targets
    granted (deduplicated by id when ids exist), in grant order.
    """
    targets = []
    seen = set()

    def _add(target):
        if target is None:
            return
        key = getattr(target, "id", None)
        dedupe_key = ("id", key) if key is not None else ("obj", id(target))
        if dedupe_key in seen:
            return
        seen.add(dedupe_key)
        targets.append(target)

    _add(getattr(guild, "me", None))
    default_role = getattr(guild, "default_role", None)
    for role in getattr(guild, "roles", None) or []:
        if default_role is not None and (
            role is default_role or getattr(role, "id", None) == getattr(default_role, "id", None)
        ):
            continue
        perms = getattr(role, "permissions", None)
        if perms is not None and getattr(perms, "administrator", False):
            _add(role)

    granted = []
    for target in targets:
        await category.set_permissions(target, view_channel=True)
        granted.append(target)
    return granted


def _resolve_guild_role(guild, role_id):
    """Resolve a guild role by string/int ID without raising."""
    try:
        rid = int(role_id)
    except (TypeError, ValueError):
        return None
    getter = getattr(guild, "get_role", None)
    if callable(getter):
        found = getter(rid)
        if found is not None:
            return found
    for role in getattr(guild, "roles", None) or []:
        if getattr(role, "id", None) == rid:
            return role
    return None


def _parse_role_id_tokens(raw) -> list[str]:
    """Parse either a single role ID string or a JSON list of role IDs."""
    if not raw:
        return []
    if isinstance(raw, (list, tuple)):
        return [str(x) for x in raw if x is not None]
    text = str(raw).strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(x) for x in parsed if x is not None]
        except (json.JSONDecodeError, TypeError, ValueError):
            return []
    return [text]


async def _collect_setup_recipients(
    guild,
    *,
    actor=None,
    extra_roles=(),
    db=None,
    include_managers: bool = True,
    include_admins: bool = False,
):
    """Collect deduplicated guild recipients (members/roles, never @everyone)."""
    default_role = getattr(guild, "default_role", None)
    default_role_id = getattr(default_role, "id", None) if default_role is not None else None
    recipients = []
    seen_recipients = set()

    def _is_default_role(obj) -> bool:
        if default_role is None:
            return False
        return obj is default_role or (
            default_role_id is not None and getattr(obj, "id", None) == default_role_id
        )

    def _add_recipient(obj):
        if obj is None or _is_default_role(obj):
            return
        oid = getattr(obj, "id", None)
        rkey = ("id", oid) if oid is not None else ("obj", id(obj))
        if rkey in seen_recipients:
            return
        seen_recipients.add(rkey)
        recipients.append(obj)

    for role in extra_roles or ():
        _add_recipient(role)

    if actor is not None:
        actor_id = getattr(actor, "id", None)
        owner_id = getattr(guild, "owner_id", None)
        if owner_id is None or actor_id != owner_id:
            resolved_actor = None
            get_member = getattr(guild, "get_member", None)
            if callable(get_member) and actor_id is not None:
                resolved_actor = get_member(actor_id)
            if resolved_actor is not None:
                _add_recipient(resolved_actor)
            elif isinstance(actor, discord.Member) or not isinstance(actor, discord.User):
                _add_recipient(actor)

    if include_admins:
        _add_recipient(getattr(guild, "me", None))

    if include_managers or include_admins:
        for role in getattr(guild, "roles", None) or []:
            if _is_default_role(role):
                continue
            perms = getattr(role, "permissions", None)
            if perms is None:
                continue
            is_admin = bool(getattr(perms, "administrator", False))
            is_manager = bool(
                getattr(perms, "manage_guild", False)
                or getattr(perms, "manage_channels", False)
            )
            if (include_admins and is_admin) or (include_managers and is_manager):
                _add_recipient(role)

    if include_managers and db is not None and callable(getattr(db, "fetchone", None)):
        try:
            row = await db.fetchone(
                "SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?",
                str(getattr(guild, "id", "")),
                "setup",
            )
            for rid in _parse_allowed_role_ids(_row_cell(row, "allowed_roles", 0)):
                _add_recipient(_resolve_guild_role(guild, rid))
        except Exception as exc:
            log.warning("setup visibility command_permissions lookup failed: %s", exc)

    return recipients


async def _build_private_category_overwrites(
    guild,
    *,
    actor=None,
    extra_roles=(),
    db=None,
):
    """Build atomic ``overwrites`` for ``guild.create_category(..., overwrites=...)``.

    Closing ``@everyone`` in the same request that grants ``guild.me`` +
    admin/staff roles ``view_channel=True`` ensures a non-Administrator bot
    never locks itself out before subsequent permission calls run.
    """
    overwrites = {}
    default_role = getattr(guild, "default_role", None)
    if default_role is not None:
        overwrites[default_role] = discord.PermissionOverwrite(view_channel=False)
    recipients = await _collect_setup_recipients(
        guild,
        actor=actor,
        extra_roles=extra_roles,
        db=db,
        include_managers=True,
        include_admins=True,
    )
    for recipient in recipients:
        overwrites[recipient] = discord.PermissionOverwrite(view_channel=True)
    return overwrites


async def _grant_setup_visibility(
    guild,
    targets,
    *,
    actor=None,
    extra_roles=(),
    db=None,
    include_managers: bool = True,
    include_admins: bool = False,
    delay: float = 0.0,
):
    """Grant ``view_channel=True`` on category/channel targets for non-owner staff.

    Unlike ``_grant_admin_visibility`` (which only covers ``guild.me`` and
    ``administrator=True`` roles), this helper ensures that:
    - the acting user (``actor``) who ran setup/access grant is not locked out,
    - explicitly chosen staff roles (``extra_roles``) receive visibility,
    - server/channel manager roles (``manage_guild`` / ``manage_channels``) and
      roles granted ``setup`` command access in ``command_permissions`` also
      receive visibility (never ``@everyone``).

    Returns ``(updated_targets, granted_recipients, failures)``.
    """
    if targets is None:
        target_list = []
    elif isinstance(targets, (list, tuple, set)):
        target_list = list(targets)
    else:
        target_list = [targets]

    unique_targets = []
    seen_targets = set()
    for target in target_list:
        if target is None:
            continue
        tid = getattr(target, "id", None)
        tkey = ("id", tid) if tid is not None else ("obj", id(target))
        if tkey in seen_targets:
            continue
        seen_targets.add(tkey)
        unique_targets.append(target)

    recipients = await _collect_setup_recipients(
        guild,
        actor=actor,
        extra_roles=extra_roles,
        db=db,
        include_managers=include_managers,
        include_admins=include_admins,
    )

    if not unique_targets or not recipients:
        return 0, recipients, []

    updated = 0
    failures = []
    for idx, target in enumerate(unique_targets):
        if idx > 0 and delay > 0:
            await asyncio.sleep(delay)
        target_ok = True
        for recipient in recipients:
            try:
                await target.set_permissions(recipient, view_channel=True)
            except discord.HTTPException as exc:
                target_ok = False
                label = getattr(target, "name", None) or str(getattr(target, "id", target))
                failures.append((label, str(exc)))
                log.warning("set_permissions failed target=%s recipient=%s: %s", label, recipient, exc)
        if target_ok:
            updated += 1
    return updated, recipients, failures


async def _collect_log_targets(guild, db):
    """Collect configured log channels from ``log_settings`` and their dedicated categories."""
    if db is None or not callable(getattr(db, "fetchone", None)):
        return [], []
    try:
        row = await db.fetchone(
            "SELECT * FROM log_settings WHERE guild_id=?",
            str(getattr(guild, "id", "")),
        )
    except Exception as exc:
        log.warning("log_settings lookup for visibility failed: %s", exc)
        return [], []
    if not row:
        return [], []

    channel_cols = [cfg["channel_col"] for cfg in LOG_CATEGORIES.values()]
    resolved_channels = []
    seen_ch = set()

    def _find_channel(cid):
        try:
            int_id = int(cid)
        except (TypeError, ValueError):
            return None
        getter = getattr(guild, "get_channel", None)
        if callable(getter):
            ch = getter(int_id)
            if ch is not None:
                return ch
        for ch in getattr(guild, "channels", None) or []:
            if getattr(ch, "id", None) == int_id:
                return ch
        return None

    for col in channel_cols:
        cid = _row_cell(row, col, -1) if isinstance(row, dict) or hasattr(row, "keys") else None
        if cid is None and hasattr(row, "__getitem__"):
            try:
                cid = row[col]
            except (KeyError, IndexError, TypeError):
                cid = None
        if not cid:
            continue
        ch = _find_channel(cid)
        if ch is not None and getattr(ch, "id", None) not in seen_ch:
            seen_ch.add(getattr(ch, "id", None))
            resolved_channels.append(ch)

    log_category_names = {t("setup.log.category_name", locale) for locale in SUPPORTED_LOCALES}
    categories = []
    seen_cat = set()
    for ch in resolved_channels:
        cat = getattr(ch, "category", None)
        if cat is None:
            continue
        cat_id = getattr(cat, "id", None)
        if cat_id in seen_cat:
            continue
        cat_channels = list(getattr(cat, "channels", None) or [])
        cat_channel_ids = {getattr(c, "id", None) for c in cat_channels if getattr(c, "id", None) is not None}
        is_dedicated = (
            getattr(cat, "name", None) in log_category_names
            or (bool(cat_channel_ids) and cat_channel_ids.issubset(seen_ch))
        )
        if is_dedicated:
            seen_cat.add(cat_id)
            categories.append(cat)

    return categories, resolved_channels


def with_save_hint(embed: discord.Embed, loc=None) -> discord.Embed:
    """E5-A2: append the Save [disabled] hint to a setup embed (shared text).

    The Save button starts disabled until selections are complete; users
    did not know why it was inactive. The hint is a conditional sentence
    ("enables once you make a selection"), so it stays true after the
    button enables. The same hint is never appended twice.
    """
    hint = t("setup.common.save_hint", _initial_loc(loc))
    if embed.description:
        if hint not in embed.description:
            embed.description = f"{embed.description}\n\n{hint}"
    else:
        embed.description = hint
    return embed


class _GuardedSetupView(discord.ui.View):
    """Shared permission guard for every setup view. Panels live on
    public messages (ctx.send, timeout=None), so the command gate is not
    enough; every click is re-verified at interaction time."""

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if await _setup_interaction_allowed(interaction):
            return True
        try:
            loc = await _resolve_loc(getattr(self, "bot", None), interaction)
            await interaction.response.send_message(
                panel_denial_text("setup.common.access_denied", loc, required_key="errors.panel_required_admin_role"), ephemeral=True
            )
        except discord.HTTPException:
            log.debug("setup panel denial message could not be sent (response may already exist)")
        return False


LOG_CATEGORIES = {
    "text": {"title": "setup.log.cat_text_title", "channel_col": "msg_channel", "toggles": {"msg_delete_on": "setup.log.toggle_msg_delete_on", "msg_edit_on": "setup.log.toggle_msg_edit_on"}},
    "voice": {"title": "setup.log.cat_voice_title", "channel_col": "ses_channel", "toggles": {"ses_join_on": "setup.log.toggle_ses_join_on", "ses_switch_on": "setup.log.toggle_ses_switch_on", "ses_stream_on": "setup.log.toggle_ses_stream_on"}},
    "mod": {"title": "setup.log.cat_mod_title", "channel_col": "mod_channel", "toggles": {"mod_role_on": "setup.log.toggle_mod_role_on", "mod_channel_on": "setup.log.toggle_mod_channel_on", "mod_msg_on": "setup.log.toggle_mod_msg_on", "member_nick_on": "setup.log.toggle_member_nick_on", "member_avatar_on": "setup.log.toggle_member_avatar_on", "thread_state_on": "setup.log.toggle_thread_state_on"}},
    "server": {"title": "setup.log.cat_server_title", "channel_col": "sunucu_channel", "toggles": {"srv_update_on": "setup.log.toggle_srv_update_on", "srv_emoji_on": "setup.log.toggle_srv_emoji_on", "srv_role_on": "setup.log.toggle_srv_role_on", "srv_perm_on": "setup.log.toggle_srv_perm_on"}},
    "warn": {"title": "setup.log.cat_warn_title", "channel_col": "uyari_channel", "toggles": {"warn_add_on": "setup.log.toggle_warn_add_on", "warn_remove_on": "setup.log.toggle_warn_remove_on"}},
    "ticket": {"title": "setup.log.cat_ticket_title", "channel_col": "ticket_channel", "toggles": {"ticket_create_on": "setup.log.toggle_ticket_create_on", "ticket_close_on": "setup.log.toggle_ticket_close_on"}},
    "app": {"title": "setup.log.cat_app_title", "channel_col": "basvuru_channel", "toggles": {"app_create_on": "setup.log.toggle_app_create_on", "app_accept_on": "setup.log.toggle_app_accept_on", "app_reject_on": "setup.log.toggle_app_reject_on"}},
    "invite": {"title": "setup.log.cat_invite_title", "channel_col": "davet_channel", "toggles": {"invite_create_on": "setup.log.toggle_invite_create_on", "invite_use_on": "setup.log.toggle_invite_use_on"}},
    "role": {"title": "setup.log.cat_role_title", "channel_col": "rol_channel", "toggles": {"role_add_on": "setup.log.toggle_role_add_on", "role_remove_on": "setup.log.toggle_role_remove_on"}}
}

class ResetConfirmView(discord.ui.View):
    """Single confirmation view for the factory reset.

    Nothing resets without confirmation; only the owner can use the
    buttons and the view is single-use. On cancel the setup panel (if
    any) is restored; on confirm ``on_confirm`` runs and writes its
    own result embed.
    """

    def __init__(self, bot, owner_id, on_confirm, parent_view=None, timeout=120, loc=None):
        super().__init__(timeout=timeout)
        self.bot = bot
        self.owner_id = owner_id
        self.on_confirm = on_confirm
        self.parent_view = parent_view
        self.done = False
        self.loc = _initial_loc(loc)

        self.btn_confirm = discord.ui.Button(
            label=t("setup.reset.confirm_btn", self.loc),
            style=discord.ButtonStyle.danger, emoji="🗑️",
        )
        self.btn_confirm.callback = self._confirm_callback
        self.add_item(self.btn_confirm)

        self.btn_cancel = discord.ui.Button(
            label=t("setup.reset.cancel_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="↩️",
        )
        self.btn_cancel.callback = self._cancel_callback
        self.add_item(self.btn_cancel)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.owner_id is None:
            return True
        return interaction.user.id == self.owner_id

    async def _confirm_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send(t("setup.reset.only_opener", loc), ephemeral=True)
        if self.done:
            return await interaction.followup.send(t("setup.reset.already_used", loc), ephemeral=True)
        self.done = True
        self.stop()
        try:
            await self.on_confirm(interaction)
        except Exception:
            log.exception("Reset failed after confirmation")
            embed = discord.Embed(
                title=t("setup.reset.failed_title", loc),
                description=t("setup.reset.failed_body", loc),
                color=discord.Color.red(),
            )
            await interaction.edit_original_response(embed=embed, view=None)

    async def _cancel_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send(t("setup.reset.only_opener", loc), ephemeral=True)
        self.done = True
        self.stop()
        # Restore the previous panel when possible; otherwise leave a clear cancel message.
        original_embed = None
        message = getattr(interaction, "message", None)
        embeds = getattr(message, "embeds", None) or []
        if embeds:
            original_embed = embeds[0]
        if original_embed is not None and self.parent_view is not None:
            await interaction.edit_original_response(embed=original_embed, view=self.parent_view)
        else:
            embed = discord.Embed(
                title=t("setup.reset.cancelled_title", loc),
                description=t("setup.reset.cancelled_body", loc),
                color=discord.Color.orange(),
            )
            await interaction.edit_original_response(embed=embed, view=None)


async def _ask_reset_confirm(interaction, parent_view, on_confirm, title, description):
    """Show the pre-reset confirmation embed + ResetConfirmView (no prior defer).

    ``title``/``description`` are i18n keys; plain literals pass through
    unchanged because t() returns the key itself when missing.
    """
    loc = await _resolve_loc(getattr(parent_view, "bot", None), interaction)
    embed = discord.Embed(
        title=t(title, loc),
        description=(f"{t(description, loc)}\n\n"
                     + t("setup.reset.confirm_body_suffix", loc)),
        color=discord.Color.orange(),
    )
    view = ResetConfirmView(
        getattr(parent_view, "bot", None),
        owner_id=interaction.user.id,
        on_confirm=on_confirm,
        parent_view=parent_view,
        loc=loc,
    )
    await interaction.response.defer()
    await interaction.edit_original_response(embed=embed, view=view)
    return view


class LogToggleView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, category_key: str, current_row: dict, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.category_key = category_key
        self.current_row = current_row
        self.loc = _initial_loc(loc)

        channel_select = discord.ui.ChannelSelect(
            channel_types=[discord.ChannelType.text],
            placeholder=t("setup.log.channel_placeholder", self.loc),
            min_values=1, max_values=1, row=0
        )
        channel_select.callback = self.channel_callback
        self.add_item(channel_select)

        cat_data = LOG_CATEGORIES[category_key]["toggles"]
        for col_name, toggle_key in cat_data.items():
            state = current_row.get(col_name, 0)
            btn = discord.ui.Button(
                label=t("setup.log.toggle_label", self.loc, label=t(toggle_key, self.loc), state=t("setup.log.state_on" if state else "setup.log.state_off", self.loc)),
                style=discord.ButtonStyle.success if state else discord.ButtonStyle.danger,
                custom_id=col_name,
                row=1
            )
            btn.callback = self.make_callback(btn, col_name, state)
            self.add_item(btn)

        back_btn = discord.ui.Button(label=t("setup.log.back_btn", self.loc), style=discord.ButtonStyle.secondary, row=4)
        back_btn.callback = self.back_callback
        self.add_item(back_btn)

    async def channel_callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        selected_channel_id = str(interaction.data["values"][0])
        channel_col = LOG_CATEGORIES[self.category_key]["channel_col"]
        
        await self.bot.db.execute(f"UPDATE log_settings SET {channel_col}=? WHERE guild_id=?", selected_channel_id, str(interaction.guild.id))
        try:
            await self.bot.db.execute(f"UPDATE db_log_settings SET {channel_col}=? WHERE guild_id=?", selected_channel_id, str(interaction.guild.id))
        except Exception as e:
            log.warning("db_log_settings channel sync failed: %s", e)

        row_db = await self.bot.db.fetchone("SELECT * FROM log_settings WHERE guild_id=?", str(interaction.guild.id))
        loc = await _resolve_loc(self.bot, interaction)
        new_view = LogToggleView(self.bot, self.category_key, dict(row_db) if row_db else {}, loc=loc)

        embed = discord.Embed(
            title=t(LOG_CATEGORIES[self.category_key]["title"], loc),
            description=t("setup.log.instruction", loc) + "\n\n" + t("setup.log.active_channel_line_set", loc, channel=selected_channel_id),
            color=discord.Color.blurple()
        )

        await interaction.edit_original_response(embed=embed, view=new_view)

    def make_callback(self, button, col_name, state):
        async def callback(interaction: discord.Interaction):
            await interaction.response.defer()
            new_state = 0 if state == 1 else 1
            await self.bot.db.execute(f"UPDATE log_settings SET {col_name}=? WHERE guild_id=?", new_state, str(interaction.guild.id))
            try:
                await self.bot.db.execute(f"UPDATE db_log_settings SET {col_name}=? WHERE guild_id=?", new_state, str(interaction.guild.id))
            except Exception as e:
                log.warning("db_log_settings toggle sync failed: %s", e)
            
            row_db = await self.bot.db.fetchone("SELECT * FROM log_settings WHERE guild_id=?", str(interaction.guild.id))
            loc = await _resolve_loc(self.bot, interaction)
            new_view = LogToggleView(self.bot, self.category_key, dict(row_db) if row_db else {}, loc=loc)
            await interaction.edit_original_response(view=new_view)
        return callback
        
    async def back_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        embed = discord.Embed(
            title=t("setup.log.panel_title", loc),
            description=t("setup.log.panel_desc", loc) + "\n\n" + t("setup.common.web_panel_hint", loc),
            color=discord.Color.blurple()
        )
        await interaction.response.edit_message(embed=embed, view=LogSetupView(self.bot, loc=loc))


class LogDetailedSettingsDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.log.opt_text_label", loc), description=t("setup.log.opt_text_desc", loc), emoji="📝", value="text"),
            discord.SelectOption(label=t("setup.log.opt_voice_label", loc), description=t("setup.log.opt_voice_desc", loc), emoji="🎙️", value="voice"),
            discord.SelectOption(label=t("setup.log.opt_mod_label", loc), description=t("setup.log.opt_mod_desc", loc), emoji="🛡️", value="mod"),
            discord.SelectOption(label=t("setup.log.opt_server_label", loc), description=t("setup.log.opt_server_desc", loc), emoji="⚙️", value="server"),
            discord.SelectOption(label=t("setup.log.opt_warn_label", loc), description=t("setup.log.opt_warn_desc", loc), emoji="⚠️", value="warn"),
            discord.SelectOption(label=t("setup.log.opt_ticket_label", loc), description=t("setup.log.opt_ticket_desc", loc), emoji="🎫", value="ticket"),
            discord.SelectOption(label=t("setup.log.opt_app_label", loc), description=t("setup.log.opt_app_desc", loc), emoji="📋", value="app"),
            discord.SelectOption(label=t("setup.log.opt_invite_label", loc), description=t("setup.log.opt_invite_desc", loc), emoji="💌", value="invite"),
            discord.SelectOption(label=t("setup.log.opt_role_label", loc), description=t("setup.log.opt_role_desc", loc), emoji="🎭", value="role"),
        ]
        super().__init__(placeholder=t("setup.log.select_placeholder", loc), min_values=1, max_values=1, options=options)
        self.bot = bot
        self.loc = loc

    async def callback(self, interaction: discord.Interaction):
        val = self.values[0]
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()

        row_db = await self.bot.db.fetchone("SELECT * FROM log_settings WHERE guild_id=?", str(interaction.guild.id))
        if not row_db:
            await self.bot.db.execute(log_row_insert_sql("log_settings"), str(interaction.guild.id))
            row_db = {}

        view = LogToggleView(self.bot, val, dict(row_db) if row_db else {}, loc=loc)

        channel_col = LOG_CATEGORIES[val]["channel_col"]
        active_channel_id = row_db.get(channel_col, None) if row_db else None
        if active_channel_id:
            active_channel_text = "\n\n" + t("setup.log.active_channel_line_set", loc, channel=active_channel_id)
        else:
            active_channel_text = "\n\n" + t("setup.log.active_channel_line_unset", loc)

        embed = discord.Embed(
            title=t(LOG_CATEGORIES[val]["title"], loc),
            description=t("setup.log.instruction", loc) + active_channel_text,
            color=discord.Color.blurple()
        )
        await interaction.edit_original_response(embed=embed, view=view)



class LogAccessRoleSelect(discord.ui.RoleSelect):
    def __init__(self, parent_view: "LogSetupView"):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.log.role_placeholder", loc),
            min_values=1, max_values=5, row=2,
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.parent_view.bot, interaction)
        self.parent_view.selected_roles = list(self.values)
        self.parent_view.staff_role_ids = [str(r.id) for r in self.values]
        embed = self.parent_view.build_embed(loc)
        await interaction.response.edit_message(embed=embed, view=self.parent_view)


class LogSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.selected_roles = []
        self.staff_role_ids: list[str] = []
        self.add_item(LogDetailedSettingsDropdown(bot, loc=self.loc))

        self.quick_setup_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.success, emoji="✨", row=1,
        )
        self.quick_setup_button.callback = self.quick_setup
        self.add_item(self.quick_setup_button)

        self.reset_button = discord.ui.Button(
            label=t("setup.log.factory_btn", self.loc),
            style=discord.ButtonStyle.danger, emoji="🗑️", row=1,
        )
        self.reset_button.callback = self.reset_settings
        self.add_item(self.reset_button)

        self.back_main_button = discord.ui.Button(
            label=t("setup.common.back_main", self.loc),
            style=discord.ButtonStyle.secondary, emoji="🔙", row=1,
        )
        self.back_main_button.callback = self.back_button
        self.add_item(self.back_main_button)

        self.role_select = LogAccessRoleSelect(self)
        self.add_item(self.role_select)

        self.grant_access_button = discord.ui.Button(
            label=t("setup.log.grant_access_btn", self.loc),
            style=discord.ButtonStyle.primary, emoji="👁️", row=3,
        )
        self.grant_access_button.callback = self.grant_access
        self.add_item(self.grant_access_button)

    def _resolved_selected_roles(self, guild):
        roles = list(self.selected_roles)
        if not roles and self.staff_role_ids and guild is not None:
            for rid in self.staff_role_ids:
                role = _resolve_guild_role(guild, rid)
                if role is not None:
                    roles.append(role)
        return roles

    def build_embed(self, loc=None) -> discord.Embed:
        loc = _initial_loc(loc or self.loc)
        desc = t("setup.log.panel_desc", loc) + "\n\n" + t("setup.common.web_panel_hint", loc)
        if self.staff_role_ids:
            mentions = ", ".join(f"<@&{rid}>" for rid in self.staff_role_ids)
            desc += "\n\n" + t("setup.log.selected_roles_line", loc, roles=mentions)
        return discord.Embed(
            title=t("setup.log.panel_title", loc),
            description=desc,
            color=discord.Color.blurple(),
        )

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        extra_roles = self._resolved_selected_roles(guild)
        actor = getattr(interaction, "user", None)
        db = getattr(self.bot, "db", None)
        initial_overwrites = await _build_private_category_overwrites(
            guild, actor=actor, extra_roles=extra_roles, db=db
        )

        # Create the category atomically with overwrites so a non-Administrator
        # bot never strips its own view_channel before granting itself access.
        try:
            category = await guild.create_category(
                t("setup.log.category_name", loc),
                overwrites=initial_overwrites,
                reason="Log quick setup",
            )
        except TypeError:
            category = await guild.create_category(t("setup.log.category_name", loc), reason="Log quick setup")

        if not getattr(category, "overwrites", None):
            # Fallback for minimal test fakes: grant visibility BEFORE closing @everyone.
            await _grant_admin_visibility(guild, category)
            await _grant_setup_visibility(
                guild,
                [category],
                actor=actor,
                extra_roles=extra_roles,
                db=db,
            )
            if getattr(guild, "default_role", None) is not None:
                await category.set_permissions(guild.default_role, view_channel=False)
        
        # Channel names (with emoji) and topics, localized to the guild locale
        channel_data = {
            "msg_channel": (t("setup.log.channel_msg_name", loc), t("setup.log.channel_msg_topic", loc)),
            "ses_channel": (t("setup.log.channel_ses_name", loc), t("setup.log.channel_ses_topic", loc)),
            "mod_channel": (t("setup.log.channel_mod_name", loc), t("setup.log.channel_mod_topic", loc)),
            "sunucu_channel": (t("setup.log.channel_sunucu_name", loc), t("setup.log.channel_sunucu_topic", loc)),
            "uyari_channel": (t("setup.log.channel_uyari_name", loc), t("setup.log.channel_uyari_topic", loc)),
            "ticket_channel": (t("setup.log.channel_ticket_name", loc), t("setup.log.channel_ticket_topic", loc)),
            "basvuru_channel": (t("setup.log.channel_basvuru_name", loc), t("setup.log.channel_basvuru_topic", loc)),
            "davet_channel": (t("setup.log.channel_davet_name", loc), t("setup.log.channel_davet_topic", loc)),
            "rol_channel": (t("setup.log.channel_rol_name", loc), t("setup.log.channel_rol_topic", loc)),
        }
        
        created_channels = {}
        for db_col, (ch_name, topic) in channel_data.items():
            ch = await guild.create_text_channel(name=ch_name, category=category, topic=topic)
            created_channels[db_col] = str(ch.id)
            await asyncio.sleep(0.5)  # Rate-limit guard
            
        # Save to the database
        await self.bot.db.execute(log_row_insert_sql("log_settings"), str(guild.id))
        
        for col, ch_id in created_channels.items():
            await self.bot.db.execute(f"UPDATE log_settings SET {col}=? WHERE guild_id=?", ch_id, str(guild.id))
            
        # Turn on every toggle
        toggles = [
            "msg_delete_on", "msg_edit_on", "ses_join_on", "ses_switch_on", "ses_stream_on",
            "mod_role_on", "mod_channel_on", "mod_msg_on", "member_nick_on", "member_avatar_on", "thread_state_on", "srv_update_on", "srv_emoji_on",
            "srv_role_on", "srv_perm_on", "warn_add_on", "warn_remove_on", "ticket_create_on",
            "ticket_close_on", "app_create_on", "app_accept_on", "app_reject_on", "invite_create_on",
            "invite_use_on", "role_add_on", "role_remove_on"
        ]
        
        for toggle in toggles:
            await self.bot.db.execute(f"UPDATE log_settings SET {toggle}=1 WHERE guild_id=?", str(guild.id))
            
            # Dashboard log sync
            try:
                await self.bot.db.execute(log_row_insert_sql("db_log_settings"), str(guild.id))
                await self.bot.db.execute(f"UPDATE db_log_settings SET {toggle}=1 WHERE guild_id=?", str(guild.id))
            except Exception as e:
                log.warning("db_log_settings quick-setup sync failed: %s", e)
            
        embed = discord.Embed(
            title=t("setup.log.quick_done_title", loc),
            description=t("setup.log.quick_done_body", loc),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def grant_access(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild
        db = getattr(self.bot, "db", None)
        categories, channels = await _collect_log_targets(guild, db)
        if not categories and not channels:
            embed = discord.Embed(
                title=t("setup.log.panel_title", loc),
                description=t("setup.log.access_no_channels", loc),
                color=discord.Color.orange(),
            )
            await interaction.edit_original_response(embed=embed, view=self)
            return

        updated, recipients, failures = await _grant_setup_visibility(
            guild,
            categories + channels,
            actor=getattr(interaction, "user", None),
            extra_roles=self._resolved_selected_roles(guild),
            db=db,
            include_admins=True,
            delay=0.5,
        )
        target_labels = []
        for rec in recipients:
            mention = getattr(rec, "mention", None)
            if mention:
                target_labels.append(mention)
            elif getattr(rec, "name", None):
                target_labels.append(str(rec.name))
        targets_text = ", ".join(target_labels) if target_labels else "—"
        body = t("setup.log.access_granted_body", loc, count=updated, targets=targets_text)
        if failures:
            body += t("setup.log.access_partial_note", loc, failed=len(failures))
        embed = discord.Embed(
            title=t("setup.log.access_granted_title", loc),
            description=body,
            color=discord.Color.green() if not failures else discord.Color.orange(),
        )
        await interaction.edit_original_response(embed=embed, view=self)

    async def reset_settings(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute("DELETE FROM log_settings WHERE guild_id=?", guild_id)
            await self.bot.db.execute("DELETE FROM db_log_settings WHERE guild_id=?", guild_id)
            embed = discord.Embed(
                title=t("setup.log.quick_done_title", loc),
                description=t("setup.log.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.log.reset_confirm_title",
            "setup.log.reset_confirm_body")
    async def back_button(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        embed = await _build_main_menu_embed(
            self.bot, loc, getattr(interaction.guild, "id", None), guild=interaction.guild
        )
        await interaction.response.edit_message(embed=embed, view=SetupMainView(self.bot, loc=loc))


class TicketCategorySelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'TicketSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.ticket.cat_placeholder", loc),
            channel_types=[discord.ChannelType.category],
            min_values=1, max_values=1, row=0
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.category_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class TicketLogSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'TicketSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.ticket.log_placeholder", loc),
            channel_types=[discord.ChannelType.text],
            min_values=1, max_values=1, row=1
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.log_channel_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class TicketSupportRoleSelect(discord.ui.RoleSelect):
    def __init__(self, parent_view: 'TicketSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.ticket.role_placeholder", loc),
            min_values=1, max_values=1, row=2
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.support_role_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class TicketSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.category_id: str | None = None
        self.log_channel_id: str | None = None
        self.support_role_id: str | None = None

        self.add_item(TicketCategorySelect(self))
        self.add_item(TicketLogSelect(self))
        self.add_item(TicketSupportRoleSelect(self))

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=3, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.primary, emoji="✨", row=3,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

        self.reset_setup = discord.ui.Button(
            label="🗑️", style=discord.ButtonStyle.danger, emoji="🗑️", row=3,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

        self._send_panel_button = discord.ui.Button(
            label=t("setup.ticket.send_panel_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="📩", row=4,
        )
        self._send_panel_button.callback = self.send_panel
        self.add_item(self._send_panel_button)

    async def update_save_button(self, interaction: discord.Interaction):
        if self.category_id and self.log_channel_id and self.support_role_id:
            self._save_button.disabled = False
            self._save_button.style = discord.ButtonStyle.success
        await interaction.response.edit_message(view=self)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        await self.bot.db.execute("INSERT OR IGNORE INTO ticket_settings (guild_id) VALUES (?)", str(interaction.guild.id))
        await self.bot.db.execute("UPDATE ticket_settings SET category_id=?, log_channel_id=?, support_role_id=? WHERE guild_id=?",
                                  self.category_id, self.log_channel_id, self.support_role_id, str(interaction.guild.id))
        embed = discord.Embed(
            title=t("setup.ticket.saved_title", loc),
            description=t("setup.ticket.saved_body", loc, category=self.category_id, log_channel=self.log_channel_id, role=self.support_role_id),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _configured_ticket_roles(self, guild):
        roles = []
        if self.support_role_id:
            role = _resolve_guild_role(guild, self.support_role_id)
            if role is not None:
                roles.append(role)
        db = getattr(self.bot, "db", None)
        if db is not None and callable(getattr(db, "fetchone", None)):
            try:
                row = await db.fetchone(
                    "SELECT support_role_id, admin_role_id FROM ticket_settings WHERE guild_id=?",
                    str(getattr(guild, "id", "")),
                )
                if row:
                    for col, idx in (("support_role_id", 0), ("admin_role_id", 1)):
                        for rid in _parse_role_id_tokens(_row_cell(row, col, idx)):
                            role = _resolve_guild_role(guild, rid)
                            if role is not None:
                                roles.append(role)
            except Exception as exc:
                log.warning("ticket_settings role lookup failed: %s", exc)
        return roles

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        extra_roles = await self._configured_ticket_roles(guild)
        actor = getattr(interaction, "user", None)
        db = getattr(self.bot, "db", None)
        initial_overwrites = await _build_private_category_overwrites(
            guild, actor=actor, extra_roles=extra_roles, db=db
        )

        try:
            category = await guild.create_category(
                t("setup.ticket.category_name", loc),
                overwrites=initial_overwrites,
                reason="Ticket quick setup",
            )
        except TypeError:
            category = await guild.create_category(t("setup.ticket.category_name", loc), reason="Ticket quick setup")

        if not getattr(category, "overwrites", None):
            # Fallback for minimal test fakes: grant visibility BEFORE closing @everyone.
            await _grant_admin_visibility(guild, category)
            await _grant_setup_visibility(
                guild,
                [category],
                actor=actor,
                extra_roles=extra_roles,
                db=db,
            )
            if getattr(guild, "default_role", None) is not None:
                await category.set_permissions(guild.default_role, view_channel=False)
        log_channel = await guild.create_text_channel(name=t("setup.ticket.log_channel_name", loc), category=category)

        await self.bot.db.execute("INSERT OR IGNORE INTO ticket_settings (guild_id) VALUES (?)", str(guild.id))
        await self.bot.db.execute("UPDATE ticket_settings SET category_id=?, log_channel_id=? WHERE guild_id=?",
                                  str(category.id), str(log_channel.id), str(guild.id))

        embed = discord.Embed(
            title=t("setup.ticket.saved_title", loc),
            description=t("setup.ticket.quick_done_body", loc),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute("DELETE FROM ticket_settings WHERE guild_id=?", guild_id)
            embed = discord.Embed(
                title=t("setup.ticket.reset_done_title", loc),
                description=t("setup.ticket.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.ticket.reset_confirm_title",
            "setup.ticket.reset_confirm_body")

    async def send_panel(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        from Commands.tickets import TicketOpenView
        settings = await self.bot.db.fetchone("SELECT panel_title, panel_desc FROM ticket_settings WHERE guild_id=?", str(interaction.guild.id))
        title = settings["panel_title"] if settings and settings["panel_title"] else t("setup.ticket.default_panel_title", loc)
        desc = settings["panel_desc"] if settings and settings["panel_desc"] else t("setup.ticket.default_panel_desc", loc)

        embed = discord.Embed(
            title=title,
            description=desc,
            color=discord.Color.blurple(),
        )
        tickets_cog = self.bot.get_cog("Tickets")
        if tickets_cog:
            view = TicketOpenView(tickets_cog)
            await interaction.channel.send(embed=embed, view=view)
            await interaction.edit_original_response(content=t("setup.ticket.panel_sent", loc), embed=None, view=None)
        else:
            await interaction.edit_original_response(content=t("setup.ticket.module_missing", loc), embed=None, view=None)


class VoiceHubSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'VoiceSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.voice.hub_placeholder", loc),
            channel_types=[discord.ChannelType.voice],
            min_values=1, max_values=1, row=0
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.hub_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class VoiceCategorySelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'VoiceSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.voice.cat_placeholder", loc),
            channel_types=[discord.ChannelType.category],
            min_values=1, max_values=1, row=1
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.category_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class VoiceSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.hub_id: str | None = None
        self.category_id: str | None = None

        self.add_item(VoiceHubSelect(self))
        self.add_item(VoiceCategorySelect(self))

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=2, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.primary, emoji="✨", row=2,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

        self.reset_setup = discord.ui.Button(
            label="🗑️", style=discord.ButtonStyle.danger, emoji="🗑️", row=2,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

    async def update_save_button(self, interaction: discord.Interaction):
        if self.hub_id and self.category_id:
            self._save_button.disabled = False
            self._save_button.style = discord.ButtonStyle.success
        await interaction.response.edit_message(view=self)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        await self.bot.db.execute("INSERT OR REPLACE INTO private_voice_hubs (guild_id, hub_id, category_id) VALUES (?, ?, ?)",
                                  str(interaction.guild.id), self.hub_id, self.category_id)
        embed = discord.Embed(
            title=t("setup.voice.saved_title", loc),
            description=t("setup.voice.saved_body", loc, hub=self.hub_id, category=self.category_id),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        # R4FIX3 F5: hub/kategori adlari guild locale'inden (EN/DE yuzeyde TR literal kalmasin)
        category = await guild.create_category(t("setup.voice.category_name", loc), reason="Private voice quick setup")
        hub_channel = await guild.create_voice_channel(name=t("setup.voice.hub_channel_name", loc), category=category)

        await self.bot.db.execute("INSERT OR REPLACE INTO private_voice_hubs (guild_id, hub_id, category_id) VALUES (?, ?, ?)",
                                  str(guild.id), str(hub_channel.id), str(category.id))

        embed = discord.Embed(
            title=t("setup.voice.saved_title", loc),
            description=t("setup.voice.quick_done_body", loc),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute("DELETE FROM private_voice_hubs WHERE guild_id=?", guild_id)
            embed = discord.Embed(
                title=t("setup.voice.reset_done_title", loc),
                description=t("setup.voice.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.voice.reset_confirm_title",
            "setup.voice.reset_confirm_body")


class LevelNotificationSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'LevelSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.level.notif_placeholder", loc),
            channel_types=[discord.ChannelType.text],
            min_values=1, max_values=1, row=0
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.channel_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class LevelIgnoreSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'LevelSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.level.ignore_placeholder", loc),
            channel_types=[discord.ChannelType.text, discord.ChannelType.category],
            min_values=1, max_values=10, row=1
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.ignored_channels = [str(c.id) for c in self.values]
        await self.parent_view.update_save_button(interaction)


class LevelRewardModal(discord.ui.Modal):
    def __init__(self, bot, role: discord.Role, loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.level.reward_modal_title", loc))
        self.bot = bot
        self.role = role
        self.loc = loc
        self.level_input = discord.ui.TextInput(
            label=t("setup.level.reward_level_label", loc),
            style=discord.TextStyle.short,
            placeholder="10",
            required=True
        )
        self.add_item(self.level_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        try:
            level = int(self.level_input.value)
            if level <= 0:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message(t("setup.level.invalid_positive", loc), ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        try:
            await self.bot.db.execute(
                "INSERT INTO level_rewards (guild_id, level, role_id) VALUES (?, ?, ?) ON CONFLICT(guild_id, level) DO UPDATE SET role_id=excluded.role_id",
                str(interaction.guild.id), level, str(self.role.id)
            )
        except Exception:
            log.exception("LevelRewardModal: level_rewards write failed")
            return await interaction.followup.send(t("setup.level.op_error", loc), ephemeral=True)
        await interaction.followup.send(t("setup.level.reward_set", loc, role=self.role.mention, level=level), ephemeral=True)


class RewardRoleSelect(discord.ui.RoleSelect):
    def __init__(self, bot, loc=None):
        super().__init__(placeholder=t("setup.level.reward_role_placeholder", _initial_loc(loc)), min_values=1, max_values=1, row=0)
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        role = self.values[0]
        await interaction.response.send_modal(LevelRewardModal(self.bot, role, loc=loc))


class RewardRoleSelectView(_GuardedSetupView):
    def __init__(self, bot, parent_view, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.add_item(RewardRoleSelect(bot, loc=self.loc))
        self.parent_view = parent_view

        self._back_button = discord.ui.Button(
            label=t("setup.common.back", self.loc),
            style=discord.ButtonStyle.secondary, row=1,
        )
        self._back_button.callback = self.back
        self.add_item(self._back_button)

    async def back(self, interaction: discord.Interaction):
        await interaction.response.edit_message(view=self.parent_view)


class LevelMultiplierModal(discord.ui.Modal):
    def __init__(self, bot, role: discord.Role, loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.level.mult_modal_title", loc))
        self.bot = bot
        self.role = role
        self.loc = loc
        self.mult_input = discord.ui.TextInput(
            label=t("setup.level.mult_label", loc),
            style=discord.TextStyle.short,
            placeholder="1.5",
            required=True
        )
        self.add_item(self.mult_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        try:
            mult = float(self.mult_input.value.replace(",", "."))
            if mult <= 0.0:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message(t("setup.level.invalid_positive_mult", loc), ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        try:
            await self.bot.db.execute(
                "INSERT INTO level_multipliers (guild_id, role_id, multiplier) VALUES (?, ?, ?) ON CONFLICT(guild_id, role_id) DO UPDATE SET multiplier=excluded.multiplier",
                str(interaction.guild.id), str(self.role.id), mult
            )
        except Exception:
            log.exception("LevelMultiplierModal: level_multipliers write failed")
            return await interaction.followup.send(t("setup.level.op_error", loc), ephemeral=True)
        await interaction.followup.send(t("setup.level.mult_set", loc, role=self.role.mention, mult=mult), ephemeral=True)


class MultiplierRoleSelect(discord.ui.RoleSelect):
    def __init__(self, bot, loc=None):
        super().__init__(placeholder=t("setup.level.mult_role_placeholder", _initial_loc(loc)), min_values=1, max_values=1, row=0)
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        role = self.values[0]
        await interaction.response.send_modal(LevelMultiplierModal(self.bot, role, loc=loc))


class MultiplierRoleSelectView(_GuardedSetupView):
    def __init__(self, bot, parent_view, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.add_item(MultiplierRoleSelect(bot, loc=self.loc))
        self.parent_view = parent_view

        self._back_button = discord.ui.Button(
            label=t("setup.common.back", self.loc),
            style=discord.ButtonStyle.secondary, row=1,
        )
        self._back_button.callback = self.back
        self.add_item(self._back_button)

    async def back(self, interaction: discord.Interaction):
        await interaction.response.edit_message(view=self.parent_view)


class XPManageModal(discord.ui.Modal):
    # Operation tokens accepted in both languages (checked in on_submit).
    _ADD_TOKENS = {"ekle", "add"}
    _REMOVE_TOKENS = {"cikar", "çıkar", "sil", "remove", "delete"}

    def __init__(self, bot, target_user: discord.Member, loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.level.xp_modal_title", loc))
        self.bot = bot
        self.target_user = target_user
        self.loc = loc

        self.amount = discord.ui.TextInput(
            label=t("setup.level.xp_amount_label", loc),
            placeholder=t("setup.level.xp_amount_placeholder", loc),
            required=True,
            max_length=10
        )
        self.operation = discord.ui.TextInput(
            label=t("setup.level.xp_op_label", loc),
            placeholder=t("setup.level.xp_op_placeholder", loc),
            required=True,
            max_length=10
        )
        self.add_item(self.amount)
        self.add_item(self.operation)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        amount_str = self.amount.value.strip()
        op_str = self.operation.value.strip().lower()

        if not amount_str.isdigit() or int(amount_str) <= 0:
            return await interaction.response.send_message(t("setup.level.xp_invalid_amount", loc), ephemeral=True)

        if op_str not in self._ADD_TOKENS and op_str not in self._REMOVE_TOKENS:
            return await interaction.response.send_message(t("setup.level.xp_invalid_op", loc), ephemeral=True)

        amount = int(amount_str)
        user_id = str(self.target_user.id)
        guild_id = str(interaction.guild.id)

        await interaction.response.defer(ephemeral=True)
        try:
            def _get_xp_needed(lvl):
                return 100 * (lvl ** 2) + 100

            await self.bot.db.execute("INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)", user_id, guild_id)
            profile = await self.bot.db.fetchone("SELECT xp, level FROM levels WHERE user_id = ? AND guild_id = ?", user_id, guild_id)
            current_xp = profile["xp"]
            current_level = profile["level"]

            if op_str in self._ADD_TOKENS:
                new_xp = current_xp + amount
                while new_xp >= _get_xp_needed(current_level):
                    new_xp -= _get_xp_needed(current_level)
                    current_level += 1
                await self.bot.db.execute("UPDATE levels SET xp = ?, level = ? WHERE user_id = ? AND guild_id = ?", new_xp, current_level, user_id, guild_id)
                success_message = t("setup.level.xp_added", loc, mention=self.target_user.mention, amount=amount, level=current_level, xp=new_xp, needed=_get_xp_needed(current_level))
            else:
                new_xp = current_xp - amount
                while new_xp < 0:
                    if current_level == 0:
                        new_xp = 0
                        break
                    current_level -= 1
                    new_xp += _get_xp_needed(current_level)
                await self.bot.db.execute("UPDATE levels SET xp = ?, level = ? WHERE user_id = ? AND guild_id = ?", new_xp, current_level, user_id, guild_id)
                success_message = t("setup.level.xp_removed", loc, mention=self.target_user.mention, amount=amount, level=current_level, xp=new_xp, needed=_get_xp_needed(current_level))
        except Exception:
            log.exception("XPManageModal: levels update failed")
            return await interaction.followup.send(t("setup.level.op_error", loc), ephemeral=True)
        await interaction.followup.send(success_message, ephemeral=True)


class XPUserSelect(discord.ui.UserSelect):
    def __init__(self, bot, loc=None):
        super().__init__(placeholder=t("setup.level.xp_user_placeholder", _initial_loc(loc)), min_values=1, max_values=1, row=4)
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        user = self.values[0]
        if isinstance(user, discord.Member):
            await interaction.response.send_modal(XPManageModal(self.bot, user, loc=loc))
        else:
            await interaction.response.send_message(t("setup.level.xp_only_members", loc), ephemeral=True)


class LevelSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.channel_id: str | None = None
        self.ignored_channels: list[str] = []

        self.add_item(LevelNotificationSelect(self))
        self.add_item(LevelIgnoreSelect(self))
        self.add_item(XPUserSelect(self.bot, loc=self.loc))

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=2, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.primary, emoji="✨", row=2,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

        self.reset_setup = discord.ui.Button(
            label="🗑️", style=discord.ButtonStyle.danger, emoji="🗑️", row=2,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

        self._reward_button = discord.ui.Button(
            label=t("setup.level.reward_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="🎁", row=3,
        )
        self._reward_button.callback = self.btn_reward
        self.add_item(self._reward_button)

        self._mult_button = discord.ui.Button(
            label=t("setup.level.mult_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="⚡", row=3,
        )
        self._mult_button.callback = self.btn_mult
        self.add_item(self._mult_button)

        self._view_button = discord.ui.Button(
            label=t("setup.level.view_btn", self.loc),
            style=discord.ButtonStyle.primary, emoji="📊", row=3,
        )
        self._view_button.callback = self.btn_view_settings
        self.add_item(self._view_button)

        self._reward_mode_button = discord.ui.Button(
            label=t("setup.level.reward_mode_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="🔁", row=3,
        )
        self._reward_mode_button.callback = self.btn_reward_mode
        self.add_item(self._reward_mode_button)

    async def update_save_button(self, interaction: discord.Interaction):
        if self.channel_id:
            self._save_button.disabled = False
            self._save_button.style = discord.ButtonStyle.success
        await interaction.response.edit_message(view=self)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        await self.bot.db.execute(
            "INSERT INTO level_settings (guild_id, level_channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET level_channel_id=excluded.level_channel_id",
            str(interaction.guild.id), self.channel_id
        )
        if self.ignored_channels:
            await self.bot.db.execute("DELETE FROM level_ignores WHERE guild_id=?", str(interaction.guild.id))
            for c_id in self.ignored_channels:
                await self.bot.db.execute("INSERT OR IGNORE INTO level_ignores (guild_id, channel_id) VALUES (?, ?)", str(interaction.guild.id), c_id)

        embed = discord.Embed(
            title=t("setup.level.saved_title", loc),
            description=t("setup.level.saved_body", loc, channel=self.channel_id, count=len(self.ignored_channels)),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        level_channel = await guild.create_text_channel(name=t("setup.level.channel_name", loc), reason="Level quick setup")

        await self.bot.db.execute(
            "INSERT INTO level_settings (guild_id, level_channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET level_channel_id=excluded.level_channel_id",
            str(guild.id), str(level_channel.id)
        )

        embed = discord.Embed(
            title=t("setup.level.saved_title", loc),
            description=t("setup.level.quick_done_body", loc),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute("DELETE FROM level_settings WHERE guild_id=?", guild_id)
            await self.bot.db.execute("DELETE FROM level_rewards WHERE guild_id=?", guild_id)
            await self.bot.db.execute("DELETE FROM level_reward_settings WHERE guild_id=?", guild_id)
            await self.bot.db.execute("DELETE FROM level_ignores WHERE guild_id=?", guild_id)
            embed = discord.Embed(
                title=t("setup.level.reset_done_title", loc),
                description=t("setup.level.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.level.reset_confirm_title",
            "setup.level.reset_confirm_body")

    async def btn_reward(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.edit_message(view=RewardRoleSelectView(self.bot, self, loc=loc))

    async def btn_reward_mode(self, interaction: discord.Interaction):
        """Toggle stack <-> sequential for this guild's level rewards.

        Permission is re-checked by ``_GuardedSetupView.interaction_check``
        on every click. DBs without the mode accessors fall back to a
        direct table read/write; a missing table reads as 'stack'.
        """
        loc = await _resolve_loc(self.bot, interaction)
        guild_id = str(interaction.guild.id)
        db = self.bot.db
        current = "stack"
        getter = getattr(db, "get_level_reward_mode", None)
        if getter is not None:
            try:
                value = await getter(guild_id)
                if value in ("stack", "sequential"):
                    current = value
            except Exception:
                log.exception("setup level reward-mode read failed: guild_id=%s", guild_id)
        new_mode = "sequential" if current == "stack" else "stack"
        try:
            setter = getattr(db, "set_level_reward_mode", None)
            if setter is not None:
                await setter(guild_id, new_mode)
            else:
                await db.execute("DELETE FROM level_reward_settings WHERE guild_id=?", guild_id)
                await db.execute(
                    "INSERT INTO level_reward_settings (guild_id, reward_mode) VALUES (?, ?)",
                    guild_id, new_mode,
                )
        except Exception:
            log.exception("setup level reward-mode write failed: guild_id=%s", guild_id)
            await interaction.response.send_message(
                t("setup.level.op_error", loc), ephemeral=True)
            return
        mode_label = t(f"setup.level.reward_mode_{new_mode}", loc)
        await interaction.response.send_message(
            t("setup.level.reward_mode_switched", loc, mode=mode_label), ephemeral=True)

    async def btn_mult(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.edit_message(view=MultiplierRoleSelectView(self.bot, self, loc=loc))

    async def btn_view_settings(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        ignores = await self.bot.db.fetchall("SELECT channel_id FROM level_ignores WHERE guild_id=?", str(interaction.guild.id))
        rewards = await self.bot.db.fetchall("SELECT level, role_id FROM level_rewards WHERE guild_id=? ORDER BY level ASC", str(interaction.guild.id))
        mults = await self.bot.db.fetchall("SELECT role_id, multiplier FROM level_multipliers WHERE guild_id=?", str(interaction.guild.id))

        desc = t("setup.level.blocked_channels_label", loc)
        desc += ", ".join([f"<#{r['channel_id']}>" for r in ignores]) if ignores else t("setup.level.none_word", loc)

        desc += "\n\n" + t("setup.level.rewards_label", loc)
        if rewards:
            desc += "\n".join([t("setup.level.reward_line", loc, level=r['level'], role_id=r['role_id']) for r in rewards])
        else:
            desc += t("setup.level.none_word", loc)

        _mode = "stack"
        _get_mode = getattr(self.bot.db, "get_level_reward_mode", None)
        if _get_mode is not None:
            try:
                _value = await _get_mode(str(interaction.guild.id))
                if _value in ("stack", "sequential"):
                    _mode = _value
            except Exception:
                log.exception("setup level view reward-mode read failed: guild_id=%s", interaction.guild.id)
        desc += "\n\n" + t("setup.level.reward_mode_current", loc, mode=t(f"setup.level.reward_mode_{_mode}", loc))

        desc += "\n\n" + t("setup.level.mults_label", loc)
        if mults:
            desc += "\n".join([t("setup.level.mult_line", loc, role_id=r['role_id'], mult=r['multiplier']) for r in mults])
        else:
            desc += t("setup.level.none_word", loc)

        embed = discord.Embed(title=t("setup.level.settings_title", loc), description=desc, color=discord.Color.blue())
        await interaction.followup.send(embed=embed, ephemeral=True)


class LevelDetailedSettingsDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.common.web_dashboard_option_label", loc), description=t("setup.common.web_dashboard_option_desc", loc), emoji="🌐", value="web"),
        ]
        super().__init__(placeholder=t("setup.level.detailed_placeholder", loc), min_values=1, max_values=1, options=options, row=2)
        self.bot = bot
        self.loc = loc

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        embed = discord.Embed(
            title=t("setup.common.web_dashboard_title", loc),
            description=t("setup.level.web_desc", loc),
            color=discord.Color.blurple()
        )
        await interaction.edit_original_response(embed=embed, view=None)


class FormWizardState:
    def __init__(self, guild_id: str):
        self.guild_id = guild_id
        self.form_id = ""
        self.title = ""
        self.form_type = 1
        self.channel_id = None
        self.action_target = None
        self.auto_approve = 0
        self.roles = []
        self.questions = []

class FormQuestionsModal(discord.ui.Modal):
    def __init__(self, state: FormWizardState, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.form.questions_title", loc))
        self.state = state
        self.bot = bot
        self.loc = loc

        self.q1 = discord.ui.TextInput(label=t("setup.form.question_required_label", loc, n=1), required=True, placeholder=t("setup.form.question_placeholder", loc), max_length=100)
        self.add_item(self.q1)
        self.q2 = discord.ui.TextInput(label=t("setup.form.question_optional_label", loc, n=2), required=False, max_length=100)
        self.add_item(self.q2)
        self.q3 = discord.ui.TextInput(label=t("setup.form.question_optional_label", loc, n=3), required=False, max_length=100)
        self.add_item(self.q3)
        self.q4 = discord.ui.TextInput(label=t("setup.form.question_optional_label", loc, n=4), required=False, max_length=100)
        self.add_item(self.q4)
        self.q5 = discord.ui.TextInput(label=t("setup.form.question_optional_label", loc, n=5), required=False, max_length=100)
        self.add_item(self.q5)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        import json
        questions = [self.q1.value]
        if self.q2.value: questions.append(self.q2.value)
        if self.q3.value: questions.append(self.q3.value)
        if self.q4.value: questions.append(self.q4.value)
        if self.q5.value: questions.append(self.q5.value)

        self.state.questions = questions
        roles_json = json.dumps(self.state.roles)
        await interaction.response.defer(ephemeral=True)

        try:
            # Main form settings
            await self.bot.db.execute(
                """INSERT INTO custom_forms
                (form_id, guild_id, title, form_type, channel_id, action_target, auto_approve)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(form_id, guild_id) DO UPDATE SET
                title=excluded.title, form_type=excluded.form_type, channel_id=excluded.channel_id,
                action_target=excluded.action_target, auto_approve=excluded.auto_approve""",
                self.state.form_id, self.state.guild_id, self.state.title, self.state.form_type,
                self.state.channel_id, self.state.action_target, self.state.auto_approve
            )

            # Clear existing questions and add the new ones
            await self.bot.db.execute("DELETE FROM form_questions WHERE guild_id=? AND form_id=?", self.state.guild_id, self.state.form_id)
            for q in self.state.questions:
                await self.bot.db.execute("INSERT INTO form_questions (guild_id, form_id, question_text) VALUES (?, ?, ?)", self.state.guild_id, self.state.form_id, q)

            # Role forms: roles are stored as a JSON string in action_target
            # (there is no separate form_roles table; the web panel API reads
            # roles from the form JSON as well).
            if self.state.form_type == 2:
                await self.bot.db.execute("UPDATE custom_forms SET action_target=? WHERE guild_id=? AND form_id=?", roles_json, self.state.guild_id, self.state.form_id)

            embed = discord.Embed(
                title=t("setup.form.created_title", loc),
                description=t("setup.form.created_body", loc, title=self.state.title, form_id=self.state.form_id),
                color=discord.Color.green()
            )
            await interaction.edit_original_response(embed=embed, view=FormSummonView(self.state.form_id, self.state.title, self.bot, loc=loc))
        except Exception:
            log.exception("FormQuestionsModal: form save failed")
            await interaction.followup.send(t("setup.form.save_error", loc), ephemeral=True)


class FormSummonView(_GuardedSetupView):
    def __init__(self, form_id: str, title: str, bot: commands.Bot, loc=None):
        super().__init__(timeout=120)
        self.form_id = form_id
        self.title_text = title
        self.bot = bot
        self.loc = _initial_loc(loc)

        select = discord.ui.ChannelSelect(
            channel_types=[discord.ChannelType.text],
            placeholder=t("setup.form.summon_placeholder", self.loc),
            min_values=1, max_values=1
        )
        select.callback = self.summon_callback
        self.add_item(select)

    async def summon_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        target_channel_id = str(interaction.data["values"][0])
        await interaction.response.defer()

        import json
        import uuid
        action_id = str(uuid.uuid4())
        payload = json.dumps({"form_id": self.form_id, "target_channel_id": target_channel_id})

        try:
            await self.bot.db.execute(
                "INSERT INTO web_actions (action_id, guild_id, action_type, payload, status) VALUES (?, ?, ?, ?, ?)",
                action_id, str(interaction.guild.id), "summon_form", payload, "pending"
            )
            embed = discord.Embed(
                title=t("setup.form.sending_title", loc),
                description=t("setup.form.sending_body", loc, title=self.title_text, channel=target_channel_id),
                color=discord.Color.green()
            )
            await interaction.edit_original_response(embed=embed, view=None)
        except Exception:
            log.exception("FormSummonView: summon failed")
            await interaction.edit_original_response(content=t("setup.form.send_error", loc), view=None)


class FormStep3View(_GuardedSetupView):
    def __init__(self, state: FormWizardState, bot: commands.Bot, loc=None):
        super().__init__(timeout=300)
        self.state = state
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.update_components()

    def update_components(self):
        self.clear_items()
        loc = self.loc

        log_select = discord.ui.ChannelSelect(
            channel_types=[discord.ChannelType.text],
            placeholder=t("setup.form.log_placeholder", loc),
            min_values=1, max_values=1, row=0
        )
        log_select.callback = self.log_channel_callback
        self.add_item(log_select)

        if self.state.form_type == 4:
            pub_select = discord.ui.ChannelSelect(
                channel_types=[discord.ChannelType.text],
                placeholder=t("setup.form.pub_placeholder", loc),
                min_values=1, max_values=1, row=1
            )
            pub_select.callback = self.pub_channel_callback
            self.add_item(pub_select)

            btn_label = t("setup.form.autoapprove_on" if self.state.auto_approve else "setup.form.autoapprove_off", loc)
            btn_style = discord.ButtonStyle.success if self.state.auto_approve else discord.ButtonStyle.danger
            auto_btn = discord.ui.Button(label=btn_label, style=btn_style, row=3)
            auto_btn.callback = self.toggle_auto_approve
            self.add_item(auto_btn)

        elif self.state.form_type == 2:
            role_select = discord.ui.RoleSelect(
                placeholder=t("setup.form.roles_placeholder", loc),
                min_values=1, max_values=25, row=1
            )
            role_select.callback = self.role_callback
            self.add_item(role_select)

            btn_label = t("setup.form.autorole_on" if self.state.auto_approve else "setup.form.autorole_off", loc)
            btn_style = discord.ButtonStyle.success if self.state.auto_approve else discord.ButtonStyle.danger
            auto_btn = discord.ui.Button(label=btn_label, style=btn_style, row=3)
            auto_btn.callback = self.toggle_auto_approve
            self.add_item(auto_btn)

        next_btn = discord.ui.Button(label=t("setup.form.next_btn", loc), style=discord.ButtonStyle.primary, row=4)
        next_btn.callback = self.next_step
        self.add_item(next_btn)

    async def log_channel_callback(self, interaction: discord.Interaction):
        self.state.channel_id = str(interaction.data["values"][0])
        await interaction.response.defer()

    async def pub_channel_callback(self, interaction: discord.Interaction):
        self.state.action_target = str(interaction.data["values"][0])
        await interaction.response.defer()

    async def role_callback(self, interaction: discord.Interaction):
        self.state.roles = [str(r) for r in interaction.data["values"]]
        await interaction.response.defer()

    async def toggle_auto_approve(self, interaction: discord.Interaction):
        self.state.auto_approve = 0 if self.state.auto_approve == 1 else 1
        self.update_components()
        await interaction.response.edit_message(view=self)

    async def next_step(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        if not self.state.channel_id:
            return await interaction.response.send_message(t("setup.form.need_log_channel", loc), ephemeral=True)
        if self.state.form_type == 4 and not self.state.action_target:
            return await interaction.response.send_message(t("setup.form.need_pub_channel", loc), ephemeral=True)
        if self.state.form_type == 2 and not self.state.roles:
            return await interaction.response.send_message(t("setup.form.need_role", loc), ephemeral=True)

        modal = FormQuestionsModal(self.state, self.bot, loc=loc)
        await interaction.response.send_modal(modal)


class FormTypeSelectView(_GuardedSetupView):
    def __init__(self, state: FormWizardState, bot: commands.Bot, loc=None):
        super().__init__(timeout=300)
        self.state = state
        self.bot = bot
        loc = _initial_loc(loc)
        self.loc = loc

        options = [
            discord.SelectOption(label=t("setup.form.type_opt_standard_label", loc), description=t("setup.form.type_opt_standard_desc", loc), emoji="📝", value="1"),
            discord.SelectOption(label=t("setup.form.type_opt_role_label", loc), description=t("setup.form.type_opt_role_desc", loc), emoji="🎭", value="2"),
            discord.SelectOption(label=t("setup.form.type_opt_auto_label", loc), description=t("setup.form.type_opt_auto_desc", loc), emoji="📢", value="4"),
        ]
        select = discord.ui.Select(placeholder=t("setup.form.type_placeholder", loc), min_values=1, max_values=1, options=options)
        select.callback = self.select_callback
        self.add_item(select)

    async def select_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        self.state.form_type = int(interaction.data["values"][0])

        embed = discord.Embed(
            title=t("setup.form.step3_title", loc),
            description=t("setup.form.step3_desc", loc),
            color=discord.Color.gold()
        )
        await interaction.response.edit_message(embed=embed, view=FormStep3View(self.state, self.bot, loc=loc))


class FormInitModal(discord.ui.Modal):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.form.step1_title", loc))
        self.bot = bot
        self.loc = loc
        self.form_id = discord.ui.TextInput(label=t("setup.form.form_id_label", loc), placeholder=t("setup.form.form_id_placeholder", loc), max_length=50)
        self.add_item(self.form_id)

        self.title_input = discord.ui.TextInput(label=t("setup.form.form_title_label", loc), placeholder=t("setup.form.form_title_placeholder", loc), max_length=100)
        self.add_item(self.title_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        state = FormWizardState(str(interaction.guild.id))
        state.form_id = self.form_id.value.replace(" ", "-").lower()
        state.title = self.title_input.value

        embed = discord.Embed(
            title=t("setup.form.step2_title", loc),
            description=t("setup.form.step2_body", loc, form_id=state.form_id, title=state.title),
            color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed, view=FormTypeSelectView(state, self.bot, loc=loc), ephemeral=True)


class FormSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.add_item(FormDetailedSettingsDropdown(bot, loc=self.loc))

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.success, emoji="✨", row=1,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

        self._custom_button = discord.ui.Button(
            label=t("setup.form.custom_btn", self.loc),
            style=discord.ButtonStyle.primary, emoji="🛠️", row=1,
        )
        self._custom_button.callback = self.custom_form_setup
        self.add_item(self._custom_button)

        self.reset_setup = discord.ui.Button(
            label=t("setup.form.factory_btn", self.loc),
            style=discord.ButtonStyle.danger, emoji="🗑️", row=1,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        category = await guild.create_category(t("setup.form.category_name", loc), reason="Form quick setup")
        log_channel = await guild.create_text_channel(name=t("setup.form.log_channel_name", loc), category=category)

        form_id = "yetkili-alim-1"
        await self.bot.db.execute(
            "INSERT OR REPLACE INTO custom_forms (form_id, guild_id, title, channel_id, form_type, auto_approve) VALUES (?, ?, ?, ?, ?, ?)",
            form_id, str(guild.id), t("setup.form.quick_form_title", loc), str(log_channel.id), 1, 1
        )

        embed = discord.Embed(
            title=t("setup.form.quick_done_title", loc),
            description=t("setup.form.quick_done_body", loc, mention=log_channel.mention),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def custom_form_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        modal = FormInitModal(self.bot, loc=loc)
        await interaction.response.send_modal(modal)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute("DELETE FROM custom_forms WHERE guild_id=?", guild_id)
            embed = discord.Embed(
                title=t("setup.form.reset_done_title", loc),
                description=t("setup.form.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.form.reset_confirm_title",
            "setup.form.reset_confirm_body")


class FormDetailedSettingsDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.common.web_dashboard_option_label", loc), description=t("setup.common.web_dashboard_option_desc", loc), emoji="🌐", value="web"),
        ]
        super().__init__(placeholder=t("setup.form.detailed_placeholder", loc), min_values=1, max_values=1, options=options, row=2)
        self.bot = bot
        self.loc = loc

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        embed = discord.Embed(
            title=t("setup.common.web_dashboard_title", loc),
            description=t("setup.form.web_desc", loc),
            color=discord.Color.blurple()
        )
        await interaction.edit_original_response(embed=embed, view=None)


class SuggestionChannelSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'SuggestionSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.suggestion.placeholder", loc),
            channel_types=[discord.ChannelType.text],
            min_values=1, max_values=1, row=0
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.channel_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class SuggestionSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.channel_id: str | None = None

        self.add_item(SuggestionChannelSelect(self))

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=1, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.primary, emoji="✨", row=1,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

        self.reset_setup = discord.ui.Button(
            label="🗑️", style=discord.ButtonStyle.danger, emoji="🗑️", row=1,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

    async def update_save_button(self, interaction: discord.Interaction):
        if self.channel_id:
            self._save_button.disabled = False
            self._save_button.style = discord.ButtonStyle.success
        await interaction.response.edit_message(view=self)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        if self.channel_id:
            await self.bot.db.execute(
                "INSERT INTO suggestion_config (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
                str(interaction.guild.id), self.channel_id
            )
            embed = discord.Embed(
                title=t("setup.suggestion.saved_title", loc),
                description=t("setup.suggestion.saved_body", loc, channel=self.channel_id),
                color=discord.Color.green()
            )
            await interaction.edit_original_response(embed=embed, view=None)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        channel = await guild.create_text_channel(name=t("setup.suggestion.channel_name", loc), reason="Suggestion quick setup")

        await self.bot.db.execute(
            "INSERT INTO suggestion_config (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
            str(guild.id), str(channel.id)
        )

        embed = discord.Embed(
            title=t("setup.suggestion.saved_title", loc),
            description=t("setup.suggestion.quick_done_body", loc, mention=channel.mention),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute("DELETE FROM suggestion_config WHERE guild_id=?", guild_id)
            embed = discord.Embed(
                title=t("setup.suggestion.reset_done_title", loc),
                description=t("setup.suggestion.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.suggestion.reset_confirm_title",
            "setup.suggestion.reset_confirm_body")


class AutoModDetailedSettingsDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.automod.opt_profanity", loc), emoji="🤬", value="profanity"),
            discord.SelectOption(label=t("setup.automod.opt_link", loc), emoji="🔗", value="link"),
            discord.SelectOption(label=t("setup.automod.opt_spam", loc), emoji="🛡️", value="spam"),
        ]
        super().__init__(placeholder=t("setup.automod.detailed_placeholder", loc), min_values=1, max_values=1, options=options, row=2)
        self.bot = bot
        self.loc = loc

    def _update_automod_status(self, guild_id: str, key: str, status: bool):
        from core.utils import json_load, json_save
        from pathlib import Path
        db_file = Path("Data/automod.json")
        data = json_load(db_file)

        if key not in data:
            data[key] = {}

        data[key][guild_id] = status
        json_save(db_file, data)

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild_id = str(interaction.guild.id)
        selected = self.values[0]

        from core.utils import json_load
        from pathlib import Path
        db_file = Path("Data/automod.json")
        data = json_load(db_file)

        # Determine current status to toggle
        target_key = ""
        protection_key = "setup.automod.opt_profanity"
        if selected == "profanity":
            target_key = "antiprofanity"
        elif selected == "link":
            target_key = "antilink"
            protection_key = "setup.automod.opt_link"
        elif selected == "spam":
            target_key = "antispam"
            protection_key = "setup.automod.opt_spam"

        current_status = False
        if target_key in data and guild_id in data[target_key]:
            current_status = data[target_key][guild_id]

        new_status = not current_status
        self._update_automod_status(guild_id, target_key, new_status)

        status_text = t("setup.automod.status_on" if new_status else "setup.automod.status_off", loc)

        embed = discord.Embed(
            title=t("setup.automod.detail_title", loc),
            description=t("setup.automod.detail_body", loc, protection=t(protection_key, loc), status=status_text),
            color=discord.Color.green() if new_status else discord.Color.red()
        )
        await interaction.edit_original_response(embed=embed, view=None)


class AutoModLogSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: 'AutoModSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.automod.log_placeholder", loc),
            channel_types=[discord.ChannelType.text],
            min_values=1, max_values=1, row=0
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.log_channel_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class AutoModWhitelistRoleSelect(discord.ui.RoleSelect):
    def __init__(self, parent_view: 'AutoModSetupView'):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.automod.whitelist_placeholder", loc),
            min_values=1, max_values=1, row=1
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.whitelist_role_id = str(self.values[0].id)
        await self.parent_view.update_save_button(interaction)


class AutoModSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.log_channel_id: str | None = None
        self.whitelist_role_id: str | None = None

        self.add_item(AutoModLogSelect(self))
        self.add_item(AutoModWhitelistRoleSelect(self))
        self.add_item(AutoModDetailedSettingsDropdown(bot, loc=self.loc))

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=3, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self._quick_button = discord.ui.Button(
            label=t("setup.automod.max_btn", self.loc),
            style=discord.ButtonStyle.primary, emoji="✨", row=3,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

        self.reset_setup = discord.ui.Button(
            label="🗑️", style=discord.ButtonStyle.danger, emoji="🗑️", row=3,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

    async def update_save_button(self, interaction: discord.Interaction):
        if self.log_channel_id or self.whitelist_role_id:
            self._save_button.disabled = False
            self._save_button.style = discord.ButtonStyle.success
        await interaction.response.edit_message(view=self)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild_id = str(interaction.guild.id)

        from core.utils import json_load, json_save
        from pathlib import Path
        db_file = Path("Data/automod.json")
        data = json_load(db_file)

        if self.log_channel_id:
            data.setdefault("log_channels", {})[guild_id] = self.log_channel_id
        if self.whitelist_role_id:
            data.setdefault("ignored_roles", {})[guild_id] = self.whitelist_role_id

        json_save(db_file, data)

        desc = t("setup.automod.saved_body_base", loc)
        if self.log_channel_id:
            desc += "\n" + t("setup.automod.saved_log_line", loc, channel=self.log_channel_id)
        if self.whitelist_role_id:
            desc += "\n" + t("setup.automod.saved_whitelist_line", loc, role=self.whitelist_role_id)

        embed = discord.Embed(
            title=t("setup.automod.saved_title", loc),
            description=desc,
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild_id = str(interaction.guild.id)

        from core.utils import json_load, json_save
        from pathlib import Path
        db_file = Path("Data/automod.json")
        data = json_load(db_file)

        for k in ["antilink", "antispam", "antiprofanity"]:
            if k not in data:
                data[k] = {}
            data[k][guild_id] = True

        json_save(db_file, data)

        embed = discord.Embed(
            title=t("setup.automod.max_done_title", loc),
            description=t("setup.automod.max_done_body", loc),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            from core.utils import json_load, json_save
            from pathlib import Path
            db_file = Path("Data/automod.json")
            data = json_load(db_file)

            for k in ["antilink", "antispam", "antiprofanity", "log_channels", "ignored_roles", "punishments", "ladders", "ladder_counts"]:
                if k in data and guild_id in data[k]:
                    del data[k][guild_id]

            json_save(db_file, data)

            embed = discord.Embed(
                title=t("setup.automod.reset_done_title", loc),
                description=t("setup.automod.reset_done_body", loc),
                color=discord.Color.red()
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.automod.reset_confirm_title",
            "setup.automod.reset_confirm_body")


class ForumSetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.add_item(ForumDetailedSettingsDropdown(bot, loc=self.loc))

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.success, emoji="✨", row=1,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        forum_channel = await guild.create_forum_channel(name=t("setup.forum.channel_name", loc), reason="Forum quick setup")

        embed = discord.Embed(
            title=t("setup.forum.quick_done_title", loc),
            description=t("setup.forum.quick_done_body", loc, mention=forum_channel.mention),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)


class ForumDetailedSettingsDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.common.web_dashboard_option_label", loc), description=t("setup.common.web_dashboard_option_desc", loc), emoji="🌐", value="web"),
        ]
        super().__init__(placeholder=t("setup.forum.detailed_placeholder", loc), min_values=1, max_values=1, options=options, row=2)
        self.bot = bot
        self.loc = loc

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        embed = discord.Embed(
            title=t("setup.common.web_dashboard_title", loc),
            description=t("setup.forum.web_desc", loc),
            color=discord.Color.blurple()
        )
        await interaction.edit_original_response(embed=embed, view=None)


class GiveawaySetupView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.add_item(GiveawayDetailedSettingsDropdown(bot, loc=self.loc))

        self._quick_button = discord.ui.Button(
            label=t("setup.common.quick_setup", self.loc),
            style=discord.ButtonStyle.success, emoji="✨", row=1,
        )
        self._quick_button.callback = self.quick_setup
        self.add_item(self._quick_button)

    async def quick_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild = interaction.guild

        channel = await guild.create_text_channel(name=t("setup.giveaway.channel_name", loc), reason="Giveaway quick setup")

        embed = discord.Embed(
            title=t("setup.giveaway.quick_done_title", loc),
            description=t("setup.giveaway.quick_done_body", loc, mention=channel.mention),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)


class GiveawayDetailedSettingsDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.common.web_dashboard_option_label", loc), description=t("setup.common.web_dashboard_option_desc", loc), emoji="🌐", value="web"),
        ]
        super().__init__(placeholder=t("setup.giveaway.detailed_placeholder", loc), min_values=1, max_values=1, options=options, row=2)
        self.bot = bot
        self.loc = loc

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        embed = discord.Embed(
            title=t("setup.common.web_dashboard_title", loc),
            description=t("setup.giveaway.web_desc", loc),
            color=discord.Color.blurple()
        )
        await interaction.edit_original_response(embed=embed, view=None)


async def _fetch_guild_locale(db, guild_id):
    """Read the guild default locale; None on error/unknown (never raises)."""
    try:
        getter = getattr(db, "get_guild_locale", None)
        if getter is not None:
            return await getter(str(guild_id))
    except Exception:
        pass
    try:
        row = await db.fetchone(
            "SELECT default_locale FROM guild_preferences WHERE guild_id=?",
            str(guild_id),
        )
    except Exception:
        return None
    if row is None:
        return None
    try:
        return row["default_locale"]
    except (KeyError, IndexError, TypeError):
        try:
            return row[0]
        except (IndexError, TypeError):
            return None


# --- Setup main-menu system status summary (F12/E7a) ------------------------
# Each system is judged from its own stored evidence: a filled settings
# row/channel in the DB (see the matching *SetupView save/quick paths),
# the JSON stores automod/giveaway already use, a forum channel in the
# guild (forum setup stores nothing), or the guild locale row. A check
# that cannot be answered (DB/JSON error) reports None ("unknown")
# instead of a false "not installed"; one failing system never breaks
# the others or the menu itself.

_SYSTEM_STATUS_ORDER = (
    "log", "ticket", "voice", "level", "form",
    "suggestion", "automod", "forum", "giveaway", "language",
    "welcome",
)


def _row_value(row, key):
    if row is None:
        return None
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        pass
    return getattr(row, key, None)


def _row_items(row):
    if row is None:
        return {}
    try:
        return {k: row[k] for k in row.keys()}
    except Exception:
        pass
    try:
        return dict(row)
    except Exception:
        return {}


async def _system_status_from_row(db, sql, guild_id, predicate):
    """True/False from one guild settings row; None when unanswerable."""
    try:
        fetchone = getattr(db, "fetchone", None)
        if fetchone is None:
            return None
        row = await fetchone(sql, str(guild_id))
    except Exception:
        log.warning("setup status check failed for query: %s", sql, exc_info=True)
        return None
    if row is None:
        return False
    try:
        return bool(predicate(row))
    except Exception:
        log.warning("setup status check could not read row for query: %s", sql, exc_info=True)
        return None


def _automod_status(guild_id):
    """AutoMod evidence lives in Data/automod.json, not the DB."""
    try:
        from core.utils import json_load
        from pathlib import Path

        data = json_load(Path("Data/automod.json"))
    except Exception:
        log.warning("setup automod status check failed", exc_info=True)
        return None
    if not isinstance(data, dict):
        return None
    return any(
        isinstance(data.get(key), dict) and bool(data[key].get(str(guild_id)))
        for key in ("antilink", "antispam", "antiprofanity", "log_channels", "ignored_roles")
    )


def _forum_status(guild):
    """Forum setup stores nothing; its evidence is a forum channel."""
    channels = getattr(guild, "channels", None)
    if channels is None:
        return None
    try:
        for channel in channels:
            if isinstance(channel, discord.ForumChannel) or (
                getattr(channel, "type", None) == discord.ChannelType.forum
            ):
                return True
    except TypeError:
        return None
    return False


def _giveaway_status(guild_id, guild):
    """Giveaway evidence: a stored giveaway for the guild, or the
    channel quick-setup creates (it writes no DB/JSON row)."""
    checked = False
    try:
        from core.utils import json_load
        from pathlib import Path

        data = json_load(Path("Data/giveaways.json"))
        if isinstance(data, dict):
            checked = True
            for key in ("active", "history"):
                for entry in data.get(key) or []:
                    if isinstance(entry, dict) and str(entry.get("guild_id")) == str(guild_id):
                        return True
    except Exception:
        log.warning("setup giveaway status check failed", exc_info=True)
    channels = getattr(guild, "channels", None)
    if channels is not None:
        checked = True
        try:
            # Quick setup names the channel in the guild locale, so accept
            # the name in every supported locale (legacy TR included).
            known_names = {t("setup.giveaway.channel_name", one) for one in SUPPORTED_LOCALES}
            if any(getattr(c, "name", None) in known_names for c in channels):
                return True
        except TypeError:
            pass
    return False if checked else None


async def _fetch_system_status(bot, guild_id, guild=None):
    """Map of system key -> True (installed) / False / None (unknown)."""
    if guild_id is None:
        guild_id = getattr(guild, "id", None)
    if guild_id is None:
        return {key: None for key in _SYSTEM_STATUS_ORDER}
    guild_id = str(guild_id)
    db = getattr(bot, "db", None) if bot is not None else None

    status = {}
    status["log"] = await _system_status_from_row(
        db,
        "SELECT * FROM log_settings WHERE guild_id=?",
        guild_id,
        lambda r: any(
            value for col, value in _row_items(r).items() if str(col).endswith("_channel")
        ),
    )
    status["ticket"] = await _system_status_from_row(
        db,
        "SELECT category_id, log_channel_id, support_role_id FROM ticket_settings WHERE guild_id=?",
        guild_id,
        lambda r: any(_row_value(r, c) for c in ("category_id", "log_channel_id", "support_role_id")),
    )
    status["voice"] = await _system_status_from_row(
        db,
        "SELECT hub_id, category_id FROM private_voice_hubs WHERE guild_id=?",
        guild_id,
        lambda r: bool(_row_value(r, "hub_id") or _row_value(r, "category_id")),
    )
    status["level"] = await _system_status_from_row(
        db,
        "SELECT level_channel_id FROM level_settings WHERE guild_id=?",
        guild_id,
        lambda r: bool(_row_value(r, "level_channel_id")),
    )
    status["form"] = await _system_status_from_row(
        db,
        "SELECT form_id FROM custom_forms WHERE guild_id=?",
        guild_id,
        lambda r: True,
    )
    status["suggestion"] = await _system_status_from_row(
        db,
        "SELECT channel_id FROM suggestion_config WHERE guild_id=?",
        guild_id,
        lambda r: bool(_row_value(r, "channel_id")),
    )
    if db is None or (
        getattr(db, "fetchone", None) is None and getattr(db, "get_guild_locale", None) is None
    ):
        status["language"] = None
    else:
        status["language"] = bool(await _fetch_guild_locale(db, guild_id))
    status["automod"] = _automod_status(guild_id)
    status["forum"] = _forum_status(guild)
    status["giveaway"] = _giveaway_status(guild_id, guild)
    # Welcome: a saved row counts even when both fields are NULL — the
    # "automatic channel + default message" choice saves exactly that.
    # No row (never saved, or reset) is the only "not installed" signal.
    status["welcome"] = await _system_status_from_row(
        db,
        "SELECT welcome_channel_id, welcome_message FROM welcome_settings WHERE guild_id=?",
        guild_id,
        lambda r: True,
    )
    return status


def _format_system_status(status, loc):
    lines = [t("setup.main.status_title", loc), ""]
    for key in _SYSTEM_STATUS_ORDER:
        label = t(f"setup.main.opt_{key}_label", loc)
        state = status.get(key)
        if state is True:
            word = t("setup.main.status_installed", loc)
        elif state is False:
            word = t("setup.main.status_not_installed", loc)
        else:
            word = t("setup.main.status_unknown", loc)
        lines.append(f"- {label}: {word}")
    return "\n".join(lines)


async def _build_main_menu_embed(bot, loc, guild_id, guild=None):
    """Main setup embed with the per-system installed summary (F12)."""
    status = await _fetch_system_status(bot, guild_id, guild=guild)
    return discord.Embed(
        title=t("setup.common.main_title", loc),
        description=(
            t("setup.common.main_desc", loc)
            + "\n\n"
            + t("setup.common.web_panel_hint", loc)
            + "\n\n"
            + _format_system_status(status, loc)
        ),
        color=discord.Color.blurple(),
    )



LANGUAGE_ENDONYMS = {"tr": "Türkçe", "en": "English"}


class LanguageSelect(discord.ui.Select):
    def __init__(self, parent_view: "LanguageSetupView"):
        # Option labels stay endonyms in both locales by design.
        loc = _initial_loc(getattr(parent_view, "loc", None))
        options = [
            discord.SelectOption(label="English", description=t("setup.language.opt_en_desc", loc), emoji="🇬🇧", value="en"),
            discord.SelectOption(label="Türkçe", description=t("setup.language.opt_tr_desc", loc), emoji="🇹🇷", value="tr"),
        ]
        super().__init__(
            placeholder=t("setup.language.placeholder", loc),
            min_values=1, max_values=1, options=options, row=0,
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        await self.parent_view.language_callback(interaction)


class LanguageSetupView(_GuardedSetupView):
    """Guild default language panel (persistent, LogToggleView pattern).

    Security: on top of _GuardedSetupView.interaction_check, the callback
    re-checks permission itself (evaluate_kumiho_permissions
    "setup"/"owner" or administrator) — a single-click write from a public
    panel message cannot happen through an unauthorized click.

    The panel copy follows the view's locale (``self.loc``) like the other
    setup panels; only option labels stay endonyms in both locales.
    """

    def __init__(self, bot: commands.Bot, active_locale: str | None = None, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.active_locale = normalize_locale(active_locale) if active_locale else None
        self.loc = normalize_locale(loc or active_locale) if (loc or active_locale) else "en"
        self.add_item(LanguageSelect(self))

        back_btn = discord.ui.Button(label=t("setup.common.back_main", self.loc), style=discord.ButtonStyle.secondary, row=1)
        back_btn.callback = self.back_callback
        self.add_item(back_btn)

    def build_embed(self) -> discord.Embed:
        loc = self.loc
        active_text = LANGUAGE_ENDONYMS.get(self.active_locale or "en", self.active_locale or "en")
        if self.active_locale:
            active_line = t("setup.language.active_line_set", loc, name=active_text, code=self.active_locale)
        else:
            active_line = t("setup.language.active_line_unset", loc)
        return discord.Embed(
            title=t("setup.language.title", loc),
            description=(
                t("setup.language.body", loc)
                + f"\n\n{active_line}\n\n"
                + t("setup.language.reset_note", loc)
                + "\n\n"
                + t("setup.common.web_panel_hint", loc)
            ),
            color=discord.Color.blurple(),
        )

    async def language_callback(self, interaction: discord.Interaction):
        # Second permission check (defense in depth, on top of interaction_check).
        if not await _setup_interaction_allowed(interaction):
            loc = await _resolve_loc(self.bot, interaction)
            return await interaction.response.send_message(
                panel_denial_text("setup.common.access_denied", loc, required_key="errors.panel_required_admin_role"), ephemeral=True
            )
        await interaction.response.defer()
        loc = await _resolve_loc(self.bot, interaction)
        try:
            value = str(interaction.data["values"][0])
        except (KeyError, IndexError, TypeError):
            return await interaction.followup.send(
                t("setup.language.invalid_value", loc), ephemeral=True
            )
        if value not in ("en", "tr"):
            return await interaction.followup.send(
                t("setup.language.invalid_value", loc), ephemeral=True
            )
        guild_id = str(interaction.guild.id)
        old_locale = await _fetch_guild_locale(self.bot.db, guild_id)

        from core import i18n_store

        code = await i18n_store.set_guild_locale(self.bot.db, guild_id, value)

        # Audit: best-effort to the mod log channel (silent when absent/failing).
        try:
            from Commands.administration.language import send_guild_locale_audit

            await send_guild_locale_audit(
                self.bot, interaction.guild, interaction.user, old_locale, code, locale=loc
            )
        except Exception:
            log.warning("setup language-change audit log could not be sent", exc_info=True)

        new_view = LanguageSetupView(self.bot, active_locale=code, loc=loc)
        await interaction.edit_original_response(
            embed=new_view.build_embed(), view=new_view
        )

    async def back_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        embed = await _build_main_menu_embed(
            self.bot, loc, getattr(interaction.guild, "id", None), guild=interaction.guild
        )
        await interaction.response.edit_message(embed=embed, view=SetupMainView(self.bot, loc=loc))


class WelcomeChannelSelect(discord.ui.ChannelSelect):
    def __init__(self, parent_view: "WelcomeSetupView"):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.welcome.channel_placeholder", loc),
            channel_types=[discord.ChannelType.text],
            min_values=1, max_values=1, row=0,
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.channel_id = str(self.values[0].id)
        self.parent_view.dirty = True
        await self.parent_view.refresh_panel(interaction)


class WelcomeMessageModal(discord.ui.Modal):
    """Custom welcome-text entry. Submitting empty clears the custom text
    (back to the default fixed text). Only updates panel state; the
    persistent save happens via the panel Save button (the pattern of
    the other setup views)."""

    def __init__(self, parent_view: "WelcomeSetupView", loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.welcome.modal_title", loc))
        self.parent_view = parent_view
        self.loc = loc
        self.message_input = discord.ui.TextInput(
            label=t("setup.welcome.modal_label", loc),
            style=discord.TextStyle.paragraph,
            placeholder=t("setup.welcome.modal_placeholder", loc),
            required=False,
            max_length=1000,
            default=(parent_view.custom_message or "")[:1000],
        )
        self.add_item(self.message_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(getattr(self.parent_view, "bot", None), interaction)
        self.parent_view.custom_message = self.message_input.value.strip() or None
        self.parent_view.dirty = True
        self.parent_view.update_save_button_state()
        await interaction.response.send_message(
            t("setup.welcome.text_ready", loc), ephemeral=True
        )


#: GAP G16: curated overridable keys are defined in one place.
from core.string_overrides import OVERRIDABLE_KEYS as _OVERRIDABLE_KEYS


class StringOverrideSelect(discord.ui.Select):
    """Key picker for the custom-texts sub-panel (curated keys only)."""

    def __init__(self, parent_view: "StringOverrideView"):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        options = [
            discord.SelectOption(
                label=t(label_key, loc), value=key, default=(key == parent_view.selected_key)
            )
            for key, label_key in _OVERRIDABLE_KEYS.items()
        ]
        super().__init__(
            placeholder=t("setup.welcome_override.select_placeholder", loc),
            options=options,
            min_values=1, max_values=1, row=0,
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.selected_key = self.values[0]
        await interaction.response.edit_message(
            embed=self.parent_view.build_embed(), view=self.parent_view
        )


class StringOverrideModal(discord.ui.Modal):
    """Edit one curated text. Submitting persists immediately for this
    guild (blank text resets the key to the default translation); the
    parent panel is refreshed when the modal interaction carries the
    panel message, otherwise the ephemeral reply confirms the save."""

    def __init__(self, parent_view: "StringOverrideView", loc=None):
        loc = _initial_loc(loc)
        super().__init__(title=t("setup.welcome_override.modal_title", loc))
        self.parent_view = parent_view
        self.loc = loc
        current = (parent_view.overrides or {}).get(parent_view.selected_key, "")
        self.text_input = discord.ui.TextInput(
            label=t("setup.welcome_override.modal_label", loc),
            style=discord.TextStyle.paragraph,
            placeholder=t("setup.welcome_override.modal_placeholder", loc),
            required=False,
            max_length=1000,
            default=current[:1000],
        )
        self.add_item(self.text_input)

    async def on_submit(self, interaction: discord.Interaction):
        loc = await _resolve_loc(getattr(self.parent_view, "bot", None), interaction)
        guild_id = str(interaction.guild.id)
        key = self.parent_view.selected_key
        text = self.text_input.value.strip()
        self.parent_view.overrides = await i18n_store.set_guild_string_override(
            self.parent_view.bot.db, guild_id, key, text
        )
        embed = discord.Embed(
            title=t("setup.welcome_override.saved_title", loc),
            description=t("setup.welcome_override.saved_body", loc),
            color=discord.Color.green(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        message = getattr(interaction, "message", None)
        if message is not None:
            try:
                await message.edit(
                    embed=self.parent_view.build_embed(), view=self.parent_view
                )
            except Exception:
                log.debug("string override panel refresh failed", exc_info=True)


class StringOverrideView(_GuardedSetupView):
    """GAP G16 sub-panel: view/edit/reset one curated welcome text."""

    def __init__(self, bot, loc=None, parent_view=None, overrides=None, selected_key=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.parent_view = parent_view
        self.overrides = dict(overrides or {})
        self.selected_key = selected_key or next(iter(_OVERRIDABLE_KEYS))
        self.add_item(StringOverrideSelect(self))

        self._edit_button = discord.ui.Button(
            label=t("setup.welcome_override.edit_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="✏️", row=1,
        )
        self._edit_button.callback = self.edit_text
        self.add_item(self._edit_button)

        self._reset_button = discord.ui.Button(
            label=t("setup.welcome_override.reset_btn", self.loc),
            style=discord.ButtonStyle.danger, emoji="🗑️", row=1,
        )
        self._reset_button.callback = self.reset_text
        self.add_item(self._reset_button)

        self._back_button = discord.ui.Button(
            label=t("setup.welcome_override.back_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="↩️", row=1,
        )
        self._back_button.callback = self.go_back
        self.add_item(self._back_button)

    def build_embed(self) -> discord.Embed:
        loc = self.loc
        key = self.selected_key
        label = t(_OVERRIDABLE_KEYS[key], loc)
        current = (self.overrides or {}).get(key)
        if current:
            body_line = t(
                "setup.welcome_override.panel_body_override", loc, text=current[:500]
            )
        else:
            body_line = t(
                "setup.welcome_override.panel_body_default", loc, text=t(key, loc)[:500]
            )
        return discord.Embed(
            title=t("setup.welcome_override.panel_title", loc),
            description=(
                f"{t('setup.welcome_override.panel_desc', loc)}\n\n"
                f"**{label}** (`{key}`)\n{body_line}"
            ),
            color=discord.Color.blurple(),
        )

    async def edit_text(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.send_modal(StringOverrideModal(self, loc=loc))

    async def reset_text(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        guild_id = str(interaction.guild.id)
        await i18n_store.delete_guild_string_override(
            self.bot.db, guild_id, self.selected_key
        )
        self.overrides = await i18n_store.get_guild_overrides(self.bot.db, guild_id)
        embed = discord.Embed(
            title=t("setup.welcome_override.reset_done_title", loc),
            description=t("setup.welcome_override.reset_done_body", loc),
            color=discord.Color.red(),
        )
        await interaction.response.edit_message(embed=self.build_embed(), view=self)
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def go_back(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        parent = self.parent_view
        if parent is None:
            await interaction.response.edit_message(embed=self.build_embed(), view=self)
            return
        welcome_view = WelcomeSetupView(
            self.bot,
            loc=loc,
            channel_id=getattr(parent, "channel_id", None),
            custom_message=getattr(parent, "custom_message", None),
        )
        welcome_view.dirty = bool(getattr(parent, "dirty", False))
        await interaction.response.edit_message(
            embed=welcome_view.build_embed(), view=welcome_view
        )
        self.stop()


class WelcomeSetupView(_GuardedSetupView):
    """System 11: Welcome — channel selection + custom text (F9/E15).

    The initial state comes from the guild setting (read in
    SetupDropdown). Save writes the current panel selection; Reset
    deletes the row and the flow returns to the default (fixed text /
    auto channel) behavior.
    """

    def __init__(self, bot: commands.Bot, loc=None, channel_id=None, custom_message=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.channel_id = str(channel_id) if channel_id not in (None, "") else None
        self.custom_message = (
            str(custom_message).strip() if custom_message and str(custom_message).strip() else None
        )
        self.dirty = False

        self.add_item(WelcomeChannelSelect(self))

        self._edit_button = discord.ui.Button(
            label=t("setup.welcome.edit_text_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="✏️", row=1,
        )
        self._edit_button.callback = self.edit_text
        self.add_item(self._edit_button)

        self._auto_button = discord.ui.Button(
            label=t("setup.welcome.auto_btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="🤖", row=1,
        )
        self._auto_button.callback = self.use_automatic_channel
        self.add_item(self._auto_button)

        self._override_button = discord.ui.Button(
            label=t("setup.welcome_override.btn", self.loc),
            style=discord.ButtonStyle.secondary, emoji="✏️", row=1,
        )
        self._override_button.callback = self.open_overrides
        self.add_item(self._override_button)

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=2, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self.reset_setup = discord.ui.Button(
            label="🗑️", style=discord.ButtonStyle.danger, emoji="🗑️", row=2,
        )
        self.reset_setup.callback = self._reset_setup_impl
        self.add_item(self.reset_setup)

    def build_embed(self) -> discord.Embed:
        loc = self.loc
        if self.channel_id:
            channel_line = t("setup.welcome.channel_line", loc, channel=f"<#{self.channel_id}>")
        else:
            channel_line = t("setup.welcome.channel_auto", loc)
        if self.custom_message:
            message_line = t("setup.welcome.message_line", loc, message=self.custom_message[:500])
        else:
            message_line = t("setup.welcome.message_default", loc)
        embed = discord.Embed(
            title=t("setup.welcome.panel_title", loc),
            description=(
                f"{t('setup.welcome.panel_desc', loc)}\n\n"
                f"{channel_line}\n{message_line}\n\n"
                f"{t('setup.welcome.placeholder_hint', loc, member='{member}')}"
            ),
            color=discord.Color.blurple(),
        )
        # E5-A2: Kaydet dirty olana dek disabled; ipucu yalniz o durumda
        # gosterilir (degisiklik yapilinca buton acilir, ipucuna gerek kalmaz).
        if not self.dirty:
            with_save_hint(embed, loc)
        return embed

    def update_save_button_state(self) -> None:
        if self.dirty:
            self._save_button.disabled = False
            self._save_button.style = discord.ButtonStyle.success

    async def refresh_panel(self, interaction: discord.Interaction):
        self.update_save_button_state()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def edit_text(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.send_modal(WelcomeMessageModal(self, loc=loc))

    async def open_overrides(self, interaction: discord.Interaction):
        """Open the GAP G16 custom-texts sub-panel for this guild."""
        loc = await _resolve_loc(self.bot, interaction)
        try:
            overrides = await i18n_store.get_guild_overrides(
                self.bot.db, str(interaction.guild.id)
            )
        except Exception:
            log.debug("string override load failed for welcome panel", exc_info=True)
            overrides = {}
        override_view = StringOverrideView(
            self.bot, loc=loc, parent_view=self, overrides=overrides
        )
        await interaction.response.edit_message(
            embed=override_view.build_embed(), view=override_view
        )
        self.stop()

    async def use_automatic_channel(self, interaction: discord.Interaction):
        self.channel_id = None
        self.dirty = True
        await self.refresh_panel(interaction)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        await interaction.response.defer()
        guild_id = str(interaction.guild.id)
        setter = getattr(self.bot.db, "set_welcome_settings", None)
        if callable(setter):
            await setter(guild_id, self.channel_id, self.custom_message)
        else:  # DB without the accessor (legacy/test): the other setup views' pattern
            await self.bot.db.execute(
                "INSERT OR IGNORE INTO welcome_settings (guild_id) VALUES (?)", guild_id
            )
            await self.bot.db.execute(
                "UPDATE welcome_settings SET welcome_channel_id=?, welcome_message=? WHERE guild_id=?",
                self.channel_id, self.custom_message, guild_id,
            )
        self.dirty = False
        embed = discord.Embed(
            title=t("setup.welcome.saved_title", loc),
            description=t("setup.welcome.saved_body", loc) + (
                f"\n\n{t('setup.welcome.channel_line', loc, channel=f'<#{self.channel_id}>')}"
                if self.channel_id else f"\n\n{t('setup.welcome.channel_auto', loc)}"
            ),
            color=discord.Color.green(),
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def _reset_setup_impl(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)

        async def _do_reset(it):
            loc = await _resolve_loc(self.bot, it)
            await self.bot.db.execute(
                "DELETE FROM welcome_settings WHERE guild_id=?", guild_id
            )
            embed = discord.Embed(
                title=t("setup.welcome.reset_done_title", loc),
                description=t("setup.welcome.reset_done_body", loc),
                color=discord.Color.red(),
            )
            await it.edit_original_response(embed=embed, view=None)

        await _ask_reset_confirm(
            interaction, self, _do_reset,
            "setup.welcome.reset_confirm_title",
            "setup.welcome.reset_confirm_body")


# --- Permissions category (FIX-R8-A1): select/button grant flow ---------
# The owner previously could only grant a special role permission with the
# subcommand syntax (`f.permission add <command> <@role>` /
# `/yetki rol-ekle`). This panel writes the exact same
# ``command_permissions`` row through selects + a Save button, so both
# paths share one record shape (see ``_grant_command_permission``). It is
# a Discord *command* permission, not the web-panel
# ``panel_access_controls`` grant behind `panel-permission add`.

#: Moderation-root commands owners most often grant; listed first in the
#: command select (Discord caps a select at 25 options) and used as the
#: fallback catalogue when the bot exposes no command list (test fakes).
_PERMISSION_GRANT_PRIORITY = (
    "purge", "modpanel", "warn", "kick", "ban", "timeout", "kayit",
    "modlogs", "giveaway", "ticket", "automod", "form", "forum",
    "level", "setup",
)


def _permission_root_names(bot) -> list:
    """Canonical root command names offered by the grant panel.

    Names are collected from the prefix tree and the slash tree, reduced
    to their root key and canonicalized exactly like the permission
    check does (``core.checks.canonical_permission_key``), so a stored
    grant always matches the key ``evaluate_kumiho_permissions`` probes.
    Priority moderation roots come first, then the rest alphabetically;
    the result is capped at Discord's 25-option select limit. Bots that
    expose no usable command list (fakes) fall back to the priority
    catalogue.
    """
    seen = {}
    sources = []
    get_commands = getattr(bot, "get_commands", None)
    if callable(get_commands):
        sources.append(get_commands)
    tree = getattr(bot, "tree", None)
    tree_commands = getattr(tree, "get_commands", None)
    if callable(tree_commands):
        sources.append(tree_commands)
    for source in sources:
        try:
            commands_iter = iter(source() or [])
        except Exception:
            continue
        for cmd in commands_iter:
            root = getattr(cmd, "root_parent", None) or cmd
            for raw in (getattr(root, "qualified_name", None),
                        getattr(root, "name", None),
                        getattr(cmd, "name", None)):
                if isinstance(raw, str) and raw.strip():
                    key = canonical_permission_key(raw.strip())
                    if key:
                        seen[key] = True
    if not seen:
        return list(_PERMISSION_GRANT_PRIORITY)
    priority = [canonical_permission_key(name) for name in _PERMISSION_GRANT_PRIORITY]
    ordered = [name for name in priority if name in seen]
    ordered += sorted(name for name in seen if name not in ordered)
    return ordered[:25]


def _parse_allowed_role_ids(raw) -> list:
    """Tolerant ``allowed_roles`` parse mirroring the prefix grant body:
    corrupt JSON falls back to an empty list (with a warning)."""
    if not raw:
        return []
    if isinstance(raw, (list, tuple)):
        return [str(item) for item in raw]
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        log.warning("Corrupt allowed_roles JSON (setup permission grant), falling back to []: %s", raw)
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def _row_cell(row, key, index):
    """One cell from a DB row that may be dict-like or a plain tuple."""
    if row is None:
        return None
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        pass
    try:
        return row[index]
    except (KeyError, IndexError, TypeError):
        return getattr(row, key, None)


async def _grant_command_permission(db, guild_id, command_name, role_id) -> list:
    """Write one ``command_permissions`` grant — the panel twin of the
    prefix/slash `permission add` body: append the role id to the row's
    JSON ``allowed_roles`` list when missing, then INSERT-or-update with
    ``is_enabled=1``. Returns the final allowed-role id list."""
    key = canonical_permission_key(str(command_name))
    role_id = str(role_id)
    row = await db.fetchone(
        "SELECT allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?",
        str(guild_id), key,
    )
    allowed_roles = _parse_allowed_role_ids(_row_cell(row, "allowed_roles", 0))
    if role_id not in allowed_roles:
        allowed_roles.append(role_id)
    await db.execute(
        """INSERT INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles)
           VALUES (?, ?, 1, ?)
           ON CONFLICT(guild_id, command_name)
           DO UPDATE SET allowed_roles=excluded.allowed_roles""",
        str(guild_id), key, json.dumps(allowed_roles),
    )
    return allowed_roles


async def _fetch_command_grants(db, guild_id) -> list:
    """``[(command_name, [role_id, ...]), ...]`` for one guild, rows with
    roles only, in command-name order. Unreadable DB -> empty list."""
    fetchall = getattr(db, "fetchall", None) if db is not None else None
    if not callable(fetchall):
        return []
    try:
        rows = await fetchall(
            "SELECT command_name, allowed_roles FROM command_permissions WHERE guild_id = ? ORDER BY command_name",
            str(guild_id),
        )
    except Exception:
        log.warning("setup permission list could not be read", exc_info=True)
        return []
    grants = []
    for row in rows or []:
        name = _row_cell(row, "command_name", 0)
        roles = _parse_allowed_role_ids(_row_cell(row, "allowed_roles", 1))
        if name and roles:
            grants.append((str(name), roles))
    return grants


class PermissionRoleSelect(discord.ui.RoleSelect):
    def __init__(self, parent_view: "PermissionSetupView"):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        super().__init__(
            placeholder=t("setup.permissions.role_placeholder", loc),
            min_values=1, max_values=1, row=0,
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.role_id = str(self.values[0].id)
        await self.parent_view.refresh_panel(interaction)


class PermissionCommandSelect(discord.ui.Select):
    def __init__(self, parent_view: "PermissionSetupView", bot):
        loc = _initial_loc(getattr(parent_view, "loc", None))
        options = [
            discord.SelectOption(label=f"/{name}", value=name)
            for name in _permission_root_names(bot)
        ]
        super().__init__(
            placeholder=t("setup.permissions.command_placeholder", loc),
            min_values=1, max_values=1, options=options, row=1,
        )
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.command_name = self.values[0]
        await self.parent_view.refresh_panel(interaction)


class PermissionSetupView(_GuardedSetupView):
    """Permissions category: role select -> command select -> Save.

    Saving writes through ``_grant_command_permission`` (the same
    ``command_permissions`` row the prefix `permission add` command
    writes) and re-renders the panel with the refreshed grant list, so
    the owner sees who holds what without leaving the panel.
    """

    def __init__(self, bot: commands.Bot, loc=None, grants=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.role_id = None
        self.command_name = None
        self.grants = list(grants or [])
        self._saved_line = None

        self.add_item(PermissionRoleSelect(self))
        self.add_item(PermissionCommandSelect(self, bot))

        self._save_button = discord.ui.Button(
            label=t("setup.common.save", self.loc),
            style=discord.ButtonStyle.secondary, emoji="💾", row=2, disabled=True,
        )
        self._save_button.callback = self.save_setup
        self.add_item(self._save_button)

        self._back_button = discord.ui.Button(
            label=t("setup.common.back_main", self.loc),
            style=discord.ButtonStyle.secondary, emoji="🔙", row=2,
        )
        self._back_button.callback = self.back_callback
        self.add_item(self._back_button)

    def build_embed(self) -> discord.Embed:
        loc = self.loc
        lines = [t("setup.permissions.panel_desc", loc)]
        if self._saved_line:
            lines.append(f"\n✅ {self._saved_line}")
        lines.append(f"\n**{t('setup.permissions.grants_title', loc)}**")
        if self.grants:
            for command_name, role_ids in self.grants:
                mentions = ", ".join(f"<@&{role_id}>" for role_id in role_ids)
                lines.append(f"`/{command_name}`: {mentions}")
        else:
            lines.append(t("setup.permissions.grants_empty", loc))
        embed = discord.Embed(
            title=t("setup.permissions.panel_title", loc),
            description="\n".join(lines),
            color=discord.Color.blurple(),
        )
        if not (self.role_id and self.command_name):
            with_save_hint(embed, loc)
        return embed

    def _update_save_button_state(self) -> None:
        ready = bool(self.role_id and self.command_name)
        self._save_button.disabled = not ready
        self._save_button.style = (
            discord.ButtonStyle.success if ready else discord.ButtonStyle.secondary
        )

    async def refresh_panel(self, interaction: discord.Interaction):
        self._update_save_button_state()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def save_setup(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        if not (self.role_id and self.command_name):
            return await interaction.response.send_message(
                t("setup.permissions.select_both", loc), ephemeral=True
            )
        await interaction.response.defer()
        guild_id = str(interaction.guild.id)
        command_name, role_id = self.command_name, self.role_id
        try:
            await _grant_command_permission(self.bot.db, guild_id, command_name, role_id)
        except Exception:
            log.warning("setup permission grant could not be saved", exc_info=True)
            return await interaction.followup.send(
                t("setup.permissions.save_failed", loc), ephemeral=True
            )
        self.grants = await _fetch_command_grants(self.bot.db, guild_id)
        self._saved_line = t(
            "setup.permissions.saved_body", loc,
            command=command_name, role=role_id,
        )
        self.role_id = None
        self.command_name = None
        self._update_save_button_state()
        await interaction.edit_original_response(embed=self.build_embed(), view=self)

    async def back_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        embed = await _build_main_menu_embed(
            self.bot, loc, getattr(interaction.guild, "id", None), guild=interaction.guild
        )
        await interaction.response.edit_message(embed=embed, view=SetupMainView(self.bot, loc=loc))


class RoleMenuSetupView(_GuardedSetupView):
    """GAP-1 role-menu + join auto-role panel (guarded like every setup view).

    Row 0 picks the roles members can self-grant, row 1 the target
    channel (empty = this channel), row 2 the panel mode and the
    single join auto-role; Publish sends the persistent panel message
    via `Commands.role_menus.publish_role_menu` and Save auto-role
    stores (or clears) the guild auto-role. Eligibility (managed /
    default / administrator / hierarchy) is enforced here at publish
    time and again inside the panel interactions.
    """

    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.roles = []
        self.auto_role = None
        self.channel = None
        self.mode = "select"

        self._roles_select = discord.ui.RoleSelect(
            placeholder=t("setup.role_menu.roles_placeholder", self.loc),
            min_values=0, max_values=25, row=0,
        )
        self._roles_select.callback = self._roles_callback
        self.add_item(self._roles_select)

        self._channel_select = discord.ui.ChannelSelect(
            placeholder=t("setup.role_menu.channel_placeholder", self.loc),
            channel_types=[discord.ChannelType.text],
            min_values=0, max_values=1, row=1,
        )
        self._channel_select.callback = self._channel_callback
        self.add_item(self._channel_select)

        self._mode_select = discord.ui.Select(
            placeholder=t("setup.role_menu.mode_placeholder", self.loc),
            min_values=1, max_values=1, row=2,
            options=[
                discord.SelectOption(label=t("setup.role_menu.mode_select_label", self.loc), value="select", emoji="📋"),
                discord.SelectOption(label=t("setup.role_menu.mode_buttons_label", self.loc), value="buttons", emoji="🔘"),
            ],
        )
        self._mode_select.callback = self._mode_callback
        self.add_item(self._mode_select)

        self._auto_select = discord.ui.RoleSelect(
            placeholder=t("setup.role_menu.autorole_placeholder", self.loc),
            min_values=0, max_values=1, row=3,
        )
        self._auto_select.callback = self._auto_callback
        self.add_item(self._auto_select)

        self._publish_button = discord.ui.Button(
            label=t("setup.role_menu.publish_btn", self.loc),
            style=discord.ButtonStyle.success, emoji="🚀", row=4,
        )
        self._publish_button.callback = self.publish_callback
        self.add_item(self._publish_button)

        self._auto_button = discord.ui.Button(
            label=t("setup.role_menu.autorole_btn", self.loc),
            style=discord.ButtonStyle.primary, emoji="👋", row=4,
        )
        self._auto_button.callback = self.save_auto_callback
        self.add_item(self._auto_button)

        self._back_button = discord.ui.Button(
            label=t("setup.common.back_main", self.loc),
            style=discord.ButtonStyle.secondary, emoji="↩️", row=4,
        )
        self._back_button.callback = self.back_callback
        self.add_item(self._back_button)

    def build_embed(self) -> discord.Embed:
        loc = self.loc
        role_line = (
            ", ".join(r.mention for r in self.roles)
            if self.roles else t("setup.role_menu.no_roles_selected", loc)
        )
        channel_line = (
            self.channel.mention if self.channel is not None
            else t("setup.role_menu.current_channel_default", loc)
        )
        auto_line = (
            self.auto_role.mention if self.auto_role is not None
            else t("setup.role_menu.autorole_none", loc)
        )
        mode_line = t(f"setup.role_menu.mode_{self.mode}", loc)
        description = "\n\n".join([
            t("setup.role_menu.panel_desc", loc),
            t("setup.role_menu.roles_line", loc, roles=role_line),
            t("setup.role_menu.channel_line", loc, channel=channel_line),
            t("setup.role_menu.mode_line", loc, mode=mode_line),
            t("setup.role_menu.autorole_line", loc, role=auto_line),
        ])
        return discord.Embed(
            title=t("setup.role_menu.panel_title", loc),
            description=description,
            color=discord.Color.blurple(),
        )

    async def _refresh_embed(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        await interaction.edit_original_response(embed=self.build_embed(), view=self)

    async def _roles_callback(self, interaction: discord.Interaction):
        self.roles = list(getattr(self._roles_select, "values", []) or [])
        await self._refresh_embed(interaction)

    async def _channel_callback(self, interaction: discord.Interaction):
        values = list(getattr(self._channel_select, "values", []) or [])
        self.channel = values[0] if values else None
        await self._refresh_embed(interaction)

    async def _mode_callback(self, interaction: discord.Interaction):
        values = list(getattr(self._mode_select, "values", []) or [])
        if values:
            self.mode = values[0]
        await self._refresh_embed(interaction)

    async def _auto_callback(self, interaction: discord.Interaction):
        values = list(getattr(self._auto_select, "values", []) or [])
        self.auto_role = values[0] if values else None
        await self._refresh_embed(interaction)

    def _top_position(self, guild):
        top = getattr(getattr(guild, "me", None), "top_role", None)
        return getattr(top, "position", None)

    async def publish_callback(self, interaction: discord.Interaction):
        from Commands.role_menus import publish_role_menu
        from core.role_menus import partition_menu_roles

        loc = await _resolve_loc(self.bot, interaction)
        guild = interaction.guild
        await interaction.response.defer()
        if not self.roles:
            await interaction.followup.send(
                t("setup.role_menu.no_roles_error", loc), ephemeral=True
            )
            return
        eligible, rejected = partition_menu_roles(self.roles, self._top_position(guild))
        if rejected:
            names = ", ".join(getattr(r, "name", "?") for r, _reason in rejected)
            await interaction.followup.send(
                t("setup.role_menu.roles_rejected", loc, roles=names), ephemeral=True
            )
            return
        if self.mode == "buttons" and len(eligible) > 5:
            await interaction.followup.send(
                t("setup.role_menu.buttons_limit", loc), ephemeral=True
            )
            return
        channel = self.channel or interaction.channel
        try:
            _menu_id, _message = await publish_role_menu(
                self.bot, guild, channel, eligible, mode=self.mode,
                created_by=getattr(interaction.user, "id", None), loc=loc,
            )
        except Exception:
            log.exception("role menu publish failed guild_id=%s", getattr(guild, "id", None))
            await interaction.followup.send(
                t("setup.role_menu.publish_failed", loc), ephemeral=True
            )
            return
        db = getattr(self.bot, "db", None)
        if db is not None and hasattr(db, "log_db_event"):
            await db.log_db_event(
                guild_id=str(guild.id),
                event_type="role_menu_publish",
                setting_key=None,
                user_id=str(interaction.user.id),
                details={
                    "username": getattr(interaction.user, "name", None),
                    "channel_id": str(channel.id),
                    "text": t("setup.role_menu.publish_log_text", loc, count=len(eligible)),
                },
                channel_id=str(channel.id),
            )
        embed = discord.Embed(
            title=t("setup.role_menu.published_title", loc),
            description=t("setup.role_menu.published_body", loc, channel=channel.mention),
            color=discord.Color.green(),
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def save_auto_callback(self, interaction: discord.Interaction):
        from core.role_menus import role_ineligible_reason

        loc = await _resolve_loc(self.bot, interaction)
        guild = interaction.guild
        await interaction.response.defer()
        role = self.auto_role
        if role is not None and role_ineligible_reason(role, self._top_position(guild)) is not None:
            await interaction.followup.send(
                t("setup.role_menu.roles_rejected", loc, roles=getattr(role, "name", "?")),
                ephemeral=True,
            )
            return
        db = getattr(self.bot, "db", None)
        if db is None or not hasattr(db, "set_guild_auto_role"):
            await interaction.followup.send(
                t("setup.role_menu.publish_failed", loc), ephemeral=True
            )
            return
        await db.set_guild_auto_role(str(guild.id), role.id if role is not None else None)
        if hasattr(db, "log_db_event"):
            await db.log_db_event(
                guild_id=str(guild.id),
                event_type="auto_role_set",
                setting_key=None,
                user_id=str(interaction.user.id),
                details={
                    "username": getattr(interaction.user, "name", None),
                    "role_id": str(role.id) if role is not None else None,
                    "role_name": getattr(role, "name", None) if role is not None else None,
                    "text": t("setup.role_menu.autorole_log_text", loc, role=getattr(role, "name", None) or t("setup.role_menu.autorole_none", loc)),
                },
            )
        log.info(
            "join auto-role saved guild_id=%s role_id=%s",
            guild.id, getattr(role, "id", None),
        )
        embed = discord.Embed(
            title=t("setup.role_menu.autorole_saved_title", loc),
            description=t(
                "setup.role_menu.autorole_saved_body", loc,
                role=role.mention if role is not None else t("setup.role_menu.autorole_none", loc),
            ),
            color=discord.Color.green(),
        )
        await interaction.edit_original_response(embed=embed, view=None)

    async def back_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        embed = await _build_main_menu_embed(
            self.bot, loc, getattr(interaction.guild, "id", None), guild=interaction.guild
        )
        await interaction.response.edit_message(embed=embed, view=SetupMainView(self.bot, loc=loc))


class JoinVerifySetupView(_GuardedSetupView):
    """Join verification panel (G2 second slice, guarded like every
    setup view): pick the gate channel and the verified role, choose
    how long new members may wait, then Save. Saving with a channel
    enables verification on the existing join gate; saving without a
    channel stores the settings disabled (the gate fails open)."""

    _HOLD_PRESETS = ("3600", "21600", "86400", "259200", "0")

    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.channel = None
        self.role = None
        self.hold_seconds = "86400"
        # Stored channel/role ids loaded by load_current, plus whether the
        # user explicitly touched each select. Untouched selects must
        # preserve the stored values on Save (P24 F2: reopening the panel
        # and pressing Save used to clear channel+role); an explicit clear
        # (callback with no values) still clears them.
        self._loaded_channel_id = None
        self._loaded_role_id = None
        self._channel_touched = False
        self._role_touched = False

        self._channel_select = discord.ui.ChannelSelect(
            placeholder=t("setup.verify.channel_placeholder", self.loc),
            channel_types=[discord.ChannelType.text],
            min_values=0, max_values=1, row=0,
        )
        self._channel_select.callback = self._channel_callback
        self.add_item(self._channel_select)

        self._role_select = discord.ui.RoleSelect(
            placeholder=t("setup.verify.role_placeholder", self.loc),
            min_values=0, max_values=1, row=1,
        )
        self._role_select.callback = self._role_callback
        self.add_item(self._role_select)

        self._hold_select = discord.ui.Select(
            placeholder=t("setup.verify.hold_placeholder", self.loc),
            min_values=1, max_values=1, row=2,
            options=[
                discord.SelectOption(label=t("setup.verify.hold_opt_1h", self.loc), value="3600"),
                discord.SelectOption(label=t("setup.verify.hold_opt_6h", self.loc), value="21600"),
                discord.SelectOption(label=t("setup.verify.hold_opt_24h", self.loc), value="86400"),
                discord.SelectOption(label=t("setup.verify.hold_opt_3d", self.loc), value="259200"),
                discord.SelectOption(label=t("setup.verify.hold_opt_never", self.loc), value="0"),
            ],
        )
        self._hold_select.callback = self._hold_callback
        self.add_item(self._hold_select)

        self._save_button = discord.ui.Button(
            label=t("setup.verify.save_btn", self.loc),
            style=discord.ButtonStyle.success, emoji="💾", row=3,
        )
        self._save_button.callback = self.save_callback
        self.add_item(self._save_button)

        self._back_button = discord.ui.Button(
            label=t("setup.common.back_main", self.loc),
            style=discord.ButtonStyle.secondary, emoji="↩️", row=3,
        )
        self._back_button.callback = self.back_callback
        self.add_item(self._back_button)

    async def load_current(self, guild_id) -> None:
        """Pre-fill the panel from the stored join gate settings.

        Restores hold AND channel AND role (P24 F2): previously only the
        hold was restored, so reopening the panel showed nothing selected
        and Save silently cleared channel+role. Objects are resolved via
        the bot's guild cache when available; the stored ids are always
        kept so Save preserves them even when resolution fails.
        """
        from core.join_gate import fetch_join_gate_settings

        db = getattr(self.bot, "db", None)
        settings = await fetch_join_gate_settings(db, guild_id)
        if settings is None:
            return
        self.hold_seconds = str(int(getattr(settings, "verify_hold_seconds", 86400) or 0))
        if self.hold_seconds not in self._HOLD_PRESETS:
            self.hold_seconds = "86400"
        self._loaded_channel_id = (
            str(settings.verify_channel_id) if getattr(settings, "verify_channel_id", None) else None
        )
        self._loaded_role_id = (
            str(settings.verified_role_id) if getattr(settings, "verified_role_id", None) else None
        )
        # Best-effort resolution to live objects for the embed/selects.
        guild = None
        get_guild = getattr(self.bot, "get_guild", None)
        if callable(get_guild):
            try:
                guild = get_guild(int(guild_id))
            except Exception:
                guild = None
        if guild is not None and self._loaded_channel_id:
            get_channel = getattr(guild, "get_channel", None)
            if callable(get_channel):
                try:
                    resolved = get_channel(int(self._loaded_channel_id))
                except Exception:
                    resolved = None
                if resolved is not None:
                    self.channel = resolved
        if guild is not None and self._loaded_role_id:
            get_role = getattr(guild, "get_role", None)
            if callable(get_role):
                try:
                    resolved_role = get_role(int(self._loaded_role_id))
                except Exception:
                    resolved_role = None
                if resolved_role is not None:
                    self.role = resolved_role

    def _hold_text(self) -> str:
        if self.hold_seconds == "0":
            return t("setup.verify.hold_never", self.loc)
        return t("setup.verify.hold_value", self.loc, seconds=int(self.hold_seconds))

    def build_embed(self) -> discord.Embed:
        loc = self.loc
        if self.channel is not None:
            channel_text = self.channel.mention
        elif self._loaded_channel_id and not self._channel_touched:
            channel_text = f"<#{self._loaded_channel_id}>"
        else:
            channel_text = t("setup.verify.channel_none", loc)
        channel_line = t("setup.verify.channel_line", loc, channel=channel_text)
        if self.role is not None:
            role_text = self.role.mention
        elif self._loaded_role_id and not self._role_touched:
            role_text = f"<@&{self._loaded_role_id}>"
        else:
            role_text = t("setup.verify.role_none", loc)
        role_line = t("setup.verify.role_line", loc, role=role_text)
        hold_line = t("setup.verify.hold_line", loc, hold=self._hold_text())
        description = "\n\n".join([
            t("setup.verify.panel_desc", loc),
            channel_line,
            role_line,
            hold_line,
        ])
        return discord.Embed(
            title=t("setup.verify.panel_title", loc),
            description=description,
            color=discord.Color.blurple(),
        )

    async def _refresh_embed(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        await interaction.edit_original_response(embed=self.build_embed(), view=self)

    async def _channel_callback(self, interaction: discord.Interaction):
        values = list(getattr(self._channel_select, "values", []) or [])
        self._channel_touched = True
        self.channel = values[0] if values else None
        await self._refresh_embed(interaction)

    async def _role_callback(self, interaction: discord.Interaction):
        values = list(getattr(self._role_select, "values", []) or [])
        self._role_touched = True
        self.role = values[0] if values else None
        await self._refresh_embed(interaction)

    async def _hold_callback(self, interaction: discord.Interaction):
        values = list(getattr(self._hold_select, "values", []) or [])
        if values:
            self.hold_seconds = str(values[0])
        await self._refresh_embed(interaction)

    async def save_callback(self, interaction: discord.Interaction):
        from core.join_gate import JoinGateSettings, fetch_join_gate_settings, save_join_gate_settings

        loc = await _resolve_loc(self.bot, interaction)
        guild_id = str(interaction.guild.id)
        await interaction.response.defer()
        db = getattr(self.bot, "db", None)
        settings = await fetch_join_gate_settings(db, guild_id)
        if settings is None:
            settings = JoinGateSettings(guild_id=guild_id)
        # Preserve loaded channel/role when the corresponding select was
        # never touched; an explicit clear (touched, no value) still clears.
        if self.channel is not None:
            channel_id = str(self.channel.id)
        elif not self._channel_touched and self._loaded_channel_id:
            channel_id = self._loaded_channel_id
        else:
            channel_id = None
        if self.role is not None:
            role_id = str(self.role.id)
        elif not self._role_touched and self._loaded_role_id:
            role_id = self._loaded_role_id
        else:
            role_id = None
        settings.verify_channel_id = channel_id
        settings.verified_role_id = role_id
        settings.verify_hold_seconds = int(self.hold_seconds)
        settings.verify_enabled = channel_id is not None
        if not await save_join_gate_settings(db, guild_id, settings):
            log.warning("setup join verify: save failed guild_id=%s", guild_id)
            await interaction.followup.send(t("joingate.verify_unavailable", loc), ephemeral=True)
            return
        channel_text = self.channel.mention if self.channel is not None else (f"<#{channel_id}>" if channel_id else t("setup.verify.channel_none", loc))
        role_text = self.role.mention if self.role is not None else (f"<@&{role_id}>" if role_id else t("setup.verify.role_none", loc))
        embed = discord.Embed(
            title=t("setup.verify.panel_title", loc),
            description=t("setup.verify.saved_body", loc, channel=channel_text, role=role_text, hold=self._hold_text()),
            color=discord.Color.green(),
        )
        await interaction.edit_original_response(embed=embed, view=self)

    async def back_callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)
        embed = await _build_main_menu_embed(
            self.bot, loc, getattr(interaction.guild, "id", None), guild=interaction.guild
        )
        await interaction.response.edit_message(embed=embed, view=SetupMainView(self.bot, loc=loc))


class SetupDropdown(discord.ui.Select):
    def __init__(self, bot: commands.Bot, loc=None):
        loc = _initial_loc(loc)
        options = [
            discord.SelectOption(label=t("setup.main.opt_log_label", loc), description=t("setup.main.opt_log_desc", loc), emoji="📝", value="log"),
            discord.SelectOption(label=t("setup.main.opt_ticket_label", loc), description=t("setup.main.opt_ticket_desc", loc), emoji="🎫", value="ticket"),
            discord.SelectOption(label=t("setup.main.opt_voice_label", loc), description=t("setup.main.opt_voice_desc", loc), emoji="🎙️", value="voice"),
            discord.SelectOption(label=t("setup.main.opt_level_label", loc), description=t("setup.main.opt_level_desc", loc), emoji="📈", value="level"),
            discord.SelectOption(label=t("setup.main.opt_form_label", loc), description=t("setup.main.opt_form_desc", loc), emoji="📋", value="form"),
            discord.SelectOption(label=t("setup.main.opt_suggestion_label", loc), description=t("setup.main.opt_suggestion_desc", loc), emoji="💡", value="suggestion"),
            discord.SelectOption(label=t("setup.main.opt_automod_label", loc), description=t("setup.main.opt_automod_desc", loc), emoji="🛡️", value="automod"),
            discord.SelectOption(label=t("setup.main.opt_forum_label", loc), description=t("setup.main.opt_forum_desc", loc), emoji="💬", value="forum"),
            discord.SelectOption(label=t("setup.main.opt_giveaway_label", loc), description=t("setup.main.opt_giveaway_desc", loc), emoji="🎉", value="giveaway"),
            discord.SelectOption(label=t("setup.main.opt_language_label", loc), description=t("setup.main.opt_language_desc", loc), emoji="🌐", value="language"),
            discord.SelectOption(label=t("setup.main.opt_welcome_label", loc), description=t("setup.main.opt_welcome_desc", loc), emoji="👋", value="welcome"),
            discord.SelectOption(label=t("setup.main.opt_permissions_label", loc), description=t("setup.main.opt_permissions_desc", loc), emoji="🔑", value="permissions"),
            discord.SelectOption(label=t("setup.main.opt_roles_label", loc), description=t("setup.main.opt_roles_desc", loc), emoji="🎭", value="roles"),
            discord.SelectOption(label=t("setup.main.opt_verify_label", loc), description=t("setup.main.opt_verify_desc", loc), emoji="✅", value="verify"),
        ]
        super().__init__(placeholder=t("setup.main.placeholder", loc), min_values=1, max_values=1, options=options)
        self.bot = bot
        self.loc = loc

    async def callback(self, interaction: discord.Interaction):
        loc = await _resolve_loc(self.bot, interaction)

        def _embed(title_key, desc_key):
            return discord.Embed(
                title=t(title_key, loc),
                description=t(desc_key, loc),
                color=discord.Color.blurple()
            )

        sys_type = self.values[0]

        if sys_type == "log":
            embed = _embed("setup.log.panel_title", "setup.log.panel_desc")
            embed.description += "\n\n" + t("setup.common.web_panel_hint", loc)
            await interaction.response.edit_message(embed=embed, view=LogSetupView(self.bot, loc=loc))
        elif sys_type == "ticket":
            embed = with_save_hint(_embed("setup.ticket.setup_title", "setup.ticket.setup_desc"), loc)
            from Commands.administration.setup import TicketSetupView
            await interaction.response.edit_message(embed=embed, view=TicketSetupView(self.bot, loc=loc))
        elif sys_type == "voice":
            embed = _embed("setup.voice.setup_title", "setup.voice.setup_desc")
            # Same two path fields the direct /oda-kurulum panel shows
            # (private_voice._open_room_setup_panel); without them the
            # setup-menu entry never explains quick vs existing channel.
            embed.add_field(
                name=t("voice.setup_quick_field_name", loc),
                value=t("voice.setup_quick_field_value", loc),
                inline=False,
            )
            embed.add_field(
                name=t("voice.setup_existing_field_name", loc),
                value=t("voice.setup_existing_field_value", loc),
                inline=False,
            )
            from Commands.administration.setup import VoiceSetupView
            await interaction.response.edit_message(embed=with_save_hint(embed, loc), view=VoiceSetupView(self.bot, loc=loc))
        elif sys_type == "level":
            embed = with_save_hint(_embed("setup.level.setup_title", "setup.level.setup_desc"), loc)
            from Commands.administration.setup import LevelSetupView
            await interaction.response.edit_message(embed=embed, view=LevelSetupView(self.bot, loc=loc))
        elif sys_type == "form":
            embed = _embed("setup.form.setup_title", "setup.form.setup_desc")
            from Commands.administration.setup import FormSetupView
            await interaction.response.edit_message(embed=embed, view=FormSetupView(self.bot, loc=loc))
        elif sys_type == "suggestion":
            embed = with_save_hint(_embed("setup.suggestion.setup_title", "setup.suggestion.setup_desc"), loc)
            from Commands.administration.setup import SuggestionSetupView
            await interaction.response.edit_message(embed=embed, view=SuggestionSetupView(self.bot, loc=loc))
        elif sys_type == "automod":
            embed = with_save_hint(_embed("setup.automod.setup_title", "setup.automod.setup_desc"), loc)
            from Commands.administration.setup import AutoModSetupView
            await interaction.response.edit_message(embed=embed, view=AutoModSetupView(self.bot, loc=loc))
        elif sys_type == "forum":
            embed = _embed("setup.forum.setup_title", "setup.forum.setup_desc")
            from Commands.administration.setup import ForumSetupView
            await interaction.response.edit_message(embed=embed, view=ForumSetupView(self.bot, loc=loc))
        elif sys_type == "giveaway":
            embed = _embed("setup.giveaway.setup_title", "setup.giveaway.setup_desc")
            from Commands.administration.setup import GiveawaySetupView
            await interaction.response.edit_message(embed=embed, view=GiveawaySetupView(self.bot, loc=loc))
        elif sys_type == "language":
            active_locale = await _fetch_guild_locale(self.bot.db, str(interaction.guild.id))
            view = LanguageSetupView(self.bot, active_locale=active_locale, loc=loc)
            await interaction.response.edit_message(embed=view.build_embed(), view=view)
        elif sys_type == "welcome":
            from core.onboarding import fetch_welcome_settings

            existing_channel, existing_message = await fetch_welcome_settings(
                self.bot.db, str(interaction.guild.id)
            )
            view = WelcomeSetupView(
                self.bot, loc=loc,
                channel_id=existing_channel, custom_message=existing_message,
            )
            await interaction.response.edit_message(embed=view.build_embed(), view=view)
        elif sys_type == "roles":
            view = RoleMenuSetupView(self.bot, loc=loc)
            await interaction.response.edit_message(embed=view.build_embed(), view=view)
        elif sys_type == "verify":
            view = JoinVerifySetupView(self.bot, loc=loc)
            await view.load_current(str(interaction.guild.id))
            await interaction.response.edit_message(embed=view.build_embed(), view=view)
        elif sys_type == "permissions":
            grants = await _fetch_command_grants(getattr(self.bot, "db", None), str(interaction.guild.id))
            view = PermissionSetupView(self.bot, loc=loc, grants=grants)
            await interaction.response.edit_message(embed=view.build_embed(), view=view)
        else:
            await interaction.response.send_message(t("setup.common.module_not_loaded", loc, module=sys_type), ephemeral=True)


class SetupMainView(_GuardedSetupView):
    def __init__(self, bot: commands.Bot, loc=None):
        super().__init__(timeout=None)
        self.bot = bot
        self.loc = _initial_loc(loc)
        self.add_item(SetupDropdown(bot, loc=self.loc))
        self.add_item(
            discord.ui.Button(
                label=t("panel.button", self.loc),
                emoji="🌐",
                style=discord.ButtonStyle.link,
                url=PANEL_URL,
                row=1,
            )
        )


class SetupSystem(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    
    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot


    @commands.hybrid_group(
        name="setup",
        invoke_without_command=True,
        description="Sunucu kurulum ve yonetim panelini acar.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def setup_cmd(self, ctx: commands.Context) -> None:
        """Open the server setup and management panel.

**Usage:** `{prefix}setup` • `/setup`"""
        await ctx.defer(ephemeral=True)
        interaction = getattr(ctx, "interaction", None)
        loc = await _resolve_loc(self.bot, interaction if interaction is not None else ctx)
        guild = getattr(ctx, "guild", None) or getattr(interaction, "guild", None)
        embed = await _build_main_menu_embed(
            self.bot, loc, getattr(guild, "id", None), guild=guild
        )
        view = SetupMainView(self.bot, loc=loc)
        if interaction is not None:
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        else:
            await ctx.send(embed=embed, view=view)

    @setup_cmd.command(
        name="sync-roles",
        description="Kullanici rollerini veritabaniyla senkronize eder.",
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def sync_roles(self, ctx: commands.Context) -> None:
        """Sync member roles with the database.

**Usage:** `{prefix}setup sync-roles` • `/setup sync-roles`
Legacy prefix `f.sync_roles` also works (prefix-only shim in Commands/role_sync.py)."""
        from Commands.role_sync import run_role_sync

        await run_role_sync(ctx)

    @setup_cmd.command(
        name="welcome-card",
        description=app_commands.locale_str("cmd.welcome-card.help"),
    )
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        token=app_commands.locale_str("setup.welcome_card.param_token"),
        image=app_commands.locale_str("setup.welcome_card.param_image"),
    )
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def setup_welcome_card(
        self,
        ctx: commands.Context,
        token: str,
        image: discord.Attachment | None = None,
    ) -> None:
        """Set the welcome/goodbye card background from a one-time token.

        Mint a token in the web panel (Settings -> Welcome), then run
        this command in the same server with the token and an image.

        **Usage:** `{prefix}setup welcome-card <token> <image>` •
        `/setup welcome-card token:<token> image:<image>`"""
        await ctx.defer(ephemeral=True)
        interaction = getattr(ctx, "interaction", None)
        loc = await _resolve_loc(self.bot, interaction if interaction is not None else ctx)

        async def _reply(embed, *, success=False):
            if interaction is not None:
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await ctx.send(embed=embed, ephemeral=True)

        def _embed(key, color):
            return discord.Embed(
                title=t(f"setup.welcome_card.{key}_title", loc),
                description=t(f"setup.welcome_card.{key}_body", loc),
                color=color,
            )

        guild = getattr(ctx, "guild", None) or getattr(interaction, "guild", None)
        if guild is None:
            await _reply(_embed("guild_only", discord.Color.red()))
            return
        if not await _welcome_card_caller_allowed(ctx):
            await _reply(_embed("permission", discord.Color.red()))
            return

        attachment = image
        if attachment is None:
            message = getattr(ctx, "message", None)
            attachments = getattr(message, "attachments", None) or []
            if attachments:
                attachment = attachments[0]
        if attachment is None:
            await _reply(_embed("no_image", discord.Color.red()))
            return

        try:
            content = await attachment.read()
        except Exception:
            log.warning("welcome-card attachment read failed", exc_info=True)
            await _reply(_embed("failed", discord.Color.red()))
            return

        from core.welcome_card import consume_welcome_card_upload

        try:
            result = await consume_welcome_card_upload(
                self.bot.db,
                token=token,
                guild_id=str(guild.id),
                content=content,
                filename=getattr(attachment, "filename", None),
            )
        except Exception:
            log.warning("welcome-card upload failed guild_id=%s", guild.id, exc_info=True)
            await _reply(_embed("failed", discord.Color.red()))
            return

        status = result.get("status")
        if status == "ok":
            await _reply(_embed("saved", discord.Color.green()), success=True)
            return
        key_by_status = {
            "invalid_token": "invalid_token",
            "wrong_guild": "wrong_guild",
            "expired": "expired",
            "too_large": "too_large",
            "invalid_image": "invalid_image",
            "image_too_big": "image_too_big",
        }
        await _reply(_embed(key_by_status.get(status, "failed"), discord.Color.red()))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SetupSystem(bot))
