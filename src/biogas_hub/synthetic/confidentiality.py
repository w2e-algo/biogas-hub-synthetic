"""Release confidentiality checks for public synthetic artifacts."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Iterable, Sequence

HIGH_PRECISION_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?\d+\.\d{5,}(?:[eE][-+]?\d+)?")

FORBIDDEN_TRACKED_SUFFIXES = {".xlsm", ".xlsx"}
FORBIDDEN_TRACKED_EXACT = {
    "reports/validation_report.csv",
}
ALLOWED_PUBLIC_NOTEBOOKS = {
    "notebooks/01_validate_course_safe_synthetic_dataset.ipynb",
}
ALLOWED_TRACKED_RAW_FILES = {
    "data/raw/.gitkeep",
    "data/raw/README.md",
}
FORBIDDEN_PUBLIC_TEXT = {
    "WA4 red meat processor",
    "WA4 onsite AD hub",
    "Aggregate OPEX equal to 6% of CAPEX",
    "Workbook applies OPEX as 6% of CAPEX",
    "Sensitivity workbook sweeps price change from -100% to +100%",
    '"BEEF BLOOD"',
    '"SHEEP BLOOD"',
    '"DAF SLUDGE AFTER PRESS"',
    '"INEDIBLE OFFAL"',
    '"co2_price": ("product_price", "CO2 price", 1120',
    '"biofertiliser_price": ("product_price", "Biofertiliser price", 600',
}


def run_confidentiality_checks(root: str | Path = ".") -> list[str]:
    base = Path(root)
    issues = tracked_release_issues(base)
    issues.extend(source_literal_issues(base))
    issues.extend(high_precision_public_issues([base / "data" / "synthetic"]))
    return issues


def tracked_release_issues(root: Path) -> list[str]:
    issues: list[str] = []
    for path in tracked_files(root):
        normalized = path.as_posix()
        if normalized in FORBIDDEN_TRACKED_EXACT:
            issues.append(f"forbidden tracked file: {normalized}")
        if path.suffix.lower() in FORBIDDEN_TRACKED_SUFFIXES:
            issues.append(f"raw workbook should not be tracked: {normalized}")
        if normalized.startswith("data/raw/") and normalized not in ALLOWED_TRACKED_RAW_FILES:
            issues.append(f"private data path should not be tracked: {normalized}")
        if normalized.startswith("data/confidential/"):
            issues.append(f"private data path should not be tracked: {normalized}")
        if normalized.startswith("data/core/") and path.suffix == ".csv":
            issues.append(f"workbook-derived core CSV should not be tracked: {normalized}")
        if normalized.startswith("data/") and path.parent.as_posix() == "data" and path.suffix == ".csv":
            issues.append(f"workbook-derived root data CSV should not be tracked: {normalized}")
        if normalized.startswith("notebooks/") and path.suffix == ".ipynb" and normalized not in ALLOWED_PUBLIC_NOTEBOOKS:
            issues.append(f"workbook-derived notebook should not be tracked in public release: {normalized}")
    return issues


def source_literal_issues(root: Path) -> list[str]:
    issues: list[str] = []
    for path in tracked_files(root):
        if path.as_posix() == "src/biogas_hub/synthetic/confidentiality.py":
            continue
        if path.suffix.lower() not in {".py", ".md", ".html", ".toml", ".yml", ".yaml", ".json"}:
            continue
        text = (root / path).read_text(encoding="utf-8", errors="ignore")
        for forbidden in FORBIDDEN_PUBLIC_TEXT:
            if forbidden in text:
                issues.append(f"forbidden public release literal in {path}: {forbidden}")
    return issues


def tracked_files(root: Path) -> list[Path]:
    git_dir = root / ".git"
    if not git_dir.exists():
        return []
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=root,
        check=True,
        text=True,
        capture_output=True,
    )
    return [
        path
        for path in (Path(line.strip()) for line in result.stdout.splitlines() if line.strip())
        if (root / path).exists()
    ]


def high_precision_public_issues(paths: Sequence[str | Path], max_decimal_places: int = 4) -> list[str]:
    issues: list[str] = []
    for file_path in iter_files(paths):
        if file_path.suffix.lower() not in {".csv", ".json"}:
            continue
        text = file_path.read_text(encoding="utf-8")
        for match in HIGH_PRECISION_RE.finditer(text):
            decimals = match.group(0).split(".", 1)[1].split("e", 1)[0].split("E", 1)[0]
            if len(decimals) > max_decimal_places:
                issues.append(f"{file_path}: high-precision public numeric literal {match.group(0)}")
                break
    return issues


def exact_confidential_value_matches(
    public_paths: Sequence[str | Path],
    confidential_paths: Sequence[str | Path],
) -> set[str]:
    public_values = numeric_literals(public_paths, min_decimal_places=5)
    confidential_values = numeric_literals(confidential_paths, min_decimal_places=5)
    return public_values & confidential_values


def numeric_literals(paths: Sequence[str | Path], min_decimal_places: int = 0) -> set[str]:
    values: set[str] = set()
    for file_path in iter_files(paths):
        if file_path.suffix.lower() not in {".csv", ".json", ".txt"}:
            continue
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        for match in HIGH_PRECISION_RE.finditer(text):
            literal = match.group(0)
            decimals = literal.split(".", 1)[1].split("e", 1)[0].split("E", 1)[0]
            if len(decimals) >= min_decimal_places:
                values.add(literal)
    return values


def iter_files(paths: Iterable[str | Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        candidate = Path(path)
        if not candidate.exists():
            continue
        if candidate.is_file():
            files.append(candidate)
            continue
        files.extend(child for child in candidate.rglob("*") if child.is_file())
    return files
