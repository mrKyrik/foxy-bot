"""GAP-3 (G8) appeals pins: template, case link, decision DM hardening.

Covers the ready-made appeal form (``appeal-1`` convention), the
warn-case linkage parsed from the first answer, the suggestion-style
DM recipient resolution (banned/uncached submitters), and the web
panel one-click template button.
"""
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.forms as forms  # noqa: E402


class FakeDB:
    def __init__(self, row=None, raises=False):
        self.row = row
        self.raises = raises
        self.calls = []

    async def fetchone(self, sql, *args):
        self.calls.append((sql, args))
        if self.raises:
            raise RuntimeError("db down")
        return self.row


WARN_ROW = {
    "warn_id": 12,
    "user_id": "555",
    "mod_id": "999",
    "reason": "spam",
    "timestamp": "2026-12-01 10:00:00",
}


class TestAppealTemplate(unittest.TestCase):
    def test_is_appeal_form_convention(self):
        self.assertTrue(forms.is_appeal_form({"form_id": "appeal-1"}))
        self.assertTrue(forms.is_appeal_form({"form_id": "appeal-2"}))
        self.assertFalse(forms.is_appeal_form({"form_id": "yetkili-alim-1"}))
        self.assertFalse(forms.is_appeal_form({"form_id": "basvuru"}))
        self.assertFalse(forms.is_appeal_form({}))
        self.assertFalse(forms.is_appeal_form(None))

    def test_template_shape_all_locales(self):
        for loc in ("tr", "en", "de", "fr"):
            tmpl = forms.appeal_template(loc)
            self.assertEqual(tmpl["form_id"], "appeal-1", loc)
            self.assertEqual(len(tmpl["questions"]), 5, loc)
            self.assertLessEqual(len(tmpl["title"]), 45, loc)
            for q in tmpl["questions"]:
                # Discord modal labels are truncated at 45 chars.
                self.assertLessEqual(len(q["question_text"]), 45, (loc, q))
            self.assertIn("#12", tmpl["questions"][0]["question_text"], loc)

    def test_extract_case_ref(self):
        self.assertEqual(forms.extract_case_ref("#12"), 12)
        self.assertEqual(forms.extract_case_ref("kayit #7 hakkinda itiraz"), 7)
        self.assertEqual(forms.extract_case_ref("12"), 12)
        self.assertEqual(forms.extract_case_ref("  #42  "), 42)
        self.assertEqual(forms.extract_case_ref("#12 ve #13"), 12)
        self.assertIsNone(forms.extract_case_ref(""))
        self.assertIsNone(forms.extract_case_ref(None))
        self.assertIsNone(forms.extract_case_ref("haksiz buluyorum"))
        self.assertIsNone(forms.extract_case_ref("12.5"))

    def test_locale_keys_complete_x4(self):
        expected = None
        for loc in ("tr", "en", "de", "fr"):
            with open(
                os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8"
            ) as fh:
                appeal = json.load(fh)["forms"]["appeal"]
            if expected is None:
                expected = set(appeal)
            self.assertEqual(set(appeal), expected, loc)
            for key in (
                "case_found_body",
                "case_not_found_body",
                "case_mismatch_body",
                "template_created_body",
                "template_exists_body",
            ):
                self.assertTrue(appeal[key].endswith("."), (loc, key, appeal[key]))


class TestAppealCaseLookup(unittest.IsolatedAsyncioTestCase):
    async def test_found_own_case(self):
        db = FakeDB(row=dict(WARN_ROW))
        case_id, row, status = await forms.lookup_appeal_case(db, 777, 555, "#12")
        self.assertEqual(status, "found")
        self.assertEqual(case_id, 12)
        self.assertEqual(row["reason"], "spam")
        sql, args = db.calls[0]
        self.assertIn("FROM warns", sql)
        self.assertEqual(args, (12, "777"))

    async def test_mismatch_other_members_case(self):
        db = FakeDB(row=dict(WARN_ROW))
        case_id, row, status = await forms.lookup_appeal_case(db, 777, 111, "#12")
        self.assertEqual(status, "mismatch")
        self.assertEqual(case_id, 12)
        self.assertIsNone(row)

    async def test_not_found_and_no_ref(self):
        db = FakeDB(row=None)
        _, _, status = await forms.lookup_appeal_case(db, 777, 555, "#99")
        self.assertEqual(status, "not_found")
        _, _, status = await forms.lookup_appeal_case(db, 777, 555, "haksiz")
        self.assertEqual(status, "no_ref")
        self.assertEqual(len(db.calls), 1)

    async def test_db_failure_degrades_to_not_found(self):
        db = FakeDB(raises=True)
        _, _, status = await forms.lookup_appeal_case(db, 777, 555, "#12")
        self.assertEqual(status, "not_found")

    async def test_missing_db_degrades_to_not_found(self):
        _, _, status = await forms.lookup_appeal_case(None, 777, 555, "#12")
        self.assertEqual(status, "not_found")


