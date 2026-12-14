"""Events/voice + Events/applications: log-send Forbidden silencing.

When the mock send raises discord.Forbidden at every send point:
- the handler completes (exception does not propagate, no retry: send once),
- a log.warning is produced (guild/channel context + exc),
- the DB log is written before sending (the log_db_event call remains as-is).
"""
import asyncio
import logging
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

import Events.applications as applications_module
import Events.voice as voice_module


class _Tag:
    def __init__(self, name):
        self.name = name

    def __hash__(self):
        return hash(self.name)

    def __eq__(self, other):
        return isinstance(other, _Tag) and other.name == self.name


def _forbidden():
    resp = SimpleNamespace(status=403, reason="Forbidden", message="Forbidden", code=50013)
    return discord.Forbidden(resp, "Missing Access")


def _channel(cid=777, name="ses-kanal"):
    return SimpleNamespace(id=cid, name=name, mention=f"<#{cid}>")


def _member(guild_id=999):
    return SimpleNamespace(
        id=333, bot=False, name="uye-a",
        guild=SimpleNamespace(id=guild_id),
        display_avatar=SimpleNamespace(url="http://x/a.png"),
        mention="<@333>",
    )


def _voice_state(channel, stream=False, video=False):
    return SimpleNamespace(channel=channel, self_stream=stream, self_video=video)


class VoiceForbiddenBase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bot = MagicMock()
        self.bot.db.update_user_cache = AsyncMock()
        self.bot.db.update_channel_cache = AsyncMock()
        self.bot.db.log_db_event = AsyncMock()
        self.cog = voice_module.VoiceEvents(self.bot)
        self.log_channel = SimpleNamespace(id=555)
        self.log_channel.send = AsyncMock(side_effect=_forbidden())
        self.settings = {
            "ses_join_on": 1, "ses_switch_on": 1,
            "ses_stream_on": 1, "ses_camera_on": 1,
        }

        async def _settings(guild):
            return self.log_channel, self.settings

        self.cog.get_log_settings = _settings
        self.member = _member()
        self.chan_a = _channel(100, "a")
        self.chan_b = _channel(200, "b")

    async def _run(self, before, after):
        with self.assertLogs("Events.voice", level="WARNING") as cm:
            await self.cog.on_voice_state_update(self.member, before, after)
        self.assertEqual(self.log_channel.send.await_count, 1)  # no retry
        self.assertTrue(any(r.levelno == logging.WARNING for r in cm.records))
        output = "\n".join(cm.output)
        self.assertIn("999", output)   # guild context
        self.assertIn("555", output)   # log channel context
        self.assertIn("Missing Access", output)  # exc
        self.assertGreaterEqual(self.bot.db.log_db_event.await_count, 1)


class TestVoiceForbiddenLog(VoiceForbiddenBase):
    async def test_join_forbidden_warns(self):
        await self._run(_voice_state(None), _voice_state(self.chan_a))

    async def test_leave_forbidden_warns(self):
        self.cog.sessions[self.member.id] = 0
        await self._run(_voice_state(self.chan_a), _voice_state(None))

    async def test_switch_forbidden_warns(self):
        await self._run(_voice_state(self.chan_a), _voice_state(self.chan_b))

    async def test_stream_forbidden_warns(self):
        await self._run(
            _voice_state(self.chan_a, stream=False),
            _voice_state(self.chan_a, stream=True),
        )

    async def test_camera_forbidden_warns(self):
        await self._run(
            _voice_state(self.chan_a, video=False),
            _voice_state(self.chan_a, video=True),
        )


class TestApplicationsForbiddenLog(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bot = MagicMock()
        self.bot.db.log_db_event = AsyncMock()
        self.cog = applications_module.ApplicationEvents(self.bot)
        self.log_channel = SimpleNamespace(id=555)
        self.log_channel.send = AsyncMock(side_effect=_forbidden())

        async def _log_channel(guild):
            return self.log_channel

        self.cog.get_log_channel = _log_channel

    def _thread(self, tag_name):
        parent = MagicMock()
        parent.__class__ = discord.ForumChannel
        parent.name = "basvuru-forum"
        parent.mention = "<#900>"
        after = MagicMock()
        after.__class__ = discord.ForumChannel  # parent check via after.parent
        after.parent = parent
        after.guild = SimpleNamespace(id=999)
        after.owner_id = 333
        after.id = 4242
        after.name = "Basvuru-1"
        after.mention = "<#4242>"
        after.applied_tags = {_Tag(tag_name)}
        before = SimpleNamespace(applied_tags=set())
        return before, after

    async def _run(self, tag_name, event_type):
        before, after = self._thread(tag_name)
        with self.assertLogs("Events.applications", level="WARNING") as cm:
            await self.cog.on_thread_update(before, after)
        self.assertEqual(self.log_channel.send.await_count, 1)
        output = "\n".join(cm.output)
        self.assertIn("999", output)
        self.assertIn("555", output)
        self.assertIn("Missing Access", output)
        self.bot.db.log_db_event.assert_awaited_once()
        self.assertEqual(
            self.bot.db.log_db_event.await_args.kwargs.get("event_type", None)
            or self.bot.db.log_db_event.await_args[1].get("event_type"),
            event_type,
        )

    async def test_accept_forbidden_warns(self):
        await self._run("Kabul Edildi", "app_accept")

    async def test_reject_forbidden_warns(self):
        await self._run("Reddedildi", "app_reject")


if __name__ == "__main__":
    unittest.main()
