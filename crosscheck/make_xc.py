"""Collect the cross-check results into one committed file the 3D Lab and the report read."""
import json, numpy as np, os
X = "out"; OUT = "results_crosscheck.json"   # run from crosscheck/, raw outputs in crosscheck/out/
pb = json.load(open(f"{X}/pybamm_results.json"))
lp = json.load(open(f"{X}/liionpack_results.json"))
bmc = json.load(open(f"{X}/battmo_vs_pybamm.json"))
z = np.load(f"{X}/bm_pb_0.3.npz")
step = lambda a, n=4: [round(float(v), 4) for v in a[::n]]
fem = json.load(open(f"{X}/fem3d_results.json"))
for k, v in fem.items():
    for kk in ("uniform", "hot125"):
        if v.get(kk): v[kk].pop("hist", None)
gs = json.load(open(f"{X}/twin_G_sweep.json"))
p4d = json.load(open(f"{X}/battmo_p4d_summary.json")) if os.path.exists(f"{X}/battmo_p4d_summary.json") else None
xc = dict(note="Cross-checks of the BESS-Twin lumped model. None of these tools has a P28A parameter set; published sets scaled to 2.8 Ah.",
          pybamm=pb, liionpack=lp, battmo=dict(cmp=bmc, trace_03=dict(t=step(z["t"]), V=step(z["V"]), tb=step(z["tb"]), Vb=step(z["Vb"])), p4d=p4d),
          gsweep=gs, fem=fem)
json.dump(xc, open(OUT, "w"), separators=(",", ":"))
print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB")
