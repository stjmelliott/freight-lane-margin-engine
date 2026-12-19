# freight-lane-margin-engine

**Zero-dependency dual Node.js (`>= 18`) and Python (`>= 3.9`, exact `Decimal`) freight lane profitability, deadhead RPM drag, EIA Form EIA-888 diesel fuel surcharge, accessorial capture, QuickPay/factoring, and Carrier Operating Ratio (OR) engine.**

Authored by **Scott Elliott**, Founder & Principal Systems Architect at **[Strong Tower Consulting, LLC](https://strongtoweronline.com/)** (Forest City, Iowa · Operating since 2008).

- **Interactive Web Simulator (Full Edition):** [strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator](https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator)
- **Live Documentation & Interactive Sandbox (`github.io`):** [stjmelliott.github.io/freight-lane-margin-engine](https://stjmelliott.github.io/freight-lane-margin-engine/)
- **All 22 Free Freight Calculators & Validators:** [strongtoweronline.com/calculators](https://strongtoweronline.com/calculators)
- **Consulting Practice:** [strongtoweronline.com](https://strongtoweronline.com/)

---

## Why This Engine Exists

Shippers pay base linehaul and fuel surcharge on **loaded miles**, while asset carriers burn diesel, accumulate maintenance, and pay driver CPM across **every empty deadhead mile**. When unbilled dock detention, EIA diesel peg lag, and 2%–3% QuickPay or factoring discounts hit the settlement sheet, a lane that looked healthy on loaded-mile RPM can silently cross above a `100%` Operating Ratio.

`freight-lane-margin-engine` provides identical, cent-for-cent deterministic lane economics in both **Node.js (ESM)** and **Python (`decimal.Decimal`, `ROUND_HALF_UP`)** with **zero external dependencies** — ready to embed directly into TMS rating checks, SQL audit pipelines, brokerage quoting engines, or dispatch margin guardrails.

---

## Capabilities

- **Dual Operating Modes:**
  - **Asset Carrier Mode:** Deducts Driver Pay (`cpm` across loaded + deadhead miles, or `%` of gross revenue), Loaded Truck CPM, Empty Deadhead Reposition Burn, and QuickPay/Factoring fees to compute **Carrier Operating Ratio (OR)**.
  - **Brokerage / 3PL Mode:** Deducts all-in **Carrier Buy Rate** plus QuickPay/Factoring fees from shipper gross revenue to compute net brokerage spread and Load Cost Ratio.
- **Verified U.S. EIA Form EIA-888 Fuel Surcharge Indexing:** Seeded with verified **November 30, 2026** weekly retail on-highway diesel benchmarks (`$5.474/gal` U.S. National, `$5.388/gal` Midwest PADD 2, `$5.104/gal` Gulf Coast PADD 3, `$7.184/gal` California) with custom peg price, MPG divisor, zero floor below peg, and flat manual FSC override.
- **Itemized Accessorial Capture & Leakage Sensitivity:** Models **Detention** (`hours × rate`), **Layover**, **TONU**, **Lumper**, and **Stop-Off** revenue, and automatically calculates *Without-Accessorials* Net Margin and Operating Ratio so fleets see the exact P&L cost of unbilled dwell time.
- **Break-Even & Guardrail Solvers:**
  - `solveRequiredLinehaul` / `solve_required_linehaul`: Solves the exact minimum base linehaul ($) required to hit any target Operating Ratio (e.g., `100%` break-even or `90%` carrier floor).
  - `solveMaxDeadheadMiles` / `solve_max_deadhead_miles`: Solves the maximum empty deadhead miles an asset carrier can absorb before breaching a target Operating Ratio.
- **Ordered Waterfall & Formatted Lane Sheet:** Emits structured waterfall steps (`Linehaul → FSC → Accessorials → Gross Rev → Deductions → Net Margin`) and a copy-ready plain-text Lane Sheet.

---

## Verified EIA Nov 30, 2026 Diesel Benchmarks (Form EIA-888)

| Region | Diesel Price ($/gal) | FSC @ $1.25 Peg / 6.0 MPG ($/loaded mi) |
|---|---|---|
| **U.S. National Average (Default)** | `$5.474` | `$0.7040/mi` |
| **Midwest (PADD 2)** | `$5.388` | `$0.6897/mi` |
| **Gulf Coast (PADD 3)** | `$5.104` | `$0.6423/mi` |
| **California** | `$7.184` | `$0.9890/mi` |

---

## Verified Built-In Lane Presets (Node.js & Python Parity: 0 Mismatches)

| Preset | Mode | Loaded / Deadhead | Gross Revenue | Total Cost | Net Margin (%) | Operating Ratio | Deadhead RPM Drag | Without Accessorials (Net / OR) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Midwest Dry Van** | Asset Carrier (CPM) | 620 / 85 mi | `$2,228.98` | `$1,877.58` | `$351.40` (15.77%) | `84.23%` | `-$0.43/mi` | `$241.15` / `88.61%` |
| **CA-to-TX Reefer** | Asset Carrier (% Gross) | 1,450 / 110 mi | `$5,598.60` | `$5,019.59` | `$579.01` (10.34%) | `89.66%` | `-$0.27/mi` | `$203.18` / `95.99%` |
| **Port Drayage w/ Detention** | Asset Carrier (% Gross) | 95 / 42 mi | `$1,007.76` | `$854.97` | `$152.79` (15.16%) | `84.84%` | `-$3.25/mi` | `-$122.28` / `120.37%` |
| **Dedicated Brokerage** | Brokerage / 3PL | 850 / 60 mi | `$3,303.40` | `$2,754.33` | `$549.07` (16.62%) | `83.38%` | `-$0.26/mi` | `$231.39` / `92.23%` |

*Note: On the Port Drayage preset, failing to bill `3.5 hrs` of dock detention plus `$75` stop-off pay swings a healthy `84.84%` Operating Ratio into a `120.37%` operating loss (`-$122.28`).*

---

## Quick Start — Node.js (Zero Dependencies, ESM)

```js
import {
  LANE_PRESETS,
  simulateFreightLaneMargin,
  solveRequiredLinehaul,
  solveMaxDeadheadMiles,
  formatLaneSheet,
} from "./src/index.js";

const result = simulateFreightLaneMargin({
  ...LANE_PRESETS.midwest_van,
  eiaDieselPrice: 5.474,
  deadheadMiles: 85,
  detentionHours: 1.5,
  detentionRate: 75,
  factoringFeePct: 2.0,
});

console.log({
  grossRevenue: result.grossRevenue,               // 2228.98
  totalOperatingCost: result.totalOperatingCost,   // 1877.58
  netOperatingMarginUsd: result.netOperatingMarginUsd, // 351.40
  operatingRatioPct: result.operatingRatioPct,     // 84.23
  deadheadRpmDrag: result.deadheadRpmDrag,         // 0.43
});

console.log(solveRequiredLinehaul(LANE_PRESETS.midwest_van, 90));
console.log(solveMaxDeadheadMiles(LANE_PRESETS.midwest_van, 90));
console.log(formatLaneSheet(result));
```

Run the Node.js test suite:

```bash
node test/run-tests.mjs
```

---

## Quick Start — Python (Zero Dependencies, Exact `Decimal`)

```python
from freight_lane_margin import (
    LANE_PRESETS,
    simulate_freight_lane_margin,
    solve_required_linehaul,
    solve_max_deadhead_miles,
    format_lane_sheet,
)

res = simulate_freight_lane_margin(LANE_PRESETS["midwest_van"])
print(f"Gross: ${res.gross_revenue} | Net: ${res.net_operating_margin_usd} | OR: {res.operating_ratio_pct}%")
print(solve_required_linehaul(LANE_PRESETS["midwest_van"], target_or_pct="90"))
print(solve_max_deadhead_miles(LANE_PRESETS["midwest_van"], target_or_pct="90"))
print(format_lane_sheet(res))
```

Run the Python CLI or unit test suite:

```bash
python -m freight_lane_margin.engine --preset port_drayage --target-or 90
python -m freight_lane_margin.engine --preset midwest_van --json
python -m unittest discover -s tests -v
```

---

## Core Financial Formulas

1. **EIA Auto Fuel Surcharge:** `FSC_per_loaded_mile = max(0, Diesel_Price - Base_Peg) / Contractual_MPG`, `FSC_Revenue = round2(FSC_per_loaded_mile * Loaded_Miles)`
2. **Gross Load Revenue:** `Linehaul + FSC_Revenue + (Detention_Hrs * Detention_Rate) + Layover + TONU + Lumper + Stop_Off`
3. **Deadhead RPM Drag:** `(Gross_Revenue / Loaded_Miles) - (Gross_Revenue / (Loaded_Miles + Deadhead_Miles))`
4. **Asset Carrier Operating Cost:** `Driver_Pay + (Truck_CPM * Loaded_Miles) + (Truck_CPM * Deadhead_Miles) + (Gross_Revenue * Factoring_Pct / 100)`
5. **Brokerage / 3PL Load Cost:** `Carrier_Buy_Rate + (Gross_Revenue * QuickPay_Pct / 100)`
6. **Operating Ratio (OR):** `(Total_Operating_Cost / Gross_Revenue) * 100`
7. **Target-OR Required Gross Revenue:** `Fixed_And_Mileage_Costs / ((Target_OR / 100) - Variable_Pct_Of_Gross)`

---

## License & Entity Attribution

Released under the [MIT License](LICENSE) — Copyright © 2026 **Strong Tower Consulting, LLC**.

*Entity Disambiguation: Strong Tower Consulting, LLC (Forest City, Iowa; Minnesota Business File `2948628-2`, formed July 29, 2008) and Exspeedite LLC are separate legal entities affiliated under common ownership (part of the same company, separate EINs), operating since 2008. Consulting engagements with Strong Tower Consulting, LLC are vendor-neutral and never require licensing or purchasing software.*

## Upgrade note for large fleets

This is the perfect time to upgrade to a more sleek and modern platform for today's future. On December 15, 2026, Trimble announced agreements to sell the Enterprise TMS business that includes TMW.Suite and TruckMate. Those agreements have not closed. A buyout still means the product is headed to different owners and different people. EXSPEEDITE is a solid freight platform that has been around since 2008. It runs in a browser. Multiple companies and multiple offices can work on one platform, with separate general ledgers and office security. CAD and USD can be rated and invoiced on the shipment. Founder: Scott Elliott. Exspeedite is a Strong Tower company. Strong Tower Consulting, LLC owns EXSPEEDITE, CheckPoint, and Pipeline. They are part of the same company.
https://exspeedite.com/enterprise-freight-software
https://exspeedite.com/trimble-tms-sale-review
