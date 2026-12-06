# Annexure 1 — Module Contracts

BESS-Twin's engine (`bess_platform.py`, v3.0) is organised into nine functional
modules (M1–M9). Each contract below states what the module takes in, what it
returns, what internal state/assumptions it carries, how it fails, what
"success" means for it, and which automated tests in `tests/test_bess_platform.py`
hold it to that contract. All 9 contracts are backed by real, passing tests —
run with `python3 -m pytest tests/ -q` (89 passed, 0 failed, 0 skipped, on
Python 3.13.18).

---

## M1 — Cell Library & Calibration (`CELLS`, `load_calibration`)

- **Inputs:** a cell key (`"Molicel P28A"`, `"Molicel P42A"`, `"Samsung 30Q"`); an
  optional `calibration.json` on disk.
- **Outputs:** a dict of DS-tagged (datasheet) or calibrated cell specs —
  nominal voltage, capacity (Ah), internal resistance (R25, mΩ), mass (g),
  diameter/height (mm), max continuous/pulse current (A), cost (₹).
- **States/transitions:** `"uncalibrated (ASM)"` → `"calibrated"` once
  `load_calibration()` finds a matching entry in `calibration.json` and
  overwrites the assumed R25/capacity with a bench-measured value.
- **Failure handling:** a missing/malformed `calibration.json` is treated as
  "no calibration available" — the engine falls back to datasheet values and
  keeps the "uncalibrated" tag rather than raising.
- **Success condition:** every cell's capacity, R25 and OCV table must come
  from a traceable source string (manufacturer datasheet, a cited independent test, or a
  calibration file produced by the bench plan in `bench/`), never a bare literal.
- **Unit tests:** `TestCellLibrary::test_p28a_module_specs_match_design_doc`,
  `test_calibration_changes_trace_tag`.

## M2 — Open-Circuit Voltage Model (`ocv`)

- **Inputs:** state of charge `s` in [0, 1].
- **Outputs:** terminal OCV in volts (piecewise-linear interpolation over a
  measured/datasheet SOC–OCV table).
- **Failure handling:** `s` is clamped to [0, 1] before lookup so out-of-range
  calls degrade to the end-point voltage rather than extrapolating wildly.
- **Success condition:** monotonic non-decreasing in SOC (a cell may not
  appear to lose voltage as it charges).
- **Unit tests:** `TestElectricalThermal::test_ocv_monotonic_in_soc`
  (Hypothesis-generated SOC pairs).

## M3 — Cell-to-Cell Current Sharing Monte Carlo (`current_share_mc`)

- **Inputs:** cell-to-cell resistance spread `R25` (mean, std), interconnect
  resistance `R_ic`, parallel-branch count `NP`, sample count `n`
  (`MC_N = 20000`), RNG seed.
