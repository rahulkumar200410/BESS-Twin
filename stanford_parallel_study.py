#!/usr/bin/env python3
"""Challenger study: our parallel current-sharing rules against measured branch currents (Stanford ladder modules).

    python3 datasets/stanford_parallel.py     (once, needs the raw .mat files; writes the committed processed file)
    python3 stanford_parallel_study.py        ->  results_stanford_parallel.json

Engine unchanged. Data: 6 four-cell ladder modules at 25 C, 0.75C discharge, unaged LG M50T (NMC) and Samsung 50E (NCA),
interconnection resistance added between positions 0 / 1 / 3 mOhm (R0 / R1 / R3). Per-cell currents from calibrated
Hall sensors; their sum differs from the module current by up to about 12 % (closure recorded), so shares are
normalised by the sum of the four measured cell currents (a common gain error cancels; per-sensor error does not).
Measured: share of each position, and the factor f = max cell current / mean, (i) over 5-65 s into the discharge and
(ii) its maximum over the whole discharge (after 30 s).

Rules compared:
  1. The engine's inverse-resistance Monte Carlo (bess_platform.current_share_mc, cell spread 8 %, branch spread 15 %,
     p95): branch resistance = cell R + added R, branches independent (no ladder geometry).
  2. A ladder network (one solve, equal cell EMF): cells of equal resistance R_c, rail segments of resistance r between
     neighbouring positions on both rails, terminals at position 1. Only rho = r / R_c matters for the shares; rho is
     FITTED on the two R1 modules (one per chemistry) and PREDICTS the R3 modules with rho x 3 and the R0 modules with
     rho = 0 (held out). R_c implied by the fit = r / rho with r = the added 1 mOhm; stated, not measured.
Criterion (written before running; RESEARCH_LOG section 4, item 3): mean absolute share error on held-out modules, and no
under-prediction of the peak factor by the rule used for design.
"""
import json, math, os
import numpy as np
from scipy.optimize import minimize_scalar
import bess_platform as bp

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "datasets", "processed", "stanford_parallel_25C.json")
OUT = "results_stanford_parallel.json"


def ladder_shares(rho, n=4, neg_terminal_at_far_end=False):
    """Cell current shares of an n-cell ladder (positive terminal at position 1; negative terminal at position 1, or at
    position n for the cross / 'Z' layout), cell R = 1, rail segment r = rho."""
    # unknowns: node potentials P1..Pn, N1..Nn (N1 = 0 reference); load draws 1 A from P1 to N1 (discharge)
    if rho <= 0: return np.full(n, 1.0 / n)
    g = 1.0 / rho; G = np.zeros((2 * n, 2 * n)); b = np.zeros(2 * n)
    P = lambda k: k; N = lambda k: n + k
    def add(i, j, gg):
        G[i, i] += gg; G[j, j] += gg; G[i, j] -= gg; G[j, i] -= gg
    for k in range(n - 1): add(P(k), P(k + 1), g); add(N(k), N(k + 1), g)
    for k in range(n): add(P(k), N(k), 1.0)                       # cell: R = 1 (EMF equal, drops out of the shares)
    nt = N(n - 1) if neg_terminal_at_far_end else N(0)
    b[P(0)] -= 1.0; b[nt] += 1.0                                    # 1 A leaves at P1, returns at the negative terminal
    G[nt, :] = 0; G[nt, nt] = 1; b[nt] = 0                          # reference
    v = np.linalg.solve(G, b)
    i = np.array([-(v[P(k)] - v[N(k)]) for k in range(n)])          # current delivered by each cell
    return i / i.sum()


def measured(m):
    t = np.array(m["t_s"]); C = np.array(m["I_cell_A"]); S = C / C.sum(0)
    w = (t >= 5) & (t <= 65); late = t >= 30
    sh0 = S[:, w].mean(1); f0 = float(np.mean(S[:, w].max(0) * 4))
    fmax = float((S[:, late].max(0) * 4).max())
    return sh0, f0, fmax


