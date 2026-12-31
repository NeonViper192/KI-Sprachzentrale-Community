import hashlib
import io
import urllib.error
from unittest.mock import Mock

import pytest

from ki_sprachzentrale.__main__ import _download_with_confirmation
from ki_sprachzentrale.audio import model_download


@pytest.fixture
def local_model(monkeypatch):
    payload = b"synthetic model data"
    model = model_download.Model("fixture.bin", len(payload), hashlib.sha256(payload).hexdigest())
    monkeypatch.setitem(model_download.MODELS, "fixture", model)
    opener = Mock()
    opener.open.return_value = io.BytesIO(payload)
    monkeypatch.setattr(model_download.urllib.request, "build_opener", lambda *_args: opener)
    return model, opener, payload


def test_verifies_and_reuses_download(tmp_path, local_model):
    model, opener, payload = local_model
    target = model_download.download_model(tmp_path, "fixture")
    assert target.read_bytes() == payload
    assert target == model_download.download_model(tmp_path, "fixture")
    opener.open.assert_called_once_with(model.url, timeout=20)
    assert list(target.parent.iterdir()) == [target]


def test_hash_mismatch_leaves_no_model(tmp_path, local_model):
    _, opener, payload = local_model
    opener.open.return_value = io.BytesIO(b"x" * len(payload))
    with pytest.raises(ValueError, match="SHA-256"):
        model_download.download_model(tmp_path, "fixture")
    assert list((tmp_path / "models").iterdir()) == []


def test_does_not_replace_an_existing_model(tmp_path, local_model):
    model, opener, _ = local_model
    folder = tmp_path / "models"
    folder.mkdir()
    target = folder / model.filename
    target.write_bytes(b"existing file")
    with pytest.raises(FileExistsError):
        model_download.download_model(tmp_path, "fixture")
    assert target.read_bytes() == b"existing file"
    opener.open.assert_not_called()


def test_rejects_non_https_redirect():
    redirect = model_download._HttpsRedirect()
    with pytest.raises(ValueError, match="Nicht-HTTPS"):
        redirect.redirect_request(None, None, 302, "", {}, "http://example.org")


def test_offline_download_preserves_existing_files(tmp_path, local_model):
    _, opener, _ = local_model
    opener.open.side_effect = urllib.error.URLError("offline")
    existing = tmp_path / "models" / "existing.bin"
    existing.parent.mkdir()
    existing.write_bytes(b"keep")
    with pytest.raises(urllib.error.URLError) as error:
        model_download.download_model(tmp_path, "fixture")
    assert "Internetverbindung" in model_download.describe_download_error(error.value)
    assert existing.read_bytes() == b"keep"
    assert list(existing.parent.iterdir()) == [existing]


def test_download_error_messages_distinguish_rate_limit_and_permissions():
    limited = urllib.error.HTTPError("https://example.org", 429, "", {}, None)
    assert "begrenzt" in model_download.describe_download_error(limited)
    assert "Schreibzugriff" in model_download.describe_download_error(PermissionError())
    assert "erhalten" in model_download.describe_download_error(FileExistsError())


def test_declining_download_does_not_open_network_or_create_profile(
    tmp_path, local_model, monkeypatch, capsys
):
    model, opener, _ = local_model
    profile = tmp_path / "profile"
    monkeypatch.setattr("builtins.input", lambda _prompt: "")

    assert _download_with_confirmation(profile, "fixture") == 0
    assert model.url in capsys.readouterr().out
    opener.open.assert_not_called()
    assert not profile.exists()

