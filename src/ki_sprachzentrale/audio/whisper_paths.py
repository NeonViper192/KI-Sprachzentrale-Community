"""Resolve and store local Whisper files for the development installation."""

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

_DEFAULT_MODEL = "ggml-large-v3-turbo-q5_0.bin"


@dataclass(frozen=True)
class WhisperPaths:
    executable: Path
    model: Path

    def valid(self) -> bool:
        return _valid_file(self.executable, ".exe") and _valid_file(self.model, ".bin")


def _valid_file(path: Path, suffix: str) -> bool:
    try:
        return path.is_absolute() and path.suffix.casefold() == suffix and path.is_file()
    except OSError:
        return False


def load_whisper_paths(root: Path, environment: Mapping[str, str]) -> WhisperPaths:
    config = root / "whisper-paths.json"
    try:
        stored = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stored = {}
    if not isinstance(stored, dict):
        stored = {}

    def choose(key: str, variable: str, suffix: str, default: Path) -> Path:
        for value in (environment.get(variable), stored.get(key)):
            if isinstance(value, str) and value.strip():
                candidate = Path(value)
                if _valid_file(candidate, suffix):
                    return candidate
        return default

    return WhisperPaths(
        choose("executable", "KISZ_WHISPER_EXE", ".exe", root / "whisper-cli.exe"),
        choose("model", "KISZ_WHISPER_MODEL", ".bin", root / "models" / _DEFAULT_MODEL),
    )


def save_whisper_paths(root: Path, paths: WhisperPaths) -> None:
    if not paths.valid():
        raise ValueError("Bitte eine vorhandene Whisper-EXE und eine vorhandene BIN-Datei auswählen.")
    root.mkdir(parents=True, exist_ok=True)
    config = root / "whisper-paths.json"
    pending = root / f"whisper-paths-{uuid4().hex}.tmp"
    with pending.open("x", encoding="utf-8") as file:
        json.dump({"executable": str(paths.executable), "model": str(paths.model)}, file)
        file.flush()
        os.fsync(file.fileno())
    os.replace(pending, config)


def suggest_existing_paths(
    root: Path,
    current: WhisperPaths,
    *,
    home: Path | None = None,
    system_root: Path | None = None,
) -> WhisperPaths:
    """Suggest files in a few documented locations; never scan whole drives.

    This is read-only. The setup dialog still requires an explicit Save before
    the proposed paths become configuration.
    """
    home = home or Path.home()
    system_root = system_root or Path(os.environ.get("SystemDrive", "C:") + os.sep)
    previous = []
    if root.name in {"KI-Sprachzentrale-Lokal-Kandidat-Daten", "KI-Sprachzentrale-Desktop-Daten"}:
        # Read only the known Whisper path settings. Saving still requires confirmation.
        for folder in (
            "KI-Sprachzentrale-Design-Testdaten", "KI-Sprachzentrale-Entwicklung",
            "KI-Sprachzentrale-RC-Daten", "KI-Sprachzentrale-Produktiv-Daten",
        ):
            previous.append(load_whisper_paths(root.parent / folder, {}))
    exe_candidates = (
        current.executable,
        *(paths.executable for paths in previous),
        root / "whisper-cli.exe",
        root / "Whisper" / "CUDA" / "Release" / "whisper-cli.exe",
        system_root / "KI-Sprachzentrale" / "Whisper" / "CUDA" / "Release" / "whisper-cli.exe",
    )
    model_dirs = (
        root / "models",
        home / ".lmstudio" / "models" / "lmstudio-community",
    )
    model_candidates = [current.model, *(paths.model for paths in previous)]
    for folder in model_dirs:
        try:
            model_candidates.extend(sorted(folder.glob("ggml-*.bin"))[:30])
        except OSError:
            continue
    exe = next((path for path in exe_candidates if _valid_file(path, ".exe")), current.executable)
    model = next((path for path in model_candidates if _valid_file(path, ".bin")), current.model)
    return WhisperPaths(exe, model)
