#!/usr/bin/env python3
"""Real multirotor flight loads: CMU AirLab "Data Collected with Package Delivery Quadcopter Drone".

    python3 datasets/airlab_flights.py          fetch (once, cached) + process -> datasets/processed/airlab_flights_1s.csv.gz
                                                                                  datasets/processed/airlab_flight_summary.csv

Source: Rodrigues T.A. et al., "In-flight positional and energy use data set of a DJI Matrice 100 quadcopter for small
package delivery", Scientific Data 8, 155 (2021), https://doi.org/10.1038/s41597-021-00930-x ; data DOI
https://doi.org/10.1184/R1/12683453 (KiltHub, version 1), licence CC BY 4.0. 209 recorded sessions: 196 route flights
(R1-R7), 4 hover tests (H), 9 ancillary ground tests (A1-A3). Platform: DJI Matrice 100, 6S pack (~22-25 V).

What we keep: route flights R1-R7 only (H and A* are not missions; they are counted, not used).
Signal: battery_voltage (V) and battery_current (A) "measured immediately after the battery".
SIGN NOTE: the README describes the ROS BatteryState convention (negative when discharging), but in flights/*.csv the
current is POSITIVE while discharging (P = V x I averages +388 W over the route flights); we use P = V x I and check it.
Processing: per flight, power is integrated (trapezoid on the logged samples, ~0.12 s median step) into 1-s bins, so
energy is preserved exactly; gaps longer than 1 s (max 5.3 s in the set) are bridged linearly and counted. Leading and
trailing ground idle (P < 50 W) is trimmed and reported. Nothing is fitted here.
"""
import csv, gzip, hashlib, io, json, os, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(os.environ.get("BESS_DATASETS", os.path.join(HERE, "raw")), "airlab")
OUT = os.path.join(HERE, "processed")
FILES = {"parameters.csv": 26385034, "README.txt": 26405786, "flights.zip": 26385070}   # figshare file ids (article 12683453 v1)
IDLE_W = 50.0


def fetch():
    os.makedirs(RAW, exist_ok=True)
    for name, fid in FILES.items():
        p = os.path.join(RAW, name)
        if not os.path.exists(p):
            print("downloading", name); urllib.request.urlretrieve(f"https://ndownloader.figshare.com/files/{fid}", p)
    return {n: hashlib.sha256(open(os.path.join(RAW, n), "rb").read()).hexdigest() for n in FILES}


def bins_1s(t, P):
    """Energy-preserving 1-s bins: exact integral of the piecewise-linear P(t) over each second, divided by 1 s."""
    import numpy as np
    t = np.asarray(t, float) - t[0]; P = np.asarray(P, float)
    n = int(np.floor(t[-1]))
    edges = np.arange(n + 1, dtype=float)
    tt = np.union1d(t, edges[(edges > 0) & (edges < t[-1])]); PP = np.interp(tt, t, P)
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (PP[1:] + PP[:-1]) * np.diff(tt))])
    E = np.interp(edges, tt, cum)
    return np.diff(E), float(cum[-1])          # W per bin, total J (incl. the < 1 s tail, which is dropped from the bins)


def process():
    import numpy as np
    sums = fetch()
    par = list(csv.DictReader(open(os.path.join(RAW, "parameters.csv"))))
    zf = zipfile.ZipFile(os.path.join(RAW, "flights.zip"))
    os.makedirs(OUT, exist_ok=True)
    series, summ, counts = [], [], {}
    for r in par:
        route = r["route"]; counts[route] = counts.get(route, 0) + 1
        if not route.startswith("R"): continue
        rows = list(csv.DictReader(io.TextIOWrapper(zf.open(f"flights/{r['flight']}.csv"), "utf-8")))
        t = np.array([float(x["time"]) for x in rows]); V = np.array([float(x["battery_voltage"]) for x in rows])
        I = np.array([float(x["battery_current"]) for x in rows]); P = V * I
        dt = np.diff(t); gaps = int((dt > 1.0).sum())
        on = np.where(P >= IDLE_W)[0]
        if len(on) < 10: continue
        a, b = on[0], on[-1]
        W, J = bins_1s(t[a:b + 1], P[a:b + 1])
        J_raw = float(np.sum(0.5 * (P[a + 1:b + 1] + P[a:b]) * dt[a:b]))
        assert abs(J - J_raw) <= 1e-6 * max(1.0, abs(J_raw)), "binning must preserve energy"
        rms = float(np.sqrt(np.mean(W ** 2))); mean = float(W.mean())
        summ.append(dict(flight=int(r["flight"]), route=route, payload_g=float(r["payload"]), speed_mps=float(r["speed"]),
                         altitude_m=r["altitude"], date=r["date"], duration_s=len(W), trimmed_idle_s=round(float(t[a] - t[0] + t[-1] - t[b]), 2),
                         gaps_over_1s=gaps, Wh=round(J / 3600, 3), P_mean_W=round(mean, 1), P_max_W=round(float(W.max()), 1),
                         peak_to_mean=round(float(W.max()) / mean, 3), rms_to_mean=round(rms / mean, 4),
                         V_max=round(float(V.max()), 2), V_min=round(float(V.min()), 2), I_max_A=round(float(I.max()), 1)))
        series += [(int(r["flight"]), k, round(float(w), 2)) for k, w in enumerate(W)]
    with gzip.open(os.path.join(OUT, "airlab_flights_1s.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["flight", "t_s", "P_W"]); w.writerows(series)
    with open(os.path.join(OUT, "airlab_flight_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0])); w.writeheader(); w.writerows(summ)
    meta = dict(source="CMU AirLab package-delivery quadcopter (DJI Matrice 100)", data_doi="10.1184/R1/12683453", version=1,
                paper_doi="10.1038/s41597-021-00930-x", licence="CC BY 4.0", sha256=sums, sessions_by_route=counts,
                route_flights_used=len(summ), sign="P = V x I, current positive while discharging in flights/*.csv",
                binning="energy-preserving 1-s bins; leading/trailing idle below 50 W trimmed")
    json.dump(meta, open(os.path.join(OUT, "airlab_meta.json"), "w"), indent=1)
    pm = sorted(s["P_mean_W"] for s in summ)
    print(len(summ), "route flights;", "sessions", counts, "; mean power median", pm[len(pm) // 2], "W")
    return meta


if __name__ == "__main__":
    process()
