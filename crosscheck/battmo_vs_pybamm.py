"""Code-to-code check: BattMo.jl P2D vs PyBaMM DFN, same Chen2020 cell, same scaled mission."""
import json, numpy as np, pybamm
pybamm.set_logging_level("ERROR")
bm = json.load(open("battmo_p2d.json"))
out = {}
for k in ("0.5", "0.3", "0.2"):
    kk = float(k)
    pv = pybamm.ParameterValues("Chen2020")
    steps = []
    for _ in range(3):
        steps += [f"Discharge at {50*kk} A for 20 seconds or until 2.5 V", f"Discharge at {21.43*kk} A for 280 seconds or until 2.5 V"]
    sol = pybamm.Simulation(pybamm.lithium_ion.DFN(), parameter_values=pv, experiment=pybamm.Experiment(steps, period="1 second")).solve(initial_soc=1.0)
    t = sol["Time [s]"].entries; V = sol["Voltage [V]"].entries
    tb = np.array(bm[k]["t"]); Vb = np.array(bm[k]["V"])
    tend = min(t[-1], tb[-1]); m = (tb > 25) & (tb <= tend)          # skip BattMo's start-up ramp
    diff = Vb[m] - np.interp(tb[m], t, V)
    out[k] = dict(pybamm_tend=float(t[-1]), battmo_tend=float(tb[-1]), pybamm_Vmin=float(V.min()), battmo_Vmin=float(Vb.min()),
                  rms_mV=float(1000*np.sqrt(np.mean(diff**2))), max_mV=float(1000*np.abs(diff).max()), n=int(m.sum()))
    np.savez(f"bm_pb_{k}.npz", t=t, V=V, tb=tb, Vb=Vb)
    print(k, out[k])
json.dump(out, open("battmo_vs_pybamm.json", "w"), indent=1)
