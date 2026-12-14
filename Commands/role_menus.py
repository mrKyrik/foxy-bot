"""Role menus and the join auto-role (GAP-1, first slice).

Self-service role panels: an administrator publishes a panel message
from the setup wizard (`RoleMenuSetupView` in
`Commands/administration/setup.py`); members then pick roles from a
dropdown (or toggle them with buttons) and the bot adds/removes those
roles. Panels are persistent `DynamicItem`s, so they keep working
across restarts without any view re-registration beyond
`add_dynamic_items` in `main.py`'s setup hook.

Safety rules (re-checked at publish time AND at every interaction,
because a role's permissions/hierarchy can change after publishing):
default, managed, administrator-bearing and at-or-above-the-bot roles
are never granted; interaction diffs are scoped to the menu's own
roles only.
"""
from __future__ import annotations

import logging
import re
import uuid

import discord
from discord.ext import commands

from core.i18n import t
from core.role_menus import compute_toggle, partition_menu_roles, role_ineligible_reason

log = logging.getLogger(__name__)


async def _resolve_loc(bot, interaction) -> str:
    """Resolve the acting user's locale (store chain, English fallback)."""
    from core.i18n_store import resolve_locale

    db = getattr(bot, "db", None) if bot is not None else None
    user_id = getattr(getattr(interaction, "user", None), "id", None)
    guild_id = getattr(getattr(interaction, "guild", None), "id", None)
    if db is not None and hasattr(db, "get_user_locale"):
        try:
            return await resolve_locale(
                db, user_id=user_id, guild_id=guild_id, interaction=interaction
            )
        except Exception:
            log.warning("role-menu locale resolution failed; falling back to en", exc_info=True)
    raw = getattr(interaction, "locale", None)
    if isinstance(raw, str) or isinstance(getattr(raw, "value", None), str):
        from core.i18n import normalize_locale

        return normalize_locale(raw)
    return "en"


def _bot_top_position(guild):
    """Position of the bot's top role, or None when it cannot be read."""
    me = getattr(guild, "me", None)
    top = getattr(me, "top_role", None)
    return getattr(top, "position", None)


def build_role_menu_embed(loc="en") -> discord.Embed:
    """Panel embed shown above the dropdown/buttons on the menu message."""
    return discord.Embed(
        title=t("role_menu.panel_title", loc),
        description=t("role_menu.panel_body", loc),
        color=discord.Color.blurple(),
    )


async def apply_selection(bot, interaction, menu, roles, selected_ids, loc):
    """Apply one menu interaction: add selected, remove unselected roles.

    ``roles`` are the menu's currently-existing role objects. Only
    eligible roles participate. Returns a summary dict with the applied
    role objects and the skipped (ineligible) ones; sends the ephemeral
    confirmation itself.
    """
    member = getattr(interaction, "user", None)
    guild = getattr(interaction, "guild", None)
    if member is None or guild is None or getattr(member, "roles", None) is None:
        await interaction.response.send_message(
            t("role_menu.guild_only", loc), ephemeral=True
        )
        return {"added": [], "removed": [], "skipped": []}

    top = _bot_top_position(guild)
    eligible, skipped = partition_menu_roles(roles, top)
    if skipped:
        log.warning(
            "role menu interaction dropped ineligible roles menu_id=%s reasons=%s",
            menu.get("menu_id") if isinstance(menu, dict) else None,
            [reason for _role, reason in skipped],
        )
    eligible_by_id = {int(r.id): r for r in eligible}
    member_ids = [getattr(r, "id", None) for r in member.roles]
    to_add, to_remove = compute_toggle(member_ids, list(eligible_by_id), selected_ids or [])

    db = getattr(bot, "db", None)
    applied_add = []
    applied_remove = []
    for role_id in to_add:
        role = eligible_by_id[role_id]
        try:
            await member.add_roles(role, reason=t("role_menu.apply_reason", loc))
        except discord.HTTPException:
            log.warning(
                "role menu add failed guild_id=%s member_id=%s role_id=%s",
                guild.id, member.id, role_id, exc_info=True,
            )
            continue
        applied_add.append(role)
        if db is not None:
            if hasattr(db, "add_user_role"):
                await db.add_user_role(str(guild.id), str(member.id), str(role.id), role.name)
            if hasattr(db, "log_db_event"):
                await db.log_db_event(
                    guild_id=str(guild.id),
                    event_type="role_menu_add",
                    setting_key=None,
                    user_id=str(member.id),
                    details={
                        "username": getattr(member, "name", None),
                        "role_id": str(role.id),
                        "role_name": role.name,
                        "text": t("role_menu.log_added", loc, role=role.name),
                    },
                )
    for role_id in to_remove:
        role = eligible_by_id[role_id]
        try:
            await member.remove_roles(role, reason=t("role_menu.apply_reason", loc))
        except discord.HTTPException:
            log.warning(
                "role menu remove failed guild_id=%s member_id=%s role_id=%s",
                guild.id, member.id, role_id, exc_info=True,
            )
            continue
        applied_remove.append(role)
        if db is not None:
            if hasattr(db, "remove_user_role"):
                await db.remove_user_role(str(guild.id), str(member.id), str(role.id))
            if hasattr(db, "log_db_event"):
                await db.log_db_event(
                    guild_id=str(guild.id),
                    event_type="role_menu_remove",
                    setting_key=None,
                    user_id=str(member.id),
                    details={
                        "username": getattr(member, "name", None),
                        "role_id": str(role.id),
                        "role_name": role.name,
                        "text": t("role_menu.log_removed", loc, role=role.name),
                    },
                )

    added_names = ", ".join(r.name for r in applied_add) or t("role_menu.none", loc)
    removed_names = ", ".join(r.name for r in applied_remove) or t("role_menu.none", loc)
    await interaction.response.send_message(
        t("role_menu.applied", loc, added=added_names, removed=removed_names),
        ephemeral=True,
    )
    return {"added": applied_add, "removed": applied_remove, "skipped": skipped}


