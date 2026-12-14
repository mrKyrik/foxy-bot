"""Static/import smoke tests for Discord UX fixes (no DB/Discord connection)."""
import ast
import importlib
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def _tree(rel):
    with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as f:
        return ast.parse(f.read(), rel)


def _find_func(tree, class_name, func_name):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == func_name:
                    return item
    raise AssertionError(f"{class_name}.{func_name} not found")


def _first_stmt_is_defer(func):
    if not func.body:
        return False
    return "defer" in ast.dump(func.body[0])


def _segment(rel, node):
    src = open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8").read()
    return ast.get_source_segment(src, node) or ""


class TestDiscordUx(unittest.TestCase):
    def test_ticket_modal_defers_first_and_uses_followup(self):
        tree = _tree("Commands/tickets.py")
        fn = _find_func(tree, "TicketReasonModal", "on_submit")
        self.assertTrue(_first_stmt_is_defer(fn))
        seg = _segment("Commands/tickets.py", fn)
        self.assertNotIn("response.send_message", seg)
        self.assertIn("followup.send", seg)

    def test_private_voice_callbacks_defer_first(self):
        tree = _tree("Commands/private_voice.py")
        self.assertTrue(_first_stmt_is_defer(_find_func(tree, "AdminActionView", "force_delete")))
        self.assertTrue(_first_stmt_is_defer(_find_func(tree, "PrivateVoiceView", "bitrate_room")))

    def test_whitelist_banlist_defer_before_edit(self):
        tree = _tree("Commands/private_voice.py")
        for cls in ("WhitelistSelect", "BanlistSelect"):
            fn = _find_func(tree, cls, "callback")
            self.assertTrue(_first_stmt_is_defer(fn), cls)
            seg = _segment("Commands/private_voice.py", fn)
            # defer must come before channel.edit
            self.assertLess(seg.index("defer"), seg.index("channel.edit"), cls)
            self.assertIn("response.defer(ephemeral=True)", seg)
            self.assertIn("log.exception", seg)
            self.assertIn("followup.send", seg)
            self.assertNotIn("response.send_message", seg)
            # No raw error leak to the user
            self.assertNotIn("{e}", seg)
            self.assertNotIn("str(e)", seg)

    def test_highlow_timeout_refunds_bet(self):
        tree = _tree("Commands/economy.py")
        fn = _find_func(tree, "Economy", "highlow")
        seg = _segment("Commands/economy.py", fn)
        self.assertIn("except asyncio.TimeoutError", seg)
        timeout_idx = seg.index("except asyncio.TimeoutError")
        self.assertIn("add_wallet", seg[timeout_idx:])
        # Messages were localized to Turkish (PLAN F2); behaviour unchanged: the bet is refunded.
        self.assertTrue(
            "iade" in seg[timeout_idx:] or "refunded" in seg[timeout_idx:]
        )

    def test_views_have_on_timeout(self):
        _find_func(_tree("Commands/fun.py"), "FunMemberSelectView", "on_timeout")
        _find_func(_tree("Commands/leveling.py"), "LeaderboardView", "on_timeout")

    def test_nsfw_docstrings_use_group_prefix(self):
        src = open(os.path.join(PROJECT_ROOT, "Commands/nsfw.py"), encoding="utf-8").read()
        for usage in ("{prefix}nsfw hentai", "{prefix}nsfw feet", "{prefix}nsfw rule34"):
            self.assertIn(usage, src)
        for bad in ("{prefix}hentai`", "{prefix}feet`", "{prefix}rule34`"):
            self.assertNotIn(bad, src)

    def test_import_smoke(self):
        # discord.ext.tasks: tickets.py:499 uses @discord.ext.tasks.loop; registering the submodule is required (a pure deletion smoke would break)
        for mod in ("discord.ext.tasks", "Commands.tickets", "Commands.economy", "Commands.private_voice", "Commands.fun", "Commands.leveling"):
            importlib.import_module(mod)


if __name__ == "__main__":
    unittest.main()
