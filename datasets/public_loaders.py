"""Loaders for the public cell datasets used by public_datasets_study.py.

Each loader returns a dict with 1-s arrays: t (s), V (V), I (A, charge > 0),
T (cell surface degC) plus metadata. Nothing here fits anything.

Where the data comes from (all fetched by datasets/fetch_public_datasets.py):
  LG HG2 (NMC, 3.0 Ah)        McMaster, Kollmeyer et al. 2020, Mendeley Data cp3473x7xv v3
  Panasonic 18650PF (NCA, 2.9 Ah)  Univ. Wisconsin, Kollmeyer 2018, Mendeley Data wykht8y7tg
  NASA Randomized Battery Usage (LCO, 2.1 Ah)  Bole, Kulkarni, Daigle 2014, NASA PCoE
(mirrored as Parquet/zip by the bsebench-org organisation on Hugging Face)
"""
import glob
import os
import numpy as np

ROOT = os.environ.get("BESS_DATASETS", os.path.join(os.path.dirname(__file__), "raw"))
HG2_DIR = os.path.join(ROOT, "hg2")
PAN_DIR = os.path.join(ROOT, "panasonic")
NASA_DIR = os.path.join(ROOT, "nasa_rw")

HG2_TEMPS = {"n20degC": -20, "n10degC": -10, "0degC": 0, "10degC": 10, "25degC": 25, "40degC": 40}
PAN_TEMPS = {"Tn20": -20, "Tn10": -10, "T0": 0, "T10": 10, "T25": 25}


def available():
    return {"hg2": bool(_hg2_base()), "panasonic": bool(glob.glob(os.path.join(PAN_DIR, "pan_*.parquet"))),
            "nasa_rw": bool(glob.glob(os.path.join(NASA_DIR, "RW*.parquet")))}


def _resample_1s(t, V, I, T):
    t = np.asarray(t, float)
    order = np.argsort(t, kind="stable")
    t, V, I, T = t[order], np.asarray(V, float)[order], np.asarray(I, float)[order], np.asarray(T, float)[order]
    keep = np.concatenate([[True], np.diff(t) > 0])
    t, V, I, T = t[keep], V[keep], I[keep], T[keep]
    t = t - t[0]
    n = int(np.floor(t[-1]))
    edges = np.arange(n + 1, dtype=float)
    # Current: mean over each second (charge-conserving). T: sampled at the second.
    cq = np.concatenate([[0.0], np.cumsum(0.5 * (I[1:] + I[:-1]) * np.diff(t))])
    Ah = np.interp(edges, t, cq)
    Ib = np.diff(Ah)
    # Voltage: mean over the same second, so it lines up with the mean current.
    cv = np.concatenate([[0.0], np.cumsum(0.5 * (V[1:] + V[:-1]) * np.diff(t))])
    Vb = np.diff(np.interp(edges, t, cv))
    Tb = np.interp(edges[1:], t, T)
    return {"t": edges[1:], "V": Vb, "I": Ib, "T": Tb}


def _hg2_base():
    hits = glob.glob(os.path.join(HG2_DIR, "**", "LG_HG2_Original_Dataset_McMasterUniversity_Jan_2020"), recursive=True)
    return hits[0] if hits else None


def hg2_test(tdir, name):
    """One LG HG2 test, e.g. hg2_test('25degC', 'UDDS'). Returns None when absent."""
    import scipy.io as sio
    base = _hg2_base()
    if not base:
        return None
    hits = sorted(glob.glob(os.path.join(base, tdir, f"*_{name}_*.mat")) + glob.glob(os.path.join(base, tdir, f"*_{name}.mat")))
    if not hits:
        return None
    m = sio.loadmat(hits[0])["meas"][0, 0]
    g = lambda k: np.ravel(m[k]).astype(float)
    d = _resample_1s(g("Time"), g("Voltage"), g("Current"), g("Battery_Temp_degC"))
    d.update(cell="LG 18650HG2", T_amb=HG2_TEMPS[tdir], test=name, file=os.path.basename(hits[0]))
    return d


def hg2_raw(tdir, name):
    """Raw (not resampled) HG2 arrays, for the HPPC pulse edges."""
    import scipy.io as sio
    base = _hg2_base()
    hits = sorted(glob.glob(os.path.join(base, tdir, f"*_{name}_*.mat")))
    if not hits:
        return None
    m = sio.loadmat(hits[0])["meas"][0, 0]
    g = lambda k: np.ravel(m[k]).astype(float)
    return {"t": g("Time"), "V": g("Voltage"), "I": g("Current"), "T": g("Battery_Temp_degC"), "file": os.path.basename(hits[0])}


def pan_test(tkey, name):
    import pandas as pd
    p = os.path.join(PAN_DIR, f"pan_{name}_{tkey}.parquet")
    if not os.path.exists(p):
        return None
    df = pd.read_parquet(p)
    d = _resample_1s(df.time_s.values, df.voltage_V.values, df.current_A.values, df.temperature_C.values)
    d.update(cell="Panasonic 18650PF", T_amb=PAN_TEMPS[tkey], test=name, file=os.path.basename(p))
    return d


