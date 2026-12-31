"""Exercise the import boundaries without importing Windows or Qt modules."""

import ast
import os
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

from ki_sprachzentrale.app.profile import profile_dir

ROOT = Path(__file__).resolve().parents[1]

REFERENCE = ROOT / "legacy_reference"
PANEL = ROOT / "src" / "ki_sprachzentrale" / "ui" / "audio_panel.py"


class LegacyImportTests(unittest.TestCase):
    def test_reference_paths_use_an_isolated_root_and_configurable_whisper(self):
        names = ("audio_panel.py", "audio_panel_mit_autosenden.py", "sprachsteuerung.py")
        if (ROOT / "PUBLIC-SNAPSHOT.txt").is_file() and not REFERENCE.exists():
            names = ("audio_panel.py",)
        for name in names:
            with self.subTest(name=name):
                path = PANEL if name == "audio_panel.py" else REFERENCE / name
                tree = ast.parse(path.read_text(encoding="utf-8"))
                assignments = [
                    node
                    for node in tree.body
                    if isinstance(node, ast.Assign)
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id in {"BASE", "WHISPER", "MODEL"}
                ]
                scope = {"os": os, "Path": Path, "profile_dir": profile_dir}
                with patch.dict(
                    os.environ,
                    {
                        "LOCALAPPDATA": "isolated-profile",
                        "KISZ_WHISPER_EXE": "test-whisper.exe",
                        "KISZ_WHISPER_MODEL": "test-model.bin",
                    },
                ):
                    # Run only the three known config assignments from the checked-in source.
                    compiled = compile(ast.Module(assignments, []), str(path), "exec")
                    exec(compiled, scope)  # noqa: S102
                self.assertEqual(scope["BASE"], Path("isolated-profile/KI-Sprachzentrale-Entwicklung"))
                self.assertEqual(str(scope["WHISPER"]), "test-whisper.exe")
                self.assertEqual(str(scope["MODEL"]), "test-model.bin")

    def test_ollama_rejects_non_loopback_and_disables_proxy_and_redirect(self):
        path = PANEL
        tree = ast.parse(path.read_text(encoding="utf-8"))
        panel = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                     and node.name == "AudioPanel")
        method = next(node for node in panel.body if isinstance(node, ast.FunctionDef)
                      and node.name == "_local_ollama_opener")
        method.decorator_list = []
        scope = {"urllib": urllib, "urlparse": urlparse}
        # Load the checked-in method without importing or starting the Windows panel.
        compiled = compile(ast.Module([method], []), str(path), "exec")
        exec(compiled, scope)  # noqa: S102
        opener = scope["_local_ollama_opener"]

        for url in ("http://192.168.1.1", "https://localhost", "http://user@localhost"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                opener(url)

        with patch.object(urllib.request, "build_opener") as build:
            opener("http://127.0.0.1:11434")
        proxy, redirect = build.call_args.args
        self.assertEqual(proxy.proxies, {})
        with self.assertRaisesRegex(ValueError, "Weiterleitungen"):
            redirect.redirect_request(None, None, 302, "", {}, "https://example.com")
