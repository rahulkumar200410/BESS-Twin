"""India check, joint feasibility: can R-B still do the mission task in each city once the current is reduced?

    python3 india_joint_study.py   ->  results_india_joint.json

Why this study exists. climate_check() reports, per city, the full-current run and k3 = the current scale that keeps
the hottest cell 3 K under the 60 C ceiling (max_derate). k3 is a thermal-only number: it does not say whether the
module still delivers the R5 task (>= 480 s and >= 100 Wh) at that lower current. This study answers the joint question
with the engine's own current_range() (scan 30-100 % in 1 % steps, every edge refined by bisection to 0.05 %):
which current scales meet ALL of  t >= 480 s, Wh >= 100 in the first 480 s, and hottest cell <= 57 C  in the same run.

Basis: bench-calibrated cell (calib.json), cold plates at the 3D FEM's 10.7 W/K design basis (the deck headline basis),
coolant at the default offset above ambient, new cells and end-of-life cells, the M1 mission shape (140 A / 60 A) scaled by k.
Any k below 1 is a revised mission: whether the host aircraft can fly on it is the host owner's question, not the model's.

Independent sanity bound (task window only): two 20 s bursts plus 440 s of base current in 480 s carry 8.8889 Ah at k = 1,
so at most 16.8 V x 8.8889 Ah x k = 149.33 x k Wh can be delivered; a k below 0.670 can never reach 100 Wh.
Simulation only.
"""
import json, math
import bess_platform as bp

G_BASIS = 10.7
CFG = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")   # R-B


def task_charge_Ah(m, k=1.0, t_end=480.0):
    """Ah drawn in the first t_end seconds by the M1 waveform scaled by k (exact integral of the square wave)."""
    per = m["period_s"]; full = int(t_end // per); rem = t_end - full * per
    burst_t = full * m["burst_s"] + min(rem, m["burst_s"])
    return k * (burst_t * m["burst"] + (t_end - burst_t) * m["base"]) / 3600.0


def row(city, scen, T, age, REQ):
    cr = bp.current_range(CFG, None, REQ, T, age, horizon="task")
    d = bp.build(CFG, None); k3 = bp.max_derate(d, T, bp.MARGIN_K) if age == "new" else None
    at_k3 = None
    if k3 is not None and k3 < 1.0:
        m = bp.horizon_run(CFG, None, T, age, k=k3, horizon="task")
        at_k3 = dict(k=round(k3, 4), t=round(m["t"], 2), Wh=round(m["Wh"], 2), peak=round(m["Thot_max"], 2),
                     meets_energy=bool(m["Wh"] >= REQ["R5_Wh"] and m["t"] >= REQ["R5_s"]))
    iv = [dict(lo=i["lo"], hi=i["hi"], lo_binding=i["lo_binding"], hi_binding=i["hi_binding"],
               Wh_at_lo=round(i["at_lo"]["Wh"], 2), peak_at_hi=round(i["at_hi"]["peak"], 2)) for i in cr["intervals"]]
    o = cr["original"]
    if cr["original_ok"]: status = "meets at full current"
    elif iv: status = "meets only at reduced current"
    else: status = "no current meets energy and heat together"
    # refine: for 'no interval' rows, rescan at 0.25 % steps between the energy bound and 1.0 to make sure no narrow window was missed
    refined = None
    if not iv:
        kmin = REQ["R5_Wh"] / (16.8 * task_charge_Ah(d["mission"]))
        fine = bp.current_range(CFG, None, REQ, T, age, horizon="task", lo=max(0.30, math.floor(kmin * 100) / 100), hi=1.0, step=0.0025)
        refined = dict(step=0.0025, lo=fine["scan"]["lo"], n_intervals=fine["n_intervals"])
        if fine["n_intervals"]: status = "meets only at reduced current"; iv = [dict(lo=i["lo"], hi=i["hi"], lo_binding=i["lo_binding"], hi_binding=i["hi_binding"],
                                                                                    Wh_at_lo=round(i["at_lo"]["Wh"], 2), peak_at_hi=round(i["at_hi"]["peak"], 2)) for i in fine["intervals"]]
    return dict(city=city, scenario=scen, T_amb=T, age=age, status=status,
                full_current=dict(t=round(o["t"], 2), Wh=round(o["Wh"], 2), peak=round(o["peak"], 2), limiting=o["limiting"]),
                thermal_only_k3=at_k3, intervals=iv, refined_scan=refined)


def main():
    P = bp.P; keep = dict(P); REQ = dict(bp.DEFAULT_REQ)
    try:
        P["cool_scale"] = keep["cool_scale"] * G_BASIS / bp.FEM_G_TWIN
        rows = []
        for city, lat, lon, month, tn, tr in bp.CITY_CLIMATE:
            for scen, T in (("normal", tn), ("record", tr)):
                for age in ("new", "eol"):
                    rows.append(row(city, scen, T, age, REQ))
    finally:
        P.clear(); P.update(keep)
    summ = {}
    for scen in ("normal", "record"):
        for age in ("new", "eol"):
            r = [x for x in rows if x["scenario"] == scen and x["age"] == age]
            summ[f"{scen}_{age}"] = {s: [x["city"] for x in r if x["status"] == s] for s in
                                     ("meets at full current", "meets only at reduced current", "no current meets energy and heat together")}
    k3_short = [x["city"] for x in rows if x["age"] == "new" and x["scenario"] == "record" and x["thermal_only_k3"] and not x["thermal_only_k3"]["meets_energy"]]
    out = dict(design="R-B 4S5P low-loss", cfg=CFG, G_basis_W_per_K=G_BASIS, calibration=bp.CALIB_SOURCE and "calib.json",
               requirement=dict(t_s=REQ["R5_s"], Wh=REQ["R5_Wh"], hottest_cell_max_C=60.0 - bp.MARGIN_K),
               energy_bound=dict(task_Ah_at_k1=round(task_charge_Ah(bp.build(CFG, None)["mission"]), 4), V_max=16.8,
                                 Wh_ceiling_per_k=round(16.8 * task_charge_Ah(bp.build(CFG, None)["mission"]), 2)),
               rows=rows, summary=summ, record_new_thermal_derate_misses_energy=k3_short,
               note="k < 1 is a revised mission; the host's minimum burst/base current is unknown to the model. "
                    "Simulation only; city temperatures are IMD 1991-2020 normals and records (via each city's climate table).")
    json.dump(out, open("results_india_joint.json", "w"), indent=1)
    for k, v in summ.items(): print(k, {s: len(c) for s, c in v.items()})
    print("record day, new cells: thermal-only derate misses 100 Wh in", len(k3_short), "of 17:", ", ".join(k3_short))


if __name__ == "__main__":
    main()
