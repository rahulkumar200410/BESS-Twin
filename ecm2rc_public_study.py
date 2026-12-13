#!/usr/bin/env python3
"""Challenger study, public part: 2RC vs 1RC on a public HPPC test (Panasonic NCR18650PF, 25 C).

    python3 datasets/fetch_pan18650pf_hppc.py   (once: download + checksum + datasets/processed/pan18650pf_hppc25_pulses.json)
    python3 ecm2rc_public_study.py              ->  results_ecm_2rc_public.json

Companion of ecm2rc_study.py (bench T4 tables, cell B-02). Same models, same decision rule, a richer public test:
12 SOC levels (100 ... 15 %) x five 10 s discharge pulses (0.5, 1, 2, 4, 6C), each followed by a 1200 s rest, logged at
0.1 s during the pulse. Different cell (NCA, 2.9 Ah), so the parameters are NOT P28A values; the question is only
whether a second RC branch is supported by data that has a long rest, unlike our 150 s bench rests.

Model per pulse: V(t) = V_pre - dOCV(q) - I R0 [during the pulse] - sum_i v_i, v_i from zero (after 1200 s rest), exact
exponentials. V_pre = the measured rest voltage 1 s before the step. dOCV(q) is NOT fitted: its slope comes from the
pre-pulse rest voltages of neighbouring SOC blocks against charge drawn (independent of the fitted model).
Time constants ordered by construction (tau2 = tau1 + exp(b)). Stated noise 1 mV (BIC only).
Held-out tests (judged only on unseen points):
  A. current transfer: per SOC, fit on the 0.5, 1, 2C pulses, predict the 4C and 6C pulses;
  B. SOC transfer: RC shared over SOC, R0 per SOC; leave one SOC out; held-out R0 from its 1C pulse's first sample
     (0.1 s) only, then predict all its other points.
Decision rule (same as ecm2rc_study.py, written before running): 2RC better only if both held-out RMSEs drop by
>= 20 % and >= 0.5 mV AND both time constants are identifiable (bootstrap 90 % bands bounded away from the limits and
not overlapping). Engine unchanged either way.
"""
import json, math, os, sys, time
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "datasets", "processed", "pan18650pf_hppc25_pulses.json")
OUT = "results_ecm_2rc_public.json"
SIGMA = 0.001
TAU1_LIM = (0.05, 300.0); DTAU_LIM = (0.1, 20000.0); R_LIM = (1e-5, 0.2)
Q = 2.9


def load():
    D = json.load(open(DATA))
    blocks = [b for b in D["blocks"] if len(b["pulses"]) == 5]
    # dOCV slope (V/Ah) from the pre-pulse rest voltages of the first pulse of each block, against charge drawn
    qa = np.array([b["pulses"][0]["Ah_before"] for b in blocks]); va = np.array([b["pulses"][0]["V_pre"] for b in blocks])
    order = np.argsort(qa); qa, va = qa[order], va[order]
    def slope(q):
        k = int(np.clip(np.searchsorted(qa, q) - 1, 0, len(qa) - 2)); return (va[k + 1] - va[k]) / (qa[k + 1] - qa[k])
    cases = []
    for b in blocks:
        ps = []
        for p in b["pulses"]:
            t = np.array(p["t"]); V = np.array(p["V"]); d = p["dur_s"]; I = p["I_A"]
            ah = I * np.minimum(t, d) / 3600.0
            ps.append(dict(t=t, V=V, dur=d, I=I, on=t <= d + 1e-9, docv=slope(p["Ah_before"]) * ah, Vpre=p["V_pre"], C=p["C_rate"]))
        cases.append(dict(soc=b["soc_nominal"], pulses=ps))
    return D, cases


def pred(p, R0, rc):
    t, d, I = p["t"], p["dur"], p["I"]
    v = np.zeros_like(t)
    for R, tau in rc:
        a = R * I * (1.0 - np.exp(-np.minimum(t, d) / tau))
        v += np.where(p["on"], a, a * np.exp(-(t - d) / tau))
    return p["Vpre"] + p["docv"] - np.where(p["on"], I * R0, 0.0) - v


def rc_from(th, n):
    if n == 1: return [(math.exp(th[0]), math.exp(th[1]))]
    t1 = math.exp(th[1]); return [(math.exp(th[0]), t1), (math.exp(th[2]), t1 + math.exp(th[3]))]


def bounds(n, nR0):
    lo = [math.log(R_LIM[0])] * nR0 + [math.log(R_LIM[0]), math.log(TAU1_LIM[0])]
    hi = [math.log(R_LIM[1])] * nR0 + [math.log(R_LIM[1]), math.log(TAU1_LIM[1])]
    if n == 2: lo += [math.log(R_LIM[0]), math.log(DTAU_LIM[0])]; hi += [math.log(R_LIM[1]), math.log(DTAU_LIM[1])]
    return np.array(lo), np.array(hi)


