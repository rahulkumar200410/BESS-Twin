// Parity: thermally coupled CC-CV charge and duty-cycle life, browser engine vs bess_platform.py (same calibration).
const path = require("path"), {execFileSync} = require("child_process");
const B = require("./engine.js");
require("./calibration_in_force.js")(B);
const ROOT = path.join(__dirname, "..");
const RB = {cell: "Molicel P28A", NS: 4, NP: 5, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"};
const designs = {"R-B": RB, "R-C": Object.assign({}, RB, {busbar: "Ni"}), "R-B air": Object.assign({}, RB, {cooling: "air"}), "4S4P": Object.assign({}, RB, {NP: 4})};
const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(ROOT)})
import bess_platform as b
D = json.loads(sys.argv[1]); out = {}
for n, cfg in D.items():
    d = b.build(cfg)
    for T in (25.0, 40.0):
        for cr in (1.0, 2.0):
            r = b.charge_cccv(d, cr, T); r.pop("curve"); r.pop("rule"); out[f"{n}|chg|{T}|{cr}"] = r
            r = b.charge_cccv(d, cr, T, soc0=0.0, i_end=0.25); r.pop("curve"); r.pop("rule"); out[f"{n}|chgv|{T}|{cr}"] = r
        for eol in (False, True):
            L = b.duty_cycle_life(cfg, None, T, 1.0, eol); out[f"{n}|life|{T}|{eol}"] = {k: v for k, v in L.items() if k != "band"}
print(json.dumps(out))`;
const P = JSON.parse(execFileSync("python3", ["-c", py, JSON.stringify(designs)], {maxBuffer: 1 << 26}).toString());
let n = 0, bad = 0, worst = 0;
function cmp(key, a, b) {
  for (const k in a) {
    const x = a[k], y = b[k];
    if (typeof x === "number" && typeof y === "number") {
      n++; const rel = Math.abs(x - y) / Math.max(1e-9, Math.abs(x), Math.abs(y)); worst = Math.max(worst, rel);
      if (rel > 2e-3) { bad++; console.log("MISMATCH", key, k, x, y); }
    } else if (typeof x === "boolean" || typeof x === "string" || x === null) {
      n++; if (x !== y) { bad++; console.log("MISMATCH", key, k, x, y); }
    }
  }
}
for (const name in designs) {
  const d = B.build(designs[name]);
  for (const T of [25.0, 40.0]) {
    for (const cr of [1.0, 2.0]) { const r = B.chargeCCCV(d, cr, T); delete r.curve; delete r.rule; cmp(`${name}|chg|${T}|${cr}`, P[`${name}|chg|${T.toFixed(1)}|${cr.toFixed(1)}`], r); }
    for (const cr of [1.0, 2.0]) { const r = B.chargeCCCV(d, cr, T, {soc0: 0.0, i_end: 0.25}); delete r.curve; delete r.rule; cmp(`${name}|chgv|${T}|${cr}`, P[`${name}|chgv|${T.toFixed(1)}|${cr.toFixed(1)}`], r); }
    for (const eol of [false, true]) {
      const L = B.dutyCycleLife(designs[name], undefined, T, 1.0, eol); delete L.band; delete L.mission_curve; delete L.charge_curve;
      cmp(`${name}|life|${T}|${eol}`, P[`${name}|life|${T.toFixed(1)}|${eol ? "True" : "False"}`], L);
    }
  }
}
console.log(`charge + life parity: ${n} comparisons, largest relative difference ${worst.toExponential(2)}, mismatches ${bad}`);
process.exit(bad ? 1 : 0);
