# BESS-Twin final submission update: verification (6 Dec 2026, engine v3.2.0)

Software only; every number is a simulation. Rerun on this exact release:

## Round 4 consistency fixes (10 Dec 2026)

No engine number changed; deck stays 11 + 9 pages.

- **Thermistor count, one number everywhere: 8 (2 per series group).** Deck slide 6 callout was "NTC ×2", the 3D Lab drew and listed 3; both now say 8, matching the engine's AIS-156 check (A8).
- **Appendix A3 formulas now match `bess_platform.py`:** R(T) = R25·e^(−a·(T−25)); cell-node heat Q = N·[I²(R + R_busbar) + V_pol²/R_p]. BMS FET + shunt heat is rule C4 and is not in the cell node (about 3.5 W averaged over M1); written as a known limitation in the design document (4.2 and section 11). A6 time-step box says the same.
- **80 % vs 81.3 %:** slide 9 now says the 79.5–83.3 % band is over the first 480 s and the full run needs 81.3 %; README and design document say the same.
- **Speaker notes** for appendix pages 14, 15, 16 and 19 rewritten to match their own pages (removed "Slide 8/9", "Annex 28", "16 of 17").
- **Passport QR (page 19)** regenerated from the same studio.html#p= link with a clean quiet zone; it now decodes with zxing-cpp as well as zbarimg. All 6 QR codes (pages 1, 7 ×2, 11, 15, 19) decode.
- **Quick Checker search panel** said "7 of 640 meet every requirement" and "passes cleanly (3)". Now "7 of 640 within budget, no hard failure" and "0 meet every selected target", same rule as the Studio and the deck.
- **Docs:** README deck row (20 pages, 11 + 9), Q&A sheet slide references (S1–S11, A1–A9), design-document summary (13 PASS · 1 MARGINAL, 0 meet every target, 3.63 K / ~25 W/K radiator spec, 78.7 %).
- **Screenshots:** `07-search-480-designs.png` replaced by `07-search-640-designs.png`; `22-module-anatomy.png` is now the slide-6 exploded view (plates under and over, 8 NTCs); stale `17-exploded.png` (side plates, 117 mm) removed.
- **Bench logger firmware:** INA226 config 0x4927 (AVG 128, ~282 ms per reading) corrected to 0x4527 (AVG 16, ~35 ms). Open-thermistor detection fixed: the ESP32 ADC saturates near 3.1 V, so the old `v >= 3.29` test could miss an open NTC; it now trips at v ≥ 3.0 V (≈ −19 °C) or T < −20 °C. WIRING.md adds an unplug-the-NTC check before any cell is connected. Still not tested on hardware.

| Check (10 Dec) | Result |
|---|---|
| `deck/verify_deck.py` | 42 PASS, 0 FAIL (2 new stale-text checks) |
| `web/release_check/check_release.py` offline / `--server` | 47 / 47 PASS each |
| parity `test_parity*.js`, `test_quickcal.js` | 1,045 / 163 / 35 / 31 comparisons and 4 calibration parameters, 0 mismatches |
| Deck PDF | 20 pages, 4.3 MB (< 5 MB); 242 links identical to the previous release, 0 file:// links |

pytest and reproduce.py were not rerun for this round because no Python engine or study file changed (both passed on 9–10 Dec: 118 passed; ALL RESULTS REPRODUCED).

## Round 3 update (9 Dec 2026): what changed and what was re-verified

