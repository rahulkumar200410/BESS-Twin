#!/usr/bin/env python3
"""
Re-run every published result and compare it with the committed file.

    python3 reproduce.py            all studies listed in STUDIES and SCRIPTS below (about 10 minutes)
    python3 reproduce.py --quick    skip the slow ones (640-design search, uncertainty studies, LFP and reuse studies)

Coverage, stated precisely: every committed results_*.json file EXCEPT results_test_value_RB.json (the test-value ranking,
regenerated only by hand with bess_platform.test_value_ranking) is regenerated and compared, plus
literature_calibration.json and the four browser-against-Python parity tests. Not covered here: the FEM / CFD
cooling runs (cfd/ with OpenFOAM and crosscheck/, separate solvers; results quoted in the design doc), datasets/mendeley_status.py
(network check, results_mendeley_datasets.json), bench/report_tables.py (PDF table extraction; pinned by tests/test_challengers.py) and bench/calibrate.py (needs real
or synthetic bench CSV files; its self-test is bench/validation_selftest). results_tables.md / tables_*.md are written but not compared, and numbers typed into
the deck, README and docs are checked by the test suite only where a test names them.

Calibration: bess_platform.py applies calib.json (bench report, cell B-02) on import, so every study below is
regenerated in the calibrated state the committed files describe. literature_calibration.py is the one exception:
a pre-bench literature study, it always runs on data-sheet and ASM values. BESS_CALIB=none python3 reproduce.py
re-runs everything on the pre-bench reference instead (it will then differ from the committed, calibrated files).

Each study is run into a temporary folder. Strings, booleans and integers must match exactly; floats must
agree to a relative 1e-9 (1e-4 for the three least-squares challenger studies, marked in SCRIPTS) (the last digits can differ between machines because the maths library differs).
The Monte Carlo and uncertainty studies use a fixed seed, so they repeat. Exit code 0 = everything reproduced.
Also runs the browser-against-Python parity test when node is installed.
"""
import json, math, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIES = [  # (what, committed file, engine arguments, slow?)
    ("five reference designs (section 5.2-5.4)", "results.json", [], False),
    ("design-space exploration (5.5)", "results_design_space.json", ["--config", "configs/design_space.json"], False),
    ("recommended candidates (5.6, 5.7)", "results_recommended.json", ["--config", "configs/recommended.json"], False),
    ("model against published P28A data (9.5)", "results_evidence.json", ["--evidence"], False),
    ("640-design search (5.8)", "results_search.json", ["--search"], True),
    ("uncertainty study, R-B, 300 samples (5.9)", "results_uq_RB.json",
     ["--config", "configs/recommended.json", "--uq", "R-B 4S5P low-loss"], True),
    ("AI co-pilot, R-B cooling region meeting the 57 C target, validated on 441 runs (5.13)", "results_ai_RB.json",
     ["--config", "configs/recommended.json", "--ai", "R-B 4S5P low-loss"], False),
    ("India climate check + BPAN-ready passport, R-B, 17 cities (5.14)", "results_climate_RB.json",
     ["--climate", "R-B 4S5P low-loss"], False),
    ("AIS-156 readiness, FEM-bounded cooling, sensing offset, R-B (5.15)", "results_ais156.json",
     ["--ais", "R-B 4S5P low-loss"], False),
    ("uncertainty, R-B, wider literature coolant range", "results_uq_RB_lit_conservative.json",
     ["--config", "configs/recommended.json", "--uq-lit-conservative", "R-B 4S5P low-loss"], True),
    ("uncertainty study, R-C, 300 samples", "results_uq_RC.json", ["--config", "configs/recommended.json", "--uq", "R-C 4S5P Ni low-loss"], True),
    ("uncertainty study, 2a, 300 samples", "results_uq_2a.json", ["--config", "configs/recommended.json", "--uq", "2a 4S4P (v2 pick)"], True),
]
SCRIPTS = [  # (what, script, file it writes, slow?) -- run in a temporary folder that links the committed inputs
    ("paired McNemar / Holm comparison", "paired_study.py", "results_paired.json", False),
    ("scenario study: finder, new vs end-of-life, what-ifs, cost boundary", "scenario_study.py", "results_scenarios.json", False),
    ("equal-budget AI comparison (21 runs each, 441 reference)", "ai_baseline_study.py", "results_ai_baseline.json", False),
    ("LFP as data, home backup", "lfp_study.py", "results_lfp.json", True),
    ("one engine, three products", "reuse_study.py", "results_reuse.json", True),
    ("decision study: horizons, current range, coolant crossing, smallest change, two named verdicts, scenario and review IDs", "decision_study.py", "results_decision.json", False),
    ("BOM price sensitivity with dated listings (R-B vs R-C)", "bom_sensitivity.py", "results_bom_sensitivity.json", False),
    ("extra studies: aged-cell current derate, R-B vs R-C trade", "extra_studies.py", "results_extra.json", False),
    ("coolant offset from published radiator conductances (refs 31, 32)", "coolant_offset_literature.py", "results_coolant_lit.json", False),
    ("P28A resistance fitted to published discharge data (Battery Mooch)", "literature_calibration.py", "literature_calibration.json", False),
    ("per-cell thermal network (20 nodes) vs the lumped hot-cell rule, FEM G, end of life, BMS heat", "thermal_network_study.py", "results_thermal_network.json", False),
    ("R-B at twin vs FEM plate conductance: peak, current and coolant rise for 3 K", "cooling_bounds_study.py", "results_cooling_bounds.json", False),
    ("cooling design basis (FEM 10.7 W/K), optimistic 12.5 and FEM low 8.0: interface requirement and acceptance tests", "design_basis_study.py", "results_design_basis.json", False),
    ("design-basis extras: Monte Carlo (R-B, R-C) and the 640-design search funnel at 10.7 W/K (13 Dec)", "design_basis_extras_study.py", "results_design_basis_extras.json", True),
    ("AIS-156 GAPs A3-A5 closed as costed design changes: mux, sensor trip over both plate values, pack fuse (13 Dec)", "ais156_fixes_study.py", "results_ais156_fixes.json", False),
    ("charge and life: thermally coupled CC-CV with the BMS charge window, Arrhenius duty-cycle life (13 Dec)", "charge_life_study.py", "results_charge_life.json", False),
    ("system scope: R6 / R7 with the module carrying its own cooling loop, all 640 designs (13 Dec)", "system_scope_study.py", "results_system_scope.json", False),
    ("literature checks: charge model vs P28A data sheet, plate conductance vs a measured 18650 cooling coefficient, ageing Ea (13 Dec)", "literature_checks_study.py", "results_literature_checks.json", False),
    ("thermal-propagation screening: one cell in runaway (NASA FTRC 18650 heat), 20-cell network, vent-path threshold (13 Dec)", "propagation_screening_study.py", "results_propagation_screening.json", False),
    ("widened search (+ Molicel P30B, P45B, P50B, 7 in parallel), drop-one-rule and near misses (13 Dec)", "search_extended_study.py", "results_search_extended.json", False),
    ("why few of 640 qualify: the same verdicts as an engineering cascade, one design family survives (13 Dec)", "search_explained_study.py", "results_search_explained.json", False),
    ("six public datasets (LG HG2, Molicel P42A, Panasonic 18650PF, Samsung 20R, NASA randomized usage, TUM VTC5A): cell model, R(T), heat, spread, ageing Ea (13 Dec; raw data optional)", "public_datasets_study.py", "results_public_datasets.json", True),
    ("bench calibration impact: pre-bench vs calib.json, cp / Q / R25 / OCV variants", "calibration_impact_study.py", "results_calibration_impact.json", True),
    ("India joint feasibility: 480 s + 100 Wh + 57 C together per city, new and aged, 10.7 W/K (14 Dec)", "india_joint_study.py", "results_india_joint.json", False),
    ("paired McNemar / Holm at the 10.7 W/K design basis (14 Dec)", "paired_study.py --basis 10.7", "results_paired_10p7.json", True),
    ("real drone flight loads (CMU AirLab, 196 flights) replayed through R-B, R-C, 2a (14 Dec; needs datasets/processed)", "flight_replay_study.py", "results_flight_replay.json", True),
    # challengers (14 Dec): the engine, calib.json and the verdicts are unchanged by them. The two least-squares studies
    # compare at a relative 1e-4: their weakly identified fits (three least-squares studies) (tau2, soc_gain) move in the 6th digit between SciPy builds.
    ("challenger: 2RC vs 1RC on the bench T4 pulse tables, held-out tests, identifiability (needs scipy)", "ecm2rc_study.py", "results_ecm_2rc.json", True, 1e-4),
    ("challenger: 2RC vs 1RC on public HPPC data (Panasonic 18650PF, 12 SOC x 5 pulses; needs scipy and datasets/processed)", "ecm2rc_public_study.py", "results_ecm_2rc_public.json", True, 1e-4),
    ("challenger: parallel current sharing vs measured branch currents (Stanford ladder modules; needs datasets/processed)", "stanford_parallel_study.py", "results_stanford_parallel.json", False),
    ("challenger: bench posterior (bootstrap of the report tables) and the hot-day Monte Carlo at 10.7 W/K (needs scipy; also writes calib_posterior.json)", "bench_posterior_study.py", "results_bench_posterior.json", True, 1e-4),
    ("challenger: FMI 2.0 co-simulation FMU of R-B run in FMPy against the engine (needs pythonfmu, fmpy)", "fmu_export_study.py", "results_fmu_export.json", False),
    ("challenger: BPX-style export of the P28A ECM, bpx validation, round trip, PyBaMM Thevenin cross-check (needs bpx; pybamm)", "bpx_export_study.py", "results_bpx_export.json", True),
]
NODE_TESTS = ["test_parity.js", "test_parity_lfp.js", "test_parity_finder.js", "test_parity_decision.js", "test_parity_chargelife.js", "test_parity_network.js"]

