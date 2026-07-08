from pathlib import Path
import sys
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.data.methane_yield_cleaning import (
    apply_domain_filter,
    clean_methane_yield_rows,
    parse_numeric_midpoint,
)
from biogas_hub.data.units import convert_yield_unit


class MethaneYieldCleaningTest(unittest.TestCase):
    def test_unit_conversion_to_canonical_vs_basis(self) -> None:
        cases = {
            "mL/g VS": 1.0,
            "L/kg VS": 1.0,
            "Nm3/kg VS": 1000.0,
            "m3/t VS": 1.0,
        }
        for unit, expected in cases.items():
            with self.subTest(unit=unit):
                result = convert_yield_unit(unit)
                self.assertEqual(result.basis, "VS")
                self.assertAlmostEqual(result.factor_to_ml_per_g_vs or 0.0, expected)

    def test_numeric_parser_handles_ranges_and_rejects_dates(self) -> None:
        self.assertEqual(parse_numeric_midpoint("32-34"), 33.0)
        self.assertEqual(parse_numeric_midpoint("200-300 rpm, mixed"), 250.0)
        self.assertIsNone(parse_numeric_midpoint("2020-07-13"))

    def test_cleaning_filters_non_vs_and_out_of_domain_rows(self) -> None:
        raw_rows = [
            {
                "First Author": "A",
                "Year": "2020",
                "Organic substrate (OS)": " Wheat Straw ",
                "Place (OS)": "spain",
                "Reactors type": "batch BMP",
                "Temperature (C)": "35-37",
                "Stirring (rpm)": "100",
                "Time (days)": "30",
                "Pre-treatment general standings": "Chemica+Physical",
                "CH4 yield (average)": "350",
                "Unit": "L/kg VS",
            },
            {
                "First Author": "B",
                "Year": "2020",
                "Organic substrate (OS)": "Wastewater",
                "CH4 yield (average)": "400",
                "Unit": "mL/g COD",
            },
            {
                "First Author": "C",
                "Year": "2020",
                "Organic substrate (OS)": "Bad unit",
                "CH4 yield (average)": "2000",
                "Unit": "mL/g VS",
            },
        ]
        cleaned = clean_methane_yield_rows(raw_rows)
        filtered = apply_domain_filter(cleaned)

        self.assertEqual(len(filtered), 1)
        row = filtered[0]
        self.assertEqual(row["substrate"], "wheat straw")
        self.assertEqual(row["reactor_type"], "Batch")
        self.assertEqual(row["pretreat_class"], "Chemical|Physical")
        self.assertEqual(row["yield_basis"], "VS")
        self.assertAlmostEqual(float(row["ch4_mL_per_gVS"]), 350.0)

    def test_course_safe_config_does_not_require_dataset_xlsx(self) -> None:
        config = yaml.safe_load((ROOT / "configs" / "course_safe.yml").read_text(encoding="utf-8"))
        self.assertIsNone(config["inputs"]["methane_yield_source"])


if __name__ == "__main__":
    unittest.main()
