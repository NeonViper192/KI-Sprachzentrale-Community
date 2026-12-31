from dataclasses import dataclass

import pytest

from ki_sprachzentrale.audio.ducking import RecordingDucker


@dataclass
class Session:
    process_name: str
    volume: float = 0.8
    muted: bool = False
    fails: bool = False

    def get_volume(self):
        return self.volume

    def set_volume(self, value):
        if self.fails:
            raise OSError("audio device failed")
        self.volume = value

    def get_mute(self):
        return self.muted

    def set_mute(self, value):
        if self.fails:
            raise OSError("audio device failed")
        self.muted = value


def test_lower_only_selected_process_and_restore():
    spotify, browser, tts = Session("Spotify.exe"), Session("firefox.exe", .1), Session("python.exe")
    controller = RecordingDucker(lambda: [spotify, browser, tts])
    assert controller.start(["spotify.EXE", "firefox.exe"]) == 1
    assert (spotify.volume, browser.volume, tts.volume) == (.15, .1, .8)
    controller.stop()
    assert (spotify.volume, browser.volume, tts.volume) == (.8, .1, .8)
    controller.stop()


def test_mute_restores_prior_state_without_changing_already_muted():
    music, already_muted = Session("spotify.exe"), Session("firefox.exe", muted=True)
    controller = RecordingDucker(lambda: [music, already_muted])
    assert controller.start(["spotify.exe", "firefox.exe"], mode="mute") == 1
    controller.stop()
    assert music.muted is False and already_muted.muted is True


def test_user_volume_change_is_preserved():
    music = Session("spotify.exe")
    controller = RecordingDucker(lambda: [music])
    controller.start(["spotify.exe"])
    music.volume = .4
    controller.stop()
    assert music.volume == .4


def test_partial_failure_rolls_back_previous_sessions():
    first, broken = Session("spotify.exe"), Session("firefox.exe", fails=True)
    controller = RecordingDucker(lambda: [first, broken])
    with pytest.raises(OSError):
        controller.start(["spotify.exe", "firefox.exe"])
    assert first.volume == .8 and not controller.active


def test_repeated_start_and_invalid_configuration():
    controller = RecordingDucker(lambda: [Session("spotify.exe")])
    with pytest.raises(ValueError):
        controller.start(["spotify.exe"], level=2)
    controller.start(["spotify.exe"])
    with pytest.raises(RuntimeError):
        controller.start(["spotify.exe"])
    controller.stop()


def test_crash_recovery_restores_only_same_session(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "audio-session-a")
    journal = tmp_path / "ducking.json"
    first = RecordingDucker(lambda: [music], journal)
    assert first.start(["spotify.exe"]) == 1
    assert music.volume == .15 and journal.exists()
    # Simulate hard process exit: no stop() call.
    second = RecordingDucker(lambda: [music], journal)
    assert second.recover() == 1
    assert music.volume == .8 and not journal.exists()


def test_crash_recovery_preserves_user_change_and_pid_reuse(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "audio-session-a")
    journal = tmp_path / "ducking.json"
    RecordingDucker(lambda: [music], journal).start(["spotify.exe"])
    music.volume = .4
    assert RecordingDucker(lambda: [music], journal).recover() == 0
    assert music.volume == .4 and not journal.exists()

    music.volume = .8
    RecordingDucker(lambda: [music], journal).start(["spotify.exe"])
    replacement = Session("spotify.exe", volume=.15)
    replacement.identity = (123, 5678.0, "audio-session-b")
    assert RecordingDucker(lambda: [replacement], journal).recover() == 0
    assert replacement.volume == .15 and not journal.exists()


def test_journal_write_failure_prevents_volume_change(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "audio-session-a")
    journal = tmp_path / "file-as-directory"
    journal.mkdir()
    with pytest.raises(OSError):
        RecordingDucker(lambda: [music], journal).start(["spotify.exe"])
    assert music.volume == .8


def test_normal_stop_clears_recovery_journal(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "audio-session-a")
    journal = tmp_path / "ducking.json"
    controller = RecordingDucker(lambda: [music], journal)
    controller.start(["spotify.exe"])
    controller.stop()
    assert music.volume == .8 and not journal.exists()


def test_disconnected_device_is_retried_without_touching_other_sessions(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "device-a-session")
    journal = tmp_path / "ducking.json"
    available = [music]
    controller = RecordingDucker(lambda: available, journal, lambda identity: True)
    controller.start(["spotify.exe"])
    available.clear()
    music.fails = True
    controller.stop()
    assert journal.exists() and music.volume == .15
    with pytest.raises(RuntimeError, match="could not be restored"):
        controller.start(["spotify.exe"])
    music.fails = False
    available.append(music)
    assert controller.recover() == 1
    assert music.volume == .8 and not journal.exists()


def test_crash_recovery_mute_preserves_manual_change(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "session")
    journal = tmp_path / "ducking.json"
    RecordingDucker(lambda: [music], journal).start(["spotify.exe"], mode="mute")
    assert RecordingDucker(lambda: [music], journal).recover() == 1
    assert not music.muted


def test_recovery_failure_keeps_journal_for_retry(tmp_path):
    music = Session("spotify.exe")
    music.identity = (123, 1234.5, "session")
    journal = tmp_path / "ducking.json"
    RecordingDucker(lambda: [music], journal).start(["spotify.exe"])
    music.fails = True
    recovery = RecordingDucker(lambda: [music], journal)
    assert recovery.recover() == 0 and journal.exists()
    music.fails = False
    assert recovery.recover() == 1 and music.volume == .8

