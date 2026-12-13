#!/usr/bin/env python3
"""Extended search and near-miss map (13 Dec 2026, night).

    python3 search_extended_study.py     writes results_search_extended.json
Part A, a wider design space: three newer Molicel power cells added from their data sheets (P30B, P45B, P50B) and a
seventh cell in parallel, on top of the published 640. The new cells are added for this study only, so every published
count (640, 3 at 10.7 W/K, 7 at 12.5 W/K) stays as it is. Part B, the near-miss map of the published 640: how many
designs fail exactly one rule, which rule, and how far over the limit they are.
Same engine calls as design_search(); the cooling design basis is 10.7 W/K unless stated.
"""
import collections, copy, itertools, json
import bess_platform as b

NEW_CELLS = {   # data-sheet values (DS); price, cycle anchor and charge window details marked ASM where not printed
    "Molicel P30B": dict(fmt="18650", Q=3.0, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.017, Imax=30.0, Ichg_max=9.0, m=0.047, D=18.6, H=65.2,
                         Tchg=[0, 60], Tdis=[-40, 60], usd=5.5, asm=["usd"],
                         src="Molicel INR-18650-P30B product data sheet v1.0: 3.0 Ah typ, DC 17 mOhm (50 % SOC), 30 A continuous "
                             "(80 C cut-off; 36 A max rating not used), 3 A standard / 9 A max charge, charge 0-60 C, 47 g max."),
    "Molicel P45B": dict(fmt="21700", Q=4.5, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.015, Imax=45.0, Ichg_max=9.0, m=0.070, D=21.55, H=70.15,
                         Tchg=[0, 60], Tdis=[-40, 60], usd=6.5, asm=["usd"],
                         src="Molicel INR-21700-P45B data sheet / cell spec Ver. 0.2: 4.5 Ah typ, DC 15 mOhm (50 % SOC), 45 A continuous "
                             "(80 C cut-off), 9 A max charge in the cell spec (13.5 A on the short sheet), charge 0-60 C, 70 g max."),
    "Molicel P50B": dict(fmt="21700", Q=5.0, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.0128, Imax=60.0, Ichg_max=10.0, m=0.071, D=21.55, H=70.15,
                         Tchg=[0, 60], Tdis=[-40, 60], usd=9.0, asm=["usd", "Ichg_max"],
                         src="Molicel INR-21700-P50B product data sheet v1.1: 5.0 Ah typ, DC 12.8 mOhm (50 % SOC), 60 A continuous "
                             "(80 C cut-off), 5 A standard charge (25 A max at 70 C cut-off; 10 A used), 71 g (distributor)."),
}
NEW_LIFE = {"Molicel P30B": dict(n=500, retention=0.75, cond="100 W discharge", src="Molicel P30B product page: about 75 % after 500 cycles at 100 W (ASM)"),
            "Molicel P45B": dict(n=500, retention=0.80, cond="data sheet '500+'", src="distributor sheet: 500+ cycles (ASM: 80 % assumed)"),
            "Molicel P50B": dict(n=500, retention=0.80, cond="ASM", src="not printed; 80 % at 500 assumed (ASM)")}
BASIS = 10.7 / b.FEM_G_TWIN


def classify(x):
    if x["fails"]: return "fail"
    if x["marg"] or x["margin40"] < b.MARGIN_K: return "no_hard_failure"
    if x["warns"]: return "meets_every_target"
    return "meets_every_target_no_warning"


def evaluate(cells, NPs):
    rows = []
    S = b.SEARCH_SPACE
    for cell, NP, bus, cool, bal, bms in itertools.product(cells, NPs, S["busbar"], S["cooling"], S["bal"], S["bms"]):
        cfg = dict(cell=cell, NS=4, NP=NP, busbar=bus, cooling=cool, bal=bal, bms=bms)
        r = b.quick_eval(cfg)
        rows.append(dict(cfg=cfg, fails=[v[0] for v in r["verdicts"] if v[2] == "FAIL" and v[0] != "C10"],
                         warns=[v[0] for v in r["verdicts"] if v[2] == "WARN"], marg=[v[0] for v in r["verdicts"] if v[2] == "MARGINAL"],
                         mass=r["bom"]["mass_module"], inr=r["bom"]["inr_module"], margin40=r["margin40"]))
    return rows


