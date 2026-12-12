// Parity test: the dashboard engine (engine.js) against bess_platform.py, design by design.
//   node web/test_parity.js        (run from the repository folder; needs python3 on the path)
const { execFileSync } = require("child_process");
const path = require("path");
const B = require("./engine.js");
const CAL = require("./calibration_in_force.js")(B);   // same calibration as bess_platform.py on import

const root = path.resolve(__dirname, "..");
const designs = Object.assign({}, B.REFERENCE, {
  "P42A 4S4P liquid": {cell:"Molicel P42A", NS:4, NP:4, busbar:"CuNi", cooling:"liquid", bal:"active"},
  "30Q 4S5P liquid":  {cell:"Samsung 30Q",  NS:4, NP:5, busbar:"CuNi", cooling:"liquid", bal:"active"},
  "P28A 6S3P air":    {cell:"Molicel P28A", NS:6, NP:3, busbar:"Ni",   cooling:"air",    bal:"passive"},
});
const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
designs = json.loads(sys.stdin.read())
print(json.dumps({n: bp.evaluate(n, c) for n, c in designs.items()}, default=lambda o: None))`;
const pyRes = JSON.parse(execFileSync("python3", ["-c", py], {input: JSON.stringify(designs), maxBuffer: 1 << 28}).toString());

const fields = [
  ["mission25.t"], ["mission25.Wh"], ["mission25.Thot_max"], ["mission40.t"], ["mission40.Wh"], ["mission40.Thot_max"],
  ["mission25_eol.t"], ["mission25_eol.Wh"], ["peak25.t"], ["derate40"], ["derate40_3K"], ["imax25"], ["imax40"],
  ["bom.mass_module"], ["bom.inr_module"], ["geom.volume_L"], ["current_factor"], ["charge1c.hours"], ["charge1c_hot.Thot_end"],
];
const get = (o, p) => p.split(".").reduce((a, k) => a[k], o);
let worst = 0, n = 0, verdictMismatch = 0;
for (const [name, cfg] of Object.entries(designs)) {
  const js = B.evaluate(cfg), p = pyRes[name];
  for (const [f] of fields) {
    const a = get(js, f), b = get(p, f);
    const tol = f === "geom.volume_L" ? 1e-3 : 1e-6;   // the Python file rounds volume to 1 mL
    const err = Math.abs(a - b) / Math.max(1, Math.abs(b));
    n++; worst = Math.max(worst, err);
    if (err > tol) console.log(`MISMATCH ${name} ${f}: js ${a} py ${b}`);
  }
  const jl = js.verdicts.map(v => v[0] + "=" + v[2]).join(" "), pl = p.verdicts.map(v => v[0] + "=" + v[2]).join(" ");
  if (jl !== pl) { verdictMismatch++; console.log(`VERDICT MISMATCH ${name}\n js ${jl}\n py ${pl}`); }
}
// uncertainty propagation and design search must give the same answers too
const RB = B.REFERENCE["R-B 4S5P low-loss"];
const pyX = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
cfg = json.loads(sys.stdin.read())
u = bp.uncertainty(cfg, n=60)
s = bp.design_search()
print(json.dumps(dict(u={k: v for k, v in u.items() if k.startswith("p_") or k.startswith("T")}, s=dict(n=s["n"], n_pass=s["n_pass"], n_clean=s["n_clean"], front=[[x["inr"], x["mass"], x["margin40"]] for x in s["front"]]))))`],
  {input: JSON.stringify(RB), maxBuffer: 1 << 28}).toString());
const ju = B.uncertainty(RB, 60), js_s = B.designSearch();
for (const k of ["p_R3", "p_R4", "p_R4_margin", "p_R5", "p_R11", "p_all"]) {
  n++; const err = Math.abs(ju[k] - pyX.u[k]); worst = Math.max(worst, err); if (err > 1e-9) console.log(`MISMATCH uncertainty ${k}: js ${ju[k]} py ${pyX.u[k]}`); }
for (const k of ["p_R3_ci95", "p_R4_ci95", "p_R4_margin_ci95", "p_R5_ci95", "p_R11_ci95", "p_all_ci95"]) {
  for (let i = 0; i < 2; i++) { n++; const err = Math.abs(ju[k][i] - pyX.u[k][i]); worst = Math.max(worst, err);
    if (err > 1e-9) console.log(`MISMATCH ${k}[${i}]: js ${ju[k][i]} py ${pyX.u[k][i]}`); } }
for (const k of ["T40_p5_p50_p95", "T25_p5_p50_p95"]) ju[k].forEach((v, i) => { n++; const err = Math.abs(v - pyX.u[k][i]) / Math.abs(v); worst = Math.max(worst, err); if (err > 1e-6) console.log(`MISMATCH ${k}[${i}]`); });
const sameSearch = js_s.n === pyX.s.n && js_s.n_pass === pyX.s.n_pass && js_s.n_clean === pyX.s.n_clean &&
  JSON.stringify(js_s.front.map(x => [x.inr, x.mass, +x.margin40.toFixed(6)])) === JSON.stringify(pyX.s.front.map(x => [x[0], x[1], +x[2].toFixed(6)]));
