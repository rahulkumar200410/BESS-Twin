"""Round-2 final release: the single duration / energy / temperature contract, the two horizons, the current range, the
smallest-change search, the coolant crossing, the cost boundary and the scenario ID. Tight tolerances on purpose."""
import json, os
import pytest
import bess_platform as bp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
RC = dict(RB, busbar="Ni")
REQ = dict(bp.DEFAULT_REQ)

def run(t, Wh, peak, t60=None, reason="profile complete"):
    return dict(t=t, Wh=Wh, Thot_max=peak, t60=t60, reason=reason, Vmin=13.0)

# ---- the contract at its boundaries -----------------------------------------------------------------------------
def test_479_75_fails_480_floor():
    v = bp.verdict_contract(run(479.75, 150, 50), REQ, 60.0)
    assert not v["duration_ok"] and v["code"] == "short" and v["limiting"] == "duration"

def test_exact_480_satisfies_duration_only():
    v = bp.verdict_contract(run(480.0, 99.99, 50), REQ, 60.0, horizon="task")
    assert v["duration_ok"] and not v["energy_ok"] and v["limiting"] == "energy" and not v["complete"]

def test_energy_exactly_at_threshold_passes():
    v = bp.verdict_contract(run(480.0, 100.0, 50), REQ, 60.0, horizon="task")
    assert v["energy_ok"] and v["meets"]

def test_headroom_exactly_at_threshold_passes():
    assert bp.verdict_contract(run(600, 150, 57.0), REQ, 60.0)["headroom_ok"]
    assert not bp.verdict_contract(run(600, 150, 57.0 + 1e-6), REQ, 60.0)["headroom_ok"]

def test_post_deadline_thermal_failure_never_qualifies():
    v = bp.verdict_contract(run(620, 140, 60.02, t60=618.75, reason="hot-cell limit"), REQ, 60.0)
    assert v["duration_ok"] and v["energy_ok"] and not v["complete"] and v["code"] == "thermal_cutoff" and "after" in v["text"]

def test_simultaneous_ceiling_and_energy_floor_ceiling_wins():
    v = bp.verdict_contract(run(480.0, 100.0, 60.0, t60=480.0, reason="hot-cell limit"), REQ, 60.0)
    assert v["limiting"] == "thermal ceiling" and not v["complete"]

def test_one_step_early_stop_reports_actual_values():
    r = bp.horizon_run(RB, None, 40.0, "eol", 1.0, "task")
    assert r["t"] == pytest.approx(314.75, abs=1e-9) and r["Wh"] == pytest.approx(83.84, abs=0.01)   # stopped, not extended to 480
    v = bp.verdict_contract(r, REQ, 60.0, horizon="task")
    assert v["code"] == "thermal_cutoff" and v["t"] < 480

def test_task_window_is_censored_at_the_deadline():
    r = bp.horizon_run(RB, None, 40.0, "new", 1.0, "task")
    assert r["t"] == 480.0 and r["reason"] == "profile complete"
    assert r["Thot_max"] == pytest.approx(57.696, abs=0.001) and r["Wh"] == pytest.approx(126.383, abs=0.001)

def test_endurance_history_unchanged():
    v = bp.horizon_verdict(RB, None, REQ, 40.0, "new", horizon="endurance")
    assert v["t"] == 760.25 and v["peak"] == pytest.approx(58.19, abs=0.005)
    assert bp.mission_outcome(bp.condition_run(RB, None, 40.0, "new"), REQ, 60.0)["text"] == "Meets minimum duration and energy, misses preferred thermal margin"

def test_half_timestep_moves_the_window_by_little():
    a = bp.horizon_run(RB, None, 40.0, "new", 1.0, "task", dt=0.25); b = bp.horizon_run(RB, None, 40.0, "new", 1.0, "task", dt=0.125)
    assert abs(a["Thot_max"] - b["Thot_max"]) < 0.01 and abs(a["Wh"] - b["Wh"]) < 0.01

# ---- counts are bound to their filters, configuration and horizon ----------------------------------------------
@pytest.mark.parametrize("horizon,short", [("endurance", 1.19), ("task", 0.70)])
def test_nominal_counts_both_horizons(horizon, short):
    f = bp.target_finder(4, [3, 4, 5, 6], None, REQ, 40.0, 3.0, "new", horizon)
    assert (f["n"], f["nBudget"], f["nHardOk"], f["nBoth"], f["nComplete"], f["nQual"]) == (640, 440, 8, 7, 7, 0)
    assert f["nearest"]["cfg"] == RB and 3.0 - f["nearest"]["head"] == pytest.approx(short, abs=0.005)

