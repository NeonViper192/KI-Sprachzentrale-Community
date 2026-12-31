import tempfile
import unittest
from pathlib import Path

from ki_sprachzentrale.app.migration import stage_profile


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()

    def test_supported_files_only(self):
        (self.source / "audio_panel_settings.json").write_text("{}", encoding="utf-8")
        (self.source / "Langdiktate").mkdir()
        (self.source / "Langdiktate" / "Aktueller-Entwurf.txt").write_text("synthetic", encoding="utf-8")
        (self.source / "private-token.txt").write_text("excluded", encoding="utf-8")
        dest = self.root / "copy"
        self.assertEqual(stage_profile(self.source, dest), 2)
        self.assertEqual((dest / "Langdiktate" / "Aktueller-Entwurf.txt").read_text(), "synthetic")
        self.assertTrue((self.source / "private-token.txt").exists())
        self.assertFalse((dest / "private-token.txt").exists())
        self.assertTrue((dest / "migration-manifest.json").exists())

    def test_existing_and_nested_refused(self):
        (self.source / "audio_panel_settings.json").write_text("{}")
        with self.assertRaises(ValueError):
            stage_profile(self.source, self.source / "copy")
        dest = self.root / "existing"
        dest.mkdir()
        with self.assertRaises(FileExistsError):
            stage_profile(self.source, dest)

    def test_link_refused(self):
        outside = self.root / "outside"
        outside.write_text("synthetic")
        try:
            (self.source / "audio_panel_settings.json").symlink_to(outside)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            stage_profile(self.source, self.root / "copy")

    def test_empty_source_refused(self):
        with self.assertRaises(ValueError):
            stage_profile(self.source, self.root / "copy")
        self.assertFalse((self.root / "copy").exists())


if __name__ == "__main__":
    unittest.main()
