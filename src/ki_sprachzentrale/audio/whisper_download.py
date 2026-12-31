"""Install the official CPU-only Windows Whisper distribution in the app profile."""

import hashlib
import shutil
import stat
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from ki_sprachzentrale.audio.model_download import _HttpsRedirect
from ki_sprachzentrale.audio.whisper_release_manifest import RELEASE_FILES

_RELEASE = "b4938"
_ARCHIVE = "whisper-bin-x64.zip"
_ARCHIVE_URL = f"https://github.com/ggml-org/whisper.cpp/releases/download/{_RELEASE}/{_ARCHIVE}"
_ARCHIVE_SHA256 = "c2a4b60edb11f7e11a9191ffb50929535527d4d91c9903dbe3e554583bbbc63d"
_ARCHIVE_SIZE = 8361840
_MAX_ARCHIVE = 64 * 1024**2
_MAX_EXTRACTED = 192 * 1024**2


def _download_archive(opener, target: Path, expected_digest: str, expected_size: int) -> None:
    digest = hashlib.sha256()
    size = 0
    deadline = time.monotonic() + 180
    with opener.open(_ARCHIVE_URL, timeout=20) as response, target.open("xb") as file:
        while chunk := response.read(1024**2):
            size += len(chunk)
            if size > expected_size or time.monotonic() >= deadline:
                raise ValueError("Der Whisper-Download hat die Zeit- oder Größengrenze überschritten.")
            digest.update(chunk)
            file.write(chunk)
    if size != expected_size or digest.hexdigest() != expected_digest:
        raise ValueError("Größe oder SHA-256 des Whisper-Archivs stimmt nicht.")


def _extract_archive(archive_path: Path, stage: Path) -> Path:
    with zipfile.ZipFile(archive_path) as archive:
        members = archive.infolist()
        if len(members) > 1024 or sum(entry.file_size for entry in members) > _MAX_EXTRACTED:
            raise ValueError("Whisper-Archiv überschreitet die Entpackgrenze.")
        for entry in members:
            name = PurePosixPath(entry.filename)
            if (
                name.is_absolute() or ".." in name.parts or "\\" in entry.filename
                or ":" in entry.filename or stat.S_ISLNK(entry.external_attr >> 16)
            ):
                raise ValueError("Whisper-Archiv enthält einen unzulässigen Pfad.")
        archive.extractall(stage)

    executables = list(stage.rglob("whisper-cli.exe"))
    if len(executables) != 1 or not executables[0].is_file():
        raise ValueError("Whisper-Archiv enthält keine eindeutige whisper-cli.exe.")
    return executables[0].relative_to(stage)


def _verify_runtime(folder: Path) -> None:
    if folder.is_symlink() or getattr(folder.lstat(), "st_file_attributes", 0) & 0x400:
        raise ValueError("Whisper-Ordner ist ein Verweis.")
    found = set()
    for path in folder.rglob("*"):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Whisper-Ordner enthält einen Verweis.")
        if path.is_file():
            name = path.relative_to(folder).as_posix()
            if name not in RELEASE_FILES:
                raise ValueError("Whisper-Ordner enthält unbekannte Dateien.")
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != RELEASE_FILES[name]:
                    raise ValueError("Whisper-Datei hat eine abweichende SHA-256-Prüfsumme.")
            found.add(name)
    if found != set(RELEASE_FILES):
        raise ValueError("Whisper-Ordner ist unvollständig.")


def download_whisper(root: Path) -> Path:
    folder = root / f"Whisper-CPU-{_RELEASE}"
    if folder.exists():
        _verify_runtime(folder)
        executables = list(folder.rglob("whisper-cli.exe"))
        if len(executables) == 1 and executables[0].is_file():
            return executables[0]
        raise FileExistsError(f"Vorhandener Whisper-Ordner bleibt erhalten: {folder}")

    root.mkdir(parents=True, exist_ok=True)
    opener = urllib.request.build_opener(_HttpsRedirect())
    digest, size = _ARCHIVE_SHA256, _ARCHIVE_SIZE
    if shutil.disk_usage(root).free < size + _MAX_EXTRACTED:
        raise OSError("Für Whisper ist nicht genug Speicherplatz frei.")
    with tempfile.TemporaryDirectory(prefix="whisper-download-", dir=root) as work:
        archive = Path(work) / _ARCHIVE
        stage = Path(work) / "runtime"
        _download_archive(opener, archive, digest, size)
        executable = _extract_archive(archive, stage)
        _verify_runtime(stage)
        stage.rename(folder)
    return folder / executable
