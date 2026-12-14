"""PrivateVoice panel button spam/cooldown abuse tests (UX-G t_b91e1683).

The Lock/hide/bitrate buttons live in a persistent view (timeout=None);
without a cooldown, a double click flips the toggle twice and every click
produces a channel permission edit API call + DB write. For the same
(channel, user) there is a 2 s protection: the second click is blocked
with an ephemeral warning.
"""
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.private_voice as pv  # noqa: E402


def _interaction(user_id=4242, channel_id=555):
    interaction = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.is_done = MagicMock(return_value=True)
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.channel = MagicMock()
    interaction.channel.id = channel_id
    interaction.channel.overwrites_for = MagicMock(
        return_value=discord.PermissionOverwrite(connect=None))
    interaction.channel.set_permissions = AsyncMock()
    interaction.channel.edit = AsyncMock()
    interaction.channel.bitrate = 64000
    interaction.guild = MagicMock()
    interaction.guild.bitrate_limit = 384000
    interaction.guild.default_role = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.client = MagicMock()
    interaction.client.db.execute = AsyncMock()
    interaction.client.get_cog = MagicMock(return_value=None)
    interaction.edit_original_response = AsyncMock()
    return interaction


class TestPvCooldownHelper(unittest.TestCase):
    def setUp(self):
        pv._pv_action_ts.clear()

    def test_first_allowed_second_blocked(self):
        self.assertFalse(pv._pv_action_on_cooldown(1, 10))
        self.assertTrue(pv._pv_action_on_cooldown(1, 10))

    def test_other_user_or_channel_allowed(self):
        self.assertFalse(pv._pv_action_on_cooldown(1, 10))
        self.assertFalse(pv._pv_action_on_cooldown(1, 11))
        self.assertFalse(pv._pv_action_on_cooldown(2, 10))

    def test_allowed_after_window(self):
        with patch.object(pv.time, "monotonic", side_effect=[100.0, 100.5, 103.0]):
            self.assertFalse(pv._pv_action_on_cooldown(1, 10))
            self.assertTrue(pv._pv_action_on_cooldown(1, 10))   # 0.5 s
            self.assertFalse(pv._pv_action_on_cooldown(1, 10))  # 3 s have passed


class TestPvButtonSpam(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        pv._pv_action_ts.clear()

    async def test_lock_double_click_second_blocked(self):
        view = pv.PrivateVoiceView()
        first = _interaction()
        await view.lock_room.callback(first)
        self.assertEqual(first.channel.set_permissions.call_count, 1)

        second = _interaction()
        await view.lock_room.callback(second)
        self.assertEqual(second.channel.set_permissions.call_count, 0)
        second.followup.send.assert_called_once()
        self.assertIn("Çok hızlı", str(second.followup.send.call_args))

    async def test_hide_after_lock_blocked_same_window(self):
        view = pv.PrivateVoiceView()
        await view.lock_room.callback(_interaction())
        second = _interaction()
        await view.hide_room.callback(second)
        self.assertEqual(second.channel.set_permissions.call_count, 0)

    async def test_different_owner_not_blocked(self):
        view = pv.PrivateVoiceView()
        await view.lock_room.callback(_interaction(user_id=1))
        other = _interaction(user_id=2)
        await view.lock_room.callback(other)
        self.assertEqual(other.channel.set_permissions.call_count, 1)


if __name__ == "__main__":
    unittest.main()
