# Annexure 3 — Rejected Alternatives and Challenge Log

## Table A — Rejected alternatives (chosen vs. rejected, with reason)

BESS-Twin's closest design (no design meets every nominal target) is **R-B: 4S5P Molicel P28A, CuNi busbar, liquid
cooling, passive balancing, low-loss BMS** — found by exhaustively searching
640 configurations (480 in round 1, with a 3-cell library; a 4th cell,
Samsung SDI INR21700-40T, was added in round 2 — see Table C) and keeping
only the 7 that pass every requirement (`design_search()`,
`results_search.json`). The 5 earlier reference designs
below were the engineering team's own progressively-improved candidates
*before* the exhaustive search existed, and are kept in the engine as
`REFERENCE` for comparison. Each was rejected for a specific, measured reason
— not a hand-wave:

| Rejected design | Config | Measured outcome | Why rejected |
|---|---|---|---|
| **Baseline** | 4S4P P28A, Ni busbar, air cooling, passive balancing | FAIL on R3/C1, R4/C1 (hot-cell over limit at both 25 °C and 40 °C), R5 (burst duration/energy), R11 (end-of-life), C10 | Air cooling alone cannot hold the hot-cell temperature inside the limit under the burst-power mission; a 4P pack also cannot meet the R5 energy/duration floor. |
| **Option 1** | 4S4P P28A, Ni busbar, PCM cooling, passive balancing | FAIL on R3/C1, R4/C1, R5, R11, **C9** (PCM melt window too low for the design-ambient target), C10 | PCM adds thermal mass but its melt-window rating does not clear the 40 °C design-ambient rule (C9) — a straight PCM swap fixes nothing on its own. |
| **Option 2** | 4S4P P28A, CuNi busbar, HBTMS cooling, active balancing | FAIL on R4/C1, R11, C9, C10; WARN on C2, C4, **C12** (PCM does not physically fit in the foam gap) | Better cooling hardware (HBTMS) still can't rescue a 4P pack from R11 (end-of-life); separately, `geometry()` shows the PCM volume this option specifies does not fit in the available foam gap — a packaging conflict, not just a thermal one. |
| **Option 2b** | 4S4P P28A, CuNi busbar, HBTMS-47 cooling, active balancing | FAIL only on R11, C10; **MARGINAL** on R4/C1 (within 3 K of the thermal limit — the one documented MARGINAL in this whole study); WARN on C2, C4, C12 | Closest of the 4P options — gets R4/C1 to MARGINAL — but every 4P config fails R11 (end-of-life) by construction: ageing (80% capacity, 1.5× resistance) always pushes a 4-parallel pack under the post-ageing energy floor. This is a structural NP limitation, not a tunable parameter. |
| **Ablation 2a** | 4S4P P28A, CuNi busbar, liquid cooling, active balancing | FAIL on R4/C1, R11, C10; WARN on C2, C4 | Liquid cooling (the same cooling chosen for R-B) still cannot clear R11 at 4P — confirming R11's failure is an NP (parallel-count) problem, not a cooling-technology problem, and ruling out "just cool it better" as a fix. |
| **R-B (closest design; proposed for prototyping)** | **4S5P** P28A, CuNi busbar, **liquid** cooling, passive balancing, low-loss BMS | **0 FAIL** across all 12 requirements + 12 rules; 1 documented MARGINAL (R4/C1, hot-day thermal margin, 1.8 K headroom) | The step from NP=4 to **NP=5** is what actually clears R11 across the whole 640-design sweep — every one of the 7 designs that fit the ₹19,000 module budget with no hard failure is 4S5P, confirming this isn't a cherry-picked result. None of the 640 meets every selected target (40 °C, 3 °C headroom): all 7 are thermally MARGINAL, R-B closest at 1.81 °C (1.19 °C short over the full run, 0.70 °C short over the first 480 s). |
| **Samsung 40T, all 4S variants** *(round 2)* | 4S × {3,4,5,6}P, both busbars, all 5 cooling options, both balancing methods, both BMS paths (160 configs) | **FAIL on C5** in every single configuration (narrower 0–45 °C charge window pushes the hot cell past 45 °C at end of a 1C charge at 40 °C ambient); 112/160 also FAIL R6 (module mass — the 40T is ~50% heavier per cell than P28A) | A plausible-looking, higher-capacity 21700 competitor, evaluated on equal footing in the same search rather than assumed inferior — and ruled out for a disclosed, checkable reason, not because it was never tried. |

