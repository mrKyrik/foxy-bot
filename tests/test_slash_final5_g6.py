"""FINAL5-G6 tests: setup application-panel bugfix (setup.py 'app' vs 'form')."""

from __future__ import annotations

import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")  # main.py import requires it

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

from Commands.administration.setup import SetupDropdown, SetupSystem  # noqa: E402
from Commands.onboarding import Onboarding  # noqa: E402
from Commands.owner import Owner  # noqa: E402
from Commands.role_sync import RoleSync, run_role_sync  # noqa: E402


def _mock_interaction() -> MagicMock:
    interaction = MagicMock()
    interaction.response.edit_message = AsyncMock()
    interaction.response.send_message = AsyncMock()
    return interaction


def _set_values(dropdown: SetupDropdown, value: str) -> None:
    dropdown._values = [value]  # discord.py Select.values is read-only; backing field is _values


class TestSetupDropdownApplicationRouting(unittest.TestCase):
    def test_application_option_value_routes_to_form_view(self) -> None:
        dropdown = SetupDropdown(MagicMock())
        option = next(o for o in dropdown.options if o.label == "Başvuru Sistemi")
        _set_values(dropdown, option.value)
        interaction = _mock_interaction()

        asyncio.run(dropdown.callback(interaction))

        # Routed to a setup view (edit_message), not the "module not loaded" fallback.
        interaction.response.edit_message.assert_awaited_once()
        interaction.response.send_message.assert_not_awaited()

    def test_every_option_value_has_a_route(self) -> None:
        dropdown = SetupDropdown(MagicMock())
        for option in dropdown.options:
            with self.subTest(value=option.value):
                _set_values(dropdown, option.value)
                interaction = _mock_interaction()
                asyncio.run(dropdown.callback(interaction))
                interaction.response.edit_message.assert_awaited_once()
                interaction.response.send_message.assert_not_awaited()


class _StubUserDB:
    def __init__(self):
        self.scripts = []

    async def executescript(self, script):
        self.scripts.append(script)

    async def commit(self):
        return None


class _StubDB:
    def __init__(self):
        self.executed = []
        self.user_db = _StubUserDB()

    async def execute(self, *args, **kwargs):
        self.executed.append(args)


def _owner_ctx(bot, sent):
    async def send(*args, **kwargs):
        sent.append(kwargs)

    async def defer(*args, **kwargs):
        return None

    return SimpleNamespace(
        bot=bot,
        guild=SimpleNamespace(id=42, name="Test Guild", members=[]),
        author=SimpleNamespace(id=7, mention="<@7>", name="owner"),
        interaction=None,
        command=None,
        prefix="f.",
        send=send,
        defer=defer,
    )


def _build_owner_bot():
    async def _inner():
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        bot.db = _StubDB()

        async def _fetch_user(user_id):
            return SimpleNamespace(id=user_id, mention=f"<@{user_id}>")

        bot.fetch_user = _fetch_user
        await bot.add_cog(Owner(bot))
        return bot

    return asyncio.run(_inner())


