"""Public-dataset validation (13 Dec 2026): fitter correctness on synthetic data, and the committed results."""
import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "datasets"))
import ecm_fit as E  # noqa: E402

R = json.load(open(os.path.join(HERE, "results_public_datasets.json")))


def _synthetic(seed=1, n=6000, Q=3.0, R25=0.02, Rp=0.015, tau=25.0, k=0.0124):
    rng = np.random.default_rng(seed)
    I = np.repeat(rng.normal(-2.5, 3.0, n // 20), 20)
    T = 25 + 3 * np.sin(np.arange(n) / 900.0)
    d = {"t": np.arange(n, dtype=float), "I": I, "T": T}
    z = E.soc_trace(d, Q)
    ocv = 3.0 + 1.2 * E.Z_KNOTS - 0.3 * (1 - E.Z_KNOTS) ** 4
    d["V"] = np.interp(z, E.Z_KNOTS, ocv) + R25 * np.exp(-k * (T - 25)) * I + Rp * E.rc_state(I, tau)
    return d, dict(Q=Q, R25=R25, Rp=Rp, tau=tau, k=k)


def test_fitter_recovers_known_parameters():
    d, p = _synthetic()
    m = E.fit(d, p["Q"], p["k"], z_min=0.0)
    assert m["rmse"] < 1e-6
    assert m["R25"] == pytest.approx(p["R25"], rel=1e-3)
    assert m["R_p"] == pytest.approx(p["Rp"], rel=1e-3)
    assert m["tau_p"] == p["tau"]


def test_heldout_prediction_is_exact_on_model_data():
    d, p = _synthetic(seed=1)
    m = E.fit(d, p["Q"], p["k"], z_min=0.0)
    d2, _ = _synthetic(seed=7)
    assert E.rmse_mv(d2, m, p["Q"], z_min=0.0)["rmse_mV"] < 0.05


def test_rc_state_step_response():
    x = E.rc_state(np.ones(200), 20.0)
    assert x[0] == 0.0 and x[20] == pytest.approx(1 - np.exp(-1), rel=1e-9)


def test_six_datasets_present_in_committed_result():
    for key in ("hg2", "panasonic", "nasa", "tum", "p42a", "calce"):
        assert R[key], key


def test_same_maker_cell_confirms_the_bench_resistance_slope():
    k = R["p42a"]["R_T_slope_25_40"]["1C_median"]
    assert abs(k - R["engine_constants"]["R_T_slope"]) / R["engine_constants"]["R_T_slope"] < 0.15


def test_measured_cell_spread_is_inside_the_engine_assumption():
    assert R["p42a"]["spread_25C"]["R0_cv_pct_12_cells"] <= 8.0


def test_constant_resistance_holds_at_burst_current():
    assert abs(R["p42a"]["R0_8C_vs_1C_at_25C_pct"]) < 5


def test_calce_cell_model_holds_out_of_sample_at_25_and_45C():
    assert R["calce"]["per_temp"]["25"]["test_rmse_mV_median"] < 10 and R["calce"]["per_temp"]["45"]["test_rmse_mV_median"] < 10


def test_flat_resistance_case_is_reported_and_still_under_the_ceiling():
    x = R["implications_RB"]["if_resistance_did_not_fall_with_heat"]
    assert x["R_T_slope"] == 0.0 and x["T_peak_hot_C"] < 60.0


def test_india_data_is_checked_and_not_double_counted():
    assert R["india"] and all(f["used"] is False for f in R["india"]["found"])


def test_hg2_cell_model_holds_out_of_sample_at_25C():
    p = R["hg2"]["per_temp"]["25"]
    assert p["n_test"] >= 8 and p["test_rmse_mV_median"] < 15 and p["test_rmse20_mV_median"] < 10


def test_panasonic_cell_model_holds_out_of_sample_at_25C():
    p = R["panasonic"]["per_temp"]["25"]
    assert p["n_test"] >= 6 and p["test_rmse20_mV_median"] < 15


def test_temperature_law_beats_no_law_when_carried_from_25C():
    t = R["hg2"]["transfer_from_25C_rmse20_mV_median"]
    for T in ("10", "40"):
        assert t[T]["bench_k"] < t[T]["no_T_law"]


def test_measured_resistance_slope_is_at_least_the_bench_slope():
    # a steeper measured slope means the engine over-states hot-cell resistance: conservative
    assert R["hg2"]["R_T_slope"]["fit_per_K"] >= R["engine_constants"]["R_T_slope"]


def test_engine_heat_equation_predicts_2C_rise_within_25pct_and_not_low():
    x = R["hg2"]["thermal"]["variants"]["engine_heat"]["tests"]["Dis_2C"]
    assert 0 <= x["rise_err_pct"] <= 25


def test_measured_ageing_Ea_sits_below_the_engine_band():
    lo = R["engine_constants"]["Ea_band_eV"][0]
    assert R["tum"]["Ea_fit_20_50C_1C_eV"] < lo
    assert R["nasa"]["Ea_range_eV"][1] < lo


def test_rb_sensitivity_points_to_conservative_engine():
    im = R["implications_RB"]
    assert im["with_HG2_R_T_slope"]["delta_K"] <= 0
    assert im["with_TUM_Ea"]["cycles"] >= im["engine"]["cycles_nom"]


def test_burst_sag_carries_to_40C_only_with_the_temperature_law():
    b40 = R["p42a"]["burst"]["per_temp"]["40"]["sag_error_pct_median_abs"]
    assert b40["bench_k"] < 8 and b40["no_T_law"] > 2 * b40["bench_k"]


def test_soc_ekf_recovers_from_a_wrong_start():
    e = R["hg2"]["soc_ekf"]["per_temp"]["25"]
    assert e["ekf_rmse_pct_median"] < 2 and e["coulomb_count_rmse_pct_median"] > 20


def test_measured_spread_lowers_the_branch_factor():
    x = R["implications_RB"]["with_measured_cell_spread"]
    assert x["worst_branch_factor_p95"] < x["engine_factor_p95"] and x["delta_K"] <= 0


def test_learned_correction_finds_little_left():
    h = R["hg2"]["hybrid"]["per_temp"]["25"]
    assert h["hybrid_mV_median"] <= h["physics_mV_median"] and h["improvement_pct"] < 20
