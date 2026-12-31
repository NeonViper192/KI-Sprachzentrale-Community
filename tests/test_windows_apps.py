from unittest.mock import Mock

import pytest

from ki_sprachzentrale.commands import favorites, windows_apps

_APP_ID = "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"


def test_only_packaged_app_identifiers_are_accepted():
    target = f"app:{_APP_ID}"
    assert favorites.target_kind(target) == "app"
    with pytest.raises(ValueError):
        favorites.target_kind("app:..\\cmd.exe /c start")
    with pytest.raises(ValueError):
        favorites.target_kind("shell:AppsFolder\\whatever")


def test_uses_exact_app_id_for_launch(monkeypatch):
    launch = Mock()
    monkeypatch.setattr(favorites, "open_windows_app", launch)
    favorites.launch_favorite(f"app:{_APP_ID}")
    launch.assert_called_once_with(_APP_ID)


def test_displays_friendly_name_and_refuses_a_missing_app(monkeypatch):
    item = Mock(Name="Rechner")
    monkeypatch.setattr(windows_apps, "_packaged_items", lambda: iter([(_APP_ID, item)]))
    assert windows_apps.installed_windows_apps() == {_APP_ID: "Rechner"}
    with pytest.raises(FileNotFoundError):
        windows_apps.open_windows_app("Microsoft.Other_8wekyb3d8bbwe!App")
    item.InvokeVerb.assert_not_called()
