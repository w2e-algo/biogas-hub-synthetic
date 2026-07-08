# Confidentiality And Release Policy

## Internal Versus Course-Safe Mode

The repository contains both internal-support code and a public/course-safe release path.

- Internal mode may use `TEA_Spreadsheet.xlsm`, local methane-yield source workbooks, and ignored confidential extracts for calibration, schema design, benchmarking, and baseline TEA reproduction.
- Course-safe mode is the public release path. It generates synthetic datasets from documented generic ranges and does not require `TEA_Spreadsheet.xlsm`.

## Confidential Inputs

`data/raw/TEA_Spreadsheet.xlsm` is confidential and must not be committed. It contains site-specific assumptions, workbook-derived benchmark values, and sensitivity outputs.

`data/raw/dataset.xlsx` is a local source workbook for methane-yield cleaning and benchmarking. It is not part of the public release contract.

## Public Release Rules

The public Phase 1/2 release may include:

- source code for course-safe generation, validation, and reporting;
- documentation describing the schema, confidentiality boundary, and limitations;
- small synthetic CSV outputs generated from `configs/course_safe.yml`;
- a public validation notebook that consumes only generated course-safe CSVs.

The public release must not include:

- raw TEA extracts;
- exact TEA workbook values;
- site-specific confidential assumptions;
- workbook-derived high-precision constants;
- notebooks that reproduce or expose confidential workbook outputs.

## Safety Checks

The release code enforces or checks the following:

- raw workbook paths are not required by `configs/course_safe.yml`;
- public outputs are rounded to coarse precision;
- high-precision numeric literals in public CSV/JSON outputs are flagged;
- workbook-derived root-level or `data/core` CSVs are forbidden if tracked;
- confidential raw data paths are forbidden if tracked;
- the allowed public notebook is limited to `notebooks/01_validate_course_safe_synthetic_dataset.ipynb`.

## Privacy Statement

This release uses synthetic generation and coarse rounding as confidentiality safeguards. It does not claim formal differential privacy or any equivalent formal privacy guarantee.

## Release Gate

Before merge, run:

```bash
pytest
biogas-hub generate --config configs/course_safe.yml --out data/synthetic
biogas-hub validate --input data/synthetic --report reports/validation_summary.md
```

The public workflow must succeed without `TEA_Spreadsheet.xlsm`.
