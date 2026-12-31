"""Write microphone segments durably before offering them to Whisper."""

from __future__ import annotations

import os
import uuid
import wave
from collections.abc import Iterable
from pathlib import Path


def write_wav_segment(path: Path, frames: Iterable[bytes], sample_rate: int) -> Path:
    """Publish a WAV only after it has closed and reached stable storage.

    An interrupted write leaves a uniquely named .wav.partial beside the target
    for manual recovery. Existing recordings are never deleted or overwritten.
    """
    path = Path(path)
    partial = path.with_name(uuid.uuid4().hex[:12] + ".wav.partial")
    if path.exists():
        raise FileExistsError(path)
    with partial.open("xb") as stream:
        with wave.open(stream, "wb") as writer:
            writer.setnchannels(1)
            writer.setsampwidth(2)
            writer.setframerate(sample_rate)
            for frame in frames:
                writer.writeframes(frame)
        stream.flush()
        os.fsync(stream.fileno())
    # Publish atomically without replacing a concurrently created recording.
    # If hard links are unsupported, keep the partial for manual recovery.
    if os.name == "nt":
        # Windows rename fails if the destination already exists.
        os.rename(partial, path)
    else:
        os.link(partial, path)
        partial.unlink()
    return path
