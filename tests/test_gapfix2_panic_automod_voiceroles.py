"""GAPFIX-2 pins: panic-lock enforcement, AutoMod exemption transparency,
voiceroles argument-specific errors.

Root defects (persona-gap-p3-report.md):
- a panic-locked guild still executed `warn` (and the kick/ban/timeout
  bodies + confirm flows had no lock check at body level);
- AutoMod silently passed staff messages with no exemption notice, and
  the toggle usage embed contradicted itself (`ac|kapat` vs
  `enable|disable`) while the parser accepted neither Turkish form;
- every `voiceroles add` failure returned the same generic message
  naming neither the rejected argument nor the accepted forms.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

import Commands.automod as automod_mod
from Commands.administration.moderation import ModConfirmView, Moderation
from Commands.voiceroles import VoiceRoles
from core.anti_nuke import AntiNukeSettings

GUILD_ID = 777001
OWNER_ID = 4242
ACTOR_ID = 3131


def run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# (a) Panic-lock enforcement in the moderation command bodies
# ---------------------------------------------------------------------------

class PanicDB:
    """Anti-nuke accessor fake carrying one guild's lock state."""

    def __init__(self, locked=False):
        self.settings = {
            str(GUILD_ID): AntiNukeSettings(guild_id=str(GUILD_ID), locked=locked)
        }
        self.execute = AsyncMock()
        self.fetchall = AsyncMock(return_value=[{"warn_id": 7}])
        self.fetchone = AsyncMock(return_value=None)
        self.log_admin_event = AsyncMock()

    async def get_anti_nuke_settings(self, guild_id):
        return self.settings.get(str(guild_id))

    async def set_anti_nuke_lock_state(self, guild_id, locked, locked_by="",
                                       locked_at_epoch=0, strip_role_id="__UNSET__"):
        row = self.settings.setdefault(str(guild_id), AntiNukeSettings(guild_id=str(guild_id)))
        row.locked = bool(locked)

    # No get_user_locale coroutine accessor: locale resolution keeps the
    # legacy "tr" surface, matching the moderation test fakes.


def _member(mid, position=1):
    member = MagicMock()
    member.id = mid
    member.mention = f"<@{mid}>"
    member.top_role.position = position
    member.kick = AsyncMock()
    member.ban = AsyncMock()
    member.timeout = AsyncMock()
    return member


def _mod_ctx(db, author_id=ACTOR_ID):
    bot = SimpleNamespace(db=db, dispatch=MagicMock(), user=_member(111))
    author = _member(author_id, position=10)
    guild = MagicMock()
    guild.id = GUILD_ID
    guild.owner_id = OWNER_ID
    guild.name = "TestGuild"
    guild.me.top_role.position = 20
    ctx = MagicMock()
    ctx.bot = bot
    ctx.guild = guild
    ctx.author = author
    ctx.interaction = None
    ctx.defer = AsyncMock()
    ctx.send = AsyncMock()
    return ctx, bot


def _sent_text(ctx):
    _args, kwargs = ctx.send.call_args
    embed = kwargs.get("embed")
    if embed is not None:
        return f"{embed.title or ''}\n{embed.description or ''}"
    return str(ctx.send.call_args)


