import os
import subprocess
from pathlib import Path

import pytest

from ki_sprachzentrale.audio import whisper_runtime
from ki_sprachzentrale.audio.whisper_runtime import transcribe


def test_reads_whisper_output_and_passes_absolute_arguments(tmp_path, monkeypatch):
    executable = tmp_path / "engine" / "whisper.exe"
    model = tmp_path / "models" / "tiny.bin"
    audio = tmp_path / "audio samples" / "speech.wav"
    model.parent.mkdir()
    audio.parent.mkdir()
    model.write_bytes(b"model")
    audio.write_bytes(b"audio")

    def run(command, **kwargs):
        assert command[0] == str(executable)
        assert (kwargs["cwd"] / command[command.index("-f") + 1]).read_bytes() == b"audio"
        assert (kwargs["cwd"] / command[command.index("-m") + 1]).read_bytes() == b"model"
        assert command[command.index("-t") + 1] == "4"
        assert command[command.index("-l") + 1] == "de"
        assert "-ng" in command
        assert kwargs["timeout"] == 30
        output_base = Path(command[command.index("-of") + 1])
        (kwargs["cwd"] / output_base).with_suffix(".txt").write_text("  Älterer Titel\n", encoding="utf-8-sig")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", run)
    assert transcribe(executable, model, audio, threads=4, timeout=30, cpu_only=True) == "Älterer Titel"


def test_whisper_failure_surfaces_a_diagnostic(tmp_path, monkeypatch):
    (tmp_path / "model.bin").write_bytes(b"model")
    (tmp_path / "speech.wav").write_bytes(b"audio")
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess([], 3, "", "Testfehler")
    )
    with pytest.raises(RuntimeError, match="Testfehler"):
        transcribe(tmp_path / "cli.exe", tmp_path / "model.bin", tmp_path / "speech.wav")


def test_unicode_model_staged_once_and_reused(tmp_path, monkeypatch):
    folder = tmp_path / "Modelle-ä"
    folder.mkdir()
    model, audio = folder / "model.bin", folder / "speech.wav"
    model.write_bytes(b"model")
    audio.write_bytes(b"audio")
    attempts = []

    def no_link(*args):
        attempts.append(args)
        raise OSError("kein Hardlink")

    def run(command, **kwargs):
        work = kwargs["cwd"]
        assert command[command.index("-m") + 1] == "model.bin"
        assert (work / command[command.index("-f") + 1]).read_bytes() == b"audio"
        (work / (command[command.index("-of") + 1] + ".txt")).write_text("Text", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(whisper_runtime.os, "link", no_link)
    monkeypatch.setattr(subprocess, "run", run)
    assert transcribe(tmp_path / "cli.exe", model, audio) == "Text"
    assert transcribe(tmp_path / "cli.exe", model, audio) == "Text"
    assert len(attempts) == 1
    whisper_runtime._clear_model_cache()


def test_cpu_transcribes_public_whisper_sample():
    paths = [
        os.environ.get(key)
        for key in ("KISZ_TEST_WHISPER_EXE", "KISZ_TEST_WHISPER_MODEL", "KISZ_TEST_WHISPER_SAMPLE")
    ]
    if all(path is None for path in paths):
        pytest.skip("Optionaler Test mit echter CLI, Modell und öffentlicher Audioaufnahme")
    assert all(paths), "Unvollständige Testkonfiguration"
    executable, model, audio = (Path(path) for path in paths)
    text = transcribe(executable, model, audio, language="en", threads=4, cpu_only=True)
    words = " ".join(text.lower().split())
    assert "ask not what your country" in words
