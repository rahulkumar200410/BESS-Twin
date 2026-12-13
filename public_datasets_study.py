"""Run the BESS-Twin cell, heat and ageing models on four public datasets.

Datasets (fetch with datasets/fetch_public_datasets.py; set BESS_DATASETS to their folder):
  1 LG 18650HG2 (NMC, 3.0 Ah)       McMaster / Kollmeyer 2020   drive cycles at -20..40 degC
  2 Panasonic 18650PF (NCA, 2.9 Ah)  Wisconsin / Kollmeyer 2018  drive cycles at -20..25 degC
  3 NASA randomized usage (LCO, 2.1 Ah) Bole, Kulkarni, Daigle 2014  random-walk ageing at ~27 and ~45 degC
  4 TUM Sony VTC5A (NMC, 2.5 Ah)     Wildfeuer et al. 2023       cyclic ageing at 5, 20, 35, 50 degC

Questions, each answered with the engine's own equations (no new model is introduced):
  Q1  Does the engine's cell model (OCV + R0(T) + one RC) predict held-out drive cycles?
  Q2  Does the engine's resistance-vs-temperature law (R_T_slope = 0.0124 /K, from bench test T3)
      carry a 25 degC fit to 10 and 40 degC?
  Q3  Does the engine's heat equation (I^2 R + v_p^2 / R_p) predict cell surface temperature?
  Q4  Is the engine's ageing temperature band (Arrhenius, Ea 0.33-0.83 eV, nominal 0.38) consistent
      with measured fade at different temperatures?
Writes results_public_datasets.json. Without the raw data it prints a note and keeps the cached file.
"""
import glob
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "datasets"))
import ecm_fit as E            # noqa: E402
import nasa_fade as NF         # noqa: E402
import public_loaders as L     # noqa: E402
import soc_ekf as KF           # noqa: E402

OUT = "results_public_datasets.json"          # written to the working directory, as the other studies do
CACHED = os.path.join(HERE, OUT)
K_BENCH = 0.0124               # engine R_T_slope (calib.json, bench test T3)
EA_BAND = (0.33, 0.83)
EA_NOMINAL = 0.38
KB = 8.617333e-5
MIN_S = 1800                   # ignore files shorter than 30 min (an aborted HWFET at 25 degC)


def r1(x, n=1):
    return None if x is None else round(float(x), n)


def _ds(arr, step):
    return [r1(v, 3) for v in arr[::step]]


# ---------------- Q1-Q3 : LG HG2 ----------------
HG2_CYCLES = ["UDDS", "LA92", "US06", "HWFET"] + [f"Mixed{i}" for i in range(1, 9)]


def hg2_block():
    out = {"cell": "LG 18650HG2", "chemistry": "NMC", "Q_nom_Ah": 3.0,
           "source": "Kollmeyer, Vidal, Naguib, Skells (2020), McMaster University, Mendeley Data cp3473x7xv v3",
           "train": "Mixed1", "per_temp": {}}
    local = {}
    for tdir, Ta in sorted(L.HG2_TEMPS.items(), key=lambda kv: -kv[1]):
        Q = L.hg2_capacity(tdir)
        tr = L.hg2_test(tdir, "Mixed1")
        if Q is None or tr is None:
            continue
        m = E.fit(tr, Q, K_BENCH)
        m0 = E.fit(tr, Q, 0.0)                       # k = 0: plain resistance at this temperature
        tests = {}
        for name in HG2_CYCLES[:]:
            if name == "Mixed1":
                continue
            d = L.hg2_test(tdir, name)
            if d is None or len(d["t"]) < MIN_S:
                continue
            tests[name] = {**E.rmse_mv(d, m, Q), "rmse20_mV": E.rmse_mv(d, m, Q, z_min=0.20)["rmse_mV"]}
        rm = [v["rmse_mV"] for v in tests.values()]
        rm20 = [v["rmse20_mV"] for v in tests.values()]
        local[Ta] = {"model": m, "Q": Q, "Tcell_mean": float(np.mean(tr["T"])), "R0_k0": m0["R25"], "Rp_k0": m0["R_p"]}
        out["per_temp"][str(Ta)] = {"T_amb": Ta, "Q_1C_Ah": r1(Q, 3), "fit": {"R25_mohm": r1(1000 * m["R25"], 2), "R_p_mohm": r1(1000 * m["R_p"], 2),
                                    "tau_p_s": m["tau_p"], "train_rmse_mV": r1(1000 * m["rmse"])},
                                    "R0_at_T_mohm": r1(1000 * m0["R25"], 2), "Rp_at_T_mohm": r1(1000 * m0["R_p"], 2),
                                    "Tcell_mean": r1(np.mean(tr["T"])), "n_test": len(tests),
                                    "test_rmse_mV_median": r1(np.median(rm)) if rm else None, "test_rmse_mV_max": r1(max(rm)) if rm else None,
                                    "test_rmse20_mV_median": r1(np.median(rm20)) if rm20 else None,
                                    "test_hours": r1(sum(v["hours"] for v in tests.values())),
                                    "tests": {k: {kk: r1(vv) for kk, vv in v.items()} for k, v in tests.items()}}
    # Resistance vs temperature over the engine's band (10-40 degC): ln R = a - k (T - 25)
    band = [T for T in local if 10 <= T <= 40]
    if len(band) >= 3:
        T = np.array([local[t]["Tcell_mean"] for t in band]); R = np.array([local[t]["R0_k0"] for t in band])
        Rp = np.array([local[t]["Rp_k0"] for t in band])
        k_fit = float(-np.polyfit(T - 25, np.log(R), 1)[0])
        kp_fit = float(-np.polyfit(T - 25, np.log(Rp), 1)[0])
        out["R_T_slope"] = {"fit_per_K": round(k_fit, 4), "bench_per_K": K_BENCH, "ratio": round(k_fit / K_BENCH, 2),
                            "R_p_slope_per_K": round(kp_fit, 4), "temps": sorted(band),
                            "note": "slope of ln R0 vs mean cell temperature, model refitted with k = 0 at each chamber temperature"}
    # Q2: carry the 25 degC model to other temperatures with no refit
    if 25 in local:
        base = local[25]
        tr_out = {}
        for Ta in sorted(local):
            if Ta == 25:
                continue
            tdir = [k for k, v in L.HG2_TEMPS.items() if v == Ta][0]
            Q = local[Ta]["Q"]
            ocv25 = base["model"]
            rows = {}
            for name in HG2_CYCLES:
                d = L.hg2_test(tdir, name)
                if d is None or len(d["t"]) < MIN_S:
                    continue
                variants = {}
                for lab, k in (("bench_k", K_BENCH), ("no_T_law", 0.0)):
                    mm = dict(ocv25); mm["k"] = k
                    variants[lab] = E.rmse_mv(d, mm, Q, z_min=0.20)["rmse_mV"]
                mm = dict(ocv25)
                variants["bench_k_Rp_scaled"] = E.rmse_mv(d, mm, Q, z_min=0.20, Rp_scale="T")["rmse_mV"]
                rows[name] = variants
            if rows:
                tr_out[str(Ta)] = {lab: r1(np.median([r[lab] for r in rows.values()])) for lab in ("bench_k", "no_T_law", "bench_k_Rp_scaled")}
                tr_out[str(Ta)]["n"] = len(rows)
        out["transfer_from_25C_rmse20_mV_median"] = tr_out
        # sample trace for the website: US06 at 25 degC, first 1500 s
        d = L.hg2_test("25degC", "US06")
        v, z = E.predict(d, base["model"], base["Q"])
        n = min(1500, len(v))
        out["trace_us06_25C"] = {"t": list(range(0, n, 3)), "V_meas": _ds(d["V"][:n], 3), "V_model": _ds(v[:n], 3), "I": _ds(d["I"][:n], 3)}
        out["ocv25"] = {"z": E.Z_KNOTS.tolist(), "V": [round(x, 4) for x in base["model"]["ocv"]]}
    out["thermal"] = hg2_thermal(local)
    out["two_rc_check"] = two_rc_check()
    out["hybrid"] = hybrid_block(local)
    out["soc_ekf"] = soc_ekf_block(local)
    return out


