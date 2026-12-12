"""T2 heating test with the sensor lag modelled: how much of the fitted heat capacity is sensor lag?

    python3 bench/t2_sensor_lag_study.py          writes bench/t2_sensor_lag.json (about 2 min)

calibrate.py fits T2 with one thermal node, so the can-mounted NTC is assumed to read the cell instantly.
The NTC on cell B-02 was held with Kapton tape only (bench report, Sec. 2), so it lags. Here a second node
(the sensor, time constant tau_s) is added and C, G, tau_s are fitted to the same T2 log (bench report,
Sec. 5: 0-1200 s, 4.79 -> 4.30 A, 0.82 ohm resistor). The heat input uses the calib.json resistances, as
calibrate.py does. Then aged R-B is re-run on a 40 C day across the heat capacities the data supports.

Limits: one cell, 0.1 C readings at 30-60 s steps; reversible (entropic) heat is not modelled, as in
calibrate.py; the 180 s row was missed on the sheet and is taken from the logger CSV note (27.68 C).
"""
import copy, json, math, os, sys
import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import bess_platform as bp
import calibration_impact_study as cs

# T2, cell B-02 (bench report Sec. 5). 180 s: current = mean of neighbours, temperature from the logger CSV note
t  = np.array([0, 2, 30, 60, 120, 180, 240, 300, 360, 420, 480, 540, 600, 660, 720, 900, 1200.])
I  = np.array([4.79, 4.79, 4.73, 4.73, 4.66, 4.61, 4.57, 4.52, 4.50, 4.46, 4.38, 4.35, 4.30, 0, 0, 0, 0])
Tm = np.array([26.3, 26.4, 26.5, 26.7, 27.1, 27.68, 28.0, 28.5, 28.8, 29.2, 29.4, 29.7, 30.0, 29.9, 29.7, 29.2, 28.7])
Ta = np.array([26.7, 26.7, 26.7, 26.8, 26.9, 26.9, 26.9, 27.0, 27.0, 27.0, 27.1, 27.1, 27.2, 27.2, 27.2, 27.2, 27.3])
CAL = cs.CAL
M_CELL = 0.0453                     # B-02, 45.3 g on the 0.1 g scale (bench report Sec. 2)

def sim(C, G, tau_s, dt=0.5):
    ts = np.arange(0, 1200 + dt, dt); Tc = Ts = Tm[0]; out = []
    for x in ts:
        out.append(Ts)
        cur = np.interp(x, t, I) if x < 600 else 0.0
        R = CAL["R25"] * math.exp(-CAL["R_T_slope"] * (Tc - 25)) + CAL["R_p"]
        Tc += dt * (cur * cur * R - G * (Tc - np.interp(x, t, Ta))) / C
        Ts = Ts + dt * (Tc - Ts) / tau_s if tau_s > 0.5 else Tc
    return np.interp(t, ts, np.array(out))

def rms(C, G, tau): return float(math.sqrt(np.mean((sim(C, G, tau) - Tm) ** 2)))

def fit_fixed_tau(tau):
    r = minimize(lambda x: rms(x[0], x[1], tau) if x[0] > 1 and x[1] > 0 else 1e9, [57, 0.05],
                 method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-6, maxiter=4000))
    return dict(tau_s=tau, C_JK=round(r.x[0], 2), cp=round(r.x[0] / M_CELL), G_mWK=round(r.x[1] * 1000, 1), rms_K=round(r.fun, 3))

def main():
    profile = [fit_fixed_tau(tau) for tau in (0, 10, 20, 30, 40, 60, 90, 120)]
    r = minimize(lambda x: rms(*x) if x[0] > 1 and x[1] > 0 and x[2] >= 0 else 1e9, [50, 0.05, 60],
                 method="Nelder-Mead", options=dict(maxiter=8000, xatol=1e-3, fatol=1e-7))
    free = dict(tau_s=round(r.x[2], 1), C_JK=round(r.x[0], 2), cp=round(r.x[0] / M_CELL), G_mWK=round(r.x[1] * 1000, 1), rms_K=round(r.fun, 3))
    # supported range: fits whose RMS stays within 1.5x the best fit
    ok = [p for p in profile if p["rms_K"] <= 1.5 * free["rms_K"]]
    cp_lo, cp_hi = min(p["cp"] for p in ok), max(max(p["cp"] for p in ok), CAL["cp_cell"])
    keep = copy.deepcopy(bp.CALIB); runs = {}
    cases = {"calib.json (cp 1246)": {}, f"cp {free['cp']} (2-node best)": dict(cp_cell=float(free["cp"])),
             f"cp {cp_lo} (low edge)": dict(cp_cell=float(cp_lo)),
             f"cp {free['cp']} + R25 18.8 mOhm": dict(cp_cell=float(free["cp"]), R25=0.0188),
             f"cp {cp_lo} + R25 18.8 mOhm + Q 2.748 Ah": dict(cp_cell=float(cp_lo), R25=0.0188, Q_cell=2.748),
             "cp 950 (pre-bench, for comparison)": dict(cp_cell=950.0)}
    for k, kw in cases.items():
        bp.load_calibration(cs.cal(**kw))
        runs[k] = dict(inputs=kw, RB_new_40C=cs.row(cs.RB, 40.0, "new"), RB_eol_40C=cs.row(cs.RB, 40.0, "eol"),
                       RB_eol40_current_for_3K=round(bp.what_if_current(cs.RB, None, None, 40.0, "eol").get("k") or 0, 4))
    bp.load_calibration(keep)
    supported = [v for k, v in runs.items() if "pre-bench" not in k]
    out = dict(
        tool="BESS-Twin T2 sensor-lag study", data="bench report Sec. 5 (cell B-02, T2), calib.json resistances",
        note="Simulation of the module; the coolant offset (+5 C) is still ASM. Reversible heat not modelled.",
        one_node_fit=profile[0], two_node_free_fit=free, profile_fixed_tau=profile,
        supported_cp_range=[cp_lo, cp_hi], supported_rule="fits with RMS <= 1.5 x the best two-node fit, plus calib.json",
        cp_950_needs_tau_s=next((p["tau_s"] for p in sorted(profile, key=lambda p: abs(p["cp"] - 950))), None),
        RB_runs=runs,
        summary=dict(
            RB_new_40C_peak_range=[min(v["RB_new_40C"]["peak"] for v in supported), max(v["RB_new_40C"]["peak"] for v in supported)],
            RB_eol_40C_peak_range=[min(v["RB_eol_40C"]["peak"] for v in supported), max(v["RB_eol_40C"]["peak"] for v in supported)],
            RB_eol_40C_completes_600s_in_every_supported_case=all(not v["RB_eol_40C"]["hit_ceiling"] for v in supported),
            RB_eol40_current_for_3K_range=[min(v["RB_eol40_current_for_3K"] for v in supported), max(v["RB_eol40_current_for_3K"] for v in supported)]))
    path = os.path.join(HERE, "t2_sensor_lag.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(dict(free=free, supported_cp=out["supported_cp_range"], summary=out["summary"]), indent=1, ensure_ascii=False))
    print("wrote", path)

if __name__ == "__main__":
    main()
