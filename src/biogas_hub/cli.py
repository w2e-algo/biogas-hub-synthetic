"""Unified CLI for the public Phase 1/2 MVP package."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml

from biogas_hub.data.validation import mark_validation_passed, validation_summary
from biogas_hub.reporting.validation_report import write_markdown_report, write_summary_json
from biogas_hub.synthetic.scenario_generator import CourseSafeGeneratorConfig, generate_course_safe_dataset, write_course_safe_dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate and validate course-safe synthetic regional biogas datasets.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate_parser = subparsers.add_parser("generate", help="Generate a course-safe synthetic dataset.")
    generate_parser.add_argument("--config", required=True, type=Path, help="Path to a course-safe YAML config.")
    generate_parser.add_argument("--out", required=False, type=Path, help="Override output directory from config.")
    generate_parser.add_argument("--rows", required=False, type=int, help="Override the number of scenarios to generate.")
    generate_parser.add_argument("--seed", required=False, type=int, help="Override the random seed used for generation.")

    validate_parser = subparsers.add_parser("validate", help="Validate generated course-safe outputs.")
    validate_parser.add_argument("--input", required=True, type=Path, help="Directory containing generated CSV outputs.")
    validate_parser.add_argument("--report", required=True, type=Path, help="Markdown report path.")
    validate_parser.add_argument("--json", required=False, type=Path, help="Optional JSON summary path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        return _run_generate(args.config, args.out, args.rows, args.seed)
    return _run_validate(args.input, args.report, args.json)


def _run_generate(config_path: Path, out_override: Path | None, rows_override: int | None, seed_override: int | None) -> int:
    config = _load_yaml_config(config_path)
    _ensure_course_safe_config(config, config_path)
    output_dir = out_override or Path(config.get("output_directory", "data/synthetic"))
    generator_config = CourseSafeGeneratorConfig(
        scenario_count=rows_override if rows_override is not None else int(config.get("number_of_scenarios", 24)),
        random_seed=seed_override if seed_override is not None else int(config.get("random_seed", 42)),
        scenario_flags=config.get("scenario_flags", {}),
    )
    dataset = generate_course_safe_dataset(generator_config)
    paths = write_course_safe_dataset(output_dir, dataset)
    summary = validation_summary(output_dir)
    summary_json_path = output_dir / "validation_summary.json"
    write_summary_json(summary_json_path, summary)
    if not summary["valid"]:
        print(f"Generation completed with validation issues. Summary: {summary_json_path}")
        for issue in summary["issues"]:
            print(f"- {issue}")
        return 1
    print(f"Generated {len(paths)} course-safe files in {output_dir}")
    print(f"Validation summary: {summary_json_path}")
    return 0


def _run_validate(input_dir: Path, report_path: Path, json_path: Path | None) -> int:
    summary = validation_summary(input_dir, repo_root=Path.cwd())
    if json_path is None:
        json_path = report_path.with_suffix(".json")
    write_summary_json(json_path, summary)
    write_markdown_report(report_path, summary)
    if summary["valid"] and mark_validation_passed(input_dir):
        print("Updated scenario_metadata.csv validation_status to validated")
    print(f"Validation passed: {'yes' if summary['valid'] else 'no'}")
    print(f"Markdown report: {report_path}")
    print(f"JSON summary: {json_path}")
    if summary["issues"]:
        for issue in summary["issues"]:
            print(f"- {issue}")
    return 0 if summary["valid"] else 1


def _load_yaml_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SystemExit(f"Config file not found: {path}")
    with path.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    if not isinstance(loaded, dict):
        raise SystemExit(f"Config file must contain a YAML mapping: {path}")
    return loaded


def _ensure_course_safe_config(config: dict[str, Any], path: Path) -> None:
    if config.get("mode") != "course_safe":
        raise SystemExit(f"Public generate only supports mode: course_safe in {path}")
    inputs = config.get("inputs", {})
    if isinstance(inputs, dict):
        tea_workbook = inputs.get("tea_workbook")
        methane_source = inputs.get("methane_yield_source")
        if tea_workbook:
            raise SystemExit("course_safe mode must not require TEA_Spreadsheet.xlsm")
        if methane_source:
            raise SystemExit("course_safe mode must not require dataset.xlsx or other raw methane sources")


__all__ = ["build_parser", "main"]


if __name__ == "__main__":
    raise SystemExit(main())