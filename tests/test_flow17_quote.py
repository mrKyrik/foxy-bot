"""Flow17: reply-to-quote image command (``quote``) tests.

No network/DB/Discord: renderer is exercised directly with Pillow and
the hybrid command callback runs against fake contexts.
"""
from __future__ import annotations

import asyncio
import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from PIL import Image

from Commands.fun import Fun, parse_message_link
from core.i18n import t
from core.quote_card import MAX_QUOTE_CHARS, render_quote_card, truncate_quote_text

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCALES = ("tr", "en", "de", "fr", "es")
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _png_bytes(color=(120, 40, 90)):
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, format="PNG")
    return buf.getvalue()


class FakeAvatar:
    def __init__(self, data=None, fail=False):
        self._data = data if data is not None else _png_bytes()
        self._fail = fail
        self.url = "https://example.invalid/avatar.png"

    def replace(self, **kwargs):
        return self

    async def read(self):
        if self._fail:
            raise RuntimeError("avatar fetch failed")
        return self._data


def fake_author(uid=7, name="abdullah", display="Abdullah Gül", avatar=None):
    return SimpleNamespace(
        id=uid, name=name, display_name=display, bot=False,
        display_avatar=avatar if avatar is not None else FakeAvatar(),
    )


def fake_message(mid=42, content="Söz uçar, yazı kalır.", author=None, type_name="default"):
    return SimpleNamespace(
        id=mid, content=content, author=author or fake_author(),
        type=SimpleNamespace(name=type_name), attachments=[],
    )


def make_ctx(*, target=None, reference_id=42, resolved=None, slash=False,
             guild_id=111, channel=None, fetch_side_effect=None, avatar=None):
    guild = SimpleNamespace(id=guild_id)
    chan = channel or SimpleNamespace(
        id=5,
        fetch_message=AsyncMock(
            return_value=target, side_effect=fetch_side_effect,
        ) if target is not None or fetch_side_effect else AsyncMock(return_value=target),
    )
    guild.get_channel = lambda cid, _c=chan: _c
    caller = fake_author(uid=1, name="caller", display="Caller", avatar=avatar)
    if slash:
        interaction = SimpleNamespace(user=caller, guild=guild, guild_id=guild_id)
        ctx = SimpleNamespace(
            interaction=interaction, author=caller, guild=guild, channel=chan,
            message=SimpleNamespace(reference=None),
            send=AsyncMock(), defer=AsyncMock(), prefix="f.",
            bot=SimpleNamespace(db=None, get_channel=lambda cid: chan),
        )
    else:
        ctx = SimpleNamespace(
            interaction=None, author=caller, guild=guild, channel=chan,
            message=SimpleNamespace(
                reference=SimpleNamespace(message_id=reference_id, resolved=resolved) if reference_id else None
            ),
            send=AsyncMock(), defer=AsyncMock(), prefix="f.",
            bot=SimpleNamespace(db=None, get_channel=lambda cid: chan),
        )
    return ctx


def make_cog():
    cog = Fun.__new__(Fun)
    cog.bot = SimpleNamespace(db=None)
    return cog


def run(coro):
    return asyncio.run(coro)


async def call_quote(cog, ctx, link=None):
    await cog.quote.callback(cog, ctx, link=link)


class TestQuoteRenderer(unittest.TestCase):
    def test_smoke_png_signature_and_dimensions(self):
        png = render_quote_card(
            quote_text="Hayat kısa, kuşlar uçuyor.",
            display_name="Abdullah Gül", username="abdullah",
            avatar_bytes=_png_bytes(),
        )
        self.assertTrue(png.startswith(PNG_SIG))
        with Image.open(io.BytesIO(png)) as img:
            self.assertEqual(img.format, "PNG")
            self.assertEqual(img.size, (1200, 675))

    def test_long_turkish_text_wraps_shrinks_and_truncates(self):
        long_text = ("Güzel bir söz, uzun yıllar hatırlanır; "
                     "çalışmak, okumak ve düşünmek insanı geliştirir. ") * 20
        png = render_quote_card(
            quote_text=long_text, display_name="Çok Uzun Bir İsim",
            username="cokuzunbirisim", avatar_bytes=_png_bytes(),
        )
        self.assertTrue(png.startswith(PNG_SIG))
        with Image.open(io.BytesIO(png)) as img:
            self.assertEqual(img.size, (1200, 675))
        truncated = truncate_quote_text(long_text)
        self.assertEqual(len(truncated), MAX_QUOTE_CHARS)
        self.assertTrue(truncated.endswith("…"))

    def test_avatar_decode_failure_falls_back_to_disc(self):
        png = render_quote_card(
            quote_text="Yedek avatarla da kart çıkar.",
            display_name="Yedek", username="yedek",
            avatar_bytes=b"not-an-image",
        )
        self.assertTrue(png.startswith(PNG_SIG))
        with Image.open(io.BytesIO(png)) as img:
            self.assertEqual(img.size, (1200, 675))

    def test_parse_message_link(self):
        self.assertEqual(
            parse_message_link("https://discord.com/channels/111/222/333"),
            (111, 222, 333),
        )
        self.assertIsNone(parse_message_link("https://example.com/channels/1/2/3"))
        self.assertIsNone(parse_message_link("not-a-link"))
        self.assertIsNone(parse_message_link(None))