def two_rc_check():
    """Would a second RC branch fix the cold? Same train/test split, median held-out RMSE (mV, above 5 % SOC)."""
    res = {}
    for tdir in ("25degC", "0degC", "n10degC"):
        Q = L.hg2_capacity(tdir); tr = L.hg2_test(tdir, "Mixed1")
        m1, m2 = E.fit(tr, Q, K_BENCH), E.fit2(tr, Q, K_BENCH)
        a, b = [], []
        for name in HG2_CYCLES:
            if name == "Mixed1":
                continue
            d = L.hg2_test(tdir, name)
            if d is None or len(d["t"]) < MIN_S:
                continue
            a.append(E.rmse_mv(d, m1, Q)["rmse_mV"]); b.append(E.rmse2_mv(d, m2, Q))
        res[str(L.HG2_TEMPS[tdir])] = {"one_rc_mV": r1(np.median(a)), "two_rc_mV": r1(np.median(b)), "tau1_s": m2["tau1"], "tau2_s": m2["tau2"], "n": len(a)}
    res["reading"] = ("A second RC branch barely helps (and over-fits at -10 degC), so the cold error is not a missing time constant; "
                      "most likely it is the current-dependent charge-transfer resistance of a cold cell, which the pack never sees (it is sized for 25-40 degC ambient).")
    return res


def _heat(d, model, engine_form=True):
    g = np.exp(-model["k"] * (d["T"] - 25.0))
    q = d["I"] ** 2 * model["R25"] * g
    if engine_form:
        vp = model["R_p"] * E.rc_state(d["I"], model["tau_p"])
        q = q + vp ** 2 / model["R_p"]
    return q


def _features(d, z):
    I = d["I"]
    return np.column_stack([np.ones_like(I), I, np.abs(I), z, z * z, I * z, E.rc_state(I, 5.0), E.rc_state(I, 300.0),
                            E.rc_state(I, 1500.0), d["T"] - 25.0, I * (d["T"] - 25.0)])


def hybrid_block(local):
    """Physics first, data second: a small linear correction (11 features, ridge) learned on the residual of the
    physics model on the training cycle only, then applied to the held-out cycles. The physics model is unchanged."""
    out = {"method": "residual = V_meas - V_physics on the training cycle (Mixed1); ridge regression on 11 features "
                     "(I, |I|, SOC, SOC^2, I*SOC, three extra current memories at 5/300/1500 s, T, I*T); applied to unseen cycles", "per_temp": {}}
    for Ta in (25, 40, 10):
        if Ta not in local:
            continue
        tdir = [k for k, v in L.HG2_TEMPS.items() if v == Ta][0]
        m, Q = local[Ta]["model"], local[Ta]["Q"]
        tr = L.hg2_test(tdir, "Mixed1")
        v, z = E.predict(tr, m, Q); msk = z >= 0.05
        X = _features(tr, z)[msk]; y = (tr["V"] - v)[msk]
        lam = 1e-3 * len(y)
        w = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ y)
        phys, hyb = [], []
        for name in HG2_CYCLES:
            if name == "Mixed1":
                continue
            d = L.hg2_test(tdir, name)
            if d is None or len(d["t"]) < MIN_S:
                continue
            v, z = E.predict(d, m, Q); mm = z >= 0.05
            vh = v + _features(d, z) @ w
            phys.append(float(1000 * np.sqrt(np.mean((v[mm] - d["V"][mm]) ** 2))))
            hyb.append(float(1000 * np.sqrt(np.mean((vh[mm] - d["V"][mm]) ** 2))))
        gb = None
        if Ta == 25:
            try:
                from sklearn.ensemble import HistGradientBoostingRegressor
                vt, zt = E.predict(tr, m, Q); kt = zt >= 0.05
                g_ = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0).fit(_features(tr, zt)[kt], (tr["V"] - vt)[kt])
                gl = []
                for name in HG2_CYCLES:
                    d = L.hg2_test(tdir, name)
                    if name == "Mixed1" or d is None or len(d["t"]) < MIN_S:
                        continue
                    v, z = E.predict(d, m, Q); mm = z >= 0.05
                    gl.append(float(1000 * np.sqrt(np.mean((v[mm] + g_.predict(_features(d, z))[mm] - d["V"][mm]) ** 2))))
                gb = r1(np.median(gl))
            except ImportError:
                gb = None
        out["per_temp"][str(Ta)] = {"n_test": len(phys), "physics_mV_median": r1(np.median(phys)), "hybrid_mV_median": r1(np.median(hyb)), "boosted_trees_mV_median": gb,
                                    "physics_mV_max": r1(max(phys)), "hybrid_mV_max": r1(max(hyb)),
                                    "improvement_pct": r1(100 * (1 - np.median(hyb) / np.median(phys)))}
    return out


