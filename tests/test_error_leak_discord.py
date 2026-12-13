"""Tests for secret/stack leakage in error texts returned to users on the
Discord side (UX-G t_b91e1683).

Scope: private_voice lock/hide buttons, the ModPanel confirmation flow, and
ticket channel creation. Exception text (Oracle hosts, tokens, file paths,
type names) must not reach the user; details go only to the log
(log.exception). The special 429 message is preserved.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.administration.moderation as mod  # noqa: E402
import Commands.private_voice as pv  # noqa: E402
import Commands.tickets as tickets  # noqa: E402

SECRET = "SECRET_ORACLE ORA-12170 host=db.internal:1521 token=BotSEKRET C:/gizli/yol"


def _sent_texts(interaction):
    texts = []
    for mock in (interaction.response.send_message, interaction.followup.send):
        for c in mock.call_args_list:
            texts.append(str(c.args) + str(c.kwargs))
    return " ".join(texts)


class _Fake429(Exception):
    status = 429


def _pv_interaction(exc):
    interaction = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.is_done = MagicMock(return_value=True)
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.channel = MagicMock()
    interaction.channel.id = 555
    interaction.channel.overwrites_for = MagicMock(
        return_value=discord.PermissionOverwrite(connect=None))
    interaction.channel.set_permissions = AsyncMock(side_effect=exc)
    interaction.channel.edit = AsyncMock(side_effect=exc)
    interaction.guild = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = 4242
    interaction.client = MagicMock()
    interaction.client.db.execute = AsyncMock()
    interaction.client.get_cog = MagicMock(return_value=None)
    interaction.edit_original_response = AsyncMock()
    return interaction


class TestPrivateVoiceLeak(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        pv._pv_action_ts.clear()
    async def test_lock_room_error_generic_and_logged(self):
        view = pv.PrivateVoiceView()
        interaction = _pv_interaction(RuntimeError(SECRET))
        with self.assertLogs(pv.log, level="ERROR") as cm:
            await view.lock_room.callback(interaction)
        sent = _sent_texts(interaction)
        self.assertIn("hata oluştu", sent)
        self.assertNotIn("SECRET_ORACLE", sent)
        self.assertNotIn("ORA-12170", sent)
        self.assertNotIn("db.internal", sent)
        self.assertNotIn("RuntimeError", sent)
        # details stay in the log
        self.assertIn("SECRET_ORACLE", "\n".join(cm.output))

    async def test_hide_room_error_generic_and_logged(self):
        view = pv.PrivateVoiceView()
        interaction = _pv_interaction(RuntimeError(SECRET))
        with self.assertLogs(pv.log, level="ERROR") as cm:
            await view.hide_room.callback(interaction)
        sent = _sent_texts(interaction)
        self.assertNotIn("SECRET_ORACLE", sent)
        self.assertNotIn("RuntimeError", sent)
        self.assertIn("SECRET_ORACLE", "\n".join(cm.output))

    async def test_lock_room_429_message_preserved_no_leak(self):
        view = pv.PrivateVoiceView()
        interaction = _pv_interaction(_Fake429(SECRET))
        with self.assertLogs(pv.log, level="ERROR"):
            await view.lock_room.callback(interaction)
        sent = _sent_texts(interaction)
        self.assertIn("Discord API limitine", sent)
        self.assertNotIn("SECRET_ORACLE", sent)


class TestModConfirmLeak(unittest.IsolatedAsyncioTestCase):
    async def test_confirm_execute_error_generic_and_logged(self):
        bot = MagicMock()
        bot.get_context = AsyncMock(return_value=MagicMock())
        cog = mod.Moderation(bot)
        cog.bot = bot
        view = mod.ModConfirmView(cog, owner_id=111, action="purge",
                                   payload={"amount": 5}, summary="5 mesaj")
        view._execute = AsyncMock(side_effect=RuntimeError(SECRET))

        interaction = MagicMock()
        interaction.user.id = 111
        interaction.response.defer = AsyncMock()
        interaction.response.send_message = AsyncMock()
        interaction.followup.send = AsyncMock()

        with patch.object(mod, "evaluate_kumiho_permissions",
                          new=AsyncMock(return_value=True)):
            with self.assertLogs(mod.log, level="ERROR") as cm:
                await view.btn_confirm.callback(interaction)
        sent = _sent_texts(interaction)
        self.assertIn("İşlem uygulanamadı", sent)
        self.assertNotIn("SECRET_ORACLE", sent)
        self.assertNotIn("ORA-12170", sent)
        self.assertIn("SECRET_ORACLE", "\n".join(cm.output))


class TestTicketCreateLeak(unittest.IsolatedAsyncioTestCase):
    async def test_channel_create_error_generic_and_logged(self):
        bot = MagicMock()
        cog = tickets.Tickets(bot)
        cog.bot = bot
        bot.db.fetchall = AsyncMock(return_value=[])
        bot.db.execute = AsyncMock()

        guild = MagicMock()
        guild.create_text_channel = AsyncMock(side_effect=RuntimeError(SECRET))
        guild.default_role = MagicMock()
        guild.me = MagicMock()

        modal = tickets.TicketReasonModal(cog, guild, category=MagicMock(),
                                          support_roles=[], support_users=[],
                                          admin_roles=[], ticket_counter=0)
        modal.reason = SimpleNamespace(value="yardım")

        interaction = MagicMock()
        interaction.response.defer = AsyncMock()
        interaction.response.send_message = AsyncMock()
        interaction.followup.send = AsyncMock()
        interaction.user = MagicMock()
        interaction.user.id = 777
        interaction.user.name = "kullanici"

        with self.assertLogs(tickets.log, level="ERROR") as cm:
            await modal.on_submit(interaction)
        sent = _sent_texts(interaction)
        self.assertIn("bir hata oluştu", sent)
        self.assertNotIn("SECRET_ORACLE", sent)
        self.assertNotIn("ORA-12170", sent)
        self.assertIn("SECRET_ORACLE", "\n".join(cm.output))


class TestNoRawExceptionEchoStatic(unittest.TestCase):
    """Source scan: the old raw-echo patterns must not return."""

    def _src(self, rel):
        with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as f:
            return f.read()

    def test_private_voice_no_type_str_echo(self):
        src = self._src("Commands/private_voice.py")
        self.assertNotIn("{type(e).__name__}", src)
        self.assertNotIn("Bir hata oluştu: {type(e)", src)

    def test_moderation_no_bare_e_echo_in_confirm(self):
        src = self._src("Commands/administration/moderation.py")
        self.assertNotIn("İşlem uygulanamadı: `{e}`", src)

    def test_tickets_no_bare_e_echo(self):
        src = self._src("Commands/tickets.py")
        self.assertNotIn("hata oluştu: {e}", src)


if __name__ == "__main__":
    unittest.main()
