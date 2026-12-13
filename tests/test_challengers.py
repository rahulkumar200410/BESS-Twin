"""Challenger studies (14 Dec 2026): bench tables, 2RC vs 1RC, bench posterior, FMU export, BPX-style export,
Mendeley dataset status. The default engine, calib.json and the verdicts are not changed by any of them; these tests
read the committed result files and check the helper functions that the studies rely on."""
import hashlib, json, math, os, shutil, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "fmu"))
load = lambda f: json.load(open(os.path.join(ROOT, f), encoding="utf-8"))
R_B = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")


def test_bench_tables_are_the_printed_values():
    T = load("bench/report_tables.json")
    pdf = os.path.join(ROOT, "bench", "report", "BESS-Twin_Bench_Test_Report_T1-T7.pdf")
    assert T["pdf_sha256"] == hashlib.sha256(open(pdf, "rb").read()).hexdigest()
    b50 = next(b for b in T["T4"] if b["soc_target"] == 50)["pulses"][0]
    assert (b50["V_before"], b50["V_1s"], b50["V_30s"], b50["V_rest5"], b50["V_rest150"], b50["I_A"]) == (3.685, 3.594, 3.564, 3.665, 3.677, 5.0)
    assert [b["valid"] for b in T["T4"]].count(False) == 1 and next(b for b in T["T4"] if not b["valid"])["soc_target"] == 10
    drops = [round((r["V0"] - r["V_2s"]) * 1e3) for r in T["T3"]]
    assert drops == [95, 96, 77, 78]
    ni = [r["drop_mV"] for r in T["T5b"] if r["used_in_calibration"] and r["material"] == "Ni"]
    assert abs(sum(ni) / len(ni) / 9.96 - 3.23) < 0.005          # the report's 3.23 mOhm
    assert len(T["T1"]) == 45 and T["T1"][-1]["V"] == 2.5 and len(T["T2"]) == 17


def test_ecm_predict_is_exact_for_one_pulse():
    import ecm2rc_study as e2
    case = dict(segs=[(10.0, 40.0, 5.0)], ocv=lambda ah: 3.7, obs=[dict(t=t, I=5.0 if t <= 40 else 0.0) for t in (11.0, 40.0, 45.0, 190.0)])
    R0, R1, tau = 0.017, 0.004, 12.0
    got = e2.predict(case, R0, [(R1, tau)])
    v_end = R1 * 5.0 * (1 - math.exp(-30 / tau))
    want = [3.7 - 5 * R0 - R1 * 5 * (1 - math.exp(-1 / tau)), 3.7 - 5 * R0 - v_end, 3.7 - v_end * math.exp(-5 / tau), 3.7 - v_end * math.exp(-150 / tau)]
    assert max(abs(a - b) for a, b in zip(got, want)) < 1e-12


def test_2rc_decision_follows_the_stated_rule():
    r = load("results_ecm_2rc.json"); m1, m2 = r["models"]["1RC"], r["models"]["2RC"]
    t1, t2 = (x["tau_s"] for x in m2["shared_fit"]["rc"])
    assert 0 < t1 < t2                                                # ordered by construction
    for k in ("heldout_A_rms_mean_mV", "heldout_B_rms_mean_mV"):
        a, b = m1[k], m2[k]
        assert r["decision"]["heldout"][k]["clear"] == ((a - b) >= 0.2 * a and (a - b) >= 0.5)
    assert r["decision"]["heldout"]["heldout_B_rms_mean_mV"]["clear"] is False
    assert r["decision"]["taus_identifiable"] is False                # tau2 bootstrap reaches the search limit
    assert m2["bootstrap"]["tau_p5_p50_p95"][1][2] > 0.9 * 5000.0
    assert r["decision"]["two_rc_better"] is False and "1RC stays" in r["decision"]["verdict"]
    assert r["engine_model"] == "1RC (unchanged)" and "results_ecm_2rc_public.json" in r["public_hppc"]


