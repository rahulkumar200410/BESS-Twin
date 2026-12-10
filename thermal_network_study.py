"""Per-cell thermal network for R-B (4S5P), checked against the twin's lumped model.

The twin (bess_platform.sim) uses one lumped cell node plus a hot-cell factor:
    T_hot = T_avg + (f^2 - 1) * (T_avg - T_sink),   f = p95 worst-branch current factor.
This study replaces that with one thermal node per cell (20 nodes) on the same R-B module and mission:

  * every cell gets its own DC resistance (8 % spread) and branch busbar resistance (15 % spread),
    the same spreads as the twin's Monte Carlo (ASM);
  * the five cells of each series group share current as 1 / R_eff(T_i, SOC), so a hot cell takes more
    current (positive feedback is modelled, not assumed);
  * each cell has its own polarisation branch, heat capacity and path to the cold plates
    (G_plate = G_module / 20, plates under and over the cells, as in the 3D FEM layout);
  * neighbouring cells exchange heat through the holder (G_cc, ASM, swept 0 / 0.1 / 0.3 W/K);
  * optional: the BMS FET + shunt heat I^2 (R_shunt + R_FET), which the twin checks with rule C4 but
    does not add to the cell node, is added to the cells (conservative bound).

Self-check: with zero spread and G_cc = 0 the network must reproduce the twin's average-cell temperature.
Everything here is simulation with the twin's own parameters (ASM where tagged); nothing is measured.
Run:  python3 thermal_network_study.py   ->  results_thermal_network.json
"""
import json, math, time
import bess_platform as bp

P = bp.P
RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
AMB = 40.0
N_DRAWS = 300
SEED = 7


