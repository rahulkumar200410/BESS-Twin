"""Mission replay: does a real multirotor power profile change the module verdict that the square-wave mission M1 gives?

    python3 datasets/airlab_flights.py     (once: fetch + process the CMU AirLab flights)
    python3 flight_replay_study.py         ->  results_flight_replay.json

Question. M1 (140 A for 20 s every 300 s on 60 A) is a stated design envelope, not a measured load. Real flights vary:
take-off and landing peaks, payload, wind. If R-B is run on real flight-shaped power at the same average power, does the
hottest cell get hotter or cooler than under M1, and does any verdict (R4 headroom, R5 energy/time) or the R-B vs R-C
choice change?

Data. 196 route flights of a DJI Matrice 100 (CMU AirLab, CC BY 4.0; datasets/airlab_flights.py). Another platform and a
6S pack: we use the SHAPE of its power demand, never its absolute numbers as a prediction for any aircraft.

Transformation (stated, not hidden). One global factor s scales every flight's power so that the MEDIAN flight's mean power
equals M1's mean power on R-B (first 480 s, 40 C, new cells, power measured on the module terminals); every flight keeps
its own relative intensity (payload, speed). Two replays per flight:
  (a) native: the flight's own duration, from full charge, compared with M1's square wave rescaled to the SAME mean power
      and run for the SAME duration -> the effect of shape alone (delta hottest-cell temperature);
  (b) back-to-back sorties: the same scaled flight repeated without rest until the module stops -> task verdict
      (>= 480 s, >= 100 Wh in the first 480 s, hottest cell <= 57 C) and full-run peak, as for M1.
Power -> current. The engine is current-driven, so P(t) = V_module(t) x I(t) is solved by fixed-point iteration on the
engine's own module voltage (start V = 14.4 V; repeat until the current changes < 0.1 %); a run that stops early is reported
with the unmet energy. Engine, calib.json and the 10.7 W/K design basis are unchanged. Simulation only.
"""
import csv, gzip, json, math, os, statistics, sys
import bess_platform as bp

G_BASIS = 10.7
AMB = 40.0
DESIGNS = {
    "R-B 4S5P low-loss": dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"),
    "R-C 4S5P Ni low-loss": dict(cell="Molicel P28A", NS=4, NP=5, busbar="Ni", cooling="liquid", bal="passive", bms="lowloss"),
    "2a 4S4P (v2 pick)": dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="active", bms="standard"),
}
HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.join(HERE, "datasets", "processed", "airlab_flights_1s.csv.gz")
SUMMARY = os.path.join(HERE, "datasets", "processed", "airlab_flight_summary.csv")


def load():
    fl = {}
    with gzip.open(SERIES, "rt") as f:
        for r in csv.DictReader(f): fl.setdefault(int(r["flight"]), []).append(float(r["P_W"]))
    meta = {int(r["flight"]): r for r in csv.DictReader(open(SUMMARY))}
    return fl, meta


def run_power(d, Pw, amb, eol, t_limit, repeat):
    """Replay a 1-s power series (W, module terminals) through the unchanged engine; P = V x I solved by fixed point."""
    n = len(Pw); NS = d["NS"]
    Pat = (lambda k: Pw[k % n]) if repeat else (lambda k: Pw[k] if k < n else None)
    V = None; I_prev = None
    for it in range(12):
        Vs = V
        def prof(t, Vs=Vs):
            k = int(t)
            p = Pat(k)
            if p is None: return None
            v = Vs[min(k, len(Vs) - 1)] if Vs else NS * 3.6
            return p / v
        m = bp.sim(d, prof, amb, t_limit=t_limit, eol=eol, trace=True, peak_time=True)
        # trace rows every 4 steps of 0.25 s = every 1 s: (t, Thot, V_module)
        V = [NS * 3.6] + [row[2] for row in m["curve"]]
        I_now = [Pat(k) / V[k] for k in range(min(len(V), int(m["t"])))] if m["t"] >= 1 else []
        if I_prev is not None and I_now and len(I_now) == len(I_prev):
            if max(abs(a - b) / max(abs(b), 1e-6) for a, b in zip(I_now, I_prev)) < 1e-3: break
        I_prev = I_now
    demanded = sum(Pat(k) for k in range(int(t_limit) if repeat else n) if Pat(k) is not None) / 3600.0
    return m, it + 1, demanded


