# Release Process

## Preconditions

- Workflows in `.github/workflows/release-gate.yml` pass on the target branch.
- Public workflow runs without confidential workbooks.
- Changelog entry is updated for the release version.

## Steps

1. Update version in `pyproject.toml`.
2. Add release notes entry in `CHANGELOG.md`.
3. Run local checks:
   - `pip install -e ".[dev]"`
   - `pytest`
   - `biogas-hub generate --config configs/course_safe.yml --out /tmp/release_check --rows 24 --seed 42`
   - `biogas-hub validate --input /tmp/release_check --report /tmp/release_check/validation_summary.md`
4. Create annotated tag:
   - `git tag -a vX.Y.Z -m "Release vX.Y.Z"`
5. Push branch and tag:
   - `git push`
   - `git push --tags`

## Publish

The publish workflow in `.github/workflows/publish.yml` triggers on tags matching `v*`.
Configure PyPI trusted publishing or credentials before first publish.
