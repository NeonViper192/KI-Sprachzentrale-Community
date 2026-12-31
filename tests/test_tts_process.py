"""Local subprocess tests for speech generation without audio hardware."""

import sys

import pytest

QtCore = pytest.importorskip("PySide6.QtCore")

from ki_sprachzentrale.audio.tts_process import SpeechProcess


@pytest.fixture(scope="module")
def qt_core(qt_application):
    return qt_application


def await_result(runner, start):
    results = []
    loop = QtCore.QEventLoop()
    timer = QtCore.QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)

    def completed(success, message):
        results.append((success, message))
        loop.quit()

    runner.completed.connect(completed)
    timer.start(10000)
    QtCore.QTimer.singleShot(0, start)
    loop.exec()
    timer.stop()
    runner.completed.disconnect(completed)
    assert results, "Speech process did not finish"
    return results[0]


def test_speech_process_transfers_unicode_without_blocking(tmp_path, qt_core):
    runner = SpeechProcess(qt_core)
    script = "import sys; from pathlib import Path; Path('result').write_bytes(sys.stdin.buffer.read())"
    success, _ = await_result(runner, lambda: runner.start(
        sys.executable, ["-c", script], "Grüße " * 8000, str(tmp_path)
    ))
    assert success
    assert (tmp_path / "result").read_text(encoding="utf-8") == "Grüße " * 8000


def test_speech_process_reports_missing_program(tmp_path, qt_core):
    runner = SpeechProcess(qt_core)
    success, message = await_result(runner, lambda: runner.start(
        str(tmp_path / "missing.exe"), [], "Test", str(tmp_path)
    ))
    assert not success and message


def test_speech_process_reports_failure(tmp_path, qt_core):
    runner = SpeechProcess(qt_core)
    success, message = await_result(runner, lambda: runner.start(
        sys.executable, ["-c", "import sys; sys.stderr.write('failure'); sys.exit(2)"],
        "Test", str(tmp_path)
    ))
    assert not success and "failure" in message


def test_stop_suppresses_late_completion_and_allows_restart(tmp_path, qt_core):
    runner = SpeechProcess(qt_core)
    results = []
    runner.completed.connect(lambda *args: results.append(args))
    runner.start(sys.executable, ["-c", "import time; time.sleep(30)"], "Test", str(tmp_path))
    runner.stop()
    qt_core.processEvents()
    assert not results
    assert await_result(runner, lambda: runner.start(
        sys.executable, ["-c", "pass"], "Test", str(tmp_path)
    ))[0]
    assert len(results) == 1
