"""NEXT-A2 (E5-A2/B8): Kaydet [disabled] ipucu + cevrimdisi yonlendirme satiri.

- Setup gorunumleri Kaydet butonu disabled basladiginda bunun nedenini
  ortak `setup.common.save_hint` anahtariyla embed govdesinde soyler.
- Tur demo embed'i gecikme olculemiyorsa durumun yaninda "ne yapmaliyim /
  kime soylemeliyim" yonlendirmesini (`tour.demo_offline_hint`) basar;
  olculen yolda ipucu gorunmez.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

import discord

from core import onboarding as ob
from core.i18n import t
from Commands.administration.setup import (
    TicketSetupView,
    VoiceSetupView,
    LevelSetupView,
    SuggestionSetupView,
    AutoModSetupView,
    WelcomeSetupView,
    with_save_hint,
)


def _fake_bot():
    return MagicMock()


class TestSaveHintKey(unittest.TestCase):
    def test_key_exists_all_languages(self):
        for loc in ("tr", "en", "de"):
            self.assertNotEqual(t("setup.common.save_hint", loc), "setup.common.save_hint")
            self.assertIn("Kaydet", t("setup.common.save_hint", "tr")) if loc == "tr" else None

    def test_with_save_hint_appends_once(self):
        embed = discord.Embed(title="x", description="govde")
        with_save_hint(embed, "tr")
        with_save_hint(embed, "tr")  # ikinci cagri ciftlememeli
        self.assertTrue(embed.description.startswith("govde"))
        self.assertEqual(embed.description.count(t("setup.common.save_hint", "tr")), 1)

    def test_with_save_hint_empty_description(self):
        embed = discord.Embed(title="x")
        with_save_hint(embed, "en")
        self.assertEqual(embed.description, t("setup.common.save_hint", "en"))


class TestSaveHintInSetupEmbeds(unittest.TestCase):
    def test_welcome_build_embed_has_hint_until_dirty(self):
        view = WelcomeSetupView(_fake_bot(), loc="tr")
        self.assertIn(t("setup.common.save_hint", "tr"), view.build_embed().description)
        view.dirty = True
        self.assertNotIn(t("setup.common.save_hint", "tr"), view.build_embed().description)

    def test_save_buttons_start_disabled(self):
        # Ipucunun varlik nedeni: Kaydet gercekten disabled basliyor.
        for cls in (TicketSetupView, VoiceSetupView, LevelSetupView,
                    SuggestionSetupView, AutoModSetupView, WelcomeSetupView):
            view = cls(_fake_bot(), loc="tr")
            save_btns = [c for c in view.children
                         if isinstance(c, discord.ui.Button) and c.label == t("setup.common.save", "tr")]
            self.assertEqual(len(save_btns), 1, cls.__name__)
            self.assertTrue(save_btns[0].disabled, cls.__name__)


class TestTourOfflineHint(unittest.TestCase):
    def _embed_text(self, embed):
        parts = [embed.description or ""]
        parts += [f"{f.name} {f.value}" for f in embed.fields]
        return "\n".join(parts)

    def test_unmeasured_shows_offline_hint_tr(self):
        embed = ob.build_demo_embed("genel", bot=SimpleNamespace(latency=float("inf")))
        text = self._embed_text(embed)
        self.assertIn("ölçülemiyor", text)
        self.assertIn(t("tour.demo_offline_hint", "tr"), text)
        # "kime soylemeliyim" yonlendirmesi ipucunda olmali
        self.assertIn("sahibine", t("tour.demo_offline_hint", "tr"))

    def test_unmeasured_shows_offline_hint_en(self):
        embed = ob.build_demo_embed("genel", bot=SimpleNamespace(latency=float("nan")), locale="en")
        self.assertIn(t("tour.demo_offline_hint", "en"), self._embed_text(embed))

    def test_measured_no_offline_hint(self):
        embed = ob.build_demo_embed("genel", bot=SimpleNamespace(latency=0.042))
        text = self._embed_text(embed)
        self.assertIn("🟢 Çevrimiçi", text)
        self.assertNotIn(t("tour.demo_offline_hint", "tr"), text)

    def test_no_bot_no_hint_no_crash(self):
        embed = ob.build_demo_embed("genel", bot=None)
        self.assertIsNotNone(embed)
        self.assertNotIn(t("tour.demo_offline_hint", "tr"), self._embed_text(embed))


if __name__ == "__main__":
    unittest.main()
