"""FIX-R6-P2 (RC-4): empty help category + unfiltered category counts.

Root (EVALUATION-EMU-R6 RC-4): ``send_cog_help`` never checked whether
``filter_commands`` left any visible command, so ``f.help automod`` for a
viewer without any visible command in the category printed an empty
category embed (fallback description, zero fields). ``send_bot_help``
stored the unfiltered command list in ``valid_mapping``, so the category
option counts disagreed with the filtered pages a viewer actually sees.

No live Discord/DB: MyHelp is driven with fake destinations and real
discord.py command objects, following tests/test_help_not_found_i18n.py.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import main  # noqa: E402
from core.i18n import has_key, t  # noqa: E402

LOCALES = ("tr", "en", "de", "fr")


def run(coro):
    return asyncio.run(coro)


class _CaptureDest:
    def __init__(self, store):
        self.store = store

    async def send(self, content=None, embed=None, **kw):
        self.store.append({"content": content, "embed": embed, "kw": kw})
        return MagicMockMessage()


class MagicMockMessage:
    pass


def _cmd(name):
    async def _cb(ctx):
        pass

    return commands.Command(_cb, name=name)


def _help_cmd(locale="tr", store=None):
    help_cmd = main.MyHelp()
    help_cmd._locale = AsyncMock(return_value=locale)
    help_cmd.context = SimpleNamespace(
        prefix="f.",
        clean_prefix="f.",
        author=SimpleNamespace(id=1),
        guild=None,
        bot=SimpleNamespace(is_owner=AsyncMock(return_value=False)),
    )
    if store is not None:
        help_cmd.get_destination = lambda: _CaptureDest(store)
    return help_cmd


def _cog(cmds, **over):
    base = dict(
        qualified_name="Moderation",
        category="Moderasyon",
        category_emoji="🛡️",
        description=None,
        get_commands=lambda: list(cmds),
    )
    base.update(over)
    return SimpleNamespace(**base)


class TestEmptyCategoryCatalog(unittest.TestCase):
    def test_category_not_available_key_all_locales(self):
        for loc in LOCALES:
            self.assertTrue(
                has_key("help.category_not_available", loc), loc
            )
            value = t("help.category_not_available", loc)
            self.assertIn("{category}", value, loc)
            self.assertTrue(value.rstrip().endswith("."), (loc, value))


class TestSendCogHelpEmptyFilter(unittest.TestCase):
    def test_empty_category_sends_localized_message_not_empty_embed(self):
        # Acceptance: f.help automod in an unauthorized view must not
        # print the empty category embed.
        cmds = [_cmd("automod"), _cmd("automod-status")]
        cog = _cog(cmds)
        for loc in LOCALES:
            store = []
            help_cmd = _help_cmd(loc, store)
            help_cmd.filter_commands = AsyncMock(return_value=[])
            run(help_cmd.send_cog_help(cog))
            self.assertEqual(len(store), 1, loc)
            sent = store[0]
            self.assertIsNone(sent["embed"], loc)
            expected_category = t("help.category_moderasyon", loc)
            self.assertEqual(
                sent["content"],
                t(
                    "help.category_not_available",
                    loc,
                    category=expected_category,
                ),
                loc,
            )
            self.assertNotEqual(
                sent["content"],
                t("help.no_category_description", loc),
                loc,
            )

    def test_visible_category_still_renders_embed_with_fields(self):
        visible = _cmd("ping")
        cog = _cog([visible, _cmd("hidden")])
        store = []
        help_cmd = _help_cmd("en", store)
        help_cmd.filter_commands = AsyncMock(return_value=[visible])
        run(help_cmd.send_cog_help(cog))
        self.assertEqual(len(store), 1)
        embed = store[0]["embed"]
        self.assertIsNotNone(embed)
        self.assertIsNone(store[0]["content"])
        self.assertEqual(len(embed.fields), 1)
        self.assertIn("ping", embed.fields[0].name)


class TestSendBotHelpCountParity(unittest.TestCase):
    def test_valid_mapping_stores_filtered_list(self):
        visible = _cmd("ping")
        hidden_a = _cmd("automod")
        hidden_b = _cmd("modpanel")
        all_cmds = [visible, hidden_a, hidden_b]
        class _FakeCog:
            qualified_name = "Moderation"
            category = "Moderasyon"
            category_emoji = "🛡️"

        cog = _FakeCog()

        async def _filter(cmd_list, **kw):
            return [c for c in cmd_list if c is visible]

        store = []
        help_cmd = _help_cmd("en", store)
        help_cmd.filter_commands = AsyncMock(side_effect=_filter)

        captured = {}

        class _FakeView:
            def __init__(self, _help, mapping, locale=None):
                captured["mapping"] = mapping
                captured["locale"] = locale

        with patch.object(main, "HelpPagesView", _FakeView):
            run(help_cmd.send_bot_help({cog: list(all_cmds)}))

        self.assertIn(cog, captured["mapping"])
        self.assertEqual(list(captured["mapping"][cog]), [visible])

        # The real view built from the filtered mapping must show the
        # visible count (1), not the unfiltered count (3).
        view = main.HelpPagesView(
            help_cmd, captured["mapping"], locale="en"
        )
        descriptions = [
            option.description
            for item in view.children
            for option in getattr(item, "options", [])
        ]
        self.assertTrue(descriptions, "expected at least one category option")
        self.assertIn(
            t(
                "help.category_option_description",
                "en",
                count=1,
                category=t("help.category_moderasyon", "en"),
            ),
            descriptions,
        )
        self.assertNotIn(
            t(
                "help.category_option_description",
                "en",
                count=3,
                category=t("help.category_moderasyon", "en"),
            ),
            descriptions,
        )
        # Category contents are the visible commands only (raw category
        # name is the HelpPagesView key; localization happens at render).
        self.assertEqual(view.category_mapping["Moderasyon"], [visible])


if __name__ == "__main__":
    unittest.main()
