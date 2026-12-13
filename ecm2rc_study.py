#!/usr/bin/env python3
"""Challenger study: does a second RC branch (2RC) predict the P28A bench pulses better than one (1RC)?

    python3 bench/report_tables.py      (once: bench tables from the report PDF -> bench/report_tables.json)
    python3 ecm2rc_study.py             ->  results_ecm_2rc.json

A challenger only. The engine (bess_platform.py, web/engine.js), calib.json and every verdict keep the 1RC model.

Data. Bench test T4 on cell B-02 (bench report, Section 7): at 100, 50, 20 and 15 % SOC, 3 x (5 A for 30 s, 150 s rest)
then 2 A for 30 s, 150 s rest. Per pulse the sheet gives V before, at 1 s, at 30 s (under load), 5 s and 150 s into the
rest (multimeter, 1 mV resolution). The 10 % SOC run 1 is invalid in the report (OCV knee) and is shown separately only.
The 10 Hz logger CSVs are archived offline, so only these 16 points per SOC are available. "V before" of pulses 2-4 is a
second reading of the previous 150 s rest point and is not used twice; "V before" of pulse 1 (after a 30 min rest)
anchors the open-circuit voltage.

Model. V = OCV(q) - I R0 - sum_i v_i,  dv_i/dt = (I R_i - v_i) / tau_i, piecewise-constant current, exact exponential
update, RC states zero at the anchor. OCV(q) is NOT fitted: its shape comes from the independent T1 0.56 A discharge
(bench report Section 9, 2.748 Ah), shifted to the block's anchor voltage, so that the slow drift between pulses is not
free for the slow RC branch to absorb. Time constants are ordered by construction: tau2 = tau1 + exp(b) > tau1 > 0.

Two held-out tests (the model is judged only on points it did not see):
  A. current transfer: per SOC, fit on the three 5 A pulses (12 points), predict the 2 A pulse (4 points);
  B. SOC transfer: RC branch(es) shared across SOC, R0 per SOC; leave one SOC out, fit on the other three, then set
     the held-out R0 from its first 1 s point only and predict its other 15 points.
Decision rule (stated before running): 2RC counts as better only if, in BOTH tests, its held-out RMSE is at least 20 %
and at least 0.5 mV (half the meter resolution) below 1RC, AND its two time constants are identifiable: bootstrap 90 %
intervals bounded away from the search limits and not overlapping. Otherwise 1RC stays.
Identifiability: Jacobian correlation / condition number at the shared fit, a tau2 profile, and a residual bootstrap
(B = 200, seed 7). Reference row: the calibrated engine model (calib.json R25, soc_gain, R_p, tau_p) replayed, no fitting.
"""
import json, math, os, sys
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
TABLES = os.path.join(HERE, "bench", "report_tables.json")
OUT = "results_ecm_2rc.json"
SIGMA_V = 0.0005          # V: 1 mV meter resolution -> about 0.3 mV quantisation, plus reading noise (stated, not fitted)
TAU1_LIM = (0.2, 200.0)
DTAU_LIM = (0.1, 5000.0)
R_LIM = (1e-5, 0.1)
OBS = ("V_1s", "V_30s", "V_rest5", "V_rest150")
OBS_DT = dict(V_1s=1.0, V_30s=30.0, V_rest5=35.0, V_rest150=180.0)


def ocv_from_t1(T1, cap):
    q = np.array([r["I_A"] * r["t_min"] / 60.0 for r in T1]); v = np.array([r["V"] for r in T1])
    return lambda ah: float(np.interp(ah, q, v))


def block_case(b, t1v, cap):
    """Events and observations of one SOC block. Pulse k starts at 30 + 180 k s, lasts 30 s."""
    q0 = (1.0 - b["soc_actual"]) * cap
    anchor = b["pulses"][0]["V_before"]
    segs, obs = [], []
    for k, p in enumerate(b["pulses"]):
        ts = 30.0 + 180.0 * k
        segs.append((ts, ts + 30.0, p["I_A"]))
        for key in OBS:
            t = ts + OBS_DT[key]
            I = p["I_A"] if key in ("V_1s", "V_30s") else 0.0
            obs.append(dict(t=t, I=I, V=p[key], pulse=k + 1, key=key))
    ocv = lambda ah: t1v(q0 + ah) - t1v(q0) + anchor
    return dict(soc=b["soc_actual"], soc_target=b["soc_target"], segs=segs, obs=obs, ocv=ocv, valid=b["valid"])


