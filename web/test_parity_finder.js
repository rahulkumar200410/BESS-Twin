// Parity for the selected-condition finder, the four new/aged cases and both what-if actions:
// the browser engine (targetFinder, conditionRun, whatIfCurrent, whatIfCoolant) against results_scenarios.json from
// scenario_study.py (Python). Exit status 1 on any mismatch beyond tolerance.
//     node web/test_parity_finder.js
const path = require("path"), fs = require("fs");
const B = require("./engine.js");
const CAL = require("./calibration_in_force.js")(B);   // same calibration as bess_platform.py on import
const J = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "results_scenarios.json"), "utf8"));
const RB = {cell: "Molicel P28A", NS: 4, NP: 5, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"};
let n = 0, bad = [];
const num = (name, a, b, tol = 0.011) => { n++; if (!(Math.abs(a - b) <= tol)) bad.push(`${name}: js ${a} vs py ${b}`); };
const eq = (name, a, b) => { n++; if (JSON.stringify(a) !== JSON.stringify(b)) bad.push(`${name}: js ${JSON.stringify(a)} vs py ${JSON.stringify(b)}`); };
for (const [key, py] of Object.entries(J.finder)) {
  const f = B.targetFinder({NS: 4, NP: [3, 4, 5, 6]}, B.DEFAULT_MISSION, Object.assign({}, B.DEFAULT_REQ), py.ambient_C, py.required_headroom_C, py.battery);
  eq(key + " counts", [f.n, f.nBudget, f.nHardOk, f.nBoth, f.nComplete, f.nQual],
     [py.searched, py.within_budget, py.no_hard_failure_excluding_budget, py.within_budget_and_no_hard_failure, py.complete_the_mission, py.meet_every_selected_target]);
  const jp = f.winner || f.nearest, pp = py.qualifying_design || py.closest_design;
  eq(key + " pick", jp.label, pp.label); num(key + " pick peak", jp.peak, pp.peak, 1e-6); eq(key + " pick outcome", jp.outcome_text, pp.outcome_text);
}
for (const py of J.rb_four_cases) {
  const r = B.conditionRun(RB, null, py.ambient_C, py.battery), o = B.missionOutcome(r, null, 60);
  num(`four ${py.battery} ${py.ambient_C} t`, r.t, py.runtime_s); num(`four ${py.battery} ${py.ambient_C} Wh`, r.Wh, py.energy_Wh);
  num(`four ${py.battery} ${py.ambient_C} peak`, r.Thot_max, py.hottest_cell_peak_C); eq(`four ${py.battery} ${py.ambient_C} outcome`, o.text, py.outcome_text);
}
for (const age of ["new", "eol"]) {
  const w = J.what_if[age], c = B.whatIfCurrent(RB, null, null, 40, age), k = B.whatIfCoolant(RB, null, null, 40, age);
  num(age + " current scale", c.k, w.reduce_current.current_scale, 1e-9);
  const kc = w.keep_full_current_improve_cooling;
  eq(age + " coolant supported", !!k.supported, kc.supported_solution);
  if (kc.supported_solution) num(age + " coolant offset", k.s, kc.required_coolant_above_ambient_K, 0.001);
  else num(age + " coolant extrapolation", k.extrapolated_s, kc.unsupported_extrapolation_K, 0.001);
}
const ck = J.new_cell_derate_applied_to_aged_40C, r = B.conditionRun(RB, null, 40, "eol", ck.current_scale_from_new_cells);
num("new-cell derate on aged cells, runtime", r.t, ck.run.runtime_s);
console.log(`finder / scenario parity: ${n} comparisons, ${bad.length} mismatches · calibration ${CAL || "none (pre-bench)"}`);
if (bad.length) { console.log(bad.join("\n")); process.exit(1); }