STARTS = {1: [(0.005, 2.0), (0.005, 20.0), (0.005, 100.0)],
          2: [(0.004, 1.0, 0.004, 30.0), (0.004, 5.0, 0.004, 200.0), (0.004, 20.0, 0.004, 800.0)]}


def fit(cases, sel, n, yover=None, starts=None):
    """sel(ci, pi) -> boolean mask of points used, or None to skip the pulse. R0 per case, RC shared."""
    nR0 = len(cases); lo, hi = bounds(n, nR0)
    items = [(ci, pi, sel(ci, pi)) for ci, c in enumerate(cases) for pi in range(len(c["pulses"]))]
    items = [x for x in items if x[2] is not None and x[2].any()]
    def res(th):
        rc = rc_from(th[nR0:], n); out = []
        for ci, pi, m in items:
            p = cases[ci]["pulses"][pi]; y = yover[(ci, pi)] if yover else p["V"]
            out.append((pred(p, math.exp(th[ci]), rc) - y)[m])
        return np.concatenate(out) / SIGMA
    best = None
    for s in (starts or STARTS[n]):
        if starts: x0 = np.array(s)
        else:
            x0 = [math.log(0.02)] * nR0 + ([math.log(s[0]), math.log(s[1])] if n == 1 else [math.log(s[0]), math.log(s[1]), math.log(s[2]), math.log(s[3] - s[1])])
        r = least_squares(res, np.clip(x0, lo + 1e-9, hi - 1e-9), bounds=(lo, hi), xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=3000)
        if best is None or r.cost < best.cost: best = r
    th = best.x
    return dict(theta=th, R0=[math.exp(v) for v in th[:nR0]], rc=rc_from(th[nR0:], n), jac=best.jac,
                rms_mV=float(np.sqrt(np.mean((best.fun * SIGMA) ** 2)) * 1e3), npts=int(best.fun.size),
                at_bound=[bool(abs(v - l) < 1e-6 or abs(v - h) < 1e-6) for v, l, h in zip(th, lo, hi)])


rms = lambda e: float(np.sqrt(np.mean(np.square(e)))) * 1e3


def held_A(cases, n):
    rows = []
    for c in cases:
        f = fit([c], lambda ci, pi: np.ones(len(c["pulses"][pi]["t"]), bool) if pi < 3 else None, n)
        e = np.concatenate([pred(c["pulses"][pi], f["R0"][0], f["rc"]) - c["pulses"][pi]["V"] for pi in (3, 4)])
        rows.append(dict(soc=c["soc"], train_rms_mV=round(f["rms_mV"], 4), heldout_rms_mV=round(rms(e), 4)))
    return rows


def held_B(cases, n):
    rows = []
    for j, c in enumerate(cases):
        tr = [x for i, x in enumerate(cases) if i != j]
        f = fit(tr, lambda ci, pi: np.ones(len(tr[ci]["pulses"][pi]["t"]), bool), n)
        p1 = c["pulses"][1]                                          # 1C pulse: R0 from its first sample only
        R0 = (pred(p1, 0.0, f["rc"])[0] - p1["V"][0]) / p1["I"]
        e = [pred(p, R0, f["rc"]) - p["V"] for p in c["pulses"]]; e[1] = e[1][1:]
        rows.append(dict(soc=c["soc"], R0_mOhm=round(R0 * 1e3, 4), heldout_rms_mV=round(rms(np.concatenate(e)), 4)))
    return rows


def bootstrap(cases, n, f, B=100, seed=7, budget=None):
    key = dict(B=B, seed=seed, theta=[round(float(v), 9) for v in f["theta"]]); cache = f".cache_ecm2rc_public_{n}RC.json"
    done = []
    if os.path.exists(cache):
        c = json.load(open(cache)); done = c["reps"] if c.get("key") == key else []
    fits = {(ci, pi): pred(p, f["R0"][ci], f["rc"]) for ci, c in enumerate(cases) for pi, p in enumerate(c["pulses"])}
    resid = np.concatenate([fits[k] - cases[k[0]]["pulses"][k[1]]["V"] for k in fits])
    rng = np.random.default_rng(seed)
    draws = [{k: rng.choice(resid, size=len(v)) for k, v in fits.items()} for _ in range(B)]
    t0 = time.time()
    for b in range(len(done), B):
        g = fit(cases, lambda ci, pi: np.ones(len(cases[ci]["pulses"][pi]["t"]), bool), n, yover={k: fits[k] - draws[b][k] for k in fits}, starts=[f["theta"]])
        done.append(dict(taus=[t for _, t in g["rc"]], edge=bool(any(g["at_bound"][len(cases):]))))
        if budget and time.time() - t0 > budget: break
    json.dump(dict(key=key, reps=done), open(cache, "w"))
    if len(done) < B: return None
    T = np.array([d["taus"] for d in done])
    return dict(B=B, seed=seed, tau_p5_p50_p95=[[round(float(q), 3) for q in np.percentile(T[:, i], [5, 50, 95])] for i in range(T.shape[1])],
                fits_at_a_bound=int(sum(d["edge"] for d in done)))