class TestResolveDMRecipient(unittest.IsolatedAsyncioTestCase):
    async def test_client_cache_hit(self):
        client = MagicMock()
        cached = MagicMock()
        client.get_user.return_value = cached
        result = await forms.resolve_dm_recipient(client, MagicMock(), 555)
        self.assertIs(result, cached)

    async def test_guild_member_cache_hit(self):
        client = MagicMock()
        client.get_user.return_value = None
        member = MagicMock()
        guild = MagicMock()
        guild.get_member.return_value = member
        result = await forms.resolve_dm_recipient(client, guild, 555)
        self.assertIs(result, member)

    async def test_banned_member_falls_back_to_fetch_user(self):
        client = MagicMock()
        client.get_user.return_value = None
        fetched = MagicMock()
        client.fetch_user = AsyncMock(return_value=fetched)
        guild = MagicMock()
        guild.get_member.return_value = None
        guild.fetch_member = AsyncMock(side_effect=discord.NotFound(
            SimpleNamespace(status=404, reason="Unknown Member"), "not a member"))
        result = await forms.resolve_dm_recipient(client, guild, 555)
        self.assertIs(result, fetched)
        client.fetch_user.assert_awaited_once_with(555)

    async def test_unresolvable_returns_none(self):
        client = MagicMock()
        client.get_user.return_value = None
        client.fetch_user = AsyncMock(side_effect=RuntimeError("boom"))
        guild = MagicMock()
        guild.get_member.return_value = None
        guild.fetch_member = AsyncMock(side_effect=RuntimeError("boom"))
        self.assertIsNone(await forms.resolve_dm_recipient(client, guild, 555))
        self.assertIsNone(await forms.resolve_dm_recipient(None, None, 555))


class TestReasonModalDMHardening(unittest.IsolatedAsyncioTestCase):
    async def test_generic_dm_failure_never_breaks_decision(self):
        msg = MagicMock()
        msg.embeds = [discord.Embed(title="itiraz")]
        msg.edit = AsyncMock()
        modal = forms.ReasonModal("reject", 222, msg, {"title": "Ceza"}, None, MagicMock())
        modal.reason_input = SimpleNamespace(value="yetersiz kanit")

        interaction = MagicMock()
        interaction.response.defer = AsyncMock()
        interaction.user.mention = "<@111>"
        dm = MagicMock()
        dm.send = AsyncMock(side_effect=RuntimeError("network down"))
        interaction.client.get_user.return_value = dm

        with self.assertLogs(forms.log, level="WARNING") as cm:
            await modal.on_submit(interaction)
        self.assertTrue(any("form DM could not be sent" in line for line in cm.output))
        # The decision itself was still applied to the review message.
        msg.edit.assert_awaited_once()


class TestPanelAppealTemplatePin(unittest.TestCase):
    def test_panel_template_button_and_questions(self):
        path = os.path.join(
            PROJECT_ROOT, "web", "dashboard", "src", "pages", "FormManagementPage.jsx"
        )
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("openAppealTemplate", src)
        # Post flow8-i18n-pages the visible strings live in the tr pages
        # locale (single-sourced via t()); pin the keys here and the
        # literal Turkish texts in locales/tr/pages.js.
        self.assertIn("pages.formmgmt.appeal_template_button", src)
        self.assertIn("pages.formmgmt.appeal_question", src)
        tr_pages_path = os.path.join(
            PROJECT_ROOT, "web", "dashboard", "src", "i18n", "locales", "tr", "pages.js"
        )
        with open(tr_pages_path, encoding="utf-8") as fh:
            tr_pages = fh.read()
        self.assertIn("İtiraz Şablonunu Kur", tr_pages)
        self.assertIn("form_id: 'appeal-1'", src)
        self.assertIn("auto_approve: 0", src)
        # Panel questions must match the Turkish bot template exactly.
        for q in forms.appeal_template("tr")["questions"]:
            self.assertIn(q["question_text"], tr_pages)


if __name__ == "__main__":
    unittest.main()
