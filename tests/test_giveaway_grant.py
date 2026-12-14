"""DEC-D3: giveaway start/reroll are grant-eligible under the ``giveaway`` root.

Acceptance pins:
- A non-admin role granted on the ``giveaway`` root passes the start and
  reroll gates (the ``_permission_key`` root of both leaves, the bare
  group, and the ``giveawaypanel`` entry command is ``"giveaway"``).
- The same granted role passes the panel re-check (``_panel_can_start``)
  and can open the start modal.
- A session without the grant gets a single ``CommandNotAllowed`` denial
  from the gate (negative pin).
- The admin / guild-owner paths are unchanged.
- A legacy row stored under ``giveawaypanel`` still applies (legacy probe).

Run: python -m unittest tests.test_giveaway_grant -v
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import Commands.giveaways as gw  # noqa: E402
import core.checks as checks  # noqa: E402
from core.checks import CommandNotAllowed, evaluate_kumiho_permissions  # noqa: E402

GRANT_ROLE_ID = 4006
GUILD_OWNER_ID = 424242


class GrantDB:
    """Fake ``command_permissions`` store keyed by command_name."""

    def __init__(self, rows=None):
        self.rows = dict(rows or {})

    async def fetchone(self, sql, *args):
        _guild_id, cmd_name = args
        return self.rows.get(cmd_name)


def make_ctx(user_id=222, *, roles=(), is_admin=False, is_guild_owner=False, db=None):
    user = SimpleNamespace(
        id=user_id,
        guild_permissions=SimpleNamespace(administrator=is_admin),
        roles=[SimpleNamespace(id=r) for r in roles],
    )
    guild = SimpleNamespace(id=123, owner_id=GUILD_OWNER_ID if is_guild_owner else 999001)
    bot = SimpleNamespace(db=db or GrantDB())
    return SimpleNamespace(author=user, guild=guild, bot=bot)


def granted_db():
    return GrantDB({"giveaway": (1, '["4006"]')})


class _FakeResponse:
    def __init__(self):
        self.calls = []

    async def defer(self, **kw):
        self.calls.append(("defer", kw))

    async def send_message(self, *a, **kw):
        self.calls.append(("send_message", kw))

    async def send_modal(self, modal):
        self.calls.append(("send_modal", {"modal": modal}))

    def kinds(self):
        return [k for k, _ in self.calls]


def make_interaction(user):
    guild = SimpleNamespace(id=123, owner_id=GUILD_OWNER_ID)
    bot = SimpleNamespace(db=granted_db())
    return SimpleNamespace(
        user=user,
        author=user,  # fakes take the ctx branch of evaluate_kumiho_permissions
        guild=guild,
        channel=SimpleNamespace(id=999, mention="<#999>"),
        client=bot,
        bot=bot,
        response=_FakeResponse(),
    )


class TestGiveawayRootKey(unittest.TestCase):
    """Every giveaway entry surface resolves to the ``giveaway`` root key."""

    def _commands(self):
        async def _build():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            try:
                await bot.add_cog(gw.Giveaways(bot))
                return {name: bot.get_command(name) for name in
                        ("giveaway", "giveaway start", "giveaway reroll", "giveawaypanel")}
            finally:
                await bot.close()

        return asyncio.run(_build())

    def test_all_surfaces_share_giveaway_root(self):
        cmds = self._commands()
        for name, cmd in cmds.items():
            self.assertIsNotNone(cmd, name)
            self.assertEqual(checks._permission_key(cmd), "giveaway", name)

    def test_canonical_key_maps_panel_entry_to_root(self):
        self.assertEqual(checks.canonical_permission_key("giveawaypanel"), "giveaway")
        self.assertEqual(checks.canonical_permission_key("giveaway"), "giveaway")


class TestGrantGate(unittest.IsolatedAsyncioTestCase):
    async def test_granted_role_passes_start_and_reroll_root(self):
        ctx = make_ctx(roles=(GRANT_ROLE_ID,), db=granted_db())
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "giveaway", "owner"))

    async def test_granted_role_passes_via_panel_entry_key(self):
        ctx = make_ctx(roles=(GRANT_ROLE_ID,), db=granted_db())
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "giveawaypanel", "owner"))

    async def test_legacy_panel_row_still_applies(self):
        db = GrantDB({"giveawaypanel": (1, '["4006"]')})
        ctx = make_ctx(roles=(GRANT_ROLE_ID,), db=db)
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "giveaway", "owner"))

    async def test_ungranted_session_single_denial(self):
        # Negative pin: no grant row, no role -> exactly one CommandNotAllowed.
        ctx = make_ctx(roles=(), db=GrantDB())
        with self.assertRaises(CommandNotAllowed):
            await evaluate_kumiho_permissions(ctx, "giveaway", "owner")

    async def test_wrong_role_denied_when_grant_row_exists(self):
        ctx = make_ctx(roles=(777,), db=granted_db())
        with self.assertRaises(CommandNotAllowed):
            await evaluate_kumiho_permissions(ctx, "giveaway", "owner")

    async def test_admin_path_unchanged_without_row(self):
        ctx = make_ctx(is_admin=True, db=GrantDB())
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "giveaway", "owner"))

    async def test_guild_owner_path_unchanged_without_row(self):
        ctx = make_ctx(user_id=GUILD_OWNER_ID, is_guild_owner=True, db=GrantDB())
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "giveaway", "owner"))


class TestPanelGrantFlow(unittest.IsolatedAsyncioTestCase):
    async def test_granted_role_recheck_passes_and_opens_modal(self):
        user = SimpleNamespace(
            id=42,
            mention="<@42>",
            roles=[SimpleNamespace(id=GRANT_ROLE_ID)],
            guild_permissions=SimpleNamespace(administrator=False),
        )
        inter = make_interaction(user)
        self.assertTrue(await gw._panel_can_start(inter))
        view = gw.GiveawayStartPanelView(inter.bot, owner_id=42, channel=inter.channel)
        await view.btn_start.callback(inter)
        self.assertEqual(inter.response.kinds(), ["send_modal"])

    async def test_ungranted_role_recheck_denies_modal(self):
        user = SimpleNamespace(
            id=42,
            mention="<@42>",
            roles=[],
            guild_permissions=SimpleNamespace(administrator=False),
        )
        inter = make_interaction(user)
        self.assertFalse(await gw._panel_can_start(inter))
        view = gw.GiveawayStartPanelView(inter.bot, owner_id=42, channel=inter.channel)
        await view.btn_start.callback(inter)
        self.assertNotIn("send_modal", inter.response.kinds())


if __name__ == "__main__":
    unittest.main()
