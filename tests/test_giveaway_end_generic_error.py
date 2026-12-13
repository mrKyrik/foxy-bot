"""Giveaways._end_giveaway sessiz veri kaybi duzeltmesi testleri.

Kapsam: fetch_message genel `except Exception` dali (eski davranis: log yok,
history append yok -> cekilis active'den dusup tamamen kayboluyordu).
Duzeltme: log.exception + data["history"].append(gw) (NotFound deseni).

Diger dallar (NotFound / guild yok / kanal yok) davranisinin degismedigi de
burada sabitlenir.
"""

import asyncio
import logging
import unittest

import discord

import Commands.giveaways as gw_module


class _FakeResponse:
    status = 404
    reason = "Not Found"


class _FakeChannel:
    def __init__(self, exc=None):
        self._exc = exc
        self.fetched = []

    async def fetch_message(self, message_id):
        self.fetched.append(message_id)
        if self._exc is not None:
            raise self._exc
        raise AssertionError("fetch_message cagrilmamaliydi")


class _FakeGuild:
    def __init__(self, channel=None):
        self._channel = channel

    def get_channel(self, channel_id):
        return self._channel


class _FakeBot:
    def __init__(self, guild=None):
        self._guild = guild

    def get_guild(self, guild_id):
        return self._guild


class _CaptureHandler(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


def _make_cog(bot):
    cog = gw_module.Giveaways.__new__(gw_module.Giveaways)
    cog.bot = bot
    return cog


def _make_gw():
    return {
        "guild_id": 111,
        "channel_id": 222,
        "message_id": 333,
        "end_time": 0,
        "prize": "Nitro",
        "winners_count": 1,
    }


class TestEndGiveawayGenericError(unittest.TestCase):
    def _run(self, cog, gw, data):
        asyncio.run(cog._end_giveaway(gw, data))

    def test_01_generic_exception_logs_and_appends_history(self):
        channel = _FakeChannel(exc=RuntimeError("boom: gecici Discord hatasi"))
        cog = _make_cog(_FakeBot(_FakeGuild(channel)))
        gw = _make_gw()
        data = {"active": [gw], "history": []}

        handler = _CaptureHandler()
        old_level = gw_module.log.level
        gw_module.log.setLevel(logging.DEBUG)
        gw_module.log.addHandler(handler)
        try:
            self._run(cog, gw, data)
        finally:
            gw_module.log.removeHandler(handler)
            gw_module.log.setLevel(old_level)

        # history append: cekilis kaybolmuyor, gecmise tasiniyor
        self.assertEqual(data["history"], [gw])
        # log.exception: ERROR seviyesi + exc_info tasiyan en az bir kayit
        error_records = [
            r for r in handler.records
            if r.levelno >= logging.ERROR and r.exc_info is not None
        ]
        self.assertTrue(
            error_records,
            f"log.exception kaydi yok; kayitlar: "
            f"{[(r.levelname, r.getMessage()) for r in handler.records]}",
        )
        self.assertIs(error_records[0].exc_info[0], RuntimeError)

    def test_02_generic_http_exception_appends_history(self):
        # discord.HTTPException/Forbidden gibi HTTP hatalari da genel dali yakalar
        channel = _FakeChannel(
            exc=discord.Forbidden(_FakeResponse(), "yetki yok")
        )
        cog = _make_cog(_FakeBot(_FakeGuild(channel)))
        gw = _make_gw()
        data = {"active": [gw], "history": []}

        # log.exception ciktisi test kosusunda gurultu yapmasin diye yakala
        handler = _CaptureHandler()
        gw_module.log.addHandler(handler)
        try:
            self._run(cog, gw, data)
        finally:
            gw_module.log.removeHandler(handler)

        self.assertEqual(data["history"], [gw])
        self.assertTrue(handler.records, "log.exception kaydi yok")

    def test_03_notfound_appends_history_unchanged(self):
        channel = _FakeChannel(
            exc=discord.NotFound(_FakeResponse(), "mesaj yok")
        )
        cog = _make_cog(_FakeBot(_FakeGuild(channel)))
        gw = _make_gw()
        data = {"active": [gw], "history": []}

        self._run(cog, gw, data)

        self.assertEqual(data["history"], [gw])

    def test_04_no_guild_appends_history_unchanged(self):
        cog = _make_cog(_FakeBot(guild=None))
        gw = _make_gw()
        data = {"active": [gw], "history": []}

        self._run(cog, gw, data)

        self.assertEqual(data["history"], [gw])

    def test_05_no_channel_appends_history_unchanged(self):
        cog = _make_cog(_FakeBot(_FakeGuild(channel=None)))
        gw = _make_gw()
        data = {"active": [gw], "history": []}

        self._run(cog, gw, data)

        self.assertEqual(data["history"], [gw])


if __name__ == "__main__":
    unittest.main()
