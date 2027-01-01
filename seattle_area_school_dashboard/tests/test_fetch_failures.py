import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from seattle_schools_dashboard import ospi


class FetchFailureTests(unittest.TestCase):
    def test_a_failed_download_stops_the_refresh(self) -> None:
        error = urllib.error.HTTPError("url", 403, "Forbidden", None, None)
        for fetch in (ospi.fetch_ospi_metrics, ospi.fetch_new_metrics):
            with mock.patch.object(ospi, "_fetch_csv", side_effect=error):
                with self.assertRaises(urllib.error.HTTPError):
                    fetch([])
