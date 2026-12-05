"""Zero-dependency Freight Lane Margin, Deadhead & Accessorial Engine.

Authored by Strong Tower Consulting, LLC (Forest City, Iowa — Est. 2008).
https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator
"""

from .engine import (
    EIA_NOV30_2026_BENCHMARKS,
    EIA_NOV30_US_AVG,
    LANE_PRESETS,
    LaneInputs,
    LaneResult,
    WaterfallStep,
    calculate_fuel_surcharge,
    format_lane_sheet,
    simulate_freight_lane_margin,
    solve_max_deadhead_miles,
    solve_required_linehaul,
)

__all__ = [
    "EIA_NOV30_2026_BENCHMARKS",
    "EIA_NOV30_US_AVG",
    "LANE_PRESETS",
    "LaneInputs",
    "LaneResult",
    "WaterfallStep",
    "calculate_fuel_surcharge",
    "simulate_freight_lane_margin",
    "solve_required_linehaul",
    "solve_max_deadhead_miles",
    "format_lane_sheet",
]

__version__ = "1.0.0"
