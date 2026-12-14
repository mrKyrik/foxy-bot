"""CONF-3 pins: welcome DM first-2-minutes guidance in all 4 locales.

The default and custom welcome paths both append the localized
``tour.welcome_guidance`` block (``/tur``, ``f.help``, ``/language``,
invite button); the guild custom text stays verbatim as the prefix
with placeholder semantics unchanged. Also pins the DM-closed
channel fallback and that the attached tour view carries the
resolved locale (buttons match the embed language).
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

import core.onboarding as ob  # noqa: E402
import Events.onboarding as ev_ob  # noqa: E402
from core.i18n import t as _t  # noqa: E402

LOCALES = ("tr", "en", "de", "fr")
MARKERS = ("/tur", "f.help", "/language")
INVITE_HINTS = {
    "tr": "Davet butonuyla",
    "en": "invite button",
    "de": "Einladungs-Schaltfläche",
    "fr": "bouton d'invitation",
}


class TestWelcomeGuidanceAllLocales(unittest.TestCase):
    def test_default_body_points_to_tur_help_language_in_all_locales(self):
        for loc in LOCALES:
            with self.subTest(locale=loc):
                embed = ob.build_welcome_embed("yeniuye", "Test Sunucusu", locale=loc)
                for marker in MARKERS:
                    self.assertIn(marker, embed.description)
                self.assertIn(INVITE_HINTS[loc], embed.description)
                self.assertTrue(
                    embed.description.endswith(_t("tour.welcome_guidance", loc))
                )

    def test_custom_body_keeps_text_and_placeholders_then_guidance(self):
        for loc in LOCALES:
            with self.subTest(locale=loc):
                embed = ob.build_welcome_embed(
                    "yeniuye",
                    "Test Guild",
                    locale=loc,
                    custom_message="Selam {mention} ({member}) — {guild}!",
                    mention="<@4242>",
                )
                self.assertTrue(
                    embed.description.startswith("Selam <@4242> (yeniuye) — Test Guild!")
                )
                for marker in MARKERS:
                    self.assertIn(marker, embed.description)

    def test_long_custom_text_stays_within_embed_limit(self):
        embed = ob.build_welcome_embed(
            "yeniuye", "G", locale="en", custom_message="x" * 5000
        )
        self.assertLessEqual(len(embed.description), 4000)
        self.assertTrue(embed.description.endswith(_t("tour.welcome_guidance", "en")))


def fake_channel(cid):
    ch = MagicMock()
    ch.id = cid
    ch.permissions_for.return_value = SimpleNamespace(
        send_messages=True, embed_links=True
    )
    ch.send = AsyncMock()
    return ch


def fake_guild(system=None, channels=()):
    guild = SimpleNamespace()
    guild.id = 999
    guild.name = "Test Guild"
    guild.me = MagicMock()
    guild.system_channel = system
    guild.text_channels = list(channels)
    return guild


def fake_member(guild):
    member = SimpleNamespace()
    member.id = 4242
    member.bot = False
    member.display_name = "yeniuye"
    member.mention = "<@4242>"
    member.guild = guild
    member.send = AsyncMock()
    return member


class TestWelcomeFlowGuidanceAndFallback(unittest.IsolatedAsyncioTestCase):
    async def test_dm_closed_falls_back_to_auto_channel(self):
        """DM Forbidden/HTTP failure lands the same embed+view in the auto channel."""
        channel = fake_channel(5)
        guild = fake_guild(channels=[channel])
        member = fake_member(guild)
        member.send = AsyncMock(
            side_effect=discord.HTTPException(
                SimpleNamespace(status=403, reason="Forbidden"),
                "Cannot send messages to this user",
            )
        )
        db = SimpleNamespace(
            get_welcome_settings=AsyncMock(return_value=(None, None))
        )
        cog = ev_ob.OnboardingEvents(SimpleNamespace(db=db))
        self.assertTrue(await cog._send_welcome(member))
        channel.send.assert_awaited_once()
        kwargs = channel.send.call_args.kwargs
        self.assertIn("embed", kwargs)
        self.assertIn("view", kwargs)
        self.assertIn("/language", kwargs["embed"].description)

    async def test_view_carries_resolved_locale(self):
        """The tour view locale matches the resolved embed locale (CONF-3)."""
        guild = fake_guild(channels=[fake_channel(5)])
        member = fake_member(guild)
        db = SimpleNamespace(
            get_welcome_settings=AsyncMock(return_value=(None, None)),
            get_user_locale=AsyncMock(return_value=("de", "explicit")),
            get_guild_locale=AsyncMock(return_value=None),
        )
        cog = ev_ob.OnboardingEvents(SimpleNamespace(db=db))
        self.assertTrue(await cog._send_welcome(member))
        kwargs = member.send.call_args.kwargs
        self.assertEqual(kwargs["view"].locale, "de")
        self.assertTrue(
            kwargs["embed"].description.endswith(_t("tour.welcome_guidance", "de"))
        )


if __name__ == "__main__":
    unittest.main()
