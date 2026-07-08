from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.synthetic.scenario import ScenarioGeneratorConfig, generate_scenarios, optimisation_smoke_test


def test_optimisation_smoke_selects_feasible_scenario() -> None:
    rows = generate_scenarios(
        [
            {"substrate": "food waste", "ch4_mL_per_gVS": 430},
            {"substrate": "wheat straw", "ch4_mL_per_gVS": 280},
            {"substrate": "sewage sludge", "ch4_mL_per_gVS": 320},
        ],
        ScenarioGeneratorConfig(n_rows=30, seed=13),
    )

    result = optimisation_smoke_test(rows)

    assert result["feasible"] is True
    assert str(result["selected_scenario_id"]).startswith("pub-syn-")
    assert float(result["objective_value"]) > 0
