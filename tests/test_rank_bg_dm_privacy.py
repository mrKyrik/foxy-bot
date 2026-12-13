"""level rank_bg onboarding DM privacy tests (UX-G t_b91e1683).

The one-time upload link (15-min-valid bearer token) must appear only
in the user's DM or in a slash ephemeral reply. If the DM is closed
 (Forbidden), the link landing in the channel on the prefix path is a token leak:
_level_send drops ephemeral on the prefix path, and delete_after does not retrieve the token either.

"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

from Commands.leveling import Leveling  # noqa: E402

TOKEN = "TOKENSECRET-uuid-1234"


class _StubDB:
    async def execute(self, *a, **k):
        pass

    async def fetchall(self, *a, **k):
        return []

    async def fetchone(self, *a, **k):
        return None


def _forbidden():
    resp = MagicMock(status=403)
    return discord.Forbidden(resp, "DM kapalı")


def _callback(cog):
    for cmd in cog.__cog_commands__:
        if cmd.qualified_name == "level rank_bg":
            return cmd.callback
    raise AssertionError("level rank_bg not found")


def _make_ctx(author_send, interaction=None):
    ctx = SimpleNamespace()
    ctx.interaction = interaction
    ctx.defer = AsyncMock()
    ctx.send = AsyncMock()
    ctx.author = SimpleNamespace(id=999, send=author_send)
    ctx.guild = SimpleNamespace(id=111)
    ctx.channel = SimpleNamespace(id=222)
    return ctx


def _all_sent_text(ctx):
    parts = []
    for c in ctx.send.call_args_list:
        parts.append(str(c.args))
        for v in c.kwargs.values():
            if isinstance(v, discord.Embed):
                parts.append(str(v.title) + " " + str(v.description))
            else:
                parts.append(str(v))
    return " ".join(parts)


class TestRankBgDMPrivacy(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        self.bot.db = _StubDB()
        self.cog = Leveling(self.bot)
        self.cog._create_rank_bg_token = AsyncMock(return_value=TOKEN)
        self.cb = _callback(self.cog)

    async def test_prefix_dm_closed_link_never_in_channel(self):
        ctx = _make_ctx(AsyncMock(side_effect=_forbidden()), interaction=None)
        await self.cb(self.cog, ctx)
        sent = _all_sent_text(ctx)
        self.assertIn("DM Gönderilemedi", sent)
        self.assertNotIn(TOKEN, sent)
        self.assertNotIn("kyrik.duckdns.org/upload", sent)
        # the channel-bound call must not carry view/embed-link/delete_after
        _, kwargs = ctx.send.call_args
        self.assertNotIn("view", kwargs)
        self.assertNotIn("delete_after", kwargs)
        self.assertNotIn("content", kwargs)

    async def test_slash_dm_closed_link_only_ephemeral(self):
        followup_send = AsyncMock()
        interaction = SimpleNamespace(followup=SimpleNamespace(send=followup_send))
        ctx = _make_ctx(AsyncMock(side_effect=_forbidden()), interaction=interaction)
        await self.cb(self.cog, ctx)
        followup_send.assert_called_once()
        _, kwargs = followup_send.call_args
        self.assertTrue(kwargs.get("ephemeral"))
        self.assertIn("view", kwargs)  # link is ephemeral only: the user themselves

    async def test_dm_success_link_only_in_dm(self):
        dm_send = AsyncMock()
        ctx = _make_ctx(dm_send, interaction=None)
        await self.cb(self.cog, ctx)
        dm_send.assert_called_once()
        _, dm_kwargs = dm_send.call_args
        view = dm_kwargs.get("view")
        urls = [c.url for c in view.children if getattr(c, "url", None)]
        self.assertTrue(urls and TOKEN in urls[0])
        # the channel notice must not contain the token
        sent = _all_sent_text(ctx)
        self.assertIn("Link Gönderildi", sent)
        self.assertNotIn(TOKEN, sent)


class TestOtherDMSurfacesStatic(unittest.TestCase):
    """Other DM surfaces: forms decision (title+reason only), ticket
    transcript (ticket owner only), PV DM (generic text)."""

    def _src(self, rel):
        with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as f:
            return f.read()

    def test_rank_bg_no_public_fallback_with_link(self):
        src = self._src("Commands/leveling.py")
        # old pattern: mention + embed + view + delete_after in the same call
        self.assertNotIn("content=ctx.author.mention, embed=embed, view=view, delete_after=60", src)


if __name__ == "__main__":
    unittest.main()
