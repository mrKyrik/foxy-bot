"""UX-D fun panel (f.funpanel): action+member selection, 8ball/dice modal tests."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.fun as fun_mod  # noqa: E402


def make_ctx(user_id=111):
    member = MagicMock(spec=discord.Member)
    member.id = user_id
    member.display_name = "Sahip"
    return SimpleNamespace(author=member, guild=MagicMock())


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.message.delete = AsyncMock()
    return interaction


def make_cog():
    cog = fun_mod.Fun(SimpleNamespace())
    cog.hug = SimpleNamespace(callback=AsyncMock())
    cog.slap = SimpleNamespace(callback=AsyncMock())
    cog.coinflip = SimpleNamespace(callback=AsyncMock())
    cog.roll = SimpleNamespace(callback=AsyncMock())
    cog._8ball = SimpleNamespace(callback=AsyncMock())
    return cog


class TestFunPanel(unittest.IsolatedAsyncioTestCase):
    async def test_panel_structure(self):
        cog = make_cog()
        view = fun_mod.FunPanelView(cog, make_ctx())
        values = [o.value for o in view.action_select.options]
        self.assertIn("hug", values)
        self.assertIn("slap", values)
        labels = {c.label for c in view.children if hasattr(c, "label")}
        self.assertEqual(labels, {"Uygula", "8-Top", "Zar", "Yazı Tura"})

    async def test_apply_requires_action_and_member(self):
        cog = make_cog()
        view = fun_mod.FunPanelView(cog, make_ctx())
        await view.btn_apply.callback(make_interaction())
        cog.hug.callback.assert_not_called()

    async def test_apply_calls_existing_hug_callback(self):
        cog = make_cog()
        ctx = make_ctx()
        view = fun_mod.FunPanelView(cog, ctx)
        view.action = "hug"
        member = MagicMock(spec=discord.Member)
        member.id = 222
        view.member = member
        await view.btn_apply.callback(make_interaction())
        cog.hug.callback.assert_awaited_once_with(cog, ctx, member=member)

    async def test_apply_slap_passes_reason_none(self):
        cog = make_cog()
        ctx = make_ctx()
        view = fun_mod.FunPanelView(cog, ctx)
        view.action = "slap"
        view.member = MagicMock(spec=discord.Member)
        await view.btn_apply.callback(make_interaction())
        cog.slap.callback.assert_awaited_once()
        self.assertIsNone(cog.slap.callback.call_args.kwargs["reason"])

    async def test_selects_store_state(self):
        cog = make_cog()
        view = fun_mod.FunPanelView(cog, make_ctx())
        view.action_select._values = ["pat"]
        await view._on_action(make_interaction())
        self.assertEqual(view.action, "pat")
        member = MagicMock(spec=discord.Member)
        member.id = 222
        member.display_name = "Hedef"
        view.user_select._values = [member]
        await view._on_user(make_interaction())
        self.assertIs(view.member, member)

    async def test_8ball_button_opens_modal_without_defer(self):
        cog = make_cog()
        view = fun_mod.FunPanelView(cog, make_ctx())
        interaction = make_interaction()
        await view.btn_8ball.callback(interaction)
        interaction.response.defer.assert_not_called()
        interaction.response.send_modal.assert_awaited_once()
        self.assertIsInstance(interaction.response.send_modal.call_args.args[0], fun_mod.EightBallModal)

    async def test_eightball_modal_calls_callback_with_question(self):
        cog = make_cog()
        ctx = make_ctx()
        modal = fun_mod.EightBallModal(cog, ctx)
        modal.question = SimpleNamespace(value="  Bugün şanslı mıyım? ")
        await modal.on_submit(make_interaction())
        cog._8ball.callback.assert_awaited_once_with(cog, ctx, question="Bugün şanslı mıyım?")

    async def test_dice_modal_validates_sides(self):
        cog = make_cog()
        ctx = make_ctx()
        modal = fun_mod.DiceModal(cog, ctx)
        modal.sides = SimpleNamespace(value="1")
        await modal.on_submit(make_interaction())
        cog.roll.callback.assert_not_called()
        modal2 = fun_mod.DiceModal(cog, ctx)
        modal2.sides = SimpleNamespace(value="20")
        await modal2.on_submit(make_interaction())
        cog.roll.callback.assert_awaited_once_with(cog, ctx, sides=20)

    async def test_other_user_rejected(self):
        cog = make_cog()
        view = fun_mod.FunPanelView(cog, make_ctx())
        interaction = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))

    async def test_coinflip_button_calls_callback(self):
        cog = make_cog()
        ctx = make_ctx()
        view = fun_mod.FunPanelView(cog, ctx)
        await view.btn_coinflip.callback(make_interaction())
        cog.coinflip.callback.assert_awaited_once_with(cog, ctx)


if __name__ == "__main__":
    unittest.main()