class TestQuoteCommandPrefix(unittest.TestCase):
    def test_no_reply_error(self):
        cog = make_cog()
        ctx = make_ctx(reference_id=None)
        run(call_quote(cog, ctx))
        ctx.send.assert_awaited_once()
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.no_reply", "tr"))
        self.assertNotIn("file", ctx.send.await_args.kwargs)

    def test_empty_replied_content_error(self):
        cog = make_cog()
        target = fake_message(content="", author=fake_author())
        target.attachments = [object()]
        ctx = make_ctx(target=target)
        run(call_quote(cog, ctx))
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.empty", "tr"))

    def test_system_message_error(self):
        cog = make_cog()
        target = fake_message(content="Birisi katıldı", type_name="join")
        ctx = make_ctx(target=target)
        run(call_quote(cog, ctx))
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.system", "tr"))

    def test_happy_path_references_message_without_mention(self):
        cog = make_cog()
        target = fake_message(content="Alıntılanacak güzel söz.")
        ctx = make_ctx(target=target)
        run(call_quote(cog, ctx))
        kwargs = ctx.send.await_args.kwargs
        self.assertIs(kwargs.get("reference"), target)
        self.assertFalse(kwargs.get("mention_author"))
        file = kwargs.get("file")
        self.assertIsNotNone(file)
        self.assertEqual(file.filename, f"quote-{target.id}.png")
        data = file.fp.read() if hasattr(file, "fp") else b""
        self.assertTrue(data.startswith(PNG_SIG))

    def test_avatar_fetch_failure_still_sends_card(self):
        cog = make_cog()
        author = fake_author(avatar=FakeAvatar(fail=True))
        target = fake_message(content="Avatar yoksa da olur.", author=author)
        ctx = make_ctx(target=target)
        run(call_quote(cog, ctx))
        kwargs = ctx.send.await_args.kwargs
        self.assertIn("file", kwargs)
        data = kwargs["file"].fp.read()
        self.assertTrue(data.startswith(PNG_SIG))


class TestQuoteCommandSlash(unittest.TestCase):
    def test_slash_valid_link_sends_file(self):
        cog = make_cog()
        target = fake_message(content="Bağlantıdan alıntı.")
        ctx = make_ctx(target=target, slash=True)
        run(call_quote(cog, ctx, link=f"https://discord.com/channels/111/5/{target.id}"))
        ctx.defer.assert_awaited()
        kwargs = ctx.send.await_args.kwargs
        self.assertIn("file", kwargs)
        self.assertTrue(kwargs["file"].fp.read().startswith(PNG_SIG))

    def test_slash_invalid_link_error(self):
        cog = make_cog()
        ctx = make_ctx(slash=True)
        run(call_quote(cog, ctx, link="merhaba"))
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.invalid_link", "tr"))

    def test_slash_wrong_guild_error(self):
        cog = make_cog()
        target = fake_message()
        ctx = make_ctx(target=target, slash=True, guild_id=111)
        run(call_quote(cog, ctx, link="https://discord.com/channels/999/5/42"))
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.wrong_guild", "tr"))

    def test_slash_fetch_failure_is_invalid_link(self):
        cog = make_cog()
        ctx = make_ctx(slash=True, fetch_side_effect=RuntimeError("not found"))
        # make_ctx wires fetch_message only when target given; set explicitly.
        ctx.channel.fetch_message = AsyncMock(side_effect=RuntimeError("not found"))
        ctx.guild.get_channel = lambda cid: ctx.channel
        run(call_quote(cog, ctx, link="https://discord.com/channels/111/5/42"))
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.invalid_link", "tr"))

    def test_slash_no_link_error(self):
        cog = make_cog()
        ctx = make_ctx(slash=True)
        run(call_quote(cog, ctx))
        self.assertEqual(ctx.send.await_args.args[0], t("fun.quote.link_required", "tr"))


class TestQuoteLocalesAndNaming(unittest.TestCase):
    def test_locale_keys_present_x5_sorted_and_bounded(self):
        expected = {
            "empty", "failed", "invalid_link", "link_required", "no_reply",
            "not_found", "param_link", "system", "wrong_guild",
        }
        for loc in LOCALES:
            with self.subTest(loc=loc):
                data = json.loads((REPO_ROOT / "locales" / f"{loc}.json").read_text(encoding="utf-8"))
                self.assertLessEqual(len(data["cmd"]["quote"]["help"]), 100)
                self.assertGreaterEqual(len(data["cmd"]["quote"]["help"]), 1)
                quote_keys = data["fun"]["quote"]
                self.assertEqual(set(quote_keys), expected)
                self.assertEqual(list(quote_keys), sorted(quote_keys))
                self.assertLessEqual(len(quote_keys["param_link"]), 100)
                self.assertEqual(list(data["fun"].keys()), sorted(data["fun"].keys()))
                self.assertEqual(list(data["cmd"].keys()), sorted(data["cmd"].keys()))

    def test_command_name_is_quote_without_turkish_aliases(self):
        cog = make_cog()
        self.assertEqual(cog.quote.name, "quote")
        aliases = set(getattr(cog.quote, "aliases", []) or [])
        self.assertFalse(aliases & {"soz", "söz", "alinti", "alıntı"})


if __name__ == "__main__":
    unittest.main()
