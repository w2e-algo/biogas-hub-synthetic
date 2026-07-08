from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biogas_hub.data.schema import TABLE_UNITS
from biogas_hub.data.units import CANONICAL_YIELD_UNIT, convert_yield_unit, convert_yield_unit_or_raise


def test_methane_yield_canonical_unit_conversions() -> None:
    cases = {
        "mL/g VS": 1.0,
        "L/kg VS": 1.0,
        "m3/t VS": 1.0,
        "Nm3/kg VS": 1000.0,
    }

    for unit, expected in cases.items():
        result = convert_yield_unit(unit)
        assert result.canonical_unit == CANONICAL_YIELD_UNIT
        assert result.basis == "VS"
        assert result.factor_to_ml_per_g_vs == expected


def test_invalid_units_raise_useful_errors() -> None:
    with pytest.raises(ValueError, match="Unsupported methane-yield unit"):
        convert_yield_unit_or_raise("mL/g COD")


def test_scenario_units_are_canonical_public_units() -> None:
    assert TABLE_UNITS["annual_quantity_tonnes"] == "tonnes/year"
    assert TABLE_UNITS["methane_yield_m3_ch4_per_kg_vs"] == "m3 CH4/kg VS"
    assert TABLE_UNITS["distance_km"] == "km"
    assert TABLE_UNITS["electricity_price_aud_per_mwh"] == "AUD/MWh"
