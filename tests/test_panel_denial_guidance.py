"""FIX-EMU-A4: pins for the guidance text on panel permission denials.

Shared helper `core.embed.panel_denial_text`: instead of a bare denial, a
title + the required permission/role name + an "ask an administrator" line.
Unit + behaviour (giveaway panel) + source-scan pins.
"""
import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.embed import panel_denial_text  # noqa: E402
from core.i18n import t  # noqa: E402
from tests.test_giveaway_panel import gw, make_env, run  # noqa: E402

ADMIN_ROLE = "errors.panel_required_admin_role"
FORM_ADMIN = "errors.panel_required_form_admin_role"


class TestPanelDenialText(unittest.TestCase):
    def test_all_locales_have_required_lines_and_hint(self):
        expect_admin = {
            "tr": "Yönetici",
            "en": "Administrator",
            "de": "Administrator",
            "fr": "Administrateur",
        }
        for loc in ("tr", "en", "de", "fr"):
            with self.subTest(loc=loc):
                text = panel_denial_text(
                    "setup.common.access_denied", loc, required_key=ADMIN_ROLE
                )
                lines = text.splitlines()
                self.assertEqual(lines[0], t("setup.common.access_denied", loc))
                self.assertIn(expect_admin[loc], lines[1])
                self.assertEqual(
                    lines[2], t("errors.missing_permissions_hint", loc)
                )
                self.assertEqual(len(lines), 3)

    def test_form_admin_role_label(self):
        text = panel_denial_text(
            "forms.review.no_permission_body", "tr", required_key=FORM_ADMIN
        )
        self.assertIn("form yöneticisi rolü", text)

    def test_discord_permission_flag_label_localized(self):
        text_en = panel_denial_text(
            "voice.panel_no_permission", "en", permission="manage_channels"
        )
        self.assertIn("`Manage Channels`", text_en)
        text_tr = panel_denial_text(
            "voice.panel_no_permission", "tr", permission="manage_channels"
        )
        self.assertIn("`Kanalları Yönet`", text_tr)

    def test_unknown_flag_falls_back_to_title_case(self):
        text = panel_denial_text(
            "voice.admin_no_permission", "en", permission="some_new_flag"
        )
        self.assertIn("`Some New Flag`", text)

    def test_no_label_uses_generic_permissions(self):
        text = panel_denial_text("mod.no_permission_panel", "tr")
        self.assertIn(t("errors.generic_permissions", "tr"), text)
        # Guidance is still present: the third line is the "ask an administrator" hint.
        self.assertEqual(
            text.splitlines()[2], t("errors.missing_permissions_hint", "tr")
        )

    def test_locale_keys_exist_all_langs_with_placeholder(self):
        for loc in ("tr", "en", "de", "fr"):
            with self.subTest(loc=loc):
                self.assertIn("{permission}", t("errors.panel_required", loc))
                self.assertTrue(t(ADMIN_ROLE, loc))
                self.assertTrue(t(FORM_ADMIN, loc))


class TestGiveawayPanelDenialGuidance(unittest.TestCase):
    def test_owner_without_permission_sees_what_to_ask(self):
        _g, _u, channel, bot, inter = make_env(clicker_id=42, guild_owner_id=7)
        view = gw.GiveawayStartPanelView(bot, owner_id=42, channel=channel)
        run(view.btn_start.callback(inter))
        self.assertNotIn("send_modal", inter.response.kinds())
        desc = inter.response.calls[0][1]["embed"].description
        # Title + required permission + who to ask (same command-gate tone).
        self.assertIn(t("giveaway.unauthorized_start_body", "tr"), desc)
        self.assertIn("Gereken yetki:", desc)
        self.assertIn(t(ADMIN_ROLE, "tr"), desc)
        self.assertIn(t("errors.missing_permissions_hint", "tr"), desc)


class TestPanelSourcesRouteThroughHelper(unittest.TestCase):
    def test_no_bare_denial_calls_left(self):
        bare = [
            't("setup.common.access_denied"',
            't("voice.admin_no_permission"',
            't("voice.panel_no_permission"',
            '_t("forms.review.no_permission_body"',
            '_t("forms.delete.unauthorized_body"',
            't("giveaway.unauthorized_start_body"',
            '_t("mod.no_permission_panel"',
            't("forums.panel_permission_body"',
            't("forums.panel_permission_body_revoked"',
            't("suggestions.panel_permission_denied"',
            't("leveling.remove_panel.unauthorized_body"',
            't("automod.unauthorized_body"',
        ]
        files = [
            "Commands/administration/setup.py",
            "Commands/administration/moderation.py",
            "Commands/private_voice.py",
            "Commands/forms.py",
            "Commands/giveaways.py",
            "Commands/forums.py",
            "Commands/suggestions.py",
            "Commands/leveling.py",
            "Commands/automod.py",
        ]
        for rel in files:
            with self.subTest(file=rel):
                src = open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8").read()
                self.assertIn("panel_denial_text", src)
                for needle in bare:
                    # The headline key inside the helper call is allowed;
                    # "bare" means appearing on a line without panel_denial_text.
                    for line in src.splitlines():
                        if needle in line and "panel_denial_text" not in line:
                            self.fail(f"{rel}: bare denial left: {line.strip()}")


if __name__ == "__main__":
    unittest.main()
