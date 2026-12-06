# BESS-Twin: final submission update (6 Dec 2026, engine v3.2.0)

> **Note (v3.2):** this file records the earlier v3.1 release, so its counts (112 tests, 139 new parity comparisons, 21 checks) are historical. Current v3.2 figures: 118 tests, 163 decision-parity comparisons, `reproduce.py` 22 checks in 440 s. See `RELEASE_VERIFICATION.md`.

- Defect A: two named verdicts (selected mission; fixed design requirements at their reference conditions) and one qualification rule in both engines, used by the Studio card, finder, smallest change, Quick Checker, printed review and JSON. Regression: 4S4P, 25 °C, 400 s / 80 Wh: mission meets (102.80 Wh, 51.65 °C), R4 fails, does not qualify.
- Defect B: no NaN in rule text or exports ("not computed for this rule check" / `null`).
- Defect C: review constraints and review ID (R2-…) in link, JSON and the one-page sheet; save → reopen → print tested.
- Defect D: video shots 3–4 corrected and replayed in a browser from a clean start and after edits.
- New: `bom_sensitivity.py` (dated listings), `bench/validate_external.py` (frozen prediction), session / owner / sizing materials, `FINAL_EVIDENCE_REPORT.md`, `docs/prep/TEAM_CHECKLIST_13DEC.md`.
- Decks: slide 6 leads with three current settings; test counts moved to the appendix; appendix audited, Annexure 23 evidence index added; image alt text cleaned.
- Counts: see `RELEASE_VERIFICATION.md` §0.

---

# BESS-Twin: final release, change and verification report (3 Dec 2026, engine v3.1)

**Latest release:** see [`RELEASE_VERIFICATION.md`](RELEASE_VERIFICATION.md) for the full test record. Summary of what changed on top of the 2 Dec release below:

