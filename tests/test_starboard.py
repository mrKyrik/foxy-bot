"""GAP-B1 (G11) starboard tests.

Scope: threshold crossing posts exactly once, further stars only update
the count, dropping below the threshold deletes the post and its entry,
bot/starboard-channel/disabled guards, config permission and channel
rejections, reaction listeners, DB accessor parsing and the SQL fallback.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

from Commands.starboard import Starboard, _is_star  # noqa: E402


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


class FakeDB:
    """Accessor-level fake for the starboard Database methods."""

    def __init__(self):
        self.settings = {}  # guild_id -> {"channel_id", "threshold"}
        self.entries = {}   # (guild_id, message_id) -> entry dict

    async def get_starboard_settings(self, guild_id):
        row = self.settings.get(str(guild_id))
        return dict(row) if row else None

    async def set_starboard_settings(self, guild_id, channel_id="__UNSET__", threshold="__UNSET__"):
        row = self.settings.setdefault(
            str(guild_id), {"channel_id": None, "threshold": 3}
        )
        if channel_id != "__UNSET__":
            row["channel_id"] = str(channel_id) if channel_id is not None else None
        if threshold != "__UNSET__":
            row["threshold"] = int(threshold)

    async def get_starboard_entry(self, guild_id, message_id):
        row = self.entries.get((str(guild_id), str(message_id)))
        return dict(row) if row else None

    async def upsert_starboard_entry(self, guild_id, message_id, channel_id, sb_id, count):
        self.entries[(str(guild_id), str(message_id))] = {
            "channel_id": str(channel_id),
            "starboard_message_id": str(sb_id),
            "star_count": int(count),
        }

    async def delete_starboard_entry(self, guild_id, message_id):
        self.entries.pop((str(guild_id), str(message_id)), None)


class FakeSQLDB:
    """No Database accessors: exercises the cog's plain-SQL fallback."""

    def __init__(self):
        self.settings_row = {"channel_id": "555", "threshold": 4}
        self.executed = []

    async def fetchone(self, query, *args):
        if "starboard_settings" in query:
            return dict(self.settings_row)
        return None

    async def execute(self, query, *args):
        self.executed.append((query, args))
        if "starboard_settings" in query:
            self.settings_row = {"channel_id": args[1], "threshold": args[2]}


_sent_counter = [1000]


class FakeMessage:
    def __init__(self, mid, guild, channel, author=None, content="hello", reactions=None):
        self.id = mid
        self.guild = guild
        self.channel = channel
        self.author = author or SimpleNamespace(
            bot=False, display_name="alice", display_avatar=None
        )
        self.content = content
        self.created_at = None
        self.jump_url = f"https://discord.com/channels/{guild.id}/{channel.id}/{mid}"
        self.attachments = []
        self.reactions = reactions or []
        self.edit = AsyncMock()
        self.delete = AsyncMock()

    async def _fetch_side(self, mid):
        if mid == self.id:
            return self
        raise discord.NotFound(
            SimpleNamespace(status=404, reason="Not Found"), "unknown message"
        )


class FakeChannel:
    def __init__(self, cid, guild, name="chan"):
        self.id = cid
        self.guild = guild
        self.name = name
        self.sent = []
        self.messages = {}

    async def send(self, content=None, embed=None, allowed_mentions=None):
        _sent_counter[0] += 1
        msg = FakeMessage(_sent_counter[0], self.guild, self)
        msg.sent_embed = embed
        self.sent.append(msg)
        self.messages[msg.id] = msg
        return msg

    async def fetch_message(self, mid):
        msg = self.messages.get(int(mid))
        if msg is None:
            raise discord.NotFound(
                SimpleNamespace(status=404, reason="Not Found"), "unknown message"
            )
        return msg

    def permissions_for(self, member):
        return SimpleNamespace(send_messages=True, embed_links=True)


class FakeGuild:
    def __init__(self, gid=999):
        self.id = gid
        self.name = "Test Guild"
        self._channels = {}
        self.me = SimpleNamespace(id=777)

    def add(self, channel):
        self._channels[channel.id] = channel
        return channel

    def get_channel(self, cid):
        return self._channels.get(int(cid))


class StarboardBase(unittest.TestCase):
    def setUp(self):
        self.db = FakeDB()
        self.guild = FakeGuild()
        self.source = self.guild.add(FakeChannel(111, self.guild, "general"))
        self.board = self.guild.add(FakeChannel(555, self.guild, "starboard"))
        self.bot = SimpleNamespace(
            db=self.db,
            get_channel=lambda cid: self.guild.get_channel(cid),
            fetch_channel=AsyncMock(
                side_effect=lambda cid: self.guild.get_channel(cid)
            ),
        )
        self.cog = Starboard(self.bot)
        self.db.settings["999"] = {"channel_id": "555", "threshold": 3}
        author = SimpleNamespace(bot=False, display_name="alice", display_avatar=None)
        self.message = FakeMessage(4242, self.guild, self.source, author=author)
        self.source.messages[4242] = self.message

    def sync(self, message, count):
        return run(self.cog._sync_starboard(message, count))