def test_2rc_public_hppc_follows_the_same_rule():
    r = load("results_ecm_2rc_public.json"); m1, m2 = r["models"]["1RC"], r["models"]["2RC"]
    assert r["sha256"] == "21f5d94812f5059bc484ce44cccf1485c3b0dc02e36f36d80f9d24173ac1a8e6" and len(r["socs"]) == 12
    t1, t2 = (x["tau_s"] for x in m2["shared_fit"]["rc"]); assert 0 < t1 < t2
    for k in ("heldout_A_rms_mean_mV", "heldout_B_rms_mean_mV"):
        a, b = m1[k], m2[k]; w = r["decision"]["heldout"][k]
        assert w["clear"] == ((a - b) >= 0.2 * a and (a - b) >= 0.5) and b < a     # 2RC helps a little, not clearly
    assert r["decision"]["taus_identifiable"] is True                               # the 1200 s rests pin tau2 here
    assert r["decision"]["two_rc_better"] is False
    D = load("datasets/processed/pan18650pf_hppc25_pulses.json")
    assert sum(len(b["pulses"]) == 5 for b in D["blocks"]) == 12


def test_posterior_leaves_calib_json_alone():
    cal = load("calib.json")
    assert {k: cal[k] for k in ("Q_cell", "cp_cell", "R25", "R_p", "tau_p", "soc_gain", "R_T_slope", "R_ic_Ni", "R_ic_CuNi")} == dict(
        Q_cell=2.760, cp_cell=1246.0, R25=0.01708, R_p=0.00358, tau_p=17.6, soc_gain=0.39, R_T_slope=0.0124, R_ic_Ni=0.00323, R_ic_CuNi=0.00081)
    post = load("calib_posterior.json")
    for k, v in post["parameters"].items():
        assert v["calib_json"] == cal[k]
        lo, hi = v["factor_p2_5_p97_5"]; assert lo <= 1.0 <= hi
        assert v["recentred_p2_5_p97_5"][0] == pytest.approx(cal[k] * lo, rel=1e-4)   # factor stored to 4 decimals
    assert len(post["draws_factor"]) == 400 and "not PyBOP" in post["method"]


def test_posterior_mc_reproduces_the_published_figure_first():
    r = load("results_bench_posterior.json"); pub = load("results_design_basis_extras.json")["nominal_coolant"]
    assert r["mc"]["published_ranges"]["p_R4_margin"] == pytest.approx(pub["p_R4_margin"], abs=1e-9)
    assert r["calib_json_unchanged"] is True
    c, e = r["mc"]["c_joint_posterior_asm_nominal"], r["mc"]["e_table_centred_posterior_asm_nominal"]
    # bench-parameter noise alone moves the hot-day peak little; the calib.json vs table centre moves it about 1 K
    assert c["T40_p5_p50_p95"][2] - c["T40_p5_p50_p95"][0] < 1.0
    assert 0.5 < e["T40_p5_p50_p95"][1] - c["T40_p5_p50_p95"][1] < 1.5
    assert r["table_point_over_calib_json"]["R_p"] > 1.3                # the tables want a larger R_p than calib.json


def test_stepper_repeats_sim_exactly():
    import bess_platform as bp
    from module_stepper import ModuleStepper
    d = bp.build(R_B); mp = bp.mission_profile(d["mission"])
    for amb, eol in ((40.0, False), (25.0, True)):
        r = bp.sim(d, mp, amb, t_limit=600.0, eol=eol, temp_stop=False)
        m = ModuleStepper(d, amb, eol)
        while m.t < 600.0 - 1e-9 and m.step(mp(m.t), 0.25): pass
        assert m.Thot_max == r["Thot_max"] and m.Wh == r["Wh"] and m.t == r["t"]


