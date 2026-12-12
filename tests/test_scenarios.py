"""Regression checks for the selected-condition finder, the four new/aged x 25/40 C cases, both what-if actions, the
equal-budget AI comparison and the temperature metadata. Tolerances are tight on purpose: a drift fails the test."""
import json, os, re
import pytest
import bess_platform as bp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
RC = dict(RB, busbar="Ni")
FOUR = {("new", 25.0): (760.25, 187.04, 45.38, "Capacity exhausted after meeting the minimum mission"),
        ("eol", 25.0): (600.00, 141.74, 49.83, "Voltage cutoff after meeting the minimum mission"),
        ("new", 40.0): (760.25, 189.79, 58.19, "Meets minimum duration and energy, misses preferred thermal margin"),
        ("eol", 40.0): (314.75, 83.84, 60.00, "Thermal cutoff before 480 s and 100 Wh")}


@pytest.mark.parametrize("age,amb", list(FOUR))
def test_four_cases(age, amb):
    t, wh, pk, txt = FOUR[(age, amb)]
    r = bp.condition_run(RB, None, amb, age)
    assert r["t"] == pytest.approx(t, abs=0.01)
    assert r["Wh"] == pytest.approx(wh, abs=0.01)
    assert r["Thot_max"] == pytest.approx(pk, abs=0.01)
    assert bp.mission_outcome(r, bp.DEFAULT_REQ, 60.0)["text"] == txt


def test_thermal_stop_never_qualifies():
    # a run that stops at the ceiling is not complete even though its peak equals the ceiling, i.e. "0 headroom"
    r = bp.condition_run(RB, None, 40.0, "eol")
    oc = bp.mission_outcome(r, bp.DEFAULT_REQ, 60.0, head=0.0)
    assert oc["code"] == "thermal_cutoff" and not oc["complete"]


def test_r11_definition_unchanged():
    v = {x[0]: x for x in bp.evaluate("R-B", RB)["verdicts"]}
    assert v["R11"][2] == "PASS" and "600 s" in v["R11"][3]


def test_finder_nominal_and_aged():
    nom = bp.target_finder(4, [3, 4, 5, 6], None, None, 40.0, 3.0, "new")
    assert (nom["n"], nom["nBudget"], nom["nHardOk"], nom["nBoth"], nom["nComplete"], nom["nQual"]) == (640, 440, 8, 7, 7, 0)
    assert nom["winner"] is None and nom["nearest"]["cfg"] == RB
    assert nom["nearest"]["peak"] == pytest.approx(58.19, abs=0.005)
    assert 3.0 - nom["nearest"]["head"] == pytest.approx(1.19, abs=0.005)
    aged = bp.target_finder(4, [3, 4, 5, 6], None, None, 40.0, 3.0, "eol")
    assert (aged["nBoth"], aged["nComplete"], aged["nQual"]) == (7, 0, 0)
    assert aged["nearest"]["cfg"] == RB and aged["nearest"]["outcome"] == "thermal_cutoff"


def test_what_ifs_per_age():
    c_new = bp.what_if_current(RB, None, None, 40.0, "new")
    assert c_new["k"] == pytest.approx(0.9557, abs=0.0005)
    c_eol = bp.what_if_current(RB, None, None, 40.0, "eol")
    assert c_eol["k"] == pytest.approx(0.8127, abs=0.0005)
    # the new-cell setting applied to end-of-life cells at 40 C stops early
    r = bp.condition_run(RB, None, 40.0, "eol", bp.max_derate(bp.build(RB), 40.0, 3.0))
    assert r["t"] == pytest.approx(318.5, abs=0.01) and r["reason"] == "hot-cell limit"
    k_new = bp.what_if_coolant(RB, None, None, 40.0, "new")
    assert k_new["supported"] and k_new["s"] == pytest.approx(3.63, abs=0.01)
    k_eol = bp.what_if_coolant(RB, None, None, 40.0, "eol")
    assert k_eol["supported"] is False and k_eol["s"] is None and k_eol["extrapolated_s"] < bp.COOLANT_SUPPORTED_K[0]


def test_cost_boundary_and_rc_tradeoff():
    b = bp.bom(bp.build(RB)); c = bp.bom(bp.build(RC))
    assert (b["inr_module"], b["mass_module"], b["inr_system"], b["mass_system"]) == (18216, 1434, 21541, 1744)
    assert b["inr_module"] - c["inr_module"] == 1068
    hb = 60 - bp.condition_run(RB, None, 40.0, "new")["Thot_max"]; hc = 60 - bp.condition_run(RC, None, 40.0, "new")["Thot_max"]
    assert hb - hc == pytest.approx(1.06, abs=0.01)


def test_temperature_metadata():
    assert bp.T_CELL_CEILING_C == 60.0
    assert bp.TDIS_BASIS["Molicel P28A"].startswith("ambient")
    assert set(bp.TDIS_BASIS) == set(bp.CELLS)
    assert bp.build(RB)["T_MAX"] == 60.0 and bp.T_CELL_CEILING_C - bp.T_DERATE_BELOW == 55.0


def test_uncertainty_side_by_side_committed():
    u = json.load(open(os.path.join(ROOT, "results_uq_RB.json")))["uncertainty"]["R-B 4S5P low-loss"]
    l = json.load(open(os.path.join(ROOT, "results_uq_RB_lit_conservative.json")))["uncertainty_lit_conservative"]["R-B 4S5P low-loss"]
    # committed files are bench-calibrated (pre-bench: 0.787 / 0.317 and 0.327 / 0.107)
    assert (round(u["p_R4"], 3), round(u["p_R4_margin"], 3)) == (0.987, 0.757)
    assert (round(l["p_R4"], 3), round(l["p_R4_margin"], 3)) == (0.56, 0.267)
    assert u["n"] == l["n"] == 300


def test_ai_equal_budget():
    j = json.load(open(os.path.join(ROOT, "results_ai_baseline.json")))["designs"]
    rb = j["R-B 4S5P low-loss"]
    assert rb["fixed_3x7"]["training_runs"] == rb["active_learning_21"]["training_runs"] == 21
    # committed file is bench-calibrated (pre-bench: grid 438 / 1 / 2, largest miss 0.433 C; R-C grid 440)
    assert (rb["fixed_3x7"]["agree"], rb["fixed_3x7"]["false_passes"], rb["fixed_3x7"]["false_fails"]) == (428, 0, 13)
    assert rb["active_learning_21"]["agree"] == 441
    assert rb["fixed_3x7"]["largest_threshold_miss_C"] < 1.5
    rc = j["R-C 4S5P Ni low-loss"]
    assert (rc["fixed_3x7"]["agree"], rc["active_learning_21"]["agree"]) == (430, 441)


def test_studio_shows_committed_numbers():
    html = open(os.path.join(ROOT, "bess_studio.html"), encoding="utf-8").read()
    m = re.search(r"window\.BESS_RESULTS = (\{.*?\});\n", html, re.S)
    assert m, "the built Studio must embed the committed study results"
    rs = json.loads(m.group(1))
    sc = json.load(open(os.path.join(ROOT, "results_scenarios.json")))
    assert rs["uq"] == sc["uncertainty_cooling_assumption"] and rs["cost"] == sc["cost_boundary"]
    assert rs["ai"]["designs"]["R-B 4S5P low-loss"]["active_learning_21"]["agree"] == 441
