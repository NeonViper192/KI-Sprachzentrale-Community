"""Remove unused PDF and virtual-keyboard plugins from the generated bundle."""

from pathlib import Path

import pefile


def prune(bundle: Path) -> None:
    qt = bundle / "_internal/PySide6"
    if not qt.is_dir():
        raise ValueError("PySide6-Build fehlt.")
    for relative in ("plugins/imageformats/qpdf.dll", "plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll"):
        (qt / relative).unlink(missing_ok=True)

    libraries = {p.name.lower(): p for p in qt.glob("Qt6*.dll")}
    pending = [p for p in qt.rglob("*") if p.suffix.lower() in {".dll", ".pyd"} and p.name.lower() not in libraries]
    seen = set()
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        with pefile.PE(str(path), fast_load=True) as image:
            image.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
            ])
            for entry in (*getattr(image, "DIRECTORY_ENTRY_IMPORT", ()),
                          *getattr(image, "DIRECTORY_ENTRY_DELAY_IMPORT", ())):
                name = entry.dll.decode("ascii", errors="ignore").lower()
                if name in libraries:
                    pending.append(libraries[name])
    for name, path in libraries.items():
        optional = name in {"qt6pdf.dll", "qt6virtualkeyboard.dll"} or name.startswith(("qt6qml", "qt6quick"))
        if optional and path not in seen:
            path.unlink()
