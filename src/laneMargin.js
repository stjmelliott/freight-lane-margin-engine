/**
 * Freight Lane Margin, Deadhead & Accessorial Waterfall Engine (Zero Dependencies)
 *
 * Authored by Scott Elliott, Founder & Principal Systems Architect
 * Strong Tower Consulting, LLC (Forest City, Iowa — Operating since 2008)
 * Interactive Web Simulator: https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator
 * Consulting Practice:       https://strongtoweronline.com/
 *
 * License: MIT
 */

/**
 * Verified U.S. EIA Form EIA-888 Weekly Retail On-Highway Diesel Benchmarks
 * Week ending November 30, 2026 ($/gallon).
 */
export const EIA_NOV30_2026_BENCHMARKS = Object.freeze({
  asOf: "2026-11-30",
  source: "U.S. Energy Information Administration (Form EIA-888)",
  usAverage: 5.474,
  midwestPadd2: 5.388,
  gulfCoastPadd3: 5.104,
  california: 7.184,
});

export const EIA_NOV30_US_AVG = EIA_NOV30_2026_BENCHMARKS.usAverage;

/**
 * Four representative lane presets mirroring the Strong Tower Consulting
 * interactive web simulator.
 */
export const LANE_PRESETS = Object.freeze({
  midwest_van: Object.freeze({
    label: "Midwest Dry Van (620 mi)",
    mode: "carrier",
    loadedMiles: 620,
    deadheadMiles: 85,
    linehaulRate: 1680,
    fscMode: "eia_auto",
    eiaDieselPrice: EIA_NOV30_US_AVG,
    fscPegPrice: 1.25,
    fscMpg: 6.0,
    manualFscUsd: 436.48,
    detentionHours: 1.5,
    detentionRate: 75,
    layoverUsd: 0,
    tonuUsd: 0,
    lumperUsd: 0,
    stopOffUsd: 0,
    driverPayType: "cpm",
    driverPayValue: 0.68,
    truckCpm: 1.92,
    carrierBuyRate: 1850,
    factoringFeePct: 2.0,
  }),
  ca_tx_reefer: Object.freeze({
    label: "CA-to-TX Reefer (1,450 mi)",
    mode: "carrier",
    loadedMiles: 1450,
    deadheadMiles: 110,
    linehaulRate: 3950,
    fscMode: "eia_auto",
    eiaDieselPrice: EIA_NOV30_US_AVG,
    fscPegPrice: 1.25,
    fscMpg: 5.5,
    manualFscUsd: 1113.60,
    detentionHours: 2.0,
    detentionRate: 85,
    layoverUsd: 0,
    tonuUsd: 0,
    lumperUsd: 240,
    stopOffUsd: 125,
    driverPayType: "pct",
    driverPayValue: 28,
    truckCpm: 2.15,
    carrierBuyRate: 4650,
    factoringFeePct: 1.75,
  }),
  port_drayage: Object.freeze({
    label: "Port Drayage w/ Detention (95 mi)",
    mode: "carrier",
    loadedMiles: 95,
    deadheadMiles: 42,
    linehaulRate: 520,
    fscMode: "eia_auto",
    eiaDieselPrice: EIA_NOV30_US_AVG,
    fscPegPrice: 1.25,
    fscMpg: 5.0,
    manualFscUsd: 80.26,
    detentionHours: 3.5,
    detentionRate: 95,
    layoverUsd: 0,
    tonuUsd: 0,
    lumperUsd: 0,
    stopOffUsd: 75,
    driverPayType: "pct",
    driverPayValue: 30,
    truckCpm: 3.85,
    carrierBuyRate: 810,
    factoringFeePct: 2.5,
  }),
  dedicated_brokerage: Object.freeze({
    label: "Dedicated Brokerage (850 mi)",
    mode: "broker",
    loadedMiles: 850,
    deadheadMiles: 60,
    linehaulRate: 2380,
    fscMode: "eia_auto",
    eiaDieselPrice: EIA_NOV30_US_AVG,
    fscPegPrice: 1.25,
    fscMpg: 6.0,
    manualFscUsd: 598.40,
    detentionHours: 1.0,
    detentionRate: 75,
    layoverUsd: 0,
    tonuUsd: 0,
    lumperUsd: 150,
    stopOffUsd: 100,
    driverPayType: "cpm",
    driverPayValue: 0.68,
    truckCpm: 1.92,
    carrierBuyRate: 2680,
    factoringFeePct: 2.25,
  }),
});

