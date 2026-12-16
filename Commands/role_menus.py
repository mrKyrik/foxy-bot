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

import inspect
import json
import logging
import re
import uuid
from pathlib import Path

import discord
from discord.ext import commands, tasks

from core.i18n import t
from core.role_menus import compute_toggle, partition_menu_roles, role_ineligible_reason
from core.utils import role_menu_web_publish_enabled

log = logging.getLogger(__name__)

# Bot-mediated web publish queue (FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED,
# default OFF): the web API writes one immutable file per publish
# request under REQUESTS_DIR (req-<ts_ms>-<rand>.json, via same-dir
# temp write + os.replace) and this cog's 10-second loop drains them
# through publish_role_menu. Record shape: {guild_id, channel_id,
# role_ids, mode, action: "publish", requested_by, requested_at}.
REQUESTS_DIR = Path("Data/role_menu_requests")
WEB_PUBLISH_MAX_ROLES = 25
WEB_BUTTONS_MAX_ROLES = 5
WEB_PUBLISH_MODES = ("select", "buttons")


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


async def _maybe_await(value):
    return await value if inspect.isawaitable(value) else value


async def edit_role_menu(bot, guild, menu, roles, mode="select", loc="en"):
    """Edit an existing panel message in place with new roles/mode.

    ``menu`` is the stored ``get_role_menu`` dict: its ``channel_id``
    /``message_id`` are read-only here (moving a panel means delete +
    republish). Rebuilds embed + persistent view from ``roles``
    (callers pass only currently-eligible roles, as in
    ``publish_role_menu`` — any ineligible role raises and nothing is
    edited), edits the message, and only then rewrites the stored row via
    ``db.update_role_menu`` so a failed message edit never leaves the
    DB describing a panel Discord does not show. Raises ValueError for
    an empty/ineligible set or >5 button roles; message-fetch/edit
    failures propagate as ``discord.HTTPException`` (or whatever the
    channel raised) for the caller to log and drop.
    """
    roles = list(roles or [])
    if not roles:
        raise ValueError("no roles selected for the role menu")
    if mode == "buttons" and len(roles) > WEB_BUTTONS_MAX_ROLES:
        raise ValueError("button role menus are limited to 5 roles")
    eligible, rejected = partition_menu_roles(roles, _bot_top_position(guild))
    if rejected or not eligible:
        raise ValueError("role menu contains ineligible roles")
    if mode == "buttons" and len(eligible) > WEB_BUTTONS_MAX_ROLES:
        raise ValueError("button role menus are limited to 5 roles")
    menu_id = str(menu.get("menu_id"))
    channel_id = _web_int_or_none(menu.get("channel_id"))
    message_id = _web_int_or_none(menu.get("message_id"))
    if not channel_id or not message_id:
        raise ValueError("role menu has no channel/message to edit")
    channel = None
    get_channel = getattr(guild, "get_channel", None)
    if get_channel is not None:
        channel = get_channel(channel_id)
    if channel is None:
        fetch_channel = getattr(bot, "fetch_channel", None)
        if fetch_channel is not None:
            try:
                channel = await _maybe_await(fetch_channel(channel_id))
            except Exception:
                channel = None
        chan_guild = getattr(channel, "guild", None) if channel else None
        if chan_guild is not None and getattr(chan_guild, "id", None) != getattr(guild, "id", None):
            channel = None
    if channel is None:
        raise ValueError("role menu channel could not be resolved")
    fetch_message = getattr(channel, "fetch_message", None)
    if fetch_message is None:
        raise ValueError("role menu channel cannot fetch messages")
    message = await _maybe_await(fetch_message(message_id))
    view = build_role_menu_view(menu_id, eligible, mode=mode, loc=loc)
    await _maybe_await(message.edit(embed=build_role_menu_embed(loc), view=view))
    db = getattr(bot, "db", None)
    if db is not None and hasattr(db, "update_role_menu"):
        await _maybe_await(db.update_role_menu(
            menu_id, guild.id, [r.id for r in eligible], mode,
        ))
    else:
        log.warning(
            "role menu message edited but no db.update_role_menu available menu_id=%s guild_id=%s",
            menu_id, getattr(guild, "id", None),
        )
    log.info(
        "role menu edited guild_id=%s channel_id=%s menu_id=%s mode=%s roles=%s",
        guild.id, channel_id, menu_id, mode, len(eligible),
    )
    return menu_id, message


