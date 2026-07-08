"""Generate multi-table course-safe synthetic outputs for the public release."""

from __future__ import annotations

import csv
import datetime as dt
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from biogas_hub.data.schema import (
    FACILITY_PARAMETER_COLUMNS,
    FEEDSTOCK_SOURCE_COLUMNS,
    LOGISTICS_COLUMNS,
    MARKET_COLUMNS,
    METHANE_YIELD_COLUMNS,
    SCENARIO_COLUMNS,
    SCENARIO_METADATA_COLUMNS,
    TABLE_SCHEMAS,
)
from biogas_hub.synthetic.methane_yield_generator import MethaneYieldGeneratorConfig, generate_course_safe_methane_yield
from biogas_hub.synthetic.scenario import TEASafeParameterGenerator

OUTPUT_FILES = {
    "methane_yield": "methane_yield.csv",
    "feedstock_sources": "feedstock_sources.csv",
    "facility_parameters": "facility_parameters.csv",
    "logistics": "logistics.csv",
    "market_assumptions": "market_assumptions.csv",
    "scenarios": "scenarios.csv",
    "scenario_metadata": "scenario_metadata.csv",
}


@dataclass(frozen=True)
class CourseSafeGeneratorConfig:
    scenario_count: int = 24
    random_seed: int = 42
    source_mode: str = "course_safe"
    course_safe_flag: bool = True
    scenario_flags: Mapping[str, bool] | None = None


