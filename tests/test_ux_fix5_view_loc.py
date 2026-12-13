"""UX-FIX5 regression tests (EVALUATION F6: view setups must receive loc)."""
import pathlib
import unittest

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


if __name__ == "__main__":
    unittest.main()
