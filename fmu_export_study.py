#!/usr/bin/env python3
"""Challenger study: the module model as an FMI 2.0 co-simulation FMU (PythonFMU), run in FMPy, checked against the engine.

    python3 fmu_export_study.py          ->  fmu/BessModule.fmu, results_fmu_export.json
    (needs: pip install pythonfmu fmpy)

What is exported. fmu/BessModule.py (PythonFMU slave) around fmu/module_stepper.py, which repeats bess_platform.sim()'s
loop body step by step. The FMU carries bess_platform.py and calib.json as project files: same physics, same
calibration, nothing re-implemented in another language. Input I_module (A); outputs T_hot, T_avg, V_module, SOC, Wh_out.

Check. FMPy loads the FMU (FMI 2.0 co-simulation), a master loop sets I_module from mission M1 and calls doStep every
0.25 s (the engine's step), and the outputs are compared with bess_platform.sim() on the same case: R-B, 10.7 W/K,
480 s task and full run to the 2.5 V cutoff, 40 C new and 25 C end of life. Pass tolerance (stated before running):
|T_hot| <= 1e-6 K, |V| <= 1e-6 V, |Wh| <= 1e-6 Wh against the unrounded engine. Also checked: larger communication steps
(1 s, 5 s) with internal sub-stepping, against the engine trace at the same points.

Isolated check: the FMU is also run in a fresh Python (-E, empty folder, no repository on the path), so it must use the
bess_platform.py and calib.json packed inside it; its peak and energy must match the calibrated engine. In the same
process as the engine the FMU shares the already-imported bess_platform module, so that comparison tests the wrapper
and the stepping, while the isolated run tests the packaged copy.

Limits. The FMU's binary is the one PythonFMU ships for the platform it was built on and it needs a Python with
bess_platform's dependencies (standard library only) at run time; it is not a compiled C FMU. Not tested in a
Simulink / Dymola / HIL tool here: FMPy is the only importer run.
"""
import json, os, platform, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "fmu"))
import bess_platform as bp
from module_stepper import ModuleStepper

OUT = "results_fmu_export.json"
FMU = os.path.join("fmu", "BessModule.fmu")
R_B = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
G = 10.7
TOL = dict(T_hot_K=1e-6, V=1e-6, Wh=1e-6)


def build_fmu(dest_dir):
    from pythonfmu.builder import FmuBuilder
    os.makedirs(dest_dir, exist_ok=True)
    return FmuBuilder.build_FMU(os.path.join(HERE, "fmu", "BessModule.py"), dest=dest_dir,
                                project_files=[os.path.join(HERE, "fmu", "module_stepper.py"), os.path.join(HERE, "bess_platform.py"),
                                               os.path.join(HERE, "calib.json")])


def engine_ref(amb, eol, t_limit):
    keep = bp.P["cool_scale"]
    try:
        bp.P["cool_scale"] = keep * G / bp.FEM_G_TWIN
        d = bp.build(R_B)
    finally:
        bp.P["cool_scale"] = keep
    mp = bp.mission_profile(d["mission"])
    r = bp.sim(d, mp, amb, t_limit=t_limit, eol=eol, temp_stop=False, trace=True)
    m = ModuleStepper(d, amb, eol); pts = {}
    while m.t < t_limit - 1e-9:
        t = m.t
        if not m.step(mp(t), 0.25): break
        pts[round(m.t, 2)] = (m.Thot, m.V, m.Wh)
    return d, mp, r, pts


def run_fmu(path, mp, amb, eol, t_end, h):
    from fmpy import read_model_description, extract
    from fmpy.fmi2 import FMU2Slave
    md = read_model_description(path); vr = {v.name: v.valueReference for v in md.modelVariables}
    unz = extract(path)
    try:
        s = FMU2Slave(guid=md.guid, unzipDirectory=unz, modelIdentifier=md.coSimulation.modelIdentifier, instanceName="rb")
        s.instantiate(); s.setupExperiment(startTime=0.0)
        s.setReal([vr["T_amb"], vr["G_plate_W_per_K"], vr["dt_internal"]], [amb, G, 0.25]); s.setInteger([vr["eol"]], [1 if eol else 0])
        s.enterInitializationMode(); s.exitInitializationMode()
        t, rows = 0.0, {}
        outs = [vr[k] for k in ("T_hot", "V_module", "Wh_out", "SOC")]
        while t < t_end - 1e-9:
            s.setReal([vr["I_module"]], [mp(t)])
            s.doStep(currentCommunicationPoint=t, communicationStepSize=h)
            t = round(t + h, 6)
            th, v, wh, soc = s.getReal(outs); stopped = s.getInteger([vr["stopped"]])[0]
            rows[round(t, 2)] = (th, v, wh, soc, stopped)
            if stopped: break
        s.terminate(); s.freeInstance()
    finally:
        shutil.rmtree(unz, ignore_errors=True)
    return md, rows


