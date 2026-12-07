"""4S5P pack in liionpack (PyBaMM SPMe per cell, Mohtat2020 scaled to 2.8 Ah, resistance matched to the
P28A data sheet). Each cell and each branch gets a random resistance spread drawn like the twin
(cell 8 %, branch 15 %). Question: is the twin's static worst-cell factor (p95 = 1.18 in current,
1.39 in heat) too high, about right, or too low once cells rebalance during the mission?"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crosscheck_pybamm.py')).read().split("out = {}")[0]
exec(src)
import liionpack as lp
if not hasattr(np, "trapezoid"): np.trapezoid = np.trapz
NPAR, NSER = 5, 4
R_IC = B.P["R_ic_CuNi"]; SIG_C, SIG_B = B.P["cell_sigma"], B.P["branch_sigma"]
pv0, vmin, Q0, Ah = prep("Mohtat2020", 25.0, 0.0)
RC_MATCH = 0.00822                       # from the single-cell run: brings the 1 s resistance to 20 mOhm

def sim_func(parameter_values):
    m = pybamm.lithium_ion.SPMe({"contact resistance": "true"})
    parameter_values.update({"Contact resistance [Ohm]": "[input]"})
    return pybamm.Simulation(m, parameter_values=parameter_values)

def run(seed, t_end_periods=2):
    rng = np.random.default_rng(seed)
    netlist = lp.setup_circuit(Np=NPAR, Ns=NSER, Rb=1e-4, Rc=R_IC, Ri=0.02, V=4.1, I=140.0)
    rc_rows = netlist["desc"].str.startswith("Rc")
    netlist.loc[rc_rows, "value"] = R_IC * (1 + SIG_B * rng.standard_normal(rc_rows.sum()))
    rcell = RC_MATCH + 0.020 * SIG_C * rng.standard_normal(NPAR * NSER)
    steps = []
    for _ in range(t_end_periods):
        steps += ["Discharge at 140 A for 20 seconds", "Discharge at 60 A for 280 seconds"]
    out = lp.solve(netlist=netlist, sim_func=sim_func, parameter_values=pv0.copy(),
                   experiment=pybamm.Experiment(steps, period="1 second"),
                   inputs={"Contact resistance [Ohm]": np.clip(rcell, 1e-4, None)}, initial_soc=1.0)
    I = out["Cell current [A]"]; t = out["Time [s]"]; R = out["Cell internal resistance [Ohm]"]
    mean = I.mean(axis=1, keepdims=True) * 1.0
    ratio_t = (I / mean)                      # per cell, per time
    burst0 = ratio_t[1].max()                 # first second of the first burst
    heat = (I ** 2 * R)                        # per cell
    Eh = np.trapezoid(heat, t, axis=0)
    return dict(burst_ratio_start=float(burst0), I_ratio_rms=float(np.sqrt(np.trapezoid(I ** 2, t, axis=0)).max() / np.sqrt(np.trapezoid(I ** 2, t, axis=0)).mean()),
                heat_ratio=float(Eh.max() / Eh.mean()), Vpack_min=float(out["Pack terminal voltage [V]"].min()), t_end=float(t[-1]))

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    res = []
    for s in range(n):
        t0 = time.time(); r = run(s); r["secs"] = round(time.time() - t0, 1); res.append(r); print(s, r, flush=True)
    keys = ["burst_ratio_start", "I_ratio_rms", "heat_ratio"]
    summ = {k: dict(mean=float(np.mean([r[k] for r in res])), p95=float(np.percentile([r[k] for r in res], 95)), max=float(np.max([r[k] for r in res]))) for k in keys}
    summ["twin_static_p95_current"] = d["f"]; summ["twin_static_p95_heat"] = d["f"] ** 2; summ["n"] = n
    print(json.dumps(summ, indent=1))
    json.dump(dict(runs=res, summary=summ), open("liionpack_results.json", "w"), indent=1)