def soc_ekf_block(local):
    """State-of-charge estimation (a BMS function) with an extended Kalman filter on the same cell model.
    Each unseen cycle starts with the filter told 70 % when the cell is full (a 30-point error), and the current
    sensor reads 1 % high. Truth: coulomb count from the known full charge with the true current."""
    out = {"start_error_pct": 30, "current_gain_error_pct": 1, "per_temp": {}}
    for Ta in (25, 40):
        if Ta not in local:
            continue
        tdir = [k for k, v in L.HG2_TEMPS.items() if v == Ta][0]
        m, Q = local[Ta]["model"], local[Ta]["Q"]
        rm, mx, tc, cc = [], [], [], []
        for name in HG2_CYCLES:
            if name == "Mixed1":
                continue
            d = L.hg2_test(tdir, name)
            if d is None or len(d["t"]) < MIN_S:
                continue
            truth = E.soc_trace(d, Q)
            dm = dict(d, I=d["I"] * 1.01)
            est = KF.ekf(dm, m, Q, z_init=0.70)
            ok = truth > 0.05; bad = np.flatnonzero(np.abs(est - truth) > 0.02)
            t_conv = int(bad[bad < 0.5 * len(truth)].max() + 1) if bad.size and (bad < 0.5 * len(truth)).any() else 0
            after = np.arange(len(truth)) > t_conv
            rm.append(100 * np.sqrt(np.mean((est - truth)[ok & after] ** 2))); mx.append(100 * np.max(np.abs(est - truth)[ok & after]))
            tc.append(t_conv)
            ccount = np.clip(0.70 + np.cumsum(dm["I"]) / 3600.0 / Q, 0, 1); cc.append(100 * np.sqrt(np.mean((ccount - truth)[ok] ** 2)))
            if Ta == 25 and name == "US06":
                out["trace_us06_25C"] = {"t": list(range(0, len(truth), 10)), "truth": _ds(truth, 10), "ekf": _ds(est, 10), "coulomb": _ds(ccount, 10)}
        out["per_temp"][str(Ta)] = {"n_test": len(rm), "ekf_rmse_pct_median": r1(np.median(rm), 2), "ekf_max_err_pct_worst": r1(max(mx), 2),
                                    "converge_s_median": int(np.median(tc)), "coulomb_count_rmse_pct_median": r1(np.median(cc), 1)}
    return out


def _thermal_sim(q, C, hA, Ta, T0):
    """Lumped cell: C dT/dt = q - hA (T - Ta), 1 s explicit steps (C/hA >> 1 s here)."""
    from scipy.signal import lfilter
    a = 1.0 - hA / C
    u = (q + hA * Ta) / C
    x = lfilter([0.0, 1.0], [1.0, -a], u, zi=[a * T0])[0]
    return x


def _fit_thermal(d, q):
    from scipy.optimize import minimize
    Ta, T0 = float(d["T"][0]), float(d["T"][0])
    f = lambda p: float(np.mean((_thermal_sim(q, math.exp(p[0]), math.exp(p[1]), Ta, T0) - d["T"]) ** 2))
    best = min((minimize(f, [math.log(c0), math.log(h0)], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-6, "maxiter": 2000})
                for c0 in (40, 80, 150) for h0 in (0.05, 0.2, 0.6)), key=lambda r: r.fun)
    return math.exp(best.x[0]), math.exp(best.x[1]), math.sqrt(best.fun)


def hg2_thermal(local):
    """Fit cell heat capacity C and chamber film conductance hA on one 25 degC cycle (LA92); predict the others.

    Two heat sources are scored: the engine's (I^2 R0 + v_p^2/R_p) and ohmic only (I^2 R0).
    """
    if 25 not in local:
        return None
    m = local[25]["model"]
    tr = L.hg2_test("25degC", "LA92")
    res = {"fit_on": "LA92 25 degC", "sensor": "AD592 on the can, +/-1 degC (dataset readme)", "variants": {}}
    for lab, eng in (("engine_heat", True), ("ohmic_only", False)):
        C, hA, e = _fit_thermal(tr, _heat(tr, m, eng))
        v = {"C_J_per_K": round(C, 1), "hA_W_per_K": round(hA, 3), "train_rmse_K": r1(e, 2), "tests": {}}
        for name in ["Dis_2C", "US06", "UDDS", "Mixed3", "Mixed8"]:
            d = L.hg2_test("25degC", name)
            if d is None or len(d["t"]) < 600:
                continue
            T = _thermal_sim(_heat(d, m, eng), C, hA, float(d["T"][0]), float(d["T"][0]))
            rise_m = float(np.max(d["T"]) - d["T"][0]); rise_p = float(np.max(T) - d["T"][0])
            v["tests"][name] = {"rmse_K": r1(np.sqrt(np.mean((T - d["T"]) ** 2)), 2), "rise_meas_K": r1(rise_m, 2),
                                "rise_model_K": r1(rise_p, 2), "rise_err_pct": r1(100 * (rise_p - rise_m) / rise_m) if rise_m > 0.3 else None}
            if name == "Dis_2C":
                v["trace_2C"] = {"t": list(range(0, len(T), 10)), "T_meas": _ds(d["T"], 10), "T_model": _ds(T, 10)}
        res["variants"][lab] = v
    res["tests"] = res["variants"]["engine_heat"]["tests"]
    return res


# ---------------- Q1-Q2 : Panasonic 18650PF ----------------
PAN_CYCLES = ["UDDS", "LA92", "US06", "HWFET", "NN", "Cycle_2", "Cycle_3", "Cycle_4"]


