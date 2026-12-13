#!/usr/bin/env python3
"""Paired comparison of designs on the SAME 300 seeded Monte Carlo draws (seed 7).

The designs in the uncertainty study share every random draw, so their pass/fail outcomes are
paired, not independent. The right test is an exact McNemar (binomial sign) test on the draws where
the two designs disagree. Writes results_paired.json.   Run: python3 paired_study.py

    python3 paired_study.py               twin's 12.5 W/K-centred cooling range (original study) -> results_paired.json
    python3 paired_study.py --basis 10.7  cooling range scaled by 10.7 / 12.5 (the deck's design basis) -> results_paired_10p7.json
Same engine, seed and draws either way; only the cooling multiplier range differs (as in design_basis_extras_study.py).
"""
import json, math, sys
import bess_platform as b

DESIGNS = ["2a 4S4P (v2 pick)", "R-B 4S5P low-loss", "R-C 4S5P Ni low-loss"]
cfgs = json.load(open("configs/recommended.json"))["designs"]
BASIS = sys.argv[sys.argv.index("--basis") + 1] if "--basis" in sys.argv else "12.5"
if BASIS not in ("12.5", "10.7"): raise SystemExit("--basis must be 12.5 or 10.7")
RANGES = None
if BASIS == "10.7":
    RANGES = dict(b.uq_ranges()); lo, hi = RANGES["cool_scale"]; f = 10.7 / b.FEM_G_TWIN
    RANGES["cool_scale"] = (lo * f, hi * f)
OUT = "results_paired.json" if BASIS == "12.5" else "results_paired_10p7.json"

def draws(name):
    b.uncertainty(cfgs[name], n=300, seed=7, ranges=RANGES, keep_draws=True)
    return [(d["R4"], d["R4m"]) for d in b._UQ_DRAWS]

def mcnemar_exact(a_only, b_only):
    n = a_only + b_only
    if n == 0: return 1.0
    k = min(a_only, b_only)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

def cached(nm):
    """Draws are cached per design and basis (.cache_paired_*.json, git-ignored) so a long run can be split: --only <index>."""
    import os
    c = f".cache_paired_{BASIS}_{DESIGNS.index(nm)}.json"
    if os.path.exists(c): return [tuple(x) for x in json.load(open(c))]
    v = draws(nm); json.dump(v, open(c, "w")); return v

if "--only" in sys.argv:
    cached(DESIGNS[int(sys.argv[sys.argv.index("--only") + 1])]); sys.exit(0)
D = {nm: cached(nm) for nm in DESIGNS}
out = {"basis_W_per_K": float(BASIS), "cool_scale_range": (RANGES or b.uq_ranges())["cool_scale"], "n_draws": 300, "seed": 7, "test": "exact McNemar on discordant draws (paired), Holm-corrected over the pairs and metrics shown", "rows": []}
rows = []
for metric, idx in (("R4 (stays under 60 C)", 0), ("R4 with 3 K margin", 1)):
    for i in range(len(DESIGNS)):
        for j in range(i + 1, len(DESIGNS)):
            x = [d[idx] for d in D[DESIGNS[i]]]; y = [d[idx] for d in D[DESIGNS[j]]]
            both = sum(a and c for a, c in zip(x, y)); i_only = sum(a and not c for a, c in zip(x, y)); j_only = sum(c and not a for a, c in zip(x, y))
            rows.append(dict(metric=metric, a=DESIGNS[i], b=DESIGNS[j], p_a=sum(x) / 300, p_b=sum(y) / 300, a_only=i_only, b_only=j_only, both=both,
                             p_raw=mcnemar_exact(i_only, j_only)))
order = sorted(range(len(rows)), key=lambda k: rows[k]["p_raw"]); run = 0.0
for rank, k in enumerate(order):
    run = max(run, min(1.0, rows[k]["p_raw"] * (len(rows) - rank))); rows[k]["p_holm"] = run
out["rows"] = rows
json.dump(out, open(OUT, "w"), indent=1)
for r in rows:
    print(f'{r["metric"]:24s} {r["a"]:22s} vs {r["b"]:22s} {r["p_a"]:.3f} vs {r["p_b"]:.3f}  discordant {r["a_only"]}/{r["b_only"]}  p_holm={r["p_holm"]:.2e}')
