"""Create a self-contained, checksummed colleague pilot package."""

import argparse
import hashlib
import shutil
import subprocess
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iscc", type=Path, default=ROOT / ".tools/inno6/ISCC.exe")
    args = parser.parse_args()
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    bundle = ROOT / "dist/release/KI-Sprachzentrale-Desktop"
    setup = ROOT / f"dist/setup/KI-Sprachzentrale-Setup-{version}.exe"
    output = ROOT / "dist/Weitergabe" / f"KI-Sprachzentrale-Pilot-{version}"
    archive_path = output.parent / (output.name + ".zip")
    checksum_path = archive_path.with_suffix(".zip.sha256")
    if output.exists() or archive_path.exists() or checksum_path.exists():
        raise SystemExit("Pilotpaket existiert bereits. Vorhandenes Paket bleibt erhalten.")
    if not (bundle / "Lizenzen/Komponenten.md").is_file():
        raise SystemExit("Lizenzhinweise fehlen.")
    manifest = bundle.parent / "Desktop-SHA256.txt"
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or name in expected:
            raise ValueError("Ungültiger Manifestpfad.")
        expected[name] = checksum
    actual = {p.relative_to(bundle).as_posix(): digest(p) for p in bundle.rglob("*") if p.is_file()}
    if actual != expected:
        raise SystemExit("Bundle stimmt nicht mit dem SHA-256-Manifest überein.")
    installer = ROOT / "packaging/windows/desktop-setup.iss"
    if f'#define AppVersion "{version}"' not in installer.read_text(encoding="utf-8-sig"):
        raise SystemExit("Setup-Version stimmt nicht mit dem Projekt überein.")
    if not args.iscc.is_file():
        raise SystemExit("Inno-Compiler fehlt. Pfad mit --iscc angeben.")
    subprocess.run([str(args.iscc.resolve()), "/Qp", str(installer)], cwd=ROOT, check=True)
    if not setup.is_file():
        raise SystemExit("Das neu kompilierte Setup fehlt.")
    output.mkdir(parents=True)
    shutil.copy2(setup, output / setup.name)
    for name in ("Startanleitung.html", "Versionshinweise.html", "Testlizenz.txt"):
        shutil.copy2(bundle / name, output / name)
    shutil.copytree(bundle / "Hilfe-Bilder", output / "Hilfe-Bilder")
    shutil.copy2(ROOT / "packaging/windows/Pilot-README.txt", output / "README.txt")
    shutil.copytree(bundle / "Lizenzen", output / "Lizenzen")
    files = sorted(p for p in output.rglob("*") if p.is_file())
    (output / "SHA256SUMS.txt").write_text(
        "".join(f"{digest(p)}  {p.relative_to(output).as_posix()}\n" for p in files), encoding="utf-8",
    )
    with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in output.rglob("*") if p.is_file()):
            archive.write(path, (Path(output.name) / path.relative_to(output)).as_posix())
    checksum = digest(archive_path)
    checksum_path.write_text(f"{checksum}  {archive_path.name}\n", encoding="utf-8")
    print(f"{archive_path}\nSHA256 {checksum}")


if __name__ == "__main__":
    main()