def nasa_cell(cid):
    import pandas as pd
    p = os.path.join(NASA_DIR, f"{cid}.parquet")
    if not os.path.exists(p):
        return None
    return pd.read_parquet(p, columns=["time_s", "voltage_V", "current_A", "temperature_C", "step_id"])


TUM_DIR = os.path.join(ROOT, "tum_vtc5a")
# Matched cyclic test points (DOD 20 %, SOC_mean 40 %, 2C charge) from the TUM overview workbook
TUM_CELLS = {426: (20, 1), 403: (35, 1), 406: (50, 1), 425: (5, 10), 401: (20, 10), 402: (35, 10)}


def hg2_capacity(tdir):
    """1C discharge capacity (Ah) at that chamber temperature, from the Cap_1C test."""
    import scipy.io as sio
    base = _hg2_base()
    hits = sorted(glob.glob(os.path.join(base, tdir, "*Cap_1C*.mat")))
    if not hits:
        return None
    m = sio.loadmat(hits[0])["meas"][0, 0]
    return float(-np.min(np.ravel(m["Ah"]).astype(float)))


def tum_capacity_curves():
    """Check-up 1C capacity (Ah) vs equivalent full cycles for the matched TUM cells."""
    import re
    import scipy.io as sio
    import pandas as pd
    wb = glob.glob(os.path.join(TUM_DIR, "*overview*.xlsx"))
    files = glob.glob(os.path.join(TUM_DIR, "cu", "*.mat"))
    if not wb or not files:
        return None
    ov = pd.read_excel(wb[0])
    out = {}
    for cid, (Tc, cdis) in TUM_CELLS.items():
        row = ov[ov["Internal ID"] == f"BW_VTC_{cid}"].iloc[0]
        fs = sorted([f for f in files if os.path.basename(f).startswith(f"BW-VTC-{cid}_")],
                    key=lambda s: int(re.search(r"CU_cyc_(\d+)", s).group(1)))
        n_cu, efc_tot = float(row["Total # CU"]), float(row["Total EFC"])
        pts = []
        for f in fs:
            n = int(re.search(r"CU_cyc_(\d+)", f).group(1))
            m = sio.loadmat(f)["Dataset"][0, 0]
            I = np.ravel(m["I"]).astype(float); Ah = np.ravel(m["Ah"]).astype(float)
            dis = I < -0.3
            seg = np.cumsum(np.concatenate([[1], (np.diff(dis.astype(int)) != 0).astype(int)]))
            best = 0.0
            for s in np.unique(seg[dis]):
                k = np.flatnonzero(seg == s)
                best = max(best, Ah[k[0]] - Ah[k[-1]])
            pts.append(((n - 1) * efc_tot / max(n_cu - 1, 1), float(best)))
        out[cid] = {"T_chamber": Tc, "C_dis": cdis, "C_ch": float(row["C_ch in 1/h"]), "DOD": 20, "SOC_mean": 40,
                    "days": float(row["Total Time in days"]), "curve": pts}
    return out


P42A_DIR = os.path.join(ROOT, "p42a")
CALCE_DIR = os.path.join(ROOT, "calce")
INDIA_DIR = os.path.join(ROOT, "india")


def p42a_hcgt():
    """Molicel P42A high-rate pulse (HCGT) results, McMaster/Stanford (Khan et al., Sci. Data 2025).

    Returns {temp_C: {cell: {"r0": {rate: {"discharge": [8 SOC values], "charge": [...]}}, "Tcell_mean": float}}}
    SOC points 95, 85, 75, 65, 50, 35, 25, 15 %.
    """
    import scipy.io as sio
    p = os.path.join(P42A_DIR, "HCGT.mat")
    if not os.path.exists(p):
        return None
    m = sio.loadmat(p, squeeze_me=True, struct_as_record=False)["hcgt"]
    out = {}
    for tk in m._fieldnames:
        T = int(tk.replace("deg", "").replace("C", ""))
        t = getattr(m, tk); out[T] = {}
        for cn in t._fieldnames:
            c = getattr(t, cn)
            r = {}
            for rate in ("r0_cby2", "r0_1C", "r0_2C", "r0_3C", "r0_6C", "r0_8C"):
                v = getattr(c, rate)
                r[rate.replace("r0_", "")] = {"discharge": np.asarray(v.discharge, float).tolist(), "charge": np.asarray(v.charge, float).tolist()}
            out[T][cn] = {"r0": r, "Tcell_mean": float(np.nanmean(np.asarray(c.T_cell, float)))}
    return out


def p42a_fresh_capacity():
    import scipy.io as sio
    p = os.path.join(P42A_DIR, "fresh_capacity.mat")
    if not os.path.exists(p):
        return None
    return np.asarray(sio.loadmat(p, squeeze_me=True)["fresh_cap"], float)


