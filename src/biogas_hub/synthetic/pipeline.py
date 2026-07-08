"""DEPRECATED: Internal methane-yield synthetic pipeline.

This module is preserved for internal compatibility. Public release users
should use the unified `biogas-hub` CLI instead.
"""

from __future__ import annotations

import argparse
import warnings
from dataclasses import dataclass
from pathlib import Path

from biogas_hub.data.methane_yield import (
    CANONICAL_COLUMNS,
    apply_domain_filter,
    clean_methane_yield_rows,
    load_rows,
    write_rows,
)
from biogas_hub.synthetic.generator import ConditionalJitterGenerator, REQUIRED_SYNTHETIC_COLUMNS
from biogas_hub.synthetic.validation import validation_report, write_validation_report


DEPRECATION_MESSAGE = (
    "biogas_hub.synthetic.pipeline is deprecated and internal-only; "
    "use `biogas-hub generate` or `biogas-hub validate` instead."
)


@dataclass(frozen=True)
class SyntheticPipelineConfig:
    raw_path: Path
    clean_output_path: Path = Path("data/processed/methane_yield_clean.csv")
    synthetic_output_path: Path = Path("data/synthetic/methane_yield_synthetic.csv")
    metrics_output_path: Path = Path("reports/synthetic_validation_metrics.json")
    sheet_name: str = "dataset"
    n_rows: int = 2000
    noise_fraction: float = 0.05
    seed: int = 0


def run_pipeline(config: SyntheticPipelineConfig) -> dict[str, object]:
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    raw_rows = load_rows(config.raw_path, sheet_name=config.sheet_name)
    cleaned_rows = apply_domain_filter(clean_methane_yield_rows(raw_rows))
    write_rows(config.clean_output_path, cleaned_rows, CANONICAL_COLUMNS)

    generator = ConditionalJitterGenerator(noise_fraction=config.noise_fraction, seed=config.seed).fit(cleaned_rows)
    synthetic_rows = generator.sample(config.n_rows)
    write_rows(config.synthetic_output_path, synthetic_rows, REQUIRED_SYNTHETIC_COLUMNS)

    report = validation_report(cleaned_rows, synthetic_rows)
    write_validation_report(config.metrics_output_path, report)
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Clean methane-yield data and generate student-safe synthetic rows.")
    parser.add_argument("--raw", required=True, type=Path, help="Path to dataset.xlsx, dataset.csv, or equivalent raw table.")
    parser.add_argument("--sheet", default="dataset", help="Excel sheet name when --raw is an Excel workbook.")
    parser.add_argument("--clean-out", default=Path("data/processed/methane_yield_clean.csv"), type=Path)
    parser.add_argument("--synthetic-out", default=Path("data/synthetic/methane_yield_synthetic.csv"), type=Path)
    parser.add_argument("--metrics-out", default=Path("reports/synthetic_validation_metrics.json"), type=Path)
    parser.add_argument("--n", default=2000, type=int, help="Number of synthetic rows to generate.")
    parser.add_argument("--noise", default=0.05, type=float, help="Numeric jitter fraction.")
    parser.add_argument("--seed", default=0, type=int)
    return parser


def main(argv: list[str] | None = None) -> int:
    warnings.warn(DEPRECATION_MESSAGE, DeprecationWarning, stacklevel=2)
    args = build_parser().parse_args(argv)
    report = run_pipeline(
        SyntheticPipelineConfig(
            raw_path=args.raw,
            clean_output_path=args.clean_out,
            synthetic_output_path=args.synthetic_out,
            metrics_output_path=args.metrics_out,
            sheet_name=args.sheet,
            n_rows=args.n,
            noise_fraction=args.noise,
            seed=args.seed,
        )
    )
    print(f"Synthetic rows: {report['row_count']}")
    print(f"Schema passed: {report['schema_passed']}")
    print(f"Metrics: {args.metrics_out}")
    return 0 if report["schema_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
