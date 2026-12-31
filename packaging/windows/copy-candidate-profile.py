"""Opt-in, non-overwriting local copy into the candidate profile."""

import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from ki_sprachzentrale.app.migration import stage_profile


def main() -> int:
    root = tk.Tk()
    root.withdraw()
    folder = ("KI-Sprachzentrale-Desktop-Daten"
              if Path(sys.executable).parent.name.casefold() == "ki-sprachzentrale-desktop"
              else "KI-Sprachzentrale-Lokal-Kandidat-Daten")
    destination = Path(os.environ["LOCALAPPDATA"]) / folder
    try:
        if destination.exists():
            messagebox.showwarning("Profilkopie", "Das Kandidatenprofil existiert bereits. Es wird nichts überschrieben.", parent=root)
            return 1
        if not messagebox.askokcancel(
            "Profilkopie", "Bitte die Quell-App schließen. Anschließend das gewünschte Quellprofil auswählen.", parent=root
        ):
            return 0
        source = filedialog.askdirectory(title="Quellprofil auswählen", parent=root, mustexist=True)
        if not source or not messagebox.askyesno(
            "Profilkopie bestätigen", f"Quelle: {source}\nZiel: {destination}\n\nDiktate und bekannte Einstellungen lokal kopieren?", parent=root
        ):
            return 0
        count = stage_profile(Path(source), destination)
        messagebox.showinfo("Profilkopie", f"{count} Dateien SHA-256-geprüft.\nZiel: {destination}", parent=root)
        return 0
    except (OSError, ValueError) as error:
        messagebox.showerror("Profilkopie", f"{error}\nEine mögliche Teilkopie bleibt erhalten.", parent=root)
        return 1
    finally:
        root.destroy()


if __name__ == "__main__":
    raise SystemExit(main())
