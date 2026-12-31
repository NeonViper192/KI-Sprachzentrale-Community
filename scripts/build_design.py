"""Build an isolated Windows design candidate after local checks."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def write_manifest(bundle: Path, name: str = "Design-Test-SHA256.txt") -> Path:
    manifest = bundle.parent / name
    lines = []
    for path in sorted(p for p in bundle.rglob("*") if p.is_file()):
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        lines.append(f"{digest}  {path.relative_to(bundle).as_posix()}\n")
    manifest.write_text("".join(lines), encoding="utf-8")
    return manifest


def main():
    if sys.platform != "win32":
        raise SystemExit("Dieser Build benötigt Windows.")
    subprocess.run([sys.executable, "scripts/check_local.py"], cwd=ROOT, check=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
        "--windowed", "--name", "KI-Sprachzentrale-Lokal-Kandidat",
        "--collect-all", "pycaw", "packaging/windows/launch.py",
    ], cwd=ROOT, check=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
        "--name", "KI-Sprachzentrale-Profilkopie", "--distpath",
        str(ROOT / "dist/KI-Sprachzentrale-Lokal-Kandidat"),
        "--workpath", str(ROOT / "build/profile-copy"), "--specpath", str(ROOT / "build"),
        "packaging/windows/copy-candidate-profile.py",
    ], cwd=ROOT, check=True)
    executable = ROOT / "dist" / "KI-Sprachzentrale-Lokal-Kandidat" / "KI-Sprachzentrale-Lokal-Kandidat.exe"
    with executable.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = write_manifest(executable.parent)
    print(f"{executable}\nEXE SHA256 {digest}\nBundle: {manifest}")


if __name__ == "__main__":
    main()