def predict(case, R0, rc):
    """Voltage at each observation time, exact for piecewise-constant current. rc = [(R, tau), ...]."""
    out = []
    for o in case["obs"]:
        t = o["t"]; ah = 0.0; v = [0.0] * len(rc)
        for (a, b, I) in case["segs"]:
            if a >= t: break
            e = min(b, t)
            ah += I * (e - a) / 3600.0
            for i, (R, tau) in enumerate(rc):
                # charge during [a, e], then relax until t
                v_end = R * I * (1.0 - math.exp(-(e - a) / tau))
                v[i] += v_end * math.exp(-(t - e) / tau)
        r0 = R0(ah) if callable(R0) else R0          # callable: R0 as a function of charge drawn (engine-form fits)
        out.append(case["ocv"](ah) - o["I"] * r0 - sum(v))
    return np.array(out)


def rc_from(theta, n):
    """theta = [log R1, log tau1] or [log R1, log tau1, log R2, log dtau]; tau2 = tau1 + dtau (ordered)."""
    if n == 1: return [(math.exp(theta[0]), math.exp(theta[1]))]
    t1 = math.exp(theta[1]); return [(math.exp(theta[0]), t1), (math.exp(theta[2]), t1 + math.exp(theta[3]))]


def bounds(n, nR0):
    lo = [math.log(R_LIM[0])] * nR0 + [math.log(R_LIM[0]), math.log(TAU1_LIM[0])]
    hi = [math.log(R_LIM[1])] * nR0 + [math.log(R_LIM[1]), math.log(TAU1_LIM[1])]
    if n == 2:
        lo += [math.log(R_LIM[0]), math.log(DTAU_LIM[0])]; hi += [math.log(R_LIM[1]), math.log(DTAU_LIM[1])]
    return np.array(lo), np.array(hi)


STARTS = {1: [(0.004, 5.0), (0.004, 20.0), (0.004, 60.0)],
          2: [(0.002, 2.0, 0.003, 30.0), (0.002, 5.0, 0.003, 100.0), (0.003, 10.0, 0.002, 300.0), (0.003, 20.0, 0.003, 1000.0)]}


def theta0(n, start, nR0):
    th = [math.log(0.017)] * nR0
    if n == 1: th += [math.log(start[0]), math.log(start[1])]
    else: th += [math.log(start[0]), math.log(start[1]), math.log(start[2]), math.log(start[3] - start[1])]
    return np.array(th)


def fit(cases, masks, n, y_override=None, starts=None):
    """Least squares over several SOC cases: R0 per case, RC shared. masks[i] = boolean array of points used."""
    nR0 = len(cases); lo, hi = bounds(n, nR0)
    ys = y_override or [np.array([o["V"] for o in c["obs"]]) for c in cases]
    def res(th):
        rc = rc_from(th[nR0:], n)
        return np.concatenate([(predict(c, math.exp(th[i]), rc) - ys[i])[masks[i]] for i, c in enumerate(cases)]) / SIGMA_V
    best = None
    for s in (starts or STARTS[n]):
        x0 = np.clip(np.array(s) if starts else theta0(n, s, nR0), lo + 1e-9, hi - 1e-9)
        r = least_squares(res, x0, bounds=(lo, hi), x_scale=1.0, xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=4000)
        if best is None or r.cost < best.cost: best = r
    th = best.x
    return dict(theta=th, R0=[math.exp(v) for v in th[:nR0]], rc=rc_from(th[nR0:], n),
                rms_mV=float(np.sqrt(np.mean((best.fun * SIGMA_V) ** 2)) * 1e3), npts=int(best.fun.size), jac=best.jac,
                at_bound=[bool(abs(v - l) < 1e-6 or abs(v - h) < 1e-6) for v, l, h in zip(th, lo, hi)])


def rms(a): return float(np.sqrt(np.mean(np.square(a)))) * 1e3


def held_A(cases, n):
    rows = []
    for c in cases:
        m_tr = np.array([o["pulse"] <= 3 for o in c["obs"]])
        f = fit([c], [m_tr], n)
        e = predict(c, f["R0"][0], f["rc"]) - np.array([o["V"] for o in c["obs"]])
        rows.append(dict(soc=c["soc_target"], train_rms_mV=round(f["rms_mV"], 4), heldout_rms_mV=round(rms(e[~m_tr]), 4),
                         heldout_max_mV=round(float(np.max(np.abs(e[~m_tr]))) * 1e3, 3)))
    return rows


def held_B(cases, n):
    rows = []
    for j, c in enumerate(cases):
        tr = [x for i, x in enumerate(cases) if i != j]
        f = fit(tr, [np.ones(len(x["obs"]), bool) for x in tr], n)
        y = np.array([o["V"] for o in c["obs"]])
        # held-out R0 from the first 1 s point only (one point, one value), then predict the other 15
        e0 = predict(c, 0.0, f["rc"])[0] - y[0]; R0 = e0 / c["obs"][0]["I"]
        e = predict(c, R0, f["rc"]) - y
        rows.append(dict(soc=c["soc_target"], train_rms_mV=round(f["rms_mV"], 4), R0_from_1s_mOhm=round(R0 * 1e3, 4),
                         heldout_rms_mV=round(rms(e[1:]), 4), heldout_max_mV=round(float(np.max(np.abs(e[1:]))) * 1e3, 3)))
    return rows


