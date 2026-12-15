"""FIX-R8-A1: setup-panel permission grant flow (selects + Save button).

Acceptance pins:
- Baseline: a non-admin moderator role WITHOUT a grant is denied by the
  ``purge`` owner gate (``evaluate_kumiho_permissions`` raises
  ``CommandNotAllowed``) — the grant-less base denial is preserved.
- Panel path: picking the role in the RoleSelect, ``purge`` in the
  command select and pressing Save writes the same
  ``command_permissions`` row shape the prefix ``permission add`` body
  writes (``is_enabled=1``, JSON string role-id list), the refreshed
  panel embed lists the new grant, and a fresh moderator session
  holding the role now passes the purge gate.
- Same-record semantics: the prefix `permission add` body and the panel
  write/read the very same row (append, no duplicates, one row).
- Setup main dropdown offers the ``permissions`` category and opens the
  guarded panel; an unrelated role stays denied after the grant.
- Locale keys exist in en/tr as full sentences; de/fr fall back to en
  until the integrator key-merge.

Run: python -m pytest tests/test_setup_permission_grant.py -q
"""
import asyncio
import json
import os
import sqlite3
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.administration.setup as setup  # noqa: E402
from Commands.administration.permissions import Permissions  # noqa: E402
from core.checks import CommandNotAllowed, evaluate_kumiho_permissions  # noqa: E402
from core.i18n import t  # noqa: E402

GUILD_ID = 123
MODERATOR_ROLE_ID = 4002
OTHER_ROLE_ID = 9999


class SqliteDB:
    """Real sqlite ``command_permissions`` store behind the bot.db
    fetchone/fetchall/execute surface (tuple rows, product shapes)."""

    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(
            "CREATE TABLE command_permissions (guild_id TEXT, command_name TEXT, "
            "is_enabled INTEGER, allowed_roles TEXT, PRIMARY KEY (guild_id, command_name))"
        )
        self.conn.commit()

    async def fetchone(self, sql, *args):
        return self.conn.execute(sql, args).fetchone()

    async def fetchall(self, sql, *args):
        return self.conn.execute(sql, args).fetchall()

    async def execute(self, sql, *args):
        self.conn.execute(sql, args)
        self.conn.commit()

    def row(self, command_name):
        return self.conn.execute(
            "SELECT is_enabled, allowed_roles FROM command_permissions "
            "WHERE guild_id=? AND command_name=?",
            (str(GUILD_ID), command_name),
        ).fetchone()


def _command_stub(name):
    return SimpleNamespace(name=name, qualified_name=name, root_parent=None)


def _fake_bot(db, command_names=("purge", "warn", "setup")):
    commands_list = [_command_stub(n) for n in command_names]
    return SimpleNamespace(
        db=db,
        get_commands=lambda: list(commands_list),
        get_command=lambda name: _command_stub(name),
        tree=SimpleNamespace(get_commands=lambda: list(commands_list)),
    )


class _FakeResponse:
    def __init__(self):
        self.edits = []
        self.sent = []

    async def edit_message(self, *args, **kwargs):
        self.edits.append(kwargs)

    async def defer(self, **kwargs):
        pass

    async def send_message(self, *args, **kwargs):
        self.sent.append((args, kwargs))


class _FakeFollowup:
    async def send(self, *args, **kwargs):
        return None


def _fake_interaction(db, user_id=111):
    interaction = SimpleNamespace(
        guild=SimpleNamespace(id=GUILD_ID, owner_id=424242),
        user=SimpleNamespace(id=user_id),
        response=_FakeResponse(),
        followup=_FakeFollowup(),
    )
    interaction.edits = []

    async def _edit_original(**kwargs):
        interaction.edits.append(kwargs)

    interaction.edit_original_response = _edit_original
    return interaction


def _moderator_ctx(db, role_id=MODERATOR_ROLE_ID, *, is_admin=False):
    user = SimpleNamespace(
        id=222,
        guild_permissions=SimpleNamespace(administrator=is_admin),
        roles=[SimpleNamespace(id=role_id)],
    )
    guild = SimpleNamespace(id=GUILD_ID, owner_id=424242)
    bot = SimpleNamespace(db=db)
    return SimpleNamespace(author=user, guild=guild, bot=bot)