# ---- current range -------------------------------------------------------------------------------------------
def test_aged_current_range_task_window():
    cr = bp.current_range(RB, None, REQ, 40.0, "eol", 3.0, "task")
    assert cr["n_intervals"] == 1
    iv = cr["intervals"][0]
    assert iv["lo"] == pytest.approx(0.795, abs=0.001) and iv["lo_binding"] == "energy"
    assert iv["hi"] == pytest.approx(0.8325, abs=0.001) and iv["hi_binding"] == "thermal headroom"
    by = {round(p["k"], 2): p for p in cr["points"]}
    for k, wh, pk, ok in ((0.75, 95.16, 54.85, False), (0.80, 100.50, 56.13, True), (0.85, 105.72, 57.47, False)):
        assert by[k]["Wh"] == pytest.approx(wh, abs=0.01) and by[k]["peak"] == pytest.approx(pk, abs=0.01) and by[k]["ok"] is ok
    assert not cr["original_ok"] and cr["binding_at_original"] == "thermal ceiling"

def test_endurance_range_has_no_energy_floor_inside_scan():
    cr = bp.current_range(RB, None, REQ, 40.0, "eol", 3.0, "endurance")
    assert cr["intervals"][0]["lo_binding"] == "scan limit" and cr["intervals"][0]["hi"] == pytest.approx(0.8127, abs=0.001)

def test_empty_interval():
    cr = bp.current_range(RB, None, REQ, 40.0, "eol", 20.0, "task")
    assert cr["n_intervals"] == 0 and cr["intervals"] == []

def test_product_deadline_follows_product():
    sreq = dict(R5_s=1800, R5_Wh=1000, R6_kg=10, R7_inr=100000, R8_h=1.5, R12_L=8)
    sc = dict(cell="Molicel P28A", NS=13, NP=10, busbar="CuNi", cooling="liquid", bal="passive", bms="standard")
    cr = bp.current_range(sc, dict(burst=90, base=35, burst_s=10, period_s=60), sreq, 40.0, "new", 3.0, "task", step=0.1)
    assert cr["deadline_s"] == 1800 and all(p["t"] <= 1800 for p in cr["points"])

# ---- smallest change -----------------------------------------------------------------------------------------
def test_smallest_change_nominal_no_solution():
    s = bp.smallest_change(RB, None, REQ, 40.0, "new", 3.0)
    assert s["least_cost"] is None and s["singles"] == [] and len(s["nearest"]) == 2
    assert all(x["limiting"] == "thermal headroom" for x in s["nearest"])
    assert s["revised_mission"]["k"] == pytest.approx(0.9556, abs=0.001)   # labelled as a revised mission, not a fix

def test_smallest_change_feasible_locked_and_budget():
    s = bp.smallest_change(RC, None, REQ, 40.0, "new", 1.5)
    assert [x["label"] for x in s["singles"]] == [bp.label(RB)] and s["singles"][0]["extra_inr"] == 1068
    assert s["least_cost"]["extra_inr"] == 308 and {c["input"] for c in s["least_cost"]["changed"]} == {"busbar", "bms"}
    assert bp.smallest_change(RC, None, REQ, 40.0, "new", 1.5, locks=["busbar"])["least_cost"] is None
    capped = bp.smallest_change(RC, None, REQ, 40.0, "new", 1.5, max_extra=500)
    assert capped["singles"] == [] and capped["least_cost"]["extra_inr"] == 308

def test_tie_break_is_deterministic():
    a = dict(extra=100, head=2.0, mass=1000, label="B"); b = dict(extra=100, head=2.0, mass=1000, label="A")
    assert sorted([a, b], key=__import__("functools").cmp_to_key(bp._alt_cmp))[0]["label"] == "A"

# ---- coolant crossing, delta, cost scope, scenario ID ---------------------------------------------------------
def test_coolant_crossing_regressions():
    a = bp.assumption_crossing(RB, None, REQ, 40.0, "new", 3.0)
    assert a["status"] == "crossing in supported range" and a["crossings"][0]["offset_K"] == pytest.approx(3.63, abs=0.01)
    assert bp.assumption_crossing(RB, None, REQ, 40.0, "eol", 3.0)["status"] == "no supported solution"
    assert bp.assumption_crossing(dict(RB, cooling="air"), None, REQ, 40.0, "new", 3.0)["na"]

