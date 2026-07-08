"""Public-safe synthetic regional biogas scenario generator."""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from biogas_hub.data.methane_yield import parse_numeric_midpoint

SCENARIO_COLUMNS = [
    "scenario_id",
    "scenario_name",
    "source_mode",
    "scenario_set",
    "feedstock_source_id",
    "feedstock_type",
    "substrate",
    "seasonality_profile",
    "annual_quantity_tonnes",
    "moisture_fraction",
    "ts_fraction",
    "vs_fraction",
    "methane_yield_ml_g_vs",
    "facility_capacity_tonnes_year",
    "capex_aud",
    "opex_aud_year",
    "water_m3_year",
    "electricity_kwh_year",
    "heat_gj_year",
    "logistics_distance_km",
    "collection_radius_km",
    "transport_cost_aud_tonne",
    "logistics_emissions_kgco2e_tonne",
    "electricity_price_aud_kwh",
    "gas_price_aud_gj",
    "carbon_price_aud_tco2e",
    "market_volatility_fraction",
    "expected_ch4_nm3_year",
    "expected_energy_mwh_year",
    "mass_balance_ratio",
    "feasible_for_optimisation",
]

CANONICAL_UNITS = {
    "annual_quantity_tonnes": "tonnes/year",
    "moisture_fraction": "fraction wet mass",
    "ts_fraction": "fraction wet mass",
    "vs_fraction": "fraction wet mass",
    "methane_yield_ml_g_vs": "mL CH4 / g VS",
    "facility_capacity_tonnes_year": "tonnes/year",
    "capex_aud": "AUD",
    "opex_aud_year": "AUD/year",
    "water_m3_year": "m3/year",
    "electricity_kwh_year": "kWh/year",
    "heat_gj_year": "GJ/year",
    "logistics_distance_km": "km",
    "collection_radius_km": "km",
    "transport_cost_aud_tonne": "AUD/tonne",
    "logistics_emissions_kgco2e_tonne": "kg CO2e/tonne",
    "electricity_price_aud_kwh": "AUD/kWh",
    "gas_price_aud_gj": "AUD/GJ",
    "carbon_price_aud_tco2e": "AUD/tCO2e",
    "expected_ch4_nm3_year": "Nm3 CH4/year",
    "expected_energy_mwh_year": "MWh/year",
}

FEEDSTOCK_RANGES = {
    "crop_residue": {
        "quantity": (5_000, 60_000, 100),
        "moisture": (0.10, 0.35, 0.01),
        "vs_ts": (0.72, 0.92, 0.01),
        "distance": (15, 150, 1),
    },
    "food_waste": {
        "quantity": (2_000, 35_000, 100),
        "moisture": (0.62, 0.86, 0.01),
        "vs_ts": (0.75, 0.93, 0.01),
        "distance": (5, 80, 1),
    },
    "manure": {
        "quantity": (8_000, 90_000, 100),
        "moisture": (0.72, 0.90, 0.01),
        "vs_ts": (0.62, 0.84, 0.01),
        "distance": (5, 70, 1),
    },
    "sludge": {
        "quantity": (3_000, 50_000, 100),
        "moisture": (0.78, 0.94, 0.01),
        "vs_ts": (0.50, 0.78, 0.01),
        "distance": (5, 60, 1),
    },
    "meat_processing": {
        "quantity": (1_000, 30_000, 100),
        "moisture": (0.52, 0.82, 0.01),
        "vs_ts": (0.72, 0.94, 0.01),
        "distance": (2, 45, 1),
    },
    "green_waste": {
        "quantity": (2_000, 40_000, 100),
        "moisture": (0.35, 0.75, 0.01),
        "vs_ts": (0.62, 0.88, 0.01),
        "distance": (5, 100, 1),
    },
    "generic": {
        "quantity": (2_000, 45_000, 100),
        "moisture": (0.35, 0.85, 0.01),
        "vs_ts": (0.55, 0.90, 0.01),
        "distance": (5, 120, 1),
    },
}

SEASONALITY_PROFILES = ["flat", "harvest_peak", "winter_peak", "summer_peak", "shoulder_peak"]
SCENARIO_SETS = ["teaching", "exploratory_ml", "optimisation_smoke", "uncertainty"]


@dataclass(frozen=True)
class ScenarioGeneratorConfig:
    n_rows: int = 500
    seed: int = 42