async def _panel_grant(db, command_name, role_id):
    """Drive the real panel components: role select -> command select -> Save."""
    bot = _fake_bot(db)
    view = setup.PermissionSetupView(bot, loc="en")
    interaction = _fake_interaction(db)

    role_select = next(c for c in view.children if isinstance(c, discord.ui.RoleSelect))
    role_select._values = [SimpleNamespace(id=role_id)]  # discord.py Select.values is read-only
    await role_select.callback(interaction)

    command_select = next(
        c for c in view.children
        if isinstance(c, discord.ui.Select) and not isinstance(c, discord.ui.RoleSelect)
    )
    command_select._values = [command_name]
    await command_select.callback(interaction)

    save_buttons = [
        c for c in view.children
        if isinstance(c, discord.ui.Button) and not c.disabled
    ]
    assert save_buttons, "Save button must enable once role+command are picked"
    await view.save_setup(interaction)
    return view, interaction


class TestPanelGrantPins(unittest.TestCase):
    def test_panel_grant_opens_purge_for_moderator(self):
        db = SqliteDB()

        async def _run():
            # Baseline: grant-less moderator is denied at the purge gate.
            with self.assertRaises(CommandNotAllowed):
                await evaluate_kumiho_permissions(
                    _moderator_ctx(db), "purge", "owner"
                )

            view, interaction = await _panel_grant(db, "purge", MODERATOR_ROLE_ID)

            # Exact product row shape, identical to the prefix grant body.
            self.assertEqual(db.row("purge"), (1, '["4002"]'))

            # The refreshed panel shows the grant and the saved line.
            self.assertEqual(view.grants, [("purge", ["4002"])])
            self.assertTrue(interaction.edits)
            description = interaction.edits[-1]["embed"].description or ""
            self.assertIn("`/purge`", description)
            self.assertIn("<@&4002>", description)
            # Single-layer only: the saved line and the grant list each
            # wrap the raw role id exactly once (no <@&<@&4002>> nesting).
            self.assertNotIn("<@&<@&", description)
            self.assertEqual(description.count("<@&4002>"), 2)

            # Fresh moderator session holding the role now passes the gate.
            self.assertTrue(
                await evaluate_kumiho_permissions(
                    _moderator_ctx(db), "purge", "owner"
                )
            )

        asyncio.run(_run())

    def test_saved_confirmation_renders_single_layer_role_mention(self):
        """FIX-R9-COSMETIC pin: the Save confirmation must not nest the
        role mention. The locale template already wraps the raw role id
        in ``<@&...>``; the caller passes the raw id (see the ticket /
        automod / level saved lines, which all feed raw ids into their
        mention-wrapping templates)."""
        db = SqliteDB()

        async def _run():
            view, interaction = await _panel_grant(db, "purge", MODERATOR_ROLE_ID)
            self.assertEqual(
                view._saved_line,
                "Kaydedildi: <@&4002> rolü artık `/purge` komutunu kullanabilir.",
            )
            description = interaction.edits[-1]["embed"].description or ""
            self.assertNotIn("<@&<@&4002>>", description)

        asyncio.run(_run())

    def test_grantless_other_role_stays_denied(self):
        db = SqliteDB()

        async def _run():
            # Admin path unchanged (no restriction row yet: admin passes).
            self.assertTrue(
                await evaluate_kumiho_permissions(
                    _moderator_ctx(db, OTHER_ROLE_ID, is_admin=True), "purge", "owner"
                )
            )
            await _panel_grant(db, "purge", MODERATOR_ROLE_ID)
            with self.assertRaises(CommandNotAllowed):
                await evaluate_kumiho_permissions(
                    _moderator_ctx(db, OTHER_ROLE_ID), "purge", "owner"
                )

        asyncio.run(_run())

    def test_panel_and_prefix_write_the_same_record(self):
        db = SqliteDB()

        async def _run():
            # Prefix path first (`f.permission add purge <@&4002>` body).
            bot = _fake_bot(db)
            cog = Permissions(bot)
            sent = []

            async def _send(content=None, **kwargs):
                sent.append(kwargs.get("embed"))

            class _Ctx:
                guild = SimpleNamespace(id=GUILD_ID)
                author = SimpleNamespace(id=111, mention="<@111>")
                interaction = None

                async def defer(self, **kwargs):
                    pass

                async def send(self, **kwargs):
                    sent.append(kwargs.get("embed"))

            _Ctx.bot = bot
            role = SimpleNamespace(id=MODERATOR_ROLE_ID, mention="<@&4002>")
            await cog.yetki_ekle.callback(cog, _Ctx(), "purge", role)
            self.assertEqual(db.row("purge"), (1, '["4002"]'))

            # Panel path appends to the same row instead of duplicating it.
            await _panel_grant(db, "purge", MODERATOR_ROLE_ID)  # idempotent
            self.assertEqual(db.row("purge"), (1, '["4002"]'))
            await _panel_grant(db, "purge", OTHER_ROLE_ID)
            self.assertEqual(db.row("purge"), (1, '["4002", "9999"]'))

            # And the panel list view reads the prefix-written record back.
            grants = await setup._fetch_command_grants(db, GUILD_ID)
            self.assertEqual(grants, [("purge", ["4002", "9999"])])

        asyncio.run(_run())