class TestOwnerSlashGrouping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = _build_owner_bot()

    @classmethod
    def tearDownClass(cls):
        asyncio.run(cls.bot.close())

    def test_owner_group_replaces_flat_top_level_slots(self) -> None:
        tree = {c.name: c for c in self.bot.tree.get_commands()}
        self.assertIn("owner", tree)
        self.assertIn("sync", tree)  # /sync stays top-level on purpose
        for old in ("givemoney", "takemoney", "ecoban", "ecounban", "botban", "botunban"):
            self.assertNotIn(old, tree, old)
        subs = {c.name: c for c in tree["owner"].commands}
        self.assertEqual(set(subs), {"eco-give", "eco-take", "ban", "intent-summary"})

    def test_ban_leaf_choices(self) -> None:
        tree = {c.name: c for c in self.bot.tree.get_commands()}
        ban = next(c for c in tree["owner"].commands if c.name == "ban")
        params = {p.name: p for p in ban.parameters}
        self.assertEqual({ch.value for ch in params["system"].choices}, {"eco", "bot"})
        self.assertEqual({ch.value for ch in params["action"].choices}, {"ban", "unban"})
        for param in ban.parameters:
            self.assertTrue((param.description or "").strip(), param.name)

    def test_no_kumiho_owner_check_added(self) -> None:
        # The leaves must not carry a kumiho 'owner' gate (that would open
        # the cog to guild admins); the bot-owner cog_check stays the gate.
        src = open(os.path.join(PROJECT_ROOT, "Commands/owner.py"), encoding="utf-8").read()
        self.assertNotIn("kumiho_check", src)

    def test_legacy_prefix_shims_registered_without_slash(self) -> None:
        for name in ("givemoney", "takemoney", "ecoban", "ecounban", "botban", "botunban"):
            cmd = self.bot.get_command(name)
            self.assertIsNotNone(cmd, name)
            self.assertNotIsInstance(cmd, commands.HybridCommand, name)
        for path in ("owner eco-give", "owner eco-take", "owner ban"):
            self.assertIsNotNone(self.bot.get_command(path), path)

    def test_owner_and_utils_cogs_load_together(self) -> None:
        # Regression: Utils.owners carried prefix alias "owner", which
        # collided with the /owner group and dropped the whole Utils cog.
        from Commands.utils import Utils

        # Other suites may have re-exec'd utils via load_extension (fresh
        # class, alias back); strip again for this direct add_cog path.
        owners_cmd = Utils.owners
        if "owner" in (owners_cmd.aliases or []):
            owners_cmd.aliases = [a for a in owners_cmd.aliases if a != "owner"]
            orig = getattr(owners_cmd, "__original_kwargs__", None)
            if isinstance(orig, dict) and orig.get("aliases"):
                orig["aliases"] = [a for a in orig["aliases"] if a != "owner"]

        async def _inner():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            bot.db = _StubDB()
            await bot.add_cog(Owner(bot))
            await bot.add_cog(Utils(bot))
            return bot

        bot = asyncio.run(_inner())
        try:
            self.assertIsNotNone(bot.get_cog("Utils"))
            self.assertIsNotNone(bot.get_command("owners"))
            self.assertNotIn("owner", bot.get_command("owners").aliases)
            tree = {c.name: c for c in bot.tree.get_commands()}
            self.assertIn("owner", tree)
            # FINAL5-G4 sonrasi utils owners slash'i /bot grubundadir.
            self.assertIn("bot", tree)
            self.assertIn("owners", {c.name for c in tree["bot"].commands})
        finally:
            asyncio.run(bot.close())

    def test_eco_give_and_shim_write_wallet(self) -> None:
        cog = self.bot.get_cog("Owner")
        for callback_owner, func_name in ((cog, "eco_give"), (cog, "givemoney")):
            with self.subTest(func=func_name):
                self.bot.db.executed.clear()
                sent: list[dict] = []
                ctx = _owner_ctx(self.bot, sent)
                func = getattr(Owner, func_name)
                asyncio.run(func.callback(callback_owner, ctx, target="123456789012345678", amount=500))
                self.assertEqual(len(sent), 1)
                self.assertEqual(sent[0]["embed"].footer.text, "Kumiho • /owner eco-give")
                writes = [c for c in self.bot.db.executed if "UPDATE economy" in c[0]]
                self.assertEqual(len(writes), 1)
                self.assertEqual(writes[0][1], 500)

    def test_ban_leaf_routes_all_four_combinations(self) -> None:
        cog = self.bot.get_cog("Owner")
        expected = {
            ("eco", "ban"): "INSERT OR IGNORE INTO eco_bans",
            ("eco", "unban"): "DELETE FROM eco_bans",
            ("bot", "ban"): "INSERT OR IGNORE INTO bot_bans",
            ("bot", "unban"): "DELETE FROM bot_bans",
        }
        for (system, action), sql_prefix in expected.items():
            with self.subTest(system=system, action=action):
                self.bot.db.executed.clear()
                sent: list[dict] = []
                ctx = _owner_ctx(self.bot, sent)
                asyncio.run(Owner.owner_ban.callback(
                    cog, ctx, target="123456789012345678", system=system, action=action))
                self.assertEqual(len(sent), 1)
                self.assertEqual(sent[0]["embed"].footer.text, "Kumiho • /owner ban")
                self.assertTrue(any(sql_prefix in c[0] for c in self.bot.db.executed),
                                self.bot.db.executed)

    def test_ban_leaf_invalid_choice_sends_usage_without_write(self) -> None:
        cog = self.bot.get_cog("Owner")
        self.bot.db.executed.clear()
        sent: list[dict] = []
        ctx = _owner_ctx(self.bot, sent)
        asyncio.run(Owner.owner_ban.callback(
            cog, ctx, target="123456789012345678", system="bogus", action="ban"))
        self.assertIn("Kullanım", sent[0]["embed"].title)
        self.assertEqual(self.bot.db.executed, [])


