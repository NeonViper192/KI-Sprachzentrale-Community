"""Entrypoint for the frozen Windows test application."""

import os
import sys
import tempfile
import traceback
import wave
from pathlib import Path

from ki_sprachzentrale.__main__ import main

if getattr(sys, "frozen", False):
    # The Windows pilot includes the standard x64 PortAudio build.
    os.environ.pop("SD_ENABLE_ASIO", None)


def smoke_check() -> int:
    import sounddevice
    from pycaw.pycaw import AudioUtilities

    from ki_sprachzentrale.audio.sapi_fallback import _render
    from ki_sprachzentrale.ui import audio_panel

    app = audio_panel.QApplication([sys.argv[0]])
    if os.environ.get("KISZ_SMOKE_UI") == "1":
        from PySide6.QtCore import QObject, Signal
        from PySide6.QtWidgets import QTabWidget

        class NoHotkeys(QObject):
            command_key = Signal(bool)
            error = Signal(str)

            def start(self):
                pass

        audio_panel.ShortcutListener = NoHotkeys
        audio_panel.AudioPanel.setup_tray = lambda panel: setattr(panel, "tray", None)
        audio_panel.AudioPanel.refresh_devices = lambda panel: None
        panel = audio_panel.AudioPanel()
        if not any(tabs.count() >= 4 for tabs in panel.findChildren(QTabWidget)):
            raise RuntimeError("Die Hauptregister der Oberfläche fehlen.")
        panel.deleteLater()
    def check_voice():
        with tempfile.TemporaryDirectory(prefix="kisz-sapi-smoke-") as temp:
            path = Path(temp) / "test.wav"
            _render("Local voice test.", path)
            with wave.open(str(path), "rb") as audio:
                if not audio.getnframes():
                    raise ValueError("Windows-Stimme lieferte keine Audiodaten.")

    unavailable = []
    for label, probe in (
        ("PortAudio", sounddevice.query_hostapis),
        ("Windows-Stimme", check_voice),
    ):
        try:
            probe()
        except Exception as error:  # noqa: BLE001 - Windows audio/COM probes
            unavailable.append(f"{label}: {error}")
    assert AudioUtilities is not None
    app.processEvents()
    diagnostic = os.environ.get("KISZ_SMOKE_DIAGNOSTIC")
    if diagnostic:
        Path(diagnostic).write_text(
            f"executable={sys.executable}\nprofile={audio_panel.BASE}\nfrozen={getattr(sys, 'frozen', False)}\n"
            + "\n".join(unavailable),
            encoding="utf-8",
        )
    valid_profile = audio_panel.BASE.name in {
        "KI-Sprachzentrale-Setup-Testdaten",
        "KI-Sprachzentrale-Integration-Testdaten",
        "KI-Sprachzentrale-Ducking-Testdaten",
        "KI-Sprachzentrale-Laptop-Testdaten",
        "KI-Sprachzentrale-RC-Daten",
        "KI-Sprachzentrale-Design-Testdaten",
        "KI-Sprachzentrale-Lokal-Kandidat-Daten",
        "KI-Sprachzentrale-Desktop-Daten",
        "KI-Sprachzentrale-Produktiv-Daten",
    }
    expected_profile = os.environ.get("KISZ_SMOKE_EXPECTED_PROFILE")
    if expected_profile:
        valid_profile = valid_profile and audio_panel.BASE.name == expected_profile
    return 1 if not valid_profile else 3 if unavailable else 0


if __name__ == "__main__":
    try:
        diagnostic = os.environ.get("KISZ_SMOKE_DIAGNOSTIC")
        if diagnostic:
            Path(diagnostic).write_text(
                f"entry={sys.executable}\\nargs={sys.argv[1:]}\\n",
                encoding="utf-8",
            )
        if sys.argv[1:] == ["--setup-smoke-check"]:
            try:
                sys.exit(smoke_check())
            except Exception:  # noqa: BLE001 - report frozen smoke failures
                if diagnostic:
                    with Path(diagnostic).open("a", encoding="utf-8") as output:
                        output.write(traceback.format_exc())
                sys.exit(2)
        raise SystemExit(main())
    except Exception:
        if os.environ.get("KISZ_SMOKE_DIAGNOSTIC"):
            with Path(os.environ["KISZ_SMOKE_DIAGNOSTIC"]).open("a", encoding="utf-8") as output:
                output.write(traceback.format_exc())
        raise

