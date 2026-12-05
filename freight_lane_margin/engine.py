#!/usr/bin/env python3
"""Freight Lane Margin, Deadhead & Accessorial Waterfall Engine (Python Decimal).

Zero-dependency financial model for Asset Motor Carriers and Freight Brokers / 3PLs:
  - Loaded vs. Total Mile revenue and Deadhead RPM drag
  - U.S. EIA Form EIA-888 diesel fuel surcharge indexing ($5.474/gal Nov 30, 2026 default)
  - Itemized accessorials (Detention, Layover, TONU, Lumper, Stop-Off) + sensitivity analysis
  - Driver CPM or Percentage-of-Gross splits, Fixed + Variable Truck CPM, Carrier Buy Rate
  - QuickPay / Factoring fee drag on gross invoice revenue
  - Carrier Operating Ratio (OR), Brokerage Cost Ratio, Break-Even Linehaul & Max Deadhead solvers

Authored by Scott Elliott, Founder & Principal Systems Architect
Strong Tower Consulting, LLC (Forest City, Iowa — Operating since 2008)
Interactive Web Simulator: https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator
Consulting Practice:       https://strongtoweronline.com/

License: MIT
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, ROUND_DOWN, ROUND_HALF_UP
from typing import Any, Dict, List, Mapping, Optional, Tuple, Union

NumberLike = Union[int, float, str, Decimal]

CENT = Decimal("0.01")
FOUR_DP = Decimal("0.0001")
ZERO = Decimal("0")
HUNDRED = Decimal("100")

# Verified U.S. EIA Form EIA-888 Weekly Retail On-Highway Diesel Benchmarks (Nov 30, 2026)
EIA_NOV30_2026_BENCHMARKS: Dict[str, Any] = {
    "as_of": "2026-11-30",
    "source": "U.S. Energy Information Administration (Form EIA-888)",
    "us_average": Decimal("5.474"),
    "midwest_padd2": Decimal("5.388"),
    "gulf_coast_padd3": Decimal("5.104"),
    "california": Decimal("7.184"),
}

EIA_NOV30_US_AVG: Decimal = EIA_NOV30_2026_BENCHMARKS["us_average"]


def d(value: NumberLike) -> Decimal:
    """Convert any numeric input into an exact Decimal cleanly."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid numeric input.")
    return Decimal(str(value))


def round2(value: Decimal) -> Decimal:
    """Round a Decimal half-up to 2 decimal places (currency cents)."""
    q = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return ZERO.quantize(CENT) if q == 0 else q


def round4(value: Decimal) -> Decimal:
    """Round a Decimal half-up to 4 decimal places."""
    q = value.quantize(FOUR_DP, rounding=ROUND_HALF_UP)
    return ZERO.quantize(FOUR_DP) if q == 0 else q


def clamp_dec(value: Any, min_val: Decimal, max_val: Decimal, fallback: Decimal) -> Decimal:
    """Clamp numeric input into [min_val, max_val] with safe fallback."""
    if value is None or value == "" or isinstance(value, bool):
        return fallback
    try:
        dec = d(value)
    except (InvalidOperation, ValueError):
        return fallback
    if not dec.is_finite():
        return fallback
    if dec < min_val:
        return min_val
    if dec > max_val:
        return max_val
    return dec


@dataclass(frozen=True)
class LaneInputs:
    mode: str = "carrier"  # "carrier" | "broker"
    loaded_miles: Decimal = Decimal("620")
    deadhead_miles: Decimal = Decimal("85")
    linehaul_rate: Decimal = Decimal("1680")
    fsc_mode: str = "eia_auto"  # "eia_auto" | "manual"
    eia_diesel_price: Decimal = EIA_NOV30_US_AVG
    fsc_peg_price: Decimal = Decimal("1.25")
    fsc_mpg: Decimal = Decimal("6.0")
    manual_fsc_usd: Decimal = Decimal("0")
    detention_hours: Decimal = Decimal("0")
    detention_rate: Decimal = Decimal("75")
    layover_usd: Decimal = Decimal("0")
    tonu_usd: Decimal = Decimal("0")
    lumper_usd: Decimal = Decimal("0")
    stop_off_usd: Decimal = Decimal("0")
    driver_pay_type: str = "cpm"  # "cpm" | "pct"
    driver_pay_value: Decimal = Decimal("0.68")
    truck_cpm: Decimal = Decimal("1.92")
    carrier_buy_rate: Decimal = Decimal("0")
    factoring_fee_pct: Decimal = Decimal("0")


@dataclass(frozen=True)
class WaterfallStep:
    id: str
    label: str
    kind: str
    delta: Decimal
    start: Decimal
    end: Decimal
    note: str