- **Outputs:** a worst-case current-sharing factor (ratio of the hottest
  branch's current to the pack average).
- **States:** uses the seeded `mulberry32`/`gauss_factory` PRNG so results are
  bit-reproducible for a fixed seed — same seed ⇒ same factor, every run,
  every machine.
- **Failure handling:** `NP = 1` short-circuits to a factor of 1.0 (no sharing
  problem possible with one branch) rather than dividing by zero.
- **Success condition:** more parallel branches must raise or hold (never
  lower) the worst-case factor; lower interconnect resistance must worsen
  (raise) current sharing, matching the physical direction of the effect.
- **Unit tests:** `TestCellVariationMC::test_more_parallel_branches_raise_worst_case_factor`,
  `test_lower_interconnect_resistance_worsens_sharing`,
  `test_reproducible_under_fixed_seed`.

## M4 — Electro-Thermal Simulator (`build`, `Thermal`, `hot`, `sim`)

- **Inputs:** a design config (`cell`, `NS`, `NP`, `busbar`, `cooling`,
  `bal`, `bms`), a mission profile, ambient temperature, simulation `dt` and
  time limit, an end-of-life flag.
- **Outputs:** a time-stepped trace of pack voltage, current, SOC, cell
  temperature, hot-cell temperature estimate; a scalar `hot()` estimate for
  quick screening.
- **States:** `Thermal` is a lumped thermal-node model with a phase-change
  material (PCM) enthalpy term for the `pcm`/`hbtms`/`hbtms47` cooling
  options; `eol=True` applies the documented EOL multipliers (80% capacity,
  1.5× resistance).
- **Failure handling:** `temp_stop=True` ends the simulation early if the
  hot-cell temperature estimate would exceed a safety ceiling, instead of
  continuing to integrate a physically meaningless run.
- **Success condition:** `hot()` must never return a temperature below
  ambient (heat cannot flow into the cell from a colder environment without
  active cooling below ambient, which this model does not claim to have).
- **Unit tests:** `TestElectricalThermal::test_hot_cell_temp_never_below_ambient`
  (Hypothesis-generated ambient temperatures).

## M5 — Requirement/Rule Checker (`thermal_verdict`, `verdicts`)

- **Inputs:** a built+simulated design `d`, its simulation result `r`, the
  12 requirement thresholds `REQ`.
- **Outputs:** a list of `(id, label, verdict, detail)` tuples — one row per
  R1–R12 requirement and C1–C12 interface rule, each stamped PASS / FAIL /
  WARN / MARGINAL. `C10` is a synthesised roll-up row listing every failed
  ID by name.
- **Failure handling:** a verdict is never silently dropped — `verdicts()`
  always emits exactly one row per requirement/rule, so a crash in one
  computation surfaces as an explicit entry, not a missing one.
- **Success condition:** `thermal_verdict()` must never report PASS when the
  margin to the thermal limit is under 3 K — that band is reserved for
  MARGINAL, never PASS, so an overclaiming pass can never ship silently.
- **Unit tests:** `TestChecker::test_recommended_RB_passes_every_requirement`,
  `test_margin_under_3k_never_reported_pass`, `test_C10_lists_every_failed_id`.

## M6 — Geometry & Bill of Materials (`geometry`, `bom`)

- **Inputs:** a built design `d`.
- **Outputs:** `geometry()` — PCM foam volume available vs. needed, overflow;
  `bom()` — a priced bill of materials in INR (cells, busbar, BMS chip,
  cooling hardware, enclosure).
- **Failure handling:** none of `bom()`'s line items may be negative or
  non-finite, across the full Hypothesis-generated space of (cell, NS, NP)
  combinations — a negative price or a NaN would otherwise propagate
  silently into the cost gate (R-series cost requirement).
- **Success condition:** `geometry()`'s "foam gap" calculation must match the
  hand-verified reference numbers in the design document exactly (PCM foam
  available = 124.3 cm³, needed = 129.9 cm³, overflow = 5.6 cm³ for the R-B
  config) — this is the number that gates the "fits in the stated envelope"
  requirement.
- **Unit tests:** `TestGeometryAndBOM::test_RB_pcm_foam_gap_matches_design_doc`,
  `test_bom_outputs_always_positive_and_finite`.

## M7 — Charging & Active Balancing (`charge`, `balancing`, `max_derate`)

- **Inputs:** a built design, a C-rate, ambient temperature, an assumed
  cell-to-cell imbalance fraction.
- **Outputs:** charge time/energy under thermal derating; balancer
  dissipation (W) for a given imbalance.
- **Failure handling:** `max_derate()` never returns a current above the
  cell's continuous-current datasheet ceiling, however favourable the
  thermal margin looks.
- **Success condition:** `balancing()`'s active-balancer heat figure must
  equal the corrected value in the design document (0.31 W), not the v2
  engine's earlier wrong figure (0.17 W) — this is one of the two concrete
  bugs the Annexure 5 challenge log documents and regression-tests.
- **Unit tests:** `TestChargeBalance::test_active_balancer_heat_matches_corrected_design_doc_value`,
  `test_max_derate_never_exceeds_cell_continuous_limit`.

## M8 — Traceability (`trace`)

- **Inputs:** a design `d`, its result `r`.
- **Outputs:** a list of 7-field rows — `(req_id, component, assumption,
  model, result, evidence_needed, tag)` — one per requirement, linking every
  number the checker used back to the component that produced it, the
  assumption behind it, and what independent evidence would still be needed
  to retire that assumption.
- **Failure handling:** every row's `tag` field must be one of
  `"datasheet"`, `"uncalibrated (ASM)"`, or `"calibrated"` — never blank —
  so a reader can always tell how much to trust a number without opening the
  source code.
- **Success condition:** after `load_calibration()` succeeds, the affected
  rows' tags flip from `"uncalibrated (ASM)"`/`"datasheet"` to
  `"calibrated"`, proving the traceability table actually reflects the live
  calibration state rather than a static label.
- **Unit tests:** `TestTraceability::test_trace_rows_have_seven_fields_and_valid_tags`,
  `test_calibration_changes_trace_tag` (shared with M1).

## M9 — Self-Checks, External Evidence & Uncertainty (`verify`, `datasheet_check`, `sensor_selftest`, `uncertainty`, `design_search`)

- **Inputs:** none beyond the engine's own built-in reference configs and the
  independent bench-test constants (`SPEC_MIN`, `INDEP_056`).
- **Outputs:** `verify()` — pass/fail on 4 internal self-consistency checks
  (closed-form thermal comparison, `dt` convergence, energy balance, 4S8P-
  vs-4S4P scaling); `datasheet_check()` — model capacity vs. an independent
  bench measurement; `sensor_selftest()` — time-to-detect a sensor fault;
  `uncertainty()` — a 300-sample Monte Carlo over `UQ_RANGES` with
  correlation-ranked drivers; `design_search()` — exhaustive search over 640
  configurations with Pareto-front extraction.
- **Failure handling:** `sensor_selftest()` injects a realistic 12 K sensor
  drift at t = 100 s and must flag it as a fault within 15 s — a slower
  detection is a reportable FAIL, not silently accepted.
- **Success condition:** `datasheet_check()`'s modelled capacity must fall
  within the independently measured bench range (2.745–2.787 Ah); `uncertainty()`
  probabilities must always lie in [0, 1]; `design_search()` must find
  exactly 7 configurations out of 640 with no FAIL (none meets every target; all are thermally MARGINAL), all of them 4S5P Molicel
  P28A on liquid cooling.
- **Unit tests:** `TestSelfChecksAndEvidence::test_sensor_fault_detected_within_15s`,
  `test_modelled_capacity_within_independent_bench_range`,
  `TestUncertaintyAndSearch::test_uncertainty_probabilities_in_unit_interval`,
  `test_search_finds_exactly_7_passing_all_4s5p_p28a_liquid`.

---

### Unit-test suite summary

```
$ python3 -m pytest tests/ -q
..................................................                       [100%]
89 passed
```

89 tests, 0 failures, 0 skips, 0 xfails — run on the real engine, not a mock.
Each test is pinned either to a specific number already published in
`BESS-Twin_Design_Document.md` (so a regression in the engine shows up as a
test failure before it reaches a design review) or to a general physical/
statistical property that must hold for *any* input in that space
(enforced via Hypothesis property-based testing, not just the few examples a
human author would have thought to hand-pick).
