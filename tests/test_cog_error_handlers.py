"""UX-B: cog_command_error işleyicileri (fun/nsfw/utils/economy) testleri.

Eskiden: fun/nsfw/utils İngilizce "An error occurred"/cooldown metinleri,
economy CommandDisabled dalında str(exc) kullanıyordu. Şimdi dördü de
merkezî formatlayıcıdan Türkçe embed + ❓ Yardım butonu gönderiyor;
economy kilidi yine bırakıyor ve respond() üzerinden ephemeral gidiyor.
"""
import asyncio
import unittest
from types import SimpleNamespace

from discord.ext import commands

import Commands.economy as economy_module
import Commands.fun as fun_module
import Commands.nsfw as nsfw_module
import Commands.utils as utils_module
from core.checks import CommandDisabled

SECRET = "HAM-HATA-SENTINEL-xyz"


def _prefix_ctx():
    ctx = SimpleNamespace(prefix="f.", command=SimpleNamespace(name="ping", qualified_name="ping"))
    ctx.sent = []

    async def _send(**kwargs):
        ctx.sent.append(kwargs)

    ctx.send = _send
    return ctx


def _embed_text(kwargs):
    emb = kwargs.get("embed")
    return f"{emb.title}\n{emb.description}" if emb else ""


class TestPrefixCogs(unittest.TestCase):
    def _run(self, cog, err):
        ctx = _prefix_ctx()
        asyncio.run(cog.cog_command_error(ctx, err))
        self.assertEqual(len(ctx.sent), 1)
        return ctx

    def test_fun_unexpected_no_raw_no_english(self):
        ctx = self._run(fun_module.Fun(SimpleNamespace()), RuntimeError(SECRET))
        text = _embed_text(ctx.sent[0])
        self.assertNotIn(SECRET, text)
        self.assertNotIn("An error occurred", text)
        self.assertIsNotNone(ctx.sent[0].get("view"))

    def test_fun_cooldown_turkish(self):
        err = commands.CommandOnCooldown(1, 30, commands.BucketType.user)
        err.retry_after = 3.0
        ctx = self._run(fun_module.Fun(SimpleNamespace()), err)
        self.assertIn("saniye", _embed_text(ctx.sent[0]))

    def test_nsfw_unexpected_no_raw_no_english(self):
        ctx = self._run(nsfw_module.Nsfw(SimpleNamespace()), RuntimeError(SECRET))
        text = _embed_text(ctx.sent[0])
        self.assertNotIn(SECRET, text)
        self.assertNotIn("An error occurred", text)

    def test_utils_permissions_turkish(self):
        # E13: ham bayrak adı yerine okunur TR etiket basılır.
        ctx = self._run(
            utils_module.Utils(SimpleNamespace()),
            commands.MissingPermissions(["manage_messages"]),
        )
        text = _embed_text(ctx.sent[0])
        self.assertIn("Mesajları Yönet", text)
        self.assertNotIn("manage_messages", text)
        self.assertNotIn("You do not have permission", text)


class _FakeResponse:
    def __init__(self):
        self.done = False
        self.sent = []

    def is_done(self):
        return self.done

    async def send_message(self, **kwargs):
        self.done = True
        self.sent.append(kwargs)

    async def defer(self, **kwargs):
        self.done = True


class TestEconomyCog(unittest.TestCase):
    def _ctx(self):
        response = _FakeResponse()

        async def _followup_send(**kwargs):
            response.sent.append(kwargs)
            return "followup"

        async def _original_response():
            return SimpleNamespace()

        return (
            SimpleNamespace(
                author=SimpleNamespace(id=42),
                interaction=SimpleNamespace(
                    response=response,
                    followup=SimpleNamespace(send=_followup_send),
                    original_response=_original_response,
                ),
                command=SimpleNamespace(qualified_name="balance", name="balance"),
            ),
            response,
        )

    def test_error_releases_lock_and_no_raw(self):
        cog = economy_module.Economy(SimpleNamespace())
        ctx, response = self._ctx()
        asyncio.run(cog.cog_before_invoke(ctx))
        asyncio.run(cog.cog_command_error(ctx, RuntimeError(SECRET)))
        self.assertFalse(cog._get_lock(42).locked())
        self.assertEqual(len(response.sent), 1)
        kw = response.sent[0]
        self.assertTrue(kw.get("ephemeral"))
        self.assertNotIn(SECRET, _embed_text(kw))
        self.assertIsNotNone(kw.get("view"))

    def test_disabled_no_str_exc(self):
        cog = economy_module.Economy(SimpleNamespace())
        ctx, response = self._ctx()
        asyncio.run(cog.cog_command_error(ctx, CommandDisabled(SECRET)))
        self.assertEqual(len(response.sent), 1)
        self.assertNotIn(SECRET, _embed_text(response.sent[0]))


class TestNoRawLeakSourceScan(unittest.TestCase):
    """Ürün kodunda kullanıcıya giden satırlarda ham hata metni taraması.

    Davranış testlerinin (yukarıda) kapsayamadığı etkileşim callback'leri
    (private_voice/moderation/tickets) için kaynak düzeyi regresyon kilidi.
    """

    FILES = [
        "main.py",
        "core/command_errors.py",
        "Commands/fun.py",
        "Commands/nsfw.py",
        "Commands/utils.py",
        "Commands/economy.py",
        "Commands/private_voice.py",
        "Commands/tickets.py",
        "Commands/administration/moderation.py",
    ]
    BAD_TOKENS = ["{e}", "{error}", "{exc}", "str(e)", "str(error)", "type(e).__name__"]

    def test_no_raw_exception_in_user_facing_lines(self):
        import os

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        offenders = []
        for rel in self.FILES:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                for lineno, line in enumerate(f, 1):
                    if "send" in line or "err_msg" in line:
                        for tok in self.BAD_TOKENS:
                            if tok in line:
                                offenders.append(f"{rel}:{lineno}: {tok}")
        self.assertEqual(offenders, [])

    def test_known_leak_strings_gone(self):
        import os

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        banned = ["An error occurred", "Please wait **", ": `{e}`", "Kanal oluşturulurken hata oluştu: {e}"]
        for rel in self.FILES:
            text = open(os.path.join(root, rel), encoding="utf-8").read()
            for s in banned:
                self.assertNotIn(s, text, f"{s!r} hâlâ {rel} içinde")


if __name__ == "__main__":
    unittest.main()
