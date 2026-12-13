# BESS-Twin: checking a battery module design before building it

TELIPORT Season 4, Case Study 2. Version 3.2 (engine 3.2.0), bench-calibrated 11 Dec 2026.

Worked example: a burst-power module of Molicel P28A cells for a heavy-lift drone or a hybrid-vehicle auxiliary supply.

Files that go with this document:

| File | What it is |
|---|---|
| `bess_platform.py` | The engine: electro-thermal model, cell-variation Monte Carlo, end-of-life scenario, geometry, bill of materials, checker, traceability and sensitivity sweeps. Runs any design given as JSON. Pure Python, no packages, about 8 s for five designs. |
| `bess_dashboard.html` | The same engine in the browser, as one offline file with two pages. **Home** shows a rotating 3D model of the closest design, R-B, with its cells coloured by simulated temperature as a 40 °C mission plays back, plus the key results and how the platform works. **Module checker** configures two designs (cell, series and parallel counts, busbar, cooling, balancing, BMS) and the mission. It compares curves, rule checks, 3D module views, traceability and bill of materials, searches all 640 designs, runs the uncertainty study and loads a calibration file. |
| `web/engine.js`, `web/test_parity.js` | The dashboard engine and a test that runs it against the Python engine. On 10 designs, 202 numbers agree (1,045 values across all 8 studies in `reproduce.py`) to within 0.05 %, and all verdicts match. The uncertainty study and the 640-design search give identical results in both engines. |
| `configs/*.json` | Design files: the design-space exploration and the final candidates. |
| `reproduce.py` | Re-runs the five studies behind sections 5 and 9.5, the 640-design search and the uncertainty study, and the browser parity test, and compares each with the committed results. Exit code 0 means everything reproduced. |
| `bench/calibrate.py`, `bench/BENCH_TEST_GUIDE.md`, `bench/make_synthetic.py` | The bench-to-model loop. CSV logs go in, `calib.json` comes out, and the platform tags the replaced values as calibrated. |
| `bench/logger/` | ESP32 + INA226 logger firmware that writes those CSV files at 10 samples/s and opens a backup relay above 4.25 V (the charger itself is set to the data sheet's 4.20 V), below 2.5 V or above 60 °C, with a serial-to-CSV script and the wiring. Not yet tested on hardware. |
| `INTERVIEW_KIT.md` | Script, timed tasks and pricing questions to test desirability and willingness to pay. |
| Submission deck (`deck/Arthav_BESS TWIN_NIT Raipur.pdf`) | 20 pages: cover and solution slides 1–11, appendix A1–A9 on pages 12–20. |
| `results*.json`, `*tables*.md` | Output of the runs quoted here, bench-calibrated (`calib.json`). Sections 5.1–5.17 quote the pre-bench reference (`BESS_CALIB=none`); 5.18 and 9.6 give the calibrated values. |
| `calib.json`, `calibration_impact_study.py`, `results_calibration_impact.json` | The nine values fitted on cell B-02 (bench report `BESS-Twin_Bench_Test_Report_T1-T7.pdf`, Section 10), applied on import by `bess_platform.py`, and the pre-bench vs calibrated comparison with nine sensitivity variants (5.18). |

Each number carries a tag. **DS** means it is from a datasheet, **CALC** means we calculated it, **calibrated** means it was fitted to our own bench test (one Molicel P28A, cell B-02, tests T1–T7, section 9.6), and **ASM** means it is our assumption and nobody has measured it yet. Since the bench calibration the cell model is measured; the cooling loop (coolant offset above ambient, cold-plate conductance), the cell-to-cell spread and the end-of-life factors are still ASM. Results that rest on ASM values rank designs against each other; absolute temperatures stay provisional until the cooling-loop tests.

---

> **Bench calibration (11 Dec 2026). This supersedes every result in the box below and in sections 5.1–5.17.**
> - `calib.json` = Section 10 of the bench report (cell B-02): Q_cell 2.760 Ah, cp_cell 1246 J/kg·K, R25 17.08 mΩ, R_p 3.58 mΩ, τ_p 17.6 s, soc_gain 0.39, R_T_slope 0.0124 /K, R_ic_Ni 3.23 mΩ, R_ic_CuNi 0.81 mΩ. cell_sigma was not written (4 cells); the OCV table is not loaded (generic curve kept). `bess_platform.py` applies it on import; every committed `results_*.json` is regenerated with it.
> - **R-B, new cells, 40 °C:** 54.81 °C peak, 5.19 °C headroom, 748.25 s, 191.0 Wh; R4 PASS; 14 PASS, 0 MARGINAL, 0 WARN, 0 FAIL (pre-bench 58.19 °C, 760.25 s, R4 MARGINAL). Holds in all nine sensitivity variants (54.8–56.7 °C; 5.18).
> - **Finder, nominal target (12.5 W/K, the Studio view):** of 640 designs, 440 within budget, 7 with no hard failure, **7 meet every selected target**, 3 of them with no warning; **at the 10.7 W/K design basis 3 meet every target, only R-B with no warning (5.20)**; cheapest ₹16,388 (4S5P P28A, Ni strip, standard BMS, C4 WARN); R-B has the most headroom (pre-bench: 0 meet every target).
> - **R-B, end of life, 40 °C (stress test):** finishes 600 s at 57.83 °C, MARGINAL (pre-bench: 60 °C at 314.75 s). With cp 950 J/kg·K and the measured 1–2 s resistance it reaches 60 °C at about 320 s, but a two-node refit of T2 (sensor lag 19 s) gives cp 1150 J/kg·K and supports only 1067–1246; across that range and R25 up to 18.8 mΩ it finishes 600 s at 57.8–59.8 °C (`bench/t2_sensor_lag_study.py`). The cooling loop is still ASM.
> - **Uncertainty** (300 draws; calibrated inputs drawn around their fitted values, cooling loop and spread at ASM ranges): at the 10.7 W/K design basis **94.0 % [91.3–96.7] below the ceiling, 53.0 % keep 3 °C** (44.3 % / 20.7 % with the 3–15 °C coolant range); at the optimistic 12.5 W/K 98.7 % / 75.7 % (56.0 % / 26.7 %). See 5.20.
> - **Q_cell** is the logger fit (clamp 2.748 Ah: 744.5 s, 54.82 °C, also PASS); energy and run time use the generic OCV curve (OCV rebuilt from T1: 734.5 s, still PASS).
> - Tests: 190 automated tests (they pin the pre-bench reference, `tests/conftest.py`); 4 parity scripts in the calibrated state (1,048 + 31 + 35 + 165 values, 0 mismatches); `reproduce.py` regenerates every committed result from `calib.json`.

> **Pre-bench reference (Round 2 final, December 2026).** The box below is kept as written before the bench calibration.
> **Round 2 final corrections (December 2026). These supersede any older wording below.**
> - **Finder result, nominal target** (40 °C ambient, ₹19,000 module budget, 3 °C preferred headroom, 140 A / 60 A mission, new cells): of 640 designs searched, seven meet the module budget and avoid hard failures. Zero meet every selected target. R-B comes closest, with a simulated peak of 58.19 °C and 1.81 °C headroom. It misses the requested margin by 1.19 °C. "Recommended design" below means *the closest design selected for study*, not a design that meets every target. The historical count "3 clean" means no FAIL and no WARN; those three are still thermally MARGINAL.
> - **End of life at 40 °C** (80 % capacity, 1.5× resistance) is an additional combined stress test; R11 still checks end of life at 25 °C. R-B: new 25 °C 760.25 s / 187.04 Wh / 45.38 °C; end-of-life 25 °C 600.00 s / 141.74 Wh / 49.83 °C; new 40 °C 760.25 s / 189.79 Wh / 58.19 °C; end-of-life 40 °C 314.75 s / 83.84 Wh / about 60.00 °C, thermal cutoff before 480 s and 100 Wh. What-ifs for that case: 81.3 % current completes the full run to cutoff (over the first 480 s the band is 79.5–83.3 %) (revised mission; the new-cell 95.6 % stops at 318.5 s); no supported coolant offset does (`scenario_study.py`).
> - **Temperatures.** The P28A data sheet's 60 °C is an *ambient* discharge limit. The engine's 60 °C is a *hottest-cell screening ceiling* chosen by the team (DES); the 3 °C headroom is the preferred screening margin; the 55 °C derate indicator is an estimated hottest-cell temperature. Wherever this document says "cell limit", read "hottest-cell screening ceiling".
> - **Uncertainty** results are fractions of simulated scenarios under stated ranges (R-B, new cells, 40 °C, original mission, 300 draws): 78.7 % below the ceiling and 31.7 % keeping 3 °C with the 3–7 °C coolant range; 32.7 % and 10.7 % with the 3–15 °C range.
> - **AI at equal budget** (`ai_baseline_study.py`): with 21 runs each, an even 3 × 7 grid called 438 of 441 reference points correctly on R-B (1 false pass, 0.008 °C over the 57 °C line; 2 false fails), active learning 441 of 441; R-C 440 vs 441. "Safe" below means "met the simulated thermal target".
> - **Published-data check at 35 A**: in this one high-current, still-air, single-cell comparison the model predicted a higher temperature; the liquid-cooled module's temperature error remains unknown.
> - **Runaway gap** (72.8 °C = 131 °C class-level onset − 58.19 °C simulated peak) is context, not a pass/fail check.
> - Tests: 118 automated tests (89 earlier + 29 added). `reproduce.py` regenerates and compares every committed `results_*.json` except `results_test_value_RB.json`.

## 1. Summary

**Bench calibration first (11 Dec 2026).** One Molicel P28A (cell B-02) went through bench tests T1–T7, and the nine fitted values (`calib.json`) now drive every result. R-B meets every selected target for new cells on a 40 °C day (54.81 °C, 5.19 °C headroom, 748.25 s; 14 PASS), and 7 of the 640 searched designs do. The aged-cell 40 °C result (57.83 °C, MARGINAL) is bounded by a two-node refit of T2 (57.8–59.8 °C across the supported heat capacity, `bench/t2_sensor_lag_study.py`) and stays provisional on the cooling loop until it is measured. Details and robustness: 5.18; bench results: 9.6. The text below tells how the design was reached on data-sheet and assumed values, before the bench day.

When you change one thing in a battery module, several others move. More current changes temperature, voltage sag, ageing and cost. More parallel cells change mass, size and cost. A different cooling method changes all of them, plus the space inside the enclosure. The information needed to judge this is spread over cell datasheets, a thermal estimate, a BMS datasheet, a CAD sketch and a price list, and small teams usually keep these in separate spreadsheets.

BESS-Twin puts them into one tagged parameter set. That set feeds these models:

- electrical
- thermal
- cell-variation
- end-of-life
- protection
- balancing
- geometry
- mass and cost

A checker then compares the results with 12 requirements and 12 rules. It says which ones fail and why, and traces every result back to a requirement, a component, an assumption, a model and the test that would confirm it. The checker is also what drives the design. In this study it led us through five steps:

1. **The v2 reference design did not survive its own checker.** v2 recommended 4S4P with liquid cooling and no PCM. It finishes the 25 °C mission with 143 Wh, but the v3 checks show three problems:
   - It fails R4, stopping at 310 s on a 40 °C day.
   - It fails the new end-of-life requirement R11: at 80 % capacity and 1.5 times the resistance, it runs 472 s against 480 s.
   - It carries two interface warnings: the worst parallel branch takes 40.7 A against a 35 A rating (C2), and the BMS dissipates 29 W (C4).
2. **Mechanical checks found a conflict we had missed.** The 100 g of PCM in Option 2 needs 130 cm³ once molten, but the foam between 16 cells holds only 124 cm³ (C12).
3. **Exploring the design space took six runs from one JSON file.** The cell library and the NS/NP inputs let us try a 21700 cell and other cells on the same mission:
   - Molicel P42A fails its 45 °C charge limit on a 40 °C day (C5), and the 4S4P version exceeds 1.5 kg.
   - Samsung 30Q is a 15 A cell, so it cannot carry the burst current (C2 FAIL).
   - A fifth parallel P28A fixes R11 and C2 together.
4. **One last rule took one more change.** A low-loss BMS power path closes C4. Its cost is covered by dropping active balancing, which no requirement depends on.
5. **Closest design, proposed for prototyping (R-B):** 4S5P P28A, nickel-clad copper busbar, liquid cold plates, low-loss BMS, passive balancing.
   - Rating: 14.4 V, 14.0 Ah, 202 Wh.
   - Checks: 13 PASS, 1 MARGINAL, no FAIL and no WARN. The MARGINAL is R4: on a 40 °C day the hot cell peaks at 58.2 °C, 1.19 K short of the preferred 3 K headroom. So R-B is the closest design, not one that meets every selected target; a derate to 95.6 % of the mission current closes the gap (a revised mission).
   - At 25 °C: 187 Wh over the 760 s mission.
   - At end of life: 142 Wh.
   - Module: 1434 g, ₹18,216, 0.82 L.
   - The model assumes the coolant returns 5 K above ambient; keeping the 3 K headroom at full current needs it within 3.63 K (new cells, full run). That becomes the radiator specification (about 25 W/K).

Three further checks back the choice of R-B as the design to study:

- **Automatic search:** of all 640 combinations of cell, parallel count, busbar, cooling, balancing and BMS at 4S (480 in round 1, with a 3-cell library; 640 in round 2, after adding a 4th cell), 7 fit the ₹19,000 module budget with no hard failure, and 0 meet every selected target (all 7 miss the 3 K headroom). All 7 are 4S5P P28A with liquid cooling. R-B sits on the cost, mass and hot-day-margin trade-off front (5.8).
- **Uncertainty:** every assumption was drawn across its plausible range, 300 times. R-B meets R3, R5 and R11 in 100 % of samples and stays under the 60 °C ceiling on the 40 °C mission in 78.7 % (keeps the 3 K headroom in 31.7 %). The v2 pick meets all four in 0.7 %. The cheaper nickel-busbar point on the front (R-C, ₹17,148) finishes the 40 °C mission in only 64 %. The search and uncertainty study also rank which tests matter most: coolant offset, cooling strength and cell spread drive the hot-day risk (5.9).
- **External evidence:** the model predicts 2.80 Ah at 0.56 A. An independent test measured 2.745–2.787 Ah on four cells, so the model is within 2 %. The model does not lose capacity at high current, so we re-ran R-B with only the manufacturer's guaranteed minimum of 2.50 Ah per cell. It still meets R5 and R11, with 167 Wh and 128 Wh (9.5).

We do not claim liquid cooling, PCM or active balancing as new ideas. What is new is the workflow around them:
- shared tagged parameters
- an automatic checker that steers the design
- traceability from requirement to evidence
- ablation and sensitivity runs that show which part does the work
- one engine running in Python and in the browser, with a parity test
- a calibration loop that turns a day of low-current bench tests into calibrated results
- a search that checks every combination, and an uncertainty study that turns "it passes" into "it passes with this probability"

---

## 2. Application, scope and requirements

### 2.1 Application

Short, high-power bursts on top of a moderate base load, for example a hybrid heavy-lift drone (engine-generator hybrid that already carries a coolant loop) or an auxiliary supply in a hybrid vehicle. A pure-electric multirotor has no coolant loop; in the search every air-cooled 4S option fails the 40 °C check (R4), so this module assumes a host loop. 11.2 Ah at 140 A lasts 11.2 / 140 = 0.08 h, about 4.8 minutes (CALC), so what matters is the temperature at the end of a mission, not a steady state.

Reference mission M1: 60 A base load, with 140 A for 20 s at the start of every 300 s, until a limit trips. Mean current is (140 × 20 + 60 × 280) / 300 = 65.3 A (CALC). Stress test P1: 140 A constant until a limit trips.

### 2.2 Scope

| In scope | Out of scope |
|---|---|
| One module (3 to 15 cells in series, any parallel count), busbars, sensing, balancing, cooling, envelope | Full pack (for example 96S), high-voltage isolation |
| Lumped electro-thermal model with calibration from bench data | CFD, electrochemical (P2D) models |
| Datasheet comparison and low-current bench tests | Abuse testing, thermal-runaway propagation |
| Prototype-quantity cost, mass and envelope | Production cost, crash and vibration |

### 2.3 Requirements

| ID | Requirement | Limit | Basis |
|---|---|---|---|
| R1 | Nominal voltage and capacity | 14.4 V, at least 11.2 Ah | 4 × 3.6 V, 4 × 2.8 Ah (DS) |
| R2 | Peak current | 140 A for at least 20 s, within the cell rating per branch | P28A maximum discharge 35 A (DS) |
| R3 | Hot-cell temperature, 25 °C ambient | below 60 °C through M1 | hottest-cell screening ceiling (DES; the P28A data sheet's 60 °C is ambient) |
| R4 | Hot-cell temperature, 40 °C ambient | below 60 °C through M1, or a stated derated mission | ASM |
| R5 | Mission energy and length at 25 °C | at least 100 Wh and 480 s | ASM |
| R6 | Module mass, pump and radiator excluded | at most 1.5 kg | ASM |
| R7 | Module cost, pump and radiator excluded | at most ₹19,000 | ASM ($200 at ₹95/USD) |
| R8 | Charge time at 1C | at most 1.5 h | ASM |
| R9 | Hardware protection | OV, UV, OC, short circuit, over-temperature | cell limits (DS) |
| R10 | Failed thermistor detected | within 15 s | ASM |
| R11 | **R5 still met at end of life** | 80 % capacity, 1.5 times resistance | ASM, a common end-of-life definition |
| R12 | **Module envelope** | at most 1.0 L | ASM |

Datasheet operating window for the P28A (DS): charge 0 to 60 °C, discharge −40 to 60 °C. R4 to R8, R11, R12 and the mission are our own choices for a representative duty cycle; a real customer would replace them. They live in the config file, not in the code.

---

## 3. The platform

### 3.1 How the parts exchange data

```
 Requirements R1..R12 --->  Parameter store  <--- cell library (DS), assumptions (ASM),
 (config file)              (value + tag)         bench calibration (calibrated)
                                  |
   +-----------+----------+-------+-------+-----------+----------+-----------+
 Electrical  Thermal  Cell-variation  End of life  Protection  Balancing  Geometry + BOM
   +-----+-----+----------+---------------+-----------+----------+-----------+
         |                                    |
  Results per design                    Conflict checker (12 R + 12 C rules)
         +------------------+-----------------+
                Traceability, sensitivity, recommendation
                            |
              change the design (JSON or dashboard), run again
```

| Producer | Passes | Consumer |
|---|---|---|
| Cell library | capacity, resistance, current and temperature limits, mass, size, price | every model, rules C2, C5, C6 |
| Electrical | heat per cell, including the polarization branch | Thermal |
| Thermal | cell temperature | Electrical (resistance falls as the cell warms), Protection |
| Cell-variation Monte Carlo | worst-cell current factor for this cell, busbar and parallel count | hot-cell estimate, rule C2 |
| Busbar choice | interconnect resistance | Electrical, Monte Carlo |
| Cooling choice | coupling, PCM mass and melt window, cold-plate size | Thermal, BOM, Geometry, rules C9 and C12 |
| NS, NP | cell count | everything; BMS chip choice (C8), cooling scaled with cell count |
| BMS option | shunt and FET resistance, cost | rules C4 and C11, BOM |
| Geometry | envelope, gaps between cells | R12, rule C12 |

### 3.2 Three ways to use it

1. **Browser.** Open `bess_dashboard.html`, with no install and no network. It has two pages.
   - **Overview** (`#home`): a 3D model of the closest design, R-B, in a CAD-style viewport rotates while a 40 °C mission plays back. Cells are coloured by temperature, the hot cell and the rest are labelled, and an instrument strip shows time, hot-cell temperature and module voltage. Drag to rotate. Below it, laid out as a test report:
     - a datasheet table for R-B, computed live by the page
     - the search and confidence figures
     - a log of what the checker caught, with each row re-run live by the page using the same rules as the Python engine
     - a block diagram of how the platform works, including the bench-calibration loop
     - the package contents and where the evidence stands
   - **Module checker** (`#checker`): design A and design B each have a preset menu plus every design choice, and a 3D view of the module (cells, busbars, cold plates or PCM, BMS board) coloured by temperature at the peak of the curves shown. Drag it to rotate. The mission strip sets burst and base current, timing, coolant offset and the current factor. Curves switch between 25 °C, 40 °C and end of life. Every rule is shown for both designs with its reason. One button copies a full design review (A against B, every rule with its reason, and the traceability table) as Markdown, ready to paste into a report. The page also shows the traceability and bill-of-materials tables for design A, and a parameter table with its DS, ASM or calibrated tags. Loading `calib.json` switches results to calibrated values. One button copies a design as JSON for the Python engine. Both designs recompute in about 0.25 s. Two more panels:
   - **Search every design:** runs all 640 combinations in about 2 s and plots cost against mass, coloured by verdict, with the R6 and R7 limits drawn. It lists the trade-off front and how many designs each rule rules out. Clicking any dot loads that design.
   - **How sure are we?:** runs 300 samples of design A across all assumption ranges in about 2 s. It shows the pass probability of each requirement, a histogram of the 40 °C peak, and which assumptions move it most.
2. **Script.** `python3 bess_platform.py --config configs/my_design.json` runs any set of designs, writes `results.json` with the full traceability per design, and writes a markdown table file.
3. **Calibration.** `python3 bench/calibrate.py data/` turns bench logs into `calib.json`, which both of the above accept (section 9).

### 3.3 Who it is for

| User | Problem today | What they get |
|---|---|---|
| Student EV, eBAJA or drone team | No licensed multi-physics software, and separate spreadsheets | A model that runs in a browser in seconds, with every assumption visible and a one-day route to calibrate it |
| Early-stage battery or drone engineer | Cell, cooling, busbar and BMS decided separately | One coupled model to screen options before building anything |
| Reviewer, judge or customer | Cannot see why a design was chosen | A trace from each requirement to its evidence, with the evidence still missing marked |

---

## 4. Models

### 4.1 Cell library

| | Molicel P28A | Molicel P42A | Samsung 30Q | Samsung 40T *(round 2)* |
|---|---|---|---|---|
| Format | 18650 | 21700 | 18650 | 21700 |
| Capacity (typ.) | 2.8 Ah | 4.2 Ah | 3.0 Ah | 4.0 Ah |
| Max continuous discharge | 35 A | 45 A | 15 A | 35 A (45 A with an 80 °C cut) |
| DC resistance used | 20 mΩ (10 A, 1 s) | 16 mΩ (10 A, 1 s) | 26 mΩ (AC 1 kHz max; **ASM** as DC) | 12 mΩ (AC 1 kHz, DS; independently bench-measured at 12 ± 0.5 mΩ DC) |
| Max charge current used | 6.0 A (team limit; DS v1.3: 8.4 A max, 2.8 A standard) | 4.2 A (standard; **ASM** as max) | 4.0 A | 6.0 A (rated fast charge) |
| Charge window | 0–60 °C | 0–45 °C | 0–50 °C | 0–45 °C |
| Mass | 46 g | 70 g (max) | 48 g (max) | 70 g (max) |
| Size (max) | 18.6 × 65.2 mm | 21.7 × 70.2 mm | 18.4 × 65.0 mm | 21.22 × 70.3 mm |
| Price used | ₹428 ($4.50, **ASM**) | ₹475 ($5.00, **ASM**) | ₹475 ($5.00, **ASM**) | ₹570 ($6.00, **ASM** — estimated from comparable Samsung 21700 cells on robu.in; no direct 40T listing price was found) |

The values come from the manufacturers' data sheets (sources 1–3, and 4 for the 40T). Revisions of the P28A sheet disagree on maximum charge current (6 A or 8.4 A). The current public sheet (v1.3) gives a 4.2 V charge voltage, 2.8 A standard and 8.4 A maximum charge, and Molicel's cell specification allows 8.4 A only between 23 and 45 °C. We keep 6 A as a conservative **team design limit**, not a data-sheet value; the mission charges at 2.8 A (1C), so rule C6 passes either way. Retail listings in India price the P28A at about ₹397–529 per cell (checked again in late 2026 across four sellers; see 5.10). The Samsung 40T (added in round 2 to test whether a broader cell library changes the recommendation — it does not; see 5.8 and 5.10) was found to fail C5 (its narrower charge window) in every 4S configuration searched.

Module R-B: 4 × 3.6 = 14.4 V; 5 × 2.8 = 14.0 Ah; 14.4 × 14.0 = 201.6 Wh (CALC).

### 4.2 Electrical model

Cell terminal voltage: `V = OCV(SOC) − I_cell × R_eff − v_p`, with `R_eff = R(T) × f(SOC) + R_interconnect`.

- `R(T) = R25 × exp(−0.015 (T − 25))`, floor 8 mΩ (ASM).
- `f(SOC) = 1 + 0.6 × exp(−SOC / 0.08)` (ASM), so resistance rises near empty.
- `v_p` is the polarization voltage on one RC branch, `dv_p/dt = (I_cell × R_p − v_p) / τ`, with R_p = 8 mΩ and τ = 30 s (ASM). The heat in that branch, `v_p² / R_p`, is counted.
- Heat into the cell thermal node is `q = N × (I_cell² × (R_eff) + v_p² / R_p)`, with `R_eff` including the busbar share. The BMS FET and shunt dissipation (`I² × (R_shunt + R_FET)`, 14.7 W at the 140 A burst for the low-loss path, about 3.5 W averaged over M1) is checked separately by rule C4 and is not added to the cell node; the BMS board sits above the top cold plate. Adding it would raise the hot-day peak slightly, so this is listed as a known limitation.
- OCV is a generic NMC table (ASM). Test T1 replaces it.
- Interconnect resistance per branch (ASM): nickel strip 3.0 mΩ, nickel-clad copper 0.8 mΩ.
- End of life: capacity × 0.80, R25 × 1.5 (ASM).

Ohmic heat at 35 A per cell, by hand (CALC):

| Case | R_total | Heat per cell | 16-cell heat |
|---|---|---|---|
| Cell only | 20 mΩ | 24.5 W | 392 W |
| Nickel busbar | 23 mΩ | 28.2 W | 451 W |
| Nickel-clad copper busbar | 20.8 mΩ | 25.5 W | 408 W |

With five parallel cells (R-B), each cell carries 28 A: 28² × 0.0208 = 16.3 W, and 20 cells give 326 W. That is 20 % less module heat than 4S4P at the same 140 A, spread over 25 % more thermal mass (CALC).

### 4.3 Thermal model

Three nodes: the cells, a PCM block (enthalpy method) and a sink.

`C_c × dT_c/dt = q − G_cp (T_c − T_pcm) − G_ca (T_c − T_sink)`, with C_c = N × m_cell × 950 J/kg·K (ASM). For 16 P28A cells, C_c = 699 J/K (CALC).

- The PCM starts at the ambient temperature. If the ambient is above the melt window, the PCM starts fully molten and has no latent buffer left.
- The sink is the ambient for air and PCM-only designs, and ambient plus 5 K for the liquid designs (ASM).
- All conductances and the PCM mass are given for 16 cells and scaled with cell count (ASM: the cold plate grows with the module).

| Cooling (per 16 cells) | Coupling (all ASM) |
|---|---|
| Air | G_ca = 0.29 W/K |
| PCM block | 150 g, melts 34–36 °C, 240 kJ/kg, G_cp = 3.1, G_pa = 0.30 W/K |
| Liquid | G_ca = 10 W/K, loop at ambient + 5 K |
| Liquid + foam + PCM (Option 2) | 100 g PCM, 34–36 °C, 240 kJ/kg, G_cp = 60, G_pa = 12 W/K |
| As above with a 47 °C PCM (Option 2b) | melts 45–47 °C, 170 kJ/kg (our guess, pending the supplier datasheet) |

**Hot-cell estimate.** The worst parallel cell carries f times the mean current, so it makes f² times the heat. Its extra rise is (f² − 1) times the module's rise above the sink it rejects heat to:

`T_hot = T_avg + (f² − 1) × max(0, T_avg − T_sink)`

v2 measured the rise from ambient instead of from the sink. For liquid designs, whose sink sits 5 K above ambient, that also multiplied the coolant offset by f², about 1.6 K too conservative. For air and PCM designs the two formulas are identical. The correction moves Option 2b at 40 °C from a 317 s stop to a marginal finish. Section 5.2 shows that this result is fragile.

### 4.4 Cell-to-cell variation, per design

Parallel cells share one voltage, so each carries a current proportional to 1/R. For each design the platform draws every branch resistance 20 000 times. Each draw combines the cell's own resistance with an 8 % spread (ASM) and that design's busbar resistance with a 15 % spread between branches (ASM). The worst-cell factor f is the 95th percentile. The random generator is seeded and identical in Python and JavaScript, so both engines get the same f.

| Cell, busbar, NP | Mean | p95 (used) | p99 |
|---|---|---|---|
| P28A, nickel, 4P | 1.078 | 1.151 | 1.195 |
| P28A, Cu-Ni, 4P | 1.083 | 1.163 | 1.211 |
| P28A, Cu-Ni, 5P | 1.095 | 1.178 | 1.229 |

Two findings went against our intuition:
- The low-resistance copper busbar slightly *worsens* current sharing. With less busbar resistance in series, the cell-to-cell spread dominates.
- More parallel cells also raise f: there are more chances for one strong cell.

Even so, adding a fifth cell lowers the worst-branch current from 40.7 A to 140 / 5 × 1.178 = 33.0 A, below the 35 A rating (CALC).

### 4.5 Protection and sensing

- Front end: TI BQ769x0 family, chosen by series count (C8): BQ76920 for 3–5 cells, BQ76930 for 6–10, BQ76940 for 9–15 (DS). Hardware OV, UV, OCD and SCD protection with programmable delays.
- Overcurrent threshold (C11). The highest OCD threshold is 100 mV across the sense resistor, with ±10 % scale error and 2.5 mV offset (DS). The check is `peak × 1.1 × R_shunt + 2.5 mV ≤ 100 mV`:
  - Standard 0.5 mΩ shunt: 80 mV, which fits.
  - Low-loss 0.25 mΩ shunt: 41 mV, which fits.
  - A 1.5 mΩ shunt would need 234 mV, so the chip would trip on an ordinary burst (a v2 finding).
- Dissipation at 140 A (C4):
  - Standard path, 0.5 mΩ shunt plus 1.0 mΩ FETs: 140² × 0.0015 = 29.4 W. This fails the 15 W budget.
  - Low-loss path, four parallel FETs per direction plus a 0.25 mΩ shunt (0.75 mΩ in total, ASM): 140² × 0.00075 = 14.7 W. This passes, but only just. It adds 10 g and ₹760 (ASM).

### 4.6 Balancing

For a 5 % imbalance in one series group (0.05 × NP × Q):

| Method | Current | 4P time | 5P time | Heat | Energy dissipated (4P) |
|---|---|---|---|---|---|
| Passive bleed | 75 mA (50–100 mA range, ASM) | 7.5 h | 9.3 h | 0.31 W | 2.2 Wh |
| Active inductive (ETA3000) | 1 A planning value (2 A vendor peak) | 0.56 h | 0.70 h | 0.31 W | 0.17 Wh |

v2's table listed the active balancer's heat as 0.17 W. That figure was the energy column; the heat is 1 A × 3.9 V × 8 % loss = 0.31 W. No requirement depends on balancing time, which is why R-B can drop active balancing to pay for the low-loss BMS. A drone module that is balanced overnight loses nothing.

### 4.7 Charging

Constant current to 80 %, then a 0.5 h constant-voltage taper (ASM, ±20 %). At 1C that is 0.8 h + 0.5 h = 1.30 h for every design. Cooling matters at fast charge: during the 2C constant-current phase the baseline rises 17.9 K, the PCM block 12.5 K, and the liquid designs 6.0 K.

Rule C5 checks the hot cell at the end of a 1C charge on a 40 °C day against the cell's own charge window. For the P28A (limit 60 °C) every design passes with 45–49 °C. For the P42A (limit 45 °C) the liquid designs reach 45.6 °C, so it fails. That is a cell-specific conflict that a single-cell spreadsheet would not show.

### 4.8 Geometry

Cells stand in the squarest grid that fits N (4 × 4 for 16, 5 × 4 for 20). The cell pitch is the diameter plus 1.5 mm (ASM). Layers on top of the cells: 4 mm busbar and holder at each end, plus a 12 mm BMS board (ASM). Liquid designs add 2 mm walls and two 4 mm cold plates, one under the cells and one over the busbars (axial cooling; the 3D FEM showed side plates cannot carry the heat across five cells, Annexure 26); air designs have 1.5 mm holder rims. The PCM block of Option 1 sits on one side, sized at 0.77 g/cm³ (molten paraffin) plus a 20 % container (ASM). For foam and PCM between the cells, the free volume is the grid volume minus the cells, times 90 % foam porosity (ASM). Anything that does not fit becomes a layer on top, and C12 warns.

Check by hand for 16 P28A cells: the grid is 4 × 20.1 mm by 4 × 20.1 mm by 65.2 mm, which is 421.5 cm³. The cells take 16 × π × 0.93² × 6.52 = 283.4 cm³. The gaps are therefore 138.1 cm³, and 90 % of that is 124.3 cm³. 100 g of molten PCM needs 100 / 0.77 = 129.9 cm³, so 5.6 cm³ does not fit (CALC).

### 4.9 Mass and cost

Small-quantity list prices in US dollars, converted at ₹95 per USD (both ASM, ±30 %); the rate is close to the mid-2026 market rate of about ₹95–96.5. Costs are reported in rupees. Items that scale with cell count (holders, busbar, cold plates, enclosure, PCM, foam) are given per 16 cells. Pump, radiator and reservoir (310 g, ₹3,325) belong to the vehicle and are shown separately.

| Item | Baseline | Opt 1 | Opt 2 / 2b | Abl 2a | R-B |
|---|---|---|---|---|---|
| Cells | 736 g, ₹6,840 | 736 g, ₹6,840 | 736 g, ₹6,840 | 736 g, ₹6,840 | 920 g, ₹8,550 |
| Holders | 60 g, ₹380 | 60 g, ₹380 | | | |
| Busbar | Ni 30 g, ₹475 | Ni 30 g, ₹475 | Cu-Ni 55 g, ₹1,330 | Cu-Ni 55 g, ₹1,330 | Cu-Ni 69 g, ₹1,663 |
| Wiring and connector | 90 g, ₹1,140 | 90 g, ₹1,140 | 90 g, ₹1,140 | 90 g, ₹1,140 | 90 g, ₹1,140 |
| BMS | 45 g, ₹1,710 | 45 g, ₹1,710 | 45 g, ₹1,710 | 45 g, ₹1,710 | low-loss 55 g, ₹2,470 |
| PCM (+ container / foam) | | 200 g, ₹950 | 123 g, ₹1,425 | | |
| ETA3000 × 3 | | | 15 g, ₹1,235 | 15 g, ₹1,235 | |
| Cold plates, coolant, enclosure | | | 260 g, ₹3,705 | 260 g, ₹3,705 | 300 g, ₹4,394 |
| **Module** | **961 g, ₹10,545** | **1161 g, ₹11,495** | **1324 g, ₹17,385** | **1201 g, ₹15,960** | **1434 g, ₹18,216** |

Each item is rounded to the rupee; the module total is rounded once from the exact sum. That is why the R-B column adds up to ₹18,217 against a total of ₹18,216.

---

## 5. Results

Sections 5.1–5.17 come from `bess_platform.py` on data-sheet and ASM values (the pre-bench reference, `BESS_CALIB=none`) and are kept as the record of how the design was reached. The committed files (`results.json` for the five reference designs, `results_design_space.json` for 5.5, `results_recommended.json` for 5.6 and 5.7, and every other `results_*.json`) now hold the bench-calibrated values; section 5.18 gives them side by side.

### 5.1 Reference designs (all 4S4P P28A)

| | Baseline | Option 1 | Option 2 | Option 2b | Ablation 2a |
|---|---|---|---|---|---|
| Busbar | nickel | nickel | nickel-clad Cu | nickel-clad Cu | nickel-clad Cu |
| Cooling | natural air | 150 g PCM (35 °C) | liquid + foam + 100 g PCM (35 °C) | as Option 2, 47 °C PCM | liquid only |
| Balancing | passive | passive | active | active | active |

### 5.2 Mission M1

| | Baseline | Option 1 | Option 2 | Option 2b | Ablation 2a |
|---|---|---|---|---|---|
| 25 °C: run time | 130 s | 203 s | 600 s | 600 s | 600 s |
| Stopped by | 60 °C | 60 °C | low voltage | low voltage | low voltage |
| Energy delivered | 37 Wh | 54 Wh | 143 Wh | 143 Wh | 143 Wh |
| Hot cell, maximum | 60.0 °C | 60.0 °C | 44.4 °C | 50.4 °C | 51.7 °C |
| 40 °C: run time | 58 s | 77 s | 312 s | 600 s | 310 s |
| 40 °C: energy | 20 Wh | 25 Wh | 83 Wh | 145 Wh | 83 Wh |
| 40 °C: stopped by | 60 °C | 60 °C | 60 °C | low voltage (59.96 °C peak) | 60 °C |
| End of life, 25 °C: run time | 78 s | 115 s | 471 s | 472 s | 472 s |
| End of life: energy | 23 Wh | 32 Wh | 109 Wh | 110 Wh | 110 Wh |

What this table shows:

- At 25 °C the liquid designs meet R3 and R5. The 143 Wh is 89 % of the 161 Wh nominal; the rest is lost as voltage sag. All three stop at exactly 600 s because the third burst starts then and pulls the voltage below 2.5 V per cell. The mission is defined as "until a limit trips", so this is the mission's length for this pack, not a fixed target.
- At 40 °C, Option 2 and 2a stop at the limit around 310 s. Option 2b's 47 °C PCM still has latent capacity when the 35 °C PCM is already molten, and it finishes. But the hot cell peaks 0.04 K below the limit. The checker therefore reports MARGINAL: inside the 3 K model uncertainty, never shown as PASS. Its 170 kJ/kg latent heat is our own guess. We do not rely on this result.
- **At end of life all 40 P28A 4S4P designs fail R11.** (Across the 640-row search, 112 of the 160 four-parallel designs fail R11; the other 48, 24 P42A and 24 Samsung 40T, avoid that failure but fail other requirements.) The P28A liquid designs run 471–472 s against the 480 s requirement (the earlier pick: 471.5 s): 20 % less capacity runs out just before the third burst. v2 did not check end of life, so it recommended a module that would stop meeting its own requirement as it aged.

### 5.3 Derating, constant current, ageing

Largest scale k on the whole mission (burst 140·k, base 60·k) that keeps the hot cell below the limit at 40 °C:

| | Baseline | Option 1 | Option 2 | Option 2b | Ablation 2a |
|---|---|---|---|---|---|
| k, below 60 °C | 0.24 | 0.27 | 0.88 | 1.00 | 0.86 |
| k, with 3 K margin | 0.21 | 0.24 | 0.79 | 0.80 | 0.77 |
| Max constant current, 25 °C | 23 A | 44 A | 98 A | 109 A | 96 A |
| Max constant current, 40 °C | 16 A | 19 A | 68 A | 68 A | 67 A |
| P1, 140 A constant | 44 s / 23 Wh | 47 s / 24 Wh | 132 s / 65 Wh | 96 s / 48 Wh | 66 s / 34 Wh |

Ageing index: mean cell temperature, doubling per 10 K, relative to 25 °C (ASM). It is only comparable between designs that finish the mission:

| Option 2 | Option 2b | Ablation 2a | R-B (4S5P) |
|---|---|---|---|
| 2.23 | 2.69 | 2.75 | 2.25 |

The fifth parallel cell lowers the index about as much as adding the PCM does. It is a relative figure, not a life prediction.

### 5.4 Charging, balancing, mass, cost, size

| | Baseline | Option 1 | Option 2 | Ablation 2a |
|---|---|---|---|---|
| Charge time at 1C | 1.30 h | 1.30 h | 1.30 h | 1.30 h |
| Rise during 2C CC phase | 17.9 K | 12.5 K | 6.0 K | 6.0 K |
| Time to balance 5 % | 7.5 h | 7.5 h | 0.56 h | 0.56 h |
| Module mass | 961 g | 1161 g | 1324 g | 1201 g |
| Module cost | ₹10,545 | ₹11,495 | ₹17,385 | ₹15,960 |
| Envelope | 83 × 83 × 85 mm | 116 × 83 × 85 mm | 84 × 84 × 94 mm | 84 × 84 × 93 mm |
| Volume | 0.59 L | 0.83 L | 0.67 L | 0.66 L |
| Nominal Wh/kg, Wh/L | 168, 272 | 139, 195 | 122, 241 | 134, 243 |

The PCM block costs Option 1 39 % more volume than the baseline and buys 17 Wh of mission energy. Liquid cooling costs 17 % more volume and buys 106 Wh.

### 5.5 Design-space exploration: what the checker led us to

All of these use nickel-clad copper busbars, liquid cooling, active balancing and the standard BMS. The only changes are the cell and the parallel count (`configs/design_space.json`):

| | 4S4P P28A | **4S5P P28A** | 4S5P P28A + 47 °C PCM | 4S3P P42A | 4S4P P42A | 4S5P 30Q |
|---|---|---|---|---|---|---|
| 25 °C: energy, run time | 143 Wh, 600 s | 187 Wh, 760 s | 187 Wh, 760 s | 148 Wh, 612 s | 219 Wh, 900 s | 196 Wh, 819 s |
| 40 °C: run time | 310 s | 760 s | 760 s | 297 s | 900 s | 619 s |
| End of life: energy, time | 110 Wh, 472 s | 142 Wh, 600 s | 142 Wh, 600 s | 78 Wh, 314 s | 171 Wh, 719 s | 139 Wh, 600 s |
| k at 40 °C, 3 K margin | 0.77 | 0.96 | 0.99 | 0.67 | 0.88 | 0.88 |
| Mass, cost, volume | 1201 g, ₹15,960, 0.66 L | 1439 g, ₹18,691, 0.82 L | 1592 g, ₹20,473, 0.83 L | 1251 g, ₹13,799, 0.70 L | 1585 g, ₹16,720, 0.92 L | 1479 g, ₹19,641, 0.81 L |
| What fails | R4, R11 | nothing | R6, R7 | R4, R11, C2, C5 | C5, R6 | R4, C2, R7 |

What we learned:

- **A fifth P28A in parallel (R-A) passes every requirement.** It also clears C2, because the worst branch falls to 33.0 A. It adds 238 g and ₹2,731 to design 2a, and it stays under the 1.5 kg and ₹19,000 limits, though only just.
- **The P42A has more energy per cell but is the wrong cell for a 40 °C day.** Its 45 °C charge limit fails C5. As 4S3P it carries 46.7 A per branch against a 45 A rating. As 4S4P it is 85 g over the mass limit.
- **Busbar layout requirement for C2 (challenger study, 14 Dec, `results_stanford_parallel.json`).** The worst-branch factor (1.1769) treats the five branches as independent. Measured Stanford ladder modules show that strip resistance between positions adds a geometric gradient. The same ladder solve with our Cu-Ni strip (0.81 mΩ) gives f ≈ 1.0889 with the module terminals at opposite ends, but ≈ 1.473 with both terminals on one side (≈ 41 A, C2 FAIL). R-B's busbar must therefore take its terminals from opposite ends. The verdicts above assume that layout.
- **The 30Q is a 15 A cell.** At 140 A over five branches each carries 28 A, so C2 fails outright. This is the kind of mistake the checker exists to catch before anyone orders cells.
- Adding the 47 °C PCM to 4S5P buys almost nothing (k 0.96 to 0.99) and breaks R6 and R7. This repeats v2's ablation lesson: find out which part is doing the work before you pay for it.

### 5.6 Closest design selected for study (R-B)

R-A still carries the C4 warning: 29 W in the BMS at 140 A. R-B swaps in the low-loss power path (+₹760, +10 g) and drops active balancing (−₹1,235, −15 g), which no requirement needs (`configs/recommended.json`):

| | v2 pick (2a, 4S4P) | R-A (4S5P) | **R-B (4S5P, low-loss BMS, passive balancing)** |
|---|---|---|---|
| Nominal | 14.4 V, 11.2 Ah, 161 Wh | 14.4 V, 14.0 Ah, 202 Wh | 14.4 V, 14.0 Ah, 202 Wh |
| 25 °C mission | 600 s, 143 Wh, hot cell 51.7 °C | 760 s, 187 Wh, 45.4 °C | 760 s, 187 Wh, 45.4 °C |
| 40 °C mission | stops at 310 s | finishes, 58.2 °C peak | finishes, 58.2 °C peak (MARGINAL) |
| End of life | 472 s, 110 Wh (FAIL) | 600 s, 142 Wh | 600 s, 142 Wh, 49.8 °C |
| Worst branch at 140 A | 40.7 A (WARN) | 33.0 A | 33.0 A |
| BMS dissipation | 29 W (WARN) | 29 W (WARN) | 14.7 W |
| P1, 140 A constant | 66 s | 120 s | 120 s |
| Balance 5 % | 0.56 h | 0.70 h | 9.3 h |
| Mass, cost (module) | 1201 g, ₹15,960 | 1439 g, ₹18,691 | 1434 g, ₹18,216 |
| Envelope | 0.66 L, 243 Wh/L | 0.82 L, 245 Wh/L | 0.82 L, 245 Wh/L (104.5 × 84.4 × 93.2 mm) |
| Checker | 2 FAIL, 2 WARN | 0 FAIL, 1 WARN, 1 MARGINAL | **0 FAIL, 0 WARN, 1 MARGINAL** |

**Proposed next step: prototype R-B (the closest design, not an approved one),** on these conditions:

1. **Keep the hot-day derate rule.** At 40 °C the hot cell peaks at 58.2 °C, 1.8 K below the limit. That is inside model uncertainty, so the BMS cuts the burst when the hot-cell estimate passes 55 °C. With a 3 K margin the module still serves 96 % of M1 (k = 0.96).
2. **Specify the radiator from this model.** The average heat on a 40 °C mission is 64.9 kJ over 760 s, which is 85 W (CALC from the run). At the assumed 5 K coolant offset R-B finishes the 40 °C mission but only MARGINAL (1.81 K headroom). Keeping the 3 K headroom at full current needs the coolant within 3.63 K of ambient (section 5.7), so the vehicle-side loop needs about 85 / 3.63 ≈ 25 W/K from coolant to air (17 W/K only holds the 5 K assumption). That is the first item to agree with the vehicle side.
3. **Confirm the low-loss power path on the bench.** It has 14.7 W against a 15 W budget, which is the tightest PASS in the design. Measure the FET and shunt drop at 10–20 A and scale by I².
4. **Close the remaining ASM values with the one-day bench plan (section 9), in the order the uncertainty study gives (5.9):** the radiator offset, then T2 (heating), T5 (cell spread on 30+ cells) and T4 (pulses). Only the hot-day verdict is uncertain, and these four inputs drive it.
5. **Add active balancing back as an option** if the module will be cycled several times a day, so that the 9.3 h passive balance never catches up. The cost is ₹1,235 and 15 g.
6. Do not use air cooling, the PCM block, the P42A in a 40 °C application, or any 15 A cell for this mission.

### 5.7 How much the conclusions depend on the two riskiest assumptions

Coolant return above ambient (all other values at their base):

| Offset | 0 K | 2 K | 3 K | 5 K (base) | 8 K |
|---|---|---|---|---|---|
| v2 pick 2a: 40 °C run time | 600 s | 317 s | 315 s | 310 s | 304 s |
| v2 pick 2a: k with 3 K margin | 0.88 | 0.85 | 0.82 | 0.77 | 0.63 |
| **R-B: 40 °C run time** | 760 s | 760 s | 760 s | 760 s | **319 s** |
| R-B: k with 3 K margin | 1.00 | 1.00 | 1.00 | 0.96 | 0.84 |

Worst-cell current factor:

| Factor | 1.00 | 1.10 | 1.15 | 1.20 |
|---|---|---|---|---|
| 2a: 25 °C hot cell | 46.0 °C | 49.4 °C | 51.2 °C | 53.1 °C |
| 2a: k with 3 K margin | 0.88 | 0.82 | 0.78 | 0.75 |
| R-B: 25 °C hot cell | 41.1 °C | 43.4 °C | 44.7 °C | 46.0 °C |
| R-B: k with 3 K margin | 1.00 | 1.00 | 0.98 | 0.94 |

R-B's 25 °C verdict and its end-of-life verdict hold across both sweeps. Its 40 °C verdict holds up to a 5 K coolant offset and fails at 8 K. That is why the radiator specification is condition 2. The current factor matters less for R-B than for 2a, because the fifth cell lowers every branch current.

### 5.8 Automatic design search

`python3 bess_platform.py --search` (or the dashboard panel) checks every combination at 4S: *N* cells × 4 parallel counts (3–6) × 2 busbars × 5 cooling options × 2 balancing methods × 2 BMS power paths. Each one runs the mission at 25 °C, at 40 °C and at end of life, plus every rule.

**Round 2 update.** The cell library grew from 3 to 4 cells (Samsung SDI INR21700-40T added — see 4.1 and the round-2 note after 5.9), so the search is now 640 designs, not 480. The table below is the current 640-design run; the numbers moved (more designs, one more rule to rule them out by), but the shape of the result did not:

| Rule | Designs it rules out (of 640) |
|---|---|
| R4, hot day | 424 |
| C5, charge window at 40 °C | 384 |
| R11, end of life | 364 |
| R6, mass | 322 |
| C2, branch current | 280 |
| R3, 25 °C temperature | 268 |
| C9, PCM melt point | 256 |
| R12, volume | 248 |
| R5, mission energy | 228 |
| R7, cost | 200 |

**7 designs fit the budget with no hard failure (0 meet every selected target), and all 7 are still 4S5P P28A with liquid cooling** — none of the 160 new Samsung 40T combinations passes (every one fails C5, the 40T's narrower 0–45 °C charge window versus P28A's 0–60 °C; see the round-2 note). The 7 differ only in busbar, balancing and BMS path. Four of them carry the C4 warning (standard BMS), which leaves three clean designs. Two of those form the trade-off front on cost, mass and 40 °C margin:

| Front design | Cost | Mass | 40 °C margin |
|---|---|---|---|
| R-C: 4S5P P28A, **nickel** busbar, liquid, passive balancing, low-loss BMS | ₹17,148 | 1403 g | 0.8 K |
| **R-B**: 4S5P P28A, **Cu-Ni** busbar, liquid, passive balancing, low-loss BMS | ₹18,216 | 1434 g | 1.8 K |

The third clean design (Ni, active balancing) costs more than R-C with the same margin, so it is dominated. The search therefore confirms that the choice we reached by hand in 5.5–5.6 is one of only two efficient designs. It also leaves one question open: is R-B's extra 1 K of margin worth ₹1,068? Section 5.9 answers it.

### 5.9 How sure are we? Uncertainty propagation

A single run says pass or fail at the base assumptions. To see how robust that is, `--uq` draws all eleven uncertain inputs at random, uniformly within these ranges:
- coolant offset 3–7 K
- conductance scale 0.75–1.25
- cell resistance ±10 %
- temperature slope 0.010–0.020 /K
- soc_gain 0.3–0.9
- R_p 5–11 mΩ
- τ 20–40 s
- heat capacity 850–1050 J/kg·K
- busbar resistance: Cu-Ni 0.5–1.2 mΩ, nickel 2–4 mΩ
- cell spread 5–11 %

It then re-runs the mission at 25 °C, at 40 °C and at end of life, 300 times. The sampling is seeded, so the results repeat, and they are identical in the dashboard.

| Probability of passing | v2 pick (2a, 4S4P) | R-C (Ni, front) | **R-B (Cu-Ni, front)** |
|---|---|---|---|
| R3, 25 °C | 99 % | 100 % | 100 % |
| R5, energy | 99 % | 100 % | 100 % |
| R11, end of life | 3 % | 100 % | 100 % |
| R4, finishes the 40 °C mission | 7 % | 64 % | **79 %** |
| R4 with 3 K margin | 0 % | 13 % | 32 % |
| All four | 0.7 % | 64 % | **79 %** |

For R-B, the 40 °C hot-cell peak is 54.8 / 58.1 / 60.1 °C at the 5th / 50th / 95th percentile. The 25 °C mission energy is 184–189 Wh (5th–95th percentile).

What the study adds:
- **The copper busbar buys 15 percentage points of hot-day confidence for ₹1,068.** That decides between the two front designs, and it is why R-B stays the recommendation.
- **Only the hot-day result is genuinely uncertain.** The 25 °C, energy and end-of-life verdicts hold in every sample.
- **It ranks the tests by how much they would tell us.** The inputs most correlated with the 40 °C peak are coolant offset (+0.53), cooling conductance (−0.47), cell spread (+0.45), polarization resistance (+0.37) and temperature slope (−0.33). So the first evidence to collect is the radiator test, then T2 (heating), T5 (cell spread, 30+ cells) and T4 (pulses). Section 9 orders the bench day accordingly.

#### 5.9.1 Round 4: a bootstrap confidence interval on every reported probability

Every probability above is itself an estimate from a finite sample (N = 300 draws), and until round 4 the engine reported only the point estimate — with no sense of how much that number could move if the Monte Carlo were rerun with a different sample. `bootstrap_ci()` closes this: it resamples the same N draws with replacement 2,000 times and reports the 2.5th/97.5th percentile of the resulting pass-rate distribution — a standard non-parametric bootstrap 95 % CI, deterministic for a fixed seed, and checked bit-for-bit identical between the Python and JavaScript engines (`web/test_parity.js`). This is a different, narrower kind of uncertainty than the p5/p50/p95 spread already reported: the p5/p50/p95 numbers describe how much the *result* varies across plausible assumption values; the CI describes how much the *reported probability itself* could shift from sampling noise in the 300 draws, holding the assumption ranges fixed.

| Design | P(hot-day pass), point estimate | 95 % bootstrap CI |
|---|---|---|
| v2 pick (2a, 4S4P) | 6.7 % | (4.0 %, 9.7 %) |
| R-C (Ni, front) | 63.7 % | (58.3 %, 69.3 %) |
| **R-B (Cu-Ni, front)** | **78.7 %** | **(74.0 %, 83.3 %)** |

The three designs' CIs don't overlap, so the 15-point gap between R-B and R-C (the finding that decides the busbar choice) is not an artifact of sampling noise at N = 300. A convergence check confirms N = 300 itself is an adequate sample, not an arbitrary choice: rerunning the same R-B study at N = 100 gives a visibly wider CI than at N = 600 (`test_bootstrap_ci_narrows_with_more_monte_carlo_draws`), confirming the CI machinery — and the underlying sample size — behaves as a real statistical estimate should, not as a fixed number that happens to look precise.

#### 5.9.2 Round 5: a corrected pairwise comparison between designs

Non-overlapping CIs are a good first check, but presenting three pairwise comparisons (v2 pick vs. R-C, v2 pick vs. R-B, R-C vs. R-B) without accounting for the fact that *three* comparisons were made, not one, is the textbook multiple-comparisons problem: run enough pairwise tests and one will look "significant" by chance even with no real difference. `compare_designs_holm()` runs a two-proportion z-test on every pair and applies a Holm-Bonferroni step-down correction across all of them together, the same standard fix HALO-Walk's own benchmark deck applies to its comparisons.

| Comparison (P(hot-day pass)) | z | raw p-value | Holm-corrected p-value | Survives correction? |
|---|---|---|---|---|
| v2 pick (6.7%) vs. R-C (63.7%) | −14.62 | < 1e-10 | < 1e-10 | Yes |
| v2 pick (6.7%) vs. R-B (78.7%) | −17.83 | < 1e-10 | < 1e-10 | Yes |
| R-C (63.7%) vs. R-B (78.7%) | −4.06 | 5.0 × 10⁻⁵ | 5.0 × 10⁻⁵ | Yes |

All three differences survive the correction, so the busbar choice (R-B's copper-nickel busbar over R-C's nickel one, the finding that buys 15 points of hot-day confidence for ₹1,068) is not a multiple-comparisons artifact. This closes out the last named gap against the benchmark comparison in Annexure 3b: the engine now reports percentile spreads, a bootstrap CI, a sample-size convergence check, and a Holm-corrected multi-way comparison — the same battery of statistical tools, applied to a single-simulation-plus-assumption-uncertainty study rather than to repeated real trials, which remains the one difference in evidence *type* that no amount of additional statistics changes.

### 5.10 Round 2: what new research changed, and what it did not

Round 1 (sections 5.1–5.9) tested and documented the existing engine. Round 2 went back and did three pieces of new research, then fed the conclusions back into the engine itself rather than only the documentation. All three are reported here whichever way they came out — two did not move the recommendation, one materially weakens one of its confidence numbers.

**1. Broadening the cell library (3 → 4 cells) did not change the winner.** We added a fourth cell, the Samsung SDI INR21700-40T, from its own manufacturer spec (4000 mAh standard / 3900 mAh rated, 12 mΩ AC-1kHz impedance, 35 A continuous without a thermal cut, 70 g max, 0–45 °C charge window) cross-checked against an independent bench review that measured 12 ± 0.5 mΩ DC internal resistance at 4 A — the datasheet and an outside measurement agree. It is a plausible competitor: higher per-cell capacity (4.0 vs 2.8 Ah) and a similar continuous-discharge rating to P28A. Searching all 640 combinations with it included (5.8) found that **every single Samsung 40T configuration at 4S fails C5** — its narrower 0–45 °C charge window cannot absorb a 1C charge at 40 °C ambient without the hot cell exceeding 45 °C by end of charge, something P28A's wider 0–60 °C window tolerates — and 112 of the 160 configurations also fail R6 (module mass), because the 40T is roughly 50 % heavier per cell than P28A. The recommendation is unchanged, and it is unchanged for a disclosed, checkable reason rather than because the cell was never tried.

**2. A current India BOM pricing check (late 2026) confirmed the figures already in the BOM, it did not need to correct them.** We re-queried retail listings for the Molicel P28A across Indian sellers. Three listings are dated and published with links in `tables_bom_sensitivity.md` (read 6 Dec 2026: indianhobbycenter.com ₹397, zbotic.in ₹424.80, hubtronics.in ₹459, all GST-inclusive, single-unit). A fourth reading (st.robu.in ₹529) has no saved date or link, so it is no longer quoted. The engine's existing $4.50/cell assumption (×₹95/USD = ₹427.50) sits inside the dated range; R-B stays within the ₹19,000 module budget up to ₹466.70 per cell, and at ₹529 the module would cost ₹20,246, so the BOM figures in 4.9 and 5.6–5.8 stand unchanged. This is a genuine check, not a rubber stamp: it would have been reported as a correction if the listings had disagreed.

**3. Stress-testing the liquid-cooling sink-offset assumption against outside literature materially erodes R-B's hot-day confidence, and this is the main actionable finding of round 2.** `sink_offset_liquid` (how far the coolant return runs above ambient) was an ASM-tagged engineering guess of 5 K, swept 3–7 K in the 5.9 uncertainty study — with no outside source behind either number. *Rules of Thumb for Chemical Engineers* (S. Hall, 5th ed., Butterworth-Heinemann, 2012) gives 10–15 °C as the typical approach temperature for a generic air-cooled heat exchanger — a more conservative, industrial-scale figure than our small-loop guess. We did not quietly swap in the pessimistic number; instead the engine now carries a second, explicitly labelled range (`UQ_RANGES_LIT_CONSERVATIVE`, sink offset widened to 3–15 K, available via `--uq-lit-conservative`) and we re-ran the same 300-sample study R-B was scored on in 5.9:

| | Original range (3–7 K, ASM guess) | Literature-conservative range (3–15 K) |
|---|---|---|
| R-B, P(hot-day pass) | 79 % | **33 %** |
| R-B, T40 50th / 95th pct | 58.1 / 60.1 °C | 60.0 / 60.1 °C |
| #1 ranked driver | sink offset (+0.53) | sink offset (+0.69, even more dominant) |

The same drop shows up for R-A (79 % → 33 %) and R-C (64 % → 26 %) — it is a property of the liquid-cooling architecture itself, not something a different busbar or balancing choice among the already-searched designs fixes. **This does not overturn the recommendation** — R-B, R-A and R-C are still the only designs that pass at all, liquid cooling is still the only cooling option that clears R4 in the original study, and the literature range is a deliberately conservative bound, not a measurement of this specific loop. But it does mean the 79 % headline number should not be read as a tight, well-bounded probability: it is only as good as the 5 K sink-offset guess behind it, and that guess still has no bench measurement in its own data (the engine's own tags are honest about this — it stays ASM, not calibrated). **The single highest-value next step for this platform is the radiator/coolant-loop bench test that section 9 already prioritizes first** (run before T2 in the bench plan) — it is no longer just the top-ranked sensitivity driver, it is now the one assumption whose uncertainty, taken from an outside source, is enough on its own to swing R-B's stated confidence by more than 2x.

### 5.11 Round 3: a cycle-life estimate for every cell in the library

R11 (section 4.1, 5.1–5.9) already checks "still meets the mission spec at end of life," but end of life was defined as a single fixed point — 80 % capacity, 1.5× resistance — with no model of *how many charge cycles* it takes a given cell to get there. That is a real gap for a platform meant to compare cells, not just score one snapshot of each: a reader cannot tell from R11 alone whether the recommended P28A will reach that 80 % point in 200 cycles or 2,000. Round 3 closes it with a cycle-life estimate per cell, built honestly from one real measured anchor each, not invented.

**What is real.** For every cell in the library we found one directly sourced (cycles, capacity-retention) data point, each from the cell's own datasheet or an independent bench review at a named, stated test condition:

| Cell | Anchor | Condition | Source |
|---|---|---|---|
| Molicel P28A | 500 cycles → 80 % | 10 A continuous discharge, 23 °C | INR-18650-P28A data sheet §5.3, "C500 ≥ 80 %" |
| Molicel P42A | 500 cycles → 80 % | 10 A (or 4.2 A) continuous discharge, 23 °C | INR-21700-P42A data sheet (2018 spec) §5.3 |
| Samsung 30Q | 300 cycles → 70 % | 4 A charge / 15 A discharge, 23 °C | Independent bench review, lygte-info.dk (HKJ) |
| Samsung 40T | 250 cycles → 60 % | 6 A charge / 35 A discharge, 25 °C | Samsung SDI INR21700-40T product spec (abridged) §3.9/3.1 |

Where a cell's own datasheet and an independent review disagreed on condition (P28A: datasheet's 10 A vs. a reviewer's harsher 20 A; 30Q: the reviewer's 15 A vs. Samsung's own harsher 22 A condition), the milder, more standard condition was kept as the anchor and the harsher one is named here rather than silently dropped.

**What is modelled, and tagged as a modelling choice, not a measurement.** The four anchors are at three different retention levels (80 %, 80 %, 70 %, 60 %) and three different test currents, so they cannot be read off side by side as-is. To put them on one footing — "cycles to reach R11's own 80 % threshold" — each cell's anchor is run through a square-root-of-cycles fade law, `retention(n) = 1 − a·√n`, a widely used empirical approximation for SEI-growth-dominated capacity fade (see e.g. Attia, Chueh, Harris, *J. Electrochem. Soc.* 167, 090535 (2020), DOI 10.1149/1945-7111/ab8ce4, and the aging-model literature it surveys), with `a` solved from each cell's own single anchor. This is a **single-anchor extrapolation**, not a curve fitted to multiple measured points, and the anchor's own test current does not match this platform's actual mission profile. The result:

| Cell | Anchor (as measured) | Projected cycles to 80 % |
|---|---|---|
| Molicel P28A | 500 cyc @ 80 % | 500 (the anchor itself) |
| Molicel P42A | 500 cyc @ 80 % | 500 (the anchor itself) |
| Samsung 30Q | 300 cyc @ 70 % | **133** (extrapolated up to a stricter target) |
| Samsung 40T | 250 cyc @ 60 % | **63** (extrapolated up to a stricter target) |

The two Molicel cells' anchors are already at the 80 % target, so the projection is a trivial round trip (confirmed by `test_cycle_life_anchor_round_trips_at_its_own_retention`). The two Samsung cells' anchors are measured at looser retention targets under harsher currents, so reaching 80 % projects to far fewer cycles — honestly reflecting that their datasheet cycle-life conditions are rated to a looser bar in the first place, not a claim that Samsung's cells are categorically worse. **This number is reported as an ASM planning figure (`cycles_to_retention()` in `bess_platform.py` / `cyclesToRetention()` in `web/engine.js`, cross-checked for parity by `web/test_parity.js`), not a replacement for R11's own pass/fail check** — R11 still answers "does it meet spec once aged," this answers "roughly how many cycles until it wouldn't." Bench-measuring an actual fade curve for the recommended P28A cell (more than the one datasheet anchor) remains future work, not something claimed as done here.

### 5.12 Round 6: gap to a published thermal-runaway onset (context only, not a check)

R9 (hardware protection) already requires OV/UV/OC/short-circuit/over-temperature protection, checked against the cell's own datasheet operating limits (60 °C). That check answers "does the BMS cut off before the cell's rated limit." It does not answer the separate, more serious question: how far is the simulated worst-case cell temperature from the point where a cell could actually enter thermal runaway — the failure mode the BMS's over-temperature cutoff exists to prevent in the first place.

None of the four cells' own manufacturer datasheets publish an ARC-measured runaway onset temperature (unsurprising — that is a destructive abuse test, not a routine datasheet spec), so this cannot be a per-cell number the way the cycle-life anchors in 5.11 are. Instead, a conservative literature bound is used: a combined numerical/experimental accelerating-rate-calorimetry (ARC) study of a large-format 21700 cell found the thermal-runaway onset at 131–132 °C. A wider literature range is about 150–220 °C, depending on chemistry (Mallarapu et al., J. Electrochem. Soc. 171, 040514 (2024), NREL), and NCA cells (a chemistry close to some of ours) are reported to enter runaway somewhat earlier than NMC. The lowest of these published figures, 131 °C, is used as a deliberately conservative, class-level bound — not a measurement of any of our four specific cells.

| | R-B's simulated 40 °C-mission hot-cell peak | Conservative literature onset bound | Margin |
|---|---|---|---|
| Thermal-runaway check | 58.2 °C | 131 °C | **72.8 K** |

The margin is large — about 2.25× the absolute peak temperature itself — which is reassuring but should be read for what it is: a sanity check against a class-level literature bound, not a validated per-cell safety certification. A real ARC test on the actual recommended cell (Molicel P28A) would be needed before this margin could be cited as a hardware-specific safety claim rather than a class-level one. `thermal_runaway_margin()` in `bess_platform.py` / `thermalRunawayMargin()` in `web/engine.js`; cross-checked for parity by `web/test_parity.js`; tested by `test_recommended_design_has_a_large_thermal_runaway_margin`.

### 5.13 Round 7: an AI co-pilot that learns where cooling meets the simulated 57 °C target

The uncertainty study (5.9) names two assumptions as the largest drivers of R-B's hot-day margin: how well the cold plates conduct heat (`cool_scale`) and how far the coolant runs above ambient (`sink_offset_liquid`). Both are ASM. A brute-force answer to "for which combinations does R-B keep its 3 K margin?" needs a full sweep. A 21 × 21 grid is 441 runs of the 40 °C mission.

**Method.** A Gaussian-process (GP) regression model, a small machine-learning model that predicts a value and its own uncertainty, is trained on physics runs of the hot-cell peak over both knobs (cooling ×0.5–2.0, coolant +2–15 K). It starts from 5 fixed runs (four corners and the centre). Then, 16 times, it scores every point of a 31 × 31 candidate lattice with the *straddle* rule, 1.96·σ − |μ − 57 °C|: the point it is least sure falls on which side of the 57 °C line. It simulates that point with the physics engine and retrains. Kernel: squared exponential, one length-scale per input, chosen from {0.15, 0.25, 0.4, 0.6, 1.0} by maximum log marginal likelihood. No random numbers anywhere, so the Python and browser engines pick the same 16 points in the same order (cross-checked by `web/test_parity.js`). The approach is active learning for level-set estimation (Bryan et al., NeurIPS 2005; Gotovos et al., IJCAI 2013). GP surrogates are an established tool for battery-thermal design (Li, Garg, Xiao, Gao: liquid-cooled cylindrical BTMS optimised with GP models).

**What the AI does not do.** It never issues a verdict. Every point it proposes is simulated by the same physics engine the checker uses, and PASS/FAIL comes only from the deterministic rules in section 6. The GP is trained only on this model's own simulations, so it is exactly as trustworthy as the physics model, and no more.

**Result (R-B, `results_ai_RB.json`).**

| | Value |
|---|---|
| Physics runs used by the AI | 21 (5 start + 16 chosen) |
| Check against a 21 × 21 brute-force sweep | meets / misses the 57 °C target called correctly on **441 of 441** points (an even 3 × 7 grid with the same 21 runs: 438 of 441) |
| RMS error of the predicted peak over the whole map | 0.87 °C (largest far from the 57 °C line) |
| Warmest coolant that keeps 3 K margin with today's cold plates | **+3.6 K** above ambient (the model assumes +5 K, which is why R-B is MARGINAL) |

**Supplier specification the AI derives** (each row confirmed by a direct physics run landing at 57.0 °C):

| Coolant above ambient | Cold-plate conductance needed | Meaning |
|---|---|---|
| +3 K | ×0.93 | today's cold plates are enough |
| +5 K | ×1.18 | +18 % better cold plates or thermal pads |
| +7 K | ×1.60 | +60 % better cold plates |
| +10 K, +15 K | not reachable at ×2.0 | derate the burst current instead (C/R4 derate rule) |

This turns the vaguest assumption in the model into a measurable acceptance test for the bench day: measure the coolant offset with the radiator test (section 11), and the table above says at once whether R-B needs better cold plates, a derate rule, or nothing. `ai_copilot()` in `bess_platform.py` and `aiCopilot()` in `web/engine.js`. Tests: `TestAICopilot` (5 tests: the 441-point agreement, physics confirmation of every spec row, GP interpolation, determinism, consistency with the checker's MARGINAL verdict). Live and animated in `bess_studio.html` (section "AI co-pilot").

---

### 5.14 Round 8: India summer check and a BPAN-ready battery passport

**Question.** R4 is defined at 40 °C. In which Indian cities does R-B keep the 3 °C margin at full mission current, and what mission current scale does the BMS need elsewhere?

**Method.** `climate_check()` runs the full mission (`sim()`), the 3 K-margin derate (`max_derate()`) and a 1C charge at 17 cities, each at its hottest-month mean daily maximum and at its all-time record, from India Meteorological Department climate tables (1991-2020 normals; extremes as listed, read 28 Nov 2026). Verdict levels follow R4: PASS keeps 3 K margin, MARGINAL stays under 60 °C inside 3 K, FAIL reaches 60 °C. `record_heat_scan()` runs all 640 designs of the search space at 49.0 °C. A unit test checks that a city at exactly 40.0 °C reproduces the R4 run.

**Result.** Average day (hottest month's mean daily maximum), full mission current: 8 cities stay ≤ 57 °C, 8 more stay under 60 °C inside the 3 °C margin, 1 (Nagpur) reaches 60 °C; so 9 of 17 need a mission current scale below 100 % (Nagpur 83 %). Record days: all 17 need a scale below 100 % for the 3 °C margin (down to 46 % in Jaipur); 15 reach 60 °C at full current, a separate count. 1C charging stays inside the P28A window everywhere. 0 of 640 designs survive 49.0 °C at full power, so derating, not oversizing, is the engineering answer.

**Passport.** `passport()` organises what the design knows into the six sections of MoRTH's draft Battery Pack Aadhaar guidelines (BMI, BDS, BI, BMCS, BCF, BDD). It fills the descriptor and a dynamic-data baseline (mission energy new and at end of life, hot-cell peaks, cycles to 80 %), gives BOM masses for materials, and leaves the manufacturer code, serial and carbon footprint to the producer and supplier. It never issues a BPAN. The design reference is an FNV-1a hash of the configuration, identical in Python and the browser.

**Limits.** Ambient is the air the radiator sees; solar load on the pack and road heat are not modelled. City temperatures are station values, not microclimate.

### 5.15 Round 9: cooling bounded by the FEM, AIS-156 readiness and the sensing offset

> **Pre-bench values.** Sections 5.15–5.17 were written before the bench calibration (11 Dec) and use the data-sheet cell. The calibrated numbers, and the 10.7 W/K design basis that replaces the 12.5 W/K twin value for sizing, are in section 5.19.

**Question.** Three questions a reviewer would ask next. (a) The twin assumes 12.5 W/K from cells to coolant; the 3D FEM gives 8.0–10.7 W/K for the same plates. What happens to R4 at the FEM's values? (b) Which AIS-156 pack and BMS items does the design already cover, and which are missing? (c) Does a thermistor on an ordinary cell see the hottest cell?

**Method.** `fem_bounded()` reruns the 40 °C mission with the cold-plate multiplier set to 8.0/12.5 and 10.7/12.5, and finds the 3 K-margin derate. `ais156_readiness()` checks eleven items from AIS-156 Amendments 2 and 3 (MoRTH/ARAI): microcontroller BMS with all cut-offs, at least four temperature sensors, a BMS input for every thermistor, sensor placement, an additional safety fuse, cell spacing, traceability, IS 16893 cell testing at a NABL lab, BMS EMC to AIS 004, the thermal-propagation test with a warning at least 5 minutes before fire, and the energy left after a 5 % reserve for SOC-estimate error (ASM). The sensing offset is the hottest cell minus the average cell at the 40 °C peak. CLI: `python3 bess_platform.py --ais "R-B 4S5P low-loss"`; both functions are in the browser engine and checked by `web/test_parity.js`.

**Result, cooling (bench-calibrated, `results_ais156.json`).** At 10.7 W/K new R-B reaches 55.80 °C (PASS, 4.20 °C headroom, full mission, no derate). At 8.0 W/K it reaches 58.03 °C (MARGINAL) and keeps 3 K at 96.0 % of the mission current. 10.7 W/K is now the design basis (5.19). *Pre-bench these were 59.5 °C MARGINAL and a 60 °C stop at 316 s; they are kept in git history and in `results_calibration_impact.json`.*

**Result, AIS-156.** 5 MET, 3 GAP, 3 OPEN as first checked; **after the 13 Dec design changes 7 MET, 0 GAP, 4 OPEN** (5.20, `ais156_fixes_study.py`).

| ID | Item | Status | Evidence or action |
|---|---|---|---|
| A1 | Microcontroller BMS, all cut-offs | MET | BQ76920 + MCU; rule C11 |
| A2 | At least 4 temperature sensors | MET | 8 thermistors, 2 per cell group |
| A3 | A BMS input for every thermistor | **GAP** | BQ76920 has 1 thermistor input; 7 must go to MCU ADC channels (mux or larger MCU) |
| A4 | Sensor sees the hottest cell | **GAP** | an average-cell sensor reads 3.7 K low at 40 °C; trip at 56.3 °C on the sensor, or place one where the FEM map shows the hottest cell |
| A5 | Additional safety fuse | **GAP** | none in the BOM; add a pack fuse above the 140 A burst, consider cell-level fusing |
| A6 | Cell spacing | MET | 1.5 mm gap; confirm against the clause value |
| A7 | Traceability | MET | design reference + BPAN-ready passport (5.14) |
| A8 | IS 16893 cells, NABL lab | OPEN | certificate from the supplier |
| A9 | BMS EMC, AIS 004 Part 3 | OPEN | lab test of the built BMS |
| A10 | Thermal propagation, 5 min warning | OPEN | not simulated (5.12 is context only) |
| A11 | Energy after 5 % SOC reserve | MET | 135 Wh at end of life against 100 Wh |

**What changes.** Three cheap design actions follow: route the extra thermistors to the MCU, set the over-temperature trip on the sensor 3.7 K below the cell limit (or move one sensor to the hottest position), and add a pack fuse. None is in the BOM or the cost yet; they are listed as next steps, not claimed as done.

**Limits.** Readiness is on paper only. AIS-156 type approval needs the tests at an accredited lab. The clause values for spacing and fuse rating were not copied into the tool; the items say what to confirm.

### 5.16 Round 10: a per-cell thermal network checks the lumped hot-cell rule

**Question.** The twin has one lumped cell node and estimates the hottest cell as `T_avg + (f² − 1)(T_avg − T_sink)` with the p95 branch factor f = 1.1783. Is that rule optimistic or conservative, and does it change any verdict?

**Method.** `thermal_network_study.py` builds R-B as 20 thermal nodes, one per cell, on the same grid as the 3D Lab and FEM. Each cell gets its own DC resistance (8 % spread) and busbar branch resistance (15 % spread), its own polarisation branch and heat capacity, and its own path to the plates (12.5 W/K / 20). The five cells of a series group share one terminal voltage, so current follows 1 / R_eff(T, SOC) every 0.25 s step and a hotter cell takes more current. Neighbours exchange heat through the holder (G_cc = 0, 0.1, 0.3 W/K, ASM). 300 seeded draws (seed 7), 40 °C, original mission. **Self-check:** with no spread and G_cc = 0 the network reproduces the twin's average-cell peak (54.497 °C) to 0.000 K and its run time (760.25 s).

| Case (R-B, 40 °C, new cells unless noted) | Twin (lumped rule) | Per-cell network, p50 / p95 |
|---|---|---|
| G 12.5 W/K, G_cc 0 / 0.1 / 0.3 | 54.81 °C | 52.90 / 53.46, 52.72 / 53.18, 52.58 / 52.93 °C |
| FEM G 10.7 W/K (design basis) | 55.80 °C | 53.47 / 53.96 °C; all draws keep 3 K |
| FEM G 8.0 W/K | 58.03 °C | 55.15 / 55.69 °C; none reach 60 °C, all keep 3 K |
| End of life, G 12.5 W/K | 57.83 °C, 600 s | 55.21 / 55.89 °C; all draws run 600 s |
| + BMS FET and shunt heat in the cells (3.5 W average, 14.7 W at 140 A) | not in the node (rule C4) | 55.66 / 56.18 °C |

**Answer.** The lumped rule is conservative by about 2.4 K at the p95. Two physical effects the rule ignores pull the hot cell back: a hot cell's own polarisation voltage rises and pushes current to its neighbours within the 30 s time constant, and the burst lasts 20 s of every 300 s, so the worst cell's extra heat is averaged by the module's thermal mass. This agrees in direction with liionpack (worst-cell heat factor p95 1.25 against the twin's 1.39, section 5.10) and in level with the 3D FEM (hottest cell 55.2–57.6 °C at 8.0–10.7 W/K).

**What changes.** No verdict is changed. R-B stays MARGINAL and the aged 40 °C case stays a thermal cutoff, because the published verdicts use the conservative lumped rule until bench tests T2 (heat capacity) and T5 (cell and busbar spread) measure the inputs. The network shows the margin we are not claiming: with per-cell physics the aged module completes the 40 °C mission at about 59 °C instead of stopping at 314.75 s, so the derate rule is a safety margin rather than the only thing keeping the pack under the ceiling. The BMS heat raises the network p95 by about 0.4 K, so leaving it out of the lumped node is smaller than the lumped rule's own conservatism. All values are simulation with ASM spreads and conductances.

### 5.17 Round 11: what makes R-B pass depends on the cold plates (10 Dec 2026)

`cooling_bounds_study.py` reruns R-B (new cells, 40 °C, full run) at the twin's plate conductance and at the 3D FEM's two values for the same plates, and solves for the current scale and the coolant rise that keep 3 K headroom (`results_cooling_bounds.json`).

| Cell-to-coolant (plate) conductance | Peak, full current | Current that keeps 3 K | Coolant rise that keeps 3 K at full current |
|---|---|---|---|
| 12.5 W/K (twin, ASM) | 58.19 °C, MARGINAL | 95.6 % | ≤ 3.63 °C |
| 10.7 W/K (FEM, high end) | 59.46 °C, MARGINAL | 91.2 % | ≤ 2.12 °C |
| 8.0 W/K (FEM, low end) | 60 °C at 316 s, FAIL | 82.7 % | none, not even 0 °C |

The 3.63 °C coolant spec is therefore conditional on the plates reaching 12.5 W/K. Plate conductance (cells to coolant) and radiator conductance (coolant to air, about 25 W/K for the quoted load) are separate numbers. The next gate measures both on the loop and reruns the same decision; it does not assume R-B passes because the radiator reaches 3.6 °C.

Other corrections in this round (all in the deck, this document and `tests/test_round5_claims.py`):

* R11 and four-parallel designs: of the 160 4P designs in the 640-row search, 112 fail R11; the other 48 (24 P42A, 24 Samsung 40T) avoid that failure but fail other requirements. All 40 P28A 4S4P designs fail R11; the earlier pick runs 471.5 s against 480 s.
* No design that keeps the 3 °C margin avoids a hard failure. The cheapest that keeps it, P42A 4S5P (₹17,338), fails R6 (1.87 kg), R12 (1.14 L) and C5.
* BattMo.jl vs PyBaMM (Chen2020, scaled pattern): 16.29 / 23.24 / 669.54 mV RMS at 20 / 30 / 50 % of the mission C-rate. At 50 % both codes reach the 2.5 V cutoff; the cause of the large gap is not yet demonstrated, so agreement is claimed only at the lower loads. The PyBaMM peaks reuse the twin's thermal network and proxy cells.
* FEM, plates under and over: 55.2–57.6 °C under uniform heating; 57.0–59.4 °C in the hot125 case.
* Literature-fitted resistance: 58.93 °C against 57.70 °C with the data-sheet value, both over the first 480 s.
* C4 is 14.70 W against 15 W (0.30 W spare). The 78.7 / 31.7 % shares are nominal simulated shares (32.7 / 10.7 % on the wider coolant range).
* Price check: three dated listings (₹397–459, 6 Dec 2026). R-B stays within budget up to ₹466.70 per cell; at ₹529 it would cost ₹20,246.
* Bench: T5 needs at least 30 cells (about ₹11,910 at ₹397), so it is priced as a separate follow-on, not part of the ≤ ₹5,400 bench day.
* Business: market categories are kept separate; ₹12.3 lakh/yr scenario = 16 × ₹42.75k + 20 × ₹15k + 10 × ₹25k; calibration margin 78.4 % before labour, equipment, acquisition and support. ₹15,960 is the BOM of a rejected simulated design, not a realised saving.
* AIS-156 table is a design-stage self-assessment; A7 means design hash and passport fields, with serial and batch records only at manufacture.

### 5.18 Bench calibration: what changed, and how robust it is (11 Dec 2026)

`calib.json` (section 9.6) replaces nine assumed or data-sheet values with values fitted on cell B-02. Everything else, including the coolant offset (+5 °C, ASM) and the cold-plate conductance (12.5 W/K, ASM), is unchanged. `calibration_impact_study.py` runs R-B in each state; `results_calibration_impact.json` holds the numbers.

| R-B 4S5P low-loss | Pre-bench | Bench-calibrated |
|---|---|---|
| New, 25 °C | 760.25 s, 187.04 Wh, 45.38 °C | 748.25 s, 188.97 Wh, 41.32 °C |
| New, 40 °C (R4) | 760.25 s, 58.19 °C, MARGINAL | 748.25 s, 54.81 °C, PASS (5.19 °C headroom) |
| End of life, 25 °C (R11) | 600 s, 141.74 Wh | 600 s, 145.27 Wh |
| End of life, 40 °C (stress) | 60 °C at 314.75 s, 83.84 Wh | 600 s, 147.56 Wh, 57.83 °C, MARGINAL |
| Checks | 13 PASS, 1 MARGINAL | 14 PASS |
| Current that keeps 3 °C, aged, 40 °C | 81.3 % | 96.6 % (task window: 78–97 %) |
| Coolant offset that keeps 3 °C (full run) | 3.63 °C new; none aged | 7.41 °C new; 4.02 °C aged |
| 640-design search: meet every target | 0 | 7 (3 with no warning) |
| Monte Carlo, under 60 °C / keep 3 °C | 78.7 % / 31.7 % | 98.7 % / 75.7 % |
| R-C 4S5P Ni, new, 40 °C | 59.24 °C | 55.93 °C (4.07 °C headroom) |

Robustness, nine variants that each change one input the bench report itself questions (R-B, 40 °C):

| Variant | New cells | Aged cells | 640 search: meet every target |
|---|---|---|---|
| calib.json as committed | 54.81 °C, 748.25 s, PASS | 57.83 °C, 600 s | 7 |
| Q_cell 2.748 Ah (clamp) | 54.82 °C, 744.5 s, PASS | 57.83 °C, 600 s | 7 |
| cp_cell 950 J/kg·K (pre-bench) | 55.83 °C, PASS | 59.41 °C, 600 s | 3 |
| cp_cell 1100 J/kg·K | 55.25 °C, PASS | 58.54 °C, 600 s | 7 |
| R25 18.0 mΩ (≈ 1 s drop) | 55.22 °C, PASS | 58.39 °C, 600 s | 7 |
| R25 18.8 mΩ (2 s mean, 4 cells) | 55.57 °C, PASS | 58.89 °C, 600 s | 7 |
| OCV from the T1 table | 54.81 °C, 734.5 s, PASS | 57.83 °C, 594.25 s | 7 |
| cp 950 + R25 18.0 | 56.29 °C, PASS | **60 °C at 320 s** | 3 |
| cp 950 + R25 18.8 + Q 2.748 | 56.69 °C, PASS | **60 °C at 318.5 s** | 3 |

Reading: the new-cell hot-day verdict is robust (54.8–56.7 °C, always PASS). The aged-cell result is not: it depends on the heat capacity, whose fit includes the lag of the can-mounted NTC (the report's own note), and on the effective resistance under load (the fitted 17.08 mΩ is an edge extrapolation; B-02's 1 s and 2 s drops give 18.2 and 19.0 mΩ, and the 30 s loaded drop in T4 is 8–13 mV larger than the fitted model, which `calibrate.py` does not score because its pass criterion uses rest periods). Until T2 is repeated with thermal paste and 20 min of heating, and the radiator and cold-plate tests are run, the aged hot-day result stays provisional.

How the uncertainty study treats calibrated inputs: a calibrated parameter is drawn around its fitted value (cp 0.76–1.00 ×, R25 0.97–1.10 ×, R_p 0.84–1.68 ×, τ_p 0.68–1.70 ×, soc_gain 0.70–1.30 ×, R_T_slope 0.89–1.13 ×, R_ic_Ni 0.90–1.15 ×, R_ic_CuNi 0.86–1.17 ×; basis in `bess_platform.py`, UQ_CAL_FACTORS); the coolant offset (3–7 °C), the cooling scale (0.75–1.25) and the cell spread (5–11 %) keep their ASM ranges. Drivers of the 40 °C peak: coolant offset r = +0.62, cooling −0.53, cell spread +0.50. Which test removes most doubt now (mutual information, 1,000 draws): cold-plate conductance 16.8 %, radiator 16.0 %, T5 spread 8.9 %, T2 3.5 %, T4 3.1 %, T3 1.8 %.

Two implementation changes made the calibration take effect everywhere: `load_calibration` writes Q_cell and R25 into the P28A's library entry (before, code that scales a cell's resistance — the uncertainty study, the tornado, the literature fit — scaled the data-sheet value, which `build()` then overrode), and `extra_studies.py`, `bom_sensitivity.py` and `coolant_offset_literature.py` now read the values they quote from the committed studies instead of typing them in.

### 5.19 Cooling design basis and interface requirement (13 Dec 2026)

**Decision.** The 3D FEM of the chosen plate layout (two 4 mm aluminium plates under and over the cells) gives a cell-to-coolant conductance of 8.0–10.7 W/K; the twin's built-in value is 12.5 W/K (ASM). Sizing at a value above every FEM result would be optimistic, so **10.7 W/K is now the design basis** and 12.5 W/K is reported only as the optimistic case. Source: `design_basis_study.py` → `results_design_basis.json` (bench-calibrated engine, 40 °C day; G defined as in the FEM: total cell heat ÷ (mean cell − coolant temperature)).

| R-B, 40 °C day | 12.5 W/K (optimistic) | **10.7 W/K (design basis)** | 8.0 W/K (FEM low) |
|---|---|---|---|
| New: peak, verdict | 54.81 °C, PASS | **55.80 °C, PASS, 4.20 °C headroom, every check PASS** | 58.03 °C, MARGINAL |
| New: coolant rise keeping 3 °C | 7.41 °C | **6.33 °C** | 3.81 °C |
| End of life: peak | 57.83 °C (600 s) | **58.87 °C (600 s), MARGINAL** | 60 °C at 316.75 s |
| End of life: keeps 3 °C | ≤ 4.02 °C or 79–96 % current | **≤ 2.68 °C or 79–92 % current** | 78–86 % current |
| R-C new | 55.93 °C | 57.03 °C (misses 3 °C) | 59.51 °C |
| 640-design search: meet every target | 7 | **3 (all Cu-Ni; R-B the only one with no warning)** | 0 |

**Interface requirement.** IR-1 (module side): assembled cell-to-coolant conductance ≥ 10.7 W/K. IR-2 (vehicle side): coolant at the module inlet ≤ 6.33 °C above ambient while rejecting 66 W (new cells) at ≥ 0.5 L/min 50/50 water-glycol (CFD base case), and ≤ 2.68 °C at 90 W at end of life unless the BMS derate (79–92 % current, a revised mission) is enabled. With 5 W of pump heat that is a radiator of about 11 W/K (new) and 36 W/K (end of life without derate); all four published 240 mm radiators in `results_coolant_lit.json` meet the first, only the slim 240 mm at 2400+ rpm the second.

**Acceptance tests (no lithium cells).** AT-1 plate conductance: 20 aluminium dummy cells with cartridge heaters in the production plates and pads, fixed coolant inlet temperature, 20 / 40 / 70 W, steady state, thermocouple on every dummy cell and at inlet and outlet; pass if G ≥ 10.7 W/K at every power. AT-2 vehicle loop: 66 W and 90 W heater block in place of the module with the real pump, radiator and fans at 0.5 L/min; pass if the module-inlet coolant is ≤ 6.33 °C above the radiator inlet air at 66 W and ≤ 2.68 °C at 90 W (or the derate is enabled). A missed value is entered in the Studio or the study script and the decision is re-run; nothing is rebuilt.

### 5.20 Design-basis Monte Carlo and search, AIS-156 gaps closed (13 Dec 2026)

**Why.** 5.19 moved the headline to the 3D FEM's 10.7 W/K, but the Monte Carlo (98.7 % / 75.7 %) and the search funnel were still computed around the twin's 12.5 W/K. `design_basis_extras_study.py` reruns both at the design basis (same engine, seed 7, 300 draws, same ranges; only the cooling range is centred on 10.7 W/K).

| R-B, new cells, 40 °C, 300 draws | at 12.5 W/K (optimistic) | **at 10.7 W/K (design basis)** |
|---|---|---|
| Under 60 °C, coolant 3–7 K | 98.7 % [97.3–99.7] | **94.0 % [91.3–96.7]** |
| Keep 3 K, coolant 3–7 K | 75.7 % [70.7–80.3] | **53.0 % [47.3–58.7]** |
| Under 60 °C / keep 3 K, coolant 3–15 K | 56.0 % / 26.7 % | **44.3 % / 20.7 %** |
| R-C under 60 °C / keep 3 K, coolant 3–7 K | 94.7 % / 50.3 % | 83.0 % / 26.7 % |
| Hot-day peak p5 / p50 / p95 | 53.0 / 55.8 / 58.8 °C | 53.9 / 56.8 / 60.0 °C |

Acceptance check A6 (≥ 90 % under 60 °C) still passes at the design basis. Search at 10.7 W/K: 640 designs, 440 within budget, 8 with no hard failure (cost ignored), 7 within budget with no hard failure, **3 meet every target, 1 with no warning (R-B)**. All four Ni-strip designs fall inside the 3 K band (2.96 K); only Cu-Ni keeps it.

**India check at 10.7 W/K.** Average hot-month day: 14 of 17 cities PASS at full current; Nagpur 92 %, Raipur 98 %, Ahmedabad 98 % current keeps 3 K (MARGINAL at full current). Record day: 15 of 17 need a derate, 12 reach 60 °C at full current; 20 of 640 designs survive 49 °C at full current, none within mass and cost. The per-city BMS derate remains the answer.

**AIS-156 GAPs closed** (`ais156_fixes_study.py`): A3 thermistor inputs → CD74HC4051 8:1 mux into one MCU ADC pin (MET); A4 sensing → firmware trip on the average-cell sensor at 55.5 °C = 60 °C minus the largest hot-to-average offset (4.5 K, aged cells at 25 °C, 10.7 W/K; checked over new/aged × 25/40 °C × 10.7/12.5 W/K), no nuisance trip in any of the eight runs (MET); A5 pack fuse → 200 A fuse bolted on the + terminal, module ₹18,686 and 1,457 g (a separate holder would give ₹19,239, R7 FAIL). The prospective short circuit is 996–1,316 A, above a 1 kA MIDI fuse's breaking capacity with a 1.5× factor, so A5 stays **OPEN** until a fuse data sheet shows ≥ 2 kA. Result: **7 MET · 0 GAP · 4 OPEN**. Budget spare after the fixes ₹314: R-B stays in budget up to ₹443.20 per cell (dated listings ₹397–459), so a supplier quote is now a gating item.

## 6. Conflict and limit checker

The checker runs after every simulation and every dashboard change.

| ID | Rule | Limit | Level |
|---|---|---|---|
| C1 | Hot-cell temperature during the mission (R3, R4) | below the hottest-cell screening ceiling (60 °C, DES) | FAIL |
| C1a | Hot cell within 5 K of the limit | derate | shown as the derate line and t55 |
| C1b | Margin to the limit below 3 K | inside model uncertainty | MARGINAL, never shown as PASS |
| C2 | Branch current at the burst | mean above rating: FAIL; worst (p95) above rating: WARN | FAIL or WARN |
| C3 | Cell voltage inside the window | 2.5–4.2 V | enforced as the cutoff |
| C4 | BMS FET and shunt dissipation | at most 15 W | WARN |
| C5 | Cell inside its datasheet charge window, 1C charge on a 40 °C day | per cell | FAIL or MARGINAL |
| C6 | Charge current above the cell maximum | per cell | FAIL |
| C7 | Model and thermistor disagree | over 5 K for 10 s | FAIL (sensor fault), self-test |
| C8 | A BQ769x0 variant covers NS | 3–15 cells | FAIL |
| C9 | PCM melt window above the design ambient | upper melt point above 40 °C | FAIL |
| C10 | Overall: every requirement and hard rule met | no FAIL anywhere | FAIL / PASS |
| C11 | Sense-resistor voltage at peak against the OCD range | peak × 1.1 × R + 2.5 mV ≤ 100 mV | FAIL |
| C12 | PCM fits in the foam between the cells | molten volume ≤ free volume | WARN |

v3 codes everything except C7. C7 is exercised by the self-test in 6.2 because it needs a live sensor.

### 6.1 Verdicts

| Check | Baseline | Option 1 | Option 2 | Option 2b | Ablation 2a | **R-B** |
|---|---|---|---|---|---|---|
| R3, 25 °C | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R4, 40 °C | FAIL | FAIL | FAIL | MARGINAL | FAIL | MARGINAL |
| R5 | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R11, end of life | FAIL | FAIL | FAIL | FAIL | FAIL | PASS |
| C2, branch current | WARN | WARN | WARN | WARN | WARN | PASS |
| C4, BMS heat | WARN | WARN | WARN | WARN | WARN | PASS |
| C5, charge window at 40 °C | PASS | PASS | PASS | PASS | PASS | PASS |
| C9, PCM above 40 °C | n/a | FAIL | FAIL | PASS | n/a | n/a |
| C12, PCM fits | n/a | n/a | WARN | WARN | n/a | n/a |
| C6, C8, C11, R6, R7, R8, R12 | PASS | PASS | PASS | PASS | PASS | PASS |
| **C10 overall** | FAIL | FAIL | FAIL | FAIL | FAIL | **PASS** |

The checker finds four kinds of problem:
- **Requirements that a design misses:** R4, R11.
- **Conflicts between assumptions inside one subsystem:** a 35 °C PCM at a 40 °C ambient (C9), and a cell's charge window against the climate (C5).
- **Interface conflicts:** cells against busbar against BMS (C2, C4, C11).
- **Mechanical conflicts:** PCM volume against the free space between cells (C12).

### 6.2 Sensor-fault self-test

A thermistor reading 12 K low is injected at 100 s into a simulated Option 2 run. The plausibility check flags it at 109 s, inside the 15 s target of R10. This tests the checker logic only. Until test T2 gives the real model error, a model-against-sensor check could give false alarms, so the first line of detection is a comparison of the two thermistors on each cell group. The model check is a second layer.

### 6.3 Model self-checks

`verify()` runs these on every run. None of them needs bench data.

| Check | Result |
|---|---|
| Thermal node against its closed-form solution (100 W into one conductance) | 41.7432 °C against 41.7424 °C, difference 0.001 K |
| Time step 0.25 s against 0.05 s, design 2a at 25 °C | 143.42 against 143.41 Wh; 51.65 against 51.64 °C |
| Energy balance, 2a: OCV energy minus delivered, against heat | 19.05 against 18.93 Wh, residual 0.12 Wh (the energy still in the polarization branch) |
| Scaling: 4S8P against 4S4P on the same mission | more energy (308 against 143 Wh) and cooler (36.6 against 51.7 °C), as it must be |
| Same inputs twice | identical outputs |
| Python engine against browser engine, 10 designs | 202 numbers within 0.05 % (the remaining difference is the 1 mL rounding of volume), all verdicts identical |
| Same, uncertainty study and 640-design search | identical probabilities, percentiles, pass counts and front |

These show the equations are solved correctly and consistently. Whether they match a real cell is what section 9 is for.

---

## 7. Traceability (closest design R-B, bench-calibrated)

| Requirement | Component | Assumption / input | Model | Result | Tag | Evidence still needed |
|---|---|---|---|---|---|---|
| R1 14.4 V, ≥ 11.2 Ah | 20 × P28A, 4S5P | capacity 2.760 Ah per cell (T1) | hand calculation | 14.4 V, 13.8 Ah, 198.7 Wh | calibrated | — (T1 done; clamp value 2.748 Ah) |
| R2, C2 140 A peak | Cu-Ni busbar, 5 branches | 8 % cell spread (ASM), 15 % branch spread (ASM), R_ic 0.81 mΩ (T5b) | Monte Carlo, C2 | factor 1.177, worst 33.0 A, PASS | ASM (spread) | T5a on 30+ cells |
| R3 < 60 °C at 25 °C | liquid cold plates | G 12.5 W/K, sink + 5 K (ASM); cp, R from T2/T3/T4 | thermal model | 41.3 °C, PASS | calibrated cell, ASM loop | radiator and cold-plate tests |
| R4 < 60 °C at 40 °C | liquid loop, derate rule | sink at ambient + 5 K (ASM) | thermal model, derate sweep | 54.8 °C, PASS, 5.19 K headroom; k = 1.00 | calibrated cell, ASM loop | radiator test (coolant offset), cold-plate test, T2 repeat with paste |
| R5 ≥ 100 Wh, 480 s | cells, busbar | R(T, SOC), polarization (T3, T4); generic OCV | electrical model | 189 Wh, 748 s | calibrated | OCV table from the T1 CSV |
| R11 end of life | cells | 80 % capacity, 1.5 × R (ASM) | electrical + thermal | 145 Wh, 600 s | ASM (ageing) | cycling data or an aged cell |
| R6 ≤ 1.5 kg | BOM | part masses | roll-up | 1434 g | ASM | weigh the mock-up |
| R7 ≤ ₹19,000 | BOM | list prices at ₹95/USD, ±30 % | roll-up | ₹18,216 | EST | vendor quotes in rupees |
| R8 ≤ 1.5 h | CC-CV charger | CC to 80 %, 0.5 h CV | charge model | 1.30 h (bench T6: 1.44 h on a hobby charger, within ±20 %) | ASM | charger with short, thick leads |
| R9 protection | BQ76920, low-loss FETs, 0.25 mΩ shunt | thresholds in hardware | C4, C11 | 41 mV at peak, 14.7 W | DS | trip-point and FET-drop bench check |
| R10 sensor fault | dual thermistors, model cross-check | 5 K, 10 s | C7 | flagged at 109 s (model); bench T7: alarm and relay in 0.1 s | measured (T7) | — |
| R12 ≤ 1.0 L | 5 × 4 grid, cold plates, enclosure | 1.5 mm gap, 4 mm plates under and over the cells, 2 mm walls | geometry | 0.82 L, 104.5 × 84.4 × 93.2 mm, 242 Wh/L | ASM | measure the mock-up |

`results*.json` hold this table for every design, with each line marked `datasheet`, `uncalibrated (ASM)` or `calibrated`. The Studio and the dashboard show it live; both start bench-calibrated.

---

## 8. Safety approach

This is a design aid and a checklist, not a certification claim.

Hazards covered: over-temperature (a hot cell above 60 °C speeds ageing and cuts margin), over-current, over- and under-voltage, charging outside the cell's window, and sensor failure. Thermal runaway is not simulated. Self-heating in NMC cells can start somewhere between roughly 80 and 130 °C depending on the cell and its state of charge, so 60 °C is a limit for ageing and margin in this model, not a runaway threshold. We have not reviewed the P28A abuse data.

ISO 26262 and UAV airworthiness practice are used only for vocabulary. No ASIL is claimed, and the BQ76920 is a commercial part. The module is 14.4 V, so the safe state is open charge and discharge FETs.

| Mechanism | Implementation | Requirement |
|---|---|---|
| Hardware OV, UV, OC, short circuit | BQ76920 thresholds with FET drive; C11 confirms the OCD range | R9 |
| Over-temperature disconnect | two thermistors per cell group, trip at 60 °C, hard limit 65 °C | C1 |
| Derating | cut the burst when the hot-cell estimate passes 55 °C, by the k in 5.6 | C1a |
| Charge inhibit | no charge outside the cell's charge window (0–60 °C for the P28A) | C5 |
| Sensor plausibility | thermistor against thermistor first, model against thermistor second | C7 |
| Safe state | FETs open, latched until manual reset | R9 |

A simulation can raise a warning or ask for derating. The independent hardware protection is the safety layer. Bench safety is in `bench/BENCH_TEST_GUIDE.md`: one cell at a time, at most 5 A, fire-resistant tray, fuse, thermal cut-out, never unattended.

---

## 9. Validation and calibration

### 9.1 Plan

The model is only as good as its calibration. All seven tests were run in December 2026 on one P28A (cell B-02), with four cells for the DC-resistance spread; results in 9.6. The radiator and cold-plate tests are still to do. All of them use one cell at a time at 5 A or less, plus 10 A through a busbar strip only.

| Test | Procedure | Calibrates | Pass criterion |
|---|---|---|---|
| T1 Capacity and OCV | 0.2C discharge, 4.2 to 2.5 V | Q_cell, OCV table | Ah within ±5 % of datasheet |
| T2 Heating | 5 A for 10 min in still air, then 10 min rest | cp_cell (G of one cell for reference) | replay within ±2 K |
| T3 Ambient | T4 at 50 % SOC after a 1 h soak at ≥ 35 °C | R_T_slope | uncertainty under 30 % |
| T4 Pulses | three 5 A × 30 s pulses and one 2 A pulse, at 100, 50, 20 and 10 % SOC, 10 samples/s | R25, R_p, τ, soc_gain | voltage replay within 20 mV during rests |
| T5 Spread and busbar | DC resistance of every cell; mV drop of each branch strip at 10 A | cell_sigma, R_ic | 30+ cells; ±20 % between branches |
| T6 Charge | one CC-CV log at 1C | CC fraction, CV taper | within ±20 % |
| T7 Sensor fault | unplug or bias a thermistor during T2 | C7 | flagged within 15 s |

Heat scales with I²R, so a 5 A test makes about 2 % of the heat of a 35 A one. The tests calibrate the model's structure (R, C, R_p, τ), and the calibrated values are then used at full current. That extrapolation is a stated limitation.

### 9.2 Pipeline

`calibrate.py` reads the CSV logs (format in the guide) and fits each parameter from its test. Then it **replays each test with the fitted model** and checks the pass criterion. Only parameters that pass, and whose statistical uncertainty is acceptable, are written to `calib.json`. Passing that file to `bess_platform.py` or loading it in the dashboard replaces those values, and every result and trace line that depends on them changes from "uncalibrated (ASM)" to "calibrated".

The estimators:
- **R0:** extrapolate one second of samples on each side of every current step to the step instant.
- **R_p and τ:** a three-parameter least-squares fit of each relaxation.
- **soc_gain:** from the low-SOC pulses, using the SOC at each step.
- **Temperature slope:** the ratio of R0 at the two ambients.
- **Heat capacity:** a Nelder–Mead fit of the heating-and-cooling curve.
- **OCV:** V + I·(R0 + R_p) along the 0.2C discharge, as a local straight-line fit at each table point.

### 9.3 Checking the pipeline before real data exists

`make_synthetic.py` writes bench files in the exact format from a single-cell model whose known values (`bench/selftest_synthetic/KNOWN_ANSWERS_generator_inputs.json`, never read by the fit) differ from our assumptions, with logger-like noise (2 mV, 10 mA, 0.2 K). **These are synthetic files, not measurements.** `calibrate.py` recovered:

| Parameter | True | Fitted | Error |
|---|---|---|---|
| Q_cell | 2.72 Ah | 2.720 Ah | 0.0 % |
| R25 | 21.5 mΩ | 21.7 mΩ | +1.1 % |
| R_p | 6.5 mΩ | 6.47 mΩ | −0.5 % |
| τ | 24 s | 23.8 s | −0.7 % |
| soc_gain | 0.45 | 0.433 | −3.7 % |
| cp_cell | 1020 J/kg·K | 1021 J/kg·K | +0.1 % |
| R_T_slope | 0.012 /K | 0.0134 /K | +11.5 % (±0.0009 from a 10 K gap) |
| R_ic, nickel | 2.6 mΩ | 2.26 mΩ | −13 % (4 branches) |
| cell_sigma | 6 % | 5.9 % | −1 %, but held back: 16 cells give ±18 % |
| OCV table | | | at most 2 mV at 10 points |

The check paid for itself. The first version of the script overestimated τ by 38 %, because a fit on the logarithm of a noisy decay is biased. It also overestimated soc_gain by 33 %, because SOC falls during the 10 % SOC pulses. Both are fixed. The check also set the procedure: repeat each pulse three times, use a wide temperature gap for T3, and measure 30 or more cells for the spread. What it cannot show is that the model structure fits a real P28A. Only the bench day can show that.

### 9.4 Minimum evidence before any test

Compare the model's discharge voltage with the P28A datasheet curves at 1C, 10 A and 30 A. A non-live mock-up with inert cells (5 × 4 grid, cold plates under and over the cells, BMS position) checks the 104.5 × 84.4 × 93.2 mm envelope and the mass roll-up. It shows geometry only.

### 9.5 External evidence: the model against published P28A data

This is not our own measurement. It is the best evidence available before the bench day, and it compares the model with published numbers that we did not tune to. `python3 bess_platform.py --evidence` runs it: a single bare cell in still air (G = 0.06 W/K, ASM), discharged at constant current to 2.5 V.

| Condition | Published | Model | Reading |
|---|---|---|---|
| 0.56 A, 23 °C | **2.745–2.787 Ah measured on four cells** (independent test, source 19); spec minimum 2.70 Ah | 2.800 Ah | within 0.5–2 % of measurement |
| 2.8 A, 23 °C | spec minimum 2.60 Ah | 2.800 Ah | above minimum |
| 10 A, 23 °C | spec minimum 2.55 Ah | 2.800 Ah | above minimum; **no rate-capacity loss in the model** |
| 15 A / 20 A, 23 °C | spec minimum 2.50 Ah | 2.800 Ah | as above |
| 2.8 A, 45 °C | spec minimum 2.60 Ah | 2.800 Ah | above minimum |
| 2.8 A, 0 °C | spec minimum 2.10 Ah | 2.800 Ah | **the model has no cold-capacity loss: do not use it below about 15 °C until calibrated** |
| 30 A, still air | an independent reviewer stopped his test because the cell got hot (source 20) | the cell passes 100 °C | qualitatively consistent; T2 sets the number |

The comparison exposes two real gaps:
- The generic OCV table has no knee below 0 % SOC, so the model gives the full rated capacity at any current.
- It has no low-temperature capacity loss.

Neither is visible from inside the model, and both are what T1 and T4 calibrate. In the meantime we bound the first gap with the manufacturer's own guarantee: we re-ran the finalists with every cell at the **specified minimum of 2.50 Ah** instead of 2.8 Ah.

| Cells at 2.50 Ah (spec minimum) | 25 °C mission | 40 °C mission | End of life | R5 | R11 |
|---|---|---|---|---|---|
| v2 pick (2a, 4S4P) | 546 s, 131 Wh | stops at 311 s | 416 s, 98 Wh | PASS | **FAIL** |
| **R-B (4S5P)** | 670 s, 167 Wh | finishes, 59.0 °C peak | 541 s, 128 Wh | PASS | **PASS** |

The recommendation survives the manufacturer's worst-case capacity. The hot-day margin shrinks to 1 K, which is why the radiator specification and the derate rule are conditions.

Ageing anchor: the specification guarantees at least 80 % capacity after 500 cycles at 10 A and 23 °C, and a review of the spec quotes 400 cycles to 80 % at 20 A (source 18). The R11 end-of-life scenario (80 % capacity) therefore corresponds to roughly 400–500 such cycles. R-B still meets R5 there; the v2 pick does not.

---

### 9.6 Bench results (T1–T7, cell B-02) and the calibration in force

Source: `BESS-Twin_Bench_Test_Report_T1-T7.pdf` (lab bench test report, 10 pages; raw logger CSV files archived offline by the team). Five lab days, ambient 22.9–27.3 °C, one ESP32 + INA226 logger (current reads +0.45 % high against the clamp meter; voltage about 2 mV low against the multimeter).

| Test | Frozen prediction | Measured | Outcome |
|---|---|---|---|
| T1 capacity, 0.56 A to 2.5 V | 2.80 Ah, 10.3 Wh | 2.748 Ah (clamp; logger 2.760 Ah), 10.07 Wh, −1.9 % | within ±5 % |
| T2 heating, ≈ 5 A for 10 min | +8.8 °C at 5.00 A (module-air setting) | +3.7 °C at 4.79 → 4.30 A on a 0.82 Ω resistor | prediction missed; re-fitted (replay 0.19 °C) |
| T3 warm ambient (40.8 °C) | drop ≈ 14 % smaller at 35 °C | 18.9 % smaller over 15.8 K | slope 0.0124 /K (model had 0.015) |
| T4 pulses, 5 A | 100–125 mV drop | 91–104 mV; 10 % SOC run failed replay (49 mV), re-test at 15 % passed (19.0 mV, limit 20) | prediction missed low; re-fitted |
| T5a DC resistance, 4 cells, 2 s | 20 mΩ ± 8 % | 18.2–19.6 mΩ, spread 3.4 % | spread not written (4 cells; 30 needed) |
| T5b busbar, 10 A (9.96 A) | Ni ≈ 30 mV | Ni 31.4–32.8 mV (3.23 mΩ), Cu-Ni 8.0–8.2 mV (0.81 mΩ); two "nickel" strips were plated steel (excluded) | within ±20 % |
| T6 1C charge | 1.30 h | 1.44 h (86.4 min; CC→CV at 39 min, lead drop) | within ±20 % |
| T7 sensor fault | flagged ≤ 15 s | alarm and relay in 0.1 s (open and 100 Ω short) | met |
| Radiator / coolant offset | +5 °C (ASM) | not run (needs the vehicle-side loop) | pending |

`calibrate.py` wrote nine values (Section 10 of the report); they are `calib.json`, in SI units. Not written: cell_sigma (3.4 % from 4 cells, ±41 % confidence) and the OCV table (the report's T1 table is used only in the OCV variant of 5.18).

Caveats the report states and the model carries: the heat-capacity fit (1246 J/kg·K against 950 assumed and 960–1040 J/kg·K published for 18650 cells) includes the lag of the can-mounted NTC, so T2 should be repeated with thermal paste and 20 min of heating; Q_cell 2.760 Ah is the logger figure; every single-cell test ran on B-02, so cell-to-cell variation is not calibrated. Effect of each on the verdicts: section 5.18.

## 10. User value and business viability

### 10.1 What the user gets

- **Mistakes caught before parts are ordered.** In this study alone the checker found:
  - a reference design that fails at end of life (R11)
  - a PCM that does not fit the space it was drawn into (C12)
  - a cell whose charge window cannot handle a 40 °C day (C5)
  - a 15 A cell proposed for a 28 A branch (C2)
  - a BMS power path that cooks itself at 29 W (C4)
  - a shunt that would have defeated the BMS overcurrent range (C11, from v2)

  Building and testing one wrong module costs its bill of materials (₹10,545–₹20,473 here) plus days of build and test. Discovering R11 after the cells have aged costs a redesign.
- **Exploring the design space in seconds.** Six cell and layout variants ran from one 20-line JSON file in about 10 s. All 640 combinations run in about 14 s in Python and about 2 s in the browser. In the browser, both designs recompute in about 0.25 s.
- **Confidence, not just pass or fail.** The uncertainty study says how likely each verdict is, and which test would most reduce the doubt. A team can spend its one bench day where it matters.
- **Reviewable decisions.** Every number traces to a requirement, an assumption and the test that would confirm it, and each is tagged DS, ASM or calibrated.
- **A path from assumption to evidence for about one day of bench work** with student-lab equipment (section 9).

### 10.2 Market context

These figures are context, not our addressable market:
- India's battery management system market was about USD 278–282 million in 2024. Forecasts put growth at about 18–20 % a year, reaching about USD 700 million by 2029 (sources 10, 11).
- India is the third-largest EV ecosystem by number of companies, after the US and China (source 12).
- Student EV design is growing fast. The 2026 eBAJA physical round had 90 electric teams, up from 8 in its first year (sources 13, 14).

The comparable commercial tool is MATLAB with Simscape Battery. Its academic annual licence lists MATLAB at USD 330 and Simscape Battery at USD 330 (about ₹31,350 each at ₹95/USD), and Simscape Battery also needs Simulink and Simscape (sources 15, 16). Open-source solvers such as PyBaMM are free. So paid value has to come from the workflow (checker, traceability, calibration, browser access), not from the solver.

**Market sizing (10 Dec 2026, hypothesis with sources).** India's battery-simulation software market is estimated at US$42.5 million in 2025, growing to US$109 million by 2030 ([MarketsandMarkets, India battery simulation software](https://www.marketsandmarkets.com/Market-Reports/geography/battery-simulation-software-market/India)). Reachable users today: 222 e-2W makers (source 3), 95 Indian drone makers holding DGCA type certificates by December 2025 ([NIIR drone market note, citing DGCA](https://www.niir.org/market-research/drone-market)) and 90 eBAJA teams (source 4). At the top of the start-up and team price hypotheses (₹57k and ₹20k a year) that is about ₹2.0 crore a year. A three-year goal of 16 firms, 20 teams and 10 calibrations gives about ₹12 lakh a year. Running cost is close to zero (static page on the user's laptop); a calibration at ₹25k against a bench day of at most ₹5,400 leaves about 78 % gross margin. None of these prices has been tested with a buyer.

### 10.3 Offer

| Tier | Who | What | Price |
|---|---|---|---|
| Free | students, teaching | engine, dashboard, cell library, configs, calibration scripts | free, open source |
| Team | student and research teams | saved projects, PDF design-review export, shared assumption libraries | hypothesis: ₹10,000–20,000 per team per year |
| Start-up seat | early-stage battery, drone, EV firms | the above plus extended cell library and pack-level models (next step) | hypothesis: ₹28,500–57,000 (USD 300–600) per seat per year, under one academic MATLAB + Simscape Battery seat |
| Calibration service | anyone | customer sends cells or logs, we return a calibrated model and a report | hypothesis: ₹25,000 per cell type |

Costs are low: a static web page with no server compute, and Python that runs on the user's laptop. The prices above are **hypotheses to test, not findings.** `INTERVIEW_KIT.md` holds the Van Westendorp questions that will test them.

### 10.4 How we will test the idea

| Step | Method | Proceed if |
|---|---|---|
| 1. Problem | 10–15 interviews with student teams and start-up engineers (`INTERVIEW_KIT.md` part 1) | at least 6 describe the separate-spreadsheet, found-out-too-late problem unprompted |
| 2. Usability | 5 users, five timed tasks on the dashboard (part 2) | median under 15 minutes to a passing design, without help |
| 3. Willingness to pay | Van Westendorp with the interviewees (part 3) | the acceptable range overlaps the hypothesis in 10.3 |
| 4. Calibration pilot | one team runs the bench day and `calibrate.py` | every written parameter meets its section 9 criterion |

**Status: not started.** We report only real counts when it is done.

### 10.5 Cost against performance

| Against the baseline | Cost | Mass | Volume | 25 °C mission energy | Hot day | End of life |
|---|---|---|---|---|---|---|
| R-B | +73 % | +49 % | +41 % | 5.1 × (187 against 37 Wh) | finishes (MARGINAL) | passes |

The baseline cannot finish the mission at all, so the extra cost buys the ability to do the job, including on a hot day and at end of life. Against the v2 pick (2a), R-B costs ₹2,256 and 233 g more, and it is the first design that passes every requirement.

### 10.6 Scaling

1. **Module to pack.** NS up to 15 already selects the right BQ769x0. A 96S pack needs isolation, creepage and contactor models, which this version does not have.
2. **New cells.** A new cell is one entry in the library: datasheet values with tags and a source.
3. **Thermal detail.** The model can go from lumped to per-cell nodes, which would let the Monte Carlo place the hot cell on the plate.
4. **Integration.** Today it exports JSON and markdown. FMU export for co-simulation is a later step.

---

## 11. Limitations, risks, next steps

Limitations:

1. The thermal model is lumped. Temperature differences between cells come from the Monte Carlo current factor, not from geometry. A 20-node per-cell network (5.16) shows this rule is about 2.4 K conservative; verdicts keep the lumped rule until bench data exist.
2. Resistance, polarization, heat capacity and busbar resistance are bench-fitted on one cell (9.6); the heat capacity includes sensor lag. PCM data, convection, the coolant coupling and offset, the cold-plate conductance and the end-of-life factors are still ASM. Absolute temperatures may be off by several kelvin. Rankings and trends are more reliable than absolute values, and the MARGINAL band exists for this reason.
3. The 40 °C conclusion depends on the coolant offset. No radiator has been measured. Bench-calibrated, the 3 K headroom holds up to a 7.41 K offset with new cells (about 10 W/K of radiator) but only up to 4.02 K with aged cells (about 24 W/K) (`results_coolant_lit.json`).
4. Low-current tests calibrate the structure, and the jump to 28–35 A per cell relies on I²R scaling.
5. Geometry is an envelope estimate. The cold plates sit under and over the cells; the 3D FEM (Annexure 26) gives this layout G = 8.0–10.7 W/K against the twin's assumed 12.5 W/K, with a hottest cell of 55.2–59.4 °C that brackets the twin's 58.19 °C. The 3D views draw that geometry. The colours show the lumped model's two temperatures, the hot cell and the module average. They are not a per-cell thermal map, and which cell is drawn as the hot one is illustrative.
6. Costs are small-quantity retail, ±30 %. Two cell prices and the low-loss BMS cost are assumptions.
7. The ageing index is relative and temperature-only. End of life is a fixed 80 % / 1.5 × scenario, not a degradation model.
8. The 47 °C PCM latent heat (170 kJ/kg) is a guess. PCM leakage, foam compatibility and pump reliability are not modelled.
9. The mission and R4–R8, R11, R12 are our assumptions.
10. The generic OCV table has no knee below 0 % SOC, and the model has no low-temperature capacity loss, so it gives full capacity at any current and temperature (found in 9.5). The finalists are re-checked at the specification's minimum capacity, but below about 15 °C the model should not be used until T1 and T4 are done.
11. The cell values are measured on one cell (B-02); no module or aged cell has been measured. Cooling is sized at the FEM's 10.7 W/K and specified as IR-1 / IR-2, to be checked by acceptance tests AT-1 / AT-2 (section 5.19). A usability test with 2 external testers was run on 11 Dec 2026 (DESIRABILITY.md §4).
12. BMS FET and shunt heat (about 3.5 W averaged over M1) is checked by rule C4 but not added to the cell thermal node (section 4.2); the per-cell network (5.16) puts its effect at about +0.4 K on the hot cell.

| Risk | Impact | Mitigation |
|---|---|---|
| Aged-cell hot-day margin is only 0.2–2.2 K (bounded by the T2 refit; coolant offset ASM) | aged mission derated on hot days | T2 repeat with thermal paste; derate rule at 55 °C; radiator ≥ 24 W/K for aged cells |
| Coolant offset above 4 K | aged pack loses the 3 K margin at 40 °C | radiator test before release; the checker re-runs with the measured offset |
| Low-loss BMS path at 14.7 W against 15 W | FET overheating | bench FET-drop check; heat-sink the FETs to the cold plate |
| Mass 1434 g against 1.5 kg | no headroom for added parts | weigh the mock-up early; the BOM roll-up flags any addition |
| Model assumptions wrong | false confidence | calibration pipeline, uncalibrated flags, MARGINAL band, parity test |
| Model-based sensor check false alarms | nuisance disconnects | two-thermistor comparison first; set the model threshold from T2 error |

Next steps, in order:
1. Run acceptance tests AT-1 (plate conductance ≥ 10.7 W/K, heated aluminium dummy cells) and AT-2 (vehicle loop ≤ 6.33 °C above ambient at 66 W) (section 5.19).
2. Repeat T2 with thermal paste under the NTC and 20 min of heating; re-fit cp_cell.
3. Load the T1 CSV's OCV table into `calib.json` and re-run.
4. Weigh and measure a mock-up; bench-check the low-loss FET drop.
5. Repeat the usability test with more users on the bench-calibrated site.

Later: per-cell thermal nodes, a PyBaMM cross-check of the electrical model, and pack-level isolation models.

---

## 12. Sources

Check each against the current manufacturer document before quoting.

1. Molicel, INR-18650-P28A Product Data Sheet v1.3 (80093): 4.2 V charge, 2.8 A standard, 8.4 A maximum charge; earlier revisions list 6 A. https://www.molicel.com/wp-content/uploads/INR18650P28A_1.3_Product-Data-Sheet-of-INR-18650-P28A-80093.pdf
2. Molicel, INR-21700-P42A product data sheet (4.2 Ah, 45 A, 16 mΩ DC at 10 A / 1 s, 70 g max, charge 0–45 °C).
3. Samsung SDI, INR18650-30Q specification v1.0 (15 A, ≤ 26 mΩ AC 1 kHz, 48 g max, max rapid charge 4 A).
4. Texas Instruments, BQ76920/BQ76930/BQ76940 datasheet, SLUSBK2.
5. ETA Solution, ETA3000 inductive active balancer datasheet (vendor claims).
6. Paraffin PCM supplier datasheets, 35 °C and 47 °C classes.
7. Literature on hybrid PCM, metal-foam and liquid battery cooling; passive and active balancing; Bernardi heat generation; lumped thermal models (context).
8. ISO 26262 (vocabulary only).
9. TELIPORT Season 4, Case Study 2.
10. [IMARC Group, India Battery Management System Market](https://www.imarcgroup.com/india-battery-management-system-market): USD 278 million in 2024.
11. [MarketsandMarkets, India Battery Management System Market](https://www.marketsandmarkets.com/Market-Reports/geography/battery-management-bms-market/India): USD 281.6 million in 2024, USD 699.6 million by 2029.
12. [Business Today, citing Tracxn](https://www.businesstoday.in/amp/entrepreneurship/news/story/ev-start-ups-in-india-record-highest-funding-in-a-decade-sees-a-jump-of-117-369210-2023-02-06): India third by number of EV companies.
13. [Entrepreneur India, BAJA SAEINDIA 2026](https://www.entrepreneurindia.com/blog/en/news/baja-saeindia-2026-begins-at-natrax-with-ev-and-hydrogen-teams.58718): 90 electric teams.
14. [Autocar Professional, eBAJA SAEINDIA 2025](https://autocarpro.in/news/ebaja-saeindia-2025-launches-at-bv-raju-institute-with-record-participation-125051): eight teams when eBAJA started in 2015.
15. [MathWorks store, academic annual licence](https://www.mathworks.com/store/products/academic/annual/ML): MATLAB USD 330, Simscape Battery USD 330.
16. [Humusoft MATLAB price list](https://www.humusoft.cz/docs/cs/matlab-cenik.pdf): Simscape Battery requires Simulink and Simscape.
17. Indian retail listings for the P28A (for example robu.in, hubtronics.in): about ₹460–530 per cell.
18. [Molicel INR-18650-P28A product specification](https://www.nkon.nl/amfile/file/download/file/121/product/3518), section 5.2: minimum capacity 2.70 Ah at 0.56 A, 2.60 at 2.8 A, 2.55 at 10 A, 2.50 at 15 and 20 A; 2.60 Ah at 45 °C and 2.10 Ah at 0 °C (2.8 A); at least 80 % after 500 cycles at 10 A.
19. [Battery Mooch's test, quoted on Budget Light Forum](https://budgetlightforum.com/t/great-promotion-for-vapcell-batteries/56625): four P28A cells delivered 2745–2787 mAh at 560 mA to 2.5 V.
20. [HKJ, Test/review of Molicel INR18650-P28A](https://lygte-info.dk/review/batteries2012/Molicel%20INR18650-P28A%202800mAh%20(Gray)%20UK.html): at 30 A the cell got hot and the test was stopped early; cycle life quoted as 400 cycles to 80 % at 20 A.

---

## Appendix A. Coverage of the case-study key points and criteria

| Key point or criterion | Where |
|---|---|
| Manageable scope | 2.2 |
| Application, requirements, operating conditions | 2.1–2.3 |
| Cells, connections, temperature control, sensing, protection, controls | 4, 6, 8 |
| Mechanical: size, layout, fit | 4.8, R12, C12, dashboard 3D module view |
| Datasheets, calculations, simulation, low-voltage tests | 4, 6.3, 9 (pipeline built and checked; bench day not yet run) |
| At least two options against a baseline | 5.1–5.6 (five references, six variants, two finalists) |
| Indicators: energy, temperature, charge time, mass, size, cost | 5.2–5.6 |
| Cell variation, ageing, operating conditions | 4.4, 5.2 (end of life), 5.7 |
| Assumptions, sources, safety, results, limitations | tags throughout, 8, 11, 12 |
| Prototype or visual demonstration, next step | 3.2, `bess_dashboard.html` (home page with 3D module and mission playback, module checker), 5.6, 11 |
| Configure, visualise, analyse, compare | 3.2, dashboard |
| Parameters shared between subsystem models | 3.1 |
| Interface conflicts, incompatible assumptions, limit violations | 6 |
| Traceability | 7, `results*.json`, dashboard |
| Repeatable results | 6.3, parity test, seeded Monte Carlo, `configs/` |
| Recommending a balanced design with risks stated | 5.6, 5.8 (search and front), 5.9 (probabilities), 9.5 (worst-case capacity) |

## Appendix B. Reproducing the numbers

```
python3 bess_platform.py                                       # five reference designs -> results.json, results_tables.md
python3 bess_platform.py --config configs/design_space.json    # section 5.5
python3 bess_platform.py --config configs/recommended.json     # sections 5.6, 5.7
python3 bess_platform.py calib.json                            # any of the above, with an explicitly named calibration (calib.json is applied on import anyway)
BESS_CALIB=none python3 bess_platform.py                       # pre-bench reference (sections 5.1-5.17)
python3 calibration_impact_study.py                            # section 5.18: pre-bench vs calibrated, nine variants
python3 bess_platform.py --search                              # section 5.8: all 640 combinations
python3 bess_platform.py --config configs/recommended.json --uq "R-B 4S5P low-loss"   # section 5.9
python3 bess_platform.py --evidence                            # section 9.5: model against published P28A data
python3 reproduce.py                                           # re-run every study and compare with the committed results (--quick skips the slow two)
node web/test_parity.js                                        # browser engine against Python engine
python3 web/build_dashboard.py                                 # rebuild bess_dashboard.html from web/
cd bench && python3 calibrate.py selftest_synthetic --out selftest_synthetic/selftest_calib.json   # self-test on generated data with known answers
```

Open `bess_dashboard.html` in any browser. It opens on the home page; `bess_dashboard.html#checker` opens the module checker directly. To rebuild it after changing `web/engine.js` or `web/dashboard_src.html`, run `python3 web/build_dashboard.py`.

## Appendix C. What changed from v2 and why

| Change | Why | Effect |
|---|---|---|
| Hot-cell estimate measured from the sink, not the ambient | v2 multiplied the 5 K coolant offset by 1.32 | liquid designs about 1.3 K cooler; 2b reaches MARGINAL at 40 °C |
| Current factor from a Monte Carlo per design | v2 used one nickel-busbar value (1.15) for every design | Cu-Ni 4P: 1.163; Cu-Ni 5P: 1.178 |
| End-of-life requirement R11 | the brief asks how ageing propagates to the system | all 40 P28A 4S4P designs fail (112 of 160 four-parallel designs) |
| Geometry, R12 and C12 | the brief lists size and mechanical | Option 2's PCM does not fit |
| Cell library, NS/NP and config files | the brief asks for a reusable platform | design-space exploration in 5.5 |
| C2 FAIL level, C5, C8 chip selection, C10 coded | rules that v2 described but did not code | the 30Q and P42A conflicts are caught |
| Low-loss BMS option | C4 had no fix in v2 | R-B clears every WARN |
| Active balancer heat corrected to 0.31 W | v2's table quoted the energy figure as heat | table 4.6 |
| Sensitivity sweep coded | v2's section 5.6 numbers were not produced by the script | `sensitivity()` in the engine |
| Dashboard rebuilt as a configurable tool, with a parity test | v2's dashboard had five fixed presets | 3.2, 6.3 |
| Home page and 3D module views | to show the module and its thermal behaviour the way an engineer pictures it | 3.2 |
| Costs in rupees (₹95/USD, ASM); R7 restated as ₹19,000 | the target users and suppliers are in India | 2.3, 4.9; every verdict unchanged |
| Calibration pipeline with a synthetic check | v2 had a test plan but no way to use the data | section 9 |
| Automatic search of 640 designs, with trade-off front | to show the recommendation is not just the best of the few we thought of | 5.8: all 7 passing designs are 4S5P P28A liquid |
| Uncertainty propagation, 300 samples | to turn pass or fail into a probability and to rank the tests | 5.9: R-B 79 % on the hot day, v2 pick 0.7 % overall |
| Comparison with published P28A data | the best external evidence available before our own bench day | 9.5: found two model gaps; R-B still passes at the specified minimum capacity |