def _web_int_or_none(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def _load_role_menu_publish_request_items():
    """Snapshot the web publish queue as ``(path, record)`` pairs.

    Per-request files are immutable once the API's atomic rename lands
    them, so reading one can never observe a torn write; files that
    fail to parse (or parse to a non-dict) come back as ``(path, None)``
    so the drainer unlinks them instead of letting one corrupt file
    poison every later tick. Temp files from in-flight API writes
    (``.tmp-*``) never match the ``req-*.json`` glob.
    """
    items = []
    try:
        paths = sorted(REQUESTS_DIR.glob("req-*.json"))
    except OSError:
        paths = []
    for path in paths:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            log.warning("dropping unreadable role menu publish request file %s: %s", path, e)
            items.append((path, None))
            continue
        items.append((path, record if isinstance(record, dict) else None))
    return items


def _clear_drained_role_menu_publish_requests(paths) -> None:
    """Unlink exactly the per-request files this tick read.

    A request the API queues during this tick lands as a new filename
    that was not in the snapshot, so it is never unlinked here and is
    drained by a later tick.
    """
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError as e:
            log.warning("could not unlink drained role menu publish request %s: %s", path, e)


class RoleMenus(commands.Cog):
    """Persistent role-menu interactions plus the join auto-role."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        # Started here (not __init__) because some callers construct the
        # cog outside a running event loop; add_cog awaits cog_load.
        if not self.drain_role_menu_publish_requests.is_running():
            self.drain_role_menu_publish_requests.start()

    async def cog_unload(self) -> None:
        self.drain_role_menu_publish_requests.cancel()

    @tasks.loop(seconds=10.0)
    async def drain_role_menu_publish_requests(self) -> None:
        await self.bot.wait_until_ready()
        await self._drain_role_menu_web_publish_requests()

    async def _drain_role_menu_web_publish_requests(self) -> list:
        """Publish role menus queued via the web panel (gate OFF = no-op).

        Snapshots the queue, publishes each resolvable request through
        ``publish_role_menu``, then unlinks exactly the files read.
        Malformed/corrupt requests and unresolvable guild/channel
        targets are logged and dropped so one stale request cannot
        poison every later tick.
        """
        if not role_menu_web_publish_enabled():
            return []
        items = _load_role_menu_publish_request_items()
        if not items:
            return []
        handled = []
        for _path, req in items:
            if not isinstance(req, dict):
                continue
            action = str(req.get("action") or "publish")
            try:
                if action == "edit":
                    result = await self._edit_one_web_role_menu_request(req)
                elif action == "publish":
                    result = await self._publish_one_web_role_menu_request(req)
                else:
                    log.warning("dropping web role menu request with unknown action=%r", action)
                    continue
            except Exception:
                log.exception(
                    "web role menu %s failed (guild_id=%s, menu_id=%s, channel_id=%s)",
                    action, req.get("guild_id"), req.get("menu_id"), req.get("channel_id"),
                )
                result = None
            if result is not None:
                handled.append(result)
        _clear_drained_role_menu_publish_requests([path for path, _req in items])
        return handled

    async def _publish_one_web_role_menu_request(self, req: dict):
        """Validate one web publish request and call ``publish_role_menu``.

        Role eligibility is re-validated here (a role's permissions can
        change after the web request was queued): only roles that
        currently exist in the guild and pass ``partition_menu_roles``
        are passed on. Returns the ``publish_role_menu`` result on
        success, ``None`` when the request is malformed or its
        guild/channel cannot be resolved (the caller still drops it).
        """
        guild_id = _web_int_or_none(req.get("guild_id"))
        channel_id = _web_int_or_none(req.get("channel_id"))
        mode = str(req.get("mode") or "select").strip().lower()
        raw_role_ids = req.get("role_ids")
        if (
            not guild_id or guild_id <= 0
            or not channel_id or channel_id <= 0
            or mode not in WEB_PUBLISH_MODES
            or not isinstance(raw_role_ids, list)
            or not (1 <= len(raw_role_ids) <= WEB_PUBLISH_MAX_ROLES)
        ):
            log.warning("dropping malformed web role menu publish request: %r", req)
            return None
        role_ids = []
        seen = set()
        for raw in raw_role_ids:
            role_id = _web_int_or_none(raw)
            if not role_id or role_id <= 0 or role_id == guild_id or role_id in seen:
                log.warning("dropping web role menu publish request with invalid role id: %r", req)
                return None
            seen.add(role_id)
            role_ids.append(role_id)

        get_guild = getattr(self.bot, "get_guild", None)
        guild = get_guild(guild_id) if get_guild else None
        if guild is None:
            log.warning("dropping web role menu publish for unknown guild_id=%s", guild_id)
            return None

        channel = None
        get_channel = getattr(guild, "get_channel", None)
        if get_channel is not None:
            channel = get_channel(channel_id)
        if channel is None:
            fetch_channel = getattr(self.bot, "fetch_channel", None)
            if fetch_channel is not None:
                try:
                    fetched = fetch_channel(channel_id)
                    channel = await fetched if inspect.isawaitable(fetched) else fetched
                except Exception:
                    channel = None
            # A fetched channel from another guild must never be posted to.
            chan_guild = getattr(channel, "guild", None) if channel else None
            if chan_guild is not None and getattr(chan_guild, "id", None) != guild_id:
                channel = None
        if channel is None or not hasattr(channel, "send"):
            log.warning(
                "dropping web role menu publish for unknown channel_id=%s in guild_id=%s",
                channel_id, guild_id,
            )
            return None

        roles = []
        get_role = getattr(guild, "get_role", None)
        for role_id in role_ids:
            role = get_role(role_id) if get_role is not None else None
            if role is not None:
                roles.append(role)
        eligible, rejected = partition_menu_roles(roles, _bot_top_position(guild))
        if rejected:
            log.warning(
                "web role menu publish dropped ineligible roles guild_id=%s reasons=%s",
                guild_id, [reason for _role, reason in rejected],
            )
        if not eligible:
            log.warning("dropping web role menu publish with no eligible roles guild_id=%s", guild_id)
            return None
        if mode == "buttons" and len(eligible) > WEB_BUTTONS_MAX_ROLES:
            log.warning(
                "dropping web role menu publish: buttons mode allows at most %s roles guild_id=%s",
                WEB_BUTTONS_MAX_ROLES, guild_id,
            )
            return None

        created_by = _web_int_or_none(req.get("requested_by"))
        member = None
        get_member = getattr(guild, "get_member", None)
        if get_member is not None and created_by:
            member = get_member(created_by)
        try:
            loc = await _resolve_loc(self.bot, _AutoRoleInteraction(member, guild))
        except Exception:
            loc = "en"
        return await publish_role_menu(
            self.bot, guild, channel, eligible,
            mode=mode, created_by=created_by, loc=loc,
        )

    async def _edit_one_web_role_menu_request(self, req: dict):
        """Validate one web edit request and call ``edit_role_menu``.

        Resolves the menu by ``menu_id`` + ``guild_id`` (guild-scoped
        ``get_role_menu``, so another guild's panel is invisible and
        dropped), then edits that menu's stored message in place with
        the new roles/mode. Channel is taken from the stored row only
        -- any ``channel_id`` in the request is ignored. Returns the
        ``edit_role_menu`` result on success, ``None`` when malformed
        or unresolvable (the caller still drops/clears the request;
        the stored panel row is left untouched on every failure path,
        including a deleted Discord message).
        """
        guild_id = _web_int_or_none(req.get("guild_id"))
        menu_id = str(req.get("menu_id") or "").strip()
        mode = str(req.get("mode") or "select").strip().lower()
        raw_role_ids = req.get("role_ids")
        if (
            not guild_id or guild_id <= 0
            or not menu_id or len(menu_id) > 64 or not re.fullmatch(r"[A-Za-z0-9_-]+", menu_id)
            or mode not in WEB_PUBLISH_MODES
            or not isinstance(raw_role_ids, list)
            or not (1 <= len(raw_role_ids) <= WEB_PUBLISH_MAX_ROLES)
        ):
            log.warning("dropping malformed web role menu edit request: %r", req)
            return None
        role_ids = []
        seen = set()
        for raw in raw_role_ids:
            role_id = _web_int_or_none(raw)
            if not role_id or role_id <= 0 or role_id == guild_id or role_id in seen:
                log.warning("dropping web role menu edit request with invalid role id: %r", req)
                return None
            seen.add(role_id)
            role_ids.append(role_id)

        get_guild = getattr(self.bot, "get_guild", None)
        guild = get_guild(guild_id) if get_guild else None
        if guild is None:
            log.warning("dropping web role menu edit for unknown guild_id=%s", guild_id)
            return None

        db = getattr(self.bot, "db", None)
        if db is None or not hasattr(db, "get_role_menu"):
            log.warning("dropping web role menu edit without db access menu_id=%s guild_id=%s", menu_id, guild_id)
            return None
        try:
            menu = await _maybe_await(db.get_role_menu(menu_id, str(guild_id)))
        except Exception:
            log.warning("dropping web role menu edit: menu lookup failed menu_id=%s guild_id=%s", menu_id, guild_id, exc_info=True)
            return None
        if not isinstance(menu, dict) or not menu:
            log.warning("dropping web role menu edit for unknown menu_id=%s guild_id=%s", menu_id, guild_id)
            return None
        if not menu.get("channel_id") or not menu.get("message_id"):
            log.warning("dropping web role menu edit: panel has no channel/message menu_id=%s guild_id=%s", menu_id, guild_id)
            return None

        roles = []
        get_role = getattr(guild, "get_role", None)
        for role_id in role_ids:
            role = get_role(role_id) if get_role is not None else None
            if role is not None:
                roles.append(role)
        eligible, rejected = partition_menu_roles(roles, _bot_top_position(guild))
        if rejected:
            log.warning(
                "web role menu edit dropped ineligible roles menu_id=%s guild_id=%s reasons=%s",
                menu_id, guild_id, [reason for _role, reason in rejected],
            )
        if not eligible:
            log.warning("dropping web role menu edit with no eligible roles menu_id=%s guild_id=%s", menu_id, guild_id)
            return None
        if mode == "buttons" and len(eligible) > WEB_BUTTONS_MAX_ROLES:
            log.warning(
                "dropping web role menu edit: buttons mode allows at most %s roles menu_id=%s guild_id=%s",
                WEB_BUTTONS_MAX_ROLES, menu_id, guild_id,
            )
            return None

        created_by = _web_int_or_none(req.get("requested_by"))
        member = None
        get_member = getattr(guild, "get_member", None)
        if get_member is not None and created_by:
            member = get_member(created_by)
        try:
            loc = await _resolve_loc(self.bot, _AutoRoleInteraction(member, guild))
        except Exception:
            loc = "en"
        try:
            return await edit_role_menu(
                self.bot, guild, menu, eligible, mode=mode, loc=loc,
            )
        except Exception:
            # Deleted message / no edit permission / etc.: log and drop;
            # the stored row keeps describing the (now stale) panel.
            log.warning(
                "dropping web role menu edit: message edit failed menu_id=%s guild_id=%s channel_id=%s message_id=%s",
                menu_id, guild_id, menu.get("channel_id"), menu.get("message_id"), exc_info=True,
            )
            return None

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
