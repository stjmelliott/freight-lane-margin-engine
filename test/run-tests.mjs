import assert from "node:assert/strict";
import {
  EIA_NOV30_2026_BENCHMARKS,
  EIA_NOV30_US_AVG,
  LANE_PRESETS,
  calculateFuelSurcharge,
  formatLaneSheet,
  round2,
  simulateFreightLaneMargin,
  solveMaxDeadheadMiles,
  solveRequiredLinehaul,
} from "../src/index.js";

let passed = 0;

function test(name, fn) {
  fn();
  passed += 1;
  console.log(`PASS: ${name}`);
}

test("EIA Nov 30, 2026 Form EIA-888 benchmarks match verified values", () => {
  assert.equal(EIA_NOV30_US_AVG, 5.474);
  assert.equal(EIA_NOV30_2026_BENCHMARKS.usAverage, 5.474);
  assert.equal(EIA_NOV30_2026_BENCHMARKS.midwestPadd2, 5.388);
  assert.equal(EIA_NOV30_2026_BENCHMARKS.gulfCoastPadd3, 5.104);
  assert.equal(EIA_NOV30_2026_BENCHMARKS.california, 7.184);
});

test("EIA Auto FSC formula: ($5.474 - $1.25) / 6.0 MPG * 620 mi = $436.48", () => {
  const fsc = calculateFuelSurcharge({
    loadedMiles: 620,
    fscMode: "eia_auto",
    eiaDieselPrice: 5.474,
    fscPegPrice: 1.25,
    fscMpg: 6.0,
  });
  assert.equal(fsc.fscPerLoadedMile, 0.704);
  assert.equal(fsc.fscRevenue, 436.48);
});

test("EIA Auto FSC floors at $0 when diesel price is below peg", () => {
  const fsc = calculateFuelSurcharge({
    loadedMiles: 500,
    fscMode: "eia_auto",
    eiaDieselPrice: 1.1,
    fscPegPrice: 1.25,
    fscMpg: 6.0,
  });
  assert.equal(fsc.fscPerLoadedMile, 0);
  assert.equal(fsc.fscRevenue, 0);
});

test("Manual FSC overrides EIA calculation accurately", () => {
  const fsc = calculateFuelSurcharge({
    loadedMiles: 400,
    fscMode: "manual",
    manualFscUsd: 300,
  });
  assert.equal(fsc.fscPerLoadedMile, 0.75);
  assert.equal(fsc.fscRevenue, 300);
});

test("Preset 1: Midwest Dry Van (620 mi, Asset Carrier CPM) exact P&L & OR", () => {
  const r = simulateFreightLaneMargin(LANE_PRESETS.midwest_van);
  assert.equal(r.totalMiles, 705);
  assert.equal(r.deadheadPct, 12.06);
  assert.equal(r.fscRevenue, 436.48);
  assert.equal(r.detentionRevenue, 112.5);
  assert.equal(r.accessorialRevenue, 112.5);
  assert.equal(r.grossRevenue, 2228.98);
  assert.equal(r.driverPayCost, 479.4);
  assert.equal(r.loadedTruckCost, 1190.4);
  assert.equal(r.deadheadTruckCost, 163.2);
  assert.equal(r.financingCost, 44.58);
  assert.equal(r.totalOperatingCost, 1877.58);
  assert.equal(r.netOperatingMarginUsd, 351.4);
  assert.equal(r.netMarginPct, 15.77);
  assert.equal(r.operatingRatioPct, 84.23);
  assert.equal(r.revPerLoadedMile, 3.6);
  assert.equal(r.revPerTotalMile, 3.16);
  assert.equal(r.deadheadRpmDrag, 0.43);
  assert.equal(r.breakevenPerLoadedMile, 3.03);
  assert.equal(r.healthBand, "Healthy Margin");
  assert.equal(r.netMarginNoAccUsd, 241.15);
  assert.equal(r.orNoAccPct, 88.61);
  assert.equal(r.accessorialNetContributionUsd, 110.25);
});

