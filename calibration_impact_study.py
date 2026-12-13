#!/usr/bin/env python3
"""Bench calibration impact: pre-bench reference vs calib.json, and how much the headline results depend on the
two fitted values the bench report itself questions (cp_cell, Q_cell) and on the measured DC resistance range.

Source of calib.json: BESS-Twin_Bench_Test_Report_T1-T7.pdf, Section 10 (one Molicel P28A, cell B-02, tests T1-T7,
calibrate.py on the logger CSV files). Everything here is simulation with those inputs; nothing is a new measurement.

Variants (each starts from calib.json and changes one stated input):
  prebench          data-sheet and ASM values only (BESS_CALIB=none), the frozen pre-bench reference
  calibrated        calib.json as committed (Q 2.760 Ah logger fit, cp 1246 J/kg/K, generic OCV)
  Q_clamp_2748      Q_cell = 2.748 Ah, the clamp / e-load capacity of T1 (logger reads +0.45 %)
  cp_950            cp_cell = 950 J/kg/K, the pre-bench value (the T2 single-node fit includes can-NTC lag)
  cp_1100           cp_cell = 1100 J/kg/K, mid-way
  R25_18_0          R25 = 18.0 mOhm, B-02's 1 s drop in T4 (18.2 mOhm) less about 0.2 mOhm of 1 s polarisation
  R25_18_8          R25 = 18.8 mOhm, the mean 2 s DC resistance of the four cells in T5a
  OCV_T1            the OCV curve rebuilt from the T1 table in the report (V + I (R25 + R_p) at 0.56 A)
  cp950_R18_0       cp 950 and R25 18.0 together
  cp950_R18_8_Q2748 cp 950, R25 18.8 and Q 2.748 together (the most pessimistic combination checked)

    python3 calibration_impact_study.py        writes results_calibration_impact.json
"""
import copy, json, os
import bess_platform as bp

HERE = os.path.dirname(os.path.abspath(__file__))
CAL = json.load(open(os.path.join(HERE, "calib.json")))
RECO = json.load(open(os.path.join(HERE, "configs", "recommended.json")))["designs"]
RB, RC = RECO["R-B 4S5P low-loss"], RECO["R-C 4S5P Ni low-loss"]

# T1 of the bench report (page 12): minutes into the 0.56 A discharge and cell voltage, cell B-02, 2.748 Ah to 2.5 V
T1 = [(0, 4.170), (10, 4.121), (20, 4.082), (30, 4.045), (40, 4.008), (50, 3.972), (60, 3.932), (70, 3.888), (80, 3.841),
      (90, 3.795), (100, 3.754), (110, 3.725), (120, 3.706), (130, 3.693), (140, 3.681), (150, 3.664), (160, 3.646),
      (170, 3.624), (180, 3.599), (190, 3.574), (200, 3.549), (210, 3.525), (220, 3.500), (230, 3.476), (240, 3.452),
      (250, 3.426), (260, 3.394), (262, 3.386), (264, 3.377), (266, 3.368), (268, 3.356), (270, 3.342), (272, 3.327),
      (274, 3.308), (276, 3.285), (278, 3.257), (280, 3.224), (282, 3.181), (284, 3.130), (286, 3.064), (288, 2.983),
      (290, 2.880), (292, 2.751), (294, 2.588), (294.4, 2.500)]

def ocv_from_t1(R25, R_p, I=0.56, t_end=294.4):
    pts = sorted((1 - t / t_end, v + I * (R25 + R_p)) for t, v in T1)
    def at(s):
        for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
            if s0 <= s <= s1: return v0 + (v1 - v0) * (s - s0) / (s1 - s0)
        return pts[-1][1]
    return [[s, round(at(s), 4)] for s in (0.0, 0.05, 0.10, 0.20, 0.40, 0.50, 0.60, 0.80, 0.90, 1.0)]

def cal(**kw):
    c = {k: v for k, v in CAL.items() if k != "cell"}; c.update(kw); return c

VARIANTS = {
    "prebench": None,
    "calibrated": cal(),
    "Q_clamp_2748": cal(Q_cell=2.748),
    "cp_950": cal(cp_cell=950.0),
    "cp_1100": cal(cp_cell=1100.0),
    "R25_18_0": cal(R25=0.0180),
    "R25_18_8": cal(R25=0.0188),
    "OCV_T1": cal(OCV=ocv_from_t1(CAL["R25"], CAL["R_p"])),
    "cp950_R18_0": cal(cp_cell=950.0, R25=0.0180),
    "cp950_R18_8_Q2748": cal(cp_cell=950.0, R25=0.0188, Q_cell=2.748),
}

