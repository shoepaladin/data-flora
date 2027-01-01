"""Rules that keep known source problems out of the data file."""

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seattle_schools_dashboard import build, nces, ospi


class SavedEnglishLearnerTests(unittest.TestCase):
    def test_refresh_leaves_the_broken_years_alone(self) -> None:
        records = [
            {"school_id": "a", "year": "2022-2023", "english_learner_share": 0.52},
            {"school_id": "a", "year": "2024-2025", "english_learner_share": 0.5},
        ]
        fetched = {("a", y): {"english_learner_share": 0.0} for y in ("2022-2023", "2024-2025")}
        ospi.merge_metrics(records, fetched, ospi.NEW_FIELDS)
        self.assertEqual([r["english_learner_share"] for r in records], [0.52, 0.0])

    def test_full_build_restores_saved_values_under_the_active_id(self) -> None:
        retired, active = next(iter(nces.RETIRED_SCHOOL_IDS.items()))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json"
            path.write_text(json.dumps({"records": [
                {"school_id": retired, "year": "2022-2023", "english_learner_share": 0.09}]}), encoding="utf-8")
            records = [{"school_id": active, "year": "2022-2023"}, {"school_id": active, "year": "2024-2025"}]
            build.restore_saved_el(records, path)
        self.assertEqual(records[0]["english_learner_share"], 0.09)
        self.assertNotIn("english_learner_share", records[1])


class SchoolCleanupTests(unittest.TestCase):
    def test_retired_id_folds_into_the_active_one(self) -> None:
        retired, active = next(iter(nces.RETIRED_SCHOOL_IDS.items()))
        schools = {retired: {}, active: {}}
        records = [{"school_id": retired, "year": "2021-2022"}, {"school_id": retired, "year": "2024-2025"},
                   {"school_id": active, "year": "2024-2025"}]
        nces.merge_retired_schools(schools, records)
        self.assertEqual(set(schools), {active})
        self.assertEqual([(r["school_id"], r["year"]) for r in records],
                         [(active, "2021-2022"), (active, "2024-2025")])


class DataFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads((ROOT / "site" / "dashboard-data.json").read_text(encoding="utf-8"))

    def test_no_two_schools_in_a_district_share_a_name(self) -> None:
        # state results are matched by name, so a second one would silently take the first one's data
        names = Counter((s["district_id"], s["name"].lower()) for s in self.data["schools"])
        self.assertEqual([n for n, count in names.items() if count > 1], [])

    def test_english_learners_are_not_zeroed(self) -> None:
        # OSPI has reposted files that show 0 learners at dozens of schools
        for year in self.data["years"]:
            shares = [r["english_learner_share"] for r in self.data["records"]
                      if r["year"] == year and r["english_learner_share"] is not None]
            self.assertLessEqual(shares.count(0), len(shares) * 0.1, year)

    def test_every_statistic_has_values(self) -> None:
        for key in self.data["metrics"]:
            self.assertTrue(any(r.get(key) is not None for r in self.data["records"]), key)

    def test_years_and_participation(self) -> None:
        self.assertGreaterEqual(min(self.data["years"]), nces.FIRST_SCHOOL_YEAR)
        self.assertEqual({r["year"] for r in self.data["records"]}, set(self.data["years"]))
        for r in self.data["records"]:
            for subject in ("ela", "math"):
                if r[f"{subject}_proficiency_rate"] is not None:
                    self.assertIsNotNone(r[f"{subject}_participation_rate"], r["school_id"])


if __name__ == "__main__":
    unittest.main()
