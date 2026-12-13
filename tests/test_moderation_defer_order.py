"""Regression test for the first-line defer() rule in the moderation panel.

``interaction.response.defer(ephemeral=True)`` must be called before
Discord's ~3s initial-response window expires; the API call
``bot.get_context(...)`` must not delay this acknowledgment. This test
verifies via AST that in the target handlers defer comes before
get_context; it does not import the module (no side effects/DB dependency).
"""
import ast
import os
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODERATION_PY = os.path.join(
    PROJECT_ROOT, "Commands", "administration", "moderation.py"
)

# (class name, function name) — the 3 fixed sites
TARGETS = [
    ("ModPanelView", "btn_nuke"),
    ("ModPanelView", "btn_lock"),
    ("MemberSelect", "callback"),
]


def _call_lines(func_node, attr):
    """Line numbers of ``.<attr>(...)`` attribute calls inside func_node."""
    lines = []
    for node in ast.walk(func_node):
        if isinstance(node, ast.Call) and (
            (isinstance(node.func, ast.Attribute) and node.func.attr == attr)
            or (isinstance(node.func, ast.Name) and node.func.id == attr)
        ):
            lines.append(node.lineno)
    return lines


def _find_function(tree, class_name, func_name):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == func_name:
                    return child
    return None


class TestModerationDeferOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(MODERATION_PY, encoding="utf-8") as f:
            cls.tree = ast.parse(f.read(), filename=MODERATION_PY)

    def test_01_defer_before_get_context_in_target_handlers(self):
        """In each target handler the first defer call must come before the first get_context call."""
        for class_name, func_name in TARGETS:
            func = _find_function(self.tree, class_name, func_name)
            self.assertIsNotNone(
                func, f"{class_name}.{func_name} not found"
            )
            defer_lines = _call_lines(func, "defer")
            get_context_lines = _call_lines(func, "get_context")
            self.assertTrue(
                defer_lines, f"{class_name}.{func_name} has no defer"
            )
            # Merge adaptation (2026-12-11 final): the mod-panel-ux handlers
            # use _panel_ctx/_show_confirm after defer instead of calling
            # get_context directly; both run after defer. If there is a direct
            # get_context call, it cannot be before defer.
            ctx_lines = get_context_lines + _call_lines(func, "_panel_ctx") + _call_lines(func, "_show_confirm")
            self.assertTrue(
                ctx_lines, f"{class_name}.{func_name} has no get_context/_panel_ctx/_show_confirm"
            )
            self.assertLess(
                min(defer_lines),
                min(ctx_lines),
                f"{class_name}.{func_name}: defer (line {min(defer_lines)}) "
                f"must come before ctx creation (line {min(ctx_lines)})",
            )


if __name__ == "__main__":
    unittest.main()
