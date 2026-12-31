"""Choose the data location for the developer checkout or the test setup."""

import os
import sys
from pathlib import Path


def profile_dir() -> Path:
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    # The portable design launcher may request only its dedicated local profile.
    design = local / "KI-Sprachzentrale-Design-Testdaten"
    requested = os.environ.get("KISZ_DESIGN_PROFILE")
    if not getattr(sys, "frozen", False) and requested and Path(requested).resolve() == design.resolve():
        return design
    if getattr(sys, "frozen", False):
        exe_folder = Path(sys.executable).parent.name.casefold()
        if exe_folder == "ki-sprachzentrale-desktop":
            folder = "KI-Sprachzentrale-Desktop-Daten"
        elif exe_folder == "ki-sprachzentrale-lokal-kandidat":
            folder = "KI-Sprachzentrale-Lokal-Kandidat-Daten"
        elif exe_folder == "ki-sprachzentrale-design-test":
            folder = "KI-Sprachzentrale-Design-Testdaten"
        elif exe_folder == "ki-sprachzentrale-windows":
            folder = "KI-Sprachzentrale-Produktiv-Daten"
        elif exe_folder == "ki-sprachzentrale-release-kandidat":
            folder = "KI-Sprachzentrale-RC-Daten"
        elif exe_folder == "ki-sprachzentrale-laptop-test":
            folder = "KI-Sprachzentrale-Laptop-Testdaten"
        elif exe_folder == "ki-sprachzentrale-ducking-test":
            folder = "KI-Sprachzentrale-Ducking-Testdaten"
        elif exe_folder == "ki-sprachzentrale-integration-test":
            folder = "KI-Sprachzentrale-Integration-Testdaten"
        else:
            folder = "KI-Sprachzentrale-Setup-Testdaten"
    else:
        folder = "KI-Sprachzentrale-Entwicklung"
    return local / folder

