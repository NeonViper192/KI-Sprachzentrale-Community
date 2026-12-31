"""Storage failure tests use synthetic samples and no microphone."""

import wave
from pathlib import Path

import pytest

from ki_sprachzentrale.audio.segment_spool import write_wav_segment


def test_publish_complete_wav_only_after_flush(tmp_path: Path):
    path = tmp_path / "segment-1.wav"
    frames = [b"\0\0" * 800, b"\x01\0" * 800]
    assert write_wav_segment(path, frames, 16000) == path
    assert not list(tmp_path.glob("*.partial"))
    with wave.open(str(path), "rb") as recorded:
        assert recorded.getnframes() == 1600
        assert recorded.readframes(1600) == b"".join(frames)


def test_write_failure_keeps_partial_for_manual_recovery(tmp_path: Path):
    path = tmp_path / "segment-2.wav"

    def failing_frames():
        yield b"\0\0" * 800
        raise OSError("Datenträger voll")

    with pytest.raises(OSError, match="Datenträger voll"):
        write_wav_segment(path, failing_frames(), 16000)
    assert not path.exists()
    assert len(list(tmp_path.glob("*.wav.partial"))) == 1


def test_never_overwrite_an_existing_audio_file(tmp_path: Path):
    path = tmp_path / "segment-3.wav"
    path.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        write_wav_segment(path, [b"\0\0"], 16000)
    assert path.read_bytes() == b"original"


def test_concurrent_target_is_preserved(tmp_path: Path):
    path = tmp_path / "race.wav"

    def frames():
        yield b"\0\0"
        path.write_bytes(b"other recording")

    with pytest.raises(FileExistsError):
        write_wav_segment(path, frames(), 16000)
    assert path.read_bytes() == b"other recording"
    assert len(list(tmp_path.glob("*.wav.partial"))) == 1
