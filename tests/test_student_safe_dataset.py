import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.data.schema import METHANE_YIELD_COLUMNS


class StudentSafeDatasetTest(unittest.TestCase):
    def test_committed_synthetic_dataset_has_public_schema(self) -> None:
        path = ROOT / "data" / "synthetic" / "methane_yield.csv"
        self.assertTrue(path.exists(), f"missing student-safe dataset: {path}")
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(reader.fieldnames, METHANE_YIELD_COLUMNS)
            rows = [next(reader) for _ in range(5)]

        self.assertEqual(len(rows), 5)
        for row in rows:
            self.assertTrue(row["feedstock_type"])
            self.assertTrue(row["methane_yield_m3_ch4_per_kg_vs"])

    def test_committed_metadata_marks_rows_as_course_safe(self) -> None:
        path = ROOT / "data" / "synthetic" / "scenario_metadata.csv"
        self.assertTrue(path.exists(), f"missing scenario metadata dataset: {path}")
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        self.assertEqual({row["course_safe_flag"] for row in rows}, {"true"})


if __name__ == "__main__":
    unittest.main()
