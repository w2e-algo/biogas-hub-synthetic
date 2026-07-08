"""Validation entrypoints for course-safe synthetic release outputs."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Mapping, Sequence

from biogas_hub.data.schema import SCENARIO_METADATA_COLUMNS, TABLE_SCHEMAS
from biogas_hub.synthetic.confidentiality import source_literal_issues, tracked_release_issues
from biogas_hub.synthetic.constraints import dataset_constraint_issues
from biogas_hub.synthetic.privacy_checks import high_precision_public_issues


def load_course_safe_dataset(input_dir: str | Path) -> dict[str, list[dict[str, object]]]:
    base = Path(input_dir)
    dataset: dict[str, list[dict[str, object]]] = {}
    for filename in TABLE_SCHEMAS:
        key = _table_key(filename)
        path = base / filename
        if not path.exists():
            dataset[key] = []
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            dataset[key] = list(csv.DictReader(handle))
    return dataset


def validation_summary(input_dir: str | Path, repo_root: str | Path | None = None) -> dict[str, object]:
    base = Path(input_dir)
    dataset = load_course_safe_dataset(base)
    issues = schema_issues(dataset)
    issues.extend(dataset_constraint_issues(dataset))
    issues.extend(_missing_value_issues(dataset))
    issues.extend(_precision_issues(base))
    if repo_root is not None:
        issues.extend(_release_confidentiality_issues(Path(repo_root)))
    return {
        "input_dir": str(base),
        "row_counts": {name: len(rows) for name, rows in dataset.items()},
        "issues": issues,
        "valid": not issues,
    }


def schema_issues(dataset: Mapping[str, Sequence[Mapping[str, object]]]) -> list[str]:
    issues: list[str] = []
    for filename, columns in TABLE_SCHEMAS.items():
        key = _table_key(filename)
        rows = list(dataset.get(key, []))
        if not rows:
            issues.append(f"missing or empty required file: {filename}")
            continue
        headers = set(rows[0])
        missing = [column for column in columns if column not in headers]
        if missing:
            issues.append(f"{filename} missing columns: {', '.join(missing)}")
    return issues


def _missing_value_issues(dataset: Mapping[str, Sequence[Mapping[str, object]]]) -> list[str]:
    issues: list[str] = []
    for filename, columns in TABLE_SCHEMAS.items():
        key = _table_key(filename)
        for index, row in enumerate(dataset.get(key, []), start=1):
            for column in columns:
                if row.get(column, "") in {"", None}:
                    issues.append(f"{filename} row {index} missing required value for {column}")
                    break
            if issues:
                break
    return issues


def _precision_issues(input_dir: Path) -> list[str]:
    return high_precision_public_issues([input_dir])


def _release_confidentiality_issues(repo_root: Path) -> list[str]:
    issues = tracked_release_issues(repo_root)
    issues.extend(source_literal_issues(repo_root))
    return issues


def mark_validation_passed(input_dir: str | Path) -> bool:
    base = Path(input_dir)
    metadata_path = base / "scenario_metadata.csv"
    if not metadata_path.exists():
        return False

    with metadata_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or SCENARIO_METADATA_COLUMNS)

    if not rows:
        return False
    if "validation_status" not in fieldnames:
        fieldnames.append("validation_status")

    changed = False
    for row in rows:
        if row.get("validation_status") != "validated":
            row["validation_status"] = "validated"
            changed = True

    if not changed:
        return False

    with metadata_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, "") for name in fieldnames})
    return True


def _table_key(filename: str) -> str:
    stem = filename.removesuffix(".csv")
    if stem == "scenario_metadata":
        return "scenario_metadata"
    return stem


__all__ = ["load_course_safe_dataset", "mark_validation_passed", "schema_issues", "validation_summary"]
