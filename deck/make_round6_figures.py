#!/usr/bin/env python3
"""Deck figure for the round-6 research result: real drone flight loads replayed through R-B / R-C (results_flight_replay.json).
    python3 deck/make_round6_figures.py  ->  deck/figures/s10_flight_replay.png"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = json.load(open(os.path.join(ROOT, "results_flight_replay.json")))
rb = r["designs"]["R-B 4S5P low-loss"]["new"]; rc = r["designs"]["R-C 4S5P Ni low-loss"]["new"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6.2})
fig, ax = plt.subplots(figsize=(4.3, 1.22), dpi=300)
bins = [50 + 0.5 * i for i in range(17)]
ax.hist([x["task_peak"] for x in rb["rows"]], bins=bins, color="#1F6FD1", alpha=0.85, label=f"R-B: {rb['task_pass']}/196 meet the task")
ax.hist([x["task_peak"] for x in rc["rows"]], bins=bins, histtype="step", lw=1.1, color="#E07B1A", label=f"R-C: {rc['task_pass']}/196")
ax.axvline(rb["M1_task"]["peak"], color="#0B2E59", lw=1.0, ls="--"); ax.text(rb["M1_task"]["peak"] + 0.08, ax.get_ylim()[1] * 0.95, f"M1: {rb['M1_task']['peak']:.2f} °C", ha="left", va="top", color="#0B2E59", fontsize=5.6)
ax.axvline(57.0, color="#C0392B", lw=1.0); ax.text(57.08, ax.get_ylim()[1] * 0.95, "57 °C target", va="top", color="#C0392B", fontsize=5.6)
ax.set_xlabel("hottest cell in the first 480 s, 40 °C day, new cells, 10.7 W/K (°C)", labelpad=1)
ax.set_ylabel("flights", labelpad=1); ax.set_xlim(50, 58.5)
for s in ("top", "right"): ax.spines[s].set_visible(False)
leg = ax.legend(loc="upper left", frameon=True, fontsize=5.6, handlelength=1.2, framealpha=0.92, edgecolor="none")
fig.tight_layout(pad=0.3)
out = os.path.join(ROOT, "deck", "figures", "s10_flight_replay.png"); fig.savefig(out); print("wrote", out)
