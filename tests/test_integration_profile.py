from types import SimpleNamespace

from ki_sprachzentrale.app import profile


def test_frozen_integration_profile_uses_its_own_data(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(profile, "sys", SimpleNamespace(frozen=True, executable=str(
        tmp_path / "Programs" / "KI-Sprachzentrale-Integration-Test" / "KI-Sprachzentrale-Test.exe"
    )))
    assert profile.profile_dir() == tmp_path / "KI-Sprachzentrale-Integration-Testdaten"


def test_existing_frozen_setup_keeps_old_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(profile, "sys", SimpleNamespace(frozen=True, executable=str(
        tmp_path / "Programs" / "KI-Sprachzentrale-Setup-Test" / "KI-Sprachzentrale-Test.exe"
    )))
    assert profile.profile_dir() == tmp_path / "KI-Sprachzentrale-Setup-Testdaten"


def test_frozen_ducking_profile_is_separate(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(profile, "sys", SimpleNamespace(frozen=True, executable=str(
        tmp_path / "Programs" / "KI-Sprachzentrale-Ducking-Test" / "KI-Sprachzentrale-Test.exe"
    )))
    assert profile.profile_dir() == tmp_path / "KI-Sprachzentrale-Ducking-Testdaten"


def test_frozen_laptop_profile_is_separate(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(profile, "sys", SimpleNamespace(frozen=True, executable=str(
        tmp_path / "Programs" / "KI-Sprachzentrale-Laptop-Test" / "KI-Sprachzentrale.exe"
    )))
    assert profile.profile_dir() == tmp_path / "KI-Sprachzentrale-Laptop-Testdaten"



def test_frozen_release_candidate_profile_is_separate(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(profile, "sys", SimpleNamespace(frozen=True, executable=str(
        tmp_path / "Programs" / "KI-Sprachzentrale-Release-Kandidat" / "KI-Sprachzentrale.exe"
    )))
    assert profile.profile_dir() == tmp_path / "KI-Sprachzentrale-RC-Daten"
