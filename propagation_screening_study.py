#!/usr/bin/env python3
"""Thermal-propagation screening for R-B (13 Dec 2026). Not the AIS-156 propagation test: a design-stage screen of
whether one cell in thermal runaway heats a neighbour to a runaway onset, and how fast.

    python3 propagation_screening_study.py      writes results_propagation_screening.json

Model: 20 cell nodes on the R-B grid (5 x 4, same layout as the 3D Lab and the FEM), each m * c_p (bench c_p), each
with its own path to the cold plates (G_plate = G_module / 20, coolant 5 C above a 40 C ambient) and a conductance
G_cc to each touching neighbour (ASM, swept: 0.05 W/K air gap and holder, 0.3 W/K the network study's holder value,
1.0 W/K gap filler). All cells start at the end-of-mission state (hot cell 55.8 C at 10.7 W/K). The trigger cell
(a centre cell, most neighbours) releases its cell-body share of the runaway heat over 30 s (ASM). The ejecta share is
taken as vented out of the module (the vent path is a design requirement this screen does not prove).

Runaway heat, NASA fractional thermal runaway calorimetry (FTRC), Samsung 18650-30Q (a 10.8 Wh power cell close to
the P28A): total 69.3 kJ average (59.6-81.4 kJ), 12 % through the cell body (NASA Aerospace Battery Workshop, "Using
FTRC results for modeling"). Body share swept 12 / 21 / 33 % (21 %: KULR 18650-K330; 33 %: a cell type in Walker et
al.'s statistical study). Onset: the engine's conservative 131 C class-level bound (THERMAL_RUNAWAY_ONSET_C).
"""
import json, math
import bess_platform as b

RB = {"cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "CuNi", "cooling": "liquid", "bal": "passive", "bms": "lowloss"}
COLS, ROWS = 5, 4
E_TOTAL_KJ = {"avg": 69.3, "max": 81.4}
BODY_FRAC = (0.12, 0.21, 0.33)
G_CC = (0.05, 0.3, 1.0)
T_ONSET = b.THERMAL_RUNAWAY_ONSET_C
r4 = lambda x: round(x, 4)

def neighbours(k):
    i, j = divmod(k, ROWS)
    return [ii * ROWS + jj for ii, jj in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= ii < COLS and 0 <= jj < ROWS]

def screen(G_module, g_cc, body_kJ, T_amb=40.0, offset=5.0, t_rel=30.0, t_end=1800.0, dt=0.1, ejecta_on_nb_kJ=0.0):
    c = b.CELLS["Molicel P28A"]; C = c["m"] * b.P["cp_cell"]; gp = G_module / 20.0; Ts = T_amb + offset
    T0 = 55.8
    T = [T0] * 20; trig = 1 * ROWS + 1    # (1,1): an inner cell with four neighbours
    T[trig] = T_ONSET
    nb = [neighbours(k) for k in range(20)]
    q_trig = body_kJ * 1e3 / t_rel
    hit = nb[trig][0]; q_hit = ejecta_on_nb_kJ * 1e3 / t_rel   # one neighbour takes this much of the ejecta heat (vent-path sensitivity)
    t, peak_nb, t_onset_nb, peak_trig = 0.0, T0, None, T_ONSET
    while t < t_end:
        dT = [0.0] * 20
        for k in range(20):
            q = -gp * (T[k] - Ts) + sum(g_cc * (T[m] - T[k]) for m in nb[k])
            if k == trig and t < t_rel: q += q_trig
            if k == hit and t < t_rel: q += q_hit
            dT[k] = q / C * dt
        T = [T[k] + dT[k] for k in range(20)]; t += dt
        peak_trig = max(peak_trig, T[trig]); pn = max(T[m] for m in nb[trig])
        if pn > peak_nb: peak_nb = pn
        if t_onset_nb is None and pn >= T_ONSET: t_onset_nb = t
    return dict(peak_neighbour_C=r4(peak_nb), margin_to_onset_K=r4(T_ONSET - peak_nb), propagates=t_onset_nb is not None,
                t_neighbour_onset_s=None if t_onset_nb is None else r4(t_onset_nb), peak_trigger_C=r4(peak_trig))

def main():
    out = dict(engine=b.ENGINE_VERSION, onset_C=T_ONSET, energy_kJ=E_TOTAL_KJ, body_fractions=list(BODY_FRAC), g_cc_W_per_K=list(G_CC),
               source="NASA FTRC, Samsung 18650-30Q: avg 69.3 kJ (59.6-81.4), 12 % through the cell body", cases={})
    for gname, G in (("design_basis_10.7", 10.7), ("literature_indicative_5.4", 5.4)):
        rows = {}
        for e_lab, E in E_TOTAL_KJ.items():
            for f in BODY_FRAC:
                for g in G_CC:
                    rows[f"E{e_lab}_body{int(f * 100)}_gcc{g:g}"] = dict(body_kJ=r4(E * f), **screen(G, g, E * f))
        out["cases"][gname] = rows
    allr = [r for v in out["cases"].values() for r in v.values()]
    prop = [r for r in allr if r["propagates"]]
    out["summary"] = dict(n_cases=len(allr), n_propagate=len(prop),
                          fastest_propagation_s=min((r["t_neighbour_onset_s"] for r in prop), default=None),
                          worst_margin_K=min(r["margin_to_onset_K"] for r in allr))
    th = {}
    for gname, G in (("design_basis_10.7", 10.7), ("literature_indicative_5.4", 5.4)):
        for g in G_CC:
            body = E_TOTAL_KJ["avg"] * 0.21
            lo, hi = 0.0, 20.0
            for _ in range(22):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if not screen(G, g, body, t_end=900.0, ejecta_on_nb_kJ=m)["propagates"] else (lo, m)
            ej_total = E_TOTAL_KJ["avg"] * (1 - 0.21)
            th[f"{gname}_gcc{g:g}"] = dict(ejecta_on_one_neighbour_kJ=r4(hi), share_of_ejecta_pct=r4(100 * hi / ej_total))
    out["vent_requirement"] = dict(question="ejecta heat landing on one neighbour that brings it to the 131 C onset (body share 21 %, avg energy)", thresholds=th)
    json.dump(out, open("results_propagation_screening.json", "w"), indent=1)
    for k, v in th.items(): print("  vent threshold", k, v)
    for gname, v in out["cases"].items():
        print("==", gname)
        for k, r in v.items():
            if "Eavg" in k or "body33" in k:
                print(f"  {k:28} body {r['body_kJ']:5.1f} kJ  neighbour peak {r['peak_neighbour_C']:6.1f} C  margin {r['margin_to_onset_K']:6.1f}  "
                      f"{'PROPAGATES at %.0f s' % r['t_neighbour_onset_s'] if r['propagates'] else 'no propagation'}")
    print(out["summary"])

if __name__ == "__main__":
    main()
