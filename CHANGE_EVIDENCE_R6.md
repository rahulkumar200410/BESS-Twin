# Change and evidence table: round 6 (10 Dec 2026)

**Release ID:** `r6-2026-12-10`. Built on audited commit `4f3180173e9f8a1ef30d5c1e6968eca10ada508d` plus the round-4/5/6 update files.
Deck PDF sha256 starts `7c2a40f8f07ddfc7`; PPTX sha256 starts `e442a3a33b82b0a8`.
Deck: 20 pages (11 main + 9 appendix, as the team decided), 4.56 MB. Hardware measurements: **none yet**. User sessions: **none yet**.

| # | Original issue | Where changed | New wording or value | How verified | Owner action left |
|---|---|---|---|---|---|
| 1 | 10 slides incl. cover not established | deck kept 11 + 9 (team decision); `backup10/` holds a quick 10 + annexure split | master unchanged in structure | page count, links, QR | Team leader confirms the organiser's rule; a properly renumbered split can be made if required |
| 2 | Video must show a real presenter | `docs/prep/VIDEO_SCRIPT_3MIN.md` (hero = coupled failure), `docs/prep/video/` | 6-shot script, 301 words / 180 s; silent screen capture is supporting footage only | word count computed in the file | **Record presenter + voice**, overlay with `add_presenter.sh`, check ≤ 50 MB |
| 4 | "Every 4S4P design fails R11" | slides 8, A2, A3; design doc 4.x, 5.17, table 10 | all 40 P28A 4S4P fail R11; 112 of 160 four-parallel; 48 (24 P42A, 24 40T) fail other rules; pick 471.5 s | `tests/test_round5_claims.py::test_four_parallel_R11_subgroups` | none |
| 4 | Funnel denominators and cost treatment | slide 8 chart labels and title | each bar of 640; "no hard fail (cost ignored)" 8; budget + no hard fail 7; 0 meet every target; fail bars "overlap" | `test_search_funnel_counts` | none |
| 5 | "Each check passes on its own" | slide 3 headline; video script rules | "The separate reference checks show no hard failure. Combine aged cells with a 40 °C day and the module stops before completing the mission." | `verify_deck.py` stale-text check | none |
| 6 | Same-design new vs aged evidence | slide 9 (existing table and chart already carry 760.25 s / 187.04 Wh / 45.38 °C … 314.75 s / 83.84 Wh) | unchanged numbers, re-checked | `results_decision.json`, `test_decision.py` | none |
| 7 | 3.63 °C spec presented without its conductance | slides 4, 8, 9 (new table), 10, A3, A4, A9 | 3.63 °C only at 12.5 W/K; at FEM 10.7 W/K ≤ 2.12 °C; at 8.0 W/K no coolant rise works; current for 3 K 95.6 / 91.2 / 82.7 %; next gate measures coolant rise AND plate conductance | new `cooling_bounds_study.py` → `results_cooling_bounds.json`; `test_cooling_bounds`; added to `reproduce.py` | loop test |
| 8 | "The models agree" | slides 10, A5; 3D Lab text | BattMo–PyBaMM 16.29 / 23.24 / 669.54 mV RMS at 20 / 30 / 50 %; 50 % gap not explained (both reach 2.5 V); FEM 55.2–57.6 °C uniform, 57.0–59.4 °C hot125; PyBaMM heat goes through the twin's network; proxy cells | `test_crosscheck_battmo_rms_values`; `crosscheck/results_crosscheck.json` | find the 50 % cause |
| 9 | Network study missing from public repo | `thermal_network_study.py`, `results_thermal_network.json` (round 5) | p95 = 95th percentile of the hottest cell over 300 draws; verdicts stay on the lumped rule until T2/T5 | `reproduce.py` entry | push the update |
| 10 | Cell input labels | slide A5 | 30Q/40T R25 = AC-impedance proxies (ASM); P42A 4 A assumed cap; P28A 6 A team limit (DS 8.4 A); literature fit 58.93 vs 57.70 °C, both over 480 s | `literature_calibration.json` | exact supplier revision per cell, A123 direct source |
| 11 | C4 rounding; share labels | slides 4, 5, A3; annexure 4 | C4 14.70 W (0.30 W spare); "nominal shares of 300 simulated draws" | `results.json` | none |
| 12 | AI claim specifics | slides 4, A7 | 5 + 16 = 21 runs; 441 reference points include them; gain = 3 boundary calls; grid has lower RMSE (0.27 vs 0.87 °C) | `results_ai_baseline.json` | none |
| 13 | Cost: fourth price listing undated | slides 7, A5; design doc | three dated listings ₹397–459; break-even ₹466.70; ₹529 → ₹20,246 | `tables_bom_sensitivity.md`, BOM recompute | none |
| 14 | T5 needs ≥ 30 cells | slides 7, 11 | ≈ ₹11.9k follow-on, not in the ₹5,400 day; bench day = T1–T4, T6, T7 | arithmetic 30 × ₹397 | find loan cells or fund T5 |
| 15 | AIS-156 overstated | slide A8 | design-stage self-assessment, not a compliance result; A6 spacing evidence still owed; A7 = design hash + fields, serials at manufacture; counts unchanged (engine output) | `bess_platform.py --ais` | engineering evidence for fuse, thermistor routing, sensor offset |
| 16 | Impossible usability task | slide 11 validation plan | "name the 40 °C limiting rule, the shortfall, a next action", median < 10 min without help | `INTERVIEW_KIT.md` Part 2b | **run 3–5 sessions, report real numbers** |
| 17 | Market categories mixed; ₹12 lakh not shown | slide 11; design doc §10 | separate markets; MarketsandMarkets (Aug 2026); 16 × ₹42.75k + 20 × ₹15k + 10 × ₹25k ≈ ₹12.3 lakh; 78.4 % before labour etc.; ₹15,960 = rejected-design BOM, not savings | arithmetic | test prices with buyers |
| 18 | Ref 29 404; Vapcell thread; third-party credits | slide A9 refs 12, 29; slide A8 licences | ref 29 → Business Insider India, 25 Apr 2022 (Ola 1,441 + Pure EV 2,000 + Okinawa 3,215); ref 12 labelled "quoted on BLF"; three.js, qrcode.js, fonts credited | PDF link check: 242 links, 38 on A9 | 17 city direct sources; MathWorks bundle page |
| 19 | Main slides dense | not redesigned (team decision: no new features, consistency first) | — | — | optional later |
| 20 | Engine version mismatch in Studio footer | `web/studio_src.html`, `web/engine.js` header | v3.2.0 everywhere | rebuilt pages; `check_release.py` 47/47 offline and server | none |
| — | Slide 19 requests (team) | slide A8 | limitation bullet, boundary arrow and "1 thermistor input" exactly as requested | visual check, `verify_deck.py` | none |
| — | "Simulated vs Measured" | slide 7 bench table | new "Measured (our bench)" column, all "pending"; predictions labelled "locked before the test" | visual check | fill with real bench values |

## Fresh test counts

| Check | Result |
|---|---|
| pytest | 123 passed (118 earlier + 5 new round-5/6 claim tests) |
| JS parity | 1,045 + 163 + 35 + 31 comparisons, 0 verdict mismatches; quick-calibration 4 parameters, 0 mismatches |
| `web/release_check/check_release.py` | 47 PASS offline; 47 PASS with `--server` |
| `deck/verify_deck.py` | 61 PASS, 0 FAIL |
| QR codes in the final PDF | 6 decode: p1, p11 → home (Studio); p7 → home + GitHub; p15 → Lab; p19 → Studio restoring R-B |
| `reproduce.py` on a clean copy | ALL RESULTS REPRODUCED in 841 s (incl. the new cooling-bounds and network studies, then the four parity suites) |

`reproduce.py` regenerates and compares every committed `results_*.json` except `results_test_value_RB.json`; it does not rerun the external FEM/CFD solvers (their inputs and scripts are in `crosscheck/` and `cfd/`).