Changes (software and wording only; no engine number changed):
- **India check:** Studio, README, design doc and deck now give exact counts with the threshold: average day (hottest month's mean daily maximum) 8 of 17 cities ≤ 57 °C at full current, 8 more under 60 °C, 1 at 60 °C, so 9 need a mission current scale below 100 %; record day all 17 need it, and 15 reach 60 °C. "Power" is now "mission current scale (%)".
- **Cooling:** 12.5 W/K → 58.19 °C; 10.7 W/K → 59.46 °C; 8.0 W/K → 60 °C cutoff at ≈ 316 s (`results_ais156.json`).
- **Cell spec:** charge setpoint 4.20 V (Molicel P28A data sheet v1.3); the logger's 4.25 V relay is labelled a backup trip. P28A 6 A max charge is labelled a conservative team limit (data sheet v1.3: 8.4 A, 2.8 A standard).
- **AI:** equal-budget result shown with the active-learning number (grid 438/441, active learning 441/441, same 21 runs).
- **reproduce.py:** now also regenerates `results_extra.json`, `results_coolant_lit.json` and `literature_calibration.json`; the docstring says what is not covered.
- **Landing page:** "Energy per mission" relabelled "Full-run energy, new cells, 25 °C"; the requirement is ≥ 100 Wh in the first 480 s.
- **Deck (11 + 9 pages kept):** wording above, search-plot legend (hard failure or over budget / no hard failure), R-B and R-C labelled on the plot, competitor grid ✕ → ◐ where PyBaMM can do it with own scripting, links added for refs 6, 7, 9, 12, 14, 15, 17, 19, 26, so every reference is now clickable. Ref 29 opens (not a 404). Ref 14's article number was a typo: its DOI 10.1149/1945-7111/ab8ce4 is Attia, Chueh, Harris, JES 167, 090535 (2020). In ref 15 the unconfirmed US patent was replaced by Mallarapu et al., JES 171, 040514 (2024, NREL) for the 150–220 °C onset range (also in the Studio, design doc, annexure 6 and code comments). Appendix A7's record-day map is a fresh Studio screenshot with the new labels.
- **Video script:** re-timed to the six segments of the brief; no "derate fixes it" or "all 441" claim.

Re-verified on this release (9 Dec 2026, Linux, Python 3.13, Node, LibreOffice):

| Check | Result |
|---|---|
| `python3 -m pytest -q tests/` | 118 passed |
| `python3 reproduce.py` | ALL RESULTS REPRODUCED in 630 s, 26 PASS |
| parity (`test_parity*.js`) | 1,045 / 31 / 35 / 163 comparisons, 0 verdict mismatches |
| `python3 web/release_check/check_release.py` | 47 PASS, 0 FAIL (offline files) |
| `python3 deck/verify_deck.py` | 40 PASS, 0 FAIL |

Submit (team leader): `deck/Arthav_BESS TWIN_NIT Raipur.pdf` (20 pages, < 5 MB) and, if asked, the matching `.pptx`. Remaining human actions: confirm with the organiser that 11 main + 9 appendix pages is acceptable (the brief asked for exactly 10 main slides), record the presenter video, run the three-user usability task, ask the application owner the four questions, bench day, and the git push.

## 0. Commands and counts (v3.2.0)

| Command | Result |
|---|---|
| `python3 -m pytest -q tests/` | **118 passed** (6 new: mission vs fixed verdicts, C10 and MARGINAL handling, no NaN in the fast rule check, derate null-or-number, review IDs) |
| `python3 reproduce.py` | **ALL RESULTS REPRODUCED in 630 s** (re-run 9 Dec 2026): 26 checks = 21 `results_*.json` files (all except `results_test_value_RB.json`) + `literature_calibration.json` + 4 parity scripts. `results_extra.json`, `results_coolant_lit.json` and `literature_calibration.json` were added to the manifest on 9 Dec. Not covered: FEM/CFD runs in `cfd/` and `crosscheck/`, and `bench/calibrate.py` (self-test in `bench/validation_selftest`). |
| `node web/test_parity.js` / `_lfp.js` / `_finder.js` / `_decision.js` | 1,045 / 31 / 35 / 163 comparisons, 0 verdict mismatches |
| `node web/test_parity_decision.js` | **163 comparisons, 0 mismatches** (24 new: two named verdicts in 4 cases, derate value, review IDs and canonical text) |
| `python3 web/release_check/check_release.py` (offline `file://`) | **47 PASS, 0 FAIL** |
| `python3 web/release_check/check_release.py --server` (docs/ on a local static server) | **47 PASS, 0 FAIL** |
| `python3 bench/validate_external.py selftest` | passed (synthetic pipeline check only, not evidence) |
| `scripts/office/validate.py` on both PPTX | all validations passed |

New browser checks (15): regression 4S4P on one screen; its JSON export; checker bar with both verdicts and the fixed-conditions label; NaN-free exports (nominal, aged early cutoff + no coolant solution); installed-budget case; save → reopen → print with locks, ₹500 cap and review ID on one A4 page; review ID vs scenario ID; companion JSON name on the sheet; demo shots 3–4 from a clean start and after changing inputs (×2, 3 checks each).

Not checked here: PowerPoint's own PDF export (LibreOffice 24.2 used), a real touch device, a screen reader, the hosted site after publishing v3.2.0 (team step), QR scanning with a phone.

Nominal finder counts unchanged: 640 searched, 7 within budget with no FAIL, 0 meet every target (the finder already used the combined rule; only the Studio card disagreed).

---

# BESS-Twin final release: verification report (3 Dec 2026)

Software only. Every number below is a simulation of the BESS-Twin engine v3.1; nothing was measured on hardware and no user session has been run.

## 1. Verified fixes (first)

| Fix | Where | Check |
|---|---|---|
| "7 meet every requirement" → "7 within budget, no hard failure; 0 meet every selected target" | Quick Checker home, Annexure 3 ("fully-passing" removed) | browser check; text inspected |
| "recommended / approved" removed from claims about R-B → "closest design", "proposed for prototyping" | deck S1, S5, S10 (+ notes), README, design document, Q&A 1, Annexures 2–3, appendix K8 | slide text extracted and re-read |
| Annexure 2: markdown summary 23/23 → 22/22 (4 + 5 + 5 + 8); appendix slide 13 gains the missing P4 row | `annexures/ANNEXURE_2_…md`, appendix slide 13 | rendered and inspected; table fits |
| Duration rule: `target_finder` used `R5_s − 1`, `mission_outcome` was strict → one contract, `verdictContract` / `verdict_contract`, 1e-9 guard only | `web/engine.js`, `bess_platform.py`, Studio (`finished`, headline) | `tests/test_decision.py`; all historical results unchanged (reproduce.py) |
| 2D plan fallback never appeared (an SVG has no `.hidden` property) | `web/studio_src.html` `rvMode2d` | browser check "2D plan fallback" |

## 2. Commands run on this exact release

| Command | Result |
|---|---|
| `python3 -m pytest -q tests/` | **118 passed** (89 earlier + 29 added), 250 s |
| `python3 reproduce.py` | **ALL RESULTS REPRODUCED in 450 s**: 17 result files (16 historical, unchanged, + `results_decision.json`) and 4 parity tests |
| `node web/test_parity.js` | 1,045 values, largest relative difference 4.38e-4, 0 verdict mismatches |
| `node web/test_parity_lfp.js` | 31 values, 0 mismatches |
| `node web/test_parity_finder.js` | 35 values, 0 mismatches |
| `node web/test_parity_decision.js` (new) | **163 comparisons, 0 mismatches** (horizons, finder counts by horizon, current range, coolant crossing, R-C → R-B delta, smallest change in 4 cases, cost scope, scenario IDs, scenario validation) |
| `python3 web/finder_check/check_finder.py` (offline Chrome) | all finder checks passed, no console errors, no network requests |
| `python3 web/release_check/check_release.py` (new, offline `file://`) | **32 PASS, 0 FAIL** |
| `python3 web/release_check/check_release.py --server` (docs/index.html + docs/checker.html on a local static server) | **32 PASS, 0 FAIL** |
| `scripts/office/validate.py` on both PPTX | all validations passed |

Engine tests and browser tests are separate: pytest and the node parity scripts test the engines; the two browser scripts drive the real pages in headless Chrome.

## 3. Contract and boundary cases (engine tests)

| Case | Expected | Result |
|---|---|---|
| Run ends at 479.75 s | fails the 480 s floor (`duration`) | pass |
| Run reaches 480.00 s with 99.99 Wh | duration met, energy fails | pass |
| Exactly 100.00 Wh / exactly 3.00 °C headroom | inclusive: met | pass |
| Thermal cutoff after 480 s and 100 Wh | never qualifies (`thermal_cutoff`, "after") | pass |
| Ceiling and energy floor in the same step | ceiling wins | pass |
| Early stop (aged R-B, task window) | actual 314.75 s and 83.84 Wh, not extended | pass |
| Task window censored at the deadline | t = 480.00 s, 57.696 °C, 126.383 Wh | pass |
| Half time step (0.125 s), first 480 s | change < 0.01 °C and < 0.01 Wh (measured 0.003 / 0.003) | pass |
| Empty interval (20 °C headroom) | 0 intervals | pass |
| Product switch (scooter) | deadline 1,800 s, no point beyond it | pass |
| Deterministic tie-break | label order when cost, headroom and mass tie | pass |

Conventions: thresholds inclusive (≥ floor, headroom ≥ required); reaching the hot-cell ceiling at any step fails and wins a same-step tie; early stops keep actual time and Wh; the historical whole-run verdict is the "Full run to cutoff" horizon.

## 4. Regression anchors (40 °C, nominal coolant 5 °C above ambient, ASM)

| Anchor | Prompt | Engine |
|---|---|---|
| New R-B, first 480 s | ≈126.38 Wh, 57.70 °C | 126.383 Wh, 57.696 °C (peak at 320 s) |
| New R-B, full run | ≈58.19 °C | 58.186 °C, 760.25 s |
| Aged R-B, full current | ≈314.75 s, 83.84 Wh | 314.75 s, 83.843 Wh |
| Aged, first 480 s, 75 % | ≈95.16 Wh / 54.85 °C | 95.16 Wh / 54.85 °C, misses energy floor |
| Aged, first 480 s, 80 % | ≈100.50 Wh / 56.13 °C | 100.50 Wh / 56.13 °C, meets |
| Aged, first 480 s, 85 % | ≈105.72 Wh / 57.47 °C | 105.72 Wh / 57.47 °C, misses headroom |
| Feasible interval | ≈79.5–83.3 % | 79.53–83.25 % (scan 1 %, edges ±0.05 %) |
| Coolant crossing, new, full run | ≈3.63 °C | 3.630 °C; first 480 s: 4.192 °C; aged: no supported solution |
| Nominal counts | 640 / 7 / 0 | 640 / 440 / 8 / 7 / 7 / **0** in both horizons; R-B short by 1.19 °C (full run) and 0.70 °C (first 480 s) |

## 5. Design challenge and smallest-change cases (expected outputs for rehearsal)

| Scenario | Expected output |
|---|---|
| Break my design, R-C → R-B, new, 40 °C, full run | busbar Ni → Cu-Ni; +₹1,068 module and installed; +31 g; peak 59.24 → 58.19 °C (−1.06 °C); no requirement changes status; verdict stays MARGINAL |
| Smallest change, nominal (R-B, 3 °C) | 13 single swaps checked, none qualifies; 640 searched, none qualifies; nearest: R-B with standard BMS (−₹760, 1.19 °C short, +1 WARN) and R-B with active balancing (+₹475, 1.19 °C short, +1 WARN); revised mission 95.6 % shown separately |
| Known feasible (R-C, 1.5 °C headroom) | single swap: busbar → Cu-Ni (+₹1,068); least-cost anywhere: busbar + standard BMS (+₹308) |
| Busbar locked (same) | nothing qualifies; nearest listed |
| ₹500 cap (same) | the +₹1,068 swap is excluded; +₹308 design remains |

Sample decision record: `docs/prep/sample_review_S2-f0ccd769.json` and its printed sheet `docs/prep/sample_review_S2-f0ccd769.pdf` (one A4 page, made from the same evaluated state).

## 6. Browser checks (`web/release_check/check_release.py`)

Nominal verdict and ID (S2-f0ccd769, same as Python) · both horizons on the card · aged 480 s band and 75/80/85 % · revised mission labelled · early stop at 314.75 s · aged coolant "no supported solution" · crossing 3.63 °C · Break my design · smallest change (nominal, lock + cap) · JSON export · one-page print · re-import of the export (same ID) · invalid import with reset · rapid edits (last input wins) · product switch (1,800 s deadline) · Studio → Checker (same ID, limiting rule with threshold and signed margin) · keyboard on rule table and decision tabs · Checker → Studio return (same ID) · old `#p=` passport link · 2D plan fallback · phone 390 × 844 (no horizontal overflow, verdict before 3D view; checker too) · no console errors · no external requests.

## 7. Not done, or blocked

- **Not tested:** a real touch device (emulated only), screen-reader output (labels and keyboard paths only), the hosted GitHub Pages copy (this release is not published; the team must push `docs/`).
- **Not built (optional, by priority):** "Sensor fault replay" in the checker and the measured-data "Replay evidence" import. No permissioned external dataset was available, so empirical accuracy stays **unknown**.
- **Evidence-blocked:** the liquid-cooled R-B module's temperature error; the coolant offset (ASM, 5 °C); the application's minimum burst current (aircraft feasibility of any revised mission is shown as unknown); the cost of improved cooling; every user-session table (blank until real sessions).
- **Not recorded:** the 3-minute video (script only, `docs/prep/VIDEO_SCRIPT_3MIN.md`, 313 words).
- Deck PDFs were exported with LibreOffice here; the appendix PDF's images were recompressed to keep it under 5 MB (3.8 MB). Re-export from PowerPoint if the fonts differ.

## Round 5 additions (10 Dec 2026)

| Item | Result |
|---|---|
| Per-cell thermal network (`thermal_network_study.py`, 20 nodes, 300 draws) | self-check vs twin average cell 0.000 K; nominal hottest cell p95 55.8 °C vs lumped 58.19 °C, so the lumped rule is about 2.4 K conservative; verdicts unchanged until bench T2/T5 |
| FEM-bounded cooling (G = 8.0 W/K) | twin cuts off at 316 s; network p95 58.9 °C, no draw reaches 60 °C, none keeps 3 K headroom |
| BMS heat inside the module | 14.7 W at burst, 3.5 W average; adds about +0.4 K to the network p95 |
| Business sizing (deck slide 11, design doc §10) | India battery-simulation software US$42.5 M (2025) → US$109 M (2030), MarketsandMarkets; reachable list ≈ ₹2.0 cr/yr; prices untested |
| Deck | 20 pages (11 + 9), 4.55 MB, 242 links unchanged, 6 QR codes decode, `deck/verify_deck.py` 43 PASS |
| Demo video | `docs/prep/video/` holds the recording and caption scripts, narration and a presenter-overlay command; the MP4 is shipped outside the repo |
| pytest | 118 passed |
| JS parity | 1,045 + 163 + 35 + 31 comparisons, 0 verdict mismatches |
| `web/release_check/check_release.py` | 47 PASS, 0 FAIL |

## Round 6 corrections (10 Dec 2026, release r6-2026-12-10)

See `CHANGE_EVIDENCE_R6.md` for the item-by-item table. New study `cooling_bounds_study.py` (added to `reproduce.py`), new tests `tests/test_round5_claims.py` (5). pytest 123 passed; parity 1,045 + 163 + 35 + 31, 0 mismatches; release check 47/47 offline and with `--server`; `reproduce.py` on a clean copy: all results reproduced (841 s); `deck/verify_deck.py` 61/61; 6 QR codes decode; 242 links, 38 on A9. Studio footer and engine header now say v3.2.0.
