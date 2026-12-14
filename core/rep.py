"""Reputation (rep) decisions (GAP G20): pure give/cooldown rules.

A member gives +1 rep to another member. The rules are pinned here so
they can be tested without a gateway:

- nobody can rep themselves, and bots cannot receive rep;
- a giver may give at most ``DAILY_LIMIT`` rep per rolling 24h window
  in a guild;
- the same giver->target pair may repeat only after
  ``SAME_TARGET_COOLDOWN_SECONDS`` (24h).

Totals come from the ``rep_events`` ledger in ``core/database.py``;
this module only decides, and computes which threshold roles a total
has earned. Rep is deliberately separate from ragepoints (``Commands/
fun.py``) and from the leveling/invite reward tables: threshold roles
live in ``rep_rewards`` and are permanent once granted.
"""
from __future__ import annotations

import re

DAILY_LIMIT = 5
DAILY_WINDOW_SECONDS = 24 * 60 * 60
SAME_TARGET_COOLDOWN_SECONDS = 24 * 60 * 60

# Verdict strings returned by decide_rep.
OK = "ok"
SELF = "self"
BOT = "bot"
DAILY_LIMIT_REACHED = "daily_limit"
SAME_TARGET_COOLDOWN = "same_target_cooldown"

_PLUS_REP_RE = re.compile(r"^\+rep(?=\s|$)")
_MENTION_RE = re.compile(r"<@!?(\d+)>")


def decide_rep(
    *,
    giver_id,
    target_id,
    target_is_bot=False,
    daily_given_count=0,
    seconds_since_last_pair=None,
    daily_limit=DAILY_LIMIT,
    same_target_cooldown_seconds=SAME_TARGET_COOLDOWN_SECONDS,
) -> str:
    """Decide whether one rep gift is allowed right now.

    Returns one of ``ok``, ``self``, ``bot``, ``daily_limit`` or
    ``same_target_cooldown``. ``seconds_since_last_pair`` is None when
    the giver has never repped this target (or outside the window).
    Checks run cheapest-first: identity, bot, then the daily budget,
    then the pair window. Boundary values are allowed: a pair exactly
    ``same_target_cooldown_seconds`` old may rep again, and the daily
    count only blocks once it has reached ``daily_limit``.
    """
    if giver_id is None or target_id is None:
        return SELF
    if str(giver_id) == str(target_id):
        return SELF
    if target_is_bot:
        return BOT
    try:
        given = int(daily_given_count or 0)
    except (TypeError, ValueError):
        given = 0
    if given >= int(daily_limit):
        return DAILY_LIMIT_REACHED
    if seconds_since_last_pair is not None:
        try:
            elapsed = int(seconds_since_last_pair)
        except (TypeError, ValueError):
            elapsed = None
        if elapsed is not None and elapsed < int(same_target_cooldown_seconds):
            return SAME_TARGET_COOLDOWN
    return OK


def parse_plus_rep(content):
    """Parse a literal ``+rep`` message into a target user id.

    Returns the mentioned user id (str) when ``content`` starts with
    ``+rep`` as a whole word followed by a ``<@id>``/``<@!id>``
    mention. Returns ``""`` when the message is a ``+rep`` attempt
    without a usable mention (the caller sends usage guidance), and
    None when the message is not a ``+rep`` attempt at all (including
    lookalikes such as ``+reputation ...``).
    """
    if not isinstance(content, str):
        return None
    text = content.lstrip()
    match = _PLUS_REP_RE.match(text)
    if match is None:
        return None
    mention = _MENTION_RE.search(text[match.end():])
    return mention.group(1) if mention else ""


def earned_role_ids(total, rewards, held_role_ids=()) -> list:
    """Return role ids whose threshold ``total`` has met and not held.

    ``rewards`` is an iterable of ``(min_rep, role_id)`` pairs (the
    shape returned by ``Database.get_rep_rewards``). Roles already
    held are skipped; the result is ascending by threshold so grants
    happen cheapest-first.
    """
    held = {str(r) for r in (held_role_ids or ())}
    earned = []
    for threshold, role_id in rewards or ():
        try:
            needed = int(threshold)
        except (TypeError, ValueError):
            continue
        if int(total or 0) < needed:
            continue
        if str(role_id) in held:
            continue
        earned.append(role_id)
    return earned


def next_reward(total, rewards):
    """Return the next ``(min_rep, role_id)`` above ``total``, or None."""
    for threshold, role_id in sorted(rewards or (), key=lambda r: int(r[0])):
        if int(threshold) > int(total or 0):
            return (int(threshold), str(role_id))
    return None


def sort_leaderboard(rows) -> list:
    """Sort ``(user_id, total)`` rows best-first with a stable tiebreak.

    Primary key is the rep total descending; ties break by user id
    ascending so the order is deterministic for equal totals.
    """
    def _key(row):
        user_id, total = row[0], row[1]
        return (-int(total or 0), str(user_id))

    return sorted(rows or (), key=_key)
