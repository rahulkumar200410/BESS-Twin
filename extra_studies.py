"""Four extra stress studies on R-B with the unchanged v3.2 engine. Writes results_extra.json.

1  One open cell in a parallel group (fault)        -- bound: every group treated as 4P, same cooling hardware
2  Ageing path 100 % -> 80 % capacity                -- resistance rises linearly 1.0x -> 1.5x with fade (ASM)
3  Mission straight after a 1C charge at 40 degC      -- start from the charge-end module temperature, 0/10/30 min rest
4  Tornado: each assumption +-20 % -> 40 degC peak

All results are simulation (no measurement). Run: python3 extra_studies.py
"""
import json, copy
import bess_platform as bp

RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
P = bp.P
MIS = bp.DEFAULT_MISSION
R5_S, R5_WH, T_MAX, HEAD = 480.0, 100.0, 60.0, 3.0

def run(d, amb, eol=False, prof=None, **kw):
    return bp.sim(d, prof or bp.mission_profile(d["mission"]), amb, eol=eol, **kw)

def brief(r, t0=0.0, task=None):
    """Full run (endurance) plus the task window: the first 480 s, which is what R5 asks for."""
    out = dict(t=round(r["t"] - t0, 2), Wh=round(r["Wh"], 2), Thot=round(r["Thot_max"], 2), reason=r["reason"],
               headroom=round(T_MAX - r["Thot_max"], 2))
    if task is not None:
        ok = task["t"] - t0 >= R5_S - 1e-9 and task["Wh"] >= R5_WH and task["Thot_max"] < T_MAX
        out.update(task_Wh480=round(task["Wh"], 2), task_peak480=round(task["Thot_max"], 2),
                   task_headroom=round(T_MAX - task["Thot_max"], 2), meets_R5=ok,
                   verdict=("FAIL" if not ok else ("MARGINAL" if T_MAX - task["Thot_max"] < HEAD else "PASS")))
    return out

def both(d, amb, eol=False):
    return brief(run(d, amb, eol), task=run(d, amb, eol, t_limit=R5_S))

out = {"engine": bp.ENGINE_VERSION, "design": "R-B 4S5P P28A, Cu-Ni, liquid, low-loss BMS", "note": "simulation only"}

# ---------- 1 fault: one open cell ----------
d5 = bp.build(RB)
cfg4 = dict(RB, NP=4)
d4 = bp.build(cfg4)
d4["cool"] = copy.deepcopy(d5["cool"])              # cooling hardware is unchanged by a failed cell
mc4 = bp.current_share_mc(d4["cell"]["R25"], d4["ric"], 4)
burst = MIS["burst"]
Reff = d5["cell"]["R25"] + d5["ric"]
fault = dict(
    method="Bound: all groups as 4P (the faulty group sets run time and is the hottest), cooling unchanged",
    mean_cell_A_5P=burst / 5, mean_cell_A_4P=burst / 4,
    worst_cell_A_5P=round(burst / 5 * d5["f"], 1), worst_cell_A_4P=round(burst / 4 * mc4["p95"], 1),
    p95_factor_4P=round(mc4["p95"], 3), cell_limit_A=d5["cell"].get("Imax", 35),
    extra_sag_mV_at_burst_25C=round((burst / 4 - burst / 5) * Reff * 1000, 0),
    runs={})
for name, amb, eol in (("new_25C", 25.0, False), ("new_40C", 40.0, False), ("eol_25C", 25.0, True)):
    fault["runs"][name] = dict(healthy=both(d5, amb, eol), one_open_cell=both(d4, amb, eol))
out["fault_open_cell"] = fault

# ---------- 2 ageing path ----------
keep = (P["eol_cap"], P["eol_res"])
path = []
for q in (1.00, 0.975, 0.95, 0.925, 0.90, 0.875, 0.85, 0.825, 0.80):
    P["eol_cap"], P["eol_res"] = q, 1.0 + (1.0 - q) / 0.2 * 0.5
    d = bp.build(RB)
    cyc = round(500 * ((1 - q) / 0.2) ** 2)            # sqrt-cycle fade anchored at 500 cycles to 80 % (DS anchor, ASM law)
    path.append(dict(capacity=q, R_factor=round(P["eol_res"], 3), cycles_est=cyc,
                     at25=both(d, 25.0, True), at40=both(d, 40.0, True)))
P["eol_cap"], P["eol_res"] = keep
out["ageing_path"] = path
first40 = next((p for p in path if not p["at40"]["meets_R5"]), None)
out["ageing_first_fail_40C"] = first40 and dict(capacity=first40["capacity"], cycles_est=first40["cycles_est"])

# ---------- 3 mission straight after a 1C charge at 40 degC ----------
ch = bp.charge(d5, 1.0, 40.0)
dT0 = ch["dT_cc"]
orig_init = bp.Thermal.__init__
def warm_init(self, d, Tamb):
    orig_init(self, d, Tamb); self.Tc = Tamb + dT0