class TEASafeParameterGenerator:
    """Sample public assumptions from documented ranges, not workbook values."""

    def __init__(self, seed: int = 42) -> None:
        self.random = random.Random(seed)

    def sample(self, methane_row: Mapping[str, object], index: int) -> dict[str, object]:
        substrate = str(methane_row.get("substrate") or "generic feedstock").strip() or "generic feedstock"
        feedstock_type = classify_feedstock(substrate)
        ranges = FEEDSTOCK_RANGES[feedstock_type]

        quantity = self._round_uniform(*ranges["quantity"])
        moisture = self._round_uniform(*ranges["moisture"])
        vs_ts = self._round_uniform(*ranges["vs_ts"])
        ts_fraction = round(1.0 - moisture, 3)
        vs_fraction = round(ts_fraction * vs_ts, 3)
        methane_yield = _bounded(
            parse_numeric_midpoint(methane_row.get("ch4_mL_per_gVS")),
            low=50.0,
            high=850.0,
            default=self.random.uniform(180.0, 420.0),
        )
        methane_yield = round(methane_yield, 3)

        capacity = self._round_to(quantity * self.random.uniform(0.9, 1.25), 100.0)
        capex_per_capacity = self._round_uniform(450.0, 1450.0, 10.0)
        capex = self._round_to(capacity * capex_per_capacity, 10_000.0)
        opex = self._round_to(capex * self._round_uniform(0.045, 0.12, 0.005), 1_000.0)

        distance = self._round_uniform(*ranges["distance"])
        radius = min(180.0, self._round_to(distance * self.random.uniform(1.05, 1.45) + self.random.uniform(3, 15), 1.0))
        transport_cost = round(3.5 + distance * self.random.uniform(0.09, 0.22), 2)
        logistics_emissions = round(distance * self.random.uniform(0.08, 0.18), 3)

        water = self._round_to(quantity * self.random.uniform(0.15, 2.4), 100.0)
        electricity = self._round_to(quantity * self.random.uniform(12.0, 95.0), 100.0)
        heat = self._round_to(quantity * self.random.uniform(0.02, 0.28), 10.0)

        expected_ch4 = self._round_to(quantity * vs_fraction * methane_yield, 100.0)
        expected_energy = self._round_to(expected_ch4 * 9.97 / 1000.0, 10.0)
        mass_balance = round(min(max(0.66 + moisture * 0.28 + self.random.uniform(-0.04, 0.04), 0.55), 1.08), 3)

        feasible = (
            quantity > 0
            and capacity >= quantity * 0.85
            and 0.0 < vs_fraction <= ts_fraction <= 0.95
            and distance <= radius <= 180.0
            and capex > 0
            and expected_energy > 0
            and 0.5 <= mass_balance <= 1.15
        )

        scenario_id = f"pub-syn-{index:04d}"
        return {
            "scenario_id": scenario_id,
            "scenario_name": f"Public synthetic scenario {index:04d}",
            "source_mode": "public_synthetic",
            "scenario_set": self.random.choice(SCENARIO_SETS),
            "feedstock_source_id": f"{feedstock_type}_{self.random.randint(1, 99):02d}",
            "feedstock_type": feedstock_type,
            "substrate": substrate,
            "seasonality_profile": self.random.choice(SEASONALITY_PROFILES),
            "annual_quantity_tonnes": int(quantity),
            "moisture_fraction": moisture,
            "ts_fraction": ts_fraction,
            "vs_fraction": vs_fraction,
            "methane_yield_ml_g_vs": methane_yield,
            "facility_capacity_tonnes_year": int(capacity),
            "capex_aud": int(capex),
            "opex_aud_year": int(opex),
            "water_m3_year": int(water),
            "electricity_kwh_year": int(electricity),
            "heat_gj_year": int(heat),
            "logistics_distance_km": distance,
            "collection_radius_km": radius,
            "transport_cost_aud_tonne": transport_cost,
            "logistics_emissions_kgco2e_tonne": logistics_emissions,
            "electricity_price_aud_kwh": self._round_uniform(0.08, 0.28, 0.005),
            "gas_price_aud_gj": self._round_uniform(7.0, 25.0, 0.5),
            "carbon_price_aud_tco2e": self._round_uniform(0.0, 80.0, 1.0),
            "market_volatility_fraction": self._round_uniform(0.05, 0.35, 0.01),
            "expected_ch4_nm3_year": int(expected_ch4),
            "expected_energy_mwh_year": int(expected_energy),
            "mass_balance_ratio": mass_balance,
            "feasible_for_optimisation": str(feasible).lower(),
        }

    def _round_uniform(self, low: float, high: float, step: float) -> float:
        value = self.random.uniform(low, high)
        return round(round(value / step) * step, _decimal_places(step))

    @staticmethod
    def _round_to(value: float, step: float) -> float:
        return round(value / step) * step


def generate_scenarios(
    methane_rows: Sequence[Mapping[str, object]],
    config: ScenarioGeneratorConfig | None = None,
) -> list[dict[str, object]]:
    if not methane_rows:
        raise ValueError("Scenario generation requires at least one methane-yield row.")

    config = config or ScenarioGeneratorConfig()
    rng = random.Random(config.seed)
    parameter_generator = TEASafeParameterGenerator(config.seed)
    rows: list[dict[str, object]] = []
    for index in range(1, config.n_rows + 1):
        methane_row = rng.choice(list(methane_rows))
        rows.append(parameter_generator.sample(methane_row, index))
    return rows


