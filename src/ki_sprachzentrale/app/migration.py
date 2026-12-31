"""Copy an explicitly selected local profile to a new, verified staging folder."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
from pathlib import Path

PROFILE_FILES = ("audio_panel_settings.json", "whisper-paths.json")
PROFILE_DIRS = ("Langdiktate",)


def _is_link(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def _safe_path(path: Path) -> Path:
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        if (part.exists() or part.is_symlink()) and _is_link(part):
            raise ValueError("Verweise und Junctions sind als Migrationspfad unzulässig.")
    return path


def _files(source: Path):
    for name in PROFILE_FILES + PROFILE_DIRS:
        root = source / name
        if not root.exists() and not root.is_symlink():
            continue
        pending = [root]
        while pending:
            item = pending.pop()
            if _is_link(item):
                raise ValueError("Verweis in Quelldaten. Migration abgebrochen.")
            if item.is_dir():
                pending.extend(item.iterdir())
            elif item.is_file():
                yield item
            else:
                raise ValueError("Unbekannter Dateityp in Quelldaten.")


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stage_profile(source: Path, destination: Path) -> int:
    """Never modify the source or overwrite a destination. Keep partial copies on failure."""
    source = _safe_path(source)
    destination = _safe_path(destination)
    if not source.is_dir():
        raise ValueError("Quellprofil fehlt.")
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError("Quelle und Ziel müssen getrennt sein.")
    if destination.exists():
        raise FileExistsError("Ziel existiert bereits. Bitte einen neuen Ordner wählen.")
    files = list(_files(source))
    if not files:
        raise ValueError("Keine unterstützten Profildateien gefunden.")
    if not destination.parent.is_dir():
        raise ValueError("Übergeordneter Zielordner fehlt.")
    required = sum(path.stat().st_size for path in files)
    if shutil.disk_usage(destination.parent).free < required + 1024 * 1024:
        raise OSError("Zu wenig freier Speicherplatz.")
    destination.mkdir(exist_ok=False)
    manifest = []
    for path in files:
        relative = path.relative_to(source)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        before = _hash(path)
        with path.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        if _hash(target) != before or _hash(path) != before:
            raise OSError("Prüfsumme abweichend oder Quelldatei während der Kopie geändert.")
        manifest.append({"file": relative.as_posix(), "sha256": before})
    with (destination / "migration-manifest.json").open("x", encoding="utf-8") as stream:
        json.dump({"version": 1, "files": manifest}, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    return len(manifest)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lokale, geprüfte Profilkopie erstellen")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        count = stage_profile(args.source, args.destination)
    except (OSError, ValueError) as error:
        print(f"STATUS: FEHLER – {error}")
        print("Eine eventuell entstandene Teilkopie bleibt zur Prüfung erhalten.")
        return 1
    print(f"STATUS: OK – {count} Dateien SHA-256-geprüft.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