async def _load_menu(interaction, menu_id):
    """Load menu data + its eligible roles for a persistent interaction."""
    bot = getattr(interaction, "client", None)
    db = getattr(bot, "db", None) if bot is not None else None
    guild = getattr(interaction, "guild", None)
    if db is None or guild is None or not hasattr(db, "get_role_menu"):
        return None, [], None
    try:
        menu = await db.get_role_menu(str(menu_id), str(guild.id))
    except Exception:
        log.warning("role menu lookup failed menu_id=%s", menu_id, exc_info=True)
        return None, [], None
    if not menu:
        return None, [], None
    roles = []
    for role_id in menu.get("role_ids") or []:
        try:
            role = guild.get_role(int(role_id))
        except (TypeError, ValueError):
            role = None
        if role is not None:
            roles.append(role)
    eligible, _skipped = partition_menu_roles(roles, _bot_top_position(guild))
    return menu, eligible, bot


class RoleMenuSelectItem(discord.ui.DynamicItem[discord.ui.Select], template=r'role_menu_(?P<id>[a-zA-Z0-9_-]+)'):
    """Persistent dropdown: selected roles are added, the rest removed."""

    def __init__(self, menu_id: str, roles, member_role_ids=(), loc="en"):
        self.menu_id = str(menu_id)
        self.roles = list(roles or [])
        self.loc = loc
        held = {int(r) for r in member_role_ids or []}
        options = [
            discord.SelectOption(
                label=str(r.name)[:100],
                value=str(r.id),
                default=int(r.id) in held,
            )
            for r in self.roles
        ]
        super().__init__(discord.ui.Select(
            placeholder=t("role_menu.select_placeholder", loc),
            min_values=0,
            max_values=max(1, len(options)),
            options=options,
            custom_id=f"role_menu_{self.menu_id}",
        ))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Item, match: re.Match[str], /):
        menu, roles, bot = await _load_menu(interaction, match["id"])
        if not menu or not roles:
            return None
        loc = await _resolve_loc(bot, interaction)
        member_role_ids = [getattr(r, "id", None) for r in getattr(interaction.user, "roles", []) or []]
        return cls(menu["menu_id"], roles, member_role_ids, loc=loc)

    async def callback(self, interaction: discord.Interaction):
        bot = getattr(interaction, "client", None)
        loc = await _resolve_loc(bot, interaction)
        menu, roles, _bot = await _load_menu(interaction, self.menu_id)
        selected = [v for v in (self.item.values or [])]
        await apply_selection(
            bot, interaction, menu or {"menu_id": self.menu_id}, roles, selected, loc
        )


class RoleMenuButtonItem(discord.ui.DynamicItem[discord.ui.Button], template=r'role_btn_(?P<id>[a-zA-Z0-9_-]+)_(?P<role>[0-9]+)'):
    """Persistent toggle button for a single menu role."""

    def __init__(self, menu_id: str, role, has_role=False, loc="en"):
        self.menu_id = str(menu_id)
        self.role = role
        self.loc = loc
        super().__init__(discord.ui.Button(
            label=str(role.name)[:80],
            style=discord.ButtonStyle.success if has_role else discord.ButtonStyle.secondary,
            custom_id=f"role_btn_{self.menu_id}_{role.id}",
        ))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Item, match: re.Match[str], /):
        menu, roles, bot = await _load_menu(interaction, match["id"])
        if not menu:
            return None
        try:
            wanted = int(match["role"])
        except (TypeError, ValueError):
            return None
        role = next((r for r in roles if int(r.id) == wanted), None)
        if role is None:
            return None
        loc = await _resolve_loc(bot, interaction)
        held = {getattr(r, "id", None) for r in getattr(interaction.user, "roles", []) or []}
        return cls(menu["menu_id"], role, has_role=wanted in held, loc=loc)

    async def callback(self, interaction: discord.Interaction):
        bot = getattr(interaction, "client", None)
        loc = await _resolve_loc(bot, interaction)
        # Re-check eligibility at click time via apply_selection's filter.
        member_ids = {getattr(r, "id", None) for r in getattr(interaction.user, "roles", []) or []}
        selected = [] if int(self.role.id) in member_ids else [str(self.role.id)]
        await apply_selection(
            bot, interaction, {"menu_id": self.menu_id}, [self.role], selected, loc
        )


