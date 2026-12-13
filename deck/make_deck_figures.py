#!/usr/bin/env python3
"""Regenerate the data figures of the submission deck from the engine and the committed results.

    python3 deck/make_deck_figures.py            # -> deck/figures/*.png (bench-calibrated, calib.json)

Each figure replaces one picture in "deck/Arthav_BESS TWIN_NIT Raipur.pptx" (deck/update_deck.py inserts them at the
same size and position). Simulation results only; the calibration in force is printed on every figure's source line.
Needs matplotlib and Pillow.
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import bess_platform as bp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

OUT = os.path.join(ROOT, "deck", "figures"); os.makedirs(OUT, exist_ok=True)
L = lambda f: json.load(open(os.path.join(ROOT, f)))
DPI = 150
NAVY, BLUE, LBLUE, TEAL, ORANGE, LORANGE, GOLD, RED, GREEN = "#1f3b6e", "#2e9fd6", "#8ecae6", "#0e9aa7", "#e07b2a", "#f0b183", "#b8860b", "#d0312d", "#1e8a4c"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#a9b4c8", "axes.labelcolor": "#1b2437", "xtick.color": "#5b6478",
                     "ytick.color": "#5b6478", "axes.grid": True, "grid.color": "#e6e8f2", "grid.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white", "axes.titleweight": "bold", "axes.titlesize": 13})

def fig(w_px, h_px): return plt.figure(figsize=(w_px / DPI, h_px / DPI), dpi=DPI)
def save(f, name): f.savefig(os.path.join(OUT, name), dpi=DPI); plt.close(f); print("wrote deck/figures/" + name)

REC = L("results_recommended.json")
CFG = dict(bp.REFERENCE); CFG.update({n: d["config"] for n, d in REC["designs"].items()})
RB = CFG["R-B 4S5P low-loss"]
def run(cfg, amb, eol=False, k=1.0, trace=True):
    d = bp.build(cfg); return bp.sim(d, bp.mission_profile(d["mission"], k), amb, trace=trace, eol=eol)

# 1  slide 10: hot-cell temperature over the mission (R-B vs baseline, 25 and 40 C)
f = fig(1054, 578); ax = f.add_subplot(111)
for cfg, amb, col, lab in ((RB, 25, LBLUE, "R-B, 25 °C"), (RB, 40, BLUE, "R-B, 40 °C"),
                           (CFG["Baseline"], 25, LORANGE, "Baseline, 25 °C (stops at 60 °C)"), (CFG["Baseline"], 40, ORANGE, "Baseline, 40 °C (stops at 60 °C)")):
    c = run(cfg, amb)["curve"]; ax.plot([p[0] for p in c], [p[1] for p in c], color=col, lw=2, label=lab)
ax.axhline(60, color=RED, ls="--", lw=1.2); ax.axhline(57, color=GOLD, ls=":", lw=1.2)
ax.text(770, 60.4, "60 °C cell limit", color=RED, ha="right", fontsize=10); ax.text(770, 57.4, "57 °C (3 K margin)", color=GOLD, ha="right", fontsize=10)
ax.set(title="Hot-cell temperature over the burst mission", xlabel="time, s", ylabel="hottest cell, °C", ylim=(22, 63))
ax.legend(ncol=2, frameon=False, fontsize=9.5, loc="lower right"); f.tight_layout(); save(f, "s10_hotcell.png")

# 2  slide 10: peak vs ambient for five designs (capped at 60)
f = fig(1054, 578); ax = f.add_subplot(111)
amb = [20 + 1.5 * i for i in range(21)]
for name, lab, col, lw in (("Baseline", "Baseline", ORANGE, 1.6), ("Option 1", "Option 1", GOLD, 1.6), ("Option 2", "Option 2", TEAL, 1.6),
                           ("Ablation 2a", "Earlier 4S4P pick", NAVY, 1.6), ("R-B 4S5P low-loss", "R-B", BLUE, 2.8)):
    ys = [min(run(CFG[name], a, trace=False)["Thot_max"], 60.0) for a in amb]
    ax.plot(amb, ys, color=col, lw=lw, label=lab, marker="o" if lab == "R-B" else None, ms=4)
ax.axhline(60, color=RED, ls="--", lw=1.2); ax.axhline(57, color=GOLD, ls=":", lw=1.2); ax.axvline(40, color="#555b6e", ls="--", lw=1)
ax.text(40.4, 37.5, "40 °C design day", color="#555b6e", fontsize=10)
ax.set(title="Which design survives how much heat (60 = hits the limit)", xlabel="ambient, °C", ylabel="peak hottest cell, °C (capped at 60)")
ax.legend(frameon=False, fontsize=9.5, loc="upper left"); f.tight_layout(); save(f, "s10_peak_vs_ambient.png")

# 3  slide 10: R-B derating at four ambients
f = fig(1054, 544); ax = f.add_subplot(111)
ks = [0.40 + 0.05 * i for i in range(13)]
for a, col in ((25, GREEN), (40, "#4a7fc1"), (45, GOLD), (49, RED)):
    ax.plot([k * 100 for k in ks], [min(run(RB, a, k=k, trace=False)["Thot_max"], 60.0) for k in ks], color=col, lw=2, label=f"{a} °C")
ax.axhline(60, color=RED, ls="--", lw=1.2); ax.axhline(57, color=GOLD, ls=":", lw=1.2)
ax.set(title="R-B derating: how much power each ambient allows", xlabel="mission power, % of full", ylabel="peak hottest cell, °C")
ax.legend(title="ambient", ncol=4, frameon=False, fontsize=9.5, loc="lower right"); f.tight_layout(); save(f, "s10_derate.png")

# 4  slide 10: module voltage, new vs end of life, 25 C
f = fig(1054, 510); ax = f.add_subplot(111)
for eol, col in ((False, "#4a7fc1"), (True, TEAL)):
    r = run(RB, 25, eol=eol); c = r["curve"]
    lab = f"R-B, 25 °C, {'end of life (80 % cap, 1.5× R)' if eol else 'new'}: {r['t']:.0f} s, {r['Wh']:.0f} Wh"
    ax.plot([p[0] for p in c], [p[2] for p in c], color=col, lw=1.6, label=lab)
ax.axhline(10, color=RED, ls="--", lw=1.2); ax.text(5, 10.15, "4 × 2.5 V cut-off", color=RED, fontsize=10)
ax.set(title="Voltage sag in each 140 A burst, new vs end of life", xlabel="time, s", ylabel="module voltage, V")
ax.legend(frameon=False, fontsize=9.5, loc="upper right"); f.tight_layout(); save(f, "s10_voltage.png")

# 5  slide 19: 40 C mission at the 3D FEM's cooling values (cooling_bounds_study)
cb = L("results_cooling_bounds.json")
f = fig(1408, 594); ax = f.add_subplot(111); ax.grid(False)
labs, vals, cols, notes = [], [], [], []
for key, lab in (("twin", "Twin, 12.5 W/K"), ("FEM low", "FEM low, 8.0 W/K"), ("FEM high", "FEM high, 10.7 W/K")):
    r = cb["cases"][key]; pk = r["Thot"]
    lv = "FAIL" if pk >= 60 else ("MARGINAL" if 60 - pk < 3 else "PASS")
    labs.append(lab); vals.append(pk); cols.append({"PASS": GREEN, "MARGINAL": "#d79a1e", "FAIL": "#d63b3f"}[lv])
    k3 = r["current_scale_for_3K"]
    notes.append(f"{pk:.1f} °C · {lv}, runs {r['t']:.0f} s\n" + ("3 K margin at full current" if k3 >= 0.9995 else f"3 K margin needs {k3 * 100:.0f} % current"))
y = range(len(labs))[::-1]
ax.barh(list(y), [v - 40 for v in vals], left=40, color=cols, height=0.55)
for yi, v, n in zip(y, vals, notes): ax.text(max(v, 60) + 0.6, yi, n, va="center", fontsize=10.5, color="#1b2437")
ax.axvline(57, color="#d79a1e", ls="--", lw=1.2); ax.axvline(60, color="#d63b3f", lw=2)
ax.text(56.8, -0.65, "57 °C (3 K headroom)", color="#b8860b", ha="right", fontsize=10); ax.text(60.3, -0.65, "60 °C ceiling", color="#d63b3f", fontsize=10)
ax.set_yticks(list(y)); ax.set_yticklabels(labs); ax.set_xlim(40, 74); ax.set_ylim(-1, 2.6)
ax.set_xlabel("Hottest cell, 40 °C day, full mission (°C) · bench-calibrated cell")
for s in ("left", "bottom"): ax.spines[s].set_color("#1b2437")
f.tight_layout(); save(f, "s19_fem_bounds.png")

# 6  slide 20: which bench test first (mutual information, committed results_test_value_RB.json)
tv = L("results_test_value_RB.json")["tests"]
f = fig(1170, 519); ax = f.add_axes([0.25, 0.06, 0.25, 0.78]); ax.grid(False)
names = {"Radiator / coolant-loop test": "Radiator / coolant-loop test", "Cold-plate conductance test": "Cold-plate conductance test"}
tv = sorted(tv, key=lambda t: -t["share"])
ys = list(range(len(tv)))[::-1]
ax.barh(ys, [t["share"] * 100 for t in tv], color="#0b3c7d", height=0.45)
for yi, t in zip(ys, tv): ax.text(t["share"] * 100 + 0.3, yi, f"{t['share'] * 100:.1f}", va="center", fontsize=9.5)
ax.set_yticks(ys); ax.set_yticklabels([names.get(t["test"], t["test"]) for t in tv], fontsize=8.5)
ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.set_xlim(0, max(t["share"] for t in tv) * 100 * 1.25)
f.text(0.02, 0.92, "% of hot-day verdict uncertainty removed (1,000 draws)", fontsize=9.5)
top2 = tv[:2]; t4 = next((t for t in tv if t["test"].startswith("T4")), None)
txt = ("Question no tool asks: which single test most\nchanges our design decision?\n\n"
       f"Answer: test the cooling loop first. Cold-plate and\nradiator tests each settle about {top2[1]['share']*100:.0f}–{top2[0]['share']*100:.0f} % of the\n"
       f"3 °C-margin verdict, about {top2[1]['share'] / t4['share']:.0f}× the cell pulse test ({t4['share']*100:.0f} %).\n\n"
       "The cell tests T1–T7 are done (bench, Dec 2026);\nthe cooling tests are next (W1–W2).\n\n"
       "Mutual information (how much a test reduces\ndoubt) over 1,000 Monte Carlo draws, bench-\ncalibrated cell values; test costs are ASM.")
f.text(0.585, 0.95, txt, fontsize=8.3, va="top", color="#1b2437", linespacing=1.35)
save(f, "s20_test_value.png")

# 7  slide 18: equal-budget AI comparison (grid vs active learning), R-B
ai = L("results_ai_RB.json")["ai_copilot"]["R-B 4S5P low-loss"]; base = L("results_ai_baseline.json")["designs"]["R-B 4S5P low-loss"]
sp = bp.AI_SPACE; n = 21
gx = [sp["cool_scale"][0] + i / (n - 1) * (sp["cool_scale"][1] - sp["cool_scale"][0]) for i in range(n)]
gy = [sp["sink_offset_liquid"][0] + j / (n - 1) * (sp["sink_offset_liquid"][1] - sp["sink_offset_liquid"][0]) for j in range(n)]
truth = {(i, j): bp.ai_t40(RB, gx[i], gy[j]) for i in range(n) for j in range(n)}
f = fig(1640, 780); axs = f.subplots(1, 2, sharey=True)
fx = base["fixed_3x7"]; al = base["active_learning_21"]
for ax, m, title in ((axs[0], fx, "Even grid: 3 × 7 = 21 runs"), (axs[1], al, "Active learning: 5 + 16 = 21 runs")):
    ax.grid(False)
    for (i, j), t in truth.items(): ax.scatter(gx[i], gy[j], marker="s", s=22, color="#bfe6c6" if t <= 57.0 else "#f4c2c8", linewidths=0)
    if m is fx:
        tr = [(a, b) for a in (0.5, 1.25, 2.0) for b in [2 + k * 13 / 6 for k in range(7)]]
        ax.scatter([p[0] for p in tr], [p[1] for p in tr], marker="s", s=40, color="#1f4a86", zorder=3)
    else:
        ax.scatter([s["x"][0] for s in ai["samples"]], [s["x"][1] for s in ai["samples"]], marker="o", s=40, color="#1f4a86", zorder=3)
    for dz in m.get("disagreements", []):
        ax.scatter(dz["cool_scale"], dz["coolant_offset_K"], marker="x", s=110, color="#c8102e", linewidths=2.5, zorder=4)
    ax.set_title(f"{title}\n{m['agree']}/441 correct · false pass {m['false_passes']} · false fail {m['false_fails']}", fontsize=11.5, fontweight="normal")
    ax.set_xlabel("cold-plate conductance multiplier")
axs[0].set_ylabel("coolant above ambient (°C)")
f.legend(handles=[Patch(color="#bfe6c6", label="physics: meets 57 °C target"), Patch(color="#f4c2c8", label="physics: misses it"),
                  Line2D([], [], marker="s", ls="", color="#1f4a86", label="training run"), Line2D([], [], marker="x", ls="", color="#c8102e", mew=2.5, ms=10, label="wrong call")],
         loc="lower center", ncol=4, frameon=False, fontsize=10)
f.tight_layout(rect=(0, 0.08, 1, 1)); save(f, "s18_equal_budget.png")

# 8  slide 18: learned GP map with the 57 C line, the 16 picks and R-B as assumed
cop = bp.ai_copilot(RB)
g = cop["grid"]; mp = cop["map"]
import numpy as np
Z = np.zeros((g, g))
for u0, u1, m_, s_ in mp: Z[round(u1 * (g - 1)), round(u0 * (g - 1))] = m_
f = fig(1088, 1000); ax = f.add_subplot(111); ax.grid(False)
ext = (sp["cool_scale"][0], sp["cool_scale"][1], sp["sink_offset_liquid"][0], sp["sink_offset_liquid"][1])
im = ax.imshow(Z, origin="lower", extent=ext, aspect="auto", cmap="inferno")
ax.contour(np.linspace(ext[0], ext[1], g), np.linspace(ext[2], ext[3], g), Z, levels=[57.0], colors="white", linewidths=2.2)
st = cop["samples"]
ax.scatter([s["x"][0] for s in st[:5]], [s["x"][1] for s in st[:5]], s=45, color="#9ad1ff", edgecolor="k", zorder=3, label="5 starting runs")
for k, h in enumerate(cop["history"], 1):
    ax.scatter(h["x"][0], h["x"][1], s=60, color="#ff5fa2", edgecolor="k", zorder=4)
    ax.text(h["x"][0] + 0.03, h["x"][1] + 0.18, str(k), color="white", fontsize=8.5, zorder=5)
ax.scatter([1.0], [5.0], marker="D", s=80, color="#7fffd4", edgecolor="k", zorder=5, label="R-B as assumed (×1.00, +5 °C)")
cb_ = f.colorbar(im, ax=ax, fraction=0.045); cb_.set_label("predicted 40 °C peak, °C")
ax.set(xlabel="cold-plate conductance multiplier", ylabel="coolant above ambient, °C",
       title=f"Learned map (white = 57 °C target line) · max offset at ×1.00: {cop['max_sink_offset_at_nominal_cooling']:.2f} °C")
ax.title.set_fontsize(10.5); ax.legend(loc="upper left", fontsize=8.5, framealpha=0.85)
f.tight_layout(); save(f, "s18_gp_map.png")

# 9  slide 18: record-day verdicts by city
cl = L("results_climate_RB.json")["rows"]
f = fig(1525, 1386); ax = f.add_subplot(111)
colv = {"PASS": GREEN, "MARGINAL": "#e0a100", "FAIL": RED}
for r in cl:
    if r["scenario"] != "record": continue
    ax.scatter(r["lon"], r["lat"], s=90, color=colv[r["level"]], edgecolor="k", zorder=3)
    ax.text(r["lon"] + 0.35, r["lat"] + 0.15, f"{r['city']} {r['T_amb']:.1f}°", fontsize=9)
ax.set(xlim=(68, 96), ylim=(8, 31), xlabel="longitude, °E", ylabel="latitude, °N", title="All-time record day: R-B verdict by city (placed by latitude and longitude)")
ax.title.set_fontsize(11)
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=colv[k], mec="k", ms=9, label=t) for k, t in
                   (("PASS", "PASS: ≤ 57 °C at full current"), ("MARGINAL", "MARGINAL: under 60 °C at full current"), ("FAIL", "FAIL: reaches 60 °C at full current"))],
          loc="lower left", fontsize=9, framealpha=0.9)
f.tight_layout(); save(f, "s18_india_record.png")


# 11 slide 10: cell spread, 20,000 draws (worst parallel cell vs mean, R-B)
d0 = bp.build(RB); c0 = d0["cell"]
g_ = bp.gauss_factory(bp.mulberry32(1)); worst = []
for _ in range(bp.MC_N):
    cond = [1.0 / (c0["R25"] * (1 + bp.P["cell_sigma"] * g_()) + d0["ric"] * (1 + bp.P["branch_sigma"] * g_())) for _ in range(5)]
    worst.append(max(cond) / (sum(cond) / 5))
f = fig(1054, 510); ax = f.add_subplot(111)
ax.hist(worst, bins=60, color="#4a7fc1", alpha=0.85)
p95 = sorted(worst)[int(0.95 * len(worst))]
ax.axvline(p95, color=RED, ls="--"); ax.text(p95 + 0.004, ax.get_ylim()[1] * 0.85, f"p95 = {p95:.3f}\nworst branch {140 / 5 * p95:.1f} A", color=RED, fontsize=9.5)
ax.set(title=f"Cell-to-cell spread: {bp.MC_N:,} Monte Carlo draws", xlabel="worst parallel cell current ÷ mean (5 in parallel, 8 % cell + 15 % busbar spread)", ylabel="draws")
f.tight_layout(); save(f, "s10_spread.png")

# 12 slide 15: peak vs coolant offset (new full run, new first 480 s, aged full run)
offs = [2, 3, 4, 5, 6, 7, 7.5, 8, 9, 10, 12, 15]
def pk(off, eol=False, tl=7200.0):
    def f_():
        d = bp.build(RB); return min(bp.sim(d, bp.mission_profile(d["mission"]), 40.0, eol=eol, t_limit=tl)["Thot_max"], 60.0)
    return bp.with_coolant_offset(off, f_)
f = fig(1800, 900); ax = f.add_subplot(111)
for lab, kw, col, ls, mk in (("New cells, full run to cutoff", {}, "#0b5fa5", "-", "o"), ("New cells, first 480 s", dict(tl=480.0), "#26a08b", "-", "o"),
                             ("Aged cells (80 % capacity, 1.5× R), full run", dict(eol=True), "#c0641a", "--", "s")):
    ax.plot(offs, [pk(o, **kw) for o in offs], color=col, ls=ls, marker=mk, lw=2.2, label=lab)
dec = L("results_decision.json")["assumption_crossing_RB_40C"]
for key, col in (("new_endurance", "#0b5fa5"), ("new_task", "#26a08b"), ("eol_endurance", "#c0641a")):
    x = dec[key]["crossings"][0]; ax.axvline(x, color=col, ls=":", lw=1.3); ax.text(x + 0.08, 50.6, f"{x:.2f}", color=col, fontsize=10)
ax.axvline(5, color="#555", ls=":", lw=1.2); ax.text(5.08, 50.0, "model assumes 5 °C", color="#333", fontsize=10)
ax.axhline(60, color="#c0392b", lw=1.6); ax.axhline(57, color="#d4a017", lw=1.6)
ax.text(15, 60.2, "60 °C screening ceiling", color="#c0392b", ha="right", fontsize=10); ax.text(15, 57.2, "57 °C: ceiling minus 3 °C headroom", color="#8a6d00", ha="right", fontsize=10)
ax.set(xlabel="Coolant return above ambient (K) - the one number we have not measured", ylabel="Simulated hottest-cell peak (°C)", ylim=(49.5, 61.2),
       title="R-B on a 40 °C day (bench-calibrated cell): simulated peak against coolant offset")
ax.title.set_fontweight("normal"); ax.legend(loc="lower right", fontsize=10.5)
f.tight_layout(); save(f, "s15_offset.png")

# 13 slide 14: Monte Carlo histogram data for the native chart (300 draws, seed 7, bench-calibrated ranges)
bp.uncertainty(RB, keep_draws=True)
pk_ = [min(x["T40"], 60.0) for x in bp._UQ_DRAWS]
import math as _m
lo = _m.floor(min(pk_) * 2) / 2
cats = [f"{lo + 0.5 * i:.1f}" for i in range(int((60.0 - lo) / 0.5) + 1)]
cnt = [0] * len(cats)
for v in pk_: cnt[min(int((v - lo) / 0.5), len(cats) - 1)] += 1
json.dump(dict(cats=cats, counts=cnt, n=len(pk_), note="hot-day peak of R-B, 300 draws (seed 7), capped at 60 = hit the ceiling"), open(os.path.join(OUT, "s14_mc_hist.json"), "w"))
print("wrote deck/figures/s14_mc_hist.json", sum(cnt), "draws,", cnt[-1], "at 60")

# 14 slide 8: the cost-mass scatter keeps its dots (cost and mass do not depend on the calibration); only the note changes
from PIL import Image, ImageDraw, ImageFont
src = os.path.join(ROOT, "deck", "figures", "orig", "s8_59.png")
if os.path.exists(src):
    im = Image.open(src).convert("RGB"); dr = ImageDraw.Draw(im)
    lato = "/usr/share/fonts/truetype/lato/Lato-Regular.ttf"
    fnt = ImageFont.truetype(lato if os.path.exists(lato) else "/usr/share/fonts/opentype/inter/Inter-Regular.otf", 21)
    dr.rounded_rectangle([150, 18, 690, 155], radius=16, fill="#fff8dc", outline="#d4a017", width=2)
    for k, line in enumerate(("Each dot = one design. Down-left = cheaper,", "lighter. Grey: hard failure or over budget.",
                              "Coloured: no hard failure (7). At 10.7 W/K 3 meet", "every target (all Cu-Ni); only R-B with no warning.")):
        dr.text((165, 30 + k * 30), line, font=fnt, fill="#1b2a4a")
    # legend: same dot colours, labels say which warning (C4, BMS heat) separates the two coloured groups
    fl = ImageFont.truetype(lato if os.path.exists(lato) else "/usr/share/fonts/opentype/inter/Inter-Regular.otf", 18)
    dr.rectangle([150, 712, im.width - 1, 750], fill="white")
    items = (("#c8c8c3", "Hard failure or over budget (633)"), ("#b8860c", "No hard failure, BMS warning (4)"), ("#228b57", "No hard failure, no BMS warning (3)"))
    x = (im.width - (sum(18 + dr.textlength(t, font=fl) + 28 for _, t in items) - 28)) / 2
    for col, t in items:
        dr.ellipse([x, 724, x + 14, 738], fill=col); dr.text((x + 20, 731), t, font=fl, fill="#3a4256", anchor="lm"); x += 18 + dr.textlength(t, font=fl) + 28
    im.save(os.path.join(OUT, "s8_scatter.png")); print("wrote deck/figures/s8_scatter.png")

# 15 slide 20: risk matrix, right-hand list rewritten (matrix unchanged)
src = os.path.join(ROOT, "deck", "figures", "orig", "s20_15.png")
if os.path.exists(src):
    im = Image.open(src).convert("RGB"); dr = ImageDraw.Draw(im)
    bold = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"; reg = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
    FB_, FR_ = ImageFont.truetype(bold, 16), ImageFont.truetype(reg, 16)
    dr.rectangle([508, 8, 926, 400], fill="white")
    items = (("R1", "Aged hot-day margin 2.2 °C, provisional", "→ T2 with paste; radiator test first"),
             ("R2", "Coolant > 7.4 °C (new) / > 4.0 °C (aged)", "→ derate the burst (AI map)"),
             ("R3", "Model assumptions wrong", "→ tags, MARGINAL band; cell calibrated"),
             ("R4", "BMS path 14.7 W vs 15 W", "→ FET-drop check; sink FETs to plate"),
             ("R5", "Mass 1.43 kg vs 1.5 kg", "→ weigh a mock-up early"),
             ("R6", "Users don't adopt", "→ free tier; interviews first"))
    y = 12
    for rid, head, act in items:
        dr.text((515, y), rid, font=FB_, fill="#c62828"); dr.text((545, y), head, font=FB_, fill="#0b2a5b"); y += 22
        dr.text((515, y), act, font=FR_, fill="#1b2437"); y += 36
    im.save(os.path.join(OUT, "s20_risk.png")); print("wrote deck/figures/s20_risk.png")


# 16 slide 20: three products from one engine (reuse_study.py), as a strip
RU = L("results_reuse.json"); SR = L("results_search.json")["search"]
def card(key, icon, space):
    r = RU[key]; pk = r["pick"]; RQ = r["REQ"]
    nP, nC = (SR["n_no_fail"], SR["n_no_fail_no_warn"]) if key == "drone" else (r["n_pass"], r["n_clean"])
    n = 640 if key == "drone" else r["n"]
    fails = (sorted(SR["fail_count"].items(), key=lambda kv: -kv[1]) if key == "drone" else [tuple(x) for x in r["top_fails"]])[:4]
    kwh = pk["Wh25"] / 1000; mins = pk["t25"] / 60
    return f"""<div class=c><div class=h><span class=i>{icon}</span><b>{r['name']}</b><br><i>{r['NS']}S · {r['why']}</i></div>
