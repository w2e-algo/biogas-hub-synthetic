"""Clean methane-yield observations into a canonical modelling table.

The raw literature spreadsheet mixes units, free-text numerics, and categorical
spellings.  This module keeps the conversion logic small, explicit, and usable
from tests without requiring pandas.
"""

from __future__ import annotations

import csv
import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

CANONICAL_YIELD_UNIT = "mL CH4 / g VS"

RAW_COLUMN_MAP = {
    "First Author": "author",
    "Year": "year",
    "Organic substrate (OS)": "substrate",
    "Place (OS)": "place",
    "Inoculum": "inoculum",
    "Reactors type": "reactor_type",
    "Temperature (°C)": "temp_c",
    "Temperature (C)": "temp_c",
    "Stirring (rpm)": "stirring_rpm",
    "Time (days)": "time_days",
    "Pre-treatment description": "pretreat_desc",
    "Pre-treatment general standings": "pretreat_class",
    "Treatments (specific descriptions)": "pretreat_specific",
    "CH4 yield (average)": "ch4_avg_raw",
    "CH4 yield (+/- stand.dev.)": "ch4_sd_raw",
    "CH4 yield (± stand.dev.)": "ch4_sd_raw",
    "Unit": "unit_raw",
}

CANONICAL_COLUMNS = [
    "author",
    "year",
    "substrate",
    "place",
    "inoculum",
    "reactor_type",
    "temp_c",
    "stirring_rpm",
    "time_days",
    "pretreat_desc",
    "pretreat_class",
    "pretreat_specific",
    "unit_raw",
    "yield_basis",
    "unit_factor_to_ml_per_g_vs",
    "ch4_mL_per_gVS",
    "ch4_sd",
    "data_quality",
]

DOMAIN_BOUNDS = {
    "ch4_mL_per_gVS": (5.0, 1200.0),
    "temp_c": (15.0, 95.0),
    "stirring_rpm": (0.0, 600.0),
    "time_days": (1.0, 400.0),
    "year": (1975.0, 2026.0),
}

_ALIASES = {key.strip().lower(): value for key, value in RAW_COLUMN_MAP.items()}
_ALIASES.update({column.lower(): column for column in CANONICAL_COLUMNS})
_ALIASES.update(
    {
        "ch4_mL_per_gVS".lower(): "ch4_mL_per_gVS",
        "ch4_ml_per_gvs": "ch4_mL_per_gVS",
        "yield_basis": "yield_basis",
    }
)


@dataclass(frozen=True)
class UnitConversionResult:
    """Unit conversion metadata for a methane-yield observation."""

    factor_to_ml_per_g_vs: float | None
    basis: str
    canonical_unit: str = CANONICAL_YIELD_UNIT