def p42a_phase1():
    """45 fresh P42A cells, C/3 discharge with 1C pulses at three voltages: capacity and 1-s pulse resistance per cell."""
    import pandas as pd
    files = sorted(glob.glob(os.path.join(P42A_DIR, "p1", "*_Cby3_Pulse_*.csv")))
    out = []
    for f in files:
        d = pd.read_csv(f, usecols=["time/s", "Ecell/V", "I/mA", "Q discharge/mA.h", "Ns"])
        I = d["I/mA"].values / 1000.0; V = d["Ecell/V"].values; ns = d["Ns"].values
        Rs = []
        for s in (8, 10, 12):
            k = np.flatnonzero(ns == s)
            if len(k) < 3 or k[0] < 1:
                continue
            dI = I[k[0]] - I[k[0] - 1]
            if abs(dI) > 1.0:
                Rs.append((V[k[0] - 1] - V[k[0]]) / (I[k[0] - 1] - I[k[0]]))
        out.append({"file": os.path.basename(f), "Q_Ah": float(d["Q discharge/mA.h"].max() / 1000.0), "R_1s_ohm": float(np.median(Rs)) if Rs else None})
    return out


CALCE_TEMPS = {"T0": 0, "T25": 25, "T45": 45}


def calce_test(profile, tkey, soc="soc80", Q=2.0):
    """CALCE Samsung INR18650-20R dynamic profile (DST, FUDS, US06, BJDST) at 0/25/45 degC (chamber; no cell sensor).

    Each file: CC-CV charge to full, rest, 1 A down to 80 % or 50 % SOC, then the profile to 2.5 V.
    Returns only the profile part, with z0 set from coulomb counting from the full charge.
    """
    import pandas as pd
    hits = glob.glob(os.path.join(CALCE_DIR, "**", f"calce_inr_20r_{profile}_{tkey}_{soc}.parquet"), recursive=True)
    if not hits:
        return None
    df = pd.read_parquet(hits[0])
    t, V, I, T = df.time_s.values, df.voltage_V.values, df.current_A.values, df.temperature_C.values
    dt = np.concatenate([[0.0], np.diff(t)])
    q = np.cumsum(I * dt) / 3600.0
    i_full = int(np.argmax(q))
    # profile starts at the first sample after the 1 A step-down that is not the steady -1 A
    k = i_full + 1
    while k < len(I) and not (I[k] < -0.5): k += 1          # start of the 1 A step-down
    while k < len(I) and abs(I[k] + 1.0) < 0.05: k += 1    # end of it
    while k < len(I) and abs(I[k]) < 0.02: k += 1          # any rest
    z0 = 1.0 + (q[k] - q[i_full]) / Q
    d = _resample_1s(t[k:], V[k:], I[k:], T[k:])
    d.update(cell="Samsung INR18650-20R", T_amb=CALCE_TEMPS[tkey], test=f"{profile}_{soc}", z0=float(z0), file=os.path.basename(hits[0]))
    return d


def india_soc_dataset():
    """Veeramsetty et al. 2026, SR University (Warangal), Mendeley 7dkmgbspfg: charge/discharge log of one cell at 24 degC."""
    import pandas as pd
    pq = os.path.join(INDIA_DIR, "sheet_Sheet1.parquet")
    if os.path.exists(pq):
        return pd.read_parquet(pq)
    x = os.path.join(INDIA_DIR, "soc.xlsx")
    if not os.path.exists(x):
        return None
    d = pd.read_excel(x)
    d.to_parquet(pq)
    return d


def p42a_hcgt_trace(T, cell):
    """One P42A high-rate-pulse + GITT trace (1-s means), with z0 set from the first measured OCV point and the
    cell's own measured OCV points (soc, V)."""
    import scipy.io as sio
    p = os.path.join(P42A_DIR, "HCGT.mat")
    if not os.path.exists(p):
        return None
    m = sio.loadmat(p, squeeze_me=True, struct_as_record=False)["hcgt"]
    c = getattr(getattr(m, f"deg{T}C"), cell)
    t = np.asarray(c.time, float); I = np.asarray(c.current, float); V = np.asarray(c.voltage, float); Tc = np.asarray(c.T_cell, float)
    Tc = np.where(np.isfinite(Tc), Tc, np.nanmedian(Tc))
    d = _resample_1s(t, V, I, Tc)
    q = np.concatenate([[0.0], np.cumsum(np.diff(t) * I[1:])]) / 3600.0
    idx = np.asarray(c.ocv_idx, int) - 1
    soc = np.asarray(c.ocvsoc, float); ocv = np.asarray(c.ocv, float)
    d.update(cell=f"Molicel P42A {cell}", T_amb=T, ocv_pts=(soc.tolist(), ocv.tolist()), q_at_ocv=q[idx].tolist())
    return d
