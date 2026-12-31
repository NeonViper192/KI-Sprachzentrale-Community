"""Install a verified public Whisper model after user consent."""

import hashlib
import os
import shutil
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

_SOURCE = "https://huggingface.co/ggerganov/whisper.cpp"
_CHUNK_BYTES = 1024**2


@dataclass(frozen=True)
class Model:
    filename: str
    size: int
    sha256: str

    @property
    def url(self) -> str:
        return f"{_SOURCE}/resolve/main/{self.filename}"


MODELS = {
    "base": Model(
        "ggml-base.bin",
        147951465,
        "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe",
    ),
    "small": Model(
        "ggml-small.bin",
        487601967,
        "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b",
    ),
}


class _HttpsRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise ValueError("Der Modellanbieter hat auf eine Nicht-HTTPS-Adresse umgeleitet.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def describe_download_error(error: Exception) -> str:
    if isinstance(error, urllib.error.HTTPError):
        if error.code == 429:
            return "Der Downloadanbieter begrenzt Anfragen. Bitte später erneut versuchen."
        return f"Der Downloadanbieter antwortet mit HTTP {error.code}. Bitte später erneut versuchen."
    if isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError)):
        return ("Downloadanbieter nicht erreichbar. Internetverbindung prüfen oder vorhandene "
                "Whisper-Dateien manuell auswählen.")
    if isinstance(error, PermissionError):
        return "Kein Schreibzugriff auf den Zielordner. Bitte einen anderen Benutzerkontext prüfen."
    if isinstance(error, FileExistsError):
        return "Eine vorhandene Datei bleibt erhalten. Bitte die lokalen Dateien manuell auswählen."
    return f"Download oder Prüfung fehlgeschlagen: {error}"


def _matches(path: Path, model: Model) -> bool:
    if path.stat().st_size != model.size:
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == model.sha256


def download_model(root: Path, name: str) -> Path:
    model = MODELS[name]
    folder = root / "models"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / model.filename
    if target.exists():
        if target.is_file() and _matches(target, model):
            return target
        raise FileExistsError(f"Das vorhandene Modell bleibt erhalten: {target}")

    if shutil.disk_usage(folder).free < model.size:
        raise OSError("Für das Modell ist nicht genug Speicherplatz frei.")
    opener = urllib.request.build_opener(_HttpsRedirect())
    digest = hashlib.sha256()
    total = 0
    deadline = time.monotonic() + 1200
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=folder, suffix=".download", delete=False) as file:
            pending = Path(file.name)
            with opener.open(model.url, timeout=20) as response:
                while chunk := response.read(_CHUNK_BYTES):
                    total += len(chunk)
                    if total > model.size:
                        raise ValueError("Der Download ist größer als das dokumentierte Modell.")
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Der Modelldownload hat zu lange gedauert.")
                    digest.update(chunk)
                    file.write(chunk)
            if total != model.size or digest.hexdigest() != model.sha256:
                raise ValueError("Größe oder SHA-256-Prüfsumme stimmt nicht mit dem Modell überein.")
            file.flush()
            os.fsync(file.fileno())

        # Both operations publish exclusively in the same folder and preserve existing files.
        try:
            if os.name == "nt":
                pending.rename(target)
            else:
                os.link(pending, target)
        except FileExistsError:
            if not (target.is_file() and _matches(target, model)):
                raise
        return target
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)