def test_fmu_export_results():
    r = load("results_fmu_export.json")
    assert r["fmu"]["fmi_version"] == "2.0" and {"linux64", "win64"} <= set(r["fmu"]["platforms_in_fmu"])
    assert r["all_within_tolerance"] and all(c["within_tolerance"] for c in r["cases"])
    assert r["isolated_process_check"]["bess_platform_inside_fmu"] is True
    assert any(c["fmu_stopped"] and c["engine_sim_reason"] == "capacity exhausted" for c in r["cases"])


def test_fmu_builds_and_runs_here(tmp_path):
    pytest.importorskip("pythonfmu"); pytest.importorskip("fmpy")
    import bess_platform as bp, fmu_export_study as fe
    path = fe.build_fmu(str(tmp_path))
    d, mp, r, pts = fe.engine_ref(40.0, False, 60.0)
    _, rows = fe.run_fmu(path, mp, 40.0, False, 60.0, 1.0)
    assert max(abs(rows[t][0] - pts[t][0]) for t in rows) <= fe.TOL["T_hot_K"]


def test_bpx_export_is_honest():
    r = load("results_bpx_export.json"); x = load("exports/P28A_bpx_style.json")
    assert r["compliance"].startswith("NOT BPX-compliant") and "not BPX-compliant" in x["Header"]["Title"]
    assert all(not v["valid"] for v in r["validation"].values())
    assert r["validation"]["model_Partial_without_ecm_extension"]["n_errors"] == 2
    assert r["round_trip"]["identical"] is True
    p = x["Parameterisation"]["User-defined"]["ecm_extension"]["parameters"]
    assert p["R_p [Ohm]"]["value"] == 0.00358 and p["Capacity [A.h]"]["value"] == 2.76
    assert x["Parameterisation"]["Cell"]["Specific heat capacity [J.K-1.kg-1]"] == 1246.0
    if r["pybamm"]["status"] == "run":
        assert r["pybamm"]["max_abs_dT_avg_K"] < 0.5 and r["pybamm"]["max_abs_dV_cell_mV"] < 5.0


def test_mendeley_status_is_reported_not_assumed():
    r = load("results_mendeley_datasets.json")
    assert set(r["datasets"]) == {"zh58byr53c", "bf6fksxpp2", "ssrgfmb8vw"}
    for v in r["datasets"].values():
        assert v["licence"] == "CC BY 4.0"
        ok = v["download_test"]["http_code"] in ("200", "206")
        assert v["status"].startswith("DOWNLOADABLE" if ok else "BLOCKED")


def test_ladder_solver_basics():
    import stanford_parallel_study as sp
    assert abs(sp.ladder_shares(0.0).sum() - 1) < 1e-12 and max(sp.ladder_shares(0.0)) == 0.25
    s = sp.ladder_shares(0.05)
    assert abs(s.sum() - 1) < 1e-12 and all(a > b for a, b in zip(s, s[1:]))        # nearest the terminals carries most
    z = sp.ladder_shares(0.05, 4, True)
    assert max(z) * 4 < max(s) * 4                                                # opposite-end terminals balance better


def test_stanford_measured_vs_rules():
    r = load("results_stanford_parallel.json")
    held = [m for m in r["modules"] if m["role"] == "held out"]
    assert len(r["modules"]) == 6 and len(held) == 4
    assert r["heldout"]["share_mae_mean"] < 0.02                                   # ladder fitted on R1 predicts R0 and R3
    for m in r["modules"]:
        assert 0.85 < m["closure_p50"] < 1.15                                      # Hall closure stated, not hidden
        if m["R_added_mOhm"] == 0: assert m["measured_f_5_65s"] < m["engine_mc_p95_f"]
        if m["R_added_mOhm"] == 3: assert m["measured_f_5_65s"] > m["engine_mc_p95_f"]   # independent-branch p95 too low for a ladder
    ctx = r["R_B_context"]
    assert ctx["ladder_f_opposite_terminals"] < ctx["design_f"] < ctx["ladder_f_same_side_terminals"]
