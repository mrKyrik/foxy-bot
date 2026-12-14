"""Persistent suggestion vote counting (GAP G5 completion).

Pure, Discord-free decision logic for suggestion 👍/👎 reactions.

Policy: one vote per member per suggestion. A member whose vote is
already recorded cannot cast the opposite vote until they remove the
first reaction. Duplicate add events (same choice) are idempotent, and
removing a reaction that was never counted changes nothing. The bot's
own seeded reactions are filtered out by the listener, not here.
"""

from __future__ import annotations

YES_CHOICE = "yes"
NO_CHOICE = "no"
CHOICES = (YES_CHOICE, NO_CHOICE)

YES_EMOJI = "👍"
NO_EMOJI = "👎"
CHOICE_BY_EMOJI = {YES_EMOJI: YES_CHOICE, NO_EMOJI: NO_CHOICE}

EVENT_ADD = "add"
EVENT_REMOVE = "remove"

OUTCOME_COUNTED = "counted"
OUTCOME_ALREADY = "already"
OUTCOME_REJECTED = "rejected"
OUTCOME_REMOVED = "removed"
OUTCOME_IGNORED = "ignored"


def emoji_choice(emoji) -> str | None:
    """Map a reaction emoji (str or partial emoji) to a vote choice."""
    if emoji is None:
        return None
    name = getattr(emoji, "name", None)
    text = name if isinstance(name, str) and name else str(emoji)
    return CHOICE_BY_EMOJI.get(text)


def vote_decision(existing_choice, event_kind: str, choice) -> str:
    """Decide what a reaction event does given the member's stored vote.

    ``existing_choice`` is ``"yes"``/``"no"``/None, ``event_kind`` is
    ``"add"``/``"remove"`` and ``choice`` is the emoji's choice.
    Returns one of the ``OUTCOME_*`` tokens.
    """
    if choice not in CHOICES or event_kind not in (EVENT_ADD, EVENT_REMOVE):
        return OUTCOME_IGNORED
    if existing_choice not in (YES_CHOICE, NO_CHOICE):
        existing_choice = None
    if event_kind == EVENT_ADD:
        if existing_choice is None:
            return OUTCOME_COUNTED
        if existing_choice == choice:
            return OUTCOME_ALREADY
        return OUTCOME_REJECTED
    # remove
    if existing_choice == choice:
        return OUTCOME_REMOVED
    return OUTCOME_IGNORED


def apply_outcome(yes_count: int, no_count: int, outcome: str, choice) -> tuple[int, int]:
    """Return the new (yes, no) counters after ``outcome`` (floored at 0)."""
    yes_count = max(0, int(yes_count or 0))
    no_count = max(0, int(no_count or 0))
    if outcome == OUTCOME_COUNTED:
        if choice == YES_CHOICE:
            yes_count += 1
        elif choice == NO_CHOICE:
            no_count += 1
    elif outcome == OUTCOME_REMOVED:
        if choice == YES_CHOICE:
            yes_count = max(0, yes_count - 1)
        elif choice == NO_CHOICE:
            no_count = max(0, no_count - 1)
    return yes_count, no_count


def parse_counts_row(row) -> tuple[int, int]:
    """Read (yes, no) counters from a DB row (dict-like or tuple)."""
    if row is None:
        return 0, 0
    try:
        yes_val, no_val = row["yes_count"], row["no_count"]
    except (KeyError, IndexError, TypeError):
        try:
            yes_val, no_val = row[0], row[1]
        except (KeyError, IndexError, TypeError):
            return 0, 0
    return max(0, int(yes_val or 0)), max(0, int(no_val or 0))
