# Synthetic Data Schema

## Overview

The Phase 1/2 MVP public release is a linked relational-style synthetic dataset. Every public table uses `scenario_id` as the primary join key. Feedstock and facility tables also expose `feedstock_source_id` and `facility_candidate_id` so Phase 3 and Phase 4 consumers can join logistics and scenario-level aggregates without accessing confidential TEA extracts.

## Table Relationships

```mermaid
graph TD
    M[methane_yield] --> S[scenarios]
    M --> MD[scenario_metadata]
    S --> F[feedstock_sources]
    S --> P[facility_parameters]
    F --> L[logistics]
    P --> L
    S --> MK[market_assumptions]
```

## scenario_id

`scenario_id` is the canonical public identifier for a single synthetic scenario. It links methane-yield assumptions, feedstock availability, facility parameters, logistics assumptions, market assumptions, scenario summaries, and release metadata.

## Phase 3 Consumption

Phase 3 ML and uncertainty exercises can consume:

- `methane_yield.csv` for yield-feature relationships;
- `feedstock_sources.csv` for feedstock availability and composition features;
- `facility_parameters.csv` for coarse techno-economic features;
- `market_assumptions.csv` for market sensitivity categories.

## Phase 4 Consumption

Phase 4 optimisation smoke tests can consume:

- `scenarios.csv` as the scenario-level integration table;
- `logistics.csv` for transport and radius constraints;
- `facility_parameters.csv` for coarse facility capacity and cost parameters.

## Schema Intent

This schema is intentionally course-safe and transparent. It is designed for teaching, exploratory ML, and integration exercises. It is not intended to mirror confidential workbook structure cell-for-cell, and it does not embed exact TEA workbook constants.