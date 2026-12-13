# Bench test report (real measurements)

This folder holds the written record of the bench test campaign. It is the source of every value in `calib.json`.

| File | Status | What it is |
|---|---|---|
| `BESSTwinLabBenchTestReportVerified.pdf` | in this repository | *BESS Twin — Laboratory Bench Test Report (T1–T7)*, 14 pages: lab set-up and instruments, the execution log of tests T1–T7 on Molicel P28A cells A-01…D-04 (single-cell tests on B-02), anomalies and root causes, and the fitted parameters (page 13) that are copied into `calib.json` |
| Raw logger CSV files (T1, T2, T3, T4, T5) and the invalid 10 % SOC run | **archived with the team, not in this repository** | ESP32 logger files in the format of `bench/BENCH_TEST_GUIDE.md` |
| Faculty-signed physical log sheets (12 sheets), photos and videos | **archived with the team, not in this repository** | Paper originals and scans kept by the team; available for inspection on request |

The CSVs and the signed sheets are not reproduced here, so this repository alone cannot re-run the calibration on the real data.
The values in `calib.json` are the ones printed on page 13 of the report. Re-running `python3 bench/calibrate.py <folder with the logger CSV files> --out calib.json`
on the archived files regenerates them. The method itself is checked on generated data with known answers in `bench/selftest_synthetic/`
(a self-test, not a measurement). Values that failed a test criterion were not written (cell spread from only 4 cells).

Not measured on the bench (not feasible safely on a single cell): the cooling loop. It is specified as interface requirement
IR-1 / IR-2 with acceptance tests AT-1 (plate conductance) and AT-2 (vehicle loop); see the main `README.md`, *Cooling design basis and interface requirement*.