test("Preset 2: CA-to-TX Reefer (1,450 mi, Asset Carrier % of Gross) exact P&L", () => {
  const r = simulateFreightLaneMargin(LANE_PRESETS.ca_tx_reefer);
  assert.equal(r.totalMiles, 1560);
  assert.equal(r.fscPerLoadedMile, 0.768);
  assert.equal(r.fscRevenue, 1113.6);
  assert.equal(r.detentionRevenue, 170.0);
  assert.equal(r.accessorialRevenue, 535.0);
  assert.equal(r.grossRevenue, 5598.6);
  assert.equal(r.driverPayCost, 1567.61);
  assert.equal(r.loadedTruckCost, 3117.5);
  assert.equal(r.deadheadTruckCost, 236.5);
  assert.equal(r.financingCost, 97.98);
  assert.equal(r.totalOperatingCost, 5019.59);
  assert.equal(r.netOperatingMarginUsd, 579.01);
  assert.equal(r.operatingRatioPct, 89.66);
  assert.equal(r.healthBand, "Healthy Margin");
});

test("Preset 3: Port Drayage w/ Detention (95 mi) shows severe OR impact without detention", () => {
  const r = simulateFreightLaneMargin(LANE_PRESETS.port_drayage);
  assert.equal(r.totalMiles, 137);
  assert.equal(r.fscRevenue, 80.26);
  assert.equal(r.detentionRevenue, 332.5);
  assert.equal(r.accessorialRevenue, 407.5);
  assert.equal(r.grossRevenue, 1007.76);
  assert.equal(r.netOperatingMarginUsd, 152.79);
  assert.equal(r.operatingRatioPct, 84.84);
  assert.equal(r.healthBand, "Healthy Margin");
  // Without billed accessorials, drayage turns into an operating loss!
  assert.ok(r.netMarginNoAccUsd < 0);
  assert.ok(r.orNoAccPct > 100);
});

test("Preset 4: Dedicated Brokerage / 3PL (850 mi) deducts Carrier Buy + QuickPay only", () => {
  const r = simulateFreightLaneMargin(LANE_PRESETS.dedicated_brokerage);
  assert.equal(r.inputs.mode, "broker");
  assert.equal(r.driverPayCost, 0);
  assert.equal(r.loadedTruckCost, 0);
  assert.equal(r.deadheadTruckCost, 0);
  assert.equal(r.carrierBuyCost, 2680);
  assert.equal(r.fscRevenue, 598.4);
  assert.equal(r.accessorialRevenue, 325);
  assert.equal(r.grossRevenue, 3303.4);
  assert.equal(r.financingCost, 74.33);
  assert.equal(r.totalOperatingCost, 2754.33);
  assert.equal(r.netOperatingMarginUsd, 549.07);
  assert.equal(r.netMarginPct, 16.62);
  assert.equal(r.operatingRatioPct, 83.38);
  assert.equal(r.healthBand, "Healthy Margin");
});

test("All five accessorial types (Detention, Layover, TONU, Lumper, Stop-Off) sum exactly", () => {
  const r = simulateFreightLaneMargin({
    mode: "carrier",
    loadedMiles: 300,
    deadheadMiles: 30,
    linehaulRate: 900,
    fscMode: "manual",
    manualFscUsd: 150,
    detentionHours: 2.5,
    detentionRate: 80,
    layoverUsd: 250,
    tonuUsd: 175,
    lumperUsd: 140,
    stopOffUsd: 100,
    driverPayType: "cpm",
    driverPayValue: 0.65,
    truckCpm: 1.8,
    factoringFeePct: 2.5,
  });
  assert.equal(r.detentionRevenue, 200);
  assert.equal(r.accessorialRevenue, 865);
  assert.equal(r.grossRevenue, 1915);
  assert.equal(r.financingCost, 47.88);
});

