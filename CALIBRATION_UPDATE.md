# Bench calibration update (11 Dec 2026)

What changed when the bench results (`BESS-Twin_Bench_Test_Report_T1-T7.pdf`, Section 10, Molicel P28A cell B-02, tests T1–T7) were put into the engine. The full write-up is in the README (*Bench calibration*) and the design document (sections 5.18 and 9.6).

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

| | Pre-bench | Calibrated, twin default 12.5 W/K (optimistic) | Calibrated, 10.7 W/K design basis |
|---|---|---|---|
| New, 40 °C | 58.19 °C, 760.25 s, R4 MARGINAL | **54.81 °C, 748.25 s, R4 PASS (5.19 °C headroom)** | **55.80 °C, 748.25 s, R4 PASS (4.20 °C headroom)** |
| New, 25 °C | 187.04 Wh, 760.25 s, 45.38 °C | 188.97 Wh, 748.25 s, 41.32 °C | 189.06 Wh, 748.25 s, 42.44 °C |
| EOL, 25 °C (R11) | 141.74 Wh, 600 s | 145.27 Wh, 600 s | 145.39 Wh, 600 s |
| EOL, 40 °C (stress) | 60 °C at 314.75 s | 57.83 °C, 600 s, MARGINAL; **57.8–59.8 °C** across the heat capacity T2 supports (12 Dec refit, below) | 58.87 °C, 600 s, MARGINAL; 58.9–59.9 °C across c_p 1067–1246; 79–92 % current keeps 3 °C |
| Checker | 13 PASS, 1 MARGINAL | 14 PASS | 14 PASS |
| 640-design search | 0 of 640 meet every target | **7 of 640** (3 with no warning); cheapest ₹16,388 (Ni strip, standard BMS, C4 WARN) | **3 of 640** (all Cu-Ni; only R-B with no warning); cheapest ₹17,456 (Cu-Ni, standard BMS, C4 WARN) |
| Monte Carlo (300) | 78.7 % / 31.7 % | 98.7 % / 75.7 % | 94.0 % / 53.0 % |
| Wider coolant range | 32.7 % / 10.7 % | 56.0 % / 26.7 % | 44.3 % / 20.7 % |
| Coolant offset keeping 3 °C | ≤ 3.63 °C new, none aged | ≤ 7.41 °C new, ≤ 4.02 °C aged | ≤ 6.33 °C new, ≤ 2.68 °C aged |
| R-C new, 40 °C | 59.24 °C | 55.93 °C | 57.03 °C (MARGINAL, 2.97 °C headroom) |
| Runaway gap (context) | 72.8 K | 76.2 K | 75.2 K |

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

## 12 Dec 2026: T2 refit with the sensor lag modelled

`bench/t2_sensor_lag_study.py` → `bench/t2_sensor_lag.json` (about 2 min). The T2 log (bench report Sec. 5, cell B-02) is refitted with a second thermal node for the Kapton-taped NTC.

| Fit | Sensor lag | cp (J/kg·K) | G, free air (mW/K) | RMS (K) |
|---|---|---|---|---|
| one node (as `calibrate.py`, 45.3 g) | 0 | 1227 | 52.4 | 0.075 |
| two nodes, best | 19 s | 1150 | 59.0 | 0.049 |
| two nodes, lag fixed at 40 s | 40 s | 1067 | 65.8 | 0.073 |
| two nodes, lag fixed at 60 s | 60 s | 988 | 71.7 | 0.109 |

Supported range (RMS ≤ 1.5 × best, plus `calib.json`): 1067–1246 J/kg·K. `calib.json` is unchanged (1246).

Aged R-B, 40 °C, across the supported range and R25 17.08–18.8 mΩ (Q down to 2.748 Ah): finishes 600 s in every case, peak 57.8–59.8 °C, 86.1–96.6 % current keeps 3 °C. New R-B, 40 °C: 54.8–56.2 °C, always ≥ 3.8 °C headroom. The 60 °C-at-320 s case of the impact study needs cp 950 with 18.0–18.8 mΩ, i.e. a sensor lag over 60 s, which fits T2 more than twice as badly.

Still open: the coolant offset (+5 °C, ASM), reversible heat (not modelled, as in `calibrate.py`), one cell, 0.1 °C readings.

## 12 Dec 2026: website

- Home page: the live simulator now loads `calib.json` (before, it ran on data-sheet values and showed R-B MARGINAL at 58.2 °C); hero, evidence and preset texts updated to the calibrated results.
- `engine.js` `cellNetwork` (port of `thermal_network_study.py`, parity 30/30) colours every cell on the home page, in the Studio's 3D view and in the 3D Lab.
- Checks after the change: `check_release.py` 47 PASS, 0 FAIL; parity 1,048 + 31 + 35 + 165 + 30 network values, 0 mismatches.
