"""GAP G16: per-guild string override tests (first slice: welcome).

Pins: override visible in the welcome embed/ping, reset returns the
locale default, other guilds unaffected, no-override behavior
byte-identical, curated-key validation, store cache fail-open, setup
sub-panel edit/reset, and x4 locale key parity.
"""

import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import core.i18n as i18n  # noqa: E402
import core.i18n_store as i18n_store  # noqa: E402
import core.onboarding as ob  # noqa: E402
import Events.onboarding as ev_ob  # noqa: E402
from Commands.administration.setup import (  # noqa: E402
    StringOverrideModal,
    StringOverrideView,
    WelcomeSetupView,
)
from core.database import TABLE_PRIMARY_KEYS  # noqa: E402
from core.string_overrides import OVERRIDABLE_KEYS  # noqa: E402

GUILD = 424242
OTHER_GUILD = 777


class FakeOverrideDB:
    """In-memory overrides + welcome settings (no live DB)."""

    def __init__(self):
        self.overrides = {}  # guild_id -> {key: text}
        self.welcome = {}    # guild_id -> (channel_id, message)
        self.fail = False
        self.get_calls = 0

    async def get_guild_string_overrides(self, guild_id):
        self.get_calls += 1
        if self.fail:
            raise RuntimeError("ORA-03135: connection lost")
        return dict(self.overrides.get(str(guild_id), {}))

    async def set_guild_string_override(self, guild_id, key, text):
        self.overrides.setdefault(str(guild_id), {})[str(key)] = str(text)

    async def delete_guild_string_override(self, guild_id, key):
        self.overrides.get(str(guild_id), {}).pop(str(key), None)

    async def get_welcome_settings(self, guild_id):
        return self.welcome.get(str(guild_id))


def fake_interaction(guild_id=GUILD):
    return SimpleNamespace(
        user=SimpleNamespace(id=111),
        guild=SimpleNamespace(id=guild_id),
        locale="en",
        message=None,
        response=SimpleNamespace(
            edit_message=AsyncMock(),
            send_message=AsyncMock(),
            send_modal=AsyncMock(),
        ),
        followup=SimpleNamespace(send=AsyncMock()),
    )


class CleanState(unittest.TestCase):
    def setUp(self):
        i18n.clear_guild_overrides()
        i18n_store._guild_override_cache.clear()

    def tearDown(self):
        i18n.clear_guild_overrides()
        i18n_store._guild_override_cache.clear()


class TestTGuildOverride(CleanState):
    def test_override_wins_and_interpolates(self):
        i18n.set_guild_overrides(GUILD, {
            "tour.welcome_title": "SURPRISE {guild} -> {member}",
        })
        got = i18n.t("tour.welcome_title", "en", guild="G", member="M", guild_id=GUILD)
        self.assertEqual(got, "SURPRISE G -> M")

    def test_other_guild_and_no_guild_unaffected(self):
        i18n.set_guild_overrides(GUILD, {"tour.welcome_title": "SURPRISE"})
        default = i18n.t("tour.welcome_title", "en", guild="G", member="M")
        other = i18n.t(
            "tour.welcome_title", "en", guild="G", member="M", guild_id=OTHER_GUILD
        )
        self.assertEqual(default, other)
        self.assertIn("Welcome to G, M!", default)

    def test_reset_returns_default(self):
        i18n.set_guild_overrides(GUILD, {"tour.welcome_title": "SURPRISE"})
        i18n.set_guild_overrides(GUILD, {})
        got = i18n.t("tour.welcome_title", "en", guild="G", member="M", guild_id=GUILD)
        self.assertIn("Welcome to G, M!", got)

    def test_missing_param_stays_literal_in_override(self):
        i18n.set_guild_overrides(GUILD, {"tour.welcome_title": "HI {member} {unknown}"})
        got = i18n.t("tour.welcome_title", "en", member="M", guild_id=GUILD)
        self.assertEqual(got, "HI M {unknown}")


