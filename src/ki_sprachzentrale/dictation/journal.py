"""Append-only local dictation journal.

Stores completed dictation segments and reads them for manual recovery.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

_WRITE_LOCK = threading.Lock()


def new_session_id() -> str:
    """Return a filesystem-safe session identifier with collision resistance."""
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex


def append_segment(journal_path: Path, text: str, *, segment_id: str | None = None) -> str:
    """Append and flush a transcript segment; never overwrite existing records.

    Returns the stable segment ID. Raises on IO failure. Does not delete, rotate,
    truncate, or modify any prior journal contents.
    """
    if not isinstance(text, str):
        raise TypeError("segment text must be str")
    if not text.strip():
        raise ValueError("segment text must not be empty")
    record_id = segment_id or uuid4().hex
    record = {
        "id": record_id,
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "text": text,
    }
    encoded = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
    path = Path(journal_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _WRITE_LOCK:
        flags = os.O_CREAT | os.O_RDWR | os.O_APPEND | getattr(os, "O_BINARY", 0)
        descriptor = os.open(path, flags, 0o600)
        with os.fdopen(descriptor, "a+b", buffering=0) as stream:
            if stream.seek(0, os.SEEK_END) > 0:
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b"\n":
                    raise OSError("journal ends with an incomplete record")
            if stream.write(encoded) != len(encoded):
                raise OSError("journal write was incomplete")
            os.fsync(stream.fileno())
    return record_id


def read_segments(
    journal_path: Path, *, recover_incomplete_tail: bool = False
) -> list[dict[str, str]]:
    """Read complete records. Recovery may skip an unfinished final record."""
    path = Path(journal_path)
    if not path.exists():
        return []
    output: list[dict[str, str]] = []
    with path.open("rb") as stream:
        for index, line in enumerate(stream, start=1):
            if not line.endswith(b"\n"):
                if recover_incomplete_tail:
                    break
                raise ValueError(f"incomplete journal line {index}")
            try:
                entry = json.loads(line)
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError(f"invalid journal line {index}") from error
            if not isinstance(entry, dict) or not all(
                isinstance(entry.get(key), str) for key in ("id", "timestamp_utc", "text")
            ):
                raise ValueError(f"invalid journal record {index}")
            output.append(entry)
    return output
