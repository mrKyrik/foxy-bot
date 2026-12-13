"""FIX t_fd8f72ef: CommandTree.translator setter hatasi (surum uyumu).

discord.py 2.7.1'de (yerel + sunucu ayni) ``CommandTree.translator``
setter'siz property'dir; eski ``tree.translator = ...`` atamasi
``AttributeError: property 'translator' ... has no setter`` firlatirdi.
Dogru yol ``await tree.set_translator(...)``. ``main._attach_translator``
bu yolu + eski yuzey yedeklerini (attribute/private alan) dener.
Canli Discord/DB yok; sahte tree siniflari setter-siz yolu taklit eder.
"""
import asyncio
import inspect
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

from discord import app_commands  # noqa: E402

import main  # noqa: E402


def run(coro):
    return asyncio.run(coro)


class _SetterlessState:
    def __init__(self):
        self._translator = None


class SetterlessTree:
    """2.7.1 duzeni: translator setter-siz property + async set_translator."""

    def __init__(self):
        self._state = _SetterlessState()
        self.loaded = False

    @property
    def translator(self):
        return self._state._translator

    async def set_translator(self, translator):
        self.loaded = True
        self._state._translator = translator


class SyncSetterTree:
    """set_translator senkron dondurur (awaitable degil)."""

    def __init__(self):
        self.translator = None

    def set_translator(self, translator):
        self.translator = translator


class LegacyAttrTree:
    """set_translator yok; duz attribute atamasi calisir."""

    def __init__(self):
        self.translator = None


class PrivateStateTree:
    """set_translator yok, property setter-siz; _state._translator fallback."""

    def __init__(self):
        self._state = _SetterlessState()

    @property
    def translator(self):
        return self._state._translator


class PrivateAttrTree:
    """set_translator yok, property setter-siz; _translator fallback."""

    def __init__(self):
        self._translator = None

    @property
    def translator(self):
        return self._translator


class AddTranslatorTree:
    """set_translator yok; add_translator var (senkron)."""

    def __init__(self):
        self.translator = None

    def add_translator(self, translator):
        self.translator = translator


class HopelessTree:
    """Hicbir baglama yolu yok."""

    @property
    def translator(self):
        return None


class TestAttachTranslator(unittest.TestCase):
    def setUp(self):
        self.translator = main.KumihoTranslator()

    def test_original_bug_reproduced_on_setterless_property(self):
        # Eski kodun yaptigi dogrudan atama gercekten patliyordu.
        tree = SetterlessTree()
        with self.assertRaises(AttributeError):
            setattr(tree, "translator", self.translator)

    def test_setterless_tree_via_async_set_translator(self):
        tree = SetterlessTree()
        out = run(main._attach_translator(tree, self.translator))
        self.assertIs(out, self.translator)
        self.assertIs(tree.translator, self.translator)
        self.assertTrue(tree.loaded)

    def test_sync_set_translator_variant(self):
        tree = SyncSetterTree()
        run(main._attach_translator(tree, self.translator))
        self.assertIs(tree.translator, self.translator)

    def test_legacy_plain_attribute_fallback(self):
        tree = LegacyAttrTree()
        run(main._attach_translator(tree, self.translator))
        self.assertIs(tree.translator, self.translator)

    def test_private_state_fallback(self):
        tree = PrivateStateTree()
        run(main._attach_translator(tree, self.translator))
        self.assertIs(tree.translator, self.translator)

    def test_private_attr_fallback(self):
        tree = PrivateAttrTree()
        run(main._attach_translator(tree, self.translator))
        self.assertIs(tree.translator, self.translator)

    def test_add_translator_variant(self):
        tree = AddTranslatorTree()
        run(main._attach_translator(tree, self.translator))
        self.assertIs(tree.translator, self.translator)

    def test_hopeless_tree_raises(self):
        with self.assertRaises(AttributeError):
            run(main._attach_translator(HopelessTree(), self.translator))

    def test_real_command_tree_271(self):
        # Gercek discord.py CommandTree (setter-siz property) uzerinde
        # helper calisiyor ve translator gercekten baglaniyor.
        prop = app_commands.CommandTree.__dict__.get("translator")
        if isinstance(prop, property):
            self.assertIsNone(prop.fset)
        state = SimpleNamespace(_command_tree=None, _translator=None)
        client = SimpleNamespace(http=object(), _connection=state)
        tree = app_commands.CommandTree(client=client)
        self.assertIsNone(tree.translator)
        run(main._attach_translator(tree, self.translator))
        self.assertIs(tree.translator, self.translator)

    def test_setup_hook_uses_helper_before_sync(self):
        src = inspect.getsource(main.KumihoBot.setup_hook)
        self.assertIn("_attach_translator", src)
        self.assertNotIn("self.tree.translator =", src)
        self.assertLess(src.index("_attach_translator"), src.index("tree.sync"))


if __name__ == "__main__":
    unittest.main()
