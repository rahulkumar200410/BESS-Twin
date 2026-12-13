# Evidence index

Moved from deck appendix A6 (Round 2 final, 14 Dec 2026) to keep the PDF at 20 pages. Every claim on the slides maps to a command, its source data, the result file it writes and the limitation that applies.

## Parameter · Value table

| Parameter | Value | Source |
|---|---|---|
| P28A capacity / cut-off / limit | 2.76 Ah / 2.5 V / 60 °C | bench T1; DS [6] |
| R_p, τ_p (polarisation) | 3.58 mΩ, 17.6 s | bench T4 (calibrated) |
| σ cell / σ busbar | 8 % / 15 % | ASM → T5 |
| Coolant above ambient | 5 °C | ASM → radiator |
| End of life | 80 % Q, 1.5× R | ASM |
| Heat model | Bernardi et al. 1985 | lit. [13] |

## Claim on the slides · Run / command table

| Claim on the slides | Run / command | Source data | Result file | Limitation |
|---|---|---|---|---|
| 3 of 640 meet every target at 10.7 W/K (7 at 12.5) | scenario_study.py; decision_study.py | engine inputs (configs/, data sheets) | results_scenarios.json, results_design_basis.json | simulation; coolant offset ASM |
| Mission verdict and fixed requirements separate | decision_study.py; check_release.py | 4S4P regression: 25 °C, 400 s / 80 Wh | results_decision.json; screenshot 32 | fixed rules stay at their own reference conditions |
| Aged R-B, 40 °C: 75 / 80 / 85 % → 96.6 / 102.2 / 107.6 Wh | currentRange; check_release.py | engine, end-of-life ASM (80 % Q, 1.5× R) | results_decision.json current_range_RB_40C | owner's minimum burst unknown |
| Coolant crossing 6.33 / 2.68 °C at 10.7 W/K (7.41 / 4.02 at 12.5) | assumptionCrossing; decision_study.py | supported range 2–15 °C | results_decision.json | one input varied at a time |
| Python = browser engine | node web/test_parity*.js | — | 1,885 comparisons, 0 mismatches | same equations, not independent physics |
| Every committed result regenerates | python3 reproduce.py | — | every check passes (~18 min) | — |
| Automated tests | python3 -m pytest -q tests/ | — | 190 passed | — |
| 7th dataset: Ecker 1C/5C held-out | python3 -I datasets/ecker_check.py | Ecker 2015 CSVs shipped in PyBaMM 0.2.4 | results_ecker.json | different cell (7.5 Ah Kokam pouch) |
| Cell price vs estimate | python3 bom_sensitivity.py | public listings read 6 Dec 2026 | results_bom_sensitivity.json | listings, not quotes |
| Single-cell check pipeline | bench/validate_external.py (frozen) | bench T1–T7, cell B-02 | bench/frozen/P28A_5A_25C.json | self-test on generated data; module: AT-1 |
| User value | in-person test, form v2; team only watched | docs/usertest/: scanned forms + photos | Suresh 5·4·4·5·4; Nayak 5·5·4·5·4 | 2 external testers, 11 Dec 2026 |

## Check · Reference table

| Check | Reference | Studio | Independent |
|---|---|---|---|
| R-B peak at 40 °C | ≈ 54.8 °C | 54.81 °C | 54.8086 (Python engine) |
| Headroom / shortfall at 3 °C | 5.2 °C / none | 5.19 °C / — | 5.1914 / — |
| Current scaling that meets 57 °C | 100 % (aged ≈ 97 %) | 100 % (aged 96.6 %) | 100 % (aged 96.57 %, Python bisection) |
| Coolant above ambient needed | ≈ 7.4 °C | 7.4 °C | 7.41 °C |
| Nominal drone search | 3 of 640 meet every target (10.7 W/K; 7 at 12.5) | 640 searched, 3 qualify (7 at 12.5) | brute force: 7 within ₹19,000, 3 qualify, best 4.20 °C |
| Drone at 25 °C ambient | — | ₹16,388, 42.39 °C | same (brute force) |
| Scooter, nominal | — | 960 searched, 27 qualify, ₹79,016 | quick-evaluation brute force: same |
| Backup, nominal | — | 1,120 searched, 41 qualify, ₹1,29,034 | quick-evaluation brute force: same |

## Case · Healthy 5P table

| Case | Healthy 5P | One cell open |
|---|---|---|
| Worst cell, 140 A | 33.0 A | 40.7 A > 35 |
| New, 40 °C | PASS 54.8 °C | MARGINAL 57.4 °C |
| End of life, 25 °C | PASS 600 s | FAIL 475.5 s < 480 |
| Detect it by | group-voltage sag | +125 mV at burst |



## Round 6 (14 Dec 2026)

