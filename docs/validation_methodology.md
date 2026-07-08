# Validation Methodology

## Scope

The Phase 1/2 MVP validator checks the public course-safe outputs and repository-level release confidentiality guardrails. It does not reproduce confidential workbook benchmark tests.

## Schema Checks

- required files exist;
- required columns exist in each generated table;
- `scenario_id` links are present across tables.

## Unit Checks

- methane yield uses canonical `m3 CH4/kg VS` units;
- transport, market, and throughput columns use the public units documented in the data dictionary;
- unit-conversion helpers still support canonical methane-yield conversions for the cleaning pipeline.

## Constraint Checks

- non-negative quantities and costs;
- percentages and fractions within sensible bounds;
- transport distance not exceeding collection radius;
- facility capacity remaining positive and not below allocated feedstock;
- positive scenario-level energy outputs;
- valid categorical values for quality, contamination risk, and price-volatility flags.

## Plausibility Checks

- methane yield remains within configured public bounds;
- scenario quantities, capacities, and distances remain coherent after scenario-flag adjustments;
- simple cross-table link checks catch broken joins or missing rows.

## Confidentiality Checks

- no public config dependency on raw workbooks;
- no `/mnt/user-data/uploads` leakage;
- no high-precision suspicious constants in public outputs;
- no tracked forbidden raw/confidential workbook artifacts.

The `biogas-hub validate` command evaluates tracked-file checks against the current git working tree, so run it from the repository root for release gating.

## Limitations

These checks confirm that the release is coherent and course-safe. They do not prove real-facility predictive validity and they do not replace internal benchmark work against confidential TEA sources.