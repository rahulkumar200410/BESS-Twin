# BESS-Twin

**Check a battery module before you build it.** TELIPORT Season 4, Case Study 2: a reusable digital platform for designing battery energy systems. Team BESS TWIN, NIT Raipur (Arthav, leader · Rahul Kumar Sao · Samiksha Sahu). Every result is a simulation. Since 11 Dec 2026 the cell model is **calibrated with our own bench test** of one Molicel P28A (cell B-02, tests T1–T7, [`calib.json`](calib.json)); cooling is sized to a **design basis of 10.7 W/K** cell-to-coolant conductance (the 3D FEM value for the chosen plate layout) and handed over as an **interface requirement with two supplier acceptance tests** ([Cooling design basis](#cooling-design-basis-and-interface-requirement)).

| Open | Link | What it is |
|---|---|---|
| **One-page site** (home) | **https://rahulkumar200410.github.io/BESS-Twin/** | Studio, Quick Checker and 3D Lab in one page with one tab bar; links between them switch tabs. Offline single file: [`BESS-Twin.html`](BESS-Twin.html) |
| **BESS-Twin Studio** (main tool) | https://rahulkumar200410.github.io/BESS-Twin/studio.html | Design review: 3D module, 640-design search, new vs end-of-life comparison, what-ifs, AI co-pilot. Offline copy: [`bess_studio.html`](bess_studio.html) |
| **3D Lab** (new) | https://rahulkumar200410.github.io/BESS-Twin/lab.html | WebGL module built from the design: explode, X-ray, part inspector, live heat map and flow during the mission, plus the cross-check and 3D FEM results. Offline copy: [`bess_lab.html`](bess_lab.html) |
| Quick module checker | https://rahulkumar200410.github.io/BESS-Twin/checker.html | One or two designs side by side against 12 requirements and 12 interface rules. Offline copy: [`bess_dashboard.html`](bess_dashboard.html) |
| Submission deck | [`deck/Arthav_BESS TWIN_NIT Raipur.pdf`](deck/) | 20 pages: cover + solution slides 1–11, appendix A1–A9 on pages 12–20, one PDF |
| Design document | [`BESS-Twin_Design_Document.md`](BESS-Twin_Design_Document.md) | Requirements, models, results, traceability, validation plan |
| Bench calibration | [`calib.json`](calib.json) · [`results_calibration_impact.json`](results_calibration_impact.json) · [`CALIBRATION_UPDATE.md`](CALIBRATION_UPDATE.md) | The 9 values fitted on cell B-02 (bench report `BESS-Twin_Bench_Test_Report_T1-T7.pdf`, Section 10), what they changed, and the caveats |
| Cooling interface spec | [`results_design_basis.json`](results_design_basis.json) · [`design_basis_study.py`](design_basis_study.py) | Design basis 10.7 W/K, interface requirement IR-1 / IR-2, acceptance tests AT-1 / AT-2 |
| Evidence map | [Evidence](#evidence-where-every-number-comes-from) | Which number comes from a measurement, a data sheet, a simulation or an assumption |

**Start here (2 minutes):** open the Studio (it starts bench-calibrated; the teal badge says so) → read the verdict beside the 3D module → click **Cold plates** → click **Compare battery age** → *More analyses → Your own cell, mission or bench data → 3* shows the bench values and **Back to data-sheet values** shows the pre-bench reference.

**Final pass, 14 Dec 2026 (details: [`docs/RESEARCH_LOG.md`](docs/RESEARCH_LOG.md), [`docs/CHANGES_ROUND2_FINAL.md`](docs/CHANGES_ROUND2_FINAL.md)).**
- **Real drone loads.** 196 measured multirotor flights (CMU AirLab, CC BY 4.0) were replayed through R-B, R-C and 2a at M1's mean power. R-B meets the 480 s task on 195, R-C on 170, 2a on 56. The real shape runs 0.7 °C cooler than M1 (median), so M1 is a conservative envelope; 9 flights run hotter (worst +0.63 °C), and we report them. `flight_replay_study.py`, `results_flight_replay.json`.
- **India, joint check.** The per-city "current %" was heat-only. Checked together with 480 s and 100 Wh, the record day leaves 7 of 17 cities with no workable current (Raipur 47.9 °C: 59.7 % keeps 56.1 °C but gives 81.5 Wh). `india_joint_study.py`, `results_india_joint.json`.
- **Statistics at the design basis.** R-B vs R-C paired at 10.7 W/K: 33–0 under 60 °C, 79–0 for the 3 °C margin (`results_paired_10p7.json`).
- **Challenger studies (engine, calib.json and verdicts unchanged; [`docs/RESEARCH_LOG.md`](docs/RESEARCH_LOG.md) section 5).**
  - 2RC vs 1RC, on the bench T4 tables and on a public HPPC test (Panasonic 18650PF): 1RC confirmed, because a 2RC branch adds < 20 % on unseen pulses.
  - Bench posterior (bootstrap, `calib_posterior.json`): 48–73 % by centre; the published 53 % stands.
  - Stanford measured parallel strings: a ladder network predicts held-out modules within 0.6 percentage points. The engine's independent-branch factor holds only if R-B's busbar takes its terminals from opposite ends; this is now a stated layout requirement.
  - FMI 2.0 FMU: matches the engine in FMPy with 0 difference.
  - BPX-style export: not BPX-compliant, and not claimed.
  - Tests: 190.
- **Site and deck agree.** Home, Quick Checker and 3D Lab now open at the 10.7 W/K design basis (`?basis=12.5` for the optimistic case). The deck is 20 pages (A1–A9), with corrected references [7], [9], [12], [21], [22] and new [42], [43]. 177 tests passed at that milestone (190 now); `deck/verify_deck.py` gives 104 PASS, 0 FAIL.

**Proposed next step:** prototype **R-B** (4S5P Molicel P28A, Cu-Ni busbar, liquid cold plates, low-loss BMS) against the cooling interface requirement below, and run the two acceptance tests (plate conductance AT-1, vehicle loop AT-2) before the first module is built. **At the design basis (10.7 W/K, the FEM value for the chosen plates)** R-B meets every selected target for new cells on a 40 °C day: **55.80 °C, 4.20 °C headroom, 748.25 s, 191.1 Wh, every design check PASS**. At the twin's default 12.5 W/K (kept as the optimistic case) it is 54.81 °C; at the FEM's low 8.0 W/K it is 58.03 °C, MARGINAL. With end-of-life cells at the design basis it finishes 600 s at 58.87 °C (MARGINAL); a firmware derate to 79–92 % current, or coolant within 2.68 °C of ambient, keeps 3 °C. The cell model is bench-calibrated; the heat-capacity caveat (sensor lag) is bounded in `bench/t2_sensor_lag_study.py`.


## Cooling design basis and interface requirement

**Why 10.7 W/K.** The twin's built-in cell-to-coolant conductance is 12.5 W/K (an assumption). The 3D finite-element model of the plate layout we chose (two 4 mm aluminium plates under and over the cells, [`crosscheck/fem3d_module.py`](crosscheck/fem3d_module.py)) gives **8.0–10.7 W/K**. So the design is now sized at the FEM's 10.7 W/K, and 12.5 W/K is shown only as the optimistic case. This removes the gap between the twin and the FEM instead of hiding it. Numbers: [`design_basis_study.py`](design_basis_study.py) → [`results_design_basis.json`](results_design_basis.json) (simulation, bench-calibrated engine, 40 °C day).

| R-B, 40 °C day | Optimistic, 12.5 W/K (twin default) | **Design basis, 10.7 W/K (FEM)** | FEM low, 8.0 W/K |
|---|---|---|---|
| New cells: peak, verdict | 54.81 °C, PASS | **55.80 °C, PASS (4.20 °C headroom)** | 58.03 °C, MARGINAL |
| New cells: coolant rise that keeps 3 °C | ≤ 7.41 °C | **≤ 6.33 °C** | ≤ 3.81 °C |
| End of life: peak (600 s) | 57.83 °C, MARGINAL | **58.87 °C, MARGINAL** | 60 °C at 317 s |
| End of life: what keeps 3 °C | coolant ≤ 4.02 °C, or 79–96 % current | **coolant ≤ 2.68 °C, or 79–92 % current** | 78–86 % current |
| R-C (Ni strip), new cells | 55.93 °C, PASS | 57.03 °C, misses the 3 °C target | 59.51 °C |
| Designs of 640 meeting every target | 7 | **3 (all Cu-Ni busbar; R-B is one)** | 0 |

At the design basis the busbar choice matters: only the Cu-Ni designs keep 3 °C, which is why R-B (Cu-Ni) is recommended over the cheaper R-C (Ni strip).

**Interface requirement (what the module needs, and from whom).**

| ID | Side | Requirement | Basis |
|---|---|---|---|
| IR-1 | Module (plates + pads + cells) | cell-to-coolant conductance **≥ 10.7 W/K** | 3D FEM of the chosen layout |
| IR-2a | Vehicle loop | coolant at the module inlet **≤ 6.33 °C above ambient while rejecting 66 W** (new cells, 40 °C day), **≥ 0.5 L/min** of 50/50 water-glycol | design-basis run; flow from the CFD base case ([`crosscheck/cfd_summary.json`](crosscheck/cfd_summary.json)) |
| IR-2b | Vehicle loop or BMS | end of life: **≤ 2.68 °C above ambient at 90 W**, *or* the BMS derate to 79–92 % current enabled (a revised mission the owner must accept) | design-basis run |
| IR-2c | Radiator | about **≥ 11 W/K** (new) and **≥ 36 W/K** (end of life without derate), including 5 W of pump heat. All four published 240 mm radiators in [`results_coolant_lit.json`](results_coolant_lit.json) meet the new-cell figure; only the slim 240 mm at 2400+ rpm meets the end-of-life one | published radiator ratings |

**Supplier acceptance tests (no lithium cells needed).**

| Test | Who runs it | Method | Pass |
|---|---|---|---|
| **AT-1 plate conductance** | module builder / plate supplier | 20 aluminium dummy cells (18 × 65 mm) with cartridge heaters in the production plates and pads; coolant at a fixed inlet temperature; 20, 40 and 70 W; steady state; a thermocouple on every dummy cell and at coolant inlet and outlet. G = heater power ÷ (mean dummy-cell temperature − mean coolant temperature), the same definition as the FEM | **G ≥ 10.7 W/K** at every power |
| **AT-2 vehicle loop** | vehicle / loop supplier | a 66 W and a 90 W heater block in place of the module, with the real pump, radiator, fans and 0.5 L/min; steady state; coolant at the module inlet against the radiator inlet air | **≤ 6.33 °C at 66 W**; **≤ 2.68 °C at 90 W** or derate enabled |

If either test misses, the measured value goes straight into the Studio or `design_basis_study.py` and the decision is re-run; nothing has to be rebuilt.

## Evidence: where every number comes from

| Number | Value | Kind of evidence | Where it is |
|---|---|---|---|
| Cell capacity, resistance, polarisation, heat capacity, temperature slope, busbar resistance | 2.760 Ah, 17.08 mΩ, 3.58 mΩ / 17.6 s, 1246 J/kg·K, 0.0124 /K, 3.23 / 0.81 mΩ | **Measured**: our bench test, Molicel P28A cell B-02, T1–T7, ≤ 5 A | [`calib.json`](calib.json); method and caveats in [Bench calibration](#bench-calibration-11-dec-2026); report in [`bench/report/`](bench/report/) |
| Cell limits, mass, nominal values, other cells | data-sheet values | **Data sheet** (Molicel, Samsung) | `CELLS` in `bess_platform.py` / `web/engine.js` |
| Plate conductance | 8.0–10.7 W/K | **3D FEM** (scikit-fem, up to 100,000 nodes) | [`crosscheck/fem3d_module.py`](crosscheck/fem3d_module.py), [Independent cross-checks](#independent-cross-checks-7-dec-2026) |
| Channel heat transfer, flow 0.5 L/min | h ≈ 1,570 W/m²K, Δp ≈ 2.4 kPa/m | **CFD** (OpenFOAM) | [`cfd/`](cfd/), [`crosscheck/cfd_summary.json`](crosscheck/cfd_summary.json) |
| R-B hot-day result | 55.80 °C at 10.7 W/K (design basis); 54.81 °C at 12.5 W/K | **Simulation**, bench-calibrated engine | [`results_design_basis.json`](results_design_basis.json), [`results_cooling_bounds.json`](results_cooling_bounds.json) |
| 640-design search | 3 of 640 at 10.7 W/K; 7 of 640 at 12.5 W/K | **Simulation** | [`results_design_basis.json`](results_design_basis.json), [`results_search.json`](results_search.json) |
| Coolant rise above ambient | 5 °C used; 2–5 °C from published radiators | **Assumption (ASM)** bounded by published radiator tests; replaced by AT-2 | [`results_coolant_lit.json`](results_coolant_lit.json) |
| End-of-life factors | 80 % capacity, 1.5× resistance | **Assumption (ASM)** | design doc §5 |
| Prices | small-quantity Indian retail, ±30 % | **Listings + assumption** | [`results_bom_sensitivity.json`](results_bom_sensitivity.json) |
| Browser engine = Python engine | 0 mismatches | **Automated test** | `web/test_parity*.js`, [`reproduce.py`](reproduce.py) |
| Usability | 2 external testers, 7 of 7 tasks each | **User test** (11 Dec 2026) | [`DESIRABILITY.md`](DESIRABILITY.md) §4, [`docs/usertest/`](docs/usertest/) |
| Monte Carlo at the design basis | 94.0 % under 60 °C, 53.0 % keep 3 °C (300 draws, 10.7 W/K) | **Simulation** (fractions of simulated scenarios, not probabilities) | [`results_design_basis_extras.json`](results_design_basis_extras.json) |
| AIS-156 readiness after fixes | 7 MET · 0 GAP · 4 OPEN; module ₹18,686 with the fixes | **Design review on paper** + dated listings | [`results_ais156_fixes.json`](results_ais156_fixes.json) |
| Calibration method check | recovers the hidden values: 6 of 9 within 1.1 %, soc_gain −3.7 %, R_T_slope +11.5 %, R_ic_Ni −13 % (`selftest_calib_report.md`) | **Self-test on generated data**, not a measurement | [`bench/selftest_synthetic/`](bench/selftest_synthetic/README.md) |

## Why only 3 of 640? (13 Dec 2026, night)

- **Cascade** (`search_explained_study.py`, same verdicts as the search, 10.7 W/K): 640 → 360 carry the 140 A burst → 60 stay under 60 °C → 48 last the mission, new and aged → 8 fit 1.5 kg and 1 L → 7 in budget → 3 meet every target → 1 with no warning (R-B). Every one of the 633 rejections fails a named rule, and 448 of them are combinations an engineer would drop at a glance (air or PCM cooling, or 3–4 cells in parallel for a 140 A burst). All 7 survivors are one family, 4S5P P28A with liquid plates.
- **Widened search** (`search_extended_study.py`): adding three newer Molicel power cells from their data sheets (P30B, P45B, P50B) and a 7th cell in parallel gives 1,400 designs, of which 4 meet every target. The one new design is a 4S5P P30B, with warnings. Bigger 21700 cells break the mass, volume or 45 °C charge-window limits. The published counts are unchanged: the new cells are added for that study only.
- **Drop one rule:** switching off any single rule leaves at most 11 of 640 meeting every target. The scarcity comes from several limits binding at once, not from one harsh rule or a model error. Near misses: 12 designs fail exactly one rule, 51 fail two.
- Studio: two new panels under "Searching all 640 designs". Deck: slides 1, 8 and A3. Tests: `tests/test_search_explained.py` (4). **168 pass** in total.

## Six public datasets: the engine's equations on other cells (13 Dec 2026, night)

The bench calibrated one P28A cell. To see whether the physics holds on cells we never touched, `public_datasets_study.py` runs the engine's own equations on six public datasets from three countries. Each model is fitted on one cycle and scored on cycles it never saw. Nothing here changes a verdict.

| Dataset | Chemistry | What we used | Result |
|---|---|---|---|
| LG 18650HG2, McMaster (Canada), Kollmeyer et al. 2020 | NMC, 3.0 Ah | drive cycles at −20…40 °C; 2C and 0.5C discharges | 10 unseen cycles at 25 °C: **10.7 mV** median RMSE (8.1 mV above 20 % SOC); 40 °C 8.4 mV |
| Panasonic NCR18650PF, Wisconsin (USA), Kollmeyer 2018 | NCA, 2.9 Ah | drive cycles at −20…25 °C | 25 °C: 16.2 mV median |
| NASA randomized battery usage (USA), Bole et al. 2014 | LCO, 2.1 Ah | 16 cells, ≈ 27 °C vs ≈ 45 °C, ≈ 200 days | apparent Ea -0.179 to 0.023 eV |
| TUM Sony VTC5A (Germany), Wildfeuer et al. 2023 | NMC, 2.5 Ah | 6 matched cells, cycled at 5/20/35/50 °C | apparent Ea **0.136 eV** over 20–50 °C |
| Molicel INR21700-P42A, McMaster/Stanford (Canada/USA), Khan et al., Sci. Data 2025 | NMC high-power, 4.2 Ah, **same maker as our P28A** | high-rate pulses (to 8C) on 12 cells at 5/25/40 °C; 45-cell C/3 + pulse set | R(T) slope **0.0121 /K** (25–40 °C) vs our bench 0.0124; R spread 6.0 % vs our assumed 8 %; 8C vs 1C resistance -1.7 % |
| Samsung INR18650-20R, CALCE (USA), 2014 | NMC, 2.0 Ah | DST/FUDS/US06/BJDST at 0/25/45 °C | 4.7 mV (25 °C), 3.0 mV (45 °C); R0 +6.8 % from 25 to 45 °C |

- **Cell model (OCV + R(T) + one RC, as in `bess_platform.py`):** holds out of sample at 10–40 °C. Below 10 °C a single RC branch is too simple, and the pack is not designed for cold.
- **Resistance vs temperature:** HG2 gives 0.0156 /K over 10–40 °C; our bench value is 0.0124 /K. Carrying the 25 °C model to 40 °C without refitting gives 41.9 mV with our law and 46.0 mV without it. With the HG2 slope, R-B's 40 °C peak would be 55.17 °C instead of 55.8 °C.
- **Heat equation:** C and hA were fitted on LA92 only. On the held-out 2C discharge, I²R plus the polarization term (the engine's form) predicts a rise of 4.06 K against 3.67 K measured (+10.5 %). Ohmic heat alone gives 2.6 K (-29.2 %).
- **Ageing:** both measured activation energies sit below our band of 0.33–0.83 eV. With TUM's value, R-B's life at 40 °C would be 350 cycles instead of 184. We keep the band, because TUM's 20 % DOD cycling is gentler than a sortie.
- **Burst current (Molicel P42A, pulses to 8C ≈ 32 A per cell; R-B's burst is 28 A per cell):** fitted on one cell's pulse windows at 25 °C, as our bench pulse test does, the model predicts the voltage sag of the other cells to 5.6 % (25 °C) and 5.1 % at 40 °C with our R(T) law. Without the law it is 17.1 %. At 5 °C the error is 16.3 %; the pack is not designed for cold.
- **Measured cell spread in the Monte Carlo:** Molicel's 6.0 % instead of our 8 % moves R-B's worst-branch factor from 1.177 to 1.129 and its 40 °C peak by -0.86 K. We keep 8 %, the safe side.
- **Physics + learned correction:** a ridge correction trained on the physics residual moves HG2's unseen-cycle error only from 10.7 to 10.6 mV (10.6 mV with boosted trees). Nothing systematic is left that the data can teach.
- **State-of-charge estimator (a BMS function, `datasets/soc_ekf.py`):** an extended Kalman filter on the same model, started 30 points wrong with a 1 % current-sensor error, tracks SOC to 0.68 % RMS at 25 °C and 0.72 % at 40 °C on unseen cycles. Coulomb counting alone stays about 27.8 % off.
- **Reading:** the cell model, the heat equation and the ageing law hold, and the ageing law errs pessimistic. The resistance-temperature slope is cell-specific (−0.003 to 0.03 /K across the four public cells). Molicel's P42A matches our P28A bench value, but if a cell's resistance did not fall with heat (as on CALCE's 20R), R-B's 40 °C peak would be 59.02 °C instead of 55.8: under 60 °C, but inside the 3 °C margin. So bench test T3 is repeated for every new cell type.
- **India:** we looked for public cell measurements from Indian labs. The two sets we found (SR Engineering College and SR University, Warangal) are a MATLAB simulation and a re-packaging of NASA 2008 cells (168 discharges at 24 °C, 2 A). Neither is counted; see `india` in the results. Indian conditions enter through the 17-city IMD ambient scan.
- **Run it:** `python3 datasets/fetch_public_datasets.py` (about 1.6 GB, from the bsebench-org mirrors on Hugging Face, CC BY 4.0), then `python3 public_datasets_study.py` (about 2 min). Without the raw data, `reproduce.py` re-emits the committed `results_public_datasets.json`. Checks: `tests/test_public_datasets.py` (21 tests). Studio: new **Datasets** section with animated replays. Deck: A5, slides 1, 4, 10 and 11, still 20 pages.
- **Limits:** these are other cells, not the P28A. The HG2 temperature sensor is ±1 °C on the can. TUM reports chamber temperatures, with check-ups at 20 °C. NASA's cells are LCO.

## Charge, life and cooling evidence (13 Dec 2026, late)

Two gaps a reviewer could name: the charge time came from a fixed planning rule (1.30 h at 1 C for every design), and cycle life was one number per cell, so neither moved when the cooling, the ambient or the layout changed. Both now come from the same coupled model, each is checked against published data, and the most important cooling assumption is checked against a measurement. Additive: the 14 verdicts, the 640-design search and every earlier committed result are unchanged.

- **Thermally coupled CC-CV charge** (`charge_cccv` / `chargeCCCV`): the mission's cell equations run while charging, CC to 4.2 V, then CV, ending at C/20. A slow diffusion branch (τ 300 s, ASM; R<sub>d</sub> fitted) holds the CV taper. The BMS follows the P28A data sheet (v1.3): 8.4 A maximum at 23–45 °C, so above a 45 °C hottest cell the current falls back to the 2.8 A standard charge; it stops at 60 °C.
- **Checked against the P28A data sheet** ([`literature_checks_study.py`](literature_checks_study.py) → `results_literature_checks.json`): 2.8 A CC-CV to 50 mA takes 79 min on the sheet and 79.0 min in the model (R<sub>d</sub> fitted here); **5.6 A takes 53 min on the sheet and 54.7 min in the model (+3.1 %), predicted, not fitted**. Without the slow branch the model gave 68 / 40 min. τ from 150 to 600 s moves the 5.6 A prediction by +2 to +7 %.
- **Own bench, T6 (consistency only):** 1C on a hobby charger took 86.4 min with CC ending at 39 min (lead drop). With only the lead resistance fitted to the 39 min, the model gives 84.9 min if the charger stopped at C/10; the cut-off was not recorded, so this is not claimed as validation.
- **Duty-cycle life** (`duty_cycle_life` / `dutyCycleLife`): one sortie is the mission followed at once by a recharge that starts hot. The hottest-cell temperature sets an Arrhenius rate on the data-sheet anchor (500 cycles to 80 %). Nominal E<sub>a</sub> **0.38 eV** (Waldmann et al. 2014, J. Power Sources 262, 129: NMC/LMO 18650 cells cycled at 1C, branch above 25 °C), band 0.33 eV (Wang et al. 2011) to 0.83 eV (Cloos et al. 2024). No credit below 25 °C.
- **What it found, R-B at the 10.7 W/K design basis** ([`charge_life_study.py`](charge_life_study.py) → `results_charge_life.json`): 2 C from the post-mission state takes 47 min at 25 °C but **71 min on a 40 °C day**, because coolant 5 °C above ambient holds the hottest cell above the 45 °C window. **Coolant within 3 °C of ambient during charging brings it to 49 min** (charging-side interface requirement **IR-3**, acceptance test **AT-3**). Life: about **357 cycles on a 25 °C duty cycle and 184 on a 40 °C one** (band 55–210); coolant at +2 °C gives 208. **Cost per sortie** (module cost ÷ nominal cycles): ₹51 at 25 °C, ₹99 at 40 °C.
- **Is 10.7 W/K realistic?** A measured cylindrical-cell cooling coefficient for base cooling of an 18650 (Samsung 30Q) is at most 0.115 W/K per cell (J. Energy Storage 2022, "Thermal evaluation of lithium-ion batteries: defining the cylindrical cell cooling coefficient"); our FEM gives 0.226, because it treats the path through the can ends as ideal. Scaling the FEM's end paths by that ratio gives an **indicative 5.4 W/K** for top + bottom plates. There R-B reaches 60 °C at 612 s. So AT-1 is the decisive test, with a threshold now computed: **≥ 9.1 W/K at coolant +5 °C, ≥ 7.4 at +3 °C, ≥ 6.8 at +2 °C**. Fallback if the plates measure only 5.4 W/K: 93 % mission current (130 A burst) with coolant ≤ +2 °C keeps 3 °C and still delivers 192 Wh. Fins with a full gap filler (7.1 W/K indicative) add about 0.4 kg and would break R6.
- **Business, first users:** 90 electric teams reached the eBAJA SAEINDIA 2026 physical round with 60 V / 72 V packs (Autocar Pro, Jan 2026): each designs a pack every season. Slide 11 tile updated.
- **Thermal-propagation screening** ([`propagation_screening_study.py`](propagation_screening_study.py) → `results_propagation_screening.json`; AIS-156 item A10, still OPEN as a test): one inner cell releases the cell-body share of a measured 18650 runaway (NASA fractional thermal runaway calorimetry, Samsung 30Q: 69.3 kJ average, 81.4 kJ highest, 12 % through the can; swept to 33 %), 20 cell nodes, cold plates, neighbour conductance 0.05–1 W/K. **0 of 36 cases propagate through the can** (closest 20.4 °C below the 131 °C onset). The ejecta carry most of the heat: **about 4.4 kJ (≈ 8 % of the ejecta) on one neighbour brings it to onset**, so the vent path becomes interface requirement IR-4 with a single-cell trigger test AT-4.
- **System scope** ([`system_scope_study.py`](system_scope_study.py) → `results_system_scope.json`): with its own pump, radiator and reservoir, **0 of 640** designs meet ₹19,000 and 1.5 kg, at both plate values; the cheapest self-contained design is ₹19,713, 1.70 kg. Sharing the host's loop (IR-2) is a result, not an omission.
- **Animations (engine-driven, not drawn by hand):** *Watch one sortie* replays the mission and the immediate recharge (state of charge, current in and out, BMS phase: CC, fast-charge window fallback, CV taper, and the hottest cell against the 45 °C window and the 60 °C ceiling). *Watch it* animates the propagation screen on a top view of the 20 cells, with sliders for the heat through the can, ejecta landing on a neighbour, cell-to-cell coupling and plate value; its JavaScript twin of `screen()` matches the Python results (103.079 vs 103.0788 °C). A NEW link on the home page opens both. *Watch the search* (Studio, design-space section) checks every design in order, one dot each, grouped by cell and coloured by verdict, with a live funnel down to the designs that meet every target. *Head to head* (Quick Checker) flies designs A and B through the same mission from the runs on the page, trail coloured by hot-cell temperature, each stopping where its run stops.
- **Studio:** *Charge & life* tab (ambient, charge rate, coolant offset, new / end-of-life cells; sortie chart, coolant lever with cycles and ₹ per sortie, four designs side by side, the plate literature check). Header switch *Plates: 10.7 W/K design basis / 12.5 W/K optimistic* (also `studio.html?basis=10.7`).
- **Checks:** `tests/test_charge_life.py` (14 tests; **143 pass** in total at that point; 168 after the public-dataset and search tests), `web/test_parity_chargelife.js` (576 values, 0 mismatches), all three studies in `reproduce.py`. Deck still 20 pages (`deck/add_charge_life.py`, `deck/add_scope_and_headlines.py`, `deck/update_validated_numbers.py`), PDF exported with a 220 dpi image limit (about 3 MB).

## Final update (13 Dec 2026, evening): design-basis Monte Carlo, AIS-156 gaps closed

- **Monte Carlo at the 10.7 W/K design basis** ([`design_basis_extras_study.py`](design_basis_extras_study.py) → `results_design_basis_extras.json`): 94.0 % [91.3–96.7] of 300 simulated hot days stay under 60 °C (acceptance check A6, ≥ 90 %, still PASS) and 53.0 % keep 3 °C; 44.3 % / 20.7 % with the wider coolant range. The earlier 98.7 % / 75.7 % are the optimistic 12.5 W/K case. The 640-design search funnel at 10.7 W/K: 640 → 440 → 8 → 7 → **3 meet every target, only R-B with no warning**.
- **India check at the 10.7 W/K design basis** (same study): on the hottest-month average day 14 of 17 cities stay ≤ 57 °C at full current; Nagpur 92 %, Raipur 98 %, Ahmedabad 98 % need that much current to keep 3 °C (MARGINAL at full current). On the record day 15 of 17 need a derate and 12 reach 60 °C at full current; 20 of 640 designs survive 49 °C at full current, none within 1.5 kg and ₹19,000. At 12.5 W/K these were 16 / 14 / 10 and 36.
- **AIS-156 GAPs A3–A5 closed as costed design changes** ([`ais156_fixes_study.py`](ais156_fixes_study.py) → `results_ais156_fixes.json`): 5 MET · 3 GAP · 3 OPEN → **7 MET · 0 GAP · 4 OPEN**. Thermistor mux (A3); sensor trip **55.5 °C** from the worst hot-to-average offset over new/aged × 25/40 °C × 10.7/12.5 W/K (A4; the earlier 57.3 °C used only the new-cell 40 °C offset); pack fuse bolted on the + terminal (₹18,686, R7 PASS; with a holder ₹19,239, FAIL). The prospective short circuit (1.0–1.3 kA) exceeds a 1 kA MIDI fuse with a 1.5× factor, so **A5 stays OPEN** until a ≥ 2 kA fuse data sheet.
- Deck consistency pass (`deck/fix_deck_13dec.py`, 117 text / table / chart edits on 19 slides, layout unchanged): every headline number is at the 10.7 W/K design basis; every 12.5 W/K number is labelled as the optimistic case or the Studio view; the AIS-156 fixes are costed as a prototype-BOM addition (₹18,216 simulated module + ₹470 = ₹18,686).
- Fixed stale numbers a reviewer would catch: the design document's 5.15 and 5.16 tables still showed pre-bench values (59.5 °C MARGINAL, 58.19 / 59.46 °C), and the deck's Monte Carlo histogram caption showed pre-bench quantiles (54.8 / 58.1 / 60.1 °C).
- `tests/test_design_update.py` (6 tests; **129 pass**), both studies in `reproduce.py`.

## Bench calibration (11 Dec 2026)

One Molicel P28A (cell B-02; four cells for the DC-resistance spread) went through bench tests T1–T7 over five lab days (bench report [`bench/report/BESS-Twin_Bench_Test_Report_T1-T7.pdf`](bench/report/BESS-Twin_Bench_Test_Report_T1-T7.pdf); raw logger CSV files archived offline by the team). `bench/calibrate.py` fitted nine values; they are in [`calib.json`](calib.json) exactly as Section 10 of the report lists them, in SI units. `bess_platform.py` applies `calib.json` on import, so the CLI, every study and every committed `results_*.json` describe the calibrated module; the Studio, Quick Checker and 3D Lab start in the same state (`BESS_CALIB=none` and *Back to data-sheet values* give the pre-bench reference).

| Value | Data sheet / ASM before | Bench fit (`calib.json`) | Test |
|---|---|---|---|
| Q_cell | 2.80 Ah (DS) | **2.760 Ah** (logger CSV; the clamp / e-load reading is 2.748 Ah, logger current +0.45 %) | T1 |
| R25 | 20 mΩ (DS, 10 A / 1 s) | **17.08 mΩ** (current-edge extrapolation) | T4 |
| R_p, τ_p | 8 mΩ, 30 s (ASM) | **3.58 mΩ, 17.6 s** | T4 |
| soc_gain | 0.6 (ASM) | **0.39** (15 % SOC re-test; the 10 % run failed replay and is kept in `invalid/`) | T4 |
| R_T_slope | 0.015 /K (ASM) | **0.0124 /K** | T3 |
| cp_cell | 950 J/kg·K (ASM) | **1246 J/kg·K** (single-node fit, includes can-NTC lag) | T2 |
| R_ic_Ni, R_ic_CuNi | 3.0, 0.8 mΩ (ASM) | **3.23, 0.81 mΩ** | T5b |
| not written | cell_sigma (4 cells only), OCV table (default curve kept) | | T5a, T1 |

| R-B 4S5P low-loss | Pre-bench | **Bench-calibrated** |
|---|---|---|
| 40 °C day, new cells | 58.19 °C, 760.25 s, R4 MARGINAL (13 PASS · 1 MARGINAL) | **54.81 °C, 748.25 s, R4 PASS, 5.19 °C headroom (14 PASS)** |
| 25 °C, new cells (R5) | 187.04 Wh, 760.25 s | **188.97 Wh, 748.25 s** |
| End of life, 25 °C (R11) | 141.74 Wh, 600 s | **145.27 Wh, 600 s** |
| End of life, 40 °C (stress test) | 60 °C at 314.75 s (fails the mission) | **57.83 °C, finishes 600 s, MARGINAL (provisional)** |
| 640-design search, 40 °C, ₹19,000, 3 °C (12.5 W/K) | 0 meet every target | **7 meet every target** (3 of them with no warning; at the 10.7 W/K design basis 3, only R-B with no warning); cheapest ₹16,388 (4S5P P28A, Ni strip, standard BMS: C4 WARN 29 W); R-B has the most headroom |
| 300 simulated hot days (nominal ranges, 12.5 W/K) | 78.7 % under 60 °C, 31.7 % keep 3 °C | **98.7 % [97.3–99.7], 75.7 % [70.7–80.3]**; at the 10.7 W/K design basis **94.0 % [91.3–96.7], 53.0 %** |
| Wider coolant range (3–15 °C) | 32.7 %, 10.7 % | **56.0 %, 26.7 %** |
| Coolant offset that keeps 3 °C (full run) | ≤ 3.63 °C new; none aged | **≤ 7.41 °C new; ≤ 4.02 °C aged** |

**What holds and what is provisional** (`calibration_impact_study.py` → `results_calibration_impact.json`, nine variants):

- New cells, 40 °C: R-B passes R4 with the 3 °C margin in **every** variant checked: Q 2.748 Ah, cp 950 or 1100 J/kg·K, R25 18.0 or 18.8 mΩ (about B-02's 18.2 mΩ 1 s drop; the four cells' 2 s mean), the OCV curve rebuilt from T1, and the two pessimistic combinations — peak **54.8–56.7 °C**.
- Q_cell = 2.760 Ah is the logger fit; with the clamp value 2.748 Ah the run is 744.5 s instead of 748.25 s and the peak 54.82 °C. Both pass.
- Energy and run time use the generic OCV curve (the raw T1 CSV is not loaded into `calib.json`); with the OCV rebuilt from the T1 table the 40 °C run ends at 734.5 s (undervoltage) instead of 748.25 s, still far above 480 s and 100 Wh.
- **Aged cells, 40 °C: MARGINAL, bounded (12 Dec).** It completes in 7 of 9 variants; the two that reach 60 °C at about 320 s need cp 950 J/kg·K together with 18.0–18.8 mΩ. `bench/t2_sensor_lag_study.py` refits T2 with a second node for the Kapton-taped NTC: best fit at a 19 s sensor lag, cp 1150 J/kg·K (RMS 0.049 K against 0.075 K for one node). cp 950 would need a lag over 60 s, which fits the T2 curve more than twice as badly. Across the supported 1067–1246 J/kg·K and R25 up to 18.8 mΩ, aged R-B finishes 600 s at 57.8–59.8 °C (`bench/t2_sensor_lag.json`). Still open: the coolant offset (+5 °C, ASM), reversible heat and the use of one cell. Next: the radiator and cold-plate tests, then T2 again with thermal paste.
- Frozen predictions that missed and were re-fitted (by design): T2 +8.8 °C predicted at 5 A vs +3.7 °C measured (4.79 → 4.30 A on a resistor; replay after the fit 0.19 °C); T4 drops 91–92 mV at 50–100 % SOC vs the predicted 100–125 mV (re-test at 15 % SOC: replay 19.0 mV, limit 20 mV).
- Module-wide values: cp_cell, R_p, τ_p, soc_gain, R_T_slope and the busbar resistances are measured on the P28A and used for every cell in the library (as their ASM values were before); Q_cell and R25 apply to the P28A only.

## Independent cross-checks (7 Dec 2026)

The twin is a fast lumped model. The same R-B mission was run through open-source tools with more physics. Scripts and committed results are in [`crosscheck/`](crosscheck/); the 3D Lab and appendix Annexures 25–27 show them.

| Check | Tool | Result |
|---|---|---|
| Electrochemistry, one cell | PyBaMM DFN and SPMe, four published power-cell sets scaled to 2.8 Ah (analogue cells: no public P28A set). PyBaMM's cell heat is fed into the twin's own thermal network, so this checks heat generation, not the cooling model | Hot-day peak 58.0–60.6 °C with resistance matched to the 20 mΩ data sheet; twin 58.19 °C is inside. Run time 712–744 s vs twin 760 s. Energy cells cannot run the mission. |
| Full 4S5P circuit | liionpack, 40 random packs | Worst-cell heat factor p95 1.25 vs the twin's static 1.39: the twin is conservative. |
| Second electrochemical code | BattMo.jl P2D vs PyBaMM | 23 mV RMS on the same cell and pattern. |
| Module heat paths | 3D FEM (scikit-fem, up to 100,000 nodes) | Side plates give G 0.28–0.51 W/K (twin assumes 12.5). Plates under and over the cells give 8.0–10.7 W/K and a hottest cell of 55.2–57.6 °C. |
| Cold-plate bounds (10 Dec; calibrated 11 Dec) | `cooling_bounds_study.py`: R-B at 12.5 / 10.7 / 8.0 W/K plate conductance | Bench-calibrated: peak 54.81 / 55.80 / 58.03 °C, all finish; current for 3 K 100 / 100 / 96.0 %; coolant rise for 3 K ≤ 7.41 / ≤ 6.33 / ≤ 3.81 °C. (Pre-bench: 58.19 / 59.46 °C / cutoff at 316 s; 95.6 / 91.2 / 82.7 %; ≤ 3.63 / ≤ 2.12 °C / none.) The 3.6 °C spec holds only at 12.5 W/K. |
| Per-cell thermal network (10 Dec) | `thermal_network_study.py`, 20 cell nodes, own resistance, current share and polarisation, 300 draws | Reproduces the twin's average cell exactly; hottest cell p95 53.2 °C against the lumped rule's 54.81 °C bench-calibrated (pre-bench 55.8 °C against 58.19 °C) (about 2.4 K conservative). At FEM 8.0 W/K: 58.9 °C, no draw reaches 60 °C. Aged cells at 40 °C: 59.0 °C, run 600 s. Verdicts still use the lumped rule. |
| Coolant channel | OpenFOAM v1912 laminar CFD | Plate-side h 846–1461 W/m²K for an 8 × 3 mm channel at 0.5 L/min; local Nusselt number matches the Leveque solution. |

**Design consequence, now built into the twin:** R-B's two 4 mm cold plates sit under and over the cells (axial cooling), not on the sides. The envelope (104.5 × 84.4 × 93.2 mm, 0.82 L), the BOM and every 3D view use this layout. All of this is simulation with stated assumptions; none of these tools has a P28A parameter set, and the coolant offset still needs the bench test.

## Round 2 final, in one paragraph

> **Pre-bench reference.** The numbers in this section come from the engine on data-sheet and ASM values only (today: `BESS_CALIB=none`), before the bench calibration of 11 Dec 2026. For the calibrated module see [Bench calibration](#bench-calibration-11-dec-2026); pre-bench and calibrated values side by side are in `results_calibration_impact.json`.

For the nominal drone target (40 °C ambient, ₹19,000 module budget, 3 °C preferred headroom, original 140 A / 60 A mission, new cells): **of 640 designs searched, seven meet the module budget and avoid hard failures. Zero meet every selected target. R-B comes closest, with a simulated peak of 58.19 °C and 1.81 °C headroom. It misses the requested margin by 1.19 °C.** With end-of-life cells (80 % capacity, 1.5× resistance) on the same 40 °C day, R-B stops at the hot-cell ceiling at 314.75 s, before 480 s and 100 Wh; reducing current to 81.3 % completes the full run to cutoff (a revised mission; over the first 480 s the passing band is 79.5–83.3 %, e.g. 80 %), and no supported coolant temperature does. All of this is simulation (`python3 scenario_study.py`, `results_scenarios.json`); nothing has been measured on hardware.

## Final submission update (6 Dec 2026, engine v3.2.0)

> **Pre-bench reference.** The numbers in this section come from the engine on data-sheet and ASM values only (today: `BESS_CALIB=none`), before the bench calibration of 11 Dec 2026. For the calibrated module see [Bench calibration](#bench-calibration-11-dec-2026); pre-bench and calibrated values side by side are in `results_calibration_impact.json`.

- **Two named verdicts, one rule.** Every view now shows (i) the *selected mission* (chosen ambient, battery age, current and horizon) and (ii) the *fixed design requirements* at their own reference conditions (R3 at 25 °C, R4 at 40 °C, R11 end of life; original current). A design **qualifies** only if (i) meets and (ii) has no FAIL; it **meets every target** only if (ii) also has no WARN or MARGINAL. The Studio card, the finder, the smallest-change search, the Quick Checker, the printed review and the JSON all use this rule. Example: a 4S4P liquid-cooled design meets a 25 °C, 400 s / 80 Wh mission (102.80 Wh, 51.65 °C) but fails R4 at 40 °C, so it does not qualify.
- **No NaN in exports.** A value that was not computed is written as text ("not computed for this rule check") or `null`, never as a number or a pass.
- **Reproducible printed review.** Locks, the incremental cost cap, the installed budget and the owner's minimum burst current are saved in the JSON, the link (`#s=…&r=…`) and the one-page sheet, with a review ID (R2-…) beside the simulation ID (S2-…).
- **Desirability (12 Dec 2026):** [`DESIRABILITY.md`](DESIRABILITY.md): the evidence per user group (26 of 77 eBAJA teams failed technical inspection in 2025; 45 °C summers cut drone battery life; BMS and thermal design are named skill gaps) and the table for our own user-test results.
- **Technical feasibility (12 Dec 2026):** [`TECH_FEASIBILITY.md`](TECH_FEASIBILITY.md): R-B is 16.8 V (far below the 60 V DC limit), every key part except the Cu-Ni busbar has an Indian listing, and the radiator it needs (≥ 9 W/K new, ≈ 22 W/K aged, from 67 / 87 W of mission heat) is within what a measured slim 240 mm radiator delivers (≈ 17–45 W/K). New risk: that radiator weighs 564 g, not 250 g, so module plus loop is about 2.06 kg.
- **Business case (12 Dec 2026):** [`BUSINESS_CASE.md`](BUSINESS_CASE.md): price anchors (Simscape Battery commercial licence, €10,000 in-house cell characterisation), the Indian drone and EV-pack market, the draft Battery Pack Aadhaar as policy pull, unit economics and the gaps still open (no supplier quote, no paying user).
- **Per-cell simulation on the site (12 Dec 2026):** `engine.js` now has `cellNetwork`, the browser port of `thermal_network_study.py` (each cell's own resistance, current share in its parallel group and polarisation; seeded spread draws). `node web/test_parity_network.js` checks it against Python: 30 values, 0 mismatches. The home page, the Studio's 3D view and the 3D Lab colour every cell from it (scaled to the twin's average and hottest cell, so verdicts do not change). The home page also shows heat flowing into the cold plate, the mission as a climbing drone, sliders that re-simulate while you drag, and it now starts bench-calibrated like the other pages (before 12 Dec it ran on data-sheet values).
- **Remote user test (12 Dec 2026):** [`docs/usertest.html`](docs/usertest.html), live at `…/BESS-Twin/usertest.html`. Ten minutes, four tasks in the live Studio, no login; the tester sends a one-line result (role, answers, time per task, usefulness) back on WhatsApp. Nothing is stored on a server. Report results only as raw counts.
- **Evidence work that needs people is prepared, not claimed:** `docs/prep/USER_SESSION_FACILITATOR_SHEET.md`, `docs/prep/APPLICATION_OWNER_QUESTIONS.md`, `docs/prep/NOMINAL_SIZING_SHEET.md`, `bench/validate_external.py` (frozen prediction, held-out comparison), `bom_sensitivity.py` (dated listings), `docs/prep/TEAM_CHECKLIST_13DEC.md`.
- Current results, commands and counts: `CALIBRATION_UPDATE.md` and [Repeatable](#repeatable-how-to-check-it-yourself) below (older pre-bench reports are in the git history).

## Final release (3 Dec 2026): one decision, two linked pages

> **Pre-bench reference.** The numbers in this section come from the engine on data-sheet and ASM values only (today: `BESS_CALIB=none`), before the bench calibration of 11 Dec 2026. For the calibrated module see [Bench calibration](#bench-calibration-11-dec-2026); pre-bench and calibrated values side by side are in `results_calibration_impact.json`.

Everything below is software-only simulation (engine v3.1). Screenshots `docs/screenshots/23`–`30` (23 and 25 recaptured bench-calibrated on 12 Dec 2026, so they show the calibrated numbers rather than the text of this section); current test report in [`CALIBRATION_UPDATE.md`](CALIBRATION_UPDATE.md).

- **One verdict contract in both engines** (`verdictContract` / `verdict_contract`). Thresholds are inclusive with a 1e-9 guard only: 479.75 s fails the 480 s floor, 480.00 s meets the duration check alone. Reaching the 60 °C ceiling at any step fails and wins a same-step tie. Early stops keep their actual time and Wh. The finder's old 1 s tolerance is gone; every committed historical result is unchanged.
- **Two horizons, shown side by side:** *First 480 s* (task window) and *Full run to cutoff* (historical). Nominal counts are the same in both (640 / 440 / 8 / 7 / 7 / **0**); R-B is 1.19 °C short over the full run and 0.70 °C short over the first 480 s.
- **Current range** (Studio → Decide). Aged R-B at 40 °C, first 480 s: **79.5 % to 83.3 %** passes. At 75 % it delivers 95.16 Wh at 54.85 °C (misses the energy floor); at 80 %, 100.50 Wh at 56.13 °C (meets); at 85 %, 105.72 Wh at 57.47 °C (misses the headroom). Any current other than 100 % is labelled a revised mission; aircraft feasibility stays unknown unless the owner enters a minimum current.
- **Break my design:** R-C → R-B switches only the busbar: +₹1,068, −1.06 °C peak, no requirement changes status, so the verdict stays MARGINAL. The money buys margin, not approval.
- **Smallest change that meets the original mission:** one-component swaps, then the least-cost qualifying design, with locked inputs and an extra-cost cap (module or installed). Nominal: none qualifies; two nearest alternatives with shortfall, plus a separately labelled revised mission (95.6 %).
- **Which assumption would change this decision?** Coolant rise above ambient: new R-B, full run, crosses at 3.63 °C (model assumes 5 °C); first 480 s at 4.19 °C; aged R-B has no supported solution in 2–15 °C.
- **Cost boundary:** module ₹18,216 / 1.434 kg; with a dedicated loop ₹21,541 / 1.744 kg (pump ₹1,425 / 60 g + radiator ₹1,900 / 250 g); host-supplied loop: incremental cost and parasitic power unknown. R7 stays module-only.
- **Decision record:** *Print / Save PDF* (one page) and *Download review (JSON)* come from the same evaluated scenario. A versioned scenario (v2) and its ID (e.g. `S2-f0ccd769` for the nominal case) are identical in the Studio, the Quick Checker and `python3 decision_study.py`. The Studio opens the same scenario in the checker (`checker.html#s=…`), which shows the limiting rule with actual value, threshold, unit, signed margin, component and evidence, and links back. Old `#p=` passport links and older exports still open, with every filled default disclosed.
- **Evidence:** `results_decision.json`; `node web/test_parity_decision.js` (139 comparisons at that milestone, 165 now; 0 mismatches); `tests/test_decision.py` (23 tests). Sample review and its printed sheet: `docs/prep/sample_review_S2-f0ccd769.json`, `docs/prep/sample_review_S2-f0ccd769.pdf`.

![Decision card beside the 3D module](docs/screenshots/23-decision-hero.png)

![Current range, aged R-B, first 480 s](docs/screenshots/25-current-range-aged-480s.png)

**Temperatures, kept apart.** *Ambient* is the air around the module. *Coolant* is the liquid loop, assumed 5 °C above ambient (ASM). The *estimated hottest cell* is screened against a **60 °C ceiling chosen by the team (DES)**: the P28A data sheet's 60 °C is an *ambient* discharge limit, not a cell-temperature limit. The 3 °C headroom is the project's preferred screening margin, and the 55 °C derate indicator is an estimated hottest-cell temperature 5 °C below that ceiling. Each cell's data-sheet basis is recorded in `TDIS_BASIS` (bess_platform.py, web/engine.js).

## The Studio in detail

> **Pre-bench reference.** The example numbers in this section (the features are current) come from the engine on data-sheet and ASM values only (today: `BESS_CALIB=none`), before the bench calibration of 11 Dec 2026. For the calibrated module see [Bench calibration](#bench-calibration-11-dec-2026); pre-bench and calibrated values side by side are in `results_calibration_impact.json`.

**BESS-Twin Studio** (https://rahulkumar200410.github.io/BESS-Twin/, also `/studio.html`) is one offline page (fonts and engine embedded). It **opens on one question, "Does this module meet my mission on a 40 °C day?"**: a mission bar (product, ambient, battery age, module budget, required headroom, *Reset to nominal*), an interactive 3D view of the selected module (orbit, zoom, iso/front/top, explode, click a part, labelled 2D plan fallback) and, beside it, the count of designs that meet every selected target (0 of 640 for the nominal drone target) with R-B as the closest design. Selecting a part shows its role, parameters with units and DS/CALC/ASM/DES evidence tags; the cold plate shows the coolant assumption behind the hot-day verdict (3.63 °C needed against 5 °C assumed, new cells). A mission replay (play, pause, scrubber) drives the 3D colouring, the readout and the chart cursor from one simulation record; spatial colouring is marked illustrative because the model computes only the hottest cell and the rest. **Compare battery age** pins R-B and overlays new (760.25 s, capacity exhausted) and end-of-life (thermal cutoff at 314.75 s) on one time axis with a 480 s marker and a scrubber. Changing an input marks the result stale and re-searches automatically; an older search can never overwrite a newer one. The mission bar's **New / End-of-life** selector applies the selected age to the search, ranking, runtime, energy, hottest-cell estimate, stop reason, charts, both what-if actions and the JSON export, and changing it re-runs the search. A **pinned R-B table** shows new and end-of-life side by side at 25 °C and the selected ambient, under the same mission and cooling assumption, so a change in ranking cannot be mistaken for the effect of ageing. The what-ifs are recomputed for the selected age: *Reduce mission current* (new cells 95.6 %; end-of-life 81.3 %, 113.8 A / 48.8 A, with the new-cell setting shown stopping at 318.5 s) and *Keep full mission current* (new cells: coolant 3.63 °C above ambient; end-of-life: **no supported solution** within the 2–15 °C range, cost unknown, budget feasibility unverified). The Confidence section adds the cooling-assumption comparison (78.7 % vs 32.7 % below the ceiling, 31.7 % vs 10.7 % keeping 3 °C), and the AI section adds the equal-budget comparison (21 runs each: active learning 441/441, even 3 × 7 grid 438/441 on R-B). Definitions used everywhere: *hard failure* = FAIL verdict; *warning* = WARN; *marginal thermal* = under the ceiling but inside the 3 °C margin; *meets every selected target* = no FAIL (budget included), completes ≥ 480 s and ≥ 100 Wh without reaching the ceiling, and keeps the requested headroom. The historical `n_clean` count (3) means no FAIL and no WARN; those three designs are still thermally MARGINAL. Temperature gaps are written in °C on the Studio and the deck and in K in the engineering documents; for a difference, 1 K = 1 °C.

![BESS-Twin Studio opening view: the 40 °C question, mission bar, 3D R-B module and 7 of 640 designs meeting every nominal target (bench-calibrated)](docs/screenshots/15-review-hero.png)

![R-B exploded (deck slide 6): BMS, sense harness, 8 NTC thermistors (2 per series group), Cu-Ni busbars, 20 Molicel P28A cells (4S5P), cold plates under and over the cells, coolant ports, enclosure; mass and cost per part](docs/screenshots/22-module-anatomy.png)

![Cold plate selected: role, parameters with evidence tags and the coolant assumption behind the hot-day verdict](docs/screenshots/16-coldplate-inspector.png)

![R-B pinned: new against end-of-life at 40 °C on one time axis, cursor at the aged end of run, 600 s (simulation, bench-calibrated)](docs/screenshots/18-age-new-vs-eol.png)

![Pinned R-B, new against end-of-life at 25 and 40 °C (simulation)](docs/screenshots/13-pinned-new-vs-eol.png)

![What-if for end-of-life cells at 40 °C (bench-calibrated): full current peaks at 57.83 °C (2.17 °C headroom); 96.6 % current restores the 3 °C margin (57.00 °C)](docs/screenshots/14-whatif-aged.png)

**New in the Studio: India summer check and battery passport.** The same engine runs R-B's full mission, 3 °C-margin derate and 1C charge at 17 Indian cities' hottest-month average and all-time record temperatures (IMD climate tables). On an average day (hottest month's mean daily maximum) at full mission current, 8 of 17 cities stay ≤ 57 °C, 8 more stay under 60 °C inside the 3 °C margin and 1 (Nagpur) reaches 60 °C, so 9 need a mission current scale below 100 %. On record days all 17 need a scale below 100 % (down to 46 % in Jaipur), and 15 reach 60 °C at full current. None of the 640 searched designs stays under 60 °C at 49.0 °C and full mission current, so the BMS derate per city is the answer, not a bigger battery. The passport section fills the design-side fields of India's draft Battery Pack Aadhaar (MoRTH, 30 Dec 2025): descriptor data and a dynamic-data baseline, with a QR code that reopens the design; the BPAN itself is left to the producer. CLI: `python3 bess_platform.py --climate "R-B 4S5P low-loss"`.

**New: live mission simulator on the home page.** The site opens on a home page that runs the same engine (`web/engine.js`) in the browser: pick R-B, R-C, 2a or the air-cooled baseline, the ambient temperature, new or end-of-life cells, the cold-plate conductance (twin 12.5 W/K or the FEM's 10.7 / 8.0 W/K), the mission current and the coolant offset, and the 140 A burst mission is re-simulated and replayed with a verdict, the peak, run time, energy and the current that keeps 3 °C headroom.

**New: AIS-156 readiness, FEM-bounded cooling and the sensing offset (design doc 5.15).** Bench-calibrated, at the 3D FEM's cooling values new R-B on a 40 °C day peaks at 55.80 °C (PASS) at 10.7 W/K, now the design basis, and 58.03 °C (MARGINAL, 96 % current keeps 3 °C) at 8.0 W/K; at the twin's optimistic 12.5 W/K it is 54.81 °C. Against eleven AIS-156 pack and BMS items the design has 5 MET, 3 GAP and 3 OPEN. The three gaps are cheap fixes: the BQ76920 reads only one of the eight thermistors (route the rest to the MCU), a sensor on an average cell reads 2.7 K below the hottest cell (trip at 57.3 °C on the sensor), and there is no pack fuse in the BOM. CLI: `python3 bess_platform.py --ais "R-B 4S5P low-loss"`.

**Target finder and what-if actions (software only).** *Find a design that meets my target* takes a product, an ambient temperature, a battery condition (new or end-of-life), a module budget (₹) and the thermal headroom you need, searches every supported configuration (640 drone, 960 scooter, 1,120 backup designs) with the same engine and checker (`targetFinder` in web/engine.js, `target_finder` in bess_platform.py; `web/test_parity_finder.js` compares them) and reports the counts within budget, without hard failure, both, completing the mission, and meeting every selected target, then the lowest-cost qualifying design or the closest one. Regression values are in `tests/test_scenarios.py` and `web/finder_check/check_finder.py`.

**Reusability proof.** `python3 reuse_study.py` runs the same engine, checker and search on three products over *reduced* spaces (Cu-Ni busbar and passive balancing only: 160 drone, 240 scooter, 280 backup designs; the drone's full 640-design search is `python3 bess_platform.py --search`, and the Studio finder searches the full 640 / 960 / 1,120 spaces) with their own missions and limits: the 4S drone module (R-B, liquid cooling), a 13S 48 V e-scooter pack (13S10P P28A, liquid, 1.30 kWh per 38-min mission, 7.98 kg) and a 13S home-backup module (13S18P P28A, natural air, 1.96 kWh over 2 h). Only the configuration changes. The two new missions and limits are stated assumptions.

![AI co-pilot: where cooling meets the simulated 57 °C target, learned in 21 simulations](docs/screenshots/10-ai-copilot.png)

> **Status, stated plainly.** Every result here is simulated, checked against published P28A data, or calibrated on our own bench (one P28A cell, T1–T7; [`bench/`](bench/BENCH_TEST_GUIDE.md)). A usability test with 2 external testers was run on 11 Dec 2026 ([`DESIRABILITY.md`](DESIRABILITY.md) §4). Cooling is sized at the 3D FEM's 10.7 W/K and handed to suppliers as interface requirements with acceptance tests AT-1 / AT-2 ([Cooling design basis](#cooling-design-basis-and-interface-requirement)); values that rest on an assumption keep their `ASM` tag until a test replaces them.

![BESS-Twin overview: a rotating 3D model of R-B (54.8 °C at the 40 °C peak, bench-calibrated); cell colours are illustrative, from the lumped model's two temperatures](docs/screenshots/01-overview.png)

BESS-Twin puts the data that normally lives in separate spreadsheets (cell datasheet, thermal estimate, BMS datasheet, CAD sketch, price list) into **one tagged parameter set**. That set feeds electrical, thermal, cell-variation, end-of-life, protection, balancing, geometry and cost models. A checker then judges **12 requirements and 12 interface rules**, and every result is traced to the requirement, assumption, model and bench test behind it.

Worked example: a 14.4 V burst-power module of Molicel P28A cells for a hybrid heavy-lift drone (engine-generator hybrid with its own coolant loop) or a hybrid-vehicle auxiliary supply (140 A for 20 s every 300 s on a 60 A base load).

---

## The demonstration

Demo video tools: `docs/prep/video/` has the Playwright recorder (`rec.py`), the caption and card builder (`make.py`), the narration script and `add_presenter.sh`, which overlays the presenter clip and voice for the Round 2 MP4.

The dashboard has two pages. Everything below is computed live in the browser by the same equations as the Python engine.

**Overview.** R-B, the closest design, in 3D (drag to rotate); the colouring is illustrative (the model has one lumped node plus a hot-cell factor, not a per-cell map), with a live datasheet table, the search and confidence figures, and a log of what the checker caught.

![Overview: R-B datasheet and confidence figures](docs/screenshots/02-overview-spec-and-confidence.png)

![What the checker caught](docs/screenshots/03-overview-checker-log.png)

**Module checker.** Two designs side by side. Change the cell, series and parallel count, busbar, cooling, balancing, BMS and the duty cycle, and every number, rule and 3D view updates in about 0.25 s.

![Module checker: design A (R-B: all 14 checks PASS, bench-calibrated) against design B (baseline, 4 FAIL)](docs/screenshots/05-checker-A-vs-B-3d.png)

![Every requirement and rule, with its reason](docs/screenshots/06-rule-checks.png)

**Search and confidence.** All 640 combinations in about 2 s, then 300 random draws of every assumption.

![Search of 640 designs: cost against mass, limits drawn, trade-off front](docs/screenshots/07-search-640-designs.png)

![Probability of passing across 300 draws of every assumption](docs/screenshots/08-confidence-300-samples.png)

**Traceability and bill of materials.**

![Traceability table and bill of materials in rupees](docs/screenshots/09-traceability-and-bom.png)

---

## Evaluation criteria, end to end

| Criterion | Weight | What it asks | Where to look | Still open |
|---|---|---|---|---|
| [Problem understanding](#1-problem-understanding-15) | 15 % | Clear application, scope, requirements | Design doc §2, overview page | Mission and limits R4–R8, R11, R12 are our assumptions |
| [Desirability](#2-desirability-15) | 15 % | Value to a user, relevance | Design doc §3.3, §10, `DESIRABILITY.md` §4 | Usability test with 2 external testers (11 Dec); neither from a battery or drone team |
| [Technical feasibility](#3-technical-feasibility-20) | 20 % | Simple, safe, achievable with the time, data and resources | `bess_platform.py`, `bench/`, design doc §8, §9 | Logger firmware untested on hardware |
| [Engineering quality](#4-engineering-quality-15) | 15 % | Sound calculations, assumptions, system interactions | Design doc §4, §6, §7, checker log | Lumped thermal model |
| [Prototype & evidence](#5-prototype--evidence-15) | 15 % | Working demonstration or model with **measurable and repeatable results** | This page, `reproduce.py`, `results*.json` | No own bench measurement yet |
| [Innovation](#6-innovation-10) | 10 % | Creative but understandable improvement over the starting design | Design doc §5.5–5.9 | Components are known; the workflow is the contribution |
| [Business viability](#7-business-viability-10) | 10 % | Value in cost, performance, safety, usability, scalability | Design doc §10 | Prices are hypotheses |

### 1. Problem understanding (15 %)

- **Application and scope.** One module of 16–20 cells (3 to 15 in series, any parallel count). Full packs, high-voltage isolation, CFD and abuse testing are out of scope, as the brief asks. [Design doc §2](BESS-Twin_Design_Document.md).
- **Duty cycle M1.** 140 A for 20 s at the start of every 300 s on a 60 A base load, run until a limit trips. Run at **25 °C**, on a **40 °C day** and at **end of life** (80 % capacity, 1.5× resistance).
- **Twelve requirements.** Hot cell below 60 °C at 25 °C and 40 °C (R3, R4); at least 100 Wh and 480 s (R5); same at end of life (R11); mass at most 1.5 kg (R6); cost at most ₹19,000 (R7); 1C charge at most 1.5 h (R8); envelope at most 1 L (R12); plus rating, peak current, hardware protection and sensor-fault detection (R1, R2, R9, R10).
- **The challenge in the brief, and the answer.** Data spread across disciplines → one tagged parameter set. Trade-offs between energy, temperature, charge time, safety, size and cost → one checker over all of them. Cell variation and ageing that propagate to the system → a Monte Carlo of current sharing between parallel cells, and an end-of-life run. Limited tools and data → a pure-Python engine and an offline page, with a one-day bench plan on one cell.

### 2. Desirability (15 %)

- **Who.** Student EV, eBAJA and drone teams (no licensed multi-physics tools); early-stage battery and drone engineers (cell, cooling, busbar and BMS decided in separate spreadsheets); reviewers and judges (cannot see why a design was chosen).
- **What they get.** A model that runs in a browser in seconds with every assumption visible; one coupled check across subsystems; a trace from each requirement to its evidence.
- **Mistakes caught before parts are ordered.** In this study alone: a reference design that fails at end of life, a PCM that does not fit between the cells, a cell whose charge window cannot take a 40 °C day, a 15 A cell proposed for a 28 A branch, a BMS power path that dissipates 29 W, a sense resistor that would have defeated the BMS overcurrent range.
- **Tested.** Two external testers (one professor, one student) used the Studio on 11 Dec 2026 and finished all 7 tasks without help; their comments led to three fixes in the Studio and 3D Lab ([`DESIRABILITY.md`](DESIRABILITY.md) §4).

### 3. Technical feasibility (20 %)

- **No licences, no installs.** `bess_platform.py` is pure Python. The dashboard is one HTML file that works offline.
- **Fast.** On the machine used: five designs in about 3 s, the 640-design search in about 14 s in Python (about 2 s in the browser), 300 uncertainty samples in about 25 s in Python (about 2 s in the browser).
- **Achievable validation.** One day, one cell at a time, 5 A or less, with student-lab kit: [`bench/BENCH_TEST_GUIDE.md`](bench/BENCH_TEST_GUIDE.md), an ESP32 + INA226 logger with its own safety relay ([`bench/logger/`](bench/logger/WIRING.md)), and `calibrate.py` to turn the logs into calibrated values.
- **Safe.** Charging uses the manufacturer's 4.20 V setpoint; the logger is a separate backup trip that opens a relay above 4.25 V (end of the 4.20 ± 0.05 V tolerance), below 2.5 V or above 60 °C. Bench procedure: fuse, fire-resistant tray, never unattended. The simulation raises warnings only; hardware protection (BQ76920 thresholds, checked by rule C11) is the safety layer. Design doc §8.
- **Affordable.** R-B module ₹18,216 and 1.434 kg, within the ₹19,000 module budget; with the vehicle-side cooling loop ₹21,541 and 1.744 kg. Whether the vehicle already supplies a loop is a design-review question for the vehicle integration / thermal lead.

### 4. Engineering quality (15 %)

- **Models.** Electrical (OCV, temperature- and charge-dependent resistance, one polarization branch), thermal (cell node, PCM enthalpy node, coolant sink), cell variation (20,000-draw Monte Carlo per design), end of life, protection, balancing, geometry, mass and cost. Design doc §4, with hand calculations beside each.
- **Every value is tagged** `DS` (datasheet), `ASM` (assumption) or `calibrated`.
- **Interface conflicts found by the checker** (12 rules, C1–C12):

| Rule | Finding |
|---|---|
| R11 | The v2 pick (4S4P, liquid) runs 472 s at end of life against 480 s required |
| R4 | The same design stops at 310 s on a 40 °C day |
| C2 | Worst parallel branch carries 40.7 A against a 35 A rating |
| C12 | 100 g of PCM needs 130 cm³ molten; the gaps between 16 cells hold 124 cm³ |
| C5 | Molicel P42A reaches 45.6 °C during a 1C charge on a 40 °C day against its 45 °C charge limit |
| C2 | Samsung 30Q (15 A cell) would carry 28 A per branch |
| C4 | Standard BMS path dissipates 29 W at 140 A against a 15 W budget |
| C11 | A 1.5 mΩ shunt would need 234 mV; the BQ76920 maximum is 100 mV |

- **Margins are never rounded up.** A hot-cell margin under 3 K is shown as `MARGINAL`, never `PASS`, because it is inside the model's own uncertainty.
- **Self-checks** run on every engine run (design doc §6.3): see the repeatability table below.

### 5. Prototype & evidence (15 %)

*Working demonstration or model with measurable and repeatable results.*

**The demonstration** is the live dashboard and the screenshots above. **The model** is `bess_platform.py`, run from the command line.

#### Measurable: what is measured, for three designs on the same duty cycle

Twin default plates (12.5 W/K, optimistic). At the 10.7 W/K design basis the 40 °C row reads: v2 pick 60 °C at 320 s (R4 FAIL), end of life 476.75 s; R-B 55.80 °C, 4.20 °C headroom, PASS.

| Indicator | Baseline (4S4P, air) | v2 pick (4S4P, liquid) | **R-B (4S5P, liquid)** |
|---|---|---|---|
| Usable energy at 25 °C | 67 Wh, stops at 255 s (60 °C ceiling) | 147 Wh, 600 s | **189 Wh, 748 s** |
| Hot-cell peak at 25 °C | 60.0 °C (limit hit) | 46.0 °C | **41.3 °C** |
| 40 °C day | stops at 123 s | finishes 600 s, peak 58.9 °C (MARGINAL) | **finishes 748 s, peak 54.8 °C (PASS, 5.2 °C headroom)** |
| End of life, 25 °C | 164 s, 44 Wh | 477 s, 114 Wh (R11 FAIL) | **600 s, 145 Wh** |
| Charge time at 1C | 1.30 h (planning rule) | 1.30 h (planning rule) | 1.30 h planning rule; **1.44 h measured on our bench (T6)**, 0.06 h (4 %) under the 1.5 h limit (R8 PASS) |
| Mass (module) | 961 g | 1201 g | 1434 g |
| Size | 0.59 L | 0.66 L | 0.82 L, 139 Wh/kg, 242 Wh/L (nominal 198.7 Wh with Q 2.760 Ah) |
| Cost (module) | ₹10,545 | ₹15,960 | ₹18,216 |
| Checker | 4 FAIL, 2 WARN | 1 FAIL, 2 WARN, 1 MARGINAL | **0 FAIL, 0 WARN, 0 MARGINAL (14 PASS)** |

Energy, temperature, charge time, mass, size and cost are all indicators the brief names. They come from [`results.json`](results.json) and [`results_recommended.json`](results_recommended.json), bench-calibrated (pre-bench values: git history and `results_calibration_impact.json`).

#### How sure: probability of passing, 300 random draws of every assumption

| Requirement | v2 pick | R-C (nickel busbar) | **R-B (Cu-Ni busbar)** |
|---|---|---|---|
| R3 hot cell at 25 °C | 100 % | 100 % | **100 %** |
| R5 energy and run time | 100 % | 100 % | **100 %** |
| R11 end of life | 0 % | 100 % | **100 %** |
| R4 under the 60 °C ceiling on the 40 °C mission (12.5 W/K) | 43 % | 94.7 % | **98.7 %** [97.3–99.7] (94.0 % at 10.7 W/K) |
| All four together | 0 % | 94.7 % | **98.7 %** |
| R4 with the full 3 °C headroom (12.5 W/K) | 3.7 % | 50.3 % | **75.7 %** [70.7–80.3] (53.0 % at 10.7 W/K) |

These are fractions of simulated scenarios under stated ranges, not measured probabilities. With the wider, literature-informed coolant range (3–15 °C instead of 3–7 °C above ambient), R-B's two figures fall to **56.0 %** and **26.7 %** (`results_uq_RB_lit_conservative.json`). Bench-calibrated cell inputs are drawn around their fitted values (cp 0.76–1.00 ×, R25 0.97–1.10 ×, R_p 0.84–1.68 ×, …; basis in `bess_platform.py` UQ_CAL_FACTORS); the coolant offset, cold-plate conductance and cell spread keep their ASM ranges. Pre-bench: 78.7 % / 31.7 % (wider range 32.7 % / 10.7 %). End-of-life and revised missions are not covered by this study.

Only the hot-day verdict is genuinely uncertain. It is driven by the coolant offset (r = +0.62), the cooling strength (−0.53) and the cell-to-cell spread (+0.50), so those are the next things to measure; the cell tests are done.

#### Repeatable: how to check it yourself

```
python3 reproduce.py            # about 16 min (994 s here, bench-calibrated): regenerates and compares every committed results_*.json except results_test_value_RB.json, plus literature_calibration.json, then 4 parity tests
python3 reproduce.py --quick    # skips the slow studies (640-design search, uncertainty, LFP, reuse)
```

Output on a clean run (verified, 12 Dec 2026, bench-calibrated release):

```
calibration in force: calib.json (9 values)

PASS   five reference designs (section 5.2-5.4)  [2.2 s]
PASS   design-space exploration (5.5)  [2.7 s]
PASS   recommended candidates (5.6, 5.7)  [2.0 s]
PASS   model against published P28A data (9.5)  [0.7 s]
PASS   640-design search (5.8)  [15.9 s]
PASS   uncertainty study, R-B, 300 samples (5.9)  [20.1 s]
PASS   AI co-pilot, R-B cooling region meeting the 57 C target, validated on 441 runs (5.13)  [1.7 s]
PASS   India climate check + BPAN-ready passport, R-B, 17 cities (5.14)  [10.3 s]
PASS   AIS-156 readiness, FEM-bounded cooling, sensing offset, R-B (5.15)  [0.5 s]
PASS   uncertainty, R-B, wider literature coolant range  [20.2 s]
PASS   uncertainty study, R-C, 300 samples  [20.5 s]
PASS   uncertainty study, 2a, 300 samples  [17.6 s]
PASS   paired McNemar / Holm comparison  [57.8 s]
PASS   scenario study: finder, new vs end-of-life, what-ifs, cost boundary  [30.4 s]
PASS   equal-budget AI comparison (21 runs each, 441 reference)  [3.6 s]
PASS   LFP as data, home backup  [51.0 s]
PASS   one engine, three products  [127.6 s]
PASS   decision study: horizons, current range, coolant crossing, smallest change, two named verdicts, scenario and review IDs  [74.3 s]
PASS   BOM price sensitivity with dated listings (R-B vs R-C)  [0.6 s]
PASS   extra studies: aged-cell current derate, R-B vs R-C trade  [82.4 s]
PASS   coolant offset from published radiator conductances (refs 31, 32)  [0.3 s]
PASS   P28A resistance fitted to published discharge data (Battery Mooch)  [104.4 s]
PASS   per-cell thermal network (20 nodes) vs the lumped hot-cell rule, FEM G, end of life, BMS heat  [71.8 s]
PASS   R-B at twin vs FEM plate conductance: peak, current and coolant rise for 3 K  [1.0 s]
PASS   bench calibration impact: pre-bench vs calib.json, cp / Q / R25 / OCV variants  [159.7 s]
PASS   test_parity.js
         10 designs, 1048 numeric comparisons, largest relative difference 4.38e-4, verdict mismatches 0 · calibration calib.json
PASS   test_parity_lfp.js
         LFP parity: 2 designs, 31 numeric comparisons, largest relative difference 1.22e-4, verdict mismatches 0 · calibration calib.json
PASS   test_parity_finder.js
         finder / scenario parity: 35 comparisons, 0 mismatches · calibration calib.json
PASS   test_parity_decision.js
         decision parity: 165 comparisons, 0 mismatches · calibration calib.json

ALL RESULTS REPRODUCED in 994 s
```

| Why the results repeat | Evidence |
|---|---|
| Deterministic engine | Two consecutive runs write byte-identical `results.json` (and tables) |
| Seeded randomness | Monte Carlo seed 1 (20,000 draws per design), uncertainty seed 7 (300 samples). The same generator is implemented in Python and JavaScript, so both give the same numbers |
| Two independent implementations agree | Python and browser engines: 1,048 core values, bench-calibrated in both engines (largest relative difference 4.4e-4), 31 LFP values, 35 finder / scenario values and 165 decision values; every verdict identical, and the search, uncertainty study and finder identical |
| Built-in physics checks | Thermal node against its closed-form solution: 37.8407 °C against 37.8402 °C (0.0005 K). Time step 0.25 s against 0.05 s: 147.13 Wh against 147.12 Wh. Energy balance: 0.03 Wh residual on 14.95 Wh of losses. 4S8P against 4S4P: 312 Wh against 147 Wh, 34.8 °C against 46.0 °C, as it must be |
| Checked against published data and our bench | At 0.56 A the calibrated model gives 2.760 Ah; our T1 measured 2.748 Ah (clamp) and an independent test of four P28A cells 2.745–2.787 Ah (pre-bench model: 2.800 Ah). With every cell at the manufacturer's **minimum guaranteed** 2.50 Ah, R-B still meets R5 and R11 (171 Wh; 133 Wh at end of life) |
| Calibration method checked | On generated self-test logs in `bench/selftest_synthetic/` (labelled as generated, not measurements), `calibrate.py` recovers the known answers: capacity 0.0 %, R25 +1.1 %, R_p −0.5 %, τ −0.7 %, heat capacity +0.1 %, soc_gain −3.7 %; weakest R_T_slope +11.5 % and R_ic_Ni −13 % (small temperature gap, 4 strips) |

The comparison with published data also exposed two real model gaps (it loses no capacity at high current, and none in the cold). They are written up in design doc §9.5 and bounded by the worst-case run above. Do not use the model below about 15 °C: the bench tests ran at 23–41 °C, so cold behaviour is still untested.

#### Still to be measured, and how (the honest part)

- Our own bench day is done for the cell (one P28A, T1–T7; [Bench calibration](#bench-calibration-11-dec-2026)). **Not measured yet:** the coolant rise above ambient and the cold-plate conductance; both are now written as interface requirements with acceptance tests AT-1 and AT-2 ([Cooling design basis](#cooling-design-basis-and-interface-requirement)), the cell-to-cell spread (needs ≥ 30 cells), a built module, and an aged cell. T2 should be repeated with thermal paste under the NTC and 20 min of heating, because the fitted heat capacity includes sensor lag.
- Usability test: 2 external testers (one professor, one student) on 11 Dec 2026, on the pre-bench site; both finished all 7 tasks without help ([DESIRABILITY.md](DESIRABILITY.md) §4).

### 6. Innovation (10 %)

We do not claim liquid cooling, PCM, or active balancing as new. The contribution is the workflow around them:

- **A checker that steers the design.** It rejected the earlier 4S4P candidate (476.75 s at end of life against 480 s at the 10.7 W/K design basis; 476.5 s at 12.5 W/K; 471.5 s pre-bench) and led us through a cell and layout search to R-B, which with the bench calibration meets every nominal target with the most headroom.
- **Search of all 640 combinations** (480 in round 1 with a 3-cell library; a 4th cell, Samsung 40T, was added in round 2 and found to pass none of the 160 new combinations). 7 fit the module budget with no hard failure, all 4S5P P28A with liquid cooling. At the 10.7 W/K design basis 3 of them meet every target (all Cu-Ni busbar) and only R-B has no warning; at the optimistic 12.5 W/K all 7 keep the 3 °C headroom (pre-bench: none did). Two sit on the cost, mass and hot-day-margin front.
- **Probability, not just pass or fail.** Bench-calibrated, at the 10.7 W/K design basis R-B stays under the ceiling in 94.0 % of simulated hot days and keeps the 3 °C margin in 53.0 % (44.3 % / 20.7 % with the wider coolant range); at the optimistic 12.5 W/K 98.7 % / 75.7 % (pre-bench 78.7 % / 31.7 %). The Cu-Ni busbar buys about 25 points of the margin share, and about 1.23 °C of simulated headroom at 10.7 W/K (1.12 °C at 12.5 W/K), for ₹1,068. The study also ranks which bench test to run first.
- **Ablation.** Taking the PCM out keeps the same 143 Wh and 600 s at 25 °C, costs about 7 K of temperature margin, and saves 123 g and ₹1,425. At 40 °C the 35 °C PCM is already molten, so it does not help there either.
- **One engine in two places,** Python and browser, with a parity test.
- **New chemistry as data.** The A123 ANR26650M1-B LFP cell was added as one library entry (its own OCV curve and its 55 °C upper discharge figure, whose basis the data sheet does not state; DC resistance, 0 °C charge limit, OCV and price are ASM). On the 48 V home-backup mission LFP runs cooler (41.2 °C) and has an estimated cost per rated cycle about 31 % lower under stated assumptions, but none of its 88 designs meets the 20 kg / 15 L limits (`lfp_study.py`, technical appendix Annex 22). The published 640-design search keeps the original four cells.
- **A loop from bench to model.** Bench logs in, calibrated values out, results re-tagged.

### 7. Business viability (10 %)

- **Demand.** User test, 11 Dec (2 external testers): both would use it (4/5); verdict found unaided in 1.5–2 min. Informal walkthroughs, Dec 2026: 13 more eBAJA team members, professors, faculty and batchmates tried the live site and said they would use it (verbal, not recorded). Raw forms: `docs/usertest/`; details in [`DESIRABILITY.md`](DESIRABILITY.md).
- **Unit economics.** Near-zero cost to serve (one offline HTML file, no server); calibration service ₹25k per cell type, 78.4 % margin before labour and equipment. Direct cost of a calibration = the ₹5,400 bench day; one avoided wrong prototype is ₹10,545–₹20,473 of parts plus days of build and test.
- **Go-to-market.** First pilot: NIT Raipur eBAJA team (W7) → 90 eBAJA teams via SAEINDIA → paid Team / Start-up tiers.
- **Tata fit.** Pre-hardware front end: the design record we check can feed a Battery Aadhaar / predictive-BMS system such as Tata Elxsi MOBIUS+ [24]; partner or licensing path.
- **Market context** (context, not our addressable market): India's BMS market was about USD 280 million in 2024 and is forecast to reach about USD 700 million by 2029; eBAJA SAEINDIA 2026 ran 90 electric teams, up from 8 when it started. The comparable commercial tool, MATLAB with Simscape Battery, lists at USD 330 + USD 330 per year academically and needs Simulink and Simscape too. PyBaMM is free, so the paid value has to come from the workflow, not the solver. Sources in design doc §12.
- **Offer (hypotheses, not findings).**

| Tier | Who | Price |
|---|---|---|
| Free | students, teaching | ₹0, open source |
| Team | student and research teams | ₹10–20k / year |
| Start-up seat | battery, drone and EV firms | ₹28.5–57k / year |
| Calibration | anyone with cells or logs | ₹25k per cell type |

- **Scaling.** The same parameter store handles larger series and parallel counts; new cells are one library entry; the BQ769x0 variant is chosen from the series count. A 96S pack needs isolation and contactor models this version does not have.
- **Market and scenario.** India battery-simulation software: US$42.5 M (2025) → US$109 M (2030) ([MarketsandMarkets, India battery simulation software](https://www.marketsandmarkets.com/Market-Reports/geography/battery-simulation-software-market/India)). Reachable: (222 e-2W + 95 DGCA drone makers) × ₹57k + 90 eBAJA teams × ₹20k ≈ ₹2.0 cr/yr. 3-year scenario (ASM): FY27 3+5+3 paying, ₹2.8 L revenue, ₹0.16 L direct cost, 94 %; FY28 8+12+6 paying + 100 design records, ₹8.8 L, ₹0.32 L, 96 %; FY29 16+20+10 paying + 300 design records, ₹18.6 L, ₹0.54 L, 97 % (deck slide 11). Formula, written once: subscriptions FY29 = 16 × ₹42.75k + 20 × ₹15k + 10 × ₹25k ≈ ₹12.3 L; design records via the partner channel = records × ₹3k × 70 % (the partner keeps 30 %), i.e. 100 → ₹2.1 L and 300 → ₹6.3 L; revenue is counted net of the partner share, so the margin deducts only our direct cost (hosting nil, calibration consumables), never the partner share a second time. FY28 = ₹6.7 L + ₹2.1 L = ₹8.8 L; FY29 = ₹12.3 L + ₹6.3 L = ₹18.6 L. Labour and support time are excluded (stated assumption).
- **Open.** Prices and adoption are hypotheses; a Van Westendorp price test comes next. `INTERVIEW_KIT.md` holds the Van Westendorp questions and decision rules.

---

## Case-study key points

| Key point in the brief | Where |
|---|---|
| Manageable scope | Design doc §2.2 |
| Application, requirements, operating conditions | §2.1–2.3 |
| Cells, connections, temperature control, sensing, protection, controls | §4, §8 |
| Datasheets, calculations, simulation, safe low-voltage experiments | §4, §6.3, §9 |
| At least two options against a starting design | §5.1–5.6 (five reference designs, six variants, two finalists) |
| Measured indicators: energy, temperature, charge time, mass, size, cost | §5.2–5.6, table above |
| Assumptions, sources, safety precautions, results, limitations | tags throughout, §8, §11, §12 |
| Prototype or visual demonstration, next step | Dashboard, §5.6, §11 |
| Configure, visualise, analyse, compare | Dashboard, §3 |
| Parameters exchanged between subsystem models | §3.1 |
| Interface conflicts and limit violations | §6, checker log above |
| Traceability | §7, `results*.json`, dashboard |

## Run it

```
python3 bess_platform.py                                   # five reference designs -> results.json (calib.json applied on import)
BESS_CALIB=none python3 bess_platform.py                   # the same on the pre-bench reference (data-sheet and ASM values)
python3 calibration_impact_study.py                        # pre-bench vs calib.json and nine cp / Q / R25 / OCV variants -> results_calibration_impact.json
python3 bess_platform.py --config configs/recommended.json # your own designs (JSON)
python3 bess_platform.py --search                          # all 640 combinations
python3 bess_platform.py --config configs/recommended.json --uq "R-B 4S5P low-loss"   # uncertainty
python3 bess_platform.py --evidence                        # model against published P28A data
python3 reproduce.py                                       # re-run everything and compare
node web/test_parity.js                                    # browser engine against Python engine
node web/test_parity_lfp.js                                # same check on two LFP designs (31 values)
node web/test_parity_finder.js                             # finder, four new/aged cases, what-ifs: browser vs Python (35 values)
node web/test_parity_decision.js                           # horizons, current range, smallest change, coolant crossing, two named verdicts, scenario and review IDs (165 values)
python3 decision_study.py                                  # -> results_decision.json
python3 scenario_study.py                                  # finder (new / end-of-life), four cases, what-ifs, cost boundary -> results_scenarios.json
python3 ai_baseline_study.py                               # equal-budget AI: 21 runs each, 441 reference -> results_ai_baseline.json
python3 web/build_dashboard.py                             # rebuild the dashboard after editing web/
python3 web/build_studio.py                                # rebuild BESS-Twin Studio (inlines web/engine.js)
python3 -m pip install pytest hypothesis                   # once
python3 -m pytest tests/                                   # 190 tests (about 10 minutes; they pin the pre-bench reference, see tests/conftest.py)
python3 reuse_study.py                                     # three products, reduced spaces (160 / 240 / 280 designs) -> results_reuse.json
python3 lfp_study.py                                       # LFP (A123 ANR26650M1-B) on the home-backup mission, 88 designs -> results_lfp.json
python3 paired_study.py                                    # R-B vs R-C vs the 4S4P candidate on the same 300 draws (exact McNemar, Holm) -> results_paired.json
python3 web/finder_check/check_finder.py                   # finder and what-ifs vs independent brute force (needs node + playwright + Chrome)
node web/test_parity_network.js                            # per-cell network: browser vs Python (30 values)
python3 web/release_check/check_release.py [--server]      # real-browser release checks, incl. defects A-D and the demo replay
python3 web/release_check/capture_readme_shots.py          # recapture the README screenshots from the bench-calibrated pages
python3 bench/t2_sensor_lag_study.py                       # T2 refit with the sensor lag modelled -> bench/t2_sensor_lag.json (about 2 min)
python3 bom_sensitivity.py                                 # dated listings vs estimated BOM -> results_bom_sensitivity.json, tables_bom_sensitivity.md
python3 bench/validate_external.py selftest                # held-out comparison pipeline (self-test on generated data)
python3 extra_studies.py                                   # extra stress tests on R-B -> results_extra.json
python3 coolant_offset_literature.py                       # coolant offset bounded with published radiator tests -> results_coolant_lit.json
node web/test_quickcal.js                                  # in-browser bench calibration vs bench/calibrate.py (self-test set)
python3 design_basis_study.py                              # cooling design basis 10.7 W/K, interface requirement, acceptance tests
python3 literature_calibration.py                          # cell R fitted to a published independent test -> literature_calibration.json
open bess_studio.html                                      # the demo: offline, any browser; press "Find a design that meets my target"
```

Open `bess_studio.html` for the Studio, or `bess_dashboard.html` (online: `docs/checker.html`) for the quick module checker. `#checker` opens the checker view directly.

## Layout

| Path | What it is |
|---|---|
| `bess_platform.py` | The engine: models, checker, traceability, search, uncertainty. Applies `calib.json` on import (`BESS_CALIB=none` for the pre-bench reference). |
| `calib.json`, `calibration_impact_study.py`, `results_calibration_impact.json`, [`CALIBRATION_UPDATE.md`](CALIBRATION_UPDATE.md) | The bench calibration (cell B-02, T1–T7), what it changed and how robust each conclusion is. |
| `web/benchcal.py`, `web/calibration_in_force.js`, `tests/conftest.py` | The same calibration in the built pages and the Node parity tests; the unit tests pin the pre-bench reference. |
| `reproduce.py` | Re-runs and compares every committed `results_*.json` except `results_test_value_RB.json`, plus the three browser-Python parity tests. Tables (`*tables*.md`) are written but not compared; numbers typed into the deck and docs are checked only where a test names them. |
| `scenario_study.py`, `results_scenarios.json`, `tests/test_scenarios.py`, `web/test_parity_finder.js` | The selected-condition finder (new / end-of-life), the four R-B cases, both what-ifs per age, the cooling-assumption comparison and the module vs system cost boundary, with regression tests and Python-browser parity. |
| `ai_baseline_study.py`, `results_ai_baseline.json` | Equal-budget AI check: 21 even-grid runs against 21 active-learning runs, scored on 441 reference simulations, for R-B and R-C. |
| `docs/index.html`, `docs/studio.html`, `bess_studio.html` | The Studio, built by `web/build_studio.py`. `docs/` is what GitHub Pages serves; the Studio is the home page. |
| `docs/checker.html`, `bess_dashboard.html` | The quick module checker, built by `web/build_dashboard.py` (same dark-blue theme, fonts embedded). |
| `lfp_study.py`, `results_lfp.json`, `web/test_parity_lfp.js` | LFP added as data: the backup-mission study and its Python-browser parity check. |
| `paired_study.py`, `results_paired.json` | Paired comparison of designs on the same Monte Carlo draws. The designs share draws, so the right test is exact McNemar, not an independent z-test. |
| `web/finder_check/` | Independent brute-force references (Node) and the browser check of the target finder and what-if actions. |
| `deck/` | **Submit only `Arthav_BESS TWIN_NIT Raipur.pdf`** (Grad Partners naming: Leader's First Name_Team Name_Institute Name; it replaces the earlier 10-slide file of the same name). Cover + 10 solution slides + Appendix A1–A9 (pages 12–20); PDF 3.8 MB, under the 5 MB limit (the PPTX is the editable source, 5.8 MB). Rebuild: `deck/make_deck_figures.py`, then `deck/update_deck.py` on the original PPTX, then `deck/add_field_evidence.py` (field evidence, references 33–36), `deck/add_t2_refit.py`, `deck/add_web_update.py`, `deck/add_business_evidence.py` (references 37–38), `deck/add_feasibility.py` and `deck/add_desirability.py` (references 39–41). Before upload run `python3 deck/verify_deck.py "deck/Arthav_BESS TWIN_NIT Raipur.pdf"` (links, QR codes with zbarimg, key numbers, stale text, name and size). Older decks (`Final_10_10`, `Final_11_9`, `BESS-Twin_Technical_Appendix`) are superseded and must not be submitted. |
| `extra_studies.py`, `results_extra.json` | Extra stress tests on R-B: one open cell in a parallel group, the ageing path and its 40 °C crossing, a hot start after a 1C charge, a ±20 % tornado, and the firmware derate schedule. Shown in the Studio under *Stress tests* and in Appendix A6. |
| `literature_calibration.py`, `literature_calibration.json` | Electrical-side literature calibration: one-cell energy to 3.2 V at 10–30 A against a published independent test fits cell R at 22.9 mΩ (data sheet 20 mΩ). A pre-bench study (runs on data-sheet values); the engine now uses the bench R25 of 17.08 mΩ; the fit is reported as a second, more pessimistic bound (slide 10, A6, Studio). The coolant offset stays ASM. |
| `coolant_offset_literature.py`, `results_coolant_lit.json` | Coolant offset (the top driver) bounded with published 240 mm radiator tests: bench-calibrated R-B's ~66 W (new) / ~90 W (end of life) gives 2–5 / 2–6 °C above ambient, so the model's 3–7 °C range is supported; the 3 °C margin needs about 10 W/K with new cells and about 24 W/K with aged cells; keeping the 3 °C headroom needs a radiator of about 25 W/K. Still a bound from other hardware; the loop test decides. |
| Studio *Your own cell or mission* | `#mine` in the Studio: add a cylindrical NMC/NCA or LFP cell from its data sheet (range-checked, with plausibility warnings) and it joins the review and the target finder; or describe your own product (series count, mission, six limits) and it becomes a fourth product, *My product*. Everything entered is tagged user-entered (ASM) and kept in that browser only. |
| `web/quickcal.js`, `web/test_quickcal.js` | In-browser bench calibration (Studio, *Your own cell, mission or bench data* → 3): load T1/T3/T4 CSV logs or a `calib.json` from `bench/calibrate.py`; capacity, R25, its rise at low charge and its fall with temperature are fitted with the same method as `calibrate.py` (`node web/test_quickcal.js`: 0 differences on the synthetic set) and every verdict re-runs. Synthetic data is labelled as such; nothing is stored. |
| Studio compare picker | *Compare two designs* can now set this design against any preset, the same design with another cell or cooling, or one more / one fewer cell in parallel. |
| Studio *Download mission data (CSV)* | Design console: the simulated hottest-cell temperature and pack voltage at 40 °C and 25 °C ambient, 1 s steps, with the design, mission and any calibration in the header. |
| Studio *Judge tour* | Button in the Studio menu (or open `docs/studio.html#tour`), in English or Hindi: an 8-step guided walk through finder → R-B on a hot day → aged pack → derate fix → stress tests → evidence. |
| `bess_studio.html` | BESS-Twin Studio: the redesigned single-page console (live design editor, 640-design map, Monte Carlo with confidence intervals and Holm comparison, cycle life, runaway-onset context (not a check), traceability). Built from `web/studio_src.html` + `web/engine.js`; works offline. |
| `docs/screenshots/` | The screenshots on this page. |
| `web/` | Studio and checker sources (`studio_src.html`, `dashboard_src.html`), JavaScript engine, parity tests, build scripts, embedded fonts. |
| `configs/` | Design files for the exploration and the final candidates. |
| `bench/` | Bench test guide, `calibrate.py`, ESP32 logger firmware and wiring. `bench/report/`: the real bench report and logs. `bench/selftest_synthetic/`: generated data with known answers that checks the calibration method (not measurements). |
| `results*.json`, `*tables*.md` | Output of the runs quoted in the design document. |
| [`BESS-Twin_Design_Document.md`](BESS-Twin_Design_Document.md) | Requirements, models, results, checker, traceability, safety, validation plan, business case, limitations, sources. |
| [`INTERVIEW_KIT.md`](INTERVIEW_KIT.md) | Interview script, timed usability tasks in the Studio, pricing questions. |
| [`bench/QUICK_CELL_TEST.md`](bench/QUICK_CELL_TEST.md) | One-cell, 5 A, one-hour test with model predictions written before the test. |

## Limitations

1. The thermal model is lumped. The hot cell comes from a simulated current-sharing spread, not from geometry; the colours in the 3D view show the model's two temperatures (hot cell and the rest), not a per-cell map.
2. Resistance, polarization, heat capacity and busbar resistance are now bench-fitted on one cell (B-02); the heat capacity includes sensor lag. PCM data, convection and the end-of-life factors are still assumptions; the cold-plate conductance is sized at the FEM's 10.7 W/K and the coolant rise is an interface requirement; both are to be verified by acceptance tests AT-1 / AT-2 before a module is built. Absolute temperatures may be off by a few kelvin; rankings and trends are more reliable than absolute values.
3. Bench-calibrated, at the 10.7 W/K design basis R-B meets every nominal target for new cells (55.80 °C, 4.20 °C headroom on the 40 °C day) and 3 of 640 designs qualify (7 at the optimistic 12.5 W/K). With end-of-life cells at 40 °C it finishes 600 s at 58.87 °C at 10.7 W/K (57.83 °C at 12.5 W/K), MARGINAL; across the heat capacities the T2 data supports (two-node fit, 1067–1246 J/kg·K) and resistances up to 18.8 mΩ the peak stays 57.8–59.8 °C, and the coolant rise behind it is fixed by interface requirement IR-2b. A derate rule cuts the burst when the estimated hot cell passes 55 °C; hardware protection stays the safety layer.
4. Costs are small-quantity list prices converted at ₹95 per US dollar, ±30 %.
5. Safety: this is a design aid, not a certification claim. No ASIL level is claimed. Thermal runaway is not simulated; 60 °C is the team's hottest-cell screening ceiling (DES). The 75.2 K gap (55.8 °C peak at the 10.7 W/K design basis; 76.2 K at 12.5 W/K) to a 131 °C class-level runaway onset is context, not a check.

6. A second published check is qualitative only: one P28A at 35 A in still air. Bench-calibrated, the model predicts about 97 °C against the independently reported ≈ 100 °C (on data-sheet values it predicted about 135 °C, 30–35 °C hotter); the 0.06 W/K still-air path is still ASM. The liquid-cooled module's temperature error remains unknown. Capacity (within 2 %) remains the quantitative check.

The full list, with risks and next steps, is in design doc §11.

## Deploying

The site is static. It is live on GitHub Pages at https://rahulkumar200410.github.io/BESS-Twin/ (Settings → Pages → Deploy from a branch → `main` → `/docs`). `docs/index.html` and `docs/studio.html` are the Studio, `docs/checker.html` the checker; rebuild them with `python3 web/build_studio.py` and `python3 web/build_dashboard.py`. Vercel: import the repository with no framework and no build command; `vercel.json` sets the output directory to `docs/`.