post = dict(charge_hours=round(ch["hours"], 2), module_rise_at_CC_end=round(dT0, 2), hot_cell_at_CC_end=round(ch["Thot_end"], 2),
            note="CV phase (0.5 h, low current) treated as no further heating; conservative start", runs={})
bp.Thermal.__init__ = warm_init
try:
    for rest_min in (0, 10, 30):
        rs = rest_min * 60.0
        mp = bp.mission_profile(MIS)
        prof = (lambda rs_, mp_: (lambda t: 0.0 if t < rs_ else mp_(t - rs_)))(rs, mp)
        r = bp.sim(d5, prof, 40.0, t_limit=rs + 7200.0)
        tk = bp.sim(d5, prof, 40.0, t_limit=rs + R5_S)
        post["runs"][f"rest_{rest_min}min"] = brief(r, rs, task=dict(tk, t=tk["t"]))
finally:
    bp.Thermal.__init__ = orig_init
post["reference_cold_start"] = both(d5, 40.0)
c5 = d5["cool"]; post["thermal_time_constant_s"] = round(d5["N"] * d5["cell"]["m"] * P["cp_cell"] / c5["G_ca"], 1)
out["post_charge_40C"] = post

# ---------- 4 tornado +-20 % on the 40 degC peak ----------
base = run(bp.build(RB), 40.0)["Thot_max"]
tag = lambda k: "calibrated" if k in bp.CALIB else "ASM"     # bench-fitted values are labelled as such
items = [("sink_offset_liquid", f"Coolant above ambient ({P['sink_offset_liquid']:g} °C, {tag('sink_offset_liquid')})"),
         ("cool_scale", f"Cold-plate conductance ({tag('cool_scale')})"),
         ("cp_cell", f"Cell heat capacity ({tag('cp_cell')})"), ("R_T_slope", f"Resistance vs temperature ({tag('R_T_slope')})"),
         ("R_p", f"Polarisation resistance ({tag('R_p')})"), ("cell_sigma", f"Cell-to-cell spread {P['cell_sigma'] * 100:g} % ({tag('cell_sigma')})"),
         ("R_ic_CuNi", f"Busbar contact resistance ({tag('R_ic_CuNi')})"), ("soc_gain", f"Low-SOC resistance rise ({tag('soc_gain')})")]
torn = []
for k, label in items:
    v0 = P[k]; vals = []
    for s in (0.8, 1.2):
        P[k] = v0 * s; bp._MC_CACHE.clear()
        vals.append(round(run(bp.build(RB), 40.0)["Thot_max"] - base, 3))
    P[k] = v0; bp._MC_CACHE.clear()
    torn.append(dict(param=k, label=label, minus20=vals[0], plus20=vals[1], span=round(abs(vals[1] - vals[0]), 3)))
# cell R25 lives in the cell library, not P
c0 = bp.CELLS["Molicel P28A"]["R25"]; vals = []
for s in (0.8, 1.2):
    bp.CELLS["Molicel P28A"]["R25"] = c0 * s; bp._MC_CACHE.clear()
    vals.append(round(run(bp.build(RB), 40.0)["Thot_max"] - base, 3))
bp.CELLS["Molicel P28A"]["R25"] = c0; bp._MC_CACHE.clear()
torn.append(dict(param="R25", label=f"Cell DC resistance {c0 * 1000:g} mΩ ({'calibrated' if 'R25' in bp.CALIB else 'DS'})", minus20=vals[0], plus20=vals[1], span=round(abs(vals[1] - vals[0]), 3)))
torn.sort(key=lambda x: -x["span"])
out["tornado_40C"] = dict(base_peak=round(base, 2), items=torn)

