"""List and activate packaged apps from the current user's Windows Start menu."""

import re
from collections.abc import Iterator
from typing import Any

_PACKAGED_APP_ID = re.compile(r"[A-Za-z0-9._-]+![A-Za-z0-9._-]+")


def is_packaged_app_id(value: str) -> bool:
    return len(value) <= 128 and bool(_PACKAGED_APP_ID.fullmatch(value))


def _packaged_items() -> Iterator[tuple[str, Any]]:
    import pywintypes
    from win32com.client import Dispatch

    try:
        folder = Dispatch("Shell.Application").NameSpace("shell:AppsFolder")
        if folder is None:
            raise OSError("Der Windows-App-Ordner ist nicht verfügbar.")
        for item in folder.Items():
            app_id = item.Path
            if isinstance(app_id, str) and is_packaged_app_id(app_id):
                yield app_id, item
    except pywintypes.com_error as error:
        raise OSError("Windows-Apps konnten nicht aufgelistet werden.") from error


def installed_windows_apps() -> dict[str, str]:
    return {app_id: str(item.Name) for app_id, item in _packaged_items()}


def open_windows_app(app_id: str) -> None:
    if not is_packaged_app_id(app_id):
        raise ValueError("Ungültige Windows-App-ID.")
    for candidate, item in _packaged_items():
        if candidate == app_id:
            import pywintypes

            try:
                item.InvokeVerb()
            except pywintypes.com_error as error:
                raise OSError("Windows konnte die App nicht öffnen.") from error
            return
    raise FileNotFoundError("Die ausgewählte Windows-App ist nicht mehr verfügbar.")
