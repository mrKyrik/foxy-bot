"""E24: /form olustur|sil|mesaj parameter descriptions and form_turu choice
names must be locale_str (no EN literal leak); keys exist in all 3 languages.
No connection to Discord; the cog is loaded onto a Bot and the slash tree
is inspected.
"""
import asyncio
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

from Commands.forms import FormsCog  # noqa: E402
from core.i18n import has_key  # noqa: E402

EXPECTED_DESCRIBE_KEYS = {
    "olustur": {
        "form_id", "baslik", "form_turu",
        "soru_1", "soru_2", "soru_3", "soru_4", "soru_5",
        "hedef_kanal", "hedef_roller", "yayin_kanali",
    },
    "sil": {"form_id"},
    "mesaj": {"form_id"},
}
EXPECTED_CHOICE_KEYS = {
    "forms.create.type_log_only": 1,
    "forms.create.type_role": 2,
    "forms.create.type_auto_publish": 4,
}


def _key_of(value):
    """If a LocaleStr, .key; if the translator resolved it, the plain key text; otherwise None."""
    key = getattr(value, "key", None)
    if key:
        return key
    return value if isinstance(value, str) else None


def _load_form_subcommands():
    async def _build():
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        try:
            await bot.add_cog(FormsCog(bot))
            for cmd in bot.tree.get_commands():
                if cmd.name == "form":
                    return {sub.name: sub for sub in cmd.commands}
            return {}
        finally:
            await bot.close()

    return asyncio.run(_build())


class TestFormsDescribeLocaleStr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subs = _load_form_subcommands()

    def test_describe_keys_are_locale_str(self):
        for sub_name, params in EXPECTED_DESCRIBE_KEYS.items():
            self.assertIn(sub_name, self.subs, sub_name)
            by_name = {p.name: p for p in self.subs[sub_name].parameters}
            for pname in params:
                self.assertIn(pname, by_name, f"{sub_name}.{pname}")
                desc = by_name[pname].description
                key = _key_of(desc)
                self.assertTrue(key, f"{sub_name}.{pname} describe is not a locale_str: {desc!r}")
                self.assertTrue(key.startswith("forms.create.param_"), key)
                for loc in ("en", "tr", "de"):
                    self.assertTrue(has_key(key, loc), f"{key} missing: {loc}")

    def test_form_turu_choices_are_locale_str(self):
        by_name = {p.name: p for p in self.subs["olustur"].parameters}
        choices = {_key_of(c.name): c.value
                   for c in by_name["form_turu"].choices}
        self.assertEqual(choices, EXPECTED_CHOICE_KEYS)
        for key in EXPECTED_CHOICE_KEYS:
            for loc in ("en", "tr", "de"):
                self.assertTrue(has_key(key, loc), f"{key} missing: {loc}")


if __name__ == "__main__":
    unittest.main()
