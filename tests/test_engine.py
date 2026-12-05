"""Comprehensive unit test suite for freight_lane_margin (zero dependencies)."""

from decimal import Decimal
import json
import subprocess
import sys
import unittest

from freight_lane_margin import (
    EIA_NOV30_2026_BENCHMARKS,
    EIA_NOV30_US_AVG,
    LANE_PRESETS,
    calculate_fuel_surcharge,
    format_lane_sheet,
    simulate_freight_lane_margin,
    solve_max_deadhead_miles,
    solve_required_linehaul,
)


class TestFreightLaneMarginEngine(unittest.TestCase):
    def test_eia_nov30_2026_benchmarks(self) -> None:
        self.assertEqual(EIA_NOV30_US_AVG, Decimal("5.474"))
        self.assertEqual(EIA_NOV30_2026_BENCHMARKS["us_average"], Decimal("5.474"))
        self.assertEqual(EIA_NOV30_2026_BENCHMARKS["midwest_padd2"], Decimal("5.388"))
        self.assertEqual(EIA_NOV30_2026_BENCHMARKS["gulf_coast_padd3"], Decimal("5.104"))
        self.assertEqual(EIA_NOV30_2026_BENCHMARKS["california"], Decimal("7.184"))

    def test_eia_auto_fsc_exact_decimal(self) -> None:
        per_mi, rev = calculate_fuel_surcharge(
            620,
            fsc_mode="eia_auto",
            eia_diesel_price="5.474",
            fsc_peg_price="1.25",
            fsc_mpg="6.0",
        )
        self.assertEqual(per_mi, Decimal("0.7040"))
        self.assertEqual(rev, Decimal("436.48"))

    def test_eia_fsc_floor_below_peg(self) -> None:
        per_mi, rev = calculate_fuel_surcharge(
            500,
            fsc_mode="eia_auto",
            eia_diesel_price="1.10",
            fsc_peg_price="1.25",
            fsc_mpg="6.0",
        )
        self.assertEqual(per_mi, Decimal("0.0000"))
        self.assertEqual(rev, Decimal("0.00"))

    def test_manual_fsc_override(self) -> None:
        per_mi, rev = calculate_fuel_surcharge(
            400, fsc_mode="manual", manual_fsc_usd="300"
        )
        self.assertEqual(per_mi, Decimal("0.7500"))
        self.assertEqual(rev, Decimal("300.00"))

    def test_midwest_van_preset_exact_parity(self) -> None:
        r = simulate_freight_lane_margin(LANE_PRESETS["midwest_van"])
        self.assertEqual(r.total_miles, Decimal("705"))
        self.assertEqual(r.deadhead_pct, Decimal("12.06"))
        self.assertEqual(r.fsc_revenue, Decimal("436.48"))
        self.assertEqual(r.detention_revenue, Decimal("112.50"))
        self.assertEqual(r.accessorial_revenue, Decimal("112.50"))
        self.assertEqual(r.gross_revenue, Decimal("2228.98"))
        self.assertEqual(r.driver_pay_cost, Decimal("479.40"))
        self.assertEqual(r.loaded_truck_cost, Decimal("1190.40"))
        self.assertEqual(r.deadhead_truck_cost, Decimal("163.20"))
        self.assertEqual(r.financing_cost, Decimal("44.58"))
        self.assertEqual(r.total_operating_cost, Decimal("1877.58"))
        self.assertEqual(r.net_operating_margin_usd, Decimal("351.40"))
        self.assertEqual(r.net_margin_pct, Decimal("15.77"))
        self.assertEqual(r.operating_ratio_pct, Decimal("84.23"))
        self.assertEqual(r.rev_per_loaded_mile, Decimal("3.60"))
        self.assertEqual(r.rev_per_total_mile, Decimal("3.16"))
        self.assertEqual(r.deadhead_rpm_drag, Decimal("0.43"))
        self.assertEqual(r.breakeven_per_loaded_mile, Decimal("3.03"))
        self.assertEqual(r.net_margin_no_acc_usd, Decimal("241.15"))
        self.assertEqual(r.or_no_acc_pct, Decimal("88.61"))
        self.assertEqual(r.accessorial_net_contribution_usd, Decimal("110.25"))
        self.assertEqual(r.health_band, "Healthy Margin")

    def test_ca_tx_reefer_pct_driver_pay(self) -> None:
        r = simulate_freight_lane_margin(LANE_PRESETS["ca_tx_reefer"])
        self.assertEqual(r.total_miles, Decimal("1560"))
        self.assertEqual(r.fsc_per_loaded_mile, Decimal("0.7680"))
        self.assertEqual(r.fsc_revenue, Decimal("1113.60"))
        self.assertEqual(r.accessorial_revenue, Decimal("535.00"))
        self.assertEqual(r.gross_revenue, Decimal("5598.60"))
        self.assertEqual(r.driver_pay_cost, Decimal("1567.61"))
        self.assertEqual(r.loaded_truck_cost, Decimal("3117.50"))
        self.assertEqual(r.deadhead_truck_cost, Decimal("236.50"))
        self.assertEqual(r.financing_cost, Decimal("97.98"))
        self.assertEqual(r.total_operating_cost, Decimal("5019.59"))
        self.assertEqual(r.net_operating_margin_usd, Decimal("579.01"))
        self.assertEqual(r.operating_ratio_pct, Decimal("89.66"))

    def test_port_drayage_detention_swing(self) -> None:
        r = simulate_freight_lane_margin(LANE_PRESETS["port_drayage"])
        self.assertEqual(r.gross_revenue, Decimal("1007.76"))
        self.assertEqual(r.net_operating_margin_usd, Decimal("152.79"))
        self.assertEqual(r.operating_ratio_pct, Decimal("84.84"))
        self.assertLess(r.net_margin_no_acc_usd, Decimal("0"))
        self.assertGreater(r.or_no_acc_pct, Decimal("100"))

    def test_dedicated_brokerage_mode(self) -> None:
        r = simulate_freight_lane_margin(LANE_PRESETS["dedicated_brokerage"])
        self.assertEqual(r.inputs.mode, "broker")
        self.assertEqual(r.driver_pay_cost, Decimal("0.00"))
        self.assertEqual(r.loaded_truck_cost, Decimal("0.00"))
        self.assertEqual(r.deadhead_truck_cost, Decimal("0.00"))
        self.assertEqual(r.carrier_buy_cost, Decimal("2680.00"))
        self.assertEqual(r.gross_revenue, Decimal("3303.40"))
        self.assertEqual(r.financing_cost, Decimal("74.33"))
        self.assertEqual(r.total_operating_cost, Decimal("2754.33"))
        self.assertEqual(r.net_operating_margin_usd, Decimal("549.07"))
        self.assertEqual(r.net_margin_pct, Decimal("16.62"))
        self.assertEqual(r.operating_ratio_pct, Decimal("83.38"))

    def test_camelcase_json_input_compatibility(self) -> None:
        r = simulate_freight_lane_margin(
            {
                "mode": "carrier",
                "loadedMiles": 620,
                "deadheadMiles": 85,
                "linehaulRate": 1680,
                "fscMode": "eia_auto",
                "eiaDieselPrice": 5.474,
                "fscPegPrice": 1.25,
                "fscMpg": 6.0,
                "detentionHours": 1.5,
                "detentionRate": 75,
                "driverPayType": "cpm",
                "driverPayValue": 0.68,
                "truckCpm": 1.92,
                "factoringFeePct": 2.0,
            }
        )
        self.assertEqual(r.gross_revenue, Decimal("2228.98"))
        self.assertEqual(r.net_operating_margin_usd, Decimal("351.40"))

    def test_all_five_accessorials_and_waterfall_identity(self) -> None:
        r = simulate_freight_lane_margin(
            {
                "mode": "carrier",
                "loaded_miles": 300,
                "deadhead_miles": 30,
                "linehaul_rate": 900,
                "fsc_mode": "manual",
                "manual_fsc_usd": 150,
                "detention_hours": "2.5",
                "detention_rate": 80,
                "layover_usd": 250,
                "tonu_usd": 175,
                "lumper_usd": 140,
                "stop_off_usd": 100,
                "driver_pay_type": "cpm",
                "driver_pay_value": "0.65",
                "truck_cpm": "1.80",
                "factoring_fee_pct": "2.5",
            }
        )
        self.assertEqual(r.detention_revenue, Decimal("200.00"))
        self.assertEqual(r.accessorial_revenue, Decimal("865.00"))
        self.assertEqual(r.gross_revenue, Decimal("1915.00"))
        rev_sum = sum(
            s.delta for s in r.waterfall_steps if s.kind in ("rev", "acc")
        )
        cost_sum = sum(
            abs(s.delta)
            for s in r.waterfall_steps
            if s.kind in ("cost", "deadhead", "fee")
        )
        self.assertEqual(rev_sum, r.gross_revenue)
        self.assertEqual(cost_sum, r.total_operating_cost)
        self.assertEqual(r.waterfall_steps[-1].end, r.net_operating_margin_usd)

    def test_solve_required_linehaul_cpm_and_pct(self) -> None:
        for preset_key, target_or in [("midwest_van", Decimal("90")), ("ca_tx_reefer", Decimal("92"))]:
            cfg = dict(LANE_PRESETS[preset_key])
            solved = solve_required_linehaul(cfg, target_or)
            cfg["linehaul_rate"] = solved["required_linehaul_usd"]
            check = simulate_freight_lane_margin(cfg)
            self.assertLessEqual(abs(check.operating_ratio_pct - target_or), Decimal("0.05"))

    def test_solve_max_deadhead_miles(self) -> None:
        solved = solve_max_deadhead_miles(LANE_PRESETS["midwest_van"], Decimal("90"))
        self.assertEqual(solved["incremental_cost_per_deadhead_mile"], Decimal("2.60"))
        cfg = dict(LANE_PRESETS["midwest_van"])
        cfg["deadhead_miles"] = solved["max_deadhead_miles"]
        at_max = simulate_freight_lane_margin(cfg)
        self.assertLessEqual(at_max.operating_ratio_pct, Decimal("90.02"))
        cfg["deadhead_miles"] = solved["max_deadhead_miles"] + Decimal("5")
        over_max = simulate_freight_lane_margin(cfg)
        self.assertGreater(over_max.operating_ratio_pct, Decimal("90"))
        with self.assertRaises(ValueError):
            solve_max_deadhead_miles(LANE_PRESETS["dedicated_brokerage"], Decimal("90"))

    def test_format_lane_sheet_and_cli_json(self) -> None:
        r = simulate_freight_lane_margin(LANE_PRESETS["midwest_van"])
        sheet = format_lane_sheet(r)
        self.assertIn("STRONG TOWER CONSULTING, LLC", sheet)
        self.assertIn("$2,228.98", sheet)
        self.assertIn(
            "https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator",
            sheet,
        )

        proc = subprocess.run(
            [sys.executable, "-m", "freight_lane_margin.engine", "--preset", "midwest_van", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["simulation"]["gross_revenue"], 2228.98)
        self.assertEqual(data["simulation"]["operating_ratio_pct"], 84.23)


if __name__ == "__main__":
    unittest.main(verbosity=2)
