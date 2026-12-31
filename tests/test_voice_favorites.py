from unittest.mock import Mock

import pytest

from ki_sprachzentrale.commands import favorites


def test_resolves_exact_aliases_after_an_open_command(tmp_path):
    program = tmp_path / "test.exe"
    program.touch()
    entries = favorites.build_favorites(
        [("Musik, DJ Setup", str(tmp_path)), ("DJ Programm", str(program))]
    )
    assert favorites.match_favorite("Öffne  DJ Setup!", entries) == str(tmp_path)
    assert favorites.match_favorite("Starte DJ Programm", entries) == str(program)
    assert favorites.match_favorite("öffne DJ Setup und mehr", entries) is None
    assert favorites.match_favorite("ich öffne Musik", entries) is None


def test_duplicate_aliases_are_rejected_after_normalization():
    with pytest.raises(ValueError, match="mehrfach"):
        favorites.build_favorites(
            [("DJ Setup", "https://example.com"), ("DJ   SETUP!", "https://example.org")]
        )


@pytest.mark.parametrize(
    "target",
    [
        "file:///C:/test.exe",
        "https://user:pass@example.com",
        "https://example.com:invalid",
        "https://example.com/with space",
        "https://example.com/\\more",
        r"\\server\share",
    ],
)
def test_invalid_targets_are_rejected(target):
    with pytest.raises(ValueError):
        favorites.target_kind(target)


def test_opening_executable_passes_one_argument_without_a_shell(tmp_path, monkeypatch):
    file = tmp_path / "Programm mit Leerzeichen.exe"
    file.touch()
    open_process = Mock()
    monkeypatch.setattr(favorites.subprocess, "Popen", open_process)
    favorites.launch_favorite(str(file))
    open_process.assert_called_once_with([str(file)], cwd=str(tmp_path))
