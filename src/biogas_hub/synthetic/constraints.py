"""Constraint and plausibility checks for public course-safe outputs."""

from __future__ import annotations

from typing import Mapping, Sequence

from biogas_hub.data.schema import VALID_CONTAMINATION_RISKS, VALID_PRICE_VOLATILITY_FLAGS, VALID_QUALITY_FLAGS


def dataset_constraint_issues(dataset: Mapping[str, Sequence[Mapping[str, object]]]) -> list[str]:
    issues: list[str] = []
    methane_rows = list(dataset.get("methane_yield", []))
    feedstock_rows = list(dataset.get("feedstock_sources", []))
    facility_rows = list(dataset.get("facility_parameters", []))
    logistics_rows = list(dataset.get("logistics", []))
    market_rows = list(dataset.get("market_assumptions", []))
    scenario_rows = list(dataset.get("scenarios", []))
    metadata_rows = list(dataset.get("scenario_metadata", []))

    scenario_ids = {str(row.get("scenario_id", "")) for row in methane_rows}
    if len(scenario_ids) != len(methane_rows):
        issues.append("scenario_id values must be unique in methane_yield.csv")

    for name, rows in dataset.items():
        for row in rows:
            if str(row.get("scenario_id", "")) not in scenario_ids:
                issues.append(f"{name} contains scenario_id missing from methane_yield")
                break

    for row in methane_rows:
        yield_value = float(row.get("methane_yield_m3_ch4_per_kg_vs", 0.0))
        if yield_value <= 0 or yield_value > 1.2:
            issues.append("methane yield must stay within plausible configured bounds")
            break
        uncertainty = float(row.get("yield_uncertainty_pct", 0.0))
        if uncertainty < 0 or uncertainty > 100:
            issues.append("yield uncertainty percent must be within 0-100")
            break
        if str(row.get("quality_flag", "")) not in VALID_QUALITY_FLAGS:
            issues.append("quality_flag contains an invalid category")
            break

    facility_by_scenario = {str(row["scenario_id"]): row for row in facility_rows}
    logistics_by_scenario = {str(row["scenario_id"]): row for row in logistics_rows}
    market_by_scenario = {str(row["scenario_id"]): row for row in market_rows}
    metadata_by_scenario = {str(row["scenario_id"]): row for row in metadata_rows}

    for row in feedstock_rows:
        quantity = float(row.get("annual_quantity_tonnes", 0.0))
        moisture = float(row.get("moisture_pct", 0.0))
        volatile_solids = float(row.get("volatile_solids_pct", 0.0))
        if quantity < 0:
            issues.append("feedstock annual quantity must be non-negative")
            break
        if not 0 <= moisture <= 100 or not 0 <= volatile_solids <= 100:
            issues.append("feedstock percentages must be within 0-100")
            break
        if str(row.get("contamination_risk", "")) not in VALID_CONTAMINATION_RISKS:
            issues.append("contamination_risk contains an invalid category")
            break
        facility = facility_by_scenario.get(str(row.get("scenario_id")))
        if not facility:
            issues.append("feedstock row missing linked facility row")
            break
        capacity = float(facility.get("capacity_tonnes_per_year", 0.0))
        if capacity <= 0:
            issues.append("facility capacity must be positive")
            break
        if quantity > capacity:
            issues.append("facility capacity exceeded by allocated annual feedstock")
            break

    for row in facility_rows:
        if float(row.get("capacity_tonnes_per_year", 0.0)) <= 0:
            issues.append("facility capacity must be positive")
            break
        if not 0 <= float(row.get("chp_electrical_efficiency", 0.0)) <= 1:
            issues.append("chp electrical efficiency must be within 0-1")
            break
        if not 0 <= float(row.get("chp_heat_efficiency", 0.0)) <= 1:
            issues.append("chp heat efficiency must be within 0-1")
            break
        if not 0 <= float(row.get("discount_rate", 0.0)) <= 1:
            issues.append("discount_rate must be within 0-1")
            break

    for row in logistics_rows:
        distance = float(row.get("distance_km", 0.0))
        radius = float(row.get("collection_radius_km", 0.0))
        if distance < 0 or radius < 0:
            issues.append("logistics distances must be non-negative")
            break
        if distance > radius:
            issues.append("transport distance must be within collection radius")
            break

    for row in market_rows:
        if str(row.get("price_volatility_flag", "")) not in VALID_PRICE_VOLATILITY_FLAGS:
            issues.append("price_volatility_flag contains an invalid category")
            break

    for row in scenario_rows:
        if float(row.get("expected_energy_mwh_per_year", 0.0)) <= 0:
            issues.append("expected energy output must be positive")
            break

    for scenario_id, metadata in metadata_by_scenario.items():
        if str(metadata.get("course_safe_flag", "")).lower() != "true":
            issues.append(f"scenario {scenario_id} must declare course_safe_flag true")
            break
        if str(metadata.get("source_mode", "")) != "course_safe":
            issues.append(f"scenario {scenario_id} must declare course_safe source_mode")
            break

    return issues


__all__ = ["dataset_constraint_issues"]