class TestSyncRules(StarboardBase):
    def test_crossing_posts_once_with_content_link_and_count(self):
        outcome = self.sync(self.message, 3)
        self.assertEqual(outcome, "posted")
        self.assertEqual(len(self.board.sent), 1)
        embed = self.board.sent[0].sent_embed
        self.assertIn("3", embed.title)
        self.assertEqual(embed.description, "hello")
        self.assertIn("4242", embed.fields[1].value)  # jump link field
        entry = self.db.entries[("999", "4242")]
        self.assertEqual(entry["channel_id"], "555")
        self.assertEqual(entry["star_count"], 3)

    def test_further_stars_update_instead_of_second_post(self):
        self.sync(self.message, 3)
        outcome = self.sync(self.message, 5)
        self.assertEqual(outcome, "updated")
        self.assertEqual(len(self.board.sent), 1)
        self.board.sent[0].edit.assert_awaited_once()
        self.assertEqual(self.db.entries[("999", "4242")]["star_count"], 5)

    def test_same_count_recheck_is_noop_update(self):
        self.sync(self.message, 4)
        outcome = self.sync(self.message, 4)
        self.assertEqual(outcome, "updated")
        self.board.sent[0].edit.assert_not_awaited()
        self.assertEqual(len(self.board.sent), 1)

    def test_dropping_below_threshold_deletes_post_and_entry(self):
        self.sync(self.message, 3)
        outcome = self.sync(self.message, 2)
        self.assertEqual(outcome, "removed_below_threshold")
        self.board.sent[0].delete.assert_awaited_once()
        self.assertNotIn(("999", "4242"), self.db.entries)
        # Pinned: a later re-crossing posts exactly once again.
        self.assertEqual(self.sync(self.message, 3), "posted")
        self.assertEqual(len(self.board.sent), 2)

    def test_below_threshold_without_entry_does_nothing(self):
        self.assertEqual(self.sync(self.message, 1), "below_threshold")
        self.assertEqual(self.board.sent, [])

    def test_disabled_without_settings_or_channel(self):
        self.db.settings.clear()
        self.assertEqual(self.sync(self.message, 9), "disabled")
        self.db.settings["999"] = {"channel_id": None, "threshold": 3}
        self.assertEqual(self.sync(self.message, 9), "disabled")
        self.assertEqual(self.board.sent, [])

    def test_bot_author_and_starboard_channel_messages_ignored(self):
        bot_msg = FakeMessage(
            1, self.guild, self.source,
            author=SimpleNamespace(bot=True, display_name="bot", display_avatar=None),
        )
        self.assertEqual(self.sync(bot_msg, 9), "ignored_bot")
        inside = FakeMessage(2, self.guild, self.board)
        self.assertEqual(self.sync(inside, 9), "ignored_starboard_channel")
        self.assertEqual(self.board.sent, [])

    def test_invalid_stored_threshold_ignored(self):
        self.db.settings["999"] = {"channel_id": "555", "threshold": 99}
        self.assertEqual(self.sync(self.message, 99), "invalid_threshold")
        self.assertEqual(self.board.sent, [])

    def test_deleted_starboard_post_reposts_once(self):
        self.sync(self.message, 3)
        self.board.messages.clear()  # post deleted by hand
        outcome = self.sync(self.message, 4)
        self.assertEqual(outcome, "reposted")
        self.assertEqual(len(self.board.sent), 2)
        self.assertEqual(self.db.entries[("999", "4242")]["star_count"], 4)


class TestReactionListeners(StarboardBase):
    def payload(self, **kw):
        base = dict(guild_id=999, channel_id=111, message_id=4242, emoji="⭐")
        base.update(kw)
        return SimpleNamespace(**base)

    def test_add_listener_posts_at_threshold(self):
        self.message.reactions = [SimpleNamespace(emoji="⭐", count=3)]
        run(self.cog.on_raw_reaction_add(self.payload()))
        self.assertEqual(len(self.board.sent), 1)

    def test_remove_listener_removes_below_threshold(self):
        self.message.reactions = [SimpleNamespace(emoji="⭐", count=3)]
        run(self.cog.on_raw_reaction_add(self.payload()))
        self.message.reactions = [SimpleNamespace(emoji="⭐", count=2)]
        run(self.cog.on_raw_reaction_remove(self.payload()))
        self.board.sent[0].delete.assert_awaited_once()

    def test_dm_and_non_star_reactions_ignored(self):
        run(self.cog.on_raw_reaction_add(self.payload(guild_id=None)))
        run(self.cog.on_raw_reaction_add(self.payload(emoji="❤️")))
        run(self.cog.on_raw_reaction_add(self.payload(emoji="<:custom:123>")))
        self.assertEqual(self.board.sent, [])

    def test_star_detection_vs16_and_custom(self):
        self.assertTrue(_is_star("⭐️"))
        self.assertTrue(_is_star("⭐"))
        self.assertFalse(_is_star("<:star:123>"))
        self.assertFalse(_is_star("🌟"))


