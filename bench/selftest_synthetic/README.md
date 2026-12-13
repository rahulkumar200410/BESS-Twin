# Self-test data for the calibration method (generated, not measured)

**Nothing in this folder is a measurement of a real cell.** These files exist only to prove that the calibration
pipeline (`bench/calibrate.py`, and the in-browser copy `web/quickcal.js`) recovers known values from bench-style logs.

| File | What it is |
|---|---|
| `T1_capacity.csv`, `T2_heating.csv`, `T4_soc*.csv`, `T5_*.csv` | Bench-format logs written by `bench/make_synthetic.py` from a single-cell model, with logger-like noise (2 mV, 10 mA, 0.2 K). Every file starts with the line `# SYNTHETIC DATA from make_synthetic.py - not a measurement`. |
| `KNOWN_ANSWERS_generator_inputs.json` | The parameter values the generator used. `calibrate.py` never reads them while fitting; it only compares its result with them at the end, as a pass/fail check of the method. |
| `selftest_calib.json`, `selftest_calib_report.md` | What `calibrate.py` recovers from these files, and the comparison with the known answers. |

Result of the check: capacity 0.0 %, R25 +1.1 %, R_p −0.5 %, τ −0.7 %, heat capacity +0.1 %, cell spread −1.0 %, soc_gain −3.7 % from the known answers; the two weakest are R_T_slope +11.5 % (only a 10 K temperature gap) and R_ic_Ni −13 % (only 4 strips), which is why the bench guide asks for a wider temperature gap and more strips
(full table in `selftest_calib_report.md`).

## Where the real bench data is

The project's measured cell values come from our own bench test on Molicel P28A cell **B-02** (tests T1–T7, ≤ 5 A,
December 2026). The fitted values are in **`calib.json`** at the repository root, which every page and study loads
on start. See the *Evidence* section of the main `README.md` for which number comes from which source.

## Re-run

```bash
cd bench
python3 calibrate.py selftest_synthetic --out selftest_synthetic/selftest_calib.json   # recovers the same values
node ../web/test_quickcal.js                                                          # browser calibration = Python
python3 make_synthetic.py /tmp/new_selftest     # writes a fresh set (new random noise, same known answers)
```
