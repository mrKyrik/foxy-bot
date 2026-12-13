"""NEXT-A1 (E5-A1): log/db şalter yaprak yardım metinleri kabul değerlerini yazar.

`f.log mod channel <state>` imzasındaki placeholder tek başına hangi
tokenların kabul edildiğini söylemiyor; `_toggle_log` / `_toggle_db_log`
yalnız `on`/`off` kabul ediyor. Yaprak yardım sayfası bu notu basmalı
(3 dil, log + db kökleri). Discord yok; locale JSON düz okunur.
"""
import json
import os
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# settings.py + db_settings.py yaprakları (grup -> yapraklar), 23 yaprak.
LEAVES = [
    "app-accept", "app-create", "app-reject",
    "invite-create", "invite-use",
    "mod-channel", "mod-msg", "mod-role",
    "role-add", "role-remove",
    "server-emoji", "server-perm", "server-role", "server-update",
    "text-delete", "text-edit",
    "ticket-close", "ticket-create",
    "voice-join", "voice-stream", "voice-switch",
    "warn-add", "warn-remove",
]


def _cmd_help(lang, key):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
              encoding="utf-8") as fh:
        catalog = json.load(fh)
    entry = catalog.get("cmd", {}).get(key)
    return entry.get("help") if isinstance(entry, dict) else None


class TestLogDbToggleLeafHelpValues(unittest.TestCase):
    def test_every_leaf_help_states_accepted_values(self):
        self.assertEqual(len(LEAVES), 23)
        for lang in ("tr", "en", "de"):
            for root in ("log", "db"):
                for leaf in LEAVES:
                    key = f"{root}-{leaf}"
                    help_text = _cmd_help(lang, key)
                    self.assertIsInstance(help_text, str, f"{lang} {key}")
                    self.assertIn("`on`/`off`", help_text, f"{lang} {key}: {help_text!r}")


if __name__ == "__main__":
    unittest.main()
