"""Invoke whisper.cpp without shell expansion, including Unicode Windows paths."""

import atexit
import hashlib
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from uuid import uuid4

_cache_lock = threading.Lock()
_model_cache: dict[tuple[str, int, int], tempfile.TemporaryDirectory] = {}


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _model_workspace(model: Path) -> Path:
    """Keep one verified staging copy per model version for the app session."""
    info = model.stat()
    key = (str(model), info.st_size, info.st_mtime_ns)
    with _cache_lock:
        if key in _model_cache:
            return Path(_model_cache[key].name)
        temporary = tempfile.TemporaryDirectory(prefix="kisz-model-")
        target = Path(temporary.name) / "model.bin"
        try:
            try:
                os.link(model, target)
            except OSError:
                if shutil.disk_usage(target.parent).free < info.st_size:
                    raise OSError("Zu wenig Speicher für das Whisper-Modell im temporären Ordner.") from None
                shutil.copyfile(model, target)
                if _digest(model) != _digest(target):
                    raise OSError("Whisper-Modell wurde während der Kopie geändert.")
            after = model.stat()
            if (after.st_size, after.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
                raise OSError("Whisper-Modell wurde während der Vorbereitung geändert.")
        except BaseException:
            temporary.cleanup()
            raise
        _model_cache[key] = temporary
        return target.parent


@atexit.register
def _clear_model_cache() -> None:
    for temporary in _model_cache.values():
        temporary.cleanup()
    _model_cache.clear()


def _run(command: list[str], cwd: Path, timeout: int) -> None:
    result = subprocess.run(
        command, cwd=cwd, check=False, capture_output=True, text=True, errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=timeout,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:] or "Whisper-Ausführung fehlgeschlagen.")


def transcribe(
    executable: Path,
    model: Path,
    audio: Path,
    *,
    language: str = "de",
    threads: int | None = None,
    timeout: int = 300,
    cpu_only: bool = False,
) -> str:
    executable, model, audio = executable.absolute(), model.absolute(), audio.absolute()
    # Some Windows CLI builds use narrow file APIs. Pass relative ASCII names
    # when model paths are Unicode, keeping a single staged model per session.
    if not str(model).isascii():
        work = _model_workspace(model)
        token = uuid4().hex
        input_name, output_name = f"input-{token}.wav", f"output-{token}"
        try:
            shutil.copyfile(audio, work / input_name)
            return _transcribe_at(executable, "model.bin", input_name, output_name, work,
                                  language, threads, timeout, cpu_only)
        finally:
            (work / input_name).unlink(missing_ok=True)
            (work / (output_name + ".txt")).unlink(missing_ok=True)

    with tempfile.TemporaryDirectory(prefix="kisz-whisper-") as directory:
        work = Path(directory)
        if not str(audio).isascii() or not str(work).isascii():
            shutil.copyfile(audio, work / "input.wav")
            return _transcribe_at(executable, str(model), "input.wav", "transcript", work,
                                  language, threads, timeout, cpu_only)
        return _transcribe_at(executable, str(model), str(audio), str(work / "transcript"),
                              executable.parent, language, threads, timeout, cpu_only)


def _transcribe_at(executable: Path, model: str, audio: str, output: str, cwd: Path,
                   language: str, threads: int | None, timeout: int, cpu_only: bool) -> str:
    command = [str(executable), "-m", model, "-f", audio, "-l", language, "-nt", "-otxt", "-of", output]
    if threads is not None:
        command.extend(("-t", str(threads)))
    if cpu_only:
        command.append("-ng")
    _run(command, cwd, timeout)
    result = Path(output + ".txt")
    if not result.is_absolute():
        result = cwd / result
    if not result.is_file():
        raise RuntimeError("Whisper hat keine Textdatei erstellt.")
    return result.read_text(encoding="utf-8-sig").strip()