def generate_course_safe_dataset(config: CourseSafeGeneratorConfig) -> dict[str, list[dict[str, object]]]:
    methane_rows = generate_course_safe_methane_yield(
        MethaneYieldGeneratorConfig(scenario_count=config.scenario_count, random_seed=config.random_seed)
    )
    rng = random.Random(config.random_seed)
    parameter_generator = TEASafeParameterGenerator(config.random_seed)
    generated_at = dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    dataset = {
        "methane_yield": [],
        "feedstock_sources": [],
        "facility_parameters": [],
        "logistics": [],
        "market_assumptions": [],
        "scenarios": [],
        "scenario_metadata": [],
    }

    scenario_types = _enabled_scenario_types(config.scenario_flags)
    for index, methane_row in enumerate(methane_rows, start=1):
        methane_for_sampling = {
            "substrate": methane_row["feedstock_type"],
            "reactor_type": methane_row["reactor_type"],
            "pretreat_class": methane_row["pretreatment"],
            "temp_c": methane_row["temperature_c"],
            "time_days": methane_row["retention_time_days"],
            "ch4_mL_per_gVS": float(methane_row["methane_yield_m3_ch4_per_kg_vs"]) * 1000.0,
        }
        flat = parameter_generator.sample(methane_for_sampling, index)
        scenario_type = scenario_types[(index - 1) % len(scenario_types)]
        feedstock_quantity = _adjust_quantity(float(flat["annual_quantity_tonnes"]), scenario_type)
        capacity = max(_round_to(feedstock_quantity * _capacity_factor(scenario_type, rng), 100.0), 500.0)
        distance = _adjust_distance(float(flat["logistics_distance_km"]), scenario_type)
        radius = max(distance, min(180.0, float(flat["collection_radius_km"]) + (12.0 if scenario_type == "transport_disruption" else 0.0)))
        fixed_opex = _round_to(float(flat["opex_aud_year"]) * rng.uniform(0.42, 0.68), 1000.0)
        variable_opex = round(max((float(flat["opex_aud_year"]) - fixed_opex) / max(feedstock_quantity, 1.0), 6.0), 1)
        electricity_per_tonne = round(float(flat["electricity_kwh_year"]) / max(feedstock_quantity, 1.0), 1)
        water_per_tonne = round(float(flat["water_m3_year"]) / max(feedstock_quantity, 1.0), 2)
        transport_cost_per_tonne_km = round(float(flat["transport_cost_aud_tonne"]) / max(distance, 1.0), 3)
        transport_emissions_per_tonne_km = round(float(flat["logistics_emissions_kgco2e_tonne"]) / max(distance, 1.0), 3)
        volatility_flag = _volatility_flag(scenario_type, float(flat["market_volatility_fraction"]))
        electricity_price_mwh = round(float(flat["electricity_price_aud_kwh"]) * 1000.0, -1)
        heat_price_gj = round(float(flat["gas_price_aud_gj"]), 1)
        certificate_value = round(max(0.0, electricity_price_mwh * rng.uniform(0.06, 0.18)), -1)
        methane_output = round(feedstock_quantity * float(methane_row["methane_yield_m3_ch4_per_kg_vs"]) * rng.uniform(55.0, 95.0), -1)
        energy_output = round(methane_output * 0.00997, 1)
        scenario_id = str(methane_row["scenario_id"])
        feedstock_source_id = f"src-{index:04d}"
        facility_candidate_id = f"fac-{index:04d}"

        dataset["methane_yield"].append({column: methane_row[column] for column in METHANE_YIELD_COLUMNS})
        dataset["feedstock_sources"].append(
            {
                "scenario_id": scenario_id,
                "feedstock_source_id": feedstock_source_id,
                "feedstock_type": methane_row["feedstock_type"],
                "annual_quantity_tonnes": int(feedstock_quantity),
                "seasonal_availability_factor": round(_seasonality_factor(scenario_type, rng), 2),
                "moisture_pct": round(float(flat["moisture_fraction"]) * 100.0, 1),
                "volatile_solids_pct": round(float(flat["vs_fraction"]) * 100.0, 1),
                "contamination_risk": _contamination_risk(methane_row["feedstock_type"], rng),
                "gate_fee_aud_per_tonne": round(_gate_fee(methane_row["feedstock_type"], rng), -1),
            }
        )
        dataset["facility_parameters"].append(
            {
                "scenario_id": scenario_id,
                "facility_candidate_id": facility_candidate_id,
                "capacity_tonnes_per_year": int(capacity),
                "capex_aud": int(_round_to(float(flat["capex_aud"]), 10_000.0)),
                "fixed_opex_aud_per_year": int(fixed_opex),
                "variable_opex_aud_per_tonne": variable_opex,
                "water_use_kl_per_tonne": water_per_tonne,
                "electricity_use_kwh_per_tonne": electricity_per_tonne,
                "chp_electrical_efficiency": round(rng.uniform(0.31, 0.42), 2),
                "chp_heat_efficiency": round(rng.uniform(0.34, 0.48), 2),
                "discount_rate": round(rng.uniform(0.06, 0.12), 2),
                "project_life_years": int(rng.choice([15, 18, 20, 22])),
            }
        )
        dataset["logistics"].append(
            {
                "scenario_id": scenario_id,
                "feedstock_source_id": feedstock_source_id,
                "facility_candidate_id": facility_candidate_id,
                "distance_km": round(distance, 1),
                "transport_cost_aud_per_tonne_km": transport_cost_per_tonne_km,
                "transport_emissions_kgco2e_per_tonne_km": transport_emissions_per_tonne_km,
                "collection_radius_km": round(radius, 1),
            }
        )
        dataset["market_assumptions"].append(
            {
                "scenario_id": scenario_id,
                "electricity_price_aud_per_mwh": electricity_price_mwh,
                "heat_price_aud_per_gj": heat_price_gj,
                "carbon_price_aud_per_tco2e": round(float(flat["carbon_price_aud_tco2e"]), 0),
                "renewable_certificate_value_aud_per_mwh": certificate_value,
                "price_volatility_flag": volatility_flag,
            }
        )
        dataset["scenarios"].append(
            {
                "scenario_id": scenario_id,
                "scenario_type": scenario_type,
                "feedstock_source_id": feedstock_source_id,
                "facility_candidate_id": facility_candidate_id,
                "feedstock_type": methane_row["feedstock_type"],
                "annual_quantity_tonnes": int(feedstock_quantity),
                "capacity_tonnes_per_year": int(capacity),
                "distance_km": round(distance, 1),
                "expected_energy_mwh_per_year": energy_output,
            }
        )
        dataset["scenario_metadata"].append(
            {
                "scenario_id": scenario_id,
                "scenario_type": scenario_type,
                "random_seed": config.random_seed,
                "generated_at": generated_at,
                "course_safe_flag": str(config.course_safe_flag).lower(),
                "source_mode": config.source_mode,
                "validation_status": "pending",
            }
        )
    return dataset


