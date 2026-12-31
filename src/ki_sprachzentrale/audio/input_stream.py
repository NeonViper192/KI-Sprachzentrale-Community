"""Open a microphone and deliver mono PCM blocks at Whisper's sample rate."""

import numpy as np
import sounddevice as sd


def _resample_block(samples: np.ndarray, output_frames: int) -> np.ndarray:
    values = samples[:, 0]
    if output_frames >= len(values):
        positions = np.arange(output_frames) * (len(values) / output_frames)
        converted = np.interp(positions, np.arange(len(values)), values)
    else:
        # Average input coverage to attenuate frequencies above the output rate.
        integral = np.concatenate(([0.0], np.cumsum(values, dtype=np.float64)))
        boundaries = np.linspace(0, len(values), output_frames + 1)
        converted = np.diff(np.interp(boundaries, np.arange(len(integral)), integral))
        converted /= np.diff(boundaries)
    return np.rint(converted).astype(np.int16).reshape(-1, 1)


def open_input_stream(device, target_rate, blocksize, callback):
    """Start the input, falling back to the same device's native rate if needed."""
    def start(rate, frames, handler):
        stream = sd.InputStream(
            samplerate=rate, channels=1, dtype="int16", device=device,
            blocksize=frames, callback=handler,
        )
        try:
            stream.start()
        except sd.PortAudioError:
            stream.close()
            raise
        return stream

    try:
        return start(target_rate, blocksize, callback)
    except sd.PortAudioError as requested_error:
        try:
            info = sd.query_devices(device, "input")
        except (ValueError, sd.PortAudioError) as error:
            raise OSError(f"{requested_error}. Eingabegerät konnte nicht abgefragt werden: {error}") from error
        native_rate = round(info["default_samplerate"])
        if native_rate <= 0 or native_rate == target_rate:
            raise

        def convert(samples, frames, time_info, status):
            output_frames = round(frames * target_rate / native_rate)
            if output_frames:
                callback(_resample_block(samples, output_frames), output_frames, time_info, status)

        try:
            return start(native_rate, max(1, round(blocksize * native_rate / target_rate)), convert)
        except sd.PortAudioError as native_error:
            raise OSError(
                f"{info['name']}: {target_rate} Hz: {requested_error}; "
                f"{native_rate} Hz: {native_error}"
            ) from native_error
