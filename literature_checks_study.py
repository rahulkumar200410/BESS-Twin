#!/usr/bin/env python3
"""Literature checks (13 Dec 2026), three independent comparisons of the model with published data.

    python3 literature_checks_study.py      writes results_literature_checks.json

1  Charge model vs the Molicel P28A data sheet (v1.3, CC-CV to 4.2 V, 50 mA end, 23 C): 2.8 A takes 79 min,
   5.6 A takes 53 min. The slow branch R_d is fitted at 2.8 A only; 5.6 A is a prediction. tau_d sensitivity 150-600 s.
2  Cold-plate conductance vs a measured cylindrical-cell cooling coefficient (CCC): base cooling of a Samsung 30Q
   18650 reaches at most 0.115 W/K per cell (J. Energy Storage 2022, "Thermal evaluation of lithium-ion batteries:
   defining the cylindrical cell cooling coefficient"). Our 3D FEM gives 0.226 W/K per cell for the bottom plate alone
   (crosscheck/results_crosscheck.json, bottom_air_kr0.3): it treats the axial path as ideal and leaves out the gap
   between the jelly roll and the can ends. Scaling the FEM's axial paths by the measured/FEM ratio gives an indicative
   plate conductance; the R-B mission is then re-run against it and the minimum conductance for each verdict is found.
3  Activation energy for cycling ageing above 25 C: 0.38 eV (Waldmann et al. 2014, NMC/LMO 18650, 1C), the nominal
   value used by duty_cycle_life inside the 0.33-0.83 eV band.
"""
import json, os
import bess_platform as b
HERE = os.path.dirname(os.path.abspath(__file__))
RB = {"cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "CuNi", "cooling": "liquid", "bal": "passive", "bms": "lowloss"}
r4 = lambda x: round(x, 4)

def charge_minutes(I, tau=None, Rd=None):
    old = dict(b.CHG_DIFF); off = b.P["sink_offset_liquid"]
    try:
        if tau is not None: b.CHG_DIFF["tau_d"] = tau
        if Rd is not None: b.CHG_DIFF["R_d"] = Rd
        b.P["sink_offset_liquid"] = 0.0
        d = b.build(RB)
        return b.charge_cccv(d, I / d["cell"]["Q"], 23.0, soc0=0.0, i_end=0.05)["hours"] * 60
    finally:
        b.CHG_DIFF.update(old); b.P["sink_offset_liquid"] = off

def fit_Rd(tau, target=79.0):
    lo, hi = 0.0, 0.05
    for _ in range(26):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if charge_minutes(2.8, tau, m) < target else (lo, m)
    return hi

def mission(G, off=5.0, eol=False, T=40.0):
    keep = dict(b.P)
    try:
        b.P["cool_scale"] = G / b.FEM_G_TWIN; b.P["sink_offset_liquid"] = off
        d = b.build(RB); r = b.sim(d, b.mission_profile(d["mission"]), T, eol=eol)
        return dict(peak=r4(r["Thot_max"]), t=r4(r["t"]), reason=r["reason"], margin=r4(d["T_MAX"] - r["Thot_max"]))
    finally:
        b.P.update(keep)

def fallback(G, off):
    """Mission current scale that keeps 3 C margin (and the ceiling) at plate conductance G."""
    keep = dict(b.P)
    try:
        b.P["cool_scale"] = G / b.FEM_G_TWIN; b.P["sink_offset_liquid"] = off
        d = b.build(RB); k3 = b.max_derate(d, 40.0, 3.0); k0 = b.max_derate(d, 40.0, 0.0)
        r = b.sim(d, b.mission_profile(d["mission"], k3), 40.0)
        return dict(k_3K=r4(k3), burst_A_3K=r4(140 * k3), k_under_60=r4(k0), t_s=r4(r["t"]), Wh=r4(r["Wh"]), peak=r4(r["Thot_max"]))
    finally:
        b.P.update(keep)

def g_min(limit, off):
    lo, hi = 3.0, 25.0
    for _ in range(26):
        m = (lo + hi) / 2
        r = mission(m, off)
        ok = r["peak"] <= limit and r["reason"] != "hot-cell limit"
        lo, hi = (lo, m) if ok else (m, hi)
    return r4(hi)

def main():
    out = dict(engine=b.ENGINE_VERSION)
    ds = {"2.8": 79.0, "5.6": 53.0}
    m28, m56 = charge_minutes(2.8), charge_minutes(5.6)
    sens = {}
    for tau in (150.0, 300.0, 600.0):
        Rd = fit_Rd(tau); sens[f"{tau:g}"] = dict(R_d=r4(Rd), pred_5p6_min=r4(charge_minutes(5.6, tau, Rd)))
    out["charge_vs_datasheet"] = dict(source="Molicel INR-18650-P28A data sheet v1.3: CC-CV 4.2 V, 50 mA, 23 C", ds_min=ds,
        model_min={"2.8": r4(m28), "5.6": r4(m56)}, error_pct={"2.8": r4(100 * (m28 - 79) / 79), "5.6": r4(100 * (m56 - 53) / 53)},
        fitted="R_d at 2.8 A only; 5.6 A is a prediction", chg_diff=dict(b.CHG_DIFF), tau_sensitivity=sens,
        without_slow_branch_min={"2.8": r4(charge_minutes(2.8, Rd=1e-9)), "5.6": r4(charge_minutes(5.6, Rd=1e-9))})
    fem = json.load(open(os.path.join(HERE, "crosscheck", "results_crosscheck.json")))["fem"]
    g_bot = fem["bottom_air_kr0.3"]["uniform"]["G_eff"]; g_tb = fem["topbottom_air_kr0.3"]["uniform"]["G_eff"]; g_both = fem["both_gapfiller_kr0.3"]["uniform"]["G_eff"]
    ccc = 0.115; ratio = ccc / (g_bot / 20.0)
    g_tb_adj = g_tb * ratio; g_both_adj = g_both - g_tb + g_tb_adj   # fins/gap-filler path is radial, left as the FEM gives it
    sweep = {f"{G:g}": {f"+{o:g}": mission(G, o) for o in (5.0, 3.0, 2.0)} for G in (4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.7, 12.4)}
    out["plate_conductance"] = dict(
        measured_ccc_base_W_per_K_cell=ccc, ccc_source="J. Energy Storage 2022 (ScienceDirect S2352152X22012166): Samsung 30Q 18650 base cooling, max 0.115 W/K",
        fem_bottom_W_per_K_cell=r4(g_bot / 20), measured_over_fem=r4(ratio),
        fem_W_per_K={"bottom": r4(g_bot), "top+bottom (design basis)": r4(g_tb), "top+bottom+fins, gap filler": r4(g_both)},
        indicative_W_per_K={"top+bottom": r4(g_tb_adj), "top+bottom+fins, gap filler": r4(g_both_adj)},
        mission_at_indicative={"top+bottom, +5": mission(g_tb_adj, 5.0), "fins+gap filler, +5": mission(g_both_adj, 5.0),
                               "fins+gap filler, +3": mission(g_both_adj, 3.0), "fins+gap filler, +2": mission(g_both_adj, 2.0)},
        g_min_W_per_K={f"{lab}, coolant +{o:g}": g_min(lim, o) for lab, lim in (("under 60 C", 60.0 - 1e-6), ("3 C margin (57 C)", 57.0)) for o in (5.0, 3.0, 2.0)},
        fallback_at_top_bottom_indicative={f"coolant +{o:g}": fallback(g_tb_adj, o) for o in (5.0, 3.0, 2.0)},
        sweep_new_40C=sweep, note="indicative: one measured CCC (different 18650 cell, base cooling only) scales the FEM's axial paths")
    out["ageing_activation_energy"] = dict(nominal_eV=b.EA_NOMINAL_EV, band_eV=list(b.EA_BAND_EV),
        sources=["Waldmann et al. 2014, J. Power Sources 262, 129: 0.38 eV above 25 C, NMC/LMO 18650, 1C cycling (nominal)",
                 "Wang et al. 2011, J. Power Sources 196, 3942: 31.7 kJ/mol (0.33 eV), graphite-LFP",
                 "Cloos et al. 2024, J. Electrochem. Soc. 171, 040538: 0.83 +- 0.17 eV, NMC-LMO 18650"])
    json.dump(out, open("results_literature_checks.json", "w"), indent=1)
    c = out["charge_vs_datasheet"]; p = out["plate_conductance"]
    print(f"charge: 2.8 A {c['model_min']['2.8']:.1f} vs 79 (fit); 5.6 A {c['model_min']['5.6']:.1f} vs 53 ({c['error_pct']['5.6']:+.1f} %, predicted)")
    print(f"plates: measured/FEM {p['measured_over_fem']:.2f}; indicative top+bottom {p['indicative_W_per_K']['top+bottom']:.1f} W/K, with fins {p['indicative_W_per_K']['top+bottom+fins, gap filler']:.1f} W/K")
    for k, v in p["mission_at_indicative"].items(): print(f"   {k}: {v}")
    for k, v in p["g_min_W_per_K"].items(): print(f"   G min {k}: {v}")
    for k, v in p["fallback_at_top_bottom_indicative"].items(): print(f"   fallback {k}: {v}")

if __name__ == "__main__":
    main()
