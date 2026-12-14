"""Static AST regression tests for command docstring usage lines.

Discord-free: parses the Commands modules with `ast` and checks that each
target function's docstring shows the qualified invocation path (group and
subcommand separated by spaces, mandatory arguments included) and none of
the old underscore / bare forms. Pattern follows the nsfw docstring test
from the discord-ux branch, expressed over AST docstrings instead of raw
source text, so comments or body strings cannot satisfy it accidentally.
"""
import ast
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def _docstrings(rel_path):
    """Map function name -> docstring for every function in a module."""
    with open(os.path.join(PROJECT_ROOT, rel_path), encoding="utf-8") as fh:
        src = fh.read()
    tree = ast.parse(src, rel_path)
    docs = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            if doc:
                docs[node.name] = doc
    return docs


class TestLevelingDocstringUsages(unittest.TestCase):
    EXPECTED = {
        "level_reward_add": "{prefix}level reward_add <level> <@role>",
        "level_reward_remove": "{prefix}level reward_remove <level>",
        "level_reward_list": "{prefix}level reward_list",
        "level_multiplier_add": "{prefix}level multiplier_add <@role> <multiplier>",
        "level_multiplier_remove": "{prefix}level multiplier_remove <@role>",
        "level_multiplier_list": "{prefix}level multiplier_list",
        "level_ignore_add": "{prefix}level ignore_add [<#channel>]",
        "level_ignore_remove": "{prefix}level ignore_remove [<#channel>]",
        # FINAL5-G3: level channel/xp_rate alt-gruplari duz yapraklara indi
        # (level channel_set/channel_remove/xp_rate_set); grup fonksiyonlari yok.
        "level_channel_set": "{prefix}level channel_set <#channel>",
        "level_channel_remove": "{prefix}level channel_remove",
        "level_xp_rate_set": "{prefix}level xp_rate_set <min> <max>",
        "rank": "{prefix}rank [@member]",
        "level_group": "{prefix}level",
        "level_rank_bg": "{prefix}level rank_bg",
        "level_rank_color": "{prefix}level rank_color <hex_code>",
    }
    BAD = [
        "{prefix}level_reward_add",
        "{prefix}level_reward_remove",
        "{prefix}level_reward_list",
        "{prefix}level_multiplier_add",
        "{prefix}level_multiplier_remove",
        "{prefix}level_multiplier_list",
        "{prefix}level_ignore_add",
        "{prefix}level_ignore_remove",
        "{prefix}level_channel_group",
        "{prefix}level_channel_set",
        "{prefix}level_channel_remove",
        "{prefix}level_xp_rate_group",
        "{prefix}level_xp_rate_set",
        "`{prefix}rank`",
        "f.level",
        "{prefix}level_rank_bg",
        "{prefix}level_rank_color",
        "{prefix}rank_bg",
        "{prefix}rank_color",
        "`{prefix}level rank_color`",
    ]

    def test_leveling_docstrings_use_qualified_paths(self):
        docs = _docstrings("Commands/leveling.py")
        for func, usage in self.EXPECTED.items():
            self.assertIn(func, docs, func)
            self.assertIn("`" + usage + "`", docs[func], func)
        for bad in self.BAD:
            for func, doc in docs.items():
                self.assertNotIn(bad, doc, func)


class TestUtilsDocstringUsages(unittest.TestCase):
    EXPECTED = {
        "banner": "{prefix}banner [@user]",
        "avatar": "{prefix}avatar [@user]",
        "userinfo": "{prefix}userinfo [@user]",
    }
    BAD = [
        "`{prefix}banner`",
        "`{prefix}avatar`",
        "`{prefix}userinfo`",
    ]

    def test_utils_docstrings_include_optional_member(self):
        docs = _docstrings("Commands/utils.py")
        for func, usage in self.EXPECTED.items():
            self.assertIn(func, docs, func)
            self.assertIn("`" + usage + "`", docs[func], func)
        for bad in self.BAD:
            for func, doc in docs.items():
                self.assertNotIn(bad, doc, func)


class TestOwnerDocstringUsages(unittest.TestCase):
    EXPECTED = {
        "givemoney": "{prefix}givemoney <@user/ID/username> <amount>",
        "takemoney": "{prefix}takemoney <@user/ID/username> <amount>",
        "ecoban": "{prefix}ecoban <@user/ID/username>",
        "ecounban": "{prefix}ecounban <@user/ID/username>",
        "botban": "{prefix}botban <@user/ID/username>",
        "botunban": "{prefix}botunban <@user/ID/username>",
    }

    def test_owner_docstrings_include_mandatory_args(self):
        docs = _docstrings("Commands/owner.py")
        for func, usage in self.EXPECTED.items():
            self.assertIn(func, docs, func)
            self.assertIn("`" + usage + "`", docs[func], func)


class TestGiveawayDocstringUsage(unittest.TestCase):
    def test_giveaway_list_uses_group_prefix(self):
        docs = _docstrings("Commands/giveaways.py")
        self.assertIn("giveaway_list", docs)
        self.assertIn("`{prefix}giveaway list`", docs["giveaway_list"])
        self.assertNotIn("{prefix}list`", docs["giveaway_list"])


class TestEconomyPerkFarmDocstringUsages(unittest.TestCase):
    EXPECTED = {
        "perk_color": "{prefix}perk color <hex>",
        "perk_title": "{prefix}perk title <text>",
        "farm_plant": "{prefix}farm plant <wheat|carrot|melon>",
        "farm_water": "{prefix}farm water",
        "farm_status": "{prefix}farm status",
        "farm_harvest": "{prefix}farm harvest",
    }
    BAD = {
        "perk_color": "`f.color [parametreler]`",
        "perk_title": "`f.title [parametreler]`",
        "farm_plant": "`f.plant [parametreler]`",
        "farm_water": "`f.water [parametreler]`",
        "farm_status": "`f.status [parametreler]`",
        "farm_harvest": "`f.harvest [parametreler]`",
    }

    def test_perk_farm_docstrings_use_qualified_paths(self):
        docs = _docstrings("Commands/economy.py")
        for func, usage in self.EXPECTED.items():
            self.assertIn(func, docs, func)
            self.assertIn("`" + usage + "`", docs[func], func)
            self.assertNotIn(self.BAD[func], docs[func], func)


class TestFunDocstringUsages(unittest.TestCase):
    EXPECTED = {
        "love": "{prefix}love <user> [user2]",
        "rage_group": "{prefix}rage @user [amount]",
        "rage_remove": "{prefix}rage remove @user <amount>",
        "rage_set": "{prefix}rage set @user <amount>",
    }
    BAD = ["f.love", "f.rage"]

    def test_fun_docstrings_use_prefix_placeholder(self):
        docs = _docstrings("Commands/fun.py")
        for func, usage in self.EXPECTED.items():
            self.assertIn(func, docs, func)
            self.assertIn("`" + usage + "`", docs[func], func)
        for bad in self.BAD:
            for func, doc in docs.items():
                self.assertNotIn(bad, doc, func)


if __name__ == "__main__":
    unittest.main()
