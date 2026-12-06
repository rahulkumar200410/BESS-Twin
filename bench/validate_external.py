#!/usr/bin/env python3
"""
BESS-Twin: held-out comparison of a FROZEN single-cell prediction with an independent discharge record.

Step 1, before anyone looks at the observed data:
    python3 bench/validate_external.py freeze --current 5 --amb 25 --cutoff 2.5 --out bench/frozen/P28A_5A_25C.json
Step 2, after the observed data arrive (CSV columns: time_s, voltage_V, optional current_A, temp_C; '#' lines ignored):
    python3 bench/validate_external.py compare --frozen bench/frozen/P28A_5A_25C.json --observed data.csv --meta data_meta.json

The frozen file carries the engine version, every input and a SHA-256 of the predicted curve; compare refuses a frozen
file whose hash does not match, and never refits anything. Metrics: voltage bias and MAE over the overlapping time,
delivered-energy error and cutoff-time error (where the observed record reaches the cutoff), and temperature MAE only
if a temperature column exists. Missing metadata is listed, never filled in. Every mismatch is kept in the report.

Scope: a single cell, electrical (and surface temperature if logged). It does NOT establish the temperature error of
the liquid-cooled R-B module, which stays unknown until the module itself is measured.

    python3 bench/validate_external.py selftest     # pipeline check on a SYNTHETIC record (not evidence)
"""
import argparse, csv, hashlib, json, math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bess_platform as bp

REQUIRED_META = ["source", "permission", "cell", "independent_of_fit", "ambient_C", "current_A", "cutoff_V",
                 "charge_protocol", "rest_before_s", "units", "sample_period_s"]

def predict(cell, current, amb, cutoff):
    d = bp.build(dict(cell=cell, NS=1, NP=1, busbar="Ni", cooling="air", bal="passive", bms="standard"))
    r = bp.sim(d, bp.CONST(current), amb, trace=True)
    curve = [(t, T, V) for (t, T, V) in r["curve"]]
    t_cut = next((t for (t, T, V) in curve if V <= cutoff + 1e-12), None)
    # the predicted end of discharge: the voltage cutoff if reached, otherwise where the model stops (capacity exhausted)
    return dict(curve=curve, t_end=r["t"], reason=r["reason"], Wh=r["Wh"], t_cutoff=t_cut if t_cut is not None else r["t"], peak_C=r["Thot_max"])

def digest(pred):
    return hashlib.sha256(json.dumps(pred["curve"], separators=(",", ":")).encode()).hexdigest()

def cmd_freeze(a):
    if os.path.exists(a.out): sys.exit(f"{a.out} exists: a frozen prediction is never overwritten.")
    p = predict(a.cell, a.current, a.amb, a.cutoff)
    rec = dict(kind="frozen prediction", engine_version=bp.ENGINE_VERSION, frozen_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               inputs=dict(cell=a.cell, current_A=a.current, ambient_C=a.amb, cutoff_V=a.cutoff, cooling="free air (model 'air')"),
               prediction=p, sha256=digest(p), note="Frozen before the observed data were opened.")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(rec, open(a.out, "w"), indent=1); print(f"frozen {a.out} sha256 {rec['sha256'][:16]}…")

def read_csv(path):
    rows = []
    with open(path) as f:
        lines = [l for l in f if l.strip() and not l.startswith("#")]
    for r in csv.DictReader(lines):
        rows.append({k.strip(): float(v) for k, v in r.items() if v not in (None, "") and k})
    return rows

def interp(curve, t, idx):
    if t <= curve[0][0]: return curve[0][idx]
    for a, b in zip(curve, curve[1:]):
        if a[0] <= t <= b[0]:
            w = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
            return a[idx] + w * (b[idx] - a[idx])
    return None

