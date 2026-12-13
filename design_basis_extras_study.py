"""Design-basis extras: the Monte Carlo and the 640-design search funnel at the 10.7 W/K design basis.

    python3 design_basis_extras_study.py   ->  results_design_basis_extras.json

Part 1, Monte Carlo (300 seeded draws) of R-B (and R-C) centred on the 10.7 W/K design basis instead of the twin's 12.5 W/K.
Same engine, seed, number of draws and input ranges as results_uq_RB.json (bess_platform.uncertainty); the only
change is the cooling multiplier range, scaled by 10.7 / 12.5 so its centre is the 3D FEM plate value. Run for the
nominal coolant range (3-7 K) and the wider literature range (3-15 K). These are fractions of simulated scenarios
under stated assumption ranges, not measured probabilities.
"""
import json
import bess_platform as bp

DESIGN = "R-B 4S5P low-loss"
G_BASIS = 10.7


def cfg_of(name):
    c = json.load(open("configs/recommended.json"))["designs"][name]
    return {k: v for k, v in c.items() if not k.startswith("_")}


def scaled(ranges):
    r = dict(ranges); lo, hi = r["cool_scale"]; f = G_BASIS / bp.FEM_G_TWIN
    r["cool_scale"] = (lo * f, hi * f)
    return r


def summary(u):
    keys = ("n", "p_R3", "p_R4", "p_R4_margin", "p_R5", "p_R11", "p_all", "p_R4_ci95", "p_R4_margin_ci95", "T40_p5_p50_p95", "drivers_T40")
    return {k: u[k] for k in keys}


def search_at_basis():
    P = bp.P; keep = dict(P)
    try:
        P["cool_scale"] = keep["cool_scale"] * G_BASIS / bp.FEM_G_TWIN
        s = bp.design_search(); a = s["rows"]
    finally:
        P.clear(); P.update(keep)
    meets = [r for r in a if not r["fails"] and not r["marg"]]
    return dict(n=len(a), within_budget=sum(r["inr"] <= bp.DEFAULT_REQ["R7_inr"] for r in a),
                no_hard_failure_cost_ignored=sum(not [f for f in r["fails"] if f != "R7"] for r in a),
                budget_and_no_hard_failure=sum(not r["fails"] for r in a),
                meet_every_target=len(meets), meet_every_target_no_warning=sum(not r["warns"] for r in meets),
                qualifying=[dict(cfg=r["cfg"], inr=r["inr"], margin40=round(r["margin40"], 2), warns=r["warns"]) for r in meets],
                fail_count=dict(sorted(s["fail_count"].items(), key=lambda kv: -kv[1])))


def histogram(cfg, ranges):
    """Hot-day peak histogram of the nominal design-basis Monte Carlo, binned as the deck's native chart (0.5 K, capped at 60)."""
    import math
    bp.uncertainty(cfg, n=300, seed=7, ranges=ranges, keep_draws=True)
    pk = [min(x["T40"], 60.0) for x in bp._UQ_DRAWS]
    lo = math.floor(min(pk) * 2) / 2
    cats = [f"{lo + 0.5 * i:.1f}" for i in range(int((60.0 - lo) / 0.5) + 1)]
    cnt = [0] * len(cats)
    for v in pk: cnt[min(int((v - lo) / 0.5), len(cats) - 1)] += 1
    return dict(cats=cats, counts=cnt, n=len(pk), at_60=cnt[-1])


def climate_at_basis(cfg):
    """The 17-city India check (results_climate_RB.json) rerun at the 10.7 W/K design basis."""
    P = bp.P; keep = dict(P)
    try:
        P["cool_scale"] = keep["cool_scale"] * G_BASIS / bp.FEM_G_TWIN
        rows = bp.climate_check(cfg)
        scan = bp.record_heat_scan()
    finally:
        P.clear(); P.update(keep)
    return dict(rows=rows, summary=bp.climate_summary(rows), record_heat_scan=scan)


def main():
    cfg = cfg_of(DESIGN)
    nominal = bp.uq_ranges(); lit = bp.uq_ranges(lit_conservative=True)
    res = dict(design=DESIGN, G_basis_W_per_K=G_BASIS,
               cool_scale_range=dict(twin=nominal["cool_scale"], design_basis=scaled(nominal)["cool_scale"]),
               note="Fractions of 300 simulated hot days under stated ranges (seed 7), not measured probabilities. Same inputs as results_uq_RB.json except the cooling range, centred on 10.7 W/K.",
               nominal_coolant=summary(bp.uncertainty(cfg, n=300, seed=7, ranges=scaled(nominal))),
               wider_coolant=summary(bp.uncertainty(cfg, n=300, seed=7, ranges=scaled(lit))),
               R_C_nominal_coolant=summary(bp.uncertainty(cfg_of("R-C 4S5P Ni low-loss"), n=300, seed=7, ranges=scaled(nominal))),
               search=search_at_basis(),
               histogram_nominal=histogram(cfg, scaled(nominal)),
               climate=climate_at_basis(cfg))
    json.dump(res, open("results_design_basis_extras.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res["search"].items() if k != "qualifying"}))
    for k in ("nominal_coolant", "wider_coolant", "R_C_nominal_coolant"):
        s = res[k]; print(k, "R4", round(s["p_R4"] * 100, 1), s["p_R4_ci95"], "3K", round(s["p_R4_margin"] * 100, 1), s["p_R4_margin_ci95"], "T40", s["T40_p5_p50_p95"])


if __name__ == "__main__":
    main()
