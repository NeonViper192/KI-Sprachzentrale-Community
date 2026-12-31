"""Exercise the actual Qt panel on Windows with synthetic input."""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows Qt panel")


def test_panel_appends_synthetic_sections_without_sending(tmp_path, monkeypatch, qt_application):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QCloseEvent, QWheelEvent

    from ki_sprachzentrale.ui import audio_panel

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = qt_application
    monkeypatch.setattr(audio_panel, "BASE", tmp_path)
    monkeypatch.setattr(audio_panel, "SETTINGS_FILE", tmp_path / "settings.json")
    monkeypatch.setattr(audio_panel.pyperclip, "paste", lambda: "")
    monkeypatch.setattr(audio_panel.pyperclip, "copy", Mock())
    monkeypatch.setattr(audio_panel.QTimer, "singleShot", lambda *args: None)
    monkeypatch.setattr(audio_panel.ShortcutListener, "start", lambda self: None)
    monkeypatch.setattr(audio_panel.AudioPanel, "insert_transcript", Mock())

    (tmp_path / "settings.json").write_text(
        '{"auto_send": true, "auto_insert": true, "vad_v24_initialized": true}', encoding="utf-8"
    )
    panel = audio_panel.AudioPanel()
    try:
        panel.show()
        app.processEvents()
        assert panel.pages.count() == 4
        assert panel.pages.tabToolTip(0) == "Aufnahme"
        assert panel.pages.tabToolTip(3) == "Sprachausgabe"
        assert panel.pages.tabBar().expanding()
        assert panel.settings_gear.width() == panel.favorites_button.width()
        assert panel.auto_long_dictation
        assert panel.long_button.isHidden()
        assert panel.big_editor_button.isHidden()
        assert panel.cancel_button.isHidden()
        assert [action.text() for action in panel.recovery_button.menu().actions()] == [
            "Entwurf-Verlauf / Wiederherstellen", "Sitzungsarchiv öffnen",
            "Editor als Text exportieren", "Diktatarchiv sichern (ZIP inkl. Audio)",
        ]
        assert isinstance(panel.sens_slider, audio_panel.StudioDial)
        assert isinstance(panel.pause_slider, audio_panel.StudioDial)
        assert panel.compact_preview.isHidden()
        panel.view_button.click()
        app.processEvents()
        assert panel.compact_panel.isVisible()
        assert not panel.scroll_area.isVisible()
        panel.transcript_box.setPlainText("Test " * 80)
        assert panel.transcript_box.minimumHeight() > 105
        assert not panel.compact_preview.isHidden()
        assert len(panel.compact_preview.text()) <= 242
        assert panel.compact_preview.text().startswith("… ")
        assert not panel.compact_mic_button.isChecked()
        assert panel.compact_mic_button.text() == "MIC AN"
        panel.recording = True
        panel.update_compact_state()
        assert panel.compact_mic_button.isChecked()
        assert panel.compact_mic_button.text() == "MIC AUS"
        assert "ON AIR" in panel.compact_on_air.text()
        panel.recording = False
        panel.update_compact_state()
        panel.compact_open_button.click()
        app.processEvents()
        assert panel.scroll_area.isVisible()
        assert not panel.compact_panel.isVisible()
        panel.transcript_box.clear()
        assert panel.transcript_box.minimumHeight() == 105
        assert panel.compact_preview.isHidden()
        assert panel.compact_open_button.isHidden()
        # Legacy auto-send settings have no effect on the simplified panel.
        assert not hasattr(panel, "auto_send_button")
        assert not hasattr(panel, "auto_insert_button")
        assert not hasattr(panel, "main_button")
        panel.tts_toggle.setChecked(True)
        assert not panel.tts_panel.isHidden()
        assert panel.voice_combo.currentText() == "Windows-Standardstimme"
        voice = Mock()
        panel.windows_voice = voice
        panel.tts_text.setPlainText("Beispiel <Text>")
        panel.tts_play_button.click()
        voice.Speak.assert_called_with("Beispiel <Text>", 17)
        panel.tts_stop_button.click()
        voice.Speak.assert_called_with("", 19)
        assert not panel.transcript_box.toPlainText()

        # A plain Windows install has no AudioDeviceCmdlets module.
        def missing_powershell_module(_command):
            raise RuntimeError("AudioDeviceCmdlets fehlt")

        monkeypatch.setattr(audio_panel, "powershell", missing_powershell_module)
        monkeypatch.setattr(audio_panel.sd, "default", SimpleNamespace(device=(1, 2)))
        monkeypatch.setattr(
            audio_panel.sd,
            "query_devices",
            lambda: [
                {"name": "USB-Mikrofon", "max_input_channels": 1},
                {"name": "Remote Audio", "max_input_channels": 1},
                {"name": "Lautsprecher", "max_input_channels": 0},
            ],
        )
        panel.refresh_devices()
        assert panel.mic_combo.count() == 2
        assert panel.find_microphone() == 1
        panel.mic_combo.setCurrentIndex(0)
        assert panel.find_microphone() == 0
        panel.refresh_devices()
        assert panel.find_microphone() == 0
        assert panel.speaker_combo.currentText() == "Windows-Standardausgabe"
        monkeypatch.setattr(audio_panel.sd, "query_devices", list)
        panel.refresh_devices()
        with pytest.raises(RuntimeError, match="Kein Mikrofon"):
            panel.find_microphone()

        before_value = panel.sens_slider.value()
        wheel = QWheelEvent(
            QPointF(), QPointF(), QPoint(), QPoint(0, 120),
            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.ScrollUpdate, False,
        )
        app.sendEvent(panel.sens_slider, wheel)
        assert panel.sens_slider.value() == before_value
        assert not wheel.isAccepted()
        # Scrolling over a focused device combo must not silently switch hardware.
        for combo in (panel.mic_combo, panel.speaker_combo):
            combo.clear()
            combo.addItems(["Gerät A", "Gerät B"])
            combo.setCurrentIndex(0)
            device_wheel = QWheelEvent(
                QPointF(), QPointF(), QPoint(), QPoint(0, -120),
                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.ScrollUpdate, False,
            )
            app.sendEvent(combo, device_wheel)
            assert combo.currentIndex() == 0
            assert not device_wheel.isAccepted()
        panel.mic_combo.setCurrentIndex(1)
        assert panel.mic_combo.currentIndex() == 1
        panel.set_long_dictation(True)
        # Keep synthetic paths short on Windows CI and sandboxed hosts.
        panel.session_archive = tmp_path / "s"
        panel.ensure_session()
        original_count = panel.vad_sent_count
        panel.queue_utterance([audio_panel.np.zeros((800, 1), dtype=audio_panel.np.int16)])
        assert len(panel.vad_pending) == 1, panel.status.text()
        saved_audio = panel.vad_pending.pop()
        assert saved_audio.is_file()
        assert not saved_audio.with_name(saved_audio.name + ".partial").exists()
        assert panel.vad_sent_count == original_count + 1
        def fail_spool(*_args):
            raise OSError("Datenträger voll")
        monkeypatch.setattr(audio_panel, "write_wav_segment", fail_spool)
        panel.queue_utterance([audio_panel.np.zeros((800, 1), dtype=audio_panel.np.int16)])
        assert not panel.vad_pending
        assert panel.vad_sent_count == original_count + 1
        assert "Datenträger voll" in panel.status.text()
        for index, text in enumerate(("Erster Abschnitt", "Zweiter Abschnitt"), start=1):
            audio_path = panel.session_audio_dir / f"segment-{index}.wav"
            panel.transcription_finished(text, str(audio_path))

        expected = "Erster Abschnitt\nZweiter Abschnitt"
        assert panel.transcript_box.toPlainText() == expected
        assert (panel.draft_folder / "Aktueller-Entwurf.txt").read_text(
            encoding="utf-8"
        ) == expected
        assert (panel.session_text_dir / "segment-1.txt").read_text(
            encoding="utf-8"
        ) == "Erster Abschnitt"
        journal = panel.session_audio_dir.parent / "Abschnitte.jsonl"
        with journal.open("ab") as stream:
            stream.write(b'{"text":"Abbruch')
        before = journal.read_bytes()
        panel.transcript_box.setPlainText("Ungesicherte Bearbeitung")
        monkeypatch.setattr(
            audio_panel.QInputDialog,
            "getItem",
            lambda *args: (f"Sitzungsjournal: {panel.session_id}", True),
        )
        monkeypatch.setattr(
            audio_panel.QMessageBox,
            "question",
            lambda *args: audio_panel.QMessageBox.StandardButton.Yes,
        )
        panel.restore_draft()
        assert panel.transcript_box.toPlainText() == expected
        assert journal.read_bytes() == before
        assert "Ungesicherte Bearbeitung" in {
            path.read_text(encoding="utf-8") for path in panel.draft_folder.glob("Entwurf-*.txt")
        }

        # A locked clipboard must not prevent the next saved audio section from running.
        panel.session_id = None
        panel.ensure_session()
        clipboard_audio = panel.session_audio_dir / "segment-clipboard.wav"
        clipboard_audio.touch()
        failed_copy = Mock(side_effect=RuntimeError("Zwischenablage gesperrt"))
        scheduled = Mock()
        monkeypatch.setattr(audio_panel.pyperclip, "copy", failed_copy)
        monkeypatch.setattr(audio_panel.QTimer, "singleShot", scheduled)
        panel.transcription_finished("Text trotz Zwischenablagefehler", str(clipboard_audio))
        assert "Text trotz Zwischenablagefehler" in panel.transcript_box.toPlainText()
        assert (panel.session_text_dir / "segment-clipboard.txt").read_text(
            encoding="utf-8"
        ) == "Text trotz Zwischenablagefehler"
        assert "Zwischenablage nicht verfügbar" in panel.status.text()
        scheduled.assert_called_with(0, panel.process_next_utterance)
        monkeypatch.setattr(audio_panel.pyperclip, "copy", Mock())

        def fail_save(*args):
            raise PermissionError("Testfehler")

        monkeypatch.setattr(audio_panel, "save_draft", fail_save)
        panel.transcript_box.setPlainText("Bei Schreibfehler erhalten")
        panel.new_dictation_session()
        assert panel.transcript_box.toPlainText() == "Bei Schreibfehler erhalten"
        event = QCloseEvent()
        panel.closeEvent(event)
        assert not event.isAccepted()
        panel.insert_transcript.assert_not_called()

        opened = Mock()
        monkeypatch.setattr(audio_panel, "launch_favorite", opened)
        panel.voice_favorites = {"music": "https://example.com"}
        assert panel.save_settings()
        monkeypatch.setattr(
            audio_panel.QMessageBox, "question", lambda *args: audio_panel.QMessageBox.StandardButton.No
        )
        panel.command_transcription_ready("Öffne music!")
        opened.assert_not_called()
        monkeypatch.setattr(
            audio_panel.QMessageBox, "question", lambda *args: audio_panel.QMessageBox.StandardButton.Yes
        )
        panel.command_transcription_ready("Öffne music!")
        opened.assert_called_once_with("https://example.com")
        opened.reset_mock()
        panel.quick_targets["jellyfin"] = "https://example.com/jellyfin"
        monkeypatch.setattr(
            audio_panel.QMessageBox, "question", lambda *args: audio_panel.QMessageBox.StandardButton.No
        )
        panel.command_transcription_ready("Öffne jellyfin")
        opened.assert_not_called()
        monkeypatch.setattr(
            audio_panel.QMessageBox, "question", lambda *args: audio_panel.QMessageBox.StandardButton.Yes
        )
        panel.command_transcription_ready("Öffne jellyfin")
        opened.assert_called_once_with("https://example.com/jellyfin")
        opened.reset_mock()
        panel.firefox_dashboard_url = "https://example.com/dashy"
        monkeypatch.setattr(
            audio_panel.QMessageBox, "question", lambda *args: audio_panel.QMessageBox.StandardButton.No
        )
        panel.command_transcription_ready("Öffne Dashy")
        opened.assert_not_called()
        monkeypatch.setattr(
            audio_panel.QMessageBox, "question", lambda *args: audio_panel.QMessageBox.StandardButton.Yes
        )
        panel.command_transcription_ready("Öffne Dashy")
        opened.assert_called_once_with("https://example.com/dashy")
        reopened = audio_panel.AudioPanel()
        try:
            assert reopened.voice_favorites == {"music": "https://example.com"}
        finally:
            reopened.close()
            reopened.deleteLater()
    finally:
        panel.close()
        panel.deleteLater()
        app.processEvents()


@pytest.mark.parametrize("with_tray", [False, True])
def test_window_lifecycle_prefers_tray_only_when_available(tmp_path, monkeypatch, with_tray):
    from ki_sprachzentrale.ui import audio_panel

    executable = tmp_path / "whisper.exe"
    model = tmp_path / "model.bin"
    executable.touch()
    model.touch()
    monkeypatch.setenv("KISZ_WHISPER_EXE", str(executable))
    monkeypatch.setenv("KISZ_WHISPER_MODEL", str(model))
    monkeypatch.setattr(audio_panel, "BASE", tmp_path)
    monkeypatch.setattr(audio_panel, "WHISPER", audio_panel.WHISPER)
    monkeypatch.setattr(audio_panel, "MODEL", audio_panel.MODEL)
    app = Mock()
    app.exec.return_value = 0
    monkeypatch.setattr(audio_panel, "QApplication", Mock(return_value=app))
    panel = Mock(tray=object() if with_tray else None)
    monkeypatch.setattr(audio_panel, "AudioPanel", Mock(return_value=panel))

    assert audio_panel.run_panel(minimized=True) == 0
    app.setQuitOnLastWindowClosed.assert_called_once_with(not with_tray)
    assert panel.show.called is not with_tray

