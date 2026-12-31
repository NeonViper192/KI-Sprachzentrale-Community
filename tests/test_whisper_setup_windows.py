import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows Qt dialog")


def test_dialog_saves_both_selected_paths(tmp_path, monkeypatch, qt_application):
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLineEdit

    from ki_sprachzentrale.audio.whisper_paths import WhisperPaths, load_whisper_paths
    from ki_sprachzentrale.ui.whisper_setup import select_local_whisper

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    executable = tmp_path / "whisper.exe"
    model = tmp_path / "model.bin"
    executable.touch()
    model.touch()
    root = tmp_path / "profile"

    def save_dialog(dialog):
        fields = dialog.findChildren(QLineEdit)
        fields[0].setText(str(executable))
        fields[1].setText(str(model))
        buttons = dialog.findChild(QDialogButtonBox)
        buttons.button(QDialogButtonBox.StandardButton.Save).click()
        return dialog.result()

    monkeypatch.setattr(QDialog, "exec", save_dialog)
    paths = select_local_whisper(root, load_whisper_paths(root, {}))
    assert paths == WhisperPaths(executable, model)
    assert load_whisper_paths(root, {}) == paths
    qt_application.processEvents()


def test_download_button_stores_paths_after_consent(tmp_path, monkeypatch, qt_application):
    from PySide6.QtCore import QObject, QTimer, Signal
    from PySide6.QtWidgets import QMessageBox

    from ki_sprachzentrale.audio.whisper_paths import WhisperPaths, load_whisper_paths
    from ki_sprachzentrale.ui import whisper_setup

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    executable = tmp_path / "whisper.exe"
    model = tmp_path / "model.bin"
    executable.touch()
    model.touch()
    root = tmp_path / "profile"

    monkeypatch.setattr(whisper_setup, "download_whisper", lambda *_: executable)
    monkeypatch.setattr(whisper_setup, "download_model", lambda *_: model)

    class ImmediateDownload(QObject):
        paths_ready = Signal(object)
        problem = Signal(str)

        def __init__(self, _root, parent, _model_name):
            super().__init__(parent)

        def start(self):
            QTimer.singleShot(0, lambda: self.paths_ready.emit(WhisperPaths(executable, model)))

        def wait(self):
            return True

    monkeypatch.setattr(whisper_setup, "_DownloadThread", ImmediateDownload)
    dialog = whisper_setup._WhisperDialog(root, load_whisper_paths(root, {}))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    dialog.download()
    assert dialog.worker is None
    assert not root.exists()

    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    timeout = QTimer(dialog)
    timeout.setSingleShot(True)
    timeout.timeout.connect(lambda: dialog.done(0))
    timeout.start(5000)
    QTimer.singleShot(0, dialog.download)
    assert dialog.exec() == 1
    timeout.stop()
    assert load_whisper_paths(root, {}) == WhisperPaths(executable, model)
    qt_application.processEvents()


def test_setup_recommends_without_network_and_reports_offline(tmp_path, monkeypatch, qt_application):
    import urllib.error

    from ki_sprachzentrale.app.hardware import Hardware
    from ki_sprachzentrale.audio.whisper_paths import load_whisper_paths
    from ki_sprachzentrale.ui import whisper_setup

    monkeypatch.setattr(whisper_setup, "detect_hardware", lambda *args, **kwargs: Hardware(
        ram_bytes=16 * 1024**3, free_bytes=4 * 1024**3, logical_cpus=8
    ))
    monkeypatch.setattr(whisper_setup.platform, "machine", lambda: "AMD64")
    root = tmp_path / "profile"
    dialog = whisper_setup._WhisperDialog(root, load_whisper_paths(root, {}))
    assert dialog.model_choice.currentData() == "small"
    assert not root.exists()

    def offline(_root):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(whisper_setup, "download_whisper", offline)
    worker = whisper_setup._DownloadThread(root, dialog, "small")
    errors = []
    worker.problem.connect(errors.append)
    worker.run()
    assert errors and "Internetverbindung" in errors[0]
    assert not root.exists()
    dialog.close()
    dialog.deleteLater()

