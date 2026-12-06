#!/usr/bin/env python3
"""Decision study (Round-2 final release): the two mission horizons, the aged R-B current range, the coolant assumption that
would change the verdict, R-C vs R-B under the same scenario, the smallest-change search and the scenario IDs.

Every number is a SIMULATION output of the BESS-Twin engine v3.1 (nominal coolant offset 5 K above ambient, ASM). Nothing
here is a hardware measurement or an aircraft-performance result. web/test_parity_decision.js re-computes all of it in the
browser engine and compares.

    python3 decision_study.py            -> results_decision.json   (about 2 minutes)
"""
import json
import bess_platform as bp

D = json.load(open("configs/recommended.json"))["designs"]
RB, RC = D["R-B 4S5P low-loss"], D["R-C 4S5P Ni low-loss"]
REQ = dict(bp.DEFAULT_REQ)
r6 = lambda x: None if x is None else round(x, 6)

def pt(p):
    return dict(k=p["k"], burst_A=p["burst_A"], base_A=p["base_A"], t=r6(p["t"]), Wh=r6(p["Wh"]), peak=r6(p["peak"]), headroom=r6(p["headroom"]),
                reason=p["reason"], ok=p["ok"], limiting=p["limiting"])

def rng(cr, show=(0.75, 0.80, 0.85, 1.00)):
    byk = {round(p["k"], 6): p for p in cr["points"]}
    return dict(horizon=cr["horizon"], age=cr["age"], amb=cr["amb"], deadline_s=cr["deadline_s"], scan=cr["scan"],
                intervals=[dict(lo=i["lo"], lo_binding=i["lo_binding"], hi=i["hi"], hi_binding=i["hi_binding"]) for i in cr["intervals"]],
                original=pt(cr["original"]), compare={f"{int(round(k * 100))}%": pt(byk[round(k, 6)]) for k in show if round(k, 6) in byk})

def hv(cfg, age, k, horizon):
    v = bp.horizon_verdict(cfg, None, REQ, 40.0, age, bp.MARGIN_K, k, horizon)
    return dict(t=r6(v["t"]), Wh=r6(v["Wh"]), peak=r6(v["peak"]), t_peak=v["t_peak"], headroom=r6(v["headroom"]), Vmin=r6(v["Vmin"]),
                reason=v["reason"], code=v["code"], limiting=v["limiting"], text=v["text"])

def finder(age, horizon):
    f = bp.target_finder(4, [3, 4, 5, 6], None, REQ, 40.0, bp.MARGIN_K, age, horizon)
    p = f["winner"] or f["nearest"]
    return dict(searched=f["n"], within_budget=f["nBudget"], no_hard_failure_excluding_budget=f["nHardOk"],
                within_budget_and_no_hard_failure=f["nBoth"], complete_the_mission=f["nComplete"], meet_every_selected_target=f["nQual"],
                pick=p["label"], pick_headroom=r6(p["head"]), pick_shortfall_C=r6(bp.MARGIN_K - p["head"]), pick_outcome=p["outcome"])

def cross(cfg, age, horizon):
    a = bp.assumption_crossing(cfg, None, REQ, 40.0, age, bp.MARGIN_K, horizon)
    return dict(status=a["status"], assumed_K=a["assumed_K"], supported_K=a["supported_K"], crossings=[r6(c["offset_K"]) for c in a["crossings"]],
                at_assumed=dict(meets=a["at_assumed"]["meets"], peak=r6(a["at_assumed"]["peak"]), code=a["at_assumed"]["code"]),
                dpeak_doffset=r6(a["dpeak_doffset"]))

def sc_summary(s):
    pub = lambda x: None if x is None else dict(label=x["label"], changed=x["changed"], extra_inr=x["extra_inr"], headroom=r6(x["headroom"]),
                                               outcome=x["outcome"], limiting=x["limiting"], shortfall=x["shortfall"] and {k: (r6(v) if isinstance(v, float) else v) for k, v in x["shortfall"].items()})
    rm = s["revised_mission"]
    return dict(anchor=s["anchor"]["label"], anchor_meets=s["anchor_meets"], locks=s["locks"], scope=s["scope"], max_extra_inr=s["max_extra_inr"],
                singles_checked=s["singles_checked"], searched=s["searched"], singles=[pub(x) for x in s["singles"]], least_cost=pub(s["least_cost"]),
                nearest=[pub(x) for x in s["nearest"]], revised_mission=None if rm is None else dict(k=rm["k"], interval=rm["interval"], headroom=r6(rm["headroom"])))

