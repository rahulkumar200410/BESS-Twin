"""LFP study: a new cell chemistry added to the platform as data, with no change to the models or the checker.

The A123 ANR26650M1-B (LiFePO4, 26650) is added to the cell library from its data sheet (see CELLS for the
source and for which values are assumptions). Its own OCV curve and its 55 C discharge limit are read from the
cell entry. This script puts it into the 48 V home-backup product of reuse_study.py (same mission, same limits)
and compares it with the NMC backup pick.

Search: 15S (48 V class for LFP: 15 x 3.3 V = 49.5 V) x NP 14-24 x Cu-Ni/Ni busbar x air/liquid cooling x
passive balancing x standard/low-loss BMS = 88 designs. The backup mission's own limits are used (ASM, as in
reuse_study.py). The published 640-design drone search is unchanged: it uses SEARCH_CELLS (the 4 NMC cells).
Run:  python3 lfp_study.py   ->  results_lfp.json"""
import json, time, itertools
import bess_platform as bp
import reuse_study as rs

LFP = "A123 ANR26650M1B"
P = rs.PRODUCTS["backup"]
SPACE = dict(NP=list(range(14, 25, 1)), busbar=["CuNi", "Ni"], cooling=["air", "liquid"], bal=["passive"], bms=["standard", "lowloss"])

def row(cfg):
    r = bp.evaluate("lfp", cfg, P["mission"], P["REQ"], fast=True)
    lv = [(v[0], v[2]) for v in r["verdicts"] if v[0] != "C10"]
    return dict(cfg=cfg, label=r["label"], fails=[k for k, s in lv if s == "FAIL"], warns=[k for k, s in lv if s in ("WARN", "MARGINAL")],
                Wh25=round(r["mission25"]["Wh"], 1), t25=round(r["mission25"]["t"], 1), T40=round(r["mission40"]["Thot_max"], 2),
                T_MAX=r["T_MAX"], Wh_eol=round(r["mission25_eol"]["Wh"], 1), t_eol=round(r["mission25_eol"]["t"], 1),
                mass_g=r["bom"]["mass_module"], inr=r["bom"]["inr_module"], L=round(r["geom"]["volume_L"], 2),
                kWh_nom=round(r["geom"]["E_nom_Wh"] / 1000, 2), chip=r["bom"]["chip"],
                cycles_to_80=round(bp.cycles_to_retention(cfg["cell"], 0.80)))

if __name__ == "__main__":
    t0 = time.time()
    rows = [row(dict(cell=LFP, NS=15, NP=NP, busbar=bb, cooling=co, bal=ba, bms=bm))
            for NP, bb, co, ba, bm in itertools.product(SPACE["NP"], SPACE["busbar"], SPACE["cooling"], SPACE["bal"], SPACE["bms"])]
    passing = [x for x in rows if not x["fails"]]; clean = [x for x in passing if not x["warns"]]
    pick = min(clean or passing, key=lambda x: x["inr"]) if (clean or passing) else None
    fc = {}
    for x in rows:
        for f in x["fails"]: fc[f] = fc.get(f, 0) + 1
    # the NMC backup pick of reuse_study.py: the first of 13S18P / 13S20P (Cu-Ni, air) with no FAIL. On data-sheet values that is
    # 13S18P; bench-calibrated (Q 2.760 Ah) 13S18P misses R11 at end of life (7,154 s < 7,200 s), so the pick is 13S20P.
    for NP in (18, 20):
        nmc = row(dict(cell="Molicel P28A", NS=13, NP=NP, busbar="CuNi", cooling="air", bal="passive", bms="standard"))
        if not nmc["fails"]: break
    out = dict(cell=LFP, src=bp.CELLS[LFP]["src"], asm=bp.CELLS[LFP]["asm"], product=P["name"], mission=P["mission"], REQ=P["REQ"],
               n=len(rows), n_pass=len(passing), n_clean=len(clean), pick=pick, nmc_pick=nmc,
               lightest_passing=min(passing, key=lambda x: x["mass_g"]) if passing else None,
               top_fails=sorted(fc.items(), key=lambda kv: -kv[1])[:6], seconds=round(time.time() - t0, 1))
    # the closest LFP designs (air, Cu-Ni, standard BMS) and the cost per rated cycle (prices are ASM)
    out["closest_air"] = [row(dict(cell=LFP, NS=15, NP=NP, busbar="CuNi", cooling="air", bal="passive", bms="standard")) for NP in (16, 18, 20, 22)]
    for x in out["closest_air"] + [nmc]:
        x["inr_per_cycle"] = round(x["inr"] / x["cycles_to_80"], 1)
    json.dump(out, open("results_lfp.json", "w"), indent=1)
    for x in out["closest_air"]:
        print(f"  LFP 15S{x['cfg']['NP']}P air: EOL {x['Wh_eol']} Wh {x['t_eol']} s | {x['mass_g']} g | {x['L']} L | Rs {x['inr']} | Rs {x['inr_per_cycle']}/cycle | fails {x['fails']}")
    print(f"  NMC pick: Rs {nmc['inr_per_cycle']}/cycle")
    print(f"LFP backup: {out['n']} designs, {out['n_pass']} pass, {out['n_clean']} clean, {out['seconds']} s; top fails {out['top_fails']}")
    for k in ("pick", "nmc_pick"):
        x = out[k]
        if x: print(f"  {k:8s} {x['label']} | {x['Wh25']} Wh {x['t25']} s | 40 C peak {x['T40']} C (limit {x['T_MAX']}) | {x['mass_g']} g | Rs {x['inr']} | {x['L']} L | {x['cycles_to_80']} cycles to 80 % | warns {x['warns']} fails {x['fails']}")
