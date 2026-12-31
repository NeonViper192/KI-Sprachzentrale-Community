from pathlib import Path

import pytest

from ki_sprachzentrale.dictation.journal import append_segment, new_session_id, read_segments


def test_new_session_id_is_unique_and_safe():
    a, b = new_session_id(), new_session_id()
    assert a != b
    assert "/" not in a and "\\" not in a


def test_append_preserves_every_previous_segment(tmp_path: Path):
    journal = tmp_path / "session" / "segments.jsonl"
    first_id = append_segment(journal, "Erster Abschnitt")
    before = journal.read_bytes()
    second_id = append_segment(journal, "Zweiter Abschnitt")
    assert first_id != second_id
    assert journal.read_bytes().startswith(before)
    assert [entry["text"] for entry in read_segments(journal)] == [
        "Erster Abschnitt",
        "Zweiter Abschnitt",
    ]


def test_works_with_unicode_and_long_dictation(tmp_path: Path):
    journal = tmp_path / "session.jsonl"
    text = "Änderung für langen Text. " * 1200
    append_segment(journal, text)
    assert read_segments(journal)[0]["text"] == text


def test_empty_segment_does_not_create_file(tmp_path: Path):
    journal = tmp_path / "session.jsonl"
    with pytest.raises(ValueError):
        append_segment(journal, "   ")
    assert not journal.exists()


def test_corrupt_file_does_not_get_silently_truncated(tmp_path: Path):
    journal = tmp_path / "session.jsonl"
    journal.write_bytes(b'{"id":"partial"')
    before = journal.read_bytes()
    with pytest.raises(ValueError, match="incomplete journal line"):
        read_segments(journal)
    assert journal.read_bytes() == before


def test_missing_file_is_empty(tmp_path: Path):
    assert read_segments(tmp_path / "nonexistent.jsonl") == []


def test_recovers_complete_records_before_a_torn_utf8_tail(tmp_path: Path):
    journal = tmp_path / "session.jsonl"
    append_segment(journal, "Erster vollständiger Abschnitt")
    with journal.open("ab") as stream:
        stream.write(b'{"text":"\xc3')
    before = journal.read_bytes()

    recovered = read_segments(journal, recover_incomplete_tail=True)
    assert [entry["text"] for entry in recovered] == ["Erster vollständiger Abschnitt"]
    with pytest.raises(OSError, match="incomplete record"):
        append_segment(journal, "Weiterer Abschnitt")
    assert journal.read_bytes() == before


def test_recovery_rejects_a_corrupt_complete_record(tmp_path: Path):
    journal = tmp_path / "session.jsonl"
    journal.write_bytes(b"invalid\n")
    with pytest.raises(ValueError, match="invalid journal line 1"):
        read_segments(journal, recover_incomplete_tail=True)
