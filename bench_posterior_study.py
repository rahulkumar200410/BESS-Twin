#!/usr/bin/env python3
"""Challenger study: a bench posterior for the calibrated parameters, and what it does to the hot-day Monte Carlo.

    python3 bench/report_tables.py        (once: bench tables -> bench/report_tables.json)
    python3 bench_posterior_study.py      ->  calib_posterior.json, results_bench_posterior.json

calib.json is NOT replaced or edited; the engine keeps loading it. This study writes a separate calib_posterior.json.

Why. The uncertainty study draws every calibrated parameter from an engineering range around calib.json
(UQ_CAL_FACTORS in bess_platform.py, e.g. R_p x0.84-1.68, tau_p x0.68-1.70). Those widths were judged, not estimated.
Here they are estimated from the bench tables themselves.

Method (stated):
  * Data: the hand-logged tables of the bench report (bench/report_tables.json; the 10 Hz logger CSVs that produced
    calib.json are archived offline). Because the inputs differ, the table fit does not reproduce calib.json exactly;
    both are reported.
  * Model per test, engine form:
      T4 pulses (100/50/20/15 % SOC, 64 points): V = OCV(q) - I R0(soc, T) - v_p, one RC branch (R_p, tau_p),
         R0 = R25 exp(-R_T_slope (T - 25)) (1 + soc_gain exp(-soc / 0.08)), OCV shape from T1 (as in ecm2rc_study.py);
      T3 (4 readings): two-point slope ln(drop_room / drop_warm) / (T_warm - T_room);
      T2 heating (16 temperature readings): one node, C dT/dt = I^2 R(T, soc) + v_p^2 / R_p - G (T - T_air), measured
         current and air temperature interpolated; cp = C / 45.3 g (cell B-02, report Section 1);
      T5b strips: R = mean drop / 9.96 A over the strips the report used (Ni 4, Cu-Ni 2);
      T1: Q between the clamp/e-load (2.748 Ah) and logger (2.760 Ah) readings, uniform (instrument disagreement).
  * Posterior: bootstrap. T4 and T2: residual bootstrap (B = 400, seed 7) of the least-squares fit. T3: readings
    resampled within condition plus uniform +-0.5 mV meter quantisation on each voltage. T5b: strips resampled.
    Tests are independent, so replicate i of each test is combined into joint draw i (within a test the joint
    correlation is kept). This is a bootstrap approximation to a posterior, not a Bayesian (PyBOP) posterior:
    flat prior, no model-form error term; PyBOP was not used.
  * Recentring: the bench tables are a subset of what calib.json was fitted to, so each draw is applied to the engine
    as calib.json x (draw / table point estimate): the posterior SPREAD from the tables, centred on the published values.
Monte Carlo (R-B, 10.7 W/K design basis, M1, n = 300, seed 7, engine unchanged):
  (a) same engine function and seed as the published 53 % "keeps 3 K at 40 C" figure (results_design_basis_extras.json),
      with only the calibrated parameters' uniform ranges replaced by the posterior 95 % intervals;
  (b) joint posterior draws for the calibrated parameters, ASM inputs (coolant offset, plate conductance, cell spread)
      drawn from their unchanged ranges;
  (c) joint posterior draws only, ASM inputs at nominal: the bench-parameter share of the spread;
  (d), (e) as (b), (c) but NOT recentred: the draws are used as absolute values, centred on the table fit. The table
      fit and calib.json disagree (R_p, tau_p, soc_gain, cp); (d)/(e) show what that disagreement does.
"""
import json, math, os, sys, time
import numpy as np
from scipy.optimize import least_squares
import bess_platform as bp
import ecm2rc_study as e2

HERE = os.path.dirname(os.path.abspath(__file__))
TABLES = os.path.join(HERE, "bench", "report_tables.json")
OUT = "results_bench_posterior.json"
POST = "calib_posterior.json"
B, SEED = 400, 7
G_BASIS = 10.7
DESIGN = "R-B 4S5P low-loss"
CFG = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
M_CELL = 0.0453
SOC_W = 0.08


# ---------- T4: engine-form 1RC ----------
def t4_cases(T):
    cap = T["T1_capacity_Ah"]; t1v = e2.ocv_from_t1(T["T1"], cap)
    out = []
    for b in T["T4"]:
        if not b["valid"]: continue
        c = e2.block_case(b, t1v, cap); c["T"] = b["pulses"][0]["T_end_C"]; c["cap"] = cap; out.append(c)
    return sorted(out, key=lambda c: -c["soc"])


