// Parity for the Round-2 final decision features: horizons, finder counts by horizon, current range, coolant crossing,
// R-C vs R-B delta, smallest-change search, cost scope and scenario IDs. Browser engine against results_decision.json
// (decision_study.py, Python). Exit status 1 on any mismatch beyond tolerance.
//     node web/test_parity_decision.js
const path = require("path"), fs = require("fs");
const B = require("./engine.js");
const CAL = require("./calibration_in_force.js")(B);   // same calibration as bess_platform.py on import
const J = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "results_decision.json"), "utf8"));
const RB = {cell: "Molicel P28A", NS: 4, NP: 5, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"}, RC = Object.assign({}, RB, {busbar: "Ni"});
const REQ = Object.assign({}, B.DEFAULT_REQ);
let n = 0; const bad = [];
const num = (name, a, b, tol = 1e-5) => { n++; if (!(Math.abs(a - b) <= tol || (a === null && b === null))) bad.push(`${name}: js ${a} vs py ${b}`); };
const eq = (name, a, b) => { n++; if (JSON.stringify(a) !== JSON.stringify(b)) bad.push(`${name}: js ${JSON.stringify(a)} vs py ${JSON.stringify(b)}`); };
for (const [key, py] of Object.entries(J.horizons_RB_40C)) {
  const [age, h] = key.split("_"), v = B.horizonVerdict(RB, null, REQ, 40, age, B.MARGIN_K, 1, h);
  for (const f of ["t", "Wh", "peak", "headroom", "Vmin"]) num(`${key} ${f}`, v[f], py[f]);
  num(`${key} t_peak`, v.t_peak, py.t_peak, 1e-9); eq(`${key} code/limiting/text`, [v.code, v.limiting, v.text], [py.code, py.limiting, py.text]);
}
for (const [key, py] of Object.entries(J.finder_counts_by_horizon)) {
  const [age, h] = key.split("_"), f = B.targetFinder({NS: 4, NP: [3, 4, 5, 6]}, B.DEFAULT_MISSION, REQ, 40, B.MARGIN_K, age, h), p = f.winner || f.nearest;
  eq(`${key} counts`, [f.n, f.nBudget, f.nHardOk, f.nBoth, f.nComplete, f.nQual],
     [py.searched, py.within_budget, py.no_hard_failure_excluding_budget, py.within_budget_and_no_hard_failure, py.complete_the_mission, py.meet_every_selected_target]);
  eq(`${key} pick`, [p.label, p.outcome], [py.pick, py.pick_outcome]); num(`${key} pick headroom`, p.head, py.pick_headroom);
}
for (const [key, py] of Object.entries(J.current_range_RB_40C)) {
  const [age, h] = key.split("_"), r = B.currentRange(RB, null, REQ, 40, age, B.MARGIN_K, h);
  eq(`${key} intervals`, r.intervals.map(i => [i.lo, i.lo_binding, i.hi, i.hi_binding]), py.intervals.map(i => [i.lo, i.lo_binding, i.hi, i.hi_binding]));
  for (const [lab, pp] of Object.entries(py.compare)) {
    const p = r.points.find(x => Math.abs(x.k - pp.k) < 1e-9);
    num(`${key} ${lab} Wh`, p.Wh, pp.Wh); num(`${key} ${lab} peak`, p.peak, pp.peak); eq(`${key} ${lab} ok/limiting`, [p.ok, p.limiting], [pp.ok, pp.limiting]);
  }
}
for (const [key, py] of Object.entries(J.assumption_crossing_RB_40C)) {
  const [age, h] = key.split("_"), a = B.assumptionCrossing(RB, null, REQ, 40, age, B.MARGIN_K, {horizon: h});
  eq(`${key} status`, a.status, py.status); eq(`${key} n crossings`, a.crossings.length, py.crossings.length);
  a.crossings.forEach((c, i) => num(`${key} crossing ${i}`, c.offset_K, py.crossings[i], 1e-5)); num(`${key} dpeak`, a.dpeak_doffset, py.dpeak_doffset);
}
{ const py = J.break_my_design_RC_to_RB, d = B.designDelta(RC, RB, null, REQ, 40, "new", B.MARGIN_K);
  eq("delta changed/cost/mass", [d.changed, d.d_inr, d.d_inr_system, d.d_mass_g, d.verdict_changed], [py.changed, py.d_inr, py.d_inr_system, py.d_mass_g, py.verdict_changed]);
  num("delta peak", d.d_peak, py.d_peak); eq("delta status changes", d.status_changes, py.status_changes); }
const scCases = {nominal_no_solution: [RB, 3, {}], feasible_RC_head_1_5: [RC, 1.5, {}], locked_busbar_RC_head_1_5: [RC, 1.5, {locks: ["busbar"]}], cap_500_RC_head_1_5: [RC, 1.5, {maxExtra: 500}]};
for (const [key, [cfg, head, o]] of Object.entries(scCases)) {
  const s = B.smallestChange(cfg, null, REQ, 40, "new", head, o), py = J.smallest_change[key];
  const lab = x => x && [x.label, x.extra_inr, x.outcome, x.limiting];
  eq(`${key} anchor_meets/searched/singles_checked`, [s.anchor_meets, s.searched, s.singles_checked], [py.anchor_meets, py.searched, py.singles_checked]);
  eq(`${key} singles`, s.singles.map(lab), py.singles.map(lab)); eq(`${key} least cost`, lab(s.least_cost), lab(py.least_cost));
  eq(`${key} nearest`, s.nearest.map(lab), py.nearest.map(lab));
  eq(`${key} revised k`, s.revised_mission && s.revised_mission.k, py.revised_mission && py.revised_mission.k);
}
eq("cost scope", JSON.parse(JSON.stringify(B.costScope(RB))), J.cost_scope_RB);
const nom = {product: "drone", cfg: RB, mission: B.DEFAULT_MISSION, req: REQ, amb: 40, age: "new", horizon: "endurance", k: 1, head: 3, scope: "module"};
eq("scenario canonical", B.scenarioCanonical(nom), J.scenario_ids.nominal_canonical);
eq("scenario id nominal", B.scenarioId(nom), J.scenario_ids.nominal);
eq("scenario id aged", B.scenarioId(Object.assign({}, nom, {age: "eol", horizon: "task", k: 0.8})), J.scenario_ids.aged_task_80pct);
// two named verdicts and the qualification rule (selected mission vs fixed requirements)
{ const reg = Object.assign({}, nom, {cfg: {cell: "Molicel P28A", NS: 4, NP: 4, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"}, req: Object.assign({}, REQ, {R5_s: 400, R5_Wh: 80}), amb: 25, horizon: "task"});
  const cases = {nominal_RB: nom, nominal_RC: Object.assign({}, nom, {cfg: RC}), aged_task_80pct_RB: Object.assign({}, nom, {age: "eol", horizon: "task", k: 0.8}), regression_4S4P_25C_400s: reg};
  for (const [key, sc] of Object.entries(cases)) { const x = B.decisionVerdict(sc), py = J.decision_verdicts[key];
    eq(`${key} flags`, [x.mission.meets, x.mission.code, x.fixed.fails, x.fixed.warns, x.fixed.marginal, x.qualification.qualifies, x.qualification.every_target, x.qualification.blocked_by],
                       [py.mission_meets, py.mission_code, py.fixed_fails, py.fixed_warns, py.fixed_marginal, py.qualifies, py.every_target, py.blocked_by]);
    num(`${key} Wh`, x.mission.Wh, py.Wh, 1e-6); num(`${key} peak`, x.mission.peak, py.peak, 1e-6); num(`${key} t`, x.mission.t, py.t, 1e-9);
    num(`${key} derate`, x.fixed.derate40_3K, py.derate40_3K, 1e-3); }
  const rv = {locks: ["busbar"], max_extra_inr: 500, search_scope: "module"};
  eq("review canonical", B.reviewCanonical(rv), J.review_ids.canonical_busbar_500);
  eq("review ids", [B.reviewId(nom, {}), B.reviewId(nom, rv), B.reviewId(nom, {installed_budget_inr: 21000})], [J.review_ids.nominal_none, J.review_ids.nominal_busbar_500, J.review_ids.nominal_installed_21000]);
  eq("review round trip", B.decodeReview(B.encodeReview(rv)).review, B.reviewNormalize(rv));
  eq("no NaN text in fast rule check", B.quickEval(RB, null, REQ).verdicts.some(v => /NaN|Infinity|undefined/.test(v[3])), false);
}
// scenario payload: round trip, legacy links, invalid and newer versions (engine-level, no browser)
{ const aged = Object.assign({}, nom, {age: "eol", horizon: "task", k: 0.8}), v = B.validateScenario(B.encodeScenario(aged));
  eq("round trip ok/id/notes", [v.ok, v.id, v.notes.length], [true, B.scenarioId(aged), 0]);
  const leg = B.validateScenario({p: "drone", c: RB, m: B.DEFAULT_MISSION});
  eq("legacy passport accepted and labelled", [leg.ok, leg.legacy, leg.scenario.age, leg.scenario.horizon, leg.notes.length > 0], [true, true, "new", "endurance", true]);
  eq("invalid text rejected", B.validateScenario("@@@").ok, false);
  eq("unsupported design rejected", B.validateScenario({v: 2, product: "drone", cfg: Object.assign({}, RB, {cell: "Unknown"})}).ok, false);
  eq("newer version rejected", B.validateScenario({v: 9, product: "drone", cfg: RB}).ok, false);
  const oor = B.validateScenario(Object.assign({v: 2}, nom, {amb: 999}));
  eq("out-of-range ambient replaced and disclosed", [oor.scenario.amb, oor.notes.some(x => /Ambient out of range/.test(x))], [40, true]); }
console.log(`decision parity: ${n} comparisons, ${bad.length} mismatches · calibration ${CAL || "none (pre-bench)"}`);
if (bad.length) { console.log(bad.join("\n")); process.exit(1); }
