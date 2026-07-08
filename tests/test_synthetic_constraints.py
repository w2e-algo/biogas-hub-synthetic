from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.synthetic.constraints import dataset_constraint_issues
from biogas_hub.synthetic.scenario_generator import CourseSafeGeneratorConfig, generate_course_safe_dataset


def test_synthetic_scenarios_respect_ranges_and_balances() -> None:
    dataset = generate_course_safe_dataset(CourseSafeGeneratorConfig(scenario_count=40, random_seed=11))

    assert dataset_constraint_issues(dataset) == []
    for methane in dataset["methane_yield"]:
        assert 0.0 < float(methane["methane_yield_m3_ch4_per_kg_vs"]) <= 1.2
        assert 0.0 <= float(methane["yield_uncertainty_pct"]) <= 100.0
    for feedstock in dataset["feedstock_sources"]:
        assert float(feedstock["annual_quantity_tonnes"]) >= 0
        assert 0.0 <= float(feedstock["moisture_pct"]) <= 100.0
        assert 0.0 <= float(feedstock["volatile_solids_pct"]) <= 100.0
    for facility in dataset["facility_parameters"]:
        assert float(facility["capacity_tonnes_per_year"]) > 0
        assert 0.0 <= float(facility["discount_rate"]) <= 1.0
    for logistics in dataset["logistics"]:
        assert float(logistics["distance_km"]) <= float(logistics["collection_radius_km"])


def test_validation_flags_infeasible_collection_radius() -> None:
    dataset = generate_course_safe_dataset(CourseSafeGeneratorConfig(scenario_count=2, random_seed=2))
    dataset["logistics"][0]["collection_radius_km"] = 1
    assert any("collection radius" in issue for issue in dataset_constraint_issues(dataset))
