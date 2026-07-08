# Phase 1/2 Release Checklist

- [x] TEA extraction backbone integrated
- [x] methane-yield cleaning integrated
- [x] package structure added
- [x] dependency metadata added
- [x] course-safe config added
- [x] synthetic scenario generator added
- [x] validation notebook added
- [x] tests added
- [x] hardcoded raw paths removed
- [x] confidential data excluded from the public workflow
- [x] README updated
- [x] known limitations documented
- [x] public CLI entry point consolidated to `biogas-hub`
- [x] runtime and optional dependencies separated
- [x] scenario metadata validation lifecycle implemented (`pending` -> `validated`)
- [x] CI release gate workflow added
- [x] changelog initialised

## Notes

- The public release path is `biogas-hub generate` and `biogas-hub validate`.
- Internal TEA extraction and baseline validation remain available for approved local use but are not part of the public course-safe dependency chain.
- The public workflow runs without `TEA_Spreadsheet.xlsm`.
- Legacy modules `biogas_hub.synthetic.pipeline` and `biogas_hub.synthetic.scenario_pipeline` are deprecated internal compatibility paths and are not public release entry points.