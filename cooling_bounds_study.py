"""R-B on a 40 C day (new cells, full run) at the twin's cold-plate conductance (12.5 W/K, ASM) and at the
3D FEM's two values for the same plates (10.7 and 8.0 W/K). For each: peak, the mission-current scale that
keeps 3 K headroom, and the coolant rise above ambient that keeps 3 K at full current.
Run: python3 cooling_bounds_study.py   ->  results_cooling_bounds.json"""
import json
import bess_platform as bp

def main():
    c = json.load(open("configs/recommended.json"))["designs"]["R-B 4S5P low-loss"]
    cfg = {k: v for k, v in c.items() if not k.startswith("_")}
    P = bp.P; out = {}
    for lab, G in (("twin", 12.5), ("FEM high", 10.7), ("FEM low", 8.0)):
        keep = dict(P)
        try:
            P["cool_scale"] = keep["cool_scale"] * G / bp.FEM_G_TWIN
            d = bp.build(cfg); m = bp.sim(d, bp.mission_profile(d["mission"]), 40.0)
            k3 = bp.max_derate(d, 40.0, bp.MARGIN_K)
            def peak(so):
                P["sink_offset_liquid"] = so; dd = bp.build(cfg)
                return bp.sim(dd, bp.mission_profile(dd["mission"]), 40.0)["Thot_max"]
            if peak(0.0) > 60.0 - bp.MARGIN_K: so = None
            else:
                lo, hi = 0.0, 15.0
                for _ in range(30):
                    mid = (lo + hi) / 2
                    if peak(mid) <= 60.0 - bp.MARGIN_K: lo = mid
                    else: hi = mid
                so = round(lo, 2)
            out[lab] = dict(G_W_per_K=G, Thot=round(m["Thot_max"], 2), t=round(m["t"], 2), reason=m["reason"],
                            current_scale_for_3K=round(k3, 4), coolant_rise_for_3K_C=so)
        finally:
            P.clear(); P.update(keep)
    res = dict(note="Simulation only. New cells, 40 C ambient, full run, nominal coolant offset 5 C (ASM) unless solved for. "
                    "Plate (cell-to-coolant) conductance and radiator-to-air conductance are separate numbers; the bench loop test must measure both.",
               design="R-B 4S5P low-loss", cases=out)
    json.dump(res, open("results_cooling_bounds.json", "w"), indent=1)
    for k, v in out.items(): print(k, v)

if __name__ == "__main__":
    main()
