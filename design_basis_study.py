"""Cooling design basis and interface requirement, R-B on a 40 C day (bench-calibrated engine).

The twin's default cell-to-coolant conductance is 12.5 W/K (ASM). The 3D FEM of the chosen plate layout (two 4 mm
aluminium plates under and over the cells, crosscheck/fem3d_module.py) gives 8.0-10.7 W/K. This study therefore uses
  - 10.7 W/K, the FEM value for the chosen layout, as the DESIGN BASIS (what the module-side plates must deliver),
  - 12.5 W/K as the OPTIMISTIC case (the twin default, above anything the FEM produced),
  - 8.0 W/K as the FEM LOW case (what happens if the plates under-perform).
For each case and for new and end-of-life cells it reports the peak, the mission-current scale that keeps 3 K
headroom, and the coolant rise above ambient that keeps 3 K at full current. From those it derives the interface
requirement on the vehicle side (coolant rise, radiator conductance, flow) and the pass criteria of the two supplier
acceptance tests. It also repeats the 640-design target search at each conductance.

Simulation only; nothing here is a measurement. Run: python3 design_basis_study.py  ->  results_design_basis.json"""
import json
import bess_platform as bp

CASES = (("optimistic (twin default)", 12.5), ("design basis (FEM, chosen layout)", 10.7), ("FEM low", 8.0))
PUMP_W = 5.0            # pump heat into the loop, as in coolant_offset_literature.py
FLOW_L_MIN = 0.5        # CFD base case (crosscheck/cfd_summary.json, "case": 8 x 3 mm channel, 0.35 m/s)
RADIATORS = json.load(open("results_coolant_lit.json"))["radiators"]
HEAT = json.load(open("results_coolant_lit.json"))["module_heat_W"]

def cfg_of(name):
    c = json.load(open("configs/recommended.json"))["designs"][name]
    return {k: v for k, v in c.items() if not k.startswith("_")}

def at_G(G, fn):
    P = bp.P; keep = dict(P)
    try:
        P["cool_scale"] = keep["cool_scale"] * G / bp.FEM_G_TWIN
        return fn()
    finally:
        P.clear(); P.update(keep)

def case(cfg, G, age):
    """Full-mission result. 3 K current: new cells, engine max_derate on the full run (as cooling_bounds_study.py);
    end of life, the band of currents (1 % steps) that finish the 480 s task with >= 100 Wh and peak <= 57 C
    (as extra_studies.py). Coolant rise: the largest offset that keeps 3 K at full current, full run."""
    eol = age == "eol"
    def inner():
        P = bp.P; keep_off = P["sink_offset_liquid"]
        d = bp.build(cfg)
        r = bp.sim(d, bp.mission_profile(d["mission"]), 40.0, eol=eol)
        ok = lambda x: x["Thot_max"] <= 60.0 - bp.MARGIN_K and x["reason"] != "hot-cell limit"
        if not eol:
            k3 = dict(current_scale_for_3K=round(bp.max_derate(d, 40.0, bp.MARGIN_K), 4))
        else:
            band = []
            for i in range(70, 101):
                x = bp.sim(d, bp.mission_profile(d["mission"], i / 100), 40.0, eol=True, t_limit=bp.DEFAULT_REQ["R5_s"])
                if x["t"] >= bp.DEFAULT_REQ["R5_s"] - 1e-9 and x["Wh"] >= bp.DEFAULT_REQ["R5_Wh"] and x["Thot_max"] <= 60.0 - bp.MARGIN_K: band.append(i / 100)
            k3 = dict(task480_3K_current_band=[min(band), max(band)] if band else None)
        def run_off(so):
            P["sink_offset_liquid"] = so; dd = bp.build(cfg)
            return bp.sim(dd, bp.mission_profile(dd["mission"]), 40.0, eol=eol)
        if not ok(run_off(0.0)): rise = None
        else:
            lo, hi = 0.0, 15.0
            for _ in range(30):
                mid = (lo + hi) / 2
                if ok(run_off(mid)): lo = mid
                else: hi = mid
            rise = lo
        P["sink_offset_liquid"] = keep_off
        out = dict(Thot=round(r["Thot_max"], 2), headroom=round(60.0 - r["Thot_max"], 2), t=round(r["t"], 2),
                   Wh=round(r["Wh"], 2), reason=r["reason"],
                   status="PASS" if ok(r) else ("MARGINAL" if r["Thot_max"] < 60.0 and r["reason"] != "hot-cell limit" else "FAIL"),
                   coolant_rise_for_3K_C=None if rise is None else round(rise, 2))
        out.update(k3); return out
    return at_G(G, inner)

