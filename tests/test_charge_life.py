"""Thermally coupled CC-CV charge and duty-cycle life (added 13 Dec 2026). Additive: verdicts unchanged."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bess_platform as b

RB = {"cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "CuNi", "cooling": "liquid", "bal": "passive", "bms": "lowloss"}

def test_charge_ends_full_and_cv_follows_cc():
    r = b.charge_cccv(b.build(RB), 1.0, 25.0)
    assert r["soc_end"] > 0.97 and r["t_cv_h"] is not None and r["t_cv_h"] < r["hours"]
    assert r["t80_h"] < r["hours"]

def test_charge_energy_balance():
    r = b.charge_cccv(b.build(RB), 1.0, 25.0)
    stored = r["Wh_in"] - r["loss_Wh"]
    assert 0.0 < r["loss_Wh"] < 0.1 * r["Wh_in"] and stored > 0

def test_fast_charge_window_slows_2c_on_hot_day():
    d = b.build(RB)
    cool, hot = b.charge_cccv(d, 2.0, 25.0), b.charge_cccv(d, 2.0, 40.0)
    assert cool["slow_min"] == 0.0 and hot["slow_min"] > 10.0 and hot["hours"] > cool["hours"] + 0.2

def test_cooler_coolant_restores_fast_charge():
    d = b.build(RB); old = b.P["sink_offset_liquid"]
    try:
        b.P["sink_offset_liquid"] = 2.0
        r = b.charge_cccv(d, 2.0, 40.0)
    finally:
        b.P["sink_offset_liquid"] = old
    assert r["hours"] < b.charge_cccv(d, 2.0, 40.0)["hours"]

def test_cell_charge_limit_caps_current():
    r = b.charge_cccv(b.build(RB), 3.0, 25.0)
    assert r["capped_by_cell_limit"] and abs(r["I_cell_set"] - b.CELLS["Molicel P28A"]["Ichg_max"]) < 1e-12

def test_accel_factor_reference_and_monotonic():
    for Ea in b.EA_BAND_EV:
        assert b.accel_factor(25.0, Ea) == 1.0 and b.accel_factor(10.0, Ea) == 1.0
        assert b.accel_factor(45.0, Ea) > b.accel_factor(35.0, Ea) > 1.0

def test_life_shorter_on_hot_day_and_band_ordered():
    a, h = b.duty_cycle_life(RB, None, 25.0), b.duty_cycle_life(RB, None, 40.0)
    assert h["cycles_hi"] < a["cycles_hi"] and h["cycles_lo"] < a["cycles_lo"]
    for L in (a, h):
        assert L["cycles_lo"] <= L["cycles_hi"] <= L["cycles_ds"] + 1e-9

def test_life_model_leaves_verdicts_unchanged():
    r = b.evaluate("R-B", RB)
    assert [v for v in r["verdicts"] if v[2] == "FAIL"] == []
    assert round(r["charge1c"]["hours"], 2) == 1.30

def test_no_self_contained_design_meets_budget_and_mass():
    """System scope: with its own loop no design meets Rs 19,000 and 1.5 kg (results_system_scope.json)."""
    import json
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = json.load(open(os.path.join(here, "results_system_scope.json")))
    for v in r["bases"].values():
        assert v["searched"] == 640 and v["meet_R6_R7_with_own_loop"] == 0 and v["meet_R6_R7_module_scope"] >= 3
        c = v["cheapest_self_contained"]
        assert c["inr_installed"] > 19000 or c["g_installed"] > 1500


def test_charge_model_matches_datasheet_and_predicts_5p6A():
    """P28A data sheet v1.3: 79 min at 2.8 A (fitted), 53 min at 5.6 A (predicted within 5 %)."""
    import json
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    b.load_calibration(json.load(open(os.path.join(here, "calib.json"))))   # the fit is on the bench-calibrated cell
    keep = b.P["sink_offset_liquid"]
    try:
        b.P["sink_offset_liquid"] = 0.0
        d = b.build(RB); Q = d["cell"]["Q"]
        t28 = b.charge_cccv(d, 2.8 / Q, 23.0, soc0=0.0, i_end=0.05)["hours"] * 60
        t56 = b.charge_cccv(d, 5.6 / Q, 23.0, soc0=0.0, i_end=0.05)["hours"] * 60
    finally:
        b.load_calibration({})                                                # back to the pre-bench reference the suite pins
    assert abs(t28 - 79.0) < 1.0 and abs(t56 - 53.0) / 53.0 < 0.05

def test_nominal_life_inside_band():
    L = b.duty_cycle_life(RB, None, 40.0)
    assert L["cycles_lo"] <= L["cycles_nom"] <= L["cycles_hi"]

def test_plate_literature_check_is_consistent():
    import json
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = json.load(open(os.path.join(here, "results_literature_checks.json")))["plate_conductance"]
    g = p["g_min_W_per_K"]
    assert g["3 C margin (57 C), coolant +2"] < g["3 C margin (57 C), coolant +3"] < g["3 C margin (57 C), coolant +5"] < 10.7
    assert p["indicative_W_per_K"]["top+bottom"] < g["under 60 C, coolant +5"]
    fb = p["fallback_at_top_bottom_indicative"]["coolant +2"]
    assert fb["peak"] <= 57.0 + 1e-6 and fb["Wh"] >= 100


def test_propagation_screen_results():
    """Body heat alone does not propagate; the vent-path threshold is a few kJ on one neighbour."""
    import json
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = json.load(open(os.path.join(here, "results_propagation_screening.json")))
    assert r["summary"]["n_cases"] == 36 and r["summary"]["n_propagate"] == 0 and r["summary"]["worst_margin_K"] > 0
    th = [v["ejecta_on_one_neighbour_kJ"] for v in r["vent_requirement"]["thresholds"].values()]
    assert 1.0 < min(th) < max(th) < 20.0

def test_propagation_screen_physics():
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("ps", os.path.join(here, "propagation_screening_study.py")); ps = importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)
    a = ps.screen(10.7, 0.3, 8.0, t_end=300.0); bb = ps.screen(10.7, 0.3, 25.0, t_end=300.0); c = ps.screen(10.7, 1.0, 25.0, t_end=300.0)
    assert a["peak_neighbour_C"] < bb["peak_neighbour_C"] < c["peak_neighbour_C"]          # more body heat, more coupling -> hotter neighbour
    assert ps.screen(10.7, 0.3, 14.6, t_end=600.0, ejecta_on_nb_kJ=15.0)["propagates"]         # a direct ejecta hit can propagate
