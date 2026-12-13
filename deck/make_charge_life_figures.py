#!/usr/bin/env python3
"""Two slide-10 figures from results_charge_life.json (charge_life_study.py), 10.7 W/K design basis, R-B, 40 C day.

    python3 deck/make_charge_life_figures.py    -> deck/figures/s10_charge_vs_coolant.png, s10_life_vs_coolant.png
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "deck", "figures")
D = json.load(open(os.path.join(ROOT, "results_charge_life.json")))["bases"]["design_basis_10.7"]
lv = D["coolant_lever_RB_40C"]; offs = sorted(lv, key=float); x = [float(o) for o in offs]
NAVY, BLUE, LBLUE, ORANGE, RED, GREEN = "#1f3b6e", "#2e9fd6", "#8ecae6", "#e07b2a", "#d0312d", "#1e8a4c"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#a9b4c8", "axes.grid": True, "grid.color": "#e6e8f2",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12})
DPI = 150
def fig(): return plt.figure(figsize=(1054 / DPI, 510 / DPI), dpi=DPI)

f = fig(); ax = f.add_subplot(111)
ax.plot(x, [lv[o]["2C"]["charge_min"] for o in offs], "-o", color=ORANGE, lw=2.2, ms=5, label="2 C requested")
ax.plot(x, [lv[o]["1C"]["charge_min"] for o in offs], "-s", color=BLUE, lw=2.0, ms=4, label="1 C requested")
ax.axvline(5, color="#5b6478", ls=":", lw=1); ax.text(5.1, 23, "assumed +5 °C", fontsize=8, color="#5b6478")
ax.axvspan(-0.3, 3.0, color=GREEN, alpha=0.08); ax.text(0.1, 30, "≤ 3 °C: 2 C stays fast", fontsize=8.5, color=GREEN)
ax.set_xlim(-0.3, 7.3); ax.set_ylim(20, 80)
ax.set_xlabel("coolant above ambient during charge, °C"); ax.set_ylabel("recharge after mission, min")
ax.set_title("R-B recharge on a 40 °C day (BMS 45 °C fast-charge window)", fontsize=10.5)
ax.legend(fontsize=8, loc="lower right", frameon=False)
f.text(0.01, 0.01, "Simulation · CC-CV checked vs P28A DS (5.6 A: 54.7 vs 53 min) · window 8.4 A ≤ 45 °C, else 2.8 A · 10.7 W/K", fontsize=6.5, color="#5b6478")
f.tight_layout(rect=(0, 0.04, 1, 1)); f.savefig(os.path.join(OUT, "s10_charge_vs_coolant.png"), dpi=DPI); plt.close(f)

f = fig(); ax = f.add_subplot(111)
lo = [lv[o]["1C"]["cycles_lo"] for o in offs]; hi = [lv[o]["1C"]["cycles_hi"] for o in offs]
ax.fill_between(x, lo, hi, color=LBLUE, alpha=0.55, label="Ea 0.33–0.83 eV band")
ax.plot(x, lo, color=NAVY, lw=1.6); ax.plot(x, hi, color=NAVY, lw=1.6)
ax.plot(x, [lv[o]["1C"]["cycles_nom"] for o in offs], "-o", color=ORANGE, lw=2.2, ms=4, label="nominal, Ea 0.38 eV (Waldmann 2014)")
rb25 = D["designs"]["R-B"]["25C_1C"]
ax.axhspan(rb25["cycles_lo"], rb25["cycles_hi"], color=GREEN, alpha=0.10); ax.text(0.1, rb25["cycles_hi"] - 25, f"25 °C day: {rb25['cycles_nom']:.0f} ({rb25['cycles_lo']:.0f}–{rb25['cycles_hi']:.0f})", fontsize=8.5, color=GREEN)
ax.axhline(500, color=RED, ls="--", lw=1); ax.text(4.3, 470, "data sheet: 500 at 23 °C", fontsize=8, color=RED)
ax.axvline(5, color="#5b6478", ls=":", lw=1)
ax.set_xlim(-0.3, 7.3); ax.set_ylim(0, 540)
ax.set_xlabel("coolant above ambient, °C"); ax.set_ylabel("cycles to 80 % capacity")
ax.set_title("R-B life on a 40 °C duty cycle (mission + recharge)", fontsize=10.5)
ax.legend(fontsize=8, loc="center right", frameon=False)
f.text(0.01, 0.01, "Simulation · Arrhenius on hottest cell, no credit < 25 °C · Waldmann 2014, Wang 2011, Cloos 2024 · planning band", fontsize=6.5, color="#5b6478")
f.tight_layout(rect=(0, 0.04, 1, 1)); f.savefig(os.path.join(OUT, "s10_life_vs_coolant.png"), dpi=DPI); plt.close(f)
print("wrote deck/figures/s10_charge_vs_coolant.png, s10_life_vs_coolant.png")
