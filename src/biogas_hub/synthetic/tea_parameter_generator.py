"""Release-facing TEA-safe parameter generator wrappers."""

from __future__ import annotations

from biogas_hub.synthetic.scenario import FEEDSTOCK_RANGES, SEASONALITY_PROFILES, SCENARIO_SETS, TEASafeParameterGenerator, classify_feedstock

__all__ = [
    "FEEDSTOCK_RANGES",
    "SCENARIO_SETS",
    "SEASONALITY_PROFILES",
    "TEASafeParameterGenerator",
    "classify_feedstock",
]