def compare(frozen, obs, meta):
    if digest(frozen["prediction"]) != frozen["sha256"]: raise SystemExit("frozen prediction hash mismatch: refusing to compare")
    P, inp = frozen["prediction"], frozen["inputs"]; curve = [tuple(x) for x in P["curve"]]
    t_last = curve[-1][0]; pairs = []
    for r in obs:
        if "time_s" not in r or "voltage_V" not in r or r["time_s"] > t_last: continue
        vp = interp(curve, r["time_s"], 2)
        if vp is not None: pairs.append((r["time_s"], r["voltage_V"], vp, r.get("temp_C"), interp(curve, r["time_s"], 1)))
    out = dict(engine_version=frozen["engine_version"], frozen_sha256=frozen["sha256"], n_points=len(obs), n_overlap=len(pairs))
    missing = [k for k in REQUIRED_META if k not in meta or meta[k] in (None, "")]
    out["metadata_missing"] = missing
    if meta.get("current_A") is not None and abs(float(meta["current_A"]) - inp["current_A"]) > 0.05 * inp["current_A"]:
        out.setdefault("mismatches", []).append(f"observed current {meta['current_A']} A vs frozen {inp['current_A']} A")
    if meta.get("ambient_C") is not None and abs(float(meta["ambient_C"]) - inp["ambient_C"]) > 2:
        out.setdefault("mismatches", []).append(f"observed ambient {meta['ambient_C']} °C vs frozen {inp['ambient_C']} °C")
    if pairs:
        e = [o - p for (_, o, p, _, _) in pairs]
        out["voltage_bias_V"] = sum(e) / len(e); out["voltage_MAE_V"] = sum(abs(x) for x in e) / len(e); out["voltage_max_abs_V"] = max(abs(x) for x in e)
    # delivered energy and cutoff time, observed
    cut = inp["cutoff_V"]; t_cut_obs = next((r["time_s"] for r in obs if r.get("voltage_V", 9) <= cut + 1e-12), None)
    wh = 0.0
    for a, b in zip(obs, obs[1:]):
        Ia, Ib = a.get("current_A", inp["current_A"]), b.get("current_A", inp["current_A"])
        wh += 0.5 * (Ia * a["voltage_V"] + Ib * b["voltage_V"]) * (b["time_s"] - a["time_s"]) / 3600
        if t_cut_obs is not None and b["time_s"] >= t_cut_obs: break
    out["observed_cutoff_s"], out["predicted_cutoff_s"] = t_cut_obs, P["t_cutoff"]
    if t_cut_obs is not None and P["t_cutoff"] is not None:
        out["cutoff_time_error_s"] = P["t_cutoff"] - t_cut_obs
        out["observed_Wh_to_cutoff"] = wh; out["predicted_Wh"] = P["Wh"]; out["energy_error_pct"] = 100 * (P["Wh"] - wh) / wh
    else:
        out["cutoff_time_error_s"] = None; out["energy_error_pct"] = None
        out["energy_note"] = "the observed record does not reach the cutoff (or the prediction does not): energy and cutoff errors not computed"
    tp = [(o, p) for (_, _, _, o, p) in pairs if o is not None and p is not None]
    out["temp_MAE_C"] = (sum(abs(o - p) for o, p in tp) / len(tp)) if tp else None
    out["supports"] = "single-cell terminal voltage" + (", delivered energy, cutoff time" if out["energy_error_pct"] is not None else "") + (", single-cell surface temperature (free air)" if tp else "")
    out["does_not_support"] = "temperature of the liquid-cooled R-B module; coolant offset; parallel-branch current sharing"
    return out

