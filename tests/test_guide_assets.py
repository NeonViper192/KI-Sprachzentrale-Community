"""Keep the offline illustrated guide complete and versioned."""

import tomllib
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "packaging/windows"


class GuideParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.ids = set()
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "img":
            self.images.append((attrs["src"], attrs.get("alt", "")))
        if tag == "a" and attrs.get("href", "").startswith("#"):
            self.anchors.append(attrs["href"][1:])


def test_offline_guide_images_and_navigation():
    parser = GuideParser()
    guide = (WINDOWS / "Startanleitung.html").read_text(encoding="utf-8-sig")
    parser.feed(guide)
    assert len(parser.images) == 7
    for path, alt in parser.images:
        assert alt
        image = WINDOWS / path
        assert image.is_file()
        assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert set(parser.anchors) <= parser.ids
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    assert version in guide


def test_github_guide_images_exist():
    guide = ROOT / "docs/BEDIENUNG.md"
    text = guide.read_text(encoding="utf-8-sig")
    paths = [line.split("](", 1)[1].split(")", 1)[0]
             for line in text.splitlines() if line.startswith("![")]
    assert len(paths) == 7
    assert all((guide.parent / path).is_file() for path in paths)