- One duration / energy / temperature verdict contract in both engines (strict 480 s; the finder's 1 s tolerance removed); historical results unchanged.
- Two horizons ("First 480 s", "Full run to cutoff") in both engines, the Studio, the checker scope note and every export.
- Studio *Decide* section: current range (aged R-B, first 480 s: 79.5–83.3 %), Break my design (R-C → R-B), smallest change with locks and a cost cap, which assumption would change the verdict (coolant 3.63 °C), cost boundary (module / dedicated loop / host loop), one-page decision record with JSON from the same state.
- Versioned scenario payload (v2) and scenario ID shared by Studio, checker, export/import and `decision_study.py`; Studio ↔ checker round trip; old passport links and exports still open with disclosed defaults.
- Quick Checker: corrected "7 vs 0" wording, "Check this design" entry, rule detail with actual, threshold, unit, signed margin, component and evidence; C10 never counted twice.
- Wording: R-B is the "closest design", "proposed for prototyping"; Annexure 2 counts 22/22 and slide 13 gains P4; Annexure 3 "fully-passing" removed.
- Tests: 112 pytest (23 new), 139 new parity comparisons, 32 browser checks offline and on a local server; reproduce.py 21 checks in 450 s.
- Fix: the 2D plan fallback now appears (SVG `hidden` attribute).

---

# Earlier: final upgrade, change and verification report (2 Dec 2026)

Scope: software only. Nothing in this release was measured on hardware. Every temperature is a simulation output of the BESS-Twin engine.

## 1. Submission format

**Verified instructions** (from the team's notes on the Grad Partners page, *BESS-Twin TELIPORT Round 2 plan.md*):
- a 10-slide PPT with an implementation roadmap;
- a 3-minute MP4 of at most 50 MB;
- .ppt, .pptx or .pdf under 5 MB;
- Excel sheets and details go in annexures.

The official template zip (`Teliport S4_Submission Template.pptx`) holds only a team-details cover. It says nothing about slide counting or annexures.

**Assumed** (not confirmed):
- whether the title slide counts toward the 10;
- whether annexures may sit inside the same file.

**What was delivered**, applying the fallback:

| File | Contents | PPTX | PDF |
|---|---|---|---|
| `Arthav_BESS TWIN_NIT Raipur` | 10-slide submission deck, title included | 0.94 MB | 0.63 MB |
| `BESS-Twin_Technical_Appendix` | earlier main slides A1–A10 and Annexures 1–22 | 4.3 MB | 3.4 MB |

All four files pass the PowerPoint package validator.

**Team action:** confirm the annexure rule with the organisers. If annexures may go in the same upload, the appendix can be appended to the deck.

## 2. What changed

### 2.1 Main recommendation, corrected everywhere

For the nominal target (40 °C, ₹19,000 module, 3 °C, 140 A / 60 A, new cells), the Studio, JSON export, slides, notes, README, design document, Q&A and video script now say:

> Of 640 designs searched, seven meet the module budget and avoid hard failures. Zero meet every selected target. R-B comes closest, with a simulated peak of 58.19 °C and 1.81 °C headroom. It misses the requested margin by 1.19 °C.

Definitions are now explicit everywhere:

| Term | Meaning |
|---|---|
| Hard failure | FAIL |
| Warning | WARN |
| Marginal thermal | under the 60 °C ceiling, inside the 3 °C margin |
| Meets every selected target | no FAIL (budget included), completes ≥ 480 s **and** ≥ 100 Wh without reaching the ceiling, and keeps the headroom |

- **"Clean" kept under its original definition.** The historical `n_clean` = 3 means no FAIL and no WARN, but all three are thermally MARGINAL. New keys `n_no_fail`, `n_no_fail_no_warn` and `n_meet_every_target` (= 0) were added. The committed search file gained these keys only; every earlier value is unchanged.
- **Studio opening view.** It runs the nominal search on load and shows "0 of 640 designs meet every selected target" first and largest, with R-B beneath it as the closest design. When designs do qualify, the view shows the lowest-cost one as a positive result.
- **Mission completion now requires energy as well as time.** It used to require only runtime; the nominal counts are unchanged.

### 2.2 Aged battery on a hot day (the central demo)

- **New / End-of-life selector** beside the ambient input. The selected age drives the search, ranking, runtime, energy, hottest-cell estimate, stop reason, charts, both what-ifs and the JSON export. Changing it clears the result and searches again. The default stays new.
- **Shared engine.** The finder and both what-ifs are now engine functions (`targetFinder`, `conditionRun`, `missionOutcome`, `whatIfCurrent`, `whatIfCoolant`) with Python twins in `bess_platform.py` and a parity test.
- **Pinned R-B table.** It shows new and end-of-life side by side at 25 °C and the selected ambient, so a change in search ranking cannot be mistaken for ageing.
- **R11 is unchanged** (end of life at 25 °C). The 40 °C aged case is labelled an additional combined stress test. A run that stops at the ceiling never qualifies.
- **What-ifs are recomputed per age.** Current reduction reports original vs revised burst and base current, runtime, energy, peak, headroom, stop reason and outcome, plus the new-cell setting applied to aged cells. The coolant search is limited to the supported 2–15 °C range. When nothing in that range works it says "no supported solution", shows the extrapolation separately, and reports cooling cost as unknown and budget feasibility as unverified.
- **Main slide 6** carries the four-case result.

### 2.3 Temperature attribution and safety language

- **P28A data sheet checked.** The table labelled "Ambient Temperature" lists discharge −40 to 60 °C ([rosebatteries.com copy of the Molicel data sheet](https://www.rosebatteries.com/hubfs/INR18650P28A-V2-80093.pdf)).
- **New engine fields** in both engines: `T_CELL_CEILING_C = 60` (DES, a project choice) and `TDIS_BASIS` for each cell:

| Cell | Upper discharge figure refers to |
|---|---|
| P28A | ambient |
| 30Q | cell surface (spec 3.11) |
| 40T | cell surface (spec lists 80 °C; library keeps 60 °C) |
| P42A | not confirmed |
| A123 LFP | not stated |

- **Ceiling values unchanged.** Every ceiling value is the same, so every historical result is unchanged.
- **New "DES" tag.** It covers the 60 °C ceiling, the 3 °C preferred margin and the 55 °C derate indicator (an estimated hottest-cell temperature).
- **Wording.** "Cell limit" became "hottest-cell (screening) ceiling" throughout the Studio, deck and documents. Ambient, coolant and hottest cell are explained side by side in the finder.
- **"Errs on the safe side" replaced** with: *the model predicted a higher temperature in one high-current, still-air, single-cell comparison; the liquid-cooled module's temperature error remains unknown.*
- **Runaway figure reclassified.** "72.8 °C to thermal runaway" changed from PASS to **INFO/context** (131 °C class-level onset − 58.19 °C simulated peak) in the Studio, slide A9, acceptance row A10 and the appendix notes. The acceptance summary was recounted: **8 PASS · 2 FAIL · 1 PENDING of 11 checks**, with A10 as context.
- **Pack figure and 3D captions** say the colouring and ring position are illustrative: the model is one lumped node plus a hot-cell factor.

### 2.4 Uncertainty that changes the decision

The Studio Confidence section and Main slide 8 show the committed side-by-side result. All figures are for R-B, new cells, 40 °C, the original mission, 300 draws per column, and are fractions of simulated scenarios.

| Coolant offset range | Below the 60 °C ceiling | Keep 3 °C headroom |
|---|---|---|
| 3–7 °C (nominal) | 78.7 % | 31.7 % |
| 3–15 °C (wider, literature-informed) | 32.7 % | 10.7 % |

The coolant offset is the top-ranked driver of the simulated peak in both studies, which is why the cooling loop is tested first. This result is kept separate from the deterministic 95.6 % derate. Aged or revised missions are labelled "not computed".

### 2.5 AI at equal budget

`ai_baseline_study.py` writes `results_ai_baseline.json`. Both methods use the same GP, the same 2-D cooling space, the same 57 °C target and the same 441-point reference.

| Design | Even 3 × 7 grid (21 runs) | Active learning (21 runs) |
|---|---|---|
| R-B | 438/441: 1 false pass (0.008 °C over the line), 2 false fails (0.295 and 0.433 °C under); RMSE 0.27 °C | 441/441; RMSE 0.87 °C |
| R-C | 440/441: 1 false pass, 0.064 °C over | 441/441 |

The improvement is at the decision boundary; the even grid fits the whole map better on average. The Studio and Main slide 7 show this. The wording is "met the simulated thermal target", not "safe".

### 2.6 Product decision and cost boundary

| Scope | Cost | Mass |
|---|---|---|
| R-B module only | ₹18,216 | 1.434 kg |
| R-B module + vehicle-side loop | ₹21,541 | 1.744 kg |

- The ₹19,000 target is stated to apply to the module. Whether the vehicle supplies the loop is a question for the vehicle integration or thermal lead.
- Improved cooling cost is "unknown".
- R-B vs R-C: ₹1,068 for about 1.06 °C of simulated headroom.
- LFP is described as a lower *estimated* cost per rated cycle under stated assumptions; the tested designs miss the mass and volume limits.

### 2.7 User evidence (planned, not run)

- `INTERVIEW_KIT.md` part 2b: the three-participant approval task, a blank recording table and the follow-up question "What engineering decision would you still need help making?".
- Nothing was fabricated. The previous upgrade note's claim that hardware and interviews are the only route above a given score has been removed.

### 2.8 Deck

The new 10-slide narrative (purpose → mission → requirement flow → iteration → finder → ageing → AI → evidence → users and cost → roadmap) has:
- one headline and one focal visual per slide;
- native, editable charts (finder funnel, four-case runtime, uncertainty) and tables;
- real screenshots from the updated Studio;
- new speaker notes and a new navigation bar.

The appendix keeps the earlier material, with all stale claims corrected:
- "7 pass / 3 clean", "recommended", "safe region", "79 % / 33 %", "cell limit", runaway PASS, "one command regenerates every number" and old test counts;
- a new terminal capture;
- new Studio screenshots on A6 and A9.

### 2.9 Video and Q&A

- `docs/prep/VIDEO_SCRIPT_3MIN.md`: the Studio appears by 0:18, then new → aged, then both what-ifs, the AI, and the unresolved assumption. It has 10 shots and 362 spoken words (word count computed), about 120 words per minute. **Script only; nothing recorded.**
- `docs/prep/QA_PREP_SHEET.md`: all 11 requested questions plus four short extras. The team declaration is left for members to confirm.

### 2.10 Reproduce coverage

The old claim "one command regenerates every number" was replaced with the exact coverage.

**Covered:** `reproduce.py` now regenerates and compares every committed `results_*.json` **except** `results_test_value_RB.json`, adds the paired, scenario, AI-baseline, LFP and reuse studies, and runs 3 parity tests.

**Not covered:**
- `results_test_value_RB.json` (regenerated by hand only);
- markdown tables (written, not compared);
- numbers typed into documents (checked only where a test names them).

**Other changes:**
- Wall-clock `seconds` fields are ignored in comparisons.
- Three older uncertainty files gained bootstrap-CI keys; all previous values are unchanged.

## 3. Headline numbers reproduced

| Claim in the brief | Reproduced | Source |
|---|---|---|
| 640 searched · 7 within budget and no hard failure · 0 meet every target | 640 · 440 in budget · 8 no hard failure · 7 both · 7 complete · **0** | `results_scenarios.json` (finder) |
| R-B 58.19 °C, 1.81 °C headroom, 1.19 °C short | 58.19 / 1.81 / 1.19 | same |
| New 25 °C: 760.25 s, 187.04 Wh, 45.38 °C, capacity exhausted after the mission | identical | same (`rb_four_cases`) |
| EOL 25 °C: 600.00 s, 141.74 Wh, 49.83 °C, voltage cutoff after the mission | identical | same |
| New 40 °C: 760.25 s, 189.79 Wh, 58.19 °C, misses preferred margin | identical | same |
| EOL 40 °C: 314.75 s, 83.84 Wh, ≈ 60.00 °C, thermal cutoff before 480 s / 100 Wh | identical | same |
| 95.6 % applied to aged R-B at 40 °C stops at ≈ 319 s | **318.50 s**, thermal cutoff | same |
| Derate that works for aged R-B | **81.3 %** (113.8 A / 48.8 A): 747.00 s, 150.56 Wh, 57.00 °C | same |
| Cooling fix for aged R-B | none in the supported 2–15 °C range; extrapolation −1.03 °C (below ambient) | same |
| Cooling fix for new R-B | 3.63 °C above ambient | same |
| 78.7 % / 32.7 % and 31.7 % / 10.7 % | identical (300 draws each) | `results_uq_RB*.json` |
| Fixed grid 438/441 with one false pass; AL 441/441 | identical; R-C 440 vs 441 | `results_ai_baseline.json` |
| ₹18,216 / 1.434 kg and ₹21,541 / 1.744 kg | identical | `results_scenarios.json` (cost) |
| R-B − R-C ≈ ₹1,068 for ≈ 1.06 °C | ₹1,068; 1.056 °C | same |

No claim differed from the engine, so no claim had to be changed for a numerical reason.

## 4. Checks run on this exact release

| Check | Result |
|---|---|
| `python3 -m pytest -q` | **89 passed** (76 earlier + 13 new in `tests/test_scenarios.py`) |
| `python3 reproduce.py` | **ALL RESULTS REPRODUCED in 393 s**: 16 result files and 3 parity tests |
| `node web/test_parity.js` | 1,003 values, 0 verdict mismatches |
| `node web/test_parity_lfp.js` | 31 values, 0 mismatches |
| `node web/test_parity_finder.js` (new) | 35 values (finder counts and picks for new 40 °C, EOL 40 °C and EOL 25 °C; four cases; both what-ifs per age), 0 mismatches |
| `web/finder_check/check_finder.py` (offline browser, Chrome) | **32 PASS, 0 FAIL** |

The browser check covers:
- the opening view;
- 6 drone targets (including aged 40 °C and aged 25 °C) against independent full-evaluate brute force;
- the four pinned cases;
- both aged what-ifs and the export;
- returning from a what-if to the original result;
- switching back to new cells;
- switching product (which resets the budget and battery condition);
- scooter and backup counts;
- no console errors and no network requests while offline.

**Tolerance violations fail.**
- Changing one committed runtime by 0.05 s made `test_parity_finder.js` exit 1.
- `reproduce.same` flags a 1e-6 relative change.
- The new pytest checks use absolute tolerances of 0.01 s, 0.01 Wh and 0.01 °C.

**Decks:** the package validator passes for all four files. Every slide of the PDFs was rendered and inspected; the clipping and overlap found on slides 4, 7, 8, 9 and 10 was fixed before the final export.

**Links**, as actually requested from this environment on 2 Dec 2026:

| Link | Result |
|---|---|
| `https://rahulkumar200410.github.io/BESS-Twin/` | **200** (the cover QR code decodes to this URL) |
| `https://rahulkumar200410.github.io/BESS-Twin/studio.html` | **404**: the Studio is not published yet. Team action: publish `docs/studio.html` |
| `https://github.com/rahulkumar200410/BESS-Twin` | 403 from this sandbox's proxy: inconclusive, not confirmed either way |

## 4b. Studio redesign (design review), verified 2 Dec 2026

**What changed.**
- The Studio now opens on *"Does this module meet my mission on a 40 °C day?"*.
  - A grouped mission bar holds product, ambient, battery age, module budget and required headroom, with units and *Reset to nominal*.
  - A 3D viewport shows the selected module (20 cells for R-B; 130 for the scooter pick and 234 for the backup pick).
  - The verdict sits beside it: the count meeting every target first, R-B as the closest design.
  - On a phone the verdict comes before the viewport.
- **3D view.**
  - Built on the earlier hand-written renderer, with no external library and nothing loaded from the network.
  - Orbit by drag or arrow keys, zoom buttons, iso/front/top views, explode/assemble and reset.
  - Click-to-select through hit-testing, plus a labelled 2D plan fallback.
  - Heat or material colouring. The legend says "estimated hottest cell" and marks the spatial colouring as illustrative.
- **Component inspector.** Each part shows its role, parameters with units and DS/CALC/ASM/DES tags.
  - The cold plate shows the coolant assumption: 5 °C above ambient assumed, against 3.63 °C needed for new cells at 40 °C.
  - It also shows the committed UQ result: 78.7 % against 32.7 % of simulated draws below the ceiling.
- **Mission replay.** Play, pause and a scrubber drive the 3D colouring, the readout and the chart cursor from one `conditionRun` record.
  - That record now also carries energy and mission current (`trace_wh`, off by default, so earlier results are unchanged).
  - Current is labelled as the mission input.
- **Compare battery age.** R-B stays pinned while new and end-of-life share one time axis, with a 480 s marker.
  - Each trace ends at its own last sample: new 760.25 s (capacity exhausted), end-of-life 314.75 s (thermal cutoff).
  - *Jump to the aged cutoff* reads 83.84 Wh, a 60.00 °C peak and "hot-cell limit".
  - The search result for the selected age is shown separately.
- **Finder chart.**
  - A click selects a point, or lists a cluster of overlapping points, so no hover is needed.
  - The selection shows module cost and installed cost (with the loop), mass, headroom and the binding constraint, with *Load into review*.
  - R-B and R-C are ringed, and a full table alternative is provided.
- **Search and export.**
  - Changing an input marks the verdict stale and re-searches after 0.65 s. A token check stops an older search from overwriting a newer one.
  - The JSON export adds `design_review` and `age_comparison`.
- **Visual direction (revised 2 Dec 2026 on team feedback: the off-white page was dropped).**
  - Dark-blue page and panels (#0A1B2E / #10273F), with a navy-to-green header.
  - Primary actions in teal #087E83, the colour of *Compare battery age*.
  - Selected chips in dark green #1B7A4B; light green #7FD8A4 for links, active tools, sliders and the verdict accent.
  - Chart colours are kept: red ceiling, amber preferred ceiling, teal/copper series, lifted slightly for contrast on dark. Verdict chips carry a symbol (✓ ! ✕) as well as colour.
  - Fonts are Barlow Semi Condensed, Inter and IBM Plex Mono (SIL OFL, licences in `web/vendor/fonts/`), embedded as base64 so the offline file renders the same.
- **Wording.** The preset label "(recommended)" became "(closest design at 40 °C)".

**Checks**

| Check | Result |
|---|---|
| Export baseline: 6 JSON exports (new and EOL, nominal and both what-ifs) captured before and after the redesign | Identical in every existing field; only `design_review` and `age_comparison` were added |
| `web/finder_check/check_finder.py` (offline Chrome) | all checks pass, no console errors, no network requests |
| Offline acceptance walkthrough (`file://`, network disabled) | Passes: open → nominal verdict → rotate (drag and keys) → select cold plate → explode/reset → replay play/pause with chart cursor following → compare age → scrub to the aged cutoff → current what-if (95.6 %) → back → export → scatter selection → auto-search at 35 °C (stale message shown, then 7 of 640) → scooter, backup, drone switch → 2D plan; 0 console errors |
| Layouts | 1366 × 768, 390 × 844 and 1920 × 1080: no horizontal overflow; verdict before viewport on mobile; reduced-motion explode is instant |
| `bess_studio.html` and `docs/studio.html` | byte-identical (`cmp`) |
| pytest, parity (1,003 values) | 89 passed; 0 mismatches |

**Not tested here:** a real touch device (only emulated pointer events), screen-reader output (only labels and keyboard paths checked), and, at the time, the hosted Pages copy. (Published 2 Dec 2026 at https://rahulkumar200410.github.io/BESS-Twin/; the home page, `checker.html` and `studio.html` were then checked to load.)

**Deck and appendix.** Slide 5 now uses the redesigned opening view (dark-blue / teal / green theme). The deck and appendix palette was then changed from the template's purple and pink to Tata-style blues: header bars #0B3C7D, accent text and active navigation #0077B6, table rules #C9D8EA, body text #0F1E33. Purple series in our own charts and screenshots were shifted to blue; the TELIPORT and Tata Elxsi logos, the cover artwork and the newspaper and event photos were left unchanged. The website was not changed. In the appendix, A6 and the A9 panels were replaced with light-theme screenshots of the working interface. Both PDFs were re-exported, and the package validator passes. New screenshots are in `docs/screenshots/15`–`20`.

## 4c. Site links, 2 Dec 2026

- **Studio is the home page.** `docs/index.html` is now the Studio, so the deck's first button and QR open the Studio. `docs/studio.html` is kept as an identical copy so old links still work.
- **The quick module checker** (the earlier one-page dashboard) moved to `docs/checker.html` and is restyled in the Studio's dark-blue/teal/green theme.
  - Its Google Fonts links were replaced with embedded OFL fonts, so it now makes no network requests.
  - Its wording follows the rules: "Recommended module R-B" became "Closest design R-B (simulated)". A design with a MARGINAL result now shows "! NO HARD FAILURE · MARGINAL" instead of "ALL REQUIREMENTS MET".
  - It links to the Studio, and the Studio's *More analyses* menu links back to it.
- **Deck and appendix buttons.**
  - The cover buttons now read *Open BESS-Twin Studio* (the site root), *Quick module checker* (`checker.html`) and *Code on GitHub*.
  - The footer links on every slide read *Studio · Checker · GitHub*.
  - Annexure 9 lists `…/checker.html` and shows a new checker screenshot.
- **Offline copies.** `bess_studio.html` differs from `docs/index.html` only in that one checker link (`bess_dashboard.html` offline), so both work from a downloaded repo.
- **Checks.** Parity 1,003 values, 0 mismatches. Checker and Studio open offline with 0 console errors; the checker loads all four embedded fonts.

## 4d. Module anatomy, 2 Dec 2026

- **Studio exploded view.** It now labels every part with a callout and a leader line, placed in two balanced columns outside the model so no label sits on a part. The callouts cover the BMS board, Cu-Ni busbars, the cell count and configuration, the estimated hottest cell, both liquid cold plates, the coolant ports, the side wall and the tray. Values come from the same record as the rest of the page. The heat legend is hidden while the view is exploded.
- **Main deck slide 3.** It now shows *The module, part by part (R-B, exploded)*. The figure is rendered by the Studio's own 3D view (`docs/screenshots/22-module-anatomy.png`) and gives mass, module and installed cost, envelope and electrical ratings. The trace table is kept, and the "one engine, two places" bullets became a one-line caption.

## 5. Still for the team

1. Publish this release (GitHub repo and Pages) so the deck links and QR open the new Studio.
2. Confirm the annexure and slide-count rule. Upload only the deck, or the deck plus appendix, as the rules allow.
3. Record the 3-minute video from `docs/prep/VIDEO_SCRIPT_3MIN.md` and keep it under 50 MB.
4. Run the three-person approval task (`INTERVIEW_KIT.md` part 2b) and fill the table only with real results.
5. Confirm the AI/IP rules with support@gradpartners.in and write the team's own answer to Q&A question 12.
6. Arthav submits before 13 Dec 2026, 23:59 IST.
