from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from assemble_site import assemble, load_sites


def entry(**overrides) -> dict:
    site = {"slug": "demo", "title": "A & B", "description": "d", "source": "src", "files": ["index.html"]}
    return {**site, **overrides}


class AssembleSiteTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "index.html").write_text("hi", encoding="utf-8")
        (self.root / "src" / "scratch.html").write_text("no", encoding="utf-8")

    def write(self, *sites: dict) -> None:
        (self.root / "sites.json").write_text(json.dumps(sites), encoding="utf-8")

    def test_publishes_only_listed_files_and_links_them(self) -> None:
        self.write(entry())
        output = self.root / "_site"
        assemble(self.root, output)
        self.assertTrue((output / "demo" / "index.html").is_file())
        self.assertFalse((output / "demo" / "scratch.html").exists())
        picker = (output / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="./demo/"', picker)
        self.assertIn("A &amp; B", picker)

    def test_expands_file_patterns(self) -> None:
        (self.root / "src" / "img").mkdir()
        (self.root / "src" / "img" / "a.jpg").write_bytes(b"x")
        self.write(entry(files=["index.html", "img/*.jpg"]))
        assemble(self.root, self.root / "_site")
        self.assertTrue((self.root / "_site" / "demo" / "img" / "a.jpg").is_file())

    def test_rejects_bad_entries(self) -> None:
        cases = {
            "duplicate": [entry(), entry()],
            "bad slug": [entry(slug="Bad Slug")],
            "missing file": [entry(files=["index.html", "gone.json"])],
            "no index": [entry(files=["scratch.html"])],
            "outside source": [entry(files=["index.html", "../sites.json"])],
            "empty pattern": [entry(files=["index.html", "*.png"])],
            "missing title": [entry(title="")],
        }
        for label, sites in cases.items():
            with self.subTest(label):
                self.write(*sites)
                with self.assertRaises(ValueError):
                    load_sites(self.root)

    def test_repository_sites_are_valid(self) -> None:
        load_sites(ROOT)


if __name__ == "__main__":
    unittest.main()
