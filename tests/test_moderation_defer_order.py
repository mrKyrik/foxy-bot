"""Moderation panelinde ilk-satir defer() kurali regresyon testi.

Discord'un ~3 sn'lik ilk yanit penceresi dolmadan
``interaction.response.defer(ephemeral=True)`` cagrilmalidir; API cagrisi
``bot.get_context(...)`` bu onayi geciktiremez. Bu test, AST uzerinden
hedef handler'larda defer'in get_context'ten once geldigini dogrular;
modulu import etmez (yan etki/DB bagimliligi yok).
"""
import ast
import os
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODERATION_PY = os.path.join(
    PROJECT_ROOT, "Commands", "administration", "moderation.py"
)

# (sinif adi, fonksiyon adi) — duzeltilen 3 site
TARGETS = [
    ("ModPanelView", "btn_nuke"),
    ("ModPanelView", "btn_lock"),
    ("MemberSelect", "callback"),
]


def _call_lines(func_node, attr):
    """func_node icinde ``.<attr>(...)`` attribute cagrilarinin satir numaralari."""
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
        """Her hedef handler'da ilk defer cagrisi ilk get_context cagrisindan once olmali."""
        for class_name, func_name in TARGETS:
            func = _find_function(self.tree, class_name, func_name)
            self.assertIsNotNone(
                func, f"{class_name}.{func_name} bulunamadi"
            )
            defer_lines = _call_lines(func, "defer")
            get_context_lines = _call_lines(func, "get_context")
            self.assertTrue(
                defer_lines, f"{class_name}.{func_name} icinde defer yok"
            )
            # Merge uyarlamasi (2026-12-11 final): mod-panel-ux handler'lari
            # dogrudan get_context yerine defer-sonrasi _panel_ctx/_show_confirm
            # kullanir; ikisi de defer sonrasi calisir. Dogrudan get_context
            # varsa defer'den once olamaz.
            ctx_lines = get_context_lines + _call_lines(func, "_panel_ctx") + _call_lines(func, "_show_confirm")
            self.assertTrue(
                ctx_lines, f"{class_name}.{func_name} icinde get_context/_panel_ctx/_show_confirm yok"
            )
            self.assertLess(
                min(defer_lines),
                min(ctx_lines),
                f"{class_name}.{func_name}: defer (satir {min(defer_lines)}) "
                f"ctx uretiminden (satir {min(ctx_lines)}) once olmali",
            )


if __name__ == "__main__":
    unittest.main()