class TestPanelSurface(unittest.TestCase):
    def test_dropdown_offers_permissions_and_opens_panel(self):
        db = SqliteDB()

        async def _run():
            await setup._grant_command_permission(db, GUILD_ID, "purge", MODERATOR_ROLE_ID)
            bot = _fake_bot(db)
            dropdown = setup.SetupDropdown(bot, loc="en")
            values = [option.value for option in dropdown.options]
            self.assertIn("permissions", values)

            interaction = _fake_interaction(db)
            dropdown._values = ["permissions"]
            await dropdown.callback(interaction)

            self.assertTrue(interaction.response.edits)
            view = interaction.response.edits[-1]["view"]
            self.assertIsInstance(view, setup.PermissionSetupView)
            self.assertEqual(view.grants, [("purge", ["4002"])])
            kinds = {type(c).__name__ for c in view.children}
            self.assertIn("PermissionRoleSelect", kinds)
            self.assertIn("PermissionCommandSelect", kinds)
            # Save starts disabled until both selects are made.
            save = view._save_button
            self.assertTrue(save.disabled)

        asyncio.run(_run())

    def test_command_options_include_purge_and_stay_within_limit(self):
        names = ["purge"] + [f"cmd{i:02d}" for i in range(30)]
        bot = _fake_bot(SqliteDB(), command_names=names)
        roots = setup._permission_root_names(bot)
        self.assertLessEqual(len(roots), 25)
        self.assertIn("purge", roots)
        self.assertEqual(roots[0], "purge")  # priority moderation roots first

        # A bot exposing no command list falls back to the catalogue.
        fallback = setup._permission_root_names(SimpleNamespace())
        self.assertIn("purge", fallback)

    def test_legacy_root_key_is_canonicalized_on_write(self):
        db = SqliteDB()

        async def _run():
            await setup._grant_command_permission(db, GUILD_ID, "yetki", 4002)
            self.assertEqual(db.row("permission"), (1, '["4002"]'))
            self.assertIsNone(db.row("yetki"))

        asyncio.run(_run())


class TestPermissionLocaleKeys(unittest.TestCase):
    KEYS = (
        "setup.main.opt_permissions_label",
        "setup.main.opt_permissions_desc",
        "setup.permissions.panel_title",
        "setup.permissions.panel_desc",
        "setup.permissions.role_placeholder",
        "setup.permissions.command_placeholder",
        "setup.permissions.grants_title",
        "setup.permissions.grants_empty",
        "setup.permissions.saved_body",
        "setup.permissions.select_both",
        "setup.permissions.save_failed",
    )

    def test_keys_exist_en_tr_and_fall_back_elsewhere(self):
        # fr/de gained real translations for these keys in the flow11
        # fr/de fix; assert existence there instead of en fallback.
        for key in self.KEYS:
            for loc in ("en", "tr", "de", "fr", "es"):
                self.assertNotEqual(t(key, loc), key, (key, loc))

    def test_panel_desc_is_full_sentence_and_separates_web_panel(self):
        for loc in ("en", "tr"):
            desc = t("setup.permissions.panel_desc", loc)
            self.assertTrue(desc.endswith("."), loc)
            self.assertIn("panel-permission add", desc, loc)
            self.assertIn("permission add", desc, loc)


if __name__ == "__main__":
    unittest.main()