def fake_ctx(*, manage=True, guild=None, me_perms=True):
    ctx = SimpleNamespace()
    ctx.guild = guild if guild is not None else FakeGuild()
    # Reuse the base guild wiring where the caller passes one; default keeps
    # its own channel-free guild object.
    ctx.author = SimpleNamespace(
        id=31337,
        guild_permissions=SimpleNamespace(manage_guild=manage),
    )
    ctx.bot = SimpleNamespace(db=FakeDB())
    ctx.interaction = None
    ctx.send = AsyncMock()
    return ctx


class TestConfigCommands(StarboardBase):
    def _ctx(self, manage=True):
        ctx = fake_ctx(manage=manage, guild=self.guild)
        ctx.bot = self.bot
        return ctx

    def test_unauthorized_user_rejected(self):
        ctx = self._ctx(manage=False)
        channel = self.board
        run(self.cog.starboard_channel.callback(self.cog, ctx, channel))
        ctx.send.assert_awaited_once()
        # Starter settings on self.db (bot.db): unchanged by the rejection.
        self.assertEqual(self.db.settings["999"]["channel_id"], "555")

    def test_dm_context_rejected(self):
        ctx = self._ctx()
        ctx.guild = None
        run(self.cog.starboard_disable.callback(self.cog, ctx))
        ctx.send.assert_awaited_once()

    def test_channel_in_other_guild_rejected(self):
        ctx = self._ctx()
        other_guild = FakeGuild(888)
        foreign = FakeChannel(9999, other_guild)
        run(self.cog.starboard_channel.callback(self.cog, ctx, foreign))
        ctx.send.assert_awaited_once()
        self.assertEqual(self.db.settings["999"]["channel_id"], "555")

    def test_channel_without_bot_permissions_rejected(self):
        ctx = self._ctx()
        locked = FakeChannel(777, self.guild, "locked")
        locked.permissions_for = lambda member: SimpleNamespace(
            send_messages=False, embed_links=False
        )
        run(self.cog.starboard_channel.callback(self.cog, ctx, locked))
        ctx.send.assert_awaited_once()
        self.assertEqual(self.db.settings["999"]["channel_id"], "555")

    def test_channel_set_ok(self):
        ctx = self._ctx()
        run(self.cog.starboard_channel.callback(self.cog, ctx, self.board))
        self.assertEqual(self.db.settings["999"]["channel_id"], "555")
        self.assertEqual(self.db.settings["999"]["threshold"], 3)  # preserved

    def test_threshold_validation(self):
        ctx = self._ctx()
        run(self.cog.starboard_threshold.callback(self.cog, ctx, 0))
        self.assertEqual(self.db.settings["999"]["threshold"], 3)
        run(self.cog.starboard_threshold.callback(self.cog, ctx, 26))
        self.assertEqual(self.db.settings["999"]["threshold"], 3)
        run(self.cog.starboard_threshold.callback(self.cog, ctx, 5))
        self.assertEqual(self.db.settings["999"]["threshold"], 5)

    def test_disable_clears_channel_keeps_threshold_and_posts(self):
        self.sync(self.message, 3)
        ctx = self._ctx()
        run(self.cog.starboard_disable.callback(self.cog, ctx))
        self.assertIsNone(self.db.settings["999"]["channel_id"])
        self.assertEqual(self.db.settings["999"]["threshold"], 3)
        # Existing entry/post untouched by disabling (pinned).
        self.assertIn(("999", "4242"), self.db.entries)
        self.board.sent[0].delete.assert_not_awaited()


class TestStorageFallbacks(unittest.TestCase):
    def test_sql_fallback_reads_and_preserves_threshold(self):
        from Commands.starboard import _get_settings, _set_channel

        db = FakeSQLDB()
        settings = run(_get_settings(db, 999))
        self.assertEqual(settings, {"channel_id": "555", "threshold": 4})
        run(_set_channel(db, 999, 777))
        self.assertEqual(db.settings_row, {"channel_id": "777", "threshold": 4})

    def test_database_accessors_parse_rows_and_upsert_partials(self):
        from core.database import Database

        db = Database()
        db.fetchone = AsyncMock(return_value={"channel_id": 555, "threshold": 7})
        settings = run(db.get_starboard_settings(999))
        self.assertEqual(settings, {"channel_id": "555", "threshold": 7})
        db.execute = AsyncMock()
        run(db.set_starboard_settings(999, threshold=2))
        _query, *args = db.execute.await_args.args
        self.assertEqual(list(args), ["999", "555", 2])  # channel preserved

    def test_database_accessor_missing_row(self):
        from core.database import Database

        db = Database()
        db.fetchone = AsyncMock(return_value=None)
        self.assertIsNone(run(db.get_starboard_settings(999)))
        self.assertIsNone(run(db.get_starboard_entry(999, 1)))

    def test_ensure_starboard_tables_swallows_already_exists(self):
        from core.database import Database

        db = Database()
        calls = []

        async def flaky_execute(query, *args):
            calls.append(query)
            raise Exception("ORA-00955: name is already used by an existing object")

        db.execute = flaky_execute
        run(db._ensure_starboard_tables())  # must not raise
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
