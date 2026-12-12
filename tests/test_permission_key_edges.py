"""core/checks.py ``_permission_key`` kenar dallari — pin testleri.

Kapsam: core/checks.py:100-110'un ``or`` zincirinin dallari (None,
root_parent tek-seviye secimi, qualified_name onceligi, name fallback,
ikisi de yoksa ``"unknown"``, bos/falsy string davranisi).

``tests/test_slash_economy.py:260-269``'daki temel kapsama (koke
normalizasyon: ``perk color -> perk``, ``root_parent=None`` ust seviye
ve ``None -> "unknown"``) burada tekrarlanmaz; yalniz onun acikta
biraktigi fallback/kenar dallari pinlenir.

Etki analizi (oncesi tarama): ``_permission_key``'in tek cagiranlari
``core/checks.py:121`` (``kumiho_check``) ve ``:136``
(``kumiho_app_check``); donen anahtar ``evaluate_kumiho_permissions``
icinde ``command_permissions`` sorgusuna verbatim gidiyor. Panel
(``web/api/main.py``) ve registry (``main.py`` ``bot_commands_registry``)
ayni kok-normalizasyonunu uygulamiyor; bu testler urun kodunu
degistirmez, yalniz mevcut davranisi pinler.
"""

import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core import checks as checks_module  # noqa: E402

pk = checks_module._permission_key


class TestNoneAndMissingAttrs(unittest.TestCase):
    def test_none_is_unknown(self):
        self.assertEqual(pk(None), "unknown")

    def test_bare_object_is_unknown(self):
        # root_parent / qualified_name / name hicbiri yok.
        self.assertEqual(pk(object()), "unknown")
        self.assertEqual(pk(SimpleNamespace()), "unknown")

    def test_missing_root_parent_attr_uses_command_itself(self):
        # root_parent attr'i hic yoksa getattr default None -> komutun kendisi.
        cmd = SimpleNamespace(qualified_name="farm", name="farm")
        self.assertEqual(pk(cmd), "farm")


class TestRootParentChain(unittest.TestCase):
    def test_falsy_root_parent_falls_back_to_command(self):
        # ``getattr(..., "root_parent", None) or command``: bos string,
        # False ve 0 da "yok" sayilir; komutun kendi adi kullanilir.
        for falsy in ("", False, 0):
            with self.subTest(root_parent=repr(falsy)):
                cmd = SimpleNamespace(
                    qualified_name="farm", name="farm", root_parent=falsy
                )
                self.assertEqual(pk(cmd), "farm")

    def test_only_one_level_of_root_parent_is_followed(self):
        # Zincir YURUNMEZ: leaf -> mid secilir, mid.root_parent (grand)
        # dikkate alinmaz. Kok anahtar mid'in qualified_name'idir.
        grand = SimpleNamespace(qualified_name="grand", name="grand")
        mid = SimpleNamespace(
            qualified_name="mid", name="midname", root_parent=grand
        )
        leaf = SimpleNamespace(
            qualified_name="mid leaf", name="leaf", root_parent=mid
        )
        self.assertEqual(pk(leaf), "mid")

    def test_root_without_names_ignores_grandroot_and_child(self):
        # mid'in adi yoksa grand'a cikilmaz ve leaf'in adlari sayilmaz.
        grand = SimpleNamespace(qualified_name="grand", name="grand")
        mid = SimpleNamespace(root_parent=grand)
        leaf = SimpleNamespace(
            qualified_name="mid leaf", name="leaf", root_parent=mid
        )
        self.assertEqual(pk(leaf), "unknown")

    def test_root_name_fallback_ignores_child_name(self):
        root = SimpleNamespace(name="rootname")
        child = SimpleNamespace(
            qualified_name="root child", name="childname", root_parent=root
        )
        self.assertEqual(pk(child), "rootname")

    def test_root_empty_qualified_falls_back_to_root_name_not_child(self):
        root = SimpleNamespace(qualified_name="", name="rootname")
        child = SimpleNamespace(
            qualified_name="root child", name="childname", root_parent=root
        )
        self.assertEqual(pk(child), "rootname")

    def test_truthy_empty_root_is_unknown_despite_child_names(self):
        root = SimpleNamespace()
        child = SimpleNamespace(
            qualified_name="root child", name="childname", root_parent=root
        )
        self.assertEqual(pk(child), "unknown")


