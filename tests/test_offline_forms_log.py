"""Events/offline_forms: silent data-loss logging tests.

Pins:
- in the no-guild / no-channel branches, log.warning *before* DELETE
  (with guild_id/channel_id/form id; embed_json content is not logged),
- on send error, DELETE before send (race-fix flow unchanged) + log.error
  context (IDs) and exc_info,
- exc_info on random_publish_loop / on_presence_update errors,
- missing row keys must not crash the except block's access to IDs
  (IDs initialized before the try),
- success path: DELETE + send + info unchanged.
"""
import asyncio
import json
import logging
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

from Events.offline_forms import OfflineForms

SECRET = "COK_GIZLI_FORM_ICERIGI_12345"
GUILD_ID = 111
CHANNEL_ID = 222
FORM_ID = 7


def make_row(**overrides):
    row = {
        "id": FORM_ID,
        "guild_id": GUILD_ID,
        "channel_id": CHANNEL_ID,
        "embed_json": json.dumps({
            "title": "Itiraf",
            "description": SECRET,
            "footer": {"text": "Form ID: 99"},
        }),
    }
    row.update(overrides)
    return row


class _CaptureHandler(logging.Handler):
    def __init__(self, events):
        super().__init__(level=logging.DEBUG)
        self.events = events
        self.records = []

    def emit(self, record):
        self.records.append(record)
        self.events.append(("log", record.levelno, record.getMessage()))

    def messages(self, levelno=None):
        return [r.getMessage() for r in self.records
                if levelno is None or r.levelno == levelno]


class _FakeDB:
    def __init__(self, events, fetchall_side_effect=None):
        self.events = events
        self.execute = AsyncMock(side_effect=self._execute)
        self.fetchall = AsyncMock(side_effect=fetchall_side_effect or AsyncMock())

    async def _execute(self, query, *args):
        self.events.append(("execute", query, args))


class OfflineFormsLogTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.events = []
        self.handler = _CaptureHandler(self.events)
        logger = logging.getLogger("Events.offline_forms")
        logger.addHandler(self.handler)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        self._logger = logger

    def tearDown(self):
        self._logger.removeHandler(self.handler)

    def make_cog(self, guild, db=None, channel=None):
        cog = OfflineForms.__new__(OfflineForms)  # __init__/loop start skipped
        bot = SimpleNamespace(
            get_guild=MagicMock(return_value=guild),
            db=db or _FakeDB(self.events),
        )
        cog.bot = bot
        return cog

    def guild_with(self, channel):
        return SimpleNamespace(get_channel=MagicMock(return_value=channel))

    def assert_secret_not_logged(self):
        for record in self.handler.records:
            self.assertNotIn(SECRET, record.getMessage())

    async def test_guild_yok_delete_oncesi_warning_ile_silinir(self):
        cog = self.make_cog(guild=None)  # bot.get_guild -> None

        await cog._publish_form(make_row())

        warnings = self.handler.messages(logging.WARNING)
        self.assertEqual(len(warnings), 1, self.handler.messages())
        for token in (str(GUILD_ID), str(CHANNEL_ID), str(FORM_ID)):
            self.assertIn(token, warnings[0])
        # warning BEFORE DELETE (silent loss must be visible)
        kinds = [e[0] for e in self.events]
        self.assertEqual(kinds, ["log", "execute"])
        delete = self.events[1]
        self.assertIn("DELETE FROM pending_offline_forms", delete[1])
        self.assertEqual(delete[2], (FORM_ID,))
        self.assert_secret_not_logged()

    async def test_kanal_yok_delete_oncesi_warning_ile_silinir(self):
        cog = self.make_cog(guild=self.guild_with(None))

        await cog._publish_form(make_row())

        warnings = self.handler.messages(logging.WARNING)
        self.assertEqual(len(warnings), 1, self.handler.messages())
        for token in (str(GUILD_ID), str(CHANNEL_ID), str(FORM_ID)):
            self.assertIn(token, warnings[0])
        kinds = [e[0] for e in self.events]
        self.assertEqual(kinds, ["log", "execute"])
        self.assert_secret_not_logged()

    async def test_send_hatasi_exc_info_ve_baglam_ile_loglanir(self):
        channel = SimpleNamespace(send=AsyncMock(
            side_effect=RuntimeError("send boom")))
        cog = self.make_cog(guild=self.guild_with(channel))

        await cog._publish_form(make_row())

        errors = [r for r in self.handler.records if r.levelno == logging.ERROR]
        self.assertEqual(len(errors), 1, self.handler.messages())
        msg = errors[0].getMessage()
        for token in (str(GUILD_ID), str(CHANNEL_ID), str(FORM_ID), "send boom"):
            self.assertIn(token, msg)
        self.assertIsNotNone(errors[0].exc_info)
        self.assertIs(errors[0].exc_info[0], RuntimeError)
        # race-fix flow unchanged: DELETE before send (send mock error after log)
        kinds = [e[0] for e in self.events]
        self.assertEqual(kinds, ["execute", "log"])
        self.assert_secret_not_logged()

    async def test_eksik_satir_anahtari_exceptte_cokmez(self):
        row = make_row()
        del row["guild_id"]
        cog = self.make_cog(guild=self.guild_with(SimpleNamespace(send=AsyncMock())))

        await cog._publish_form(row)  # must not leak NameError/KeyError

        errors = [r for r in self.handler.records if r.levelno == logging.ERROR]
        self.assertEqual(len(errors), 1, self.handler.messages())
        self.assertIsNotNone(errors[0].exc_info)
        self.assert_secret_not_logged()

    async def test_basari_yolu_aynen_delete_send_info(self):
        channel = SimpleNamespace(send=AsyncMock())
        cog = self.make_cog(guild=self.guild_with(channel))

        await cog._publish_form(make_row())

        self.assertEqual(cog.bot.db.execute.await_count, 1)
        channel.send.assert_awaited_once()
        self.assertIn("embed", channel.send.await_args.kwargs)
        infos = self.handler.messages(logging.INFO)
        self.assertTrue(any(str(FORM_ID) in m for m in infos), infos)
        self.assertEqual(self.handler.messages(logging.ERROR), [])
        self.assertEqual(self.handler.messages(logging.WARNING), [])
        self.assert_secret_not_logged()

    async def test_random_publish_loop_hatasi_exc_info_ile_loglanir(self):
        db = _FakeDB(self.events, fetchall_side_effect=RuntimeError("db boom"))
        cog = self.make_cog(guild=None, db=db)

        await OfflineForms.random_publish_loop.coro(cog)

        errors = [r for r in self.handler.records if r.levelno == logging.ERROR]
        self.assertEqual(len(errors), 1, self.handler.messages())
        self.assertIsNotNone(errors[0].exc_info)
        self.assertIs(errors[0].exc_info[0], RuntimeError)

    async def test_on_presence_update_hatasi_exc_info_ile_loglanir(self):
        db = _FakeDB(self.events, fetchall_side_effect=RuntimeError("db boom"))
        cog = self.make_cog(guild=None, db=db)
        before = SimpleNamespace(status=discord.Status.online, id=555)
        after = SimpleNamespace(status=discord.Status.offline, id=555)

        await OfflineForms.on_presence_update(cog, before, after)

        errors = [r for r in self.handler.records if r.levelno == logging.ERROR]
        self.assertEqual(len(errors), 1, self.handler.messages())
        self.assertIsNotNone(errors[0].exc_info)
        self.assertIs(errors[0].exc_info[0], RuntimeError)


if __name__ == "__main__":
    unittest.main()