def t4_pred(c, th, slope):
    R25, Rp, tau, g = th
    R0 = lambda ah: R25 * math.exp(-slope * (c["T"] - 25.0)) * (1.0 + g * math.exp(-(c["soc"] - ah / c["cap"]) / SOC_W))
    return e2.predict(c, R0, [(Rp, tau)])


def t4_fit(cases, ys, slope, x0=None):
    lo = np.log([1e-3, 1e-4, 1.0, 1e-3]); hi = np.log([0.05, 0.05, 300.0, 5.0])
    def res(x):
        th = np.exp(x); return np.concatenate([t4_pred(c, th, slope) - y for c, y in zip(cases, ys)]) / e2.SIGMA_V
    starts = [x0] if x0 is not None else [np.log([0.017, 0.004, s, g]) for s in (8.0, 20.0) for g in (0.2, 1.0)]
    best = None
    for s in starts:
        r = least_squares(res, np.clip(s, lo + 1e-9, hi - 1e-9), bounds=(lo, hi), xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=3000)
        if best is None or r.cost < best.cost: best = r
    return best.x, float(np.sqrt(np.mean((best.fun * e2.SIGMA_V) ** 2)) * 1e3)


# ---------- T3: two-point slope ----------
def t3_slope(rows):
    room = [r for r in rows if r["condition"] == "Room temp"]; warm = [r for r in rows if r["condition"] == "Warm box"]
    dr = np.mean([r["V0"] - r["V_2s"] for r in room]); dw = np.mean([r["V0"] - r["V_2s"] for r in warm])
    return math.log(dr / dw) / (np.mean([r["T_end_C"] for r in warm]) - np.mean([r["T_end_C"] for r in room]))


def t3_boot(rows, rng):
    room = [r for r in rows if r["condition"] == "Room temp"]; warm = [r for r in rows if r["condition"] == "Warm box"]
    pick = lambda g: [dict(g[i], V0=g[i]["V0"] + rng.uniform(-5e-4, 5e-4), V_2s=g[i]["V_2s"] + rng.uniform(-5e-4, 5e-4))
                      for i in rng.integers(0, len(g), len(g))]
    return t3_slope(pick(room) + pick(warm))


# ---------- T2: one-node heating ----------
def t2_data(T):
    rows = T["T2"]
    t = np.array([r["t_s"] for r in rows]); Tc = np.array([r["T_cell_C"] for r in rows])
    cur = [(r["t_s"], r["I_A"]) for r in rows if r["I_A"] is not None and r["t_s"] > 0 and r["t_s"] <= 600]
    amb = [(r["t_s"], r["T_amb_C"]) for r in rows if r["T_amb_C"] is not None]
    It = np.array([a for a, _ in cur]); Iv = np.array([b for _, b in cur])
    At = np.array([a for a, _ in amb]); Av = np.array([b for _, b in amb])
    I = lambda s: 0.0 if s >= 600.0 else float(np.interp(s, It, Iv))
    Tair = lambda s: float(np.interp(s, At, Av))
    return t, Tc, I, Tair


def t2_sim(C, G, ecm, slope, data, dt=1.0):
    t_obs, Tc, I, Tair = data; R25, Rp, tau, g = ecm
    T = Tc[0]; vp = 0.0; soc = 1.0; s = 0.0; out = [T]; k = 1
    while k < len(t_obs):
        i = I(s); R = R25 * math.exp(-slope * (T - 25.0)) * (1.0 + g * math.exp(-soc / SOC_W))
        q = i * i * R + vp * vp / Rp
        T += dt * (q - G * (T - Tair(s))) / C
        vp += dt * (i * Rp - vp) / tau; soc -= i * dt / 3600.0 / 2.748; s += dt
        if abs(s - t_obs[k]) < 1e-9: out.append(T); k += 1
    return np.array(out)


def t2_fit(ecm, slope, data, y=None, x0=None):
    y = data[1] if y is None else y
    res = lambda x: (t2_sim(math.exp(x[0]), math.exp(x[1]), ecm, slope, data) - y)[1:]
    r = least_squares(res, x0 if x0 is not None else np.log([55.0, 0.055]), bounds=(np.log([10.0, 0.005]), np.log([500.0, 1.0])), xtol=1e-10, ftol=1e-10)
    return r.x, float(np.sqrt(np.mean(r.fun ** 2)))


