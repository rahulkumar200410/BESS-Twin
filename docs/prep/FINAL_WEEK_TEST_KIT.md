# BESS-Twin final-week test kit (final release)

Two real checks before 13 December: one cell measurement (Part A) and user sessions (Part B). **Record only what actually happens.** Nothing here has been run yet.

## Part A · Quick cell test: one P28A cell, 5 A, about one hour

Unchanged from `bench/QUICK_CELL_TEST.md` (safety rules, kit, procedure and the predictions written before the test). Do this only with a faculty member or lab in charge present; stop at 60 °C, 2.5 V, swelling, hissing or smoke. Predictions: about 0.10 V drop at 5 A in the first 2 s (pass 0.07–0.13 V); 3.7–4.8 °C rise at 300 s; 6.5–8.7 °C at 600 s; 3.8–6.2 °C left at 1200 s. After the test: `bench/data/T2_heating.csv`, then `python3 bench/calibrate.py bench/data/`.

This test checks single-cell electrical and heating values only. It does **not** establish the temperature accuracy of the liquid-cooled R-B module.

## Part B · User sessions (3 people who did not build the tool)

Use `INTERVIEW_KIT.md`:

| Part | What | Time | Pass rule |
|---|---|---|---|
| 2 | Timed usability tasks 0–6 (first screen, cold plate, aged case, current range, Break my design, checker round trip, decision record) | 15 min | median user finishes task 2 under 5 min without help |
| 2b | Approval decision: "₹19,000, 40 °C, 3 °C margin — would you approve the original mission?" | 10 min | correct answer: not as specified |
| 2c | **New:** unassisted verdict + supporting evidence + one remaining uncertainty | 8 min | all three items named |

All result tables stay blank until real sessions happen. Afterwards, list what changed in the interface because of them.

**Final-submission materials (6 Dec 2026):** facilitator script and observation table `docs/prep/USER_SESSION_FACILITATOR_SHEET.md`; scenario files `docs/prep/sessions/`; comparison baseline `docs/prep/NOMINAL_SIZING_SHEET.md`; owner questions `docs/prep/APPLICATION_OWNER_QUESTIONS.md`; frozen single-cell prediction `bench/frozen/P28A_5A_25C_free_air.json` and comparison script `bench/validate_external.py`; owner-by-owner list `docs/prep/TEAM_CHECKLIST_13DEC.md`.
