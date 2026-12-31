"""Exercise abrupt process termination with synthetic local state only."""

import os
import subprocess
import sys
import time

import pytest

from ki_sprachzentrale.audio.ducking import RecordingDucker


def wait_for_marker(process, marker):
    deadline = time.monotonic() + 15
    while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert marker.exists(), "Child did not reach the test checkpoint"


def child_process(script, directory):
    return subprocess.Popen([sys.executable, "-c", script, str(directory)], env=os.environ.copy())


def test_hard_exit_recovers_synthetic_volume(tmp_path):
    script = """
import sys, time
from pathlib import Path
from ki_sprachzentrale.audio.ducking import RecordingDucker
root = Path(sys.argv[1])
class Session:
    process_name = "music.exe"
    identity = (123, 1234.5, "test-session")
    def get_volume(self): return float((root / "volume").read_text())
    def set_volume(self, value): (root / "volume").write_text(str(value))
    def get_mute(self): return False
session = Session()
controller = RecordingDucker(lambda: [session], root / "journal.json")
controller.start(["music.exe"])
(root / "ready").touch()
time.sleep(60)
"""
    (tmp_path / "volume").write_text("0.8")
    process = child_process(script, tmp_path)
    try:
        wait_for_marker(process, tmp_path / "ready")
    finally:
        process.kill()
        process.wait(timeout=10)

    class Session:
        process_name = "music.exe"
        identity = (123, 1234.5, "test-session")

        def get_volume(self):
            return float((tmp_path / "volume").read_text())

        def set_volume(self, value):
            (tmp_path / "volume").write_text(str(value))

        def get_mute(self):
            return False

    assert RecordingDucker(lambda: [Session()], tmp_path / "journal.json").recover() == 1
    assert float((tmp_path / "volume").read_text()) == 0.8


def test_instance_lock_rejects_second_process_and_recovers_after_kill(tmp_path):
    pytest.importorskip("PySide6.QtCore")
    from ki_sprachzentrale.app.instance_lock import acquire_instance_lock

    script = """
import sys, time
from pathlib import Path
from ki_sprachzentrale.app.instance_lock import acquire_instance_lock
root = Path(sys.argv[1])
lock = acquire_instance_lock(root)
assert lock is not None
(root / "ready").touch()
time.sleep(60)
"""
    process = child_process(script, tmp_path)
    try:
        wait_for_marker(process, tmp_path / "ready")
        assert acquire_instance_lock(tmp_path) is None
    finally:
        process.kill()
        process.wait(timeout=10)
    lock = acquire_instance_lock(tmp_path)
    assert lock is not None
    lock.unlock()