def row(cfg, amb, age):
    r = bp.condition_run(cfg, None, amb, age); T = bp.build(cfg)["T_MAX"]
    return dict(t=r["t"], Wh=round(r["Wh"], 2), peak=round(r["Thot_max"], 2), reason=r["reason"],
                headroom=round(T - r["Thot_max"], 2), hit_ceiling=r["t60"] is not None)

def study():
    keep = copy.deepcopy(bp.CALIB)
    out = {}
    for name, c in VARIANTS.items():
        bp.load_calibration(c or {})
        r = bp.evaluate(name, RB)
        tf = bp.target_finder(4, [3, 4, 5, 6], amb=40.0, head=bp.MARGIN_K, age="new")
        w = tf["winner"]
        out[name] = dict(
            inputs={k: v for k, v in (c or {}).items() if k != "OCV"} | ({"OCV": c["OCV"]} if c and "OCV" in c else {}),
            RB_new_25C=row(RB, 25.0, "new"), RB_new_40C=row(RB, 40.0, "new"),
            RB_eol_25C=row(RB, 25.0, "eol"), RB_eol_40C=row(RB, 40.0, "eol"),
            RC_new_40C=row(RC, 40.0, "new"),
            RB_R4=[v[2] for v in r["verdicts"] if v[0] == "R4 / C1"][0],
            RB_not_pass=[f"{v[0]}={v[2]}" for v in r["verdicts"] if v[2] != "PASS" and v[0] != "C10"],
            RB_derate40_3K=r["derate40_3K"],
            RB_eol40_current_for_3K=bp.what_if_current(RB, None, None, 40.0, "eol").get("k"),
            finder_new_40C=dict(searched=tf["n"], within_budget=tf["nBudget"], no_hard_failure=tf["nBoth"],
                                meet_every_target=tf["nQual"],
                                cheapest_qualifying=(dict(label=w["label"], inr=w["inr"], peak=round(w["peak"], 2)) if w else None)))
    bp.load_calibration(keep)
    cal_runs = {k: v for k, v in out.items() if k != "prebench"}
    summary = dict(
        RB_new_40C_peak_range_calibrated_variants=[min(v["RB_new_40C"]["peak"] for v in cal_runs.values()),
                                                   max(v["RB_new_40C"]["peak"] for v in cal_runs.values())],
        RB_new_40C_R4_in_every_calibrated_variant=sorted({v["RB_R4"] for v in cal_runs.values()}),
        RB_eol_40C_completes_in=[k for k, v in cal_runs.items() if not v["RB_eol_40C"]["hit_ceiling"]],
        RB_eol_40C_hits_60C_in=[k for k, v in cal_runs.items() if v["RB_eol_40C"]["hit_ceiling"]],
        meet_every_target_by_variant={k: v["finder_new_40C"]["meet_every_target"] for k, v in out.items()},
        reading=("New cells on a 40 C day: R-B keeps the 3 C headroom in every calibrated variant (robust). "
                 "Aged cells on a 40 C day: the result depends on cp_cell and R25; with the pre-bench heat capacity and the "
                 "measured 1-2 s resistance the 60 C ceiling is reached again, so the aged result stays provisional until T2 is "
                 "repeated with thermal paste (20 min) and the radiator / cold-plate tests are run."))
    return dict(tool="BESS-Twin calibration impact study", engine=bp.ENGINE_VERSION,
                source="calib.json = BESS-Twin_Bench_Test_Report_T1-T7.pdf Section 10 (cell B-02, T1-T7, calibrate.py)",
                note="Simulation only. Coolant offset 5 C above ambient and cold-plate conductance stay ASM in every variant.",
                variants=out, summary=summary)

if __name__ == "__main__":
    res = study()
    json.dump(res, open("results_calibration_impact.json", "w"), indent=1)
    for k, v in res["variants"].items():
        print(f"{k:<18} new40 {v['RB_new_40C']['peak']:6.2f} C {v['RB_new_40C']['t']:7.2f} s {v['RB_R4']:<9}"
              f" eol40 {v['RB_eol_40C']['peak']:6.2f} C {v['RB_eol_40C']['t']:7.2f} s | 640 search: {v['finder_new_40C']['meet_every_target']} meet every target")
    print(json.dumps(res["summary"], indent=1))
