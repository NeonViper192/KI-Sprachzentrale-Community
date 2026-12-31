import queue
import sys
from unittest.mock import Mock

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows panel")


def test_export_uses_current_editor_text(tmp_path, monkeypatch):
    from ki_sprachzentrale.ui import audio_panel

    panel = Mock()
    panel.transcript_box.toPlainText.return_value = "Synthetischer Text"
    target = tmp_path / "export.txt"
    monkeypatch.setattr(audio_panel.QFileDialog, "getSaveFileName", lambda *args: (str(target), ""))
    audio_panel.AudioPanel.export_transcript(panel)
    assert target.read_text(encoding="utf-8") == "Synthetischer Text"
    panel.set_status.assert_called_once()


def test_backup_waits_for_recording_and_restores_controls(tmp_path, monkeypatch):
    from ki_sprachzentrale.ui import audio_panel

    root = tmp_path / "archive"
    root.mkdir()
    (root / "Entwurf-1.txt").write_text("Test", encoding="utf-8")
    target = tmp_path / "backup.zip"
    monkeypatch.setattr(audio_panel.QFileDialog, "getSaveFileName", lambda *args: (str(target), ""))
    panel = Mock()
    panel.backup_worker = None
    panel.recording = True
    panel.processing = False
    panel.vad_pending = []
    panel.backup_results = queue.Queue()
    panel.draft_folder = root
    panel.save_long_draft.return_value = True
    panel.transcript_box.isReadOnly.return_value = False
    audio_panel.AudioPanel.start_backup(panel)
    assert not target.exists()
    panel.recording = False
    audio_panel.AudioPanel.start_backup(panel)
    panel.backup_worker.join(timeout=10)
    assert target.exists()
    audio_panel.AudioPanel.check_backup_result(panel)
    assert panel.backup_worker is None
    panel.transcript_box.setReadOnly.assert_any_call(False)
