"""Independent cross-check of the BESS-Twin lumped model with PyBaMM (DFN and SPMe).
No public PyBaMM parameter set exists for the Molicel P28A. Published sets are scaled
(electrode width) to 2.8 Ah so the mission runs at the same C-rate (10C burst, 4.3C base)."""
import os, sys, json, time, numpy as np, pybamm
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bess_platform as B
pybamm.set_logging_level("ERROR")
RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
d = B.build(RB); N, NP = d["N"], d["NP"]
POWER = ["Ecker2015", "Marquis2019", "Mohtat2020", "NCA_Kim2011"]
ENERGY = ["Chen2020", "Ai2020", "Ramadass2004", "Prada2013"]
R_DS = 0.020   # P28A data sheet DC resistance, 10 A / 1 s

def twin(T):
    log = []
    orig = B.Thermal.step
    def step(self, q, dt): log.append(q); return orig(self, q, dt)
    B.Thermal.step = step
    r = B.sim(d, B.mission_profile(d["mission"]), T, trace=True)
    B.Thermal.step = orig
    q = np.array(log) / N
    return r, q

def prep(name, T, Rc=0.0):
    pv = pybamm.ParameterValues(name)
    Q0 = pv["Nominal cell capacity [A.h]"]
    vmin = max(2.5, pv["Lower voltage cut-off [V]"])
    pv.update({"Ambient temperature [K]": 273.15 + T, "Initial temperature [K]": 273.15 + T,
               "Contact resistance [Ohm]": Rc}, check_already_exists=False)
    # scale electrode width so the usable capacity (C/5 to the cut-off) is 2.8 Ah
    for _ in range(3):
        m = pybamm.lithium_ion.SPMe({"contact resistance": "true"})
        sol = pybamm.Simulation(m, parameter_values=pv, experiment=pybamm.Experiment([f"Discharge at C/5 until {vmin} V"])).solve(initial_soc=1.0)
        Ah = float(sol["Discharge capacity [A.h]"].entries[-1])
        k = 2.8 / Ah
        pv.update({"Electrode width [m]": pv["Electrode width [m]"] * k,
                   "Nominal cell capacity [A.h]": pv["Nominal cell capacity [A.h]"] * k})
        if abs(k - 1) < 0.01: break
    return pv, vmin, Q0, Ah

def pyb(name, T, model="DFN", Rc=0.0):
    pv, vmin, Q0, Ah = prep(name, T, Rc)
    steps = []
    for _ in range(4):
        steps += [f"Discharge at 28 A for 20 seconds or until {vmin} V", f"Discharge at 12 A for 280 seconds or until {vmin} V"]
    m = getattr(pybamm.lithium_ion, model)({"contact resistance": "true"})
    sol = pybamm.Simulation(m, parameter_values=pv, experiment=pybamm.Experiment(steps, period="1 second")).solve(initial_soc=1.0)
    t = sol["Time [s]"].entries; V = sol["Voltage [V]"].entries; I = sol["Current [A]"].entries
    q = I * (sol["Bulk open-circuit voltage [V]"].entries - V)   # irreversible (Bernardi) heat, as the twin
    ocv0 = sol["Bulk open-circuit voltage [V]"].entries[0]
    R1 = (ocv0 - V[1]) / I[1] if ocv0 is not None else None
    Wh = float(np.trapezoid(V * I, t) / 3600)
    return dict(Ah=Ah, t=t, V=V, I=I, q=q, tend=float(t[-1]), Vmin=float(V.min()), Wh=Wh, R1=R1, Q0=Q0, vmin=vmin)

def hybrid(T, tq, q_cell):
    """PyBaMM per-cell heat fed into the twin's thermal network and hot-cell rule."""
    th = B.Thermal(d, T); dt = 0.25; t = 0.0; Th = T; Tc = T
    while t < tq[-1]:
        qi = np.interp(t, tq, q_cell) * N
        th.step(qi, dt); t += dt
        Th = max(Th, B.hot(th.Tc, th.Tsink, d["f"])); Tc = max(Tc, th.Tc)
    return Th, Tc


out = {}
for T in (25.0, 40.0):
    r, qt = twin(T)
    out[f"twin_{int(T)}"] = dict(tend=r["t"], Wh_cell=r["Wh"] / N, Thot=r["Thot_max"], Tavg=r["Tavg_max"],
        q_mean_cell=float(qt.mean()), Q_kJ_cell=r["Qloss_kJ"] / N, Vmin_cell=r["Vmin"] / d["NS"])
    np.savez(f"trace_twin_{int(T)}.npz", curve=np.array(r["curve"]), q=qt)
    print("TWIN", T, out[f"twin_{int(T)}"], flush=True)
    for name in POWER + (ENERGY if T == 25.0 else []):
        Rc = 0.0
        for variant in ("native", "Rmatched"):
            if variant == "Rmatched":
                if name in ENERGY: continue
                Rc = max(0.0, R_DS - out[f"{name}_native_{int(T)}"]["R1_mohm"] / 1000) if T == 25.0 else out[f"{name}_Rmatched_25"]["Rc_mohm"] / 1000
            for model in ("DFN", "SPMe"):
                key = f"{name}_{variant}_{int(T)}" + ("" if model == "DFN" else "_SPMe")
                t0 = time.time()
                try:
                    p = pyb(name, T, model, Rc)
                    Th, Tc = hybrid(T, p["t"], p["q"])
                    out[key] = dict(tend=p["tend"], Vmin=p["Vmin"], Wh_cell=p["Wh"], R1_mohm=1000 * p["R1"], Rc_mohm=1000 * Rc,
                        q_mean_cell=float(np.trapezoid(p["q"], p["t"]) / p["tend"]), Q_kJ_cell=float(np.trapezoid(p["q"], p["t"]) / 1000),
                        Thot_hybrid=Th, Tavg_hybrid=Tc, Q0=p["Q0"], secs=round(time.time() - t0, 1))
                    if model == "DFN": np.savez(f"trace_{name}_{variant}_{int(T)}.npz", t=p["t"], V=p["V"], q=p["q"])
                except Exception as e:
                    out[key] = dict(error=str(e)[:200])
                print(key, {k: round(float(v), 2) for k, v in out[key].items() if k != "error"} or out[key], flush=True)
json.dump(out, open("pybamm_results.json", "w"), indent=1, default=float)
