"""Panel URL discoverability: help/tour/setup surfaces + `f.panel`.

Persona FAIL: no panel/dashboard URL in any Discord reply; `f.panel`
suggested `f.modpanel`, `f.dashboard` suggested `f.starboard`.
Config source: no PANEL_URL env existed in the bot; the deployed host
`https://admin-foxy.duckdns.org` is hardcoded in web/landing,
web/docs/docusaurus.config.js and the dashboard docs page. The new
`core.onboarding.PANEL_URL` constant defaults to that host and is
env-overridable via PANEL_URL.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import main  # noqa: E402
from Commands.administration.setup import SetupMainView  # noqa: E402
from Commands.onboarding import Onboarding  # noqa: E402
from core.i18n import has_key, t  # noqa: E402
from core.onboarding import PANEL_URL, HelpTourView, build_tour_done_embed  # noqa: E402

LOCALES = ("tr", "en", "de", "es", "fr")


def _link_urls(view):
    return [
        child.url
        for child in getattr(view, "children", [])
        if isinstance(child, discord.ui.Button) and child.style == discord.ButtonStyle.link
    ]


def _cmd(name):
    async def _cb(ctx):
        pass

    return commands.Command(_cb, name=name)


class TestPanelUrlConfig(unittest.TestCase):
    def test_default_matches_deployed_host(self):
        self.assertEqual(PANEL_URL, os.getenv("PANEL_URL", "https://admin-foxy.duckdns.org").rstrip("/"))
        self.assertTrue(PANEL_URL.startswith("https://"))

    def test_locale_keys_x5(self):
        for loc in LOCALES:
            for key in ("cmd.panel.help", "panel.title", "panel.body", "panel.button"):
                self.assertTrue(has_key(key, loc), (key, loc))
            self.assertLessEqual(len(t("cmd.panel.help", loc)), 100, loc)
            self.assertIn("{url}", t("panel.body", loc), loc)
            self.assertIn(PANEL_URL, t("panel.body", loc, url=PANEL_URL), loc)


class _FakeCog:
    qualified_name = "General"
    category = "Genel"
    category_emoji = "📜"

    def get_commands(self):
        return [_cmd("ping")]


class TestPanelSurfaces(unittest.TestCase):
    def test_help_view_has_panel_link_button(self):
        cog = _FakeCog()
        fake_help = SimpleNamespace(
            context=SimpleNamespace(author=SimpleNamespace(id=1))
        )
        view = main.HelpPagesView(fake_help, {cog: [_cmd("ping")]}, locale="en")
        self.assertIn(PANEL_URL, _link_urls(view))

    def test_tour_view_and_done_embed_carry_url(self):
        view = HelpTourView(1, locale="en")
        self.assertIn(PANEL_URL, _link_urls(view))
        embed = build_tour_done_embed("en")
        self.assertIn(PANEL_URL, embed.description or "")

    def test_setup_main_view_has_panel_link_button(self):
        view = SetupMainView.__new__(SetupMainView)
        # Guarded view init needs no bot; dropdown takes bot=None safely.
        SetupMainView.__init__(view, bot=SimpleNamespace(), loc="en")
        self.assertIn(PANEL_URL, _link_urls(view))


class TestPanelCommand(unittest.TestCase):
    def test_panel_command_resolves_without_modpanel_collision(self):
        cog = Onboarding(SimpleNamespace())
        names = {c.name for c in cog.get_commands()}
        self.assertIn("panel", names)
        self.assertNotIn("dashboard", names)
        self.assertNotIn("modpanel", names)

    def test_panel_callback_sends_embed_with_url_and_button(self):
        sent = {}

        async def fake_send(embed=None, view=None, **kw):
            sent["embed"] = embed
            sent["view"] = view

        ctx = SimpleNamespace(
            author=SimpleNamespace(id=1),
            guild=None,
            send=AsyncMock(side_effect=fake_send),
        )
        cog = Onboarding(SimpleNamespace())  # no db -> locale falls back to tr
        asyncio.run(cog.panel.callback(cog, ctx))
        self.assertIsNotNone(sent.get("embed"))
        self.assertIn(PANEL_URL, sent["embed"].description or "")
        self.assertIn(PANEL_URL, _link_urls(sent["view"]))


if __name__ == "__main__":
    unittest.main()
