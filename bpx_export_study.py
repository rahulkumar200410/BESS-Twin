#!/usr/bin/env python3
"""Challenger study: export the P28A cell model in BPX naming, with an ECM extension block; optional PyBaMM cross-check.

    python3 bpx_export_study.py      ->  exports/P28A_bpx_style.json, results_bpx_export.json
    (needs: pip install bpx; optional: pip install pybamm)

Not BPX-compliant, and not claimed to be. BPX (Battery Parameter eXchange, v1) describes physics-based models
(SPM, SPMe, DFN): electrode, electrolyte and separator parameters that a single-cell bench with a multimeter cannot
measure and that we do not have for the P28A. The engine is an equivalent-circuit model (ECM). So the file uses BPX's
Header / Parameterisation / Cell field names where a P28A value exists, and puts the ECM itself under BPX's own
free-form "User-defined" block as "ecm_extension". The bpx package's validator is run on it and its verdict recorded.
No electrode value is invented to make validation pass.

Checks:
  1. bpx validation of the file as exported, and of diagnostic variants (model type set to a BPX type; ecm_extension
     removed) so that the validator itself lists what a compliant file would still need. Errors are recorded, not hidden.
  2. Round trip: the ecm_extension is loaded back into the engine as a calibration dict, and mission M1 on R-B at
     10.7 W/K and 40 C must give the same hottest cell, energy and end time as the engine with calib.json.
  3. Optional PyBaMM cross-check: PyBaMM's own Thevenin ECM with the exported values (one average cell of R-B, M1 per
     cell = 28 A / 12 A, cell to coolant conductance 10.7/20 W/K, coolant at ambient + 5 C) against the engine's
     average-cell temperature and module voltage. Known model-form difference, stated before running: PyBaMM heats
     the RC branch as I x v_RC, the engine as v_RC^2 / R_p; the two agree only once the branch is settled.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "fmu"))
import bess_platform as bp
from module_stepper import ModuleStepper

OUT = "results_bpx_export.json"
EXPORT = os.path.join("exports", "P28A_bpx_style.json")
R_B = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
G = 10.7


def tag(k):
    return "calibrated (bench report T1-T7, calib.json)" if k in bp.CALIB else bp.PARAMS.get(k, (None, "ASM"))[1]


def export_obj():
    c = bp.CELLS["Molicel P28A"]; P = bp.P
    r, h = c["D"] / 2000.0, c["H"] / 1000.0
    vol = math.pi * r * r * h; area = 2 * math.pi * r * h + 2 * math.pi * r * r
    ext = dict(
        description="BESS-Twin equivalent-circuit cell model (one RC branch) and lumped thermal node, as used by bess_platform.py. "
                    "Not a BPX model type; carried in BPX's free-form User-defined block.",
        model="R0(T, SOC) + one RC branch + OCV(SOC); lumped cell heat capacity; module hot-cell rule T_hot = T + (f^2 - 1)(T - T_sink)",
        equations=dict(R0="max(R25 * exp(-R_T_slope * (T - 25)), R_floor) * (1 + soc_gain * exp(-SOC / soc_width))",
                       V="OCV(SOC) - I * (R0 + R_interconnect) - v_p", dv_p_dt="(I * R_p - v_p) / tau_p",
                       heat="I^2 * (R0 + R_interconnect) + v_p^2 / R_p", units="ohm, s, degC, A per cell"),
        parameters={
            "R25 [Ohm]": dict(value=c["R25"], source=tag("R25") if "R25" in bp.CALIB else "data sheet"),
            "R_T_slope [K-1]": dict(value=P["R_T_slope"], source=tag("R_T_slope")),
            "R_floor [Ohm]": dict(value=P["R_floor"], source=tag("R_floor")),
            "soc_gain [-]": dict(value=P["soc_gain"], source=tag("soc_gain")),
            "soc_width [-]": dict(value=P["soc_width"], source=tag("soc_width")),
            "R_p [Ohm]": dict(value=P["R_p"], source=tag("R_p")),
            "tau_p [s]": dict(value=P["tau_p"], source=tag("tau_p")),
            "Specific heat capacity [J.K-1.kg-1]": dict(value=P["cp_cell"], source=tag("cp_cell")),
            "Mass [kg]": dict(value=c["m"], source="data sheet"),
            "R_interconnect Cu-Ni [Ohm]": dict(value=P["R_ic_CuNi"], source=tag("R_ic_CuNi")),
            "R_interconnect Ni [Ohm]": dict(value=P["R_ic_Ni"], source=tag("R_ic_Ni")),
            "Capacity [A.h]": dict(value=c["Q"], source="calibrated (bench T1)" if "Q_cell" in bp.CALIB else "data sheet"),
            "End of life capacity factor [-]": dict(value=P["eol_cap"], source=tag("eol_cap")),
            "End of life resistance factor [-]": dict(value=P["eol_res"], source=tag("eol_res")),
        },
        ocv_table=dict(soc=[s for s, _ in bp.OCV], voltage_V=[v for _, v in bp.OCV],
                       source="generic NMC table, ASM (bess_platform.OCV); calib.json has no OCV table"),
        module_context=dict(design="R-B 4S5P, Cu-Ni busbar, liquid cold plates", plate_conductance_W_per_K=G,
                            coolant_above_ambient_K=dict(value=P["sink_offset_liquid"], source=tag("sink_offset_liquid")),
                            note="module-level values, for use with the hot-cell rule; not cell properties"))
    cell = {
        "Lower voltage cut-off [V]": c["Vmin"], "Upper voltage cut-off [V]": c["Vmax"],
        "Nominal cell capacity [A.h]": c["Q"], "Reference temperature [K]": 298.15,
        "Specific heat capacity [J.K-1.kg-1]": P["cp_cell"],
        "Volume [m3]": float(f"{vol:.6g}"), "External surface area [m2]": float(f"{area:.6g}"),
        "Density [kg.m-3]": float(f"{c['m'] / vol:.6g}"),
    }
    return {
        "Header": {"BPX": "1.0.0", "Title": "Molicel INR-18650-P28A, BESS-Twin ECM (BPX-style, not BPX-compliant)",
                   "Description": "Cylindrical 18650 (18.6 x 65.2 mm, data sheet). Cell fields in BPX naming where a value exists; "
                                  "volume, area and density derived from data-sheet size and mass. ECM under User-defined/ecm_extension.",
                   "References": "Molicel INR-18650-P28A data sheet; BESS-Twin Laboratory Bench Test Report T1-T7 (bench/report/)",
                   "Model": "ECM"},
        "Parameterisation": {"Cell": cell, "User-defined": {"description": "BESS-Twin extension", "ecm_extension": ext}},
    }


def validate(obj):
    """bpx's own validator on the exported file and on diagnostic variants (never written out): the Header model type
    set to a BPX type, and the ecm_extension removed, so that every remaining gap is listed by the validator itself."""
    import bpx, copy
    def variant(model=None, drop_ext=False):
        o = copy.deepcopy(obj)
        if model: o["Header"]["Model"] = model
        if drop_ext: o["Parameterisation"]["User-defined"] = {"description": "extension removed for this check"}
        return o
    cases = [("as_exported", variant()), ("model_Partial", variant("Partial")), ("model_Partial_without_ecm_extension", variant("Partial", True)),
             ("model_SPM_without_ecm_extension", variant("SPM", True)), ("model_DFN_without_ecm_extension", variant("DFN", True))]
    out = {}
    for label, o in cases:
        try:
            bpx.parse_bpx_obj(o); out[label] = dict(valid=True, errors=[])
        except Exception as e:
            errs = getattr(e, "errors", None)
            lst = ([".".join(str(x) for x in er.get("loc", ())) + ": " + er.get("msg", "") for er in errs()] if callable(errs)
                   else ["parse error in a User-defined text value: " + str(e).splitlines()[0]])
            out[label] = dict(valid=False, n_errors=len(lst), errors=sorted(set(lst)))
    return out


def ext_to_calib(ext):
    p = ext["parameters"]
    return {"R25": p["R25 [Ohm]"]["value"], "R_T_slope": p["R_T_slope [K-1]"]["value"], "soc_gain": p["soc_gain [-]"]["value"],
            "R_p": p["R_p [Ohm]"]["value"], "tau_p": p["tau_p [s]"]["value"], "cp_cell": p["Specific heat capacity [J.K-1.kg-1]"]["value"],
            "R_ic_CuNi": p["R_interconnect Cu-Ni [Ohm]"]["value"], "R_ic_Ni": p["R_interconnect Ni [Ohm]"]["value"],
            "Q_cell": p["Capacity [A.h]"]["value"]}


def run_RB():
    keep = bp.P["cool_scale"]
    try:
        bp.P["cool_scale"] = keep * G / bp.FEM_G_TWIN; d = bp.build(R_B)
    finally:
        bp.P["cool_scale"] = keep
    return bp.sim(d, bp.mission_profile(d["mission"]), 40.0, temp_stop=False)


def round_trip(obj):
    ref = run_RB(); src = bp.CALIB_SOURCE; cal = dict(bp.CALIB)
    try:
        bp.load_calibration(ext_to_calib(obj["Parameterisation"]["User-defined"]["ecm_extension"]))
        rt = run_RB()
    finally:
        bp.load_calibration(src if src and os.path.exists(str(src)) else cal)
    return dict(engine=dict(peak=round(ref["Thot_max"], 9), Wh=round(ref["Wh"], 9), t=ref["t"], reason=ref["reason"]),
                from_export=dict(peak=round(rt["Thot_max"], 9), Wh=round(rt["Wh"], 9), t=rt["t"], reason=rt["reason"]),
                identical=bool(abs(ref["Thot_max"] - rt["Thot_max"]) < 1e-9 and abs(ref["Wh"] - rt["Wh"]) < 1e-9 and ref["t"] == rt["t"]))


def pybamm_check(obj, t_end=480.0, amb=40.0):
    try:
        import pybamm, numpy as np
    except ImportError:
        return dict(status="not run: pybamm not installed")
    ext = obj["Parameterisation"]["User-defined"]["ecm_extension"]; p = {k: v["value"] for k, v in ext["parameters"].items()}
    keep = bp.P["cool_scale"]
    try:
        bp.P["cool_scale"] = keep * G / bp.FEM_G_TWIN; d = bp.build(R_B)
    finally:
        bp.P["cool_scale"] = keep
    N, NP, NS = d["N"], d["NP"], d["NS"]; ric = d["ric"]
    s_tab = ext["ocv_table"]["soc"]; v_tab = ext["ocv_table"]["voltage_V"]
    def r0(T_cell, current, soc):
        R = pybamm.maximum(p["R25 [Ohm]"] * pybamm.exp(-p["R_T_slope [K-1]"] * (T_cell - 25.0)), p["R_floor [Ohm]"])
        return R * (1.0 + p["soc_gain [-]"] * pybamm.exp(-soc / p["soc_width [-]"])) + ric
    pv = pybamm.equivalent_circuit.Thevenin().default_parameter_values
    Tsink = amb + ext["module_context"]["coolant_above_ambient_K"]["value"]
    pv.update({
        "Cell capacity [A.h]": p["Capacity [A.h]"], "Nominal cell capacity [A.h]": p["Capacity [A.h]"],
        "Initial SoC": 1.0, "Initial temperature [K]": amb + 273.15, "Ambient temperature [K]": Tsink + 273.15,
        "Upper voltage cut-off [V]": 4.4, "Lower voltage cut-off [V]": 2.5,
        "Open-circuit voltage [V]": lambda sto: pybamm.Interpolant(np.array(s_tab), np.array(v_tab), sto, interpolator="linear"),
        "Entropic change [V/K]": 0.0,
        "R0 [Ohm]": r0, "R1 [Ohm]": p["R_p [Ohm]"], "C1 [F]": p["tau_p [s]"] / p["R_p [Ohm]"],
        "Element-1 initial overpotential [V]": 0.0,
        "Cell thermal mass [J/K]": p["Mass [kg]"] * p["Specific heat capacity [J.K-1.kg-1]"],
        "Cell-jig heat transfer coefficient [W/K]": d["cool"]["G_ca"] / N,
        "Jig thermal mass [J/K]": 1.0, "Jig-air heat transfer coefficient [W/K]": 1.0e4,
    }, check_already_exists=False)
    mm = d["mission"]; Ib, I0 = mm["burst"] / NP, mm["base"] / NP
    steps, t = [], 0.0
    while t < t_end - 1e-9:
        ph = t % mm["period_s"]
        if ph < mm["burst_s"]:
            dur = min(mm["burst_s"] - ph, t_end - t); steps.append(f"Discharge at {Ib:g} A for {dur:g} seconds")
        else:
            dur = min(mm["period_s"] - ph, t_end - t); steps.append(f"Discharge at {I0:g} A for {dur:g} seconds")
        t += dur
    exp = pybamm.Experiment([s + " (0.25 second period)" for s in steps])
    model = pybamm.equivalent_circuit.Thevenin()
    model.events = [e for e in model.events if "SoC" not in e.name]   # the engine also starts at exactly SOC = 1
    sim = pybamm.Simulation(model, parameter_values=pv, experiment=exp, solver=pybamm.IDAKLUSolver(rtol=1e-8, atol=1e-8))
    sol = sim.solve()
    tt = sol["Time [s]"].entries; Tc = sol["Cell temperature [degC]"].entries; V = sol["Voltage [V]"].entries
    m = ModuleStepper(d, amb); prof = bp.mission_profile(mm); eng = {}
    while m.t < t_end - 1e-9:
        tk = m.t; m.step(prof(tk), 0.25); eng[round(m.t, 2)] = (m.th.Tc, m.V / NS, m.Thot)
    # compare at whole seconds (PyBaMM output at 0.25 s; the engine's V is the step's start value, so compare V at t with PyBaMM at t - 0.25)
    pts = [k for k in eng if abs(k - round(k)) < 1e-9]
    pb_T = lambda s: float(np.interp(s, tt, Tc)); pb_V = lambda s: float(np.interp(s, tt, V))
    dT = [pb_T(k) - eng[k][0] for k in pts]; dV = [pb_V(k - 0.25) - eng[k][1] for k in pts]
    f = d["f"]; hot_pb = max(pb_T(k) + (f * f - 1) * max(0.0, pb_T(k) - Tsink) for k in pts)
    return dict(status="run", pybamm_version=pybamm.__version__, model="pybamm.equivalent_circuit.Thevenin, 1 RC element, IDAKLU solver rtol 1e-8; SoC-limit events removed (start at SOC = 1, like the engine)",
                case="R-B average cell, M1 per cell (28 A / 12 A), 40 C, 480 s, coolant at ambient + 5 C",
                max_abs_dT_avg_K=round(max(abs(x) for x in dT), 4), dT_end_K=round(dT[-1], 4),
                max_abs_dV_cell_mV=round(max(abs(x) for x in dV) * 1e3, 3),
                hot_cell_peak_engine_C=round(max(e[2] for e in eng.values()), 3), hot_cell_peak_pybamm_rule_C=round(hot_pb, 3),
                note="differences include the RC heat term (I x v_RC in PyBaMM vs v_RC^2 / R_p in the engine) and explicit Euler (0.25 s) vs an implicit solver")


def main():
    obj = export_obj()
    os.makedirs(os.path.dirname(EXPORT), exist_ok=True)
    json.dump(obj, open(EXPORT, "w"), indent=1)
    val = validate(obj); rt = round_trip(obj)
    try:
        pb = pybamm_check(obj)
    except Exception as e:   # optional; recorded, not hidden
        pb = dict(status="failed: " + str(e).splitlines()[0][:200])
    out = dict(study="BPX-style export of the P28A ECM (+ ecm_extension), bpx validation, engine round trip, optional PyBaMM cross-check",
               export_file=EXPORT, compliance="NOT BPX-compliant (ECM is not a BPX model type; electrode/electrolyte/separator data do not exist for P28A here)",
               bpx_package=__import__("bpx").__version__ if hasattr(__import__("bpx"), "__version__") else "installed",
               validation=val, round_trip=rt, pybamm=pb)
    json.dump(out, open(OUT, "w"), indent=1)
    print(json.dumps(dict(valid=[v["valid"] for v in val.values()], n_err=[v.get("n_errors") for v in val.values()], rt=rt["identical"], pybamm=pb), indent=0)[:1500])


if __name__ == "__main__":
    main()