# ---------- posterior ----------
def posterior(budget_s=None):
    T = json.load(open(TABLES)); cache = ".cache_bench_posterior.json"
    cases = t4_cases(T); ys = [np.array([o["V"] for o in c["obs"]]) for c in cases]
    slope0 = t3_slope(T["T3"])
    x4, rms4 = t4_fit(cases, ys, slope0); th4 = np.exp(x4)
    data2 = t2_data(T); x2, rms2 = t2_fit(th4, slope0, data2)
    ni = [r["drop_mV"] / 1e3 / r["I_A"] for r in T["T5b"] if r["used_in_calibration"] and r["material"] == "Ni"]
    cu = [r["drop_mV"] / 1e3 / r["I_A"] for r in T["T5b"] if r["used_in_calibration"] and r["material"] == "Cu-Ni"]
    point = dict(R25=th4[0], R_p=th4[1], tau_p=th4[2], soc_gain=th4[3], R_T_slope=slope0, cp_cell=math.exp(x2[0]) / M_CELL,
                 R_ic_Ni=float(np.mean(ni)), R_ic_CuNi=float(np.mean(cu)), Q_cell=(2.748 + 2.760) / 2)
    key = dict(B=B, seed=SEED, point={k: round(float(v), 10) for k, v in point.items()})
    reps = []
    if os.path.exists(cache):
        c = json.load(open(cache))
        if c.get("key") == key: reps = c["reps"]
    rng = np.random.default_rng(SEED)
    f4 = [t4_pred(c, th4, slope0) for c in cases]; r4 = np.concatenate([f - y for f, y in zip(f4, ys)])
    f2 = t2_sim(math.exp(x2[0]), math.exp(x2[1]), th4, slope0, data2); r2 = (f2 - data2[1])[1:]
    plan = []
    for i in range(B):   # every random number is drawn up front, so a chunked run repeats exactly
        plan.append(dict(e4=[rng.choice(r4, size=16) for _ in cases], e2=rng.choice(r2, size=len(r2)),
                         t3=int(rng.integers(0, 2**31)), ni=rng.choice(ni, size=len(ni)).tolist(), cu=rng.choice(cu, size=len(cu)).tolist(),
                         q=float(rng.uniform(2.748, 2.760))))
    t0 = time.time()
    for i in range(len(reps), B):
        p = plan[i]
        sl = t3_boot(T["T3"], np.random.default_rng(p["t3"]))
        xb, _ = t4_fit(cases, [f - e for f, e in zip(f4, p["e4"])], sl, x0=x4); tb = np.exp(xb)
        y2 = np.concatenate([[data2[1][0]], f2[1:] - p["e2"]])
        xb2, _ = t2_fit(tb, sl, data2, y=y2, x0=x2)
        reps.append(dict(R25=tb[0], R_p=tb[1], tau_p=tb[2], soc_gain=tb[3], R_T_slope=sl, cp_cell=math.exp(xb2[0]) / M_CELL,
                         R_ic_Ni=float(np.mean(p["ni"])), R_ic_CuNi=float(np.mean(p["cu"])), Q_cell=p["q"]))
        reps[-1] = {k: float(v) for k, v in reps[-1].items()}
        if budget_s and time.time() - t0 > budget_s: break
    json.dump(dict(key=key, reps=reps), open(cache, "w"))
    return point, reps, dict(T4_rms_mV=round(rms4, 4), T2_rms_K=round(rms2, 4), T2_G_W_per_K=round(math.exp(x2[1]), 5))


