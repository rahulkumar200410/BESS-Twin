# Bench test report (T1–T7)

This folder holds the laboratory bench test report for **BESS-Twin**. It is the source of every measured cell and busbar value in [`calib.json`](../../calib.json).

## Contents

| File | Status | What it is |
|---|---|---|
| [`BESS-Twin_Bench_Test_Report_T1-T7.pdf`](BESS-Twin_Bench_Test_Report_T1-T7.pdf) | In this repository | *BESS-Twin Laboratory Bench Test Report (T1–T7)*, Rev 1.0, 10 pages: laboratory set-up and instruments, schedule and lab diary, the full readings of tests T1–T7 on 4 × Molicel INR18650-P28A cells (`A-01` to `D-04`; single-cell tests on `B-02`), anomalies and their root causes, predictions vs measured, and the fitted parameters (Section 10, page 9) |
| Raw ESP32 logger CSV files (T1–T5, `invalid/`) | Archived offline | The 10 Hz / 1 Hz logger files are kept by the team and are not committed here. Every test table, key reading and calibration result is reported in the PDF |

## Report at a glance

| Test | What it measured | Result |
|---|---|---|
| T1 capacity + OCV | 0.56 A discharge to 2.5 V | 2.748 Ah (logger 2.760 Ah), 10.07 Wh: pass (−1.9 % vs 2.80 Ah) |
| T2 heating | 4.79 → 4.30 A for 10 min, still air | +3.7 °C; replay error 0.19 °C (limit ±2 °C): pass |
| T3 warm ambient | 5 A pulses at 25 °C and 40.8 °C | resistance 18.9 % lower when warm; slope 0.0124 /K: pass |
| T4 pulses | 5 A / 2 A pulses at 100, 50, 20, 15 % SOC | replay 19.0 mV (limit 20 mV): pass after the 15 % re-test |
| T5a / T5b | DC resistance of 4 cells; strip drop at 9.96 A | 18.2–19.6 mΩ per cell; Ni 3.23 mΩ, Cu-Ni 0.81 mΩ per strip |
| T6 charge | one full 1C CC-CV charge | 1.44 h (pass band 1.04–1.56 h): pass |
| T7 sensor fault | thermistor opened and shorted | alarm and relay trip in 0.1 s (limit 15 s): pass |

## Calibration and reproducibility

- **Source of `calib.json`.** All 9 active parameters match Section 10 of the report:
  `Q_cell` 2.760 Ah · `cp_cell` 1246 J/kg·K · `R25` 17.08 mΩ · `R_p` 3.58 mΩ · `tau_p` 17.6 s · `soc_gain` 0.39 · `R_T_slope` 0.0124 /K · `R_ic_Ni` 3.23 mΩ · `R_ic_CuNi` 0.81 mΩ.
- **Re-running the fit.** Because the raw logger files are archived offline, `python3 bench/calibrate.py <folder with the logger CSV files> --out calib.json` cannot be re-run on the real bench data from this repository alone. The fitting method itself is checked on generated data with known answers in [`../selftest_synthetic/`](../selftest_synthetic/) (a self-test, not a measurement).
- **Values deliberately left out of `calib.json`:**
  - `cell_sigma` (3.4 % across 4 cells): at least 30 cells are needed for a statistical spread.
  - T5b strips 5–6: nickel-plated steel (about 1.7× the Ni200 drop), excluded from `R_ic_Ni`.
  - T4 at 10 % SOC (run 1): 49 mV replay error (limit 20 mV) because the pulses reached the OCV knee; replaced by the 15 % SOC re-test (19.0 mV).
- **Not measured on the bench.** The liquid cooling (cold-plate conductance and the coolant offset, which the twin assumes at +5 °C, ASM) cannot be tested on a single-cell bench. It is specified as interface requirements IR-1 / IR-2, to be proven by acceptance tests AT-1 (plates) and AT-2 (vehicle loop); see the main [`README.md`](../../README.md), *Cooling design basis and interface requirement*, and Section 11 of the report.
