"""UX-R3FIX4 (F4-R3, E3-5..E3-8) small text-bundle pins.

(a) target_roles numeric ID example + param_buy_item market ID (slug) example,
(b) invite label also covers joining without an invite,
(c) cmd.setup/cmd.sync-roles proper Turkish in TR,
(d) modpanel action label is localized (modal title + label helper);
    the raw action token stays unchanged in dispatch.
(e) syntax legend softened: when left empty the panel "can be opened" or usage
    is shown (/pay and market buy do not open a panel when empty, they error).
"""
import json
import os
import sys
from unittest.mock import MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.administration.moderation as mod  # noqa: E402


def _loc_data(loc):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_param_describes_carry_examples():
    for loc in ("tr", "en", "de"):
        data = _loc_data(loc)
        assert "123456789012345678" in data["forms"]["create"]["param_hedef_roller"], loc
        # SHOP_ITEMS keys are slugs (not numeric IDs): the example must be a real key.
        assert "fishing_rod" in data["economy"]["param_buy_item"], loc


def test_invite_desc_covers_join_without_invite():
    needles = {"tr": "davetli veya davetsiz", "en": "without one", "de": "ohne Einladung"}
    for loc, needle in needles.items():
        data = _loc_data(loc)
        assert needle in data["setup"]["log"]["opt_invite_desc"], loc


def test_setup_and_sync_roles_help_proper_turkish():
    data = _loc_data("tr")
    assert data["cmd"]["setup"]["help"] == "Sunucu kurulum ve yönetim panelini açar. Birçok ayar web panelinde de var."
    assert data["cmd"]["sync-roles"]["help"] == "Kullanıcı rollerini veritabanıyla senkronize eder."


def test_mod_action_labels_localized_in_all_locales():
    expected = {
        "tr": {"warn": "Uyarı", "kick": "Atma", "ban": "Yasaklama", "softban": "Softban"},
        "en": {"warn": "Warn", "kick": "Kick", "ban": "Ban", "softban": "Softban"},
        "de": {"warn": "Verwarnung", "kick": "Kick", "ban": "Sperrung", "softban": "Softban"},
    }
    for loc, labels in expected.items():
        for action, label in labels.items():
            assert mod._mod_action_label(action, loc) == label, (loc, action)


def test_reason_modal_title_uses_localized_label():
    member = MagicMock()
    member.display_name = "alex"
    assert mod.ReasonModal("warn", member, MagicMock(), loc="tr").title == "Uyarı - alex"
    assert mod.ReasonModal("warn", member, MagicMock(), loc="de").title == "Verwarnung - alex"
    assert mod.ReasonModal("warn", member, MagicMock(), loc="en").title == "Warn - alex"
    # The raw token is stored in the modal (dispatch unchanged); only the visible label is localized.
    modal = mod.ReasonModal("warn", member, MagicMock(), loc="tr")
    assert modal.action == "warn"


def test_mod_action_label_unknown_falls_back_to_capitalized_token():
    assert mod._mod_action_label("nuke", "tr") == "Nuke"


def test_syntax_legend_softened_not_absolute_panel_claim():
    softened = {"tr": "fiilen zorunludur", "en": "required in practice", "de": "praktisch erforderlich"}
    for loc, needle in softened.items():
        legend = _loc_data(loc)["help"]["syntax_legend"]
        assert needle in legend, loc
        assert "<>" in legend and "[]" in legend, loc