def post_json(point, reps, fitinfo):
    cal = json.load(open(os.path.join(HERE, "calib.json")))
    keys = ["Q_cell", "cp_cell", "R25", "R_p", "tau_p", "soc_gain", "R_T_slope", "R_ic_Ni", "R_ic_CuNi"]
    par = {}
    for k in keys:
        v = np.array([r[k] for r in reps]); f = v / point[k]
        par[k] = dict(calib_json=cal[k], table_point=float(f"{point[k]:.6g}"), boot_p2_5_p50_p97_5=[float(f"{q:.6g}") for q in np.percentile(v, [2.5, 50, 97.5])],
                      factor_p2_5_p97_5=[round(float(q), 4) for q in np.percentile(f, [2.5, 97.5])],
                      recentred_p2_5_p97_5=[float(f"{cal[k] * q:.6g}") for q in np.percentile(f, [2.5, 97.5])],
                      uq_cal_factor_range=bp.UQ_CAL_FACTORS.get("R25_scale" if k == "R25" else k))
    M = np.array([[r[k] / point[k] for k in keys] for r in reps]); C = np.corrcoef(np.log(M).T)
    return dict(note="Bootstrap posterior from the bench report tables (not the archived 10 Hz logs). calib.json is unchanged and stays the engine's "
                     "calibration; this file is for uncertainty studies only. Use as calib.json x factor (recentred).",
                method="residual bootstrap B=%d seed %d (T4, T2), resampled readings + meter quantisation (T3), resampled strips (T5b), "
                       "uniform instrument band (T1 Q); flat prior; not PyBOP" % (B, SEED),
                fit=fitinfo, parameters=par, factor_corr={"keys": keys, "matrix": [[round(float(x), 3) for x in row] for row in C]},
                draws_factor=[{k: round(r[k] / point[k], 6) for k in keys} for r in reps])


# ---------- Monte Carlo ----------
def scaled(r):
    r = dict(r); r["cool_scale"] = tuple(x * G_BASIS / bp.FEM_G_TWIN for x in r["cool_scale"]); return r


def summ(u):
    return dict(n=u["n"], p_R4=round(u["p_R4"], 4), p_R4_margin=round(u["p_R4_margin"], 4), p_R4_margin_ci95=[round(x, 4) for x in u["p_R4_margin_ci95"]],
                p_all=round(u["p_all"], 4), T40_p5_p50_p95=[round(x, 3) for x in u["T40_p5_p50_p95"]], drivers_T40=[(k, round(c, 3)) for k, c in u["drivers_T40"]])


def mc_draws(post, with_asm, n=300, seed=SEED, absolute=False):
    """Hot day (40 C, new cells, M1) with joint posterior draws; ASM inputs from their unchanged ranges or nominal."""
    cal = ({k: v["table_point"] for k, v in post["parameters"].items()} | {"Q_cell": post["parameters"]["Q_cell"]["table_point"]}) if absolute else bp.CALIB
    keep = dict(bp.P); keepR = bp.CELLS["Molicel P28A"]["R25"]; keepQ = bp.CELLS["Molicel P28A"]["Q"]
    rng = np.random.default_rng(seed + (1000 if with_asm else 0)); asm = {k: v for k, v in scaled(bp.uq_ranges()).items() if k in ("sink_offset_liquid", "cell_sigma", "cool_scale")}
    nominal_cool = keep["cool_scale"] * G_BASIS / bp.FEM_G_TWIN
    mcn = bp.MC_N; bp.MC_N = 4000; T40 = []
    try:
        for i in range(n):
            dr = post["draws_factor"][i % len(post["draws_factor"])]
            bp.P.clear(); bp.P.update(keep); bp.P["cool_scale"] = nominal_cool
            for k in ("cp_cell", "R_p", "tau_p", "soc_gain", "R_T_slope", "R_ic_Ni", "R_ic_CuNi"): bp.P[k] = cal[k] * dr[k]
            bp.CELLS["Molicel P28A"]["R25"] = cal["R25"] * dr["R25"]; bp.CELLS["Molicel P28A"]["Q"] = cal["Q_cell"] * dr["Q_cell"]
            if with_asm:
                for k, (lo, hi) in asm.items(): bp.P[k] = float(rng.uniform(lo, hi))
            d = bp.build(CFG); r = bp.sim(d, bp.mission_profile(d["mission"]), 40.0, dt=0.5)
            T40.append((r["Thot_max"], r["t60"] is None, d["T_MAX"]))
    finally:
        bp.P.clear(); bp.P.update(keep); bp.CELLS["Molicel P28A"]["R25"] = keepR; bp.CELLS["Molicel P28A"]["Q"] = keepQ; bp.MC_N = mcn; bp._MC_CACHE.clear()
    pk = np.array([t for t, _, _ in T40])
    return dict(n=n, p_R4=round(float(np.mean([ok for _, ok, _ in T40])), 4),
                p_R4_margin=round(float(np.mean([ok and tm - t >= bp.MARGIN_K for t, ok, tm in T40])), 4),
                T40_p5_p50_p95=[round(float(q), 3) for q in np.percentile(pk, [5, 50, 95])])