def pan_block():
    out = {"cell": "Panasonic NCR18650PF", "chemistry": "NCA", "Q_nom_Ah": 2.9,
           "source": "Kollmeyer (2018), University of Wisconsin-Madison, Mendeley Data wykht8y7tg", "train": "Cycle_1", "per_temp": {}}
    R0 = {}
    for tkey, Ta in sorted(L.PAN_TEMPS.items(), key=lambda kv: -kv[1]):
        tr = L.pan_test(tkey, "Cycle_1")
        if tr is None:
            continue
        Q = float(-np.sum(tr["I"]) / 3600.0)          # the training cycle runs from full to cut-off
        m = E.fit(tr, Q, K_BENCH); m0 = E.fit(tr, Q, 0.0)
        R0[Ta] = (float(np.mean(tr["T"])), m0["R25"])
        tests = {}
        for name in PAN_CYCLES:
            d = L.pan_test(tkey, name)
            if d is None or len(d["t"]) < MIN_S:
                continue
            tests[name] = {**E.rmse_mv(d, m, Q), "rmse20_mV": E.rmse_mv(d, m, Q, z_min=0.20)["rmse_mV"]}
        rm = [v["rmse_mV"] for v in tests.values()]; rm20 = [v["rmse20_mV"] for v in tests.values()]
        out["per_temp"][str(Ta)] = {"T_amb": Ta, "Q_used_Ah": r1(Q, 3), "fit": {"R25_mohm": r1(1000 * m["R25"], 2), "R_p_mohm": r1(1000 * m["R_p"], 2),
                                    "tau_p_s": m["tau_p"], "train_rmse_mV": r1(1000 * m["rmse"])}, "R0_at_T_mohm": r1(1000 * m0["R25"], 2),
                                    "n_test": len(tests), "test_rmse_mV_median": r1(np.median(rm)) if rm else None,
                                    "test_rmse_mV_max": r1(max(rm)) if rm else None, "test_rmse20_mV_median": r1(np.median(rm20)) if rm20 else None,
                                    "test_hours": r1(sum(v["hours"] for v in tests.values())),
                                    "tests": {k: {kk: r1(vv) for kk, vv in v.items()} for k, v in tests.items()}}
    band = [T for T in R0 if T >= 0]
    if len(band) >= 3:
        T = np.array([R0[t][0] for t in band]); R = np.array([R0[t][1] for t in band])
        k = float(-np.polyfit(T - 25, np.log(R), 1)[0])
        out["R_T_slope"] = {"fit_per_K": round(k, 4), "bench_per_K": K_BENCH, "ratio": round(k / K_BENCH, 2), "temps": sorted(band),
                            "note": "0-25 degC only (no warmer data in this set)"}
    return out


# ---------------- Q4 : ageing vs temperature ----------------
def _ea(x_cold, x_hot, T_cold, T_hot):
    """Apparent activation energy from a ratio of fade rates (hot/cold)."""
    return KB * math.log(x_hot / x_cold) / (1.0 / (T_cold + 273.15) - 1.0 / (T_hot + 273.15))


def nasa_block():
    cells = {}
    for i in range(13, 29):
        d = L.nasa_cell(f"RW{i}")
        if d is None:
            continue
        c = NF.fade_curve(d)
        T = float(d[d.step_id == "rw_discharge"].temperature_C.median())
        Imean = float((-d[d.step_id == "rw_discharge"].current_A).mean())
        cells[f"RW{i}"] = {"T_cell_median": r1(T), "I_mean_A": r1(Imean, 2), "Q0_Ah": r1(c[0, 1], 3), "n_ref": len(c),
                           "Ah_to_10pct": r1(NF.ah_to_fade(c, 0.10)), "Ah_to_15pct": r1(NF.ah_to_fade(c, 0.15)),
                           "power_law": {k: r1(v, 3) for k, v in (NF.power_law(c) or {}).items()},
                           "curve": [[r1(a), round(b / c[0, 1], 4)] for a, b in c]}
    if not cells:
        return None
    groups = {"2A_room": ["RW13", "RW14", "RW15", "RW16"], "2A_hot": ["RW21", "RW22", "RW23", "RW24"],
              "3.4A_room": ["RW17", "RW18", "RW19", "RW20"], "3.4A_hot": ["RW25", "RW26", "RW27", "RW28"]}
    pairs = []
    for cur in ("2A", "3.4A"):
        cold, hot = groups[f"{cur}_room"], groups[f"{cur}_hot"]
        Tc = float(np.mean([cells[c]["T_cell_median"] for c in cold])); Th = float(np.mean([cells[c]["T_cell_median"] for c in hot]))
        for frac in ("10", "15"):
            a = [cells[c][f"Ah_to_{frac}pct"] for c in cold if cells[c][f"Ah_to_{frac}pct"]]
            b = [cells[c][f"Ah_to_{frac}pct"] for c in hot if cells[c][f"Ah_to_{frac}pct"]]
            if a and b:
                pairs.append({"current": cur, "fade_pct": int(frac), "T_cold": r1(Tc), "T_hot": r1(Th),
                              "Ah_cold_mean": r1(np.mean(a)), "Ah_hot_mean": r1(np.mean(b)),
                              "Ea_eV": round(_ea(1 / np.mean(a), 1 / np.mean(b), Tc, Th), 3)})
    z = [c["power_law"]["z"] for c in cells.values() if c["power_law"]]
    return {"cell": "NASA randomized-usage 18650", "chemistry": "LCO", "Q_nom_Ah": 2.1,
            "source": "Bole, Kulkarni, Daigle (2014), NASA Ames Prognostics Data Repository, Randomized Battery Usage Data Set",
            "cells": cells, "pairs": pairs, "Ea_range_eV": [min(p["Ea_eV"] for p in pairs), max(p["Ea_eV"] for p in pairs)] if pairs else None,
            "fade_exponent_z": {"min": r1(min(z), 2), "median": r1(np.median(z), 2), "max": r1(max(z), 2)} if z else None}


