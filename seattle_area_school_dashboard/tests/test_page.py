"""Checks on the hand-edited dashboard page that need no browser."""

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"


class DashboardPageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.page = (SITE / "index.html").read_text(encoding="utf-8")

    def test_bar_chart_year_has_data(self) -> None:
        year = re.search(r"const BAR_YEAR = '([^']+)'", self.page).group(1)
        data = json.loads((SITE / "dashboard-data.json").read_text(encoding="utf-8"))
        self.assertTrue(any(r["year"] == year and r.get("enrollment") for r in data["records"]))

    def test_every_looked_up_element_exists(self) -> None:
        looked_up = set(re.findall(r"getElementById\('([^']+)'\)", self.page))
        present = set(re.findall(r'\bid="([^"]+)"', self.page))
        self.assertEqual(looked_up - present, set())

    def test_settings_come_before_the_first_draw(self) -> None:
        # a const declared after renderAll() runs is not ready yet and stops the page mid-draw
        after = self.page.split("\n      renderAll();\n", 1)[1]
        self.assertEqual(re.findall(r"^      (?:const|let) (\w+)", after, re.M), [])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_inline_script_parses(self) -> None:
        script = re.search(r"<script>(.*)</script>", self.page, re.S).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.js"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
