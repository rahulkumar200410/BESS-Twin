#!/usr/bin/env python3
"""Why so few of the 640 searched designs meet every target (13 Dec 2026, night).

    python3 search_explained_study.py     writes results_search_explained.json
The 640 are every combination of 4 cells x 3-6 in parallel x 2 busbars x 5 cooling options x 2 balancing x 2 BMS
stages, 4 in series. Many are combinations an engineer would rule out at a glance; the search keeps them on purpose,
so that every rejection carries a named rule. This study orders the same verdicts as an engineering cascade
(can the cell carry the burst -> does it stay under 60 degC -> does it last the mission, new and aged -> does it fit the
mass, volume and budget -> BMS and charge rules -> no warning and the 3 degC margin) and counts what each gate removes,
at the 10.7 W/K design basis and at the optimistic 12.5 W/K. It also counts what one relaxed target would add.
No verdict changes: same engine calls as design_search().
"""
import collections, json
import bess_platform as b

GATES = [("cell carries the 140 A burst (C2: ≤ 35 A per cell)", {"C2"}),
         ("stays under 60 °C on 25/40 °C days (R3, R4, C5)", {"R3 / C1", "R4 / C1", "C5"}),
         ("lasts the mission, new and aged (R5, R11)", {"R5", "R11"}),
         ("fits the drone: 1.5 kg, 1.0 L (R6, R12)", {"R6", "R12"}),
         ("within the ₹19,000 module budget (R7)", {"R7"}),
         ("BMS and charging rules (C-rules)", None)]


def run(cs):
    old = b.P["cool_scale"]; b.P["cool_scale"] = cs
    try: return b.design_search()["rows"]
    finally: b.P["cool_scale"] = old


def cascade(rows):
    alive, steps = list(rows), []
    for lab, rules in GATES:
        keep = [x for x in alive if not (set(x["fails"]) & rules if rules is not None else x["fails"])]
        steps.append({"gate": lab, "removed": len(alive) - len(keep), "left": len(keep)})
        alive = keep
    meet = [x for x in alive if not x["marg"] and x["margin40"] >= b.MARGIN_K]
    steps.append({"gate": "meets every target: no MARGINAL, full 3 °C margin", "removed": len(alive) - len(meet), "left": len(meet)})
    clean = [x for x in meet if not x["warns"]]
    steps.append({"gate": "and no warning (BMS heat C4)", "removed": len(meet) - len(clean), "left": len(clean)})
    return steps, alive, clean, meet


def family(xs):
    return sorted({f"{x['cfg']['NS']}S{x['cfg']['NP']}P {x['cfg']['cell']}, {x['cfg']['cooling']} cooling" for x in xs})


def main():
    out = {"engine": b.ENGINE_VERSION, "search_space": {k: list(v) for k, v in b.SEARCH_SPACE.items()}, "n": 640, "bases": {}}
    for name, cs in (("design_basis_10.7", 10.7 / b.FEM_G_TWIN), ("optimistic_12.5", 1.0)):
        rows = run(cs)
        steps, nofail, clean, meet = cascade(rows)
        glance = [x for x in rows if x["cfg"]["cooling"] in ("air", "pcm") or x["cfg"]["NP"] <= 4]
        out["bases"][name] = {
            "cascade": steps,
            "no_hard_failure": [b.label(x["cfg"]) for x in nofail],
            "meet_every_target": [b.label(x["cfg"]) for x in meet],
            "meet_every_target_no_warning": [b.label(x["cfg"]) for x in clean],
            "families_with_no_hard_failure": family(nofail),
            "ruled_out_at_a_glance": {"n": len(glance), "why": "air or PCM cooling, or 3-4 cells in parallel for a 140 A burst",
                                      "of_which_fail": sum(1 for x in glance if x["fails"])},
            "rest_n": 640 - len(glance), "rest_no_hard_failure": sum(1 for x in rows if x not in glance and not x["fails"]),
            "fail_reasons_count": dict(collections.Counter(f for x in rows for f in x["fails"]).most_common())}
    d = out["bases"]["design_basis_10.7"]
    out["reading"] = (f"Every one of the {640 - len(d['no_hard_failure'])} rejected designs fails a named rule. "
                      f"{d['ruled_out_at_a_glance']['n']} are combinations an engineer would drop at a glance (air or PCM cooling, or too few cells in parallel). "
                      f"The survivors are one design family, {', '.join(d['families_with_no_hard_failure'])}, in variants that differ only in busbar, balancing and BMS stage: "
                      "the search converges on one answer rather than offering a wide menu, which is what a tight specification should produce.")
    json.dump(out, open("results_search_explained.json", "w"), indent=1, ensure_ascii=False)
    for name, v in out["bases"].items():
        print(name, " -> ".join(f"{s['left']}" for s in v["cascade"]), "| families:", v["families_with_no_hard_failure"])
    print(out["reading"])


if __name__ == "__main__":
    main()
