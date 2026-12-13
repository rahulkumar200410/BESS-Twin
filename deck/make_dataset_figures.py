#!/usr/bin/env python3
"""Deck figure for the four-public-dataset check (results_public_datasets.json) -> deck/figures/a5_public_datasets.png"""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "results_public_datasets.json")))
NAVY, CYAN, RED, AMB, GREY = "#0b3a75", "#0e9fb8", "#d64545", "#d99a00", "#5b6b80"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 9, "axes.titleweight": "bold", "axes.labelsize": 8.5})
fig, ax = plt.subplots(1, 4, figsize=(13.2, 2.7), dpi=220, gridspec_kw={"width_ratios": [1.2, 1, 1, 1]})
# (a) voltage replay
t = R["hg2"]["trace_us06_25C"]
ax[0].plot(t["t"], t["V_meas"], color="#222", lw=0.8, label="measured")
ax[0].plot(t["t"], t["V_model"], color=CYAN, lw=0.8, label="our cell model")
p = R["hg2"]["per_temp"]["25"]
ax[0].set_title(f"(a) Voltage, held-out US06 (LG HG2, Canada)", loc="left")
ax[0].text(0.99, 0.97, f"median RMSE over 10 unseen cycles: {p['test_rmse_mV_median']:.1f} mV", transform=ax[0].transAxes, ha="right", va="top", fontsize=7.5, color=NAVY)
ax[0].set_xlabel("time, s"); ax[0].set_ylabel("cell voltage, V"); ax[0].legend(frameon=False, loc="lower left", ncol=2)
# (b) 2C heating
v = R["hg2"]["thermal"]["variants"]; tr = v["engine_heat"]["trace_2C"]; tm = [x / 60 for x in tr["t"]]
ax[1].plot(tm, tr["T_meas"], color="#222", lw=1.1, label="measured (±1 °C sensor)")
ax[1].plot(tm, tr["T_model"], color=CYAN, lw=1.3, label=f"our heat eq.: peak rise {v['engine_heat']['tests']['Dis_2C']['rise_err_pct']:+.0f} % (errs hot)")
ax[1].plot(tm, v["ohmic_only"]["trace_2C"]["T_model"], color=GREY, lw=1.0, ls="--", label=f"I²R only: {v['ohmic_only']['tests']['Dis_2C']['rise_err_pct']:+.0f} % (too cool)")
ax[1].set_title("(b) Heat, held-out 2C discharge", loc="left"); ax[1].set_xlabel("time, min"); ax[1].set_ylabel("can temperature, °C")
ax[1].legend(frameon=False, loc="lower right", fontsize=6.6)
ax[1].set_ylim(23.2, 28.6)
# (c) ageing acceleration vs temperature
kB = 8.617333e-5; af = lambda T, Ea: math.exp(Ea / kB * (1 / 293.15 - 1 / (T + 273.15)))
Ts = [20 + i * 0.5 for i in range(61)]
ax[2].fill_between(Ts, [af(T, 0.33) for T in Ts], [af(T, 0.83) for T in Ts], color=RED, alpha=0.13, lw=0, label="ours 0.33–0.83 eV")
ax[2].plot(Ts, [af(T, 0.38) for T in Ts], color=RED, lw=1.3, label="ours, nominal 0.38")
cells = [c for c in R["tum"]["cells"].values() if c["C_dis"] == 1]; ref = [c for c in cells if c["T_chamber"] == 20][0]
ax[2].plot([c["T_chamber"] for c in cells], [c["loss_pct_at_1000EFC"] / ref["loss_pct_at_1000EFC"] for c in cells], "o", color=CYAN, ms=5,
           label=f"TUM NMC: {R['tum']['Ea_fit_20_50C_1C_eV']:.2f} eV")
for q in [x for x in R["nasa"]["pairs"] if x["fade_pct"] == 15]:
    ax[2].plot([q["T_hot"]], [q["Ah_cold_mean"] / q["Ah_hot_mean"]], "s", color=AMB, ms=5)
ax[2].plot([], [], "s", color=AMB, label="NASA LCO: ≈ 0 eV")
ax[2].set_yscale("log"); ax[2].yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ax[2].yaxis.set_minor_locator(matplotlib.ticker.NullLocator()); ax[2].set_yticks([0.5, 1, 2, 4, 8]); ax[2].set_yticklabels(["×0.5", "×1", "×2", "×4", "×8"]); ax[2].set_ylim(0.5, 8)
ax[2].set_title("(c) Ageing speed-up vs 20 °C", loc="left"); ax[2].set_xlabel("temperature, °C"); ax[2].legend(frameon=False, fontsize=7, loc="upper left")
# (d) resistance slope per cell vs the engine
rows = [("Molicel P42A", R["p42a"]["R_T_slope_25_40"]["1C_median"], CYAN), ("LG HG2", R["hg2"]["R_T_slope"]["fit_per_K"], GREY),
        ("Panasonic PF*", R["panasonic"]["R_T_slope"]["fit_per_K"], GREY), ("Samsung 20R", R["calce"]["R_T_slope_25_45"], AMB)]
ax[3].barh([r[0] for r in rows][::-1], [100 * r[1] for r in rows][::-1], color=[r[2] for r in rows][::-1], height=0.55)
ax[3].axvline(1.24, color=RED, ls="--", lw=1.3); ax[3].text(1.3, 3.35, "ours 1.24 (P28A, T3)", color=RED, fontsize=7)
for i, r in enumerate(rows[::-1]): ax[3].text(max(100 * r[1], 0) + 0.08, i, f"{100*r[1]:.2f}", va="center", fontsize=7.5)
ax[3].set_xlabel("R fall with heat, %/K"); ax[3].set_title("(d) Resistance vs temperature", loc="left"); ax[3].set_xlim(-0.8, 3.5)
ax[3].text(0.98, 0.02, "*0–25 °C", transform=ax[3].transAxes, ha="right", fontsize=6.5, color=GREY)
fig.tight_layout(w_pad=1.0)
out = os.path.join(ROOT, "deck", "figures", "a5_public_datasets.png"); fig.savefig(out, facecolor="white"); print("wrote", out)
