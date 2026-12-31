"""Render SAPI locally and play through PortAudio when direct output fails."""

import logging
import tempfile
import threading
import wave
from pathlib import Path


def _render(text: str, target: Path) -> None:
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    try:
        voice = win32com.client.Dispatch("SAPI.SpVoice")
        stream = win32com.client.Dispatch("SAPI.SpFileStream")
        stream.Open(str(target), 3, False)
        try:
            voice.AudioOutputStream = stream
            voice.Speak(text, 16)  # SVSFIsNotXML keeps user text literal.
        finally:
            stream.Close()
    finally:
        pythoncom.CoUninitialize()


class SapiPlayback:
    def __init__(self, completed):
        self.completed = completed
        self._lock = threading.Lock()
        self._render_lock = threading.Lock()
        self._cancel = None
        self._stream = None
        self._generation = 0

    def start(self, text: str, device: int | None = None) -> None:
        if not text.strip() or len(text) > 8000:
            raise ValueError("Für die lokale Audioausgabe sind 1 bis 8000 Zeichen erlaubt.")
        self.stop()
        cancel = threading.Event()
        with self._lock:
            self._cancel = cancel
            generation = self._generation
            threading.Thread(target=self._run, args=(text, cancel, generation, device), daemon=True).start()

    def is_current(self, generation: int) -> bool:
        with self._lock:
            return generation == self._generation

    def _run(self, text: str, cancel: threading.Event, generation: int, device: int | None) -> None:
        error = ""
        try:
            import sounddevice as sd

            with tempfile.TemporaryDirectory(prefix="kisz-sapi-") as temp:
                target = Path(temp) / "speech.wav"
                while not cancel.is_set():
                    if self._render_lock.acquire(timeout=0.1):
                        try:
                            if not cancel.is_set():
                                _render(text, target)
                        finally:
                            self._render_lock.release()
                        break
                if cancel.is_set():
                    return
                with wave.open(str(target), "rb") as audio:
                    if audio.getsampwidth() != 2 or audio.getcomptype() != "NONE":
                        raise ValueError("Windows-Stimme lieferte kein 16-Bit-PCM-Audio.")
                    with sd.RawOutputStream(samplerate=audio.getframerate(), channels=audio.getnchannels(),
                                            dtype="int16", device=device) as stream:
                        with self._lock:
                            if cancel.is_set():
                                return
                            self._stream = stream
                        try:
                            while not cancel.is_set() and (frames := audio.readframes(1024)):
                                stream.write(frames)
                        finally:
                            with self._lock:
                                if self._stream is stream:
                                    self._stream = None
        except Exception as exc:  # noqa: BLE001 - report worker and device failures to the UI
            error = str(exc)
        if not cancel.is_set():
            try:
                self.completed(generation, not error, error)
            except RuntimeError:
                logging.getLogger(__name__).debug("Audio receiver was closed", exc_info=True)

    def stop(self) -> None:
        with self._lock:
            self._generation += 1
            if self._cancel:
                self._cancel.set()
            stream = self._stream
        if stream is not None:
            try:
                stream.abort()
            except Exception:
                logging.getLogger(__name__).debug("Audio stream already stopped", exc_info=True)
