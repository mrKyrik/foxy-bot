"""UX-B: tests for the centralised error formatter in core/command_errors.

Guarantee: raw exception text (sentinel) never appears in the embed/view
text shown to the user; every kind produces Turkish text + an example usage
+ a Help button. No real Discord/DB.
"""
import json
import typing
import unittest
from types import SimpleNamespace

import discord
from discord import app_commands
from discord.ext import commands
from discord.ext.commands.converter import MemberConverter, RoleConverter, UserConverter

from core.checks import CommandDisabled, CommandNotAllowed
from core.command_errors import (
    HelpButtonView,
    build_error_message,
    classify_error,
    format_retry_after,
    unwrap_error,
)

SECRET = "HAM-HATA-SENTINEL-xyz"


async def _kick_cb(ctx, member: discord.Member, reason: str = ""):
    raise NotImplementedError


def _ctx(command=None):
    if command is None:
        command = commands.Command(_kick_cb, name="kick")
    return SimpleNamespace(prefix="f.", command=command)


class _FakeCooldown(commands.CommandOnCooldown):
    retry_after = 42.5


class _FakeAppCooldown(app_commands.CommandOnCooldown):
    retry_after = 125.0


def _fake_cd():
    err = _FakeCooldown.__new__(_FakeCooldown)  # __init__ must not overwrite retry_after
    err.retry_after = 42.5
    return err


def _db_error():
    cls = type("DatabaseError", (Exception,), {"__module__": "oracledb"})
    return cls(SECRET)


class TestNoRawLeak(unittest.TestCase):
    def _cases(self):
        kick = commands.Command(_kick_cb, name="kick")
        param = list(kick.params.values())[0]
        return [
            ("not_found", commands.CommandNotFound(SECRET)),
            ("disabled", CommandDisabled(SECRET)),
            ("not_allowed", CommandNotAllowed(SECRET)),
            ("not_owner", commands.NotOwner(SECRET)),
            ("cooldown", _fake_cd()),
            ("cooldown", _FakeAppCooldown.__new__(_FakeAppCooldown)),
            ("missing_permissions", commands.MissingPermissions(["kick_members"])),
            ("bot_missing_permissions", commands.BotMissingPermissions(["manage_messages"])),
            ("member_not_found", commands.MemberNotFound(SECRET)),
            ("missing_argument", commands.MissingRequiredArgument(param)),
            ("bad_argument", commands.BadArgument(SECRET)),
            ("check_failure", commands.CheckFailure(SECRET)),
            ("forbidden", discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), SECRET)),
            ("db_error", _db_error()),
            ("unexpected", RuntimeError(SECRET)),
            ("unexpected", commands.CommandInvokeError(RuntimeError(SECRET))),
            ("unexpected", app_commands.CommandInvokeError(SimpleNamespace(name="kick"), RuntimeError(SECRET))),
        ]

    def test_no_raw_text_in_user_message(self):
        ctx = _ctx()
        for i, (kind, err) in enumerate(self._cases()):
            with self.subTest(case=i, kind=kind, err=type(err).__name__):
                embed, view, got_kind = build_error_message(ctx, err)
                self.assertEqual(got_kind, kind)
                user_text = f"{embed.title}\n{embed.description}\n{view.help_text}"
                self.assertNotIn(SECRET, user_text)
                self.assertNotIn("Traceback", user_text)
                self.assertTrue(embed.title)
                self.assertTrue(embed.description)

    def test_missing_permissions_names_are_kept_not_secret_args(self):
        # E13: a readable localized label is shown instead of the raw flag name;
        # the default locale is tr, so `kick_members` maps to its localized label.
        embed, _view, kind = build_error_message(
            _ctx(), commands.MissingPermissions(["kick_members"])
        )
        self.assertEqual(kind, "missing_permissions")
        self.assertIn("Üyeleri At", embed.description)
        self.assertNotIn("kick_members", embed.description)

    def test_missing_permissions_readable_label_and_hint_en(self):
        # E13: EN label + the "ask an administrator" hint.
        _kind, _title, body = classify_error(
            _ctx(), commands.MissingPermissions(["kick_members"]), locale="en"
        )
        self.assertIn("Kick Members", body)
        self.assertNotIn("kick_members", body)
        self.assertIn("administrator", body)

    def test_bot_missing_permissions_readable_label(self):
        _kind, _title, body = classify_error(
            _ctx(), commands.BotMissingPermissions(["manage_messages"]), locale="en"
        )
        self.assertIn("Manage Messages", body)
        self.assertNotIn("manage_messages", body)