def main():
    RB, RC = cfg_of("R-B 4S5P low-loss"), cfg_of("R-C 4S5P Ni low-loss")
    out = dict(note="Simulation with the bench-calibrated engine (calib.json, cell B-02). 40 C ambient, full mission, coolant 5 C "
                    "above ambient (ASM) unless solved for. Plate conductance G = total cell heat / (mean cell temperature - coolant "
                    "temperature), the same definition as the 3D FEM.", cases={}, search={}, checker={})
    for lab, G in CASES:
        out["cases"][lab] = dict(G_W_per_K=G, R_B_new=case(RB, G, "new"), R_B_end_of_life=case(RB, G, "eol"), R_C_new=case(RC, G, "new"))
        ev = at_G(G, lambda: bp.evaluate("R-B", RB))
        cnt = {}
        for v in ev["verdicts"]: cnt[v[2]] = cnt.get(v[2], 0) + 1
        out["checker"][lab] = dict(counts=cnt, not_pass=[[v[0], v[2]] for v in ev["verdicts"] if v[2] != "PASS"])
        f = at_G(G, lambda: bp.target_finder(4, [3, 4, 5, 6]))
        w = f["winner"]
        out["search"][lab] = dict(n=f["n"], within_budget=f["nBudget"], no_hard_failure=f["nHardOk"], meet_every_target=f["nQual"],
                                  cheapest_qualifying=None if not w else dict(label=w["label"], bms=w["cfg"]["bms"], inr=w["inr"], peak=round(w["peak"], 2)))
    basis = out["cases"]["design basis (FEM, chosen layout)"]
    new, eol = basis["R_B_new"], basis["R_B_end_of_life"]
    need_new = (HEAT["new_40C"] + PUMP_W) / new["coolant_rise_for_3K_C"]
    need_eol = (HEAT["eol_40C"] + PUMP_W) / eol["coolant_rise_for_3K_C"] if eol["coolant_rise_for_3K_C"] else None
    out["interface_requirement"] = dict(
        IR1_module_side=dict(what="cell-to-coolant conductance of the assembled module (plates + pads + cells)", min_G_W_per_K=10.7,
                             basis="3D FEM of the chosen two-plate layout gives 8.0-10.7 W/K; the twin default 12.5 W/K is kept only as the optimistic case"),
        IR2_vehicle_side=dict(what="coolant supplied to the module inlet, steady state, 40 C ambient",
                              heat_to_reject_W=dict(new=HEAT["new_40C"], end_of_life=HEAT["eol_40C"], pump=PUMP_W),
                              max_coolant_rise_above_ambient_C=dict(new=new["coolant_rise_for_3K_C"], end_of_life=eol["coolant_rise_for_3K_C"]),
                              min_radiator_W_per_K=dict(new=round(need_new, 1), end_of_life=None if need_eol is None else round(need_eol, 1)),
                              min_flow_L_per_min=FLOW_L_MIN, coolant="50/50 water-glycol",
                              published_radiators_meeting_it=dict(new=[r["name"] for r in RADIATORS if r["W_per_K"] >= need_new],
                                                                  end_of_life=[r["name"] for r in RADIATORS if need_eol and r["W_per_K"] >= need_eol]),
                              alternative_for_end_of_life=(f"BMS derate: {eol['task480_3K_current_band'][0]*100:.0f}-{eol['task480_3K_current_band'][1]*100:.0f} % mission current keeps 3 K over the 480 s task with the standard 5 C loop (a revised mission the owner must accept)" if eol.get('task480_3K_current_band') else "no current from 70 to 100 % keeps 3 K over the 480 s task")))
    out["acceptance_tests"] = dict(
        AT1_cold_plate_conductance=dict(who="module builder / plate supplier", hazard="none: aluminium dummy cells with heaters, no lithium",
                                        method="20 aluminium dummy cells (18 x 65 mm) with cartridge heaters in the production plates and pads; coolant at a fixed inlet temperature; 20 W, 40 W and 70 W total; steady state (change < 0.1 K in 5 min); thermocouples on every dummy cell and at coolant inlet and outlet",
                                        result="G = heater power / (mean dummy-cell temperature - mean coolant temperature)", pass_criterion=">= 10.7 W/K at every power",
                                        if_it_fails="re-run the decision at the measured G (the Studio and this script take it directly); below 8.0 W/K R-B is MARGINAL and needs a derate"),
        AT2_vehicle_loop=dict(who="vehicle / loop supplier", hazard="none: resistive heater in place of the module",
                              method=f"heater block of {HEAT['new_40C']:.0f} W and {HEAT['eol_40C']:.0f} W in place of the module, the real pump, radiator, fans and {FLOW_L_MIN} L/min; steady state; measure coolant at the module inlet and the air at the radiator inlet",
                              result="coolant rise = module-inlet coolant temperature - ambient air temperature",
                              pass_criterion=f"<= {new['coolant_rise_for_3K_C']} C at {HEAT['new_40C']:.0f} W (new cells); <= {eol['coolant_rise_for_3K_C']} C at {HEAT['eol_40C']:.0f} W (end of life), or the BMS derate is enabled",
                              if_it_fails="enter the measured rise in the Studio; the derate that keeps 3 K is reported automatically"))
    json.dump(out, open("results_design_basis.json", "w"), indent=1)
    for lab in out["cases"]:
        c = out["cases"][lab]; print(f"{lab:36s} G {c['G_W_per_K']:5.1f}  new {c['R_B_new']['Thot']} ({c['R_B_new']['status']}, rise<= {c['R_B_new']['coolant_rise_for_3K_C']})"
              f"  EOL {c['R_B_end_of_life']['Thot']} ({c['R_B_end_of_life']['status']}, band {c['R_B_end_of_life'].get('task480_3K_current_band')}, rise<= {c['R_B_end_of_life']['coolant_rise_for_3K_C']})  R-C {c['R_C_new']['Thot']}"
              f"  search {out['search'][lab]['meet_every_target']}/640  checker {out['checker'][lab]['counts']}")
    print(json.dumps(out["interface_requirement"], indent=1))

if __name__ == "__main__":
    main()