def ident(f, n, nR0):
    J = f["jac"]; JTJ = J.T @ J
    w = np.linalg.eigvalsh(JTJ)
    try:
        C = np.linalg.inv(JTJ); sd = np.sqrt(np.diag(C)); corr = C / np.outer(sd, sd)
        rc_corr = corr[nR0:, nR0:]
        out = dict(cond=float(w[-1] / max(w[0], 1e-300)), log_sd_rc=[round(float(x), 4) for x in sd[nR0:]],
                   max_abs_corr_rc=round(float(np.max(np.abs(rc_corr - np.eye(len(rc_corr))))), 4))
    except np.linalg.LinAlgError:
        out = dict(cond=float("inf"))
    out["cond"] = float(f"{out['cond']:.4g}")
    return out


def bootstrap(cases, n, f, B=200, seed=7, budget_s=None):
    """Residual bootstrap of the shared fit (each replicate starts from the full-data fit). Progress is cached per
    model in the current folder (.cache_ecm2rc_<n>RC.json, keyed by B, seed and the fitted parameters), so the study
    can be run in short chunks; replicate i always uses the i-th draw of the seeded generator, so chunks repeat."""
    import time
    key = dict(B=B, seed=seed, theta=[round(float(v), 9) for v in f["theta"]])
    cache = f".cache_ecm2rc_{n}RC.json"
    done = []
    if os.path.exists(cache):
        c = json.load(open(cache))
        if c.get("key") == key: done = c["reps"]
    rng = np.random.default_rng(seed)
    ys = [np.array([o["V"] for o in c["obs"]]) for c in cases]
    fits = [predict(c, f["R0"][i], f["rc"]) for i, c in enumerate(cases)]
    resid = np.concatenate([fits[i] - ys[i] for i in range(len(cases))])
    draws = [[rng.choice(resid, size=len(ys[i]), replace=True) for i in range(len(cases))] for _ in range(B)]
    t0 = time.time()
    for b in range(len(done), B):
        yb = [fits[i] - draws[b][i] for i in range(len(cases))]
        g = fit(cases, [np.ones(len(y), bool) for y in ys], n, y_override=yb, starts=[f["theta"]])
        done.append(dict(taus=[t for _, t in g["rc"]], edge=bool(any(g["at_bound"][len(cases):]))))
        if budget_s and time.time() - t0 > budget_s: break
    json.dump(dict(key=key, reps=done), open(cache, "w"))
    if len(done) < B: return None
    T = np.array([d["taus"] for d in done])
    return dict(B=B, seed=seed, tau_p5_p50_p95=[[round(float(q), 3) for q in np.percentile(T[:, i], [5, 50, 95])] for i in range(T.shape[1])],
                fits_at_a_bound=int(sum(d["edge"] for d in done)))


def engine_reference(cases):
    """The calibrated engine model (one RC branch, R0 with the SOC rise), replayed on the bench pulses, nothing fitted."""
    cal = json.load(open(os.path.join(HERE, "calib.json")))
    rows = []
    for c in cases:
        R0 = cal["R25"] * (1.0 + cal["soc_gain"] * math.exp(-c["soc"] / 0.08))
        e = predict(c, R0, [(cal["R_p"], cal["tau_p"])]) - np.array([o["V"] for o in c["obs"]])
        rows.append(dict(soc=c["soc_target"], rms_mV=round(rms(e), 4), max_mV=round(float(np.max(np.abs(e))) * 1e3, 3)))
    return rows