/**
 * Deterministic half-up currency rounding to 2 decimal places (matches Decimal ROUND_HALF_UP).
 * @param {number} n
 * @returns {number}
 */
export function round2(n) {
  if (!Number.isFinite(n) || Object.is(n, -0)) return 0;
  const sign = n < 0 ? -1 : 1;
  const scaled = Math.abs(n) * 100;
  return (sign * Math.floor(scaled + 0.5 + 1e-12)) / 100;
}

/**
 * Deterministic half-up rounding to 4 decimal places.
 * @param {number} n
 * @returns {number}
 */
export function round4(n) {
  if (!Number.isFinite(n) || Object.is(n, -0)) return 0;
  const sign = n < 0 ? -1 : 1;
  const scaled = Math.abs(n) * 10000;
  return (sign * Math.floor(scaled + 0.5 + 1e-12)) / 10000;
}

/**
 * Clamp a numeric input into [min, max] with a safe fallback for NaN/null/undefined.
 * @param {unknown} value
 * @param {number} min
 * @param {number} max
 * @param {number} fallback
 * @returns {number}
 */
export function clampNum(value, min, max, fallback) {
  if (value === null || value === undefined || value === "") return fallback;
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  if (n < min) return min;
  if (n > max) return max;
  return n;
}

/**
 * Compute per-loaded-mile and total fuel surcharge using EIA Form EIA-888 peg-scale
 * indexing or a flat manual surcharge.
 *
 * @param {object} params
 * @param {number} params.loadedMiles
 * @param {"eia_auto"|"manual"} [params.fscMode="eia_auto"]
 * @param {number} [params.eiaDieselPrice=5.474]
 * @param {number} [params.fscPegPrice=1.25]
 * @param {number} [params.fscMpg=6.0]
 * @param {number} [params.manualFscUsd=0]
 * @returns {{ fscPerLoadedMile: number, fscRevenue: number }}
 */
export function calculateFuelSurcharge(params) {
  const loadedMiles = clampNum(params?.loadedMiles, 1, 10000, 620);
  const fscMode = params?.fscMode === "manual" ? "manual" : "eia_auto";
  const eiaDieselPrice = clampNum(params?.eiaDieselPrice, 0, 15, EIA_NOV30_US_AVG);
  const fscPegPrice = clampNum(params?.fscPegPrice, 0, 10, 1.25);
  const fscMpg = clampNum(params?.fscMpg, 1, 20, 6.0);
  const manualFscUsd = clampNum(params?.manualFscUsd, 0, 25000, 0);

  const rawPerMile =
    fscMode === "eia_auto"
      ? Math.max(0, eiaDieselPrice - fscPegPrice) / fscMpg
      : manualFscUsd / loadedMiles;

  const fscRevenue =
    fscMode === "eia_auto"
      ? round2(rawPerMile * loadedMiles)
      : round2(manualFscUsd);

  return {
    fscPerLoadedMile: round4(rawPerMile),
    fscRevenue,
  };
}

/**
 * Simulate Asset Carrier or Brokerage/3PL lane profitability, deadhead RPM drag,
 * EIA diesel FSC, accessorial capture sensitivity, QuickPay/factoring drag,
 * Carrier Operating Ratio (OR), and structured waterfall steps.
 *
 * @param {object} [raw]
 * @returns {object}
 */