| Claim on the slides | Run / command | Source data | Result file | Limitation |
|---|---|---|---|---|
| Record day: 7 of 17 cities have no current meeting 480 s + 100 Wh + ≤ 57 °C (A6) | `python3 india_joint_study.py` | IMD normals and records (`CITY_CLIMATE` in bess_platform.py) | `results_india_joint.json` | k < 1 is a revised mission; host minimum unknown |
| R-B beats R-C 33–0 (< 60 °C) and 79–0 (3 °C margin) at 10.7 W/K (A3) | `python3 paired_study.py --basis 10.7` | engine Monte Carlo, seed 7, 300 draws | `results_paired_10p7.json` | scenario fractions under stated ranges, not field reliability |
| 196 real drone flights: R-B 195, R-C 170 meet the task; real shape 0.7 °C cooler than M1 (slide 10) | `python3 datasets/airlab_flights.py`, then `python3 flight_replay_study.py` | CMU AirLab, doi:10.1184/R1/12683453 (CC BY 4.0) | `results_flight_replay.json` | another aircraft's power shape, scaled to M1's mean power |
| P28A c_p ≈ 1,220 J/kg·K, Rs 15–19 mΩ, independent (slides 7, 10) | literature | Zatta et al., Batteries 10:248 (2024) | (quoted) | c_p derived by us from the reported 56.3 J/K and 46 g |

## Challenger studies (14 Dec 2026)

None of these changes the engine (`bess_platform.py`, `web/engine.js`), `calib.json` or any verdict. Status: DONE, PARTIAL or BLOCKED.

| Study (status) | Run / command | Source data | Result file | Finding | Limitation |
|---|---|---|---|---|---|
| Bench tables (DONE) | `python3 bench/report_tables.py` | bench report PDF (T1, T2, T3, T4, T5b) | `bench/report_tables.json` | the printed tables, unedited; PDF SHA-256 recorded | logger CSVs archived offline |
| 2RC vs 1RC, bench (DONE) | `python3 ecm2rc_study.py` | T4 pulses, 4 valid SOCs × 16 points; OCV shape from T1 | `results_ecm_2rc.json` | held-out RMSE 1RC / 2RC: current transfer 3.79 / 2.04 mV; SOC transfer 4.36 / 4.28 mV; τ2 not identifiable (bootstrap p95 at the 5,000 s limit). **2RC not shown better; 1RC stays** | bench rests 150 s only |
| 2RC vs 1RC, public HPPC (DONE) | `python3 datasets/fetch_pan18650pf_hppc.py`, then `python3 ecm2rc_public_study.py` | Panasonic NCR18650PF 25 °C HPPC (Kollmeyer, Mendeley wykht8y7tg, CC BY 4.0; GitHub mirror) | `results_ecm_2rc_public.json` | held-out 1RC / 2RC: 24.7 / 22.2 mV (current), 19.2 / 16.6 mV (SOC); τ identifiable (0.529 s, 31.226 s); gain < 20 %: **not clearly better** | different cell (NCA 2.9 Ah) |
| Bench posterior (DONE) | `python3 bench_posterior_study.py` | the same tables | `calib_posterior.json`, `results_bench_posterior.json` | published 53 % keeps 3 °C reproduced; posterior recentred on calib.json: 73 %; centred on the table fit: 48 %; tables give R_p 1.51× calib.json | bootstrap, flat prior, not PyBOP; no model-form term |
| FMU export (DONE) | `python3 fmu_export_study.py` | engine | `results_fmu_export.json` | FMI 2.0 co-simulation FMU (linux64, win64) in FMPy = engine, 0 difference in 8 cases + isolated run | Python-based FMU; only FMPy tested |
| BPX-style export (DONE) | `python3 bpx_export_study.py` | engine, calib.json | `exports/P28A_bpx_style.json`, `results_bpx_export.json` | **not BPX-compliant** (bpx validator: ECM is not a BPX model; electrode area, electrode pairs and electrode/electrolyte blocks missing); round trip identical; PyBaMM Thevenin: ≤ 0.1827 K, ≤ 1.063 mV | RC heat term differs by model form |
| Stanford parallel strings (DONE) | `python3 datasets/stanford_parallel.py`, then `python3 stanford_parallel_study.py` | Mendeley zh58byr53c v2 (CC BY 4.0), 6 module files fetched in our browser, SHA-256 checked | `results_stanford_parallel.json` | ladder model held-out share error 0.6 pp; engine p95 (independent branches) below measured f at ≥ 1 mΩ ladder resistance; R-B what-if: f 1.473 (same-side terminals) vs 1.0889 (opposite) → C2 needs opposite-end terminals | 4P 21700 modules; Hall closure 0.88–1.13 |
| LG M50 core/surface (BLOCKED) | `python3 datasets/mendeley_status.py` | Mendeley bf6fksxpp2 v2 (CC BY 4.0, one 2.33 GB .7z) | `results_mendeley_datasets.json` | metadata only; scripted download HTTP 403, browser download stopped by team decision (size) | not analysed |
| Automated tests | `python3 -m pytest -q tests/test_challengers.py` | — | 13 tests (190 total) | — | — |

