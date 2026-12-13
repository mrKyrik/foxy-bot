"""UX-B: core/command_errors merkezî hata formatlayıcı testleri.

Garanti: kullanıcıya giden embed/view metninde ham exception metni
(sentinel) asla bulunmaz; her tür Türkçe + örnek kullanım + Yardım
butonu üretir. Gerçek Discord/DB yok.
"""
import unittest
from types import SimpleNamespace

import discord
from discord import app_commands
from discord.ext import commands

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
    err = _FakeCooldown.__new__(_FakeCooldown)  # __init__ retry_after'ı ezmesin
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
        # E13: ham bayrak adı yerine okunur yerelleştirilmiş etiket basılır;
        # varsayılan locale tr olduğu için `kick_members` -> Üyeleri At.
        embed, _view, kind = build_error_message(
            _ctx(), commands.MissingPermissions(["kick_members"])
        )
        self.assertEqual(kind, "missing_permissions")
        self.assertIn("Üyeleri At", embed.description)
        self.assertNotIn("kick_members", embed.description)

    def test_missing_permissions_readable_label_and_hint_en(self):
        # E13: EN etiketi + "yöneticinden iste" ipucu.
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
        self.assertIn("**42 saniye**", embed.description)  # round(42.5) - banker's rounding; cooldown_body tek ** sarmalar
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


if __name__ == "__main__":
    unittest.main()
