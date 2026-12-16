"""flow13-panelperm: panel-permission parity guards + copy wiring.

C1: Discord ``/yetki panel-*`` + prefix ``panel-permission`` must be
true-guild-owner / bot-owner only (mirroring web ``verify_owner_access``);
a guild Administrator who is not the owner must be refused, with an
audit log line, and must not touch ``panel_access_controls``.

C2/C3: the two-tier model must be stated on the grant/revoke surfaces —
web ``PanelAuthPage`` (entry-gate note, revoke note, delete confirm)
localized x5, plus the Discord grant/revoke embeds.

C5: ``/panel-access`` is the primary route; ``/auth`` remains an alias.
"""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import core.checks as checks  # noqa: E402
from Commands.administration.permissions import Permissions  # noqa: E402

GUILD_ID = 999888777666555444
OWNER_ID_X = 222333444555666777
ADMIN_ID = 111222333444555666
BOT_OWNER_ID = 333444555666777888
TARGET_ID = 555666777888999000
LOCALES = ("en", "tr", "de", "es", "fr")


class _FakeAuthor:
    def __init__(self, uid):
        self.id = uid
        self.mention = f"<@{uid}>"

    # Even with administrator=True the panel guard must refuse non-owners.
    guild_permissions = type("P", (), {"administrator": True})()


class _FakeGuild:
    def __init__(self, owner_id):
        self.id = GUILD_ID
        self.owner_id = owner_id


class _FakeUserStyle:  # interaction-style principal (``.user`` not ``.author``)
    def __init__(self, uid):
        self.id = uid


class _FakeInteraction:
    def __init__(self, uid, owner_id):
        self.user = _FakeUserStyle(uid)
        self.guild = _FakeGuild(owner_id)


class _FakeDb:
    def __init__(self):
        self.executed = []

    async def execute(self, *a):
        self.executed.append(a)

    async def fetchall(self, *a):
        return []


class _FakeBot:
    def __init__(self):
        self.db = _FakeDb()


class _FakeCtx:
    def __init__(self, bot, author_id, owner_id=OWNER_ID_X):
        self.bot = bot
        self.author = _FakeAuthor(author_id)
        self.guild = _FakeGuild(owner_id)
        self.interaction = None
        self.command = None
        self.sent = []

    async def send(self, **kw):
        self.sent.append(kw)

    async def defer(self, **kw):
        pass


class _FakeTarget:
    id = TARGET_ID
    mention = f"<@{TARGET_ID}>"


def _sent_description(ctx):
    assert ctx.sent, "expected a denial/success embed to be sent"
    embed = ctx.sent[0].get("embed")
    return getattr(embed, "description", "") or ""


class TestPanelOwnerCheckPredicate(unittest.TestCase):
    def test_guild_owner_passes(self):
        ctx = _FakeCtx(_FakeBot(), OWNER_ID_X)
        self.assertTrue(checks.check_panel_owner_access(ctx))

    def test_administrator_non_owner_fails(self):
        ctx = _FakeCtx(_FakeBot(), ADMIN_ID)
        self.assertFalse(checks.check_panel_owner_access(ctx))

    def test_bot_owner_passes_even_when_not_guild_owner(self):
        ctx = _FakeCtx(_FakeBot(), BOT_OWNER_ID)
        with patch.object(checks, "OWNER_IDS_RAW", str(BOT_OWNER_ID)):
            self.assertTrue(checks.check_panel_owner_access(ctx))

    def test_bot_owner_list_env_does_not_leak_to_admin(self):
        ctx = _FakeCtx(_FakeBot(), ADMIN_ID)
        with patch.object(checks, "OWNER_IDS_RAW", str(BOT_OWNER_ID)):
            self.assertFalse(checks.check_panel_owner_access(ctx))

    def test_interaction_style_principal(self):
        self.assertTrue(checks.check_panel_owner_access(_FakeInteraction(OWNER_ID_X, OWNER_ID_X)))
        self.assertFalse(checks.check_panel_owner_access(_FakeInteraction(ADMIN_ID, OWNER_ID_X)))

    def test_dm_non_bot_owner_fails(self):
        class DmCtx:
            author = _FakeAuthor(ADMIN_ID)
            guild = None

        with patch.object(checks, "OWNER_IDS_RAW", str(BOT_OWNER_ID)):
            self.assertFalse(checks.check_panel_owner_access(DmCtx()))


