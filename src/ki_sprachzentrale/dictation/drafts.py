"""Durable, versioned storage for the editor text."""

import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def save_draft(folder: Path, text: str) -> None:
    """Save a new history entry before atomically updating the latest draft."""
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    version = f"{stamp}-{uuid4().hex}"
    history = folder / f"Entwurf-{version}.txt"
    pending = folder / f"Aktueller-Entwurf-{version}.tmp"

    for path in (history, pending):
        with path.open("x", encoding="utf-8", newline="") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
    os.replace(pending, folder / "Aktueller-Entwurf.txt")