def parse_numeric_midpoint(value: object) -> float | None:
    """Return a float from numbers or text ranges such as ``"32-34"``.

    Date-like values are rejected because the source spreadsheet contains Excel
    auto-formatting artefacts in numeric columns.
    """

    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (dt.date, dt.datetime)):
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if not text:
        return None
    if re.match(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$", text):
        return None

    numbers = re.findall(r"\d+(?:\.\d+)?", text)
    if not numbers:
        return None
    values = [float(number) for number in numbers[:2]]
    return sum(values) / len(values)


def convert_yield_unit(unit: object) -> UnitConversionResult:
    """Return a multiplier that converts a yield unit to mL CH4 / g VS.

    The multiplier handles volume and mass scaling.  The denominator chemistry
    is returned separately so callers can reject COD/OM/other bases when a
    scientifically valid VS conversion is not available.
    """

    if unit is None:
        return UnitConversionResult(None, "unknown")

    text = str(unit).strip().lower()
    if not text:
        return UnitConversionResult(None, "unknown")

    compact = (
        text.replace(" ", "")
        .replace("\u00b3", "3")
        .replace("^3", "3")
        .replace("normal", "n")
    )

    if compact.startswith(("ml", "nml")) or "ml/" in compact:
        volume_to_ml = 1.0
    elif "m3" in compact and "dm3" not in compact:
        volume_to_ml = 1_000_000.0
    elif "dm3" in compact or compact.startswith(("l", "nl", "ln")) or "l/" in compact:
        volume_to_ml = 1_000.0
    else:
        volume_to_ml = 1.0

    if "/t" in compact and "kg" not in compact:
        mass_to_g = 1_000_000.0
    elif "kg" in compact:
        mass_to_g = 1_000.0
    else:
        mass_to_g = 1.0

    if "cod" in compact:
        basis = "COD"
    elif "vs" in compact:
        basis = "VS"
    elif "odm" in compact or "om" in compact or ("dm" in compact and "dm3" not in compact):
        basis = "OM"
    else:
        basis = "other"

    return UnitConversionResult(volume_to_ml / mass_to_g, basis)


def clean_methane_yield_rows(rows: Iterable[Mapping[str, object]]) -> list[dict[str, object]]:
    """Canonicalise raw methane-yield rows."""

    return [_clean_row(row) for row in rows]


def apply_domain_filter(
    rows: Iterable[Mapping[str, object]],
    accepted_bases: Sequence[str] = ("VS",),
) -> list[dict[str, object]]:
    """Filter rows to canonical-basis observations within plausible bounds."""

    accepted = {basis.upper() for basis in accepted_bases}
    filtered: list[dict[str, object]] = []
    for row in rows:
        basis = str(row.get("yield_basis") or "").upper()
        if basis not in accepted:
            continue
        if row.get("ch4_mL_per_gVS") is None:
            continue
        if _row_within_bounds(row):
            filtered.append(dict(row))
    return filtered


def load_rows(path: str | Path, sheet_name: str | None = "dataset") -> list[dict[str, object]]:
    """Load raw rows from CSV, TSV, or XLSX.

    XLSX support uses ``openpyxl`` lazily so tests and CSV workflows do not need
    optional Excel dependencies installed.
    """

    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".csv":
        with source.open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))
    if suffix in {".tsv", ".txt"}:
        with source.open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle, delimiter="\t"))
    if suffix in {".xlsx", ".xlsm"}:
        try:
            import openpyxl  # type: ignore
        except ModuleNotFoundError as exc:
            raise RuntimeError("Install openpyxl to read Excel methane-yield datasets.") from exc

        workbook = openpyxl.load_workbook(source, read_only=True, data_only=True)
        sheet = workbook[sheet_name] if sheet_name and sheet_name in workbook.sheetnames else workbook.active
        iterator = sheet.iter_rows(values_only=True)
        headers = [str(value).strip() if value is not None else "" for value in next(iterator)]
        return [dict(zip(headers, values)) for values in iterator]

    raise ValueError(f"Unsupported methane-yield input format: {source}")


def write_rows(path: str | Path, rows: Sequence[Mapping[str, object]], fieldnames: Sequence[str] | None = None) -> None:
    """Write rows as CSV with stable field ordering."""

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    names = list(fieldnames or _fieldnames_from_rows(rows))
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=names)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: _csv_value(row.get(name)) for name in names})


