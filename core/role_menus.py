"""Pure helpers for role menus and the join auto-role (GAP-1, first slice).

Kept free of discord.py object construction so the toggle/eligibility
rules can be unit-tested with plain fake objects: a "role" here is any
object exposing ``id``, ``position``, ``managed``, ``permissions`` and
optionally ``is_default()`` (discord.Role satisfies all of these).
"""
from __future__ import annotations


def role_ineligible_reason(role, bot_top_position=None):
    """Return the reason key when ``role`` must never be self-granted.

    A role is ineligible when it is missing (deleted), the @everyone
    default role, bot-managed, administrator-bearing, or not strictly
    below the bot's top role (Discord would reject the grant anyway).
    Returns ``None`` when the role is eligible. Reason keys map to the
    ``role_menu.error_*`` locale entries in the callers.
    """
    if role is None:
        return "missing"
    is_default = getattr(role, "is_default", None)
    if callable(is_default):
        try:
            if is_default():
                return "default"
        except Exception:
            pass
    if getattr(role, "managed", False):
        return "managed"
    perms = getattr(role, "permissions", None)
    if perms is not None and getattr(perms, "administrator", False):
        return "administrator"
    if bot_top_position is not None:
        position = getattr(role, "position", None)
        if position is not None and position >= bot_top_position:
            return "hierarchy"
    return None


def partition_menu_roles(roles, bot_top_position=None):
    """Split ``roles`` into ``(eligible, rejected)``.

    ``rejected`` holds ``(role, reason_key)`` pairs in input order so the
    setup panel can tell the admin exactly which roles were refused.
    """
    eligible = []
    rejected = []
    for role in roles or []:
        reason = role_ineligible_reason(role, bot_top_position)
        if reason is None:
            eligible.append(role)
        else:
            rejected.append((role, reason))
    return eligible, rejected


def compute_toggle(member_role_ids, menu_role_ids, selected_ids):
    """Diff a select-menu submission against the member's current roles.

    Returns ``(to_add, to_remove)`` as lists of role ids in menu order:
    selected-and-missing roles are added, menu roles the member holds
    but did not select are removed. Ids outside the menu are ignored on
    both sides, so a forged submission cannot touch other roles.
    """
    member = {int(r) for r in member_role_ids or []}
    selected = {int(r) for r in selected_ids or []}
    to_add = []
    to_remove = []
    for role_id in menu_role_ids or []:
        role_id = int(role_id)
        if role_id in selected and role_id not in member:
            to_add.append(role_id)
        elif role_id not in selected and role_id in member:
            to_remove.append(role_id)
    return to_add, to_remove
