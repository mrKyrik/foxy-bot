"""Regression: ses_camera_on must reach the voice camera embed decision
through the REAL ``get_log_settings`` SELECT in Events/voice.py.

The pre-existing test (test_events_forbidden_log.py) bypasses the SELECT by
injecting a settings dict that already contains ``ses_camera_on``.  The
production SELECT omitted the column, so ``settings.get("ses_camera_on")``
was always None and the camera embed never fired regardless of the toggle.

This test goes through the real path: a fake DB whose ``fetchone`` honours
the column list in the actual query string (returns ONLY the columns the
SELECT asks for, like a real DB row), so if ``ses_camera_on`` ever drops
out of the SELECT the camera embed decision below fails again.
"""
import re
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import Events.voice as voice_module


def _channel(cid, name="ses-kanal"):
    return SimpleNamespace(id=cid, name=name, mention=f"<#{cid}>")


class _SelectHonouringDB:
    """Fake DB: fetchone returns only the columns named in the SELECT."""

    def __init__(self, stored_row):
        self.stored_row = stored_row
        self.update_user_cache = AsyncMock()
        self.update_channel_cache = AsyncMock()
        self.log_db_event = AsyncMock()
        self.queries = []

    async def fetchone(self, query, *args):
        self.queries.append(query)
        m = re.search(r"SELECT\s+(.+?)\s+FROM\s+", query, re.IGNORECASE | re.DOTALL)
        assert m, f"unparsable SELECT: {query!r}"
        cols = [c.strip() for c in m.group(1).split(",")]
        if cols == ["*"]:
            return dict(self.stored_row)
        return {c: self.stored_row[c] for c in cols if c in self.stored_row}


class TestVoiceCameraSelectPath(unittest.IsolatedAsyncioTestCase):
    def _build(self, ses_camera_on):
        self.log_channel = _channel(555, "ses-log")
        self.log_channel.send = AsyncMock()

        stored = {
            "ses_channel": "555",
            "ses_join_on": 1,
            "ses_switch_on": 1,
            "ses_stream_on": 1,
            "ses_camera_on": ses_camera_on,
        }
        self.db = _SelectHonouringDB(stored)

        self.bot = MagicMock()
        self.bot.db = self.db
        # _resolve_loc: MagicMock db has no coroutine locale getters -> "tr".
        self.cog = voice_module.VoiceEvents(self.bot)

        self.guild = SimpleNamespace(
            id=999,
            get_channel=lambda cid: self.log_channel,
        )
        self.member = SimpleNamespace(
            id=333, bot=False, name="uye-a",
            guild=self.guild,
            display_avatar=SimpleNamespace(url="http://x/a.png"),
            mention="<@333>",
        )
        self.chan = _channel(100, "a")

    def _state(self, video):
        return SimpleNamespace(channel=self.chan, self_stream=False, self_video=video)

    async def test_get_log_settings_selects_ses_camera_on(self):
        self._build(ses_camera_on=1)
        channel, settings = await self.cog.get_log_settings(self.guild)
        self.assertIs(channel, self.log_channel)
        self.assertIsNotNone(settings)
        self.assertEqual(settings.get("ses_camera_on"), 1)
        # Every toggle voice.py consults must be in the SELECT list.
        selects = " ".join(self.db.queries)
        for col in ("ses_join_on", "ses_switch_on", "ses_stream_on", "ses_camera_on"):
            self.assertIn(col, selects)

    async def test_camera_on_toggle_sends_embed_via_real_select(self):
        self._build(ses_camera_on=1)
        await self.cog.on_voice_state_update(
            self.member, self._state(video=False), self._state(video=True))
        self.assertEqual(self.log_channel.send.await_count, 1)
        embed = self.log_channel.send.await_args.kwargs["embed"]
        self.assertTrue(embed.title)
        self.assertTrue(embed.description)

    async def test_camera_off_toggle_suppresses_embed_via_real_select(self):
        self._build(ses_camera_on=0)
        await self.cog.on_voice_state_update(
            self.member, self._state(video=False), self._state(video=True))
        self.assertEqual(self.log_channel.send.await_count, 0)
        # Archive path still runs (gated separately on db_log_settings).
        self.assertGreaterEqual(self.db.log_db_event.await_count, 1)

    async def test_stream_still_uses_its_own_toggle(self):
        # ses_stream_on=0 with camera on: a stream transition must not fire,
        # proving the two toggles are not conflated through the SELECT.
        self._build(ses_camera_on=1)
        self.db.stored_row["ses_stream_on"] = 0
        before = SimpleNamespace(channel=self.chan, self_stream=False, self_video=False)
        after = SimpleNamespace(channel=self.chan, self_stream=True, self_video=False)
        await self.cog.on_voice_state_update(self.member, before, after)
        self.assertEqual(self.log_channel.send.await_count, 0)


if __name__ == "__main__":
    unittest.main()
