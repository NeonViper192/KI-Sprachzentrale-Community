"""Check local microphone capture and Whisper without starting the panel."""

import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from time import perf_counter

from ki_sprachzentrale.audio.whisper_paths import load_whisper_paths
from ki_sprachzentrale.audio.whisper_runtime import transcribe

_RATE = 16000
_SECONDS = 12
_PHRASE = "Die Sprachzentrale nimmt diesen Testsatz auf."
_BACKENDS = {"cpu": (True,), "auto": (False,), "beide": (True, False)}


def _record(path: Path) -> None:
    import sounddevice

    try:
        with sounddevice.RawInputStream(samplerate=_RATE, channels=1, dtype="int16") as stream:
            print(f"Jetzt sprechen: {_PHRASE}", flush=True)
            audio, overflowed = stream.read(_RATE * _SECONDS)
    except sounddevice.PortAudioError as error:
        raise RuntimeError(f"Mikrofonfehler: {error}") from error
    if overflowed:
        raise RuntimeError("Die Aufnahme enthält einen Pufferüberlauf. Bitte erneut testen.")
    samples = bytes(audio)
    if not any(samples):
        raise RuntimeError("Am Standardmikrofon wurde kein Signal aufgenommen.")
    with wave.open(str(path), "wb") as target:
        target.setparams((1, 2, _RATE, 0, "NONE", "not compressed"))
        target.writeframes(samples)


def run_practice_test(profile_dir: Path, backend: str) -> int:
    paths = load_whisper_paths(profile_dir, os.environ)
    if not paths.valid():
        print("Whisper-Dateien fehlen. Bitte zuerst --setup verwenden.", file=sys.stderr)
        return 1

    results = []
    try:
        with tempfile.TemporaryDirectory(prefix="kisz-mikrofontest-") as work:
            audio = Path(work) / "test.wav"
            _record(audio)
            print("Aufnahme beendet. Whisper wertet sie aus.", flush=True)
            for cpu_only in _BACKENDS[backend]:
                label = "CPU" if cpu_only else "Automatische Backend-Wahl"
                started = perf_counter()
                try:
                    spoken = transcribe(paths.executable, paths.model, audio, cpu_only=cpu_only)
                    compact = "".join(char for char in spoken.casefold() if char.isalnum())
                    passed = all(word in compact for word in ("sprachzentrale", "testsatz"))
                    print(f"{label}: {perf_counter() - started:.1f} s · "
                          f"{'Testsatz erkannt' if passed else 'Testsatz nicht sicher erkannt'}")
                except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                    print(f"{label}: Whisper fehlgeschlagen ({type(error).__name__}).", file=sys.stderr)
                    passed = False
                results.append(passed)
    except KeyboardInterrupt:
        return 130
    except (ImportError, OSError, RuntimeError) as error:
        print(f"Mikrofontest fehlgeschlagen: {error}", file=sys.stderr)
        return 1

    if backend != "cpu":
        print("Die automatische Backend-Wahl allein bestätigt keine CUDA-Nutzung.")
    return 0 if all(results) else 1