class TestQualifiedNamePriorityAndNameFallback(unittest.TestCase):
    def test_qualified_name_wins_over_name(self):
        # Ikisi de farkli truthy ise qualified_name oncelikli (mevcut
        # testte ikisi de ayni degeri tasiyordu; burada ayrisirlar).
        cmd = SimpleNamespace(qualified_name="qn-value", name="name-value")
        self.assertEqual(pk(cmd), "qn-value")

    def test_qualified_name_priority_via_root_parent(self):
        root = SimpleNamespace(qualified_name="root-qn", name="root-name")
        child = SimpleNamespace(
            qualified_name="root-qn child", name="child", root_parent=root
        )
        self.assertEqual(pk(child), "root-qn")

    def test_missing_qualified_name_falls_back_to_name(self):
        self.assertEqual(pk(SimpleNamespace(name="only-name")), "only-name")

    def test_none_qualified_name_falls_back_to_name(self):
        cmd = SimpleNamespace(qualified_name=None, name="only-name")
        self.assertEqual(pk(cmd), "only-name")

    def test_empty_qualified_name_falls_back_to_name(self):
        cmd = SimpleNamespace(qualified_name="", name="only-name")
        self.assertEqual(pk(cmd), "only-name")

    def test_other_falsy_qualified_name_falls_back_to_name(self):
        for falsy in (0, False):
            with self.subTest(qualified_name=repr(falsy)):
                cmd = SimpleNamespace(qualified_name=falsy, name="only-name")
                self.assertEqual(pk(cmd), "only-name")

    def test_whitespace_qualified_name_is_truthy_and_returned_verbatim(self):
        # Strip/normalizasyon yok: " " truthy oldugu icin aynen doner.
        cmd = SimpleNamespace(qualified_name=" ", name="only-name")
        self.assertEqual(pk(cmd), " ")

    def test_truthy_non_string_qualified_name_returned_as_is(self):
        # str() coercion yok; deger oldugu gibi doner.
        cmd = SimpleNamespace(qualified_name=123, name="only-name")
        self.assertEqual(pk(cmd), 123)


class TestNeitherNameAndEmptyStringBranches(unittest.TestCase):
    def test_neither_attr_present_is_unknown(self):
        self.assertEqual(pk(SimpleNamespace()), "unknown")

    def test_empty_qualified_and_missing_name_is_unknown(self):
        # "" or getattr(..., "name", "unknown") -> default devreye girer.
        self.assertEqual(pk(SimpleNamespace(qualified_name="")), "unknown")

    def test_none_qualified_and_missing_name_is_unknown(self):
        self.assertEqual(pk(SimpleNamespace(qualified_name=None)), "unknown")

    def test_both_empty_strings_return_empty_string(self):
        # PIN (surpriz davranis): name attr'i VAR ve "" ise getattr
        # default'u calismaz; "" or "" == "" doner, "unknown" DEGIL.
        cmd = SimpleNamespace(qualified_name="", name="")
        self.assertEqual(pk(cmd), "")

    def test_missing_qualified_and_empty_name_returns_empty_string(self):
        self.assertEqual(pk(SimpleNamespace(name="")), "")

    def test_both_none_names_return_none(self):
        # PIN (surpriz davranis): name attr'i VAR ve None ise None doner;
        # -> str imzasi tum dallarda str garanti etmez.
        cmd = SimpleNamespace(qualified_name=None, name=None)
        self.assertIsNone(pk(cmd))

    def test_missing_qualified_and_none_name_returns_none(self):
        self.assertIsNone(pk(SimpleNamespace(name=None)))

    def test_empty_qualified_and_whitespace_name_returned_verbatim(self):
        cmd = SimpleNamespace(qualified_name="", name=" ")
        self.assertEqual(pk(cmd), " ")


if __name__ == "__main__":
    unittest.main()