export function simulateFreightLaneMargin(raw = {}) {
  const inp = raw && typeof raw === "object" ? raw : {};

  const mode = inp.mode === "broker" ? "broker" : "carrier";
  const loadedMiles = clampNum(inp.loadedMiles, 1, 10000, 620);
  const deadheadMiles = clampNum(inp.deadheadMiles, 0, 5000, 0);
  const totalMiles = loadedMiles + deadheadMiles;
  const deadheadPct = totalMiles > 0 ? (deadheadMiles / totalMiles) * 100 : 0;

  const linehaulRate = round2(clampNum(inp.linehaulRate, 0, 100000, 0));
  const fscMode = inp.fscMode === "manual" ? "manual" : "eia_auto";
  const eiaDieselPrice = clampNum(inp.eiaDieselPrice, 0, 15, EIA_NOV30_US_AVG);
  const fscPegPrice = clampNum(inp.fscPegPrice, 0, 10, 1.25);
  const fscMpg = clampNum(inp.fscMpg, 1, 20, 6.0);
  const manualFscUsd = round2(clampNum(inp.manualFscUsd, 0, 25000, 0));

  const { fscPerLoadedMile, fscRevenue } = calculateFuelSurcharge({
    loadedMiles,
    fscMode,
    eiaDieselPrice,
    fscPegPrice,
    fscMpg,
    manualFscUsd,
  });

  const detentionHours = clampNum(inp.detentionHours, 0, 72, 0);
  const detentionRate = clampNum(inp.detentionRate, 0, 500, 75);
  const detentionRevenue = round2(detentionHours * detentionRate);
  const layoverUsd = round2(clampNum(inp.layoverUsd, 0, 5000, 0));
  const tonuUsd = round2(clampNum(inp.tonuUsd, 0, 5000, 0));
  const lumperUsd = round2(clampNum(inp.lumperUsd, 0, 5000, 0));
  const stopOffUsd = round2(clampNum(inp.stopOffUsd, 0, 5000, 0));

  const accessorialRevenue = round2(
    detentionRevenue + layoverUsd + tonuUsd + lumperUsd + stopOffUsd
  );
  const grossRevenue = round2(linehaulRate + fscRevenue + accessorialRevenue);

  const driverPayType = inp.driverPayType === "pct" ? "pct" : "cpm";
  const driverPayValue = clampNum(
    inp.driverPayValue,
    0,
    driverPayType === "pct" ? 100 : 20,
    driverPayType === "pct" ? 28 : 0.68
  );
  const truckCpm = clampNum(inp.truckCpm, 0, 20, 1.92);
  const carrierBuyRate = round2(clampNum(inp.carrierBuyRate, 0, 100000, 0));
  const factoringFeePct = clampNum(inp.factoringFeePct, 0, 25, 0);

  let driverPayCost = 0;
  let loadedTruckCost = 0;
  let deadheadTruckCost = 0;
  let carrierBuyCost = 0;
  const financingCost = round2(grossRevenue * (factoringFeePct / 100));

  if (mode === "carrier") {
    driverPayCost =
      driverPayType === "pct"
        ? round2(grossRevenue * (driverPayValue / 100))
        : round2(driverPayValue * totalMiles);
    loadedTruckCost = round2(truckCpm * loadedMiles);
    deadheadTruckCost = round2(truckCpm * deadheadMiles);
  } else {
    carrierBuyCost = carrierBuyRate;
  }

  const totalOperatingCost =
    mode === "carrier"
      ? round2(driverPayCost + loadedTruckCost + deadheadTruckCost + financingCost)
      : round2(carrierBuyCost + financingCost);

  const netOperatingMarginUsd = round2(grossRevenue - totalOperatingCost);
  const netMarginPct =
    grossRevenue > 0 ? (netOperatingMarginUsd / grossRevenue) * 100 : 0;
  const operatingRatioPct =
    grossRevenue > 0 ? (totalOperatingCost / grossRevenue) * 100 : 0;

  const revPerLoadedMile = grossRevenue / loadedMiles;
  const revPerTotalMile = grossRevenue / totalMiles;
  const linehaulPerLoadedMile = linehaulRate / loadedMiles;
  const deadheadRpmDrag = revPerLoadedMile - revPerTotalMile;
  const breakevenPerLoadedMile = totalOperatingCost / loadedMiles;
  const costPerTotalMile = totalOperatingCost / totalMiles;
  const netPerLoadedMile = netOperatingMarginUsd / loadedMiles;
  const netPerTotalMile = netOperatingMarginUsd / totalMiles;

  // Sensitivity without billed accessorials (quantifies unbilled detention/accessorial leakage)
  const grossNoAcc = round2(linehaulRate + fscRevenue);
  const financingNoAcc = round2(grossNoAcc * (factoringFeePct / 100));
  const driverNoAcc =
    mode === "carrier" && driverPayType === "pct"
      ? round2(grossNoAcc * (driverPayValue / 100))
      : driverPayCost;
  const totalCostNoAcc =
    mode === "carrier"
      ? round2(driverNoAcc + loadedTruckCost + deadheadTruckCost + financingNoAcc)
      : round2(carrierBuyCost + financingNoAcc);
  const netMarginNoAccUsd = round2(grossNoAcc - totalCostNoAcc);
  const orNoAccPct = grossNoAcc > 0 ? (totalCostNoAcc / grossNoAcc) * 100 : 0;
  const accessorialNetContributionUsd = round2(
    netOperatingMarginUsd - netMarginNoAccUsd
  );

  // Ordered waterfall steps from Linehaul -> Gross Revenue -> Cost Deductions -> Net Margin
  const waterfallSteps = [];
  let running = 0;

  waterfallSteps.push({
    id: "linehaul",
    label: "Linehaul",
    kind: "rev",
    delta: linehaulRate,
    start: 0,
    end: round2(running + linehaulRate),
    note: "Base customer linehaul freight charge.",
  });
  running = round2(running + linehaulRate);

  waterfallSteps.push({
    id: "fsc",
    label: "Fuel (FSC)",
    kind: "rev",
    delta: fscRevenue,
    start: running,
    end: round2(running + fscRevenue),
    note:
      fscMode === "eia_auto"
        ? `Auto FSC at $${eiaDieselPrice.toFixed(3)}/gal less $${fscPegPrice.toFixed(2)} peg / ${fscMpg.toFixed(1)} MPG ($${fscPerLoadedMile.toFixed(3)}/loaded mi).`
        : "Flat manual fuel surcharge billed on the load.",
  });
  running = round2(running + fscRevenue);

  waterfallSteps.push({
    id: "accessorials",
    label: "Accessorials",
    kind: "acc",
    delta: accessorialRevenue,
    start: running,
    end: round2(running + accessorialRevenue),
    note: `Detention ($${detentionRevenue.toFixed(2)}), Layover ($${layoverUsd.toFixed(2)}), TONU ($${tonuUsd.toFixed(2)}), Lumper ($${lumperUsd.toFixed(2)}), Stop-Off ($${stopOffUsd.toFixed(2)}).`,
  });
  running = round2(running + accessorialRevenue);

  waterfallSteps.push({
    id: "gross",
    label: "Gross Rev",
    kind: "subtotal",
    delta: grossRevenue,
    start: 0,
    end: grossRevenue,
    note: "All-in billed invoice revenue across linehaul, fuel surcharge, and accessorials.",
  });

  if (mode === "carrier") {
    waterfallSteps.push({
      id: "driver",
      label: "Driver Pay",
      kind: "cost",
      delta: -driverPayCost,
      start: running,
      end: round2(running - driverPayCost),
      note:
        driverPayType === "pct"
          ? `${driverPayValue.toFixed(1)}% of gross load revenue.`
          : `$${driverPayValue.toFixed(2)}/mi across all ${totalMiles.toLocaleString("en-US")} dispatched miles.`,
    });
    running = round2(running - driverPayCost);

    waterfallSteps.push({
      id: "loaded_ops",
      label: "Loaded Ops",
      kind: "cost",
      delta: -loadedTruckCost,
      start: running,
      end: round2(running - loadedTruckCost),
      note: `Fixed and variable truck CPM ($${truckCpm.toFixed(2)}/mi) across ${loadedMiles.toLocaleString("en-US")} loaded miles.`,
    });
    running = round2(running - loadedTruckCost);

    waterfallSteps.push({
      id: "deadhead_burn",
      label: "Deadhead",
      kind: "deadhead",
      delta: -deadheadTruckCost,
      start: running,
      end: round2(running - deadheadTruckCost),
      note: `Unpaid truck operating cost ($${truckCpm.toFixed(2)}/mi) burned on ${deadheadMiles.toLocaleString("en-US")} empty deadhead miles.`,
    });
    running = round2(running - deadheadTruckCost);
  } else {
    waterfallSteps.push({
      id: "carrier_buy",
      label: "Carrier Buy",
      kind: "cost",
      delta: -carrierBuyCost,
      start: running,
      end: round2(running - carrierBuyCost),
      note: "All-in carrier buy rate paid to hauling motor carrier.",
    });
    running = round2(running - carrierBuyCost);
  }

  waterfallSteps.push({
    id: "financing",
    label: "QuickPay",
    kind: "fee",
    delta: -financingCost,
    start: running,
    end: round2(running - financingCost),
    note: `${factoringFeePct.toFixed(2)}% QuickPay or factoring fee applied to gross invoice revenue.`,
  });
  running = round2(running - financingCost);

  waterfallSteps.push({
    id: "net",
    label: "Net Margin",
    kind: netOperatingMarginUsd >= 0 ? "net_pos" : "net_neg",
    delta: netOperatingMarginUsd,
    start: 0,
    end: netOperatingMarginUsd,
    note: `${mode === "carrier" ? "Carrier Operating Ratio" : "Brokerage Cost Ratio"}: ${operatingRatioPct.toFixed(1)}%.`,
  });

  let healthBand = "Healthy Margin";
  let healthClass = "good";
  if (netOperatingMarginUsd < 0) {
    healthBand = "Operating Loss";
    healthClass = "loss";
  } else if (netMarginPct < (mode === "carrier" ? 8 : 12)) {
    healthBand = "Tight Margin";
    healthClass = "warn";
  }

  return {
    inputs: {
      mode,
      loadedMiles,
      deadheadMiles,
      linehaulRate,
      fscMode,
      eiaDieselPrice,
      fscPegPrice,
      fscMpg,
      manualFscUsd,
      detentionHours,
      detentionRate,
      layoverUsd,
      tonuUsd,
      lumperUsd,
      stopOffUsd,
      driverPayType,
      driverPayValue,
      truckCpm,
      carrierBuyRate,
      factoringFeePct,
    },
    totalMiles,
    deadheadPct: round2(deadheadPct),
    fscPerLoadedMile,
    fscRevenue,
    detentionRevenue,
    accessorialRevenue,
    grossRevenue,
    driverPayCost,
    loadedTruckCost,
    deadheadTruckCost,
    carrierBuyCost,
    financingCost,
    totalOperatingCost,
    netOperatingMarginUsd,
    netMarginPct: round2(netMarginPct),
    operatingRatioPct: round2(operatingRatioPct),
    revPerLoadedMile: round2(revPerLoadedMile),
    revPerTotalMile: round2(revPerTotalMile),
    linehaulPerLoadedMile: round2(linehaulPerLoadedMile),
    deadheadRpmDrag: round2(deadheadRpmDrag),
    breakevenPerLoadedMile: round2(breakevenPerLoadedMile),
    costPerTotalMile: round2(costPerTotalMile),
    netPerLoadedMile: round2(netPerLoadedMile),
    netPerTotalMile: round2(netPerTotalMile),
    netMarginNoAccUsd,
    orNoAccPct: round2(orNoAccPct),
    accessorialNetContributionUsd,
    healthBand,
    healthClass,
    waterfallSteps,
  };
}

