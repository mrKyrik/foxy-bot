"""Pin tests for automatic private-room ownership transfer on owner leave (N12).

Scenario: the room owner leaves a private voice room while other members
remain. Ownership must move to the longest-present remaining non-bot member
(DB row + timeline entry + in-room notice) so the room is never left
ownerless with a dead panel. Empty-room deletion and non-owner leaves must
behave exactly as before.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.private_voice as pv  # noqa: E402

OWNER = 111
GUEST1 = 222
GUEST2 = 333
BOT = 999
CHANNEL_ID = 555


class FakeDB:
    """Minimal fake DB: owner's row plus recorded execute/log calls."""

    def __init__(self, owner_id=OWNER):
        self.owner_id = owner_id
        self.executed = []

    async def fetchone(self, sql, *args):
        if "owner_id" in sql and "private_voice_rooms" in sql:
            return (str(self.owner_id),)
        return None

    async def execute(self, sql, *args):
        self.executed.append((sql, args))
        if sql.startswith("UPDATE private_voice_rooms SET owner_id"):
            self.owner_id = int(args[0])

    async def log_db_event(self, *args, **kwargs):
        pass

    def updates(self):
        return [(sql, args) for sql, args in self.executed
                if sql.startswith("UPDATE private_voice_rooms SET owner_id")]


class FakeOverwrite:
    def __init__(self):
        self.connect = True
        self.view_channel = True

    def is_empty(self):
        return self.connect is None and self.view_channel is None


def make_member(user_id, bot=False, guild=None):
    return SimpleNamespace(
        id=user_id, name=f"user{user_id}", display_name=f"user{user_id}",
        mention=f"<@{user_id}>", bot=bot, guild=guild,
        display_avatar=None,
    )


def make_channel(members, guild):
    return SimpleNamespace(
        id=CHANNEL_ID, name="room", members=members, guild=guild,
        delete=AsyncMock(), send=AsyncMock(), set_permissions=AsyncMock(),
        overwrites_for=lambda m: FakeOverwrite(),
    )


def make_cog(db):
    cog = pv.PrivateVoice.__new__(pv.PrivateVoice)
    cog.bot = SimpleNamespace(db=db)
    cog.creation_locks = set()
    cog.append_master_embed_timeline = AsyncMock()
    cog.log_participant_event = AsyncMock()
    return cog


class TestOwnerLeaveTransfer(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.guild = SimpleNamespace(id=777)

    async def _leave(self, remaining, leaving=None):
        db = FakeDB()
        cog = make_cog(db)
        owner = make_member(OWNER, guild=self.guild)
        channel = make_channel([owner, *remaining], self.guild)
        before = SimpleNamespace(channel=channel, self_video=False, self_stream=False)
        after = SimpleNamespace(channel=None, self_video=False, self_stream=False)
        await cog.on_voice_state_update(leaving or owner, before, after)
        return db, cog, channel

    async def test_owner_leave_transfers_to_longest_present_human(self):
        bot = make_member(BOT, bot=True, guild=self.guild)
        guest1 = make_member(GUEST1, guild=self.guild)
        guest2 = make_member(GUEST2, guild=self.guild)
        db, cog, channel = await self._leave([bot, guest1, guest2])

        # DB ownership moved to the first (longest-present) non-bot member,
        # guarded on the departed owner still being the recorded owner.
        self.assertEqual(db.owner_id, GUEST1)
        self.assertEqual(
            db.updates(),
            [("UPDATE private_voice_rooms SET owner_id=? WHERE channel_id=? AND owner_id=?",
              (str(GUEST1), str(CHANNEL_ID), str(OWNER)))],
        )
        # Room is not deleted, a timeline entry records the transfer, and the
        # room itself is told who the new owner is.
        channel.delete.assert_not_awaited()
        timeline_texts = [c.args[2] for c in cog.append_master_embed_timeline.await_args_list]
        self.assertTrue(any(f"<@{GUEST1}>" in text for text in timeline_texts))
        channel.send.assert_awaited_once()
        self.assertIn(f"<@{GUEST1}>", channel.send.await_args.args[0])
        # New owner is granted entry permissions even in a locked room.
        perm_calls = [c for c in channel.set_permissions.await_args_list
                      if c.args and c.args[0].id == GUEST1]
        self.assertTrue(perm_calls)

    async def test_new_owner_can_use_panel_and_old_owner_cannot(self):
        guest1 = make_member(GUEST1, guild=self.guild)
        db, cog, channel = await self._leave([guest1])
        view = pv.PrivateVoiceView(locale="en")

        def interaction_for(user_id):
            return SimpleNamespace(
                user=SimpleNamespace(id=user_id),
                channel=channel,
                client=SimpleNamespace(db=db),
                response=SimpleNamespace(send_message=AsyncMock(), is_done=lambda: True),
                guild=self.guild,
            )

        self.assertTrue(await view.interaction_check(interaction_for(GUEST1)))
        denied = interaction_for(OWNER)
        self.assertFalse(await view.interaction_check(denied))
        denied.response.send_message.assert_awaited_once()

    async def test_empty_room_still_deleted_without_transfer(self):
        db, cog, channel = await self._leave([])
        channel.delete.assert_awaited_once()
        self.assertEqual(db.updates(), [])
        self.assertTrue(any(sql.startswith("DELETE FROM private_voice_rooms")
                            for sql, _ in db.executed))

    async def test_non_owner_leave_does_not_transfer(self):
        guest1 = make_member(GUEST1, guild=self.guild)
        guest2 = make_member(GUEST2, guild=self.guild)
        db, cog, channel = await self._leave([guest1, guest2], leaving=guest2)
        self.assertEqual(db.owner_id, OWNER)
        self.assertEqual(db.updates(), [])
        channel.delete.assert_not_awaited()

    async def test_only_bot_remains_no_transfer_no_delete(self):
        bot = make_member(BOT, bot=True, guild=self.guild)
        db, cog, channel = await self._leave([bot])
        self.assertEqual(db.owner_id, OWNER)
        self.assertEqual(db.updates(), [])
        channel.delete.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
