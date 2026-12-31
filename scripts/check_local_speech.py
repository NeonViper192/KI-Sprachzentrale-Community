"""Exercise local Whisper using a synthetic Windows voice, without microphone capture."""

import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

from ki_sprachzentrale.audio.whisper_paths import load_whisper_paths

ROOT = Path(__file__).resolve().parents[1]
SYNTH = r"""
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, 16, 1)
  $voice.SetOutputToWaveFile($env:KISZ_SYNTH_WAV, $format)
  $voice.Speak('The speech center records this test sentence.')
} finally { $voice.Dispose() }
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", type=Path)
    args = parser.parse_args()
    local = Path.home() / "AppData/Local"
    profile = args.profile or local / "KI-Sprachzentrale-Lokal-Kandidat-Daten"
    paths = load_whisper_paths(profile, {})
    if args.profile is None and not paths.valid():
        paths = load_whisper_paths(local / "KI-Sprachzentrale-Design-Testdaten", {})
    if not paths.valid():
        print("Keine gültige lokale Whisper-Konfiguration.")
        return 1
    passed = True
    with tempfile.TemporaryDirectory(prefix=".speech-", dir=ROOT) as temp:
        wav = Path(temp) / "synthetic.wav"
        env = os.environ.copy()
        env["KISZ_SYNTH_WAV"] = str(wav)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        synth = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", SYNTH],
            env=env, capture_output=True, timeout=60, creationflags=flags, check=False,
        )
        if synth.returncode or not wav.is_file():
            print("Synthetische Windows-Stimme konnte nicht erzeugt werden.")
            return 1
        for mode in ("CPU", "Auto"):
            output = Path(temp) / mode
            command = [str(paths.executable), "-m", str(paths.model), "-f", str(wav),
                       "-l", "en", "-nt", "-otxt", "-of", str(output), "-t", "8"]
            if mode == "CPU":
                command.append("-ng")
            started = perf_counter()
            try:
                result = subprocess.run(command, cwd=paths.executable.parent, capture_output=True,
                                        text=True, errors="replace", timeout=300,
                                        creationflags=flags, check=False)
                transcript = output.with_suffix(".txt")
                words = transcript.read_text(encoding="utf-8-sig").casefold() if transcript.is_file() else ""
                recognized = result.returncode == 0 and "speech" in words and "sentence" in words
                gpu = bool(re.search(r"using (?:cuda\d*|cublas) backend|CUDA\d* buffer size", result.stderr, re.IGNORECASE))
                print(f"{mode} {perf_counter() - started:.1f}s erkannt={recognized} CUDA-Hinweis={gpu}")
                for line in result.stderr.splitlines():
                    if re.search(r"using .*backend|use gpu\s*=|CUDA\d* buffer size", line, re.IGNORECASE):
                        print("  ", line.strip()[:180])
                passed &= recognized
            except (OSError, subprocess.SubprocessError) as error:
                print(f"{mode} fehlgeschlagen: {type(error).__name__}")
                passed = False
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
