#!/usr/bin/env python3
"""System-scope check (13 Dec 2026): does any of the 640 drone designs meet the Rs 19,000 budget (R7) and 1.5 kg (R6)
if the module must carry its own cooling loop (pump, radiator, reservoir) instead of sharing the host vehicle's?

    python3 system_scope_study.py      writes results_system_scope.json
Answer at both plate values: none. The cheapest and lightest self-contained design is listed, which is the
requirement a self-contained module would need. This is why the loop is an interface requirement (IR-2) on the host.
"""
import itertools, json
import bess_platform as b

def main():
    out = dict(engine=b.ENGINE_VERSION, question="no hard fail (R6, R7 set aside), then R7 and R6 checked on module and on installed scope", bases={})
    keep = b.P["cool_scale"]
    try:
        for bn, cs in (("design_basis_10.7", 10.7 / b.FEM_G_TWIN), ("twin_12.5", 1.0)):
            b.P["cool_scale"] = cs; S = b.SEARCH_SPACE; n = mod = sysk = 0; best = None
            for cell, NP, bus, cool, bal, bms in itertools.product(b.SEARCH_CELLS, S["NP"], S["busbar"], S["cooling"], S["bal"], S["bms"]):
                cfg = dict(cell=cell, NS=4, NP=NP, busbar=bus, cooling=cool, bal=bal, bms=bms); n += 1
                q = b.quick_eval(cfg)
                if [f for f in b.fixed_from_verdicts(q["verdicts"])["fails"] if f not in ("R6", "R7")]: continue
                bo = q["bom"]
                if bo["inr_module"] <= 19000 and bo["mass_module"] <= 1500: mod += 1
                if bo["inr_system"] <= 19000 and bo["mass_system"] <= 1500: sysk += 1
                if best is None or (bo["inr_system"], bo["mass_system"]) < (best["inr_installed"], best["g_installed"]):
                    best = dict(design=b.label(cfg), inr_installed=bo["inr_system"], g_installed=bo["mass_system"], inr_module=bo["inr_module"], g_module=bo["mass_module"])
            out["bases"][bn] = dict(searched=n, meet_R6_R7_module_scope=mod, meet_R6_R7_with_own_loop=sysk, cheapest_self_contained=best)
    finally:
        b.P["cool_scale"] = keep
    json.dump(out, open("results_system_scope.json", "w"), indent=1)
    for bn, v in out["bases"].items():
        c = v["cheapest_self_contained"]
        print(f"{bn}: {v['searched']} searched; within Rs19,000 + 1.5 kg: module scope {v['meet_R6_R7_module_scope']}, with own loop {v['meet_R6_R7_with_own_loop']}; "
              f"cheapest self-contained Rs{c['inr_installed']:,} {c['g_installed'] / 1000:.2f} kg ({c['design']})")

if __name__ == "__main__":
    main()
