#!/usr/bin/env python3
"""Charge and life study (13 Dec 2026): thermally coupled CC-CV charge with the BMS charge window, and duty-cycle
cycle life from the Arrhenius law (Ea band 0.33-0.83 eV). Additive: no requirement verdict uses these numbers.

    python3 charge_life_study.py      writes results_charge_life.json
Runs at the 10.7 W/K FEM design basis (cool_scale = 10.7 / 12.5) and at the twin's 12.5 W/K.
"""
import json
import bess_platform as b

RB = {"cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "CuNi", "cooling": "liquid", "bal": "passive", "bms": "lowloss"}
DESIGNS = {"R-B": RB, "R-C": dict(RB, busbar="Ni"), "R-B air-cooled": dict(RB, cooling="air"),
           "2a 4S4P": dict(RB, NP=4, bal="active", bms="standard")}
BASES = {"design_basis_10.7": 10.7 / b.FEM_G_TWIN, "twin_12.5": 1.0}
r3 = lambda x: None if x is None else round(x, 4)

def life_row(cfg, T, crate, eol=False):
    L = b.duty_cycle_life(cfg, None, T, crate, eol)
    return dict(mission_s=r3(L["mission_s"]), mission_reason=L["mission_reason"], charge_min=r3(L["charge_h"] * 60),
                slowed_min=r3(L["charge_slow_min"]), T_mean_hot=r3(L["T_mean_hot"]), T_peak_hot=r3(L["T_peak_hot"]),
                cycles_lo=r3(L["cycles_lo"]), cycles_hi=r3(L["cycles_hi"]), cycles_nom=r3(L["cycles_nom"]),
                inr_per_sortie_nom=r3(b.bom(b.build(cfg))["inr_module"] / L["cycles_nom"]))

def main():
    out = dict(engine=b.ENGINE_VERSION, ea_band_eV=list(b.EA_BAND_EV), t_age_ref_C=b.T_AGE_REF_C, charge_rules=b.CHG_RULES,
               note="simulation; life is a planning band from one data-sheet anchor, not a warranty", bases={})
    old_cs, old_off = b.P["cool_scale"], b.P["sink_offset_liquid"]
    try:
        for bn, cs in BASES.items():
            b.P["cool_scale"] = cs; B = {}
            for n, cfg in DESIGNS.items():
                B[n] = {f"{T:g}C_{cr:g}C": life_row(cfg, T, cr) for T in (25.0, 40.0) for cr in (1.0, 2.0)}
                B[n]["40C_1C_eol"] = life_row(cfg, 40.0, 1.0, True)
            lever = {}
            for off in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0):
                b.P["sink_offset_liquid"] = off
                lever[f"{off:g}"] = {f"{cr:g}C": life_row(RB, 40.0, cr) for cr in (1.0, 2.0)}
            b.P["sink_offset_liquid"] = old_off
            out["bases"][bn] = dict(designs=B, coolant_lever_RB_40C=lever)
    finally:
        b.P["cool_scale"], b.P["sink_offset_liquid"] = old_cs, old_off
    json.dump(out, open("results_charge_life.json", "w"), indent=1)
    db = out["bases"]["design_basis_10.7"]; rb = db["designs"]["R-B"]; lv = db["coolant_lever_RB_40C"]
    print(f"R-B 10.7 W/K: 2C charge 25C {rb['25C_2C']['charge_min']:.0f} min, 40C {rb['40C_2C']['charge_min']:.0f} min "
          f"(coolant +3 C: {lv['3']['2C']['charge_min']:.0f} min); cycles 25C {rb['25C_1C']['cycles_lo']:.0f}-{rb['25C_1C']['cycles_hi']:.0f}, "
          f"40C {rb['40C_1C']['cycles_lo']:.0f}-{rb['40C_1C']['cycles_hi']:.0f}; nominal 25C {rb['25C_1C']['cycles_nom']:.0f}, 40C {rb['40C_1C']['cycles_nom']:.0f}; "
          f"Rs/sortie 25C {rb['25C_1C']['inr_per_sortie_nom']:.0f}, 40C {rb['40C_1C']['inr_per_sortie_nom']:.0f}")

if __name__ == "__main__":
    main()