class TestWelcomeEmbedOverride(CleanState):
    def test_title_body_guidance_footer_overrides_visible(self):
        i18n.set_guild_overrides(GUILD, {
            "tour.welcome_title": "CUSTOM TITLE {guild}/{member}",
            "tour.welcome_body": "CUSTOM BODY",
            "tour.welcome_guidance": "CUSTOM GUIDANCE",
            "tour.footer_private": "CUSTOM FOOTER",
        })
        embed = ob.build_welcome_embed("M", "G", locale="en", guild_id=GUILD)
        self.assertEqual(embed.title, "CUSTOM TITLE G/M")
        self.assertIn("CUSTOM BODY", embed.description)
        self.assertIn("CUSTOM GUIDANCE", embed.description)
        self.assertEqual(embed.footer.text, "CUSTOM FOOTER")

    def test_other_guild_embed_unchanged(self):
        i18n.set_guild_overrides(GUILD, {"tour.welcome_title": "CUSTOM"})
        embed = ob.build_welcome_embed("M", "G", locale="en", guild_id=OTHER_GUILD)
        self.assertNotIn("CUSTOM", embed.title)
        self.assertIn("Welcome to G, M!", embed.title)

    def test_no_guild_id_identical_to_before(self):
        plain = ob.build_welcome_embed("M", "G", locale="en")
        with_other = ob.build_welcome_embed("M", "G", locale="en", guild_id=OTHER_GUILD)
        self.assertEqual(plain.title, with_other.title)
        self.assertEqual(plain.description, with_other.description)
        self.assertEqual(plain.footer.text, with_other.footer.text)

    def test_custom_welcome_text_keeps_body_precedence(self):
        # flow13-stringfix precedence: explicit welcome_body override >
        # legacy welcome_message (custom_message) > locale default.
        # The title override still applies either way.
        i18n.set_guild_overrides(GUILD, {
            "tour.welcome_title": "CUSTOM TITLE",
            "tour.welcome_body": "CUSTOM BODY",
        })
        embed = ob.build_welcome_embed(
            "M", "G", locale="en", custom_message="MY TEXT", guild_id=GUILD
        )
        self.assertEqual(embed.title, "CUSTOM TITLE")
        self.assertTrue(embed.description.startswith("CUSTOM BODY"))
        self.assertNotIn("MY TEXT", embed.description)

    def test_legacy_message_is_fallback_when_no_body_override(self):
        i18n.set_guild_overrides(GUILD, {"tour.welcome_title": "CUSTOM TITLE"})
        embed = ob.build_welcome_embed(
            "M", "G", locale="en", custom_message="MY TEXT", guild_id=GUILD
        )
        self.assertTrue(embed.description.startswith("MY TEXT"))

    def test_neither_override_nor_legacy_uses_default_body(self):
        embed = ob.build_welcome_embed("M", "G", locale="en", guild_id=GUILD)
        self.assertIn("Kumiho", embed.description)

    def test_placeholder_matrix_per_field(self):
        # Title: {guild}/{member} filled, {mention} literal.
        # Body (override): all three filled. Guidance/footer: literal.
        i18n.set_guild_overrides(GUILD, {
            "tour.welcome_title": "T {guild} {member} {mention}",
            "tour.welcome_body": "B {guild} {member} {mention}",
            "tour.welcome_guidance": "GUIDE {member}",
            "tour.footer_private": "FOOT {member}",
        })
        embed = ob.build_welcome_embed(
            "M", "G", locale="en", mention="<@1>", guild_id=GUILD
        )
        self.assertEqual(embed.title, "T G M {mention}")
        self.assertIn("B G M <@1>", embed.description)
        self.assertIn("GUIDE {member}", embed.description)
        self.assertEqual(embed.footer.text, "FOOT {member}")


class TestOverrideStore(CleanState):
    def test_set_get_delete_roundtrip(self):
        async def run():
            db = FakeOverrideDB()
            result = await i18n_store.set_guild_string_override(
                db, GUILD, "tour.welcome_title", "HELLO {member}"
            )
            self.assertEqual(result["tour.welcome_title"], "HELLO {member}")
            # Registry mirrors the store, so sync t() sees it at once.
            self.assertEqual(
                i18n.t("tour.welcome_title", "en", member="M", guild_id=GUILD),
                "HELLO M",
            )
            await i18n_store.delete_guild_string_override(
                db, GUILD, "tour.welcome_title"
            )
            self.assertEqual(await i18n_store.get_guild_overrides(db, GUILD), {})
            self.assertIn(
                "Welcome",
                i18n.t("tour.welcome_title", "en", guild="G", member="M", guild_id=GUILD),
            )

        import asyncio

        asyncio.run(run())

    def test_blank_set_deletes(self):
        async def run():
            db = FakeOverrideDB()
            await i18n_store.set_guild_string_override(db, GUILD, "tour.welcome_body", "B")
            await i18n_store.set_guild_string_override(db, GUILD, "tour.welcome_body", "  ")
            self.assertEqual(db.overrides.get(str(GUILD), {}), {})

        import asyncio

        asyncio.run(run())

    def test_uncurated_key_rejected_before_write(self):
        async def run():
            db = FakeOverrideDB()
            with self.assertRaises(ValueError):
                await i18n_store.set_guild_string_override(db, GUILD, "tour.done_title", "X")
            with self.assertRaises(ValueError):
                await i18n_store.set_guild_string_override(
                    db, GUILD, "tour.welcome_body", "x" * 1001
                )
            self.assertEqual(db.overrides, {})

        import asyncio

        asyncio.run(run())

    def test_db_failure_fails_open_to_defaults(self):
        async def run():
            db = FakeOverrideDB()
            db.fail = True
            mapping = await i18n_store.refresh_guild_overrides(db, GUILD)
            self.assertEqual(mapping, {})
            self.assertIn(
                "Welcome",
                i18n.t("tour.welcome_title", "en", guild="G", member="M", guild_id=GUILD),
            )

        import asyncio

        asyncio.run(run())

    def test_second_guild_store_isolated(self):
        async def run():
            db = FakeOverrideDB()
            await i18n_store.set_guild_string_override(db, GUILD, "events.welcome_ping", "A")
            await i18n_store.set_guild_string_override(db, OTHER_GUILD, "events.welcome_ping", "B")
            self.assertEqual(
                i18n.t("events.welcome_ping", "en", mention="@m", guild_id=GUILD), "A"
            )
            self.assertEqual(
                i18n.t("events.welcome_ping", "en", mention="@m", guild_id=OTHER_GUILD), "B"
            )

        import asyncio

        asyncio.run(run())


