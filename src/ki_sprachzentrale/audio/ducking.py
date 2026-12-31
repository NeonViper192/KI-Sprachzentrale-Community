"""Opt-in per-application audio ducking during recording.

This module does not change Windows endpoint (system-wide) volume. It is safe to
import without Windows dependencies; the adapter is loaded only when requested.
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class AudioSession(Protocol):
    process_name: str

    def get_volume(self) -> float: ...
    def set_volume(self, value: float) -> None: ...
    def get_mute(self) -> bool: ...
    def set_mute(self, value: bool) -> None: ...


@dataclass
class _Change:
    session: AudioSession
    kind: str
    before: float | bool
    applied: float | bool


class RecordingDucker:
    """Change explicitly selected sessions and restore only unchanged ducked values.

    Call start and stop on the same thread (COM audio objects are thread-bound).
    A journal can restore unchanged sessions at the next application start.
    """

    def __init__(
        self,
        sessions: Callable[[], Iterable[AudioSession]],
        journal: Path | None = None,
        process_alive: Callable[[tuple[object, ...]], bool] | None = None,
    ):
        self._sessions = sessions
        self._journal = journal
        self._process_alive = process_alive
        self._changes: list[_Change] = []
        self.active = False

    def _identity(self, session: AudioSession) -> tuple[object, ...] | None:
        value = getattr(session, "identity", None)
        return tuple(value) if isinstance(value, tuple) and len(value) == 3 else None

    def _write_journal(self, entries: list[dict]) -> None:
        if self._journal is None:
            return
        self._journal.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._journal.with_suffix(self._journal.suffix + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as file:
                json.dump({"version": 1, "entries": entries}, file)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self._journal)
        finally:
            temporary.unlink(missing_ok=True)

    def _entries(self) -> list[dict]:
        if self._journal is None or not self._journal.exists():
            return []
        data = json.loads(self._journal.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("entries"), list):
            raise ValueError("Invalid ducking recovery journal")
        return data["entries"]

    def recover(self) -> int:
        """Restore only exact audio-session identities still holding our applied value."""
        if self.active:
            raise RuntimeError("Cannot recover during active ducking")
        entries = self._entries()
        if not entries:
            return 0
        sessions = {self._identity(s): s for s in self._sessions() if self._identity(s) is not None}
        restored = 0
        retry = []
        for entry in entries:
            try:
                identity = entry["identity"]
                session = sessions.get(tuple(identity)) if isinstance(identity, list) and len(identity) == 3 else None
                if session is None:
                    if (isinstance(identity, list) and len(identity) == 3
                            and self._process_alive is not None
                            and self._process_alive(tuple(identity))):
                        retry.append(entry)  # The device may be temporarily disconnected.
                    continue
                if entry["kind"] == "mute":
                    if session.get_mute() == entry["applied"]:
                        session.set_mute(bool(entry["before"]))
                        restored += 1
                elif (entry["kind"] == "volume" and not session.get_mute()
                      and abs(session.get_volume() - float(entry["applied"])) < .0001):
                    session.set_volume(float(entry["before"]))
                    restored += 1
            except Exception as error:  # noqa: BLE001 - COM may fail when devices disappear
                logging.getLogger(__name__).warning("Audio recovery failed: %s", error)
                retry.append(entry)
        if retry:
            self._write_journal(retry)
        elif self._journal is not None:
            self._journal.unlink(missing_ok=True)
        return restored

    def start(self, process_names: Iterable[str], *, mode: str = "lower", level: float = 0.15) -> int:
        if self.active:
            raise RuntimeError("music ducking is already active")
        if mode not in {"lower", "mute"}:
            raise ValueError("mode must be lower or mute")
        if not 0 <= level <= 1:
            raise ValueError("level must be between 0 and 1")
        names = {name.casefold().strip() for name in process_names}
        names.discard("")
        if not names:
            return 0
        self.recover()
        if self._journal is not None and self._journal.exists():
            raise RuntimeError("Previous audio sessions could not be restored")
        self.active = True
        try:
            for session in self._sessions():
                if session.process_name.casefold() not in names:
                    continue
                if mode == "mute":
                    before = session.get_mute()
                    if not before:
                        self._record_intent(session, "mute", False, True)
                        session.set_mute(True)
                        self._changes.append(_Change(session, "mute", False, True))
                else:
                    if session.get_mute():
                        continue
                    before = session.get_volume()
                    applied = min(before, level)
                    if applied < before:
                        self._record_intent(session, "volume", before, applied)
                        session.set_volume(applied)
                        self._changes.append(_Change(session, "volume", before, applied))
        except Exception:
            self.stop()
            raise
        return len(self._changes)

    def _record_intent(self, session: AudioSession, kind: str, before: float | bool, applied: float | bool) -> None:
        if self._journal is None:
            return
        identity = self._identity(session)
        if identity is None:
            raise RuntimeError("Audio session has no stable recovery identity")
        entries = self._entries()
        entries.append({"identity": list(identity), "kind": kind, "before": before, "applied": applied})
        self._write_journal(entries)

    def stop(self) -> None:
        """Best-effort restore; do not overwrite a volume changed by the user."""
        changes, self._changes = self._changes, []
        self.active = False
        for change in reversed(changes):
            try:
                if change.kind == "mute":
                    if change.session.get_mute() == change.applied:
                        change.session.set_mute(bool(change.before))
                elif (not change.session.get_mute()
                      and abs(change.session.get_volume() - float(change.applied)) < 0.0001):
                    change.session.set_volume(float(change.before))
            except Exception as error:  # noqa: BLE001 - COM backends use different errors
                logging.getLogger(__name__).warning("Audio session restore failed: %s", error)
        if self._journal is not None:
            try:
                self.recover()
            except Exception as error:  # noqa: BLE001 - keep journal for next start
                logging.getLogger(__name__).warning("Audio recovery journal retained: %s", error)


def windows_audio_sessions() -> Iterable[AudioSession]:
    """Enumerate active render endpoints, including non-default output devices."""
    import comtypes
    from pycaw.pycaw import (
        DEVICE_STATE,
        AudioUtilities,
        EDataFlow,
        IAudioSessionControl2,
        IAudioSessionManager2,
    )
    from pycaw.pycaw import AudioSession as WindowsAudioSession

    endpoints = AudioUtilities.GetDeviceEnumerator().EnumAudioEndpoints(
        EDataFlow.eRender.value, DEVICE_STATE.ACTIVE.value
    )
    for index in range(endpoints.GetCount()):
        try:
            device = endpoints.Item(index)
            manager = device.Activate(IAudioSessionManager2._iid_, comtypes.CLSCTX_ALL, None)
            sessions = manager.QueryInterface(IAudioSessionManager2).GetSessionEnumerator()
            for session_index in range(sessions.GetCount()):
                try:
                    control = sessions.GetSession(session_index).QueryInterface(IAudioSessionControl2)
                    session = WindowsAudioSession(control)
                    process = session.Process
                    if process is not None:
                        yield _WindowsSession(
                            process.name(), session.SimpleAudioVolume,
                            (process.pid, process.create_time(), session.InstanceIdentifier),
                        )
                except Exception as error:  # noqa: BLE001 - a process may exit
                    logging.getLogger(__name__).debug("Audio session unavailable: %s", error)
        except Exception as error:  # noqa: BLE001 - a device may disconnect
            logging.getLogger(__name__).warning("Audio endpoint unavailable: %s", error)


def windows_process_alive(identity: tuple[object, ...]) -> bool:
    """Keep recovery pending while the original process may still own a device."""
    import psutil

    try:
        return psutil.Process(int(identity[0])).create_time() == identity[1]
    except psutil.NoSuchProcess:
        return False
    except psutil.AccessDenied:
        return True


class _WindowsSession:
    def __init__(self, process_name: str, volume: object, identity: tuple[object, ...]):
        self.process_name = process_name
        self._volume = volume
        self.identity = identity

    def get_volume(self) -> float:
        return float(self._volume.GetMasterVolume())

    def set_volume(self, value: float) -> None:
        self._volume.SetMasterVolume(value, None)

    def get_mute(self) -> bool:
        return bool(self._volume.GetMute())

    def set_mute(self, value: bool) -> None:
        self._volume.SetMute(int(value), None)

