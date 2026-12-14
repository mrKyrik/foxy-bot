"""Pin tests for the poll command (Commands/polls.py).

Covers the pure parser/vote/result helpers without Discord objects and
the cog/handler flows with fakes: create -> vote -> double vote rejected
-> timed finalize announces results -> early end/cancel by creator or
moderator (and rejection for everyone else).
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import Commands.polls as polls  # noqa: E402
from core.i18n import t  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def make_record(**overrides):
    record = {
        "guild_id": 111,
        "channel_id": 222,
        "message_id": 999,
        "author_id": 333,
        "question": "Which day?",
        "options": ["Friday", "Saturday"],
        "votes": {},
        "created_at": 1000.0,
        "end_time": 2000.0,
        "duration_secs": 1000,
        "locale": "en",
        "status": "active",
    }
    record.update(overrides)
    return record


class PollStoreCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db_file = os.path.join(self.tmp.name, "polls.json")
        self._orig = polls.DB_FILE
        polls.DB_FILE = self.db_file
        self.addCleanup(setattr, polls, "DB_FILE", self._orig)

    def seed(self, active=(), history=()):
        data = {"active": list(active), "history": list(history)}
        with open(self.db_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return data

    def stored(self):
        with open(self.db_file, encoding="utf-8") as fh:
            return json.load(fh)


class TestParsePollText(unittest.TestCase):
    def test_basic_question_and_options(self):
        spec = polls.parse_poll_text("Which day? | Friday | Saturday")
        self.assertEqual(spec.question, "Which day?")
        self.assertEqual(spec.options, ("Friday", "Saturday"))
        self.assertEqual(spec.duration_secs, polls.DEFAULT_DURATION_SECS)

    def test_multiword_question_and_options(self):
        spec = polls.parse_poll_text("Best movie night snack? | Popcorn with butter | Nachos | Cookies")
        self.assertEqual(spec.question, "Best movie night snack?")
        self.assertEqual(spec.options, ("Popcorn with butter", "Nachos", "Cookies"))

    def test_leading_duration_token_consumed(self):
        spec = polls.parse_poll_text("1h Which day? | Friday | Saturday")
        self.assertEqual(spec.duration_secs, 3600)
        self.assertEqual(spec.question, "Which day?")

    def test_compound_duration_token(self):
        spec = polls.parse_poll_text("1h30m Q? | A | B")
        self.assertEqual(spec.duration_secs, 5400)

    def test_duration_like_question_without_pipe_is_not_consumed(self):
        with self.assertRaises(polls.PollSpecError) as caught:
            polls.parse_poll_text("2d plans")
        self.assertEqual(caught.exception.reason, "too_few_options")

    def test_duration_out_of_range_rejected(self):
        for text in ("10s Q? | A | B", "30d Q? | A | B"):
            with self.assertRaises(polls.PollSpecError) as caught:
                polls.parse_poll_text(text)
            self.assertEqual(caught.exception.reason, "duration_range", text)

    def test_empty_rejected(self):
        for text in (None, "", "   "):
            with self.assertRaises(polls.PollSpecError) as caught:
                polls.parse_poll_text(text)
            self.assertEqual(caught.exception.reason, "empty")

    def test_too_few_options_rejected(self):
        for text in ("Just a question", "Q? | Only one"):
            with self.assertRaises(polls.PollSpecError) as caught:
                polls.parse_poll_text(text)
            self.assertEqual(caught.exception.reason, "too_few_options", text)

    def test_too_many_options_rejected(self):
        text = "Q? | " + " | ".join(f"Option {i}" for i in range(6))
        with self.assertRaises(polls.PollSpecError) as caught:
            polls.parse_poll_text(text)
        self.assertEqual(caught.exception.reason, "too_many_options")

    def test_max_options_accepted(self):
        text = "Q? | " + " | ".join(f"Option {i}" for i in range(5))
        spec = polls.parse_poll_text(text)
        self.assertEqual(len(spec.options), 5)

    def test_empty_segment_rejected(self):
        with self.assertRaises(polls.PollSpecError) as caught:
            polls.parse_poll_text("Q? | Friday |  | Sunday")
        self.assertEqual(caught.exception.reason, "empty_segment")

    def test_duplicate_options_rejected_case_insensitive(self):
        with self.assertRaises(polls.PollSpecError) as caught:
            polls.parse_poll_text("Q? | Friday | friday")
        self.assertEqual(caught.exception.reason, "duplicate_option")

    def test_too_long_rejected(self):
        with self.assertRaises(polls.PollSpecError) as caught:
            polls.parse_poll_text("x" * 257 + " | A | B")
        self.assertEqual(caught.exception.reason, "too_long")
        with self.assertRaises(polls.PollSpecError) as caught:
            polls.parse_poll_text("Q? | " + "y" * 81 + " | B")
        self.assertEqual(caught.exception.reason, "too_long")


class TestVoteHelpers(unittest.TestCase):
    def test_cast_vote_counted(self):
        record = make_record()
        self.assertEqual(polls.cast_vote(record, 42, 1, now=1500.0), "counted")
        self.assertEqual(record["votes"], {"42": 1})

    def test_double_vote_rejected_and_choice_kept(self):
        record = make_record()
        self.assertEqual(polls.cast_vote(record, 42, 0, now=1500.0), "counted")
        self.assertEqual(polls.cast_vote(record, 42, 1, now=1500.0), "already_voted")
        self.assertEqual(record["votes"], {"42": 0})

    def test_vote_on_closed_poll_rejected(self):
        record = make_record(status="ended")
        self.assertEqual(polls.cast_vote(record, 42, 0, now=1500.0), "closed")
        self.assertEqual(record["votes"], {})
        expired = make_record(end_time=1200.0)
        self.assertEqual(polls.cast_vote(expired, 42, 0, now=1500.0), "closed")

    def test_vote_invalid_option_rejected(self):
        record = make_record()
        self.assertEqual(polls.cast_vote(record, 42, 5, now=1500.0), "invalid_option")
        self.assertEqual(polls.cast_vote(record, 42, -1, now=1500.0), "invalid_option")

    def test_compute_results_percentages(self):
        votes = {"1": 0, "2": 0, "3": 1}
        results = polls.compute_results(["Friday", "Saturday"], votes)
        self.assertEqual([r["count"] for r in results], [2, 1])
        self.assertEqual([r["pct"] for r in results], [67, 33])

    def test_compute_results_no_votes(self):
        results = polls.compute_results(["Friday", "Saturday"], {})
        self.assertEqual([r["pct"] for r in results], [0, 0])
        self.assertEqual(polls.winners_of(["Friday", "Saturday"], {}), [])

    def test_winners_and_tie(self):
        self.assertEqual(polls.winners_of(["A", "B"], {"1": 0, "2": 0, "3": 1}), ["A"])
        self.assertEqual(
            polls.winners_of(["A", "B"], {"1": 0, "2": 1}), ["A", "B"]
        )

    def test_format_bar(self):
        self.assertEqual(polls.format_bar(0), "░" * 10)
        self.assertEqual(polls.format_bar(50), "█████░░░░░")
        self.assertEqual(polls.format_bar(100), "█" * 10)

    def test_result_lines_render_in_all_locales(self):
        for loc in ("tr", "en", "de", "fr"):
            text = polls.format_result_lines(
                ["Friday", "Saturday"], {"1": 0}, loc
            )
            self.assertIn("Friday", text)
            self.assertNotIn("{", text)
            self.assertNotIn("}", text)

    def test_can_manage_poll(self):
        self.assertTrue(polls.can_manage_poll(1, 1, False))
        self.assertFalse(polls.can_manage_poll(2, 1, False))
        self.assertTrue(polls.can_manage_poll(2, 1, True))

    def test_parse_error_body_key_mapping(self):
        self.assertEqual(polls.parse_error_body_key("empty"), "poll.error_empty_body")
        self.assertEqual(
            polls.parse_error_body_key("duplicate_option"), "poll.error_duplicate_body"
        )
        self.assertEqual(polls.parse_error_body_key("too_long"), "poll.error_too_long_body")
        self.assertEqual(
            polls.parse_error_body_key("duration_range"), "poll.error_duration_body"
        )
        self.assertEqual(
            polls.parse_error_body_key("too_many_options"), "poll.error_format_body"
        )

    def test_all_poll_keys_render_all_locales(self):
        keys = [
            "poll.footer", "poll.embed_title", "poll.ended_title",
            "poll.cancelled_title", "poll.invalid_title", "poll.error_title",
            "poll.btn_cancel", "poll.closed_body", "poll.guild_only_body",
        ]
        for loc in ("tr", "en", "de", "fr"):
            for key in keys:
                self.assertNotEqual(t(key, loc), key, (key, loc))


class TestPollView(unittest.TestCase):
    def test_view_custom_ids_and_persistence(self):
        view = polls.PollView(SimpleNamespace(), options=["Yes", "No"], locale="en")
        self.assertIsNone(view.timeout)
        custom_ids = [child.custom_id for child in view.children]
        self.assertEqual(custom_ids, ["poll:vote:0", "poll:vote:1", "poll:cancel"])

    def test_template_view_has_all_option_buttons(self):
        view = polls.PollView(SimpleNamespace(), locale="en")
        custom_ids = [child.custom_id for child in view.children]
        self.assertEqual(
            custom_ids,
            [f"poll:vote:{i}" for i in range(5)] + ["poll:cancel"],
        )


def fake_bot():
    return SimpleNamespace()


def fake_ctx(*, guild=True, channel_message_id=999):
    bot = fake_bot()
    channel = SimpleNamespace(
        id=222,
        mention="<#222>",
        send=AsyncMock(return_value=SimpleNamespace(id=channel_message_id)),
    )
    ctx = SimpleNamespace(
        bot=bot,
        guild=SimpleNamespace(id=111) if guild else None,
        channel=channel if guild else None,
        author=SimpleNamespace(id=333),
        prefix="f.",
        interaction=SimpleNamespace(),
        message=SimpleNamespace(delete=AsyncMock()),
        defer=AsyncMock(),
        send=AsyncMock(),
    )
    return ctx


def poll_callback():
    return polls.Polls.poll_group.callback


class TestCreateFlow(PollStoreCase):
    def test_create_posts_poll_and_persists_record(self):
        cog = object.__new__(polls.Polls)
        ctx = fake_ctx()
        run(poll_callback()(cog, ctx, text="1h Which day? | Friday | Saturday"))

        ctx.channel.send.assert_awaited_once()
        send_kwargs = ctx.channel.send.await_args.kwargs
        embed = send_kwargs["embed"]
        self.assertIn("Which day?", embed.description)
        self.assertIn("Friday", embed.description)
        view = send_kwargs["view"]
        self.assertEqual(
            [c.custom_id for c in view.children],
            ["poll:vote:0", "poll:vote:1", "poll:cancel"],
        )

        data = self.stored()
        self.assertEqual(len(data["active"]), 1)
        record = data["active"][0]
        self.assertEqual(record["message_id"], 999)
        self.assertEqual(record["guild_id"], 111)
        self.assertEqual(record["author_id"], 333)
        self.assertEqual(record["options"], ["Friday", "Saturday"])
        self.assertEqual(record["duration_secs"], 3600)
        self.assertAlmostEqual(record["end_time"] - record["created_at"], 3600, places=6)

        # Ephemeral confirmation sent to the invoker.
        ctx.send.assert_awaited_once()
        confirmation = ctx.send.await_args.kwargs["embed"]
        self.assertIn("999", confirmation.description)

    def test_create_invalid_text_posts_no_poll(self):
        cog = object.__new__(polls.Polls)
        ctx = fake_ctx()
        run(poll_callback()(cog, ctx, text="Just a question"))
        ctx.channel.send.assert_not_awaited()
        embed = ctx.send.await_args.kwargs["embed"]
        self.assertIn("poll", embed.description.lower())

    def test_create_without_text_shows_usage(self):
        cog = object.__new__(polls.Polls)
        ctx = fake_ctx()
        run(poll_callback()(cog, ctx, text=None))
        ctx.channel.send.assert_not_awaited()
        ctx.send.assert_awaited_once()

    def test_create_in_dm_rejected(self):
        cog = object.__new__(polls.Polls)
        ctx = fake_ctx(guild=False)
        run(poll_callback()(cog, ctx, text="Q? | A | B"))
        self.assertEqual(ctx.channel, None)
        ctx.send.assert_awaited_once()


def fake_interaction(*, user_id=42, author_bot=False, message_id=999, guild_id=111):
    message = SimpleNamespace(id=message_id, edit=AsyncMock())
    interaction = SimpleNamespace(
        user=SimpleNamespace(id=user_id, bot=author_bot),
        guild=SimpleNamespace(id=guild_id),
        message=message,
        response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
    )
    return interaction


class TestVoteFlow(PollStoreCase):
    def test_vote_counted_and_embed_rerendered(self):
        self.seed(active=[make_record(end_time=9_999_999_999.0)])
        interaction = fake_interaction()
        run(polls._handle_vote(fake_bot(), interaction, 0))

        data = self.stored()
        self.assertEqual(data["active"][0]["votes"], {"42": 0})
        interaction.message.edit.assert_awaited_once()
        embed = interaction.message.edit.await_args.kwargs["embed"]
        self.assertIn("Friday", embed.description)
        self.assertIn("(1)", embed.description)
        interaction.followup.send.assert_awaited_once()

    def test_second_vote_rejected_ephemerally(self):
        self.seed(active=[make_record(end_time=9_999_999_999.0, votes={"42": 0})])
        interaction = fake_interaction()
        run(polls._handle_vote(fake_bot(), interaction, 1))

        interaction.response.send_message.assert_awaited_once()
        self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])
        data = self.stored()
        self.assertEqual(data["active"][0]["votes"], {"42": 0})
        interaction.message.edit.assert_not_awaited()

    def test_vote_after_end_time_rejected(self):
        self.seed(active=[make_record(end_time=10.0)])
        interaction = fake_interaction()
        run(polls._handle_vote(fake_bot(), interaction, 0))
        interaction.response.send_message.assert_awaited_once()
        self.assertEqual(self.stored()["active"][0]["votes"], {})

    def test_bot_vote_rejected(self):
        self.seed(active=[make_record(end_time=9_999_999_999.0)])
        interaction = fake_interaction(author_bot=True)
        run(polls._handle_vote(fake_bot(), interaction, 0))
        interaction.response.send_message.assert_awaited_once()
        self.assertEqual(self.stored()["active"][0]["votes"], {})

    def test_vote_on_unknown_poll_rejected(self):
        self.seed()
        interaction = fake_interaction(message_id=12345)
        run(polls._handle_vote(fake_bot(), interaction, 0))
        interaction.response.send_message.assert_awaited_once()


def fake_guild_for_finalize(channel):
    message = SimpleNamespace(id=999, edit=AsyncMock())
    channel.fetch_message = AsyncMock(return_value=message)
    guild = SimpleNamespace(
        id=111,
        get_channel=lambda channel_id: channel if channel_id == 222 else None,
    )
    bot = SimpleNamespace(get_guild=lambda guild_id: guild if guild_id == 111 else None)
    return bot, message


class TestFinalizeFlow(PollStoreCase):
    def test_finalize_announces_winner_and_moves_to_history(self):
        record = make_record(votes={"1": 0, "2": 0, "3": 1})
        self.seed(active=[record])
        channel = SimpleNamespace(id=222, send=AsyncMock())
        bot, message = fake_guild_for_finalize(channel)

        data = polls._load()
        outcome = run(polls._finalize_poll(bot, data, data["active"][0], cancelled=False))
        self.assertEqual(outcome, "announced")
        self.assertEqual(data["history"][0]["status"], "ended")

        message.edit.assert_awaited_once()
        embed = message.edit.await_args.kwargs["embed"]
        self.assertIn("Which day?", embed.description)
        self.assertIn("Friday", embed.description)
        view = message.edit.await_args.kwargs["view"]
        self.assertTrue(all(child.disabled for child in view.children))

        channel.send.assert_awaited_once()
        announcement = channel.send.await_args.args[0]
        self.assertIn("Which day?", announcement)
        self.assertIn("Friday", announcement)

    def test_finalize_cancelled_announces_cancellation(self):
        record = make_record(votes={"1": 1})
        self.seed(active=[record])
        channel = SimpleNamespace(id=222, send=AsyncMock())
        bot, message = fake_guild_for_finalize(channel)

        data = polls._load()
        outcome = run(polls._finalize_poll(bot, data, data["active"][0], cancelled=True))
        self.assertEqual(outcome, "announced")
        self.assertEqual(data["history"][0]["status"], "cancelled")
        announcement = channel.send.await_args.args[0]
        self.assertIn("Which day?", announcement)
        self.assertIn("Saturday", announcement)

    def test_finalize_missing_guild_still_moves_to_history(self):
        record = make_record()
        self.seed(active=[record])
        bot = SimpleNamespace(get_guild=lambda guild_id: None)
        data = polls._load()
        outcome = run(polls._finalize_poll(bot, data, data["active"][0], cancelled=False))
        self.assertEqual(outcome, "missing")
        self.assertEqual(data["history"][0]["status"], "ended")

    def test_cancel_button_by_creator_finalizes(self):
        record = make_record(votes={"1": 0})
        self.seed(active=[record])
        channel = SimpleNamespace(id=222, send=AsyncMock())
        bot, message = fake_guild_for_finalize(channel)
        interaction = fake_interaction(user_id=333)
        interaction.bot = bot
        run(polls._handle_cancel(bot, interaction))

        stored = self.stored()
        self.assertEqual(stored["active"], [])
        self.assertEqual(stored["history"][0]["status"], "cancelled")
        channel.send.assert_awaited_once()

    def test_cancel_button_by_stranger_rejected(self):
        record = make_record()
        self.seed(active=[record])
        interaction = fake_interaction(user_id=777)
        # A plain member: no guild_permissions moderator flags.
        interaction.user.guild_permissions = SimpleNamespace(
            administrator=False, manage_messages=False
        )
        run(polls._handle_cancel(fake_bot(), interaction))

        interaction.response.send_message.assert_awaited_once()
        stored = self.stored()
        self.assertEqual(len(stored["active"]), 1)
        self.assertEqual(stored["active"][0]["status"], "active")

    def test_expired_poll_finalized_by_loop_body(self):
        record = make_record(end_time=10.0, votes={"1": 1})
        self.seed(active=[record])
        channel = SimpleNamespace(id=222, send=AsyncMock())
        bot, message = fake_guild_for_finalize(channel)
        bot.wait_until_ready = AsyncMock()

        cog = object.__new__(polls.Polls)
        cog.bot = bot
        run(polls.Polls.check_polls.coro(cog))

        stored = self.stored()
        self.assertEqual(stored["active"], [])
        self.assertEqual(stored["history"][0]["status"], "ended")
        channel.send.assert_awaited_once()


class TestEndCommand(PollStoreCase):
    def test_end_by_creator_announces_results(self):
        record = make_record(votes={"1": 0})
        self.seed(active=[record])
        channel = SimpleNamespace(id=222, mention="<#222>", send=AsyncMock())
        bot, message = fake_guild_for_finalize(channel)
        bot.db = getattr(bot, "db", None)

        cog = object.__new__(polls.Polls)
        ctx = fake_ctx()
        ctx.bot = bot
        ctx.author = SimpleNamespace(
            id=333,
            guild_permissions=SimpleNamespace(administrator=False, manage_messages=False),
        )
        ctx.guild.get_channel = lambda channel_id: channel
        run(polls.Polls.poll_end.callback(cog, ctx, message_id=999))

        stored = self.stored()
        self.assertEqual(stored["active"], [])
        self.assertEqual(stored["history"][0]["status"], "ended")
        channel.send.assert_awaited_once()

    def test_end_unknown_poll_rejected(self):
        self.seed()
        cog = object.__new__(polls.Polls)
        ctx = fake_ctx()
        ctx.author = SimpleNamespace(
            id=333,
            guild_permissions=SimpleNamespace(administrator=True, manage_messages=True),
        )
        run(polls.Polls.poll_end.callback(cog, ctx, message_id=424242))
        ctx.send.assert_awaited_once()
        embed = ctx.send.await_args.kwargs["embed"]
        self.assertIn("424242", embed.description)


class TestRegistration(unittest.TestCase):
    def test_poll_group_and_subcommands_registered(self):
        group = polls.Polls.poll_group
        self.assertEqual(group.name, "poll")
        self.assertIn("anket", group.aliases)
        sub_names = {cmd.name for cmd in group.commands}
        self.assertEqual(sub_names, {"end", "list"})


if __name__ == "__main__":
    unittest.main()