def tum_block():
    cur = L.tum_capacity_curves()
    if not cur:
        return None
    cells = {}
    for cid, c in cur.items():
        arr = np.array(c["curve"]); q = arr[:, 1] / arr[0, 1]
        loss_at = lambda efc: float(1 - np.interp(efc, arr[:, 0], q))
        m = (arr[:, 0] > 0) & (1 - q > 0.005)
        z = float(np.polyfit(np.log(arr[m, 0]), np.log(1 - q[m]), 1)[0]) if m.sum() >= 3 else None
        cells[f"VTC-{cid}"] = {"T_chamber": c["T_chamber"], "C_dis": c["C_dis"], "C_ch": c["C_ch"], "Q0_Ah": r1(arr[0, 1], 3),
                              "EFC_max": r1(arr[-1, 0]), "loss_pct_at_1000EFC": r1(100 * loss_at(1000), 2) if arr[-1, 0] >= 1000 else None,
                              "fade_exponent_z": r1(z, 2), "curve": [[r1(a), round(b, 4)] for a, b in zip(arr[:, 0], q)]}
    pairs = []
    for cdis in (1, 10):
        sub = sorted([v for v in cells.values() if v["C_dis"] == cdis and v["loss_pct_at_1000EFC"]], key=lambda v: v["T_chamber"])
        for i in range(len(sub)):
            for j in range(i + 1, len(sub)):
                a, b = sub[i], sub[j]
                pairs.append({"C_dis": cdis, "T_cold": a["T_chamber"], "T_hot": b["T_chamber"], "loss_cold_pct": a["loss_pct_at_1000EFC"],
                              "loss_hot_pct": b["loss_pct_at_1000EFC"], "Ea_eV": round(_ea(a["loss_pct_at_1000EFC"], b["loss_pct_at_1000EFC"], a["T_chamber"], b["T_chamber"]), 3)})
    above = [p["Ea_eV"] for p in pairs if p["T_cold"] >= 20]
    # Arrhenius fit over 20-50 degC at 1C discharge
    s1 = [v for v in cells.values() if v["C_dis"] == 1 and v["loss_pct_at_1000EFC"]]
    ea_fit = None
    if len(s1) >= 3:
        x = np.array([1 / (v["T_chamber"] + 273.15) for v in s1]); y = np.log([v["loss_pct_at_1000EFC"] for v in s1])
        ea_fit = round(float(-np.polyfit(x, y, 1)[0] * KB), 3)
    return {"cell": "Sony/Murata US18650VTC5A", "chemistry": "NMC", "Q_nom_Ah": 2.5,
            "source": "Wildfeuer, Karger, Ayguel, Wassiliadis, Jossen, Lienkamp (2023), TUM, doi:10.14459/2023MP1713382 (paper: J. Power Sources 560, 232498)",
            "conditions": "DOD 20 %, mean SOC 40 %, 2C charge; 1C or 10C discharge; chamber 5/20/35/50 degC; check-ups at 20 degC",
            "cells": cells, "pairs": pairs, "Ea_fit_20_50C_1C_eV": ea_fit,
            "Ea_range_above_20C_eV": [min(above), max(above)] if above else None}