class TestPanelGrantRevokeGuard(unittest.IsolatedAsyncioTestCase):
    async def test_grant_by_admin_non_owner_is_denied_and_writes_nothing(self):
        bot = _FakeBot()
        cog = Permissions(bot=bot)
        ctx = _FakeCtx(bot, ADMIN_ID)
        with self.assertLogs("Commands.administration.permissions", level="WARNING") as logs:
            await cog._panel_grant(ctx, _FakeTarget(), "write")
        self.assertEqual(bot.db.executed, [])
        self.assertTrue(any("DENIED (non-owner)" in line for line in logs.output))
        self.assertIn("sunucu sahibi", _sent_description(ctx))  # tr fallback locale

    async def test_grant_by_guild_owner_writes_and_audit_logs(self):
        bot = _FakeBot()
        cog = Permissions(bot=bot)
        ctx = _FakeCtx(bot, OWNER_ID_X)
        with self.assertLogs("Commands.administration.permissions", level="INFO") as logs:
            await cog._panel_grant(ctx, _FakeTarget(), "write")
        self.assertEqual(len(bot.db.executed), 1)
        self.assertIn("INSERT INTO panel_access_controls", bot.db.executed[0][0])
        self.assertTrue(any("grant audit" in line for line in logs.output))

    async def test_grant_by_bot_owner_writes(self):
        bot = _FakeBot()
        cog = Permissions(bot=bot)
        ctx = _FakeCtx(bot, BOT_OWNER_ID)
        with patch.object(checks, "OWNER_IDS_RAW", str(BOT_OWNER_ID)):
            await cog._panel_grant(ctx, _FakeTarget(), "read")
        self.assertEqual(len(bot.db.executed), 1)

    async def test_revoke_by_admin_non_owner_is_denied(self):
        bot = _FakeBot()
        cog = Permissions(bot=bot)
        ctx = _FakeCtx(bot, ADMIN_ID)
        await cog.panel_yetki_sil.callback(cog, ctx, _FakeTarget())
        self.assertEqual(bot.db.executed, [])
        self.assertIn("sunucu sahibi", _sent_description(ctx))

    async def test_revoke_by_guild_owner_deletes_and_audit_logs(self):
        bot = _FakeBot()
        cog = Permissions(bot=bot)
        ctx = _FakeCtx(bot, OWNER_ID_X)
        with self.assertLogs("Commands.administration.permissions", level="INFO") as logs:
            await cog.panel_yetki_sil.callback(cog, ctx, _FakeTarget())
        self.assertEqual(len(bot.db.executed), 1)
        self.assertIn("DELETE FROM panel_access_controls", bot.db.executed[0][0])
        self.assertTrue(any("revoke audit" in line for line in logs.output))
        # C3: revoke copy must say downgrade-to-read, not access removal.
        self.assertIn("read", _sent_description(ctx))

    async def test_list_by_admin_non_owner_is_denied(self):
        bot = _FakeBot()
        cog = Permissions(bot=bot)
        ctx = _FakeCtx(bot, ADMIN_ID)
        await cog.panel_yetki_listele.callback(cog, ctx)
        self.assertIn("sunucu sahibi", _sent_description(ctx))

    def test_panel_leaves_carry_two_runtime_checks(self):
        """kumiho_check("owner") (admin-passing) + panel_owner_only_check."""
        from discord.ext import commands as ext_commands

        cog = Permissions(bot=None)
        for cmd in cog.__cog_commands__:
            if isinstance(cmd, ext_commands.HybridGroup) and cmd.name == "yetki":
                for leaf in cmd.commands:
                    if leaf.name.startswith("panel-"):
                        self.assertGreaterEqual(
                            len(leaf.checks), 2,
                            f"{leaf.name} must carry the owner-only panel check too")
            if isinstance(cmd, ext_commands.Group) and cmd.name == "panel-permission":
                self.assertGreaterEqual(len(cmd.checks), 2)
                for leaf in cmd.commands:
                    self.assertGreaterEqual(
                        len(leaf.checks), 2,
                        f"panel-permission {leaf.name} must carry the owner-only check")


class TestGrantRevokeCopyWiring(unittest.TestCase):
    def test_panel_auth_page_renders_both_tier_notes(self):
        src = (PROJECT_ROOT / "web/dashboard/src/pages/PanelAuthPage.jsx").read_text(encoding="utf-8")
        self.assertIn("pages.panelauth.entry_gate_note", src)
        self.assertIn("pages.panelauth.revoke_note", src)
        self.assertIn("pages.panelauth.delete_confirm", src)

    def test_web_locales_state_entry_gate_and_revoke_downgrade_x5(self):
        for loc in LOCALES:
            pages = (PROJECT_ROOT / f"web/dashboard/src/i18n/locales/{loc}/pages.js").read_text(encoding="utf-8")
            with self.subTest(locale=loc):
                self.assertIn("'pages.panelauth.entry_gate_note'", pages)
                self.assertIn("'pages.panelauth.revoke_note'", pages)
                # Entry tier is Discord-gated; grant alone does not admit.
                self.assertIn("Discord", pages)

    def test_web_delete_confirm_says_downgrade_not_removal_x5(self):
        downgrade_markers = {
            "en": "does NOT remove",
            "tr": "erişimini kaldırmaz",
            "de": "NICHT",
            "es": "NO quita",
            "fr": "ne supprime PAS",
        }
        for loc, marker in downgrade_markers.items():
            pages = (PROJECT_ROOT / f"web/dashboard/src/i18n/locales/{loc}/pages.js").read_text(encoding="utf-8")
            with self.subTest(locale=loc):
                self.assertIn("delete_confirm", pages)
                self.assertIn(marker, pages)
                self.assertIn("read", pages)

    def test_bot_locales_grant_and_revoke_state_two_tiers_x5(self):
        for loc in LOCALES:
            data = json.loads((PROJECT_ROOT / f"locales/{loc}.json").read_text(encoding="utf-8"))
            perm = data["perm"]
            with self.subTest(locale=loc):
                self.assertIn("Discord", perm["panel_granted_body"])
                self.assertIn("read", perm["panel_removed_body"])
                self.assertIn("panel_owner_only", perm)

    def test_panel_access_route_alias_and_nav(self):
        app = (PROJECT_ROOT / "web/dashboard/src/App.jsx").read_text(encoding="utf-8")
        self.assertIn('path="panel-access"', app)
        self.assertIn('path="auth"', app)  # legacy alias keeps working
        nav = (PROJECT_ROOT / "web/dashboard/src/components/mainNav.js").read_text(encoding="utf-8")
        self.assertIn("to: '/panel-access'", nav)


if __name__ == "__main__":
    unittest.main()
