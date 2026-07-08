from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.data.methane_yield import DOMAIN_BOUNDS
from biogas_hub.synthetic.generator import ConditionalJitterGenerator, REQUIRED_SYNTHETIC_COLUMNS
from biogas_hub.synthetic.validation import schema_issues, validation_report


FIXTURE_ROWS = [
    {
        "substrate": "wheat straw",
        "place": "Spain",
        "reactor_type": "Batch",
        "pretreat_class": "Physical",
        "temp_c": 35.0,
        "stirring_rpm": 100.0,
        "time_days": 30.0,
        "year": 2020.0,
        "ch4_mL_per_gVS": 250.0,
    },
    {
        "substrate": "wheat straw",
        "place": "Spain",
        "reactor_type": "Batch",
        "pretreat_class": "Chemical|Physical",
        "temp_c": 37.0,
        "stirring_rpm": 120.0,
        "time_days": 28.0,
        "year": 2021.0,
        "ch4_mL_per_gVS": 300.0,
    },
    {
        "substrate": "food waste",
        "place": "Canada",
        "reactor_type": "CSTR",
        "pretreat_class": "Biological",
        "temp_c": 52.0,
        "stirring_rpm": "",
        "time_days": 14.0,
        "year": 2019.0,
        "ch4_mL_per_gVS": 450.0,
    },
]


class SyntheticGeneratorTest(unittest.TestCase):
    def test_generator_returns_expected_schema_and_domain(self) -> None:
        generated = ConditionalJitterGenerator(seed=4, noise_fraction=0.1).fit(FIXTURE_ROWS).sample(25)

        self.assertEqual(len(generated), 25)
        self.assertEqual(list(generated[0]), REQUIRED_SYNTHETIC_COLUMNS)
        self.assertEqual(schema_issues(generated), [])

        for row in generated:
            for column, (low, high) in DOMAIN_BOUNDS.items():
                if row[column] == "":
                    continue
                self.assertGreaterEqual(float(row[column]), low)
                self.assertLessEqual(float(row[column]), high)

    def test_validation_report_has_release_metrics(self) -> None:
        generated = ConditionalJitterGenerator(seed=1).fit(FIXTURE_ROWS).sample(10)
        report = validation_report(FIXTURE_ROWS, generated)

        self.assertEqual(report["row_count"], 10)
        self.assertTrue(report["schema_passed"])
        self.assertIn("ch4_mL_per_gVS", report["fidelity_ks"])
        self.assertIn("privacy_distance_ratio", report)


if __name__ == "__main__":
    unittest.main()