<table><tr><th>Energy ≥</th><th>Run ≥</th><th>Mass ≤</th><th>Cost ≤</th><th>Size ≤</th></tr>
<tr><td>{RQ['R5_Wh']/1000:.2f} kWh</td><td>{RQ['R5_s']/60:.0f} min</td><td>{RQ['R6_kg']:g} kg</td><td>₹{RQ['R7_inr']:,.0f}</td><td>{RQ['R12_L']:g} L</td></tr></table>
<div class=b>SEARCH, {space}</div><div class=k><span><b>{n}</b>designs</span><span><b>{nP}</b>pass</span><span><b>{nC}</b>no WARN, MARGINAL</span></div>
<div class=b>BEST DESIGN IT FOUND</div><div class=l>{pk['label']}</div>
<table><tr><th>Mission</th><th>40 °C peak</th><th>Mass</th><th>Cost</th><th>Size</th></tr>
<tr><td>{kwh:.2f} kWh, {mins:.0f} min</td><td>{pk['T40']:.1f} °C</td><td>{pk['mass_g']/1000:.2f} kg</td><td>₹{pk['inr']:,}</td><td>{pk.get('L', pk.get('vol', 0)):.1f} L</td></tr></table>
<div class=f>Top reasons designs fail: {', '.join(f'{k} ({v})' for k, v in fails)}. Pick has no FAIL or WARN.</div></div>"""
D = RU["drone"]["pick"]
html = f"""<html><head><style>body{{margin:0;font-family:Inter,Lato,sans-serif;background:#fff;width:1800px}}
.w{{display:flex;gap:14px;padding:6px}} .c{{flex:1;border:1px solid #c9d6ee;border-radius:6px;padding:6px 8px;font-size:9.5px;color:#1b2437;background:#f7faff}}
.h{{font-size:10.5px;margin-bottom:4px}} .h i{{color:#5b6478;font-size:8.5px}} .i{{display:inline-block;background:#0b3c7d;color:#fff;border-radius:50%;width:22px;height:22px;text-align:center;line-height:22px;margin-right:6px}}
table{{width:100%;border-collapse:collapse;margin:3px 0}} th{{background:#0b3c7d;color:#fff;font-size:8.5px;padding:2px}} td{{text-align:center;border:1px solid #c9d6ee;font-size:8.5px;padding:2px;background:#fff}}
.b{{background:#0b5fc4;color:#fff;text-align:center;font-weight:700;font-size:10px;padding:2px;margin-top:4px;border-radius:3px}}
.k{{display:flex;justify-content:space-around;text-align:center;font-size:8px;color:#5b6478}} .k b{{display:block;font-size:15px;color:#0b5fc4}}
.l{{font-weight:700;font-size:8.5px;margin-top:3px}} .f{{font-size:8.5px;margin-top:2px}}
.n{{margin:0 6px;border:1px solid #2e6fd6;background:#eef4ff;color:#0b5fc4;font-size:9px;padding:3px 6px}} .s{{margin:2px 6px;font-size:8px;color:#5b6478;font-style:italic}}</style></head><body>
<div class=w>{card('drone','✈','FULL 640 SPACE (bess_platform.py --search)')}{card('scooter','⚡','REDUCED SPACE (reuse_study.py)')}{card('backup','⌂','REDUCED SPACE (reuse_study.py)')}</div>
<div class=n>Same code, different answer (bench-calibrated cell): the drone module peaks at {D['T40']:.1f} °C with liquid cold plates at 5P; the scooter pack at {RU['scooter']['pick']['T40']:.1f} °C with {RU['scooter']['pick']['label'].split(', ')[-1]} at {RU['scooter']['pick']['cfg']['NP']}P; the backup module at {RU['backup']['pick']['T40']:.1f} °C with {RU['backup']['pick']['label'].split(', ')[-1]} at {RU['backup']['pick']['cfg']['NP']}P. Only the configuration changed. Try it live: Studio → product switcher.</div>
<div class=s>Honest limits: scooter and backup missions and limits are illustrative assumptions (ASM), not customer specs. Drone = full 640-design search; scooter and backup = reduced spaces of {RU['scooter']['n']} and {RU['backup']['n']} designs (reuse_study.py).</div></body></html>"""
_ph = os.path.join(tempfile.gettempdir(), "bess_products.html"); open(_ph, "w").write(html)

# 17 slides 14 and 19: real screenshots of the bench-calibrated Studio and checker (Playwright + Chrome)
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        kw = dict(args=["--no-sandbox"])
        if os.path.exists("/usr/bin/google-chrome"): kw["executable_path"] = "/usr/bin/google-chrome"
        b = pw.chromium.launch(**kw)
        pg = b.new_page(viewport={"width": 1800, "height": 400}); pg.goto("file://" + _ph)
        pg.wait_for_timeout(300); pg.screenshot(path=os.path.join(OUT, "s20_products.png"), clip=dict(x=0, y=0, width=1800, height=377))
        pg = b.new_page(viewport={"width": 1794, "height": 1008}); pg.goto("file://" + os.path.join(ROOT, "bess_studio.html"))
        pg.wait_for_function("document.querySelector('#herofind .hfbig') && document.querySelector('#deccard .dcv')", timeout=120000); pg.wait_for_timeout(4000)
        pg.screenshot(path=os.path.join(OUT, "s14_studio.jpg"), type="jpeg", quality=85)
        pg = b.new_page(viewport={"width": 1800, "height": 874}); pg.goto("file://" + os.path.join(ROOT, "bess_dashboard.html") + "#check")
        pg.wait_for_timeout(6000); pg.screenshot(path=os.path.join(OUT, "s19_checker.jpg"), type="jpeg", quality=85)
        b.close()
    print("wrote deck/figures/s20_products.png, s14_studio.jpg, s19_checker.jpg")
except Exception as e:
    print("screenshots skipped:", e)

# 10 slide 7: the engine's own print-out for R-B (terminal style)
import tempfile
with tempfile.TemporaryDirectory() as td:   # --out/--tables to a temporary folder: never overwrite the committed results
    txt = subprocess.run([sys.executable, "bess_platform.py", "--config", "configs/recommended.json", "--out", os.path.join(td, "r.json"),
                          "--tables", os.path.join(td, "t.md")], capture_output=True, text=True, cwd=ROOT).stdout
from PIL import Image, ImageDraw, ImageFont
lines = txt.splitlines()
i0 = next(i for i, s in enumerate(lines) if s.startswith("design"))
tab = lines[i0:i0 + 5]
j0 = next(i for i, s in enumerate(lines) if s.startswith("R-B 4S5P low-loss:"))
blk = [lines[j0]] + [s for s in lines[j0 + 1:j0 + 17] if s.startswith("  ")]
W, H = 1945, 780; im_ = Image.new("RGB", (W, H), "#0f1629"); dr = ImageDraw.Draw(im_)
mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"; F = ImageFont.truetype(mono, 21); FB = ImageFont.truetype(mono.replace(".ttf", "-Bold.ttf"), 21)
dr.rectangle([0, 0, W, 46], fill="#1c2540")
for k, c in enumerate(("#ff5f57", "#febc2e", "#28c840")): dr.ellipse([18 + k * 28, 14, 36 + k * 28, 32], fill=c)
dr.text((118, 12), "~/BESS-Twin — engine on the candidate designs (engine v3.2, bench-calibrated calib.json, rerun 12 Dec 2026)", font=F, fill="#c9d1e4")
y0 = 62; lh = 30
dr.text((30, y0), "$ python3 bess_platform.py --config configs/recommended.json", font=FB, fill="#7cc4ff"); y0 += lh
for s in tab:
    dr.text((30, y0), s[:150], font=F, fill="#ffd866" if s.startswith("R-B") else "#e6e9f2"); y0 += lh
y0 += lh // 2
for s in blk:
    if s.startswith("R-B"): dr.text((30, y0), s[:150], font=F, fill="#ffd866"); y0 += lh; continue
    x = 30; parts = s.split()
    for v in ("PASS", "MARGINAL", "WARN", "FAIL"):
        if f" {v} " in s:
            pre, post = s.split(f" {v} ", 1)
            dr.text((x, y0), pre + " ", font=F, fill="#e6e9f2"); x += dr.textlength(pre + " ", font=F)
            dr.text((x, y0), v, font=FB, fill={"PASS": "#4ade80", "MARGINAL": "#ffb020", "WARN": "#ffb020", "FAIL": "#ff5f57"}[v]); x += dr.textlength(v + " ", font=FB)
            dr.text((x, y0), post.lstrip()[:120], font=F, fill="#e6e9f2"); break
    else: dr.text((x, y0), s[:150], font=F, fill="#e6e9f2")
    y0 += lh
    if y0 > H - 20: break
im_.save(os.path.join(OUT, "s7_engine_print.png")); print("wrote deck/figures/s7_engine_print.png")
print("calibration in force:", bp.CALIB_SOURCE)

# keep the exported PDF under the 5 MB submission limit: flat-colour figures quantised to 256 colours (no visible change)
from PIL import Image as _I
for _f in sorted(os.listdir(OUT)):
    if _f.endswith(".png"):
        _p = os.path.join(OUT, _f); _I.open(_p).convert("RGB").quantize(colors=256, method=_I.Quantize.FASTOCTREE).save(_p, optimize=True)
print("quantised the PNG figures")

# 18 slide 19: passport card, values from bp.passport() (the QR encodes only the configuration, so it is unchanged)
src = os.path.join(ROOT, "deck", "figures", "orig", "s19_72.png")
if os.path.exists(src):
    from PIL import Image as _I2, ImageDraw as _D2, ImageFont as _F2
    pp = bp.passport(REC["designs"]["R-B 4S5P low-loss"]["config"]); bd, bdd, v = pp["BDS"], pp["BDD_baseline"], pp["verification"]
    im = _I2.open(src).convert("RGB"); dr = _D2.Draw(im); bg = im.getpixel((700, 470))
    fr = _F2.truetype("/usr/share/fonts/opentype/inter/Inter-Regular.otf", 29); fb = _F2.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 27)
    fr2 = _F2.truetype("/usr/share/fonts/opentype/inter/Inter-Regular.otf", 27)
    for y, txt in ((446, f"{bd['rated_capacity_Ah']:.1f} Ah"), (494, f"{bd['nominal_energy_Wh']:.1f} Wh"), (642, f"{bd['max_continuous_A_25C']:.0f} A"),
                   (888, f"{bdd['mission_Wh_25C_new']:.1f} Wh"), (938, f"{bdd['mission_Wh_25C_end_of_life']:.1f} Wh"),
                   (988, f"{bdd['hot_cell_peak_25C']:.1f} / {bdd['hot_cell_peak_40C']:.1f} °C")):
        dr.rectangle([600, y - 22, 975, y + 22], fill=bg); dr.text((968, y), txt, font=fr, fill="#e8eef8", anchor="rm")
    dr.rectangle([1000, 620, 1440, 750], fill=bg)
    dr.text((1005, 645), "Checks:", font=fb, fill="#e8eef8", anchor="lm"); x = 1005 + dr.textlength("Checks: ", font=fb)
    dr.text((x, 645), f"{v['PASS']} PASS · {v['MARGINAL']} MARGINAL", font=fr2, fill="#e8eef8", anchor="lm")
    dr.text((1005, 685), f"· {v['WARN']} WARN · {v['FAIL']} FAIL", font=fr2, fill="#e8eef8", anchor="lm")
    dr.text((1005, 725), "bench-calibrated (calib.json)", font=fr2, fill="#8fd3b0", anchor="lm")
    im.quantize(colors=256, method=_I2.Quantize.FASTOCTREE).save(os.path.join(OUT, "s19_passport.png"), optimize=True); print("wrote deck/figures/s19_passport.png")

# 19 slide 1: cover 3D snapshot, Quick Checker hero (bess_dashboard.html), bench-calibrated, frozen at the 40 C peak
#    (prefers-reduced-motion makes the page draw the hottest frame of R-B's 40 C mission instead of animating)
try:
    from playwright.sync_api import sync_playwright
    from PIL import Image as _I3
    with sync_playwright() as pw:
        kw = dict(args=["--no-sandbox"])
        if os.path.exists("/usr/bin/google-chrome"): kw["executable_path"] = "/usr/bin/google-chrome"
        b = pw.chromium.launch(**kw)
        ctx = b.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=2, reduced_motion="reduce")
        pg = ctx.new_page(); pg.goto("file://" + os.path.join(ROOT, "bess_dashboard.html"))
        pg.wait_for_function("document.querySelector('#ro-T') && document.querySelector('#ro-T').textContent !== '40.0'", timeout=60000)
        pg.wait_for_timeout(1500)
        hot = pg.inner_text("#ro-T"); fig_ = pg.locator("figure.stage"); bb = fig_.bounding_box()
        track = pg.locator(".instr .track").bounding_box()
        _p = os.path.join(tempfile.gettempdir(), "bess_cover.png"); fig_.screenshot(path=_p); b.close()
    im = _I3.open(_p).convert("RGB")
    cut = int(round((track["y"] - bb["y"]) * 2))          # drop the empty progress strip under the read-outs
    im.crop((0, 0, im.width, cut)).save(os.path.join(OUT, "s1_cover3d.png"), optimize=True)
    print(f"wrote deck/figures/s1_cover3d.png (hot cell {hot} °C at the 40 °C peak)")
except Exception as e:
    print("cover snapshot skipped:", e)
