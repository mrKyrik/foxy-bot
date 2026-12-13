"""UX-R3FIX4 (F4-R3, E3-5..E3-8) kucuk metin demeti pinleri.

(a) hedef_roller sayısal ID örneği + param_buy_item market ID (slug) örneği,
(b) davet etiketi davetsiz katılımı da kapsar,
(c) cmd.setup/cmd.sync-roles TR düzgün Türkçe,
(d) modpanel aksiyon etiketi yerelleşir (modal başlığı + etiket yardımcısı);
    ham action token'ı dispatch'te aynen kalır.
(e) syntax legend yumuşatıldı: boş bırakınca panel "açılabilir" ya da kullanım
    gösterilir (/pay ve market buy boşta panel açmaz, hata verir).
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
        # SHOP_ITEMS anahtarları slug'dır (sayısal ID değil): örnek gerçek bir anahtar olmalı.
        assert "fishing_rod" in data["economy"]["param_buy_item"], loc


def test_invite_desc_covers_join_without_invite():
    needles = {"tr": "davetli veya davetsiz", "en": "without one", "de": "ohne Einladung"}
    for loc, needle in needles.items():
        data = _loc_data(loc)
        assert needle in data["setup"]["log"]["opt_invite_desc"], loc


def test_setup_and_sync_roles_help_proper_turkish():
    data = _loc_data("tr")
    assert data["cmd"]["setup"]["help"] == "Sunucu kurulum ve yönetim panelini açar."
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
    # Ham token modalda saklanır (dispatch değişmez); yalnız görünen etiket yereldir.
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
