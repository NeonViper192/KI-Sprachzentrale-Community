from scripts.smoke_design import has_expected_profile


def test_smoke_requires_the_exact_frozen_candidate_profile(tmp_path):
    expected = tmp_path / "KI-Sprachzentrale-Lokal-Kandidat-Daten"
    assert has_expected_profile(f"profile={expected}\nfrozen=True\n", tmp_path)
    assert not has_expected_profile(f"profile={tmp_path / 'Produktiv'}\nfrozen=True\n", tmp_path)
    assert not has_expected_profile(f"profile={expected}\nfrozen=False\n", tmp_path)
    assert not has_expected_profile("", tmp_path)
