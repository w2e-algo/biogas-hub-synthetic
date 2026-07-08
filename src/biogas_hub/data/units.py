"""Public unit helpers for methane-yield data."""

from __future__ import annotations

from biogas_hub.data.methane_yield import CANONICAL_YIELD_UNIT, UnitConversionResult, convert_yield_unit


def convert_yield_unit_or_raise(unit: object) -> UnitConversionResult:
	result = convert_yield_unit(unit)
	if result.factor_to_ml_per_g_vs is None or result.basis != "VS":
		raise ValueError(f"Unsupported methane-yield unit for public canonical conversion: {unit!r}")
	return result


__all__ = ["CANONICAL_YIELD_UNIT", "UnitConversionResult", "convert_yield_unit", "convert_yield_unit_or_raise"]