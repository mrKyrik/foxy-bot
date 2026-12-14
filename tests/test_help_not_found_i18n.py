"""FIX-EMU-A3: help not-found localization + detail-page permission line.

Root (EVALUATION-EMU EMU-03/EMU-15): MyHelp did not override
``command_not_found``/``subcommand_not_found``, so discord.py's fixed
English strings leaked into TR/DE/FR sessions; and ``send_command_help``
never printed the permission condition (``f.help modpanel``).

No live Discord/DB: MyHelp is driven with fake destinations and real
discord.py command objects (the real Moderation cog's ``modpanel``
included). Locale resolution is pinned per test via the same
``_locale`` AsyncMock pattern as tests/test_i18n_surfaces.py.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import discord  # noqa: E402
from discord import app_commands  # noqa: E402
from discord.ext import commands  # noqa: E402

import main  # noqa: E402
from core.checks import kumiho_check  # noqa: E402
from core.i18n import has_key, t  # noqa: E402

LOCALES = ("tr", "en", "de", "fr")
NEW_KEYS = (
    "help.command_not_found",
    "help.subcommand_not_found",
    "help.permission_admin_or_owner",
    "help.permission_administrator_only",
    "help.permission_required",
)


def run(coro):
    return asyncio.run(coro)


class _CaptureDest:
    def __init__(self, store):
        self.store = store

    async def send(self, content=None, embed=None, **kw):
        self.store.append({"content": content, "embed": embed, "kw": kw})


def _help_cmd(locale="tr", store=None):
    help_cmd = main.MyHelp()
    help_cmd._locale = AsyncMock(return_value=locale)
    help_cmd.context = SimpleNamespace(
        prefix="f.", clean_prefix="f.", author=SimpleNamespace(id=1)
    )
    if store is not None:
        help_cmd.get_destination = lambda: _CaptureDest(store)
    return help_cmd


async def _detail_embed(help_cmd, command, store):
    await help_cmd.send_command_help(command)
    return store[-1]["embed"]


class TestNotFoundCatalog(unittest.TestCase):
    def test_new_keys_exist_all_locales(self):
        for key in NEW_KEYS:
            for loc in LOCALES:
                self.assertTrue(has_key(key, loc), f"{key} {loc}")

    def test_not_found_placeholders(self):
        for loc in LOCALES:
            self.assertIn("{command}", t("help.command_not_found", loc))
            sub = t("help.subcommand_not_found", loc)
            self.assertIn("{command}", sub)
            self.assertIn("{subcommand}", sub)
            self.assertIn("{permissions}", t("help.permission_required", loc))


class TestNotFoundOverrides(unittest.TestCase):
    def test_command_not_found_localized_all_locales(self):
        for loc in LOCALES:
            help_cmd = _help_cmd(loc)
            out = run(help_cmd.command_not_found("yokboyle"))
            self.assertEqual(
                out, t("help.command_not_found", loc, command="yokboyle"), loc
            )
            self.assertIn("yokboyle", out)
        # The discord.py English default must not leak into non-en sessions.
        for loc in ("tr", "de", "fr"):
            out = run(_help_cmd(loc).command_not_found("yokboyle"))
            self.assertNotIn("No command called", out, loc)

    def test_subcommand_not_found_localized_all_locales(self):
        fake_group = SimpleNamespace(
            qualified_name="log mod", name="mod")
        for loc in LOCALES:
            help_cmd = _help_cmd(loc)
            out = run(help_cmd.subcommand_not_found(fake_group, "yaw"))
            self.assertEqual(
                out,
                t("help.subcommand_not_found", loc,
                  command="log mod", subcommand="yaw"),
                loc,
            )
            self.assertIn("log mod", out)
            self.assertIn("yaw", out)
            if loc != "en":
                self.assertNotIn("has no subcommand", out)

    def test_help_callback_unknown_command_localized(self):
        # End-to-end through MyHelp.command_callback -> discord.py dispatch:
        # `f.help yokboyle` must answer in the session locale.
        async def _cb(ctx):
            pass

        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.default())
        grp = commands.Group(_cb, name="log")
        sub = commands.Command(_cb, name="mod")
        grp.add_command(sub)
        bot.add_command(grp)

        for loc, typed, needle_key, params in (
            ("tr", "yokboyle", "help.command_not_found", {"command": "yokboyle"}),
            ("de", "yokboyle", "help.command_not_found", {"command": "yokboyle"}),
            ("fr", "logmod", "help.command_not_found", {"command": "logmod"}),
            ("fr", "log yaw", "help.subcommand_not_found",
             {"command": "log", "subcommand": "yaw"}),
        ):
            store = []
            help_cmd = _help_cmd(loc, store)
            ctx = SimpleNamespace(
                bot=bot, clean_prefix="f.", prefix="f.",
                author=SimpleNamespace(id=1), guild=None, command=None,
            )
            help_cmd.context = ctx
            run(help_cmd.command_callback(ctx, command=typed))
            self.assertEqual(len(store), 1, (loc, typed, store))
            self.assertEqual(
                store[0]["content"], t(needle_key, loc, **params), (loc, typed)
            )


class TestPermissionLine(unittest.TestCase):
    def _hybrid(self, name, decorators):
        async def _cb(ctx):
            pass

        fn = _cb
        for dec in reversed(decorators):
            fn = dec(fn)
        return commands.HybridCommand(fn, name=name)

    def test_kumiho_owner_command_gets_owner_line(self):
        cmd = self._hybrid("ownertool", [kumiho_check("owner")])
        store = []
        embed = run(_detail_embed(_help_cmd("tr", store), cmd, store))
        line = t("help.permission_admin_or_owner", "tr")
        self.assertIn(line, embed.description)
        self.assertEqual(embed.description.count(line), 1)

    def test_kumiho_public_command_gets_no_line(self):
        cmd = self._hybrid("publictool", [kumiho_check("public")])
        store = []
        embed = run(_detail_embed(_help_cmd("tr", store), cmd, store))
        self.assertNotIn("🔒", embed.description)

    def test_has_permissions_administrator_line(self):
        cmd = self._hybrid(
            "admintool", [commands.has_permissions(administrator=True)])
        store = []
        embed = run(_detail_embed(_help_cmd("en", store), cmd, store))
        self.assertIn(t("help.permission_administrator_only", "en"),
                      embed.description)

    def test_has_permissions_named_permission_line(self):
        cmd = self._hybrid(
            "purgetool", [commands.has_permissions(manage_messages=True)])
        store = []
        embed = run(_detail_embed(_help_cmd("en", store), cmd, store))
        line = t("help.permission_required", "en",
                 permissions="manage_messages")
        self.assertIn(line, embed.description)

    def test_bot_has_permissions_is_not_a_user_requirement(self):
        # bot_has_permissions gates the BOT's own permissions; printing it
        # as "who can use this" would mislead. No line expected.
        cmd = self._hybrid(
            "botpurge", [commands.bot_has_permissions(manage_messages=True)])
        store = []
        embed = run(_detail_embed(_help_cmd("en", store), cmd, store))
        self.assertNotIn("🔒", embed.description)

    def test_default_permissions_administrator_line(self):
        cmd = self._hybrid(
            "slashtool", [app_commands.default_permissions(administrator=True)])
        store = []
        embed = run(_detail_embed(_help_cmd("de", store), cmd, store))
        self.assertIn(t("help.permission_administrator_only", "de"),
                      embed.description)

    def test_plain_fake_command_gets_no_line(self):
        # Regression pin for the pre-existing fake-object pattern.
        cmd = SimpleNamespace(
            name="ping", help="doc", short_doc="doc", aliases=[],
            cog=None, parent=None, signature="",
        )
        store = []
        embed = run(_detail_embed(_help_cmd("tr", store), cmd, store))
        self.assertNotIn("🔒", embed.description)

    def test_real_modpanel_detail_prints_permission_condition(self):
        # Acceptance: `f.help modpanel` prints its permission condition.
        # The real gate is kumiho_check("owner") (moderation.py), neither
        # default_permissions nor has_permissions.
        from Commands.administration.moderation import Moderation

        cog = Moderation.__new__(Moderation)
        cmd = cog.modpanel
        for loc in ("tr", "de", "fr"):
            store = []
            embed = run(_detail_embed(_help_cmd(loc, store), cmd, store))
            self.assertIn(
                t("help.permission_admin_or_owner", loc),
                embed.description,
                loc,
            )


if __name__ == "__main__":
    unittest.main()
