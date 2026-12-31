"""Build the Windows desktop release locally."""

import shutil
import subprocess
import sys
from pathlib import Path

from build_design import write_manifest
from extract_qt_notices import collect
from package_notices import prepare
from prune_qt_plugins import prune

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist/release/KI-Sprachzentrale-Desktop"


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("Dieser Build benötigt Windows.")
    subprocess.run([sys.executable, "scripts/check_local.py"], cwd=ROOT, check=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
        "--windowed", "--name", "KI-Sprachzentrale-Desktop", "--distpath",
        str(BUNDLE.parent), "--workpath", str(ROOT / "build/release"),
        "--specpath", str(ROOT / "build"), "--collect-all", "pycaw",
        "packaging/windows/launch.py",
    ], cwd=ROOT, check=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
        "--name", "KI-Sprachzentrale-Profilkopie", "--distpath", str(BUNDLE),
        "--workpath", str(ROOT / "build/release-profile"), "--specpath", str(ROOT / "build"),
        "packaging/windows/copy-candidate-profile.py",
    ], cwd=ROOT, check=True)
    prune(BUNDLE)
    portaudio = BUNDLE / "_internal/_sounddevice_data/portaudio-binaries"
    if not (portaudio / "libportaudio64bit.dll").is_file():
        raise RuntimeError("PortAudio x64 fehlt.")
    for binary in portaudio.iterdir():
        if binary.is_file() and binary.suffix.lower() in {".dll", ".dylib"} and binary.name != "libportaudio64bit.dll":
            binary.unlink()
    prepare(BUNDLE, ROOT)
    collect(BUNDLE)
    shutil.copyfile(ROOT / "TESTLIZENZ.txt", BUNDLE / "Testlizenz.txt")
    shutil.copyfile(ROOT / "LICENSE", BUNDLE / "Lizenzen/Projektlizenz.md")
    shutil.copyfile(ROOT / "NOTICE.txt", BUNDLE / "Lizenzen/Urheberhinweise.txt")
    shutil.copyfile(ROOT / "packaging/windows/Startanleitung.html", BUNDLE / "Startanleitung.html")
    shutil.copytree(ROOT / "packaging/windows/Hilfe-Bilder", BUNDLE / "Hilfe-Bilder", dirs_exist_ok=True)
    shutil.copyfile(ROOT / "packaging/windows/Versionshinweise.html", BUNDLE / "Versionshinweise.html")
    print(write_manifest(BUNDLE, "Desktop-SHA256.txt"))


if __name__ == "__main__":
    main()