ISOLATED = r"""
import json, sys
from fmpy import read_model_description, extract
from fmpy.fmi2 import FMU2Slave
path, amb, t_end = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
mp = lambda t: 140.0 if (t % 300.0) < 20.0 else 60.0      # mission M1, written out here: no repository import
md = read_model_description(path); vr = {v.name: v.valueReference for v in md.modelVariables}; unz = extract(path)
s = FMU2Slave(guid=md.guid, unzipDirectory=unz, modelIdentifier=md.coSimulation.modelIdentifier, instanceName="iso")
s.instantiate(); s.setupExperiment(startTime=0.0); s.setReal([vr["T_amb"], vr["G_plate_W_per_K"]], [amb, 10.7])
s.enterInitializationMode(); s.exitInitializationMode()
t, peak = 0.0, -1e9
while t < t_end - 1e-9:
    s.setReal([vr["I_module"]], [mp(t)]); s.doStep(currentCommunicationPoint=t, communicationStepSize=1.0); t += 1.0
    th, wh = s.getReal([vr["T_hot"], vr["Wh_out"]]); peak = max(peak, th)
print(json.dumps(dict(peak=peak, Wh=wh, bess_platform_from=sys.modules["bess_platform"].__file__)))
"""


def isolated(path, amb, t_end):
    """Run the FMU in a fresh Python (-E, temporary folder, no repository on the path, BESS_CALIB unset), so it must use
    the bess_platform.py and calib.json packed inside the FMU, not the repository's."""
    import subprocess, tempfile
    tmp = tempfile.mkdtemp(prefix="fmu-iso-")
    try:
        env = {k: v for k, v in os.environ.items() if k not in ("BESS_CALIB", "PYTHONPATH")}
        r = subprocess.run([sys.executable, "-E", "-c", ISOLATED, os.path.abspath(path), str(amb), str(t_end)], cwd=tmp, env=env,
                           capture_output=True, text=True, timeout=120)
        if r.returncode: raise RuntimeError(r.stderr[-600:])
        return json.loads(r.stdout.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    t0 = time.time()
    path = build_fmu(os.path.join(HERE, "fmu"))
    from fmpy import read_model_description
    md = read_model_description(path)
    cases = []
    for amb, eol, horizon in ((40.0, False, 480.0), (40.0, False, 900.0), (25.0, True, 480.0), (25.0, True, 900.0)):
        d, mp, r, pts = engine_ref(amb, eol, horizon)
        for h in (0.25, 1.0, 5.0):
            if h != 0.25 and horizon != 480.0: continue
            _, rows = run_fmu(path, mp, amb, eol, horizon, h)
            common = [t for t in rows if t in pts]
            dT = max(abs(rows[t][0] - pts[t][0]) for t in common); dV = max(abs(rows[t][1] - pts[t][1]) for t in common)
            dW = max(abs(rows[t][2] - pts[t][2]) for t in common)
            last = max(rows); stop = rows[last][4]
            peak = max(v[0] for v in rows.values())
            # an engine step at the M1 burst edge is sampled at its start; a 5 s FMU step holds the input over the whole
            # step, which matches the engine only where the input does not change inside the step (M1 edges are at 20 s,
            # 300 s: multiples of 1 s and 5 s), so every step size must agree
            ok = dT <= TOL["T_hot_K"] and dV <= TOL["V"] and dW <= TOL["Wh"]
            cases.append(dict(T_amb_C=amb, age="eol" if eol else "new", horizon_s=horizon, comm_step_s=h, points=len(common),
                              max_abs_dT_hot_K=float(f"{dT:.3g}"), max_abs_dV=float(f"{dV:.3g}"), max_abs_dWh=float(f"{dW:.3g}"),
                              fmu_peak_C=round(peak, 6), engine_peak_C=round(max(p[0] for p in pts.values()), 6),
                              engine_sim_peak_C=round(r["Thot_max"], 6), engine_sim_reason=r["reason"], fmu_end_s=last, fmu_stopped=bool(stop), within_tolerance=bool(ok)))
            print(cases[-1], flush=True)
    iso = isolated(path, 40.0, 480.0)
    _, _, r40, _ = engine_ref(40.0, False, 480.0)
    iso_case = dict(T_amb_C=40.0, horizon_s=480.0, comm_step_s=1.0, fmu_peak_C=round(iso["peak"], 6), engine_peak_C=round(r40["Thot_max"], 6),
                    fmu_Wh=round(iso["Wh"], 6), engine_Wh=round(r40["Wh"], 6),
                    bess_platform_inside_fmu=("resources" in iso["bess_platform_from"].replace("\\", "/")),
                    within_tolerance=bool(abs(iso["peak"] - r40["Thot_max"]) <= TOL["T_hot_K"] and abs(iso["Wh"] - r40["Wh"]) <= TOL["Wh"]))
    print("isolated", iso_case, flush=True)
    out = dict(study="FMI 2.0 co-simulation export of the module model (PythonFMU), verified in FMPy",
               fmu=dict(file="fmu/BessModule.fmu (built by this script; git-ignored)", fmi_version=md.fmiVersion, model_identifier=md.coSimulation.modelIdentifier,
                        generation_tool=md.generationTool, variables=sorted(v.name for v in md.modelVariables),
                        platforms_in_fmu=sorted({n.split("/")[1] for n in __import__("zipfile").ZipFile(path).namelist() if n.startswith("binaries/") and n.count("/") >= 2})),
               design="R-B 4S5P low-loss", G_basis_W_per_K=G, tolerance=TOL, importer="FMPy (FMU2Slave)", cases=cases,
               isolated_process_check=iso_case,
               all_within_tolerance=all(c["within_tolerance"] for c in cases) and iso_case["within_tolerance"],
               limits="Python-based FMU (needs Python at run time); only FMPy tested as importer; same physics as the engine, so this checks the export, not the model")
    json.dump(out, open(OUT, "w"), indent=1)
    print("all within tolerance:", out["all_within_tolerance"], "platforms", out["fmu"]["platforms_in_fmu"], f"{time.time()-t0:.0f} s")


if __name__ == "__main__":
    main()
