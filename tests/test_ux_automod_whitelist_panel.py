"""UX-N: AutoMod whitelist domain panel (Add modal / Remove Select+confirmation).

No live Discord connection: AsyncMock is used on interaction/cog,
DB_FILE is redirected to a temporary file (the real Data/automod.json is
not touched).
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.automod as mod  # noqa: E402

GUILD_ID = 555


def make_bot():
    bot = MagicMock()
    bot.user = None
    return bot


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.guild = MagicMock()
    interaction.guild.id = GUILD_ID
    return interaction


def allow_panel():
    return patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True))


def deny_panel():
    return patch.object(
        mod, "evaluate_kumiho_permissions",
        new=AsyncMock(side_effect=Exception("yetki yok")))


class PanelDbCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_db = mod.DB_FILE
        mod.DB_FILE = Path(self._tmpdir.name) / "automod.json"
        self.addCleanup(self._restore)

    def _restore(self):
        mod.DB_FILE = self._orig_db
        self._tmpdir.cleanup()

    def seed(self, domains):
        data = {"whitelist": {str(GUILD_ID): list(domains)}}
        mod.DB_FILE.write_text(json.dumps(data), encoding="utf-8")

    def stored(self):
        return json.loads(mod.DB_FILE.read_text(encoding="utf-8"))


class TestDomainValidation(unittest.TestCase):
    def test_valid_domains_normalized(self):
        cases = {
            "google.com": "google.com",
            "  Google.COM  ": "google.com",
            "https://example.com/sayfa?x=1": "example.com",
            "http://sub.ornek.com.tr": "sub.ornek.com.tr",
            "example.com.": "example.com",
            "example.com:8443": "example.com",
        }
        for raw, expected in cases.items():
            self.assertEqual(mod._normalize_whitelist_domain(raw), expected, raw)

    def test_invalid_domains_rejected(self):
        for raw in (None, "", "   ", "google", "google.c", "g oogle.com",
                    "*.google.com", "-bad.com", "bad-.com", "goo..gle.com",
                    "google_com", "google.com/path with space"):
            self.assertIsNone(mod._normalize_whitelist_domain(raw), repr(raw))


class TestEntryCommand(PanelDbCase):
    def test_prefix_only_no_slash_node(self):
        cog = mod.AutoMod(make_bot())
        cmd = cog.whitelist_panel
        # Plain prefix command: must not be hybrid/AppCommand (slash nodes +0).
        self.assertTrue(callable(cmd.callback))
        self.assertIsNone(getattr(cmd, "app_command", None))
        self.assertNotIn("whitelistpanel", [
            c.name for c in cog.__cog_app_commands__ or []])

    async def test_entry_defers_first_and_sends_panel(self):
        cog = mod.AutoMod(make_bot())
        cog.bot = make_bot()
        ctx = MagicMock()
        ctx.author.id = 111
        ctx.guild.id = GUILD_ID
        ctx.guild.name = "Test Sunucusu"
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock()
        ctx.interaction = None
        self.seed(["google.com"])
        await cmd_callback(cog, ctx)
        ctx.defer.assert_awaited_once()
        ctx.send.assert_awaited_once()
        kwargs = ctx.send.call_args.kwargs
        self.assertIsInstance(kwargs["view"], mod.AutoModWhitelistPanelView)
        self.assertIn("google.com", (kwargs["embed"].description or "") +
                      str([f.value for f in kwargs["embed"].fields]))


async def cmd_callback(cog, ctx):
    # Run the command body by passing it through the decorator layers.
    await cog.whitelist_panel.callback(cog, ctx)


class TestAddFlow(PanelDbCase):
    async def test_panel_ekle_button_opens_modal(self):
        view = mod.AutoModWhitelistPanelView(make_bot(), 111, GUILD_ID)
        interaction = make_interaction()
        with allow_panel():
            await view.btn_add.callback(interaction)
        interaction.response.send_modal.assert_awaited_once()
        self.assertIsInstance(interaction.response.send_modal.call_args.args[0],
                              mod._WhitelistDomainModal)

    async def test_panel_ekle_unauthorized_no_modal(self):
        view = mod.AutoModWhitelistPanelView(make_bot(), 111, GUILD_ID)
        interaction = make_interaction()
        with deny_panel():
            await view.btn_add.callback(interaction)
        interaction.response.send_modal.assert_not_called()
        interaction.response.send_message.assert_awaited_once()

    async def test_panel_other_user_blocked(self):
        view = mod.AutoModWhitelistPanelView(make_bot(), 111, GUILD_ID)
        interaction = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))
        with allow_panel():
            await view.btn_add.callback(interaction)
        interaction.response.send_modal.assert_not_called()

    async def test_modal_adds_domain_and_saves(self):
        self.seed([])
        modal = mod._WhitelistDomainModal(make_bot(), 111, GUILD_ID)
        modal.domain_input = SimpleNamespace(value="https://Example.COM/sayfa")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["example.com"])

    async def test_modal_invalid_domain_no_write(self):
        self.seed([])
        modal = mod._WhitelistDomainModal(make_bot(), 111, GUILD_ID)
        modal.domain_input = SimpleNamespace(value="gecersiz alan")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], [])

    async def test_modal_duplicate_no_write(self):
        self.seed(["google.com"])
        modal = mod._WhitelistDomainModal(make_bot(), 111, GUILD_ID)
        modal.domain_input = SimpleNamespace(value="google.com")
        interaction = make_interaction()
        with allow_panel():
            await modal.on_submit(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["google.com"])

    async def test_modal_unauthorized_no_write(self):
        self.seed([])
        modal = mod._WhitelistDomainModal(make_bot(), 111, GUILD_ID)
        modal.domain_input = SimpleNamespace(value="google.com")
        interaction = make_interaction()
        with deny_panel():
            await modal.on_submit(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], [])


class TestRemoveFlow(PanelDbCase):
    async def test_kaldir_button_shows_select(self):
        self.seed(["google.com", "example.com"])
        view = mod.AutoModWhitelistPanelView(make_bot(), 111, GUILD_ID)
        interaction = make_interaction()
        with allow_panel():
            await view.btn_remove.callback(interaction)
        interaction.response.defer.assert_awaited_once()
        select_view = interaction.followup.send.call_args.kwargs["view"]
        selects = [c for c in select_view.children if isinstance(c, mod._WhitelistRemoveSelect)]
        self.assertEqual(len(selects), 1)
        self.assertEqual([o.value for o in selects[0].options],
                         ["google.com", "example.com"])

    async def test_kaldir_empty_list_no_select(self):
        self.seed([])
        view = mod.AutoModWhitelistPanelView(make_bot(), 111, GUILD_ID)
        interaction = make_interaction()
        with allow_panel():
            await view.btn_remove.callback(interaction)
        sent_view = interaction.followup.send.call_args.kwargs.get("view")
        self.assertIsNone(sent_view)

    async def test_select_shows_confirm_not_direct_remove(self):
        self.seed(["google.com"])
        select = mod._WhitelistRemoveSelect(make_bot(), 111, GUILD_ID, ["google.com"])
        select._values = ["google.com"]
        interaction = make_interaction()
        with allow_panel():
            await select.callback(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["google.com"])
        confirm = interaction.followup.send.call_args.kwargs["view"]
        self.assertIsInstance(confirm, mod._WhitelistRemoveConfirmView)
        self.assertEqual(confirm.domain, "google.com")

    async def test_confirm_removes_domain(self):
        self.seed(["google.com", "example.com"])
        view = mod._WhitelistRemoveConfirmView(make_bot(), 111, GUILD_ID, "google.com")
        interaction = make_interaction()
        with allow_panel():
            await view.btn_confirm.callback(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["example.com"])

    async def test_cancel_keeps_domain(self):
        self.seed(["google.com"])
        view = mod._WhitelistRemoveConfirmView(make_bot(), 111, GUILD_ID, "google.com")
        interaction = make_interaction()
        with allow_panel():
            await view.btn_cancel.callback(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["google.com"])

    async def test_confirm_other_user_blocked_and_unauthorized_no_write(self):
        self.seed(["google.com"])
        view = mod._WhitelistRemoveConfirmView(make_bot(), 111, GUILD_ID, "google.com")
        other = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(other))
        with allow_panel():
            await view.btn_confirm.callback(other)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["google.com"])

        view2 = mod._WhitelistRemoveConfirmView(make_bot(), 111, GUILD_ID, "google.com")
        interaction = make_interaction()
        with deny_panel():
            await view2.btn_confirm.callback(interaction)
        self.assertEqual(self.stored()["whitelist"][str(GUILD_ID)], ["google.com"])


if __name__ == "__main__":
    unittest.main()
