"""Run Windows checks locally without invoking GitHub Actions."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    # A short, unique path avoids Windows MAX_PATH in deep sandbox temp folders.
    with tempfile.TemporaryDirectory(prefix=".check-", dir=ROOT) as temp:
        commands = [
            [sys.executable, "-m", "compileall", "-q", "src", "tests", "packaging/windows"],
            [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts", "packaging/windows/launch.py",
             "--extend-exclude", "src/ki_sprachzentrale/ui/audio_panel.py"],
            [sys.executable, "-m", "pytest", "-q", "--basetemp", str(Path(temp) / "t")],
        ]
        for command in commands:
            result = subprocess.run(command, cwd=ROOT, env=env, check=False)
            if result.returncode:
                return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
