import os
from pathlib import Path

import pytest

from ki_sprachzentrale.app import hardware


def test_recommends_multilingual_model_with_cpu_fallback():
    gib = 1024**3
    assert hardware.recommend_model(hardware.Hardware()) == "ggml-base.bin"
    assert hardware.recommend_model(hardware.Hardware(free_bytes=0)) is None
    assert hardware.recommend_model(hardware.Hardware(ram_bytes=8 * gib, free_bytes=gib)) == "ggml-small.bin"
    assert hardware.recommend_model(hardware.Hardware(ram_bytes=16 * gib, free_bytes=128 * 1024**2)) is None
    assert "CUDA erst nach" in hardware.format_hardware(hardware.Hardware(gpu=("NVIDIA Test",)))
    assert hardware.recommend_model(
        hardware.Hardware(ram_bytes=16 * gib, free_bytes=gib, logical_cpus=2)
    ) == "ggml-base.bin"
    assert hardware.recommend_model(hardware.Hardware(free_bytes=400 * 1024**2)) is None


def test_reports_without_creating_a_profile(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        hardware,
        "_windows_hardware",
        lambda: {"cpu": " Test CPU ", "gpu": ["Intel", "NVIDIA"], "ram_bytes": 16 * 1024**3},
    )
    monkeypatch.setattr(hardware, "_microphones", lambda: ("Testmikrofon",))
    profile_dir = tmp_path / "new" / "profile"

    result = hardware.detect_hardware(profile_dir)

    assert result.cpu == ("Test CPU",)
    assert result.gpu == ("Intel", "NVIDIA")
    assert result.ram_bytes == 16 * 1024**3
    assert result.free_bytes > 0
    assert result.microphones == ("Testmikrofon",)
    assert not profile_dir.exists()


def test_setup_detection_can_skip_audio_devices(tmp_path, monkeypatch):
    monkeypatch.setattr(hardware, "_windows_hardware", dict)

    def forbidden():
        raise AssertionError("Audio devices should not be queried during setup")

    monkeypatch.setattr(hardware, "_microphones", forbidden)
    result = hardware.detect_hardware(tmp_path / "profile", include_microphones=False)
    assert result.microphones == ()
    assert not (tmp_path / "profile").exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows native hardware smoke test")
def test_windows_reports_cpu_and_memory():
    info = hardware._windows_hardware()
    assert info.get("cpu")
    assert info.get("ram_bytes", 0) > 0