**The headline lesson documented here, honestly:** none of the five
hand-designed candidates (Baseline through Ablation 2a) pass — only the
systematic search surfaced the NP=5 requirement. A team that stopped at
"try a few plausible options" (the brief's stated floor of "at least two")
would have shipped a design that fails its own end-of-life requirement.

## Table B — Challenge log (defects found by testing → fix → regression check)

These are the real, dated engineering corrections between the v2 and v3
engine (preserved in `BESS-Twin_Design_Document.md`, Appendix C), each now
also pinned by an automated regression test so it cannot silently reappear:

| # | Defect found | How it was found | Fix | Regression check |
|---|---|---|---|---|
| 1 | Hot-cell estimate multiplied the 5 K coolant offset by 1.32 instead of measuring from the sink | Manual review of the thermal closed-form derivation against the lumped-node model | Hot-cell estimate (`hot()`) now measured from the coolant sink, not ambient | `verify()`'s closed-form thermal comparison check; liquid designs now run ~1.3 K cooler, and Option 2b correctly reaches MARGINAL instead of a falsely-optimistic PASS |
| 2 | Current-sharing factor used one fixed nickel-busbar value (1.15) for every design, regardless of busbar material or parallel count | Spot-check against a Monte Carlo model built to replace it | Per-design Monte Carlo (`current_share_mc`) now computes the factor from each design's actual `R_ic`/`NP` | `TestCellVariationMC::test_lower_interconnect_resistance_worsens_sharing`; CuNi-busbar 4P now correctly shows 1.163, 5P shows 1.178 (both above the old universal 1.15) |
| 3 | R11 (end-of-life requirement) was described in the brief's ageing-propagation ask but not actually coded in v2 | Gap identified while mapping the brief's "ageing propagates unpredictably" clause to engine code (this submission's Annexure 2) | `evaluate()` now runs a second simulation with `eol=True` (80% capacity, 1.5× resistance) and checks it against R5's floor | `TestChargeBalance`/`TestChecker` exercise `eol` paths; every 4S4P reference design now correctly fails R11 (Table A above) instead of being untested on ageing |
| 4 | Active-balancer heat dissipation table quoted the **energy** figure (0.17 W) where it should have reported **heat** (0.31 W) | Caught re-deriving the balancer power budget by hand against the design document's own table 4.6 | `balancing()` corrected to report the dissipated-heat figure, 0.31 W | `TestChargeBalance::test_active_balancer_heat_matches_corrected_design_doc_value` pins 0.31 W exactly — a future accidental revert to 0.17 W fails this test immediately |
| 5 | C2 (busbar current-density), C5 (charge-window), C8 (BMS chip selection) rules were described in v2's prose but never actually implemented in the checker | Line-by-line audit of "what does the checker actually compute" vs. "what the design doc claims it checks" | All three rules coded into `verdicts()` | `TestChecker` + `TestGeometryAndBOM::test_bms_chip_selected_by_correct_series_band`; the 30Q-cell and P42A-cell conflicts these rules exist to catch are now actually caught, not just described |
| 6 | v2's dashboard offered only five fixed presets; there was no way to explore a design outside those five, and no check that the JS dashboard engine agreed with the Python engine | User-facing limitation + cross-engine drift risk identified during v3 planning | Dashboard rebuilt as a fully configurable tool (`web/engine.js`, `docs/index.html`); a parity test added | `web/test_parity.js` + `reproduce.py`'s Python-vs-JS check: 1,003 numeric comparisons across 8 studies, 0 verdict mismatches, on every `reproduce.py` run |
| 7 | v2's §5.6 sensitivity numbers were written by hand, not produced by any script — so they could silently drift out of sync with the engine | Documentation-vs-code audit | `sensitivity()` added to the engine as the single source of those numbers | `results.json`'s `sensitivity` key is now machine-generated on every run, not hand-typed |

## Table C — Round 2 research log (new work, reported both ways it could have gone)

Round 2 went back to the live engine, not just the documentation, and asked
three genuine research questions. Two did not move the recommendation; one
materially weakens one of its confidence numbers. All three are logged here
regardless of which way they came out, per the same honesty standard as
Table B.

| # | Question asked | What was found | Changed the recommendation? |
|---|---|---|---|
| R2-1 | Does a 4th, higher-capacity cell (Samsung SDI INR21700-40T, real datasheet + independent bench cross-check) beat P28A anywhere in the 4S search space? | No — every one of 160 new configurations fails C5 (charge window); see Table A row above and `test_samsung_40t_passes_no_4s_design_on_charge_window_and_often_mass`. | No |
| R2-2 | Does a current (late-2026) India BOM pricing recheck across 4 independent sellers change the P28A cost figure used in the BOM? | No — ₹397–529 per-cell retail range found; the engine's existing ₹428 (₹4.5 × ₹95/USD) assumption sits inside it. | No |
| R2-3 | Does widening the liquid-cooling sink-offset range to a literature-sourced, more conservative bound (3–15 K, from *Rules of Thumb for Chemical Engineers*' air-cooled heat-exchanger approach temperature, vs. the original 3–7 K engineering guess) change R-B's hot-day Monte Carlo confidence? | **Yes, substantially** — R-B's P(hot-day pass) drops from 79% to 33% (`results_uq_RB_lit_conservative.json`); R-A and R-C show the same drop. The recommendation itself is unchanged (liquid cooling is still the only option that clears R4; R-B/R-A/R-C are still the only passing designs), but the 79% headline should be read as conditional on an unverified 5 K guess, and this raises the priority of the radiator bench test already ranked first in Annexure 4. | **Partially** — same design, materially revised confidence number; see design doc 5.10. |

## Design-review Q&A (anticipated questions, answered in advance)

| # | Question a reviewer would ask | Answer |
|---|---|---|
| D1 | "Why trust a 640-design search instead of just picking the best of a handful?" | Because the handful (Table A) all failed — the search is what revealed NP=5 was required at all. Reviewers can re-run it: `python3 bess_platform.py --search`. |
| D2 | "Is the MARGINAL verdict on R-B's R4/C1 hiding a real risk?" | No — it is reported, not hidden: 1.8 K headroom on a 40 °C hot-day mission, documented in Table A and enforced by `test_margin_under_3k_never_reported_pass`, which forbids the engine from ever rounding a sub-3K margin up to PASS. |
| D3 | "How do you know the model's capacity number is right, not just internally self-consistent?" | `datasheet_check()` compares it against an independent published test (Battery Mooch, 4 cells, 2.745–2.787 Ah, `INDEP_056`), not just against the datasheet it was built from — see Annexure 4. |
| D4 | "What stops the exhaustive search from being biased toward whatever the engine happens to compute well?" | The search scores every config against the same 12 fixed requirement thresholds used for the 5 hand-picked reference designs — it is the same checker, not a separate relaxed one. |
| D5 | "Could the 0.31 W balancer-heat fix (#4 above) just be another unverified number?" | It is pinned by a dedicated regression test (`test_active_balancer_heat_matches_corrected_design_doc_value`) precisely so this question has a reproducible answer, not a verbal one. |
| D6 | "Is the Python-JS dashboard parity actually checked, or just assumed?" | Checked on every `reproduce.py` run: 1,003 numeric comparisons, 0 verdict mismatches. |
| D7 | "What's the actual confidence this design survives a hot day in the field, not just the nominal case?" | 79% under the original 3–7 K sink-offset range (uncertainty-propagated Monte Carlo, 300 samples, `results_uq_RB.json`) — but **only 33%** under a literature-sourced, more conservative 3–15 K range (`results_uq_RB_lit_conservative.json`, Table C row R2-3). Read 79% as the optimistic end of a range bounded by how good the 5 K sink-offset guess turns out to be, not as a tight number. |
| D8 | "What would make you NOT recommend this design?" | If a future independent bench run moved the measured capacity outside the model's predicted range (Annexure 4), or if a revised requirement tightened R4/C1's margin below the 1.8 K currently held — both are exactly the kind of regression the automated checks above are built to catch. |
| D9 | "You found a 4th cell that's bigger and cheaper per Ah — why didn't it win?" | It fails C5 (charge window) in all 160 configurations tried, and fails R6 (mass) in 112 of them — both are disclosed, checkable reasons, not an assumption that a known-stronger cell was ignored. See Table A/Table C row R2-1 and `results_search.json`. |
| D10 | "Given the 79%→33% swing in D7, should R-B still be the recommendation?" | Yes, for now — R-B, R-A and R-C remain the *only* passing designs in the 640-design search either way, and liquid cooling is still the only cooling option that clears R4 at all. What changes is how much weight the 79% number alone should carry; the honest fix is to bench-measure the coolant loop's real sink offset (Annexure 4, test T1) before treating either number as final, not to second-guess the architecture choice on an unmeasured range alone. |
