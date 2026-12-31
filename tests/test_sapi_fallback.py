import threading
import wave

import sounddevice

from ki_sprachzentrale.audio import sapi_fallback


def test_fallback_renders_and_plays_without_blocking(monkeypatch):
    played = []
    done = threading.Event()
    results = []

    def render(_text, target):
        with wave.open(str(target), "wb") as audio:
            audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            audio.writeframes(b"\0\0" * 100)

    class Output:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def write(self, frames):
            played.append(frames)

    def completed(generation, ok, error):
        results.append((generation, ok, error))
        done.set()

    monkeypatch.setattr(sapi_fallback, "_render", render)
    monkeypatch.setattr(sounddevice, "RawOutputStream", Output)
    player = sapi_fallback.SapiPlayback(completed)
    player.start("Test")
    assert done.wait(5)
    assert results == [(player._generation, True, "")]
    assert player.is_current(results[0][0])
    player.stop()
    assert not player.is_current(results[0][0])
    assert b"".join(played) == b"\0\0" * 100


def test_stop_suppresses_late_playback(monkeypatch):
    entered, release = threading.Event(), threading.Event()
    results = []
    workers = []

    def render(_text, _target):
        workers.append(threading.current_thread())
        entered.set()
        release.wait(5)

    monkeypatch.setattr(sapi_fallback, "_render", render)
    player = sapi_fallback.SapiPlayback(lambda *args: results.append(args))
    player.start("Test")
    assert entered.wait(5)
    player.stop()
    release.set()
    workers[0].join(5)
    assert not workers[0].is_alive()
    assert not results
