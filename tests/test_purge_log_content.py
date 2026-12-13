"""FIX-R6-P5 (N7b): purge log samples + channel-target rendering.

Acceptance under test:
- After a purge, the stored PURGE mod-log reason carries the channel
  label plus at least one deleted author/content sample (capped).
- The mod-log history render shows the channel as ``#name``/``<#id>``,
  never as the user-mention ``<@channel_id>``; member targets keep ``<@id>``.
- The bulk-delete event log mirrors the same capped samples.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.administration.moderation as mod  # noqa: E402
from Events.messages import _bulk_delete_samples  # noqa: E402


def make_message(mid, author_name, content, attachments=None):
    return SimpleNamespace(
        id=mid,
        author=SimpleNamespace(display_name=author_name, name=author_name),
        content=content,
        attachments=attachments or [],
    )


class TestPurgeDeletedSamples(unittest.TestCase):
    def test_author_and_content_samples_capped_at_five(self):
        messages = [make_message(i, f"user{i}", f"message {i}") for i in range(1, 9)]
        samples = mod.purge_deleted_samples(messages)
        self.assertEqual(len(samples), mod.PURGE_LOG_SAMPLE_LIMIT)
        self.assertEqual(samples[0], "user1: message 1")
        self.assertEqual(samples[-1], "user5: message 5")

    def test_long_content_is_truncated(self):
        samples = mod.purge_deleted_samples([make_message(1, "alice", "x" * 500)])
        self.assertEqual(len(samples), 1)
        self.assertTrue(samples[0].startswith("alice: "))
        self.assertTrue(samples[0].endswith("..."))
        self.assertLessEqual(len(samples[0]), len("alice: ") + mod.PURGE_LOG_CONTENT_CAP)

    def test_invoking_message_and_contentless_messages_skipped(self):
        messages = [
            make_message(99, "moderator", "f.purge 5"),
            make_message(2, "bob", ""),
            make_message(3, "carol", "real content"),
        ]
        samples = mod.purge_deleted_samples(messages, exclude_ids={99})
        self.assertEqual(samples, ["carol: real content"])

    def test_attachment_only_message_uses_filename(self):
        attachment = SimpleNamespace(filename="photo.png")
        samples = mod.purge_deleted_samples(
            [make_message(1, "dave", "", attachments=[attachment])])
        self.assertEqual(samples, ["dave: [photo.png]"])

    def test_reason_carries_channel_label_and_samples(self):
        messages = [make_message(1, "alice", "hello world")]
        reason = mod.format_purge_log_reason(
            "1 mesaj silindi", messages, loc="en", channel_label="#genel")
        self.assertTrue(reason.startswith("1 mesaj silindi"))
        self.assertIn("#genel", reason)
        self.assertIn("Deleted message samples:", reason)
        self.assertIn("alice: hello world", reason)

    def test_reason_without_samples_is_base_only(self):
        reason = mod.format_purge_log_reason("0 mesaj silindi", [], loc="tr")
        self.assertEqual(reason, "0 mesaj silindi")


class TestFormatModlogTarget(unittest.TestCase):
    def setUp(self):
        self.guild = SimpleNamespace(
            get_channel=lambda cid: SimpleNamespace(name="genel")
            if cid == 2001 else None)

    def test_purge_channel_renders_as_hash_name(self):
        rendered = mod.format_modlog_target(self.guild, "PURGE", 2001)
        self.assertEqual(rendered, "#genel")
        self.assertNotIn("<@2001>", rendered)

    def test_unresolvable_channel_renders_as_channel_mention(self):
        rendered = mod.format_modlog_target(self.guild, "PURGE", 9999)
        self.assertEqual(rendered, "<#9999>")

    def test_other_channel_actions_use_channel_rendering(self):
        for action in ("SLOWMODE", "CREATE_CHANNEL", "DELETE_CHANNEL", "NUKE"):
            self.assertEqual(
                mod.format_modlog_target(self.guild, action, 2001), "#genel", action)

    def test_member_target_keeps_user_mention(self):
        self.assertEqual(
            mod.format_modlog_target(self.guild, "KICK", 222), "<@222>")


class TestPurgeLeafLogReason(unittest.IsolatedAsyncioTestCase):
    async def test_purge_logs_channel_and_deleted_samples(self):
        bot = MagicMock()
        bot.db.log_admin_event = AsyncMock()
        cog = mod.Moderation(bot)
        cog.bot = bot

        deleted = [
            make_message(99, "moderator", "f.purge 2"),
            make_message(2, "alice", "hello world"),
            make_message(3, "bob", "buy my coins"),
        ]
        guild = SimpleNamespace(
            id=555,
            get_channel=lambda cid: SimpleNamespace(name="genel"),
        )
        channel = SimpleNamespace(id=2001, purge=AsyncMock(return_value=deleted))
        sent_message = MagicMock()
        sent_message.delete = AsyncMock()

        ctx = MagicMock()
        ctx.bot = bot
        ctx.guild = guild
        ctx.channel = channel
        ctx.author = SimpleNamespace(id=111)
        ctx.message = deleted[0]
        ctx._kumiho_confirmed = True
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock(return_value=sent_message)

        await cog.purge.callback(cog, ctx, 2)

        bot.db.log_admin_event.assert_awaited_once()
        _, kwargs = bot.db.log_admin_event.call_args
        self.assertEqual(kwargs["action_type"], "PURGE")
        self.assertEqual(kwargs["target_id"], 2001)
        reason = kwargs["reason"]
        self.assertIn("#genel", reason)
        self.assertIn("alice: hello world", reason)
        self.assertIn("bob: buy my coins", reason)
        self.assertNotIn("f.purge 2", reason)
        self.assertNotIn("<@2001>", reason)


class TestModlogsEmbedRendering(unittest.IsolatedAsyncioTestCase):
    async def test_purge_row_shows_channel_name_and_sample_not_user_mention(self):
        db = MagicMock()
        db.fetch_admin_events = AsyncMock(return_value=[{
            "admin_id": "999", "action_type": "PURGE", "target_id": "2001",
            "reason": "2 mesaj silindi\n#genel\n- alice: hello world",
            "timestamp": "2026-12-13 10:00:00",
        }])
        bot = MagicMock()
        bot.db = db
        cog = mod.Moderation(bot)
        cog.bot = bot

        guild = MagicMock()
        guild.id = 555
        guild.get_member.return_value = None
        guild.get_channel.return_value = SimpleNamespace(name="genel")

        embed = await cog._modlogs_embed(guild, None, "tr", limit=10, donem="hepsi")
        self.assertIn("#genel", embed.description)
        self.assertIn("alice: hello world", embed.description)
        self.assertNotIn("<@2001>", embed.description)
        guild.get_channel.assert_called_with(2001)


class TestBulkDeleteSamples(unittest.TestCase):
    def test_samples_mirror_purge_caps(self):
        messages = [make_message(i, f"user{i}", f"message {i}") for i in range(1, 9)]
        samples = _bulk_delete_samples(messages)
        self.assertEqual(len(samples), 5)
        self.assertEqual(samples[0], "user1: message 1")

    def test_long_content_truncated_and_empty_skipped(self):
        messages = [
            make_message(1, "alice", ""),
            make_message(2, "bob", "y" * 500),
        ]
        samples = _bulk_delete_samples(messages)
        self.assertEqual(len(samples), 1)
        self.assertTrue(samples[0].startswith("bob: "))
        self.assertTrue(samples[0].endswith("..."))


if __name__ == "__main__":
    unittest.main()