def main():
    D = json.load(open(DATA)); mods = D["modules"]
    rows = {m["file"]: (m,) + measured(m) for m in mods}
    fits = {}
    for chem in ("NMC", "NCA"):
        m1 = next(r for r in rows.values() if r[0]["chemistry"] == chem and r[0]["R_added_mOhm"] == 1)
        res = minimize_scalar(lambda rho: float(np.sum((ladder_shares(rho) - m1[1]) ** 2)), bounds=(1e-4, 2.0), method="bounded", options=dict(xatol=1e-8))
        fits[chem] = dict(rho_per_mOhm=round(float(res.x), 6), implied_cell_R_mOhm=round(1.0 / float(res.x), 2),
                          fit_module=m1[0]["file"], fit_share_mae=round(float(np.mean(np.abs(ladder_shares(res.x) - m1[1]))), 4))
    out_rows, held = [], []
    cs, bs = bp.P["cell_sigma"], bp.P["branch_sigma"]
    for name, (m, sh0, f0, fmax) in rows.items():
        chem, R = m["chemistry"], m["R_added_mOhm"]
        rho = fits[chem]["rho_per_mOhm"] * R
        pl = ladder_shares(rho); Rc = fits[chem]["implied_cell_R_mOhm"] / 1e3
        mc = bp.current_share_mc(Rc, R / 1e3, 4, n=20000, seed=1)
        row = dict(module=name, chemistry=chem, R_added_mOhm=R, closure_p50=m["closure_p5_p50_p95"][1],
                   measured_shares_5_65s=[round(float(x), 4) for x in sh0], measured_f_5_65s=round(f0, 4), measured_f_max_discharge=round(fmax, 4),
                   ladder_shares=[round(float(x), 4) for x in pl], ladder_f=round(float(pl.max() * 4), 4),
                   ladder_share_mae=round(float(np.mean(np.abs(pl - sh0))), 4),
                   engine_mc_p95_f=round(mc["p95"], 4), engine_mc_mean_f=round(mc["mean"], 4),
                   role="fit" if R == 1 else "held out",
                   engine_p95_covers_f0=bool(mc["p95"] >= f0), engine_p95_covers_fmax=bool(mc["p95"] >= fmax),
                   ladder_covers_f0=bool(pl.max() * 4 >= f0 - 1e-9))
        out_rows.append(row); print(name, row["measured_f_5_65s"], row["measured_f_max_discharge"], "ladder", row["ladder_f"], "mae", row["ladder_share_mae"], "engine p95", row["engine_mc_p95_f"])
    ho = [r for r in out_rows if r["role"] == "held out"]
    rb = bp.build(dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"))
    out = dict(study="parallel current sharing: engine rules vs measured branch currents (Stanford ladder modules, challenger; engine unchanged)",
               data=D["source"], layout=D["layout"], fits=fits, modules=out_rows,
               heldout=dict(n=len(ho), share_mae_mean=round(float(np.mean([r["ladder_share_mae"] for r in ho])), 4),
                            ladder_under_predicts_f0=[r["module"] for r in ho if not r["ladder_covers_f0"]],
                            engine_p95_under_predicts_f0=[r["module"] for r in out_rows if not r["engine_p95_covers_f0"]],
                            engine_p95_under_predicts_fmax=[r["module"] for r in out_rows if not r["engine_p95_covers_fmax"]]),
               R_B_context=dict(design_f=round(rb["f"], 4), NP=5, R_ic_CuNi_mOhm=round(bp.P["R_ic_CuNi"] * 1e3, 3), cell_R25_mOhm=round(rb["cell"]["R25"] * 1e3, 3),
                                ladder_f_same_side_terminals=round(float(ladder_shares(bp.P["R_ic_CuNi"] / rb["cell"]["R25"], 5).max() * 5), 4),
                                ladder_f_opposite_terminals=round(float(ladder_shares(bp.P["R_ic_CuNi"] / rb["cell"]["R25"], 5, True).max() * 5), 4),
                                note="What-if for R-B, same ladder solve with the bench Cu-Ni strip (0.81 mOhm per segment) and the calibrated cell R25; "
                                     "the engine treats branches as independent with a random spread, not as a ladder"),
               limits="4-cell 21700 modules of other cells; Hall closure 0.88-1.13; equal-EMF static ladder; one chemistry-specific rho fitted on one module each")
    json.dump(out, open(OUT, "w"), indent=1)
    print("R-B ladder what-if", out["R_B_context"])
    print("held-out share MAE", out["heldout"]["share_mae_mean"], "| engine p95 under-predicts f0:", out["heldout"]["engine_p95_under_predicts_f0"], "| fmax:", out["heldout"]["engine_p95_under_predicts_fmax"])


if __name__ == "__main__":
    main()
