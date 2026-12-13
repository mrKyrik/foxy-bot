"""UX-SIM1 snapshot ureteci testleri (Harness v2 guncellemesi).

Generator gercekten calistirilir (subprocess: `python
docs/night-shift/ux-sim/snapshot.py`), uc SURFACE dosyasi urettigi,
tum bolumlerin bulundugu ve kaynak ic adinin kod baglamina sizmadigi
dogrulanir. V2 politikalarina ek olarak Harness v3 (EVALUATION-R2
E2-6..E2-9, E2-18): sonuc fixture'i yalniz TAM nitelikli adla eslesir
(ilk-token fallback yok; alt-komut el-fixture'i yoksa satir basilmaz),
cog sablonu denylist'li ve notr metinli, modpanelde warn akisi +
akis-bazli onay ozetleri, giveawaypanel/Welcome modal render'lari,
slash satirinda Choice/describe + opsiyonel notu. Harness v4
(EVALUATION-R3 E3-12..E3-17): form olustur/wallet deposit/market buy/
giveawaypanel/room-setup el-fixture'lari, rank kalan-XP metni,
warns/modlogs alias kanonik paylasimi, ModUndoView + AutoMod
saved_body_base + latency-unmeasured render'lari, channel_store her
render basinda temizligi. Harness v5 (EVALUATION-R4 E4-19..E4-22):
leveling rol-hiyerarsi hata dali (above_bot_*), modpanel confirm
bayraklarinin urun gercegi (moderation.py:2269/2312/2344/2383/2443/
2540), level reward_remove + form sil/mesaj kapanislari ve
form_create/form_delete/form_send_message kisayol fixture'lari.
Harness v6 (EVALUATION-R5 E5-C1..C8): daily urun metinleri + gunluk
olcekli cooldown ornegi, ikinci ornek uye/rol (mert/4004), timeout
undo render, suggest 4 kapanisi, room-setup kapanisi + EN/DE hub
literali, econpanel ic akisi, wallet slash prefix fallback, setup
durum ozeti kayit-sonrasi hali.

TR hizli kontrol: SURFACE-en.md'de Turkce cumle/kelime iceren satirlar
(BILINEN istisnalar haric) uyari olarak raporlanir — bu bir FAIL degildir;
liste walkthrough'a gercek yuzey bulgusu olarak tasinir.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
UXSIM_DIR = REPO_ROOT / "docs" / "night-shift" / "ux-sim"
SNAPSHOT_PY = UXSIM_DIR / "snapshot.py"

LOCALES = ("tr", "en", "de")

# Snapshot'in KOD baglamina (backtick ici / citli blok) hicbir sekilde
# sizmemesi gereken ic adlar (sinif adlari, *.py dosya yollari). V2
# politikasi: scrub yalniz kod baglamina uygulanir; duz metindeki
# baslik/etiketler (ornegin setup secenegi "AutoMod") oldugu gibi kalir
# cunku kullanici Discord'da aynisini gorur. Uretici kod baglamindakileri
# yer tutucuyla degistirir; bu test regresyonu yakalar.
INTERNAL_TOKENS = (
    "MyHelp",
    "HelpPagesView",
    "HelpTourView",
    "KumihoBot",
    "ModerationEvents",
    "OnboardingEvents",
    "VoiceEvents",
    "ServerEvents",
    "InviteEvents",
    "ApplicationEvents",
    "OfflineForms",
    "snapshot.py",
    "fixtures.py",
)


def _load_snapshot_module():
    spec = importlib.util.spec_from_file_location("uxsim_snapshot", SNAPSHOT_PY)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("uxsim_snapshot", module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def generated():
    """Generator'i bir kez calistirir; uc SURFACE dosyasini dondurur."""
    assert SNAPSHOT_PY.is_file(), f"snapshot ureteci bulunamadi: {SNAPSHOT_PY}"
    proc = subprocess.run(
        [sys.executable, str(SNAPSHOT_PY)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert proc.returncode == 0, (
        f"snapshot.py {proc.returncode} ile cikti\nSTDOUT:\n{proc.stdout[-4000:]}"
        f"\nSTDERR:\n{proc.stderr[-4000:]}"
    )
    paths = {loc: UXSIM_DIR / f"SURFACE-{loc}.md" for loc in LOCALES}
    for loc, path in paths.items():
        assert path.is_file(), f"uretilemedi: {path}"
        assert path.stat().st_size > 50_000, f"cok kucuk cikti ({loc}): {path.stat().st_size}"
    return paths


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _load_fixtures_module():
    spec = importlib.util.spec_from_file_location(
        "uxsim_fixtures", UXSIM_DIR / "fixtures.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("uxsim_fixtures", module)
    spec.loader.exec_module(module)
    return module


def _command_sections(text: str, qname: str) -> list[str]:
    """`f.<qname>` baslikli tum bolumler (sonraki ####/### basligina dek)."""
    out: list[str] = []
    for m in re.finditer(rf"^#### `f\.{re.escape(qname)}`\s*$", text, re.M):
        rest = text[m.end() :]
        nxt = re.search(r"^#{2,4} ", rest, re.M)
        out.append(rest[: nxt.start()] if nxt else rest)
    return out


def _code_context(text: str) -> str:
    """Backtick-ici parcalar + citli kod bloklarindaki satirlar."""
    spans: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            spans.append(line)
            continue
        spans += re.findall(r"`+[^`]*`+", line)
    return "\n".join(spans)


# ---------------------------------------------------------------------------
# Uretim + bolum varligi
# ---------------------------------------------------------------------------


def test_generator_produces_three_surfaces(generated):
    assert set(generated) == {"tr", "en", "de"}
    for path in generated.values():
        assert path.name.startswith("SURFACE-")


def test_all_sections_present_each_locale(generated):
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        for key in ("help", "tour", "commands", "panels", "errors", "language"):
            heading = snap.STRINGS[loc][key]
            assert f"## {heading}" in text, f"{loc}: bolum basligi yok: {heading!r}"


def test_core_surfaces_rendered_each_locale(generated):
    # Her locale'de yardim / tur / komut / panel / hata / dil yuzeylerinden
    # en az birer gercek render isareti bulunmali.
    for loc in LOCALES:
        text = _read(generated[loc])
        assert "f.help" in text, loc
        assert "/ping" in text, loc  # tur demo adimi
        assert "kick" in text and "/kick" in text, loc  # komut listesi + slash
        assert "/modpanel" in text, loc  # moderasyon paneli girisi
        assert "/setup" in text or "setup" in text, loc
        assert "/language" in text, loc  # dil akisi


# ---------------------------------------------------------------------------
# Kaynak sizinti korumasi
# ---------------------------------------------------------------------------


def test_no_source_identifiers_in_code_context(generated):
    # V2: ic adlar yalniz kod baglaminda yasak; duz metindeki gercek
    # etiketler (AutoMod secenegi, cog basliklari) oldugu gibi kalir.
    for loc in LOCALES:
        text = _read(generated[loc])
        code = _code_context(text)
        for token in INTERNAL_TOKENS:
            assert token not in code, f"{loc}: ic ad kod baglamina sizdi: {token}"
        assert ".py" not in code, f"{loc}: .py dosya yolu kod baglamina sizdi"


def test_unavailable_placeholder_absent(generated):
    """Hicbir bolum 'render edilemedi' yer tutucusuyla sessizce gecismemeli."""
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        assert snap.STRINGS[loc]["unavailable"] not in text, loc


# ---------------------------------------------------------------------------
# Harness v2 davranislari (notlar 1-6)
# ---------------------------------------------------------------------------


def test_scrub_only_in_code_context():
    """Unit: scrub duz metne dokunmaz, backtick/cit ici gizler."""
    snap = _load_snapshot_module()
    lines = [
        "AutoMod secenegi ve MyHelp basligi duz metinde kalir",
        "Kod: `MyHelp` ve `foo.py` gizlenir",
        "```",
        "ICERIDE MyHelp ve bar.py gizlenir",
        "```",
        "Cikis bolumu MyHelp ile kalir",
    ]
    out, count = snap.scrub_lines(lines, "en", ["MyHelp"])
    assert "AutoMod" in out[0] and "MyHelp" in out[0]
    assert "MyHelp" not in out[1] and ".py" not in out[1]
    assert "MyHelp" not in out[3] and ".py" not in out[3]
    assert "MyHelp" in out[5]
    assert count >= 4


# ---------------------------------------------------------------------------
# Harness v3 birim testleri (E2-6/E2-7): tam-ad esleme + denylist
# ---------------------------------------------------------------------------

PRIORITY_FIXTURES = (
    "form olustur",
    "wallet deposit",
    "market buy",
    "giveawaypanel",
    "room-setup",
    "giveaway end",
    "giveaway list",
    "leaderboard xp",
    "leaderboard voice",
    "wallet",
    "suggest channel",
    "suggest approve",
    "suggest consider",
    "suggest deny",
    "suggest send",
    "daily",
    "level reward_add",
    "level reward_remove",
    "form sil",
    "form mesaj",
    "form_create",
    "form_delete",
    "form_send_message",
    "kayit liste",
    "kayit uyarilar",
    "timeout untimeout",
    "yetki liste",
    "log set",
)


def test_result_example_exact_name_only():
    """Ilk-token fallback yok: alt-komut el-fixture'siz satir basilmaz."""
    fx = _load_fixtures_module()
    end_tr = fx.result_example("tr", "giveaway end")
    blob = "\n".join(end_tr)
    assert "Kazanan" in blob, end_tr
    assert "başlatıldı" not in blob, end_tr
    # el-fixture olmayan alt-komutlar bos doner (yanlis komut ornegi yok)
    for qname in ("level channel_set", "giveaway bilinmeyen"):
        assert fx.result_example("tr", qname) == [], qname
        assert fx.result_example("en", qname) == [], qname
    # oncelikli set uc dilde de tam
    for loc in LOCALES:
        for key in PRIORITY_FIXTURES:
            assert key in fx.RESULT_EXAMPLES[loc], (loc, key)
    # wallet banka satiri icerir
    assert "Banka" in "\n".join(fx.result_example("tr", "wallet"))
    assert "Bank" in "\n".join(fx.result_example("en", "wallet"))
    # Harness v4 (E3-12): yeni el-fixture'lar icerik dogrulugu.
    form_tr = "\n".join(fx.result_example("tr", "form olustur"))
    assert "Form Oluşturuldu" in form_tr and "Soru Sayısı: 3" in form_tr
    assert "Yayın Kanalı: <#2002>" in form_tr, form_tr
    assert "bankanıza yatırıldı" in "\n".join(fx.result_example("tr", "wallet deposit"))
    assert "satın alındı" in "\n".join(fx.result_example("tr", "market buy"))
    assert "Çekiliş Başlat" in "\n".join(fx.result_example("tr", "giveawaypanel"))
    assert "Oda Oluştur" in "\n".join(fx.result_example("tr", "room-setup"))
    # rank: guncel kalan-XP metni (eski "XP 320/500" tek basina yok)
    assert "180 kaldı" in "\n".join(fx.result_example("tr", "rank"))
    assert "180 left" in "\n".join(fx.result_example("en", "rank"))
    assert "180 übrig" in "\n".join(fx.result_example("de", "rank"))
    # Harness v4 (E3-13): alias sayfalar kanonik fixture'i paylasir.
    for loc in LOCALES:
        assert fx.result_example(loc, "warns") == fx.result_example(loc, "kayit uyarilar")
        assert fx.result_example(loc, "modlogs") == fx.result_example(loc, "kayit liste")
        assert fx.result_example(loc, "oda-kurulum") == fx.result_example(loc, "room-setup")
    # Harness v5 (E4-20/E4-22): reward_remove kapanisi urun metniyle
    # (leveling.reward.removed_*), form sil/mesaj kapanislari ve
    # prefix kisayollarinin kanonik paylasimi (jenerik sablon yok).
    rr_tr = "\n".join(fx.result_example("tr", "level reward_remove"))
    assert "Rol Ödülü Kaldırıldı" in rr_tr and "silindi" in rr_tr, rr_tr
    assert "Role Reward Removed" in "\n".join(fx.result_example("en", "level reward_remove"))
    assert "Belohnungsrolle entfernt" in "\n".join(
        fx.result_example("de", "level reward_remove")
    )
    # reward_remove, reward_add ornegini kopyalamaz
    assert fx.result_example("tr", "level reward_remove") != fx.result_example(
        "tr", "level reward_add"
    )
    sil_tr = "\n".join(fx.result_example("tr", "form sil"))
    assert "Form Silindi" in sil_tr and "veritabanından kaldırıldı" in sil_tr, sil_tr
    assert "Form Deleted" in "\n".join(fx.result_example("en", "form sil"))
    assert "Formular gelöscht" in "\n".join(fx.result_example("de", "form sil"))
    mesaj_tr = "\n".join(fx.result_example("tr", "form mesaj"))
    assert "Form Mesajı Gönderildi" in mesaj_tr and "kanalına gönderildi" in mesaj_tr
    for loc in LOCALES:
        assert fx.result_example(loc, "form_create") == fx.result_example(loc, "form olustur")
        assert fx.result_example(loc, "form_delete") == fx.result_example(loc, "form sil")
        assert fx.result_example(loc, "form_send_message") == fx.result_example(
            loc, "form mesaj"
        )
        for qname in ("form_create", "form_delete", "form_send_message", "form sil"):
            blob = "\n".join(fx.result_example(loc, qname))
            assert "çalıştırıldı; sonuç gösterildi" not in blob, (loc, qname)
            assert "ran; the result was shown" not in blob, (loc, qname)
            assert "wurde ausgeführt; das Ergebnis wurde gezeigt" not in blob, (loc, qname)


    # Harness v6 (E5-C1/C4/C5): daily urun metni, suggest kapanislari,
    # room-setup kapanisi + EN/DE hub literali (TR literal EN/DE'de yok).
    assert "Bir sonraki ödül için yarın tekrar uğrayın" in "\n".join(
        fx.result_example("tr", "daily")
    )
    assert "Yarın tekrar gelin" not in "\n".join(fx.result_example("tr", "daily"))
    assert "Come back tomorrow for your next reward" in "\n".join(
        fx.result_example("en", "daily")
    )
    assert "Komm morgen für deine nächste Belohnung wieder" in "\n".join(
        fx.result_example("de", "daily")
    )
    for qname, needles in (
        ("suggest approve", ("Onaylandı", "Approved", "Genehmigt")),
        ("suggest consider", ("Değerlendiriliyor", "Under Consideration", "Wird erwogen")),
        ("suggest deny", ("Reddedildi", "Rejected", "Abgelehnt")),
        ("suggest send", ("Öneriniz Gönderildi", "Your Suggestion Was Sent", "Dein Vorschlag wurde gesendet")),
    ):
        for loc, needle in zip(LOCALES, needles):
            blob = "\n".join(fx.result_example(loc, qname))
            assert needle in blob, (loc, qname, needle, blob)
    rs_en = "\n".join(fx.result_example("en", "room-setup"))
    assert "Create Room" in rs_en and "Oda Oluştur" not in rs_en, rs_en
    assert "Custom setup complete" in rs_en, rs_en
    rs_de = "\n".join(fx.result_example("de", "room-setup"))
    assert "Raum erstellen" in rs_de and "Oda Oluştur" not in rs_de, rs_de
    assert "Benutzerdefinierte Einrichtung abgeschlossen" in rs_de, rs_de
    assert "Özel kurulum tamamlandı" in "\n".join(fx.result_example("tr", "room-setup"))
    # Harness v6 (E5-C2): ikinci ornek uye/rol fixture sunucusunda.
    srv = fx.make_example_server()
    assert srv.uye2.name == "mert" and srv.guild.get_member(srv.uye2.id) is srv.uye2
    assert srv.rol_uye2.id != srv.rol_uye.id
    assert srv.guild.get_role(srv.rol_uye2.id) is srv.rol_uye2


def test_result_templates_denylist_and_neutral():
    """Cog sablonu: liste/history/sorgu aileleri dislanir, metin notr."""
    fx = _load_fixtures_module()
    assert hasattr(fx, "_template_denylisted"), "denylist helper'i bekleniyor"
    for qname in (
        "yetki liste",
        "x list",
        "kayit uyarilar",
        "history",
        "modlogs",
        "level reward_list",
    ):
        assert fx._template_denylisted(qname), qname
    # hicbir sablon satiri "kaydedildi" iddiasi kurmaz
    for loc, kinds in fx.RESULT_TEMPLATES.items():
        for kind, rows in kinds.items():
            for row in rows:
                assert "kaydedildi" not in row, (loc, kind, row)
                assert "was saved" not in row.lower(), (loc, kind, row)
    # denylist komutlari yine de el-fixture'leriyle dogru ornegi gosterir
    liste = "\n".join(fx.result_example("tr", "yetki liste", "Permissions"))
    assert "Özel Komut Yetkileri" in liste
    assert "kaydedildi" not in liste


def test_slash_usage_choices_describe_and_optional_note():
    """Slash satiri: Choice degerleri + describe + (bos -> panel) notu."""
    snap = _load_snapshot_module()
    from types import SimpleNamespace

    param_form = SimpleNamespace(
        name="form_turu",
        required=True,
        description="Formun benzersiz ID'si",
        choices=[
            SimpleNamespace(name="Normal", value=1),
            SimpleNamespace(name="Log Only", value=2),
        ],
    )
    param_opt = SimpleNamespace(
        name="user", required=False, description="", choices=[]
    )
    app_cmd = SimpleNamespace(
        qualified_name="form olustur",
        name="olustur",
        parameters=[param_form, param_opt],
    )
    usage = snap._Snapshot._slash_usage(app_cmd, "tr")
    assert "<form_turu: Normal|Log Only>" in usage, usage
    assert "[user]" in usage, usage
    assert "boş" in usage, usage  # (boş -> panel/kullanım açılır) notu
    details = snap._Snapshot._slash_param_details(app_cmd, "tr")
    assert any("benzersiz ID" in row for row in details), details


def test_parent_path_headings_present(generated):
    """Alt-komut detay sayfalari parent yoluyla ayirt edilir."""
    for loc in LOCALES:
        text = _read(generated[loc])
        assert "#### `f.warn`" in text, loc
        assert "#### `f.log warn`" in text, loc
        assert "#### `f.db warn`" in text, loc
        assert "#### `f.log warn add`" in text, loc


def test_result_fixture_per_command(generated):
    """Statik sonuc fixture'lari (Harness v3: tam-ad esleme).

    v2'deki "her komuta fixture" (locale basina >=300) politikasi v3'te
    kaldirildi: alt-komut el-fixture'i yoksa satir basilmaz. Sayi
    ~151'e duser; canonical dogrulama asagidaki bolum testleridir.
    """
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        heading = snap.STRINGS[loc]["result_example"]
        count = text.count(heading)
        assert 100 <= count < 300, (loc, count)
        assert "`42 ms`" in text, loc  # ping fixture + tur demo
    # Canonical ornek kontrolu (E2-6/E2-7): giveaway end kazanan ornegi,
    # yetki liste "kaydedildi" GOSTERMEZ.
    tr = _read(generated["tr"])
    en = _read(generated["en"])
    end_tr = "\n".join(_command_sections(tr, "giveaway end"))
    assert "Kazanan(lar)" in end_tr, "tr giveaway end kazanan ornegi yok"
    end_en = "\n".join(_command_sections(en, "giveaway end"))
    assert "Winner(s)" in end_en, "en giveaway end kazanan ornegi yok"
    for loc_text in (tr, en):
        liste = "\n".join(_command_sections(loc_text, "yetki liste"))
        assert liste, "yetki liste bolumu yok"
        assert "kaydedildi" not in liste
        assert "logged to #mod-log" not in liste
    assert "Özel Komut Yetkileri" in "\n".join(_command_sections(tr, "yetki liste"))
    assert "Custom Command Permissions" in "\n".join(
        _command_sections(en, "yetki liste")
    )
    # leaderboard xp tablosu + wallet banka satiri
    assert "#1" in "\n".join(_command_sections(tr, "leaderboard xp"))
    assert "Banka" in "\n".join(_command_sections(tr, "wallet"))
    # timeout untimeout ters fixture degil
    untimeout_tr = "\n".join(_command_sections(tr, "timeout untimeout"))
    assert "kaldırıldı" in untimeout_tr
    assert "susturuldu" not in untimeout_tr


def test_panel_inner_flows_rendered(generated):
    """Modpanel + setup ic akislari render edilir; not dusmez (not 4)."""
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        assert S["panel_mod_sub"] in text, loc
        assert S["panel_giveaway_sub"] in text, loc
        assert S["panel_setup_sub"] in text, loc
        assert S["panel_sub_note"] not in text, loc
    # Gercek etiketler: EN setup secenegi scrub yememeli.
    assert "AutoMod" in _read(generated["en"]), "en AutoMod etiketi korunmali"


def test_panel_inner_flows_v3(generated):
    """Harness v3 panel icleri: warn akisi, akis-onay ozetleri, giveaway/

    welcome modallari, tur kapanisi, setup kayit ornekleri, slash
    Choice/describe (E2-8/E2-9/E2-18)."""
    expected = {
        "tr": {
            "warn_modal": "Uyarı - alex",
            "purge_summary": "mesaj toplu silinecek",
            "giveaway_modal_title": "Çekiliş Başlat",
            "giveaway_prize_field": "Ödül",
            "welcome_modal_label": "Özel karşılama metni",
            "tour_done": "Tur tamam",
        },
        "en": {
            "warn_modal": "Warn - alex",
            "purge_summary": "bulk-deleted",
            "giveaway_modal_title": "Start Giveaway",
            "giveaway_prize_field": "Prize",
            "welcome_modal_label": "Custom welcome text",
            "tour_done": "Tour complete",
        },
        "de": {
            "warn_modal": "Verwarnung - alex",
            "purge_summary": "massenweise gelöscht",
            "giveaway_modal_title": "Verlosung starten",
            "giveaway_prize_field": "Gewinn",
            "welcome_modal_label": "Eigener Begrüßungstext",
            "tour_done": "Tour fertig",
        },
    }
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        for key, needle in expected[loc].items():
            assert needle in text, (loc, key, needle)
        # setup kayit ornegi basligi + slash bos-notu gorunur
        assert S["panel_saved_example"] in text, loc
        assert S["slash_empty_note"] in text, loc
        assert S["panel_sub_note"] not in text, loc
    # slash Choice degerleri gercek yuzeyde (form_turu / seviye)
    en = _read(generated["en"])
    assert "form_turu:" in en and "Log Only" in en
    assert "seviye: Read|Write" in en
    tr = _read(generated["tr"])
    assert "form_turu:" in tr and "Yalnız Log" in tr
    # form_id describe'i E2-18: benzersiz ID bicimi yuzeyde
    assert "benzersiz ID" in tr


def test_harness_v4_panels_aliases_latency(generated):
    """Harness v4 (E3-13..E3-17): ModUndoView, AutoMod saved_body_base,
    latency-unmeasured dali, kanal kirlenmesi yoklugu, alias/rank."""
    snap = _load_snapshot_module()
    undo_needles = {"tr": "Geri Al", "en": "↩️ Undo", "de": "Rückgängig"}
    latency_needles = {"tr": "ölçülemiyor", "en": "unmeasured", "de": "nicht gemessen"}
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        assert "**undo**" in text, loc
        assert undo_needles[loc] in text, loc
        assert S["tour_latency_unmeasured"] in text, loc
        assert latency_needles[loc] in text, loc
        assert "`42 ms`" in text, loc
        assert "Whitelist" in text and "<@&4002>" in text, loc
        warns_sec = "\n".join(_command_sections(text, "warns"))
        assert warns_sec, loc
        g_head = f"### {S['panel_giveaway']}"
        idx = text.find(g_head)
        assert idx >= 0, loc
        giveaway_entry = text[idx : text.find("\n### ", idx + 1)]
        assert "Destek bileti paneli" not in giveaway_entry, loc
        assert S["panel_sub_note"] not in text, loc
    tr = _read(generated["tr"])
    assert "Log Kanalı:** <#2003>" in tr
    assert "Whitelist Rolü:** <@&4002>" in tr
    assert "180 kaldı" in "\n".join(_command_sections(tr, "rank"))
    form_tr = "\n".join(_command_sections(tr, "form olustur"))
    assert "Soru Sayısı" in form_tr and "Yayın Kanalı" in form_tr, form_tr[:400]
    assert "bankanıza yatırıldı" in "\n".join(_command_sections(tr, "wallet deposit"))
    assert "satın alındı" in "\n".join(_command_sections(tr, "market buy"))
    gp_tr = "\n".join(_command_sections(tr, "giveawaypanel"))
    assert "Çekiliş Başlat" in gp_tr
    assert "çalıştırıldı; sonuç gösterildi" not in gp_tr
    assert "Oda Oluştur" in "\n".join(_command_sections(tr, "room-setup"))
    en = _read(generated["en"])
    en_off = en.find(f"### {snap.STRINGS['en']['panel_giveaway']}")
    en_giveaway = en[en_off:]
    en_giveaway = en_giveaway[: en_giveaway.find("\n#### ")]
    assert "Start Giveaway" in en_giveaway, en_giveaway[:400]
    assert "Destek bileti" not in en_giveaway


def test_harness_v5_hierarchy_confirm_and_form_fixtures(generated):
    """Harness v5 (E4-19..E4-22): rol hiyerarsisi hata dali errors
    bolumunde; modpanel confirm bayraklari urun gercegiyle ayni
    (ban REVERSIBLE/undo, kick/softban/warn IRREVERSIBLE, timeout
    reversible, untimeout/unban jenerik, purge/nuke irreversible);
    form sil + kisayollar + reward_remove + giveaway end bolumlerinde
    dogru kapanis ornekleri, jenerik cog sablonu yok."""
    snap = _load_snapshot_module()
    generic_needles = {
        "tr": "çalıştırıldı; sonuç gösterildi",
        "en": "ran; the result was shown",
        "de": "wurde ausgeführt; das Ergebnis wurde gezeigt",
    }
    hier_needles = {
        "tr": ("Rol Botun Üstünde", "ödül kaydedilmedi"),
        "en": ("Role Above the Bot", "reward was not saved"),
        "de": ("Rolle über dem Bot", "wurde die Belohnung nicht gespeichert"),
    }
    expected_confirm = {
        "kick": "IRREV",
        "ban": "REV",
        "softban": "IRREV",
        "warn": "IRREV",
        "timeout": "REV",
        "untimeout": "GEN",
        "purge": "IRREV",
        "unban": "GEN",
        "nuke": "IRREV",
    }
    section_needles = {
        # qname -> locale -> kapanis isareti
        "form sil": {"tr": "Form Silindi", "en": "Form Deleted", "de": "Formular gelöscht"},
        "form_delete": {"tr": "Form Silindi", "en": "Form Deleted", "de": "Formular gelöscht"},
        "form_create": {"tr": "Form Oluşturuldu", "en": "Form Created", "de": "Formular erstellt"},
        "form_send_message": {
            "tr": "Form Mesajı Gönderildi",
            "en": "Form Message Sent",
            "de": "Formular-Nachricht gesendet",
        },
        "level reward_remove": {
            "tr": "Rol Ödülü Kaldırıldı",
            "en": "Role Reward Removed",
            "de": "Belohnungsrolle entfernt",
        },
        "giveaway end": {"tr": "Kazanan(lar)", "en": "Winner(s)", "de": "Gewinner"},
    }
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        # (1) Hiyerarsi hata dali errors bolumunde basiliyor (E4-19).
        errors_section = text.split(f"## {S['errors']}")[1].split(
            f"## {S['language']}"
        )[0]
        assert S["err_role_hierarchy"] in errors_section, loc
        title_needle, body_needle = hier_needles[loc]
        assert title_needle in errors_section, (loc, title_needle)
        assert body_needle in errors_section, (loc, body_needle)
        # (2) Confirm bayraklari: urun locale metinleriyle siniflanir.
        mod = json.loads((REPO_ROOT / "locales" / f"{loc}.json").read_text(encoding="utf-8"))["mod"]
        chunks = re.split(
            r"\n\*\*(kick|ban|softban|warn|timeout|untimeout|purge|unban|nuke|undo)\*\*\n",
            text,
        )
        got = {}
        for i in range(1, len(chunks) - 1, 2):
            name, body = chunks[i], chunks[i + 1]
            if mod["confirm_title"] in body:
                if mod["confirm_irreversible"] in body:
                    kind = "IRREV"
                elif mod["confirm_reversible"] in body:
                    kind = "REV"
                elif mod["confirm_generic"] in body:
                    kind = "GEN"
                else:  # pragma: no cover - savunma
                    kind = "?"
                got.setdefault(name, []).append(kind)
        assert got == {k: [v] for k, v in expected_confirm.items()}, (loc, got)
        # (3) Kapanis/kisayol bolumleri dogru ornek basar, sablon yok.
        for qname, needles in section_needles.items():
            secs = _command_sections(text, qname)
            assert secs, (loc, qname)
            blob = "\n".join(secs)
            assert needles[loc] in blob, (loc, qname, needles[loc])
            assert generic_needles[loc] not in blob, (loc, qname)


def test_errors_diversified(generated):
    """Hata ornekleri tek fixture komutuna bagli degil (not 6)."""
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        errors_section = text.split(f"## {S['errors']}")[1].split(
            f"## {S['language']}"
        )[0]
        for cmd in ("ban", "timeout", "daily", "warn"):
            assert f"f.help {cmd}" in errors_section, (loc, cmd)


def test_finite_latency(generated):
    """Sahte bot latency'si sonlu baslar: demo/ping 42 ms gosterir (not 5)."""
    for loc in LOCALES:
        text = _read(generated[loc])
        assert "`42 ms`" in text, loc
        assert "inf ms" not in text and "Infinity" not in text, loc


def test_harness_v6_backlog(generated):
    """Harness v6 (EVALUATION-R5 E5-C1..C8): daily metni + gunluk olcekli
    cooldown, ikinci ornek rol hiyerarsi hatasinda, timeout undo render,
    suggest kapanislari, room-setup kapanisi/hub, econpanel ic akisi,
    wallet slash [kullanici], setup durum ozeti kayit-sonrasi hali."""
    snap = _load_snapshot_module()
    generic_needles = {
        "tr": "çalıştırıldı; sonuç gösterildi",
        "en": "ran; the result was shown",
        "de": "wurde ausgeführt; das Ergebnis wurde gezeigt",
    }
    daily_needles = {
        "tr": "Bir sonraki ödül için yarın tekrar uğrayın",
        "en": "Come back tomorrow for your next reward",
        "de": "Komm morgen für deine nächste Belohnung wieder",
    }
    suggest_needles = {
        "suggest approve": {"tr": "Onaylandı", "en": "Approved", "de": "Genehmigt"},
        "suggest consider": {"tr": "Değerlendiriliyor", "en": "Under Consideration", "de": "Wird erwogen"},
        "suggest deny": {"tr": "Reddedildi", "en": "Rejected", "de": "Abgelehnt"},
        "suggest send": {"tr": "Öneriniz Gönderildi", "en": "Your Suggestion Was Sent", "de": "Dein Vorschlag wurde gesendet"},
    }
    room_close = {
        "tr": "Özel kurulum tamamlandı",
        "en": "Custom setup complete",
        "de": "Benutzerdefinierte Einrichtung abgeschlossen",
    }
    cooldown_bad = {"tr": "37 saniye", "en": "37 seconds", "de": "37 Sekunden"}
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        eco = json.loads((REPO_ROOT / "locales" / f"{loc}.json").read_text(encoding="utf-8"))["economy"]
        mod = json.loads((REPO_ROOT / "locales" / f"{loc}.json").read_text(encoding="utf-8"))["mod"]
        # (C1) daily bolumu urun metnini basar.
        daily_sec = "\n".join(_command_sections(text, "daily"))
        assert daily_needles[loc] in daily_sec, (loc, "daily")
        # (C1b) cooldown ornegi gunluk olcekli: 37-saniye metni yok.
        errors_section = text.split(f"## {S['errors']}")[1].split(f"## {S['language']}")[0]
        cd_parts = errors_section.split(S["err_cooldown"])
        assert len(cd_parts) > 1, loc
        cd_chunk = cd_parts[1].split("\n### ")[0]
        assert cooldown_bad[loc] not in cd_chunk, (loc, cd_chunk[:300])
        assert "720" in cd_chunk, (loc, cd_chunk[:300])  # 12 saat = 720 dakika
        # (C2) hiyerarsi hata dali ikinci ornek rolu (4004) basar.
        assert "<@&4004>" in errors_section, loc
        # (C4) suggest kapanislari dogru bolumde, jenerik sablon yok.
        for qname, needles in suggest_needles.items():
            secs = _command_sections(text, qname)
            assert secs, (loc, qname)
            blob = "\n".join(secs)
            assert needles[loc] in blob, (loc, qname)
            assert generic_needles[loc] not in blob, (loc, qname)
        # (C5) room-setup bolumunde kapanis satiri; EN/DE hub TR literali yok.
        rs_sec = "\n".join(_command_sections(text, "room-setup"))
        assert room_close[loc] in rs_sec, (loc, "room-setup")
        if loc == "en":
            assert "Create Room" in rs_sec and "Oda Oluştur" not in rs_sec
        if loc == "de":
            assert "Raum erstellen" in rs_sec and "Oda Oluştur" not in rs_sec
        # (C3) timeout undo render: kapanis basligi + Geri Al butonu varyantlari.
        assert "**timeout undo**" in text, loc
        assert mod["timeout_done_title"] in text, loc
        # (C6) econpanel ic akisi: Satin Al urun listesi basligi + urun secimi.
        assert S["panel_econ_sub"] in text, loc
        assert eco["panel_shop_choose"] in text, loc
        assert eco["panel_buy_confirm_title"] in text, loc
        # (C7) wallet slash satirinda [kullanici] parametresi.
        wallet_sec = "\n".join(_command_sections(text, "wallet"))
        assert "/wallet [kullanici]" in wallet_sec, (loc, wallet_sec[:400])
        # (C8) setup durum ozeti kayit-sonrasi hali etiketi basilir.
        assert S["panel_status_after"] in text, loc
        assert S["panel_sub_note"] not in text, loc


def test_slash_group_fallback_params_unit():
    """Unit (E5-C7): grup slash parametresi bosken prefix fallback'i basilir."""
    snap = _load_snapshot_module()
    from types import SimpleNamespace

    group_cmd = SimpleNamespace(
        qualified_name="wallet", name="wallet", parameters=[]
    )
    fallback = [
        SimpleNamespace(name="kullanici", required=False, description="", choices=[])
    ]
    usage = snap._Snapshot._slash_usage(group_cmd, "tr", fallback_params=fallback)
    assert "[kullanici]" in usage, usage
    assert "boş" in usage, usage


# ---------------------------------------------------------------------------
# TR hizli kontrol (uyari, fail degil)
# ---------------------------------------------------------------------------


def test_turkish_in_english_surface_is_warning_only(generated):
    snap = _load_snapshot_module()
    text = _read(generated["en"])
    hits = snap.find_turkish_lines(text)
    assert isinstance(hits, list)
    if hits:
        sample = "\n".join(f"  satir {ln}: {line[:160]}" for ln, line in hits[:40])
        warnings.warn(
            UserWarning(
                f"SURFACE-en.md icinde Turkce kalan {len(hits)} satir "
                f"(bilinen ozel adlar haric; ilk 40'i):\n{sample}"
            ),
            stacklevel=2,
        )
        print(
            f"\n[ux-sim TR uyari] SURFACE-en.md Turkce kalan satir sayisi: "
            f"{len(hits)} (ayrinti warning'de; walkthrough'a islenir)"
        )
