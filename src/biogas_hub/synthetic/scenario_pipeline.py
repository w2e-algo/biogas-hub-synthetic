"""DEPRECATED: Internal synthetic scenario pipeline.

This module is preserved for internal compatibility. Public release users
should use the unified `biogas-hub` CLI instead.
"""

from __future__ import annotations

import argparse
import warnings
from dataclasses import dataclass
from pathlib import Path

from biogas_hub.synthetic.scenario import (
    ScenarioGeneratorConfig,
    generate_scenarios,
    optimisation_smoke_test,
    read_csv_rows,
    validate_scenario_rows,
    write_scenarios,
)


DEPRECATION_MESSAGE = (
    "biogas_hub.synthetic.scenario_pipeline is deprecated and internal-only; "
    "use `biogas-hub generate` or `biogas-hub validate` instead."
)


@dataclass(frozen=True)
class ScenarioPipelineConfig:
    methane_path: Path = Path("data/synthetic/methane_yield_synthetic.csv")
    scenario_output_path: Path = Path("data/synthetic/biogas_hub_scenarios.csv")
    n_rows: int = 500
    seed: int = 42


def run_pipeline(config: ScenarioPipelineConfig) -> dict[str, object]:
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    methane_rows = read_csv_rows(config.methane_path)
    scenario_rows = generate_scenarios(methane_rows, ScenarioGeneratorConfig(n_rows=config.n_rows, seed=config.seed))
    issues = validate_scenario_rows(scenario_rows)
    if issues:
        raise ValueError("Synthetic scenario validation failed: " + "; ".join(issues[:5]))
    write_scenarios(config.scenario_output_path, scenario_rows)
    return {
        "row_count": len(scenario_rows),
        "schema_passed": not issues,
        "optimisation_smoke": optimisation_smoke_test(scenario_rows),
        "output_path": str(config.scenario_output_path),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate public-safe synthetic regional biogas scenarios.")
    parser.add_argument("--methane", default=Path("data/synthetic/methane_yield_synthetic.csv"), type=Path)
    parser.add_argument("--out", default=Path("data/synthetic/biogas_hub_scenarios.csv"), type=Path)
    parser.add_argument("--n", default=500, type=int, help="Number of synthetic scenarios to generate.")
    parser.add_argument("--seed", default=42, type=int)
    return parser


def main(argv: list[str] | None = None) -> int:
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    args = build_parser().parse_args(argv)
    report = run_pipeline(
        ScenarioPipelineConfig(
            methane_path=args.methane,
            scenario_output_path=args.out,
            n_rows=args.n,
            seed=args.seed,
        )
    )
    print(f"Scenario rows: {report['row_count']}")
    print(f"Schema passed: {report['schema_passed']}")
    print(f"Optimisation smoke feasible: {report['optimisation_smoke']['feasible']}")
    print(f"Output: {report['output_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