class PanicLockBodyTest(unittest.TestCase):
    def _cog(self, db):
        _ctx, bot = _mod_ctx(db)
        return Moderation(bot)

    def test_locked_warn_refused_and_no_db_row(self):
        db = PanicDB(locked=True)
        cog = self._cog(db)
        ctx, _bot = _mod_ctx(db)
        target = _member(999)
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            run(cog.warn.callback(cog, ctx, target, reason="spam"))
        text = _sent_text(ctx)
        self.assertIn("panik kilit", text)  # localized tr lock body
        db.execute.assert_not_awaited()  # no warn row inserted
        db.log_admin_event.assert_not_awaited()

    def test_locked_kick_ban_timeout_refused(self):
        db = PanicDB(locked=True)
        cog = self._cog(db)

        ctx, _ = _mod_ctx(db, author_id=OWNER_ID)
        target = _member(999)
        ctx._kumiho_confirmed = True
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            run(cog.kick.callback(cog, ctx, target, reason="x"))
        target.kick.assert_not_awaited()
        self.assertIn("panik kilit", _sent_text(ctx))

        ctx, _ = _mod_ctx(db, author_id=OWNER_ID)
        ctx._kumiho_confirmed = True
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            run(cog.ban.callback(cog, ctx, target, reason="x"))
        target.ban.assert_not_awaited()
        self.assertIn("panik kilit", _sent_text(ctx))

        ctx, _ = _mod_ctx(db, author_id=OWNER_ID)
        ctx._kumiho_confirmed = True
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            run(cog.timeout.callback(cog, ctx, target, 10, reason="x"))
        target.timeout.assert_not_awaited()
        self.assertIn("panik kilit", _sent_text(ctx))

    def test_warn_works_again_after_unlock(self):
        db = PanicDB(locked=True)
        cog = self._cog(db)
        ctx, _ = _mod_ctx(db)
        target = _member(999)
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            run(cog.warn.callback(cog, ctx, target, reason="spam"))
        db.execute.assert_not_awaited()
        # Owner unlocks, then the very same warn executes.
        run(db.set_anti_nuke_lock_state(GUILD_ID, False))
        ctx2, _ = _mod_ctx(db)
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            run(cog.warn.callback(cog, ctx2, target, reason="spam"))
        db.execute.assert_awaited()
        self.assertNotIn("panik kilit", _sent_text(ctx2))

    def test_non_owner_unlock_still_refused(self):
        # Existing pin shape: the owner-only check guards panic-unlock.
        from Commands.antinuke import _guild_owner_only
        from core.checks import CommandNotAllowed

        @_guild_owner_only()
        async def dummy(ctx):
            return True

        predicate = dummy.__commands_checks__[0]
        owner_ctx = SimpleNamespace(
            guild=SimpleNamespace(owner_id=OWNER_ID),
            author=SimpleNamespace(id=OWNER_ID),
        )
        mod_ctx = SimpleNamespace(
            guild=SimpleNamespace(owner_id=OWNER_ID),
            author=SimpleNamespace(id=ACTOR_ID),
        )
        self.assertTrue(run(predicate(owner_ctx)))
        with self.assertRaises(CommandNotAllowed):
            run(predicate(mod_ctx))

    def test_locked_confirm_refused_with_lock_text_and_no_execution(self):
        db = PanicDB(locked=True)
        cog = self._cog(db)
        member = _member(999)
        view = ModConfirmView(
            cog, owner_id=ACTOR_ID, action="kick",
            payload={"member": member, "reason": "x"},
            summary="kick summary", cmd_name="kick", loc="tr",
        )
        interaction = MagicMock()
        interaction.user.id = ACTOR_ID
        interaction.guild.id = GUILD_ID
        interaction.response.defer = AsyncMock()
        interaction.followup.send = AsyncMock()
        with patch.object(cog, "_panel_ctx", new=AsyncMock()) as panel_ctx:
            run(view.btn_confirm.callback(interaction))
        panel_ctx.assert_not_awaited()
        member.kick.assert_not_awaited()
        sent = str(interaction.followup.send.call_args)
        self.assertIn("panik kilit", sent)


# ---------------------------------------------------------------------------
# (b) AutoMod exemption transparency + toggle token consistency
# ---------------------------------------------------------------------------

STAFF_GUILD = 4242


def _automod_cog():
    bot = MagicMock()
    bot.user = None
    bot.db = MagicMock()
    return automod_mod.AutoMod(bot)


def _automod_message(content, staff=False):
    author = SimpleNamespace(
        id=777, bot=False, mention="<@777>", roles=[],
        guild_permissions=SimpleNamespace(manage_messages=staff),
        timeout=AsyncMock(),
    )
    channel = SimpleNamespace(id=9001, mention="<#9001>", send=AsyncMock())
    guild = SimpleNamespace(id=STAFF_GUILD, name="TestGuild")
    return SimpleNamespace(
        id=5001, content=content, author=author, guild=guild, channel=channel,
        mentions=[], role_mentions=[], mention_everyone=False,
        delete=AsyncMock(),
    )


class AutoModExemptLogTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig = automod_mod.DB_FILE
        automod_mod.DB_FILE = Path(self._tmp.name) / "automod.json"
        self.addCleanup(self._restore)
        self.cog = _automod_cog()
        self.log_channel = SimpleNamespace(id=9002, send=AsyncMock())

    def _restore(self):
        automod_mod.DB_FILE = self._orig
        self._tmp.cleanup()

    def _seed_caps(self):
        data = {
            "anticaps": {str(STAFF_GUILD): {"enabled": True, "threshold": 70}},
            "log_channels": {str(STAFF_GUILD): 9002},
        }
        automod_mod.DB_FILE.write_text(json.dumps(data), encoding="utf-8")

    def _run(self, msg):
        msg.guild.get_channel = MagicMock(return_value=self.log_channel)
        run(self.cog.on_message(msg))
        return msg

    def test_staff_would_trigger_caps_passes_but_logs_one_exempt_line(self):
        self._seed_caps()
        msg = self._run(_automod_message("HELLO WORLD THIS IS SHOUTING", staff=True))
        msg.delete.assert_not_awaited()  # still exempt: message passes
        embeds = [c.kwargs["embed"] for c in self.log_channel.send.call_args_list]
        self.assertEqual(len(embeds), 1)
        text = f"{embeds[0].title}\n{embeds[0].description}"
        # Default fake locale is tr: "muaf (personel)" = exempt (staff).
        self.assertIn("muaf", text.lower())
        self.assertIn("personel", text.lower())
        self.assertIn("<@777>", text)

    def test_exempt_log_is_rate_limited(self):
        self._seed_caps()
        self._run(_automod_message("HELLO WORLD THIS IS SHOUTING", staff=True))
        self._run(_automod_message("HELLO WORLD THIS IS SHOUTING AGAIN", staff=True))
        self.assertEqual(len(self.log_channel.send.call_args_list), 1)

    def test_staff_normal_message_logs_nothing(self):
        self._seed_caps()
        self._run(_automod_message("hello there, how are you?", staff=True))
        self.log_channel.send.assert_not_awaited()


