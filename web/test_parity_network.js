// Parity: the browser per-cell network (engine.js cellNetwork) against thermal_network_study.network_run in Python.
// Same design, same seeded draws, same steps; run from the repository root: node web/test_parity_network.js
const {execFileSync} = require("child_process"), path = require("path");
const ROOT = path.join(__dirname, ".."), B = require("./engine.js");
require("./calibration_in_force.js")(B);
const cases = [
  {name: "R-B 40 C, no spread", cfg: "RB", amb: 40, opt: {spread: false}},
  {name: "R-B 40 C, seed 7", cfg: "RB", amb: 40, opt: {seed: 7}},
  {name: "R-B 40 C, seed 7, end of life", cfg: "RB", amb: 40, opt: {seed: 7, eol: true}},
  {name: "R-C 25 C, seed 3", cfg: "RC", amb: 25, opt: {seed: 3}},
  {name: "R-B 40 C, seed 7, G_cc 0.3", cfg: "RB", amb: 40, opt: {seed: 7, G_cc: 0.3}}];
const CFG = {RB: {cell: "Molicel P28A", NS: 4, NP: 5, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"},
             RC: {cell: "Molicel P28A", NS: 4, NP: 5, busbar: "Ni", cooling: "liquid", bal: "passive", bms: "lowloss"}};
const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(ROOT)})
import bess_platform as bp, thermal_network_study as tn
CFG = json.loads(sys.argv[1]); cases = json.loads(sys.argv[2]); out = []
for c in cases:
    d = bp.build(CFG[c["cfg"]]); o = c["opt"]
    if o.get("spread") is False: Rc, Ri = [d["cell"]["R25"]] * d["N"], [d["ric"]] * d["N"]
    else: Rc, Ri = tn.draws(d, 1, o["seed"])[0]
    r = tn.network_run(d, float(c["amb"]), Rc, Ri, G_cc=o.get("G_cc", 0.1), eol=o.get("eol", False))
    out.append([r["t"], r["Thot_max"], r["Tavg_max"], r["hot_cell"], r["reason"], round(r["Wh"], 2)])
print(json.dumps(out))`;
const ref = JSON.parse(execFileSync("python3", ["-c", py, JSON.stringify(CFG), JSON.stringify(cases)], {cwd: ROOT}).toString());
let bad = 0, n = 0;
cases.forEach((c, i) => {
  const r = B.cellNetwork(B.build(CFG[c.cfg]), c.amb, c.opt), js = [r.t, r.Thot_max, r.Tavg_max, r.hot_cell, r.reason, r.Wh];
  js.forEach((v, j) => { n++; const p = ref[i][j], ok = typeof v === "number" ? Math.abs(v - p) <= 1e-6 + 1e-4 * Math.abs(p) : v === p; if (!ok) { bad++; console.log(`MISMATCH ${c.name} [${j}]: js ${v} py ${p}`); } });
  console.log(`${c.name.padEnd(34)} t ${r.t} s · hottest ${r.Thot_max} °C (cell ${r.hot_cell + 1}) · average ${r.Tavg_max} °C · ${r.reason}`);
});
console.log(`per-cell network parity: ${n} values, ${bad} mismatches (calibration: ${B.CALIB_SOURCE || "none"})`);
process.exit(bad ? 1 : 0);