def summary(rows):
    c = collections.Counter(classify(x) for x in rows)
    good = [x for x in rows if classify(x).startswith("meets")]
    return {"n": len(rows), "no_hard_failure": sum(1 for x in rows if not x["fails"]),
            "meets_every_target": c["meets_every_target"] + c["meets_every_target_no_warning"], "no_warning": c["meets_every_target_no_warning"],
            "qualifying": [dict(label=b.label(x["cfg"]), inr=round(x["inr"]), mass_g=round(x["mass"]), margin40=round(x["margin40"], 2), warns=x["warns"]) for x in good],
            "fail_count": dict(collections.Counter(f for x in rows for f in x["fails"]).most_common())}


def main():
    saved = (copy.deepcopy(b.CELLS), dict(b.TDIS_BASIS), copy.deepcopy(b.CYCLE_LIFE_ANCHOR), b.P["cool_scale"])
    out = {"engine": b.ENGINE_VERSION, "basis_W_per_K": 10.7, "new_cells": {k: v["src"] for k, v in NEW_CELLS.items()}}
    try:
        b.P["cool_scale"] = BASIS
        pub = evaluate(b.SEARCH_CELLS, b.SEARCH_SPACE["NP"])                         # the published 640
        b.CELLS.update(copy.deepcopy(NEW_CELLS)); b.TDIS_BASIS.update({k: "not confirmed (operating range)" for k in NEW_CELLS})
        b.CYCLE_LIFE_ANCHOR.update(NEW_LIFE)
        ext_np7 = evaluate(b.SEARCH_CELLS, [7])
        new = evaluate(list(NEW_CELLS), [3, 4, 5, 6, 7])
        out["published_640"] = summary(pub)
        out["seventh_parallel_cell_on_published_cells"] = summary(ext_np7)
        out["new_cells_3_to_7_parallel"] = summary(new)
        allrows = pub + ext_np7 + new
        out["extended_total"] = summary(allrows)
        per_cell = {}
        for cell in list(b.SEARCH_CELLS) + list(NEW_CELLS):
            rs = [x for x in allrows if x["cfg"]["cell"] == cell]
            s = summary(rs); per_cell[cell] = {k: s[k] for k in ("n", "no_hard_failure", "meets_every_target", "no_warning")}
            per_cell[cell]["top_fails"] = list(s["fail_count"].items())[:3]
        out["per_cell"] = per_cell
        # Part B: near misses among the published 640
        one = [x for x in pub if len(x["fails"]) == 1]
        def over(x):
            f = x["fails"][0]
            if f == "R7": return f"₹{x['inr'] - 19000:.0f} over ₹19,000"
            if f == "R6": return f"{x['mass'] - 1500:.0f} g over 1.5 kg"
            return ""
        rules = sorted({f for x in pub for f in x["fails"]})
        loo = {}
        for r_ in rules:
            ok = [x for x in pub if set(x["fails"]) <= {r_}]
            loo[r_] = {"no_hard_failure": len(ok), "meets_every_target": sum(1 for x in ok if not x["marg"] and x["margin40"] >= b.MARGIN_K)}
        out["drop_one_rule_640"] = dict(sorted(loo.items(), key=lambda kv: -kv[1]["no_hard_failure"]))
        out["near_miss_640"] = {"fail_exactly_one_rule": len(one), "by_rule": dict(collections.Counter(x["fails"][0] for x in one).most_common()),
                                "fail_two_rules": sum(1 for x in pub if len(x["fails"]) == 2),
                                "closest": sorted([dict(label=b.label(x["cfg"]), rule=x["fails"][0], by=over(x), inr=round(x["inr"]), mass_g=round(x["mass"]))
                                                   for x in one], key=lambda z: (z["rule"], z["inr"]))[:12]}
    finally:
        b.CELLS.clear(); b.CELLS.update(saved[0]); b.TDIS_BASIS.clear(); b.TDIS_BASIS.update(saved[1])
        b.CYCLE_LIFE_ANCHOR.clear(); b.CYCLE_LIFE_ANCHOR.update(saved[2]); b.P["cool_scale"] = saved[3]
    json.dump(out, open("results_search_extended.json", "w"), indent=1, ensure_ascii=False)
    for k in ("published_640", "seventh_parallel_cell_on_published_cells", "new_cells_3_to_7_parallel", "extended_total"):
        s = out[k]; print(k, s["n"], "no hard failure", s["no_hard_failure"], "meet", s["meets_every_target"], "no warning", s["no_warning"])
    print("drop one rule:", json.dumps(out["drop_one_rule_640"], ensure_ascii=False)); print(json.dumps(out["per_cell"], ensure_ascii=False)); print(json.dumps(out["near_miss_640"], ensure_ascii=False)[:1500])
    for q in out["extended_total"]["qualifying"]: print("  ", q)


if __name__ == "__main__":
    main()
