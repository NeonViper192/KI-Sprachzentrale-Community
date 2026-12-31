"""Profile-scoped Qt instance lock, held until the application exits."""

from pathlib import Path

from PySide6.QtCore import QLockFile


def acquire_instance_lock(profile: Path) -> QLockFile | None:
    lock = QLockFile(str(profile / "app-instance.lock"))
    # A running application may hold the lock for days.
    lock.setStaleLockTime(0)
    return lock if lock.tryLock(0) else None
