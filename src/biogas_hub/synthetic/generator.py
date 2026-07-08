"""Constraint-aware conditional jitter generator for methane-yield rows."""

from __future__ import annotations

import random
from collections import defaultdict
from statistics import pstdev
from typing import Mapping, Sequence

from biogas_hub.data.methane_yield import DOMAIN_BOUNDS, parse_numeric_midpoint

REQUIRED_SYNTHETIC_COLUMNS = [
    "substrate",
    "place",
    "reactor_type",
    "pretreat_class",
    "temp_c",
    "stirring_rpm",
    "time_days",
    "year",
    "ch4_mL_per_gVS",
]

DEFAULT_NUMERIC_COLUMNS = ["temp_c", "stirring_rpm", "time_days", "year", "ch4_mL_per_gVS"]


class ConditionalJitterGenerator:
    """Bootstrap rows within a categorical group and jitter numeric fields.

    The generator preserves the key conditional relationship observed in the
    literature data: substrate categories strongly anchor methane yield.  Rare
    groups fall back to the global pool so they remain represented without
    copying a single row endlessly.
    """

    def __init__(
        self,
        group_column: str = "substrate",
        numeric_columns: Sequence[str] = DEFAULT_NUMERIC_COLUMNS,
        noise_fraction: float = 0.05,
        target_noise_fraction: float | None = None,
        min_group_size: int = 2,
        seed: int = 0,
    ) -> None:
        self.group_column = group_column
        self.numeric_columns = list(numeric_columns)
        self.noise_fraction = noise_fraction
        self.target_noise_fraction = target_noise_fraction if target_noise_fraction is not None else noise_fraction
        self.min_group_size = min_group_size
        self.random = random.Random(seed)
        self._rows: list[dict[str, object]] = []
        self._groups: dict[str, list[dict[str, object]]] = {}
        self._global_stdev: dict[str, float] = {}
        self._support: dict[str, tuple[float, float]] = {}

    def fit(self, rows: Sequence[Mapping[str, object]]) -> "ConditionalJitterGenerator":
        cleaned = [dict(row) for row in rows if parse_numeric_midpoint(row.get("ch4_mL_per_gVS")) is not None]
        if not cleaned:
            raise ValueError("ConditionalJitterGenerator requires at least one row with ch4_mL_per_gVS.")

        groups: dict[str, list[dict[str, object]]] = defaultdict(list)
        for row in cleaned:
            groups[str(row.get(self.group_column) or "__missing__")].append(row)

        self._rows = cleaned
        self._groups = dict(groups)
        self._global_stdev = {column: self._stdev(cleaned, column) for column in self.numeric_columns}
        self._support = {column: self._support_range(cleaned, column) for column in self.numeric_columns}
        return self

    def sample(self, n: int) -> list[dict[str, object]]:
        if n < 0:
            raise ValueError("n must be non-negative.")
        if not self._rows:
            raise RuntimeError("Fit the generator before sampling.")

        sampled: list[dict[str, object]] = []
        group_names = list(self._groups)
        weights = [len(self._groups[name]) for name in group_names]

        for _ in range(n):
            group_name = self.random.choices(group_names, weights=weights, k=1)[0]
            group = self._groups[group_name]
            source = group if len(group) >= self.min_group_size else self._rows
            row = dict(self.random.choice(source))
            sampled.append(self._jitter(row, source))

        return sampled

    def _jitter(self, row: dict[str, object], source: Sequence[Mapping[str, object]]) -> dict[str, object]:
        output = dict(row)
        for column in self.numeric_columns:
            value = parse_numeric_midpoint(output.get(column))
            if value is None:
                output[column] = ""
                continue

            base_sd = self._stdev(source, column) or self._global_stdev.get(column, 1.0) or 1.0
            fraction = self.target_noise_fraction if column == "ch4_mL_per_gVS" else self.noise_fraction
            jittered = value + self.random.gauss(0.0, fraction * base_sd)

            low, high = self._support.get(column, (jittered, jittered))
            domain = DOMAIN_BOUNDS.get(column)
            if domain:
                low = max(low, domain[0])
                high = min(high, domain[1])
            output[column] = _public_numeric_value(column, min(max(jittered, low), high))

        return {column: output.get(column, "") for column in REQUIRED_SYNTHETIC_COLUMNS}

    @staticmethod
    def _stdev(rows: Sequence[Mapping[str, object]], column: str) -> float:
        values = [
            value
            for value in (parse_numeric_midpoint(row.get(column)) for row in rows)
            if value is not None
        ]
        if len(values) < 2:
            return 0.0
        return float(pstdev(values))

    @staticmethod
    def _support_range(rows: Sequence[Mapping[str, object]], column: str) -> tuple[float, float]:
        values = [
            value
            for value in (parse_numeric_midpoint(row.get(column)) for row in rows)
            if value is not None
        ]
        if not values:
            return (0.0, 0.0)
        return (min(values), max(values))


def _public_numeric_value(column: str, value: float) -> int | float:
    if column == "year":
        return int(round(value))
    if column in {"temp_c", "stirring_rpm", "time_days", "ch4_mL_per_gVS"}:
        return round(value, 3)
    return round(value, 3)