if (!sameSearch) { verdictMismatch++; console.log("SEARCH MISMATCH", js_s.n, js_s.n_pass, js_s.n_clean, pyX.s); }
console.log(`uncertainty (60 samples) and design search (${js_s.n} designs, ${js_s.n_pass} pass, ${js_s.n_clean} clean) ${sameSearch ? "identical" : "DIFFER"}`);

const pyCycles = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
print(json.dumps({c: bp.cycles_to_retention(c, 0.80) for c in bp.SEARCH_CELLS}))`]).toString());
for (const c of B.SEARCH_CELLS) {   // the LFP cell is compared in test_parity_lfp.js
  n++; const err = Math.abs(B.cyclesToRetention(c, 0.80) - pyCycles[c]);
  worst = Math.max(worst, err);
  if (err > 1e-6) console.log(`MISMATCH cycles_to_retention ${c}: js ${B.cyclesToRetention(c, 0.80)} py ${pyCycles[c]}`);
}

const pyHolm = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
designs = {
  "v2 pick": dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="active"),
  "R-C": dict(cell="Molicel P28A", NS=4, NP=5, busbar="Ni", cooling="liquid", bal="passive", bms="lowloss"),
  "R-B": dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"),
}
u = {name: bp.uncertainty(cfg, n=300, seed=7) for name, cfg in designs.items()}
print(json.dumps(bp.compare_designs_holm(u, "p_R4")))`]).toString());
const holmDesigns = {
  "v2 pick": {cell:"Molicel P28A", NS:4, NP:4, busbar:"CuNi", cooling:"liquid", bal:"active"},
  "R-C":     {cell:"Molicel P28A", NS:4, NP:5, busbar:"Ni",   cooling:"liquid", bal:"passive", bms:"lowloss"},
  "R-B":     {cell:"Molicel P28A", NS:4, NP:5, busbar:"CuNi", cooling:"liquid", bal:"passive", bms:"lowloss"},
};
const uJs = {}; for (const [nm, cfg] of Object.entries(holmDesigns)) uJs[nm] = B.uncertainty(cfg, 300, 7);
const jsHolm = B.compareDesignsHolm(uJs, "p_R4");
// erf is a closed-form series in Python (math.erf) vs. an Abramowitz&Stegun approximation in JS
// (~1.5e-7 max error), so this comparison uses a looser tolerance than the bit-exact checks above.
for (let i = 0; i < jsHolm.length; i++) {
  n++; const err = Math.abs(jsHolm[i].p_holm - pyHolm[i].p_holm);
  if (err > 1e-4) { worst = Math.max(worst, err); console.log(`MISMATCH holm[${i}] p_holm: js ${jsHolm[i].p_holm} py ${pyHolm[i].p_holm}`); }
  if (jsHolm[i].significant_holm !== pyHolm[i].significant_holm) { verdictMismatch++; console.log(`MISMATCH holm[${i}] significance`); }
}