/**
 * Solve the minimum base Linehaul Rate ($) required to achieve a target
 * Operating Ratio (default 100.0% = exact break-even; e.g., 90.0% = 10% net margin),
 * holding miles, FSC, accessorials, driver pay structure, truck CPM / carrier buy,
 * and factoring percentage constant.
 *
 * @param {object} raw
 * @param {number} [targetOrPct=100]
 * @returns {{
 *   targetOrPct: number,
 *   requiredGrossRevenue: number,
 *   requiredLinehaulUsd: number,
 *   requiredLinehaulPerLoadedMile: number,
 *   linehaulDeltaUsd: number
 * }}
 */
export function solveRequiredLinehaul(raw, targetOrPct = 100) {
  const base = simulateFreightLaneMargin(raw);
  const inp = base.inputs;
  const targetRatio = clampNum(targetOrPct, 1, 200, 100) / 100;

  // Variable cost share of gross revenue (factoring + pct driver pay if applicable)
  const varPctOfGross =
    inp.factoringFeePct / 100 +
    (inp.mode === "carrier" && inp.driverPayType === "pct"
      ? inp.driverPayValue / 100
      : 0);

  if (targetRatio <= varPctOfGross) {
    throw new RangeError(
      `Target OR (${(targetRatio * 100).toFixed(2)}%) cannot be <= variable revenue-share cost (${(varPctOfGross * 100).toFixed(2)}%).`
    );
  }

  // Non-gross-linked fixed/mileage costs
  const fixedLoadCost =
    inp.mode === "carrier"
      ? round2(
          base.loadedTruckCost +
            base.deadheadTruckCost +
            (inp.driverPayType === "cpm" ? base.driverPayCost : 0)
        )
      : base.carrierBuyCost;

  // Solve: (fixedLoadCost + varPctOfGross * G) / G = targetRatio  =>  G = fixedLoadCost / (targetRatio - varPctOfGross)
  const requiredGrossRevenue = round2(fixedLoadCost / (targetRatio - varPctOfGross));
  const nonLinehaulRev = round2(base.fscRevenue + base.accessorialRevenue);
  const requiredLinehaulUsd = round2(Math.max(0, requiredGrossRevenue - nonLinehaulRev));
  const requiredLinehaulPerLoadedMile = round2(requiredLinehaulUsd / inp.loadedMiles);
  const linehaulDeltaUsd = round2(requiredLinehaulUsd - inp.linehaulRate);

  return {
    targetOrPct: round2(targetRatio * 100),
    requiredGrossRevenue,
    requiredLinehaulUsd,
    requiredLinehaulPerLoadedMile,
    linehaulDeltaUsd,
  };
}