def write_course_safe_dataset(output_dir: str | Path, dataset: Mapping[str, Sequence[Mapping[str, object]]]) -> dict[str, Path]:
    base = Path(output_dir)
    base.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for key, filename in OUTPUT_FILES.items():
        rows = list(dataset[key])
        fieldnames = TABLE_SCHEMAS[filename]
        destination = base / filename
        with destination.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow({name: row.get(name, "") for name in fieldnames})
        paths[key] = destination
    return paths


def _enabled_scenario_types(flags: Mapping[str, bool] | None) -> list[str]:
    default = [
        "baseline",
        "high_feedstock",
        "low_feedstock",
        "high_price_volatility",
        "low_yield_stress",
        "transport_disruption",
    ]
    if not flags:
        return default
    enabled = [name for name in default if bool(flags.get(name, False))]
    return enabled or ["baseline"]


def _adjust_quantity(quantity: float, scenario_type: str) -> float:
    multipliers = {
        "baseline": 1.0,
        "high_feedstock": 1.28,
        "low_feedstock": 0.72,
        "high_price_volatility": 1.0,
        "low_yield_stress": 0.92,
        "transport_disruption": 0.9,
    }
    return max(_round_to(quantity * multipliers.get(scenario_type, 1.0), 100.0), 100.0)


def _capacity_factor(scenario_type: str, rng: random.Random) -> float:
    if scenario_type == "low_feedstock":
        return rng.uniform(1.05, 1.35)
    if scenario_type == "transport_disruption":
        return rng.uniform(1.02, 1.18)
    return rng.uniform(1.0, 1.22)


def _adjust_distance(distance: float, scenario_type: str) -> float:
    if scenario_type == "transport_disruption":
        return min(distance * 1.35 + 5.0, 170.0)
    return distance


def _seasonality_factor(scenario_type: str, rng: random.Random) -> float:
    if scenario_type == "high_feedstock":
        return rng.uniform(1.0, 1.2)
    if scenario_type == "low_feedstock":
        return rng.uniform(0.65, 0.95)
    return rng.uniform(0.8, 1.1)


def _contamination_risk(feedstock_type: str, rng: random.Random) -> str:
    if feedstock_type in {"food_waste", "sludge"}:
        choices = ["medium", "high"]
    elif feedstock_type == "manure":
        choices = ["low", "medium"]
    else:
        choices = ["low", "medium"]
    return rng.choice(choices)


def _gate_fee(feedstock_type: str, rng: random.Random) -> float:
    if feedstock_type == "food_waste":
        return rng.uniform(40.0, 120.0)
    if feedstock_type == "sludge":
        return rng.uniform(20.0, 80.0)
    if feedstock_type == "manure":
        return rng.uniform(-20.0, 20.0)
    return rng.uniform(-10.0, 50.0)


def _volatility_flag(scenario_type: str, volatility_fraction: float) -> str:
    if scenario_type == "high_price_volatility" or volatility_fraction >= 0.22:
        return "high"
    if volatility_fraction <= 0.1:
        return "low"
    return "medium"


def _round_to(value: float, step: float) -> float:
    return round(value / step) * step


__all__ = ["CourseSafeGeneratorConfig", "OUTPUT_FILES", "generate_course_safe_dataset", "write_course_safe_dataset"]