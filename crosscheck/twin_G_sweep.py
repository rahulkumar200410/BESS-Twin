"""Twin peak hot-cell temperature against the module-to-coolant conductance G (all else as R-B)."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import bess_platform as B
RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
G0 = B.build(RB)["cool"]["G_ca"]
keep = B.P["cool_scale"]; out = []
for G in [0.3, 1, 2, 3, 4, 5, 6, 8, 10, 12.5, 15, 20, 25, 30]:
    B.P["cool_scale"] = keep * G / G0
    d = B.build(RB)
    row = dict(G=G)
    for T in (25.0, 40.0):
        for eol in (False, True):
            r = B.sim(d, B.mission_profile(d["mission"]), T, eol=eol, temp_stop=False)
            row[f"T{int(T)}_{'aged' if eol else 'new'}"] = round(r["Thot_max"], 2)
    out.append(row); print(row, flush=True)
B.P["cool_scale"] = keep
json.dump(dict(G_twin=G0, rows=out), open("twin_G_sweep.json", "w"), indent=1)
