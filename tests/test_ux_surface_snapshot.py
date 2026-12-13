"""UX-SIM1 snapshot ureteci testleri.

Generator gercekten calistirilir (subprocess: `python
docs/night-shift/ux-sim/snapshot.py`), uc SURFACE dosyasi urettigi,
tum bolumlerin bulundugu ve kaynak ic adi (sinif adi / .py yolu)
sizmadigi dogrulanir.

TR hizli kontrol: SURFACE-en.md'de Turkce cumle/kelime iceren satirlar
(BILINEN istisnalar haric) uyari olarak raporlanir — bu bir FAIL degildir;
liste walkthrough'a gercek yuzey bulgusu olarak tasinir.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
UXSIM_DIR = REPO_ROOT / "docs" / "night-shift" / "ux-sim"
SNAPSHOT_PY = UXSIM_DIR / "snapshot.py"

LOCALES = ("tr", "en", "de")

# Snapshot'a hicbir sekilde sizmemesi gereken ic adlar (sinif adlari,
# *.py dosya yollari). Uretici bunlari yer tutucuyla degistirir; bu test
# regresyonu yakalar.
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


def test_no_source_identifiers_in_surfaces(generated):
    for loc in LOCALES:
        text = _read(generated[loc])
        for token in INTERNAL_TOKENS:
            assert token not in text, f"{loc}: ic ad sizdi: {token}"
        assert ".py" not in text, f"{loc}: .py dosya yolu sizdi"


def test_unavailable_placeholder_absent(generated):
    """Hicbir bolum 'render edilemedi' yer tutucusuyla sessizce gecismemeli."""
    snap = _load_snapshot_module()
    for loc in LOCALES:
        text = _read(generated[loc])
        assert snap.STRINGS[loc]["unavailable"] not in text, loc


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
