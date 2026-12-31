"""Install and uninstall an isolated test variant of the desktop setup."""

import argparse
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist/release/KI-Sprachzentrale-Desktop"
EXE = "KI-Sprachzentrale-Desktop.exe"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(command, **kwargs):
    result = subprocess.run(command, check=False, capture_output=True, text=True, errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **kwargs)
    if result.returncode:
        raise RuntimeError(f"Prozesscode {result.returncode}: {result.stderr[-1000:]} {result.stdout[-1000:]}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iscc", type=Path, default=ROOT / ".tools/inno6/ISCC.exe")
    args = parser.parse_args()
    if not (BUNDLE / EXE).is_file():
        raise SystemExit("Desktop-Build fehlt.")
    with tempfile.TemporaryDirectory(prefix="desktop-install-", dir=ROOT / ".tools") as temp:
        work = Path(temp)
        template = (ROOT / "packaging/windows/desktop-setup.iss").read_text(encoding="utf-8-sig")
        # Never create or overwrite the user's real Start menu or desktop shortcuts.
        icons_start = template.index("[Icons]")
        run_start = template.index("[Run]", icons_start)
        template = template[:icons_start] + template[run_start:]
        replacements = {
            "LicenseFile=..\\..\\TESTLIZENZ.txt": f"LicenseFile={ROOT / 'TESTLIZENZ.txt'}",
            "AppId=KI-Sprachzentrale-Desktop": "AppId=KI-Sprachzentrale-Test-" + uuid4().hex,
            "Source: \"..\\..\\dist\\release\\KI-Sprachzentrale-Desktop\\*\"": f'Source: "{BUNDLE}\\*"',
            "OutputDir=..\\..\\dist\\setup": f"OutputDir={work}",
            "OutputBaseFilename=KI-Sprachzentrale-Setup-{#AppVersion}": "OutputBaseFilename=isolated-setup",
        }
        for old, new in replacements.items():
            if old not in template:
                raise ValueError(f"Setup-Vorlage geändert: {old}")
            template = template.replace(old, new)
        script = work / "isolated.iss"
        script.write_text(template, encoding="utf-8-sig")
        run([str(args.iscc.resolve()), "/Qp", str(script)])
        install = work / "KI-Sprachzentrale-Desktop"
        obsolete = install / "_internal/PySide6/plugins/imageformats/qpdf.dll"
        obsolete.parent.mkdir(parents=True)
        obsolete.write_bytes(b"synthetic old plugin")
        flags = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOICONS"]
        uninstalled = False
        try:
            run([str(work / "isolated-setup.exe"), *flags, f"/DIR={install}",
                 f"/LOG={ROOT / '.tools/license-isolated-setup.log'}"])
            if digest(install / EXE) != digest(BUNDLE / EXE):
                raise RuntimeError("Installierte EXE weicht vom Build ab.")
            if obsolete.exists():
                raise RuntimeError("Veraltetes Plugin wurde beim Upgrade nicht entfernt.")
            if not (install / "Startanleitung.html").is_file() or not (install / "Lizenzen/Komponenten.md").is_file():
                raise RuntimeError("Anleitung oder Lizenzhinweise fehlen.")
            for image in (ROOT / "packaging/windows/Hilfe-Bilder").glob("*.png"):
                if not (install / "Hilfe-Bilder" / image.name).is_file():
                    raise RuntimeError(f"Anleitungsbild fehlt: {image.name}")
            local = work / "local"
            profile = local / "KI-Sprachzentrale-Desktop-Daten"
            profile.mkdir(parents=True)
            marker = profile / "synthetic.txt"
            marker.write_text("test", encoding="utf-8")
            env = os.environ.copy()
            env.update(LOCALAPPDATA=str(local), QT_QPA_PLATFORM="offscreen", KISZ_SMOKE_UI="1",
                       KISZ_SMOKE_EXPECTED_PROFILE=profile.name, KISZ_SMOKE_DIAGNOSTIC=str(work / "smoke.txt"))
            run([str(install / EXE), "--setup-smoke-check"], env=env, timeout=90)
            run([str(install / "unins000.exe"), *flags])
            uninstalled = True
            if (install / EXE).exists() or marker.read_text(encoding="utf-8") != "test":
                raise RuntimeError("Deinstallation oder Datenerhalt fehlgeschlagen.")
            print("Isolierte Installation, UI/Audio-Smoke und Deinstallation bestanden.")
        finally:
            uninstaller = install / "unins000.exe"
            if not uninstalled and uninstaller.is_file():
                run([str(uninstaller), *flags])


if __name__ == "__main__":
    main()
