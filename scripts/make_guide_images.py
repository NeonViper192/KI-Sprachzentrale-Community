"""Render annotated guide screenshots with a disposable profile and no audio."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "packaging/windows/Hilfe-Bilder"


def main() -> None:
    (ROOT / ".tools").mkdir(exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="guide-", dir=ROOT / ".tools") as temp:
        os.environ["LOCALAPPDATA"] = str(Path(temp).resolve())
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPen
        from PySide6.QtWidgets import (
            QApplication,
            QComboBox,
            QDialog,
            QLineEdit,
            QPushButton,
            QSpinBox,
            QTableWidget,
            QTableWidgetItem,
        )

        from ki_sprachzentrale.ui import audio_panel

        app = QApplication.instance() or QApplication([])
        for font in ("segoeui.ttf", "segoeuib.ttf", "seguisym.ttf"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"]) / "Fonts" / font))
        app.setFont(QFont("Segoe UI", 10))

        def capture(widget, name, markers):
            app.processEvents()
            pixmap = widget.grab()
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            font = QFont("Segoe UI", 10)
            font.setBold(True)
            painter.setFont(font)
            for number, target in markers:
                point = target.mapTo(widget, QPoint(0, 0))
                x = max(13, point.x() - 11)
                y = max(13, point.y() + min(14, target.height() // 2))
                if not (x < pixmap.width() - 12 and y < pixmap.height() - 12):
                    raise ValueError(f"{name}: Markierung {number} liegt außerhalb")
                painter.setPen(QPen(QColor("#17191c"), 2))
                painter.setBrush(QColor("#ffcf34"))
                painter.drawEllipse(QPoint(x, y), 12, 12)
                painter.setPen(QColor("#17191c"))
                painter.drawText(x - 12, y - 12, 24, 24, Qt.AlignmentFlag.AlignCenter, str(number))
            painter.end()
            if not pixmap.save(str(OUTPUT / f"{name}.png"), "PNG"):
                raise OSError("Bild konnte nicht gespeichert werden.")

        def voices(panel):
            panel.voice_combo.clear()
            panel.voice_combo.addItem("Windows-Standardstimme", None)

        with (
            patch.object(audio_panel.ShortcutListener, "start", lambda self: None),
            patch.object(audio_panel.AudioPanel, "setup_tray", lambda self: None),
            patch.object(audio_panel.AudioPanel, "load_voices", voices),
            patch.object(audio_panel.QTimer, "singleShot", lambda *args: None),
        ):
            panel = audio_panel.AudioPanel()
            panel.meter_timer.stop()
            panel.focus_timer.stop()
            panel.save_draft_timer.stop()
            panel.resize(860, 900)
            panel.show()
            app.processEvents()
            panel.transcript_box.setPlainText("Beispiel für ein lokales Diktat.")
            panel.save_draft_timer.stop()
            capture(panel, "01-sprache", [
                (1, panel.view_button), (2, panel.pages.tabBar()), (3, panel.gaming_button),
                (4, panel.record_button), (5, panel.ducking_toggle), (6, panel.transcript_box),
            ])
            panel.toggle_compact_view()
            panel.preview_fade.stop()
            panel.preview_effect.setOpacity(1)
            app.processEvents()
            capture(panel, "02-overlay", [
                (1, panel.view_button), (2, panel.compact_mic_button),
                (3, panel.compact_on_air), (4, panel.compact_preview),
                (5, panel.compact_open_button),
            ])
            panel.toggle_compact_view()
            panel.resize(860, 900)
            panel.pages.setCurrentIndex(1)
            panel.enhancer_toggle.setChecked(True)
            panel.scroll_area.verticalScrollBar().setValue(0)
            capture(panel, "03-prompts", [
                (1, panel.pages.tabBar()), (2, panel.enhancer_toggle),
                (3, panel.enhancer_button), (4, panel.enhanced_box),
                (5, panel.enhancer_model_edit),
            ])
            panel.pages.setCurrentIndex(2)
            panel.config_button.setChecked(True)
            for combo, label in ((panel.mic_combo, "Beispiel-Mikrofon"),
                                 (panel.speaker_combo, "Beispiel-Lautsprecher")):
                combo.blockSignals(True)
                combo.clear()
                combo.addItem(label)
                combo.blockSignals(False)
            panel.scroll_area.verticalScrollBar().setValue(0)
            capture(panel, "04-werkzeuge", [
                (1, panel.pages.tabBar()), (2, panel.config_button),
                (3, panel.design_settings_button), (4, panel.sens_slider),
                (5, panel.mic_combo), (6, panel.speaker_combo),
            ])
            panel.pages.setCurrentIndex(3)
            panel.scroll_area.verticalScrollBar().setValue(0)
            panel.tts_text.setPlainText("Dies ist ein Beispiel zum Vorlesen.")
            capture(panel, "05-vorlesen", [
                (1, panel.pages.tabBar()), (2, panel.tts_text),
                (3, panel.voice_combo), (4, panel.tts_play_button), (5, panel.tts_stop_button),
            ])

            def settings_dialog(dialog):
                dialog.show()
                app.processEvents()
                combo = dialog.findChild(QComboBox)
                spins = dialog.findChildren(QSpinBox)
                colors = [b for b in dialog.findChildren(QPushButton)
                          if b.text().startswith("background:")]
                edits = dialog.findChildren(QLineEdit)
                dashboard = next(e for e in edits if e.placeholderText().startswith("z.B. https://dashboard"))
                favorite = next(e for e in edits if e.placeholderText().startswith("Webadresse"))
                capture(dialog, "06-einstellungen", [
                    (1, combo), (2, spins[0]), (3, spins[1]), (4, colors[0]),
                    (5, dashboard), (6, favorite),
                ])
                dialog.reject()
                return 0

            with patch.object(QDialog, "exec", settings_dialog):
                panel.open_settings_dialog()

            def favorites_dialog(dialog):
                table = dialog.findChild(QTableWidget)
                table.setItem(0, 0, QTableWidgetItem("Dokumentation"))
                table.setItem(0, 1, QTableWidgetItem("https://example.org"))
                dialog.show()
                buttons = {b.text(): b for b in dialog.findChildren(QPushButton)}
                capture(dialog, "07-sprachbefehle", [
                    (1, table), (2, buttons["Zeile hinzufügen"]),
                    (3, buttons["Windows-App auswählen"]), (4, buttons["Ziel testen"]),
                    (5, buttons["Speichern"]),
                ])
                dialog.reject()
                return 0

            with patch.object(QDialog, "exec", favorites_dialog):
                panel.open_voice_favorites()
            panel.hide()
    print(OUTPUT)


if __name__ == "__main__":
    main()
