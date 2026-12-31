"""Collect license and attribution files from the exact upstream Qt sources."""

import hashlib
import tarfile
from pathlib import Path, PurePosixPath

from package_qt_sources import FILES, ROOT, verify_sources


def collect(bundle: Path) -> None:
    source = verify_sources()
    destination = bundle / "Lizenzen/Qt-Drittanbieter"
    destination.mkdir(parents=True, exist_ok=True)
    count = 0
    index = []
    for name in FILES:
        with tarfile.open(source / name, "r:*") as archive:
            for entry in archive:
                parts = PurePosixPath(entry.name).parts
                if not entry.isfile() or len(parts) < 2 or ".." in parts:
                    continue
                if name.startswith("pyside") and parts[1] in {"examples", "tests", "doc"}:
                    continue
                filename = parts[-1].lower()
                if Path(filename).suffix not in {"", ".txt", ".md", ".json"}:
                    continue
                if not (filename.startswith(("license", "copying", "copyright", "notice"))
                        or filename == "qt_attribution.json"):
                    continue
                if entry.size > 1_000_000 or any(
                    any(c in part for c in '<>:"\\|?*') for part in parts
                ):
                    continue
                original = "/".join(parts)
                key = hashlib.sha256(original.encode()).hexdigest()[:12]
                extension = Path(filename).suffix or ".txt"
                target = destination / name.split("-")[0] / f"{key}{extension}"
                target.parent.mkdir(parents=True, exist_ok=True)
                stream = archive.extractfile(entry)
                if stream is not None:
                    target.write_bytes(stream.read())
                    index.append(f"{target.relative_to(destination).as_posix()}  {original}")
                    count += 1
    if not count:
        raise RuntimeError("Keine Qt-Lizenzhinweise gefunden.")
    (destination / "Quellenverzeichnis.txt").write_text("\n".join(index) + "\n", encoding="utf-8")


if __name__ == "__main__":
    collect(ROOT / "dist/release/KI-Sprachzentrale-Desktop")