class TestKindsAndUsage(unittest.TestCase):
    def test_cooldown_formatting(self):
        self.assertEqual(format_retry_after(42.5), "42 saniye")
        self.assertEqual(format_retry_after(5), "5 saniye")
        self.assertEqual(format_retry_after(125), "2 dakika 5 saniye")
        self.assertEqual(format_retry_after(120), "2 dakika")

    def test_cooldown_message_uses_retry_after(self):
        embed, _v, kind = build_error_message(_ctx(), _fake_cd())
        self.assertEqual(kind, "cooldown")
        self.assertIn("**42 saniye**", embed.description)  # round(42.5) - banker's rounding; cooldown_body wraps with a single **
        self.assertNotIn("****", embed.description)

    def test_missing_argument_shows_param_and_example(self):
        kick = commands.Command(_kick_cb, name="kick")
        param = kick.params["member"]
        embed, view, kind = build_error_message(_ctx(kick), commands.MissingRequiredArgument(param))
        self.assertEqual(kind, "missing_argument")
        self.assertIn("member", embed.description)
        self.assertIn("f.kick", embed.description)
        self.assertIn("f.help kick", embed.description)
        self.assertIsInstance(view, HelpButtonView)

    def test_bad_argument_shows_example(self):
        embed, _v, kind = build_error_message(_ctx(), commands.BadArgument("kötü"))
        self.assertEqual(kind, "bad_argument")
        self.assertIn("Örnek kullanım", embed.description)
        self.assertIn("f.kick <member>", embed.description)

    def test_member_not_found_before_bad_argument(self):
        embed, _v, kind = build_error_message(_ctx(), commands.MemberNotFound("yok"))
        self.assertEqual(kind, "member_not_found")
        self.assertIn("Üye bulunamadı", embed.title)

    def test_invoke_error_unwrapped_to_cooldown(self):
        inner = _fake_cd()
        err = commands.CommandInvokeError(inner)
        self.assertIs(unwrap_error(err), inner)
        _e, _v, kind = build_error_message(_ctx(), err)
        self.assertEqual(kind, "cooldown")

    def test_db_error_kind(self):
        _e, _v, kind = build_error_message(_ctx(), commands.CommandInvokeError(_db_error()))
        self.assertEqual(kind, "db_error")

    def test_no_command_ctx_still_builds(self):
        embed, view, kind = build_error_message(SimpleNamespace(prefix="f.", command=None), RuntimeError(SECRET))
        self.assertEqual(kind, "unexpected")
        self.assertIn("f.help", view.help_text)

    def test_help_view_has_button(self):
        _e, view, _k = build_error_message(_ctx(), RuntimeError(SECRET))
        labels = [c.label for c in view.children]
        self.assertIn("❓ Örnek kullanım", labels)

    def test_classify_direct(self):
        kind, title, _desc = classify_error(_ctx(), CommandDisabled("x"))
        self.assertEqual((kind, title), ("disabled", "⛔ Komut devre dışı"))

    def test_keyed_body_uses_keyed_title_sibling(self):
        # FIX-EMU-A2: economy cog keys have _title counterparts in all
        # locales; the embed title must come from them, not the generic
        # not_allowed title.
        kind, title, body = classify_error(
            _ctx(), CommandNotAllowed(key="economy.cog_guild_required_body")
        )
        self.assertEqual(kind, "not_allowed")
        self.assertEqual(title, "Sunucu Gerekli")
        self.assertIn("yalnızca bir sunucu kanalında", body)

    def test_keyed_banned_title_en(self):
        kind, title, body = classify_error(
            _ctx(), CommandNotAllowed(key="economy.cog_banned_body"), locale="en"
        )
        self.assertEqual((kind, title), ("not_allowed", "Economy Ban"))
        self.assertIn("permanently banned", body)

    def test_keyed_without_title_sibling_keeps_fallback_title(self):
        # Existing keys (no _body suffix / no _title pair) are unchanged.
        kind, title, body = classify_error(
            _ctx(), CommandNotAllowed(key="errors.owner_only")
        )
        self.assertEqual((kind, title), ("not_allowed", "❌ Yetki reddedildi"))
        self.assertTrue(body)

    def test_keyed_body_unknown_title_key_falls_back(self):
        kind, title, _body = classify_error(
            _ctx(), CommandNotAllowed(key="economy.no_such_key_body")
        )
        self.assertEqual((kind, title), ("not_allowed", "❌ Yetki reddedildi"))


async def _grant_cb(
    ctx,
    hedef: typing.Union[discord.Role, discord.Member, discord.User],
    seviye: str = "read",
):
    raise NotImplementedError


