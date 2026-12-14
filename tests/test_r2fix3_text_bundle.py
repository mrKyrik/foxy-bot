"""UX-R2FIX3 (F5-R2/F6-R2) text bundle pins.

Regression for small text fixes: ticket button name same as in the body,
hint on special-role error, single ** in cooldown, rank usage TR [@member],
remaining in xp_value, timeout duration-language sentence, syntax legend
in 3 locales. Expected Turkish literals below are kept unchanged.
"""
import json
import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _loc_data(loc):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_ticket_description_names_real_button_label():
    for loc in ("tr", "en", "de"):
        data = _loc_data(loc)
        label = data["setup"]["ticket"]["send_panel_btn"].replace("📩 ", "").strip()
        desc = data["ticket"]["setup_description"]
        assert f"**{label}**" in desc, (loc, label, desc)


def test_special_role_required_has_admin_hint():
    hints = {
        "tr": "sunucu yöneticisinden isteyebilirsin",
        "en": "ask a server administrator",
        "de": "Server-Administrator",
    }
    for loc, hint in hints.items():
        data = _loc_data(loc)
        assert hint in data["errors"]["special_role_required"], loc


def test_duration_family_has_no_bold_wrapper():
    # cooldown_body already wraps in **{wait}**; duration formats must be plain
    # (otherwise **** raw output, E2-12).
    for loc in ("tr", "en", "de"):
        data = _loc_data(loc)
        for key in ("duration_seconds", "duration_minutes", "duration_minutes_seconds"):
            assert "**" not in data["errors"][key], (loc, key)
        assert "**{wait}**" in data["errors"]["cooldown_body"], loc


def test_rank_usage_line_tr_uses_member():
    data = _loc_data("tr")
    assert data["leveling"]["rank"]["usage_line"] == "{prefix}rank [@member]"


def test_xp_value_shows_remaining_in_all_locales():
    for loc in ("tr", "en", "de"):
        data = _loc_data(loc)
        assert "{remaining}" in data["leveling"]["rank"]["xp_value"], loc


def test_timeout_help_states_panel_vs_command_duration():
    for loc in ("tr", "en", "de"):
        data = _loc_data(loc)
        assert "`1d2h30m`" in data["cmd"]["timeout"]["help"], loc
        assert "`1d2h30m`" in data["mod"]["usage_timeout_desc"], loc


def test_syntax_legend_exists_in_all_locales():
    for loc in ("tr", "en", "de"):
        data = _loc_data(loc)
        legend = data["help"]["syntax_legend"]
        assert "<>" in legend and "[]" in legend, loc