def report(res, meta, path):
    f = lambda x, n=3: "not computed" if x is None else f"{x:.{n}f}"
    L = [f"# Held-out comparison: {meta.get('cell', '?')} at {meta.get('current_A', '?')} A", "",
         f"Source: {meta.get('source', 'MISSING')} · permission: {meta.get('permission', 'MISSING')} · frozen prediction {res['frozen_sha256'][:16]}… (engine v{res['engine_version']})", "",
         "| Metric | Value |", "|---|---:|",
         f"| Points / overlapping points | {res['n_points']} / {res['n_overlap']} |",
         f"| Voltage bias (observed − predicted) | {f(res.get('voltage_bias_V'))} V |",
         f"| Voltage MAE | {f(res.get('voltage_MAE_V'))} V |",
         f"| Cutoff time error (predicted − observed) | {f(res['cutoff_time_error_s'], 1)} s |",
         f"| Delivered energy error | {f(res['energy_error_pct'], 2)} % |",
         f"| Surface temperature MAE | {f(res['temp_MAE_C'], 2)} °C |", "",
         f"**Supports:** {res['supports']}.  ", f"**Does not support:** {res['does_not_support']}.", "",
         f"Metadata missing: {', '.join(res['metadata_missing']) or 'none'}.  ", f"Mismatches kept: {'; '.join(res.get('mismatches', [])) or 'none'}."]
    if res.get("energy_note"): L.append(f"\n{res['energy_note']}.")
    open(path, "w").write("\n".join(L) + "\n")

def cmd_compare(a):
    frozen = json.load(open(a.frozen)); meta = json.load(open(a.meta)) if a.meta else {}
    res = compare(frozen, read_csv(a.observed), meta); base = os.path.splitext(a.observed)[0]
    json.dump(res, open(base + "_comparison.json", "w"), indent=1); report(res, meta, base + "_comparison.md")
    print(json.dumps({k: res[k] for k in ("voltage_bias_V", "voltage_MAE_V", "cutoff_time_error_s", "energy_error_pct") if k in res}))

def cmd_selftest(a):
    """SYNTHETIC record = the model itself, shifted by -15 mV, with deterministic noise, ending 2 % earlier. Pipeline check only."""
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "validation_selftest"); os.makedirs(d, exist_ok=True)
    fz = os.path.join(d, "frozen_SYNTHETIC.json")
    if os.path.exists(fz): os.remove(fz)
    cmd_freeze(argparse.Namespace(cell="Molicel P28A", current=5.0, amb=25.0, cutoff=2.5, out=fz))
    P = json.load(open(fz))["prediction"]; rows = []
    t_stop = 0.98 * P["t_cutoff"]
    for i, (t, T, V) in enumerate(P["curve"]):
        if i % 5 or t >= t_stop: continue
        rows.append((t, V - 0.015 + 0.004 * math.sin(i), 5.0, T + 0.5))
    rows.append((t_stop, 2.49, 5.0, rows[-1][3]))
    obs = os.path.join(d, "SYNTHETIC_observed.csv")
    with open(obs, "w") as f:
        f.write("# SYNTHETIC: generated from the model itself for a pipeline check. NOT a measurement, NOT evidence.\ntime_s,voltage_V,current_A,temp_C\n")
        for r in rows: f.write(",".join(f"{x:.4f}" for x in r) + "\n")
    meta = dict(source="SYNTHETIC (pipeline self-test)", permission="n/a", cell="Molicel P28A", current_A=5.0, ambient_C=25.0, cutoff_V=2.5)
    json.dump(meta, open(os.path.join(d, "SYNTHETIC_meta.json"), "w"), indent=1)
    cmd_compare(argparse.Namespace(frozen=fz, observed=obs, meta=os.path.join(d, "SYNTHETIC_meta.json")))
    res = json.load(open(os.path.join(d, "SYNTHETIC_observed_comparison.json")))
    assert abs(res["voltage_bias_V"] + 0.015) < 0.01, res["voltage_bias_V"]
    assert res["cutoff_time_error_s"] is not None and res["cutoff_time_error_s"] > 0
    assert "charge_protocol" in res["metadata_missing"]
    print("selftest passed (synthetic; pipeline only)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("freeze"); f.add_argument("--cell", default="Molicel P28A"); f.add_argument("--current", type=float, required=True)
    f.add_argument("--amb", type=float, required=True); f.add_argument("--cutoff", type=float, default=2.5); f.add_argument("--out", required=True)
    c = sp.add_parser("compare"); c.add_argument("--frozen", required=True); c.add_argument("--observed", required=True); c.add_argument("--meta")
    sp.add_parser("selftest")
    a = ap.parse_args(); {"freeze": cmd_freeze, "compare": cmd_compare, "selftest": cmd_selftest}[a.cmd](a)
