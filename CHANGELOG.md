# Changelog

All notable changes to this project are documented in this file.

## [0.1.0] - 2026-07-08

### Added
- Public `biogas-hub` CLI flow for generating and validating course-safe synthetic datasets.
- Multi-table course-safe synthetic dataset outputs and validation reporting.
- Confidentiality guards for tracked files and high-precision literal checks.
- Public validation notebook for generated course-safe CSV outputs.

### Changed
- Reduced public script surface to a single supported CLI entry point.
- Marked legacy synthetic pipeline modules as deprecated internal compatibility paths.
- Added validation lifecycle update from `pending` to `validated` in `scenario_metadata.csv` after successful validation.
- Split runtime and optional dependencies in project metadata.

### Infrastructure
- Added GitHub Actions release gate workflow for test, generate, and validate checks.
- Added tag-based publish workflow template.