def ranges_a(post):
    rr = scaled(bp.uq_ranges())
    for k, v in post["parameters"].items():
        if k == "Q_cell": continue
        key = "R25_scale" if k == "R25" else k
        if key in rr: rr[key] = tuple(v["factor_p2_5_p97_5"]) if k == "R25" else tuple(v["recentred_p2_5_p97_5"])
    return rr


def mc_stages(post, only=None):
    """Each Monte Carlo stage is cached (.cache_bench_posterior_mc.json, keyed by the posterior) so it can run in short chunks."""
    cache = ".cache_bench_posterior_mc.json"; key = json.dumps(post["parameters"], sort_keys=True)
    st = {}
    if os.path.exists(cache):
        c = json.load(open(cache))
        if c.get("key") == key: st = c["st"]
    rr = ranges_a(post)
    run = dict(pub=lambda: summ(bp.uncertainty(CFG, n=300, seed=7, ranges=scaled(bp.uq_ranges()))),
               a=lambda: summ(bp.uncertainty(CFG, n=300, seed=7, ranges=rr)),
               b=lambda: mc_draws(post, True), c=lambda: mc_draws(post, False),
               d=lambda: mc_draws(post, True, absolute=True), e=lambda: mc_draws(post, False, absolute=True))
    for name, fn in run.items():
        if name in st or (only and name != only): continue
        st[name] = fn(); json.dump(dict(key=key, st=st), open(cache, "w"))
    st["ranges_a"] = rr
    return st


def main():
    if "--mc" in sys.argv:
        point, reps, fitinfo = posterior(); post = post_json(point, reps, fitinfo)
        st = mc_stages(post, only=sys.argv[sys.argv.index("--mc") + 1]); print({k: v for k, v in st.items() if k != "ranges_a"}); return
    if "--post" in sys.argv:   # chunked run: fill the bootstrap cache only
        _, reps, _ = posterior(budget_s=float(sys.argv[sys.argv.index("--post") + 1])); print("replicates", len(reps), "of", B); return
    point, reps, fitinfo = posterior()
    assert len(reps) == B
    post = post_json(point, reps, fitinfo); json.dump(post, open(POST, "w"), indent=1)
    stages = mc_stages(post)
    pub, a, b, c, rr = stages["pub"], stages["a"], stages["b"], stages["c"], stages["ranges_a"]
    shift = {k: round(v["table_point"] / v["calib_json"], 4) for k, v in post["parameters"].items()}
    out = dict(study="bench posterior (bootstrap of the report tables) and the hot-day Monte Carlo at 10.7 W/K", design=DESIGN, G_basis_W_per_K=G_BASIS,
               method=post["method"], recentring="engine value = calib.json x (bootstrap draw / table point estimate)", calib_json_unchanged=True,
               posterior=post["parameters"], fit=fitinfo,
               table_point_over_calib_json=shift,
               mc=dict(published_ranges=pub, a_posterior_95_as_uniform_ranges=a, b_joint_posterior_plus_asm_ranges=b, c_joint_posterior_asm_nominal=c,
                       d_table_centred_posterior_plus_asm_ranges=stages["d"], e_table_centred_posterior_asm_nominal=stages["e"],
                       ranges_used_in_a={k: [float(f"{x:.6g}") for x in v] for k, v in rr.items()}),
               reading=("fractions of 300 simulated hot days under stated ranges/draws (seed 7), not measured probabilities; "
                        "the posterior covers measurement and fit noise of the tables, not model-form error or cell-to-cell spread"))
    json.dump(out, open(OUT, "w"), indent=1)
    print("published", pub["p_R4_margin"], "(a)", a["p_R4_margin"], "(b)", b["p_R4_margin"], "(c)", c["p_R4_margin"], c["T40_p5_p50_p95"],
          "(d)", stages["d"], "(e)", stages["e"])
    for k, v in post["parameters"].items(): print(k, v["calib_json"], v["table_point"], v["factor_p2_5_p97_5"], v["uq_cal_factor_range"])


if __name__ == "__main__":
    main()
