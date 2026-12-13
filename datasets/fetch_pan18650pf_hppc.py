#!/usr/bin/env python3
"""Public HPPC data for the 2RC challenger: Panasonic NCR18650PF (NCA, 2.9 Ah), University of Wisconsin-Madison,
P. Kollmeyer (Mendeley Data wykht8y7tg, CC BY 4.0), via its GitHub mirror (github.com/fededc88/panasonic-18650pf-data),
because Mendeley file downloads and the Hugging Face file CDN are not reachable from this machine.

    python3 datasets/fetch_pan18650pf_hppc.py     ->  datasets/raw/pan18650pf_github/pan25_hppc.mat (checksummed)
                                                  ->  datasets/processed/pan18650pf_hppc25_pulses.json (committed)

Test (README of the dataset): five 10 s discharge pulses (0.5, 1, 2, 4, 6C) at 100, 95, 90, 80, ... 10, 5, 0 % SOC, 25 C,
1200 s rest after each pulse; the file holds only the pulses and rests (the SOC-lowering discharges are not logged).
Processing (stated): for every pulse, the measured samples from 1 s before the step to the end of its 1200 s rest are
kept, time-shifted to the step (step and release half a 0.1 s sample outside the first and last loaded samples;
the logger can skip to 1 s steps right after a release); the pulse is taken as constant at its median current (the tester is current-controlled);
the voltage 1 s before the step is the pre-pulse rest voltage. Samples are thinned to log-spaced times (pulse: 0.2 s after the step to 0.2 s before
the release, rest: 0.2-1195 s after release), and never between a loaded and an unloaded sample so that the fast and the slow part weigh alike. Nothing else is changed.
"""
import hashlib, json, os, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "pan18650pf_github", "pan25_hppc.mat")
OUT = os.path.join(HERE, "processed", "pan18650pf_hppc25_pulses.json")
URL = ("https://raw.githubusercontent.com/fededc88/panasonic-18650pf-data/master/Panasonic%2018650PF%20Data/25degC/"
       "5%20pulse%20disch/03-11-17_08.47%2025degC_5Pulse_HPPC_Pan18650PF.mat")
SHA = "21f5d94812f5059bc484ce44cccf1485c3b0dc02e36f36d80f9d24173ac1a8e6"
Q_NOM = 2.9


def fetch():
    if not os.path.exists(RAW):
        os.makedirs(os.path.dirname(RAW), exist_ok=True)
        urllib.request.urlretrieve(URL, RAW + ".part"); os.replace(RAW + ".part", RAW)
    h = hashlib.sha256(open(RAW, "rb").read()).hexdigest()
    assert h == SHA, f"checksum {h} != {SHA}"


def process():
    import scipy.io as sio
    x = sio.loadmat(RAW)["meas"][0, 0]; g = lambda k: np.ravel(x[k]).astype(float)
    t, I, V, Ah, T = g("Time"), g("Current"), g("Voltage"), g("Ah"), g("Battery_Temp_degC")
    on = np.abs(I) > 0.05
    starts = np.flatnonzero(~on[:-1] & on[1:]) + 1
    ends = np.flatnonzero(on[:-1] & ~on[1:]) + 1
    pulses = []
    for k, s in enumerate(starts):
        e = ends[ends > s][0]
        nxt = starts[k + 1] if k + 1 < len(starts) else len(t)
        ts = t[s] - 0.05; dur = t[e - 1] + 0.05 - ts      # step / release half a 0.1 s sample before the first / after the last loaded sample
        Ip = float(-np.median(I[s:e]))                               # discharge > 0
        pre = np.flatnonzero((t >= ts - 1.0) & (t < ts))
        if len(pre) == 0: continue
        rest_end = min(nxt - 1, np.searchsorted(t, t[e] + 1200.0))
        tp = np.unique(np.round(np.geomspace(0.2, dur - 0.2, 25), 2)); tr = np.geomspace(0.2, 1195.0, 40)   # 0.2 s clear of each edge
        tp = tp[(tp >= t[s] - ts) & (tp <= t[e - 1] - ts)]                   # only inside logged loaded samples
        tr = dur + tr; tr = tr[tr >= t[e] - ts]                                 # never interpolate across the release
        tq = np.concatenate([tp, tr]); tq = tq[tq <= t[rest_end] - ts]
        Vq = np.interp(tq, t[s:rest_end + 1] - ts, V[s:rest_end + 1])
        pulses.append(dict(index=k, t_step_s=round(float(ts), 2), I_A=round(Ip, 4), C_rate=round(Ip / Q_NOM, 2), dur_s=round(float(dur), 2),
                           Ah_before=round(float(-Ah[pre[-1]]), 5), V_pre=float(V[pre[-1]]), T_C=round(float(np.mean(T[s:e])), 2),
                           t=[round(float(v), 3) for v in tq], V=[round(float(v), 5) for v in Vq]))
    # group into SOC blocks of five pulses (0.5 .. 6C)
    blocks, cur = [], []
    for p in pulses:
        if cur and p["C_rate"] < cur[-1]["C_rate"]: blocks.append(cur); cur = []
        cur.append(p)
    if cur: blocks.append(cur)
    cap = float(-Ah.min())
    out = dict(source="Panasonic NCR18650PF 25 C 5-pulse HPPC, Kollmeyer (UW-Madison), Mendeley wykht8y7tg (CC BY 4.0); GitHub mirror fededc88/panasonic-18650pf-data",
               file=os.path.basename(URL).replace("%20", " "), sha256=SHA, Q_nominal_Ah=Q_NOM, Ah_logged_total=round(cap, 4),
               note="SOC of a block = 1 - Ah_before/2.9 (nominal); pulses only, rests 1200 s",
               blocks=[dict(soc_nominal=round(1 - b[0]["Ah_before"] / Q_NOM, 3), pulses=b) for b in blocks])
    json.dump(out, open(OUT, "w"))
    print("blocks", len(blocks), [len(b) for b in blocks], "SOC", [x["soc_nominal"] for x in out["blocks"]], "bytes", os.path.getsize(OUT))


if __name__ == "__main__":
    fetch(); process()
