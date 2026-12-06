"""Equal-budget AI check: does choosing the next simulation intelligently beat 21 evenly spaced simulations?

Both methods get exactly 21 physics runs to fit the same Gaussian-process model (gp_fit, same kernel and length-scale grid)
over the same two cooling inputs (cool_scale 0.5-2.0, coolant offset 2-15 K above ambient) for the 40 C mission, and both
are scored against the same 21 x 21 = 441 reference simulations with the 57 C target (60 C ceiling - 3 C preferred margin).

  * Fixed comparison: 3 evenly spaced cool_scale values x 7 evenly spaced coolant offsets (corners included).
  * Proposed: the project's active-learning loop (5 fixed starting points + 16 points chosen by the straddle rule).

"21 runs fit the model; 441 reference simulations evaluate agreement." Agreement means the model's call (meets / misses
the simulated thermal target) matches the physics engine's call; it is not a claim that a design is safe.

    python3 ai_baseline_study.py           -> results_ai_baseline.json   (R-B and R-C, about 1 minute)
"""
import json, math
import bess_platform as bp

H = bp.AI_THRESHOLD_C
N_TRUTH = 21


def truth(cfg):
    out = {}
    for i in range(N_TRUTH):
        for j in range(N_TRUTH):
            u = (i / (N_TRUTH - 1), j / (N_TRUTH - 1))
            out[u] = bp.ai_t40(cfg, *bp._ai_unscale(u))
    return out


def score(g, T):
    tp = tn = fp = fn = 0; se = 0.0; misses = []
    for u, t in T.items():
        m, s = bp.gp_predict(g, u)
        se += (t - m) ** 2
        phys_meets, model_meets = t <= H, m <= H
        if phys_meets and model_meets: tp += 1
        elif not phys_meets and not model_meets: tn += 1
        else:
            kind = "false_pass" if model_meets else "false_fail"
            if kind == "false_pass": fp += 1
            else: fn += 1
            x = bp._ai_unscale(u)
            misses.append(dict(kind=kind, cool_scale=round(x[0], 4), coolant_offset_K=round(x[1], 4), physics_peak_C=round(t, 3),
                               model_peak_C=round(m, 3), physics_distance_from_57C=round(t - H, 3)))
    n = len(T)
    return dict(reference_runs=n, agree=tp + tn, agreement=(tp + tn) / n, false_passes=fp, false_fails=fn, rmse_C=math.sqrt(se / n),
                largest_threshold_miss_C=max((abs(x["physics_distance_from_57C"]) for x in misses), default=0.0), disagreements=misses)


def fixed_grid(cfg):
    U = [(a / 2, b / 6) for a in range(3) for b in range(7)]
    y = [bp.ai_t40(cfg, *bp._ai_unscale(u)) for u in U]
    return U, y, bp.gp_fit(U, y)


def active(cfg):
    out = bp.ai_copilot(cfg, n_iter=16, grid=31)
    U = [tuple(s["u"]) for s in out["samples"]]; y = [s["T40"] for s in out["samples"]]
    return U, y, bp.gp_fit(U, y)


def main():
    designs = json.load(open("configs/recommended.json"))["designs"]
    res = dict(tool="BESS-Twin equal-budget AI comparison", target_C=H, inputs=bp.AI_SPACE, training_runs_each=21,
               reference_grid=f"{N_TRUTH} x {N_TRUTH}", note="Simulation only: agreement with the physics engine, not with hardware.",
               designs={})
    for name in ("R-B 4S5P low-loss", "R-C 4S5P Ni low-loss"):
        cfg = designs[name]; T = truth(cfg)
        meets = sum(1 for t in T.values() if t <= H)
        row = dict(reference_points_meeting_57C=meets, reference_points_missing_57C=len(T) - meets)
        for key, fn in (("fixed_3x7", fixed_grid), ("active_learning_21", active)):
            U, y, g = fn(cfg)
            sc = score(g, T); sc["training_runs"] = len(U); sc["length_scales"] = list(g["l"])
            sc["training_points"] = [[round(v, 4) for v in bp._ai_unscale(u)] for u in U]
            row[key] = sc
        res["designs"][name] = row
        a, f = row["active_learning_21"], row["fixed_3x7"]
        print(f"{name}: fixed 3x7 {f['agree']}/441 (false pass {f['false_passes']}, false fail {f['false_fails']}, "
              f"largest miss {f['largest_threshold_miss_C']:.3f} C); active learning {a['agree']}/441 "
              f"(false pass {a['false_passes']}, false fail {a['false_fails']}, largest miss {a['largest_threshold_miss_C']:.3f} C)")
    json.dump(res, open("results_ai_baseline.json", "w"), indent=1)


if __name__ == "__main__":
    main()
