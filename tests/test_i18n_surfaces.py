"""I18N-S2 surface tests: error core + Translator + /help + /tur
gate + auto-register suggestion + usage_embed. No live Discord/DB;
a fake DB/interaction is used. Key resolution is verified in both languages.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import discord  # noqa: E402
from discord import app_commands  # noqa: E402
from discord.app_commands.translator import (  # noqa: E402
    TranslationContext,
    TranslationContextLocation,
    locale_str,
)
from discord.ext import commands  # noqa: E402

import main  # noqa: E402
import core.onboarding as ob  # noqa: E402
from core.checks import CommandDisabled, CommandNotAllowed, evaluate_kumiho_permissions  # noqa: E402
from core.command_errors import build_error_message, classify_error  # noqa: E402
from core.embed import usage_embed  # noqa: E402
from core.i18n import has_key, t  # noqa: E402

SECRET = "HAM-HATA-SENTINEL-xyz"


def run(coro):
    return asyncio.run(coro)


async def _kick_cb(ctx, member: discord.Member, reason: str = ""):
    raise NotImplementedError


def _ctx(command=None):
    if command is None:
        command = commands.Command(_kick_cb, name="kick")
    ctx = SimpleNamespace(prefix="f.", command=command)
    return ctx


class FakeDB:
    """DB surface used by i18n_store + the main prompt flow."""

    def __init__(self, entry=None, guild_locale=None, prompt_seen=False):
        self.entry = entry
        self.guild_locale = guild_locale
        self.prompt_seen = prompt_seen
        self.set_calls = []
        self.prompt_seen_calls = []

    async def get_user_locale(self, user_id):
        return self.entry

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.set_calls.append((str(user_id), locale, source))
        self.entry = (locale, source)

    async def mark_locale_prompt_seen(self, user_id):
        self.prompt_seen_calls.append(str(user_id))
        self.prompt_seen = True

    async def get_guild_locale(self, guild_id):
        return self.guild_locale

    async def set_guild_locale(self, guild_id, locale):
        self.guild_locale = locale

    async def fetchone(self, query, *args):
        if self.prompt_seen:
            return ("2026-12-12 00:00:00",)
        return None


def _fake_interaction(user_id=111, locale="tr", guild_id=None):
    interaction = MagicMock()
    interaction.user.id = user_id
    interaction.guild = SimpleNamespace(id=guild_id) if guild_id else None
    interaction.guild_id = guild_id
    interaction.locale = locale
    interaction.response.send_message = AsyncMock()
    interaction.response.edit_message = AsyncMock()
    interaction.followup.send = AsyncMock(return_value=MagicMock())
    return interaction


def _find_button(view, label):
    for child in view.children:
        if getattr(child, "label", None) == label:
            return child
    raise AssertionError(f"button not found: {label!r} ({[getattr(c, 'label', None) for c in view.children]})")


class TestErrorCoreBothLocales(unittest.TestCase):
    def _cases(self):
        kick = commands.Command(_kick_cb, name="kick")
        param = list(kick.params.values())[0]
        return [
            ("not_found", commands.CommandNotFound(SECRET)),
            ("disabled", CommandDisabled(key="errors.command_disabled")),
            ("not_allowed", CommandNotAllowed(key="errors.special_role_required")),
            ("not_owner", commands.NotOwner(SECRET)),
            ("missing_permissions", commands.MissingPermissions(["kick_members"])),
            ("bot_missing_permissions", commands.BotMissingPermissions(["manage_messages"])),
            ("member_not_found", commands.MemberNotFound(SECRET)),
            ("missing_argument", commands.MissingRequiredArgument(param)),
            ("bad_argument", commands.BadArgument(SECRET)),
            ("check_failure", commands.CheckFailure(SECRET)),
            ("db_error", type("DatabaseError", (Exception,), {"__module__": "oracledb"})(SECRET)),
            ("unexpected", RuntimeError(SECRET)),
        ]

    def test_titles_and_bodies_resolve_in_both_languages(self):
        for loc in ("tr", "en"):
            for kind, err in self._cases():
                with self.subTest(locale=loc, kind=kind):
                    embed, view, got = build_error_message(_ctx(), err, locale=loc)
                    self.assertEqual(got, kind)
                    self.assertTrue(embed.title)
                    self.assertTrue(embed.description)
                    self.assertNotIn(SECRET, f"{embed.title}\n{embed.description}\n{view.help_text}")
                    # The unresolved key is never printed.
                    self.assertFalse(embed.title.startswith("errors."), embed.title)
                    self.assertNotIn("errors.", embed.description.split("\n")[0])

    def test_keyed_disabled_body_uses_exception_key(self):
        for loc, frag in (("tr", "panelinden kapatılmıştır"), ("en", "web panel")):
            embed, _v, kind = build_error_message(
                _ctx(), CommandDisabled(key="errors.command_disabled_body"), locale=loc
            )
            self.assertEqual(kind, "disabled")
            self.assertIn(frag, embed.description)

    def test_default_locale_preserves_legacy_turkish(self):
        kind, title, _desc = classify_error(_ctx(), CommandDisabled("x"))
        self.assertEqual((kind, title), ("disabled", "⛔ Komut devre dışı"))

    def test_english_cooldown_and_help_button_label(self):
        class _CD(commands.CommandOnCooldown):
            retry_after = 65.0

        err = _CD.__new__(_CD)
        err.retry_after = 65.0
        embed, view, kind = build_error_message(_ctx(), err, locale="en")
        self.assertEqual(kind, "cooldown")
        self.assertIn("1 minute 5 seconds", embed.description)
        self.assertEqual(view.children[0].label, t("errors.help_button", "en"))


class TestChecksCarryKeys(unittest.TestCase):
    def test_keyed_exceptions_store_key_and_params(self):
        err = CommandDisabled(key="errors.command_disabled")
        self.assertEqual(err.key, "errors.command_disabled")
        self.assertEqual(err.params, {})
        legacy = CommandDisabled(SECRET)  # positional backward compatibility
        self.assertIsNone(legacy.key)

    def test_owner_dm_raise_carries_key(self):
        ctx = SimpleNamespace(
            author=SimpleNamespace(id=999999999999, guild_permissions=SimpleNamespace(administrator=False)),
            guild=None,
            bot=SimpleNamespace(db=FakeDB()),
        )
        with self.assertRaises(CommandNotAllowed) as cm:
            run(evaluate_kumiho_permissions(ctx, "ping", "owner"))
        # FIX-R2-A3/R2-06: DM denial names the guild-side mechanism
        # (admin / panel special role), identical meaning to the guild
        # text - not "bot owner only", which misleads moderators who
        # may hold a special role in a server.
        self.assertEqual(cm.exception.key, "errors.admin_or_special_role_required_dm")
        for loc in ("tr", "en", "de", "fr"):
            with self.subTest(locale=loc):
                self.assertEqual(
                    t(cm.exception.key, loc), t("errors.admin_or_special_role_required_dm", loc)
                )
                self.assertNotEqual(
                    t(cm.exception.key, loc), t("errors.admin_or_special_role_required", loc)
                )
                self.assertNotEqual(t(cm.exception.key, loc), t("errors.owner_only", loc))


class TestUsageEmbed(unittest.TestCase):
    def test_default_tr_and_explicit_locales(self):
        self.assertEqual(usage_embed("!ban").title, "ℹ️ Kullanım")
        en = usage_embed("!ban", locale="en")
        self.assertEqual(en.title, "ℹ️ Usage")
        self.assertEqual(en.description, "Use the command like this:")
        self.assertEqual(en.fields[0].name, "Command")
        tr = usage_embed("!ban", locale="tr")
        self.assertEqual(tr.fields[0].name, "Komut")
        self.assertIn("Yardım", tr.footer.text)


class TestTranslator(unittest.TestCase):
    def _translate(self, string, locale, location, context_obj=None):
        translator = main.KumihoTranslator()
        ctx = SimpleNamespace(location=location, context=context_obj)
        return run(translator.translate(string, locale, ctx))

    def test_names_never_translated(self):
        for loc_enum in (
            TranslationContextLocation.command_name,
            TranslationContextLocation.group_name,
            TranslationContextLocation.parameter_name,
            TranslationContextLocation.choice_name,
        ):
            out = self._translate(locale_str("cmd.ping.help"), discord.Locale.american_english, loc_enum)
            self.assertEqual(out, "cmd.ping.help")

    def test_description_key_translated_both_languages(self):
        out_tr = self._translate(
            locale_str("cmd.ping.help"), discord.Locale.turkish,
            TranslationContextLocation.command_description,
        )
        out_en = self._translate(
            locale_str("cmd.ping.help"), discord.Locale.american_english,
            TranslationContextLocation.command_description,
        )
        self.assertEqual(out_tr, t("cmd.ping.help", "tr"))
        self.assertEqual(out_en, t("cmd.ping.help", "en"))
        self.assertNotEqual(out_tr, out_en)

    def test_description_derives_cmd_help_from_command_context(self):
        fake_cmd = SimpleNamespace(name="ping")
        out = self._translate(
            "Ping ölçer.", discord.Locale.turkish,
            TranslationContextLocation.command_description, fake_cmd,
        )
        self.assertEqual(out, t("cmd.ping.help", "tr"))

    def test_unknown_description_falls_back_none(self):
        out = self._translate(
            "Bilinmeyen açıklama", discord.Locale.american_english,
            TranslationContextLocation.command_description, SimpleNamespace(name="yokboyle"),
        )
        self.assertIsNone(out)

    def test_long_descriptions_use_short_desc_not_truncation(self):
        # CONF-2: Discord slash descriptions/localizations must be 1-100
        # chars. cmd.suggest.help exceeds that in every locale, so the
        # translator must serve its short cmd.suggest.desc sibling (a
        # complete sentence) instead of truncating the help text. The
        # 100-char cap in _fit_slash_description remains only as a
        # safety net for hypothetical future keys.
        for loc_enum, code in (
            (discord.Locale.american_english, "en"),
            (discord.Locale.turkish, "tr"),
            (discord.Locale.german, "de"),
            (discord.Locale.french, "fr"),
            (discord.Locale.spain_spanish, "es"),
        ):
            full = t("cmd.suggest.help", code)
            self.assertGreater(len(full), 100, code)
            out = self._translate(
                locale_str("cmd.suggest.help"), loc_enum,
                TranslationContextLocation.command_description,
            )
            self.assertEqual(out, t("cmd.suggest.desc", code), code)
            self.assertLessEqual(len(out), 90, code)
            self.assertFalse(out.endswith("…"), code)
        capped = main._fit_slash_description("x" * 150)
        self.assertLessEqual(len(capped), 100)
        self.assertTrue(capped.endswith("…"))

    def _catalogs(self):
        import json as _json

        def _flat(node, prefix=""):
            out = {}
            if isinstance(node, dict):
                for k, v in node.items():
                    out.update(_flat(v, f"{prefix}.{k}" if prefix else k))
            elif isinstance(node, str):
                out[prefix] = node
            return out

        return {
            loc: _flat(_json.load(open(
                os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"),
                encoding="utf-8")))
            for loc in ("en", "tr", "de", "fr", "es")
        }

    def test_every_cmd_help_key_translates_within_100_all_locales(self):
        # CONF-2 acceptance: every cmd.*.help key served through the
        # translator (direct-key path) stays within 100 chars in all 5
        # locales with no truncation ellipsis, and every help key that
        # exceeds 100 chars in any locale has a <=90-char desc sibling
        # in all 5 locales. (flow11-escat: es joined this assertion;
        # its catalog desc keys are shortened to <=90 and the 8
        # no-desc-sibling toggle helps to <=100 so the trigger holds.)
        catalogs = self._catalogs()
        help_keys = sorted(
            k for k in catalogs["en"]
            if k.startswith("cmd.") and k.endswith(".help")
        )
        self.assertTrue(help_keys)
        for key in help_keys:
            desc_key = key[:-len(".help")] + ".desc"
            if any(len(catalogs[loc].get(key, "")) > 100 for loc in catalogs):
                for loc in catalogs:
                    self.assertIn(desc_key, catalogs[loc], f"{desc_key} missing in {loc}")
                    self.assertLessEqual(
                        len(catalogs[loc][desc_key]), 90, f"{desc_key} {loc}")
            for loc_enum, code in (
                (discord.Locale.american_english, "en"),
                (discord.Locale.turkish, "tr"),
                (discord.Locale.german, "de"),
                (discord.Locale.french, "fr"),
                (discord.Locale.spain_spanish, "es"),
            ):
                out = self._translate(
                    locale_str(key), loc_enum,
                    TranslationContextLocation.command_description,
                )
                self.assertIsNotNone(out, f"{key} {code}")
                self.assertLessEqual(len(out), 100, f"{key} {code}")
                self.assertFalse(out.endswith("…"), f"{key} {code}")

    def test_every_locale_str_slash_key_within_100_all_locales(self):
        # CONF-2 acceptance for the parameter surface: every key actually
        # registered via locale_str(...) in Commands/** or main.py (the
        # slash command/group/parameter description surface) translates
        # within 100 chars in all 5 locales, without truncation.
        import glob as _glob
        import re as _re

        keys = set()
        paths = _glob.glob(
            os.path.join(PROJECT_ROOT, "Commands", "**", "*.py"), recursive=True
        ) + [os.path.join(PROJECT_ROOT, "main.py")]
        for path in paths:
            with open(path, encoding="utf-8") as fh:
                keys.update(_re.findall(r'locale_str\(\s*["\']([^"\']+)["\']', fh.read()))
        self.assertTrue(keys)
        for key in sorted(keys):
            for loc_enum, code in (
                (discord.Locale.american_english, "en"),
                (discord.Locale.turkish, "tr"),
                (discord.Locale.german, "de"),
                (discord.Locale.french, "fr"),
                (discord.Locale.spain_spanish, "es"),
            ):
                out = self._translate(
                    locale_str(key), loc_enum,
                    TranslationContextLocation.parameter_description,
                )
                self.assertIsNotNone(out, f"{key} {code}")
                self.assertLessEqual(len(out), 100, f"{key} {code}")
                self.assertFalse(out.endswith("…"), f"{key} {code}")

    def test_param_desc_sibling_preferred_over_long_param_key(self):
        # CONF-2 parameter pattern: giveaway.param_message_id_end (fr 133)
        # and forms.create.param_hedef_roller (fr 111, es 105) serve their
        # <key>_desc sibling through the translator in every locale.
        for key in ("giveaway.param_message_id_end",
                    "forms.create.param_hedef_roller"):
            for loc_enum, code in (
                (discord.Locale.american_english, "en"),
                (discord.Locale.turkish, "tr"),
                (discord.Locale.german, "de"),
                (discord.Locale.french, "fr"),
                (discord.Locale.spain_spanish, "es"),
            ):
                out = self._translate(
                    locale_str(key), loc_enum,
                    TranslationContextLocation.parameter_description,
                )
                self.assertEqual(out, t(key + "_desc", code), f"{key} {code}")
                self.assertLessEqual(len(out), 90, f"{key} {code}")

    def test_cmd_name_branch_prefers_desc_with_parented_candidates(self):
        # CONF-2: the command-context branch applies the same per-stem
        # desc priority in parented candidate order (db/mod/msg ->
        # cmd.db-mod-msg.desc, the grandparented dashed stem).
        fake = SimpleNamespace(
            name="msg",
            parent=SimpleNamespace(
                name="mod", parent=SimpleNamespace(name="db")),
        )
        for loc_enum, code in (
            (discord.Locale.american_english, "en"),
            (discord.Locale.turkish, "tr"),
            (discord.Locale.german, "de"),
            (discord.Locale.french, "fr"),
        ):
            out = self._translate(
                "literal description", loc_enum,
                TranslationContextLocation.command_description, fake,
            )
            self.assertEqual(out, t("cmd.db-mod-msg.desc", code), code)
            bare = self._translate(
                "literal description", loc_enum,
                TranslationContextLocation.command_description,
                SimpleNamespace(name="suggest"),
            )
            self.assertEqual(bare, t("cmd.suggest.desc", code), code)

    def test_help_summary_keeps_full_help_text_not_desc(self):
        # CONF-2 boundary: prefix help panels keep the full cmd.*.help
        # text; only the slash translator uses the short desc sibling.
        cmd = SimpleNamespace(name="suggest", short_doc="bare ozet")
        for code in ("en", "tr", "de", "fr"):
            self.assertEqual(
                main._cmd_help_summary(cmd, code),
                t("cmd.suggest.help", code), code)

    def test_real_translation_context_data_branch(self):
        # flow11-translator2 (hand-adapted from flow11-translator
        # dfe7dbb5): discord.py builds a REAL TranslationContext whose
        # command/group/parameter object lives in `.data` (slots:
        # location/data only -- there is no `.context`). The old code
        # read only `.context`, so for a literal (non-key) description
        # the command-name derivation silently returned None and the
        # description stayed untranslated. `.data` must be read first,
        # with `.context` kept as the fallback for fake contexts.
        translator = main.KumihoTranslator()
        expected = {
            "ping": "cmd.ping.help",     # no .desc sibling: help fitted
            "mine": "cmd.mine.help",     # no .desc sibling: help fitted
            "suggest": "cmd.suggest.desc",  # help >100: desc wins
        }
        for name, key in expected.items():
            for loc_enum, code in (
                (discord.Locale.german, "de"),
                (discord.Locale.french, "fr"),
            ):
                with self.subTest(cmd=name, locale=code):
                    real_ctx = TranslationContext(
                        location=TranslationContextLocation.command_description,
                        data=SimpleNamespace(name=name),
                    )
                    out = run(translator.translate(
                        "literal description", loc_enum, real_ctx))
                    self.assertEqual(out, t(key, code))
                    self.assertLessEqual(len(out), 100)
                    # Fallback: a context carrying only `.context`
                    # (the fake shape used above) still derives.
                    fake_ctx = SimpleNamespace(
                        location=TranslationContextLocation.command_description,
                        context=SimpleNamespace(name=name),
                    )
                    self.assertEqual(
                        run(translator.translate(
                            "literal description", loc_enum, fake_ctx)),
                        t(key, code))
        # `.data` wins when both attributes are present.
        both = SimpleNamespace(
            location=TranslationContextLocation.command_description,
            data=SimpleNamespace(name="ping"),
            context=SimpleNamespace(name="suggest"),
        )
        self.assertEqual(
            run(translator.translate(
                "literal description", discord.Locale.german, both)),
            t("cmd.ping.help", "de"))

    def test_get_translated_payload_walk_de_fr_within_100(self):
        # flow11-translator2: end-to-end through discord.py's own
        # get_translated_payload, which constructs real
        # TranslationContext(data=self) objects. Literal descriptions
        # (the shape discord wraps into locale_str internally, e.g.
        # mine's Turkish literal) must come back with populated
        # de/fr description_localizations, all within Discord's
        # 100-char cap. Walks nested payloads (options included).
        translator = main.KumihoTranslator()
        state = SimpleNamespace(_command_tree=None, _translator=None)
        client = SimpleNamespace(http=object(), _connection=state)
        tree = app_commands.CommandTree(client=client)

        async def _cb(interaction: discord.Interaction):
            pass

        cases = [
            ("ping", "Ping ölçer.", "cmd.ping.help"),
            ("mine", "Madencilik yaparak envantere maden ekler.",
             "cmd.mine.help"),
            ("suggest", "Öneri gönderir.", "cmd.suggest.desc"),
        ]

        def _walk(node):
            if isinstance(node, dict):
                if "description_localizations" in node:
                    yield node["description_localizations"]
                for value in node.values():
                    yield from _walk(value)
            elif isinstance(node, (list, tuple)):
                for item in node:
                    yield from _walk(item)

        for name, literal_desc, key in cases:
            with self.subTest(cmd=name):
                cmd = app_commands.Command(
                    name=name, description=literal_desc, callback=_cb)
                payload = run(cmd.get_translated_payload(tree, translator))
                localizations = list(_walk(payload))
                self.assertTrue(localizations, name)
                for loc_map in localizations:
                    for code in ("de", "fr"):
                        self.assertIn(code, loc_map, f"{name} {code}")
                        self.assertEqual(loc_map[code], t(key, code),
                                         f"{name} {code}")
                        self.assertLessEqual(len(loc_map[code]), 100,
                                             f"{name} {code}")
                        self.assertFalse(loc_map[code].endswith("…"),
                                         f"{name} {code}")


class TestHelpSurfaces(unittest.TestCase):
    def test_category_names_map_to_catalog(self):
        self.assertEqual(main._help_category_name("Diğer", "tr"), "Diğer")
        self.assertEqual(main._help_category_name("Diğer", "en"), "Other")
        self.assertEqual(main._help_category_name("Moderasyon", "tr"), "Moderasyon")
        self.assertEqual(main._help_category_name("Moderasyon", "en"), "Moderation")
        self.assertEqual(main._help_category_name("BilinmeyenKategori", "en"), "BilinmeyenKategori")

    def test_destek_category_localized(self):
        # F3-R2/E2-3: the cog category is in the map + has a key in 3 languages.
        self.assertEqual(
            main._HELP_CATEGORY_KEYS.get("Destek ve İletişim"),
            "help.category_destek",
        )
        self.assertEqual(main._help_category_name("Destek ve İletişim", "tr"), "Destek ve İletişim")
        self.assertEqual(main._help_category_name("Destek ve İletişim", "en"), "Support & Contact")
        self.assertEqual(main._help_category_name("Destek ve İletişim", "de"), "Support & Kontakt")

    def test_cog_categories_all_in_help_map(self):
        # Parity: Commands/** cog `category = "..."` literals must be in the map;
        # every key in the map must resolve in all 3 languages.
        import glob
        import re

        found = set()
        for path in glob.glob(os.path.join(PROJECT_ROOT, "Commands", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as fh:
                found.update(
                    re.findall(r'^\s*(?:self\.)?category\s*=\s*"([^"]+)"', fh.read(), re.M)
                )
        self.assertTrue(found, "could not scan any cog category")
        missing = found - set(main._HELP_CATEGORY_KEYS)
        self.assertEqual(missing, set(), f"cog categories missing from the map: {sorted(missing)}")
        for key in main._HELP_CATEGORY_KEYS.values():
            for loc in ("tr", "en", "de"):
                self.assertTrue(has_key(key, loc), f"{key} missing in {loc}")

    def test_cmd_help_summary_prefers_catalog(self):
        cmd = SimpleNamespace(name="ping", short_doc="eski ozet")
        self.assertEqual(main._cmd_help_summary(cmd, "tr"), t("cmd.ping.help", "tr"))
        self.assertEqual(main._cmd_help_summary(cmd, "en"), t("cmd.ping.help", "en"))
        other = SimpleNamespace(name="yokboylecmd", short_doc="kendi ozeti")
        self.assertEqual(main._cmd_help_summary(other, "en"), "kendi ozeti")

    def test_cmd_help_summary_parent_first(self):
        # UX-FIX1/F1: cmd.{parent}.{name}.help / cmd.{parent}-{name}.help
        # is resolved before bare cmd.{name}.help (kayit/yetki list distinction).
        kayit = SimpleNamespace(
            name="liste", short_doc="bare ozet",
            parent=SimpleNamespace(name="kayit"),
        )
        self.assertEqual(
            main._cmd_help_summary(kayit, "tr"), t("cmd.kayit-liste.help", "tr")
        )
        self.assertEqual(
            main._cmd_help_summary(kayit, "en"), t("cmd.kayit-liste.help", "en")
        )
        yetki = SimpleNamespace(
            name="liste", short_doc="bare ozet",
            parent=SimpleNamespace(name="yetki"),
        )
        self.assertEqual(
            main._cmd_help_summary(yetki, "tr"), t("cmd.yetki-liste.help", "tr")
        )
        self.assertNotEqual(
            main._cmd_help_summary(kayit, "tr"),
            main._cmd_help_summary(yetki, "tr"),
        )
        wallet = SimpleNamespace(
            name="leaderboard", short_doc="bare ozet",
            parent=SimpleNamespace(name="wallet"),
        )
        self.assertEqual(
            main._cmd_help_summary(wallet, "tr"),
            t("cmd.wallet-leaderboard.help", "tr"),
        )
        top = SimpleNamespace(name="leaderboard", short_doc="bare ozet")
        self.assertEqual(
            main._cmd_help_summary(top, "tr"), t("cmd.leaderboard.help", "tr")
        )

    def test_cmd_help_summary_specific_parent_keys_r3(self):
        # F2-R3/E3-2+E3-4: the specific parent key is resolved before the bare one;
        # rage set does not fall to the log set text (cmd.set.help).
        cases = [
            ("rage", "set", "cmd.rage-set.help"),
            ("leaderboard", "xp", "cmd.leaderboard-xp.help"),
            ("leaderboard", "voice", "cmd.leaderboard-voice.help"),
            ("wallet", "profile", "cmd.wallet-profile.help"),
        ]
        for parent_name, name, key in cases:
            cmd = SimpleNamespace(
                name=name, short_doc="bare ozet",
                parent=SimpleNamespace(name=parent_name),
            )
            for loc in ("tr", "en", "de"):
                out = main._cmd_help_summary(cmd, loc)
                self.assertEqual(out, t(key, loc), f"{parent_name} {name} {loc}")
                self.assertNotEqual(out, "bare ozet")
        rage = SimpleNamespace(
            name="set", short_doc="bare ozet",
            parent=SimpleNamespace(name="rage"),
        )
        self.assertNotEqual(
            main._cmd_help_summary(rage, "tr"), t("cmd.set.help", "tr")
        )
        self.assertIn("rage", main._cmd_help_summary(rage, "tr"))
        # The bare fallback is kept for commands with a parent (81 commands localize
        # only with the bare key; see WALKTHROUGH t_6b346f44 impact analysis).
        deposit = SimpleNamespace(
            name="deposit", short_doc="bare ozet",
            parent=SimpleNamespace(name="wallet"),
        )
        self.assertEqual(
            main._cmd_help_summary(deposit, "tr"), t("cmd.deposit.help", "tr")
        )

    def test_cmd_help_summary_form_parent_and_shortcut_keys_r4(self):
        # F1/E4-1+E4-3 (UX-R4FIX1): form sil/mesaj parent keys +
        # form_create/form_delete/form_send_message shortcut keys x3 languages.
        cases = [
            (SimpleNamespace(name="sil", short_doc="bare ozet",
                             parent=SimpleNamespace(name="form")),
             "cmd.form-sil.help"),
            (SimpleNamespace(name="mesaj", short_doc="bare ozet",
                             parent=SimpleNamespace(name="form")),
             "cmd.form-mesaj.help"),
            (SimpleNamespace(name="form_create", short_doc="bare ozet"),
             "cmd.form_create.help"),
            (SimpleNamespace(name="form_delete", short_doc="bare ozet"),
             "cmd.form_delete.help"),
            (SimpleNamespace(name="form_send_message", short_doc="bare ozet"),
             "cmd.form_send_message.help"),
        ]
        for cmd, key in cases:
            for loc in ("tr", "en", "de"):
                self.assertTrue(has_key(key, loc), f"{key} {loc}")
                self.assertEqual(main._cmd_help_summary(cmd, loc), t(key, loc),
                                 f"{key} {loc}")
        # form sil must not fall to the bare cmd.sil.help (channel delete) text.
        self.assertNotEqual(
            main._cmd_help_summary(cases[0][0], "tr"), t("cmd.sil.help", "tr"))
        # The other 3 commands whose bare key was cut in SURFACE also get
        # their correct localized summary via the parent key.
        extra = [
            (SimpleNamespace(name="setup", short_doc="bare ozet",
                             parent=SimpleNamespace(name="ticket")),
             "cmd.ticket-setup.help"),
            (SimpleNamespace(name="sync", short_doc="bare ozet",
                             parent=SimpleNamespace(name="category-permissions")),
             "cmd.category-permissions-sync.help"),
            (SimpleNamespace(name="gamble", short_doc="bare ozet",
                             parent=SimpleNamespace(name="gamble")),
             "cmd.gamble-gamble.help"),
        ]
        for cmd, key in extra:
            for loc in ("tr", "en", "de"):
                self.assertTrue(has_key(key, loc), f"{key} {loc}")
                self.assertEqual(main._cmd_help_summary(cmd, loc), t(key, loc),
                                 f"{key} {loc}")

    def test_cmd_help_summary_bare_skip_when_ambiguous_leaf_r4(self):
        # UX-R4FIX1 (4) root prevention: for a command with a parent, if the bare candidate
        # appears in more than one qualified path AND the command's own description
        # does not point to the bare key, it is skipped (falls back to its own short_doc).
        # If there is no bot registry (fake objects), the old behavior is kept.
        def fake_bot(cmds):
            bot = SimpleNamespace()
            bot.walk_commands = lambda: list(cmds)
            return bot

        def sub(name, qualified, bot, parent_name, description="sahibinin metni"):
            return SimpleNamespace(
                name=name, qualified_name=qualified, short_doc="kendi bare ozeti",
                parent=SimpleNamespace(name=parent_name),
                cog=SimpleNamespace(bot=bot), description=description)

        # Ambiguous leaf: 'ban' sits under two different parents; bare cmd.ban.help
        # may be another command's key -> skipped, short_doc is printed.
        bot1 = fake_bot([])
        forum_ban = sub("ban", "forum ban", bot1, "forum")
        form_ban = sub("ban", "form ban", bot1, "form")
        bot1.walk_commands = lambda: [forum_ban, form_ban]
        self.assertEqual(main._cmd_help_summary(form_ban, "tr"), "kendi bare ozeti")
        self.assertNotEqual(main._cmd_help_summary(form_ban, "tr"),
                            t("cmd.ban.help", "tr"))
        # Owner: if description points to the bare key, the bare one is kept
        # (the cmd.sil.help pattern of channel delete).
        owner = SimpleNamespace(message="cmd.ban.help")
        forum_ban2 = sub("ban", "forum ban", bot1, "forum", description=owner)
        bot1.walk_commands = lambda: [forum_ban2, form_ban]
        self.assertEqual(main._cmd_help_summary(forum_ban2, "tr"),
                         t("cmd.ban.help", "tr"))
        # Unique leaf: the bare one is kept even if a bot registry exists (wallet deposit pattern).
        bot2 = fake_bot([])
        deposit = sub("deposit", "wallet deposit", bot2, "wallet")
        bot2.walk_commands = lambda: [deposit]
        self.assertEqual(main._cmd_help_summary(deposit, "tr"),
                         t("cmd.deposit.help", "tr"))
        # Candidate order: skip_bare eliminates the bare one in the parented order, leaves it untouched in the parentless one.
        self.assertNotIn("cmd.sil.help",
                         list(main._cmd_help_key_candidates("sil", "form", None,
                                                            skip_bare=True)))
        self.assertIn("cmd.sil.help",
                      list(main._cmd_help_key_candidates("sil", None, None,
                                                         skip_bare=True)))

    def test_translator_parent_first(self):
        translator = main.KumihoTranslator()
        fake = SimpleNamespace(
            name="liste", parent=SimpleNamespace(name="yetki")
        )
        ctx = SimpleNamespace(
            location=TranslationContextLocation.command_description,
            context=fake,
        )
        out = run(translator.translate(
            "List this server's custom command permissions",
            discord.Locale.turkish, ctx,
        ))
        self.assertEqual(out, t("cmd.yetki-liste.help", "tr"))

    def test_send_command_help_prefers_localized_over_docstring(self):
        # UX-FIX1/F2: no docstring bypass; in a keyless command, fall back to the docstring.
        help_cmd = main.MyHelp()
        sent = {}

        class _Dest:
            async def send(self, embed=None, **kw):
                sent["embed"] = embed

        help_cmd._locale = AsyncMock(return_value="tr")
        help_cmd.context = SimpleNamespace(
            prefix="f.", clean_prefix="f.", author=SimpleNamespace(id=1)
        )
        help_cmd.get_destination = lambda: _Dest()

        async def _run():
            cmd = SimpleNamespace(
                name="ping", help="EN docstring bypass metni",
                short_doc="EN docstring bypass metni", aliases=[],
                cog=None, parent=None, signature="",
            )
            await help_cmd.send_command_help(cmd)
            desc_keyed = sent["embed"].description
            cmd2 = SimpleNamespace(
                name="yokboylecmd", help="keyless docstring",
                short_doc="keyless docstring", aliases=[], cog=None, parent=None,
                signature="",
            )
            await help_cmd.send_command_help(cmd2)
            return desc_keyed, sent["embed"].description

        desc_keyed, desc_keyless = run(_run())
        self.assertEqual(desc_keyed, t("cmd.ping.help", "tr"))
        self.assertEqual(desc_keyless, "keyless docstring")

    def test_help_signature_fully_qualified(self):
        # UX-R3FIX1 (F1-R3/E3-1): the subcommand signature does not drop the parent chain
        # (not `f.channel`, but `f.log mod channel`) and prints the parameters.
        async def _cb(ctx):
            pass

        async def _param_cb(ctx, kanal: str, adet: int = 1):
            pass

        log = commands.Group(_cb, name="log")
        mod = commands.Group(_cb, name="mod")
        channel = commands.Command(_param_cb, name="channel")
        log.add_command(mod)
        mod.add_command(channel)
        market = commands.Group(_cb, name="market")
        buy = commands.Command(_cb, name="buy", aliases=["b"])
        market.add_command(buy)
        ping = commands.Command(_cb, name="ping")

        help_cmd = main.MyHelp()
        self.assertFalse(help_cmd.show_parameter_descriptions)
        help_cmd.context = SimpleNamespace(clean_prefix="f.", prefix="f.")

        sig = help_cmd.get_command_signature(channel).strip()
        self.assertEqual(sig, "f.log mod channel <kanal> [adet=1]")
        self.assertNotEqual(sig, "f.channel")
        self.assertEqual(
            help_cmd.get_command_signature(mod).strip(), "f.log mod"
        )
        self.assertEqual(
            help_cmd.get_command_signature(log).strip(), "f.log"
        )
        self.assertEqual(
            help_cmd.get_command_signature(ping).strip(), "f.ping"
        )
        alias_sig = help_cmd.get_command_signature(buy).strip()
        self.assertEqual(alias_sig, "f.market [buy|b]")
        # The detail title + group page also print the fully qualified path.
        self.assertEqual(main._qualified_cmd_name(channel), "log mod channel")
        self.assertEqual(main._qualified_cmd_name(mod), "log mod")
        sent = {}

        class _Dest:
            async def send(self, embed=None, **kw):
                sent["embed"] = embed

        help_cmd._locale = AsyncMock(return_value="tr")
        help_cmd.get_destination = lambda: _Dest()
        help_cmd.filter_commands = AsyncMock(return_value=[channel])

        async def _run():
            await help_cmd.send_command_help(channel)
            cmd_embed = sent["embed"]
            await help_cmd.send_group_help(mod)
            return cmd_embed, sent["embed"]

        cmd_embed, group_embed = run(_run())
        self.assertEqual(cmd_embed.title, "📜 log mod channel 📜")
        self.assertIn(
            "f.log mod channel <kanal> [adet=1]",
            cmd_embed.fields[0].value,
        )
        self.assertEqual(group_embed.title, "📜 LOG MOD 📜")
        self.assertIn("f.log mod", group_embed.fields[0].value)
        subcommands_field = group_embed.fields[1].value
        self.assertIn("`log mod channel`", subcommands_field)
        self.assertNotIn("`mod channel`", subcommands_field)

    def test_qualified_cmd_name_fallback_walks_parent_chain(self):
        # In fake objects without qualified_name, the parent chain is used.
        fake = SimpleNamespace(
            name="channel",
            parent=SimpleNamespace(
                name="mod",
                parent=SimpleNamespace(name="log", parent=None),
            ),
        )
        self.assertEqual(main._qualified_cmd_name(fake), "log mod channel")
        top = SimpleNamespace(name="ping", parent=None)
        self.assertEqual(main._qualified_cmd_name(top), "ping")

    def test_help_pages_view_button_labels_localized(self):
        view = main.HelpPagesView(MagicMock(), {}, locale="en")
        labels = [getattr(c, "label", None) for c in view.children]
        self.assertIn(t("help.next", "en"), labels)
        view_tr = main.HelpPagesView(MagicMock(), {}, locale="tr")
        self.assertIn(t("help.next", "tr"), [getattr(c, "label", None) for c in view_tr.children])


class TestTourGate(unittest.TestCase):
    def test_gate_condition_preference_absent_present(self):
        self.assertTrue(run(ob.needs_language_gate(FakeDB(entry=None), 1)))
        self.assertFalse(run(ob.needs_language_gate(FakeDB(entry=("tr", "explicit")), 1)))
        self.assertFalse(run(ob.needs_language_gate(None, 1)))

    def test_gate_buttons_bilingual(self):
        view = ob.LanguageGateView(111, resolved_locale="en")
        labels = [c.label for c in view.children]
        self.assertEqual(labels, ["Türkçe", "English", "Geç/Skip"])

    def test_gate_pick_records_tour_and_continues_in_language(self):
        db = FakeDB(entry=None)
        bot = SimpleNamespace(db=db)
        view = ob.LanguageGateView(111, bot=bot, resolved_locale="en")
        interaction = _fake_interaction(111)
        run(_find_button(view, "Türkçe").callback(interaction))
        self.assertEqual(db.set_calls, [("111", "tr", "tour")])
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertIsInstance(kwargs["view"], ob.HelpTourView)
        self.assertEqual(kwargs["view"].locale, "tr")
        self.assertEqual(kwargs["embed"].title, t("tour.landing_title", "tr"))

    def test_gate_skip_records_nothing_and_uses_resolved(self):
        db = FakeDB(entry=None)
        view = ob.LanguageGateView(222, bot=SimpleNamespace(db=db), resolved_locale="en")
        interaction = _fake_interaction(222)
        run(_find_button(view, "Geç/Skip").callback(interaction))
        self.assertEqual(db.set_calls, [])
        kwargs = interaction.response.send_message.call_args.kwargs
        self.assertEqual(kwargs["view"].locale, "en")
        self.assertEqual(kwargs["embed"].title, t("tour.landing_title", "en"))

    def test_tour_embeds_localized(self):
        self.assertEqual(ob.build_tour_landing_embed("en").title, t("tour.landing_title", "en"))
        self.assertEqual(ob.build_tour_landing_embed().title, t("tour.landing_title", "tr"))
        cat = ob.build_category_embed("ekonomi", "en")
        self.assertIn("Economy", cat.title)
        self.assertTrue(any("balance" in f.value.lower() or "Balance" in f.value for f in cat.fields))


class TestLocalePrompt(unittest.TestCase):
    UID = 987654321

    def setUp(self):
        main._locale_prompt_dismissed.discard(self.UID)
        main._locale_prompt_shown.discard(self.UID)

    def tearDown(self):
        main._locale_prompt_dismissed.discard(self.UID)
        main._locale_prompt_shown.discard(self.UID)
        if hasattr(main.bot, "db"):
            del main.bot.db

    def test_candidate_conditions(self):
        db = FakeDB(entry=None)
        self.assertEqual(run(main._locale_prompt_candidate(db, self.UID, "tr-TR", "en")), "tr")
        # Unsupported locale: silent.
        self.assertIsNone(run(main._locale_prompt_candidate(db, self.UID, "pt-PT", "en")))
        # Same as the resolved one: no suggestion.
        self.assertIsNone(run(main._locale_prompt_candidate(db, self.UID, "en-US", "en")))
        # A record exists: no suggestion.
        db2 = FakeDB(entry=("tr", "explicit"))
        self.assertIsNone(run(main._locale_prompt_candidate(db2, self.UID, "en", "en")))

    def test_candidate_blocked_after_prompt_seen(self):
        db = FakeDB(entry=None, prompt_seen=True)
        self.assertIsNone(run(main._locale_prompt_candidate(db, self.UID, "tr", "en")))

    def test_decline_marks_seen_and_never_asks_again(self):
        db = FakeDB(entry=None)
        view = main.LocalePromptView(self.UID, "tr", db=db)
        interaction = _fake_interaction(self.UID)
        run(_find_button(view, t("locale_prompt.decline_tr", "tr") if False else "Hayır, böyle kalsın").callback(interaction))
        self.assertIn(self.UID, main._locale_prompt_dismissed)
        self.assertEqual(db.prompt_seen_calls, [str(self.UID)])
        # Do not ask again: the dismissed condition closes candidacy.
        self.assertIsNone(run(main._locale_prompt_candidate(FakeDB(entry=None), self.UID, "tr", "en")))

    def test_accept_records_prompt_source(self):
        db = FakeDB(entry=None)
        view = main.LocalePromptView(self.UID, "tr", db=db)
        interaction = _fake_interaction(self.UID)
        run(_find_button(view, "Türkçe").callback(interaction))
        self.assertEqual(db.set_calls, [(str(self.UID), "tr", "prompt")])

    def test_listener_sends_once_after_completion(self):
        db = FakeDB(entry=None, guild_locale="en")
        main.bot.db = db
        interaction = _fake_interaction(self.UID + 7, locale="tr-TR")
        # Unique id: use a separate uid so as not to pollute the prompt-shown set.
        main._locale_prompt_shown.discard(self.UID + 7)
        main._locale_prompt_dismissed.discard(self.UID + 7)
        try:
            run(main.on_app_command_completion(interaction))
            self.assertEqual(interaction.followup.send.await_count, 1)
            call = interaction.followup.send.call_args
            self.assertTrue(call.kwargs["ephemeral"])
            self.assertIn("Türkçe", call.args[0])
            # Second completion: marked as shown, does not ask again.
            run(main.on_app_command_completion(interaction))
            self.assertEqual(interaction.followup.send.await_count, 1)
        finally:
            main._locale_prompt_shown.discard(self.UID + 7)

    def test_listener_silent_for_unsupported_locale(self):
        db = FakeDB(entry=None, guild_locale="en")
        main.bot.db = db
        uid = self.UID + 9
        main._locale_prompt_shown.discard(uid)
        main._locale_prompt_dismissed.discard(uid)
        interaction = _fake_interaction(uid, locale="pt-PT")
        run(main.on_app_command_completion(interaction))
        interaction.followup.send.assert_not_awaited()


class TestCatalogParity(unittest.TestCase):
    def test_all_surface_keys_exist_in_both_locales(self):
        keys = [
            "errors.command_disabled", "errors.cooldown_body",
            "embed.usage_title", "help.category_misc",
            "tour.gate_skip", "tour.landing_title",
            "locale_prompt.ask_tr", "locale_prompt.decline_en",
            "cmd.ping.help", "cmd.tur.help", "cmd.help.help",
        ]
        for key in keys:
            with self.subTest(key=key):
                self.assertTrue(has_key(key, "en"), key)
                self.assertTrue(has_key(key, "tr"), key)


if __name__ == "__main__":
    unittest.main()
