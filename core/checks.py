from __future__ import annotations
import os
import json
import logging
import discord
from discord.ext import commands
from discord import app_commands


log = logging.getLogger(__name__)

class _KeyedCheckFailure(Exception):
    """Check failure carrying a locale key instead of fixed user text.

    The locale is unknown at raise time; the error handler renders
    ``key`` with the resolved locale (``t(key, locale, **params)``).
    A positional message may still be passed for logging/back-compat
    (existing callers/tests pass plain strings), but it is never shown
    to users by the central error formatter.
    """

    def __init__(self, *args, key=None, params=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.key = key
        self.params = dict(params or {})


class CommandDisabled(_KeyedCheckFailure, app_commands.CheckFailure, commands.CheckFailure):
    pass

class CommandNotAllowed(_KeyedCheckFailure, app_commands.CheckFailure, commands.CheckFailure):
    pass

OWNER_IDS_RAW = os.getenv("OWNER_ID", "")

# Root permission-key renames (FINAL5): old Turkish root keys -> new keys.
# ``command_permissions.command_name`` rows written under an old key are
# migrated once at startup (see ``migrate_permission_keys``); the same map
# canonicalizes keys in ``_permission_key`` and in ``evaluate_*`` so a
# legacy ``komut_adi`` value can never miss its row.
PERMISSION_KEY_RENAMES = {
    "yetki": "permission",
    "panel-yetki": "panel-permission",
    "komut-kapat": "command-disable",
    "komut-ac": "command-enable",
    "form_olustur": "form_create",
    "form_sil": "form_delete",
    "form_mesaji_gonder": "form_send_message",
    "oda-kurulum": "room-setup",
    "forum_olustur": "forum_create",
    "forum_mesaj": "forum_post",
    "forum_sil": "forum_delete",
    # DEC-D3: the giveaway panel entry command shares the `giveaway` root
    # key, so one panel grant on `giveaway` admits a granted event role to
    # typed/slash start+reroll and to the panel entry alike; pre-existing
    # `giveawaypanel` rows keep working via the legacy reverse probe and
    # are rewritten by migrate_permission_keys at startup.
    "giveawaypanel": "giveaway",
}
_PERMISSION_KEY_REVERSE = {new: old for old, new in PERMISSION_KEY_RENAMES.items()}


def canonical_permission_key(name):
    """Map a legacy (old) permission key to its new root key.

    Exact matches map directly; for a qualified name (``"yetki rol-ekle"``)
    only the root segment is canonicalized and the remainder is kept.
    Unknown keys pass through unchanged; ``None`` passes through as-is.
    """
    if not name or not isinstance(name, str):
        return name
    renamed = PERMISSION_KEY_RENAMES.get(name)
    if renamed is not None:
        return renamed
    root, sep, rest = name.partition(" ")
    renamed_root = PERMISSION_KEY_RENAMES.get(root)
    if renamed_root is not None:
        return renamed_root + sep + rest
    return name


async def migrate_permission_keys(db) -> int:
    """Rename legacy ``command_permissions`` keys once at startup.

    Runs one idempotent ``UPDATE ... SET command_name=new WHERE
    command_name=old`` per rename pair; a missing row is a no-op and a
    failing pair is logged and skipped. This coroutine never raises, so
    a migration failure can never block bot startup. Returns the number
    of pairs whose UPDATE succeeded.
    """
    applied = 0
    for old, new in PERMISSION_KEY_RENAMES.items():
        try:
            await db.execute(
                "UPDATE command_permissions SET command_name = ? WHERE command_name = ?",
                new, old,
            )
            applied += 1
        except Exception:
            log.exception(
                "Permission-key migration failed for %s -> %s; continuing", old, new
            )
    return applied


async def evaluate_kumiho_permissions_for_principal(db, *, user_id, guild_id=None,
                                                    guild_owner_id=None,
                                                    is_administrator=False,
                                                    user_role_ids=(),
                                                    cmd_name: str,
                                                    default_access: str = "public") -> bool:
    """Principal-facts entry point for ``evaluate_kumiho_permissions``.

    FLOW-P3 slice 3C prerequisite (design §3.4): the flow invoke path
    has no ctx/interaction, so it evaluates the rule owner as a plain
    principal. Semantics are identical to the ctx/interaction wrapper
    below (which now delegates here): bot-owner bypass, guild-owner
    bypass, DB ``command_permissions`` row (disabled -> deny, role list
    -> must hold one), Administrator passes defaults, fail-closed on
    DB error. ``db`` is any object with an async ``fetchone`` (the bot
    DB); a missing DB fails closed for non-bypassed principals.
    """
    cmd_name = canonical_permission_key(cmd_name)
    bot_owners = [o.strip() for o in OWNER_IDS_RAW.split(",") if o.strip()]

    # DM usage is always allowed for public commands
    if guild_id is None:
        if default_access == "owner" and str(user_id) not in bot_owners:
            raise CommandNotAllowed(key="errors.admin_or_special_role_required_dm")
        return True

    # The bot owner (super admin) always bypasses
    if str(user_id) in bot_owners:
        return True

    # The guild owner always bypasses
    if guild_owner_id is not None and str(user_id) == str(guild_owner_id):
        return True

    if db is None:
        raise CommandNotAllowed(key="errors.permission_verify_failed")

    # 1) Database check (Web UI / Discord sync)
    try:
        row = await db.fetchone("SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(guild_id), cmd_name)

        if row is None:
            # Legacy fallback: a row written under the pre-rename key (e.g.
            # by the permissions cog's komut_adi canonicalizer, which resolves
            # "yetki" to its root) still applies until startup migration
            # renames it. One extra probe, only for renamed keys.
            legacy_key = _PERMISSION_KEY_REVERSE.get(cmd_name)
            if legacy_key is not None:
                row = await db.fetchone("SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(guild_id), legacy_key)

        if row:
            is_enabled = row[0]
            allowed_roles_str = row[1]

            if int(is_enabled) == 0:
                raise CommandDisabled(key="errors.command_disabled_server")

            if allowed_roles_str and allowed_roles_str != '[]' and allowed_roles_str != '':
                try:
                    allowed_roles = json.loads(allowed_roles_str)
                    if not isinstance(allowed_roles, list):
                        allowed_roles = []
                except json.JSONDecodeError:
                    log.error(f"Invalid JSON format: {allowed_roles_str} (Command: {cmd_name}, Guild: {guild_id})")
                    raise CommandNotAllowed(key="errors.permission_read_failed")

                if allowed_roles:
                    held_role_ids = [str(r) for r in (user_role_ids or ())]
                    has_role = any(r in held_role_ids for r in allowed_roles)
                    if not has_role:
                        raise CommandNotAllowed(key="errors.special_role_required")
                    return True # Role holder: definitely allowed
    except Exception as e:
        if isinstance(e, (CommandDisabled, CommandNotAllowed)):
            raise e
        log.error(f"Database read error [checks.py]: {e}")
        raise CommandNotAllowed(key="errors.permission_verify_failed") from e

    # No custom role restriction or no DB row: fall back to default_access.

    # Administrators pass every default permission (reached only when no
    # special role gate hit them and is_enabled != 0)
    if is_administrator:
        return True

    # 2) Fallback (default access state)
    if default_access == "owner":
        # Reached here: not the bot owner, not the guild owner, not an
        # admin, and no special-role DB row.
        raise CommandNotAllowed(key="errors.admin_or_special_role_required")

    # public: open to everyone
    return True


async def evaluate_kumiho_permissions(interaction_or_ctx, cmd_name: str, default_access: str) -> bool:
    """
    Core Kumiho permission check.

    Looks up the per-guild row in ``command_permissions`` first; when no
    custom row (role restriction or disable) exists, falls back to
    ``default_access`` ("public" or "owner"). Delegates to the
    principal-facts entry point above (FLOW-P3 §3.4 prerequisite).
    """
    if isinstance(interaction_or_ctx, discord.Interaction):
        user = interaction_or_ctx.user
        guild = interaction_or_ctx.guild
        bot = interaction_or_ctx.client
    else:
        user = interaction_or_ctx.author
        guild = interaction_or_ctx.guild
        bot = interaction_or_ctx.bot

    if guild is None:
        return await evaluate_kumiho_permissions_for_principal(
            None, user_id=user.id, guild_id=None,
            cmd_name=cmd_name, default_access=default_access)
    return await evaluate_kumiho_permissions_for_principal(
        getattr(bot, "db", None), user_id=user.id, guild_id=guild.id,
        guild_owner_id=guild.owner_id,
        is_administrator=bool(user.guild_permissions.administrator),
        user_role_ids=[str(r.id) for r in getattr(user, "roles", ()) or ()],
        cmd_name=cmd_name, default_access=default_access)


def _permission_key(command) -> str:
    """Normalize the permission key to the root command.

    For subcommands (``perk color``, ``farm plant``) the panel/DB key is
    the root command (``perk``, ``farm``) so the registry,
    ``command_permissions`` and the web panel all share one key
    (PLAN §1.5). The root key is then canonicalized through
    ``PERMISSION_KEY_RENAMES`` (legacy Turkish roots -> new roots).
    """
    if command is None:
        return "unknown"
    root = getattr(command, "root_parent", None) or command
    key = getattr(root, "qualified_name", None) or getattr(root, "name", "unknown")
    return canonical_permission_key(key)


def kumiho_check(default_access="public"):
    """
    Central permission-check decorator for prefix (legacy) and hybrid commands.
    """
    def decorator(func):
        func.__kumiho_default_access__ = default_access

        async def predicate(ctx):
            cmd_name = _permission_key(ctx.command)
            return await evaluate_kumiho_permissions(ctx, cmd_name, default_access)

        return commands.check(predicate)(func)
    return decorator


def is_guild_or_bot_owner(user_id, guild_owner_id=None) -> bool:
    """True-owner test mirroring the web/API ``verify_owner_access``.

    The web panel reaches "owner" only when Discord reports the user as
    the guild owner (``owned_guilds``) or the user is the bot owner
    (``OWNER_ID``). A guild Administrator does NOT qualify. This helper
    is the Discord-side equivalent for panel-permission management
    (flow13-panelperm C1): ``guild.owner_id`` is the Discord owner, and
    the bot-owner list is the same ``OWNER_ID`` env the checks above use.
    """
    if user_id is None:
        return False
    bot_owners = [o.strip() for o in OWNER_IDS_RAW.split(",") if o.strip()]
    if str(user_id) in bot_owners:
        return True
    return guild_owner_id is not None and str(user_id) == str(guild_owner_id)


def _ctx_principal(ctx_or_interaction):
    user = getattr(ctx_or_interaction, "user", None) or getattr(ctx_or_interaction, "author", None)
    guild = getattr(ctx_or_interaction, "guild", None)
    return user, guild


def check_panel_owner_access(ctx_or_interaction) -> bool:
    """True only for the true guild owner or a bot owner (see above).

    Accepts a commands.Context (``author``/``guild``) or an
    app_commands Interaction (``user``/``guild``). In DMs only a bot
    owner passes (``guild_owner_id`` is None there).
    """
    user, guild = _ctx_principal(ctx_or_interaction)
    if user is None:
        return False
    return is_guild_or_bot_owner(
        getattr(user, "id", None),
        getattr(guild, "owner_id", None) if guild is not None else None,
    )


def panel_owner_only_check():
    """Decorator: restrict a (hybrid/prefix) command to true guild/bot owners.

    Unlike ``kumiho_check("owner")`` — where any Administrator passes the
    default-access fallback — this check never lets an Administrator
    through. Use it, in addition to ``kumiho_check("owner")``, on the
    panel-permission leaves so Discord parity matches the web panel's
    ``verify_owner_access`` (owner-only grant/revoke/list).
    """
    def decorator(func):
        async def predicate(ctx):
            if check_panel_owner_access(ctx):
                return True
            raise CommandNotAllowed(key="perm.panel_owner_only")

        return commands.check(predicate)(func)

    return decorator


def kumiho_app_check(default_access="public"):
    """
    Central permission-check decorator for slash (app) commands.
    """
    def decorator(func):
        func.__kumiho_default_access__ = default_access

        async def predicate(interaction: discord.Interaction):
            cmd_name = _permission_key(interaction.command)
            return await evaluate_kumiho_permissions(interaction, cmd_name, default_access)

        return app_commands.check(predicate)(func)
    return decorator