@dataclass(frozen=True)
class LaneResult:
    inputs: LaneInputs
    total_miles: Decimal
    deadhead_pct: Decimal
    fsc_per_loaded_mile: Decimal
    fsc_revenue: Decimal
    detention_revenue: Decimal
    accessorial_revenue: Decimal
    gross_revenue: Decimal
    driver_pay_cost: Decimal
    loaded_truck_cost: Decimal
    deadhead_truck_cost: Decimal
    carrier_buy_cost: Decimal
    financing_cost: Decimal
    total_operating_cost: Decimal
    net_operating_margin_usd: Decimal
    net_margin_pct: Decimal
    operating_ratio_pct: Decimal
    rev_per_loaded_mile: Decimal
    rev_per_total_mile: Decimal
    linehaul_per_loaded_mile: Decimal
    deadhead_rpm_drag: Decimal
    breakeven_per_loaded_mile: Decimal
    cost_per_total_mile: Decimal
    net_per_loaded_mile: Decimal
    net_per_total_mile: Decimal
    net_margin_no_acc_usd: Decimal
    or_no_acc_pct: Decimal
    accessorial_net_contribution_usd: Decimal
    health_band: str
    health_class: str
    waterfall_steps: Tuple[WaterfallStep, ...]

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-ready dict with floats for numeric fields."""
        raw = asdict(self)

        def _conv(obj: Any) -> Any:
            if isinstance(obj, Decimal):
                return float(obj)
            if isinstance(obj, dict):
                return {k: _conv(v) for k, v in obj.items()}
            if isinstance(obj, (list, tuple)):
                return [_conv(x) for x in obj]
            return obj

        return _conv(raw)


# Four representative lane presets mirroring strongtoweronline.com simulator
LANE_PRESETS: Dict[str, Dict[str, Any]] = {
    "midwest_van": {
        "label": "Midwest Dry Van (620 mi)",
        "mode": "carrier",
        "loaded_miles": Decimal("620"),
        "deadhead_miles": Decimal("85"),
        "linehaul_rate": Decimal("1680"),
        "fsc_mode": "eia_auto",
        "eia_diesel_price": EIA_NOV30_US_AVG,
        "fsc_peg_price": Decimal("1.25"),
        "fsc_mpg": Decimal("6.0"),
        "manual_fsc_usd": Decimal("436.48"),
        "detention_hours": Decimal("1.5"),
        "detention_rate": Decimal("75"),
        "layover_usd": Decimal("0"),
        "tonu_usd": Decimal("0"),
        "lumper_usd": Decimal("0"),
        "stop_off_usd": Decimal("0"),
        "driver_pay_type": "cpm",
        "driver_pay_value": Decimal("0.68"),
        "truck_cpm": Decimal("1.92"),
        "carrier_buy_rate": Decimal("1850"),
        "factoring_fee_pct": Decimal("2.0"),
    },
    "ca_tx_reefer": {
        "label": "CA-to-TX Reefer (1,450 mi)",
        "mode": "carrier",
        "loaded_miles": Decimal("1450"),
        "deadhead_miles": Decimal("110"),
        "linehaul_rate": Decimal("3950"),
        "fsc_mode": "eia_auto",
        "eia_diesel_price": EIA_NOV30_US_AVG,
        "fsc_peg_price": Decimal("1.25"),
        "fsc_mpg": Decimal("5.5"),
        "manual_fsc_usd": Decimal("1113.60"),
        "detention_hours": Decimal("2.0"),
        "detention_rate": Decimal("85"),
        "layover_usd": Decimal("0"),
        "tonu_usd": Decimal("0"),
        "lumper_usd": Decimal("240"),
        "stop_off_usd": Decimal("125"),
        "driver_pay_type": "pct",
        "driver_pay_value": Decimal("28"),
        "truck_cpm": Decimal("2.15"),
        "carrier_buy_rate": Decimal("4650"),
        "factoring_fee_pct": Decimal("1.75"),
    },
    "port_drayage": {
        "label": "Port Drayage w/ Detention (95 mi)",
        "mode": "carrier",
        "loaded_miles": Decimal("95"),
        "deadhead_miles": Decimal("42"),
        "linehaul_rate": Decimal("520"),
        "fsc_mode": "eia_auto",
        "eia_diesel_price": EIA_NOV30_US_AVG,
        "fsc_peg_price": Decimal("1.25"),
        "fsc_mpg": Decimal("5.0"),
        "manual_fsc_usd": Decimal("80.26"),
        "detention_hours": Decimal("3.5"),
        "detention_rate": Decimal("95"),
        "layover_usd": Decimal("0"),
        "tonu_usd": Decimal("0"),
        "lumper_usd": Decimal("0"),
        "stop_off_usd": Decimal("75"),
        "driver_pay_type": "pct",
        "driver_pay_value": Decimal("30"),
        "truck_cpm": Decimal("3.85"),
        "carrier_buy_rate": Decimal("810"),
        "factoring_fee_pct": Decimal("2.5"),
    },
    "dedicated_brokerage": {
        "label": "Dedicated Brokerage (850 mi)",
        "mode": "broker",
        "loaded_miles": Decimal("850"),
        "deadhead_miles": Decimal("60"),
        "linehaul_rate": Decimal("2380"),
        "fsc_mode": "eia_auto",
        "eia_diesel_price": EIA_NOV30_US_AVG,
        "fsc_peg_price": Decimal("1.25"),
        "fsc_mpg": Decimal("6.0"),
        "manual_fsc_usd": Decimal("598.40"),
        "detention_hours": Decimal("1.0"),
        "detention_rate": Decimal("75"),
        "layover_usd": Decimal("0"),
        "tonu_usd": Decimal("0"),
        "lumper_usd": Decimal("150"),
        "stop_off_usd": Decimal("100"),
        "driver_pay_type": "cpm",
        "driver_pay_value": Decimal("0.68"),
        "truck_cpm": Decimal("1.92"),
        "carrier_buy_rate": Decimal("2680"),
        "factoring_fee_pct": Decimal("2.25"),
    },
}


def _normalize_inputs(raw: Union[LaneInputs, Mapping[str, Any], None]) -> LaneInputs:
    if isinstance(raw, LaneInputs):
        data = asdict(raw)
    elif isinstance(raw, Mapping):
        # Accept both snake_case and camelCase keys for seamless JS/JSON interoperability
        alias_map = {
            "loadedMiles": "loaded_miles",
            "deadheadMiles": "deadhead_miles",
            "linehaulRate": "linehaul_rate",
            "fscMode": "fsc_mode",
            "eiaDieselPrice": "eia_diesel_price",
            "fscPegPrice": "fsc_peg_price",
            "fscMpg": "fsc_mpg",
            "manualFscUsd": "manual_fsc_usd",
            "detentionHours": "detention_hours",
            "detentionRate": "detention_rate",
            "layoverUsd": "layover_usd",
            "tonuUsd": "tonu_usd",
            "lumperUsd": "lumper_usd",
            "stopOffUsd": "stop_off_usd",
            "driverPayType": "driver_pay_type",
            "driverPayValue": "driver_pay_value",
            "truckCpm": "truck_cpm",
            "carrierBuyRate": "carrier_buy_rate",
            "factoringFeePct": "factoring_fee_pct",
        }
        data = {}
        for k, v in raw.items():
            data[alias_map.get(k, k)] = v
    else:
        data = {}

    mode = "broker" if data.get("mode") == "broker" else "carrier"
    loaded_miles = clamp_dec(data.get("loaded_miles"), Decimal("1"), Decimal("10000"), Decimal("620"))
    deadhead_miles = clamp_dec(data.get("deadhead_miles"), ZERO, Decimal("5000"), ZERO)
    linehaul_rate = round2(clamp_dec(data.get("linehaul_rate"), ZERO, Decimal("100000"), ZERO))
    fsc_mode = "manual" if data.get("fsc_mode") == "manual" else "eia_auto"
    eia_diesel_price = clamp_dec(data.get("eia_diesel_price"), ZERO, Decimal("15"), EIA_NOV30_US_AVG)
    fsc_peg_price = clamp_dec(data.get("fsc_peg_price"), ZERO, Decimal("10"), Decimal("1.25"))
    fsc_mpg = clamp_dec(data.get("fsc_mpg"), Decimal("1"), Decimal("20"), Decimal("6.0"))
    manual_fsc_usd = round2(clamp_dec(data.get("manual_fsc_usd"), ZERO, Decimal("25000"), ZERO))
    detention_hours = clamp_dec(data.get("detention_hours"), ZERO, Decimal("72"), ZERO)
    detention_rate = clamp_dec(data.get("detention_rate"), ZERO, Decimal("500"), Decimal("75"))
    layover_usd = round2(clamp_dec(data.get("layover_usd"), ZERO, Decimal("5000"), ZERO))
    tonu_usd = round2(clamp_dec(data.get("tonu_usd"), ZERO, Decimal("5000"), ZERO))
    lumper_usd = round2(clamp_dec(data.get("lumper_usd"), ZERO, Decimal("5000"), ZERO))
    stop_off_usd = round2(clamp_dec(data.get("stop_off_usd"), ZERO, Decimal("5000"), ZERO))
    driver_pay_type = "pct" if data.get("driver_pay_type") == "pct" else "cpm"
    driver_pay_value = clamp_dec(
        data.get("driver_pay_value"),
        ZERO,
        HUNDRED if driver_pay_type == "pct" else Decimal("20"),
        Decimal("28") if driver_pay_type == "pct" else Decimal("0.68"),
    )
    truck_cpm = clamp_dec(data.get("truck_cpm"), ZERO, Decimal("20"), Decimal("1.92"))
    carrier_buy_rate = round2(clamp_dec(data.get("carrier_buy_rate"), ZERO, Decimal("100000"), ZERO))
    factoring_fee_pct = clamp_dec(data.get("factoring_fee_pct"), ZERO, Decimal("25"), ZERO)

    return LaneInputs(
        mode=mode,
        loaded_miles=loaded_miles,
        deadhead_miles=deadhead_miles,
        linehaul_rate=linehaul_rate,
        fsc_mode=fsc_mode,
        eia_diesel_price=eia_diesel_price,
        fsc_peg_price=fsc_peg_price,
        fsc_mpg=fsc_mpg,
        manual_fsc_usd=manual_fsc_usd,
        detention_hours=detention_hours,
        detention_rate=detention_rate,
        layover_usd=layover_usd,
        tonu_usd=tonu_usd,
        lumper_usd=lumper_usd,
        stop_off_usd=stop_off_usd,
        driver_pay_type=driver_pay_type,
        driver_pay_value=driver_pay_value,
        truck_cpm=truck_cpm,
        carrier_buy_rate=carrier_buy_rate,
        factoring_fee_pct=factoring_fee_pct,
    )


def calculate_fuel_surcharge(
    loaded_miles: NumberLike,
    *,
    fsc_mode: str = "eia_auto",
    eia_diesel_price: NumberLike = EIA_NOV30_US_AVG,
    fsc_peg_price: NumberLike = Decimal("1.25"),
    fsc_mpg: NumberLike = Decimal("6.0"),
    manual_fsc_usd: NumberLike = ZERO,
) -> Tuple[Decimal, Decimal]:
    """Return (fsc_per_loaded_mile, fsc_revenue) using exact Decimal arithmetic."""
    lm = clamp_dec(loaded_miles, Decimal("1"), Decimal("10000"), Decimal("620"))
    diesel = clamp_dec(eia_diesel_price, ZERO, Decimal("15"), EIA_NOV30_US_AVG)
    peg = clamp_dec(fsc_peg_price, ZERO, Decimal("10"), Decimal("1.25"))
    mpg = clamp_dec(fsc_mpg, Decimal("1"), Decimal("20"), Decimal("6.0"))
    manual = round2(clamp_dec(manual_fsc_usd, ZERO, Decimal("25000"), ZERO))

    if fsc_mode == "manual":
        raw_per_mile = manual / lm
        fsc_rev = manual
    else:
        spread = max(ZERO, diesel - peg)
        raw_per_mile = spread / mpg
        fsc_rev = round2(raw_per_mile * lm)

    return round4(raw_per_mile), fsc_rev


def simulate_freight_lane_margin(
    raw: Union[LaneInputs, Mapping[str, Any], None] = None,
) -> LaneResult:
    """Simulate full Asset Carrier or Brokerage/3PL lane P&L, OR, and waterfall."""
    inp = _normalize_inputs(raw)
    total_miles = inp.loaded_miles + inp.deadhead_miles
    deadhead_pct = (inp.deadhead_miles / total_miles) * HUNDRED if total_miles > 0 else ZERO

    fsc_per_loaded_mile, fsc_revenue = calculate_fuel_surcharge(
        inp.loaded_miles,
        fsc_mode=inp.fsc_mode,
        eia_diesel_price=inp.eia_diesel_price,
        fsc_peg_price=inp.fsc_peg_price,
        fsc_mpg=inp.fsc_mpg,
        manual_fsc_usd=inp.manual_fsc_usd,
    )

    detention_revenue = round2(inp.detention_hours * inp.detention_rate)
    accessorial_revenue = round2(
        detention_revenue
        + inp.layover_usd
        + inp.tonu_usd
        + inp.lumper_usd
        + inp.stop_off_usd
    )
    gross_revenue = round2(inp.linehaul_rate + fsc_revenue + accessorial_revenue)

    driver_pay_cost = ZERO.quantize(CENT)
    loaded_truck_cost = ZERO.quantize(CENT)
    deadhead_truck_cost = ZERO.quantize(CENT)
    carrier_buy_cost = ZERO.quantize(CENT)
    financing_cost = round2(gross_revenue * (inp.factoring_fee_pct / HUNDRED))

    if inp.mode == "carrier":
        driver_pay_cost = (
            round2(gross_revenue * (inp.driver_pay_value / HUNDRED))
            if inp.driver_pay_type == "pct"
            else round2(inp.driver_pay_value * total_miles)
        )
        loaded_truck_cost = round2(inp.truck_cpm * inp.loaded_miles)
        deadhead_truck_cost = round2(inp.truck_cpm * inp.deadhead_miles)
        total_operating_cost = round2(
            driver_pay_cost + loaded_truck_cost + deadhead_truck_cost + financing_cost
        )
    else:
        carrier_buy_cost = inp.carrier_buy_rate
        total_operating_cost = round2(carrier_buy_cost + financing_cost)

    net_operating_margin_usd = round2(gross_revenue - total_operating_cost)
    net_margin_pct = (
        (net_operating_margin_usd / gross_revenue) * HUNDRED if gross_revenue > 0 else ZERO
    )
    operating_ratio_pct = (
        (total_operating_cost / gross_revenue) * HUNDRED if gross_revenue > 0 else ZERO
    )

    rev_per_loaded_mile = gross_revenue / inp.loaded_miles
    rev_per_total_mile = gross_revenue / total_miles
    linehaul_per_loaded_mile = inp.linehaul_rate / inp.loaded_miles
    deadhead_rpm_drag = rev_per_loaded_mile - rev_per_total_mile
    breakeven_per_loaded_mile = total_operating_cost / inp.loaded_miles
    cost_per_total_mile = total_operating_cost / total_miles
    net_per_loaded_mile = net_operating_margin_usd / inp.loaded_miles
    net_per_total_mile = net_operating_margin_usd / total_miles

    # Accessorial sensitivity
    gross_no_acc = round2(inp.linehaul_rate + fsc_revenue)
    financing_no_acc = round2(gross_no_acc * (inp.factoring_fee_pct / HUNDRED))
    driver_no_acc = (
        round2(gross_no_acc * (inp.driver_pay_value / HUNDRED))
        if (inp.mode == "carrier" and inp.driver_pay_type == "pct")
        else driver_pay_cost
    )
    total_cost_no_acc = (
        round2(driver_no_acc + loaded_truck_cost + deadhead_truck_cost + financing_no_acc)
        if inp.mode == "carrier"
        else round2(carrier_buy_cost + financing_no_acc)
    )
    net_margin_no_acc_usd = round2(gross_no_acc - total_cost_no_acc)
    or_no_acc_pct = (total_cost_no_acc / gross_no_acc) * HUNDRED if gross_no_acc > 0 else ZERO
    accessorial_net_contribution_usd = round2(net_operating_margin_usd - net_margin_no_acc_usd)

    # Ordered waterfall steps
    steps: List[WaterfallStep] = []
    running = ZERO.quantize(CENT)

    steps.append(
        WaterfallStep(
            id="linehaul",
            label="Linehaul",
            kind="rev",
            delta=inp.linehaul_rate,
            start=ZERO.quantize(CENT),
            end=round2(running + inp.linehaul_rate),
            note="Base customer linehaul freight charge.",
        )
    )
    running = round2(running + inp.linehaul_rate)

    fsc_note = (
        f"Auto FSC at ${inp.eia_diesel_price:.3f}/gal less ${inp.fsc_peg_price:.2f} peg / "
        f"{inp.fsc_mpg:.1f} MPG (${fsc_per_loaded_mile:.3f}/loaded mi)."
        if inp.fsc_mode == "eia_auto"
        else "Flat manual fuel surcharge billed on the load."
    )
    steps.append(
        WaterfallStep(
            id="fsc",
            label="Fuel (FSC)",
            kind="rev",
            delta=fsc_revenue,
            start=running,
            end=round2(running + fsc_revenue),
            note=fsc_note,
        )
    )
    running = round2(running + fsc_revenue)

    steps.append(
        WaterfallStep(
            id="accessorials",
            label="Accessorials",
            kind="acc",
            delta=accessorial_revenue,
            start=running,
            end=round2(running + accessorial_revenue),
            note=(
                f"Detention (${detention_revenue:.2f}), Layover (${inp.layover_usd:.2f}), "
                f"TONU (${inp.tonu_usd:.2f}), Lumper (${inp.lumper_usd:.2f}), "
                f"Stop-Off (${inp.stop_off_usd:.2f})."
            ),
        )
    )
    running = round2(running + accessorial_revenue)

    steps.append(
        WaterfallStep(
            id="gross",
            label="Gross Rev",
            kind="subtotal",
            delta=gross_revenue,
            start=ZERO.quantize(CENT),
            end=gross_revenue,
            note="All-in billed invoice revenue across linehaul, fuel surcharge, and accessorials.",
        )
    )

    if inp.mode == "carrier":
        driver_note = (
            f"{inp.driver_pay_value:.1f}% of gross load revenue."
            if inp.driver_pay_type == "pct"
            else f"${inp.driver_pay_value:.2f}/mi across all {total_miles:,.0f} dispatched miles."
        )
        steps.append(
            WaterfallStep(
                id="driver",
                label="Driver Pay",
                kind="cost",
                delta=-driver_pay_cost,
                start=running,
                end=round2(running - driver_pay_cost),
                note=driver_note,
            )
        )
        running = round2(running - driver_pay_cost)

        steps.append(
            WaterfallStep(
                id="loaded_ops",
                label="Loaded Ops",
                kind="cost",
                delta=-loaded_truck_cost,
                start=running,
                end=round2(running - loaded_truck_cost),
                note=f"Fixed and variable truck CPM (${inp.truck_cpm:.2f}/mi) across {inp.loaded_miles:,.0f} loaded miles.",
            )
        )
        running = round2(running - loaded_truck_cost)

        steps.append(
            WaterfallStep(
                id="deadhead_burn",
                label="Deadhead",
                kind="deadhead",
                delta=-deadhead_truck_cost,
                start=running,
                end=round2(running - deadhead_truck_cost),
                note=f"Unpaid truck operating cost (${inp.truck_cpm:.2f}/mi) burned on {inp.deadhead_miles:,.0f} empty deadhead miles.",
            )
        )
        running = round2(running - deadhead_truck_cost)
    else:
        steps.append(
            WaterfallStep(
                id="carrier_buy",
                label="Carrier Buy",
                kind="cost",
                delta=-carrier_buy_cost,
                start=running,
                end=round2(running - carrier_buy_cost),
                note="All-in carrier buy rate paid to hauling motor carrier.",
            )
        )
        running = round2(running - carrier_buy_cost)

    steps.append(
        WaterfallStep(
            id="financing",
            label="QuickPay",
            kind="fee",
            delta=-financing_cost,
            start=running,
            end=round2(running - financing_cost),
            note=f"{inp.factoring_fee_pct:.2f}% QuickPay or factoring fee applied to gross invoice revenue.",
        )
    )
    running = round2(running - financing_cost)

    ratio_lbl = "Carrier Operating Ratio" if inp.mode == "carrier" else "Brokerage Cost Ratio"
    steps.append(
        WaterfallStep(
            id="net",
            label="Net Margin",
            kind="net_pos" if net_operating_margin_usd >= 0 else "net_neg",
            delta=net_operating_margin_usd,
            start=ZERO.quantize(CENT),
            end=net_operating_margin_usd,
            note=f"{ratio_lbl}: {operating_ratio_pct:.1f}%.",
        )
    )

    if net_operating_margin_usd < 0:
        health_band = "Operating Loss"
        health_class = "loss"
    elif net_margin_pct < (Decimal("8") if inp.mode == "carrier" else Decimal("12")):
        health_band = "Tight Margin"
        health_class = "warn"
    else:
        health_band = "Healthy Margin"
        health_class = "good"

    return LaneResult(
        inputs=inp,
        total_miles=total_miles,
        deadhead_pct=round2(deadhead_pct),
        fsc_per_loaded_mile=fsc_per_loaded_mile,
        fsc_revenue=fsc_revenue,
        detention_revenue=detention_revenue,
        accessorial_revenue=accessorial_revenue,
        gross_revenue=gross_revenue,
        driver_pay_cost=driver_pay_cost,
        loaded_truck_cost=loaded_truck_cost,
        deadhead_truck_cost=deadhead_truck_cost,
        carrier_buy_cost=carrier_buy_cost,
        financing_cost=financing_cost,
        total_operating_cost=total_operating_cost,
        net_operating_margin_usd=net_operating_margin_usd,
        net_margin_pct=round2(net_margin_pct),
        operating_ratio_pct=round2(operating_ratio_pct),
        rev_per_loaded_mile=round2(rev_per_loaded_mile),
        rev_per_total_mile=round2(rev_per_total_mile),
        linehaul_per_loaded_mile=round2(linehaul_per_loaded_mile),
        deadhead_rpm_drag=round2(deadhead_rpm_drag),
        breakeven_per_loaded_mile=round2(breakeven_per_loaded_mile),
        cost_per_total_mile=round2(cost_per_total_mile),
        net_per_loaded_mile=round2(net_per_loaded_mile),
        net_per_total_mile=round2(net_per_total_mile),
        net_margin_no_acc_usd=net_margin_no_acc_usd,
        or_no_acc_pct=round2(or_no_acc_pct),
        accessorial_net_contribution_usd=accessorial_net_contribution_usd,
        health_band=health_band,
        health_class=health_class,
        waterfall_steps=tuple(steps),
    )


def solve_required_linehaul(
    raw: Union[LaneInputs, Mapping[str, Any]],
    target_or_pct: NumberLike = Decimal("100"),
) -> Dict[str, Decimal]:
    """Solve minimum base Linehaul ($) required to hit target_or_pct (100% = break-even)."""
    base = simulate_freight_lane_margin(raw)
    inp = base.inputs
    target_ratio = clamp_dec(target_or_pct, Decimal("1"), Decimal("200"), HUNDRED) / HUNDRED

    var_pct_of_gross = inp.factoring_fee_pct / HUNDRED + (
        inp.driver_pay_value / HUNDRED
        if (inp.mode == "carrier" and inp.driver_pay_type == "pct")
        else ZERO
    )
    if target_ratio <= var_pct_of_gross:
        raise ValueError(
            f"Target OR ({target_ratio * HUNDRED:.2f}%) cannot be <= variable revenue-share cost "
            f"({var_pct_of_gross * HUNDRED:.2f}%)."
        )

    fixed_load_cost = (
        round2(
            base.loaded_truck_cost
            + base.deadhead_truck_cost
            + (base.driver_pay_cost if inp.driver_pay_type == "cpm" else ZERO)
        )
        if inp.mode == "carrier"
        else base.carrier_buy_cost
    )

    required_gross = round2(fixed_load_cost / (target_ratio - var_pct_of_gross))
    non_linehaul = round2(base.fsc_revenue + base.accessorial_revenue)
    required_linehaul = round2(max(ZERO, required_gross - non_linehaul))
    req_per_loaded = round2(required_linehaul / inp.loaded_miles)
    delta_usd = round2(required_linehaul - inp.linehaul_rate)

    return {
        "target_or_pct": round2(target_ratio * HUNDRED),
        "required_gross_revenue": required_gross,
        "required_linehaul_usd": required_linehaul,
        "required_linehaul_per_loaded_mile": req_per_loaded,
        "linehaul_delta_usd": delta_usd,
    }


def solve_max_deadhead_miles(
    raw: Union[LaneInputs, Mapping[str, Any]],
    target_or_pct: NumberLike = Decimal("100"),
) -> Dict[str, Decimal]:
    """Solve maximum empty deadhead miles an Asset Carrier can absorb at target OR."""
    base = simulate_freight_lane_margin(raw)
    inp = base.inputs
    if inp.mode != "carrier":
        raise ValueError("solve_max_deadhead_miles applies to Asset Carrier mode only.")

    target_ratio = clamp_dec(target_or_pct, Decimal("1"), Decimal("200"), HUNDRED) / HUNDRED
    max_allowed_cost = base.gross_revenue * target_ratio

    inc_per_dh = inp.truck_cpm + (
        inp.driver_pay_value if inp.driver_pay_type == "cpm" else ZERO
    )
    if inc_per_dh <= ZERO:
        raise ValueError("Incremental cost per deadhead mile must be > 0.")

    zero_dh_cost = (
        base.loaded_truck_cost
        + base.financing_cost
        + (
            base.driver_pay_cost
            if inp.driver_pay_type == "pct"
            else round2(inp.driver_pay_value * inp.loaded_miles)
        )
    )

    raw_max_dh = max(ZERO, (max_allowed_cost - zero_dh_cost) / inc_per_dh)
    max_dh_rounded = raw_max_dh.quantize(CENT, rounding=ROUND_DOWN)
    total_at_max = inp.loaded_miles + max_dh_rounded
    max_dh_pct = round2((max_dh_rounded / total_at_max) * HUNDRED) if total_at_max > 0 else ZERO

    return {
        "target_or_pct": round2(target_ratio * HUNDRED),
        "incremental_cost_per_deadhead_mile": round2(inc_per_dh),
        "max_deadhead_miles": max_dh_rounded,
        "remaining_deadhead_headroom_miles": round2(max_dh_rounded - inp.deadhead_miles),
        "max_deadhead_pct": max_dh_pct,
    }


def _fmt_usd(val: Decimal) -> str:
    sign = "-" if val < 0 else ""
    return f"{sign}${abs(val):,.2f}"


def format_lane_sheet(result: LaneResult) -> str:
    """Format a plain-text Freight Lane Margin & Accessorial Sheet."""
    inp = result.inputs
    mode_lbl = "Asset Carrier" if inp.mode == "carrier" else "Freight Brokerage / 3PL"
    fsc_detail = (
        f"[EIA ${inp.eia_diesel_price:.3f}/gal, ${inp.fsc_peg_price:.2f} peg, "
        f"{inp.fsc_mpg:.1f} MPG = ${result.fsc_per_loaded_mile:.3f}/loaded mi]"
        if inp.fsc_mode == "eia_auto"
        else "[Manual Flat]"
    )

    lines = [
        "STRONG TOWER CONSULTING, LLC - FREIGHT LANE MARGIN & ACCESSORIAL SHEET",
        "======================================================================",
        f"Operating Mode:         {mode_lbl}",
        f"Loaded Miles:           {inp.loaded_miles:,.0f} mi",
        f"Deadhead Miles:         {inp.deadhead_miles:,.0f} mi ({result.deadhead_pct:.1f}% deadhead)",
        f"Total Dispatched Miles: {result.total_miles:,.0f} mi",
        "",
        "REVENUE WATERFALL",
        f"  Linehaul Rate:        {_fmt_usd(inp.linehaul_rate)} ({_fmt_usd(result.linehaul_per_loaded_mile)}/loaded mi)",
        f"  Fuel Surcharge (FSC): {_fmt_usd(result.fsc_revenue)} {fsc_detail}",
        (
            f"  Accessorials Total:   {_fmt_usd(result.accessorial_revenue)} "
            f"(Detention {_fmt_usd(result.detention_revenue)}, Layover {_fmt_usd(inp.layover_usd)}, "
            f"TONU {_fmt_usd(inp.tonu_usd)}, Lumper {_fmt_usd(inp.lumper_usd)}, Stop-Off {_fmt_usd(inp.stop_off_usd)})"
        ),
        f"  GROSS LOAD REVENUE:   {_fmt_usd(result.gross_revenue)}",
        f"  All-In Rev / Loaded:  {_fmt_usd(result.rev_per_loaded_mile)}/mi",
        f"  All-In Rev / Total:   {_fmt_usd(result.rev_per_total_mile)}/mi (Deadhead drag: -{_fmt_usd(result.deadhead_rpm_drag)}/mi)",
        "",
        "COST DEDUCTIONS",
    ]

    if inp.mode == "carrier":
        dp_desc = (
            f"{inp.driver_pay_value}% of gross"
            if inp.driver_pay_type == "pct"
            else f"${inp.driver_pay_value:.2f}/total mi"
        )
        lines.append(f"  Driver Pay:           -{_fmt_usd(result.driver_pay_cost)} ({dp_desc})")
        lines.append(
            f"  Loaded Truck Ops:     -{_fmt_usd(result.loaded_truck_cost)} "
            f"(${inp.truck_cpm:.2f}/mi x {inp.loaded_miles:,.0f} mi)"
        )
        lines.append(
            f"  Deadhead Burn:        -{_fmt_usd(result.deadhead_truck_cost)} "
            f"(${inp.truck_cpm:.2f}/mi x {inp.deadhead_miles:,.0f} mi)"
        )
    else:
        lines.append(f"  Carrier Buy Rate:     -{_fmt_usd(result.carrier_buy_cost)}")

    lines.append(
        f"  QuickPay / Factoring: -{_fmt_usd(result.financing_cost)} ({inp.factoring_fee_pct:.2f}%)"
    )
    lines.append(
        f"  TOTAL LOAD COST:      -{_fmt_usd(result.total_operating_cost)} "
        f"(Breakeven: {_fmt_usd(result.breakeven_per_loaded_mile)}/loaded mi)"
    )
    lines.append("")
    lines.append("PROFITABILITY SUMMARY")
    lines.append(
        f"  Net Operating Margin: {_fmt_usd(result.net_operating_margin_usd)} "
        f"({result.net_margin_pct:.1f}%) [{result.health_band}]"
    )
    lines.append(
        f"  Net Margin / Loaded:  {_fmt_usd(result.net_per_loaded_mile)}/mi | "
        f"Net Margin / Total: {_fmt_usd(result.net_per_total_mile)}/mi"
    )
    or_lbl = (
        "Carrier Operating Ratio (OR): "
        if inp.mode == "carrier"
        else "Brokerage Cost Ratio:         "
    )
    lines.append(f"  {or_lbl}{result.operating_ratio_pct:.1f}%")
    if result.accessorial_revenue > 0:
        lines.append(
            f"  Without Accessorials: Net Margin {_fmt_usd(result.net_margin_no_acc_usd)} "
            f"(OR {result.or_no_acc_pct:.1f}%)"
        )
    lines.append("")
    lines.append(
        "Interactive Web Simulator: https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator"
    )
    lines.append("Strong Tower Consulting, LLC | Forest City, IA | https://strongtoweronline.com/")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Strong Tower Consulting Freight Lane Margin & Operating Ratio CLI"
    )
    parser.add_argument(
        "--preset",
        choices=sorted(LANE_PRESETS.keys()),
        default="midwest_van",
        help="Built-in freight lane preset (default: midwest_van)",
    )
    parser.add_argument("--mode", choices=["carrier", "broker"], help="Override operating mode")
    parser.add_argument("--loaded-miles", type=str, help="Billable loaded miles")
    parser.add_argument("--deadhead-miles", type=str, help="Empty deadhead miles")
    parser.add_argument("--linehaul", type=str, help="Base linehaul rate ($)")
    parser.add_argument("--diesel", type=str, help="EIA diesel price ($/gal, default 5.474)")
    parser.add_argument("--target-or", type=str, default="90", help="Target OR %% for break-even solvers")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    cfg = dict(LANE_PRESETS[args.preset])
    if args.mode:
        cfg["mode"] = args.mode
    if args.loaded_miles is not None:
        cfg["loaded_miles"] = args.loaded_miles
    if args.deadhead_miles is not None:
        cfg["deadhead_miles"] = args.deadhead_miles
    if args.linehaul is not None:
        cfg["linehaul_rate"] = args.linehaul
    if args.diesel is not None:
        cfg["eia_diesel_price"] = args.diesel

    result = simulate_freight_lane_margin(cfg)
    req_lh = solve_required_linehaul(cfg, args.target_or)
    max_dh = (
        solve_max_deadhead_miles(cfg, args.target_or)
        if result.inputs.mode == "carrier"
        else None
    )

    if args.json:
        payload = {
            "preset": args.preset,
            "simulation": result.to_dict(),
            "required_linehaul_for_target_or": {k: float(v) for k, v in req_lh.items()},
            "max_deadhead_for_target_or": (
                {k: float(v) for k, v in max_dh.items()} if max_dh else None
            ),
        }
        print(json.dumps(payload, indent=2))
    else:
        print(format_lane_sheet(result))
        print(
            f"\nTarget OR {req_lh['target_or_pct']:.1f}% -> Required Linehaul: "
            f"{_fmt_usd(req_lh['required_linehaul_usd'])} "
            f"({_fmt_usd(req_lh['required_linehaul_per_loaded_mile'])}/loaded mi, "
            f"delta {_fmt_usd(req_lh['linehaul_delta_usd'])})"
        )
        if max_dh:
            print(
                f"Target OR {max_dh['target_or_pct']:.1f}% -> Max Deadhead: "
                f"{max_dh['max_deadhead_miles']:.2f} mi "
                f"(headroom {max_dh['remaining_deadhead_headroom_miles']:+.2f} mi, "
                f"incremental burn {_fmt_usd(max_dh['incremental_cost_per_deadhead_mile'])}/dh mi)"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