class TestConverterTaxonomy(unittest.TestCase):
    """FIX-R6-P14 (RC-2): union/conversion failures are user errors."""

    def _union_error(self):
        cmd = commands.Command(_grant_cb, name="panel-permission")
        param = cmd.params["hedef"]
        return cmd, commands.BadUnionArgument(
            param,
            (RoleConverter, MemberConverter, UserConverter),
            [commands.BadArgument(SECRET)],
        )

    def test_bad_union_argument_is_bad_argument_with_hint(self):
        cmd, err = self._union_error()
        ctx = SimpleNamespace(prefix="f.", command=cmd)
        for loc in ("tr", "en"):
            with self.subTest(locale=loc):
                embed, view, kind = build_error_message(ctx, err, locale=loc)
                self.assertEqual(kind, "bad_argument")
                # EXPECTED_KINDS membership is what keeps the main.py
                # handlers from logging this at ERROR level.
                from core.command_errors import EXPECTED_KINDS

                self.assertIn(kind, EXPECTED_KINDS)
                self.assertIn("hedef", embed.description)
                self.assertIn("`Role`", embed.description)
                self.assertIn("`Member`", embed.description)
                self.assertIn("`User`", embed.description)
                self.assertIn("f.panel-permission <hedef>", embed.description)
                user_text = f"{embed.title}\n{embed.description}\n{view.help_text}"
                self.assertNotIn(SECRET, user_text)

    def test_bad_union_argument_wrapped_in_invoke_error(self):
        cmd, err = self._union_error()
        ctx = SimpleNamespace(prefix="f.", command=cmd)
        _e, _v, kind = build_error_message(
            ctx, commands.CommandInvokeError(err), locale="en"
        )
        self.assertEqual(kind, "bad_argument")

    def test_conversion_error_is_bad_argument_with_usage(self):
        cmd, _err = self._union_error()
        ctx = SimpleNamespace(prefix="f.", command=cmd)
        conv_err = commands.ConversionError(MemberConverter, ValueError(SECRET))
        for candidate in (conv_err, commands.CommandInvokeError(conv_err)):
            with self.subTest(wrapped=isinstance(candidate, commands.CommandInvokeError)):
                embed, view, kind = build_error_message(ctx, candidate, locale="en")
                self.assertEqual(kind, "bad_argument")
                self.assertIn("f.panel-permission <hedef>", embed.description)
                user_text = f"{embed.title}\n{embed.description}\n{view.help_text}"
                self.assertNotIn(SECRET, user_text)


class TestDurationPlural(unittest.TestCase):
    """FIX-R6-P14 (N3): retry-after durations pluralize in every locale."""

    def test_one_second_singular_in_all_locales(self):
        self.assertEqual(format_retry_after(1, locale="en"), "1 second")
        self.assertEqual(format_retry_after(1, locale="de"), "1 Sekunde")
        self.assertEqual(format_retry_after(1, locale="fr"), "1 seconde")
        self.assertEqual(format_retry_after(1, locale="tr"), "1 saniye")

    def test_many_seconds_stay_plural(self):
        self.assertEqual(format_retry_after(5, locale="en"), "5 seconds")
        self.assertEqual(format_retry_after(5, locale="de"), "5 Sekunden")
        self.assertEqual(format_retry_after(5, locale="fr"), "5 secondes")
        self.assertEqual(format_retry_after(5, locale="tr"), "5 saniye")

    def test_minutes_pluralize_too(self):
        self.assertEqual(format_retry_after(60, locale="en"), "1 minute")
        self.assertEqual(format_retry_after(61, locale="en"), "1 minute 1 second")
        self.assertEqual(format_retry_after(61, locale="de"), "1 Minute 1 Sekunde")
        self.assertEqual(format_retry_after(61, locale="fr"), "1 minute 1 seconde")
        self.assertEqual(format_retry_after(125, locale="tr"), "2 dakika 5 saniye")
        self.assertEqual(format_retry_after(120, locale="en"), "2 minutes")


class TestFrenchVousRegister(unittest.TestCase):
    """FIX-R6-P14 (N13c): FR language-panel strings use the vous register."""

    def test_fr_lang_panel_uses_vous(self):
        import os

        path = os.path.join(os.path.dirname(__file__), "..", "locales", "fr.json")
        with open(path, encoding="utf-8") as fh:
            lang = json.load(fh)["lang"]
        self.assertEqual(lang["panel_title"], "🌐 Votre langue")
        self.assertIn("Choisissez", lang["panel_pick"])
        self.assertIn("votre préférence", lang["panel_current_preference"])
        self.assertTrue(lang["guild_no_permission"].startswith("Vous "))
        self.assertTrue(lang["only_owner"].startswith("Vous "))
        self.assertTrue(lang["reset_notice"].startswith("Votre "))
        joined = " ".join(lang.values())
        for tu_form in ("Ta langue", "Choisis une", "ta préférence", "Tu n'as", "Tu es le seul"):
            self.assertNotIn(tu_form, joined)


if __name__ == "__main__":
    unittest.main()
