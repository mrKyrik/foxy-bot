"""UX-SIM1 snapshot ureteci testleri (Harness v2 guncellemesi).

Generator gercekten calistirilir (subprocess: `python
docs/night-shift/ux-sim/snapshot.py`), uc SURFACE dosyasi urettigi,
tum bolumlerin bulundugu ve kaynak ic adinin kod baglamina sizmadigi
dogrulanir. V2 politikalari (EVALUATION Harness v2 notlari 1-6):
parent yolu basliklari, scrub yalniz backtick/citli kod baglaminda,
her komuta statik sonuc fixture'i, modpanel+setup ic akislari, sonlu
latency, cesitlenmis hata ornekleri.

TR hizli kontrol: SURFACE-en.md'de Turkce cumle/kelime iceren satirlar
(BILINEN istisnalar haric) uyari olarak raporlanir — bu bir FAIL degildir;
liste walkthrough'a gercek yuzey bulgusu olarak tasinir.
"""

from __future__ import annotations

import importlib.util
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


def test_parent_path_headings_present(generated):
    """Alt-komut detay sayfalari parent yoluyla ayirt edilir."""
    for loc in LOCALES:
        text = _read(generated[loc])
        assert "#### `f.warn`" in text, loc
        assert "#### `f.log warn`" in text, loc
        assert "#### `f.db warn`" in text, loc
        assert "#### `f.log warn add`" in text, loc


def test_result_fixture_per_command(generated):
    """Her komut icin statik sonuc fixture'i bolumu var (not 3)."""
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        heading = snap.STRINGS[loc]["result_example"]
        assert text.count(heading) >= 300, (
            loc,
            text.count(heading),
        )
        assert "`42 ms`" in text, loc  # ping fixture + tur demo


def test_panel_inner_flows_rendered(generated):
    """Modpanel + setup ic akislari render edilir; not dusmez (not 4)."""
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        S = snap.STRINGS[loc]
        assert S["panel_mod_sub"] in text, loc
        assert S["panel_setup_sub"] in text, loc
        assert S["panel_sub_note"] not in text, loc
    # Gercek etiketler: EN setup secenegi scrub yememeli.
    assert "AutoMod" in _read(generated["en"]), "en AutoMod etiketi korunmali"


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
