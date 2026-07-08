"""Public schema definitions for course-safe synthetic outputs."""

from __future__ import annotations

METHANE_YIELD_COLUMNS = [
    "scenario_id",
    "feedstock_type",
    "substrate_category",
    "pretreatment",
    "reactor_type",
    "temperature_c",
    "retention_time_days",
    "methane_yield_m3_ch4_per_kg_vs",
    "yield_uncertainty_pct",
    "quality_flag",
]

FEEDSTOCK_SOURCE_COLUMNS = [
    "scenario_id",
    "feedstock_source_id",
    "feedstock_type",
    "annual_quantity_tonnes",
    "seasonal_availability_factor",
    "moisture_pct",
    "volatile_solids_pct",
    "contamination_risk",
    "gate_fee_aud_per_tonne",
]

FACILITY_PARAMETER_COLUMNS = [
    "scenario_id",
    "facility_candidate_id",
    "capacity_tonnes_per_year",
    "capex_aud",
    "fixed_opex_aud_per_year",
    "variable_opex_aud_per_tonne",
    "water_use_kl_per_tonne",
    "electricity_use_kwh_per_tonne",
    "chp_electrical_efficiency",
    "chp_heat_efficiency",
    "discount_rate",
    "project_life_years",
]

LOGISTICS_COLUMNS = [
    "scenario_id",
    "feedstock_source_id",
    "facility_candidate_id",
    "distance_km",
    "transport_cost_aud_per_tonne_km",
    "transport_emissions_kgco2e_per_tonne_km",
    "collection_radius_km",
]

MARKET_COLUMNS = [
    "scenario_id",
    "electricity_price_aud_per_mwh",
    "heat_price_aud_per_gj",
    "carbon_price_aud_per_tco2e",
    "renewable_certificate_value_aud_per_mwh",
    "price_volatility_flag",
]

SCENARIO_COLUMNS = [
    "scenario_id",
    "scenario_type",
    "feedstock_source_id",
    "facility_candidate_id",
    "feedstock_type",
    "annual_quantity_tonnes",
    "capacity_tonnes_per_year",
    "distance_km",
    "expected_energy_mwh_per_year",
]

SCENARIO_METADATA_COLUMNS = [
    "scenario_id",
    "scenario_type",
    "random_seed",
    "generated_at",
    "course_safe_flag",
    "source_mode",
    "validation_status",
]

TABLE_SCHEMAS = {
    "methane_yield.csv": METHANE_YIELD_COLUMNS,
    "feedstock_sources.csv": FEEDSTOCK_SOURCE_COLUMNS,
    "facility_parameters.csv": FACILITY_PARAMETER_COLUMNS,
    "logistics.csv": LOGISTICS_COLUMNS,
    "market_assumptions.csv": MARKET_COLUMNS,
    "scenarios.csv": SCENARIO_COLUMNS,
    "scenario_metadata.csv": SCENARIO_METADATA_COLUMNS,
}

TABLE_UNITS = {
    "methane_yield_m3_ch4_per_kg_vs": "m3 CH4/kg VS",
    "annual_quantity_tonnes": "tonnes/year",
    "capacity_tonnes_per_year": "tonnes/year",
    "distance_km": "km",
    "transport_cost_aud_per_tonne_km": "AUD/tonne-km",
    "transport_emissions_kgco2e_per_tonne_km": "kgCO2e/tonne-km",
    "electricity_price_aud_per_mwh": "AUD/MWh",
    "heat_price_aud_per_gj": "AUD/GJ",
    "carbon_price_aud_per_tco2e": "AUD/tCO2e",
}

VALID_PRICE_VOLATILITY_FLAGS = {"low", "medium", "high"}
VALID_CONTAMINATION_RISKS = {"low", "medium", "high"}
VALID_QUALITY_FLAGS = {"course_safe_synthetic", "stress_test"}