class TestSetupSlashGrouping(unittest.TestCase):
    def setUp(self):
        self.bot = _build_setup_bot()

    def tearDown(self):
        asyncio.run(self.bot.close())

    def test_setup_group_and_sync_roles_leaf_registered(self) -> None:
        tree = {c.name: c for c in self.bot.tree.get_commands()}
        self.assertIn("setup", tree)
        self.assertNotIn("sync_roles", tree)  # merged under /setup
        subs = {c.name: c for c in tree["setup"].commands}
        # flow16: welcome-card leaf added (one-time-token card background).
        self.assertEqual(set(subs), {"sync-roles", "welcome-card"})
        self.assertTrue(tree["setup"].default_permissions.administrator)
        self.assertTrue(subs["sync-roles"].default_permissions.administrator)
        self.assertTrue(subs["welcome-card"].default_permissions.administrator)

    def test_legacy_sync_roles_prefix_shim_keeps_aliases(self) -> None:
        cmd = self.bot.get_command("sync_roles")
        self.assertIsNotNone(cmd)
        self.assertNotIsInstance(cmd, commands.HybridCommand)
        self.assertEqual(set(cmd.aliases), {"rol_senkronize", "rolesync"})
        self.assertIsNotNone(self.bot.get_command("setup sync-roles"))

    def test_run_role_sync_switch_off_stops_without_writes(self) -> None:
        sent: list[dict] = []

        async def send(*args, **kwargs):
            sent.append(kwargs)

            async def _edit(*a, **kw):
                sent.append(kw)

            return SimpleNamespace(edit=_edit)

        async def defer(*args, **kwargs):
            return None

        db = MagicMock()
        db.fetchone = AsyncMock(return_value={"mod_role_on": 0})
        guild = SimpleNamespace(
            id=42,
            members=[SimpleNamespace(bot=False, id=1, name="u", display_avatar=SimpleNamespace(url=""), roles=[])],
        )
        ctx = SimpleNamespace(
            bot=SimpleNamespace(db=db),
            guild=guild,
            interaction=None,
            send=send,
            defer=defer,
        )
        asyncio.run(run_role_sync(ctx))
        embed = sent[-1]["embed"]
        self.assertIn("Rol Logları Kapalı", embed.title)
        db.update_user_cache.assert_not_called()


def _build_setup_bot():
    async def _inner():
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        bot.db = _StubDB()
        await bot.add_cog(SetupSystem(bot))
        await bot.add_cog(RoleSync(bot))
        return bot

    return asyncio.run(_inner())


