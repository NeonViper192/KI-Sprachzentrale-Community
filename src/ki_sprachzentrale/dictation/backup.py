"""Explicit, verified exports of dictation data only."""

import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path

_CHUNK = 1024 * 1024


def _sources(root: Path):
    for path in sorted(root.glob("Entwurf-*.txt")):
        if path.is_file() and not path.is_symlink():
            yield path
    current = root / "Aktueller-Entwurf.txt"
    if current.is_file() and not current.is_symlink():
        yield current
    for name in ("Sitzungen", "Audio-Warteschlange"):
        directory = root / name
        if not directory.is_dir() or directory.is_symlink():
            continue
        for parent, directories, files in os.walk(directory, followlinks=False):
            directories[:] = sorted(d for d in directories if not (Path(parent) / d).is_symlink())
            for filename in sorted(files):
                path = Path(parent) / filename
                if (not path.is_symlink() and path.is_file()
                        and path.suffix.lower() in {".txt", ".jsonl", ".wav", ".partial"}):
                    yield path


def _publish(destination: Path, writer):
    """Publish a complete file without replacing an existing destination."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".partial", delete=False) as file:
            temporary = Path(file.name)
            writer(file)
            file.flush()
            os.fsync(file.fileno())
        if os.name == "nt":
            temporary.rename(destination)
        else:
            os.link(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def export_text(destination: Path, text: str) -> None:
    if not text.strip():
        raise ValueError("Der Editor ist leer.")
    _publish(destination, lambda file: file.write(text.encode("utf-8")))


def backup_dictation(root: Path, destination: Path) -> int:
    root = root.resolve()
    if destination.resolve().is_relative_to(root):
        raise ValueError("Bitte einen Sicherungsort außerhalb des Diktatarchivs wählen.")
    if not root.is_dir():
        raise FileNotFoundError("Kein Diktatarchiv vorhanden.")
    sources = list(_sources(root))
    if not sources:
        raise ValueError("Keine Diktatdaten zum Sichern vorhanden.")

    def write(file):
        manifest = {}
        with zipfile.ZipFile(file, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sources:
                name = path.relative_to(root).as_posix()
                before = path.stat()
                digest = hashlib.sha256()
                with path.open("rb") as source, archive.open(name, "w") as target:
                    while chunk := source.read(_CHUNK):
                        digest.update(chunk)
                        target.write(chunk)
                after = path.stat()
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise OSError("Eine Diktatdatei wurde während der Sicherung geändert.")
                manifest[name] = digest.hexdigest()
            archive.writestr("backup-manifest.json", json.dumps(
                {"version": 1, "sha256": manifest}, ensure_ascii=False, indent=2
            ))
        file.flush()
        file.seek(0)
        with zipfile.ZipFile(file) as archive:
            for name, expected in manifest.items():
                digest = hashlib.sha256()
                with archive.open(name) as source:
                    while chunk := source.read(_CHUNK):
                        digest.update(chunk)
                if digest.hexdigest() != expected:
                    raise OSError("Prüfsumme der Sicherung stimmt nicht.")

    _publish(destination, write)
    return len(sources)
