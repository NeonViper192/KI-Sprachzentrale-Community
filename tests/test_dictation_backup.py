import hashlib
import json
import zipfile

import pytest

from ki_sprachzentrale.dictation.backup import backup_dictation, export_text


def test_backup_contains_only_dictation_and_verifies_hashes(tmp_path):
    root = tmp_path / "Langdiktate"
    session = root / "Sitzungen" / "session"
    session.mkdir(parents=True)
    (root / "Entwurf-1.txt").write_text("Grüße", encoding="utf-8")
    (root / "Aktueller-Entwurf.txt").write_text("Aktuell", encoding="utf-8")
    (session / "segment.wav").write_bytes(b"synthetic audio")
    (session / "Abschnitte.jsonl").write_text("{}\n", encoding="utf-8")
    (root / "credentials.json").write_text("excluded", encoding="utf-8")
    (session / "settings.json").write_text("excluded", encoding="utf-8")
    destination = tmp_path / "backup.zip"
    assert backup_dictation(root, destination) == 4
    with zipfile.ZipFile(destination) as archive:
        manifest = json.loads(archive.read("backup-manifest.json"))
        assert manifest["version"] == 1
        assert len(manifest["sha256"]) == 4
        for name, digest in manifest["sha256"].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
        assert not any("credentials" in name or "settings" in name for name in archive.namelist())


def test_backup_does_not_overwrite_or_write_inside_archive(tmp_path):
    root = tmp_path / "archive"
    root.mkdir()
    (root / "Entwurf-1.txt").write_text("text", encoding="utf-8")
    target = tmp_path / "existing.zip"
    target.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        backup_dictation(root, target)
    assert target.read_bytes() == b"original"
    with pytest.raises(ValueError):
        backup_dictation(root, root / "backup.zip")
    assert not list(tmp_path.glob("*.partial"))


def test_text_export_is_utf8_and_never_replaces_files(tmp_path):
    target = tmp_path / "transcript.txt"
    export_text(target, "Grüße")
    assert target.read_text(encoding="utf-8") == "Grüße"
    with pytest.raises(FileExistsError):
        export_text(target, "replacement")
    assert target.read_text(encoding="utf-8") == "Grüße"
    with pytest.raises(ValueError):
        export_text(tmp_path / "empty.txt", " ")


def test_backup_excludes_symbolic_links(tmp_path):
    root = tmp_path / "archive"
    root.mkdir()
    (root / "Entwurf-1.txt").write_text("included", encoding="utf-8")
    outside = tmp_path / "private.txt"
    outside.write_text("excluded", encoding="utf-8")
    try:
        (root / "Entwurf-link.txt").symlink_to(outside)
    except OSError:
        pytest.skip("Symlinks not available")
    target = tmp_path / "backup.zip"
    assert backup_dictation(root, target) == 1
    with zipfile.ZipFile(target) as archive:
        assert "Entwurf-link.txt" not in archive.namelist()
