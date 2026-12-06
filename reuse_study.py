"""Reusability study: the same engine, checker and search, applied unchanged to three different products.
Only the configuration changes (series count, mission, requirement limits). Missions and limits for the
two new products are stated assumptions (ASM) for illustration, not customer specifications.

SCOPE: every product is searched here over a REDUCED space (4 cells x the NP list x Cu-Ni busbar only x 5 cooling x passive
balancing only x 2 BMS stages = 160 drone, 240 scooter, 280 backup designs). The drone's FULL 640-design search
(2 busbars, 2 balancing options) is `python3 bess_platform.py --search`. The Studio's "Find a design that meets my
target" searches the full spaces: 640 drone, 960 scooter, 1,120 backup designs.
Run:  python3 reuse_study.py   ->  results_reuse.json"""
import json, time, itertools
import bess_platform as bp

PRODUCTS = {
    "drone": dict(
        name="Heavy-lift drone / hybrid auxiliary module (our selected design requirements)", NS=4, NP=[3, 4, 5, 6],
        mission=dict(bp.DEFAULT_MISSION), REQ=dict(bp.DEFAULT_REQ),
        why="14.4 V, 140 A for 20 s every 300 s on a 60 A base (mission M1)"),
    "scooter": dict(
        name="Electric scooter pack, 48 V class", NS=13, NP=[6, 8, 10, 12, 14, 16],
        mission=dict(burst=90.0, base=35.0, burst_s=10.0, period_s=60.0),
        REQ=dict(R5_s=1800, R5_Wh=1000.0, R6_kg=10.0, R7_inr=100000.0, R8_h=1.5, R12_L=8.0),
        why="46.8 V; 90 A (~4.2 kW) for 10 s every 60 s on a 35 A (~1.6 kW) cruise (ASM)"),
    "backup": dict(
        name="Home / telecom backup module, 48 V class", NS=13, NP=[8, 10, 12, 14, 16, 18, 20],
        mission=dict(burst=20.0, base=20.0, burst_s=10.0, period_s=60.0),
        REQ=dict(R5_s=7200, R5_Wh=1500.0, R6_kg=20.0, R7_inr=200000.0, R8_h=4.0, R12_L=15.0),
        why="46.8 V; steady 20 A (~0.94 kW) for 2 h, at least 1.5 kWh delivered (ASM; the simulation horizon is 2 h)"),
}
SPACE = dict(cell=list(bp.SEARCH_CELLS), busbar=["CuNi"], cooling=["air", "pcm", "hbtms", "hbtms47", "liquid"], bal=["passive"], bms=["lowloss", "standard"])

def run(key):
    p = PRODUCTS[key]; rows = []
    for cell, NP, busbar, cooling, bal, bms in itertools.product(SPACE["cell"], p["NP"], SPACE["busbar"], SPACE["cooling"], SPACE["bal"], SPACE["bms"]):
        cfg = dict(cell=cell, NS=p["NS"], NP=NP, busbar=busbar, cooling=cooling, bal=bal, bms=bms)
        r = bp.evaluate(key, cfg, p["mission"], p["REQ"], fast=True)
        lv = [(v[0], v[2]) for v in r["verdicts"] if v[0] != "C10"]
        rows.append(dict(cfg=cfg, label=r["label"], fails=[k for k, s in lv if s == "FAIL"], warns=[k for k, s in lv if s in ("WARN", "MARGINAL")],
                         Wh25=round(r["mission25"]["Wh"], 1), t25=round(r["mission25"]["t"], 1), T40=round(r["mission40"]["Thot_max"], 2),
                         Wh_eol=round(r["mission25_eol"]["Wh"], 1), t_eol=round(r["mission25_eol"]["t"], 1),
                         mass_g=r["bom"]["mass_module"], inr=r["bom"]["inr_module"], L=round(r["geom"]["volume_L"], 2),
                         kWh_nom=round(r["geom"]["E_nom_Wh"] / 1000, 2), chip=r["bom"]["chip"]))
    passing = [x for x in rows if not x["fails"]]; clean = [x for x in passing if not x["warns"]]
    pick = min(clean or passing, key=lambda x: x["inr"]) if (clean or passing) else None
    fc = {}
    for x in rows:
        for f in x["fails"]: fc[f] = fc.get(f, 0) + 1
    return dict(name=p["name"], why=p["why"], NS=p["NS"], mission=p["mission"], REQ=p["REQ"], n=len(rows), n_pass=len(passing), n_clean=len(clean),
                pick=pick, top_fails=sorted(fc.items(), key=lambda kv: -kv[1])[:6])

if __name__ == "__main__":
    out = {}
    for k in PRODUCTS:
        t = time.time(); out[k] = run(k); out[k]["seconds"] = round(time.time() - t, 1)
        pk = out[k]["pick"]
        print(f"{k:8s} {out[k]['n']:4d} designs, {out[k]['n_pass']:3d} pass, {out[k]['n_clean']:3d} clean, {out[k]['seconds']} s ->",
              pk and f"{pk['label']} | {pk['Wh25']} Wh {pk['t25']} s | {pk['T40']} C | {pk['mass_g']} g | Rs {pk['inr']} | {pk['L']} L | warns {pk['warns']}")
    json.dump(out, open("results_reuse.json", "w"), indent=1)