def main():
    D, cases = load()
    allm = lambda ci, pi: np.ones(len(cases[ci]["pulses"][pi]["t"]), bool)
    if "--boot" in sys.argv:
        n = int(sys.argv[sys.argv.index("--boot") + 1]); r = bootstrap(cases, n, fit(cases, allm, n), budget=float(sys.argv[sys.argv.index("--boot") + 2]))
        print("complete" if r else "partial", r); return
    out = dict(study="2RC vs 1RC on a public HPPC test (challenger; engine unchanged)", data=D["source"], sha256=D["sha256"],
               cell="Panasonic NCR18650PF (NCA, 2.9 Ah) -- not the P28A", socs=[c["soc"] for c in cases], sigma_V=SIGMA,
               limits=dict(tau1_s=TAU1_LIM, tau2_minus_tau1_s=DTAU_LIM, R_ohm=R_LIM), models={})
    for n in (1, 2):
        full = fit(cases, allm, n); A = held_A(cases, n); B = held_B(cases, n)
        k = len(cases) + 2 * n; chi2 = (full["rms_mV"] / 1e3 / SIGMA) ** 2 * full["npts"]
        J = full["jac"][:, len(cases):]; C = np.linalg.pinv(J.T @ J); sd = np.sqrt(np.diag(C))
        out["models"][f"{n}RC"] = dict(
            shared_fit=dict(rc=[dict(R_mOhm=round(R * 1e3, 4), tau_s=round(t, 3)) for R, t in full["rc"]], rms_mV=round(full["rms_mV"], 4),
                            n_points=full["npts"], n_params=k, bic=round(chi2 + k * math.log(full["npts"]), 2),
                            R0_mOhm={str(c["soc"]): round(r * 1e3, 3) for c, r in zip(cases, full["R0"])}, at_bound=full["at_bound"]),
            rc_log_sd=[round(float(x), 4) for x in sd],
            heldout_A_current=A, heldout_A_rms_mean_mV=round(float(np.mean([r["heldout_rms_mV"] for r in A])), 4),
            heldout_B_soc=B, heldout_B_rms_mean_mV=round(float(np.mean([r["heldout_rms_mV"] for r in B])), 4),
            bootstrap=bootstrap(cases, n, full))
        assert out["models"][f"{n}RC"]["bootstrap"], "run --boot first"
        print(n, "RC", out["models"][f"{n}RC"]["shared_fit"]["rc"], out["models"][f"{n}RC"]["shared_fit"]["rms_mV"],
              "A", out["models"][f"{n}RC"]["heldout_A_rms_mean_mV"], "B", out["models"][f"{n}RC"]["heldout_B_rms_mean_mV"], flush=True)
    m1, m2 = out["models"]["1RC"], out["models"]["2RC"]; wins = {}
    for key in ("heldout_A_rms_mean_mV", "heldout_B_rms_mean_mV"):
        a, b = m1[key], m2[key]
        wins[key] = dict(rc1=a, rc2=b, rel_gain=round((a - b) / a, 4), abs_gain_mV=round(a - b, 4), clear=bool((a - b) >= 0.2 * a and (a - b) >= 0.5))
    bt = m2["bootstrap"]["tau_p5_p50_p95"]
    taus_ok = bool(bt[0][2] < bt[1][0] and bt[0][0] > TAU1_LIM[0] * 1.5 and bt[1][2] < DTAU_LIM[1] * 0.5 and m2["bootstrap"]["fits_at_a_bound"] <= 0.05 * m2["bootstrap"]["B"])
    better = all(w["clear"] for w in wins.values()) and taus_ok
    out["decision"] = dict(rule="2RC better only if both held-out tests improve by >= 20 % and >= 0.5 mV AND both taus identifiable",
                           heldout=wins, taus_identifiable=taus_ok, two_rc_better=better,
                           verdict="2RC better on this public test" if better else "2RC NOT shown better on this public test")
    json.dump(out, open(OUT, "w"), indent=1)
    print(out["decision"]["verdict"], wins, taus_ok)


if __name__ == "__main__":
    main()
