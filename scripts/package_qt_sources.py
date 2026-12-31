"""Package verified upstream source archives for the Windows release."""

import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "6.12.1"
FILES = {
    "qtbase-everywhere-src-6.12.1.tar.xz":
        "cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53",
    "qtsvg-everywhere-src-6.12.1.tar.xz":
        "6a7157a9a0556a129ae6582c7fbe57a0d6c0b83083cfcbd38d5d4a93b30c46e1",
    "qtimageformats-everywhere-src-6.12.1.tar.xz":
        "20a40732228cf0734c5b2335d4a816c1cab97dcdcc6d13073c0b1065e1c6c608",
    "pyside-pyside-setup-6.12.1.tar.gz":
        "3f2f0ad5655edde4fc9c2f03750fe29fde62111c52c60aba0551dcfb5e9c7dce",
}


def verify_sources() -> Path:
    source = ROOT / ".tools" / f"qt-source-{VERSION}"
    for name, expected in FILES.items():
        with (source / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise SystemExit(f"Prüfsumme stimmt nicht: {name}")
    return source


def main() -> None:
    source = verify_sources()
    output = ROOT / "dist/Weitergabe" / f"Qt-Quellen-{VERSION}.zip"
    if output.exists():
        raise SystemExit("Das Quellpaket existiert bereits.")
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_STORED) as archive:
        for name in FILES:
            archive.write(source / name, name)
        archive.writestr("SHA256SUMS.txt", "".join(
            f"{digest}  {name}\n" for name, digest in FILES.items()
        ))
        archive.writestr("README.txt",
            "Qt und PySide 6.12.1, unveränderte Quellarchive.\n"
            "Qt-Module stammen aus download.qt.io/official_releases/qt/6.12/6.12.1/submodules/.\n"
            "PySide-Setup stammt aus github.com/qtproject/pyside-pyside-setup, Tag v6.12.1.\n"
            "Build-Anweisungen und Drittanbieterhinweise liegen in den Quellarchiven.\n")
    print(output)


if __name__ == "__main__":
    main()