def validate_scenario_rows(rows: Sequence[Mapping[str, object]]) -> list[str]:
    issues: list[str] = []
    if not rows:
        return ["scenario dataset has no rows"]

    missing = [column for column in SCENARIO_COLUMNS if column not in rows[0]]
    if missing:
        issues.append(f"missing columns: {', '.join(missing)}")

    for index, row in enumerate(rows, start=1):
        for column in SCENARIO_COLUMNS:
            if column not in row:
                continue
        numeric_non_negative = [
            "annual_quantity_tonnes",
            "facility_capacity_tonnes_year",
            "capex_aud",
            "opex_aud_year",
            "water_m3_year",
            "electricity_kwh_year",
            "heat_gj_year",
            "logistics_distance_km",
            "collection_radius_km",
            "transport_cost_aud_tonne",
            "logistics_emissions_kgco2e_tonne",
            "expected_ch4_nm3_year",
            "expected_energy_mwh_year",
        ]
        for column in numeric_non_negative:
            value = parse_numeric_midpoint(row.get(column))
            if value is None or value < 0:
                issues.append(f"row {index} {column} must be non-negative")
                break

        moisture = parse_numeric_midpoint(row.get("moisture_fraction"))
        ts = parse_numeric_midpoint(row.get("ts_fraction"))
        vs = parse_numeric_midpoint(row.get("vs_fraction"))
        if moisture is None or ts is None or vs is None or not (0.0 <= moisture <= 0.98 and 0.0 < vs <= ts <= 0.98):
            issues.append(f"row {index} solids fractions outside realistic ranges")

        distance = parse_numeric_midpoint(row.get("logistics_distance_km"))
        radius = parse_numeric_midpoint(row.get("collection_radius_km"))
        if distance is None or radius is None or distance > radius or radius > 180:
            issues.append(f"row {index} infeasible collection radius")

        mass_balance = parse_numeric_midpoint(row.get("mass_balance_ratio"))
        energy = parse_numeric_midpoint(row.get("expected_energy_mwh_year"))
        ch4 = parse_numeric_midpoint(row.get("expected_ch4_nm3_year"))
        if mass_balance is None or not 0.5 <= mass_balance <= 1.15:
            issues.append(f"row {index} mass balance ratio outside sanity bounds")
        if energy is None or ch4 is None or energy <= 0 or ch4 <= 0:
            issues.append(f"row {index} energy balance output must be positive")
    return issues


def optimisation_smoke_test(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    feasible_rows = [row for row in rows if str(row.get("feasible_for_optimisation")).lower() == "true"]
    if not feasible_rows:
        return {"feasible": False, "selected_scenario_id": "", "objective_value": 0.0}

    def objective(row: Mapping[str, object]) -> float:
        energy = parse_numeric_midpoint(row.get("expected_energy_mwh_year")) or 0.0
        capex = parse_numeric_midpoint(row.get("capex_aud")) or 0.0
        transport = parse_numeric_midpoint(row.get("transport_cost_aud_tonne")) or 0.0
        quantity = parse_numeric_midpoint(row.get("annual_quantity_tonnes")) or 0.0
        cost_scale = capex / 1_000_000.0 + transport * quantity / 100_000.0
        return energy / cost_scale if cost_scale > 0 else 0.0

    selected = max(feasible_rows, key=objective)
    return {
        "feasible": True,
        "selected_scenario_id": selected.get("scenario_id", ""),
        "objective_value": round(objective(selected), 3),
    }


def read_csv_rows(path: str | Path) -> list[dict[str, object]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_scenarios(path: str | Path, rows: Sequence[Mapping[str, object]]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SCENARIO_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in SCENARIO_COLUMNS})


def classify_feedstock(substrate: str) -> str:
    text = substrate.lower()
    if any(token in text for token in ["straw", "stover", "corn", "wheat", "rice", "bagasse", "crop", "sorghum"]):
        return "crop_residue"
    if any(token in text for token in ["food", "kitchen", "vegetable", "fruit", "molasses"]):
        return "food_waste"
    if any(token in text for token in ["manure", "slurry", "paunch"]):
        return "manure"
    if any(token in text for token in ["sludge", "wastewater", "sewage", "activated"]):
        return "sludge"
    if any(token in text for token in ["slaughter", "blood", "offal", "render", "meat", "feather"]):
        return "meat_processing"
    if any(token in text for token in ["grass", "garden", "green", "reed", "switchgrass"]):
        return "green_waste"
    return "generic"


def _bounded(value: float | None, *, low: float, high: float, default: float) -> float:
    candidate = default if value is None else value
    return min(max(candidate, low), high)


def _decimal_places(step: float) -> int:
    text = f"{step:.10f}".rstrip("0")
    if "." not in text:
        return 0
    return len(text.split(".", 1)[1])
