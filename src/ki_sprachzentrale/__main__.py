"""Start the Windows application from the installed development package."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from ki_sprachzentrale.app.profile import profile_dir

_WINDOWS_MODULES = {"numpy", "sounddevice", "pyperclip", "win32gui", "win32con", "win32api", "PySide6"}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KI-Sprachzentrale für Windows")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--hardware", action="store_true", help="Lokales Hardwareprofil anzeigen")
    mode.add_argument("--download-model", choices=("base", "small"), help="Whisper-Modell herunterladen")
    parser.add_argument("--minimized", action="store_true", help="Im Infobereich starten")
    mode.add_argument("--setup", action="store_true", help="Lokale Whisper-Dateien auswählen")
    mode.add_argument("--praxistest", nargs="?", const="beide", choices=("cpu", "auto", "beide"),
                      help="Mikrofon und lokale Whisper-Erkennung prüfen")
    args = parser.parse_args(argv)
    if sys.platform != "win32":
        print("Die grafische Anwendung benötigt Windows.", file=sys.stderr)
        return 1

    profile = profile_dir()
    if args.praxistest:
        from ki_sprachzentrale.audio.practice_test import run_practice_test

        return run_practice_test(profile, args.praxistest)

    if args.hardware:
        from ki_sprachzentrale.app.hardware import detect_hardware, format_hardware
        print(format_hardware(detect_hardware(profile)))
        return 0

    if args.download_model:
        return _download_with_confirmation(profile, args.download_model)

    try:
        from ki_sprachzentrale.ui import audio_panel
    except ModuleNotFoundError as error:
        if error.name not in _WINDOWS_MODULES:
            raise
        print('Windows-Abhängigkeiten fehlen. Im Projektordner: pip install ".[windows]"',
              file=sys.stderr)
        return 1

    return audio_panel.run_panel(minimized=args.minimized, setup=args.setup)


def _download_with_confirmation(profile_dir: Path, name: str) -> int:
    from ki_sprachzentrale.audio.model_download import MODELS, download_model

    model = MODELS[name]
    print(f"{model.filename} · {model.size / 1024**2:.1f} MiB · MIT")
    print(f"Quelle: {model.url}")
    print(f"Ziel: {profile_dir / 'models' / model.filename}")
    try:
        if input("Herunterladen? [j/N] ").strip().casefold() not in {"j", "ja"}:
            return 0
        target = download_model(profile_dir, name)
    except EOFError:
        return 0
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError) as error:
        print(f"Modell konnte nicht gespeichert werden: {error}", file=sys.stderr)
        return 1
    print(f"Modell geprüft und verfügbar: {target}")
    print("Mit python -m ki_sprachzentrale --setup auswählen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
