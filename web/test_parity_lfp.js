// Python vs browser engine on the LFP cell (A123 ANR26650M1B): every number of a full evaluation of two LFP
// designs (48 V home backup 15S18P air; 4S5P drone-size liquid) plus the cell's cycle-life planning number.
// Kept separate from test_parity.js so the published 1,003-value suite stays exactly as it was.
const {execFileSync} = require("child_process");
const path = require("path");
const B = require("./engine.js");
const CAL = require("./calibration_in_force.js")(B);   // same calibration as bess_platform.py on import
const root = path.resolve(__dirname, "..");
const DESIGNS = {
  "LFP backup 15S18P air": [{cell: "A123 ANR26650M1B", NS: 15, NP: 18, busbar: "CuNi", cooling: "air", bal: "passive", bms: "standard"}, {burst: 20, base: 20, burst_s: 10, period_s: 60}],
  "LFP 4S5P liquid":       [{cell: "A123 ANR26650M1B", NS: 4, NP: 5, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"}, null],
};
const py = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
D = json.loads(${JSON.stringify(JSON.stringify(DESIGNS))})
out = {}
for k, (cfg, m) in D.items():
    r = bp.evaluate(k, cfg, m)
    out[k] = dict(m25=[r["mission25"][x] for x in ("t", "Wh", "Thot_max")], m40=[r["mission40"][x] for x in ("t", "Wh", "Thot_max")],
                  eol=[r["mission25_eol"][x] for x in ("t", "Wh", "Thot_max")], derate=r["derate40_3K"], chg=[r["charge1c"]["hours"], r["charge1c_hot"]["Thot_end"]],
                  bom=[r["bom"]["mass_module"], r["bom"]["inr_module"]], vol=r["geom"]["volume_L"], verdicts=[v[2] for v in r["verdicts"]])
out["cycles"] = bp.cycles_to_retention("A123 ANR26650M1B", 0.80)
print(json.dumps(out))`]).toString());
let n = 0, worst = 0, mism = 0;
const cmp = (a, b, what) => { n++; const e = Math.abs(a - b) / Math.max(1e-9, Math.abs(b)); worst = Math.max(worst, e); if (e > 1e-3) console.log("MISMATCH", what, a, b); };
for (const k in DESIGNS) {
  const [cfg, m] = DESIGNS[k], r = B.evaluate(cfg, m || undefined), p = py[k];
  ["t", "Wh", "Thot_max"].forEach((x, i) => { cmp(r.mission25[x], p.m25[i], k + " m25 " + x); cmp(r.mission40[x], p.m40[i], k + " m40 " + x); cmp(r.mission25_eol[x], p.eol[i], k + " eol " + x); });
  cmp(r.derate40_3K, p.derate, k + " derate"); cmp(r.charge1c.hours, p.chg[0], k + " charge h"); cmp(r.charge1c_hot.Thot_end, p.chg[1], k + " charge T");
  cmp(r.bom.mass_module, p.bom[0], k + " mass"); cmp(r.bom.inr_module, p.bom[1], k + " cost"); cmp(r.geom.volume_L, p.vol, k + " volume");
  const vj = r.verdicts.map(v => v[2]); if (JSON.stringify(vj) !== JSON.stringify(p.verdicts)) { mism++; console.log("VERDICT MISMATCH", k, vj, p.verdicts); }
}
cmp(B.cyclesToRetention("A123 ANR26650M1B", 0.80), py.cycles, "LFP cycles");
console.log(`LFP parity: ${Object.keys(DESIGNS).length} designs, ${n} numeric comparisons, largest relative difference ${worst.toExponential(2)}, verdict mismatches ${mism} · calibration ${CAL || "none (pre-bench)"}`);
process.exit(mism || worst > 1e-3 ? 1 : 0);