WALL_CLOCK = {"seconds"}   # run-time stamps some scripts record; not a result

def same(a, b, path="", tol=1e-9):
    """Return the first difference between two parsed JSON values, or None."""
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys(): return f"{path}: keys differ"
        for k in a:
            if k in WALL_CLOCK: continue
            d = same(a[k], b[k], f"{path}/{k}", tol)
            if d: return d
        return None
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): return f"{path}: length {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = same(x, y, f"{path}[{i}]", tol)
            if d: return d
        return None
    if isinstance(a, float) or isinstance(b, float):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            if math.isnan(a) and math.isnan(b): return None
            return None if abs(a - b) <= tol * max(1.0, abs(a), abs(b)) else f"{path}: {a} vs {b}"
        return f"{path}: type differs"
    return None if a == b else f"{path}: {a!r} vs {b!r}"

def main():
    quick = "--quick" in sys.argv
    tmp = tempfile.mkdtemp(prefix="bess-repro-")
    sys.path.insert(0, HERE); import bess_platform as _bp
    print(f"calibration in force: {_bp.CALIB_SOURCE or 'none (pre-bench reference: data-sheet and ASM values)'}"
          + (f" ({len(_bp.CALIB)} values)" if _bp.CALIB else "") + "\n")
    ok_all, t_all = True, time.time()
    try:
        for what, committed, args, slow in STUDIES:
            if quick and slow:
                print(f"SKIP   {what}"); continue
            out = os.path.join(tmp, committed)
            t0 = time.time()
            r = subprocess.run([sys.executable, os.path.join(HERE, "bess_platform.py"), *args, "--out", out,
                                "--tables", os.path.join(tmp, "tables.md")], cwd=HERE, capture_output=True, text=True)
            if r.returncode:
                print(f"ERROR  {what}\n{r.stderr[-400:]}"); ok_all = False; continue
            diff = same(json.load(open(out)), json.load(open(os.path.join(HERE, committed))))
            print(f"{'PASS ' if not diff else 'FAIL '}  {what}  [{time.time()-t0:.1f} s]" + (f"\n         first difference {diff}" if diff else ""))
            ok_all &= diff is None
        for what, script, committed, slow, *opt in SCRIPTS:
            tol = opt[0] if opt else 1e-9
            if quick and slow:
                print(f"SKIP   {what}"); continue
            work = tempfile.mkdtemp(dir=tmp)
            os.symlink(os.path.join(HERE, "configs"), os.path.join(work, "configs"))
            for f in os.listdir(HERE):   # committed inputs a script may read (never the file it writes)
                if f.startswith("results_") and f.endswith(".json") and f != committed:
                    os.symlink(os.path.join(HERE, f), os.path.join(work, f))
            t0 = time.time()
            env = dict(os.environ, PYTHONPATH=HERE)
            script, *sargs = script.split()
            r = subprocess.run([sys.executable, os.path.join(HERE, script), *sargs], cwd=work, capture_output=True, text=True, env=env)
            if r.returncode or not os.path.exists(os.path.join(work, committed)):
                print(f"ERROR  {what}\n{r.stderr[-400:]}"); ok_all = False; continue
            diff = same(json.load(open(os.path.join(work, committed))), json.load(open(os.path.join(HERE, committed))), tol=tol)
            print(f"{'PASS ' if not diff else 'FAIL '}  {what}  [{time.time()-t0:.1f} s]" + (f"\n         first difference {diff}" if diff else ""))
            ok_all &= diff is None
        node = shutil.which("node")
        for t in NODE_TESTS:
            if not node:
                print(f"SKIP   {t} (node not installed)"); continue
            r = subprocess.run([node, os.path.join(HERE, "web", t)], cwd=HERE, capture_output=True, text=True)
            last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
            print(f"{'PASS ' if r.returncode == 0 else 'FAIL '}  {t}\n         " + last)
            ok_all &= r.returncode == 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL RESULTS REPRODUCED' if ok_all else 'SOMETHING DID NOT REPRODUCE'} in {time.time()-t_all:.0f} s")
    sys.exit(0 if ok_all else 1)

if __name__ == "__main__":
    main()
