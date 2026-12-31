"""Set up existing or verified local Whisper files from the Windows UI."""

import platform
import zipfile
from pathlib import Path

from PySide6.QtCore import QThread, Signal, Slot
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QWidget,
)

from ki_sprachzentrale.app.hardware import Hardware, detect_hardware, recommend_model
from ki_sprachzentrale.audio.model_download import MODELS, describe_download_error, download_model
from ki_sprachzentrale.audio.whisper_download import download_whisper
from ki_sprachzentrale.audio.whisper_paths import (
    WhisperPaths,
    save_whisper_paths,
    suggest_existing_paths,
)


class _DownloadThread(QThread):
    paths_ready = Signal(object)
    problem = Signal(str)

    def __init__(self, root: Path, parent: QWidget, model_name: str):
        super().__init__(parent)
        self.root = root
        self.model_name = model_name

    def run(self):
        try:
            self.paths_ready.emit(
                WhisperPaths(download_whisper(self.root), download_model(self.root, self.model_name))
            )
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
            self.problem.emit(describe_download_error(error))


class _WhisperDialog(QDialog):
    def __init__(self, root: Path, current: WhisperPaths):
        super().__init__()
        self.root = root
        suggested = suggest_existing_paths(root, current)
        self.selected = None
        self.worker = None
        self.busy = False
        self.setWindowTitle("Lokales Whisper einrichten")
        self.setMinimumWidth(560)
        self.form = QFormLayout(self)
        self.inputs = QWidget()
        fields = QFormLayout(self.inputs)
        instructions = QLabel(
            "1. CPU-Modell wählen. 2. Whisper und Modell herunterladen bestätigen. "
            "Die geprüften Dateien werden anschließend automatisch gespeichert. "
            "Internet ist nur für den Download nötig."
        )
        instructions.setWordWrap(True)
        fields.addRow(instructions)
        manual = QLabel("Alternativ vorhandene Whisper-CLI und eine mehrsprachige BIN-Datei auswählen und speichern.")
        manual.setWordWrap(True)
        fields.addRow(manual)
        try:
            hardware = detect_hardware(root, include_microphones=False)
        except (OSError, RuntimeError):
            hardware = Hardware()
        recommended = recommend_model(hardware)
        self.model_choice = QComboBox()
        for key in ("base", "small"):
            model = MODELS[key]
            self.model_choice.addItem(f"{key} · {model.size / 1024**2:.0f} MiB", key)
        if recommended == "ggml-small.bin":
            self.model_choice.setCurrentIndex(1)
        fields.addRow("CPU-Modell", self.model_choice)
        supported = platform.machine().lower() in {"amd64", "x86_64"}
        recommendation = recommended or "zu wenig freier Speicher"
        hardware_label = QLabel(
            f"Empfehlung: {recommendation} · RAM {hardware.ram_bytes / 1024**3:.1f} GiB"
            if hardware.ram_bytes else f"Empfehlung: {recommendation} · RAM unbekannt"
        )
        hardware_label.setWordWrap(True)
        fields.addRow(hardware_label)
        if any("nvidia" in name.casefold() for name in hardware.gpu):
            gpu_hint = QLabel("NVIDIA erkannt. CUDA kann später mit einer geprüften Whisper-EXE genutzt werden.")
            gpu_hint.setWordWrap(True)
            fields.addRow(gpu_hint)
        self.download_button = QPushButton("Whisper und Modell herunterladen")
        self.download_button.setEnabled(supported and recommended is not None)
        if not supported:
            hardware_label.setText(hardware_label.text() + " · Automatischer Download benötigt Windows x64.")
        self.download_button.clicked.connect(self.download)
        fields.addRow(self.download_button)

        self.executable = self.add_path(fields, "Whisper-CLI", suggested.executable, "*.exe")
        self.model = self.add_path(fields, "Sprachmodell", suggested.model, "*.bin")
        if suggested != current:
            hint = QLabel("Vorhandene Dateien vorgeschlagen. Bitte die Pfade prüfen und erst dann speichern.")
            hint.setWordWrap(True)
            fields.addRow(hint)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        fields.addRow(buttons)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        self.form.addRow(self.inputs)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        self.form.addRow(self.progress)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.form.addRow(self.status)

    def add_path(self, form, label: str, path: Path, filter_text: str) -> QLineEdit:
        row = QHBoxLayout()
        field = QLineEdit(str(path))
        field.setAccessibleName(label)
        button = QPushButton("Durchsuchen …")

        def browse():
            selected, _ = QFileDialog.getOpenFileName(self, label, field.text(), filter_text)
            if selected:
                field.setText(selected)

        button.clicked.connect(browse)
        row.addWidget(field)
        row.addWidget(button)
        form.addRow(label, row)
        return field

    def download(self):
        model_name = self.model_choice.currentData()
        mib = MODELS[model_name].size / 1024**2
        choice = QMessageBox.question(
            self,
            "Whisper herunterladen",
            f"Whisper CPU von GitHub und das Modell {model_name} von Hugging Face "
            f"({mib:.0f} MiB) herunterladen? Beide stehen unter MIT-Lizenz.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return

        self.busy = True
        self.inputs.setEnabled(False)
        self.progress.show()
        self.status.setText("Lade Whisper und Sprachmodell herunter und prüfe die Dateien …")
        self.worker = _DownloadThread(self.root, self, model_name)
        self.worker.paths_ready.connect(self.download_finished)
        self.worker.problem.connect(self.download_failed)
        self.worker.start()

    @Slot(object)
    def download_finished(self, paths: WhisperPaths):
        self.worker.wait()
        self.reset_download()
        self.executable.setText(str(paths.executable))
        self.model.setText(str(paths.model))
        self.save()

    @Slot(str)
    def download_failed(self, error: str):
        self.worker.wait()
        self.reset_download()
        self.status.setText("Download fehlgeschlagen. Du kannst es erneut versuchen.")
        QMessageBox.warning(self, "Whisper herunterladen", error)

    def reset_download(self):
        self.busy = False
        self.inputs.setEnabled(True)
        self.progress.hide()
        self.status.clear()

    def reject(self):
        if not self.busy:
            super().reject()

    def closeEvent(self, event):
        if self.busy:
            event.ignore()
        else:
            super().closeEvent(event)

    def save(self):
        paths = WhisperPaths(Path(self.executable.text().strip()), Path(self.model.text().strip()))
        try:
            save_whisper_paths(self.root, paths)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Whisper einrichten", str(error))
            return
        self.selected = paths
        self.accept()


def select_local_whisper(root: Path, current: WhisperPaths) -> WhisperPaths | None:
    dialog = _WhisperDialog(root, current)
    dialog.exec()
    return dialog.selected