def implications(r):
    """What the measured values would do to design R-B if they replaced the engine's (sensitivity only)."""
    import bess_platform as b
    RB = {"cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "CuNi", "cooling": "liquid", "bal": "passive", "bms": "lowloss"}
    k_data = ((r.get("hg2") or {}).get("R_T_slope") or {}).get("fit_per_K")
    ea_data = (r.get("tum") or {}).get("Ea_fit_20_50C_1C_eV")
    old = (b.P["cool_scale"], b.P["R_T_slope"], b.EA_BAND_EV)
    out = {"design": "R-B", "basis_W_per_K": 10.7, "ambient_C": 40.0}
    try:
        b.P["cool_scale"] = 10.7 / b.FEM_G_TWIN
        base = b.duty_cycle_life(RB, None, 40.0, 1.0)
        out["engine"] = {"R_T_slope": b.P["R_T_slope"], "T_peak_hot_C": r1(base["T_peak_hot"], 2), "cycles_nom": r1(base["cycles_nom"], 0),
                         "cycles_band": [r1(base["cycles_lo"], 0), r1(base["cycles_hi"], 0)]}
        if k_data:
            b.P["R_T_slope"] = k_data
            alt = b.duty_cycle_life(RB, None, 40.0, 1.0)
            out["with_HG2_R_T_slope"] = {"R_T_slope": k_data, "T_peak_hot_C": r1(alt["T_peak_hot"], 2),
                                         "delta_K": r1(alt["T_peak_hot"] - base["T_peak_hot"], 2)}
            b.P["R_T_slope"] = old[1]
        for lab, kk in (("with_P42A_R_T_slope", ((r.get("p42a") or {}).get("R_T_slope_25_40") or {}).get("1C_median")), ("if_resistance_did_not_fall_with_heat", 0.0)):
            if kk is not None:
                b.P["R_T_slope"] = kk
                alt = b.duty_cycle_life(RB, None, 40.0, 1.0)
                out[lab] = {"R_T_slope": kk, "T_peak_hot_C": r1(alt["T_peak_hot"], 2), "delta_K": r1(alt["T_peak_hot"] - base["T_peak_hot"], 2)}
                b.P["R_T_slope"] = old[1]
        sig = ((r.get("p42a") or {}).get("spread_25C") or {}).get("R0_cv_pct_12_cells")
        if sig:
            old_sig = b.P["cell_sigma"]; b.P["cell_sigma"] = sig / 100.0
            try:
                alt = b.duty_cycle_life(RB, None, 40.0, 1.0); f_alt = b.build(RB)["f"]
            finally:
                b.P["cell_sigma"] = old_sig
            out["with_measured_cell_spread"] = {"cell_sigma_pct": sig, "engine_cell_sigma_pct": 100 * old_sig,
                                                "worst_branch_factor_p95": round(f_alt, 3), "engine_factor_p95": round(b.build(RB)["f"], 3),
                                                "T_peak_hot_C": r1(alt["T_peak_hot"], 2), "delta_K": r1(alt["T_peak_hot"] - base["T_peak_hot"], 2)}
        if ea_data:
            b.EA_BAND_EV = (round(ea_data, 3), 0.83)
            alt = b.duty_cycle_life(RB, None, 40.0, 1.0)
            out["with_TUM_Ea"] = {"Ea_eV": ea_data, "cycles": r1(alt["band"][f"{round(ea_data, 3):.2f}"]["cycles"], 0)}
    finally:
        b.P["cool_scale"], b.P["R_T_slope"], b.EA_BAND_EV = old
    out["reading"] = ("The resistance-vs-temperature slope is cell-specific (-0.003 to 0.03 /K across the four public cells here), which is why the engine uses the "
                      "value measured on our own P28A in bench test T3 (0.0124 /K); the same maker's P42A gives 0.0121 /K. If a cell's resistance did not fall "
                      "with heat at all, R-B's 40 degC peak would rise to the value above: still under 60 degC but inside the 3 degC margin, so T3 must be "
                      "repeated on every new cell type. Measured ageing rises with heat more slowly than Ea 0.33-0.83 eV, so the life band stays pessimistic.")
    return out


# ---------------- Molicel P42A (same maker as the P28A), McMaster/Stanford 2025 ----------------
SOC_PTS = [95, 85, 75, 65, 50, 35, 25, 15]


def p42a_block():
    H = L.p42a_hcgt()
    if not H:
        return None
    cells = sorted(H[25], key=lambda c: int(c[1:]))
    i50 = SOC_PTS.index(50)
    per_T = {}
    for T in sorted(H):
        row = {}
        for rate in ("cby2", "1C", "8C"):
            R = np.array([H[T][c]["r0"][rate]["discharge"][i50] for c in cells], float)
            row[rate] = {"R0_mean_mohm": r1(1000 * np.nanmean(R), 2), "cv_pct": r1(100 * np.nanstd(R) / np.nanmean(R), 1)}
        row["Tcell_mean"] = r1(np.mean([H[T][c]["Tcell_mean"] for c in cells]))
        per_T[str(T)] = row
    def slope(c, Ta, Tb, rate):
        Ra, Rb = H[Ta][c]["r0"][rate]["discharge"][i50], H[Tb][c]["r0"][rate]["discharge"][i50]
        return -math.log(Rb / Ra) / (H[Tb][c]["Tcell_mean"] - H[Ta][c]["Tcell_mean"])
    k1 = [slope(c, 25, 40, "1C") for c in cells]; k8 = [slope(c, 25, 40, "8C") for c in cells]; kc = [slope(c, 5, 25, "1C") for c in cells]
    fc = L.p42a_fresh_capacity()
    p1 = L.p42a_phase1()
    out = {"cell": "Molicel INR21700-P42A", "chemistry": "NMC/NCA high-power, 4.2 Ah", "maker_note": "same maker as our P28A; the P42A is in our cell library",
           "source": "Khan et al. (2025), High-power lithium-ion battery characterization dataset for stochastic battery modeling, Scientific Data, doi:10.1038/s41597-025-05725-y; OSF doi:10.17605/OSF.IO/9CEAV (McMaster / Stanford)",
           "hcgt_cells": len(cells), "per_temp_R0_50pct": per_T,
           "R_T_slope_25_40": {"1C_median": round(float(np.median(k1)), 4), "1C_range": [round(min(k1), 4), round(max(k1), 4)],
                               "8C_median": round(float(np.median(k8)), 4), "bench_P28A": K_BENCH},
           "R_T_slope_5_25_1C_median": round(float(np.median(kc)), 4),
           "R0_8C_vs_1C_at_25C_pct": r1(100 * (per_T["25"]["8C"]["R0_mean_mohm"] / per_T["25"]["1C"]["R0_mean_mohm"] - 1), 1),
           "spread_25C": {"R0_cv_pct_12_cells": per_T["25"]["1C"]["cv_pct"], "engine_cell_sigma_pct": 8.0,
                          "fresh_capacity_cv_pct_12_cells": r1(100 * fc.std() / fc.mean(), 2) if fc is not None else None}}
    if p1:
        Q = np.array([x["Q_Ah"] for x in p1]); R = np.array([x["R_1s_ohm"] for x in p1 if x["R_1s_ohm"]])
        med = np.median(R); mad = np.median(np.abs(R - med)) * 1.4826
        out["phase1_45_cells"] = {"n": len(p1), "capacity_mean_Ah": r1(Q.mean(), 3), "capacity_cv_pct": r1(100 * Q.std() / Q.mean(), 2),
                                  "R_1s_robust_cv_pct": r1(100 * mad / med, 1), "R_1s_cv_pct_all": r1(100 * R.std() / R.mean(), 1),
                                  "note": "1 A pulses logged at 1 s: the robust (median-absolute-deviation) spread is quoted; a few cells read high, which 1-s sampling and fixture contact can cause"}
    return out


def _p42a_prep(T, cell, Q):
    d = L.p42a_hcgt_trace(T, cell)
    soc, ocv = d["ocv_pts"]
    d["z0"] = float(np.median(np.array(soc) - np.array(d["q_at_ocv"]) / Q))
    return d, np.interp(E.Z_KNOTS, soc[::-1], ocv[::-1]).tolist()


def _sag_errors(d, v, I_min=12.0):
    """Voltage sag at the end of each discharge pulse above I_min: (model - measured) / measured, in %."""
    I = d["I"]; on = I < -I_min; out = []
    k = 0
    while k < len(I):
        if on[k]:
            j = k
            while j + 1 < len(I) and on[j + 1]: j += 1
            if k > 0 and j > k:
                sm = d["V"][k - 1] - d["V"][j]; sp = v[k - 1] - v[j]
                if sm > 0.05: out.append(100 * (sp - sm) / sm)
            k = j + 1
        else:
            k += 1
    return out


def p42a_burst_block():
    """Burst-current check on Molicel P42A (same maker as the P28A): high-rate pulses up to 8C (about 32 A, close to the
    28 A per cell of R-B's 140 A burst) at 5, 25 and 40 degC on 12 cells. The model is fitted on one cell at 25 degC
    (cell A2, with its measured OCV points) and replayed on the other cells and temperatures without refitting."""
    if not os.path.exists(os.path.join(L.P42A_DIR, "HCGT.mat")):
        return None
    import scipy.io as sio
    Q = 3.985
    names = sio.loadmat(os.path.join(L.P42A_DIR, "HCGT.mat"), squeeze_me=True, struct_as_record=False)["hcgt"].deg25C._fieldnames
    cells = sorted(names, key=lambda c: int(c[1:]))
    tr, o = _p42a_prep(25, "A2", Q)
    act = np.abs(tr["I"]) > 2.0                       # fit on the pulse windows (pulse + 120 s), as our bench pulse test T4 does
    tr["fit_mask"] = np.convolve(act.astype(float), np.ones(120), mode="full")[:len(act)] > 0
    m = E.fit(tr, Q, K_BENCH, z_min=0.03, ocv=o)
    res = {"train": "cell A2 at 25 degC, pulse windows only (each pulse and the 120 s after it), as in our bench pulse test", "Q_Ah": Q,
           "fit": {"R25_mohm": r1(1000 * m["R25"], 2), "R_p_mohm": r1(1000 * m["R_p"], 2), "tau_p_s": m["tau_p"]}, "per_temp": {}}
    for T in (25, 40, 5):
        rows = {"bench_k": [], "no_T_law": []}; rm = {"bench_k": [], "no_T_law": []}
        for c in cells:
            if T == 25 and c == "A2":
                continue
            d, oo = _p42a_prep(T, c, Q)
            for lab, k in (("bench_k", K_BENCH), ("no_T_law", 0.0)):
                mm = dict(m, ocv=oo, k=k)
                v, z = E.predict(d, mm, Q)
                big = (np.abs(d["I"]) > 12) & (z > 0.03)
                if big.any():
                    rm[lab].append(float(1000 * np.sqrt(np.mean((v[big] - d["V"][big]) ** 2))))
                rows[lab] += _sag_errors(d, v)
        res["per_temp"][str(T)] = {"cells": len(rm["bench_k"]), "pulses": len(rows["bench_k"]),
                                   "burst_rmse_mV_median": {k: (r1(np.median(v)) if v else None) for k, v in rm.items()},
                                   "sag_error_pct_median_abs": {k: r1(np.median(np.abs(v))) for k, v in rows.items()},
                                   "sag_error_pct_median_signed": {k: r1(np.median(v)) for k, v in rows.items()}}
    return res


def calce_block():
    if L.calce_test("DST", "T25") is None:
        return None
    Q = 2.0
    out = {"cell": "Samsung INR18650-20R", "chemistry": "NMC, 2.0 Ah", "source": "CALCE, University of Maryland (2014): INR 18650-20R dynamic tests (DST, FUDS, US06, BJDST at 0/25/45 degC)",
           "note": "only the chamber temperature is logged; each profile starts at 80 % or 50 % SOC after a full charge", "train": "DST_soc80", "per_temp": {}}
    R0 = {}
    for tkey, Ta in sorted(L.CALCE_TEMPS.items(), key=lambda kv: -kv[1]):
        tr = L.calce_test("DST", tkey, "soc80")
        m = E.fit(tr, Q, K_BENCH); m0 = E.fit(tr, Q, 0.0)
        R0[Ta] = (m0["R25"], m0["R_p"])
        tests = {}
        for prof in ("FUDS", "US06", "BJDST", "DST"):
            for soc in ("soc80", "soc50"):
                if prof == "DST" and soc == "soc80":
                    continue
                d = L.calce_test(prof, tkey, soc)
                if d is not None:
                    tests[f"{prof}_{soc}"] = {k: r1(v) for k, v in E.rmse_mv(d, m, Q).items()}
        rm = [v["rmse_mV"] for v in tests.values()]
        out["per_temp"][str(Ta)] = {"T_amb": Ta, "R0_at_T_mohm": r1(1000 * m0["R25"], 1), "Rp_at_T_mohm": r1(1000 * m0["R_p"], 1),
                                    "n_test": len(tests), "test_rmse_mV_median": r1(np.median(rm)), "test_rmse_mV_max": r1(max(rm)), "tests": tests}
    out["R0_change_25_to_45_pct"] = r1(100 * (R0[45][0] / R0[25][0] - 1), 1)
    out["R0_plus_Rp_change_25_to_45_pct"] = r1(100 * ((R0[45][0] + R0[45][1]) / (R0[25][0] + R0[25][1]) - 1), 1)
    out["R_T_slope_25_45"] = round(-math.log(R0[45][0] / R0[25][0]) / 20.0, 4)
    return out


def india_check():
    """Indian public cell data we looked at, and why it is or is not used as an independent check."""
    d = L.india_soc_dataset()
    out = {"searched": "Mendeley / Hugging Face (bsebench-org mirrors) for public measured Li-ion cell data from Indian labs, 13 Dec 2026",
           "found": [
               {"name": "EV Lithium Ion Battery Fault Diagnosis Dataset", "source": "Veeramsetty, Janagani, Pragnia (2024), SR Engineering College, Warangal; Mendeley t42ynjk936",
                "used": False, "why": "generated by a MATLAB battery model (simulation), so it cannot check a model"},
               {"name": "EV Lithium Ion Battery State of Charge Dataset", "source": "Veeramsetty, Keerthi Sri, Vinod Kumar (2026), SR University, Warangal; Mendeley 7dkmgbspfg",
                "used": False, "why": None}]}
    if d is not None:
        dis = d[d.Cycle_Type.astype(str).str.contains("dis")]
        cap = dis.groupby("Cycle_Number")["cummulative Ah"].max().values
        amb = sorted(set(np.round(d.Ambient_Temperature.unique(), 1).tolist()))
        out["found"][1].update(n_discharges=int(len(cap)), ambient_C=amb, first_capacity_Ah=r1(cap[0], 3), last_capacity_Ah=r1(cap[-1], 3),
                               why=(f"{len(cap)} discharges at {amb[0]:g} degC ambient, 1.5 A CC-CV charge and 2 A discharge: the same structure as NASA's 2008 "
                                    "B-series ageing cells (168 discharges at 24 degC), so we do not count it as independent Indian data"))
    out["india_in_the_model_instead"] = "Indian conditions enter through the 17-city IMD ambient scan (Studio, India section), not through cell data"
    return out


def verdict(r):
    lines = []
    h = r.get("hg2") or {}
    if h.get("per_temp", {}).get("25"):
        p = h["per_temp"]["25"]
        lines.append(f"HG2 (NMC) 25 degC: trained on 1 cycle, {p['n_test']} held-out cycles, median RMSE {p['test_rmse_mV_median']} mV "
                     f"({p['test_rmse20_mV_median']} mV above 20 % SOC)")
    if h.get("R_T_slope"):
        lines.append(f"HG2 resistance slope {h['R_T_slope']['fit_per_K']} /K vs bench {K_BENCH} /K (x{h['R_T_slope']['ratio']})")
    t = h.get("thermal") or {}
    if t.get("tests", {}).get("Dis_2C"):
        x = t["tests"]["Dis_2C"]
        lines.append(f"HG2 2C heating (C, hA fitted on LA92 only): measured +{x['rise_meas_K']} K, engine heat model +{x['rise_model_K']} K "
                     f"({x['rise_err_pct']:+} %); ohmic-only +{t['variants']['ohmic_only']['tests']['Dis_2C']['rise_model_K']} K")
    n = r.get("nasa") or {}
    if n.get("Ea_range_eV"):
        lines.append(f"NASA LCO: apparent Ea {n['Ea_range_eV'][0]} to {n['Ea_range_eV'][1]} eV (27 -> 45 degC)")
    u = r.get("tum") or {}
    if u.get("Ea_fit_20_50C_1C_eV") is not None:
        lines.append(f"TUM NMC: apparent Ea {u['Ea_fit_20_50C_1C_eV']} eV over 20-50 degC (1C discharge)")
    pp = r.get("p42a") or {}
    if pp.get("R_T_slope_25_40"):
        lines.append(f"Molicel P42A (same maker): R(T) slope {pp['R_T_slope_25_40']['1C_median']} /K (25-40 degC, 12 cells) vs our P28A bench {K_BENCH}; "
                     f"cell-to-cell R spread {pp['spread_25C']['R0_cv_pct_12_cells']} % vs our assumed 8 %")
    bb = (pp or {}).get("burst") or {}
    if bb.get("per_temp"):
        lines.append(f"P42A bursts to 8C, fitted on one cell at 25 degC: sag error {bb['per_temp']['25']['sag_error_pct_median_abs']['bench_k']} % (25 degC, other cells), "
                     f"{bb['per_temp']['40']['sag_error_pct_median_abs']['bench_k']} % at 40 degC with our R(T) law vs {bb['per_temp']['40']['sag_error_pct_median_abs']['no_T_law']} % without")
    cc = r.get("calce") or {}
    if cc.get("per_temp"):
        lines.append(f"CALCE INR-20R: {cc['per_temp']['25']['test_rmse_mV_median']} mV at 25 degC, {cc['per_temp']['45']['test_rmse_mV_median']} mV at 45 degC; R0 {cc['R0_change_25_to_45_pct']:+} % from 25 to 45 degC")
    hy = (h.get("hybrid") or {}).get("per_temp", {})
    if hy.get("25"):
        lines.append(f"Hybrid (physics + learned correction): HG2 25 degC unseen cycles {hy['25']['physics_mV_median']} -> {hy['25']['hybrid_mV_median']} mV")
    ek = (h.get("soc_ekf") or {}).get("per_temp", {})
    if ek.get("25"):
        lines.append(f"SOC estimator (EKF on our model), unseen cycles, 30-point wrong start + 1 % current error: {ek['25']['ekf_rmse_pct_median']} % RMSE after "
                     f"{ek['25']['converge_s_median']} s (coulomb counting stays {ek['25']['coulomb_count_rmse_pct_median']} % off)")
    im = r.get("implications_RB") or {}
    if im.get("with_measured_cell_spread"):
        lines.append(f"R-B with the measured 6 % cell spread: worst-branch factor {im['with_measured_cell_spread']['engine_factor_p95']} -> "
                     f"{im['with_measured_cell_spread']['worst_branch_factor_p95']}, peak {im['with_measured_cell_spread']['delta_K']:+} K")
    if im.get("with_HG2_R_T_slope"):
        lines.append(f"R-B 40 degC hot-cell peak: engine {im['engine']['T_peak_hot_C']} C, with HG2 slope {im['with_HG2_R_T_slope']['T_peak_hot_C']} C")
    if im.get("with_TUM_Ea"):
        lines.append(f"R-B 40 degC life: engine nominal {im['engine']['cycles_nom']} cycles, with TUM Ea {im['with_TUM_Ea']['cycles']} cycles")
    return lines


def main():
    av = L.available()
    av["tum_vtc5a"] = os.path.isdir(os.path.join(L.TUM_DIR, "cu"))
    av["p42a"] = os.path.exists(os.path.join(L.P42A_DIR, "HCGT.mat"))
    av["calce"] = bool(glob.glob(os.path.join(L.CALCE_DIR, "**", "*.parquet"), recursive=True))
    av["india"] = os.path.exists(os.path.join(L.INDIA_DIR, "soc.xlsx")) or os.path.exists(os.path.join(L.INDIA_DIR, "sheet_Sheet1.parquet"))
    if not all(av.values()):
        # Raw data (about 1.3 GB) is not in the repository: re-emit the committed result unchanged.
        print("public datasets not all present", av, "- run datasets/fetch_public_datasets.py; re-emitting committed", OUT)
        if os.path.exists(CACHED) and os.path.abspath(CACHED) != os.path.abspath(OUT):
            json.dump(json.load(open(CACHED)), open(OUT, "w"), indent=1)
        return json.load(open(OUT)) if os.path.exists(OUT) else None
    t0 = time.time()
    r = {"engine_constants": {"R_T_slope": K_BENCH, "Ea_band_eV": EA_BAND, "Ea_nominal_eV": EA_NOMINAL},
         "method": "Same equations as bess_platform: OCV(z) + R25*exp(-k(T-25))*I + v_p, one RC; heat I^2 R + v_p^2/R_p; "
                   "Arrhenius ageing. Fit on one cycle, score on every other cycle of the same cell.",
         "datasets_used": sorted(av)}
    r["hg2"] = hg2_block() if av["hg2"] else None
    r["panasonic"] = pan_block() if av["panasonic"] else None
    r["nasa"] = nasa_block() if av["nasa_rw"] else None
    r["tum"] = tum_block() if av["tum_vtc5a"] else None
    r["p42a"] = p42a_block() if av["p42a"] else None
    if r["p42a"]:
        r["p42a"]["burst"] = p42a_burst_block()
    r["calce"] = calce_block() if av["calce"] else None
    r["india"] = india_check() if av["india"] else None
    r["implications_RB"] = implications(r)
    r["verdict"] = verdict(r)
    r["seconds"] = round(time.time() - t0)
    json.dump(r, open(OUT, "w"), indent=1)
    for line in r["verdict"]:
        print(" -", line)
    print("wrote", OUT, f"in {r['seconds']} s")
    return r


if __name__ == "__main__":
    main()
