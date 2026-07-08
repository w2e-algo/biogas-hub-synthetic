# Data Dictionary

This Phase 1/2 MVP release generates seven linked course-safe tables under `data/synthetic/`.

## methane_yield.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Synthetic scenario key used across all public tables | n/a | unique text |
| feedstock_type | Broad feedstock family | n/a | crop_residue, food_waste, manure, sludge, green_waste |
| substrate_category | Teaching-safe substrate grouping | n/a | non-empty text |
| pretreatment | Generic pretreatment label | n/a | non-empty text |
| reactor_type | Generic reactor label | n/a | non-empty text |
| temperature_c | Digestion temperature | degC | 20-60 |
| retention_time_days | Retention time | days | 10-60 |
| methane_yield_m3_ch4_per_kg_vs | Canonical methane yield | m3 CH4/kg VS | 0.1-1.2 |
| yield_uncertainty_pct | Synthetic uncertainty band | percent | 0-100 |
| quality_flag | Public quality/status flag | n/a | course_safe_synthetic, stress_test |

## feedstock_sources.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Link key | n/a | must match methane table |
| feedstock_source_id | Synthetic feedstock source key | n/a | unique within scenario |
| feedstock_type | Feedstock family | n/a | same family set as methane table |
| annual_quantity_tonnes | Annual available feedstock quantity | tonnes/year | non-negative |
| seasonal_availability_factor | Simple seasonality multiplier | ratio | 0.5-1.2 |
| moisture_pct | Moisture content | percent | 0-100 |
| volatile_solids_pct | Volatile solids content | percent | 0-100 |
| contamination_risk | Teaching-safe contamination category | n/a | low, medium, high |
| gate_fee_aud_per_tonne | Synthetic gate fee | AUD/tonne | rounded public value |

## facility_parameters.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Link key | n/a | must match methane table |
| facility_candidate_id | Synthetic facility key | n/a | unique within scenario |
| capacity_tonnes_per_year | Facility capacity | tonnes/year | positive |
| capex_aud | Rounded synthetic CAPEX | AUD | rounded to coarse precision |
| fixed_opex_aud_per_year | Rounded fixed OPEX | AUD/year | non-negative |
| variable_opex_aud_per_tonne | Synthetic variable OPEX | AUD/tonne | non-negative |
| water_use_kl_per_tonne | Water use intensity | kL/tonne | non-negative |
| electricity_use_kwh_per_tonne | Electricity intensity | kWh/tonne | non-negative |
| chp_electrical_efficiency | CHP electric efficiency | fraction | 0-1 |
| chp_heat_efficiency | CHP heat efficiency | fraction | 0-1 |
| discount_rate | Discount rate | fraction | 0-1 |
| project_life_years | Project life | years | positive integer |

## logistics.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Link key | n/a | must match methane table |
| feedstock_source_id | Feedstock source key | n/a | must match feedstock table |
| facility_candidate_id | Facility key | n/a | must match facility table |
| distance_km | Source-to-facility distance | km | non-negative |
| transport_cost_aud_per_tonne_km | Rounded transport cost intensity | AUD/tonne-km | non-negative |
| transport_emissions_kgco2e_per_tonne_km | Rounded transport emissions intensity | kgCO2e/tonne-km | non-negative |
| collection_radius_km | Collection radius | km | distance_km <= radius |

## market_assumptions.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Link key | n/a | must match methane table |
| electricity_price_aud_per_mwh | Electricity price assumption | AUD/MWh | non-negative |
| heat_price_aud_per_gj | Heat price assumption | AUD/GJ | non-negative |
| carbon_price_aud_per_tco2e | Carbon price assumption | AUD/tCO2e | non-negative |
| renewable_certificate_value_aud_per_mwh | Rounded certificate value | AUD/MWh | non-negative |
| price_volatility_flag | Price volatility category | n/a | low, medium, high |

## scenarios.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Link key | n/a | unique text |
| scenario_type | Scenario flag/category | n/a | baseline, high_feedstock, low_feedstock, high_price_volatility, low_yield_stress, transport_disruption |
| feedstock_source_id | Feedstock source key | n/a | must match feedstock table |
| facility_candidate_id | Facility key | n/a | must match facility table |
| feedstock_type | Feedstock family | n/a | non-empty text |
| annual_quantity_tonnes | Scenario-level feedstock throughput | tonnes/year | non-negative |
| capacity_tonnes_per_year | Scenario-level facility capacity | tonnes/year | positive |
| distance_km | Scenario-level logistics distance | km | non-negative |
| expected_energy_mwh_per_year | Synthetic energy output | MWh/year | positive |

## scenario_metadata.csv

| Column | Meaning | Units | Valid Range |
| --- | --- | --- | --- |
| scenario_id | Link key | n/a | must match methane table |
| scenario_type | Scenario category | n/a | same as scenarios |
| random_seed | Generation seed | n/a | integer |
| generated_at | UTC generation timestamp | ISO 8601 | non-empty text |
| course_safe_flag | Public release marker | n/a | true |
| source_mode | Public mode marker | n/a | course_safe |
| validation_status | Validation state | n/a | pending before validation; validated after successful `biogas-hub validate` |