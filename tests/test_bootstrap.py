import sys

import pytest

from ki_sprachzentrale import __version__
from ki_sprachzentrale.__main__ import main


def test_version_matches_project_metadata():
    import tomllib
    from pathlib import Path

    project = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    assert __version__ == project["project"]["version"]


def test_help_is_available_without_windows_dependencies(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert "--minimized" in capsys.readouterr().out


def test_launch_requires_windows(monkeypatch, capsys):
    monkeypatch.setattr(sys, "platform", "linux")
    assert main([]) == 1
    assert "benötigt Windows" in capsys.readouterr().err