def build_role_menu_view(menu_id, roles, mode="select", member_role_ids=(), loc="en"):
    """Persistent view for a published panel (dropdown or <=5 buttons)."""
    view = discord.ui.View(timeout=None)
    roles = list(roles or [])
    if mode == "buttons":
        if len(roles) > 5:
            raise ValueError("button role menus are limited to 5 roles")
        held = {int(r) for r in member_role_ids or []}
        for role in roles:
            view.add_item(RoleMenuButtonItem(menu_id, role, has_role=int(role.id) in held, loc=loc))
    else:
        view.add_item(RoleMenuSelectItem(menu_id, roles, member_role_ids, loc=loc))
    return view


async def publish_role_menu(bot, guild, channel, roles, mode="select", created_by=None, loc="en"):
    """Send the panel message to ``channel`` and store the menu row.

    Raises ValueError for an empty/ineligible role set or >5 button
    roles; the caller (setup panel) turns those into localized errors.
    """
    roles = list(roles or [])
    if not roles:
        raise ValueError("no roles selected for the role menu")
    if mode == "buttons" and len(roles) > 5:
        raise ValueError("button role menus are limited to 5 roles")
    eligible, rejected = partition_menu_roles(roles, _bot_top_position(guild))
    if rejected or not eligible:
        raise ValueError("role menu contains ineligible roles")
    menu_id = uuid.uuid4().hex[:12]
    view = build_role_menu_view(menu_id, eligible, mode=mode, loc=loc)
    message = await channel.send(embed=build_role_menu_embed(loc), view=view)
    db = getattr(bot, "db", None)
    if db is not None and hasattr(db, "create_role_menu"):
        await db.create_role_menu(
            menu_id, guild.id, channel.id, message.id, mode, created_by,
            [r.id for r in eligible],
        )
    log.info(
        "role menu published guild_id=%s channel_id=%s menu_id=%s mode=%s roles=%s",
        guild.id, channel.id, menu_id, mode, len(eligible),
    )
    return menu_id, message


class RoleMenus(commands.Cog):
    """Persistent role-menu interactions plus the join auto-role."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def apply_auto_role(self, member) -> bool:
        """Grant the guild's configured join auto-role to ``member``.

        Returns True only when the role was granted. Every failure path
        (no setting, deleted/ineligible role, Discord error) logs in
        English and returns False; this listener must never break the
        other join listeners (`Events/members.py` role restore etc.).
        """
        try:
            if getattr(member, "bot", False):
                return False
            guild = getattr(member, "guild", None)
            db = getattr(self.bot, "db", None)
            if guild is None or db is None or not hasattr(db, "get_guild_auto_role"):
                return False
            role_id = await db.get_guild_auto_role(str(guild.id))
            if not role_id:
                return False
            try:
                role = guild.get_role(int(role_id))
            except (TypeError, ValueError):
                role = None
            reason = role_ineligible_reason(role, _bot_top_position(guild))
            if reason is not None:
                log.warning(
                    "join auto-role skipped guild_id=%s member_id=%s role_id=%s reason=%s",
                    guild.id, member.id, role_id, reason,
                )
                return False
            loc = await _resolve_loc(self.bot, _AutoRoleInteraction(member, guild))
            await member.add_roles(role, reason=t("role_menu.auto_reason", loc))
            if hasattr(db, "add_user_role"):
                await db.add_user_role(str(guild.id), str(member.id), str(role.id), role.name)
            if hasattr(db, "log_db_event"):
                await db.log_db_event(
                    guild_id=str(guild.id),
                    event_type="auto_role_grant",
                    setting_key=None,
                    user_id=str(member.id),
                    details={
                        "username": getattr(member, "name", None),
                        "role_id": str(role.id),
                        "role_name": role.name,
                        "text": t("role_menu.auto_log_text", loc, role=role.name),
                    },
                )
            log.info(
                "join auto-role granted guild_id=%s member_id=%s role_id=%s",
                guild.id, member.id, role.id,
            )
            return True
        except discord.HTTPException:
            log.warning(
                "join auto-role grant failed guild_id=%s member_id=%s",
                getattr(getattr(member, "guild", None), "id", None),
                getattr(member, "id", None),
                exc_info=True,
            )
            return False
        except Exception:
            log.warning(
                "join auto-role check failed guild_id=%s member_id=%s",
                getattr(getattr(member, "guild", None), "id", None),
                getattr(member, "id", None),
                exc_info=True,
            )
            return False

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        await self.apply_auto_role(member)


class _AutoRoleInteraction:
    """Minimal interaction-shaped carrier for locale resolution on join."""

    def __init__(self, member, guild) -> None:
        self.user = member
        self.guild = guild
        self.locale = getattr(member, "locale", None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RoleMenus(bot))
