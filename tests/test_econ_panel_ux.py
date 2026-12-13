"""UX-D ekonomi paneli (f.econpanel): Select -> modal -> onay akisi testleri.

Canli Discord yok; cog helper'lari ve View callback'leri AsyncMock ile dogrulanir.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
for _p in (PROJECT_ROOT, TESTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import Commands.economy as eco  # noqa: E402
from test_db_execute_rowcount_contract import (  # noqa: E402
    make_sqlite_database,
    qty_of,
    seed_economy,
    seed_inventory,
    wallet_of,
)


def make_interaction(user_id=111, guild_id=999):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.guild.id = guild_id
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.message.edit = AsyncMock()
    return interaction


def make_cog():
    # Real Database.execute against a sqlite-backed pool (FIX-EMU-A1):
    # the conditional UPDATEs in execute_buy/execute_sell now produce a
    # genuine rowcount instead of the old AsyncMock(rowcount=1) mask that
    # hid the None-return bug. Only the cog-level helpers stay mocked.
    db, raw = make_sqlite_database()
    seed_economy(raw, 111, guild_id=999, wallet=5000, bank=100)
    seed_inventory(raw, 111, "common_fish", 3, guild_id=999)
    bot = SimpleNamespace(db=db)
    cog = eco.Economy(bot)
    cog._raw_sqlite = raw
    cog.get_economy = AsyncMock(return_value={"wallet": 5000, "bank": 100})
    cog.get_inventory = AsyncMock(return_value={"common_fish": 3})
    cog.set_inventory_item = AsyncMock()
    cog.add_inventory_item = AsyncMock()
    cog.add_wallet = AsyncMock()
    return cog


class TestExecuteHelpers(unittest.IsolatedAsyncioTestCase):
    async def test_buy_ok_stackable(self):
        cog = make_cog()
        code, data = await cog.execute_buy(999, 111, "scratch_card")
        self.assertEqual(code, "ok")
        self.assertEqual(data["price"], 200)
        cog.add_inventory_item.assert_awaited_once()

    async def test_buy_non_stackable_owned_short_circuit(self):
        cog = make_cog()
        cog.get_inventory = AsyncMock(return_value={"fishing_rod": 1})
        code, _ = await cog.execute_buy(999, 111, "fishing_rod")
        self.assertEqual(code, "owned")
        # Short-circuit happens before any UPDATE: balance untouched.
        self.assertEqual(wallet_of(cog._raw_sqlite, 111)[0], 5000)

    async def test_buy_insufficient_no_inventory_write(self):
        cog = make_cog()
        # Genuine rowcount=0: the real conditional UPDATE misses because
        # the stored wallet (0) is below the price, regardless of the
        # mocked get_economy snapshot above.
        cog._raw_sqlite.execute(
            "UPDATE economy SET wallet=0 WHERE user_id='111' AND guild_id='999'")
        cog._raw_sqlite.commit()
        code, data = await cog.execute_buy(999, 111, "fishing_rod")
        self.assertEqual(code, "insufficient")
        self.assertEqual(data["wallet"], 5000)
        cog.add_inventory_item.assert_not_called()
        cog.set_inventory_item.assert_not_called()
        self.assertEqual(qty_of(cog._raw_sqlite, 111, "fishing_rod"), 0)

    async def test_sell_ok_and_earnings(self):
        cog = make_cog()
        code, data = await cog.execute_sell(999, 111, "common_fish", "2")
        self.assertEqual(code, "ok")
        self.assertEqual(data["earnings"], 100)
        cog.add_wallet.assert_awaited_once()
        self.assertEqual(qty_of(cog._raw_sqlite, 111, "common_fish"), 1)

    async def test_sell_bad_qty_and_not_owned(self):
        cog = make_cog()
        code, _ = await cog.execute_sell(999, 111, "common_fish", "99")
        self.assertEqual(code, "bad_qty")
        code, _ = await cog.execute_sell(999, 111, "diamond", "1")
        self.assertEqual(code, "not_owned")
        cog.add_wallet.assert_not_called()


class TestPanelFlow(unittest.IsolatedAsyncioTestCase):
    async def test_confirm_buy_executes_once(self):
        cog = make_cog()
        cog.execute_buy = AsyncMock(return_value=("ok", {"item": eco.SHOP_ITEMS["scratch_card"], "price": 200, "wallet_before": 5000}))
        view = eco.EconConfirmView(cog, 111, "buy", "scratch_card")
        await view.confirm.callback(make_interaction())
        cog.execute_buy.assert_awaited_once_with(999, 111, "scratch_card")

    async def test_cancel_never_executes_and_second_click_noop(self):
        cog = make_cog()
        cog.execute_sell = AsyncMock(return_value=("ok", {}))
        view = eco.EconConfirmView(cog, 111, "sell", "common_fish", "2")
        interaction = make_interaction()
        await view.cancel.callback(interaction)
        cog.execute_sell.assert_not_called()
        await view.confirm.callback(make_interaction())
        cog.execute_sell.assert_not_called()

    async def test_other_user_rejected_by_interaction_check(self):
        cog = make_cog()
        view = eco.EconConfirmView(cog, 111, "buy", "scratch_card")
        interaction = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))
        interaction.response.send_message.assert_awaited_once()

    async def test_sell_qty_modal_valid_shows_confirm(self):
        cog = make_cog()
        modal = eco.SellQtyModal(cog, 111, "common_fish")
        modal.adet = SimpleNamespace(value="2")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        _, kwargs = interaction.followup.send.call_args
        view = kwargs["view"]
        self.assertIsInstance(view, eco.EconConfirmView)
        self.assertEqual((view.action, view.adet), ("sell", "2"))

    async def test_sell_qty_modal_invalid_no_confirm(self):
        cog = make_cog()
        modal = eco.SellQtyModal(cog, 111, "common_fish")
        modal.adet = SimpleNamespace(value="99")
        interaction = make_interaction()
        await modal.on_submit(interaction)
        _, kwargs = interaction.followup.send.call_args
        self.assertNotIsInstance(kwargs.get("view"), eco.EconConfirmView)

    async def test_sell_select_opens_modal_without_defer(self):
        cog = make_cog()
        view = eco.EconItemSelectView(cog, 111, 999, "sell", [discord.SelectOption(label="Common Fish", value="common_fish")])
        view.select_menu._values = ["common_fish"]
        interaction = make_interaction()
        await view._on_select(interaction)
        interaction.response.defer.assert_not_called()
        interaction.response.send_modal.assert_awaited_once()
        self.assertIsInstance(interaction.response.send_modal.call_args.args[0], eco.SellQtyModal)

    async def test_buy_select_shows_confirm_not_execute(self):
        cog = make_cog()
        cog.execute_buy = AsyncMock()
        view = eco.EconItemSelectView(cog, 111, 999, "buy", [discord.SelectOption(label="Scratch Card", value="scratch_card")])
        view.select_menu._values = ["scratch_card"]
        interaction = make_interaction()
        await view._on_select(interaction)
        cog.execute_buy.assert_not_called()
        _, kwargs = interaction.response.send_message.call_args
        self.assertIsInstance(kwargs["view"], eco.EconConfirmView)
        self.assertEqual(kwargs["view"].action, "buy")

    async def test_panel_structure_and_command_is_prefix_only(self):
        cog = make_cog()
        panel = eco.EconPanelView(cog, 111, 999)
        labels = {child.label for child in panel.children}
        self.assertEqual(labels, {"Satın Al", "Eşya Sat", "Bakiye", "Envanter"})
        cmds = {c.name: c for c in eco.Economy.__cog_commands__}
        self.assertIn("econpanel", cmds)
        self.assertNotIsInstance(cmds["econpanel"], commands.HybridCommand)
        self.assertIsInstance(cmds["buy"], commands.HybridCommand)


if __name__ == "__main__":
    unittest.main()
