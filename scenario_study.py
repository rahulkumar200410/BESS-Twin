"""Scenario study: the nominal finder result, new vs end-of-life R-B at 25 and 40 C, both what-if actions for each
battery age, cooling-assumption uncertainty side by side, and the module vs system cost boundary.

Every number is a SIMULATION output of the BESS-Twin engine (or, for the uncertainty block, read from the committed
uncertainty studies that reproduce.py regenerates). Nothing here is a hardware measurement.

    python3 scenario_study.py            -> results_scenarios.json
"""
import json, sys
import bess_platform as bp

RECOMMENDED = json.load(open("configs/recommended.json"))["designs"]
RB = RECOMMENDED["R-B 4S5P low-loss"]
RC = RECOMMENDED["R-C 4S5P Ni low-loss"]
REQ = dict(bp.DEFAULT_REQ)
NOMINAL = dict(ambient_C=40.0, budget_inr=19000.0, headroom_C=bp.MARGIN_K, mission=dict(bp.DEFAULT_MISSION))


def run_row(cfg, amb, age, k=1.0):
    r = bp.condition_run(cfg, None, amb, age, k)
    T = bp.build(cfg)["T_MAX"]
    oc = bp.mission_outcome(r, REQ, T, bp.MARGIN_K)
    return dict(battery=age, ambient_C=amb, current_scale=k, runtime_s=round(r["t"], 2), energy_Wh=round(r["Wh"], 2),
                hottest_cell_peak_C=round(r["Thot_max"], 2), headroom_to_ceiling_C=round(T - r["Thot_max"], 2) + 0.0,
                stop_reason=r["reason"], reached_ceiling_at_s=r["t60"], outcome=oc["code"], outcome_text=oc["text"])


def finder_summary(f):
    pick = f["winner"] or f["nearest"]
    keep = ("label", "inr", "inr_system", "mass_g", "mass_system_g", "peak", "head", "t", "Wh", "reason", "outcome", "outcome_text",
            "warns", "marginal", "fails")
    return dict(battery=f["age"], ambient_C=f["amb"], required_headroom_C=f["head"], searched=f["n"], within_budget=f["nBudget"],
                no_hard_failure_excluding_budget=f["nHardOk"], within_budget_and_no_hard_failure=f["nBoth"],
                complete_the_mission=f["nComplete"], meet_every_selected_target=f["nQual"],
                qualifying_design=({k: f["winner"][k] for k in keep} if f["winner"] else None),
                closest_design=({k: f["nearest"][k] for k in keep} if (not f["winner"] and f["nearest"]) else None),
                most_common_hard_failures=sorted(f["failCount"].items(), key=lambda kv: -kv[1])[:5],
                pick_label=pick["label"] if pick else None)


def what_ifs(cfg, amb, age):
    T = bp.build(cfg)["T_MAX"]
    cur = bp.what_if_current(cfg, None, REQ, amb, age)
    out = dict(battery=age, ambient_C=amb)
    if cur["k"] is None:
        out["reduce_current"] = dict(reachable=False)
    else:
        k = cur["k"]
        out["reduce_current"] = dict(reachable=True, current_scale=k, burst_A=[140.0, round(140.0 * k, 1)], base_A=[60.0, round(60.0 * k, 1)],
                                     original=run_row(cfg, amb, age), revised=run_row(cfg, amb, age, k),
                                     note="Revised mission: the burst and base current are lower than the original requirement. "
                                          "Whether the drone can accept that is the application owner's decision.")
    cool = bp.what_if_coolant(cfg, None, REQ, amb, age)
    lo, hi = bp.COOLANT_SUPPORTED_K
    c = dict(assumed_coolant_above_ambient_K=cool.get("cur"), supported_range_K=[lo, hi], cost_of_cooling_change="unknown",
             budget_feasibility="unverified")
    if cool.get("supported"):
        s = cool["s"]
        rev = bp.with_coolant_offset(s, lambda: run_row(cfg, amb, age))
        c.update(supported_solution=True, required_coolant_above_ambient_K=round(s, 3), revised=rev)
    else:
        c.update(supported_solution=False, required_coolant_above_ambient_K=None,
                 unsupported_extrapolation_K=(round(cool["extrapolated_s"], 3) if cool.get("extrapolated_s") is not None else None),
                 note=f"Even coolant {lo:.0f} K above ambient (the coolest the model supports) does not meet the target at full current. "
                      "The extrapolated value would need coolant below ambient, i.e. a chiller; that is outside the model's supported range.")
    out["keep_full_current_improve_cooling"] = c
    return out


