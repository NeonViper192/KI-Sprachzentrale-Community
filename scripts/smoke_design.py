"""Check the frozen candidate with an isolated, temporary data directory."""

import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def has_expected_profile(diagnostic: str, temp: Path) -> bool:
    fields = dict(line.split("=", 1) for line in diagnostic.splitlines() if "=" in line)
    expected = temp / "KI-Sprachzentrale-Lokal-Kandidat-Daten"
    return (
        fields.get("frozen") == "True"
        and bool(fields.get("profile"))
        and Path(fields["profile"]).resolve() == expected.resolve()
    )


def main():
    executable = ROOT / "dist/KI-Sprachzentrale-Lokal-Kandidat/KI-Sprachzentrale-Lokal-Kandidat.exe"
    if not executable.is_file():
        raise SystemExit("Lokaler Build fehlt.")
    with tempfile.TemporaryDirectory(prefix=".smoke-", dir=ROOT) as temp:
        env = os.environ.copy()
        env["LOCALAPPDATA"] = temp
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["KISZ_SMOKE_DIAGNOSTIC"] = str(Path(temp) / "smoke.txt")
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        result = subprocess.run(
            [str(executable), "--setup-smoke-check"], env=env, timeout=60,
            startupinfo=startup, creationflags=subprocess.CREATE_NO_WINDOW, check=False,
        )
        print(f"Windows-Build-Prüfung: Exitcode {result.returncode}")
        diagnostic = Path(temp) / "smoke.txt"
        if not diagnostic.is_file():
            print("Build-Diagnose fehlt.")
            return 2
        details = diagnostic.read_text(encoding="utf-8")
        if not has_expected_profile(details, Path(temp)):
            print("Der Build verwendet nicht das erwartete isolierte Profil.")
            return 2
        if result.returncode:
            print(details)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