/**
 * Solve the maximum deadhead miles an Asset Carrier can absorb before exceeding
 * a target Operating Ratio (default 100.0% = break-even), holding revenue and
 * operating rates constant.
 *
 * @param {object} raw
 * @param {number} [targetOrPct=100]
 * @returns {{
 *   targetOrPct: number,
 *   incrementalCostPerDeadheadMile: number,
 *   maxDeadheadMiles: number,
 *   remainingDeadheadHeadroomMiles: number,
 *   maxDeadheadPct: number
 * }}
 */
export function solveMaxDeadheadMiles(raw, targetOrPct = 100) {
  const base = simulateFreightLaneMargin(raw);
  const inp = base.inputs;
  if (inp.mode !== "carrier") {
    throw new Error("solveMaxDeadheadMiles applies to Asset Carrier mode only.");
  }

  const targetRatio = clampNum(targetOrPct, 1, 200, 100) / 100;
  const maxAllowedCost = base.grossRevenue * targetRatio;

  const incrementalPerDhMile =
    inp.truckCpm + (inp.driverPayType === "cpm" ? inp.driverPayValue : 0);

  if (incrementalPerDhMile <= 0) {
    throw new RangeError("Incremental cost per deadhead mile must be > 0.");
  }

  const zeroDhCost =
    base.loadedTruckCost +
    base.financingCost +
    (inp.driverPayType === "pct"
      ? base.driverPayCost
      : round2(inp.driverPayValue * inp.loadedMiles));

  const maxDeadheadMiles = Math.max(
    0,
    Math.floor(((maxAllowedCost - zeroDhCost) / incrementalPerDhMile) * 100) / 100
  );
  const maxDhRounded = round2(maxDeadheadMiles);
  const totalAtMax = inp.loadedMiles + maxDhRounded;
  const maxDeadheadPct = totalAtMax > 0 ? round2((maxDhRounded / totalAtMax) * 100) : 0;

  return {
    targetOrPct: round2(targetRatio * 100),
    incrementalCostPerDeadheadMile: round2(incrementalPerDhMile),
    maxDeadheadMiles: maxDhRounded,
    remainingDeadheadHeadroomMiles: round2(maxDhRounded - inp.deadheadMiles),
    maxDeadheadPct,
  };
}

