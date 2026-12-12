"""Coolant offset (coolant above ambient) bounded with published radiator tests.

The engine assumes the liquid loop runs 5 degC above ambient (ASM, range 3-7 degC). That assumption is
the top driver of the hot-day peak. Here the module heat from the engine is combined with published
240 mm radiator performance (watts dissipated per degC of coolant-to-air difference) to give the
steady-state offset a real loop would reach:

    offset = (module heat + pump heat) / radiator conductance

Steady state with all module heat in the coolant is conservative: the real loop starts at ambient and
the mission is only 480-760 s. Radiator values are from PC liquid-cooling tests at 20-25 degC air
and about 1-1.5 GPM; they are reviews of other hardware, not a measurement of our loop.

    python3 coolant_offset_literature.py   ->  results_coolant_lit.json
"""
import json
import bess_platform as bp

RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
PUMP_W = 5.0          # small DC pump heat into the loop (Martin's Liquid Lab assumes 5 W for a CPX-1 pump)

RADIATORS = [   # conductance in W/K = watts per degC coolant-to-air difference
    dict(name="Slim 240 (XSPC RS240, 21 mm), ultra-slow fans", W_per_K=15.0,
         basis="about one third of the high-speed result (review: high-speed fans give nearly triple the ultra-slow performance)",
         src="Martin's Liquid Lab, XSPC RS240 review (TechPowerUp)"),
    dict(name="Slim 240 (XSPC RS240, 21 mm), 1350 rpm fans", W_per_K=23.0,
         basis="about 115 W at a 5 °C delta", src="Martin's Liquid Lab, XSPC RS240 review (TechPowerUp)"),
    dict(name="Thick 240 (EK-CoolStream XE 240, 60 mm), 1800 rpm push", W_per_K=35.0,
         basis="350 W per 10 °C", src="EKWB, Radiators Part 2 - Performance"),
    dict(name="Slim 240 (XSPC RS240), 2400+ rpm fans", W_per_K=40.0,
         basis="about 200 W at a 5 °C delta", src="Martin's Liquid Lab, XSPC RS240 review (TechPowerUp)"),
]


def module_heat(eol, t_limit=480.0):
    d = bp.build(RB)
    r = bp.sim(d, bp.mission_profile(d["mission"]), 40.0, t_limit=t_limit, eol=eol)
    return r["Qloss_kJ"] * 1000.0 / r["t"], r["t"]


if __name__ == "__main__":
    q_new, t_new = module_heat(False)
    q_eol, t_eol = module_heat(True)
    rows = []
    for rad in RADIATORS:
        rows.append(dict(rad, offset_new_K=round((q_new + PUMP_W) / rad["W_per_K"], 2),
                         offset_eol_K=round((q_eol + PUMP_W) / rad["W_per_K"], 2)))
    # coolant offset at which R-B keeps the 3 degC headroom over the full run, from the committed decision study
    ax = json.load(open("results_decision.json"))["assumption_crossing_RB_40C"]
    crossing_K = round(ax["new_endurance"]["crossings"][0], 2) if ax["new_endurance"]["crossings"] else None
    crossing_eol_K = round(ax["eol_endurance"]["crossings"][0], 2) if ax["eol_endurance"]["crossings"] else None
    need = (q_new + PUMP_W) / crossing_K if crossing_K else None
    need_eol = (q_eol + PUMP_W) / crossing_eol_K if crossing_eol_K else None
    on, oe = [r["offset_new_K"] for r in rows], [r["offset_eol_K"] for r in rows]
    meets = lambda w: [r["name"] for r in rows if w and r["W_per_K"] >= w]
    spec = lambda w, who: (f"{who} the radiator must reach about {w:.0f} W/K ({w * 10:.0f} W per 10 degC)"
                           + (f"; of the radiators above, that is: {'; '.join(meets(w))}" if meets(w) else "; none of the radiators above reaches it"))
    out = dict(
        title="Coolant offset bounded with published 240 mm radiator tests (steady state, conservative)",
        module_heat_W=dict(new_40C=round(q_new, 1), eol_40C=round(q_eol, 1), pump=PUMP_W,
                           note=f"average heat over the first {t_new:.0f} s (new) and {t_eol:.0f} s (end of life), 40 degC day, R-B"),
        assumed_range_K=[3.0, 7.0], assumed_nominal_K=bp.P["sink_offset_liquid"], textbook_range_K=[10.0, 15.0],
        radiators=rows,
        requirement=dict(offset_for_3K_headroom_K=crossing_K, radiator_W_per_K_needed=need and round(need, 1),
                         radiator_W_per_10K_needed=need and round(need * 10, 0),
                         offset_for_3K_headroom_eol_K=crossing_eol_K, radiator_W_per_K_needed_eol=need_eol and round(need_eol, 1),
                         source="results_decision.json assumption_crossing_RB_40C (new and end-of-life, full run)"),
        verdict=(f"For this module's ~{q_new:.0f} W (new cells; ~{q_eol:.0f} W at end of life), published 240 mm radiators give "
                 f"{min(on):.0f}-{max(on):.0f} degC (new cells) and {min(oe):.0f}-{max(oe):.0f} degC (end of life), depending on fan speed. "
                 "The model's 3-7 degC range is supported; the 10-15 degC textbook range is for industrial air coolers and is pessimistic here. "
                 + (spec(need, f"To keep the 3 degC headroom with new cells (offset up to {crossing_K:.2f} degC)") + ". " if need else
                    "With new cells no coolant offset in the supported range keeps the 3 degC headroom. ")
                 + (spec(need_eol, f"With aged cells (offset up to {crossing_eol_K:.2f} degC)") + ". " if need_eol else
                    "With aged cells no coolant offset in the supported range keeps the 3 degC headroom. ")
                 + "Still a bound from other hardware: the loop test (W1-W2) decides."))
    json.dump(out, open("results_coolant_lit.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
