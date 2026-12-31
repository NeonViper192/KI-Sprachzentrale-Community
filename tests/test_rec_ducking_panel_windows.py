"""REC audio ducking uses synthetic Windows sessions, never the real mixer."""

import sys
from unittest.mock import Mock

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows Qt panel")


def test_rec_ducking_starts_and_restores_with_recording(tmp_path, monkeypatch, qt_application):
    from ki_sprachzentrale.ui import audio_panel

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = qt_application
    monkeypatch.setattr(audio_panel, "BASE", tmp_path)
    monkeypatch.setattr(audio_panel, "SETTINGS_FILE", tmp_path / "settings.json")
    monkeypatch.setattr(audio_panel.QTimer, "singleShot", lambda *args: None)
    monkeypatch.setattr(audio_panel.ShortcutListener, "start", lambda self: None)
    monkeypatch.setattr(audio_panel.QMessageBox, "warning", lambda *args: pytest.fail(str(args[1:])))
    panel = audio_panel.AudioPanel()
    stream = Mock()
    monkeypatch.setattr(audio_panel, "open_input_stream", lambda *args: stream)
    monkeypatch.setattr(panel, "find_microphone", lambda: None)
    sessions = []

    class Session:
        process_name = "spotify.exe"
        volume = 0.8
        muted = False

        def get_volume(self): return self.volume
        def set_volume(self, value): self.volume = value
        def get_mute(self): return self.muted
        def set_mute(self, value): self.muted = value

    music = Session()
    sessions.append(music)
    panel.ducking_controller = audio_panel.RecordingDucker(lambda: sessions)
    try:
        assert not panel.ducking_toggle.isChecked()
        panel.ducking_toggle.setChecked(True)
        panel.ducking_apps_edit.setText("spotify.exe")
        panel.change_ducking_apps()
        panel.start_recording()
        assert panel.recording and music.volume == 0.15
        panel.stop_recording()
        assert not panel.recording and music.volume == 0.8
        stream.stop.assert_called_once()
        stream.close.assert_called_once()
        assert (tmp_path / "settings.json").is_file()
    finally:
        panel._stop_ducking()
        panel.close()
        app.processEvents()


def test_microphone_failure_does_not_leave_audio_ducked(tmp_path, monkeypatch, qt_application):
    from ki_sprachzentrale.ui import audio_panel

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = qt_application
    monkeypatch.setattr(audio_panel, "BASE", tmp_path)
    monkeypatch.setattr(audio_panel, "SETTINGS_FILE", tmp_path / "settings.json")
    monkeypatch.setattr(audio_panel.QTimer, "singleShot", lambda *args: None)
    monkeypatch.setattr(audio_panel.ShortcutListener, "start", lambda self: None)
    monkeypatch.setattr(audio_panel.QMessageBox, "warning", lambda *args: None)
    panel = audio_panel.AudioPanel()
    controller = Mock()
    panel.ducking_controller = controller
    panel.ducking_enabled = True
    monkeypatch.setattr(panel, "find_microphone", lambda: None)
    monkeypatch.setattr(audio_panel, "open_input_stream", Mock(side_effect=OSError("test microphone")))
    try:
        panel.start_recording()
        assert not panel.recording
        controller.stop.assert_called_once()
        controller.start.assert_not_called()
    finally:
        panel.close()
        app.processEvents()