def main():
    res = dict(tool="BESS-Twin scenario study", engine=bp.__doc__.splitlines()[0] if bp.__doc__ else "bess_platform",
               note="Simulation outputs; nothing here is a hardware measurement.",
               temperatures=dict(
                   hottest_cell_screening_ceiling_C=bp.T_CELL_CEILING_C,
                   ceiling_basis="DES: project choice for the estimated hottest-cell temperature; T_MAX = min(60 C, the cell's datasheet upper discharge figure)",
                   preferred_screening_margin_C=bp.MARGIN_K,
                   derate_indicator_C=bp.T_CELL_CEILING_C - bp.T_DERATE_BELOW,
                   derate_indicator_basis="estimated hottest-cell temperature 5 C below the project ceiling (DES)",
                   p28a_datasheet_upper_discharge_C=bp.CELLS["Molicel P28A"]["Tdis"][1],
                   datasheet_basis=bp.TDIS_BASIS),
               nominal_target=NOMINAL)
    print("finder, nominal target, new and end-of-life cells ...", file=sys.stderr)
    res["finder"] = {f"{age}_{int(amb)}C": finder_summary(bp.target_finder(4, [3, 4, 5, 6], None, REQ, amb, bp.MARGIN_K, age))
                     for amb, age in ((40.0, "new"), (40.0, "eol"), (25.0, "eol"))}
    print("four cases ...", file=sys.stderr)
    res["rb_four_cases"] = [run_row(RB, amb, age) for age in ("new", "eol") for amb in (25.0, 40.0)]
    res["rb_four_cases_note"] = ("R11 (formal) checks end of life at 25 C and stays as defined; the end-of-life 40 C case is an "
                                 "additional combined stress test.")
    d = bp.build(RB)
    k_new = bp.max_derate(d, 40.0, bp.MARGIN_K)
    res["new_cell_derate_applied_to_aged_40C"] = dict(current_scale_from_new_cells=k_new, run=run_row(RB, 40.0, "eol", k_new))
    print("what-if actions ...", file=sys.stderr)
    res["what_if"] = {age: what_ifs(RB, 40.0, age) for age in ("new", "eol")}
    uq = json.load(open("results_uq_RB.json"))["uncertainty"]["R-B 4S5P low-loss"]
    lit = json.load(open("results_uq_RB_lit_conservative.json"))["uncertainty_lit_conservative"]["R-B 4S5P low-loss"]
    res["uncertainty_cooling_assumption"] = dict(
        design="R-B", battery="new", ambient_C=40.0, mission="original (140 A / 60 A)", samples=uq["n"],
        meaning="Fractions of simulated scenarios under stated assumption ranges, not measured probabilities.",
        nominal=dict(coolant_offset_range_K=list(bp.uq_ranges()["sink_offset_liquid"]), below_ceiling=uq["p_R4"], keep_full_3C_headroom=uq["p_R4_margin"],
                     source="results_uq_RB.json"),
        wider_literature=dict(coolant_offset_range_K=list(bp.uq_ranges(lit_conservative=True)["sink_offset_liquid"]), below_ceiling=lit["p_R4"],
                              keep_full_3C_headroom=lit["p_R4_margin"], top_driver=lit["drivers_T40"][0], source="results_uq_RB_lit_conservative.json"),
        other_ranges=dict((k, [float(f"{x:.6g}") for x in v]) for k, v in bp.uq_ranges().items() if k != "sink_offset_liquid"),
        aged_or_revised_mission="not computed: the uncertainty study covers new cells on the original mission only")
    cost = {}
    for nm, cfg in (("R-B", RB), ("R-C", RC)):
        b = bp.bom(bp.build(cfg)); r = run_row(cfg, 40.0, "new")
        raw = bp.build(cfg)["T_MAX"] - bp.condition_run(cfg, None, 40.0, "new")["Thot_max"]
        cost[nm] = dict(headroom_40C_raw=raw, module_inr=b["inr_module"], module_kg=b["mass_module"] / 1000, module_plus_vehicle_loop_inr=b["inr_system"],
                        module_plus_vehicle_loop_kg=b["mass_system"] / 1000, headroom_40C=r["headroom_to_ceiling_C"])
    cost["R-B_minus_R-C"] = dict(extra_inr=cost["R-B"]["module_inr"] - cost["R-C"]["module_inr"],
                                 extra_headroom_C=round(cost["R-B"]["headroom_40C_raw"] - cost["R-C"]["headroom_40C_raw"], 3))
    cost["note"] = ("The Rs 19,000 target (R7) applies to the module. Whether the vehicle already provides a coolant loop is a question "
                    "for the vehicle integration / thermal lead in a design review; if it must be bought, the system figure applies.")
    res["cost_boundary"] = cost
    json.dump(res, open("results_scenarios.json", "w"), indent=1, default=float)
    f = res["finder"]["new_40C"]; c4 = res["rb_four_cases"]
    print(f"nominal: {f['searched']} searched, {f['within_budget_and_no_hard_failure']} within budget without hard failure, "
          f"{f['meet_every_selected_target']} meet every selected target; closest {f['pick_label']}")
    for x in c4:
        print(f"R-B {x['battery']:3s} {x['ambient_C']:.0f} C: {x['runtime_s']} s, {x['energy_Wh']} Wh, {x['hottest_cell_peak_C']} C, {x['outcome_text']}")
    w = res["what_if"]["eol"]
    print(f"aged 40 C: current scale {w['reduce_current'].get('current_scale')}, coolant supported: {w['keep_full_current_improve_cooling']['supported_solution']}")


if __name__ == "__main__":
    main()
