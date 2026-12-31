import sys
import wave
from pathlib import Path
from unittest.mock import MagicMock, Mock

import pytest

from ki_sprachzentrale.audio import practice_test
from ki_sprachzentrale.audio.whisper_paths import WhisperPaths


def test_practice_test_uses_one_recording_and_cleans_up(tmp_path, monkeypatch, capsys):
    executable = tmp_path / "whisper.exe"
    model = tmp_path / "model.bin"
    executable.touch()
    model.touch()
    monkeypatch.setattr(
        practice_test, "load_whisper_paths", lambda *_: WhisperPaths(executable, model)
    )
    recordings = []

    def record(path: Path):
        recordings.append(path)
        path.write_bytes(b"synthetic")

    monkeypatch.setattr(practice_test, "_record", record)
    transcribe = Mock(side_effect=[RuntimeError("private diagnostic"), "Sprach Zentrale Testsatz"])
    monkeypatch.setattr(practice_test, "transcribe", transcribe)

    assert practice_test.run_practice_test(tmp_path, "beide") == 1
    assert len(recordings) == 1
    assert not recordings[0].exists()
    assert [call.kwargs["cpu_only"] for call in transcribe.call_args_list] == [True, False]
    output = capsys.readouterr()
    assert "Testsatz erkannt" in output.out
    assert "Sprach Zentrale" not in output.out
    assert "private diagnostic" not in output.err


def test_practice_test_checks_configuration_before_recording(tmp_path, monkeypatch):
    record = Mock()
    monkeypatch.setattr(practice_test, "_record", record)
    monkeypatch.setattr(
        practice_test,
        "load_whisper_paths",
        lambda *_: WhisperPaths(tmp_path / "missing.exe", tmp_path / "missing.bin"),
    )
    assert practice_test.run_practice_test(tmp_path, "cpu") == 1
    record.assert_not_called()


@pytest.mark.parametrize("has_signal", [False, True])
def test_record_checks_binary_samples_and_writes_whisper_format(tmp_path, monkeypatch, has_signal):
    portaudio = MagicMock()
    stream = portaudio.RawInputStream.return_value.__enter__.return_value
    samples = (b"\x00\x01" if has_signal else b"\x00\x00") * 16000
    stream.read.return_value = (memoryview(samples), False)
    monkeypatch.setitem(sys.modules, "sounddevice", portaudio)
    wav = tmp_path / "test.wav"

    if not has_signal:
        with pytest.raises(RuntimeError, match="kein Signal"):
            practice_test._record(wav)
        assert not wav.exists()
        return

    practice_test._record(wav)
    stream.read.assert_called_once_with(16000 * 12)
    with wave.open(str(wav), "rb") as source:
        assert (source.getnchannels(), source.getsampwidth(), source.getframerate()) == (1, 2, 16000)
        assert source.readframes(source.getnframes()) == samples
