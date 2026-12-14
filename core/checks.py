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


async def evaluate_kumiho_permissions(interaction_or_ctx, cmd_name: str, default_access: str) -> bool:
    """
    Core Kumiho permission check.

    Looks up the per-guild row in ``command_permissions`` first; when no
    custom row (role restriction or disable) exists, falls back to
    ``default_access`` ("public" or "owner").
    """
    cmd_name = canonical_permission_key(cmd_name)
    if isinstance(interaction_or_ctx, discord.Interaction):
        user = interaction_or_ctx.user
        guild = interaction_or_ctx.guild
        bot = interaction_or_ctx.client
    else:
        user = interaction_or_ctx.author
        guild = interaction_or_ctx.guild
        bot = interaction_or_ctx.bot

    # DM usage is always allowed for public commands
    if not guild:
        if default_access == "owner":
            bot_owners = [o.strip() for o in OWNER_IDS_RAW.split(",") if o.strip()]
            if str(user.id) not in bot_owners:
                raise CommandNotAllowed(key="errors.admin_or_special_role_required_dm")
        return True

    # The bot owner (super admin) always bypasses
    bot_owners = [o.strip() for o in OWNER_IDS_RAW.split(",") if o.strip()]
    if str(user.id) in bot_owners:
        return True

    # The guild owner always bypasses
    if user.id == guild.owner_id:
        return True

    is_admin = user.guild_permissions.administrator

    # 1) Database check (Web UI / Discord sync)
    try:
        row = await bot.db.fetchone("SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(guild.id), cmd_name)

        if row is None:
            # Legacy fallback: a row written under the pre-rename key (e.g.
            # by the permissions cog's komut_adi canonicalizer, which resolves
            # "yetki" to its root) still applies until startup migration
            # renames it. One extra probe, only for renamed keys.
            legacy_key = _PERMISSION_KEY_REVERSE.get(cmd_name)
            if legacy_key is not None:
                row = await bot.db.fetchone("SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id = ? AND command_name = ?", str(guild.id), legacy_key)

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
                    log.error(f"Invalid JSON format: {allowed_roles_str} (Command: {cmd_name}, Guild: {guild.id})")
                    raise CommandNotAllowed(key="errors.permission_read_failed")

                if allowed_roles:
                    user_role_ids = [str(r.id) for r in user.roles]
                    has_role = any(r in user_role_ids for r in allowed_roles)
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
    if is_admin:
        return True

    # 2) Fallback (default access state)
    if default_access == "owner":
        # Reached here: not the bot owner, not the guild owner, not an
        # admin, and no special-role DB row.
        raise CommandNotAllowed(key="errors.admin_or_special_role_required")

    # public: open to everyone
    return True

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
