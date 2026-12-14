"""Curated guild string-override keys (GAP G16, first slice).

A guild may replace the text of the keys listed here from the setup
panel (Welcome -> Custom texts). The general mechanism is generic --
``core.i18n.t(..., guild_id=...)`` with an override registry filled by
``core.i18n_store`` from the ``guild_string_overrides`` table -- but
only keys whose render path already carries a guild id are wired in
this slice (the new-member welcome / onboarding join path).

Extension point: to widen the slice, add the key here and pass
``guild_id`` at its ``t()`` call site (the caller must already know the
guild, e.g. from ``interaction.guild`` / ``member.guild``). Keys whose
call sites run outside a guild context (DMs, global errors) must stay
out: an override there could never be reached.
"""

from __future__ import annotations

# Dotted locale key -> setup-panel label key (setup.welcome_override.*).
# Insertion order is the panel select order.
OVERRIDABLE_KEYS: dict[str, str] = {
    "tour.welcome_title": "setup.welcome_override.label_welcome_title",
    "tour.welcome_body": "setup.welcome_override.label_welcome_body",
    "tour.welcome_guidance": "setup.welcome_override.label_welcome_guidance",
    "tour.footer_private": "setup.welcome_override.label_footer_private",
    "events.welcome_ping": "setup.welcome_override.label_welcome_ping",
}

# Validated overrides are rejected outside this set so a guild cannot
# store arbitrary keys that no render path will ever read.
OVERRIDABLE_KEY_SET = frozenset(OVERRIDABLE_KEYS)