// AI co-pilot: the same 16 active-learning picks, temperatures and supplier spec in both engines
const pyAi = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
r = bp.ai_copilot(dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"))
print(json.dumps(dict(h=[[x["x"][0], x["x"][1], x["T40"]] for x in r["history"]], spec=r["supplier_spec"], lml=r["lml"], lim=r["max_sink_offset_at_nominal_cooling"])))`]).toString());
const jsAi = B.aiCopilot(B.REFERENCE["R-B 4S5P low-loss"]);
let aiBad = 0;
jsAi.history.forEach((h, i) => { for (let k = 0; k < 3; k++) { const a = k < 2 ? h.x[k] : h.T40, b = pyAi.h[i][k]; n++;
  const err = Math.abs(a - b) / Math.max(1, Math.abs(b)); worst = Math.max(worst, err); if (err > 1e-6) { aiBad++; console.log(`MISMATCH ai history ${i}.${k}: js ${a} py ${b}`); } } });
jsAi.supplier_spec.forEach((r, i) => { n++; const b = pyAi.spec[i].min_cool_scale; if ((r.min_cool_scale === null) !== (b === null) || (b !== null && Math.abs(r.min_cool_scale - b) > 1e-9)) { aiBad++; console.log(`MISMATCH ai spec ${i}`); } });
n++; if (Math.abs(jsAi.lml - pyAi.lml) > 1e-6 * Math.abs(pyAi.lml)) { aiBad++; console.log("MISMATCH ai lml", jsAi.lml, pyAi.lml); }
n++; if (jsAi.max_sink_offset_at_nominal_cooling !== pyAi.lim) { aiBad++; console.log("MISMATCH ai limit"); }
if (aiBad) verdictMismatch++;
console.log(`AI co-pilot: ${jsAi.n_physics_runs} physics runs, active-learning path ${aiBad ? "DIFFERS" : "identical"} in both engines`);

// India climate check and BPAN-ready passport: every city row and every passport field must agree
for (const name of ["R-B 4S5P low-loss", "Option 2b", "Baseline"]) {
  const cfg = name.startsWith("R-B") ? {cell:"Molicel P28A", NS:4, NP:5, busbar:"CuNi", cooling:"liquid", bal:"passive", bms:"lowloss"} : B.REFERENCE[name];
  const pyC = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
cfg = json.loads(sys.stdin.read())
print(json.dumps(dict(rows=bp.climate_check(cfg), pp=bp.passport(cfg))))`], {input: JSON.stringify(cfg)}).toString());
  const jsRows = B.climateCheck(cfg);
  jsRows.forEach((r, i) => { const q = pyC.rows[i];
    for (const k of ["Thot", "margin_K", "t", "Wh", "k3", "charge_Thot"]) { n++; const err = Math.abs(r[k] - q[k]) / Math.max(1, Math.abs(q[k]));
      worst = Math.max(worst, err); if (err > 1e-6 && Math.abs(r[k] - q[k]) > 0.011) console.log(`MISMATCH climate ${name} ${r.city} ${r.scenario} ${k}: js ${r[k]} py ${q[k]}`); }
    if (r.level !== q.level || r.charge_ok !== q.charge_ok) { verdictMismatch++; console.log(`VERDICT MISMATCH climate ${name} ${r.city} ${r.scenario}`); } });
  const flat = (o, p = "") => Object.entries(o).flatMap(([k, v]) => v && typeof v === "object" && !Array.isArray(v) ? flat(v, p + k + ".") : [[p + k, JSON.stringify(v)]]);
  const a = Object.fromEntries(flat(B.passport(cfg))), b = Object.fromEntries(flat(pyC.pp));
  for (const k of Object.keys(b)) { n++; if (a[k] !== b[k]) { verdictMismatch++; console.log(`MISMATCH passport ${name} ${k}: js ${a[k]} py ${b[k]}`); } }
}
console.log("India climate check + passport: 3 designs x 17 cities x 2 scenarios compared");

// Round 9: AIS-156 readiness rows and FEM-bounded cooling must agree
for (const name of ["R-B 4S5P low-loss", "Option 2", "Baseline"]) {
  const cfg = name.startsWith("R-B") ? {cell:"Molicel P28A", NS:4, NP:5, busbar:"CuNi", cooling:"liquid", bal:"passive", bms:"lowloss"} : B.REFERENCE[name];
  const py9 = JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, ${JSON.stringify(root)})
import bess_platform as bp
cfg = json.loads(sys.stdin.read())
print(json.dumps(dict(a=bp.ais156_readiness(cfg), f=bp.fem_bounded(cfg))))`], {input: JSON.stringify(cfg)}).toString());
  const ja = B.ais156Readiness(cfg), jf = B.femBounded(cfg);
  ja.rows.forEach((r, i) => { n++; const q = py9.a.rows[i]; if (r.status !== q.status || r.item !== q.item) { verdictMismatch++; console.log(`MISMATCH ais156 ${name} ${r.id}: js ${r.status} py ${q.status}`); }
    if (r.evidence !== q.evidence) console.log(`note ais156 text ${name} ${r.id}: js "${r.evidence}" py "${q.evidence}"`); });
  n++; if (Math.abs(ja.sensor_offset_K - py9.a.sensor_offset_K) > 0.011) console.log(`MISMATCH sensor offset ${name}`);
  if ((jf === null) !== (py9.f === null)) { verdictMismatch++; console.log(`MISMATCH femBounded null ${name}`); }
  else if (jf) jf.forEach((r, i) => { const q = py9.f[i]; for (const k of ["Thot", "k3", "t"]) { n++; const err = Math.abs(r[k] - q[k]) / Math.max(1, Math.abs(q[k])); worst = Math.max(worst, err);
      if (err > 1e-6 && Math.abs(r[k] - q[k]) > 0.011) console.log(`MISMATCH femBounded ${name} ${r.case} ${k}: js ${r[k]} py ${q[k]}`); }
    if (r.level !== q.level) { verdictMismatch++; console.log(`VERDICT MISMATCH femBounded ${name} ${r.case}`); } });
}
console.log("AIS-156 readiness + FEM-bounded cooling: 3 designs compared");

n++; { const err = Math.abs(B.thermalRunawayMargin(58.2) - (131.0 - 58.2)); worst = Math.max(worst, err);
  if (err > 1e-9) console.log("MISMATCH thermalRunawayMargin"); }

console.log(`${Object.keys(designs).length} designs, ${n} numeric comparisons, largest relative difference ${worst.toExponential(2)}, verdict mismatches ${verdictMismatch} · calibration ${CAL || "none (pre-bench)"}`);
process.exit(worst > 1e-3 || verdictMismatch ? 1 : 0);
