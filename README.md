# Phase 1/2: Biogas Hub Synthetic Data

This repository is a Phase 1/2 MVP release for the Regional Biogas Hub synthetic-data workflow. It packages a reusable, course-safe synthetic data generator, validation utilities, tests, and a validation notebook into a public Python package that runs without `TEA_Spreadsheet.xlsm`.

## Repository Map

- `configs/` - public and internal YAML configuration files.
- `data/` - data locations.
- `docs/` - schema, validation, confidentiality, and release documentation.
- `notebooks/` - public validation notebook(s) for synthetic CSVs.
- `reports/` - generated validation summaries and metrics.
- `scripts/` - internal workbook extraction and core-data build scripts (intentionally omitted from the public release.)
- `src/` - public `biogas_hub` package and synthetic-data pipeline code.
- `tea_model/` - internal TEA model and baseline validation helpers (intentionally omitted from the public release.)
- `tests/` - release and unit tests for public and support workflows.

## Synthetic Data Relationships

The public release is a linked relational-style synthetic dataset. Every public table uses `scenario_id` as the primary join key. The feedstock and facility tables also expose `feedstock_source_id` and `facility_candidate_id` so the logistics and scenario tables can join without needing confidential TEA extracts.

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

`scenario_id` is the canonical public identifier for a single synthetic scenario. It links methane-yield assumptions, feedstock availability, facility parameters, logistics assumptions, market assumptions, scenario summaries, and release metadata.

## What This Release Includes

- **Public CLI:** `biogas-hub generate` and `biogas-hub validate`.
- **Synthetic generation:** creates the linked public CSV tables in `data/synthetic/`.
- **Validation:** checks schema completeness, missing values, bounds, links, plausibility, and confidentiality rules.
- **Notebook workflow:** the validation notebook loads only generated CSVs.
- **Documentation:** see below

## Documentation

- Documentations index: `docs/INDEX.md`
- Release process: `docs/RELEASE.md`
- Changelog: `CHANGELOG.md`

Documentation quick links:

- `docs/confidentiality_and_release_policy.md`
- `docs/data_dictionary.md`
- `docs/synthetic_data_schema.md`
- `docs/validation_methodology.md`

## What This Release Does Not Include

- raw TEA extracts or exact TEA workbook values;
- site-specific confidential assumptions;
- a commercial plant-performance predictor;
- a public workflow that depends on `TEA_Spreadsheet.xlsm` or `dataset.xlsx`.

## Confidentiality Statement

`TEA_Spreadsheet.xlsm` is an internal calibration and benchmarking reference only. The public/course-safe workflow does not require it. Public outputs are synthetic, rounded, and generated from documented generic ranges rather than exact workbook constants. This release improves confidentiality safeguards, but it does not claim formal differential privacy.

## Synthetic Methods and Justification

- `ConditionalJitterGenerator` in `src/biogas_hub/synthetic/generator.py` bootstraps methane-yield rows within substrate groups and applies Gaussian noise to numeric columns.
- The public course-safe scenario generator in `src/biogas_hub/synthetic/scenario.py` uses rule-based bounded stochastic sampling from documented ranges.
- The dataset exhibits high‑cardinality categorical features (thousands of distinct levels) and a heavy‑tailed target distribution with extreme values occurring at low frequency. These characteristics violate the assumptions of common off‑the‑shelf synthetic data generators like GaussianCopula (SDV) and CTGAN/TVAE. Empirically, these generators produce synthetic samples with collapsed categorical diversity, missing rare categories, and significantly truncated target tails, making them unsuitable for downstream evaluation tasks. This motivates the introduction of a custom generator tailored to high‑cardinality, heavy‑tail tabular data.


## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional extras:

```bash
pip install -e .[dev]
pip install -e .[notebook]
```

## Generate The Synthetic Dataset

```bash
biogas-hub generate --config configs/course_safe.yml --out data/synthetic
```

You can override the configured row count and seed at runtime:

```bash
biogas-hub generate --config configs/course_safe.yml --out data/synthetic --rows 24 --seed 42
```

Expected outputs:

- `data/synthetic/methane_yield.csv`
- `data/synthetic/feedstock_sources.csv`
- `data/synthetic/facility_parameters.csv`
- `data/synthetic/logistics.csv`
- `data/synthetic/market_assumptions.csv`
- `data/synthetic/scenarios.csv`
- `data/synthetic/scenario_metadata.csv`
- `data/synthetic/validation_summary.json`

## Validate The Dataset

```bash
biogas-hub validate --input data/synthetic --report reports/validation_summary.md
```

This writes a Markdown summary and a JSON summary, checks schema completeness, missingness, bounds, cross-table links, simple mass/energy plausibility, and course-safe confidentiality rules.

Confidentiality validation includes output precision checks and repository-level release checks for tracked forbidden workbook artifacts and forbidden literals. Run the command from the repository root so tracked-file checks use the correct git context.

On successful validation, `scenario_metadata.csv` is updated so `validation_status` transitions from `pending` to `validated`.

## Run The Notebook

```bash
jupyter notebook notebooks/01_validate_course_safe_synthetic_dataset.ipynb
```

The notebook loads only generated course-safe CSVs. It does not require raw TEA data or `dataset.xlsx`.

## Run Tests

```bash
pytest
```

Internal TEA parity tests may skip when confidential assets are unavailable. Public release tests cover unit conversion, methane cleaning, schema, constraints, CLI paths, and confidentiality guards.


## Limitations

This MVP provides a course-safe synthetic data foundation. It is suitable for teaching, exploratory ML, uncertainty analysis, validation exercises, and optimisation smoke tests. It is not suitable for procurement, design sign-off, commercial due diligence, or prediction of plant performance for a real facility.

## Next Step: Phase 3/4 Use

Phase 3 work can consume the linked scenario, methane, facility, logistics, and market tables for exploratory ML and uncertainty exercises. Phase 4 work can consume the same tables for optimisation smoke tests and integration scaffolding, with internal calibration work remaining separate.


