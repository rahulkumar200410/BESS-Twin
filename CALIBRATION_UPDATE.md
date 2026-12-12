# Bench calibration update (11 Dec 2026)

What changed when the bench results (`BESSTwinLabBenchTestReportVerified.pdf`, page 13, Molicel P28A cell B-02, tests T1–T7) were put into the engine. The full write-up is in the README (*Bench calibration*) and the design document (sections 5.18 and 9.6).

## The calibration

`calib.json`, applied by `bess_platform.py` on import (set `BESS_CALIB=none` for the pre-bench reference, or `BESS_CALIB=<path>` for another file):

| Key | Value | Replaces | Test |
|---|---|---|---|
| Q_cell | 2.760 Ah (logger CSV fit; clamp / e-load 2.748 Ah) | 2.80 Ah DS | T1 |
| cp_cell | 1246 J/kg·K (includes can-NTC lag) | 950 ASM | T2 |
| R25 | 17.08 mΩ | 20 mΩ DS | T4 |
| R_p, tau_p | 3.58 mΩ, 17.6 s | 8 mΩ, 30 s ASM | T4 |
| soc_gain | 0.39 | 0.6 ASM | T4 (15 % SOC re-test) |
| R_T_slope | 0.0124 /K | 0.015 ASM | T3 |
| R_ic_Ni, R_ic_CuNi | 3.23, 0.81 mΩ | 3.0, 0.8 mΩ ASM | T5b |

Not written: cell_sigma (4 cells), OCV table (generic curve kept). Still ASM: coolant offset (+5 °C), cold-plate conductance, cell spread, end-of-life factors, PCM, convection.

## Headline numbers (R-B 4S5P low-loss)

| | Pre-bench | Calibrated |
|---|---|---|
| New, 40 °C | 58.19 °C, 760.25 s, R4 MARGINAL | **54.81 °C, 748.25 s, R4 PASS (5.19 °C headroom)** |
| New, 25 °C | 187.04 Wh, 760.25 s, 45.38 °C | 188.97 Wh, 748.25 s, 41.32 °C |
| EOL, 25 °C (R11) | 141.74 Wh, 600 s | 145.27 Wh, 600 s |
| EOL, 40 °C (stress) | 60 °C at 314.75 s | 57.83 °C, 600 s, MARGINAL, **provisional** |
| Checker | 13 PASS, 1 MARGINAL | 14 PASS |
| 640-design search | 0 of 640 meet every target | **7 of 640** (3 with no warning); cheapest ₹16,388 (Ni strip, standard BMS, C4 WARN) |
| Monte Carlo (300) | 78.7 % / 31.7 % | 98.7 % / 75.7 % |
| Wider coolant range | 32.7 % / 10.7 % | 56.0 % / 26.7 % |
| Coolant offset keeping 3 °C | ≤ 3.63 °C new, none aged | ≤ 7.41 °C new, ≤ 4.02 °C aged |
| R-C new, 40 °C | 59.24 °C | 55.93 °C |
| Runaway gap (context) | 72.8 K | 76.2 K |

Robustness (`results_calibration_impact.json`): new-cell 40 °C peak 54.81–56.69 °C, R4 PASS in all nine variants; aged 40 °C reaches 60 °C again only with cp 950 J/kg·K plus R25 18.0–18.8 mΩ.

## Files

Engine and studies
- `calib.json` (new)
- `bess_platform.py`: `load_calibration()`, applied on import; Q_cell and R25 written into the P28A library entry (so scaled-resistance studies scale the bench value); calibrated UQ ranges (`UQ_CAL_FACTORS`, `uq_ranges()`); `--ais` / `--climate` now honour a calib argument; passport `engine_version` 3.0 → 3.2.0 and `calibrated_parameters`; results carry `version` and `calibration`.
- `calibration_impact_study.py` (new) → `results_calibration_impact.json`
- `extra_studies.py`, `bom_sensitivity.py`, `coolant_offset_literature.py`, `scenario_study.py`: values and verdict texts read from the committed studies instead of typed in.
- `literature_calibration.py`: kept as a pre-bench study (runs with `BESS_CALIB=none`).
- `reproduce.py`: runs the impact study; prints the calibration in force.
- Every committed `results_*.json` and `*tables*.md` regenerated with `calib.json`, plus `results_test_value_RB.json`.

Browser
- `web/engine.js`: `loadCalibration()`, `CELLS_DS`, `uqRanges()`, passport version (parity with Python: 1,048 values).
- `web/benchcal.py` (new): embeds `calib.json` in the built pages; `web/build_studio.py`, `build_dashboard.py`, `build_lab.py`, `build_app.py` (deterministic gzip).
- `web/studio_src.html`, `dashboard_src.html`, `lab_src.html`: start bench-calibrated, badge and tags, bench table and *Back to data-sheet values*, data-driven stress-panel texts, tour text (English and Hindi).
- Rebuilt: `bess_studio.html`, `bess_dashboard.html`, `bess_lab.html`, `BESS-Twin.html`, `docs/index.html`, `docs/studio.html`, `docs/checker.html`, `docs/lab.html`.

Tests
- `tests/conftest.py` (new): unit tests pin the pre-bench reference (`BESS_CALIB=none`).
- `tests/test_round5_claims.py`, `tests/test_scenarios.py`, `tests/test_bess_platform.py`: pins on committed files updated to calibrated values; calibration cleanup uses `load_calibration({})`.
- `web/calibration_in_force.js` (new) and the four parity scripts: the browser engine loads the same `calib.json`.

Docs and deck
- `README.md`, `BESS-Twin_Design_Document.md`, this file.
- `deck/`: see the slide-by-slide list in the deck notes.