function fmtUsd(n) {
  const sign = n < 0 ? "-" : "";
  return `${sign}$${Math.abs(n).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

/**
 * Render a clean plain-text Freight Lane Margin & Accessorial Sheet.
 * @param {object} model Output from simulateFreightLaneMargin()
 * @returns {string}
 */
export function formatLaneSheet(model) {
  const m = model;
  const lines = [
    "STRONG TOWER CONSULTING, LLC - FREIGHT LANE MARGIN & ACCESSORIAL SHEET",
    "======================================================================",
    `Operating Mode:         ${m.inputs.mode === "carrier" ? "Asset Carrier" : "Freight Brokerage / 3PL"}`,
    `Loaded Miles:           ${m.inputs.loadedMiles.toLocaleString("en-US")} mi`,
    `Deadhead Miles:         ${m.inputs.deadheadMiles.toLocaleString("en-US")} mi (${m.deadheadPct.toFixed(1)}% deadhead)`,
    `Total Dispatched Miles: ${m.totalMiles.toLocaleString("en-US")} mi`,
    "",
    "REVENUE WATERFALL",
    `  Linehaul Rate:        ${fmtUsd(m.inputs.linehaulRate)} (${fmtUsd(m.linehaulPerLoadedMile)}/loaded mi)`,
    `  Fuel Surcharge (FSC): ${fmtUsd(m.fscRevenue)} ${
      m.inputs.fscMode === "eia_auto"
        ? `[EIA $${m.inputs.eiaDieselPrice.toFixed(3)}/gal, $${m.inputs.fscPegPrice.toFixed(2)} peg, ${m.inputs.fscMpg.toFixed(1)} MPG = $${m.fscPerLoadedMile.toFixed(3)}/loaded mi]`
        : "[Manual Flat]"
    }`,
    `  Accessorials Total:   ${fmtUsd(m.accessorialRevenue)} (Detention ${fmtUsd(m.detentionRevenue)}, Layover ${fmtUsd(m.inputs.layoverUsd)}, TONU ${fmtUsd(m.inputs.tonuUsd)}, Lumper ${fmtUsd(m.inputs.lumperUsd)}, Stop-Off ${fmtUsd(m.inputs.stopOffUsd)})`,
    `  GROSS LOAD REVENUE:   ${fmtUsd(m.grossRevenue)}`,
    `  All-In Rev / Loaded:  ${fmtUsd(m.revPerLoadedMile)}/mi`,
    `  All-In Rev / Total:   ${fmtUsd(m.revPerTotalMile)}/mi (Deadhead drag: -${fmtUsd(m.deadheadRpmDrag)}/mi)`,
    "",
    "COST DEDUCTIONS",
  ];

  if (m.inputs.mode === "carrier") {
    lines.push(
      `  Driver Pay:           -${fmtUsd(m.driverPayCost)} (${
        m.inputs.driverPayType === "pct"
          ? `${m.inputs.driverPayValue}% of gross`
          : `$${m.inputs.driverPayValue.toFixed(2)}/total mi`
      })`
    );
    lines.push(
      `  Loaded Truck Ops:     -${fmtUsd(m.loadedTruckCost)} ($${m.inputs.truckCpm.toFixed(2)}/mi x ${m.inputs.loadedMiles} mi)`
    );
    lines.push(
      `  Deadhead Burn:        -${fmtUsd(m.deadheadTruckCost)} ($${m.inputs.truckCpm.toFixed(2)}/mi x ${m.inputs.deadheadMiles} mi)`
    );
  } else {
    lines.push(`  Carrier Buy Rate:     -${fmtUsd(m.carrierBuyCost)}`);
  }

  lines.push(
    `  QuickPay / Factoring: -${fmtUsd(m.financingCost)} (${m.inputs.factoringFeePct.toFixed(2)}%)`
  );
  lines.push(
    `  TOTAL LOAD COST:      -${fmtUsd(m.totalOperatingCost)} (Breakeven: ${fmtUsd(m.breakevenPerLoadedMile)}/loaded mi)`
  );
  lines.push("");
  lines.push("PROFITABILITY SUMMARY");
  lines.push(
    `  Net Operating Margin: ${fmtUsd(m.netOperatingMarginUsd)} (${m.netMarginPct.toFixed(1)}%) [${m.healthBand}]`
  );
  lines.push(
    `  Net Margin / Loaded:  ${fmtUsd(m.netPerLoadedMile)}/mi | Net Margin / Total: ${fmtUsd(m.netPerTotalMile)}/mi`
  );
  lines.push(
    `  ${m.inputs.mode === "carrier" ? "Carrier Operating Ratio (OR): " : "Brokerage Cost Ratio:         "}${m.operatingRatioPct.toFixed(1)}%`
  );
  if (m.accessorialRevenue > 0) {
    lines.push(
      `  Without Accessorials: Net Margin ${fmtUsd(m.netMarginNoAccUsd)} (OR ${m.orNoAccPct.toFixed(1)}%)`
    );
  }
  lines.push("");
  lines.push(
    "Interactive Web Simulator: https://strongtoweronline.com/calculators/freight-lane-margin-accessorial-simulator"
  );
  lines.push("Strong Tower Consulting, LLC | Forest City, IA | https://strongtoweronline.com/");

  return lines.join("\n");
}