class TestTurSlashGrouping(unittest.TestCase):
    def setUp(self):
        async def _inner():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            bot.db = _StubDB()
            await bot.add_cog(Onboarding(bot))
            return bot

        self.bot = asyncio.run(_inner())

    def tearDown(self):
        asyncio.run(self.bot.close())

    def test_tur_registered_as_hybrid_with_prefix_aliases(self) -> None:
        tree = {c.name: c for c in self.bot.tree.get_commands()}
        self.assertIn("tur", tree)
        cmd = self.bot.get_command("tur")
        self.assertIsInstance(cmd, commands.HybridCommand)
        self.assertEqual(set(cmd.aliases), {"yardim-panel", "rehber", "baslangic"})
        self.assertTrue(cmd.cooldown is not None)  # 1/10s user cooldown kept

    def test_tur_prefix_path_sends_landing_view(self) -> None:
        sent: list[dict] = []

        async def send(*args, **kwargs):
            sent.append(kwargs)
            return SimpleNamespace(id=99)

        async def defer(*args, **kwargs):
            return None

        ctx = SimpleNamespace(
            author=SimpleNamespace(id=111),
            interaction=None,
            send=send,
            defer=defer,
        )
        cog = self.bot.get_cog("Onboarding")
        asyncio.run(Onboarding.tur.callback(cog, ctx))
        self.assertEqual(len(sent), 1)
        self.assertIn("view", sent[0])
        self.assertEqual(sent[0]["view"].message.id, 99)

    def test_tur_slash_path_sends_ephemeral_followup(self) -> None:
        followup = MagicMock()
        followup.send = AsyncMock(return_value=SimpleNamespace(id=100))

        async def defer(*args, **kwargs):
            return None

        ctx = SimpleNamespace(
            author=SimpleNamespace(id=111),
            interaction=SimpleNamespace(followup=followup),
            send=AsyncMock(),
            defer=defer,
        )
        cog = self.bot.get_cog("Onboarding")
        asyncio.run(Onboarding.tur.callback(cog, ctx))
        followup.send.assert_awaited_once()
        self.assertTrue(followup.send.await_args.kwargs["ephemeral"])


class TestHelpSlashRegistration(unittest.TestCase):
    def test_register_replaces_builtin_help_idempotently(self) -> None:
        import main as main_module

        async def _inner():
            bot = commands.Bot(
                command_prefix="f.",
                intents=discord.Intents.all(),
                help_command=main_module.MyHelp(),
            )
            await bot.add_cog(Owner(bot))
            return bot

        bot = asyncio.run(_inner())
        try:
            self.assertTrue(main_module.register_help_slash_command(bot))
            cmd = bot.get_command("help")
            self.assertIsInstance(cmd, commands.HybridCommand)
            self.assertIn("h", cmd.aliases)
            tree = {c.name: c for c in bot.tree.get_commands()}
            self.assertIn("help", tree)
            self.assertEqual([p.name for p in tree["help"].parameters], ["command"])
            # Second registration is a no-op (load_cogs may run again).
            self.assertFalse(main_module.register_help_slash_command(bot))
        finally:
            asyncio.run(bot.close())

    def test_help_callback_sends_panel_ephemerally_on_slash(self) -> None:
        import main as main_module

        async def _inner():
            bot = commands.Bot(
                command_prefix="f.",
                intents=discord.Intents.all(),
                help_command=main_module.MyHelp(),
            )
            bot.is_owner = AsyncMock(return_value=False)
            await bot.add_cog(Owner(bot))
            return bot

        bot = asyncio.run(_inner())
        try:
            main_module.register_help_slash_command(bot)
            followup = MagicMock()
            followup.send = AsyncMock(return_value=SimpleNamespace(id=55))

            async def defer(*args, **kwargs):
                return None

            ctx = SimpleNamespace(
                bot=bot,
                guild=SimpleNamespace(owner_id=999),
                author=SimpleNamespace(
                    id=7,
                    mention="<@7>",
                    guild_permissions=SimpleNamespace(administrator=True),
                ),
                channel=MagicMock(),
                command=bot.get_command("help"),
                interaction=SimpleNamespace(
                    followup=followup,
                    client=bot,
                    guild=SimpleNamespace(owner_id=999),
                    user=SimpleNamespace(id=7),
                    response=SimpleNamespace(send_message=AsyncMock()),
                ),
                send=AsyncMock(),
                defer=defer,
                clean_prefix="f.",
            )
            ctx.interaction._baton = ctx  # hybrid can_run reads the baton ctx
            asyncio.run(main_module._help_slash_callback(ctx))
            followup.send.assert_awaited_once()
            kwargs = followup.send.await_args.kwargs
            self.assertTrue(kwargs["ephemeral"])
            self.assertIn("Etkileşimli Yardım Merkezi", kwargs["embed"].title)
        finally:
            asyncio.run(bot.close())


if __name__ == "__main__":
    unittest.main()