def main():
    out = dict(tool="BESS-Twin engine v" + bp.ENGINE_VERSION, note="Simulation only. Nominal coolant offset 5 K above ambient (ASM). "
               "k = fraction of the original 140 A / 60 A mission current; any k other than 1 is a revised mission whose aircraft feasibility is unknown.",
               contract=dict(threshold="inclusive (t >= R5_s, Wh >= R5_Wh, headroom >= head), 1e-9 guard", ceiling="reaching T_MAX at any step fails and wins a same-step tie",
                             early_stop="actual time and delivered Wh, never extrapolated", horizons=bp.HORIZONS))
    out["horizons_RB_40C"] = {f"{age}_{h}": hv(RB, age, 1.0, h) for age in ("new", "eol") for h in ("task", "endurance")}
    out["finder_counts_by_horizon"] = {f"{age}_{h}": finder(age, h) for age in ("new", "eol") for h in ("task", "endurance")}
    out["current_range_RB_40C"] = {f"{age}_{h}": rng(bp.current_range(RB, None, REQ, 40.0, age, bp.MARGIN_K, h)) for age in ("eol", "new") for h in ("task", "endurance")}
    out["assumption_crossing_RB_40C"] = {f"{age}_{h}": cross(RB, age, h) for age in ("new", "eol") for h in ("endurance", "task")}
    dd = bp.design_delta(RC, RB, None, REQ, 40.0, "new", bp.MARGIN_K)
    out["break_my_design_RC_to_RB"] = dict(changed=dd["changed"], d_inr=dd["d_inr"], d_inr_system=dd["d_inr_system"], d_mass_g=dd["d_mass_g"],
                                           d_peak=r6(dd["d_peak"]), d_headroom=r6(dd["d_headroom"]), status_changes=dd["status_changes"], verdict_changed=dd["verdict_changed"],
                                           RC=dict(peak=r6(dd["a"]["peak"]), headroom=r6(dd["a"]["headroom"]), outcome=dd["a"]["outcome"]),
                                           RB=dict(peak=r6(dd["b"]["peak"]), headroom=r6(dd["b"]["headroom"]), outcome=dd["b"]["outcome"]))
    out["smallest_change"] = dict(
        nominal_no_solution=sc_summary(bp.smallest_change(RB, None, REQ, 40.0, "new", bp.MARGIN_K)),
        feasible_RC_head_1_5=sc_summary(bp.smallest_change(RC, None, REQ, 40.0, "new", 1.5)),
        locked_busbar_RC_head_1_5=sc_summary(bp.smallest_change(RC, None, REQ, 40.0, "new", 1.5, locks=["busbar"])),
        cap_500_RC_head_1_5=sc_summary(bp.smallest_change(RC, None, REQ, 40.0, "new", 1.5, max_extra=500)))
    out["cost_scope_RB"] = bp.cost_scope(RB)
    nom = dict(product="drone", cfg=dict(RB), mission=dict(bp.DEFAULT_MISSION), req=REQ, amb=40, age="new", horizon="endurance", k=1, head=3, scope="module")
    aged = dict(nom, age="eol", horizon="task", k=0.8)
    out["scenario_ids"] = dict(nominal=bp.scenario_id(nom), aged_task_80pct=bp.scenario_id(aged), nominal_canonical=bp.scenario_canonical(nom))
    # two named verdicts + one qualification rule: nominal R-B, R-C, aged task 80 %, and the 4S4P regression case
    reg_cfg = dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
    reg = dict(nom, cfg=reg_cfg, req=dict(REQ, R5_s=400, R5_Wh=80), amb=25, horizon="task")
    def dv(sc):
        x = bp.decision_verdict(sc); m, f, q = x["mission"], x["fixed"], x["qualification"]
        return dict(mission_meets=m["meets"], mission_code=m["code"], Wh=m["Wh"], peak=m["peak"], t=m["t"], fixed_fails=f["fails"], fixed_warns=f["warns"],
                    fixed_marginal=f["marginal"], derate40_3K=f["derate40_3K"], qualifies=q["qualifies"], every_target=q["every_target"], blocked_by=q["blocked_by"])
    out["decision_verdicts"] = dict(nominal_RB=dv(nom), nominal_RC=dv(dict(nom, cfg=dict(RB, busbar="Ni"))), aged_task_80pct_RB=dv(aged), regression_4S4P_25C_400s=dv(reg))
    rv = dict(locks=["busbar"], max_extra_inr=500, search_scope="module", installed_budget_inr=None, app_min_burst_A=None)
    out["review_ids"] = dict(nominal_none=bp.review_id(nom, {}), nominal_busbar_500=bp.review_id(nom, rv),
                             nominal_installed_21000=bp.review_id(nom, dict(installed_budget_inr=21000)), canonical_busbar_500=bp.review_canonical(rv))
    json.dump(out, open("results_decision.json", "w"), indent=1)
    print("wrote results_decision.json")

if __name__ == "__main__":
    main()
