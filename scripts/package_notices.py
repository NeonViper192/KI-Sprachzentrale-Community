"""Prepare readable notices for the exact local Windows build."""

import shutil
import ssl
import sys
from importlib import metadata
from pathlib import Path

PACKAGES = (
    "PySide6", "PySide6-Essentials", "PySide6-Addons", "shiboken6", "numpy",
    "sounddevice", "pycaw", "comtypes", "pywin32", "pyperclip", "psutil", "cffi",
    "pyinstaller",
)


def prepare(bundle: Path, root: Path) -> None:
    notices = bundle / "Lizenzen"
    notices.mkdir(exist_ok=True)
    lines = [
        "# Komponenten und Lizenzhinweise",
        "",
        ("Die folgenden Angaben stammen aus der lokalen Build-Umgebung. Einzelne "
        "Bestandteile können zusätzliche Hinweise enthalten. Die beigefügten "
        "Lizenztexte und Copyright-Vermerke gelten für die jeweiligen Komponenten."),
        "",
        "| Komponente | Version | Lizenz laut Paketmetadaten |",
        "| --- | --- | --- |",
        f"| Python | {sys.version.split()[0]} | PSF und enthaltene Hinweise |",
        f"| OpenSSL | {ssl.OPENSSL_VERSION} | Apache-2.0 |",
    ]
    for name in PACKAGES:
        dist = metadata.distribution(name)
        license_name = dist.metadata.get("License-Expression") or dist.metadata.get("License") or "Siehe Beilagen"
        license_name = " ".join(license_name.split())[:120].replace("|", "/")
        lines.append(f"| {name} | {dist.version} | {license_name} |")
        for entry in dist.files or ():
            relative = str(entry).replace("\\", "/")
            lower = relative.lower()
            filename = lower.rsplit("/", 1)[-1]
            if ".dist-info/" not in lower or not (
                "/licenses/" in lower or filename in {"license", "license.txt", "copying", "copying.txt"}
            ):
                continue
            if "qt-commercial" in lower:
                continue
            source = Path(dist.locate_file(entry))
            if not source.is_file() or source.suffix.lower() not in {"", ".txt", ".md", ".rst"}:
                continue
            parts = Path(relative).parts
            if ".." in parts or Path(relative).is_absolute():
                continue
            destination = notices / "Pakete" / name / Path(*parts[1:]) if len(parts) > 1 else notices / name / source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    for source in (root / "packaging/licenses").glob("*.txt"):
        shutil.copyfile(source, notices / source.name)
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.is_file():
        shutil.copyfile(python_license, notices / "Python-Lizenz.txt")
    lines += [
        "",
        ("Qt for Python und Qt werden unter ihren jeweiligen Open-Source-Bedingungen "
        "verwendet. Siehe GPL-3.0.txt und LGPL-3.0.txt sowie die "
        "[Qt-Hinweise](https://doc.qt.io/qtforpython-6/licenses.html)."),
        ("Qt und Qt for Python: Copyright The Qt Company Ltd. und weitere Mitwirkende. "
        f"Der Qt-Quellstand dieses Builds liegt unter https://download.qt.io/official_releases/qt/"
        f"{'.'.join(metadata.version('PySide6').split('.')[:2])}/{metadata.version('PySide6')}/single/. "
        "Weitere PySide-Quellen sind unter "
        "https://code.qt.io/cgit/pyside/pyside-setup.git/ verfügbar. "
        "Die Qt-Bibliotheken bleiben im Programmordner einzeln zugänglich."),
        "",
        ("Whisper.cpp wird beim Einrichten von "
        "https://github.com/ggml-org/whisper.cpp/releases/tag/b4938 bezogen "
        "(MIT). Die Modelle stammen von https://huggingface.co/ggerganov/whisper.cpp "
        "(MIT). Die Downloads werden per SHA-256 geprüft."),
        "",
        ("PortAudio: siehe PortAudio.txt. PyInstaller: siehe die beigefügten "
        "Pakettexte und https://pyinstaller.org/en/stable/license.html."),
        "OpenSSL: siehe OpenSSL-Lizenztext. Quellstand und Hinweise unter https://www.openssl.org/source/.",
        "",
        ("Für projektspezifische Bestandteile gilt PolyForm Strict 1.0.0. "
        "Siehe Testlizenz.txt und Projektlizenz.md. Fremdlizenzen bleiben unberührt."),
    ]
    (notices / "Komponenten.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    qt_version = metadata.version("PySide6")
    (notices / "Qt-Quellen.txt").write_text(
        f"Qt und PySide {qt_version}\n\n"
        "Die passenden Quellarchive liegen beim Release als Qt-Quellen-"
        f"{qt_version}.zip bei. Originalquellen stehen auch hier bereit.\n\n"
        f"https://download.qt.io/official_releases/qt/{'.'.join(qt_version.split('.')[:2])}/"
        f"{qt_version}/submodules/\n"
        f"https://github.com/qtproject/pyside-pyside-setup/tree/v{qt_version}\n\n"
        "Qt-Bibliotheken und Python-Bindings liegen einzeln unter _internal/PySide6. "
        "Sie können durch kompatible geänderte Versionen ersetzt werden. "
        "Die LGPL erlaubt die dafür erforderliche Fehlersuche und Rückentwicklung. "
        "Siehe auch Urheberhinweise.txt und LGPL-3.0.txt.\n",
        encoding="utf-8",
    )