def main():
    global DTAU_LIM
    if "--boot" in sys.argv:          # chunked run: only the bootstrap of one model (fills the cache)
        n = int(sys.argv[sys.argv.index("--boot") + 1])
        T = json.load(open(TABLES)); cap = T["T1_capacity_Ah"]; t1v = ocv_from_t1(T["T1"], cap)
        cases = sorted([c for c in (block_case(b, t1v, cap) for b in T["T4"]) if c["valid"]], key=lambda c: -c["soc"])
        r = bootstrap(cases, n, fit(cases, [np.ones(16, bool)] * len(cases), n), budget_s=float(sys.argv[sys.argv.index("--boot") + 2]))
        print("complete" if r else "partial", r); return
    T = json.load(open(TABLES)); cap = T["T1_capacity_Ah"]; t1v = ocv_from_t1(T["T1"], cap)
    allc = [block_case(b, t1v, cap) for b in T["T4"]]
    cases = sorted([c for c in allc if c["valid"]], key=lambda c: -c["soc"]); invalid = [c for c in allc if not c["valid"]]
    out = dict(study="2RC vs 1RC challenger on bench T4 pulses (cell B-02)", engine_model="1RC (unchanged)",
               data="bench/report_tables.json (T4 tables, report Section 7; OCV shape from T1, Section 9)",
               sigma_V=SIGMA_V, limits=dict(tau1_s=TAU1_LIM, tau2_minus_tau1_s=DTAU_LIM, R_ohm=R_LIM),
               points_per_soc=16, socs=[c["soc_target"] for c in cases], public_hppc="run separately: ecm2rc_public_study.py -> "
               "results_ecm_2rc_public.json (Panasonic NCR18650PF HPPC via its GitHub mirror; Mendeley and Hugging Face files not reachable)", models={})
    for n in (1, 2):
        name = f"{n}RC"
        full = fit(cases, [np.ones(16, bool)] * len(cases), n)
        A = held_A(cases, n); B = held_B(cases, n)
        k = len(cases) + 2 * n; N = full["npts"]
        chi2 = (full["rms_mV"] / 1e3 / SIGMA_V) ** 2 * N
        out["models"][name] = dict(
            shared_fit=dict(R0_mOhm={str(c["soc_target"]): round(r * 1e3, 4) for c, r in zip(cases, full["R0"])},
                            rc=[dict(R_mOhm=round(R * 1e3, 4), tau_s=round(t, 4)) for R, t in full["rc"]],
                            rms_mV=round(full["rms_mV"], 4), n_points=N, n_params=k,
                            bic=round(chi2 + k * math.log(N), 3), at_bound=full["at_bound"]),
            identifiability=ident(full, n, len(cases)),
            heldout_A_current=A, heldout_A_rms_mean_mV=round(float(np.mean([r["heldout_rms_mV"] for r in A])), 4),
            heldout_B_soc=B, heldout_B_rms_mean_mV=round(float(np.mean([r["heldout_rms_mV"] for r in B])), 4))
        if n == 2:
            prof = []
            for tau2 in (60.0, 100.0, 200.0, 400.0, 800.0, 1600.0, 3200.0):
                # tau2 held fixed (dtau bounds pinned), everything else refitted
                keep = DTAU_LIM; tau1 = full["rc"][0][1]
                DTAU_LIM = (max(tau2 - TAU1_LIM[1], 0.1), tau2 - TAU1_LIM[0])
                g = fit(cases, [np.ones(16, bool)] * len(cases), 2); DTAU_LIM = keep
                prof.append(dict(tau2_fixed_s=tau2, tau2_s=round(g["rc"][1][1], 2), rms_mV=round(g["rms_mV"], 4)))
            out["models"][name]["tau2_profile"] = prof
        out["models"][name]["bootstrap"] = bootstrap(cases, n, full)
        print(name, "shared rms", out["models"][name]["shared_fit"]["rms_mV"], "A", out["models"][name]["heldout_A_rms_mean_mV"],
              "B", out["models"][name]["heldout_B_rms_mean_mV"], "taus", out["models"][name]["bootstrap"]["tau_p5_p50_p95"], flush=True)
    out["engine_reference_1RC_calib"] = engine_reference(cases)
    out["invalid_10pct_run1"] = {f"{n}RC": round(fit(invalid, [np.ones(16, bool)], n)["rms_mV"], 4) for n in (1, 2)}
    m1, m2 = out["models"]["1RC"], out["models"]["2RC"]
    wins = {}
    for key in ("heldout_A_rms_mean_mV", "heldout_B_rms_mean_mV"):
        a, b = m1[key], m2[key]
        wins[key] = dict(rc1=a, rc2=b, rel_gain=round((a - b) / a, 4), abs_gain_mV=round(a - b, 4), clear=bool((a - b) >= 0.2 * a and (a - b) >= 0.5))
    bt = m2["bootstrap"]["tau_p5_p50_p95"]
    taus_ok = bool(bt[0][2] < bt[1][0] and bt[0][0] > TAU1_LIM[0] * 1.5 and bt[1][2] < DTAU_LIM[1] * 0.5 and m2["bootstrap"]["fits_at_a_bound"] <= 0.05 * m2["bootstrap"]["B"])
    better = all(w["clear"] for w in wins.values()) and taus_ok
    out["decision"] = dict(rule="2RC better only if both held-out tests improve by >= 20 % and >= 0.5 mV AND both taus identifiable",
                           heldout=wins, taus_identifiable=taus_ok, two_rc_better=better,
                           verdict=("2RC better on this data" if better else "2RC NOT shown better on this data; 1RC stays"))
    json.dump(out, open(OUT, "w"), indent=1)
    print(out["decision"]["verdict"], wins, "taus_ok", taus_ok)


if __name__ == "__main__":
    main()