class TestEventsWelcomeOverride(CleanState):
    def test_ping_and_embed_use_guild_override(self):
        async def run():
            db = FakeOverrideDB()
            db.overrides[str(GUILD)] = {
                "events.welcome_ping": "PING {mention}!",
                "tour.welcome_title": "JOINED {guild}",
            }
            db.welcome[str(GUILD)] = ("7", None)
            channel = MagicMock()
            channel.id = 7
            channel.permissions_for.return_value = SimpleNamespace(
                send_messages=True, embed_links=True
            )
            channel.send = AsyncMock(return_value=MagicMock())
            guild = SimpleNamespace(
                id=GUILD, name="G", me=MagicMock(),
                system_channel=None, text_channels=[channel],
            )
            member = SimpleNamespace(
                id=4242, bot=False, display_name="yeniuye", mention="<@4242>",
                guild=guild, send=AsyncMock(),
            )
            cog = ev_ob.OnboardingEvents(SimpleNamespace(db=db))
            self.assertTrue(await cog._send_welcome(member))
            kwargs = channel.send.await_args.kwargs
            self.assertEqual(kwargs["content"], "PING <@4242>!")
            self.assertEqual(kwargs["embed"].title, "JOINED G")

        import asyncio

        asyncio.run(run())


class TestSetupPanel(CleanState):
    def test_welcome_panel_has_custom_texts_button(self):
        bot = SimpleNamespace(db=FakeOverrideDB())
        view = WelcomeSetupView(bot, loc="en")
        labels = [
            getattr(child, "label", None) for child in view.children
            if isinstance(child, MagicMock) or hasattr(child, "callback")
        ]
        self.assertIn("Custom texts", labels)

    def test_override_view_shows_default_then_custom(self):
        bot = SimpleNamespace(db=FakeOverrideDB())
        view = StringOverrideView(bot, loc="en", selected_key="tour.welcome_title")
        self.assertIn("Default:", view.build_embed().description)
        view.overrides = {"tour.welcome_title": "MINE"}
        self.assertIn("Custom: MINE", view.build_embed().description)

    def test_modal_submit_persists_and_reset_deletes(self):
        async def run():
            db = FakeOverrideDB()
            bot = SimpleNamespace(db=db)
            view = StringOverrideView(bot, loc="en", selected_key="tour.welcome_title")
            modal = StringOverrideModal(view, loc="en")
            modal.text_input._value = "MODAL TEXT {member}"
            interaction = fake_interaction()
            await modal.on_submit(interaction)
            self.assertEqual(
                db.overrides[str(GUILD)]["tour.welcome_title"], "MODAL TEXT {member}"
            )
            await view.reset_text(fake_interaction())
            self.assertEqual(db.overrides[str(GUILD)].get("tour.welcome_title"), None)

        import asyncio

        asyncio.run(run())


class TestLocaleParityAndSchema(CleanState):
    def test_welcome_override_keys_in_all_four_locales(self):
        expected = None
        for loc in ("en", "tr", "de", "fr"):
            path = Path(PROJECT_ROOT) / "locales" / f"{loc}.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            block = data["setup"]["welcome_override"]
            self.assertEqual(list(block), sorted(block), f"{loc} keys not alphabetical")
            if expected is None:
                expected = set(block)
            self.assertEqual(set(block), expected, loc)
            for value in block.values():
                self.assertTrue(str(value).strip(), loc)

    def test_curated_keys_exist_in_en_catalog(self):
        for key in OVERRIDABLE_KEYS:
            self.assertTrue(i18n.has_key(key, "en"), key)

    def test_table_primary_key_registered_for_merge(self):
        # INSERT OR REPLACE is translated to MERGE; without the composite
        # PK a second key would clobber the first override of a guild.
        self.assertEqual(
            TABLE_PRIMARY_KEYS["guild_string_overrides"],
            ["guild_id", "string_key"],
        )


if __name__ == "__main__":
    unittest.main()
