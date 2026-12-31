import os
from pathlib import Path

import pytest

from ki_sprachzentrale.dictation.drafts import save_draft


def test_saves_versions_and_preserves_line_breaks(tmp_path: Path):
    save_draft(tmp_path, "Älterer Entwurf")
    save_draft(tmp_path, "Abschnitt eins\nAbschnitt zwei")

    assert (tmp_path / "Aktueller-Entwurf.txt").read_bytes() == b"Abschnitt eins\nAbschnitt zwei"
    assert {file.read_text(encoding="utf-8") for file in tmp_path.glob("Entwurf-*.txt")} == {
        "Älterer Entwurf",
        "Abschnitt eins\nAbschnitt zwei",
    }


def test_failed_replace_preserves_latest_and_new_history(tmp_path: Path, monkeypatch):
    save_draft(tmp_path, "Gesicherter Stand")

    def fail(_source, _destination):
        raise PermissionError("Testfehler")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(PermissionError, match="Testfehler"):
        save_draft(tmp_path, "Neuer Stand")
    assert (tmp_path / "Aktueller-Entwurf.txt").read_text(
        encoding="utf-8"
    ) == "Gesicherter Stand"
    assert {file.read_text(encoding="utf-8") for file in tmp_path.glob("Entwurf-*.txt")} == {
        "Gesicherter Stand",
        "Neuer Stand",
    }