test("Waterfall accounting identity holds across both Asset Carrier and Brokerage modes", () => {
  for (const key of Object.keys(LANE_PRESETS)) {
    const r = simulateFreightLaneMargin(LANE_PRESETS[key]);
    const revSteps = r.waterfallSteps.filter((s) => s.kind === "rev" || s.kind === "acc");
    const costSteps = r.waterfallSteps.filter(
      (s) => s.kind === "cost" || s.kind === "deadhead" || s.kind === "fee"
    );
    const sumRev = round2(revSteps.reduce((acc, s) => acc + s.delta, 0));
    const sumCost = round2(costSteps.reduce((acc, s) => acc + Math.abs(s.delta), 0));
    assert.equal(sumRev, r.grossRevenue, `${key} revenue waterfall mismatch`);
    assert.equal(sumCost, r.totalOperatingCost, `${key} cost waterfall mismatch`);
    const finalStep = r.waterfallSteps[r.waterfallSteps.length - 1];
    assert.equal(finalStep.id, "net");
    assert.equal(finalStep.end, r.netOperatingMarginUsd);
  }
});

test("Health band thresholds classify Operating Loss and Tight Margin correctly", () => {
  const loss = simulateFreightLaneMargin({
    ...LANE_PRESETS.midwest_van,
    linehaulRate: 1100,
    detentionHours: 0,
  });
  assert.ok(loss.netOperatingMarginUsd < 0);
  assert.equal(loss.healthBand, "Operating Loss");
  assert.equal(loss.healthClass, "loss");

  const tightBroker = simulateFreightLaneMargin({
    ...LANE_PRESETS.dedicated_brokerage,
    carrierBuyRate: 2950,
  });
  assert.ok(tightBroker.netOperatingMarginUsd > 0 && tightBroker.netMarginPct < 12);
  assert.equal(tightBroker.healthBand, "Tight Margin");
  assert.equal(tightBroker.healthClass, "warn");
});

test("solveRequiredLinehaul achieves target OR within <= 0.05 percentage points", () => {
  const target = 90;
  const solved = solveRequiredLinehaul(LANE_PRESETS.midwest_van, target);
  const check = simulateFreightLaneMargin({
    ...LANE_PRESETS.midwest_van,
    linehaulRate: solved.requiredLinehaulUsd,
  });
  assert.ok(
    Math.abs(check.operatingRatioPct - target) <= 0.05,
    `Expected OR ~${target}%, got ${check.operatingRatioPct}%`
  );

  // Also test pct driver pay mode
  const solvedPct = solveRequiredLinehaul(LANE_PRESETS.ca_tx_reefer, 92);
  const checkPct = simulateFreightLaneMargin({
    ...LANE_PRESETS.ca_tx_reefer,
    linehaulRate: solvedPct.requiredLinehaulUsd,
  });
  assert.ok(
    Math.abs(checkPct.operatingRatioPct - 92) <= 0.05,
    `Expected OR ~92%, got ${checkPct.operatingRatioPct}%`
  );
});

test("solveMaxDeadheadMiles accurately caps carrier deadhead at target OR", () => {
  const solved = solveMaxDeadheadMiles(LANE_PRESETS.midwest_van, 90);
  assert.equal(solved.incrementalCostPerDeadheadMile, 2.6);
  const atMax = simulateFreightLaneMargin({
    ...LANE_PRESETS.midwest_van,
    deadheadMiles: solved.maxDeadheadMiles,
  });
  assert.ok(
    atMax.operatingRatioPct <= 90.02,
    `Expected OR <= 90.02% at max deadhead, got ${atMax.operatingRatioPct}%`
  );
  const overMax = simulateFreightLaneMargin({
    ...LANE_PRESETS.midwest_van,
    deadheadMiles: solved.maxDeadheadMiles + 5,
  });
  assert.ok(overMax.operatingRatioPct > 90);

  assert.throws(() => solveMaxDeadheadMiles(LANE_PRESETS.dedicated_brokerage, 90));
});

test("formatLaneSheet emits key Strong Tower Consulting attribution and metrics", () => {
  const r = simulateFreightLaneMargin(LANE_PRESETS.midwest_van);
  const text = formatLaneSheet(r);
  assert.match(text, /STRONG TOWER CONSULTING, LLC/);
  assert.match(text, /\$2,228\.98/);
  assert.match(text, /84\.2%/);
  assert.match(
    text,
    /https:\/\/strongtoweronline\.com\/calculators\/freight-lane-margin-accessorial-simulator/
  );
});

console.log(`\nALL ${passed} NODE.JS UNIT TESTS PASSED.`);
