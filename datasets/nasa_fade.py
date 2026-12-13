"""Capacity fade vs charge throughput for the NASA randomized-usage cells."""
import numpy as np


def fade_curve(d):
    """Reference-discharge capacity (Ah) vs discharged throughput (Ah) before each reference test."""
    t = d.time_s.values; I = d.current_A.values; step = d.step_id.values
    dt = np.concatenate([[0.0], np.diff(t)])
    dt = np.where((dt > 0) & (dt < 120), dt, 0.0)   # ignore gaps between files
    dis = (step == "rw_discharge")
    thr = np.cumsum(np.where(dis, np.clip(-I, 0, None) * dt, 0.0)) / 3600.0
    is_ref = (step == "RPT_discharge")
    idx = np.flatnonzero(is_ref)
    starts = idx[np.concatenate([[True], np.diff(idx) > 1])]
    ends = idx[np.concatenate([np.diff(idx) > 1, [True]])]
    out = []
    for a, b in zip(starts, ends):
        cap = float(np.sum(np.clip(-I[a + 1:b + 1], 0, None) * dt[a + 1:b + 1]) / 3600.0)
        if cap > 0.3:
            out.append((float(thr[a]), cap))
    return np.array(out)


def ah_to_fade(curve, frac):
    """Throughput (Ah) at which capacity first falls to (1-frac) of the first reference value (interpolated)."""
    th, cap = curve[:, 0], curve[:, 1] / curve[0, 1]
    tgt = 1 - frac
    for i in range(1, len(cap)):
        if cap[i] <= tgt:
            return float(th[i - 1] + (th[i] - th[i - 1]) * (cap[i - 1] - tgt) / (cap[i - 1] - cap[i]))
    return None


def power_law(curve, max_loss=0.30):
    """Fit loss = a * Ah^z on points with loss <= max_loss (log-log, loss>0.5%)."""
    th, loss = curve[:, 0], 1 - curve[:, 1] / curve[0, 1]
    m = (th > 0) & (loss > 0.005) & (loss <= max_loss)
    if m.sum() < 3:
        return None
    z, la = np.polyfit(np.log(th[m]), np.log(loss[m]), 1)
    return {"z": float(z), "a": float(np.exp(la)), "n": int(m.sum())}
