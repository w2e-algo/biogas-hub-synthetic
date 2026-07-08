"""Course-safe methane-yield generator used by the public release CLI."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Sequence

from biogas_hub.data.schema import METHANE_YIELD_COLUMNS

DEFAULT_METHANE_PROFILES = [
    {
        "feedstock_type": "crop_residue",
        "substrate_category": "lignocellulosic_residue",
        "pretreatment": "mechanical",
        "reactor_type": "CSTR",
        "temperature_range_c": [35.0, 55.0],
        "retention_time_range_days": [18.0, 40.0],
        "yield_range_m3_ch4_per_kg_vs": [0.16, 0.34],
    },
    {
        "feedstock_type": "food_waste",
        "substrate_category": "source_separated_organics",
        "pretreatment": "screening",
        "reactor_type": "CSTR",
        "temperature_range_c": [34.0, 52.0],
        "retention_time_range_days": [15.0, 32.0],
        "yield_range_m3_ch4_per_kg_vs": [0.28, 0.58],
    },
    {
        "feedstock_type": "manure",
        "substrate_category": "agricultural_residue",
        "pretreatment": "none",
        "reactor_type": "covered_lagoon",
        "temperature_range_c": [28.0, 42.0],
        "retention_time_range_days": [20.0, 55.0],
        "yield_range_m3_ch4_per_kg_vs": [0.12, 0.29],
    },
    {
        "feedstock_type": "sludge",
        "substrate_category": "wastewater_residual",
        "pretreatment": "thickening",
        "reactor_type": "CSTR",
        "temperature_range_c": [32.0, 40.0],
        "retention_time_range_days": [14.0, 28.0],
        "yield_range_m3_ch4_per_kg_vs": [0.18, 0.38],
    },
    {
        "feedstock_type": "green_waste",
        "substrate_category": "green_organics",
        "pretreatment": "mechanical",
        "reactor_type": "dry_batch",
        "temperature_range_c": [30.0, 55.0],
        "retention_time_range_days": [21.0, 45.0],
        "yield_range_m3_ch4_per_kg_vs": [0.14, 0.31],
    },
]


@dataclass(frozen=True)
class MethaneYieldGeneratorConfig:
    scenario_count: int
    random_seed: int = 42
    quality_flag: str = "course_safe_synthetic"
    profiles: Sequence[dict[str, object]] = tuple(DEFAULT_METHANE_PROFILES)


def generate_course_safe_methane_yield(config: MethaneYieldGeneratorConfig) -> list[dict[str, object]]:
    rng = random.Random(config.random_seed)
    rows: list[dict[str, object]] = []
    for index in range(1, config.scenario_count + 1):
        profile = dict(rng.choice(list(config.profiles)))
        scenario_type = _scenario_type_for_index(index, config.scenario_count)
        low_yield = scenario_type == "low_yield_stress"
        low, high = [float(value) for value in profile["yield_range_m3_ch4_per_kg_vs"]]
        if low_yield:
            high = max(low + 0.04, high * 0.82)
        yield_value = round(rng.uniform(low, high), 3)

        temp_low, temp_high = [float(value) for value in profile["temperature_range_c"]]
        rt_low, rt_high = [float(value) for value in profile["retention_time_range_days"]]
        rows.append(
            {
                "scenario_id": f"course-safe-{index:04d}",
                "feedstock_type": str(profile["feedstock_type"]),
                "substrate_category": str(profile["substrate_category"]),
                "pretreatment": str(profile["pretreatment"]),
                "reactor_type": str(profile["reactor_type"]),
                "temperature_c": round(rng.uniform(temp_low, temp_high), 1),
                "retention_time_days": round(rng.uniform(rt_low, rt_high), 1),
                "methane_yield_m3_ch4_per_kg_vs": yield_value,
                "yield_uncertainty_pct": round(rng.uniform(8.0, 22.0), 1),
                "quality_flag": config.quality_flag if not low_yield else "stress_test",
            }
        )
    return rows


def _scenario_type_for_index(index: int, scenario_count: int) -> str:
    order = ["baseline", "high_feedstock", "low_feedstock", "high_price_volatility", "low_yield_stress", "transport_disruption"]
    return order[(index - 1) % min(len(order), max(1, scenario_count))]


__all__ = ["DEFAULT_METHANE_PROFILES", "METHANE_YIELD_COLUMNS", "MethaneYieldGeneratorConfig", "generate_course_safe_methane_yield"]