def test_rc_to_rb_delta():
    d = bp.design_delta(RC, RB, None, REQ, 40.0, "new")
    assert d["changed"] == ["busbar"] and d["d_inr"] == 1068 and d["d_headroom"] == pytest.approx(1.055, abs=0.001)
    assert d["status_changes"] == [] and not d["verdict_changed"]   # advantage is real, verdict stays MARGINAL

def test_cost_scope_rb():
    c = bp.cost_scope(RB)
    assert (c["module"]["inr"], c["module"]["g"], c["installed"]["inr"], c["installed"]["g"]) == (18216, 1434, 21541, 1744)
    assert (c["loop"]["inr"], c["loop"]["g"]) == (3325, 310) and c["host"]["incremental_cost"] == "unknown"

def test_scenario_id_matches_committed():
    J = json.load(open(os.path.join(ROOT, "results_decision.json")))
    nom = dict(product="drone", cfg=RB, mission=dict(bp.DEFAULT_MISSION), req=REQ, amb=40, age="new", horizon="endurance", k=1, head=3, scope="module")
    assert bp.scenario_id(nom) == J["scenario_ids"]["nominal"]
    assert bp.scenario_id(dict(nom, amb=40.0)) == bp.scenario_id(nom)   # 40 and 40.0 are the same scenario


# ---- final-release defects A-C (mission vs fixed verdicts, NaN in exports, review constraints) ----
import math as _m
REG_CFG = dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
def _scn(**kw):
    s = dict(v=2, product="drone", cfg=dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"), mission=dict(bp.DEFAULT_MISSION), req=dict(bp.DEFAULT_REQ),
             amb=40, age="new", horizon="endurance", k=1, head=3, scope="module")
    s.update(kw); return s

def test_regression_mission_passes_fixed_R4_fails():
    s = _scn(cfg=REG_CFG, req=dict(bp.DEFAULT_REQ, R5_s=400, R5_Wh=80), amb=25, horizon="task")
    x = bp.decision_verdict(s)
    assert abs(x["mission"]["Wh"] - 102.80) < 0.01 and abs(x["mission"]["peak"] - 51.65) < 0.01
    assert x["mission"]["meets"] and x["fixed"]["fails"] == ["R4 / C1"]
    assert not x["qualification"]["qualifies"] and x["qualification"]["blocked_by"] == "fixed requirement"

def test_qualification_rule_matches_finder_nominal():
    x = bp.decision_verdict(_scn())
    assert not x["mission"]["meets"] and x["fixed"]["no_fail"] and not x["qualification"]["qualifies"]
    assert x["qualification"]["blocked_by"] == "selected mission"

def test_C10_never_counted_and_marginal_kept_apart():
    f = bp.fixed_requirements(_scn()["cfg"])
    assert all(r["id"] != "C10" for r in f["rows"]) and f["no_fail"] and not f["every_target"] and "R4 / C1" in f["marginal"]

def test_fast_rule_check_has_no_nan_text():
    for v in bp.quick_eval(REG_CFG)["verdicts"]:
        assert "nan" not in v[3].lower() and "inf" not in v[3].lower()
    assert bp.DERATE_NOT_COMPUTED in dict((v[0], v[3]) for v in bp.quick_eval(REG_CFG)["verdicts"])["R4 / C1"]

def test_fixed_requirements_derate_is_number_or_none():
    k = bp.fixed_requirements(_scn()["cfg"])["derate40_3K"]
    assert k is None or (isinstance(k, float) and _m.isfinite(k))

def test_review_id_separates_constraints_from_simulation():
    s = _scn(); a, b = bp.review_id(s, {}), bp.review_id(s, dict(locks=["busbar"], max_extra_inr=500))
    assert a != b and a.startswith("R2-") and bp.scenario_id(s).startswith("S2-")
    assert bp.review_id(s, dict(locks=["busbar", "bogus"], max_extra_inr="500")) == b   # normalised: unknown lock dropped, numeric text accepted
    assert bp.review_normalize(dict(max_extra_inr=float("nan")))["max_extra_inr"] is None
