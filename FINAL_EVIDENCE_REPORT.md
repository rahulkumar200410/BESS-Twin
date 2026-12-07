# BESS-Twin final submission: evidence report (6 Dec 2026, engine v3.2.0)

Software only. Every number is a simulation of the BESS-Twin engine unless a row says otherwise. Nothing was measured on hardware. No user session, owner interview, independent review, deployment of this version or video recording has happened yet; each is listed as pending in `docs/prep/TEAM_CHECKLIST_13DEC.md`.

## 1. Four release defects, fixed and regression-tested

| Defect | What was wrong | Fix | Regression check |
|---|---|---|---|
| A · mission vs fixed requirements | The Studio decision card filtered out a fixed R4 failure while the finder and the smallest-change search counted it, so the card could say "meets" for a design the finder rejects. | Two named verdicts in both engines: (i) the selected mission at the chosen ambient, age, current and horizon; (ii) the fixed design requirements at their own reference conditions (FAIL / WARN / MARGINAL kept). One rule: qualifies = (i) meets AND (ii) no FAIL; every target = qualifies AND no WARN or MARGINAL. R7 budget inclusive; C10 never counted. Used by the card, finder, smallest change, Quick Checker bar, printed review and JSON. The checker's rule table is labelled "fixed reference conditions". | 4S4P P28A, Cu-Ni, liquid, low-loss, passive; 400 s / 80 Wh; 25 °C; new; task window; 3 °C: **102.80 Wh, 51.65 °C, mission meets, fixed R4 at 40 °C FAILs, does not qualify**, shown on one screen (screenshot 32) and in the checker bar. Nominal counts unchanged: 640 / 7 / 0. |
| B · NaN in exported R4 | The fast rule check left the 40 °C derate as NaN and printed "derated mission k = NaN passes with 3 K margin". | Unknown is never a number and never a pass: "derated mission k not computed for this rule check" in text; `derate_k_3K: null` plus a note in JSON. The decision card now uses the full evaluation, so the real value (0.96 for R-B) is exported. | Exports scanned for NaN / Infinity / undefined / placeholders in the nominal, aged early-cutoff (no coolant solution) and installed-budget cases; pytest checks the fast path. |
| C · printed review not reproducible | Locks, cap and installed budget were not saved; the link and file name could not reopen the exact review. | Review constraints (locks, ₹ cap, search scope, installed budget, owner's minimum burst) travel in the JSON, the link (`#s=…&r=…`) and the sheet. Separate **review ID** (R2-…) beside the simulation ID (S2-…). Printed: solver version, both verdicts, qualification, locks, cap, search extent ("restricted: 320 designs with busbar locked, cap ₹500"), cost boundary, installed budget with result and difference, host-loop unknowns, owner minimum and whether the candidate meets it, companion JSON name and a clickable link. | Unconstrained, locked + ₹500 cap, and ₹21,000 installed-budget cases; save → reopen → print keeps locks, cap and review ID; one A4 page. |
| D · demo state transitions | Shot 3 called 57.47 °C a temperature-limit miss without separating the preferred target from the ceiling; shot 4 did not restore the start state. | Shot 3: "57.47 °C, above our preferred 57, below the 60 ceiling". Shot 4 begins "Click 100 % → New → Full run to cutoff" and confirms S2-f0ccd769 before the 3.63 °C crossing; adds 4.19 °C (new, 480 s) and "no solution" for aged full current. 308 words. | Shots 3–4 replayed in a real browser from a clean start and again after changing inputs. |

## 2. Commands and results on this release

See `RELEASE_VERIFICATION.md` §0 for the exact command list and counts (pytest, reproduce.py, four parity scripts, browser checks offline and served).

## 3. Criterion table

Rating anchors (fixed before rating): 0 absent · 1 asserted · 2 specified · 3 demonstrated once · 4 reproducible · 5 independently checked. "Prior" = the screenshot reviewer's current internal rating, used only to prioritise. "Justified now" is our own reading of the artifacts in this package; it is not an independent review.

| Criterion (weight) | Prior evidence | New evidence in this release | Independent check | Residual uncertainty | Prior → justified now |
|---|---|---|---|---|---|
| Problem understanding (15 %) | Team-defined mission, R1–R12 | Owner question sheet (`docs/prep/APPLICATION_OWNER_QUESTIONS.md`); mission and fixed requirements now separated everywhere | none (owner not asked) | burst current, duty cycle, cooling ownership unconfirmed | 4.0 → 4.0 |
| Desirability (15 %) | none from real users | Facilitator sheet, blank observation table, three scenario files, nominal sizing sheet for a matched comparison | none (no session run) | whether non-builders reach the right decision | 2.5 → 2.5 |
| Technical feasibility (20 %) | offline Studio + checker, reproduce.py | Same checks rerun on v3.2.0; served-docs check; demo replay automated | none | hosted site still shows the previous version until the team publishes | 4.2 → 4.2 |
| Engineering quality (15 %) | one 480 s verdict contract | Two named verdicts + one qualification rule in both engines (163 parity comparisons, 0 mismatches); NaN removed; review ID; unknowns kept unknown | none | thermal error of the liquid-cooled module unknown | 4.0 → 4.3 |
| Prototype & evidence (15 %) | simulation, synthetic calibration | Frozen single-cell prediction (SHA-256, engine v3.2.0) and a comparison pipeline; synthetic self-test only | none (no independent curve obtained) | no external observation yet; cell check would not transfer to the module | 3.5 → 3.5 |
| Innovation (10 %) | current range, smallest change, coolant crossing | Slide 6 now leads with three current settings and both bounds; mission-vs-fixed split shows a decision a sizing sheet misses | none | value to users unmeasured | 3.5 → 3.7 |
| Business viability (10 %) | estimated BOM ±30 % | Dated public listings (6 Dec 2026): P28A ₹397–459 incl. GST vs ₹427.50 estimate; R-B stays within ₹19,000 only while a cell costs ≤ ₹466.70; premium ₹534–2,138 across busbar prices | none | no quote; no buyer feedback; pricing tiers are hypotheses | 3.0 → 3.3 |

Weighted (sum of weight × rating / 5): prior 71.8 → **73.7 / 100 on our own reading**. This is a sensitivity estimate, not an earned score.

## 4. Completed vs possible

**Completed (software, in this package):** defects A–D; regenerated sample review JSON/PDF; slide 6 rebuilt; main-deck test counts moved to the appendix; appendix audited (stale counts, "measured" wording for simulated results, "proof", savings wording), evidence index added (Annexure 23), sandbox file paths removed from image alt text in both decks; dated BOM sensitivity; frozen-prediction validation pipeline; session, owner and sizing materials; revised video script.

**Possible further gains (need people or access):** three real user sessions (desirability is the largest weighted gap: +1 point = +3 / 100); an owner's answer on minimum burst current and cooling ownership; a permissioned independent P28A discharge curve, or the supervised 5 A cell test, compared with the frozen prediction; a real supplier quote; publishing v3.2.0 to GitHub Pages and checking the QR destination; the recorded video; a fresh reviewer given only the brief and this package, asked for criterion-by-criterion reasons before seeing any earlier score.

## 5. PDF mirrors

Both PDFs were exported with LibreOffice 24.2 (PowerPoint was not available here), so fonts can differ slightly from PowerPoint. Main deck: 10 pages, 1.08 MB. Appendix: 38 pages (34 + coolant-offset annexure 24 + cross-check annexures 25–27), about 6 MB; 25 large JPEG screenshots were recompressed (quality 74, ≤ 1600 px); QR codes are PNG and were not recompressed. Slides 6, 13 and 34 were rendered and inspected. Re-export from PowerPoint before submitting if a Windows machine with PowerPoint is available, then re-check page count, size and the QR codes.
