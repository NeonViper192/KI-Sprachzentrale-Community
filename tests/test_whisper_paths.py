import os
from pathlib import Path

import pytest

from ki_sprachzentrale.audio.whisper_paths import (
    WhisperPaths,
    load_whisper_paths,
    save_whisper_paths,
    suggest_existing_paths,
)


def test_persists_paths_and_prefers_a_valid_environment_override(tmp_path: Path):
    executable = tmp_path / "whisper cli.exe"
    model = tmp_path / "modell.bin"
    override = tmp_path / "zweites modell.bin"
    for path in (executable, model, override):
        path.touch()
    root = tmp_path / "profil"
    paths = WhisperPaths(executable, model)
    save_whisper_paths(root, paths)

    assert load_whisper_paths(root, {}) == paths
    assert load_whisper_paths(root, {"KISZ_WHISPER_MODEL": str(override)}).model == override
    assert load_whisper_paths(root, {"KISZ_WHISPER_MODEL": "nicht-vorhanden.bin"}) == paths


def test_rejected_or_failed_save_preserves_previous_configuration(tmp_path: Path, monkeypatch):
    executable = tmp_path / "whisper.exe"
    model = tmp_path / "modell.bin"
    executable.touch()
    model.touch()
    paths = WhisperPaths(executable, model)
    save_whisper_paths(tmp_path, paths)

    with pytest.raises(ValueError):
        save_whisper_paths(tmp_path, WhisperPaths(executable, tmp_path / "falsch.txt"))

    def fail(_source, _destination):
        raise PermissionError("Testfehler")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(PermissionError):
        save_whisper_paths(tmp_path, paths)
    assert load_whisper_paths(tmp_path, {}) == paths


def test_loading_does_not_create_new_profile(tmp_path: Path):
    root = tmp_path / "profil"
    paths = load_whisper_paths(root, {})
    assert paths.executable == root / "whisper-cli.exe"
    assert not paths.valid()
    assert not root.exists()


def test_known_locations_are_suggested_without_scanning_or_saving(tmp_path: Path):
    root = tmp_path / "profile"
    home = tmp_path / "home"
    system = tmp_path / "system"
    exe = system / "KI-Sprachzentrale" / "Whisper" / "CUDA" / "Release" / "whisper-cli.exe"
    model = home / ".lmstudio" / "models" / "lmstudio-community" / "ggml-large-v3-turbo-q5_0.bin"
    exe.parent.mkdir(parents=True)
    model.parent.mkdir(parents=True)
    exe.touch()
    model.touch()
    current = load_whisper_paths(root, {})
    assert suggest_existing_paths(root, current, home=home, system_root=system) == WhisperPaths(exe, model)
    assert not root.exists()  # A suggestion does not become saved configuration.


def test_existing_choice_wins_and_unlisted_nested_model_is_ignored(tmp_path: Path):
    root = tmp_path / "profile"
    home = tmp_path / "home"
    exe = tmp_path / "chosen.exe"
    model = tmp_path / "chosen.bin"
    for path in (exe, model):
        path.touch()
    nested = home / ".lmstudio" / "models" / "lmstudio-community" / "other" / "ggml-other.bin"
    nested.parent.mkdir(parents=True)
    nested.touch()
    chosen = WhisperPaths(exe, model)
    assert suggest_existing_paths(root, chosen, home=home, system_root=tmp_path / "system") == chosen
    missing = WhisperPaths(tmp_path / "missing.exe", tmp_path / "missing.bin")
    assert suggest_existing_paths(root, missing, home=home, system_root=tmp_path / "system") == missing


@pytest.mark.parametrize("folder", ["KI-Sprachzentrale-Lokal-Kandidat-Daten", "KI-Sprachzentrale-Desktop-Daten"])
def test_local_candidate_suggests_existing_whisper_without_changing_profiles(tmp_path: Path, folder: str):
    executable = tmp_path / "whisper.exe"
    model = tmp_path / "model.bin"
    executable.touch()
    model.touch()
    previous = tmp_path / "KI-Sprachzentrale-Entwicklung"
    paths = WhisperPaths(executable, model)
    save_whisper_paths(previous, paths)
    candidate = tmp_path / folder
    current = load_whisper_paths(candidate, {})
    assert suggest_existing_paths(candidate, current, home=tmp_path, system_root=tmp_path) == paths
    assert not candidate.exists()
    assert load_whisper_paths(previous, {}) == paths