def _clean_row(raw: Mapping[str, object]) -> dict[str, object]:
    row = _normalise_keys(raw)

    conversion = convert_yield_unit(row.get("unit_raw"))
    raw_target = parse_numeric_midpoint(row.get("ch4_avg_raw"))
    if raw_target is None:
        raw_target = parse_numeric_midpoint(row.get("ch4_mL_per_gVS"))

    target = None
    if raw_target is not None and conversion.factor_to_ml_per_g_vs is not None:
        target = raw_target * conversion.factor_to_ml_per_g_vs
    elif raw_target is not None and row.get("ch4_mL_per_gVS") is not None:
        target = raw_target

    basis = str(row.get("yield_basis") or conversion.basis or "unknown").upper()
    if row.get("ch4_mL_per_gVS") is not None and basis in {"", "UNKNOWN"}:
        basis = "VS"

    cleaned = {
        "author": _clean_text(row.get("author")),
        "year": parse_numeric_midpoint(row.get("year")),
        "substrate": _canonical_text(row.get("substrate"), lower=True),
        "place": _canonical_text(row.get("place"), title=True),
        "inoculum": _clean_text(row.get("inoculum")),
        "reactor_type": _canonical_reactor(row.get("reactor_type")),
        "temp_c": parse_numeric_midpoint(row.get("temp_c")),
        "stirring_rpm": parse_numeric_midpoint(row.get("stirring_rpm")),
        "time_days": parse_numeric_midpoint(row.get("time_days")),
        "pretreat_desc": _clean_text(row.get("pretreat_desc")),
        "pretreat_class": _canonical_pretreatment(row.get("pretreat_class")),
        "pretreat_specific": _clean_text(row.get("pretreat_specific")),
        "unit_raw": _clean_text(row.get("unit_raw")),
        "yield_basis": basis,
        "unit_factor_to_ml_per_g_vs": conversion.factor_to_ml_per_g_vs,
        "ch4_mL_per_gVS": target,
        "ch4_sd": parse_numeric_midpoint(row.get("ch4_sd_raw") or row.get("ch4_sd")),
        "data_quality": _quality_flag(basis, target),
    }
    return {name: cleaned.get(name) for name in CANONICAL_COLUMNS}


def _normalise_keys(raw: Mapping[str, object]) -> dict[str, object]:
    normalised: dict[str, object] = {}
    for key, value in raw.items():
        alias = _ALIASES.get(str(key).strip().lower(), str(key).strip())
        normalised[alias] = value
    return normalised


def _row_within_bounds(row: Mapping[str, object]) -> bool:
    for column, (low, high) in DOMAIN_BOUNDS.items():
        value = row.get(column)
        if value is None or value == "":
            continue
        numeric = parse_numeric_midpoint(value)
        if numeric is None:
            return False
        if numeric < low or numeric > high:
            return False
    return True


def _canonical_reactor(value: object) -> str:
    text = _canonical_text(value, lower=True)
    if not text:
        return ""
    mapping = {
        "batch": "Batch",
        "bath": "Batch",
        "bmp": "Batch",
        "cstr": "CSTR",
        "str": "CSTR",
        "semi": "Semi-continuous",
        "continuous": "Continuous",
    }
    compact = text.replace("-", "").replace(" ", "")
    for token, label in mapping.items():
        if token in compact:
            return label
    return "Other"


def _canonical_pretreatment(value: object) -> str:
    text = _clean_text(value)
    if not text:
        return ""
    fix = {
        "chemica": "Chemical",
        "chemical": "Chemical",
        "physical": "Physical",
        "biological": "Biological",
    }
    parts = re.split(r"\s*\+\s*|\s*/\s*|\s*;\s*", text)
    canonical = sorted({fix.get(part.strip().lower(), part.strip().title()) for part in parts if part.strip()})
    return "|".join(canonical)


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _canonical_text(value: object, *, lower: bool = False, title: bool = False) -> str:
    text = _clean_text(value)
    if lower:
        return text.lower()
    if title:
        return text.title()
    return text


def _quality_flag(basis: str, target: float | None) -> str:
    if target is None:
        return "missing_target"
    if basis == "VS":
        return "canonical_vs"
    if basis in {"COD", "OM", "OTHER", "UNKNOWN"}:
        return f"non_vs_basis_{basis.lower()}"
    return "review"


def _fieldnames_from_rows(rows: Sequence[Mapping[str, object]]) -> list[str]:
    if not rows:
        return list(CANONICAL_COLUMNS)
    names: list[str] = []
    for row in rows:
        for key in row:
            if key not in names:
                names.append(str(key))
    return names


def _csv_value(value: object) -> object:
    return "" if value is None else value