def layout(NS, NP):
    """Same grid as the 3D Lab and FEM: cols x rows, k = i*rows + j, series group = j % NS."""
    N = NS * NP
    cols = math.ceil(math.sqrt(N)); rows = math.ceil(N / cols)
    pos = [(k // rows, k % rows) for k in range(N)]
    group = [j % NS for (_, j) in pos]
    nb = [[m for m in range(N) if abs(pos[m][0] - pos[k][0]) + abs(pos[m][1] - pos[k][1]) == 1] for k in range(N)]
    return pos, group, nb


def network_run(d, Tamb, R_cell, R_ic, G_cc=0.1, bms_heat=False, eol=False, dt=0.25, t_limit=7200.0):
    c = d["cell"]; NS, NP, N = d["NS"], d["NP"], d["N"]
    pos, group, nb = layout(NS, NP)
    Q = c["Q"] * (P["eol_cap"] if eol else 1.0)
    Rscale = P["eol_res"] if eol else 1.0
    Cc = c["m"] * P["cp_cell"]                                   # J/K per cell
    G_plate = d["cool"]["G_ca"] / N                              # W/K per cell to the coolant
    Tsink = Tamb + (P["sink_offset_liquid"] if d["cool"].get("sink") else 0.0)
    R_bms = d["R_shunt"] + d["R_fet"]
    prof = bp.mission_profile(d["mission"])
    T = [Tamb] * N; vp = [0.0] * N
    soc, t, Wh = 1.0, 0.0, 0.0
    Tmax = Tamb; Tavg_max = Tamb; hot_k = 0; reason = "profile complete"; t60 = None
    groups = [[k for k in range(N) if group[k] == g] for g in range(NS)]
    while t < t_limit:
        I = prof(t)
        if I is None: break
        if soc <= 0.0: reason = "capacity exhausted"; break
        fsoc = 1.0 + P["soc_gain"] * math.exp(-soc / P["soc_width"])
        Reff = [max(R_cell[k] * Rscale * math.exp(-P["R_T_slope"] * (T[k] - 25.0)), P["R_floor"]) * fsoc + R_ic[k] for k in range(N)]
        Ik = [0.0] * N; Vmod = 0.0
        for g in groups:
            # parallel cells: common terminal voltage V = OCV - vp_k - I_k * R_k  ->  solve for V with sum I_k = I
            ocv = bp.ocv(soc, c.get("ocv"))
            inv = sum(1.0 / Reff[k] for k in g)
            V = (sum((ocv - vp[k]) / Reff[k] for k in g) - I) / inv
            for k in g: Ik[k] = (ocv - vp[k] - V) / Reff[k]
            Vmod += V
        if Vmod / NS < c["Vmin"]: reason = "undervoltage cutoff"; break
        Wh += Vmod * I * dt / 3600
        qb = (I * I * R_bms / N) if bms_heat else 0.0
        newT = T[:]
        for k in range(N):
            q = Ik[k] * Ik[k] * Reff[k] + vp[k] * vp[k] / P["R_p"] + qb
            q -= G_plate * (T[k] - Tsink)
            q -= G_cc * sum(T[k] - T[m] for m in nb[k])
            newT[k] = T[k] + dt * q / Cc
            vp[k] += dt * (Ik[k] * P["R_p"] - vp[k]) / P["tau_p"]
        T = newT
        soc -= I / NP * dt / 3600 / Q
        t += dt
        tm = max(T); avg = sum(T) / N
        if tm > Tmax: Tmax = tm; hot_k = T.index(tm)
        Tavg_max = max(Tavg_max, avg)
        if tm >= d["T_MAX"] and t60 is None:
            t60 = t; reason = "hot-cell limit"; break
    return dict(t=round(t, 2), reason=reason, Wh=round(Wh, 2), Thot_max=round(Tmax, 3), Tavg_max=round(Tavg_max, 3),
                hot_cell=hot_k, hot_cell_pos=pos[hot_k], hot_cell_group=group[hot_k] + 1, t60=t60)


def draws(d, n, seed):
    g = bp.gauss_factory(bp.mulberry32(seed))
    out = []
    for _ in range(n):
        Rc = [d["cell"]["R25"] * (1 + P["cell_sigma"] * g()) for _ in range(d["N"])]
        Ri = [d["ric"] * (1 + P["branch_sigma"] * g()) for _ in range(d["N"])]
        out.append((Rc, Ri))
    return out


def pct(v, p):
    s = sorted(v); return s[min(len(s) - 1, int(p * len(s)))]


def main():
    t0 = time.time()
    d = bp.build(RB)
    lumped = bp.sim(d, bp.mission_profile(d["mission"]), AMB)
    N = d["N"]
    uniform = network_run(d, AMB, [d["cell"]["R25"]] * N, [d["ric"]] * N, G_cc=0.0)
    selfcheck = dict(twin_Tavg_max=round(lumped["Tavg_max"], 3), network_uniform_Tavg_max=uniform["Tavg_max"],
                     difference_K=round(uniform["Tavg_max"] - lumped["Tavg_max"], 3),
                     twin_runtime_s=round(lumped["t"], 2), network_runtime_s=uniform["t"])
    D = draws(d, N_DRAWS, SEED)
    sweep = {}
    for gcc in (0.0, 0.1, 0.3):
        runs = [network_run(d, AMB, Rc, Ri, G_cc=gcc, dt=0.5) for Rc, Ri in D]
        pk = [r["Thot_max"] for r in runs]
        sweep[f"G_cc={gcc}"] = dict(p50=round(pct(pk, .5), 2), p95=round(pct(pk, .95), 2), max=round(max(pk), 2),
                                   share_hitting_60C=round(sum(r["t60"] is not None for r in runs) / len(runs), 3),
                                   share_keeping_3K=round(sum(p <= d["T_MAX"] - 3.0 for p in pk) / len(pk), 3),
                                   hottest_in_group=[sum(r["hot_cell_group"] == g + 1 for r in runs) for g in range(d["NS"])])
    # BMS heat: twin (lumped) vs network nominal, with and without I^2 (R_shunt + R_FET) in the cells
    nominal = network_run(d, AMB, [d["cell"]["R25"]] * N, [d["ric"]] * N, G_cc=0.1)
    bms_runs = [network_run(d, AMB, Rc, Ri, G_cc=0.1, bms_heat=True, dt=0.5) for Rc, Ri in D]
    bpk = [r["Thot_max"] for r in bms_runs]
    I = d["mission"]; Rb = d["R_shunt"] + d["R_fet"]
    mean_I2 = (I["burst"] ** 2 * I["burst_s"] + I["base"] ** 2 * (I["period_s"] - I["burst_s"])) / I["period_s"]
    # same network at the 3D FEM's cold-plate conductance (twin 12.5 W/K; FEM 10.7 and 8.0 W/K)
    fem = {}
    base_scale = P["cool_scale"]
    for Gfem in (10.7, 8.0):
        P["cool_scale"] = base_scale * Gfem / 12.5
        df = bp.build(RB)
        lf = bp.sim(df, bp.mission_profile(df["mission"]), AMB)
        runs = [network_run(df, AMB, Rc, Ri, G_cc=0.1, dt=0.5) for Rc, Ri in D]
        pk = [r["Thot_max"] for r in runs]
        fem[f"G={Gfem} W/K"] = dict(twin_lumped_Thot=round(lf["Thot_max"], 2), twin_lumped_t=round(lf["t"], 2),
                                    network_p50=round(pct(pk, .5), 2), network_p95=round(pct(pk, .95), 2),
                                    share_hitting_60C=round(sum(r["t60"] is not None for r in runs) / len(runs), 3),
                                    share_keeping_3K=round(sum(p <= df["T_MAX"] - 3.0 for p in pk) / len(pk), 3))
    P["cool_scale"] = base_scale
    # end of life (80 % capacity, 1.5x resistance) on the 40 C day: twin vs network, full current
    le = bp.sim(d, bp.mission_profile(d["mission"]), AMB, eol=True)
    eruns = [network_run(d, AMB, Rc, Ri, G_cc=0.1, eol=True, dt=0.5) for Rc, Ri in D]
    ept = [r["t"] for r in eruns]; epk = [r["Thot_max"] for r in eruns]
    eol40 = dict(twin_lumped_t=round(le["t"], 2), twin_lumped_reason=le["reason"],
                 network_runtime_p50=round(pct(ept, .5), 2), network_runtime_p05=round(pct(ept, .05), 2),
                 network_peak_p50=round(pct(epk, .5), 2), network_peak_p95=round(pct(epk, .95), 2),
                 share_hitting_60C=round(sum(r["t60"] is not None for r in eruns) / len(eruns), 3),
                 share_completing_480s=round(sum(r["t"] >= 480 for r in eruns) / len(eruns), 3))
    res = dict(
        design="R-B 4S5P low-loss", ambient_C=AMB, coolant_offset_K=P["sink_offset_liquid"], draws=N_DRAWS, seed=SEED,
        assumptions=dict(cell_sigma=P["cell_sigma"], branch_sigma=P["branch_sigma"], G_plate_W_per_K_per_cell=round(d["cool"]["G_ca"] / N, 4),
                         G_cc_W_per_K="0 / 0.1 / 0.3 (ASM, holder conduction between neighbours)", tag="ASM"),
        twin_lumped=dict(Thot_max=round(lumped["Thot_max"], 3), Tavg_max=round(lumped["Tavg_max"], 3), f_p95=round(d["f"], 4)),
        selfcheck=selfcheck,
        network_nominal_no_spread=nominal,
        network_spread=sweep,
        fem_bounded=fem,
        end_of_life_40C=eol40,
        bms_heat=dict(W_at_burst=round(I["burst"] ** 2 * Rb, 2), W_mission_average=round(mean_I2 * Rb, 2),
                      network_with_bms_heat_G_cc_0_1=dict(p50=round(pct(bpk, .5), 2), p95=round(pct(bpk, .95), 2),
                                                          share_hitting_60C=round(sum(r["t60"] is not None for r in bms_runs) / len(bms_runs), 3))),
        seconds=round(time.time() - t0, 1))
    json.dump(res, open("results_thermal_network.json", "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("twin_lumped", "selfcheck", "network_spread", "fem_bounded", "end_of_life_40C", "bms_heat")}, indent=1))


if __name__ == "__main__":
    main()
