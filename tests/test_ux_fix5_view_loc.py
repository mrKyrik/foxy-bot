"""UX-FIX5 regression tests (EVALUATION F6: view setups must receive loc)."""
import asyncio
import json
import pathlib
import unittest
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parent.parent

# (file, exact construction that must carry the resolved locale)
LOC_POINTS = [
    ("Commands/tickets.py", "TicketSetupView(self.bot, loc=loc)"),
    ("Commands/administration/settings.py", "LogSetupView(self.bot, loc=loc)"),
    ("Commands/automod.py", "AutoModSetupView(self.bot, loc=loc)"),
    ("Commands/forms.py", "FormSetupView(self.bot, loc=loc)"),
    ("Commands/forums.py", "ForumSetupView(self.bot, loc=loc)"),
    ("Commands/giveaways.py", "GiveawaySetupView(self.bot, loc=loc)"),
    ("Commands/leveling.py", "LevelSetupView(self.bot, loc=loc)"),
    ("Commands/private_voice.py", "VoiceSetupView(bot, loc=locale)"),
    ("Commands/suggestions.py", "SuggestionSetupView(self.bot, loc=loc)"),
]

BARE_POINTS = [
    "TicketSetupView(self.bot))",
    "LogSetupView(self.bot))",
    "AutoModSetupView(self.bot))",
    "FormSetupView(self.bot))",
    "ForumSetupView(self.bot))",
    "GiveawaySetupView(self.bot)",
    "LevelSetupView(self.bot))",
    "VoiceSetupView(bot))",
    "SuggestionSetupView(self.bot))",
]


class TestViewSetupLocPassing(unittest.TestCase):
    def test_all_nine_points_pass_resolved_loc(self):
        for rel, needle in LOC_POINTS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(needle, text, f"{rel} missing {needle}")

    def test_no_bare_view_construction_left_in_target_files(self):
        for rel, _ in LOC_POINTS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for bare in BARE_POINTS:
                if bare[:-1] in text and bare not in text:
                    continue
                # bare form only counts when it appears in its own file's view
                view_name = bare.split("(")[0]
                if view_name in text and bare in text:
                    self.fail(f"{rel} still constructs {view_name} without loc: {bare}")


class TestLogTypeAliases(unittest.TestCase):
    EN_ALIASES = {
        "message": "msg_channel",
        "voice": "ses_channel",
        "warning": "uyari_channel",
        "application": "basvuru_channel",
        "invite": "davet_channel",
        "server": "sunucu_channel",
        "role": "rol_channel",
    }
    TR_TYPES = {
        "mesaj": "msg_channel",
        "ses": "ses_channel",
        "uyari": "uyari_channel",
        "ticket": "ticket_channel",
        "mod": "mod_channel",
        "basvuru": "basvuru_channel",
        "davet": "davet_channel",
        "sunucu": "sunucu_channel",
        "rol": "rol_channel",
    }

    def _run_log_set(self, log_type, locale, user_id):
        from Commands.administration.settings import Settings

        sent = []
        executed = []

        class FakeDB:
            async def get_user_locale(self, uid):
                return (locale, "explicit")

            async def get_guild_locale(self, gid):
                return None

            async def execute(self, sql, *args):
                executed.append((sql, args))

        bot = SimpleNamespace(db=FakeDB())
        cog = Settings(bot)
        ctx = SimpleNamespace(
            bot=bot,
            guild=SimpleNamespace(id=424242),
            author=SimpleNamespace(id=user_id),
            interaction=None,
        )

        async def _send(*args, **kwargs):
            sent.append(args[0] if args else kwargs.get("content", ""))

        ctx.send = _send
        channel = SimpleNamespace(id=555, mention="<#555>")
        asyncio.run(Settings.log_set.callback(cog, ctx, log_type, channel))
        return sent, executed

    def test_en_aliases_share_tr_columns(self):
        self.assertEqual({**self.TR_TYPES, **self.EN_ALIASES},
                         {**self.TR_TYPES, **self.EN_ALIASES})  # sanity
        from Commands.administration.settings import LOG_TYPE_COLUMNS

        for token, column in {**self.TR_TYPES, **self.EN_ALIASES}.items():
            self.assertEqual(LOG_TYPE_COLUMNS.get(token), column, token)

    def test_en_alias_sets_same_column_as_tr(self):
        sent, executed = self._run_log_set("message", "en", 990001)
        updates = [args for sql, args in executed if sql.startswith("UPDATE log_settings")]
        self.assertEqual(updates, [("555", "424242")])
        update_sql = [sql for sql, _ in executed if sql.startswith("UPDATE log_settings")][0]
        self.assertIn("msg_channel", update_sql)
        self.assertTrue(sent and "555" in sent[0].replace("<#", ""), sent)

    def test_all_en_aliases_execute(self):
        for i, en_token in enumerate(self.EN_ALIASES):
            sent, executed = self._run_log_set(en_token, "en", 990100 + i)
            self.assertTrue(
                any(sql.startswith("UPDATE log_settings") for sql, _ in executed),
                f"{en_token}: {executed} sent={sent}",
            )

    def test_invalid_type_message_localized_and_lists_both_languages(self):
        sent_en, executed_en = self._run_log_set("bogus", "en", 990201)
        msg = sent_en[0]
        self.assertIn("Invalid log type", msg)
        for token in ("mesaj", "message", "ses", "voice", "uyari", "warning",
                      "basvuru", "application", "davet", "invite",
                      "sunucu", "server", "rol", "role"):
            self.assertIn(token, msg)
        self.assertFalse(any(sql.startswith("UPDATE") for sql, _ in executed_en))

        sent_tr, _ = self._run_log_set("bogus", "tr", 990202)
        self.assertIn("Geçersiz log türü", sent_tr[0])
        self.assertIn("message", sent_tr[0])

    def test_cmd_set_help_exists_in_all_locales(self):
        helps = {}
        for lang in ("tr", "en", "de"):
            data = json.loads((ROOT / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
            helps[lang] = data["cmd"]["set"]["help"]
            self.assertTrue(helps[lang].strip(), lang)
        self.assertNotEqual(helps["tr"], helps["en"])


if __name__ == "__main__":
    unittest.main()
