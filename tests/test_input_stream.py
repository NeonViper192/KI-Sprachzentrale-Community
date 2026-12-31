from unittest.mock import Mock

import numpy as np
import pytest

from ki_sprachzentrale.audio import input_stream


def test_standard_rate_uses_original_callback(monkeypatch):
    callback = Mock()
    factory = Mock()
    monkeypatch.setattr(input_stream.sd, "InputStream", factory)
    stream = input_stream.open_input_stream(3, 16000, 800, callback)

    assert factory.call_args.kwargs["device"] == 3
    assert factory.call_args.kwargs["samplerate"] == 16000
    assert factory.call_args.kwargs["callback"] is callback
    stream.start.assert_called_once_with()


@pytest.mark.parametrize("native_rate, native_frames", [(44100, 2205), (48000, 2400)])
def test_fallback_keeps_device_and_converts_to_16_khz(monkeypatch, native_rate, native_frames):
    callback = Mock()
    factory = Mock(side_effect=[input_stream.sd.PortAudioError("Invalid sample rate"), Mock()])
    monkeypatch.setattr(input_stream.sd, "InputStream", factory)
    monkeypatch.setattr(
        input_stream.sd,
        "query_devices",
        lambda *_: {"default_samplerate": native_rate, "name": "Remote Audio"},
    )

    stream = input_stream.open_input_stream(5, 16000, 800, callback)
    options = factory.call_args.kwargs
    assert options["device"] == 5
    assert options["samplerate"] == native_rate
    assert options["blocksize"] == native_frames
    stream.start.assert_called_once_with()

    options["callback"](np.full((native_frames, 1), 100, dtype=np.int16), native_frames, None, None)
    converted, frames, _, _ = callback.call_args.args
    assert converted.shape == (800, 1)
    assert converted.dtype == np.int16
    assert frames == 800
    assert np.all(converted == 100)


def test_native_failure_exposes_both_errors(monkeypatch):
    error = input_stream.sd.PortAudioError
    factory = Mock(side_effect=[error("Invalid sample rate"), error("Device unavailable")])
    monkeypatch.setattr(input_stream.sd, "InputStream", factory)
    monkeypatch.setattr(
        input_stream.sd, "query_devices", lambda *_: {"default_samplerate": 48000, "name": "Remote Audio"}
    )

    with pytest.raises(OSError, match="16000 Hz.*Invalid sample rate.*48000 Hz.*Device unavailable"):
        input_stream.open_input_stream(1, 16000, 800, Mock())