json.dump(out, open("results_extra.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])

# ---------- 2b bisect the 40 degC crossing on the ageing path ----------
# bracket = the first failing point on the path and the point before it (pre-bench: 0.875 and 0.90)
i_fail = next((i for i, p_ in enumerate(path) if not p_["at40"]["meets_R5"]), None)
if i_fail is None or i_fail == 0:
    out["ageing_crossing_40C"] = dict(capacity=None, cycles_est=None,
                                      note="no crossing: the first 480 s finish below 60 degC on a 40 degC day at every capacity down to 80 % "
                                           "(end of life); R growth linear in fade (ASM), sqrt-cycle law anchored at 500 cycles (ASM)")
else:
    lo, hi = path[i_fail]["capacity"], path[i_fail - 1]["capacity"]
    for _ in range(14):
        q = (lo + hi) / 2
        P["eol_cap"], P["eol_res"] = q, 1.0 + (1.0 - q) / 0.2 * 0.5
        d = bp.build(RB); tk = run(d, 40.0, True, t_limit=R5_S)
        ok = tk["t"] >= R5_S - 1e-9 and tk["Wh"] >= R5_WH and tk["Thot_max"] < T_MAX
        lo, hi = (lo, q) if ok else (q, hi)
    P["eol_cap"], P["eol_res"] = keep
    qx = (lo + hi) / 2
    out["ageing_crossing_40C"] = dict(capacity=round(qx, 4), R_factor=round(1.0 + (1.0 - qx) / 0.2 * 0.5, 3),
                                      cycles_est=round(500 * ((1 - qx) / 0.2) ** 2),
                                      note="last capacity where the first 480 s still finish below 60 degC on a 40 degC day; R growth linear in fade (ASM), sqrt-cycle law anchored at 500 cycles (ASM)")
json.dump(out, open("results_extra.json", "w"), indent=1, ensure_ascii=False)
print(out["ageing_crossing_40C"])

# ---------- 5 fixes for the hot-day ageing limit ----------
def _task(cfg, q, k=1.0, cs=None, amb=40.0):
    keep_ = (P["eol_cap"], P["eol_res"], P["cool_scale"])
    P["eol_cap"], P["eol_res"] = q, 1.0 + (1.0 - q) / 0.2 * 0.5
    if cs: P["cool_scale"] = cs
    bp._MC_CACHE.clear(); d = bp.build(cfg)
    r = bp.sim(d, bp.mission_profile(d["mission"], k), amb, eol=True, t_limit=R5_S)
    P["eol_cap"], P["eol_res"], P["cool_scale"] = keep_; bp._MC_CACHE.clear()
    return r, (r["t"] >= R5_S - 1e-9 and r["Wh"] >= R5_WH and r["Thot_max"] < T_MAX)
sched = []
for q in (1.0, 0.95, 0.9, 0.875, 0.85, 0.825, 0.8):
    ks = [i / 100 for i in range(70, 101) if _task(RB, q, i / 100)[1]]
    kmax = max(ks) if ks else None
    r, _ = _task(RB, q, kmax) if kmax else (None, None)
    sched.append(dict(capacity=q, cycles_est=round(500 * ((1 - q) / 0.2) ** 2), pass_band=[min(ks), max(ks)] if ks else None,
                      schedule_k=kmax, burst_A=round(140 * kmax, 1) if kmax else None,
                      peak480=round(r["Thot_max"], 2) if r else None, Wh480=round(r["Wh"], 2) if r else None))
# the 3 degC preferred margin at end of life: current band (1 % steps) that finishes 480 s with >= 100 Wh and peak <= 57 degC
def _ok3(k):
    r, ok = _task(RB, 0.8, k)
    return ok and r["Thot_max"] <= T_MAX - HEAD
k3 = [i / 100 for i in range(70, 101) if _ok3(i / 100)]
margin_txt = ("the 3 degC preferred margin at end of life is met at full current" if k3 and max(k3) >= 1.0 else
              f"the 3 degC preferred margin at end of life still needs about {round(min(k3) * 100)}-{round(max(k3) * 100)} % current" if k3 else
              "the 3 degC preferred margin at end of life is not reached at any current from 70 to 100 %")
fixes = dict(derate_schedule=dict(rule="highest current (1 % steps) that still finishes 480 s with >= 100 Wh below the 60 degC ceiling on a 40 degC day",
                                  note=f"firmware only, no hardware cost; {margin_txt}; any derate is a revised mission the owner must accept",
                                  eol_3K_current_band=[min(k3), max(k3)] if k3 else None,
                                  steps=sched))
alt = []
for lab, cfg, cs in (("4S6P, Cu-Ni (one more cell per group)", dict(RB, NP=6), None), ("4S6P, Ni strip", dict(RB, NP=6, busbar="Ni"), None),
                     ("R-B, cold plates 40 % better", RB, 1.4)):
    ev = bp.evaluate("x", cfg) if cs is None else None
    r, ok = _task(cfg, 0.8, 1.0, cs)
    row = dict(design=lab, eol40_peak480=round(r["Thot_max"], 2), eol40_Wh480=round(r["Wh"], 2), eol40_meets=ok)
    if ev: row.update(mass_g=ev["bom"]["mass_module"], inr=ev["bom"]["inr_module"], volume_L=round(ev["geom"]["volume_L"], 3),
                      breaks=[n for n, bad in (("R6 mass", ev["bom"]["mass_module"] > 1500), ("R7 cost", ev["bom"]["inr_module"] > 19000), ("R12 volume", ev["geom"]["volume_L"] > 1.0)) if bad])
    else: row.update(note="3D FEM already puts real plates below the twin's 12.5 W/K, so this is not credible without a plate test")
    alt.append(row)
fixes["hardware_alternatives"] = alt
out["ageing_fixes"] = fixes
json.dump(out, open("results_extra.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(fixes, indent=1, ensure_ascii=False))
