# Bench test report (real measurements)

This folder is where the signed bench evidence lives. It is the source of every value in `calib.json`.

| File | Status | What it is |
|---|---|---|
| `BESSTwinLabBenchTestReportVerified.pdf` | to be added by the team | *BESS Twin — Laboratory Bench Test Report (T1–T7)*, 14 pages: lab set-up and instruments, the execution log of tests T1–T7 on Molicel P28A cells A-01…D-04 (single-cell tests on B-02), anomalies and root causes, and the fitted parameters (page 13) that are copied into `calib.json` |
| `log_sheets/` | to be added by the team | Scans of the faculty-signed log sheets |
| `logger_csv/` | to be added by the team | Raw ESP32 logger files (T1, T2, T3, T4, T5) in the format of `bench/BENCH_TEST_GUIDE.md` |

How the values were produced: `python3 bench/calibrate.py logger_csv/ --out calib.json` (method checked first on generated
data with known answers, see `bench/selftest_synthetic/`). Values that failed a test criterion were not written
(cell spread from only 4 cells; the OCV table).

Not measured on the bench (by design, not feasible safely on a single cell): the cooling loop. It is specified as
interface requirement IR-1 / IR-2 with acceptance tests AT-1 (plate conductance) and AT-2 (vehicle loop); see the
main `README.md`, *Cooling design basis and interface requirement*.