class ToggleTokenTest(unittest.TestCase):
    def test_parser_accepts_enable_disable_ac_kapat_on_off(self):
        parse = automod_mod.parse_toggle_action
        for token in ("enable", "Enable", "disable", "DISABLE"):
            self.assertIsNotNone(parse(token), token)
        self.assertTrue(parse("enable"))
        self.assertFalse(parse("disable"))
        self.assertTrue(parse("ac"))
        self.assertTrue(parse("Aç"))
        self.assertFalse(parse("kapat"))
        self.assertTrue(parse("on"))
        self.assertFalse(parse("off"))
        self.assertTrue(parse("1"))
        self.assertFalse(parse("0"))
        self.assertIsNone(parse(""))
        self.assertIsNone(parse(None))
        self.assertIsNone(parse("maybe"))

    def test_usage_line_and_body_same_token_set_all_locales(self):
        for lang in ("tr", "en", "de", "fr"):
            with open(f"locales/{lang}.json", encoding="utf-8") as fh:
                block = json.load(fh)["automod"]
            line = block["toggle_usage_line"]
            body = block["toggle_usage_body"]
            for token in ("enable", "disable"):
                self.assertIn(token, line, (lang, token))
                self.assertIn(token, body, (lang, token))
            # The line must not promise a token the body does not name.
            self.assertNotIn("aç|kapat", line.replace(" ", ""), lang)


# ---------------------------------------------------------------------------
# (c) Voice-role argument-specific errors
# ---------------------------------------------------------------------------

class VoiceRolesErrorTextTest(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()
        self.cog = VoiceRoles(SimpleNamespace(db=self.db))
        self.ctx = MagicMock()
        self.ctx.guild = SimpleNamespace(id=999)
        self.ctx.author = SimpleNamespace(id=31337)
        self.ctx.bot = SimpleNamespace(db=self.db)
        self.ctx.interaction = None
        self.ctx.send = AsyncMock()

    def _sent(self):
        args, kwargs = self.ctx.send.call_args
        if kwargs.get("embed") is not None:
            embed = kwargs["embed"]
            return f"{embed.title or ''}\n{embed.description or ''}"
        return str(args[0]) if args else ""

    def test_channel_not_found_names_argument_and_accepted_forms(self):
        run(self.cog._voiceroles_add_error(
            self.ctx, commands.ChannelNotFound("<#9002>")))
        text = self._sent()
        self.assertIn("<#9002>", text)
        self.assertIn("kanal", text.lower())
        self.assertIn("<#", text)  # accepted mention form is shown
        self.assertNotEqual(text.strip(), "❌ Geçersiz bilgi")

    def test_role_not_found_names_argument_and_accepted_forms(self):
        run(self.cog._voiceroles_add_error(
            self.ctx, commands.RoleNotFound("<@&4004>")))
        text = self._sent()
        self.assertIn("<@&4004>", text)
        self.assertIn("rol", text.lower())
        self.assertIn("<@&", text)

    def test_non_voice_channel_object_rejected_with_reason(self):
        guild = SimpleNamespace(
            id=999,
            me=SimpleNamespace(top_role=SimpleNamespace(position=10)),
        )
        ctx = MagicMock()
        ctx.guild = guild
        ctx.author = SimpleNamespace(
            id=31337, guild_permissions=SimpleNamespace(manage_guild=True))
        ctx.bot = SimpleNamespace(db=self.db)
        ctx.interaction = None
        ctx.send = AsyncMock()
        text_channel = SimpleNamespace(
            id=2001, guild=guild, type=discord.ChannelType.text)
        role = SimpleNamespace(
            id=501, guild=guild, position=1, managed=False, is_default=False)
        db = MagicMock()  # non-coroutine locale getter -> legacy "tr"
        db.add_voice_role = AsyncMock(return_value=True)
        ctx.bot = SimpleNamespace(db=db)
        cog = VoiceRoles(ctx.bot)
        run(cog.voiceroles_add.callback(cog, ctx, text_channel, role))
        db.add_voice_role.assert_not_awaited()
        args, kwargs = ctx.send.call_args
        text = str(args[0]) if args else str(kwargs.get("embed"))
        self.assertIn("ses kanalı", text.lower())


if __name__ == "__main__":
    unittest.main()