def m1_scaled(d, mean_W, amb, eol, t_limit):
    """M1's square wave rescaled (burst and base together) to a target mean module power, solved like the flights."""
    mm = d["mission"]; per = mm["period_s"]
    shape = [(mm["burst"] if (k % per) < mm["burst_s"] else mm["base"]) for k in range(int(per))]
    w = [x * 14.4 for x in shape]; f = mean_W / (sum(w) / len(w))
    return [x * f for x in w]


def main():
    fl, meta = load()
    P = bp.P; keep = dict(P)
    try:
        P["cool_scale"] = keep["cool_scale"] * G_BASIS / bp.FEM_G_TWIN
        dRB = bp.build(DESIGNS["R-B 4S5P low-loss"], None)
        m1 = bp.horizon_run(DESIGNS["R-B 4S5P low-loss"], None, AMB, "new", horizon="task")
        P_M1 = m1["Wh"] * 3600 / m1["t"]                                    # mean module power of M1 on R-B, first 480 s
        means = sorted(sum(v) / len(v) for v in fl.values()); P_med = statistics.median(means)
        s = P_M1 / P_med
        out = dict(dataset="CMU AirLab DJI Matrice 100 route flights (doi:10.1184/R1/12683453, CC BY 4.0)", n_flights=len(fl),
                   basis_W_per_K=G_BASIS, ambient_C=AMB, M1_mean_power_W=round(P_M1, 1), flight_median_mean_power_W=round(P_med, 1),
                   scale=round(s, 4), requirement=dict(t_s=480, Wh=100, hottest_cell_max_C=57.0, ceiling_C=60.0), designs={})
        shape_stats = []
        for fid, Pw in fl.items():
            x = [p * s for p in Pw]; mean = sum(x) / len(x); rms = math.sqrt(sum(p * p for p in x) / len(x))
            shape_stats.append(dict(flight=fid, peak_to_mean=max(x) / mean, rms_to_mean=rms / mean))
        mm = dRB["mission"]; Ib = [mm["burst"] if (k % mm["period_s"]) < mm["burst_s"] else mm["base"] for k in range(int(mm["period_s"]))]
        Ibm = sum(Ib) / len(Ib)
        out["shape"] = dict(M1=dict(peak_to_mean=round(max(Ib) / Ibm, 3), rms_to_mean=round(math.sqrt(sum(i * i for i in Ib) / len(Ib)) / Ibm, 4)),
                            flights=dict(peak_to_mean_p5_p50_p95=[round(q, 3) for q in _pct([z["peak_to_mean"] for z in shape_stats])],
                                         rms_to_mean_p5_p50_p95=[round(q, 4) for q in _pct([z["rms_to_mean"] for z in shape_stats])]))
        only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
        for name, cfg in DESIGNS.items():
            cache = ".cache_flight_replay_" + name.split()[0] + ".json"   # current folder, like the result file
            if only and not name.startswith(only): continue
            if not only and os.path.exists(cache):
                c = json.load(open(cache))
                if c.get("scale") == out["scale"]: out["designs"][name] = c["res"]; print(name, "(cached)"); continue
            d = bp.build(cfg, None); res = {}
            for age in ("new", "eol"):
                eol = age == "eol"; rows = []
                ref = bp.horizon_run(cfg, None, AMB, age, horizon="task"); ref_full = bp.horizon_run(cfg, None, AMB, age, horizon="endurance")
                for fid, Pw in sorted(fl.items()):
                    x = [p * s for p in Pw]; dur = len(x); mean = sum(x) / dur
                    nat, it1, dem = run_power(d, x, AMB, eol, float(dur), repeat=False)
                    sq, _, _ = run_power(d, m1_scaled(d, mean, AMB, eol, dur), AMB, eol, float(dur), repeat=True)
                    task, it2, dem480 = run_power(d, x, AMB, eol, 480.0, repeat=True)
                    full, _, _ = run_power(d, x, AMB, eol, 7200.0, repeat=True)
                    ok = task["t"] >= 480 - 1e-9 and task["Wh"] >= 100 and task["Thot_max"] <= 57.0
                    rows.append(dict(flight=fid, payload_g=float(meta[fid]["payload_g"]), mean_W=round(mean, 1), dur_s=dur,
                                     native_peak=round(nat["Thot_max"], 2), m1_same_power_peak=round(sq["Thot_max"], 2),
                                     shape_delta_K=round(nat["Thot_max"] - sq["Thot_max"], 3), native_stop=nat["reason"],
                                     task_t=round(task["t"], 2), task_Wh=round(task["Wh"], 2), task_peak=round(task["Thot_max"], 2),
                                     task_unmet_Wh=round(max(0.0, dem480 - task["Wh"]), 2), task_ok=bool(ok),
                                     full_t=round(full["t"], 1), full_Wh=round(full["Wh"], 1), full_peak=round(full["Thot_max"], 2), full_stop=full["reason"],
                                     iterations=max(it1, it2)))
                dl = [r["shape_delta_K"] for r in rows]; tp = [r["task_peak"] for r in rows]
                res[age] = dict(M1_task=dict(t=round(ref["t"], 2), Wh=round(ref["Wh"], 2), peak=round(ref["Thot_max"], 2)),
                                M1_full=dict(t=round(ref_full["t"], 2), Wh=round(ref_full["Wh"], 2), peak=round(ref_full["Thot_max"], 2)),
                                n=len(rows), task_pass=sum(r["task_ok"] for r in rows),
                                task_peak_p5_p50_p95=[round(q, 2) for q in _pct(tp)], task_peak_max=max(tp),
                                flights_hotter_than_M1_task=sum(t > ref["Thot_max"] for t in tp),
                                shape_delta_K_p5_p50_p95=[round(q, 3) for q in _pct(dl)], shape_delta_K_max=max(dl),
                                fails=[dict(flight=r["flight"], payload_g=r["payload_g"], task_peak=r["task_peak"], task_Wh=r["task_Wh"], task_t=r["task_t"])
                                       for r in rows if not r["task_ok"]][:40],
                                max_iterations=max(r["iterations"] for r in rows), rows=rows)
                print(name, age, "task pass", res[age]["task_pass"], "/", len(rows), "peak p5/50/95", res[age]["task_peak_p5_p50_p95"],
                      "M1", res[age]["M1_task"]["peak"], "shape dK p5/50/95", res[age]["shape_delta_K_p5_p50_p95"], flush=True)
            out["designs"][name] = res
            json.dump(dict(scale=out["scale"], res=res), open(cache, "w"))
        if only: return
    finally:
        P.clear(); P.update(keep)
    rb, rc = out["designs"]["R-B 4S5P low-loss"], out["designs"]["R-C 4S5P Ni low-loss"]
    out["decision"] = dict(RB_new_pass=rb["new"]["task_pass"], RC_new_pass=rc["new"]["task_pass"], RB_eol_pass=rb["eol"]["task_pass"], RC_eol_pass=rc["eol"]["task_pass"],
                           RB_beats_or_ties_RC_every_flight_new=all(a["task_peak"] <= b["task_peak"] + 1e-9 for a, b in zip(rb["new"]["rows"], rc["new"]["rows"])))
    out["note"] = ("Shape-transfer study on another aircraft's measured power; scale and repetition are our transformation. "
                   "Not a flight test, not a prediction for any specific aircraft. Engine, calibration and design basis unchanged.")
    json.dump(out, open("results_flight_replay.json", "w"), indent=1)
    print(json.dumps(out["decision"]), json.dumps(out["shape"]))


def _pct(v):
    v = sorted(v); n = len(v)
    q = lambda p: v[min(n - 1, max(0, int(round(p * (n - 1)))))]
    return (q(0.05), q(0.5), q(0.95))


if __name__ == "__main__":
    main()
