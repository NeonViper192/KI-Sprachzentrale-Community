"""Resolve explicit voice aliases to user-configured Windows targets."""

import os
import re
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit

from ki_sprachzentrale.commands.windows_apps import is_packaged_app_id, open_windows_app


def normalize_alias(value: str) -> str:
    return " ".join(value.casefold().strip().rstrip(".!?").split())


def target_kind(target: str) -> str:
    """Check that the configured target is a website, folder or executable."""
    if not target or any(ord(char) < 32 or ord(char) == 127 for char in target):
        raise ValueError("Das Ziel ist leer oder enthält Steuerzeichen.")
    if target.startswith("app:"):
        if is_packaged_app_id(target.removeprefix("app:")):
            return "app"
        raise ValueError("Ungültige Windows-App-ID.")
    if target.startswith(("\\\\", "//")):
        raise ValueError("Bitte einen lokalen Pfad angeben.")
    path = Path(target)
    if path.is_absolute():
        if path.is_dir():
            return "folder"
        if path.suffix.casefold() == ".exe" and path.is_file():
            return "program"
        raise ValueError("Bitte einen vorhandenen Ordner oder eine vorhandene EXE angeben.")

    url = urlsplit(target)
    if (
        url.scheme in {"http", "https"}
        and url.hostname
        and url.username is None
        and url.password is None
        and not any(char.isspace() or char == "\\" for char in target)
    ):
        _ = url.port  # Reject malformed ports before passing the URL to a browser.
        return "website"
    raise ValueError("Bitte eine HTTP(S)-Adresse, einen Ordner oder eine EXE angeben.")


def build_favorites(rows: list[tuple[str, str]]) -> dict[str, str]:
    favorites: dict[str, str] = {}
    for aliases, target in rows:
        names = [normalize_alias(name) for name in aliases.split(",")]
        target = target.strip()
        if not aliases.strip() and not target:
            continue
        if not all(names):
            raise ValueError("Bitte für jede Zeile mindestens einen gesprochenen Namen angeben.")
        target_kind(target)
        for name in names:
            if name in favorites:
                raise ValueError(f'Der Name „{name}“ ist mehrfach vorhanden.')
            favorites[name] = target
    return favorites


def match_favorite(text: str, favorites: dict[str, str]) -> str | None:
    match = re.fullmatch(r"(?:öffne|oeffne|starte|zeige) (.+)", normalize_alias(text))
    return favorites.get(match[1]) if match else None


def launch_favorite(target: str) -> None:
    kind = target_kind(target)
    if kind == "website":
        if not webbrowser.open(target):
            raise OSError("Der Standardbrowser konnte nicht geöffnet werden.")
    elif kind == "app":
        open_windows_app(target.removeprefix("app:"))
    elif kind == "folder":
        os.startfile(target)
    else:
        subprocess.Popen([target], cwd=str(Path(target).parent))
