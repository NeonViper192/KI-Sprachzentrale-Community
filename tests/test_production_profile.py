import sys
from pathlib import Path

from ki_sprachzentrale.app.profile import profile_dir


def test_windows_profile_is_explicit(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(Path("KI-Sprachzentrale-Windows") / "KI-Sprachzentrale.exe"))
    assert profile_dir() == tmp_path / "KI-Sprachzentrale-Produktiv-Daten"


def test_rc_profile_remains_separate(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(Path("KI-Sprachzentrale-Release-Kandidat") / "KI-Sprachzentrale.exe"))
    assert profile_dir() == tmp_path / "KI-Sprachzentrale-RC-Daten"

def test_portable_design_profile_is_limited_to_dedicated_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    design = tmp_path / "KI-Sprachzentrale-Design-Testdaten"
    monkeypatch.setenv("KISZ_DESIGN_PROFILE", str(design))
    assert profile_dir() == design
    monkeypatch.setenv("KISZ_DESIGN_PROFILE", str(tmp_path / "other"))
    assert profile_dir() == tmp_path / "KI-Sprachzentrale-Entwicklung"


def test_design_override_cannot_redirect_frozen_production(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("KISZ_DESIGN_PROFILE", str(tmp_path / "KI-Sprachzentrale-Design-Testdaten"))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(Path("KI-Sprachzentrale-Windows") / "app.exe"))
    assert profile_dir() == tmp_path / "KI-Sprachzentrale-Produktiv-Daten"


def test_local_candidate_does_not_use_existing_design_data(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(Path("KI-Sprachzentrale-Lokal-Kandidat") / "app.exe"))
    assert profile_dir() == tmp_path / "KI-Sprachzentrale-Lokal-Kandidat-Daten"


def test_desktop_uses_separate_profile(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(Path("KI-Sprachzentrale-Desktop") / "app.exe"))
    assert profile_dir() == tmp_path / "KI-Sprachzentrale-Desktop-Daten"
