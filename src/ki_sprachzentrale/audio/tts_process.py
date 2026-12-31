"""Asynchronous local speech synthesis process with explicit cancellation."""

from PySide6.QtCore import QObject, QProcess, Signal


class SpeechProcess(QObject):
    completed = Signal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process = None
        self._input = b""
        self._errors = b""

    def start(self, program: str, arguments: list[str], text: str, directory: str):
        self.stop()
        process = QProcess(self)
        self._process = process
        self._input = text.encode("utf-8")
        self._errors = b""
        process.setWorkingDirectory(directory)
        process.setProgram(program)
        process.setArguments(arguments)
        process.started.connect(lambda: self._send_input(process))
        process.readyReadStandardError.connect(lambda: self._read_errors(process))
        process.readyReadStandardOutput.connect(lambda: process.readAllStandardOutput())
        process.errorOccurred.connect(lambda error: self._error(process, error))
        process.finished.connect(lambda code, status: self._finished(process, code, status))
        process.start()

    def _send_input(self, process):
        if self._process is process:
            process.write(self._input)
            self._input = b""
            process.closeWriteChannel()

    def _read_errors(self, process):
        data = bytes(process.readAllStandardError())
        if self._process is process:
            self._errors = (self._errors + data)[-1200:]

    def _error(self, process, error):
        if self._process is process and error == QProcess.ProcessError.FailedToStart:
            self._finish(process, False, process.errorString())

    def _finished(self, process, code, status):
        if self._process is not process:
            return
        self._read_errors(process)
        success = code == 0 and status == QProcess.ExitStatus.NormalExit
        self._finish(process, success, self._errors.decode("utf-8", "replace"))

    def _finish(self, process, success, message):
        self._process = None
        self._input = b""
        self._errors = b""
        process.deleteLater()
        self.completed.emit(success, message)

    def stop(self):
        process, self._process = self._process, None
        self._input = b""
        self._errors = b""
        if process is not None:
            if process.state() != QProcess.ProcessState.NotRunning:
                process.kill()
                process.waitForFinished(1000)
            process.deleteLater()
