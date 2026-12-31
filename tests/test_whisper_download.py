import hashlib
import io
import zipfile
from unittest.mock import Mock

import pytest

from ki_sprachzentrale.audio import whisper_download


def _archive(filename):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(filename, b"synthetic executable")
    return output.getvalue()


def _mock_opener(monkeypatch, download, digest):
    monkeypatch.setattr(whisper_download, "_ARCHIVE_SHA256", digest)
    monkeypatch.setattr(whisper_download, "_ARCHIVE_SIZE", len(download))
    monkeypatch.setattr(whisper_download, "RELEASE_FILES", {
        "Release/whisper-cli.exe": hashlib.sha256(b"synthetic executable").hexdigest(),
    })
    opener = Mock()
    opener.open.side_effect = [io.BytesIO(download)]
    monkeypatch.setattr(whisper_download.urllib.request, "build_opener", lambda *_: opener)
    return opener


def test_download_verifies_then_publishes_and_reuses_runtime(tmp_path, monkeypatch):
    download = _archive("Release/whisper-cli.exe")
    opener = _mock_opener(monkeypatch, download, hashlib.sha256(download).hexdigest())
    executable = whisper_download.download_whisper(tmp_path)
    assert executable.read_bytes() == b"synthetic executable"
    assert whisper_download.download_whisper(tmp_path) == executable
    assert opener.open.call_count == 1
    executable.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        whisper_download.download_whisper(tmp_path)


def test_wrong_hash_never_publishes_a_runtime(tmp_path, monkeypatch):
    _mock_opener(monkeypatch, _archive("whisper-cli.exe"), "0" * 64)
    with pytest.raises(ValueError, match="SHA-256"):
        whisper_download.download_whisper(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_archive_rejects_parent_paths(tmp_path, monkeypatch):
    download = _archive("../whisper-cli.exe")
    _mock_opener(monkeypatch, download, hashlib.sha256(download).hexdigest())
    with pytest.raises(ValueError, match="unzulässigen Pfad"):
        whisper_download.download_whisper(tmp_path)
    assert list(tmp_path.iterdir()) == []
