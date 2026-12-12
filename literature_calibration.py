"""Literature calibration of the Molicel P28A electrical model (electrical side only).

Compares the energy one bare cell delivers down to 3.2 V at 10/15/20/30 A with a
published independent test (Battery Mooch E-scores, as quoted on the Dampf-Piraten
forum "18650 thread", p.37), fits the cell resistance R25 with one parameter, and
re-runs R-B (new and aged, 40 degC) with the fitted value.

A pre-bench study: it always runs on the data-sheet / ASM values (BESS_CALIB=none), so it stays the
literature cross-check it was before the bench calibration (calib.json, Dec 2026) replaced R25 by the
measured 17.08 mOhm. The coolant offset is not touched (it stays an assumption, ASM).
Output: literature_calibration.json

    python3 literature_calibration.py
"""
import json, os
os.environ["BESS_CALIB"] = "none"     # pre-bench literature study: data-sheet and ASM values only
import numpy as np
from scipy.optimize import minimize_scalar
import bess_platform as bp

CELL = "Molicel P28A"
BARE = dict(cell=CELL, NS=1, NP=1, busbar="CuNi", cooling="single_air", bal="passive")
RB = dict(cell=CELL, NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
MEAS = {10: 7.9, 15: 7.0, 20: 6.4, 30: 4.6}          # Wh to 3.2 V, independent test
R5_S, R5_WH, T_MAX = 480.0, 100.0, 60.0
P = bp.P


def with_r25(R25, fn):
    keep = bp.CELLS[CELL]["R25"]
    bp.CELLS[CELL]["R25"] = R25
    try:
        return fn()
    finally:
        bp.CELLS[CELL]["R25"] = keep


def bare_run(I, R25=0.020, Tamb=23.0):
    def go():
        keep = P["R_ic_CuNi"]; P["R_ic_CuNi"] = 0.0            # bare cell, no busbar
        try:
            d = bp.build(BARE)
            return bp.sim(d, bp.CONST(I), Tamb, dt=0.5 if I < 3 else 0.25, t_limit=8 * 3600, temp_stop=False, trace=True)
        finally:
            P["R_ic_CuNi"] = keep
    r = with_r25(R25, go)
    c = np.array(r["curve"]); t, V = c[:, 0], c[:, 2]
    below = np.where(V < 3.2)[0]; n = below[0] if len(below) else len(V)
    tt, vv = np.r_[0, t[:n]], np.r_[V[0], V[:n]]
    return dict(Ah_end=r["Ah"], Wh_to3V2=float(np.trapezoid(vv * I, tt) / 3600), Tmax=r["Tavg_max"])


def rms_err(R25):
    e = [(bare_run(I, R25)["Wh_to3V2"] - w) / w for I, w in MEAS.items()]
    return float(np.sqrt(np.mean(np.square(e))))


def rb_runs(R25):
    def go():
        d = bp.build(RB); mp = bp.mission_profile(d["mission"]); out = {}
        for lab, T, eol in (("25C", 25.0, False), ("40C", 40.0, False), ("EOL25", 25.0, True), ("EOL40", 40.0, True)):
            s = bp.sim(d, mp, T, eol=eol, t_limit=R5_S)
            out[lab] = dict(Tpeak=round(float(s["Thot_max"]), 2), Wh=round(float(s["Wh"]), 1), Vmin=round(float(s["Vmin"]), 3),
                            t=float(s["t"]), t60=None if s["t60"] is None else float(s["t60"]))
        return out
    return with_r25(R25, go)


def task(q, k=1.0, amb=40.0):
    keep = (P["eol_cap"], P["eol_res"])
    P["eol_cap"], P["eol_res"] = q, 1.0 + (1.0 - q) / 0.2 * 0.5      # same ageing path as extra_studies.py
    bp._MC_CACHE.clear(); d = bp.build(RB)
    r = bp.sim(d, bp.mission_profile(d["mission"], k), amb, eol=True, t_limit=R5_S)
    P["eol_cap"], P["eol_res"] = keep; bp._MC_CACHE.clear()
    return r, (r["t"] >= R5_S - 1e-9 and r["Wh"] >= R5_WH and r["Thot_max"] < T_MAX)


def ageing(R25):
    def go():
        lo, hi = 0.85, 1.0
        for _ in range(16):
            q = (lo + hi) / 2; lo, hi = (lo, q) if task(q)[1] else (q, hi)
        qx = (lo + hi) / 2; sched = []
        for q in (0.9, 0.875, 0.85, 0.825, 0.8):
            ks = [i / 100 for i in range(70, 101) if task(q, i / 100)[1]]; km = max(ks) if ks else None
            r = task(q, km)[0] if km else None
            sched.append(dict(capacity=q, k=km, band=[min(ks), max(ks)] if ks else None,
                              peak=round(float(r["Thot_max"]), 2) if r else None, Wh=round(float(r["Wh"]), 1) if r else None))
        return dict(crossing=round(qx, 4), cycles=round(500 * ((1 - qx) / 0.2) ** 2), sched=sched)
    return with_r25(R25, go)


if __name__ == "__main__":
    res = minimize_scalar(rms_err, bounds=(0.018, 0.032), method="bounded", options={"xatol": 1e-4})
    Rfit = float(res.x)
    rows = []
    for I, w in MEAS.items():
        a, b = bare_run(I, 0.020)["Wh_to3V2"], bare_run(I, Rfit)["Wh_to3V2"]
        rows.append(dict(I_A=I, indep_Wh_to3V2=w, model_datasheetR_Wh=round(a, 4), err_datasheetR_pct=round((a - w) / w * 100, 4),
                         model_fittedR_Wh=round(b, 4), err_fittedR_pct=round((b - w) / w * 100, 4)))
    A, B = rb_runs(0.020), rb_runs(Rfit)
    out = dict(
        title="Literature calibration of the P28A electrical model (electrical side only; coolant offset stays ASM)",
        data=dict(
            independent_energy=dict(values_Wh={str(k): v for k, v in MEAS.items()}, cutoff_V=3.2,
                                    source="Battery Mooch E-scores for the P28A (Wh delivered at 10/15/20/30 A), as quoted on the Dampf-Piraten forum '18650 thread' p.37; the forum post states Mooch's 3.2 V basis. Secondary quote of a published test, not our measurement."),
            independent_capacity_056A=dict(measured_Ah=list(bp.INDEP_056) if hasattr(bp, "INDEP_056") else [2.745, 2.787], model_Ah=2.800,
                                           source="Battery Mooch, 4 cells at 0.56 A to 2.5 V (Budget Light Forum)"),
            datasheet=dict(DCIR_mOhm=20, note="10 A / 1 s; model R25 was set from this value")),
        fit=dict(parameter="R25 (cell DC resistance at 25 degC)", datasheet_mOhm=20.0, fitted_mOhm=round(Rfit * 1000, 2),
                 change_pct=round((Rfit / 0.020 - 1) * 100, 1), rms_err_datasheetR_pct=round(rms_err(0.020) * 100, 1),
                 rms_err_fittedR_pct=round(res.fun * 100, 1), rows=rows,
                 note="one-parameter least-squares fit of model Wh-to-3.2V against the four independent values; bare cell, 23 degC ambient, natural air cooling"),
        rb_impact={"datasheet_R25": A, "fitted_R25": B},
        ageing_and_derate={"datasheet_R25": ageing(0.020), "fitted_R25": ageing(Rfit)},
        verdict="Pre-bench literature study (run on data-sheet and ASM values). With the literature-fitted value, new R-B still passes on a 40 degC day, "
                "but the derate schedule must start much earlier. Superseded for R25 by the bench calibration (calib.json: 17.08 mOhm, "
                "cell B-02, T4 current edges); the 22.9 mOhm here is an effective value that absorbs what a 10-30 A continuous "
                "discharge adds beyond the DC step (heating, diffusion, test leads).")
    json.dump(out, open("literature_calibration.json", "w"), indent=1)
    print(json.dumps(out["fit"], indent=1))
