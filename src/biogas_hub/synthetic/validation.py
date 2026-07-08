"""Validation checks for student-safe methane-yield synthetic data."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Mapping, Sequence

from biogas_hub.data.methane_yield import DOMAIN_BOUNDS, parse_numeric_midpoint
from biogas_hub.synthetic.generator import REQUIRED_SYNTHETIC_COLUMNS

NUMERIC_COLUMNS = ["temp_c", "stirring_rpm", "time_days", "year", "ch4_mL_per_gVS"]


def schema_issues(rows: Sequence[Mapping[str, object]], required_columns: Sequence[str] = REQUIRED_SYNTHETIC_COLUMNS) -> list[str]:
    """Return schema and domain issues for synthetic rows."""

    issues: list[str] = []
    if not rows:
        return ["synthetic dataset has no rows"]

    headers = set(rows[0])
    missing = [column for column in required_columns if column not in headers]
    if missing:
        issues.append(f"missing columns: {', '.join(missing)}")

    for index, row in enumerate(rows, start=1):
        for column, (low, high) in DOMAIN_BOUNDS.items():
            if column not in row or row.get(column) in {"", None}:
                continue
            value = parse_numeric_midpoint(row.get(column))
            if value is None or value < low or value > high:
                issues.append(f"row {index} {column} outside domain")
                break
    return issues


def validation_report(real_rows: Sequence[Mapping[str, object]], synthetic_rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Return fidelity, privacy, and rule-based feasibility metrics."""

    issues = schema_issues(synthetic_rows)
    return {
        "row_count": len(synthetic_rows),
        "schema_passed": not issues,
        "schema_issues": issues,
        "fidelity_ks": {
            column: round(ks_statistic(_numeric_values(real_rows, column), _numeric_values(synthetic_rows, column)), 3)
            for column in NUMERIC_COLUMNS
        },
        "privacy_distance_ratio": round(privacy_distance_ratio(real_rows, synthetic_rows), 3),
    }


def write_validation_report(path: str | Path, report: Mapping[str, object]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def ks_statistic(left: Sequence[float], right: Sequence[float]) -> float:
    """Compute the two-sample Kolmogorov-Smirnov statistic."""

    a = sorted(left)
    b = sorted(right)
    if not a or not b:
        return 1.0

    i = j = 0
    best = 0.0
    values = sorted(set(a + b))
    for value in values:
        while i < len(a) and a[i] <= value:
            i += 1
        while j < len(b) and b[j] <= value:
            j += 1
        best = max(best, abs(i / len(a) - j / len(b)))
    return best


def privacy_distance_ratio(real_rows: Sequence[Mapping[str, object]], synthetic_rows: Sequence[Mapping[str, object]]) -> float:
    """Compare synthetic-to-real nearest distance with real-to-real distance."""

    real_vectors = _complete_vectors(real_rows)
    synthetic_vectors = _complete_vectors(synthetic_rows)
    if len(real_vectors) < 2 or not synthetic_vectors:
        return 0.0

    medians = [_median([vector[index] for vector in real_vectors]) for index in range(len(NUMERIC_COLUMNS))]
    scales = [_stdev([vector[index] for vector in real_vectors]) or 1.0 for index in range(len(NUMERIC_COLUMNS))]
    real_scaled = [_scale(vector, medians, scales) for vector in real_vectors]
    synthetic_scaled = [_scale(vector, medians, scales) for vector in synthetic_vectors]

    real_distances = [
        min(_distance(vector, other) for other_index, other in enumerate(real_scaled) if other_index != index)
        for index, vector in enumerate(real_scaled)
    ]
    synthetic_distances = [min(_distance(vector, real) for real in real_scaled) for vector in synthetic_scaled]
    real_median = _median(real_distances)
    if real_median == 0:
        return 0.0
    return _median(synthetic_distances) / real_median


def _numeric_values(rows: Sequence[Mapping[str, object]], column: str) -> list[float]:
    return [
        value
        for value in (parse_numeric_midpoint(row.get(column)) for row in rows)
        if value is not None
    ]


def _complete_vectors(rows: Sequence[Mapping[str, object]]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for row in rows:
        values = [parse_numeric_midpoint(row.get(column)) for column in NUMERIC_COLUMNS]
        if all(value is not None for value in values):
            vectors.append([float(value) for value in values if value is not None])
    return vectors


def _scale(vector: Sequence[float], medians: Sequence[float], scales: Sequence[float]) -> list[float]:
    return [(value - medians[index]) / scales[index] for index, value in enumerate(vector)]


def _distance(left: Sequence[float], right: Sequence[float]) -> float:
    return math.sqrt(sum((left[index] - right[index]) ** 2 for index in range(len(left))))


def _median(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    midpoint = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / 2


def _stdev(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    return math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))
